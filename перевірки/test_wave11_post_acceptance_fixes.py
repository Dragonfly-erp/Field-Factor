# -*- coding: utf-8 -*-
"""Хвиля 11 · Автотести доробок після приймання W9+W10 (19.12.2026):
  1. Портфель господарства (MILP + типова стеля 40 %) керує знімками ротації 4 пресетів (без 92 % монокультури).
  2. Єдиний світлофор вікон у `посів_варіанти` та `пайплайн_технології` (не сірий!).
  3. Справжня дата «сьогодні» (`ефективна_дата_сьогодні` обмежує `2026-12-31` до реальної дати, зберігає бектести).
  4. Мале господарство (2 поля, як Королівське агро): адаптована межа — 2 різні культури, без 100 % монокультури.
  5. Точна частка `sandbox_model` у `походження_даних` та окремому блоці `походження_бюджету`.
  6. Реальність даних по 3 блоках (`картка_розбір` S0 · `кроки_планування` S1–S6 · `бюджет` S7).
"""
from __future__ import annotations

import datetime
import unittest
from typing import Any

from app.core.мозок import аудит_чисел_поля as АЧП
from app.core.мозок import календар_вікон as КВ
from app.core.мозок import менеджер_планування as МПл
from app.core.мозок import портфель_мілп as ПМілп
from app.core.мозок import розбір as РЗ
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import шлюз_і_черга as ШЧ
from перевірки.test_крос_солвер_сигнали import _память_поля_тест


class _ШлюзW11:
    def __init__(self, mems: list[Any], *, sandbox: bool = True) -> None:
        self.mems = mems
        self.sandbox = sandbox
        self.written: list[dict[str, Any]] = []
        self.snapshots_written: dict[str, Any] | None = None

    def викликати(self, action: str, payload: dict[str, Any]) -> Any:
        if action == "bindings":
            return [{"organization_id": m.organization_id, "field_id": m.field_id, "farm": m.farm_name} for m in self.mems]
        if action == "farm_resources":
            return {
                "resources": [
                    {"name": "Добриво тест", "price": 22.0, "indicative": self.sandbox, "is_modeled": self.sandbox},
                    {"name": "Насіння тест", "price": 4500.0, "data_origin": "sandbox_model" if self.sandbox else "real_farm"},
                ],
                "op_rates": [
                    {"op": "сівба", "rate_uah_ha": 1200.0, "is_modeled": self.sandbox},
                ],
                "cost_items": [
                    {"name": "Оренда", "amount_uah_ha": 5000.0, "indicative": self.sandbox},
                ],
                "machines": [],
            }
        if action == "write_rotation_snapshots":
            self.snapshots_written = payload
            return {"written": len(payload.get("snapshots") or {})}
        if action == "write_run":
            self.written.append(payload)
            return {"ok": True, "run_id": len(self.written)}
        return {}


