# -*- coding: utf-8 -*-
"""Спостережний Фактор поля та частковий зв'язок із дійсною дією Р5."""
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля.історична_сила import зібрати


def sample(*, value=1.06, field="field-a", action_rev="action-rev", action_code="дія.Р5",
           fact_rev="fact-rev", source_sha="file-sha", canonical_action_rev="action-rev"):
    source = {"шлях": "дані/факти_field-a.json", "файл_sha256": source_sha}
    factor_finding = {
        "id": "factor-finding", "revision": fact_rev,
        "твердження": {"код": "поле.Фактор_поля",
                       "значення": {"Фактор_поля": value, "група_поля": "стабільне"}},
        "область": {"господарство_id": "farm-a", "поле_id": field},
        "джерела": [{"рядок_або_json_path": "Фактор_поля", "шлях": source["шлях"],
                     "підзначення_sha256": hashlib.sha256(json.dumps(value, ensure_ascii=False,
                         sort_keys=True, default=str).encode("utf-8")).hexdigest()}],
    }
    action_finding = {
        "id": "action-r5", "revision": canonical_action_rev,
        "твердження": {"код": action_code},
        "область": {"господарство_id": "farm-a", "поле_id": field},
        "залежності": {"правила": [{"правило_id": "Р5"}], "факти": [],
                       "розкладено_на_факти": "ні"},
    }
    record = {"паспорт": {"Фактор_поля": value, "група_поля": "стабільне"},
              "дії": [{"правило": "Р5", "finding_id": "action-r5", "revision": action_rev}]}
    provenance = {"factor-finding": {"0": {"файл_sha256": source_sha}}}
    return зібрати(record, [factor_finding, action_finding], {"Фактор_поля": value}, source, provenance,
                   господарство="farm-a", поле="field-a", виробник_sha256="code-sha")


class ІсторичнаСилаTest(unittest.TestCase):
    def test_real_r5_link_is_observational_and_partial(self):
        factor = sample()
        self.assertEqual(factor["пов'язані_дії"], ["action-r5"])
        self.assertIn("частковий", factor["тип_звязку"])
        self.assertEqual(factor["напрям_впливу"], "невідомо")
        self.assertIsNone(factor["майбутній_ефект_т_га"])
        self.assertIsNone(factor["майбутній_ефект_грн"])

    def test_field_and_source_mismatch_rejected(self):
        self.assertIsNone(sample(field="field-b"))
        self.assertIsNone(sample(source_sha=None))

    def test_action_revision_or_code_mismatch_has_no_link(self):
        for kwargs in ({"action_rev": "stale"}, {"action_code": "дія.Р6"}):
            with self.subTest(kwargs=kwargs):
                factor = sample(**kwargs)
                self.assertEqual(factor["пов'язані_дії"], [])

    def test_factor_change_changes_revision(self):
        self.assertNotEqual(sample()["revision"], sample(value=0.92, fact_rev="new-rev")["revision"])

    def test_unrelated_file_change_does_not_change_revision(self):
        self.assertEqual(sample(source_sha="first-file")["revision"],
                         sample(source_sha="same-factor-other-file-content")["revision"])

    def test_rank_only_action_revision_updates_provenance_not_factor_revision(self):
        before = sample()
        after = sample(action_rev="rank-only-rev", canonical_action_rev="rank-only-rev")
        self.assertEqual(before["значення_поля"], after["значення_поля"])
        self.assertEqual(before["revision"], after["revision"])
        self.assertEqual(after["джерела"][0]["пов'язані_дії"], ["action-r5@rank-only-rev"])
        self.assertNotEqual(before["джерела"], after["джерела"])


if __name__ == "__main__":
    unittest.main()
