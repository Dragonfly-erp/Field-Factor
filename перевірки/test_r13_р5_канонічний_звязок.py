# -*- coding: utf-8 -*-
"""Синтетичний шлюз: граф Р5 підвищує лише точний канонічний зв'язок."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import історична_сила


def _sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def _subvalue_sha(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def factor(*, graph_change=None, action_change=None, source_sha="1" * 64,
           expected_codes=None):
    codes = {"факти.py": "2" * 64, "рушій.py": "3" * 64}
    graph = {"стан": "відтворено_з_первинних", "гілка": "Р5",
             "господарство_sha256": _sha("TEST_FARM"), "поле_sha256": _sha("TEST_FIELD"),
             "Фактор_поля_точний": 1.06001, "revision": "4" * 64,
             "джерела": [{"рік": "2025", "n": 3}], "полів_у_знімку": 3,
             "версії_правил": codes}
    if graph_change:
        graph.update(graph_change)
    source = {"шлях": "дані/факти_TEST_FIELD.json", "файл_sha256": source_sha}
    strength = {"id": "strength", "revision": "strength-rev",
                "твердження": {"код": "поле.Фактор_поля",
                               "значення": {"Фактор_поля": 1.06, "група_поля": "Сильне"}},
                "область": {"господарство_id": "TEST_FARM", "поле_id": "TEST_FIELD"},
                "джерела": [{"рядок_або_json_path": "Фактор_поля", "шлях": source["шлях"],
                             "підзначення_sha256": _subvalue_sha(1.06)}]}
    action = {"id": "action", "revision": "action-rev", "твердження": {"код": "дія.Р5"},
              "область": {"господарство_id": "TEST_FARM", "поле_id": "TEST_FIELD"},
              "залежності": {"правила": [{"правило_id": "Р5"}], "факти": ["strength@strength-rev"],
                             "розкладено_на_факти": "так"},
              "предметний_розклад": {"граф_Р5": graph}}
    if action_change:
        action_change(action)
    record = {"паспорт": {"Фактор_поля": 1.06, "група_поля": "Сильне"},
              "дії": [{"правило": "Р5", "finding_id": "action", "revision": "action-rev"}]}
    provenance = {"strength": {"0": {"файл_sha256": source_sha}}}
    return історична_сила.зібрати(record, [strength, action], {"Фактор_поля": 1.06},
                                  source, provenance, господарство="TEST_FARM", поле="TEST_FIELD",
                                  виробник_sha256="producer-sha", коди_Р5=expected_codes or codes)


class КанонічнийГрафР5Test(unittest.TestCase):
    def test_passport_strength_can_be_checked_before_provenance_normalization(self):
        source = {"шлях": "дані/факти_TEST_FIELD.json", "файл_sha256": "1" * 64}
        strength = {"id": "strength", "revision": "r1",
                    "твердження": {"код": "поле.Фактор_поля",
                                   "значення": {"Фактор_поля": 1.06, "група_поля": "Сильне"}},
                    "область": {"господарство_id": "TEST_FARM", "поле_id": "TEST_FIELD"},
                    "джерела": [{"рядок_або_json_path": "Фактор_поля",
                                 "шлях": source["шлях"], "файл_sha256": source["файл_sha256"],
                                 "підзначення_sha256": _subvalue_sha(1.06)}]}
        found = історична_сила.знайти_канонічну_силу(
            [strength], {}, source, господарство="TEST_FARM", поле="TEST_FIELD",
            рівень=1.06, група="Сильне")
        self.assertIs(found, strength)
        self.assertIsNone(історична_сила.знайти_канонічну_силу(
            [strength], {"strength": {"0": {"файл_sha256": "9" * 64}}}, source,
            господарство="TEST_FARM", поле="TEST_FIELD", рівень=1.06, група="Сильне"))

    def test_full_graph_requires_canonical_action_and_versions(self):
        result = factor()
        self.assertIn("повний", result["тип_звязку"])
        self.assertEqual(result["джерела"][0]["первинний_граф_Р5"]["finding"], "action@action-rev")
        self.assertEqual(result["напрям_впливу"], "невідомо")
        self.assertIsNone(result["майбутній_ефект_т_га"])
        self.assertIsNone(result["майбутній_ефект_грн"])

    def test_wrong_rule_source_or_code_keeps_partial_link(self):
        variants = (
            {"graph_change": {"гілка": "Р5в"}},
            {"graph_change": {"поле_sha256": "0" * 64}},
            {"graph_change": {"Фактор_поля_точний": 0.95}},
            {"expected_codes": {"факти.py": "2" * 64, "рушій.py": "0" * 64}},
            {"action_change": lambda a: a["залежності"].update(факти=[])},
            {"action_change": lambda a: a["залежності"].update(розкладено_на_факти="ні")},
        )
        for variant in variants:
            with self.subTest(variant=variant):
                self.assertIn("частковий", factor(**variant)["тип_звязку"])

    def test_unrelated_source_file_edit_does_not_change_factor_revision(self):
        self.assertEqual(factor(source_sha="1" * 64)["revision"],
                         factor(source_sha="9" * 64)["revision"])

    def test_changed_graph_revision_changes_factor_revision(self):
        self.assertNotEqual(factor()["revision"],
                            factor(graph_change={"revision": "8" * 64})["revision"])


if __name__ == "__main__":
    unittest.main()
