# -*- coding: utf-8 -*-
"""Знімки за датами у «Шарах» (DEC-081, ПОЛ-94): перегляд дати, індекси в сталій шкалі, яскравість ґрунту.

Зелене: NDVI дати показується картинкою з межами поля і медіаною в межах чистого поля; хмара (SCL 9) прозора, а не
«слабка вегетація»; відкритий ґрунт визначається правилом зонування (медіана NDVI ≤ 0,2, 90-й перцентиль ≤ 0,3);
з шести дат відкритого ґрунту нижня третина за SWIR — вологі. Червоне: «Яскравість ґрунту» не показується на
даті під посівом і на вологій даті; незавантажена дата — LookupError, а не порожня картинка. Лише синтетика, без мережі.
"""
import base64
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import geopandas as gpd  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402
from shapely.geometry import box  # noqa: E402

from app.core import знімки_дат as ЗДТ  # noqa: E402
from app.core import зонування_ґрунту as ЗҐ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class ЗнімкиДат(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff_знімки_дат_")
        self.к = Картотека(self.корінь)
        self.г = self.к.завести_господарство("Обрій")
        self.п = self.к.завести_поле(self.г, "Поле 1")
        self.к.покласти_контур(self.г, self.п, gpd.GeoDataFrame(geometry=[box(30.0, 50.0, 30.01, 50.006)], crs=4326))
        поле = ЗДТ._контур_utm(self.к, self.г, self.п)
        self.сітка = ЗҐ._сітка(поле)
        self.маска = ЗҐ._маска(поле, self.сітка)
        self.тека = ЗДТ._тека(self.к, self.г, self.п, 2026)
        os.makedirs(self.тека)
        self.дати = []

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def _дата(self, дата, червоний, бик, swir=2000, хмара=False):
        форма = (self.сітка["висота"], self.сітка["ширина"])
        дані = {к: np.full(форма, 1500, dtype="uint16") for к in ЗДТ.КАНАЛИ}
        дані["B04"][:], дані["B08"][:] = червоний, бик
        дані["B11"][:], дані["B12"][:] = swir, swir
        дані["SCL"] = np.full(форма, 4, dtype="uint8")
        дані["ЗСУВ"] = np.array(0.0, dtype="float32")   # синтетичні значення — уже без зсуву L2A (як записує нова редакція)
        if хмара:
            дані["SCL"][: форма[0] // 2] = 9
        np.savez_compressed(os.path.join(self.тека, "s2_" + дата + ".npz"), **дані)
        відкритий, s = ЗДТ._відкритий_ґрунт(дані, self.маска)
        self.дати.append({"дата": дата, "чисто": 0.5 if хмара else 1.0, "хмарність_сцени": 1.0,
                          "ґрунт_відкритий": відкритий, "swir": s})
        сітка = {"межі": list(self.сітка["межі"]), "крок": self.сітка["крок"],
                 "ширина": self.сітка["ширина"], "висота": self.сітка["висота"]}
        with open(os.path.join(self.тека, "каталог.json"), "w", encoding="utf-8") as ф:
            json.dump({"рік": 2026, "стан": "готово", "сітка": сітка, "дати": self.дати}, ф, ensure_ascii=False)

    def test_ndvi_дати_і_хмара_прозора(self):
        self._дата("2026-06-01", 500, 4500, хмара=True)   # NDVI 0,8; верхня половина під хмарою
        в = ЗДТ.показ(self.к, self.г, self.п, "2026-06-01", "NDVI")
        self.assertAlmostEqual(в["медіана"], 0.8, places=2)
        (пд, з), (пн, сх) = в["межі"]
        self.assertTrue(49.99 < пд < пн < 50.02 and 29.99 < з < сх < 30.02)
        картинка = Image.open(io.BytesIO(base64.b64decode(в["картинка"].split(",", 1)[1])))
        альфа = np.array(картинка)[..., 3]
        self.assertTrue((альфа[: альфа.shape[0] // 3] == 0).all())   # хмара — прозора
        self.assertTrue((альфа > 0).any())

    def test_відкритий_ґрунт_і_вологі_дати(self):
        self._дата("2026-04-01", 2000, 2300)                  # NDVI ≈ 0,07 — відкритий
        self._дата("2026-06-15", 500, 4500)                   # посів
        self.assertEqual([д["ґрунт_відкритий"] for д in self.дати], [True, False])
        with self.assertRaises(LookupError):
            ЗДТ.показ(self.к, self.г, self.п, "2026-06-15", "ґрунт")
        self.assertIsNotNone(ЗДТ.показ(self.к, self.г, self.п, "2026-04-01", "ґрунт")["медіана"])
        for і, swir in enumerate((1200, 1300, 2500, 2600, 2700), 2):   # разом шість відкритих дат
            self._дата("2026-10-{:02d}".format(і), 2000, 2300, swir=swir)
        роки = ЗДТ.усі_роки(self.к, self.г, self.п)
        сухі = {д["дата"]: д.get("ґрунт_сухий") for д in роки[2026]["дати"] if д.get("ґрунт_відкритий")}
        self.assertEqual(сухі["2026-10-02"], False)
        self.assertEqual(сухі["2026-10-06"], True)
        with self.assertRaises(LookupError):
            ЗДТ.показ(self.к, self.г, self.п, "2026-10-02", "ґрунт")

    def test_немає_дати(self):
        with self.assertRaises(LookupError):
            ЗДТ.показ(self.к, self.г, self.п, "2026-07-01", "NDVI")
        with self.assertRaises(LookupError):
            ЗДТ.показ(self.к, self.г, self.п, "2026-07-01", "невідомий")

    def test_природні_кольори_і_перелік_індексів(self):
        self._дата("2026-05-01", 800, 3000)
        в = ЗДТ.показ(self.к, self.г, self.п, "2026-05-01", "природні")
        self.assertEqual((в["легенда"], в["медіана"]), ([], None))
        self.assertEqual([і["ключ"] for і in ЗДТ.індекси()], ["природні", "NDVI", "NDRE", "GNDVI", "NDMI", "MSAVI", "ґрунт"])


if __name__ == "__main__":
    unittest.main()
