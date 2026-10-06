# -*- coding: utf-8 -*-
"""Y2 validation for experimental Y1 physical-reference candidates.

Y2 is validation-only.  It does not select a canonical reference, estimate a
historical loss, attribute a cause, calculate money, or write product runtime
data.  Identifying target-level outputs stay in the supplied private work root;
tracked output is aggregate and privacy-safe.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import math
import os
import pathlib
import statistics
from collections import Counter
from datetime import datetime, timezone
from typing import Any


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
Y1_PATH = pathlib.Path(__file__).with_name("y1_candidate_references.py")
SCHEMA_VERSION = "fieldfactor.y2-time-respecting-validation/v1"
METHOD_VERSION = "Y2 time-respecting candidate validation v1"
SPLITS = (
    ("train_2021_2023_test_2024", 2023, 2024),
    ("train_2021_2024_test_2025", 2024, 2025),
    ("train_2021_2025_test_2026_completed", 2025, 2026),
)

spec = importlib.util.spec_from_file_location("fieldfactor_y1", Y1_PATH)
assert spec and spec.loader
y1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(y1)


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def quantile(values: list[float], fraction: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * fraction) - 1)]


def attach_spatial_groups(rows: list[dict[str, Any]], private_root: pathlib.Path) -> dict[str, Any]:
    """Attach private group IDs only to private in-memory rows.

    ``масив`` is an existing registry grouping, not a newly created spatial
    ontology.  Its labels never enter tracked output.
    """
    _, loaded = y1.y0.source_inventory(private_root)
    registry = loaded.get("field_registry") or []
    groups = {row.get(y1.y0.FIELD): row.get("масив") for row in registry}
    for row in rows:
        row["spatial_group"] = groups.get(row["field"])
    available = {str(row["spatial_group"]) for row in rows if row.get("spatial_group")}
    return {
        "state": "AVAILABLE" if available else "NOT_AVAILABLE",
        "grouping": "existing registry field massif",
        "groups_with_completed_rows": len(available),
        "contains_group_labels": False,
    }


def prior_chronic_low_state(target: dict[str, Any], rows: list[dict[str, Any]], cutoff: int) -> str:
    """A descriptive validation subgroup using information available at cutoff."""
    own = [r["yield_t_ha"] for r in rows if r["field"] == target["field"]
           and r["crop"] == target["crop"] and r["season"] <= cutoff]
    crop = [r["yield_t_ha"] for r in rows if r["crop"] == target["crop"] and r["season"] <= cutoff]
    if len(own) < 2 or len(crop) < y1.MIN_SUPPORT:
        return "INSUFFICIENT_PRIOR_SUPPORT"
    return ("CHRONIC_LOW_BY_PRIOR_YIELD_PROXY"
            if statistics.mean(own) < quantile(crop, 0.25)
            else "NOT_CHRONIC_LOW_BY_PRIOR_YIELD_PROXY")


def candidate_results(target: dict[str, Any], rows: list[dict[str, Any]], cutoff: int) -> list[dict[str, Any]]:
    return [method(target, rows, cutoff) for method in y1.METHODS]


def metric_summary(results: list[dict[str, Any]]) -> dict[str, Any]:
    """Summarize reference-vs-observed diagnostics without calling them loss truth."""
    established = [r for r in results if r["reference_t_ha"] is not None]
    errors = [r["reference_t_ha"] - r["observed_yield_t_ha"] for r in established]
    below_or_equal = sum(r["observed_yield_t_ha"] <= r["reference_t_ha"] for r in established)
    above = sum(r["observed_yield_t_ha"] > r["reference_t_ha"] for r in established)
    bands = []
    for row in established:
        iqr = row.get("uncertainty", {}).get("iqr_t_ha")
        if iqr is not None and iqr >= 0:
            bands.append(abs(row["observed_yield_t_ha"] - row["reference_t_ha"]) <= iqr)
    chronic = [r for r in established if r["chronic_low_state"] == "CHRONIC_LOW_BY_PRIOR_YIELD_PROXY"]
    return {
        "targets": len(results),
        "reference_established": len(established),
        "reference_not_established": len(results) - len(established),
        "reference_vs_observed_mae_t_ha": statistics.mean(abs(value) for value in errors) if errors else None,
        "reference_vs_observed_bias_t_ha": statistics.mean(errors) if errors else None,
        "upper_reference_calibration_proxy": {
            "observed_at_or_below_reference": below_or_equal,
            "observed_above_reference": above,
            "share_observed_at_or_below_reference": below_or_equal / len(established) if established else None,
            "meaning": "diagnostic only; observed yield is not an observed attainable counterfactual",
        },
        "uncertainty_iqr_proxy": {
            "applicable_targets": len(bands),
            "observed_within_reference_plus_minus_iqr": sum(bands),
            "coverage_share": sum(bands) / len(bands) if bands else None,
            "meaning": "cohort-IQR diagnostic, not a calibrated confidence interval",
        },
        "underperformance_signal_proxy": {
            "observed_below_reference": below_or_equal,
            "false_positive_rate": "NOT_OBSERVED_COUNTERFACTUAL",
            "false_negative_rate": "NOT_OBSERVED_COUNTERFACTUAL",
        },
        "chronic_low_field_proxy": {
            "established_targets": len(chronic),
            "mean_reference_minus_observed_t_ha": statistics.mean(
                r["reference_t_ha"] - r["observed_yield_t_ha"] for r in chronic
            ) if chronic else None,
            "meaning": "subgroup diagnostic; no causal or permanent-ceiling claim",
        },
        "fallback_distribution": dict(sorted(Counter(
            r["fallback_step"] for r in established
        ).items())),
        "direct_path_blockers": dict(sorted(Counter(
            r.get("direct_path_blocker") for r in results if r.get("direct_path_blocker")
        ).items())),
        "weather_complete_test_targets": sum(r["weather_complete"] for r in results),
    }


def evaluate_temporal_split(rows: list[dict[str, Any]], split_id: str, cutoff: int, test_season: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    targets = [row for row in rows if row["season"] == test_season]
    detailed: list[dict[str, Any]] = []
    by_method: dict[str, list[dict[str, Any]]] = {method_id: [] for method_id in y1.METHOD_SPECS}
    for target in targets:
        for result in candidate_results(target, rows, cutoff):
            result["observed_yield_t_ha"] = target["yield_t_ha"]
            result["weather_complete"] = target["weather_complete"]
            result["chronic_low_state"] = prior_chronic_low_state(target, rows, cutoff)
            result["validation_split"] = split_id
            result["training_cutoff"] = cutoff
            by_method[result["method_id"]].append(result)
            detailed.append(result)
    return {
        "split_id": split_id,
        "training_seasons_through": cutoff,
        "test_season": test_season,
        "random_shuffle_used": False,
        "target_count": len(targets),
        "methods": {method_id: metric_summary(results) for method_id, results in by_method.items()},
    }, detailed


def evaluate_spatial_holdout(rows: list[dict[str, Any]], cutoff: int, test_season: int) -> dict[str, Any]:
    """Auxiliary spatial test for candidates that can run without own history.

    The target group's rows are removed from training.  Own-history candidates
    are intentionally not evaluated here because withholding a field's prior
    observations asks a different estimand than their declared one.
    """
    groups = sorted({row.get("spatial_group") for row in rows if row.get("spatial_group")})
    if len(groups) < 2:
        return {"state": "NOT_AVAILABLE", "reason": "INSUFFICIENT_EXISTING_SPATIAL_GROUPS"}
    external_methods = (y1.type_crop_loo, y1.conditional_weather_physical)
    outputs: dict[str, list[dict[str, Any]]] = {
        "type_crop_loo_analogue": [],
        "conditional_weather_physical_upper": [],
    }
    target_count = 0
    for group in groups:
        targets = [row for row in rows if row["season"] == test_season and row.get("spatial_group") == group]
        training_rows = [row for row in rows if row.get("spatial_group") != group]
        for target in targets:
            target_count += 1
            for method in external_methods:
                result = method(target, training_rows, cutoff)
                result["observed_yield_t_ha"] = target["yield_t_ha"]
                result["weather_complete"] = target["weather_complete"]
                result["chronic_low_state"] = prior_chronic_low_state(target, training_rows, cutoff)
                outputs[result["method_id"]].append(result)
    return {
        "state": "AVAILABLE",
        "grouping": "existing registry field massif",
        "groups": len(groups),
        "test_targets": target_count,
        "target_group_excluded_from_training": True,
        "methods": {method_id: metric_summary(results) for method_id, results in outputs.items()},
        "scope": "auxiliary external-reference test; own-trajectory candidates excluded by declared estimand",
    }


def build_validation(private_root: pathlib.Path) -> tuple[dict[str, Any], dict[str, list[dict[str, Any]]]]:
    rows, inventory, type_source = y1.load_rows(private_root)
    spatial = attach_spatial_groups(rows, private_root)
    folds: list[dict[str, Any]] = []
    private_results: dict[str, list[dict[str, Any]]] = {}
    for split_id, cutoff, test_season in SPLITS:
        fold, details = evaluate_temporal_split(rows, split_id, cutoff, test_season)
        fold["spatial_holdout"] = evaluate_spatial_holdout(rows, cutoff, test_season)
        folds.append(fold)
        private_results[split_id] = details
    source_states = {role: {"state": value["state"], "sha256": value.get("sha256")}
                     for role, value in inventory.items()}
    return {
        "schema": SCHEMA_VERSION,
        "status": "VALIDATION / EXPERIMENTAL / NOT CANONICAL / NO MONEY",
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": y1.git_sha(),
        "method_version": METHOD_VERSION,
        "input_y0_snapshot": "y0-8da514d392c68dbd322a",
        "input_y1_method_version": y1.METHOD_VERSION,
        "source_states": {**source_states, "approved_field_type": type_source},
        "physical_units": "t/ha only; no money or price inputs",
        "spatial_group_source": spatial,
        "folds": folds,
        "limitations": [
            "Temporal splits are the primary proof; random row shuffle is never used.",
            "Reference-vs-observed errors are diagnostics, not observed counterfactual loss errors.",
            "False-positive and false-negative causal rates are not observable from factual yields alone.",
            "Y4 remains the Owner gate for canonical physical-reference choice; Y2 selects no winner.",
        ],
        "privacy": {"contains": "aggregate diagnostics and source hashes only", "does_not_contain": "field IDs, massif labels, raw yields, coordinates, geometries or target-level results"},
    }, private_results


def write_private(private_root: pathlib.Path, summary: dict[str, Any], details: dict[str, list[dict[str, Any]]]) -> pathlib.Path:
    root = private_root / "_АІК_звіт" / "validation" / "y2"
    root.mkdir(parents=True, exist_ok=True)
    write_json(root / "y2_validation_summary.json", summary)
    write_json(root / "y2_target_level_validation.json", details)
    return root


def write_tracked(output_dir: pathlib.Path, summary: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    write_json(output_dir / "Y2_VALIDATION_SUMMARY.json", summary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--write-private", action="store_true")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path)
    args = parser.parse_args(argv)
    root = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not root:
        print("NOT RUN: provide --private-root or FIELDFACTOR_WORK_ROOT")
        return 1
    try:
        summary, details = build_validation(pathlib.Path(root))
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}")
        return 1
    if args.write_private:
        write_private(pathlib.Path(root), summary, details)
    if args.tracked_output_dir:
        write_tracked(args.tracked_output_dir, summary)
    print("PASS: Y2 time-respecting validation")
    print(json.dumps({fold["split_id"]: fold["target_count"] for fold in summary["folds"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
