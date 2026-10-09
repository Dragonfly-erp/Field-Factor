# -*- coding: utf-8 -*-
"""Canonical gap, partial factor challenger and evidence-tier cards for Screen 03.

READ-ONLY adapter: Y4/P2 and money calculation remain with their owners.
Factor-pattern estimate is an EXPLORATORY PARTIAL diagnostic, not a second
canonical reference, booked loss, sum of nine petals, or action prescription.
"""
from decimal import Decimal, InvalidOperation

VERSION = "screen03-factor-gap-reconciliation/0.1.0"
SCHEMA = "fieldfactor.screen03-gap-and-evidence/v1"
DIRECTIONS = ("hybrid", "sowing", "nutrition", "rotation", "protection",
              "tillage", "liming", "water", "precision")
HISTORICAL = "historical"
OPPORTUNITY = "opportunity"
LOCAL = "supported_local"
EXPLORATORY = "transferred_or_exploratory"

# Only declared unbooked physical-response effects can enter this experimental
# orientation. An Y4-capped diagnostic contribution or a conditional future
# response is NOT an independent estimate of the historical factor gap.
RAW_HISTORICAL_KEYS = ("raw_modelled_water_pressure_t_ha",
                       "diagnostic_loss_t_ha")
OVERLAP_GROUPS = {"nutrition": "soil_chemistry", "liming": "soil_chemistry"}


def _num(value):
    if value is None or isinstance(value, bool):
        return None
    try:
        d = Decimal(str(value))
    except (ValueError, TypeError, InvalidOperation):
        return None
    return d if d.is_finite() else None


def _txt(d, digits="0.000001"):
    if d is None:
        return None
    return str(d.quantize(Decimal(digits))).rstrip("0").rstrip(".") or "0"


def _money(value):
    number = _num(value)
    return str(number.quantize(Decimal("0.01"))) if number is not None else None


def _missing(why):
    return {"state": "NOT_ESTABLISHED", "gross_uah_per_ha": None,
            "physical_t_ha": None, "why": why, "candidates": []}


def _record(source, *, origin, evidence, strength, basis, value=None,
            physical=None, action=None, direction=None, temporal=None,
            model=None, strict=False):
    money = _money(value)
    phy = _txt(_num(physical))
    return {"source": source, "state": "VALUED" if money is not None else
            ("PHYSICAL_ONLY" if phy is not None else "NOT_CALCULATED"),
            "gross_uah_per_ha": money, "physical_t_ha": phy,
            "action_id": action, "direction_key": direction,
            "origin_type": origin, "effect_evidence_class": evidence,
            "evidence_strength": strength, "strength_basis": basis,
            "model": model, "temporal_validity": temporal,
            "is_strict_p2_booking": strict,
            "is_net_or_action_prescription": False}


def _cell(candidates, missing):
    if not candidates:
        return _missing(missing)
    # Never choose a winner by the largest monetary amount. Keep every
    # alternative. The first candidate is a stable display orientation.
    first = candidates[0]
    return dict(first, candidates=candidates, candidate_count=len(candidates),
                candidates_are_not_additive=True,
                selected_by="first source-supported candidate, not max UAH")


def _provenance(d):
    return (d.get("evidence_origin"), d.get("evidence_strength"),
            d.get("temporal_validity"))


def _strong_local(s):
    # Strength, origin, and causal identification are distinct dimensions.
    return (s.get("effect_evidence_class") == "LOCAL_IDENTIFIED"
            and s.get("evidence_strength") in ("HIGH", "MODERATE")
            and s.get("action_evidence_class") in
            ("LOCAL_IDENTIFIED", "LOCALLY_VALIDATED"))


