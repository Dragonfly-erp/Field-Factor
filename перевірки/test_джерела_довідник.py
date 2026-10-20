# -*- coding: utf-8 -*-
"""Довідник «Джерела»: імпорт ≠ дозвіл застосувати.

Засів із параметрів коду ідемпотентний; кожен засіяний запис має
«Дозволено для рішень: ні»; запис без типу не приймається; шар
господарства лежить окремо й позначений.
"""
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import directory  # noqa: E402
from app.core.атоми import джерела_довідник as ДЖД  # noqa: E402


class Засів(unittest.TestCase):
    def setUp(self):
        self.тимч = tempfile.mkdtemp(prefix="ff-джерела-")
        self._файл = directory.ФАЙЛ
        directory.ФАЙЛ = os.path.join(self.тимч, "довідники.json")

    def tearDown(self):
        directory.ФАЙЛ = self._файл
        shutil.rmtree(self.тимч, ignore_errors=True)

    def test_розділ_джерела_є_серед_розділів(self):
        self.assertIn("джерела", directory.ЗА_КЛЮЧЕМ)
        self.assertEqual(directory.ЗА_КЛЮЧЕМ["джерела"]["де"], "тут")

    def test_засів_ідемпотентний_і_без_дозволу(self):
        перший = ДЖД.засіяти(КОРІНЬ)
        self.assertGreater(перший["added"], 5)
        другий = ДЖД.засіяти(КОРІНЬ)
        self.assertEqual(другий["added"], 0)
        self.assertEqual(другий["total"], перший["total"])
        for е in directory.перелік(КОРІНЬ, "джерела"):
            self.assertEqual(е["decision_use_authorized"], "ні")
            self.assertTrue(е["де_вжито"])

    def test_кандидати_включають_матрицю_висновків_і_книги_власника(self):
        к = ДЖД.кандидати_з_коду(КОРІНЬ)
        де = " ".join(e["де_вжито"] for e in к)
        self.assertIn("матриця_висновків", де)
        self.assertTrue(any(e["тип"] == "власник" for e in к))

    def test_запис_без_типу_не_приймається(self):
        з = directory.перевірити("джерела", {"назва": "Щось"})
        self.assertTrue(any(x["вага"] == "помилка" for x in з))


class ШарГосподарства(unittest.TestCase):
    def test_запис_господарства_позначений_і_не_змішується_із_загальним(self):
        корінь = tempfile.mkdtemp(prefix="ff-дж-госп-")
        try:
            р = ДЖД.зберегти_у_господарство(корінь, "Г1", {"назва": "Таблиця господарства", "тип": "таблиця"})
            self.assertTrue(р["гаразд"])
            свої = ДЖД.довідник_господарства(корінь, "Г1")
            self.assertEqual(len(свої), 1)
            self.assertEqual(свої[0]["шар"], "господарство")
            self.assertEqual(свої[0]["decision_use_authorized"], "ні")
            self.assertEqual(ДЖД.довідник_господарства(корінь, "Г2"), [])
            # видалення — за ключем і лише у шарі господарства
            в = ДЖД.видалити_у_господарстві(корінь, "Г1", свої[0]["ключ"])
            self.assertTrue(в["гаразд"])
            self.assertEqual(ДЖД.довідник_господарства(корінь, "Г1"), [])
            self.assertFalse(ДЖД.видалити_у_господарстві(корінь, "Г1", "немає")["гаразд"])
        finally:
            shutil.rmtree(корінь, ignore_errors=True)

    def test_запис_без_типу_не_приймається_і_в_господарстві(self):
        корінь = tempfile.mkdtemp(prefix="ff-дж-госп2-")
        try:
            р = ДЖД.зберегти_у_господарство(корінь, "Г1", {"назва": "Без типу"})
            self.assertFalse(р["гаразд"])
            self.assertTrue(any(з["вага"] == "помилка" for з in р["зауваги"]))
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
