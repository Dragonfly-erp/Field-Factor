# -*- coding: utf-8 -*-
"""Нове господарство від картотеки до погоди сезону (план робочого фактора, D).

Синтетика: два поля — одне з контуром, одне з координатами; історія з
посівом і збиранням; метеоточки заводяться з центрів полів (джерело
підмінене, без мережі); «Перерахувати» будує реєстр полів з картотеки і
погоду сезону від дати посіву. ID поля однаковий у картотеці й базі.
"""
import datetime
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import history, погода_прийом as ПП, перерахунок_ланцюг as Л, реєстр_полів as РП  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

Ш0, Д0 = 49.5, 30.5  # синтетична місцевість, не прив'язана до жодного господарства


def фальшиве_джерело(url):
    шапка = "time," + ",".join("%s (x)" % з for з in ПП.ЗМІННІ)
    шапка = (шапка.replace("temperature_2m_mean (x)", "temperature_2m_mean (°C)")
             .replace("temperature_2m_max (x)", "temperature_2m_max (°C)")
             .replace("temperature_2m_min (x)", "temperature_2m_min (°C)")
             .replace("precipitation_sum (x)", "precipitation_sum (mm)")
             .replace("shortwave_radiation_sum (x)", "shortwave_radiation_sum (MJ/m²)")
             .replace("et0_fao_evapotranspiration (x)", "et0_fao_evapotranspiration (mm)")
             .replace("soil_moisture_0_to_7cm_mean (x)", "soil_moisture_0_to_7cm_mean (m³/m³)")
             .replace("soil_temperature_0_to_7cm_mean (x)", "soil_temperature_0_to_7cm_mean (°C)")
             .replace("vapour_pressure_deficit_max (x)", "vapour_pressure_deficit_max (kPa)"))
    рядки = ["latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation",
             "%s,%s,180.0,10800,Europe/Kyiv,GMT+3" % (Ш0, Д0), "", шапка]
    д = datetime.date(2024, 3, 1)
    while д <= datetime.date(2024, 10, 31):
        рядки.append(д.isoformat() + "," + ",".join(["20.0"] * 3 + ["1.00"] * 11))
        д += datetime.timedelta(days=1)
    return "\n".join(рядки) + "\n"


