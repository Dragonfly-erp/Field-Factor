# -*- coding: utf-8 -*-
"""Окремі тести методики живлення Midwest (Tri-State Bulletin 974, 2020 / ANR-75 / ANR-96)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core import живлення_midwest as MW


class TestЖивленняMidwest(unittest.TestCase):
    def test_золотий_приклад_tristate_без_ділення_на_4_і_пшениця_N(self) -> None:
        # Кукурудза 10.0 т/га: CR P2O5 = 6.25 -> 62.5 кг/га; CR K2O = 3.57 -> 35.7 + 20*1.12085 = 58.1 кг/га (IN/OH +20 lb)
        # P_bray = 10 -> P_m3 = 13.5 < CL(20): buildup_yr = (20-13.5)*5 * 1.12085 = 36.4 кг/га (БЕЗ /4!) -> Підтримання/Наростання = 62.5 + 36.4 = 98.9 кг/га
        # K = 90 -> K_m3 = 102.6, CEC = 16 (>=5 -> CL=120): buildup_yr = (120-102.6)*(1+0.05*16)*1.12085 = 35.1 кг/га (БЕЗ /4!) -> 58.1 + 35.1 = 93.2 кг/га
        зона = {"P_bray": 10.0, "K": 90.0, "CEC": 16.0}
        res = MW.розрахунок_зони(зона, "Кукурудза", 10.0, стратегія="Наростання")
        el = res["елементи"]
        self.assertIsNone(el["N"]["норма"])  # MRTN без співвідношення цін = невідомо
        self.assertAlmostEqual(el["P2O5"]["норма"], 98.9, places=1)
        self.assertAlmostEqual(el["K2O"]["норма"], 93.2, places=1)

        # Пшениця озима: 80 bu/ac (=5.3801 т/га) -> 1.33*80 - 13 = 93.4 lb N/ac = 104.7 кг N/га
        yg_80_wheat_t = 80.0 * MW._BU_WHEAT_SOY_KG / (1000.0 * MW._ACRE_TO_HA)
        el_w = MW.розрахунок_зони(зона, "Пшениця озима", yg_80_wheat_t, стратегія="Підтримання")["елементи"]
        self.assertAlmostEqual(el_w["N"]["норма"], 104.7, places=1)

        # Тільки P_olsen (без Bray/M3) -> невідомо (множник 1.30 видалено)
        el_ols = MW.розрахунок_зони({"P_olsen": 12.0}, "Кукурудза", 8.0)["елементи"]
        self.assertIsNone(el_ols["P2O5"]["норма"])
        self.assertEqual(el_ols["P2O5"]["стан"], "невідомо")

    def test_вище_межі_підтримання_дає_нуль_drawdown_скасовано(self) -> None:
        # P_bray = 40 -> P_m3 = 54 > ML(40); K = 180 -> K_m3 = 205.2 > ML(170) -> 0
        зона = {"P_bray": 40.0, "K": 180.0, "CEC": 15.0}
        res = MW.розрахунок_зони(зона, "Кукурудза", 10.0, стратегія="Наростання")["елементи"]
        self.assertEqual(res["P2O5"]["норма"], 0.0)
        self.assertEqual(res["K2O"]["норма"], 0.0)

    def test_монотонність_стратегій_та_відсутній_cec(self) -> None:
        зона_no_cec = {"P_bray": 12.0, "K": 90.0}
        r_nc = MW.розрахунок_зони(зона_no_cec, "Соя", 3.5)["елементи"]
        self.assertEqual(r_nc["K2O"]["стан"], "невідомо")

        зона = {"P_bray": 12.0, "K": 90.0, "CEC": 14.0}
        s = MW.розрахунок_зони(зона, "Пшениця озима", 6.0, стратегія="Достатність")["елементи"]
        m = MW.розрахунок_зони(зона, "Пшениця озима", 6.0, стратегія="Підтримання")["елементи"]
        b = MW.розрахунок_зони(зона, "Пшениця озима", 6.0, стратегія="Наростання")["елементи"]
        self.assertLessEqual(s["P2O5"]["норма"], m["P2O5"]["норма"])
        self.assertLessEqual(m["P2O5"]["норма"], b["P2O5"]["норма"])
        self.assertLessEqual(s["K2O"]["норма"], m["K2O"]["норма"])
        self.assertLessEqual(m["K2O"]["норма"], b["K2O"]["норма"])


if __name__ == "__main__":
    unittest.main()
