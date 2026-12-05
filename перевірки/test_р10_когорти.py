# -*- coding: utf-8 -*-
"""Синтетична звірка Р10 із повним знаменником когорти Р5."""
import copy
import hashlib
import json
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import висновки as В
from app.core.аналітика_поля import р10_когорти as Р10


class Р10Когорти(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ff-r10-cohort-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.values = {"A": {2020: 2.2, 2023: 2.0},
                       "B": {2020: 2.0, 2023: 2.2},
                       "C": {2020: 1.8, 2023: 1.8}}
        self.graph = {"схема": "fieldfactor.r5.evidence/v1",
                      "стан": "відтворено_з_первинних",
                      "господарство_sha256": В.sha256("TEST"),
                      "поле_sha256": В.sha256("A"), "revision": "g" * 64,
                      "джерела": []}
        for f, years in self.values.items():
            directory = self.root / "TEST" / f
            directory.mkdir(parents=True)
            (directory / "поле.json").write_text("{}", encoding="utf8")
            path = directory / "історія" / "загальне.json"
            path.parent.mkdir()
            rows = {str(y): {"культура": "Соняшник", "урожай_т_га": v}
                    for y, v in years.items()}
            path.write_text(json.dumps({"роки": rows}, ensure_ascii=False), encoding="utf8")
        self._graph_rows()
        self.seasons = [{"рік": str(y), "культура": "Соняшник",
                         "урожай": self.values["A"][y],
                         "медіана": round(statistics.median(self.values[f][y] for f in self.values), 2),
                         "полів": 3,
                         "індекс": self.values["A"][y] / statistics.median(self.values[f][y] for f in self.values)}
                        for y in (2020, 2023)]
        self.breakdown = {"культура": "Соняшник", "роки": [2020, 2023]}

    def _graph_rows(self):
        self.graph["джерела"] = []
        for year in (2020, 2023):
            members = []
            for f in self.values:
                path = self.root / "TEST" / f / "історія" / "загальне.json"
                value = self.values[f][year]
                members.append({"поле_sha256": В.sha256(f),
                                "source_id": f"{f}/історія/загальне.json#роки/{year}",
                                "запис_культура_sha256": В.sha256("Соняшник"),
                                "запис_урожай_sha256": В.sha256(value),
                                "файл_sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
            self.graph["джерела"].append({"рік": str(year),
                                          "культура_sha256": В.sha256("Соняшник"),
                                          "n": 3,
                                          "медіана_т_га": statistics.median(self.values[f][year] for f in self.values),
                                          "члени": members})

    def _run(self):
        return Р10.підготувати(self.root, "TEST", "A", self.seasons, self.breakdown, self.graph)

    def _action(self):
        basis = ("соняшник у 2020, 2023 (найменший інтервал 3); на полі: "
                 "2020 — 1,10, 2023 — 1,00 медіани; таблиця ротації: не раніше ніж через 7")
        nature = ("таблиця ротації без затвердження Власником (статус «попередній»); "
                  "користь невідома: сезонів культури на полі — 2, з орієнтиром — 2 "
                  "(1,10, 1,00 медіани); вплив короткого інтервалу від рівня поля й "
                  "погоди років не відділити")
        action = {"правило": "Р10", "підстава": basis, "природа": nature}
        canonical = {"твердження": {"код": "дія.Р10"},
                     "подання": {"запис": {"підстава": basis, "природа": nature}}}
        return action, canonical

    def test_exact_cohort_source_and_stable_id_revision(self):
        result = self._run()
        self.assertTrue(result["готове_до_приєднання"], result["прогалини"])
        self.assertEqual(len(result["факти"]), 2)
        self.assertEqual(result["залежності_id_revision"],
                         [В.посилання(f) for f in result["факти"]])
        self.assertEqual([len(f["джерела"]) for f in result["факти"]], [3, 3])
        self.assertEqual(self._run()["залежності_id_revision"], result["залежності_id_revision"])
        self.assertIsNone(result["факти"][0]["обґрунтування"].get("майбутній_ефект_т_га"))
        self.assertIn("не доведено", result["факти"][0]["обґрунтування"]["причинність"])

    def test_unrelated_source_note_preserves_revision(self):
        before = self._run()
        path = self.root / "TEST" / "B" / "історія" / "загальне.json"
        payload = json.loads(path.read_text("utf8"))
        payload["роки"]["2020"]["примітка"] = "synthetic"
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        self._graph_rows()
        after = self._run()
        self.assertEqual(before["залежності_id_revision"], after["залежності_id_revision"])
        self.assertNotEqual(before["факти"][0]["джерела"][1]["файл_sha256"],
                            after["факти"][0]["джерела"][1]["файл_sha256"])

    def test_changed_yield_changes_revision_after_graph_rebuild(self):
        before = self._run()
        path = self.root / "TEST" / "B" / "історія" / "загальне.json"
        payload = json.loads(path.read_text("utf8"))
        payload["роки"]["2020"]["урожай_т_га"] = 2.1
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        self.values["B"][2020] = 2.1
        self._graph_rows()
        self.seasons[0]["медіана"] = 2.1
        self.seasons[0]["індекс"] = 2.2 / 2.1
        after = self._run()
        self.assertTrue(after["готове_до_приєднання"])
        self.assertNotEqual(before["залежності_id_revision"][0],
                            after["залежності_id_revision"][0])
        self.assertEqual(before["факти"][0]["id"], after["факти"][0]["id"])

    def test_missing_cohort_member_fails_closed(self):
        self.graph["джерела"][0]["члени"].pop()
        self.assertFalse(self._run()["готове_до_приєднання"])

    def test_new_eligible_field_changes_denominator_and_fails_stale_graph(self):
        directory = self.root / "TEST" / "D"
        directory.mkdir(parents=True)
        (directory / "поле.json").write_text("{}", encoding="utf8")
        path = directory / "історія" / "загальне.json"
        path.parent.mkdir()
        path.write_text(json.dumps({"роки": {"2020": {"культура": "Соняшник",
                                                        "урожай_т_га": 1.9}}},
                                   ensure_ascii=False), encoding="utf8")
        self.assertFalse(self._run()["готове_до_приєднання"])

    def test_stale_primary_source_fails_closed(self):
        path = self.root / "TEST" / "B" / "історія" / "загальне.json"
        payload = json.loads(path.read_text("utf8"))
        payload["роки"]["2020"]["урожай_т_га"] = 2.1
        path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        self.assertFalse(self._run()["готове_до_приєднання"])

    def test_wrong_season_index_fails_closed(self):
        self.seasons[0]["індекс"] = 1.0
        self.assertFalse(self._run()["готове_до_приєднання"])

    def test_wrong_field_graph_fails_closed(self):
        self.graph["поле_sha256"] = В.sha256("B")
        self.assertFalse(self._run()["готове_до_приєднання"])

    def test_missing_graph_has_specific_gap(self):
        result = Р10.підготувати(self.root, "TEST", "A", self.seasons, self.breakdown, None)
        self.assertFalse(result["готове_до_приєднання"])
        self.assertIn("граф когорт Р5", result["прогалини"][0])

    def test_os_error_does_not_publish_private_path(self):
        from unittest.mock import patch
        with patch.object(Р10, "_sha_file", side_effect=OSError(r"C:\Private\farm\history.json")):
            result = self._run()
        self.assertFalse(result["готове_до_приєднання"])
        self.assertNotIn("C:\\Private", result["прогалини"][0])
        self.assertIn("OSError", result["прогалини"][0])

    def test_full_breakdown_requires_both_basis_and_nature(self):
        action, canonical = self._action()
        self.breakdown.update({"найменший_інтервал_років": 3, "орієнтир_років": 7})
        result = Р10.підготувати(self.root, "TEST", "A", self.seasons,
                                  self.breakdown, self.graph, дія=action, канон_дія=canonical)
        self.assertTrue(result["готове_до_повного_розкладу"], result["прогалини"])
        canonical["подання"]["запис"]["природа"] += " підміна"
        result = Р10.підготувати(self.root, "TEST", "A", self.seasons,
                                  self.breakdown, self.graph, дія=action, канон_дія=canonical)
        self.assertFalse(result["готове_до_повного_розкладу"])

    def test_normalization_preserves_exact_refs(self):
        result = self._run()
        refs = result["залежності_id_revision"][:]
        facts = copy.deepcopy(result["факти"])
        normalized = В.винести_походження({"факти": facts, "висновки": []})
        self.assertEqual(refs, [В.посилання(f) for f in normalized["факти"]])
        self.assertEqual(normalized["факти"][0]["джерела"][0]["source_id"],
                         "A/історія/загальне.json#роки/2020")
        self.assertEqual(len(normalized["походження"][facts[0]["id"]]), 3)


if __name__ == "__main__":
    unittest.main()
