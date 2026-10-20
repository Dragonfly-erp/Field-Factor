# -*- coding: utf-8 -*-
"""«Чого бракує» (план робочого фактора, C4): черга записів з оцінок.

Не рахує: групує причини з оцінок у памʼяті або з покриття D1. Нема
оцінок — чесне «ще не розраховано», а не порожній список.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.напрями import api as A  # noqa: E402

ПОЛЯ = {"П1": {"canonical_field_id": "П1", "seasons": [{"season": 2024, "crop": "Соя", "directions": [
    {"direction_key": "sowing", "missing_model_reasons": [{"reason": "NO_SEEDING_DATE"}]}]}]}}


class Черга(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_черга_")
        os.makedirs(os.path.join(self.к, "Г", "П1"))
        self._г, self._к = A._господарство, A.когорта
        A._господарство = lambda корінь, ключ=None: {"ключ": "Г"}

    def tearDown(self):
        A._господарство, A.когорта = self._г, self._к
        shutil.rmtree(self.к, ignore_errors=True)

    def test_без_оцінок_не_порожній_список(self):
        A.когорта = lambda *а, **к: ("NOT_EVALUATED", None)
        р = A.черга_даних(self.к, "Г")
        self.assertFalse(р["є"])
        self.assertEqual(р["стан"], "NEVER_EVALUATED")

    def test_оцінки_сесії_групуються(self):
        A.когорта = lambda *а, **к: ("CACHED", {"fields": ПОЛЯ})
        р = A.черга_даних(self.к, "Г")
        self.assertTrue(р["є"])
        self.assertEqual(р["звідки"], "CURRENT_SESSION")
        self.assertIsNone(р["d1"])
        self.assertTrue(all("field_ids" in w for w in р["роботи"]))

    def test_покриття_d1_окремо(self):
        A.когорта = lambda *а, **к: ("CACHED", {"fields": ПОЛЯ})
        тека = os.path.join(self.к, "Г", "_АІК_звіт", "d1_числове_покриття")
        os.makedirs(тека)
        with open(os.path.join(тека, "d1_числове_покриття.jsonl"), "w", encoding="utf-8") as ф:
            ф.write(json.dumps({"field_id": "П1", "season": 2024, "crop": "Соя", "field_area_ha": 10.0,
                                "missing_reason": "SEEDING_RATE_NOT_RECORDED"}) + "\n")
        р = A.черга_даних(self.к, "Г")
        self.assertEqual(р["d1"]["поле_сезонів"], 1)
        self.assertTrue(р["d1"]["роботи"])
        self.assertEqual(р["d1"]["роботи"][0]["field_ids"], ["П1"])


if __name__ == "__main__":
    unittest.main()
