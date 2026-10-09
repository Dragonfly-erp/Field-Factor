# -*- coding: utf-8 -*-
"""Synthetic behavioral checks of the two-gap/evidence adapter (no farm data)."""
import importlib.util
import pathlib
import unittest
from decimal import Decimal

FILE = (pathlib.Path(__file__).resolve().parents[1] / "app" / "core" /
        "напрями" / "порівняння_розривів.py")
spec = importlib.util.spec_from_file_location("ff_two_gap_test", FILE)
FF = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FF)


def price_effect(physical, gate, money_type, what, cap=None):
    assert money_type == "HISTORICAL_DIAGNOSTIC_TRANSFERRED"
    assert cap is None  # Y4 must never constrain the separate challenger
    if not gate.get("eligible"):
        return {"state": "PRICE_UNKNOWN", "gross_value_uah_per_ha": None}
    return {"state": "VALUED", "gross_value_uah_per_ha": str(
        (Decimal(str(physical)) * Decimal(str(gate["price_uah_t"]))).quantize(
            Decimal("0.01")))}


Y4 = {"state": "BELOW_REFERENCE", "actual_yield_t_ha": 7,
      "reference_t_ha": 9, "shortfall_t_ha": 2,
      "signed_deviation_t_ha": -2, "outperformance_t_ha": 0,
      "reference_method_version": "Y4/1.1", "reference_status": "REFERENCE_ESTABLISHED"}
P2 = {"strict_attributed_t_ha": 0.3, "strict_unattributed_t_ha": 1.7}
PRICE = {"eligible": True, "price_uah_t": "8000"}


def all_dirs(effects=None, with_money=True):
    data = [{"direction_key": key, "effect_estimates": [],
             "conditional_scenarios": [], "monetary_headline": {"by_money_type": {}}}
            for key in FF.DIRECTIONS]
    by_key = {d["direction_key"]: d for d in data}
    for key, es in (effects or {}).items():
        by_key[key]["effect_estimates"] = es
    if with_money:
        by_key["water"]["monetary_headline"]["by_money_type"] = {
            "STRICT_HISTORICAL_ATTRIBUTION": {
                "uah_per_ha": "-2400.00", "physical_t_ha": "0.3",
                "state": "VALUED"},
            "HISTORICAL_DIAGNOSTIC_TRANSFERRED": {
                "uah_per_ha": "-8000.00", "physical_t_ha": "1.0",
                "state": "VALUED"}}
        by_key["water"]["evidence_strength"] = "LOW"
        by_key["water"]["evidence_origin"] = "DERIVED_CALCULATION"
    return data


def source_signals():
    return {
        "water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                   "raw_modelled_water_pressure_t_ha": 1.0,
                   "diagnostic_contribution_to_yield_gap_t_ha": 0.2,
                   "result_status": "DIAGNOSTIC_ONLY"}],
        "nutrition": [{"cause_id": "state.soil_nutrient_supply", "unit": "t/ha",
                       "diagnostic_loss_t_ha": 0.4, "is_strictly_attributed": False}],
        "liming": [{"cause_id": "cause.soil_acidity_constraint", "unit": "t/ha",
                    "diagnostic_loss_t_ha": 0.8,
                    "is_strictly_attributed": False}],
    }


