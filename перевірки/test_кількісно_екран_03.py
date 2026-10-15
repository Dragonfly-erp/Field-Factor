# -*- coding: utf-8 -*-
"""Сторожі кількісного шару · числа, гроші, сценарії, два господарства.

Кожен тест стереже одну продуктову межу директиви Власника: порахувати все
захищуване, нічого не вигадати, не змішати три рівні доказу й не видати
історичну втрату за майбутній виграш.
"""
import decimal
import importlib.util
import pathlib
import sys
from pathlib import Path
import os
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import кількісно as КВ  # noqa: E402


def _синтетичні():
    шлях = КОРІНЬ / "перевірки" / "синтетичні_господарства.py"
    spec = importlib.util.spec_from_file_location("ff_synth", шлях)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


ПРОБА_БІДНА = {"P_Bray": 8.0, "K": 70.0, "Mg": 90.0, "S": 5.0, "ЄКО": 15.0,
               "H_percent": 18.0, "pH_H2O": 5.6, "pH_KCl": 5.1}
ПРОБА_ДОБРА = {"P_Bray": 45.0, "K": 260.0, "Mg": 260.0, "S": 22.0,
               "ЄКО": 20.0, "H_percent": 2.0, "pH_H2O": 6.6, "pH_KCl": 6.4}


# ── СТАТУС КОЖНОГО ЧИСЛА ─────────────────────────────────────────────────

class СтатусВеличини(unittest.TestCase):

    def test_пораховане_число(self):
        в = КВ.величина(1.25, "t/ha")
        self.assertEqual(в["status"], КВ.ПОРАХОВАНО)
        self.assertEqual(в["evidence_level"], КВ.РІВЕНЬ_ФАКТ)

    def test_законний_нуль_окремий_статус(self):
        в = КВ.величина(0.0, "t/ha")
        self.assertEqual(в["status"], КВ.ПОРАХОВАНО_НУЛЬ)
        self.assertEqual(в["value"], 0.0)

    def test_none_не_стає_нулем(self):
        в = КВ.величина(None, "t/ha")
        self.assertIsNone(в["value"])
        self.assertNotEqual(в["status"], КВ.ПОРАХОВАНО_НУЛЬ)
        self.assertTrue(в["null_is_not_zero"])

    def test_заблоковане_число_несе_перешкоду(self):
        в = КВ.заблоковано("t/ha", КВ.НЕМА_ВІДГУКУ_ДІЇ, "немає моделі відгуку")
        self.assertIsNone(в["value"])
        self.assertEqual(в["status"], КВ.ЗАБЛОКОВАНО)
        self.assertEqual(в["obstruction"], КВ.НЕМА_ВІДГУКУ_ДІЇ)
        self.assertIn(в["obstruction"], КВ.ПЕРЕШКОДИ)
        self.assertTrue(в["why"])


# ── КРИВА ВІДГУКУ · РІВЕНЬ B, НЕ C ──────────────────────────────────────

