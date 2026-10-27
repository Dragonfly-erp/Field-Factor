# -*- coding: utf-8 -*-
"""Звіт «Зонування поля»: сторінка складається з даних прогону поля, а не з чисел макета; площі зон —
з геометрій (сума = площа поля); шару немає — «немає даних», а не нуль; «Температура поверхні» й
«Радарне відбиття» не подаються як вимір вологості; QR — лише з дійсного посилання; PDF — рівно одна
сторінка A4, PNG — 300 dpi."""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np  # noqa: E402
from shapely.geometry import box  # noqa: E402

from app.core import зонування_ґрунту as з  # noqa: E402
from app.core import звіт_зонування as звіт  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class ЗвітЗонування(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.корінь = tempfile.mkdtemp(prefix="ff_звіт_")
        cls.карт = Картотека(cls.корінь)
        cls.г = cls.карт.завести_господарство("Обрій")
        cls.карт.задати_реквізити(cls.г, {"коротка_назва": "ТОВ «Обрій»"})
        cls.п = cls.карт.завести_поле(cls.г, "Поле 7")
        поле = box(300000, 5650000, 300800, 5650400)
        сітка = з._сітка(поле)
        маска = з._маска(поле, сітка)
        ліва = np.zeros(маска.shape, "float32")
        ліва[:, : маска.shape[1] // 2] = 1.0
        шум = np.random.default_rng(5)
        роки = {str(р): з._ранги(ліва + 0.3 * шум.standard_normal(маска.shape).astype("float32"), маска)
                for р in range(2018, 2024)}
        cls.шари = {"маска": маска, "ядро": маска.copy(), "сітка": сітка, "роки": роки, "журнал": {"відкинуто": [], "смуги": {}},
                    "вегетація": з.через_роки(роки, з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ), "радар": роки["2019"], "радар_роки": роки,
                    "дати_вегетації": ["2018-06-01", "2019-06-01", "2020-06-01", "2021-06-01", "2022-06-01", "2023-06-01"],
                    "дати_радара": ["2019-04-01", "2020-04-01"], "типи_років": {"2018": "сухий", "2019": "сухий", "2020": "середній",
                                                                                "2021": "середній", "2022": "сухий", "2023": "середній"}}
        параметри = dict(з.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ, ґрунт=False, рельєф=False, тепло=False)
        cls.обраний = з.зонувати(cls.шари, параметри)["обраний"]
        cls.тека = з.в_картку(cls.карт, cls.г, cls.п, поле, cls.шари, cls.обраний, параметри, "ґрунт_варіант_1", "2026-10-27")
        cls.дані = звіт.дані(cls.карт, cls.г, cls.п, cls.тека)
        cls.сторінка = звіт.html(cls.дані)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.корінь, ignore_errors=True)

    def test_шапка_з_картотеки(self):
        self.assertEqual(self.дані["господарство"], "ТОВ «Обрій»")
        self.assertIn("Зонування поля Поле 7", self.сторінка)
        self.assertIn("27.10.2026", self.сторінка)
        for службове in ("варіант 1", "редакція", "знайомство з полем"):
            self.assertNotIn(службове, self.сторінка)

    def test_площі_з_геометрій(self):
        сума = sum(р["площа_га"] for р in self.дані["зони"])
        self.assertAlmostEqual(сума, self.дані["площа_поля_га"], places=6)
        self.assertAlmostEqual(self.дані["площа_поля_га"], 32.0, places=6)

    def test_відсутні_шари_немає_даних_а_не_нуль(self):
        ключі = [ш["ключ"] for ш in self.дані["шари"]]
        self.assertEqual(ключі, ["ґрунт", "вегетація", "тепло", "радар", "рельєф"])
        тепло = self.дані["шари"][2]
        self.assertIsNone(тепло["вага"])
        self.assertEqual(тепло["рядок_2"], звіт.НЕМАЄ)
        self.assertGreaterEqual(self.сторінка.count(звіт.НЕМАЄ), 3)
        self.assertNotIn("Вага 0 %", self.сторінка)

    def test_словник_без_хибних_фізичних_висновків(self):
        for хибне in ("Тепло посіву", "вологіше", "сухіше", "Знімків рельєфу"):
            self.assertNotIn(хибне, self.сторінка)
        self.assertIn("Радарне відбиття", self.сторінка)
        self.assertIn("це не вимір вологості", self.сторінка)
        self.assertIn("Температура", self.сторінка)

    def test_погода_з_фактичних_років(self):
        self.assertIn("Сухі: 3", self.сторінка)
        self.assertIn("Вологі: 0", self.сторінка)

    def test_qr_лише_з_посилання(self):
        self.assertNotIn('class="qr"', self.сторінка)
        import re

        видимий = re.sub(r"data:[^\")]+", "", self.сторінка)        # шрифт і картинки в base64 — не текст сторінки
        self.assertNotIn("QR", видимий)

    def test_прогони_й_файл_лише_з_переліку(self):
        прогони = звіт.прогони(self.карт, self.г, self.п)
        self.assertEqual([п["прогін"] for п in прогони], ["ґрунт_варіант_1_2026-10-27"])
        with self.assertRaises(ValueError):
            звіт.файл_звіту(self.карт, self.г, self.п, "../../чуже", "pdf")
        with self.assertRaises(ValueError):
            звіт.файл_звіту(self.карт, self.г, self.п, прогони[0]["прогін"], "exe")

    @unittest.skipUnless(звіт._браузер(), "немає Edge чи Chrome — PDF не складається")
    def test_pdf_одна_сторінка_a4_і_png_300dpi(self):
        from PIL import Image
        from pypdf import PdfReader

        вихід = tempfile.mkdtemp(prefix="ff_звіт_pdf_")
        try:
            р = звіт.сформувати(self.карт, self.г, self.п, self.тека, вихід=вихід)
            сторінки = PdfReader(р["pdf"]).pages
            self.assertEqual(len(сторінки), 1)
            w, h = (float(х) for х in сторінки[0].mediabox[2:])
            self.assertAlmostEqual(w, 595.0, delta=1.5)
            self.assertAlmostEqual(h, 841.9, delta=1.5)
            self.assertEqual(Image.open(р["png"]).size, (2481, 3509))
        finally:
            shutil.rmtree(вихід, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
