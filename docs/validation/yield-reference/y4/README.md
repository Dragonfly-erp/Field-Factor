> **14.10.2026 · чинне приймання конкретного набору:** [рішення Власника](OWNER_ACCEPTANCE_2026-10-14.md). Поточний реєстр прив’язаний до точних оригіналів; 569 діагностичних / 174 кваліфікованих / 56 умовно грошово придатних рядків. INITIAL не перейменовано на CALIBRATED. Нижче — історія реалізації, не скасування нового рішення. MERGE_GO = NO.

# Y4 canonical attainable reference — 03-A implementation (R6)

Status: **IMPLEMENTATION / INITIAL PROFILE / NOT YET CALIBRATED / NO MONEY /
NO CAUSE / NO RAW PRIVATE DATA**.

Y0–Y3 were validation of experimental candidates. `DEC-030` and `DEC-031`
closed the method; `FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1` §9
records it. This directory holds the aggregate, non-identifying output of the
**first bounded implementation** of that closed method.

The canonical question is unchanged:

> what yield was realistically attainable for THIS field, for THIS crop, under
> the ACTUAL conditions of THIS completed season?

Canonical grain: `FIELD × CROP × COMPLETED SEASON`. Reference class:
`REALISTIC MODELED UPPER`. Primary engine: **local peer frontier**.

## What is here

| file | content |
|---|---|
| `Y4_METHOD_SPECS.json` | self-description of the method: cascade, estimators, field-type rule, similarity hierarchy, calibration grain, candidate grid, ranking keys, signed-output definitions |
| `Y4_REFERENCE_SUMMARY.json` | aggregate run diagnostics per farm × crop: coverage, fallback distribution, effective peer support, stability band, challenger disagreement, acceptance cases |

Both files are aggregate only. They never contain field codes, massif or
settlement names, coordinates, raw yields, lab rows or private paths. Fields
named in acceptance cases carry a **masked registry position**, not a code; the
mapping between position and code lives only in the private data.

## R1 hardening

R1 repaired five places where R0 produced a precise number from weak,
season-incompatible or temporally invalid evidence:

- **support is no longer louder than evidence** — `raw_peer_count`,
  `weight_effective_count`, `similarity_evidence_mass` and
  `evidence_adjusted_effective_support` are four different quantities, and the
  last one is what qualifies a canonical reference. A peer with no comparable
  feature contributes exactly zero evidence;
- **no canonical reference leaves the target season silently** — raw
  same-crop pooling across years is gone; cross-season evidence enters only
  through an explicit `SEASON_NORMALISED_ANALOGUE` conditioning;
- **acquired soil state is temporally enforced** — pH/P/K/Mg/S participate
  only when measured strictly before the target season; the measurement is
  kept as later context with provenance, never deleted;
- **a profile that is not accepted emits no canonical truth** — acceptance is
  a second axis beside the lifecycle status, and it requires season-blocked
  (leave-one-season-out) validation;
- **the observed result challenges the reference** — an actual above the
  declared stability band marks `REFERENCE_CHALLENGED_BY_OBSERVED_RESULT`,
  lowers confidence and blocks money eligibility, without changing the
  reference value.

Three use states replace one: `REFERENCE_ESTABLISHED`,
`REFERENCE_DIAGNOSTIC_ONLY`, `REFERENCE_NOT_ESTABLISHED`; and
`reference_money_eligible` is a separate eight-condition gate. Coverage fell
on purpose: fewer defensible references beat many weak ones.

## R2 frontier scale calibration

R2 closed the one statistical boundary R1 left open: the global upper-coverage
band was a developer hypothesis that moved P90 shortfall by 2.8 t/ha, which is
the scale the next step turns into currency.

- the global band is **gone** and is not replaced by another global number;
  the upper level `q` is now a `FARM × CROP` profile parameter;
- the canonical estimator is the **similarity-weighted conditional quantile**
  only, because it has an interpretable calibration claim; the upper-mass mean
  stays a challenger and estimators are never averaged;
- `q` is calibrated by its own property — the out-of-fold share of
  `actual <= reference` compatible with `q`, tested with a **Wilson** interval,
  never by yield prediction error. A sample that cannot discriminate
  calibration states yields no profile;
- selection is **nested leave-one-season-out**: parameters for a fold are
  chosen from the remaining seasons only, and the fold-selected `q` values are
  reported;
