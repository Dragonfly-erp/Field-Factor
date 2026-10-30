# -*- coding: utf-8 -*-
"""Склад полів звіту з історії полів і «Чому поле в цьому типі» (DEC-103).

Перевіряється: звірка ловить базу звіту, що відстала від програми, і «Фактор поля» з іншою кількістю полів; кандидат
із розбіжністю полів не приймається; точний тест Фішера; ознаки поля (не виміряно — не «ні»); рядок матриці ставить ▲
лише там, де різниця не випадкова; ознака без розкиду в матрицю не йде.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import звіт_збірка as ЗЗ  # noqa: E402
from app.core import ознаки_типів as ОТ  # noqa: E402
from app.core import склад_звіту as СЗ  # noqa: E402


def _записати(шлях, дані):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "w", encoding="utf-8") as ф:
        json.dump(дані, ф, ensure_ascii=False)


ДАНІ = {"полів": 3, "га": 30.0, "урожай": {"полів": 2, "га": 20.0}, "без_урожаю": {"полів": 1, "га": 10.0}}


class Звірка(unittest.TestCase):
    def setUp(self):
        self.пайп = tempfile.mkdtemp(prefix="ff_склад_")

    def tearDown(self):
        shutil.rmtree(self.пайп, ignore_errors=True)

    def test_усе_зійшлося(self):
        _записати(os.path.join(self.пайп, "params", "склад_бази.json"), {"числа": {"полів_у_базі": {"значення": 3}}})
        _записати(os.path.join(self.пайп, "out", "field_factor.json"), {"fields": {"а": {}, "б": {}, "в": {}}})
        _записати(os.path.join(self.пайп, "out", "пелюстки_господарства.json"), {"полів": 2})
        self.assertEqual(СЗ.звірити(ДАНІ, self.пайп), [])

    def test_застигла_база_й_чужий_фактор_поля_ловляться(self):
        _записати(os.path.join(self.пайп, "params", "склад_бази.json"), {"числа": {"полів_у_базі": {"значення": 2}}})
        _записати(os.path.join(self.пайп, "out", "field_factor.json"), {"fields": {"а": {}}})
        _записати(os.path.join(self.пайп, "out", "пелюстки_господарства.json"), {"полів": 3})
        р = СЗ.звірити(ДАНІ, self.пайп)
        self.assertEqual(len(р), 3, р)
        self.assertIn("перерахуйте господарство", р[0])

    def test_без_даних_звірки_немає(self):
        self.assertEqual(СЗ.звірити(None, self.пайп), [])


class ПрийняттяЗРозбіжністю(unittest.TestCase):
    def test_кандидат_з_розбіжністю_полів_не_приймається(self):
        корінь = tempfile.mkdtemp(prefix="ff_прийняття_")
        try:
            пайп = os.path.join(корінь, "Г", "_АІК_звіт", "pipeline")
            os.makedirs(os.path.join(пайп, "out"))
            with open(os.path.join(пайп, "build_01.py"), "w", encoding="utf-8") as ф:
                ф.write("")
            кандидат = os.path.join(корінь, "Г", "_АІК_звіт", ЗЗ.КАНДИДАТ)
            _записати(os.path.join(кандидат, "out", "число.json"), {"сума": 1})
            _записати(os.path.join(кандидат, "підсумок.json"),
                      {"changed_files": [], "new_files": ["число.json"],
                       "field_count_mismatch": ["база звіту — 133 полів, програма — 148"]})
            р = ЗЗ.прийняти_кандидата(корінь, "Г", "власник", "підпис")
            self.assertFalse(р["ok"])
            self.assertIn("розходяться з програмою", р["why"])
            self.assertFalse(os.path.isfile(os.path.join(пайп, "out", "число.json")))
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


class ОзнакиТипів(unittest.TestCase):
    def test_фішер_як_у_довіднику(self):
        # Класичний приклад «леді й чай»: [[3, 1], [1, 3]] — двобічне p = 0,486.
        self.assertAlmostEqual(ОТ.фішер(3, 1, 1, 3), 0.4857, places=3)
        self.assertAlmostEqual(ОТ.фішер(10, 0, 0, 10), 1.08e-5, places=6)

    def test_ознаки_поля_не_виміряно_не_дорівнює_ні(self):
        поле = {"урожаї": [{"рік": 2021, "культура": "Кукурудза на зерно"}, {"рік": 2022, "культура": "Кукурудза на зерно"},
                           {"рік": 2023, "культура": "Пшениця озима"}]}
        о = ОТ.ознаки_поля(поле, None, {"ротація": {"з_числом": 3, "з_втратою": 2}})
        self.assertTrue(о["культура_підряд"])
        self.assertTrue(о["переважно_пізні_ярі"])
        self.assertFalse(о["переважно_озимі"])
        self.assertTrue(о["втрата_ротація"])
        self.assertIsNone(о["втрата_живлення"])
        self.assertNotIn("схил_помітний", о)      # без контуру рельєфу немає
        self.assertNotIn("ґрунт_легкий", о)       # без аналізу ґрунту немає

    def test_успадкований_ґрунт_не_вимір(self):
        фп = {"header": {"soil_type": {"code": "Л", "origin": "кандидат · за масивом"}},
              "terrain": {"схил_відс": 1.0, "положення_переважне": "низина", "експозиція": "Пд"}}
        о = ОТ.ознаки_поля({}, фп, None)
        self.assertNotIn("ґрунт_легкий", о)
        self.assertFalse(о["південний_схил"])      # схил менше 2 % — бік не важить
        self.assertTrue(о["переважно_низ"])

    def test_стрілка_лише_для_невипадкової_різниці(self):
        р = ОТ._рядок("х", "Ґрунт", "Легкий ґрунт", "", {"СВ": (10, 10), "ВН": (0, 10), "СН": (1, 2), "НН": (5, 10)})
        self.assertEqual(р["клітини"]["СВ"]["відрізняє"], "частіше")
        self.assertEqual(р["клітини"]["ВН"]["відрізняє"], "рідше")
        self.assertIsNone(р["клітини"]["СН"]["відрізняє"])
        self.assertEqual(р["господарство"], {"є": 16, "оцінено": 32, "частка_відс": 50})
        пояснення = ОТ._пояснення([р])
        self.assertTrue(пояснення["СВ"][0].startswith("▲ Легкий ґрунт — 100 % полів типу (10 з 10)"))
        self.assertEqual(пояснення["СН"], [])


if __name__ == "__main__":
    unittest.main()
