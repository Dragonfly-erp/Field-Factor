# -*- coding: utf-8 -*-
"""Синтетичні адресні перевірки спостережного фактора Р31."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "app" / "core" / "аналітика_поля"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from р31_зони import перевірити
from р31_фактор import ACTION_BASIS, ACTION_INSIGHT, ACTION_TEXT, FACTOR_ID, POTASSIUM_TARGET, зібрати
from app.core.аналітика_поля import релевантність


def _input(*, map_rows=None, cutoff=None):
    facts = [{"id": f"k{i}", "revision": "revK", "область": {"поле_id": "F",
              "зони": [{"zone_id": f"F_Z{i}", "sample_ids": [f"sample{i}"]}]},
              "твердження": {"код": "ґрунт.K"},
              "джерела": [{"проба_id": f"sample{i}", "зона_id": f"F_Z{i}",
                            "рядок_або_json_path": f"soil/{i}", "підполе_sha256": "a" * 64,
                            "source_id": f"soil#{i}"}]} for i in (1, 2)]
    book = {"Crop": {"зони_ід": ["1", "2"], "зони": {"K2O": [0, 40]},
                     "висновки_зон": [{"zone_id": f"F_Z{i}", "sample_id": f"sample{i}",
                                        "факт_K": f"k{i}@revK"} for i in (1, 2)]}}
    coverage = перевірити("F", 2026, facts, book, map_rows or [], дата_знань=cutoff)
    target = {"правило": "Р3", "що": POTASSIUM_TARGET, "режим": "зонально"}
    action = {"правило": "Р31", "що": ACTION_TEXT, "підстава": ACTION_BASIS,
              "площина": "Управління знаннями",
              "finding_id": "action31", "revision": "rev31",
              "тип": "знання"}
    finding = {"id": "action31", "revision": "rev31",
               "область": {"господарство_id": "G", "поле_id": "F", "сезон": 2026},
               "твердження": {"код": "дія.Р31", "людською": ACTION_TEXT},
               "подання": {"запис": {"що": ACTION_TEXT, "підстава": ACTION_BASIS,
                                      "інсайт": ACTION_INSIGHT, "цілі": [target["що"]],
                                      "правило": "Р31", "площина": "Управління знаннями"}},
               "залежності": {"правила": [{"правило_id": "Р31"}],
                               "розкладено_на_факти": "ні: текст правила"}}
    return {"просторове_покриття_Р31": coverage, "дії": [target, action]}, [finding]


def _factor(record, findings):
    return зібрати(record, findings, господарство="G", поле="F", сезон=2026,
                   виробник_sha256="producer-sha")


class TestР31Фактор(unittest.TestCase):
    def test_exact_K_book_and_canonical_action_link(self):
        record, findings = _input()
        self.assertNotIn("інсайт", record["дії"][1])
        self.assertNotIn("цілі", record["дії"][1])
        factor = _factor(record, findings)
        self.assertEqual(factor["factor_id"], FACTOR_ID)
        self.assertEqual(factor["стан"], "частково_простежено_K2O_книгу")
        self.assertEqual(factor["пов'язані_дії"], ["action31"])
        self.assertEqual(factor["джерела"][0]["пов'язана_дія"], "action31@rev31")
        self.assertEqual({z["finding"] for z in factor["джерела"][0]["K2O_виходи_книги"][0]["проби"].values()},
                         {"k1@revK", "k2@revK"})
        self.assertTrue(factor["джерела"][0]["K2O_виходи_книги"][0]["book_output_sha256"])
        self.assertIsNone(factor["історичний_вплив_т_га"])
        self.assertIsNone(factor["історичний_вплив_грн"])
        self.assertIsNone(factor["майбутній_ефект_т_га"])
        self.assertIsNone(factor["майбутній_ефект_грн"])
        self.assertEqual(factor["значення_поля"]["наявність_комбайнової_карти"], "не_встановлена")
        self.assertEqual(factor["значення_поля"]["точність_модельованої_карти"], "не_доведена")
        self.assertNotEqual(findings[0]["залежності"]["розкладено_на_факти"], "так")

    def test_missing_map_is_not_claim_of_absence(self):
        record, findings = _input()
        factor = _factor(record, findings)
        self.assertEqual(factor["значення_поля"]["модельована_карта"], "не_доведена")
        self.assertEqual(factor["пов'язані_дії"], ["action31"])

    def test_undated_model_map_at_cutoff_is_inadmissible(self):
        map_rows = [{"поле": "F", "зона": str(z), "рік": "2026",
                     "урожай_зони_т_га": str(y)} for z, y in ((1, 4.0), (2, 4.5))]
        record, findings = _input(map_rows=map_rows, cutoff="2026-06-01")
        factor = _factor(record, findings)
        self.assertEqual(factor["значення_поля"]["модельована_карта"], "недопустима_без_дати_запису")
        self.assertEqual(factor["пов'язані_дії"], ["action31"])

    def test_different_action_revision_unlinks(self):
        record, findings = _input()
        findings[0]["revision"] = "other-revision"
        factor = _factor(record, findings)
        self.assertEqual(factor["пов'язані_дії"], [])
        self.assertIn("канонічний", factor["причина_без_дії"])

    def test_rank_only_action_revision_keeps_factor_revision(self):
        record, findings = _input()
        before = _factor(record, findings)
        record["дії"][1]["revision"] = "new-rank-revision"
        findings[0]["revision"] = "new-rank-revision"
        after = _factor(record, findings)
        self.assertEqual(after["revision"], before["revision"])
        self.assertEqual(after["джерела"][0]["пов'язана_дія"],
                         "action31@new-rank-revision")

    def test_other_field_or_season_unlinks(self):
        for key, other in (("поле_id", "other"), ("сезон", 2025)):
            with self.subTest(key=key):
                record, findings = _input()
                findings[0]["область"][key] = other
                self.assertEqual(_factor(record, findings)["пов'язані_дії"], [])

    def test_no_zonal_target_or_ambiguous_action_unlinks(self):
        record, findings = _input()
        findings[0]["подання"]["запис"]["цілі"] = ["Some other action"]
        self.assertEqual(_factor(record, findings)["пов'язані_дії"], [])
        record, findings = _input()
        record["дії"].append(copy.deepcopy(record["дії"][1]))
        self.assertEqual(_factor(record, findings)["пов'язані_дії"], [])

    def test_non_K_zonal_targets_have_specific_unlinked_reason(self):
        record, findings = _input()
        names = ["Вносити цинк за книгою", "Вносити бор за книгою",
                 "Вносити мідь за книгою"]
        record["дії"] = [{"правило": "Р3", "що": name, "режим": "зонально"}
                          for name in names] + [record["дії"][1]]
        findings[0]["подання"]["запис"]["цілі"] = names
        factor = _factor(record, findings)
        self.assertEqual(factor["пов'язані_дії"], [])
        self.assertEqual(factor["причина_без_дії"],
                         "немає адресних виходів книги та первинних проб для зональних цілей B/Cu/Zn")
        self.assertEqual(factor["бракує"], factor["причина_без_дії"])
        self.assertEqual(factor["стан"], "частково_простежено_K2O_книгу")
        matrix = релевантність.побудувати_матрицю([factor], [], record["дії"])
        self.assertTrue(any(q["factor_id"] == FACTOR_ID and q["чого_бракує"] == factor["бракує"]
                            for q in matrix["відкриті_питання"]))

    def test_invalid_K_book_or_foreign_coverage_unlinks(self):
        record, findings = _input()
        row = record["просторове_покриття_Р31"]["зональні_виходи_книги"][0]
        row["book_output_sha256"] = "0" * 64
        self.assertEqual(_factor(record, findings)["пов'язані_дії"], [])
        record, findings = _input()
        record["просторове_покриття_Р31"]["поле"] = "other"
        self.assertEqual(_factor(record, findings)["пов'язані_дії"], [])

    def test_semantic_revision_changes_with_K_or_action_not_unrelated_values(self):
        record, findings = _input()
        initial = _factor(record, findings)["revision"]
        record["unrelated"] = "noise"
        self.assertEqual(_factor(record, findings)["revision"], initial)
        record["просторове_покриття_Р31"]["зональні_виходи_книги"][0]["проби"]["1"]["finding"] = "changed@rev"
        self.assertNotEqual(_factor(record, findings)["revision"], initial)

    def test_composite_producer_sha_changes_revision(self):
        record, findings = _input()
        first = _factor(record, findings)["revision"]
        second = зібрати(record, findings, господарство="G", поле="F", сезон=2026,
                         виробник_sha256="different composite sha")["revision"]
        self.assertNotEqual(first, second)

    def test_relevance_links_knowledge_action_without_precise_management_claim(self):
        record, findings = _input()
        factor = _factor(record, findings)
        matrix = релевантність.побудувати_матрицю([factor], [], record["дії"])
        self.assertTrue(any(x.get("factor_id") == FACTOR_ID and x.get("напрям_рішення") == "управління_знаннями"
                            and x.get("дія_id") == "action31" for x in matrix["можливості"]))
        precise = next(x for x in matrix["матриця"] if x["factor_id"] == FACTOR_ID
                       and x["напрям_рішення"] == "точне_управління")
        self.assertEqual(precise["статус"], "не_оцінено")


if __name__ == "__main__":
    unittest.main()
