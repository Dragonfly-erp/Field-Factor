<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# FINAL SIGNAL REGISTRY
## System assembly after 16/16 Signal Contracts · 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY
status: FINAL_ASSEMBLY_CANDIDATE
claimed_authority: CONTRACT_ASSEMBLY__IMPLEMENTATION_FACING
runtime_authorization: false
signal_count: 16
signal_17: FORBIDDEN
canonical_repo: Dragonfly-erp/agroplace-weather
live_main_verified_at_assembly: 21b17eb16c0c11a580381f82ad670fce75f7507e
source_package_docs: 17
source_zip_sha256: 67466e75e1a18fa9a1b0ce6d704937bb61a935cddbf9e791722c6e36f746cef9
next_bounded_action_after_acceptance: FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY
```

> **Purpose.** This registry mechanically consolidates the accepted Final Resolution Sweep + 16 Signal Contracts into one implementation-facing surface. It does **not** reopen signal theory, create Signal 17, authorize runtime implementation, or replace the source contracts as evidence detail.

> **Authority rule.** Where a future implementation question requires formula/evidence detail not carried here, follow the exact Signal Contract + Method/Parameter Registry. Do not fill a gap from legacy runtime or intuition.

---

# 0. ASSEMBLY VERDICT

```text
REGISTRY CENSUS: PASS
16 / 16 canonical signal keys present
CORE_E_OPERABILITY included
Signal 17 absent
compound facets preserved
no universal Field Factor score
no hidden severity summation
UNKNOWN / HOLD / modelled / proxy semantics preserved
shared-lineage obligations mapped
runtime legacy treated as implementation delta, not authority
Owner-level contradiction between accepted Signal Contracts: NONE FOUND
```

One factual runtime divergence is expected and explicit:

```text
live lib/engine/fieldFactor.ts = 15 SIGNAL_KEYS
final v1 registry             = 16 SIGNAL_KEYS
missing in live runtime       = CORE_E_OPERABILITY
```

This is an implementation delta, not a contract contradiction.

---

# 1. GOVERNING INVARIANTS

```text
FIELD FACTOR = FIELD_CORE + FIELD_MEMORY
persistent compass ≠ contextual rheostat

FACT / OBSERVATION
→ DERIVED DESCRIPTOR / STATE
→ CONTEXT APPLICABILITY
→ NAMED MECHANISM
→ FORCE / GATE / UNKNOWN
→ decision space
```

Never:

```text
fact → generic score → weighted sum → winner
```

Hard invariants:

- `NO YIELD PREDICTION`.
- `UNKNOWN ≠ SAFE`; `MISSING ≠ ZERO`; empty is better than invented.
- No universal aggregate Field Factor score.
- No hidden score; no severity→integer summation for admission.
- 7-level Force belongs contextual mechanisms; persistent facets do not become one force ladder.
- `MODELLED / PROXY / DECLARED ≠ MEASURED`.
- Provenance, method, scope, uncertainty and conflicts are first-class.
- No silent identity merge or conflict resolution.
- `ONE CAUSAL LINEAGE = ONE CAUSAL VOICE`.
- Agronomic truth is upstream of commerce; commercial factors never rewrite agronomic validity.
- Human is final authority; overrides preserve computed state and provenance.

---

# 2. FINAL TOP-LEVEL REGISTRY — CLOSED AT 16

| # | signal_key | macroatom | family | top-level role | compound facets | persistent force? |
|---:|---|---|---|---|---|---|
| №1 | `CORE_A_TEXTURE` | `FIELD_CORE` | `CORE_A` | persistent physical-substrate facet bundle | YES | contextual only |
| №2 | `CORE_B_WATER_BEHAVIOUR` | `FIELD_CORE` | `CORE_B` | persistent water-behaviour facet bundle | YES | contextual only |
| №3 | `CORE_C_PH` | `FIELD_CORE` | `CORE_C` | method-aware soil-reaction facet bundle | YES | contextual only |
| №4 | `CORE_C_BASE_SATURATION` | `FIELD_CORE` | `CORE_C` | exchange-complex evidence facet bundle | YES | contextual only |
| №5 | `CORE_C_ORGANIC_MATTER` | `FIELD_CORE` | `CORE_C` | method-aware OM/SOC evidence facet bundle | YES | contextual only |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | `FIELD_CORE` | `CORE_C` | independent method-specific nutrient facets | YES | contextual only |
| №7 | `CORE_C_SOIL_ANALYSIS` | `FIELD_CORE` | `CORE_C` | evidence/readiness package; not agronomic force | YES | NO (`force_eligible=false`) |
| №8 | `CORE_D_RELIEF` | `FIELD_CORE` | `CORE_D` | terrain/spatial fingerprint facet bundle | YES | contextual only |
| №9 | `CORE_E_OPERABILITY` | `FIELD_CORE` | `CORE_E` | operation-specific recurrent/intrinsic field operability | YES | contextual; hard gate only on verified operation-specific impossibility |
| №10 | `MEM_A_ROTATION_PATTERN` | `FIELD_MEMORY` | `MEM_A` | fact-only crop sequence / rotation memory | YES | NO direct force; downstream mechanisms only |
| №11 | `MEM_B_DISEASE` | `FIELD_MEMORY` | `MEM_B` | disease-evidence memory specialization | YES | NO direct force; downstream mechanisms only |
| №12 | `MEM_B_PEST` | `FIELD_MEMORY` | `MEM_B` | pest-evidence memory specialization | YES | NO direct force; downstream mechanisms only |
| №13 | `MEM_B_WEED` | `FIELD_MEMORY` | `MEM_B` | weed-population evidence memory specialization | YES | NO direct force; downstream mechanisms only |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | `FIELD_MEMORY` | `MEM_C` | protection legacy: exposure, carryover readiness, resistance evidence | YES | NO universal persistent force; separate contextual mechanisms |
| №15 | `MEM_D_YIELD_PERFORMANCE` | `FIELD_MEMORY` | `MEM_D` | historical outcome/performance evidence; no future prediction | YES | NO universal force; named contextual mechanisms/tie-break only |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | `FIELD_MEMORY` | `MEM_E` | field-specific causal management-response evidence | YES | NO universal force; intervention-specific contextual mechanism |
No new top-level v1 signal is permitted during assembly. Richness lives in facets.

---

# 3. CANONICAL SIGNAL RECORDS

Each record is the minimum implementation-facing registry surface:

```text
signal_key
macroatom / family
canonical question
ownership / top-level role
facets
input carriers
machine states
methods / parameters
maturity
uncertainty / UNKNOWN
shared lineage
consumers
recalc triggers
Data Gaps
implementation delta
```

## 1. `CORE_A_TEXTURE`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_A`  
**Top-level role:** persistent physical-substrate facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> Який гранулометричний і фізичний субстрат має це поле, та які механічні обмеження підтверджені, підозрюються або залишаються невідомими в конкретно досліджених шарах і просторових ділянках?

### Facets

TEXTURE; BULK_DENSITY_BY_LAYER; PENETRATION; STRUCTURE/CRUSTING; ROOT_OBSERVATION; PROXY; COVERAGE/READINESS

### Input carriers

PSD / sand-silt-clay; USDA/source texture class; bulk density by measured layer; penetrometer profile + moisture condition; root/pit observations; crusting/structure observations; spatial/depth scope; source/assignment provenance.

### Machine states / dispositions

- Texture: `TEXTURE_MEASURED__<USDA_CLASS>`, `TEXTURE_DECLARED__<CLASS>`, `TEXTURE_MODELLED__<CLASS>`, `TEXTURE_CLASS_CONFLICT`, `TEXTURE_UNKNOWN`.
- Bulk density by layer: `BD_BELOW_IDEAL_REFERENCE__<LAYER>`, `BD_WITHIN_SCREENING_RANGE__<LAYER>`, `BD_MAY_AFFECT_ROOT_GROWTH__<LAYER>`, `BD_RESTRICTING_THRESHOLD_EXCEEDED__<LAYER>`, `BD_METHOD_OR_DOMAIN_REVIEW__<LAYER>`, `BD_SOURCE_CONFLICT__<LAYER>`, `BD_UNKNOWN__<LAYER>`.
- Penetration: `PENETRATION_NO_MAJOR_LIMITATION_DETECTED__<OBSERVED_PROFILE>`, `PENETRATION_ELEVATED__<LAYER>`, `PENETRATION_MAJOR_LIMITATION_INDICATED__<LAYER>`, `PENETRATION_EXTREME__<LAYER>`, `PENETRATION_MEASUREMENT_NOT_COMPARABLE`, `PENETRATION_UNKNOWN`.
- Structure/crusting: `CRUSTING_RISK_PROXY`, `CRUSTING_OBSERVED_ONCE`, `CRUSTING_RECURRENT`, `CRUSTING_RECURRENT_WITH_ESTABLISHMENT_LOSS`, `CRUSTING_NOT_OBSERVED_WITH_COVERAGE`, `CRUSTING_UNKNOWN`.
- Root: `ROOT_RESTRICTION_OBSERVED__<LAYER>`, `ROOT_DEFLECTION_OBSERVED__<LAYER>`, `ROOTS_USING_BIOPORES__<LAYER>`, `ROOT_PROFILE_NO_RESTRICTION_OBSERVED__<OBSERVED_SECTION>`, `ROOT_PROFILE_UNKNOWN`.
- Proxy/readiness: `COMPACTION_RISK_PROXY`, `TRAFFIC_PAN_RISK_PROXY`, `STRUCTURAL_LIMITATION_SUSPECTED`, `NO_PROXY_EVIDENCE`; readiness `TEXTURE_ONLY`, `SURFACE_SCREEN_AVAILABLE`, `PHYSICAL_PROFILE_PARTIAL`, `PHYSICAL_PROFILE_ESTABLISHED`, `PHYSICAL_SOURCE_CONFLICT`, `PHYSICAL_CONDITION_UNRESOLVED`.

### Methods / parameters

`CORE_A_TEXTURE_CLASSIFIER@v1`; `CORE_A_BD_BY_TEXTURE@v1`; `CORE_A_BD_FORCE_MAPPING@v1`; `CORE_A_PENETRATION_MAPPING@v1`; `CORE_A_CRUSTING_MAPPING@v1`; facet vocabulary, data ladder and calibration contract. Flat universal BD threshold is retired.

### Maturity

Texture class may be proven/derived only within its method/input scope. BD mapping is texture- and layer-specific; current ГОСПОДАРСТВО-ПІЛОТ physical evidence remains limited by source/assignment conflict. Penetrometer/root states require direct comparable observations. Proxy never proves absence; `NO_PROXY_EVIDENCE ≠ NO_COMPACTION`.

### Uncertainty / UNKNOWN rule

Keep value, assignment, spatial, depth, domain and temporal uncertainty separate. No 0–30 cm → 1 m extrapolation. `ROOT_PROFILE_UNKNOWN` survives whenever deep/root evidence is absent.

### Shared lineage / double counting

Parent lineage `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`. Texture/BD/structure that later feed water or establishment mechanisms remain one shared substrate lineage; raw carrier + derived interpretation must not double-vote.

### Consumers

Direct machine consumer = Contextual Influence Calculus / Router. Decision classes: Crop Selection, Hybrid Selection, Sowing Window, Target Stand, Seeding Rate only after establishment evidence, Tillage, Nutrition Placement, Monitoring/Scouting.

### Recalculation triggers

New/corrected soil source or assignment; new layer BD; new penetrometer/root/structure/crusting evidence; split/merge; method/parameter/mapping/calibration version; source-conflict resolution. Current weather/candidate change does not rewrite persistent CORE_A.

### Data Gaps

No stable DG IDs were assigned in Signal 01. Load-bearing gaps: soil source/field assignment authority, PSD method/depth, layer BD, penetrometer+moisture, root profile, crusting/structure coverage, heterogeneity, coarse fragments, RTK/machine evidence.

### Implementation delta vs live/runtime legacy

Replace current scalar texture/root-access semantics with compound facets. Retire clay/sand shortcut as final authority, flat 1.4/1.75 BD logic and any global `ROOT_ACCESS_OPEN/NO_ROOT_RESTRICTION` without direct evidence. Preserve stable `CORE_A_TEXTURE` identity and shared lineage.

---

## 2. `CORE_B_WATER_BEHAVIOUR`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_02_CORE_B_WATER_BEHAVIOUR_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_B`  
**Top-level role:** persistent water-behaviour facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> Які стійкі або повторювані властивості цього поля визначають, скільки води воно може прийняти, утримати й передати рослині, де ці властивості виміряні, де лише змодельовані або проксі, та наскільки поля господарства відрізняються між собою за доступним evidence?

### Facets

PROFILE_READINESS; STORAGE; RELATIVE_POSITION; OM_BUFFER; CEC_PROXY; WETNESS/DRAINAGE; INFILTRATION/ENTRY; SATELLITE_RESPONSE

### Input carriers

