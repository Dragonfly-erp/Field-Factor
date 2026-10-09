# -*- coding: utf-8 -*-
"""Synthetic behavioral checks of the two-gap/evidence adapter (no farm data)."""
import importlib.util
import pathlib
import json
import unittest
from decimal import Decimal

FILE = (pathlib.Path(__file__).resolve().parents[1] / "app" / "core" /
        "напрями" / "порівняння_розривів.py")
spec = importlib.util.spec_from_file_location("ff_two_gap_test", FILE)
FF = importlib.util.module_from_spec(spec)
spec.loader.exec_module(FF)


def price_effect(physical, gate, money_type, what, cap=None):
    assert money_type == "HISTORICAL_DIAGNOSTIC_TRANSFERRED"
    assert cap is None  # Y4 must never constrain the separate challenger
    if not gate.get("eligible"):
        return {"state": "PRICE_UNKNOWN", "gross_value_uah_per_ha": None}
    return {"state": "VALUED", "gross_value_uah_per_ha": str(
        (Decimal(str(physical)) * Decimal(str(gate["price_uah_t"]))).quantize(
            Decimal("0.01")))}


Y4 = {"state": "BELOW_REFERENCE", "actual_yield_t_ha": 7,
      "reference_t_ha": 9, "shortfall_t_ha": 2,
      "signed_deviation_t_ha": -2, "outperformance_t_ha": 0,
      "reference_method_version": "Y4/1.1", "reference_status": "REFERENCE_ESTABLISHED"}
P2 = {"strict_attributed_t_ha": 0.3, "strict_unattributed_t_ha": 1.7}
PRICE = {"eligible": True, "price_uah_t": "8000"}


def all_dirs(effects=None, with_money=True):
    data = [{"direction_key": key, "effect_estimates": [],
             "conditional_scenarios": [], "monetary_headline": {"by_money_type": {}}}
            for key in FF.DIRECTIONS]
    by_key = {d["direction_key"]: d for d in data}
    for key, es in (effects or {}).items():
        by_key[key]["effect_estimates"] = es
    if with_money:
        by_key["water"]["monetary_headline"]["by_money_type"] = {
            "STRICT_HISTORICAL_ATTRIBUTION": {
                "uah_per_ha": "-2400.00", "physical_t_ha": "0.3",
                "state": "VALUED"},
            "HISTORICAL_DIAGNOSTIC_TRANSFERRED": {
                "uah_per_ha": "-8000.00", "physical_t_ha": "1.0",
                "state": "VALUED"}}
        by_key["water"]["evidence_strength"] = "LOW"
        by_key["water"]["evidence_origin"] = "DERIVED_CALCULATION"
    return data


def source_signals():
    return {
        "water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                   "raw_modelled_water_pressure_t_ha": 1.0,
                   "diagnostic_contribution_to_yield_gap_t_ha": 0.2,
                   "result_status": "DIAGNOSTIC_ONLY"}],
        "nutrition": [{"cause_id": "state.soil_nutrient_supply", "unit": "t/ha",
                       "diagnostic_loss_t_ha": 0.4, "is_strictly_attributed": False}],
        "liming": [{"cause_id": "cause.soil_acidity_constraint", "unit": "t/ha",
                    "diagnostic_loss_t_ha": 0.8,
                    "is_strictly_attributed": False}],
    }


