# -*- coding: utf-8 -*-
"""Y1 experimental physical-reference candidates; never a canonical method.

This validation-only producer has no price, money, loss, causal-attribution,
action-response or Planning calculation. Identified candidate rows are written
only below the supplied private work root. Tracked output is aggregate only.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import statistics
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from typing import Any, Callable

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fieldfactor_y0", pathlib.Path(__file__).with_name("y0_factual_data_truth.py"))
assert _spec and _spec.loader
y0 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = y0
_spec.loader.exec_module(y0)

SCHEMA_VERSION = "fieldfactor.y1-candidate-references/v2"
METHOD_VERSION = "Y1 experimental candidates v2"
SOURCE_UNIT = "centner_per_hectare"
AREA_ROLE = "registry_accounting_area_ha"
MIN_SUPPORT = 5
WEATHER_FEATURES = ("опади_сума_мм", "ET0_сума_мм", "дефіцит_вологи_мм", "радіація_сума_МДж")
TYPE_RELATIVE = pathlib.Path("_АІК_звіт") / "pipeline" / "out" / "screen_02.json"

METHOD_SPECS = {
    "empirical_same_season_crop_median": {"status":"BASELINE_ONLY", "estimand":"same-season/crop empirical median", "training":"completed same-season/crop rows excluding target field", "target_exclusion":"entire target field", "minimum_support":3, "missing":"INSUFFICIENT_SAME_SEASON_CROP_SUPPORT"},
    "type_crop_loo_analogue": {"status":"EXPERIMENTAL", "estimand":"internal type×crop analogue", "training":"completed type×crop rows excluding target field", "target_exclusion":"entire target field", "minimum_support":5, "fallback":"BROADER_CROP_POOL then REFERENCE_NOT_ESTABLISHED", "type_identity":"current approved producer only; absent/unmapped identity is never inferred"},
    "raw_own_field_trajectory": {"status":"BASELINE_ONLY", "estimand":"unshrunk prior own-field/crop median", "training":"only completed seasons before target", "target_exclusion":"target and future observations", "minimum_support":2, "missing":"INSUFFICIENT_OWN_HISTORY"},
    "partial_pooled_own_field_trajectory": {"status":"EXPERIMENTAL", "estimand":"prior own trajectory cautiously shrunk to prior internal crop/type pool", "training":"only seasons before target", "target_exclusion":"target and future observations", "pooling_rule":"own_weight=n/(n+3); n=1 remains strongly pooled", "minimum_pool_support":5, "fallback":"PRIOR_INTERNAL_ANALOGUE then REFERENCE_NOT_ESTABLISHED"},
    "empirical_same_season_crop_p90": {"status":"BASELINE_ONLY", "estimand":"same-season/crop empirical P90", "training":"completed same-season/crop rows excluding target field", "target_exclusion":"entire target field", "minimum_support":3, "warning":"not weather conditioning"},
    "conditional_weather_physical_upper": {"status":"EXPERIMENTAL", "estimand":"actual-weather nearest-neighbour upper comparator with persistent context where available", "weather_variables":list(WEATHER_FEATURES), "persistent_context":"source-linked USDA soil texture; unavailable context never removes a factual row", "training":"completed same-crop, weather-complete rows excluding target field", "target_exclusion":"entire target field", "minimum_support":5, "fallback":"BROADER_CROP_POOL → PRIOR_INTERNAL_ANALOGUE → EXTERNAL_SCENARIO_NOT_AVAILABLE → REFERENCE_NOT_ESTABLISHED", "uncertainty":"neighbour IQR and support count", "non_applicable":"missing weather features or insufficient support"},
}


def sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True, encoding="utf-8").strip()
    except (OSError, subprocess.CalledProcessError):
        return "UNKNOWN"


def q(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return float(ordered[max(0, math.ceil(fraction * len(ordered)) - 1)])


def stats(rows: list[dict[str, Any]]) -> dict[str, float | None]:
    values = [float(row["yield_t_ha"]) for row in rows]
    return {"median_t_ha": float(statistics.median(values)) if values else None,
            "p80_t_ha": q(values, .80), "p90_t_ha": q(values, .90),
            "iqr_t_ha": (q(values, .75) - q(values, .25)) if values else None}


def load_types(private_root: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    path = private_root / TYPE_RELATIVE
    if not path.exists():
        return {}, {"state": "MISSING", "logical_source": TYPE_RELATIVE.as_posix()}
    value = json.loads(path.read_text(encoding="utf-8"))
    types = {str(row.get("id")): row.get("band") for row in value.get("map", []) if row.get("id") and row.get("band")}
    return types, {"state": "AVAILABLE", "logical_source": TYPE_RELATIVE.as_posix(), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(), "approved_identity": "Screen 02 current field-type band", "typed_fields": len(types)}


def load_rows(private_root: pathlib.Path) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    inventory, loaded = y0.source_inventory(private_root)
    core = [role for role in ("field_registry", "yield_history") if inventory[role]["state"] != "AVAILABLE"]
    if core:
        raise FileNotFoundError("Y1 requires core factual sources: " + ", ".join(core))
    types, type_source = load_types(private_root)
    areas = {row.get(y0.FIELD): y0.number(row.get(y0.REGISTRY_AREA)) for row in loaded["field_registry"]}
    if types and not (set(types) & {str(field) for field in areas}):
        types = {}
        type_source["state"] = "UNMAPPED_TO_Y0_FIELD_IDS"
        type_source["reason"] = "no approved direct identity join; use broader-crop fallback"
    weather_by_key = {y0.row_key(row): row for row in loaded.get("weather_season") or []}
    soil_by_field = {row.get(y0.FIELD): row for row in loaded.get("soil_context") or []}
    rows: list[dict[str, Any]] = []
    for index, raw in enumerate(loaded["yield_history"], 1):
        status, _ = y0.factual_status(raw)
        value = y0.number(raw.get(y0.YIELD))
        if status != "COMPLETED" or value is None:
            continue
        weather = weather_by_key.get(y0.row_key(raw))
        features = {key: y0.number(weather.get(key)) if weather else None for key in WEATHER_FEATURES}
        field = raw.get(y0.FIELD)
        soil = soil_by_field.get(field) or {}
        rows.append({"field": field, "crop": raw.get(y0.CROP), "season": raw.get(y0.YEAR), "source_row": index,
                     "yield_source_c_ha": float(value), "yield_t_ha": float(value) / 10.0,
                     "area": areas.get(field), "field_type": types.get(str(field)),
                     "physical_context": soil.get("USDA_texture_переважна"), "weather": features,
                     "weather_complete": weather is not None and all(v is not None for v in features.values())})
    return rows, inventory, type_source


def train(rows: list[dict[str, Any]], target: dict[str, Any], predicate: Callable[[dict[str, Any]], bool], cutoff: int | None = None) -> list[dict[str, Any]]:
    return [row for row in rows if row["field"] != target["field"] and predicate(row) and (cutoff is None or row["season"] <= cutoff)]


def result(method: str, target: dict[str, Any], cohort: list[dict[str, Any]], reference: float | None, fallback: str, missing: str | None = None, **extra: Any) -> dict[str, Any]:
    tonnes = reference * target["area"] if reference is not None and target["area"] is not None else None
    candidate_status = extra.pop("candidate_status", "EXPERIMENTAL_NOT_CANONICAL")
    return {"method_id": method, "method_version": METHOD_VERSION, "candidate_status": candidate_status,
            "target_grain": "FIELD × CROP × HARVEST SEASON", "target": {"field": target["field"], "crop": target["crop"], "season": target["season"], "source_row": target["source_row"]},
            "target_field_completely_excluded": extra.pop("target_field_completely_excluded", True), "target_observation_excluded": True,
            "training_support": len(cohort), "training_cohort_class": extra.pop("training_cohort_class", None),
            "fallback_step": fallback, "reference_t_ha": reference, "reference_tonnes": tonnes, "area_role": AREA_ROLE,
            "tonnes_missing_reason": None if tonnes is not None else ("AREA_UNAVAILABLE" if reference is not None else "REFERENCE_UNAVAILABLE"),
            "source_unit": SOURCE_UNIT, "conversion": "1 t/ha = 10 ц/га", "uncertainty": stats(cohort), "missing_reason": missing,
            "provenance": "Y0 completed factual rows; no price input", **extra}


def same_season_median(target, rows, cutoff=None):
    cohort = train(rows, target, lambda r: r["crop"] == target["crop"] and r["season"] == target["season"], cutoff)
    return result("empirical_same_season_crop_median", target, cohort, stats(cohort)["median_t_ha"] if len(cohort) >= 3 else None, "BASELINE_ONLY", None if len(cohort) >= 3 else "INSUFFICIENT_SAME_SEASON_CROP_SUPPORT", training_cohort_class="same_season_crop")


def type_crop_loo(target, rows, cutoff=None):
    cohort = train(rows, target, lambda r: r["crop"] == target["crop"] and r["field_type"] == target["field_type"], cutoff) if target["field_type"] else []
    if len(cohort) >= MIN_SUPPORT:
        return result("type_crop_loo_analogue", target, cohort, stats(cohort)["median_t_ha"], "TYPE_CROP_ANALOGUE", training_cohort_class="type_x_crop", type_availability="AVAILABLE")
    broad = train(rows, target, lambda r: r["crop"] == target["crop"], cutoff)
    direct_blocker = "TYPE_IDENTITY_JOIN_UNAVAILABLE" if not target["field_type"] else "INSUFFICIENT_TYPE_CROP_SUPPORT"
    return result("type_crop_loo_analogue", target, broad, stats(broad)["median_t_ha"] if len(broad) >= MIN_SUPPORT else None, "BROADER_CROP_POOL" if len(broad) >= MIN_SUPPORT else "REFERENCE_NOT_ESTABLISHED", None if len(broad) >= MIN_SUPPORT else "INSUFFICIENT_CROP_SUPPORT", training_cohort_class="crop", type_availability="MISSING" if not target["field_type"] else "INSUFFICIENT_SUPPORT", direct_path_blocker=direct_blocker)


def own_history(target, rows, cutoff=None):
    return [r for r in rows if r["field"] == target["field"] and r["crop"] == target["crop"] and r["season"] < target["season"] and (cutoff is None or r["season"] <= cutoff)]


def raw_trajectory(target, rows, cutoff=None):
    cohort = own_history(target, rows, cutoff); enough = len(cohort) >= 2
    return result("raw_own_field_trajectory", target, cohort, stats(cohort)["median_t_ha"] if enough else None, "RAW_PRIOR_HISTORY", None if enough else "INSUFFICIENT_OWN_HISTORY", training_cohort_class="prior_own_field_crop", target_field_completely_excluded=False)


def pooled_trajectory(target, rows, cutoff=None):
    own = own_history(target, rows, cutoff)
    pool = train(rows, target, lambda r: r["crop"] == target["crop"] and r["season"] < target["season"] and (not target["field_type"] or r["field_type"] == target["field_type"]), cutoff)
    if not own:
        if len(pool) >= MIN_SUPPORT:
            return result("partial_pooled_own_field_trajectory", target, pool, stats(pool)["median_t_ha"], "PRIOR_INTERNAL_ANALOGUE", training_cohort_class="prior_type_x_crop_pool", own_history_support=0, pooling_weight=0.0, pooled_estimate_t_ha=stats(pool)["median_t_ha"], candidate_status="EXPERIMENTAL_FALLBACK", direct_path_blocker="NO_OWN_HISTORY", target_field_completely_excluded=False)
        return result("partial_pooled_own_field_trajectory", target, pool, None, "REFERENCE_NOT_ESTABLISHED", "NO_OWN_HISTORY_AND_INSUFFICIENT_POOL", training_cohort_class="prior_type_x_crop_pool", own_history_support=0, pooling_weight=0.0, pooled_estimate_t_ha=None, direct_path_blocker="NO_OWN_HISTORY", target_field_completely_excluded=False)
    if len(pool) < MIN_SUPPORT:
        return result("partial_pooled_own_field_trajectory", target, pool, None, "REFERENCE_NOT_ESTABLISHED", "INSUFFICIENT_POOL_SUPPORT", training_cohort_class="prior_type_x_crop_pool", own_history_support=len(own), pooling_weight=None, pooled_estimate_t_ha=None, target_field_completely_excluded=False)
    own_estimate, pool_estimate = stats(own)["median_t_ha"], stats(pool)["median_t_ha"]
    weight = len(own) / (len(own) + 3.0)
    return result("partial_pooled_own_field_trajectory", target, pool + own, weight * own_estimate + (1 - weight) * pool_estimate, "PARTIAL_POOLING", training_cohort_class="prior_type_x_crop_pool", own_history_estimate_t_ha=own_estimate, own_history_support=len(own), pooled_estimate_t_ha=pool_estimate, pooling_weight=weight, short_history_behavior="n=1 is strongly pooled; never zero residual or certain ceiling", target_field_completely_excluded=False)


def same_season_p90(target, rows, cutoff=None):
    cohort = train(rows, target, lambda r: r["crop"] == target["crop"] and r["season"] == target["season"], cutoff)
    return result("empirical_same_season_crop_p90", target, cohort, stats(cohort)["p90_t_ha"] if len(cohort) >= 3 else None, "BASELINE_ONLY", None if len(cohort) >= 3 else "INSUFFICIENT_SAME_SEASON_CROP_SUPPORT", training_cohort_class="same_season_crop")


def weather_distance(target, row, cohort):
    scores = []
    for key in WEATHER_FEATURES:
        values = [r["weather"][key] for r in cohort]
        spread = statistics.pstdev(values) if len(values) > 1 else 1.0
        scores.append(((target["weather"][key] - row["weather"][key]) / (spread or 1.0)) ** 2)
    return math.sqrt(sum(scores) / len(scores))


def conditional_weather_physical(target, rows, cutoff=None):
    common = dict(weather_variables=list(WEATHER_FEATURES), persistent_context="source-linked USDA soil texture where available; never a universal gate")
    if not target["weather_complete"]:
        analogue = type_crop_loo(target, rows, cutoff)
        established = analogue["reference_t_ha"] is not None
        return result("conditional_weather_physical_upper", target, [], analogue["reference_t_ha"], "PRIOR_INTERNAL_ANALOGUE" if established else "REFERENCE_NOT_ESTABLISHED", None if established else "EXTERNAL_SCENARIO_NOT_AVAILABLE", training_cohort_class="none", conditional_status="FALLBACK_PRIOR_INTERNAL_ANALOGUE" if established else "UNAVAILABLE", direct_path_blocker="CONDITIONAL_FEATURES_MISSING", **common)
    all_crop = train(rows, target, lambda r: r["crop"] == target["crop"] and r["weather_complete"], cutoff)
    same_context = [r for r in all_crop if target["physical_context"] and r["physical_context"] == target["physical_context"]]
    cohort, fallback = (same_context, "CONDITIONAL_WEATHER_PHYSICAL_CONTEXT") if len(same_context) >= MIN_SUPPORT else (all_crop, "BROADER_CROP_POOL")
    if len(cohort) < MIN_SUPPORT:
        analogue = type_crop_loo(target, rows, cutoff)
        established = analogue["reference_t_ha"] is not None
        return result("conditional_weather_physical_upper", target, [], analogue["reference_t_ha"], "PRIOR_INTERNAL_ANALOGUE" if established else "REFERENCE_NOT_ESTABLISHED", None if established else "EXTERNAL_SCENARIO_NOT_AVAILABLE", training_cohort_class="none", conditional_status="FALLBACK_PRIOR_INTERNAL_ANALOGUE" if established else "UNAVAILABLE", direct_path_blocker="INSUFFICIENT_CONDITIONAL_SUPPORT", **common)
    nearest = sorted(cohort, key=lambda r: weather_distance(target, r, cohort))[:MIN_SUPPORT]
    return result("conditional_weather_physical_upper", target, nearest, stats(nearest)["p80_t_ha"], fallback, training_cohort_class="weather_nearest_crop_x_physical_context" if fallback == "CONDITIONAL_WEATHER_PHYSICAL_CONTEXT" else "weather_nearest_crop", conditional_status="DIRECT_WEATHER_PHYSICAL" if fallback == "CONDITIONAL_WEATHER_PHYSICAL_CONTEXT" else "FALLBACK_WEATHER_CROP", type_availability="AVAILABLE" if target["field_type"] else "MISSING", physical_context_availability="AVAILABLE" if target["physical_context"] else "MISSING", **common)


METHODS = (same_season_median, type_crop_loo, raw_trajectory, pooled_trajectory, same_season_p90, conditional_weather_physical)


def path_accounting(method_id: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Expose intended direct path separately from fallback-established reference."""
    def count(step: str) -> int:
        return sum(r["reference_t_ha"] is not None and r["fallback_step"] == step for r in rows)
    unavailable = sum(r["reference_t_ha"] is None for r in rows)
    if method_id == "type_crop_loo_analogue":
        paths = {"direct_established": count("TYPE_CROP_ANALOGUE"), "broader_crop_fallback_established": count("BROADER_CROP_POOL")}
    elif method_id == "partial_pooled_own_field_trajectory":
        paths = {"direct_partial_pooling_established": count("PARTIAL_POOLING"), "prior_analogue_fallback_established": count("PRIOR_INTERNAL_ANALOGUE")}
    elif method_id == "conditional_weather_physical_upper":
        paths = {"direct_weather_physical_established": count("CONDITIONAL_WEATHER_PHYSICAL_CONTEXT"), "weather_crop_fallback_established": count("BROADER_CROP_POOL"), "prior_analogue_fallback_established": count("PRIOR_INTERNAL_ANALOGUE"), "external_scenario_fallback_established": count("EXTERNAL_SCENARIO")}
    else:
        paths = {"direct_established": sum(r["reference_t_ha"] is not None for r in rows)}
    established_by_path = sum(paths.values())
    return {"targets": len(rows), **paths, "reference_not_established": unavailable,
            "fallback_distribution": dict(sorted(Counter(r["fallback_step"] for r in rows if r["reference_t_ha"] is not None and r["fallback_step"] not in ("TYPE_CROP_ANALOGUE", "PARTIAL_POOLING", "CONDITIONAL_WEATHER_PHYSICAL_CONTEXT", "BASELINE_ONLY", "RAW_PRIOR_HISTORY")).items())),
            "path_counts_sum_to_targets": established_by_path + unavailable == len(rows)}


