# Y4 canonical attainable reference — 03-A implementation (R3)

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
