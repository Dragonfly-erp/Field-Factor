<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: e36d7d1d117e3537e4734c2dc84698fed227da01df837b320d9cb54099978ac0. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# METHOD / PARAMETER REGISTRY
## Complete anti-magic-number contract for 16 Signal Contracts · 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY
status: OWNER_REVIEW_CANDIDATE
claimed_authority: CONTRACT_ASSEMBLY__METHOD_AND_PARAMETER_GOVERNANCE
runtime_authorization: false
signal_count: 16
signal_17: FORBIDDEN
source_declared_method_ids: 363
assembly_assigned_method_ids: 8
registered_method_ids: 371
parameter_records: 179
canonical_repo: Dragonfly-erp/agroplace-weather
package_receipt_main: 21b17eb16c0c11a580381f82ad670fce75f7507e
live_main_verified_for_this_registry: a10a8311e6cea94c83819b58740636e2b2174e6c
field_factor_runtime_changed_since_package_receipt: false
runtime_diff_since_receipt: 7 commits; control docs + Data Foundation efficacy schema/migration only
source_package_docs: 17
final_signal_registry_owner_status: OWNER_REVIEWED__ACCEPTED_IN_CHAT
next_bounded_action_after_owner_acceptance: FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY
```

> **Purpose.** This document closes the gap between raw inputs and the accepted 16 Signal Contracts. It names every source-declared method, assigns IDs to the few load-bearing Signal 01 transformations that lacked them, records every explicit formula/threshold, exposes every unresolved parameter as `UNKNOWN/HOLD`, and prevents legacy runtime constants or coder intuition from becoming target truth.

> **Authority boundary.** It does not create a universal score, decide contextual agronomy, authorize runtime implementation, define the full shared-lineage registry, assign data owners, or design Screen 03. Where a contextual method is listed, this document records its interface and parameter debt; the final `facet × context → mechanism → Force/Gate/UNKNOWN` mapping belongs to the next Contextual Mechanism Registry.

---

# 0. VERDICT

```text
METHOD CENSUS: PASS
363 method IDs explicitly named by the 16 Signal Contracts
+ 8 technical IDs assigned to previously unnamed CORE_A transformations
= 371 registered methods
179 explicit/provisional/unresolved parameter records
16 / 16 signals covered
no Signal 17
no universal Field Factor score
no hidden arithmetic arbitration
no unresolved load-bearing value converted to a plausible number
no legacy runtime constant promoted to target authority
Owner-level contradiction between accepted Signal Contracts: NONE FOUND
```

Three assembly findings matter:

1. **CORE_A had an identifier-completeness gap, not a theory gap.** Fraction closure, third-fraction derivation, porosity, comparability, readiness and conflict rules were load-bearing but did not all have method IDs. This registry assigns technical IDs without changing their accepted meaning.
2. **Several named methods are intentionally not executable yet.** Their parameter remains `UNKNOWN`, `METHOD_SPECIFIC`, `EVIDENCE_BINDING_REQUIRED` or `CONTEXTUAL_REGISTRY_REQUIRED`; their correct runtime behavior is `HOLD/UNKNOWN`, not an invented default.
3. **Current runtime remains a legacy implementation surface.** Between package receipt and this registry, live `main` moved by seven commits, but only operational/Data Foundation documents changed; Field Factor runtime did not. The final contract still has 16 signals while live runtime has 15 and older mathematics.

---

# 1. WHAT THIS REGISTRY OWNS

The registry answers one question:

> **How does a named input become a Field Factor descriptor/state, through which exact method and parameter, with what authority, scope, uncertainty and failure behavior?**

Canonical chain:

```text
RAW / SOURCE-NATIVE OBSERVATION
→ identity + method + unit + spatial/depth/time scope
→ method applicability / quality / conflict gates
→ deterministic derivation or governed classification
→ persistent facet / descriptor / maturity / UNKNOWN
→ later contextual mechanism
→ Force / Gate / UNKNOWN
```

The registry owns:

- method identity and version;
- formula, algorithm, lookup or categorical evidence rule;
- parameter identity, value/range or explicit `UNKNOWN`;
- authority and maturity;
- applicability and exclusions;
- minimum input and comparison requirements;
- missing/conflict/UNKNOWN behavior;
- permission boundary: descriptor, persistent state, proxy, contextual-only, gate eligibility;
- method-level shared-lineage warning;
- target-vs-runtime delta and acceptance hooks.

It does **not** own: full causal stories, final contextual Force arbitration, data acquisition ownership, state lifecycle, commercial logic, UI or recommendations.

---

# 2. CANONICAL RECORD SCHEMA

## 2.1 Method record

```yaml
method_record:
  method_id: stable ID
  signal_key: one of the final 16
  facet: one or more accepted facets
  source_meaning: source-contract wording
  registry_role: MEASUREMENT_OBSERVATION | STRUCTURAL_METHOD | DERIVATION_COMPARISON | CLASSIFICATION_MAPPING | MODEL_PROXY | UNCERTAINTY_METHOD | GOVERNANCE_QC | CONTEXTUAL_INTERFACE
  inputs: typed carriers + method/unit/scope
  output: descriptor/state/evidence/readiness/interface
  algorithm: exact formula, lookup, categorical rule or external binding
  parameter_refs: []
  authority: contract-native authority label; may compose REFERENCE / OWNER_CONTRACT / SOURCE_NATIVE / MODELLED / UNKNOWN with a scoped suffix
  applicability: explicit scope
  exclusions: explicit non-scope
  missing_behavior: UNKNOWN/HOLD/retain raw
  conflict_behavior: preserve alternatives; no averaging
  decision_authority: descriptor/state/proxy/contextual/gate permission
  lineage_note: method-level anti-double-counting obligation
  implementation_disposition: TARGET_METHOD | PROVISIONAL_MODEL_PROXY | HOLD_OR_PROVISIONAL | CONTEXTUAL_ONLY | GOVERNANCE_ONLY | RETIRED | FORBIDDEN
  version: immutable method version
```

## 2.2 Parameter record

```yaml
parameter_record:
  parameter_id: PARAM.<SIGNAL>.<NAME>@v1
  method_refs: []
  value_or_rule: number | range | formula | lookup | UNKNOWN
  unit: explicit or rule
  authority: source/Owner/method/evidence status
  maturity: contract-native status composed from REFERENCE / PROVISIONAL / TARGET / CONTEXT_DEPENDENT / UNRESOLVED / FORBIDDEN + scope suffix
  applicability: scope
  missing_or_conflict_behavior: named output
  decision_permission: descriptor/state/proxy/contextual/gate boundary
  version: immutable
```

---

# 3. STATUS VOCABULARY

| term | meaning | may create persistent state? | may hard gate? |
|---|---|---:|---:|
| `REFERENCE` | externally established method/vocabulary inside stated scope | yes, if input/method valid | only if gate contract explicitly allows |
| `PROVISIONAL_REFERENCE` | credible reference anchor needing local/domain validation | yes, with visible maturity | no by default |
| `PROVISIONAL_LOCAL` | Owner/project mapping or local empirical anchor | yes, versioned and calibratable | no by default |
| `OWNER_CONTRACT` | explicit accepted semantic/algorithmic decision | yes within declared authority | only where explicitly authorized |
| `SOURCE_NATIVE` | preserve source value/rating/label without global reinterpretation | evidence only | no |
| `MODELLED` / `PROXY` | derived or indirect carrier with provenance and domain guard | proxy/model state | no by default |
| `UNKNOWN` / `UNRESOLVED` | value, method, parameter or scope not established | no fabricated state | may HOLD |
| `CONTEXTUAL_ONLY` | method belongs Layer 2/candidate/task context | no persistent Force | defined later |
| `GOVERNANCE_ONLY` | identity, QC, conflict, readiness, lineage or lifecycle | no agronomic vote | may HOLD affected consumer |
| `RETIRED` | legacy comparator only | no target state | no |
| `FORBIDDEN` | must not exist in target implementation | no | no |

Authority and maturity labels are **not a new closed enum**. Contract-native labels remain authoritative; compound suffixes only expose scope or incompleteness and must not silently upgrade evidence.

Never multiply Force by confidence. Never convert severity/confidence to integers for aggregation. Never average a conflict. `UNKNOWN` is a state of knowledge, not the middle of a scale.

---

# 4. COMPLETE METHOD CENSUS — SUMMARY

| # | signal_key | source-declared IDs | assembly IDs | registered | contextual-only present | methods requiring unresolved/external binding |
|---:|---|---:|---:|---:|---:|---:|
| №1 | `CORE_A_TEXTURE` | 5 | 8 | 13 | 3 | 0 |
| №2 | `CORE_B_WATER_BEHAVIOUR` | 12 | 0 | 12 | 0 | 7 |
| №3 | `CORE_C_PH` | 12 | 0 | 12 | 7 | 8 |
| №4 | `CORE_C_BASE_SATURATION` | 13 | 0 | 13 | 4 | 7 |
| №5 | `CORE_C_ORGANIC_MATTER` | 16 | 0 | 16 | 4 | 9 |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | 23 | 0 | 23 | 2 | 10 |
| №7 | `CORE_C_SOIL_ANALYSIS` | 18 | 0 | 18 | 0 | 1 |
| №8 | `CORE_D_RELIEF` | 22 | 0 | 22 | 0 | 17 |
| №9 | `CORE_E_OPERABILITY` | 24 | 0 | 24 | 3 | 18 |
| №10 | `MEM_A_ROTATION_PATTERN` | 27 | 0 | 27 | 1 | 1 |
| №11 | `MEM_B_DISEASE` | 29 | 0 | 29 | 0 | 10 |
| №12 | `MEM_B_PEST` | 32 | 0 | 32 | 2 | 16 |
| №13 | `MEM_B_WEED` | 32 | 0 | 32 | 2 | 16 |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | 34 | 0 | 34 | 6 | 9 |
| №15 | `MEM_D_YIELD_PERFORMANCE` | 30 | 0 | 30 | 1 | 2 |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | 34 | 0 | 34 | 0 | 19 |
|  | **TOTAL** | **363** | **8** | **371** | **35** | **150** |

This is a **method-level binding-debt count**, not a count of parameter rows. It inventories methods whose exact threshold, protocol, scale, external evidence binding or contextual mapping is not yet legally executable. Structural methods may legitimately have no separate numeric parameter.

---

# 5. SIGNAL-BY-SIGNAL METHOD / PARAMETER CONTRACT

## 1. `CORE_A_TEXTURE`

**Source:** `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_A`  
**Registered methods:** `13`

### Canonical method chain

```text
raw PSD / source class / layer-specific physical observations
→ fraction and method QC
→ deterministic descriptor or conflict
→ layer-specific physical screen
→ readiness + provenance
→ contextual mapping only after candidate/task/context arrives
```

Persistent `CORE_A` may create texture, BD, penetration, structure/crusting, root-observation and readiness states. It may **not** create one `LIGHT / MEDIUM / HEAVY = good/bad` verdict. Every physical statement remains bounded by measured depth and spatial scope.

### Assembly normalization

Signal 01 explicitly named five methods but also defined load-bearing transformations without IDs. This registry assigns eight stable IDs in the accepted `CORE_A_*@v1` namespace to those already accepted transformations. They are identifiers only: no threshold, method meaning or agronomic theory is added or reopened.

### Runtime delta

Retire the current simplified texture classifier (`clay≥40`, `sand≥60`, else medium) and flat BD anchors (`1.4 / 1.75`) as target truth. Deep profile, penetrometer, root and structure evidence remain `UNKNOWN` when absent; no 0–30 cm extrapolation.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `CORE_A_FRACTION_CLOSURE@v1` | particle-size fraction closure | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_THIRD_FRACTION_DERIVATION@v1` | derived third particle-size fraction | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.THIRD_FRACTION_DERIVATION@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_TEXTURE_CLASSIFIER@v1` | deterministic USDA texture-triangle classifier | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.COREA.USDA_CLASSIFIER_VERSION@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_TEXTURE_CLASS_CONFLICT@v1` | source-native vs computed texture-class conflict | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_BD_BY_TEXTURE@v1` | texture-specific bulk-density anchors by measured layer | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_TOTAL_POROSITY@v1` | total porosity with mineral-soil particle-density reference | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_PENETRATION_COMPARABILITY@v1` | penetrometer comparability gate | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_ROOT_OBSERVATION_MAPPING@v1` | root-profile observation interpretation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `CORE_A_PHYSICAL_READINESS@v1` | physical-profile readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `CORE_A_SOURCE_CONFLICT@v1` | physical-source conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `CORE_A_BD_FORCE_MAPPING@v1` | seven-band contextual mechanical-root-restriction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.BD_FORCE_SEGMENTS@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `CORE_A_PENETRATION_MAPPING@v1` | contextual penetration-resistance mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.PENETRATION_ANCHORS@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `CORE_A_CRUSTING_MAPPING@v1` | contextual crusting-evidence mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.CRUSTING_EVIDENCE_LADDER@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1` | `CORE_A_FRACTION_CLOSURE@v1` | 98 ≤ sand+silt+clay ≤ 102 | % | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | complete PSD fractions; same sample/method/depth | outside range → PARTICLE_SIZE_CONFLICT; no USDA class | `QC_ONLY` |
| `PARAM.COREA.THIRD_FRACTION_DERIVATION@v1` | `CORE_A_THIRD_FRACTION_DERIVATION@v1` | missing = 100 − known_1 − known_2 | % | `OWNER_CONTRACT` · `TARGET_FORMULA` | exactly one fraction missing; other two valid and same basis | otherwise no derivation; UNKNOWN/CONFLICT | `DESCRIPTOR_ONLY` |
| `PARAM.COREA.USDA_CLASSIFIER_VERSION@v1` | `CORE_A_TEXTURE_CLASSIFIER@v1` | full deterministic USDA texture triangle; source-native class stored separately | class | `REFERENCE` · `REFERENCE_METHOD` | complete valid particle fractions | invalid/ambiguous input → TEXTURE_UNKNOWN or conflict | `DESCRIPTOR_ONLY` |
| `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` | `CORE_A_BD_BY_TEXTURE@v1` | Sands/loamy sands I<1.60 A=1.69 R>1.80; sandy loams/loams I<1.40 A=1.63 R>1.80; sandy clay loams/loams/clay loams I<1.40 A=1.60 R>1.75; silts/silt loams I<1.30 A=1.60 R>1.75; silt loams/silty clay loams I<1.40 A=1.55 R>1.65; sandy clays/silty clays/some clay loams 35–45% clay I<1.10 A=1.49 R>1.58; clays >45% I<1.10 A=1.39 R>1.47 | g/cm³ | `REFERENCE` · `PROVISIONAL_REFERENCE` | exact USDA class × exact measured layer × governed BD method | class/method/layer/source conflict → BD_METHOD_OR_DOMAIN_REVIEW or UNKNOWN | `PERSISTENT_SCREEN__NO_HARD_GATE` |
| `PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1` | `CORE_A_TOTAL_POROSITY@v1` | 2.65 | g/cm³ | `REFERENCE_ASSUMPTION` · `DOMAIN_LIMITED` | mineral-soil reference only | organic/organomineral or conflicted substrate → TOTAL_POROSITY_NOT_ESTABLISHED | `DESCRIPTOR_ONLY` |
| `PARAM.COREA.BD_FORCE_SEGMENTS@v1` | `CORE_A_BD_FORCE_MAPPING@v1` | BD≤I MINIMAL; I..mid(I,A) VERY_WEAK; mid(I,A)..A WEAK; A..A+⅓(R−A) MODERATE; next third STRONG; to R VERY_STRONG; >R EXTREME | 7-level Force | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | valid BD, class, layer, context; Layer 2 only | conflicted/low-confidence BD cannot hard gate | `CONTEXTUAL_ONLY` |
| `PARAM.COREA.PENETRATION_ANCHORS@v1` | `CORE_A_PENETRATION_MAPPING@v1` | <0.8 MINIMAL; 0.8–2.0 variable WEAK…STRONG; 2.0–3.0 VERY_STRONG; >3.0 EXTREME | MPa | `REFERENCE_PRIOR` · `PROVISIONAL_REFERENCE_LOCAL` | valid moisture, depth, replication, instrument and crop/root context | missing moisture/comparability → PENETRATION_MEASUREMENT_NOT_COMPARABLE | `CONTEXTUAL_ONLY` |
| `PARAM.COREA.CRUSTING_EVIDENCE_LADDER@v1` | `CORE_A_CRUSTING_MAPPING@v1` | proxy only MINIMAL…MODERATE; one relevant observation STRONG; recurrent VERY_STRONG; recurrent + verified stand loss/replant EXTREME | ordinal evidence ladder | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | relevant establishment context and coverage | no evidence → UNKNOWN, not no crusting | `CONTEXTUAL_ONLY` |
| `PARAM.COREA.PROXY_FORCE_CEILING@v1` | `CORE_A_BD_FORCE_MAPPING@v1; CORE_A_PENETRATION_MAPPING@v1; CORE_A_CRUSTING_MAPPING@v1` | when the carrier is proxy-only: maximum MODERATE; EXTREME is never automatic BLOCK; hard gate requires a separate decision-class gate contract | Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | Layer-2 physical mechanisms; direct/observed evidence may strengthen a named syndrome | proxy/conflicted evidence → no hard gate and no Force above MODERATE | `CONTEXTUAL_ONLY__NO_HARD_GATE` |

Notes:
- `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1` — Tolerance proposed by Signal 01; version and local lab validation required.
- `PARAM.COREA.THIRD_FRACTION_DERIVATION@v1` — Derived fraction origin must remain DERIVED.
- `PARAM.COREA.USDA_CLASSIFIER_VERSION@v1` — Simplified clay≥40 / sand≥60 / else medium is retired.
- `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` — Screening relationships, not universal biological truth.
- `PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1` — Formula total_porosity = 1 − BD / particle_density; never air-filled porosity/root access/infiltration.
- `PARAM.COREA.BD_FORCE_SEGMENTS@v1` — Exact segmentation is AgroPlace mapping and must undergo sensitivity/local calibration.
- `PARAM.COREA.PENETRATION_ANCHORS@v1` — Exact 0.8–2.0 gradation remains a local calibration task.
- `PARAM.COREA.CRUSTING_EVIDENCE_LADDER@v1` — No hard gate from proxy alone.
- `PARAM.COREA.PROXY_FORCE_CEILING@v1` — Signal 01 §12.3. The ceiling applies to proxy-only evidence, not to valid direct measurements or recurrent observed outcomes.

## 2. `CORE_B_WATER_BEHAVIOUR`

**Source:** `FIELD_FACTOR_V1_SIGNAL_02_CORE_B_WATER_BEHAVIOUR_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_B`  
**Registered methods:** `12`

### Canonical method chain

`CORE_B` is compound. Direct retention, governed PTF, relative position, OM buffer, CEC support, wetness, entry/infiltration proxy and satellite response remain separate facets. Measured, modelled and proxy carriers cannot be mixed into one numeric cohort or score.

### Exact completeness boundary

The source package carries the Saxton–Rawls method identity, formula family and domain guard, but **does not carry the exact coefficient set in the accepted contract text**. Therefore `CB-M02` is not implementation-complete until the audited coefficient version is bound by `PARAM.COREB.SR_COEFFICIENT_SET@v1`. Copying coefficients from memory or treating legacy code as authority is forbidden.

### Runtime delta

Remove the single-carrier `holdingByCec`-style collapse as the final `CORE_B` semantics. CEC remains a supporting proxy and shared substrate lineage. Current rain, ET0, P−ET0 and dry-spell counters stay outside persistent Field Factor.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `CB-M01` | DIRECT_WATER_RETENTION | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.DIRECT_AWC_FORMULA@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CB-M02` | SAXTON_RAWLS_2006_PTF | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SR_COEFFICIENT_SET@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M03` | S_R_DOMAIN_GUARD | `MODEL_PROXY` | `PROVISIONAL_MODEL_PROXY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.SR_DOMAIN_GUARD@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M04` | PHYSICAL_PLAUSIBILITY_GUARD | `MODEL_PROXY` | `PROVISIONAL_MODEL_PROXY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.PTF_PHYSICAL_ORDERING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M05` | WATER_RELATIVE_POSITION_P20 | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.RELATIVE_GROUP_BOUNDARIES@v1; PARAM.COREB.COMPARISON_COHORT_RULE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CB-M06` | SEPARATION_CONFIDENCE | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SEPARATION_CONFIDENCE@v1; PARAM.COREB.COMPARISON_COHORT_RULE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `CB-M07` | OM_WATER_BUFFER_MAPPING | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.OM_BUFFER_BANDS@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M08` | CEC_SUPPORT_PROXY | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.CEC_PROXY_MAPPING@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M09` | INFILTRATION_ENTRY_PROXY | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.INFILTRATION_PROXY_LOGIC@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M10` | WETNESS_RECURRENCE | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.WETNESS_RECURRENCE_MIN_EVIDENCE@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `CB-M11` | SATELLITE_WATER_RESPONSE | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SATELLITE_STABILITY_MIN_YEARS@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `CB-M12` | WATER_SOURCE_CONFLICT | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.COREB.DIRECT_AWC_FORMULA@v1` | `CB-M01` | AWC_vv = θFC−θPWP; AWC_mm_layer = (θFC−θPWP)×layer_thickness_mm | vol/vol; mm | `REFERENCE_FORMULA` · `TARGET_FORMULA` | same moisture basis, pressure/method and exact layer | invalid/mixed basis → STORAGE_UNKNOWN/CONFLICT | `STATE_ELIGIBLE` |
| `PARAM.COREB.SR_DOMAIN_GUARD@v1` | `CB-M03` | OM≤8%; 1.0≤BD≤1.8; clay≤60%; sand≤95%; acceptable source assignment | %, g/cm³ | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | Saxton–Rawls model carrier only | any fail → OUT_OF_DOMAIN; canonical modelled AWC=null | `MODEL_GATE__NO_HARD_AGRONOMIC_GATE` |
| `PARAM.COREB.SR_COEFFICIENT_SET@v1` | `CB-M02` | SOURCE_EQUATION_SET_REQUIRED; source package carries formula family θ1500=f(sand,clay,OM), θ33=f(...), not coefficients | coefficient set | `REFERENCE_REQUIRED` · `UNRESOLVED_IN_THIS_PACKAGE` | Saxton–Rawls 2006 exact version/transcription | no exact bound coefficient set → CB-M02 not production-authorized | `HOLD` |
| `PARAM.COREB.PTF_PHYSICAL_ORDERING@v1` | `CB-M04` | 0≤θPWP≤θFC≤θS≤physically compatible porosity | vol/vol | `PHYSICAL_QC` · `TARGET_GUARD` | PTF output + compatible porosity basis | violation → MODEL_PHYSICAL_CONFLICT; reject, do not clip | `QC_ONLY` |
| `PARAM.COREB.RELATIVE_GROUP_BOUNDARIES@v1` | `CB-M05` | p20 / p40 / p60 / p80 → VERY_LOW / LOW / MID / HIGH / VERY_HIGH | plot percentile | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | same metric_ref, method/depth semantics and versioned comparison cohort | mixed carriers/methods → UNKNOWN_NOT_COMPARABLE | `DESCRIPTOR_ONLY` |
| `PARAM.COREB.SEPARATION_CONFIDENCE@v1` | `CB-M06` | UNKNOWN — must incorporate method uncertainty, within-field uncertainty, boundary distance, overlap and reference-set stability | ordinal confidence | `UNKNOWN` · `UNRESOLVED` | comparable cohort only | until defined, rank may display but separation confidence = UNKNOWN | `NO_FORCE` |
| `PARAM.COREB.OM_BUFFER_BANDS@v1` | `CB-M07` | bind to PARAM.OM.WATER_MAPPING@v1: texture-conditioned VERY_LOW/LOW/MID/HIGH/VERY_HIGH OM mapping; no universal 1% OM→X mm or rain-free days | ordinal mapping reference | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | comparable OM group + coarse/medium/fine substrate class + one-water-lineage control | incomparable OM group or duplicate PTF consumption → OM_BUFFER_UNKNOWN / suppress duplicate vote | `CONTEXTUAL_ONLY__ONE_WATER_MECHANISM_VOICE` |
| `PARAM.COREB.CEC_PROXY_MAPPING@v1` | `CB-M08` | UNKNOWN; CEC may support/contradict substrate interpretation but is not PAW | ordinal proxy | `OWNER_CONTRACT` · `UNRESOLVED_LOCAL_MAPPING` | method-valid CEC and shared-lineage control | CEC alone → no WATER_HOLDING_HIGH/LOW truth | `PROXY_ONLY__NO_HARD_GATE` |
| `PARAM.COREB.INFILTRATION_PROXY_LOGIC@v1` | `CB-M09` | UNKNOWN versioned rule over texture + structure/crusting + compaction + slope/flow + recurrent ponding/runoff + satellite evidence | categorical proxy | `OWNER_CONTRACT` · `UNRESOLVED` | named carriers with provenance | missing carriers → ENTRY_UNKNOWN | `PROXY_ONLY__NO_RATE_INVENTION` |
| `PARAM.COREB.WETNESS_RECURRENCE_MIN_EVIDENCE@v1` | `CB-M10` | UNKNOWN | events/years/coverage | `UNKNOWN` · `UNRESOLVED` | repeated field-attributed wetness evidence | insufficient coverage → WETNESS_UNKNOWN | `STATE_ELIGIBLE__NO_HARD_GATE_BY_DEFAULT` |
| `PARAM.COREB.SATELLITE_STABILITY_MIN_YEARS@v1` | `CB-M11` | UNKNOWN | years | `UNKNOWN` · `UNRESOLVED` | sensor/product, masks, temporal window, resolution and confound screen fixed | single-date/unstable evidence → SAT_WATER_RESPONSE_UNKNOWN | `PROXY_ONLY` |
| `PARAM.COREB.COMPARISON_COHORT_RULE@v1` | `CB-M05; CB-M06` | same carrier/method/depth semantics; cross-carrier only through separate versioned proxy comparator | rule | `OWNER_CONTRACT` · `TARGET_RULE` | relative comparison | incompatible cohort → UNKNOWN_NOT_COMPARABLE | `QC_ONLY` |
| `PARAM.COREB.PROXY_FORCE_CEILING@v1` | `CB-M07; CB-M08; CB-M09; CB-M11` | validated proxy-only water evidence may reach EXTREME tension; confidence remains separate and may be LOW/MEDIUM; hard_gate=false unless a separate gate contract exists | Force / evidence ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | named water mechanism with domain-valid proxy and explicit provenance | unvalidated/out-of-domain proxy → UNKNOWN/HOLD; never measured truth or automatic BLOCK | `CONTEXTUAL_ONLY__NO_HARD_GATE` |

