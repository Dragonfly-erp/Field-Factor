# -*- coding: utf-8 -*-
"""Метеоточки за правилом ~3 км (план «стиль A», К5; рішення Власника 22.10.2026).
Координати в тестах умовні — не господарств."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import метеоточки as МТ  # noqa: E402
from app.core.реєстр_полів import відстань_км  # noqa: E402


class Метеоточки(unittest.TestCase):
    def test_кожне_поле_в_радіусі_своєї_точки(self):
        випадок = random.Random(7)
        центри = [("п%d" % і, 46.4 + випадок.random() * 0.4, 32.0 + випадок.random() * 0.6) for і in range(150)]
        групи = МТ.групувати(центри)
        за_ключем = {к: (ш, д) for к, ш, д in центри}
        for г in групи:
            for к in г["поля"]:
                self.assertLessEqual(відстань_км(*за_ключем[к], г["lat"], г["lon"]), МТ.РАДІУС_КМ + 1e-6)
        self.assertEqual(sorted(к for г in групи for к in г["поля"]), sorted(к for к, _, _ in центри))

    def test_близькі_разом_далекі_окремо(self):
        центри = [("а", 46.50, 32.40), ("б", 46.505, 32.405), ("в", 46.70, 32.90)]
        групи = МТ.групувати(центри)
        self.assertEqual(len(групи), 2)
        self.assertIn(["а", "б"], [г["поля"] for г in групи])

    def test_сталий_ідентифікатор(self):
        перший = МТ.групувати([("а", 46.51649, 32.45654)])[0]["ід"]
        self.assertEqual(перший, "МТ_N46516_E32457")
        self.assertEqual(МТ.групувати([("а", 46.51649, 32.45654)])[0]["ід"], перший)
        # нове далеке поле не перейменовує наявної точки
        з_новим = МТ.групувати([("а", 46.51649, 32.45654), ("б", 46.9, 33.1)])
        self.assertIn(перший, [г["ід"] for г in з_новим])

    def test_без_полів_точка_в_місці_господарства(self):
        групи = МТ.групувати([], місце={"lat": 46.89, "lon": 32.58})
        self.assertEqual(len(групи), 1)
        self.assertEqual(групи[0]["поля"], [])
        self.assertIn("місце господарства", групи[0]["правило"])
        self.assertEqual(МТ.групувати([]), [])

    def test_поле_без_центру_не_вигадується(self):
        групи = МТ.групувати([("а", 46.9, 32.4), ("б", None, None)])
        self.assertEqual([г["поля"] for г in групи], [["а"]])


if __name__ == "__main__":
    unittest.main()
