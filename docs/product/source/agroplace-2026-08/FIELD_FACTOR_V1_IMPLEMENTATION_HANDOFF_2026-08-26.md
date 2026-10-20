<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 66433556f525dedf673aa4029435e2edd8fbab7e19178f25d7d7e7d1122ce8e3. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# FINAL IMPLEMENTATION HANDOFF
## WORKING FIELD FACTOR CALCULATOR + SCREEN 03 FIELD CARD · 2026-08-26

```yaml
artifact_type: FIELD_FACTOR_V1_FINAL_IMPLEMENTATION_HANDOFF
status: READY_FOR_OWNER_REVIEW__NOT_RUNTIME_GO_BY_ITSELF
product: AgroPlace
repository: Dragonfly-erp/agroplace-weather
owner: Valentyn Yemets
execution_target: FF_V1_SCREEN03_END_TO_END_VERTICAL_SLICE
claimed_authority: FULL_FIELD_FACTOR_CHARACTERIZATION_SURFACE__NOT_DOWNSTREAM_RECOMMENDATION
accepted_golden_cases: YES__OWNER_ACCEPTED_2026-08-26
persistent_signal_count: 16
conceptual_family_count: 10
contextual_mechanism_count: 90
signal_17: FORBIDDEN
field_rating: SEPARATE_20_POINT_FIELD_DESCRIPTOR
real_validation_farm: ГОСПОДАРСТВО-ПІЛОТ
real_validation_fields: 21
real_validation_seasons: 168
real_signal_packages: 336
synthetic_fixture_count: 29
model_test_policy: OWNER_DECISION__VALIDATION_PLANE_ONLY
screen03_primary_layout: OWNER_SUPPLIED_REAL_SCREENSHOT
screen03_secondary_content: CONTRACT_DEFINED__NO_SEPARATE_PNG_REQUIRED
screen03_b24_geometry_reference: OWNER_SUPPLIED_RECONSTRUCTED_REFERENCE
live_main_receipt_at_handoff: 8e6358f039d8ab8f68a520c9cbc4da3704cd5055
field_factor_semantic_anchor: 6f9a782a1165750e84a1b90662002b14afbf0e48
visual_reference_branch: work/visual-screen01-workspace-2026-08-23@7cc9b2d852e530f6f13c29cf964702ef2c215f45
merge_authorized: false
production_database_write_authorized: false
```

> **This document replaces the earlier implementation-handoff drafts of the same filename.**
> The earlier mistake was to treat registry/kernel work as the product outcome. It is not.
> The product outcome of this handoff is a **working Field Factor attached to a real Field and visible on Screen 03**, with a separate MODEL_TEST validation lane that exercises realistic missing-data paths without laundering synthetic data into farm truth.

---

# 0. OWNER OUTCOME — WHAT MUST EXIST WHEN THIS STAGE IS DONE

The stage is complete only when the following end-to-end path is real and demonstrable:

```text
CANONICAL FIELD
+ governed actual Field/soil/history/weather-zone/geometry data
+ accepted Field Factor methods and evidence rules
        ↓
FIELD FACTOR CALCULATOR
        ↓
exactly 16 persistent signal packages
(FIELD_CORE + FIELD_MEMORY)
        ↓
CURRENT / CANDIDATE / snapshot / override lifecycle
        ↓
one canonical Field Factor read-model
        ↓
SCREEN 03 · long-lived Field Card
        ↓
Field Rating 20/20 shown separately
+ Field Factor characterization
+ measurements / evidence / provenance / UNKNOWN / conflict / gaps
+ candidate/current review where applicable

AND, separately:

REALISTICALLY OBTAINABLE MISSING INPUTS
        ↓
SYNTHETIC_TEST / MODEL_TEST overlays
        ↓
all accepted missing-data branches + 90 contextual mechanism plumbing exercised
        ↓
NO WRITE-BACK INTO REAL ГОСПОДАРСТВО-ПІЛОТ
```

A registry, type system, schema, test harness or pretty mock-up **without this traversable product result is FAIL**.

A Screen 03 that renders plausible agronomy from hard-coded UI values is **FAIL**.

A calculator that works in tests but is not consumed by Screen 03 is **FAIL**.

A real screen that leaves the MODEL_TEST paths unexercised because ГОСПОДАРСТВО-ПІЛОТ lacks those observations is **FAIL for implementation completeness**.

---

# 1. SOURCE RECONCILIATION COMPLETED BEFORE THIS HANDOFF

## 1.1 Mandatory project chain

The handoff was checked against the active project chain:

```text
RULES_FOR_WORKING_WITH_MASTER_CLAUDE_CODE_V4.md
→ live Git
→ docs/INDEX.md
→ CLAUDE.md
→ docs/ACTIVE_OWNER_PRODUCT_DIRECTIVE.md
→ docs/ACTIVE_PRODUCT_ROADMAP.md
→ ARCHITECTURE_PLAN.md
→ STATE.md
→ docs/CURRENT_EXECUTION.md
→ current N3 / visual acceptance sources where relevant
```

The durable product architecture says Field Memory / Field context is a cross-cutting layer consumed by downstream engines; it is not itself the recommendation engine.

## 1.2 Live Git receipt

At final handoff preparation:

```text
main = 8e6358f039d8ab8f68a520c9cbc4da3704cd5055
```

Compared with the accepted Field Factor semantic anchor `6f9a782...`, main is 21 commits ahead and the changed files are Data Foundation / operational documents and migrations; no Field-Factor engine/domain file appears in that compare. Therefore the accepted v1 semantic package has not been invalidated by those later main commits.

The existing visual implementation branch still exists:

```text
work/visual-screen01-workspace-2026-08-23
HEAD = 7cc9b2d852e530f6f13c29cf964702ef2c215f45
```

It contains valuable Screen 03 implementation assets such as:

```text
components/workspace/Screen03FieldHistory.tsx
components/workspace/FieldFactorPanel.tsx
components/workspace/FieldInspector.tsx
components/workspace/ObjectTree.tsx
lib/workspace/fieldCard.ts
lib/workspace/fieldFactorContext.ts
lib/farm-workspace/fieldIdentity.ts
lib/farm-workspace/weatherZone.ts
lib/planning/data/господарство-пілотFieldCodes.v1.ts
Screen03 evidence screenshots / ГОСПОДАРСТВО-ПІЛОТ boundary assets
```

But that branch is currently **diverged** from main: 14 commits ahead and 78 behind, merge-base `9ec87d7...`. It is a **harvest/reuse source, not a safe execution base**.

Implementation rule:

```text
fresh execution branch from live main
→ inspect visual branch file-by-file
→ selectively port/reuse semantically correct Screen03 assets
→ reconcile against current main services/contracts
→ never merge the stale visual branch wholesale
```

No unknown worktree/branch may be reset or overwritten.

## 1.3 Accepted Field Factor package

The current implementation authority package contains:

- Final Resolution Sweep;
- Final Signal Registry;
- 16 individual Signal Contracts;
- Contextual Mechanism Registry (locked 90);
- Method/Parameter Registry;
- Data Requirements & Owners;
- Shared Lineage / Double Counting Registry;
- Lifecycle State Transition Contract;
- Modelled / Proxy / UNKNOWN Register;
- accepted Cross-Signal Golden Cases;
- Owner MODEL_TEST decision;
- ГОСПОДАРСТВО-ПІЛОТ v0.2 REAL recalculation, synthetic fixtures, manifest, field summary and report.

The Golden Cases are Owner-accepted. **Do not reopen the model merely because legacy runtime differs.** Legacy runtime is implementation evidence/debt, not v1 semantic authority.

---

# 2. PRODUCT MODEL — THREE LEVELS THAT MUST NOT BE CONFUSED

## 2.1 Ten conceptual Field Factor families

Field Factor keeps the accepted `5 + 5` product frame:

```text
FIELD_CORE
  CORE_A · physical/root-access character
  CORE_B · inherent water behaviour
  CORE_C · chemistry/buffering/evidence
  CORE_D · spatial/relief character
  CORE_E · inherent operability

FIELD_MEMORY
  MEM_A · rotation memory
  MEM_B · biological memory
  MEM_C · protection/MoA legacy
  MEM_D · historical performance/stability
  MEM_E · management-response memory
```

These are the human conceptual families.

## 2.2 Sixteen persistent machine signal packages

The accepted v1 persistent machine vocabulary is **exactly 16** because CORE_C and MEM_B are decomposed into independent signal packages:

```text
01 CORE_A_TEXTURE
02 CORE_B_WATER_BEHAVIOUR
03 CORE_C_PH
04 CORE_C_BASE_SATURATION
05 CORE_C_ORGANIC_MATTER
06 CORE_C_NUTRIENT_SUPPLY
07 CORE_C_SOIL_ANALYSIS
08 CORE_D_RELIEF
09 CORE_E_OPERABILITY
10 MEM_A_ROTATION_PATTERN
11 MEM_B_DISEASE
12 MEM_B_PEST
13 MEM_B_WEED
14 MEM_C_HERBICIDE_MOA_LEGACY
15 MEM_D_YIELD_PERFORMANCE
16 MEM_E_MANAGEMENT_RESPONSE
```

`Signal 17` is forbidden.

Persistent identity is semantic:

```text
signal_id = field_id + signal_key
```

State, label, method version or current value are not part of signal identity.

## 2.3 Ninety contextual mechanisms

The 90 mechanisms are **not 90 permanent scores stored on the Field**.

They are contextual interpreters that combine the relevant persistent Field Factor state with a decision context such as:

```text
candidate crop / hybrid / option
current or planning weather context
phase / window
task / operation / machinery
management context
consumer engine
accepted upstream decision
```

Correct architecture:

