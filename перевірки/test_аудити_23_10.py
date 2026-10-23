# -*- coding: utf-8 -*-
"""Два аудити 23.10.2026 (ревізія К6–К13 і аудит реалізації): відтворення й захист.\n\nКожен клас — одна знахідка. Усе на тимчасовій картотеці, без робочих даних.\n"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import звіт_дані  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402


def _писати(шлях, дані):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "w", encoding="utf-8") as ф:
        json.dump(дані, ф, ensure_ascii=False)


class Тимчасова(unittest.TestCase):
    def setUp(self):
        self.т = tempfile.mkdtemp(prefix="ff_аудити_")
        self.корінь = os.path.join(self.т, "картотека")
        os.makedirs(self.корінь)
        self.к = Картотека(self.корінь)

    def tearDown(self):
        shutil.rmtree(self.т, ignore_errors=True)


class A01_КартаҐрунтуСвогоГосподарства(Тимчасова):
    """Карта ґрунтів іншого господарства не отримує атласу господарства звіту."""

    def setUp(self):
        super().setUp()
        self.пілот = self.к.завести_господарство("Пілот")
        self.інше = self.к.завести_господарство("Інше")
        паспорт = os.path.join(self.корінь, self.пілот, "господарство.json")
        with open(паспорт, encoding="utf-8") as ф:
            п = json.load(ф)
        п["компас"] = True
        _писати(паспорт, п)
        _писати(os.path.join(звіт_дані._out(self.корінь), "атлас.json"),
                {"поля": [{"id": "1", "га": 10, "зони": []}], "забезпеченість": []})

    def test_інше_господарство_без_полів_пілота(self):
        д = звіт_дані.карта_ґрунту(self.корінь, self.інше)
        self.assertFalse(д["є"])
        self.assertEqual(д["поля"], [])
        self.assertEqual(д["господарство"]["ключ"], self.інше)
        for функція in (звіт_дані.карта_екрана_01, звіт_дані.траєкторія_екрана_01):
            self.assertFalse(функція(self.корінь, self.інше)["є"])

    def test_своє_господарство_бачить_свій_атлас(self):
        д = звіт_дані.карта_ґрунту(self.корінь, self.пілот)
        self.assertEqual(len(д["поля"]), 1)
        self.assertEqual(д["господарство"]["ключ"], self.пілот)

    def test_сторінка_передає_господарство_і_звіряє_відповідь(self):
        with open(os.path.join(КОРІНЬ, "app", "web", "карта-ґрунту.js"), encoding="utf-8") as ф:
            js = ф.read()
        self.assertIn("'/api/карта-ґрунту' + запит_г", js)
        self.assertIn("'/api/звіт-дані' + запит_г", js)
        self.assertIn("(дані.господарство || {}).ключ !== ГОСП", js)


class A05_ТекстЕкранується(unittest.TestCase):
    """Кожна функція «текст → розмітка» на сторінках екранує < > &."""

    ВИЗНАЧЕННЯ = re.compile(r"const (\w+) = \(?т\)? => String\(т === null \|\| т === undefined \? (?:''|\"\") : т\)(.*)")

    def test_усі_функції_показу_тексту_екранують(self):
        тека = os.path.join(КОРІНЬ, "app", "web")
        погані = []
        for імʼя in sorted(os.listdir(тека)):
            if not імʼя.endswith((".js", ".html")):
                continue
            with open(os.path.join(тека, імʼя), encoding="utf-8") as ф:
                рядки = ф.read().splitlines()
            for і, р in enumerate(рядки):
                м = self.ВИЗНАЧЕННЯ.search(р)
                if not м:
                    continue
                хвіст = м.group(2) + " " + (рядки[і + 1] if і + 1 < len(рядки) else "")
                екранує = "&lt;" in хвіст and "&amp;" in хвіст
                # Без екранування — лише там, де результат іде тільки в textContent.
                if not екранує and імʼя != "гроші.html":
                    погані.append("%s: %s" % (імʼя, м.group(1)))
        self.assertEqual(погані, [])


class R01_ПовторнийФайлДоповнює(unittest.TestCase):
    """Файл без колонки температури не стирає вже прийняту температуру; перегляд = запис."""

    def test_доповнення(self):
        from app.core import погода_csv as ПС
        к = tempfile.mkdtemp(prefix="ff_r01_")
        try:
            os.makedirs(os.path.join(к, "Г"))
            повний = "дата,т,опади\n2025-05-01,15,7\n2025-05-02,16,0\n".encode()
            з = {"date": {"колонка": "дата"}, "tmean": {"колонка": "т", "одиниця": "°C"},
                 "precip": {"колонка": "опади", "одиниця": "мм"}}
            ПС.прийняти(к, "Г", повний, "а.csv", з, "Своя", ["П1"])
            частковий = "дата,опади\n2025-05-01,7\n2025-05-02,1\n".encode()
            з2 = {"date": {"колонка": "дата"}, "precip": {"колонка": "опади", "одиниця": "мм"}}
            п = ПС.перевірити(частковий, з2)
            перегляд = ПС.майбутні_зміни(к, "Г", п, "ВС_01")
            self.assertEqual((перегляд["без_змін"], перегляд["змінених"]), (1, 1))
            в = ПС.прийняти(к, "Г", частковий, "б.csv", з2, None, ["П1"], станція_ід="ВС_01")
            self.assertEqual((в["без_змін"], в["змінених"]), (1, 1))
            доби = ПС._наявні_доби(os.path.join(ПС.тека(к, "Г"), "ВС_01.csv"))
            self.assertEqual(доби["2025-05-01"]["tmean"], 15.0, "температура не стерта")
            self.assertEqual(доби["2025-05-02"]["precip"], 1.0, "передане значення оновлене")
            # Повтор того самого файла — без змін.
            п2 = ПС.перевірити(частковий, з2)
            self.assertEqual(ПС.майбутні_зміни(к, "Г", п2, "ВС_01")["змінених"], 0)
        finally:
            shutil.rmtree(к, ignore_errors=True)


class R02_ОновленняЗонНеГубитьСтанцію(Тимчасова):
    def test_станція_лишається(self):
        import datetime
        from app.core import погода_csv as ПС, погодні_зони as ПЗ
        sys.path.insert(0, os.path.join(КОРІНЬ, "перевірки"))
        from test_погодні_зони import фальшивий_copernicus, Ш0, Д0
        г = self.к.завести_господарство("Нове")
        п = self.к.завести_поле(г, "Перше")
        self.к.оновити_поле(г, п, {"координати": "%s, %s" % (Ш0, Д0)})
        ПЗ.оновити(self.к, г, по_дату="2024-06-10", завантажити=фальшивий_copernicus, початок="2024-06-01")
        ПС.прийняти(self.корінь, г, "дата,опади\n2024-06-01,3\n".encode(), "с.csv",
                    {"date": {"колонка": "дата"}, "precip": {"колонка": "опади", "одиниця": "мм"}}, "Своя", [п])
        ПЗ.оновити(self.к, г, по_дату="2024-06-12", завантажити=фальшивий_copernicus, початок="2024-06-01")
        станції = ПС.станції(self.корінь, г)
        self.assertEqual([с["ід"] for с in станції], ["ВС_01"])
        self.assertEqual(станції[0]["поля"], [п])
        self.assertTrue(ПЗ.маніфест(ПЗ.тека(self.корінь, г))["точки"])


class R04_ПорожнійСезонНевідомий(unittest.TestCase):
    def test_жодної_доби_у_вікні(self):
        from app.core import copernicus as CP, погода_csv as ПС, погода_прийом as ПП
        к = tempfile.mkdtemp(prefix="ff_r04_")
        try:
            тека = ПС.тека(к, "Г")
            os.makedirs(тека)
            CP.записати_csv(os.path.join(тека, "ПЗ_01.csv"), 49.5, 30.5, 180,
                            [["2023-01-01"] + ["1"] * 14])
            with open(os.path.join(тека, "метеоточки.json"), "w", encoding="utf-8") as ф:
                json.dump({"точки": [{"ід": "ПЗ_01", "поля": ["П1"]}]}, ф)
            параметри = os.path.join(к, "params")
            os.makedirs(параметри)
            with open(os.path.join(параметри, "культури_погода.json"), "w", encoding="utf-8") as ф:
                json.dump({"культури": [{"назва": "Соя", "gdd_база_C": 10}]}, ф)
            база = {"fields_all": [{"field_id": "П1", "метеоточка_id": "ПЗ_01"}],
                    "agronomy": [{"field_id": "П1", "рік": 2026, "культура": "Соя", "дата_посіву": "2026-05-01"}],
                    "yields_all": [{"field_id": "П1", "рік": 2026, "культура": "Соя", "дата_збирання": "2026-05-04"}]}
            сезон = ПП.обчислити(тека, база, КОРІНЬ, параметри)["weather_season"][0]
            self.assertEqual(сезон["діб_у_вікні"], сезон["діб_без_даних"])
            for к_ in ("опади_сума_мм", "ET0_сума_мм", "дефіцит_вологи_мм", "радіація_сума_МДж"):
                self.assertIsNone(сезон[к_], к_)
        finally:
            shutil.rmtree(к, ignore_errors=True)


class R14_НеможливіЗначенняЙПояс(unittest.TestCase):
    def test_валідатор(self):
        from app.core import погода_csv as ПС
        байти = "дата,т,мін,макс,опади\n2025-05-01,999,10,20,-50\n2025-05-02,15,25,20,1\n2025-05-03,15,10,20,2\n".encode()
        з = {"date": {"колонка": "дата"}, "tmean": {"колонка": "т", "одиниця": "°C"},
             "tmin": {"колонка": "мін", "одиниця": "°C"}, "tmax": {"колонка": "макс", "одиниця": "°C"},
             "precip": {"колонка": "опади", "одиниця": "мм"}}
        п = ПС.перевірити(байти, dict(з, _пояс="Mars/Olympus"))
        self.assertTrue(any("часовий пояс" in с["що"] for с in п["стоп"]))
        п = ПС.перевірити(байти, dict(з, _пояс="Europe/Kyiv"))
        self.assertFalse(п["стоп"])
        self.assertIsNone(п["доби"]["2025-05-01"]["tmean"])
        self.assertIsNone(п["доби"]["2025-05-01"]["precip"])
        self.assertIsNone(п["доби"]["2025-05-02"]["tmin"])
        self.assertEqual(п["доби"]["2025-05-03"]["precip"], 2.0)
        self.assertEqual(п["якість"]["сумнівні"], 3)
        self.assertTrue(any("неможливі" in у["що"] for у in п["увага"]))


class R05_ЧастковаФормаНеХоваєОперації(unittest.TestCase):
    def test_змішана_історія_без_втрат_і_дублів(self):
        from app.core import операції_господарства as ОГ
        захист = {"препарати": [{"сире": "Препарат А", "дата": "2025-05-10", "норма": 1, "одиниця": "л/га"}]}
        часткова = {"загальне": {"культура": "Соя", "посів": "2025-04-25"}, "захист": захист,
                    "операції": {"перелік": [{"вид": "сівба", "дата": "2025-04-25"}]}}
        події = ОГ.події_сезону(часткова)
        self.assertEqual(sum(1 for п in події if п["вид"] == "обприскування"), 1, "старий захист видно")
        повна = dict(часткова, операції={"перелік": [
            {"вид": "сівба", "дата": "2025-04-25"},
            {"вид": "обприскування", "дата": "2025-05-10", "продукт": "Препарат А", "норма": 1, "одиниця": "л/га"}]})
        події = ОГ.події_сезону(повна)
        self.assertEqual(sum(1 for п in події if п["вид"] == "обприскування"), 1, "без подвоєння")


if __name__ == "__main__":
    unittest.main()
