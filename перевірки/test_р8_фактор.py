# -*- coding: utf-8 -*-
"""Синтетичний шлюз фактора якості даних Р8."""
import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import р8_докази as Р8, р8_фактор as Ф
from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля import релевантність as Р


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "app" / "core" / "аналітика_поля" / "факти.py"
MAP = Р8.завантажити_мапу_ДР(SOURCE)


class R8FactorTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        journal, catalogue = root / "захист.json", root / "звірені_препарати.json"
        self.journal, self.catalogue = journal, catalogue
        event = {"event_id": "e1", "product_id": "A", "препарат": "A", "клас": "гербіцид", "moa_code": "HRAC 2"}
        years = {"2025": {"_події": [event]}}
        journal.write_text(json.dumps({"роки": years}, ensure_ascii=False), "utf8")
        catalogue.write_text(json.dumps({"препарати": [{"назва": "A", "клас": "гербіцид",
                                                     "др": [{"назва": "гліфосат"}]}]}, ensure_ascii=False), "utf8")
        discrepancy = {"рік": "2025", "препарат": "A", "що": "група HRAC", "у_даних": "HRAC 2",
                       "за_каталогом": "HRAC 9", "діючі": ["гліфосат"]}
        self.years, self.discrepancy = years, discrepancy
        self.evidence = Р8.підготувати("synthetic", "field", years, journal, catalogue, SOURCE,
                                      MAP, [discrepancy], {"код_sha256": "a" * 64})
        self.assertTrue(self.evidence["готове_до_приєднання"])
        self.action = {"schema": "fieldfactor.finding/v1", "id": "action", "revision": "rev1",
                       "тип": "оцінка_рішення", "область": {"господарство_id": "synthetic", "поле_id": "field", "сезон": 2026},
                       "твердження": {"код": "дія.Р8"}, "подання": {"запис": {"правило": "Р8"}},
                       "залежності": {"розкладено_на_факти": "так",
                                        "факти": list(self.evidence["залежності_id_revision"])}}
        self.record = {"дії": [{"правило": "Р8", "finding_id": "action", "revision": "rev1"}],
                       "докази_Р8": self.evidence}

    def build(self, record=None, findings=None, provenance=None):
        return Ф.зібрати(self.record if record is None else record,
                         self.evidence["факти"] + [self.action] if findings is None else findings,
                         господарство="synthetic", поле="field", сезон=2026,
                         виробник_sha256="b" * 64, походження=provenance)

    def test_full_graph_links_exact_action_without_effect(self):
        factor = self.build()
        self.assertEqual(factor["напрями_рішень"], ["захист"])
        self.assertEqual(factor["пов'язані_дії"], ["action"])
        self.assertEqual(factor["джерела"][0]["пов'язана_дія"], "action@rev1")
        self.assertEqual(factor["значення_поля"]["розбіжностей"], 1)
        self.assertEqual(factor["значення_поля"]["простежених_розбіжностей"], 1)
        self.assertEqual(factor["значення_поля"]["статус_відтворення"], "перевірено")
        self.assertIsNone(factor["історичний_вплив_т_га"])
        self.assertIsNone(factor["майбутній_ефект_грн"])

    def test_wrong_revision_or_incomplete_action_graph_unlinks(self):
        record = copy.deepcopy(self.record)
        record["дії"][0]["revision"] = "other"
        self.assertEqual(self.build(record)["пов'язані_дії"], [])
        findings = copy.deepcopy(self.evidence["факти"] + [self.action])
        findings[-1]["залежності"]["факти"] = findings[-1]["залежності"]["факти"][:-1]
        self.assertEqual(self.build(findings=findings)["пов'язані_дії"], [])
        findings[-1]["залежності"]["факти"] = list(self.evidence["залежності_id_revision"])
        findings[-1]["залежності"]["розкладено_на_факти"] = "частково"
        self.assertEqual(self.build(findings=findings)["пов'язані_дії"], [])

    def test_rank_only_action_revision_updates_provenance_not_factor_revision(self):
        before = self.build()
        record = copy.deepcopy(self.record)
        findings = copy.deepcopy(self.evidence["факти"] + [self.action])
        record["дії"][0]["revision"] = "rank-only-rev"
        findings[-1]["revision"] = "rank-only-rev"
        after = self.build(record=record, findings=findings)
        self.assertEqual(before["значення_поля"], after["значення_поля"])
        self.assertEqual(before["revision"], after["revision"])
        self.assertEqual(after["джерела"][0]["пов'язана_дія"], "action@rank-only-rev")
        self.assertNotEqual(before["джерела"], after["джерела"])

    def test_changed_primary_event_changes_factor_revision(self):
        before = self.build()
        years = copy.deepcopy(self.years)
        years["2025"]["_події"][0]["event_id"] = "e2"
        self.journal.write_text(json.dumps({"роки": years}, ensure_ascii=False), "utf8")
        evidence = Р8.підготувати("synthetic", "field", years, self.journal, self.catalogue,
                                  SOURCE, MAP, [self.discrepancy], {"код_sha256": "a" * 64})
        self.assertTrue(evidence["готове_до_приєднання"])
        record = copy.deepcopy(self.record)
        record["докази_Р8"] = evidence
        record["дії"][0]["revision"] = "evidence-change-rev"
        action = copy.deepcopy(self.action)
        action["revision"] = "evidence-change-rev"
        action["залежності"]["факти"] = list(evidence["залежності_id_revision"])
        after = self.build(record=record, findings=evidence["факти"] + [action])
        self.assertEqual(after["пов'язані_дії"], ["action"])
        self.assertEqual(before["значення_поля"], after["значення_поля"])
        self.assertNotEqual(before["revision"], after["revision"])

    def test_missing_or_tampered_primary_fact_unlinks(self):
        self.assertEqual(self.build(findings=[self.action])["пов'язані_дії"], [])
        findings = copy.deepcopy(self.evidence["факти"] + [self.action])
        findings[0]["джерела"][0]["рядок_або_json_path"] = "роки/2025/_події/999"
        self.assertEqual(self.build(findings=findings)["пов'язані_дії"], [])
        record = copy.deepcopy(self.record)
        record["докази_Р8"]["розбіжності"][0]["запис"]["за_каталогом"] = "HRAC 2"
        self.assertEqual(self.build(record)["пов'язані_дії"], [])

    def test_partial_evidence_keeps_qualitative_factor_without_action(self):
        record = copy.deepcopy(self.record)
        record["докази_Р8"]["готове_до_приєднання"] = False
        record["докази_Р8"]["стан"] = "частково"
        record["докази_Р8"]["прогалини"] = ["каталожний рядок неоднозначний"]
        factor = self.build(record)
        self.assertEqual(factor["напрями_рішень"], [])
        self.assertEqual(factor["пов'язані_дії"], [])
        self.assertEqual(factor["причина_без_дії"], "каталожний рядок неоднозначний")
        self.assertEqual(factor["бракує"], "каталожний рядок неоднозначний")
        self.assertIsNone(factor["значення_поля"]["розбіжностей"])
        self.assertEqual(factor["значення_поля"]["простежених_розбіжностей"], 0)
        self.assertEqual(factor["значення_поля"]["відтворених_розбіжностей"], 1)
        self.assertEqual(factor["значення_поля"]["статус_відтворення"], "непідтверджено")
        self.assertIsNone(factor["історичний_вплив_грн"])
        matrix = Р.матриця_поля({"фактори_поля": [factor], "дії": []})
        protection = next(c for c in matrix["матриця"] if c["factor_id"] == Ф.FACTOR_ID
                          and c["напрям_рішення"] == "захист")
        self.assertEqual(protection["статус"], "не_оцінено")
        self.assertEqual(protection["доказ_зв'язку"], [])
        self.assertTrue(any(q["factor_id"] == Ф.FACTOR_ID and q["чого_бракує"] == "каталожний рядок неоднозначний"
                            for q in matrix["відкриті_питання"]))

    def test_canonical_provenance_normalization_preserves_exact_link(self):
        canonical = В.набір({}, copy.deepcopy(self.evidence["факти"]), [copy.deepcopy(self.action)])
        self.assertNotIn("файл_sha256", canonical["факти"][0]["джерела"][0])
        self.assertIn("файл_sha256", canonical["походження"][canonical["факти"][0]["id"]]["0"])
        records = canonical["факти"] + canonical["висновки"]
        factor = self.build(findings=records, provenance=canonical["походження"])
        self.assertEqual(factor["пов'язані_дії"], ["action"])
        lost = copy.deepcopy(canonical["походження"])
        del lost[canonical["факти"][0]["id"]]["0"]["запис_sha256"]
        self.assertEqual(self.build(findings=records, provenance=lost)["пов'язані_дії"], [])


if __name__ == "__main__":
    unittest.main()
