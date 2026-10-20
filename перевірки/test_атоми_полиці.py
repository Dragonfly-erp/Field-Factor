# -*- coding: utf-8 -*-
"""Шість полиць: 28 дій розміщено по одному власнику, грошей не сумують,
вода й точність не володіють грошима, стан полиці чесний, «чого бракує»
доходить до картки. Усі дані синтетичні — жодного числа господарства.
"""
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import збирач as З, полиці as П, контракт as К  # noqa: E402
from app.core import canonical_registry as КР  # noqa: E402

КЛЮЧІ = ("hybrid", "sowing", "nutrition", "rotation", "protection", "tillage", "liming", "water", "precision")


def напрям(ключ, оцінка="UNKNOWN", стан="EVALUATED", **решта):
    н = {"direction_key": ключ, "evaluation_state": стан, "assessment_direction": оцінка,
         "observations": [], "positive_evidence": [], "negative_evidence": [], "neutral_evidence": [],
         "unknown_evidence": [], "effect_estimates": [], "conditional_scenarios": [],
         "strict_historical_attributions": [], "possible_actions": [], "missing_inputs": [],
         "missing_model_reasons": [], "evidence_strength": "LOW", "evidence_origin": "OBSERVED_RECORD",
         "method_version": "тест/1", "source_version": "тест"}
    н.update(решта)
    return н


def сезон(рік, культура, напрями):
    return {"season": рік, "crop": культура, "directions": напрями,
            "signed_yield": {"state": "BELOW_REFERENCE", "actual_yield_t_ha": 3.1, "signed_deviation_t_ha": -0.4,
                             "actual_yield_source": "Y0_FACTUAL_YIELD", "reference_class": "ACCEPTED_Y4_SNAPSHOT",
                             "reference_snapshot": {"accepted_snapshot_id": "еталон-тест"}},
            "historical_attribution": {"accepted_p2_strict_booking_for_this_y0_y4": False,
                                       "attribution_method_version": "p2/тест"},
            "historical_valuation": {"gross_shortfall_value_uah_per_ha": None, "state": "NOT_VALUED",
                                     "price_gate": {"state": "NO_PRICE"}, "valuation_method": "тест"}}


def payload(farm="Г1", поле="П1", знімок="еталон-тест"):
    н = {к: напрям(к) for к in КЛЮЧІ}
    н["nutrition"] = напрям(
        "nutrition", "LIMITING",
        observations=[{"what": "fertiliser applied", "applied_kg_per_ha": {"N": 100.0, "P2O5": 20.0},
                       "origin_type": "OBSERVED_RECORD"}],
        negative_evidence=[{"element": "P", "state": "STATE_PRESENT", "indicator": "indicator.soil_phosphorus",
                            "measured": 8.0, "threshold": 25.0, "threshold_authority": "soil_response"}],
        effect_estimates=[{"cause_id": "cause.phosphorus_limitation", "diagnostic_loss_t_ha": 0.9,
                           "is_strictly_attributed": False, "authority": "тест/відгук",
                           "why_not_strictly_attributed": "авторитет попередній", "result_status": "DIAGNOSTIC_ONLY"}],
        conditional_scenarios=[{"action_id": "action.correct_phosphorus", "conditional_delta_y": 0.8,
                                "gross_value_uah_per_ha": 12000.0, "applicability": "наступний сезон",
                                "baseline": {"baseline_crop": "К", "baseline_season": 2025, "baseline_yield_c_ha": 31,
                                             "horizon": "NEXT"}, "evidence": {"authority": "тест/відгук", "sources": ["Джерело Х"]}}],
        possible_actions=[{"action_id": "action.correct_phosphorus", "role": "CORRECT", "why": "рівень нижче порогу"}])
    н["tillage"] = напрям("tillage", "LIMITING", missing_inputs=["measured_bulk_density_or_penetration"],
                          negative_evidence=[{"what": "frequent inversion tillage", "state": "STATE_PRESENT"}],
                          missing_model_reasons=[{"reason": "REQUIRED_INPUT_NOT_RECORDED", "what_is_missing": "щільність"}])
    н["water"] = напрям("water", "FAVORABLE",
                        observations=[{"what": "water exposure", "critical_phase_eta_etc": 1.0, "origin_type": "DERIVED_CALCULATION"}],
                        effect_estimates=[{"cause_id": "cause.water_stress", "diagnostic_loss_t_ha": 0.5,
                                           "is_strictly_attributed": False, "authority": "тест/вода", "uah_per_ha": -3000.0}])
    н["precision"] = напрям("precision", "NEUTRAL_OR_NO_MATERIAL_EFFECT_ESTABLISHED",
                            conditional_scenarios=[{"action_id": "action.liming", "conditional_delta_y": 0.2, "gross_value_uah_per_ha": 1500.0}])
    н["liming"] = напрям("liming", "FAVORABLE", positive_evidence=[{"what": "soil acidity state", "state": "STATE_ABSENT",
                                                                     "indicators": {"indicator.ph_kcl": 6.7}}])
    н["sowing"] = напрям("sowing", "UNKNOWN", stan="EVALUATED")
    н["sowing"]["component_assessments"] = {"d2_client_projection": {
        "sowing_date": {"factual_single_day": "2024-08-09", "date_provenance_class": "RECORDED_IN_SOURCE_TABLE"},
        "J": {"class": "OUTSIDE", "window_profile_id": "W", "assessed_acceptable_from": "2024-08-12", "assessed_acceptable_to": "2024-09-18"},
        "cells": {"S_external": {"value_t_ha": -0.01, "value_uah_per_ha": -180.0, "evidence_origin": "EXTERNAL",
                                 "baseline_in_words": "найближча допустима альтернатива", "headline": "LOW"},
                  "S_local": {"value_t_ha": None, "value_uah_per_ha": None, "evidence_origin": "LOCAL", "state": "NOT_EVALUATED",
                              "reason_text": "немає зіставних полів", "candidate_events": 3, "independent_fields": 2}}}}
    return {"schema": "fieldfactor.screen03-field/v1.0", "version": "screen03/тест", "canonical_field_id": поле,
            "farm": farm, "data_snapshot_id": знімок, "directions": [{"direction_key": к} for к in КЛЮЧІ],
            "seasons": [сезон(2025, "К", list(н.values())), сезон(2024, "К", [напрям(к) for к in КЛЮЧІ])],
            "petal_field_summary": {}}


