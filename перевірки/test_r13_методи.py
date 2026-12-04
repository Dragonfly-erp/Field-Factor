"""Synthetic checks for method admission; no farm data or project outputs."""

import importlib.util
import pathlib
import unittest


PATH = pathlib.Path(__file__).resolve().parents[1] / "app/core/аналітика_поля/методи.py"
SPEC = importlib.util.spec_from_file_location("fieldfactor_historical_methods", PATH)
METHODS = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(METHODS)


CONTEXT = {"crop": "Пшениця озима", "season": 2026, "yield_t_ha": 5.0,
           "yield_status": "recorded"}
FACTOR = {"method_id": "A1.1", "target": "строк_днів", "data": {
    "factor": "строк_днів", "test_status": "оцінено", "factor_value": 7.0,
    "reference_value": 0.0, "cohort_n": 18, "effect_t_ha": -0.3,
    "crop": "Пшениця озима", "season": 2026}}
WEATHER = {"method_id": "A1.8", "target": "погода сезону", "data": {
    "model_status": "calculated", "effect_t_ha": 0.4,
    "weather_reference": "медіана багаторічної забезпеченості водою",
    "model_start_date": "2025-09-15", "previous_harvest_date": "2025-08-10",
    "phenology_checked": True, "crop": "Пшениця озима", "season": 2026}}


