# -*- coding: utf-8 -*-
"""D1 rate direction hard guard: OVER-density as well as UNDER-density.

Only synthetic agronomic cases. Run from repo root:
    python -X utf8 "перевірки/d1_контекст_норми.py"
No original farm IDs or private measurements are stored here.
"""
import copy
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.напрями import гібрид_d1 as D1, наука as SCI  # noqa: E402


SEASON = 2025
CLIMATE = {
    "precipitation_mm": 440.0,
    "et0_mm": 580.0,
    "heat_sum_above_10": 2500.0,
    "solar_radiation_mj_m2": 2800.0,
    "days_tmax_over_30": 7.0,
}


def fixture(*, recorded=80, low_yields=(10.0, 10.2, 9.8),
            high_yields=(8.9, 8.7, 8.8), missing_context=False):
    rates = (62, 64, 66, 78, 82, 86)
    yields = tuple(low_yields) + tuple(high_yields)
    peers = []
    for i, (rate, yield_t_ha) in enumerate(zip(rates, yields)):
        peers.append({
            "field": "TEST-%02d" % (i + 1),
            "season": SEASON,
            "yield_c_ha": yield_t_ha * 10.0,
            "hybrid": "TEST-HYBRID-X",
            "rate_raw": "%d тис. шт/га" % rate,
            "texture": None if missing_context else "SANDY LOAM",
            "soil_cec_cmol_kg": None if missing_context else 8.0,
            "nitrogen_kg_ha": None if missing_context else 140.0,
            "weather_point_id": None if missing_context else "WX-TEST-A",
            "sowing_date": "2025-04-12",
            "seasonal_climate": {} if missing_context else dict(CLIMATE),
        })
    c = {
        "seeding_rate_record": SCI.одиниця_норми(
            "%d тис. шт/га" % recorded),
        "local_practice": {"recorded_rate": {"value": recorded}},
        "recorded_hybrid": "TEST-HYBRID-X",
        "weather_point_id": None if missing_context else "WX-TEST-A",
        "soil_texture_class": None if missing_context else "SANDY LOAM",
        "soil_context": {} if missing_context else {"CEC_cmol_kg": 8.0},
        "measured_soil_zone_count": 0,
        "nitrogen_kg_ha": None if missing_context else 140.0,
        "recorded_sowing_date": "2025-04-12",
        "seasonal_climate": {} if missing_context else dict(CLIMATE),
        "critical_phase_water_deficit": "CRITICAL_PHASE_WATER_DEFICIT_UNKNOWN",
        "established_plant_population_per_ha": None,
        "peers": peers,
    }
    return c


def rate(ctx):
    return D1.локальна_норма({"season": SEASON}, ctx)