Notes:
- `PARAM.COREB.DIRECT_AWC_FORMULA@v1` — No extrapolation beyond measured layer.
- `PARAM.COREB.SR_DOMAIN_GUARD@v1` — OM=8 cap may exist only as sensitivity scenario, never canonical truth.
- `PARAM.COREB.SR_COEFFICIENT_SET@v1` — Do not reconstruct coefficients from memory or legacy code without audited binding.
- `PARAM.COREB.PTF_PHYSICAL_ORDERING@v1` — Tolerance, if any, must be separately versioned; none authorized here.
- `PARAM.COREB.RELATIVE_GROUP_BOUNDARIES@v1` — Relative position is not physical separation or Force.
- `PARAM.COREB.SEPARATION_CONFIDENCE@v1` — No generic borrowed formula is authorized.
- `PARAM.COREB.OM_BUFFER_BANDS@v1` — Canonical mapping is owned once by CORE_C_ORGANIC_MATTER and referenced here; CORE_B does not create a second OM fact or second water vote.
- `PARAM.COREB.PROXY_FORCE_CEILING@v1` — Signal 02 §12.5: strong possible consequence does not imply strong evidence.

## 3. `CORE_C_PH`

**Source:** `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Registered methods:** `12`

### Persistent versus contextual

Persistent pH methods preserve `pH(H₂O)` and `pH(KCl)` separately, their method metadata, source conflict and descriptive reaction class. No fixed H₂O↔KCl conversion is authorized. The acid/alkaline priors are carried here only so they cannot hide in code; activation and final Force remain the responsibility of the Contextual Mechanism Registry.

### Hard-gate boundary

pH alone does not prove Al toxicity, P deficiency, micronutrient deficiency, sodicity, lime requirement or substance persistence. Any hard gate requires mechanism-specific corroboration and an explicit evidence floor that is currently unresolved.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `PH-M01` | pH_H2O measurement method | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `PH-M02` | pH_KCl measurement method | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `PH-M03` | NRCS reaction-class mapping | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.PH.H2O_REACTION_CLASSES@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `PH-M04` | comparable-history rule | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.HISTORY_COMPARABILITY@v1; PARAM.PH.TREND_THRESHOLD@v1` | `NO_AGRONOMIC_VOTE` |
| `PH-M05` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PH-M06` | acidity contextual-force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PH.ACID_CONTEXT_PRIOR@v1; PARAM.PH.CROP_ENVELOPE@v1; PARAM.PH.EXCHANGEABLE_AL_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M07` | alkalinity contextual-force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PH.ALKALINE_CONTEXT_PRIOR@v1; PARAM.PH.CROP_ENVELOPE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M08` | P-availability pH interaction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.CARBONATE_GATE@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M09` | micronutrient pH interaction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.MICRONUTRIENT_INTERACTION@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M10` | carryover pH-modifier interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.SUBSTANCE_PERSISTENCE_RULE@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M11` | lime-need evidence prerequisites | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.EXCHANGEABLE_AL_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PH-M12` | carbonate/sodicity follow-up prerequisites | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.CARBONATE_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.PH.H2O_REACTION_CLASSES@v1` | `PH-M03` | <3.5 ULTRA_ACID; 3.5–4.4 EXTREMELY_ACID; 4.5–5.0 VERY_STRONGLY_ACID; 5.1–5.5 STRONGLY_ACID; 5.6–6.0 MODERATELY_ACID; 6.1–6.5 SLIGHTLY_ACID; 6.6–7.3 NEUTRAL_REACTION_CLASS; 7.4–7.8 SLIGHTLY_ALKALINE; 7.9–8.4 MODERATELY_ALKALINE; 8.5–9.0 STRONGLY_ALKALINE; >9.0 VERY_STRONGLY_ALKALINE | pH(H₂O) | `USDA_NRCS_REFERENCE` · `REFERENCE` | confirmed pH(H₂O) only | pH(KCl) or unknown method → do not apply | `DESCRIPTOR_ONLY` |
| `PARAM.PH.HISTORY_COMPARABILITY@v1` | `PH-M04` | same method medium, ratio, depth and comparable source/assignment | rule | `OWNER_CONTRACT` · `TARGET_RULE` | historical pH comparison | not comparable → no trend/delta claim | `DESCRIPTOR_ONLY` |
| `PARAM.PH.TREND_THRESHOLD@v1` | `PH-M04` | UNKNOWN; must respect method precision/repeatability | pH units | `UNKNOWN` · `UNRESOLVED` | comparable history | no threshold → delta may display, trend state remains UNKNOWN | `NO_FORCE` |
| `PARAM.PH.ACID_CONTEXT_PRIOR@v1` | `PH-M06` | pH H₂O≥6.1 usually MINIMAL/INACTIVE prior; 5.6–6.0 VERY_WEAK–WEAK; 5.1–5.5 MODERATE; 4.5–5.0 STRONG–VERY_STRONG; <4.5 VERY_STRONG–EXTREME | Force prior | `REFERENCE_PRIOR` · `PROVISIONAL_REFERENCE` | crop/context-specific Layer 2; Al may modify | missing crop/Al/context may yield UNKNOWN_ACTIVATION | `CONTEXTUAL_ONLY__NO_PH_ONLY_HARD_GATE` |
| `PARAM.PH.ALKALINE_CONTEXT_PRIOR@v1` | `PH-M07` | ≤7.3 INACTIVE/MINIMAL; 7.4–7.8 WEAK–MODERATE; 7.9–8.4 MODERATE–STRONG; >8.4 STRONG follow-up context | Force prior | `REFERENCE_PRIOR` · `PROVISIONAL_REFERENCE` | Layer 2 only | does not diagnose sodicity or nutrient deficiency | `CONTEXTUAL_ONLY__NO_PH_ONLY_HARD_GATE` |
| `PARAM.PH.CROP_ENVELOPE@v1` | `PH-M06; PH-M07` | UNKNOWN by crop/candidate/mechanism | pH range | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | specific crop/candidate and evidence | missing → HOLD/UNKNOWN, no universal crop pH score | `CONTEXTUAL_ONLY` |
| `PARAM.PH.CARBONATE_GATE@v1` | `PH-M08; PH-M12` | UNKNOWN; requires carbonate evidence/method | gate | `UNKNOWN` · `UNRESOLVED` | carbonate-sensitive claim | missing carbonate evidence → no carbonate diagnosis | `CONTEXTUAL_ONLY` |
| `PARAM.PH.EXCHANGEABLE_AL_GATE@v1` | `PH-M06; PH-M11` | UNKNOWN; requires exchangeable Al method/evidence | gate | `UNKNOWN` · `UNRESOLVED` | Al-specific acidity claim | missing Al → UNKNOWN_ACTIVATION | `CONTEXTUAL_ONLY` |
| `PARAM.PH.SUBSTANCE_PERSISTENCE_RULE@v1` | `PH-M10` | UNKNOWN and substance-specific | rule | `EVIDENCE_BINDING_REQUIRED` · `UNRESOLVED` | named active ingredient, soil, weather and source | no universal pH→DT50 multiplier | `CONTEXTUAL_ONLY` |
| `PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `PH-M06; PH-M07; PH-M11; PH-M12` | UNKNOWN; provisional pH alone cannot hard gate | evidence floor | `OWNER_CONTRACT` · `UNRESOLVED` | mechanism-specific corroboration | until met → no hard gate | `NO_HARD_GATE` |
| `PARAM.PH.MICRONUTRIENT_INTERACTION@v1` | `PH-M09` | UNKNOWN; nutrient × crop × analytical method × pH/carbonate-specific mapping | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named micronutrient observation with valid method, crop and pH/carbonate context | missing binding → no pH-alone deficiency/lockout claim; HOLD/UNKNOWN | `CONTEXTUAL_ONLY__ONE_NUTRIENT_MECHANISM_VOICE` |

## 4. `CORE_C_BASE_SATURATION`

**Source:** `FIELD_FACTOR_V1_SIGNAL_04_CORE_C_BASE_SATURATION_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Registered methods:** `13`

### Canonical method chain

CEC/ECEC identity and denominator precede any derived percentage. Source-reported Ca/Mg/K/Na/H/Al shares remain source facts. Total base saturation is derived only from method-compatible values. `Na%` with an unknown denominator is **not ESP**.

### Retired logic

The legacy universal rules `Ca≥85%`, `Mg<8%`, `Na>5%` are not target decision parameters. BCSR targets such as `Ca 65–75% / Mg 10–20% / K 2–5%` are forbidden as an “ideal soil” contract. They may survive only as historical source assertions or explicitly scoped research hypotheses.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `BS-M01` | CEC measurement / method identity | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `BS-M02` | ECEC method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `BS-M03` | source-reported cation-share semantics | `DERIVATION_COMPARISON` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `BS-M04` | total-base-saturation calculation | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.BS.TOTAL_BASE_SATURATION_FORMULA@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `BS-M05` | cation-sum QC | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CATION_SUM_TOLERANCE@v1` | `NO_AGRONOMIC_VOTE` |
| `BS-M06` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `BS-M07` | carbonate/salt interference gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CARBONATE_SALT_INTERFERENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `BS-M08` | ESP/sodicity method contract | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.BS.ESP_THRESHOLDS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `BS-M09` | sodium→structure contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.ESP_THRESHOLDS@v1; PARAM.BS.SODIUM_STRUCTURE_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `BS-M10` | CEC→cation-retention contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CEC_RETENTION_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `BS-M11` | K–Mg interaction mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.K_MG_INTERACTION@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `BS-M12` | acidity exchange-complex mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.ACIDITY_EXCHANGE_COMPLEX@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `BS-M13` | relative-group mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.RELATIVE_GROUP_BOUNDARIES@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.BS.TOTAL_BASE_SATURATION_FORMULA@v1` | `BS-M04` | sum(exchangeable base cations)/compatible CEC denominator ×100 | % | `REFERENCE_FORMULA` · `TARGET_FORMULA` | method-compatible cations and denominator; valid units; no carbonate/salt interference | otherwise TOTAL_BASE_SATURATION_NOT_DERIVED | `DESCRIPTOR_ONLY` |
| `PARAM.BS.CATION_SUM_TOLERANCE@v1` | `BS-M05` | UNKNOWN | percentage points | `UNKNOWN` · `UNRESOLVED` | source shares intended to partition same denominator | no tolerance → expose raw sum and QC UNKNOWN | `QC_ONLY` |
| `PARAM.BS.ESP_THRESHOLDS@v1` | `BS-M08; BS-M09` | ESP <15 BELOW_GENERAL_SODIC_THRESHOLD and MINIMAL/WEAK prior; 15–30 ELEVATED/MODERATE; 30–50 HIGH/STRONG; 50–70 VERY_HIGH/VERY_STRONG; >70 EXTREME | % ESP | `FAO_RICHARDS_REFERENCE__OWNER_CONTRACT` · `PROVISIONAL_REFERENCE` | valid ESP/equivalent with explicit denominator and method only | unknown/invalid denominator → retain NA_SHARE_SOURCE_REPORTED; no ESP class; <15 is not universal SAFE | `PERSISTENT_DESCRIPTOR_AND_CONTEXTUAL_PRIOR__NO_HARD_GATE_ALONE` |
| `PARAM.BS.RELATIVE_GROUP_BOUNDARIES@v1` | `BS-M13` | UNKNOWN unless common five-group method is explicitly bound | percentile | `UNKNOWN` · `UNRESOLVED` | same method/depth/source cohort | incomparable sources → no group | `DESCRIPTOR_ONLY` |
| `PARAM.BS.CARBONATE_SALT_INTERFERENCE@v1` | `BS-M07` | method-specific; no universal threshold carried in source package | gate | `METHOD_SPECIFIC` · `UNRESOLVED_BINDING` | method-sensitive CEC/cation calculation | interference unknown → HOLD relevant derivation | `QC_GATE` |
| `PARAM.BS.SODIUM_STRUCTURE_MAPPING@v1` | `BS-M09` | general ESP prior is defined by PARAM.BS.ESP_THRESHOLDS@v1; crop/soil/structure-specific adjustment and any hard-gate rule remain UNKNOWN | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `PARTIAL_EXPLICIT__UNRESOLVED_BINDING` | valid ESP + named crop/soil/structure mechanism | no valid ESP or no contextual binding → UNKNOWN; no Na% shortcut and no hard gate from general prior alone | `CONTEXTUAL_ONLY` |
| `PARAM.BS.CEC_RETENTION_MAPPING@v1` | `BS-M10` | UNKNOWN; CEC is context, not nutrient sufficiency or PAW | Force mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named nutrient/water mechanism | no independent double vote with CORE_B | `CONTEXTUAL_ONLY` |
| `PARAM.BS.K_MG_INTERACTION@v1` | `BS-M11` | UNKNOWN; mechanism requires direct method-valid K/Mg evidence plus compatible exchange-complex context; no universal ratio target | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named crop/nutrient mechanism with shared-lineage control | base shares or Ca:Mg ratio alone → no nutrient Force; HOLD/UNKNOWN | `CONTEXTUAL_ONLY__ONE_NUTRIENT_MECHANISM_VOICE` |
| `PARAM.BS.ACIDITY_EXCHANGE_COMPLEX@v1` | `BS-M12` | UNKNOWN; requires method-valid CEC/ECEC, exchangeable H/Al, pH and crop/root context | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named acidity/root or lime-need mechanism | pH or source-reported base share alone → no activation/hard gate | `CONTEXTUAL_ONLY` |

## 5. `CORE_C_ORGANIC_MATTER`

**Source:** `FIELD_FACTOR_V1_SIGNAL_05_CORE_C_ORGANIC_MATTER_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Registered methods:** `16`

### Canonical method chain

Analyte identity is load-bearing: OM, SOC, humus and LOI are not interchangeable. The registry preserves source-native values and allows conversion only through a method/calibration-specific rule. Pair deltas require comparable analyte/method/depth/basis; a pair is not automatically a trend.

### Retired logic

Universal OM bands (`<2 limitation`, `2–3 medium`, `3–4 good`, `≥4 capacity`) and universal conversions (`SOC×1.724`, `SOC×2.0`) are retired. Water, mineralization, structure and pesticide effects remain named contextual mechanisms, not additional persistent votes.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `OM-M01` | analyte identity / source-native semantics | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.OM.ANALYTE_IDENTITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OM-M02` | SOC dry-combustion method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OM-M03` | wet-oxidation method identity | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OM-M04` | LOI method identity | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OM-M05` | SOC↔SOM conversion rule | `GOVERNANCE_QC` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.SOC_SOM_CONVERSION@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OM-M06` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `OM-M07` | 5-group relative mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.OM.RELATIVE_GROUP_BOUNDARIES@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `OM-M08` | separation-confidence method | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.SEPARATION_CONFIDENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `OM-M09` | pair-delta comparability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.PAIR_DELTA_COMPARABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `OM-M10` | trend evidence contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.OM.TREND_EVIDENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `OM-M11` | OM-water contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.WATER_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OM-M12` | OM×CEC shared-lineage rule | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `OM-M13` | OM-structure mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.STRUCTURE_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OM-M14` | OM-mineralization interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.MINERALIZATION_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OM-M15` | OM-pesticide interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.PESTICIDE_MAPPING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OM-M16` | model-domain gate (Saxton–Rawls etc.) | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.OM.ANALYTE_IDENTITY@v1` | `OM-M01` | OM / SOC / HUMUS / LOI remain distinct source-native analytes | identity rule | `OWNER_CONTRACT` · `TARGET_RULE` | all OM-family observations | unknown analyte → OM_ANALYTE_UNKNOWN | `GOVERNANCE_ONLY` |
| `PARAM.OM.SOC_SOM_CONVERSION@v1` | `OM-M05` | UNKNOWN unless method/calibration-specific factor is supplied | factor | `METHOD_CALIBRATION_REQUIRED` · `UNRESOLVED` | same method/calibration domain | no factor → preserve original analyte; do not convert | `DESCRIPTOR_ONLY` |
| `PARAM.OM.RELATIVE_GROUP_BOUNDARIES@v1` | `OM-M07` | p20/p40/p60/p80 only if common method/depth cohort is bound | percentile | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | same analyte, method and depth | incomparable → no group | `DESCRIPTOR_ONLY` |
| `PARAM.OM.SEPARATION_CONFIDENCE@v1` | `OM-M08` | UNKNOWN method-specific separation algorithm | ordinal confidence | `UNKNOWN` · `UNRESOLVED` | comparable cohort | until defined → confidence UNKNOWN | `NO_FORCE` |
| `PARAM.OM.PAIR_DELTA_COMPARABILITY@v1` | `OM-M09` | same analyte/method/depth/basis and traceable dates | rule | `OWNER_CONTRACT` · `TARGET_RULE` | two observations | not comparable → no delta/trend | `DESCRIPTOR_ONLY` |
| `PARAM.OM.TREND_EVIDENCE@v1` | `OM-M10` | minimum ≥3 comparable observations; same analyte/method/calibration/depth/spatial scope; time span sufficient; change must exceed method + sampling repeatability | observations/time/precision | `OWNER_CONTRACT` · `PARTIAL_EXPLICIT__UNRESOLVED_BINDING` | comparable historical OM/SOC observations | <3 or unresolved time-span/repeatability evidence → pair delta only; trend UNKNOWN | `PERSISTENT_TREND_DESCRIPTOR_ONLY` |
| `PARAM.OM.WATER_MAPPING@v1` | `OM-M11` | COARSE/SANDY: VERY_LOW VERY_STRONG_CONTRA; LOW STRONG_CONTRA; MID MINIMAL/NEUTRAL; HIGH STRONG_PRO; VERY_HIGH VERY_STRONG_PRO. MEDIUM: VERY_LOW STRONG_CONTRA; LOW MODERATE_CONTRA; MID MINIMAL/NEUTRAL; HIGH MODERATE_PRO; VERY_HIGH STRONG_PRO. FINE/CLAYEY: VERY_LOW MODERATE_CONTRA; LOW WEAK_CONTRA; MID MINIMAL/NEUTRAL; HIGH WEAK_PRO; VERY_HIGH MODERATE_PRO | 7-level contextual influence | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | comparable OM relative group × governed coarse/medium/fine substrate class inside one water mechanism | OM group incomparable, substrate class unresolved, or OM already consumed in same PTF lineage → UNKNOWN/suppress duplicate vote | `CONTEXTUAL_ONLY__ONE_WATER_MECHANISM_VOICE` |
| `PARAM.OM.MINERALIZATION_MAPPING@v1` | `OM-M14` | UNKNOWN; requires climate, soil, management and calibration | mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named N/mineralization mechanism | OM alone cannot create mineralization credit | `CONTEXTUAL_ONLY` |
| `PARAM.OM.PESTICIDE_MAPPING@v1` | `OM-M15` | UNKNOWN and active-ingredient-specific | mapping | `EVIDENCE_BINDING_REQUIRED` · `UNRESOLVED` | named AI/soil/mechanism | no generic OM pesticide rule | `CONTEXTUAL_ONLY` |
| `PARAM.OM.STRUCTURE_MAPPING@v1` | `OM-M13` | UNKNOWN; requires OM/SOC plus texture, BD/porosity or aggregation/root evidence and management context | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named structure/trafficability/root mechanism | OM level alone → no structure capacity/Force | `CONTEXTUAL_ONLY__SHARED_SUBSTRATE_LINEAGE` |

Notes:
- `PARAM.OM.WATER_MAPPING@v1` — AgroPlace PROVISIONAL_LOCAL@OM_WATER_V1; no universal mm/% coefficient; confidence remains separate and local calibration may supersede by version.

## 6. `CORE_C_NUTRIENT_SUPPLY`

**Source:** `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Registered methods:** `23`

