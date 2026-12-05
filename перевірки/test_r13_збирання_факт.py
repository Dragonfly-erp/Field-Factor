# -*- coding: utf-8 -*-
"""Синтетична адресна перевірка первинної дати збирання для R13/V2."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля import збирання_факт as ЗБ
from app.core.аналітика_поля import релевантність as РЕЛ
from app.core.аналітика_поля import висновки as В


class ЗбиранняФактTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.field = Path(self.tmp.name) / "синтетичне_поле"
        (self.field / "історія").mkdir(parents=True)
        self.general = {"роки": {"2024": {"культура": "соняшник", "рід": "факт",
                                          "посів": "2024-04-10", "збирання": "2024-09-05"}}}
        self.write()

    def write(self):
        (self.field / "історія" / "загальне.json").write_text(
            json.dumps(self.general, ensure_ascii=False), encoding="utf-8")

    def packet(self, season=2024, crop="соняшник", field="синтетичне_поле", asof=None):
        return ЗБ.зібрати(self.field, "синтетичне_господарство", field,
                          season, crop, код_sha256="c" * 64, дата_знань=asof)

    def test_primary_date_is_traced_without_yield_or_money(self):
        p = self.packet()
        self.assertEqual(p["fact"]["значення"], "2024-09-05")
        self.assertEqual(p["factor"]["стан"], "факт_дати")
        self.assertEqual(p["sources"][0]["рядок_або_json_path"], "/роки/2024")
        self.assertEqual(p["sources"][0]["підполя"], ["культура", "рід", "посів", "збирання"])
        for key in ("source_id", "шлях", "файл_sha256", "підзначення_sha256"):
            self.assertTrue(p["sources"][0][key])
        for key in ("історичний_вплив_т_га", "історичний_вплив_грн",
                    "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(p["factor"][key])
        matrix = РЕЛ.побудувати_матрицю([p["factor"]])
        cells = {x["напрям_рішення"]: x for x in matrix["матриця"]}
        self.assertEqual(cells["ротація"]["статус"], "потрібні_дані")
        self.assertEqual(cells["сівба"]["статус"], "потрібні_дані")
        self.assertEqual(matrix["можливості"], [])

    def test_plan_wrong_crop_and_missing_date_do_not_become_fact(self):
        for change in ({"рід": "план"}, {"збирання": None}, {"збирання": "bad-date"}):
            entry = self.general["роки"]["2024"]
            old = entry.copy()
            entry.update(change)
            self.write()
            p = self.packet()
            self.assertIsNone(p["fact"])
            self.assertIsNone(p["factor"]["значення_поля"])
            self.assertEqual(p["factor"]["стан"], "не_оцінено")
            entry.clear()
            entry.update(old)
        self.write()
        self.assertIsNone(self.packet(crop="пшениця")["fact"])
        self.assertIsNone(self.packet(season=2025)["fact"])
        with self.assertRaisesRegex(ValueError, "тека_поля"):
            self.packet(field="інше_поле")

    def test_impossible_chronology_is_explicit(self):
        self.general["роки"]["2024"]["збирання"] = "2024-03-01"
        self.write()
        p = self.packet()
        self.assertIsNone(p["fact"])
        self.assertIn("передує", p["factor"]["чому"])

    def test_future_harvest_is_not_visible_as_of_prior_date(self):
        p = self.packet(asof="2024-06-01")
        self.assertIsNone(p["fact"])
        self.assertIsNone(p["factor"]["значення_поля"])
        self.assertEqual(p["sources"], [])
        self.assertIn("станом на дату знань невідома", p["factor"]["чому"])
        self.assertEqual(self.packet(asof="2024-09-05")["fact"]["значення"], "2024-09-05")

    def test_revision_is_sensitive_only_to_relevant_values(self):
        before = self.packet()
        self.general["роки"]["2024"]["урожай_т_га"] = 3.1
        self.write()
        after = self.packet()
        self.assertEqual(before["factor"]["revision"], after["factor"]["revision"])
        self.assertNotEqual(before["sources"][0]["файл_sha256"], after["sources"][0]["файл_sha256"])
        self.general["роки"]["2024"]["збирання"] = "2024-09-06"
        self.write()
        self.assertNotEqual(before["factor"]["revision"], self.packet()["factor"]["revision"])

    def test_canonical_primary_fact_revision_ignores_unrelated_file_change(self):
        def canonical(packet):
            fact = packet["fact"]
            return В._запис(
                "факт", В.ід("синтетичне_господарство", "синтетичне_поле", "факт.збирання", "2024"),
                {"код": ЗБ.FACTOR_ID, "значення": fact["значення"]},
                {"господарство_id": "синтетичне_господарство", "поле_id": "синтетичне_поле",
                 "сезон": 2024, "культура": "соняшник"},
                {"режим": "тепер"}, fact["джерела"],
                {"тип_доказу": "первинний сезонний журнал"},
                {"факти": [], "правила": []},
                {"модуль": "аналітика_поля/збирання_факт.py", "код_sha256": "c" * 64},
                {k: packet["dependencies"][k] for k in ("первинна_культура", "первинна_дата")})

        before = canonical(self.packet())
        self.general["роки"]["2024"]["урожай_т_га"] = 3.1
        self.write()
        after = canonical(self.packet())
        self.assertEqual(В.посилання(before), В.посилання(after))
        self.assertNotEqual(before["джерела"][0]["файл_sha256"], after["джерела"][0]["файл_sha256"])
        self.general["роки"]["2024"]["збирання"] = "2024-09-06"
        self.write()
        self.assertNotEqual(В.посилання(before), В.посилання(canonical(self.packet())))


if __name__ == "__main__":
    unittest.main()
