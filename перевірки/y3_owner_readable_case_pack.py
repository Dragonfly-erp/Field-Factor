# -*- coding: utf-8 -*-
"""Private Y3 real-case pack for reviewing experimental physical references.

The producer deliberately keeps every selected field identity and observed yield
outside Git.  The tracked companion contains only aggregate case availability.
Y3 compares candidates; it does not select a canonical reference, infer causes,
prescribe action, or calculate money.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import pathlib
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("fieldfactor_y1", pathlib.Path(__file__).with_name("y1_candidate_references.py"))
assert _spec and _spec.loader
y1 = importlib.util.module_from_spec(_spec)
sys.modules[_spec.name] = y1
_spec.loader.exec_module(y1)
y0 = y1.y0

SCHEMA_VERSION = "fieldfactor.y3-owner-readable-case-pack/v1"
CASE_TYPES = (
    "FAVOURABLE_RAPESEED_SEASON_UNDERPERFORMANCE",
    "ONE_CROP_OBSERVATION",
    "CHRONICALLY_WEAK_FIELD",
    "COMPLETED_YIELD_WITHOUT_PRICE",
    "UNFINISHED_SEASON",
    "DEEP_PROFILE_FIELD",
    "HISTORY_ONLY_FIELD",
)


def digest(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def git_sha() -> str:
    try:
        import subprocess
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True, encoding="utf-8").strip()
    except Exception:
        return "UNKNOWN"


def private_rows(private_root: pathlib.Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    completed, _, _ = y1.load_rows(private_root)
    _, loaded = y0.source_inventory(private_root)
    factual = []
    for source_row, raw in enumerate(loaded["yield_history"], 1):
        status, _ = y0.factual_status(raw)
        factual.append({
            "field": raw.get(y0.FIELD), "crop": raw.get(y0.CROP), "season": raw.get(y0.YEAR),
            "source_row": source_row, "status": status,
            "yield_t_ha": (y0.number(raw.get(y0.YIELD)) or 0.0) / 10.0,
        })
    return completed, factual


def target_key(row: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    return (row["field"], row["crop"], row["season"], row["source_row"])


def candidate_views(results: list[dict[str, Any]]) -> dict[tuple[Any, Any, Any, Any], dict[str, dict[str, Any]]]:
    views: dict[tuple[Any, Any, Any, Any], dict[str, dict[str, Any]]] = defaultdict(dict)
    for item in results:
        target = item["target"]
        key = (target["field"], target["crop"], target["season"], target["source_row"])
        views[key][item["method_id"]] = item
    return views


def case_view(item: dict[str, Any] | None) -> dict[str, Any]:
    if not item:
        return {"state": "NOT_AVAILABLE", "reason": "NO_COMPLETED_CANDIDATE_FOR_FACTUAL_ROW"}
    reference = item.get("reference_t_ha")
    return {
        "state": "REFERENCE_AVAILABLE" if reference is not None else "REFERENCE_NOT_ESTABLISHED",
        "reference_t_ha": reference,
        "candidate_status": item.get("candidate_status"),
        "fallback_step": item.get("fallback_step"),
        "support": item.get("training_support"),
        "uncertainty": item.get("uncertainty"),
        "direct_path_blocker": item.get("direct_path_blocker"),
        "missing_reason": item.get("missing_reason"),
    }


def owner_case(case_type: str, row: dict[str, Any], views: dict[str, dict[str, Any]], *, selection_note: str, factual_status: str = "COMPLETED") -> dict[str, Any]:
    factual = {
        "crop": row.get("crop"), "harvest_season": row.get("season"), "result_status": factual_status,
        "observed_yield_t_ha": row.get("yield_t_ha") if factual_status == "COMPLETED" else None,
        "price_state": "NOT_BOUND_TO_Y0_PHYSICAL_FACT" if factual_status == "COMPLETED" else "NOT_APPLICABLE",
    }
    return {
        "case_type": case_type,
        "selection_note": selection_note,
        "private_target_identity": {"field": row.get("field"), "source_row": row.get("source_row")},
        "FACT": factual,
        "INTERNAL_ANALOG_VIEW": case_view(views.get("type_crop_loo_analogue")),
        "OWN_TRAJECTORY_VIEW": case_view(views.get("partial_pooled_own_field_trajectory")),
        "CONDITIONAL_REFERENCE_VIEW": case_view(views.get("conditional_weather_physical_upper")),
        "UNCERTAINTY": "Candidate support and neighbour/pool spread are shown per view; they are not calibrated confidence intervals.",
        "ALTERNATIVE_EXPLANATIONS": [
            "A reference comparison does not identify a causal mechanism.",
            "Observed field context and operation coverage can be partial or unavailable.",
            "Persistent soil texture is context only; it is not historical causal proof.",
        ],
        "LIMIT_OF_CLAIM": "Experimental comparison only: no canonical physical gap, loss, cause, action, price or money claim.",
    }


def _first(rows: list[dict[str, Any]], predicate) -> dict[str, Any] | None:
    candidates = [row for row in rows if predicate(row)]
    return sorted(candidates, key=lambda row: (str(row.get("crop")), row.get("season") or 0, str(row.get("field"))))[0] if candidates else None


def select_cases(completed: list[dict[str, Any]], factual: list[dict[str, Any]], views_by_target) -> dict[str, dict[str, Any] | None]:
    by_field_crop: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
    by_crop_season: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
    by_field: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for row in completed:
        by_field_crop[(row["field"], row["crop"])].append(row)
        by_crop_season[(row["crop"], row["season"])].append(row)
        by_field[row["field"]].append(row)

    def conditional_gap(row):
        conditional = views_by_target.get(target_key(row), {}).get("conditional_weather_physical_upper", {})
        reference = conditional.get("reference_t_ha")
        return (reference - row["yield_t_ha"]) if reference is not None else None

    rapeseed = [r for r in completed if "ріпак" in str(r["crop"]).casefold() and conditional_gap(r) is not None and conditional_gap(r) > 0 and r.get("weather_complete")]
    favourable = max(rapeseed, key=conditional_gap) if rapeseed else None
    one_observation = _first(completed, lambda r: len(by_field_crop[(r["field"], r["crop"])]) == 1)

    chronic = None
    chronic_candidates = []
    for field, own in by_field.items():
        if len(own) < 3:
            continue
        relative = []
        for row in own:
            peers = [p["yield_t_ha"] for p in by_crop_season[(row["crop"], row["season"])] if p["field"] != field]
            if peers:
                relative.append(row["yield_t_ha"] < sorted(peers)[len(peers)//2])
        if len(relative) >= 3 and all(relative):
            chronic_candidates.append((field, own))
    if chronic_candidates:
        chronic = sorted(chronic_candidates, key=lambda pair: str(pair[0]))[0][1][-1]

    completed_no_price = _first(completed, lambda r: True)
    unfinished = _first(factual, lambda r: r["status"] == "UNFINISHED")
    deep_profile = _first(completed, lambda r: bool(r.get("physical_context")))
    history_only = _first(completed, lambda r: not bool(r.get("physical_context")))
    return {
        CASE_TYPES[0]: favourable, CASE_TYPES[1]: one_observation, CASE_TYPES[2]: chronic,
        CASE_TYPES[3]: completed_no_price, CASE_TYPES[4]: unfinished, CASE_TYPES[5]: deep_profile,
        CASE_TYPES[6]: history_only,
    }


def build_case_pack(private_root: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    y1_snapshot, results = y1.build_candidates(private_root)
    completed, factual = private_rows(private_root)
    views_by_target = candidate_views(results)
    selected = select_cases(completed, factual, views_by_target)
    cases = []
    for case_type in CASE_TYPES:
        row = selected[case_type]
        if row is None:
            cases.append({"case_type": case_type, "state": "NOT_AVAILABLE_IN_CURRENT_SNAPSHOT", "reason": "NO_HONEST_MATCHING_FACTUAL_RECORD"})
            continue
        factual_status = row.get("status", "COMPLETED")
        row_views = views_by_target.get(target_key(row), {}) if factual_status == "COMPLETED" else {}
        notes = {
            CASE_TYPES[0]: "Completed rapeseed row with weather linkage and an experimental conditional reference above observed yield; 'favourable' is a selection proxy, not a causal claim.",
            CASE_TYPES[1]: "Field/crop has one completed observation; trajectory uncertainty and fallback are visible.",
            CASE_TYPES[2]: "Field has at least three completed observations each below its same-season/crop peer median; this is a descriptive persistence proxy only.",
            CASE_TYPES[3]: "Completed physical yield fact intentionally remains valid without a price attached to the row.",
            CASE_TYPES[4]: "Unfinished factual row is shown without candidate references and is not treated as completed yield.",
            CASE_TYPES[5]: "Completed target with source-linked persistent texture context; source card count is not a product-field count.",
            CASE_TYPES[6]: "Completed history target without source-linked deep-profile context; missing context does not become favourable evidence.",
        }
        cases.append(owner_case(case_type, row, row_views, selection_note=notes[case_type], factual_status=factual_status))
    counts = Counter("AVAILABLE" if case.get("FACT") else "NOT_AVAILABLE" for case in cases)
    pack = {
        "schema": SCHEMA_VERSION,
        "status": "VALIDATION / EXPERIMENTAL / NOT CANONICAL / PRIVATE CASE IDENTITIES",
        "case_pack_id": "y3-" + digest({"schema": SCHEMA_VERSION, "input_y1_snapshot": y1_snapshot["snapshot_id"]})[:20],
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(), "git_sha": git_sha(),
        "input_y1_snapshot": y1_snapshot["snapshot_id"], "input_y0_snapshot": y1_snapshot["input_y0_snapshot"],
        "case_types": list(CASE_TYPES), "availability": dict(counts),
        "boundaries": ["No canonical method is selected.", "No causal attribution, action, price, money or Planning output is produced.", "Y4 remains the Owner decision gate."],
    }
    return pack, cases


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_private(private_root: pathlib.Path, pack: dict[str, Any], cases: list[dict[str, Any]]) -> None:
    target = private_root / "_приватне" / "validation" / "y3" / pack["case_pack_id"]
    write_json(target / "case_pack_metadata.json", pack)
    write_json(target / "owner_readable_real_cases.json", cases)


def write_tracked(output: pathlib.Path, pack: dict[str, Any]) -> None:
    public = dict(pack)
    public["privacy"] = {"contains": "case-type availability and validation boundaries only", "does_not_contain": "field identifiers, observed yields, target-level references, geometry, raw source rows or private paths"}
    write_json(output / "Y3_CASE_PACK_STATUS.json", public)


def main(argv=None) -> int:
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
        pack, cases = build_case_pack(pathlib.Path(root))
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print("FAIL: {}".format(exc)); return 1
    if args.write_private:
        write_private(pathlib.Path(root), pack, cases)
    if args.tracked_output_dir:
        write_tracked(args.tracked_output_dir, pack)
    print("PASS: Y3 owner-readable private case pack {}".format(pack["case_pack_id"]))
    print(json.dumps(pack["availability"], ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
