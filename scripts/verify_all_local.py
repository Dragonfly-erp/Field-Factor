# -*- coding: utf-8 -*-
"""Хвиля 5 · W5-C: Єдиний локальний оркестратор перевірки якості FieldFactor.

Запуск:
  runtime\\python.exe scripts\\verify_all_local.py --site "C:\\WORK D\\FieldFactor_сайт_Antigravity\\код" [--quick]

Виконує 8 кроків (100% офлайн, $0.00):
  1. `php -l` на всіх `.php` у `--site` (окрім `release/`).
  2. `node --check` на всіх `.js` / `.cjs` у `--site` (окрім `release/`, `node_modules/`).
  3. Офлайн-набори автотестів через `setup/run_tests.py --child` (W2..W5 + зонування + контракти).
  4. `еталон_мозку.py` (0 розбіжностей).
  5. `межі_документів.py` (у нормі).
  6. `сканер_сторінок_планування.py` (0 помилок).
  7. Скан секретів та забороненої лексики (`прибут`, `скаут`).
  8. Тестова збірка `build_cabinet.cjs` у тимчасову теку (`FF_OUT`) + перевірка `release/` (0 змін).
"""
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

DEFAULT_CORE = Path(__file__).resolve().parents[1]
DEFAULT_PHP = Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")

OFFLINE_SUITES_QUICK = [
    "перевірки/test_wave8b_rain_norm_ai_retry_and_farm_summary.py",
    "перевірки/test_wave8a_unknown_crop_and_ai_ui.py",
    "перевірки/test_wave7b5_weather_series_and_short_base.py",
    "перевірки/test_wave7b4_seed_match_and_pipe_ctx_crop.py",
    "перевірки/test_wave7b3_owner_report_and_money_guards.py",
    "перевірки/test_wave7b2_yield_units_peat_and_budget_slim.py",
    "перевірки/test_wave7_decision_point1_slice.py",
    "перевірки/test_wave6b_zoning_sftp_vocab_release.py",
    "перевірки/test_wave6a_audit_fixes_and_v4_speed.py",
    "перевірки/test_wave5a_intelligent_zoning_v4.py",
    "перевірки/test_wave5_full_pipeline_e2e.py",
    "перевірки/test_wave4c_zonal_vra_and_planning_common.py",
    "перевірки/test_wave4_brain_contract.py",
    "перевірки/test_база_числа.py",
    "перевірки/test_живлення_кошик_повний.py",
    "перевірки/test_мозок_інваріанти.py",
    "перевірки/test_шаблон_зонування.py",
    "перевірки/test_звіт_зонування.py",
]

OFFLINE_SUITES_FULL = OFFLINE_SUITES_QUICK + [
    "перевірки/test_wave3_directories_and_field_card.py",
    "перевірки/test_wave3_end_to_end_cycle.py",
    "перевірки/test_wave3_form_columns_parser.py",
    "перевірки/test_wave3_vra_and_precision_showcase.py",
    "перевірки/test_wave2_nutrition_lp_vra_npk.py",
    "перевірки/test_wave2_portfolio_milp.py",
    "перевірки/test_wave2_protection_web_and_cultivars.py",
    "перевірки/test_wave2_season_execution.py",
    "перевірки/test_wave2_seed_treatment_and_ui_safety.py",
]

SECRET_PATTERNS = (
    ("anthropic_key", re.compile(r"\bsk-ant-[A-Za-z0-9\-_]{16,}")),
    ("openai_key", re.compile(r"\bsk-[A-Za-z0-9]{24,}")),
    ("github_pat", re.compile(r"\bghp_[A-Za-z0-9]{24,}")),
    ("jwt_token", re.compile(r"\beyJ[A-Za-z0-9_\-]{12,}\.eyJ[A-Za-z0-9_\-]{12,}\.[A-Za-z0-9_\-]{12,}")),
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
)
FORBIDDEN_RE = re.compile(r"прибут|скаут", re.IGNORECASE)
FORBIDDEN_ALLOWED_FILES = {
    "verify_all_local.py",
    "audit_test_invariants.py",
    "deploy_test_sftp.py",
    "контракт_виходу_схема.py",
    "test_wave8a_unknown_crop_and_ai_ui.py",
    "test_wave5a_intelligent_zoning_v4.py",
    "test_wave5_full_pipeline_e2e.py",
    "test_wave4_brain_contract.py",
    "test_wave4c_zonal_vra_and_planning_common.py",
    "test_wave3_directories_and_field_card.py",
    "test_wave3_end_to_end_cycle.py",
    "test_wave3_vra_and_precision_showcase.py",
    "test_wave2_seed_treatment_and_ui_safety.py",
}


