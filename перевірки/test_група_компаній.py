# -*- coding: utf-8 -*-
"""Група компаній (ГС-16, слово Власника 29.10.2026): одне господарство з товариствами (назва + ЄДРПОУ);
поле групи без товариства не заводиться; огляд, поля й аналітика можуть показувати одне товариство."""

import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.catalog import (Картотека, Вибірка, група_господарства, перевірити_групу,  # noqa: E402
                              товариство_з_тексту)

ГРУПА = {"назва": "Група компаній «Тест»",
         "товариства": [{"назва": "Тест-Схід", "єдрпоу": "12345678"}, {"назва": "Тест-Захід", "єдрпоу": "87654321"}]}


class ГрупаКомпаній(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_група_")
        self.к = Картотека(self.т)
        self.г = self.к.завести_господарство("Тест", група=ГРУПА)

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def test_паспорт_несе_групу_з_кодами(self):
        г = next(х for х in self.к.господарства() if х["ключ"] == self.г)
        self.assertEqual(г["група"]["назва"], "Група компаній «Тест»")
        self.assertEqual([(т["назва"], т["єдрпоу"]) for т in г["група"]["товариства"]],
                         [("Тест-Схід", "12345678"), ("Тест-Захід", "87654321")])

    def test_поле_групи_без_товариства_не_заводиться(self):
        with self.assertRaises(ValueError):
            self.к.завести_поле(self.г, "П1")
        with self.assertRaises(ValueError):
            self.к.завести_поле(self.г, "П1", товариство="Чуже")
        self.assertFalse(os.path.isdir(self.к.тека_поля(self.г, "П1")), "нічого не заведено")
        ключ = self.к.завести_поле(self.г, "П1", товариство="Тест-Схід")
        self.assertEqual(self.к.паспорт_поля(self.г, ключ)["товариство"], "Тест-Схід")
        self.assertEqual(self.к.завести_поле(self.г, "П1"), ключ, "наявне поле — без змін і без товариства")

    def test_звичайне_господарство_як_досі(self):
        г2 = self.к.завести_господарство("Звичайне")
        ключ = self.к.завести_поле(г2, "П1")
        self.assertNotIn("товариство", self.к.паспорт_поля(г2, ключ))
        self.assertIsNone(група_господарства(self.к.паспорт_господарства(г2)))

    def test_вибірка_товариства_сходиться_з_групою(self):
        for і, т in enumerate(["Тест-Схід", "Тест-Схід", "Тест-Захід"]):
            self.к.завести_поле(self.г, "П%d" % і, товариство=т)
        схід, захід = Вибірка(self.к, "Тест-Схід"), Вибірка(self.к, "Тест-Захід")
        self.assertEqual((len(схід.поля(self.г)), len(захід.поля(self.г)), len(self.к.поля(self.г))), (2, 1, 3))
        self.assertNotEqual(схід.ключ_кешу, self.к.ключ_кешу, "числа товариства не змішуються з групою")
        self.assertEqual(схід.корінь, self.к.корінь)

    def test_перевірка_групи(self):
        with self.assertRaises(ValueError):
            перевірити_групу({"назва": "Г", "товариства": [{"назва": "А", "єдрпоу": "1234"}, {"назва": "Б", "єдрпоу": "12345678"}]})
        with self.assertRaises(ValueError):
            перевірити_групу({"назва": "Г", "товариства": [{"назва": "А", "єдрпоу": "12345678"}]})
        with self.assertRaises(ValueError):
            перевірити_групу({"назва": "", "товариства": ГРУПА["товариства"]})
        self.assertEqual(len(перевірити_групу(ГРУПА)["товариства"]), 2)

    def test_товариство_з_назви_файла(self):
        г = група_господарства(json.load(open(os.path.join(self.т, self.г, "господарство.json"), encoding="utf-8")))
        self.assertEqual(товариство_з_тексту(г, "Протокол_77_ТОВ_ТЕСТ-СХІД_ЛАБ.xlsx"), "Тест-Схід")
        self.assertEqual(товариство_з_тексту(г, "зони 87654321.zip"), "Тест-Захід")
        self.assertIsNone(товариство_з_тексту(г, "протокол без назви.xlsx"))


if __name__ == "__main__":
    unittest.main()
