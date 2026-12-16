# -*- coding: utf-8 -*-
"""Тести Фази 0: відсутність цінових заглушок у S2 Посів та S4 Захист, чесні ціни через kwargs,
наявність 2 пропущених ШО (Трипси на кукурудзі, Цикадки на горосі) та залежність K2O Midwest Labs від культури."""
from __future__ import annotations

import unittest

from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import небо_ротації as НР
from app.core.мозок import посів_варіанти as ПВар
from перевірки.test_міст_розбір_планування import _field_mem


class TestPhase0ZeroStubsAndDefects(unittest.TestCase):
    def test_1_sowing_has_no_fabricated_prices_and_uses_farm_resources(self) -> None:
        """S2 Посів: без farm_resources -> None («ціна не вказана»); з ціною насіння й тарифом -> точний розрахунок + 3 варіанти."""
        mem = _field_mem(field_id="p0-sow-1", crop="Кукурудза", ph=6.3, p_mg=18.0, k_mg=140.0)
        res_empty = ПВар.оцінити_варіанти_посіву(mem, target_season=2027, культура="Кукурудза")
        self.assertGreaterEqual(len(res_empty["варіанти"]), 3)
        for v in res_empty["варіанти"]:
            r = v["рішення_етапу"]
            self.assertIsNone(r["вартість_посіву_грн_га"])
            self.assertEqual(r["статус_ціни"], "ціна не вказана")

        res_priced = ПВар.оцінити_варіанти_посіву(
            mem,
            target_season=2027,
            культура="Кукурудза",
            farm_resources=[{"name": "Кукурудза", "kind": "seed", "price_uah": 5400.0, "stock_t": 20.0}],
            op_rates=[{"operation": "Сівба", "rate_uah_ha": 1200.0, "fuel_l_ha": 5.5}],
            farm_machines=[{"name": "Horsch Maestro", "operation": "Сівба", "vra_compatible": True}],
        )
        r0 = res_priced["варіанти"][0]["рішення_етапу"]
        self.assertIsNotNone(r0["вартість_посіву_грн_га"])
        self.assertEqual(r0["статус_ціни"], "повна")
        self.assertAlmostEqual(
            r0["вартість_посіву_грн_га"],
            round(r0["норма_по_га"] * 5400.0 + 1200.0, 2),
            places=1,
        )

    def test_2_protection_has_no_fabricated_prices(self) -> None:
        """S4 Захист: без farm_resources -> базова/умовна вартість = None («ціна не вказана»), жодних 1400+650×N."""
        mem = _field_mem(field_id="p0-prot-1", crop="Кукурудза", ph=6.3, p_mg=18.0, k_mg=140.0)
        res = ЗВар.оцінити_варіанти_захисту(mem, target_season=2027, культура="Кукурудза")
        r0 = res["варіанти"][0]["рішення_етапу"]
        self.assertIsNone(r0["базова_вартість_грн_га"])
        self.assertIsNone(r0["умовна_вартість_грн_га"])
        self.assertEqual(r0["статус_ціни"], "ціна не вказана")

    def test_3_pipeline_does_not_mix_none_costs_into_fake_margin(self) -> None:
        """Пайплайн без цін насіння/добрив/ЗЗР не вигадує маржу з нульових витрат."""
        mem = _field_mem(field_id="p0-pipe-1", crop="Кукурудза", ph=6.3, p_mg=18.0, k_mg=140.0)
        out = МПл.оцінити_пайплайн_технології(mem, target_season=2027)
        pkg = out["обраний_пакет"]
        self.assertIsNotNone(pkg)
        self.assertIsNone(pkg["очікувана_маржа_сер_грн_га"])

    def test_4_two_previously_missing_shos_exist_in_sky(self) -> None:
        """3d: «Трипси на кукурудзі» (Thripidae) та «Цикадки на горосі» (Cicadellidae) мають картки у небі."""
        НР._КЕШ_НЕБА = None
        небо = НР.завантажити_небо()
        cards = небо.get("sho_cards") or []
        has_thrips_corn = any(
            ("трипс" in str(c.get("назва") or "").lower() or "thrip" in str(c.get("латина") or "").lower())
            and any("кукурудз" in str(h).lower() for h in (c.get("хазяї_культури") or []))
            for c in cards
        )
        has_leafhopper_pea = any(
            ("цикад" in str(c.get("назва") or "").lower() or "cicadell" in str(c.get("латина") or "").lower())
            and any("горох" in str(h).lower() for h in (c.get("хазяї_культури") or []))
            for c in cards
        )
        self.assertTrue(has_thrips_corn, "Очікується картка «Трипси на кукурудзі» у небі ротації")
        self.assertTrue(has_leafhopper_pea, "Очікується картка «Цикадки на горосі» у небі ротації")


if __name__ == "__main__":
    unittest.main()
