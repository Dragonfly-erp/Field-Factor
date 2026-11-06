# -*- coding: utf-8 -*-
"""З-10 (DEC-151): таблиця толерантності культур до фунгіцидів, інсектицидів і протруйників; віруси гороху.

1. `пакети_даних/гербологія/толерантність_культур.csv` — кожна з 8 культур × кожна речовина атомів З-9; висновок —
   «толерантна» / «чутлива» / «невідомо»; «невідомо» — лише з причиною; кожен рядок має ланцюжок «чому» й впевненість.
2. Речовина, внесена й оцінена в посіві культури (таблиця книги), — «толерантна» з найвищою впевненістю.
3. Вірусні мозаїки гороху мають латину вірусів і закриті (протруйники проти переносника), не прогалина.
"""
import csv
import importlib.util
import io
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)
from app.core import матриця_ефективності as МЕ  # noqa: E402

ШЛЯХ = os.path.join(КОРІНЬ, "пакети_даних", "гербологія", "толерантність_культур.csv")
КУЛЬТУРИ = ("Ріпак озимий", "Пшениця озима", "Жито озиме", "Кукурудза на зерно", "Соя", "Соняшник", "Горох", "Гречка")


def _csv(шлях):
    with io.open(шлях, encoding="utf-8-sig", newline="") as ф:
        return list(csv.DictReader(ф))


class Толерантність(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.р = _csv(ШЛЯХ)
        сп = importlib.util.spec_from_file_location("атоми_З9_т", os.path.join(
            КОРІНЬ, "docs", "product", "plan", "паралельні_сесії", "З8", "атоми_З9.py"))
        м = importlib.util.module_from_spec(сп)
        сп.loader.exec_module(м)
        cls.речовини = {р[0] for р in м.РЕЧОВИНИ}

    def test_повна_сітка(self):
        пари = {(р["культура"], р["речовина"]) for р in self.р}
        for к in КУЛЬТУРИ:
            for с in self.речовини:
                self.assertIn((к, с), пари)

    def test_висновок_з_причиною(self):
        for р in self.р:
            with self.subTest(культура=р["культура"], речовина=р["речовина"]):
                self.assertIn(р["висновок"], ("толерантна", "чутлива", "невідомо"))
                self.assertTrue(р["чому"] and р["впевненість"])
                if р["висновок"] == "невідомо":
                    self.assertGreaterEqual(len(р["чому"].split("; ")), 2, "невідомо без причини")

    def test_таблиця_культури_найвища(self):
        for к in ("Соя", "Пшениця озима"):
            табл = МЕ.толерантні_речовини(к)
            for р in self.р:
                if р["культура"] == к and р["речовина"].lower() in табл:
                    self.assertEqual(р["висновок"], "толерантна", (к, р["речовина"]))
                    self.assertTrue(р["впевненість"].startswith("найвища"), (к, р["речовина"]))


class ВірусиГороху(unittest.TestCase):
    def test_віруси_зіставлені_й_закриті(self):
        тека = os.path.join(КОРІНЬ, "пакети_даних", "захист_гороху")
        о = next(р for р in _csv(os.path.join(тека, "основні_обʼєкти_горох.csv")) if р["укр"].startswith("Вірусні"))
        self.assertIn("Pea enation mosaic virus", о["лат"])
        п = next(р for р in _csv(os.path.join(тека, "покриття.csv")) if р["укр"].startswith("Вірусні"))
        self.assertTrue(п["стан"].startswith("≥2"), п["стан"])


if __name__ == "__main__":
    unittest.main()
