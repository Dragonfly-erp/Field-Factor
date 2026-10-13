"""Run: python test_reference.py. Tests are independent, not FieldFactor CI."""
import copy
import json
import unittest

from reference import (load_cards, compare, lookup, money, sensitivity, robust_order,
                       joint, aggregate_future, knowledge_at, mass_to_sown_range,
                       coverage, payload, unavailable)

M = load_cards()
MAIZE = M["ref.maize.muranyi2015.table2"]
RYE = M["ref.rye.yagmur2023.table4"]
SUN = M["ref.sunflower.hutianskyi2024.pairs"]
WHEAT = M["ref.wheat.ahdb2026.controls"]
RAPE = M["ref.rape.ahdb2026.seed_indices"]
RYE_G = M["ref.rye.ahdb2026.hybrid_indices"]


def action(g, r=None):
    return {"genotype": g, "rate": r}


def run(model=MAIZE, a=None, b=None, context="row45", component="RATE", **kw):
    return compare(model, a or action("NK Lucius", 70000), b or action("NK Lucius", 50000),
                   context, kw.pop("basis", model["basis"]), component,
                   "PREDECLARED-TEST-COMPARISON", "Fixed source control, not chosen for sign", **kw)


def transfer(model=MAIZE, farm="TEST_FARM_A"):
    # SYNTHETIC gate receipt tests orchestration only. No real farm is admitted.
    return {"farm_id": farm, "crop": model["crop"], "model_id": model["id"],
            "model_version": model["version"], "gate_passed": True,
            "receipt_id": "SYNTHETIC_TEST_ONLY", "rationale": "Test plumbing only",
            "quantity_compatibility": "TEST_ONLY", "uncertainty_note": "Not agronomic approval"}


class SourceExamples(unittest.TestCase):
    def test_01_maize_rate_positive(self):
        self.assertAlmostEqual(run()["delta_y_t_ha"], 1.9)

    def test_02_same_actions_context_changes_sign(self):
        self.assertAlmostEqual(run(context="row76")["delta_y_t_ha"], -.5)

    def test_03_maize_genotype_numeric(self):
        r = run(a=action("P 9494", 50000), b=action("NK Lucius", 50000), component="GENOTYPE")
        self.assertAlmostEqual(r["delta_y_t_ha"], 4.6)

    def test_04_maize_four_corners_nonadditive(self):
        r = joint(12.1, 16.7, 14.0, 17.5)
        self.assertAlmostEqual(r["joint"], 5.4)
        self.assertAlmostEqual(r["interaction"], -1.1)
        self.assertAlmostEqual(r["genotype_at_base_rate"] + r["rate_at_base_genotype"] + r["interaction"], r["joint"])

    def test_05_rye_rate_table(self):
        r = run(RYE, action("Aslim95",500), action("Aslim95",400), "oct01")
        self.assertAlmostEqual(r["delta_y_t_ha"], .474)

    def test_06_rye_context_contrast(self):
        r1 = run(RYE, action("Aslim95",500), action("Aslim95",400), "oct01")
        r2 = run(RYE, action("Aslim95",500), action("Aslim95",400), "nov15")
        self.assertAlmostEqual(r2["delta_y_t_ha"], .069)
        self.assertAlmostEqual(r2["delta_y_t_ha"]-r1["delta_y_t_ha"], -.405)

    def test_07_sunflower_rate_pair(self):
        r = run(SUN, action("Yarylo",40000), action("Yarylo",50000), "N30P30K30")
        self.assertAlmostEqual(r["delta_y_t_ha"], .05)

    def test_08_sunflower_genotype_pair(self):
        r = run(SUN, action("Khoryv",40000), action("Yarylo",40000), "N30P30K30", "GENOTYPE")
        self.assertAlmostEqual(r["delta_y_t_ha"], .17)

    def test_09_wheat_relative_pair_source_scale(self):
        r = run(WHEAT, action("KWS Extase"), action("Skyfall"), "UK2026treated", "GENOTYPE")
        self.assertAlmostEqual(r["delta_y_t_ha"], .3824)

    def test_10_rape_seed_not_gross_index(self):
        r = run(RAPE, action("Turing"), action("LG Armada"), "UKtreated", "GENOTYPE")
        self.assertAlmostEqual(r["delta_y_t_ha"], .1)
        self.assertEqual(r["source_metric"], "SEED_RELATIVE_PERCENT")
        wrong=copy.deepcopy(RAPE)
        wrong["output_metric"]="OIL_ADJUSTED_GROSS_OUTPUT_RELATIVE_PERCENT"
        self.assertIsNone(run(wrong,action("Turing"),action("LG Armada"),"UKtreated","GENOTYPE")["delta_y_t_ha"])

    def test_11_rye_genotype_source_scale(self):
        r = run(RYE_G, action("KWS Tayo"), action("KWS Serafino"), "UKtreated", "GENOTYPE")
        self.assertAlmostEqual(r["delta_y_t_ha"], .515)
        self.assertIsNone(r["interval_t_ha"])

    def test_12_exact_zero_is_not_unknown(self):
        r = run(a=action("NK Lucius",70000), b=action("NK Lucius",70000))
        self.assertEqual(r["delta_y_t_ha"], 0)

    def test_13_reversing_pair_reverses_source_sign(self):
        self.assertAlmostEqual(run(a=action("NK Lucius",50000),b=action("NK Lucius",70000))["delta_y_t_ha"], -1.9)


