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
                       "reference_independent_water_loss_t_ha",
                       "diagnostic_loss_t_ha")
OVERLAP_GROUPS = {"nutrition": "soil_chemistry", "liming": "soil_chemistry"}

# ── HOW A MAGNITUDE WAS MEASURED, WHICH IS NOT THE SAME AS WHAT IT MEANS ──
#
# `raw_modelled_water_pressure_t_ha` is this field's EXCESS over its
# reference-frontier peers, so it stands on the same peer frontier as Y4.
# `reference_independent_water_loss_t_ha` is the FAO-33 seasonal water
# function applied to this field alone. BOTH describe the SAME mechanism
# (`cause.water_stress`) measured two different ways, so they must never
# be added to each other and never occupy one composition together.
REFERENCE_DEPENDENT_METRICS = frozenset({"raw_modelled_water_pressure_t_ha"})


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


def _cell(candidates, missing, why=None):
    if not candidates:
        запис = _missing(missing)
        if why:
            # A named reason beats a bare code: an empty cell has to tell
            # the consultant what is absent, not merely that something is.
            запис["why_detail"] = why
        return запис
    # Never choose a winner by the largest monetary amount. Keep every
    # alternative. The first candidate is a stable display orientation.
    first = candidates[0]
    return dict(first, candidates=candidates, candidate_count=len(candidates),
                candidates_are_not_additive=True,
                selected_by="first source-supported candidate, not max UAH")


def _provenance(d):
    return (d.get("evidence_origin"), d.get("evidence_strength"),
            d.get("temporal_validity"))


# Tier I asks about the ACTION's own evidence, not the field's. A measured
# pH, a recorded operation or a well-identified problem never qualifies the
# response to a corrective action.
#
# WHAT WAS WRONG BEFORE. The gate read `effect_evidence_class`,
# `evidence_strength` and `action_evidence_class` off the scenario — three
# keys a scenario never carries. Tier I was therefore unreachable because
# of a key mismatch rather than because of evidence, and the screen could
# not tell "no local trial exists" from "the adapter looked in the wrong
# place". The gate now reads the keys the quantitative layer really emits:
# `response_class`, `evidence_level`, plus the direction's declared
# transferability and strength.
КЛАСИ_ЛОКАЛЬНОГО_ВІДГУКУ = frozenset({
    "LOCAL_IDENTIFIED", "LOCALLY_VALIDATED", "LOCAL_TRIAL",
})


