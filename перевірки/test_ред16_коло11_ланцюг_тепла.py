# -*- coding: utf-8 -*-
"""Тести одинадцятого кола · ланцюг тепла (4 нові культури, звірка фаз із NDVI поля й зон,
узгодження строк.py / погода.py, нульова регресія 5 основних культур).

Даних господарств немає. Репозиторій FieldFactor не змінюється.

Запуск (у пакеті):
  C:\\WORK D\\FieldFactor\\runtime\\python.exe -X utf8 -B test_коло11_ланцюг_тепла.py
"""
import datetime as dt
import json
import math
import pathlib
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

HERE = pathlib.Path(__file__).resolve().parent
SANDBOX = HERE.parent / "_робоча" / "програма_коло11"
REPO = pathlib.Path(r"C:\WORK D\FieldFactor")

# Якщо запущено з ВІДПОВІДЬ_11/ — беремо копію _робоча/програма_коло11/, інакше сам репозиторій
if SANDBOX.exists():
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    if str(SANDBOX) not in sys.path:
        sys.path.insert(0, str(SANDBOX))
else:
    if str(HERE.parent) not in sys.path:
        sys.path.insert(0, str(HERE.parent))

from app.core.лічильник_ядра import (  # noqa: E402
    вода as ВОД,
    збірка as ЗБ,
    звірка_фаз as ЗФ,
    погода as ПОГ,
    строк as СТР,
)


def _погода_синтет(дощ_літо=2.2, дощ_весна=2.0, зима=1.3, роки=range(2005, 2027), t_зсув=0.0):
    д = {}
    for р in роки:
        x = dt.date(р, 1, 1)
        while x.year == р:
            doy = x.timetuple().tm_yday
            t = round(9.5 + t_зсув - 13.0 * math.cos(2.0 * math.pi * (doy - 16) / 365.0), 2)
            if 6 <= x.month <= 8:
                сер = дощ_літо
            elif 4 <= x.month <= 5:
                сер = дощ_весна
            else:
                сер = зима
            p = 3.0 * сер if doy % 3 == 0 else 0.0
            et0 = round(max(0.3, 4.4 * max(0.12, (t + 4.5) / 26.5)), 2)
            д[x.isoformat()] = {
                "P": p, "дощ": p if t > 0 else 0.0, "T": t,
                "Tmax": round(t + 5.0, 2), "Tmin": round(t - 5.0, 2),
                "ET0": et0,
            }
            x += dt.timedelta(days=1)
    return д