class TwoGaps(unittest.TestCase):
    def test_canonical_y4_and_p2_unchanged_and_model_does_not_use_y4_shortfall(self):
        signs = dict(Y4)
        dirs = all_dirs(source_signals())
        out = FF.compare(signs, P2, dirs, PRICE, price_effect)
        self.assertEqual(out["canonical_y4"]["shortfall_t_ha"], "2")
        self.assertTrue(out["strict_p2"]["reconciles_with_y4"])
        # The reconciled estimate is the REFERENCE-INDEPENDENT one: the
        # water magnitude comes from the same local peer frontier as Y4, so
        # it cannot give an independent reading of the same gap. Only soil
        # chemistry survives, at its own 0.8 t/ha.
        f = out["factor_challenger"]
        self.assertEqual(f["selected_approach"], FF.ПІДХІД_НЕЗАЛЕЖНИЙ)
        self.assertEqual(f["physical_t_ha"], "0.8")
        self.assertEqual(f["gross_uah_per_ha"], "6400.00")
        self.assertEqual(f["sensitivity_t_ha"]["low"], "0.8")
        self.assertEqual(f["sensitivity_t_ha"]["high"], "0.8")
        self.assertTrue(f["no_overlap_high_is_not_a_statistically_calibrated_bound"])
        self.assertFalse(f["band_is_a_statistically_calibrated_bound"])
        self.assertEqual(out["reconciliation"]["y4_minus_factor_orientation_t_ha"], "1.2")
        self.assertFalse(out["factor_challenger"]["uses_y4_shortfall_as_arithmetic_input"])
        self.assertFalse(out["factor_challenger"]["comparison_is_a_complete_independent_second_yield_gap"])
        self.assertEqual(signs, Y4)

    def test_y4_money_reused_from_single_historical_authority(self):
        existing = {"gross_shortfall_value_uah_per_ha": "16000.00", "state": "VALUED"}
        out = FF.compare(Y4, P2, all_dirs(source_signals()), PRICE, price_effect,
                         historical_valuation=existing)
        self.assertEqual(out["canonical_y4"]["gross_shortfall_uah_per_ha"], "16000.00")
        self.assertEqual(out["reconciliation"]["y4_minus_factor_orientation_uah_per_ha"], "9600.00")
        self.assertTrue(out["canonical_y4"]["historical_money_reused_not_revalued"])
        self.assertEqual(existing["gross_shortfall_value_uah_per_ha"], "16000.00")

    def test_soil_chemistry_overlaps_and_dominant_vs_sum_not_additive(self):
        x = FF.compare(Y4, P2, all_dirs(source_signals()), PRICE, price_effect)
        f = x["factor_challenger"]
        # Nutrition and liming share one `soil_chemistry` group: two petals,
        # ONE mechanism claim. The fuller approach therefore still has two
        # groups and not three, and the legacy poles keep their old values
        # under their real names.
        усі = f["approaches"][FF.ПІДХІД_УСІ]
        self.assertEqual(len(усі["groups"]), 2)
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_LIEBIG], "1")
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_АДДИТИВНИЙ], "1.8")
        self.assertTrue(x["no_independent_gross_sum_across_directions"])
        self.assertEqual(f["direction_coverage_count"], 3)
        self.assertEqual(f["mechanism_group_keys"], ["soil_chemistry"])

    def test_duplicated_effect_cross_direction_is_not_two_losses(self):
        effects = source_signals()
        effects["tillage"] = [dict(effects["water"][0])]
        x = FF.compare(Y4, P2, all_dirs(effects), PRICE, price_effect)
        усі = x["factor_challenger"]["approaches"][FF.ПІДХІД_УСІ]
        self.assertEqual(len(усі["groups"]), 2)
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_LIEBIG], "1")
        # The repeated water claim does not become a second mechanism.
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "0.8")

    def test_factor_orientation_can_exceed_y4_and_is_not_clipped(self):
        effects = source_signals()
        effects["water"][0]["raw_modelled_water_pressure_t_ha"] = 3.5
        x = FF.compare(Y4, P2, all_dirs(effects), PRICE, price_effect)
        усі = x["factor_challenger"]["approaches"][FF.ПІДХІД_УСІ]
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_LIEBIG], "3.5")
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_АДДИТИВНИЙ], "4.3")
        # Nothing is clipped to the Y4 envelope in either approach.
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "0.8")
        self.assertEqual(x["reconciliation"]["y4_minus_factor_orientation_t_ha"], "1.2")
        self.assertTrue(x["reconciliation"]["do_not_force_equal"])

    def test_price_absence_does_not_destroy_physical_model(self):
        x = FF.compare(Y4, P2, all_dirs(source_signals()),
                       {"eligible": False}, price_effect)
        self.assertEqual(x["factor_challenger"]["physical_t_ha"], "0.8")
        self.assertIsNone(x["factor_challenger"]["gross_uah_per_ha"])
        self.assertEqual(x["factor_challenger"]["gross_state"], "PRICE_UNKNOWN")

    def test_no_model_is_unknown_not_zero(self):
        out = FF.compare(Y4, P2, all_dirs({}), PRICE, price_effect)
        self.assertIsNone(out["factor_challenger"]["physical_t_ha"])
        self.assertEqual(out["factor_challenger"]["state"], "NOT_CALCULATED")

    def test_outperformance_y4_not_negative_loss(self):
        signs = dict(Y4, actual_yield_t_ha=10, reference_t_ha=9,
                     signed_deviation_t_ha=1, shortfall_t_ha=0,
                     outperformance_t_ha=1, state="ABOVE_REFERENCE")
        out = FF.compare(signs, {"strict_attributed_t_ha": 0,
                                 "strict_unattributed_t_ha": 0},
                         all_dirs(source_signals()), PRICE, price_effect)
        self.assertEqual(out["canonical_y4"]["outperformance_t_ha"], "1")
        self.assertEqual(out["canonical_y4"]["shortfall_t_ha"], "0")
        self.assertEqual(out["factor_challenger"]["physical_t_ha"], "0.8")
        self.assertNotEqual(out["reconciliation"]["y4_minus_factor_orientation_t_ha"], "0")

    def test_bad_p2_identity_is_reported_never_repaired(self):
        out = FF.compare(Y4, {"strict_attributed_t_ha": 0.3,
                              "strict_unattributed_t_ha": 1.5},
                         all_dirs({}), PRICE, price_effect)
        self.assertFalse(out["strict_p2"]["reconciles_with_y4"])

    def test_unknown_nan_boolean_physical_not_accepted(self):
        effects = {"water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                              "raw_modelled_water_pressure_t_ha": float("nan")}]}
        for bad in (float("nan"), float("inf"), -1, True):
            effects["water"][0]["raw_modelled_water_pressure_t_ha"] = bad
            self.assertEqual(FF.compare(Y4,P2,all_dirs(effects),PRICE,price_effect)
                             ["factor_challenger"]["state"], "NOT_CALCULATED")

    def test_reject_unknown_duplicate_or_missing_direction(self):
        for bad in (all_dirs({})[:-1], all_dirs({})+[all_dirs({})[0]]):
            with self.assertRaises(ValueError):
                FF.compare(Y4, P2, bad, PRICE, price_effect)


class TwoEvidenceLevels(unittest.TestCase):
    def test_four_cells_preserved_strict_not_high_because_booked(self):
        data = all_dirs({})
        m = FF.direction_matrix(next(d for d in data if d["direction_key"]=="water"))
        self.assertEqual(m["strict_p2_separate_from_confidence_tiers"]["gross_uah_per_ha"], "-2400.00")
        self.assertTrue(m["strict_p2_separate_from_confidence_tiers"]["is_strict_p2_booking"])
        self.assertEqual(m["historical"][FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(m["historical"][FF.EXPLORATORY]["gross_uah_per_ha"], "-8000.00")
        self.assertTrue(m["different_tiers_never_sum"])
        self.assertEqual(m["opportunity"][FF.LOCAL]["state"], "NOT_ESTABLISHED")

    def test_strict_booking_entering_local_tier_requires_real_provenance(self):
        direction = next(d for d in all_dirs({}) if d["direction_key"] == "water")
        strict = direction["monetary_headline"]["by_money_type"]["STRICT_HISTORICAL_ATTRIBUTION"]
        strict["effect_evidence_class"] = "LOCAL_IDENTIFIED"
        strict["evidence_strength"] = "HIGH"
        mat = FF.direction_matrix(direction)
        self.assertEqual(mat["historical"][FF.LOCAL]["gross_uah_per_ha"], "-2400.00")
        self.assertTrue(mat["strict_p2_separate_from_confidence_tiers"]["is_strict_p2_booking"])

    def test_local_association_never_high_and_two_scenarios_not_summed(self):
        direction=all_dirs({})[0]
        direction["conditional_scenarios"] = [
            {"conditional_delta_y": 0.2, "preplanning_gross_uah_per_ha": "1600",
             "action_id": "action.select_hybrid", "effect_evidence_class":"ASSOCIATION_ONLY",
             "origin_type": "LOCAL_ASSOCIATION", "evidence_strength":"LOW", "response_model":"SYN"},
            {"conditional_delta_y": 0.4, "preplanning_gross_uah_per_ha": "3200",
             "action_id": "action.select_hybrid", "effect_evidence_class":"TRANSFERRED_EXTERNAL",
             "origin_type": "TRANSFERRED_BENCHMARK", "response_model":"SYN2"},
        ]
        m=FF.direction_matrix(direction)
        self.assertEqual(m["opportunity"][FF.LOCAL]["state"],"NOT_ESTABLISHED")
        self.assertEqual(m["opportunity"][FF.EXPLORATORY]["candidate_count"],2)
        self.assertEqual(m["opportunity"][FF.EXPLORATORY]["gross_uah_per_ha"],"1600.00")

    def test_locally_identified_action_needs_separate_action_evidence(self):
        direction=all_dirs({})[0]
        scenario={"conditional_delta_y":0.4, "preplanning_gross_uah_per_ha":"3200",
                  "effect_evidence_class":"LOCAL_IDENTIFIED", "evidence_strength":"HIGH"}
        direction["conditional_scenarios"]=[scenario]
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.LOCAL]["state"],"NOT_ESTABLISHED")
        scenario["action_evidence_class"]="LOCALLY_VALIDATED"
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.LOCAL]["gross_uah_per_ha"],"3200.00")

    def test_false_nan_future_money_excluded(self):
        direction=all_dirs({})[0]
        direction["conditional_scenarios"]=[{"conditional_delta_y":None,
                                             "preplanning_gross_uah_per_ha":"NaN"}]
        self.assertEqual(FF.direction_matrix(direction)["opportunity"][FF.EXPLORATORY]["state"],"NOT_ESTABLISHED")