### Canonical method chain

Each nutrient is an independent method-aware facet. The only target top-level nutrient states are `LOW_BY_METHOD`, `NOT_LOW_BY_METHOD` and `UNKNOWN_BY_METHOD` plus source/method detail. `NOT_LOW_BY_METHOD` is neutral and never means adequate, capacity or supports.

### Depth and applicability firewall

A published threshold tied to approximately 0–15 cm does not silently become a production threshold for current 0–30 cm ГОСПОДАРСТВО-ПІЛОТ samples. Bray in high-pH/calcareous context becomes `NOT_APPLICABLE/UNKNOWN`, not low or adequate. Sulfur and most micronutrient mappings remain unresolved until method, freshness, crop and region are bound. P, K and DTPA-Zn retain only the explicit provisional response priors recorded here; they are Layer-2 inputs, not fertilizer rates or persistent support scores.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `NUT-M01` | nutrient observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `NUT-M02` | method fingerprint schema | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `NUT-M03` | sampling-depth applicability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.DEPTH_TRANSFER@v1` | `NO_AGRONOMIC_VOTE` |
| `NUT-M04` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `NUT-P01` | Bray-1 applicability | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_BRAY_APPLICABILITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-P02` | Bray low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_BRAY_LOW@v1; PARAM.NUT.P_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `NUT-P03` | Olsen applicability | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-P04` | Olsen low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_OLSEN_LOW@v1; PARAM.NUT.P_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `NUT-P05` | P method-selection rule | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-K01` | NH4Ac K method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-K02` | dry/moist handling | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-K03` | K low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.K_NH4AC_LOW@v1; PARAM.NUT.K_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `NUT-MG01` | NH4Ac Mg method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-MG02` | Mg low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.MG_NH4AC_LOW@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `NUT-S01` | sulfate-S method identity | `GOVERNANCE_QC` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_LOW@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-S02` | S freshness | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_FRESHNESS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-S03` | S interpretability gate | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_LOW@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-ZN01` | DTPA Zn method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1; PARAM.NUT.ZN_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-ZN02` | Zn crop-specific response mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.ZN_FORCE_PRIOR@v1; PARAM.NUT.ZN_CROP_RESPONSE@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `NUT-B01` | hot-water B method | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.B_HOT_WATER_LOW@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `NUT-MICRO01` | generic micro crop-applicability rule | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.MICRO_CROP_APPLICABILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `NUT-FRESH01` | sample-age policy by analyte/method | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_FRESHNESS@v1` | `NO_AGRONOMIC_VOTE` |
| `NUT-CAL01` | local calibration lifecycle | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.LOCAL_CALIBRATION_LIFECYCLE@v1` | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.NUT.DEPTH_TRANSFER@v1` | `NUT-M03` | 0–15 cm reference thresholds do not automatically transfer to current 0–30 cm samples | rule | `OWNER_CONTRACT` · `TARGET_RULE` | method/depth applicability | unvalidated depth → PROVISIONAL_LOCAL or UNKNOWN; no hard gate | `QC_GATE` |
| `PARAM.NUT.P_BRAY_LOW@v1` | `NUT-P02` | P Bray <10 | mg/kg | `PROJECT_REFERENCE` · `PROVISIONAL_LOCAL` | Bray-1 applicable soil; current 0–30 depth caveat | Bray not applicable/method incomplete → UNKNOWN_BY_METHOD | `STATE_ELIGIBLE__LOW_ONLY` |
| `PARAM.NUT.P_BRAY_APPLICABILITY@v1` | `NUT-P01` | acid-to-neutral, non-calcareous context; around pH 7.3+ or carbonates requires NOT_APPLICABLE/REVIEW | rule | `REFERENCE` · `PROVISIONAL_REFERENCE` | confirmed Bray method + soil context | failed applicability → P UNKNOWN_BY_METHOD | `QC_GATE` |
| `PARAM.NUT.P_OLSEN_LOW@v1` | `NUT-P04` | P Olsen <8 (0–7 low reference) | mg/kg or ppm as source basis | `REFERENCE` · `PROVISIONAL_REFERENCE` | confirmed Olsen method, valid unit/depth/import identity | current anomalous/import-conflicted values → UNKNOWN/HOLD | `STATE_ELIGIBLE__LOW_ONLY` |
| `PARAM.NUT.P_FORCE_PRIOR@v1` | `NUT-P02; NUT-P04` | P_LOW_BY_METHOD + valid method + crop with established response calibration → STRONG/VERY_STRONG tension prior; depth/source limitation → ceiling MODERATE; P_NOT_LOW_BY_METHOD → INACTIVE/MINIMAL, never SUPPORT; P_UNKNOWN_BY_METHOD → UNKNOWN_ACTIVATION | Force prior | `OWNER_CONTRACT` · `PROVISIONAL_REFERENCE_LOCAL` | Layer 2 P-supply response mechanism; valid analytical method, crop response calibration, pH/carbonate and depth/source scope | missing applicability/calibration → UNKNOWN_ACTIVATION; no fertilizer rate and no hard gate | `CONTEXTUAL_ONLY__NO_RATE` |
| `PARAM.NUT.K_NH4AC_LOW@v1` | `NUT-K03` | K ≤100 | mg/kg | `REFERENCE_PROJECT` · `PROVISIONAL_REFERENCE_LOCAL` | confirmed NH4Ac K, handling/depth applicability | method/handling unknown → K_UNKNOWN_BY_METHOD | `STATE_ELIGIBLE__LOW_ONLY` |
| `PARAM.NUT.K_FORCE_PRIOR@v1` | `NUT-K03` | reliable K_LOW_BY_METHOD → STRONG tension prior; method/sample-handling unresolved → ceiling MODERATE; K_NOT_LOW_BY_METHOD → INACTIVE/MINIMAL, not SUPPORT | Force prior | `OWNER_CONTRACT` · `PROVISIONAL_REFERENCE_LOCAL` | Layer 2 K-supply mechanism with crop, CEC/clay/substrate, moisture, placement/timing and calibration context | method/handling/context unresolved → UNKNOWN or MODERATE ceiling; no fertilizer rate or hard gate | `CONTEXTUAL_ONLY__NO_RATE` |
| `PARAM.NUT.MG_NH4AC_LOW@v1` | `NUT-MG02` | Mg ≤50 | mg/kg | `REFERENCE_PROJECT` · `PROVISIONAL_REFERENCE` | confirmed compatible exchangeable/NH4Ac Mg | base-saturation Mg or method unknown → MG_UNKNOWN_BY_METHOD | `STATE_ELIGIBLE__LOW_ONLY` |
| `PARAM.NUT.S_LOW@v1` | `NUT-S01; NUT-S03` | UNKNOWN; no universal crop-neutral cutoff activated | mg/kg | `UNKNOWN` · `UNRESOLVED` | confirmed sulfate-S method, depth, freshness, crop/region | otherwise S_UNKNOWN_BY_METHOD | `HOLD` |
| `PARAM.NUT.S_FRESHNESS@v1` | `NUT-S02; NUT-FRESH01` | UNKNOWN analyte/method-specific expiry | days/months | `UNKNOWN` · `UNRESOLVED` | sample date + storage/handling | missing/expired → freshness UNKNOWN/HOLD | `QC_GATE` |
| `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1` | `NUT-ZN01` | 0.00–0.50 LOW; 0.51–0.75 MARGINAL; ≥0.76 NOT_LOW_REFERENCE | mg/kg | `REFERENCE` · `PROVISIONAL_REFERENCE` | confirmed DTPA Zn; crop/region/depth/pH applicability | method/applicability unknown → raw only/UNKNOWN | `DESCRIPTOR_ONLY__CONTEXTUAL_RESPONSE_LATER` |
| `PARAM.NUT.ZN_FORCE_PRIOR@v1` | `NUT-ZN01; NUT-ZN02` | for DTPA Zn and a sensitive crop: ≤0.50 → STRONG/VERY_STRONG response-concern prior; 0.51–0.75 → MODERATE; ≥0.76 → typically INACTIVE/MINIMAL by that reference | mg/kg + Force prior | `OWNER_CONTRACT` · `PROVISIONAL_REFERENCE` | confirmed DTPA method + sensitive crop + region/depth/pH applicability | method/crop/applicability unresolved → raw evidence/UNKNOWN; no universal all-crop truth or hard gate | `CONTEXTUAL_ONLY__NO_RATE` |
| `PARAM.NUT.B_HOT_WATER_LOW@v1` | `NUT-B01` | UNKNOWN crop-neutral v1 cutoff | mg/kg | `UNKNOWN` · `UNRESOLVED` | confirmed hot-water B + crop/soil scope | raw evidence only | `HOLD` |
| `PARAM.NUT.NOT_LOW_SEMANTICS@v1` | `NUT-P02; NUT-P04; NUT-K03; NUT-MG02; NUT-ZN01` | NOT_LOW_BY_METHOD is neutral; it does not prove adequacy/capacity/support | semantic rule | `OWNER_CONTRACT` · `TARGET_RULE` | all nutrient facets | none | `NO_POSITIVE_FORCE` |
| `PARAM.NUT.LOCAL_CALIBRATION_LIFECYCLE@v1` | `NUT-CAL01` | proposal → validation → human approval → version | lifecycle | `OWNER_CONTRACT` · `TARGET_GOVERNANCE` | local threshold changes | without approval threshold stays source/provisional | `GOVERNANCE_ONLY` |
| `PARAM.NUT.ZN_CROP_RESPONSE@v1` | `NUT-ZN02` | beyond PARAM.NUT.ZN_FORCE_PRIOR@v1, exact crop/phase/region-specific response calibration remains UNKNOWN | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `PARTIAL_EXPLICIT__UNRESOLVED_BINDING` | named crop/phase/region and method-valid DTPA Zn with pH context | missing binding → retain reference prior at its stated authority or UNKNOWN; no crop-specific rate/response claim | `CONTEXTUAL_ONLY` |
| `PARAM.NUT.MICRO_CROP_APPLICABILITY@v1` | `NUT-MICRO01` | UNKNOWN separately for each micronutrient × analytical method × crop/phase × soil context | applicability rule | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | optional micronutrient facets only | missing binding → raw evidence/UNKNOWN; no generic micro deficiency state | `CONTEXTUAL_ONLY` |

## 7. `CORE_C_SOIL_ANALYSIS`

**Source:** `FIELD_FACTOR_V1_SIGNAL_07_CORE_C_SOIL_ANALYSIS_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Registered methods:** `18`

### Role

This signal is an evidence/readiness layer and has `force_eligible=false`. Its methods govern observation identity, sample identity, assignment, source, method, unit, schema parity, conflicts, disposition, package integrity, consumer readiness, freshness, chain of custody, Data Gaps, snapshots and supersession.

### Non-compensatory rule

There is no completeness score. A package with excellent metadata and one corrupt load-bearing analyte exposes that analyte’s gate failure. Conflicts are per observation/analyte/consumer and are never averaged into a quality percentage.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `SA-M01` | soil observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `SA-M02` | sample identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M03` | subject/farm/field assignment semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M04` | source identity semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M05` | metadata provenance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M06` | method completeness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M07` | unit integrity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M08` | raw→typed schema parity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M09` | source-conflict construction | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M10` | conflict adjudication | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M11` | observation disposition | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M12` | package integrity status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M13` | per-consumer readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M14` | analyte-specific freshness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.SA.ANALYTE_FRESHNESS@v1` | `NO_AGRONOMIC_VOTE` |
| `SA-M15` | chain-of-custody status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `SA-M16` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `SA-M17` | canonical input snapshot | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `SA-M18` | source release / supersession | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.SA.GATE_SAMPLE_IDENTITY@v1` | `SA-M02..SA-M13` | GATE_SAMPLE_IDENTITY | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_FIELD_ASSIGNMENT@v1` | `SA-M02..SA-M13` | GATE_FIELD_ASSIGNMENT | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_METHOD_IDENTITY@v1` | `SA-M02..SA-M13` | GATE_METHOD_IDENTITY | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_UNIT_INTEGRITY@v1` | `SA-M02..SA-M13` | GATE_UNIT_INTEGRITY | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_SCHEMA_PARITY@v1` | `SA-M02..SA-M13` | GATE_SCHEMA_PARITY | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_SOURCE_CONFLICT@v1` | `SA-M02..SA-M13` | GATE_SOURCE_CONFLICT | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` | `SA-M02..SA-M13` | GATE_CONSUMER_APPLICABILITY | named gate | `OWNER_CONTRACT` · `TARGET_GATE` | per observation/analyte/consumer | fail → HOLD only affected observation/consumer; no averaging | `GOVERNANCE_ONLY` |
| `PARAM.SA.ANALYTE_FRESHNESS@v1` | `SA-M14` | delegated to analyte/method-specific parameter; no global package age | time | `ANALYTE_METHOD_SPECIFIC` · `UNRESOLVED_BINDING` | observation-specific | unknown → FRESHNESS_UNKNOWN | `GOVERNANCE_ONLY` |

## 8. `CORE_D_RELIEF`

**Source:** `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_D`  
**Registered methods:** `22`

### Canonical method chain

Geometry authority precedes DEM analysis. Metric and vertical reference systems, resampling, context buffer, hydrological conditioning, flow routing and spatial scale are part of every derived terrain value. Raw and conditioned DEM products remain separately traceable.

### Parameter debt

The source contracts explicitly bind the robust range (`p95−p05`), the provisional aspect-flat boundary (`1%`), slope/aspect summaries and provisional TPI scales (`≈90 m / ≈300 m`). Exact curvature, depression-candidate thresholds, full TWI processing binding, separation confidence and Standard→Premium concordance remain unresolved. Proxy outputs cannot hard gate; the legacy global `slope >3%` decision rule is retired.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `REL-M01` | geometry authority | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `REL-M02` | elevation-source ladder | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M03` | CRS / vertical datum | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.METRIC_CRS@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M04` | DEM resampling | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `REL-M05` | hydrological conditioning | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.DEM_CONDITIONING@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M06` | flow-routing algorithm | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.FLOW_ROUTING@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M07` | slope algorithm | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.SLOPE_ALGORITHM@v1; PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `REL-M08` | aspect circular statistics | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.ASPECT_SUMMARY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `REL-M09` | aspect flatness threshold | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.ASPECT_FLAT_THRESHOLD@v1; PARAM.REL.ASPECT_SUMMARY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `REL-M10` | robust elevation range | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.ROBUST_ELEVATION_RANGE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `REL-M11` | TPI local scale | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TPI_LOCAL_SCALE@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M12` | TPI landscape scale | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TPI_LANDSCAPE_SCALE@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M13` | curvature algorithm | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.CURVATURE_ALGORITHM@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M14` | flow accumulation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M15` | TWI | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TWI_ALGORITHM@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M16` | depression candidate | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.DEPRESSION_CANDIDATE@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M17` | terrain heterogeneity | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `REL-M18` | five relative groups | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.REL.RELATIVE_GROUP_BOUNDARIES@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `REL-M19` | separation confidence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.SEPARATION_CONFIDENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M20` | RTK/machine quality gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M21` | Standard→Premium concordance test | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.PREMIUM_CONCORDANCE@v1` | `NO_AGRONOMIC_VOTE` |
| `REL-M22` | terrain mechanism readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.REL.METRIC_CRS@v1` | `REL-M03` | project geometry/DEM to named metric CRS; retain source and vertical datum | CRS | `REFERENCE_METHOD` · `TARGET_RULE` | all metric terrain derivations | unknown CRS/datum → affected derivations HOLD | `QC_GATE` |
| `PARAM.REL.DEM_CONDITIONING@v1` | `REL-M05` | BREACH_THEN_FILL recommended default, but parameter remains provisional until golden validation | algorithm | `REFERENCE_PRIOR` · `PROVISIONAL_LOCAL` | hydrological derivations with context buffer | unbound method → HYDRO_TERRAIN_UNKNOWN | `MODEL_METHOD` |
| `PARAM.REL.FLOW_ROUTING@v1` | `REL-M06` | D∞ recommended standard; D8/MFD remain explicit alternatives; canonical binding pending validation | algorithm | `REFERENCE_PRIOR` · `PROVISIONAL_LOCAL` | flow/TWI derivations | algorithm unknown → no comparable flow metric | `MODEL_METHOD` |
| `PARAM.REL.SLOPE_ALGORITHM@v1` | `REL-M07` | 3×3 Horn or explicitly equivalent; output percent; same method/resolution cohort | algorithm | `REFERENCE_METHOD` · `PROVISIONAL_REFERENCE` | slope derivation | unknown method/resolution → SLOPE_UNKNOWN/NOT_COMPARABLE | `DESCRIPTOR_ONLY` |
| `PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1` | `REL-M07; REL-M17` | store slope_p25, slope_p50, slope_p75, slope_p90, slope_p95, slope_max_qc; area_share_slope_gt_X only with a separately versioned X | slope % / area share | `OWNER_CONTRACT` · `TARGET_RULE` | same DEM, algorithm, resolution, CRS and field geometry | missing/incomparable method → slope summary UNKNOWN; no single mean-slope verdict | `DESCRIPTOR_ONLY__X_NOT_IMPLICIT` |
| `PARAM.REL.ASPECT_FLAT_THRESHOLD@v1` | `REL-M09` | slope <1% → ASPECT_INACTIVE_OR_UNSTABLE | slope % | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | aspect summary; processing boundary only | missing slope/method → aspect UNKNOWN; sensitivity test required | `PROCESSING_CLASSIFICATION_ONLY` |
| `PARAM.REL.ASPECT_SUMMARY@v1` | `REL-M08; REL-M09` | circular aspect histogram with 8 or 16 versioned bins; dominant_aspect; aspect_concentration; slope_weighted_aspect; flat_area_share; slope<1% excluded/inactive | circular bins / concentration / area share | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | same DEM/method/resolution; exact bin count/version recorded | flat or method-incomparable cells → ASPECT_INACTIVE_OR_UNSTABLE / UNKNOWN; never arithmetic mean of degrees | `DESCRIPTOR_ONLY` |
| `PARAM.REL.ROBUST_ELEVATION_RANGE@v1` | `REL-M10` | ROBUST_RELIEF_RANGE = elevation_p95 − elevation_p05; retain raw min/max | m | `OWNER_CONTRACT` · `TARGET_FORMULA` | same DEM/method/resolution | missing quantiles/method → robust range UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.REL.TPI_LOCAL_SCALE@v1` | `REL-M11` | physical radius ≈90 m; TPI = cell elevation − neighborhood mean | m | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | Standard GLO-30; preserve physical radius across resolutions | scale/method missing → no TPI local state | `MODEL_PROXY__NO_HARD_GATE` |
| `PARAM.REL.TPI_LANDSCAPE_SCALE@v1` | `REL-M12` | physical radius ≈300 m; TPI = cell elevation − neighborhood mean | m | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | Standard GLO-30; preserve physical radius across resolutions | scale/method missing → no landscape TPI state | `MODEL_PROXY__NO_HARD_GATE` |
| `PARAM.REL.CURVATURE_ALGORITHM@v1` | `REL-M13` | UNKNOWN exact algorithm/scale | algorithm | `UNKNOWN` · `UNRESOLVED` | named DEM/resolution | no binding → curvature UNKNOWN | `MODEL_PROXY` |
| `PARAM.REL.TWI_ALGORITHM@v1` | `REL-M15` | TWI = ln(a / tan(beta)); exact flow-routing, conditioning, slope handling and resolution binding remains required | formula + algorithm binding | `REFERENCE_FORMULA` · `PARTIAL_EXPLICIT__UNRESOLVED_BINDING` | hydrologically valid DEM | no complete binding → TWI proxy unavailable | `MODEL_PROXY__NO_HARD_GATE` |
| `PARAM.REL.DEPRESSION_CANDIDATE@v1` | `REL-M16` | UNKNOWN depth/area/connectivity thresholds | m, m² | `UNKNOWN` · `UNRESOLVED` | conditioned/raw DEM pair and context buffer | no thresholds → depression candidate UNKNOWN | `MODEL_PROXY` |
| `PARAM.REL.RELATIVE_GROUP_BOUNDARIES@v1` | `REL-M18` | p20/p40/p60/p80 only for same metric/method/resolution cohort | percentile | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | comparable terrain metric | incomparable → no group | `DESCRIPTOR_ONLY` |
| `PARAM.REL.SEPARATION_CONFIDENCE@v1` | `REL-M19` | UNKNOWN | ordinal confidence | `UNKNOWN` · `UNRESOLVED` | comparable cohort | until defined → separation UNKNOWN | `NO_FORCE` |
| `PARAM.REL.PREMIUM_CONCORDANCE@v1` | `REL-M21` | UNKNOWN acceptance tolerance between Standard and Premium terrain products | metric-specific | `UNKNOWN` · `UNRESOLVED` | same field and metric | no tolerance → no promotion | `QC_GATE` |
| `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` | `REL-M02; REL-M20; REL-M22` | declared slope/aspect only → contextual ceiling MODERATE; Standard free-DEM terrain-only proxy → ceiling STRONG and hard_gate=false; validated Premium RTK/machine terrain may support VERY_STRONG; EXTREME/BLOCK requires independent safety/legal/physical impossibility, actual severe condition, or validated downstream gate | evidence rung / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | named terrain mechanism with source quality, CRS/datum, spatial identity and method proven | unvalidated/uncertain terrain → lower evidence rung or UNKNOWN; geometry alone never automatic BLOCK | `CONTEXTUAL_ONLY__NO_GLOBAL_RELIEF_FORCE` |