```text
PERSISTENT FIELD FACTOR (16 packages)
              ↓ projection
DOWNSTREAM CONSUMER CONTEXT
              ↓
RELEVANT CONTEXTUAL MECHANISMS (subset of locked 90)
              ↓
Force / Gate / HOLD / UNKNOWN / INACTIVE / context/router output
              ↓
Rotation / Crop-Hybrid-Seeding / Protection / Nutrition / Operations decision space
```

The mechanism result never writes its contextual Force/Gate back into persistent Field Factor.

## 2.4 Field Factor is not a recommendation engine

Field Factor answers:

```text
What is this Field?
What does it repeatedly buffer/amplify?
What persistent history/memory does it carry?
What is known, conflicted, missing or uncertain?
```

It does **not** directly answer:

```text
which crop is best
which hybrid is best
what seeding rate to use
which product to buy
what nutrition program to run
which scenario is cheapest
```

Those are downstream engine responsibilities.

---

# 3. TWO DATA LANES — THE “METAL DOOR / PLASTIC DOOR” RULE

This is load-bearing. Do not reduce the stage to REAL-only execution.

## 3.1 Lane A — REAL / production-facing truth

```text
REAL farm data
→ canonical Field / evidence carriers
→ Field Factor calculator
→ truthful 16 signal packages
→ UNKNOWN / HOLD / CONFLICT where evidence is insufficient
→ Screen 03 default/current view
```

REAL rules:

- no synthetic value enters Farm/Field History;
- no MODEL_TEST Force band is shown as actual agronomy;
- missing evidence is visible, not silently filled;
- current Screen 03 uses the real/effective governed Field state;
- actual Field identity/code/geometry/history/soil/weather-zone data come from governed carriers, not from reference images.

## 3.2 Lane B — MODEL_TEST validation plane

MODEL_TEST is the accepted “plastic door”: realistic temporary input used to prove the whole mechanism can run before the real measurement/log arrives.

```text
realistic missing agronomic input
→ explicit SYNTHETIC_TEST fixture / MODEL_TEST overlay
→ same calculator / same method interfaces
→ deterministic expected test result
→ Golden Case assertion
→ discarded / isolated
```

MODEL_TEST is allowed only for a datum that **could realistically be collected on a farm**.

It may not:

- invent a missing biological mechanism;
- create an impossible measurement requirement;
- silently solve an authority conflict;
- become REAL, OBSERVED or calibration evidence;
- become production Force calibration;
- leak into field history, snapshots or Screen03 default truth.

## 3.3 Screen 03 and MODEL_TEST

The normal Screen 03 **must show REAL/effective truth only**. This preserves the accepted “no mock data on the product screen” contract.

To visually prove missing branches during development, the executor may implement an explicitly isolated test/acceptance harness or dev-only fixture route/state, provided it is impossible to confuse with farm truth and is labelled as TEST/SYNTHETIC. The implementation may choose the mechanism; the invariant is:

```text
NORMAL SCREEN03 = REAL/EFFECTIVE TRUTH
TEST HARNESS = MODEL_TEST, visibly isolated, non-persistent
```

Automated Golden Case coverage is mandatory even if a dev visual harness is not exposed in normal product navigation.

---

# 4. ГОСПОДАРСТВО-ПІЛОТ REAL BASELINE — WHAT WE ACTUALLY HAVE NOW

ГОСПОДАРСТВО-ПІЛОТ v0.2 acceptance substrate:

```text
21 fields
168 field-seasons
336 REAL persistent signal packages = 21 × 16
29 isolated SYNTHETIC_TEST fixtures
16 practical missing-data classes
0 identified unrealistic/cosmic requirements
```

The REAL v0.2 state is intentionally incomplete:

| Persistent signal | REAL status across 21 validation fields |
|---|---|
| `CORE_A_TEXTURE` | `PARTIAL_DESCRIPTOR` ×21 |
| `CORE_B_WATER_BEHAVIOUR` | `PARTIAL_PROXY_BUNDLE` ×21 |
| `CORE_C_PH` | `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING` ×21 |
| `CORE_C_BASE_SATURATION` | same unresolved soil binding ×21 |
| `CORE_C_ORGANIC_MATTER` | same unresolved soil binding ×21 |
| `CORE_C_NUTRIENT_SUPPLY` | same unresolved soil binding ×21 |
| `CORE_C_SOIL_ANALYSIS` | `CONFLICTED_EVIDENCE_READINESS` ×21 |
| `CORE_D_RELIEF` | `PARTIAL_DECLARED_RELIEF_DESCRIPTOR` ×21 |
| `CORE_E_OPERABILITY` | `UNKNOWN_WITH_DECLARED_CONTEXT_HINTS` ×21 |
| `MEM_A_ROTATION_PATTERN` | `CALCULATED_FACT_ONLY` ×21 |
| `MEM_B_DISEASE` | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` ×21 |
| `MEM_B_PEST` | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` ×21 |
| `MEM_B_WEED` | `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY` ×21 |
| `MEM_C_HERBICIDE_MOA_LEGACY` | `PARTIAL_EXPOSURE_MEMORY_WITH_CARRYOVER_HOLD` ×21 |
| `MEM_D_YIELD_PERFORMANCE` | `CALCULATED_MULTI_FACET_OUTCOME_MEMORY` ×21 |
| `MEM_E_MANAGEMENT_RESPONSE` | `UNRESOLVED_CONFOUNDED` ×21 |

This is not a reason to stop implementation. It is the reason the product needs both honest REAL display and MODEL_TEST coverage.

---

# 5. MISSING INPUT INVENTORY — EVERY PRACTICAL GAP GETS A TEST AND AN ACQUISITION PATH

No vague “data debt” bucket is allowed. Each accepted missing-data class must be mapped to a real acquisition path and to a test fixture/overlay where needed.

| Gap | Requirement / production acquisition | Main affected area | MODEL_TEST proof already available / required |
|---|---|---|---|
| `GAP_FIELD_IDENTITY` | canonical Field ID + geometry from Field master / imported-surveyed polygon | all field-scoped truth | use governed test field identity; do not fake canonical mapping; geometry/identity Golden Cases GC-07/24 |
| `GAP_SOIL_ASSIGNMENT` | sample ID/GPS + polygon + chain of custody | Signals 03–07 | `MTO-03`, `SYN_CORE_C_06` |
| `GAP_ROOT_PROFILE` | penetrometer, BD cores, root pits | Signal 01 | `SYN_CORE_A_01/02` |
| `GAP_DIRECT_WATER` | retention curve / pressure plate, infiltration, profile AWC | Signal 02 | `SYN_CORE_B_01/02`, accepted water MODEL_TEST branch |
| `GAP_RELIEF_GEOMETRY` | authoritative geometry + versioned DEM | Signal 08 / spatial mechanisms | `SYN_CORE_D_01`, GC-07/08/24 |
| `GAP_OPERABILITY` | operation logs, access inventory, machine traces | Signal 09 | `MTO-01`, `MTO-02`, `SYN_CORE_E_01/02` |
| `GAP_SCOUTING_COVERAGE` | visit/area/points/method/target + pos/neg result | Signals 11–13 | `MTO-04A/B/C`, `SYN_MEM_B_D_01`, `SYN_MEM_B_P_01` |
| `GAP_OBJECT_IDENTITY` | raw label → governed harmful-object ID/adjudication | Signals 11–13 / 14 | `SYN_MEM_B_W_01` + identity Golden Cases |
| `GAP_PEST_DETAIL` | stage, abundance, unit, trap operability, injury | Signal 12 | `MTO-10`, `MTO-11`, `MTO-12`, pest synthetic fixtures |
| `GAP_WEED_DETAIL` | density/cover/frequency/stage/seedbank | Signal 13 | `MTO-13`, `MTO-14`, weed synthetic fixtures |
| `GAP_APPLICATION_DETAIL` | date/rate/treated geometry from verified log/controller | Signal 14 | `MTO-05`, `SYN_MEM_C_03` |
| `GAP_PRODUCT_COMPOSITION` | adjudicated product → AI → MoA | Signal 14 / Protection seam | current Foundation reference where accepted + synthetic identity test; never product-name shortcut |
| `GAP_RESISTANCE_TEST` | scoped bioassay/dose-response/molecular evidence | Signal 14 | `SYN_MEM_C_02`; selection-only negative control `SYN_MEM_C_01` |
| `GAP_STRESS_CLASSIFIER` | weather series + validated historical stress classifier | Signal 15 | `MTO-06`, `SYN_MEM_D_02`; `yearClassifier/v1` MODEL_TEST-only |
| `GAP_MANAGEMENT_COMPARATOR` | treatment + comparator + unit + replication + outcomes | Signal 16 | `MTO-07`, `MTO-08`, `SYN_MEM_E_01/02` |
| `GAP_CURRENT_STATE_LIFECYCLE` | product store/events for CURRENT/CANDIDATE/snapshot/override | all persistent packages | Golden lifecycle cases GC-22/23/24; this stage must implement product carrier |

Implementation requirement:

> Where a practical input is absent from REAL ГОСПОДАРСТВО-ПІЛОТ, do **not** stop at “UNKNOWN works”. Preserve the REAL UNKNOWN **and also** execute the corresponding MODEL_TEST branch so the calculation path is proven before the real datum arrives.

---

# 6. FIELD RATING — MUST BE ON SCREEN 03, MUST NOT CONTAMINATE FIELD FACTOR

The accepted current Screen 03 owner contract resolves the display scale:

```text
FIELD RATING = existing separate 20-point farm scale
example UI: 17 / 20
```

The older Block-5 example `76/100` is superseded for the current Screen 03 by the later Owner-accepted Screen03 Consumer Contract, and live `fieldFactor.ts` already carries `ratingRaw` as a working 20-point value.

Hard rules:

```text
Field Rating != Field Factor
Field Rating != 17th signal
Field Rating does not derive from averaging 16 signals
16 signals do not derive from Field Rating
no silent 20→100 conversion
no cross-farm comparability unless a later common reference method exists
```

Screen 03 should show the governed 20-point rating where the carrier exists, adjacent to but visually distinct from the Field Factor profile.

