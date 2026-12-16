# -*- coding: utf-8 -*-
"""Хвиля 3А (§7.1.2): Автоматичні тести живих крос-солверних петель `СигналПерегляду`,
селективного перерахунку `STAGE_DAG`, чесних адаптерів Хвилі 3Б (`"не реалізовано"`) та захисту від циклів."""
from __future__ import annotations

import unittest
from typing import Any

from app.core import контракт_розвязувача as КР
from app.core.мозок import живлення_варіанти as ЖВар
from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВар
from app.core.мозок import розвязувач_база as РБ


def _атом(key: str, val: Any, season: int = 2026) -> ПМ.AtomRecord:
    return ПМ.AtomRecord(
        atom_key=key,
        value=val,
        status="known",
        unit="",
        date_event=f"{season}-05-15",
        date_known=f"{season}-05-15",
        source_kind="journal",
        source_ref="test_journal",
    )


def _память_поля_тест(
    *,
    field_id: str = "field-3a-1",
    crop_history: dict[int, str] | None = None,
    ph: float | None = 6.2,
    zzr_events: list[dict[str, Any]] | None = None,
) -> ПМ.FieldMemoryView:
    hist = crop_history if crop_history is not None else {2023: "Пшениця озима", 2024: "Ріпак озимий", 2025: "Кукурудза", 2026: "Горох"}
    atoms: dict[str, ПМ.AtomRecord] = {}
    if zzr_events is not None:
        atoms["protection.applications"] = _атом("protection.applications", zzr_events)
    if ph is not None:
        atoms["soil.ph_h2o"] = _атом("soil.ph_h2o", ph)
    zones = (
        [
            {
                "зона": "1",
                "площа_га": 100.0,
                "pH": ph,
                "pH_H2O": ph,
                "pH_буф": 6.1 if ph < 5.6 else 6.8,
                "P_bray": 18.0,
                "K": 135.0,
                "OM": 2.6,
                "CEC": 16.0,
                "S": 9.0,
                "Mg": 190.0,
                "Zn": 0.9,
                "B": 0.5,
            }
        ]
        if ph is not None
        else []
    )
    return ПМ.FieldMemoryView(
        organization_id="org-test-3a",
        farm_name="Тест Господарство 3А",
        field_id=field_id,
        field_name=f"Поле {field_id}",
        season=2026,
        as_of_date="2026-12-15",
        memory_revision=1,
        area_ha=100.0,
        atoms=atoms,
        crop_history=hist,
        yield_history={yr: {"yield_t_ha": 3.2} for yr in hist},
        peer_yields_by_year={2025: {"Кукурудза": [8.5, 9.0], "Пшениця озима": [6.2, 6.5], "Соняшник": [3.0, 3.2], "Соя": [2.8, 3.0], "Ріпак озимий": [3.4, 3.6]}},
        peer_records_by_year={},
        soil_zones=zones,
        soil_raw_for_core=None,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Кукурудза": 7500, "Пшениця озима": 7600, "Соняшник": 17500, "Соя": 18000, "Ріпак озимий": 21000, "Горох": 10500},
    )


