# -*- coding: utf-8 -*-
"""Надійність запису плану (К0: Т2, Т3, Т5, ДВ-91).

- застаріла вкладка не затирає новіших рішень: запис іде від номера, з якого почато зміну;
- «немає», «пошкоджено» й «немає доступу» — різні стани, і пошкоджений план не зникає без сліду;
- відбиток даних Планування помічає зміну кожного джерела, зокрема заміну файла старішою копією.
"""

import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import планування_атлас as ПА  # noqa: E402


class ЗаписВідНомера(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_номер_запису_росте(self):
        р1 = ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 1}, база=0)
        р2 = ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 2}, база=р1["версія"])
        self.assertEqual((р1["версія"], р2["версія"]), (1, 2))
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["версія"], 2)
        self.assertEqual(ПА.стан(self.тека, "Г", 2027)["crop"], 2)

    def test_застаріла_вкладка_не_затирає(self):
        ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": "вкладка А"}, база=0)
        # Вкладка Б відкрита ще до запису А (бачила номер 0) — її запис відхилено, рішення А на місці.
        р = ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": "вкладка Б"}, база=0)
        self.assertFalse(р["гаразд"])
        self.assertTrue(р["конфлікт"])
        self.assertEqual(р["версія"], 1)
        self.assertEqual(ПА.стан(self.тека, "Г", 2027)["crop"], "вкладка А")

    def test_немає_доступу_не_пише(self):
        ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 1}, база=0)
        шлях = ПА._шлях_стану(self.тека, "Г", 2027)
        справжній = open

        def _відмова(ш, *a, **к):
            if os.path.abspath(str(ш)) == os.path.abspath(шлях):
                raise PermissionError(13, "немає доступу")
            return справжній(ш, *a, **к)

        with mock.patch("builtins.open", _відмова):
            self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "немає доступу")
            р = ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 2}, база=1)
        self.assertFalse(р["гаразд"])
        self.assertNotIn("конфлікт", р)
        self.assertEqual(ПА.стан(self.тека, "Г", 2027)["crop"], 1)

    def test_немає_і_пошкоджено_різні(self):
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "немає")
        ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 1}, база=0)
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "є")
        with open(ПА._шлях_стану(self.тека, "Г", 2027), "w", encoding="utf-8") as ф:
            ф.write("{зіпсовано")
        з = ПА.стан_запису(self.тека, "Г", 2027)
        self.assertEqual(з["статус"], "пошкоджено")
        self.assertEqual(len(з["відкладені"]), 1)
        # Повторне читання не робить пошкоджений план «порожнім»: слід лишається, доки консультант не запише новий.
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "пошкоджено")
        ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 3}, база=0)
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "є")

    def test_не_обʼєкт_пошкоджено(self):
        os.makedirs(os.path.dirname(ПА._шлях_стану(self.тека, "Г", 2027)))
        with open(ПА._шлях_стану(self.тека, "Г", 2027), "w", encoding="utf-8") as ф:
            json.dump([1, 2], ф)
        self.assertEqual(ПА.стан_запису(self.тека, "Г", 2027)["статус"], "пошкоджено")

    def test_тимчасових_файлів_не_лишається(self):
        ПА.зберегти_стан(self.тека, "Г", 2027, {"crop": 1}, база=0)
        тека = os.path.dirname(ПА._шлях_стану(self.тека, "Г", 2027))
        self.assertFalse([ф for ф in os.listdir(тека) if ф.endswith(".нове")])


class Відбиток(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp()
        self.поле = os.path.join(self.тека, "Г", "поле1", "історія")
        os.makedirs(self.поле)
        for ім in ("2025.json", "2026.json"):
            with open(os.path.join(self.поле, ім), "w", encoding="utf-8") as ф:
                ф.write("{}")
        self._картотека = mock.patch("app.core.catalog.Картотека")
        к = self._картотека.start()
        к.return_value.поля.return_value = [{"ключ": "поле1"}]
        к.return_value.тека_поля.return_value = os.path.dirname(self.поле)

    def tearDown(self):
        self._картотека.stop()
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_заміна_старішим_файлом_помітна(self):
        старий, новий = (os.path.join(self.поле, ім) for ім in ("2025.json", "2026.json"))
        os.utime(старий, (1_000_000, 1_000_000))
        os.utime(новий, (2_000_000, 2_000_000))
        до = ПА._відбиток(self.тека, "Г", 2027)
        # Старіший файл замінено іншою копією, теж старішою за найновіший — найбільший час теки не змінився.
        with open(старий, "w", encoding="utf-8") as ф:
            ф.write('{"урожай": 41}')
        os.utime(старий, (1_500_000, 1_500_000))
        self.assertNotEqual(до, ПА._відбиток(self.тека, "Г", 2027))

    def test_зникнення_джерела_помітне(self):
        до = ПА._відбиток(self.тека, "Г", 2027)
        os.remove(os.path.join(self.поле, "2025.json"))
        self.assertNotEqual(до, ПА._відбиток(self.тека, "Г", 2027))

    def test_той_самий_стан_той_самий_відбиток(self):
        self.assertEqual(ПА._відбиток(self.тека, "Г", 2027), ПА._відбиток(self.тека, "Г", 2027))


if __name__ == "__main__":
    unittest.main()