# ── B · HOW SEVERAL MECHANISMS COMPOSE · THE REAL YG2 QUESTION ─────────
#
# These replace the old two-number placeholder with the behaviour the
# composition family must show: the three classical poles under their own
# names, an UNVALIDATED ET-deficit proxy between them, and an exploratory central
# estimate that moves with the season instead of being a pole.

def water_window(phase_ratio, season_ratio, days=44):
    """The water authority's own observation, as the adapter reads it."""
    return [{"what": "critical-phase water exposure of this field-season",
             "critical_phase_start": "2026-05-26",
             "critical_phase_end": "2026-07-08",
             "critical_phase_days": days,
             "critical_phase_eta_etc": phase_ratio,
             "whole_season_eta_etc": season_ratio,
             "phase_evidence": "PHASE_FROM_RECORDED_SOWING_DATE",
             "origin_type": "DERIVED_CALCULATION"}]


def two_independent(water=0.6, chemistry=0.8, phase=0.7, season=0.8):
    """Two REFERENCE-INDEPENDENT mechanism groups plus a measured window."""
    data = all_dirs({
        "water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                   "reference_independent_water_loss_t_ha": water,
                   "method": "FAO_33_SEASONAL_WATER_PRODUCTION_FUNCTION",
                   "source": "Doorenbos & Kassam 1979, FAO 33",
                   "counterfactual": "WATER_UNLIMITED_POTENTIAL_YIELD",
                   "is_addressable_by_management": False,
                   "ky_provenance_class": "FAO_33_TABLE_1_DIRECT_ROW",
                   "shares_the_reference_frontier_with_y4": False}],
        "nutrition": [{"cause_id": "state.soil_nutrient_supply",
                       "unit": "t/ha", "diagnostic_loss_t_ha": chemistry,
                       "is_money_eligible": False,
                       "is_strictly_attributed": False}],
    }, with_money=False)
    by_key = {d["direction_key"]: d for d in data}
    by_key["water"]["observations"] = water_window(phase, season)
    return data