Direct water-retention measurements when available; texture/OM inputs for governed PTF; CEC as supporting proxy; repeated wetness/drainage observations; infiltration/entry evidence; stable multi-year satellite/spatial response; exact reference set and method/domain metadata.

### Machine states / dispositions

- Profile: `WATER_PROFILE_ESTABLISHED`, `WATER_PROFILE_PARTIAL`, `WATER_PROFILE_PROVISIONAL`, `WATER_PROFILE_CONFLICTED`, `WATER_PROFILE_UNRESOLVED`.
- Storage: `DIRECT_STORAGE_MEASURED`, `MODELLED_STORAGE_IN_DOMAIN`, `MODELLED_STORAGE_OUT_OF_DOMAIN`, `STORAGE_UNKNOWN`.
- Relative metric: `VERY_LOW`, `LOW`, `MID`, `HIGH`, `VERY_HIGH`, `UNKNOWN_NOT_COMPARABLE` + separation confidence.
- OM buffer: `OM_BUFFER_VERY_LOW`, `OM_BUFFER_LOW`, `OM_BUFFER_MID`, `OM_BUFFER_HIGH`, `OM_BUFFER_VERY_HIGH`, `OM_BUFFER_UNKNOWN`.
- CEC proxy: `CEC_PROXY_SUPPORTS_LOWER_BUFFER`, `CEC_PROXY_NEUTRAL`, `CEC_PROXY_SUPPORTS_HIGHER_BUFFER`, `CEC_PROXY_CONFLICT`, `CEC_PROXY_UNKNOWN`.
- Wetness: `WETNESS_RECURRENT_CONFIRMED`, `WETNESS_DECLARED`, `NO_WETNESS_RECORDED_WITH_COVERAGE`, `WETNESS_UNKNOWN`.
- Entry/infiltration: `ENTRY_RAPID_PROXY`, `ENTRY_INTERMEDIATE_PROXY`, `ENTRY_SLOW_PROXY`, `RUNOFF_PRONE_PROXY`, `ENTRY_UNKNOWN`.
- Satellite: `SAT_WATER_RESPONSE_HIGH_BUFFER_PROXY`, `SAT_WATER_RESPONSE_MID_PROXY`, `SAT_WATER_RESPONSE_LOW_BUFFER_PROXY`, `SAT_WATER_RESPONSE_CONFLICT`, `SAT_WATER_RESPONSE_UNKNOWN`.

### Methods / parameters

`CB-M01..CB-M12`: direct retention; Saxton–Rawls 2006 PTF; domain guard; plausibility guard; relative-position p20; separation confidence; OM mapping; CEC proxy; infiltration proxy; wetness recurrence; satellite response; source conflict. All boundaries live in Method/Parameter Registry.

### Maturity

Direct retention = PROVEN/PARTIAL by method/coverage. Saxton–Rawls in-domain = PARTIAL/PROVISIONAL_LOCAL; out-of-domain = wrong for that input, not “safe”. OM/CEC/infiltration/satellite carriers are supporting/proxy unless direct evidence upgrades them. Current rain is never persistence evidence.

### Uncertainty / UNKNOWN rule

Explicit domain, source, model and comparison uncertainty. `MODELLED/PROXY ≠ MEASURED`; no universal `1% OM → X mm`, no `CEC≥25 → water high`, no dry-spell constants in persistent CORE_B.

### Shared lineage / double counting

`FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` for texture/OM/CEC/PTF substrate; `FFL_FIELD_WETNESS_BEHAVIOUR` for repeated wetness. If PTF already consumed OM/texture, do not add them again as independent water votes.

### Consumers

Crop Selection; Hybrid/Variety; Target Stand/Seeding; Nutrition; Protection; Tillage/Residue/Operations — only via named mechanisms, never one GOOD/BAD water state.

### Recalculation triggers

New direct retention or substrate evidence; PTF/domain/method change; source/assignment repair; repeated wetness/infiltration/satellite evidence; reference-set/calibration change. Current rainfall/forecast recalculates Layer 2, not persistent CORE_B.

### Data Gaps

No stable DG IDs in Signal 02. Main gaps: direct retention/profile data, PTF applicability, deep-profile coverage, governed wetness/entry evidence, satellite stability contract, method/reference-set authority.

### Implementation delta vs live/runtime legacy

Replace current one-carrier/single-state water output with parallel facets. Remove `CORE_B_COMPOUND_INFORMATION_LOSS`; no current-weather rain-gap state in persistent Field Factor; no hidden water score.

---

## 3. `CORE_C_PH`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Top-level role:** method-aware soil-reaction facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> What is the field's current soil reaction by an explicitly identified pH method, what evidence and assignment support it, and which pH-dependent mechanisms are eligible for contextual activation?

### Facets

PH_H2O_REACTION; PH_KCL; SOURCE/AUTHORITY; METHOD; HISTORY; MECHANISM_READINESS

### Input carriers

pH value + medium/method/procedure; soil:solution ratio where known; depth/date/lab; field assignment; comparable historical records; source conflicts; mechanism-specific companion evidence (carbonate, exchangeable acidity, micronutrients, AI identity).

### Machine states / dispositions

- H2O reaction classes: `PH_H2O_ULTRA_ACID`, `EXTREMELY_ACID`, `VERY_STRONGLY_ACID`, `STRONGLY_ACID`, `MODERATELY_ACID`, `SLIGHTLY_ACID`, `NEUTRAL_REACTION_CLASS`, `SLIGHTLY_ALKALINE`, `MODERATELY_ALKALINE`, `STRONGLY_ALKALINE`, `VERY_STRONGLY_ALKALINE`, `PH_H2O_UNKNOWN`.
- KCl: `PH_KCL_MEASURED`, `PH_KCL_METHOD_INCOMPLETE`, `PH_KCL_UNKNOWN`.
- Source: `PH_SOURCE_SINGLE_CONFIRMED`, `PH_SOURCE_SINGLE_ASSIGNMENT_MODELLED`, `PH_SOURCE_MULTIPLE_CONSISTENT`, `PH_SOURCE_CONFLICT_OPEN`, `PH_SOURCE_UNRESOLVED`.
- Method: `PH_METHOD_COMPLETE`, `PH_METHOD_MEDIUM_KNOWN_PROCEDURE_INCOMPLETE`, `PH_METHOD_UNKNOWN`, `PH_METHOD_CONFLICT`.
- History: `PH_HISTORY_COMPARABLE`, `PH_HISTORY_SHIFT_UP`, `PH_HISTORY_SHIFT_DOWN`, `PH_HISTORY_STABLE`, `PH_HISTORY_NOT_COMPARABLE`, `PH_HISTORY_ABSENT`.
- Readiness: `PH_CONTEXT_READY`, `PH_CONTEXT_PROVISIONAL`, `PH_CONTEXT_REQUIRES_CARBONATE_DATA`, `PH_CONTEXT_REQUIRES_EXCHANGEABLE_ACIDITY`, `PH_CONTEXT_REQUIRES_MICRONUTRIENT_DATA`, `PH_CONTEXT_REQUIRES_CARRYOVER_IDENTITY`, `PH_CONTEXT_SOURCE_CONFLICT`.

### Methods / parameters

`PH-M01..PH-M12`: H2O/KCl measurement, reaction-class map, history rule, source-conflict policy, acidity/alkalinity mappings, P/micronutrient interactions, carryover pH interface, lime prerequisites, carbonate/sodicity follow-up. No fixed H2O↔KCl conversion.

### Maturity

Field-labelled, method-confirmed pH can be PROVEN measurement; incomplete procedure = PARTIAL. Reaction class can be source-supported descriptive classification. Mechanism readiness is separate and may remain provisional/HOLD even when pH itself is measured.

### Uncertainty / UNKNOWN rule

pH alone does not prove Al toxicity, nutrient deficiency, sodicity, lime rate or herbicide carryover. Source conflict remains open; no silent reconciliation.

### Shared lineage / double counting

Soil reaction chemistry lineage; joins acidity/exchange-complex, carbonate/alkalinity, nutrient and substance-specific carryover only inside the named downstream mechanism. Do not issue pH penalty plus model output that already consumed pH.

### Consumers

Crop Selection; Hybrid/Variety when specific tolerance evidence exists; Target Stand/Seeding mostly indirect; Nutrition (major); Protection substance-specific; Tillage/Amendments; normally no direct Operations consumer.

### Recalculation triggers

New/corrected pH observation/method/depth/date/assignment; source conflict resolution; comparable historical record; parameter/method version; local calibration. Current crop/weather does not rewrite the persistent observation.

### Data Gaps

No stable DG IDs in Signal 03. Gaps include source/assignment conflict, exact method/procedure, carbonate/exchangeable acidity where mechanism needs it, micronutrient method, substance identity for carryover, comparable history.

### Implementation delta vs live/runtime legacy

Replace scalar pH state with H2O/KCl/method/source/history/readiness facets. Remove generic pH `CAPACITY/LIMITATION` language and pH-alone causal conclusions.

---

## 4. `CORE_C_BASE_SATURATION`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_04_CORE_C_BASE_SATURATION_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Top-level role:** exchange-complex evidence facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> What is the method-specific capacity and composition of this field's soil exchange complex, what evidence supports those measurements and their assignment, and which exchange-complex mechanisms are eligible for contextual activation?

### Facets

CEC; CATION_SHARES; RELATIVE_SHARE_DESCRIPTORS; SODICITY/ESP; METHOD; SOURCE

### Input carriers

CEC/ECEC + method/denominator; exchangeable Ca/Mg/K/Na/H/Al; source-native percentages; salts/carbonates/method applicability; depth/date/source/field assignment; QC sums.

### Machine states / dispositions

- CEC: `CEC_MEASURED_METHOD_COMPLETE`, `CEC_MEASURED_METHOD_INCOMPLETE`, `CEC_SOURCE_REPORTED`, `CEC_UNKNOWN`, `CEC_SOURCE_CONFLICT`; optional `CEC_RELATIVE_VERY_LOW`, `CEC_RELATIVE_LOW`, `CEC_RELATIVE_MID`, `CEC_RELATIVE_HIGH`, `CEC_RELATIVE_VERY_HIGH` + separation confidence.
- Shares are reported values: `CA_SHARE_REPORTED(value)`, `MG_SHARE_REPORTED(value)`, `K_SHARE_REPORTED(value)`, `NA_SHARE_REPORTED(value)`, `H_SHARE_REPORTED(value)`, `AL_SHARE_REPORTED(value)`; optional farm-relative flags `CA_SHARE_HIGH_RELATIVE`, `MG_SHARE_LOW_RELATIVE`, `K_SHARE_LOW_RELATIVE`, `NA_SHARE_HIGH_RELATIVE` are display/filter descriptors only.
- Sodicity only with valid method: `ESP_MEASURED`, `ESP_BELOW_GENERAL_SODIC_THRESHOLD`, `ESP_ELEVATED`, `ESP_HIGH`, `ESP_VERY_HIGH`, `ESP_EXTREME`; otherwise `NA_SHARE_SOURCE_REPORTED`.
- Method: `EXCHANGE_METHOD_COMPLETE`, `EXCHANGE_METHOD_PARTIAL`, `EXCHANGE_METHOD_UNKNOWN`, `EXCHANGE_METHOD_CARBONATE_INTERFERENCE_RISK`, `EXCHANGE_METHOD_CONFLICT`.
- Source: `EXCHANGE_SOURCE_SINGLE_CONFIRMED`, `EXCHANGE_SOURCE_SINGLE_ASSIGNMENT_MODELLED`, `EXCHANGE_SOURCE_MULTIPLE_CONSISTENT`, `EXCHANGE_SOURCE_CONFLICT_OPEN`.

### Methods / parameters

`BS-M01..BS-M13`: CEC/ECEC method, cation-share semantics, total-base-saturation, QC, conflict policy, carbonate/salt gate, ESP contract, sodium→structure, CEC→retention, K–Mg, acidity exchange complex, relative groups. Universal BCSR targets are forbidden.

### Maturity

Raw cations/CEC can be measured facts only when method and assignment are known. Share descriptors never equal nutrient sufficiency. ESP/sodicity requires a valid denominator/method; source-reported Na% alone is not ESP.

### Uncertainty / UNKNOWN rule

Method denominator, carbonate interference and source assignment remain explicit. No `CA_EXCESS`, `MG_DEFICIENCY`, `K_DEFICIENCY` or `SODIC` label from shares without mechanism-specific evidence.

### Shared lineage / double counting

CEC may be shared with CORE_B; K/Mg/Ca interpretations share nutrient/exchange lineage; pH/acidity and Na/structure are mechanism-specific. Same CEC input cannot vote once as “capacity” and again inside water/nutrient mechanisms.

### Consumers

Nutrition (main); Crop Selection for confirmed load-bearing exchange constraints; Hybrid/Variety indirectly; Seeding/Target Stand indirectly; Tillage/Amendments; CORE_B reads CEC only as shared proxy/context.

### Recalculation triggers