## 9. `CORE_E_OPERABILITY`

**Source:** `FIELD_FACTOR_V1_SIGNAL_09_CORE_E_OPERABILITY_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_E`  
**Registered methods:** `24`

### Canonical method chain

Operability is operation-specific and distinguishes field-caused physical constraints from farm/resource causes. Access, usable width, geometry, headland, obstacles, recurring event evidence, cause attribution, wet trafficability, impassability, delay and post-rain lag remain separate facets.

### No universal tier

There is no `DIFFICULT_FIELD`, no global `slope>5%`, no universal recurrence count and no field-wide operability score. Current wetness belongs Layer 2. A hard gate is possible only for a verified operation-specific physical impossibility, never from a proxy alone.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `OPE-M01` | operation-class taxonomy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `OPE-M02` | field-vs-farm cause taxonomy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `OPE-M03` | access-point evidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M04` | entry usable-width measurement | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.ENTRY_USABLE_WIDTH@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M05` | geometry-constraint derivation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `OPE-M06` | headland geometry | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.HEADLAND_GEOMETRY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M07` | obstacle registry | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M08` | operation-event schema | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M09` | operation coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `OPE-M10` | recurrence evidence contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.RECURRENCE_EVIDENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `OPE-M11` | cause-attribution contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `OPE-M12` | wet-trafficability pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.WET_TRAFFICABILITY_PATTERN@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M13` | impassability pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M14` | field-caused delay pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M15` | post-rain entry lag | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.POST_RAIN_ENTRY_LAG@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M16` | declared fallback | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M17` | terrain candidate mapping | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.TERRAIN_CANDIDATE_MAPPING@v1; PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `OPE-M18` | machinery-context interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.MACHINERY_CONTEXT@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OPE-M19` | current-wetness Layer-2 interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.CURRENT_WETNESS_INTERFACE@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OPE-M20` | relative-group mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.RELATIVE_GROUP_BOUNDARIES@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `OPE-M21` | separation confidence | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `OPE-M22` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `OPE-M23` | force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.FORCE_MAPPING@v1; PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `OPE-M24` | lifecycle / review expiry | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.REVIEW_EXPIRY@v1` | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.OPE.RECURRENCE_EVIDENCE@v1` | `OPE-M10` | UNKNOWN and operation-specific; no universal event count | events/seasons/coverage | `UNKNOWN` · `UNRESOLVED` | same operation class and field-caused attribution | insufficient coverage → UNKNOWN | `STATE_ELIGIBLE__NO_GENERIC_FORCE` |
| `PARAM.OPE.ENTRY_USABLE_WIDTH@v1` | `OPE-M04` | raw measured width; admissibility threshold depends on machinery/operation | m | `SOURCE_MEASUREMENT` · `CONTEXT_DEPENDENT` | access point + machinery context | without machinery context → descriptor only | `DESCRIPTOR_ONLY` |
| `PARAM.OPE.HEADLAND_GEOMETRY@v1` | `OPE-M06` | raw dimensions/turning geometry; no universal tier | m, area, geometry | `SOURCE_MEASUREMENT` · `CONTEXT_DEPENDENT` | operation/machinery-specific | missing context → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.OPE.WET_TRAFFICABILITY_PATTERN@v1` | `OPE-M12` | UNKNOWN recurrence/coverage mapping | pattern | `UNKNOWN` · `UNRESOLVED` | field-attributed recurring physical evidence | current wetness alone belongs Layer 2 | `STATE_ELIGIBLE__NO_HARD_GATE_BY_PROXY` |
| `PARAM.OPE.POST_RAIN_ENTRY_LAG@v1` | `OPE-M15` | raw lag may be stored; no universal category boundaries | days/hours | `SOURCE_NATIVE` · `UNRESOLVED_MAPPING` | comparable rain/operation events | no comparable events → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.OPE.TERRAIN_CANDIDATE_MAPPING@v1` | `OPE-M17` | UNKNOWN; terrain proxy is candidate evidence only | mapping | `UNKNOWN` · `UNRESOLVED` | validated terrain carrier | proxy alone cannot hard block | `PROXY_ONLY` |
| `PARAM.OPE.RELATIVE_GROUP_BOUNDARIES@v1` | `OPE-M20` | UNKNOWN unless operation-specific common metric/cohort bound | percentile | `UNKNOWN` · `UNRESOLVED` | same operation/method cohort | otherwise no group | `DESCRIPTOR_ONLY` |
| `PARAM.OPE.FORCE_MAPPING@v1` | `OPE-M23` | UNKNOWN and operation-specific | Force mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | candidate operation × machinery × current context | no mapping → no Force | `CONTEXTUAL_ONLY` |
| `PARAM.OPE.REVIEW_EXPIRY@v1` | `OPE-M24` | UNKNOWN by evidence type | time | `UNKNOWN` · `UNRESOLVED` | declared/proxy/observed state | expired evidence → review/UNKNOWN; raw record retained | `GOVERNANCE_ONLY` |
| `PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` | `OPE-M16; OPE-M17; OPE-M23` | spatial/terrain proxy only → maximum MODERATE; declared constraint → maximum STRONG by default; recurrent observed pattern → STRONG/VERY_STRONG; confirmed structural impossibility → EXTREME/BLOCK only inside the matching operation | evidence rung / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | operation-specific field-caused physical mechanism with machinery/context match | missing attribution/context → UNKNOWN; proxy alone never hard BLOCK; declaration exceeds STRONG only if directly verifiable physical condition | `CONTEXTUAL_ONLY__OPERATION_SCOPED` |
| `PARAM.OPE.MACHINERY_CONTEXT@v1` | `OPE-M18` | UNKNOWN operation-specific binding over equipment width, turning radius, axle/load/traction and access/headland geometry | contextual equipment envelope | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named operation and machinery configuration | without machinery context → persistent descriptors only; no DIFFICULT_FIELD verdict | `CONTEXTUAL_ONLY` |
| `PARAM.OPE.CURRENT_WETNESS_INTERFACE@v1` | `OPE-M19` | current measured/forecast wetness belongs Layer 2 and combines with persistent recurrence/physical evidence; it never rewrites persistent CORE_E | interface rule | `OWNER_CONTRACT` · `TARGET_RULE` | named current operation window | missing current wetness → current feasibility UNKNOWN; persistent memory unchanged | `CONTEXTUAL_ONLY__NO_PERSISTENT_RECALC` |

## 10. `MEM_A_ROTATION_PATTERN`

**Source:** `FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_A`  
**Registered methods:** `27`

### Canonical method chain

MEM_A stores calendar-slot facts and descriptors: sequence, predecessor, crop/family/host identities, counts, shares, Shannon/effective numbers, repeats, runs, transitions, return intervals, censoring, coverage and split/merge lineage.

### No normative threshold

MEM_A does not declare `diverse = supports`, `narrow = constrains`, `family share>50% = limitation` or any generic return interval. Those become named candidate/crop/pathogen mechanisms in the next registry. Unknown calendar years remain explicit and prevent false exact intervals.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `ROT-M01` | calendar-slot construction | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M02` | crop-episode role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M03` | crop identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M04` | unknown-year semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M05` | predecessor semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M06` | botanical-family mapping | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M07` | host-group mapping | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M08` | crop counts/shares | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.KNOWN_SHARE@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `ROT-M09` | family counts/shares | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.KNOWN_SHARE@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `ROT-M10` | Shannon H crop | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.SHANNON@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M11` | effective crop number | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.EFFECTIVE_NUMBER@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M12` | Shannon H family | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.SHANNON@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M13` | effective family number | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.EFFECTIVE_NUMBER@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M14` | adjacent crop repeat | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.ADJACENT_REPEAT@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M15` | max crop run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M16` | adjacent family repeat | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.ADJACENT_REPEAT@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M17` | max family run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M18` | transition counts | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND | `DESCRIPTOR_OR_EVIDENCE` |
| `ROT-M19` | crop return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `ROT-M20` | family return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `ROT-M21` | host-group return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `ROT-M22` | censoring / unknown intervals | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.ROT.RETURN_INTERVAL@v1` | `NO_AGRONOMIC_VOTE` |
| `ROT-M23` | last-known occurrence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M24` | rolling window definitions | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.WINDOWS@v1` | `NO_AGRONOMIC_VOTE` |
| `ROT-M25` | coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND | `NO_AGRONOMIC_VOTE` |
| `ROT-M26` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `ROT-M27` | mechanism-readiness interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.ROT.NORMATIVE_THRESHOLDS@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.ROT.WINDOWS@v1` | `ROT-M24` | ROLLING_8_CALENDAR_YEARS and FULL_AVAILABLE_HISTORY; current ГОСПОДАРСТВО-ПІЛОТ 2018–2025 | calendar years | `OWNER_CONTRACT` · `TARGET_RULE` | calendar-slot history | unknown years remain explicit slots | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.KNOWN_SHARE@v1` | `ROT-M08; ROT-M09` | count / known calendar slots; also lower_bound=count/all slots; unknown_share=unknown/all slots | share | `OWNER_CONTRACT` · `TARGET_FORMULA` | calendar-slot history | zero known denominator → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.SHANNON@v1` | `ROT-M10; ROT-M12` | H = −Σ p_i ln(p_i) on known slots | nats | `REFERENCE_FORMULA` · `TARGET_FORMULA` | canonical crop/family identities; known slots only | no known slots → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.EFFECTIVE_NUMBER@v1` | `ROT-M11; ROT-M13` | N_eff = exp(H) | effective categories | `REFERENCE_FORMULA` · `TARGET_FORMULA` | valid H | H unknown → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.ADJACENT_REPEAT@v1` | `ROT-M14; ROT-M16` | only adjacent known calendar slots; unknown gap breaks exact claim | count/run | `OWNER_CONTRACT` · `TARGET_RULE` | calendar sequence | unknown adjacency → repeat UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.RETURN_INTERVAL@v1` | `ROT-M19; ROT-M20; ROT-M21; ROT-M22` | calendar-year endpoint gap; exact only if all intervening slots known and no occurrence; otherwise censored/unknown | years | `OWNER_CONTRACT` · `TARGET_RULE` | crop/family/mechanism-specific host identity | unknown intervening slot → censored/UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.ROT.NORMATIVE_THRESHOLDS@v1` | `ROT-M27` | NONE inside MEM_A; normative return/host pressure belongs contextual mechanisms | rule | `OWNER_CONTRACT` · `FORBIDDEN_IN_MEM_A` | all descriptors | no threshold → descriptor remains factual | `NO_DIRECT_FORCE` |

## 11. `MEM_B_DISEASE`

**Source:** `FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Registered methods:** `29`

### Canonical method chain

Disease memory separates raw event identity, canonical pathogen identity, host relation, scouting coverage, zero/missing semantics, incidence, severity, source-native ordinal, within-season summary, positive seasons, recurrence, denominators, recency, spatial/diagnostic status, lab detection and model/proxy pressure.

### Recurrence meaning

The two-season rule establishes only `RECURRENT_OBSERVED` factual memory. It does not create a high-pressure Force. Negative evidence requires coverage. The legacy `meanStar≥3 AND positive share≥40%` rule is retired.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `DIS-M01` | disease observation event identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M03` | raw-name ambiguity policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M04` | crop-context identity resolution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M05` | host relation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M06` | scouting event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M07` | negative-evidence coverage gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.NEGATIVE_EVIDENCE_GATE@v1` | `NO_AGRONOMIC_VOTE` |
| `DIS-M08` | zero semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M09` | missing-record semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M10` | incidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M11` | severity | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M12` | source-native ordinal rating | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M13` | within-season event summary | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.WITHIN_SEASON_SUMMARY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M14` | positive season | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M15` | recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.RECURRENCE@v1; PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `DIS-M16` | calendar denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.CALENDAR_POSITIVE_SHARE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M17` | host-year denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.HOST_POSITIVE_SHARE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M18` | covered-host denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.COVERED_HOST_POSITIVE_SHARE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M19` | recency | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.RECENCY_DECAY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M20` | spatial scope | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M21` | diagnostic status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M22` | lab pathogen detection | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `DIS-M23` | modelled historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `DIS-M24` | proxy historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `DIS-M25` | model/current-layer separation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M26` | shared lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M27` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `DIS-M28` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `DIS-M29` | data-gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.DIS.RECURRENCE@v1` | `DIS-M15` | at least 2 distinct calendar host seasons with positive evidence for same canonical disease | positive host seasons | `OWNER_CONTRACT` · `TARGET_RULE` | canonical disease identity + host seasons | identity/host/coverage unresolved → recurrence UNKNOWN | `MEMORY_DESCRIPTOR_ONLY` |
| `PARAM.DIS.CALENDAR_POSITIVE_SHARE@v1` | `DIS-M16` | positive calendar years / calendar years | share | `OWNER_CONTRACT` · `TARGET_FORMULA` | calendar history | denominator missing → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.DIS.HOST_POSITIVE_SHARE@v1` | `DIS-M17` | positive host years / known host years | share | `OWNER_CONTRACT` · `TARGET_FORMULA` | host relation known | no known host years → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.DIS.COVERED_HOST_POSITIVE_SHARE@v1` | `DIS-M18` | positive covered host years / covered host years; coverage=covered host years/known host years | share | `OWNER_CONTRACT` · `TARGET_FORMULA` | coverage-qualified scouting | no coverage → no negative evidence | `DESCRIPTOR_ONLY` |
| `PARAM.DIS.NEGATIVE_EVIDENCE_GATE@v1` | `DIS-M07` | method/coverage-specific; no row or zero is not negative evidence | gate | `OWNER_CONTRACT` · `TARGET_RULE` | explicit coverage and zero semantics | missing coverage → UNKNOWN | `GOVERNANCE_ONLY` |
| `PARAM.DIS.WITHIN_SEASON_SUMMARY@v1` | `DIS-M13` | UNKNOWN carrier-specific summary; incidence, severity and source-native ordinal remain separate | method | `UNKNOWN` · `UNRESOLVED` | comparable within-season observations | no method → retain events only | `DESCRIPTOR_ONLY` |
| `PARAM.DIS.RECENCY_DECAY@v1` | `DIS-M19` | NONE universal in v1 | decay | `OWNER_CONTRACT` · `UNRESOLVED/NOT_AUTHORIZED` | disease-specific future mechanism | no decay → preserve event dates | `NO_HIDDEN_DECAY` |
| `PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` | `DIS-M15; DIS-M23; DIS-M24` | NO_POSITIVE_RECORD → no positive or negative Force; NOT_OBSERVED_WITH_COVERAGE may lower concern only in matching scope/window; validated MODELLED/PROXY pressure may reach VERY_STRONG but no default hard BLOCK; observed recurrence may support STRONG/VERY_STRONG/EXTREME in a disease-specific mechanism | evidence class / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | candidate host × disease biology × recency × current context; no cross-disease sum | missing identity/coverage/context → UNKNOWN/INACTIVE as applicable; no safety bonus and no hard gate from proxy alone | `CONTEXTUAL_ONLY__DISEASE_SPECIFIC` |

## 12. `MEM_B_PEST`

**Source:** `FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Registered methods:** `32`

### Canonical method chain

Pest identity, life stage, sampling method/unit, trap identity/lure/operability/exposure, injury and attribution are part of the observation. Trap detection is not crop infestation; an operable trap zero is not equivalent to a scouting zero.

### Threshold boundary

Economic/action thresholds are current crop × phase × life stage × method × unit × condition contracts and live outside persistent MEM_B. They may consume persistent memory but cannot be stored as a timeless Field state. Beneficial observations remain separate and do not subtract pest memory arithmetically.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `PST-M01` | pest observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M03` | object-type validation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M04` | raw generic-name policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M05` | life-stage vocabulary | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M06` | stage provenance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M07` | scouting event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M08` | sampling-method identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M09` | sampling-unit identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M10` | sweep sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M11` | plant/stem/ear sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M12` | soil sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M13` | trap identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M14` | lure identity / expiry | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `PST-M15` | trap operability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `PST-M16` | trap exposure normalization | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.TRAP_EXPOSURE_NORMALIZATION@v1` | `NO_AGRONOMIC_VOTE` |
| `PST-M17` | trap-negative evidence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.TRAP_NEGATIVE@v1` | `NO_AGRONOMIC_VOTE` |
| `PST-M18` | injury observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M19` | injury attribution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.PST.INJURY_ATTRIBUTION@v1` | `NO_AGRONOMIC_VOTE` |
| `PST-M20` | source-native star | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M21` | recurrence by direct observation | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PST.DIRECT_RECURRENCE@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `PST-M22` | trap recurrence | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `PST-M23` | injury recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `PST-M24` | host denominator | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE | `NO_AGRONOMIC_VOTE` |
| `PST-M25` | migratory-pressure context | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.MIGRATORY_PRESSURE_MAPPING@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PST-M26` | modelled historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `PST-M27` | regional proxy pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `PST-M28` | beneficial observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.PST.BENEFICIAL_SUBTRACTION@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `PST-M29` | economic-threshold interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.ECONOMIC_THRESHOLD@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `PST-M30` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `PST-M31` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `PST-M32` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.PST.DIRECT_RECURRENCE@v1` | `PST-M21` | at least 2 distinct relevant seasons only when organism/life stage/carrier are comparable; exact scope retained | seasons | `OWNER_CONTRACT` · `PROVISIONAL_RULE` | canonical pest identity + comparable observation carrier | incomparable/missing → recurrence UNKNOWN | `MEMORY_DESCRIPTOR_ONLY` |
| `PARAM.PST.TRAP_NEGATIVE@v1` | `PST-M17` | zero is valid negative only with operable trap, valid lure/exposure and known sampling window | gate | `OWNER_CONTRACT` · `TARGET_RULE` | trap method | failed operability → TRAP_ZERO_INVALID/UNKNOWN | `GOVERNANCE_ONLY` |
| `PARAM.PST.TRAP_EXPOSURE_NORMALIZATION@v1` | `PST-M16` | UNKNOWN by trap/lure/method | per trap-day or source unit | `METHOD_SPECIFIC` · `UNRESOLVED` | comparable trap observations | no normalization → raw trap count only | `DESCRIPTOR_ONLY` |
| `PARAM.PST.INJURY_ATTRIBUTION@v1` | `PST-M19` | requires causal attribution; injury alone may remain cause unknown | evidence rule | `OWNER_CONTRACT` · `TARGET_RULE` | injury observation | unresolved cause → INJURY_OBSERVED_CAUSE_UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.PST.ECONOMIC_THRESHOLD@v1` | `PST-M29` | external versioned threshold identity: pest, crop, phase, life stage, sampling method/unit, conditions, value, authority, region, version | threshold record | `EXTERNAL_CONTEXT_REGISTRY` · `UNRESOLVED_BINDING` | current Layer 2 only | method mismatch/missing threshold → HOLD/UNKNOWN | `CONTEXTUAL_ONLY` |
| `PARAM.PST.BENEFICIAL_SUBTRACTION@v1` | `PST-M28` | FORBIDDEN: beneficial observations do not arithmetically subtract persistent pest memory | rule | `OWNER_CONTRACT` · `FORBIDDEN` | all pest memory | none | `NO_SCORE` |
| `PARAM.PST.MIGRATORY_PRESSURE_MAPPING@v1` | `PST-M25` | UNKNOWN pest × region × migration source × crop phase × current weather mapping; migration signal remains proxy context | contextual mapping | `CONTEXTUAL_REGISTRY_REQUIRED` · `UNRESOLVED` | named migratory pest/current crop context | missing/weak binding → no persistent infestation or hard gate | `CONTEXTUAL_ONLY__PROXY` |
| `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` | `PST-M21; PST-M22; PST-M25; PST-M26; PST-M27; PST-M29` | persistent memory state alone → no Force; trap/migration proxy may make scouting priority strong but does not by itself justify treatment BLOCK/GATE; validated MODELLED/PROXY may reach VERY_STRONG contextual tension; hard treatment gate requires current crop/phase/life-stage/method threshold or separate evidence rule | evidence class / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | pest × life stage × current crop/phase × abundance/threshold × weather/phenology context | missing current threshold or method match → HOLD/UNKNOWN; NO_POSITIVE_RECORD gives no SUPPORT | `CONTEXTUAL_ONLY__NO_MEMORY_ONLY_TREATMENT_GATE` |

## 13. `MEM_B_WEED`

**Source:** `FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Registered methods:** `32`

### Canonical method chain

Weed biological identity and agronomic role are separate. Emerged density, cover, frequency, patch area, seed set, seed return, seedbank evidence, perennial propagules, persistence mode, recurrence and post-treatment survival remain distinct carriers.

### Resistance seam

