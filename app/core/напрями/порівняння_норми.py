# -*- coding: utf-8 -*-
"""D1 · Field × crop × season yield-pattern comparison at recorded seed rates.

This is an INDEPENDENT, DESCRIPTIVE diagnostic, not a second Y4 estimator,
causal attribution, action-response solver, or independently booked money.
It must remain useful when the stronger genotype × rate causal comparison
is impossible and must never turn incomplete records into fake zero effects.

No location-specific thresholds and no fixed optimum. The strictest
available peer cohort is considered first, with a declared broader
same-crop same-season fallback. Observed experimental density ranges are
retained as research context only if the farm's climate/soil/units have
not been shown to match the trials. Source records and target field IDs
are not copied into the response.
"""
import statistics as st
from datetime import date

from app.core.напрями import генотип as ГТ


ВЕРСІЯ = "d1-field-vs-rate-peer-pattern/1.1.0"


def _number(v):
    if v is None or isinstance(v, bool):
        return None
    try:
        x = float(v)
        return x if x == x and x not in (float("inf"), -float("inf")) else None
    except (ValueError, TypeError):
        return None


def _decade(raw):
    try:
        d = date.fromisoformat(str(raw)[:10])
        return d.month, (d.day - 1) // 10 + 1
    except (ValueError, TypeError):
        return None


def _median(rows, key):
    values = [_number(row.get(key)) for row in rows]
    values = [x for x in values if x is not None]
    return round(st.median(values), 6) if values else None


def _peer_quality(peer, target):
    """Known dissimilarity matters, but missing does not become 'same'."""
    target_genotype = ГТ.comparison_identity(target.get("recorded_hybrid"))
    peer_genotype = ГТ.comparison_identity(peer.get("hybrid"))
    comparisons = (
        ("GENOTYPE", target_genotype["comparison_key"],
         peer_genotype["comparison_key"]),
        ("WEATHER_POINT", target.get("weather_point_id"),
         peer.get("weather_point_id")),
        ("SOIL_TEXTURE", target.get("soil_texture_class"),
         peer.get("texture")),
        ("SOWING_DECADE", _decade(target.get("recorded_sowing_date")),
         _decade(peer.get("sowing_date"))),
    )
    match, conflict, missing = [], [], []
    for name, actual, observed in comparisons:
        if actual in (None, "") or observed in (None, ""):
            missing.append(name)
        elif actual == observed:
            match.append(name)
        else:
            conflict.append(name)
    return {"matches": match, "conflicts": conflict, "unknown": missing}


def _source_context(crop_group, source_rows, farm_unit):
    """Available numeric EXPERIMENT ARMS, never a made-up sowing prescription.

    Seeds/ha, viable seeds/m2 and established plants/ha are not the same
    treatment variable; numeric study arms remain tagged with their
    ORIGINAL measurement type, DOI and environmental limitations.
    """
    out = []
    for row in source_rows or ():
        if row.get("crop_group") != crop_group or row.get(
                "subtype") != "SEEDING_DENSITY":
            continue
        mapping = row.get("mapping") or {}
        values = mapping.get("source_population_treatments")
        source_unit = mapping.get("source_population_unit")
        if not isinstance(values, list) or not values:
            continue
        data = [x for x in (_number(v) for v in values) if x is not None]
        if not data:
            continue
        source = row.get("source") or {}
        out.append({
            "evidence_id": row.get("evidence_id"),
            "doi": source.get("doi"),
            "source_year": source.get("year"),
            "published_study_min": min(data),
            "published_study_max": max(data),
            "published_study_unit": source_unit,
            "farm_rate_unit": farm_unit,
            "is_field_seeding_rate_recommendation": False,
            "environment_match_qualified": False,
            "is_action_response_model": False,
            "why_not_direct": (row.get("mapping") or {}).get(
                "why_context_only") or "not field-matched",
            "experimental_populations_are_not_an_optimum": True,
        })
    return out