def build_candidates(private_root: pathlib.Path, training_cutoff: int | None = None):
    rows, inventory, type_source = load_rows(private_root)
    results = [method(target, rows, training_cutoff) for target in rows for method in METHODS]
    methods = {}
    for method_id in METHOD_SPECS:
        subset = [r for r in results if r["method_id"] == method_id]
        methods[method_id] = {"purpose": METHOD_SPECS[method_id], "targets": len(subset), "established": sum(r["reference_t_ha"] is not None for r in subset), "path_counts": path_accounting(method_id, subset), "direct_path_blockers": dict(sorted(Counter(r.get("direct_path_blocker") for r in subset if r.get("direct_path_blocker")).items())), "missing": dict(sorted(Counter(r["missing_reason"] for r in subset if r["missing_reason"] and r["reference_t_ha"] is None).items())), "fallbacks": dict(sorted(Counter(r["fallback_step"] for r in subset).items())), "support_range": {"min": min((r["training_support"] for r in subset), default=0), "max": max((r["training_support"] for r in subset), default=0)}}
    source_hashes = {role: value.get("sha256") for role, value in inventory.items()}
    snapshot = {"schema": SCHEMA_VERSION, "status": "VALIDATION / EXPERIMENTAL / NOT CANONICAL / NO MONEY", "snapshot_id": "y1-" + sha({"schema": SCHEMA_VERSION, "sources": source_hashes})[:20], "calculated_at_utc": datetime.now(timezone.utc).isoformat(), "git_sha": git_sha(), "method_version": METHOD_VERSION, "input_y0_snapshot": "y0-8da514d392c68dbd322a", "training_cutoff": training_cutoff, "physical_units": {"source": "ц/га", "normalized": "t/ha", "tonnes": "t using explicitly labelled registry/accounting area only"}, "source_states": {**{k: {"state": v["state"], "sha256": v.get("sha256")} for k,v in inventory.items()}, "approved_field_type": type_source}, "completed_targets": len(rows), "weather_complete_targets": sum(r["weather_complete"] for r in rows), "typed_targets": sum(bool(r["field_type"]) for r in rows), "physical_context_targets": sum(bool(r["physical_context"]) for r in rows), "price_is_input": False, "fallback_ladder": ["conditional reference", "broader crop pooling", "prior internal analogue", "EXTERNAL_SCENARIO_NOT_AVAILABLE", "REFERENCE_NOT_ESTABLISHED"], "methods": methods, "warnings": ["Candidate estimates are not factual counterfactuals, loss, cause or money.", "Legacy 80% and empirical P90 remain comparison baselines; Y4 selects no method automatically."]}
    return snapshot, results


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

