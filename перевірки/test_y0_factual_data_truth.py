# -*- coding: utf-8 -*-
"""Synthetic, non-private guards for Y0 factual-data semantics."""

from __future__ import annotations

import importlib.util
import json
import os
import pathlib
import tempfile
import unittest


_module_path = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
_spec = importlib.util.spec_from_file_location("y0_factual_data_truth", _module_path)
assert _spec and _spec.loader
y0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(y0)
_СТАРИЙ_СЕЗОН = None


def setUpModule():
    # Синтетичні рядки нижче записано для поточного сезону 2026: з СЕЗ-2 поточний сезон не зашитий у Y0,
    # тож для відтворюваності він задається явно, як і для прогону на знімку даних.
    global _СТАРИЙ_СЕЗОН
    _СТАРИЙ_СЕЗОН = os.environ.get(y0.CURRENT_SEASON_ENV)
    os.environ[y0.CURRENT_SEASON_ENV] = "2026"


def tearDownModule():
    if _СТАРИЙ_СЕЗОН is None:
        os.environ.pop(y0.CURRENT_SEASON_ENV, None)
    else:
        os.environ[y0.CURRENT_SEASON_ENV] = _СТАРИЙ_СЕЗОН


def row(**changes):
    value = {
        "field_id": "SYNTHETIC_FIELD",
        "культура": "SYNTHETIC_CROP",
        "рік": 2025,
        "врожайність_ц_га": 30,
        "дата_збирання": "2025-09-01",
    }
    value.update(changes)
    return value


class FactualStatusTests(unittest.TestCase):
    def test_completed_historical_row(self):
        self.assertEqual(y0.factual_status(row())[0], "COMPLETED")

    def test_current_zero_is_not_documented_failure(self):
        self.assertEqual(y0.factual_status(row(рік=2026, врожайність_ц_га=0,
                                               дата_збирання=None))[0], "UNFINISHED")

    def test_current_null_placeholder_is_unfinished(self):
        self.assertEqual(y0.factual_status(row(рік=2026, врожайність_ц_га=None,
                                               дата_збирання=None))[0], "UNFINISHED")

    def test_documented_failure_requires_explicit_evidence(self):
        self.assertEqual(y0.factual_status(row(врожайність_ц_га=0,
                                               documented_failure=True))[0],
                         "DOCUMENTED_ZERO_OR_FAILURE")

    def test_zero_without_failure_evidence_stays_unknown(self):
        # The real source carries no failure flag, so a zero is never invented into one.
        self.assertEqual(y0.factual_status(row(врожайність_ц_га=0))[0], "UNKNOWN")

    def test_unfinished_row(self):
        status, warnings = y0.factual_status(row(рік=2026, врожайність_ц_га=0,
                                                  дата_збирання=None))
        self.assertEqual(status, "UNFINISHED")
        self.assertIn("current_season_zero_without_final_harvest_evidence", warnings)

    def test_malformed_row_unknown(self):
        self.assertEqual(y0.factual_status(row(field_id=None))[0], "UNKNOWN")

    def test_2026_completed_row_is_eligible_completed(self):
        self.assertEqual(y0.factual_status(row(рік=2026))[0], "COMPLETED")


class GrainAndJoinTests(unittest.TestCase):
    def test_duplicate_detected_without_aggregation(self):
        summary = y0.duplicate_summary([row(), row()])
        self.assertEqual(summary["exact_duplicate_rows"], 1)
        self.assertEqual(summary["resolution"], "NO_SILENT_AGGREGATION")

    def test_multiple_source_records_are_not_collapsed(self):
        summary = y0.duplicate_summary([row(), row(врожайність_ц_га=31)])
        self.assertEqual(summary["potential_duplicate_rows"], 1)

    def test_missing_price_is_not_a_physical_gate(self):
        self.assertEqual(y0.factual_status(row())[0], "COMPLETED")

    def test_operation_crop_mismatch_quarantines_join_not_yield(self):
        joins, conflicts = y0.join_summaries(
            [row()], [row()], [row(культура="OTHER_CROP")], [], [])
        self.assertEqual(joins["yield_to_operations"]["row_multiplication"], 0)
        self.assertEqual(len(conflicts), 1)

    def test_one_to_many_operation_join_fails(self):
        with self.assertRaises(ValueError):
            y0.join_summaries([row()], [row()], [row(), row(культура="OTHER")], [], [])

    def test_protection_many_to_one_does_not_expand_yield(self):
        joins, _ = y0.join_summaries(
            [row()], [row()], [], [], [row(event_id="a"), row(event_id="b")])
        self.assertEqual(joins["yield_to_protection"]["row_multiplication"], 0)