class КриваВідгуку(unittest.TestCase):

    def test_бідне_поле_дає_діагностику_й_сценарій(self):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 8.0, "K": 70.0, "Mg": 90.0, "S": 5.0, "ЄКО": 15.0},
            {"H_percent": 18.0, "pH_H2O": 5.6}, "Пшениця озима", 45.0)
        з_числом = [р for р in res["indicators"]
                    if р.get("diagnostic_loss_c_ha")]
        self.assertTrue(з_числом)
        self.assertIsNotNone(res["diagnostic_total_c_ha"])
        self.assertTrue(res["scenarios"])
        for с in res["scenarios"]:
            self.assertEqual(с["status"], КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ)
            self.assertEqual(с["evidence_level"], КВ.РІВЕНЬ_ДІАГНОЗ)
            self.assertGreater(с["conditional_delta_y"], 0)

    def test_достатнє_поле_дає_нуль_а_не_порожнечу(self):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 45.0, "K": 260.0, "Mg": 260.0, "S": 22.0,
             "ЄКО": 20.0}, {"H_percent": 2.0, "pH_H2O": 6.6},
            "Пшениця озима", 70.0)
        нулі = [р["indicator"] for р in res["indicators"]
                if р.get("diagnostic_loss_c_ha") == 0.0]
        # Законний нуль — це РЕЗУЛЬТАТ: усі чотири елементи достатні.
        self.assertEqual(sorted(нулі), ["K", "Mg", "P", "S"])
        self.assertEqual(res["diagnostic_total_c_ha"], 0.946)
        # І на нуль сценарію корекції не буває.
        дії = {с["action_id"] for с in res["scenarios"]}
        for елемент in ("phosphorus", "potassium", "magnesium", "sulfur"):
            self.assertNotIn("action.correct_%s" % елемент, дії)

    def test_діагностика_не_є_суворою_атрибуцією(self):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 8.0, "ЄКО": 15.0}, {}, "Пшениця озима", 45.0)
        self.assertFalse(res["diagnostic_total_is_strictly_attributed"])
        self.assertFalse(res["diagnostic_total_equals_the_yield_gap"])
        self.assertEqual(res["authority_status"], "PROVISIONAL")
        self.assertIn("PROVISIONAL", res["why_not_strictly_attributed"])

    def test_сценарій_несе_дію_базу_альтернативу_й_ризик(self):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 8.0, "ЄКО": 15.0}, {}, "Пшениця озима", 45.0)
        с = res["scenarios"][0]
        self.assertTrue(с["action_id"].startswith("action."))
        self.assertIn("measured", с["baseline"])
        self.assertIn("target", с["alternative"])
        self.assertTrue(с["risk"])
        self.assertTrue(с["evidence"]["authority"])
        self.assertTrue(с["uncertainty"]["transferability"])
        self.assertFalse(с["is_a_historical_loss"])
        self.assertFalse(с["is_recovered_historical_shortfall"])
        self.assertFalse(с["is_a_confirmed_prescription"])

    def test_відсутній_вимір_не_дає_вигаданого_числа(self):
        res = КВ.живлення_кількісно({}, {}, "Пшениця озима", 45.0)
        for р in res["indicators"]:
            self.assertIsNone(р.get("diagnostic_loss_c_ha"))
        self.assertIsNone(res["diagnostic_total_c_ha"])
        self.assertEqual(res["scenarios"], [])


# ── FIX 1 · ΔY = ОГОЛОШЕНИЙ КОНТРАСТ, А НЕ ПОВНЕ ЗНЯТТЯ ВТРАТИ ──────────

class КонтрастСценарію(unittest.TestCase):
    """РЕГРЕСІЯ. Сценарій оголошував перехід до RY 0,95, а ΔY брав повний
    діагностичний недобір — тобто перехід до RY 1,0."""

    def рядок(self, ключ, проба, культура="Пшениця озима", врожай=70.0):
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": проба.get("P_Bray"), "K": проба.get("K"),
             "Mg": проба.get("Mg"), "S": проба.get("S"),
             "ЄКО": проба.get("ЄКО")},
            {"H_percent": проба.get("H_percent"),
             "pH_H2O": проба.get("pH_H2O")},
            культура, врожай, елементи=(ключ,), сезон=2026)
        return res["indicators"][0], res["scenarios"]

    def test_нижче_цілі_дає_додатний_приріст(self):
        р, сценарії = self.рядок("P", {"P_Bray": 8.0, "ЄКО": 15.0})
        self.assertLess(р["measured"], р["target_level"])
        self.assertTrue(сценарії)
        с = сценарії[0]
        self.assertGreater(с["conditional_delta_y"], 0)
        self.assertEqual(с["status"], КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ)
        # Приріст рівно той, що дає оголошений контраст втрат.
        знято = с["uncertainty"]["loss_fraction_removed"]
        досяжний = с["baseline"]["attainable_yield_c_ha"]
        self.assertAlmostEqual(с["conditional_delta_y"],
                               round(досяжний * знято / 10.0, 4), places=3)

    def test_рівно_на_цілі_дає_нуль_а_не_порожнечу(self):
        р, _ = self.рядок("P", {"P_Bray": 25.0, "ЄКО": 15.0})
        self.assertEqual(р["loss_fraction"], 0.0)
        self.assertEqual(р["diagnostic_loss_c_ha"], 0.0)
        # На цілі сценарію корекції не пропонується взагалі.
        with self.subTest("нуль — це результат"):
            self.assertEqual(р["loss_fraction_at_target"], 0.0)

    def test_вище_цілі_не_дає_приросту(self):
        р, сценарії = self.рядок("P", {"P_Bray": 60.0, "ЄКО": 15.0})
        self.assertGreater(р["measured"], р["target_level"])
        self.assertEqual(р["loss_fraction"], 0.0)
        self.assertEqual(сценарії, [])

    def test_ціль_кислотності_не_знімає_всю_втрату(self):
        """РЕГРЕСІЯ. Кислотність: ціль — поріг 15 % ємності, де крива сама
        обіцяє 0,9 відносного урожаю, а не 1,0."""
        р, сценарії = self.рядок("pH", {"H_percent": 46.0, "pH_H2O": 6.0,
                                        "ЄКО": 20.0})
        self.assertEqual(р["target_level"], 15.0)
        self.assertGreater(р["loss_fraction_at_target"], 0.0)
        с = сценарії[0]
        self.assertFalse(
            с["alternative"]["target_removes_the_whole_theoretical_loss"])
        # ΔY МЕНШЕ за повне зняття втрати.
        повне = round(р["diagnostic_loss_c_ha"] / 10.0, 4)
        self.assertLess(с["conditional_delta_y"], повне)

    def test_множники_застосовані_по_обидва_боки(self):
        р, сценарії = self.рядок("S", {"S": 5.0, "ЄКО": 15.0})
        с = сценарії[0]
        self.assertTrue(с["evidence"]["multipliers_applied_on_both_sides"])
        self.assertIsNotNone(с["evidence"]["response_frequency"])

    def test_сценарій_несе_базу_горизонт_і_не_є_історією(self):
        _, сценарії = self.рядок("P", {"P_Bray": 8.0, "ЄКО": 15.0})
        с = сценарії[0]
        self.assertEqual(с["baseline_crop"], "Пшениця озима")
        self.assertEqual(с["baseline_season"], 2026)
        self.assertEqual(с["baseline_yield_c_ha"], 70.0)
        self.assertEqual(с["horizon"], КВ.ГОРИЗОНТ_СЦЕНАРІЮ)
        self.assertFalse(с["is_historical_yield_recovery"])
        self.assertFalse(с["additive_with_other_scenarios"])


