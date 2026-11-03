# -*- coding: utf-8 -*-
"""Пакет «ефективність_записи»: рядок у рядок, рідна шкала, стабільний ідентифікатор, без зведення.

Звірка з джерелом читає приватну теку дослідження; без неї друкує NOT RUN і пропускається.
"""
import csv
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.довідники.пакети import ефективність_записи as Е, спільне as С  # noqa: E402

ТЕКА = os.path.join(КОРІНЬ, "пакети_даних", "ефективність_записи")
Є_ДЖЕРЕЛО = all((С.ДОСЛІДЖЕННЯ_ЕФЕКТИВНОСТІ / ф).is_file() for _, ф, _ in Е.ФАЙЛИ)


class Розбір(unittest.TestCase):
    def test_суміш_і_альтернативи_різні(self):
        self.assertEqual(Е.речовини("aclonifen + diflufenican"), (["aclonifen", "diflufenican"], "суміш"))
        рр, тип = Е.речовини("pendimethalin / ethalfluralin / trifluralin")
        self.assertEqual(тип, "альтернативи")
        self.assertEqual(len(рр), 3)
        self.assertEqual(Е.речовини("— (пороги)"), ([], "не_речовина"))

    def test_норма_лише_коли_одна(self):
        т, мін, макс, од, причина = Е.норми_з_тексту("Mateno Duo 0,7 л/га; % меж шкали джерело не наводить")
        self.assertEqual((мін, макс, од, причина), (0.7, 0.7, "л/га", None))
        т, мін, макс, од, причина = Е.норми_з_тексту("Lentipur 1,7 л/га + Cadou 0,3 л/га")
        self.assertEqual(len(т), 2)
        self.assertIsNone(мін)
        self.assertEqual(причина, "кілька")
        self.assertEqual(Е.норми_з_тексту("за етикеткою")[4], "немає")

    def test_препарат_з_умов(self):
        self.assertEqual(Е.препарат_з_умов("Продукт: 2,4-D AMINE6; толерантність кукурудзи: F")[0], "2,4-D AMINE6")
        self.assertEqual(Е.препарат_з_умов("Mateno Duo 0,7 л/га; ...")[0], "Mateno Duo")

    def test_рівень_доказу(self):
        self.assertEqual(Е.рівень_доказу("A · багаторічна мережа AHDB"), "A")
        self.assertEqual(Е.рівень_доказу("B/C"), "B")
        self.assertIsNone(Е.рівень_доказу(""))


@unittest.skipUnless(os.path.isfile(os.path.join(ТЕКА, "маніфест.json")), "пакет не зібрано")
class Пакет(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.маніфест = json.load(open(os.path.join(ТЕКА, "маніфест.json"), encoding="utf-8"))
        cls.записи = С.читати_csv(os.path.join(ТЕКА, "записи.csv"))
        cls.джерела = {д["ід"]: д for д in С.читати_jsonl(os.path.join(ТЕКА, "джерела.jsonl"))}
        cls.шкали = {ш["ід"] for ш in С.читати_jsonl(os.path.join(ТЕКА, "шкали.jsonl"))}

    def test_лічильник(self):
        self.assertEqual(self.маніфест["рядків"]["записи.csv"], len(self.записи))

    def test_кожен_запис_має_джерело_й_місце(self):
        for з in self.записи:
            self.assertTrue(з["url"] and з["url"].startswith("http"), з["ід"])
            self.assertIn(з["джерело_ід"], self.джерела)
            self.assertTrue(з["файл"] and int(з["рядок"]) >= 2)
            if з["шкала_ід"]:
                self.assertIn(з["шкала_ід"], self.шкали)

    def test_ідентифікатори_унікальні(self):
        self.assertEqual(len({з["ід"] for з in self.записи}), len(self.записи))

    def test_бал_не_видається_за_джерело(self):
        for з in self.записи:
            if з["бал_0_10_укладача"] is not None:
                self.assertEqual(з["бал_0_10_примітка"], "перерахунок_укладача")
            self.assertIsNone(з["обєкт_eppo"])


@unittest.skipUnless(Є_ДЖЕРЕЛО, "теки дослідження немає")
class ЗвіркаЗДжерелом(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.пакет = Е.побудувати()

    def test_один_запис_на_рядок_без_зведення(self):
        рядків = 0
        for _, файл, _ in Е.ФАЙЛИ:
            with open(С.ДОСЛІДЖЕННЯ_ЕФЕКТИВНОСТІ / файл, encoding="utf-8-sig", newline="") as ф:
                рядків += sum(1 for _ in csv.DictReader(ф))
        self.assertEqual(len(self.пакет["записи"]), рядків)

    def test_результат_у_рідній_шкалі(self):
        за_місцем = {(з["файл"], з["рядок"]): з for з in self.пакет["записи"]}
        for _, файл, _ in Е.ФАЙЛИ:
            for н, р in Е._рядки(С.ДОСЛІДЖЕННЯ_ЕФЕКТИВНОСТІ / файл):
                з = за_місцем[(файл, н)]
                self.assertEqual(з["результат_як_написано"], С.чисто(р["рейтинг_джерела"]) or None)
                self.assertEqual(з["url"], С.чисто(р["url"]) or None)

    def test_ідентифікатор_стабільний(self):
        знову = Е.побудувати()
        self.assertEqual([з["ід"] for з in знову["записи"]], [з["ід"] for з in self.пакет["записи"]])


if __name__ == "__main__":
    if not Є_ДЖЕРЕЛО:
        print("NOT RUN: звірка з дослідженням ефективності — теки немає на диску")
    unittest.main()