New/corrected exchange observation/method/denominator; source/assignment adjudication; carbonate/salt evidence; relative reference-set change; parameter/method/calibration version.

### Data Gaps

No stable DG IDs in Signal 04. Gaps: exact CEC/ECEC method, denominator, carbonate/salt interference, valid ESP, raw cation observations, source reconciliation, nutrient-specific interpretation.

### Implementation delta vs live/runtime legacy

Retire universal `Ca≥85`, `Mg<8`, `Na>5` decision logic and ideal BCSR targets. Replace scalar “calcium dominance” semantics with independent method/source/CEC/share/ESP facets.

---

## 5. `CORE_C_ORGANIC_MATTER`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_05_CORE_C_ORGANIC_MATTER_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Top-level role:** method-aware OM/SOC evidence facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> What method-specific organic matter / organic carbon property has been established for this field, with what provenance, source authority, comparability and uncertainty, and which organic-matter-dependent mechanisms are eligible for contextual activation?

### Facets

ANALYTE_IDENTITY; MEASUREMENT; SOURCE; RELATIVE_POSITION; HISTORY; MODEL_APPLICABILITY; MECHANISM_READINESS

### Input carriers

Source-native OM/SOM/SOC/humus/LOI value; exact method/calibration/conversion; depth/date/lab; assignment; comparable historical records; model domain; reference set.

### Machine states / dispositions

- Analyte: `OM_ANALYTE_SOC`, `OM_ANALYTE_SOM`, `OM_ANALYTE_HUMUS`, `OM_ANALYTE_LOI`, `OM_ANALYTE_METHOD_DEFINED`, `OM_ANALYTE_UNKNOWN`.
- Value: `OM_VALUE_MEASURED_METHOD_COMPLETE`, `OM_VALUE_MEASURED_METHOD_PARTIAL`, `OM_VALUE_SOURCE_REPORTED`, `OM_VALUE_DECLARED`, `OM_VALUE_UNKNOWN`.
- Source: `OM_SOURCE_SINGLE_CONFIRMED`, `OM_SOURCE_SINGLE_ASSIGNMENT_MODELLED`, `OM_SOURCE_MULTIPLE_CONSISTENT`, `OM_SOURCE_CONFLICT_OPEN`, `OM_SOURCE_UNRESOLVED`.
- Relative: `OM_RELATIVE_VERY_LOW`, `OM_RELATIVE_LOW`, `OM_RELATIVE_MID`, `OM_RELATIVE_HIGH`, `OM_RELATIVE_VERY_HIGH` + rank/reference/separation.
- History: `OM_HISTORY_ABSENT`, `OM_PAIR_DELTA_POSITIVE`, `OM_PAIR_DELTA_NEGATIVE`, `OM_PAIR_DELTA_NEAR_ZERO`, `OM_TREND_UP`, `OM_TREND_DOWN`, `OM_TREND_STABLE`, `OM_HISTORY_NOT_COMPARABLE`.
- Model: `OM_MODEL_IN_DOMAIN`, `OM_MODEL_OUT_OF_DOMAIN`, `OM_MODEL_DOMAIN_UNKNOWN`, including named model-specific state such as `SR2006_OM_OUT_OF_DOMAIN`.
- Readiness: `OM_WATER_CONTEXT_READY`, `OM_WATER_CONTEXT_PROVISIONAL`, `OM_CEC_CONTEXT_READY`, `OM_STRUCTURE_CONTEXT_REQUIRES_EVIDENCE`, `OM_MINERALIZATION_CONTEXT_PROVISIONAL`, `OM_PESTICIDE_CONTEXT_REQUIRES_AI`.

### Methods / parameters

`OM-M01..OM-M16`: analyte semantics, dry combustion/wet oxidation/LOI, SOC↔SOM conversion, conflicts, relative groups, separation, pair/trend comparability, water/CEC/structure/mineralization/pesticide interfaces, model-domain gate.

### Maturity

Direct measurement can be PROVEN only with analyte+method+assignment. Current owner workbook may be partial if method incomplete. Trend requires comparable methods/depths and more than a casual pair. PTF/model applicability remains explicit.

### Uncertainty / UNKNOWN rule

OM/SOC/humus/LOI are not silently interchangeable. No universal 1.724/2.0 conversion, no universal OM 2/3/4% decision bands, no universal water coefficient.

### Shared lineage / double counting

OM feeds `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` and CEC/water/mineralization/substance-specific mechanisms. If OM is already inside a PTF/model, do not add separate OM force to the same causal question.

### Consumers

Water/Crop/Hybrid/Seeding through named mechanisms; Nutrition; Protection only substance-specific; Tillage/Residue; Field Rating/MEM_D stays separate and cannot be boosted directly by OM.

### Recalculation triggers

New/corrected analyte/method/depth/assignment; comparable historical observation; source conflict resolution; model/domain/method parameter version; reference-set/calibration change.

### Data Gaps

No stable DG IDs in Signal 05. Gaps: analyte/method identity, SOC↔SOM conversion authority where needed, source assignment, comparable historical pairs, model-domain applicability, substance-specific pesticide relation.

### Implementation delta vs live/runtime legacy

Replace current scalar OM threshold state with method/source/history/model/readiness facets; remove 2/3/4% universal capacity semantics and universal conversion/water claims.

---

## 6. `CORE_C_NUTRIENT_SUPPLY`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Top-level role:** independent method-specific nutrient facets  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> For each nutrient facet, what soil-test observation is available, by what exact method, depth, sampling/analytical procedure and source, is that method applicable to this soil/sample, and does the observation cross a governed method-specific LOW boundary?

### Facets

Mandatory top-level facets `P`, `K`, `Mg`, `S`; optional micronutrients only with method/crop applicability; nitrate/N is not a normal persistent v1 facet.

### Input carriers

Per-analyte observation with extraction method, analytical finish, sample handling, reporting basis/unit, depth, pH/carbonate applicability, regional/crop calibration, date/source/assignment.

### Machine states / dispositions

Each nutrient facet independently uses exactly:
- `LOW_BY_METHOD`
- `NOT_LOW_BY_METHOD`
- `UNKNOWN_BY_METHOD`

Optional metadata: `METHOD_COMPLETE`, `METHOD_PARTIAL`, `METHOD_NOT_APPLICABLE`, `SOURCE_CONFLICT`, `FRESHNESS_LIMITED`, `DEPTH_MISMATCH`, `ASSIGNMENT_MODELLED`.

`UNKNOWN_BY_METHOD` reasons include `METHOD_UNKNOWN`, `METHOD_NOT_APPLICABLE`, `DEPTH_NOT_APPLICABLE`, `SOURCE_CONFLICT_CRITICAL`, `IMPORT_DEFECT`, `STALE_DYNAMIC_TEST`, `NO_VALID_THRESHOLD`.
`NOT_LOW_BY_METHOD` is `NEUTRAL`, never `SUPPORTS/CAPACITY`; `LOW_BY_METHOD` is persistent `NEUTRAL / MECHANISM_READY`, not deficiency proof.

### Methods / parameters

`NUT-M01..M04`; `NUT-P01..P05`; `NUT-K01..K03`; `NUT-MG01..MG02`; `NUT-S01..S03`; `NUT-ZN01..ZN02`; `NUT-B01`; `NUT-MICRO01`; `NUT-FRESH01`; `NUT-CAL01`. Every threshold must carry method, depth, applicability, authority, maturity, version and source refs.

### Maturity

Method-specific observation can only carry the state allowed by its exact method/applicability. `NOT_LOW` is neutral. Sulfur/nitrate freshness is analyte-specific. Method absent or inappropriate ⇒ `UNKNOWN_BY_METHOD`, not guessed adequacy.

### Uncertainty / UNKNOWN rule

No aggregate nutrient score. No cross-method comparison as if values were equivalent. Missing extraction method/depth/applicability remains load-bearing UNKNOWN.

### Shared lineage / double counting

One nutrient mechanism = one causal voice. Direct Mg/K/P tests must not be duplicated by base-saturation or other proxies. pH/method applicability is context to the same interpretation, not an extra vote.

### Consumers

Nutrition primary; Crop Selection only for strong crop-specific constraints/tensions; Hybrid/Variety and Seeding only with real mechanism; Protection only through genuine nutrition×health mechanism; Tillage/Placement for depth/stratification contexts.

### Recalculation triggers

New/corrected nutrient observation; method/depth/source/assignment/freshness change; pH/applicability evidence; threshold/method/calibration version. Current weather does not turn a persistent soil-test state into another state.

### Data Gaps

No stable DG IDs in Signal 06. Critical named gaps include exact owner P/K/Mg/S methods, P Olsen runtime mismatch, K/Mg method, S method/freshness, micronutrient method completeness, threshold authority/local calibration.

### Implementation delta vs live/runtime legacy

Replace any aggregate nutrient state with independent P/K/Mg/S facets. Preserve method metadata end-to-end; method mismatch/conflict becomes UNKNOWN/HOLD. Remove “adequate/supports” inference from not-low observations.

---

## 7. `CORE_C_SOIL_ANALYSIS`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_07_CORE_C_SOIL_ANALYSIS_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_C`  
**Top-level role:** evidence/readiness package; not agronomic force  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO (`force_eligible=false`)

### Canonical question

> Does this field have a traceable, method-identified, spatially and temporally scoped soil-analysis evidence package whose individual observations may be safely consumed by Field Factor and downstream mechanisms, and where are the unresolved conflicts, held observations and acquisition tasks?

### Facets

PRESENCE; SAMPLE_IDENTITY; SUBJECT/FIELD_ASSIGNMENT; SOURCE; METHOD; DEPTH; DATE/FRESHNESS; INTEGRITY; CONFLICT; PACKAGE_DISPOSITION; PER-CONSUMER_READINESS

### Input carriers

Canonical soil observations + raw source references; sample/protocol identity; provider vs sampled subject vs target farm/field assignment; methods; units/schema parity; depth/date; chain of custody; source conflicts/adjudications; consumer requirements.

### Machine states / dispositions

- Presence: `SOIL_PACKAGE_ABSENT`, `SOIL_PACKAGE_PRESENT`.
- Sample: `SAMPLE_ID_VERIFIED`, `SAMPLE_ID_PRESENT`, `SAMPLE_ID_CONFLICT`, `SAMPLE_ID_UNKNOWN`.
- Assignment: `FIELD_ASSIGNMENT_VERIFIED`, `FIELD_ASSIGNMENT_IMPORTED_EXACT`, `FIELD_ASSIGNMENT_DECLARED`, `FIELD_ASSIGNMENT_MODELLED`, `FIELD_ASSIGNMENT_EXTERNAL_PROXY`, `FIELD_ASSIGNMENT_CONFLICTED`, `FIELD_ASSIGNMENT_UNKNOWN`.
- Source: `SOURCE_IDENTITY_VERIFIED`, `SOURCE_IDENTITY_PARTIAL`, `SOURCE_IDENTITY_OVERWRITTEN`, `SOURCE_IDENTITY_CONFLICTED`, `SOURCE_IDENTITY_UNKNOWN`.
- Method: `METHOD_COMPLETE`, `METHOD_PARTIAL`, `METHOD_NOT_APPLICABLE`, `METHOD_CONFLICTED`, `METHOD_UNKNOWN`.
- Depth: `DEPTH_VERIFIED`, `DEPTH_DECLARED`, `DEPTH_PARTIAL`, `DEPTH_CONFLICTED`, `DEPTH_UNKNOWN`.
- Date/freshness: `DATE_VERIFIED`, `DATE_IMPORTED`, `DATE_DECLARED`, `DATE_UNKNOWN`; `FRESHNESS_CURRENT`, `FRESHNESS_LIMITED`, `FRESHNESS_EXPIRED_FOR_CONSUMER`, `FRESHNESS_NOT_APPLICABLE`, `FRESHNESS_UNKNOWN`.
- Integrity: `UNIT_PASS`, `UNIT_HOLD`, `ANALYTE_IDENTITY_PASS`, `ANALYTE_IDENTITY_HOLD`, `SCHEMA_PARITY_PASS`, `SCHEMA_PARITY_PARTIAL`, `SCHEMA_PARITY_HOLD`.
- Conflict: `NO_OPEN_CONFLICT`, `SOURCE_CONFLICT_OPEN`, `OBSERVATION_CONFLICT_OPEN`, `METHOD_CONFLICT_OPEN`.
- Package: `PRESENT_VERIFIED`, `PRESENT_PARTIAL`, `CONFLICTED`, `INTEGRITY_HOLD`, `ABSENT`.

### Methods / parameters

`SA-M01..SA-M18`; named gates: `GATE_SAMPLE_IDENTITY`, `GATE_FIELD_ASSIGNMENT`, `GATE_METHOD_IDENTITY`, `GATE_UNIT_INTEGRITY`, `GATE_SCHEMA_PARITY`, `GATE_SOURCE_CONFLICT`, `GATE_CONSUMER_APPLICABILITY`. No completeness score.

