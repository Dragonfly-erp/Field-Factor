# -*- coding: utf-8 -*-
"""Автотести Хвилі 14 · UI простих українських пояснень (КК-1..КК-12),
міст КК-1 → КК-12 → S7 (сушіння без подвійного рахунку й без 0 замість None),
6 споживачів `constraint_patch`, чесні джерела чисел та режим `season_calibration`.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SITE_CODE = pathlib.Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код")

from app.core.мозок import бюджет_варіанти as БВ
from app.core.мозок import живлення_лп as ЖЛп
from app.core.мозок import збирання_варіанти as ЗбВ
from app.core.мозок import контекст_плану as КП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_підбір as ПП
from app.core.мозок import посів_варіанти as ПВ
from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import ротація_варіанти as РВ
from app.core.мозок import шлюз_і_черга as ШЧ


def _make_mem(field_id: str = "W14_F1", area: float = 100.0) -> ПМ.FieldMemoryView:
    raw = {
        "organization_id": "ORG_W14",
        "field": {
            "id": field_id,
            "name": "Поле W14",
            "area_ha": area,
            "seasons": {
                "2023": {"crop": "Кукурудза", "yield": 8.0},
                "2024": {"crop": "Соя", "yield": 2.8},
                "2025": {"crop": "Пшениця озима", "yield": 5.5},
            },
        },
        "weather_zones": [],
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2026)
    mem.area_ha = area
    mem.farm_prices = {"Просо": 9000.0, "Кукурудза": 8450.0, "Пшениця озима": 8800.0, "Соя": 18000.0}
    mem.weather_meta = {"lat": 50.9}
    return mem


class TestWave14BridgeHonestyUI(unittest.TestCase):
    def test_01_harvest_calendar_applies_latitude_and_sowing_shift(self) -> None:
        cal_base = ЗбВ.побудувати_календар_жнив_господарства(
            [{"культура": "Пшениця озима", "площа_га": 80}],
            рік_плану=2027,
            сценарій_погоди="нормальний",
            lat=49.0,
            sowing_shift_days=0,
        )
        cal_north_late = ЗбВ.побудувати_календар_жнив_господарства(
            [{"культура": "Пшениця озима", "площа_га": 80}],
            рік_плану=2027,
            сценарій_погоди="нормальний",
            lat=51.0,
            sowing_shift_days=12,
        )
        self.assertEqual(cal_base["джерело_календаря"], "орієнтир_за_широтою_без_GDD")
        self.assertEqual(cal_north_late["зсув_агрозони_днів"], 4)
        self.assertEqual(
            cal_north_late["культури_календаря"][0]["старт_день"]
            - cal_base["культури_календаря"][0]["старт_день"],
            16,
        )

    def test_02_kk1_late_sow_shifts_harvest_moisture_and_drying_into_budget(self) -> None:
        mem = _make_mem()
        ctx_early = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx_early.опублікувати_стик("crop_plan", {"crop_t": "Просо", "crop_t1": "Пшениця озима"}, status="known", owner_stage="ротація", version="v1")
        ctx_early.опублікувати_стик("canopy_and_sowing", {"crop": "Просо", "sow_strategy": "early_sow_competitive"}, status="known", owner_stage="посів", version="v1")
        res_early = ЗбВ.оцінити_варіанти_збирання(mem, target_season=2027, cross_ctx=ctx_early, урожай_т_га=3.0)
        d_early = res_early["варіанти"][0]["рішення_етапу"]

        ctx_late = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx_late.опублікувати_стик("crop_plan", {"crop_t": "Просо", "crop_t1": "Пшениця озима"}, status="known", owner_stage="ротація", version="v1")
        ctx_late.опублікувати_стик(
            "canopy_and_sowing",
            {"crop": "Просо", "sow_strategy": "late_sow_stale_seedbed", "shift_sowing_window_days": 12, "prefer_earlier_maturity": False},
            status="known",
            owner_stage="посів",
            version="v1",
        )
        res_late = ЗбВ.оцінити_варіанти_збирання(mem, target_season=2027, cross_ctx=ctx_late, урожай_т_га=3.0)
        d_late = res_late["варіанти"][0]["рішення_етапу"]

        self.assertEqual(d_late["зсув_жнив_від_сівби_днів"], 12)
        self.assertGreater(d_late["вологість_входу_відс"], d_early["вологість_входу_відс"])
        self.assertLess(d_late["запас_до_дедлайну_діб"], d_early["запас_до_дедлайну_діб"])
        self.assertIsNotNone(d_late["причина_зсуву_жнив"])

        # Міст у S7 Бюджет: сушіння доходить у рішення без подвійного рахунку і без 0 замість None
        bud_res = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx_late, include_ops_in_budget=True)
        b_dec = bud_res["варіанти"][0]["рішення_етапу"]
        self.assertIn("сушіння_очікуване_грн_га", b_dec)
        self.assertIn(b_dec["сушіння_статус"], ("пораховано", "не_пораховано_без_тарифу", "не_відомо"))
        self.assertEqual(
            b_dec["сушіння_очікуване_грн_га"],
            d_late["вартість_сушіння_грн_га"],
        )

    def test_03_all_6_patch_consumers_wired_in_solvers(self) -> None:
        required_keys = (
            "avoid_taproot_on_compacted",
            "ph_carryover_flag",
            "ph_adjusted_carryover_months",
            "require_fusarium_tolerant_variety",
            "require_variety_tolerance_check",
            "require_t3_head_fungicide",
        )
        all_txt = "\n".join(
            fp.read_text(encoding="utf-8")
            for fp in (ROOT / "app" / "core" / "мозок").glob("*_варіанти.py")
        )
        for k in required_keys:
            self.assertRegex(all_txt, rf"patch\.get\([\"']{k}[\"']\)", f"Немає живого споживача для {k}")

    def test_04_honest_gdd_spread_is_none_without_daily_series(self) -> None:
        mem = _make_mem()
        mem.atoms["weather.gdd10_sum"] = ПМ.AtomRecord(
            atom_key="weather.gdd10_sum",
            value=1350.0,
            status="known",
            date_event="2026-10-01",
            date_known="2026-10-02",
            source_kind="observed",
            source_ref="test",
            unit="GDD10",
        )
        clim = ПП.порахувати_клімат_сівби(mem)
        self.assertEqual(clim["gdd10_median"], 1350.0)
        self.assertIsNone(clim["gdd10_p20"])
        self.assertIsNone(clim["gdd10_p80"])
        self.assertEqual(clim["gdd_статус_розкиду"], "лише_медіана_атома_без_ряду")

    def test_05_memory_uses_field_centroid_before_default_49N(self) -> None:
        geom = {
            "type": "Polygon",
            "coordinates": [[[28.0, 50.4], [28.2, 50.4], [28.2, 50.6], [28.0, 50.6], [28.0, 50.4]]],
        }
        c = ПМ._центроїд_геометрії(geom)
        self.assertIsNotNone(c)
        self.assertAlmostEqual(c[0], 50.48, places=2)
        self.assertAlmostEqual(c[1], 28.08, places=2)
        _, _, meta = ПМ._нормалізувати_добову_погоду(
            [{"zone_id": "Z1", "csv": "Дата;Температура середня °C\n2026-05-01;15\n"}],
            weather_zones=[{"zone_id": "Z1", "name": "Test"}],
            target_zone_id="Z1",
            field_centroid=c,
        )
        self.assertEqual(meta["et0_coord_status"], "центроїд_контуру_поля")
        self.assertFalse(meta["lat_is_default"])
        self.assertAlmostEqual(meta["lat"], 50.48, places=2)

    def test_06_mitscherlich_calibration_status_and_legume_note(self) -> None:
        res = ЖЛп.оцінити_відгук_npk_mitscherlich(
            crop_name="Соя",
            base_yield_t_ha=2.8,
            base_n_kg_ha=40.0,
            scenario_n_kg_ha=20.0,
            soil_n_no3_kg_ha=None,
            price_uah_t=18000.0,
            weather_scenario="нормальний",
        )
        self.assertEqual(res["калібрування_статус"], "не_калібровано_по_господарству")
        self.assertIn("Mitscherlich (1909)", res["джерело_теоретичної_форми"])
        self.assertIsNotNone(res["обмеження_бобових"])
        self.assertIsNone(res["різниця_база_грн_га"])

    def test_07_season_calibration_queue_mode_no_owner_rule_mutation(self) -> None:
        class _FakeGW:
            def __init__(self) -> None:
                self.finished: list[dict] = []

            def викликати(self, op: str, payload: dict | None = None):
                if op == "claim":
                    return {
                        "id": 901,
                        "reason": "вручну",
                        "organization_id": "ORG_W14",
                        "field_id": "W14_F1",
                        "season": 2026,
                        "trigger_ref": {
                            "mode": "season_calibration",
                            "actual_yield_t_ha": 5.8,
                            "actual_price_uah_t": 8900.0,
                        },
                    }
                if op == "finish":
                    self.finished.append(payload or {})
                    return {"ok": True}
                return {}

            def отримати_brain_field_latest(self, org_id: str, field_id: str, season: int | None = None):
                return {"розбір_сезону": {"page": {"сила_поля": {"урожай_т_га": 5.2}}}}

        gw = _FakeGW()
        obr = ШЧ.ОбробникЧергиМозку(gw)
        obr.оновити_знання_зі_шлюзу = lambda **kw: None  # type: ignore[method-assign]
        res = obr.обробити_одне_завдання()
        self.assertIsNotNone(res)
        self.assertEqual(res["status"], "готово")
        self.assertEqual(len(gw.finished), 1)
        body = json.loads(gw.finished[0]["message"])
        self.assertTrue(body["потребує_підтвердження_консультанта"])
        self.assertFalse(body["автозміна_правил_власника"])
        self.assertEqual(body["цільова_таблиця"], "plan_calibration_decision")

    def test_08_ui_js_syntax_and_clean_ukrainian_cross_context_texts(self) -> None:
        if not SITE_CODE.exists():
            self.skipTest("немає теки сайту Antigravity")
        js_files = [
            "planning-data.js",
            "planning-sowing.js",
            "planning-nutrition.js",
            "planning-protection.js",
            "planning-tillage.js",
            "planning-harvest.js",
            "planning-budget.js",
        ]
        for jf in js_files:
            r = subprocess.run(["node", "--check", str(SITE_CODE / jf)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, f"node --check failed for {jf}: {r.stderr}")

        # Перевірка видимих текстів у функції extractCrossContextNotes на відсутність кодів і забороненої лексики
        pd_txt = (SITE_CODE / "planning-data.js").read_text(encoding="utf-8")
        m_fn = re.search(r"function extractCrossContextNotes\(.*?\n  function renderCrossContextCards", pd_txt, re.S)
        self.assertIsNotNone(m_fn, "Не знайдено extractCrossContextNotes у planning-data.js")
        fn_body = m_fn.group(0)
        # Беремо лише рядки з українським текстом у лапках / backticks
        rx_ban = re.compile(
            r"\bK[1-5]\b|\bS[0-7]\b|КК-\d+|\bKK\d+\b|сигнал|вузьке місце|воркер|прибут|скаутинг|stale_seedbed|constraint_patch|safener|carryover|taproot|fallback|HRAC|FRAC",
            re.I,
        )
        bad_lines = []
        for ln in fn_body.splitlines():
            s = ln.strip()
            if s.startswith("//") or "add(" in s or s.startswith("const ") or s.startswith("if "):
                continue
            if re.search(r"[А-ЯІЇЄҐа-яіїєґ]", s) and ("'" in s or "`" in s):
                # Витягуємо вміст рядкових літералів
                for lit in re.findall(r"'([^']+)'|`([^`]+)`", s):
                    txt_lit = lit[0] or lit[1]
                    if re.search(r"[А-ЯІЇЄҐа-яіїєґ]{3,}", txt_lit):
                        mm = rx_ban.search(txt_lit)
                        if mm:
                            bad_lines.append((mm.group(0), txt_lit[:80]))
        self.assertEqual(bad_lines, [], f"Заборонені слова/коди у видимих текстах UI: {bad_lines}")


if __name__ == "__main__":
    unittest.main()
