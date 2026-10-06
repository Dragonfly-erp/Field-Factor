# -*- coding: utf-8 -*-
"""Synthetic non-private guards for Y1 candidate semantics."""
from __future__ import annotations
import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).with_name("y1_candidate_references.py")
spec = importlib.util.spec_from_file_location("y1_test", path)
assert spec and spec.loader
y1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(y1)


def row(field, crop="CROP", season=2025, yield_t=3.0, field_type="A", weather=1.0, area=10.0):
    return {"field": field, "crop": crop, "season": season, "source_row": field + str(season),
            "yield_source_c_ha": yield_t * 10, "yield_t_ha": yield_t, "area": area, "field_type": field_type,
            "physical_context": "LOAM" if field_type == "A" else "SAND",
            "weather": {key: (weather * (i + 1) if weather is not None else None) for i, key in enumerate(y1.WEATHER_FEATURES)}, "weather_complete": weather is not None}


class Y1Candidates(unittest.TestCase):
    def setUp(self):
        self.rows = [row("A", yield_t=1), row("B", yield_t=2), row("C", yield_t=3), row("D", yield_t=4), row("E", yield_t=5), row("F", field_type="B", yield_t=6), row("G", yield_t=4.5)]

    def test_type_crop_loo_excludes_entire_target_field(self):
        target = self.rows[0]
        before = y1.type_crop_loo(target, self.rows)
        extra = row("A", season=2024, yield_t=999)
        after = y1.type_crop_loo(target, self.rows + [extra])
        self.assertEqual(before["reference_t_ha"], after["reference_t_ha"])
        self.assertTrue(before["target_field_completely_excluded"])

    def test_type_crop_cohort_and_broader_crop_fallback_are_explicit(self):
        self.assertEqual(y1.type_crop_loo(self.rows[0], self.rows)["fallback_step"], "TYPE_CROP_ANALOGUE")
        sparse = row("Z", field_type="Z")
        self.assertEqual(y1.type_crop_loo(sparse, self.rows + [sparse])["fallback_step"], "BROADER_CROP_POOL")

    def test_missing_type_is_not_invented(self):
        target = row("Z", field_type=None)
        result = y1.type_crop_loo(target, self.rows + [target])
        self.assertEqual(result["type_availability"], "MISSING")
        self.assertEqual(result["training_cohort_class"], "crop")

    def test_type_crop_fallback_is_not_counted_as_direct(self):
        target = row("Z", field_type=None)
        result = y1.type_crop_loo(target, self.rows + [target])
        paths = y1.path_accounting("type_crop_loo_analogue", [result])
        self.assertEqual(result["direct_path_blocker"], "TYPE_IDENTITY_JOIN_UNAVAILABLE")
        self.assertEqual(paths["direct_established"], 0)
        self.assertEqual(paths["broader_crop_fallback_established"], 1)
        self.assertTrue(paths["path_counts_sum_to_targets"])

    def test_raw_trajectory_uses_only_prior_observations(self):
        target = row("A", season=2025, yield_t=100)
        rows = [row("A", season=2023, yield_t=2), row("A", season=2024, yield_t=4), target, row("A", season=2026, yield_t=999)]
        self.assertEqual(y1.raw_trajectory(target, rows)["reference_t_ha"], 3.0)

    def test_partial_pooling_n_one_is_not_zero_or_certain(self):
        target = row("A", season=2025, yield_t=4); rows = [row("A", season=2024, yield_t=2)] + [row(chr(66+i), season=2024, yield_t=4+i) for i in range(5)] + [target]
        result = y1.pooled_trajectory(target, rows)
        self.assertEqual(result["own_history_support"], 1)
        self.assertGreater(result["pooling_weight"], 0); self.assertLess(result["pooling_weight"], 1)
        self.assertIsNotNone(result["reference_t_ha"])

    def test_larger_history_gets_more_own_weight(self):
        target = row("A", season=2026); rows = [row("A", season=2023), row("A", season=2024), row("A", season=2025)] + [row(chr(66+i), season=2024) for i in range(5)] + [target]
        self.assertGreater(y1.pooled_trajectory(target, rows)["pooling_weight"], 0.45)

    def test_no_own_history_uses_real_prior_analogue_when_supported(self):
        target = row("T", season=2025)
        pool = [row(chr(65 + i), season=2024, yield_t=2 + i) for i in range(5)]
        result = y1.pooled_trajectory(target, pool + [target])
        self.assertEqual(result["fallback_step"], "PRIOR_INTERNAL_ANALOGUE")
        self.assertIsNotNone(result["reference_t_ha"])
        self.assertEqual(result["pooling_weight"], 0.0)
        self.assertEqual(result["candidate_status"], "EXPERIMENTAL_FALLBACK")

    def test_no_own_history_without_pool_is_unavailable(self):
        target = row("T", season=2025)
        pool = [row("A", season=2024), row("B", season=2024)]
        result = y1.pooled_trajectory(target, pool + [target])
        self.assertEqual(result["fallback_step"], "REFERENCE_NOT_ESTABLISHED")
        self.assertIsNone(result["reference_t_ha"])

    def test_conditional_is_weather_sensitive(self):
        target_low = row("T", weather=1.1); target_high = row("T", weather=9.9)
        training = [row(chr(65+i), yield_t=2 + i/10, weather=1+i) for i in range(5)] + [row(chr(70+i), yield_t=5 + i/10, weather=9+i) for i in range(5)]
        self.assertNotEqual(y1.conditional_weather_physical(target_low, training + [target_low])["reference_t_ha"], y1.conditional_weather_physical(target_high, training + [target_high])["reference_t_ha"])

    def test_missing_weather_falls_back_without_harming_analogue(self):
        target = row("T", weather=None); target["weather"] = {key: None for key in y1.WEATHER_FEATURES}; target["weather_complete"] = False
        conditional = y1.conditional_weather_physical(target, self.rows + [target])
        self.assertEqual(conditional["fallback_step"], "PRIOR_INTERNAL_ANALOGUE")
        self.assertIsNone(conditional["missing_reason"])
        self.assertEqual(conditional["direct_path_blocker"], "CONDITIONAL_FEATURES_MISSING")
        paths = y1.path_accounting("conditional_weather_physical_upper", [conditional])
        self.assertEqual(paths["prior_analogue_fallback_established"], 1)
        self.assertEqual(paths["reference_not_established"], 0)
        self.assertIsNotNone(y1.type_crop_loo(target, self.rows + [target])["reference_t_ha"])

    def test_context_participates_in_conditional_structure(self):
        target = self.rows[0]
        result = y1.conditional_weather_physical(target, self.rows)
        self.assertIn("soil texture", result["persistent_context"])

    def test_units_and_tonnes_use_explicit_area_role(self):
        result = y1.type_crop_loo(self.rows[0], self.rows)
        self.assertEqual(result["source_unit"], "centner_per_hectare")
        self.assertEqual(result["conversion"], "1 t/ha = 10 ц/га")
        self.assertEqual(result["reference_tonnes"], result["reference_t_ha"] * 10.0)
        no_area = row("Z", area=None); missing = y1.type_crop_loo(no_area, self.rows + [no_area])
        self.assertEqual(missing["tonnes_missing_reason"], "AREA_UNAVAILABLE")

    def test_cutoff_prevents_future_training_leakage(self):
        target = row("T", season=2025); future = row("F", season=2026, yield_t=999)
        result = y1.type_crop_loo(target, self.rows + [target, future], cutoff=2025)
        self.assertLess(result["training_support"], len(self.rows))

    def test_fallback_ladder_has_external_unavailable_state(self):
        lone = row("T", weather=None); lone["weather"] = {k:None for k in y1.WEATHER_FEATURES}; lone["weather_complete"] = False
        result = y1.conditional_weather_physical(lone, [lone])
        self.assertEqual(result["missing_reason"], "EXTERNAL_SCENARIO_NOT_AVAILABLE")

    def test_no_price_input(self):
        self.assertNotIn("price", str(y1.METHOD_SPECS["type_crop_loo_analogue"]).lower())

    def test_path_counts_sum_exactly_to_targets(self):
        direct = y1.type_crop_loo(self.rows[0], self.rows)
        fallback_target = row("Z", field_type=None)
        fallback = y1.type_crop_loo(fallback_target, self.rows + [fallback_target])
        unavailable = y1.type_crop_loo(row("L", crop="LONE", field_type=None), [row("L", crop="LONE", field_type=None)])
        paths = y1.path_accounting("type_crop_loo_analogue", [direct, fallback, unavailable])
        self.assertTrue(paths["path_counts_sum_to_targets"])
        self.assertEqual(paths["direct_established"] + paths["broader_crop_fallback_established"] + paths["reference_not_established"], paths["targets"])

if __name__ == "__main__": unittest.main(verbosity=2)
