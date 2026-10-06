# Y0 factual snapshot status · 2026-10-06

**Status:** VALIDATION COMPLETE · NOT A CANONICAL REFERENCE METHOD · NO RAW PRIVATE DATA

## Snapshot

- `snapshot_id`: `y0-8da514d392c68dbd322a`
- factual source period: completed history 2021–2025; partial season 2026
- Git revision at run: `68331ee72239ea9e159649e4440e7104073faa2d`
- corrected validator version: `Y0 factual status, partial-source coverage and
  join-safety validation v2`; its byte SHA-256 is recorded in the generated
  input manifest.
- source identity: SHA-256 values and logical roles are in
  `Y0_INPUT_SNAPSHOT_MANIFEST.json`; no private path or source row is tracked.

## Accounted factual yield rows

| Status | Rows | Meaning in this snapshot |
|---|---:|---|
| `COMPLETED` | 569 | 524 completed 2021–2025 plus 45 final 2026 results |
| `DOCUMENTED_ZERO_OR_FAILURE` | 0 | no explicit failure/final-zero evidence is present in the source |
| `UNFINISHED` | 88 | 2026 null result with no harvest evidence; not a zero yield |
| `UNKNOWN` | 0 | no unclassifiable source row in this run |
| **Total accounted** | **657** | all source yield rows |

The 2021–2025 historical completed count is **524** and matches the tracked
dataset-composition manifest. 2026 is row-level: completed crop results are
19 winter wheat, 22 winter rapeseed and 4 pea; unfinished rows are 48 maize,
23 soybean and 17 sunflower.

## Factual safety findings

- factual grain: `FIELD × CROP × HARVEST SEASON`; original source record
  identity remains only in the private output;
- duplicate factual grains: 0; no aggregation or overwrite was performed;
- yield ↔ weather: 657/657 factual rows matched at one-to-one grain, with no
  multiplication;
- yield ↔ operations: 1 crop-identity conflict was quarantined from that join;
  the factual yield row remains retained. Operations are partial, not complete
  history merely because a record exists;
- yield ↔ soil: context-only relationship; Y0 does not treat later soil cards
  as historical measurements;
- price availability was not used to remove or alter any physical yield row.

## Coverage semantics

The current private source has **24 soil cards / source identities** and **22
deep-profile product fields**. These are different populations: source-side
cards are not published as a product-field count. The corrected coverage output
therefore reports `soil_cards`, `soil_source_identities`,
`deep_profile_product_fields`, and `yield_rows_with_soil_context` separately.

Y0 has 569 completed physical rows available for later candidate-reference
evaluation. All 569 are weather-linked in this source snapshot, but this is not
a global Y1 eligibility claim: trajectory/history and other candidate-specific
requirements remain separately unassessed by Y0.

Each source inventory entry now has aggregate temporal coverage. The current
registry is `NOT_APPLICABLE`; soil context and composition parameter dates are
`NOT_DECLARED` where their sources expose no usable date; present row-based
sources state their observed season/date range.

## Scope boundary

Y0 selected no yield reference and calculated no physical gap, historical loss,
causal attribution, money attribution, action response, PREPLANNING_GROSS or
Planning recommendation. Its next dependent validation stage is Y1 candidate
references.
