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
            self.assertIn("Чого шаблон не робить", zf.read("ОПИС.md").decode("utf-8"))

    def test_невідомий_шаблон(self):
        for погане in ("немає", "../ґрунт_варіант_1", ""):
            with self.assertRaises(ValueError):
                з.шаблон(погане)

    def test_кожен_параметр_пояснено_людською(self):
        ш = з.шаблон("ґрунт_варіант_1")
        for ключ in ш["параметри"]:
            self.assertIn(ключ, ш["пояснення_параметрів"], ключ)
            self.assertTrue(ш["пояснення_параметрів"][ключ].get("назва"))
        self.assertEqual({д["шар"] for д in ш["дані"]} >= {"Тепло", "Радар", "Погода по роках"}, True)

    def test_перша_редакція_записана_в_шаблоні(self):
        перша = з.шаблон("ґрунт_варіант_1")["редакції"][0]
        self.assertEqual(перша["інакше_ніж_зараз"], з.ПЕРША_РЕДАКЦІЯ)

    def test_опис_для_вікна(self):
        д = з.опис_шаблону("ґрунт_варіант_1")
        self.assertIn("## Як рахується", д["опис"])
        self.assertEqual(д["шаблон"]["редакція"], 2)


class НовіСкладники(unittest.TestCase):
    def setUp(self):
        import numpy as np

        self.np = np
        yy, xx = np.mgrid[0:80, 0:160]
        self.маска = np.ones((80, 160), bool)
        self.пляма = np.exp(-((xx - 60) ** 2 + (yy - 40) ** 2) / (2 * 18.0 ** 2)).astype("float32")
        # смуги проходів техніки: крок 4 пікселі (40 м), уздовж поля
        self.смуги = (0.4 * np.sin(2 * np.pi * yy / 4.0)).astype("float32")

    def test_фільтр_прибирає_смуги_і_лишає_пляму(self):
        np = self.np
        карта = self.пляма + self.смуги
        чиста, сила, _ = з.смуги(карта, self.маска)
        self.assertGreater(сила, 4.0)
        ядро = (slice(10, 70), slice(10, 150))
        до = np.corrcoef(карта[ядро].ravel(), self.пляма[ядро].ravel())[0, 1]
        після = np.corrcoef(чиста[ядро].ravel(), self.пляма[ядро].ravel())[0, 1]
        self.assertGreater(після, до)
        self.assertGreater(після, 0.95)

    def test_без_смуг_карта_не_чіпається(self):
        карта = self.пляма + 0.01 * self.np.random.default_rng(1).standard_normal(self.пляма.shape).astype("float32")
        чиста, сила, _ = з.смуги(карта, self.маска)
        self.assertLess(сила, 4.0)
        self.assertIs(чиста, карта)

    def test_роки_медіаною_і_типи_порівну(self):
        np = self.np
        один = {р: np.full((2, 2), в, "float32") for р, в in (("2019", 0.1), ("2020", 0.1), ("2021", 0.1), ("2022", 0.9))}
        п = dict(з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ)
        self.assertAlmostEqual(float(з.через_роки(один, п)[0, 0]), 0.1, places=5)            # рік-викид не тягне
        self.assertAlmostEqual(float(з.через_роки(один, dict(п, **з.ПЕРША_РЕДАКЦІЯ))[0, 0]), 0.3, places=5)
        типи = {"2019": "вологий", "2020": "вологий", "2021": "сухий", "2022": "сухий"}
        self.assertAlmostEqual(float(з.через_роки(один, п, типи)[0, 0]), 0.3, places=5)      # два сухі важать як два вологі
        типи = {"2019": "вологий", "2020": "вологий", "2021": "вологий", "2022": "сухий"}
        self.assertAlmostEqual(float(з.через_роки(один, п, типи)[0, 0]), 0.1, places=5)      # один сухий рік — не тип
        self.assertAlmostEqual(float(з.через_роки(один, п, None, {"2019", "2022"})[0, 0]), 0.5, places=5)

    def test_тип_сезону_з_погоди(self):
        import tempfile

        рядки = ["latitude,longitude", "50.9,30.1", "", "time,precipitation_sum (mm),et0_fao_evapotranspiration (mm)"]
        for рік in range(1991, 2027):
            опади = 3.0 if рік % 3 == 0 else (1.0 if рік % 3 == 1 else 2.0)   # 2023 — сухий, 2024 — середній, 2025 — вологий
            for місяць in (4, 5, 6, 7, 8):
                рядки.append("{}-{:02d}-15,{},2.0".format(рік, місяць, опади))
        with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8") as ф:
            ф.write("\n".join(рядки))
        try:
            типи = з.типи_років(ф.name, [2023, 2024, 2025])
        finally:
            os.remove(ф.name)
        self.assertEqual(типи, {"2023": "сухий", "2024": "середній", "2025": "вологий"})


class УКартку(unittest.TestCase):
    """Результат зонування лягає в картку поля одним розділом «Зонування»: зони й усі шари — Shape."""

    def test_зонування_в_картку(self):
        import shutil
        import tempfile

        import numpy as np

        from app.core.catalog import Картотека

        корінь = tempfile.mkdtemp(prefix="ff_зонування_")
        try:
            карт = Картотека(корінь)
            г = карт.завести_господарство("Обрій")
            п = карт.завести_поле(г, "Поле 1")
            поле = box(300000, 5650000, 300800, 5650400)
            сітка = з._сітка(поле)
            маска = з._маска(поле, сітка)
            ядро = маска.copy()
            ліва = np.zeros(маска.shape, "float32")
            ліва[:, : маска.shape[1] // 2] = 1.0
            шум = np.random.default_rng(3)
            роки = {str(р): з._ранги(ліва + 0.3 * шум.standard_normal(маска.shape).astype("float32"), ядро)
                    for р in range(2018, 2024)}
            шари = {"маска": маска, "ядро": ядро, "сітка": сітка, "роки": роки, "журнал": {"відкинуто": []},
                    "вегетація": з.через_роки(роки, з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ),
                    "тепло": роки["2018"], "тепло_роки": роки, "радар": роки["2019"], "радар_роки": роки}
            параметри = dict(з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ, ґрунт=False, рельєф=False)
            обраний = з.зонувати(шари, параметри)["обраний"]
            тека = з.в_картку(карт, г, п, поле, шари, обраний, параметри, "ґрунт_варіант_1", "2026-10-27")
            self.assertTrue(os.path.isfile(os.path.join(тека, "зонування.json")))
            дерево = карт.дерево_поля(г, п)
            види = {в["ключ"]: в for р in дерево for в in р["види"]}
            self.assertIn("зонування", види)
            типи = {ш["тип"] for ш in види["зонування"]["шари"]}
            self.assertEqual(типи, {"зони_відбору", "ознака", "вегетація", "тепло", "волога"})
            зони = [ш for ш in види["зонування"]["шари"] if ш["тип"] == "зони_відбору"][0]
            import geopandas as gpd

            gdf = gpd.read_file(os.path.join(карт.тека_поля(г, п), "шари", зони["файл"]))
            self.assertEqual(sorted(gdf.ZONE_ID), list(range(1, обраний["k"] + 1)))
            self.assertIn("KAPPA", gdf.columns)
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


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
