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


# ── ВОРОТА ЦІНИ ─────────────────────────────────────────────────────────

ПОВНА_ЦІНА = {"crop": "Соняшник", "price_uah_t": 18500,
              "as_of_date": "2024-11-05", "source": "farm contract",
              "vat_status": "without VAT", "delivery_basis": "EXW",
              "price_class": "contract", "snapshot_version": "s/2024-11"}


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

    ЗНАК_МІНУС = {"shortfall_t_ha": 0.8, "outperformance_t_ha": 0.0,
                  "reference_money_eligible": True,
                  "shortfall_money_ready": True}
    ЗНАК_ПЛЮС = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 1.2,
                 "reference_money_eligible": True,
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
                        {"target": "critical"}, 0.5)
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

    def test_історична_втрата_не_переписується_в_сценарій(self):
        """Прогнозна вартість стоїть на ΔY сценарію, а не на недоборі."""
        знак = {"shortfall_t_ha": 2.0, "outperformance_t_ha": 0.0,
                "reference_money_eligible": True,
                "shortfall_money_ready": True}
        ворота = ГР.ворота_ціни(ПОВНА_ЦІНА, "Соняшник")
        історія = ГР.оцінити_недобір(знак, ворота)
        с = ГР.оцінити_сценарій(
            КВ.сценарій("action.correct_phosphorus", {}, {}, 0.5), ворота)
        self.assertNotEqual(с["preplanning_gross_uah_per_ha"],
                            історія["gross_shortfall_value_uah_per_ha"])
        self.assertEqual(с["preplanning_gross_uah_per_ha"], "9250.00")
        self.assertEqual(історія["gross_shortfall_value_uah_per_ha"],
                         "37000.00")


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
