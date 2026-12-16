# -*- coding: utf-8 -*-
"""Фаза 2 (16.12.2026): Тести солвера «5. Обробіток» (`обробіток_варіанти.py`),
4 законів Власника (`ВЛ-ОБРОБІТОК-*`), 3 великих видів обробітку, 3 варіантів (А · Б · С),
чесних тарифів робіт (`farm_operation_rate` / поза бюджетом DEC-145), завантаженості техніки та крос-солверного мосту."""
from __future__ import annotations

import copy
import unittest
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import обробіток_варіанти as ОВар
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import радари_етапів as РЕ


def _атом(key: str, val: Any, season: int = 2026) -> ПМ.AtomRecord:
    return ПМ.AtomRecord(
        atom_key=key,
        value=val,
        status="known",
        unit="",
        date_event=f"{season}-09-10",
        date_known=f"{season}-09-10",
        source_kind="consultant",
        source_ref="test_phase2",
    )


def _поле_обробітку(
    *,
    field_id: str = "field-till-1",
    clay: float | None = 11.0,
    cec: float | None = 7.4,
    ph: float | None = 5.3,
    bd: float | None = None,
    crop_history: dict[int, str] | None = None,
    extra_atoms: dict[str, Any] | None = None,
) -> ПМ.FieldMemoryView:
    hist = crop_history if crop_history is not None else {2024: "Ріпак озимий", 2025: "Пшениця озима", 2026: "Кукурудза"}
    atoms: dict[str, ПМ.AtomRecord] = {}
    if ph is not None:
        atoms["soil.ph_h2o"] = _атом("soil.ph_h2o", ph)
    for k, v in (extra_atoms or {}).items():
        atoms[k] = _атом(k, v)

    zones = []
    if clay is not None or cec is not None or ph is not None:
        z: dict[str, Any] = {
            "зона": "1",
            "площа_га": 94.0,
            "pH": ph if ph is not None else 6.1,
            "pH_H2O": ph if ph is not None else 6.1,
            "pH_буф": 5.9 if (ph or 6.1) < 5.6 else 6.7,
            "CEC": cec,
            "clay_pct": clay,
            "P_bray": 22.0,
            "K": 140.0,
            "OM": 2.4,
        }
        if bd is not None:
            z["щільність_г_см3"] = bd
        zones.append(z)

    return ПМ.FieldMemoryView(
        organization_id="org-till-test",
        farm_name="Тест Агроінвест",
        field_id=field_id,
        field_name=f"Поле {field_id}",
        season=2026,
        as_of_date="2026-12-16",
        memory_revision=1,
        area_ha=94.0,
        atoms=atoms,
        crop_history=hist,
        yield_history={2025: {"yield_t_ha": 5.8}, 2026: {"yield_t_ha": 7.9}},
        peer_yields_by_year={2026: {"Кукурудза": [8.4, 8.9], "Соняшник": [3.1, 3.3], "Пшениця озима": [6.1, 6.4], "Ріпак озимий": [3.5, 3.7]}},
        peer_records_by_year={},
        soil_zones=zones,
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Соняшник": 17000, "Кукурудза": 7500, "Пшениця озима": 7500, "Ріпак озимий": 21000},
    )


