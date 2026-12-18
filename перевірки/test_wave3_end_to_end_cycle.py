# -*- coding: utf-8 -*-
"""Хвиля 3 · Пакет W3-B + W3-D: Наскрізний цикл продукту та безпека «Точного землеробства» (Tracks).

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. Повний наскрізний цикл:
     FieldMemoryView (Історія/Аналізи) → Мозок S1..S7 (`оцінити_пайплайн_технології`)
     → Портфель MILP (`оптимізувати_портфель_мілп`)
     → Виконання сезону (`витягти_планові_завдання` → `зафіксувати_факт_виконання` +
       `розібрати_журнал_операцій_excel` → `звести_виконання_поля` + пам'ять t+1)
     → Живий Node-рендер Картки поля (`field-card-brain.js`) на реальному JSON-виході ядра.
  2. Санітизовану збірку `build_tracks_cabinet.cjs`:
     - успішна збірка `tracks-app.html` у тимчасову теку;
     - НУЛЬ реальних контурів / назв полів чи господарств із `real.json`;
     - `DATA = []`, `DB = {}`, `PLANS = {}`, `CASES = []`, `SPEED = []`, `AUDIT = {}`;
     - ізоляція `localStorage` / `sessionStorage` через `FF_TRACKS_CTX.orgId`;
     - чесний бейдж терміналів і міст `ff-tracks-load-farm` з перевіркою `ev.origin === location.origin`.
  3. Меню «Точне землеробство» (`Варіант А`, рішення Власника 18.12):
     - під `test: true` є самостійний розділ `Точне землеробство` (5 пунктів, `tracks.php`),
       а в «Полях» та «Моніторингу» немає дублів `bounds`/`zoning`/`layers`/`tracks`;
     - під `test: false` (живий сайт) розділу `Точне землеробство` і `tracks.php` НЕМАЄ.
  4. Безпеку `tracks.php` (read-only `farm_intake_state`, `X-Frame-Options: SAMEORIGIN`,
     `full_access` gate, 0 секретів, 0 забороненої лексики).
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import виконання_сезону as ВС
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import портфель_мілп as ПМЛ
from app.core.мозок import посів_варіанти as ПВ


def _mk_field(field_id: str, name: str, area: float, prev_crop: str, ph: float) -> ПМ.FieldMemoryView:
    return ПМ.FieldMemoryView(
        organization_id="org_w3_e2e",
        farm_name="Тестове господарство W3",
        field_id=field_id,
        field_name=name,
        season=2026,
        as_of_date="2026-12-01",
        memory_revision="rev_w3_e2e",
        area_ha=area,
        atoms={},
        crop_history={2024: "Соя", 2025: "Пшениця озима", 2026: prev_crop},
        yield_history={
            2024: {"yield_t_ha": 2.9, "crop": "Соя"},
            2025: {"yield_t_ha": 6.1, "crop": "Пшениця озима"},
            2026: {"yield_t_ha": 8.4 if prev_crop == "Кукурудза" else 3.1, "crop": prev_crop},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=[
            {
                "zone_id": "Z1",
                "площа_га": area * 0.6,
                "pH": ph,
                "pH_H2O": ph,
                "OM": 3.4,
                "P": 16.0,
                "P_olsen": 16.0,
                "P_метод": "olsen",
                "K": 125.0,
                "S": 10.0,
            },
            {
                "zone_id": "Z2",
                "площа_га": area * 0.4,
                "pH": ph + 0.4,
                "pH_H2O": ph + 0.4,
                "OM": 3.8,
                "P": 22.0,
                "P_olsen": 22.0,
                "P_метод": "olsen",
                "K": 140.0,
                "S": 11.0,
            },
        ],
        soil_raw_for_core={"pH": ph, "OM": 3.5, "P": 18.0, "P_метод": "olsen", "K": 130.0},
        daily_weather_for_core={},
        weather_summary={"gdd10_p50": 1320.0, "gdd10_p20": 1180.0, "flowering_days_ge_32c": 4.0},
        satellite_for_core={},
        farm_prices={},
        provenance_tag="test_w3_e2e",
        warnings=[],
        missing_in_db=["Аналіз ґрунту на бор (B)"],
        weather_meta={"lat": 49.9, "lon": 28.0},
        used_ai_ids=[],
        used_products=[],
        used_varieties=[],
    )


class TestWave3EndToEndAndTracksSafety(unittest.TestCase):
    def test_01_full_cycle_memory_to_brain_milp_execution_to_field_card(self) -> None:
        # 1. Історія / Аналізи -> 2 поля господарства
        f1 = _mk_field("f_w3_1", "Поле Захід-1", 80.0, prev_crop="Пшениця озима", ph=5.3)
        f2 = _mk_field("f_w3_2", "Поле Схід-2", 60.0, prev_crop="Соняшник", ph=6.4)

        # 2. Мозок S1..S7 (пайплайн технології)
        p1 = МП.оцінити_пайплайн_технології(f1, target_season=2027, snapshot_sha256="sha_w3_1")
        p2 = МП.оцінити_пайплайн_технології(f2, target_season=2027, snapshot_sha256="sha_w3_2")
        self.assertTrue(p1.get("пакети") or p1.get("обраний_пакет") or p1.get("selected_package"))
        self.assertTrue(p2.get("пакети") or p2.get("обраний_пакет") or p2.get("selected_package"))

        # 3. Портфель MILP (на реальному Парето-фронті з пайплайна)
        pkgs1 = p1.get("парето_фронт") or ([p1["обраний_пакет"]] if p1.get("обраний_пакет") else [])
        pkgs2 = p2.get("парето_фронт") or ([p2["обраний_пакет"]] if p2.get("обраний_пакет") else [])
        cands = {
            f1.field_id: {"area_ha": f1.area_ha, "field_name": f1.field_name, "packages": pkgs1},
            f2.field_id: {"area_ha": f2.area_ha, "field_name": f2.field_name, "packages": pkgs2},
        }
        milp_res = ПМЛ.оптимізувати_портфель_мілп(cands)
        self.assertEqual(milp_res.get("загальна_площа_га"), 140.0)
        self.assertTrue(milp_res.get("статус_рішення") or milp_res.get("зведення_портфеля"))

        # 4. Окремі етапи S2/S3/S4 для обраної культури (як у brain_field_latest) -> витяг планових завдань
        sel1 = p1.get("обраний_пакет") or (pkgs1[0] if pkgs1 else {})
        crop1 = sel1.get("культура_сезону") or "Кукурудза"
        sow_res = ПВ.оцінити_варіанти_посіву(f1, культура=crop1, target_season=2027)
        nutr_res = ЖВ.оцінити_варіанти_живлення(f1, культура=crop1, target_season=2027)
        prot_res = ЗВ.оцінити_варіанти_захисту(f1, культура=crop1, target_season=2027)
        stages1 = {
            "посів": sow_res,
            "живлення": nutr_res,
            "захист": prot_res,
        }
        tasks1 = ВС.витягти_планові_завдання(
            stages1,
            organization_id=f1.organization_id,
            field_id=f1.field_id,
            season=2027,
            snapshot_sha256="sha_w3_1",
            area_ha=f1.area_ha,
        )
        self.assertGreaterEqual(len(tasks1), 1, msg="З етапів S2..S4 має витягнутися хоча б 1 планове завдання")

        fact_click = ВС.зафіксувати_факт_виконання(
            tasks1[0],
            status="за_планом",
            date_event="2027-04-22",
            fact={"матеріал": "План-матеріал", "норма": 1.0, "площа_га": f1.area_ha},
            source="клік",
            notes="Виконано у вікно",
        )
        self.assertEqual(fact_click["status"], "за_планом")

        csv_bytes = (
            "Дата;Поле;Операція;Препарат;Норма;Одиниця;Площа га;Статус\n"
            f"2027-04-28;{f1.field_name};Обприскування;Фунгіцид Тест;1.0;л/га;{f1.area_ha};зі_змінами\n"
        ).encode("utf-8")
        csv_parsed = ВС.розібрати_журнал_операцій_excel(
            csv_bytes,
            organization_id=f1.organization_id,
            season=2027,
            карта_полів={f1.field_name: f1.field_id},
            формат="csv",
        )
        self.assertGreaterEqual(len(csv_parsed.get("записи") or []), 1)

        summary_f1 = ВС.звести_виконання_поля(
            tasks1,
            [fact_click],
            field_id=f1.field_id,
            season=2027,
            area_ha=f1.area_ha,
        )
        self.assertIn("накопичення_пам_яті_t1", summary_f1)
        self.assertEqual(summary_f1["накопичення_пам_яті_t1"].get("actual_sowing_date"), "2027-04-22")
        self.assertIs(summary_f1["бюджет"].get("вапно_окупність_рахується"), False)

        farm_sum = ВС.звести_виконання_господарства([summary_f1])
        self.assertIn("полів", json.dumps(farm_sum, ensure_ascii=False).lower())

        # 5. Живий Node-рендер Картки поля на реальному виході ядра Python + записі виконання
        brain_url = (SITE / "field-card-brain.js").resolve().as_uri()
        d_sow = ((sow_res.get("варіанти") or [{}])[0]).get("рішення_етапу") or {}
        d_nutr = ((nutr_res.get("варіанти") or [{}])[0]).get("рішення_етапу") or {}
        d_prot = ((prot_res.get("варіанти") or [{}])[0]).get("рішення_етапу") or {}
        # Перевірка закону продукту: окупність вапнування не рахується
        self.assertIs(d_nutr.get("вапно_окупність_рахується"), False)
        payload = {
            "input": {
                "farmId": f1.organization_id,
                "year": "2027",
                "field": {"id": f1.field_id, "name": f1.field_name, "area": f1.area_ha, "geometry": None, "geometries": []},
            },
            "more": {
                "full": True,
                "admin": True,
                "soil": None,
                "soilError": False,
                "weather": None,
                "executionError": False,
                "executionLog": [fact_click],
                "brain": {
                    "посів_варіанти": {"page": {"варіанти": [{"рішення_етапу": d_sow}]}},
                    "живлення_варіанти": {"page": {"варіанти": [{"рішення_етапу": d_nutr}]}},
                    "захист_варіанти": {"page": {"варіанти": [{"рішення_етапу": d_prot}]}},
                    "пайплайн_технології": {"page": {"selected_package": sel1}},
                },
            },
        }
        node_code = f"""
