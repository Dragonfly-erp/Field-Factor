# -*- coding: utf-8 -*-
"""Перевірки чотиризначного рушія умов, схеми й 30 механізмів Неба, правил Власника,
`FieldMemoryView` і воріт післядії в сівозміні (Крок 1, завдання 1)."""
from __future__ import annotations

import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from app.core import кабінет as КАБ
from app.core import ротація_господарства as РГ
from app.core import ротація_поля as РП
from app.core.кухня import логіка as Л
from app.core.мозок import (
    CONFLICT,
    FALSE,
    TRUE,
    UNKNOWN,
    AtomRecord,
    AtomValue,
    МенеджерМозку,
    ПомилкаПам_ятіПоля,
    ПомилкаПравилаВласника,
    ПомилкаСхемиМеханізму,
    РеєстрПравилВласника,
    evaluate_ast,
    evaluate_mechanism,
    завантажити_небо_типове,
    запис_сайту_у_пам_ять,
    зібрати_небо,
    оцінити_ворота_сівозміни,
    перевірити_запис_механізму,
    підставити_ворота_у_дані_господарства,
    розібрати_сезон_поля,
)


class ТестРушіяУмов(unittest.TestCase):
    """Пункт 1: чотиризначна логіка як розширення `кухня/логіка.py` та 5 розширень."""

    def test_сумісність_із_кухня_логіка_та_таблиці_істинності(self):
        # Предикат у старому форматі `кухня/логіка.py` виконується напряму нашим рушієм
        старий_предикат = {
            "оп": "and",
            "аргументи": [
                {"оп": "lt", "вхід": {"атом": "x"}, "значення": 5.5},
                {"оп": "in", "вхід": {"атом": "kind"}, "значення": ["A", "B"]},
            ],
        }
        входи = {
            "x": Л.Значення(Л.ВІДОМО, 4.8),
            "kind": Л.Значення(Л.ВІДОМО, "A"),
        }
        ст_кухня = Л.оцінити(старий_предикат, lambda вх: входи[вх["атом"]])
        ст_рушій, _ = evaluate_ast(старий_предикат, входи)
        self.assertEqual(ст_кухня, TRUE)
        self.assertEqual(ст_рушій, ст_кухня)

        # Інтервальне значення `Значення`: [4.0; 6.0] < 5.0 -> UNKNOWN; [4.0; 4.9] < 5.0 -> TRUE
        ст_інт_невід, _ = evaluate_ast(
            {"op": "lt", "left": {"atom": "x"}, "right": {"const": 5.0}},
            {"x": AtomValue(Л.ВІДОМО, None, lower=4.0, upper=6.0)},
        )
        self.assertEqual(ст_інт_невід, UNKNOWN)
        ст_інт_так, _ = evaluate_ast(
            {"op": "lt", "left": {"atom": "x"}, "right": {"const": 5.0}},
            {"x": AtomValue(Л.ВІДОМО, None, lower=4.0, upper=4.9)},
        )
        self.assertEqual(ст_інт_так, TRUE)

        # Стан `нижче виявлення` (0..межа): нижче 0.5 при порівнянні < 1.0 -> TRUE
        ст_нв, _ = evaluate_ast(
            {"op": "lt", "left": {"atom": "dl"}, "right": {"const": 1.0}},
            {"dl": Л.Значення(Л.НИЖЧЕ_ВИЯВЛЕННЯ, upper=0.5) if False else Л.Значення(Л.НИЖЧЕ_ВИЯВЛЕННЯ, верхня=0.5)},
        )
        self.assertEqual(ст_нв, TRUE)

        # Стан `конфлікт` поширюється без замовчування
        ст_конф, тр_конф = evaluate_ast(
            {"op": "gt", "left": {"atom": "c"}, "right": {"const": 10}},
            {"c": AtomValue(Л.КОНФЛІКТ, None, conflict_sources=["S1", "S2"])},
        )
        self.assertEqual(ст_конф, CONFLICT)
        self.assertTrue(тр_конф.conflicts)

    def test_п_ять_розширень_та_чисте_збирання_missing(self):
        # 1) exists + 3) lookup_tuple + 4) months_between + coalesce
        ast_node = {
            "op": "exists",
            "collection": {"atom": "events"},
            "var": "e",
            "where": {
                "op": "and",
                "args": [
                    {
                        "op": "lt",
                        "left": {"months_between": [{"var": "e.d"}, {"coalesce": [{"ctx": "target_d"}, {"atom": "default_d"}]}]},
                        "right": {"lookup_tuple": "limits", "keys": [{"var": "e.code"}, {"ctx": "group"}]},
                    },
                    {"op": "contains", "left": {"var": "e.tags"}, "right": {"const": "active"}},
                ],
            },
        }
        refs = {"limits": {"K1|G1": 12}}
        atoms = {
            "default_d": "2026-09-01",
            "events": [
                {"code": "K1", "d": "2026-03-01", "tags": ["active", "checked"]},
            ],
        }
        st1, tr1 = evaluate_ast(ast_node, atoms, {"group": "G1"}, refs)
        self.assertEqual(st1, TRUE)
        self.assertEqual(len(tr1.matched_items), 1)
        self.assertEqual(tr1.missing_atoms, [])

        # 5) Чисте збирання missing_atoms: FALSE AND UNKNOWN -> FALSE із порожнім missing_atoms!
        and_false_unk = {
            "op": "and",
            "args": [
                {"op": "gt", "left": {"atom": "known_a"}, "right": {"const": 100}},
                {"op": "gt", "left": {"atom": "missing_b"}, "right": {"const": 10}},
            ],
        }
        st_f, tr_f = evaluate_ast(and_false_unk, {"known_a": 5})
        self.assertEqual(st_f, FALSE)
        self.assertEqual(tr_f.missing_atoms, [])

        # TRUE OR UNKNOWN -> TRUE із порожнім missing_atoms!
        or_true_unk = {
            "op": "or",
            "args": [
                {"op": "lt", "left": {"atom": "known_a"}, "right": {"const": 10}},
                {"op": "gt", "left": {"atom": "missing_b"}, "right": {"const": 10}},
            ],
        }
        st_t, tr_t = evaluate_ast(or_true_unk, {"known_a": 5})
        self.assertEqual(st_t, TRUE)
        self.assertEqual(tr_t.missing_atoms, [])

        # TRUE AND UNKNOWN -> UNKNOWN і піднімає лише missing_b
        st_u, tr_u = evaluate_ast(and_false_unk, {"known_a": 150})
        self.assertEqual(st_u, UNKNOWN)
        self.assertEqual(tr_u.missing_atoms, ["atom:missing_b"])