class MethodSelectionTests(unittest.TestCase):
    def test_both_existing_methods_keep_separate_signed_effects_without_money(self):
        out = METHODS.select_historical_methods(CONTEXT, [FACTOR, WEATHER])
        self.assertEqual([x["decision"] for x in out["methods"]], ["chosen", "chosen"])
        self.assertEqual([x["effect_t_ha"] for x in out["methods"]], [-0.3, 0.4])
        self.assertIn("окремі", out["accounting_status"])

    def test_test_without_admission_is_rejected_with_specific_reason(self):
        attempt = dict(FACTOR, data=dict(FACTOR["data"], test_status="нестійко"))
        result = METHODS.select_historical_methods(CONTEXT, [attempt])["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertIn("тест чинника", result["reason"][0])

    def test_missing_price_area_do_not_reject_physical_method(self):
        out = METHODS.select_historical_methods(dict(CONTEXT, price=None, area_ha=None), [FACTOR])
        self.assertEqual(out["methods"][0]["decision"], "chosen")

    def test_invalid_rapeseed_start_rejected_without_blocking_other_method(self):
        crop = "Ріпак озимий"
        context = dict(CONTEXT, crop=crop)
        factor = dict(FACTOR, data=dict(FACTOR["data"], crop=crop))
        weather = dict(WEATHER, data=dict(WEATHER["data"], crop=crop,
                                          model_start_date="2025-08-13",
                                          previous_harvest_date="2025-08-20"))
        out = METHODS.select_historical_methods(context, [factor, weather])["methods"]
        self.assertEqual([x["decision"] for x in out], ["chosen", "rejected"])
        self.assertTrue(any("раніше збирання" in r for r in out[1]["reason"]))

    def test_program_work_is_technical_gap_not_agronomic_unknown(self):
        result = METHODS.select_historical_methods(CONTEXT, [{"method_id": "EXT-TRANSFER"}])["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertIn("технічний", result["evidence_status"])

    def test_modelled_yield_rejects_weather_method(self):
        context = dict(CONTEXT, yield_status="modelled")
        result = METHODS.select_historical_methods(context, [WEATHER])["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertTrue(any("модельним урожаєм" in r for r in result["reason"]))
        self.assertIn("урожай також модельний", result["evidence_status"])

    def test_money_record_adapter_joins_fraction_and_test_and_retains_failures(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "частки": [{"чинник": "строк_днів", "значення_поля": 7.0,
                               "типове_поле": 0.0, "т_га": -0.3}],
                  "перевірено": [
                      {"чинник": "строк_днів", "висновок": "оцінено", "поле_сезонів": 18},
                      {"чинник": "ґ_bulk_density", "висновок": "неможливо",
                       "бракує": ["аналіз ґрунту"], "значення_поля": None},
                  ]}
        attempts = METHODS.attempts_from_money_record(record, 2026)
        self.assertEqual([x["target"] for x in attempts], ["строк_днів", "ґ_bulk_density"])
        out = METHODS.select_historical_methods(CONTEXT, attempts)["methods"]
        self.assertEqual([x["decision"] for x in out], ["chosen", "rejected"])
        self.assertIn("аналіз ґрунту", out[1]["reason"])

    def test_categorical_factor_from_money_record_is_admitted(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "частки": [{"чинник": "попередник", "значення_поля": "соя",
                               "типове_поле": 0.0, "т_га": -0.2}],
                  "перевірено": [{"чинник": "попередник", "висновок": "оцінено",
                                  "поле_сезонів": 18,
                                  "групи": {"соя": {"середній_індекс": 1.1}}}]}
        attempt = METHODS.attempts_from_money_record(record, 2026)[0]
        out = METHODS.select_historical_methods(CONTEXT, [attempt])["methods"][0]
        self.assertEqual(out["decision"], "chosen")

    def test_money_record_weather_without_field_phenology_is_conditional(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "погода_року": {"т_га": 0.4,
                                  "база": "типова забезпеченість водою"}}
        attempt = METHODS.attempts_from_money_record(record, 2026)[0]
        self.assertFalse(attempt["data"]["phenology_checked"])
        out = METHODS.select_historical_methods(CONTEXT, [attempt])["methods"][0]
        self.assertEqual(out["decision"], "chosen")
        self.assertIn("фенологію поля не підтверджено", out["evidence_status"])

    def test_rapeseed_2026_without_chronology_is_rejected(self):
        crop = "Ріпак озимий"
        attempt = METHODS.attempts_from_money_record(
            {"поле": "synthetic", "база": {"культура": crop},
             "погода_року": {"т_га": 0.4, "база": "типова забезпеченість водою"}}, 2026)[0]
        result = METHODS.select_historical_methods(dict(CONTEXT, crop=crop), [attempt])["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertTrue(any("ріпаку 2026" in reason for reason in result["reason"]))

    def test_money_record_weather_explicit_check_and_dates(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "погода_року": {"т_га": 0.4, "база": "типова забезпеченість водою",
                                  "фенологія_перевірена": True,
                                  "початок_моделі": "2025-09-15",
                                  "збирання_попередника": "2025-08-10"}}
        attempt = METHODS.attempts_from_money_record(record, 2026)[0]
        out = METHODS.select_historical_methods(CONTEXT, [attempt])["methods"][0]
        self.assertEqual(out["decision"], "chosen")

    def test_approved_cabinet_scenario_keeps_signed_physical_result(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "резерв_ґрунту": {"K": {"охоплено_га": 7.5,
                                          "частка_площі": 0.75,
                                          "методи": ["NH4OAc"],
                                          "кабінет": {"т_га": -0.2}}}}
        attempt = METHODS.attempts_from_money_record(record, 2026)[0]
        result = METHODS.select_historical_methods(CONTEXT, [attempt])["methods"][0]
        self.assertEqual(result["decision"], "chosen")
        self.assertEqual(result["effect_t_ha"], -0.2)
        self.assertEqual(result["method_type"], "conditional_soil_scenario")
        self.assertIn("не атрибуція", result["method"]["limits"])
        self.assertEqual(result["method"]["source_ref"], "app/core/кабінет.py")

    def test_cabinet_requires_covered_area_and_lab_method(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "резерв_ґрунту": {"P": {"охоплено_га": 0,
                                          "методи": [], "кабінет": {"т_га": 0.3}}}}
        result = METHODS.select_historical_methods(
            CONTEXT, METHODS.attempts_from_money_record(record, 2026))["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertTrue(any("площі зон" in r for r in result["reason"]))
        self.assertTrue(any("метод лабораторного" in r for r in result["reason"]))

    def test_inconsistent_whole_field_area_keeps_zone_physics(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "резерв_ґрунту": {"K": {"охоплено_га": 12.0,
                                          "частка_площі": 1.2, "методи": ["NH4OAc"],
                                          "кабінет": {"т_га": 0.3}}}}
        result = METHODS.select_historical_methods(
            CONTEXT, METHODS.attempts_from_money_record(record, 2026))["methods"][0]
        self.assertEqual(result["decision"], "chosen")
        self.assertEqual(result["effect_t_ha"], 0.3)
        self.assertIn("гроші на поле не оцінювати", result["evidence_status"])

    def test_cabinet_unassessed_has_specific_reason(self):
        record = {"поле": "synthetic", "база": {"культура": "Пшениця озима"},
                  "резерв_ґрунту": {"_не_оцінено": "аналізом покрито менш ніж половину площі"}}
        result = METHODS.select_historical_methods(
            CONTEXT, METHODS.attempts_from_money_record(record, 2026))["methods"][0]
        self.assertEqual(result["decision"], "rejected")
        self.assertTrue(any("аналізом покрито" in r for r in result["reason"]))


if __name__ == "__main__":
    unittest.main()
