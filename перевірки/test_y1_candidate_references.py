# -*- coding: utf-8 -*-
"""Synthetic non-private guards for Y1 experimental candidates."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import unittest
from unittest import mock


path = pathlib.Path(__file__).with_name("y1_candidate_references.py")
spec = importlib.util.spec_from_file_location("fieldfactor_y1_test", path)
assert spec and spec.loader
y1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(y1)


def r(field, crop="CROP", season=2025, yield_value=30, weather=True):
    return {"source_row": field + str(season), "field": field, "crop": crop, "season": season,
            "yield": float(yield_value), "weather_linked": weather}


class CandidateSemanticsTests(unittest.TestCase):
    def setUp(self):
        self.rows = [r("A", yield_value=10), r("B", yield_value=20), r("C", yield_value=30), r("D", yield_value=40)]

    def test_internal_loo_excludes_target_field(self):
        target = self.rows[0]
        first = y1.internal_loo(target, self.rows)
        changed = [dict(row) for row in self.rows]
        changed[0]["yield"] = 9999
        second = y1.internal_loo(changed[0], changed)
        self.assertEqual(first["reference_value_centner_per_hectare"], second["reference_value_centner_per_hectare"])
        self.assertTrue(first["target_excluded"])

    def test_internal_loo_transparent_broader_fallback(self):
        rows = [r("A", season=2025), r("B", season=2024), r("C", season=2024), r("D", season=2023)]
        result = y1.internal_loo(rows[0], rows)
        self.assertEqual(result["fallback"], "BROADER_CROP_POOL")
        self.assertIsNotNone(result["reference_value_centner_per_hectare"])

    def test_trajectory_uses_only_prior_history(self):
        target = r("A", season=2025, yield_value=100)
        rows = [r("A", season=2023, yield_value=10), r("A", season=2024, yield_value=20), target,
                r("A", season=2026, yield_value=999)]
        result = y1.own_trajectory(target, rows)
        self.assertEqual(result["training_support"], 2)
        self.assertEqual(result["reference_value_centner_per_hectare"], 15.0)

    def test_short_trajectory_is_honestly_not_established(self):
        target = r("A", season=2025)
        result = y1.own_trajectory(target, [r("A", season=2024), target])
        self.assertEqual(result["missing_state"], "REFERENCE_NOT_ESTABLISHED_SHORT_HISTORY")
        self.assertIsNone(result["reference_value_centner_per_hectare"])

    def test_missing_weather_makes_only_conditional_candidate_unavailable(self):
        target = self.rows[0]
        result = y1.conditional_seasonal_upper(target, self.rows, weather_available=False)
        self.assertEqual(result["weather_dependency"], "UNAVAILABLE")
        self.assertEqual(result["missing_state"], "REFERENCE_NOT_ESTABLISHED_WEATHER_UNAVAILABLE")
        self.assertIsNotNone(y1.internal_loo(target, self.rows)["reference_value_centner_per_hectare"])

    def test_conditional_candidate_excludes_target(self):
        result = y1.conditional_seasonal_upper(self.rows[0], self.rows, weather_available=True)
        self.assertEqual(result["training_support"], 3)
        self.assertTrue(result["target_excluded"])


class PrivateSourceIntegrationTests(unittest.TestCase):
    def source_inventory(self, include_weather=True, include_yields=True):
        inventory = {role: {"state": "MISSING", "sha256": None} for role in y1.y0.SOURCES}
        inventory["field_registry"] = {"state": "AVAILABLE", "sha256": "fields"}
        loaded = {"field_registry": [{y1.y0.FIELD: field} for field in ("A", "B", "C", "D")]}
        if include_yields:
            yields = [{y1.y0.FIELD: field, y1.y0.CROP: "CROP", y1.y0.YEAR: 2025,
                       y1.y0.YIELD: value, y1.y0.HARVEST_DATE: "2025-09-01"}
                      for field, value in (("A", 10), ("B", 20), ("C", 30), ("D", 40))]
            inventory["yield_history"] = {"state": "AVAILABLE", "sha256": "yields"}
            loaded["yield_history"] = yields
            if include_weather:
                inventory["weather_season"] = {"state": "AVAILABLE", "sha256": "weather"}
                loaded["weather_season"] = yields
        return inventory, loaded

    def test_no_price_source_is_not_a_y1_physical_gate(self):
        with mock.patch.object(y1.y0, "source_inventory", return_value=self.source_inventory()):
            snapshot, _ = y1.build_candidates(pathlib.Path("SYNTHETIC"))
        self.assertEqual(snapshot["completed_physical_targets"], 4)
        self.assertEqual(snapshot["source_states"]["prices"]["state"], "MISSING")
        self.assertFalse(snapshot["price_is_input"])

    def test_weather_absence_keeps_factual_targets_but_blocks_conditional_candidate(self):
        with mock.patch.object(y1.y0, "source_inventory", return_value=self.source_inventory(include_weather=False)):
            snapshot, results = y1.build_candidates(pathlib.Path("SYNTHETIC"))
        self.assertEqual(snapshot["completed_physical_targets"], 4)
        conditional = [result for result in results if result["method_id"] == "conditional_seasonal_upper"]
        self.assertEqual(len(conditional), 4)
        self.assertTrue(all(result["missing_state"] == "REFERENCE_NOT_ESTABLISHED_WEATHER_UNAVAILABLE" for result in conditional))

    def test_missing_yield_core_source_fails_honestly(self):
        with mock.patch.object(y1.y0, "source_inventory", return_value=self.source_inventory(include_yields=False)):
            with self.assertRaises(FileNotFoundError):
                y1.build_candidates(pathlib.Path("SYNTHETIC"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
