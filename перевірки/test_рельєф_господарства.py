# -*- coding: utf-8 -*-
"""Рельєф господарства з контурів картотеки (план робочого фактора, D).

Синтетична модель висот (похила площина) покриває контур — без мережі.
Поле отримує рельєф зі статусом «оцінено», зона — свій; поле без контуру
рельєфу не має; другий збір того самого — ті самі байти.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import рельєф_господарства as РГ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

Ш0, Д0 = 49.5, 30.5


class РельєфГосподарства(unittest.TestCase):
    def setUp(self):
        import geopandas as gpd
        import numpy as np
        import rasterio
        from rasterio.transform import from_origin
        from shapely.geometry import box
        self.к = tempfile.mkdtemp(prefix="ff_рельєф_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Нове")
        self.п = self.карт.завести_поле(self.г, "З контуром")
        self.карт.завести_поле(self.г, "Без контуру")
        тека = os.path.join(self.карт.тека_поля(self.г, self.п), "шари")
        os.makedirs(тека, exist_ok=True)
        контур = box(Д0 + 0.02, Ш0 + 0.02, Д0 + 0.04, Ш0 + 0.04)
        gpd.GeoDataFrame({"n": [1]}, geometry=[контур], crs=4326).to_file(os.path.join(тека, "контур.gpkg"), driver="GPKG")
        self.карт.додати_шар(self.г, self.п, "контур", "Контур поля", "контур", "контур.gpkg")
        gpd.GeoDataFrame({"ZONE_ID": ["П_Z1", "П_Z2"], "номер": [1, 2]},
                         geometry=[box(Д0 + 0.02, Ш0 + 0.02, Д0 + 0.03, Ш0 + 0.04),
                                   box(Д0 + 0.03, Ш0 + 0.02, Д0 + 0.04, Ш0 + 0.04)],
                         crs=4326).to_file(os.path.join(тека, "зони.gpkg"), driver="GPKG")
        self.карт.додати_шар(self.г, self.п, "зони_відбору", "Зони відбору", "відбір", "зони.gpkg")
        dem = os.path.join(self.к, self.г, "_рельєф", "dem.tif")
        os.makedirs(os.path.dirname(dem))
        крок = 1 / 3600.0
        висота = (200 + np.add.outer(np.arange(300), np.arange(300)) * 0.05).astype("float32")
        with rasterio.open(dem, "w", driver="GTiff", height=300, width=300, count=1, dtype="float32",
                           crs="EPSG:4326", transform=from_origin(Д0, Ш0 + 300 * крок, крок, крок)) as d:
            d.write(висота, 1)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_поле_й_зони_з_наявної_моделі(self):
        дані, стан = РГ.зібрати(self.карт, self.г, os.path.join(self.к, "_кеш"))
        self.assertEqual(стан["state"], "BUILT")
        self.assertFalse(стан["dem_cut_from_cache"], "наявна модель покриває контур — нічого не качається")
        self.assertEqual(list(дані["поля"]), [self.п], "поле без контуру рельєфу не має")
        поле = дані["поля"][self.п]
        self.assertGreater(поле["пікселів"], 0)
        self.assertIn("оцінено", поле["статус"])
        self.assertEqual(sorted(дані["зони"][self.п]), ["П_Z1", "П_Z2"])
        друге, _ = РГ.зібрати(self.карт, self.г, os.path.join(self.к, "_кеш"))
        self.assertEqual(РГ.байти(дані), РГ.байти(друге))

    def test_без_контурів_чесно(self):
        карт = Картотека(tempfile.mkdtemp(dir=self.к))
        г = карт.завести_господарство("Порожнє")
        карт.завести_поле(г, "Перше")
        дані, стан = РГ.зібрати(карт, г, os.path.join(self.к, "_кеш"))
        self.assertIsNone(дані)
        self.assertEqual(стан["state"], "NO_CONTOURS")


if __name__ == "__main__":
    unittest.main()
