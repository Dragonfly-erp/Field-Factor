# -*- coding: utf-8 -*-
"""Погода й урожай поля по роках (рівень 1): тепло з базами 0/6/10 °C, опади, радіація, медіана (Е7)."""
import datetime as dt
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import погода_поля as П  # noqa: E402


def _база(тека, до=dt.date(2022, 4, 30)):
    дати, опади, темп, рад = [], [], [], []
    д = dt.date(2019, 1, 1)
    while д <= до:
        дати.append(д.isoformat())
        опади.append(1.0)
        темп.append(15.0 if д.year != 2021 else 17.0)
        рад.append(20.0)
        д += dt.timedelta(days=1)
    файли = {
        "weather_daily_long": {"точки": {"Т1": {"дати": дати, "ряди": {
            "precipitation_sum (mm)": опади, "temperature_2m_mean (°C)": темп,
            "shortwave_radiation_sum (MJ/m²)": рад}}}, "джерело": {}},
        "weather_season_all": [{"field_id": "П1", "рік": р, "метеоточка_id": "Т1"} for р in (2019, 2020, 2021)],
        "index": [{"field_id": "П1", "рік": 2020, "культура": "Соя", "індекс": 1.08},
                  {"field_id": "П1", "рік": 2021, "культура": "Пшениця озима", "індекс": 0.93}],
        "yields_all": [{"field_id": "П1", "рік": р, "культура": "Соя", "врожайність_ц_га": 30.0} for р in (2020, 2021)],
    }
    for імʼя, дані in файли.items():
        with open(os.path.join(тека, імʼя + ".json"), "w", encoding="utf-8") as ф:
            json.dump(дані, ф, ensure_ascii=False)


class ПогодаПоля(unittest.TestCase):
    def setUp(self):
        self.тека = tempfile.mkdtemp(prefix="ff-погода-")
        _база(self.тека)

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)

    def test_тепло_опади_радіація_й_медіана(self):
        к = П.контекст(self.тека, "П1")
        self.assertEqual(к["стан"], "OK")
        рік = {р["рік"]: р for р in к["роки"]}
        днів = 183                                   # квітень–вересень
        self.assertAlmostEqual(рік[2020]["опади"]["сезон"], днів * 1.0)
        self.assertAlmostEqual(рік[2020]["тепло_10"]["сезон"], днів * 5.0)
        self.assertAlmostEqual(рік[2020]["тепло_6"]["сезон"], днів * 9.0)
        self.assertAlmostEqual(рік[2020]["тепло_0"]["сезон"], днів * 15.0)
        self.assertAlmostEqual(рік[2021]["тепло_10"]["сезон"], днів * 7.0)
        self.assertAlmostEqual(рік[2020]["радіація"]["сезон"], днів * 20.0)
        self.assertEqual(рік[2020]["тепло_10"]["по_місяцях"][0], 30 * 5.0)       # квітень
        self.assertEqual(к["років_у_медіані"], 3)                                 # 2019–2021 повні
        self.assertAlmostEqual(к["медіани"]["тепло_10"]["сезон"], днів * 5.0)

    def test_урожай_по_роках_і_неповний_рік(self):
        к = П.контекст(self.тека, "П1")
        рік = {р["рік"]: р for р in к["роки"]}
        self.assertEqual(рік[2020]["урожай_відносний"], 108)
        self.assertEqual(рік[2021]["культура"], "Пшениця озима")
        self.assertEqual(рік[2020]["стан_урожаю"], "зібрано")
        self.assertTrue(рік[2020]["погода_повна"])

    def test_без_ряду_чи_точки_причина_а_не_нуль(self):
        self.assertEqual(П.контекст(self.тека, "НЕМАЄ")["стан"], "NO_WEATHER_POINT")
        os.remove(os.path.join(self.тека, "weather_daily_long.json"))
        self.assertEqual(П.контекст(self.тека, "П1")["стан"], "NO_DAILY_WEATHER")


if __name__ == "__main__":
    unittest.main()
