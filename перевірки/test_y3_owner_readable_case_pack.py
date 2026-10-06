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
        self.assertEqual(case["FACT"]["price_state"], "NOT_EVALUATED_FOR_THIS_CASE")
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
        context = {"deep_profile_fields": {"D"}, "history_only_fields": {"H"}, "price_records": [], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases(rows, [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[5]]["field"], "D")
        self.assertEqual(selected[y3.CASE_TYPES[6]]["field"], "H")

    def test_case_type_set_is_complete(self):
        self.assertEqual(len(y3.CASE_TYPES), 7)
        self.assertIn("UNFINISHED_SEASON", y3.CASE_TYPES)

    def test_priced_completed_row_does_not_qualify_as_no_price(self):
        row = completed("A")
        price = {"культура": row["crop"], "ціна_грн_т": 1000, "дата": "2026-10-01", "джерело": "source", "VAT_status": "IN_VAT", "price_basis": "farm_gate"}
        context = {"deep_profile_fields": set(), "history_only_fields": set(), "price_records": [price], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([row], [], {}, context)
        self.assertIsNone(selected[y3.CASE_TYPES[3]])

    def test_no_price_case_requires_actual_absence_under_current_semantics(self):
        row = completed("A")
        incomplete = {"культура": row["crop"], "ціна_грн_т": 1000, "дата": "2026-10-01", "джерело": "source"}
        context = {"deep_profile_fields": set(), "history_only_fields": set(), "price_records": [incomplete], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([row], [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[3]]["price_state"], "NO_APPLICABLE_SAME_CROP_PRICE_WITH_REQUIRED_PROVENANCE")

    def test_large_gap_alone_does_not_establish_favourable_season(self):
        row = completed("A", season=2025, value=2.0)
        peers = [completed(str(i), season=2025, value=1.0) for i in range(1, 5)]
        later_low = [completed("L" + str(i), season=2026, value=5.0) for i in range(5)]
        view = candidate(row, "conditional_weather_physical_upper", 8.0)
        selected = y3.select_cases([row, *peers, *later_low], [], y3.candidate_views([view]))
        self.assertIsNone(selected[y3.CASE_TYPES[0]])

    def test_texture_alone_is_not_deep_profile(self):
        textured = completed("T", context="LOAM")
        selected = y3.select_cases([textured], [], {})
        self.assertIsNone(selected[y3.CASE_TYPES[5]])

    def test_history_only_excludes_deeper_context_populations(self):
        yield_only = completed("Y")
        soil_only = completed("S", context="LOAM")
        operations_only = completed("O")
        deep = completed("D", context="LOAM")
        context = {"deep_profile_fields": {"D"}, "history_only_fields": {"Y"}, "price_records": [], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([yield_only, soil_only, operations_only, deep], [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[5]]["field"], "D")
        self.assertEqual(selected[y3.CASE_TYPES[6]]["field"], "Y")

    def test_unavailable_case_type_remains_honest(self):
        row = completed("A", crop="Пшениця озима")
        selected = y3.select_cases([row], [], {})
        self.assertIsNone(selected[y3.CASE_TYPES[0]])


if __name__ == "__main__":
    unittest.main(verbosity=2)