class СкладанняМеханізмів(unittest.TestCase):

    def орієнтація(self, **kw):
        out = FF.compare(Y4, P2, two_independent(**kw), PRICE, price_effect)
        return out["factor_challenger"]

    def test_три_полюси_названі_й_упорядковані(self):
        """Liebig ≤ additive ≤ multiplicative, завжди і на всіх даних."""
        f = self.орієнтація()
        c = f["compositions_t_ha"]
        л = Decimal(c[FF.СКЛАД_LIEBIG])
        а = Decimal(c[FF.СКЛАД_АДДИТИВНИЙ])
        м = Decimal(c[FF.СКЛАД_МУЛЬТИПЛІКАТИВНИЙ])
        self.assertEqual(л, Decimal("0.8"))       # max(0.6, 0.8)
        self.assertEqual(а, Decimal("1.4"))       # 0.6 + 0.8
        self.assertLessEqual(л, а)
        self.assertLessEqual(а, м)
        self.assertTrue(f["composition_ordering_holds"])
        for ключ in FF.СКЛАДИ:
            self.assertIn(ключ, f["composition_sources"])

    def test_мультиплікативний_це_точна_формула_кропмоделі(self):
        """A = Y·Π((Y+eᵢ)/Y); для Y=7, e=0,6 і 0,8 це рівно 0,468571…"""
        f = self.орієнтація()
        # (7+0.6)(7+0.8)/7 − 7 = 7.6·7.8/7 − 7 = 8.468571… − 7
        очікуване = (Decimal("7.6") * Decimal("7.8") / Decimal("7")
                     - Decimal("7"))
        отримане = Decimal(
            f["compositions_t_ha"][FF.СКЛАД_МУЛЬТИПЛІКАТИВНИЙ])
        self.assertAlmostEqual(float(отримане), float(очікуване), places=5)

    def test_центр_лежить_усередині_смуги_а_не_на_полюсі(self):
        f = self.орієнтація()
        низ = Decimal(f["sensitivity_t_ha"]["low"])
        центр = Decimal(f["physical_t_ha"])
        верх = Decimal(f["sensitivity_t_ha"]["high"])
        self.assertEqual(f["selected_composition"], FF.СКЛАД_СПІВОБМЕЖЕННЯ)
        self.assertLess(низ, центр)
        self.assertLess(центр, верх)
        self.assertFalse(f["band_is_a_statistically_calibrated_bound"])
        self.assertFalse(f["interaction_calibrated"])
        self.assertEqual(f["interaction_model_kind"],
                         "ORIGINAL_EXPLORATORY_HEURISTIC")

    def test_вага_співпадіння_виведена_з_цього_сезону(self):
        """φ = сезонний дефіцит / фазний дефіцит, з проби цього поля."""
        f = self.орієнтація(phase=0.6, season=0.8)
        в = f["coincidence_weight"]
        self.assertEqual(в["state"], "DERIVED_FROM_THIS_FIELD_SEASON")
        # (1−0,8)/(1−0,6) = 0,2/0,4 = 0,5
        self.assertEqual(в["phi"], "0.5")
        self.assertFalse(в["is_a_tuned_constant"])
        self.assertFalse(в["is_a_fitted_interaction_coefficient"])
        self.assertTrue(в["varies_by_field_crop_and_season"])
        self.assertEqual(в["provenance"]["phase_evidence"],
                         "PHASE_FROM_RECORDED_SOWING_DATE")

    def test_φ_не_визначає_фактичну_тривалість_перекриття(self):
        """Два агреговані ET-відношення НЕ є доказом стресових днів."""
        ф = self.орієнтація(phase=0.6, season=0.8)
        в = ф["coincidence_weight"]
        self.assertEqual(в["phi"], "0.5")
        self.assertFalse(в["is_a_measured_stress_overlap"])
        self.assertFalse(в["is_a_duration_or_persistence_share"])
        self.assertEqual(в["interaction_interpretation"],
                         "ORIGINAL_UNVALIDATED_PROXY")
        self.assertIn("cannot establish stress duration", в["meaning"])
        self.assertFalse(ф["coincidence_weight_is_observed_overlap"])
        self.assertTrue(ф["coincidence_weight_is_unvalidated_proxy"])
        self.assertFalse(ф["main_yield_gap_estimate_is_calibrated"])

    def test_мультиплікативний_полюс_це_гіпотеза_не_опублікований_AquaCrop(self):
        ф = self.орієнтація()
        дж = ф["composition_sources"][FF.СКЛАД_МУЛЬТИПЛІКАТИВНИЙ]
        self.assertIn("ORIGINAL EXPLORATORY", дж)
        self.assertIn("NOT an implementation", дж)
        self.assertIn("no calibrated physiological yield ceiling", дж)
        # Алгебра формально правильна, але може давати фізично
        # неправдоподібний контрфакт: з 1 т/га -> 27 т/га.
        верх = FF._склад_мультиплікативний(
            Decimal("1"), [Decimal("2"), Decimal("2"), Decimal("2")])
        self.assertEqual(верх, Decimal("26"))
        обраний = ф["approaches"][ф["selected_approach"]]
        self.assertIn("UNVALIDATED", обраний["band_meaning"])

    def test_більше_співпадіння_дає_менший_розрив(self):
        """ПОВЕДІНКА: що довше стреси збігались, то ближче до Liebig."""
        мало = Decimal(self.орієнтація(
            phase=0.5, season=0.95)["physical_t_ha"])
        багато = Decimal(self.орієнтація(
            phase=0.5, season=0.55)["physical_t_ha"])
        self.assertLess(багато, мало)

    def test_повне_співпадіння_це_рівно_liebig(self):
        f = self.орієнтація(phase=0.6, season=0.6)
        self.assertEqual(f["coincidence_weight"]["phi"], "1")
        self.assertEqual(f["physical_t_ha"],
                         f["compositions_t_ha"][FF.СКЛАД_LIEBIG])

    def test_без_вікна_інтерполяція_не_вдає_що_спрацювала(self):
        дані = two_independent()
        for d in дані:
            if d["direction_key"] == "water":
                d["observations"] = []
        f = FF.compare(Y4, P2, дані, PRICE, price_effect)["factor_challenger"]
        self.assertEqual(f["coincidence_weight"]["state"], "NOT_AVAILABLE")
        self.assertIsNone(
            f["compositions_t_ha"][FF.СКЛАД_СПІВОБМЕЖЕННЯ])
        self.assertEqual(f["selected_composition"], FF.СКЛАД_LIEBIG)
        self.assertIn("no aggregate ET-deficit proxy",
                      f["selected_composition_why"])

    def test_один_механізм_не_отримує_припущення_взаємодії(self):
        дані = two_independent()
        for d in дані:
            if d["direction_key"] == "nutrition":
                d["effect_estimates"] = []
        f = FF.compare(Y4, P2, дані, PRICE, price_effect)["factor_challenger"]
        self.assertEqual(f["mechanism_groups"], 1)
        c = f["compositions_t_ha"]
        self.assertEqual(c[FF.СКЛАД_LIEBIG], c[FF.СКЛАД_АДДИТИВНИЙ])
        self.assertEqual(c[FF.СКЛАД_LIEBIG],
                         c[FF.СКЛАД_МУЛЬТИПЛІКАТИВНИЙ])
        self.assertIn("single supported mechanism",
                      f["selected_composition_why"])

    def test_нуль_механізмів_це_невідомо_а_не_нуль(self):
        f = FF.compare(Y4, P2, all_dirs({}), PRICE,
                       price_effect)["factor_challenger"]
        self.assertEqual(f["state"], "NOT_CALCULATED")
        self.assertIsNone(f["physical_t_ha"])
        self.assertTrue(f["uncovered_directions_are_not_zero"])


