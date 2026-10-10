# -*- coding: utf-8 -*-
"""P2 historical-physical SOURCE != accepted canonical P2 BOOKING.

Run without private farm data:
    python -X utf8 "перевірки/test_p2_screen03_acceptance.py"
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from app.core.напрями import екран_03 as E3  # noqa: E402


class P2AuthorityBoundary(unittest.TestCase):
    def sign(self, **kw):
        return dict({
            "reference_class": E3.ЕТАЛОН_ПРИЙНЯТИЙ,
            "reference_money_eligible": True,
            "shortfall_money_ready": True,
            "agrees_with_stored_shortfall": True,
            "y0_y4_factual_conflict": False,
        }, **kw)

    def source(self):
        return {
            "state": "AVAILABLE",
            "physical_shortfall_t_ha": 1.0,
            "strict_attributed_t_ha": .4,
            "strict_unattributed_t_ha": .6,
            "strict_plus_unattributed_equals_shortfall": True,
            "diagnostic_contribution_to_yield_gap_t_ha": .7,
        }

    def direction(self):
        return [{
            "direction_key": "water",
            "strict_historical_attributions": [{
                "cause_id": "cause.water_stress",
                "effect_claim_id": "water-example",
                "booked_physical_loss_t_ha": .4,
                "owner": "P2 strict money-eligible physical booking"}],
            "negative_evidence": [{
                "what": "modelled water pressure",
                "strict_booked_t_ha": .4}],
            "quantities": {"strict_attributed_loss": {
                "value": .4, "status": "COMPUTED",
                "evidence_level": "C_STRICT_HISTORICAL_ATTRIBUTION"}},
            "component_assessments": {
                "historical_water_loss_booked_t_ha": .4}
        }]

    def test_accepted_y4_and_exact_p2_identity_can_keep_strict_claim(self):
        a,d=E3._неприйнятий_p2_не_є_суворою_бронею(
            self.sign(),self.source(),self.direction())
        self.assertEqual(a["state"], "AVAILABLE")
        self.assertTrue(a["accepted_p2_strict_booking_for_this_y0_y4"])
        self.assertEqual(a["strict_attributed_t_ha"], .4)
        self.assertEqual(d[0]["strict_historical_attributions"][0]
                         ["booked_physical_loss_t_ha"], .4)

    def assert_provisional(self,sign):
        a,d=E3._неприйнятий_p2_не_є_суворою_бронею(
            sign,self.source(),self.direction())
        self.assertEqual(a["state"], "P2_SOURCE_PROVISIONAL_NOT_CANONICAL")
        self.assertFalse(a["accepted_p2_strict_booking_for_this_y0_y4"])
        self.assertIsNone(a["strict_attributed_t_ha"])
        self.assertIsNone(a["strict_unattributed_t_ha"])
        self.assertIsNone(a["strict_plus_unattributed_equals_shortfall"])
        self.assertEqual(a["source_p2_unverified_physical"]
                         ["reported_attributed_t_ha"],.4)
        self.assertEqual(a["diagnostic_contribution_to_yield_gap_t_ha"],.7)
        self.assertEqual(d[0]["strict_historical_attributions"], [])
        self.assertEqual(d[0]["unverified_p2_source_qualifiers"][0]
                         ["reported_source_booking_t_ha"],.4)
        self.assertNotIn("strict_booked_t_ha",d[0]["negative_evidence"][0])
        self.assertEqual(d[0]["quantities"]["strict_attributed_loss"]
                         ["status"],"BLOCKED_WITH_REASON")
        self.assertIsNone(d[0]["quantities"]["strict_attributed_loss"]
                          ["value"])
        self.assertNotIn("historical_water_loss_booked_t_ha",
                         d[0]["component_assessments"])
        return a

    def test_unverified_replay_cannot_emit_strict_physical_booking(self):
        self.assert_provisional(self.sign(
            reference_class="ACCEPTED_Y4_NOT_VERIFIED"))

    def test_explicit_provisional_source_cannot_emit_strict_booking(self):
        self.assert_provisional(self.sign(
            reference_class="PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"))

    def test_y0_y4_factual_conflict_closes_p2_physical(self):
        self.assert_provisional(self.sign(
            reference_class="Y0_Y4_FACTUAL_CONFLICT",
            y0_y4_factual_conflict=True))

    def test_stored_shortfall_conflict_closes_p2_physical(self):
        self.assert_provisional(self.sign(
            reference_class="Y4_STORED_SHORTFALL_CONFLICT",
            agrees_with_stored_shortfall=False))

    def test_diagnostic_only_y4_cannot_emit_strict_booking(self):
        self.assert_provisional(self.sign(
            reference_money_eligible=False))

    def test_p2_failed_identity_cannot_emit_strict_booking(self):
        raw=self.source()
        raw["strict_plus_unattributed_equals_shortfall"]=False
        a,d=E3._неприйнятий_p2_не_є_суворою_бронею(
            self.sign(),raw,self.direction())
        self.assertFalse(a["accepted_p2_strict_booking_for_this_y0_y4"])
        self.assertEqual(a["state"],"P2_SOURCE_PROVISIONAL_NOT_CANONICAL")
        self.assertFalse(d[0]["strict_historical_attributions"])

    def test_absent_p2_does_not_invent_both_attribution_and_booking(self):
        a,d=E3._неприйнятий_p2_не_є_суворою_бронею(
            self.sign(),{"state":"NO_P2_ATTRIBUTION_FOR_THIS_TARGET"},[])
        self.assertEqual(a["state"],"NO_P2_ATTRIBUTION_FOR_THIS_TARGET")
        self.assertEqual(d,[])


if __name__=="__main__":
    unittest.main(verbosity=2)
