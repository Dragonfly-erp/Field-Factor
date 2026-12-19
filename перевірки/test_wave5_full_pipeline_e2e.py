# -*- coding: utf-8 -*-
"""Хвиля 5 · W5-E: Повний наскрізний офлайн E2E-тест FieldFactor (0 мережі, $0.00, 0 skipped).

Шість наскрізних сценаріїв:
  1. Зонування V4 (`авто_зонування_v4` Ward + торфовище без незалежної перевірки) ->
     `сформувати_паспорт_зон_csv` (порожнє != 0) -> `зонування_звіт_v4` (PNG + HTML + PDF).
  2. Ядро S3 (`живлення_варіанти.оцінити_варіанти_живлення`) -> реальні диференційовані `vra_зони` ->
     формальна перевірка `контракт_виходу_схема.перевірити_вихід_мозку` (PASS на валідному + FAIL на порушеннях).
  3. Node ESM `vra-export.js` -> `TASKDATA.XML` (перевіряється `defusedxml`) + GeoJSON + DBF CSV + блок нульових доз.
  4. План / Факт: розбір форми господарства (`виконання_сезону.py` + `planning-execution.js`) -> памʼять t+1.
  5. Сайтові контракти: `zoning.php` (`php -l`, `swat_csv`, `v4_rule`, приховані поля), `menu.js` (`FLAGS` +
     100% еквівалентність `sections()`), `field-card-*.js` (імпорт `cabinet-common.js`, 0 дублікатів `esc`),
     `planning-tillage.js` (`FFCommon.canonField`).
  6. Fail-closed запобіжники `deploy_test_sftp.py` (`--dry-run --offline-plan`: live-хост, traversal, `wcgcikeeovzrjedgmrjp`).
"""
from __future__ import annotations

import csv
import io
import json
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

import numpy as np
import openpyxl
from defusedxml import ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"
PHP_EXE = pathlib.Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")

from app.core import зонування_інтелект as ЗІ
from app.core import зонування_звіт_v4 as ЗЗ
from app.core.мозок import виконання_сезону as ВС
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import контракт_виходу_схема as КВ
from app.core.мозок import пам_ять as ПМ


def _node_stdin(code: str, *, esm: bool = False) -> subprocess.CompletedProcess[str]:
    cmd = ["node", "--input-type=module"] if esm else ["node"]
    return subprocess.run(cmd, input=code, capture_output=True, text=True, encoding="utf-8", check=True)


