# -*- coding: utf-8 -*-
"""Р3 Zn: лише адресний граф із первинної проби через чинну книгу до дії."""
from __future__ import annotations

import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.аналітика_поля import р3_цинк_доказ as Zn


def fixture():
    facts = []
    for zone in (1, 2):
        facts.append({"id": f"Zn{zone}", "revision": "r1",
                      "область": {"поле_id": "F", "зони": [{"zone_id": f"F_Z{zone}",
                                                            "sample_ids": [f"sample{zone}"]}]},
                      "твердження": {"код": "ґрунт.Zn", "придатність": "придатний_для_простеження"},
                      "джерела": [{"проба_id": f"sample{zone}", "зона_id": f"F_Z{zone}",
                                   "рядок_або_json_path": f"роки/2026/{zone}/Zn",
                                   "source_id": f"F/історія/ґрунт.json#роки/2026/{zone}/Zn",
                                   "підполе_sha256": "a" * 64, "метод": "DTPA", "одиниця": "мг/кг"}]})
    projection = [{"zone_id": f"F_Z{zone}", "sample_id": f"sample{zone}",
                   "факти_елементів": {"Zn": f"Zn{zone}@r1"}} for zone in (1, 2)]
    book = {crop: {"елементи": {"Zn": norm}, "зони_ід": ["1", "2"],
                   "зони": {"Zn": [0, norm]}, "висновки_зон": copy.deepcopy(projection)}
            for crop, norm in (("CropA", 1.0), ("CropB", 2.0))}
    action = {"правило": "Р3", "що": Zn.ACTION_TEXT}
    return facts, book, action


class TestR3ZnProof(unittest.TestCase):
    def test_all_positive_book_crops_have_exact_primary_graph(self):
        facts, book, action = fixture()
        proof = Zn.підготувати("F", 2026, action, facts, book)
        self.assertEqual(proof["факти"], ["Zn1@r1", "Zn2@r1"])
        self.assertEqual(proof["культур"], 2)
        self.assertEqual(proof["норма_кг_га"], [1.0, 2.0])
        factor = Zn.фактор(proof, "action3", "rev3", "code-sha")
        self.assertEqual(factor["пов'язані_дії"], ["action3"])
        self.assertEqual(factor["напрям_впливу"], "невідомо")
        self.assertIsNone(factor["історичний_вплив_т_га"])
        self.assertIsNone(factor["майбутній_ефект_грн"])

    def test_missing_or_wrong_primary_reference_fails_closed(self):
        facts, book, action = fixture()
        facts[0]["джерела"][0]["метод"] = None
        self.assertIsNone(Zn.підготувати("F", 2026, action, facts, book))
        facts, book, action = fixture()
        book["CropB"]["висновки_зон"][1]["факти_елементів"]["Zn"] = "other@r1"
        self.assertIsNone(Zn.підготувати("F", 2026, action, facts, book))

    def test_one_untraced_positive_crop_prevents_link(self):
        facts, book, action = fixture()
        book["CropB"]["зони"]["Zn"] = [2, 2]
        self.assertIsNone(Zn.підготувати("F", 2026, action, facts, book))

    def test_other_action_and_non_positive_book_do_not_link(self):
        facts, book, action = fixture()
        self.assertIsNone(Zn.підготувати("F", 2026, {"правило": "Р3", "що": "Вносити бор за книгою"}, facts, book))
        for row in book.values():
            row["елементи"]["Zn"] = 0
        self.assertIsNone(Zn.підготувати("F", 2026, action, facts, book))

    def test_norm_or_primary_revision_changes_proof_and_factor_revision(self):
        facts, book, action = fixture()
        before = Zn.підготувати("F", 2026, action, facts, book)
        changed_book = copy.deepcopy(book)
        changed_book["CropA"]["елементи"]["Zn"] = 1.5
        after = Zn.підготувати("F", 2026, action, facts, changed_book)
        self.assertNotEqual(before["книга_sha256"], after["книга_sha256"])
        self.assertNotEqual(Zn.фактор(before, "a", "r", "c")["revision"],
                            Zn.фактор(after, "a", "r", "c")["revision"])
        changed_facts = copy.deepcopy(facts)
        changed_facts[0]["revision"] = "r2"
        changed_book = copy.deepcopy(book)
        for row in changed_book.values():
            row["висновки_зон"][0]["факти_елементів"]["Zn"] = "Zn1@r2"
        revised = Zn.підготувати("F", 2026, action, changed_facts, changed_book)
        self.assertIn("Zn1@r2", revised["факти"])


if __name__ == "__main__":
    unittest.main()