### Maturity

This is readiness/integrity, not agronomic direction. One corrupt P channel may HOLD only affected P consumer while valid pH/OM remain usable. Readiness is per analyte/consumer, not global package percentage.

### Uncertainty / UNKNOWN rule

Every missing/contradictory identity, method, unit, depth, assignment or freshness condition stays explicit. Conflicting sources are not averaged. Package always exists conceptually even if `ABSENT`.

### Shared lineage / double counting

Readiness itself is not a causal vote. One raw soil observation may feed several consumers through the same observation identity/conflict; no duplicated evidence atoms.

### Consumers

Field Factor soil facets (`CORE_C_PH`, `BASE_SATURATION`, `ORGANIC_MATTER`, `NUTRIENT_SUPPLY`, `CORE_B` proxy) and any downstream decision that declares a soil observation requirement. Per-consumer release/HOLD only.

### Recalculation triggers

New/changed soil package, sample/assignment/source/method/unit/schema/depth/date/freshness, conflict/adjudication, release/supersession, consumer requirement change.

### Data Gaps

`DG-SA-01..DG-SA-10` including sample/source identity, assignment, method schema, schema parity, K/Mg/S method owner surface and controlled release gaps.

### Implementation delta vs live/runtime legacy

Replace flat soil input assumptions with canonical evidence package and per-analyte disposition. Add structured Data Gaps, source/adjudication, method/schema integrity and consumer-specific HOLD. Never emit `SOIL_GOOD/BAD` or a completeness score.

---

## 8. `CORE_D_RELIEF`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_D`  
**Top-level role:** terrain/spatial fingerprint facet bundle  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual only

### Canonical question

> What is the field's spatially bound, source-aware terrain structure across relevant scales, what parts are measured, derived, declared or proxy, and which terrain-dependent mechanisms are eligible for contextual activation?

### Facets

GEOMETRY_AUTHORITY; ELEVATION_SOURCE; SLOPE_DISTRIBUTION; ASPECT; TOPO_POSITION; CURVATURE/FLOW/TWI/DEPRESSION; HETEROGENEITY; MODEL_STATUS; RELATIVE_PER-METRIC GROUPS

### Input carriers

Authoritative field geometry; CRS/vertical datum; RTK/machine/DEM/declared elevation; conditioned DEM; slope/aspect/TPI at multiple physical scales; curvature, flow accumulation, TWI, depression candidates; processing/resolution/version.

### Machine states / dispositions

- Geometry: `GEOMETRY_VERIFIED`, `GEOMETRY_IMPORTED_ASSIGNMENT_EXACT`, `GEOMETRY_ASSIGNMENT_MODELLED`, `GEOMETRY_CONFLICTED`, `GEOMETRY_UNKNOWN`.
- Elevation: `ELEVATION_RTK_PREMIUM`, `ELEVATION_MACHINE_PREMIUM`, `ELEVATION_DEM_STANDARD`, `ELEVATION_DECLARED`, `ELEVATION_PROXY`, `ELEVATION_UNKNOWN`.
- Slope: `SLOPE_DISTRIBUTION_AVAILABLE`, `SLOPE_DECLARED_RANGE_ONLY`, `SLOPE_UNKNOWN`.
- Aspect: `ASPECT_DISTRIBUTION_AVAILABLE`, `ASPECT_DECLARED_ONLY`, `ASPECT_HETEROGENEOUS`, `ASPECT_INACTIVE_FLAT`, `ASPECT_UNKNOWN`.
- Position: `TOPO_POSITION_AVAILABLE`, `TOPO_POSITION_PROXY`, `TOPO_POSITION_UNKNOWN`.
- Hydrological terrain proxies: `FLOW_CONVERGENCE_PROXY_AVAILABLE`, `FLOW_PATH_PROXY_AVAILABLE`, `TWI_PROXY_AVAILABLE`, `DEPRESSION_PROXY_AVAILABLE`, `HYDRO_TERRAIN_UNKNOWN`.
- Model status: `TERRAIN_MODEL_IN_DOMAIN`, `TERRAIN_MODEL_RESOLUTION_LIMITED`, `TERRAIN_MODEL_IDENTITY_CONFLICT`, `TERRAIN_MODEL_PROCESSING_CONFLICT`.
- 5-group positions are per metric only, never a whole-field `CORE_D_RELIEF=VERY_HIGH`.

### Methods / parameters

`REL-M01..REL-M22`: geometry authority, elevation ladder, CRS/datum, resampling/conditioning/flow, slope/aspect, robust range, TPI scales, curvature, accumulation/TWI/depressions, heterogeneity, relative groups/separation, premium gates/concordance/readiness. Global slope >3% agronomic rule retired.

### Maturity

Geometry identity is prerequisite. RTK/machine = premium if QC passes; DEM = standard/derived; TWI/flow/depression = proxy at stated resolution. A geometry identity conflict ceilings/holds downstream terrain interpretation.

### Uncertainty / UNKNOWN rule

No DEM authority before field geometry authority. TWI ≠ measured water; depression proxy ≠ confirmed ponding; aspect is circular and can be inactive on flat areas. Resolution/method uncertainty stays visible.

### Shared lineage / double counting

Terrain hydrology can feed CORE_B/CORE_E but slope/TWI/flow/depression manifestations of one terrain-water mechanism cannot become separate votes. Derived model output and its own inputs share lineage.

### Consumers

CORE_B/Water; Crop Selection; Hybrid/Variety; Seeding/Target Stand; Nutrition; Protection only named mechanisms; Tillage; Operations/CORE_E.

### Recalculation triggers

Geometry/elevation authority or processing version; new RTK/machine/DEM; split/merge; method/scale/parameter change; source conflict resolution. Current weather does not rewrite terrain.

### Data Gaps

`DG-REL-01..DG-REL-07`: geometry authority/identity, elevation source/quality, CRS/datum, terrain processing, premium data, concordance and acquisition gaps.

### Implementation delta vs live/runtime legacy

Replace live `EROSION_EXPOSED/RELIEF_CALM` whole-field binary state and slope>3% shortcut with source-aware terrain facets. Add multi-scale TPI/flow/TWI/depression/heterogeneity and machine shared-lineage contract.

---

## 9. `CORE_E_OPERABILITY`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_09_CORE_E_OPERABILITY_2026-08-25.md`  
**Macroatom / family:** `FIELD_CORE / CORE_E`  
**Top-level role:** operation-specific recurrent/intrinsic field operability  
**Compound facets:** `YES`  
**Persistent force eligibility:** contextual; hard gate only on verified operation-specific impossibility

### Canonical question

> What intrinsic or recurrent field-caused physical constraints on access and execution have been established for this Field, for which operation classes do they apply, with what evidence, coverage, recurrence and uncertainty, and under which current contexts do they become active?

### Facets

ENTRY_ACCESS; HEADLAND_CONSTRAINT; GEOMETRY_CONSTRAINT; OBSTACLE_CONSTRAINT; WET_TRAFFICABILITY_PATTERN; IMPASSABILITY_PATTERN; OPERATION_DELAY_PATTERN; POST_RAIN_ENTRY_LAG; OPERATION_SCOPE; CAUSE_ATTRIBUTION; COVERAGE

### Input carriers

Access points/usable widths/bridges/gates/culverts; headland/geometry/obstacles; operation events with attempt/completion/cause; coverage; repeated wet-entry/impassability evidence; telemetry; declared structured fallback; relevant terrain/water/structure proxies.

### Machine states / dispositions

- Entry: `ENTRY_CONSTRAINT_CONFIRMED`, `ENTRY_CONSTRAINT_DECLARED`, `ENTRY_CONSTRAINT_CANDIDATE`, `ENTRY_NO_CONSTRAINT_OBSERVED_WITH_COVERAGE`, `ENTRY_UNKNOWN`.
- Headland: `HEADLAND_GEOMETRY_AVAILABLE`, `HEADLAND_CONSTRAINT_CONFIRMED`, `HEADLAND_CONSTRAINT_DECLARED`, `HEADLAND_CONSTRAINT_CANDIDATE`, `HEADLAND_UNKNOWN`.
- Geometry: `GEOMETRY_CONSTRAINT_CONFIRMED`, `GEOMETRY_CONSTRAINT_DERIVED`, `GEOMETRY_CONSTRAINT_UNKNOWN`.
- Obstacle: `PERMANENT_OBSTACLE_CONFIRMED`, `OBSTACLE_DECLARED`, `OBSTACLE_CANDIDATE`, `OBSTACLE_UNKNOWN`.
- Wet trafficability: `WET_TRAFFICABILITY_RECURRENT_CONFIRMED`, `WET_TRAFFICABILITY_RECURRENT_OBSERVED`, `WET_TRAFFICABILITY_DECLARED`, `WET_TRAFFICABILITY_CANDIDATE`, `NO_RECURRENT_WET_LIMITATION_OBSERVED_WITH_COVERAGE`, `WET_TRAFFICABILITY_UNKNOWN`.
- Impassability: `RECURRENT_IMPASSABILITY_CONFIRMED`, `RECURRENT_IMPASSABILITY_OBSERVED`, `ISOLATED_IMPASSABILITY_EVENT`, `DECLARED_IMPASSABILITY`, `IMPASSABILITY_UNKNOWN`.
- Delay per operation: `FIELD_DELAY_RECURRENT_CONFIRMED`, `FIELD_DELAY_RECURRENT_OBSERVED`, `FIELD_DELAY_DECLARED`, `FIELD_DELAY_ISOLATED`, `NO_FIELD_DELAY_OBSERVED_WITH_COVERAGE`, `FIELD_DELAY_UNKNOWN`.
- Entry lag: `ENTRY_LAG_DISTRIBUTION_AVAILABLE`, `ENTRY_LAG_RELATIVE_VERY_LOW`, `ENTRY_LAG_RELATIVE_LOW`, `ENTRY_LAG_RELATIVE_MID`, `ENTRY_LAG_RELATIVE_HIGH`, `ENTRY_LAG_RELATIVE_VERY_HIGH`, `ENTRY_LAG_UNKNOWN` + reference/machine/operation/separation metadata.

### Methods / parameters

`OPE-M01..OPE-M24`: operation/cause taxonomy, access/headland/geometry/obstacle, event+coverage+recurrence, wet trafficability/impassability/delay/lag, declared fallback, terrain/machinery/current-wetness interfaces, relative groups, calibration, force, lifecycle.

### Maturity

Direct verified permanent physical constraint can be PROVEN/HIGH evidence without recurrence. Declared = PARTIAL/PROVISIONAL_LOCAL. Terrain/spatial candidate = DERIVED/PROXY with force ceiling. One operation event ≠ recurrent state. No negative record without coverage = UNKNOWN.

### Uncertainty / UNKNOWN rule

Current ГОСПОДАРСТВО-ПІЛОТ 21/21 remains UNKNOWN absent authoritative access/operation/telemetry evidence. “Field difficult” is invalid. Farm/resource/contractor/economic delays are not CORE_E. Current wetness belongs Layer 2.

### Shared lineage / double counting

CORE_D→CORE_E and CORE_B→CORE_E proxies are evidence carriers to one operability mechanism, not extra penalties. Generic delay cannot stack on its known cause; one obstacle may have many consumer bindings but one causal identity.

### Consumers

Field Factor canonical input service; Context Router mechanisms `ENTRY_FEASIBILITY`, `HEADLAND_TURNING_CONSTRAINT`, `WET_TRAFFICABILITY_CONTEXT`, `FIELD_CAUSED_TIMING_TENSION`, `OBSTACLE_EXECUTION_CONSTRAINT`, `GEOMETRY_EXECUTION_CONSTRAINT`, `OPERABILITY_ZONE_CANDIDATE`; downstream sowing/tillage/protection/harvest/operations as operation-specific consumers.

### Recalculation triggers

Access/obstacle/geometry/drainage physical change; new operation logs/telemetry/repeated wet-entry evidence; split/merge; accepted calibration; declared review/update. NOT current rain/forecast/crop/machinery availability/labour/contractor/fuel/market.

### Data Gaps

`DG-OPE-01..DG-OPE-09`: access registry, obstacle registry, operation log, cause codes, coverage, wet trafficability, telemetry, geometry authority, declared fallback.

### Implementation delta vs live/runtime legacy

Add the 16th top-level signal; live `SIGNAL_KEYS` has only 15. Add CORE_E input/service shape and always emit UNKNOWN+Data Gaps when evidence absent. Do not backfill from seasonal dates or CORE_D intuition.

---

## 10. `MEM_A_ROTATION_PATTERN`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_A`  
**Top-level role:** fact-only crop sequence / rotation memory  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO direct force; downstream mechanisms only

### Canonical question

> What crop episodes are actually known for each calendar season of this Field, which years remain unknown, what stable crop/family/host-group sequence descriptors can be derived without agronomic judgement, and which facts are safe to hand to downstream rotation mechanisms?

### Facets

