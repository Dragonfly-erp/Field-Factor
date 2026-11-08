# -*- coding: utf-8 -*-
"""Y0 factual data truth / reproducible snapshot validator.

This is validation code, not a yield-reference, loss, money or planning method.
It reads the private work root supplied by ``--private-root`` (or
``FIELDFACTOR_WORK_ROOT``), writes identifying row-level outputs only there,
and can write aggregate non-identifying summaries to a tracked documentation
directory when explicitly requested.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Iterable


REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
SCHEMA_VERSION = "fieldfactor.y0-factual-data-truth/v1"
METHOD_VERSION = "Y0 factual status, partial-source coverage and join-safety validation v2"

DATA_RELATIVE = pathlib.Path("_АІК_база") / "проміжне"
COMPOSITION_RELATIVE = pathlib.Path("_АІК_звіт") / "pipeline" / "params" / "склад_бази.json"

SOURCES = {
    "field_registry": (DATA_RELATIVE / "fields_all.json", "field registry, registry area and linkage flags", "CORE_REQUIRED"),
    "yield_history": (DATA_RELATIVE / "yields_all.json", "factual yield/result history", "CORE_REQUIRED"),
    "composition_parameter": (COMPOSITION_RELATIVE, "private dataset-composition parameter", "COMPOSITION_ACCEPTANCE"),
    "weather_season": (DATA_RELATIVE / "weather_season_all.json", "field-crop-season weather linkage", "OPTIONAL_DEPENDENT"),
    "operations": (DATA_RELATIVE / "agronomy.json", "partial agronomy operation journal", "OPTIONAL_DEPENDENT"),
    "soil_context": (DATA_RELATIVE / "soil_field.json", "laboratory/soil context cards", "OPTIONAL_DEPENDENT"),
    "protection_events": (DATA_RELATIVE / "protection_events.json", "protection event journal", "OPTIONAL_DEPENDENT"),
    "prices": (DATA_RELATIVE / "prices.json", "price records; not a physical eligibility gate", "OPTIONAL_DEPENDENT"),
}

FIELD = "field_id"
YEAR = "рік"
CROP = "культура"
YIELD = "врожайність_ц_га"
HARVEST_DATE = "дата_збирання"
REGISTRY_AREA = "площа_га"


def read_json(path: pathlib.Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_json(value: Any) -> str:
    return sha256_bytes(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                   separators=(",", ":")).encode("utf-8"))


def git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True,
            encoding="utf-8").strip()
    except (OSError, subprocess.CalledProcessError):
        return "UNKNOWN"


def validator_sha256() -> str:
    return sha256_bytes(pathlib.Path(__file__).read_bytes())


def temporal_coverage(role: str, value: Any) -> dict[str, Any]:
    """Return only aggregate, source-declared time coverage; never infer dates."""
    if role == "field_registry":
        return {"state": "NOT_APPLICABLE", "reason": "current registry snapshot has no time grain"}
    if role in {"yield_history", "weather_season", "operations", "protection_events"}:
        years = sorted({row.get(YEAR) for row in value if isinstance(row.get(YEAR), int)})
        if not years:
            return {"state": "NOT_DECLARED", "grain": "season"}
        return {"state": "PRESENT", "grain": "season", "min": years[0], "max": years[-1]}
    if role == "prices":
        dates = sorted(str(row.get("дата")) for row in value if row.get("дата"))
        return ({"state": "PRESENT", "grain": "as_of_date", "min": dates[0], "max": dates[-1]}
                if dates else {"state": "NOT_DECLARED", "grain": "as_of_date"})
    if role in {"soil_context", "composition_parameter"}:
        return {"state": "NOT_DECLARED", "reason": "source exposes no usable aggregate date field"}
    return {"state": "NOT_DECLARED"}


def source_inventory(private_root: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    inventory: dict[str, Any] = {}
    loaded: dict[str, Any] = {}
    for role, (relative, meaning, requirement) in SOURCES.items():
        path = private_root / relative
        if not path.exists():
            inventory[role] = {
                "logical_source": relative.as_posix(), "purpose": meaning,
                "requirement": requirement, "state": "MISSING", "record_count": None,
                "temporal_coverage": {"state": "NOT_AVAILABLE"},
            }
            continue
        raw = path.read_bytes()
        value = json.loads(raw.decode("utf-8"))
        loaded[role] = value
        inventory[role] = {
            "logical_source": relative.as_posix(),
            "purpose": meaning,
            "requirement": requirement,
            "state": "AVAILABLE",
            "sha256": sha256_bytes(raw),
            "source_modified_at_utc": datetime.fromtimestamp(
                path.stat().st_mtime, timezone.utc).isoformat(),
            "record_count": len(value) if isinstance(value, (list, dict)) else None,
            "read_method": "utf-8 JSON",
            "temporal_coverage": temporal_coverage(role, value),
        }
    return inventory, loaded


def number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# Перший сезон заявленої завершеної історії джерела (не поточний сезон).
HISTORY_START = 2021
CURRENT_SEASON_ENV = "FIELDFACTOR_CURRENT_SEASON"


def current_season(today: datetime | None = None) -> int:
    """Поточний сезон — рік урожаю, що триває: календарний рік (сезон названо роком збирання, crop year RMA).

    Не зашивається в код (СЕЗ-2): у 2027 поточним стає 2027 сам. Для відтворюваного прогону на знімку
    даних рік задається явно змінною середовища `FIELDFACTOR_CURRENT_SEASON`.
    """
    явно = os.environ.get(CURRENT_SEASON_ENV)
    if явно:
        return int(явно)
    return (today or datetime.now()).year


def _in_history(year: Any, current: int) -> bool:
    """Сезон завершеної історії: від HISTORY_START до поточного (не включно)."""
    return isinstance(year, int) and HISTORY_START <= year < current


def factual_status(row: dict[str, Any], current: int | None = None) -> tuple[str, list[str]]:
    """Classify one source yield record without inferring a crop failure."""
    warnings: list[str] = []
    current = current_season() if current is None else int(current)
    field, crop = row.get(FIELD), row.get(CROP)
    year = row.get(YEAR)
    value = number(row.get(YIELD))
    harvested = bool(row.get(HARVEST_DATE))
    if not field or not crop or not isinstance(year, int):
        return "UNKNOWN", ["missing_or_malformed_factual_identity_or_yield"]
    if row.get("documented_failure") or row.get("documented_zero_or_failure"):
        return "DOCUMENTED_ZERO_OR_FAILURE", ["explicit_documented_failure_evidence"]
    # The authoritative current-season source represents its open rows as null
    # yield plus no harvest date. That is unfinished-source semantics, not a
    # documented zero/failure and not an unknown factual result.
    if year == current and value is None and not harvested:
        return "UNFINISHED", ["current_season_null_without_final_harvest_evidence"]
    if value is None or value < 0:
        return "UNKNOWN", ["missing_or_malformed_factual_identity_or_yield"]
    if HISTORY_START <= year < current:
        if value > 0:
            if not harvested:
                warnings.append("historical_completed_value_has_no_harvest_date")
            return "COMPLETED", warnings
        # There is no documented failure flag in this source; numerical zero alone is not proof.
        return "UNKNOWN", ["historical_zero_has_no_documented_failure_evidence"]
    if year == current:
        if value > 0 and harvested:
            return "COMPLETED", warnings
        if value == 0 and not harvested:
            return "UNFINISHED", ["current_season_zero_without_final_harvest_evidence"]
        if value > 0:
            return "UNKNOWN", ["positive_current_season_value_without_harvest_evidence"]
        return "UNKNOWN", ["zero_current_season_has_harvest_date_without_failure_evidence"]
    if value > 0 and harvested:
        return "COMPLETED", warnings
    return "UNKNOWN", ["season_outside_declared_completed_history"]


def row_key(row: dict[str, Any]) -> tuple[Any, Any, Any]:
    return row.get(FIELD), row.get(CROP), row.get(YEAR)


def field_year_key(row: dict[str, Any]) -> tuple[Any, Any]:
    return row.get(FIELD), row.get(YEAR)


def grouped(rows: Iterable[dict[str, Any]], key) -> dict[Any, list[dict[str, Any]]]:
    result: dict[Any, list[dict[str, Any]]] = defaultdict(list)
    for item in rows:
        result[key(item)].append(item)
    return dict(result)


def assert_no_unexpected_multiplication(
    left_rows: Iterable[dict[str, Any]], right_rows: Iterable[dict[str, Any]], key,
    relationship: str,
) -> dict[str, int | str]:
    """Guard a factual one-to-one join; never materialize an expanding join."""
    left = list(left_rows)
    right_groups = grouped(right_rows, key)
    duplicate_right_keys = sum(1 for values in right_groups.values() if len(values) > 1)
    if relationship == "one_to_one" and duplicate_right_keys:
        raise ValueError("unexpected one-to-many join would expand factual yield grain")
    matched = sum(1 for value in left if key(value) in right_groups)
    return {
        "relationship": relationship,
        "left_rows": len(left),
        "right_rows": sum(len(v) for v in right_groups.values()),
        "matched_left": matched,
        "unmatched_left": len(left) - matched,
        "duplicate_right_keys": duplicate_right_keys,
        "row_multiplication": 0,
    }


def duplicate_summary(yields: list[dict[str, Any]]) -> dict[str, Any]:
    collisions = [values for values in grouped(yields, row_key).values() if len(values) > 1]
    exact = 0
    potential = 0
    for values in collisions:
        comparable = [
            (v.get(YIELD), v.get(HARVEST_DATE), v.get(FIELD), v.get(CROP), v.get(YEAR))
            for v in values
        ]
        if len(set(comparable)) == 1:
            exact += len(values) - 1
        else:
            potential += len(values) - 1
    field_year_crop_conflicts = sum(
        1 for values in grouped(yields, field_year_key).values()
        if len({v.get(CROP) for v in values}) > 1
    )
    return {
        "factual_grain": "FIELD × CROP × HARVEST SEASON",
        "source_rows": len(yields),
        "collision_grains": len(collisions),
        "exact_duplicate_rows": exact,
        "potential_duplicate_rows": potential,
        "identity_conflict_field_years": field_year_crop_conflicts,
        "resolution": "NO_SILENT_AGGREGATION",
    }


def join_summaries(yields: list[dict[str, Any]], weather: list[dict[str, Any]],
                   operations: list[dict[str, Any]], soil: list[dict[str, Any]],
                   protection: list[dict[str, Any]]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    weather_join = assert_no_unexpected_multiplication(yields, weather, row_key, "one_to_one")
    operations_by_field_year = grouped(operations, field_year_key)
    duplicate_operation_keys = sum(1 for values in operations_by_field_year.values() if len(values) > 1)
    if duplicate_operation_keys:
        raise ValueError("operation journal has duplicate field-season keys; factual join would multiply")
    operation_conflicts: list[dict[str, Any]] = []
    operation_matched = 0
    for y in yields:
        candidates = operations_by_field_year.get(field_year_key(y), [])
        if not candidates:
            continue
        operation_matched += 1
        if candidates[0].get(CROP) != y.get(CROP):
            operation_conflicts.append({
                "masked_case": "OP-CROP-CONFLICT-%03d" % (len(operation_conflicts) + 1),
                "year": y.get(YEAR),
                "type": "OPERATION_CROP_IDENTITY_CONFLICT",
                "resolution": "QUARANTINE_OPERATION_JOIN_KEEP_FACTUAL_YIELD",
            })
    soil_groups = grouped(soil, lambda value: value.get(FIELD))
    protection_groups = grouped(protection, row_key)
    protection_linked = sum(1 for y in yields if row_key(y) in protection_groups)
    joins = {
        "yield_to_weather": weather_join,
        "yield_to_operations": {
            "left_grain": "FIELD × CROP × HARVEST SEASON",
            "right_grain": "FIELD × SEASON",
            "expected_cardinality": "zero_or_one operation summary per field-season",
            "matched_left": operation_matched,
            "unmatched_left": len(yields) - operation_matched,
            "duplicate_right_keys": duplicate_operation_keys,
            "row_multiplication": 0,
            "quarantined_crop_identity_conflicts": len(operation_conflicts),
        },
        "yield_to_soil_context": {
            "left_grain": "FIELD × CROP × HARVEST SEASON",
            "right_grain": "FIELD × LAB_CARD",
            "expected_cardinality": "zero_or_many context cards; never materialized onto factual yield grain",
            "fields_with_context": len(soil_groups),
            "yield_rows_with_context": sum(1 for y in yields if y.get(FIELD) in soil_groups),
            "right_fields_with_multiple_cards": sum(1 for rows in soil_groups.values() if len(rows) > 1),
            "row_multiplication": 0,
        },
        "yield_to_protection": {
            "left_grain": "FIELD × CROP × HARVEST SEASON",
            "right_grain": "FIELD × CROP × SEASON × EVENT",
            "expected_cardinality": "zero_or_many events; aggregate-only future linkage",
            "yield_rows_with_exact_event_key": protection_linked,
            "right_keys_with_multiple_events": sum(1 for rows in protection_groups.values() if len(rows) > 1),
            "row_multiplication": 0,
        },
    }
    return joins, operation_conflicts


def missing_join(source_role: str, left_grain: str, right_grain: str) -> dict[str, Any]:
    return {
        "source_role": source_role,
        "source_state": "MISSING",
        "readiness": "UNAVAILABLE",
        "left_grain": left_grain,
        "right_grain": right_grain,
        "matched_left": None,
        "unmatched_left": None,
        "row_multiplication": 0,
        "meaning": "source missing; dependent claim is unavailable, factual yield rows are retained",
    }


def optional_join_summaries(
    yields: list[dict[str, Any]], weather: list[dict[str, Any]] | None,
    operations: list[dict[str, Any]] | None, soil: list[dict[str, Any]] | None,
    protection: list[dict[str, Any]] | None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Keep factual rows when context is absent; never call absence a valid join."""
    factual_grain = "FIELD × CROP × HARVEST SEASON"
    joins, conflicts = join_summaries(
        yields, weather or [], operations or [], soil or [], protection or [])
    if weather is None:
        joins["yield_to_weather"] = missing_join("weather_season", factual_grain, factual_grain)
    else:
        joins["yield_to_weather"].update({
            "source_role": "weather_season", "source_state": "AVAILABLE",
            "readiness": "READY" if joins["yield_to_weather"]["matched_left"] else "PRESENT_ZERO_MATCHES",
        })
    if operations is None:
        joins["yield_to_operations"] = missing_join("operations", factual_grain, "FIELD × SEASON")
        conflicts = []
    else:
        joins["yield_to_operations"].update({
            "source_role": "operations", "source_state": "AVAILABLE",
            "readiness": "READY" if joins["yield_to_operations"]["matched_left"] else "PRESENT_ZERO_MATCHES",
        })
    if soil is None:
        joins["yield_to_soil_context"] = missing_join("soil_context", factual_grain, "FIELD × LAB_CARD")
    else:
        joins["yield_to_soil_context"].update({
            "source_role": "soil_context", "source_state": "AVAILABLE",
            "readiness": "READY" if joins["yield_to_soil_context"]["yield_rows_with_context"] else "PRESENT_ZERO_MATCHES",
            "soil_cards": len(soil),
            "soil_source_identities": len(grouped(soil, lambda value: value.get(FIELD))),
        })
    if protection is None:
        joins["yield_to_protection"] = missing_join("protection_events", factual_grain, "FIELD × CROP × SEASON × EVENT")
    else:
        joins["yield_to_protection"].update({
            "source_role": "protection_events", "source_state": "AVAILABLE",
            "readiness": "READY" if joins["yield_to_protection"]["yield_rows_with_exact_event_key"] else "PRESENT_ZERO_MATCHES",
        })
    return joins, conflicts


