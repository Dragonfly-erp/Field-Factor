# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-A: Автотести господарського MILP-оптимізатора портфеля (`$0.00`)."""
from __future__ import annotations

import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import портфель_мілп as ПМілп


def _cand(
    pid: str,
    crop: str,
    *,
    margin: float | None,
    cost: float | None,
    score: float,
    g: float = 0.7,
    s: float = 0.7,
    pot: float = 0.7,
    wet_tonnes: float | None = 0.0,
) -> dict:
    return {
        "ід_пакета": pid,
        "назва_пакета": f"{crop} ({pid})",
        "культура_сезону": crop,
        "заблоковано_воротами": False,
        "очікувана_маржа_сер_грн_га": margin,
        "витрати_усього_грн_га": cost,
        "бал_пресета": score,
        "пресет": "збалансований",
        "осі_власника_3": {"гроші": g, "стабільність": s, "потенціал": pot},
        "пік_ризику_3_погод": round(1.0 - s, 3),
        "wet_tonnes": wet_tonnes,
    }


def _make_memory(fid: str, name: str, area: float, *, prev_crop: str = "Соя", ph: float = 6.2) -> ПМ.FieldMemoryView:
    ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
    raw = {
        "organization": {"id": "ORG_W2A", "name": "Тест-Господарство"},
        "field": {
            "id": fid,
            "name": name,
            "area_ha": area,
            "geometry": {"type": "Polygon", "coordinates": ring},
            "soil": {
                "pH_H2O": ph,
                "pH_KCl": round(ph - 0.6, 2),
                "OM": 3.4,
                "P_olsen": 22.0,
                "P_метод": "olsen",
                "K": 145.0,
                "S": 11.0,
                "Zn": 1.4,
            },
            "seasons": {
                "2023": {"crop": "Пшениця озима", "yield": 5.8},
                "2024": {"crop": "Соняшник", "yield": 3.1},
                "2025": {"crop": prev_crop, "yield": 2.9 if "Соя" in prev_crop else 8.2},
            },
        },
        "weather_zones": [],
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
    mem.area_ha = area
    return mem


_TEST_RESOURCES = [
    {"kind": "product", "name": "Кукурудза", "price_uah": 7500, "unit": "т"},
    {"kind": "product", "name": "Пшениця озима", "price_uah": 7500, "unit": "т"},
    {"kind": "product", "name": "Соя", "price_uah": 18000, "unit": "т"},
    {"kind": "product", "name": "Соняшник", "price_uah": 17000, "unit": "т"},
    {"kind": "seed", "name": "23М", "crop": "Кукурудза", "price_uah": 5200, "unit": "п.о."},
    {"kind": "fertilizer", "name": "КАС-32", "price_uah": 18500, "unit": "т"},
    {"kind": "fertilizer", "name": "Карбамід", "price_uah": 22000, "unit": "т"},
    {"kind": "fertilizer", "name": "Амофос", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Калій хлористий KALIMOP gran (60er Kali gran)", "price_uah": 24000, "unit": "т"},
]


class TestWave2PortfolioMilp(unittest.TestCase):
    def test_01_milp_beats_greedy_and_is_order_invariant(self) -> None:
        # 4 поля сумою 400 га, стеля Кукурудзи <= 40% (160 га).
        # Поле F1 (80 га) втрачає на заміні лише 300 грн/га, F2 (80 га) — 5000 грн/га, F3 (80 га) — 5000 грн/га, F4 (160 га) — 1000 грн/га.
        # Жадібний порядок [F1, F4, F2, F3] з'їдає квоту на F1+... або дає велику жертву, а MILP завжди лишає Кукурудзу на F2+F3 (або F4 з меншою втратою).
        base = {
            "F1": {"field_name": "Поле-1", "area_ha": 80.0, "packages": [
                _cand("C1", "Кукурудза", margin=15000, cost=24000, score=0.82),
                _cand("S1", "Соя", margin=14700, cost=17000, score=0.80),  # втрата 300 * 80 = 24 000 грн
            ]},
            "F2": {"field_name": "Поле-2", "area_ha": 80.0, "packages": [
                _cand("C2", "Кукурудза", margin=18000, cost=24000, score=0.88),
                _cand("S2", "Соя", margin=13000, cost=17000, score=0.72),  # втрата 5000 * 80 = 400 000 грн
            ]},
            "F3": {"field_name": "Поле-3", "area_ha": 80.0, "packages": [
                _cand("C3", "Кукурудза", margin=18000, cost=24000, score=0.88),
                _cand("S3", "Соя", margin=13000, cost=17000, score=0.72),  # втрата 5000 * 80 = 400 000 грн
            ]},
            "F4": {"field_name": "Поле-4", "area_ha": 160.0, "packages": [
                _cand("C4", "Кукурудза", margin=16000, cost=24000, score=0.85),
                _cand("W4", "Пшениця озима", margin=15000, cost=18000, score=0.81),  # втрата 1000 * 160 = 160 000 грн
            ]},
        }
        rev = {k: base[k] for k in reversed(list(base.keys()))}
        limits = {"макс_частка_культури": 0.40, "квоти_культур": {"Соя": {"max_share": 1.0}}}

        r_fwd = ПМілп.оптимізувати_портфель_мілп(base, farm_preset="максимум_маржі", обмеження=limits)
        r_rev = ПМілп.оптимізувати_портфель_мілп(rev, farm_preset="максимум_маржі", обмеження=limits)

        self.assertEqual(r_fwd["статус_оптимізації"], "оптимально")
        self.assertEqual(r_rev["статус_оптимізації"], "оптимально")
        # Кукурудза має лишитись на F2 + F3 (160 га, втрата на заміні F1+F4 = 24 000 + 160 000 = 184 000 грн замість 400 000+)
        self.assertEqual(r_fwd["обрано_за_полем"]["F2"].crop, "Кукурудза")
        self.assertEqual(r_fwd["обрано_за_полем"]["F3"].crop, "Кукурудза")
        self.assertEqual(r_fwd["обрано_за_полем"]["F1"].crop, "Соя")
        self.assertEqual(r_fwd["обрано_за_полем"]["F4"].crop, "Пшениця озима")
        self.assertLessEqual(r_fwd["структура_посівів_відс"].get("Кукурудза", 0.0), 40.0 + 1e-6)
        self.assertEqual(r_fwd["зведення_портфеля"]["сумарна_ціна_поступок_грн"], 184000.0)
        # Повна інваріантність до порядку полів
        self.assertEqual(
            {k: v.package_id for k, v in r_fwd["обрано_за_полем"].items()},
            {k: v.package_id for k, v in r_rev["обрано_за_полем"].items()},
        )

    def test_02_crop_min_max_quotas_and_horse_sacrifice(self) -> None:
        fields = {
            f"P{i}": {
                "field_name": f"Поле-{i}",
                "area_ha": 50.0,
                "packages": [
                    _cand(f"C{i}", "Кукурудза", margin=17000, cost=23000, score=0.86),
                    _cand(f"S{i}", "Соя", margin=14500 + i * 100, cost=16000, score=0.79),
                    _cand(f"W{i}", "Пшениця озима", margin=13500, cost=15000, score=0.75),
                ],
            }
            for i in range(1, 5)
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            fields,
            farm_preset="максимум_маржі",
            обмеження={
                "макс_частка_культури": None,
                "квоти_культур": {
                    "Кукурудза": {"max_ha": 100.0},
                    "Пшениця озима": {"min_share": 0.25},
                },
            },
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        self.assertLessEqual(res["площа_за_культурою_га"].get("Кукурудза", 0.0), 100.0 + 1e-6)
        self.assertGreaterEqual(res["площа_за_культурою_га"].get("Пшениця озима", 0.0), 50.0 - 1e-6)
        self.assertGreaterEqual(len(res["жертва_коня"]), 2)
        for sac in res["жертва_коня"]:
            self.assertIsNotNone(sac["ціна_поступки_поля_грн"])
            self.assertIn("квота", sac["виграш_господарства"].lower())

    def test_03_budget_ceiling_constraint(self) -> None:
        fields = {
            "A": {"field_name": "Альфа", "area_ha": 100.0, "packages": [
                _cand("AC", "Кукурудза", margin=18000, cost=26000, score=0.88),
                _cand("AS", "Соя", margin=15000, cost=16000, score=0.78),
            ]},
            "B": {"field_name": "Бета", "area_ha": 100.0, "packages": [
                _cand("BC", "Кукурудза", margin=19000, cost=26000, score=0.90),
                _cand("BS", "Соя", margin=12000, cost=16000, score=0.70),
            ]},
        }
        # Загальні витрати на дві кукурудзи = 5.2 млн; ліміт 4.3 млн -> має перевести дешевшу в поступці "Альфа" на Сою (2.6 + 1.6 = 4.2 млн <= 4.3 млн)
        res = ПМілп.оптимізувати_портфель_мілп(
            fields,
            farm_preset="максимум_маржі",
            обмеження={"макс_частка_культури": None, "ліміт_бюджету_грн": 4_300_000.0},
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        self.assertEqual(res["обрано_за_полем"]["A"].crop, "Соя")
        self.assertEqual(res["обрано_за_полем"]["B"].crop, "Кукурудза")
        self.assertLessEqual(res["зведення_портфеля"]["сумарні_витрати_грн"], 4_300_000.0)
        self.assertLessEqual(res["завантаження_ресурсів"]["бюджет"]["факт_грн"], 4_300_000.0)

    def test_04_machinery_window_and_dryer_throughput_constraints(self) -> None:
        # 1. Перевірка розрахунку лімітів техніки лише з реального парку
        self.assertIsNone(ПМілп.обчислити_ліміти_техніки_з_парку([]))
        mach_limits = ПМілп.обчислити_ліміти_техніки_з_парку([
            {"kind": "сівалка", "name": "Horsch Maestro", "productivity_ha_day": 10.0},
            {"kind": "комбайн", "name": "Lexion 770", "productivity_ha_day": 8.0},
        ])
        self.assertEqual(mach_limits["весняна_сівба_га"], 120.0)
        self.assertEqual(mach_limits["пізні_жнива_га"], 144.0)

        # 2. Три поля по 100 га: весняна сівба <= 200 га І сушарка <= 900 т вологого зерна
        fields = {
            f"M{i}": {"field_name": f"Маш-{i}", "area_ha": 100.0, "packages": [
                _cand(f"MC{i}", "Кукурудза", margin=18000, cost=25000, score=0.88, wet_tonnes=850.0),
                _cand(f"MS{i}", "Соя", margin=14000, cost=17000, score=0.78, wet_tonnes=0.0),
                _cand(f"MW{i}", "Пшениця озима", margin=13500 + i * 200, cost=16000, score=0.76, wet_tonnes=0.0),
            ]}
            for i in range(1, 4)
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            fields,
            farm_preset="максимум_маржі",
            обмеження={
                "макс_частка_культури": None,
                "ліміти_техніки": {"весняна_сівба_га": 200.0},
                "потужність_сушарки_т_добу": 45.0,
                "днів_роботи_сушарки": 20,  # 900 т/сезон -> поміститься максимум 1 кукурудза (850 т)!
            },
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        self.assertLessEqual(res["завантаження_ресурсів"]["техніка"]["весняна_сівба"]["факт_га"], 200.0)
        self.assertLessEqual(res["завантаження_ресурсів"]["сушарка"]["факт_вологого_зерна_т"], 900.0)
        self.assertEqual(res["площа_за_культурою_га"].get("Кукурудза", 0.0), 100.0)
        self.assertGreaterEqual(res["площа_за_культурою_га"].get("Пшениця озима", 0.0), 100.0)

    def test_05_infeasible_constraints_honest_slack_diagnosis(self) -> None:
        fields = {
            f"I{i}": {"field_name": f"Немож-{i}", "area_ha": 100.0, "packages": [
                _cand(f"IC{i}", "Кукурудза", margin=16000, cost=25000, score=0.82),
                _cand(f"IS{i}", "Соя", margin=14000, cost=20000, score=0.77),
            ]}
            for i in range(1, 4)
        }
        # Неможливий бюджет 1 млн (мінімум 6 млн) + суперечливі квоти
        res = ПМілп.оптимізувати_портфель_мілп(
            fields,
            farm_preset="максимум_маржі",
            обмеження={
                "макс_частка_культури": None,
                "квоти_культур": {"Кукурудза": {"min_share": 0.70}, "Соя": {"min_share": 0.50}},
                "ліміт_бюджету_грн": 1_000_000.0,
            },
        )
        self.assertEqual(res["статус_оптимізації"], "нерозвязні_обмеження")
        self.assertTrue(len(res["порушені_обмеження"]) >= 1)
        self.assertTrue(all(
            {"тип", "обмеження", "ліміт", "факт", "перевищення_або_дефіцит", "одиниця"}.issubset(v.keys())
            for v in res["порушені_обмеження"]
        ))

    def test_06_honest_unknown_area_none_and_missing_prices(self) -> None:
        fields = {
            "G1": {"field_name": "Відоме-1", "area_ha": 60.0, "packages": [
                _cand("G1_C", "Кукурудза", margin=None, cost=None, score=0.85, wet_tonnes=None),
                _cand("G1_S", "Соя", margin=None, cost=None, score=0.78, wet_tonnes=None),
            ]},
            "G2": {"field_name": "Відоме-2", "area_ha": 40.0, "packages": [
                _cand("G2_C", "Кукурудза", margin=15000, cost=22000, score=0.83, wet_tonnes=320.0),
            ]},
            "G_NONE": {"field_name": "Без-Площі", "area_ha": None, "packages": [
                _cand("GN_C", "Кукурудза", margin=16000, cost=22000, score=0.85),
            ]},
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            fields,
            farm_preset="збалансований",
            обмеження={
                "макс_частка_культури": None,
                "квоти_культур": {"Кукурудза": {"max_ha": 50.0}},  # Змусить G1 піти на Сою без ціни
                "ліміт_бюджету_грн": 2_000_000.0,
            },
        )
        self.assertEqual(res["загальна_площа_га"], 100.0)
        self.assertEqual([x["field_id"] for x in res["поля_без_площі_не_враховано"]], ["G_NONE"])
        # Закон «немає даних ≠ 0»: без цін не вигадуємо різницю чи поступку!
        self.assertIsNone(res["зведення_портфеля"]["оптимізована_різниця_грн"])
        self.assertIsNone(res["зведення_портфеля"]["сумарні_витрати_грн"])
        self.assertGreaterEqual(len(res["жертва_коня"]), 1)
        self.assertIsNone(res["жертва_коня"][0]["ціна_поступки_поля_грн"])
        self.assertTrue(any("бракує повних цін" in w for w in res["попередження"]))

    def test_07_four_owner_presets_and_json_serializable(self) -> None:
        fields = {
            "X1": {"field_name": "Тест-Х1", "area_ha": 100.0, "packages": [
                {
                    "ід_пакета": "RISK_HIGH_MARGIN",
                    "назва_пакета": "Ризикова Кукурудза",
                    "культура_сезону": "Кукурудза",
                    "очікувана_маржа_сер_грн_га": 22000.0,
                    "витрати_усього_грн_га": 27000.0,
                    "осі_власника_3": {"гроші": 0.95, "стабільність": 0.30, "потенціал": 0.35},
                    "пік_ризику_3_погод": 0.70,
                },
                {
                    "ід_пакета": "SAFE_HEALTH",
                    "назва_пакета": "Стійкий Горох",
                    "культура_сезону": "Горох",
                    "очікувана_маржа_сер_грн_га": 12000.0,
                    "витрати_усього_грн_га": 14000.0,
                    "осі_власника_3": {"гроші": 0.45, "стабільність": 0.92, "потенціал": 0.95},
                    "пік_ризику_3_погод": 0.12,
                },
            ]},
        }
        chosen_by_preset: dict[str, str] = {}
        for pr in КП.ПРЕСЕТИ_ГОСПОДАРСТВА:
            res = ПМілп.оптимізувати_портфель_мілп(fields, farm_preset=pr, обмеження={"макс_частка_культури": None})
            self.assertEqual(res["статус_оптимізації"], "оптимально")
            chosen_by_preset[pr] = res["обрано_за_полем"]["X1"].package_id
            # Уся JSON-проекція серіалізується без помилок
            self.assertTrue(json.dumps({k: v for k, v in res.items() if k != "обрано_за_полем"}, ensure_ascii=False))

        self.assertEqual(chosen_by_preset["максимум_маржі"], "RISK_HIGH_MARGIN")
        self.assertEqual(chosen_by_preset["мінімум_ризику_в_посуху"], "SAFE_HEALTH")
        self.assertEqual(chosen_by_preset["оздоровлення_поля"], "SAFE_HEALTH")

    def test_08_manager_end_to_end_farm_portfolio(self) -> None:
        mems = [
            _make_memory("E1", "Поле-Е1", 50.0, prev_crop="Соя"),
            _make_memory("E2", "Поле-Е2", 50.0, prev_crop="Пшениця озима"),
            _make_memory("E3", "Поле-Е3", 50.0, prev_crop="Соняшник"),
            _make_memory("E4", "Поле-Е4", 50.0, prev_crop="Соя"),
        ]
        mgr = МП.МенеджерПланування(extra_kwargs={"farm_resources": _TEST_RESOURCES})
        res = mgr.спланувати_господарство(
            mems,
            target_season=2027,
            farm_preset="збалансований",
            макс_частка_культури=0.50,
        )
        self.assertEqual(res["рушій_оптимізації"], "scipy_highs_milp")
        self.assertIn(res["статус_оптимізації"], ("оптимально", "нерозвязні_обмеження"))
        self.assertEqual(res["усього_полів"], 4)
        self.assertAlmostEqual(res["загальна_площа_га"], 200.0, places=1)
        for pct in res["структура_посівів_відс"].values():
            self.assertLessEqual(pct, 50.1)
        self.assertIn("квоти_культур", res["завантаження_ресурсів"])
        self.assertIn("зведення_портфеля", res)
        # `_norm_ctx_by_field` — внутрішній кеш контексту (сирі об'єкти `ПланКонтекстПоля`,
        # Хвиля 17), навмисно не серіалізується; у видачу (`шлюз_і_черга.py`) йде лише `summary`.
        res_public = {k: v for k, v in res.items() if not k.startswith("_")}
        self.assertTrue(json.dumps(res_public, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