# ── FIX 2 · СУМІСНІСТЬ ВИТЯЖКИ ──────────────────────────────────────────

class СумісністьВитяжки(unittest.TestCase):
    """РЕГРЕСІЯ. Сірка з невідомою витяжкою давала ΔY 0,4767 т/га як
    застосовний і оцінюваний відгук."""

    def сірка(self):
        res = КВ.живлення_кількісно(
            {"S": 4.7561, "ЄКО": 15.0}, {}, "Горох", 30.0,
            елементи=("S",), сезон=2026)
        return res["indicators"][0], res["scenarios"]

    def test_вимір_сірки_зберігається(self):
        р, _ = self.сірка()
        self.assertEqual(р["measured"], 4.7561)
        self.assertTrue(р["measurement_preserved"])

    def test_витяжка_невідома_названа(self):
        р, _ = self.сірка()
        с = р["extraction_compatibility"]
        self.assertFalse(с["method_compatible"])
        self.assertEqual(с["method_compatibility"], КВ.МЕТОД_ПІД_ПИТАННЯМ)
        self.assertIn("невідом", с["declared_extraction"])
        self.assertEqual(с["authority_vocabulary"], "app/core/lab.py")

    def test_відгук_сірки_це_позначена_гіпотеза(self):
        _, сценарії = self.сірка()
        с = сценарії[0]
        self.assertTrue(с["is_a_marked_hypothesis"])
        self.assertFalse(с["method_compatible"])
        self.assertFalse(с["applicable"])
        self.assertFalse(с["valuation_eligible"])
        self.assertEqual(с["blocked_reason"], КВ.ВИТЯЖКА_НЕСУМІСНА)
        self.assertIn("did not state the method", с["hypothesis_assumption"])
        # Число лишається видимим як гіпотеза, не зникає.
        self.assertIsNotNone(с["conditional_delta_y"])

    def test_гіпотеза_сірки_не_оцінюється_в_гривні(self):
        _, сценарії = self.сірка()
        оцінений = ГР.оцінити_сценарій(сценарії[0],
                                       ГР.ворота_ціни(ПОВНА_ЦІНА, "Горох"))
        self.assertIsNone(оцінений["preplanning_gross_uah_per_ha"])
        self.assertEqual(оцінений["preplanning_state"], КВ.ВИТЯЖКА_НЕСУМІСНА)
        self.assertTrue(оцінений["physical_estimate_preserved"])

    def test_сумісний_елемент_не_блокується(self):
        res = КВ.живлення_кількісно({"P_Bray_норм": 8.0, "ЄКО": 15.0}, {},
                                    "Горох", 30.0, елементи=("P",),
                                    сезон=2026)
        с = res["scenarios"][0]
        self.assertTrue(с["method_compatible"])
        self.assertFalse(с["is_a_marked_hypothesis"])
        self.assertTrue(с["valuation_eligible"])

    def test_невідома_витяжка_не_валить_усе_живлення(self):
        """Брак методу блокує ЛИШЕ залежний відгук."""
        res = КВ.живлення_кількісно(
            {"P_Bray_норм": 8.0, "K": 70.0, "S": 4.7561, "ЄКО": 15.0}, {},
            "Горох", 30.0, елементи=("P", "K", "S"), сезон=2026)
        сумісні = [с for с in res["scenarios"] if с["method_compatible"]]
        гіпотези = [с for с in res["scenarios"] if с["is_a_marked_hypothesis"]]
        self.assertEqual(len(сумісні), 2)
        self.assertEqual(len(гіпотези), 1)
        self.assertIsNotNone(res["diagnostic_total_c_ha"])


