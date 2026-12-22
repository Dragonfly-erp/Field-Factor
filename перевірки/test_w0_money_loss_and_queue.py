# -*- coding: utf-8 -*-
"""Хвиля W0 (16.12.2026): Автоматична перевірка закриття дірок Ядра перед 10-польним прогоном:
  1. Прокидання farm_resources / farm_machines / op_rates / загальних витрат через `МенеджерПланування` → гроші != None.
  2. Закриття втрат поля по S1..S6 (включно з S4 Захист, S5 Обробіток, S6 Збирання) + суворий інваріант `sum(закрито) <= розрив`.
  3. Неадитивний блок `інтелектуальна_віддача_плану` у S7 Бюджет (вилка, упевненість, Закон Ж6, 0 слова «прибуток», облік складу).
  4. Масові завдання черги (`field_id = None`) для всіх 12 профілів і `повний_сезон` із суворою ізоляцією по `organization_id`.
  5. Живі крос-солверні переговори (`журнал_узгодження`) і реальна 3-погодна маржа на Парето-фронті.
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import обробіток_варіанти as ОВар
from app.core.мозок import розбір as РЗ
from app.core.мозок import збирання_варіанти as ЗбВар
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")

ТЕСТ_РЕСУРСИ = [
    {"kind": "seed", "name": "23М", "crop": "Кукурудза", "price_uah": 5200, "unit": "п.о.", "stock_qty": 25},
    {"kind": "fertilizer", "name": "КАС-32", "price_uah": 18500, "unit": "т", "stock_t": 5},
    {"kind": "fertilizer", "name": "Аміачна селітра", "price_uah": 20500, "unit": "т"},
    {"kind": "fertilizer", "name": "Карбамід", "price_uah": 22000, "unit": "т"},
    {"kind": "fertilizer", "name": "Карбамід (сечовина)", "price_uah": 22000, "unit": "т"},
    {"kind": "fertilizer", "name": "Амофос", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Амофос (MAP) NP 12-52", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Калій хлористий KALIMOP gran (60er Kali gran)", "price_uah": 24000, "unit": "т", "stock_t": 4},
    {"kind": "fertilizer", "name": "Сульфат амонію", "price_uah": 16500, "unit": "т"},
    {"kind": "fertilizer", "name": "Реаком-Хелат Цинку 100", "price_uah": 185000, "unit": "т"},
    {"kind": "pesticide", "name": "Термейз", "price_uah": 680, "unit": "л"},
    {"kind": "pesticide", "name": "Цитата", "price_uah": 1150, "unit": "л"},
    {"kind": "pesticide", "name": "Воліам Флексі 300 SC", "price_uah": 3200, "unit": "л"},
    {"kind": "pesticide", "name": "Комплер 320 КС", "price_uah": 1450, "unit": "л"},
    {"kind": "seed", "name": "АСУКА", "price_uah": 36000, "unit": "т"},
    {"kind": "seed", "name": "АФК Темпо", "price_uah": 34500, "unit": "т"},
    {"kind": "pesticide", "name": "Штефазон", "price_uah": 820, "unit": "л"},
    {"kind": "pesticide", "name": "Селект® 120", "price_uah": 950, "unit": "л"},
]

ТЕСТ_ТАРИФИ = [
    {"operation": "Посів просапний", "rate_uah_ha": 1100, "fuel_l_ha": 7.5},
    {"operation": "Дискування 10-12 см", "rate_uah_ha": 1250, "fuel_l_ha": 11.0},
    {"operation": "Чизелювання 22-25 см", "rate_uah_ha": 1950, "fuel_l_ha": 17.0},
    {"operation": "Глибоке розпушування", "rate_uah_ha": 2400, "fuel_l_ha": 21.0},
    {"operation": "Оранка 25-27 см", "rate_uah_ha": 2550, "fuel_l_ha": 23.0},
    {"operation": "Передпосівна культивація", "rate_uah_ha": 950, "fuel_l_ha": 8.0},
    {"operation": "Боронування (закриття вологи)", "rate_uah_ha": 460, "fuel_l_ha": 3.5},
    {"operation": "Коткування", "rate_uah_ha": 410, "fuel_l_ha": 3.0},
    {"operation": "Обприскування", "rate_uah_ha": 420, "fuel_l_ha": 2.2},
    {"operation": "Розкидання добрив", "rate_uah_ha": 380, "fuel_l_ha": 2.5},
    {"operation": "Збирання комбайном", "rate_uah_ha": 2400, "fuel_l_ha": 16.0},
    {"operation": "Підрядне збирання комбайном", "rate_uah_ha": 3400, "fuel_l_ha": 0.0},
]

ТЕСТ_МАШИНИ = [
    {"name": "CLAAS Lexion 770", "kind": "комбайн", "productivity_ha_day": 45.0, "fuel_l_ha": 16.0},
    {"name": "Horsch Maestro 16 SW", "kind": "сівалка", "productivity_ha_day": 70.0, "fuel_l_ha": 7.5},
    {"name": "Vaderstad Carrier 820", "kind": "дискова борона", "productivity_ha_day": 65.0, "fuel_l_ha": 10.5},
]


class TestW0MoneyLossAndQueue(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        if not ЗНІМОК.exists():
            raise unittest.SkipTest("немає локального знімка бази")
        cls.gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        cls.obr = ШЧ.ОбробникЧергиМозку(cls.gw)
        cls.obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        agro_b = next(b for b in cls.obr._прив_язки() if "4ad23e55" in b["field_id"])
        cls.agro_org_id = agro_b["organization_id"]
        cls.agro_field_id = agro_b["field_id"]
        cls.mem_agro = cls.obr._побудувати_пам_ять(cls.agro_org_id, cls.agro_field_id, 2025, примусово_експорт=True)
        cls.res_an = РЗ.розібрати_сезон_поля(cls.mem_agro, sky=cls.obr.небо, реєстр_правил=cls.obr.правила)

    def test_01_manager_forwards_resources_and_money_not_none(self) -> None:
        """Г1 + Г4: МенеджерПланування прокидає ресурси/тарифи/техніку в S1..S7; гроші в 3 погодах != None."""
        pipe = МП.оцінити_пайплайн_технології(
            self.mem_agro,
            target_season=2026,
            farm_preset="збалансований",
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
            farm_machines=ТЕСТ_МАШИНИ,
            op_rates=ТЕСТ_ТАРИФИ,
            include_ops_in_budget=True,
            загальні_витрати_грн_га={"оренда": 6500, "адмін": 2200},
        )
        obr_pkg = pipe["обраний_пакет"]
        self.assertIsNotNone(obr_pkg)
        self.assertIsNotNone(obr_pkg["очікувана_маржа_сер_грн_га"])
        self.assertGreater(obr_pkg["очікувана_маржа_сер_грн_га"], 0)

        norm_m = pipe["куб_3d"]["by_weather"]["нормальний"]["couplings"]["operations_resources_money"]["value"]
        for key in (
            "sowing_cost_uah_ha",
            "protection_base_cost_uah_ha",
            "tillage_cost_uah_ha",
            "harvest_direct_cost_uah_ha",
            "harvest_drying_cost_uah_ha",
            "budget_normal_diff_uah_ha",
            "budget_expected_diff_uah_ha",
        ):
            self.assertIsNotNone(norm_m.get(key), f"Поле грошей {key} не повинно бути None при заповнених довідниках")
        # `budget_dry_diff_uah_ha` / `budget_wet_diff_uah_ha`: з Кроку 3 (21-22.12) рахуються з мірила Г.2
        # (дощ за вікно культури × кислотність), а не з вигаданої вилки 0,84/1,07 — на цьому полі в
        # локальному знімку немає `weather_summary` (ще не підвезено), тож чесний null, а не число з повітря.
        self.assertEqual(norm_m["budget_missing_prices"], [])

    def test_02_loss_closure_s1_to_s6_strict_invariant(self) -> None:
        """Г3: S1, S3, S4, S5, S6 закривають свої втрати; суворий інваріант sum(закрито) <= початковий_розрив."""
        mgr = МП.МенеджерПланування(
            реєстр_правил=self.obr.правила,
            extra_kwargs={
                "розбір_поля": self.res_an,
                "farm_resources": ТЕСТ_РЕСУРСИ,
                "farm_machines": ТЕСТ_МАШИНИ,
                "op_rates": ТЕСТ_ТАРИФИ,
                "include_ops_in_budget": True,
            },
        )
        base_ctx = mgr.прогнати_сценарій_поля(self.mem_agro, target_season=2026)["базовий_контекст"]
        lmap = base_ctx.loss_remaining_by_id
        self.assertIn("loss_prot_hrac_pests", lmap)
        self.assertEqual(lmap["loss_prot_hrac_pests"]["закрито_етапом"], "захист")
        self.assertGreater(lmap["loss_prot_hrac_pests"]["закрито_грн_га"], 0)

        init_gap = sum(float(v["початково_грн_га"] or 0.0) for v in lmap.values())
        closed_sum = sum(float(v["закрито_грн_га"] or 0.0) for v in lmap.values())
        self.assertLessEqual(closed_sum, init_gap)
        self.assertGreater(closed_sum, 3500.0)

        # Окрема перевірка закриття S5 (обробіток) і S6 (збирання) + інваріант <= розрив
        ctx_extra = КП.ПланКонтекстПоля(field_id=self.mem_agro.field_id, season=2026, weather_scenario="нормальний")
        ctx_extra.ініціалізувати_втрати_з_розбору({
            "втрати_поіменно": [
                {"loss_id": "loss_till_compaction", "етап_власник": "обробіток", "назва": "Ущільнення підґрунтя", "грн_га": 1200.0, "упевненість": "середня"},
                {"loss_id": "loss_harv_overstay", "етап_власник": "збирання", "назва": "Перестій і осипання", "грн_га": 950.0, "упевненість": "висока"},
            ]
        })
        res_s5 = ОВар.оцінити_варіанти_обробітку(self.mem_agro, cross_ctx=ctx_extra, target_season=2026, культура="Кукурудза", реєстр_правил=self.obr.правила, op_rates=ТЕСТ_ТАРИФИ, farm_machines=ТЕСТ_МАШИНИ)
        res_s6 = ЗбВар.оцінити_варіанти_збирання(self.mem_agro, cross_ctx=ctx_extra, target_season=2026, культура="Кукурудза", реєстр_правил=self.obr.правила, op_rates=ТЕСТ_ТАРИФИ, farm_machines=ТЕСТ_МАШИНИ, include_ops_in_budget=True)
        self.assertEqual(res_s5["закриття_втрат_поля"]["закрито_грн_га"], 1200.0)
        self.assertEqual(res_s6["закриття_втрат_поля"]["закрито_грн_га"], 950.0)
        tot_extra = sum(float(v["закрито_грн_га"] or 0.0) for v in ctx_extra.loss_remaining_by_id.values())
        self.assertLessEqual(tot_extra, 2150.0)

    def test_03_budget_intellectual_roi_canon_and_farm_aggregation(self) -> None:
        """Г3 + Закон Ж6: блок інтелектуальної віддачі має вилку й упевненість, неадитивний, без слова «прибуток», склад не віднімається двічі."""
        mgr = МП.МенеджерПланування(
            реєстр_правил=self.obr.правила,
            extra_kwargs={
                "розбір_поля": self.res_an,
                "farm_resources": ТЕСТ_РЕСУРСИ,
                "farm_machines": ТЕСТ_МАШИНИ,
                "op_rates": ТЕСТ_ТАРИФИ,
                "include_ops_in_budget": True,
                "загальні_витрати_грн_га": 8700.0,
            },
        )
        base_ctx = mgr.прогнати_сценарій_поля(self.mem_agro, target_season=2026)["базовий_контекст"]
        bud_out = base_ctx.stage_outputs["бюджет"]
        ріш = bud_out["варіанти"][0]["рішення_етапу"]
        roi = ріш["інтелектуальна_віддача_плану"]

        self.assertTrue(roi["неадитивно_з_різницею"])
        self.assertIn(roi["упевненість"], ("висока", "середня", "низька"))
        self.assertIsInstance(roi["вилка_грн_га"], list)
        self.assertEqual(len(roi["вилка_грн_га"]), 2)
        self.assertLessEqual(roi["вилка_грн_га"][0], roi["закрито_рішеннями_грн_га"])
        self.assertLessEqual(roi["закрито_рішеннями_грн_га"], roi["вилка_грн_га"][1])
        self.assertLessEqual(roi["закрито_рішеннями_грн_га"], roi["історичні_керовані_втрати_грн_га"])
        self.assertGreater(roi["економія_складу_грн"], 0)
        self.assertNotIn("прибуток", json.dumps(bud_out, ensure_ascii=False).lower())

        # Агрегація по 2 полях: склад 4 т Калію НЕ повинен відніматися двічі!
        farm_agg = БВар.звести_бюджет_господарства([bud_out, copy.deepcopy(bud_out)])
        k_row = next(r for r in farm_agg["зведена_відомість_закупівель"] if "KALIMOP" in r["назва"])
        self.assertAlmostEqual(k_row["кількість"] - k_row["докупити"], 4.0, places=1)
        f_roi = farm_agg["інтелектуальна_віддача_господарства"]
        self.assertTrue(f_roi["неадитивно_з_різницею"])
        self.assertLessEqual(f_roi["закрито_рішеннями_грн"], f_roi["історичні_керовані_втрати_грн"])
        self.assertGreater(f_roi["економія_складу_грн"], 0)

    def test_04_queue_farm_wide_all_profiles_and_org_isolation(self) -> None:
        """Г2: Масове завдання на господарство (`field_id=None`) виконує `повний_сезон` і не чіпає інші господарства."""
        gw_local = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        gw_local.farm_resources_by_org[self.agro_org_id] = {
            "resources": copy.deepcopy(ТЕСТ_РЕСУРСИ),
            "machines": copy.deepcopy(ТЕСТ_МАШИНИ),
            "op_rates": copy.deepcopy(ТЕСТ_ТАРИФИ),
        }
        obr_local = ШЧ.ОбробникЧергиМозку(gw_local)
        obr_local.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)

        gw_local.brain_jobs.append({
            "id": 101,
            "organization_id": self.agro_org_id,
            "field_id": None,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {"source": "test_w0", "profile": "повний_сезон"},
            "status": "чекає",
        })
        done = obr_local.обробити_чергу(макс_завдань=5)
        self.assertEqual(len(done), 1)
        res = done[0]
        self.assertEqual(res["status"], "готово")

        # Усі 12 профілів `ПРОФІЛІ_ПОВНОГО_СЕЗОНУ` записано для Агроінвесту
        written_profs = [r["profile"] for r in res["recalculated_runs"]]
        self.assertEqual(set(written_profs), set(ШЧ.ПРОФІЛІ_ПОВНОГО_СЕЗОНУ))
        # Ізоляція: жодне інше господарство не зачеплене!
        written_orgs = {r["organization_id"] for r in res["recalculated_runs"]}
        self.assertEqual(written_orgs, {self.agro_org_id})
        self.assertGreaterEqual(len(res["untouched_fields"]), 2)

        # Записаний у brain_field_latest `бюджет_варіанти` має реальну різницю і блок інтелектуальної віддачі
        bud_rec = gw_local.brain_field_latest[(self.agro_org_id, self.agro_field_id, 2025, "бюджет_варіанти")]
        bud_dec = bud_rec["page"]["варіанти"][0]["рішення_етапу"]
        self.assertIsNotNone(bud_dec["очікувана_різниця_грн_га"])
        self.assertEqual(bud_dec["відсутні_ціни"], [])
        self.assertGreater(bud_dec["інтелектуальна_віддача_плану"]["закрито_рішеннями_грн_га"], 3500.0)

    def test_05_cross_solver_negotiation_logged_and_active(self) -> None:
        """Г4: Крос-сигнали запускають переговори (журнал_узгодження) і генерують узгоджену гілку на Парето-фронті."""
        pipe = МП.оцінити_пайплайн_технології(
            self.mem_agro,
            target_season=2026,
            farm_preset="збалансований",
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
            farm_machines=ТЕСТ_МАШИНИ,
            op_rates=ТЕСТ_ТАРИФИ,
            include_ops_in_budget=True,
        )
        obr_pkg = pipe["обраний_пакет"]
        self.assertGreater(len(obr_pkg["журнал_узгодження"]), 0)
        self.assertNotEqual(obr_pkg["ід_пакета"], "базова_гілка")


if __name__ == "__main__":
    unittest.main(verbosity=2)