If the rating is missing for a Field, show an honest empty/unknown state; do not derive one from yield, MEM_D or the radar.

---

# 7. SIGNAL-BY-SIGNAL IMPLEMENTATION MATRIX

The table below is a compact implementation index. The individual Signal Contract remains the authority for exact state vocabularies, methods, falsifiers, inputs and evidence ceilings.

| # | Canonical signal key | Target package must preserve | Legacy/runtime trap to remove |
|---:|---|---|---|
| №1 | `CORE_A_TEXTURE` | **persistent physical-substrate facet bundle**. Facets: TEXTURE; BULK_DENSITY_BY_LAYER; PENETRATION; STRUCTURE/CRUSTING; ROOT_OBSERVATION; PROXY; COVERAGE/READINESS | Replace current scalar texture/root-access semantics with compound facets. Retire clay/sand shortcut as final authority, flat 1.4/1.75 BD logic and any global `ROOT_ACCESS_OPEN/NO_ROOT_RESTRICTION` without direct evidence. Preserve stable `CORE_A_TEXTURE` identity and shared lineage. |
| №2 | `CORE_B_WATER_BEHAVIOUR` | **persistent water-behaviour facet bundle**. Facets: PROFILE_READINESS; STORAGE; RELATIVE_POSITION; OM_BUFFER; CEC_PROXY; WETNESS/DRAINAGE; INFILTRATION/ENTRY; SATELLITE_RESPONSE | Replace current one-carrier/single-state water output with parallel facets. Remove `CORE_B_COMPOUND_INFORMATION_LOSS`; no current-weather rain-gap state in persistent Field Factor; no hidden water score. |
| №3 | `CORE_C_PH` | **method-aware soil-reaction facet bundle**. Facets: PH_H2O_REACTION; PH_KCL; SOURCE/AUTHORITY; METHOD; HISTORY; MECHANISM_READINESS | Replace scalar pH state with H2O/KCl/method/source/history/readiness facets. Remove generic pH `CAPACITY/LIMITATION` language and pH-alone causal conclusions. |
| №4 | `CORE_C_BASE_SATURATION` | **exchange-complex evidence facet bundle**. Facets: CEC; CATION_SHARES; RELATIVE_SHARE_DESCRIPTORS; SODICITY/ESP; METHOD; SOURCE | Retire universal `Ca≥85`, `Mg<8`, `Na>5` decision logic and ideal BCSR targets. Replace scalar “calcium dominance” semantics with independent method/source/CEC/share/ESP facets. |
| №5 | `CORE_C_ORGANIC_MATTER` | **method-aware OM/SOC evidence facet bundle**. Facets: ANALYTE_IDENTITY; MEASUREMENT; SOURCE; RELATIVE_POSITION; HISTORY; MODEL_APPLICABILITY; MECHANISM_READINESS | Replace current scalar OM threshold state with method/source/history/model/readiness facets; remove 2/3/4% universal capacity semantics and universal conversion/water claims. |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | **independent method-specific nutrient facets**. Facets: Mandatory top-level facets `P`, `K`, `Mg`, `S`; optional micronutrients only with method/crop applicability; nitrate/N is not a normal persistent v1 facet. | Replace any aggregate nutrient state with independent P/K/Mg/S facets. Preserve method metadata end-to-end; method mismatch/conflict becomes UNKNOWN/HOLD. Remove “adequate/supports” inference from not-low observations. |
| №7 | `CORE_C_SOIL_ANALYSIS` | **evidence/readiness package; not agronomic force**. Facets: PRESENCE; SAMPLE_IDENTITY; SUBJECT/FIELD_ASSIGNMENT; SOURCE; METHOD; DEPTH; DATE/FRESHNESS; INTEGRITY; CONFLICT; PACKAGE_DISPOSITION; PER-CONSUMER_READINESS | Replace flat soil input assumptions with canonical evidence package and per-analyte disposition. Add structured Data Gaps, source/adjudication, method/schema integrity and consumer-specific HOLD. Never emit `SOIL_GOOD/BAD` or a completeness score. |
| №8 | `CORE_D_RELIEF` | **terrain/spatial fingerprint facet bundle**. Facets: GEOMETRY_AUTHORITY; ELEVATION_SOURCE; SLOPE_DISTRIBUTION; ASPECT; TOPO_POSITION; CURVATURE/FLOW/TWI/DEPRESSION; HETEROGENEITY; MODEL_STATUS; RELATIVE_PER-METRIC GROUPS | Replace live `EROSION_EXPOSED/RELIEF_CALM` whole-field binary state and slope>3% shortcut with source-aware terrain facets. Add multi-scale TPI/flow/TWI/depression/heterogeneity and machine shared-lineage contract. |
| №9 | `CORE_E_OPERABILITY` | **operation-specific recurrent/intrinsic field operability**. Facets: ENTRY_ACCESS; HEADLAND_CONSTRAINT; GEOMETRY_CONSTRAINT; OBSTACLE_CONSTRAINT; WET_TRAFFICABILITY_PATTERN; IMPASSABILITY_PATTERN; OPERATION_DELAY_PATTERN; POST_RAIN_ENTRY_LAG; OPERATION_SCOPE; CAUSE_ATTRIBUTION; COVERAGE | Add the 16th top-level signal; live `SIGNAL_KEYS` has only 15. Add CORE_E input/service shape and always emit UNKNOWN+Data Gaps when evidence absent. Do not backfill from seasonal dates or CORE_D intuition. |
| №10 | `MEM_A_ROTATION_PATTERN` | **fact-only crop sequence / rotation memory**. Facets: HISTORY_AVAILABILITY; CALENDAR_SEQUENCE; PREDECESSOR; CROP_IDENTITY; BOTANICAL_FAMILY; HOST_GROUPS; COUNTS/SHARES/DIVERSITY DESCRIPTORS; REPEATS/RUNS/TRANSITIONS; CROP/FAMILY/HOST RETURN_INTERVALS; COVERAGE/SPLIT-MERGE | Retire runtime `NARROW/DIVERSE` agronomic states and any `DIVERSE→SUPPORTS` / `NARROW→CONSTRAINS`. Emit exact descriptors/facets, explicit unknown slots, family/host groups and censored return intervals. |
| №11 | `MEM_B_DISEASE` | **disease-evidence memory specialization**. Facets: OBSERVATION; CANONICAL_IDENTITY; COVERAGE; DIAGNOSTIC; RECURRENCE; HOST/CROP/PHASE; SPATIAL_SCOPE; MODELLED/PROXY; RECENCY; PROVENANCE/UNCERTAINTY | Replace generic biological mean-star/recurring-pressure state with disease-specific evidence facets. Preserve raw events; add canonical identity, coverage and negative-evidence semantics; do not direct `CONSTRAINS` from memory. |
| №12 | `MEM_B_PEST` | **pest-evidence memory specialization**. Facets: OBSERVATION; PRESSURE; IDENTITY/TYPE; LIFE_STAGE; ABUNDANCE/COUNT; INJURY; TRAP; SAMPLING_METHOD/UNIT; MIGRATION/RESIDENCY; HOST/CROP/PHASE; COVERAGE; BENEFICIAL_CONTEXT; SPATIAL/RECURRENCE | Replace generic bio pressure runtime with pest-specialized carriers; add life stage/sampling/trap/injury/type mismatch/coverage. `Вовчок` canonical broomrape must not remain PEST. No direct threshold/treatment verdict. |
| №13 | `MEM_B_WEED` | **weed-population evidence memory specialization**. Facets: OBSERVATION; PRESSURE; CANONICAL_IDENTITY; AGRONOMIC_ROLE; ABOVE_GROUND_POPULATION; GROWTH_STAGE/COHORT; DENSITY/COVER/FREQUENCY/PATCH; SEEDBANK; PERSISTENCE/PERENNIAL_PROPAGULES; REPRODUCTION/SEED_RETURN; POST_TREATMENT_SURVIVAL; RESISTANCE_SEAM; COVERAGE/RECURRENCE/SPATIAL | Replace generic biological pressure with weed-specific population/seedbank/persistence/spatial carriers. Preserve broomrape as WEED; add volunteer role and survival→MEM_C seam. No weed-pressure score or direct resistance inference. |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | **protection legacy: exposure, carryover readiness, resistance evidence**. Facets: APPLICATION_HISTORY; AI_EXPOSURE; MOA_EXPOSURE; SEASON_EXPOSURE; REPEATED_MOA_EXPOSURE; CONSECUTIVE_MOA_EXPOSURE; WEED_LINKED_SELECTION_PRESSURE; EXPOSURE_COVERAGE; CARRYOVER_READINESS; RESISTANCE_EVIDENCE | Current runtime is too shallow: conflates selection/carryover, bypasses canonical product→AI, lacks dates/rates/resistance/spatial/coverage and parallel facets; current 3+ marker is hidden. Preserve exposure but remove `MOA_ROTATED→SUPPORTS` and do not infer resistance. |
| №15 | `MEM_D_YIELD_PERFORMANCE` | **historical outcome/performance evidence; no future prediction**. Facets: OBSERVATION_READINESS; PEER/REFERENCE_SET; ANNUAL_INDEX; GENERAL_RELATIVE_INDEX; CROP_SPECIFIC_INDEX; RAW_YIELD_CV; RELATIVE_INDEX_CV; OBSERVED_MIN/MAX; ROBUST_HINGES; ANCHOR_POSITION; REFERENCE_SEPARATION; RANK/5-GROUP; BOOTSTRAP/RANK_INTERVAL; SEPARATION_CONFIDENCE; SAMPLE_MATURITY; HISTORICAL_STRESS; FIELD_RATING_FIREWALL | Replace live `LOCAL_PERFORMANCE_TYPICAL/HIGH/LOW` single state with multi-facet bundle. Canonical crop IDs, exact peer sets, maturity, self-inclusion sensitivity, raw vs index CV, neutral observed extrema, bootstrap/rank separation, Rating firewall and unresolved stress classifier required. |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | **field-specific causal management-response evidence**. Facets: HISTORY_READINESS; CAUSAL_QUESTION; INTERVENTION/COMPARATOR; TREATMENT_ASSIGNMENT/EXPOSURE; EXPERIMENTAL_UNIT; DESIGN/COUNTERFACTUAL_READINESS; OUTCOME; CONFOUNDERS/EFFECT_MODIFIERS; EPISTEMIC_STATE; EFFECT_STATE; UNCERTAINTY/MATERIALITY; DECLARED_RESPONSE; SHARED_OUTCOME_LINEAGE | Keep current refusal to infer response from ordinary history, but replace one unresolved state with structured readiness/contrast/epistemic/effect facets and reason codes. Add experiment/contrast carriers, declared response route and shared outcome lineage with MEM_D. |