Zero emergence does not prove zero seedbank. Post-treatment survival is not resistance; it creates a governed handoff to MEM_C only when treatment, exposure, identity and context are linked. The inherited `meanStar≥3 AND share≥40%` rule is retired.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `WED-M01` | weed observation event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M03` | raw-name alias/ambiguity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M04` | biological identity ↔ agronomic role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M05` | volunteer crop role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M06` | parasitic weed role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M07` | growth-stage vocabulary | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M08` | emergence-cohort derivation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.COHORT_DERIVATION@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `WED-M09` | density sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M10` | cover estimation | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M11` | frequency sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M12` | patch mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `WED-M13` | spatial patch comparison | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `WED-M14` | seed-set observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M15` | seed-return evidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M16` | seedbank soil sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M17` | seed extraction/count | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M18` | seedbank germination assay | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M19` | seedbank proxy/model | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.SEEDBANK_PROXY@v1; PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `WED-M20` | perennial-propagule evidence | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M21` | persistence-mode mapping | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_PROXY__NO_HARD_GATE` |
| `WED-M22` | scouting coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `WED-M23` | zero semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.WED.ZERO_SEMANTICS@v1` | `NO_AGRONOMIC_VOTE` |
| `WED-M24` | recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.WED.RECURRENCE@v1; PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `WED-M25` | denominator selection | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE | `NO_AGRONOMIC_VOTE` |
| `WED-M26` | source-native star | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M27` | post-treatment survival | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `WED-M28` | herbicide-failure causal interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | NEXT_MECHANISM_REGISTRY · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `WED-M29` | resistance-evidence handoff to MEM_C | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | NEXT_MECHANISM_REGISTRY · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `WED-M30` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `WED-M31` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `WED-M32` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.WED.RECURRENCE@v1` | `WED-M24` | at least 2 distinct relevant seasons only with canonical identity and comparable carrier; no universal severity threshold | seasons | `OWNER_CONTRACT` · `PROVISIONAL_RULE` | same weed/role/carrier | incomparable/missing → UNKNOWN | `MEMORY_DESCRIPTOR_ONLY` |
| `PARAM.WED.ZERO_SEMANTICS@v1` | `WED-M23` | zero emergence ≠ zero seedbank; zero requires method/coverage scope | rule | `OWNER_CONTRACT` · `TARGET_RULE` | explicit above-ground or seedbank method | no coverage → UNKNOWN | `GOVERNANCE_ONLY` |
| `PARAM.WED.COHORT_DERIVATION@v1` | `WED-M08` | UNKNOWN timing/window rule; requires dated observations | time window | `UNKNOWN` · `UNRESOLVED` | comparable emergence observations | no timing evidence → no cohort claim | `DESCRIPTOR_ONLY` |
| `PARAM.WED.SEEDBANK_PROXY@v1` | `WED-M19` | UNKNOWN model and calibration; emerged plants cannot be directly converted to seedbank | model | `UNKNOWN` · `UNRESOLVED` | named proxy inputs | no model → SEEDBANK_UNKNOWN | `MODEL_PROXY__NO_HARD_GATE` |
| `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` | `WED-M27; WED-M28; WED-M29` | survival is evidence requiring application/exposure/identity/context; not resistance by itself | evidence rule | `OWNER_CONTRACT` · `TARGET_RULE` | linked treatment and weed observations | missing causal carrier → failure unresolved; resistance handoff only | `NO_AUTOMATIC_RESISTANCE` |
| `PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` | `WED-M19; WED-M21; WED-M24` | recurrence alone → no Force; validated seedbank/model/proxy may create strong relevance or scouting tension but no default hard BLOCK; confirmed resistance constrains only the affected Protection/MoA mechanism, not the whole crop or field | evidence class / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | weed identity/role × current crop/stage/density/spatial pattern × persistence/control context | missing current context → UNKNOWN; NO_POSITIVE_RECORD gives no SUPPORT; no cross-weed compensation | `CONTEXTUAL_ONLY__SPECIES_AND_MECHANISM_SCOPED` |

## 14. `MEM_C_HERBICIDE_MOA_LEGACY`

**Source:** `FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_C`  
**Registered methods:** `34`

### Three causal worlds

```text
EXPOSURE / SELECTION PRESSURE
CARRYOVER / PLANT-BACK
RESISTANCE EVIDENCE
```

They do not share one severity. Active ingredient is the agronomic atom; product is a composition container; HRAC is versioned classification evidence. Repeated seasonal MoA exposure is descriptive and not resistance. Missing exact application date may still allow selection-history memory while forcing carryover `HOLD`.

### Runtime delta

The current three-season marker may remain only through the explicit `PROVISIONAL_LOCAL` parameter. Exact carryover and cross-resistance cannot be inferred from group membership or brand text.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `MEMC-M01` | application-event identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M02` | product identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M03` | product-composition resolution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M04` | active-ingredient identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M05` | AI identity conflict | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M06` | AI→HRAC claim | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M07` | HRAC classification version | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMC-M08` | legacy→numeric HRAC crosswalk | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMC-M09` | raw-MoA conflict reconciliation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M10` | AI exposure event | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M11` | application count | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M12` | AI-season presence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.SEASON_PRESENCE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M13` | MoA-season presence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.SEASON_PRESENCE@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M14` | consecutive-exposure run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M15` | repeated-selection marker | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.REPEATED_MOA_SEASONS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M16` | selection-pressure maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MEMC-M17` | exposure coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M18` | treated spatial scope | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M19` | carryover input readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CARRYOVER_INPUT_READINESS@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMC-M20` | AI-specific carryover model | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.AI_CARRYOVER_MODEL@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M21` | group-level carryover fallback | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.GROUP_FALLBACK@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M22` | source-native carryover label | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMC-M23` | plant-back interval | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.PLANT_BACK@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M24` | candidate sensitivity | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CANDIDATE_SENSITIVITY_BINDING@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M25` | carryover expiry | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CARRYOVER_EXPIRY@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M26` | weed-survivor link | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M27` | resistance suspicion | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M28` | expert-declared resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M29` | bioassay resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M30` | genetic/molecular resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M31` | cross-resistance relation | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CROSS_RESISTANCE@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMC-M32` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMC-M33` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MEMC-M34` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.MEMC.REPEATED_MOA_SEASONS@v1` | `MEMC-M15` | 3 | seasons with MoA presence | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | versioned exposure history; descriptive selection marker | coverage/identity incomplete → maturity lowered or UNKNOWN | `DESCRIPTOR_ONLY__NOT_RESISTANCE` |
| `PARAM.MEMC.SEASON_PRESENCE@v1` | `MEMC-M12; MEMC-M13` | one AI/MoA presence per season; application count stored separately | binary per season | `OWNER_CONTRACT` · `TARGET_RULE` | resolved application→product→AI→HRAC | identity conflict → no silent presence | `DESCRIPTOR_ONLY` |
| `PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1` | `MEMC-M07; MEMC-M08` | ГОСПОДАРСТВО-ПІЛОТ-relevant/versioned subset: A→1; B→2; O→4; C1/C2→5; F1→12; K3→15; F2→27; not exhaustive; raw legacy label retained | mapping | `MODELLED_NORMALIZATION` · `PROVISIONAL__FOUNDATION_JOIN_PENDING` | legacy source rows only; exact HRAC classification version required | unresolved/conflicting label → preserve raw + identity conflict; no guessed code | `IDENTITY_NORMALIZATION_ONLY` |
| `PARAM.MEMC.CARRYOVER_INPUT_READINESS@v1` | `MEMC-M19` | requires exact AI, application date, rate, soil/context, weather/conditions, candidate and source rule | readiness gate | `OWNER_CONTRACT` · `TARGET_RULE` | candidate-specific carryover evaluation | missing exact date/AI/etc. → CARRYOVER HOLD | `GOVERNANCE_ONLY` |
| `PARAM.MEMC.AI_CARRYOVER_MODEL@v1` | `MEMC-M20` | UNKNOWN and AI/source/jurisdiction-specific | model | `EVIDENCE_BINDING_REQUIRED` · `UNRESOLVED` | exact AI/candidate/context | no binding → no carryover verdict | `CONTEXTUAL_ONLY` |
| `PARAM.MEMC.GROUP_FALLBACK@v1` | `MEMC-M21` | UNKNOWN; permitted only by explicit governed fallback and weaker authority | rule | `OWNER_CONTRACT` · `UNRESOLVED` | AI model absent but group evidence explicitly supports fallback | otherwise HOLD | `CONTEXTUAL_ONLY__NO_HARD_BLOCK_DEFAULT` |
| `PARAM.MEMC.PLANT_BACK@v1` | `MEMC-M23` | source-native AI/product/crop/jurisdiction-specific interval; no universal number | time | `LEGAL_SOURCE_BINDING` · `UNRESOLVED_PER_RECORD` | exact registration/label source | missing exact source/date → HOLD | `CONTEXTUAL_GATE_IF_VERIFIED` |
| `PARAM.MEMC.CROSS_RESISTANCE@v1` | `MEMC-M31` | no automatic cross-resistance; requires explicit evidence relation and scope | relation | `OWNER_CONTRACT` · `TARGET_RULE` | weed/AI/MoA/test-specific evidence | absent relation → UNKNOWN, not inferred | `EVIDENCE_ONLY` |
| `PARAM.MEMC.CANDIDATE_SENSITIVITY_BINDING@v1` | `MEMC-M24` | UNKNOWN explicit candidate crop/variety/hybrid × active ingredient/MoA × source-rule binding | candidate sensitivity relation | `EVIDENCE_BINDING_REQUIRED` · `UNRESOLVED` | named candidate and accepted AI-specific evidence | missing binding → candidate sensitivity HOLD; no group/brand fallback | `CONTEXTUAL_ONLY` |
| `PARAM.MEMC.CARRYOVER_EXPIRY@v1` | `MEMC-M25` | UNKNOWN active-ingredient-specific expiry/plant-back rule using exact date, rate, soil, weather/conditions, candidate and source version | time/context rule | `EVIDENCE_BINDING_REQUIRED` · `UNRESOLVED` | exact application and accepted AI-specific source rule | missing exact date/rate/context → carryover HOLD; selection-history memory may remain usable | `CONTEXTUAL_ONLY` |
| `PARAM.MEMC.GATE_ELIGIBILITY@v1` | `MEMC-M20; MEMC-M21; MEMC-M23; MEMC-M25; MEMC-M31` | confirmed resistance may create EXTREME/BLOCK only for the affected current option; verified legal/physical plant-back restriction may BLOCK the affected candidate; group fallback or incomplete model cannot hard-BLOCK by default; missing exact binding → HOLD | gate eligibility rule | `OWNER_CONTRACT` · `TARGET_RULE` | specific weed/AI/MoA/test or exact AI/product/crop/jurisdiction/date/context binding | unresolved identity/date/model/evidence → HOLD/UNKNOWN; never whole-field/crop block by exposure count alone | `CONTEXTUAL_GATE_IF_VERIFIED__OPTION_SCOPED` |

## 15. `MEM_D_YIELD_PERFORMANCE`

**Source:** `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_D`  
**Registered methods:** `30`

### Canonical method chain

Historical yield is factual evidence, never prediction. The registry separates observation quality, exact peer set, annual relative index, general and crop-specific medians, raw and relative CV, observed min/max, Tukey hinges, local anchors, rank/group, bootstrap uncertainty, reference separation, rank interval, separation confidence, maturity, Field Rating interface and historical-stress interface.

### Critical interpretation firewall

Rank can display with low separation confidence. `VERY_HIGH` group does not mean capacity. Observed minimum/maximum are not biological floor/ceiling. Field Rating 20/20 remains separate. The historical stress classifier is unresolved, so `DRY_YEAR_DELTA` is not executable in v1 until validated.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `MEMD-M01` | yield-observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M02` | yield basis / moisture basis | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M03` | harvested-area completeness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M04` | yield-source quality | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M05` | canonical crop identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M06` | peer eligibility | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M07` | peer-support maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.PEER_SUPPORTED_N@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMD-M08` | unweighted median denominator | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANNUAL_INDEX@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M09` | inclusive-reference policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.INCLUSIVE_REFERENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMD-M10` | leave-one-out sensitivity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.INCLUSIVE_REFERENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMD-M11` | annual relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANNUAL_INDEX@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MEMD-M12` | reference-set version/hash | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M13` | general relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.GENERAL_INDEX@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MEMD-M14` | crop-specific relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CROP_INDEX@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MEMD-M15` | raw yield CV | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CV@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M16` | relative index CV | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CV@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MEMD-M17` | observed min/max | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.OBSERVED_EXTREMES@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M18` | Tukey hinges | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.HINGES@v1; PARAM.MEMD.HINGE_MIN_N@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M19` | anchored position | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANCHOR_LOW@v1; PARAM.MEMD.ANCHOR_HIGH@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M20` | 5-group midrank mapping | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.GROUP_BOUNDARIES@v1; PARAM.MEMD.GROUP_MIN_REFERENCE_N@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MEMD-M21` | joint year-cluster bootstrap | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.BOOTSTRAP_REPLICATES@v1; PARAM.MEMD.BOOTSTRAP_INTERVAL@v1; PARAM.MEMD.BOOTSTRAP_SEED@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M22` | reference separation | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.REFERENCE_SEPARATION@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M23` | bootstrap rank interval | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.SEPARATION_SPANS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M24` | separation confidence | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.SEPARATION_SPANS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MEMD-M25` | sample maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.HISTORY_SUPPORTED_N@v1; PARAM.MEMD.CROP_SUPPORT_LADDER@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1; PARAM.MEMD.STRESS_CLASS_SUPPORT@v1; PARAM.MEMD.GROUP_MIN_REFERENCE_N@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMD-M26` | Field Rating interface | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.FIELD_RATING_FIREWALL@v1` | `NO_AGRONOMIC_VOTE` |
| `MEMD-M27` | historical stress interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMD.STRESS_CLASS_SUPPORT@v1; PARAM.MEMD.HISTORICAL_STRESS_CLASSIFIER@v1` | `NO_PERSISTENT_FORCE__LAYER2_ONLY` |
| `MEMD-M28` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MEMD-M29` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MEMD-M30` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.MEMD.ANNUAL_INDEX@v1` | `MEMD-M08; MEMD-M11` | Yield(field,crop,year) / unweighted median eligible same canonical crop/year farm peers | relative index | `OWNER_CONTRACT` · `TARGET_FORMULA` | valid yield basis, crop identity, peer eligibility | invalid/zero denominator → UNKNOWN | `DESCRIPTOR_ONLY__NO_PREDICTION` |
| `PARAM.MEMD.INCLUSIVE_REFERENCE@v1` | `MEMD-M09; MEMD-M10` | inclusive median is canonical; leave-one-out and self-influence delta are required diagnostics | policy | `OWNER_CONTRACT` · `TARGET_RULE` | annual peer set | small peer sensitivity lowers confidence; does not silently swap denominator | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.GENERAL_INDEX@v1` | `MEMD-M13` | median of valid annual relative indices; equal-season weighting | relative index | `OWNER_CONTRACT` · `TARGET_FORMULA` | valid annual indices | no valid indices → UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.CROP_INDEX@v1` | `MEMD-M14` | median annual indices for that crop | relative index | `OWNER_CONTRACT` · `TARGET_FORMULA` | canonical crop identity | n-specific maturity applies | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.CV@v1` | `MEMD-M15; MEMD-M16` | sample SD / mean, separately for raw yield and annual relative indices | fraction | `REFERENCE_FORMULA` · `TARGET_FORMULA` | n≥2 and nonzero mean | otherwise unresolved | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.HINGES@v1` | `MEMD-M18` | Tukey-hinge style; odd overall median included in both halves; n≥5 | relative index | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | valid annual indices | n<5 → tail descriptor unresolved | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.OBSERVED_EXTREMES@v1` | `MEMD-M17` | minimum and maximum valid annual relative indices, each carrying year, crop, observation ID, data-quality status and event context; names = OBSERVED_MIN_INDEX / OBSERVED_MAX_INDEX, never floor/ceiling | relative index + provenance | `OWNER_CONTRACT` · `TARGET_RULE` | valid annual relative indices only | no valid indices → UNKNOWN; event/data-quality issue remains visible and no biological bound is inferred | `DESCRIPTOR_ONLY__NO_CAUSAL_CLAIM__NO_PREDICTION` |
| `PARAM.MEMD.ANCHOR_LOW@v1` | `MEMD-M19` | 0.727 | relative index | `OWNER_LOCAL_EMPIRICAL` · `PROVISIONAL_LOCAL` | exact reference/method version | interval crossing anchor prevents strong position claim | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.ANCHOR_HIGH@v1` | `MEMD-M19` | 1.070 | relative index | `OWNER_LOCAL_EMPIRICAL` · `PROVISIONAL_LOCAL` | exact reference/method version | interval crossing anchor prevents strong position claim | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.GROUP_BOUNDARIES@v1` | `MEMD-M20` | 0.20 / 0.40 / 0.60 / 0.80 with p=(midrank−0.5)/N; ties use midrank | plot position | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | reference population N≥5 | N<5 → rank may show; five-group unresolved | `ORDINAL_DISPLAY_ONLY` |
| `PARAM.MEMD.BOOTSTRAP_REPLICATES@v1` | `MEMD-M21` | 5000 | replicates | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | joint calendar-year cluster bootstrap | method/version/reference set must be fixed | `UNCERTAINTY_ONLY` |
| `PARAM.MEMD.BOOTSTRAP_INTERVAL@v1` | `MEMD-M21` | two-sided 90% percentile interval | % | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | same bootstrap method | missing/insufficient history → interval unresolved | `UNCERTAINTY_ONLY` |
| `PARAM.MEMD.BOOTSTRAP_SEED@v1` | `MEMD-M21` | deterministic hash(method_version + reference_set_version) | seed rule | `OWNER_CONTRACT` · `TARGET_RULE` | all bootstrap runs | missing version → no reproducible interval | `GOVERNANCE_ONLY` |
| `PARAM.MEMD.REFERENCE_SEPARATION@v1` | `MEMD-M22` | lower bound>1 ABOVE; upper bound<1 BELOW; interval includes1 WITHIN_REFERENCE_BAND | relative index interval | `OWNER_CONTRACT` · `TARGET_RULE` | valid bootstrap interval | interval unknown → REFERENCE_SEPARATION_UNKNOWN | `DESCRIPTOR_ONLY` |
| `PARAM.MEMD.SEPARATION_SPANS@v1` | `MEMD-M23; MEMD-M24` | rank_span_fraction=(p95−p05)/(N−1); ≤0.10 VERY_HIGH, ≤0.20 HIGH, ≤0.35 MODERATE, ≤0.50 LOW, >0.50 VERY_LOW | fraction | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | valid bootstrap rank interval, N>1 | unknown interval → separation UNKNOWN | `UNCERTAINTY_ONLY` |
| `PARAM.MEMD.HISTORY_SUPPORTED_N@v1` | `MEMD-M25` | n=0 UNRESOLVED; 1 OBSERVED_ONLY; 2–4 PROVISIONAL; ≥5 SUPPORTED_DESCRIPTOR (canonical support threshold = 5) | valid seasons | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | general multi-season history only | n remains explicit; no promotion above observed support | `MATURITY_ONLY` |
| `PARAM.MEMD.CROP_SUPPORT_LADDER@v1` | `MEMD-M25` | n=0 UNRESOLVED; 1 SINGLE_OBSERVATION; 2 EXPLORATORY; 3–4 PROVISIONAL; ≥5 SUPPORTED_DESCRIPTOR | valid seasons for canonical crop | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | crop-specific performance only | n remains explicit; sparse crop history cannot inherit general-history maturity | `MATURITY_ONLY` |
| `PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1` | `MEMD-M15; MEMD-M16; MEMD-M25` | n=0–1 UNRESOLVED; 2 EXPLORATORY_TWO_POINT; 3–4 PROVISIONAL; ≥5 SUPPORTED_DESCRIPTOR | valid observations | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | CV_RAW and CV_INDEX separately | n remains explicit; two-point spread is not stable variability evidence | `MATURITY_ONLY` |
| `PARAM.MEMD.STRESS_CLASS_SUPPORT@v1` | `MEMD-M25; MEMD-M27` | <2 valid years/class UNRESOLVED; 2/class EXPLORATORY; 3/class PROVISIONAL; ≥4/class SUPPORTED_DESCRIPTOR | valid years per historical stress class | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | only after a validated, versioned historical stress classifier exists | classifier absent/invalid or support below floor → HISTORICAL_STRESS_RESPONSE UNRESOLVED | `MATURITY_ONLY__CLASSIFIER_STILL_HOLD` |
| `PARAM.MEMD.GROUP_MIN_REFERENCE_N@v1` | `MEMD-M20; MEMD-M25` | 5 | eligible fields in exact reference population | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | five-group ordinal display only | N<5 → rank may display, five-group assignment unresolved | `ORDINAL_DISPLAY_MATURITY_ONLY` |
| `PARAM.MEMD.PEER_SUPPORTED_N@v1` | `MEMD-M07` | n=1 SELF_ONLY_HOLD; 2–3 VERY_WEAK; 4 PROVISIONAL; ≥5 SUPPORTED | eligible peers | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | annual peer set | weak peer support lowers reference confidence | `MATURITY_ONLY` |
| `PARAM.MEMD.HINGE_MIN_N@v1` | `MEMD-M18` | 5 | valid annual indices | `OWNER_CONTRACT` · `PROVISIONAL_LOCAL` | tail descriptor | n<5 → unresolved | `MATURITY_ONLY` |
| `PARAM.MEMD.HISTORICAL_STRESS_CLASSIFIER@v1` | `MEMD-M27` | UNKNOWN; external validated year-context classifier required | classifier | `UNKNOWN` · `UNRESOLVED` | versioned weather zone/series/year context | until validated → HISTORICAL_STRESS_RESPONSE UNRESOLVED | `HOLD__NO_DRY_YEAR_DELTA` |
| `PARAM.MEMD.FIELD_RATING_FIREWALL@v1` | `MEMD-M26` | Field Rating is a separate source-native carrier: raw_value, rating_value, scale_min/max, method_id, author, source_ref, version, uncertainty. Current ГОСПОДАРСТВО-ПІЛОТ source values are 1.0–10.0 while legacy code labels a 20-point scale; no silent ×2, averaging or circular validation | source-native rating contract | `OWNER_CONTRACT` · `TARGET_RULE` | explicit Field Rating source and scale only; comparison to MEM_D allowed as external validation | scale/method/source conflict → preserve divergence/HOLD; never convert Yield Index into Rating to validate itself | `EVIDENCE_INTERFACE_ONLY__NO_AGGREGATION` |

