# -*- coding: utf-8 -*-
"""Затверджений шаблон зонування «ґрунт · варіант 1»: параметри шаблону — ті самі, з якими рахує модуль
(новий прогін відтворює видане); архів для завантаження має шаблон і опис; невідомий шаблон — помилка.
KML: зона окремими частинами без MultiGeometry; крихта < 0,5 га приєднується до сусідньої частини;
у кожній частині — цифра-фігура з номером зони (Google Карти не показують підписів точок)."""
import io
import json
import os
import re
import sys
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pyproj import Transformer  # noqa: E402
from shapely.geometry import MultiPolygon, box  # noqa: E402
from shapely.ops import transform  # noqa: E402

from app.core import зонування_ґрунту as з  # noqa: E402

ДО_WGS = Transformer.from_crs(з.CRS_МЕТРИЧНА, 4326, always_xy=True).transform


class ШаблонВаріант1(unittest.TestCase):
    def test_параметри_шаблону_збігаються_з_модулем(self):
        ш = з.шаблон("ґрунт_варіант_1")
        self.assertEqual(ш["параметри"], з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ)
        self.assertEqual({int(к): в for к, в in ш["кольори_зон"].items()}, {к: з.КОЛЬОРИ[к] for к in (1, 2, 3, 4)})
        self.assertEqual(з.параметри_шаблону("ґрунт_варіант_1"), з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ)

    def test_перелік_і_архів(self):
        self.assertIn("ґрунт_варіант_1", [ш["ід"] for ш in з.шаблони()])
        назва, тіло = з.архів_шаблону("ґрунт_варіант_1")
        self.assertTrue(назва.endswith(".zip"))
        with zipfile.ZipFile(io.BytesIO(тіло)) as zf:
            self.assertEqual(sorted(zf.namelist()), ["ОПИС.md", "шаблон.json"])
            self.assertEqual(json.loads(zf.read("шаблон.json"))["ід"], "ґрунт_варіант_1")
            self.assertIn("Чого цей шаблон не робить", zf.read("ОПИС.md").decode("utf-8"))

    def test_невідомий_шаблон(self):
        for погане in ("немає", "../ґрунт_варіант_1", ""):
            with self.assertRaises(ValueError):
                з.шаблон(погане)


class KmlЦифри(unittest.TestCase):
    def setUp(self):
        x0, y0 = 300000.0, 5650000.0
        # зона 1 — дві частини (ліва 3 га і права 4 га); зона 2 — середина 6 га і крихта 0,05 га в куті
        self.зона1 = MultiPolygon([box(x0, y0, x0 + 150, y0 + 200), box(x0 + 450, y0, x0 + 650, y0 + 200)])
        self.зона2 = MultiPolygon([box(x0 + 150, y0, x0 + 450, y0 + 200), box(x0 + 650, y0, x0 + 672, y0 + 22)])
        self.записи = [("Тест", 1, 2, transform(ДО_WGS, self.зона1), {"Зона": 1}),
                       ("Тест", 2, 2, transform(ДО_WGS, self.зона2), {"Зона": 2})]

    def test_частини_й_цифри(self):
        частини = з.частини_зон_kml(self.записи)
        self.assertEqual([(ч[1], len(ч[4]), len(ч[5])) for ч in частини], [(1, 2, 2), (2, 1, 1)])

    def test_kml_без_multigeometry_з_цифрами(self):
        текст = з.kml(self.записи, "перевірка")
        self.assertNotIn("MultiGeometry", текст)
        self.assertEqual(len(re.findall(r"<styleUrl>#k2z\d</styleUrl>", текст)), 3)
        self.assertEqual(текст.count("<styleUrl>#цифра</styleUrl>"), 3)
        self.assertIn("<Folder><name>Номери зон</name>", текст)

    def test_цифра_всередині_частини(self):
        _, _, _, _, частини, цифри = з.частини_зон_kml(self.записи)[0]
        for ч, ц in zip(частини, цифри):
            self.assertTrue(ч.buffer(1e-6).contains(ц))


if __name__ == "__main__":
    unittest.main()