Implementation rule for all 16:

- emit a complete compound package, not one scalar state;
- preserve all load-bearing facets and reason codes;
- missing evidence produces structured UNKNOWN/Data Gap, not omission or default;
- signal-specific `state_code` is validated against its contract/registry; do not invent one universal state enum;
- `CORE_C_SOIL_ANALYSIS` is governance/readiness and has `force_eligible=false`;
- `MEM_A` is fact-only rotation memory;
- `MEM_B` specializations are not direct generic pressure verdicts;
- repeated MoA exposure is not resistance;
- MEM_D is historical context, not prediction;
- MEM_E requires a counterfactual/comparator and bounded design evidence.

For the accepted randomized MODEL_TEST branch, keep three coordinates separate:

```text
Design/evidence class   RANDOMIZED_RESPONSE_ESTIMATE
Result state            RESPONSE_ESTIMATE_POSITIVE (design scope only)
Lifecycle               PENDING_REVIEW → HUMAN_CONFIRM
```

Four paired replications describe the fixture design; they do **not** auto-satisfy unresolved `PARAM.MRE.DESIGN_SPECIFIC_N@v1` or authorize production promotion.

---

# 8. CONTEXTUAL OUTPUT TYPE SYSTEM

## 8.1 Force bands

Closed ordinal vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate, never converted into Force numbers:

```text
INACTIVE
UNKNOWN
HOLD / CRITICAL_UNKNOWN
BLOCK
context-only / router / follow-up output
zone-candidate output
```

`BLOCK` is a Gate/decision role, not “Force level 8”. `HOLD` is not a weak negative Force. `INACTIVE` requires proven non-applicability/non-activation; unknown applicability is not INACTIVE.

## 8.2 Confidence and origin are separate axes

Evidence confidence:

```text
VERY_LOW · LOW · MEDIUM · HIGH · VERY_HIGH
```

Origin families:

```text
MEASURED · OBSERVED · DECLARED · DERIVED · MODELLED
PROXY · SYNTHETIC · EXTERNAL · UNKNOWN
```

Assignment origin remains separate:

```text
MEASURED · MODELLED · DECLARED · NOT_APPLICABLE
```

Maturity, identity status, conflict status, availability, applicability and decision permission are additional independent coordinates.

Forbidden:

```text
Force × confidence
severity → integer
sum / average / weighted severity
many WEAK → STRONG
confidence → severity
a display normalization returning into decision logic
```

## 8.3 Minimum logical result shape

Physical TypeScript/interface names are executor-owned. The semantic payload is mandatory:

```typescript
interface ContextualMechanismResultConcept {
  mechanism_id: string;                 // must exist in locked 90
  mechanism_version: string;
  field_factor_snapshot_id: string;
  source_signal_refs: string[];
  source_facet_refs: string[];
  input_snapshot_hash: string;

  decision_class: string;
  crop_ref: string | null;
  candidate_ref: string | null;
  phase_or_window_ref: string | null;
  weather_context_ref: string | null;
  task_ref: string | null;

  applicability: string;
  activation: string;
  direction: string | null;
  disposition:
    | { kind: "INACTIVE" }
    | { kind: "UNKNOWN"; reason_code: string }
    | { kind: "FORCE"; band: ForceBand }
    | { kind: "HOLD"; criticality: "CRITICAL" | "NON_CRITICAL"; reason_code: string }
    | { kind: "BLOCK"; reason_code: string }
    | { kind: "CONTEXT_ONLY"; role: string }
    | { kind: "ROUTING_OR_FOLLOW_UP"; role: string; reason_code: string }
    | { kind: "ZONE_CANDIDATE"; reason_code: string };

  evidence_confidence: string;
  evidence_origin: string[];
  maturity: string;
  identity_status: string;
  conflict_status: string;
  decision_permission: string;

  shared_lineage_id: string;
  shared_lineage_instance_id: string;
  causal_voice_scope: string;

  mapping_table_ref: string | null;
  method_refs: string[];
  parameter_refs: string[];
  evidence_refs: string[];
  rule_trace: string[];
  falsifier_or_weakener_refs: string[];
  management_levers: string[];
}
```

This is a **logical minimum**, not authorization to create these exact names or a universal database table.

## 8.4 Force mapping permission

Every mechanism carries an accepted `force_mapping_status`, such as:

```text
EXPLICIT_PROVISIONAL_LOCAL
PARTIAL_EXPLICIT_REFERENCE_PRIOR
DIRECTION/CEILING_PARTIAL
MECHANISM_SPECIFIC_UNRESOLVED
NOT_A_STANDALONE_FORCE_TABLE
NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY
```

Runtime rule:

- execute an ordinal Force mapping only when the registry permits it and all required method/parameter/applicability bindings exist;
- an unresolved production mapping is a successful typed `UNKNOWN/HOLD/interface-only` implementation, not permission for a plausible constant;
- MODEL_TEST `STRONG_TEST/MODERATE_TEST/...` cells prove routing/type behavior only and must never be loaded as production mapping tables.

---

# 9. LOCKED 90-MECHANISM CENSUS

Any runtime mechanism ID not in this table is a hard registry failure. Any missing locked ID is incomplete implementation coverage. A mechanism may be implemented as a typed unresolved/interface-only route when its production mapping is not yet authorized; it may not be silently omitted.

| Signal | Count | Locked contextual mechanism IDs |
|---|---:|---|
| `CORE_A_TEXTURE` | 4 | `MECH_MECHANICAL_ROOT_RESTRICTION`<br>`MECH_SEEDBED_CRUSTING_ESTABLISHMENT`<br>`MECH_TRAFFIC_PAN_DENSITY_TENSION`<br>`MECH_COARSE_FRAGMENT_PLACEMENT_TENSION` |
| `CORE_B_WATER_BEHAVIOUR` | 5 | `WATER_BUFFER_SHORTFALL`<br>`WATERLOG_WETNESS_TENSION`<br>`WATER_ENTRY_RUNOFF_TENSION`<br>`STARTING_WATER_RESERVE_CONTEXT`<br>`SATELLITE_WATER_RESPONSE_CONTEXT` |
| `CORE_C_PH` | 6 | `SOIL_ACIDITY_ROOT_ENVIRONMENT`<br>`PHOSPHORUS_AVAILABILITY_PH_CONTEXT`<br>`ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT`<br>`PH_DEPENDENT_CARRYOVER_CONTEXT`<br>`LIME_NEED_CONTEXT`<br>`HIGH_PH_SODICITY_CARBONATE_FOLLOWUP` |
| `CORE_C_BASE_SATURATION` | 5 | `CEC_CATION_RETENTION_CONTEXT`<br>`K_MG_UPTAKE_TENSION`<br>`EXCHANGEABLE_SODIUM_STRUCTURE_TENSION`<br>`ACID_EXCHANGE_COMPLEX_CONTEXT`<br>`CARBONATE_METHOD_INTERFERENCE` |
| `CORE_C_ORGANIC_MATTER` | 5 | `OM_WATER_BUFFER_MODIFIER`<br>`OM_STRUCTURE_SUPPORT_CONTEXT`<br>`OM_CATION_RETENTION_CONTEXT`<br>`OM_N_MINERALIZATION_PRIOR`<br>`OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT` |
| `CORE_C_NUTRIENT_SUPPLY` | 5 | `P_SUPPLY_RESPONSE_TENSION`<br>`K_SUPPLY_RESPONSE_TENSION`<br>`MG_SUPPLY_TENSION`<br>`S_SUPPLY_LIKELIHOOD`<br>`ZN_RESPONSE_TENSION` |
| `CORE_C_SOIL_ANALYSIS` | 6 | `SOIL_EVIDENCE_AVAILABILITY_GATE`<br>`SOIL_OBSERVATION_INTEGRITY_GATE`<br>`SOIL_METHOD_APPLICABILITY_GATE`<br>`SOIL_SOURCE_CONFLICT_GATE`<br>`SOIL_ASSIGNMENT_GATE`<br>`SOIL_FRESHNESS_GATE` |
| `CORE_D_RELIEF` | 7 | `EROSION_TOPOGRAPHIC_EXPOSURE`<br>`TERRAIN_WATER_ACCUMULATION_TENSION`<br>`TERRAIN_DRYING_EXPOSURE`<br>`RUNOFF_AND_INPUT_REDISTRIBUTION`<br>`TILLAGE_TOPOGRAPHIC_CONSTRAINT`<br>`OPERABILITY_TERRAIN_COMPONENT`<br>`SPATIAL_MANAGEMENT_ZONE_CANDIDATE` |
| `CORE_E_OPERABILITY` | 7 | `ENTRY_FEASIBILITY`<br>`HEADLAND_TURNING_CONSTRAINT`<br>`WET_TRAFFICABILITY_CONTEXT`<br>`FIELD_CAUSED_TIMING_TENSION`<br>`OBSTACLE_EXECUTION_CONSTRAINT`<br>`GEOMETRY_EXECUTION_CONSTRAINT`<br>`OPERABILITY_ZONE_CANDIDATE` |
| `MEM_A_ROTATION_PATTERN` | 6 | `IMMEDIATE_PREDECESSOR_COMPATIBILITY`<br>`RETURN_INTERVAL_PRESSURE`<br>`BOTANICAL_FAMILY_RECURRENCE_CONTEXT`<br>`HOST_CONTINUITY_PRESSURE`<br>`ROTATION_CONCENTRATION_CONTEXT`<br>`ROTATION_UNKNOWN_GATE` |
| `MEM_B_DISEASE` | 5 | `DISEASE_RECURRENCE_PRESSURE`<br>`CURRENT_DISEASE_ACTIVATION`<br>`HYBRID_DISEASE_RESISTANCE_MATCH`<br>`PROTECTION_DISEASE_CONTEXT`<br>`DISEASE_SCOUTING_PRIORITY` |
| `MEM_B_PEST` | 6 | `PEST_CURRENT_ABUNDANCE_PRESSURE`<br>`PEST_HISTORICAL_RECURRENCE_CONTEXT`<br>`PEST_MIGRATION_ALERT`<br>`PEST_INJURY_PRESSURE`<br>`BIOLOGICAL_CONTROL_BUFFER`<br>`SOIL_PEST_ESTABLISHMENT_PRESSURE` |
| `MEM_B_WEED` | 8 | `CURRENT_WEED_COMPETITION_PRESSURE`<br>`WEED_EMERGENCE_RECURRENCE_CONTEXT`<br>`SEEDBANK_PERSISTENCE_CONTEXT`<br>`PERENNIAL_PATCH_PERSISTENCE`<br>`VOLUNTEER_CONTROL_CONTEXT`<br>`PARASITIC_WEED_HOST_PRESSURE`<br>`HERBICIDE_RESPONSE_ANOMALY`<br>`WEED_RESISTANCE_SELECTION_PRESSURE` |
| `MEM_C_HERBICIDE_MOA_LEGACY` | 5 | `WEED_SELECTION_PRESSURE_HISTORY`<br>`RESISTANCE_SUSPICION`<br>`RESISTANCE_CONFIRMED_CONSTRAINT`<br>`CARRYOVER_PLANTBACK`<br>`CARRYOVER_GROUP_FALLBACK` |
| `MEM_D_YIELD_PERFORMANCE` | 4 | `CROP_SPECIFIC_HISTORICAL_FIT`<br>`DOWNSIDE_HISTORY_CONTEXT`<br>`RELATIVE_STABILITY_CONTEXT`<br>`HISTORICAL_STRESS_RESPONSE_CONTEXT` |
| `MEM_E_MANAGEMENT_RESPONSE` | 6 | `NUTRIENT_RESPONSE_LOCAL`<br>`SEEDING_RESPONSE_LOCAL`<br>`TILLAGE_RESPONSE_LOCAL`<br>`PROTECTION_RESPONSE_LOCAL`<br>`AMENDMENT_RESPONSE_LOCAL`<br>`CONDITIONAL_RESPONSE_ROUTER` |

