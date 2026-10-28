# -*- coding: utf-8 -*-
"""Майстер-таблиця: урожай у ц/га (план ДП-01; DEC-074 п. 3 — явна вада).

Зелене: 50 ц/га і 5 т/га дають 5 т/га; первинне число й одиниця файла видно в передпоказі; десяткова кома
читається; CSV (UTF-8 і Windows-1251) дає те саме, що й .xlsx; повторний прийом не ділить удруге.
Червоне: порожня клітинка не стає нулем; колонка без одиниці не ділиться мовчки — передпоказ про це каже, а
числа понад межу т/га називає прямо; старий .xls — зрозуміла відмова, а не порожній аркуш. Лише синтетика.
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import openpyxl  # noqa: E402

from app.core import history, master_table  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

ШАПКА = ["Поле", "Рік", "Культура", "Врожайність, ц/га"]
РЯДКИ = [["Поле 1", 2025, "Пшениця", 50], ["Поле 2", 2025, "Кукурудза", "45,5"], ["Поле 3", 2025, "Соя", None]]


def _xlsx(шлях, шапка, рядки):
    к = openpyxl.Workbook()
    к.active.append(шапка)
    for р in рядки:
        к.active.append(р)
    к.save(шлях)


class УрожайЦГа(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_цга_")

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)

    def _сезони(self, розбір):
        return {п["поле"]: п["роки"]["2025"] for п in розбір["поля"]}

    def test_ц_га_ділиться_т_га_ні(self):
        ц = os.path.join(self.т, "ц.xlsx")
        _xlsx(ц, ШАПКА, РЯДКИ)
        т = os.path.join(self.т, "т.xlsx")
        _xlsx(т, ["Поле", "Рік", "Культура", "Урожайність, т/га"], [["Поле 1", 2025, "Пшениця", 5]])
        с = self._сезони(master_table.розібрати(ц))
        self.assertEqual(с["Поле 1"]["урожай"], 5.0)
        self.assertEqual(с["Поле 1"]["урожай_у_файлі"], {"значення": 50.0, "одиниця": "ц/га"})
        self.assertEqual(с["Поле 2"]["урожай"], 4.55)                 # десяткова кома
        self.assertNotIn("урожай", с["Поле 3"])                       # порожнє не стає нулем
        self.assertEqual(self._сезони(master_table.розібрати(т))["Поле 1"]["урожай"], 5.0)

    def test_csv_той_самий_результат(self):
        ц = os.path.join(self.т, "ц.xlsx")
        _xlsx(ц, ШАПКА, РЯДКИ)
        еталон = self._сезони(master_table.розібрати(ц))
        for кодування, роздільник in (("utf-8-sig", ";"), ("cp1251", ";"), ("utf-8", "\t")):
            шлях = os.path.join(self.т, "ц_%s.csv" % кодування)
            with open(шлях, "w", encoding=кодування, newline="") as ф:
                for р in [ШАПКА] + РЯДКИ:
                    ф.write(роздільник.join("" if в is None else str(в) for в in р) + "\n")
            с = self._сезони(master_table.розібрати(шлях))
            self.assertEqual({п: в.get("урожай") for п, в in с.items()}, {п: в.get("урожай") for п, в in еталон.items()},
                             кодування)

    def test_без_одиниці_не_мовчки(self):
        шлях = os.path.join(self.т, "без.xlsx")
        _xlsx(шлях, ["Поле", "Рік", "Культура", "Урожай"], [["Поле 1", 2025, "Пшениця", 52], ["Поле 2", 2025, "Соя", 3.1]])
        р = master_table.розібрати(шлях)
        с = self._сезони(р)
        self.assertEqual((с["Поле 1"]["урожай"], с["Поле 2"]["урожай"]), (52.0, 3.1))   # не ділиться навмання
        текст = " ".join(р["попередження"])
        self.assertIn("одиниця урожаю не вказана", текст)
        self.assertIn("схоже на ц/га", текст)

    def test_xls_зрозуміла_відмова(self):
        шлях = os.path.join(self.т, "старий.xls")
        with open(шлях, "wb") as ф:
            ф.write(b"\xd0\xcf\x11\xe0")
        with self.assertRaisesRegex(ValueError, "збережіть як .xlsx"):
            master_table.розібрати(шлях)

    def test_повторний_прийом_не_ділить_удруге(self):
        к = Картотека(os.path.join(self.т, "картотека"))
        г = к.завести_господарство("Обрій")
        шлях = os.path.join(self.т, "ц.xlsx")
        _xlsx(шлях, ШАПКА, РЯДКИ)
        for _ in range(2):
            master_table.закласти(к, г, master_table.розібрати(шлях), заводити_відсутні=True)
        ключ = next(п["ключ"] for п in к.поля(г) if п.get("назва") == "Поле 1")
        рік = history.блок(к.тека_поля(г, ключ), "загальне")["роки"]["2025"]
        self.assertEqual(рік.get("урожай_т_га"), 5.0)


if __name__ == "__main__":
    unittest.main()
