# -*- coding: utf-8 -*-
"""Онбординг господарства (план робочого фактора, D): лічба кроків і
увімкнення звіту, яке не переписує наявного компаса."""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import history, онбординг as О  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class Онбординг(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_онб_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Нове")
        self.п = self.карт.завести_поле(self.г, "Перше")

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def _крок(self, ключ):
        return next(к for к in О.стан(self.карт, self.г)["кроки"] if к["ключ"] == ключ)

    def test_порожнє_господарство_не_збирається(self):
        с = О.стан(self.карт, self.г)
        self.assertFalse(с["можна_зібрати"])
        self.assertFalse(self._крок("історія")["готово"])
        self.assertIn("без погоди", self._крок("поля")["чому"])

    def test_історія_рахується(self):
        history.записати(self.карт.тека_поля(self.г, self.п), "загальне", "2024", {"культура": "Соя", "посів": "2024-04-25"})
        self.assertTrue(self._крок("історія")["готово"])
        self.assertIn("1 з датою посіву", self._крок("історія")["лічба"])

    def test_увімкнення_звіту_не_переписує_компаса(self):
        self.assertTrue(О.увімкнути_звіт(self.к, self.г))
        with open(os.path.join(self.к, self.г, "господарство.json"), encoding="utf-8") as ф:
            self.assertEqual(json.load(ф)["компас"], О.КОМПАС_ПРОГРАМИ)
        self.assertFalse(О.увімкнути_звіт(self.к, self.г))
        self.assertTrue(О.стан(self.карт, self.г)["звіт_увімкнено"])


class СкладПлощі(unittest.TestCase):
    """Загальна площа = заявлена + контур полів, де заявленої немає (Б2, Е1.5): не суперечність."""

    def test_загальна_розкладається_на_заявлену_й_лише_контур(self):
        поля = [({"площа_заявлена_га": 100.0, "площа_га": 98.7}, {"2026"}),
                ({"площа_заявлена_га": 50.5}, {"2026"}),
                ({"площа_га": 9.88}, {"2026"}),
                ({}, set())]
        п = О.площі(поля, 2026)
        self.assertEqual((п["загальна_га"], п["заявлена_га"], п["лише_контур_га"], п["лише_контур_полів"]), (160.4, 150.5, 9.88, 1))
        self.assertAlmostEqual(п["заявлена_га"] + п["лише_контур_га"], п["загальна_га"], places=1)
        self.assertEqual(п["без_площі"], 1)


if __name__ == "__main__":
    unittest.main()
