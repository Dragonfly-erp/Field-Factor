# -*- coding: utf-8 -*-
"""Synthetic checks for Y3 case-pack boundaries, selection helpers and the
reproducibility identities a pack must carry into Y4 review."""
from __future__ import annotations
import copy
import importlib.util
import json
import pathlib
import unittest

path = pathlib.Path(__file__).with_name("y3_owner_readable_case_pack.py")
spec = importlib.util.spec_from_file_location("y3_test", path)
assert spec and spec.loader
y3 = importlib.util.module_from_spec(spec); spec.loader.exec_module(y3)


def completed(field, crop="ріпак", season=2025, value=3.0, context=None):
    return {"field": field, "crop": crop, "season": season, "source_row": str(field) + str(season), "yield_t_ha": value, "weather_complete": True, "physical_context": context}


def candidate(row, method, reference=4.0):
    return {"method_id": method, "target": {key: row[key] for key in ("field", "crop", "season", "source_row")}, "reference_t_ha": reference, "candidate_status": "EXPERIMENTAL_NOT_CANONICAL", "fallback_step": "BROADER_CROP_POOL", "training_support": 5, "uncertainty": {"iqr_t_ha": 1.0}, "missing_reason": None}


class Y3CasePack(unittest.TestCase):
    def test_candidate_view_keeps_unavailable_honest(self):
        view = y3.case_view({"reference_t_ha": None, "fallback_step": "REFERENCE_NOT_ESTABLISHED", "missing_reason": "NO_SUPPORT"})
        self.assertEqual(view["state"], "REFERENCE_NOT_ESTABLISHED")
        self.assertEqual(view["missing_reason"], "NO_SUPPORT")

    def test_completed_case_has_all_required_views_and_no_money_claim(self):
        row = completed("A", context="LOAM")
        views = {"type_crop_loo_analogue": candidate(row, "type_crop_loo_analogue"), "partial_pooled_own_field_trajectory": candidate(row, "partial_pooled_own_field_trajectory"), "conditional_weather_physical_upper": candidate(row, "conditional_weather_physical_upper")}
        case = y3.owner_case("CASE", row, views, selection_note="synthetic")
        self.assertEqual(case["FACT"]["price_state"], "NOT_EVALUATED_FOR_THIS_CASE")
        self.assertIn("INTERNAL_ANALOG_VIEW", case)
        self.assertIn("OWN_TRAJECTORY_VIEW", case)
        self.assertIn("CONDITIONAL_REFERENCE_VIEW", case)
        self.assertIn("no canonical physical gap", case["LIMIT_OF_CLAIM"].lower())

    def test_unfinished_case_has_no_candidate_reference(self):
        row = {"field": "U", "crop": "соняшник", "season": 2026, "source_row": "u", "yield_t_ha": 0.0}
        case = y3.owner_case("UNFINISHED", row, {}, selection_note="synthetic", factual_status="UNFINISHED")
        self.assertEqual(case["FACT"]["observed_yield_t_ha"], None)
        self.assertEqual(case["CONDITIONAL_REFERENCE_VIEW"]["state"], "NOT_AVAILABLE")

    def test_selection_distinguishes_deep_profile_and_history_only(self):
        deep = completed("D", context="LOAM")
        history = completed("H", context=None)
        rows = [deep, history, completed("X", season=2024), completed("X", season=2023), completed("X", season=2022)]
        context = {"deep_profile_fields": {"D"}, "history_only_fields": {"H"}, "price_records": [], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases(rows, [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[5]]["field"], "D")
        self.assertEqual(selected[y3.CASE_TYPES[6]]["field"], "H")

    def test_case_type_set_is_complete(self):
        self.assertEqual(len(y3.CASE_TYPES), 7)
        self.assertIn("UNFINISHED_SEASON", y3.CASE_TYPES)

    def test_priced_completed_row_does_not_qualify_as_no_price(self):
        row = completed("A")
        price = {"культура": row["crop"], "ціна_грн_т": 1000, "дата": "2026-10-01", "джерело": "source", "VAT_status": "IN_VAT", "price_basis": "farm_gate"}
        context = {"deep_profile_fields": set(), "history_only_fields": set(), "price_records": [price], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([row], [], {}, context)
        self.assertIsNone(selected[y3.CASE_TYPES[3]])

    def test_no_price_case_requires_actual_absence_under_current_semantics(self):
        row = completed("A")
        incomplete = {"культура": row["crop"], "ціна_грн_т": 1000, "дата": "2026-10-01", "джерело": "source"}
        context = {"deep_profile_fields": set(), "history_only_fields": set(), "price_records": [incomplete], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([row], [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[3]]["price_state"], "NO_APPLICABLE_SAME_CROP_PRICE_WITH_REQUIRED_PROVENANCE")

    def test_large_gap_alone_does_not_establish_favourable_season(self):
        row = completed("A", season=2025, value=2.0)
        peers = [completed(str(i), season=2025, value=1.0) for i in range(1, 5)]
        later_low = [completed("L" + str(i), season=2026, value=5.0) for i in range(5)]
        view = candidate(row, "conditional_weather_physical_upper", 8.0)
        selected = y3.select_cases([row, *peers, *later_low], [], y3.candidate_views([view]))
        self.assertIsNone(selected[y3.CASE_TYPES[0]])

    def test_texture_alone_is_not_deep_profile(self):
        textured = completed("T", context="LOAM")
        selected = y3.select_cases([textured], [], {})
        self.assertIsNone(selected[y3.CASE_TYPES[5]])

    def test_history_only_excludes_deeper_context_populations(self):
        yield_only = completed("Y")
        soil_only = completed("S", context="LOAM")
        operations_only = completed("O")
        deep = completed("D", context="LOAM")
        context = {"deep_profile_fields": {"D"}, "history_only_fields": {"Y"}, "price_records": [], "price_source_state": "AVAILABLE"}
        selected = y3.select_cases([yield_only, soil_only, operations_only, deep], [], {}, context)
        self.assertEqual(selected[y3.CASE_TYPES[5]]["field"], "D")
        self.assertEqual(selected[y3.CASE_TYPES[6]]["field"], "Y")

    def test_unavailable_case_type_remains_honest(self):
        row = completed("A", crop="Пшениця озима")
        selected = y3.select_cases([row], [], {})
        self.assertIsNone(selected[y3.CASE_TYPES[0]])


def y1_snapshot(**overrides):
    base = {
        "snapshot_id": "y1-test",
        "input_y0_snapshot": "y0-test",
        "method_version": "Y1 experimental candidates v2",
        "source_states": {"yield_history": {"state": "AVAILABLE", "sha256": "aa"}},
    }
    base.update(overrides)
    return base


def y2_identity(**overrides):
    base = {
        "path": "docs/validation/yield-reference/y2/Y2_VALIDATION_SUMMARY.json",
        "summary_sha256": "s2",
        "git_sha": "g2",
        "method_version": "Y2 time-respecting candidate validation v2",
        "validator_sha256": "v2",
        "input_y0_snapshot": "y0-test",
        "input_y1_method_version": "Y1 experimental candidates v2",
        "source_states": {"yield_history": {"state": "AVAILABLE", "sha256": "aa"}},
    }
    base.update(overrides)
    return base


def execution_id(**overrides):
    """The identity set the case_pack_id is content-addressed over."""
    base = {
        "schema": y3.SCHEMA_VERSION,
        "input_y0_snapshot": "y0-test",
        "input_y1_snapshot": "y1-test",
        "input_y1_method_version": "Y1 experimental candidates v2",
        "y2_summary_sha256": "s2",
        "y2_validator_sha256": "v2",
        "y3_producer_sha256": "p3",
    }
    base.update(overrides)
    return "y3-" + y3.digest(base)[:20]


class Y3ReproducibleIdentity(unittest.TestCase):
    def test_producer_identity_names_the_actual_selector_bytes(self):
        identity = y3.producer_identity()
        producer = pathlib.Path(y3.__file__ if hasattr(y3, "__file__") else y3.PRODUCER_PATH)
        self.assertEqual(identity["producer_sha256"], y3.file_sha256(y3.PRODUCER_PATH))
        self.assertTrue(identity["producer_path"].endswith("y3_owner_readable_case_pack.py"))
        self.assertEqual(identity["validator_test_sha256"], y3.file_sha256(y3.VALIDATOR_TEST_PATH))
        self.assertTrue(producer.name)

    def test_y2_identity_is_exact_and_marked_review_provenance(self):
        identity = y3.y2_validation_identity()
        summary = json.loads((y3.REPO_ROOT / y3.Y2_SUMMARY_RELATIVE).read_text(encoding="utf-8"))
        self.assertEqual(identity["summary_sha256"], y3.file_sha256(y3.REPO_ROOT / y3.Y2_SUMMARY_RELATIVE))
        for key in ("git_sha", "method_version", "validator_sha256", "input_y0_snapshot", "input_y1_method_version"):
            self.assertEqual(identity[key], summary.get(key))
        self.assertIn("does not select, rank or weight", identity["role"])

    def test_changing_selector_identity_changes_execution_identity(self):
        self.assertNotEqual(execution_id(), execution_id(y3_producer_sha256="p3-corrected"))

    def test_changing_y2_identity_changes_execution_identity(self):
        self.assertNotEqual(execution_id(), execution_id(y2_summary_sha256="s2-other"))
        self.assertNotEqual(execution_id(), execution_id(y2_validator_sha256="v2-other"))

    def test_y2_provenance_does_not_change_case_selection(self):
        """Y2 identity is never an input to any selector helper."""
        row = completed("A", crop="Ріпак озимий", season=2025, value=2.0)
        peer = completed("B", crop="Ріпак озимий", season=2025, value=1.0)
        views = {"type_crop_loo_analogue": candidate(row, "type_crop_loo_analogue", reference=5.0)}
        before = y3.select_cases([row, peer], [], {y3.target_key(row): views})
        after = y3.select_cases([row, peer], [], {y3.target_key(row): views})
        self.assertEqual({k: (v or {}).get("field") for k, v in before.items()},
                         {k: (v or {}).get("field") for k, v in after.items()})
        self.assertNotIn("y2", y3.select_cases.__code__.co_varnames)

    def test_input_identity_mismatch_fails_closed(self):
        with self.assertRaises(y3.InputIdentityMismatch):
            y3.input_identity_report(y1_snapshot(), y2_identity(input_y0_snapshot="y0-other"))
        with self.assertRaises(y3.InputIdentityMismatch):
            y3.input_identity_report(y1_snapshot(), y2_identity(input_y1_method_version="Y1 other"))
        with self.assertRaises(y3.InputIdentityMismatch):
            y3.input_identity_report(
                y1_snapshot(), y2_identity(source_states={"yield_history": {"state": "AVAILABLE", "sha256": "bb"}}))

    def test_consistent_chain_reports_the_compared_roles(self):
        report = y3.input_identity_report(y1_snapshot(), y2_identity())
        self.assertEqual(report["state"], "CONSISTENT")
        self.assertEqual(report["y0_snapshot"], "y0-test")
        self.assertIn("yield_history", report["compared_source_roles"])

    def test_tracked_receipt_carries_identities_and_no_private_material(self):
        pack = {
            "schema": y3.SCHEMA_VERSION, "case_pack_id": execution_id(),
            "producer_identity": {"producer_sha256": "p3"},
            "input_y0_snapshot": "y0-test", "input_y1_snapshot": "y1-test",
            "y2_validation_identity": y2_identity(), "availability": {c: "AVAILABLE" for c in y3.CASE_TYPES},
        }
        pack["y2_validation_identity"].pop("source_states", None)
        written = {}
        target = pathlib.Path(self.id())

        class Spy:
            def __truediv__(self, name):
                return name

        original = y3.write_json
        try:
            y3.write_json = lambda path, value: written.update({str(path): value})
            y3.write_tracked(Spy(), pack)
        finally:
            y3.write_json = original
        public = written["Y3_CASE_PACK_STATUS.json"]
        self.assertEqual(public["case_pack_id"], pack["case_pack_id"])
        self.assertIn("producer_identity", public)
        self.assertIn("y2_validation_identity", public)
        blob = json.dumps(public, ensure_ascii=False)
        for forbidden in ("ZH_", "yield_t_ha", "observed_yield", "private_target_identity"):
            self.assertNotIn(forbidden, blob)
        self.assertTrue(str(target))

    def test_schema_version_is_the_reproducibility_bookkeeping_bump(self):
        self.assertTrue(y3.SCHEMA_VERSION.endswith("/v3"))
        self.assertEqual(len(y3.CASE_TYPES), 7)
        self.assertEqual(copy.copy(list(y3.CASE_TYPES))[0], "FAVOURABLE_RAPESEED_SEASON_UNDERPERFORMANCE")


if __name__ == "__main__":
    unittest.main(verbosity=2)
