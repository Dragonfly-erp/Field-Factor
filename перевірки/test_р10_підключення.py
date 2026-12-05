# -*- coding: utf-8 -*-
"""Синтетичні адресні перевірки первинних залежностей Р10."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля import р10_підключення as Р10


class Р10Підключення(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="ff-r10-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.run = self.root / "run"
        self.snapshot = self.root / "source"
        self.table = self.root / "інтервали_повернення.csv"
        self.table.write_text("crop,minReturnYears,reason\nСоняшник,7,попередній\n", encoding="utf8")
        self.years = {
            "2020": {"культура": "Соняшник", "урожай_т_га": 2.2,
                     "статус": "прийнято", "джерело": "облік"},
            "2021": {"культура": "Соя", "урожай_т_га": 2.4,
                     "статус": "прийнято", "джерело": "облік"},
            "2023": {"культура": "Соняшник", "урожай_т_га": 2.0,
                     "статус": "прийнято", "джерело": "облік"}}
        self.seasons = [
            {"рік": "2020", "культура": "Соняшник", "урожай": 2.2, "індекс": 1.1},
            {"рік": "2021", "культура": "Соя", "урожай": 2.4, "індекс": 0.9},
            {"рік": "2023", "культура": "Соняшник", "урожай": 2.0, "індекс": 1.0}]
        self.action = {
            "правило": "Р10", "що": "Соняшник — не частіше ніж раз на 7 років",
            "підстава": "соняшник у 2020, 2023 (найменший інтервал 3); на полі: "
                        "2020 — 1,10, 2023 — 1,00 медіани; таблиця ротації: не раніше ніж через 7",
            "інсайт": "Соняшник повертається частіше за таблицю ротації"}
        self.canonical = {
            "твердження": {"код": "дія.Р10", "людською": self.action["що"]},
            "область": {"господарство_id": "TEST", "поле_id": "F", "сезон": 2025},
            "подання": {"запис": {"що": self.action["що"], "підстава": self.action["підстава"],
                                 "інсайт": self.action["інсайт"]}}}
        self._write()

    def _write(self):
        params = self.run / "параметри.json"
        params.parent.mkdir(parents=True, exist_ok=True)
        if not params.is_file():
            params.write_text(json.dumps({"господарство": "TEST", "рік": 2025,
                                          "знімок": str(self.run / "знімок_сезону"),
                                          "_знімок_вихідний": str(self.snapshot)},
                                         ensure_ascii=False), encoding="utf8")
        for base in (self.snapshot / "TEST", self.run / "знімок_сезону" / "TEST"):
            path = base / "F" / "історія" / "загальне.json"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps({"роки": self.years}, ensure_ascii=False), encoding="utf8")
        derived = self.run / "дані" / "факти_F.json"
        derived.parent.mkdir(parents=True, exist_ok=True)
        derived.write_text(json.dumps({"сезони": self.seasons}, ensure_ascii=False), encoding="utf8")

    def _run(self, **kwargs):
        return Р10.підготувати(self.run, self.snapshot, "TEST", "F",
                             self.action, self.canonical, {"сезони": self.seasons},
                             self.table, **kwargs)

    def test_addressed_years_and_preliminary_row(self):
        result = self._run()
        self.assertTrue(result["готове_до_часткового_приєднання"])
        self.assertEqual(len(result["факти"]), 3)
        self.assertEqual(result["предметний_розклад"]["джерела_id_revision"],
                         result["залежності_id_revision"])
        self.assertEqual(len(result["залежності_id_revision"]), 3)
        self.assertEqual({f["твердження"]["код"] for f in result["факти"]},
                         {"історія.культура_року", "довідник.Р10.інтервал"})
        self.assertEqual(result["факти"][-1]["твердження"]["статус_методу"],
                         "попередній; не затверджений Власником")
        self.assertIn("когорт Р5", result["прогалини"][0])

    def test_broken_primary_encoding_returns_a_gap(self):
        path = self.snapshot / "TEST" / "F" / "історія" / "загальне.json"
        path.write_bytes(b"\xff\xfeinvalid")
        result = self._run()
        self.assertFalse(result["готове_до_часткового_приєднання"])
        self.assertTrue(result["прогалини"])

    def test_unrelated_history_attribute_does_not_change_revision(self):
        before = self._run()
        self.years["2020"]["стороння_примітка"] = "новий текст"
        self._write()
        after = self._run()
        self.assertEqual(before["залежності_id_revision"],
                         after["залежності_id_revision"])
        self.assertNotEqual(before["факти"][0]["джерела"][0]["файл_sha256"],
                            after["факти"][0]["джерела"][0]["файл_sha256"])

    def test_used_status_changes_revision(self):
        before = self._run()
        self.years["2020"]["статус"] = "уточнено"
        self._write()
        after = self._run()
        self.assertNotEqual(before["залежності_id_revision"][0],
                            after["залежності_id_revision"][0])

    def test_derived_yield_mismatch_fails_closed(self):
        self.years["2020"]["урожай_т_га"] = 3.1
        self._write()
        self.assertFalse(self._run()["готове_до_часткового_приєднання"])

    def test_source_view_mismatch_fails_closed(self):
        view = self.run / "знімок_сезону" / "TEST" / "F" / "історія" / "загальне.json"
        payload = json.loads(view.read_text("utf8"))
        payload["роки"]["2020"]["культура"] = "Соя"
        view.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        self.assertFalse(self._run()["готове_до_часткового_приєднання"])

    def test_forged_action_fails_closed(self):
        self.action["підстава"] += " вигадано"
        self.canonical["подання"]["запис"]["підстава"] = self.action["підстава"]
        self.assertFalse(self._run()["готове_до_часткового_приєднання"])

    def test_explicit_knowledge_date_is_not_assumed(self):
        result = self._run(дата_знань="2022-06-01")
        self.assertFalse(result["готове_до_часткового_приєднання"])
        self.assertIn("дата отримання", result["прогалини"][0])

    def test_date_in_run_params_is_not_ignored(self):
        params = self.run / "параметри.json"
        payload = json.loads(params.read_text("utf8"))
        payload["дата_знань"] = "2022-06-01"
        params.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf8")
        self.assertFalse(self._run()["готове_до_часткового_приєднання"])

    def test_duplicate_reference_row_fails_closed(self):
        self.table.write_text(self.table.read_text("utf8") +
                              "Соняшник,8,дубль\n", encoding="utf8")
        self.assertFalse(self._run()["готове_до_часткового_приєднання"])


if __name__ == "__main__":
    unittest.main()
