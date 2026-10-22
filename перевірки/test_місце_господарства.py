# -*- coding: utf-8 -*-
"""Місце господарства й нове господарство (план «стиль A», К2): точка на карті
або населений пункт, перевірка координат, збіг назви — помилка, а не тихе
відкриття чужої теки; крок «Географія» у стані наповнення; контури для карти;
перелік населених пунктів без файла — чесне «ще не завантажено»."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import history, контури_господарства as КГ, населені_пункти as НП, онбординг as О  # noqa: E402
from app.core.catalog import Картотека, перевірити_місце  # noqa: E402

ТОЧКА = {"lat": 49.91, "lon": 28.45, "спосіб": "точка на карті"}


class МісцеГосподарства(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_місце_")
        self.карт = Картотека(self.к)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def _паспорт(self, г):
        with open(os.path.join(self.к, г, "господарство.json"), encoding="utf-8") as ф:
            return json.load(ф)

    def test_нове_з_точкою(self):
        г = self.карт.завести_господарство("Обрій", місце=ТОЧКА, новий=True)
        м = self._паспорт(г)["місце"]
        self.assertEqual((м["lat"], м["lon"], м["спосіб"]), (49.91, 28.45, "точка на карті"))

    def test_збіг_назви_нового_господарства_помилка(self):
        self.карт.завести_господарство("Обрій", новий=True)
        with self.assertRaises(ValueError):
            self.карт.завести_господарство("Обрій", новий=True)
        # старий шлях (імпорт, картка) лишається сумісним: відкриває наявне
        self.assertEqual(self.карт.завести_господарство("Обрій"), "Обрій")

    def test_погане_місце_не_записується(self):
        for погане in ({"lat": 120, "lon": 28, "спосіб": "точка на карті"}, {"lat": "x", "lon": 28, "спосіб": "точка на карті"},
                       {"lat": 49, "lon": 28, "спосіб": "навмання"}, {"lat": 49, "lon": 28, "спосіб": "населений пункт"}):
            with self.assertRaises(ValueError):
                перевірити_місце(погане)
        with self.assertRaises(ValueError):
            self.карт.завести_господарство("Лан", місце={"lat": 99, "lon": 1, "спосіб": "точка на карті"}, новий=True)
        self.assertFalse(os.path.isdir(os.path.join(self.к, "Лан")))

    def test_зміна_місця_зберігає_попереднє(self):
        г = self.карт.завести_господарство("Обрій", місце=ТОЧКА, новий=True)
        self.карт.задати_місце(г, {"lat": 50.1, "lon": 30.5, "спосіб": "населений пункт",
                                   "область": "Житомирська", "населений_пункт": "Бердичів"})
        п = self._паспорт(г)
        self.assertEqual(п["місце"]["населений_пункт"], "Бердичів")
        self.assertEqual(п["місце_попереднє"]["lat"], 49.91)
        self.assertEqual(п["назва"], "Обрій")

    def test_крок_географія_і_сезон(self):
        г = self.карт.завести_господарство("Обрій", новий=True)
        п = self.карт.завести_поле(г, "Перше")
        с = О.стан(self.карт, г)
        self.assertEqual(с["кроки"][0]["ключ"], "географія")
        self.assertFalse(с["кроки"][0]["готово"])
        self.assertIsNone(с["останній_сезон"])
        self.карт.задати_місце(г, ТОЧКА)
        history.записати(self.карт.тека_поля(г, п), "загальне", "2025", {"культура": "Соя"})
        с = О.стан(self.карт, г)  # відбиток змінився — стан перерахований, а не взятий із пам'яті
        self.assertTrue(с["кроки"][0]["готово"])
        self.assertEqual(с["останній_сезон"], 2025)
        self.assertEqual(с["числа"]["полів"], 1)

    def test_контури_без_контуру_не_вигадуються(self):
        г = self.карт.завести_господарство("Обрій", новий=True)
        self.карт.завести_поле(г, "Перше")
        р = КГ.зібрати(self.карт, г)
        self.assertEqual(р["поля"], [])
        self.assertEqual(р["без_контуру"], 1)

    def test_перелік_пунктів_з_geonames(self):
        р = НП.перелік()
        if not р["є"]:
            self.skipTest("перелік населених пунктів не зібрано")
        назви = [о["назва"] for о in р["області"]]
        self.assertEqual(len(назви), 27)
        self.assertEqual(назви[0], "Автономна Республіка Крим")  # офіційна назва, абетковий порядок
        self.assertNotIn("Республіка Крим", назви)
        житомирська = next(о["код"] for о in р["області"] if о["назва"] == "Житомирська область")
        п = НП.перелік(житомирська, "Берди")["пункти"][0]
        self.assertEqual(п["назва"], "Бердичів")
        self.assertAlmostEqual(п["lat"], 49.89, places=1)

    def test_перелік_пунктів_без_файла_чесний(self):
        старий = НП.ФАЙЛ
        НП.ФАЙЛ = os.path.join(self.к, "немає.json")
        НП._ДАНІ.clear()
        try:
            р = НП.перелік("05")
            self.assertFalse(р["є"])
            self.assertEqual(р["пункти"], [])
            self.assertIn("точку на карті", р["чому"])
        finally:
            НП.ФАЙЛ = старий
            НП._ДАНІ.clear()


if __name__ == "__main__":
    unittest.main()
