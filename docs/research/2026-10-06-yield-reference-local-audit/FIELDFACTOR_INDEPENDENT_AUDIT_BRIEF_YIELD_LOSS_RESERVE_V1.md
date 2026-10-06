# FieldFactor Independent Audit Brief Yield Loss and Reserve

| Status | Request for an independent method and implementation audit |
|---|---|
| Recipient | Independent auditor with GitHub access to the FieldFactor repository |
| Decision owner | Farm/product owner |
| Scope | Yield loss, attainable yield, causal mechanisms, recoverable potential and the data model needed before any UI implementation |
| Not a request for | Season planning, prescription rates, budget approval, execution tasks or zoning |

## Purpose

FieldFactor is an agronomic decision product for one farm, Агроінвест. Its central task is to help the owner understand each field: how it performs, where it underperforms, what may be limiting it, and what future instruments could potentially reduce that loss.

We need an independent assessment of the correct way to build the engine behind this task before it is implemented in the interface.

The desired outcome is not a cosmetic report and not a simple ranking. It is a defensible operating model that can later show, for each `field × crop × year`:

1. the actual yield;
2. a transparent attainable / expected reference;
3. the physical yield gap and, only after that, the monetary envelope;
4. the mechanisms that may explain the gap;
5. the possible contribution of a specific future instrument to reducing that gap;
6. evidence, missing data, alternative explanations and uncertainty.

The auditor is explicitly free to challenge the current approach, replace its statistical method, add defensible external research, propose different comparators, or introduce a stronger causal/econometric framework. Do not preserve an existing method merely because it is already coded. When a recommendation conflicts with a locked product contract, identify the exact conflict and explain the change needed for an Owner decision.

## Questions the audit must answer

### 1. What should “attainable yield” mean here?

We do not want a generic regional potential, a single best observed yield, or an unsupported target. We need a practical, auditable definition for a rainfed farm with heterogeneous fields and crop rotation.

Please propose the appropriate reference architecture for these three distinct questions:

| Question | Meaning |
|---|---|
| Farm analogue gap | How far did this field-crop-year lag relevant internal analogues in the same season? |
| Field trajectory gap | Did this particular field underperform its own expected level for this crop and this seasonal context? |
| Agronomic constraint gap | Is there credible evidence that soil, weather, preceding crop, sowing, nutrition, protection, tillage or another factor limited the result? |

These three views must **not** be mechanically added. The auditor should specify how they relate to one canonical yield / money envelope without double counting.

The owner specifically requires that the model not miss this case:

> A crop such as winter rapeseed has a highly favourable season, the field is otherwise capable of a stronger result, but the actual yield is poor. This is a material loss signal even if a simplistic group comparison would smooth it out.

### 2. How should the farm use its own historical data?

Assess how to use:

- same crop, same year, same field type comparisons;
- wider crop cohorts when the close cohort is too small;
- the field’s own historical performance across all crops;
- the field’s own history for the same crop;
- year / crop / weather effects;
- field-by-year deviations;
- crop rotation and previous-crop effects.

Please recommend an explicit model or algorithm. A hierarchical, mixed-effects, Bayesian, robust regression, counterfactual or another defensible method is allowed. Explain the grain, fallback logic, minimum sample rules, shrinkage / pooling if needed, and how every output can be audited by an agronomist.

The method must never let a field be its own comparator.

### 3. How should 2026 be handled?

Do not treat the whole year as either fully complete or fully unusable. The repository contains a mixed state:

| 2026 status | Rows | Interpretation required |
|---|---:|---|
| Positive yield plus harvest date | 45 | Observed result; eligible for seasonal analysis after normal quality checks |
| Zero yield and no harvest date | 88 | Not a zero yield, not a loss and not a completed result; may still carry weather/operation context |

The 45 observed results consist of 19 winter wheat, 22 winter rapeseed and 4 pea records. The 88 unclosed rows are 23 soybean, 48 maize and 17 sunflower records.

Recommend exactly how the 45 observed outcomes should enter the historical / current-season model, and how the other 88 should be represented without silently disappearing or becoming zeros.

### 4. How should all possible constraints be investigated?

