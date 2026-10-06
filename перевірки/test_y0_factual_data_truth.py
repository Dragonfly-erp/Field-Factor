# -*- coding: utf-8 -*-
"""Synthetic, non-private guards for Y0 factual-data semantics."""

from __future__ import annotations

import importlib.util
import pathlib
import unittest


_module_path = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
_spec = importlib.util.spec_from_file_location("y0_factual_data_truth", _module_path)
assert _spec and _spec.loader
y0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(y0)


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


if __name__ == "__main__":
    unittest.main(verbosity=2)