def _крива_ndvi(фази, озима=False, зсув_спаду=0, хмари=None, буряни_до_сходів=False, ріпак_жовтий=False, крок=6):
    f = {k: (v if isinstance(v, dt.date) else dt.date.fromisoformat(str(v))) for k, v in фази.items()}
    d_sow, d_ini, d_cl, d_pk = f["сівба"], f["кінець_початкової"], f["змикання"], f["цвітіння"]
    d_sd = max(d_pk + dt.timedelta(days=4), f["початок_спаду"] + dt.timedelta(days=зсув_спаду))
    d_hd = max(d_sd + dt.timedelta(days=5), f["половина_спаду"] + dt.timedelta(days=зсув_спаду))
    d_mat = max(d_hd + dt.timedelta(days=8), f["стиглість"] + dt.timedelta(days=зсув_спаду))
    фон, пік = 0.20, 0.84
    ряд = {}
    if озима:
        д = d_sow
        while д <= dt.date(d_sow.year, 12, 1):
            age = (д - d_sow).days
            v = 0.22 if age < 14 else min(0.58, 0.26 + 0.01 * (age - 14))
            ряд[д.isoformat()] = round(v, 3)
            д += dt.timedelta(days=крок)
        д = dt.date(d_pk.year, 2, 20)
    else:
        д = d_sow
    кінець = d_mat + dt.timedelta(days=15)
    while д <= кінець:
        if хмари and хмари[0] <= д <= хмари[1]:
            д += dt.timedelta(days=крок)
            continue
        if озима:
            if д <= d_ini:
                v = 0.34
            elif д <= d_cl:
                v = 0.34 + (0.90 * пік - 0.34) * (д - d_ini).days / max(1, (d_cl - d_ini).days)
            elif д <= d_pk:
                v = 0.90 * пік + (пік - 0.90 * пік) * (д - d_cl).days / max(1, (d_pk - d_cl).days)
            elif д <= d_sd:
                v = пік - 0.10 * (пік - фон) * (д - d_pk).days / max(1, (d_sd - d_pk).days)
            elif д <= d_hd:
                v = (пік - 0.10 * (пік - фон)) - 0.40 * (пік - фон) * (д - d_sd).days / max(1, (d_hd - d_sd).days)
            elif д <= d_mat:
                v = (фон + 0.50 * (пік - фон)) - 0.40 * (пік - фон) * (д - d_hd).days / max(1, (d_mat - d_hd).days)
            else:
                v = 0.24
            if ріпак_жовтий and abs((д - d_pk).days) <= 10:
                v = min(v, 0.56)
        else:
            if буряни_до_сходів and д <= d_ini:
                v = 0.36
            elif д <= d_ini:
                v = 0.20 + 0.08 * (д - d_sow).days / max(1, (d_ini - d_sow).days)
            elif д <= d_cl:
                v = 0.31 + (0.90 * пік - 0.31) * (д - d_ini).days / max(1, (d_cl - d_ini).days)
            elif д <= d_pk:
                v = 0.90 * пік + (пік - 0.90 * пік) * (д - d_cl).days / max(1, (d_pk - d_cl).days)
            elif д <= d_sd:
                v = пік - 0.10 * (пік - фон) * (д - d_pk).days / max(1, (d_sd - d_pk).days)
            elif д <= d_hd:
                v = (пік - 0.10 * (пік - фон)) - 0.40 * (пік - фон) * (д - d_sd).days / max(1, (d_hd - d_sd).days)
            elif д <= d_mat:
                v = (фон + 0.50 * (пік - фон)) - 0.40 * (пік - фон) * (д - d_hd).days / max(1, (d_mat - d_hd).days)
            else:
                v = 0.23
        ряд[д.isoformat()] = round(v, 3)
        д += dt.timedelta(days=крок)
    return ряд


class П1_УзгодженняСтрокуІПогоди(unittest.TestCase):
    def test_строк_запас_ячменю_озимого_і_класи_норми(self):
        вік = СТР.кліматичне_вікно_озимих({}, культура="Ячмінь озимий")
        self.assertEqual(вік["вікно_сівби"], ("09-20", "09-25"))
        self.assertEqual(СТР.ЦІЛЬ_АКТИВНЕ_ТЕПЛО_ОСЕНІ["Ячмінь озимий"], ((400.0, 520.0), 8))
        # Межі класів 400 / 450 / 550 незмінні
        self.assertEqual(СТР.норма_висіву_пшениці(560)["діапазон_млн_фіз_га"], [2.2, 3.2])
        self.assertEqual(СТР.норма_висіву_пшениці(500)["діапазон_млн_фіз_га"], [3.5, 4.2])
        self.assertEqual(СТР.норма_висіву_пшениці(420)["діапазон_млн_фіз_га"], [4.0, 4.7])
        self.assertEqual(СТР.норма_висіву_пшениці(350)["діапазон_млн_фіз_га"], [4.5, 5.5])

    def test_погода_ряди_підтримує_опційні_Tmax_Tmin_без_зламу_старого_формату(self):
        self.assertIn("Tmax", ПОГ.РЯДИ)
        self.assertIn("Tmin", ПОГ.РЯДИ)
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "weather_daily_long.json"
            p.write_text(json.dumps({"точки": {"Т1": {
                "дати": ["2026-05-01"],
                "ряди": {"precipitation_sum (mm)": [2.5], "temperature_2m_mean (°C)": [15.0],
                         "et0_fao_evapotranspiration (mm)": [3.8]},
            }}}), encoding="utf-8")
            ряд = ПОГ.ряд_з_бази(tmp, "Т1")
            self.assertEqual(ряд["2026-05-01"]["T"], 15.0)
            self.assertIsNone(ряд["2026-05-01"]["Tmax"])
            self.assertIsNone(ряд["2026-05-01"]["Tmin"])


