# -*- coding: utf-8 -*-
"""Фаза 3 (16.12.2026): Тести солвера «6. Збирання» (`збирання_варіанти.py`),
хронологічного календаря жнив і виявлення накладок, 3 варіантів («Власні · Власні+Наймані · На корені»),
законів Власника (`ВЛ-СУШІННЯ-*`, `ВЛ-ЗБИРАННЯ-*`), чесних тарифів та повного 6-крокового пайплайна `S1..S6`."""
from __future__ import annotations

import unittest
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import збирання_варіанти as ЗбВар
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import радари_етапів as РЕ


def _поле_збирання(
    *,
    field_id: str = "field-harv-1",
    area_ha: float = 390.0,
    yield_t: float = 3.2,
    crop_history: dict[int, str] | None = None,
) -> ПМ.FieldMemoryView:
    hist = crop_history or {2024: "Пшениця озима", 2025: "Ріпак озимий", 2026: "Кукурудза"}
    return ПМ.FieldMemoryView(
        organization_id="org-harv-test",
        farm_name="Тест Агроінвест",
        field_id=field_id,
        field_name=f"Поле {field_id}",
        season=2026,
        as_of_date="2026-12-16",
        memory_revision=1,
        area_ha=area_ha,
        atoms={},
        crop_history=hist,
        yield_history={2026: {"yield_t_ha": yield_t, "harvest_date": "2026-10-18", "harvest_moisture_pct": 18.8}},
        peer_yields_by_year={2026: {"Кукурудза": [8.5, 9.0], "Соняшник": [3.1, 3.3], "Пшениця озима": [6.2, 6.5]}},
        peer_records_by_year={},
        soil_zones=[{"зона": "1", "площа_га": area_ha, "pH": 6.2, "CEC": 15.0, "P_bray": 22.0, "K": 140.0, "OM": 2.5}],
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Соняшник": 17000, "Кукурудза": 7500, "Пшениця озима": 7500, "Ріпак озимий": 21000, "Соя": 18000},
    )


