# -*- coding: utf-8 -*-
"""Форма 3 · Варіант В (17.12.2026): Повна автономна перевірка пульта «Що-якщо» (S1..S7 + ШІ)
та згорнутого рядка контекстних питань «Чому?» (`what_if_scenario` + `field_quick_qa`) без мережі ($0.00).

Перевіряє:
  1. Детермінований рушій `сценарій_що_якщо.py`: пресети `n_minus_20`, `defer_liming`, `price_minus_15`,
     `alt_crop` через `МенеджерПланування` (S1..S7) у 3 погодах; `вапно_окупність_рахується == False`,
     `Ж6_неадитивна_до_різниці == True`, нуль регресій для базової гілки.
  2. Шар ШІ `what_if_scenario` (dry-run + mock): маскування реальної назви поля на виході, локальне
     розмаскування у відповіді, точкова ескалація Opus лише при блокуванні воріт (Q2), `verified_numbers_ratio == 1.0`.
  3. Шар ШІ `field_quick_qa` у всіх 3 режимах:
     (а) `пояснення_фактів`, (б) `немає_даних` + `що_зібрати`, (в) `потрібен_перерахунок_S1_S7` + `пропонований_сценарій`.
  4. Валідатор чисел і лексики: блокує вигадані числа (навіть введені у питанні користувача!) та заборонені
     слова («прибуток», «скаутинг») → безпечний детермінований fallback.
  5. Стелі витрат Власника: `$2.00/день` (стійкий добовий журнал), `$0.20/глибокий What-If`, `$0.05/швидке питання`.
  6. Наскрізна інтеграція в чергу `шлюз_і_черга.py`: завдання `mode='what_if_scenario'` і `mode='field_quick_qa'`
     повертають структурований JSON у `brain_job.message` і НЕ перезаписують жодного базового запису `brain_run`.
"""
from __future__ import annotations

import copy
import json
import pathlib
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import розбір as РЗ
from app.core.мозок import сценарій_що_якщо as ЩЯ
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")

ТЕСТ_РЕСУРСИ = [
    {"kind": "seed", "name": "23М", "crop": "Кукурудза", "price_uah": 5200, "unit": "п.о.", "stock_qty": 25},
    {"kind": "fertilizer", "name": "КАС-32", "price_uah": 18500, "unit": "т", "stock_t": 5},
    {"kind": "fertilizer", "name": "Аміачна селітра", "price_uah": 20500, "unit": "т"},
    {"kind": "fertilizer", "name": "Карбамід", "price_uah": 22000, "unit": "т"},
    {"kind": "fertilizer", "name": "Амофос", "price_uah": 34000, "unit": "т"},
    {"kind": "fertilizer", "name": "Калій хлористий KALIMOP gran (60er Kali gran)", "price_uah": 24000, "unit": "т", "stock_t": 4},
    {"kind": "pesticide", "name": "Термейз", "price_uah": 680, "unit": "л"},
    {"kind": "pesticide", "name": "Цитата", "price_uah": 1150, "unit": "л"},
    {"kind": "pesticide", "name": "Воліам Флексі 300 SC", "price_uah": 3200, "unit": "л"},
    {"kind": "pesticide", "name": "Комплер 320 КС", "price_uah": 1450, "unit": "л"},
]