def _strong_local(s, direction=None):
    """Is this action response a genuinely stronger LOCAL estimate?

    Returns `(bool, reason)`. The reason is kept even when the answer is
    yes, because a cell that cannot say why its tier was chosen is not
    auditable.
    """
    напрям = direction or {}
    # ONLY action-side classes count. `effect_evidence_class` describes the
    # CAUSE, and a well-identified cause is not a validated fix: reading it
    # here is exactly the conflation the evidence contract forbids.
    клас = s.get("action_evidence_class") or s.get("response_class")
    сила = s.get("evidence_strength") or напрям.get("evidence_strength")
    походження = s.get("origin_type") or напрям.get("evidence_origin")
    if клас in КЛАСИ_ЛОКАЛЬНОГО_ВІДГУКУ:
        # A local trial/class is NOT proof of strong evidence: even a real
        # on-farm observation may be LOW/UNASSESSED with too little support.
        # Tier I requires BOTH local action-specific validation AND strength.
        if сила not in ("HIGH", "MODERATE"):
            return False, (
                "the ACTION has a local validation class but its evidence "
                "strength is %s, not HIGH or justified MODERATE; local "
                "LOW evidence stays visible in the exploratory tier"
                % (сила or "UNASSESSED"))
        # A copied local-looking class cannot override an explicitly
        # external/transferred provenance. Origin and strength are distinct.
        if походження in ("TRANSFERRED_BENCHMARK", "EXTERNAL_RESEARCH",
                          "LOCAL_ASSOCIATION"):
            return False, (
                "the ACTION carries a local validation class but its "
                "origin is %s: association-only or transferred origin "
                "does not establish a locally validated response, so "
                "the stronger-local tier is not established" % походження)
        return True, (
            "the ACTION response itself is locally identified or validated "
            "with HIGH/MODERATE evidence strength, independently of cause evidence")
    # Everything else is tier II, and the cell says which gate failed.
    if клас is None:
        причина = ("the action response declares no local-validation class "
                   "of its own: it is a transferred or exploratory model, "
                   "and the evidence for the cause does not transfer to the "
                   "fix")
    else:
        причина = ("the action response is classed %s, which is a transfer "
                   "rather than a local validation" % клас)
    if сила in (None, "LOW", "UNASSESSED"):
        причина += ("; the direction's own evidence strength is %s, so no "
                    "estimate here may be badged HIGH"
                    % (сила or "not declared"))
    return False, причина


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

    # ── THE DIRECTION'S OWN TYPED HISTORICAL EFFECTS ───────────────────
    #
    # THE DEFECT THIS CLOSES. The historical row used to be fed ONLY from
    # the money seam, so a direction whose historical effect exists in
    # t/ha with full provenance but carries NO money — because its
    # authority is PROVISIONAL and declares `is_money_eligible: false` —
    # produced a cell reading "no supported historical diagnostic effect".
    # On the real farm that was false for every nutrition and liming
    # field-season: the effect was computed, sourced and declared, and the
    # cell denied it existed. What is missing there is the PRICE, not the
    # effect, and a named missing price is not the same answer as a named
    # missing effect.
    for effect in direction.get("effect_estimates") or ():
        if not isinstance(effect, dict) or effect.get("unit") != "t/ha":
            continue
        for metric in RAW_HISTORICAL_KEYS:
            magnitude = _num(effect.get(metric))
            if magnitude is None or magnitude <= 0:
                continue
            запис = _record(
                "direction's own declared historical effect (physical, "
                "not booked and not necessarily priced)",
                origin=direction.get("evidence_origin") or "MODELLED_ESTIMATE",
                evidence="TRANSFERRED_EXTERNAL_OR_DIAGNOSTIC",
                strength=direction.get("evidence_strength") or "LOW",
                basis=(effect.get("why_not_strictly_attributed")
                       or "declared diagnostic effect of this direction; "
                          "not a booked or locally identified cause"),
                physical=effect.get(metric), direction=key,
                temporal=temporal,
                model=effect.get("method") or direction.get("method_version"))
            запис.update({
                "metric": metric,
                "mechanism_cause_id": effect.get("cause_id"),
                "measurement_method": (
                    "PEER_DIFFERENCED_OVER_THE_REFERENCE_FRONTIER"
                    if metric in REFERENCE_DEPENDENT_METRICS else
                    "FIELD_OWN_AGRONOMIC_MODEL"),
                "shares_the_reference_frontier_with_y4": bool(
                    effect.get("shares_the_reference_frontier_with_y4")),
                "counterfactual": effect.get("counterfactual"),
                "is_addressable_by_management": effect.get(
                    "is_addressable_by_management"),
                "addressability_why": effect.get("addressability_why"),
                "source": effect.get("source"),
                "authority": effect.get("method_authority")
                or effect.get("authority"),
                "authority_status": effect.get("authority_status"),
                "evidence_level": effect.get("evidence_level"),
                # Чому гривні немає — назване, а не нуль і не тишa.
                "why_no_money": (
                    None if запис["gross_uah_per_ha"] is not None else
                    ("AUTHORITY_DECLARES_THE_EFFECT_NOT_MONEY_ELIGIBLE"
                     if effect.get("is_money_eligible") is False else
                     "NO_HISTORICAL_MONEY_RECORD_FOR_THIS_DIRECTION")),
                "money_absence_is_not_effect_absence": True,
                "is_the_same_mechanism_as_other_metrics_of_this_effect": True,
                "must_not_be_summed_with_the_other_metrics": True,
            })
            historical_model.append(запис)

    for s in direction.get("conditional_scenarios") or ():
        if not isinstance(s, dict):
            continue
        physical = _num(s.get("conditional_delta_y"))
        value = _num(s.get("preplanning_gross_uah_per_ha"))
        if physical is None and value is None:
            continue
        strong, tier_reason = _strong_local(s, direction)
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
        entry["tier"] = LOCAL if strong else EXPLORATORY
        entry["why_this_confidence"] = tier_reason
        entry["action_evidence_is_judged_separately_from_the_cause"] = True
        (future_local if strong else future_model).append(entry)

    # WHY a cell is empty, in this direction's own facts. The old codes
    # claimed absence of a CAUSE where a strict booking existed but had
    # not been promoted into the stronger-local tier, and absence of an
    # EFFECT where the effect existed without a price.
    чому_іст_лок = (
        ("a strict P2 booking exists for this direction and is shown "
         "separately, but it is not promoted into the stronger-local tier "
         "without a declared local causal identification: a booking is not "
         "proof of HIGH local evidence")
        if strict_record is not None else
        ("no strict P2 cause is booked for this direction on this "
         "field-season"))
    чому_можл_лок = (
        "no action response of this direction declares local validation of "
        "its own; the strongest reading available is the transferred one "
        "beside it")
    return {"direction_key": key, "schema": SCHEMA,
            "strict_p2_separate_from_confidence_tiers": strict_record,
            "historical": {
                LOCAL: _cell(historical_local,
                             "NO_STRICT_P2_BOOKED_CAUSE_HERE",
                             чому_іст_лок),
                EXPLORATORY: _cell(
                    historical_model,
                    "NO_SUPPORTED_HISTORICAL_DIAGNOSTIC_EFFECT",
                    "this direction declares no quantitative historical "
                    "effect for this field-season in t/ha, priced or not")},
            "opportunity": {
                LOCAL: _cell(future_local,
                             "NO_LOCALLY_VALIDATED_ACTION_RESPONSE",
                             чому_можл_лок),
                EXPLORATORY: _cell(
                    future_model, "NO_SOURCED_DIRECTION_OPPORTUNITY",
                    "no sourced conditional action response exists for "
                    "this direction yet")},
            "an_empty_cell_is_not_a_zero": True,
            "tier_one_absence_is_not_evidence_of_no_effect": True,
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
            # EVERY declared metric of this effect becomes its own candidate.
            # The earlier version stopped at the first key it found, so a
            # mechanism measured two ways lost the second measurement and an
            # approach could not choose between them.
            for metric in RAW_HISTORICAL_KEYS:
                magnitude = _num(effect.get(metric))
                if magnitude is None or magnitude < 0:
                    continue
                # Distinct from a P2 Y4-capped contribution: source is a raw,
                # explicitly nonbooked diagnostic. Mechanisms still overlap.
                group = (effect.get("overlap_group") or OVERLAP_GROUPS.get(key)
                         or effect.get("cause_id") or "direction." + key)
                identity = (effect.get("effect_claim_id")
                            or effect.get("cause_id") or key)
                # One effect repeated in related petals is never counted
                # twice, and one mechanism measured two ways is ONE claim
                # per measurement method, never two mechanisms.
                signature = (str(group), str(identity), metric)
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
                             "reference_dependency": metric in REFERENCE_DEPENDENT_METRICS,
                             "measurement_method": (
                                 "PEER_DIFFERENCED_OVER_THE_REFERENCE_FRONTIER"
                                 if metric in REFERENCE_DEPENDENT_METRICS else
                                 "FIELD_OWN_AGRONOMIC_MODEL"),
                             "ky_provenance_class": effect.get("ky_provenance_class"),
                             "effect_method": effect.get("method"),
                             "effect_source": effect.get("source"),
                             # Проти ЧОГО цей механізм міряно і чи його
                             # взагалі можна відіграти управлінням. Без
                             # цього складений розрив читався б як сума,
                             # яку агроном може повернути.
                             "counterfactual": effect.get("counterfactual"),
                             "is_addressable_by_management": effect.get(
                                 "is_addressable_by_management"),
                             "addressability_why": effect.get(
                                 "addressability_why"),
                             "is_strict_p2": False}
                if prev is None or magnitude > prev["physical_t_ha"]:
                    records[signature] = candidate
    return list(records.values())