class ТестСхемиІ30Механізмів(unittest.TestCase):
    """Пункти 2 і 4: схема `fieldfactor.sky_mechanism/1.0`, `agent_only`, розведення твердого й м'якого, 30 механізмів."""

    def test_валідація_схеми_відхиляє_порушення(self):
        база = {
            "id": "МХ-ТЕСТ-1",
            "name": "Перевірочний запис механізму",
            "law_ref": "ЯДРО-В8-ТЕСТ-1",
            "tier": "hard",
            "role": "decision_rule",
            "evidence_type": "М",
            "money_contour": "tech_decision_then_now",
            "profiles": ["живлення"],
            "crops": ["Пшениця озима"],
            "planes": ["В8"],
            "required_atoms": ["nutrition.n_total_kg_ha"],
            "optional_atoms": [],
            "eval_mode": "ast",
            "trigger_ast": {"op": "gt", "left": {"atom": "nutrition.n_total_kg_ha"}, "right": {"rule": "ВЛ-N-MAX-БОГАРА"}},
            "response_refs": ["owner_rules:ВЛ-N-MAX-БОГАРА"],
            "status": "approved",
            "confidence_cap": "У1",
            "version": "1.0.0",
        }
        self.assertEqual(перевірити_запис_механізму(база)["id"], "МХ-ТЕСТ-1")

        # 1. Тихий обхід: trigger_ast=None без eval_mode='agent_only' заборонений
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму({**база, "trigger_ast": None, "eval_mode": "ast"})

        # 2. М'яке підручникове знання (пакт розд. 6 п. 2) не може нести грошовий контур або hard_gate
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму({**база, "tier": "soft_textbook", "money_contour": "seasonal_loss_J2"})
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму({
                **база,
                "tier": "soft_textbook",
                "role": "hard_gate",
                "money_contour": "soft_textbook_no_money",
                "gate_mapping": {"true": "ЗАБОРОНЕНО", "false": "ДОПУСТИМО", "unknown": "НЕ_ВІДОМО", "conflict": "КОНФЛІКТ"},
            })

        # 3. Вбудовані числові криві втрат у запис механізму заборонені
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму({
                **база,
                "trigger_ast": {"op": "gt", "left": 1, "right": 0, "loss_table": [0.1, 0.2]},
            })

        # 4. Неіснуючий файл у response_refs відхиляється до компіляції Неба
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму({
                **база,
                "response_refs": ["БІБЛІОТЕКА/ЗНАННЯ/картки/неіснуюча_картка_999.json"],
            })

        # 5. Чесний `agent_only` + `soft_textbook` повертає позначку «оцінка ШІ, не перевірено» і `money_allowed=False`
        м_мякий = перевірити_запис_механізму({
            **база,
            "id": "МХ-МЯКИЙ-1",
            "tier": "soft_textbook",
            "role": "observation",
            "money_contour": "soft_textbook_no_money",
            "eval_mode": "agent_only",
            "trigger_ast": None,
            "response_refs": ["app/core/лічильник_ядра/дані/карта_залежностей.json"],
        })
        рез_м = evaluate_mechanism(м_мякий, {}, {}, {}, profile="живлення")
        self.assertEqual(рез_м["state"], UNKNOWN)
        self.assertTrue(рез_м["agent_only"])
        self.assertFalse(рез_м["money_allowed"])
        self.assertEqual(рез_м["ai_badge"], "оцінка ШІ, не перевірено")

    def test_усі_30_механізмів_збираються_і_обчислюються_у_трьох_станах(self):
        небо = завантажити_небо_типове()
        self.assertEqual(len(небо.mechanisms), 30)
        self.assertEqual(len(небо.snapshot_sha256), 64)

        # Повне Небо з рештою неформалізованих карток як `agent_only`
        небо_повне = завантажити_небо_типове(включити_неформалізовані_картки=True)
        self.assertGreaterEqual(len(небо_повне.mechanisms), 300)

        табл = небо.таблиці_для_рушія()
        # Повний синтетичний набір атомів, що активує всі 30 механізмів у їхньому основному профілі
        атоми_так = {
            "season.year": 2026,
            "season.crop": "Пшениця озима",
            "season.variety": "ГібридКласикТест",
            "season.sowing_date": "2025-10-25",
            "season.sowing_delay_days": 30,
            "season.harvest_moisture_pct": 26.0,
            "season.fao": 380,
            "season.irrigated": False,
            "season.predecessor_crop": "Соняшник",
            "season.same_crop_streak": 2,
            "season.years_since_same_crop": 2,
            "field.index_I": 0.78,
            "field.chronic_advantage_confirmed": True,
            "soil.ph_h2o": 5.0,
            "soil.k_mg_kg": 50.0,
            "soil.p_mg_kg": 10.0,
            "soil.s_mg_kg": 3.0,
            "soil.om_pct": 1.8,
            "soil.clay_pct": 28.0,
            "soil.awc_mm_m": 80.0,
            "soil.compaction_mpa": 2.6,
            "weather.critical_phase_water_ratio": 0.55,
            "weather.season_water_effect_t_ha": 0.85,
            "weather.flowering_days_ge_32c": 9,
            "weather.winter_min_temp_snowless_c": -18.5,
            "weather.winter_precip_mm": 290.0,
            "weather.prev_summer_precip_mm": 90.0,
            "weather.seedbed_14d_precip_mm": 4.0,
            "weather.flowering_rain_mm": 38.0,
            "nutrition.n_total_kg_ha": 20.0,
            "nutrition.ns_ratio": 22.0,
            "nutrition.k_deficit_kg_ha": 45.0,
            "nutrition.p_deficit_kg_ha": 25.0,
            "operations.passes": [{"date": "2026-04-10", "soil_wet": True, "wheel_load_t": 7.5}],
            "predecessor.straw_on_surface": True,
            "protection.repeated_hrac_in_window": True,
            "biocenosis.weed_above_threshold": True,
            "satellite.linear_machinery_stripes": True,
            "protection.applications": [
                {"season": 2025, "date": "2025-06-01", "ai_id": "chlorsulfuron", "product": "ТестСУ"},
                {"season": 2025, "date": "2025-06-01", "ai_id": "imazethapyr", "product": "ТестІМІ"},
                {"season": 2025, "date": "2025-06-01", "ai_id": "clopyralid", "product": "ТестКлоп"},
            ],
            "protection.in_crop_applications": [
                {"season": 2026, "date": "2026-05-20", "ai_id": "imazamox", "product": "ТестІмазамокс"},
            ],
        }
        табл["hybrid_herbicide_tech"]["ГібридКласикТест"] = "classic"

        # Перевіряємо, що за порожніх атомів кожен механізм чесно дає UNKNOWN, а на цільових атомах — TRUE
        спец_контекст = {
            "ПЛ-005": ({"season.crop": "Кукурудза"}, {}),
            "ЗХ-001": ({"season.crop": "Соняшник", "season.sowing_date": "2026-04-20"}, {}),
            "ЗХ-002": ({"season.crop": "Соняшник", "season.sowing_date": "2026-04-20"}, {}),
            "ЗХ-003": ({"season.crop": "Соняшник", "season.sowing_date": "2026-04-20"}, {}),
            "ЗХ-004": ({"season.crop": "Соняшник"}, {}),
            "ЖВ-039": ({"nutrition.n_total_kg_ha": 135.0, "season.irrigated": False}, {}),
            "НП-07": ({"season.crop": "Кукурудза"}, {}),
            "РТ-002": ({"season.crop": "Соняшник", "season.years_since_same_crop": 2}, {}),
            "ЖВ-033": ({"nutrition.n_total_kg_ha": 90.0, "nutrition.ns_ratio": 22.0}, {}),
            "ЗХ-025": ({"season.crop": "Пшениця озима", "season.predecessor_crop": "Кукурудза"}, {}),
        }
        for m in небо.mechanisms:
            mid = m["id"]
            prof = m["profiles"][0]
            r_unk = evaluate_mechanism(m, {}, {}, табл, profile=prof)
            self.assertEqual(r_unk["state"], UNKNOWN, f"{mid} на порожньому вході має бути UNKNOWN")
            self.assertTrue(r_unk["missing"], f"{mid} має перелічувати відсутні атоми")

            ov_atoms, ov_ctx = спец_контекст.get(mid, ({}, {}))
            r_true = evaluate_mechanism(m, {**атоми_так, **ov_atoms}, ov_ctx, табл, profile=prof)
            self.assertEqual(r_true["state"], TRUE, f"{mid} має спрацювати в TRUE, отримано {r_true}")


