# -*- coding: utf-8 -*-
"""Р7: synthetic canonical refs for observed protection factor."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля import р7_фактор as Ф
from test_р7_захист import Р7ЗахистTests


class Р7ФакторTests(unittest.TestCase):
    def setUp(self):
        case = Р7ЗахистTests("test_exact_counts_and_all_events_are_addressed")
        case.setUp()
        self.addCleanup(case.tmp.cleanup)
        self.evidence = case.run_case()
        self.refs = self.evidence["залежності_id_revision"]
        self.action = {"правило": "Р7", "що": case.action["що"],
                       "підстава": case.action["підстава"],
                       "finding_id": "action-r7", "revision": "r1"}
        self.finding = {"id": "action-r7", "revision": "r1", "тип": "оцінка_рішення",
                        "твердження": {"код": "дія.Р7", "людською": self.action["що"]},
                        "область": {"господарство_id": "TEST", "поле_id": "F", "сезон": 2025},
                        "подання": {"запис": {"підстава": self.action["підстава"]}},
                        "залежності": {"факти": self.refs,
                                       "розкладено_на_факти": "частково: фактичні обробки; вартість не доведено"}}
        self.facts = copy.deepcopy(self.evidence["факти"])
        self.origin = В.винести_походження({"факти": self.facts, "висновки": []})["походження"]
        self.record = {"докази_Р7": self.evidence, "дії": [self.action]}

    def _run(self):
        return Ф.зібрати(self.record, self.facts + [self.finding],
                         господарство="TEST", поле="F", сезон=2025,
                         виробник_sha256="a" * 64, походження=self.origin)

    def test_partial_action_and_no_causal_or_yield_claim(self):
        factor = self._run()
        self.assertEqual(factor["стан"], "спостережено")
        self.assertEqual(factor["пов'язані_дії"], ["action-r7"])
        self.assertEqual(factor["джерела"][0]["пов'язана_дія"], "action-r7@r1")
        self.assertIn("частковий", factor["тип_звязку"])
        self.assertEqual(factor["значення_поля"]["факт_ураження"], "невідомо")
        for key in ("історичний_вплив_т_га", "історичний_вплив_грн",
                    "майбутній_ефект_т_га", "майбутній_ефект_грн"):
            self.assertIsNone(factor[key])

    def test_stale_fact_revision_fails_closed(self):
        self.facts[0]["revision"] = "stale"
        factor = self._run()
        self.assertEqual(factor["пов'язані_дії"], [])
        self.assertEqual(factor["напрями_рішень"], [])

    def test_missing_fact_in_action_keeps_observation_without_link(self):
        self.finding["залежності"]["факти"] = self.refs[:-1]
        factor = self._run()
        self.assertEqual(factor["стан"], "спостережено")
        self.assertEqual(factor["пов'язані_дії"], [])

    def test_tampered_canonical_value_fails_closed(self):
        self.facts[1]["твердження"]["значення"]["клас_для_лічби"] = "гербіцид"
        factor = self._run()
        self.assertEqual(factor["стан"], "первинний_зв’язок_не_доведено")
        self.assertEqual(factor["пов'язані_дії"], [])

    def test_missing_file_provenance_fails_closed(self):
        self.origin[self.facts[0]["id"]]["0"].pop("файл_sha256")
        factor = self._run()
        self.assertEqual(factor["стан"], "первинний_зв’язок_не_доведено")

    def test_rank_only_action_revision_preserves_observation_revision(self):
        before = self._run()
        self.action["revision"] = "r2"
        self.finding["revision"] = "r2"
        after = self._run()
        self.assertEqual(before["revision"], after["revision"])
        self.assertEqual(after["джерела"][0]["пов'язана_дія"], "action-r7@r2")


if __name__ == "__main__":
    unittest.main()
