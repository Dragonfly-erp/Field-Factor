# -*- coding: utf-8 -*-
"""Перевірка однозначності записаного методу K у картці зони."""
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import картка_поля as КП  # noqa: E402

НЕВИЗНАЧЕНИЙ_МЕТОД = "Mehlich-3 / NH4Ac — у протоколі не вказано"


def _дж(метод):
    return {"показники": {"K": {"метод": метод, "одиниця": "мг/кг"}}}


class МетодНеВказано(unittest.TestCase):
    def test_рядок_не_вказано_не_записаний(self):
        for м in (НЕВИЗНАЧЕНИЙ_МЕТОД, "Mehlich-3 / NH4Ac", "NH4Ac — у протоколі не вказано", "не вказано", "невідомо", "NH4Ac (not specified)"):
            self.assertFalse(КП.метод_записано("K", м), м)

    def test_записані_методи_без_змін(self):
        for м in ("NH4Ac", "амоній-ацетат", "Ammonium acetate", "Mehlich-3", "NH₄Ac"):
            self.assertTrue(КП.метод_записано("K", м), м)
        for м in ("Bray", "Olsen", "Mehlich-3 (WARD)"):
            self.assertTrue(КП.метод_записано("P", м), м)
        for м in (None, "", "Кірсанов", "Machigin"):
            self.assertFalse(КП.метод_записано("K", м), repr(м))

    def test_неоднозначний_метод_знімає_калій(self):
        self.assertEqual(КП.немає_методу({"K": 113.5}, _дж(НЕВИЗНАЧЕНИЙ_МЕТОД)), ["K"])

    def test_картка_читає_nh4ac_і_порожній_метод(self):
        self.assertEqual(КП.немає_методу({"K": 113.5}, _дж("NH4Ac")), [])
        self.assertEqual(КП.немає_методу({"K": 113.5}, _дж("")), [], "DEC-231: порожній метод K = амоній-ацетат")
        self.assertEqual(КП.немає_методу({"K": 113.5}, _дж(None)), [])


if __name__ == "__main__":
    unittest.main()