def direction_matrix(direction):
    """Typed 2x2 evidence presentation; no new economic arithmetic."""
    key = direction.get("direction_key")
    if key not in DIRECTIONS:
        raise ValueError("unknown Screen03 direction: %r" % key)
    headline = direction.get("monetary_headline") or {}
    typed = headline.get("by_money_type") or {}
    origin, strength, temporal = _provenance(direction)
    historical_local, historical_model = [], []
    future_local, future_model = [], []

    strict = typed.get("STRICT_HISTORICAL_ATTRIBUTION") or {}
    strict_record = None
    # A P2 booking can be local OR transferred. Booked ≠ high confidence.
    # Always expose the booking separately; only a provenance-verified local
    # causal estimate is also eligible for the stronger-local column.
    if (_num(strict.get("uah_per_ha")) is not None or
            _num(strict.get("physical_t_ha")) is not None):
        strict_record = _record(
            "P2 strict historical ledger", origin=strict.get("origin_type")
            or "UNKNOWN_ORIGIN", evidence=strict.get("effect_evidence_class")
            or "UNASSESSED", strength=strict.get("evidence_strength")
            or "UNASSESSED", basis="P2 booking is not proof of HIGH local causal evidence",
            value=strict.get("uah_per_ha"), physical=strict.get("physical_t_ha"),
            direction=key, temporal=temporal, strict=True)
        if (strict_record["effect_evidence_class"] == "LOCAL_IDENTIFIED"
                and strict_record["evidence_strength"] in ("HIGH", "MODERATE")):
            historical_local.append(strict_record)
        elif strict_record["effect_evidence_class"] == "TRANSFERRED_EXTERNAL":
            historical_model.append(strict_record)

    diagnostic = typed.get("HISTORICAL_DIAGNOSTIC_TRANSFERRED") or {}
    if (_num(diagnostic.get("uah_per_ha")) is not None or
            _num(diagnostic.get("physical_t_ha")) is not None):
        historical_model.append(_record(
            "historical transferred/diagnostic estimate (not P2)",
            origin=diagnostic.get("origin_type") or "MODELLED_ESTIMATE",
            evidence=diagnostic.get("effect_evidence_class") or "TRANSFERRED_EXTERNAL_OR_DIAGNOSTIC",
            strength=diagnostic.get("evidence_strength") or "LOW",
            basis="legacy diagnostic/transfer, not a booked or measured local cause",
            value=diagnostic.get("uah_per_ha"),
            physical=diagnostic.get("physical_t_ha"), direction=key,
            temporal=temporal, model=direction.get("method_version")))

    for s in direction.get("conditional_scenarios") or ():
        if not isinstance(s, dict):
            continue
        physical = _num(s.get("conditional_delta_y"))
        value = _num(s.get("preplanning_gross_uah_per_ha"))
        if physical is None and value is None:
            continue
        strong = _strong_local(s)
        entry = _record(
            "declared conditional response, NOT a final technology calculation",
            origin=s.get("origin_type") or "MODELLED_ESTIMATE",
            evidence=s.get("effect_evidence_class") or "TRANSFERRED_EXTERNAL_OR_EXPLORATORY",
            strength=s.get("evidence_strength") or "LOW",
            basis=s.get("strength_basis") or
                  "action response needs its OWN evidence; field measurement alone is not enough",
            value=s.get("preplanning_gross_uah_per_ha"),
            physical=s.get("conditional_delta_y"),
            action=s.get("action_id"), direction=key,
            temporal=temporal, model=s.get("response_model"))
        entry["scenario_horizon"] = s.get("horizon")
        entry["sensitivity_t_ha"] = (s.get("uncertainty") or {}).get("interval_t_ha")
        entry["sensitivity_uah_per_ha"] = s.get("preplanning_gross_range_uah_per_ha")
        entry["is_exploratory_direction_opportunity_not_prescription"] = True
        (future_local if strong else future_model).append(entry)

    return {"direction_key": key, "schema": SCHEMA,
            "strict_p2_separate_from_confidence_tiers": strict_record,
            "historical": {
                LOCAL: _cell(historical_local, "NO_STRICT_P2_BOOKED_CAUSE_HERE"),
                EXPLORATORY: _cell(historical_model, "NO_SUPPORTED_HISTORICAL_DIAGNOSTIC_EFFECT")},
            "opportunity": {
                LOCAL: _cell(future_local, "NO_LOCALLY_VALIDATED_ACTION_RESPONSE"),
                EXPLORATORY: _cell(future_model, "NO_SOURCED_DIRECTION_OPPORTUNITY")},
            "different_tiers_never_sum": True,
            "historical_and_opportunity_never_sum": True,
            "does_not_select_a_specific_dose_or_technology": True}


