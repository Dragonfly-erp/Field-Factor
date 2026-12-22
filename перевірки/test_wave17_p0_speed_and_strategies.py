# -*- coding: utf-8 -*-
"""Хвиля 17: тести 5 P0-фіксів чесних чисел, P1-уточнень, кешів швидкодії та 4 стратегій господарства (Крок 4)."""
from __future__ import annotations

import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core import матриця_ефективності as МЕ
from app.core.лічильник_ядра import мірило as МІР
from app.core.мозок import аудит_чисел_поля as АЧ
from app.core.мозок import бюджет_варіанти as БВ
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import захист_варіанти as ЗХВ
from app.core.мозок import збирання_варіанти as ЗБВ
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import обробіток_варіанти as ОБР
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import портфель_мілп as ПМілп
from app.core.мозок import посів_варіанти as ПСВ
from app.core.мозок import посів_підбір as ПП


def _атом(k: str, v) -> ПМ.AtomRecord:
    return ПМ.AtomRecord(k, v, "known", "2026-08-01", "2026-08-01", "fact", "test_w17")


def _тестова_памʼять(*, з_аналізом: bool = True, з_парком: bool = False) -> ПМ.FieldMemoryView:
    atoms = {
        "passport.crop_last": _атом("passport.crop_last", "Пшениця озима"),
        "soil.ph_h2o": _атом("soil.ph_h2o", 5.8),
        "soil.om_pct": _атом("soil.om_pct", 3.1),
        "weather.gdd10_sum": _атом("weather.gdd10_sum", 1320.0),
    }
    soil_zones = (
        [
            {
                "zone_id": "z1",
                "area_ha": 100.0,
                "pH_H2O": 5.8,
                "P2O5_mg_kg": 90.0,
                "K2O_mg_kg": 85.0,
                "OM_pct": 3.1,
                "S_mg_kg": 8.0,
                "texture_class": "суглинок",
            }
        ]
        if з_аналізом
        else []
    )
    return ПМ.FieldMemoryView(
        organization_id="w17-org",
        farm_name="Тестове господарство Х17",
        field_id="w17-test-field",
        field_name="Тестове поле Х17",
        season=2026,
        as_of_date="2026-12-21",
        memory_revision=1,
        area_ha=100.0,
        atoms=atoms,
        crop_history={2023: "Соняшник", 2024: "Соя", 2025: "Кукурудза", 2026: "Пшениця озима"},
        yield_history={
            2023: {"crop": "Соняшник", "yield_t_ha": 2.9},
            2024: {"crop": "Соя", "yield_t_ha": 2.6},
            2025: {"crop": "Кукурудза", "yield_t_ha": 8.4},
            2026: {"crop": "Пшениця озима", "yield_t_ha": 6.1},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=soil_zones,
        soil_raw_for_core={"pH_H2O": 5.8, "OM_pct": 3.1} if з_аналізом else {},
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={},
    )


class TestWave17P0Fixes(unittest.TestCase):
    def test_budget_missing_prices_honest_none_and_clean_title(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        res = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx)
        v0 = res["варіанти"][0]
        self.assertNotIn("DEC-145", v0["назва"])
        missing = v0["рішення_етапу"]["відсутні_ціни"]
        self.assertTrue(missing, "Без цін матеріалів missing_prices має бути непорожнім")
        self.assertIsNone(v0["гроші"]["базова_грн_га"], "При відсутніх цінах базова_грн_га має бути None")
        self.assertEqual(v0["гроші"]["без_ціни"], missing)
        wx3 = v0["рішення_етапу"]["три_погоди"]
        self.assertIsNone(wx3["сухий"]["можлива_закупівля_грн_га"], "Коли резерв невідомий, у сухий рік має бути None, не 0.0")
        self.assertIsNone(wx3["нормальний"]["можлива_закупівля_грн_га"])

    def test_protection_empty_slot_p5_is_none(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        res = ЗХВ.оцінити_варіанти_захисту(mem, target_season=2027, cross_ctx=ctx)
        slots = res["варіанти"][0]["рішення_етапу"]["заходи_5"]
        p5 = next((z for z in slots if z.get("id") == "p5"), None)
        if p5 and not p5.get("діючі_речовини"):
            self.assertIsNone(p5["вартість_грн_га"], "Порожній слот p5 має повертати None, а не 0.0")

    def test_harvest_honest_title_known_partial_and_clean_dryer_label(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        res = ЗБВ.оцінити_варіанти_збирання(mem, target_season=2027, cross_ctx=ctx)
        v0 = res["варіанти"][0]
        r0 = v0["рішення_етапу"]
        self.assertNotIn("Лише власні комбайни", v0["назва"])
        self.assertIn("не задано", v0["назва"])
        self.assertNotIn("ВЛ-СУШІННЯ-ВЛАСНА", r0["маршрут_сушіння_назва"])
        self.assertNotIn("ВЛ-СУШІННЯ-ЕЛЕВАТОР", r0["маршрут_сушіння_назва"])
        if r0.get("вартість_сушіння_грн_га") is not None:
            exp_known = round(float(r0["вартість_сушіння_грн_га"] or 0.0) + float(r0["вартість_очищення_грн_га"] or 0.0))
            self.assertIsNone(v0["гроші"]["базова_грн_га"])
            self.assertEqual(v0["гроші"]["базова_відома_частина_грн_га"], exp_known)

    def test_audit_reads_real_solver_keys(self) -> None:
        fake_pages = {
            "розбір_сезону": {"сила_поля": {"індекс_поля_I": 0.92}},
            "ротація_варіанти": {"варіанти": [{"рішення_етапу": {"культура_сезону": "Кукурудза"}}]},
            "посів_варіанти": {"варіанти": [{"рішення_етапу": {"сорт_гібрид": None, "сорт_кандидат_бд": "АМАРОС"}}]},
            "живлення_варіанти": {"варіанти": [{"рішення_етапу": {"вапно_перший_прохід_т_га": 0.81, "N_кг_га": 120}}]},
            "захист_варіанти": {"варіанти": [{"рішення_етапу": {"умовна_вартість_грн_га": 1450.0, "заходи_5": []}}]},
        }
        audit = АЧ.побудувати_таблицю_чисел_поля("ZH_01_172", fake_pages)
        by_label = {r["показник"]: r for r in audit["рядки"]}
        self.assertEqual(by_label["Обрана культура"]["значення"], "Кукурудза")
        self.assertEqual(by_label["Гібрид / сорт"]["значення"], "АМАРОС")
        self.assertAlmostEqual(float(by_label["Вапно (CaCO₃)"]["значення"]), 810.0, places=0)
        self.assertAlmostEqual(float(by_label["Можлива закупівля (за обстеженням поля)"]["значення"]), 1450.0, places=0)

    def test_sowing_reason_and_nutrition_mgo_and_tillage_clean_notes(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")

        sow_res = ПСВ.оцінити_варіанти_посіву(mem, target_season=2027, cross_ctx=ctx)
        sr0 = sow_res["варіанти"][0]["рішення_етапу"]
        if sr0["ціна_по_грн"] is None and sr0["вартість_посіву_грн_га"] is None:
            self.assertTrue(sr0["причина_не_пораховано"])

        nut_res = ЖВ.оцінити_варіанти_живлення(mem, target_season=2027, cross_ctx=ctx)
        nr0 = nut_res["варіанти"][0]["рішення_етапу"]
        if ((nr0.get("мікроелементи_і_mg") or {}).get("MgO_кг_га")) is None:
            self.assertIsNone(nr0["MgO_кг_га"], "Коли аналізу/потреби MgO немає, MgO_кг_га має бути None")

        til_res = ОБР.оцінити_варіанти_обробітку(mem, target_season=2027, cross_ctx=ctx)
        for v in til_res["варіанти"]:
            for op in v["рішення_етапу"].get("операції") or []:
                note = str(op.get("примітка") or op.get("note") or "")
                self.assertNotIn("ОБР-125", note)


class TestWave17PortfolioSpeedAndStrategies(unittest.TestCase):
    def test_portfolio_machinery_source_label_and_dryer(self) -> None:
        cands = {
            "f1": {
                "field_name": "Поле 1",
                "area_ha": 100.0,
                "packages": [{
                    "ід_пакета": "p1",
                    "назва_пакета": "Кукурудза",
                    "культура_сезону": "Кукурудза",
                    "осі_власника": {"гроші": 0.7, "стабільність": 0.6, "потенціал": 0.6},
                    "різниця_норм_грн_га": 15000.0,
                    "витрати_норм_грн_га": 22000.0,
                    "урожай_норм_т_га": 8.0,
                    "вологість_збирання_відс": 21.0,
                    "wet_tonnes": 800.0,
                }],
            }
        }
        res_empty = ПМілп.оптимізувати_портфель_мілп(cands, обмеження={"макс_частка_культури": 1.0})
        self.assertEqual(res_empty["джерело_техніки"], "не_задано")
        self.assertEqual(res_empty["завантаження_ресурсів"]["джерело_техніки"], "не_задано")

        res_test = ПМілп.оптимізувати_портфель_мілп(
            cands,
            обмеження={
                "макс_частка_культури": 1.0,
                "ліміти_техніки": {"весняна_сівба_га": 500.0},
                "потужність_сушарки_т_добу": 100.0,
                "днів_роботи_сушарки": 15,
                "джерело_техніки": "тестова техніка",
            },
        )
        self.assertEqual(res_test["джерело_техніки"], "тестова техніка")
        self.assertEqual(res_test["зведення_портфеля"]["джерело_техніки"], "тестова техніка")
        self.assertTrue(res_test["завантаження_ресурсів"]["сушарка"])

    def test_speed_caches_deterministic(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        c1 = ПП.порахувати_клімат_сівби(mem)
        c2 = ПП.порахувати_клімат_сівби(mem)
        self.assertEqual(c1, c2)
        self.assertIsNot(c1, c2)

        v1, p1 = МІР.клітинка("Кукурудза на зерно", 180.0, 5.8)
        v2, p2 = МІР.клітинка("Кукурудза на зерно", 180.0, 5.8)
        self.assertEqual((v1, p1), (v2, p2))
        self.assertIsNot(p1, p2)

        csv_p = ROOT / "пакети_даних" / "захист_ріпаку" / "матриця_ефективності.csv"
        if csv_p.is_file():
            r1 = МЕ._csv(str(csv_p))
            r2 = МЕ._csv(str(csv_p))
            self.assertEqual(r1, r2)
            self.assertIsNot(r1, r2)

    def test_four_presets_change_action_class_on_four_steps(self) -> None:
        mem = _тестова_памʼять(з_аналізом=True)
        sow_top, nut_top, nut_caps, til_top, hrv_top, bud_diff = {}, {}, {}, {}, {}, {}
        for pr in ("збалансований", "мінімум_ризику_в_посуху", "максимум_маржі", "оздоровлення_поля"):
            ctx = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний", farm_preset=pr)
            ctx.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")

            r_sow = ПСВ.оцінити_варіанти_посіву(mem, target_season=2027, cross_ctx=ctx)
            sow_top[pr] = r_sow["варіанти"][0]["рішення_етапу"]["стратегія"]

            r_nut = ЖВ.оцінити_варіанти_живлення(mem, target_season=2027, cross_ctx=ctx)
            nr0 = r_nut["варіанти"][0]["рішення_етапу"]
            nut_top[pr] = nr0["стратегія"]
            nut_caps[pr] = nr0["стеля_N_ЖВ040_кг_га"]

            r_til = ОБР.оцінити_варіанти_обробітку(mem, target_season=2027, cross_ctx=ctx)
            til_top[pr] = r_til["варіанти"][0]["рішення_етапу"]["код_системи"]

            r_hrv = ЗБВ.оцінити_варіанти_збирання(mem, target_season=2027, cross_ctx=ctx)
            hrv_top[pr] = r_hrv["варіанти"][0]["рішення_етапу"]["код_режиму"]

            r_bud = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx)
            bud_diff[pr] = r_bud["варіанти"][0]["рішення_етапу"]["три_погоди"]["нормальний"]["витрати_усього_грн_га"]

        # Посів: 4 різні стратегії на 4 пресетах
        self.assertEqual(sow_top["збалансований"], "Баланс")
        self.assertIn("Стабільний", sow_top["мінімум_ризику_в_посуху"])
        self.assertEqual(sow_top["максимум_маржі"], "Потенціал")
        self.assertIn("Оздоровлення", sow_top["оздоровлення_поля"])

        # Живлення: клас дій змінюється, стеля N НЕЗМІННА
        self.assertEqual(nut_top["збалансований"], "Достатність")
        self.assertEqual(nut_top["мінімум_ризику_в_посуху"], "Підтримання")
        self.assertEqual(nut_top["максимум_маржі"], "Підтримання")
        self.assertEqual(nut_top["оздоровлення_поля"], "Наростання")
        self.assertEqual(len(set(nut_caps.values())), 1, "Стеля азоту ЖВ-040 не має залежати від пресета")

        # Обробіток: різні класи обробітку
        self.assertEqual(til_top["оздоровлення_поля"], "plow")
        self.assertEqual(til_top["мінімум_ризику_в_посуху"], "shallow_disc")

        # Збирання: різні режими
        self.assertEqual(hrv_top["збалансований"], "own_only")
        self.assertEqual(hrv_top["максимум_маржі"], "field_drydown")
        self.assertEqual(hrv_top["оздоровлення_поля"], "own_plus_hired")
        self.assertEqual(hrv_top["мінімум_ризику_в_посуху"], "own_plus_hired")

        # Бюджет: пресети не створюють штучних витрат
        self.assertEqual(len(set(bud_diff.values())), 1)


if __name__ == "__main__":
    unittest.main()