class КартаДій(unittest.TestCase):
    def test_рівно_28_канонічних_і_кожна_з_реєстру(self):
        карта = П.карта_дій()
        self.assertEqual(len(карта), 28)
        for а in карта:
            self.assertIsNotNone(КР.find_entity(а), а)

    def test_кожна_дія_рішення_має_рівно_одного_власника(self):
        карта = П.карта_дій()
        без = [а for а, v in карта.items() if v["рішення"] is None]
        self.assertEqual(без, ["action.calibrate_application_equipment"])
        self.assertEqual(карта["action.calibrate_application_equipment"]["режим"], ["живлення", "захист"])

    def test_двох_власників_не_буває(self):
        оригінал = П.ПОЛИЦІ
        try:
            зламані = list(оригінал)
            зламані[0] = dict(зламані[0], дії_рішення=зламані[0]["дії_рішення"] + ("action.select_hybrid",))
            П.ПОЛИЦІ = tuple(зламані)
            with self.assertRaises(ValueError):
                П.карта_дій()
        finally:
            П.ПОЛИЦІ = оригінал

    def test_розміщення_культури_за_ротацією_а_гібрид_за_гібридом(self):
        карта = П.карта_дій()
        self.assertEqual(карта["action.place_crop"]["рішення"], "ротація")
        self.assertIn("гібрид", карта["action.place_crop"]["обмеження"])
        self.assertEqual(карта["action.select_hybrid"]["рішення"], "гібрид")

    def test_усі_28_мають_назву_мовою_агронома(self):
        for а in П.карта_дій():
            self.assertIn(а, П.НАЗВИ_ДІЙ)
            self.assertNotIn("action.", П.НАЗВИ_ДІЙ[а])