# ── ВОРОТА ЦІНИ ─────────────────────────────────────────────────────────

# Придатна ціна: повний провенанс І доведена власність господарства.
ПОВНА_ЦІНА = {"crop": "Соняшник", "price_uah_t": 18500,
              "as_of_date": "2024-11-05", "source": "farm contract",
              "vat_status": "without VAT", "delivery_basis": "EXW",
              "price_class": "contract", "snapshot_version": "s/2024-11",
              "farm_ownership": "ESTABLISHED",
              "source_kind": "farm_directory"}


class ВоротаЦіни(unittest.TestCase):

    def test_повний_провенанс_пропускає(self):
        в = ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник")
        self.assertTrue(в["eligible"])
        self.assertEqual(в["state"], ГР.ОЦІНЕНО)
        self.assertEqual(в["missing_fields"], [])

    def test_неповний_провенанс_називає_поля(self):
        без = dict(ПОВНА_ЦІНА)
        без.pop("vat_status")
        без.pop("delivery_basis")
        в = ГР.ворота_ціни(без, "Соняшник")
        self.assertFalse(в["eligible"])
        self.assertEqual(в["state"], ГР.ПРОВЕНАНС_НЕПОВНИЙ)
        self.assertEqual(sorted(в["missing_fields"]),
                         ["delivery_basis", "vat_status"])
        self.assertTrue(в["owner_decision_required"])

    def test_немає_ціни_культури_немає_підміни(self):
        в = ГР.ворота_ціни(None, "Кукурудза цукрова")
        self.assertEqual(в["state"], ГР.НЕМА_ЦІНИ)
        self.assertTrue(в["no_fallback_crop_used"])
        self.assertTrue(в["no_web_fetch_performed"])

    def test_підстава_леджера_будується_зі_справжньої_ціни(self):
        в = ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник")
        підстава = ГР.підстава_оцінювання(в)
        self.assertEqual(підстава.currency, "UAH")
        self.assertEqual(підстава.price, decimal.Decimal("18500"))
        self.assertEqual(підстава.valuation_method, ГР.МЕТОД_ОЦІНЮВАННЯ)
        self.assertIsNone(ГР.підстава_оцінювання(ГР.ворота_ціни(None, "X")))


# ── ІСТОРИЧНА ОЦІНКА ────────────────────────────────────────────────────

