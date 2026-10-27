# -*- coding: utf-8 -*-
"""Погода сезонів поля з ряду погодної зони (ERA5-Land) — для господарств без бази пілота: поле бере
свою зону з маніфесту, а не назване — найближчу клітинку; медіана — за повні сезони; без урожаю
показуються останні повні сезони й поточний; зон немає — чесна причина, а не нулі."""
import datetime
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import погода_поля as П, погодні_зони as ПЗ  # noqa: E402


def _ряд(шлях, роки, опади):
    рядки = ["latitude,longitude,elevation", "50.9,30.1,120", "",
             "time,temperature_2m_mean (°C),precipitation_sum (mm),shortwave_radiation_sum (MJ/m²)"]
    for рік in роки:
        д = datetime.date(рік, 1, 1)
        while д.year == рік:
            рядки.append("{},{},{},{}".format(д.isoformat(), 15.0, опади(рік), 18.0))
            д += datetime.timedelta(days=1)
    with open(шлях, "w", encoding="utf-8") as ф:
        ф.write("\n".join(рядки))


class ПогодаПоляЗЗони(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_погода_")
        тека = ПЗ.тека(self.к, "Обрій")
        os.makedirs(тека)
        _ряд(os.path.join(тека, "ПЗ_01.csv"), range(2000, 2016), lambda р: 2.0 if р != 2015 else 1.0)
        _ряд(os.path.join(тека, "ПЗ_02.csv"), range(2000, 2016), lambda р: 3.0)
        with open(os.path.join(тека, ПЗ.МАНІФЕСТ), "w", encoding="utf-8") as ф:
            json.dump({"точки": [{"ід": "ПЗ_01", "назва": "Погодна зона 1", "клітинка": [50.9, 30.1], "поля": ["А"]},
                                 {"ід": "ПЗ_02", "назва": "Погодна зона 2", "клітинка": [51.5, 31.0], "поля": []}]}, ф)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_поле_бере_свою_зону(self):
        в = П.контекст_зони(self.к, "Обрій", "А", років=5)
        self.assertEqual(в["стан"], "OK")
        self.assertEqual(в["зона"], "Погодна зона 1")
        self.assertEqual([р["рік"] for р in в["роки"]], [2011, 2012, 2013, 2014, 2015])
        self.assertEqual(в["років_у_медіані"], 16)
        self.assertAlmostEqual(в["медіани"]["опади"]["сезон"], 2.0 * 183, places=1)       # квітень–вересень: 183 доби
        self.assertAlmostEqual(в["роки"][-1]["опади"]["сезон"], 183.0, places=1)
        self.assertAlmostEqual(в["медіани"]["тепло_10"]["сезон"], 5.0 * 183, places=1)

    def test_не_назване_поле_бере_найближчу_клітинку(self):
        в = П.контекст_зони(self.к, "Обрій", "Б", центр=(51.4, 30.9))
        self.assertEqual(в["зона"], "Погодна зона 2")

    def test_без_зон_причина(self):
        в = П.контекст_зони(self.к, "Немає", "А")
        self.assertEqual(в["стан"], "NO_WEATHER_ZONE")
        self.assertTrue(в["чому"])


if __name__ == "__main__":
    unittest.main()