## 16. `MEM_E_MANAGEMENT_RESPONSE`

**Source:** `FIELD_FACTOR_V1_SIGNAL_16_MEM_E_MANAGEMENT_RESPONSE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_E`  
**Registered methods:** `34`

### Canonical method chain

MEM_E asks a causal question and must name intervention, comparator, assignment, actual exposure, experimental unit, design, confounders, effect modifiers, outcome quality, effect estimate, uncertainty and materiality. Ordinary history is usually association/confounded evidence, not response.

### No universal sample threshold

There is no universal `MIN_N=5`. Required support depends on the design. A non-significant p-value is not proof of no response. `NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION` is legal only when the estimate is sufficiently precise relative to an explicit MAID. Current ГОСПОДАРСТВО-ПІЛОТ may legitimately remain `UNRESOLVED_CONFOUNDED` for 21/21 fields.

### Method census

| method_id | source meaning | registry role | disposition | parameter status | decision authority |
|---|---|---|---|---|---|
| `MRE-M01` | causal-question identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M02` | intervention identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M03` | comparator identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M04` | bundled intervention | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M05` | treatment assignment | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M06` | actual exposure/compliance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M07` | experimental-unit identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M08` | randomization | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M09` | blocking | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `NO_AGRONOMIC_VOTE` |
| `MRE-M10` | replication | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `NO_AGRONOMIC_VOTE` |
| `MRE-M11` | buffer/interference | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.BUFFER_INTERFERENCE@v1` | `NO_AGRONOMIC_VOTE` |
| `MRE-M12` | controlled strip trial | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M13` | paired-strip design | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M14` | split-field contrast | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M15` | repeated comparable context | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M16` | matched quasi-experiment | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M17` | difference-in-differences | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M18` | target-trial emulation | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M19` | confounder governance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MRE-M20` | effect-modifier governance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MRE-M21` | yield outcome quality | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.YIELD_QUALITY@v1` | `NO_AGRONOMIC_VOTE` |
| `MRE-M22` | stand outcome | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M23` | biological-control outcome | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M24` | soil-response outcome | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M25` | effect estimate | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `STATE_OR_DESCRIPTOR_ELIGIBLE` |
| `MRE-M26` | uncertainty | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M27` | agronomic materiality threshold | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.MAID@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M28` | no-material-response claim | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.MAID@v1; PARAM.MRE.NO_MATERIAL_RESPONSE@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M29` | response heterogeneity | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M30` | declared management response | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MRE.DECLARED_RESPONSE@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `DESCRIPTOR_OR_EVIDENCE` |
| `MRE-M31` | shared outcome lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MRE.SHARED_OUTCOME_LINEAGE@v1` | `NO_AGRONOMIC_VOTE` |
| `MRE-M32` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |
| `MRE-M33` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL | `NO_AGRONOMIC_VOTE` |
| `MRE-M34` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER | `NO_AGRONOMIC_VOTE` |

### Parameter records for this signal

| parameter_id | method(s) | value / rule | unit | authority · maturity | applicability | missing/conflict behavior | permission |
|---|---|---|---|---|---|---|---|
| `PARAM.MRE.DESIGN_SPECIFIC_N@v1` | `MRE-M09; MRE-M10; MRE-M12..MRE-M18` | NO UNIVERSAL MIN_N; support is design-specific | units/blocks/seasons | `OWNER_CONTRACT` · `TARGET_RULE` | declared causal design | insufficient design support → UNRESOLVED_CONFOUNDED | `CAUSAL_EVIDENCE_ONLY` |
| `PARAM.MRE.BUFFER_INTERFERENCE@v1` | `MRE-M11` | UNKNOWN and equipment/spatial-process-specific | m or geometry | `UNKNOWN` · `UNRESOLVED` | strip/split-field designs | no buffer/interference contract → causal claim weakened/HOLD | `CAUSAL_QC` |
| `PARAM.MRE.YIELD_QUALITY@v1` | `MRE-M21` | UNKNOWN; must bind source quality, basis, coverage and spatial support | quality gate | `UNKNOWN` · `UNRESOLVED` | yield response outcome | failed quality → no causal yield response | `CAUSAL_QC` |
| `PARAM.MRE.MAID@v1` | `MRE-M27; MRE-M28` | UNKNOWN and outcome/intervention-specific minimum agronomically important difference | outcome unit | `OWNER_OR_EVIDENCE_REQUIRED` · `UNRESOLVED` | named causal question/outcome | no MAID/precision → cannot claim no material response | `CAUSAL_INTERPRETATION` |
| `PARAM.MRE.CONTEXT_SIMILARITY@v1` | `MRE-M15; MRE-M16; MRE-M17; MRE-M18` | UNKNOWN versioned context-matching rule | rule | `UNKNOWN` · `UNRESOLVED` | repeated/quasi-experimental designs | unresolved matching → ASSOCIATION_ONLY/UNRESOLVED_CONFOUNDED | `CAUSAL_QC` |
| `PARAM.MRE.NO_MATERIAL_RESPONSE@v1` | `MRE-M28` | requires sufficiently precise estimate relative to MAID; p>0.05 alone is insufficient | claim gate | `OWNER_CONTRACT` · `TARGET_RULE` | valid causal estimate + uncertainty + MAID | otherwise do not emit no-response claim | `CAUSAL_EVIDENCE_ONLY` |
| `PARAM.MRE.DECLARED_RESPONSE@v1` | `MRE-M30` | expert declaration remains DECLARED, separate from measured causal response | evidence class | `OWNER_CONTRACT` · `TARGET_RULE` | named intervention/context/outcome | no silent promotion | `EVIDENCE_ONLY` |
| `PARAM.MRE.SHARED_OUTCOME_LINEAGE@v1` | `MRE-M31` | same outcome observations shared with MEM_D receive one lineage and one causal voice | lineage rule | `OWNER_CONTRACT` · `TARGET_RULE` | yield/stand/soil outcomes reused across signals | missing lineage → HOLD implementation acceptance | `NO_DOUBLE_COUNTING` |
| `PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` | `MRE-M25; MRE-M26; MRE-M27; MRE-M28; MRE-M30` | valid local randomized response matching current context may support STRONG/VERY_STRONG inside its named task; no universal Force follows from a positive estimate; declared or association-only evidence cannot hard-BLOCK; separate safety/legal/physical mechanism may BLOCK | evidence class / Force ceiling | `OWNER_CONTRACT` · `TARGET_RULE` | current intervention/candidate × context similarity × transferability × uncertainty/materiality | weak/confounded/mismatched evidence → ASSOCIATION_ONLY/UNKNOWN; no hard gate from MEM_E generic response state | `CONTEXTUAL_ONLY__CAUSAL_EVIDENCE_SCOPED` |

---

# 6. UNRESOLVED LOAD-BEARING PARAMETER REGISTER

Every row below is an implementation stop for the affected output. It is not permission to choose a plausible value.

| parameter_id | signal | method(s) | unresolved item | runtime consequence |
|---|---|---|---|---|
| `PARAM.COREB.SR_COEFFICIENT_SET@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M02` | SOURCE_EQUATION_SET_REQUIRED; source package carries formula family θ1500=f(sand,clay,OM), θ33=f(...), not coefficients | no exact bound coefficient set → CB-M02 not production-authorized |
| `PARAM.COREB.SEPARATION_CONFIDENCE@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M06` | UNKNOWN — must incorporate method uncertainty, within-field uncertainty, boundary distance, overlap and reference-set stability | until defined, rank may display but separation confidence = UNKNOWN |
| `PARAM.COREB.CEC_PROXY_MAPPING@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M08` | UNKNOWN; CEC may support/contradict substrate interpretation but is not PAW | CEC alone → no WATER_HOLDING_HIGH/LOW truth |
| `PARAM.COREB.INFILTRATION_PROXY_LOGIC@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M09` | UNKNOWN versioned rule over texture + structure/crusting + compaction + slope/flow + recurrent ponding/runoff + satellite evidence | missing carriers → ENTRY_UNKNOWN |
| `PARAM.COREB.WETNESS_RECURRENCE_MIN_EVIDENCE@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M10` | UNKNOWN | insufficient coverage → WETNESS_UNKNOWN |
| `PARAM.COREB.SATELLITE_STABILITY_MIN_YEARS@v1` | `CORE_B_WATER_BEHAVIOUR` | `CB-M11` | UNKNOWN | single-date/unstable evidence → SAT_WATER_RESPONSE_UNKNOWN |
| `PARAM.PH.TREND_THRESHOLD@v1` | `CORE_C_PH` | `PH-M04` | UNKNOWN; must respect method precision/repeatability | no threshold → delta may display, trend state remains UNKNOWN |
| `PARAM.PH.CROP_ENVELOPE@v1` | `CORE_C_PH` | `PH-M06; PH-M07` | UNKNOWN by crop/candidate/mechanism | missing → HOLD/UNKNOWN, no universal crop pH score |
| `PARAM.PH.CARBONATE_GATE@v1` | `CORE_C_PH` | `PH-M08; PH-M12` | UNKNOWN; requires carbonate evidence/method | missing carbonate evidence → no carbonate diagnosis |
| `PARAM.PH.EXCHANGEABLE_AL_GATE@v1` | `CORE_C_PH` | `PH-M06; PH-M11` | UNKNOWN; requires exchangeable Al method/evidence | missing Al → UNKNOWN_ACTIVATION |
| `PARAM.PH.SUBSTANCE_PERSISTENCE_RULE@v1` | `CORE_C_PH` | `PH-M10` | UNKNOWN and substance-specific | no universal pH→DT50 multiplier |
| `PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` | `CORE_C_PH` | `PH-M06; PH-M07; PH-M11; PH-M12` | UNKNOWN; provisional pH alone cannot hard gate | until met → no hard gate |
| `PARAM.PH.MICRONUTRIENT_INTERACTION@v1` | `CORE_C_PH` | `PH-M09` | UNKNOWN; nutrient × crop × analytical method × pH/carbonate-specific mapping | missing binding → no pH-alone deficiency/lockout claim; HOLD/UNKNOWN |
| `PARAM.BS.CATION_SUM_TOLERANCE@v1` | `CORE_C_BASE_SATURATION` | `BS-M05` | UNKNOWN | no tolerance → expose raw sum and QC UNKNOWN |
| `PARAM.BS.RELATIVE_GROUP_BOUNDARIES@v1` | `CORE_C_BASE_SATURATION` | `BS-M13` | UNKNOWN unless common five-group method is explicitly bound | incomparable sources → no group |
| `PARAM.BS.CARBONATE_SALT_INTERFERENCE@v1` | `CORE_C_BASE_SATURATION` | `BS-M07` | method-specific; no universal threshold carried in source package | interference unknown → HOLD relevant derivation |
| `PARAM.BS.SODIUM_STRUCTURE_MAPPING@v1` | `CORE_C_BASE_SATURATION` | `BS-M09` | general ESP prior is defined by PARAM.BS.ESP_THRESHOLDS@v1; crop/soil/structure-specific adjustment and any hard-gate rule remain UNKNOWN | no valid ESP or no contextual binding → UNKNOWN; no Na% shortcut and no hard gate from general prior alone |
| `PARAM.BS.CEC_RETENTION_MAPPING@v1` | `CORE_C_BASE_SATURATION` | `BS-M10` | UNKNOWN; CEC is context, not nutrient sufficiency or PAW | no independent double vote with CORE_B |
| `PARAM.BS.K_MG_INTERACTION@v1` | `CORE_C_BASE_SATURATION` | `BS-M11` | UNKNOWN; mechanism requires direct method-valid K/Mg evidence plus compatible exchange-complex context; no universal ratio target | base shares or Ca:Mg ratio alone → no nutrient Force; HOLD/UNKNOWN |
| `PARAM.BS.ACIDITY_EXCHANGE_COMPLEX@v1` | `CORE_C_BASE_SATURATION` | `BS-M12` | UNKNOWN; requires method-valid CEC/ECEC, exchangeable H/Al, pH and crop/root context | pH or source-reported base share alone → no activation/hard gate |
| `PARAM.OM.SOC_SOM_CONVERSION@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M05` | UNKNOWN unless method/calibration-specific factor is supplied | no factor → preserve original analyte; do not convert |
| `PARAM.OM.SEPARATION_CONFIDENCE@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M08` | UNKNOWN method-specific separation algorithm | until defined → confidence UNKNOWN |
| `PARAM.OM.TREND_EVIDENCE@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M10` | minimum ≥3 comparable observations; same analyte/method/calibration/depth/spatial scope; time span sufficient; change must exceed method + sampling repeatability | <3 or unresolved time-span/repeatability evidence → pair delta only; trend UNKNOWN |
| `PARAM.OM.MINERALIZATION_MAPPING@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M14` | UNKNOWN; requires climate, soil, management and calibration | OM alone cannot create mineralization credit |
| `PARAM.OM.PESTICIDE_MAPPING@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M15` | UNKNOWN and active-ingredient-specific | no generic OM pesticide rule |
| `PARAM.OM.STRUCTURE_MAPPING@v1` | `CORE_C_ORGANIC_MATTER` | `OM-M13` | UNKNOWN; requires OM/SOC plus texture, BD/porosity or aggregation/root evidence and management context | OM level alone → no structure capacity/Force |
| `PARAM.NUT.S_LOW@v1` | `CORE_C_NUTRIENT_SUPPLY` | `NUT-S01; NUT-S03` | UNKNOWN; no universal crop-neutral cutoff activated | otherwise S_UNKNOWN_BY_METHOD |
| `PARAM.NUT.S_FRESHNESS@v1` | `CORE_C_NUTRIENT_SUPPLY` | `NUT-S02; NUT-FRESH01` | UNKNOWN analyte/method-specific expiry | missing/expired → freshness UNKNOWN/HOLD |
| `PARAM.NUT.B_HOT_WATER_LOW@v1` | `CORE_C_NUTRIENT_SUPPLY` | `NUT-B01` | UNKNOWN crop-neutral v1 cutoff | raw evidence only |
| `PARAM.NUT.ZN_CROP_RESPONSE@v1` | `CORE_C_NUTRIENT_SUPPLY` | `NUT-ZN02` | beyond PARAM.NUT.ZN_FORCE_PRIOR@v1, exact crop/phase/region-specific response calibration remains UNKNOWN | missing binding → retain reference prior at its stated authority or UNKNOWN; no crop-specific rate/response claim |
| `PARAM.NUT.MICRO_CROP_APPLICABILITY@v1` | `CORE_C_NUTRIENT_SUPPLY` | `NUT-MICRO01` | UNKNOWN separately for each micronutrient × analytical method × crop/phase × soil context | missing binding → raw evidence/UNKNOWN; no generic micro deficiency state |
| `PARAM.SA.ANALYTE_FRESHNESS@v1` | `CORE_C_SOIL_ANALYSIS` | `SA-M14` | delegated to analyte/method-specific parameter; no global package age | unknown → FRESHNESS_UNKNOWN |
| `PARAM.REL.CURVATURE_ALGORITHM@v1` | `CORE_D_RELIEF` | `REL-M13` | UNKNOWN exact algorithm/scale | no binding → curvature UNKNOWN |
| `PARAM.REL.TWI_ALGORITHM@v1` | `CORE_D_RELIEF` | `REL-M15` | TWI = ln(a / tan(beta)); exact flow-routing, conditioning, slope handling and resolution binding remains required | no complete binding → TWI proxy unavailable |
| `PARAM.REL.DEPRESSION_CANDIDATE@v1` | `CORE_D_RELIEF` | `REL-M16` | UNKNOWN depth/area/connectivity thresholds | no thresholds → depression candidate UNKNOWN |
| `PARAM.REL.SEPARATION_CONFIDENCE@v1` | `CORE_D_RELIEF` | `REL-M19` | UNKNOWN | until defined → separation UNKNOWN |
| `PARAM.REL.PREMIUM_CONCORDANCE@v1` | `CORE_D_RELIEF` | `REL-M21` | UNKNOWN acceptance tolerance between Standard and Premium terrain products | no tolerance → no promotion |
| `PARAM.OPE.RECURRENCE_EVIDENCE@v1` | `CORE_E_OPERABILITY` | `OPE-M10` | UNKNOWN and operation-specific; no universal event count | insufficient coverage → UNKNOWN |
| `PARAM.OPE.WET_TRAFFICABILITY_PATTERN@v1` | `CORE_E_OPERABILITY` | `OPE-M12` | UNKNOWN recurrence/coverage mapping | current wetness alone belongs Layer 2 |
| `PARAM.OPE.POST_RAIN_ENTRY_LAG@v1` | `CORE_E_OPERABILITY` | `OPE-M15` | raw lag may be stored; no universal category boundaries | no comparable events → UNKNOWN |
| `PARAM.OPE.TERRAIN_CANDIDATE_MAPPING@v1` | `CORE_E_OPERABILITY` | `OPE-M17` | UNKNOWN; terrain proxy is candidate evidence only | proxy alone cannot hard block |
| `PARAM.OPE.RELATIVE_GROUP_BOUNDARIES@v1` | `CORE_E_OPERABILITY` | `OPE-M20` | UNKNOWN unless operation-specific common metric/cohort bound | otherwise no group |
| `PARAM.OPE.FORCE_MAPPING@v1` | `CORE_E_OPERABILITY` | `OPE-M23` | UNKNOWN and operation-specific | no mapping → no Force |
| `PARAM.OPE.REVIEW_EXPIRY@v1` | `CORE_E_OPERABILITY` | `OPE-M24` | UNKNOWN by evidence type | expired evidence → review/UNKNOWN; raw record retained |
| `PARAM.OPE.MACHINERY_CONTEXT@v1` | `CORE_E_OPERABILITY` | `OPE-M18` | UNKNOWN operation-specific binding over equipment width, turning radius, axle/load/traction and access/headland geometry | without machinery context → persistent descriptors only; no DIFFICULT_FIELD verdict |
| `PARAM.DIS.WITHIN_SEASON_SUMMARY@v1` | `MEM_B_DISEASE` | `DIS-M13` | UNKNOWN carrier-specific summary; incidence, severity and source-native ordinal remain separate | no method → retain events only |
| `PARAM.DIS.RECENCY_DECAY@v1` | `MEM_B_DISEASE` | `DIS-M19` | NONE universal in v1 | no decay → preserve event dates |
| `PARAM.PST.TRAP_EXPOSURE_NORMALIZATION@v1` | `MEM_B_PEST` | `PST-M16` | UNKNOWN by trap/lure/method | no normalization → raw trap count only |
| `PARAM.PST.ECONOMIC_THRESHOLD@v1` | `MEM_B_PEST` | `PST-M29` | external versioned threshold identity: pest, crop, phase, life stage, sampling method/unit, conditions, value, authority, region, version | method mismatch/missing threshold → HOLD/UNKNOWN |
| `PARAM.PST.MIGRATORY_PRESSURE_MAPPING@v1` | `MEM_B_PEST` | `PST-M25` | UNKNOWN pest × region × migration source × crop phase × current weather mapping; migration signal remains proxy context | missing/weak binding → no persistent infestation or hard gate |
| `PARAM.WED.COHORT_DERIVATION@v1` | `MEM_B_WEED` | `WED-M08` | UNKNOWN timing/window rule; requires dated observations | no timing evidence → no cohort claim |
| `PARAM.WED.SEEDBANK_PROXY@v1` | `MEM_B_WEED` | `WED-M19` | UNKNOWN model and calibration; emerged plants cannot be directly converted to seedbank | no model → SEEDBANK_UNKNOWN |
| `PARAM.MEMC.AI_CARRYOVER_MODEL@v1` | `MEM_C_HERBICIDE_MOA_LEGACY` | `MEMC-M20` | UNKNOWN and AI/source/jurisdiction-specific | no binding → no carryover verdict |
| `PARAM.MEMC.GROUP_FALLBACK@v1` | `MEM_C_HERBICIDE_MOA_LEGACY` | `MEMC-M21` | UNKNOWN; permitted only by explicit governed fallback and weaker authority | otherwise HOLD |
| `PARAM.MEMC.PLANT_BACK@v1` | `MEM_C_HERBICIDE_MOA_LEGACY` | `MEMC-M23` | source-native AI/product/crop/jurisdiction-specific interval; no universal number | missing exact source/date → HOLD |
| `PARAM.MEMC.CANDIDATE_SENSITIVITY_BINDING@v1` | `MEM_C_HERBICIDE_MOA_LEGACY` | `MEMC-M24` | UNKNOWN explicit candidate crop/variety/hybrid × active ingredient/MoA × source-rule binding | missing binding → candidate sensitivity HOLD; no group/brand fallback |
| `PARAM.MEMC.CARRYOVER_EXPIRY@v1` | `MEM_C_HERBICIDE_MOA_LEGACY` | `MEMC-M25` | UNKNOWN active-ingredient-specific expiry/plant-back rule using exact date, rate, soil, weather/conditions, candidate and source version | missing exact date/rate/context → carryover HOLD; selection-history memory may remain usable |
| `PARAM.MEMD.HISTORICAL_STRESS_CLASSIFIER@v1` | `MEM_D_YIELD_PERFORMANCE` | `MEMD-M27` | UNKNOWN; external validated year-context classifier required | until validated → HISTORICAL_STRESS_RESPONSE UNRESOLVED |
| `PARAM.MRE.BUFFER_INTERFERENCE@v1` | `MEM_E_MANAGEMENT_RESPONSE` | `MRE-M11` | UNKNOWN and equipment/spatial-process-specific | no buffer/interference contract → causal claim weakened/HOLD |
| `PARAM.MRE.YIELD_QUALITY@v1` | `MEM_E_MANAGEMENT_RESPONSE` | `MRE-M21` | UNKNOWN; must bind source quality, basis, coverage and spatial support | failed quality → no causal yield response |
| `PARAM.MRE.MAID@v1` | `MEM_E_MANAGEMENT_RESPONSE` | `MRE-M27; MRE-M28` | UNKNOWN and outcome/intervention-specific minimum agronomically important difference | no MAID/precision → cannot claim no material response |
| `PARAM.MRE.CONTEXT_SIMILARITY@v1` | `MEM_E_MANAGEMENT_RESPONSE` | `MRE-M15; MRE-M16; MRE-M17; MRE-M18` | UNKNOWN versioned context-matching rule | unresolved matching → ASSOCIATION_ONLY/UNRESOLVED_CONFOUNDED |

Cross-system consequence: a signal may remain partially usable while one facet is held. Do not collapse facet-specific `UNKNOWN` into a whole-signal zero, medium or safe state.

---

# 7. RETIRED / FORBIDDEN PARAMETER REGISTER

| signal | status | legacy or tempting rule | reason | allowed residual use |
|---|---|---|---|---|
| `CORE_A_TEXTURE` | `RETIRE` | `clay≥40% → HEAVY; sand≥60% → LIGHT; else MEDIUM` | Incomplete classifier; cannot stand in for USDA triangle. | historical audit comparator only |
| `CORE_A_TEXTURE` | `RETIRE` | `flat BD ideal≤1.4 / restriction>1.75 for all textures` | Contradicts texture-specific screening anchors. | historical audit comparator only |
| `CORE_B_WATER_BEHAVIOUR` | `FORBID` | `universal 1% OM→X mm or rain-free days` | Not supported as universal field truth. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_B_WATER_BEHAVIOUR` | `FORBID` | `CEC≥25 → water high; 14/21/28 dry-spell constants; 0–30→1m` | Proxy laundering / unsupported extrapolation. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_PH` | `RETIRE` | `5.5 / 6.5 / 7.3 / 8.0 collapsed pH(H₂O) bands with generic CAPACITY/LIMITATION` | Replaced by method-aware descriptive reaction classes; contextual effect is crop/mechanism-specific. | historical audit comparator only |
| `CORE_C_PH` | `FORBID` | `pH_KCl + fixed constant → pH_H2O` | Methods remain separate. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_PH` | `FORBID` | `lime rate, P fixation score, crop score or DT50 multiplier from pH alone` | Context/mechanism/evidence missing. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_BASE_SATURATION` | `RETIRE` | `Ca≥85%, Mg<8%, Na>5% as universal decision cutoffs` | No universal authority; denominator/method problems. | historical audit comparator only |
| `CORE_C_BASE_SATURATION` | `FORBID` | `ideal BCSR Ca 65–75 / Mg 10–20 / K 2–5` | Not a v1 agronomic target. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_ORGANIC_MATTER` | `RETIRE` | `OM<2 limitation; 2–3 medium; 3–4 good; ≥4 capacity` | Method/soil applicability insufficient. | historical audit comparator only |
| `CORE_C_ORGANIC_MATTER` | `FORBID` | `global SOC×1.724 or ×2.0 conversion` | Requires method-specific calibration. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_NUTRIENT_SUPPLY` | `FORBID` | `aggregate nutrient score; NOT_LOW→SUPPORTS` | Independent facets; neutral NOT_LOW semantics. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_C_SOIL_ANALYSIS` | `FORBID` | `soil_analysis_score / method_score / weighted completeness` | Would hide local critical defects. | none; source assertion may be preserved as evidence only where relevant |
| `CORE_D_RELIEF` | `RETIRE` | `slope upper bound >3% as universal agronomic rule` | Historical marker only. | historical audit comparator only |
| `CORE_E_OPERABILITY` | `FORBID` | `DIFFICULT_FIELD / whole-field operability tier / universal slope>5%` | Operation and machinery context required. | none; source assertion may be preserved as evidence only where relevant |
| `MEM_A_ROTATION_PATTERN` | `FORBID` | `DIVERSE→SUPPORTS; NARROW→CONSTRAINS; family share>50% limitation` | Fact-only memory. | none; source assertion may be preserved as evidence only where relevant |
| `MEM_B_DISEASE` | `RETIRE` | `meanStar≥3 AND positive season share≥40%` | Legacy generic bio threshold. | historical audit comparator only |
| `MEM_B_PEST` | `RETIRE` | `meanStar≥3 AND share≥40%` | Method/life-stage/host denominator ignored. | historical audit comparator only |
| `MEM_B_WEED` | `RETIRE` | `meanStar≥3 AND share≥40%` | Carrier/coverage/seedbank semantics ignored. | historical audit comparator only |
| `MEM_C_HERBICIDE_MOA_LEGACY` | `FORBID` | `repeated MoA exposure = resistance or treatment failure` | Different causal worlds. | none; source assertion may be preserved as evidence only where relevant |
| `MEM_C_HERBICIDE_MOA_LEGACY` | `FORBID` | `automatic cross-resistance or group-level hard carryover block` | Requires explicit evidence/binding. | none; source assertion may be preserved as evidence only where relevant |
| `MEM_D_YIELD_PERFORMANCE` | `FORBID` | `universal Field performance score or future yield prediction` | Historical multi-facet evidence only. | none; source assertion may be preserved as evidence only where relevant |
| `MEM_D_YIELD_PERFORMANCE` | `RETIRE` | `0.727 / 1.070 anchor position → CAPACITY/LIMITATION or generic SUPPORTS/CONSTRAINS` | Anchors remain neutral, local, versioned position markers; contextual interpretation is separate. | historical audit comparator only |
| `MEM_D_YIELD_PERFORMANCE` | `RETIRE` | `generic MIN_OBS=2 / crop-years=3 / dry-vs-normal=2 as universal support maturity` | Replaced by separate general, crop-specific, variability and stress-class support ladders; stress classifier remains HOLD. | historical audit comparator only |
| `MEM_D_YIELD_PERFORMANCE` | `RETIRE` | `INDEX_FLOOR/CEILING as biological bounds; generic stability score` | Rename to observed min/max; preserve CV_RAW and CV_INDEX. | historical audit comparator only |
| `MEM_E_MANAGEMENT_RESPONSE` | `FORBID` | `ordinary annual correlation → causal response; p>0.05 → no response` | Comparator/design/precision required. | none; source assertion may be preserved as evidence only where relevant |

