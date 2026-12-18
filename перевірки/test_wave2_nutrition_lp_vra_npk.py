# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-B: Автотести LP-кошика добрив, мікроелементів + правила торфу,
зонального VRA, азотфіксації бобових і кривої відгуку NPK (Варіант А Власника, `$0.00`)."""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import живлення_лп as ЖЛп
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import сценарій_що_якщо as ЩЯ


def _make_catalog() -> list[dict]:
    return [
        {"rec_id": "CAT_LIME", "назва": "Вапно (CaCO3)", "форма": "тверде", "is_liquid": False, "is_lime": True, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 50, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_MAP", "назва": "Амофос (MAP) NP 12-52", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 12, "p2o5_pct": 52, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_KCL", "назва": "Калій хлористий KALIMOP", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 60, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_UREA", "назва": "Карбамід (сечовина)", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 46, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_UAN", "назва": "КАС-32", "форма": "рідке", "is_liquid": True, "is_lime": False, "n_pct": 32, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_AS", "назва": "Сульфат амонію", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 21, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 24, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_NPK", "назва": "Діамофоска NPK(S) 10-26-26", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 10, "p2o5_pct": 26, "k2o_pct": 26, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_MG", "назва": "Сульфат магнію (Епсом сіль)", "форма": "тверде", "is_liquid": False, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 13, "mgo_pct": 16, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_ZN", "назва": "Реаком-Хелат Цинку 100", "форма": "рідке", "is_liquid": True, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 10, "b_pct": 0, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_B", "назва": "СПЕКТРУМ БОРОН 150", "форма": "рідке", "is_liquid": True, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 15, "mn_pct": 0, "cu_pct": 0},
        {"rec_id": "CAT_MN", "назва": "СПЕКТРУМ MnPro", "форма": "рідке", "is_liquid": True, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 10, "cu_pct": 0},
        {"rec_id": "CAT_CU", "назва": "СПЕКТРУМ МІДЬ", "форма": "рідке", "is_liquid": True, "is_lime": False, "n_pct": 0, "p2o5_pct": 0, "k2o_pct": 0, "s_pct": 0, "mgo_pct": 0, "cao_pct": 0, "zn_pct": 0, "b_pct": 0, "mn_pct": 0, "cu_pct": 6},
    ]


def _make_resources(with_stock: bool = False) -> dict[str, dict]:
    base = {
        "амофос (map) np 12-52": {"price_uah_t": 34000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "калій хлористий kalimop": {"price_uah_t": 24000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "карбамід (сечовина)": {"price_uah_t": 29000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "кас-32": {"price_uah_t": 17000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "сульфат амонію": {"price_uah_t": 16500.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "діамофоска npk(s) 10-26-26": {"price_uah_t": 21000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "сульфат магнію (епсом сіль)": {"price_uah_t": 18000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "реаком-хелат цинку 100": {"price_uah_t": 185000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "спектрум борон 150": {"price_uah_t": 200000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "спектрум mnpro": {"price_uah_t": 195000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
        "спектрум мідь": {"price_uah_t": 220000.0, "stock_t": 0.0, "contract_t": 0.0, "src": "test"},
    }
    if with_stock:
        base["карбамід (сечовина)"]["stock_t"] = 12.0
    return base


def _make_memory(
    *,
    zones: list[dict] | None = None,
    ph: float = 6.2,
    om: float = 3.4,
    n_no3: float | None = None,
    crop_prev: str = "Пшениця озима",
    area: float = 100.0,
) -> ПМ.FieldMemoryView:
    z_list = zones or [
        {
            "назва": "Зона 1",
            "площа_га": area,
            "pH_H2O": ph,
            "pH_KCl": round(ph - 0.6, 2),
            "OM": om,
            "P_olsen": 18.0,
            "P_метод": "olsen",
            "K": 120.0,
            "S": 9.0,
            "Zn": 1.1,
            **({"NO3": n_no3} if n_no3 is not None else {}),
        }
    ]
    ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
    raw = {
        "organization": {"id": "ORG_W2B", "name": "Тест-W2B"},
        "field": {
            "id": "F_W2B",
            "name": "Поле-W2B",
            "area_ha": area,
            "geometry": {"type": "Polygon", "coordinates": ring},
            "soil": {"zones": z_list, "pH_H2O": ph, "OM": om, "P_olsen": 18.0, "P_метод": "olsen", "K": 120.0},
            "seasons": {
                "2023": {"crop": "Соняшник", "yield": 3.0},
                "2024": {"crop": "Кукурудза", "yield": 8.4},
                "2025": {"crop": crop_prev, "yield": 5.8},
            },
        },
        "weather_zones": [],
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
    mem.area_ha = area
    mem.soil_zones = list(z_list)
    return mem


_TEST_RESOURCES_LIST = [
    {"kind": "product", "name": "Кукурудза", "price_uah": 7500, "unit": "т"},
    {"kind": "product", "name": "Соя", "price_uah": 18000, "unit": "т"},
    {"kind": "seed", "name": "23М", "crop": "Кукурудза", "price_uah": 5200, "unit": "п.о."},
    {"kind": "fertilizer", "name": "КАС-32", "price_uah": 17000, "unit": "т"},
    {"kind": "fertilizer", "name": "Карбамід (сечовина)", "price_uah": 29000, "unit": "т"},
    {"kind": "fertilizer", "name": "Амофос (MAP) NP 12-52", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Калій хлористий KALIMOP", "price_uah": 24000, "unit": "т"},
    {"kind": "fertilizer", "name": "Діамофоска NPK(S) 10-26-26", "price_uah": 21000, "unit": "т"},
    {"kind": "fertilizer", "name": "Сульфат амонію", "price_uah": 16500, "unit": "т"},
]


class TestWave2NutritionLpVraNpk(unittest.TestCase):
    def test_01_lp_basket_beats_greedy_on_price_and_respects_zhv040_zhv010(self) -> None:
        cat = _make_catalog()
        res_map = _make_resources()
        # Жадібний кошик бере дорогий Амофос + Калій + Карбамід, а LP бере дешевшу Діамофоску + КАС-32
        res_lp = ЖВ._підібрати_фізичний_кошик(
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            area_ha=100.0,
            strategy_name="Достатність",
            n_goal=105.0,
            p_goal=52.0,
            k_goal=52.0,
            s_goal=0.0,
            zn_goal=0.0,
            вапно_т_га=0.0,
            спосіб_внесення="sow_1fert",
            розд_вапно=True,
            стеля_n=110.0,
            lime_rule_price_t=6000.0,
            enforce_salt_cap=True,
            crop_name="Кукурудза",
        )
        self.assertEqual(res_lp["рушій_кошика"], "scipy_highs_lp")
        self.assertLessEqual(res_lp["сума_елементів_кг_га"]["N"], 110.0 + 1e-3)
        self.assertLessEqual(res_lp["сіль_в_рядку_кг_га"], 25.0 + 1e-3)
        self.assertFalse(res_lp["порушення_ЖВ010"])
        self.assertGreater(res_lp["економія_проти_жадібного_грн_га"], 0.0)
        self.assertEqual(res_lp["статус_ціни"], "повна")

    def test_02_lp_prioritizes_warehouse_stock_and_reports_buy_t(self) -> None:
        cat = _make_catalog()
        res_map = _make_resources(with_stock=True)  # 12 т Карбаміду на складі!
        res_lp = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            area_ha=100.0,
            strategy_name="Достатність",
            n_goal=90.0,
            p_goal=0.0,
            k_goal=0.0,
            s_goal=0.0,
            zn_goal=0.0,
            стеля_n=110.0,
            role_fallback_fn=ЖВ._підібрати_продукт,
        )
        self.assertGreater(res_lp["використано_зі_складу_т"], 0.0)
        urea_ops = [o for o in res_lp["кошик_добрив"] if "карбамід" in o["продукт"].lower()]
        self.assertTrue(urea_ops, "LP має спочатку забрати наявний на складі Карбамід")
        self.assertLessEqual(urea_ops[0]["докупити_т"], urea_ops[0]["потреба_т"])

    def test_03_lp_honest_unknown_when_no_prices(self) -> None:
        cat = _make_catalog()
        res_lp = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat,
            res_map={},
            op_rates=[],
            area_ha=100.0,
            strategy_name="Достатність",
            n_goal=80.0,
            p_goal=30.0,
            k_goal=30.0,
            s_goal=0.0,
            zn_goal=0.0,
            стеля_n=110.0,
            role_fallback_fn=ЖВ._підібрати_продукт,
        )
        self.assertIsNone(res_lp["вартість_живлення_грн_га"])
        self.assertEqual(res_lp["статус_ціни"], "ціна не вказана")

    def test_04_microelements_and_peat_rule_mn_cu_never_zeroed(self) -> None:
        cat = _make_catalog()
        res_map = _make_resources()
        # Торф'яний ґрунт (`OM = 22%`), навіть без переданих цілей Mn/Cu — вони НЕ обнуляються!
        peat_zones = [{"OM": 22.0, "текстура": "торфовище", "pH_H2O": 5.4}]
        self.assertTrue(ЖЛп.оцінити_торфяність_ґрунту(peat_zones))
        res_lp = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            area_ha=50.0,
            strategy_name="Достатність",
            n_goal=60.0,
            p_goal=30.0,
            k_goal=40.0,
            s_goal=0.0,
            zn_goal=0.0,
            mgo_goal=15.0,
            b_goal=0.2,
            mn_goal=0.0,
            cu_goal=0.0,
            is_peat_soil=True,
            crop_name="Ріпак озимий",
            стеля_n=110.0,
            role_fallback_fn=ЖВ._підібрати_продукт,
        )
        micro = res_lp["мікроелементи_і_mg"]
        self.assertTrue(micro["торф_правило_Mn_Cu"])
        self.assertGreaterEqual(micro["Mn_кг_га"], 0.5)
        self.assertGreaterEqual(micro["Cu_кг_га"], 0.2)
        elems_foliar = {x["елемент"] for x in micro["внесено_листково"]}
        self.assertTrue({"B", "Mn", "Cu"}.issubset(elems_foliar))

    def test_05_vra_zones_and_machine_gate(self) -> None:
        cat = _make_catalog()
        res_map = _make_resources()
        one_zone = [{"назва": "Зона 1", "площа_га": 50.0}]
        r1 = ЖЛп.порахувати_зональні_норми_vra(
            soil_zones=one_zone,
            tech_compat={"vra_можливе": True},
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            спосіб_внесення="broadcast",
            стеля_n=110.0,
            uniform_basket_cost_ha=6000.0,
        )
        self.assertFalse(r1["vra_доступно"])
        self.assertEqual(r1["причина"], "немає_карти_зон_ґрунту")

        two_zones = [{"назва": "Зона 1", "площа_га": 40.0}, {"назва": "Зона 2", "площа_га": 60.0}]
        r_no_mach = ЖЛп.порахувати_зональні_норми_vra(
            soil_zones=two_zones,
            tech_compat={"vra_можливе": False},
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            спосіб_внесення="broadcast",
            стеля_n=110.0,
            uniform_basket_cost_ha=6000.0,
            zone_needs_override=[{"N": 90, "P2O5": 40, "K2O": 30}, {"N": 60, "P2O5": 0, "K2O": 0}],
        )
        self.assertFalse(r_no_mach["vra_доступно"])
        self.assertEqual(r_no_mach["причина"], "техніка_не_підтримує_vra")

        r_ok = ЖЛп.порахувати_зональні_норми_vra(
            soil_zones=two_zones,
            tech_compat={"vra_можливе": True},
            catalog=cat,
            res_map=res_map,
            op_rates=[],
            спосіб_внесення="broadcast",
            стеля_n=110.0,
            uniform_basket_cost_ha=6000.0,
            zone_needs_override=[{"N": 90, "P2O5": 40, "K2O": 30}, {"N": 60, "P2O5": 0, "K2O": 0}],
        )
        self.assertTrue(r_ok["vra_доступно"])
        self.assertEqual(len(r_ok["зони"]), 2)
        self.assertIsNotNone(r_ok["економія_vra_проти_рівномірного_грн_га"])

    def test_06_legume_biological_n_fixation_and_ph_sensitivity(self) -> None:
        r_corn = ЖЛп.оцінити_азотфіксацію_бобових("Кукурудза", ph_h2o=6.5, yield_t_ha=9.0)
        self.assertFalse(r_corn["бобова_культура"])
        self.assertEqual(r_corn["біофіксація_N_кг_га"], 0.0)

        r_soy_ok = ЖЛп.оцінити_азотфіксацію_бобових("Соя", ph_h2o=6.4, yield_t_ha=3.0)
        r_soy_acid = ЖЛп.оцінити_азотфіксацію_бобових("Соя", ph_h2o=5.0, yield_t_ha=3.0)
        self.assertTrue(r_soy_ok["бобова_культура"])
        self.assertGreater(r_soy_ok["біофіксація_N_кг_га"], r_soy_acid["біофіксація_N_кг_га"])
        self.assertGreater(r_soy_ok["кредит_N_наступній_культурі_кг_га"], r_soy_acid["кредит_N_наступній_культурі_кг_га"])
        self.assertTrue(r_soy_acid["попередження"])

    def test_07_npk_curve_option_a_without_n_no3_keeps_point_none_and_gives_band(self) -> None:
        # 1. Пряма перевірка Варіанта А на кривій Mitscherlich-Baule без N-NO3
        cv_no = ЖЛп.оцінити_відгук_npk_mitscherlich(
            crop_name="Кукурудза",
            weather_scenario="нормальний",
            base_yield_t_ha=8.5,
            base_n_kg_ha=100.0,
            scenario_n_kg_ha=80.0,
            om_pct=3.4,
            soil_n_no3_kg_ha=None,
            price_uah_t=7500.0,
            base_cost_uah_ha=25000.0,
            scenario_cost_uah_ha=23900.0,
        )
        self.assertEqual(cv_no["статус"], "орієнтовна_вилка_без_N_NO3")
        self.assertIn("без N-NO3", cv_no["позначка"])
        self.assertFalse(cv_no["розблокувати_точкову_різницю"])
        self.assertIsNone(cv_no["різниця_база_грн_га"])
        self.assertLess(cv_no["вилка_зміни_урожаю_відс"]["база"], 0.0)
        self.assertIsNotNone(cv_no["вилка_дельти_різниці_грн_га"])
        self.assertLess(cv_no["вилка_дельти_різниці_грн_га"]["мін"], cv_no["вилка_дельти_різниці_грн_га"]["макс"])

        # 2. Наскрізний прогін `сценарій_що_якщо` без N-NO3 (сумісний із P0-5!)
        mem_no_no3 = _make_memory(n_no3=None, crop_prev="Соя")
        res = ЩЯ.порахувати_сценарій_що_якщо(
            mem_no_no3,
            {"preset_id": "n_minus_20"},
            target_season=2026,
            farm_resources=_TEST_RESOURCES_LIST,
        )
        self.assertTrue(res["сценарій"].get("різниця_потребує_кривої_N"))
        self.assertIsNone(res["сценарій"]["три_погоди"]["нормальний"]["різниця_грн_га"])
        self.assertIsNone(res["дельта_погод"]["нормальний"]["дельта_різниці_грн_га"])
        self.assertIn("відгук_npk", res["сценарій"])

    def test_08_npk_curve_with_measured_n_no3_unlocks_honest_point_diff(self) -> None:
        # 1. Пряма перевірка з виміряним N-NO3
        cv_yes = ЖЛп.оцінити_відгук_npk_mitscherlich(
            crop_name="Кукурудза",
            weather_scenario="нормальний",
            base_yield_t_ha=8.5,
            base_n_kg_ha=100.0,
            scenario_n_kg_ha=80.0,
            om_pct=3.4,
            soil_n_no3_kg_ha=46.8,
            n_no3_source="soil_zones.NO3×3.9",
            price_uah_t=7500.0,
            base_cost_uah_ha=25000.0,
            scenario_cost_uah_ha=23900.0,
        )
        self.assertTrue(cv_yes["наявний_n_no3"])
        self.assertEqual(cv_yes["статус"], "уточнено_з_N_NO3")
        self.assertTrue(cv_yes["розблокувати_точкову_різницю"])
        self.assertIsNotNone(cv_yes["різниця_база_грн_га"])
        self.assertLess(cv_yes["урожай_база_т_га"], 8.5)

        # 2. Наскрізний прогін `сценарій_що_якщо` із N-NO3 на полі з P_bray=20 (Кукурудза після Сої)
        zones_bray = [{"назва": "Зона 1", "площа_га": 100.0, "pH_H2O": 6.2, "OM": 3.4, "P_bray": 20.0, "P_метод": "bray1", "K": 120.0, "S": 9.0, "Zn": 1.1, "NO3": 12.0}]
        mem_with_no3 = _make_memory(zones=zones_bray, n_no3=12.0, crop_prev="Соя")
        res = ЩЯ.порахувати_сценарій_що_якщо(
            mem_with_no3,
            {"preset_id": "n_minus_20"},
            target_season=2026,
            farm_resources=_TEST_RESOURCES_LIST,
        )
        self.assertFalse(res["сценарій"].get("різниця_потребує_кривої_N"))
        self.assertIn("відгук_npk", res["сценарій"])
        self.assertTrue(res["сценарій"]["відгук_npk"]["нормальний"]["наявний_n_no3"])

    def test_09_end_to_end_s3_and_whatif_json_serializable(self) -> None:
        mem = _make_memory(zones=[
            {"назва": "Зона А", "площа_га": 40.0, "pH_H2O": 6.1, "OM": 3.0, "P_olsen": 15.0, "P_метод": "olsen", "K": 110.0, "NO3": 9.0},
            {"назва": "Зона Б", "площа_га": 60.0, "pH_H2O": 6.5, "OM": 3.8, "P_olsen": 24.0, "P_метод": "olsen", "K": 160.0, "NO3": 14.0},
        ])
        res_s3 = ЖВ.оцінити_варіанти_живлення(
            mem,
            культура="Кукурудза",
            методика="WARD",
            farm_resources=_TEST_RESOURCES_LIST,
            farm_machines=[{"name": "Amazon ZA-TS", "kind": "розкидач", "vra_compatible": True}],
        )
        dec0 = res_s3["варіанти"][0]["рішення_етапу"]
        self.assertIn("рушій_кошика", dec0)
        self.assertIn("vra_зони", dec0)
        self.assertIn("азотфіксація_бобових", dec0)
        self.assertTrue(json.dumps(res_s3, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
