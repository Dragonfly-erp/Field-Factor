"""Independent D1 arithmetic oracle. Not a production module or agronomic approval.

The fixture table is intentionally sparse. The caller must supply an explicit
comparison and context. No defaults are inherited from another farm or crop.
All returned calculation_status values are oracle diagnostics, NOT replacements
for the locked FieldFactor evidence/data-state coordinates.
"""
from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from statistics import median

VERSION = "d1-reference/2026-10-12.2"


def finite(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def unavailable(reason, data_state="METHOD_UNDEFINED"):
    return {"delta_y_t_ha": None, "calculation_status": reason,
            "data_state": data_state, "origin_type": "UNKNOWN_ORIGIN",
            "effect_evidence_class": "UNKNOWN_EFFECT", "evidence_strength": "UNASSESSED",
            "approval_state": "NOT_REVIEWED", "conflict_state": "UNASSESSED",
            "missing_reason": reason,
            "method_version": VERSION, "ledger_eligible": False}


def load_cards():
    payload = json.loads(Path(__file__).with_name("model_cards.json").read_text())
    return {m["id"]: m for m in payload["cards"]}


def lookup(model, context, action, basis):
    if model is None:
        return None, "NO_MODEL"
    if basis != model["basis"]:
        return None, "BIOLOGICAL_BASIS_MISMATCH"
    group = model["contexts"].get(context)
    if group is None:
        return None, "UNSUPPORTED_CONTEXT"
    if not isinstance(action, dict) or not action.get("genotype"):
        return None, "MISSING_ACTION_IDENTITY"
    for genotype, rate, value in group["rows"]:
        if (action.get("genotype"), action.get("rate")) == (genotype, rate):
            if finite(value) and value >= 0:
                return float(value), None
            return None, "INVALID_PARAMETER"
    return None, "UNSUPPORTED_EXACT_ARM"


def compare(model, a, b, context, basis, component, comparison_id,
            why_reference, *, purpose="SOURCE_SCENARIO", farm_id=None,
            actual_record_id=None, y0=None, transfer=None, future_base=None):
    """A-B: recorded-reference in S; candidate-baseline in F.

    SOURCE_SCENARIO reproduces a source table only. A farm estimate requires
    an upstream transfer-gate receipt, not just a matching country or crop.
    This oracle verifies receipt scope; it does NOT prove agronomic transfer.
    """
    if not comparison_id or not why_reference:
        return unavailable("UNREGISTERED_COMPARISON")
    if purpose not in ("SOURCE_SCENARIO", "HISTORICAL", "FUTURE"):
        return unavailable("INVALID_PURPOSE")
    if model is None:
        return unavailable("NO_MODEL")
    if not isinstance(a, dict) or not isinstance(b, dict):
        return unavailable("MISSING_ACTION_IDENTITY", "NOT_MEASURED")
    if component not in model["components"]:
        return unavailable("UNSUPPORTED_COMPONENT")
    if model["output_metric"] not in {"GRAIN_T_HA_SOURCE_BASIS", "SEED_T_HA_SOURCE_BASIS",
                                      "GRAIN_T_HA_14PCT", "GRAIN_RELATIVE_PERCENT",
                                      "SEED_RELATIVE_PERCENT", "SEED_T_DM_HA"}:
        return unavailable("NOT_A_PHYSICAL_YIELD_METRIC")
    if component == "RATE" and a.get("genotype") != b.get("genotype"):
        return unavailable("RATE_COMPARISON_ALSO_CHANGES_GENOTYPE")
    if component == "GENOTYPE" and a.get("rate") != b.get("rate"):
        return unavailable("GENOTYPE_COMPARISON_ALSO_CHANGES_RATE")
    va, ea = lookup(model, context, a, basis)
    vb, eb = lookup(model, context, b, basis)
    if ea or eb:
        return unavailable(ea or eb, "NOT_MEASURED" if (ea or eb) == "MISSING_ACTION_IDENTITY" else "BLOCKED")
    if purpose != "SOURCE_SCENARIO":
        if not farm_id:
            return unavailable("MISSING_TARGET_ADDRESS", "NOT_MEASURED")
        t = transfer or {}
        required = (t.get("farm_id") == farm_id and t.get("model_id") == model["id"]
                    and t.get("model_version") == model["version"]
                    and t.get("crop") == model["crop"] and t.get("gate_passed") is True
                    and t.get("receipt_id") and t.get("rationale")
                    and t.get("uncertainty_note") and t.get("quantity_compatibility"))
        if not required:
            return unavailable("TRANSFER_NOT_ADMITTED", "BLOCKED")
    group = model["contexts"][context]
    if purpose == "SOURCE_SCENARIO":
        scale = group.get("control_yield_t_ha", 0) / 100 if "RELATIVE_PERCENT" in model["output_metric"] else 1
        if not finite(scale) or scale <= 0:
            return unavailable("NO_SOURCE_ABSOLUTE_SCALE", "NOT_MEASURED")
        delta = (va - vb) * scale
        origin, evidence, scale_role = "DERIVED_CALCULATION", "NOT_APPLICABLE", "SOURCE_TABLE_SCALE_ONLY"
    elif purpose == "HISTORICAL":
        if not actual_record_id:
            return unavailable("ACTUAL_PRACTICE_NOT_RECORDED", "NOT_MEASURED")
        if not finite(y0) or y0 <= 0 or va <= 0:
            return unavailable("INVALID_HISTORICAL_SCALE", "BLOCKED")
        # Explicit relative transport assumption, even for absolute source means.
        # A measured farm yield does not make the counterfactual measured.
        delta = y0 * (1 - vb / va)
        origin, evidence, scale_role = "TRANSFERRED_BENCHMARK", "TRANSFERRED_EXTERNAL", "Y0_RELATIVE_TRANSPORT_ASSUMPTION"
    else:
        f = future_base or {}
        baseline = f.get("yield_t_ha")
        if (not finite(baseline) or baseline <= 0 or vb <= 0 or not f.get("source_id")
                or f.get("scenario_id") != context or not f.get("role")):
            return unavailable("NO_FUTURE_BASELINE_SCALE", "NOT_MEASURED")
        delta = baseline * (va / vb - 1)
        origin, evidence, scale_role = "MODELLED_ESTIMATE", "TRANSFERRED_EXTERNAL", f["role"]
    return {"delta_y_t_ha": delta, "calculation_status": "CALCULATED",
            "data_state": "AVAILABLE", "origin_type": origin,
            "effect_evidence_class": evidence, "evidence_strength": "LOW",
            "strength_basis": "Narrow source-domain model; target transfer and predictive interval not validated here",
            "approval_state": "NOT_REVIEWED", "conflict_state": "UNASSESSED",
            "model_id": model["id"], "model_version": model["version"],
            "crop": model["crop"],
            "method_version": VERSION, "comparison_id": comparison_id,
            "why_reference": why_reference, "A": a, "B": b,
            "component": component, "context": context, "basis": basis,
            "source_response_A": va, "source_response_B": vb,
            "source_metric": model["output_metric"], "source_group": group["source_group"],
            "result_unit": ("t_dry_matter_per_ha" if purpose == "SOURCE_SCENARIO" and model["output_metric"] == "SEED_T_DM_HA"
                            else "t_per_ha_on_source_basis" if purpose == "SOURCE_SCENARIO" else "t_per_ha_on_target_baseline_basis"),
            "purpose": purpose, "farm_id": farm_id, "actual_record_id": actual_record_id,
            "scale_role": scale_role, "interval_t_ha": None,
            "interval_reason": "NO_QUALIFIED_PREDICTION_INTERVAL",
            "source_uncertainty": model["uncertainty"], "ledger_eligible": False,
            "NOT_MODELLED": model["not_modelled"],
            "input_claim_ids": [model["id"] + "@" + model["version"]]
                + ([actual_record_id] if actual_record_id else [])
                + ([future_base["source_id"]] if future_base else [])
                + ([transfer["receipt_id"]] if transfer else [])}


def money(result, price=None):
    """Only gross sensitivity; existing production price authority remains upstream."""
    out = dict(result, delta_gross_uah_ha=None, money_role="GROSS_SENSITIVITY_NOT_NET_OR_LEDGER")
    if result.get("delta_y_t_ha") is None:
        return dict(out, price_status="NO_PHYSICAL_RESULT")
    if not price:
        return dict(out, price_status="MISSING_PRICE")
    if result.get("result_unit") == "t_dry_matter_per_ha":
        return dict(out, price_status="DRY_MATTER_REQUIRES_EXPLICIT_MARKET_BASIS_CONVERSION")
    if (price.get("crop") != result.get("crop") or not price.get("crop")
            or price.get("farm_id") != result.get("farm_id")
            or not result.get("farm_id") or not price.get("gate_receipt")
            or not finite(price.get("uah_per_t")) or price["uah_per_t"] < 0):
        return dict(out, price_status="PRICE_NOT_ADMITTED")
    return dict(out, delta_gross_uah_ha=result["delta_y_t_ha"] * price["uah_per_t"],
                price_status="ADMITTED", price_provenance=price["gate_receipt"])


def sensitivity(pairs):
    """Compare fixed A/B contrasts; missing support never falls back to parameters."""
    rows = []
    for p in pairs:
        valid = (p.get("supported") is True and p.get("scale_id") and p.get("comparison_id")
                 and p.get("pair_id") and finite(p.get("C_E")) and finite(p.get("C_E_prime")))
        rows.append(dict(p, D=(p["C_E_prime"] - p["C_E"]) if valid else None))
    summaries = {}
    for mechanism in sorted({p["mechanism"] for p in rows}):
        group = [p for p in rows if p["mechanism"] == mechanism]
        vals = [abs(p["D"]) for p in group if p["D"] is not None]
        comparable = len({(p.get("scale_id"), p.get("comparison_id")) for p in group}) == 1
        if not comparable:
            vals = []
        summaries[mechanism] = {"median_abs_D": median(vals) if vals else None,
            "min_abs_D": min(vals) if vals else None, "max_abs_D": max(vals) if vals else None,
            "evaluated_pairs": len(vals), "registered_pairs": len(group),
            "range_role": "SCENARIO_SPREAD_NOT_CONFIDENCE_INTERVAL",
            "state": "EVALUATED" if vals else "NOT_EVALUATED"}
    return {"rows": rows, "by_mechanism": summaries}


def robust_order(a_values, b_values, *, comparable_scope):
    if (not comparable_scope or not a_values or not b_values
            or not all(finite(v) and v >= 0 for v in a_values + b_values)):
        return "NOT_COMPARABLE"
    if min(a_values) > max(b_values):
        return "A_ABOVE_B_WITHIN_REGISTERED_SCENARIOS"
    if min(b_values) > max(a_values):
        return "B_ABOVE_A_WITHIN_REGISTERED_SCENARIOS"
    return "ORDER_NOT_ROBUST"


def joint(y00, y10, y01, y11):
    """Y00 baseline; Y10 changes G; Y01 changes rate; Y11 changes both."""
    if not all(finite(v) for v in (y00, y10, y01, y11)):
        return {"joint": None, "interaction": None, "state": "MISSING_CORNER"}
    return {"genotype_at_base_rate": y10-y00, "rate_at_base_genotype": y01-y00,
            "interaction": y11-y10-y01+y00, "joint": y11-y00,
            "state": "CALCULATED", "sum_joint_and_children": False}


def aggregate_future(rows, weights, why_weights):
    if not weights or not why_weights:
        return {"delta_y_t_ha": None, "state": "NO_DECLARED_WEIGHTS"}
    ids = [r["scenario_id"] for r in rows]
    if (len(ids) != len(set(ids)) or set(ids) != set(weights)
            or not all(finite(w) and w >= 0 for w in weights.values())
            or not math.isclose(sum(weights.values()), 1.0, abs_tol=1e-10)):
        return {"delta_y_t_ha": None, "state": "INVALID_SCENARIO_WEIGHTS"}
    usable = [r for r in rows if finite(r.get("delta_y_t_ha"))]
    if len(usable) != len(rows):
        return {"delta_y_t_ha": None, "state": "PARTIAL_SCENARIO_SUPPORT",
                "covered_weight": sum(weights[r["scenario_id"]] for r in usable)}
    return {"delta_y_t_ha": sum(weights[r["scenario_id"]]*r["delta_y_t_ha"] for r in rows),
            "state": "CALCULATED", "why_weights": why_weights,
            "is_probabilistic_forecast": False}


def knowledge_at(claims, cutoff):
    """Record date is not enough: use when each fact/evidence version was available."""
    cut = date.fromisoformat(cutoff)
    included, excluded = [], []
    for claim in claims:
        when = claim.get("available_at")
        ok = bool(when and date.fromisoformat(when) <= cut)
        (included if ok else excluded).append(claim["id"])
    return {"included": included, "excluded": excluded, "cutoff": cutoff}


def mass_to_sown_range(kg_ha, tsw_low_g, tsw_high_g, *, assumption_id, measured=False):
    """Owner clarification #6108302230 permits separately labelled LOW derivation.

    No TS W defaults are supplied. Germination/purity/emergence are NOT invented.
    Values here are range transformation, not a historical observation.
    """
    if (not assumption_id or not all(finite(x) and x > 0 for x in (kg_ha, tsw_low_g, tsw_high_g))
            or tsw_low_g > tsw_high_g):
        return {"range": None, "state": "NO_QUALIFIED_TSW_RANGE"}
    return {"range": [kg_ha*100/tsw_high_g, kg_ha*100/tsw_low_g],
            "unit": "SOWN_SEEDS_PER_SQ_M", "original_kg_ha": kg_ha,
            "origin_type": "DERIVED_CALCULATION", "is_measured_seed_count": False,
            "tsw_measured": measured, "assumption_id": assumption_id,
            "state": "CALCULATED", "strength": "LOW" if not measured else "INPUT_DEPENDENT"}


def coverage(results):
    n = len(results)
    available = [r for r in results if finite(r.get("delta_y_t_ha"))]
    return {"numerator": len(available), "denominator": n,
            "zero_results_included": sum(r["delta_y_t_ha"] == 0 for r in available),
            "unknown_results": n-len(available),
            "aggregate_is_whole_population": len(available) == n}


def payload(result):
    """UI and planning signal refer to the same immutable calculation lineage."""
    numeric = result.get("delta_y_t_ha")
    unit = "т сухої речовини/га" if result.get("result_unit") == "t_dry_matter_per_ha" else "т/га"
    text = "Не оцінено: " + result["calculation_status"] if numeric is None else (
        f"Модельна різниця A−B: {numeric:+.3f} {unit}; " + result.get("scale_role", ""))
    return {"calculation": result, "display_text": text,
            "planning_signal": {"delta_y_t_ha": numeric,
                "comparison_id": result.get("comparison_id"),
                "model_id": result.get("model_id"), "purpose": result.get("purpose"),
                "is_final_prescription": False, "NOT_MODELLED": result.get("NOT_MODELLED", [])}}
