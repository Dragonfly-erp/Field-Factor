# -*- coding: utf-8 -*-
"""Шар для карти: текстовий атрибут не валить шар (20.10.2026).

Зони відбору мали за атрибут показу номер зони «…_Z1», і картка поля
отримувала 500 замість зон. Фарбується лише число.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import render  # noqa: E402


class ШарДляКарти(unittest.TestCase):
    def setUp(self):
        import geopandas as gpd
        from shapely.geometry import box
        self.т = tempfile.mkdtemp(prefix="ff_шар_")
        self.шлях = os.path.join(self.т, "зони.gpkg")
        gpd.GeoDataFrame({"zone_id": ["П_Z1", "П_Z2"], "pH": [5.1, 6.2]},
                         geometry=[box(0, 0, 100, 100), box(100, 0, 200, 100)],
                         crs="EPSG:32635").to_file(self.шлях, driver="GPKG")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_текстовий_атрибут_замінюється_числовим(self):
        д = render.шар_для_карти(self.шлях, "zone_id")
        self.assertEqual(д["атрибут"], "pH")
        self.assertEqual(д["значення"], [5.1, 6.2])

    def test_без_числових_шар_без_заливки(self):
        import geopandas as gpd
        from shapely.geometry import box
        шлях = os.path.join(self.т, "лише_текст.gpkg")
        gpd.GeoDataFrame({"zone_id": ["П_Z1"]}, geometry=[box(0, 0, 1, 1)], crs="EPSG:32635").to_file(шлях, driver="GPKG")
        д = render.шар_для_карти(шлях, "zone_id")
        self.assertIsNone(д["атрибут"])
        self.assertNotIn("значення", д)
        self.assertEqual(len(д["фігури"]), 1)


if __name__ == "__main__":
    unittest.main()
