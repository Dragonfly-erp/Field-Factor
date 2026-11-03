# -*- coding: utf-8 -*-
"""Пакети, вірні джерелу, у ядрі захисту: офіційні групи дії (з правилом базової речовини для ізомерів і солей),
статус ЄС зі знімка, реєстрація з датою знімка, шкала оцінок ефективності, англійські назви рядків досліджень."""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import пакети_знань as ПЗ, ззр  # noqa: E402

ЄСТЬ = os.path.isdir(ПЗ.ТЕКА)


@unittest.skipUnless(ЄСТЬ, "немає теки пакети_даних")
class ГрупиДії(unittest.TestCase):
    def test_офіційний_код_HPPD(self):
        # AgroPlace пише інгібітори HPPD як HRAC 12; офіційний список 2026 — 27.
        self.assertEqual(ПЗ.групи("mesotrione")[0], {"HRAC 27": "HRAC 2026"})

    def test_ізомер_і_сіль_через_базову_речовину(self):
        for назва, код in (("s-metolachlor", "HRAC 15"), ("diquat dibromide", "HRAC 22"),
                           ("fluazifop-p-butyl", "HRAC 1"), ("bentazone", "HRAC 6")):
            г, звідки = ПЗ.групи(назва)
            self.assertIn(код, г, назва)
            self.assertIn("базової речовини", звідки)

    def test_невідома_речовина_не_вгадується(self):
        self.assertEqual(ПЗ.групи("вигадана речовина"), (None, None))

    def test_міст_назв(self):
        self.assertIn("tebuconazole", ПЗ.англійські("тебуконазол"))


@unittest.skipUnless(ЄСТЬ, "немає теки пакети_даних")
class СтатусІРеєстрація(unittest.TestCase):
    def test_статус_зі_знімка_ЄС(self):
        с = ПЗ.статус_єс("gamma-cyhalothrin")
        self.assertEqual(с["статус"], "expired")
        self.assertEqual(ззр.статус_єс({"статус_єс": с["статус"]}), "не чинна")
        self.assertEqual(ззр.статус_єс({"статус_єс": "not_approved"}), "не чинна")

    def test_реєстрація_з_датою_знімка(self):
        р = ПЗ.реєстрація("Елюміс 105 OD")
        self.assertFalse(р["сплила"])
        self.assertIn("30.01.2026", р["джерело"])

    def test_немає_у_знімку_не_доказ(self):
        self.assertIsNone(ПЗ.реєстрація("Препарат, якого немає"))


class ШкалаЕфективності(unittest.TestCase):
    def test_шкала_10_зводиться_до_5(self):
        self.assertEqual(ззр._зірки("8 з 10"), 4.0)
        self.assertEqual(ззр._зірки("4 з 5"), 4.0)
        self.assertEqual(ззр._зірки("не діє"), 0.0)

    def test_оцінка_з_джерелом(self):
        self.assertTrue(ззр._з_джерелом({"умови": "клас=гербіцид; стан=на перевірку"}))
        self.assertTrue(ззр._з_джерелом({"рівень_доказу": "підтверджено джерелом (перевірка)"}))
        self.assertFalse(ззр._з_джерелом({"рівень_доказу": "high", "умови": "Good contact activity"}))


class ПодвійнийКод(unittest.TestCase):
    """Квінмерак за HRAC 2026 — «4/29»: кукурудза толерантна до групи 4 і дуже чутлива до 29 — конфлікт доказів,
    а не «високий ризик» за гіршою групою; соняшник чутливий за обома — ризик лишається."""
    РЕЧ = {"назва": "квінмерак", "групи": ["HRAC 29", "HRAC 4"], "dt50": 25.0, "безпечний_інтервал": "12–18",
           "обмежені": "бобові, соняшник, картопля, овочі, ріпак"}

    def test_кукурудза_конфлікт(self):
        о = ззр.післядія(self.РЕЧ, "Кукурудза на зерно", 10)
        self.assertEqual(о["стан"], ззр.НЕВІДОМО)
        self.assertIn("конфлікт доказів", о["підстава"])

    def test_соняшник_ризик(self):
        self.assertEqual(ззр.післядія(self.РЕЧ, "Соняшник", 10)["стан"], ззр.РИЗИК)


if __name__ == "__main__":
    unittest.main()
