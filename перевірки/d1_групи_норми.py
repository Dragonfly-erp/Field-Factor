# -*- coding: utf-8 -*-
"""Bounded numerical acceptance of D1 FIELD YIELD vs OTHER FIELD YIELDS.

These checks are deliberately separate from any Y4/P2/crop-price model.
Raw difference in t/ha is diagnostic, not a causal rate yield response.
"""
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.напрями import порівняння_норми as PN  # noqa: E402
from app.core.напрями import гібрид_d1 as D1  # noqa: E402


def source(rate, yield_t, i, *, hybrid="HX", station="WX-1",
           texture="SANDY LOAM", season=2025):
    return {
        "field": "TEST-PEER-%d" % i,
        "season": season,
        "yield_c_ha": yield_t * 10.0,
        "hybrid": hybrid,
        "rate_raw": "%s тис. шт/га" % rate,
        "texture": texture,
        "weather_point_id": station,
        "sowing_date": "2025-04-20",
    }


def context(rate=75, peers=None, genotype="HX"):
    return {
        "crop": "Кукурудза на зерно",
        "crop_group": "maize",
        "seeding_rate_record": {
            "value": rate,
            "unit_text": "%s тис. шт/га" % rate,
        },
        "recorded_hybrid": genotype,
        "weather_point_id": "WX-1",
        "soil_texture_class": "SANDY LOAM",
        "recorded_sowing_date": "2025-04-20",
        "peers": list(peers or ()),
    }


def compare(ctx, actual=6.0, season=2025, papers=()):
    return PN.порівняти(ctx, season, actual, D1._число_норми, papers)