def _candidate_effects(directions):
    records = {}
    for direction in directions:
        key = direction.get("direction_key")
        if key not in DIRECTIONS:
            continue
        for effect in direction.get("effect_estimates") or ():
            if not isinstance(effect, dict) or effect.get("unit") != "t/ha":
                continue
            magnitude = None
            metric = None
            for name in RAW_HISTORICAL_KEYS:
                magnitude = _num(effect.get(name))
                if magnitude is not None:
                    metric = name
                    break
            if magnitude is None or magnitude < 0:
                continue
            # Distinct from a P2 Y4-capped contribution: source is a raw,
            # explicitly nonbooked diagnostic. Mechanisms may still overlap.
            group = (effect.get("overlap_group") or OVERLAP_GROUPS.get(key)
                     or effect.get("cause_id") or "direction." + key)
            identity = (effect.get("effect_claim_id") or effect.get("cause_id")
                        or key + ":" + metric)
            # One effect repeated in related petals is never double-counted.
            signature = (str(group), str(identity))
            prev = records.get(signature)
            candidate = {"group": str(group), "identity": str(identity),
                         "direction": key, "method": metric,
                         "physical_t_ha": magnitude,
                         "origin": direction.get("evidence_origin"),
                         "strength": direction.get("evidence_strength"),
                         "temporal_validity": direction.get("temporal_validity"),
                         "historical_soil_state_is_a_retrospective_assumption": (
                             key in ("nutrition", "liming") and
                             direction.get("temporal_validity") not in
                             ("CURRENT_BY_RULE", "SEASON_VALID_HISTORICAL_EVIDENCE")),
                         "reference_dependency": metric == "raw_modelled_water_pressure_t_ha",
                         "is_strict_p2": False}
            if prev is None or magnitude > prev["physical_t_ha"]:
                records[signature] = candidate
    return list(records.values())


def _factor_orientation(actual, directions, price_gate, valuator):
    """Explicit partial factor challenger. Not Y4 and not sum(9 petals).

    Lower orientation is the dominant supported mechanism group; the HIGH
    no-overlap scenario is the sum of distinct groups, disclosed as a
    sensitivity not a confidence interval. We do not invent a calibrated
    central combined effect when the interactions are unmeasured.
    """
    candidates = _candidate_effects(directions)
    grouped = {}
    for item in candidates:
        current = grouped.get(item["group"])
        if current is None or item["physical_t_ha"] > current["physical_t_ha"]:
            grouped[item["group"]] = item
    if actual is None or not grouped:
        return {"state": "NOT_CALCULATED", "physical_t_ha": None,
                "gross_uah_per_ha": None, "why": (
                    "ACTUAL_YIELD_MISSING" if actual is None else
                    "NO_UNCAPPED_FACTOR_EFFECT_ESTIMATES"),
                "groups": [], "factor_model_is_complete": False}
    primary = max(item["physical_t_ha"] for item in grouped.values())
    no_overlap = sum((i["physical_t_ha"] for i in grouped.values()), Decimal("0"))
    priced = valuator(primary, price_gate or {},
                     "HISTORICAL_DIAGNOSTIC_TRANSFERRED",
                     "unbooked factor-pattern partial challenger", None)
    return {
        "state": "EXPLORATORY_PARTIAL_FACTOR_CHALLENGER",
        "origin_type": "MODELLED_ESTIMATE",
        "effect_evidence_class": "TRANSFERRED_EXTERNAL_OR_EXPLORATORY",
        "evidence_strength": "LOW",
        "model_version": VERSION,
        "actual_yield_t_ha": _txt(actual),
        "factor_counterfactual_yield_t_ha": _txt(actual + primary),
        "physical_t_ha": _txt(primary),
        "gross_uah_per_ha": _money(priced.get("gross_value_uah_per_ha")),
        "gross_state": priced.get("state"),
        "sensitivity_t_ha": {
            "low": "0",  # no locally identified effect is guaranteed
            "central": _txt(primary),  # dominant supported mechanism only
            "high": _txt(no_overlap),  # NO-OVERLAP hypothetical, not a ceiling
            "dominant_group_orientation": _txt(primary),
            "no_overlap_upper_scenario": _txt(no_overlap)},
        "sensitivity_basis": ("low = no-effect sensitivity; central = "
            "dominant unbooked mechanism; high = hypothetical no-overlap "
            "addition across distinct groups, NOT a physical guarantee"),
        "sensitivity_is_a_probability_or_guaranteed_interval": False,
        "no_overlap_high_is_not_a_statistically_calibrated_bound": True,
        "comparison_is_a_complete_independent_second_yield_gap": False,
        "interaction_calibrated": False,
        "missing_for_complete_global_gap": [
            "validated cross-factor interaction/overlap model",
            "quantitative historical effects for currently uncovered directions"],
        "groups": [dict(record, physical_t_ha=_txt(record["physical_t_ha"]))
                   for _, record in sorted(grouped.items())],
        "direction_coverage_count": len({c["direction"] for c in candidates}),
        "total_directions": len(DIRECTIONS),
        "uses_y4_shortfall_as_arithmetic_input": False,
        "may_share_y4_reference_peers": any(
            i["reference_dependency"] for i in candidates),
        "does_not_claim_statistical_independence_from_y4": True,
        "is_sum_of_nine_petals": False,
        "is_strict_p2_booking": False,
    }