class AdmissionAndScale(unittest.TestCase):
    def historical(self, **kw):
        p = dict(purpose="HISTORICAL", farm_id="TEST_FARM_A", actual_record_id="TEST_RECORD", y0=8, transfer=transfer())
        p.update(kw)
        return run(**p)

    def test_14_recorded_rate_enters_arithmetic(self):
        self.assertNotEqual(run(a=action("NK Lucius",70000))["delta_y_t_ha"],run(a=action("NK Lucius",90000))["delta_y_t_ha"])

    def test_15_historical_relative_denominator(self):
        self.assertAlmostEqual(self.historical()["delta_y_t_ha"], 8*(1-12.1/14))

    def test_16_fixed_y0_changed_context(self):
        r = run(context="row76", purpose="HISTORICAL",farm_id="TEST_FARM_A", actual_record_id="TEST_RECORD",y0=8,transfer=transfer())
        self.assertLess(r["delta_y_t_ha"], 0)
        self.assertGreater(self.historical()["delta_y_t_ha"], 0)

    def test_17_missing_record_does_not_become_scenario_history(self):
        self.assertEqual(self.historical(actual_record_id=None)["calculation_status"],"ACTUAL_PRACTICE_NOT_RECORDED")
        self.assertIsNotNone(run()["delta_y_t_ha"])

    def test_18_transfer_is_not_automatically_admitted(self):
        self.assertEqual(self.historical(transfer=None)["calculation_status"],"TRANSFER_NOT_ADMITTED")

    def test_19_other_farm_cannot_inherit_gate(self):
        self.assertIsNone(self.historical(farm_id="TEST_FARM_B")["delta_y_t_ha"])

    def test_20_seeds_not_plants(self):
        self.assertEqual(run(basis="SOWN_SEEDS_PER_HA")["calculation_status"],"BIOLOGICAL_BASIS_MISMATCH")

    def test_21_missing_identity_not_guessed_by_fao(self):
        self.assertIsNone(run(a=action("FAO330",70000))["delta_y_t_ha"])

    def test_22_interior_rate_not_unlicensed_interpolation(self):
        self.assertIsNone(run(a=action("NK Lucius",80000))["delta_y_t_ha"])

    def test_23_outside_support_not_clipped(self):
        self.assertIsNone(run(a=action("NK Lucius",100000))["delta_y_t_ha"])

    def test_24_missing_model_not_zero(self):
        self.assertIsNone(compare(None, {}, {}, "x", "x", "RATE", "id", "reason")["delta_y_t_ha"])
        self.assertEqual(unavailable("NO_MODEL")["evidence_strength"],"UNASSESSED")

    def test_25_missing_action_not_exception(self):
        self.assertIsNone(compare(MAIZE,None,{},"row45",MAIZE["basis"],"RATE","id","reason")["delta_y_t_ha"])

    def test_26_future_recomputed_not_signflip(self):
        f = run(a=action("NK Lucius",50000),b=action("NK Lucius",70000),context="row76",
                purpose="FUTURE",farm_id="TEST_FARM_A",transfer=transfer(),
                future_base={"yield_t_ha":6,"source_id":"SYNTHETIC_F_BASE","scenario_id":"row76","role":"DECLARED_FUTURE_SCENARIO_BASE"})
        self.assertAlmostEqual(f["delta_y_t_ha"],6*(13.4/12.9-1))
        self.assertNotAlmostEqual(f["delta_y_t_ha"],-self.historical()["delta_y_t_ha"])

    def test_27_future_without_scale_not_tonnes(self):
        self.assertIsNone(run(purpose="FUTURE",farm_id="TEST_FARM_A",transfer=transfer())["delta_y_t_ha"])

    def test_28_price_missing_keeps_physics(self):
        r = money(self.historical())
        self.assertIsNone(r["delta_gross_uah_ha"])
        self.assertAlmostEqual(r["delta_y_t_ha"],8*(1-12.1/14))

    def test_29_price_other_crop_refused(self):
        r = money(self.historical(), {"farm_id":"TEST_FARM_A","crop":"soybean","uah_per_t":8000,"gate_receipt":"TEST_ONLY"})
        self.assertIsNone(r["delta_gross_uah_ha"])

    def test_30_price_example_gross_not_profit(self):
        r = money(self.historical(), {"farm_id":"TEST_FARM_A","crop":"maize","uah_per_t":8000,"gate_receipt":"TEST_ONLY"})
        self.assertAlmostEqual(r["delta_gross_uah_ha"],8*(1-12.1/14)*8000)
        self.assertFalse(r["ledger_eligible"])

    def test_31_j_excludes_postdecision_knowledge(self):
        r = knowledge_at([{"id":"pre","available_at":"2020-01-01"},{"id":"harvest","available_at":"2026-10-01"}, {"id":"undated"}],"2026-04-01")
        self.assertEqual(r["included"],["pre"])

    def test_32_relative_indices_require_same_source_group(self):
        # Context lookup never picks an index from a different publication/group.
        self.assertIsNone(run(WHEAT,action("KWS Extase"),action("Skyfall"),"UK2025other","GENOTYPE")["delta_y_t_ha"])

    def test_33_tsw_low_conversion_not_measurement(self):
        # SYNTHETIC arithmetic values, NOT a crop's recommended TSW range.
        r=mass_to_sown_range(150,30,40,assumption_id="SYNTHETIC_TEST_ONLY")
        self.assertEqual(r["range"],[375,500])
        self.assertFalse(r["is_measured_seed_count"])

    def test_34_missing_tsw_no_default(self):
        self.assertIsNone(mass_to_sown_range(150,None,None,assumption_id=None)["range"])

    def test_35_sunflower_missing_fourth_corner(self):
        value,reason=lookup(SUN,"N30P30K30",action("Khoryv",50000),SUN["basis"])
        self.assertIsNone(value)
        self.assertIsNone(joint(2.07,2.24,2.02,value)["interaction"])


