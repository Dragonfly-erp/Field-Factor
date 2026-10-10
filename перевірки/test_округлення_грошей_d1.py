# -*- coding: utf-8 -*-
"""No invented money: declared HALF_UP to 0.01 UAH in all paths.

Only synthetically declared same-crop price and accepted-reference test
values. Does not change or write the canonical P2 ledger/price carrier.
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.core.напрями import гроші as MONEY  # noqa: E402


class RoundHalfUpAcceptance(unittest.TestCase):
    def gate(self, price="5"):
        return {
            "eligible": True, "price_uah_t": price,
            "state": "VALUED", "source": "SYNTHETIC_TEST",
            "as_of_date": "2026-10-10", "delivery_basis": "EXW",
            "vat_status": "SOURCE_STATES_VAT_EXCLUDED",
            "price_class": "MARKET_REFERENCE",
            "snapshot_version": "test-1", "crop": "SYNTHETIC_CROP"}

    def sign(self, amount=.001):
        return {
            "shortfall_t_ha": amount, "outperformance_t_ha": .0,
            "reference_class": "ACCEPTED_Y4_SNAPSHOT",
            "reference_money_eligible": True,
            "shortfall_money_ready": True}

    def test_canonical_gross_half_cent_rounds_up(self):
        r = MONEY.оцінити_недобір(self.sign(),self.gate())
        self.assertEqual(r["state"], "VALUED")
        self.assertEqual(r["gross_shortfall_value_uah_per_ha"], "0.01")

    def test_indicative_gap_half_cent_rounds_up(self):
        r = MONEY.оцінити_орієнтовний_масштаб(self.sign(),self.gate())
        self.assertEqual(r["valuation_state"], "VALUED")
        self.assertEqual(r["indicative_gap_uah_per_ha"], "0.01")
        self.assertFalse(r["summable_with_any_other_stream"])

    def test_directional_diagnostic_half_cent_rounds_up(self):
        inc = {
            "effect_t_ha": .001,
            "y4_reference_class": "ACCEPTED_Y4_SNAPSHOT",
            "y4_reference_money_eligible": True,
            "y4_shortfall_money_ready": True}
        r = MONEY.оцінити_діагностичний_внесок(inc,self.gate())
        self.assertEqual(r["valuation_state"], "VALUED")
        self.assertEqual(r["orientative_diagnostic_uah_per_ha"], "0.01")
        self.assertFalse(r["is_a_p2_booking"])

    def test_valid_source_model_future_half_cent_rounds_up(self):
        scenario = {
            "conditional_delta_y": .001,
            "horizon": "NEXT_COMPLETED_CROP_SEASON",
            "valuation_eligible": True}
        r = MONEY.оцінити_сценарій(scenario,self.gate())
        self.assertEqual(r["preplanning_state"], "VALUED")
        self.assertEqual(r["preplanning_gross_uah_per_ha"], "0.01")
        self.assertFalse(r["is_recovered_historical_shortfall"])

    def test_strict_half_cent_and_unattributed_ledger_reconcile(self):
        decomposition = {"strict_attributed_t_ha": .0005,
                         "strict_unattributed_t_ha": .0005}
        r = MONEY.оцінити_недобір(
            self.sign(),self.gate("10"),decomposition)
        self.assertEqual(r["gross_shortfall_value_uah_per_ha"], "0.01")
        self.assertEqual(r["strict_attributed_value_uah_per_ha"], "0.01")
        self.assertEqual(r["unattributed_value_uah_per_ha"], "0.00")
        self.assertTrue(r["ledger_identity_holds"])
        self.assertEqual(r["rounding_policy"]["mode"], "ROUND_HALF_UP")


if __name__ == "__main__":
    unittest.main(verbosity=2)