class ШістьКартокНаСезон(unittest.TestCase):
    def setUp(self):
        self.p = payload()
        self.зіб = З.зібрати(self.p)
        self.пр = П.проєкція(self.p, self.зіб)
        self.картки = self.пр["shelves_by_season"]["2025|К"]
        self.за_ключем = {к["shelf_key"]: к for к in self.картки}

    def test_шість_полиць_у_оголошеному_порядку(self):
        self.assertEqual([к["shelf_key"] for к in self.картки],
                         ["ротація", "гібрид", "сівба", "живлення", "захист", "обробіток"])
        self.assertTrue(self.пр["nine_direction_keys_unchanged"])

    def test_гроші_не_сумуються_і_суми_немає(self):
        ж = self.за_ключем["живлення"]
        self.assertTrue(ж["money"]["no_total_is_computed"])
        self.assertTrue(self.пр["no_total_across_shelves"])
        текст = json.dumps(self.пр, ensure_ascii=False)
        for заборонене in ("total_uah", "sum_uah", "razom", "разом по полю"):
            self.assertNotIn(заборонене, текст)

    def test_вода_й_точність_не_володіють_грошима(self):
        для_обробітку = self.за_ключем["обробіток"]["money"]["readings"]
        води = [ч for ч in для_обробітку if ч["direction_key"] == "water"]
        self.assertEqual([ч["state"] for ч in води], ["NOT_A_MONEY_OWNER"])
        точність = [ч for ч in self.за_ключем["живлення"]["money"]["readings"] if ч["direction_key"] == "precision"]
        self.assertEqual([ч["state"] for ч in точність], ["NOT_A_MONEY_OWNER"])
        # гривня сценарію вапнування з ключа precision не потрапляє в читання
        self.assertFalse(any(ч.get("uah_per_ha") == 1500.0 for ч in self.за_ключем["живлення"]["money"]["readings"]))

    def test_читання_живлення_окремі_зі_своїм_сенсом(self):
        ч = self.за_ключем["живлення"]["money"]["readings"]
        типи = {x["money_type"] for x in ч if x["money_type"]}
        self.assertEqual(типи, {К.ІСТОРИЧНА_ДІАГНОСТИКА, К.ПРОСПЕКТИВНА_ВАЛОВА})
        проспект = next(x for x in ч if x["money_type"] == К.ПРОСПЕКТИВНА_ВАЛОВА)
        self.assertEqual(проспект["uah_per_ha"], 12000.0)
        діагност = next(x for x in ч if x["money_type"] == К.ІСТОРИЧНА_ДІАГНОСТИКА)
        self.assertEqual(діагност["state"], "PHYSICAL_ONLY")

    def test_стан_полиці_чесний(self):
        self.assertEqual(self.за_ключем["живлення"]["status"], "support")
        self.assertEqual(self.за_ключем["ротація"]["status"], "unknown")
        # сівба: присуд напряму UNKNOWN, але клітина D2 несе число → partial, не unknown
        self.assertEqual(self.за_ключем["сівба"]["status"], "partial")
        сезон_2024 = {к["shelf_key"]: к for к in self.пр["shelves_by_season"]["2024|К"]}
        self.assertTrue(all(к["status"] == "unknown" for к in сезон_2024.values()))

    def test_чого_бракує_доходить_до_картки(self):
        б = self.за_ключем["обробіток"]["missing"]
        коди = {x["code"] for x in б}
        self.assertIn("measured_bulk_density_or_penetration", коди)
        self.assertIn("REQUIRED_INPUT_NOT_RECORDED", коди)
        self.assertTrue(all(x.get("kind") for x in б))

    def test_інструменти_можливі_а_не_приписи(self):
        і = self.за_ключем["живлення"]["instruments"]
        ід = [x["action_id"] for x in і]
        self.assertIn("action.correct_phosphorus", ід)
        self.assertIn("action.calibrate_application_equipment", ід)
        for x in і:
            self.assertFalse(x["is_an_executable_prescription"])
            self.assertFalse(x["readiness_is_verified_for_this_field"])
            self.assertNotEqual(x["display_name"], "Інструмент не названий")
        фосфор = next(x for x in і if x["action_id"] == "action.correct_phosphorus")
        self.assertEqual(фосфор["role_in_this_season"], "CORRECT")
        self.assertTrue(фосфор["named_by_the_evaluator_this_season"])
        калібр = next(x for x in і if x["action_id"] == "action.calibrate_application_equipment")
        self.assertEqual(калібр["shelf_role"], "SPATIAL_EXECUTION")
        self.assertIn("захист", калібр["visible_in_other_shelves"])

    def test_незастосовний_слот_названий_а_не_намальований(self):
        слоти = {с["key"]: с for с in self.за_ключем["ротація"]["explanation"]}
        self.assertFalse(слоти["peer_fields"]["applies"])
        self.assertTrue(слоти["peer_fields"]["why_not"])
        self.assertEqual(слоти["peer_fields"]["lines"], [])
        self.assertTrue(слоти["by_year"]["applies"])

    def test_інсайти_мають_речення_і_жодного_припису(self):
        for к in self.картки:
            for і in к["insights"]:
                self.assertTrue(і["sentence"])
                for в in і["options"]:
                    self.assertFalse(в["is_an_executable_prescription"])
        ж = self.за_ключем["живлення"]["insights"]
        self.assertTrue(any(і["economics"]["uah_per_ha"] == 12000.0 for і in ж))
        self.assertTrue(any("Можливість" in і["sentence"] for і in ж))

    def test_лічильник_доказів_не_гривня(self):
        ж = self.за_ключем["живлення"]
        # один негативний доказ живлення + один позитивний вапнування; точність — жодного
        self.assertEqual(ж["evidence_count_by_key"], {"nutrition": 1, "liming": 1, "precision": 0})
        self.assertEqual(ж["evidence_count"], 2)
        self.assertTrue(ж["evidence_count_is_not_money"])


