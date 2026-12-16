# -*- coding: utf-8 -*-
"""Окремі тести методики живлення WARD (золоті приклади з Ward Guide 2020, відсутній аналіз, монотонність стратегій)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core import живлення_ward as W


class TestЖивленняWARD(unittest.TestCase):
    def test_золотий_приклад_ward_guide_2020(self) -> None:
        # 1. Кукурудза PDF 64 worked example: P_bray=20 ppm, 180 bu/ac (=11.2986 т/га)
        #    exp(4.60 - 0.064*20) + (180 - 120)*0.25 = 42.66 lb/ac * 1.12085 = 47.8 кг P2O5/га
        #    Olsen P (окремий slope=0.102, без ×1.3): 12 ppm, 180 bu/ac -> exp(4.60 - 0.102*12) + 15 = 44.26 lb/ac * 1.12085 = 49.6 кг P2O5/га
        yg_180_bu_t = 180.0 * W._BU_CORN_KG / (1000.0 * W._ACRE_TO_HA)
        зона_p = {"NO3": 10.0, "P_bray": 20.0, "K": 120.0, "S": 6.0, "Zn": 0.40, "B": 0.15, "pH_H2O": 7.5}
        el = W.розрахунок_зони(
            зона_p, "Кукурудза", yg_180_bu_t, стратегія="Достатність", вапно_ядра={"норма": 0.0, "стан": "пораховано"}
        )["елементи"]
        self.assertAlmostEqual(el["P2O5"]["норма"], 47.8, places=1)
        # N (PDF 43, 62): 180*1.10 - 10*0.3*6 - 5*0.3*18 = 198 - 18 - 27 = 153 lb/ac * 1.12085 = 171.5 кг/га (без OM-кредиту!)
        self.assertAlmostEqual(el["N"]["норма"], 171.5, places=1)
        # K2O (T41): exp(5.00 - 0.014*120) + (180-120)*0.20 = 27.66 + 12 = 39.66 lb/ac = 44.5 кг/га
        self.assertAlmostEqual(el["K2O"]["норма"], 44.5, places=1)
        # S (PDF 62): Sreq=180*0.20=36; SoilS=6*0.3*6=10.8 -> (36-10.8)/1.0*1.12085 = 28.2 кг/га
        self.assertAlmostEqual(el["S"]["норма"], 28.2, places=1)
        # Zn (T42, PDF 66): (10 - 0 - 9*0.40) * 1.4 = 8.96 lb/ac * 1.12085 = 10.04 кг/га
        self.assertAlmostEqual(el["Zn"]["норма"], 10.04, places=2)
        # B (T42, PDF 67): (1.75 - 5*0.15) = 1.00 lb/ac * 1.12085 = 1.12 кг/га
        self.assertAlmostEqual(el["B"]["норма"], 1.12, places=2)

        # Окремий Olsen slope (без перерахунку ×1.3)
        el_olsen = W.розрахунок_зони({"P_olsen": 12.0}, "Кукурудза", yg_180_bu_t, стратегія="Достатність")["елементи"]
        self.assertAlmostEqual(el_olsen["P2O5"]["норма"], 49.6, places=1)

        # Пшениця озима T17 = 2.40 lb N/bu (~40.0 кг N/т)
        self.assertAlmostEqual(W.потреба_N_на_тонну("Пшениця озима"), 40.0, places=1)

    def test_ріпак_і_горох_та_відсутній_аналіз_дають_невідомо(self) -> None:
        res_no_yield = W.розрахунок_зони({"P_bray": 10.0}, "Кукурудза", None)
        self.assertEqual(res_no_yield["стан"], "невідомо")

        for crop in ("Ріпак озимий", "Горох"):
            r = W.розрахунок_зони({"P_bray": 10.0, "K": 90.0, "S": 5.0, "NO3": 5.0}, crop, 3.5)["елементи"]
            for k in ("N", "P2O5", "K2O", "S"):
                self.assertEqual(r[k]["стан"], "невідомо")
                self.assertIsNone(r[k]["норма"])

        res_empty = W.розрахунок_зони({}, "Кукурудза", 8.0)
        for k in ("P2O5", "K2O", "S", "Zn", "B", "вапно"):
            self.assertEqual(res_empty["елементи"][k]["стан"], "невідомо")
            self.assertIsNone(res_empty["елементи"][k]["норма"])

    def test_монотонність_стратегій_PK(self) -> None:
        for p_val, k_val in ((8.0, 70.0), (14.0, 110.0), (18.0, 150.0), (55.0, 220.0)):
            зона = {"OM": 3.2, "P_bray": p_val, "K": k_val, "S": 10.0, "Zn": 0.6, "pH_H2O": 6.5}
            r_suf = W.розрахунок_зони(зона, "Кукурудза", 9.0, стратегія="Достатність")["елементи"]
            r_mnt = W.розрахунок_зони(зона, "Кукурудза", 9.0, стратегія="Підтримання")["елементи"]
            r_bld = W.розрахунок_зони(зона, "Кукурудза", 9.0, стратегія="Наростання")["елементи"]
            self.assertLessEqual(r_suf["P2O5"]["норма"], r_mnt["P2O5"]["норма"])
            self.assertLessEqual(r_mnt["P2O5"]["норма"], r_bld["P2O5"]["норма"])
            self.assertLessEqual(r_suf["K2O"]["норма"], r_mnt["K2O"]["норма"])
            self.assertLessEqual(r_mnt["K2O"]["норма"], r_bld["K2O"]["норма"])


if __name__ == "__main__":
    unittest.main()
