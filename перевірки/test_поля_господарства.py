# -*- coding: utf-8 -*-
"""Екран «Поля» (план «стиль A», К3): реєстр полів з даних, стан вибірки, версії
контуру — новий контур не перетирає старого, а відкладає його в архів поля."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import geopandas as gpd  # noqa: E402
from shapely.geometry import box  # noqa: E402

from app.core import history, поля_господарства as ПГ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


def _квадрат(x, y, д):
    return gpd.GeoDataFrame({"н": [1]}, geometry=[box(x, y, x + д, y + д)], crs=4326)


class ПоляГосподарства(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_поля_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Обрій", новий=True)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_нова_версія_контуру_не_перетирає_старої(self):
        п = self.карт.завести_поле(self.г, "Північне")
        перша = self.карт.покласти_контур(self.г, п, _квадрат(28.40, 49.90, 0.01))
        друга = self.карт.покласти_контур(self.г, п, _квадрат(28.40, 49.90, 0.005), походження="намальовано на карті")
        self.assertLess(друга, перша)
        тека = os.path.join(self.карт.тека_поля(self.г, п), "шари")
        архів = os.listdir(os.path.join(тека, "_контур_версії"))
        self.assertEqual(len(архів), 1)
        with open(os.path.join(self.карт.тека_поля(self.г, п), "поле.json"), encoding="utf-8") as ф:
            паспорт = json.load(ф)
        self.assertEqual(len(паспорт["контур_версії"]), 1)
        self.assertAlmostEqual(паспорт["контур_версії"][0]["площа_га"], round(перша, 2), places=2)
        self.assertEqual(паспорт["площа_га"], round(друга, 2))
        self.assertEqual(self.карт.шар(self.г, п, "контур")["походження"], "намальовано на карті")

    def test_реєстр_і_вибірка_з_даних(self):
        а = self.карт.завести_поле(self.г, "А")
        self.карт.завести_поле(self.г, "Б")
        self.карт.покласти_контур(self.г, а, _квадрат(28.40, 49.90, 0.01))
        history.записати(self.карт.тека_поля(self.г, а), "загальне", "2024", {"культура": "Соя", "урожай_т_га": 3.1})
        history.записати(self.карт.тека_поля(self.г, а), "загальне", "2025", {"культура": "Пшениця", "урожай_т_га": 6.4})
        р = ПГ.зібрати(self.карт, self.г)
        за_назвою = {п["назва"]: п for п in р["поля"]}
        self.assertEqual((за_назвою["А"]["культура"], за_назвою["А"]["урожай"], за_назвою["А"]["сезон"]), ("Пшениця", 6.4, 2025))
        self.assertEqual([у["рік"] for у in за_назвою["А"]["урожаї"]], [2024, 2025])
        self.assertTrue(за_назвою["А"]["контур"])
        self.assertIsNone(за_назвою["Б"]["урожай"])  # немає — це None, а не нуль
        self.assertIsNone(за_назвою["Б"]["площа_га"])
        вибірка = {в["напрям"]: в for в in р["вибірка"]}
        self.assertEqual((вибірка["Межі"]["є"], вибірка["Межі"]["бракує"]), (1, 1))
        self.assertEqual(вибірка["Історія"]["є"], 1)


if __name__ == "__main__":
    unittest.main()
