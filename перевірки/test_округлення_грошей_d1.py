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


class КоженБлокерНазваний(unittest.TestCase):
    """Усунення одного блокера не ховає другого.

    ЗНАЙДЕНО ВЛАСНИМ ПРОГОНОМ ПРИЙМАННЯ на справжніх даних: носій ціни
    лежав у спільній базі й не встановлював господарства, але верхній
    стан оцінювання говорив лише «немає недобору». Блокер ціни жив у
    `price_gate.state` і у верхній стан не потрапляв, тому читач, який
    усуне недобір, дізнався б про проблему з ціною лише наступним
    прогоном. Блокери незалежні, отже називаються всі одразу.
    """

    def ворота_без_власності(self):
        return {
            "eligible": False,
            "state": "PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED",
            "crop": "SYNTHETIC_CROP",
            "farm_ownership": "NOT_ESTABLISHED",
            "source_kind": "shared_database",
            "missing_fields": ["farm ownership of the price record"],
            "why": "the price record does not establish which farm it "
                   "belongs to",
            "owner_decision_required": "put the price table in the farm "
                                       "directory",
        }

    def test_без_недобору_І_без_власності_названі_ОБА(self):
        знак = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 0.0}
        r = MONEY.оцінити_орієнтовний_масштаб(знак,
                                               self.ворота_без_власності())
        стани = [б["state"] for б in r["all_named_blockers"]]
        self.assertIn("PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED", стани)
        self.assertEqual(len(стани), 2)
        self.assertTrue(r["every_blocker_is_named_not_only_the_first"])
        self.assertTrue(
            r["blockers_are_independent_removing_one_does_not_clear_another"])
        self.assertEqual(r["price_blocker_state"],
                         "PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED")
        self.assertTrue(r["owner_decision_required"])
        self.assertIsNone(r["indicative_gap_uah_per_ha"])

    def test_верхній_стан_лишається_ПЕРШИМ_блокером(self):
        """Поле `valuation_state` не змінило змісту: на нього спирається
        решта продукту, і переозначити його мовчки означало б зламати
        читачів заради зручності одного.
        """
        знак = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 0.0}
        r = MONEY.оцінити_орієнтовний_масштаб(знак,
                                               self.ворота_без_власності())
        self.assertEqual(r["valuation_state"],
                         r["all_named_blockers"][0]["state"])
        self.assertEqual(r["why"], r["all_named_blockers"][0]["why"])

    def test_перевищення_теж_не_ховає_блокера_ціни(self):
        знак = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 1.4}
        r = MONEY.оцінити_орієнтовний_масштаб(знак,
                                               self.ворота_без_власності())
        стани = [б["state"] for б in r["all_named_blockers"]]
        self.assertIn("PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED", стани)
        self.assertEqual(r["valuation_state"], стани[0])
        self.assertNotEqual(стани[0],
                            "PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED")

    def test_єдиний_блокер_НЕ_оголошується_незалежною_парою(self):
        знак = {"shortfall_t_ha": 0.0, "outperformance_t_ha": 0.0}
        ворота = dict(self.ворота_без_власності(), eligible=True,
                      price_uah_t="7000", state="VALUED")
        r = MONEY.оцінити_орієнтовний_масштаб(знак, ворота)
        self.assertEqual(len(r["all_named_blockers"]), 1)
        self.assertFalse(
            r["blockers_are_independent_removing_one_does_not_clear_another"])
        self.assertNotIn("price_blocker_state", r)

    def test_коли_все_на_місці_блокерів_немає_зовсім(self):
        знак = {"shortfall_t_ha": 1.2, "outperformance_t_ha": 0.0}
        ворота = dict(self.ворота_без_власності(), eligible=True,
                      price_uah_t="7000", state="VALUED",
                      price_class="MARKET_REFERENCE")
        r = MONEY.оцінити_орієнтовний_масштаб(знак, ворота)
        self.assertNotIn("all_named_blockers", r)
        self.assertEqual(r["indicative_gap_uah_per_ha"], "8400.00")


if __name__ == "__main__":
    unittest.main(verbosity=2)