def composition_populations() -> dict[str, Any]:
    manifest_path = REPO_ROOT / "docs" / "product" / "data" / "FIELDFACTOR_DATASET_COMPOSITION_MANIFEST_V1.json"
    manifest = read_json(manifest_path)
    return {name: node.get("count") for name, node in manifest["populations"].items()}


def build_snapshot(private_root: pathlib.Path) -> tuple[dict[str, Any], dict[str, Any]]:
    inventory, loaded = source_inventory(private_root)
    missing_core = [name for name, value in inventory.items()
                    if value["requirement"] == "CORE_REQUIRED" and value["state"] != "AVAILABLE"]
    if missing_core:
        raise FileNotFoundError("required Y0 core factual sources are unavailable: " + ", ".join(missing_core))
    yields = loaded["yield_history"]
    weather = loaded.get("weather_season")
    operations = loaded.get("operations")
    soil = loaded.get("soil_context")
    protection = loaded.get("protection_events")
    fields = loaded["field_registry"]
    areas = {row.get(FIELD): row.get(REGISTRY_AREA) for row in fields}

    current = current_season()
    normalized_rows: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()
    warnings: Counter[str] = Counter()
    for index, raw in enumerate(yields, start=1):
        status, row_warnings = factual_status(raw)
        status_counts[status] += 1
        warnings.update(row_warnings)
        normalized_rows.append({
            "original_record_identity": "yields_all.json#%d" % index,
            "normalized_field_identity": raw.get(FIELD),
            "normalized_crop_identity": raw.get(CROP),
            "harvest_season": raw.get(YEAR),
            "result_status": status,
            "yield_value": raw.get(YIELD),
            "yield_unit": "centner_per_hectare",
            "yield_basis": "SOURCE_VALUE; moisture basis not declared at row level",
            "harvest_date": raw.get(HARVEST_DATE),
            "registry_area_ha": areas.get(raw.get(FIELD)),
            "source_provenance": "yield_history/yields_all.json",
            "warnings": row_warnings,
        })

    duplicates = duplicate_summary(yields)
    joins, conflicts = optional_join_summaries(yields, weather, operations, soil, protection)
    historical_completed = sum(
        1 for row in normalized_rows
        if row["result_status"] == "COMPLETED" and _in_history(row["harvest_season"], current)
    )
    completed_current = [row for row in normalized_rows
                         if row["harvest_season"] == current and row["result_status"] == "COMPLETED"]
    unfinished_current = [row for row in normalized_rows
                          if row["harvest_season"] == current and row["result_status"] == "UNFINISHED"]
    historical_fields = len({
        row["normalized_field_identity"] for row in normalized_rows
        if row["result_status"] == "COMPLETED" and _in_history(row["harvest_season"], current)
    })
    operation_fields = {row.get(FIELD) for row in operations or []}
    soil_source_identities = {row.get(FIELD) for row in soil or []}
    deep_profile_rederived = len({
        row["normalized_field_identity"] for row in normalized_rows
        if row["result_status"] == "COMPLETED" and _in_history(row["harvest_season"], current)
    } & operation_fields & soil_source_identities)
    populations = composition_populations()
    populations["total_product_fields_rederived"] = len(fields)
    populations["fields_with_yield_history_rederived"] = historical_fields
    populations["deep_profile_rederived"] = deep_profile_rederived
    populations["strict_all_season_operations_verification"] = (
        "delegated to existing source-required dataset-composition producer; "
        "not independently redefined by Y0"
    )
    source_hashes = {role: value.get("sha256") for role, value in inventory.items()}
    snapshot_identity = sha256_json({
        "schema": SCHEMA_VERSION, "sources": source_hashes,
    })[:20]
    for status in ("COMPLETED", "DOCUMENTED_ZERO_OR_FAILURE", "UNFINISHED", "UNKNOWN"):
        status_counts.setdefault(status, 0)
    snapshot = {
        "schema": SCHEMA_VERSION,
        "status": "VALIDATION / NOT CANONICAL METHOD / NO RAW PRIVATE DATA IN TRACKED OUTPUTS",
        "snapshot_id": "y0-" + snapshot_identity,
        "snapshot_identity_meaning": "input-source hashes plus Y0 schema; implementation revision is recorded separately",
        "calculated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_sha": git_sha(),
        "validator_sha256": validator_sha256(),
        "method_version": METHOD_VERSION,
        "period": {"completed_history": "%d-%d" % (HISTORY_START, current - 1), "partial_season": current},
        "sources": inventory,
        "composition_acceptance": {
            "source_state": inventory["composition_parameter"]["state"],
            "authority": "перевірки/склад_набору_даних.py --вимагати-джерело",
            "meaning": "composition guard is separate from core factual-row truth",
        },
        "populations": populations,
        "yield_status": {
            "counts": dict(sorted(status_counts.items())),
            "total_accounted_rows": len(normalized_rows),
            "current_season": current,
            "completed_history": historical_completed,
            "completed_current_season": len(completed_current),
            "unfinished_current_season": len(unfinished_current),
            "completed_current_season_by_crop": dict(sorted(Counter(
                row["normalized_crop_identity"] for row in completed_current).items())),
            "unfinished_current_season_by_crop": dict(sorted(Counter(
                row["normalized_crop_identity"] for row in unfinished_current).items())),
            "row_status_warnings": dict(sorted(warnings.items())),
        },
        "duplicates": duplicates,
        "joins": joins,
        "coverage": {
            "yield_rows": len(normalized_rows),
            "weather_source_state": inventory["weather_season"]["state"],
            "weather_rows": len(weather) if weather is not None else 0,
            "operations_source_state": inventory["operations"]["state"],
            "operation_rows": len(operations) if operations is not None else 0,
            "operation_source_identities": len(operation_fields),
            "soil_source_state": inventory["soil_context"]["state"],
            "soil_cards": len(soil) if soil is not None else 0,
            "soil_source_identities": len(soil_source_identities),
            "deep_profile_product_fields": populations["deep_profile"],
            "yield_rows_with_soil_context": joins["yield_to_soil_context"].get("yield_rows_with_context", 0),
            "soil_coverage_semantics": "soil cards/source identities are source-side records and are not the deep-profile product-field population",
            "protection_source_state": inventory["protection_events"]["state"],
            "protection_rows": len(protection) if protection is not None else 0,
            "price_source_state": inventory["prices"]["state"],
            "price_is_physical_eligibility_gate": False,
            "y1_completed_physical_rows_available": historical_completed + len(completed_current),
            "y1_weather_linked_completed_rows": (
                sum(1 for row in normalized_rows if row["result_status"] == "COMPLETED"
                    and row_key({FIELD: row["normalized_field_identity"], CROP: row["normalized_crop_identity"], YEAR: row["harvest_season"]})
                    in grouped(weather or [], row_key)) if weather is not None else 0),
            "y1_trajectory_history_readiness": "NOT_EVALUATED_BY_Y0",
            "y1_candidate_specific_requirements": "NOT_A_GLOBAL_ELIGIBILITY_GATE; inspect candidate dependencies separately",
            "paa_local_input_eligibility": "NOT_CALCULATED; factual availability only",
        },
        "units_and_area": {
            "yield_unit": "centner_per_hectare (source key: врожайність_ц_га)",
            "yield_basis": "source does not declare moisture basis at row level; no correction applied",
            "area_roles": {
                "registry_area": "fields_all.json / площа_га",
                "measured_contour_area": "not asserted by Y0",
                "eligible_analysis_area": "not calculated by Y0",
            },
        },
        "warnings": [
            "soil cards are context measurements; Y0 does not treat later soil sampling as historical soil state",
            "operation coverage is partial and a successful field join is not complete operation history",
            "price records are inventoried only and do not gate physical eligibility",
        ],
    }
    private_detail = {
        "snapshot": snapshot,
        "normalized_row_status": normalized_rows,
        "operation_join_conflicts": conflicts,
    }
    return snapshot, private_detail


