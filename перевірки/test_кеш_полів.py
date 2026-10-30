# -*- coding: utf-8 -*-
"""Перелік полів господарства запам'ятовується за часом змін тек — і не віддає застарілого.

Перевіряється: нове поле, зміна паспорта, новий шар і видалене поле видно одразу; зміна поверненого переліку не
псує запам'ятованого; відбиток коду за тим самим станом файлів — той самий.
"""
import os
import shutil
import sys
import tempfile
import time
import unittest

import geopandas as gpd
from shapely.geometry import box

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core.catalog import Картотека  # noqa: E402
from app.core.атоми import перерахунок as П  # noqa: E402


class КешПолів(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff_кеш_полів_")
        self.к = Картотека(self.корінь)
        self.г = self.к.завести_господарство("Обрій")
        self.п = self.к.завести_поле(self.г, "Поле 1")

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def _назви(self):
        return {п["ключ"]: п.get("назва") for п in self.к.поля(self.г)}

    def test_зміни_видно_одразу(self):
        self.assertEqual(len(self._назви()), 1)
        друге = self.к.завести_поле(self.г, "Поле 2")
        self.assertIn(друге, self._назви())
        time.sleep(0.02)
        self.к.оновити_поле(self.г, self.п, {"назва": "Нова назва"})
        self.assertEqual(self._назви()[self.п], "Нова назва")
        self.к.покласти_контур(self.г, self.п, gpd.GeoDataFrame(geometry=[box(30.0, 50.0, 30.01, 50.006)], crs=4326))
        поле = next(п for п in self.к.поля(self.г) if п["ключ"] == self.п)
        self.assertGreater(поле["шарів"], 0)
        self.к.видалити_поле(self.г, друге)
        self.assertNotIn(друге, self._назви())

    def test_зміна_поверненого_не_псує(self):
        self.к.поля(self.г)[0]["назва"] = "зіпсовано"
        self.assertNotEqual(self.к.поля(self.г)[0]["назва"], "зіпсовано")


class ВідбитокКоду(unittest.TestCase):
    def test_той_самий_стан_той_самий_відбиток(self):
        self.assertEqual(П._відпечаток_коду(), П._відпечаток_коду())


if __name__ == "__main__":
    unittest.main()
