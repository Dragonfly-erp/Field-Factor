# -*- coding: utf-8 -*-
"""Experimental Y1 physical-reference candidates.

This validation producer deliberately does not calculate a canonical physical
gap, loss, money, cause, action response or Planning recommendation.  It reads
the same private source roles as Y0, writes identified target-level results
only under the supplied private root, and emits only aggregate privacy-safe
summaries when explicitly asked.

The candidates are comparative evidence for Y2/Y3/Y4.  Their inclusion in Git
does not select a FieldFactor canonical reference.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import math
import os
import pathlib
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from statistics import median
from typing import Any, Iterable


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
Y0_PATH = pathlib.Path(__file__).with_name("y0_factual_data_truth.py")
_spec = importlib.util.spec_from_file_location("fieldfactor_y0", Y0_PATH)
assert _spec and _spec.loader
y0 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = y0
_spec.loader.exec_module(y0)

SCHEMA_VERSION = "fieldfactor.y1-candidate-references/v1"
METHOD_VERSION = "Y1 experimental candidates v1"
FACTUAL_GRAIN = "FIELD × CROP × HARVEST SEASON"
MIN_SUPPORT = 3
MIN_TRAJECTORY_HISTORY = 2


METHOD_SPECS: dict[str, dict[str, Any]] = {
    "internal_loo_median": {
        "method_version": "v1",
        "target_quantity": "same-crop completed-yield internal comparator",
        "training_population": "completed factual yield rows only; same crop and target season where available",
        "target_exclusion": "all rows for target field are excluded from its comparator",
        "applicability": "crop cohorts with at least three non-target completed observations",
        "short_history_behavior": "does not require target history; broader crop pool fallback or REFERENCE_NOT_ESTABLISHED",
        "fallback": "same-crop broader completed pool, excluding target field",
        "uncertainty": "cohort IQR and support count",
        "missing_state": "REFERENCE_NOT_ESTABLISHED_INSUFFICIENT_SUPPORT",
        "provenance": "Y0 factual completed rows; no price input",
    },
    "own_field_trajectory": {
        "method_version": "v1",
        "target_quantity": "prior own-field same-crop completed-yield trajectory",
        "training_population": "completed rows for target field/crop from seasons strictly before target season",
        "target_exclusion": "target yield and any later season are excluded",
        "applicability": "field/crop histories with at least two earlier completed observations",
        "short_history_behavior": "REFERENCE_NOT_ESTABLISHED; no artificial zero residual",
        "fallback": "none; candidate stays unavailable rather than borrowing another estimand",
        "uncertainty": "prior-history IQR and support count",
        "missing_state": "REFERENCE_NOT_ESTABLISHED_SHORT_HISTORY",
        "provenance": "Y0 factual completed rows; no price input",
    },
    "conditional_seasonal_upper": {
        "method_version": "v1",
        "target_quantity": "same-crop, actual-season internal upper comparator (empirical P90)",
        "training_population": "weather-linked completed same-crop rows in target season where available",
        "target_exclusion": "all rows for target field are excluded from its cohort",
        "applicability": "weather-linked crop cohorts with at least three non-target completed observations",
        "short_history_behavior": "does not use target history; broader weather-linked crop pool fallback or REFERENCE_NOT_ESTABLISHED",
        "fallback": "same-crop broader completed weather-linked pool, excluding target field",
        "uncertainty": "cohort IQR, support count and explicit weather-link dependency",
        "missing_state": "REFERENCE_NOT_ESTABLISHED_WEATHER_OR_SUPPORT",
        "provenance": "Y0 factual rows plus weather linkage; not a persistent physical-ceiling model",
    },
}


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT,
                                       text=True, encoding="utf-8").strip()
    except (OSError, subprocess.CalledProcessError):
        return "UNKNOWN"


def sha256_json(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()


def numeric(value: Any) -> float | None:
    return y0.number(value)


def completed_rows(private_root: pathlib.Path) -> tuple[list[dict[str, Any]], dict[str, Any], dict[str, Any]]:
    """Load core factual rows only; Y1 never adds price as an eligibility input."""
    inventory, loaded = y0.source_inventory(private_root)
    missing_core = [role for role in ("field_registry", "yield_history")
                    if inventory[role]["state"] != "AVAILABLE"]
    if missing_core:
        raise FileNotFoundError("Y1 requires Y0 core factual sources: " + ", ".join(missing_core))
    weather = loaded.get("weather_season")
    weather_keys = {y0.row_key(row) for row in weather or []}
    rows: list[dict[str, Any]] = []
    for index, raw in enumerate(loaded["yield_history"], start=1):
        status, _ = y0.factual_status(raw)
        value = numeric(raw.get(y0.YIELD))
        if status != "COMPLETED" or value is None:
            continue
        rows.append({
            "source_row": index,
            "field": raw.get(y0.FIELD),
            "crop": raw.get(y0.CROP),
            "season": raw.get(y0.YEAR),
            "yield": value,
            "weather_linked": y0.row_key(raw) in weather_keys if weather is not None else False,
        })
    return rows, inventory, {"weather_available": weather is not None, "weather_keys": weather_keys}


def _groups(rows: Iterable[dict[str, Any]], key) -> dict[Any, list[dict[str, Any]]]:
    result: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        result[key(row)].append(row)
    return dict(result)


def _stats(values: list[float]) -> dict[str, float | None]:
    if not values:
        return {"median": None, "iqr": None, "p90": None}
    ordered = sorted(values)
    p90_index = max(0, math.ceil(0.90 * len(ordered)) - 1)
    lower = ordered[(len(ordered) - 1) // 4]
    upper = ordered[math.ceil(3 * len(ordered) / 4) - 1]
    return {"median": float(median(ordered)), "iqr": float(upper - lower), "p90": float(ordered[p90_index])}


def _result(method_id: str, target: dict[str, Any], training: list[dict[str, Any]],
            reference: float | None, fallback: str, missing_state: str | None,
            extra: dict[str, Any] | None = None) -> dict[str, Any]:
    values = [float(row["yield"]) for row in training]
    result: dict[str, Any] = {
        "method_id": method_id,
        "method_version": METHOD_SPECS[method_id]["method_version"],
        "target": {"field": target["field"], "crop": target["crop"], "season": target["season"],
                   "source_row": target["source_row"]},
        "target_excluded": True,
        "training_support": len(training),
        "reference_value_centner_per_hectare": reference,
        "uncertainty": _stats(values),
        "fallback": fallback,
        "missing_state": missing_state,
        "no_price_input": True,
    }
    if extra:
        result.update(extra)
    return result


def internal_loo(target: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    local = [row for row in rows if row["crop"] == target["crop"] and row["season"] == target["season"]
             and row["field"] != target["field"]]
    if len(local) >= MIN_SUPPORT:
        return _result("internal_loo_median", target, local, _stats([r["yield"] for r in local])["median"],
                       "TARGET_SEASON_CROP_COHORT", None)
    broad = [row for row in rows if row["crop"] == target["crop"] and row["field"] != target["field"]]
    if len(broad) >= MIN_SUPPORT:
        return _result("internal_loo_median", target, broad, _stats([r["yield"] for r in broad])["median"],
                       "BROADER_CROP_POOL", None)
    return _result("internal_loo_median", target, broad, None, "NONE",
                   "REFERENCE_NOT_ESTABLISHED_INSUFFICIENT_SUPPORT")


def own_trajectory(target: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    history = [row for row in rows if row["field"] == target["field"] and row["crop"] == target["crop"]
               and row["season"] < target["season"]]
    if len(history) >= MIN_TRAJECTORY_HISTORY:
        return _result("own_field_trajectory", target, history,
                       _stats([r["yield"] for r in history])["median"], "PRIOR_OWN_FIELD_HISTORY", None)
    return _result("own_field_trajectory", target, history, None, "NONE",
                   "REFERENCE_NOT_ESTABLISHED_SHORT_HISTORY")


def conditional_seasonal_upper(target: dict[str, Any], rows: list[dict[str, Any]],
                               weather_available: bool) -> dict[str, Any]:
    if not weather_available or not target["weather_linked"]:
        return _result("conditional_seasonal_upper", target, [], None, "NONE",
                       "REFERENCE_NOT_ESTABLISHED_WEATHER_UNAVAILABLE",
                       {"weather_dependency": "UNAVAILABLE"})
    local = [row for row in rows if row["weather_linked"] and row["crop"] == target["crop"]
             and row["season"] == target["season"] and row["field"] != target["field"]]
    if len(local) >= MIN_SUPPORT:
        return _result("conditional_seasonal_upper", target, local,
                       _stats([r["yield"] for r in local])["p90"], "TARGET_SEASON_WEATHER_LINKED_CROP_COHORT", None,
                       {"weather_dependency": "AVAILABLE"})
    broad = [row for row in rows if row["weather_linked"] and row["crop"] == target["crop"]
             and row["field"] != target["field"]]
    if len(broad) >= MIN_SUPPORT:
        return _result("conditional_seasonal_upper", target, broad,
                       _stats([r["yield"] for r in broad])["p90"], "BROADER_WEATHER_LINKED_CROP_POOL", None,
                       {"weather_dependency": "AVAILABLE"})
    return _result("conditional_seasonal_upper", target, broad, None, "NONE",
                   "REFERENCE_NOT_ESTABLISHED_WEATHER_OR_SUPPORT", {"weather_dependency": "AVAILABLE"})


def build_candidates(private_root: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows, inventory, weather = completed_rows(private_root)
    results: list[dict[str, Any]] = []
    for target in rows:
        results.extend((internal_loo(target, rows), own_trajectory(target, rows),
                        conditional_seasonal_upper(target, rows, weather["weather_available"])))
    method_summary: dict[str, dict[str, Any]] = {}
    for method_id in METHOD_SPECS:
        subset = [result for result in results if result["method_id"] == method_id]
        method_summary[method_id] = {
            "specification": METHOD_SPECS[method_id],
            "targets": len(subset),
            "reference_established": sum(1 for result in subset if result["reference_value_centner_per_hectare"] is not None),
            "missing_states": dict(sorted(Counter(result["missing_state"] for result in subset
                                                    if result["missing_state"]).items())),
            "fallbacks": dict(sorted(Counter(result["fallback"] for result in subset).items())),
            "support": {"min": min((result["training_support"] for result in subset), default=0),
                        "max": max((result["training_support"] for result in subset), default=0)},
        }
    source_hashes = {role: node.get("sha256") for role, node in inventory.items()}
    identity = sha256_json({"schema": SCHEMA_VERSION, "source_hashes": source_hashes})[:20]
    snapshot = {
        "schema": SCHEMA_VERSION,
        "status": "VALIDATION / EXPERIMENTAL CANDIDATES / NOT CANONICAL METHOD / NO MONEY / NO RAW PRIVATE DATA",
        "snapshot_id": "y1-" + identity,
        "snapshot_identity_meaning": "input source hashes plus Y1 schema; code SHA and method version identify implementation revision",
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": git_sha(),
        "method_version": METHOD_VERSION,
        "input_y0_snapshot": "y0-8da514d392c68dbd322a",
        "factual_grain": FACTUAL_GRAIN,
        "completed_physical_targets": len(rows),
        "weather_linked_completed_targets": sum(1 for row in rows if row["weather_linked"]),
        "source_states": {role: {"state": node["state"], "sha256": node.get("sha256")}
                          for role, node in inventory.items()},
        "price_is_input": False,
        "legacy_comparators": {"legacy_80_percent": "comparison baseline only", "p90": "comparison baseline/candidate statistic only"},
        "methods": method_summary,
        "warnings": [
            "These experimental references do not establish factual counterfactual yield or causal loss.",
            "Conditional seasonal upper candidate is weather-link dependent and is not a persistent physical-ceiling model.",
            "No candidate has been selected as canonical; Y4 is the Owner decision gate.",
        ],
    }
    return snapshot, results


def write_json(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_private(private_root: pathlib.Path, snapshot: dict[str, Any], results: list[dict[str, Any]]) -> pathlib.Path:
    target = private_root / "_АІК_звіт" / "validation" / "y1" / snapshot["snapshot_id"]
    write_json(target / "candidate_results.json", results)
    write_json(target / "snapshot_metadata.json", snapshot)
    return target


def write_tracked(output_dir: pathlib.Path, snapshot: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    tracked = dict(snapshot)
    tracked["privacy"] = {
        "contains": "aggregate candidate counts, source hashes and method specifications only",
        "does_not_contain": "field IDs, raw yields, geometries, operation rows, private paths or target-level candidates",
    }
    write_json(output_dir / "Y1_CANDIDATE_SUMMARY.json", tracked)
    write_json(output_dir / "Y1_METHOD_SPECS.json", METHOD_SPECS)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run experimental FieldFactor Y1 candidate references.")
    parser.add_argument("--private-root", help="private work root containing authoritative factual inputs")
    parser.add_argument("--write-private", action="store_true", help="write identified target-level candidates under private root")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path, help="write aggregate privacy-safe candidate output")
    args = parser.parse_args(argv)
    private_root_value = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not private_root_value:
        print("NOT RUN: provide --private-root or FIELDFACTOR_WORK_ROOT")
        return 1
    try:
        snapshot, results = build_candidates(pathlib.Path(private_root_value))
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print("FAIL: {}".format(exc))
        return 1
    if args.write_private:
        write_private(pathlib.Path(private_root_value), snapshot, results)
    if args.tracked_output_dir:
        write_tracked(args.tracked_output_dir, snapshot)
    print("PASS: Y1 experimental snapshot {}".format(snapshot["snapshot_id"]))
    print(json.dumps({method: {"targets": node["targets"], "established": node["reference_established"]}
                      for method, node in snapshot["methods"].items()}, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