# ── C · ДВА ПІДХОДИ · АБЛЯЦІЯ ПРОТИ ВПЛИВУ PEER-МЕЖІ Y4 ───────────────

class ДваПідходиІНезалежність(unittest.TestCase):

    def обидва(self):
        """Один механізм, виміряний ДВІЧІ: peer-різницею і моделлю поля."""
        дані = two_independent(water=0.6, chemistry=0.8)
        by = {d["direction_key"]: d for d in дані}
        by["water"]["effect_estimates"][0][
            "raw_modelled_water_pressure_t_ha"] = 1.5
        by["water"]["effect_estimates"][0][
            "shares_the_reference_frontier_with_y4"] = True
        return FF.compare(Y4, P2, дані, PRICE,
                          price_effect)["factor_challenger"]

    def test_повніший_підхід_бере_peer_різницеву_величину(self):
        усі = self.обидва()["approaches"][FF.ПІДХІД_УСІ]
        self.assertEqual(усі["compositions_t_ha"][FF.СКЛАД_LIEBIG], "1.5")
        self.assertTrue(усі["uses_a_reference_dependent_mechanism"])
        self.assertEqual(усі["reference_dependent_groups"],
                         ["cause.water_stress"])

    def test_незалежний_підхід_бере_модель_самого_поля(self):
        незал = self.обидва()["approaches"][FF.ПІДХІД_НЕЗАЛЕЖНИЙ]
        self.assertFalse(незал["uses_a_reference_dependent_mechanism"])
        self.assertEqual(незал["mechanism_groups"], 2)
        self.assertEqual(незал["compositions_t_ha"][FF.СКЛАД_LIEBIG], "0.8")

    def test_проти_Y4_зводиться_саме_незалежний_підхід(self):
        f = self.обидва()
        self.assertEqual(f["selected_approach"], FF.ПІДХІД_НЕЗАЛЕЖНИЙ)
        self.assertTrue(f["independence_diagnostic"][
            "selected_estimate_is_reference_independent"])
        self.assertIn("peer frontier", f["selected_approach_why"])

    def test_різниця_підходів_це_оголошена_заплутаність(self):
        д = self.обидва()["independence_diagnostic"]
        self.assertIsNotNone(д["all_mechanisms_t_ha"])
        self.assertIsNotNone(д["reference_independent_t_ha"])
        self.assertIsNotNone(д["difference_t_ha"])
        self.assertEqual(д["reference_dependent_groups_dropped"],
                         ["cause.water_stress"])

    def test_дві_метрики_одного_механізму_не_складаються(self):
        """ПОВЕДІНКА: один механізм дає одну претензію на підхід."""
        for підхід in self.обидва()["approaches"].values():
            self.assertLessEqual(підхід["mechanism_groups"], 2)
            ключі = [g["group"] for g in підхід["groups"]]
            self.assertEqual(len(ключі), len(set(ключі)))

    def test_коли_незалежного_механізму_немає_це_сказано(self):
        дані = all_dirs({
            "water": [{"cause_id": "cause.water_stress", "unit": "t/ha",
                       "raw_modelled_water_pressure_t_ha": 1.5,
                       "shares_the_reference_frontier_with_y4": True}]},
            with_money=False)
        f = FF.compare(Y4, P2, дані, PRICE, price_effect)["factor_challenger"]
        self.assertEqual(f["selected_approach"], FF.ПІДХІД_УСІ)
        self.assertFalse(f["independence_diagnostic"][
            "selected_estimate_is_reference_independent"])
        self.assertIn("NOT independent", f["selected_approach_why"])


