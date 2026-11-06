# -*- coding: utf-8 -*-
"""З-9: перезбір книг захисту З-7 (соя, соняшник, жито озиме, гречка) не губить чужого й доповненого.

1. Збирач З-7 у тимчасову копію пакетів + доповнення З-8 (частина збірки) дають ті самі файли, що лежать у пакетах:
   рядки З-8 («[З-8]» у примітці), колонку `теми` джерел, причини й покриття.
2. Колонка, якої немає в ручній таблиці книги (Б-5: `слот_технології` у `захист_соняшнику/потреби.csv`), після
   перезбору лишається з тими самими значеннями.
3. Латина довідника основних обʼєктів — без кириличних літер (вогнівка соняшникова зіставляється з книгою).
Пакети в репозиторії перевірка не змінює (пише лише в тимчасову теку).
"""
import csv
import importlib.util
import io
import os
import re
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)
from app.core import матриця_ефективності as МЕ  # noqa: E402

ПАКЕТИ = os.path.join(КОРІНЬ, "пакети_даних")
З7 = ("захист_сої", "захист_соняшнику", "захист_жита", "захист_гречки")
ФАЙЛИ = ("оцінки.csv", "потреби.csv", "обʼєкти_потреб.csv", "основні_обʼєкти.csv", "джерела_матриці.csv",
         "прогалини_причини.csv", "покриття.csv", "прогалини.csv", "книга.json")


def _текст(шлях):
    with io.open(шлях, encoding="utf-8-sig", newline="") as ф:
        return ф.read().replace("\r\n", "\n")


def _csv(шлях):
    with io.open(шлях, encoding="utf-8-sig", newline="") as ф:
        return list(csv.DictReader(ф))


class ПерезбірЗ7(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тимч = tempfile.mkdtemp(prefix="ff_з9_")
        for п in os.listdir(ПАКЕТИ):
            if п.startswith("захист_"):
                shutil.copytree(os.path.join(ПАКЕТИ, п), os.path.join(cls.тимч, п))
        шлях = os.path.join(КОРІНЬ, "docs", "product", "plan", "паралельні_сесії", "З7", "зібрати_книги_З7.py")
        сп = importlib.util.spec_from_file_location("зібрати_книги_З7_тест", шлях)
        м = importlib.util.module_from_spec(сп)
        сп.loader.exec_module(м)
        м.ВИХІД = cls.тимч
        for імʼя in ("сої", "соняшнику", "жита", "гречки"):
            м.зібрати(імʼя)
        м.доповнити_з8(cls.тимч)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.тимч, ignore_errors=True)

    def test_перезбір_дає_ті_самі_файли(self):
        for п in З7:
            for ф in ФАЙЛИ:
                with self.subTest(пакет=п, файл=ф):
                    self.assertEqual(_текст(os.path.join(self.тимч, п, ф)), _текст(os.path.join(ПАКЕТИ, п, ф)),
                                     "перезбір змінив би %s/%s" % (п, ф))

    def test_доповнення_з8_живе_після_перезбору(self):
        for п in ("захист_сої", "захист_соняшнику", "захист_жита", "захист_гречки"):
            рядки = _csv(os.path.join(self.тимч, п, "оцінки.csv"))
            self.assertTrue(any(р["примітка"].startswith("[З-8]") for р in рядки), п)
            self.assertIn("теми", _csv(os.path.join(self.тимч, п, "джерела_матриці.csv"))[0])

    def test_колонка_б5_збережена(self):
        було = {р["ід"]: р for р in _csv(os.path.join(ПАКЕТИ, "захист_соняшнику", "потреби.csv"))}
        стало = {р["ід"]: р for р in _csv(os.path.join(self.тимч, "захист_соняшнику", "потреби.csv"))}
        if not any("слот_технології" in р for р in було.values()):
            self.skipTest("у пакеті немає колонки слот_технології")
        self.assertEqual({к: р.get("слот_технології") for к, р in було.items()},
                         {к: р.get("слот_технології") for к, р in стало.items()})

    def test_латина_довідника_без_кирилиці(self):
        for п in ("захист_ріпаку", "захист_соняшнику"):
            for р in _csv(os.path.join(ПАКЕТИ, п, "основні_обʼєкти.csv")):
                with self.subTest(пакет=п, лат=р["лат"]):
                    self.assertFalse(re.search(r"[а-яіїєґА-ЯІЇЄҐ]", р["лат"]))
        вогнівка = next(р for р in _csv(os.path.join(ПАКЕТИ, "захист_соняшнику", "основні_обʼєкти.csv"))
                        if р["укр"] == "Вогнівка соняшникова")
        потреба = {р["лат"] for р in _csv(os.path.join(ПАКЕТИ, "захист_соняшнику", "обʼєкти_потреб.csv"))}
        self.assertTrue(any(МЕ.збіг(к, МЕ.лат_ключі(л)) for к in МЕ.лат_ключі(вогнівка["лат"]) for л in потреба))


if __name__ == "__main__":
    unittest.main()