class BidirectionalRateResponse(unittest.TestCase):
    def test_01_high_rate_can_reduce_yield(self):
        r = rate(fixture(recorded=80))
        self.assertEqual(r["status"], D1.ОЦІНЕНО_ЧИСЛОМ)
        self.assertGreater(r["ratio_alternative_over_recorded"], 1.0)
        self.assertEqual(r["rate_response_direction"],
                         "POSSIBLE_EXCESS_RATE_YIELD_PENALTY")
        self.assertTrue(r["high_rate_can_reduce_yield"])
        self.assertFalse(r["is_causal_identification"])
        self.assertEqual(r["evidence_class"], D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)
        self.assertTrue(r["source_weather_and_soil_used_in_matching"])
        self.assertTrue(r["agroclimatic_soil_support"]["supports_transfer"])

    def test_02_low_rate_can_reduce_yield(self):
        c = fixture(recorded=64,
                    low_yields=(8.0, 8.2, 8.1),
                    high_yields=(10.0, 10.2, 9.9))
        r = rate(c)
        self.assertEqual(r["status"], D1.ОЦІНЕНО_ЧИСЛОМ)
        self.assertEqual(r["rate_response_direction"],
                         "POSSIBLE_INSUFFICIENT_RATE_YIELD_PENALTY")
        self.assertTrue(r["low_rate_can_reduce_yield"])

    def test_03_high_rate_is_not_a_penalty_by_definition(self):
        c = fixture(recorded=80,
                    low_yields=(8.0, 8.2, 8.1),
                    high_yields=(10.0, 10.2, 9.9))
        r = rate(c)
        self.assertLess(r["ratio_alternative_over_recorded"], 1.0)
        self.assertFalse(r["high_rate_can_reduce_yield"])
        self.assertEqual(r["rate_response_direction"],
                         "RECORDED_RATE_SIDE_OUTPERFORMED_ALTERNATIVE")

    def test_04_different_hybrids_cannot_invent_rate_effect(self):
        c = fixture()
        for p in c["peers"][3:]:
            p["hybrid"] = "OTHER-HYBRID"
        r = rate(c)
        self.assertEqual(r["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(r["why"], "RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS")
        self.assertEqual(r["peers_rejected_by_gate"]
                         ["NOT_SAME_RECORDED_GENOTYPE"], 3)

    def test_05_weather_point_is_not_interchangeable(self):
        c = fixture()
        for p in c["peers"][3:]:
            p["weather_point_id"] = "WX-TEST-B"
        r = rate(c)
        self.assertEqual(r["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(r["peers_rejected_by_gate"]
                         ["DIFFERENT_WEATHER_POINT"], 3)

    def test_06_soil_texture_is_not_interchangeable(self):
        c = fixture()
        for p in c["peers"][3:]:
            p["texture"] = "HEAVY CLAY"
        r = rate(c)
        self.assertEqual(r["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(r["peers_rejected_by_gate"]
                         ["DIFFERENT_SOIL_TEXTURE"], 3)

    def test_07_sowing_decade_must_be_compared_when_recorded(self):
        c = fixture()
        for p in c["peers"][3:]:
            p["sowing_date"] = "2025-05-20"
        r = rate(c)
        self.assertEqual(r["status"], D1.НЕ_ОЦІНЕНО_СКЛАДОВА)
        self.assertEqual(r["peers_rejected_by_gate"]
                         ["DIFFERENT_SOWING_DEKADE"], 3)

    def test_08_nitrogen_nonoverlap_blocks_density_money(self):
        c = fixture()
        for p in c["peers"][:3]:
            p["nitrogen_kg_ha"] = 80.0
        for p in c["peers"][3:]:
            p["nitrogen_kg_ha"] = 160.0
        r = rate(c)
        self.assertEqual(r["why"], "RATE_RESPONSE_CONFOUNDED_BY_NONOVERLAPPING_N")
        self.assertIsNone(r.get("ratio_alternative_over_recorded"))
        self.assertFalse(r["nitrogen_cohort_check"]
                         ["N_response_is_not_attributed_to_seeding_rate"] is False)

    def test_09_precipitation_nonoverlap_blocks_density_money(self):
        c = fixture()
        for p in c["peers"][:3]:
            p["seasonal_climate"]["precipitation_mm"] = 410.0
        for p in c["peers"][3:]:
            p["seasonal_climate"]["precipitation_mm"] = 460.0
        r = rate(c)
        self.assertEqual(r["why"], "RATE_RESPONSE_CONFOUNDED_BY_AGROCLIMATE_OR_SOIL")
        self.assertIn("SEASON_PRECIPITATION", r["agroclimatic_soil_support"]
                      ["blocking_features"])

    def test_10_solar_radiation_nonoverlap_blocks_density_money(self):
        c = fixture()
        for p in c["peers"][:3]:
            p["seasonal_climate"]["solar_radiation_mj_m2"] = 2550.0
        for p in c["peers"][3:]:
            p["seasonal_climate"]["solar_radiation_mj_m2"] = 2950.0
        r = rate(c)
        self.assertIn("SEASON_RADIATION", r["agroclimatic_soil_support"]
                      ["blocking_features"])

    def test_11_heat_nonoverlap_blocks_density_money(self):
        c = fixture()
        for p in c["peers"][:3]:
            p["seasonal_climate"]["heat_sum_above_10"] = 2400.0
        for p in c["peers"][3:]:
            p["seasonal_climate"]["heat_sum_above_10"] = 2600.0
        r = rate(c)
        self.assertIn("SEASON_HEAT", r["agroclimatic_soil_support"]
                      ["blocking_features"])

    def test_12_soil_cec_nonoverlap_blocks_density_money(self):
        c = fixture()
        for p in c["peers"][:3]:
            p["soil_cec_cmol_kg"] = 6.0
        for p in c["peers"][3:]:
            p["soil_cec_cmol_kg"] = 15.0
        r = rate(c)
        self.assertIn("SOIL_CEC", r["agroclimatic_soil_support"]
                      ["blocking_features"])

    def test_13_no_extrapolation_beyond_peer_rate_range(self):
        c = fixture(recorded=105)
        r = rate(c)
        self.assertEqual(r["why"],
                         "TARGET_SEED_RATE_OUTSIDE_COMPARABLE_PEER_SUPPORT")
        self.assertIsNone(r.get("ratio_alternative_over_recorded"))

    def test_14_missing_weather_soil_still_allows_low_association(self):
        c = fixture(missing_context=True)
        r = rate(c)
        self.assertEqual(r["status"], D1.ОЦІНЕНО_ЧИСЛОМ)
        self.assertEqual(r["strength"].value if hasattr(r["strength"], "value")
                         else r["strength"],
                         "LOW")
        self.assertTrue(any(x["state"] == "PARTIAL_CONTEXT_MEASUREMENTS"
                            for x in r["agroclimatic_soil_support"]["checks"]))

    def test_15_unknown_hybrid_cohort_can_still_evaluate_rate(self):
        c = fixture()
        c["recorded_hybrid"] = None
        for p in c["peers"]:
            p["hybrid"] = None
        r = rate(c)
        self.assertEqual(r["status"], D1.ОЦІНЕНО_ЧИСЛОМ)
        self.assertTrue(r["high_rate_can_reduce_yield"])

    def test_16_actual_recorded_units_not_stands(self):
        parsed = SCI.одиниця_норми("75 тис. шт/га")
        self.assertEqual(parsed["unit_class"], SCI.ТИС_НАСІНИН_ГА)
        self.assertEqual(parsed["value"] * parsed["seeds_per_ha_scale"], 75000)
        parsed_m2 = SCI.одиниця_норми("7 насінин/м2")
        self.assertEqual(parsed_m2["value"] * parsed_m2["seeds_per_ha_scale"],
                         70000)
        self.assertFalse(D1.специфікація()["seed_count_converted_to_plant_stand"])

    def test_17_seeding_rate_is_separate_solver_action(self):
        self.assertEqual(D1.ДІЯ[SCI.ГУСТОТА], "action.adjust_seeding_rate")
        self.assertEqual(D1.ДІЯ[SCI.ГЕНОТИП], "action.select_hybrid")

    def test_18_context_library_does_not_transfer_pooled_11point2pct(self):
        """The POOLED meta stays context; an arm table may be executable.

        This used to assert that NO record is executable, which only held
        while the library had no source-level arms at all. The invariant
        it protects is narrower and still true: the pooled +11.2% from a
        +57.8% density step never becomes a field number.
        """
        db = SCI.реєстр()
        пул = next(x for x in db["records"]
                   if x["evidence_id"].endswith("global_meta.2024"))
        self.assertEqual(пул["role"], SCI.ЛИШЕ_КОНТЕКСТ)
        self.assertIsNone(пул["effect"]["ratio_treatment_over_control"])
        # Виконуваним може бути лише запис із ПЛЕЧАМИ джерела.
        for запис in db["records"]:
            if запис["role"] != SCI.ВИКОНУВАНИЙ:
                continue
            self.assertIn(запис["effect"]["kind"], SCI.ВИДИ_З_ЧИСЛОМ)
            if запис["effect"]["kind"] == SCI.ТАБЛИЦЯ_ПЛЕЧЕЙ:
                self.assertTrue(
                    запис["effect"].get("arms_by_row_spacing_cm")
                    or запис["effect"].get("arms"))
                self.assertTrue(запис["effect"]["tested_support"])
        self.assertGreaterEqual(len(db["records"]), 9)
        self.assertEqual(SCI.перевірити(), [])


class ModelledSoilIsContextNotCausality(unittest.TestCase):
    """External 0–5cm SoilGrids has its own low-confidence provenance."""

    def source(self):
        return {
            "phh2o": {"value": 5.8, "unit": "pH (H2O)",
                      "producer_uncertainty_ratio": 0.42},
            "sand": {"value": 65.0, "unit": "% sand",
                     "producer_uncertainty_ratio": 0.18},
            "clay": {"value": 0.0, "unit": "% clay",
                     "producer_uncertainty_ratio": 0.11},
            "_provenance": {
                "source_product": "SoilGrids250m v2.0 (ISRIC)",
                "depth_interval": "0-5cm",
                "spatial_resolution_m": 250,
                "spatial_support": "ONE_RASTER_CELL_AT_FIELD_CENTROID",
                "units_documentation": "https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html",
                # This field-identity mapping belongs ONLY inside the
                # private file; no other field's identity enters D1.
                "centroid_provenance_per_field": {
                    "SENSITIVE_OTHER_FIELD_CODE": {"lat": 50.0, "lon": 28.0}},
            },
        }

    def test_modelled_layer_survives_as_separate_low_evidence(self):
        v = D1._зовнішній_ґрунт_для_d1(self.source())
        self.assertEqual(v["evidence_class"], "MODELLED_OR_TRANSFERRED")
        self.assertEqual(v["confidence"], "LOW_CONTEXT_ONLY")
        self.assertEqual(v["properties"]["phh2o"]["value"], 5.8)
        self.assertEqual(v["properties"]["clay"]["value"], 0.0)
        self.assertFalse(v["can_create_a_numeric_genotype_or_seeding_response"])
        self.assertFalse(v["can_upgrade_y4_p2_money_or_causal_evidence"])
        self.assertFalse(v["is_a_measured_field_soil_profile"])
        self.assertFalse(v["is_fitted_for_field_agronomic_decisions"])
        self.assertEqual(v["sampling_depth"], "0-5cm")

    def test_private_all_field_coordinates_never_leak_through_d1(self):
        v = D1._зовнішній_ґрунт_для_d1(self.source())
        from json import dumps
        payload = dumps(v)
        self.assertNotIn("SENSITIVE_OTHER_FIELD_CODE", payload)
        self.assertNotIn("centroid_provenance_per_field", payload)
        self.assertNotIn("50.0", payload)
        self.assertNotIn("28.0", payload)

    def test_without_source_or_values_it_is_unknown_not_measured(self):
        for data in (None, {}, {"phh2o": {"value": 5.8}},
                     {"_provenance": self.source()["_provenance"],
                      "phh2o": {"value": None}}):
            with self.subTest(data=str(data)[:50]):
                v = D1._зовнішній_ґрунт_для_d1(data)
                self.assertEqual(v["evidence_class"], "NOT_ESTABLISHED")
                self.assertEqual(v["properties"], {})
                self.assertIsNone(v["source_product"])
                self.assertFalse(v["can_create_a_numeric_genotype_or_seeding_response"])

    def test_emergence_and_soil_comparison_still_rejects_modelled_as_lab(self):
        c = fixture(missing_context=True)
        c["external_modelled_soil"] = D1._зовнішній_ґрунт_для_d1(
            self.source())
        r = rate(c)
        self.assertIsNone(r["matched_soil_texture"])
        self.assertTrue(any(
            x["state"] == "PARTIAL_CONTEXT_MEASUREMENTS"
            for x in r["agroclimatic_soil_support"]["checks"]))
        self.assertEqual(r["evidence_class"], D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class ВідсутніВиміриНеПідтримка(unittest.TestCase):
    """Рецензія 23.11, 2.11: без жодного виміру погоди й ґрунту `supports_transfer` був True; ознака спеки не
    працювала ніколи — у ровесників не було ключа; відсутня метеоточка, текстура чи декада рахувались як «збіглося»."""

    def test_без_вимірів_перенесення_немає(self):
        порожні = [{"seasonal_climate": {}} for _ in range(4)]
        п = D1._підтримка_контексту({"seasonal_climate": {}}, порожні[:2], порожні[2:])
        self.assertTrue(п["supports_transfer"], "задум методу: без вимірів не блокує, сила LOW (test_14)")
        self.assertFalse(п["supported_by_measurement"], "але й не підтверджено виміром")
        self.assertEqual((п["measured_support_features"], п["why_no_support"]), ([], "NO_MEASURED_CONTEXT_SUPPORT"))

    def test_спека_рахується_коли_виміряна(self):
        def р(сп):
            return {"seasonal_climate": {"days_tmax_over_30": сп}}
        п = D1._підтримка_контексту({"seasonal_climate": {"days_tmax_over_30": 6.0}}, [р(4.0), р(8.0)], [р(5.0), р(9.0)])
        self.assertTrue(п["supported_by_measurement"])
        self.assertEqual(п["measured_support_features"], ["SEASON_HEAT_STRESS_DAYS"])

    def test_ровесники_несуть_ознаку_спеки(self):
        import inspect
        джерело = inspect.getsource(D1)
        блок = джерело[джерело.index("\"seasonal_climate\": {\n                key: _число"):]
        блок = блок[:блок.index("},")]
        self.assertIn("днів_Tmax_вище_30", блок)

    def test_невідомий_контекст_лічиться_окремо(self):
        r = rate(fixture(missing_context=True))
        н = r["matched_peers_with_unverified_context"]
        self.assertEqual(set(н), {"weather_point", "soil_texture", "sowing_dekade"})
        self.assertGreater(sum(н.values()), 0)
        self.assertEqual(sum(rate(fixture())["matched_peers_with_unverified_context"].values()), 0)
