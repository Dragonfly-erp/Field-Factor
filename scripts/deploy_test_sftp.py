# -*- coding: utf-8 -*-
"""Хвиля 5–6 · W5-C / W6-C: Безпечний fail-closed скрипт викладки на `test.field-factor.com` через SFTP/FTP.

Жорсткі запобіжники (спрацьовують ДО будь-якого мережевого зʼєднання):
  1. `remote_root` ОБОВʼЯЗКОВО має містити `test.field-factor.com` і НЕ бути живим `field-factor.com`
     (виняток — лише chroot-користувач `ff_test_deploy` з `--chroot-test-user` або `CHROOT=test.field-factor.com`).
  2. Жодного path traversal (`..`, абсолютних шляхів, зворотних слешів за межі каталогу).
  3. Заборона перезапису `private/intake-server.php` за замовчуванням (`--allow-intake-server` потрібен явно).
  4. Жодної згадки URL живої БД (`wcgcikeeovzrjedgmrjp`) у файлах до відправки!
  5. Перед `--apply` перевіряє `php -l` і `node --check`, скан секретів та забороненої лексики.
  6. 0 секретів у коді й CLI: креденшали читаються з `C:\\WORK D\\Паролі\\FieldFactor_Test_SFTP.txt`
     (або `--cred-file`) або Windows Credential Manager (`FieldFactor_test_sftp`).
     Пароль НІКОЛИ не потрапляє у stdout/JSON/логи/помилки.

Режими:
  --dry-run (за замовчуванням)   SHA-256 маніфест + усі запобіжники, нічого не завантажує.
  --offline-plan                  --dry-run без читання файлу креденшалів і Windows Credential Manager.
  --apply                         Реальне завантаження змінених файлів + локальний бекап віддалених версій.
  --rollback <backup_dir>         Локальне повернення файлів; з `--apply` — відкат на віддалений `test.field-factor.com`.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wintypes
import ftplib
import hashlib
import importlib.util
import json
import posixpath
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

CRED_TARGET = "FieldFactor_test_sftp"
DEFAULT_CRED_FILE = Path(r"C:\WORK D\Паролі\FieldFactor_Test_SFTP.txt")
ALLOWED_CHROOT_USER = "ff_test_deploy"
LIVE_DB_REF = "wcgcikeeovzrjedgmrjp"
DEFAULT_PHP = Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")
DEFAULT_REMOTE_ROOT = "/test.field-factor.com/cabinet"

SECRET_PATTERNS = (
    re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{16,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{24,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)
FORBIDDEN_RE = re.compile(r"прибут|скаут", re.IGNORECASE)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _has_live_domain(value: str) -> bool:
    low = (value or "").strip().lower()
    stripped = low.replace("test.field-factor.com", "")
    return "field-factor.com" in stripped


def validate_remote_root(
    remote_root: str,
    *,
    chroot_test_user: bool = False,
    username: str = "",
) -> list[str]:
    errs: list[str] = []
    rr_raw = (remote_root or "").strip()
    rr = rr_raw.replace("\\", "/").lower()
    if ".." in rr:
        errs.append("remote_root містить path traversal ('..')")
    if _has_live_domain(rr):
        errs.append("remote_root вказує на живий field-factor.com — ЗАБОРОНЕНО")
        return errs
    if "test.field-factor.com" in rr:
        return errs
    if chroot_test_user and username.strip() == ALLOWED_CHROOT_USER:
        # Chroot-користувач ff_test_deploy обмежений панеллю Mirohost текою test.field-factor.com
        if rr in ("/", "/cabinet", "/cabinet/", "cabinet", "cabinet/") or rr.startswith("/cabinet/"):
            return errs
        errs.append("Для chroot ff_test_deploy дозволено лише '/' або '/cabinet[/...]'")
        return errs
    errs.append("remote_root має містити 'test.field-factor.com' (захист від живого сайту)")
    return errs


def validate_rel_path(rel: str, allow_intake_server: bool) -> list[str]:
    errs: list[str] = []
    norm = rel.replace("\\", "/").strip()
    if not norm or norm.startswith("/") or re.match(r"^[A-Za-z]:", norm):
        errs.append(f"Неприпустимий абсолютний шлях: {rel!r}")
        return errs
    parts = PurePosixPath(norm).parts
    if any(p in ("..", "") for p in parts):
        errs.append(f"Path traversal заборонено: {rel!r}")
    canon = "/".join(x for x in parts if x != ".").lower()
    if canon == "private/intake-server.php" and not allow_intake_server:
        errs.append("Перезапис private/intake-server.php заблоковано за замовчуванням (ризик підміни URL БД)")
    return errs


def preflight_check_files(
    local_root: Path,
    rel_files: list[str],
    *,
    remote_root: str,
    allow_intake_server: bool = False,
    php_exe: Path = DEFAULT_PHP,
    check_syntax: bool = True,
    chroot_test_user: bool = False,
    username: str = "",
) -> dict[str, Any]:
    errors = validate_remote_root(remote_root, chroot_test_user=chroot_test_user, username=username)
    manifest: list[dict[str, Any]] = []
    root_resolved = local_root.resolve()

    for rel in rel_files:
        p_errs = validate_rel_path(rel, allow_intake_server)
        if p_errs:
            errors.extend(p_errs)
            continue
        fp = (root_resolved / rel).resolve()
        if not fp.is_relative_to(root_resolved):
            errors.append(f"Вихід за межі local_root: {rel!r}")
            continue
        if not fp.is_file():
            errors.append(f"Файл не знайдено: {rel!r}")
            continue
        txt = fp.read_text(encoding="utf-8", errors="replace")
        if LIVE_DB_REF in txt:
            errors.append(f"{rel}: містить ідентифікатор живої БД ({LIVE_DB_REF}) — ЗАБОРОНЕНО для test.")
        for pat in SECRET_PATTERNS:
            if pat.search(txt):
                errors.append(f"{rel}: схоже на секретний ключ у файлі")
        if FORBIDDEN_RE.search(txt):
            errors.append(f"{rel}: містить заборонену лексику")
        if check_syntax:
            if fp.suffix.lower() == ".php" and php_exe.is_file():
                r = subprocess.run([str(php_exe), "-l", str(fp)], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    errors.append(f"{rel}: php -l помилка — {(r.stdout + r.stderr).strip()[:120]}")
            elif fp.suffix.lower() in (".js", ".cjs"):
                r = subprocess.run(["node", "--check", str(fp)], capture_output=True, text=True, encoding="utf-8", errors="replace")
                if r.returncode != 0:
                    errors.append(f"{rel}: node --check помилка — {(r.stderr or r.stdout).strip()[:120]}")
        manifest.append({
            "path": rel.replace("\\", "/"),
            "bytes": fp.stat().st_size,
            "sha256": sha256_file(fp),
        })

    return {"ok": len(errors) == 0, "errors": errors, "manifest": manifest}


def read_cred_file(path: Path) -> dict[str, Any] | None:
    """Читає KEY=VALUE файл за форматом ПАМЯТКА_SFTP_test_Mirohost.md (без витоку пароля)."""
    if not path.is_file():
        return None
    kv: dict[str, str] = {}
    for raw in path.read_text(encoding="utf-8-sig", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        kv[k.strip().upper()] = v.strip()
    if not kv:
        return None
    port_raw = kv.get("PORT", "22")
    try:
        port = int(port_raw)
    except ValueError:
        port = 0
    protocol = kv.get("PROTOCOL", "").lower() or ("ftp" if port == 21 else "sftp")
    chroot_val = kv.get("CHROOT", "")
    return {
        "source": f"cred_file:{path.name}",
        "host": kv.get("HOST", ""),
        "port": port,
        "username": kv.get("USER") or kv.get("USERNAME", ""),
        "password": kv.get("PASSWORD", ""),
        "protocol": protocol,
        "key_path": kv.get("KEY_PATH", ""),
        "remote_root": kv.get("REMOTE_ROOT", ""),
        "chroot": chroot_val,
    }


def read_win_credential(target: str = CRED_TARGET) -> dict[str, Any] | None:
    """Читає JSON-секрет `{host, port, username, password}` із Windows Credential Manager (без зовнішніх пакетів)."""
    if sys.platform != "win32":
        return None

    class CREDENTIALW(ctypes.Structure):
        _fields_ = [
            ("Flags", wintypes.DWORD),
            ("Type", wintypes.DWORD),
            ("TargetName", wintypes.LPWSTR),
            ("Comment", wintypes.LPWSTR),
            ("LastWritten", wintypes.FILETIME),
            ("CredentialBlobSize", wintypes.DWORD),
            ("CredentialBlob", ctypes.POINTER(ctypes.c_ubyte)),
            ("Persist", wintypes.DWORD),
            ("AttributeCount", wintypes.DWORD),
            ("Attributes", ctypes.c_void_p),
            ("TargetAlias", wintypes.LPWSTR),
            ("UserName", wintypes.LPWSTR),
        ]

    pcred = ctypes.POINTER(CREDENTIALW)()
    adv = ctypes.windll.advapi32
    if not adv.CredReadW(target, 1, 0, ctypes.byref(pcred)):
        return None
    try:
        cred = pcred.contents
        raw = bytes(cred.CredentialBlob[: cred.CredentialBlobSize])
        try:
            blob_txt = raw.decode("utf-16-le")
        except UnicodeDecodeError:
            blob_txt = raw.decode("utf-8", errors="replace")
        if blob_txt.strip().startswith("{"):
            data = json.loads(blob_txt)
            port = int(data.get("port") or 22)
            return {
                "source": f"win_credential:{target}",
                "host": str(data.get("host") or ""),
                "port": port,
                "username": str(data.get("username") or cred.UserName or ""),
                "password": str(data.get("password") or ""),
                "protocol": str(data.get("protocol") or ("ftp" if port == 21 else "sftp")).lower(),
                "key_path": str(data.get("key_path") or ""),
                "remote_root": str(data.get("remote_root") or ""),
                "chroot": str(data.get("chroot") or ""),
            }
        return {
            "source": f"win_credential:{target}",
            "host": "",
            "port": 22,
            "username": cred.UserName or "",
            "password": blob_txt,
            "protocol": "sftp",
            "key_path": "",
            "remote_root": "",
            "chroot": "",
        }
    finally:
        adv.CredFree(pcred)


def load_credentials(*, cred_file: Path | None = None, offline: bool = False) -> dict[str, Any] | None:
    """Єдина точка читання креденшалів: `--cred-file` / `DEFAULT_CRED_FILE` → Windows Credential Manager."""
    if offline:
        return None
    if cred_file is not None:
        return read_cred_file(cred_file)
    if DEFAULT_CRED_FILE.is_file():
        return read_cred_file(DEFAULT_CRED_FILE)
    return read_win_credential(CRED_TARGET)


def sanitize_cred_meta(cred: dict[str, Any] | None) -> dict[str, Any]:
    """Повертає безпечні метадані підключення БЕЗ пароля."""
    if not cred:
        return {"present": False}
    return {
        "present": True,
        "source": str(cred.get("source") or ""),
        "host": str(cred.get("host") or ""),
        "port": int(cred.get("port") or 0),
        "username": str(cred.get("username") or ""),
        "protocol": str(cred.get("protocol") or ""),
        "has_password": bool(cred.get("password")),
        "has_key": bool(cred.get("key_path")),
        "chroot": str(cred.get("chroot") or ""),
    }


def validate_credentials(cred: dict[str, Any] | None) -> list[str]:
    if not cred:
        return [
            f"Не знайдено креденшали (перевірте {DEFAULT_CRED_FILE} або Windows Credential Manager '{CRED_TARGET}')."
        ]
    errs: list[str] = []
    host = str(cred.get("host") or "").strip()
    username = str(cred.get("username") or "").strip()
    port = int(cred.get("port") or 0)
    if not host or not username:
        errs.append("У креденшалах відсутній host або username.")
    if port not in (21, 22):
        errs.append(f"Непідтримуваний порт {port!r} (очікується 21 для FTP або 22 для SFTP).")
    if _has_live_domain(host) or _has_live_domain(username):
        errs.append("Креденшали вказують на живий field-factor.com — ЗАБОРОНЕНО.")
    if not cred.get("password") and not cred.get("key_path"):
        errs.append("У креденшалах немає ні пароля, ні KEY_PATH.")
    return errs


def make_local_backup(local_root: Path, manifest: list[dict[str, Any]], backup_root: Path) -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out = backup_root / f"backup_test_sftp_{stamp}"
    out.mkdir(parents=True, exist_ok=True)
    for item in manifest:
        src = local_root / item["path"]
        dst = out / item["path"]
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def rollback_from_backup(backup_dir: Path, target_dir: Path) -> dict[str, Any]:
    mf = backup_dir / "manifest.json"
    if not mf.is_file():
        return {"ok": False, "error": f"Не знайдено {mf}"}
    manifest = json.loads(mf.read_text(encoding="utf-8"))
    restored = 0
    for item in manifest:
        rel = item["path"]
        errs = validate_rel_path(rel, allow_intake_server=False)
        if errs:
            return {"ok": False, "error": "; ".join(errs)}
        src = backup_dir / rel
        dst = target_dir / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        restored += 1
    return {"ok": True, "restored": restored}


def _remote_join(remote_root: str, rel: str) -> str:
    base = "/" + remote_root.replace("\\", "/").strip("/")
    rel_clean = rel.replace("\\", "/").lstrip("/")
    return posixpath.normpath(posixpath.join(base, rel_clean))


def _upload_via_paramiko(
    cred: dict[str, Any],
    local_root: Path,
    manifest: list[dict[str, Any]],
    remote_root: str,
    backup_dir: Path,
) -> dict[str, Any]:
    import paramiko  # type: ignore[import-not-found]

    transport = paramiko.Transport((cred["host"], int(cred["port"])))
    try:
        key_path = str(cred.get("key_path") or "").strip()
        if key_path:
            pkey = paramiko.PKey.from_private_key_file(key_path) if hasattr(paramiko.PKey, "from_private_key_file") else paramiko.RSAKey.from_private_key_file(key_path)
            transport.connect(username=cred["username"], pkey=pkey)
        else:
            transport.connect(username=cred["username"], password=cred["password"])
        sftp = paramiko.SFTPClient.from_transport(transport)
        if sftp is None:
            return {"ok": False, "error": "Не вдалося відкрити SFTP-сесію."}
        try:
            remote_backup = backup_dir / "remote_prev"
            uploaded: list[dict[str, Any]] = []
            for item in manifest:
                rel = item["path"]
                rpath = _remote_join(remote_root, rel)
                rdir = posixpath.dirname(rpath)
                # Створюємо відсутні підтеки
                cur = ""
                for part in [p for p in rdir.split("/") if p]:
                    cur += "/" + part
                    try:
                        sftp.stat(cur)
                    except OSError:
                        sftp.mkdir(cur)
                # Бекап попередньої версії (якщо файл існує)
                try:
                    st = sftp.stat(rpath)
                    dst_prev = remote_backup / rel
                    dst_prev.parent.mkdir(parents=True, exist_ok=True)
                    sftp.get(rpath, str(dst_prev))
                    if st.st_size == item["bytes"] and sha256_file(dst_prev) == item["sha256"]:
                        uploaded.append({"path": rel, "status": "unchanged"})
                        continue
                except OSError:
                    pass
                sftp.put(str(local_root / rel), rpath)
                r_after = sftp.stat(rpath)
                if r_after.st_size != item["bytes"]:
                    return {"ok": False, "error": f"Невідповідність розміру після заливки {rel}: {r_after.st_size} != {item['bytes']}"}
                uploaded.append({"path": rel, "status": "uploaded", "bytes": r_after.st_size})
            return {"ok": True, "transport": "paramiko_sftp", "items": uploaded}
        finally:
            sftp.close()
    finally:
        transport.close()


def _upload_via_openssh_key(
    cred: dict[str, Any],
    sftp_bin: str,
    local_root: Path,
    manifest: list[dict[str, Any]],
    remote_root: str,
) -> dict[str, Any]:
    key_path = Path(str(cred.get("key_path") or ""))
    if not key_path.is_file():
        return {"ok": False, "error": f"SSH-ключ не знайдено: {key_path}"}
    batch_lines: list[str] = []
    for item in manifest:
        rel = item["path"]
        lpath = str((local_root / rel).resolve()).replace("\\", "/")
        rpath = _remote_join(remote_root, rel)
        batch_lines.append(f'put "{lpath}" "{rpath}"')
    with tempfile.NamedTemporaryFile("w", suffix=".sftp", delete=False, encoding="utf-8") as tf:
        tf.write("\n".join(batch_lines) + "\n")
        batch_file = Path(tf.name)
    try:
        cmd = [
            sftp_bin,
            "-o", "BatchMode=yes",
            "-P", str(cred["port"]),
            "-i", str(key_path),
            "-b", str(batch_file),
            f"{cred['username']}@{cred['host']}",
        ]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        if r.returncode != 0:
            return {"ok": False, "error": f"OpenSSH sftp помилка (rc={r.returncode}): {(r.stderr or r.stdout).strip()[:200]}"}
        return {"ok": True, "transport": "openssh_sftp_key", "items": [{"path": i["path"], "status": "uploaded"} for i in manifest]}
    finally:
        batch_file.unlink(missing_ok=True)


def _upload_via_ftp(
    cred: dict[str, Any],
    local_root: Path,
    manifest: list[dict[str, Any]],
    remote_root: str,
    backup_dir: Path,
) -> dict[str, Any]:
    ftp_cls = ftplib.FTP_TLS if str(cred.get("protocol") or "").lower() == "ftps" else ftplib.FTP
    ftp = ftp_cls()
    try:
        ftp.connect(str(cred["host"]), int(cred["port"]), timeout=30)
        ftp.login(str(cred["username"]), str(cred["password"]))
        if isinstance(ftp, ftplib.FTP_TLS):
            ftp.prot_p()
        remote_backup = backup_dir / "remote_prev"
        uploaded: list[dict[str, Any]] = []
        for item in manifest:
            rel = item["path"]
            rpath = _remote_join(remote_root, rel)
            rdir = posixpath.dirname(rpath)
            ftp.cwd("/")
            for part in [p for p in rdir.split("/") if p]:
                try:
                    ftp.cwd(part)
                except ftplib.error_perm:
                    ftp.mkd(part)
                    ftp.cwd(part)
            fname = posixpath.basename(rpath)
            dst_prev = remote_backup / rel
            try:
                dst_prev.parent.mkdir(parents=True, exist_ok=True)
                with dst_prev.open("wb") as fh:
                    ftp.retrbinary(f"RETR {fname}", fh.write)
                if dst_prev.stat().st_size == item["bytes"] and sha256_file(dst_prev) == item["sha256"]:
                    uploaded.append({"path": rel, "status": "unchanged"})
                    continue
            except ftplib.error_perm:
                dst_prev.unlink(missing_ok=True)
            with (local_root / rel).open("rb") as fh:
                ftp.storbinary(f"STOR {fname}", fh)
            rsize = ftp.size(fname)
            if rsize is not None and rsize != item["bytes"]:
                return {"ok": False, "error": f"Невідповідність розміру після FTP-заливки {rel}: {rsize} != {item['bytes']}"}
            uploaded.append({"path": rel, "status": "uploaded", "bytes": rsize})
        return {"ok": True, "transport": "ftps" if isinstance(ftp, ftplib.FTP_TLS) else "ftp", "items": uploaded}
    finally:
        try:
            ftp.quit()
        except Exception:
            pass


def dispatch_upload(
    cred: dict[str, Any],
    sftp_bin: str | None,
    local_root: Path,
    manifest: list[dict[str, Any]],
    remote_root: str,
    backup_dir: Path,
) -> dict[str, Any]:
    port = int(cred.get("port") or 22)
    protocol = str(cred.get("protocol") or ("ftp" if port == 21 else "sftp")).lower()
    if protocol in ("ftp", "ftps") or port == 21:
        return _upload_via_ftp(cred, local_root, manifest, remote_root, backup_dir)
    if cred.get("key_path") and sftp_bin:
        return _upload_via_openssh_key(cred, sftp_bin, local_root, manifest, remote_root)
    if importlib.util.find_spec("paramiko") is not None:
        return _upload_via_paramiko(cred, local_root, manifest, remote_root, backup_dir)
    return {
        "ok": False,
        "error": (
            "Для SFTP (порт 22) із паролем не знайдено paramiko і не задано KEY_PATH. "
            "Варіанти: (1) встановити `paramiko`, (2) вказати `KEY_PATH` у файлі креденшалів для OpenSSH `sftp -b`, "
            "або (3) використати `PORT=21` / `PROTOCOL=ftps` за ПАМЯТКА_SFTP_test_Mirohost.md."
        ),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail-closed SFTP/FTP деплой на test.field-factor.com.")
    ap.add_argument("--local-root", type=Path, required=False)
    ap.add_argument("--remote-root", default=None)
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--allow-intake-server", action="store_true")
    ap.add_argument("--cred-file", type=Path, default=None)
    ap.add_argument("--chroot-test-user", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--offline-plan", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--no-syntax-check", action="store_true")
    ap.add_argument("--rollback", type=Path, default=None)
    ap.add_argument("--backup-dir", type=Path, default=Path("tmp/sftp_backups"))
    ap.add_argument("--php", type=Path, default=DEFAULT_PHP)
    args = ap.parse_args(argv)

    cred = load_credentials(cred_file=args.cred_file, offline=args.offline_plan)
    chroot_on = bool(
        args.chroot_test_user
        or (cred and str(cred.get("chroot") or "").strip().lower() == "test.field-factor.com")
    )
    username = str((cred or {}).get("username") or "")
    remote_root = args.remote_root or (str((cred or {}).get("remote_root") or "").strip() or DEFAULT_REMOTE_ROOT)
    sftp_bin = shutil.which("sftp")

    if args.rollback:
        if args.apply:
            c_errs = validate_credentials(cred) + validate_remote_root(remote_root, chroot_test_user=chroot_on, username=username)
            if c_errs:
                print(json.dumps({"ok": False, "errors": c_errs, "credentials": sanitize_cred_meta(cred)}, ensure_ascii=False, indent=2))
                return 1
            mf = args.rollback / "manifest.json"
            if not mf.is_file():
                print(json.dumps({"ok": False, "error": f"Не знайдено {mf}"}, ensure_ascii=False))
                return 1
            manifest = json.loads(mf.read_text(encoding="utf-8"))
            src_root = (args.rollback / "remote_prev") if (args.rollback / "remote_prev").is_dir() else args.rollback
            res = dispatch_upload(cred, sftp_bin, src_root.resolve(), manifest, remote_root, args.backup_dir)  # type: ignore[arg-type]
            res["credentials"] = sanitize_cred_meta(cred)
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0 if res.get("ok") else 1
        if not args.local_root:
            print(json.dumps({"ok": False, "error": "Для --rollback потрібен --local-root"}, ensure_ascii=False))
            return 2
        res = rollback_from_backup(args.rollback.resolve(), args.local_root.resolve())
        print(json.dumps(res, ensure_ascii=False))
        return 0 if res.get("ok") else 1

    if not args.local_root:
        print(json.dumps({"ok": False, "error": "Потрібен --local-root"}, ensure_ascii=False))
        return 2

    rel_files = list(args.files)
    check = preflight_check_files(
        args.local_root,
        rel_files,
        remote_root=remote_root,
        allow_intake_server=args.allow_intake_server,
        php_exe=args.php,
        check_syntax=not args.no_syntax_check,
        chroot_test_user=chroot_on,
        username=username,
    )
    cred_meta = {"skipped_offline": True} if args.offline_plan else sanitize_cred_meta(cred)
    result: dict[str, Any] = {
        "mode": "apply" if args.apply else "dry-run",
        "remote_root": remote_root,
        "chroot_test_user": chroot_on,
        "sftp_binary": sftp_bin or "",
        "paramiko_installed": importlib.util.find_spec("paramiko") is not None,
        "credentials": cred_meta,
        "credential_manager": f"{CRED_TARGET}: {'skipped_offline' if args.offline_plan else ('present' if cred else 'missing')}",
        **check,
    }
    if not check["ok"]:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    if not args.apply:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    c_errs = validate_credentials(cred)
    if c_errs:
        result["ok"] = False
        result["errors"] = c_errs
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    backup_path = make_local_backup(args.local_root.resolve(), check["manifest"], args.backup_dir)
    result["backup"] = str(backup_path)
    tx = dispatch_upload(cred, sftp_bin, args.local_root.resolve(), check["manifest"], remote_root, backup_path)  # type: ignore[arg-type]
    result["transfer"] = tx
    if not tx.get("ok"):
        result["ok"] = False
        result["errors"] = [str(tx.get("error") or "Помилка передачі.")]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    result["ok"] = True
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