---

# 8. CROSS-SIGNAL METHOD GOVERNANCE

## 8.1 One method output may have several consumers, but one factual carrier

- CEC fact is owned once in `CORE_C_BASE_SATURATION`; `CORE_B` references it as a proxy, not a second CEC fact.
- Texture/OM/CEC consumed by a PTF remain one substrate lineage; model output and its inputs do not become independent votes.
- Calendar crop facts feed counts, repeats, family and return-interval descriptors without becoming four independent causal voices.
- Product, active ingredient and HRAC are an identity hierarchy; counting each as an independent exposure is forbidden.
- MEM_D outcome observations reused by MEM_E retain one shared outcome lineage; causal response adds interpretation, not a second yield fact.

The full cross-signal arbitration and lineage registry is still a separate deliverable. This section only prevents method design from making double-counting inevitable.

## 8.2 Parameter lifecycle

```text
REFERENCE / SOURCE / OWNER proposal
→ parameter record
→ applicability and falsifier
→ validation / golden cases
→ human approval
→ immutable version + effective date
→ runtime binding
→ later supersession, never silent overwrite
```

Local calibration may alter state→context mapping only through a new version. It never rewrites raw observations or retroactively changes historical snapshots.

## 8.3 Missing and conflict behavior

| condition | required behavior | forbidden behavior |
|---|---|---|
| method unknown | preserve raw; emit method-specific UNKNOWN/HOLD | apply a default method |
| parameter unresolved | output unresolved facet or interface | choose a plausible threshold |
| source conflict | preserve alternatives and conflict state | average or pick newest silently |
| out-of-domain model | reject canonical model output; retain evidence/sensitivity separately | cap input and call result truth |
| insufficient coverage | no negative evidence | interpret no row/zero as absence |
| incomparable cohort | no relative group | rank mixed methods/carriers together |
| proxy only | proxy state with provenance and no hard gate by default | label measured/certain |
| contextual method missing context | HOLD/UNKNOWN in Layer 2 | turn persistent descriptor into generic Force |

---

# 9. LIVE RUNTIME DELTA

Live audit baseline:

```text
package receipt main     21b17eb16c0c11a580381f82ad670fce75f7507e
current verified main    a10a8311e6cea94c83819b58740636e2b2174e6c
compare status           current main ahead by 7 commits
changed since receipt    STATE.md; docs/CURRENT_EXECUTION.md; docs/data-foundation/EFFICACY_PHYSICAL_SCHEMA_DESIGN_V0_2026-08-25.md; supabase/migrations/157_efficacy_physical_schema.sql; supabase/migrations/MIGRATION_MANIFEST.json
Field Factor code change NONE in that range
```

Target-vs-live summary:

| area | live/legacy behavior | target registry disposition |
|---|---|---|
| signal keys | 15; `CORE_E_OPERABILITY` absent | 16; add `CORE_E_OPERABILITY` only during bounded implementation |
| persistent state model | often one state per top-level signal | preserve compound facets |
| CORE_A | simplified texture + flat BD screen | deterministic USDA + texture/layer-specific anchors + explicit UNKNOWN |
| CORE_B | one active carrier can collapse water behavior | parallel measured/modelled/proxy facets; domain guard; no current weather |
| pH / OM / base saturation | old GOOD/BAD or universal thresholds | method-aware descriptors; contextual mechanisms later |
| nutrients | incomplete method/depth semantics | LOW / NOT_LOW / UNKNOWN by method; neutral NOT_LOW |
| MEM_A | narrow/diverse-style interpretation | fact-only sequence descriptors |
| MEM_B | generic source-star / 40% threshold | disease/pest/weed-specific epistemic methods |
| MEM_C | simple repeated HRAC state | explicit AI/MoA identity, 3-season provisional marker, separate carryover/resistance |
| MEM_D | legacy minimum n and collapsed general state | exact multi-facet target formulas and uncertainty; stress classifier held |
| MEM_E | ordinary history unresolved | retain unresolved unless causal carrier exists; no retrospective correlation mining |

This registry records delta; it does not authorize code changes.

---

# 10. VALIDATION / ACCEPTANCE CONTRACT

## 10.1 Mechanical checks

PASS requires:

1. all `371` registered method IDs unique;
2. all source-declared IDs from 16 contracts present;
3. all assembly IDs mapped to an already accepted transformation;
4. all parameter IDs unique;
5. every numeric threshold/formula in this registry has authority, maturity, applicability and failure behavior;
6. every unresolved load-bearing slot says `UNKNOWN/HOLD`;
7. no retired/forbidden rule appears as target-active;
8. contextual-only mappings cannot emit persistent Force;
9. no aggregate Field Factor score or cross-signal numeric weighting;
10. no Signal 17.

## 10.2 Required golden-case families

- boundary controls immediately below/at/above every active cutoff;
- invalid method/depth/unit/source-assignment controls;
- out-of-domain model controls with positive in-domain control;
- conflict controls proving alternatives survive;
- missing-data controls proving UNKNOWN does not become safe;
- mixed-method cohort controls proving no false rank;
- model/proxy controls proving no measured label or hard gate;
- recurrence controls with unknown calendar/host/coverage years;
- MEM_C controls proving 3 seasons ≠ resistance and missing date holds carryover;
- MEM_D controls for ties, N<5, inclusive vs leave-one-out, bootstrap reproducibility and weak separation;
- MEM_E controls proving ordinary history stays confounded and p>0.05 does not become “no response”.

These are method-level acceptance obligations. The later Cross-Signal Golden Cases document will test interactions and shared lineages across signals.

---

# 11. EXIT GATE

```text
PASS only if:
1. 16/16 signals covered;
2. source method census complete;
3. unnamed load-bearing transformations receive stable IDs without semantic change;
4. every active number/formula has a parameter record;
5. every absent number has an explicit UNKNOWN/HOLD record;
6. measured / derived / modelled / proxy / declared remain distinct;
7. no method mixes persistent compass with contextual rheostat;
8. no hidden score, weighting or compensation;
9. no silent conflict resolution or identity merge;
10. one method output cannot create duplicate causal votes;
11. legacy constants are target-retired or forbidden;
12. runtime implementation remains unauthorized;
13. document is sufficient for the next Contextual Mechanism Registry without rereading chat.
```

Current assembly result:

```text
METHOD/PARAMETER REGISTRY CENSUS = PASS
OWNER ACCEPTANCE = PENDING
RUNTIME AUTHORIZATION = NO
NEXT = FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md
STOP AFTER OWNER REVIEW
```

---

# APPENDIX A. FULL REGISTERED METHOD INDEX

## A1. `CORE_A_TEXTURE`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `CORE_A_FRACTION_CLOSURE@v1` | particle-size fraction closure | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1` |
| `CORE_A_THIRD_FRACTION_DERIVATION@v1` | derived third particle-size fraction | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.THIRD_FRACTION_DERIVATION@v1` |
| `CORE_A_TEXTURE_CLASSIFIER@v1` | deterministic USDA texture-triangle classifier | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.COREA.USDA_CLASSIFIER_VERSION@v1` |
| `CORE_A_TEXTURE_CLASS_CONFLICT@v1` | source-native vs computed texture-class conflict | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `CORE_A_BD_BY_TEXTURE@v1` | texture-specific bulk-density anchors by measured layer | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1` |
| `CORE_A_TOTAL_POROSITY@v1` | total porosity with mineral-soil particle-density reference | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1` |
| `CORE_A_PENETRATION_COMPARABILITY@v1` | penetrometer comparability gate | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `CORE_A_ROOT_OBSERVATION_MAPPING@v1` | root-profile observation interpretation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `CORE_A_PHYSICAL_READINESS@v1` | physical-profile readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `CORE_A_SOURCE_CONFLICT@v1` | physical-source conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `CORE_A_BD_FORCE_MAPPING@v1` | seven-band contextual mechanical-root-restriction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.BD_FORCE_SEGMENTS@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` |
| `CORE_A_PENETRATION_MAPPING@v1` | contextual penetration-resistance mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.PENETRATION_ANCHORS@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` |
| `CORE_A_CRUSTING_MAPPING@v1` | contextual crusting-evidence mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREA.CRUSTING_EVIDENCE_LADDER@v1; PARAM.COREA.PROXY_FORCE_CEILING@v1` |

## A2. `CORE_B_WATER_BEHAVIOUR`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `CB-M01` | DIRECT_WATER_RETENTION | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.DIRECT_AWC_FORMULA@v1` |
| `CB-M02` | SAXTON_RAWLS_2006_PTF | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SR_COEFFICIENT_SET@v1` |
| `CB-M03` | S_R_DOMAIN_GUARD | `MODEL_PROXY` | `PROVISIONAL_MODEL_PROXY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.SR_DOMAIN_GUARD@v1` |
| `CB-M04` | PHYSICAL_PLAUSIBILITY_GUARD | `MODEL_PROXY` | `PROVISIONAL_MODEL_PROXY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.PTF_PHYSICAL_ORDERING@v1` |
| `CB-M05` | WATER_RELATIVE_POSITION_P20 | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.COREB.RELATIVE_GROUP_BOUNDARIES@v1; PARAM.COREB.COMPARISON_COHORT_RULE@v1` |
| `CB-M06` | SEPARATION_CONFIDENCE | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SEPARATION_CONFIDENCE@v1; PARAM.COREB.COMPARISON_COHORT_RULE@v1` |
| `CB-M07` | OM_WATER_BUFFER_MAPPING | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.OM_BUFFER_BANDS@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` |
| `CB-M08` | CEC_SUPPORT_PROXY | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.CEC_PROXY_MAPPING@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` |
| `CB-M09` | INFILTRATION_ENTRY_PROXY | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.INFILTRATION_PROXY_LOGIC@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` |
| `CB-M10` | WETNESS_RECURRENCE | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.WETNESS_RECURRENCE_MIN_EVIDENCE@v1` |
| `CB-M11` | SATELLITE_WATER_RESPONSE | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.COREB.SATELLITE_STABILITY_MIN_YEARS@v1; PARAM.COREB.PROXY_FORCE_CEILING@v1` |
| `CB-M12` | WATER_SOURCE_CONFLICT | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A3. `CORE_C_PH`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `PH-M01` | pH_H2O measurement method | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PH-M02` | pH_KCl measurement method | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PH-M03` | NRCS reaction-class mapping | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.PH.H2O_REACTION_CLASSES@v1` |
| `PH-M04` | comparable-history rule | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.HISTORY_COMPARABILITY@v1; PARAM.PH.TREND_THRESHOLD@v1` |
| `PH-M05` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PH-M06` | acidity contextual-force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PH.ACID_CONTEXT_PRIOR@v1; PARAM.PH.CROP_ENVELOPE@v1; PARAM.PH.EXCHANGEABLE_AL_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` |
| `PH-M07` | alkalinity contextual-force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PH.ALKALINE_CONTEXT_PRIOR@v1; PARAM.PH.CROP_ENVELOPE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` |
| `PH-M08` | P-availability pH interaction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.CARBONATE_GATE@v1` |
| `PH-M09` | micronutrient pH interaction mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.MICRONUTRIENT_INTERACTION@v1` |
| `PH-M10` | carryover pH-modifier interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.SUBSTANCE_PERSISTENCE_RULE@v1` |
| `PH-M11` | lime-need evidence prerequisites | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.EXCHANGEABLE_AL_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` |
| `PH-M12` | carbonate/sodicity follow-up prerequisites | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PH.CARBONATE_GATE@v1; PARAM.PH.HARD_GATE_EVIDENCE_FLOOR@v1` |

## A4. `CORE_C_BASE_SATURATION`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `BS-M01` | CEC measurement / method identity | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `BS-M02` | ECEC method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `BS-M03` | source-reported cation-share semantics | `DERIVATION_COMPARISON` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `BS-M04` | total-base-saturation calculation | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.BS.TOTAL_BASE_SATURATION_FORMULA@v1` |
| `BS-M05` | cation-sum QC | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CATION_SUM_TOLERANCE@v1` |
| `BS-M06` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `BS-M07` | carbonate/salt interference gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CARBONATE_SALT_INTERFERENCE@v1` |
| `BS-M08` | ESP/sodicity method contract | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.BS.ESP_THRESHOLDS@v1` |
| `BS-M09` | sodium→structure contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.ESP_THRESHOLDS@v1; PARAM.BS.SODIUM_STRUCTURE_MAPPING@v1` |
| `BS-M10` | CEC→cation-retention contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.CEC_RETENTION_MAPPING@v1` |
| `BS-M11` | K–Mg interaction mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.K_MG_INTERACTION@v1` |
| `BS-M12` | acidity exchange-complex mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.ACIDITY_EXCHANGE_COMPLEX@v1` |
| `BS-M13` | relative-group mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.BS.RELATIVE_GROUP_BOUNDARIES@v1` |

## A5. `CORE_C_ORGANIC_MATTER`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `OM-M01` | analyte identity / source-native semantics | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.OM.ANALYTE_IDENTITY@v1` |
| `OM-M02` | SOC dry-combustion method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OM-M03` | wet-oxidation method identity | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OM-M04` | LOI method identity | `GOVERNANCE_QC` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OM-M05` | SOC↔SOM conversion rule | `GOVERNANCE_QC` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.SOC_SOM_CONVERSION@v1` |
| `OM-M06` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OM-M07` | 5-group relative mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.OM.RELATIVE_GROUP_BOUNDARIES@v1` |
| `OM-M08` | separation-confidence method | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.SEPARATION_CONFIDENCE@v1` |
| `OM-M09` | pair-delta comparability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.PAIR_DELTA_COMPARABILITY@v1` |
| `OM-M10` | trend evidence contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.OM.TREND_EVIDENCE@v1` |
| `OM-M11` | OM-water contextual mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.WATER_MAPPING@v1` |
| `OM-M12` | OM×CEC shared-lineage rule | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OM-M13` | OM-structure mechanism | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.STRUCTURE_MAPPING@v1` |
| `OM-M14` | OM-mineralization interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.MINERALIZATION_MAPPING@v1` |
| `OM-M15` | OM-pesticide interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OM.PESTICIDE_MAPPING@v1` |
| `OM-M16` | model-domain gate (Saxton–Rawls etc.) | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A6. `CORE_C_NUTRIENT_SUPPLY`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `NUT-M01` | nutrient observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-M02` | method fingerprint schema | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-M03` | sampling-depth applicability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.DEPTH_TRANSFER@v1` |
| `NUT-M04` | source-conflict policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-P01` | Bray-1 applicability | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_BRAY_APPLICABILITY@v1` |
| `NUT-P02` | Bray low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_BRAY_LOW@v1; PARAM.NUT.P_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` |
| `NUT-P03` | Olsen applicability | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND |
| `NUT-P04` | Olsen low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.P_OLSEN_LOW@v1; PARAM.NUT.P_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` |
| `NUT-P05` | P method-selection rule | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `NUT-K01` | NH4Ac K method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-K02` | dry/moist handling | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-K03` | K low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.K_NH4AC_LOW@v1; PARAM.NUT.K_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` |
| `NUT-MG01` | NH4Ac Mg method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `NUT-MG02` | Mg low cutoff | `CLASSIFICATION_MAPPING` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.MG_NH4AC_LOW@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` |
| `NUT-S01` | sulfate-S method identity | `GOVERNANCE_QC` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_LOW@v1` |
| `NUT-S02` | S freshness | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_FRESHNESS@v1` |
| `NUT-S03` | S interpretability gate | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_LOW@v1` |
| `NUT-ZN01` | DTPA Zn method | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1; PARAM.NUT.ZN_FORCE_PRIOR@v1; PARAM.NUT.NOT_LOW_SEMANTICS@v1` |
| `NUT-ZN02` | Zn crop-specific response mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.ZN_FORCE_PRIOR@v1; PARAM.NUT.ZN_CROP_RESPONSE@v1` |
| `NUT-B01` | hot-water B method | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.B_HOT_WATER_LOW@v1` |
| `NUT-MICRO01` | generic micro crop-applicability rule | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.MICRO_CROP_APPLICABILITY@v1` |
| `NUT-FRESH01` | sample-age policy by analyte/method | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.S_FRESHNESS@v1` |
| `NUT-CAL01` | local calibration lifecycle | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.NUT.LOCAL_CALIBRATION_LIFECYCLE@v1` |