def compare(signed_yield, historical_attribution, directions, price_gate, valuator,
            *, historical_valuation=None):
    """Assemble two-gap diagnostic and 9×2×2 matrices from existing sources.

    `valuator` MUST be the existing ГР.оцінити_фізичний_ефект money authority.
    No internal price multiplication, Y4 reference recalculation or P2 edit.
    """
    keys = [d.get("direction_key") for d in directions]
    if len(keys) != len(DIRECTIONS) or set(keys) != set(DIRECTIONS):
        raise ValueError("expected exactly the nine unique canonical directions")
    signs = signed_yield or {}
    actual = _num(signs.get("actual_yield_t_ha"))
    y4 = _num(signs.get("shortfall_t_ha"))
    history_money = historical_valuation or {}
    canonical = {
        "state": signs.get("state") or "NOT_ESTABLISHED",
        "actual_t_ha": _txt(actual),
        "reference_t_ha": _txt(_num(signs.get("reference_t_ha"))),
        "signed_deviation_t_ha": _txt(_num(signs.get("signed_deviation_t_ha"))),
        "shortfall_t_ha": _txt(y4),
        "outperformance_t_ha": _txt(_num(signs.get("outperformance_t_ha"))),
        "reference_status": signs.get("reference_status"),
        "reference_basis": signs.get("reference_basis"),
        "method_version": signs.get("reference_method_version"),
        "gross_shortfall_uah_per_ha": _money(
            history_money.get("gross_shortfall_value_uah_per_ha")),
        "valuation_state": history_money.get("state"),
        "historical_money_reused_not_revalued": True,
        "is_the_only_canonical_historical_loss": True,
    }
    p2 = historical_attribution or {}
    strict = _num(p2.get("strict_attributed_t_ha"))
    rest = _num(p2.get("strict_unattributed_t_ha"))
    p2_identity = (None if y4 is None or strict is None or rest is None else
                   abs(strict + rest - y4) <= Decimal("0.00001"))
    challenger = _factor_orientation(actual, directions, price_gate, valuator)
    candidate = _num(challenger.get("physical_t_ha"))
    difference = _txt(y4 - candidate) if y4 is not None and candidate is not None else None
    y4_uah = _num(canonical.get("gross_shortfall_uah_per_ha"))
    factor_uah = _num(challenger.get("gross_uah_per_ha"))
    delta_uah = (_money(y4_uah - factor_uah) if y4_uah is not None and
                 factor_uah is not None else None)
    return {"schema": SCHEMA, "version": VERSION,
            "canonical_y4": canonical,
            "strict_p2": {"attributed_t_ha": _txt(strict),
                          "unattributed_t_ha": _txt(rest),
                          "reconciles_with_y4": p2_identity,
                          "must_reconcile_with_y4": True},
            "factor_challenger": challenger,
            "reconciliation": {
                "state": ("EXPLORATORY_PARTIAL_COMPARISON" if difference is not None
                          else "NOT_COMPARABLE"),
                "y4_minus_factor_orientation_t_ha": difference,
                "y4_minus_factor_orientation_uah_per_ha": delta_uah,
                "this_is_not_an_accounting_identity": True,
                "do_not_force_equal": True,
                "factor_orientation_must_not_enter_p2": True},
            "directions": {d["direction_key"]: direction_matrix(d)
                           for d in directions},
            "no_independent_gross_sum_across_directions": True,
            "no_exact_action_prescription_now": True}
