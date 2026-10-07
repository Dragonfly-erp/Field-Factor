# Y4 canonical attainable reference — 03-A implementation (R1)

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
