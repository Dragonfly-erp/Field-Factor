import hashlib
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.файлові_шляхи import системний_шлях
from app.core.знання_живлення import _запис_з_перечитуванням
from app.core.паспорт_рішення import опублікувати_історію, паспорт_живлення, збережені_паспорти


class ПаспортРішення(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.farm, self.field = "Навчальна ферма", "Ділянка-А"
        self.record = {"schema": "fieldfactor.finding/v1", "тип": "розрахунок",
                       "id": "example", "revision": hashlib.sha256(b"evidence").hexdigest(),
                       "область": {"господарство_id": self.farm, "поле_id": self.field},
                       "твердження": {"код": "поле.Фактор_поля", "значення": {"Фактор_поля": 1.02}}}
        self.file = self.root / "висновки.json"
        self.data = {"схема": "fieldfactor.findings/v1", "маніфест": {"сезон": 2020},
                     "факти": [], "висновки": [self.record]}
        self.file.write_text(json.dumps(self.data), encoding="utf-8")

    def project(self, day, field=None):
        response = {"культура": "Навчальна культура", "знання_живлення": {
            "дата_рішення": day, "стан": "невідомо", "передано": False, "причина": "Немає протоколу"}}
        return паспорт_живлення(self.root, self.farm, field or self.field, 2021, response)

    def publish(self):
        return опублікувати_історію(self.root, self.farm, self.field, self.file, "2021-01-10")

    def test_time_field_and_revision(self):
        self.publish()
        self.assertFalse(self.project("2021-01-09")["історія"])
        self.assertFalse(self.project("2021-01-10", "Ділянка-Б")["історія"])
        p = self.project("2021-01-10")
        self.assertEqual(p["профіль"]["значення"]["Фактор_поля"], 1.02)
        self.assertEqual(p, self.project("2021-01-10"))
        self.assertEqual(p, збережені_паспорти(self.root, self.farm, self.field, p["версія"]))
        self.assertIsNone(збережені_паспорти(self.root, self.farm, "Ділянка-Б", p["версія"]))

    def test_damaged_evidence_is_not_used(self):
        saved = self.publish()
        saved.write_bytes(b'{}')
        p = self.project("2021-01-10")
        self.assertFalse(p["профіль"])
        self.assertIn("цілісність", p["стан_історії"])

    def test_conflicting_editions_do_not_overwrite(self):
        first = self.publish()
        self.record["revision"] = hashlib.sha256(b"updated").hexdigest()
        self.record["твердження"]["значення"]["Фактор_поля"] = 1.03
        self.file.write_text(json.dumps(self.data), encoding="utf-8")
        second = self.publish()
        self.assertNotEqual(first, second)
        self.assertTrue(first.exists())
        self.assertFalse(self.project("2021-01-10")["профіль"])

    def test_deep_private_folder(self):
        тимчасова = self.root.resolve()
        self.root = тимчасова / ("nested" * 12) / ("context" * 12)
        self.assertTrue(self.root.is_relative_to(тимчасова))
        self.addCleanup(shutil.rmtree, системний_шлях(тимчасова / ("nested" * 12)), True)
        self.publish()
        passport = self.project("2021-01-10")
        stored = збережені_паспорти(self.root, self.farm, self.field, passport["версія"])
        self.assertEqual(stored, passport)
        self.assertGreater(len(str(self.root)) + len(passport["версія"]) + 55, 260)

    def test_deep_finding_and_solver_trace(self):
        root = self.root / ("field" * 17) / ("snapshot" * 10)
        self.addCleanup(shutil.rmtree, системний_шлях(root.parent), True)
        data = b'{"revision":1}'
        digest = hashlib.sha256(data).hexdigest()
        for item in ("висновки.json", "сліди/живлення.json"):
            target = root / "_прогони_ядра" / self.farm / self.field / "2021" / "живлення" / digest / item
            self.assertGreater(len(str(target)), 260)
            actual, ref = _запис_з_перечитуванням(root, target, data, digest)
            self.assertEqual(actual, {"revision": 1})
            self.assertEqual(ref, {"файл": target.relative_to(root).as_posix(), "sha256": digest})
            self.assertEqual(системний_шлях(root / ref["файл"]).read_bytes(), data)
            self.assertEqual(_запис_з_перечитуванням(root, target, data, digest), (actual, ref))

    def test_other_field_cannot_be_published(self):
        with self.assertRaises(ValueError):
            опублікувати_історію(self.root, self.farm, "Ділянка-Б", self.file, "2021-01-10")
        with self.assertRaises(ValueError):
            збережені_паспорти(self.root, self.farm, "../шлях")


if __name__ == "__main__":
    unittest.main()