Census guard:

```text
4 + 5 + 6 + 5 + 5 + 5 + 6 + 7 + 7 + 6 + 5 + 6 + 8 + 5 + 4 + 6 = 90
```

The executor must generate or validate this census mechanically. A Markdown summary count is not sufficient evidence.

---

# 10. METHOD / PARAMETER GOVERNANCE

Accepted registry census:

```text
method IDs               371
parameter records        179
source-declared methods  363
assembly-assigned IDs      8
```

Minimum engineering obligations:

1. Every load-bearing transformation, threshold, reference set, maturity ladder or mapping points to a versioned method/parameter record.
2. No numeric constant may appear in decision logic unless its registry binding, authority, maturity, applicability and missing/conflict behavior are explicit.
3. Unresolved/external parameter binding produces the contracted UNKNOWN/HOLD/descriptor-only outcome.
4. Parameter versions are immutable; replacement is supersession, not overwrite.
5. A method change is a dependency change and may make CURRENT stale even when the displayed state label remains unchanged.
6. Local calibration follows proposal → backtest → Owner review → accepted immutable version. No automatic self-learning.

Explicit legacy logic that must not be promoted:

```text
simplified clay/sand shortcut as final texture authority
flat universal bulk-density thresholds
CEC threshold as water truth
universal OM→millimetres conversion
universal pH GOOD/BAD or fixed H2O↔KCl conversion
Ca/Mg/Na universal ideals or BCSR scoring
OM 2/3/4% universal capacity ladder
aggregate nutrient score
soil-analysis completeness score
whole-field slope binary
DIFFICULT_FIELD / one operability tier
DIVERSE/NARROW rotation truth
meanStar≥3 generic biological pressure
repeated MoA = resistance
single universal performance state / yield prediction
ordinary annual correlation = management response
p>0.05 = no response
```

A static or AST-level test should guard the most dangerous retired literals/paths where practical; semantic tests remain primary.

---

# 11. EPISTEMIC CONTRACT — NO MODEL LAUNDERING

Minimum coordinates carried for each load-bearing value/state:

```text
value_origin
assignment_origin
evidence_confidence
maturity
identity_status
conflict_status
availability
applicability
shared lineage
decision_permission
unknown reason / promotion requirement / demotion trigger
```

Legal principles:

```text
MODELLED ≠ OBSERVED
PROXY ≠ DIRECT
DECLARED ≠ MEASURED
CONFLICTED ≠ RESOLVED
NO ROW / ZERO ≠ NEGATIVE EVIDENCE
REPEATED EXPOSURE ≠ RESISTANCE
ASSOCIATION ≠ CAUSAL RESPONSE
UNKNOWN may be CURRENT
UNKNOWN ≠ SAFE
```

Suggested logical record boundary:

```typescript
interface EpistemicRecordConcept {
  subject_ref: string;
  signal_key: string;
  facet_ref: string;
  immutable_value_or_claim_ref: string;
  value_origin: string;
  assignment_origin: string;
  model_or_method_refs: string[];
  maturity: string;
  confidence: string;
  confidence_reason: string;
  identity_status: string;
  conflict_status: string;
  availability: string;
  spatial_scope: string;
  temporal_scope: string;
  applicability_scope: string;
  lineage_refs: string[];
  decision_permissions: string[];
  unknown_reason_code: string | null;
  promotion_requirements: string[];
  demotion_triggers: string[];
}
```

Do not collapse this tuple into one “confidence” field or one traffic-light badge in the engine. A later UI may summarize it, but the full coordinates and evidence remain available in trace/detail.

---

# 12. SHARED LINEAGE AND ANTI-DOUBLE-COUNTING

## 12.1 Required keys

```text
shared_lineage_id             global causal/evidence family
shared_lineage_instance_id    subject/field/event-scoped instance
causal_voice_scope            mechanism × task/decision-effect scope
```

Grouping by global family alone is wrong because it would collapse different fields/events. Grouping only by signal ID is also wrong because it would let one cause vote several times through several carriers.

## 12.2 Relationship vocabulary

```text
SAME_OBSERVATION
DERIVED_FROM
ALTERNATIVE_CARRIER
HIERARCHICAL_IDENTITY
CAUSAL_PRECURSOR
OUTCOME_EVIDENCE
CORROBORATING_EVIDENCE
CONTEXT_MODIFIER
DISTINCT_MECHANISM_SHARED_EVENT
GOVERNANCE_ONLY
SPATIAL_IDENTITY_INHERITANCE
```

## 12.3 Arbitration

```text
same lineage instance + same mechanism/task
→ one causal output

same event + two genuinely distinct named mechanisms
→ one output per named process
→ the event itself is not a third vote

UNKNOWN_INDEPENDENCE
→ do not stack
→ UNKNOWN/HOLD if material

governance/readiness/spatial identity
→ no causal Force voice
```

The arbiter groups/explains; it does not sum, average, select a “winner” carrier or manufacture a score.

## 12.4 Locked lineage families

