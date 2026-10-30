# -*- coding: utf-8 -*-
"""Вкладка «Сезон поля» і деталь «Ротації» (DEC-104).

Перевіряється: добова погода сезону — з ряду погодної зони поля, лише у вікні сезону, порожнє не стає нулем; поле без
зони — стан із причиною; деталь ротації — звичний урожай як медіана ІНШИХ сезонів культури на полі (той самий, що
«Урожай проти звичного» картки), медіана господарства того року, чорний пар — не сезон, сезон без урожаю лишається.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import погода_поля as ПП  # noqa: E402
from app.core import погодні_зони as ПЗ  # noqa: E402
from app.core.напрями import api as А  # noqa: E402

ШАПКА = ("time,temperature_2m_max (°C),temperature_2m_min (°C),temperature_2m_mean (°C),precipitation_sum (mm),"
         "rain_sum (mm),snowfall_sum (cm),shortwave_radiation_sum (MJ/m²),et0_fao_evapotranspiration (mm),"
         "wind_speed_10m_max (km/h),relative_humidity_2m_mean (%),dew_point_2m_mean (°C),"
         "soil_moisture_0_to_7cm_mean (m³/m³),soil_temperature_0_to_7cm_mean (°C),vapour_pressure_deficit_max (kPa)")


class ДобоваПогода(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff_сезон_")
        тека = ПЗ.тека(self.корінь, "Г")
        os.makedirs(тека)
        with open(os.path.join(тека, ПЗ.МАНІФЕСТ), "w", encoding="utf-8") as ф:
            json.dump({"точки": [{"ід": "ПЗ_01", "назва": "Погодна зона 1", "поля": ["П1"]}]}, ф, ensure_ascii=False)
        with open(os.path.join(тека, "ПЗ_01.csv"), "w", encoding="utf-8") as ф:
            ф.write("latitude,longitude\n50,30\n\n" + ШАПКА + "\n"
                    "2023-05-01,13.5,7,10.4,0.0,0,0,20,3.5,10,70,5,0.33,12,1\n"
                    "2023-05-02,19.1,8,12.3,,0,0,21,4.1,10,70,5,0.32,12,1\n"
                    "2023-05-03,19.2,9,14.3,0.1,0,0,22,3.5,10,70,5,0.31,12,1\n")

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def test_вікно_сезону_й_порожнє_не_нуль(self):
        р = ПП.добова_сезону(self.корінь, "Г", "П1", "2023-05-02", "2023-05-03")
        self.assertEqual(р["зона"], "Погодна зона 1")
        self.assertEqual([д["дата"] for д in р["дні"]], ["2023-05-02", "2023-05-03"])
        self.assertIsNone(р["дні"][0]["опади"])
        self.assertEqual(р["дні"][1]["t_макс"], 19.2)
        self.assertEqual(р["дні"][1]["et0"], 3.5)

    def test_поле_без_зони(self):
        р = ПП.добова_сезону(self.корінь, "Г", "П2", "2023-05-01", "2023-05-03")
        self.assertEqual(р["стан"], "NO_WEATHER_ZONE")


class ДетальРотації(unittest.TestCase):
    def test_звичний_інші_сезони_і_медіана_господарства(self):
        послід = {2021: "Соя", 2022: "Соя", 2023: "Чорний пар", 2024: "Соя", 2025: "Кукурудза на зерно"}
        записи = [{"поле": "П1", "рік": "2021", "культура": "Соя", "ц_га": 40.0},
                  {"поле": "П1", "рік": "2022", "культура": "Соя", "ц_га": 25.0},
                  {"поле": "П1", "рік": "2024", "культура": "Соя", "ц_га": 30.0},
                  {"поле": "П2", "рік": "2022", "культура": "Соя", "ц_га": 35.0},
                  {"поле": "П3", "рік": "2022", "культура": "Соя", "ц_га": 31.0}]
        корінь = tempfile.mkdtemp(prefix="ff_ротація_")
        try:
            д = А._ротація_деталь(корінь, "Г", "П1", послід, записи, 15.0)
        finally:
            shutil.rmtree(корінь, ignore_errors=True)
        роки = {с["рік"]: с for с in д["сезони"]}
        self.assertNotIn(2023, роки)                              # чорний пар — перерва, не сезон
        self.assertEqual(роки[2022]["урожай_т_га"], 2.5)
        self.assertEqual(роки[2022]["звичний_т_га"], 3.5)         # медіана 2021 і 2024, без самого 2022
        self.assertEqual(роки[2022]["медіана_господарства_т_га"], 3.1)
        self.assertIsNone(роки[2025]["урожай_т_га"])              # сезон без урожаю лишається в смузі
        self.assertEqual(д["межа_відс"], 15.0)


if __name__ == "__main__":
    unittest.main()
