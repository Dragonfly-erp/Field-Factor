# -*- coding: utf-8 -*-
"""Синтетичний контроль Р1; жодного господарського знімка."""

import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля.р1_докази import первинні_факти_р1, перевірити_р1, підготувати_слід_р1
from app.core.аналітика_поля.предметні_звязки import перевірити_предметні_звязки


PRODUCER = {"модуль": "synthetic", "код_sha256": "code-v1"}


def sample():
    return {"zone_id": "F_Z1", "sample_id": "S1", "протокол": "P1",
            "дата_відбору": "2026-04-01", "H_percent": 20.0, "Ca": 800.0,
            "bulk_density": 1.3, "ЄКО": 12.0, "K": 100.0,
            "_зона": {"площа_га": 10.0},
            "_джерело": {"файл": "lab.xlsx", "sha256": "lab-sha", "рядок_файла": 7,
                         "показники": {"H_percent": {"одиниця": "% ємності"},
                                        "Ca": {"одиниця": "мг/кг"},
                                        "bulk_density": {"одиниця": "г/см³"},
                                        "ЄКО": {"одиниця": "мекв/100 г"}}}}


def fixture():
    zone = sample()
    facts = первинні_факти_р1("H", "F", [("2026", "row1", zone)], "soil-sha", PRODUCER)
    cec = В.факт_ґрунту("H", "F", "soil", "soil-sha", "2026", "row1", zone,
                        "ЄКО", PRODUCER)
    facts.append(cec)
    refs = {f["твердження"]["код"].split(".", 1)[1]: В.посилання(f) for f in facts}
    action = {"id": "r1-action", "revision": "a-rev", "твердження": {"код": "дія.Р1"},
              "область": {"господарство_id": "H", "поле_id": "F"},
              "залежності": {"факти": list(refs.values()), "правила": [{"правило_id": "Р1"}],
                              "розкладено_на_факти": "так"}}
    book = {"crop": {"елементи": {"вапно": 100}, "вапно_зони": [{"зона": "1", "знач": 100}],
                     "входи_вапна": [{"зона": "1", "значення":
                                       {"Hp": zone["H_percent"], "Ca": zone["Ca"],
                                        "BD": zone["bulk_density"], "CEC": zone["ЄКО"]}}]}}
    trace = {"схема": "fieldfactor.trace/v1", "рядки": [
        {"finding_id": "r1-action", "revision": "a-rev", "господарство_id": "H", "поле": "F", "status": "застосовано",
         "decision_id": "живлення/F/crop", "candidate": "crop", "код_книги_sha256": "code-sha",
         "книга_рядок_sha256": В.sha256(book["crop"]), "зони_всього": 1,
         "effect_after": {"вапно_норма_книги_кг_га": 100},
         "входи_вапна": [{"zone_id": "F_Z1", "sample_id": "S1", "зона_книги": "1", "факти": refs,
                           "значення": {k: zone[k] for k in refs}, "вапно_кг_га": 100}]}]}
    return zone, facts, action, trace, book


