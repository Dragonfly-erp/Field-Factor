# -*- coding: utf-8 -*-
"""Тести методик Німеччина (TLLLR VDLUFA), Midwest Labs, Kansas MF-2586 та чинної стелі N (ЖВ-040)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core import живлення_kansas as KS
from app.core import живлення_midwest_labs as MWL
from app.core import живлення_ontario as ON
from app.core import живлення_vdlufa as DE
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import пам_ять as ПМ


class TestЖивленняТриНовіМетодикиТаСтеляN(unittest.TestCase):
    def test_vdlufa_золотий_приклад_та_групи_ґрунту(self) -> None:
        # Пшениця озима 8.0 т/га, Sand (група 1): CAL-P=2.0 -> +57; CAL-K=2.5 -> +84; CaCl2-Mg=1.5 -> +80
        # Винос (Übersicht 1/3 * Tabelle 3): P2O5=8.0185, K2O=6.025, MgO=1.9896 кг/т
        зона_cacl2 = {
            "текстура": "Sand", "P_cal": 2.0, "K_cal": 2.5, "Mg_CaCl2": 1.5, "Mg_метод": "CaCl2"
        }
        res = DE.розрахунок_зони(зона_cacl2, "Пшениця озима", 8.0, стратегія="Наростання")["елементи"]
        self.assertEqual(res["N"]["стан"], "невідомо")
        self.assertAlmostEqual(res["P2O5"]["норма"], 8.0 * (0.35 * 10 * 2.291) + 57.0, places=1)
        self.assertAlmostEqual(res["K2O"]["норма"], 8.0 * (0.50 * 10 * 1.205) + 84.0, places=1)
        self.assertAlmostEqual(res["MgO"]["норма"], 8.0 * (0.12 * 10 * 1.658) + 80.0, places=1)

        # Інша витяжка Mg (без CaCl2) -> "не з'ясовано", не 0
        зона_інший_mg = {"текстура": "Sand", "P_bray": 20.0, "K": 25.0, "Mg": 150.0, "Mg_метод": "NH4OAc"}
        res2 = DE.розрахунок_зони(зона_інший_mg, "Пшениця озима", 8.0, стратегія="Наростання")["елементи"]
        self.assertIsNone(res2["MgO"]["норма"])
        self.assertEqual(res2["MgO"]["стан"], "не з'ясовано")

    def test_midwest_labs_table5_table7_bcsr(self) -> None:
        # Bray P=8 (VL -> 140 lb/ac = 156.9 кг/га); S=3 (VL 0–3 ppm -> 20 lb/ac = 22.4 кг/га; 4 ppm -> L 15 lb/ac)
        # Table 8 (PDF 50) + PDF 49 приклад + Table 28 (PDF 124):
        # CEC=20, Normal K=195 ppm, K=145 -> добудова (195-145)*2.4*1.12085 = 134.5 кг K2O/га
        # + винос Corn 9.0 т/га * 5.18 = 46.6 кг/га -> 181.1 кг/га; для Сої (3.0 т/га * 24.17 = 72.5) -> 207.0 кг/га
        зона = {"OM": 3.0, "P_bray": 8.0, "K": 145.0, "CEC": 20.0, "S": 3.0}
        res_corn = MWL.розрахунок_зони(зона, "Кукурудза", 9.0, стратегія="Підтримання")["елементи"]
        res_soy = MWL.розрахунок_зони(зона, "Соя", 3.0, стратегія="Підтримання")["елементи"]
        self.assertIsNone(res_corn["N"]["норма"])
        self.assertAlmostEqual(res_corn["P2O5"]["норма"], 156.9, places=1)
        self.assertAlmostEqual(res_corn["S"]["норма"], 22.4, places=1)
        self.assertAlmostEqual(res_corn["K2O"]["норма"], 181.1, places=1)
        self.assertAlmostEqual(res_soy["K2O"]["норма"], 207.0, places=1)
        self.assertNotEqual(res_corn["K2O"]["норма"], res_soy["K2O"]["норма"])
        self.assertEqual(MWL._s_rating_idx(4.0), 1)  # Low (4–7), не VL!

    def test_kansas_mf2586_som_credit_та_пороги(self) -> None:
        # Вище порогів достатності 20 ppm P і 130 ppm K -> у Достатність P2O5=0, K2O=0; вище 30 ppm P і 160 ppm K -> 0 і в Підтриманні; для сої N=0
        зона_достатня = {"OM": 3.0, "P_bray": 25.0, "K": 150.0}
        res_soy_suff = KS.розрахунок_зони(зона_достатня, "Соя", 3.5, стратегія="Достатність")["елементи"]
        self.assertEqual(res_soy_suff["N"]["норма"], 0.0)
        self.assertEqual(res_soy_suff["P2O5"]["норма"], 0.0)
        self.assertEqual(res_soy_suff["K2O"]["норма"], 0.0)

        зона_дуже_багата = {"OM": 3.0, "P_bray": 35.0, "K": 170.0}
        res_soy_maint = KS.розрахунок_зони(зона_дуже_багата, "Соя", 3.5, стратегія="Підтримання")["елементи"]
        self.assertEqual(res_soy_maint["P2O5"]["норма"], 0.0)
        self.assertEqual(res_soy_maint["K2O"]["норма"], 0.0)

        # Золотий приклад з MF-2586 (pp. 7, 12, 23):
        # Corn 120 bu/ac (~7.53 т/га), OM=3.0%, NO3=30 lb/ac (~15 ppm -> 30 lb), P_bray=12 ppm, K=60 ppm, Достатність
        # N = (0.88/0.55)*120 - 30 - 3*20 = 192 - 30 - 60 = 102 lb/ac = 114.3 кг/га (без обмеження стелею або під стелею 110)
        # P2O5 (120 bu, L 9-15 ppm) = 30 lb/ac = 33.6 кг/га; K2O (120 bu, L 41-80 ppm) = 50 lb/ac = 56.0 кг/га
        зона_бідна = {"OM": 3.0, "NO3": 15.0, "P_bray": 12.0, "K": 60.0}
        res_corn = KS.розрахунок_зони(зона_бідна, "Кукурудза", 7.53, стратегія="Достатність")["елементи"]
        self.assertAlmostEqual(res_corn["P2O5"]["норма"], 33.6, delta=0.5)
        self.assertAlmostEqual(res_corn["K2O"]["норма"], 56.0, delta=0.5)
        self.assertAlmostEqual(res_corn["N"]["норма"], 107.5, delta=1.0)

    def test_чинна_стеля_азоту_ЖВ040(self) -> None:
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Пшениця озима", "сухий"), 70.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Пшениця озима", "нормальний"), 90.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Пшениця озима", "вологий"), 90.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "сухий"), 90.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "нормальний"), 110.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "вологий"), 120.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "нормальний", полив=True), 140.0)

    def test_ontario_omafra_pub611(self) -> None:
        # Table 7-5 (с. 161): Кукурудза, Olsen P=9 ppm -> 70 кг P2O5/га у Достатності
        # N і K2O у Pub 611 -> "не з'ясовано"
        зона = {"P_olsen": 9.0}
        res_suff = ON.розрахунок_зони(зона, "Кукурудза", 9.4, стратегія="Достатність")["елементи"]
        self.assertEqual(res_suff["P2O5"]["норма"], 70.0)
        self.assertEqual(res_suff["N"]["стан"], "не з'ясовано")
        self.assertEqual(res_suff["K2O"]["стан"], "не з'ясовано")

        # Table 7-6 / с. 165: Buildup & Maintenance при Olsen P=9 ppm: (16-9)*37/4 + 9.4*7.25 = 64.75 + 68.15 = 132.9
        res_build = ON.розрахунок_зони(зона, "Кукурудза", 9.4, стратегія="Наростання")["елементи"]
        self.assertAlmostEqual(res_build["P2O5"]["норма"], 132.9, delta=0.5)

        # Без аналізу P -> невідомо
        res_empty = ON.розрахунок_зони({}, "Кукурудза", 9.4, стратегія="Достатність")["елементи"]
        self.assertEqual(res_empty["P2O5"]["стан"], "невідомо")

    def test_стеля_азоту_за_сценарієм_погоди_у_методиках(self) -> None:
        # Поле з високою цільовою врожайністю і низьким NO3, щоб методики видавали > 70/90/120 до обрізання
        mem = ПМ.FieldMemoryView(
            organization_id="org_test_n_cap",
            farm_name="ТестГосп",
            field_id="F_NCAP",
            field_name="Тест Стеля N",
            season=2026,
            as_of_date="2026-12-01",
            memory_revision=1,
            area_ha=50.0,
            atoms={},
            crop_history={2025: "Соняшник", 2026: "Соя"},
            yield_history={},
            peer_yields_by_year={2025: {"Пшениця озима": [8.5], "Кукурудза": [12.0]}},
            peer_records_by_year={},
            soil_zones=[
                {"назва": "Зона 1", "площа_га": 30.0, "pH_H2O": 6.5, "OM": 2.0, "CEC": 18.0, "NO3": 3.0, "P_bray": 12.0, "K": 90.0, "S": 6.0},
                {"назва": "Зона 2", "площа_га": 20.0, "pH_H2O": 6.4, "OM": 1.8, "CEC": 16.0, "NO3": 2.0, "P_bray": 10.0, "K": 80.0, "S": 5.0},
            ],
            soil_raw_for_core={},
            daily_weather_for_core={},
            weather_summary={},
            satellite_for_core={},
            farm_prices={"Пшениця озима": 8500.0, "Кукурудза": 7500.0},
        )
        # Немає старого ключа богара_макс_кг_га
        self.assertNotIn("богара_макс_кг_га", ЖПр.ТВЕРДІ_ПРАВИЛА["ЖВ-040"])

        res_dry = ЖПр.оцінити_правила_живлення(mem, target_season=2027, сценарій_погоди="сухий")
        res_wet = ЖПр.оцінити_правила_живлення(mem, target_season=2027, сценарій_погоди="вологий")

        # Пшениця у сухий рік: SWAT та всі 7 методик обрізані до 70 кг/га
        w_dry = res_dry["page"]["культури"]["Пшениця озима"]
        if (w_dry["елементи"].get("N") or {}).get("норма") is not None:
            self.assertLessEqual(w_dry["елементи"]["N"]["норма"], 70.0)
            self.assertEqual(w_dry["елементи"]["N"]["норма_за_сценаріями"]["сухий"]["стеля"], 70.0)
        for m_name, by_strat in w_dry["методики"].items():
            for strat, el_map in by_strat.items():
                n_rec = el_map.get("N")
                if n_rec and n_rec.get("норма") is not None:
                    self.assertLessEqual(n_rec["норма"], 70.0, f"{m_name}/{strat} перевищив 70 у сухий рік")
                    self.assertIn("норма_за_сценаріями", n_rec)

        # Кукурудза: сухий ≤ 90, нормальний ≤ 110, вологий ≤ 120
        c_dry = res_dry["page"]["культури"]["Кукурудза"]
        c_wet = res_wet["page"]["культури"]["Кукурудза"]
        for m_name, by_strat in c_dry["методики"].items():
            for strat, el_map in by_strat.items():
                n_rec = el_map.get("N")
                if n_rec and n_rec.get("норма") is not None:
                    self.assertLessEqual(n_rec["норма"], 90.0, f"{m_name}/{strat} кукурудза сухий > 90")
        for m_name, by_strat in c_wet["методики"].items():
            for strat, el_map in by_strat.items():
                n_rec = el_map.get("N")
                if n_rec and n_rec.get("норма") is not None:
                    self.assertLessEqual(n_rec["норма"], 120.0, f"{m_name}/{strat} кукурудза вологий > 120")


if __name__ == "__main__":
    unittest.main()