class OptionalSourceIntegrationTests(unittest.TestCase):
    def private_root(self, present=()):
        temp = tempfile.TemporaryDirectory()
        root = pathlib.Path(temp.name)

        def write(role, payload):
            relative = y0.SOURCES[role][0]
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")

        write("field_registry", [{"field_id": "SYNTHETIC_FIELD", "площа_га": 1.0}])
        write("yield_history", [row()])
        for role in present:
            write(role, [])
        return temp, root

    def test_missing_price_does_not_fail_factual_snapshot(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["sources"]["prices"]["state"], "MISSING")
        self.assertFalse(snapshot["coverage"]["price_is_physical_eligibility_gate"])

    def test_missing_optional_sources_keep_factual_rows_and_mark_unavailable(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["joins"]["yield_to_weather"]["source_state"], "MISSING")
        self.assertEqual(snapshot["joins"]["yield_to_weather"]["readiness"], "UNAVAILABLE")
        self.assertEqual(snapshot["joins"]["yield_to_operations"]["source_state"], "MISSING")
        self.assertEqual(snapshot["joins"]["yield_to_soil_context"]["source_state"], "MISSING")
        self.assertEqual(snapshot["joins"]["yield_to_protection"]["source_state"], "MISSING")

    def test_missing_weather_keeps_rows_but_weather_readiness_is_unavailable(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["coverage"]["y1_weather_linked_completed_rows"], 0)
        self.assertEqual(snapshot["joins"]["yield_to_weather"]["readiness"], "UNAVAILABLE")

    def test_missing_operations_keeps_rows_and_marks_operation_join_unavailable(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["joins"]["yield_to_operations"]["readiness"], "UNAVAILABLE")

    def test_missing_soil_keeps_rows_and_marks_soil_context_unavailable(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["joins"]["yield_to_soil_context"]["readiness"], "UNAVAILABLE")

    def test_missing_protection_keeps_rows_and_marks_linkage_unavailable(self):
        temp, root = self.private_root()
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["yield_status"]["total_accounted_rows"], 1)
        self.assertEqual(snapshot["joins"]["yield_to_protection"]["readiness"], "UNAVAILABLE")

    def test_present_source_with_zero_matches_is_not_missing(self):
        temp, root = self.private_root(present=("weather_season",))
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertEqual(snapshot["sources"]["weather_season"]["state"], "AVAILABLE")
        self.assertEqual(snapshot["joins"]["yield_to_weather"]["readiness"], "PRESENT_ZERO_MATCHES")

    def test_missing_core_yield_source_fails_honestly(self):
        temp = tempfile.TemporaryDirectory()
        root = pathlib.Path(temp.name)
        try:
            relative = y0.SOURCES["field_registry"][0]
            path = root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps([{"field_id": "SYNTHETIC_FIELD", "площа_га": 1.0}]), encoding="utf-8")
            with self.assertRaises(FileNotFoundError):
                y0.build_snapshot(root)
        finally:
            temp.cleanup()

    def test_soil_card_identity_is_not_product_field_population(self):
        temp, root = self.private_root(present=("soil_context",))
        with temp:
            snapshot, _ = y0.build_snapshot(root)
        self.assertIn("soil_source_identities", snapshot["coverage"])
        self.assertIn("deep_profile_product_fields", snapshot["coverage"])
        self.assertNotIn("soil_fields", snapshot["coverage"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