- the cross-season conditioned route is validated in its own right, by a
  shadow run compared against the same-season canonical reference — never
  against the target actual — and an unvalidated route is never money-ready;
- money readiness now requires `support_confidence` in {MEDIUM, HIGH} and
  keeps route identity.

## R3 q-uncertainty propagation and robust shortfall

The last arbitrary crop-level gate on the SPREAD of `q` is gone, and nothing
global replaced it. `max_selected_q_iqr` is `None`,
`q_spread_is_acceptance_authority` is `false`, and
`final_q_must_lie_within_fold_range` is `false`. The mixed-`q` nested
validation survives as a diagnostic and states so:
`season_blocked.is_acceptance_authority = false`.

Acceptance is now a **non-empty supported `q` set**. Every level of the grid is
validated on its own by the already-accepted R2 method — nested season-blocked
folds with `q` held fixed, pooled out-of-fold Wilson quantile calibration,
evidence support, overreach rate, zero raw cross-season canonical rows. Each
unsupported level carries a named reason.

```
Q_WELL_IDENTIFIED     at most 2 supported levels
Q_WEAKLY_IDENTIFIED   3 or more supported levels
Q_NOT_IDENTIFIED      empty set, no canonical reference for the crop
```

Set width decides nothing: `width_decides_money = false`,
`spread_threshold_used = null`. The central level is picked from the supported
set alone, by out-of-fold quantile calibration error, then evidence support,
then fallback depth, then the `q` value — never by reference size, gap size or
money (`chosen_for_bigger_reference_or_money = false`).

The uncertainty is then **propagated**: every reference is recomputed under
every supported level, giving `REFERENCE_SCALE_UNCERTAINTY` with
`reference_q_min/max_t_ha`. It combines with the R1 stability band into
`SUPPORTED_REFERENCE_BAND`, aggregated as the **maximum of named components**
(never a quadrature) and decomposable through `components_c_ha`. Neither is a
confidence interval and both say so.

Money is gated on `ROBUST_SHORTFALL_ESTABLISHED`: the supported lower bound
must lie above the actual yield **and** a reference must exist under every
supported profile. A non-robust shortfall stays visible as physics with
`SHORTFALL_NOT_ROBUST` and the money reason
`SHORTFALL_NOT_ROBUST_TO_REFERENCE_UNCERTAINTY`. Rows with no central
shortfall are not given that reason — an outperformance is not a refusal.

Extreme gaps are never capped and never discarded for being large. They raise
`EXTREME_GAP_REVIEW_REQUIRED` and must pass an automated source-integrity
check (row exists, field in registry, crop and season consistent, units valid,
yield positive, `Y0` says the season is completed) before money. No corrected
yield is ever invented: `corrected_yield_invented = false`.

Measured on the farm: 569 completed targets, 289 canonical, 251 diagnostic
only, 29 not established; 205 physical shortfalls, 52 robust, 31 money-ready
after all gates. Robustness alone removed 153 rows from money, 35 of them with
no other reason. All four accepted crops are `Q_WEAKLY_IDENTIFIED` — the data
genuinely does not pin the level down, which is why the fact is propagated
rather than thresholded.

For audit only, both discarded thresholds are reproduced in
`old_q_spread_rules_audit`. They give the identical answer (3 crops, 200
canonical, 14 money-ready), so the choice between them was never the binding
question. R3 admits one further crop that the old rule rejected on a spread of
0.125 although all five grid levels pass on their own — and that crop supplies
17 of the 31 money-ready rows.

Cross-season tolerances from R2 are unchanged: 10 overlaps, median ≤ 0.15,
P90 ≤ 0.35, |median bias| ≤ 0.10.

## R4 empirical local peer frontier

Authority: `DEC-032` and
`FIELDFACTOR_YIELD_REFERENCE_METHOD_AMENDMENT_1_1`. §9 of the validation
programme is amended, not rewritten.

The canonical upper level is no longer the similarity-weighted conditional
quantile. It is the **demonstrated upper level of comparable peer fields in
the same completed season**: distinct qualifying peer fields sorted by their
observed target-season yield, canonical centre = median of the top three.
`top5_center`, `leave_max_top3_center` and the raw `observed_peer_max` are
exposed beside it; the single maximum is never canonical. One field is one
vote regardless of how many rows it contributes. The counts three and five
are versioned operating choices, not biological law.