| Shared lineage family | Registry status | Type |
|---|---|---|
| `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `EXPLICIT_ACCEPTED` | `CAUSAL_SUBSTRATE` |
| `FFL_FIELD_WETNESS_BEHAVIOUR` | `PROVISIONAL_REVIEW_REQUIRED` | `OBSERVATION_TO_CAUSAL_BEHAVIOUR` |
| `FFL_TERRAIN_WATER_OPERABILITY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_TERRAIN_EROSION_TOPOGRAPHY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_COMPONENT` |
| `FFL_TERRAIN_HYDROCLIMATE_EXPOSURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_CONTEXT` |
| `FFL_SOIL_REACTION_CHEMISTRY` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_CONTEXT` |
| `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_MECHANISM` |
| `FFL_SOIL_CARBONATE_ALKALINITY` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_CONTEXT` |
| `FFL_SODICITY_STRUCTURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_SOIL_OBSERVATION_IDENTITY` | `GOVERNANCE_ONLY` | `OBSERVATION_IDENTITY` |
| `FFL_OPERATION_CAUSE_OUTCOME` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` |
| `FFL_FIELD_SPATIAL_IDENTITY` | `GOVERNANCE_ONLY` | `SPATIAL_IDENTITY` |
| `FFL_ROTATION_RETURN_RECURRENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_ROTATION_HOST_CONTINUITY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_PRECURSOR` |
| `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_PEST_MIGRATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_PEST_DAMAGE_EVENT` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` |
| `FFL_BIOLOGICAL_CONTROL` | `DECLARED_DISTINCT_MECHANISM` | `CAUSAL_MECHANISM` |
| `FFL_WEED_POPULATION_PERSISTENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_VOLUNTEER_GENERATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` |
| `FFL_HERBICIDE_APPLICATION_EXPOSURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `HIERARCHICAL_EVENT_IDENTITY` |
| `FFL_WEED_RESISTANCE_EVIDENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_CLAIM_EVIDENCE` |
| `FFL_CARRYOVER_PLANTBACK` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |
| `FFL_HISTORICAL_ANNUAL_INDEX` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `DERIVATION_LINEAGE` |
| `FFL_HISTORICAL_STRESS_RESPONSE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `DERIVATION_WITH_STRATIFIER` |
| `FFL_OUTCOME_OBSERVATION` | `ASSIGNED_FROM_ACCEPTED_ALIAS` | `OBSERVATION_IDENTITY` |
| `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` |

High-risk seams that must have explicit regression tests include:

- texture/OM/CEC/PTF water substrate;
- water × terrain × operability;
- crop repeat/return/family/host recurrence;
- pest abundance × injury × biological control;
- emerged weed population × seedbank/persistence;
- previous crop × volunteer event;
- product → active ingredient → MoA hierarchy;
- repeated exposure × survival × resistance evidence;
- one application shared by selection pressure and carryover as distinct mechanisms;
- MEM_D and MEM_E reusing the same outcome observation.

---


# 13. PERSISTENT LIFECYCLE — THE FIELD FACTOR IS A GOVERNED LONG-LIVED STATE

The calculator result is not a mutable single blob and recalculation does not silently become truth.

Canonical backbone:

```text
eligible evidence / method / identity / reference-set delta
→ RECALCULATE
→ CANDIDATE
→ DELTA_VS_CURRENT
→ PENDING_REVIEW when material
→ HUMAN_CONFIRM
→ CURRENT
→ immutable SNAPSHOT
```

Additional rules:

- `CURRENT_FRESH → CURRENT_STALE` before recalculation when a load-bearing dependency changes;
- no-material recalculation produces an audit receipt and does not rewrite CURRENT;
- same displayed `state_code` can still carry a material evidence/method/reference delta;
- computed CURRENT + explicit authorized human override = effective view;
- override never deletes computed/raw origin;
- reset removes the active override and returns to latest valid computed CURRENT;
- invalidated evidence can invalidate a CURRENT package; an override cannot bypass a load-bearing identity/integrity gate;
- snapshots support `AS_KNOWN_THEN` and `RECOMPUTE_AS_KNOWN_NOW` separately;
- split/merge creates new Field Factor identity for new Fields; parent states remain lineage context, not copied current truth.

Current weather/candidate/phase/task is **not part of the persistent Field Factor dependency hash**. It belongs to contextual evaluation snapshots.

---

# 14. ONE CALCULATOR / ASSEMBLY PATH — DO NOT CREATE A SCREEN-SPECIFIC SECOND TRUTH

The working target is one assembly/service path:

```text
canonical Field
+ Field passport / organization / geometry
+ eligible soil evidence
+ eligible Field History
+ long-term accepted reference bindings
+ provenance / identity / conflict state
        ↓
one FieldFactorInput assembly
        ↓
one Field Factor calculator/evaluator
        ↓
16 persistent signal packages
        ↓
CURRENT/effective projection
        ├─ Screen 03
        └─ downstream engine projections
```

Screen 03 may format or compress; it may **not reconstruct agronomy independently**.

React/components must not contain duplicate thresholds, agronomic formulas, Force mappings, hidden normalizations or fallback facts.

This does **not** mean Screen 03 “does not read agronomy”. It must display the actual calculated agronomic characterization, with its measurements, state, evidence, uncertainty and causal explanation. It simply consumes that calculation from the governed service/read-model.

---

# 15. LEGACY RUNTIME — REUSE THE SKELETON, MIGRATE THE SEMANTICS

Live main already contains a strong Field Factor engine skeleton:

```text
lib/engine/fieldFactor.ts
lib/engine/fieldFactorMeasurements.ts
lib/engine/fieldFactor.smoke.ts
lib/engine/fieldFactorCausalConsumer.ts
lib/engine/mechanismKernel.ts
lib/engine/yearClassifier.ts
lib/engine/carryover.ts / carryoverAdapter.ts
```

Useful existing properties include deterministic signal identity work, lineage, measurement→state trace, separate assignment provenance and causal-consumer proof.

But legacy runtime is **not** the final v1 authority. Known mismatch:

- legacy signal registry has 15 keys; v1 requires 16 including `CORE_E_OPERABILITY`;
- several accepted compound signals are compressed into older scalar states;
- historical simplified thresholds/state wording are not automatically v1 production mappings;
- lifecycle/snapshot/current-candidate governance is incomplete;
- 90-mechanism registry coverage is not yet the working v1 contextual layer;
- old visual branch assemblers read static/local ГОСПОДАРСТВО-ПІЛОТ sources and must be reconciled with canonical effective Farm/Field consumers.

Migration rule:

```text
REUSE semantically correct code
ADAPT semantically incomplete code
RETIRE only superseded behavior
ADD missing v1 functionality
NEVER run two active Field Factor truths on one Screen03
```

Do not rewrite the engine from zero merely because the accepted contracts are richer.

---

# 16. SCREEN 03 — EXACT PRODUCT ROLE

Screen 03 is the **long-lived Field Card / Field working surface**. It is broader than the Field Factor panel.

It must answer:

```text
What exact Field is this?
Where is it / what geometry is current?
Which Weather Zone is it in?
What soil/physical/spatial facts do we know?
What happened historically?
How productive/stable has it been historically?
What is its current Field Rating?
What is its governed Field Factor?
What evidence supports those states?
What is UNKNOWN / CONFLICTED / stale / manually overridden?
What Field-level action needs human attention?
```

It is **not** a crop/hybrid/protection/nutrition recommendation screen and it does not auto-run a recommendation workflow when opened.

## 16.1 Primary visual reference — binding composition

The Owner-supplied current Screen 03 screenshot is the `01_SCREEN03_PRIMARY_LAYOUT_REFERENCE.png` for this handoff.

It controls the form-factor:

```text
LEFT
object / field tree

CENTER · dominant workspace
field header / identity
spatial field card/map
compact passport/context facts
productivity history
Field Factor panel
lower field-information blocks / internal tabs

RIGHT
narrow inspector/action panel
```

Preserve the overall density and proportions. Do not rebuild the page as sixteen equal dashboard cards.

## 16.2 Secondary content reference — no separate PNG required

A separate historical secondary PNG is not required to execute this handoff because its accepted role is **content inventory only**, and that inventory is now normative in `SCREEN03_FINAL_OWNER_FUNCTIONAL_VISUAL_CONTRACT_V2.md`.

Carry these content blocks into the primary form-factor:

- prominent `Zone 1 · ГОСПОДАРСТВО-ПІЛОТ` Weather Zone context;
- explicit Field identity / provenance;
- soil chemistry as its own block;
- soil physics as its own block;
- relief / water / spatial character;
- richer crop + management history;
- operations / documents / notes where real carriers exist.

Do not use the secondary concept to replace shell/navigation/composition.

## 16.3 B2.4 geometry reference

Use the Owner-supplied reconstructed reference `03_B2_4_GEOMETRY_OWNER_REFERENCE_RECONSTRUCTED.png` as visual evidence of the accepted semantics:

```text
B2.4.1 = 158 ha current Field
B2.4.2 = 49 ha current Field

source fragments belonging to B2.4.1 → stitch/union inside B2.4.1
source fragments belonging to B2.4.2 → stitch/union inside B2.4.2
B2.4.1 + B2.4.2 → NEVER merge into one Field
```

The image is `RECONSTRUCTED_REFERENCE`, not coordinate authority. Runtime geometry comes from governed source fragments/Field mapping.

The same owner identity rules remain for B2.7.1/B2.7.2 and B2.5/B2.6: separate Fields, no silent merge.

## 16.4 Screen 03 content contract

The central workspace must expose, with progressive disclosure:

```text
FIELD HEADER / PASSPORT
- canonical field code/name
- brigade / organizational unit
- planning/document area where relevant
- geometry area/version/status
- boundary confirmation
- history-link status
- Weather Zone
- current season context
- Field Rating 20/20 where available

SPATIAL CARD
- active Field geometry
- source/provenance
- relevant sampling points/zones/geometry overlays without invented interpolation

PRODUCTIVITY HISTORY
- actual seasons/crops/yields
- observed min/max / median / CV / descriptive trend only where legitimate
- no future yield prediction

FIELD FACTOR
- grouped FIELD_CORE and FIELD_MEMORY
- all 16 persistent packages visible or immediately recoverable
- actual state + facets + native measurements
- evidence/provenance/uncertainty/conflict/gaps
- current/candidate/override status
- evidence/why drill-down

SOIL CHEMISTRY
SOIL PHYSICS
RELIEF / WATER / SPATIAL CHARACTER
CROP + MANAGEMENT HISTORY
DOCUMENTS / OPERATIONS / NOTES
```

## 16.5 Internal tabs / right panel

Accepted internal tabs/views:

```text
Огляд
Ґрунт і вода
Історія культур
Документи
Операції
Нотатки
```

They are projections over one canonical Field, not independent state stores.

The right narrow panel is primarily an **action/context panel**, not a second detailed Field Card. Useful contextual tabs may include:

```text
Огляд · Контур · Ґрунт · Історія · Документи
```

Detailed information stays in the center.

No fake button may appear if the write/persistence path does not exist.

## 16.6 Field Factor panel presentation

The page must not turn 16 signals into one score or 90 mechanisms into a radar average.

Recommended Level-1 grouping:

```text
FIELD RATING      17 / 20   (separate carrier; if available)

FIELD FACTOR
  FIELD_CORE
    CORE_A
    CORE_B
    CORE_C (five signal packages grouped under chemistry/evidence)
    CORE_D
    CORE_E

  FIELD_MEMORY
    MEM_A
    MEM_B (disease/pest/weed packages grouped)
    MEM_C
    MEM_D
    MEM_E
