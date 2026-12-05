# -*- coding: utf-8 -*-
"""Синтетичні ворота первинного графа Р5; приватних даних немає."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля.р5_докази import НеповнийГраф, відтворити


class Р5ДоказиTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        for field, value in (("a", 12), ("b", 10), ("c", 8)):
            directory = self.root / "farm" / field
            (directory / "історія").mkdir(parents=True)
            (directory / "поле.json").write_text("{}", "utf-8")
            self.history(field, {str(year): {"культура": "Пшениця", "урожай_т_га": value}
                                 for year in (2023, 2024, 2025)})
        self.facts = {"сезони": [{"рік": str(year), "культура": "Пшениця", "урожай": 12.0,
                                  "медіана": 10.0, "полів": 3, "індекс": 1.2}
                                 for year in (2023, 2024, 2025)],
                      "Фактор_поля": 1.2, "CV": 0.0, "межі_груп": {"рівень": 0.9, "CV": 0.0},
                      "група": "СВ"}
        self.actions = [{"правило": "Р5", "що": "Використати перевагу поля у виборі культур"}]

    def history(self, field, years):
        (self.root / "farm" / field / "історія" / "загальне.json").write_text(
            json.dumps({"роки": years}, ensure_ascii=False), "utf-8")

    def graph(self, **overrides):
        args = dict(знімок=self.root, господарство="farm", поле="a", рік=2025,
                    факти=self.facts, дії=self.actions, код_фактів_sha256="facts-code",
                    код_рушія_sha256="engine-code")
        args.update(overrides)
        return відтворити(**args)

    def test_exact_cohort_threshold_and_branch(self):
        graph = self.graph()
        self.assertEqual(graph["гілка"], "Р5")
        self.assertEqual(graph["межа_когорти"]["I1"], 0.9)
        self.assertEqual(len(graph["джерела"]), 3)
        self.assertTrue(all(x["n"] == 3 for x in graph["джерела"]))
        self.assertIsNone(graph["майбутня_користь_зміни_культури"])

    def test_unrelated_field_in_source_does_not_change_revision(self):
        before = self.graph()
        years = {str(year): {"культура": "Пшениця", "урожай_т_га": 12,
                             "посів": "2022-09-01"} for year in (2023, 2024, 2025)}
        self.history("a", years)
        after = self.graph()
        self.assertEqual(before["revision"], after["revision"])
        self.assertNotEqual(before["джерела"][0]["члени"][0]["файл_sha256"],
                            after["джерела"][0]["члени"][0]["файл_sha256"])

    def test_missing_member_and_wrong_branch_fail_closed(self):
        (self.root / "farm" / "c" / "історія" / "загальне.json").unlink()
        with self.assertRaisesRegex(НеповнийГраф, "сезони|межі"):
            self.graph()
        self.history("c", {str(year): {"культура": "Пшениця", "урожай_т_га": 8}
                           for year in (2023, 2024, 2025)})
        with self.assertRaisesRegex(НеповнийГраф, "гілка"):
            self.graph(дії=[{"правило": "Р5в", "що": "Ставити культури, яким важлива стабільність"}])

    def test_changed_primary_yield_rejects_stale_intermediate(self):
        self.history("b", {"2023": {"культура": "Пшениця", "урожай_т_га": 11},
                           "2024": {"культура": "Пшениця", "урожай_т_га": 10},
                           "2025": {"культура": "Пшениця", "урожай_т_га": 10}})
        with self.assertRaises(НеповнийГраф):
            self.graph()

    def test_broken_primary_json_is_a_specific_gap(self):
        (self.root / "farm" / "b" / "історія" / "загальне.json").write_text("{bad", "utf-8")
        with self.assertRaisesRegex(НеповнийГраф, "пошкоджене або неповне джерело"):
            self.graph()

    def test_wrong_primary_shape_is_a_specific_gap(self):
        (self.root / "farm" / "b" / "історія" / "загальне.json").write_text("[]", "utf-8")
        with self.assertRaisesRegex(НеповнийГраф, "пошкоджене або неповне джерело"):
            self.graph()

    def test_stability_branch_uses_exact_i1_but_rounded_cv(self):
        self.history("a", {str(year): {"культура": "Пшениця", "урожай_т_га": 10.2}
                           for year in (2023, 2024, 2025)})
        facts = dict(self.facts, сезони=[dict(row, урожай=10.2, індекс=1.02)
                                          for row in self.facts["сезони"]], Фактор_поля=1.02)
        action = [{"правило": "Р5в", "що": "Ставити культури, яким важлива стабільність"}]
        graph = self.graph(факти=facts, дії=action)
        self.assertEqual(graph["гілка"], "Р5в")
        self.assertEqual(graph["тип_дії"], "історична_стабільність")

    def test_weak_field_is_context_not_future_crop_gain(self):
        facts = {"сезони": [dict(row, урожай=8.0, індекс=0.8)
                             for row in self.facts["сезони"]], "Фактор_поля": 0.8,
                 "CV": 0.0, "межі_груп": {"рівень": 0.9, "CV": 0.0}, "група": "СН"}
        action = [{"правило": "Р5", "що": "Вибирати культури, які поле тримає"}]
        graph = self.graph(поле="c", факти=facts, дії=action)
        self.assertEqual(graph["тип_дії"], "історична_слабкість")
        self.assertIsNone(graph["майбутня_користь_зміни_культури"])

    def test_displayed_105_does_not_trigger_advantage_below_exact_threshold(self):
        value = 10.4999
        self.history("a", {str(year): {"культура": "Пшениця", "урожай_т_га": value}
                           for year in (2023, 2024, 2025)})
        facts = dict(self.facts, сезони=[dict(row, урожай=value, індекс=value / 10)
                                          for row in self.facts["сезони"]], Фактор_поля=1.05)
        action = [{"правило": "Р5в", "що": "Ставити культури, яким важлива стабільність"}]
        graph = self.graph(факти=facts, дії=action)
        self.assertEqual(graph["гілка"], "Р5в")
        self.assertLess(graph["Фактор_поля_точний"], 1.05)


if __name__ == "__main__":
    unittest.main()