The evidence no longer helps select itself. The canonical comparator context
is `SEASON_EXCLUDED_REFERENCE_TYPE(Y)` — in the target season no yield
classifies any field. `PAIRWISE_LEAVE_OWN_RESULT_TYPE(Y)` remains as the
sensitivity challenger, and the conclusion must survive **both**
constructions; where it does not, `COMPARATOR_MEMBERSHIP_UNSTABLE` and no
money. No percentage threshold is used anywhere in that judgement. The ≥ 3
eligible-year rule is unchanged and the Screen 02 displayed type is untouched
(0 code mismatches, 105 ↔ 105).

Behavioural type is comparison context, not physical equivalence:
`PHYSICALLY_SUPPORTED` / `BEHAVIOURALLY_SUPPORTED` / `WEAK_CONTEXT_ONLY`.
Missing physical data never removes a field from the product; weak context
never creates historical money. Within-layer evidence coverage now scales a
layer's weight in **support** by the share of its catalogue features actually
compared — one observed structural feature no longer weighs as much as a
described structural profile. Distance is unchanged.

Uncertainty is an inspectable range over the supported empirical centres
across both constructions, not a confidence interval. A shortfall is robust
only when the actual lies below the lowest of them.

`q` keeps all of its R1–R3 machinery and becomes a challenger: its reference,
its supported range and its disagreement are exposed, never averaged in.
Materiality is judged by whether the money conclusion changes, not by a
cosmetic percentage; when it does, `Q_CHALLENGES_EMPIRICAL_FRONTIER` blocks
money. Own field trajectory no longer multiplies the canonical reference and
is exposed as context. Cross-season conditioning must have local
demonstration: a conditioned number above everything the farm actually showed
that season becomes diagnostic only, visible and uncapped. The source
integrity check is renamed `SOURCE_INTEGRITY_PASS` and states that it is not
agronomic verification; an extreme gap blocks money until substantive review.

Measured on the farm: 569 completed targets, 248 canonical, 280 diagnostic
only, 41 not established. The working level comes from the demonstrated peer
upper group in 218 records and from the conditional fallback in 310. 202
physical shortfalls, 149 robust, **41** money-ready after all eleven gates.

## R5 empirical frontier authority closure

R4 made the demonstrated peer upper level primary, but the **pool** it was
computed over was still shaped by parameters chosen by the `q` profile. `q`
stopped being the final estimator while continuing to control comparator
membership — the result, one step earlier. R5 separates the two decisions.
No new architecture: this is a consistency repair inside `DEC-032` and
Amendment 1.1.

**`EMPIRICAL_COMPARATOR_PROFILE`**, grain `FARM × CROP`, contains only
pool-shaping parameters — similarity weight preset, bandwidth, support and
evidence gates, other-type penalty, structural-evidence requirement. The
upper level `q` is **not an axis and not a criterion**. The ranking keys are a
closed list, machine-checked at import:

```
1. same_season_fallback_depth_mean
2. evidence_adjusted_peer_support
3. comparator_membership_stability
4. peer_membership_sensitivity
5. complexity
   coverage — final tie-break only
```

Depth ranks first deliberately. With peer support first, selection
systematically preferred **wider** pools, and the widest pool in the cascade
is "every field of the farm of any type" — exactly what the method calls weak
context; support then measured size rather than comparison quality. On maize
2022 that made the broad farm top-3 of 10.35 canonical instead of the
comparable-peer top-3 of 7.64.

Admissibility bounds are **computability** bounds, not quality bars: at least
three targets with a frontier and non-zero mean evidence support. No coverage
floor.

A behavioural guard holds the main invariant numerically: across `q` levels
0.70 / 0.80 / 0.90 the qualifying peer identities, `top3`, `top5` and
`leave_max_top3` are identical; a negative control proves that changing the
**comparator** parameters does move them. Comparator metrics never measure
frontier height (`frontier_height_measured = false`).

Each record now names **both** profiles separately
(`empirical_comparator_profile_id/version/state` and
`q_challenger_profile_id/version/state`). An unaccepted `q` profile does not
invalidate an otherwise defensible empirical reference, but no canonical
number exists without the comparator profile that selected its peers.

The legacy `support_confidence MEDIUM/HIGH` **money gate is removed**, not
retuned: R4 changed the scale that label was validated on, and inventing a
replacement threshold or lowering `0.5` to recover rows would both be
fitting. It stays as a descriptive evidence summary and can no longer reverse
a row that passes the explicit gates. Measured effect: money-ready **30 → 54**;
the 24 affected rows are returned as a private review pack for the
coordinator and are not accepted automatically.