class TestКросСолверСигналиХвиля3А(unittest.TestCase):
    def test_1_S4_до_S1_післядія_блокує_культуру_і_запускає_альтернативи_ротації(self) -> None:
        """S4 Захист -> S1 Ротація: післядія тріазинів/метрибузину при лужному pH 7.4 блокує ріпак/соняшник -> S1 дає 2–3 альтернативи."""
        mem = _память_поля_тест(
            field_id="alkaline-carryover",
            crop_history={2022: "Ріпак озимий", 2023: "Пшениця озима", 2024: "Ріпак озимий", 2025: "Кукурудза", 2026: "Горох"},
            ph=7.4,
            zzr_events=[
                {"ai_id": "метрибузин", "product": "Зенкор Ліквід", "season": 2026, "date_event": "2026-04-20", "date_known": "2026-04-20"},
                {"ai_id": "тербутилазин", "product": "Примекстра TZ Голд", "season": 2026, "date_event": "2026-04-15", "date_known": "2026-04-15"},
            ],
        )
        mgr = МПл.МенеджерПланування()
        # Форсуємо Ріпак озимий на базовій гілці, щоб перевірити блокуючий сигнал S4 -> S1
        прогін = mgr.прогнати_сценарій_поля(
            mem,
            target_season=2027,
            weather_scenario="сухий",
            initial_patches={"ротація": {"force_crop": "Ріпак озимий"}},
        )
        база_ctx = прогін["базовий_контекст"]
        self.assertEqual(база_ctx.stage_statuses["захист"], "blocked")
        s4_to_s1 = [s for s in база_ctx.active_signals if s.emitter_stage == "захист" and s.target_stage == "ротація"]
        self.assertGreaterEqual(len(s4_to_s1), 1)
        self.assertEqual(s4_to_s1[0].severity, "блокуючий_конфлікт")

        # Солвер S1 генерує 2–3 сумісні альтернативи, які проходять ворота післядії!
        альт_гілки = [b for b in прогін["гілки"][1:] if b[0].stage_statuses["захист"] != "blocked"]
        self.assertGreaterEqual(len(альт_гілки), 2, "Має бути згенеровано щонайменше 2 розблоковані альтернативні гілки")
        for b_ctx, _, _ in альт_гілки:
            new_crop = b_ctx.couplings["crop_plan"].value["crop_t"]
            self.assertNotEqual(new_crop, "Ріпак озимий")

    def test_2_S4_до_S2_підбір_стійкого_сорту_з_сорти_json_і_селективний_DAG(self) -> None:
        """S4 Захист -> S2 Посів: високий ризик ШО на соняшнику/пшениці -> S2 підбирає стійкий сорт із `сорти.json`, а S1 НЕ перераховується."""
        mem = _память_поля_тест(
            field_id="sunflower-sclerotinia-orobanche",
            crop_history={2023: "Соняшник", 2024: "Соя", 2025: "Ріпак озимий", 2026: "Пшениця озима"},
            ph=6.4,
            zzr_events=[],
        )
        mgr = МПл.МенеджерПланування()
        прогін = mgr.прогнати_сценарій_поля(
            mem,
            target_season=2027,
            weather_scenario="сухий",
            initial_patches={"ротація": {"force_crop": "Соняшник"}},
        )
        база_ctx = прогін["базовий_контекст"]
        s4_to_s2 = [s for s in база_ctx.active_signals if s.emitter_stage == "захист" and s.target_stage == "посів"]
        self.assertGreaterEqual(len(s4_to_s2), 1)

        # Знаходимо гілку, де ціллю перегляду був етап `посів`
        гілки_посів = [
            (b_ctx, b_cnt)
            for b_ctx, b_cnt, _ in прогін["гілки"][1:]
            if any(log.get("target") == "посів" for log in b_ctx.negotiation_log)
        ]
        self.assertGreaterEqual(len(гілки_посів), 1)
        b_ctx, b_cnt = гілки_посів[0]

        # Селективний DAG-перерахунок: при перегляді `посів` етап `ротація` НЕ перераховується повторно (лічильник == 1)!
        first_log = b_ctx.negotiation_log[0]
        self.assertIn("ротація", first_log["не_перераховані_етапи_dag"])
        self.assertEqual(b_cnt["ротація"], 1)
        self.assertGreaterEqual(b_cnt["посів"], 2)
        self.assertGreaterEqual(b_cnt["захист"], 2)

        # Перевіряємо, що S2 підставив реальний сорт/гібрид із `сорти.json` або протруйник і знизив залишковий ризик ШО
        sow_val = b_ctx.couplings["canopy_and_sowing"].value
        self.assertTrue(sow_val.get("variety_rec_id") or sow_val.get("seed_treatment"))
        r_before = база_ctx.stage_outputs["захист"]["радар_ризиків"]["осі"]["залишковий_ризик_шо"]["значення"]
        r_after = b_ctx.stage_outputs["захист"]["радар_ризиків"]["осі"]["залишковий_ризик_шо"]["значення"]
        self.assertLessEqual(r_after, r_before)

    def test_3_S3_живлення_немікоризний_попередник_НП03_та_ЖВ006(self) -> None:
        """S3 Живлення <-> S2/S4: немікоризний попередник (ріпак -> кукурудза), правило НП-03 та несумісність вапна ЖВ-006."""
        # (а) Ріпак озимий (немікоризний!) перед Кукурудзою -> S3 емітує сигнал у S2 про стартовий бункер P+Zn
        mem_myco = _память_поля_тест(
            field_id="rapeseed-to-corn-myco",
            crop_history={2024: "Пшениця озима", 2025: "Соя", 2026: "Ріпак озимий"},
            ph=5.2,
        )
        mgr = МПл.МенеджерПланування()
        прогін = mgr.прогнати_сценарій_поля(
            mem_myco,
            target_season=2027,
            weather_scenario="вологий",
            initial_patches={"ротація": {"force_crop": "Кукурудза"}},
        )
        база_ctx = прогін["базовий_контекст"]
        s3_sigs = [s for s in база_ctx.active_signals if s.emitter_stage == "живлення" and s.target_stage == "посів"]
        self.assertTrue(any(s.target_decision_ref == "starter_hopper_mode" for s in s3_sigs), "Має спрацювати сигнал про стартовий P+Zn після ріпаку")

        # (б) Перевірка ЖВ-006: примусове суміщення вапна з NP на кислому pH 5.2 піднімає вісь несумісності до 0.72
        res_bad_lime = ЖВар.оцінити_варіанти_живлення(
            mem_myco,
            target_season=2027,
            культура="Кукурудза",
            constraint_patch={"force_co_apply_lime_np": True},
        )
        res_ok_lime = ЖВар.оцінити_варіанти_живлення(
            mem_myco,
            target_season=2027,
            культура="Кукурудза",
            constraint_patch={"separate_liming_pass": True},
        )
        v_bad = res_bad_lime["радар_ризиків"]["осі"]["втрати_і_несумісність_жв006_010"]["значення"]
        v_ok = res_ok_lime["радар_ризиків"]["осі"]["втрати_і_несумісність_жв006_010"]["значення"]
        self.assertGreater(v_bad, v_ok)

    def test_4_чесні_адаптери_Хвилі_3Б_не_реалізовано_та_жодних_нулів(self) -> None:
        """Усі 7 етапів S1..S7 (ротація → збирання → бюджет) живі (`ok`/`partial`); водночас клас `НеРеалізованийАдаптерЕтапу` зберігає чесний контракт `not_implemented -> None`."""
        mem = _память_поля_тест()
        mgr = МПл.МенеджерПланування()
        прогін = mgr.прогнати_сценарій_поля(mem, target_season=2027)
        ctx = прогін["базовий_контекст"]

        for st_live in КП.УСІ_ЕТАПИ_7:
            self.assertIn(ctx.stage_statuses[st_live], ("ok", "partial"))
            self.assertGreaterEqual(len(ctx.stage_outputs[st_live]["варіанти"]), 1)

        # Прямий контрактний тест адаптера `НеРеалізованийАдаптерЕтапу` (інваріант: жодних нулів)
        stub = РБ.НеРеалізованийАдаптерЕтапу("бюджет", читаю_з=КП.КАНОНІЧНІ_СТИКИ_8, публікую_в_контекст=("operations_resources_money",))
        out_stub = stub.виконати(mem, target_season=2027)
        self.assertEqual(out_stub["статус_етапу_людині"], "не реалізовано")
        self.assertEqual(out_stub["ворота"]["стан"], "не реалізовано")
        for ax_cell in out_stub["радар_ризиків"]["осі"].values():
            self.assertEqual(ax_cell["статус"], "not_implemented")
            self.assertIsNone(ax_cell["значення"], "Вісь Радара 1 у не реалізованому адаптері не може бути 0.0!")
        for ax_cell in out_stub["радар_цінності"]["осі"].values():
            self.assertEqual(ax_cell["статус"], "not_implemented")
            self.assertIsNone(ax_cell["значення"], "Вісь Радара 2 у не реалізованому адаптері не може бути 0.0!")

    def test_5_захист_від_циклів_S4_S5_завершується_на_max_rounds_3(self) -> None:
        """Циклічний обмін сигналами `S4 Захист <-> S5 Обробіток` гарантовано завершується за <= 3 раунди з записом у `журнал_узгодження`."""

        class _ЦиклічнийОбробітокМок(РБ.БазовийРозвязувач):
            назва_профілю = "обробіток_тест_циклу"
            етап_ід: КП.StageId = "обробіток"
            версія_правил = "обробіток_мок/0.1"

            def побудувати_контекст(self, memory: ПМ.FieldMemoryView, *, cross_ctx: КП.ПланКонтекстПоля | None = None, **kwargs: Any) -> dict[str, Any]:
                patch = dict((cross_ctx.applied_patches.get("обробіток") if cross_ctx else None) or {})
                return {"memory": memory, "cross_ctx": cross_ctx, "patch": patch}

            def визначити_потреби(self, ctx: dict[str, Any]) -> list[dict[str, Any]]:
                return []

            def перевірити_ворота(self, ctx: dict[str, Any], потреби: list[dict[str, Any]]) -> dict[str, Any]:
                return КР.ворота(КР.ДОПУСТИМО, "мок", "мок")

            def оцінити_осі_та_варіанти(self, ctx: dict[str, Any], потреби: list[dict[str, Any]], ворота: dict[str, Any]) -> list[dict[str, Any]]:
                step_n = int(ctx["patch"].get("step", 0))
                # Завжди шле зустрічний сигнал назад у `захист` зі змінним параметром, провокуючи нескінченний цикл S5 <-> S4
                sig_back = КП.створити_сигнал_перегляду(
                    severity="високий_ризик",
                    emitter_stage="обробіток",
                    target_stage="захист",
                    target_decision_ref="herbicide_soil_incorporation",
                    reason_human=f"Циклічний контр-сигнал S5 -> S4 (крок {step_n})",
                    constraint_patch={"cycle_ping": step_n + 1},
                )
                return [{"ід": f"till_step_{step_n}", "назва": "мок", "дії": [], "рішення_етапу": {"step": step_n}, "сигнали_перегляду": [sig_back]}]

            def запропонувати_альтернативи_за_сигналом(self, memory: ПМ.FieldMemoryView, cross_ctx: КП.ПланКонтекстПоля, signal: КП.СигналПерегляду) -> list[dict[str, Any]]:
                cur_step = int((cross_ctx.applied_patches.get("обробіток") or {}).get("step", 0))
                return [{"ід": f"till_alt_{cur_step + 1}", "назва": "Зміна глибини", "constraint_patch": {"step": cur_step + 1}}]

        class _ЦиклічнийЗахистМок(ЗВар.ЗахистРозвязувач):
            def оцінити_осі_та_варіанти(self, ctx: dict[str, Any], потреби: list[dict[str, Any]], ворота: dict[str, Any]) -> list[dict[str, Any]]:
                res = super().оцінити_осі_та_варіанти(ctx, потреби, ворота)
                ping = int(ctx["patch"].get("cycle_ping", 0))
                if res:
                    res[0]["сигнали_перегляду"] = [
                        КП.створити_сигнал_перегляду(
                            severity="блокуючий_конфлікт",
                            emitter_stage="захист",
                            target_stage="обробіток",
                            target_decision_ref="tillage.depth",
                            reason_human=f"Циклічний сигнал S4 -> S5 (пінг {ping})",
                            constraint_patch={"req_step": ping + 1},
                        )
                    ]
                return res

        mem = _память_поля_тест(field_id="cycle-guard-test")
        mgr = МПл.МенеджерПланування(
            override_solvers={"обробіток": _ЦиклічнийОбробітокМок(), "захист": _ЦиклічнийЗахистМок()},
            max_rounds=3,
        )
        прогін = mgr.прогнати_сценарій_поля(mem, target_season=2027)
        усі_логи = [log for b_ctx, _, _ in прогін["гілки"] for log in b_ctx.negotiation_log]
        self.assertGreater(len(усі_логи), 0)
        макс_раунд = max(int(log["раунд"]) for log in усі_логи)
        self.assertEqual(макс_раунд, 3, "Цикл S4 <-> S5 має зупинитися рівно на max_rounds = 3")
        self.assertTrue(
            any(log["статус"] in ("досягнуто_max_rounds", "зупинено_антицикл_sha256") for log in усі_логи),
            "У журналі узгодження має бути зафіксована зупинка циклу за max_rounds=3 або SHA-256",
        )


if __name__ == "__main__":
    unittest.main()