def write_json(path: pathlib.Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def write_private(private_root: pathlib.Path, snapshot: dict[str, Any], detail: dict[str, Any]) -> pathlib.Path:
    target = private_root / "_АІК_звіт" / "validation" / "y0" / snapshot["snapshot_id"]
    write_json(target / "snapshot_metadata.json", snapshot)
    write_json(target / "normalized_row_status.json", detail["normalized_row_status"])
    write_json(target / "operation_join_conflicts.json", detail["operation_join_conflicts"])
    return target


def write_tracked(output_dir: pathlib.Path, snapshot: dict[str, Any]) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    public_snapshot = dict(snapshot)
    public_snapshot["privacy"] = {
        "contains": "aggregate counts, source hashes and logical source names only",
        "does_not_contain": "field IDs, geometries, raw yield/operation/lab rows or private paths",
    }
    write_json(output_dir / "Y0_INPUT_SNAPSHOT_MANIFEST.json", public_snapshot)
    write_json(output_dir / "Y0_ROW_STATUS_SUMMARY.json", public_snapshot["yield_status"])
    write_json(output_dir / "Y0_DUPLICATE_SUMMARY.json", public_snapshot["duplicates"])
    write_json(output_dir / "Y0_JOIN_CONFLICT_SUMMARY.json", public_snapshot["joins"])
    write_json(output_dir / "Y0_COVERAGE_ELIGIBILITY_SUMMARY.json", public_snapshot["coverage"])


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run FieldFactor Y0 factual data validation.")
    parser.add_argument("--private-root", help="private work root containing _АІК_база and _АІК_звіт")
    parser.add_argument("--write-private", action="store_true", help="write identifying details only under private root")
    parser.add_argument("--tracked-output-dir", type=pathlib.Path,
                        help="write aggregate non-identifying tracked summaries")
    args = parser.parse_args(argv)
    private_root_value = args.private_root or os.environ.get("FIELDFACTOR_WORK_ROOT")
    if not private_root_value:
        print("NOT RUN: provide --private-root or FIELDFACTOR_WORK_ROOT")
        return 1
    private_root = pathlib.Path(private_root_value)
    try:
        snapshot, detail = build_snapshot(private_root)
    except (FileNotFoundError, ValueError, json.JSONDecodeError) as exc:
        print("FAIL: {}".format(exc))
        return 1
    if args.write_private:
        write_private(private_root, snapshot, detail)
    if args.tracked_output_dir:
        write_tracked(args.tracked_output_dir, snapshot)
    print("PASS: Y0 factual snapshot {}".format(snapshot["snapshot_id"]))
    print(json.dumps({
        "current_season": snapshot["yield_status"]["current_season"],
        "completed_history": snapshot["yield_status"]["completed_history"],
        "completed_current_season": snapshot["yield_status"]["completed_current_season"],
        "unfinished_current_season": snapshot["yield_status"]["unfinished_current_season"],
        "unknown": snapshot["yield_status"]["counts"].get("UNKNOWN", 0),
        "join_conflicts": len(detail["operation_join_conflicts"]),
    }, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
