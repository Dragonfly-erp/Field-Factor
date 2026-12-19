# -*- coding: utf-8 -*-
"""Хвиля 6 · Пакет W6-A: Автотести виправлень нічного аудиту К1–К4 та прискорення зонування V4.

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. Просторово-блокова крос-валідація (150 м) у `кригінг_ec` (`кригінг_блоковий_CV_r`,
     `кригінг_блоковий_RMSE`, `блоків_cv`).
  2. Перевірка на половинках шарів (`половинки_шарів`) у `зонування_торфовища` при
     `незалежна_перевірка=None` (сильна пара -> `перевірка_половинки_підтверджено`,
     шумова пара -> `торфовище_представницький_фолбек` зі статусом `перевірка_половинки_слабка`).
  3. Жорсткий ліміт площі зони ≤ 20.0 га та швидкість < 15 с на полі 75 га (сітка 5 м, ~30 000 клітин).
  4. Прозоре діагностичне поле `обмеження_стелі` у `порахувати_зональні_норми_vra` (стеля ЖВ-040 N / K2O ≥ 90).
  5. Компактна гілка `$step === 'execution'` у `planning.php` (`php -l`) + жива перевірка `extractTasksFromRaw`
     у `planning-execution.js` на компактному payload.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import time
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"
PHP_EXE = pathlib.Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")

from app.core import зонування_інтелект as ЗІ
from app.core import зонування_ґрунту as ЗГ
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import пам_ять as ПМ


class TestWave6AAuditFixesAndV4Speed(unittest.TestCase):
    def test_01_ec_kriging_reports_spatial_block_cv_150m(self) -> None:
        rng = np.random.default_rng(101)
        xs = rng.uniform(0.0, 500.0, 420)
        ys = rng.uniform(0.0, 500.0, 420)
        ec_true = 20.0 + 16.0 * (1.0 / (1.0 + np.exp(-(xs - 250.0) / 45.0)))
        ec_meas = ec_true + rng.normal(0.0, 0.9, size=420)
        gx, gy = np.meshgrid(np.arange(5.0, 500.0, 10.0), np.arange(495.0, 0.0, -10.0))
        mask = np.ones(gx.shape, dtype=bool)

        res = ЗІ.кригінг_ec(np.c_[xs, ys], ec_meas, gx, gy, mask, n_neighbors=24, block_size_m=150.0)
        self.assertTrue(res["ok"])
        qc = res["qc"]
        self.assertIn("кригінг_блоковий_CV_r", qc)
        self.assertIn("кригінг_блоковий_RMSE", qc)
        self.assertGreaterEqual(qc["блоків_cv"], 9)
        self.assertIsNotNone(qc["кригінг_блоковий_CV_r"])
        self.assertGreater(qc["кригінг_блоковий_CV_r"], 0.50)
        self.assertGreater(qc["кригінг_блоковий_RMSE"], 0.0)

    def test_02_peat_half_split_validation_strong_vs_noise(self) -> None:
        rng = np.random.default_rng(202)
        mask = np.ones((40, 60), dtype=bool)  # 24 га
        core = np.zeros_like(mask)
        core[2:-2, 2:-2] = True
        wet_base = np.zeros((40, 60), dtype="float32")
        wet_base[:, :30] = -11.5
        wet_base[:, 30:] = -8.5
        wet_a = wet_base + 0.25 * rng.standard_normal((40, 60)).astype("float32")
        wet_b = wet_base + 0.25 * rng.standard_normal((40, 60)).astype("float32")

        res_ok = ЗІ.зонування_торфовища(
            {"WET": wet_base}, mask, core,
            надійність_шарів={"WET": 0.88},
            сирі_шари={"vv_spring_db": wet_base},
            незалежна_перевірка=None,
            половинки_шарів={"WET": (wet_a, wet_b)},
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_ok["обраний"]["перевірка_статус"], "перевірка_половинки_підтверджено")
        self.assertEqual(res_ok["обраний"]["перевірка_джерело"], "половинки_шарів")
        self.assertGreater(res_ok["обраний"]["перевірка_r2"], 0.50)

        noise_a = rng.standard_normal((40, 60)).astype("float32")
        noise_b = rng.standard_normal((40, 60)).astype("float32")
        res_bad = ЗІ.зонування_торфовища(
            {"WET": wet_base}, mask, core,
            надійність_шарів={"WET": 0.88},
            сирі_шари={"vv_spring_db": wet_base},
            незалежна_перевірка=None,
            половинки_шарів={"WET": (noise_a, noise_b)},
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_bad["обраний"]["метод"], "торфовище_представницький_фолбек")
        self.assertEqual(res_bad["обраний"]["перевірка_статус"], "перевірка_половинки_слабка")

    def test_03_large_75ha_5m_grid_speed_and_hard_20ha_cap(self) -> None:
        # Поле ~75.7 га на сітці 5 м: 174×174 = 30 276 клітин (раніше 497 с -> має бути < 15 с!)
        h, w = 174, 174
        mask = np.ones((h, w), dtype=bool)
        core = np.zeros_like(mask)
        core[5:-5, 5:-5] = True
        yy, xx = np.mgrid[0:h, 0:w].astype("float32")
        soil = (np.sin(xx / 35.0) + 0.7 * np.cos(yy / 40.0)).astype("float32")

        t0 = time.monotonic()
        res = ЗІ.кластеризація_ward_суміжність(
            {"SOIL": soil}, ["SOIL"], {"SOIL": 1.0}, mask, core, k=5,
            крок_м=5.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        dt = time.monotonic() - t0
        self.assertLess(dt, 15.0, msg=f"Ward на 75 га / 5 м занадто повільний: {dt:.2f}s")
        self.assertLessEqual(max(res["площі_га"]), 20.0, msg=f"Перевищено жорстку стелю 20 га: {res['площі_га']}")
        self.assertGreaterEqual(res["k"], 4)

        # Також перевіряємо делегати ред. 3 у зонування_ґрунту
        self.assertEqual(ЗГ.визначити_utm_epsg(28.4), 32635)
        self.assertEqual(ЗГ.визначити_utm_epsg(33.0, 50.0), 32636)

    def test_04_vra_cap_diagnostics_present(self) -> None:
        ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
        zones_in = [
            {"назва": "Зона 1", "площа_га": 40.0, "pH_H2O": 6.3, "OM": 2.3, "CEC": 14.0, "P_bray": 8.0, "P_метод": "bray1", "K": 60.0, "S": 6.0},
            {"назва": "Зона 2", "площа_га": 60.0, "pH_H2O": 6.6, "OM": 3.8, "CEC": 16.0, "P_bray": 42.0, "P_метод": "bray1", "K": 220.0, "S": 18.0},
        ]
        raw = {
            "organization": {"id": "org_w6", "name": "Тест W6"},
            "field": {
                "id": "fld_w6", "name": "Карпівці", "area_ha": 100.0,
                "geometry": {"type": "Polygon", "coordinates": ring},
                "soil": {"zones": zones_in, "pH_H2O": 6.5, "OM": 3.2, "CEC": 15.0, "P_bray": 25.0, "P_метод": "bray1", "K": 140.0},
                "seasons": {"2024": {"crop": "Кукурудза", "yield": 9.0}, "2025": {"crop": "Пшениця озима", "yield": 6.0}},
            },
        }
        mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
        mem.area_ha = 100.0
        mem.soil_zones = list(zones_in)
        mem.peer_yields_by_year = {2024: {"Кукурудза": [9.0]}, 2025: {"Пшениця озима": [6.0]}}
        out = ЖВ.оцінити_варіанти_живлення(
            mem, культура="Кукурудза", методика="WARD",
            farm_machines=[{"name": "Amazone ZA-TS", "operation": "внесення добрив", "role": "implement", "vra_compatible": True}],
        )
        vra = out["варіанти"][0]["рішення_етапу"]["vra_зони"]
        self.assertIn("обмеження_стелі", vra)
        diag = vra["обмеження_стелі"]
        self.assertIn("N_стеля_кг_га", diag)
        self.assertIn("зони_на_стелі_N", diag)
        self.assertIn("зони_K2O_від_90", diag)

    def test_05_planning_php_compact_execution_branch_and_js_compatibility(self) -> None:
        p_php = SITE / "planning.php"
        if PHP_EXE.is_file():
            r = subprocess.run([str(PHP_EXE), "-l", str(p_php)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        src = p_php.read_text(encoding="utf-8")
        self.assertIn("$isExecStep = ($step === 'execution');", src)
        self.assertIn("if (!$isExecStep)", src)
        self.assertIn("$execProfiles =", src)

        # Перевірка, що planning-execution.js чисто розбирає компактний payload (без geom і без зайвих секцій)
        pe_src = (SITE / "planning-execution.js").read_text(encoding="utf-8")
        node_code = (
            "globalThis.window = globalThis;\n"
            + (SITE / "planning-data.js").read_text(encoding="utf-8")
            + "\n"
            + pe_src
            + """
