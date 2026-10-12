# -*- coding: utf-8 -*-
"""Signed interval transport only. This does not validate a future model."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.core.напрями import гібрид_d1 as d1

def matrix(low, high, central):
    expert = {
        "signed_delta_y_t_ha": central,
        "signed_delta_y_low_t_ha": low,
        "signed_delta_y_high_t_ha": high,
        "forward_opportunity_signed_delta_y_t_ha": -central,
        "evidence_strength": "LOW",
        "model_id": "SYNTHETIC_TEST_ONLY",
    }
    return d1.дві_на_дві(
        {"local_match": {}, "transfer_match": {}},
        {"actual_yield_t_ha": 10.0},
        {"crop": "Кукурудза на зерно"},
        {"eligible": False, "state": "NO_PRICE_RECORD_FOR_THIS_CROP"},
        {}, {}, експертний=expert)

class SignedFutureBounds(unittest.TestCase):
    def check(self, low, high, central, expected):
        m = matrix(low, high, central)
        future = m["future"][d1.ЗОВНІШНІЙ]
        self.assertEqual((future["signed_low_t_ha"],
                          future["signed_high_t_ha"]), expected)
        self.assertEqual(future["signed_t_ha"], -central)
        self.assertIsNone(m["future"][d1.ВНУТРІШНІЙ]["signed_t_ha"])
        self.assertFalse(m["cells_are_summable"])

    def test_zero_endpoint_is_not_missing(self):
        self.check(-0.2, 0.0, -0.1, (0.0, 0.2))

    def test_computed_zero_interval_is_not_missing(self):
        self.check(0.0, 0.0, 0.0, (0.0, 0.0))

    def test_interval_crossing_zero_keeps_both_signs(self):
        self.check(-0.2, 0.1, -0.05, (-0.1, 0.2))

    def test_positive_past_interval_reverses_into_negative_bounds(self):
        # A transport invariant; not an assertion that current producer
        # creates such a diagnostic result.
        self.check(0.1, 0.3, 0.2, (-0.3, -0.1))

    def test_missing_endpoint_remains_missing(self):
        self.check(None, -0.1, -0.2, (0.1, None))

    def test_both_missing_remain_missing(self):
        self.check(None, None, -0.2, (None, None))

    def test_existing_negative_past_interval_is_unchanged(self):
        self.check(-0.21, -0.09, -0.15, (0.09, 0.21))

if __name__ == "__main__":
    unittest.main()