Historical money is now **same-season empirical frontier only**. The R4
ambiguity ("≥ 5 peers OR validated fallback" in prose against an
unconditional frontier requirement in code) is closed conservatively:
`fallback_shortfall_money_ready = false` until a separate Owner GO admits it.

The falsy-zero construct in central-`q` selection (`value or 9.9`) is removed:
a zero calibration error is the best possible value, not a missing one.

Measured: 569 targets, 281 canonical, 249 diagnostic only, 39 not established;
working level from the demonstrated peer upper group in 173 records, from the
fallback in 357; 207 physical shortfalls, 102 robust, 54 money-ready.
Comparator profiles accepted for five crops of eight. `WEAK_CONTEXT_ONLY`
remains 411 and was deliberately not reduced.

## R6 same-season empirical coverage completion

R5 left 357 targets on the fallback and 36 with no reference at all, while the
farm actually held other fields of the same crop in the same completed season.
The system said "no local reference" where evidence existed. No method change:
the source order was already decided (`DEC-032`, Amendment 1.1); R6 finishes it.

```
1. QUALIFIED_SAME_SEASON_EMPIRICAL    evidence-qualified pool  → canonical / money
2. DIAGNOSTIC_SAME_SEASON_EMPIRICAL   same-season low-evidence → diagnostic only
3. q / season-conditioned fallback                             → diagnostic only
4. REFERENCE NOT ESTABLISHED          no same-season evidence at all
```

The rule is one line: if at least **three other usable fields** of the same crop
and the same completed season exist, a same-season working level MUST be built.
The target never counts itself, missing yield never becomes zero, peers are
never fabricated.

The diagnostic branch no longer also demands the Kish `minimum_weight_effective_count`.
That gate measures weight **concentration** and qualifies a step as a producer of
a *canonical* number; it has no bearing on "what did neighbouring fields show
this year". It was refusing **61 targets** that had between 3 and 28 other
same-crop, same-season fields. Concentration stays visible through support and
the confidence label. No evidence threshold on the qualified path was loosened.

A diagnostic level is a level, never money: `reference_status = DIAGNOSTIC_ONLY`
and `shortfall_money_ready = false`, unconditionally, with a dedicated guard and
a behavioural test.

Measured: 569 completed targets — **173 qualified**, **396 diagnostic**, **569
total same-season**, **0 fallback**, **0 not established**. Full coverage is a
property of this farm: the minimum across the base is exactly three other fields
(four pea 2026 targets). Money-ready is **55**, every one from the qualified
path.

Case effects: maize 2024 replaced a 16.14 cross-season number — above everything
the farm showed that year — with the local 11.50 from 13 fields; rapeseed 2024,
which had zero qualified peers in R5, now has a diagnostic level of 3.42 built
from the 24 other rapeseed fields of that season, and still no money. Wheat 2023
(7.97), maize 2022 (7.64) and soy 2025 (3.63) are unchanged.

## What the engine does not do

No historical causal money, no cause attribution, no future action response, no
prices, no doses, no Planning, no zoning, no prescription, no pre-harvest
forecast of the current season. The legacy universal 80 % rule stays a
`LEGACY COMPARATOR` and is not applied here.

Profiles are created per `FARM × CROP` with status
`INITIAL_NOT_YET_CALIBRATED`. They may produce references where support is
adequate; they must not call their output `CALIBRATED`. Where no candidate
passes the admissibility bounds, the outcome is
`CALIBRATION_NOT_RECOMMENDED_INITIAL_DEFAULT_ACTIVE` — calibration is not
invented, and insufficient calibration is not a zero gap.

## Reproducing

```
runtime/python.exe -X utf8 перевірки/еталон_03a.py \
    --private-root <work root> --farm-id <id> --field-prefix <prefix> \
    --terrain <terrain json> --source <registry xlsx> \
    --screen02 <legacy screen 02 payload> \
    --write-private --tracked-output-dir docs/validation/yield-reference/y4
```

Behavioural guards (synthetic identities only):

```
runtime/python.exe -X utf8 перевірки/test_еталон_03a.py
runtime/python.exe -X utf8 перевірки/канонічна_ідентичність_поля.py \
    --private-root <work root> --field-prefix <prefix> --source <registry xlsx>
```
# Виконання погодження 14.10.2026

[Перевірка фактичного API, грошового допуску та браузера](OWNER_ACCEPTANCE_VERIFICATION_2026-10-14.md).