# ── YG2 · HOW SEVERAL MECHANISMS COMPOSE INTO ONE FIELD-SEASON GAP ─────
#
# The placeholder this replaces offered exactly two numbers: the dominant
# mechanism group (`max`) as the central estimate and the arithmetic sum of
# distinct groups (`sum`) as a hypothetical ceiling. Neither is a composition
# model. `max` asserts that relieving the second mechanism would add nothing;
# `sum` asserts that two mechanisms never competed for the same tonne. Both
# are the extreme cases of the same question and the answer sits between them.
#
# Three classical poles are implemented under their real names, so a reader
# can take whichever they trust and ignore the rest:
#
#   LIEBIG_MOST_LIMITING_FACTOR     loss = max(eᵢ)
#       von Liebig's law of the minimum: yield is set by the single scarcest
#       factor, so relieving any other one changes nothing.
#
#   ADDITIVE_INDEPENDENT_CLAIMS     loss = Σ eᵢ
#       every mechanism claims its own tonnes and no two claim the same one.
#
#   MULTIPLICATIVE_STRESS_COMPOSITION
#       relative yield is the product of per-mechanism reduction factors,
#       an EXPLORATORY algebraic independent-stress assumption, NOT the actual
#       FAO AquaCrop/DSSAT/CERES/WOFOST/EPIC algorithms. Each factor is
#       recovered from its OWN back-projection, fᵢ = Y / (Y + eᵢ), so no peer
#       reference and no attainable-yield target enters the arithmetic:
#           A = Y / Π fᵢ      loss = A − Y
#       In absolute t/ha this lies ABOVE the additive sum, because relieving
#       the first mechanism enlarges the yield the second one then reduces.
#
# ORDERING, which holds for any non-negative effects:
#       LIEBIG  ≤  ADDITIVE  ≤  MULTIPLICATIVE
# and with a single mechanism all three collapse onto that one number.
#
# WHAT THIS MODULE ADDS, AND WHAT IT IS.
#
# Which pole is right depends on whether the mechanisms were limiting the
# SAME tonnes, and that is a physical question this field-season can answer.
# Standing soil chemistry limits uptake for the whole growing period. Water
# stress is localised: the water authority already reports this field-season's
# critical phase from its RECORDED sowing date, plus the actual ETa/ETc of
# that phase and of the whole season. The share of the phase-level water
# deficit that persisted across the whole season is therefore measurable:
#
#       φ = whole_season_deficit / critical_phase_deficit ∈ [0, 1]
#
# CRITICAL: φ is only the RATIO OF AGGREGATE ET DEFICITS, not a direct
# measurement of stress duration, days of overlap, or biological co-limitation.
# Different daily stress patterns may yield the same aggregate φ. Any mapping
# from φ to crop-yield interactions is an UNVALIDATED sensitivity hypothesis.
#
#       COINCIDENCE_WEIGHTED_COLIMITATION
#           loss = LIEBIG + (1 − φ) · (MULTIPLICATIVE − LIEBIG)
#
# φ is DERIVED from this field's own sowing date and its own season's daily
# weather. It is not a tuned constant and it moves with the season. The
# INTERPOLATION, though, is ours: that φ maps linearly onto the degree of
# overlap is a declared hypothesis, not a fitted relationship, and no local
# experiment has separated these two mechanisms on this farm. So the model
# is published as ORIGINAL_EXPLORATORY_HEURISTIC, all three poles travel
# with it, and the BAND [LIEBIG, MULTIPLICATIVE] — not the point — is the
# finding. `interaction_calibrated` stays false.
#
# φ is unavailable when no phase-localised mechanism is present. Then there
# is nothing to weight and the model says so instead of defaulting to a pole.