class ІсторичнаОцінка(unittest.TestCase):

    # Канонічні гроші вимагають ПОЗИТИВНО звіреного прийнятого знімка,
    # тому фікстура, яка їх очікує, оголошує цей авторитет сама.
    ЗНАК_МІНУС = {"shortfall_t_ha": 0.8, "outperformance_t_ha": 0.0,
                  "reference_money_eligible": True,
                  "reference_class": "ACCEPTED_Y4_SNAPSHOT",
                  "shortfall_money_ready": True}
    ЗНАК_ПЛЮС = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 1.2,
                 "reference_money_eligible": True,
                 "reference_class": "ACCEPTED_Y4_SNAPSHOT",
                 "shortfall_money_ready": True}
    ЗНАК_ДІАГНОСТИКА = {"shortfall_t_ha": 0.8, "outperformance_t_ha": 0.0,
                        "reference_money_eligible": False,
                        "shortfall_money_ready": False}

    def ворота(self):
        return ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник")

    def test_придатний_недобір_оцінюється(self):
        о = ГР.оцінити_недобір(self.ЗНАК_МІНУС, self.ворота())
        self.assertEqual(о["state"], ГР.ОЦІНЕНО)
        self.assertEqual(о["gross_shortfall_value_uah_per_ha"], "14800.00")
        self.assertEqual(о["currency"], "UAH")
        self.assertIn("lost net profit", о["what_this_is_not"])

    def test_перевищення_не_стає_відʼємними_грошима(self):
        о = ГР.оцінити_недобір(self.ЗНАК_ПЛЮС, self.ворота())
        self.assertEqual(о["state"], ГР.ПЕРЕВИЩЕННЯ)
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertFalse(о["outperformance_valued_as_negative_loss"])

    def test_діагностичний_еталон_не_стає_канонічними_грошима(self):
        о = ГР.оцінити_недобір(self.ЗНАК_ДІАГНОСТИКА, self.ворота())
        self.assertEqual(о["state"], ГР.НЕПРИДАТНИЙ_ЕТАЛОН)
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertIsNone(о["eligible_physical_shortfall_t_ha"])
        # Фізика при цьому зберігається.
        self.assertEqual(о["physical_shortfall_t_ha"], 0.8)

    def test_без_провенанса_фізика_зберігається(self):
        без = dict(ПОВНА_ЦІНА)
        без.pop("price_class")
        о = ГР.оцінити_недобір(self.ЗНАК_МІНУС,
                               ГР.ворота_ціни(без, "Соняшник"))
        self.assertEqual(о["state"], ГР.ПРОВЕНАНС_НЕПОВНИЙ)
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertTrue(о["physical_estimate_preserved"])
        self.assertEqual(о["physical_shortfall_t_ha"], 0.8)
        self.assertIn("price_class", о["missing_price_fields"])

    def test_тожсамість_леджера_зводиться_до_копійки(self):
        о = ГР.оцінити_недобір(
            self.ЗНАК_МІНУС, self.ворота(),
            {"strict_attributed_t_ha": 0.3, "strict_unattributed_t_ha": 0.5})
        self.assertTrue(о["ledger_identity_holds"])
        self.assertEqual(о["strict_attributed_value_uah_per_ha"], "5550.00")
        self.assertEqual(о["unattributed_value_uah_per_ha"], "9250.00")
        сума = (decimal.Decimal(о["strict_attributed_value_uah_per_ha"])
                + decimal.Decimal(о["unattributed_value_uah_per_ha"]))
        self.assertEqual(
            сума, decimal.Decimal(о["gross_shortfall_value_uah_per_ha"]))

    def test_нульова_ціна_не_підставляється(self):
        о = ГР.оцінити_недобір(self.ЗНАК_МІНУС, ГР.ворота_ціни(None, "X"))
        self.assertIsNone(о["gross_shortfall_value_uah_per_ha"])
        self.assertNotEqual(о["gross_shortfall_value_uah_per_ha"], "0.00")


# ── ПРОГНОЗНА ОЦІНКА ОКРЕМО ВІД ІСТОРІЇ ─────────────────────────────────