The engine must not limit itself to the data fields currently highlighted in the UI. For every observed underperformance, it should be able to examine all relevant information and, where necessary, defensible external evidence.

Potential domains include:

- weather by crop phase, water balance, heat, cold, VPD, radiation and seasonal timing;
- soil reaction, acidity, CEC, organic matter, texture, density, P, K, Mg, S, N and micronutrients;
- both deficiency **and excess** / unfavourable ranges of a parameter;
- crop sequence, previous crop, repeat frequency and rotation;
- sowing date, seeding rate, hybrid / variety and establishment;
- nutrient amount, timing, balance and interaction with soil reaction;
- protection programme, active ingredients, resistance pressure, residual herbicide effects and disease/pest exposure;
- tillage and moisture-conservation practice;
- field geography, soil heterogeneity and any valid spatial layers;
- management or measurement anomalies.

Local data may establish exposure but not identify a causal effect on their own. In that situation the auditor may use high-quality trial evidence, meta-analyses, peer-reviewed agronomy, official extension material or calibrated benchmarks from other regions/countries. The output must always distinguish:

- measured on this farm;
- inferred from farm comparisons;
- transferred from external research;
- unknown or not tested.

For each external effect, require source, response shape, applicable crop/soil/climate context, transferability and uncertainty. External evidence must not be used to invent a local measurement that is absent.

### 5. How should causes, signals and future instruments be separated?

The product must distinguish:

| Object | Required interpretation |
|---|---|
| Observation | Measured or recorded fact, for example pH, sowing date or yield |
| Exposure / signal | A condition that deserves investigation but is not yet a proven cause |
| Mechanism / cause | A plausible and sufficiently evidenced pathway that may explain part of a yield gap |
| Action / instrument | A future intervention; it is not proof that the corresponding cause existed |

Please propose the causal graph / attribution rules. In particular, resolve correlated or cascading effects such as acidity → phosphorus availability, organic matter / texture → water response, or rotation → disease / nutrient response. A mechanism must not receive money twice through a downstream symptom.

### 6. How should recoverable potential be calculated?

The owner wants the future product to show not only where yield or money was lost, but also what could potentially be recovered by a named instrument or direction.

Design the method that connects:

```text
actual result
→ attainable / expected reference
→ yield-gap envelope
→ supported mechanisms
→ a specific future instrument
→ technically recoverable share
→ direct and operating cost
→ potential gross and net result
```

Requirements:

- do not equate an observed gap with a recoverable gain;
- do not promise the full gap back;
- do not allocate more than one canonical gap envelope;
- alternatives on the same causal path must not be added together;
- distinguish one-season, multi-year and conditional effects;
- use physical units before money;
- clearly separate a reference price from actual historical sale price;
- return low / central / high ranges where the evidence warrants them;
- show the role of external evidence and its uncertainty.

The four first mechanisms will be a pilot calculation set, not the full universe of possible causes. Recommend how to select those four without prematurely excluding other mechanisms.

## Data currently available in the repository

### Farm and yield history

| Dataset | Current verified state |
|---|---|
| Field register | 133 fields; 6 435,1 ha in the register |
| Completed yield history | 524 observed `field × crop × year` rows across 132 fields in 2021–2025 |
| 2026 raw rows | 133 rows with the split described above |
| Crops | maize grain, winter wheat, soybean, winter rapeseed, sunflower, winter rye, pea and buckwheat |
| Field types | 105 fields have a historical performance/stability type; 28 do not |
| Field areas / arrays | available |

### Context and operations

| Dataset | Current verified state |
|---|---|
| Seasonal weather | available for every historical yield row; daily weather sources and seasonal aggregates are stored in the repository |
| Laboratory soil cards | 24 cards; 22 overlap with the operational-history core |
| Laboratory timing | soil samples are from August–September 2026; they describe current field status and cannot alone prove a 2025 cause |
| Agronomy operations | 22 fields; 110 2021–2025 season rows plus 22 rows for 2026 |
| Protection records | detailed event records, active-ingredient mapping and uncertainty flags are available |
| Costs and prices | reference cost and price data exist; price is not automatically the realised sale price of a past season |
| Spatial data | contours and other spatial layers exist only for part of the farm; assess fitness rather than assuming coverage |

