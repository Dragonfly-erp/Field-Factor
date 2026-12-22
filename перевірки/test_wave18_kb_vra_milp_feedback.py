# -*- coding: utf-8 -*-
"""Хвиля 18: Кроки 5.1 (pH ↔ форма + Rader SI), 5.2 (VRA-бюджет + діагностика водного балансу),
6 (багаторічний портфель + HiGHS time_limit/масштабування), 7 (Прогноз → Факт)."""
from __future__ import annotations

import hashlib
import os
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import бюджет_варіанти as БВ
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import живлення_лп as ЖЛп
from app.core.мозок import контекст_плану as КП
from app.core.мозок import навчання_сезону as НС
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import портфель_мілп as ПМілп


def _атом(k: str, v) -> ПМ.AtomRecord:
    return ПМ.AtomRecord(k, v, "known", "2026-08-01", "2026-08-01", "fact", "test_w18")


def _памʼять(*, зони: list[dict] | None = None, daily_weather: dict | None = None) -> ПМ.FieldMemoryView:
    soil_zones = (
        [
            {
                "zone_id": "z1",
                "name": "Зона 1",
                "area_ha": 100.0,
                "pH_H2O": 5.5,
                "P2O5_mg_kg": 80.0,
                "K2O_mg_kg": 90.0,
                "OM_pct": 3.0,
                "S_mg_kg": 8.0,
                "texture_class": "суглинок",
            }
        ]
        if зони is None
        else зони
    )
    return ПМ.FieldMemoryView(
        organization_id="w18-org",
        farm_name="Тест Х18",
        field_id="w18-field-1",
        field_name="Поле Х18",
        season=2026,
        as_of_date="2026-12-22",
        memory_revision=1,
        area_ha=100.0,
        atoms={
            "passport.crop_last": _атом("passport.crop_last", "Пшениця озима"),
            "soil.ph_h2o": _атом("soil.ph_h2o", 5.5),
            "soil.om_pct": _атом("soil.om_pct", 3.0),
        },
        crop_history={2024: "Соя", 2025: "Кукурудза", 2026: "Пшениця озима"},
        yield_history={
            2024: {"crop": "Соя", "yield_t_ha": 2.7},
            2025: {"crop": "Кукурудза", "yield_t_ha": 8.6},
            2026: {"crop": "Пшениця озима", "yield_t_ha": 6.0},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=soil_zones,
        soil_raw_for_core={"pH_H2O": 5.5, "OM_pct": 3.0},
        daily_weather_for_core=daily_weather or {},
        weather_summary={"normal_rain_mm": 260.0, "window_rain_mm": 260.0},
        satellite_for_core={},
        farm_prices={},
    )


class TestWave18Step51PhAndRader(unittest.TestCase):
    def _catalog(self) -> list[dict]:
        return [
            {
                "rec_id": "f_am_sulf",
                "назва": "Сульфат амонію",
                "форма": "тверде",
                "n_відс": 21.0,
                "s_відс": 24.0,
                "сольовий_індекс": 69.0,
                "еквівалент_caco3_кг_100кг": -110.0,
                "розчинність_г_л": 754.0,
            },
            {
                "rec_id": "f_can",
                "назва": "Кальцієва селітра",
                "форма": "тверде",
                "n_відс": 21.0,
                "s_відс": 24.0,
                "сольовий_індекс": 53.0,
                "еквівалент_caco3_кг_100кг": 20.0,
                "розчинність_г_л": 1200.0,
            },
            {
                "rec_id": "f_map",
                "назва": "Амофос MAP 11-52",
                "форма": "тверде",
                "n_відс": 11.0,
                "p2o5_відс": 52.0,
                "сольовий_індекс": 34.2,
                "еквівалент_caco3_кг_100кг": -65.0,
                "розчинність_г_л": 370.0,
            },
        ]

    def test_ph_prefers_alkaline_on_acid_and_acidic_on_alkaline(self) -> None:
        cat = [ЖВ._нормалізувати_запис_добрива(x) for x in self._catalog()]
        res_map = {
            "f_am_sulf": {"price_uah_t": 15000.0, "stock_t": 0.0, "contract_t": 0.0},
            "f_can": {"price_uah_t": 15000.0, "stock_t": 0.0, "contract_t": 0.0},
            "f_map": {"price_uah_t": 30000.0, "stock_t": 0.0, "contract_t": 0.0},
        }
        b_acid = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat, res_map=res_map, op_rates=[], area_ha=100.0,
            strategy_name="Достатність", n_goal=60.0, p_goal=30.0, k_goal=None, s_goal=20.0, zn_goal=None,
            спосіб_внесення="sow_1fert", стеля_n=100.0, ph_h2o=5.2,
        )
        b_alk = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat, res_map=res_map, op_rates=[], area_ha=100.0,
            strategy_name="Достатність", n_goal=60.0, p_goal=30.0, k_goal=None, s_goal=20.0, zn_goal=None,
            спосіб_внесення="sow_1fert", стеля_n=100.0, ph_h2o=7.7,
        )
        self.assertEqual(b_acid["ph_пріоритет_форми"], "уникати_підкислення")
        self.assertEqual(b_alk["ph_пріоритет_форми"], "допустиме_підкислення_лужний")
        prods_acid = {o["rec_id"] for o in b_acid["кошик_добрив"]}
        prods_alk = {o["rec_id"] for o in b_alk["кошик_добрив"]}
        self.assertIn("f_can", prods_acid)
        self.assertIn("f_am_sulf", prods_alk)
        # Обидва кошики тримають стелю N <= 100
        self.assertLessEqual(b_acid["сума_елементів_кг_га"]["N"], 100.0)
        self.assertLessEqual(b_alk["сума_елементів_кг_га"]["N"], 100.0)
        # Сольовий індекс Rader в борозну пораховано
        self.assertIsNotNone(b_acid["сіль_індекс_rader_в_рядку"])
        self.assertIn(b_acid["статус_сольового_ризику"], ("низький", "помірний", "високий"))
        self.assertIsNotNone(b_acid["підкислення_кошика_caco3_кг_га"])

    def test_missing_rader_and_acid_are_honest_none(self) -> None:
        cat = [ЖВ._нормалізувати_запис_добрива({"rec_id": "u1", "назва": "Карбамід", "форма": "тверде", "n_відс": 46.0})]
        b = ЖЛп.оптимізувати_кошик_добрив_лп(
            catalog=cat, res_map={}, op_rates=[], area_ha=100.0,
            strategy_name="Достатність", n_goal=50.0, p_goal=None, k_goal=None, s_goal=None, zn_goal=None,
            стеля_n=100.0, ph_h2o=None,
        )
        self.assertIsNone(b["підкислення_кошика_caco3_кг_га"])
        self.assertIsNone(b["сіль_індекс_rader_в_рядку"])
        self.assertEqual(b["статус_сольового_ризику"], "немає_даних")
        self.assertIsNone(b["ph_пріоритет_форми"])

    def test_enrich_from_knowledge_db_is_read_only(self) -> None:
        db_p = pathlib.Path(os.environ.get("FF_KNOWLEDGE_DB") or (ROOT.parent / "FieldFactor" / "робота" / "_база_знань" / "знання.sqlite"))
        if not db_p.is_file():
            self.skipTest("знання.sqlite недоступна")
        sha_before = hashlib.sha256(db_p.read_bytes()).hexdigest()
        items = [{"rec_id": "добрива-07eff601bbf9", "назва": "Амофос MAP 11-52", "сольовий_індекс": None, "підкислення": None, "еквівалент_caco3_кг_100кг": None, "розчинність_г_л": None}]
        enriched = ЖВ._збагатити_добрива_з_бази_знань(items)
        sha_after = hashlib.sha256(db_p.read_bytes()).hexdigest()
        self.assertEqual(sha_before, sha_after)
        self.assertEqual(enriched[0]["сольовий_індекс"], 34.2)
        self.assertEqual(enriched[0]["еквівалент_caco3_кг_100кг"], -65.0)