class ПрогнознаОцінка(unittest.TestCase):

    def test_сценарій_оцінюється_своєю_дельтою(self):
        с = КВ.сценарій("action.correct_phosphorus", {"measured": 8.0},
                        {"target": "critical"}, 0.5,
                        horizon=КВ.ГОРИЗОНТ_СЦЕНАРІЮ)
        оцінений = ГР.оцінити_сценарій(с, ГР.ворота_ціни(ПОВНА_ЦІНА,
                                                         "Соняшник"))
        self.assertEqual(оцінений["preplanning_gross_uah_per_ha"], "9250.00")
        self.assertFalse(оцінений["is_recovered_historical_shortfall"])
        self.assertFalse(оцінений["includes_input_cost"])
        self.assertFalse(оцінений["is_a_net_budget"])

    def test_сценарій_без_дельти_не_оцінюється(self):
        с = КВ.сценарій("action.liming", {}, {}, None)
        оцінений = ГР.оцінити_сценарій(с, ГР.ворота_ціни(ПОВНА_ЦІНА,
                                                         "Соняшник"))
        self.assertIsNone(оцінений["preplanning_gross_uah_per_ha"])
        self.assertEqual(оцінений["preplanning_state"], "NO_CONDITIONAL_DELTA_Y")

    def test_чутливість_смуги_не_називається_несумісним_методом(self):
        с = КВ.сценарій("action.adjust_seeding_rate", {}, {}, 0.5,
                        horizon=КВ.ГОРИЗОНТ_СЦЕНАРІЮ,
                        method_compatible=True, applicable=True,
                        is_an_assessment_of_the_recorded_rate=False,
                        valuation_eligible=False)
        оцінений = ГР.оцінити_сценарій(
            с, ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник"))
        self.assertIsNone(оцінений["preplanning_gross_uah_per_ha"])
        self.assertIn("does not assess the recorded rate", оцінений["why"])
        self.assertNotIn("not method-compatible", оцінений["why"])

    def test_історична_втрата_не_переписується_в_сценарій(self):
        """Прогнозна вартість стоїть на ΔY сценарію, а не на недоборі."""
        знак = {"shortfall_t_ha": 2.0, "outperformance_t_ha": 0.0,
                "reference_money_eligible": True,
                "reference_class": "ACCEPTED_Y4_SNAPSHOT",
                "shortfall_money_ready": True}
        ворота = ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник")
        історія = ГР.оцінити_недобір(знак, ворота)
        с = ГР.оцінити_сценарій(
            КВ.сценарій("action.correct_phosphorus", {}, {}, 0.5,
                        horizon=КВ.ГОРИЗОНТ_СЦЕНАРІЮ), ворота)
        self.assertNotEqual(с["preplanning_gross_uah_per_ha"],
                            історія["gross_shortfall_value_uah_per_ha"])
        self.assertEqual(с["preplanning_gross_uah_per_ha"], "9250.00")
        self.assertEqual(історія["gross_shortfall_value_uah_per_ha"],
                         "37000.00")


# ── FIX 3 · ВЛАСНІСТЬ ЦІНИ ──────────────────────────────────────────────

class ВласністьЦіни(unittest.TestCase):
    """РЕГРЕСІЯ. Запис спільної таблиці анотувався запитаним господарством,
    і це вважалось власністю."""

    def test_спільна_таблиця_без_господарства_не_власність(self):
        запис = dict(ПОВНА_ЦІНА, farm_ownership="NOT_ESTABLISHED",
                     source_kind="shared_database")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertFalse(в["eligible"])
        self.assertEqual(в["state"], ГР.ВЛАСНІСТЬ_НЕ_ДОВЕДЕНА)
        self.assertTrue(в["owner_decision_required"])

    def test_чужа_ціна_не_береться_за_назвою_культури(self):
        запис = dict(ПОВНА_ЦІНА, farm_ownership="BELONGS_TO_ANOTHER_FARM",
                     declared_farm="ІНШЕ")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertFalse(в["eligible"])
        self.assertEqual(в["declared_farm"], "ІНШЕ")

    def test_власність_із_теки_господарства(self):
        запис = dict(ПОВНА_ЦІНА, farm_ownership="ESTABLISHED",
                     source_kind="farm_directory")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertTrue(в["eligible"])
        self.assertEqual(в["source_kind"], "farm_directory")

    def test_відʼємна_й_нульова_ціна_відхиляються(self):
        for ціна in (0, -1, "0"):
            запис = dict(ПОВНА_ЦІНА, farm_ownership="ESTABLISHED",
                         price_uah_t=ціна)
            в = ГР.ворота_ціни(запис, "Соняшник")
            self.assertEqual(в["state"], ГР.ЗНАЧЕННЯ_НЕПРИДАТНЕ, ціна)

    def test_невідомий_клас_ціни_не_підтримується(self):
        запис = dict(ПОВНА_ЦІНА, farm_ownership="ESTABLISHED",
                     price_class="UNKNOWN_PRICE")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertEqual(в["state"], ГР.ЗНАЧЕННЯ_НЕПРИДАТНЕ)
        self.assertTrue(any("UNKNOWN_PRICE" in п for п in в["problems"]))

    def test_крива_дата_відхиляється(self):
        запис = dict(ПОВНА_ЦІНА, farm_ownership="ESTABLISHED",
                     as_of_date="2024")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertEqual(в["state"], ГР.ЗНАЧЕННЯ_НЕПРИДАТНЕ)

    @unittest.skipUnless(
        (Path(os.environ.get("FF_PRIVATE_ROOT") or КОРІНЬ / "робота") / "Агроінвест").is_dir(),
        "перевірка на СПРАВЖНЬОМУ знімку; синтетичний відповідник — у "
        "перевірки/test_ціна_правда_й_метод.py")
    def test_ціни_агроінвесту_авторизовані_через_носій_господарства(self):
        """Рішення Власника 2026-10-08: таблиця НАЛЕЖИТЬ Агроінвесту, і вона
        лежить у його теці. Власність доводиться розташуванням."""
        таблиця, провенанс = ГР.прочитати_ціни(str(os.environ.get("FF_PRIVATE_ROOT") or КОРІНЬ / "робота"),
                                               "Агроінвест")
        self.assertEqual(провенанс["source_kind"], "farm_price_authority")
        self.assertTrue(провенанс["farm_ownership_established"])
        self.assertEqual(провенанс["authority"], "app/core/напрями/ціни.py")
        self.assertEqual(провенанс["working_presentation"],
                         "ex VAT (Owner decision 2026-10-08)")
        self.assertTrue(таблиця)
        for культура, з in таблиця.items():
            в = ГР.ворота_ціни(з, культура)
            self.assertTrue(в["eligible"], культура)
            self.assertEqual(в["farm"], "Агроінвест", культура)

    def test_анотація_господарством_все_ще_не_власність(self):
        """Правило не послаблене: рядок спільної бази без господарства
        лишається непридатним."""
        запис = dict(ПОВНА_ЦІНА, farm_ownership="NOT_ESTABLISHED",
                     source_kind="shared_database")
        в = ГР.ворота_ціни(запис, "Соняшник")
        self.assertFalse(в["eligible"])
        self.assertEqual(в["state"], ГР.ВЛАСНІСТЬ_НЕ_ДОВЕДЕНА)


# ── FIX 4 · КОПІЙКИ Й ГОРИЗОНТ ──────────────────────────────────────────

class КопійкиЙГоризонт(unittest.TestCase):

    ЗНАК = {"shortfall_t_ha": 1.55, "outperformance_t_ha": 0.0,
            "reference_class": "ACCEPTED_Y4_SNAPSHOT",
            "reference_money_eligible": True, "shortfall_money_ready": True}

    def ворота(self):
        return ГР.ворота_ціни(dict(ПОВНА_ЦІНА,
                                   farm_ownership="ESTABLISHED"), "Соняшник")

    def test_леджер_зводиться_точно_без_допуску(self):
        """РЕГРЕСІЯ. Тожсамість приймала розбіжність до 0,02 грн."""
        о = ГР.оцінити_недобір(
            self.ЗНАК, self.ворота(),
            {"strict_attributed_t_ha": 0.261326,
             "strict_unattributed_t_ha": 1.288674})
        валова = decimal.Decimal(о["gross_shortfall_value_uah_per_ha"])
        с = decimal.Decimal(о["strict_attributed_value_uah_per_ha"])
        н = decimal.Decimal(о["unattributed_value_uah_per_ha"])
        self.assertEqual(с + н, валова)
        self.assertTrue(о["ledger_identity_holds"])
        self.assertEqual(о["ledger_identity_tolerance_uah"], "0.00")

    def test_округлення_не_приписується_причині(self):
        о = ГР.оцінити_недобір(
            self.ЗНАК, self.ворота(),
            {"strict_attributed_t_ha": 0.333333,
             "strict_unattributed_t_ha": 1.216667})
        п = о["rounding_policy"]
        self.assertFalse(п["rounding_difference_allocated_to_a_cause"])
        self.assertTrue(п["attributed_rounded_then_unattributed_by_subtraction"])
        self.assertEqual(п["mode"], "ROUND_HALF_UP")
        валова = decimal.Decimal(о["gross_shortfall_value_uah_per_ha"])
        self.assertEqual(
            decimal.Decimal(о["strict_attributed_value_uah_per_ha"])
            + decimal.Decimal(о["unattributed_value_uah_per_ha"]), валова)

    def test_фізичний_розклад_не_змінений(self):
        о = ГР.оцінити_недобір(
            self.ЗНАК, self.ворота(),
            {"strict_attributed_t_ha": 0.261326,
             "strict_unattributed_t_ha": 1.288674})
        self.assertEqual(о["strict_attributed_t_ha"], 0.261326)
        self.assertEqual(о["unattributed_t_ha"], 1.288674)
        self.assertIn("P2", о["physical_decomposition_authority"])

    def test_сценарій_без_горизонту_не_оцінюється(self):
        с = КВ.сценарій("action.correct_phosphorus", {}, {}, 0.5)
        с["horizon"] = None
        с["valuation_eligible"] = True
        о = ГР.оцінити_сценарій(с, self.ворота())
        self.assertIsNone(о["preplanning_gross_uah_per_ha"])
        self.assertEqual(о["preplanning_state"], ГР.НЕМА_ГОРИЗОНТУ)
        self.assertTrue(о["physical_estimate_preserved"])

    def test_сценарій_з_горизонтом_оцінюється(self):
        с = КВ.сценарій("action.correct_phosphorus", {}, {}, 0.5,
                        horizon=КВ.ГОРИЗОНТ_СЦЕНАРІЮ, valuation_eligible=True)
        о = ГР.оцінити_сценарій(с, self.ворота())
        self.assertEqual(о["preplanning_gross_uah_per_ha"], "9250.00")


# ── ДВА ГОСПОДАРСТВА ────────────────────────────────────────────────────

class ДваГосподарства(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.м = _синтетичні()
        cls.звіт = cls.м.прогнати()

    def test_обидва_оцінені_тим_самим_кодом(self):
        self.assertEqual(len(self.звіт["farms"]), 2)
        self.assertTrue(self.звіт["same_code_for_every_farm"])
        for ф in self.звіт["farms"]:
            # Щонайменше більшість напрямів оцінена на кожному господарстві.
            оцінених = sum(1 for в in ф["directions_evaluated"].values() if в)
            self.assertGreaterEqual(оцінених, 6, ф["farm"])

    def test_дані_не_перетікають(self):
        і = self.звіт["isolation"]
        self.assertEqual(і["field_id_collision"], [])
        self.assertTrue(і["field_ids_are_disjoint"])
        self.assertEqual(і["farm_a_data_in_farm_b"], [])
        self.assertEqual(і["farm_b_data_in_farm_a"], [])
        self.assertFalse(і["farm_a_crop_in_farm_b"])
        self.assertFalse(і["farm_b_crop_in_farm_a"])

    def test_ціна_належить_своєму_господарству(self):
        self.assertTrue(self.звіт["isolation"]["price_belongs_to_its_farm"])
        півд = next(ф for ф in self.звіт["farms"]
                    if ф["farm"] == "СИНТ-ПІВДЕНЬ")
        зах = next(ф for ф in self.звіт["farms"] if ф["farm"] == "СИНТ-ЗАХІД")
        self.assertEqual(півд["price_crops"], ["Соняшник"])
        self.assertEqual(зах["price_crops"], ["Жито озиме"])

    def test_знімок_різний_у_різних_господарств(self):
        self.assertTrue(self.звіт["isolation"]["snapshot_differs_per_farm"])

    def test_повний_провенанс_дає_гривню(self):
        півд = next(ф for ф in self.звіт["farms"]
                    if ф["farm"] == "СИНТ-ПІВДЕНЬ")
        self.assertIn("VALUED", півд["historical_valuation_states"])
        self.assertTrue(півд["gross_values_uah_per_ha"])
        self.assertEqual(півд["gross_values_uah_per_ha"][0], "14800.00")
        self.assertGreater(півд["conditional_scenarios_valued"], 0)

    def test_неповний_провенанс_не_дає_гривні(self):
        зах = next(ф for ф in self.звіт["farms"] if ф["farm"] == "СИНТ-ЗАХІД")
        self.assertNotIn("VALUED", зах["historical_valuation_states"])
        self.assertEqual(зах["gross_values_uah_per_ha"], [])
        self.assertEqual(зах["conditional_scenarios_valued"], 0)
        # І при цьому напрями далі оцінюються: брак ціни псує лише гроші.
        self.assertTrue(any(зах["directions_evaluated"].values()))

    def test_покриття_не_прибите_до_22_полів(self):
        for ф in self.звіт["farms"]:
            к = ф["coverage_from_data_not_a_fixed_cohort"]
            self.assertFalse(к["hardcoded_cohort_size_used"])
            self.assertEqual(к["fields_found"], ф["fields"])
            self.assertNotEqual(ф["fields"], 22)


# ── МЕЖІ, ЯКІ НЕ ПЕРЕСТУПАЮТЬСЯ ─────────────────────────────────────────

class МежіКількісного(unittest.TestCase):

    def test_контракт_оголошує_межі(self):
        с = КВ.специфікація()
        self.assertFalse(с["provisional_curve_may_book_a_historical_cause"])
        self.assertTrue(с["provisional_curve_may_support_a_diagnostic_or_scenario"])
        self.assertFalse(с["nine_direction_effects_sum_to_the_signed_gap"])
        self.assertTrue(с["historical_shortfall_is_not_recoverable_opportunity"])
        self.assertTrue(с["null_is_never_zero"])
        self.assertFalse(с["second_response_authority_created"])
        self.assertFalse(с["second_liming_calculator_created"])

    def test_старий_довідник_не_є_авторитетом_ціни(self):
        с = ГР.специфікація()
        self.assertFalse(с["old_price_book_is_an_authority_here"])
        self.assertIn("budget layer only", с["old_price_book"])
        self.assertFalse(с["fallback_crop_price_used"])
        self.assertFalse(с["web_price_fetch_performed"])

    def test_усі_статуси_й_перешкоди_в_контракті(self):
        с = КВ.специфікація()
        self.assertEqual(sorted(с["result_statuses"]), sorted(КВ.СТАТУСИ))
        self.assertEqual(sorted(с["obstruction_reasons"]),
                         sorted(КВ.ПЕРЕШКОДИ))


if __name__ == "__main__":
    unittest.main(verbosity=2)
