# -*- coding: utf-8 -*-
"""Хвиля 8 · W8-A: Чесна невідома культура, параметри ШІ/шлюзу, cross-audit у planning.php та audit_test_invariants."""
from __future__ import annotations

import json
import os
import pathlib
import tempfile
import unittest
from unittest import mock

from app.core.мозок import звіт_поля_власника as ЗВІТ
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import розбір as РЗ
from app.core.мозок import шлюз_і_черга as ШЛ
from scripts import audit_test_invariants as AUDIT

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _make_memory(crop: str | None) -> ПМ.FieldMemoryView:
    atoms: dict[str, ПМ.AtomRecord] = {}
    if crop is not None:
        atoms["season.crop"] = ПМ.AtomRecord(
            atom_key="season.crop",
            value=crop,
            status="known",
            unit="",
            date_event="2025-05-01",
            date_known="2025-05-01",
            source_kind="manual",
            source_ref="test",
        )
    mem = ПМ.FieldMemoryView(
        organization_id="org-w8-test",
        farm_name="Тест Господарство",
        field_id="fld-w8-1",
        field_name="Поле W8",
        area_ha=50.0,
        season=2025,
        as_of_date="2026-01-15",
        memory_revision=1,
        atoms=atoms,
        crop_history={},
        yield_history={},
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=[{"id": "z1", "площа": 50.0, "pH": 5.5, "pH_водний": 5.5, "P": 25.0, "K": 90.0}],
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={"window_rain_mm": 320.0, "normal_rain_mm": 340.0},
        satellite_for_core=None,
        farm_prices={},
    )
    return mem


