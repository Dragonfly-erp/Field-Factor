# -*- coding: utf-8 -*-
"""Пакет «дозволене_використання»: розбір сфери застосування, речовин, статусу ЄС і сам пакет.

Розбір перевіряється на рядках, переписаних із переліку (без даних). Пакет на диску — якщо зібраний.
Звірка з джерелом читає книгу Власника; без неї друкує NOT RUN і пропускається.
"""
import collections
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.довідники.пакети import дозволене_використання as Д, спільне as С  # noqa: E402

ТЕКА = os.path.join(КОРІНЬ, "пакети_даних", "дозволене_використання")
СТАТУСИ = {"approved", "not approved", "expired", "pending", "unknown"}


def _культури(рядок):
    return [(в["культура"], в["сезонність"]) for в in Д.розібрати_сферу(рядок)]


class РозбірСфери(unittest.TestCase):
    def test_культура_перед_нормою(self):
        в = Д.розібрати_сферу("Пшениця - 0,12-0,14 л/га, соя - 0,1-0,14 л/га")
        self.assertEqual([(х["культура"], х["норма_мін"], х["норма_макс"], х["одиниця_норми"]) for х in в],
                         [("пшениця", 0.12, 0.14, "л/га"), ("соя", 0.1, 0.14, "л/га")])

    def test_пшениця_без_сезону_не_стає_озимою(self):
        в = Д.розібрати_сферу("Пшениця (0,5-1 л/га), ячмінь (0,5-1 л/га)")
        self.assertEqual(в[0]["культура"], "пшениця")
        self.assertIsNone(в[0]["сезонність"])

    def test_озимий_та_ярий_розподіляється_як_написано(self):
        self.assertEqual(_культури("Ріпак озимий та ярий,Кукурудза,Соняшник 0,4-0,6 л/га"),
                         [("ріпак", "озима"), ("ріпак", "яра"), ("кукурудза", None), ("соняшник", None)])

    def test_норма_перед_культурами(self):
        в = Д.розібрати_сферу("0,5 - 0,7 л/га - пшениця озима та яра, ячмінь озимий та ярий, двократно")
        self.assertEqual([(х["культура"], х["сезонність"]) for х in в],
                         [("пшениця", "озима"), ("пшениця", "яра"), ("ячмінь", "озима"), ("ячмінь", "яра")])
        self.assertTrue(all(х["норма_мін"] == 0.5 and х["кратність_макс"] == 2 for х in в))

    def test_стійкі_гібриди_лишаються_при_культурі(self):
        в = Д.розібрати_сферу("соняшник (сорти та гібриди, стійкі до дії імідазолінонів) - 1,0-1,2 л/га - однократно")
        self.assertEqual(len(в), 1)
        self.assertEqual(в[0]["культура"], "соняшник")
        self.assertIn("імідазолінонів", в[0]["лише_стійкі_гібриди_сорти"])
        self.assertEqual(в[0]["кратність_макс"], 1)

    def test_поле_під_посів_не_є_дозволом_на_посів(self):
        в = Д.розібрати_сферу("Поля, призначені під посів кукурудзи, сої (2,0-5,0 л/га)")
        self.assertTrue(в)
        self.assertTrue(all(х["поле_до_сівби_культури"] for х in в))

    def test_норма_без_одиниці_лишається_невідомою(self):
        в = Д.розібрати_сферу("сорго (2-3, однократно)")
        self.assertEqual(в[0]["культура"], "сорго")
        self.assertIsNone(в[0]["норма_мін"])
        self.assertEqual(в[0]["норма_причина_null"], "не_знайдено")

    def test_пар_адювант_не_стає_культурою(self):
        в = Д.розібрати_сферу("кукурудза 40-50 г/га + 200 мл ПАР Талант, однократно")
        self.assertEqual([х["культура"] for х in в], ["кукурудза"])

    def test_кратність(self):
        self.assertEqual(С.кратність("одно- - трикратно"), 3)
        self.assertEqual(С.кратність("п’ятикратно"), 5)
        self.assertEqual(С.кратність("кратність обробок 1-2"), 2)
        self.assertIsNone(С.кратність("за 2 тижні до висіву"))


class Речовини(unittest.TestCase):
    def test_ефір_зберігається_як_написано_і_дає_батьківську(self):
        рр = Д.розібрати_речовини("2-етилгексиловий ефір 2,4-Д, 452,42 г/л + флорасулам, 6,25 г/л")
        self.assertEqual([(р["назва"], р["концентрація"], р["одиниця"]) for р in рр],
                         [("2-етилгексиловий ефір 2,4-Д", 452.42, "г/л"), ("флорасулам", 6.25, "г/л")])
        self.assertEqual(рр[0]["батьківська_речовина"], "2,4-Д")
        self.assertEqual(рр[1]["батьківська_речовина"], "флорасулам")

    def test_титр_не_перетворюється_на_число(self):
        р = Д.розібрати_речовини("Bradyrhizobium japonicum, титр життєздатних клітин – не менше 2*109 КУО/мл")[0]
        self.assertIsNone(р["концентрація"])
        self.assertIsNotNone(р["концентрація_причина_null"])


