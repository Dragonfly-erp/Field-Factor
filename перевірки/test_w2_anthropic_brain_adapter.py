# -*- coding: utf-8 -*-
"""Хвиля W2 (17.12.2026): Повна автономна перевірка єдиного шару Anthropic AI (`app/core/мозок/інтелект_ші.py`)
та інтеграції в `шлюз_і_черга.py` без інтернету й без спалювання токенів (`$0.00`).

Перевіряє:
  1. Безпечне зчитування API-ключа (env / DPAPI / Credential Manager), redaction секретів у помилках.
  2. HTTP-протокол Anthropic Messages API: prompt caching (`cache_control: ephemeral`), structured JSON output,
     облік токенів, кеш-хітів і вартості `$` (Sonnet 5.5 + Opus 5.5).
  3. Маскування приватності (0 реальних назв господарства/поля/людей та 0 геокоординат у запиті) + сторож `ВитікІменіШІ`.
  4. Жорсткі стелі витрат USD (`per_field`, `per_run`, `per_day`) + безпечний fallback при досягненні ліміту.
  5. Маршрутизацію Q2: `claude-sonnet-5-5` масово vs `claude-opus-5-5` за прапорцем або порогом конфлікту/ризику.
  6. Суворий програмний валідатор контракту «тільки факти з ядра»:
     перехоплення галюцинованих чисел, неіснуючих `id`, слів «прибуток» / «скаутинг», відсутньої мітки
     `оцінка_ШІ_не_перевірено` або порожнього `що_зібрати` → безпечний детермінований fallback.
  7. Усі 3 виходи ШІ на реальному полі знімка `ZH_01_172` (Паспорт поля, Крос-аудит S1..S7, Резюме господарства).
  8. Інтеграцію в `шлюз_і_черга.py`: ШІ вимкнений за замовчуванням; вмикається через `with_ai=True` / `*_ші`
     у `--dry-run` / mock-режимі без порушення CHECK-обмежень `brain_run.profile`.
"""
from __future__ import annotations

import copy
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import розбір as РЗ
from app.core.мозок import шлюз_і_черга as ШЧ
import ai.мозок_ші as ФАСАД_ШІ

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

ТЕСТ_ТАРИФИ = [
    {"operation": "Посів просапний", "rate_uah_ha": 1100, "fuel_l_ha": 7.5},
    {"operation": "Дискування 10-12 см", "rate_uah_ha": 1250, "fuel_l_ha": 11.0},
    {"operation": "Чизелювання 22-25 см", "rate_uah_ha": 1950, "fuel_l_ha": 17.0},
    {"operation": "Обприскування", "rate_uah_ha": 420, "fuel_l_ha": 2.2},
    {"operation": "Розкидання добрив", "rate_uah_ha": 380, "fuel_l_ha": 2.5},
    {"operation": "Збирання комбайном", "rate_uah_ha": 2400, "fuel_l_ha": 16.0},
]

ТЕСТ_МАШИНИ = [
    {"name": "CLAAS Lexion 770", "kind": "комбайн", "productivity_ha_day": 45.0, "fuel_l_ha": 16.0},
    {"name": "Horsch Maestro 16 SW", "kind": "сівалка", "productivity_ha_day": 70.0, "fuel_l_ha": 7.5},
]


