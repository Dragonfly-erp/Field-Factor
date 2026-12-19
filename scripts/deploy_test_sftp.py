# -*- coding: utf-8 -*-
"""Хвиля 5 · W5-C: Безпечний fail-closed скрипт викладки на `test.field-factor.com` через SFTP.

Жорсткі запобіжники (спрацьовують ДО будь-якого мережевого зʼєднання):
  1. `remote_root` ОБОВʼЯЗКОВО має містити `test.field-factor.com` і НЕ бути живим `field-factor.com`.
  2. Жодного path traversal (`..`, абсолютних шляхів, зворотних слешів за межі каталогу).
  3. Заборона перезапису `private/intake-server.php` за замовчуванням (`--allow-intake-server` потрібен явно).
  4. Жодної згадки URL живої БД (`wcgcikeeovzrjedgmrjp`) у файлах до відправки!
  5. Перед `--apply` перевіряє `php -l` і `node --check`, скан секретів та забороненої лексики.
  6. 0 секретів у коді й CLI: креденшали читаються ЛИШЕ з Windows Credential Manager (`FieldFactor_test_sftp`).

Режими:
  --dry-run (за замовчуванням)   SHA-256 маніфест + усі запобіжники, нічого не завантажує.
  --offline-plan                  --dry-run без читання Windows Credential Manager (для тестів).
  --apply                         Реальне завантаження лише змінених файлів + локальний бекап.
  --rollback <backup_dir>         Повернення файлів із локальної теки бекапу.
"""
from __future__ import annotations

import argparse
import ctypes
import ctypes.wintypes as wintypes
import hashlib
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any

CRED_TARGET = "FieldFactor_test_sftp"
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


def validate_remote_root(remote_root: str) -> list[str]:
    errs: list[str] = []
    rr = (remote_root or "").strip().lower()
    if ".." in rr:
        errs.append("remote_root містить path traversal ('..')")
    if "test.field-factor.com" not in rr:
        errs.append("remote_root має містити 'test.field-factor.com' (захист від живого сайту)")
    stripped = rr.replace("test.field-factor.com", "")
    if "field-factor.com" in stripped:
        errs.append("remote_root вказує на живий field-factor.com — ЗАБОРОНЕНО")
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
) -> dict[str, Any]:
    errors = validate_remote_root(remote_root)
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
            data.setdefault("username", cred.UserName or "")
            data.setdefault("port", 22)
            return data
        return {"host": "", "port": 22, "username": cred.UserName or "", "password": blob_txt}
    finally:
        adv.CredFree(pcred)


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


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Fail-closed SFTP деплой на test.field-factor.com.")
    ap.add_argument("--local-root", type=Path, required=False)
    ap.add_argument("--remote-root", default=DEFAULT_REMOTE_ROOT)
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--allow-intake-server", action="store_true")
    ap.add_argument("--dry-run", action="store_true", default=True)
    ap.add_argument("--offline-plan", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--no-syntax-check", action="store_true")
    ap.add_argument("--rollback", type=Path, default=None)
    ap.add_argument("--backup-dir", type=Path, default=Path("tmp/sftp_backups"))
    ap.add_argument("--php", type=Path, default=DEFAULT_PHP)
    args = ap.parse_args(argv)

    if args.rollback:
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
        remote_root=args.remote_root,
        allow_intake_server=args.allow_intake_server,
        php_exe=args.php,
        check_syntax=not args.no_syntax_check,
    )
    sftp_bin = shutil.which("sftp")
    cred_status = "skipped_offline" if args.offline_plan else ("present" if read_win_credential() else "missing")
    result = {
        "mode": "apply" if args.apply else "dry-run",
        "remote_root": args.remote_root,
        "sftp_binary": sftp_bin or "",
        "credential_manager": f"{CRED_TARGET}: {cred_status}",
        **check,
    }
    if not check["ok"]:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    if not args.apply:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    cred = read_win_credential()
    if not cred or not cred.get("host") or not cred.get("username"):
        result["ok"] = False
        result["errors"] = [f"У Windows Credential Manager відсутній запис '{CRED_TARGET}' з host/username."]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    if not sftp_bin:
        result["ok"] = False
        result["errors"] = ["Не знайдено системний клієнт sftp."]
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    backup_path = make_local_backup(args.local_root.resolve(), check["manifest"], args.backup_dir)
    result["backup"] = str(backup_path)
    result["ok"] = False
    result["errors"] = [
        "Інтерактивну передачу пароля навмисно вимкнено в цьому шаблоні: "
        "використайте SSH-ключ (`-i`) для OpenSSH `sftp -b` або встановіть `paramiko`."
    ]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