class ДваГосподарстваНеЗмішуються(unittest.TestCase):
    def test_адреси_атомів_різних_господарств_різні(self):
        а = З.зібрати(payload(farm="Г1"))
        б = З.зібрати(payload(farm="Г2"))
        ключі_а = {x["address"]["key"] for x in а["atoms"]}
        ключі_б = {x["address"]["key"] for x in б["atoms"]}
        self.assertFalse(ключі_а & ключі_б)
        self.assertTrue(all(x["address"]["farm"] == "Г2" for x in б["atoms"]))

    def test_зміна_знімка_зсуває_усі_адреси(self):
        а = З.зібрати(payload(знімок="еталон-а"))
        б = З.зібрати(payload(знімок="еталон-б"))
        self.assertFalse({x["id"] for x in а["atoms"]} & {x["id"] for x in б["atoms"]})


class Специфікація(unittest.TestCase):
    def test_оголошує_28_дій_і_відсутність_суми(self):
        с = П.специфікація()
        self.assertEqual(с["canonical_action_count"], 28)
        self.assertFalse(с["money_is_summed_across_shelves"])
        self.assertEqual(с["keys_without_own_money"], ["water", "precision"])
        self.assertEqual(с["actions_without_a_decision_owner_are_execution_modes"],
                         ["action.calibrate_application_equipment"])



class ЛишеПланування(unittest.TestCase):
    """Контракт D2: строк сівби не пропонується на екрані 03 ні інструментом, ні варіантом."""

    def test_зміна_строку_сівби_не_виходить_у_картки(self):
        п = payload()
        текст = json.dumps(П.проєкція(п, З.зібрати(п)), ensure_ascii=False)
        self.assertNotIn("action.adjust_sowing_date", текст)
        self.assertIn("action.adjust_sowing_date", П.ЗА_КЛЮЧЕМ["сівба"]["дії_рішення"],
                      "у реєстрі дій вона лишається — за Плануванням")


class ВидПолиць(unittest.TestCase):
    """F2: ротація, живлення, захист, обробіток — свій вид з атомів сезону."""

    @staticmethod
    def атом(назва, значення, зона=None):
        return {"name": назва, "value": значення, "address": {"zone": зона}}

    def test_живлення_невідоме_не_нуль_і_зонові_не_змішуються(self):
        атоми = [self.атом("applied_kg_per_ha · N", 47.0), self.атом("applied_kg_per_ha · S", None),
                 self.атом("measured · P_Bray", 83.3), self.атом("measured · P_Bray", 10.0, "Z1")]
        в = П._візуал(П.ЗА_КЛЮЧЕМ["живлення"], {}, [], атоми)
        self.assertEqual(в["kind"], "nutrient_bars")
        self.assertEqual({а["element"]: а["kg_ha"] for а in в["applied"]}["S"], None)
        self.assertEqual(в["measured"][0]["value"], 83.3, "зоновий атом не підміняє польовий")

    def test_ротація_захист_обробіток(self):
        атоми = [self.атом("crop", "Горох"), self.атом("predecessors_most_recent_first", ["Кукурудза", "Ріпак"]),
                 self.атом("pesticide_events", 9), self.атом("events_by_class · гербіцид", 5),
                 self.атом("distinct_modes_of_action", ["HRAC 2"]), self.атом("operations", ["Оранка"])]
        self.assertEqual(П._візуал(П.ЗА_КЛЮЧЕМ["ротація"], {}, [], атоми)["predecessors"], ["Кукурудза", "Ріпак"])
        захист = П._візуал(П.ЗА_КЛЮЧЕМ["захист"], {}, [], атоми)
        self.assertEqual((захист["events"], захист["by_class"]), (9, {"гербіцид": 5}))
        self.assertEqual(П._візуал(П.ЗА_КЛЮЧЕМ["обробіток"], {}, [], атоми)["operations"], ["Оранка"])

    def test_без_атомів_виду_немає(self):
        for ключ in ("ротація", "живлення", "захист", "обробіток"):
            self.assertIsNone(П._візуал(П.ЗА_КЛЮЧЕМ[ключ], {}, [], []), ключ)


if __name__ == "__main__":
    unittest.main()