## A7. `CORE_C_SOIL_ANALYSIS`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `SA-M01` | soil observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `SA-M02` | sample identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M03` | subject/farm/field assignment semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M04` | source identity semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M05` | metadata provenance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M06` | method completeness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M07` | unit integrity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M08` | raw→typed schema parity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M09` | source-conflict construction | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M10` | conflict adjudication | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M11` | observation disposition | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M12` | package integrity status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M13` | per-consumer readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.SA.GATE_SAMPLE_IDENTITY@v1; PARAM.SA.GATE_FIELD_ASSIGNMENT@v1; PARAM.SA.GATE_METHOD_IDENTITY@v1; PARAM.SA.GATE_UNIT_INTEGRITY@v1; PARAM.SA.GATE_SCHEMA_PARITY@v1; PARAM.SA.GATE_SOURCE_CONFLICT@v1; PARAM.SA.GATE_CONSUMER_APPLICABILITY@v1` |
| `SA-M14` | analyte-specific freshness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.SA.ANALYTE_FRESHNESS@v1` |
| `SA-M15` | chain-of-custody status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `SA-M16` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `SA-M17` | canonical input snapshot | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `SA-M18` | source release / supersession | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A8. `CORE_D_RELIEF`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `REL-M01` | geometry authority | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `REL-M02` | elevation-source ladder | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` |
| `REL-M03` | CRS / vertical datum | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.METRIC_CRS@v1` |
| `REL-M04` | DEM resampling | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `REL-M05` | hydrological conditioning | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.DEM_CONDITIONING@v1` |
| `REL-M06` | flow-routing algorithm | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.FLOW_ROUTING@v1` |
| `REL-M07` | slope algorithm | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.SLOPE_ALGORITHM@v1; PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1` |
| `REL-M08` | aspect circular statistics | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.REL.ASPECT_SUMMARY@v1` |
| `REL-M09` | aspect flatness threshold | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.ASPECT_FLAT_THRESHOLD@v1; PARAM.REL.ASPECT_SUMMARY@v1` |
| `REL-M10` | robust elevation range | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.ROBUST_ELEVATION_RANGE@v1` |
| `REL-M11` | TPI local scale | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TPI_LOCAL_SCALE@v1` |
| `REL-M12` | TPI landscape scale | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TPI_LANDSCAPE_SCALE@v1` |
| `REL-M13` | curvature algorithm | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.CURVATURE_ALGORITHM@v1` |
| `REL-M14` | flow accumulation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `REL-M15` | TWI | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.TWI_ALGORITHM@v1` |
| `REL-M16` | depression candidate | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.DEPRESSION_CANDIDATE@v1` |
| `REL-M17` | terrain heterogeneity | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1` |
| `REL-M18` | five relative groups | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.REL.RELATIVE_GROUP_BOUNDARIES@v1` |
| `REL-M19` | separation confidence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.SEPARATION_CONFIDENCE@v1` |
| `REL-M20` | RTK/machine quality gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` |
| `REL-M21` | Standard→Premium concordance test | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.PREMIUM_CONCORDANCE@v1` |
| `REL-M22` | terrain mechanism readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1` |

## A9. `CORE_E_OPERABILITY`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `OPE-M01` | operation-class taxonomy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OPE-M02` | field-vs-farm cause taxonomy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OPE-M03` | access-point evidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OPE-M04` | entry usable-width measurement | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.ENTRY_USABLE_WIDTH@v1` |
| `OPE-M05` | geometry-constraint derivation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M06` | headland geometry | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.HEADLAND_GEOMETRY@v1` |
| `OPE-M07` | obstacle registry | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OPE-M08` | operation-event schema | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `OPE-M09` | operation coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M10` | recurrence evidence contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.RECURRENCE_EVIDENCE@v1` |
| `OPE-M11` | cause-attribution contract | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M12` | wet-trafficability pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.WET_TRAFFICABILITY_PATTERN@v1` |
| `OPE-M13` | impassability pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M14` | field-caused delay pattern | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M15` | post-rain entry lag | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.POST_RAIN_ENTRY_LAG@v1` |
| `OPE-M16` | declared fallback | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` |
| `OPE-M17` | terrain candidate mapping | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.TERRAIN_CANDIDATE_MAPPING@v1; PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` |
| `OPE-M18` | machinery-context interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.MACHINERY_CONTEXT@v1` |
| `OPE-M19` | current-wetness Layer-2 interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.CURRENT_WETNESS_INTERFACE@v1` |
| `OPE-M20` | relative-group mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.RELATIVE_GROUP_BOUNDARIES@v1` |
| `OPE-M21` | separation confidence | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M22` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `OPE-M23` | force mapping | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.FORCE_MAPPING@v1; PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1` |
| `OPE-M24` | lifecycle / review expiry | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.OPE.REVIEW_EXPIRY@v1` |

## A10. `MEM_A_ROTATION_PATTERN`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `ROT-M01` | calendar-slot construction | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M02` | crop-episode role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M03` | crop identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M04` | unknown-year semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M05` | predecessor semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M06` | botanical-family mapping | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M07` | host-group mapping | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M08` | crop counts/shares | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.KNOWN_SHARE@v1` |
| `ROT-M09` | family counts/shares | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.KNOWN_SHARE@v1` |
| `ROT-M10` | Shannon H crop | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.SHANNON@v1` |
| `ROT-M11` | effective crop number | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.EFFECTIVE_NUMBER@v1` |
| `ROT-M12` | Shannon H family | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.SHANNON@v1` |
| `ROT-M13` | effective family number | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.EFFECTIVE_NUMBER@v1` |
| `ROT-M14` | adjacent crop repeat | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.ADJACENT_REPEAT@v1` |
| `ROT-M15` | max crop run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND |
| `ROT-M16` | adjacent family repeat | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.ADJACENT_REPEAT@v1` |
| `ROT-M17` | max family run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND |
| `ROT-M18` | transition counts | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND |
| `ROT-M19` | crop return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` |
| `ROT-M20` | family return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` |
| `ROT-M21` | host-group return interval | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.RETURN_INTERVAL@v1` |
| `ROT-M22` | censoring / unknown intervals | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.ROT.RETURN_INTERVAL@v1` |
| `ROT-M23` | last-known occurrence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M24` | rolling window definitions | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.ROT.WINDOWS@v1` |
| `ROT-M25` | coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND |
| `ROT-M26` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `ROT-M27` | mechanism-readiness interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.ROT.NORMATIVE_THRESHOLDS@v1` |

## A11. `MEM_B_DISEASE`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `DIS-M01` | disease observation event identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M03` | raw-name ambiguity policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M04` | crop-context identity resolution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M05` | host relation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M06` | scouting event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M07` | negative-evidence coverage gate | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.NEGATIVE_EVIDENCE_GATE@v1` |
| `DIS-M08` | zero semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M09` | missing-record semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M10` | incidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M11` | severity | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M12` | source-native ordinal rating | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M13` | within-season event summary | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.WITHIN_SEASON_SUMMARY@v1` |
| `DIS-M14` | positive season | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M15` | recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.RECURRENCE@v1; PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` |
| `DIS-M16` | calendar denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.CALENDAR_POSITIVE_SHARE@v1` |
| `DIS-M17` | host-year denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.HOST_POSITIVE_SHARE@v1` |
| `DIS-M18` | covered-host denominator | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.DIS.COVERED_HOST_POSITIVE_SHARE@v1` |
| `DIS-M19` | recency | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.RECENCY_DECAY@v1` |
| `DIS-M20` | spatial scope | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M21` | diagnostic status | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M22` | lab pathogen detection | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M23` | modelled historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` |
| `DIS-M24` | proxy historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.DIS.EVIDENCE_FORCE_CEILINGS@v1` |
| `DIS-M25` | model/current-layer separation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M26` | shared lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M27` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `DIS-M28` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `DIS-M29` | data-gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A12. `MEM_B_PEST`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `PST-M01` | pest observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M03` | object-type validation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M04` | raw generic-name policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M05` | life-stage vocabulary | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M06` | stage provenance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M07` | scouting event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M08` | sampling-method identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M09` | sampling-unit identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M10` | sweep sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `PST-M11` | plant/stem/ear sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `PST-M12` | soil sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `PST-M13` | trap identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M14` | lure identity / expiry | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `PST-M15` | trap operability | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `PST-M16` | trap exposure normalization | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.TRAP_EXPOSURE_NORMALIZATION@v1` |
| `PST-M17` | trap-negative evidence | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.TRAP_NEGATIVE@v1` |
| `PST-M18` | injury observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M19` | injury attribution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.PST.INJURY_ATTRIBUTION@v1` |
| `PST-M20` | source-native star | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M21` | recurrence by direct observation | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PST.DIRECT_RECURRENCE@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M22` | trap recurrence | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M23` | injury recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE |
| `PST-M24` | host denominator | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE |
| `PST-M25` | migratory-pressure context | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.MIGRATORY_PRESSURE_MAPPING@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M26` | modelled historical pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M27` | regional proxy pressure | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M28` | beneficial observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.PST.BENEFICIAL_SUBTRACTION@v1` |
| `PST-M29` | economic-threshold interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.PST.ECONOMIC_THRESHOLD@v1; PARAM.PST.EVIDENCE_FORCE_CEILINGS@v1` |
| `PST-M30` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `PST-M31` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `PST-M32` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A13. `MEM_B_WEED`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `WED-M01` | weed observation event | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M02` | harmful-object canonical join | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M03` | raw-name alias/ambiguity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M04` | biological identity ↔ agronomic role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M05` | volunteer crop role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M06` | parasitic weed role | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M07` | growth-stage vocabulary | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M08` | emergence-cohort derivation | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.COHORT_DERIVATION@v1` |
| `WED-M09` | density sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M10` | cover estimation | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M11` | frequency sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M12` | patch mapping | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M13` | spatial patch comparison | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `WED-M14` | seed-set observation | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M15` | seed-return evidence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M16` | seedbank soil sampling | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M17` | seed extraction/count | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M18` | seedbank germination assay | `MEASUREMENT_OBSERVATION` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M19` | seedbank proxy/model | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.SEEDBANK_PROXY@v1; PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` |
| `WED-M20` | perennial-propagule evidence | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `WED-M21` | persistence-mode mapping | `MODEL_PROXY` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` |
| `WED-M22` | scouting coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `WED-M23` | zero semantics | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.WED.ZERO_SEMANTICS@v1` |
| `WED-M24` | recurrence | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.WED.RECURRENCE@v1; PARAM.WED.EVIDENCE_FORCE_CEILINGS@v1` |
| `WED-M25` | denominator selection | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | PARTIAL_EXPLICIT__OPEN_SCOPE |
| `WED-M26` | source-native star | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M27` | post-treatment survival | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` |
| `WED-M28` | herbicide-failure causal interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | NEXT_MECHANISM_REGISTRY · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` |
| `WED-M29` | resistance-evidence handoff to MEM_C | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | NEXT_MECHANISM_REGISTRY · `PARAM.WED.POST_TREATMENT_SURVIVAL@v1` |
| `WED-M30` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `WED-M31` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `WED-M32` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A14. `MEM_C_HERBICIDE_MOA_LEGACY`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `MEMC-M01` | application-event identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M02` | product identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M03` | product-composition resolution | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M04` | active-ingredient identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M05` | AI identity conflict | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M06` | AI→HRAC claim | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M07` | HRAC classification version | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1` |
| `MEMC-M08` | legacy→numeric HRAC crosswalk | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1` |
| `MEMC-M09` | raw-MoA conflict reconciliation | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M10` | AI exposure event | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M11` | application count | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M12` | AI-season presence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.SEASON_PRESENCE@v1` |
| `MEMC-M13` | MoA-season presence | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.SEASON_PRESENCE@v1` |
| `MEMC-M14` | consecutive-exposure run | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND |
| `MEMC-M15` | repeated-selection marker | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMC.REPEATED_MOA_SEASONS@v1` |
| `MEMC-M16` | selection-pressure maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MEMC-M17` | exposure coverage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M18` | treated spatial scope | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M19` | carryover input readiness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CARRYOVER_INPUT_READINESS@v1` |
| `MEMC-M20` | AI-specific carryover model | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.AI_CARRYOVER_MODEL@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` |
| `MEMC-M21` | group-level carryover fallback | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.GROUP_FALLBACK@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` |
| `MEMC-M22` | source-native carryover label | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M23` | plant-back interval | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.PLANT_BACK@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` |
| `MEMC-M24` | candidate sensitivity | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CANDIDATE_SENSITIVITY_BINDING@v1` |
| `MEMC-M25` | carryover expiry | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CARRYOVER_EXPIRY@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` |
| `MEMC-M26` | weed-survivor link | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M27` | resistance suspicion | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M28` | expert-declared resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M29` | bioassay resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M30` | genetic/molecular resistance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M31` | cross-resistance relation | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMC.CROSS_RESISTANCE@v1; PARAM.MEMC.GATE_ELIGIBILITY@v1` |
| `MEMC-M32` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMC-M33` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MEMC-M34` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A15. `MEM_D_YIELD_PERFORMANCE`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `MEMD-M01` | yield-observation identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M02` | yield basis / moisture basis | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M03` | harvested-area completeness | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M04` | yield-source quality | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M05` | canonical crop identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M06` | peer eligibility | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M07` | peer-support maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.PEER_SUPPORTED_N@v1` |
| `MEMD-M08` | unweighted median denominator | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANNUAL_INDEX@v1` |
| `MEMD-M09` | inclusive-reference policy | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.INCLUSIVE_REFERENCE@v1` |
| `MEMD-M10` | leave-one-out sensitivity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.INCLUSIVE_REFERENCE@v1` |
| `MEMD-M11` | annual relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANNUAL_INDEX@v1` |
| `MEMD-M12` | reference-set version/hash | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M13` | general relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.GENERAL_INDEX@v1` |
| `MEMD-M14` | crop-specific relative index | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CROP_INDEX@v1` |
| `MEMD-M15` | raw yield CV | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CV@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1` |
| `MEMD-M16` | relative index CV | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.CV@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1` |
| `MEMD-M17` | observed min/max | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.OBSERVED_EXTREMES@v1` |
| `MEMD-M18` | Tukey hinges | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.HINGES@v1; PARAM.MEMD.HINGE_MIN_N@v1` |
| `MEMD-M19` | anchored position | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.ANCHOR_LOW@v1; PARAM.MEMD.ANCHOR_HIGH@v1` |
| `MEMD-M20` | 5-group midrank mapping | `DERIVATION_COMPARISON` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.GROUP_BOUNDARIES@v1; PARAM.MEMD.GROUP_MIN_REFERENCE_N@v1` |
| `MEMD-M21` | joint year-cluster bootstrap | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.BOOTSTRAP_REPLICATES@v1; PARAM.MEMD.BOOTSTRAP_INTERVAL@v1; PARAM.MEMD.BOOTSTRAP_SEED@v1` |
| `MEMD-M22` | reference separation | `STRUCTURAL_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.REFERENCE_SEPARATION@v1` |
| `MEMD-M23` | bootstrap rank interval | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.SEPARATION_SPANS@v1` |
| `MEMD-M24` | separation confidence | `UNCERTAINTY_METHOD` | `TARGET_METHOD` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.SEPARATION_SPANS@v1` |
| `MEMD-M25` | sample maturity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | EXPLICIT_OR_FORMULA_BOUND · `PARAM.MEMD.HISTORY_SUPPORTED_N@v1; PARAM.MEMD.CROP_SUPPORT_LADDER@v1; PARAM.MEMD.VARIABILITY_SUPPORT_LADDER@v1; PARAM.MEMD.STRESS_CLASS_SUPPORT@v1; PARAM.MEMD.GROUP_MIN_REFERENCE_N@v1` |
| `MEMD-M26` | Field Rating interface | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MEMD.FIELD_RATING_FIREWALL@v1` |
| `MEMD-M27` | historical stress interface | `CONTEXTUAL_INTERFACE` | `CONTEXTUAL_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MEMD.STRESS_CLASS_SUPPORT@v1; PARAM.MEMD.HISTORICAL_STRESS_CLASSIFIER@v1` |
| `MEMD-M28` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MEMD-M29` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MEMD-M30` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

## A16. `MEM_E_MANAGEMENT_RESPONSE`

| method_id | meaning | role | disposition | parameter status |
|---|---|---|---|---|
| `MRE-M01` | causal-question identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M02` | intervention identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M03` | comparator identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M04` | bundled intervention | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M05` | treatment assignment | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M06` | actual exposure/compliance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M07` | experimental-unit identity | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M08` | randomization | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M09` | blocking | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` |
| `MRE-M10` | replication | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` |
| `MRE-M11` | buffer/interference | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.BUFFER_INTERFERENCE@v1` |
| `MRE-M12` | controlled strip trial | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` |
| `MRE-M13` | paired-strip design | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` |
| `MRE-M14` | split-field contrast | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1` |
| `MRE-M15` | repeated comparable context | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` |
| `MRE-M16` | matched quasi-experiment | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` |
| `MRE-M17` | difference-in-differences | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` |
| `MRE-M18` | target-trial emulation | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.DESIGN_SPECIFIC_N@v1; PARAM.MRE.CONTEXT_SIMILARITY@v1` |
| `MRE-M19` | confounder governance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MRE-M20` | effect-modifier governance | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MRE-M21` | yield outcome quality | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL · `PARAM.MRE.YIELD_QUALITY@v1` |
| `MRE-M22` | stand outcome | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M23` | biological-control outcome | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M24` | soil-response outcome | `MEASUREMENT_OBSERVATION` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M25` | effect estimate | `DERIVATION_COMPARISON` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` |
| `MRE-M26` | uncertainty | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` |
| `MRE-M27` | agronomic materiality threshold | `CLASSIFICATION_MAPPING` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.MAID@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` |
| `MRE-M28` | no-material-response claim | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | PARTIAL_EXPLICIT__OPEN_SCOPE · `PARAM.MRE.MAID@v1; PARAM.MRE.NO_MATERIAL_RESPONSE@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` |
| `MRE-M29` | response heterogeneity | `STRUCTURAL_METHOD` | `HOLD_OR_PROVISIONAL` | UNRESOLVED_OR_EXTERNAL |
| `MRE-M30` | declared management response | `STRUCTURAL_METHOD` | `TARGET_METHOD` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MRE.DECLARED_RESPONSE@v1; PARAM.MRE.EVIDENCE_FORCE_CEILINGS@v1` |
| `MRE-M31` | shared outcome lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER · `PARAM.MRE.SHARED_OUTCOME_LINEAGE@v1` |
| `MRE-M32` | split/merge lineage | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |
| `MRE-M33` | local calibration | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | UNRESOLVED_OR_EXTERNAL |
| `MRE-M34` | Data Gap routing | `GOVERNANCE_QC` | `GOVERNANCE_ONLY` | NO_GLOBAL_NUMERIC_PARAMETER |

---

# APPENDIX B. SOURCE MANIFEST

| source file | sha256 | bytes | role |
|---|---|---:|---|
| `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md` | `313c5a7d97b4db6a5d1b2c14cac7ea5b55fcd6c8faab062e6663e250b261479d` | 28989 | Final Resolution |
| `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md` | `b363e4891c7f824a97d088c677ef4827cef3c86a0cb6f75ef67ab3a46fcd9fe7` | 42095 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_02_CORE_B_WATER_BEHAVIOUR_2026-08-25.md` | `d2a627a2ddef17ea11c2f1550d0137455e3447e1bebfe75a05bf3340ddda3811` | 40640 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md` | `d1253a414e05978d34d7f266795a6bf6eab9e4cb9ab8f8aa15ca105583644d95` | 34782 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_04_CORE_C_BASE_SATURATION_2026-08-25.md` | `462dc75515deb424a4b3a4786b9d642f70b734a48ab26e13c42f032aeda44e43` | 31786 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_05_CORE_C_ORGANIC_MATTER_2026-08-25.md` | `3345809816e9941f4d40e3be8d4bff5c9f85fdf72ba824b19060f720500691e2` | 36779 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md` | `f33ebb0414d2ce9035f473a29bae4c9350ae1c1f7bb714d3a277207b9e91955a` | 43621 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_07_CORE_C_SOIL_ANALYSIS_2026-08-25.md` | `58433d701c7915ab5529e5abb765c84c1b5911e12ea4e33fb8f42962ab3ba398` | 44076 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md` | `2dcfc68da13767e9b491658c8d024fda4f2c670dbab6e548f657ac0493c4597b` | 40954 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_09_CORE_E_OPERABILITY_2026-08-25.md` | `7217374c5102ca83a5976ccc89139b7bcbb9a4fbe15a0ae4bacba161c7e42845` | 45207 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md` | `24848c34f35de70f225dd9a687bce5aa91cbc7972f5bcf3e7188bf6475cc0ae1` | 48245 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md` | `aeccbf4e6cda18792b87bbc9a0ee3c6e9998e0eb073943ed15c4504f1a48185e` | 53062 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md` | `8758d12ca566caf99599465b9673481d0ad7a72e2224a7dd078510caab1d460d` | 54541 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md` | `ba2feacfb3361f5a09dfa420d6577d3063271399aa61b83ea6624fa05bc349ba` | 62368 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md` | `b85078273cb49ade15615b2d23c0125bfedd5674f38e26313a7c888d170c7d7e` | 59821 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md` | `c1f9a001bc4f8d6e7bba6ba2d418a119a334a3238d65cc69594dffbe025698e2` | 62196 | Signal Contract |
| `FIELD_FACTOR_V1_SIGNAL_16_MEM_E_MANAGEMENT_RESPONSE_2026-08-25.md` | `7fc6efbe61530eca892c3fd3ece0129ba8ec565f804aa6aa9e59a7bd7492bd8a` | 65485 | Signal Contract |
| `FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md` | `659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1` | 90336 | accepted Final Signal Registry |

Package ZIP SHA-256: `67466e75e1a18fa9a1b0ce6d704937bb61a935cddbf9e791722c6e36f746cef9`.

---

# FINAL VERDICT

```text
PASS — OWNER_REVIEW_CANDIDATE

371 methods registered
179 parameter records registered
all unresolved values remain explicit
no implementation performed
no ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculation performed
no Contextual Mechanism Registry started
STOP
```
