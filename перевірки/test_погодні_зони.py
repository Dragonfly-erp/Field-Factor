# -*- coding: utf-8 -*-
"""Погодні зони Copernicus ERA5-Land (план «стиль A», К5).

Синтетика, без мережі:
- погодинний ряд → добовий: київська доба, розкладання накопичених опадів і
  радіації, одиниці, лише повні доби;
- ET₀ FAO-56 на прикладі 18 з FAO-56 (≈ 3,9 мм);
- зони: поля в одній клітинці 0,1° — одна зона; номери сталі між оновленнями;
  без полів — зона за місцем господарства;
- завантаження зони (джерело підмінене) → CSV у вигляді Open-Meteo + маніфест,
  поле отримує свою зону, координати назовні не віддаються.
"""
import datetime
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import copernicus as CP, погодні_зони as ПЗ, погода_прийом as ПП, реєстр_полів as РП  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

Ш0, Д0 = 49.51, 30.53  # синтетична місцевість, не прив'язана до жодного господарства


def погодинний_csv(з_години, по_годину):
    """CSV як у Copernicus: опади й радіація НАКОПИЧУЮТЬСЯ від 00 UTC (година 00 — підсумок доби)."""
    рядки = ["valid_time,t2m,d2m,u10,v10,tp,sf,ssrd,sp,stl1,swvl1,latitude,longitude"]
    ч = з_години
    while ч <= по_годину:
        година = ч.hour or 24
        рядки.append("%s,293.15,283.15,3.0,4.0,%.6f,0.0,%.1f,98000.0,291.15,0.300,%s,%s" % (
            ч.strftime("%Y-%m-%d %H:%M:%S"), година * 0.0001, година * 1e6, Ш0, Д0))
        ч += datetime.timedelta(hours=1)
    return ("\n".join(рядки) + "\n").encode("utf-8")


def фальшивий_copernicus(ш, д, з_дати, по_дату):
    з = datetime.datetime.fromisoformat(з_дати).replace(tzinfo=datetime.timezone.utc)
    по = datetime.datetime.fromisoformat(по_дату).replace(tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=23)
    return погодинний_csv(з, по)


class ПогодинніВДобові(unittest.TestCase):
    def test_доба_й_одиниці(self):
        utc = datetime.timezone.utc
        ряд = CP.читати_погодинний(погодинний_csv(datetime.datetime(2024, 6, 9, 0, tzinfo=utc),
                                                  datetime.datetime(2024, 6, 12, 0, tzinfo=utc)))
        доби = CP.добовий_ряд(ряд, Ш0)
        # Київська доба 9.06 почалась о 21:00 UTC 8.06 — її ряд неповний, як і 12.06.
        self.assertEqual([д[0] for д in доби], ["2024-06-10", "2024-06-11"])
        р = dict(zip(CP.КОЛОНКИ, доби[0]))
        self.assertEqual(р["temperature_2m_max (°C)"], "20.0")
        self.assertEqual(р["dew_point_2m_mean (°C)"], "10.0")
        self.assertEqual(р["precipitation_sum (mm)"], "2.40", "накопичення розкладено по годинах: 24 × 0,1 мм")
        self.assertEqual(р["snowfall_sum (cm)"], "0.00")
        self.assertEqual(р["shortwave_radiation_sum (MJ/m²)"], "24.00")
        self.assertEqual(р["wind_speed_10m_max (km/h)"], "18.0", "модуль з u=3, v=4 → 5 м/с")
        self.assertEqual(р["relative_humidity_2m_mean (%)"], "53")
        self.assertEqual(р["soil_temperature_0_to_7cm_mean (°C)"], "18.0")
        self.assertEqual(len(доби[0]), len(CP.КОЛОНКИ))

    def test_архів_з_окремими_файлами(self):
        """Copernicus віддає ZIP: окремий CSV на групу змінних; файли зводяться за часом."""
        import io
        import zipfile
        шапка_т = "valid_time,d2m,t2m,latitude,longitude\n"
        шапка_в = "valid_time,u10,v10,latitude,longitude\n"
        буфер = io.BytesIO()
        with zipfile.ZipFile(буфер, "w") as з:
            з.writestr("a-2m-temperature.csv", шапка_т + "2024-06-09 01:00:00,283.15,293.15,49.5,30.5\n")
            з.writestr("b-wind.csv", шапка_в + "2024-06-09 01:00:00,3.0,4.0,49.5,30.5\n")
        ряд = CP.читати_погодинний(буфер.getvalue())
        self.assertEqual(len(ряд), 1)
        self.assertEqual(ряд[0][1], {"d2m": 283.15, "t2m": 293.15, "u10": 3.0, "v10": 4.0})

    def test_et0_приклад_fao(self):
        # FAO-56, приклад 18: Брюссель, 6 липня, 50°48' пн. ш., 100 м.
        # ea = 1,409 кПа ↔ точка роси ≈ 12,0 °C; тиск — з висоти 100 м (100,1 кПа).
        et0 = CP.et0_fao56(21.5, 12.3, None, 2.078, 22.07, 50.8, 100, 187, tdew=12.0, p_кпа=100.1)
        self.assertAlmostEqual(et0, 3.9, delta=0.1)

    def test_висота_з_тиску(self):
        self.assertAlmostEqual(CP.висота_з_тиску(101.3), 0.0, places=3)
        self.assertAlmostEqual(CP.висота_з_тиску(100.1), 100, delta=3)