class TestФаза3Збирання(unittest.TestCase):
    def test_1_календар_жнив_від_озимих_до_пізніх_ярих_і_виявлення_накладок(self) -> None:
        """Календар сортує культури від озимих до пізніх ярих і знаходить накладки (Ріпак+Пшениця в липні, Соя+Соняшник у вересні)."""
        cal = ЗбВар.побудувати_календар_жнив_господарства(
            [
                {"культура": "Кукурудза", "площа_га": 680},
                {"культура": "Соняшник", "площа_га": 390},
                {"культура": "Пшениця озима", "площа_га": 540},
                {"культура": "Ріпак озимий", "площа_га": 265},
                {"культура": "Соя", "площа_га": 310},
            ],
            рік_плану=2027,
            сценарій_погоди="нормальний",
        )
        ordered = [r["ключ"] for r in cal["культури_календаря"]]
        self.assertEqual(ordered, ["ріпак", "пшениця", "соя", "соняшник", "кукурудза"])
        pairs = {(n["культура_1"], n["культура_2"]) for n in cal["накладки"]}
        self.assertIn(("Ріпак озимий", "Пшениця озима"), pairs)
        self.assertIn(("Соя", "Соняшник"), pairs)

    def test_2_три_варіанти_власні_проти_найманих_та_дата_звільнення_під_озимину(self) -> None:
        """Підсилення найманими комбайнами (Варіант Б) скорочує тривалість і дає раніше звільнення поля, ніж лише власні (А) та на корені (С)."""
        mem = _поле_збирання(area_ha=390.0, yield_t=3.2)
        machines = [
            {"name": "CLAAS Lexion 770", "category": "combine", "productivity_ha_day": 46.0, "fuel_l_ha": 16.5},
            {"name": "John Deere S780", "category": "combine", "productivity_ha_day": 48.0, "fuel_l_ha": 17.2},
        ]
        res = ЗбВар.оцінити_варіанти_збирання(
            mem,
            target_season=2027,
            культура="Соняшник",
            наступна_культура="Пшениця озима",
            farm_machines=machines,
            кампанія_культур=[
                {"культура": "Соя", "площа_га": 310},
                {"культура": "Соняшник", "площа_га": 390},
            ],
        )
        self.assertEqual(len(res["варіанти"]), 3)
        a, b, c = [v["рішення_етапу"] for v in res["варіанти"]]
        self.assertEqual([a["код_режиму"], b["код_режиму"], c["код_режиму"]], ["own_only", "own_plus_hired", "field_drydown"])
        self.assertLess(b["тривалість_діб"], a["тривалість_діб"])
        self.assertLess(b["дата_звільнення_поля"], a["дата_звільнення_поля"])
        self.assertGreater(b["запас_до_дедлайну_діб"], a["запас_до_дедлайну_діб"])
        self.assertGreater(c["втрати_перестою_відс"], b["втрати_перестою_відс"])

    def test_3_закони_Власника_сушіння_80_160_зерновоз_у_вологому_полі_та_чесні_тарифи(self) -> None:
        """Без тарифів робіт прямі витрати = None; сушіння береться з ВЛ-СУШІННЯ-*; зерновоз у вологому полі блокується; DEC-145 обнуляє в None."""
        mem = _поле_збирання(area_ha=120.0, yield_t=8.5)

        # 1) Без op_rates та без farm_machines -> прямі витрати = None, вісь конфлікт_комбайнів = None!
        res_empty = ЗбВар.оцінити_варіанти_збирання(mem, target_season=2027, культура="Кукурудза", урожай_т_га=8.5)
        a0 = res_empty["варіанти"][0]["рішення_етапу"]
        self.assertIsNone(a0["прямі_витрати_грн_га"])
        self.assertEqual(a0["вартість_сушіння_грн_га"], 3400.0)  # 8.5 т × (19.0 - 14.0)% × 80 грн/т·%
        self.assertIsNone(res_empty["радар_ризиків"]["осі"]["конфлікт_комбайнів"]["значення"])

        # 2) З тарифами робіт -> точна сума
        op_rates = [
            {"operation": "Збирання комбайном власне", "rate_uah_ha": 1500.0, "fuel_l_ha": 17.0},
            {"operation": "Підрядне збирання комбайном", "rate_uah_ha": 2900.0},
        ]
        res_priced = ЗбВар.оцінити_варіанти_збирання(
            mem, target_season=2027, культура="Кукурудза", урожай_т_га=8.5, op_rates=op_rates
        )
        ap = res_priced["варіанти"][0]["рішення_етапу"]
        self.assertIsNotNone(ap["прямі_витрати_грн_га"])
        self.assertGreater(ap["прямі_витрати_грн_га"], 4900.0)

        # 3) Закон Власника `ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ`: заїзд зерновоза у вологе поле блокується!
        res_wet = ЗбВар.оцінити_варіанти_збирання(
            mem,
            target_season=2027,
            культура="Кукурудза",
            сценарій_погоди="вологий",
            constraint_patch={"force_truck_in_field": True},
        )
        self.assertEqual(res_wet["ворота"]["стан"], КР.НЕПРИДАТНО)
        self.assertTrue(any("ВЛ-ЗБИРАННЯ-ВОЛОГИЙ-ҐРУНТ-ЗЕРНОВОЗ" in b for b in res_wet["варіанти"][0]["рішення_етапу"]["блокуючі_правила"]))

        # 4) Динамічна зміна ВЛ-СУШІННЯ-ВЛАСНА та DEC-145 через зі_рядків_бази
        custom_reg = ПВ.РеєстрПравилВласника.зі_рядків_бази([
            {"rule_id": "ВЛ-СУШІННЯ-ВЛАСНА", "value": 100},
            {"rule_id": "ВЛ-ЗБИРАННЯ-ОБЛІК-РОБІТ", "value": {"off_budget_default": True, "use_farm_operation_rate": True, "cleaning_uah_ton_pct": 31.0}},
        ])
        res_off = ЗбВар.оцінити_варіанти_збирання(
            mem, target_season=2027, культура="Кукурудза", урожай_т_га=8.5, op_rates=op_rates, реєстр_правил=custom_reg
        )
        self.assertTrue(res_off["варіанти"][0]["рішення_етапу"]["поза_бюджетом"])
        self.assertIsNone(res_off["варіанти"][0]["рішення_етапу"]["прямі_витрати_грн_га"])
        self.assertEqual(res_off["контекст_поля"]["тарифи_сушіння_власника"]["власна_грн_т_п"], 100.0)

    def test_4_повний_6кроковий_пайплайн_S1_до_S6_і_стик_harvest_and_release_window(self) -> None:
        """Усі 6 технологічних солверів S1..S6 живі, публікують `harvest_and_release_window` і 6 канонічних осей Радара 1."""
        mem = _поле_збирання(area_ha=94.0, yield_t=8.2)
        mgr = МПл.МенеджерПланування()
        прогін = mgr.прогнати_сценарій_поля(mem, target_season=2027, weather_scenario="нормальний")
        ctx = прогін["базовий_контекст"]
        for st in ("ротація", "посів", "живлення", "захист", "обробіток", "збирання"):
            self.assertIn(ctx.stage_statuses[st], ("ok", "partial"), f"Етап {st} має бути живим!")
        self.assertEqual(ctx.stage_statuses["бюджет"], "not_implemented")
        self.assertEqual(tuple(ctx.stage_outputs["збирання"]["радар_ризиків"]["осі"].keys()), РЕ.ОСІ_РАДАРА_1_РИЗИКІВ["збирання"])
        harv_coup = ctx.couplings["harvest_and_release_window"].value
        self.assertTrue(harv_coup.get("field_release_date"))


if __name__ == "__main__":
    unittest.main()