class П2_ЧотириНовіКультури(unittest.TestCase):
    def setUp(self):
        ВОД.скинути_кеш()
        self.д = _погода_синтет(роки=range(2005, 2027))

    def test_усі_5_записів_присутні_і_параметри_відповідають_карткам(self):
        п = ВОД.параметри()
        for назва in ("Ячмінь ярий", "Ячмінь озимий", "Горох посівний", "Гречка", "Просо"):
            self.assertIn(назва, п)
        self.assertEqual(п["Ячмінь ярий"]["база_тепла"], 4.4)
        self.assertEqual(п["Ячмінь ярий"]["kc"], [0.3, 1.15, 0.25])
        self.assertEqual(п["Горох посівний"]["база_тепла"], 4.4)
        self.assertEqual(п["Горох посівний"]["ky_сезонний"], 1.15)
        self.assertEqual(п["Горох посівний"]["p"], 0.45)
        self.assertEqual(п["Гречка"]["корені"], [0.6, 0.75, 0.9])
        self.assertTrue(п["Гречка"]["параметри_неповні"])
        self.assertEqual(п["Просо"]["kc"], [0.3, 1.0, 0.3])
        self.assertTrue(п["Просо"]["параметри_неповні"])
        self.assertTrue(п["Ячмінь озимий"]["параметри_неповні"])
        self.assertFalse(п["Ячмінь ярий"]["параметри_неповні"])
        self.assertFalse(п["Горох посівний"]["параметри_неповні"])
        # Культура без картки лишається чесно «немає знання»
        self.assertNotIn("Нут", п)
        self.assertTrue(ВОД.ряди(self.д, "Нут", 2026, 140.0)["стан"].startswith("немає знання"))

    def test_повний_ланцюг_і_тотожність_для_всіх_5_нових_записів(self):
        for культура, очік_неповні in (
            ("Ячмінь ярий", False),
            ("Ячмінь озимий", True),
            ("Горох посівний", False),
            ("Гречка", True),
            ("Просо", True),
        ):
            with self.subTest(культура):
                ф, пр = ВОД.звичайні_фази(self.д, культура, 2026)
                self.assertIsNotNone(ф, msg=f"{культура}: фази не склалися ({пр})")
                р = ВОД.ряди(self.д, культура, 2026, 140.0, роки_норми=range(2006, 2026))
                self.assertIsNotNone(р["Б"].get("w_рік"))
                self.assertGreaterEqual(р["Б"]["років_норми"], 18)
                self.assertEqual(bool(р.get("параметри_неповні")), очік_неповні)
                зб = ЗБ.зібрати_розбір(
                    f"T_{культура}", культура, 2026, 3.0, self.д,
                    зони=[{"площа_га": 50.0, "pH": 6.4, "pH_тип": "водний", "awc_мм_м": 140.0}],
                    роки_норми=range(2006, 2026),
                )
                self.assertEqual(зб["режим_погоди"], "фазна_модель")
                self.assertTrue(зб["наскрізна_тотожність"]["усі_зійшлись"])
                if очік_неповні:
                    self.assertTrue(зб["фазна_погода"].get("параметри_неповні"))
                    self.assertIn("ПАРАМЕТРИ НЕПОВНІ", зб["фазна_погода"]["позначка"])

    def test_озимий_ячмінь_раніший_за_озиму_пшеницю(self):
        ф_яч, _ = ВОД.звичайні_фази(self.д, "Ячмінь озимий", 2026)
        ф_пш, _ = ВОД.звичайні_фази(self.д, "Пшениця озима", 2026)
        self.assertLess(ф_яч["цвітіння"], ф_пш["цвітіння"] - dt.timedelta(days=7))
        self.assertLess(ф_яч["стиглість"], ф_пш["стиглість"] - dt.timedelta(days=7))

    def test_агрономічна_чутливість_просо_стійкіше_за_гречку_в_сухе_літо(self):
        д_сух = _погода_синтет(дощ_літо=0.5, дощ_весна=1.5, роки=range(2023, 2027))
        ф_гр, _ = ВОД.звичайні_фази(д_сух, "Гречка", 2026)
        ф_пр, _ = ВОД.звичайні_фази(д_сух, "Просо", 2026)
        б_гр = ВОД.баланс(д_сух, "Гречка", ф_гр, 140.0, 0.75)
        б_пр = ВОД.баланс(д_сух, "Просо", ф_пр, 140.0, 1.1)
        j_гр = ВОД.показники("Гречка", б_гр["r"], б_гр["частка_сезону"])[0]["добуток_jensen"]
        j_пр = ВОД.показники("Просо", б_пр["r"], б_пр["частка_сезону"])[0]["добуток_jensen"]
        self.assertGreater(j_пр, j_гр)