# ── D · ПРОТИ ЧОГО МІРЯНО · ПОТЕНЦІЙНИЙ РОЗРИВ ≠ АДРЕСОВАНА СУМА ──────

class КонтрфактІКерованість(unittest.TestCase):

    def test_складений_розрив_оголошений_потенційним(self):
        f = FF.compare(Y4, P2, two_independent(), PRICE,
                       price_effect)["factor_challenger"]
        self.assertTrue(f["is_a_potential_gap_not_an_addressable_amount"])
        self.assertEqual(f["not_addressable_groups"], ["cause.water_stress"])
        self.assertIn("different", f["why_it_need_not_equal_y4"])

    def test_контрфакти_груп_не_рівняються_між_собою(self):
        f = FF.compare(Y4, P2, two_independent(), PRICE,
                       price_effect)["factor_challenger"]
        self.assertTrue(f["groups_may_have_different_counterfactuals"])
        self.assertEqual(f["counterfactuals_by_group"]["cause.water_stress"],
                         "WATER_UNLIMITED_POTENTIAL_YIELD")

    def test_Y4_не_входить_арифметикою_і_не_рівняється(self):
        out = FF.compare(Y4, P2, two_independent(), PRICE, price_effect)
        f = out["factor_challenger"]
        self.assertFalse(f["uses_y4_shortfall_as_arithmetic_input"])
        self.assertFalse(f["uses_y4_reference_yield_as_arithmetic_input"])
        self.assertTrue(out["reconciliation"]["do_not_force_equal"])
        self.assertTrue(
            out["reconciliation"]["factor_orientation_must_not_enter_p2"])
        self.assertFalse(f["is_strict_p2_booking"])

    def test_непокриті_напрями_названі_а_не_занулені(self):
        f = FF.compare(Y4, P2, two_independent(), PRICE,
                       price_effect)["factor_challenger"]
        self.assertEqual(
            f["directions_with_a_quantitative_historical_effect"],
            ["nutrition", "water"])
        self.assertIn("hybrid",
                      f["directions_without_a_quantitative_historical_effect"])
        self.assertEqual(f["direction_coverage_count"], 2)
        self.assertEqual(f["total_directions"], 9)
        self.assertFalse(f["factor_model_is_complete"])
        self.assertTrue(f["missing_for_complete_global_gap"])


# ── E · ІСТОРИЧНИЙ РЯДОК 2×2 · ЕФЕКТ БЕЗ ЦІНИ — ЦЕ ЕФЕКТ ──────────────