class TestWave8AUnknownCropAndAI(unittest.TestCase):
    def test_unknown_crop_produces_no_fake_winter_wheat(self) -> None:
        mem = _make_memory(crop=None)
        res = РЗ.розібрати_сезон_поля(mem)
        page = res["page"]
        self.assertIsNone(page["поле"]["crop"])
        mir = page["сила_поля"]["мірило_сезону"]
        wx = page["сила_поля"]["погода_року"]
        self.assertIsNone(mir["центр_т_га"])
        self.assertEqual(mir["упевненість"], "немає даних")
        self.assertIsNone(wx["втрата_т_га"])
        self.assertIsNone(wx["грн_га"])
        self.assertEqual(wx["напрям"], "невідомо")
        self.assertFalse(page["живлення_книги_і_вапно"]["є_аналіз"])
        self.assertNotIn("пшениця озима", json.dumps(mir, ensure_ascii=False).lower())
        self.assertTrue(any("культура" in s.lower() for s in page["немає_в_базі"]))

        rep = ЗВІТ.побудувати_звіт_поля_власника("Поле W8", {"розбір_сезону": page}, господарство="Тест")
        html = ЗВІТ.рендерити_html_звіт_власника([rep])
        self.assertNotIn("Пшениця озима", html)
        self.assertNotIn(">None<", html)
        self.assertIn("невідома", html.lower())

    def test_known_crop_keeps_normal_calculation(self) -> None:
        mem = _make_memory(crop="Кукурудза")
        res = РЗ.розібрати_сезон_поля(mem)
        page = res["page"]
        self.assertEqual(page["поле"]["crop"], "Кукурудза")
        self.assertIsNotNone(page["сила_поля"]["мірило_сезону"]["центр_т_га"])

    def test_ai_models_and_gateway_daily_budget(self) -> None:
        for mdl in (
            "claude-sonnet-5-5",
            "claude-opus-5-5",
            "claude-sonnet-4-6",
            "claude-opus-4-6",
            "claude-opus-4-1",
            "claude-sonnet-4-5-20250929",
            "claude-opus-4-5-20251101",
            "claude-haiku-4-5",
        ):
            self.assertIn(mdl, ШІ.ЦІНИ_МОДЕЛЕЙ_USD_1M)

        tr_inf = ШІ.ЛічильникВитратШІ(max_usd_per_field=None, max_usd_per_run=None, max_usd_per_day=None)
        tr_inf.перевірити_ліміт("fld1", 999.0)
        self.assertEqual(tr_inf.max_usd_per_day, 0.0)

        gw = mock.MagicMock()
        worker = ШЛ.ОбробникЧергиМозку(
            gw,
            ai_enabled=True,
            ai_dry_run=True,
            ai_max_usd_per_field=50.0,
            ai_max_usd_per_run=100.0,
            ai_max_usd_per_day=100.0,
        )
        eng = worker._отримати_інтелект_ші()
        self.assertEqual(eng.tracker.max_usd_per_field, 50.0)
        self.assertEqual(eng.tracker.max_usd_per_run, 100.0)
        self.assertEqual(eng.tracker.max_usd_per_day, 100.0)

    def test_api_version_env_override_hint(self) -> None:
        self.assertTrue(hasattr(ШІ, "ВЕРСІЯ_API_ANTHROPIC"))
        self.assertIn("FF_AI_API_VERSION", (ROOT / "app/core/мозок/інтелект_ші.py").read_text(encoding="utf-8"))

    def test_planning_php_includes_cross_audit_for_all_steps(self) -> None:
        site_php = pathlib.Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код\planning.php")
        if not site_php.is_file():
            self.skipTest("робоча копія сайту недоступна")
        txt = site_php.read_text(encoding="utf-8")
        for st in ("overview", "rotation", "sowing", "nutrition", "protection", "tillage", "harvest", "budget", "supply"):
            line = next((ln for ln in txt.splitlines() if f"'{st}' => [" in ln), "")
            self.assertIn("'пайплайн_технології'", line, f"Крок {st} не завантажує крос_аудит_ші")
        self.assertIn("if ($step === 'budget' || $step === 'supply')", txt)

    def test_audit_test_invariants_pass_and_catch_violations(self) -> None:
        good = [
            {
                "field_id": "f1",
                "field_name": "Карпівці",
                "season": 2025,
                "profile": "розбір_сезону",
                "page": {
                    "поле": {"crop": "Кукурудза"},
                    "сила_поля": {"мірило_сезону": {"центр_т_га": 5.13}},
                    "висновок_ші": {
                        "оцінка_ШІ_не_перевірено": True,
                        "fallback_used": False,
                        "ai_meta": {
                            "model": "claude-opus-4-6",
                            "usage": {"input_tokens": 1000, "output_tokens": 500, "cache_read_input_tokens": 200},
                            "cost_usd": 0.025,
                        },
                        "validation": {"ok": True, "blocked_numbers": [], "blocked_ids": []},
                    },
                },
            },
            {
                "field_id": "f2",
                "field_name": "Воронів1",
                "season": 2025,
                "profile": "розбір_сезону",
                "page": {
                    "поле": {"crop": None},
                    "сила_поля": {"мірило_сезону": {"центр_т_га": None}},
                    "живлення_книги_і_вапно": {"є_аналіз": False},
                },
            },
            {
                "field_id": "f1",
                "field_name": "Карпівці",
                "season": 2025,
                "profile": "бюджет_варіанти",
                "page": {
                    "варіанти": [
                        {
                            "рішення_етапу": {
                                "три_погоди": {
                                    "звичайна": {"виручка_грн_га": 40000.0, "витрати_грн_га": 25000.0, "різниця_грн_га": 15000.0}
                                },
                                "вапнування": {"окупність_рахується": False},
                            }
                        }
                    ]
                },
            },
        ]
        rep_ok = AUDIT.audit_records(good)
        self.assertTrue(rep_ok["ok"], rep_ok["errors"])
        self.assertEqual(rep_ok["ai_summary"]["fields_with_ai"], 1)
        self.assertAlmostEqual(rep_ok["ai_summary"]["total_usd"], 0.025, places=5)
        self.assertEqual(rep_ok["unknown_crop_fields"], ["f2"])

        bad = [
            {
                "field_id": "f_bad",
                "season": 2025,
                "profile": "розбір_сезону",
                "page": {
                    "поле": {"crop": None},
                    "сила_поля": {"мірило_сезону": {"центр_т_га": 5.4, "джерело": "Пшениця озима"}},
                    "нотатка": "потрібен " + "скаут" + "иг",
                },
            },
            {
                "field_id": "f_bad",
                "season": 2025,
                "profile": "бюджет_варіанти",
                "page": {
                    "варіанти": [
                        {
                            "рішення_етапу": {
                                "три_погоди": {
                                    "суха": {"виручка_грн_га": 30000.0, "витрати_грн_га": 20000.0, "різниця_грн_га": 12000.0}
                                },
                                "вапнування": {"окупність_рахується": True},
                            }
                        }
                    ]
                },
            },
        ]
        rep_bad = AUDIT.audit_records(bad)
        self.assertFalse(rep_bad["ok"])
        joined = "\n".join(rep_bad["errors"])
        self.assertIn("центр_т_га=5.4", joined)
        self.assertIn("окупність_рахується=True", joined)
        self.assertIn("Різниця", joined)

        with tempfile.TemporaryDirectory() as td:
            in_p = pathlib.Path(td) / "runs.json"
            in_p.write_text(json.dumps(good, ensure_ascii=False), encoding="utf-8")
            self.assertEqual(AUDIT.main(["--input", str(in_p)]), 0)


if __name__ == "__main__":
    unittest.main()
