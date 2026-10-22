# -*- coding: utf-8 -*-
"""Майстер-таблиця через пакет змін (план робочого фактора, D).

Передпоказ нічого не пише: ні історії, ні нових полів, ні рейтингу.
Підтвердження — ревізія даних; повторна таблиця — «змін немає».
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import history, master_table as МТ, зміни_даних as З  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

try:
    import openpyxl
    Є_OPENPYXL = True
except ImportError:  # pragma: no cover
    Є_OPENPYXL = False


def _таблиця(шлях):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.append(["Поле", "Рік", "Культура", "Гібрид / сорт", "Дата посіву", "Урожайність, т/га", "Рейтинг",
               "МТН, г", "Міжряддя, см", "Схожість, %"])
    ws.append(["Біля ставу", 2024, "Соя", "Сорт А", "2024-04-28", 3.1, 4, 165, 45, 92])
    ws.append(["Нове поле", 2024, "Пшениця озима", None, None, 6.2, None, None, None, None])
    wb.save(шлях)


@unittest.skipUnless(Є_OPENPYXL, "майстер-таблиця читає .xlsx")
class МайстерТаблиця(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_мт_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Тестове")
        self.поле = self.карт.завести_поле(self.г, "Біля ставу")
        self.шлях = os.path.join(self.к, "таблиця.xlsx")
        _таблиця(self.шлях)
        self.розбір = МТ.розібрати(self.шлях)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def _тека(self):
        return self.карт.тека_поля(self.г, self.поле)

    def test_передпоказ_нічого_не_пише(self):
        полів_було = len(self.карт.поля(self.г))
        р = МТ.закласти(self.карт, self.г, self.розбір, заводити_відсутні=True, лише_показати=True)
        self.assertIsNone(р["ревізія"])
        self.assertTrue(р["пакет"]["рядки"])
        self.assertEqual(history.блок(self._тека(), "загальне").get("роки") or {}, {})
        self.assertEqual(len(self.карт.поля(self.г)), полів_було)
        self.assertEqual(З.голова(os.path.join(self.к, self.г)), 0)

    def test_підтвердження_ревізія_і_повтор_без_змін(self):
        р = МТ.закласти(self.карт, self.г, self.розбір)
        self.assertIsNotNone(р["ревізія"])
        рік = (history.блок(self._тека(), "загальне").get("роки") or {}).get("2024") or {}
        self.assertEqual((рік.get("культура"), рік.get("урожай_т_га")), ("Соя", 3.1))
        # МТН, міжряддя й схожість доходять до історії тими ключами, що читає розрахунок (вада К0).
        self.assertEqual((рік.get("мтн_г"), рік.get("міжряддя_см"), рік.get("схожість_відс")), (165, 45, 92))
        self.assertEqual(р["не_знайшлось"], ["Нове поле"])
        повтор = МТ.закласти(self.карт, self.г, self.розбір, лише_показати=True)
        self.assertFalse([х for х in повтор["пакет"]["рядки"] if х["стан"] != "без_змін"])


if __name__ == "__main__":
    unittest.main()
