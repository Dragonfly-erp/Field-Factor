# -*- coding: utf-8 -*-
"""Тести Блоку «ЖИВЛЕННЯ ПОВНІСТЮ»: фізичний кошик з `добрива.json`, склад `farm_resource`
без вигаданих цін, сумісність бункерів техніки, суміщення з посівом без подвійної вартості
проходу, а також тверді правила ЖВ-010 / ЖВ-040 / ЖВ-005 / ЖВ-006."""
from __future__ import annotations

import unittest

from app.core.мозок import живлення_варіанти as ЖВар
from app.core.мозок import контекст_плану as КП
from перевірки.test_міст_розбір_планування import _field_mem


class TestPhysicalNutritionBasket(unittest.TestCase):
    def test_1_three_physical_variants_and_zero_invented_prices(self) -> None:
        """Генерує 3 фізичні варіанти з `добрива.json`; за відсутності цін у `farm_resources` — None (без вигадування)."""
        mem = _field_mem(
            field_id="nutr-full-1",
            crop="Кукурудза",
            ph=6.1,
            p_mg=10.0,
            k_mg=95.0,
            yield_t=7.0,
            bench_t=9.2,
        )
        res = ЖВар.оцінити_варіанти_живлення(
            mem,
            target_season=2027,
            культура="Кукурудза",
            сценарій_погоди="нормальний",
        )
        vars_list = res["варіанти"]
        self.assertGreaterEqual(len(vars_list), 3)
        strats = [v["рішення_етапу"]["стратегія"] for v in vars_list]
        self.assertEqual(strats, ["Достатність", "Підтримання", "Наростання"])

        # Кожен варіант має реальні продукти з rec_id з добрива.json і ЖОДНОЇ вигаданої ціни
        for v in vars_list:
            self.assertTrue(v["кошик_добрив"], "Очікуються фізичні операції добрив")
            for op in v["кошик_добрив"]:
                self.assertTrue(str(op["rec_id"]).startswith("добрива-"))
                self.assertIsNone(op["ціна_грн_т"])
                self.assertIsNone(op["вартість_добрива_грн_га"])
                self.assertEqual(op["статус_ціни"], "ціна не вказана")
            self.assertIsNone(v["рішення_етапу"]["вартість_живлення_грн_га"])

        # Перевіряємо зростання P2O5 від Достатності до Наростання
        p_by_var = [v["рішення_етапу"]["P2O5_кг_га"] for v in vars_list]
        self.assertLessEqual(p_by_var[0], p_by_var[2])

    def test_2_warehouse_stock_and_farm_prices_with_shared_sowing_pass(self) -> None:
        """Ціни й залишки беруться з `farm_resources`, докупити = max(0, потреба - залишок), суміщений старт має вартість проходу 0."""
        mem = _field_mem(
            field_id="nutr-full-2",
            crop="Кукурудза",
            ph=6.3,
            p_mg=11.0,
            k_mg=110.0,
            yield_t=7.2,
            bench_t=9.0,
        )
        farm_res = [
            {"name": "Амофос (MAP) NP 12-52", "price_uah": 34000.0, "stock_t": 5.0, "contract_t": 1.0, "src": "ціна господарства"},
            {"name": "Сульфоамофос NPS 20-20+13S", "price_uah": 27000.0, "stock_t": 3.0, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "Калій хлористий", "price_uah": 22000.0, "stock_t": 4.0, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "Сульфат амонію", "price_uah": 16500.0, "stock_t": 2.0, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "Карбамід (сечовина)", "price_uah": 24000.0, "stock_t": 6.0, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "КАС-32", "price_uah": 19500.0, "stock_t": 8.0, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "Реаком-Хелат Цинку 100", "price_uah": 95000.0, "stock_t": 0.2, "contract_t": 0.0, "src": "ціна господарства"},
            {"name": "Борне добриво", "price_uah": 85000.0, "stock_t": 0.5, "contract_t": 0.0, "src": "ціна господарства"},
        ]
        res = ЖВар.оцінити_варіанти_живлення(
            mem,
            target_season=2027,
            культура="Кукурудза",
            сценарій_погоди="нормальний",
            constraint_patch={"application_way": "sow_1fert"},
            farm_resources=farm_res,
        )
        v0 = res["варіанти"][0]
        self.assertIsNotNone(v0["рішення_етапу"]["вартість_живлення_грн_га"])
        self.assertEqual(v0["рішення_етапу"]["статус_ціни"], "повна")

        starter_ops = [op for op in v0["кошик_добрив"] if op["суміщено_з_посівом"]]
        self.assertTrue(starter_ops, "Очікується припосівний старт у варіанті sow_1fert")
        for sop in starter_ops:
            self.assertEqual(sop["вартість_проходу_грн_га"], 0.0, "Суміщення з посівом не може дублювати вартість проходу!")
            self.assertLessEqual(sop["сіль_N_K2O_кг_га"], 25.0, "Порушено сольову стелю ЖВ-010 (≤ 25 кг/га)")

        # Перевірка складської відомості
        for row in v0["відомість_закупівлі"]:
            st = float(row["залишок_складу_т"] or 0.0)
            ct = float(row["контракти_т"] or 0.0)
            expected_buy = round(max(0.0, float(row["потреба_т"]) - st - ct), 3)
            self.assertAlmostEqual(float(row["докупити_т"]), expected_buy, places=3)

    def test_3_hopper_compatibility_and_hard_rules_zhv040_005_006(self) -> None:
        """Перевірка бункерів техніки (1 сухий vs 2 бункери), стелі ЖВ-040 (сухий/норма/вологий) і ЖВ-005/006."""
        mem_acid_wheat = _field_mem(
            field_id="nutr-full-3",
            crop="Пшениця озима",
            ph=4.9,
            ph_buf=6.1,
            p_mg=10.0,
            k_mg=90.0,
            yield_t=4.8,
            bench_t=6.4,
        )
        machines_1hopper = [
            {"name": "Сівалка 1-бункерна", "operation": "Сівба", "hoppers": [{"kind": "сухі добрива", "placement": "5x5"}], "vra_compatible": False},
            {"name": "Розкидач РУМ", "operation": "Розкидання", "vra_compatible": True},
            {"name": "Обприскувач", "operation": "Обприскування", "vra_compatible": True},
        ]
        res = ЖВар.оцінити_варіанти_живлення(
            mem_acid_wheat,
            target_season=2027,
            культура="Пшениця озима",
            сценарій_погоди="сухий",
            farm_machines=machines_1hopper,
        )
        v_sow1, v_sow2 = res["варіанти"][0], res["варіанти"][1]
        # Сухий рік пшениця: стеля ЖВ-040 == 70 кг/га
        for v in res["варіанти"]:
            self.assertLessEqual(float(v["рішення_етапу"]["N_кг_га"]), 70.0)
            self.assertEqual(v["рішення_етапу"]["стеля_N_ЖВ040_кг_га"], 70.0)
        # Вапно ЖВ-005 (0.5..1.5 т/га) і окремий прохід ЖВ-006
        lime_ops = [op for op in v_sow1["кошик_добрив"] if "вапно" in op["продукт"].lower()]
        self.assertTrue(lime_ops)
        self.assertGreaterEqual(lime_ops[0]["фіз_норма_кг_га"], 500.0)
        self.assertLessEqual(lime_ops[0]["фіз_норма_кг_га"], 1500.0)
        self.assertEqual(lime_ops[0]["етап_сезону"], "осінь_меліорація")

        # 1-бункерна сівалка сумісна з sow_1fert, але НЕ сумісна з sow_2fert
        self.assertTrue(v_sow1["сумісність_техніки"]["сумісна"])
        self.assertFalse(v_sow2["сумісність_техніки"]["сумісна"])


if __name__ == "__main__":
    unittest.main()