HISTORY_AVAILABILITY; CALENDAR_SEQUENCE; PREDECESSOR; CROP_IDENTITY; BOTANICAL_FAMILY; HOST_GROUPS; COUNTS/SHARES/DIVERSITY DESCRIPTORS; REPEATS/RUNS/TRANSITIONS; CROP/FAMILY/HOST RETURN_INTERVALS; COVERAGE/SPLIT-MERGE

### Input carriers

Calendar-complete field history with explicit unknown/fallow/multi-episode slots; canonical crop IDs; botanical family; mechanism-specific host-group memberships; crop roles; field lineage.

### Machine states / dispositions

- History: `ROTATION_HISTORY_COMPLETE_FOR_WINDOW`, `ROTATION_HISTORY_PARTIAL`, `ROTATION_HISTORY_MINIMAL`, `ROTATION_HISTORY_UNKNOWN`.
- Sequence: `SEQUENCE_OBSERVED`, `SEQUENCE_PARTIAL`, `SEQUENCE_UNKNOWN`.
- Predecessor: `PREDECESSOR_KNOWN_CROP`, `PREDECESSOR_CONFIRMED_FALLOW`, `PREDECESSOR_MULTI_EPISODE`, `PREDECESSOR_UNKNOWN_YEAR`.
- Crop ID: `CROP_ID_VERIFIED`, `CROP_ID_PARTIAL`, `CROP_RAW_ONLY`, `CROP_ID_UNKNOWN`.
- Family: `FAMILY_MAPPING_COMPLETE`, `FAMILY_MAPPING_PARTIAL`, `FAMILY_MAPPING_UNKNOWN`.
- Repeats: `CROP_REPEAT_EVENTS_PRESENT`, `NO_CROP_REPEAT_EVENTS_OBSERVED_WITH_COVERAGE`, `CROP_REPEAT_UNKNOWN`; same three for FAMILY.
- Return interval per entity: `RETURN_INTERVAL_EXACT`, `RETURN_INTERVAL_CENSORED`, `RETURN_INTERVAL_NOT_OBSERVED`, `RETURN_INTERVAL_UNKNOWN`.

### Methods / parameters

`ROT-M01..ROT-M27`: calendar slots, crop episode role/identity, unknown/predecessor semantics, family/host mappings, counts/shares/Shannon/effective numbers, repeats/runs/transitions, return intervals/censoring/last-known/rolling windows, coverage, split/merge, mechanism-readiness.

### Maturity

Facts/descriptors mature with calendar coverage and identity mapping. Unknown years explicitly censor predecessor/return conclusions. Shannon/effective crop numbers remain descriptors, never agronomic quality.

### Uncertainty / UNKNOWN rule

`UNKNOWN_YEAR` is real evidence state. Immediate predecessor ≠ nearest known predecessor. Host group is mechanism-specific, not simply botanical family. No “diverse=good” or “narrow=bad”.

### Shared lineage / double counting

Crop repeat, short return interval and concentration derived from the same sequence cannot double-vote. Host continuity and biological recurrence may share the same historical crop slots; downstream registry chooses one causal voice per mechanism.

### Consumers

Context Router mechanisms: `IMMEDIATE_PREDECESSOR_COMPATIBILITY`, `RETURN_INTERVAL_PRESSURE`, `BOTANICAL_FAMILY_RECURRENCE_CONTEXT`, `HOST_CONTINUITY_PRESSURE`, `ROTATION_CONCENTRATION_CONTEXT`, `ROTATION_UNKNOWN_GATE`; Rotation/Crop Selection and later disease/protection consumers through named mechanisms.

### Recalculation triggers

History correction/addition; crop/family/host identity change; window/coverage/method version; split/merge. Current weather/current crop candidate changes downstream interpretation only.

### Data Gaps

`DG-ROT-01..DG-ROT-06`: botanical-family authority, host-group registry, unknown-year semantics, crop role, split/merge lineage, history coverage.

### Implementation delta vs live/runtime legacy

Retire runtime `NARROW/DIVERSE` agronomic states and any `DIVERSE→SUPPORTS` / `NARROW→CONSTRAINS`. Emit exact descriptors/facets, explicit unknown slots, family/host groups and censored return intervals.

---

## 11. `MEM_B_DISEASE`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Top-level role:** disease-evidence memory specialization  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO direct force; downstream mechanisms only

### Canonical question

> For each canonical disease object relevant to this Field, what positive, negative-with-coverage, unresolved, modelled or proxy evidence exists by season, crop, phase and spatial scope; what recurrence can be established without denominator fraud; and what evidence may safely feed downstream disease mechanisms?

### Facets

OBSERVATION; CANONICAL_IDENTITY; COVERAGE; DIAGNOSTIC; RECURRENCE; HOST/CROP/PHASE; SPATIAL_SCOPE; MODELLED/PROXY; RECENCY; PROVENANCE/UNCERTAINTY

### Input carriers

Raw disease events; canonical harmful-object/pathogen identity; crop/host/phase/date; scouting method/coverage; incidence/severity/source ordinal as distinct carriers; diagnostic/lab result; spatial scope; model/proxy evidence.

### Machine states / dispositions

- Observation: `OBSERVED`, `RECURRENT_OBSERVED`, `NO_POSITIVE_RECORD`, `NOT_OBSERVED_WITH_COVERAGE`, `MODELLED_PRESSURE_PRESENT`, `PROXY_PRESSURE_PRESENT`, `UNKNOWN` (parallel observed+modelled allowed).
- Identity: `CANONICAL_ID_VERIFIED`, `CANONICAL_ID_MATCHED`, `GROUP_LEVEL_MATCH`, `IDENTITY_AMBIGUOUS`, `RAW_LABEL_ONLY`, `IDENTITY_CONFLICTED`.
- Coverage: `COVERAGE_CONFIRMED`, `COVERAGE_PARTIAL`, `COVERAGE_TARGETED_ZONE_ONLY`, `COVERAGE_UNKNOWN`.
- Diagnostic: `VISUAL_FIELD_DIAGNOSIS`, `LAB_CONFIRMED`, `PATHOGEN_DETECTED_ONLY`, `DIAGNOSTIC_AMBIGUOUS`, `DIAGNOSTIC_CONFLICT`.
- Recurrence: `SINGLE_POSITIVE_SEASON`, `MULTIPLE_POSITIVE_SEASONS`, `RECURRENCE_CENSORED_BY_IDENTITY`, `RECURRENCE_CENSORED_BY_HOST_MAPPING`, `RECURRENCE_CENSORED_BY_HISTORY`.

### Methods / parameters

`DIS-M01..DIS-M29`: event/identity/ambiguity/host, scouting+negative coverage, zero/missing semantics, incidence/severity/ordinal, event summary/recurrence denominators/recency/spatial/diagnostics, model/proxy separation, lineage/calibration/split-merge/gaps. Generic meanStar≥3 & share≥40% rule retired.

### Maturity

Direct positives can be observed evidence; recurrence requires distinct relevant seasons and valid identity/host context. `NOT_OBSERVED_WITH_COVERAGE` can be real negative evidence only within its method/scope. Modelled/proxy remains labelled and does not become observed.

### Uncertainty / UNKNOWN rule

No row ≠ absence; zero ≠ negative without source semantics; incidence ≠ severity ≠ source-native star. Raw disease name can be ambiguous/homonymous.

### Shared lineage / double counting

Observation → recurrence/model pressure is one disease lineage per object/mechanism. Host continuity from MEM_A and disease recurrence from MEM_B must not become two copies of the same causal story when they use the same seasons.

### Consumers

`DISEASE_RECURRENCE_PRESSURE`, `CURRENT_DISEASE_ACTIVATION`, `HYBRID_DISEASE_RESISTANCE_MATCH`, `PROTECTION_DISEASE_CONTEXT`, `DISEASE_SCOUTING_PRIORITY`; Crop/Hybrid/Protection/Scouting only through those named mechanisms.

### Recalculation triggers

New/corrected disease/scouting/coverage/diagnostic event; canonical object/host identity; spatial/phase/date; model/proxy version; split/merge/calibration. Current weather changes current activation, not persistent history.

### Data Gaps

`DG-DIS-01..DG-DIS-10`: object join/homonyms, star/zero semantics, scouting coverage/date/phase/spatial scope, host registry, duplicate slots, scouting input service.

### Implementation delta vs live/runtime legacy

Replace generic biological mean-star/recurring-pressure state with disease-specific evidence facets. Preserve raw events; add canonical identity, coverage and negative-evidence semantics; do not direct `CONSTRAINS` from memory.

---

## 12. `MEM_B_PEST`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Top-level role:** pest-evidence memory specialization  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO direct force; downstream mechanisms only

### Canonical question

> Який canonical pest реально був зафіксований на полі, у якій life stage, на якій культурі/фазі, яким sampling method, у якій sampling unit і spatial scope; де зафіксована лише injury, де лише trap/migration signal, що повторювалось у relevant host seasons, а що є modelled/proxy pressure — без перетворення відсутності запису на “шкідника не було” і без перенесення economic threshold у persistent memory?

### Facets

OBSERVATION; PRESSURE; IDENTITY/TYPE; LIFE_STAGE; ABUNDANCE/COUNT; INJURY; TRAP; SAMPLING_METHOD/UNIT; MIGRATION/RESIDENCY; HOST/CROP/PHASE; COVERAGE; BENEFICIAL_CONTEXT; SPATIAL/RECURRENCE

### Input carriers

Pest observations with canonical identity/type; life stage; count/density + sampling unit/method; crop/phase; injury; trap/lure/operability/exposure; migration/regional signals; scouting coverage; beneficial observations; spatial scope.

### Machine states / dispositions

- Observation: `OBSERVED`, `RECURRENT_OBSERVED`, `NO_POSITIVE_RECORD`, `NOT_OBSERVED_WITH_COVERAGE`, `UNKNOWN`.
- Pressure: `MODELLED_PRESSURE_PRESENT`, `PROXY_PRESSURE_PRESENT`, `REGIONAL_MIGRATION_SIGNAL`, `TRAP_DETECTION_PRESENT`.
- Identity: `CANONICAL_ID_VERIFIED`, `CANONICAL_ID_MATCHED`, `GROUP_LEVEL_MATCH`, `IDENTITY_AMBIGUOUS`, `RAW_LABEL_ONLY`, `TYPE_MISMATCH`, `IDENTITY_CONFLICTED`.
- Stage: `STAGE_KNOWN`, `STAGE_MIXED`, `STAGE_MODELLED`, `STAGE_UNKNOWN`.
- Count: `ABUNDANCE_MEASURED`, `COUNT_PRESENT_METHOD_INCOMPLETE`, `SOURCE_ORDINAL_ONLY`, `ABUNDANCE_UNKNOWN`.
- Injury: `INJURY_OBSERVED_PEST_CONFIRMED`, `INJURY_OBSERVED_PEST_PROBABLE`, `INJURY_OBSERVED_CAUSE_UNKNOWN`, `NO_INJURY_OBSERVED_WITH_COVERAGE`, `INJURY_UNKNOWN`.
- Trap: `TRAP_DETECTION`, `TRAP_ZERO_VALID`, `TRAP_ZERO_INVALID`, `TRAP_OPERABILITY_UNKNOWN`, `TRAP_NOT_DEPLOYED`.

### Methods / parameters

`PST-M01..PST-M32`: pest identity/type/stage, scouting/sampling units and methods, traps/lure/operability/exposure/negative evidence, injury, source stars, recurrence/host denominator, migration/model/proxy, beneficials, economic-threshold interface, calibration/lineage/gaps. Generic meanStar/share rule retired.

### Maturity

Trap catch is not field infestation; regional migration is proxy; one count is not recurrent. Negative evidence requires the right method + coverage. Economic/action threshold stays current Layer 2.

### Uncertainty / UNKNOWN rule

Trap zero without operability is invalid; no row ≠ absence; star ≠ count/density/injury. Generic “aphids/thrips” may remain group-level/ambiguous. Canonical type mismatch must reroute, not be silently accepted.

### Shared lineage / double counting

One pest observation may feed abundance/injury/recurrence, but those are not independent votes if same event underlies them. Beneficial context is parallel and does not arithmetically subtract pest memory.

### Consumers

`PEST_CURRENT_ABUNDANCE_PRESSURE`, `PEST_HISTORICAL_RECURRENCE_CONTEXT`, `PEST_MIGRATION_ALERT`, `PEST_INJURY_PRESSURE`, `BIOLOGICAL_CONTROL_BUFFER`, `SOIL_PEST_ESTABLISHMENT_PRESSURE`; Protection/Scouting/Crop/Hybrid by named mechanism.

### Recalculation triggers

New/corrected pest/scouting/trap/injury event; identity/type/stage/method/coverage; host mapping; regional/model/proxy evidence; split/merge/calibration. Current threshold/weather only affects current mechanism.

### Data Gaps

