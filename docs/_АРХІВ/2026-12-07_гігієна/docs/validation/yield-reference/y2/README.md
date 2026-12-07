# Y2 · time-respecting validation of physical-reference candidates

**Status:** VALIDATION / EXPERIMENTAL / NOT CANONICAL / NO MONEY

This package evaluates the Y1 candidate producers with historical information
only. It does not calculate a physical gap, loss, cause, money, action response
or Planning recommendation. Y4 remains the Owner stop for choosing any future
canonical physical reference.

## Reproduction

Run with the private work root that contains the authoritative `_АІК_база` and
`_АІК_звіт` trees. Target-level outputs remain there; the tracked JSON is
aggregate and contains no field IDs, massif labels, geometry or raw yields.

```text
runtime/python.exe -X utf8 "перевірки/y2_time_respecting_validation.py" ^
  --private-root "<private work root>" ^
  --write-private ^
  --tracked-output-dir "docs/validation/yield-reference/y2"
```

## Validation design

Primary temporal folds are:

| Training seasons | Held-out completed season | Targets |
| --- | --- | ---: |
| 2021–2023 | 2024 | 97 |
| 2021–2024 | 2025 | 132 |
| 2021–2025 | completed 2026 only | 45 |

There is no random row shuffle. The auxiliary spatial test holds out an entire
existing registry `масив` from training for external-reference candidates. It
does not evaluate own-field trajectory candidates because removing the field's
own past changes their declared estimand.

## What is measured honestly

`Y2_VALIDATION_SUMMARY.json` reports, by candidate and split:

- availability and fallback path;
- reference-versus-observed MAE and bias in t/ha;
- the share of observed yield at or below the reference;
- cohort-IQR proxy coverage;
- weather completeness, direct-path blockers and chronic-low-field subgroup
  diagnostics.

For the conditional weather/physical candidate it also reports:

- leave-one-weather-feature-out sensitivity for precipitation, ET0, water
  deficit and radiation;
- ablation of the persistent USDA-texture cohort restriction where that direct
  context path is actually available;
- performance stratified by the actual direct, fallback or unavailable path.

Sensitivity is a robustness diagnostic only: it is neither causal weather or
soil contribution nor generic feature importance. The small `1e-12` tolerance
in the output is solely floating-point equality bookkeeping, not an agronomic
threshold. Direct and fallback paths are intentionally not hidden inside one
aggregate performance number.

These are diagnostics, not observed counterfactual loss errors. Factual yield
data cannot identify a causal false-positive or false-negative rate, so both
remain explicitly `NOT_OBSERVED_COUNTERFACTUAL`.

## Current snapshot findings requiring no method decision yet

- The type×crop candidate has no approved direct type-to-Y0 identity join;
  its established references are explicitly broader-crop fallbacks.
- The conditional weather/physical candidate is often established through the
  weather/crop fallback, not its direct weather-plus-persistent-context path.
- Same-season median and P90 baselines are not available for a genuine
  before-season temporal prediction split. They remain comparison baselines,
  not failed factual records.

These observations are for Y3/Y4 comparison. They do not select a candidate or
cancel the legacy 80% comparator.
