# Y1 — Candidate physical references

**Status:** VALIDATION / EXPERIMENTAL / NOT CANONICAL METHOD / NO RAW PRIVATE DATA

This package implements candidates for comparison and later validation; it does
not select a FieldFactor reference, calculate a physical gap/loss, calculate
money, attribute causes, calculate action response, or produce Planning
recommendations. Y4 remains the Owner decision gate for a future canonical
physical reference.

## Candidates

| Method | Estimand | Target exclusion | Minimum support | Honest unavailable state |
| --- | --- | --- | --- | --- |
| `type_crop_loo_analogue` | Approved current type × crop internal analogue | Every row of the target field | 5 non-target rows | broader crop → not established |
| `raw_own_field_trajectory` | Earlier same-field/crop median baseline | Target and later seasons | 2 earlier rows | unavailable, not zero |
| `partial_pooled_own_field_trajectory` | Earlier own history cautiously shrunk toward prior internal pool | Target and later seasons | 5 pool rows | prior analogue → not established |
| `conditional_weather_physical_upper` | Actual-weather nearest-neighbour upper comparator using source-linked persistent USDA soil texture where available | Every row of the target field | 5 weather-complete rows | weather/crop fallback → prior analogue → external unavailable → not established |
| `empirical_same_season_crop_p90` | Same-season/crop P90 baseline | Every row of target field | 3 non-target rows | baseline only |

The actual conditional candidate uses source weather variables (precipitation,
ET0, water deficit and radiation) and source-linked persistent USDA soil
texture where it is available. The current private Screen 02 type payload has
no approved direct join to Y0 field IDs, so type × crop uses its explicit broader
crop fallback rather than guessing a mapping. The P90 baseline is explicitly
*not* weather conditioning. Deep soil cards are not a gate for the factual
rows.

The aggregate candidate summary separates **direct-established** references,
**fallback-established** references and **reference-not-established** cases.
It also records direct-path blockers separately: a fallback is not reported as
either a direct type × crop result or a missing reference. This path accounting
is validation metadata for Y2/Y4, not a canonical selection.

Candidate values are normalized from source **ц/га** to **t/ha**. Total tonnes
are reported only with the explicitly named registry/accounting area role;
they are `NOT_CALCULATED` when that area is absent.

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