class TwoGaps(unittest.TestCase):
    def test_canonical_y4_and_p2_unchanged_and_model_does_not_use_y4_shortfall(self):
        signs = dict(Y4)
        dirs = all_dirs(source_signals())
        out = FF.compare(signs, P2, dirs, PRICE, price_effect)
        self.assertEqual(out["canonical_y4"]["shortfall_t_ha"], "2")
        self.assertTrue(out["strict_p2"]["reconciles_with_y4"])
        self.assertEqual(out["factor_challenger"]["physical_t_ha"], "1")
        self.assertEqual(out["factor_challenger"]["gross_uah_per_ha"], "8000.00")
        self.assertEqual(out["factor_challenger"]["sensitivity_t_ha"]["low"], "0")
        self.assertEqual(out["factor_challenger"]["sensitivity_t_ha"]["high"], "1.8")
        self.assertTrue(out["factor_challenger"]["no_overlap_high_is_not_a_statistically_calibrated_bound"])
        self.assertEqual(out["reconciliation"]["y4_minus_factor_orientation_t_ha"], "1")
        self.assertFalse(out["factor_challenger"]["uses_y4_shortfall_as_arithmetic_input"])
        self.assertFalse(out["factor_challenger"]["comparison_is_a_complete_independent_second_yield_gap"])
        self.assertEqual(signs, Y4)

    def test_y4_money_reused_from_single_historical_authority(self):
        existing = {"gross_shortfall_value_uah_per_ha": "16000.00", "state": "VALUED"}
        out = FF.compare(Y4, P2, all_dirs(source_signals()), PRICE, price_effect,
                         historical_valuation=existing)
        self.assertEqual(out["canonical_y4"]["gross_shortfall_uah_per_ha"], "16000.00")
        self.assertEqual(out["reconciliation"]["y4_minus_factor_orientation_uah_per_ha"], "8000.00")
        self.assertTrue(out["canonical_y4"]["historical_money_reused_not_revalued"])
        self.assertEqual(existing["gross_shortfall_value_uah_per_ha"], "16000.00")

    def test_soil_chemistry_overlaps_and_dominant_vs_sum_not_additive(self):
        x = FF.compare(Y4, P2, all_dirs(source_signals()), PRICE, price_effect)
        f = x["factor_challenger"]
        self.assertEqual(len(f["groups"]), 2)
        self.assertEqual(f["sensitivity_t_ha"]["dominant_group_orientation"], "1")
        self.assertEqual(f["sensitivity_t_ha"]["no_overlap_upper_scenario"], "1.8")
        self.assertTrue(x["no_independent_gross_sum_across_directions"])
        self.assertEqual(f["direction_coverage_count"], 3)

    def test_duplicated_effect_cross_direction_is_not_two_losses(self):
        effects = source_signals()
        effects["tillage"] = [dict(effects["water"][0])]
        x = FF.compare(Y4, P2, all_dirs(effects), PRICE, price_effect)
        self.assertEqual(len(x["factor_challenger"]["groups"]), 2)
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "1")

    def test_factor_orientation_can_exceed_y4_and_is_not_clipped(self):
        effects = source_signals()
        effects["water"][0]["raw_modelled_water_pressure_t_ha"] = 3.5
        x = FF.compare(Y4, P2, all_dirs(effects), PRICE, price_effect)
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "3.5")
        self.assertEqual(x["reconciliation"]["y4_minus_factor_orientation_t_ha"], "-1.5")
        self.assertTrue(x["reconciliation"]["do_not_force_equal"])

    def test_price_absence_does_not_destroy_physical_model(self):
        x = FF.compare(Y4, P2, all_dirs(source_signals()),
                       {"eligible": False}, price_effect)
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "1")
        self.assertIsNone(x["factor_challenger"]["gross_uah_per_ha"])
        self.assertEqual(x["factor_challenger"]["gross_state"], "PRICE_UNKNOWN")

    def test_no_model_is_unknown_not_zero(self):
        out = FF.compare(Y4, P2, all_dirs({}), PRICE, price_effect)
        self.assertIsNone(out["factor_challenger"]["physical_t_ha"])
        self.assertEqual(out["factor_challenger"]["state"], "NOT_CALCULATED")

    def test_outperformance_y4_not_negative_loss(self):
        signs = dict(Y4, actual_yield_t_ha=10, reference_t_ha=9,
                     signed_deviation_t_ha=1, shortfall_t_ha=0,
                     outperformance_t_ha=1, state="ABOVE_REFERENCE")
        out = FF.compare(signs, {"strict_attributed_t_ha": 0,
                                 "strict_unattributed_t_ha": 0},
                         all_dirs(source_signals()), PRICE, price_effect)
        self.assertEqual(out["canonical_y4"]["outperformance_t_ha"], "1")
        self.assertEqual(out["canonical_y4"]["shortfall_t_ha"], "0")
        self.assertEqual(out["factor_challenger"]["physical_t_ha"], "1")
        self.assertNotEqual(out["reconciliation"]["y4_minus_factor_orientation_t_ha"], "0")

    def test_bad_p2_identity_is_reported_never_repaired(self):
        out = FF.compare(Y4, {"strict_attributed_t_ha": 0.3,
                              "strict_unattributed_t_ha": 1.5},
                         all_dirs({}), PRICE, price_effect)
        self.assertFalse(out["strict_p2"]["reconciles_with_y4"])

    def test_unknown_nan_boolean_physical_not_accepted(self):
        effects = {"water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                              "raw_modelled_water_pressure_t_ha": float("nan")}]}
        for bad in (float("nan"), float("inf"), -1, True):
            effects["water"][0]["raw_modelled_water_pressure_t_ha"] = bad
            self.assertEqual(FF.compare(Y4,P2,all_dirs(effects),PRICE,price_effect)
                             ["factor_challenger"]["state"], "NOT_CALCULATED")

    def test_reject_unknown_duplicate_or_missing_direction(self):
        for bad in (all_dirs({})[:-1], all_dirs({})+[all_dirs({})[0]]):
            with self.assertRaises(ValueError):
                FF.compare(Y4, P2, bad, PRICE, price_effect)


class TwoEvidenceLevels(unittest.TestCase):
    def test_four_cells_preserved_strict_not_high_because_booked(self):
        data = all_dirs({})
        m = FF.direction_matrix(next(d for d in data if d["direction_key"]=="water"))
        self.assertEqual(m["strict_p2_separate_from_confidence_tiers"]["gross_uah_per_ha"], "-2400.00")
        self.assertTrue(m["strict_p2_separate_from_confidence_tiers"]["is_strict_p2_booking"])
        self.assertEqual(m["historical"][FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(m["historical"][FF.EXPLORATORY]["gross_uah_per_ha"], "-8000.00")
        self.assertTrue(m["different_tiers_never_sum"])
        self.assertEqual(m["opportunity"][FF.LOCAL]["state"], "NOT_ESTABLISHED")

    def test_strict_booking_entering_local_tier_requires_real_provenance(self):
        direction = next(d for d in all_dirs({}) if d["direction_key"] == "water")
        strict = direction["monetary_headline"]["by_money_type"]["STRICT_HISTORICAL_ATTRIBUTION"]
        strict["effect_evidence_class"] = "LOCAL_IDENTIFIED"
        strict["evidence_strength"] = "HIGH"
        mat = FF.direction_matrix(direction)
        self.assertEqual(mat["historical"][FF.LOCAL]["gross_uah_per_ha"], "-2400.00")
        self.assertTrue(mat["strict_p2_separate_from_confidence_tiers"]["is_strict_p2_booking"])

    def test_local_association_never_high_and_two_scenarios_not_summed(self):
        direction=all_dirs({})[0]
        direction["conditional_scenarios"] = [
            {"conditional_delta_y": 0.2, "preplanning_gross_uah_per_ha": "1600",
             "action_id": "action.select_hybrid", "effect_evidence_class":"ASSOCIATION_ONLY",
             "origin_type": "LOCAL_ASSOCIATION", "evidence_strength":"LOW", "response_model":"SYN"},
            {"conditional_delta_y": 0.4, "preplanning_gross_uah_per_ha": "3200",
             "action_id": "action.select_hybrid", "effect_evidence_class":"TRANSFERRED_EXTERNAL",
             "origin_type": "TRANSFERRED_BENCHMARK", "response_model":"SYN2"},
        ]
        m=FF.direction_matrix(direction)
        self.assertEqual(m["opportunity"][FF.LOCAL]["state"],"NOT_ESTABLISHED")
        self.assertEqual(m["opportunity"][FF.EXPLORATORY]["candidate_count"],2)
        self.assertEqual(m["opportunity"][FF.EXPLORATORY]["gross_uah_per_ha"],"1600.00")

    def test_locally_identified_action_needs_separate_action_evidence(self):
        direction=all_dirs({})[0]
        scenario={"conditional_delta_y":0.4, "preplanning_gross_uah_per_ha":"3200",
                  "effect_evidence_class":"LOCAL_IDENTIFIED", "evidence_strength":"HIGH"}
        direction["conditional_scenarios"]=[scenario]
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.LOCAL]["state"],"NOT_ESTABLISHED")
        scenario["action_evidence_class"]="LOCALLY_VALIDATED"
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.LOCAL]["gross_uah_per_ha"],"3200.00")

    def test_false_nan_future_money_excluded(self):
        direction=all_dirs({})[0]
        direction["conditional_scenarios"]=[{"conditional_delta_y":None,
                                             "preplanning_gross_uah_per_ha":"NaN"}]
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.EXPLORATORY]["state"],"NOT_ESTABLISHED")


if __name__=="__main__":
    unittest.main()
