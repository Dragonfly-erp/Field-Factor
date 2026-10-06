# Y1 · Candidate physical references

**Status:** VALIDATION / EXPERIMENTAL / NOT CANONICAL METHOD / NO RAW PRIVATE DATA

This package implements candidates for comparison and later validation; it does
not select a FieldFactor reference, calculate a physical gap/loss, calculate
money, attribute causes, calculate action response, or produce Planning
recommendations. Y4 remains the Owner decision gate for a future canonical
physical reference.

## Candidates

| Method | Estimand | Target exclusion | Minimum support | Honest unavailable state |
| --- | --- | --- | --- | --- |
| `internal_loo_median` | Internal same-crop comparator | All target-field rows excluded | 3 non-target completed rows | `REFERENCE_NOT_ESTABLISHED_INSUFFICIENT_SUPPORT` |
| `own_field_trajectory` | Earlier same-field/crop trajectory | Target and later seasons excluded | 2 earlier completed rows | `REFERENCE_NOT_ESTABLISHED_SHORT_HISTORY` |
| `conditional_seasonal_upper` | Weather-linked, same-crop actual-season empirical P90 comparator | All target-field rows excluded | 3 weather-linked non-target rows | `REFERENCE_NOT_ESTABLISHED_WEATHER_OR_SUPPORT` |

The conditional candidate is an empirical comparator with a weather-link
dependency. It is not a claim that the calculated number is a persistent
physical ceiling. The internal and trajectory candidates deliberately answer
different questions and are not added together.

Legacy 80% and P90 remain comparison baselines only. Price is neither read nor
used as a physical-reference eligibility gate.

## Reproduction

Run against the authorized private workspace; target-level output stays there:

```powershell
runtime/python.exe -X utf8 "перевірки/y1_candidate_references.py" --private-root "<private work root>" --write-private --tracked-output-dir "docs/validation/yield-reference/y1"
```

Tracked JSON contains only aggregate counts, method specifications and source
hashes. It must not contain field identities, raw yields, geometry, operation
rows or private paths.