class FieldVsPeerNumber(unittest.TestCase):

    def test_01_field_and_equal_rate_group_each_have_numeric_yield(self):
        c = context(peers=[
            source(75, 6.5, 1), source(75, 6.6, 2),
            source(77, 6.7, 3)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["target_actual_yield_t_ha"], 6.0)
        self.assertEqual(r["same_recorded_rate_peer_count"], 2)
        self.assertAlmostEqual(
            r["same_recorded_rate_peer_median_yield_t_ha"], 6.55, 6)
        self.assertEqual(r["recorded_rate_normalized"], 75000)
        self.assertEqual(r["same_crop_same_season_peer_count"], 3)
        self.assertFalse(r["uncorrected_peer_gap_is_a_seeding_rate_loss"])

    def test_02_actual_minus_group_yield_signed_and_precise(self):
        c = context(peers=[source(77, 7.0, 1), source(77, 7.2, 2)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["peer_group_used_count"], 2)
        self.assertEqual(r["peer_group_median_yield_t_ha"], 7.1)
        self.assertEqual(r["signed_deviation_vs_peer_group_t_ha"], -1.1)
        self.assertLess(r["percent_deviation_vs_peer_group"], 0)
        self.assertEqual(r["evidence_strength"], "LOW")
        self.assertFalse(r["causal_identification"])

    def test_03_lower_rate_bad_yield_higher_rate_good_signal_increase(self):
        c = context(rate=75, peers=[
            source(72, 5.0, 1), source(73, 5.1, 2),
            source(77, 7.0, 3), source(79, 7.2, 4)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["observed_rate_direction_to_investigate"],
                         "INVESTIGATE_INCREASE")
        self.assertEqual(r["higher_recorded_rate_peer_count"], 2)
        self.assertEqual(r["observed_better_rate_cohort_median"], 78000)
        self.assertAlmostEqual(
            r["observed_better_rate_cohort_gain_vs_this_field_t_ha"], 1.1)
        self.assertFalse(r["candidate_rate_is_a_prescription"])

    def test_04_high_rate_bad_yield_lower_rate_good_signal_decrease(self):
        c = context(rate=80, peers=[
            source(70, 7.2, 1), source(72, 7.0, 2),
            source(82, 5.5, 3), source(84, 5.6, 4)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["observed_rate_direction_to_investigate"],
                         "INVESTIGATE_DECREASE")
        self.assertEqual(r["observed_better_rate_cohort_median"], 71000)
        self.assertFalse(r["reported_difference_has_no_automatic_uah"] is False)

    def test_05_both_directions_better_no_false_prescription(self):
        c = context(rate=75, peers=[
            source(70, 7.0, 1),source(72, 7.1, 2),
            source(80, 7.2, 3),source(82, 7.3, 4)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["observed_rate_direction_to_investigate"],
                         "BOTH_RATE_SIDES_OUTPERFORM_FIELD_NO_SINGLE_DIRECTION")
        self.assertIsNone(r["observed_better_rate_cohort_median"])

    def test_06_another_genotype_downgrades_to_broad_observation(self):
        c = context(peers=[
            source(77, 7.0, 1,hybrid="OTHER",station="WX-2"),
            source(77, 7.2, 2,hybrid="OTHER",station="WX-2")])
        r = compare(c, actual=6.0)
        self.assertEqual(r["context_matched_peer_count"], 0)
        self.assertEqual(r["same_rate_unit_peer_count"], 2)
        self.assertEqual(r["peer_group_kind"],
                         "SAME_CROP_SEASON_RATE_UNIT_WITH_CONTEXT_CONFOUNDING")
        self.assertEqual(r["evidence_strength"], "LOW")

    def test_13_one_known_axis_is_partial_not_a_four_axis_match(self):
        """One matching weather point, three unknowns ≠ full peer match."""
        p = source(77, 7.0, 1)
        p["hybrid"] = None
        p["texture"] = None
        p["sowing_date"] = None
        r = compare(context(peers=[p]), actual=6.0)
        self.assertEqual(r["context_matched_peer_count"], 0)
        self.assertEqual(r["context_partially_matched_peer_count"], 1)
        self.assertEqual(r["peer_group_kind"],
                         "PARTIAL_RECORDED_CONTEXT_NO_KNOWN_CONFLICTS")
        self.assertEqual(r["peer_group_median_yield_t_ha"], 7.0)
        self.assertFalse(r["causal_identification"])

    def test_14_full_context_requires_all_four_observed_and_equal(self):
        r = compare(context(peers=[source(77, 7.0, 1)]), actual=6.0)
        self.assertEqual(r["context_matched_peer_count"], 1)
        self.assertEqual(r["context_partially_matched_peer_count"], 0)
        self.assertTrue(r["context_full_match_requires_all_four_recorded_axes"])
        self.assertEqual(
            r["peer_group_kind"],
            "MATCHED_RECORDED_GENOTYPE_WEATHER_POINT_SOIL_CLASS_SOWING")

    def test_07_missing_rate_keeps_actual_yield_and_crop_year_peers(self):
        c = context(peers=[source(77, 7.0, 1)])
        c["seeding_rate_record"] = {"value": None, "unit_text": None}
        r = compare(c, actual=6.0)
        self.assertIsNone(r["recorded_rate_normalized"])
        self.assertEqual(r["peer_group_median_yield_t_ha"], 7.0)
        self.assertEqual(r["observed_rate_direction_to_investigate"],
                         "NO_RATE_DIRECTION_ESTABLISHED")
        self.assertEqual(r["not_established_reason"],
                         "NO_COMPARABLE_RATE_UNIT_PEERS")

    def test_08_no_peers_retains_yield_and_no_fabricated_group_zero(self):
        r = compare(context(), actual=6.0)
        self.assertEqual(r["target_actual_yield_t_ha"], 6.0)
        self.assertIsNone(r["peer_group_median_yield_t_ha"])
        self.assertIsNone(r["signed_deviation_vs_peer_group_t_ha"])
        self.assertIsNone(r["observed_better_rate_cohort_gain_vs_this_field_t_ha"])
        self.assertEqual(r["not_established_reason"],
                         "NO_COMPARABLE_SAME_CROP_SEASON_YIELD_PEERS")

    def test_09_other_year_never_joins_same_season_comparison(self):
        c = context(peers=[source(75, 15.0, 1, season=2024)])
        r = compare(c, actual=6.0)
        self.assertEqual(r["same_crop_same_season_peer_count"], 0)
        self.assertIsNone(r["peer_group_median_yield_t_ha"])

    def test_10_unmeasured_experimental_population_is_not_seed_rate(self):
        rows = [{
            "crop_group":"maize", "subtype":"SEEDING_DENSITY",
            "evidence_id":"ev.test", "source":{"doi":"10.1234/test","year":2025},
            "mapping":{"source_population_treatments":[55000,65000,75000],
                       "source_population_unit":"ESTABLISHED_PLANTS_PER_HA",
                       "why_context_only":"stand is not sown seeds"}
        }]
        r=compare(context(),actual=6.0,papers=rows)
        x=r["fallback_research_experimental_populations"]
        self.assertEqual(len(x),1)
        self.assertEqual(x[0]["published_study_min"],55000)
        self.assertEqual(x[0]["published_study_max"],75000)
        self.assertFalse(x[0]["is_field_seeding_rate_recommendation"])
        self.assertFalse(x[0]["environment_match_qualified"])

    def test_11_boolean_and_unknown_yield_are_not_numeric(self):
        r=compare(context(peers=[source(75,8.0,1)]),actual=None)
        self.assertIsNone(r["target_actual_yield_t_ha"])
        self.assertIsNone(r["signed_deviation_vs_peer_group_t_ha"])
        self.assertEqual(r["not_established_reason"],"NO_RECORDED_ACTUAL_YIELD")

    def test_12_original_field_code_is_not_exposed(self):
        c=context(peers=[source(75,7,1)])
        r=compare(c,actual=6.0)
        self.assertNotIn("TEST-PEER",str(r))
        self.assertEqual(r["peer_group_used_count"],1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
