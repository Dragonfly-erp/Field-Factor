# -*- coding: utf-8 -*-
"""Синтетичні перевірки первинного графа Р8; даних господарств тут немає."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import р8_докази as Р8


SOURCE = Path(__file__).resolve().parents[1] / "app" / "core" / "аналітика_поля" / "факти.py"
MAP = Р8.завантажити_мапу_ДР(SOURCE)
PRODUCER = {"модуль": "синтетичний тест", "код_sha256": "a" * 64}


def подія(event_id, name, cls, code):
    return {"event_id": event_id, "product_id": name, "препарат": name,
            "клас": cls, "moa_code": code}


def розбіжність(year, name, kind, observed, expected, active):
    return {"рік": year, "препарат": name, "що": kind, "у_даних": observed,
            "за_каталогом": expected, "діючі": active}


class R8EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.h = self.root / "захист.json"
        self.c = self.root / "звірені_препарати.json"
        self.m = SOURCE
        self.rows = [
            {"назва": "A", "клас": "гербіцид", "др": [{"назва": "гліфосат"}]},
            {"назва": "B", "клас": "інсектицид", "др": [{"назва": "ацетаміприд"}]},
        ]

    def run_case(self, events, expected, *, rows=None, mapping=None):
        years = {"2025": {"_події": events}}
        self.h.write_text(json.dumps({"роки": years}, ensure_ascii=False), "utf8")
        self.c.write_text(json.dumps({"препарати": self.rows if rows is None else rows}, ensure_ascii=False), "utf8")
        return Р8.підготувати("synthetic", "field", years, self.h, self.c, self.m,
                            MAP if mapping is None else mapping, expected, PRODUCER)

    def test_non_herbicide_class_error_gets_event_and_catalogue_fact(self):
        expected = [розбіжність("2025", "B", "клас", "гербіцид", "інсектицид", ["ацетаміприд"])]
        result = self.run_case([подія("e1", "B", "гербіцид", None)], expected)
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(len(result["факти"]), 2)
        self.assertEqual(result["факти"][0]["джерела"][0]["рядок_або_json_path"], "роки/2025/_події/0")
        self.assertEqual(result["факти"][1]["джерела"][0]["рядок_або_json_path"], "препарати/1")
        self.assertEqual(set(result["залежності_id_revision"]),
                         {f["id"] + "@" + f["revision"] for f in result["факти"]})

    def test_hrac_mismatch_reconstructs_exact_group(self):
        expected = [розбіжність("2025", "A", "група HRAC", "HRAC 2", "HRAC 9", ["гліфосат"])]
        result = self.run_case([подія("e2", "A", "гербіцид", "HRAC 2")], expected)
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(result["розбіжності"][0]["запис"], expected[0])
        self.assertEqual(result["факти"][2]["джерела"][0]["рядок_або_json_path"], "ДР_EN/гліфосат")

    def test_wrong_class_does_not_require_journal_hrac(self):
        expected = [розбіжність("2025", "A", "клас", "інсектицид", "гербіцид", ["гліфосат"])]
        result = self.run_case([подія("e1", "A", "інсектицид", None)], expected)
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(result["прогалини"], [])

    def test_duplicate_names_are_a_multiset_not_deduplicated_text(self):
        event = подія(None, "A", "гербіцид", "HRAC 2")
        expected = [розбіжність("2025", "A", "група HRAC", "HRAC 2", "HRAC 9", ["гліфосат"])] * 2
        result = self.run_case([event, event], expected)
        self.assertTrue(result["готове_до_приєднання"])
        self.assertEqual(len(result["розбіжності"]), 2)
        self.assertEqual([f["джерела"][0]["рядок_або_json_path"] for f in result["факти"][:2]],
                         ["роки/2025/_події/0", "роки/2025/_події/1"])
        missing_one = self.run_case([event, event], expected[:1])
        self.assertFalse(missing_one["готове_до_приєднання"])

    def test_catalogue_ambiguity_fails_closed(self):
        result = self.run_case([подія("e1", "A", "гербіцид", "HRAC 2")], [],
                               rows=[self.rows[0], self.rows[0]])
        self.assertFalse(result["готове_до_приєднання"])
        self.assertTrue(any("не знайдено однозначно" in x for x in result["прогалини"]))

    def test_unmapped_active_or_missing_product_is_partial(self):
        result = self.run_case([подія("e1", "A", "гербіцид", "HRAC 2")], [], mapping={})
        self.assertFalse(result["готове_до_приєднання"])
        self.assertTrue(any("не збігається" in x for x in result["прогалини"]))
        missing = self.run_case([подія("e3", "missing", "гербіцид", "HRAC 2")], [])
        self.assertFalse(missing["готове_до_приєднання"])

    def test_event_revision_changes_without_changing_identity(self):
        a = self.run_case([подія("e1", "A", "гербіцид", "HRAC 2")],
                          [розбіжність("2025", "A", "група HRAC", "HRAC 2", "HRAC 9", ["гліфосат"])])
        b = self.run_case([подія("e1", "A", "гербіцид", "HRAC 3")],
                          [розбіжність("2025", "A", "група HRAC", "HRAC 3", "HRAC 9", ["гліфосат"])])
        self.assertEqual(a["факти"][0]["id"], b["факти"][0]["id"])
        self.assertNotEqual(a["факти"][0]["revision"], b["факти"][0]["revision"])
        self.assertEqual(a["факти"][1]["revision"], b["факти"][1]["revision"])

    def test_duplicate_event_id_and_source_divergence_fail_closed(self):
        events = [подія("same", "A", "гербіцид", "HRAC 2"),
                  подія("same", "A", "гербіцид", "HRAC 2")]
        expected = [розбіжність("2025", "A", "група HRAC", "HRAC 2", "HRAC 9", ["гліфосат"])] * 2
        duplicate = self.run_case(events, expected)
        self.assertFalse(duplicate["готове_до_приєднання"])
        self.assertTrue(any("повторний event_id" in x for x in duplicate["прогалини"]))
        self.h.write_text(json.dumps({"роки": {"2025": {"_події": []}}}), "utf8")
        divergent = Р8.підготувати("synthetic", "field", {"2025": {"_події": events}},
                                self.h, self.c, self.m, MAP, expected, PRODUCER)
        self.assertFalse(divergent["готове_до_приєднання"])
        self.assertTrue(any("відрізняється" in x for x in divergent["прогалини"]))

    def test_ast_loader_reads_literal_without_executing_module(self):
        source = self.root / "мапа.py"
        source.write_text("ДР_EN = {'a': (None, '9')}\nraise RuntimeError('must not run')\n", "utf8")
        self.assertEqual(Р8.завантажити_мапу_ДР(source), {"a": (None, "9")})
        for body in ("ДР_EN = {'a': ('x', '9')}\nДР_EN = {'b': ('y', '2')}",
                     "ДР_EN = {'a': ('x', '9'), 'a': ('y', '2')}",
                     "ДР_EN = make_mapping()"):
            source.write_text(body, "utf8")
            with self.assertRaises(ValueError):
                Р8.завантажити_мапу_ДР(source)

    def test_malformed_json_is_partial_not_exception(self):
        event = подія("e1", "A", "гербіцид", "HRAC 2")
        expected = [розбіжність("2025", "A", "група HRAC", "HRAC 2", "HRAC 9", ["гліфосат"])]
        self.run_case([event], expected)
        self.h.write_text("{ broken", "utf8")
        result = Р8.підготувати("synthetic", "field", {"2025": {"_події": [event]}},
                               self.h, self.c, self.m, MAP, expected, PRODUCER)
        self.assertFalse(result["готове_до_приєднання"])
        self.assertEqual(result["факти"], [])
        self.assertTrue(any("JSON" in x for x in result["прогалини"]))


if __name__ == "__main__":
    unittest.main()