class Зони(unittest.TestCase):
    def test_поля_в_клітинці_одна_зона(self):
        зони = ПЗ.скласти([("А", Ш0, Д0), ("Б", Ш0 + 0.02, Д0 + 0.01), ("В", Ш0 + 0.3, Д0)])
        self.assertEqual([з["назва"] for з in зони], ["Погодна зона 1", "Погодна зона 2"])
        self.assertEqual(зони[0]["поля"], ["А", "Б"], "більша зона нумерується першою")
        self.assertEqual(зони[1]["поля"], ["В"])

    def test_номери_сталі(self):
        перші = ПЗ.скласти([("В", Ш0 + 0.3, Д0)])
        далі = ПЗ.скласти([("А", Ш0, Д0), ("Б", Ш0 + 0.02, Д0), ("В", Ш0 + 0.3, Д0)], попередній={"точки": перші})
        за_полем = {п: з["номер"] for з in далі for п in з["поля"]}
        self.assertEqual(за_полем["В"], 1, "наявна зона тримає свій номер")
        self.assertEqual(за_полем["А"], 2)

    def test_без_полів_зона_за_місцем(self):
        зони = ПЗ.скласти([("А", None, None)], місце={"lat": Ш0, "lon": Д0})
        self.assertEqual(len(зони), 1)
        self.assertEqual(зони[0]["поля"], [])
        self.assertIn("місце господарства", зони[0]["правило"])
        self.assertEqual(ПЗ.скласти([("А", None, None)]), [], "ні полів з місцем, ні місця — зон немає")