class ТестПравилВласникаПам_ятіТаРотації(unittest.TestCase):
    """Пункти 3, 5, 6, 8: правила Власника `було → стало`, `FieldMemoryView`, сірі осі радарів, ворота сівозміни."""

    def test_правила_власника_було_стало_та_вибірковий_перерахунок(self):
        реєстр = РеєстрПравилВласника.завантажити_типові()
        очікувані = {
            "ВЛ-N-MAX-БОГАРА": 120,
            "ВЛ-N-MAX-ПОЛИВ-ВЕРХ": 140,
            "ВЛ-ВАПНО-МАКС-ПРОХІД": 1.5,
            "ВЛ-ВАПНО-МІН-ДОЗА": 0.5,
            "ВЛ-ВАПНО-ЦІНА-Т": 6000,
            "ВЛ-ВАПНО-ВНЕСЕННЯ-ГА": 1500,
            "ВЛ-РІВНОЦІННІСТЬ-СТРАТ": 0.025,
            "ВЛ-РІВНОЦІННІСТЬ-ТАКТ-ЧАСТКА": 0.01,
            "ВЛ-РІВНОЦІННІСТЬ-ТАКТ-МІН-ГРН": 500,
            "ВЛ-ЦІНА-ПШЕНИЦЯ": 7500,
            "ВЛ-ЦІНА-КУКУРУДЗА": 7500,
            "ВЛ-ЦІНА-РІПАК": 21000,
            "ВЛ-ЦІНА-ГОРОХ": 10000,
            "ВЛ-СУШІННЯ-ЕЛЕВАТОР": 160,
            "ВЛ-СУШІННЯ-ВЛАСНА": 80,
        }
        for rid, val in очікувані.items():
            rec = реєстр.отримати(rid)
            self.assertEqual(rec["value"], val)
            self.assertIn("ПРАВИЛА/", rec["source"])
            self.assertRegex(rec["said_on"], r"^2026-\d{2}-\d{2}$")

        # Мінімальна доза вапна 0.5 т/га -> менше = 0; окупність = False
        self.assertFalse(реєстр.розрахувати_дію_вапнування(0.4)["потрібно"])
        вап_2 = реєстр.розрахувати_дію_вапнування(2.2)
        self.assertEqual(вап_2["доза_першого_проходу_т_га"], 1.5)
        self.assertEqual(вап_2["вартість_першого_проходу_грн_га"], 10500.0)
        self.assertFalse(вап_2["окупність_рахується"])

        # Вибірковий перерахунок при зміні правила Власника
        mgr = МенеджерМозку()
        intake = {
            "organization_id": "org_1",
            "revision": 1,
            "updated_at": "2026-11-01T00:00:00Z",
            "payload": {
                "name": "Господарство Перевірки",
                "fields": [
                    {
                        "id": "F_N_125",
                        "name": "Поле з азотом 125",
                        "area": 30.0,
                        "seasons": {
                            "2026": {
                                "crop": "Пшениця озима",
                                "yield": 5.0,
                                "irrigated": False,
                                "operations": [
                                    {"block": "fertilizer", "date": "2026-03-20", "materials": [{"name": "Селітра", "amount": 125, "unit": "кг/га", "composition": {"N": 100}}]}
                                ],
                            }
                        },
                    },
                    {
                        "id": "F_NO_FERT",
                        "name": "Поле без журналу добрив",
                        "area": 25.0,
                        "seasons": {"2026": {"crop": "Соняшник", "yield": 2.1}},
                    },
                ],
            },
        }
        mgr.зареєструвати_поле(запис_сайту_у_пам_ять(intake, field_id="F_N_125", season=2026))
        mgr.зареєструвати_поле(запис_сайту_у_пам_ять(intake, field_id="F_NO_FERT", season=2026))
        mgr.запустити_все(profiles=("розбір_сезону",))

        # За стелі 120 кг/га ЖВ-039 активний ("так")
        st_120 = {d["id"]: d["state_uk"] for d in mgr.отримати_результат("F_N_125", 2026)["page"]["механізми_неба"]["деталі"]}["ЖВ-039"]
        self.assertEqual(st_120, "так")

        # Піднімаємо стелю до 130 кг/га -> запис "було → стало", перераховується ЛИШЕ F_N_125!
        upd = mgr.змінити_правило_власника("ВЛ-N-MAX-БОГАРА", 130, said_on="2026-12-15")
        self.assertIn("було 120 кг N/га → стало 130 кг N/га", upd["history_entry"]["summary_uk"])
        self.assertIn(("F_N_125", 2026, "розбір_сезону"), upd["recalculated"])
        self.assertIn(("F_NO_FERT", 2026, "розбір_сезону"), upd["untouched"])
        st_130 = {d["id"]: d["state_uk"] for d in mgr.отримати_результат("F_N_125", 2026)["page"]["механізми_неба"]["деталі"]}["ЖВ-039"]
        self.assertEqual(st_130, "ні")

    def test_сірі_осі_радарів_та_дві_дати_пам_яті(self):
        # Порушення date_known < date_event відхиляється
        with self.assertRaises(ПомилкаПам_ятіПоля):
            AtomRecord("soil.ph_h2o", 5.8, "known", "2026-06-10", "2026-06-01", "protocol_lab", "P1")

        # Поле без аналізу ґрунту й без журналу операцій: невідомі осі радарів мають бал=None (сірі), НІКОЛИ не 0!
        intake = {
            "organization_id": "org_sparse",
            "payload": {
                "name": "Господарство Мінімальне",
                "fields": [
                    {"id": "F_SPARSE", "name": "Поле Без Даних", "seasons": {"2024": {"crop": "Соняшник", "yield": 1.8}}}
                ],
            },
        }
        mem = запис_сайту_у_пам_ять(intake, field_id="F_SPARSE", season=2024)
        res = розібрати_сезон_поля(mem)
        радари = res["page"]["два_радари"]
        осі_а = {a["код"]: a for a in радари["стан_поля"]["осі"]}
        for код_невідомої in ("кислотність", "фосфор_і_калій", "органіка_і_структура", "вологоємність_і_рельєф"):
            self.assertIsNone(осі_а[код_невідомої]["бал"])
            self.assertTrue(осі_а[код_невідомої]["сіра_вісь"])
            self.assertEqual(осі_а[код_невідомої]["стан"], "немає даних")

        # Кожен висновок має вузол у графі `why`
        for act in res["page"]["три_дії"]:
            self.assertIn(act["why_id"], res["why"])
        for q in res["page"]["три_питання"]:
            self.assertIn(q["why_id"], res["why"])

    def test_ворота_післядії_чотири_стани_і_сумісність_із_живою_ротацією(self):
        небо = завантажити_небо_типове()
        intake = {
            "organization_id": "org_rot",
            "payload": {
                "name": "Господарство Ротації",
                "fields": [
                    {
                        "id": "F_ROT",
                        "name": "Поле Післядії",
                        "area": 50.0,
                        "soil": {"ph_h2o_1_1": 7.4, "om_pct": 2.1, "date": "2026-04-01"},
                        "seasons": {
                            "2026": {
                                "crop": "Пшениця озима",
                                "yield": 5.1,
                                "operations": [
                                    {
                                        "id": "op_su",
                                        "block": "protection",
                                        "date": {"kind": "exact", "value": "2026-05-01"},
                                        "materials": [{"name": "ХлорсульфуронТест", "type": "гербіцид", "activeIngredients": ["chlorsulfuron"]}],
                                    }
                                ],
                            }
                        },
                    }
                ],
            },
        }
        mem = запис_сайту_у_пам_ять(intake, field_id="F_ROT", season=2026, таблиці_неба=небо.таблиці_для_рушія())
        звіт = оцінити_ворота_сівозміни(mem, небо, target_season=2027)
        к_2027 = звіт["page"]["культури"]

        # 1) Жорстка заборона: chlorsulfuron (травень 2026) -> Ріпак озимий (серпень 2026, ~3.8 міс. < 22 міс.)
        self.assertEqual(к_2027["Ріпак озимий"]["ворота"], "заборонено")
        self.assertEqual(к_2027["Соняшник"]["ворота"], "заборонено")
        # 2) Допустимо: Пшениця озима толерантна до chlorsulfuron (0 міс.)
        self.assertEqual(к_2027["Пшениця озима"]["ворота"], "допустимо")

        # 3) Умовно: у 2028 році (квітень 2028 = ~23.8 міс. після травня 2026) на лужному pH 7.4 (>= 7.0), де hard=22, cond=34
        звіт_2028 = оцінити_ворота_сівозміни(mem, небо, target_season=2028, candidate_crops=["Соняшник"])
        self.assertEqual(звіт_2028["page"]["культури"]["Соняшник"]["ворота"], "умовно")

        # 4) Не відомо: коли у 2028 р. (23.8 міс.) pH і літні опади відсутні — умовне вікно [22; 34) чесно дає «не відомо»
        intake_no_soil = {
            "organization_id": "org_rot2",
            "payload": {
                "name": "Господарство Без Аналізу",
                "fields": [{**intake["payload"]["fields"][0], "soil": {}}],
            },
        }
        mem_no_soil = запис_сайту_у_пам_ять(intake_no_soil, field_id="F_ROT", season=2026, таблиці_неба=небо.таблиці_для_рушія())
        звіт_невід = оцінити_ворота_сівозміни(mem_no_soil, небо, target_season=2028, candidate_crops=["Соняшник"])
        self.assertEqual(звіт_невід["page"]["культури"]["Соняшник"]["ворота"], "не відомо")

        # 5) Інтеграція з живим `ротація_господарства.ризик` через адаптер без зміни його коду
        дані_госп = {
            "рік": 2027,
            "farm": {"культури_останні_5_років": ["Пшениця озима", "Соняшник", "Ріпак озимий"]},
            "fields": [
                {
                    "ключ": "F_ROT",
                    "поле": "Поле Післядії",
                    "площа_га": 50.0,
                    "сезони": [{"рік": 2026, "культура": "Пшениця озима", "урожай_т_га": 5.1}],
                    "культури": {},
                }
            ],
        }
        дані_з_воротами = підставити_ворота_у_дані_господарства(дані_госп, {"F_ROT": mem}, небо)
        парам = КАБ.параметри(None, None, РП.ПРАВИЛО)
        кт = РГ.контекст(дані_з_воротами, парам)
        ризик_соняшник = РГ.ризик(кт, кт["поля"][0], {2026: "Пшениця озима"}, 2027, "Соняшник")
        self.assertEqual(ризик_соняшник["рівень"], "заборона")
        self.assertTrue(any(s.get("код") == "післядія" for s in ризик_соняшник["ситуації"]))

    def test_адреса_закону_та_першоджерела_чисел_спільного_рішення(self):
        """Спільне рішення 14.12 (п. 4): кожен механізм і кожне правило Власника має `law_ref` (`ЯДРО-…` / `DEC-…`),
        а кожна таблиця `reference_tables` звірена з першоджерелом за SHA-256."""
        from app.core.мозок import перевірити_запис_правила, схема_механізму as СМ

        небо = завантажити_небо_типове()
        self.assertEqual(len(небо.mechanisms), 30)
        for m in небо.mechanisms:
            self.assertRegex(m["law_ref"], r"^(ЯДРО|DEC)-[А-ЯІЇЄҐA-Z0-9-]+$")

        # Без law_ref механізм відхиляється
        bad_m = dict(небо.mechanisms[0])
        bad_m.pop("law_ref", None)
        with self.assertRaises(ПомилкаСхемиМеханізму):
            перевірити_запис_механізму(bad_m)

        правила = РеєстрПравилВласника.завантажити_типові()
        усі_п = правила.для_таблиць_рушія()
        self.assertEqual(len(усі_п), 29)
        for rid, rec in усі_п.items():
            self.assertRegex(rec["law_ref"], r"^(ЯДРО|DEC)-[А-ЯІЇЄҐA-Z0-9-]+$", msg=rid)

        bad_r = dict(next(iter(усі_п.values())))
        bad_r.pop("law_ref", None)
        with self.assertRaises(ПомилкаПравилаВласника):
            перевірити_запис_правила(bad_r)

        t_sources = СМ.перевірити_джерела_таблиць()
        self.assertEqual(len(t_sources), 19)


if __name__ == "__main__":
    unittest.main()