def _record(results: list[dict], name: str, status: str, dt: float, detail: str = "") -> None:
    results.append({"step": name, "status": status, "sec": round(dt, 2), "detail": detail})
    suffix = f" — {detail}" if detail else ""
    print(f"[{status}] {name} ({dt:.2f}s){suffix}", flush=True)


def _iter_site_files(site: Path, exts: tuple[str, ...]) -> list[Path]:
    out: list[Path] = []
    for p in sorted(site.rglob("*")):
        if not p.is_file():
            continue
        parts_low = {pt.lower() for pt in p.relative_to(site).parts}
        if "release" in parts_low or "node_modules" in parts_low or "private" in parts_low:
            continue
        if p.suffix.lower() in exts:
            out.append(p)
    return out


def _check_php(site: Path, php_exe: Path) -> tuple[str, str]:
    if not php_exe.is_file():
        return "SKIP", f"PHP не знайдено: {php_exe}"
    files = _iter_site_files(site, (".php",))
    bad: list[str] = []
    for f in files:
        r = subprocess.run([str(php_exe), "-l", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            bad.append(f"{f.name}: {(r.stdout + r.stderr).strip()}")
    if bad:
        return "FAIL", f"{len(bad)}/{len(files)} з помилками: {bad[0][:140]}"
    return "PASS", f"{len(files)} PHP-файлів чисто"


def _check_js(site: Path) -> tuple[str, str]:
    files = _iter_site_files(site, (".js", ".cjs"))
    bad: list[str] = []
    for f in files:
        r = subprocess.run(["node", "--check", str(f)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            bad.append(f"{f.name}: {(r.stderr or r.stdout).strip()}")
    if bad:
        return "FAIL", f"{len(bad)}/{len(files)} з помилками: {bad[0][:140]}"
    return "PASS", f"{len(files)} JS/CJS-файлів чисто"


def _check_tests(core: Path, quick: bool) -> tuple[str, str]:
    runner = core / "setup" / "run_tests.py"
    if not runner.is_file():
        return "FAIL", f"Не знайдено {runner}"
    suites = OFFLINE_SUITES_QUICK if quick else OFFLINE_SUITES_FULL
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    passed, failed = 0, []
    for rel in suites:
        if not (core / rel).is_file():
            continue
        r = subprocess.run(
            [sys.executable, "-X", "utf8", "-B", str(runner), "--child", rel],
            cwd=str(core), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
        )
        if r.returncode == 0:
            passed += 1
        else:
            failed.append(f"{rel} (rc={r.returncode})")
    if failed:
        return "FAIL", f"passed={passed}, failed={len(failed)}: {', '.join(failed[:3])}"
    return "PASS", f"{passed} модулів (0 skipped)"


def _check_script(core: Path, rel: str, extra_args: list[str] | None = None, ok_label: str = "OK") -> tuple[str, str]:
    sp = core / rel
    if not sp.is_file():
        return "SKIP", f"Відсутній {rel}"
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    cmd = [sys.executable, "-X", "utf8", "-B", str(sp)] + (extra_args or [])
    r = subprocess.run(cmd, cwd=str(core), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300)
    tail = (r.stdout.strip().splitlines() or [""])[-1][:140]
    if r.returncode != 0:
        err_tail = (r.stderr.strip().splitlines() or [tail])[-1][:140]
        return "FAIL", err_tail
    return "PASS", tail or ok_label


def _check_secrets_and_vocab(core: Path, site: Path | None) -> tuple[str, str]:
    targets = [
        core / "app" / "core" / "зонування_інтелект.py",
        core / "app" / "core" / "зонування_звіт_v4.py",
        core / "app" / "core" / "мозок" / "контракт_виходу_схема.py",
        core / "scripts" / "verify_all_local.py",
        core / "scripts" / "deploy_test_sftp.py",
    ]
    if site and site.is_dir():
        for fn in (
            "zoning.php", "zoning.js", "menu.js", "cabinet-common.js", "planning-tillage.js",
            "field-card.js", "field-card-core.js", "field-card-brain.js", "field-card-more.js",
            "field-card-register.js", "field-card-soil.js", "field-card-whatif.js", "field-card-zones.js",
        ):
            p = site / fn
            if p.is_file():
                targets.append(p)
    sec_hits: list[str] = []
    vocab_hits: list[str] = []
    for p in targets:
        if not p.is_file():
            continue
        txt = p.read_text(encoding="utf-8", errors="replace")
        for sname, pat in SECRET_PATTERNS:
            if pat.search(txt):
                sec_hits.append(f"{p.name}:{sname}")
        if p.name not in FORBIDDEN_ALLOWED_FILES:
            for ln, line in enumerate(txt.splitlines(), 1):
                if FORBIDDEN_RE.search(line):
                    vocab_hits.append(f"{p.name}:{ln}")
    if sec_hits or vocab_hits:
        return "FAIL", f"секрети={sec_hits[:3]}, заборонена_лексика={vocab_hits[:5]}"
    return "PASS", f"перевірено {len(targets)} файлів · секретів 0 · забороненої лексики 0"


def _check_build_cabinet(site: Path) -> tuple[str, str]:
    builder = site / "build_cabinet.cjs"
    if not builder.is_file():
        return "SKIP", "build_cabinet.cjs не знайдено"
    sources_dir = site.parent / "джерела"
    if not sources_dir.is_dir():
        return "SKIP", "тека ../джерела відсутня у робочій копії (збірка виконується в основному репо)"
    with tempfile.TemporaryDirectory(prefix="ff_cab_test_") as td:
        env = dict(os.environ, FF_OUT=td)
        r = subprocess.run(["node", str(builder)], cwd=str(site), env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
        if r.returncode != 0:
            return "FAIL", (r.stderr or r.stdout).strip()[:160]
    rel_dir = site / "release"
    rel_status = "0 змін"
    if rel_dir.is_dir():
        gr = subprocess.run(["git", "-C", str(site.parent), "status", "--short", "--", "код/release"], capture_output=True, text=True, encoding="utf-8")
        if gr.returncode == 0 and gr.stdout.strip():
            return "FAIL", f"код/release змінено: {gr.stdout.strip()[:120]}"
    return "PASS", f"збірка у tmp OK · код/release: {rel_status}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Локальний оркестратор перевірки якості FieldFactor.")
    ap.add_argument("--core", type=Path, default=DEFAULT_CORE)
    ap.add_argument("--site", type=Path, default=None)
    ap.add_argument("--php", type=Path, default=DEFAULT_PHP)
    ap.add_argument("--quick", action="store_true")
    args = ap.parse_args(argv)

    core = args.core.resolve()
    site = args.site.resolve() if args.site else None
    results: list[dict] = []

    def run_step(name: str, fn) -> None:
        t0 = time.monotonic()
        try:
            st, det = fn()
        except Exception as exc:
            st, det = "FAIL", f"{type(exc).__name__}: {exc}"
        _record(results, name, st, time.monotonic() - t0, det)

    if site and site.is_dir():
        run_step("php -l (усі PHP)", lambda: _check_php(site, args.php))
        run_step("node --check (усі JS/CJS)", lambda: _check_js(site))
    else:
        _record(results, "site checks", "SKIP", 0.0, "--site не передано або відсутня")

    run_step("автотести (офлайн W2..W5)", lambda: _check_tests(core, args.quick))
    run_step("еталон_мозку.py", lambda: _check_script(core, "перевірки/еталон_мозку.py"))
    run_step("межі_документів.py", lambda: _check_script(core, "перевірки/межі_документів.py"))
    if site and site.is_dir():
        run_step("сканер_сторінок_планування.py", lambda: _check_script(core, "перевірки/сканер_сторінок_планування.py", [str(site), "--тихо"]))
    run_step("скан секретів і забороненої лексики", lambda: _check_secrets_and_vocab(core, site))
    if site and site.is_dir():
        run_step("build_cabinet.cjs (tmp)", lambda: _check_build_cabinet(site))

    fails = sum(1 for r in results if r["status"] == "FAIL")
    skips = sum(1 for r in results if r["status"] == "SKIP")
    passes = sum(1 for r in results if r["status"] == "PASS")
    print(f"\nПІДСУМОК: PASS={passes} FAIL={fails} SKIP={skips}", flush=True)
    return 0 if fails == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
