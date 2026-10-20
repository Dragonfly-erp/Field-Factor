# -*- coding: utf-8 -*-
"""Погода в програмі (план робочого фактора, B4) на синтетичних даних.

Нульова різниця з приватним кроком 5 перевіряється на справжніх даних
окремо (`погода_нульова_різниця.py`); тут — поведінка: вікно сезону,
медіана дати посіву, дописування нових діб без мережі.
"""
import datetime
import io
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import погода_прийом as ПП  # noqa: E402

КОЛОНКИ = ["time", "temperature_2m_max (°C)", "temperature_2m_min (°C)", "temperature_2m_mean (°C)",
           "precipitation_sum (mm)", "shortwave_radiation_sum (MJ/m²)", "et0_fao_evapotranspiration (mm)",
           "soil_moisture_0_to_7cm_mean (m³/m³)", "soil_temperature_0_to_7cm_mean (°C)",
           "vapour_pressure_deficit_max (kPa)"]


def _csv(доби, з=datetime.date(2024, 3, 1)):
    рядки = ["latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation",
             "50.0,30.0,200.0,10800,Europe/Kyiv,GMT+3", "", ",".join(КОЛОНКИ)]
    for і in range(доби):
        д = з + datetime.timedelta(days=і)
        рядки.append("%s,25.0,10.0,15.0,2.00,15.00,3.00,0.300,14.0,1.00" % д.isoformat())
    return "\n".join(рядки) + "\n"


class Погода(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff_погода_")
        with io.open(os.path.join(self.тека, "AIK_WX-01.csv"), "w", encoding="utf-8", newline="") as ф:
            ф.write(_csv(200))
        self.параметри = tempfile.mkdtemp(prefix="ff_параметри_")
        with io.open(os.path.join(self.параметри, "культури_погода.json"), "w", encoding="utf-8") as ф:
            json.dump({"культури": [{"назва": "Соя", "gdd_база_C": 10}]}, ф)
        self.база = {
            "fields_all": [{"field_id": "П1", "метеоточка_id": "AIK_WX-01"}],
            "agronomy": [{"field_id": "П1", "рік": 2024, "культура": "Соя", "дата_посіву": "2024-04-20"}],
            "yields_all": [{"field_id": "П1", "рік": 2024, "культура": "Соя", "дата_збирання": "2024-04-30"},
                           {"field_id": "П1", "рік": 2023, "культура": "Соя", "дата_збирання": None}],
        }

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)
        shutil.rmtree(self.параметри, ignore_errors=True)

    def test_вікно_від_посіву_до_збирання(self):
        т = ПП.обчислити(self.тека, self.база, КОРІНЬ_ПРОДУКТУ, self.параметри)
        с = т["weather_season"][0]
        self.assertEqual(с["джерело_вікна"], "факт")
        self.assertEqual(с["діб_у_вікні"], 11)
        self.assertEqual(с["опади_сума_мм"], 22.0)
        self.assertEqual(с["сума_активних_температур_вище_10"], 165.0)
        self.assertEqual(len(т["weather_daily"]), 200)

    def test_без_дати_посіву_медіана_культури(self):
        т = ПП.обчислити(self.тека, self.база, КОРІНЬ_ПРОДУКТУ, self.параметри)
        р = [р for р in т["weather_season_all"] if р["рік"] == 2023][0]
        self.assertEqual(р["джерело_вікна"], "медіана по культурі")
        self.assertEqual(р["чому_підозріле"], "немає дати збирання")

    def test_тека_мусить_покривати_всі_точки(self):
        корінь = tempfile.mkdtemp()
        try:
            os.makedirs(os.path.join(корінь, "Г", "_прийом_погоди"))
            shutil.copy(os.path.join(self.тека, "AIK_WX-01.csv"), os.path.join(корінь, "Г", "_прийом_погоди"))
            self.assertIsNotNone(ПП.тека_погоди(корінь, "Г", self.база["fields_all"]))
            реєстр = self.база["fields_all"] + [{"field_id": "П2", "метеоточка_id": "AIK_WX-02"}]
            self.assertIsNone(ПП.тека_погоди(корінь, "Г", реєстр))
        finally:
            shutil.rmtree(корінь, ignore_errors=True)

    def test_оновлення_дописує_лише_нові_готові_доби(self):
        останнє = ПП.стан_ряду(self.тека)[0]["по"]
        запити = []

        def завантажити(url):
            запити.append(url)
            рядки = _csv(5, datetime.date.fromisoformat(останнє) - datetime.timedelta(days=1)).rstrip("\n")
            # Остання доба — реаналіз ще не готовий: порожня середня температура.
            return рядки + "\n2099-01-01,,,,,,,,,\n"

        підсумок = ПП.оновити(self.тека, "2099-01-01", завантажити=завантажити)
        self.assertEqual(підсумок[0]["додано"], 3)
        self.assertIn("start_date=", запити[0])
        стан = ПП.стан_ряду(self.тека)[0]
        self.assertEqual(стан["діб"], 203)
        self.assertNotEqual(стан["по"], "2099-01-01")

    def test_чужі_змінні_не_дописуються(self):
        def завантажити(url):
            return "a\nb\n\ntime,інше\n2030-01-01,1\n"
        підсумок = ПП.оновити(self.тека, "2099-01-01", завантажити=завантажити)
        self.assertEqual(підсумок[0]["додано"], 0)
        self.assertIn("помилка", підсумок[0])


if __name__ == "__main__":
    unittest.main()