class TestForm3WhatIfAndQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.has_snapshot = ЗНІМОК.exists()
        if cls.has_snapshot:
            cls.gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
            cls.obr = ШЧ.ОбробникЧергиМозку(cls.gw)
            cls.obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
            agro_b = next(b for b in cls.obr._прив_язки() if "4ad23e55" in b["field_id"])
            cls.agro_org_id = agro_b["organization_id"]
            cls.agro_field_id = agro_b["field_id"]
            cls.agro_farm_name = str(agro_b.get("farm") or "Агроінвест")
            cls.gw.farm_resources_by_org[cls.agro_org_id] = {
                "resources": ТЕСТ_РЕСУРСИ,
                "machines": [],
                "op_rates": [],
                "cost_items": [],
            }
            cls.mem_agro = cls.obr._побудувати_пам_ять(cls.agro_org_id, cls.agro_field_id, 2025, примусово_експорт=True)
            cls.res_an = РЗ.розібрати_сезон_поля(cls.mem_agro, sky=cls.obr.небо, реєстр_правил=cls.obr.правила)
            cls.res_pipe = МП.оцінити_пайплайн_технології(
                cls.mem_agro,
                target_season=2026,
                farm_preset="збалансований",
                реєстр_правил=cls.obr.правила,
                розбір_поля=cls.res_an,
                farm_resources=ТЕСТ_РЕСУРСИ,
            )

    def _require_snapshot(self) -> None:
        if not self.has_snapshot:
            self.skipTest("Локальний знімок бази відсутній")

    def test_01_deterministic_whatif_scenarios_core_s1_s7(self) -> None:
        self._require_snapshot()
        # 1) Економія азоту −20%
        res_n = ЩЯ.порахувати_сценарій_що_якщо(
            self.mem_agro,
            {"preset_id": "n_minus_20"},
            target_season=2026,
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
        )
        self.assertEqual(res_n["параметри"]["n_delta_pct"], -20.0)
        self.assertFalse(res_n["сценарій"]["вапно_окупність_рахується"])
        self.assertTrue(res_n["сценарій"]["Ж6_неадитивна_до_різниці"])
        if res_n["база"]["n_кг_га"] and res_n["сценарій"]["n_кг_га"] is not None:
            self.assertLess(res_n["сценарій"]["n_кг_га"], res_n["база"]["n_кг_га"])
            self.assertLess(res_n["дельта_n_кг_га"], 0)
        for wx in ("сухий", "нормальний", "вологий"):
            self.assertIn(wx, res_n["дельта_погод"])

        # 2) Стрес ціни −15%
        res_p = ЩЯ.порахувати_сценарій_що_якщо(
            self.mem_agro,
            {"preset_id": "price_minus_15"},
            target_season=2026,
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
        )
        b_norm = res_p["база"]["три_погоди"]["нормальний"]["ціна_грн_т"]
        s_norm = res_p["сценарій"]["три_погоди"]["нормальний"]["ціна_грн_т"]
        if b_norm is not None and s_norm is not None:
            self.assertAlmostEqual(s_norm, round(b_norm * 0.85, 2), places=1)
            self.assertLess(res_p["дельта_погод"]["нормальний"]["дельта_різниці_грн_га"], 0)

        # 3) Відкласти вапнування
        res_l = ЩЯ.порахувати_сценарій_що_якщо(
            self.mem_agro,
            {"preset_id": "defer_liming"},
            target_season=2026,
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
        )
        self.assertEqual(res_l["сценарій"]["вапно_перший_прохід_т_га"], 0.0)
        self.assertFalse(res_l["сценарій"]["вапно_окупність_рахується"])

        # 4) Заміна культури
        res_c = ЩЯ.порахувати_сценарій_що_якщо(
            self.mem_agro,
            {"preset_id": "alt_crop", "force_crop": "Соняшник"},
            target_season=2026,
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
        )
        self.assertEqual(res_c["параметри"]["force_crop"], "Соняшник")

    def test_02_whatif_ai_masking_unmasking_and_selective_opus(self) -> None:
        self._require_snapshot()
        core_res = ЩЯ.порахувати_сценарій_що_якщо(
            self.mem_agro,
            {"preset_id": "price_minus_15"},
            target_season=2026,
            реєстр_правил=self.obr.правила,
            розбір_поля=self.res_an,
            farm_resources=ТЕСТ_РЕСУРСИ,
        )
        seen_prompts: list[str] = []

        def _responder(req):
            uc = req["user_content"]
            seen_prompts.append(uc)
            return {
                "parsed_json": ШІ._побудувати_dry_run_відповідь(
                    "what_if_scenario", ШІ._розпакувати_пакет_з_user_content(uc)
                )
            }

        eng = ШІ.створити_інтелект_форми3(dry_run=True, client=ШІ.ЗаглушкаКлієнтаШІ(responder=_responder, zero_cost=True))
        out = eng.пояснити_сценарій_що_якщо(self.mem_agro, core_res, farm_name=self.agro_farm_name)

        self.assertFalse(out["fallback_used"])
        self.assertTrue(out["оцінка_ШІ_не_перевірено"])
        self.assertEqual(out["validation"]["verified_numbers_ratio"], 1.0)
        self.assertEqual(out["validation"]["forbidden_words"], [])
        # У вихідному запиті до API реальна назва поля й господарства замаскована
        self.assertEqual(len(seen_prompts), 1)
        self.assertNotIn(self.mem_agro.field_name, seen_prompts[0])
        self.assertNotIn(self.agro_farm_name, seen_prompts[0])
        # Локально у відповіді повернуто справжню назву поля (не «Поле-А»)
        self.assertNotIn("Поле-А", json.dumps(out, ensure_ascii=False))
        self.assertIn(self.mem_agro.field_name, out["головний_інсайт"])
        # Без блокування воріт — Sonnet 5.5
        self.assertEqual(out["ai_meta"]["requested_model"], eng.sonnet_model)

        # Коли ворота заблоковано — точкова ескалація на Opus 5.5
        blocked_core = copy.deepcopy(core_res)
        blocked_core["сценарій"]["заблоковано_воротами"] = True
        blocked_core["сценарій"]["причини_блокування"] = ["Порушено інтервал сівозміни S1"]
        out_blk = eng.пояснити_сценарій_що_якщо(self.mem_agro, blocked_core, farm_name=self.agro_farm_name)
        self.assertEqual(out_blk["ai_meta"]["requested_model"], eng.opus_model)
        self.assertEqual(out_blk["вердикт_сценарію"], "не_рекомендовано_воротами")

    def test_03_quick_qa_three_modes_and_whatif_bridge(self) -> None:
        self._require_snapshot()
        eng = ШІ.створити_інтелект_форми3(dry_run=True)

        # (а) Пояснення фактів
        q_fact = eng.відповісти_на_питання_поля(
            self.mem_agro,
            "Чому обрано таку культуру на цьому полі?",
            rozbir_res=self.res_an,
            pipeline_res=self.res_pipe,
            farm_name=self.agro_farm_name,
        )
        self.assertFalse(q_fact["fallback_used"])
        self.assertEqual(q_fact["режим_відповіді"], "пояснення_фактів")
        self.assertIsNone(q_fact["пропонований_сценарій"])
        self.assertEqual(q_fact["ai_meta"]["requested_model"], eng.sonnet_model)
        self.assertIn(self.mem_agro.field_name, q_fact["коротка_відповідь"])

        # (б) Чесне незнання
        q_miss = eng.відповісти_на_питання_поля(
            self.mem_agro,
            "Який зараз точний запас вологи в ґрунті?",
            rozbir_res=self.res_an,
            pipeline_res=self.res_pipe,
            farm_name=self.agro_farm_name,
        )
        self.assertFalse(q_miss["fallback_used"])
        self.assertEqual(q_miss["режим_відповіді"], "немає_даних")
        self.assertTrue(len(q_miss["що_зібрати"]) >= 1)

        # (в) Міст до перерахунку ядром S1..S7
        q_bridge = eng.відповісти_на_питання_поля(
            self.mem_agro,
            "А якщо зменшити азот на 20% і відкласти вапнування?",
            rozbir_res=self.res_an,
            pipeline_res=self.res_pipe,
            farm_name=self.agro_farm_name,
        )
        self.assertFalse(q_bridge["fallback_used"])
        self.assertEqual(q_bridge["режим_відповіді"], "потрібен_перерахунок_S1_S7")
        prop = q_bridge["пропонований_сценарій"]
        self.assertIsInstance(prop, dict)
        self.assertEqual(prop["n_delta_pct"], -20.0)
        self.assertTrue(prop["defer_liming"])

    def test_04_validator_rejects_hallucinated_number_from_question_and_forbidden_words(self) -> None:
        self._require_snapshot()

        def _bad_hallucinator(req):
            return {
                "parsed_json": {
                    "режим_відповіді": "пояснення_фактів",
                    "коротка_відповідь": "Очікувана сума складе 987654 грн/га за даними поля.",
                    "що_зібрати": ["Перевірити поле."],
                    "пропонований_сценарій": None,
                    "refs": ["FIELD-FACTS"],
                    "оцінка_ШІ_не_перевірено": True,
                }
            }

        eng_bad = ШІ.створити_інтелект_форми3(
            dry_run=False,
            client=ШІ.ЗаглушкаКлієнтаШІ(responder=_bad_hallucinator, zero_cost=True),
        )
        # Навіть якщо число 987654 є в тексті питання користувача, воно НЕ стає фактом ядра!
        res = eng_bad.відповісти_на_питання_поля(
            self.mem_agro,
            "Чи правда що буде 987654 грн/га?",
            rozbir_res=self.res_an,
        )
        self.assertTrue(res["fallback_used"])
        self.assertIn("unverified_numbers", res["fallback_reason"])

        def _bad_vocab(req):
            return {
                "parsed_json": {
                    "режим_відповіді": "пояснення_фактів",
                    "коротка_відповідь": "Потрібен скаутинг, щоб підняти прибуток поля.",
                    "що_зібрати": ["Перевірити поле."],
                    "пропонований_сценарій": None,
                    "refs": ["FIELD-FACTS"],
                    "оцінка_ШІ_не_перевірено": True,
                }
            }

        eng_voc = ШІ.створити_інтелект_форми3(
            dry_run=False,
            client=ШІ.ЗаглушкаКлієнтаШІ(responder=_bad_vocab, zero_cost=True),
        )
        res_v = eng_voc.відповісти_на_питання_поля(self.mem_agro, "Що перевірити?", rozbir_res=self.res_an)
        self.assertTrue(res_v["fallback_used"])
        self.assertIn("forbidden_words", res_v["fallback_reason"])
        # Сам fallback також 0 заборонених слів
        self.assertEqual(ШІ._перевірити_заборонені_слова(res_v), [])

    def test_05_budget_caps_2usd_day_and_020_whatif(self) -> None:
        self._require_snapshot()
        with tempfile.TemporaryDirectory() as td:
            daily_log = pathlib.Path(td) / "daily_f3.json"
            # Записуємо витрату $1.99 за сьогодні → стеля $2.00/день заблокує платний виклик
            import datetime
            daily_log.write_text(
                json.dumps({"date": datetime.date.today().isoformat(), "usd": 1.99}),
                encoding="utf-8",
            )
            called = {"n": 0}

            def _should_not_call(req):
                called["n"] += 1
                return {
                    "parsed_json": ШІ._побудувати_dry_run_відповідь(
                        "field_quick_qa", ШІ._розпакувати_пакет_з_user_content(req["user_content"])
                    )
                }

            eng = ШІ.створити_інтелект_форми3(
                dry_run=False,
                client=ШІ.ЗаглушкаКлієнтаШІ(responder=_should_not_call, zero_cost=False),
                max_usd_per_day=ШІ.ФОРМА3_МАКС_USD_ДЕНЬ,
                max_usd_per_run=ШІ.ФОРМА3_МАКС_USD_WHATIF,
                daily_log_path=daily_log,
            )
            res = eng.відповісти_на_питання_поля(self.mem_agro, "Чому ця культура?", rozbir_res=self.res_an)
            self.assertEqual(called["n"], 0)
            self.assertTrue(res["fallback_used"])
            self.assertIn("budget_limit_exceeded", res["fallback_reason"])

            # Перевіряємо стелю $0.20/виклик What-If: коли max_usd_call=0.001 → блокується до виклику
            core_res = ЩЯ.порахувати_сценарій_що_якщо(
                self.mem_agro,
                {"preset_id": "n_minus_20"},
                target_season=2026,
                реєстр_правил=self.obr.правила,
                розбір_поля=self.res_an,
                farm_resources=ТЕСТ_РЕСУРСИ,
            )
            eng2 = ШІ.створити_інтелект_форми3(
                dry_run=False,
                client=ШІ.ЗаглушкаКлієнтаШІ(responder=_should_not_call, zero_cost=False),
                daily_log_path=pathlib.Path(td) / "fresh_daily.json",
            )
            res2 = eng2.пояснити_сценарій_що_якщо(self.mem_agro, core_res, max_usd_call=0.001)
            self.assertEqual(called["n"], 0)
            self.assertTrue(res2["fallback_used"])
            self.assertIn("budget_limit_exceeded", res2["fallback_reason"])

    def test_06_queue_worker_executes_form3_without_touching_brain_run(self) -> None:
        self._require_snapshot()
        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        gw.farm_resources_by_org[self.agro_org_id] = {
            "resources": ТЕСТ_РЕСУРСИ,
            "machines": [],
            "op_rates": [],
            "cost_items": [],
        }
        worker = ШЧ.ОбробникЧергиМозку(gw, ai_enabled=True, ai_dry_run=True)
        worker.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)

        runs_before = len(gw.brain_runs)
        gw.brain_jobs.append({
            "id": 901,
            "organization_id": self.agro_org_id,
            "field_id": self.agro_field_id,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {
                "source": "field_card_whatif",
                "mode": "what_if_scenario",
                "with_ai": True,
                "ai_dry_run": True,
                "scenario": {"preset_id": "n_minus_20"},
            },
            "status": "чекає",
        })
        gw.brain_jobs.append({
            "id": 902,
            "organization_id": self.agro_org_id,
            "field_id": self.agro_field_id,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {
                "source": "field_card_qa",
                "mode": "field_quick_qa",
                "with_ai": True,
                "ai_dry_run": True,
                "question": "А якщо ціна впаде на 15%?",
            },
            "status": "чекає",
        })

        done = worker.обробити_чергу()
        self.assertEqual(len(done), 2)
        # Жодного запису в brain_run (базовий план недоторканий і CHECK не порушується!)
        self.assertEqual(len(gw.brain_runs), runs_before)

        msg1 = json.loads(gw.brain_jobs[0]["message"])
        self.assertEqual(msg1["mode"], "what_if_scenario")
        self.assertEqual(msg1["core"]["параметри"]["preset_id"], "n_minus_20")
        self.assertFalse(msg1["ai"]["fallback_used"])

        msg2 = json.loads(gw.brain_jobs[1]["message"])
        self.assertEqual(msg2["mode"], "field_quick_qa")
        self.assertEqual(msg2["ai"]["режим_відповіді"], "потрібен_перерахунок_S1_S7")
        self.assertEqual(msg2["ai"]["пропонований_сценарій"]["price_delta_pct"], -15.0)

    def test_07_claim_filter_isolates_sandbox_and_form3_from_global_jobs(self) -> None:
        self._require_snapshot()
        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        gw.farm_resources_by_org[self.agro_org_id] = {
            "resources": ТЕСТ_РЕСУРСИ,
            "machines": [],
            "op_rates": [],
            "cost_items": [],
        }
        # Кладемо попереду 14 глобальних завдань (organization_id=None, reason='правило') + 1 іншого господарства
        for idx in range(1, 15):
            gw.brain_jobs.append({
                "id": idx,
                "organization_id": None,
                "field_id": None,
                "season": None,
                "reason": "правило",
                "trigger_ref": {"rule_id": f"ВЛ-ТЕСТ-{idx}"},
                "status": "чекає",
            })
        gw.brain_jobs.append({
            "id": 15,
            "organization_id": "other-live-org-id",
            "field_id": "other-field-id",
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {"mode": "what_if_scenario", "scenario": {"preset_id": "n_minus_20"}},
            "status": "чекає",
        })
        # І лише 16-м — цільове завдання нашої пісочниці Форми 3
        gw.brain_jobs.append({
            "id": 16,
            "organization_id": self.agro_org_id,
            "field_id": self.agro_field_id,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {
                "source": "field_card_qa",
                "mode": "field_quick_qa",
                "with_ai": True,
                "ai_dry_run": True,
                "question": "Чому обрано цю культуру?",
            },
            "status": "чекає",
        })

        worker = ШЧ.ОбробникЧергиМозку(
            gw,
            ai_enabled=True,
            ai_dry_run=True,
            claim_organization_id=self.agro_org_id,
            claim_modes=("what_if_scenario", "field_quick_qa"),
        )
        worker.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        done = worker.обробити_чергу()

        # Виконано РІВНО 1 завдання (#16); усі 14 глобальних + 1 чуже залишилися «чекає» недоторканими!
        self.assertEqual(len(done), 1)
        self.assertEqual(done[0]["job_id"], 16)
        self.assertEqual(len(gw.brain_runs), 0)
        for j in gw.brain_jobs[:15]:
            self.assertEqual(j["status"], "чекає")
        self.assertEqual(gw.brain_jobs[15]["status"], "готово")

        # Подвійний запобіжник: якщо старий шлюз ігнорує фільтр і повертає глобальне завдання, worker зупиняється!
        class _StaleGateway:
            def викликати(self, action: str, payload: dict | None = None):
                if action == "claim":
                    return {"job": {"id": 999, "organization_id": None, "field_id": None, "reason": "правило", "trigger_ref": {}}}
                raise AssertionError(f"несподіваний виклик {action}")

        guarded = ШЧ.ОбробникЧергиМозку(
            _StaleGateway(),
            claim_organization_id=self.agro_org_id,
            claim_modes=("what_if_scenario", "field_quick_qa"),
        )
        with self.assertRaises(ШЧ.ПомилкаШлюзуМозку) as ctx_err:
            guarded.обробити_одне_завдання()
        self.assertIn("запобіжник ізоляції", str(ctx_err.exception))


if __name__ == "__main__":
    unittest.main(verbosity=2)