def write_private(root, snapshot, results):
    target = root / "_АІК_звіт" / "validation" / "y1" / snapshot["snapshot_id"]; write_json(target / "snapshot_metadata.json", snapshot); write_json(target / "candidate_results.json", results)

def write_tracked(output, snapshot):
    output.mkdir(parents=True, exist_ok=True); public = dict(snapshot); public["privacy"] = {"contains":"aggregate counts, source hashes and specifications", "does_not_contain":"field IDs, raw yields, geometry, private paths or target-level results"}; write_json(output / "Y1_CANDIDATE_SUMMARY.json", public); write_json(output / "Y1_METHOD_SPECS.json", METHOD_SPECS)

def main(argv=None):
    parser = argparse.ArgumentParser(); parser.add_argument("--private-root"); parser.add_argument("--write-private", action="store_true"); parser.add_argument("--tracked-output-dir", type=pathlib.Path); parser.add_argument("--training-cutoff", type=int); args = parser.parse_args(argv); root = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not root: print("NOT RUN: provide --private-root or FIELDFACTOR_WORK_ROOT"); return 1
    try: snapshot, rows = build_candidates(pathlib.Path(root), args.training_cutoff)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc: print("FAIL: {}".format(exc)); return 1
    if args.write_private: write_private(pathlib.Path(root), snapshot, rows)
    if args.tracked_output_dir: write_tracked(args.tracked_output_dir, snapshot)
    print("PASS: Y1 experimental snapshot {}".format(snapshot["snapshot_id"])); print(json.dumps({k:v["established"] for k,v in snapshot["methods"].items()}, ensure_ascii=False, sort_keys=True)); return 0

if __name__ == "__main__": raise SystemExit(main())
