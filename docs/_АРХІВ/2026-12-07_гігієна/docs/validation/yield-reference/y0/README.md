# Y0 · factual data truth / reproducible snapshot

**Status:** VALIDATION · NOT A CANONICAL YIELD METHOD · NO RAW PRIVATE DATA

Y0 establishes what factual source rows exist, their explicit result status,
their safe factual grain, and which future joins may or may not be used. It
does not calculate a yield reference, physical gap, historical loss, money,
action response, or Planning recommendation.

## Reproduction

Run the versioned validator with the private work root. It writes identifying
row-level outputs only inside that private root and writes only aggregate,
non-identifying summaries in this directory.

```text
runtime/python.exe -X utf8 "перевірки/y0_factual_data_truth.py" ^
  --private-root "<private work root>" ^
  --write-private ^
  --tracked-output-dir "docs/validation/yield-reference/y0"
```

The private work root is not a Git input. It contains the authoritative
``_АІК_база`` and ``_АІК_звіт`` trees. Tracked artifacts record logical source
roles and SHA-256 hashes, never field identities, geometries, raw operational
rows, or identity-linked laboratory records.

## Y0 status semantics

Each factual yield record has exactly one status:

- `COMPLETED` — final/observed source result;
- `DOCUMENTED_ZERO_OR_FAILURE` — only with explicit failure/final-zero evidence;
- `UNFINISHED` — source evidence supports an open/non-final result;
- `UNKNOWN` — Y0 cannot honestly determine the state.

A numerical zero alone is never silently treated as a documented failure.
Price availability is not a physical-row eligibility gate.

## Source requirement model

- `CORE_REQUIRED`: field registry and yield history. If either is unavailable,
  Y0 cannot establish factual row truth and stops honestly.
- `COMPOSITION_ACCEPTANCE`: the private composition parameter. It is required
  by the separate source-required composition guard; Y0 never invents it.
- `OPTIONAL_DEPENDENT`: weather, operations, soil, protection and prices.
  Missing context stays `MISSING`, blocks only its dependent claim, and never
  removes a factual yield row or becomes a successful zero-match join.

Y0 reports completed physical rows available for later candidate evaluation
separately from weather-linked readiness, trajectory/history readiness and
candidate-specific future requirements. It does not implement Y1 eligibility.

The snapshot ID identifies the input-source snapshot. The manifest separately
records `git_sha`, schema and method version so the same source snapshot can be
distinguished across validation-code revisions.

## Tracked outputs

- `Y0_INPUT_SNAPSHOT_MANIFEST.json` — input identity, hashes and aggregate results;
- `Y0_ROW_STATUS_SUMMARY.json` — aggregate status counts;
- `Y0_DUPLICATE_SUMMARY.json` — collision finding with no aggregation rule;
- `Y0_JOIN_CONFLICT_SUMMARY.json` — safe cardinality and quarantined-conflict summary;
- `Y0_COVERAGE_ELIGIBILITY_SUMMARY.json` — coverage and factual eligibility only.

`FIELDFACTOR_DATASET_COMPOSITION_MANIFEST_V1.json` remains the existing product
composition authority. Y0 verifies/reuses it; it does not create a second
manually maintained composition truth.