class TestWave18Step52VraBudgetAndWaterBalance(unittest.TestCase):
    def test_vra_budget_single_zone_and_multi_zone_non_additive(self) -> None:
        mem = _памʼять()
        ctx1 = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx1.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        r1 = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx1)
        vb1 = r1["варіанти"][0]["рішення_етапу"]["бюджет_по_зонах_vra"]
        self.assertEqual(vb1["статус"], "немає_карти_зон")
        self.assertEqual(vb1["зони"], [])
        self.assertIsNone(vb1["економія_грн_га"])
        self.assertTrue(vb1["неадитивно_з_різницею"])

        ctx2 = КП.ПланКонтекстПоля(field_id=mem.field_id, season=2027, weather_scenario="нормальний")
        ctx2.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        ctx2.опублікувати_стик(
            "operations_resources_money",
            {
                "vra_zones_summary": {
                    "vra_доступно": True,
                    "статус": "готово_до_карти_завдання",
                    "кількість_зон": 2,
                    "зони": [{"зона": "З1", "площа_га": 50.0, "вартість_грн_га": 4000.0}, {"зона": "З2", "площа_га": 50.0, "вартість_грн_га": 5000.0}],
                    "середньозважена_вартість_грн_га": 4500.0,
                    "економія_vra_проти_рівномірного_грн_га": 350.0,
                }
            },
            status="known", owner_stage="живлення", version="1.0",
        )
        r2 = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx2)
        vb2 = r2["варіанти"][0]["рішення_етапу"]["бюджет_по_зонах_vra"]
        self.assertEqual(vb2["статус"], "пораховано")
        self.assertEqual(vb2["кількість_зон"], 2)
        self.assertEqual(vb2["середньозважена_вартість_грн_га"], 4500.0)
        self.assertEqual(vb2["економія_грн_га"], 350.0)
        self.assertEqual(vb2["економія_грн"], 35000.0)
        self.assertTrue(vb2["неадитивно_з_різницею"])

        # Переконуємось, що економія VRA НЕ додана до очікуваної Різниці чи три_погоди
        self.assertEqual(
            r1["варіанти"][0]["рішення_етапу"]["три_погоди"],
            r2["варіанти"][0]["рішення_етапу"]["три_погоди"],
        )

    def test_water_balance_diagnostic_does_not_alter_budget(self) -> None:
        dw = {
            f"2026-{m:02d}-{d:02d}": {"ET0": 3.5, "rain_mm": 1.2 if d % 3 == 0 else 0.0}
            for m in (4, 5, 6, 7, 8)
            for d in range(1, 29)
        }
        mem_no = _памʼять(daily_weather={})
        mem_yes = _памʼять(daily_weather=dw)
        c1 = КП.ПланКонтекстПоля(field_id=mem_no.field_id, season=2027, weather_scenario="нормальний")
        c1.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        c2 = КП.ПланКонтекстПоля(field_id=mem_yes.field_id, season=2027, weather_scenario="нормальний")
        c2.опублікувати_стик("crop_plan", {"crop_t": "Кукурудза"}, status="known", owner_stage="ротація", version="1.0")
        r_no = БВ.оцінити_бюджет_поля(mem_no, target_season=2027, cross_ctx=c1)
        r_yes = БВ.оцінити_бюджет_поля(mem_yes, target_season=2027, cross_ctx=c2)
        d_no = r_no["варіанти"][0]["рішення_етапу"]["діагностика_водного_балансу"]
        d_yes = r_yes["варіанти"][0]["рішення_етапу"]["діагностика_водного_балансу"]
        self.assertFalse(d_no["входить_у_суму_бюджету"])
        self.assertFalse(d_yes["входить_у_суму_бюджету"])
        self.assertEqual(d_no["статус"], "недостатньо_даних")
        self.assertEqual(
            r_no["варіанти"][0]["рішення_етапу"]["три_погоди"],
            r_yes["варіанти"][0]["рішення_етапу"]["три_погоди"],
        )