class ІсторичнийРядокЗТипізованихЕфектів(unittest.TestCase):

    def напрям_без_ціни(self):
        напрям = all_dirs({}, with_money=False)[0]
        напрям["direction_key"] = "nutrition"
        напрям["evidence_origin"] = "DIRECT_MEASUREMENT"
        напрям["evidence_strength"] = "LOW"
        напрям["effect_estimates"] = [{
            "cause_id": "state.soil_nutrient_supply", "unit": "t/ha",
            "diagnostic_loss_t_ha": 0.1889,
            "authority": "app/core/фактор_поля/params/відгук_на_рівень.json",
            "authority_status": "PROVISIONAL",
            "evidence_level": "B_AGRONOMIC_DIAGNOSTIC_OR_SCENARIO",
            "is_money_eligible": False,
            "is_strictly_attributed": False,
            "why_not_strictly_attributed":
                "the response authority is PROVISIONAL and transferred"}]
        return напрям

    def test_ефект_без_гривні_не_стає_відсутнім_ефектом(self):
        """ГОЛОВНА сторожа: бракує ЦІНИ, а не ефекту."""
        кл = FF.direction_matrix(self.напрям_без_ціни())[
            "historical"][FF.EXPLORATORY]
        self.assertEqual(кл["state"], "PHYSICAL_ONLY")
        self.assertEqual(кл["physical_t_ha"], "0.1889")
        self.assertIsNone(кл["gross_uah_per_ha"])
        self.assertEqual(кл["why_no_money"],
                         "AUTHORITY_DECLARES_THE_EFFECT_NOT_MONEY_ELIGIBLE")
        self.assertTrue(кл["money_absence_is_not_effect_absence"])

    def test_провенанс_ефекту_доходить_до_клітини(self):
        кл = FF.direction_matrix(self.напрям_без_ціни())[
            "historical"][FF.EXPLORATORY]
        self.assertEqual(кл["authority_status"], "PROVISIONAL")
        self.assertEqual(кл["evidence_level"],
                         "B_AGRONOMIC_DIAGNOSTIC_OR_SCENARIO")
        self.assertEqual(кл["mechanism_cause_id"],
                         "state.soil_nutrient_supply")
        self.assertEqual(кл["measurement_method"],
                         "FIELD_OWN_AGRONOMIC_MODEL")
        self.assertIn("PROVISIONAL", кл["strength_basis"])

    def test_порожня_клітина_називає_причину_а_не_лише_код(self):
        м = FF.direction_matrix(all_dirs({}, with_money=False)[0])
        для_іст = м["historical"][FF.EXPLORATORY]
        self.assertEqual(для_іст["state"], "NOT_ESTABLISHED")
        self.assertIn("no quantitative historical effect",
                      для_іст["why_detail"])
        self.assertTrue(м["an_empty_cell_is_not_a_zero"])

    def test_наявна_суворa_бронь_не_звітується_як_відсутня_причина(self):
        напрям = all_dirs(None)[0]
        напрям["direction_key"] = "water"
        напрям["monetary_headline"] = {"by_money_type": {
            "STRICT_HISTORICAL_ATTRIBUTION": {
                "uah_per_ha": "-2400.00", "physical_t_ha": "0.3",
                "state": "VALUED"}}}
        м = FF.direction_matrix(напрям)
        self.assertIsNotNone(м["strict_p2_separate_from_confidence_tiers"])
        кл = м["historical"][FF.LOCAL]
        self.assertEqual(кл["state"], "NOT_ESTABLISHED")
        self.assertIn("strict P2 booking exists", кл["why_detail"])
        self.assertTrue(м["tier_one_absence_is_not_evidence_of_no_effect"])

    def test_дві_метрики_одного_ефекту_не_складаються_в_клітині(self):
        напрям = all_dirs({}, with_money=False)[0]
        напрям["direction_key"] = "water"
        напрям["effect_estimates"] = [{
            "cause_id": "cause.water_stress", "unit": "t/ha",
            "raw_modelled_water_pressure_t_ha": 1.5,
            "reference_independent_water_loss_t_ha": 0.6}]
        кл = FF.direction_matrix(напрям)["historical"][FF.EXPLORATORY]
        self.assertEqual(кл["candidate_count"], 2)
        for к in кл["candidates"]:
            self.assertTrue(к["must_not_be_summed_with_the_other_metrics"])
            self.assertTrue(
                к["is_the_same_mechanism_as_other_metrics_of_this_effect"])
        self.assertTrue(кл["candidates_are_not_additive"])


# ── F · ДВА РІВНІ ДОКАЗУ · ПРИЧИНА Й ДІЯ СУДЯТЬСЯ ОКРЕМО ──────────────