`DG-PST-01..DG-PST-13`, including canonical object join/type mismatch, aphid/thrips identity, life stage, sampling method/unit, star/zero semantics, coverage/trap/injury, host/phase. Current `Вовчок` PEST contamination must reroute canonical broomrape to WEED.

### Implementation delta vs live/runtime legacy

Replace generic bio pressure runtime with pest-specialized carriers; add life stage/sampling/trap/injury/type mismatch/coverage. `Вовчок` canonical broomrape must not remain PEST. No direct threshold/treatment verdict.

---

## 13. `MEM_B_WEED`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_B`  
**Top-level role:** weed-population evidence memory specialization  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO direct force; downstream mechanisms only

### Canonical question

> Які canonical weed objects реально спостерігались на полі, у які роки, культури й фази, у якій щільності/покритті/frequency та spatial pattern; які emergence/seed-return/persistence patterns реально повторювались; де є тільки above-ground population, де окреме evidence про seedbank чи perennial propagules, а де лише modelled/proxy pressure — без змішування weed abundance з herbicide history, treatment efficacy або resistance selection pressure?

### Facets

OBSERVATION; PRESSURE; CANONICAL_IDENTITY; AGRONOMIC_ROLE; ABOVE_GROUND_POPULATION; GROWTH_STAGE/COHORT; DENSITY/COVER/FREQUENCY/PATCH; SEEDBANK; PERSISTENCE/PERENNIAL_PROPAGULES; REPRODUCTION/SEED_RETURN; POST_TREATMENT_SURVIVAL; RESISTANCE_SEAM; COVERAGE/RECURRENCE/SPATIAL

### Input carriers

Weed observations with canonical identity + agronomic role; crop/volunteer link; stage/date/cohort; density/cover/frequency/quadrat method; patch geometry; seed set/return; seedbank measurements/proxies; perennial propagules; linked post-treatment survival; coverage.

### Machine states / dispositions

- Observation: `OBSERVED`, `RECURRENT_OBSERVED`, `NO_POSITIVE_RECORD`, `NOT_OBSERVED_ABOVE_GROUND_WITH_COVERAGE`, `UNKNOWN`.
- Pressure: `MODELLED_PRESSURE_PRESENT`, `PROXY_PRESSURE_PRESENT`, `MODELLED_SEEDBANK_PRESENT`, `SEEDBANK_PROXY_PRESENT`.
- Population: `ABOVE_GROUND_POPULATION_OBSERVED`, `ABOVE_GROUND_DENSITY_MEASURED`, `COVER_MEASURED`, `FREQUENCY_MEASURED`, `PATCH_MAPPED`, `ABOVE_GROUND_QUANTITY_UNKNOWN`.
- Seedbank: `SEEDBANK_SEED_COUNT_MEASURED`, `SEEDBANK_GERMINATION_ASSAY`, `SEEDBANK_MODELLED`, `SEEDBANK_PROXY`, `SEEDBANK_UNKNOWN`.
- Persistence: `ANNUAL_SEED_PERSISTENCE_CONTEXT`, `VEGETATIVE_PERENNIAL_CONTEXT`, `MIXED_PERSISTENCE_CONTEXT`, `PARASITIC_SEED_CONTEXT`, `PERSISTENCE_MODE_UNKNOWN`.
- Reproduction: `SEED_SET_OBSERVED`, `SEED_RETURN_OBSERVED`, `SEED_RETURN_PROXY`, `REPRODUCTIVE_ESCAPE_UNKNOWN`.
- Resistance seam: `POST_TREATMENT_SURVIVAL_OBSERVED`, `RESISTANCE_EVIDENCE_NONE`, `RESISTANCE_PATTERN_SUSPECTED`, `RESISTANCE_CONFIRMATION_EXTERNAL` (last two handed to MEM_C governance).

### Methods / parameters

`WED-M01..WED-M32`: event/identity/role/volunteer/parasitic role, stage/cohort, density/cover/frequency/patch, seed set/return, seedbank methods/proxy, perennial persistence, coverage/zero/recurrence, source star, survival/failure/resistance handoff, calibration/lineage/gaps.

### Maturity

Above-ground observation does not establish seedbank. Seedbank model/proxy stays separate. Post-treatment survival is an observation; resistance suspicion/confirmation requires MEM_C evidence path. Negative above-ground evidence requires coverage.

### Uncertainty / UNKNOWN rule

0 emerged weeds ≠ zero seedbank. Density ≠ cover ≠ frequency ≠ patch area. Volunteer crop role is separate from biological identity. Broomrape is parasitic WEED. No record ≠ weed-free.

### Shared lineage / double counting

Above-ground population, seed return, seedbank and persistence can be related but must not become duplicate votes without a named mechanism. Survival is evidence carrier; resistance interpretation belongs one MEM_C mechanism. Product/MoA history stays MEM_C.

### Consumers

`CURRENT_WEED_COMPETITION_PRESSURE`, `WEED_EMERGENCE_RECURRENCE_CONTEXT`, `SEEDBANK_PERSISTENCE_CONTEXT`, `PERENNIAL_PATCH_PERSISTENCE`, `VOLUNTEER_CONTROL_CONTEXT`, `PARASITIC_WEED_HOST_PRESSURE`, `HERBICIDE_RESPONSE_ANOMALY`, `WEED_RESISTANCE_SELECTION_PRESSURE`; Protection/Rotation/Crop/Scouting through named mechanisms.

### Recalculation triggers

New/corrected weed observation/coverage/identity/role/stage/spatial or seedbank/persistence/reproduction evidence; linked treatment survival; split/merge/calibration. Current treatment/weather does not rewrite historical observation.

### Data Gaps

`DG-WED-01..DG-WED-16`: object/alias/group identity, role/volunteer, stage/date, method/unit/star/zero/coverage, patches, seedbank, persistence, survival, resistance evidence.

### Implementation delta vs live/runtime legacy

Replace generic biological pressure with weed-specific population/seedbank/persistence/spatial carriers. Preserve broomrape as WEED; add volunteer role and survival→MEM_C seam. No weed-pressure score or direct resistance inference.

---

## 14. `MEM_C_HERBICIDE_MOA_LEGACY`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_C`  
**Top-level role:** protection legacy: exposure, carryover readiness, resistance evidence  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO universal persistent force; separate contextual mechanisms

### Canonical question

> For this Field, what herbicide application events are historically supported, which canonical active ingredients and MoA groups they contained, what selection-pressure exposure pattern can be established, what carryover questions are currently assessable versus HOLD/UNKNOWN, and what weed-specific resistance evidence exists independently of exposure frequency?

### Facets

APPLICATION_HISTORY; AI_EXPOSURE; MOA_EXPOSURE; SEASON_EXPOSURE; REPEATED_MOA_EXPOSURE; CONSECUTIVE_MOA_EXPOSURE; WEED_LINKED_SELECTION_PRESSURE; EXPOSURE_COVERAGE; CARRYOVER_READINESS; RESISTANCE_EVIDENCE

### Input carriers

Application events; canonical product identity; accepted product→composition assertions; canonical active-ingredient IDs; AI→current HRAC claims + versioned legacy crosswalk; application count/season/date/rate/spatial scope; weed survival link; resistance tests/declarations; AI-specific carryover parameters + soil/weather/candidate context.

### Machine states / dispositions

- Selection persistent facets are listed above; descriptive state may be `REPEATED_SELECTION_PRESSURE_MARKER` with explicit parameter and maturity.
- Carryover readiness: `CARRYOVER_READY_AI_SPECIFIC`, `CARRYOVER_PARTIAL`, `CARRYOVER_GROUP_FALLBACK_ONLY`, `CARRYOVER_HOLD_MISSING_DATE`, `CARRYOVER_HOLD_MISSING_RATE`, `CARRYOVER_HOLD_AI_UNKNOWN`, `CARRYOVER_HOLD_SOIL_CONTEXT`, `CARRYOVER_HOLD_MODEL_UNAVAILABLE`, `CARRYOVER_INACTIVE_EXPIRED`, `UNKNOWN`.
- Resistance epistemic ladder: `NO_RESISTANCE_EVIDENCE`, `RESISTANCE_PATTERN_SUSPECTED`, `RESISTANCE_EXPERT_DECLARED`, `RESISTANCE_BIOASSAY_CONFIRMED`, `RESISTANCE_GENETIC_CONFIRMED`, `RESISTANCE_EVIDENCE_CONFLICTED`, `UNKNOWN`.
- Coverage: `APPLICATION_HISTORY_COMPLETE`, `APPLICATION_HISTORY_PARTIAL`, `PRODUCT_IDENTITY_PARTIAL`, `COMPOSITION_PARTIAL`, `AI_IDENTITY_PARTIAL`, `MOA_MAPPING_PARTIAL`, `APPLICATION_TIMING_UNKNOWN`, `SPATIAL_SCOPE_UNKNOWN`.
- Cross-resistance is separate evidence (`CROSS_RESISTANCE_CONFIRMED`, `CROSS_RESISTANCE_SUSPECTED`, `UNKNOWN`), never automatic.

### Methods / parameters

`MEMC-M01..MEMC-M34`. Explicit parameter `PARAM.MEMC.REPEATED_MOA_SEASONS@v1 = 3`, status `PROVISIONAL_LOCAL`, meaning only a descriptive repeated seasonal MoA exposure marker. Legacy HRAC crosswalk is versioned normalization, not scientific inference.

### Maturity

Selection exposure can be valid season-level memory even when exact date is missing. Exact carryover requires AI/date/rate/soil/weather/candidate; missing date/rate ⇒ HOLD. Repeated MoA exposure ≠ resistance. Resistance confirmation requires independent assay/genetic/accepted evidence; expert declaration remains separate.

### Uncertainty / UNKNOWN rule

Product ≠ AI; composition conflict remains conflict; no brand guessing. No exact AI rate without compatible field dose/composition. `NO_RESISTANCE_EVIDENCE ≠ SUSCEPTIBLE/SAFE`. Missing history cannot prove no exposure.

### Shared lineage / double counting

One application → product→AI→MoA hierarchy = one selection exposure lineage, not three votes. Two AIs same MoA produce one group-level MoA voice. Repeated exposure and resistance suspicion must not duplicate the same selection evidence. Carryover and selection may both use one application because mechanisms differ. If carryover model consumes pH/OM/weather, those inputs do not re-enter as extra carryover penalties.

### Consumers

`WEED_SELECTION_PRESSURE_HISTORY`, `RESISTANCE_SUSPICION`, `RESISTANCE_CONFIRMED_CONSTRAINT`, `CARRYOVER_PLANTBACK`, `CARRYOVER_GROUP_FALLBACK`; Rotation/Crop Selection/Protection as current consumers. MEM_B_WEED supplies weed/survival evidence; MEM_E owns causal management response.

### Recalculation triggers

New application; product/composition/AI/AI→HRAC/crosswalk repair/version; date/rate/geometry recovered; survival/resistance evidence; carryover observation; split/merge; adjudication/calibration. Current weather may activate current carryover/Protection model but does not rewrite historical exposure.

### Data Gaps

`DG-MEMC-01..DG-MEMC-15`: product/composition/AI/HRAC/crosswalk, dates/rates/phase/geometry, repeated-MoA parameter governance, source carryover semantics, AI residual params, historical weather input, survivor link, resistance registry.

### Implementation delta vs live/runtime legacy

Current runtime is too shallow: conflates selection/carryover, bypasses canonical product→AI, lacks dates/rates/resistance/spatial/coverage and parallel facets; current 3+ marker is hidden. Preserve exposure but remove `MOA_ROTATED→SUPPORTS` and do not infer resistance.

---

## 15. `MEM_D_YIELD_PERFORMANCE`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_D`  
**Top-level role:** historical outcome/performance evidence; no future prediction  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO universal force; named contextual mechanisms/tie-break only

### Canonical question

> Given validated historical yield observations, what relative performance descriptors can be calculated for this Field, against which exact crop×year×farm reference observations, with what sample support, uncertainty and rank stability, and which descriptors may be consumed by named downstream mechanisms without implying future yield?

### Facets

OBSERVATION_READINESS; PEER/REFERENCE_SET; ANNUAL_INDEX; GENERAL_RELATIVE_INDEX; CROP_SPECIFIC_INDEX; RAW_YIELD_CV; RELATIVE_INDEX_CV; OBSERVED_MIN/MAX; ROBUST_HINGES; ANCHOR_POSITION; REFERENCE_SEPARATION; RANK/5-GROUP; BOOTSTRAP/RANK_INTERVAL; SEPARATION_CONFIDENCE; SAMPLE_MATURITY; HISTORICAL_STRESS; FIELD_RATING_FIREWALL

### Input carriers

Validated yield observations with source/basis/moisture/harvested area/crop ID; exact crop×year×farm peer sets and membership/version; annual relative indices; field lineage; historical weather classifier only if external/no yield leakage; separate Field Rating carrier.

### Machine states / dispositions