class MethodCases(unittest.TestCase):
    def pair(self, a, b, mechanism="W", supported=True, index="p"):
        return {"C_E":a,"C_E_prime":b,"mechanism":mechanism,"supported":supported,
                "scale_id":"fixed_t_ha","comparison_id":"same_A_B","pair_id":index}

    def test_36_even_median_is_arithmetic_mean(self):
        r=sensitivity([self.pair(0,.1,index="p1"),self.pair(0,.5,index="p2")])
        self.assertAlmostEqual(r["by_mechanism"]["W"]["median_abs_D"],.3)

    def test_37_missing_context_no_fallback_zero(self):
        r=sensitivity([self.pair(None,None,supported=False)])
        self.assertIsNone(r["rows"][0]["D"])

    def test_38_synthetic_priority_changes_fixed_yield(self):
        # SYNTHETIC_TEST_ONLY: C=.1+.4W+.2S-.9WS; YA=8 always.
        c=lambda w,s:.1+.4*w+.2*s-.9*w*s
        w0,s0=abs(c(1,0)-c(0,0)),abs(c(0,1)-c(0,0))
        w1,s1=abs(c(0,0)-c(1,0)),abs(c(1,1)-c(1,0))
        self.assertGreater(w0,s0)
        self.assertGreater(s1,w1)

    def test_39_overlap_not_false_winner(self):
        self.assertEqual(robust_order([.1,.5],[.2,.4],comparable_scope=True),"ORDER_NOT_ROBUST")

    def test_40_different_scope_not_comparable(self):
        self.assertEqual(robust_order([.8],[.1],comparable_scope=False),"NOT_COMPARABLE")

    def test_41_missing_scenario_weight_mass_not_silently_lost(self):
        r=aggregate_future([{"scenario_id":"a","delta_y_t_ha":1},{"scenario_id":"b","delta_y_t_ha":None}],{"a":.5,"b":.5},"equal scenario convention")
        self.assertIsNone(r["delta_y_t_ha"])
        self.assertEqual(r["covered_weight"],.5)

    def test_42_valid_future_aggregate_not_forecast(self):
        r=aggregate_future([{"scenario_id":"a","delta_y_t_ha":-.1},{"scenario_id":"b","delta_y_t_ha":.2}],{"a":.5,"b":.5},"synthetic equal scenario convention")
        self.assertAlmostEqual(r["delta_y_t_ha"],.05)
        self.assertFalse(r["is_probabilistic_forecast"])

    def test_43_invalid_weights_refused(self):
        r=aggregate_future([{"scenario_id":"a","delta_y_t_ha":1}],{"a":2},"test")
        self.assertIsNone(r["delta_y_t_ha"])

    def test_44_weather_phase_not_supported_by_these_tables(self):
        # Equal total rain with different phase distributions: no model provided.
        # This is a tested refusal, NOT a demonstrated agronomic phase response.
        r=run(context="rain300_early100_late200")
        self.assertEqual(r["calculation_status"],"UNSUPPORTED_CONTEXT")

    def test_45_zero_counted_coverage_unknown_not_zero(self):
        r=coverage([{"delta_y_t_ha":0},{"delta_y_t_ha":1},{"delta_y_t_ha":None}])
        self.assertEqual((r["numerator"],r["denominator"]),(2,3))
        self.assertFalse(r["aggregate_is_whole_population"])

    def test_46_ui_signal_same_lineage(self):
        r=payload(run())
        self.assertEqual(r["planning_signal"]["delta_y_t_ha"],r["calculation"]["delta_y_t_ha"])
        self.assertIn("+1.900",r["display_text"])

    def test_47_internal_not_copied_from_external(self):
        cells={"EXTERNAL_S":run(),"INTERNAL_S":unavailable("NO_LOCAL_IDENTIFIED_MODEL")}
        self.assertIsNone(cells["INTERNAL_S"]["delta_y_t_ha"])
        self.assertIsNotNone(cells["EXTERNAL_S"]["delta_y_t_ha"])

    def test_48_rate_and_genotype_not_confounded(self):
        self.assertIsNone(run(a=action("P 9494",70000))["delta_y_t_ha"])

    def test_49_nonfinite_parameter_not_number(self):
        model=copy.deepcopy(MAIZE)
        model["contexts"]["row45"]["rows"][4][2]=float("nan")
        self.assertIsNone(run(model)["delta_y_t_ha"])

    def test_50_unknown_is_human_readable(self):
        r=payload(unavailable("NO_MODEL"))
        self.assertIn("Не оцінено",r["display_text"])
        self.assertIsNone(r["planning_signal"]["delta_y_t_ha"])

    def test_51_relative_actual_not_control_denominator(self):
        r=run(WHEAT,action("Skyfall"),action("KWS Extase"),"UK2026treated","GENOTYPE",
              purpose="HISTORICAL",farm_id="TEST_FARM_A",actual_record_id="TEST_WHEAT",
              y0=8,transfer=transfer(WHEAT))
        self.assertAlmostEqual(r["delta_y_t_ha"],-1/3)
        self.assertNotAlmostEqual(r["delta_y_t_ha"],8*(96-100)/100)

    def test_52_source_polynomial_not_silently_repaired(self):
        # Published Muranyi Table3 Sarolta45 has a=-.003,b=.3289,
        # but printed optimum82.225 thousand/ha; the coefficients imply54.817.
        implied_vertex=.3289/(2*.003)
        self.assertNotAlmostEqual(implied_vertex,82.225)
        # Table3 NK Lucius76 has positive curvature: its vertex is a minimum.
        self.assertGreater(2*.0016,0)
        self.assertEqual(MAIZE["interpolation"],"DISALLOWED")


if __name__ == "__main__":
    suite=unittest.defaultTestLoader.loadTestsFromModule(__import__(__name__))
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    print(json.dumps({"tests_run":result.testsRun,"failures":len(result.failures),
                      "errors":len(result.errors),"success":result.wasSuccessful(),
                      "scope":"INDEPENDENT_REFERENCE_ONLY; NOT_PRODUCT_ACCEPTANCE"},ensure_ascii=False))
    raise SystemExit(not result.wasSuccessful())