СКЛАД_LIEBIG = "LIEBIG_MOST_LIMITING_FACTOR"
СКЛАД_АДДИТИВНИЙ = "ADDITIVE_INDEPENDENT_CLAIMS"
СКЛАД_МУЛЬТИПЛІКАТИВНИЙ = "MULTIPLICATIVE_STRESS_COMPOSITION"
СКЛАД_СПІВОБМЕЖЕННЯ = "COINCIDENCE_WEIGHTED_COLIMITATION"
СКЛАДИ = (СКЛАД_LIEBIG, СКЛАД_АДДИТИВНИЙ, СКЛАД_МУЛЬТИПЛІКАТИВНИЙ,
          СКЛАД_СПІВОБМЕЖЕННЯ)

ДЖЕРЕЛА_СКЛАДУ = {
    СКЛАД_LIEBIG: ("von Liebig law of the minimum: the scarcest factor sets "
                   "the yield and relieving any other adds nothing"),
    СКЛАД_АДДИТИВНИЙ: ("hypothetical no-overlap case: each mechanism claims "
                       "its own tonnes and none claims the same tonne twice"),
    СКЛАД_МУЛЬТИПЛІКАТИВНИЙ: (
        "ORIGINAL EXPLORATORY composition of inferred marginal response "
        "factors, NOT an implementation of published FAO AquaCrop, "
        "DSSAT/CERES, WOFOST or EPIC; no calibrated physiological yield "
        "ceiling follows from this algebra"),
    СКЛАД_СПІВОБМЕЖЕННЯ: (
        "declared exploratory interpolation between the law of the minimum "
        "and the multiplicative composition, weighted by a ratio of two "
        "aggregate ET deficits. That ratio does NOT measure stress days "
        "or overlap with soil-chemistry stress; the interpretation and "
        "linear interpolation remain unvalidated hypotheses"),
}

# Two approaches, run on the same field-season. The difference between them
# IS the entanglement diagnostic: a mechanism whose magnitude came from the
# local peer frontier shares its inputs with Y4, so a YG2 built on it is not
# an independent reading of the same gap.
ПІДХІД_УСІ = "ALL_SUPPORTED_MECHANISMS"
ПІДХІД_НЕЗАЛЕЖНИЙ = "REFERENCE_INDEPENDENT_MECHANISMS_ONLY"
ПІДХОДИ = (ПІДХІД_УСІ, ПІДХІД_НЕЗАЛЕЖНИЙ)

# The water authority's own observation keys. Read, never recomputed here.
КЛЮЧ_ФАЗА_ETA = "critical_phase_eta_etc"
КЛЮЧ_СЕЗОН_ETA = "whole_season_eta_etc"


def _склад_liebig(ефекти):
    return max(ефекти) if ефекти else None


def _склад_аддитивний(ефекти):
    return sum(ефекти, Decimal("0")) if ефекти else None


def _склад_мультиплікативний(урожай, ефекти):
    """A = Y / Π(Y/(Y+eᵢ)); loss = A − Y. Reference-free by construction."""
    if not ефекти or урожай is None or урожай <= 0:
        return None
    досяжний = урожай
    for е in ефекти:
        # Y/(Y+e) is this mechanism's own reduction factor; dividing by it
        # lifts the attainable yield the NEXT mechanism then reduces.
        досяжний = досяжний * (урожай + е) / урожай
    return досяжний - урожай


