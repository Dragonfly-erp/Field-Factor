# -*- coding: utf-8 -*-
"""Independent future bounds must never be derived from the past penalty."""
import pathlib
import sys
import unittest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.core.напрями import гібрид_d1 as d1

def matrix(past_low=-0.21, past_high=-0.09, future_low=None,
           future_high=None, future_central=0.12):
    expert = {
        "signed_delta_y_t_ha": -0.15,
        "signed_delta_y_low_t_ha": past_low,
        "signed_delta_y_high_t_ha": past_high,
        "forward_opportunity_signed_delta_y_t_ha": future_central,
        "forward_signed_delta_y_low_t_ha": future_low,
        "forward_signed_delta_y_high_t_ha": future_high,
        "forward_numeric_state": "FUTURE_RESPONSE_SOURCE_QUALIFIED",
        "evidence_strength": "LOW",
        "model_id": "SYNTHETIC_TEST_ONLY",
    }
    return d1.дві_на_дві(
        {"local_match": {}, "transfer_match": {}},
        {"actual_yield_t_ha": 10.0},
        {"crop": "Кукурудза на зерно"},
        {"eligible": False, "state": "NO_PRICE_RECORD_FOR_THIS_CROP"},
        {}, {}, експертний=expert)

class IndependentFutureBounds(unittest.TestCase):
    def test_past_bounds_do_not_fill_missing_future_bounds(self):
        future = matrix()["future"][d1.ЗОВНІШНІЙ]
        self.assertEqual(future["signed_t_ha"], 0.12)
        self.assertIsNone(future["signed_low_t_ha"])
        self.assertIsNone(future["signed_high_t_ha"])

    def test_future_bounds_keep_own_signs_and_zero(self):
        future = matrix(future_low=-0.03, future_high=0.0)["future"][d1.ЗОВНІШНІЙ]
        self.assertEqual((future["signed_low_t_ha"],
                          future["signed_high_t_ha"]), (-0.03, 0.0))

    def test_future_bounds_are_not_reoriented_past_bounds(self):
        m = matrix(past_low=-0.21, past_high=-0.09,
                   future_low=0.02, future_high=0.18)
        future = m["future"][d1.ЗОВНІШНІЙ]
        past = m["past"][d1.ЗОВНІШНІЙ]
        self.assertEqual((future["signed_low_t_ha"],
                          future["signed_high_t_ha"]), (0.02, 0.18))
        self.assertEqual((past["signed_low_t_ha"],
                          past["signed_high_t_ha"]), (-0.21, -0.09))
        self.assertFalse(m["cells_are_summable"])

if __name__ == "__main__":
    unittest.main()