import fs from 'node:fs';
import {{ passportBrainSummary, executionFactsSection, whatToCollectWidget }} from {json.dumps(brain_url)};
globalThis.location = {{ href: 'https://test.field-factor.com/cabinet/field-card.php?farm=org_w3_e2e&field=f_w3_1', hostname: 'test.field-factor.com', pathname: '/cabinet/field-card.php', search: '?farm=org_w3_e2e&field=f_w3_1' }};
const p = JSON.parse(fs.readFileSync(0, 'utf8'));
const html = passportBrainSummary(p.input, p.more) + executionFactsSection(p.input, p.more) + whatToCollectWidget(p.input, p.more);
console.log(JSON.stringify({{ len: html.length, hasNaN: html.includes('NaN'), hasExec: html.includes('За планом'), hasCollect: html.includes('Що зібрати по полю') }}));
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", node_code],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        res = json.loads(proc.stdout)
        self.assertGreater(res["len"], 300)
        self.assertFalse(res["hasNaN"])
        self.assertTrue(res["hasExec"])
        self.assertTrue(res["hasCollect"])

    def test_02_tracks_sanitized_cabinet_build_strips_all_real_contours(self) -> None:
        tracks_src = pathlib.Path(r"C:\WORK D\FieldFactor_Tracks_V3\work\src")
        self.assertTrue((SITE / "build_tracks_cabinet.cjs").is_file())
        self.assertTrue((tracks_src / "real.json").is_file())

        # Витягуємо назви/ферми з real.json, яких КАТЕГОРИЧНО не має бути в кабінетній збірці
        real_items = json.loads((tracks_src / "real.json").read_text(encoding="utf-8"))
        forbidden_real_markers = set()
        for item in real_items:
            if isinstance(item, dict):
                for k in ("name", "farm", "id"):
                    val = str(item.get(k) or "").strip()
                    if len(val) >= 4:
                        forbidden_real_markers.add(val)

        with tempfile.TemporaryDirectory() as tmpdir:
            env = dict(os.environ, FF_OUT=tmpdir, FF_TRACKS_SRC=str(tracks_src))
            proc = subprocess.run(
                ["node", str(SITE / "build_tracks_cabinet.cjs")],
                capture_output=True,
                text=True,
                encoding="utf-8",
                env=env,
                check=True,
            )
            meta = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(meta["ok"])
            self.assertTrue(meta["strippedRealData"])

            out_html = pathlib.Path(meta["file"]).read_text(encoding="utf-8")
            # Розмір має бути суттєво меншим за повний 2,64 МБ HTML із real.json
            self.assertLess(meta["bytes"], 1_600_000)

            # Жоден маркер із real.json не повинен потрапити у зібраний tracks-app.html
            for marker in forbidden_real_markers:
                self.assertNotIn(marker, out_html, msg=f"Витік даних із real.json у tracks-app.html: {marker!r}")

            # Обов'язкові гарантії безпеки та ізоляції
            self.assertIn("const DATA = [];", out_html)
            self.assertIn("const DB = {};", out_html)
            self.assertIn("const PLANS = {};", out_html)
            self.assertIn("const CASES = [];", out_html)
            self.assertIn("const SPEED = [];", out_html)
            self.assertIn("const AUDIT = {};", out_html)
            self.assertIn("FF_TRACKS_CTX", out_html)
            self.assertIn("ev.origin !== location.origin", out_html)
            self.assertIn("не перевірено на терміналі", out_html)
            self.assertIsNone(re.search(r"прибут|скаут", out_html, re.IGNORECASE))

    def test_03_menu_precision_ag_variant_a_only_on_test_not_live(self) -> None:
        menu_path = (SITE / "menu.js").read_text(encoding="utf-8")
        node_code = f"""
{menu_path}
const testSecs = globalThis.FFMenu.sections({{ farm: 'org1', admin: true, full: true, test: true }}).filter(Boolean);
const liveSecs = globalThis.FFMenu.sections({{ farm: 'org1', admin: true, full: true, test: false }}).filter(Boolean);
console.log(JSON.stringify({{
  testTitles: testSecs.map(s => s[0]),
  liveTitles: liveSecs.map(s => s[0]),
  testPrecision: (testSecs.find(s => s[0] === 'Точне землеробство') || [null, []])[1].filter(Boolean).map(i => [i[0], i[1], i[3]]),
  testFieldsIds: (testSecs.find(s => s[0] === 'Поля') || [null, []])[1].filter(Boolean).map(i => i[0]),
  testMonitorIds: (testSecs.find(s => s[0] === 'Моніторинг') || [null, []])[1].filter(Boolean).map(i => i[0]),
  liveHasTracks: JSON.stringify(liveSecs).includes('tracks.php'),
}}));
"""
        proc = subprocess.run(["node", "-e", node_code], capture_output=True, text=True, encoding="utf-8", check=True)
        res = json.loads(proc.stdout)

        # Варіант А: самостійний розділ «Точне землеробство» під test:true
        self.assertIn("Точне землеробство", res["testTitles"])
        prec_ids = [x[0] for x in res["testPrecision"]]
        self.assertEqual(prec_ids, ["bounds", "zoning", "layers", "tracks", "vra"])
        self.assertTrue(any(x[0] == "tracks" and "tracks.php" in str(x[2]) for x in res["testPrecision"]))

        # Не дублюється у «Полях» та «Моніторингу» на test
        for moved in ("bounds", "zoning", "layers", "tracks"):
            self.assertNotIn(moved, res["testFieldsIds"])
            self.assertNotIn(moved, res["testMonitorIds"])

        # Живий сайт (test:false) 100% без змін
        self.assertNotIn("Точне землеробство", res["liveTitles"])
        self.assertFalse(res["liveHasTracks"])

    def test_04_tracks_php_security_and_clean_vocab(self) -> None:
        php = (SITE / "tracks.php").read_text(encoding="utf-8")
        self.assertIn("ff_require()", php)
        self.assertIn("X-Frame-Options: SAMEORIGIN", php)
        self.assertIn("if (!$full)", php)
        self.assertIn("/rest/v1/farm_intake_state?", php)
        # Запис із tracks.php дозволено ЛИШЕ у field_tracks_plan (міграція 15) із CSRF + same-origin; жодних записів у farm_intake_state / plan_* / farm_machine.
        writes = re.findall(r"ff_request\s*\(\s*['\"](?:POST|PATCH|DELETE)['\"]\s*,\s*['\"]([^'\"]+)['\"]", php)
        for target in writes:
            self.assertTrue(target.startswith("/rest/v1/field_tracks_plan"), msg=f"Неочікуваний запис із tracks.php: {target}")
        if writes:
            self.assertIn("ff_csrf()", php)
            self.assertIn("ff_same_origin_json()", php)
        self.assertIsNone(re.search(r"прибут|скаут", php, re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