def _співпадіння(напрями):
    """φ from this field-season's own phase and whole-season ETa/ETc.

    Returns the weight plus everything needed to audit it. `state` is
    `NOT_AVAILABLE` when no phase-localised mechanism reported a window:
    there is then nothing to weight, and a pole is NOT silently assumed.
    """
    фаза = сезон = None
    провенанс = None
    for напрям in напрями:
        if напрям.get("direction_key") != "water":
            continue
        for о in напрям.get("observations") or ():
            if not isinstance(о, dict):
                continue
            ф, с = _num(о.get(КЛЮЧ_ФАЗА_ETA)), _num(о.get(КЛЮЧ_СЕЗОН_ETA))
            if ф is None or с is None:
                continue
            фаза, сезон = ф, с
            провенанс = {
                "critical_phase_start": о.get("critical_phase_start"),
                "critical_phase_end": о.get("critical_phase_end"),
                "critical_phase_days": о.get("critical_phase_days"),
                "critical_phase_eta_etc": str(ф),
                "whole_season_eta_etc": str(с),
                "phase_evidence": о.get("phase_evidence"),
                "origin_type": о.get("origin_type"),
                "authority": "app/core water exposure authority (read-only)",
            }
            break
    if фаза is None:
        return {"state": "NOT_AVAILABLE", "phi": None,
                "why": ("no phase-localised mechanism reported a critical "
                        "window for this field-season, so there is no "
                        "two aggregate ET-deficit indicators for an exploratory proxy"),
                "provenance": None}
    дефіцит_фази = Decimal("1") - фаза
    дефіцит_сезону = Decimal("1") - сезон
    if дефіцит_фази <= 0:
        return {"state": "NO_PHASE_DEFICIT", "phi": None,
                "why": ("the critical phase shows no water deficit at all, "
                        "so there is no phase-localised stress to place "
                        "against the standing limitation"),
                "provenance": провенанс}
    доля = дефіцит_сезону / дефіцит_фази
    доля = min(max(доля, Decimal("0")), Decimal("1"))
    return {
        "state": "DERIVED_FROM_THIS_FIELD_SEASON",
        "phi": _txt(доля),
        "critical_phase_deficit": _txt(дефіцит_фази),
        "whole_season_deficit": _txt(дефіцит_сезону),
        "meaning": ("ratio of two aggregate ET deficits, seasonal deficit "
                    "over critical-phase deficit, clipped to [0,1]. "
                    "It cannot establish stress duration or temporal "
                    "overlap with the standing soil limitation"),
        "is_a_measured_stress_overlap": False,
        "is_a_duration_or_persistence_share": False,
        "interaction_interpretation": "ORIGINAL_UNVALIDATED_PROXY",
        "is_a_tuned_constant": False,
        "is_a_fitted_interaction_coefficient": False,
        "varies_by_field_crop_and_season": True,
        "provenance": провенанс,
        "why": None,
    }


def _склади(урожай, ефекти, доля):
    """All named compositions plus the ordering they must obey."""
    л = _склад_liebig(ефекти)
    а = _склад_аддитивний(ефекти)
    м = _склад_мультиплікативний(урожай, ефекти)
    вихід = {СКЛАД_LIEBIG: л, СКЛАД_АДДИТИВНИЙ: а,
             СКЛАД_МУЛЬТИПЛІКАТИВНИЙ: м, СКЛАД_СПІВОБМЕЖЕННЯ: None}
    if л is not None and м is not None and доля is not None:
        вихід[СКЛАД_СПІВОБМЕЖЕННЯ] = л + (Decimal("1") - доля) * (м - л)
    return вихід


def _керована_частина(урожай, групи, доля):
    """The same composition family over the management-addressable groups.

    Groups whose addressability is not declared are EXCLUDED and counted,
    because an undeclared mechanism must not quietly become addressable.
    """
    керовані = {к: з for к, з in групи.items()
                if з.get("is_addressable_by_management") is True}
    невідомі = sorted(к for к, з in групи.items()
                      if з.get("is_addressable_by_management") is None)
    if not керовані:
        return {"state": "NOT_ESTABLISHED", "physical_t_ha": None,
                "groups": [],
                "excluded_undeclared_groups": невідомі,
                "why": ("no mechanism group of this field-season declares "
                        "itself addressable by management")}
    ефекти = [з["physical_t_ha"] for з in керовані.values()]
    склади = _склади(урожай, ефекти, доля)
    центр = (склади[СКЛАД_LIEBIG] if len(керовані) == 1
             else (склади[СКЛАД_СПІВОБМЕЖЕННЯ]
                   if склади[СКЛАД_СПІВОБМЕЖЕННЯ] is not None
                   else склади[СКЛАД_LIEBIG]))
    return {
        "state": "EVALUATED" if центр is not None else "NOT_CALCULATED",
        "physical_t_ha": _txt(центр),
        "compositions_t_ha": {к: _txt(в) for к, в in склади.items()},
        "band_t_ha": {"low": _txt(склади[СКЛАД_LIEBIG]),
                      "high": _txt(склади[СКЛАД_МУЛЬТИПЛІКАТИВНИЙ])},
        "groups": sorted(керовані),
        "excluded_undeclared_groups": невідомі,
        "is_a_prescription": False,
        "names_no_dose_product_or_technology": True,
        "why": ("composed over the mechanism groups that a management "
                "decision can act on; the size of the corrective response "
                "is a separate question and is not answered here"),
    }


def _обрати_в_групі(записи, перевага):
    """One claim per mechanism group, chosen by MEASUREMENT METHOD.

    Never by magnitude. A mechanism measured two ways gives one group two
    candidates, and which one an approach uses is the whole point of the
    approach; picking the larger would silently mix the two approaches and
    make the ablation meaningless. Within one measurement method the
    largest declared magnitude of the group still wins, because there the
    candidates are genuinely different claims about the same mechanism.
    """
    найкращий = None
    найкращий_ранг = None
    for запис in записи:
        ранг = (перевага.index(запис["method"])
                if запис["method"] in перевага else len(перевага))
        if (найкращий is None or ранг < найкращий_ранг
                or (ранг == найкращий_ранг
                    and запис["physical_t_ha"] > найкращий["physical_t_ha"])):
            найкращий, найкращий_ранг = запис, ранг
    return найкращий


