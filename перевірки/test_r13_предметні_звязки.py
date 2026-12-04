# -*- coding: utf-8 -*-
"""Синтетичні перевірки графа Р1–Р3 без господарських даних."""

import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.предметні_звязки import перевірити_предметні_звязки


SCOPE = {"господарство_id": "H", "поле_id": "F"}


def fixture():
    k = {"id": "f-k", "revision": "r-k", "твердження": {"код": "ґрунт.K", "значення": 70},
         "область": {**SCOPE, "зони": [{"zone_id": "Z1", "sample_ids": ["S1"]}]}}
    cec = {"id": "f-cec", "revision": "r-cec", "твердження": {"код": "ґрунт.ЄКО", "значення": 12},
           "область": {**SCOPE, "зони": [{"zone_id": "Z1", "sample_ids": ["S1"]}]}}
    zonal = {"id": "z-k", "revision": "r-z", "твердження": {"код": "ґрунт.K_зони"},
             "область": SCOPE,
             "залежності": {"факти": ["f-k@r-k", "f-cec@r-cec"]},
             "зональні": [{"zone_id": "Z1", "sample_id": "S1", "K": 70, "ЄКО": 12,
                           "факт_K": "f-k@r-k", "факт_ЄКО": "f-cec@r-cec"}]}
    action = {"id": "a-k", "revision": "r-a", "твердження": {"код": "дія.Р3.калій"},
              "область": SCOPE,
              "залежності": {"факти": ["z-k@r-z"], "правила": [{"правило_id": "Р3"}],
                              "розкладено_на_факти": "так"}}
    data = {"факти": [k, cec], "висновки": [zonal, action]}
    trace = {"схема": "fieldfactor.trace/v1", "рядки": [
        {"finding_id": "z-k", "revision": "r-z", "поле": "F", "candidate": "C",
         "decision_id": "живлення/F/C", "status": "застосовано",
         "зони": [{"zone_id": "Z1", "sample_id": "S1", "K_мг_кг": 70, "ЄКО": 12,
                   "посилання": {"finding_id": "z-k", "revision": "r-z",
                                  "zone_id": "Z1", "sample_id": "S1"}}],
         "effect_after": {"K2O_норма_книги_кг_га": 15}}]}
    return data, trace


class SubjectLinksTests(unittest.TestCase):
    def test_k_chain_requires_exact_revisions_and_positive_book_trace(self):
        data, trace = fixture()
        row, = перевірити_предметні_звязки(data, trace, поле_id="F")
        self.assertEqual(row["стан"], "простежено_до_первинних_фактів_і_книги")
        self.assertEqual({x["посилання"] for x in row["первинні_факти"]}, {"f-k@r-k", "f-cec@r-cec"})
        self.assertEqual(row["проміжний_висновок"], "z-k@r-z")
        self.assertIsNone(row["прогноз_майбутнього_ефекту"])
        self.assertNotIn("норма", row["слід_книги"])

    def test_k_book_trace_cannot_upgrade_without_applied_positive_output(self):
        data, trace = fixture()
        for patch in ({"revision": "old"}, {"status": "не_підключено"},
                      {"зони": [{"zone_id": "Z1", "sample_id": "wrong"}]},
                      {"effect_after": {"K2O_норма_книги_кг_га": 0}}):
            changed = copy.deepcopy(trace)
            changed["рядки"][0].update(patch)
            row, = перевірити_предметні_звязки(data, changed)
            self.assertEqual(row["стан"], "частково_простежено")
            self.assertEqual(len(row["первинні_факти"]), 2)

    def test_stale_or_cross_field_primary_fact_rejected(self):
        data, trace = fixture()
        data["висновки"][0]["зональні"][0]["факт_K"] = "f-k@old"
        row, = перевірити_предметні_звязки(data, trace)
        self.assertEqual(row["стан"], "відкрито")
        self.assertEqual(row["первинні_факти"], [])
        data, trace = fixture()
        data["факти"][0]["область"]["поле_id"] = "OTHER"
        row, = перевірити_предметні_звязки(data, trace)
        self.assertEqual(row["стан"], "відкрито")

    def test_r1_r2_remain_open_without_branch_specific_facts(self):
        data, trace = fixture()
        data["висновки"].extend([
            {"id": "a-1", "revision": "r1", "твердження": {"код": "дія.Р1"}, "область": SCOPE},
            {"id": "a-2", "revision": "r2", "твердження": {"код": "дія.Р2"}, "область": SCOPE},
        ])
        rows = перевірити_предметні_звязки(data, trace)
        by_rule = {r["правило"]: r for r in rows}
        self.assertEqual(by_rule["Р1"]["стан"], "відкрито")
        self.assertIn("явного правила Р1", by_rule["Р1"]["чого_бракує"])
        self.assertEqual(by_rule["Р2"]["стан"], "відкрито")
        self.assertIn("гілка OR", by_rule["Р2"]["чого_бракує"])
        self.assertFalse(by_rule["Р1"]["первинні_факти"])
        self.assertFalse(by_rule["Р2"]["первинні_факти"])


if __name__ == "__main__":
    unittest.main()