class _FakeHTTPResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class TestW2AnthropicBrainAdapter(unittest.TestCase):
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
            cls.mem_agro = cls.obr._побудувати_пам_ять(cls.agro_org_id, cls.agro_field_id, 2025, примусово_експорт=True)
            cls.res_an = РЗ.розібрати_сезон_поля(cls.mem_agro, sky=cls.obr.небо, реєстр_правил=cls.obr.правила)
            cls.res_pipe = МП.оцінити_пайплайн_технології(
                cls.mem_agro,
                target_season=2026,
                farm_preset="збалансований",
                реєстр_правил=cls.obr.правила,
                розбір_поля=cls.res_an,
                farm_resources=ТЕСТ_РЕСУРСИ,
                farm_machines=ТЕСТ_МАШИНИ,
                op_rates=ТЕСТ_ТАРИФИ,
                include_ops_in_budget=True,
                загальні_витрати_грн_га={"оренда": 6500, "адмін": 2200},
            )
            mgr = МП.МенеджерПланування(
                реєстр_правил=cls.obr.правила,
                extra_kwargs={
                    "розбір_поля": cls.res_an,
                    "farm_resources": ТЕСТ_РЕСУРСИ,
                    "farm_machines": ТЕСТ_МАШИНИ,
                    "op_rates": ТЕСТ_ТАРИФИ,
                    "include_ops_in_budget": True,
                    "загальні_витрати_грн_га": 8700.0,
                },
            )
            cls.bud_out = mgr.прогнати_сценарій_поля(cls.mem_agro, target_season=2026)["базовий_контекст"].stage_outputs["бюджет"]
            cls.farm_agg = БВар.звести_бюджет_господарства([cls.bud_out, copy.deepcopy(cls.bud_out)])

    def test_01_facade_exports_and_key_loading_security(self) -> None:
        """Фасад ai/мозок_ші.py відповідає ядру; ключ читається безпечно з env/DPAPI й редактується в помилках."""
        self.assertIs(ФАСАД_ШІ.ІнтелектШІ, ШІ.ІнтелектШІ)

        fake_secret = "sk-ant-" + "unit-test-placeholder-0001"
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": fake_secret}, clear=False), \
             mock.patch.object(ШІ, "_прочитати_windows_credential", side_effect=ШІ.КлючШІВідсутній("no cred")):
            key, src = ШІ.прочитати_ключ_anthropic(шлях_ключа=pathlib.Path("C:/nonexistent/anthropic.key"))
            self.assertEqual(key, fake_secret)
            self.assertEqual(src, "env:ANTHROPIC_API_KEY")

        # Перевірка редагування ключа з тексту помилки
        leaked = f"Authorization failed for {fake_secret} on host"
        safe = ШІ.захистити_текст_від_ключа(leaked, fake_secret)
        self.assertNotIn(fake_secret, safe)
        self.assertIn("[REDACTED_KEY]", safe)

        # Відсутній ключ → КлючШІВідсутній
        with mock.patch.dict(os.environ, {"ANTHROPIC_API_KEY": "", "FF_ANTHROPIC_API_KEY": ""}, clear=False), \
             mock.patch.object(ШІ, "_прочитати_windows_credential", side_effect=ШІ.КлючШІВідсутній("no cred")):
            with self.assertRaises(ШІ.КлючШІВідсутній):
                ШІ.прочитати_ключ_anthropic(шлях_ключа=pathlib.Path("C:/nonexistent/anthropic.key"))

    def test_02_http_client_prompt_caching_structured_json_and_cost(self) -> None:
        """КлієнтAnthropicHTTP шле cache_control: ephemeral, output_config.format, рахує вартість із кешем і не падає на HTTP 401."""
        captured: dict = {}
        valid_json = {
            "головні_висновки": [{"заголовок": "З1", "деталі": "Різниця 35.10 млн грн", "refs": ["FARM-BUDGET-NORMAL"]}],
            "головні_ризики": [{"ризик": "Посуха", "вплив": "24.3 млн грн", "що_зробити": "Контроль вологи", "refs": ["FARM-BUDGET-DRY"]}],
            "важелі_збереження_маржі": [{"важіль": "Склад", "оцінка_з_ядра": "96000 грн", "умова_Ж6": "Окремо", "refs": ["FARM-STOCK"]}],
            "короткий_підсумок_власнику": "Різниця у нормальний рік 35.10 млн грн.",
            "оцінка_ШІ_не_перевірено": True,
        }

        def fake_urlopen(req, timeout=0):
            captured["body"] = json.loads(req.data.decode("utf-8"))
            captured["headers"] = {k.lower(): v for k, v in req.header_items()}
            return _FakeHTTPResponse(json.dumps({
                "model": "claude-sonnet-5-5",
                "stop_reason": "end_turn",
                "content": [{"type": "text", "text": json.dumps(valid_json, ensure_ascii=False)}],
                "usage": {
                    "input_tokens": 1000,
                    "output_tokens": 500,
                    "cache_read_input_tokens": 4000,
                    "cache_creation_input_tokens": 0,
                },
            }).encode("utf-8"))

        test_hdr_key = "sk-ant-" + "http-mock-placeholder-0002"
        client = ШІ.КлієнтAnthropicHTTP(api_key=test_hdr_key)
        with mock.patch.object(ШІ.urllib.request, "urlopen", fake_urlopen):
            resp = client.викликати(
                model="claude-sonnet-5-5",
                system_blocks=ШІ._зібрати_system_blocks("farm_summary"),
                user_content="test",
                json_schema=ШІ.СХЕМА_РЕЗЮМЕ_ГОСПОДАРСТВА,
                max_tokens=1500,
                effort="medium",
                timeout_sec=30,
            )

        self.assertEqual(resp["status"], "completed")
        self.assertEqual(captured["headers"]["x-api-key"], test_hdr_key)
        self.assertEqual(captured["headers"]["anthropic-version"], ШІ.ВЕРСІЯ_API_ANTHROPIC)
        self.assertEqual(captured["body"]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(captured["body"]["system"][0]["cache_control"], {"type": "ephemeral"})
        self.assertEqual(captured["body"]["output_config"]["format"]["type"], "json_schema")
        # Вартість Sonnet 5.5 ($2/$10): (1000*2 + 500*10 + 4000*2*0.1) / 1e6 = 0.0078 USD
        cost = ШІ.порахувати_вартість_usd("claude-sonnet-5-5", resp["usage"])
        self.assertAlmostEqual(cost, 0.0078, places=6)

        # HTTP 401 не падає й редактує ключ
        err = ШІ.urllib.error.HTTPError("u", 401, "Unauthorized", {}, io.BytesIO(f'{{"error":"bad {test_hdr_key}"}}'.encode("utf-8")))
        with mock.patch.object(ШІ.urllib.request, "urlopen", side_effect=err):
            resp_err = client.викликати(
                model="claude-sonnet-5-5",
                system_blocks=ШІ._зібрати_system_blocks("farm_summary"),
                user_content="test",
                json_schema=ШІ.СХЕМА_РЕЗЮМЕ_ГОСПОДАРСТВА,
                max_tokens=100,
                effort="medium",
                timeout_sec=10,
            )
        self.assertEqual(resp_err["status"], "error")
        self.assertNotIn(test_hdr_key, resp_err["error"])

    def test_03_privacy_masking_geo_strip_and_leak_guard(self) -> None:
        """Маскування прибирає назви господарства/полів/людей і геокоординати; сторож ловить витік."""
        mask = ШІ.МаскаКонтекстуШІ(
            farm_names=["Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]"],
            field_aliases={"ZH_01_172 · Карпівці": "Поле-А", "4ad23e55-test": "Поле-А"},
            person_names=["Іван Петренко"],
        )
        raw = {
            "farm": "Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]",
            "field": "ZH_01_172 · Карпівці",
            "agronom": "Іван Петренко",
            "lat": 50.1234,
            "lon": 28.5678,
            "geometry": {"type": "Polygon", "coordinates": []},
            "ph": 5.3,
        }
        masked = mask.сховати_об_єкт(raw)
        txt = json.dumps(masked, ensure_ascii=False)
        self.assertNotIn("Агроінвест", txt)
        self.assertNotIn("Карпівці", txt)
        self.assertNotIn("ZH_01_172", txt)
        self.assertNotIn("Іван Петренко", txt)
        self.assertNotIn("lat", masked)
        self.assertNotIn("lon", masked)
        self.assertNotIn("geometry", masked)
        self.assertEqual(masked["ph"], 5.3)
        mask.перевірити_відсутність_витоку(masked)

        # Навмисний витік ловиться сторожем
        with self.assertRaises(ШІ.ВитікІменіШІ):
            mask.перевірити_відсутність_витоку("У полі ZH_01_172 · Карпівці низький pH")

    def test_04_budget_ceilings_per_field_run_day_trigger_safe_fallback(self) -> None:
        """Жорстка стеля витрат USD зупиняє дорогий виклик до API та повертає детермінований fallback."""
        farm_agg = {
            "площа_з_контуром_га": 1051.0,
            "три_погоди_господарства": {
                "сухий": {"виручка_грн": 55_000_000, "витрати_усього_грн": 30_700_000, "різниця_грн": 24_300_000},
                "нормальний": {"виручка_грн": 67_800_000, "витрати_усього_грн": 32_700_000, "різниця_грн": 35_100_000},
                "вологий": {"виручка_грн": 72_500_000, "витрати_усього_грн": 32_700_000, "різниця_грн": 39_800_000},
            },
            "поля_без_контуру": [],
            "зведена_відомість_закупівель": [],
            "інтелектуальна_віддача_господарства": {
                "історичні_керовані_втрати_грн": 4_200_000,
                "закрито_рішеннями_грн": 3_900_000,
                "економія_складу_грн": 450_000,
                "неадитивно_з_різницею": True,
            },
        }
        mock_client = ШІ.ЗаглушкаКлієнтаШІ(zero_cost=False)
        with tempfile.TemporaryDirectory() as tmpdir:
            daily_file = pathlib.Path(tmpdir) / "ai_daily.json"
            # Ставимо мізерну стелю на прогін ($0.001) — оцінка виклику перевищить ліміт ДО виклику клієнта
            eng = ШІ.ІнтелектШІ(
                client=mock_client,
                max_usd_per_field=0.001,
                max_usd_per_run=0.001,
                max_usd_per_day=0.001,
                daily_log_path=daily_file,
            )
            res = eng.резюме_господарства(farm_agg, organization_name="Агроінвест")
            self.assertTrue(res["fallback_used"])
            self.assertIn("budget_limit_exceeded", res["fallback_reason"])
            self.assertEqual(len(mock_client.recorded_requests), 0)  # API взагалі не викликано!
            self.assertFalse(res["оцінка_ШІ_не_перевірено"])
            self.assertNotIn("прибут", json.dumps(res, ensure_ascii=False).lower())
            self.assertNotIn("скаутинг", json.dumps(res, ensure_ascii=False).lower())

    def test_05_validator_catches_hallucinations_fake_ids_and_forbidden_words(self) -> None:
        """Валідатор відхиляє вигадані числа, неіснуючі id, слова «прибуток» / «скаутинг» і відсутній прапорець ШІ."""
        farm_agg = {
            "площа_з_контуром_га": 1051.0,
            "три_погоди_господарства": {
                "сухий": {"виручка_грн": 55_000_000, "витрати_усього_грн": 30_700_000, "різниця_грн": 24_300_000},
                "нормальний": {"виручка_грн": 67_800_000, "витрати_усього_грн": 32_700_000, "різниця_грн": 35_100_000},
                "вологий": {"виручка_грн": 72_500_000, "витрати_усього_грн": 32_700_000, "різниця_грн": 39_800_000},
            },
            "поля_без_контуру": [],
            "зведена_відомість_закупівель": [],
            "інтелектуальна_віддача_господарства": {
                "історичні_керовані_втрати_грн": 4_200_000,
                "закрито_рішеннями_грн": 3_900_000,
                "економія_складу_грн": 450_000,
                "неадитивно_з_різницею": True,
            },
        }
        base_valid = {
            "головні_висновки": [
                {"заголовок": "Нормальний рік", "деталі": "Різниця становить 35,10 млн грн на 1051 га.", "refs": ["FARM-BUDGET-NORMAL"]},
                {"заголовок": "Сухий рік", "деталі": "У посуху Різниця становить 24,3 млн грн.", "refs": ["FARM-BUDGET-DRY"]},
                {"заголовок": "Вологий рік", "деталі": "У вологий рік Різниця сягає 39,8 млн грн.", "refs": ["FARM-BUDGET-WET"]},
            ],
            "головні_ризики": [
                {"ризик": "Посуха", "вплив": "Зниження до 24,3 млн грн.", "що_зробити": "Контроль вологи.", "refs": ["FARM-BUDGET-DRY"]},
                {"ризик": "Витрати", "вплив": "Витрати 32,7 млн грн.", "що_зробити": "Фіксувати закупівлі.", "refs": ["FARM-BUDGET-NORMAL"]},
                {"ризик": "Дані", "вплив": "Потрібен контроль обліку.", "що_зробити": "Звірити залишки.", "refs": ["FARM-CONTOUR"]},
            ],
            "важелі_збереження_маржі": [
                {"важіль": "Склад", "оцінка_з_ядра": "Економія 450000 грн.", "умова_Ж6": "Враховано у закупівлях.", "refs": ["FARM-STOCK"]},
                {"важіль": "Закриття втрат", "оцінка_з_ядра": "Знято 3900000 грн втрат.", "умова_Ж6": "Закон Ж6: не додається до Різниці.", "refs": ["FARM-ROI-Ж6"]},
                {"важіль": "Оптимізація витрат", "оцінка_з_ядра": "Витрати 32,7 млн грн.", "умова_Ж6": "Рішення за людиною.", "refs": ["S7"]},
            ],
            "короткий_підсумок_власнику": "Очікувана Різниця 35,10 млн грн на 1051 га.",
            "оцінка_ШІ_не_перевірено": True,
        }

        # 1) Валідна відповідь проходить 100%
        eng_ok = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": copy.deepcopy(base_valid)}))
        res_ok = eng_ok.резюме_господарства(farm_agg)
        self.assertFalse(res_ok["fallback_used"])
        self.assertTrue(res_ok["оцінка_ШІ_не_перевірено"])
        self.assertEqual(res_ok["validation"]["verified_numbers_ratio"], 1.0)

        # 2) Галюциноване число (99 999 грн/га) → відхилено + fallback
        bad_num = copy.deepcopy(base_valid)
        bad_num["короткий_підсумок_власнику"] = "Очікувана Різниця 99999 грн/га."
        eng_num = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": bad_num}))
        res_num = eng_num.резюме_господарства(farm_agg)
        self.assertTrue(res_num["fallback_used"])
        self.assertIn("unverified_numbers", res_num["fallback_reason"])
        self.assertGreater(len(res_num["validation"]["unverified_numbers"]), 0)

        # 3) Вигаданий ref ID → відхилено + fallback
        bad_id = copy.deepcopy(base_valid)
        bad_id["головні_висновки"][0]["refs"] = ["FAKE-ID-999"]
        eng_id = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": bad_id}))
        res_id = eng_id.резюме_господарства(farm_agg)
        self.assertTrue(res_id["fallback_used"])
        self.assertIn("invalid_refs", res_id["fallback_reason"])

        # 4) Заборонене слово «прибуток» → відхилено + fallback із 0 слів «прибуток»
        bad_profit = copy.deepcopy(base_valid)
        bad_profit["короткий_підсумок_власнику"] = "Чистий прибуток господарства становить 35,10 млн грн."
        eng_prof = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": bad_profit}))
        res_prof = eng_prof.резюме_господарства(farm_agg)
        self.assertTrue(res_prof["fallback_used"])
        self.assertIn("forbidden_words", res_prof["fallback_reason"])
        self.assertNotIn("прибут", json.dumps(res_prof, ensure_ascii=False).lower())

        # 5) Заборонене слово «скаутинг» → відхилено + fallback із 0 слів «скаутинг»
        bad_scout = copy.deepcopy(base_valid)
        bad_scout["головні_ризики"][2]["що_зробити"] = "Провести скаутинг полів навесні."
        eng_sc = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": bad_scout}))
        res_sc = eng_sc.резюме_господарства(farm_agg)
        self.assertTrue(res_sc["fallback_used"])
        self.assertIn("forbidden_words", res_sc["fallback_reason"])
        self.assertNotIn("скаутинг", json.dumps(res_sc, ensure_ascii=False).lower())

        # 6) Забутий прапорець оцінка_ШІ_не_перевірено → програма ставить його сама, корисна відповідь не губиться (17.12)
        bad_flag = copy.deepcopy(base_valid)
        bad_flag["оцінка_ШІ_не_перевірено"] = False
        eng_fl = ШІ.ІнтелектШІ(client=ШІ.ЗаглушкаКлієнтаШІ(responder=lambda _r: {"parsed_json": bad_flag}))
        res_fl = eng_fl.резюме_господарства(farm_agg)
        self.assertFalse(res_fl["fallback_used"])
        self.assertTrue(res_fl["оцінка_ШІ_не_перевірено"])

    def test_06_three_ai_outputs_and_q2_model_routing_on_real_field(self) -> None:
        """Усі 3 виходи ШІ на реальному полі ZH_01_172: Sonnet 5.5 масово, Opus 5.5 точково, 0 мутацій ядра."""
        if not self.has_snapshot:
            self.skipTest("немає локального знімка бази")

        an_before = json.dumps(self.res_an, ensure_ascii=False, sort_keys=True)
        pipe_before = json.dumps(self.res_pipe, ensure_ascii=False, sort_keys=True)

        client = ШІ.ЗаглушкаКлієнтаШІ(zero_cost=True)
        eng = ШІ.ІнтелектШІ(client=client, dry_run=True, auto_escalate_opus=False)

        # (а) Агрономічний висновок для Паспорта поля → Sonnet 5.5
        out_a = eng.пояснити_розбір_поля(self.mem_agro, self.res_an, farm_name=self.agro_farm_name)
        self.assertFalse(out_a["fallback_used"])
        self.assertTrue(out_a["оцінка_ШІ_не_перевірено"])
        self.assertEqual(out_a["ai_meta"]["requested_model"], eng.sonnet_model)
        self.assertGreater(len(out_a["ланцюги_причин"]), 0)
        self.assertGreater(len(out_a["що_робити_наступного_сезону"]), 0)
        for h in out_a["гіпотези_нез_ясованого"]:
            self.assertTrue(h["оцінка_ШІ_не_перевірено"])
            self.assertGreater(len(h["що_зібрати"]), 0)
        # Перевірка маскування у фактичному запиті
        req_a_txt = client.recorded_requests[0]["user_content"]
        self.assertNotIn("Карпівці", req_a_txt)
        self.assertNotIn("ZH_01_172", req_a_txt)
        self.assertNotIn(self.agro_farm_name, req_a_txt)

        # (б) Крос-аудит рішень S1..S7 → з use_opus=True йде на Opus 5.5
        out_b = eng.крос_аудит_планування(
            self.mem_agro,
            self.res_pipe,
            rozbir_res=self.res_an,
            budget_res=self.bud_out,
            farm_name=self.agro_farm_name,
            use_opus=True,
        )
        self.assertFalse(out_b["fallback_used"])
        self.assertTrue(out_b["оцінка_ШІ_не_перевірено"])
        self.assertEqual(out_b["ai_meta"]["requested_model"], eng.opus_model)
        self.assertTrue(out_b["ai_meta"]["opus_escalated"])
        self.assertEqual(len(out_b["пояснення_етапів"]), 7)
        self.assertIn(out_b["загальна_оцінка_узгодженості"], ("узгоджено", "потрібна_увага", "виявлено_конфлікт"))

        # (в) Резюме для власника по господарству/бюджету
        out_c = eng.резюме_господарства(
            self.farm_agg,
            field_summaries=[{
                "field_id": self.mem_agro.field_id,
                "field_name": self.mem_agro.field_name,
                "area_ha": self.mem_agro.area_ha,
                "crop": "Кукурудза",
            }],
            organization_name=self.agro_farm_name,
        )
        self.assertFalse(out_c["fallback_used"])
        self.assertTrue(out_c["оцінка_ШІ_не_перевірено"])
        self.assertEqual(len(out_c["головні_висновки"]), 3)
        self.assertEqual(len(out_c["головні_ризики"]), 3)
        self.assertEqual(len(out_c["важелі_збереження_маржі"]), 3)

        # Нуль заборонених слів у всіх 3 виходах та 0 мутацій об'єктів ядра
        for out in (out_a, out_b, out_c):
            dump = json.dumps(out, ensure_ascii=False).lower()
            self.assertNotIn("прибут", dump)
            self.assertNotIn("скаутинг", dump)
        self.assertEqual(an_before, json.dumps(self.res_an, ensure_ascii=False, sort_keys=True))
        self.assertEqual(pipe_before, json.dumps(self.res_pipe, ensure_ascii=False, sort_keys=True))
        self.assertEqual(eng.зведення_витрат()["calls_count"], 3)
        self.assertEqual(eng.зведення_витрат()["total_usd"], 0.0)

    def test_07_queue_integration_off_by_default_and_dry_run_with_ai(self) -> None:
        """У шлюз_і_черга.py ШІ вимкнений за замовчуванням; при with_ai=True / *_ші з dry-run пише канонічні профілі + ai_usage_log."""
        if not self.has_snapshot:
            self.skipTest("немає локального знімка бази")

        gw_local = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        gw_local.farm_resources_by_org[self.agro_org_id] = {
            "resources": copy.deepcopy(ТЕСТ_РЕСУРСИ),
            "machines": copy.deepcopy(ТЕСТ_МАШИНИ),
            "op_rates": copy.deepcopy(ТЕСТ_ТАРИФИ),
        }

        # 1) Типово ШІ вимкнений: висновок_ші та ai_usage_log відсутні
        obr_off = ШЧ.ОбробникЧергиМозку(gw_local)
        obr_off.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        gw_local.brain_jobs.append({
            "id": 201,
            "organization_id": self.agro_org_id,
            "field_id": self.agro_field_id,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {"profile": "розбір_сезону"},
            "status": "чекає",
        })
        done_off = obr_off.обробити_чергу(макс_завдань=5)
        self.assertEqual(done_off[0]["status"], "готово")
        self.assertNotIn("ai_usage_summary", done_off[0])
        run_off = gw_local.brain_field_latest[(self.agro_org_id, self.agro_field_id, 2025, "розбір_сезону")]
        self.assertNotIn("висновок_ші", run_off["page"])
        self.assertNotIn("ai_usage_log", run_off["why"])

        # 2) Із with_ai=True та ai_dry_run=True на господарстві (псевдоніми *_ші → канонічні профілі БД!)
        obr_ai = ШЧ.ОбробникЧергиМозку(gw_local, ai_dry_run=True)
        obr_ai.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        gw_local.brain_jobs.append({
            "id": 202,
            "organization_id": self.agro_org_id,
            "field_id": None,
            "season": 2025,
            "reason": "вручну",
            "trigger_ref": {
                "with_ai": True,
                "ai_dry_run": True,
                "profiles": ["розбір_сезону_ші", "пайплайн_ші", "бюджет_варіанти"],
            },
            "status": "чекає",
        })
        done_ai = obr_ai.обробити_чергу(макс_завдань=5)
        self.assertEqual(done_ai[0]["status"], "готово")
        written_profiles = {r["profile"] for r in done_ai[0]["recalculated_runs"]}
        # Профілі в brain_run відповідають CHECK-обмеженню бази!
        self.assertEqual(written_profiles, {"розбір_сезону", "пайплайн_технології", "бюджет_варіанти"})

        an_latest = gw_local.brain_field_latest[(self.agro_org_id, self.agro_field_id, 2025, "розбір_сезону")]
        self.assertIn("висновок_ші", an_latest["page"])
        self.assertTrue(an_latest["page"]["висновок_ші"]["оцінка_ШІ_не_перевірено"])
        self.assertIn("ai_usage_log", an_latest["why"])

        pipe_latest = gw_local.brain_field_latest[(self.agro_org_id, self.agro_field_id, 2025, "пайплайн_технології")]
        self.assertIn("крос_аудит_ші", pipe_latest["page"])
        self.assertTrue(pipe_latest["page"]["крос_аудит_ші"]["оцінка_ШІ_не_перевірено"])
        self.assertIn("ai_usage_log", pipe_latest["why"])

        # Резюме господарства та облік токенів присутні у підсумку завдання
        self.assertIn("ai_farm_summary", done_ai[0])
        self.assertEqual(len(done_ai[0]["ai_farm_summary"]["головні_висновки"]), 3)
        self.assertIn("ai_usage_summary", done_ai[0])
        self.assertEqual(done_ai[0]["ai_usage_summary"]["calls_count"], 3)
        self.assertEqual(done_ai[0]["ai_usage_summary"]["total_usd"], 0.0)

    def test_08_derived_sums_differences_per_ha_pass_invented_do_not(self) -> None:
        """Різниця сухий/нормальний року, її частка на гектар і підсумок «тис./млн» проходять; вигадане — ні (17.12)."""
        from app.core.мозок import інтелект_ші as ШІ

        al = {4587627.0, 5461086.0, 5846667.0, 104.9}
        d = ШІ._похідні_числа(al, {"площа_з_контуром_га": 104.9})
        ok = lambda v, s, dec: ШІ._число_підтверджено(v, s, al, d, dec)
        self.assertTrue(ok(873459.0, None, 0))   # 5 461 086 − 4 587 627
        self.assertTrue(ok(873.0, "тис.", 0))
        self.assertTrue(ok(0.87, "млн", 2))
        self.assertTrue(ok(8327.0, None, 0))     # різниця ÷ 104,9 га
        self.assertTrue(ok(1259040.0, None, 0))  # 5 846 667 − 4 587 627
        self.assertFalse(ok(12000.0, None, 0))
        self.assertFalse(ok(900.0, "тис.", 0))
        self.assertFalse(ok(1300000.0, None, 0))

    def test_09_local_unmasking_and_selective_opus_routing(self) -> None:
        """Локальний результат повертає реальну назву поля (у всіх відмінках Поле-А), а Opus викликається лише точково."""
        if not self.has_snapshot:
            self.skipTest("немає локального знімка бази")

        def responder_with_declensions(_req):
            return {
                "parsed_json": {
                    "індивідуальність_поля": "Поле-А має кислу реакцію ґрунту; для Поля-А потрібне вапнування, а в Полі-А є резерв.",
                    "головний_висновок": "На Полі-А зафіксовано розрив продуктивності.",
                    "ланцюги_причин": [{"причина": "Кислотність", "роль": "головна", "втрата_грн_га": None, "пояснення": "Поле-А потребує корекції pH.", "refs": ["S3"]}],
                    "гіпотези_нез_ясованого": [{"гіпотеза": "Перевірити щільність на Полі-А", "оцінка_ШІ_не_перевірено": True, "що_зібрати": ["Пенетрометрія"], "чому_важливо": "Уточнить обробіток.", "refs": ["S5"]}],
                    "що_робити_наступного_сезону": [{"пріоритет": 1, "дія": "Вапнування Поля-А", "ефект_або_мета": "Стабілізація pH", "refs": ["S3"]}],
                    "оцінка_ШІ_не_перевірено": True,
                }
            }

        cl = ШІ.ЗаглушкаКлієнтаШІ(responder=responder_with_declensions, zero_cost=True)
        eng = ШІ.ІнтелектШІ(client=cl, dry_run=True, auto_escalate_opus=True)
        out = eng.пояснити_розбір_поля(self.mem_agro, self.res_an, farm_name=self.agro_farm_name)
        # У зовнішній запит пішло замасковане Поле-А
        self.assertIn("Поле-А", cl.recorded_requests[0]["user_content"])
        self.assertNotIn(self.mem_agro.field_name, cl.recorded_requests[0]["user_content"])
        # У локальному результаті для екрана повернуто реальну назву поля (не UUID і не Поле-А)
        dump = json.dumps(out, ensure_ascii=False)
        self.assertNotIn("Поле-А", dump)
        self.assertNotIn("Поля-А", dump)
        self.assertNotIn("Полі-А", dump)
        self.assertIn(self.mem_agro.field_name, dump)
        self.assertNotIn(self.mem_agro.field_id, out["індивідуальність_поля"])

        # Селективна маршрутизація Opus: звичайний аудит з узгодженими переговорами йде на Sonnet 5.5
        eng_route = ШІ.ІнтелектШІ(dry_run=True, auto_escalate_opus=True)
        pipe_norm = copy.deepcopy(self.res_pipe)
        pipe_norm["базові_сигнали_перегляду"] = [{"signal_id": "SIG-1", "severity": "високий_ризик", "emitter_stage": "захист", "target_stage": "обробіток"}]
        out_sonnet = eng_route.крос_аудит_планування(self.mem_agro, pipe_norm, rozbir_res=self.res_an, farm_name=self.agro_farm_name)
        self.assertFalse(out_sonnet["fallback_used"])
        self.assertEqual(out_sonnet["ai_meta"]["requested_model"], eng_route.sonnet_model)
        self.assertFalse(out_sonnet["ai_meta"]["opus_escalated"])

        # Нерозв'язаний блокуючий конфлікт → точкова ескалація на Opus 5.5
        pipe_block = copy.deepcopy(self.res_pipe)
        pipe_block["базові_сигнали_перегляду"] = [{"signal_id": "SIG-BLOCK-UNRESOLVED", "severity": "блокуючий_конфлікт", "emitter_stage": "захист", "target_stage": "ротація"}]
        out_opus = eng_route.крос_аудит_планування(self.mem_agro, pipe_block, rozbir_res=self.res_an, farm_name=self.agro_farm_name)
        self.assertFalse(out_opus["fallback_used"])
        self.assertEqual(out_opus["ai_meta"]["requested_model"], eng_route.opus_model)
        self.assertTrue(out_opus["ai_meta"]["opus_escalated"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
