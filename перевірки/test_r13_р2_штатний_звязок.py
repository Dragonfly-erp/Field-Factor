# -*- coding: utf-8 -*-
"""Р2: дія finding/v1 зв'язана з перевіреними активними гілками OR."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля.предметні_звязки import перевірити_предметні_звязки
from перевірки.test_r13_р2_адаптер import example


def findings():
    candidate = example(p=None, sign="від'ємний", upper=True)
    assert candidate["готове_до_приєднання"]
    action = {"id": "action-r2", "revision": "final-revision",
              "твердження": {"код": "дія.Р2"},
              "область": {"господарство_id": "synthetic-farm", "поле_id": "synthetic-field"},
              "залежності": {"факти": candidate["розклад"]["залежності_id_revision"],
                              "правила": [{"правило_id": "Р2"}], "розкладено_на_факти": "так"},
              "предметний_розклад": {"bray": candidate["пакет"]["bray"],
                                      "balance": candidate["пакет"]["balance"]}}
    return {"факти": candidate["пакет"]["факти"], "висновки": [action]}


class Р2ШтатнийЗвязокTest(unittest.TestCase):
    def test_both_or_branches_and_exact_primary_revisions(self):
        result = перевірити_предметні_звязки(findings(), поле_id="synthetic-field")
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["стан"], "простежено_до_первинних_фактів_і_правила")
        self.assertEqual(set(result[0]["активні_гілки"]), {"Bray_нижче_критичного", "баланс_P_відємний"})
        self.assertTrue(result[0]["первинні_факти"])
        self.assertIsNone(result[0]["прогноз_майбутнього_ефекту"])

    def test_stale_fact_revision_does_not_pass(self):
        package = copy.deepcopy(findings())
        used_ref = package["висновки"][0]["залежності"]["факти"][0]
        fact = next(f for f in package["факти"] if f["id"] + "@" + f["revision"] == used_ref)
        fact["revision"] = "stale-other-revision"
        result = перевірити_предметні_звязки(package, поле_id="synthetic-field")
        self.assertEqual(result[0]["стан"], "відкрито")

    def test_other_field_action_does_not_inherit_trace(self):
        package = copy.deepcopy(findings())
        package["висновки"][0]["область"]["поле_id"] = "other-field"
        result = перевірити_предметні_звязки(package, поле_id="other-field")
        self.assertEqual(result[0]["стан"], "відкрито")

    def test_method_fact_from_other_field_does_not_pass(self):
        package = copy.deepcopy(findings())
        method = next(f for f in package["факти"]
                      if f["твердження"]["код"] == "метод.P_Bray_критичний")
        method["область"]["поле_id"] = "other-field"
        result = перевірити_предметні_звязки(package, поле_id="synthetic-field")
        self.assertEqual(result[0]["стан"], "відкрито")


if __name__ == "__main__":
    unittest.main()
