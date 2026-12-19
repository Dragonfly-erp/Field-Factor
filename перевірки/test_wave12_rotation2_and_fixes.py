# -*- coding: utf-8 -*-
"""Хвиля 12 · Автотести доробок після приймання W11 + Ротація 2.0 (19.12.2026):
  1. Fix #5: захист `small_farm_cap_ha` на мікрополі (< 0,05 га) — без нерозв’язної межі.
  2. Fix #2: мале господарство (2 поля, як Королівське агро) — `спланувати_господарство` отримує
     альтернативні культури й дає 2 різні культури (не 100 % монокультуру).
  3. Fix #3: знімок ротації «збалансований» точно збігається з `default_portfolio` навіть
     при різній формі назви культури чи відсутності у початкових топ-кандидатах.
  4. Fix #4: `походження_бюджету` рахує частку **за гривнями бюджету** і не розмивається ~900
     глобальними довідниковими рядками (`organization_id is None`).
  5. Ротація 2.0: оцінка навантаження техніки по 4 агровікнах + `оцінити_ручний_розклад_ротації`.
  6. ШІ: `зібрати_пакет_господарства` і `_детерміноване_резюме_господарства` прямо попереджають
     про перевантаження техніки (> 85 %) і радять інше розміщення культур по полях.
"""
from __future__ import annotations

import unittest
from typing import Any

from app.core.мозок import аудит_чисел_поля as АЧП
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import портфель_мілп as ПМілп
from app.core.мозок import ротація_варіанти as РВар
from перевірки.test_крос_солвер_сигнали import _память_поля_тест