class СтатусЄС(unittest.TestCase):
    def test_ніколи_не_булевий(self):
        self.assertEqual(Д.статус_єс("Approved", "2030-12-31"), "approved")
        self.assertEqual(Д.статус_єс("Not approved", "2020-04-30"), "expired")
        self.assertEqual(Д.статус_єс("Not approved", None), "not approved")
        self.assertEqual(Д.статус_єс("Pending", None), "pending")
        self.assertEqual(Д.статус_єс(None, None), "unknown")


@unittest.skipUnless(os.path.isfile(os.path.join(ТЕКА, "маніфест.json")), "пакет не зібрано")
class Пакет(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.маніфест = json.load(open(os.path.join(ТЕКА, "маніфест.json"), encoding="utf-8"))
        cls.препарати = С.читати_csv(os.path.join(ТЕКА, "препарати.csv"))
        cls.використання = С.читати_csv(os.path.join(ТЕКА, "використання.csv"))
        cls.речовини = С.читати_jsonl(os.path.join(ТЕКА, "речовини_переліку.jsonl"))
        cls.єс = С.читати_jsonl(os.path.join(ТЕКА, "статус_єс.jsonl"))

    def test_лічильники_маніфесту(self):
        р = self.маніфест["рядків"]
        self.assertEqual(р["препарати.csv"], len(self.препарати))
        self.assertEqual(р["використання.csv"], len(self.використання))
        self.assertEqual(р["статус_єс.jsonl"], len(self.єс))

    def test_кожен_рядок_має_місце_в_джерелі(self):
        for х in self.препарати + self.використання:
            self.assertEqual(х["аркуш"], "2024")
            self.assertTrue(х["рядок"] and int(х["рядок"]) > 4)
        for з in self.єс:
            self.assertEqual(з["джерело"]["аркуш"], "Active Substance")

    def test_ідентифікатори_унікальні_і_звʼязані(self):
        ід = [х["ід"] for х in self.препарати]
        self.assertEqual(len(ід), len(set(ід)))
        self.assertEqual(len({х["ід"] for х in self.використання}), len(self.використання))
        self.assertTrue({х["препарат_ід"] for х in self.використання} <= set(ід))

    def test_статуси_лише_з_переліку(self):
        self.assertTrue({з["статус"] for з in self.єс} <= СТАТУСИ)
        self.assertTrue({р["статус_єс"] for р in self.речовини} <= СТАТУСИ | {"конфлікт"})
        for р in self.речовини:
            if р["статус_єс"] == "unknown":
                self.assertTrue(р["статус_єс_причина"])

    def test_невідоме_має_причину(self):
        for х in self.використання:
            if х["норма_мін"] is None:
                self.assertIn(х["норма_причина_null"], Д.КОДИ_ПРИЧИН["норма_причина_null"])
            if х["кратність_макс"] is None:
                self.assertEqual(х["кратність_звідки"], "не_названо")

    def test_немає_префіксного_злиття_культур(self):
        # культура без сезону в тексті не отримує сезону
        for х in self.використання:
            if х["культура"] == "пшениця" and х["культура_як_написано"].lower() == "пшениця":
                self.assertIsNone(х["сезонність"])


@unittest.skipUnless(os.path.isfile(С.КНИГА_ВЛАСНИКА), "книги Власника немає")
class ЗвіркаЗДжерелом(unittest.TestCase):
    def test_один_препарат_на_рядок_аркуша(self):
        import openpyxl
        ws = openpyxl.load_workbook(С.КНИГА_ВЛАСНИКА, read_only=True)["2024"]
        рядків = sum(1 for н, р in enumerate(ws.iter_rows(values_only=True), start=1) if н > 4 and р[1])
        препарати, використання, _ = Д.прочитати_перелік()
        self.assertEqual(len(препарати), рядків)
        self.assertGreaterEqual(len(використання), len(препарати) * 0.9)

    def test_статуси_єс_відповідають_аркушу(self):
        записи = Д.прочитати_єс()
        за = collections.Counter(з["статус_як_написано"] for з in записи)
        self.assertEqual(sum(1 for з in записи if з["статус"] == "approved"), за["Approved"])
        self.assertEqual(sum(1 for з in записи if з["статус"] in ("expired", "not approved")), за["Not approved"])


if __name__ == "__main__":
    if not os.path.isfile(С.КНИГА_ВЛАСНИКА):
        print("NOT RUN: звірка з книгою Власника — книги немає на диску")
    unittest.main()