class TestWave18Step6MultiYearMilp(unittest.TestCase):
    def test_milp_3y_constraints_scaling_and_note(self) -> None:
        def _pkg(pid: str, c1: str, c2: str, c3: str, margin: float) -> dict:
            return {
                "ід_пакета": pid,
                "назва_пакета": f"{c1}-{c2}-{c3}",
                "культура_сезону": c1,
                "план_3_роки": [c1, c2, c3],
                "осі_власника_3": {"гроші": 0.7, "стабільність": 0.6, "потенціал": 0.6},
                "різниця_норм_грн_га": margin,
                "cost_uah_ha": 20000.0,
            }

        cands = {
            f"f{i}": {
                "field_name": f"Поле {i}",
                "area_ha": 3500.0,  # великі площі (> 10 000 га разом) для перевірки нормалізації масштабів
                "packages": [
                    _pkg(f"p{i}_corn", "Кукурудза", "Соя", "Пшениця озима", 16000.0),
                    _pkg(f"p{i}_soy", "Соя", "Пшениця озима", "Кукурудза", 14500.0),
                    _pkg(f"p{i}_wheat", "Пшениця озима", "Кукурудза", "Соя", 13000.0),
                ],
            }
            for i in range(1, 4)
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            cands,
            farm_preset="максимум_маржі",
            обмеження={"макс_частка_культури": 0.40},
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        self.assertEqual(res["примітка_цін_3р"], "поточний орієнтир цін, не прогноз")
        s3 = res["структура_посівів_3_роки_відс"]
        self.assertEqual(set(s3.keys()), {"рік_1", "рік_2", "рік_3"})
        for yr_k, shares in s3.items():
            for sh in shares.values():
                self.assertLessEqual(sh, 40.1, f"{yr_k} порушує стелю 40%: {shares}")


class TestWave18Step7FeedbackLoop(unittest.TestCase):
    def test_explain_next_advice_change_without_auto_rule_mutation(self) -> None:
        mem = _памʼять()
        out = НС.пояснити_зміну_наступної_поради_від_факту(
            mem,
            {
                "season": 2026,
                "actual_crop": "Соняшник",
                "actual_yield_t_ha": 3.1,
                "used_ai_ids": ["імазамокс"],
            },
            target_season=2027,
        )
        self.assertFalse(out["автозміна_правил_власника"])
        self.assertFalse(out["автокорекція_c_N"])
        self.assertTrue(out["змінені_факти_пам_яті"])
        self.assertTrue(out["зміни_порад"])
        stages = {x["етап"] for x in out["зміни_порад"]}
        self.assertIn("S1 Ротація", stages)
        self.assertIn("S4 Захист", stages)
        # Оригінальна пам'ять не мутувалась
        self.assertEqual(mem.crop_history[2026], "Пшениця озима")


if __name__ == "__main__":
    unittest.main()