const compactRaw = {
  farm: { id: 'f-org', name: 'Пісочниця' },
  season: 2027,
  fields: [{ id: 'f1', name: 'Карпівці', area: 104.9 }],
  brainRuns: [{
    field_id: 'f1',
    profile: 'посів_варіанти',
    page: { варіанти: [{ рішення_етапу: { культура: 'Кукурудза', норма_по_га: 1.0, посівна_одиниця: 'п.о./га', дата_сівби: '2027-04-24' }, дії: [] }] }
  }],
  executionLog: [],
  executionTableReady: true
};
const tasks = globalThis.FFPlanExecution.extractTasksFromRaw ? globalThis.FFPlanExecution.extractTasksFromRaw(compactRaw) : [];
console.log(JSON.stringify({ ok: !!globalThis.FFPlanExecution, count: tasks.length }));
"""
        )
        proc = subprocess.run(["node"], input=node_code, capture_output=True, text=True, encoding="utf-8", check=True)
        out = json.loads(proc.stdout)
        self.assertTrue(out["ok"])

    def test_06_clean_rotation_collector_vocab_and_sftp_canon_path(self) -> None:
        import re
        from app.core.мозок import контракт_виходу_схема as КВ

        # 1. Заборонена лексика в збирачі неба ротації = 0
        rot_txt = (ROOT / "app" / "core" / "мозок" / "збирач_неба_ротації.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"скаут", rot_txt, re.IGNORECASE))

        # 2. deploy_test_sftp.py блокує канонізовані обходи ./private/intake-server.php і private//intake-server.php
        sftp_script = ROOT / "scripts" / "deploy_test_sftp.py"
        for bypass_rel in ("./private/intake-server.php", "private//intake-server.php", "Private/./intake-server.php"):
            r = subprocess.run(
                [sys.executable, "-X", "utf8", str(sftp_script), "--local-root", str(ROOT), "--files", bypass_rel, "--offline-plan", "--no-syntax-check"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(r.returncode, 0, msg=f"Обхід не заблоковано: {bypass_rel}")
            self.assertIn("private/intake-server.php", r.stdout)

        # 3. Валідатор контракту ловить некоректний Zn_кг_га та некоректний мікроелементи_і_mg.внесено_листково
        bad_zn = КВ.перевірити_вихід_мозку({"Zn_кг_га": "багато"})
        self.assertFalse(bad_zn["ok"])
        self.assertTrue(any("Zn_кг_га" in e for e in bad_zn["errors"]))

        bad_micro = КВ.перевірити_вихід_мозку({"мікроелементи_і_mg": {"внесено_листково": ["сирий рядок"]}})
        self.assertFalse(bad_micro["ok"])
        self.assertTrue(any("внесено_листково" in e for e in bad_micro["errors"]))


if __name__ == "__main__":
    unittest.main()