class TestФаза2Обробіток(unittest.TestCase):
    def test_1_ворота_класу_ґрунту_ОБР121_легкий_проти_важкого(self) -> None:
        """На легкому ґрунті (clay=11%, CEC=7.4) оранка заборонена й відсутня серед рекомендованих; на важкому (clay=29%, CEC=23) — дозволена."""
        mem_light = _поле_обробітку(clay=11.0, cec=7.4)
        res_light = ОВар.оцінити_варіанти_обробітку(mem_light, target_season=2027, культура="Соняшник")

        self.assertEqual(res_light["контекст_поля"]["ґрунт"]["клас_ґрунту"], "легкий")
        self.assertFalse(res_light["контекст_поля"]["ґрунт"]["плуг_дозволено"])
        self.assertEqual(len(res_light["варіанти"]), 3)
        codes_light = [v["рішення_етапу"]["код_системи"] for v in res_light["варіанти"]]
        self.assertEqual(len(set(codes_light)), 3, "Усі 3 варіанти А/Б/С мають бути змістовно різними!")
        self.assertNotIn("plow", codes_light)
        self.assertTrue(any("Оборотна оранка" in x["система"] for x in res_light["чому_інші_відсіяні"]))

        # Якщо користувач примусово ставить оранку на легкому ґрунті — ворота її блокують законом Власника!
        res_forced_plow = ОВар.оцінити_варіанти_обробітку(
            mem_light,
            target_season=2027,
            культура="Соняшник",
            constraint_patch={"force_system": "plow"},
        )
        self.assertEqual(res_forced_plow["ворота"]["стан"], КР.НЕПРИДАТНО)
        self.assertTrue(any("ВЛ-ОБРОБІТОК-КЛАС-ҐРУНТУ" in b for b in res_forced_plow["варіанти"][0]["рішення_етапу"]["блокуючі_правила"]))

        # Важкий суглинок: плуг дозволений і присутній серед 3 варіантів без блокувань
        mem_heavy = _поле_обробітку(clay=29.0, cec=23.0, ph=6.5)
        res_heavy = ОВар.оцінити_варіанти_обробітку(mem_heavy, target_season=2027, культура="Соняшник")
        self.assertEqual(res_heavy["контекст_поля"]["ґрунт"]["клас_ґрунту"], "важкий")
        self.assertTrue(res_heavy["контекст_поля"]["ґрунт"]["плуг_дозволено"])
        codes_heavy = [v["рішення_етапу"]["код_системи"] for v in res_heavy["варіанти"]]
        self.assertIn("plow", codes_heavy)

    def test_2_закон_В11_глибоке_розпушування_лише_за_виміром_консультанта_при_ПВ(self) -> None:
        """Висока лабораторна щільність BD=1.72 або пенетрометр у сухому ґрунті НЕ вмикають глибоке розпушування; вимір при ПВ (2.7 МПа на 27 см) вмикає 31 см."""
        # 1) Лише лабораторна щільність 1.72 г/см³ — це підозра, не підстава!
        mem_bd_only = _поле_обробітку(clay=22.0, cec=17.0, ph=6.3, bd=1.72)
        res_bd = ОВар.оцінити_варіанти_обробітку(mem_bd_only, target_season=2027, культура="Кукурудза")
        self.assertFalse(res_bd["контекст_поля"]["ущільнення"]["доведено"])
        self.assertNotIn("subsoil", [v["рішення_етапу"]["код_системи"] for v in res_bd["варіанти"]])

        # 2) Пенетрометр 2.9 МПа, але у сухому ґрунті — відхиляється!
        mem_dry_pen = _поле_обробітку(
            clay=22.0,
            cec=17.0,
            ph=6.3,
            extra_atoms={
                "tillage.penetrometer_mpa": 2.9,
                "tillage.compacted_layer_cm": 27.0,
                "tillage.moisture_state": "сухий",
            },
        )
        res_dry_pen = ОВар.оцінити_варіанти_обробітку(mem_dry_pen, target_season=2027, культура="Кукурудза")
        self.assertFalse(res_dry_pen["контекст_поля"]["ущільнення"]["доведено"])
        self.assertTrue(any("сух" in r.lower() for r in res_dry_pen["контекст_поля"]["ущільнення"]["причини_відхилення"]))

        # 3) Пенетрометр 2.7 МПа при польовій вологоємності (ПВ) на глибині 27 см -> розблоковує підривання на 30..32 см (31 см)!
        mem_fc_pen = _поле_обробітку(
            clay=22.0,
            cec=17.0,
            ph=6.3,
            extra_atoms={
                "tillage.penetrometer_mpa": 2.7,
                "tillage.compacted_layer_cm": 27.0,
                "tillage.moisture_state": "ПВ",
            },
        )
        res_fc_pen = ОВар.оцінити_варіанти_обробітку(mem_fc_pen, target_season=2027, культура="Кукурудза")
        ущ = res_fc_pen["контекст_поля"]["ущільнення"]
        self.assertTrue(ущ["доведено"])
        self.assertEqual(ущ["рекомендована_глибина_розпушування_см"], 31)
        sub_vars = [v for v in res_fc_pen["варіанти"] if v["рішення_етапу"]["код_системи"] == "subsoil"]
        self.assertEqual(len(sub_vars), 1)
        self.assertEqual(sub_vars[0]["рішення_етапу"]["блокуючі_правила"], [])

    def test_3_закон_ОБР125_заробка_вапна_12_15_см_та_3_види_обробітку(self) -> None:
        """Коли S3 призначає вапно (1.5 т/га), кожен із 3 варіантів має заробку у 12–15 см (під плугом — окремим проходом) і розкладається на 3 види обробітку."""
        mem = _поле_обробітку(clay=26.0, cec=20.0, ph=5.1)
        res = ОВар.оцінити_варіанти_обробітку(
            mem,
            target_season=2027,
            культура="Соняшник",
            вапно_т_га=1.5,
        )
        self.assertTrue(res["контекст_поля"]["вапно_активне"])
        self.assertEqual(tuple(g["id"] for g in res["каталог_груп_3"]), ("основний", "допоміжний", "передпосівний"))

        for v in res["варіанти"]:
            ріш = v["рішення_етапу"]
            self.assertTrue(ріш["вапно_зароблено_12_15см"], f"Варіант {ріш['літера']} не заробив вапно у 12–15 см!")
            self.assertEqual(set(ріш["за_групами"].keys()), {"основний", "допоміжний", "передпосівний"})
            if ріш["код_системи"] == "plow":
                self.assertTrue(any(o["type_id"] == "aux_lime_incorp" and 12 <= o["глибина_см"] <= 15 for o in ріш["операції"]))

    def test_4_чесні_тарифи_робіт_навантаження_техніки_та_динамічна_мутація_правил_Власника(self) -> None:
        """Без тарифів вартість = None; із тарифами = точна сума; при off_budget=True = None ('поза бюджетом DEC-145'); мутація РеєстрПравилВласника змінює поведінку."""
        mem = _поле_обробітку(clay=11.0, cec=7.4, ph=6.0)

        # 1) Без op_rates та без farm_machines — жодних вигаданих цін чи завантаженості!
        res_no_rates = ОВар.оцінити_варіанти_обробітку(mem, target_season=2027, культура="Соняшник")
        v0 = res_no_rates["варіанти"][0]["рішення_етапу"]
        self.assertIsNone(v0["базова_вартість_грн_га"])
        self.assertEqual(v0["статус_ціни"], "тариф не вказано")
        self.assertIsNone(v0["завантаженість_техніки"]["пікове_завантаження_відс"])
        self.assertIsNone(res_no_rates["радар_ризиків"]["осі"]["навантаження_техніки"]["значення"])

        # 2) З тарифами робіт та технікою господарства — повна сума в грн/га, пальне в л/га та % завантаження парку
        op_rates = [
            {"operation": "Лущення стерні", "rate_uah_ha": 650.0, "fuel_l_ha": 6.5},
            {"operation": "Дискування мілке", "rate_uah_ha": 950.0, "fuel_l_ha": 9.5},
            {"operation": "Закриття вологи", "rate_uah_ha": 380.0, "fuel_l_ha": 3.5},
            {"operation": "Передпосівний компактор", "rate_uah_ha": 720.0, "fuel_l_ha": 7.5},
        ]
        machines = [
            {"name": "Case IH Magnum 340", "category": "tractor", "power_hp": 340},
            {"name": "Horsch Joker 8 RT", "category": "disc", "productivity_ha_day": 85.0},
            {"name": "Lemken Korund 8/900", "category": "cultivator", "productivity_ha_day": 95.0},
        ]
        res_priced = ОВар.оцінити_варіанти_обробітку(
            mem,
            target_season=2027,
            культура="Соняшник",
            op_rates=op_rates,
            farm_machines=machines,
        )
        vp = res_priced["варіанти"][0]["рішення_етапу"]
        self.assertEqual(vp["базова_вартість_грн_га"], 2700.0)
        self.assertEqual(vp["пальне_база_л_га"], 27.0)
        self.assertIsNotNone(vp["завантаженість_техніки"]["пікове_завантаження_відс"])
        self.assertIsNotNone(res_priced["радар_ризиків"]["осі"]["навантаження_техніки"]["значення"])

        # 3) Динамічне перемикання правила Власника `ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ` через `зі_рядків_бази` на позабюджетний режим DEC-145
        custom_reg = ПВ.РеєстрПравилВласника.зі_рядків_бази([
            {
                "rule_id": "ВЛ-ОБРОБІТОК-ОБЛІК-РОБІТ",
                "value": {"off_budget_default": True, "source_table": "farm_operation_rate"},
            }
        ])

        res_off = ОВар.оцінити_варіанти_обробітку(
            mem,
            target_season=2027,
            культура="Соняшник",
            op_rates=op_rates,
            реєстр_правил=custom_reg,
        )
        vo = res_off["варіанти"][0]["рішення_етапу"]
        self.assertTrue(vo["поза_бюджетом"])
        self.assertIsNone(vo["базова_вартість_грн_га"])
        self.assertIn("DEC-145", vo["статус_ціни"])

    def test_5_повний_пайплайн_S1_до_S5_і_крос_сигнал_стерні_пшениця_після_кукурудзи(self) -> None:
        """Пшениця озима після кукурудзи на суглинку отримує інтенсивну заробку стерні й публікує стики `residue_and_tillage_state` і `soil_moisture_profile`."""
        mem = _поле_обробітку(
            clay=24.0,
            cec=19.0,
            ph=6.4,
            crop_history={2024: "Соя", 2025: "Ріпак озимий", 2026: "Кукурудза"},
        )
        mgr = МПл.МенеджерПланування()
        прогін = mgr.прогнати_сценарій_поля(
            mem,
            target_season=2027,
            weather_scenario="нормальний",
            initial_patches={"ротація": {"force_crop": "Пшениця озима"}},
        )
        ctx = прогін["базовий_контекст"]
        self.assertIn(ctx.stage_statuses["обробіток"], ("ok", "partial"))
        self.assertEqual(tuple(ctx.stage_outputs["обробіток"]["радар_ризиків"]["осі"].keys()), РЕ.ОСІ_РАДАРА_1_РИЗИКІВ["обробіток"])
        res_coup = ctx.couplings["residue_and_tillage_state"].value
        self.assertEqual(res_coup["tillage_system"], "chisel")
        self.assertLessEqual(res_coup["surface_residue_pct"], 35)


if __name__ == "__main__":
    unittest.main()
