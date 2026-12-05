# -*- coding: utf-8 -*-
"""Синтетичні адресні ворота для фактичного основного обробітку."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля import обробіток_факт as ОБР
from app.core.аналітика_поля import релевантність as РЕЛ


class ОбробітокФактTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.field = self.root / "синтетичне_поле"
        (self.field / "історія").mkdir(parents=True)
        self.general = {"роки": {"2024": {"культура": "соняшник", "рід": "факт", "посів": "2024-04-10"}}}
        self.tillage = {"роки": {"2024": {"основний": "Дискування", "передпосівний": "культивація"}}}
        self.factors = {
            "рядки": [
                {"поле": "синтетичне_поле", "рік": "2024", "культура": "соняшник",
                 "обробіток": "дискування", "урожай": 3.0},
                {"поле": "інше_поле", "рік": "2024", "культура": "пшениця", "обробіток": "оранка"},
            ],
            "тести": [{"культура": "соняшник", "чинник": "обробіток", "рід": "сезон", "вид": "група",
                       "висновок": "нестійко", "полів": 5, "рядків": 12,
                       "групи": {"дискування": {"середній_індекс": 0.9, "поле_сезонів": 6},
                                  "оранка": {"середній_індекс": 1.1, "поле_сезонів": 6}}}],
        }
        self.path_factors = self.root / "фактори.json"
        self.write()

    def write(self):
        (self.field / "історія" / "загальне.json").write_text(json.dumps(self.general, ensure_ascii=False), encoding="utf-8")
        (self.field / "історія" / "обробіток.json").write_text(json.dumps(self.tillage, ensure_ascii=False), encoding="utf-8")
        self.path_factors.write_text(json.dumps(self.factors, ensure_ascii=False), encoding="utf-8")

    def packet(self, field="синтетичне_поле", season=2024, crop="соняшник"):
        return ОБР.зібрати(self.field, self.path_factors, "синтетичне_господарство",
                           field, season, crop, код_sha256="b" * 64)

    def test_primary_fact_and_decision_context_without_effect(self):
        p = self.packet()
        self.assertEqual(p["fact"]["значення"], "Дискування")
        self.assertEqual(p["factor"]["значення_поля"], "дискування")
        self.assertEqual(p["method"]["cohort_conclusion"], "нестійко")
        self.assertFalse(p["method"]["historical_effect_admitted"])
        for k in ("історичний_вплив_т_га", "історичний_вплив_грн", "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(p["factor"][k])
        for s in p["sources"]:
            for key in ("source_id", "шлях", "файл_sha256", "рядок_або_json_path", "підзначення_sha256"):
                self.assertTrue(s[key])
        matrix = РЕЛ.побудувати_матрицю([p["factor"]])
        cell = next(x for x in matrix["матриця"] if x["factor_id"] == ОБР.FACTOR_ID
                    and x["напрям_рішення"] == "обробіток_і_трафік")
        self.assertEqual(cell["статус"], "потрібні_дані")
        self.assertEqual(matrix["можливості"], [])

    def test_negative_control_wrong_crop_year_or_field(self):
        for kwargs in ({"crop": "пшениця"}, {"season": 2025}):
            p = self.packet(**kwargs)
            self.assertIsNone(p["fact"])
            self.assertIsNone(p["factor"]["значення_поля"])
            self.assertEqual(p["method"]["field_applicability"], "не_підтверджено")
        with self.assertRaisesRegex(ValueError, "тека_поля"):
            self.packet(field="інше_поле")

    def test_primary_vs_derived_mismatch_fails_closed(self):
        self.factors["рядки"][0]["обробіток"] = "оранка"
        self.write()
        p = self.packet()
        self.assertEqual(p["fact"]["значення"], "Дискування")
        self.assertIsNone(p["factor"]["значення_поля"])
        self.assertIn("не збігається", p["factor"]["чому"])
        self.assertFalse(p["method"]["historical_effect_admitted"])

    def test_missing_operation_and_planned_season_do_not_become_fact(self):
        self.tillage["роки"]["2024"]["основний"] = None
        self.write()
        self.assertIsNone(self.packet()["fact"])
        self.tillage["роки"]["2024"]["основний"] = "Дискування"
        self.general["роки"]["2024"]["рід"] = "план"
        self.write()
        self.assertIsNone(self.packet()["fact"])

    def test_impossible_group_test_without_kind_is_still_addressed(self):
        self.factors["тести"][0].pop("вид")
        self.factors["тести"][0]["висновок"] = "неможливо"
        self.factors["тести"][0]["бракує"] = "менше двох порівнянних груп"
        self.write()
        p = self.packet()
        self.assertEqual(p["method"]["cohort_conclusion"], "неможливо")
        self.assertEqual(p["method"]["status"], "тест_неможливий")
        self.assertEqual(p["factor"]["значення_поля"], "дискування")
        self.assertIsNone(p["factor"]["історичний_вплив_т_га"])
        matrix = РЕЛ.побудувати_матрицю([p["factor"]])
        self.assertEqual(matrix["фактори"][0]["стан"], "факт_операції")

    def test_primary_operation_without_yield_keeps_observed_context(self):
        self.factors["рядки"] = []
        self.factors["тести"] = []
        self.factors["контекстні_рядки"] = [{"поле": "синтетичне_поле", "рік": "2024",
                                           "культура": "соняшник", "обробіток": "дискування",
                                           "посів": "2024-04-10"}]
        self.write()
        p = self.packet()
        self.assertEqual(p["factor"]["стан"], "факт_операції")
        self.assertEqual(p["factor"]["значення_поля"], "дискування")
        self.assertEqual(p["method"]["status"], "тест_не_підключено")
        self.assertEqual(next(x for x in p["sources"] if x["тип"] == "похідний_контекст_поля")
                         ["рядок_або_json_path"], "/контекстні_рядки/0")
        self.assertIsNone(p["factor"]["історичний_вплив_т_га"])

    def test_revision_changes_only_for_relevant_inputs(self):
        before = self.packet()
        self.tillage["роки"]["2024"]["передпосівний"] = "інше"
        self.factors["рядки"][0]["урожай"] = 3.4
        self.write()
        after = self.packet()
        self.assertEqual(after["factor"]["revision"], before["factor"]["revision"])
        tillage_source = lambda p: next(s for s in p["sources"] if s["тип"] == "первинна_операція")
        self.assertNotEqual(tillage_source(after)["файл_sha256"], tillage_source(before)["файл_sha256"])
        self.tillage["роки"]["2024"]["основний"] = "Оранка"
        self.write()
        self.assertNotEqual(self.packet()["factor"]["revision"], before["factor"]["revision"])


if __name__ == "__main__":
    unittest.main()