def порівняти(контекст, season, actual_yield_t_ha, rate_unit_parser,
             crop_evidence=None):
    """One field pattern: field yield ↔ peers at recorded rates and environment.

    Always return the target's ACTUAL number when it exists, even if no
    comparison exists. Never convert peer yield difference into historical
    red or prospective green UAH automatically. Higher/lower rates can
    both be investigated, but neither direction is a prescription.
    """
    target = _number(actual_yield_t_ha)
    source_rate = (контекст.get("seeding_rate_record") or {}).get("unit_text")
    if not source_rate:
        source_rate = (контекст.get("seeding_rate_record") or {}).get("value")
    unit, rate, _ = rate_unit_parser(source_rate)
    season_peers = [p for p in (контекст.get("peers") or ())
                    if p.get("season") == season
                    and _number(p.get("yield_c_ha")) is not None]
    source_count = len(season_peers)
    comparable = []
    for p in season_peers:
        u, r, parsed = rate_unit_parser(p.get("rate_raw"))
        if unit is not None and u == unit and r is not None:
            quality = _peer_quality(p, контекст)
            comparable.append({
                "rate": r,
                "yield_t_ha": _number(p["yield_c_ha"]) / 10.0,
                "quality": quality,
                "nitrogen_kg_ha": _number(p.get("nitrogen_kg_ha")),
                "soil_cec_cmol_kg": _number(p.get("soil_cec_cmol_kg")),
                "seasonal_climate": dict(p.get("seasonal_climate") or {}),
                "weather_point_id": p.get("weather_point_id"),
            })
    # A measured target yield never disappears because a journal entry
    # elsewhere is absent. Broad same-crop-season peer yield is still a
    # number, but it is not a seeding-rate effect.
    broad_yields = [
        {"yield_t_ha": _number(p["yield_c_ha"]) / 10.0}
        for p in season_peers
    ]
    # A single known equality is NOT a fully matched environment.
    # Formerly any one matching axis with three unknown axes was named
    # "MATCHED_GENOTYPE_WEATHER_SOIL_SOWING", a false assertion that could
    # mislead downstream decisions even when causal strength stayed LOW.
    fully_matched = [p for p in comparable
                     if not p["quality"]["conflicts"]
                     and not p["quality"]["unknown"]
                     and len(p["quality"]["matches"]) == 4]
    partially_matched = [p for p in comparable
                         if not p["quality"]["conflicts"]
                         and p["quality"]["matches"]
                         and p["quality"]["unknown"]]
    # Preserve the partial-data diagnostic: use known non-conflicting
    # comparisons if full observations are absent, but label their
    # uncertainty honestly; a field without 4 axes can never be FULL.
    used = (fully_matched if fully_matched else
            partially_matched if partially_matched else comparable)
    quality = ("MATCHED_RECORDED_GENOTYPE_WEATHER_POINT_SOIL_CLASS_SOWING"
               if fully_matched else
               "PARTIAL_RECORDED_CONTEXT_NO_KNOWN_CONFLICTS"
               if partially_matched else
               "SAME_CROP_SEASON_RATE_UNIT_WITH_CONTEXT_CONFOUNDING"
               if comparable else
               "SAME_CROP_SEASON_YIELD_ONLY")
    if not used:
        used = broad_yields
    median_yield = _median(used, "yield_t_ha")
    delta = (round(target - median_yield, 6)
             if target is not None and median_yield is not None else None)
    percent = (round(100 * delta / median_yield, 3)
               if delta is not None and median_yield and median_yield > 0
               else None)
    exact = [p for p in comparable if rate is not None
             and abs(p["rate"] - rate) < 1e-9]
    better_context = (fully_matched if fully_matched else
                      partially_matched if partially_matched else comparable)
    less = [p for p in better_context if rate is not None
            and p["rate"] < rate]
    more = [p for p in better_context if rate is not None
            and p["rate"] > rate]
    low_yield = _median(less, "yield_t_ha")
    high_yield = _median(more, "yield_t_ha")
    exact_yield = _median(exact, "yield_t_ha")
    # No cherry-picked "best" field. Compare WHOLE lower/higher observed
    # cohorts by median, never label their rates an agronomic optimum.
    increase = target is not None and high_yield is not None and high_yield > target
    decrease = target is not None and low_yield is not None and low_yield > target
    if increase and not decrease:
        direction = "INVESTIGATE_INCREASE"
        better = more
        better_y = high_yield
    elif decrease and not increase:
        direction = "INVESTIGATE_DECREASE"
        better = less
        better_y = low_yield
    elif decrease and increase:
        direction = "BOTH_RATE_SIDES_OUTPERFORM_FIELD_NO_SINGLE_DIRECTION"
        better, better_y = [], None
    elif target is None or not comparable:
        direction = "NO_RATE_DIRECTION_ESTABLISHED"
        better, better_y = [], None
    else:
        direction = "NO_HIGHER_YIELD_OBSERVED_IN_ALTERNATIVE_RATE_COHORTS"
        better, better_y = [], None
    # Even when a peer cohort is better, this is not a verified action
    # response: weather/soil/N and non-randomized genetic choices remain.
    comparable_rate = _median(better, "rate") if better else None
    delta_better = (round(better_y - target, 6)
                    if better_y is not None and target is not None else None)
    study_context = _source_context(
        контекст.get("crop_group"), crop_evidence, unit)
    # Document quantitative environment differences without setting an
    # arbitrary N/CEC/solar-distance threshold. This makes the raw
    # comparison auditable and prevents it being read as a controlled
    # effect of seeding density alone.
    target_env = dict(контекст.get("seasonal_climate") or {})
    source_env = {}
    for key in ("precipitation_mm", "et0_mm", "heat_sum_above_10",
                "solar_radiation_mj_m2", "days_tmax_over_30"):
        peer_values = [_number((p.get("seasonal_climate") or {}).get(key))
                       for p in used]
        peer_values = [v for v in peer_values if v is not None]
        source_env[key] = {
            "field_value": _number(target_env.get(key)),
            "peer_median": (round(st.median(peer_values), 6)
                            if peer_values else None),
            "peer_records_with_value": len(peer_values),
            "not_assumed_identical_from_same_season": True,
        }
    source_soil = {
        "CEC_cmol_kg": {
            "field_value": _number((контекст.get("soil_context") or {}).get(
                "CEC_cmol_kg")),
            "peer_median": _median(used, "soil_cec_cmol_kg"),
        },
        "texture_class": контекст.get("soil_texture_class"),
    }
    source_n = {
        "field_N_kg_ha": _number(контекст.get("nitrogen_kg_ha")),
        "peer_N_median_kg_ha": _median(used, "nitrogen_kg_ha"),
        "cannot_attrib_yield_difference_to_rate_without_N_control": True,
    }
    return {
        "method_version": ВЕРСІЯ,
        "grain": "FIELD_CROP_COMPLETED_SEASON",
        "crop_group": контекст.get("crop_group"),
        "season": season,
        "recorded_rate_normalized": rate,
        "recorded_rate_unit": unit,
        "recorded_rate_known": rate is not None,
        "target_actual_yield_t_ha": target,
        "same_crop_same_season_peer_count": source_count,
        "same_rate_unit_peer_count": len(comparable),
        "context_matched_peer_count": len(fully_matched),
        "context_partially_matched_peer_count": len(partially_matched),
        "context_full_match_requires_all_four_recorded_axes": True,
        "peer_group_used_count": len(used),
        "peer_group_kind": quality,
        "peer_group_median_yield_t_ha": median_yield,
        "signed_deviation_vs_peer_group_t_ha": delta,
        "percent_deviation_vs_peer_group": percent,
        "same_recorded_rate_peer_count": len(exact),
        "same_recorded_rate_peer_median_yield_t_ha": exact_yield,
        "lower_recorded_rate_peer_count": len(less),
        "lower_rate_group_median_yield_t_ha": low_yield,
        "lower_rate_group_median_seeding_rate": _median(less, "rate"),
        "higher_recorded_rate_peer_count": len(more),
        "higher_rate_group_median_yield_t_ha": high_yield,
        "higher_rate_group_median_seeding_rate": _median(more, "rate"),
        "observed_rate_direction_to_investigate": direction,
        "observed_better_rate_cohort_median": comparable_rate,
        "observed_better_rate_cohort_yield_t_ha": better_y,
        "observed_better_rate_cohort_gain_vs_this_field_t_ha": delta_better,
        "observed_better_rate_cohort_n": len(better),
        "candidate_rate_is_a_prescription": False,
        "uncorrected_peer_gap_is_a_seeding_rate_loss": False,
        "diagnostic_peer_gap_is_a_new_y4": False,
        "evidence_origin": "LOCAL_ASSOCIATION" if source_count else "UNKNOWN",
        "evidence_strength": "LOW" if source_count else "UNASSESSED",
        "causal_identification": False,
        "needs_other_factor_checks": [
            "soil water supply", "critical-stage weather", "nitrogen",
            "recorded genotype", "sowing date", "emerged stand",
            "protection", "field history"],
        "target_and_peer_seasonal_climate": source_env,
        "target_and_peer_soil": source_soil,
        "target_and_peer_nitrogen": source_n,
        "critical_phase_water_deficit": контекст.get(
            "critical_phase_water_deficit"),
        "quantitative_covariates_are_evidence_not_direct_impact": True,
        "fallback_research_experimental_populations": study_context,
        "fallback_research_count": len(study_context),
        "source_research_is_not_a_target_seeding_rate": True,
        "reported_difference_has_no_automatic_uah": True,
        "not_established_reason": (
            "NO_RECORDED_ACTUAL_YIELD" if target is None else
            "NO_COMPARABLE_SAME_CROP_SEASON_YIELD_PEERS" if median_yield is None
            else "NO_COMPARABLE_RATE_UNIT_PEERS" if not comparable
            else None),
    }