class R1EvidenceTests(unittest.TestCase):
    def test_primary_facts_have_stable_identity_and_field_specific_revisions(self):
        zone, facts, _, _, _ = fixture()
        self.assertEqual({f["твердження"]["код"] for f in facts},
                         {"ґрунт.H_percent", "ґрунт.Ca", "ґрунт.bulk_density", "ґрунт.ЄКО"})
        self.assertTrue(all(f["джерела"][0]["запис_sha256"] for f in facts))
        changed = copy.deepcopy(zone)
        changed["K"] = 200.0
        unrelated = первинні_факти_р1("H", "F", [("2026", "row1", changed)], "soil-sha", PRODUCER)
        self.assertEqual([(f["id"], f["revision"]) for f in facts[:3]],
                         [(f["id"], f["revision"]) for f in unrelated])
        changed["H_percent"] = 25.0
        related = первинні_факти_р1("H", "F", [("2026", "row1", changed)], "soil-sha", PRODUCER)
        self.assertEqual(facts[0]["id"], related[0]["id"])
        self.assertNotEqual(facts[0]["revision"], related[0]["revision"])
        self.assertEqual(facts[1]["revision"], related[1]["revision"])

    def test_exact_chain_requires_all_four_inputs_and_positive_book_output(self):
        _, facts, action, trace, book = fixture()
        result = перевірити_р1(action, {"факти": facts}, trace, book)
        self.assertEqual(result["стан"], "простежено_до_первинних_фактів_і_книги")
        self.assertEqual(len(result["первинні_факти"]), 4)
        self.assertIsNone(result["майбутній_ефект"])
        self.assertNotIn("норма", result["слід_книги"])

    def test_stale_revision_and_cross_field_input_fail_closed(self):
        _, facts, action, trace, book = fixture()
        bad = copy.deepcopy(trace)
        bad["рядки"][0]["revision"] = "old"
        self.assertEqual(перевірити_р1(action, {"факти": facts}, bad, book)["стан"], "відкрито")
        bad = copy.deepcopy(facts)
        bad[0]["область"]["поле_id"] = "OTHER"
        self.assertEqual(перевірити_р1(action, {"факти": bad}, trace, book)["стан"], "відкрито")
        bad_trace = copy.deepcopy(trace)
        bad_trace["рядки"][0]["господарство_id"] = "OTHER"
        self.assertEqual(перевірити_р1(action, {"факти": facts}, bad_trace, book)["стан"], "відкрито")

    def test_missing_input_or_current_k_only_trace_stays_open(self):
        _, facts, action, trace, book = fixture()
        bad = copy.deepcopy(trace)
        del bad["рядки"][0]["входи_вапна"][0]["факти"]["Ca"]
        self.assertEqual(перевірити_р1(action, {"факти": facts}, bad, book)["стан"], "відкрито")
        current = {"схема": "fieldfactor.trace/v1", "рядки": [
            {"finding_id": "soil-k", "revision": "k-rev", "поле": "F", "status": "застосовано",
             "effect_after": {"K2O_норма_книги_кг_га": 10}}]}
        result = перевірити_р1(action, {"факти": facts}, current, book)
        self.assertEqual(result["стан"], "відкрито")
        self.assertIn("сліду Р1", result["чого_бракує"])
        self.assertEqual(перевірити_р1(action, {"факти": facts}, trace)["стан"], "відкрито")
        wrong_book = copy.deepcopy(book)
        wrong_book["crop"]["вапно_зони"][0]["знач"] = 0
        self.assertEqual(перевірити_р1(action, {"факти": facts}, trace, wrong_book)["стан"], "відкрито")
        changed_input = copy.deepcopy(book)
        changed_input["crop"]["входи_вапна"][0]["значення"]["Hp"] = 25
        self.assertEqual(перевірити_р1(action, {"факти": facts}, trace, changed_input)["стан"], "відкрито")

    def test_trace_builder_uses_same_zone_and_rejects_stale_projection(self):
        _, facts, action, _, book = fixture()
        book["crop"]["зони_ід"] = ["1"]
        book["crop"]["висновки_зон"] = [{"finding_id": "k", "revision": "k-r1",
                                           "zone_id": "F_Z1", "sample_id": "S1"}]
        row, refs = підготувати_слід_р1(facts, book, "H", "F", "book-code")
        self.assertEqual(set(refs), set(action["залежності"]["факти"]))
        self.assertEqual(row["входи_вапна"][0]["значення"]["H_percent"], 20.0)
        row["finding_id"], row["revision"] = action["id"], action["revision"]
        self.assertEqual(перевірити_р1(action, {"факти": facts},
                                       {"схема": "fieldfactor.trace/v1", "рядки": [row]}, book)["стан"],
                         "простежено_до_первинних_фактів_і_книги")
        book["crop"]["висновки_зон"][0]["sample_id"] = "different"
        self.assertEqual(підготувати_слід_р1(facts, book, "H", "F", "book-code"), (None, []))
        book["crop"]["висновки_зон"][0]["sample_id"] = "S1"
        book["crop"]["входи_вапна"][0]["значення"]["BD"] = 1.2
        self.assertEqual(підготувати_слід_р1(facts, book, "H", "F", "book-code"), (None, []))

    def test_subject_links_exposes_exact_r1_chain(self):
        _, facts, action, trace, book = fixture()
        row, = перевірити_предметні_звязки(
            {"факти": facts, "висновки": [action]}, trace, поле_id="F", книга=book)
        self.assertEqual(row["стан"], "простежено_до_первинних_фактів_і_книги")
        self.assertEqual(len(row["первинні_факти"]), 4)
        self.assertIsNone(row["прогноз_майбутнього_ефекту"])


if __name__ == "__main__":
    unittest.main()