class TestХвиля12Ротація2ІДоробки(unittest.TestCase):
    def test_1_small_farm_cap_ha_захищено_на_мікрополі(self) -> None:
        cands_by_field = {
            "f_big": {
                "field_name": "Велике",
                "area_ha": 100.0,
                "packages": [
                    {
                        "ід_пакета": "big:corn",
                        "культура_сезону": "Кукурудза",
                        "осі_власника_3": {"гроші": 0.9, "стабільність": 0.6, "потенціал": 0.5},
                        "бали_пресета": {"збалансований": 0.75},
                    },
                    {
                        "ід_пакета": "big:soy",
                        "культура_сезону": "Соя",
                        "осі_власника_3": {"гроші": 0.7, "стабільність": 0.8, "потенціал": 0.7},
                        "бали_пресета": {"збалансований": 0.70},
                    },
                ],
            },
            "f_micro": {
                "field_name": "Мікро",
                "area_ha": 0.0005,
                "packages": [
                    {
                        "ід_пакета": "micro:corn",
                        "культура_сезону": "Кукурудза",
                        "осі_власника_3": {"гроші": 0.9, "стабільність": 0.6, "потенціал": 0.5},
                        "бали_пресета": {"збалансований": 0.75},
                    },
                ],
            },
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            cands_by_field,
            farm_preset="збалансований",
            обмеження=ПМілп.ОбмеженняПортфеля(макс_частка_культури=0.40),
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        self.assertTrue(any("технічного порогу 0,05 га" in w for w in res["попередження"]))

    def test_2_два_поля_спланувати_господарство_дає_дві_культури(self) -> None:
        m1 = _память_поля_тест(field_id="w12-k1")
        m1.field_name = "Королівське 1"
        m1.area_ha = 55.0
        m1.crop_history = {2024: "Соя", 2025: "Пшениця озима", 2026: "Кукурудза"}
        m2 = _память_поля_тест(field_id="w12-k2")
        m2.field_name = "Королівське 2"
        m2.area_ha = 45.0
        m2.crop_history = {2024: "Соя", 2025: "Пшениця озима", 2026: "Кукурудза"}
        mgr = МПл.МенеджерПланування()
        res = mgr.спланувати_господарство(
            [m1, m2],
            target_season=2027,
            farm_preset="збалансований",
            макс_частка_культури=0.40,
        )
        chosen_crops = [
            ПМілп._канон_культури((row.get("обраний_пакет") or {}).get("культура_сезону"))
            for row in res["поля"]
        ]
        self.assertEqual(len(set(chosen_crops)), 2, f"2-польове господарство отримало монокультуру: {chosen_crops}")
        self.assertEqual(res["статус_оптимізації"], "оптимально")

    def test_3_збалансований_знімок_збігається_з_default_portfolio(self) -> None:
        m1 = _память_поля_тест(field_id="w12-p1")
        m1.field_name = "Поле 1"
        m1.area_ha = 80.0
        m2 = _память_поля_тест(field_id="w12-p2")
        m2.field_name = "Поле 2"
        m2.area_ha = 70.0
        def_port = {
            "crop_by_field": {"w12-p1": "Гречка", "w12-p2": "Пшениця"},
            "summary": {"рушій_оптимізації": "scipy_highs_milp", "статус_оптимізації": "оптимально", "попередження": []},
        }
        snaps = РВар.побудувати_знімки_ротації_4_пресетів(
            [m1, m2],
            target_season=2027,
            default_portfolio=def_port,
        )
        bal = snaps["збалансований"]["portfolio_allocations_json"]
        self.assertEqual(ПМілп._канон_культури(bal["w12-p1"]["crop"]), "гречка")
        self.assertEqual(ПМілп._канон_культури(bal["w12-p2"]["crop"]), "пшениця озима")

    def test_4_походження_бюджету_за_гривнями_і_без_глобального_каталогу(self) -> None:
        mem = _память_поля_тест(field_id="w12-uah-1")
        mem.farm_name = "Агроінвест (ПІСОЧНИЦЯ)"
        global_catalog = [
            {"organization_id": None, "name": f"Каталог {i}", "data_origin": "reference"}
            for i in range(900)
        ]
        farm_res = [
            {"organization_id": "org-1", "name": "Карбамід", "is_modeled": True},
            {"organization_id": "org-1", "name": "Насіння", "data_origin": "sandbox_model"},
        ]
        op_rates = [
            {"organization_id": "org-1", "name": "Сівба", "indicative": True},
        ]
        cost_items = [
            {"organization_id": "org-1", "name": "Оренда", "data_origin": "real_farm"},
        ]
        b_recs = [*global_catalog, *farm_res, *op_rates, *cost_items]
        b_page = {
            "варіанти": [
                {
                    "рішення_етапу": {
                        "три_погоди": {"нормальний": {"виручка_грн_га": 40000.0}},
                        "ціна_походження": {"is_modeled": True},
                        "статті_матеріалів_грн_га": {
                            "насіння": 5000.0,
                            "добрива": 10000.0,
                            "вапно": 0.0,
                            "захист_база": 3000.0,
                            "захист_резерв": 0.0,
                            "загальні": 2000.0,
                        },
                    }
                }
            ]
        }
        po = АЧП.підсумувати_походження_даних(
            mem,
            extra_records=farm_res,
            budget_records=b_recs,
            budget_page=b_page,
            farm_resources=farm_res,
            op_rates=op_rates,
            farm_cost_items=cost_items,
            area_ha=100.0,
        )
        pb = po["походження_бюджету"]
        self.assertEqual(pb["метод"], "за_гривнями_бюджету")
        self.assertEqual(pb["каталог_довідників_рядків"], 900)
        self.assertEqual(pb["частки_відс"]["sandbox_model"], 100.0)
        self.assertEqual(pb["усього_грн"], 6_000_000.0)

    def test_5_навантаження_техніки_і_оцінка_ручного_розкладу(self) -> None:
        m1 = _память_поля_тест(field_id="w12-m1")
        m1.field_name = "Східне"
        m1.area_ha = 300.0
        m2 = _память_поля_тест(field_id="w12-m2")
        m2.field_name = "Західне"
        m2.area_ha = 300.0
        machines = [
            {"name": "Сівалка Tempo", "kind": "сівалка", "productivity_ha_day": 30.0},
            {"name": "Комбайн Lexion", "kind": "комбайн", "productivity_ha_day": 20.0},
        ]
        manual_eval = РВар.оцінити_ручний_розклад_ротації(
            [m1, m2],
            {"w12-m1": "Кукурудза", "w12-m2": "Кукурудза"},
            target_season=2027,
            farm_machines=machines,
        )
        ml = manual_eval["machinery_load"]
        self.assertTrue(ml["має_дані_техніки"])
        self.assertTrue(ml["перевантаження"])
        self.assertGreater(ml["пік_завантаження_відс"], 100.0)
        self.assertIsNotNone(ml["порада"])
        self.assertIn("розміщення культур", ml["порада"])

    def test_6_ші_підказує_про_перевантаження_техніки(self) -> None:
        agg = {
            "площа_з_контуром_га": 600.0,
            "три_погоди_господарства": {
                "нормальний": {"виручка_грн": 30_000_000.0, "витрати_усього_грн": 20_000_000.0, "різниця_грн": 10_000_000.0},
                "сухий": {"виручка_грн": 22_000_000.0, "витрати_усього_грн": 20_000_000.0, "різниця_грн": 2_000_000.0},
                "вологий": {"виручка_грн": 28_000_000.0, "витрати_усього_грн": 20_000_000.0, "різниця_грн": 8_000_000.0},
            },
            "завантаження_техніки": {
                "пік_завантаження_відс": 135.0,
                "перевантаження": True,
                "перевантажені_вікна": ["пізні_жнива"],
            },
        }
        pkt = ШІ.зібрати_пакет_господарства(agg, [])
        self.assertIn("FARM-MACHINERY", pkt.allowed_ids)
        det = ШІ._детерміноване_резюме_господарства(pkt, as_ai_dry_run=True)
        joined = " ".join(str(x) for x in [det["головні_ризики"], det["короткий_підсумок_власнику"]])
        self.assertIn("навантаження на техніку", joined.lower())
        self.assertIn("розміст", joined.lower())
        self.assertNotIn("прибут", joined.lower())
        self.assertNotIn("скаутинг", joined.lower())

    def test_7_серверна_ручка_оцінити_ручну_ротацію_через_чергу(self) -> None:
        import json
        from app.core.мозок import шлюз_і_черга as ШЧ

        m1 = _память_поля_тест(field_id="w12-srv-1")
        m1.organization_id = "org-srv"
        m1.field_name = "Північне"
        m1.area_ha = 250.0
        m2 = _память_поля_тест(field_id="w12-srv-2")
        m2.organization_id = "org-srv"
        m2.field_name = "Південне"
        m2.area_ha = 250.0

        class _GwManual:
            def __init__(self, pending_job: dict[str, Any]) -> None:
                self.pending_job: dict[str, Any] | None = pending_job
                self.finished: dict[str, Any] | None = None
                self.written_runs = 0

            def викликати(self, action: str, payload: dict[str, Any]) -> Any:
                if action == "claim":
                    j = self.pending_job
                    self.pending_job = None
                    return {"job": j}
                if action == "bindings":
                    return [
                        {"organization_id": "org-srv", "field_id": "w12-srv-1", "farm": "Тест"},
                        {"organization_id": "org-srv", "field_id": "w12-srv-2", "farm": "Тест"},
                    ]
                if action == "farm_resources":
                    return {
                        "resources": [],
                        "op_rates": [],
                        "cost_items": [],
                        "machines": [
                            {"name": "Комбайн Lexion", "kind": "комбайн", "productivity_ha_day": 15.0},
                        ],
                    }
                if action == "write_run":
                    self.written_runs += 1
                    return {"ok": True}
                if action == "finish":
                    self.finished = payload
                    return {"ok": True}
                return {}

        job = {
            "id": 777,
            "organization_id": "org-srv",
            "field_id": None,
            "season": 2026,
            "reason": "вручну",
            "trigger_ref": {
                "source": "planning_rotation_manual",
                "mode": "evaluate_manual_rotation",
                "target_season": 2027,
                "manual": {"w12-srv-1": "Кукурудза", "w12-srv-2": "Соя"},
            },
        }
        gw = _GwManual(job)
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)  # type: ignore[arg-type]
        mems = {"w12-srv-1": m1, "w12-srv-2": m2}
        handler._побудувати_пам_ять = lambda org, fid, s, **kw: mems[fid]  # type: ignore[method-assign]

        out = handler.обробити_одне_завдання()
        self.assertIsNotNone(out)
        self.assertEqual(out["status"], "готово")  # type: ignore[index]
        self.assertEqual(gw.written_runs, 0, "Ручна оцінка не повинна перезаписувати brain_run!")
        self.assertIsNotNone(gw.finished)
        parsed = json.loads(gw.finished["message"])  # type: ignore[index]
        self.assertEqual(parsed["target_season"], 2027)
        self.assertIn("w12-srv-1", parsed["allocations"])
        self.assertIn("plan_3y", parsed["allocations"]["w12-srv-1"])
        self.assertIn("carryover_verdict", parsed["allocations"]["w12-srv-1"])
        self.assertTrue(parsed["machinery_load"]["має_дані_техніки"])
        self.assertTrue(parsed["machinery_load"]["перевантаження"])
        self.assertIsNotNone(parsed["machinery_load"]["порада"])


if __name__ == "__main__":
    unittest.main()