class Завантаження(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_зони_")
        self.карт = Картотека(self.к)
        self.г = self.карт.завести_господарство("Нове")
        self.п1 = self.карт.завести_поле(self.г, "Перше")
        self.п2 = self.карт.завести_поле(self.г, "Друге")
        self.карт.оновити_поле(self.г, self.п1, {"координати": "%s, %s" % (Ш0, Д0)})
        self.карт.оновити_поле(self.г, self.п2, {"координати": "%s, %s" % (Ш0 + 0.01, Д0 + 0.01)})

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_зона_заведена_й_дотягнута(self):
        підсумок = ПЗ.оновити(self.карт, self.г, по_дату="2024-06-20", завантажити=фальшивий_copernicus,
                              початок="2024-06-01")
        self.assertEqual(підсумок["зон"], 1)
        self.assertEqual(підсумок["зони"][0]["стан"], "заведено")
        тека = ПЗ.тека(self.к, self.г)
        файли = [ім for ім in os.listdir(тека) if ім.endswith(".csv")]
        self.assertEqual(len(файли), 1)
        self.assertTrue(файли[0].startswith("ПЗ_"))
        # Той самий читач, що й для рядів Open-Meteo.
        колонки, добове, _ = ПП.добовий_ряд(тека)
        self.assertEqual(колонки, list(CP.КОЛОНКИ))
        ряд = добове[файли[0][:-4]]
        self.assertEqual(min(ряд), "2024-06-01")
        self.assertEqual(max(ряд), "2024-06-20")
        # Поле отримує свою зону; назовні — номер і назва, без координат.
        зона = ПЗ.зона_поля(self.к, self.г, self.п1)
        self.assertEqual(зона["назва"], "Погодна зона 1")
        self.assertNotIn("клітинка", зона)
        стан = ПЗ.стан(self.к, self.г)
        self.assertEqual(стан[0]["полів"], 2)
        self.assertNotIn("клітинка", стан[0])
        реєстр = {р["field_id"]: р for р in РП.рядки(self.карт, self.г, тека)}
        self.assertEqual(реєстр[self.п1]["метеоточка_id"], файли[0][:-4])
        # Друге оновлення дописує лише нові доби.
        далі = ПЗ.оновити(self.карт, self.г, по_дату="2024-06-25", завантажити=фальшивий_copernicus,
                           початок="2024-06-01")
        self.assertEqual((далі["зони"][0]["стан"], далі["зони"][0]["діб"]), ("дотягнуто", 5))
        self.assertEqual(ПЗ.оновити(self.карт, self.г, по_дату="2024-06-25",
                                    завантажити=фальшивий_copernicus)["зони"][0]["стан"], "актуальна")

    def test_перерахунок_бере_зону(self):
        import json
        from app.core import history, перерахунок_ланцюг as Л
        for поле in (self.п1, self.п2):
            history.записати(self.карт.тека_поля(self.г, поле), "загальне", "2024",
                             {"культура": "Соя", "посів": "2024-06-02", "збирання": "2024-06-18", "урожай_т_га": 2.8})
        ПЗ.оновити(self.карт, self.г, по_дату="2024-06-20", завантажити=фальшивий_copernicus, початок="2024-06-01")
        self.assertEqual(Л.база(self.к, self.г)["state"], "BUILT_FOR_NEW_FARM")
        параметри = os.path.join(self.к, "_АІК_звіт", "pipeline", "params")
        os.makedirs(параметри)
        with open(os.path.join(параметри, "культури_погода.json"), "w", encoding="utf-8") as ф:
            json.dump({"культури": [{"назва": "Соя", "gdd_база_C": 10}]}, ф)
        погода = Л.погода(self.к, self.г)
        self.assertEqual(погода["state"], "UPDATED", погода)
        # Ряд коротший за 1991–2020: норма не будується, і це сказано, а погода сезону є.
        self.assertTrue(str(погода["norm"]).startswith("NORM_GATE_FAILED"), погода)
        with open(os.path.join(self.к, self.г, "_АІК_база", "проміжне", "fields_all.json"), encoding="utf-8") as ф:
            self.assertTrue(all(р["метеоточка_id"].startswith("ПЗ_") for р in json.load(ф)))

    def test_готова_база_переходить_на_зони(self):
        """База зі старими метеоточками (як у пілота): поле бере свою зону, відстань — до центру клітинки."""
        import json
        from app.core import погода_прийом as ПП_, перерахунок_ланцюг as Л
        тека_бази = os.path.join(self.к, self.г, "_АІК_база", "проміжне")
        os.makedirs(тека_бази)
        стара = [{"field_id": к, "центроїд_lat": ш, "центроїд_lon": д, "метеоточка_id": "СТАРА-01",
                  "відстань_до_метеоточки_км": 9.9} for к, ш, д in ((self.п1, Ш0, Д0), (self.п2, Ш0 + 0.01, Д0 + 0.01))]
        with open(os.path.join(тека_бази, "fields_all.json"), "w", encoding="utf-8") as ф:
            json.dump(стара, ф)
        ПЗ.оновити(self.карт, self.г, по_дату="2024-06-05", завантажити=фальшивий_copernicus, початок="2024-06-01")
        база_ = {"fields_all": стара}
        self.assertTrue(Л._зони_в_реєстр(self.к, self.г, тека_бази, база_))
        with open(os.path.join(тека_бази, "fields_all.json"), encoding="utf-8") as ф:
            нова = json.load(ф)
        self.assertTrue(all(р["метеоточка_id"].startswith("ПЗ_") for р in нова))
        self.assertTrue(all(р["відстань_до_метеоточки_км"] < 8 for р in нова))
        with open(os.path.join(тека_бази, "метеоточки.json"), encoding="utf-8") as ф:
            точки = json.load(ф)
        self.assertEqual(set(точки), {нова[0]["метеоточка_id"]})
        self.assertEqual(ПП_.тека_погоди(self.к, self.г, нова), ПЗ.тека(self.к, self.г))
        self.assertFalse(Л._зони_в_реєстр(self.к, self.г, тека_бази, {"fields_all": нова}), "вдруге — без змін")

    def test_збій_джерела_видно(self):
        def збій(*_):
            raise CP.ЗбійCopernicus("Ліцензію набору ERA5-Land time-series не прийнято на сайті Copernicus")
        підсумок = ПЗ.оновити(self.карт, self.г, по_дату="2024-06-20", завантажити=збій, початок="2024-06-01")
        self.assertEqual(підсумок["зони"][0]["стан"], "помилка")
        self.assertIn("Ліцензію", підсумок["зони"][0]["чому"])


if __name__ == "__main__":
    unittest.main()