```

Within a family, show dominant known state / important uncertainty and allow drill-down to the underlying persistent packages. This preserves the human `5+5` frame while keeping the machine truth at 16 packages.

A radar/petal is allowed **display-only** only if it can be generated without inventing numeric values and cannot feed back into decisions. If lawful display projection cannot be built from current categorical/raw data, omit the radar rather than manufacture scores.

## 16.7 Lifecycle actions on Screen 03

Where the real persistence path is implemented, Screen 03 owns the human workflow:

```text
CURRENT
new eligible evidence → CANDIDATE
→ [Порівняти зміни]
→ [Підтвердити] / [Залишити поточний]
```

Authorized manual adjustment must be visibly `Змінено вручну`, computed result remains inspectable, and reset restores the current system-derived state without deleting history/snapshots.

## 16.8 Honest empty states / data gaps

Normal REAL Screen03 does not use MODEL_TEST to beautify missing blocks.

Show distinct states for:

```text
NO DATA
UNKNOWN / UNRESOLVED
CONFLICT
SYSTEM ERROR
NO PERMISSION
```

Only consequential gaps should become user work. Where a task/Data Owner carrier already exists or is implemented in this stage, expose it; do not create a Screen03-only fake task system.

---

# 17. DOWNSTREAM CONSUMER INTERFACE — WHAT FIELD FACTOR HANDS TO OTHER ENGINES

The stage must leave a stable non-UI projection interface.

Conceptually:

```text
Field Factor persistent snapshot
→ consumer asks for relevant signals/facets
→ consumer supplies decision context
→ relevant mechanism subset evaluates
→ typed causal effects
→ consumer builds decision space
```

Expected future consumers:

- Rotation Engine;
- Crop / Hybrid / Seeding;
- Protection;
- Nutrition;
- Operations / Resources.

Rules:

1. Consumers do not scrape Screen 03.
2. Consumers do not receive “all 90 just in case”; they request relevant projections/mechanisms.
3. A downstream interpretation never becomes a raw Field fact for another engine.
4. Current weather remains context, not persistent Field Factor.
5. Commercial variables never modify agronomic validity.
6. The Field Factor service does not pick the final option; specialized engines produce alternatives/gates/trade-offs and humans decide.

---

# 18. ONE BOUNDED EXECUTION STAGE — PRODUCT FIRST, INTERNAL COMMITS AS NEEDED

Stage ID:

```text
FF-V1-S03 · WORKING FIELD FACTOR + SCREEN 03
```

One explicit Owner GO may authorize this bounded stage. The executor may split it into implementation commits internally, but those commits are not separate “document phases” and the stage is not accepted until the end-to-end product works.

## 18.1 A — exact preflight + branch strategy

First response = `VERIFY_ONLY`.

Verify:

```text
repo / live main / exact start HEAD
open PRs
active writer/executor
dirty worktree risk
visual branch 7cc9 status
current Screen03/FieldFactor asset locations
main-vs-visual reusable diff
```

Start from fresh live main, not the diverged visual branch. Harvest only the assets that pass semantic reconciliation.

## 18.2 B — canonical Field/data assembly

Create/reconcile one effective Field Factor input assembly using current canonical Field/Field History/soil/geometry/weather-zone carriers.

Do not keep the old “browser/static ГОСПОДАРСТВО-ПІЛОТ world” as a parallel product truth.

Field-code/geometry mapping must preserve provenance and uncertainty. No area-rank-only identity merge.

## 18.3 C — make all 16 persistent packages executable

For every selected Field, the calculator returns exactly 16 packages, each to its lawful evidence ceiling:

```text
known/direct when supported
partial/proxy/modelled when allowed and labelled
UNKNOWN/HOLD/conflict when not supported
```

`CORE_E_OPERABILITY` must exist as the 16th signal even when REAL evidence yields UNKNOWN.

Compound facets from the Signal Contracts must not be collapsed back into old scalar shortcuts.

## 18.4 D — lifecycle / snapshots / human override

Implement the minimum governed CURRENT/CANDIDATE/snapshot/override/reset storage and service behavior necessary for Screen03 and Golden lifecycle cases.

Do not build a generic bureaucracy/event-sourcing platform.

If this requires production DB migrations/writes, STOP for the separate Owner authorization required by project rules; local/test implementation may proceed only within authorized boundaries.

## 18.5 E — contextual mechanism layer

Represent/resolve all 90 locked IDs and evaluate each only to its authorized ceiling.

Production unresolved Force mapping → typed UNKNOWN/HOLD/context/interface result.

MODEL_TEST runner must execute the synthetic test Force cells and all accepted direct/equivalence Golden coverage without promoting those cells to production tables.

## 18.6 F — REAL ГОСПОДАРСТВО-ПІЛОТ proof

Prove the product on actual ГОСПОДАРСТВО-ПІЛОТ substrate:

```text
21 validation Fields reachable/mappable through the test adapter
× 16 signal packages
= 336 REAL package instances
```

For product Screen03, use current governed product Field identities/codes. Do not silently equate v0.2 source-local validation IDs with the newer B-code Field identities; mapping/provenance must be explicit.

Required real examples include:

- a field with useful known CORE/MEM values;
- a field showing genuine UNKNOWN/conflict;
- a field showing Field Rating separately if the real carrier exists;
- B2.4 geometry semantics in the product identity layer where applicable.

## 18.7 G — MODEL_TEST full-path proof

Run the 29 synthetic fixtures and accepted MTO/MTF overlays through the same interfaces.

Required result:

- practical missing inputs can be substituted in test plane and calculations execute;
- the six previously weak mechanisms remain direct-tested;
- carryover Gate, resistance, scouting negative evidence, operability, direct water, seedbank, volunteer, pest injury/soil pest/biocontrol, historical-stress and MEM_E comparator paths execute;
- REAL storage/export remains byte/logically uncontaminated by synthetic facts;
- no test Force cell is available to production mapping by default.

## 18.8 H — Screen 03 implementation/hardening

Rebuild/harden Screen 03 in the accepted primary composition, selectively reusing the visual branch assets.

Connect it to the single governed read-model/calculator. No hard-coded screenshot values.

Implement the owner-accepted content blocks and Field Rating 20-point separation.

## 18.9 I — executable Golden Cases

The accepted 25 Golden Cases become executable regression/integration vectors, not prose-only references.

At minimum assert:

- 16/16 persistent signal census;
- 90/90 mechanism census/coverage;
- 46 DIRECT + 16 SYNTHETIC_TESTED + 28 equivalence accounting where the accepted Golden document specifies it;
- Force/Gate/HOLD/UNKNOWN/INACTIVE separation;
- no severity arithmetic / hidden score;
- lineage anti-double-counting;
- epistemic separation;
- MEM_D no prediction;
- MEM_E causal-design boundary;
- commercial firewall;
- stale→recompute lifecycle;
- REAL/MODEL_TEST firewall.

Do not edit expected outputs merely to make implementation green.

## 18.10 J — visible proof

Before final report:

- typecheck/build/relevant smokes green;
- Screen03 visible at 1440×900;
- actual map/spatial card nonzero size (`getBoundingClientRect()` or equivalent);
- center/tree/inspector scroll and visibility verified;
- one REAL known case screenshot;
- one REAL UNKNOWN/conflict case screenshot;
- Field Rating 20-point shown separately where available;
- Field Factor drill-down/provenance visible;
- no synthetic value on normal Screen03;
- optionally one clearly marked dev/test MODEL_TEST proof if a visual fixture harness is useful;
- live Preview/Vercel evidence, or honest `VISUAL_ACCEPTANCE_BLOCKED` per project rules.

---

# 19. ACCEPTANCE GATE — WHAT “DONE” MEANS

The stage passes only if all of the following are true:

```text
DATA / IDENTITY
[ ] current Field identity is governed and provenance-preserving
[ ] B2.4.1 / B2.4.2 stay separate; same-field fragments stitch only inside identity
[ ] Weather Zone 1 · ГОСПОДАРСТВО-ПІЛОТ is visible/assigned per accepted contract
[ ] soil/history/geometry missing or conflict is not silently repaired

FIELD FACTOR CALCULATION
[ ] exactly 16 persistent signal packages per Field
[ ] CORE_E exists
[ ] compound accepted facets survive
[ ] no Signal 17
[ ] no Field Factor aggregate score
[ ] no yield prediction
[ ] UNKNOWN remains local/visible
[ ] provenance, method, evidence, lineage and reason are inspectable

FIELD RATING
[ ] separate 20-point carrier
[ ] no derivation from 16 signals
[ ] no conversion to Field Factor score
[ ] missing rating is not fabricated

MODEL_TEST
[ ] all practical missing-data classes have an acquisition path
[ ] missing paths are exercised through fixtures/overlays
[ ] 29 synthetic fixtures execute
[ ] accepted MTO/MTF Golden branches execute
[ ] MODEL_TEST is isolated/non-persistent
[ ] no synthetic→REAL or synthetic→calibration leakage

CONTEXTUAL MECHANISMS
[ ] locked 90 census mechanically validated
[ ] contextual inputs required where contract says so
[ ] production unresolved mapping does not invent Force
[ ] Gate != Force
[ ] confidence != severity
[ ] one lineage does not receive multiple causal votes

LIFECYCLE
[ ] RECALCULATE→CANDIDATE→DELTA→review→CURRENT→snapshot works
[ ] STALE is marked before recalculation when required
[ ] no-material receipt does not rewrite CURRENT
[ ] manual override is layered/reversible
[ ] reset preserves history

SCREEN 03
[ ] primary Owner screenshot form-factor preserved
[ ] left tree / dominant center / right action-inspector works
[ ] spatial card persists as context
[ ] productivity history uses actual observations only
[ ] soil chemistry separate
[ ] soil physics separate
[ ] relief/water/spatial separate
[ ] crop/management history available
[ ] Field Factor grouped 5+5 while preserving 16 machine packages
[ ] CURRENT/CANDIDATE review is visible where applicable
[ ] honest empty/UNKNOWN/conflict states
[ ] no UI-side agronomic calculation duplicate
[ ] opening Screen03 does not auto-run recommendations