class TestХвиля11Доробки(unittest.TestCase):
    def test_1_знімки_ротації_4_пресетів_через_milp_зі_стелею_40(self) -> None:
        mems = []
        for i in range(6):
            m = _память_поля_тест(
                field_id=f"w11-rot-{i}",
                crop_history={2024: "Пшениця озима", 2025: "Соняшник", 2026: "Соя"},
                ph=6.2,
            )
            m.area_ha = 100.0
            mems.append(m)
        snaps = РВар.побудувати_знімки_ротації_4_пресетів(mems, target_season=2027)
        self.assertIn("збалансований", snaps)
        bal = snaps["збалансований"]
        imb = bal["area_resource_imbalances_json"]
        self.assertEqual(imb["default_max_share_pct"], 40.0)
        self.assertEqual(imb["portfolio_engine"], "scipy_highs_milp")
        for c_name, lim in imb["area_limits_pct"].items():
            self.assertEqual(lim, [0.0, 40.0], f"Типова межа для {c_name} має бути [0, 40], а не {lim}")
        actual = imb["actual_pct"]
        self.assertTrue(actual)
        self.assertLessEqual(max(actual.values()), 40.1, f"Монокультура не обмежена 40%: {actual}")

        # Перевірка узгодженості з default_portfolio
        fake_port = {
            "crop_by_field": {m.field_id: ("Кукурудза" if i < 2 else "Пшениця озима") for i, m in enumerate(mems)},
            "summary": {"рушій_оптимізації": "scipy_highs_milp", "статус_оптимізації": "оптимально"},
        }
        snaps_sync = РВар.побудувати_знімки_ротації_4_пресетів(mems, target_season=2027, default_portfolio=fake_port)
        self.assertEqual(
            snaps_sync["збалансований"]["portfolio_allocations_json"]["w11-rot-0"]["crop"],
            "Кукурудза",
        )

    def test_2_і_3_справжня_дата_сьогодні_і_єдиний_світлофор_у_всіх_профілях(self) -> None:
        today_fixed = datetime.date(2026, 12, 19)
        self.assertEqual(КВ.ефективна_дата_сьогодні("2026-12-31", today=today_fixed), today_fixed)
        self.assertEqual(КВ.ефективна_дата_сьогодні("2025-10-15", today=today_fixed), datetime.date(2025, 10, 15))
        self.assertEqual(КВ.ефективна_дата_сьогодні(None, today=today_fixed), today_fixed)

        mem = _память_поля_тест(
            field_id="w11-light-1",
            crop_history={2024: "Пшениця озима", 2025: "Соняшник", 2026: "Соя"},
            ph=6.2,
        )
        mem.organization_id = "org-w11-light"
        mem.farm_name = "Тест Пісочниця"
        mem.area_ha = 80.0
        mem.as_of_date = "2026-12-31"  # синтетичний кінець року має обрізатись до сьогодні!

        # Прямо через спланувати_поле_3d
        mgr = МПл.МенеджерПланування()
        pipe = mgr.спланувати_поле_3d(mem, target_season=2027)
        tl_pipe = pipe["page"]["світлофор_вікон"]
        self.assertLessEqual(tl_pipe["дата_звірки"], datetime.date.today().isoformat())
        self.assertNotEqual(tl_pipe["загальний_колір"], "сірий", f"Пайплайн повернув сірий світлофор: {tl_pipe}")

        # Через ОбробникЧергиМозку — посів_варіанти і пайплайн_технології мають однаковий світлофор!
        gw = _ШлюзW11([mem])
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)  # type: ignore[arg-type]
        handler._побудувати_пам_ять = lambda *a, **kw: mem  # type: ignore[method-assign]
        handler.перерахувати_всі_прив_язані(
            season=2026,
            profiles=("розбір_сезону", "пайплайн_технології", "посів_варіанти", "бюджет_варіанти"),
            with_ai=False,
        )
        by_prof = {r["profile"]: r["page"] for r in gw.written}
        self.assertEqual(
            by_prof["пайплайн_технології"]["світлофор_вікон"]["загальний_колір"],
            by_prof["посів_варіанти"]["світлофор_вікон"]["загальний_колір"],
        )
        self.assertEqual(
            by_prof["пайплайн_технології"]["світлофор_вікон"]["дата_звірки"],
            by_prof["посів_варіанти"]["світлофор_вікон"]["дата_звірки"],
        )
        self.assertLessEqual(by_prof["посів_варіанти"]["світлофор_вікон"]["дата_звірки"], datetime.date.today().isoformat())

        # Fix #5: походження_даних у бюджеті чесно бачить 100% sandbox_model на змодельованих цінах/тарифах!
        po_bud = by_prof["бюджет_варіанти"]["походження_даних"]
        self.assertTrue(po_bud["є_демо_або_модельні"])
        self.assertEqual(po_bud["походження_бюджету"]["частки_відс"]["sandbox_model"], 100.0)

        # Fix #6: окрема реальність даних по блоках
        self.assertIn("реальність_даних_блоку", by_prof["пайплайн_технології"])
        self.assertEqual(by_prof["пайплайн_технології"]["реальність_даних_блоку"]["блок"], "кроки_планування")
        self.assertIn("реальність_даних_блоку", by_prof["бюджет_варіанти"])
        self.assertEqual(by_prof["бюджет_варіанти"]["реальність_даних_блоку"]["блок"], "бюджет")
        blks = by_prof["бюджет_варіанти"]["реальність_даних_по_блоках"]
        self.assertTrue({"картка_розбір", "кроки_планування", "бюджет", "усього_по_наявних_блоках"}.issubset(blks.keys()))

    def test_4_мале_господарство_2_поля_без_100_відсотків_монокультури(self) -> None:
        cands = {
            "f1": {
                "field_name": "Поле 1",
                "area_ha": 60.0,
                "packages": [
                    {"ід_пакета": "f1:corn", "культура_сезону": "Кукурудза", "очікувана_маржа_сер_грн_га": 30000.0, "осі_власника_3": {"гроші": 0.9, "стабільність": 0.7, "потенціал": 0.6}},
                    {"ід_пакета": "f1:soy", "культура_сезону": "Соя", "очікувана_маржа_сер_грн_га": 22000.0, "осі_власника_3": {"гроші": 0.7, "стабільність": 0.8, "потенціал": 0.8}},
                ],
            },
            "f2": {
                "field_name": "Поле 2",
                "area_ha": 40.0,
                "packages": [
                    {"ід_пакета": "f2:corn", "культура_сезону": "Кукурудза", "очікувана_маржа_сер_грн_га": 29000.0, "осі_власника_3": {"гроші": 0.9, "стабільність": 0.7, "потенціал": 0.6}},
                    {"ід_пакета": "f2:wheat", "культура_сезону": "Пшениця озима", "очікувана_маржа_сер_грн_га": 20000.0, "осі_власника_3": {"гроші": 0.65, "стабільність": 0.85, "потенціал": 0.75}},
                ],
            },
        }
        res = ПМілп.оптимізувати_портфель_мілп(
            cands,
            farm_preset="збалансований",
            обмеження=ПМілп.ОбмеженняПортфеля(макс_частка_культури=0.40),
        )
        self.assertEqual(res["статус_оптимізації"], "оптимально")
        crops = [v.crop for v in res["обрано_за_полем"].values()]
        self.assertEqual(len(set(crops)), 2, f"Мале господарство (2 поля) отримало 100% монокультуру: {crops}")
        self.assertTrue(any("Мале господарство (2 поля)" in w for w in res["попередження"]))

    def test_5_походження_даних_is_modeled_і_indicative_пісочниця(self) -> None:
        mem = _память_поля_тест(field_id="w11-origin-1")
        mem.farm_name = "Агроінвест (ПІСОЧНИЦЯ)"
        b_recs = [
            {"name": "Азот", "price": 20.0, "is_modeled": True},
            {"name": "Сівба", "rate_uah_ha": 1100.0, "indicative": True},
            {"name": "Довідник", "data_origin": "reference"},
        ]
        po = АЧП.підсумувати_походження_даних(mem, extra_records=b_recs, budget_records=b_recs)
        self.assertEqual(po["основне"], "sandbox_model")
        self.assertEqual(po["походження_бюджету"]["лічильники"]["sandbox_model"], 2)
        self.assertEqual(po["походження_бюджету"]["лічильники"]["reference"], 1)
        self.assertAlmostEqual(po["походження_бюджету"]["частки_відс"]["sandbox_model"], 66.7, places=1)

    def test_6_реальність_по_блоках_не_роздуває_Е(self) -> None:
        mem = _память_поля_тест(field_id="w11-blk-1")
        roz = РЗ.розібрати_сезон_поля(mem)
        only_card = АЧП.обчислити_реальність_даних_по_блоках(mem, {"розбір_сезону": roz})
        self.assertIn("картка_розбір", only_card)
        self.assertNotIn("бюджет", only_card)
        self.assertNotIn("кроки_планування", only_card)
        self.assertEqual(only_card["усього_по_наявних_блоках"]["усього"], only_card["картка_розбір"]["усього"])

    def test_7_чекліст_узгодженості_5_пунктів_без_ші_і_без_техжаргону(self) -> None:
        clean_cl = МПл.побудувати_чекліст_узгодженості([])
        self.assertEqual(clean_cl["перевірено_всього"], 5)
        self.assertEqual(clean_cl["пройдено"], 5)
        self.assertEqual(clean_cl["зауважень"], 0)
        self.assertEqual(clean_cl["стан"], "ок")

        dirty_cl = МПл.побудувати_чекліст_узгодженості([
            {"код": "K1_OPEN_SIGNAL", "рівень": "високий", "питання": "Лишились незакритими 2 сигнал(ів) перегляду між кроками"},
            {"код": "K4_PAST_SOWING_DATE", "рівень": "високий", "питання": "Рекомендована дата сівби (2026-10-05) вже минула станом на 2026-12-19."},
            {"код": "K5_MISSING_PRICES", "рівень": "помірний", "питання": "Бракує цін (добрива) — різниця, стрес-тест і касовий календар не пораховані."},
        ])
        self.assertEqual(dirty_cl["перевірено_всього"], 5)
        self.assertEqual(dirty_cl["пройдено"], 2)
        self.assertEqual(dirty_cl["зауважень"], 3)
        self.assertEqual(dirty_cl["критичних"], 2)
        self.assertEqual(dirty_cl["стан"], "критично")
        for item in dirty_cl["пункти"]:
            txt = f"{item['назва']} {item['пояснення']}"
            for bad in ("сигнал", "K1", "K2", "K3", "K4", "K5", "НЕ_ВІДОМО", "прибут", "скаутинг", "стрес-тест"):
                self.assertNotIn(bad.lower(), txt.lower(), f"Знайдено техжаргон/заборонене слово '{bad}' у: {txt}")

        mem = _память_поля_тест(field_id="w11-chk-1")
        pipe = МПл.МенеджерПланування().спланувати_поле_3d(mem, target_season=2027)
        self.assertIn("чекліст_узгодженості", pipe)
        self.assertIn("чекліст_узгодженості", pipe["page"])
        self.assertEqual(pipe["page"]["чекліст_узгодженості"]["перевірено_всього"], 5)

    def test_8_топ3_діри_даних_господарства_ранжування(self) -> None:
        m1 = _память_поля_тест(field_id="w11-g1")
        m1.area_ha = 40.0
        m1.farm_prices = {}
        m1.soil_zones = []
        m1.yield_history = {}
        m2 = _память_поля_тест(field_id="w11-g2")
        m2.area_ha = 60.0
        m2.farm_prices = {}
        res_modeled = [{"name": "Азот", "price": 20.0, "is_modeled": True}]
        rates_modeled = [{"op": "сівба", "rate_uah_ha": 1000.0, "is_modeled": True}]
        g1 = АЧП.визначити_діри_даних_поля(m1, {}, farm_resources=res_modeled, op_rates=rates_modeled)
        g2 = АЧП.визначити_діри_даних_поля(m2, {}, farm_resources=res_modeled, op_rates=rates_modeled)
        top3 = АЧП.звести_топ_діри_даних_господарства(
            {"w11-g1": g1, "w11-g2": g2},
            field_names={"w11-g1": "Північне", "w11-g2": "Південне"},
            top_n=3,
        )
        self.assertEqual(len(top3), 3)
        self.assertEqual([x["код"] for x in top3], ["material_prices", "crop_prices", "machine_rates"])
        self.assertEqual(top3[0]["кількість_полів"], 2)
        self.assertEqual(top3[0]["всього_полів"], 2)
        self.assertEqual(top3[0]["частка_полів_відс"], 100.0)
        for item in top3:
            txt = f"{item['назва']} {item['пояснення']}"
            for bad in ("прибут", "скаутинг", "sandbox_model", "K1", "S7"):
                self.assertNotIn(bad.lower(), txt.lower(), f"Знайдено техжаргон/заборонене слово '{bad}' у: {txt}")


if __name__ == "__main__":
    unittest.main()
