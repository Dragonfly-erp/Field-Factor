# Y4 canonical attainable reference — 03-A implementation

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
runtime/python.exe -X utf8 перевірки/канонічна_ідентичність_поля.py
```