REGRESSION
[ ] 25 Golden Cases executable and pass
[ ] 16/16 signals
[ ] 90/90 mechanisms
[ ] real/synthetic firewall
[ ] Screen01/02 do not regress in relevant handoff seams

VISUAL
[ ] 1440×900 visibility/scroll proof
[ ] no body text below accepted minimum
[ ] no horizontal page overflow
[ ] live Preview or explicit VISUAL_ACCEPTANCE_BLOCKED
```

A failure in cosmetic spacing/copy that does not alter truth or block use is non-blocking debt. A false Field identity, fake value, hidden score, double count, lost UNKNOWN/provenance, broken main workflow, wrong Field Factor or synthetic leakage is blocking.

---

# 20. STOP CONDITIONS FOR THE EXECUTOR

STOP and report, do not improvise, if:

- live start HEAD / writer / dirty-worktree state is unsafe;
- a current active Owner/Product Truth document contradicts the accepted Field Factor package;
- a missing input turns out to be impossible/nonsensical rather than realistically obtainable;
- implementation would need a new 17th signal or 91st mechanism;
- a production Force mapping requires a threshold not authorized by the registries;
- a database migration / production write is required without explicit authorization;
- an unresolved Field mapping would require silent merge/remap;
- the only way to make a Golden Case pass is to change its expected result;
- Screen03 would need a fake persistence path or fake data to appear complete.

Do **not** STOP for non-consequential cosmetic debt.

---

# 21. EXECUTOR READING PACKAGE

## 21.1 Mandatory project chain — read first, live

```text
RULES_FOR_WORKING_WITH_MASTER_CLAUDE_CODE_V4.md
live Git verification
docs/INDEX.md
CLAUDE.md
docs/ACTIVE_OWNER_PRODUCT_DIRECTIVE.md
docs/ACTIVE_PRODUCT_ROADMAP.md
ARCHITECTURE_PLAN.md
STATE.md
docs/CURRENT_EXECUTION.md
current N3 section of docs/execution/2026-08/01_MONTH_IMPLEMENTATION_PLAN.md
docs/execution/2026-08/04_VISUAL_AND_PRODUCT_ACCEPTANCE_CONTRACT.md
```

## 21.2 Field Factor MUST READ

```text
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md
FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md
FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md
FIELD_FACTOR_V1_DATA_REQUIREMENTS_AND_OWNERS_2026-08-25.md
FIELD_FACTOR_V1_SHARED_LINEAGE_DOUBLE_COUNTING_REGISTRY_2026-08-25.md
FIELD_FACTOR_V1_LIFECYCLE_STATE_TRANSITION_CONTRACT_2026-08-25.md
FIELD_FACTOR_V1_MODELLED_PROXY_UNKNOWN_REGISTER_2026-08-25.md
FIELD_FACTOR_V1_OWNER_DECISION_MODEL_TEST_2026-08-25.md
FIELD_FACTOR_V1_CROSS_SIGNAL_GOLDEN_CASES_2026-08-25.md
all 16 FIELD_FACTOR_V1_SIGNAL_01...16_*.md
```

For implementation, the executor does not need to keep all 16 contracts in context simultaneously. Read the registry/Golden package first, then read the exact Signal Contract before implementing/testing each signal family. **No signal may be implemented from this handoff table alone.**

## 21.3 ГОСПОДАРСТВО-ПІЛОТ validation substrate

```text
FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_PACKAGE_MANIFEST_2026-08-25.json
FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_REAL_RECALCULATION_2026-08-25.json
FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_SYNTHETIC_FIXTURES_2026-08-25.json
FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_FIELD_SUMMARY_2026-08-25.csv
FIELD_FACTOR_V1_ГОСПОДАРСТВО-ПІЛОТ_V0_2_RECALCULATION_REPORT_2026-08-25.md
```

## 21.4 Screen 03 MUST READ

```text
AGROPLACE_FIELD_IDENTITY_LIFECYCLE_CONTRACT_BLOCK1_2026-08-24.md
AGROPLACE_SOIL_OBSERVATION_INTERPRETATION_CONTRACT_BLOCK2_2026-08-24.md
AGROPLACE_WEATHER_ZONE_WEATHER_BINDING_CONTRACT_BLOCK3_2026-08-24.md
AGROPLACE_FIELD_HISTORY_PRODUCTIVITY_CONTRACT_BLOCK4_2026-08-24.md
AGROPLACE_FIELD_FACTOR_REGISTRY_GOVERNANCE_CONTRACT_BLOCK5_2026-08-24.md
AGROPLACE_PROVENANCE_UNKNOWN_CONFLICT_AUTHORITY_CONTRACT_BLOCK6_2026-08-24.md
AGROPLACE_SCREEN03_CONSUMER_CONTRACT_BLOCK7_2026-08-24.md
SCREEN03_FINAL_OWNER_FUNCTIONAL_VISUAL_CONTRACT_V2.md
```

Conflict note:

- Block 5 contains an older Field Rating `76/100` example.
- Later Owner-accepted Block 7 explicitly locks the current Screen03 Field Rating to the existing **20-point** scale.
- Therefore **20-point is the current Screen03 authority**; do not resurrect 0–100.

## 21.5 Visual evidence

Supply with the executor package:

```text
01_SCREEN03_PRIMARY_LAYOUT_REFERENCE.png
03_B2_4_GEOMETRY_OWNER_REFERENCE_RECONSTRUCTED.png
```

No separate `02` PNG is required because its accepted content-only inventory is completely specified in `SCREEN03_FINAL_OWNER_FUNCTIONAL_VISUAL_CONTRACT_V2.md` and repeated in this handoff.

## 21.6 Historical/reference only — do not implement as canon

```text
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_MODEL_ASSISTED_CALCULATION_V0_1_2026-08-24.md
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
old Block8.1 audit copies
old visual branch screenshots/data when superseded by explicit Owner decisions
```

They may be used to detect regressions or harvest UI/code assets, never to override v1 contracts.

---

# 22. EXACT EXECUTOR TASK

After Owner GO, give Claude Code this file plus the listed authority/data/visual package.

The executor's first response must be `VERIFY_ONLY` and report:

```text
repo
live main + exact start HEAD
proposed fresh work branch
open PRs
active writer/executor
worktree cleanliness / unknown work risk
visual branch receipt 7cc9... and harvest plan
Field Factor live module map
Screen03 reusable module map
ГОСПОДАРСТВО-ПІЛОТ REAL + MODEL_TEST artifact availability
any authority discrepancy
```

If safe, execute **the complete bounded stage `FF-V1-S03`**. Do not stop after a registry/type/schema milestone. Internal decomposition is executor-owned, but final success is the end-to-end working product defined in §0 and §19.

Final executor report must start with:

```text
VERDICT: PASS / HOLD
FIELD FACTOR: WORKING / NOT WORKING
SCREEN03: WORKING / NOT WORKING
REAL ГОСПОДАРСТВО-ПІЛОТ: PASS / FAIL
MODEL_TEST: PASS / FAIL
16 SIGNALS: X/16
90 MECHANISMS: X/90
GOLDEN CASES: X/25
FIELD RATING 20-POINT SEPARATION: PASS / FAIL
SYNTHETIC→REAL LEAK: 0 / >0
HIDDEN FIELD FACTOR SCORE: 0 / >0
LIVE VISUAL EVIDENCE: URL / VISUAL_ACCEPTANCE_BLOCKED
```

Then give exact HEAD, changed files, tests, visual evidence, remaining **blocking** items and separately non-blocking debt. STOP. No automatic merge and no automatic next stage.

---

# 23. OWNER REVIEW CHECKLIST FOR THIS HANDOFF

Before giving runtime GO, Owner only needs to verify that this handoff reflects the intended result:

```text
[ ] Field Factor calculator must actually work, not just registry/types
[ ] 10 human families / 16 persistent machine signal packages / 90 contextual mechanisms are separated correctly
[ ] missing realistic inputs are MODEL_TESTed, not left untested
[ ] REAL and MODEL_TEST are physically/logically separated
[ ] Screen03 default never lies with synthetic data
[ ] Field Rating is 20-point and separate
[ ] Screen03 is the full Field Card, not a recommendation engine
[ ] downstream engines consume Field Factor through a service/projection, not UI scraping
[ ] accepted primary screenshot controls layout
[ ] B2.4 reconstructed reference controls geometry semantics only
[ ] old visual branch is harvested, not blindly merged
[ ] Golden Cases are executable acceptance
[ ] no score / no yield prediction / UNKNOWN visible / lineage preserved
```

If those statements are correct, the next message can be the explicit Owner execution GO.

---

# 24. FINAL HANDOFF VERDICT

```text
FIELD FACTOR MODEL          ACCEPTED
GOLDEN CASES                OWNER ACCEPTED
MODEL_TEST POLICY           ACCEPTED
SCREEN03 BLOCKS 1–7         OWNER ACCEPTED
SCREEN03 FINAL VISUAL       OWNER-LOCKED DIRECTION
PRIMARY REFERENCE           AVAILABLE
B2.4 REFERENCE              AVAILABLE · RECONSTRUCTED_REFERENCE
SECONDARY PNG               NOT REQUIRED · CONTENT CONTRACT COMPLETE
LIVE FIELD FACTOR SKELETON  AVAILABLE
LIVE VISUAL ASSETS          AVAILABLE ON DIVERGED REFERENCE BRANCH
IMPLEMENTATION OBJECTIVE    WORKING CALCULATOR + SCREEN03
STATUS                      READY_FOR_OWNER_REVIEW
RUNTIME GO                  NOT IMPLIED BY THIS DOCUMENT
MERGE GO                    NO
```

**This handoff is intentionally the last architecture/implementation document before execution. The next useful artifact is working code + tests + visible Screen 03 evidence, not another explanatory document.**

# STOP