class НовеГосподарство(unittest.TestCase):
    def setUp(self):
        import geopandas as gpd
        from shapely.geometry import box
        self.к = tempfile.mkdtemp(prefix="ff_нове_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Нове")
        self.п1 = self.карт.завести_поле(self.г, "Поле з контуром")
        self.п2 = self.карт.завести_поле(self.г, "Поле з координатами")
        контур = os.path.join(self.к, "контур.gpkg")
        gpd.GeoDataFrame({"n": [1]}, geometry=[box(Д0, Ш0, Д0 + 0.01, Ш0 + 0.01)], crs=4326).to_file(контур, driver="GPKG")
        тека = os.path.join(self.карт.тека_поля(self.г, self.п1), "шари")
        os.makedirs(тека, exist_ok=True)
        shutil.copy(контур, os.path.join(тека, "контур.gpkg"))
        self.карт.додати_шар(self.г, self.п1, "контур", "Контур поля", "контур", "контур.gpkg")
        self.карт.оновити_поле(self.г, self.п2, {"координати": "%s, %s" % (Ш0 + 0.02, Д0 + 0.02), "площа_заявлена_га": 40})
        for поле in (self.п1, self.п2):
            history.записати(self.карт.тека_поля(self.г, поле), "загальне", "2024",
                             {"культура": "Соя", "посів": "2024-04-25", "збирання": "2024-09-20", "урожай_т_га": 2.8})

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_реєстр_з_картотеки(self):
        рядки = {р["field_id"]: р for р in РП.рядки(self.карт, self.г)}
        self.assertEqual(set(рядки), {self.п1, self.п2}, "ID поля — ключ картотеки")
        self.assertEqual(рядки[self.п1]["джерело_координат"], "контур поля")
        self.assertEqual(рядки[self.п1]["має_контур"], "так")
        self.assertEqual(рядки[self.п2]["джерело_координат"], "координати картотеки")
        self.assertEqual(рядки[self.п2]["площа_га"], 40)
        self.assertEqual(рядки[self.п1]["має_операції"], "так")
        self.assertIsNone(рядки[self.п1]["метеоточка_id"], "без ряду метеоточку не вгадуємо")

    def test_від_картотеки_до_погоди_сезону(self):
        центри = [(р["field_id"], р["центроїд_lat"], р["центроїд_lon"]) for р in РП.рядки(self.карт, self.г)]
        заведено = ПП.завести_точки(os.path.join(self.к, self.г, "_прийом_погоди"), центри, "2024-03-01",
                                     "2024-10-31", завантажити=фальшиве_джерело)
        self.assertEqual([т["стан"] for т in заведено], ["заведено"], "два близькі поля — одна точка")
        база = Л.база(self.к, self.г)
        self.assertEqual(база["state"], "BUILT_FOR_NEW_FARM", база)
        власна = os.path.join(self.к, self.г, "_АІК_база", "проміжне")
        with open(os.path.join(власна, "fields_all.json"), encoding="utf-8") as ф:
            реєстр = json.load(ф)
        # Правило 3 км (К5): обидва поля — в одній точці зі сталим ідентифікатором з координат.
        точка = заведено[0]["точка"]
        self.assertTrue(точка.startswith("МТ_"), точка)
        self.assertTrue(all(р["метеоточка_id"] == точка for р in реєстр))
        self.assertTrue(all(р["відстань_до_метеоточки_км"] <= 3 for р in реєстр))
        маніфест = ПП.маніфест(os.path.join(self.к, self.г, "_прийом_погоди"))
        self.assertEqual(sorted(маніфест["точки"][0]["поля"]), sorted(р["field_id"] for р in реєстр))
        параметри = os.path.join(self.к, "_АІК_звіт", "pipeline", "params")
        os.makedirs(параметри)
        with open(os.path.join(параметри, "культури_погода.json"), "w", encoding="utf-8") as ф:
            json.dump({"культури": [{"назва": "Соя", "gdd_база_C": 10}]}, ф)
        погода = Л.погода(self.к, self.г)
        self.assertEqual(погода["state"], "UPDATED", погода)
        with open(os.path.join(власна, "weather_season.json"), encoding="utf-8") as ф:
            сезони = json.load(ф)
        self.assertEqual(len(сезони), 2)
        self.assertEqual(сезони[0]["джерело_вікна"], "факт")
        self.assertEqual(сезони[0]["дата_посіву"], "2024-04-25")
        self.assertGreater(сезони[0]["сума_активних_температур_вище_10"], 0)
        # Другий «Перерахувати» — реєстр з картотеки оновлюється, погода без змін.
        self.assertEqual(Л.база(self.к, self.г)["state"], "REBUILT_FROM_HISTORY")
        self.assertEqual(Л.погода(self.к, self.г)["state"], "UNCHANGED")

    def test_онбординг_до_розрахованого_екрана_03(self):
        """Перевірка D: нове господарство отримує розраховану когорту екрана 03."""
        from app.core import онбординг
        from app.core.напрями import api as A
        центри = [(р["field_id"], р["центроїд_lat"], р["центроїд_lon"]) for р in РП.рядки(self.карт, self.г)]
        ПП.завести_точки(os.path.join(self.к, self.г, "_прийом_погоди"), центри, "2024-03-01", "2024-10-31",
                         завантажити=фальшиве_джерело)
        self.assertTrue(онбординг.стан(self.карт, self.г)["можна_зібрати"])
        онбординг.увімкнути_звіт(self.к, self.г)
        self.assertEqual(Л.база(self.к, self.г)["state"], "BUILT_FOR_NEW_FARM")
        стан, вантаж = A.когорта(self.к, self.г, оновити=True)
        self.assertEqual(стан, "EVALUATED")
        self.assertEqual(set(вантаж["fields"]), {self.п1, self.п2})
        сезон = вантаж["fields"][self.п1]["seasons"][0]
        self.assertEqual((сезон["season"], сезон["crop"]), (2024, "Соя"))
        self.assertTrue(any(н.get("direction_key") == "hybrid" for н in сезон["directions"]))


if __name__ == "__main__":
    unittest.main()