- History: `YIELD_HISTORY_PRESENT`, `YIELD_HISTORY_PARTIAL`, `YIELD_HISTORY_CONFLICTED`, `YIELD_HISTORY_ABSENT`.
- General: `GENERAL_RELATIVE_INDEX_AVAILABLE`, `GENERAL_RELATIVE_INDEX_PROVISIONAL`, `GENERAL_RELATIVE_INDEX_UNKNOWN`.
- Crop-specific: `CROP_SINGLE_OBSERVATION`, `CROP_DESCRIPTOR_EXPLORATORY`, `CROP_DESCRIPTOR_PROVISIONAL`, `CROP_DESCRIPTOR_SUPPORTED`, `CROP_DESCRIPTOR_UNKNOWN`.
- Anchor: `BELOW_LOCAL_LOW_ANCHOR`, `BETWEEN_LOCAL_ANCHORS`, `ABOVE_LOCAL_HIGH_ANCHOR`, `ANCHOR_POSITION_UNKNOWN`.
- Reference separation: `BELOW_REFERENCE_BAND`, `WITHIN_REFERENCE_BAND`, `ABOVE_REFERENCE_BAND`, `REFERENCE_SEPARATION_UNKNOWN`.
- Relative point group: `VERY_LOW`, `LOW`, `MID`, `HIGH`, `VERY_HIGH`, `RELATIVE_GROUP_UNKNOWN`.
- Tail: `OBSERVED_MIN_AVAILABLE`, `OBSERVED_MAX_AVAILABLE`, `HINGES_AVAILABLE`, `TAIL_DESCRIPTOR_PROVISIONAL`, `TAIL_DESCRIPTOR_UNKNOWN`.
- Stress: `STRESS_RESPONSE_AVAILABLE`, `STRESS_RESPONSE_EXPLORATORY`, `STRESS_RESPONSE_UNRESOLVED`.

### Methods / parameters

`MEMD-M01..MEMD-M30`. Explicit PROVISIONAL_LOCAL params: anchors 0.727/1.070; bootstrap 5000 reps/90%; group boundaries .20/.40/.60/.80; separation spans .10/.20/.35/.50; history-supported n=5; peer-supported n=5; hinge n=5. Exact peer membership/version required; inclusive median canonical with leave-one-out sensitivity audit.

### Maturity

General/crop-specific descriptors expose sample support. Rank may be displayable while separation confidence is low. `CV_RAW ≠ CV_INDEX`. Observed min/max are historical extrema, not biological floor/ceiling. DRY_YEAR_DELTA/stress response stays unresolved until independent historical weather classifier is validated.

### Uncertainty / UNKNOWN rule

NO YIELD PREDICTION. Missing yield ≠ zero. Crop identity/basis/partial harvest/source quality conflicts can HOLD observations. Field Rating 20/20 remains separate; unknown rating lineage may overlap yield and therefore cannot be combined.

### Shared lineage / double counting

General/crop indices, CV_INDEX, min/max, hinges, anchor, rank/group and bootstrap all derive from annual-index lineage and are not independent votes. Stress delta = annual indices + weather classifier, not second independent performance vote. MEM_E using same yield outcomes shares `SHARED_OUTCOME_LINEAGE`.

### Consumers

Named mechanisms `CROP_SPECIFIC_HISTORICAL_FIT`, `DOWNSIDE_HISTORY_CONTEXT`, `RELATIVE_STABILITY_CONTEXT`, `HISTORICAL_STRESS_RESPONSE_CONTEXT` (only when classifier valid); may serve bounded comparator/tie-break after gates, never candidate admission or future yield estimate.

### Recalculation triggers

New/corrected yield/source/basis/harvested area/crop identity; peer/reference population or membership changes; field split/merge; method/parameter/calibration; validated historical weather classifier. Current weather is not a trigger. Reference-set changes may recalc all affected fields.

### Data Gaps

`DG-MEMD-01..DG-MEMD-11`: yield source method, moisture basis, harvested area, monitor cleaning, crop ID, peer regime, exceptions, Rating scale, historical weather classifier, field lineage, second-farm validation.

### Implementation delta vs live/runtime legacy

Replace live `LOCAL_PERFORMANCE_TYPICAL/HIGH/LOW` single state with multi-facet bundle. Canonical crop IDs, exact peer sets, maturity, self-inclusion sensitivity, raw vs index CV, neutral observed extrema, bootstrap/rank separation, Rating firewall and unresolved stress classifier required.

---

## 16. `MEM_E_MANAGEMENT_RESPONSE`

**Source contract:** `FIELD_FACTOR_V1_SIGNAL_16_MEM_E_MANAGEMENT_RESPONSE_2026-08-25.md`  
**Macroatom / family:** `FIELD_MEMORY / MEM_E`  
**Top-level role:** field-specific causal management-response evidence  
**Compound facets:** `YES`  
**Persistent force eligibility:** NO universal force; intervention-specific contextual mechanism

### Canonical question

> Яку response конкретного поля на конкретну, точно ідентифіковану management intervention можна причинно встановити відносно конкретного comparator/counterfactual, у якому crop/soil/weather/spatial context, з яким effect estimate та uncertainty — і де наявна історія дозволяє бачити лише association або confounded bundle?

### Facets

HISTORY_READINESS; CAUSAL_QUESTION; INTERVENTION/COMPARATOR; TREATMENT_ASSIGNMENT/EXPOSURE; EXPERIMENTAL_UNIT; DESIGN/COUNTERFACTUAL_READINESS; OUTCOME; CONFOUNDERS/EFFECT_MODIFIERS; EPISTEMIC_STATE; EFFECT_STATE; UNCERTAINTY/MATERIALITY; DECLARED_RESPONSE; SHARED_OUTCOME_LINEAGE

### Input carriers

Exactly identified management action/treatment + comparator; treatment assignment/compliance; experimental units/blocks/buffers; repeated comparable context or quasi-experimental design; validated outcomes (yield/stand/biological/soil etc. separate); confounders/effect modifiers; expert declaration where applicable; source/field lineage.

### Machine states / dispositions

- History: `MANAGEMENT_HISTORY_PRESENT`, `MANAGEMENT_HISTORY_PARTIAL`, `MANAGEMENT_HISTORY_UNKNOWN`.
- Contrast: `CONTROLLED_CONTRAST_READY`, `QUASI_EXPERIMENTAL_CONTRAST_READY`, `REPEATED_COMPARABLE_CONTEXT_READY`, `CONTRAST_INCOMPLETE`, `NO_VALID_COUNTERFACTUAL`.
- Epistemic: `RANDOMIZED_RESPONSE_ESTIMATE`, `CONTROLLED_RESPONSE_ESTIMATE`, `QUASI_CAUSAL_RESPONSE_ESTIMATE`, `REPEATED_LOCAL_RESPONSE_PATTERN`, `DECLARED_MANAGEMENT_RESPONSE`, `ASSOCIATION_ONLY`, `UNRESOLVED_CONFOUNDED`, `UNKNOWN`.
- Effect per outcome/contrast: `POSITIVE_RESPONSE_ESTIMATE`, `NEGATIVE_RESPONSE_ESTIMATE`, `NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION`, `INCONCLUSIVE_RESPONSE_ESTIMATE`, `HETEROGENEOUS_RESPONSE`.
These are not one global field state and not a severity ladder.

### Methods / parameters

`MRE-M01..MRE-M34`: causal question/intervention/comparator/bundle, assignment/exposure, experimental unit/randomization/blocking/replication/interference, controlled/paired/split/repeated/quasi/DiD/target-trial, confounders/effect modifiers, outcome-quality carriers, estimate/uncertainty/materiality, declared response, lineage/split-merge/calibration/gaps. No universal `MIN_N=5`; design-specific params only.

### Maturity

Randomized/blocked/paired controlled designs can support strongest local causal evidence when valid; controlled/quasi/repeated routes carry design-appropriate confidence. Ordinary annual history is `ASSOCIATION_ONLY` or `UNRESOLVED_CONFOUNDED`. Declared expert response is legal but explicitly separate from trial-derived response.

### Uncertainty / UNKNOWN rule

Action history ≠ response; outcome after action ≠ caused by action; one strip ≠ replication; yield-monitor points ≠ independent replicates; p>0.05 ≠ no response. Bundled intervention only licenses bundle response unless component effect identified. Historical effect ≠ next-year prediction.

### Shared lineage / double counting

Yield or other outcome shared with MEM_D remains same outcome evidence lineage; MEM_E adds causal question/design, not a second observation. MEM_B/MEM_C application/survival events may be inputs but derived response does not duplicate them. Weather/soil/terrain can be effect modifiers without becoming duplicate treatment-response votes.

### Consumers

Named local mechanisms: `NUTRIENT_RESPONSE_LOCAL`, `SEEDING_RESPONSE_LOCAL`, `TILLAGE_RESPONSE_LOCAL`, `PROTECTION_RESPONSE_LOCAL`, `AMENDMENT_RESPONSE_LOCAL`, `CONDITIONAL_RESPONSE_ROUTER`; downstream decision layer may use only the intervention/context for which causal contract is valid.

### Recalculation triggers

New/corrected trial/contrast/intervention/comparator/outcome/assignment/experimental-unit evidence; confounder/effect-modifier data; declared response; method/materiality parameter; split/merge; calibration. Current weather may change applicability of a historical response, not rewrite its estimate.

### Data Gaps

`DG-MRE-01..DG-MRE-14`, including intervention identity, causal question, comparator, design/experimental unit, assignment/exposure, outcomes, confounders/effect modifiers, uncertainty/materiality and shared lineage. Current ГОСПОДАРСТВО-ПІЛОТ can honestly remain 21/21 `UNRESOLVED_CONFOUNDED`.

### Implementation delta vs live/runtime legacy

Keep current refusal to infer response from ordinary history, but replace one unresolved state with structured readiness/contrast/epistemic/effect facets and reason codes. Add experiment/contrast carriers, declared response route and shared outcome lineage with MEM_D.

---

# 4. CROSS-SIGNAL SHARED-LINEAGE REGISTRY — ASSEMBLY VIEW

This section does not replace the future dedicated Shared Lineage Registry. It records the obligations that must survive implementation.

| Shared causal family | Carriers/signals | One-voice rule |
|---|---|---|
| Soil substrate / resource buffering | `CORE_A` texture/BD/structure; `CORE_B` PTF/storage; `CORE_C_OM`; CEC proxy | If a model already consumes texture/OM/CEC, its output and those same inputs do not re-enter as independent votes for the same water/resource mechanism. |
| Soil reaction / exchange / nutrient interpretation | `CORE_C_PH`, `BASE_SATURATION`, `NUTRIENT_SUPPLY`, `SOIL_ANALYSIS` | Readiness is not a causal vote. pH/CEC/shares/nutrient observation are separate facts; the named mechanism decides which are inputs. No BCSR duplicate nutrient voice. |
| Terrain → water / operability | `CORE_D`, `CORE_B`, `CORE_E` | Slope/TWI/flow/depression and wet-entry evidence may describe one terrain-water/trafficability mechanism. Do not stack terrain proxy + derived water proxy + operability candidate as independent penalties. |
| Rotation sequence | `MEM_A` repeat, concentration, family, return interval, host continuity | Same calendar crop sequence can produce several descriptors; they are views/inputs, not independent causal penalties. |
| Biological memory | `MEM_A` host continuity + `MEM_B_DISEASE/PEST/WEED` recurrence | Host history and biological recurrence can be distinct facts but one downstream disease/pest/weed mechanism gets one voice for a single causal pathway. |
| Product → AI → MoA | `MEM_C` | Product, active ingredient and HRAC are hierarchy levels of one application exposure. Never three selection-pressure votes. |
| Weed survival → resistance | `MEM_B_WEED` + `MEM_C` | Survival is observation; resistance suspicion/confirmation is derived/independent evidence. One resistance mechanism. |
| Carryover model inputs | `MEM_C` + `CORE_C_PH/OM` + Weather | If AI-specific carryover model already consumes pH/OM/weather, do not add separate pH/OM/dry-weather carryover penalties. |
| Historical yield descriptors | `MEM_D` general/crop index, CV_INDEX, tails, anchors, rank/group, bootstrap | These derive from annual-index observations and are not independent performance votes. |
| Outcome → management response | `MEM_D` + `MEM_E` | Same yield/stand/soil outcome remains one observation lineage. MEM_E adds causal contrast/design; it does not create a duplicate outcome fact. |

Machine requirement for the later dedicated registry:

```text
shared_lineage_id          = global causal family
shared_lineage_instance_id = field/subject × family
```

Do not merge carriers merely because they share lineage; lineage prevents duplicate causal voice, not factual separation.

---

# 5. METHOD / PARAMETER DEBT THAT MUST NOT HIDE IN IMPLEMENTATION

The Final Signal Registry intentionally does not normalize all methods into one new maturity dialect. Contract-native statuses remain authoritative until the next registry.

Load-bearing parameter debt already named by contracts includes:

- `CORE_A`: texture-specific BD and penetration mappings; no flat universal BD threshold.
- `CORE_B`: Saxton–Rawls domain guard; OM/CEC/infiltration/satellite mappings; relative groups/separation.
- `CORE_C_PH`: pH method/class/force interfaces; no fixed H2O↔KCl conversion.
- `CORE_C_BASE_SATURATION`: no universal Ca/Mg/Na or BCSR target thresholds.
- `CORE_C_OM`: no universal 2/3/4% OM bands, conversion factor or water coefficient.
- `CORE_C_NUTRIENT_SUPPLY`: every LOW boundary is method/depth/applicability-specific.
- `CORE_D`: terrain algorithms/resolution/scales; slope>3% runtime marker retired.
- `CORE_E`: no universal width/headland/slope/delay thresholds in persistent state.
- `MEM_A/B`: no generic recurrence/diversity severity threshold in persistent memory.
- `MEM_C`: `PARAM.MEMC.REPEATED_MOA_SEASONS@v1 = 3`, explicitly `PROVISIONAL_LOCAL` and descriptive only.
- `MEM_D`: local anchors/bootstrap/group/separation/sample thresholds are explicit, versioned `PROVISIONAL_LOCAL` parameters.
- `MEM_E`: no universal `MIN_N=5`; method/design owns its evidence floor.

Next registry must give every load-bearing transformation/threshold:

```text
method_id / parameter_id
value / unit where numeric
scope / applicability
authority
maturity
version / effective date
source_refs
validation plan
```

---

# 6. ANTI-PROMOTION AUDIT — TOKENS THAT MUST NOT BECOME CANONICAL STATES

During mechanical extraction, several strings appear in contracts only as **forbidden examples, retired runtime semantics or anti-patterns**. They are explicitly excluded from the final registry as decision-bearing states:

```text
GOOD_DRAINAGE = SAFE
CA_EXCESS
MG_DEFICIENCY
K_DEFICIENCY
SODIC                # from unqualified share alone
SOIL_GOOD
SOIL_BAD
SOIL_80_PERCENT_COMPLETE
RETURN_INTERVAL_GOOD
NARROW → CONSTRAINS
DIVERSE → SUPPORTS
MOA_ROTATED → SUPPORTS
ROOT_ACCESS_OPEN      # without direct root evidence
NO_ROOT_RESTRICTION   # without scoped observation
RELIEF_CALM
EROSION_EXPOSED       # legacy whole-field binary state
LOCAL_PERFORMANCE_HIGH / LOW / TYPICAL  # legacy MEM_D compression
MIN_N = 5             # universal MEM_E rule
```

Likewise, the generic persistent vocabulary in live runtime such as `CAPACITY / LIMITATION / SUPPORTS / CONSTRAINS` is not promoted as the new 16-contract semantic model. Contextual mechanisms own Force/Gate/UNKNOWN.


---

# 7. LIVE IMPLEMENTATION DELTA — SYSTEM VIEW

Verified live runtime at assembly still reflects the older implementation surface.

## 7.1 Registry identity

```text
live runtime SIGNAL_KEYS = 15
final v1 signal keys     = 16
new required key         = CORE_E_OPERABILITY
```

## 7.2 Structural runtime changes required later

1. General signal container must support compound facets instead of forcing one substantive state.
2. Each facet needs provenance, method/parameter refs, maturity, confidence/uncertainty, spatial/depth/time scope and unresolved reasons.
3. `CORE_C_SOIL_ANALYSIS` must be evidence/readiness (`force_eligible=false`), not an agronomic score.
4. MEM_B must be three specializations sharing one epistemic spine, not one generic star/recurrence algorithm.
5. MEM_C must split exposure/selection, carryover and resistance evidence.
6. MEM_D must preserve statistical descriptors/uncertainty instead of one general performance state.
7. MEM_E must preserve honest unresolved-confounded output while adding causal-design facets.
8. Stable signal identity remains `field identity + signal_key`; changing facet/state/method version must not create a new signal identity.
9. Shared lineage must be machine-readable before contextual comparator can safely arbitrate related forces.
10. Current weather/candidate/commercial state must not mutate persistent Field Factor.

## 7.3 What is deliberately NOT authorized by this document

```text
NO runtime code changes
NO ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculation
NO Contextual Mechanism Registry implementation
NO Screen 03 work
NO downstream consumer rule changes
NO Method/Parameter values invented to fill gaps
```

---

# 8. MODELLED / PROXY / UNKNOWN ASSEMBLY RULE

Until the dedicated cross-system register is built, every facet implementation must preserve an origin/maturity distinction equivalent to:

```text
MEASURED / OBSERVED
DERIVED
MODELLED
PROXY
DECLARED
UNKNOWN / UNRESOLVED
CONFLICTED / HOLD where applicable
```

This is not a new universal enum forced onto source contracts. It is the cross-system minimum semantic distinction required to prevent model laundering.

Rules:

- proxy/modelled evidence may be decision-relevant with provenance/confidence;
- it does not become measured truth;
- it does not hard-BLOCK by default absent an explicit gate contract;
- conflict is never averaged into a cleaner value;
- missing evidence does not generate a safe/neutral state by default;
- a consumer may HOLD on one load-bearing unknown while other independent facets remain usable.

---

# 9. RECALCULATION / LIFECYCLE ASSEMBLY RULE

Persistent Field Factor recalculates when its factual evidence, identity, method/parameter version, field lineage or accepted local calibration changes.

It does **not** recalc merely because:

```text
current weather changed
forecast changed
candidate crop/hybrid changed
commercial availability changed
price changed
supplier changed
```

Those affect Layer 2 or commerce.

Locked later lifecycle:

```text
RECALCULATE
→ CANDIDATE
→ DELTA vs CURRENT
→ HUMAN CONFIRM
→ CURRENT
→ prior CURRENT = SNAPSHOT
```

Override must preserve:

```text
computed state
override/effective state
reason
author
version
RESET path
```

Raw evidence is never overwritten.

---

# 10. REGISTRY CENSUS / CONTRADICTION AUDIT

## 10.1 Key census

Expected keys: 16. Found: 16. Duplicate top-level semantic keys: 0.

```text
CORE_A_TEXTURE
CORE_B_WATER_BEHAVIOUR
CORE_C_PH
CORE_C_BASE_SATURATION
CORE_C_ORGANIC_MATTER
CORE_C_NUTRIENT_SUPPLY
CORE_C_SOIL_ANALYSIS
CORE_D_RELIEF
CORE_E_OPERABILITY
MEM_A_ROTATION_PATTERN
MEM_B_DISEASE
MEM_B_PEST
MEM_B_WEED
MEM_C_HERBICIDE_MOA_LEGACY
MEM_D_YIELD_PERFORMANCE
MEM_E_MANAGEMENT_RESPONSE
```

## 10.2 Contradiction result

```text
OWNER_LEVEL_CONTRADICTION_BETWEEN_ACCEPTED_SIGNAL_CONTRACTS = NONE_FOUND
```

Observed differences are legitimate specialization, not contradictions:

- each signal uses contract-native maturity vocabulary appropriate to its evidence method;
- Disease/Pest/Weed share epistemic principles but retain pest/weed-specific carriers;
- relative `VERY_LOW..VERY_HIGH` is allowed per named metric/facet but never as universal Field score;
- same raw observation may legally feed distinct mechanisms only when the causal process is distinct and lineage prevents duplicate voting.

## 10.3 Runtime-vs-contract discrepancies

These are implementation debt, not authority conflicts:

- live runtime has 15 keys; final registry has 16;
- live `CORE_D` binary relief state is legacy;
- live MEM_A/B/C/D semantics are compressed relative to final contracts;
- live MEM_E unresolved output is honest but structurally under-specified;
- existing `StateTypeV1`/`DirectionV1` vocabulary is not sufficient to represent all final compound facets without careful migration.

---

# 11. EXIT GATE — FINAL SIGNAL REGISTRY

| # | Gate | Result | Evidence in this registry |
|---:|---|---|---|
| №1 | all 16 canonical keys present | PASS | §2, §10.1 |
| №2 | no Signal 17 | PASS | header/§2 |
| №3 | `CORE_E_OPERABILITY` included | PASS | record 09 / §7.1 |
| №4 | compound facets preserved | PASS | all records; no one-state assumption |
| №5 | no one-state collapse | PASS | multi-facet machine state sections |
| №6 | no universal score | PASS | §1, §6 |
| №7 | no runtime-only legacy state promoted | PASS | §6, §7 |
| №8 | named UNKNOWN states survive | PASS | each signal record + §8 |
| №9 | modelled/proxy maturity explicit | PASS | records + §8 |
| №10 | shared-lineage obligations mapped | PASS | §4 + per-signal lineage |
| №11 | every signal has consumer(s) / routing | PASS | per-signal consumer field |
| №12 | load-bearing thresholds point to method/parameter or gap | PASS | per-signal methods + §5 |
| №13 | implementation delta per signal recorded | PASS | every record |
| №14 | Owner decisions not reopened | PASS | no new top-level signal/score/threshold doctrine introduced |
| №15 | handoff-ready without chat memory | PASS | manifest + full 16-record registry + deltas + next action |

```text
FINAL_SIGNAL_REGISTRY_EXIT_GATE = PASS
```

---

# 12. NEXT BOUNDED ACTION — AND STOP

After Owner accepts this registry, the next bounded artifact is:

```text
FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md
```

Its job is **not** to invent thresholds. It must materialize the method/parameter IDs already named here and in the 16 contracts, with authority/maturity/applicability/version/source/validation status, and expose unresolved parameters as Data Gaps/HOLD.

Do not start Contextual Mechanism Registry, ГОСПОДАРСТВО-ПІЛОТ v0.2, runtime implementation or Screen 03 before that bounded step is accepted.

```text
STOP
```

---

# APPENDIX A. SOURCE PACKAGE MANIFEST

Assembly source ZIP:

```text
17BFD7~1.ZIP
SHA-256: 67466e75e1a18fa9a1b0ce6d704937bb61a935cddbf9e791722c6e36f746cef9
```

17 canonical package documents:


| SHA-256 | File |
|---|---|
| `313c5a7d97b4db6a5d1b2c14cac7ea5b55fcd6c8faab062e6663e250b261479d` | `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md` |
| `b363e4891c7f824a97d088c677ef4827cef3c86a0cb6f75ef67ab3a46fcd9fe7` | `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md` |
| `d2a627a2ddef17ea11c2f1550d0137455e3447e1bebfe75a05bf3340ddda3811` | `FIELD_FACTOR_V1_SIGNAL_02_CORE_B_WATER_BEHAVIOUR_2026-08-25.md` |
| `d1253a414e05978d34d7f266795a6bf6eab9e4cb9ab8f8aa15ca105583644d95` | `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md` |
| `462dc75515deb424a4b3a4786b9d642f70b734a48ab26e13c42f032aeda44e43` | `FIELD_FACTOR_V1_SIGNAL_04_CORE_C_BASE_SATURATION_2026-08-25.md` |
| `3345809816e9941f4d40e3be8d4bff5c9f85fdf72ba824b19060f720500691e2` | `FIELD_FACTOR_V1_SIGNAL_05_CORE_C_ORGANIC_MATTER_2026-08-25.md` |
| `f33ebb0414d2ce9035f473a29bae4c9350ae1c1f7bb714d3a277207b9e91955a` | `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md` |
| `58433d701c7915ab5529e5abb765c84c1b5911e12ea4e33fb8f42962ab3ba398` | `FIELD_FACTOR_V1_SIGNAL_07_CORE_C_SOIL_ANALYSIS_2026-08-25.md` |
| `2dcfc68da13767e9b491658c8d024fda4f2c670dbab6e548f657ac0493c4597b` | `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md` |
| `7217374c5102ca83a5976ccc89139b7bcbb9a4fbe15a0ae4bacba161c7e42845` | `FIELD_FACTOR_V1_SIGNAL_09_CORE_E_OPERABILITY_2026-08-25.md` |
| `24848c34f35de70f225dd9a687bce5aa91cbc7972f5bcf3e7188bf6475cc0ae1` | `FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md` |
| `aeccbf4e6cda18792b87bbc9a0ee3c6e9998e0eb073943ed15c4504f1a48185e` | `FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md` |
| `8758d12ca566caf99599465b9673481d0ad7a72e2224a7dd078510caab1d460d` | `FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md` |
| `ba2feacfb3361f5a09dfa420d6577d3063271399aa61b83ea6624fa05bc349ba` | `FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md` |
| `b85078273cb49ade15615b2d23c0125bfedd5674f38e26313a7c888d170c7d7e` | `FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md` |
| `c1f9a001bc4f8d6e7bba6ba2d418a119a334a3238d65cc69594dffbe025698e2` | `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md` |
| `7fc6efbe61530eca892c3fd3ece0129ba8ec565f804aa6aa9e59a7bd7492bd8a` | `FIELD_FACTOR_V1_SIGNAL_16_MEM_E_MANAGEMENT_RESPONSE_2026-08-25.md` |