def _підхід(мітка, урожай, кандидати, доля_запис, price_gate, valuator,
            *, перевага=()):
    """One approach over one mechanism set. No money arithmetic here."""
    за_групою = {}
    for запис in кандидати:
        за_групою.setdefault(запис["group"], []).append(запис)
    групи = {}
    for ключ, записи in за_групою.items():
        обраний_запис = _обрати_в_групі(записи, tuple(перевага))
        if обраний_запис is not None:
            групи[ключ] = обраний_запис
    ефекти = [з["physical_t_ha"] for з in групи.values()]
    доля = _num(доля_запис.get("phi")) if доля_запис.get("phi") else None
    склади = _склади(урожай, ефекти, доля)
    # Which composition is reported as the central number, and why.
    if not групи or урожай is None:
        обраний, чому = None, ("ACTUAL_YIELD_MISSING" if урожай is None else
                               "NO_UNCAPPED_FACTOR_EFFECT_ESTIMATES")
    elif len(групи) == 1:
        # One mechanism: every composition collapses onto it. There is no
        # interaction question to answer and none is invented.
        обраний, чому = СКЛАД_LIEBIG, ("a single supported mechanism group: "
                                       "all compositions coincide and no "
                                       "interaction assumption is applied")
    elif склади[СКЛАД_СПІВОБМЕЖЕННЯ] is not None:
        обраний, чому = СКЛАД_СПІВОБМЕЖЕННЯ, (
            "several mechanism groups with an UNVALIDATED proxy from aggregate "
            "ET deficits: the selected centre is a provisional "
            "interaction scenario, not an observed co-limitation")
    else:
        # No measured weight: fall back to the law of the minimum, the
        # CONSERVATIVE pole, and say that the weight was unavailable rather
        # than pretending the interpolation ran.
        обраний, чому = СКЛАД_LIEBIG, (
            "several mechanism groups but no aggregate ET-deficit proxy: "
            "the conservative law-of-the-minimum pole is reported and the "
            "interpolation is NOT applied")
    центр = склади.get(обраний) if обраний else None
    низ = склади[СКЛАД_LIEBIG]
    верх = склади[СКЛАД_МУЛЬТИПЛІКАТИВНИЙ]
    оцінений = ({} if центр is None else valuator(
        центр, price_gate or {}, "HISTORICAL_DIAGNOSTIC_TRANSFERRED",
        "factor-conditioned gap composed across mechanism groups", None))
    упорядковано = (None if (низ is None or верх is None) else
                    низ <= (склади[СКЛАД_АДДИТИВНИЙ] or низ) <= верх)
    return {
        "approach": мітка,
        "state": ("EVALUATED" if центр is not None else "NOT_CALCULATED"),
        "why_not_calculated": None if центр is not None else чому,
        "selected_composition": обраний,
        "selected_composition_why": чому if центр is not None else None,
        "physical_t_ha": _txt(центр),
        "gross_uah_per_ha": _money(оцінений.get("gross_value_uah_per_ha")),
        "gross_state": оцінений.get("state"),
        "compositions_t_ha": {к: _txt(в) for к, в in склади.items()},
        "composition_sources": dict(ДЖЕРЕЛА_СКЛАДУ),
        "band_t_ha": {"low": _txt(низ), "high": _txt(верх)},
        "band_meaning": ("UNVALIDATED sensitivity bracket across independent "
                         "composition assumptions: neither a statistical "
                         "confidence interval nor a crop-physiological "
                         "attainable upper bound"),
        "composition_ordering_holds": упорядковано,
        "mechanism_groups": len(групи),
        "mechanism_group_keys": sorted(групи),
        "directions_represented": sorted({з["direction"] for з in групи.values()}),
        "reference_dependent_groups": sorted(
            з["group"] for з in групи.values() if з["reference_dependency"]),
        "uses_a_reference_dependent_mechanism": any(
            з["reference_dependency"] for з in групи.values()),
        "groups": [dict(з, physical_t_ha=_txt(з["physical_t_ha"]))
                   for _, з in sorted(групи.items())],
        # ── ЩО З ЦЬОГО ВЗАГАЛІ МОЖНА ВІДІГРАТИ ─────────────────────────
        # Складений розрив міряно проти ceiling, у якому частина
        # обмежень не є рішенням (на богарі — сезонний дефіцит
        # випаровування). Поділ оголошений, щоб потенційний розрив не
        # прочитали як адресовану суму.
        "addressable_groups": sorted(
            к for к, з in групи.items()
            if з.get("is_addressable_by_management") is True),
        "not_addressable_groups": sorted(
            к for к, з in групи.items()
            if з.get("is_addressable_by_management") is False),
        "addressability_unknown_groups": sorted(
            к for к, з in групи.items()
            if з.get("is_addressable_by_management") is None),
        # ── ТЕ САМЕ СКЛАДАННЯ, АЛЕ ЛИШЕ ПО КЕРОВАНИХ МЕХАНІЗМАХ ───────
        #
        # НАВІЩО ОКРЕМЕ ЧИСЛО. Повний складений розрив містить обмеження,
        # які рішенням не змінюються — на богарі це сезонний дефіцит
        # випаровування. Консультант, який бачить одну велику суму,
        # прочитає її як «стільки можна повернути», і це була б неправда.
        # Тому керована частина складається ТІЄЮ САМОЮ сімʼєю складів і
        # подається окремим числом. Сумувати її з повним розривом не
        # можна: вона його ЧАСТИНА, а не доданок.
        "addressable_only": _керована_частина(урожай, групи, доля),
        "addressable_only_is_a_subset_not_an_addend": True,
        "composed_gap_is_a_potential_gap_not_an_addressable_amount": True,
        "counterfactuals_by_group": {
            к: з.get("counterfactual") for к, з in sorted(групи.items())},
        "groups_may_have_different_counterfactuals": True,
    }


