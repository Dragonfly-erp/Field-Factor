# -*- coding: utf-8 -*-
"""Р7: синтетичні події захисту, каталог і точний текст чинної дії."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import р7_захист as Р7


class Р7ЗахистTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ff-r7-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.primary = self.root / "primary.json"
        self.accepted = self.root / "accepted.json"
        self.catalog = self.root / "catalog.json"
        self.years = {"2022": {"_події": [{"event_id": "old", "препарат": "H",
                                               "клас": "гербіцид", "слот": 1}]},
                      "2024": {"_події": [
                          {"event_id": "f1", "препарат": "F", "клас": "гербіцид", "слот": 1},
                          {"event_id": "i1", "препарат": "I", "клас": "інсектицид", "слот": 1},
                          {"event_id": "h1", "препарат": "H", "клас": "гербіцид", "слот": 2}]}}
        self.rows = [{"назва": "F", "клас": "фунгіцид", "др": []},
                     {"назва": "I", "клас": "інсектицид", "др": []},
                     {"назва": "H", "клас": "гербіцид", "др": []}]
        basis = ("2024: 2 фунгіцидних та інсектицидних препаратів у 1 проходах "
                 "(за каталогом або класом журналу; десикант не враховано); дат, оглядів і порогів у даних немає "
                 "— чи обробки були за потребою, невідомо")
        self.action = {"правило": "Р7", "що": "Захист — за оглядами й порогами",
                       "підстава": basis}
        self.canonical = {"твердження": {"код": "дія.Р7", "людською": self.action["що"]},
                          "область": {"господарство_id": "TEST", "поле_id": "F", "сезон": 2025},
                          "подання": {"запис": {"що": self.action["що"], "підстава": basis}}}
        self.write()

    def write(self):
        payload = json.dumps({"роки": self.years}, ensure_ascii=False)
        self.primary.write_text(payload, encoding="utf8")
        self.accepted.write_text(payload, encoding="utf8")
        self.catalog.write_text(json.dumps({"препарати": self.rows}, ensure_ascii=False),
                                encoding="utf8")

    def run_case(self, **kwargs):
        return Р7.підготувати("TEST", "F", 2025, self.primary, self.accepted,
                              self.catalog, self.action, self.canonical, **kwargs)

    def test_exact_counts_and_all_events_are_addressed(self):
        result = self.run_case()
        self.assertTrue(result["готове_до_приєднання"], result["прогалини"])
        self.assertEqual(result["предметний_розклад"]["фунгіцидних_інсектицидних_препаратів"], 2)
        self.assertEqual(result["предметний_розклад"]["проходів"], 1)
        self.assertEqual(len(result["факти"]), 7)  # блок року + 3 події + 3 рядки каталогу
        self.assertEqual(len(result["залежності_id_revision"]), 7)
        self.assertEqual({f["твердження"]["код"] for f in result["факти"]},
                         {"захист.р7.рік", "захист.р7.подія", "захист.р7.каталог"})
        self.assertIn("не доводить", result["предметний_розклад"]["межа"])

    def test_herbicide_is_excluded_but_remains_in_denominator(self):
        result = self.run_case()
        events = [f["твердження"]["значення"] for f in result["факти"]
                  if f["твердження"]["код"] == "захист.р7.подія"]
        self.assertEqual(len(events), 3)
        self.assertEqual([e["клас_для_лічби"] for e in events],
                         ["фунгіцид", "інсектицид", "гербіцид"])

    def test_missing_catalog_row_uses_journal_class_explicitly(self):
        self.rows = [row for row in self.rows if row["назва"] != "F"]
        self.years["2024"]["_події"][0]["клас"] = "фунгіцид"
        self.write()
        result = self.run_case()
        self.assertTrue(result["готове_до_приєднання"], result["прогалини"])
        self.assertEqual(result["предметний_розклад"]["класів_із_журналу"], 1)
        first = next(f for f in result["факти"] if f["твердження"]["код"] == "захист.р7.подія"
                     and f["твердження"]["значення"]["препарат"] == "F")
        self.assertEqual(first["твердження"]["значення"]["джерело_класу"], "журнал")

    def test_source_view_divergence_fails_closed(self):
        self.accepted.write_text('{"роки":{}}', encoding="utf8")
        self.assertFalse(self.run_case()["готове_до_приєднання"])

    def test_duplicate_catalog_name_fails_closed(self):
        self.rows.append(dict(self.rows[0]))
        self.write()
        self.assertFalse(self.run_case()["готове_до_приєднання"])

    def test_changed_class_invalidates_old_action(self):
        self.rows[0]["клас"] = "гербіцид"
        self.write()
        self.assertFalse(self.run_case()["готове_до_приєднання"])

    def test_date_and_inspection_conflict_with_action(self):
        self.years["2024"]["_події"][0]["дата"] = "2024-05-01"
        self.write()
        self.assertFalse(self.run_case()["готове_до_приєднання"])
        self.years["2024"]["_події"][0].pop("дата")
        self.years["2024"]["огляд"] = {"стан": "є"}
        self.write()
        self.assertFalse(self.run_case()["готове_до_приєднання"])

    def test_forged_action_text_fails_closed(self):
        self.action["підстава"] += " вигадано"
        self.canonical["подання"]["запис"]["підстава"] = self.action["підстава"]
        self.assertFalse(self.run_case()["готове_до_приєднання"])

    def test_knowledge_date_fails_without_recorded_at(self):
        result = self.run_case(дата_знань="2024-12-31")
        self.assertFalse(result["готове_до_приєднання"])
        self.assertIn("режим на дату", result["прогалини"][0])

    def test_os_error_does_not_export_private_path(self):
        with patch.object(Path, "read_text", side_effect=PermissionError("C:\\private\\farm\\secret.json")):
            result = self.run_case()
        self.assertFalse(result["готове_до_приєднання"])
        self.assertNotIn("private", result["прогалини"][0])
        self.assertIn("PermissionError", result["прогалини"][0])

    def test_unrelated_note_does_not_revise_semantic_facts(self):
        before = self.run_case()
        self.years["2024"]["_події"][0]["примітка"] = "synthetic"
        self.write()
        after = self.run_case()
        self.assertTrue(after["готове_до_приєднання"])
        self.assertEqual(before["залежності_id_revision"], after["залежності_id_revision"])
        self.assertNotEqual(before["факти"][0]["джерела"][0]["файл_sha256"],
                            after["факти"][0]["джерела"][0]["файл_sha256"])


if __name__ == "__main__":
    unittest.main()