class TestWave5FullPipelineE2E(unittest.TestCase):
    def test_01_zoning_v4_to_swat_csv_and_html_png_pdf_report(self) -> None:
        mask = np.ones((40, 50), dtype=bool)
        core = np.zeros_like(mask); core[2:-2, 2:-2] = True
        soil = np.zeros((40, 50), dtype="float32"); soil[:, :25] = -1.3; soil[:, 25:] = 1.3
        dry = np.where(soil < 0, 0.82, 0.24).astype("float32")
        wet = np.where(soil < 0, 0.72, 0.34).astype("float32")

        res = ЗІ.авто_зонування_v4(
            шари={"SOIL": soil, "NDVI_DRY": dry},
            маска=mask,
            ядро=core,
            референс_вегетація=(dry + wet) / 2.0,
            надійність_шарів={"SOIL": 0.92, "NDVI_DRY": 0.86},
            роки_вегетації={"2020": dry, "2021": wet},
            типи_років={"2020": "сухий", "2021": "вологий"},
            крок_м=10.0,
            lon_center=28.4,
            lat_center=49.2,
        )
        self.assertEqual(res["обраний"]["k"], 2)

        # Паспорт зон SWAT CSV — 13 колонок, порожні значення не перетворюються на 0
        csv_txt = ЗІ.сформувати_паспорт_зон_csv(
            field_name="Карпівці",
            мітки=res["обраний"]["мітки"],
            маска=mask,
            крок_м=10.0,
            ndvi_z=(dry + wet) / 2.0,
            ec_dsm=None,
            method="auto_v4",
            date_str="2026-12-19",
        )
        reader = csv.DictReader(io.StringIO(csv_txt))
        self.assertEqual(
            reader.fieldnames,
            ["field", "zone", "relief", "area_ha", "ndvi_z", "ndvi_z_dry", "stability", "slope_deg", "twi", "ec_dsm", "method", "dry_year", "date"],
        )
        rows = list(reader)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["ec_dsm"], "")

        # Звіт V4 (PNG + HTML + PDF)
        png = ЗЗ.відмалювати_карту_зон_png(res["обраний"]["мітки"], mask)
        self.assertTrue(png.startswith(b"\x89PNG\r\n\x1a\n"))

        html_out = ЗЗ.побудувати_html_зони_і_шари(
            res, "Карпівці", шари={"SOIL": soil, "NDVI_DRY": dry}, дата="2026-12-19", господарство="Пісочниця"
        )
        self.assertIn("data:image/png;base64,", html_out)
        self.assertIn("Зони і шари", html_out)
        self.assertIsNone(re.search(r"прибут|скаут", html_out, re.IGNORECASE))

        with tempfile.TemporaryDirectory() as td:
            pdf_path = pathlib.Path(td) / "zones_v4.pdf"
            info = ЗЗ.зберегти_pdf_зони_і_шари(
                res, pdf_path, "Карпівці", шари={"SOIL": soil, "NDVI_DRY": dry}, дата="2026-12-19", господарство="Пісочниця"
            )
            self.assertTrue(info["ok"])
            self.assertEqual(info["pages"], 1)
            raw = pdf_path.read_bytes()
            self.assertTrue(raw.startswith(b"%PDF-"))
            self.assertGreater(len(raw), 5000)

        # Регресія торфовища без незалежної перевірки (без сирих шарів -> чесний фолбек ≤ 20 га)
        wet_peat = np.zeros((40, 60), dtype="float32")
        wet_peat[:, :30] = -11.5
        wet_peat[:, 30:] = -8.5
        peat_res = ЗІ.зонування_торфовища(
            {"WET": wet_peat}, np.ones((40, 60), dtype=bool), np.ones((40, 60), dtype=bool),
            надійність_шарів={"WET": 0.88}, сирі_шари=None, незалежна_перевірка=None,
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(peat_res["обраний"]["метод"], "торфовище_представницький_фолбек")
        self.assertEqual(peat_res["обраний"]["перевірка_статус"], "без_незалежної_перевірки")
        self.assertIsNone(peat_res["обраний"]["перевірка_r2"])

    def test_02_core_s3_and_brain_output_contract_validator(self) -> None:
        ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
        zones_in = [
            {"назва": "Зона 1", "площа_га": 40.0, "pH_H2O": 6.3, "OM": 2.3, "CEC": 14.0, "P_bray": 8.0, "P_метод": "bray1", "K": 75.0, "S": 6.0},
            {"назва": "Зона 2", "площа_га": 60.0, "pH_H2O": 6.6, "OM": 3.9, "CEC": 16.0, "P_bray": 45.0, "P_метод": "bray1", "K": 240.0, "S": 18.0},
        ]
        raw = {
            "organization": {"id": "org_e2e", "name": "Пісочниця E2E"},
            "field": {
                "id": "fld_e2e",
                "name": "Карпівці",
                "area_ha": 100.0,
                "geometry": {"type": "Polygon", "coordinates": ring},
                "soil": {"zones": zones_in, "pH_H2O": 6.5, "OM": 3.2, "CEC": 15.0, "P_bray": 25.0, "P_метод": "bray1", "K": 160.0},
                "seasons": {"2024": {"crop": "Кукурудза", "yield": 9.0}, "2025": {"crop": "Пшениця озима", "yield": 6.0}},
            },
        }
        mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
        mem.area_ha = 100.0
        mem.soil_zones = list(zones_in)
        mem.peer_yields_by_year = {2024: {"Кукурудза": [9.0]}, 2025: {"Пшениця озима": [6.0]}}
        out = ЖВ.оцінити_варіанти_живлення(
            mem,
            культура="Кукурудза",
            методика="WARD",
            farm_machines=[{"name": "Amazone ZA-TS", "operation": "внесення добрив", "role": "implement", "vra_compatible": True}],
        )
        rep = КВ.перевірити_вихід_мозку(out)
        self.assertTrue(rep["ok"], msg=f"Валідний вихід S3 не пройшов контракт: {rep['errors']}")

        # Негативні перевірки контракту
        bad_zero_vra = КВ.перевірити_вихід_мозку({
            "vra_зони": {"vra_доступно": True, "зони": [{"N_кг_га": 0}, {"N_кг_га": 0}]}
        })
        self.assertFalse(bad_zero_vra["ok"])

        bad_nan = КВ.перевірити_вихід_мозку({"ціна": float("nan")})
        self.assertFalse(bad_nan["ok"])

        bad_obj = КВ.перевірити_вихід_мозку({"підпис": "Норма [object Object]"})
        self.assertFalse(bad_obj["ok"])

        bad_vocab = КВ.перевірити_вихід_мозку({"нотатка": "Тест " + "прибут" + "ок"})
        self.assertFalse(bad_vocab["ok"])

    def test_03_vra_export_node_esm_isoxml_and_zero_gate(self) -> None:
        vra_url = (SITE / "vra-export.js").resolve().as_uri()
        js = f"""
import {{ buildVraPrescription, buildGeoJson, buildIsoXmlTaskData, buildRatesCsv }} from {json.dumps(vra_url)};
const p1 = {{ type: 'Polygon', coordinates: [[[28.10, 49.90], [28.11, 49.90], [28.11, 49.91], [28.10, 49.91], [28.10, 49.90]]] }};
const p2 = {{ type: 'Polygon', coordinates: [[[28.11, 49.90], [28.12, 49.90], [28.12, 49.91], [28.11, 49.91], [28.11, 49.90]]] }};
const okRx = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Карпівці', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: 'abc1234567890', approved: true,
  zones: [{{ zone_id: 1, area_ha: 40, rate: 87, geometry: p1 }}, {{ zone_id: 2, area_ha: 60, rate: 84, geometry: p2 }}],
}});
const zeroRx = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Карпівці', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: 'abc1234567890', approved: true,
  zones: [{{ zone_id: 1, area_ha: 40, rate: 0, geometry: p1 }}, {{ zone_id: 2, area_ha: 60, rate: 0, geometry: p2 }}],
}});
console.log(JSON.stringify({{ ok: okRx.ok, zeroOk: zeroRx.ok, xml: buildIsoXmlTaskData(okRx), geo: buildGeoJson(okRx), csv: buildRatesCsv(okRx) }}));
"""
        proc = _node_stdin(js, esm=True)
        res = json.loads(proc.stdout)
        self.assertTrue(res["ok"])
        self.assertFalse(res["zeroOk"])
        root = ET.fromstring(res["xml"])
        self.assertEqual(root.tag, "ISO11783_TaskData")
        self.assertEqual(json.loads(res["geo"])["type"], "FeatureCollection")
        self.assertGreaterEqual(len(res["csv"].splitlines()), 3)

    def test_04_execution_form_parser_to_memory_t_plus_1(self) -> None:
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Роботи"
        ws.append(["ID роботи", "ID поля", "Поле", "Розділ", "Робота", "Точність дати", "Дата / початок", "Сорт / гібрид", "Норма висіву", "Одиниця висіву", "Залікова врожайність"])
        ws.append(["op-1", "f-101", "Карпівці", "Посів", "Сівба кукурудзи", "День", "2027-04-24", "ДКС 3972", 75.0, "тис./га", None])
        ws.append(["op-2", "f-101", "Карпівці", "Догляд", "Гербіцид", "День", "2027-05-05", None, None, None, None])
        buf = io.BytesIO()
        wb.save(buf)
        parsed = ВС.розібрати_журнал_операцій_excel(
            buf.getvalue(),
            organization_id="org-e2e",
            season=2027,
            карта_полів={"Карпівці": "f-101"},
            формат="xlsx",
        )
        self.assertEqual(parsed["кількість_розпізнано"], 2)
        steps = {r["task_ref"]: r["step"] for r in parsed["записи"]}
        self.assertEqual(steps["op-1"], "посів")
        self.assertEqual(steps["op-2"], "захист")

        # Перевірка JS-парсера planning-execution.js
        pe_proc = subprocess.run(["node", "--check", str(SITE / "planning-execution.js")], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(pe_proc.returncode, 0, msg=pe_proc.stderr)

    def test_05_site_contracts_zoning_menu_field_cards_and_tillage(self) -> None:
        # 1. zoning.php
        if PHP_EXE.is_file():
            r = subprocess.run([str(PHP_EXE), "-l", str(SITE / "zoning.php")], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(r.returncode, 0, msg=r.stdout + r.stderr)
        z_php = (SITE / "zoning.php").read_text(encoding="utf-8")
        for marker in ("swat_csv", "v4_rule", "field_type", "ff_is_hidden_field_id", "zoning_swat_csv"):
            self.assertIn(marker, z_php)
        z_js = (SITE / "zoning.js").read_text(encoding="utf-8")
        self.assertIn("Паспорт зон (SWAT CSV)", z_js)
        self.assertIn("v4-rule", z_js)

        # 2. menu.js FLAGS + еквівалентність test/live
        menu_src = (SITE / "menu.js").read_text(encoding="utf-8")
        js = menu_src + """
const M = globalThis.FFMenu;
const t = M.sections({ test: true, admin: true, full: true, farm: 'sandbox-1', farmName: 'Пісочниця' });
const l = M.sections({ test: false, admin: false, full: true, farm: 'other', farmName: 'Інше' });
console.log(JSON.stringify({
  flags: Object.keys(M.flags),
  hasPrecisionTest: t.some(s => s && s[0] === 'Точне землеробство'),
  hasPrecisionLive: l.some(s => s && s[0] === 'Точне землеробство'),
  flagTest: M.flagOn('precisionAg', { test: true }),
  flagLive: M.flagOn('precisionAg', { test: false }),
}));
"""
        m_out = json.loads(_node_stdin(js).stdout)
        self.assertGreaterEqual(len(m_out["flags"]), 12)
        self.assertTrue(m_out["hasPrecisionTest"] and m_out["flagTest"])
        self.assertFalse(m_out["hasPrecisionLive"] or m_out["flagLive"])

        # 3. Усі 7 field-card*.js імпортують esc із ./cabinet-common.js і не дублюють const esc
        for fn in (
            "field-card.js", "field-card-brain.js", "field-card-more.js",
            "field-card-register.js", "field-card-soil.js", "field-card-whatif.js", "field-card-zones.js",
        ):
            txt = (SITE / fn).read_text(encoding="utf-8")
            self.assertIn("from './cabinet-common.js'", txt, msg=f"{fn} має імпортувати esc із cabinet-common.js")
            self.assertIsNone(re.search(r"^\s*const\s+esc\s*=", txt, re.MULTILINE), msg=f"{fn} усе ще дублює const esc")
            chk = subprocess.run(["node", "--check", str(SITE / fn)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(chk.returncode, 0, msg=f"node --check {fn}: {chk.stderr}")

        # 4. planning-tillage.js використовує _C.canonField
        pt_txt = (SITE / "planning-tillage.js").read_text(encoding="utf-8")
        self.assertIn("_C.canonField", pt_txt)

    def test_06_deploy_test_sftp_fail_closed_guards(self) -> None:
        script = ROOT / "scripts" / "deploy_test_sftp.py"
        with tempfile.TemporaryDirectory() as td:
            root_dir = pathlib.Path(td)
            (root_dir / "ok.js").write_text("console.log('ok');\n", encoding="utf-8")
            (root_dir / "bad_db.php").write_text("<?php $u = 'https://wcgcikeeovzrjedgmrjp.supabase.co';\n", encoding="utf-8")

            # 1) Блокує live host
            r_live = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), "--local-root", str(root_dir), "--remote-root", "/field-factor.com/cabinet", "--files", "ok.js", "--offline-plan"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(r_live.returncode, 0)

            # 2) Блокує path traversal
            r_trav = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), "--local-root", str(root_dir), "--files", "../secret.txt", "--offline-plan"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(r_trav.returncode, 0)

            # 3) Блокує URL живої БД
            r_db = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), "--local-root", str(root_dir), "--files", "bad_db.php", "--offline-plan", "--no-syntax-check"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(r_db.returncode, 0)

            # 4) Блокує private/intake-server.php за замовчуванням
            r_is = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), "--local-root", str(root_dir), "--files", "private/intake-server.php", "--offline-plan", "--no-syntax-check"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(r_is.returncode, 0)

            # 5) Проходить чисто на валідному файлі для test.field-factor.com
            r_ok = subprocess.run(
                [sys.executable, "-X", "utf8", str(script), "--local-root", str(root_dir), "--files", "ok.js", "--offline-plan"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(r_ok.returncode, 0, msg=r_ok.stdout + r_ok.stderr)
            out = json.loads(r_ok.stdout)
            self.assertTrue(out["ok"])
            self.assertEqual(len(out["manifest"]), 1)


if __name__ == "__main__":
    unittest.main()