class РівніДоказуЧесні(unittest.TestCase):

    def сценарій(self, **kw):
        напрям = all_dirs({}, with_money=False)[0]
        напрям["evidence_strength"] = kw.pop("direction_strength", "LOW")
        напрям["conditional_scenarios"] = [dict(
            {"conditional_delta_y": 0.4,
             "preplanning_gross_uah_per_ha": "3200"}, **kw)]
        return FF.direction_matrix(напрям)["opportunity"]

    def test_добре_знайдена_причина_не_робить_дію_локальною(self):
        о = self.сценарій(effect_evidence_class="LOCAL_IDENTIFIED",
                          evidence_strength="HIGH")
        self.assertEqual(о[FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(о[FF.EXPLORATORY]["state"], "VALUED")
        self.assertIn("does not transfer to the fix",
                      о[FF.EXPLORATORY]["why_this_confidence"])

    def test_власний_клас_валідації_дії_відкриває_рівень_I(self):
        о = self.сценарій(action_evidence_class="LOCALLY_VALIDATED",
                           evidence_strength="HIGH")
        self.assertEqual(о[FF.LOCAL]["state"], "VALUED")
        self.assertIn("independently of cause evidence",
                      о[FF.LOCAL]["why_this_confidence"])

    def test_локально_валідована_дія_з_LOW_не_є_сильнішим_рівнем(self):
        """Місцевий дослід сам по собі не означає високу впевненість."""
        о = self.сценарій(action_evidence_class="LOCALLY_VALIDATED",
                          evidence_strength="LOW")
        self.assertEqual(о[FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(о[FF.EXPLORATORY]["state"], "VALUED")
        self.assertIn("LOW", о[FF.EXPLORATORY]["why_this_confidence"])
        self.assertIn("local validation class", о[FF.EXPLORATORY]["why_this_confidence"])

    def test_сильна_місцева_дія_з_MODERATE_лишається_локальною(self):
        о = self.сценарій(action_evidence_class="LOCALLY_VALIDATED",
                          evidence_strength="MODERATE",
                          origin_type="MODELLED_ESTIMATE")
        self.assertEqual(о[FF.LOCAL]["state"], "VALUED")
        self.assertEqual(о[FF.EXPLORATORY]["state"], "NOT_ESTABLISHED")

    def test_асоціація_не_видається_за_сильний_відгук_дії(self):
        о = self.сценарій(action_evidence_class="LOCALLY_VALIDATED",
                          evidence_strength="HIGH",
                          origin_type="LOCAL_ASSOCIATION")
        self.assertEqual(о[FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(о[FF.EXPLORATORY]["state"], "VALUED")
        self.assertIn("LOCAL_ASSOCIATION",
                      о[FF.EXPLORATORY]["why_this_confidence"])

    def test_іноземне_походження_не_стає_локальним_через_клас(self):
        о = self.сценарій(action_evidence_class="LOCALLY_VALIDATED",
                          evidence_strength="HIGH",
                          origin_type="TRANSFERRED_BENCHMARK")
        self.assertEqual(о[FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertEqual(о[FF.EXPLORATORY]["state"], "VALUED")
        self.assertIn("TRANSFERRED_BENCHMARK",
                      о[FF.EXPLORATORY]["why_this_confidence"])

    def test_перенесений_клас_відгуку_лишається_рівнем_II(self):
        о = self.сценарій(response_class="CROSS_REGION_TRANSFER")
        self.assertEqual(о[FF.LOCAL]["state"], "NOT_ESTABLISHED")
        self.assertIn("CROSS_REGION_TRANSFER",
                      о[FF.EXPLORATORY]["why_this_confidence"])

    def test_слабка_сила_напряму_називається_в_причині(self):
        о = self.сценарій(direction_strength="UNASSESSED")
        self.assertIn("UNASSESSED", о[FF.EXPLORATORY]["why_this_confidence"])
        self.assertIn("may be badged HIGH",
                      о[FF.EXPLORATORY]["why_this_confidence"])

    def test_рівні_ніколи_не_складаються(self):
        напрям = all_dirs({}, with_money=False)[0]
        напрям["conditional_scenarios"] = [
            {"conditional_delta_y": 0.4,
             "preplanning_gross_uah_per_ha": "3200",
             "action_evidence_class": "LOCALLY_VALIDATED",
             "evidence_strength": "MODERATE"},
            {"conditional_delta_y": 0.9,
             "preplanning_gross_uah_per_ha": "7200",
             "response_class": "CROSS_CROP_OR_POOLED_EXPLORATORY"}]
        м = FF.direction_matrix(напрям)
        self.assertEqual(м["opportunity"][FF.LOCAL]["gross_uah_per_ha"],
                         "3200.00")
        self.assertEqual(м["opportunity"][FF.EXPLORATORY]["gross_uah_per_ha"],
                         "7200.00")
        self.assertTrue(м["different_tiers_never_sum"])
        self.assertTrue(м["historical_and_opportunity_never_sum"])

# ── G · КЕРОВАНА ЧАСТИНА · ТЕ, ЩО ВЛАСНИК ВЗАГАЛІ МОЖЕ ВІДІГРАТИ ───────

class КерованаЧастинаРозриву(unittest.TestCase):

    def напрями(self, керована=True):
        дані = two_independent(water=0.6, chemistry=0.8)
        by = {d["direction_key"]: d for d in дані}
        еф = by["nutrition"]["effect_estimates"][0]
        еф["counterfactual"] = "AUTHORITY_SUFFICIENT_INDICATOR_LEVEL"
        if керована:
            еф["is_addressable_by_management"] = True
        return дані

    def орієнтація(self, **kw):
        return FF.compare(Y4, P2, self.напрями(**kw), PRICE,
                          price_effect)["factor_challenger"]

    def test_керована_частина_це_підмножина_а_не_доданок(self):
        f = self.орієнтація()
        a = f["addressable_only"]
        self.assertEqual(a["state"], "EVALUATED")
        self.assertEqual(a["groups"], ["soil_chemistry"])
        self.assertEqual(a["physical_t_ha"], "0.8")
        # Керована частина МЕНША за повний розрив і НЕ додається до нього.
        self.assertLess(Decimal(a["physical_t_ha"]),
                        Decimal(f["physical_t_ha"]))
        self.assertTrue(f["addressable_only_is_a_subset_not_an_addend"])
        self.assertTrue(f["is_a_potential_gap_not_an_addressable_amount"])

    def test_некерований_механізм_не_входить_у_керовану_частину(self):
        a = self.орієнтація()["addressable_only"]
        self.assertNotIn("cause.water_stress", a["groups"])
        self.assertEqual(self.орієнтація()["not_addressable_groups"],
                         ["cause.water_stress"])

    def test_неоголошена_керованість_не_стає_керованою(self):
        f = self.орієнтація(керована=False)
        a = f["addressable_only"]
        self.assertEqual(a["state"], "NOT_ESTABLISHED")
        self.assertEqual(a["excluded_undeclared_groups"], ["soil_chemistry"])
        self.assertIn("no mechanism group", a["why"])

    def test_керована_частина_не_називає_дози_чи_продукту(self):
        a = self.орієнтація()["addressable_only"]
        self.assertFalse(a["is_a_prescription"])
        self.assertTrue(a["names_no_dose_product_or_technology"])
        # Шукаємо ПОРАХОВАНІ приписи, а не прапорці-заперечення:
        # `names_no_dose_product_or_technology: true` саме й мусить
        # лишатись у виході.
        текст = json.dumps(a, ensure_ascii=False)
        for слово in ('"rate_kg_ha"', '"product_kg_ha"', '"dose_kg_ha"',
                      '"hybrid_id"', '"application_rate_kg_ha"',
                      '"planting_date"'):
            self.assertNotIn(слово, текст)


if __name__=="__main__":
    unittest.main()
