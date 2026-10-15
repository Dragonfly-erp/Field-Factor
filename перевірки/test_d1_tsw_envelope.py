# -*- coding: utf-8 -*-
"""Synthetic arithmetic fixtures only; no registry records or farm data."""
import copy
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.core.напрями import норма_відгук as response


def fixture(points=None):
    stratum = {
        "stratum_id": "SYNTHETIC_TEST_ONLY",
        "condition": {},
        "condition_reference": {"low": 100.0, "high": 200.0},
        "optimum_rate": 150.0,
        "deficit_below_optimum": 0.2,
        "deficit_above_optimum": 0.4,
    }
    if points:
        stratum["response_points"] = points
    record = {
        "role": "SYNTHETIC_TEST_ONLY",
        "expert_model": {
            "rate_basis": "SOWN_SEEDS_PER_HA",
            "support": {"low": 100.0, "high": 200.0},
            "sensitivity": {"low": 0.5, "central": 1.0, "high": 1.5},
            "strata": [stratum],
        },
    }
    derived = {
        "derived_low": 100.0, "derived_high": 200.0,
        "support_low": 100.0, "support_high": 200.0,
        "recorded_mass_kg_per_ha": 0.01,
        "thousand_seed_weight_assumed_g": [50.0, 100.0],
        "target_basis": "SOWN_SEEDS_PER_HA",
    }
    return record, stratum, derived


def scenario(data=None, actual=10.0):
    record, stratum, derived = copy.deepcopy(data or fixture())
    return response._мтн_сценарій(
        record, stratum, derived, "KG_PER_HA", {}, actual)


class TswEnvelope(unittest.TestCase):
    def pair(self, result, index=0):
        return result["effects_by_alternative"][index]

    def test_interior_peak_changes_lower_bound(self):
        # f(A)=0.8,1,0.6; B=100 => 10*(0.8/f(A)-1).
        # With sensitivity 0.5..1.5 the true minimum is -3,
        # at the interior peak; endpoint-only evaluation misses it.
        self.assertEqual(scenario()["conditional_span_t_ha"], [-6.0, 5.0])

    def test_fixed_alternatives_have_separate_tsw_and_sensitivity_spans(self):
        result = scenario()
        first, second = result["effects_by_alternative"]
        self.assertEqual(first["tsw_only_span_t_ha"], [-2.0, 3.33333])
        self.assertEqual(first["conditional_span_t_ha"], [-3.0, 5.0])
        self.assertEqual(second["tsw_only_span_t_ha"], [-4.0, 0.0])
        self.assertEqual(second["conditional_span_t_ha"], [-6.0, 0.0])
        self.assertFalse(result["span_is_attributable_to_the_tsw_assumption"])
        self.assertTrue(result["alternatives_must_not_be_summed"])

    def test_interior_piecewise_knot_is_used_even_if_not_optimum_anchor(self):
        data = fixture([[100, 0.8], [125, 1.0], [150, 0.7], [200, 0.6]])
        first = self.pair(scenario(data))
        self.assertEqual(first["conditional_span_t_ha"], [-3.0, 5.0])
        self.assertIn(125.0, [p["derived_rate"]
                             for p in scenario(data)["effects_by_derived_rate"]])

    def test_identical_pair_is_computed_zero_not_missing(self):
        data = fixture()
        data[2].update(derived_low=100.0, derived_high=100.0)
        first = self.pair(scenario(data))
        self.assertEqual(first["conditional_span_t_ha"], [0.0, 0.0])
        self.assertEqual(first["tsw_only_span_t_ha"], [0.0, 0.0])

    def test_no_actual_yield_means_no_tonnes_but_relative_bounds_survive(self):
        result = scenario(actual=None)
        self.assertIsNone(result["conditional_span_t_ha"])
        self.assertIsNone(self.pair(result)["conditional_span_t_ha"])
        self.assertEqual(self.pair(result)["relative_span"], [-0.3, 0.5])
        self.assertTrue(result["factual_channel_remains_unknown_under_d18"])

    def test_zero_actual_yield_is_not_missing(self):
        result = scenario(actual=0)
        self.assertEqual(self.pair(result)["conditional_span_t_ha"], [0.0, 0.0])

    def test_stratum_sensitivity_overrides_model(self):
        data = fixture()
        data[1]["sensitivity"] = {"low": 1.0, "central": 1.0, "high": 2.0}
        self.assertEqual(self.pair(scenario(data))["conditional_span_t_ha"],
                         [-4.0, 6.66667])

    def test_clipped_interval_never_evaluates_outside_support(self):
        data = fixture()
        data[2].update(derived_low=50.0, derived_high=250.0)
        result = scenario(data)
        self.assertTrue(result["interval_was_clipped_to_the_support"])
        self.assertTrue(all(100 <= p["derived_rate"] <= 200
                            for p in result["effects_by_derived_rate"]))

    def test_invalid_curve_has_no_claimed_full_envelope(self):
        data = fixture([[100, 0.8], [125, 0.0], [200, 0.6]])
        result = scenario(data)
        self.assertIsNone(self.pair(result)["conditional_span_t_ha"])
        self.assertFalse(self.pair(result)["covers_the_whole_supported_interval"])

    def test_undeclared_alternative_stays_absent(self):
        data = fixture()
        data[1]["condition_reference"]["high"] = None
        second = self.pair(scenario(data), 1)
        self.assertIsNone(second["conditional_span_t_ha"])
        self.assertEqual(second["state"], "ALTERNATIVE_IS_NOT_DECLARED_BY_THIS_STRATUM")

    def test_missing_or_reversed_interval_never_produces_a_number(self):
        for key, value in (("support_high", None), ("derived_low", 300.0),
                           ("derived_high", float("nan")),
                           ("support_high", float("inf"))):
            with self.subTest(key=key, value=value):
                data = fixture()
                data[2][key] = value
                result = scenario(data)
                self.assertIsNone(result["conditional_span_t_ha"])

    def test_dense_independent_quadratic_oracle_fits_each_fixed_alternative(self):
        result = scenario()
        for index, b_yield in enumerate((0.8, 0.6)):
            lo, hi = self.pair(result, index)["conditional_span_t_ha"]
            for i in range(1001):
                a = 100 + i / 10
                deficit = 0.2 if a <= 150 else 0.4
                a_yield = 1 - deficit * ((a - 150) / 50) ** 2
                for multiplier in (0.5, 1.0, 1.5):
                    expected = 10 * (b_yield / a_yield - 1) * multiplier
                    self.assertGreaterEqual(expected, lo - 1e-5)
                    self.assertLessEqual(expected, hi + 1e-5)


if __name__ == "__main__":
    unittest.main()
