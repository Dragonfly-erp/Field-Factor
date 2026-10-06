# -*- coding: utf-8 -*-
"""Synthetic guards for Y2 time-respecting validation semantics."""
from __future__ import annotations

import importlib.util
import pathlib
import random
import unittest

path = pathlib.Path(__file__).with_name("y2_time_respecting_validation.py")
spec = importlib.util.spec_from_file_location("y2_test", path)
assert spec and spec.loader
y2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(y2)
y1 = y2.y1


def row(field, season, yield_t, crop="CROP", group="G1", weather=1.0):
    return {
        "field": field, "crop": crop, "season": season, "source_row": f"{field}-{season}",
        "yield_source_c_ha": yield_t * 10, "yield_t_ha": yield_t, "area": 10.0,
        "field_type": None, "physical_context": "LOAM",
        "weather": {key: weather * (index + 1) for index, key in enumerate(y1.WEATHER_FEATURES)},
        "weather_complete": True, "spatial_group": group,
    }


class Y2Validation(unittest.TestCase):
    def setUp(self):
        self.rows = [
            *[row(f"A{index}", 2021, 2 + index / 10, group="G1") for index in range(5)],
            *[row(f"B{index}", 2022, 3 + index / 10, group="G2") for index in range(5)],
            *[row(f"C{index}", 2023, 4 + index / 10, group="G1") for index in range(5)],
            *[row(f"D{index}", 2024, 5 + index / 10, group="G2") for index in range(5)],
        ]

    def test_temporal_fold_holds_out_target_season(self):
        fold, details = y2.evaluate_temporal_split(self.rows, "fold", 2023, 2024)
        self.assertEqual(fold["target_count"], 5)
        self.assertTrue(all(item["training_cutoff"] == 2023 for item in details))
        self.assertTrue(all(item["target"]["season"] == 2024 for item in details))

    def test_no_random_shuffle_is_declared(self):
        fold, _ = y2.evaluate_temporal_split(self.rows, "fold", 2023, 2024)
        self.assertFalse(fold["random_shuffle_used"])

    def test_metrics_do_not_call_unobserved_counterfactual_a_false_rate(self):
        results = [{"reference_t_ha": 6.0, "observed_yield_t_ha": 5.0,
                    "uncertainty": {"iqr_t_ha": 1.0}, "fallback_step": "BROADER_CROP_POOL",
                    "weather_complete": True, "chronic_low_state": "INSUFFICIENT_PRIOR_SUPPORT"}]
        metrics = y2.metric_summary(results)
        self.assertEqual(metrics["underperformance_signal_proxy"]["false_positive_rate"], "NOT_OBSERVED_COUNTERFACTUAL")
        self.assertEqual(metrics["upper_reference_calibration_proxy"]["observed_at_or_below_reference"], 1)

    def test_spatial_holdout_removes_target_group_from_training(self):
        output = y2.evaluate_spatial_holdout(self.rows, 2023, 2024)
        self.assertEqual(output["state"], "AVAILABLE")
        self.assertTrue(output["target_group_excluded_from_training"])
        self.assertEqual(output["test_targets"], 5)

    def test_spatial_holdout_excludes_own_trajectory_estimand(self):
        output = y2.evaluate_spatial_holdout(self.rows, 2023, 2024)
        self.assertNotIn("partial_pooled_own_field_trajectory", output["methods"])

    def test_weather_leave_one_feature_out_is_reported_and_can_change_reference(self):
        generator = random.Random(19)
        rows = []
        for index in range(16):
            item = row(f"W{index}", 2023, 2.0 + index / 2, group="G1", weather=1.0)
            item["weather"] = {key: generator.uniform(-3.0, 3.0) for key in y1.WEATHER_FEATURES}
            item["physical_context"] = "LOAM"
            rows.append(item)
        target = row("TARGET", 2024, 4.0, group="G2", weather=1.0)
        target["weather"] = {key: generator.uniform(-3.0, 3.0) for key in y1.WEATHER_FEATURES}
        target["physical_context"] = "LOAM"
        diagnostic = y2.conditional_sensitivity([target], rows + [target], 2023)
        features = diagnostic["weather_leave_one_feature_out"]["features"]
        self.assertEqual(set(features), set(y1.WEATHER_FEATURES))
        self.assertTrue(all(value["applicable_targets"] == 1 for value in features.values()))
        self.assertTrue(any(value["reference_changed_above_floating_tolerance"] for value in features.values()))

    def test_context_ablation_only_counts_direct_context_path(self):
        context_rows = [row(f"L{index}", 2023, 3 + index / 10, weather=index) for index in range(5)]
        target = row("TARGET", 2024, 3.5, weather=2.0)
        target["physical_context"] = "LOAM"
        with_context = y2.conditional_sensitivity([target], context_rows + [target], 2023)
        self.assertEqual(with_context["persistent_physical_context_ablation"]["full_context_applicable_targets"], 1)
        target["physical_context"] = None
        without_context = y2.conditional_sensitivity([target], context_rows + [target], 2023)
        self.assertEqual(without_context["persistent_physical_context_ablation"]["full_context_applicable_targets"], 0)

    def test_path_metrics_keep_direct_and_fallback_separate_and_sum(self):
        results = [
            {"reference_t_ha": 5.0, "observed_yield_t_ha": 4.0, "fallback_step": "CONDITIONAL_WEATHER_PHYSICAL_CONTEXT", "uncertainty": {}, "weather_complete": True, "chronic_low_state": "INSUFFICIENT_PRIOR_SUPPORT"},
            {"reference_t_ha": 4.0, "observed_yield_t_ha": 4.5, "fallback_step": "BROADER_CROP_POOL", "uncertainty": {}, "weather_complete": True, "chronic_low_state": "INSUFFICIENT_PRIOR_SUPPORT"},
            {"reference_t_ha": None, "observed_yield_t_ha": 4.0, "fallback_step": "REFERENCE_NOT_ESTABLISHED", "uncertainty": {}, "weather_complete": False, "chronic_low_state": "INSUFFICIENT_PRIOR_SUPPORT"},
        ]
        summary = y2.path_metrics(results)
        self.assertTrue(summary["path_counts_sum_to_targets"])
        self.assertEqual(summary["paths"]["CONDITIONAL_WEATHER_PHYSICAL_CONTEXT"]["targets"], 1)
        self.assertEqual(summary["paths"]["BROADER_CROP_POOL"]["targets"], 1)
        self.assertEqual(summary["paths"]["REFERENCE_NOT_ESTABLISHED"]["reference_established"], 0)

    def test_sensitivity_respects_cutoff(self):
        before = [row(f"B{index}", 2023, 2 + index, weather=index) for index in range(5)]
        future = [row(f"F{index}", 2025, 20 + index, weather=100 + index) for index in range(5)]
        target = row("TARGET", 2024, 4.0, weather=2.0)
        baseline = y2.conditional_sensitivity([target], before + [target], 2023)
        with_future = y2.conditional_sensitivity([target], before + future + [target], 2023)
        self.assertEqual(baseline, with_future)


if __name__ == "__main__":
    unittest.main(verbosity=2)