class П3_ЗвіркаФазЗNDVI(unittest.TestCase):
    def setUp(self):
        ВОД.скинути_кеш()
        self.д = _погода_синтет(роки=range(2015, 2027))
        self.ф_пш, _ = ВОД.звичайні_фази(self.д, "Пшениця озима", 2026)
        self.ф_кук, _ = ВОД.звичайні_фази(self.д, "Кукурудза на зерно", 2026)
        self.ф_ріп, _ = ВОД.звичайні_фази(self.д, "Ріпак озимий", 2026)

    def test_узгоджена_пшениця_без_хибної_тривоги(self):
        ndvi = _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=0, крок=6)
        зв = ЗФ.звірити_фази_з_ndvi(self.ф_пш, ndvi, "Пшениця озима", 2026)
        self.assertEqual(зв["загальний_стан"], "узгоджено")
        self.assertEqual(зв["фази_з_розбіжністю"], [])
        self.assertFalse(зв["тиха_заміна"])
        self.assertIsNotNone(зв.get("осінь_озимих"))

    def test_розбіжність_понад_поріг_дає_позначку_і_вилку_без_тихої_заміни(self):
        ndvi = _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=-17, крок=6)
        без = ВОД.ряди(self.д, "Пшениця озима", 2026, 140.0, роки_норми=range(2016, 2025))
        з = ВОД.ряди(self.д, "Пшениця озима", 2026, 140.0, роки_норми=range(2016, 2025), ряд_ndvi=ndvi)
        зв = з["звірка_фаз_ndvi"]
        self.assertEqual(зв["загальний_стан"], "розбіжність_фаз")
        self.assertIn("половина_спаду", зв["фази_з_розбіжністю"])
        self.assertFalse(зв["тиха_заміна"])
        # Тепловий центр НЕ перезаписано тихо
        self.assertEqual(з["Б"]["фази"], без["Б"]["фази"])
        self.assertEqual(з["Б"]["w_рік"], без["Б"]["w_рік"])
        # Позначка потрапила в ряди, і вилка фаз побудована
        self.assertTrue(any("розбіжність фази" in p for p in з["Б"]["позначки_пропусків"]))
        self.assertTrue(len(зв["фази_вилка_для_води"]) == 1)

    def test_звірка_по_4_зонах_ловить_міжзонний_зсув(self):
        ndvi_поле = _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=0, крок=6)
        зони = {
            "Зона_Пісок_1": _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=-15, крок=6),
            "Зона_Супісок_2": _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=-10, крок=6),
            "Зона_Суглинок_3": _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=0, крок=6),
            "Зона_Низина_4": _крива_ndvi(self.ф_пш, озима=True, зсув_спаду=2, крок=6),
        }
        зв = ЗФ.звірити_фази_з_ndvi(self.ф_пш, {"поле": ndvi_поле, "зони": зони}, "Пшениця озима", 2026)
        мз = зв["міжзонна_звірка"]
        self.assertEqual(мз["n_зон"], 4)
        self.assertTrue(мз["достатньо_зон_для_порядку_В10"])
        self.assertIn("половина_спаду", мз["фази_з_міжзонною_різницею"])
        self.assertGreaterEqual(мз["розмах_по_фазах"]["половина_спаду"]["розмах_діб"], 14)
        self.assertEqual(мз["розмах_по_фазах"]["половина_спаду"]["найраніша_зона"], "Зона_Пісок_1")

    def test_хмарна_прогалина_понад_25_діб_не_дає_хибної_розбіжності(self):
        хмари = (self.ф_пш["цвітіння"] - dt.timedelta(days=15), self.ф_пш["цвітіння"] + dt.timedelta(days=17))
        ndvi = _крива_ndvi(self.ф_пш, озима=True, хмари=хмари, крок=6)
        зв = ЗФ.звірити_фази_з_ndvi(self.ф_пш, ndvi, "Пшениця озима", 2026)
        self.assertEqual(зв["звірка_по_фазах"]["цвітіння"]["статус"], "хмарна_прогалина")
        self.assertNotIn("цвітіння", зв["фази_з_розбіжністю"])
        self.assertEqual(зв["загальний_стан"], "неповна_звірка_хмари")

    def test_кукурудза_буряни_до_сходів_і_правило_д3_сівба_плюс_30(self):
        ndvi = _крива_ndvi(self.ф_кук, озима=False, буряни_до_сходів=True, крок=6)
        зв = ЗФ.звірити_фази_з_ndvi(self.ф_кук, ndvi, "Кукурудза на зерно", 2026)
        кп = зв["фази_знімки"]["кінець_початкової"]
        self.assertIn("сівба_плюс_30", кп["спосіб"])
        self.assertTrue(кп.get("зелений_фон_до_сходів"))
        self.assertEqual(кп["дата"], (self.ф_кук["сівба"] + dt.timedelta(days=30)).isoformat())

    def test_ріпак_озимий_жовте_цвітіння_застереження_культури(self):
        ndvi = _крива_ndvi(self.ф_ріп, озима=True, ріпак_жовтий=True, крок=6)
        зв = ЗФ.звірити_фази_з_ndvi(self.ф_ріп, ndvi, "Ріпак озимий", 2026)
        self.assertEqual(зв["звірка_по_фазах"]["цвітіння"]["статус"], "застереження_культури")
        self.assertEqual(зв["загальний_стан"], "узгоджено")
        self.assertEqual(зв["фази_з_розбіжністю"], [])

    def test_відсів_хмарних_сцен_і_побудова_фаз_як_було(self):
        ndvi_raw = _крива_ndvi(self.ф_кук, озима=False, крок=6)
        # Перетворюємо у формат із чистотою і додаємо хмарні сміттєві дати
        ndvi_with_clouds = {k: {"ndvi": v, "чисто": 0.90} for k, v in ndvi_raw.items()}
        ndvi_with_clouds["2026-06-15"] = {"ndvi": 0.05, "чисто": 0.15}  # хмарна — має відсіятись
        ndvi_with_clouds["2026-07-01"] = {"ndvi": None, "чисто": 0.0}
        поб = ЗФ.побудувати_фази_як_було_з_ndvi(ndvi_with_clouds, "Кукурудза на зерно", 2026, self.ф_кук["сівба"])
        self.assertEqual(поб["стан"], "побудовано")
        self.assertGreaterEqual(поб["деталі"]["статистика_знімків"]["відкинуто_хмарних"], 2)
        for кл in ВОД.ПОВНІ_ФАЗИ:
            self.assertIn(кл, поб["фази"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
