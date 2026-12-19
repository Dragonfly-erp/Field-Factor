# -*- coding: utf-8 -*-
"""Хвиля 0 (18.12.2026): Цільові автотести на всі 14 P0-виправлень пожежної безпеки ядра та ШІ ($0.00, без мережі)."""
from __future__ import annotations

import datetime as dt
import json
import pathlib
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import живлення_ontario as ONT
from app.core import контракт_розвязувача as КР
from app.core.лічильник_ядра import відставання as ВІД
from app.core.лічильник_ядра import вода as ВОДА
from app.core.лічильник_ядра import показники_погоди as ППГ
from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import захист_варіанти as ЗВар
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import інтелект_ші as ШІ
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import радари_етапів as РЕ
from app.core.мозок import ротація_варіанти as РВар
from app.core.мозок import сценарій_що_якщо as ЩЯ
from app.core.мозок import шлюз_і_черга as ШЧ

ЗНІМОК = pathlib.Path(r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")


class TestWave0P0Safety(unittest.TestCase):
    def test_p0_01_protection_no_corn_fallback_for_soy_rapeseed_pea_or_unknown(self) -> None:
        self.assertEqual(ЗВар._нормалізувати_культуру_ключа("Соя"), "соя")
        self.assertEqual(ЗВар._нормалізувати_культуру_ключа("Ріпак озимий"), "ріпак")
        self.assertEqual(ЗВар._нормалізувати_культуру_ключа("Горох"), "горох")
        # Гречка й льон олійний отримали власні схеми захисту (Хвиля 13, 19.12) — тепер мають ключ,
        # а не None; інваріант «немає підстановки кукурудзи» перевіряємо на справді невідомій культурі.
        self.assertEqual(ЗВар._нормалізувати_культуру_ключа("Гречка"), "гречка")
        self.assertEqual(ЗВар._нормалізувати_культуру_ключа("Льон олійний"), "льон олійний")
        self.assertIsNone(ЗВар._нормалізувати_культуру_ключа("Невідома культура Х"))
        # Жодного мезотріону / нікосульфурону / 2,4-Д на сої, ріпаку й горосі!
        corn_only = ("мезотріон", "нікосульфурон", "2,4-д", "тербутилазин")
        for ck in ("соя", "ріпак", "горох"):
            txt = json.dumps(ЗВар._СХЕМИ_КУЛЬТУР[ck], ensure_ascii=False).lower()
            for banned in corn_only:
                self.assertNotIn(banned, txt, f"{banned} потрапив у схему {ck}!")
        # Заборонених у ЄС ДР немає у базових схемах
        all_txt = json.dumps(ЗВар._СХЕМИ_КУЛЬТУР, ensure_ascii=False).lower()
        for eu_old in ("карбендазим", "ацетохлор", "тіаклоприд"):
            self.assertNotIn(eu_old, all_txt)

    def test_p0_02_ontario_winter_crops_and_owner_rules_n_cap(self) -> None:
        self.assertIn("Пшениця озима", ONT.ВИНОС_НА_1Т)
        self.assertIn("Ріпак озимий", ONT.ВИНОС_НА_1Т)
        r_ont = ONT.розрахунок_зони({"P_olsen": 10.0, "K": 120.0}, "Пшениця озима", 6.0)
        self.assertNotEqual(r_ont.get("стан"), "невідомо")

        # Стеля N читається з реєстру правил Власника (ВЛ-N-MAX-БОГАРА / ВЛ-N-MAX-ПОЛИВ-ВЕРХ)
        class _FakeReg:
            def значення(self, rid: str):
                if rid == "ВЛ-N-MAX-БОГАРА":
                    return 82.0
                if rid == "ВЛ-N-MAX-ПОЛИВ-ВЕРХ":
                    return 138.0
                raise KeyError(rid)

        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "нормальний", реєстр_правил=_FakeReg()), 82.0)
        self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", "нормальний", полив=True, реєстр_правил=_FakeReg()), 138.0)

    def test_p0_03_memory_separates_olsen_and_bray_phosphorus(self) -> None:
        raw_export = {
            "organization_id": "org-test",
            "field_id": "fld-test",
            "field": {"id": "fld-test", "name": "Тест-Ольсен", "area": 50.0, "seasons": {}},
            "soil_campaign_fields": [
                {
                    "field_id": "fld-test",
                    "detail": {
                        "zone_samples": [
                            {"zone": "Z1", "zone_area_ha": 50.0, "values": {"ph_h2o_1_1": 6.2, "p_olsen_mg_kg": 18.0}},
                        ],
                        "grid_samples": [],
                    },
                }
            ],
        }
        mem = ПМ.запис_сайту_у_пам_ять(raw_export, season=2025)
        self.assertEqual(len(mem.soil_zones), 1)
        z = mem.soil_zones[0]
        self.assertEqual(z.get("P_olsen"), 18.0)
        self.assertEqual(z.get("P_метод"), "olsen")
        self.assertNotIn("P_bray", z)

    def test_p0_04_p0_06_p0_07_budget_no_double_drying_seeds_in_proc_and_missing_price_none(self) -> None:
        raw_export = {
            "organization_id": "org-test",
            "field_id": "fld-bud",
            "field": {
                "id": "fld-bud",
                "name": "Тест-Бюджет",
                "area": 100.0,
                "seasons": {"2025": {"crop": "Кукурудза", "yield_t_ha": 8.5}},
            },
        }
        mem = ПМ.запис_сайту_у_пам_ять(raw_export, season=2025)
        from app.core.мозок import контекст_плану as КП

        ctx = КП.ПланКонтекстПоля(field_id="fld-bud", season=2026)
        # Імітуємо S2 із реальними ключами `сорт_гібрид` і `потреба_по` + S6 із `вартість_комбайнів_грн_га` і `вартість_сушіння_грн_га`
        ctx.stage_outputs["посів"] = {
            "варіанти": [{
                "рішення_етапу": {
                    "культура": "Кукурудза",
                    "сорт_гібрид": "ДКС 3972",
                    "потреба_по": 105.0,
                    "ціна_по_грн": 5000.0,
                    "вартість_насіння_грн_га": 5250.0,
                }
            }]
        }
        ctx.stage_outputs["збирання"] = {
            "варіанти": [{
                "рішення_етапу": {
                    "вартість_комбайнів_грн_га": 2200.0,
                    "вартість_очищення_грн_га": 300.0,
                    "вартість_сушіння_грн_га": 1500.0,
                    "прямі_витрати_грн_га": 4000.0,  # вже включає сушіння 1500!
                }
            }]
        }
        # 1) Перевірка P0-4 (сушіння рівно 1 раз у нормальний і 0 у сухий) і P0-6 (насіння в proc_items)
        out_full = БВар.оцінити_бюджет_поля(
            mem,
            target_season=2026,
            культура="Кукурудза",
            урожай_т_га=8.5,
            include_ops_in_budget=True,
            cross_ctx=ctx,
            статті_грн_га={"насіння": 5250.0, "добрива": 6000.0, "захист_база": 3000.0, "обробіток_роботи": 1000.0},
            farm_resources=[{"kind": "product", "name": "Кукурудза", "price_uah": 8000.0}],
        )
        dec = out_full["варіанти"][0]["рішення_етапу"]
        # Роботи у сухому році = обробіток 1000 + комбайн 2200 + очищення 300 = 3500 (БЕЗ сушіння 1500!)
        self.assertEqual(dec["три_погоди"]["сухий"]["роботи_і_сушіння_грн_га"], 3500.0)
        # Роботи у нормальному році = 3500 + сушіння 1500 (РІВНО ОДИН РАЗ, не 6500!) = 5000
        self.assertEqual(dec["три_погоди"]["нормальний"]["роботи_і_сушіння_грн_га"], 5000.0)
        # Насіння присутнє в закупівлі (P0-6)
        seed_proc = [it for it in dec["відомість_закупівель"] if it["категорія"] == "насіння"]
        self.assertEqual(len(seed_proc), 1)
        self.assertEqual(seed_proc[0]["назва"], "ДКС 3972")
        self.assertEqual(seed_proc[0]["кількість"], 105.0)

        # 2) Перевірка P0-7: якщо бракує ціни добрив -> Різниця чесно None (не виручка - 0!)
        out_miss = БВар.оцінити_бюджет_поля(
            mem,
            target_season=2026,
            культура="Кукурудза",
            урожай_т_га=8.5,
            cross_ctx=ctx,
            статті_грн_га={"насіння": 5250.0, "добрива": None, "захист_база": 3000.0},
            farm_resources=[{"kind": "product", "name": "Кукурудза", "price_uah": 8000.0}],
        )
        dec_m = out_miss["варіанти"][0]["рішення_етапу"]
        self.assertIn("добрива", dec_m["відсутні_ціни"])
        self.assertIsNone(dec_m["три_погоди"]["нормальний"]["різниця_грн_га"])
        self.assertIsNotNone(dec_m["три_погоди"]["нормальний"]["причина_неповної_різниці"])

    def test_p0_05_whatif_nitrogen_cut_never_shows_fake_margin_gain(self) -> None:
        if not ЗНІМОК.exists():
            self.skipTest("Локальний знімок бази відсутній")
        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        obr = ШЧ.ОбробникЧергиМозку(gw)
        obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        b = next(x for x in obr._прив_язки() if "4ad23e55" in x["field_id"])
        mem = obr._побудувати_пам_ять(b["organization_id"], b["field_id"], 2025, примусово_експорт=True)
        res = ЩЯ.порахувати_сценарій_що_якщо(mem, {"preset_id": "n_minus_20"}, target_season=2026, реєстр_правил=obr.правила)
        self.assertTrue(res["сценарій"].get("різниця_потребує_кривої_N"))
        self.assertIsNone(res["сценарій"]["три_погоди"]["нормальний"]["різниця_грн_га"])
        self.assertIsNone(res["дельта_погод"]["нормальний"]["дельта_різниці_грн_га"])

    def test_p0_08_waterlogging_persists_after_60mm_storm_on_saturated_clay(self) -> None:
        # Відтворення 60 мм зливи у вегетацію кукурудзи на важкій глині (AWC=180 мм/м -> K_дрен=7 мм/добу)
        d0 = dt.date(2024, 7, 1)
        rows = {}
        for i in range(460):
            d = d0 + dt.timedelta(days=i)
            # До 2025-05-15 підтримуємо вологий ґрунт; 2025-05-16 злива 60 мм, далі 10 сухих днів
            if d == dt.date(2025, 5, 16):
                p_mm = 60.0
            elif dt.date(2025, 5, 1) <= d <= dt.date(2025, 5, 15):
                p_mm = 15.0
            elif dt.date(2025, 5, 17) <= d <= dt.date(2025, 5, 26):
                p_mm = 0.0
            else:
                p_mm = 4.0
            rows[d.isoformat()] = {"P": p_mm, "T": 18.0, "ET0": 3.0}
        фази = {
            "сівба": "2025-04-20",
            "кінець_початкової": "2025-05-15",
            "змикання": "2025-06-15",
            "цвітіння_поч": "2025-07-05",
            "цвітіння": "2025-07-15",
            "цвітіння_кін": "2025-07-25",
            "початок_спаду": "2025-08-15",
            "половина_спаду": "2025-09-01",
            "стиглість": "2025-09-25",
        }
        res = ВОДА.баланс(rows, "Кукурудза на зерно", фази, запас_мм_м=180.0, корені_м=1.0, старт=0.95)
        перезв = res.get("перезволоження_гіпоксія") or {}
        вег = перезв.get("вегетація") or {}
        self.assertGreaterEqual(int(вег.get("макс_діб_поспіль") or 0), 3)
        self.assertIn(перезв.get("ризик"), ("помірний", "високий"))

    def test_p0_09_snowpack_depth_prevents_false_bare_frost(self) -> None:
        # 10 січня випало 35 см снігу, 11–15 січня ясні морозні ночі -18.5 °C (snowfall_sum = 0, T <= -10 °C)
        добові = {}
        start = dt.date(2024, 11, 1)
        for i in range(155):
            d = start + dt.timedelta(days=i)
            k = d.isoformat()
            if d == dt.date(2025, 1, 10):
                добові[k] = {"T": -5.0, "Tmin": -8.0, "Tmax": -2.0, "сніг_см": 35.0, "P": 10.0}
            elif dt.date(2025, 1, 11) <= d <= dt.date(2025, 1, 15):
                добові[k] = {"T": -14.0, "Tmin": -18.5, "Tmax": -10.0, "сніг_см": 0.0, "P": 0.0}
            else:
                добові[k] = {"T": -2.0, "Tmin": -4.0, "Tmax": 0.0, "сніг_см": 0.0, "P": 1.0}
        res = ППГ.морози_відлиги_і_вузол(добові, "Пшениця озима", 2025, фази={}, вікна={})
        # При 35 см снігового покриву НЕ має бути критичних морозів по голій землі!
        t_bare = res.get("мороз_без_снігу_C")
        self.assertTrue(t_bare is None or t_bare > -15.0, f"Хибний мороз по голій землі: {t_bare}")
        avg_snow = (res.get("сніг_у_дні_морозів") or {}).get("сер_сніг_см")
        self.assertIsNotNone(avg_snow)
        self.assertGreaterEqual(float(avg_snow), 30.0)

    def test_p0_10_rotation_white_mold_hosts_and_winter_rapeseed_months(self) -> None:
        hosts = РВар._господарі_білої_гнилі_з_неба()
        self.assertTrue(len(hosts) >= 1, "Список господарів білої гнилі порожній!")
        # Травневе внесення (2025-05-15) перед сівбою озимого ріпаку в серпні 2025 (план 2026) -> 3 місяці, ранні ярі -> 11, пізні ярі -> 12!
        m_rap = РВар._місяців_до_сівби_культури(2025, "2025-05-15", 2026, "Ріпак озимий")
        self.assertEqual(m_rap, 3)
        m_pea = РВар._місяців_до_сівби_культури(2025, "2025-05-15", 2026, "Горох")
        self.assertEqual(m_pea, 11)
        m_corn = РВар._місяців_до_сівби_культури(2025, "2025-05-15", 2026, "Кукурудза")
        self.assertEqual(m_corn, 12)

    def test_p0_11_p0_12_ai_sign_inversion_units_intent_masking_and_human_atoms(self) -> None:
        # 1) Інверсія знаку: у ядрі -12500, ШІ пише +12500 -> ВІДХИЛЕНО!
        pkt = ШІ.ЗрізФактівЯдра(
            task="what_if_scenario",
            field_key="f1",
            facts_payload={"дельта_різниці_грн_га": -12500.0},
            allowed_ids={"S7"},
            allowed_numbers={12500.0, -12500.0},
        )
        _, bad_plus = ШІ._витягти_і_перевірити_числа(
            {"головний_інсайт": "Зміна Різниці складе +12500 грн/га."},
            pkt.allowed_numbers,
            pkt.derived_numbers,
            pkt.signed_numbers,
        )
        self.assertTrue(len(bad_plus) >= 1, "Інверсія знаку -12500 -> +12500 пройшла валідатор!")
        _, ok_minus = ШІ._витягти_і_перевірити_числа(
            {"головний_інсайт": "Зміна Різниці складе -12500 грн/га."},
            pkt.allowed_numbers,
            pkt.derived_numbers,
            pkt.signed_numbers,
        )
        self.assertEqual(ok_minus, [])

        # 2) Вигадані малі дози 0..7 з одиницями («4 т/га», «pH 6») -> ВІДХИЛЕНО!
        _, bad_unit = ШІ._витягти_і_перевірити_числа(
            {"головний_інсайт": "Внести 4 т/га вапна при pH 6."},
            pkt.allowed_numbers,
            pkt.derived_numbers,
            pkt.signed_numbers,
        )
        self.assertTrue(len(bad_unit) >= 2, f"Вигадані малі дози пройшли: {bad_unit}")

        # 3) Інтент «замість соняшнику посіяти кукурудзу» -> force_crop = Кукурудза
        intent = ШІ._виявити_інтент_що_якщо("А якщо замість соняшнику посіяти кукурудзу?")
        self.assertIsNotNone(intent)
        self.assertEqual(intent["force_crop"], "Кукурудза")

        # 4) Відмінки назв господарства маскуються
        mask = ШІ.МаскаКонтекстуШІ(farm_names=["Агроінвест"])
        masked = mask.сховати_текст("У господарстві Агроінвесту прийнято план Агроінвестом.")
        self.assertNotIn("Агроінвест", masked)

        # 5) Олюднення технічних ключів атомів
        humanized = ШІ._олюднити_ключі_атомів_об_єкт({"коротка_відповідь": "Показник nutrition.n_total_kg_ha відсутній."})
        self.assertNotIn("nutrition.n_total_kg_ha", humanized["коротка_відповідь"])
        self.assertIn("внесений азот за сезон", humanized["коротка_відповідь"])

    def test_p0_14_radars_include_s5_s6_s7_and_k34_raw_lag(self) -> None:
        r_zero = РЕ.побудувати_радар_ризиків("ротація", {"ґрунтові_хвороби_і_нематоди": {"значення": 0.1, "статус": "known"}})
        r_s6_high = РЕ.побудувати_радар_ризиків("збирання", {"мікотоксини_і_якість": {"значення": 0.88, "статус": "known"}})
        r_s7_high = РЕ.побудувати_радар_ризиків("бюджет", {"касовий_розрив_і_витрати": {"значення": 0.82, "статус": "known"}})
        r2_ok = РЕ.побудувати_радар_цінності("ротація", {"доказовість_опори": {"значення": 0.8, "статус": "known"}})
        зв1, _ = РЕ.звести_радари_технології({
            "ротація": (r_zero, r2_ok),
            "збирання": (r_s6_high, r2_ok),
            "бюджет": (r_s7_high, r2_ok),
        })
        self.assertGreaterEqual(float(зв1["пік_ризику"]), 0.88)

        # К-34: 3 роки поспіль −15 % має спрацьовувати попри стискання Емпіричного Байєса!
        hist = [
            {"рік": 2022, "культура": "Кукурудза", "урожай_поля_т_га": 8.5, "опора_року_т_га": 10.0},
            {"рік": 2023, "культура": "Кукурудза", "урожай_поля_т_га": 8.5, "опора_року_т_га": 10.0},
            {"рік": 2024, "культура": "Кукурудза", "урожай_поля_т_га": 8.5, "опора_року_т_га": 10.0},
        ]
        lag = ВІД.розділити_відставання(10.0, 8.5, hist, поточна_культура="Кукурудза")
        self.assertIsNotNone(lag["постійне_відставання"]["завдання"])
        self.assertIn("К-34", lag["постійне_відставання"]["завдання"])

    def test_p0_11_queue_form3_enforces_daily_2usd_limit(self) -> None:
        if not ЗНІМОК.exists():
            self.skipTest("Локальний знімок бази відсутній")
        gw = ШЧ.ПідставнийШлюзЗіЗнімка(ЗНІМОК)
        obr = ШЧ.ОбробникЧергиМозку(gw)
        obr.оновити_знання_зі_шлюзу(оновити_довідники=True, оновити_правила=True)
        b = next(x for x in obr._прив_язки() if "4ad23e55" in x["field_id"])
        captured: dict[str, object] = {}
        orig_factory = ШІ.створити_інтелект_форми3

        def _spy_factory(**kwargs):
            eng = orig_factory(**kwargs)
            captured["max_usd_per_day"] = eng.tracker.max_usd_per_day
            captured["max_usd_per_run"] = eng.tracker.max_usd_per_run
            captured["daily_log_path"] = eng.tracker.daily_log_path
            return eng

        # Імітуємо чергу Форми 3 із with_ai=True та ai_dry_run=True (без ін'єктованого self._ai_engine)
        job = {
            "id": 999001,
            "organization_id": b["organization_id"],
            "field_id": b["field_id"],
            "reason": "ручний",
            "trigger_ref": {
                "mode": "what_if_scenario",
                "season": 2025,
                "with_ai": True,
                "ai_dry_run": True,
                "scenario": {"preset_id": "price_minus_15"},
            },
        }
        orig_claim = gw.викликати

        def _wrap_call(action, payload=None):
            if action == "claim":
                return {"job": job}
            if action == "finish":
                return {"ok": True}
            return orig_claim(action, payload)

        gw.викликати = _wrap_call  # type: ignore[method-assign]
        ШІ.створити_інтелект_форми3 = _spy_factory  # type: ignore[assignment]
        try:
            res = obr.обробити_одне_завдання()
        finally:
            ШІ.створити_інтелект_форми3 = orig_factory  # type: ignore[assignment]
        self.assertIsNotNone(res)
        self.assertEqual(captured.get("max_usd_per_day"), ШІ.ФОРМА3_МАКС_USD_ДЕНЬ)
        self.assertEqual(captured.get("max_usd_per_run"), ШІ.ФОРМА3_МАКС_USD_WHATIF)
        # У бойовому режимі (dry_run=False) обов'язково підключений стійкий файл денного лічильника
        live_eng = ШІ.створити_інтелект_форми3(dry_run=False, client=ШІ.ЗаглушкаКлієнтаШІ(zero_cost=True))
        self.assertEqual(live_eng.tracker.max_usd_per_day, ШІ.ФОРМА3_МАКС_USD_ДЕНЬ)
        self.assertIsNotNone(live_eng.tracker.daily_log_path)

    def test_zero_forbidden_lexicon_in_solver_contract(self) -> None:
        self.assertIn("Можлива закупівля", КР.ЗАКУПІВЛЯ[КР.МОЖЛИВА])


if __name__ == "__main__":
    unittest.main(verbosity=2)
