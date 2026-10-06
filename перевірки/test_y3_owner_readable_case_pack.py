# -*- coding: utf-8 -*-
"""Synthetic checks for Y3 case-pack boundaries and selection helpers."""
from __future__ import annotations
import importlib.util
import pathlib
import unittest

path = pathlib.Path(__file__).with_name("y3_owner_readable_case_pack.py")
spec = importlib.util.spec_from_file_location("y3_test", path)
assert spec and spec.loader
y3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(y3)


def completed(field, crop="ріпак", season=2025, value=3.0, context=None):
    return {"field": field, "crop": crop, "season": season, "source_row": str(field) + str(season), "yield_t_ha": value, "weather_complete": True, "physical_context": context}


def candidate(row, method, reference=4.0):
    return {"method_id": method, "target": {key: row[key] for key in ("field", "crop", "season", "source_row")}, "reference_t_ha": reference, "candidate_status": "EXPERIMENTAL_NOT_CANONICAL", "fallback_step": "BROADER_CROP_POOL", "training_support": 5, "uncertainty": {"iqr_t_ha": 1.0}, "missing_reason": None}


class Y3CasePack(unittest.TestCase):
    def test_candidate_view_keeps_unavailable_honest(self):
        view = y3.case_view({"reference_t_ha": None, "fallback_step": "REFERENCE_NOT_ESTABLISHED", "missing_reason": "NO_SUPPORT"})
        self.assertEqual(view["state"], "REFERENCE_NOT_ESTABLISHED")
        self.assertEqual(view["missing_reason"], "NO_SUPPORT")

    def test_completed_case_has_all_required_views_and_no_money_claim(self):
        row = completed("A", context="LOAM")
        views = {"type_crop_loo_analogue": candidate(row, "type_crop_loo_analogue"), "partial_pooled_own_field_trajectory": candidate(row, "partial_pooled_own_field_trajectory"), "conditional_weather_physical_upper": candidate(row, "conditional_weather_physical_upper")}
        case = y3.owner_case("CASE", row, views, selection_note="synthetic")
        self.assertEqual(case["FACT"]["price_state"], "NOT_BOUND_TO_Y0_PHYSICAL_FACT")
        self.assertIn("INTERNAL_ANALOG_VIEW", case)
        self.assertIn("OWN_TRAJECTORY_VIEW", case)
        self.assertIn("CONDITIONAL_REFERENCE_VIEW", case)
        self.assertIn("no canonical physical gap", case["LIMIT_OF_CLAIM"].lower())

    def test_unfinished_case_has_no_candidate_reference(self):
        row = {"field": "U", "crop": "соняшник", "season": 2026, "source_row": "u", "yield_t_ha": 0.0}
        case = y3.owner_case("UNFINISHED", row, {}, selection_note="synthetic", factual_status="UNFINISHED")
        self.assertEqual(case["FACT"]["observed_yield_t_ha"], None)
        self.assertEqual(case["CONDITIONAL_REFERENCE_VIEW"]["state"], "NOT_AVAILABLE")

    def test_selection_distinguishes_deep_profile_and_history_only(self):
        deep = completed("D", context="LOAM")
        history = completed("H", context=None)
        rows = [deep, history, completed("X", season=2024), completed("X", season=2023), completed("X", season=2022)]
        selected = y3.select_cases(rows, [], {})
        self.assertTrue(selected[y3.CASE_TYPES[5]]["physical_context"])
        self.assertFalse(selected[y3.CASE_TYPES[6]]["physical_context"])

    def test_case_type_set_is_complete(self):
        self.assertEqual(len(y3.CASE_TYPES), 7)
        self.assertIn("UNFINISHED_SEASON", y3.CASE_TYPES)


if __name__ == "__main__":
    unittest.main(verbosity=2)