def _factor_orientation(actual, directions, price_gate, valuator):
    """Factor-conditioned YG2 orientation. Not Y4, not sum(9 petals).

    Two approaches run on the same field-season and BOTH are reported:

      ALL_SUPPORTED_MECHANISMS            every eligible mechanism group;
      REFERENCE_INDEPENDENT_MECHANISMS    only groups whose magnitude does
                                          NOT come from the local peer
                                          frontier that Y4 itself uses.

    The reference-independent approach is the one reconciled against Y4,
    because a mechanism priced off the same peer frontier is not an
    independent reading of the same gap. The difference between the two IS
    the entanglement diagnostic, reported rather than hidden.

    This remains a PARTIAL YG2: it composes the mechanism groups that have
    a quantitative historical effect, and the directions that have none are
    named, not counted as zero.
    """
    кандидати = _candidate_effects(directions)
    незалежні = [к for к in кандидати if not к["reference_dependency"]]
    доля = _співпадіння(directions)
    підходи = {
        # Fuller information: where a mechanism was measured against the
        # reference-frontier peers, that measurement is used.
        ПІДХІД_УСІ: _підхід(
            ПІДХІД_УСІ, actual, кандидати, доля, price_gate, valuator,
            перевага=sorted(REFERENCE_DEPENDENT_METRICS)),
        # Ablation: only magnitudes derived from this field alone.
        ПІДХІД_НЕЗАЛЕЖНИЙ: _підхід(
            ПІДХІД_НЕЗАЛЕЖНИЙ, actual, незалежні, доля, price_gate,
            valuator),
    }
    обраний = підходи[ПІДХІД_НЕЗАЛЕЖНИЙ]
    якщо_порожній = обраний["state"] != "EVALUATED"
    if якщо_порожній and підходи[ПІДХІД_УСІ]["state"] == "EVALUATED":
        # Nothing reference-independent survived. The fuller approach is
        # still shown, but it is explicitly NOT independent of Y4 and the
        # reconciliation says so instead of pretending otherwise.
        обраний = підходи[ПІДХІД_УСІ]
    центр = _num(обраний.get("physical_t_ha"))
    усі_центр = _num(підходи[ПІДХІД_УСІ].get("physical_t_ha"))
    незал_центр = _num(підходи[ПІДХІД_НЕЗАЛЕЖНИЙ].get("physical_t_ha"))
    покриті = {к["direction"] for к in кандидати}
    відсутні = [к for к in DIRECTIONS if к not in покриті]
    низ = _num(обраний["band_t_ha"]["low"])
    верх = _num(обраний["band_t_ha"]["high"])
    return {
        "state": ("FACTOR_CONDITIONED_PARTIAL_YIELD_GAP_TWO"
                  if центр is not None else "NOT_CALCULATED"),
        "why": обраний.get("why_not_calculated"),
        "origin_type": "MODELLED_ESTIMATE",
        "effect_evidence_class": "TRANSFERRED_EXTERNAL_OR_EXPLORATORY",
        "evidence_strength": "LOW",
        "model_version": VERSION,
        "actual_yield_t_ha": _txt(actual),
        "factor_counterfactual_yield_t_ha": (
            _txt(actual + центр) if (actual is not None and центр is not None)
            else None),
        "physical_t_ha": _txt(центр),
        "gross_uah_per_ha": обраний.get("gross_uah_per_ha"),
        "gross_state": обраний.get("gross_state"),
        # ── WHICH COMPOSITION, AND THE WHOLE FAMILY BESIDE IT ───────────
        "selected_approach": обраний["approach"],
        "selected_approach_why": (
            "a mechanism whose magnitude comes from the same local peer "
            "frontier as Y4 cannot give an independent reading of the same "
            "gap, so the reference-independent set is reconciled against Y4"
            if обраний["approach"] == ПІДХІД_НЕЗАЛЕЖНИЙ else
            "no reference-independent mechanism had a quantitative effect "
            "here, so the fuller set is reported and is NOT independent"),
        "selected_composition": обраний["selected_composition"],
        "selected_composition_why": обраний["selected_composition_why"],
        "approaches": підходи,
        "approaches_are_alternative_readings_not_additive": True,
        "composition_family": list(СКЛАДИ),
        "compositions_t_ha": обраний["compositions_t_ha"],
        "composition_sources": dict(ДЖЕРЕЛА_СКЛАДУ),
        "composition_ordering_holds": обраний["composition_ordering_holds"],
        "coincidence_weight": доля,
        "coincidence_weight_is_observed_overlap": False,
        "coincidence_weight_is_unvalidated_proxy": True,
        "main_yield_gap_estimate_is_calibrated": False,
        # ── UNCERTAINTY · UNVALIDATED MODEL SENSITIVITY ───────────────
        "sensitivity_t_ha": {
            "low": обраний["band_t_ha"]["low"],
            "central": обраний["physical_t_ha"],
            "high": обраний["band_t_ha"]["high"],
            # The two legacy comparators are KEPT, under their real names
            # and demoted to what they always were: the poles.
            "dominant_group_orientation": обраний["compositions_t_ha"][
                СКЛАД_LIEBIG],
            "no_overlap_upper_scenario": обраний["compositions_t_ha"][
                СКЛАД_АДДИТИВНИЙ],
        },
        "sensitivity_basis": (
            "low = law of the minimum (only the scarcest mechanism counts); "
            "high = multiplicative crop-model stress composition; the "
            "additive no-overlap sum lies between them and is reported "
            "under its own name"),
        "sensitivity_is_a_probability_or_guaranteed_interval": False,
        "band_is_a_statistically_calibrated_bound": False,
        "no_overlap_high_is_not_a_statistically_calibrated_bound": True,
        "band_spans_t_ha": (_txt(верх - низ) if (низ is not None and
                                                верх is not None) else None),
        # ── ENTANGLEMENT WITH Y4 · MEASURED, NOT ASSERTED ──────────────
        "independence_diagnostic": {
            "all_mechanisms_t_ha": _txt(усі_центр),
            "reference_independent_t_ha": _txt(незал_центр),
            "difference_t_ha": (_txt(усі_центр - незал_центр)
                                if (усі_центр is not None and
                                    незал_центр is not None) else None),
            "reference_dependent_groups_dropped": підходи[ПІДХІД_УСІ][
                "reference_dependent_groups"],
            "meaning": ("how much of the fuller estimate rests on a "
                        "mechanism that shares the local peer frontier "
                        "with Y4; the larger it is, the less the fuller "
                        "number is an independent second reading"),
            "selected_estimate_is_reference_independent": (
                обраний["approach"] == ПІДХІД_НЕЗАЛЕЖНИЙ),
        },
        "uses_y4_shortfall_as_arithmetic_input": False,
        "uses_y4_reference_yield_as_arithmetic_input": False,
        "may_share_y4_reference_peers": any(
            к["reference_dependency"] for к in кандидати),
        "does_not_claim_statistical_independence_from_y4": True,
        # ── WHAT IS STILL MISSING · NAMED, NOT ZEROED ──────────────────
        "comparison_is_a_complete_independent_second_yield_gap": False,
        # ── ПРОТИ ЧОГО МІРЯНО · І ЧОМУ ЦЕ НЕ Y4 ────────────────────────
        "counterfactuals_by_group": обраний.get("counterfactuals_by_group"),
        "groups_may_have_different_counterfactuals": True,
        "is_a_potential_gap_not_an_addressable_amount": True,
        "addressable_groups": обраний.get("addressable_groups"),
        "not_addressable_groups": обраний.get("not_addressable_groups"),
        "addressability_unknown_groups": обраний.get(
            "addressability_unknown_groups"),
        "addressable_only": обраний.get("addressable_only"),
        "addressable_only_is_a_subset_not_an_addend": True,
        "why_it_need_not_equal_y4": (
            "Y4 measures the gap to the best LOCAL rainfed peers, which are "
            "themselves water- and acidity-limited; this gap is measured "
            "against the per-mechanism ceilings of the agronomic models, "
            "one of which is a water-unlimited potential. Two different "
            "counterfactuals are not expected to agree and are never "
            "forced to"),
        "factor_model_is_complete": False,
        "interaction_calibrated": False,
        "interaction_model_kind": "ORIGINAL_EXPLORATORY_HEURISTIC",
        "interaction_model_is_published_science": False,
        "missing_for_complete_global_gap": [
            "a local experiment separating water stress from soil chemistry "
            "on this farm, which is what would calibrate the interaction "
            "rather than bracket it",
            "quantitative historical effects for the directions listed in "
            "directions_without_a_quantitative_historical_effect",
            "a crop-specific phenological weighting of the standing soil "
            "limitation, which is currently treated as whole-season",
        ],
        "groups": обраний["groups"],
        "mechanism_groups": обраний["mechanism_groups"],
        "mechanism_group_keys": обраний["mechanism_group_keys"],
        "direction_coverage_count": len(покриті),
        "directions_with_a_quantitative_historical_effect": sorted(покриті),
        "directions_without_a_quantitative_historical_effect": відсутні,
        "total_directions": len(DIRECTIONS),
        "uncovered_directions_are_not_zero": True,
        "is_sum_of_nine_petals": False,
        "is_strict_p2_booking": False,
        "is_an_action_prescription": False,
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
