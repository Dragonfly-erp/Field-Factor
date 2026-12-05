# -*- coding: utf-8 -*-
"""Р31: синтетичні адресні non-K графи без даних господарства."""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.аналітика_поля import р31_зони, р31_фактор
from app.core import живлення_поля_книги as book


ELEMENTS = ("Zn", "B", "Cu", "S")
TARGETS = {"Zn": "Вносити цинк за книгою", "B": "Вносити бор за книгою",
           "Cu": "Вносити мідь за книгою", "S": "Вносити сірку за книгою"}


def fixture(elements=ELEMENTS):
    facts = []
    for element in elements:
        for zone in (1, 2):
            facts.append({"id": f"{element}{zone}", "revision": "r1",
                          "область": {"поле_id": "F", "зони": [{"zone_id": f"F_Z{zone}",
                                                                "sample_ids": [f"sample{zone}"]}]},
                          "твердження": {"код": f"ґрунт.{element}",
                                         "придатність": "придатний_для_простеження"},
                          "джерела": [{"проба_id": f"sample{zone}", "зона_id": f"F_Z{zone}",
                                       "рядок_або_json_path": f"роки/2026/{zone}/{element}",
                                       "source_id": f"F/історія/ґрунт.json#роки/2026/{zone}/{element}",
                                       "підполе_sha256": "a" * 64,
                                       "метод": "DTPA", "одиниця": "мг/кг"}]})
    values = {element: [0, 1] for element in elements}
    refs = [{"zone_id": f"F_Z{zone}", "sample_id": f"sample{zone}",
             "факти_елементів": {element: f"{element}{zone}@r1" for element in elements}}
            for zone in (1, 2)]
    book_row = {"Crop": {"зони_ід": ["1", "2"], "зони": values, "висновки_зон": refs}}
    coverage = р31_зони.перевірити("F", 2026, facts, book_row, [])
    actions = [{"правило": "Р3", "що": TARGETS[element], "режим": "зонально"}
               for element in elements]
    actions.append({"правило": "Р31", "що": р31_фактор.ACTION_TEXT,
                    "підстава": р31_фактор.ACTION_BASIS, "площина": "Управління знаннями",
                    "finding_id": "action31", "revision": "r31"})
    finding = {"id": "action31", "revision": "r31",
               "область": {"господарство_id": "G", "поле_id": "F", "сезон": 2026},
               "твердження": {"код": "дія.Р31", "людською": р31_фактор.ACTION_TEXT},
               "подання": {"запис": {"що": р31_фактор.ACTION_TEXT,
                                      "підстава": р31_фактор.ACTION_BASIS,
                                      "інсайт": р31_фактор.ACTION_INSIGHT,
                                      "цілі": [TARGETS[e] for e in elements],
                                      "правило": "Р31", "площина": "Управління знаннями"}},
               "залежності": {"правила": [{"правило_id": "Р31"}]}}
    return facts, book_row, coverage, {"просторове_покриття_Р31": coverage, "дії": actions}, [finding]


def factor(record, findings):
    return р31_фактор.зібрати(record, findings, господарство="G", поле="F",
                             сезон=2026, виробник_sha256="synthetic-producer")


class TestR31NonK(unittest.TestCase):
    def test_all_four_targets_link_only_with_exact_primary_graph(self):
        _, _, coverage, record, findings = fixture()
        self.assertEqual({r["елемент"] for r in coverage["зональні_виходи_книги"]}, set(ELEMENTS))
        result = factor(record, findings)
        self.assertEqual(result["пов'язані_дії"], ["action31"])
        self.assertIsNone(result["історичний_вплив_т_га"])
        self.assertEqual(result["значення_поля"]["точність_модельованої_карти"], "не_доведена")
        self.assertEqual(result["значення_поля"]["наявність_комбайнової_карти"], "не_встановлена")

    def test_missing_target_or_wrong_reference_fails_closed(self):
        facts, book_row, _, _, _ = fixture()
        book_row["Crop"]["висновки_зон"][0]["факти_елементів"]["Cu"] = "foreign@r1"
        coverage = р31_зони.перевірити("F", 2026, facts, book_row, [])
        self.assertNotIn("Cu", {r["елемент"] for r in coverage["зональні_виходи_книги"]})
        _, _, _, record, findings = fixture()
        record["просторове_покриття_Р31"] = coverage
        result = factor(record, findings)
        self.assertEqual(result["пов'язані_дії"], [])
        self.assertIn("Cu", result["причина_без_дії"])

    def test_missing_method_or_primary_hash_fails_closed(self):
        facts, book_row, _, _, _ = fixture(("Zn",))
        for key in ("метод", "підполе_sha256"):
            damaged = copy.deepcopy(facts)
            damaged[0]["джерела"][0].pop(key)
            coverage = р31_зони.перевірити("F", 2026, damaged, book_row, [])
            self.assertEqual(coverage["зональні_виходи_книги"], [])

    def test_unsupported_extra_zonal_target_fails_closed(self):
        _, _, _, record, findings = fixture(("Zn",))
        record["дії"].insert(0, {"правило": "Р3", "що": "Вносити магній за книгою",
                                    "режим": "зонально"})
        findings[0]["подання"]["запис"]["цілі"].append("Вносити магній за книгою")
        result = factor(record, findings)
        self.assertEqual(result["пов'язані_дії"], [])
        self.assertIn("немає адресного методу", result["причина_без_дії"])

    def test_book_numeric_outputs_are_invariant_to_provenance(self):
        # Той самий штатний обчислювач; доданий зональний ref — лише метадані.
        values = {"K": 120, "ЄКО": 18, "P_Bray": 20, "bulk_density": 1.3,
                  "NO3_N": 9, "Ca": 1500, "Mg": 300, "S": 8, "B": 0.4,
                  "Cu": 0.7, "Zn": 0.8, "Fe": 15, "Mn": 12, "орг_речовина": 2.4,
                  "H_percent": 4}
        zones = [{"зона": str(i), "площа_га": 10, "значення": dict(values),
                  "фосфор": {"число": 20, "метод": "Bray"}} for i in (1, 2)]
        before = book._розрахувати_зони(zones, "corn", 8, 8, {})
        with_refs = copy.deepcopy(zones)
        for i, row in enumerate(with_refs, 1):
            row["висновок"] = {"zone_id": f"F_Z{i}", "sample_id": f"sample{i}",
                              "факти_елементів": {"Zn": f"Zn{i}@r1"}}
        after = book._розрахувати_зони(with_refs, "corn", 8, 8, {})
        for b, a in zip(before, after):
            self.assertEqual(b["д.р."], a["д.р."])
            self.assertEqual(b["продукти"], a["продукти"])
            self.assertEqual(b["порядок"], a["порядок"])
            self.assertEqual({k: v for k, v in a.items() if k != "висновок"}, b)


if __name__ == "__main__":
    unittest.main()
