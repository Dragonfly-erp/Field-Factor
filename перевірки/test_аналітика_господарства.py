# -*- coding: utf-8 -*-
"""Аналітика господарства (план «стиль A», К10, екрани 13–15).

Синтетика: покриття напрямів «N з M полів», результати сезону (типово —
останній сезон, де зібрано хоча б половину полів), доступність «Фактора
поля» і поле без бюджету — «Немає бюджету», а не нуль.
"""
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import history, аналітика_господарства as АГ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


class Аналітика(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_аналітика_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Тестове")
        self.поля = [self.карт.завести_поле(self.г, н) for н in ("Перше", "Друге")]
        for п, урожай in zip(self.поля, (3.1, 2.8)):
            т = self.карт.тека_поля(self.г, п)
            history.записати(т, "загальне", 2024, {"культура": "Соя", "посів": "2024-04-25", "урожай_т_га": урожай})
            history.записати(т, "загальне", 2025, {"культура": "Соя", "посів": "2025-04-28"})  # сезон ще йде
        history.записати(self.карт.тека_поля(self.г, self.поля[0]), "ґрунт", 2024, {"протокол · зона 1": {"pH_KCl": 6.1}})

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_огляд_покриття(self):
        о = АГ.огляд(self.карт, self.г)
        н = {х["ключ"]: (х["є"], х["усього"]) for х in о["напрями"]}
        self.assertEqual(н["результати"], (2, 2))
        self.assertEqual(н["ґрунт"], (1, 2))
        self.assertEqual(н["економіка"], (0, 2))
        self.assertEqual(о["період"], "2024–2025")

    def test_результати_типово_останній_зібраний_сезон(self):
        р = АГ.результати(self.карт, self.г)
        self.assertEqual(р["рік"], "2024", "2025 ще не зібрано — типово показується 2024")
        self.assertEqual({п["назва"]: п["урожай"] for п in р["поля"]}, {"Перше": 3.1, "Друге": 2.8})
        р25 = АГ.результати(self.карт, self.г, 2025)
        self.assertEqual({п["стан"] for п in р25["поля"]}, {"Немає даних"})

    def test_фактор_і_економіка_без_бюджету(self):
        ф = {п["назва"]: п for п in АГ.фактор(self.карт, self.г)["поля"]}
        self.assertIn("аналізу ґрунту", ф["Друге"]["бракує"])
        е = АГ.економіка(self.карт, КОРІНЬ_ПРОДУКТУ, self.г)
        self.assertIsNone(е["рік"])
        self.assertTrue(all(not п["є"] and п["стан"] == "Немає бюджету" for п in е["поля"]))


if __name__ == "__main__":
    unittest.main()