### Known data-quality items

1. Field `[FIELD_ID_REDACTED].1` has no completed 2021–2025 yield history.
2. Field `[FIELD_ID_REDACTED]`, season 2025, has a source conflict: the agronomy record says winter rapeseed while the yield record says soybean. It may remain in yield-level analysis, but its 2025 operation layer must not be used to explain that yield until reconciled.
3. Missing data must never become zero. Unknown must never become a safe / no-problem state.
4. A laboratory value, operation record, weather indicator or external rule is not by itself proof of a causal loss.

## Repository entry points

The auditor has GitHub access. Start with these paths:

```text
docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md
docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md
docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md
docs/product/FIELDFACTOR_FIELD_CROP_YEAR_RESERVE_DATA_AUDIT_V1.md

робота/_АІК_база/проміжне/yields_all.json
робота/_АІК_база/проміжне/weather_season_all.json
робота/_АІК_база/проміжне/soil_field.json
робота/_АІК_база/проміжне/agronomy.json
робота/_АІК_база/проміжне/protection_events.json
робота/_АІК_база/проміжне/prices.json

app/core/productivity.py
app/core/фактор_господарства.py
```

Existing code and contracts are evidence of the current state, not a restriction on the audit. Review raw data and data-building logic, not just UI output.

## Existing product principles

The current product has these principles. The auditor may challenge their application but should state the consequence of a proposed change.

- `MISSING ≠ ZERO`.
- `UNKNOWN ≠ SAFE`.
- Every figure has an explicit population, grain, period, provenance and limit of inference.
- All 133 fields remain visible in the product; missing data limits a conclusion, not the field’s existence.
- The detailed field core is currently 22 fields with laboratory soil and partial operational history. “Partial” must never be called a complete journal.
- Current locked money direction uses a type-relative, same-crop internal reference with visible crop fallback, 80% exploitable distance, and a no-double-counting rule.
- Historical gap money is revenue-gap context, not automatically lost profit.
- Actions are separate from causes.
- The product is not yet planning the next season and must stop before zoning.

## Current internal work, to critique rather than copy

The team has begun a preliminary physical check using the P90 of other internal fields in the same crop and, where there are enough peers, the same historical field type. The field itself is excluded from its comparator. It is explicitly not the final attainable-yield model.

This check is useful as an internal benchmark but is insufficient on its own because it can miss a field-specific underperformance in a favourable context. The intended extension is a separate, explainable field trajectory model adjusted for crop-year context, plus an evidence sweep of mechanisms.

The auditor should state whether this is the right direction, how it should be corrected, and whether a different architecture is better.

## Required audit deliverable

Please return a structured response with the following sections:

1. **Executive conclusion** — is the proposed direction valid; what must change before implementation?
2. **Recommended calculation architecture** — definitions, grain, equations/pseudocode, comparators, fallbacks, uncertainty and confidence states.
3. **Use of 2026** — exact recommended treatment for the 45 observed and 88 unclosed rows.
4. **Data audit** — source fitness, timing, joins, leakage risks, missingness, conflicts and required repairs.
5. **Mechanism framework** — full candidate universe, evidence hierarchy, external-research protocol, causal graph and anti-double-counting rules.
6. **Four pilot mechanisms** — recommended first four, why they are the best pilots, their coverage, required evidence and a safe method to estimate recoverable potential.
7. **Money bridge** — how to move from tonnes to revenue, cost and net potential without false precision.
8. **Validation plan** — back-tests, holdout/temporal checks, sensitivity tests, uncertainty checks and agronomist review points.
9. **Implementation map** — data objects, backend calculations, UI outputs and what must remain explicitly unknown.
10. **Disagreements with existing contracts or code** — exact file/section, proposed replacement and rationale.
11. **Questions for the Owner** — only questions that materially change the method or cannot be recovered from the repository.

Do not provide vague recommendations. For every important recommendation, state what data it consumes, what it estimates, what it cannot establish, and how it should be displayed to prevent an agronomist from reading more certainty than the evidence supports.
