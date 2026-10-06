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

SCHEMA_VERSION = "fieldfactor.y3-owner-readable-case-pack/v3"
PRODUCER_PATH = pathlib.Path(__file__)
VALIDATOR_TEST_PATH = pathlib.Path(__file__).with_name("test_y3_owner_readable_case_pack.py")
Y2_SUMMARY_RELATIVE = pathlib.Path("docs") / "validation" / "yield-reference" / "y2" / "Y2_VALIDATION_SUMMARY.json"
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


class InputIdentityMismatch(ValueError):
    """The Y0/Y1/Y2 chain this execution reads is not mutually consistent."""


def file_sha256(path: pathlib.Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def producer_identity() -> dict[str, Any]:
    """Exact code identity of the selector that produced a pack.

    A pack generated before the final selector correction must not be able to
    look current, so the producer bytes are named, not only the Git revision.
    """
    return {
        "producer_path": PRODUCER_PATH.relative_to(REPO_ROOT).as_posix(),
        "producer_sha256": file_sha256(PRODUCER_PATH),
        "validator_test_path": VALIDATOR_TEST_PATH.relative_to(REPO_ROOT).as_posix(),
        "validator_test_sha256": file_sha256(VALIDATOR_TEST_PATH),
        "git_sha": git_sha(),
    }


def y2_validation_identity(repo_root: pathlib.Path | None = None) -> dict[str, Any]:
    """Real identity of the merged Y2 validation that accompanies this pack.

    Y2 has no snapshot id of its own, so the strongest existing identity is the
    exact summary bytes plus the identities Y2 already publishes. Y2 is review
    provenance here; it never selects, ranks or weights a Y3 case.
    """
    path = (repo_root or REPO_ROOT) / Y2_SUMMARY_RELATIVE
    if not path.exists():
        raise InputIdentityMismatch("Y2 validation summary is missing: {}".format(Y2_SUMMARY_RELATIVE.as_posix()))
    summary = json.loads(path.read_text(encoding="utf-8"))
    return {
        "path": Y2_SUMMARY_RELATIVE.as_posix(),
        "summary_sha256": file_sha256(path),
        "schema": summary.get("schema"),
        "git_sha": summary.get("git_sha"),
        "method_version": summary.get("method_version"),
        "validator_sha256": summary.get("validator_sha256"),
        "input_y0_snapshot": summary.get("input_y0_snapshot"),
        "input_y1_method_version": summary.get("input_y1_method_version"),
        "role": "REVIEW_PROVENANCE_ONLY; Y2 does not select, rank or weight Y3 cases",
        "source_states": summary.get("source_states") or {},
    }


def input_identity_report(y1_snapshot: dict[str, Any], y2_identity: dict[str, Any]) -> dict[str, Any]:
    """Fail closed when the validation chain this pack claims is not the real one."""
    y0_used = y1_snapshot.get("input_y0_snapshot")
    y1_method = y1_snapshot.get("method_version")
    problems = []
    if y2_identity.get("input_y0_snapshot") != y0_used:
        problems.append("Y2 input_y0_snapshot {!r} != Y0 identity used by this execution {!r}".format(
            y2_identity.get("input_y0_snapshot"), y0_used))
    if y2_identity.get("input_y1_method_version") != y1_method:
        problems.append("Y2 input_y1_method_version {!r} != Y1 method identity {!r}".format(
            y2_identity.get("input_y1_method_version"), y1_method))
    # Reuse the existing non-identifying source fingerprints; never hash sources again here.
    compared = []
    y1_sources = y1_snapshot.get("source_states") or {}
    y2_sources = y2_identity.get("source_states") or {}
    for role in sorted(set(y1_sources) & set(y2_sources)):
        left, right = y1_sources[role], y2_sources[role]
        if not isinstance(left, dict) or not isinstance(right, dict):
            continue
        compared.append(role)
        if left.get("sha256") != right.get("sha256"):
            problems.append("source {!r} fingerprint differs between this execution and Y2".format(role))
    if problems:
        raise InputIdentityMismatch("INPUT_IDENTITY_MISMATCH: " + "; ".join(problems))
    return {
        "state": "CONSISTENT",
        "y0_snapshot": y0_used,
        "y1_method_version": y1_method,
        "y2_summary_sha256": y2_identity.get("summary_sha256"),
        "compared_source_roles": compared,
        "meaning": "Y0/Y1/Y2 identities this pack names were verified against each other before the pack was built.",
    }


def private_rows(private_root: pathlib.Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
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
    historical_yield_fields = {
        row["field"] for row in factual
        if row["status"] == "COMPLETED" and isinstance(row["season"], int) and 2021 <= row["season"] <= 2025
    }
    operation_fields = {row.get(y0.FIELD) for row in loaded.get("operations") or [] if row.get(y0.FIELD)}
    soil_fields = {row.get(y0.FIELD) for row in loaded.get("soil_context") or [] if row.get(y0.FIELD)}
    return completed, factual, {
        # This is the existing Y0 re-derived deep-profile population semantics:
        # completed historical yield history AND operation identity AND soil identity.
        "deep_profile_fields": historical_yield_fields & operation_fields & soil_fields,
        # A strict yield-history-only example must not silently carry either deeper
        # operations or soil context layer.
        "history_only_fields": historical_yield_fields - operation_fields - soil_fields,
        "price_records": loaded.get("prices") or [],
        "price_source_state": (_["prices"]["state"] if "prices" in _ else "MISSING"),
    }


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
        "price_state": row.get("price_state", "NOT_EVALUATED_FOR_THIS_CASE") if factual_status == "COMPLETED" else "NOT_APPLICABLE",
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


def applicable_price_records(row: dict[str, Any], price_records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Apply the existing PREPLANNING_GROSS same-crop price carrier requirements.

    This is used only to select a diagnostic no-price Y3 case. It is never a
    factual-yield or physical-reference eligibility gate.
    """
    required = ("культура", "ціна_грн_т", "дата", "джерело", "VAT_status", "price_basis")
    return [
        price for price in price_records
        if price.get("культура") == row.get("crop") and all(price.get(key) not in (None, "") for key in required)
    ]


def season_median(rows: list[dict[str, Any]]) -> float | None:
    values = sorted(float(row["yield_t_ha"]) for row in rows)
    return values[len(values) // 2] if values else None


def favourable_rapeseed_seasons(completed: list[dict[str, Any]]) -> set[tuple[Any, Any]]:
    """Farm-level descriptive selection context independent from target gaps."""
    rapeseed = [row for row in completed if "ріпак" in str(row["crop"]).casefold()]
    by_crop: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    by_crop_season: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
    for row in rapeseed:
        by_crop[row["crop"]].append(row)
        by_crop_season[(row["crop"], row["season"])].append(row)
    favourable = set()
    for crop, values in by_crop.items():
        crop_median = season_median(values)
        for key, season_rows in by_crop_season.items():
            if key[0] == crop and len(season_rows) >= 5 and crop_median is not None and (season_median(season_rows) or 0) >= crop_median:
                favourable.add(key)
    return favourable


def has_experimental_underperformance(row: dict[str, Any], views_by_target) -> bool:
    views = views_by_target.get(target_key(row), {})
    return any(
        view.get("reference_t_ha") is not None and float(view["reference_t_ha"]) > float(row["yield_t_ha"])
        for view in views.values()
        if view.get("method_id") in {"type_crop_loo_analogue", "partial_pooled_own_field_trajectory", "conditional_weather_physical_upper"}
    )


def select_cases(completed: list[dict[str, Any]], factual: list[dict[str, Any]], views_by_target, population_context: dict[str, Any] | None = None) -> dict[str, dict[str, Any] | None]:
    population_context = population_context or {"deep_profile_fields": set(), "history_only_fields": set(), "price_records": [], "price_source_state": "MISSING"}
    by_field_crop: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
    by_crop_season: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
    by_field: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for row in completed:
        by_field_crop[(row["field"], row["crop"])].append(row)
        by_crop_season[(row["crop"], row["season"])].append(row)
        by_field[row["field"]].append(row)

    favourable_context = favourable_rapeseed_seasons(completed)
    favourable = _first(completed, lambda r: (r["crop"], r["season"]) in favourable_context and has_experimental_underperformance(r, views_by_target))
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

    completed_no_price = _first(completed, lambda r: not applicable_price_records(r, population_context["price_records"]))
    if completed_no_price:
        completed_no_price = {**completed_no_price, "price_state": "NO_APPLICABLE_SAME_CROP_PRICE_WITH_REQUIRED_PROVENANCE"}
    unfinished = _first(factual, lambda r: r["status"] == "UNFINISHED")
    deep_profile = _first(completed, lambda r: r["field"] in population_context["deep_profile_fields"])
    history_only = _first(completed, lambda r: r["field"] in population_context["history_only_fields"])
    return {
        CASE_TYPES[0]: favourable, CASE_TYPES[1]: one_observation, CASE_TYPES[2]: chronic,
        CASE_TYPES[3]: completed_no_price, CASE_TYPES[4]: unfinished, CASE_TYPES[5]: deep_profile,
        CASE_TYPES[6]: history_only,
    }


def build_case_pack(private_root: pathlib.Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    y1_snapshot, results = y1.build_candidates(private_root)
    # Reproducibility identities are resolved before any case is selected, so an
    # inconsistent chain fails closed instead of producing a plausible pack.
    producer = producer_identity()
    y2_identity = y2_validation_identity()
    consistency = input_identity_report(y1_snapshot, y2_identity)
    completed, factual, population_context = private_rows(private_root)
    views_by_target = candidate_views(results)
    selected = select_cases(completed, factual, views_by_target, population_context)
    cases = []
    for case_type in CASE_TYPES:
        row = selected[case_type]
        if row is None:
            cases.append({"case_type": case_type, "state": "NOT_AVAILABLE_IN_CURRENT_SNAPSHOT", "reason": "NO_HONEST_MATCHING_FACTUAL_RECORD"})
            continue
        factual_status = row.get("status", "COMPLETED")
        row_views = views_by_target.get(target_key(row), {}) if factual_status == "COMPLETED" else {}
        notes = {
            CASE_TYPES[0]: "Completed rapeseed row in a farm-level favourable crop-season context (season median at least the crop history median) with an experimental reference above observed yield; favourable is descriptive, not causal proof.",
            CASE_TYPES[1]: "Field/crop has one completed observation; trajectory uncertainty and fallback are visible.",
            CASE_TYPES[2]: "Field has at least three completed observations each below its same-season/crop peer median; this is a descriptive persistence proxy only.",
            CASE_TYPES[3]: "Completed factual yield whose crop has no price record meeting the current same-crop, dated, sourced, VAT-status and basis provenance requirements. Price does not gate the physical fact.",
            CASE_TYPES[4]: "Unfinished factual row is shown without candidate references and is not treated as completed yield.",
            CASE_TYPES[5]: "Completed target from the existing deep-profile product population: historical yield history plus operation and soil source identity. Soil card count is not a product-field count.",
            CASE_TYPES[6]: "Completed yield-history target without either soil or operation context membership. Missing deeper context does not become favourable evidence.",
        }
        cases.append(owner_case(case_type, row, row_views, selection_note=notes[case_type], factual_status=factual_status))
    availability = {case["case_type"]: ("AVAILABLE" if case.get("FACT") else "NOT_AVAILABLE_IN_CURRENT_SNAPSHOT") for case in cases}
    # The id must change when the selector changes, so it is content-addressed
    # over every non-private reproducibility identity, not over the schema and
    # the Y1 snapshot alone.
    execution_identity = {
        "schema": SCHEMA_VERSION,
        "input_y0_snapshot": y1_snapshot["input_y0_snapshot"],
        "input_y1_snapshot": y1_snapshot["snapshot_id"],
        "input_y1_method_version": y1_snapshot.get("method_version"),
        "y2_summary_sha256": y2_identity.get("summary_sha256"),
        "y2_validator_sha256": y2_identity.get("validator_sha256"),
        "y3_producer_sha256": producer.get("producer_sha256"),
    }
    pack = {
        "schema": SCHEMA_VERSION,
        "status": "VALIDATION / EXPERIMENTAL / NOT CANONICAL / PRIVATE CASE IDENTITIES",
        "case_pack_id": "y3-" + digest(execution_identity)[:20],
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(), "git_sha": git_sha(),
        "producer_identity": producer,
        "input_y1_snapshot": y1_snapshot["snapshot_id"], "input_y0_snapshot": y1_snapshot["input_y0_snapshot"],
        "input_y1_method_version": y1_snapshot.get("method_version"),
        "y2_validation_identity": {k: v for k, v in y2_identity.items() if k != "source_states"},
        "input_identity_consistency": consistency,
        "execution_identity_inputs": sorted(execution_identity),
        "case_types": list(CASE_TYPES), "availability": availability,
        "readiness": "Y3_REPRODUCIBLE_INPUT_READY_FOR_Y4_REVIEW",
        "boundaries": ["No canonical method is selected.", "No causal attribution, action, price, money or Planning output is produced.", "Y4 remains the Owner decision gate.", "Y2 identity is review provenance; it does not select, rank or weight any Y3 case."],
    }
    return pack, cases


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def markdown_view(title: str, view: dict[str, Any]) -> list[str]:
    if view["state"] == "NOT_AVAILABLE":
        return [f"### {title}", f"Стан: {view['state']}; причина: {view['reason']}", ""]
    reference = "не встановлено" if view.get("reference_t_ha") is None else f"{view['reference_t_ha']:.2f} т/га"
    return [
        f"### {title}",
        f"Стан: {view['state']}; еталон: {reference}; шлях: {view.get('fallback_step') or '—'}; підтримка: {view.get('support') or 0}.",
        f"Невизначеність: {json.dumps(view.get('uncertainty'), ensure_ascii=False)}.",
        f"Обмеження шляху: {view.get('direct_path_blocker') or view.get('missing_reason') or '—'}.",
        "",
    ]


def owner_markdown(pack: dict[str, Any], cases: list[dict[str, Any]]) -> str:
    lines = [
        "# Y3 · Реальні кейси для перегляду Власником",
        "", f"Пакет: {pack['case_pack_id']}. Статус: експериментальна валідація; не канонічний метод.",
        "Цей файл приватний. Він не є розрахунком втрати, причини, рекомендації, ціни чи грошей.",
        "",
    ]
    for case in cases:
        lines.extend([f"## {case['case_type']}", ""])
        if not case.get("FACT"):
            lines.extend([f"Стан: {case['state']}. Причина: {case['reason']}.", ""])
            continue
        fact = case["FACT"]
        lines.extend([
            f"Приватна ідентичність поля: {case['private_target_identity']['field']}.",
            f"**Факт.** {fact['crop']}, сезон {fact['harvest_season']}, стан {fact['result_status']}; спостережений урожай: {fact['observed_yield_t_ha'] if fact['observed_yield_t_ha'] is not None else 'не завершено'} т/га.",
            f"**Чому відібрано.** {case['selection_note']}",
            "",
        ])
        lines.extend(markdown_view("Внутрішній аналог", case["INTERNAL_ANALOG_VIEW"]))
        lines.extend(markdown_view("Власна траєкторія", case["OWN_TRAJECTORY_VIEW"]))
        lines.extend(markdown_view("Умовний еталон", case["CONDITIONAL_REFERENCE_VIEW"]))
        lines.extend([
            f"**Невизначеність.** {case['UNCERTAINTY']}",
            "**Альтернативні пояснення.** " + " ".join(case["ALTERNATIVE_EXPLANATIONS"]),
            f"**Межа твердження.** {case['LIMIT_OF_CLAIM']}",
            "",
        ])
    return "\n".join(lines)


def write_private(private_root: pathlib.Path, pack: dict[str, Any], cases: list[dict[str, Any]]) -> None:
    target = private_root / "_приватне" / "validation" / "y3" / pack["case_pack_id"]
    write_json(target / "case_pack_metadata.json", pack)
    write_json(target / "owner_readable_real_cases.json", cases)
    (target / "owner_readable_real_cases.md").write_text(owner_markdown(pack, cases), encoding="utf-8")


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
