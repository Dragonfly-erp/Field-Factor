<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 41a4b3bd4088ab850b706b58d207776065a2df43839f61c24df653a346cd838f. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# CONTEXTUAL MECHANISM REGISTRY
## Persistent compass → contextual rheostat · 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY
status: FINAL_ASSEMBLY_CANDIDATE
claimed_authority: CONTRACT_ASSEMBLY__NO_NEW_AGRONOMY__IMPLEMENTATION_FACING
runtime_authorization: false
canonical_repo: Dragonfly-erp/agroplace-weather
live_main_verified_at_assembly: fca9e64f5bf2aa99506e2ac17b469194631324f1
canonical_signal_count: 16
named_contextual_records: 90
signal_17: FORBIDDEN
final_signal_registry_sha256: 659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1
method_parameter_registry_sha256: e36d7d1d117e3537e4734c2dc84698fed227da01df837b320d9cb54099978ac0
final_resolution_sha256: 313c5a7d97b4db6a5d1b2c14cac7ea5b55fcd6c8faab062e6663e250b261479d
next_bounded_action_after_acceptance: FIELD_FACTOR_V1_SHARED_LINEAGE_DOUBLE_COUNTING_REGISTRY
```

> **Purpose.** This registry closes the seam between persistent Field Factor facts/facets and contextual decision use. It does not create a second Field Factor, a new engine-wide score, a recommendation system, or new agronomic theory. It registers only mechanisms/gates/contexts already named or explicitly licensed by the accepted 16 Signal Contracts and records `UNKNOWN / HOLD / DEFERRED` where the source package does not authorize an exact mapping.

> **Authority rule.** Source Signal Contract wording + the accepted Method/Parameter Registry govern. A missing crop/candidate/weather/task mapping is not permission to invent one. Current runtime is implementation evidence only, never authority over this registry.

---

# 0. ASSEMBLY VERDICT

```text
CONTEXTUAL MECHANISM CENSUS: PASS
16 / 16 canonical signals covered
90 named contextual mechanism / gate / context records registered
all decision-relevant facets dispositioned as: NAMED MECHANISM / DESCRIPTOR-ONLY / GOVERNANCE-ONLY / DEFERRED-UNKNOWN
CORE_E included; Signal 17 absent
persistent Field Factor remains unchanged by current weather/candidate/task
no universal Field Factor Force
no hidden score / weighting / severity summation
no force × confidence
UNKNOWN may HOLD; UNKNOWN never becomes SAFE
proxy/modelled may support high tension but do not hard-BLOCK by default
shared-lineage obligations preserved; no carrier gets a second causal vote
commerce firewall preserved
Owner-level contradiction between accepted Signal Contracts: NONE FOUND
```

**Important completeness distinction:** registry completeness is `PASS`; executable parameterization is intentionally mixed. Some mechanisms have bounded accepted priors, while others remain `UNRESOLVED` until evidence, crop/candidate binding, or a validated mapping exists. A final registry is allowed to contain honest HOLDs; it is not allowed to fill them with plausible numbers.

---

# 1. SYSTEM ROLE

```text
PERSISTENT FIELD FACTOR
what the Field is / what happened / what evidence exists / what is unknown
        ×
CONTEXT
candidate · crop · phase · weather · task · management · operation · evidence
        ↓
NAMED CONTEXTUAL MECHANISM
        ↓
INACTIVE / UNKNOWN / 7-level Force / Gate / BLOCK where explicitly authorized
        ↓
partial ordering / decision space
        ↓
human decision
```

The persistent signal never stores the current recommendation or current contextual Force. Current weather or a different candidate can change the mechanism output while leaving Field Factor unchanged.

Arbitration remains:

```text
legal / safety / integrity
→ agronomic gates
→ critical unknowns
→ non-compensable constraints
→ contextual forces
→ conflicts / partial ordering
→ bounded comparator / tie-break
→ commerce
```

No Force band is converted to a number for cross-mechanism addition. Small independent forces may break a tie only after higher-priority constraints; many weak forces do not become one strong force by arithmetic.

Hard invariants: `UNKNOWN ≠ INACTIVE ≠ SAFE`; `confidence ≠ Force`; Force bands are **never summed across mechanisms**; `ONE LINEAGE = ONE CAUSAL VOICE`.

---

# 2. CANONICAL MECHANISM RECORD

```yaml
mechanism_record:
  mechanism_id: contract-native stable name
  version: v1
  source_signal: one or more of the final 16
  source_facets: persistent facets used as carriers
  mechanism_role: force / constraint / evidence gate / context modifier / follow-up / tie-break / local response
  purpose: one bounded agronomic or governance question
  context_inputs: crop/candidate/phase/weather/task/management/operation/other evidence as required
  applicability: when the mechanism is allowed to evaluate
  activation: sufficient evidence/context to produce output
  inactive: proven non-applicability, not missing data
  causal_story: FACT/STATE → PROCESS → INTERACTION → DECISION EFFECT
  output_contract: INACTIVE | UNKNOWN | Force | Gate/BLOCK when explicitly licensed
  force_mapping_status: explicit / provisional / mechanism-specific / unresolved
  gate_policy: exact non-compensable boundary
  confidence_uncertainty: separate from Force
  shared_lineage_obligation: one lineage = one causal voice
  falsifier_or_weakener: source-supported only; otherwise explicit gap
  consumers: decision classes
  recalc_triggers: context/evidence/version dependencies
  prohibited: anti-score / anti-laundering / firewall rules
  implementation_status: registry target vs live runtime
```

`INACTIVE` means the mechanism is demonstrably outside the present context. `UNKNOWN` means it is applicable or potentially applicable but a load-bearing input/binding is missing. They are not interchangeable.

---

# 3. OUTPUT / COMPENSABILITY CONTRACT

| output | meaning | arithmetic? | can be averaged away? |
|---|---|---:|---:|
| `INACTIVE` | applicability is false for this context | NO | n/a |
| `UNKNOWN` | load-bearing context/evidence is unresolved | NO | NO |
| `MINIMAL…EXTREME` | ordinal contextual Force inside one named mechanism | NO | NO cross-mechanism sum |
| `HOLD / CRITICAL_UNKNOWN` | decision cannot safely close yet | NO | NO |
| `BLOCK` | explicit hard gate proven by the mechanism contract | NO | NO |
| follow-up/scouting/measurement | closes uncertainty rather than pretending certainty | NO | n/a |
| zone candidate | request zonal evaluation, not a prescription | NO | n/a |

Confidence, maturity and evidence strength remain separate axes. `EXTREME` possible consequence with low-confidence proxy is legal; `EXTREME × low confidence` is **not** multiplied into a medium number. Hard gate remains forbidden unless the exact mechanism contract explicitly permits it.

---

# 4. COMPLETE CENSUS — 16 SIGNALS / 90 RECORDS

| # | signal_key | named records | non-mechanism facets explicitly preserved |
|---:|---|---:|---|
| №1 | `CORE_A_TEXTURE` | 4 | Root depth is context only, not a standalone universal mechanism.; COVERAGE/READINESS is governance; it never creates Force. |
| №2 | `CORE_B_WATER_BEHAVIOUR` | 5 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №3 | `CORE_C_PH` | 6 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №4 | `CORE_C_BASE_SATURATION` | 5 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №5 | `CORE_C_ORGANIC_MATTER` | 5 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | 5 | Other micronutrients are `DEFERRED / UNKNOWN` until method + crop + pH/soil context + accepted parameterization exist; no generic micro score/mechanism is invented.; NO3-N remains seasonal/contextual evidence, not a persistent P/K/Mg/S facet or aggregate. |
| №7 | `CORE_C_SOIL_ANALYSIS` | 6 | All six records are evidence/readiness gates; `force_eligible=false`. |
| №8 | `CORE_D_RELIEF` | 7 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №9 | `CORE_E_OPERABILITY` | 7 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №10 | `MEM_A_ROTATION_PATTERN` | 6 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №11 | `MEM_B_DISEASE` | 5 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №12 | `MEM_B_PEST` | 6 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №13 | `MEM_B_WEED` | 8 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | 5 | none beyond ordinary descriptors/readiness defined by the Signal Contract |
| №15 | `MEM_D_YIELD_PERFORMANCE` | 4 | General index/rank/group/anchor/observed tails remain descriptors unless one of the four named mechanisms consumes them.; HISTORICAL_STRESS_RESPONSE_CONTEXT remains unresolved until the historical weather classifier is validated. |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | 6 | Ordinary annual history that is confounded remains `UNRESOLVED_CONFOUNDED`; no response mechanism activates from correlation alone. |

Role census:

- `CONSTRAINT_OR_GATE`: 3
- `CONTEXTUAL_MECHANISM`: 23
- `CONTEXT_MODIFIER_OR_ROUTER`: 10
- `CRITICAL_UNKNOWN_GATE`: 1
- `EVIDENCE_GATE`: 6
- `FOLLOWUP_OR_ACQUISITION_ROUTER`: 4
- `FORCE_OR_CONSTRAINT_MECHANISM`: 32
- `HISTORICAL_CONTEXT_OR_TIE_BREAK`: 4
- `LOCAL_RESPONSE_INTERPRETER`: 5
- `ZONE_EVALUATION_ROUTER`: 2

The role census is registry metadata only; it does not create new agronomic semantics or a score.

---

# 5. SIGNAL-BY-SIGNAL REGISTRY

## 1. `CORE_A_TEXTURE`

**Source facets:** TEXTURE; BULK_DENSITY_BY_LAYER; PENETRATION; STRUCTURE/CRUSTING; ROOT_OBSERVATION; PROXY; COVERAGE/READINESS

**Consumer envelope:** Contextual Influence Calculus / Router; Crop Selection; Hybrid; Sowing; Target Stand; Tillage; Nutrition Placement; Monitoring

**Shared-lineage obligation:** Explicit parent `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`. Texture/BD/penetration/root/structure are carriers, not independent votes. Cross-signal sharing with CORE_B/OM must preserve one causal voice.

**Explicit non-mechanism / deferred dispositions:**

- Root depth is context only, not a standalone universal mechanism.
- COVERAGE/READINESS is governance; it never creates Force.

**Named contextual records:** 4

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `MECH_MECHANICAL_ROOT_RESTRICTION` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT__SOURCE/METHOD_REGISTRY_HAS_BOUNDED_MAPPING` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `MECH_SEEDBED_CRUSTING_ESTABLISHMENT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT__SOURCE/METHOD_REGISTRY_HAS_BOUNDED_MAPPING` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `MECH_TRAFFIC_PAN_DENSITY_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `MECH_COARSE_FRAGMENT_PLACEMENT_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 1.F Contract-native Force / mapping section

> Preserved from Signal 01; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 12. СІМ РІВНІВ СИЛИ

##### 12.1 Загальне правило

Persistent state does not contain contextual force.

Layer 2 uses:

```text
facet state
× mechanism mapping
× task priority
× crop/candidate response
× window
→ force band
```

##### 12.2 Mechanical restriction force

Primary carriers:

1. governed BD layer;
2. moisture-qualified penetration profile;
3. direct root/dense-layer observation.

Якщо carriers disagree:

```text
CONFLICT
```

не середнє.

###### Force use

- `MINIMAL` означає лише мінімальну напругу цього mechanism у дослідженому шарі;
- `EXTREME` не є автоматичним `BLOCK`;
- для hard gate потрібен окремий decision-class gate contract;
- conflicted/proxy evidence не створює hard gate.

##### 12.3 Proxy force ceiling

За замовчуванням:

```text
proxy only
→ maximum MODERATE
```

Підняти вище можна лише через named syndrome з direct/observed evidence.

##### 12.4 Context can change force

Той самий facet може дати різну force:

```text
same compacted layer
× shallow-rooted/establishment task
→ one force

same compacted layer
× crop/candidate with different root architecture
→ another force

same layer outside active root zone
→ INACTIVE or lower force
```

##### 12.5 No cross-task compensation

Mechanical restriction force does not cancel:

- disease force;
- thermal force;
- carryover force;
- harvest force.

Вони вирішують різні задачі.

---

### 1.1 `MECH_MECHANICAL_ROOT_RESTRICTION`

```yaml
mechanism_id: MECH_MECHANICAL_ROOT_RESTRICTION
version: v1
source_signal: CORE_A_TEXTURE
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT__SOURCE/METHOD_REGISTRY_HAS_BOUNDED_MAPPING
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Explicit in source contract: Falsifiers/modifiers: - roots consistently cross layer through sufficient active channels; - comparable repeated measurement does not reproduce limitation; - verified structural repair and post-measurement.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

- texture class;
- BD by layer;
- penetration profile;
- root observation;
- moisture context;
- spatial coverage.

Potential tasks:

- crop fit;
- hybrid/root trait relevance;
- target stand;
- tillage;
- monitoring.

Falsifiers/modifiers:

- roots consistently cross layer through sufficient active channels;
- comparable repeated measurement does not reproduce limitation;
- verified structural repair and post-measurement.

### 1.2 `MECH_SEEDBED_CRUSTING_ESTABLISHMENT`

```yaml
mechanism_id: MECH_SEEDBED_CRUSTING_ESTABLISHMENT
version: v1
source_signal: CORE_A_TEXTURE
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT__SOURCE/METHOD_REGISTRY_HAS_BOUNDED_MAPPING
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

- crusting observation/history;
- texture/structure proxy;
- OM facet;
- rainfall/event context;
- seed size and sowing depth from Crop/Candidate context.

Potential tasks:

- establishment;
- sowing depth/window;
- seedbed management;
- monitoring.

### 1.3 `MECH_TRAFFIC_PAN_DENSITY_TENSION`

```yaml
mechanism_id: MECH_TRAFFIC_PAN_DENSITY_TENSION
version: v1
source_signal: CORE_A_TEXTURE
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

- dense layer / penetration;
- same-depth tillage history;
- wet traffic history;
- depth continuity.

Potential tasks:

- tillage configuration;
- target stand risk;
- rooting-sensitive crop/candidate relevance.

### 1.4 `MECH_COARSE_FRAGMENT_PLACEMENT_TENSION`

```yaml
mechanism_id: MECH_COARSE_FRAGMENT_PLACEMENT_TENSION
version: v1
source_signal: CORE_A_TEXTURE
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

- coarse fragments / stoniness;
- seeding depth precision requirements;
- equipment/operation context.

Operability itself remains in `CORE_E`; this mechanism only carries physical placement tension.

---

## 2. `CORE_B_WATER_BEHAVIOUR`

**Source facets:** PROFILE_READINESS; STORAGE; RELATIVE_POSITION; OM_BUFFER; CEC_PROXY; WETNESS/DRAINAGE; INFILTRATION/ENTRY; SATELLITE_RESPONSE

**Consumer envelope:** Crop Selection; Hybrid/Variety; Target Stand; Sowing; Nutrition timing; Protection timing; Tillage/Residue/Operations

**Shared-lineage obligation:** Explicit parent `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`; potential wetness lineage only after review. Texture + OM + CEC are carriers of one water-substrate mechanism, not three votes. Terrain/satellite carriers require lineage control.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `WATER_BUFFER_SHORTFALL` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `WATERLOG_WETNESS_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `WATER_ENTRY_RUNOFF_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `STARTING_WATER_RESERVE_CONTEXT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `SATELLITE_WATER_RESPONSE_CONTEXT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 2.F Contract-native Force / mapping section

> Preserved from Signal 02; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 12. 7-LEVEL FORCE MAPPING

##### 12.1 Force scale

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

`BLOCK` is separate.

##### 12.2 No universal water-force table inside CORE_B

Signal 02 **не hardcode-ить** crop-independent table:

```text
LOW_BUFFER → STRONG
```

бо сила народжується тільки в context.

##### 12.3 Mapping architecture

For `WATER_BUFFER_SHORTFALL`:

```text
RAIN_GAP_EXPOSURE_BAND
× CORE_B relative/storage state
× CROP_WINDOW_SENSITIVITY
× STARTING_WATER_CONTEXT if measured
→ FORCE_BAND
```

Exact cells живуть у:

```text
Mechanism Registry:
WATER_BUFFER_SHORTFALL@version
```

##### 12.4 Monotonicity invariants

Для однієї культури/вікна:

1. більший rain-gap exposure не може автоматично зменшити water tension;
2. нижчий field buffer не може автоматично зменшити tension;
3. better candidate water response може зменшити candidate-specific tension, але не переписує field state;
4. measured high starting water може зменшити current-season tension, але не підвищує persistent CORE_B;
5. confidence не множиться на force.

##### 12.5 Proxy ceiling

Proxy-only water signal:

```text
may reach EXTREME tension
confidence may remain LOW/MEDIUM
hard gate = false unless separate gate contract
```

Це зберігає Owner rule:

> сильний можливий наслідок ≠ сильний доказ.

---

### 2.1 `WATER_BUFFER_SHORTFALL`

```yaml
mechanism_id: WATER_BUFFER_SHORTFALL
version: v1
source_signal: CORE_B_WATER_BEHAVIOUR
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
CORE_B water storage/buffer facets
× rain-gap / weather exposure
× crop window sensitivity
× current starting water if measured
× candidate response
→ water tension force
```

Potential consumers:

- Crop Selection;
- Hybrid/Variety;
- Target Stand;
- Sowing;
- Nutrition timing;
- Protection timing;
- Operations.

### 2.2 `WATERLOG_WETNESS_TENSION`

```yaml
mechanism_id: WATERLOG_WETNESS_TENSION
version: v1
source_signal: CORE_B_WATER_BEHAVIOUR
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
recurrent wetness / accumulation
× crop/candidate susceptibility
× sowing/operation window
× current wet weather
→ wetness force
```

### 2.3 `WATER_ENTRY_RUNOFF_TENSION`

```yaml
mechanism_id: WATER_ENTRY_RUNOFF_TENSION
version: v1
source_signal: CORE_B_WATER_BEHAVIOUR
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
entry/infiltration proxy
× rainfall intensity/event
× slope/terrain
× residue/tillage context
→ runoff / establishment / erosion-linked tension
```

### 2.4 `STARTING_WATER_RESERVE_CONTEXT`

```yaml
mechanism_id: STARTING_WATER_RESERVE_CONTEXT
version: v1
source_signal: CORE_B_WATER_BEHAVIOUR
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Measured starting water:

- is not `CORE_B`;
- uses `CORE_B` to interpret persistence/value;
- may be more load-bearing for winter crops;
- for spring crops remains highly dependent on later rainfall.

### 2.5 `SATELLITE_WATER_RESPONSE_CONTEXT`

```yaml
mechanism_id: SATELLITE_WATER_RESPONSE_CONTEXT
version: v1
source_signal: CORE_B_WATER_BEHAVIOUR
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Stable satellite proxy can alter mechanism importance/confidence, but:

```text
proxy ≠ measured root-zone moisture
```

---

---

## 3. `CORE_C_PH`

**Source facets:** PH_H2O_REACTION; PH_KCL; SOURCE/AUTHORITY; METHOD; HISTORY; MECHANISM_READINESS

**Consumer envelope:** Crop Selection; Hybrid/Variety where evidence exists; Target Stand/Seeding indirectly; Nutrition; Protection through substance-specific persistence; Amendments

**Shared-lineage obligation:** Contract candidate lineages: `SOIL_REACTION_CHEMISTRY`, `SOIL_CARBONATE_ALKALINITY`, `SOIL_ACIDITY_EXCHANGE_COMPLEX`. pH + P/Zn/base saturation/carryover become one voice inside the named interaction mechanism.

**Named contextual records:** 6

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `SOIL_ACIDITY_ROOT_ENVIRONMENT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT_PH_PRIOR__CROP/AL_BINDING_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PHOSPHORUS_AVAILABILITY_PH_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PH_DEPENDENT_CARRYOVER_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `LIME_NEED_CONTEXT` | `FOLLOWUP_OR_ACQUISITION_ROUTER` | Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `HIGH_PH_SODICITY_CARBONATE_FOLLOWUP` | `FOLLOWUP_OR_ACQUISITION_ROUTER` | Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 3.F Contract-native Force / mapping section

> Preserved from Signal 03; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 12. 7-LEVEL FORCE MAPPING

##### 12.1 Global force vocabulary

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 12.2 pH does not have one universal force

Wrong:

```text
pH 5.5 = STRONG
```

Correct:

```text
pH 5.5
× barley
× acidity-root mechanism
→ force X

pH 5.5
× another tolerant crop
× same mechanism
→ force Y

pH 5.5
× P placement decision
→ another mechanism and force
```

##### 12.3 Reference prior for acid-context mapping

For v1 we may seed a **PROVISIONAL_REFERENCE** context band from accepted agronomic evidence:

```text
pH H2O ≥ 6.1      → acidity mechanism usually MINIMAL/INACTIVE prior
5.6–6.0           → VERY_WEAK–WEAK prior
5.1–5.5           → MODERATE prior
4.5–5.0           → STRONG–VERY_STRONG prior
<4.5              → VERY_STRONG–EXTREME prior
```

But final force is crop/context-specific.

Exchangeable Al can raise the force.

Lack of Al data can create `UNKNOWN_ACTIVATION` for an Al-specific claim.

##### 12.4 Reference prior for alkaline-context mapping

```text
≤7.3              → alkalinity mechanism usually INACTIVE/MINIMAL
7.4–7.8           → WEAK–MODERATE context
7.9–8.4           → MODERATE–STRONG context
>8.4              → STRONG follow-up context
```

This does NOT diagnose sodicity or nutrient deficiency.

##### 12.5 No hard gate from provisional pH

Current soil-source conflict means:

```text
hard_gate_permission = false
```

for pH-only agronomic gates on ГОСПОДАРСТВО-ПІЛОТ until source authority is resolved or another gate contract independently supports the block.

---

### 3.1 `SOIL_ACIDITY_ROOT_ENVIRONMENT`

```yaml
mechanism_id: SOIL_ACIDITY_ROOT_ENVIRONMENT
version: v1
source_signal: CORE_C_PH
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT_PH_PRIOR__CROP/AL_BINDING_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
pH_H2O
+ crop tolerance
+ exchangeable Al if available
+ Ca/Mg/acidity context
+ root/soil evidence where relevant
```

pH alone creates context, not confirmed Al toxicity.

Possible roles:

```text
TENSION
CONSTRAINT
CRITICAL_UNKNOWN
```

Hard gate only with specific evidence contract.

### 3.2 `PHOSPHORUS_AVAILABILITY_PH_CONTEXT`

```yaml
mechanism_id: PHOSPHORUS_AVAILABILITY_PH_CONTEXT
version: v1
source_signal: CORE_C_PH
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
pH
+ P measurement and method
+ carbonate / Fe-Al context if available
+ crop
+ placement / timing
```

Persistent pH does not say "P is unavailable".

It activates a mechanism that may change:

- confidence in soil-test interpretation;
- placement strategy;
- nutrient strategy.

### 3.3 `ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT`

```yaml
mechanism_id: ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT
version: v1
source_signal: CORE_C_PH
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
high pH
+ Zn/Fe/Mn/B measured state
+ crop sensitivity
+ carbonate context
```

No measured micronutrient:

```text
UNKNOWN_ACTIVATION / measurement task
```

not deficiency.

### 3.4 `PH_DEPENDENT_CARRYOVER_CONTEXT`

```yaml
mechanism_id: PH_DEPENDENT_CARRYOVER_CONTEXT
version: v1
source_signal: CORE_C_PH
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
pH
+ active ingredient identity
+ application date
+ dose
+ substance/class-specific degradation rule
+ label plant-back
+ other environmental modifiers
```

No universal:

```text
high pH → DT50 ×2
```

### 3.5 `LIME_NEED_CONTEXT`

```yaml
mechanism_id: LIME_NEED_CONTEXT
version: v1
source_signal: CORE_C_PH
mechanism_role: FOLLOWUP_OR_ACQUISITION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
low pH
+ crop target
+ buffer pH / neutralizable acidity / exchangeable acidity
+ soil buffering
```

pH alone can trigger:

```text
LIME_REQUIREMENT_ASSESSMENT_NEEDED
```

but not a dose.

### 3.6 `HIGH_PH_SODICITY_CARBONATE_FOLLOWUP`

```yaml
mechanism_id: HIGH_PH_SODICITY_CARBONATE_FOLLOWUP
version: v1
source_signal: CORE_C_PH
mechanism_role: FOLLOWUP_OR_ACQUISITION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

High pH may activate follow-up:

- carbonates;
- EC;
- ESP/SAR;
- Na/base saturation;
- structure/infiltration evidence.

pH alone never outputs:

```text
SODIC
```

---

---

## 4. `CORE_C_BASE_SATURATION`

**Source facets:** CEC; CATION_SHARES; RELATIVE_SHARE_DESCRIPTORS; SODICITY/ESP; METHOD; SOURCE

**Consumer envelope:** Nutrition; soil-structure/sodicity follow-up; acidity/root mechanisms; water/cation retention only through named shared-lineage mechanisms

**Shared-lineage obligation:** CEC is one measured atom across CORE_B/CORE_C. K/Mg/ratios/shares within one uptake mechanism are one voice. pH + H/Al share acidity lineage; Na + structure share sodicity-structure mechanism.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `CEC_CATION_RETENTION_CONTEXT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `K_MG_UPTAKE_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `EXCHANGEABLE_SODIUM_STRUCTURE_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT_ESP_PRIOR__CONTEXT/HARD_GATE_OPEN` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `ACID_EXCHANGE_COMPLEX_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `CARBONATE_METHOD_INTERFERENCE` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 4.F Contract-native Force / mapping section

> Preserved from Signal 04; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 12. 7-LEVEL FORCE MAPPING

##### 12.1 Global vocabulary

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 12.2 No universal force from Ca/Mg/K share

Forbidden:

```text
Ca 90% → STRONG CONTRA
Mg 6% → MODERATE CONTRA
```

Force exists only in a named mechanism.

##### 12.3 Sodicity reference prior

When **valid ESP** exists, FAO/Richards-style general hazard categories can seed a contextual prior:

```text
ESP <15      → MINIMAL/WEAK general sodicity prior
15–30        → MODERATE
30–50        → STRONG
50–70        → VERY_STRONG
>70          → EXTREME
```

Exact crop response and hard-gate behavior remain context-specific.

This mapping does **not** apply to an unverified `Na%` column.

##### 12.4 CEC retention prior

CEC may modulate cation-retention/leaching context, but v1 does not set a universal:

```text
CEC 25 = STRONG capacity
```

Instead Layer 2 combines:

- actual CEC;
- texture;
- OM;
- nutrient form;
- rainfall regime;
- management.

##### 12.5 K–Mg prior

No force mapping from ratios alone.

A force mapping is only created after:

```text
valid K status
+ valid Mg status
+ crop/context
```

and remains Mechanism Registry territory.

---

### 4.1 `CEC_CATION_RETENTION_CONTEXT`

```yaml
mechanism_id: CEC_CATION_RETENTION_CONTEXT
version: v1
source_signal: CORE_C_BASE_SATURATION
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
CEC
+ method
+ texture
+ OM
+ nutrient form
+ rainfall/leaching context
+ crop/strategy
```

Potential consumers:

- nutrient split strategy;
- loss/leaching risk;
- placement/timing.

CEC alone is not “fertility”.

## 11.2 `K_MG_UPTAKE_TENSION`

Inputs:

```text
K status by method
+ Mg status by method
+ crop sensitivity
+ optional cation-share context
+ tissue/symptom evidence if available
```

Base saturation ratios are **secondary context**, not target.

Falsifier example:

```text
Mg is not low by valid method
+ no tissue/symptom/response evidence
→ Mg-deficiency syndrome cannot remain STRONG solely because Mg-share is 6%
```

## 11.3 `EXCHANGEABLE_SODIUM_STRUCTURE_TENSION`

Inputs:

```text
valid ESP or exchangeable Na denominator
+ EC/SAR where available
+ pH
+ texture/clay mineral context
+ structure/infiltration observations
+ crop
```

Potential consequences:

- dispersion;
- crusting;
- infiltration/permeability;
- establishment;
- tillage/amendment strategy.

No hard gate from source-reported Na% alone.

## 11.4 `ACID_EXCHANGE_COMPLEX_CONTEXT`

Inputs:

```text
pH
+ H saturation
+ exchangeable Al
+ CEC/ECEC method
+ crop
```

May strengthen acidity/root mechanism.

## 11.5 `CARBONATE_METHOD_INTERFERENCE`

This is principally an **evidence mechanism**:

```text
high pH / carbonates
+ extraction method sensitive to free Ca
→ lower confidence / method review
```

It does not produce a crop penalty by itself.

---

### 4.2 `K_MG_UPTAKE_TENSION`

```yaml
mechanism_id: K_MG_UPTAKE_TENSION
version: v1
source_signal: CORE_C_BASE_SATURATION
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
K status by method
+ Mg status by method
+ crop sensitivity
+ optional cation-share context
+ tissue/symptom evidence if available
```

Base saturation ratios are **secondary context**, not target.

Falsifier example:

```text
Mg is not low by valid method
+ no tissue/symptom/response evidence
→ Mg-deficiency syndrome cannot remain STRONG solely because Mg-share is 6%
```

### 4.3 `EXCHANGEABLE_SODIUM_STRUCTURE_TENSION`

```yaml
mechanism_id: EXCHANGEABLE_SODIUM_STRUCTURE_TENSION
version: v1
source_signal: CORE_C_BASE_SATURATION
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT_ESP_PRIOR__CONTEXT/HARD_GATE_OPEN
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
valid ESP or exchangeable Na denominator
+ EC/SAR where available
+ pH
+ texture/clay mineral context
+ structure/infiltration observations
+ crop
```

Potential consequences:

- dispersion;
- crusting;
- infiltration/permeability;
- establishment;
- tillage/amendment strategy.

No hard gate from source-reported Na% alone.

### 4.4 `ACID_EXCHANGE_COMPLEX_CONTEXT`

```yaml
mechanism_id: ACID_EXCHANGE_COMPLEX_CONTEXT
version: v1
source_signal: CORE_C_BASE_SATURATION
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
pH
+ H saturation
+ exchangeable Al
+ CEC/ECEC method
+ crop
```

May strengthen acidity/root mechanism.

### 4.5 `CARBONATE_METHOD_INTERFERENCE`

```yaml
mechanism_id: CARBONATE_METHOD_INTERFERENCE
version: v1
source_signal: CORE_C_BASE_SATURATION
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

This is principally an **evidence mechanism**:

```text
high pH / carbonates
+ extraction method sensitive to free Ca
→ lower confidence / method review
```

It does not produce a crop penalty by itself.

---

---

## 5. `CORE_C_ORGANIC_MATTER`

**Source facets:** ANALYTE_IDENTITY; MEASUREMENT; SOURCE; RELATIVE_POSITION; HISTORY; MODEL_APPLICABILITY; MECHANISM_READINESS

**Consumer envelope:** Water mechanisms; structure; Nutrition/mineralization; Protection/carryover substance-specific context

**Shared-lineage obligation:** OM consumed inside a PTF/water mechanism cannot vote again as independent OM-water evidence. Measured CEC makes OM explanatory context; if CEC missing, OM may be proxy. Separate structure/mineralization/pesticide mechanisms remain distinct only by named causal path.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `OM_WATER_BUFFER_MODIFIER` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `EXPLICIT_PROVISIONAL_LOCAL__TEXTURE_CONDITIONED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OM_STRUCTURE_SUPPORT_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OM_CATION_RETENTION_CONTEXT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OM_N_MINERALIZATION_PRIOR` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 5.F Contract-native Force / mapping section

> Preserved from Signal 05; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

##### 13.2 Provisional 7-level water-force mapping

This is **AgroPlace `PROVISIONAL_LOCAL@OM_WATER_V1`**, not a published universal law.

###### Coarse / sandy substrate

| OM relative group | Water-buffer influence |
|---|---|
| VERY_LOW | `VERY_STRONG CONTRA` |
| LOW | `STRONG CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `STRONG PRO` |
| VERY_HIGH | `VERY_STRONG PRO` |

###### Medium-textured substrate

| OM relative group | Influence |
|---|---|
| VERY_LOW | `STRONG CONTRA` |
| LOW | `MODERATE CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `MODERATE PRO` |
| VERY_HIGH | `STRONG PRO` |

###### Fine / clayey substrate

| OM relative group | Influence |
|---|---|
| VERY_LOW | `MODERATE CONTRA` |
| LOW | `WEAK CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `WEAK PRO` |
| VERY_HIGH | `MODERATE PRO` |

###### Critical safeguards

This mapping:

- is within **one water mechanism**;
- is not a Field Factor score;
- is not a universal physical law;
- carries method/source confidence separately;
- is invalid if OM group is not comparable;
- is suppressed if OM is already consumed in the same PTF pathway and would be double-counted;
- is calibrated locally as actuals accumulate.

#### 14. 7-LEVEL FORCE MAPPING — GENERAL RULES

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 14.1 OM itself does not have a global force

Wrong:

```text
OM 2% = STRONG CONTRA
OM 6% = STRONG PRO
```

Correct:

```text
OM 2%
× texture
× rain-gap
× water mechanism
→ force X

OM 2%
× CEC retention task
→ force Y

OM 2%
× pesticide sorption task
→ different mechanism
```

##### 14.2 Current soil conflict

Current OM source conflict means:

```text
hard_gate_permission = false
```

for OM-only gates.

A contextual water force may still be high, but confidence/source maturity remains low/partial.

---

### 5.1 `OM_WATER_BUFFER_MODIFIER`

```yaml
mechanism_id: OM_WATER_BUFFER_MODIFIER
version: v1
source_signal: CORE_C_ORGANIC_MATTER
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: EXPLICIT_PROVISIONAL_LOCAL__TEXTURE_CONDITIONED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Purpose:

> determine how OM modifies the field’s ability to buffer rain gaps **within the water task**.

Inputs:

```text
OM/SOC comparable value
+ OM relative group
+ texture
+ bulk density / structure evidence
+ existing water-storage model status
+ rain-gap context
+ starting water if measured
```

### Evidence direction

Older Hudson (1994) data found a strong positive OM–AWC relationship within texture groups.

A later large meta-analysis by Minasny & McBratney (2018), using 60 studies and >50,000 measurements, found that the average increase in AWC with higher organic carbon is **much smaller than popular extension claims and strongly texture-dependent**, with larger effects in sandy soils and smaller effects in clays.

Final v1 consequence:

```text
OM is a real water-buffering force
BUT
no universal mm/% coefficient
AND
force is texture/context dependent
```

## 13.2 Provisional 7-level water-force mapping

This is **AgroPlace `PROVISIONAL_LOCAL@OM_WATER_V1`**, not a published universal law.

### Coarse / sandy substrate

| OM relative group | Water-buffer influence |
|---|---|
| VERY_LOW | `VERY_STRONG CONTRA` |
| LOW | `STRONG CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `STRONG PRO` |
| VERY_HIGH | `VERY_STRONG PRO` |

### Medium-textured substrate

| OM relative group | Influence |
|---|---|
| VERY_LOW | `STRONG CONTRA` |
| LOW | `MODERATE CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `MODERATE PRO` |
| VERY_HIGH | `STRONG PRO` |

### Fine / clayey substrate

| OM relative group | Influence |
|---|---|
| VERY_LOW | `MODERATE CONTRA` |
| LOW | `WEAK CONTRA` |
| MID | `MINIMAL / NEUTRAL` |
| HIGH | `WEAK PRO` |
| VERY_HIGH | `MODERATE PRO` |

### Critical safeguards

This mapping:

- is within **one water mechanism**;
- is not a Field Factor score;
- is not a universal physical law;
- carries method/source confidence separately;
- is invalid if OM group is not comparable;
- is suppressed if OM is already consumed in the same PTF pathway and would be double-counted;
- is calibrated locally as actuals accumulate.

## 13.3 `OM_STRUCTURE_SUPPORT_CONTEXT`

Inputs:

```text
OM
+ texture
+ BD
+ aggregate / crusting / infiltration evidence
+ operations history
```

OM alone does not prove:

```text
GOOD_STRUCTURE
```

Possible role:

```text
STRUCTURE_SUPPORT_PRIOR
STRUCTURE_DEGRADATION_TENSION
```

with evidence confidence independent of force.

## 13.4 `OM_CATION_RETENTION_CONTEXT`

OM has high exchange capacity per unit mass and contributes to CEC.

NRCS laboratory guidance reports very high CEC values for organic matter compared with many mineral components, but ranges are broad and depend on decomposition/pH.

Final rule:

```text
if CEC measured
→ OM is explanatory/shared-lineage context

if CEC missing
→ OM + texture may provide PROXY
```

Never two votes in the same retention task.

## 13.5 `OM_N_MINERALIZATION_PRIOR`

Total OM can be one input to downstream N/mineralization logic.

But total OM alone does not quantify mineralizable N.

Need:

- temperature;
- moisture;
- C:N / organic fractions where available;
- management;
- local calibration.

Field Factor does not output numeric N credit from this signal.

## 13.6 `OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT`

Inputs:

```text
OM / OC
+ active ingredient identity
+ Koc / chemistry
+ pH
+ moisture
+ temperature
+ label/carryover contract
```

No generic:

```text
high OM = more degradation
high OM = less carryover
```

Different substances respond differently.

---

### 5.2 `OM_STRUCTURE_SUPPORT_CONTEXT`

```yaml
mechanism_id: OM_STRUCTURE_SUPPORT_CONTEXT
version: v1
source_signal: CORE_C_ORGANIC_MATTER
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
OM
+ texture
+ BD
+ aggregate / crusting / infiltration evidence
+ operations history
```

OM alone does not prove:

```text
GOOD_STRUCTURE
```

Possible role:

```text
STRUCTURE_SUPPORT_PRIOR
STRUCTURE_DEGRADATION_TENSION
```

with evidence confidence independent of force.

### 5.3 `OM_CATION_RETENTION_CONTEXT`

```yaml
mechanism_id: OM_CATION_RETENTION_CONTEXT
version: v1
source_signal: CORE_C_ORGANIC_MATTER
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

OM has high exchange capacity per unit mass and contributes to CEC.

NRCS laboratory guidance reports very high CEC values for organic matter compared with many mineral components, but ranges are broad and depend on decomposition/pH.

Final rule:

```text
if CEC measured
→ OM is explanatory/shared-lineage context

if CEC missing
→ OM + texture may provide PROXY
```

Never two votes in the same retention task.

### 5.4 `OM_N_MINERALIZATION_PRIOR`

```yaml
mechanism_id: OM_N_MINERALIZATION_PRIOR
version: v1
source_signal: CORE_C_ORGANIC_MATTER
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Total OM can be one input to downstream N/mineralization logic.

But total OM alone does not quantify mineralizable N.

Need:

- temperature;
- moisture;
- C:N / organic fractions where available;
- management;
- local calibration.

Field Factor does not output numeric N credit from this signal.

### 5.5 `OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT`

```yaml
mechanism_id: OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT
version: v1
source_signal: CORE_C_ORGANIC_MATTER
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
OM / OC
+ active ingredient identity
+ Koc / chemistry
+ pH
+ moisture
+ temperature
+ label/carryover contract
```

No generic:

```text
high OM = more degradation
high OM = less carryover
```

Different substances respond differently.

---

---

## 6. `CORE_C_NUTRIENT_SUPPLY`

**Source facets:** P; K; Mg; S; optional method/crop-specific micronutrients; nitrate/N remains seasonal/contextual

**Consumer envelope:** Nutrition primary; crop/candidate response mechanisms; secondary context for other domains only through named mechanism

**Shared-lineage obligation:** Each element remains a separate causal task; no P/K/Mg/S compensation. pH/base-saturation are context inside the same nutrient mechanism, not additional votes. Same P atom used by multiple derived views remains one lineage per task.

**Explicit non-mechanism / deferred dispositions:**

- Other micronutrients are `DEFERRED / UNKNOWN` until method + crop + pH/soil context + accepted parameterization exist; no generic micro score/mechanism is invented.
- NO3-N remains seasonal/contextual evidence, not a persistent P/K/Mg/S facet or aggregate.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `P_SUPPLY_RESPONSE_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `K_SUPPLY_RESPONSE_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `MG_SUPPLY_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `S_SUPPLY_LIKELIHOOD` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `ZN_RESPONSE_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 6.F Contract-native Force / mapping section

> Preserved from Signal 06; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 19. 7-LEVEL FORCE CONTRACT

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

###### Rules

1. No nutrient has a universal field-level force.
2. `LOW_BY_METHOD` is an input to a mechanism, not itself a force.
3. `NOT_LOW_BY_METHOD` never creates a compensating PRO.
4. `UNKNOWN_BY_METHOD` can become `CRITICAL_UNKNOWN` only in a specific decision context.
5. Provisional soil evidence cannot alone create a hard BLOCK.
6. Several nutrient tensions remain separate tasks; they are not summed.

---

### 6.1 `P_SUPPLY_RESPONSE_TENSION`

```yaml
mechanism_id: P_SUPPLY_RESPONSE_TENSION
version: v1
source_signal: CORE_C_NUTRIENT_SUPPLY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
P state by valid method
+ crop
+ pH / carbonate context
+ placement
+ local calibration
+ season/temperature where relevant
```

Reference v1 force policy:

```text
P_LOW_BY_METHOD
+ valid method
+ crop with established response calibration
→ STRONG / VERY_STRONG tension prior

P_LOW_BY_METHOD
+ depth/source limitation
→ force ceiling MODERATE until validated

P_NOT_LOW_BY_METHOD
→ no positive force; typically INACTIVE/MINIMAL

P_UNKNOWN_BY_METHOD
→ UNKNOWN_ACTIVATION
```

No fertilizer rate here.

## 18.2 `K_SUPPLY_RESPONSE_TENSION`

Inputs:

```text
K state
+ crop
+ CEC / clay / substrate context
+ moisture
+ placement/timing
+ local calibration
```

Reference policy:

```text
K_LOW_BY_METHOD, reliable
→ STRONG tension prior

method/sample-handling unresolved
→ MODERATE ceiling

K_NOT_LOW_BY_METHOD
→ INACTIVE/MINIMAL, not SUPPORT
```

## 18.3 `MG_SUPPLY_TENSION`

Inputs:

```text
Mg state
+ crop
+ acidity
+ texture
+ K status
+ tissue evidence where relevant
```

Low Mg can become stronger on:

- very acid;
- sandy;
- high-K contexts;

but the mechanism must be explicit.

## 18.4 `S_SUPPLY_LIKELIHOOD`

Because standalone soil S is weak:

```text
texture
+ OM
+ drainage
+ rainfall/leaching
+ rotation
+ previous S
+ crop
+ fresh test/tissue/strip evidence
→ S likelihood / tension
```

Current S number alone:

```text
no 7-level decision force
```

## 18.5 `ZN_RESPONSE_TENSION`

For DTPA Zn and sensitive crops:

```text
<=0.50 ppm
→ STRONG / VERY_STRONG response concern prior

0.51–0.75
→ MODERATE prior

>=0.76
→ typically INACTIVE/MINIMAL by that reference
```

This mapping is:

```text
crop-specific
reference prior
not universal all-crop truth
```

## 18.6 Other micros

Force is created only after:

```text
method
+ crop
+ pH/soil context
+ accepted parameterization
```

No generic micro score.

---

### 6.2 `K_SUPPLY_RESPONSE_TENSION`

```yaml
mechanism_id: K_SUPPLY_RESPONSE_TENSION
version: v1
source_signal: CORE_C_NUTRIENT_SUPPLY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
K state
+ crop
+ CEC / clay / substrate context
+ moisture
+ placement/timing
+ local calibration
```

Reference policy:

```text
K_LOW_BY_METHOD, reliable
→ STRONG tension prior

method/sample-handling unresolved
→ MODERATE ceiling

K_NOT_LOW_BY_METHOD
→ INACTIVE/MINIMAL, not SUPPORT
```

### 6.3 `MG_SUPPLY_TENSION`

```yaml
mechanism_id: MG_SUPPLY_TENSION
version: v1
source_signal: CORE_C_NUTRIENT_SUPPLY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
Mg state
+ crop
+ acidity
+ texture
+ K status
+ tissue evidence where relevant
```

Low Mg can become stronger on:

- very acid;
- sandy;
- high-K contexts;

but the mechanism must be explicit.

### 6.4 `S_SUPPLY_LIKELIHOOD`

```yaml
mechanism_id: S_SUPPLY_LIKELIHOOD
version: v1
source_signal: CORE_C_NUTRIENT_SUPPLY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Because standalone soil S is weak:

```text
texture
+ OM
+ drainage
+ rainfall/leaching
+ rotation
+ previous S
+ crop
+ fresh test/tissue/strip evidence
→ S likelihood / tension
```

Current S number alone:

```text
no 7-level decision force
```

### 6.5 `ZN_RESPONSE_TENSION`

```yaml
mechanism_id: ZN_RESPONSE_TENSION
version: v1
source_signal: CORE_C_NUTRIENT_SUPPLY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: PARTIAL_EXPLICIT_REFERENCE_PRIOR__CROP/METHOD_BINDING_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Some accepted priors/bands exist in the Signal Contract + Method/Parameter Registry; final candidate/context cell remains bounded by applicability.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

For DTPA Zn and sensitive crops:

```text
<=0.50 ppm
→ STRONG / VERY_STRONG response concern prior

0.51–0.75
→ MODERATE prior

>=0.76
→ typically INACTIVE/MINIMAL by that reference
```

This mapping is:

```text
crop-specific
reference prior
not universal all-crop truth
```

---

## 7. `CORE_C_SOIL_ANALYSIS`

**Source facets:** PRESENCE; SAMPLE_IDENTITY; SUBJECT/FIELD_ASSIGNMENT; SOURCE; METHOD; DEPTH; DATE/FRESHNESS; INTEGRITY; CONFLICT; PACKAGE_DISPOSITION; PER-CONSUMER_READINESS

**Consumer envelope:** All consumers that depend on soil evidence; this signal is evidence/readiness only and force_eligible=false

**Shared-lineage obligation:** Evidence/readiness gates have no agronomic causal vote. They gate eligibility of downstream evidence; no readiness score can be added to agronomic Force.

**Explicit non-mechanism / deferred dispositions:**

- All six records are evidence/readiness gates; `force_eligible=false`.

**Named contextual records:** 6

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `SOIL_EVIDENCE_AVAILABILITY_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |
| `SOIL_OBSERVATION_INTEGRITY_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |
| `SOIL_METHOD_APPLICABILITY_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |
| `SOIL_SOURCE_CONFLICT_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |
| `SOIL_ASSIGNMENT_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |
| `SOIL_FRESHNESS_GATE` | `EVIDENCE_GATE` | `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**. | `NOT_A_STANDALONE_FORCE_TABLE` | Gate affects evidence eligibility/readiness, not agronomic admission directly. |

### 7.F Contract-native Force / mapping section

> Preserved from Signal 07; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 12. 7-LEVEL FORCE MAPPING

##### 12.1 Not applicable by design

Global agronomic force vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

does **not apply** to `CORE_C_SOIL_ANALYSIS`.

Canonical output:

```text
force_eligible = false
```

##### 12.2 Why this matters

Wrong:

```text
poor soil-analysis readiness
→ STRONG CONTRA for a crop
```

Correct:

```text
poor readiness
→ evidence ceiling / UNKNOWN / HOLD
```

The crop is not worse because our data are worse.

##### 12.3 Integrity gate can outrank agronomic forces

Owner arbitration order preserved:

```text
legal / safety / integrity gates
→ agronomic gates
→ critical unknowns
→ forces
```

Therefore this signal may stop a comparison without becoming a negative force.

---

### 7.1 `SOIL_EVIDENCE_AVAILABILITY_GATE`

```yaml
mechanism_id: SOIL_EVIDENCE_AVAILABILITY_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Question:

```text
Is the required soil observation available?
```

Output:

```text
PASS
PARTIAL
UNKNOWN
HOLD
```

### 7.2 `SOIL_OBSERVATION_INTEGRITY_GATE`

```yaml
mechanism_id: SOIL_OBSERVATION_INTEGRITY_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Checks:

- analyte identity;
- unit;
- import mapping;
- typed-carrier parity.

Example:

```text
P Olsen 2961 mg/kg
→ HOLD
```

until identity repaired.

### 7.3 `SOIL_METHOD_APPLICABILITY_GATE`

```yaml
mechanism_id: SOIL_METHOD_APPLICABILITY_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Example:

```text
Bray P
+ calcareous/high-pH context
→ METHOD_NOT_APPLICABLE
→ P consumer receives UNKNOWN_BY_METHOD
```

### 7.4 `SOIL_SOURCE_CONFLICT_GATE`

```yaml
mechanism_id: SOIL_SOURCE_CONFLICT_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Question:

```text
Do competing source worlds change the downstream interpretation?
```

If no:

```text
PARTIAL / continue
```

If yes for a load-bearing decision:

```text
CRITICAL_UNKNOWN
→ HOLD
```

### 7.5 `SOIL_ASSIGNMENT_GATE`

```yaml
mechanism_id: SOIL_ASSIGNMENT_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Measured value with modelled field assignment:

```text
usable only at provisional evidence ceiling
```

unless consumer contract explicitly permits stronger use.

### 7.6 `SOIL_FRESHNESS_GATE`

```yaml
mechanism_id: SOIL_FRESHNESS_GATE
version: v1
source_signal: CORE_C_SOIL_ANALYSIS
mechanism_role: EVIDENCE_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `READY / PARTIAL / HOLD / UNKNOWN` for the affected evidence/consumer; **no agronomic Force**.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Analyte-specific.

A stale nitrate/S observation can HOLD one nutrition pathway while pH remains usable.

---

---

## 8. `CORE_D_RELIEF`

**Source facets:** GEOMETRY_AUTHORITY; ELEVATION_SOURCE; SLOPE_DISTRIBUTION; ASPECT; TOPO_POSITION; CURVATURE/FLOW/TWI/DEPRESSION; HETEROGENEITY; MODEL_STATUS; RELATIVE_PER-METRIC GROUPS

**Consumer envelope:** Crop/Hybrid/Sowing; water/erosion; Tillage; Operations; zoning evaluation

**Shared-lineage obligation:** Terrain-derived water/flow proxies share lineage with CORE_B and cannot be added as independent slope/wetness votes. `OPERABILITY_TERRAIN_COMPONENT` feeds CORE_E/operations, not a second operability verdict.

**Named contextual records:** 7

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `EROSION_TOPOGRAPHIC_EXPOSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `TERRAIN_WATER_ACCUMULATION_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `TERRAIN_DRYING_EXPOSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `RUNOFF_AND_INPUT_REDISTRIBUTION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `TILLAGE_TOPOGRAPHIC_CONSTRAINT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OPERABILITY_TERRAIN_COMPONENT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `SPATIAL_MANAGEMENT_ZONE_CANDIDATE` | `ZONE_EVALUATION_ROUTER` | `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an automatic prescription. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 8.F Contract-native Force / mapping section

> Preserved from Signal 08; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 14. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 14.1 Relief itself has no one force

Wrong:

```text
slope 5% = STRONG CONTRA
```

Correct:

```text
slope distribution
× rainfall
× soil
× cover
→ erosion force

same slope
× dry hot aspect
× crop
→ drying force

same slope
× machinery
× wetness
→ operability force
```

##### 14.2 Evidence ceilings

###### Declared slope/aspect only

```text
contextual force ceiling = MODERATE
```

unless independent observed evidence strengthens mechanism.

###### Standard free DEM

```text
terrain-only proxy ceiling = STRONG
hard_gate = false
```

###### Premium RTK/machine

Can support:

```text
VERY_STRONG
```

in a validated named mechanism.

###### EXTREME / BLOCK

Requires more than terrain geometry:

- safety/legal/physical impossibility;
- actual severe field condition;
- validated downstream gate.

##### 14.3 Small forces

Minor terrain differences can break ties **inside the same decision task** if:

- mechanisms independent;
- evidence sufficient;
- no shared-lineage duplicate.

No global sum.

---

### 8.1 `EROSION_TOPOGRAPHIC_EXPOSURE`

```yaml
mechanism_id: EROSION_TOPOGRAPHIC_EXPOSURE
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
slope distribution
+ slope length / contributing path
+ convexity/concavity
+ rainfall erosivity / event intensity
+ soil erodibility / texture/structure
+ cover
+ tillage/support practice
+ observed erosion evidence
```

Persistent terrain does not output erosion by itself.

### Force prior

Terrain-only Standard DEM:

```text
max standalone prior = MODERATE
```

once actual rainfall/cover/soil context enters:

```text
STRONG / VERY_STRONG
```

may become legitimate.

Actual mapped severe erosion may create a separate high-evidence state/mechanism.

No hard BLOCK from DEM slope alone.

## 13.2 `TERRAIN_WATER_ACCUMULATION_TENSION`

Inputs:

```text
TWI / convergence / lower position
+ depression candidate
+ CORE_A texture/structure
+ CORE_B drainage/wetness
+ rainfall/current water
+ crop/phase
```

Possible:

```text
wet establishment tension
waterlogging tension
root aeration tension
```

TWI alone is not waterlogging.

## 13.3 `TERRAIN_DRYING_EXPOSURE`

Inputs:

```text
upper/convex position
+ slope
+ aspect
+ solar/heat
+ rain-gap
+ texture/OM/water behaviour
+ crop
```

South-facing exposure becomes important only when:

- slope meaningfully exposes aspect;
- thermal/water context makes it relevant.

On flat fields:

```text
ASPECT mechanism = INACTIVE
```

## 13.4 `RUNOFF_AND_INPUT_REDISTRIBUTION`

Inputs:

```text
slope
+ flow concentration
+ rainfall
+ soil cover
+ management
```

May influence:

- nutrient loss/redistribution;
- soil-applied product movement;
- establishment.

No product-level recommendation here.

## 13.5 `TILLAGE_TOPOGRAPHIC_CONSTRAINT`

Inputs:

```text
slope distribution
+ concentrated flow paths
+ actual tillage operation
+ erosion context
+ machinery
```

`CORE_D` makes tillage orientation/operation mechanism relevant.

It does not prescribe a tillage operation by itself.

## 13.6 `OPERABILITY_TERRAIN_COMPONENT`

Inputs:

```text
slope
+ wet accumulation/depressions
+ access geometry
+ actual wetness
+ machinery limits
+ operation timing
```

Final operability verdict belongs `CORE_E` / operations layer.

## 13.7 `SPATIAL_MANAGEMENT_ZONE_CANDIDATE`

If terrain creates stable internal zones:

```text
upper dry
lower wet
convex erosion-prone
convergent flow
```

then terrain can justify:

```text
zonal evaluation
```

not automatically zonal prescription.

---

### 8.2 `TERRAIN_WATER_ACCUMULATION_TENSION`

```yaml
mechanism_id: TERRAIN_WATER_ACCUMULATION_TENSION
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
TWI / convergence / lower position
+ depression candidate
+ CORE_A texture/structure
+ CORE_B drainage/wetness
+ rainfall/current water
+ crop/phase
```

Possible:

```text
wet establishment tension
waterlogging tension
root aeration tension
```

TWI alone is not waterlogging.

### 8.3 `TERRAIN_DRYING_EXPOSURE`

```yaml
mechanism_id: TERRAIN_DRYING_EXPOSURE
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
upper/convex position
+ slope
+ aspect
+ solar/heat
+ rain-gap
+ texture/OM/water behaviour
+ crop
```

South-facing exposure becomes important only when:

- slope meaningfully exposes aspect;
- thermal/water context makes it relevant.

On flat fields:

```text
ASPECT mechanism = INACTIVE
```

### 8.4 `RUNOFF_AND_INPUT_REDISTRIBUTION`

```yaml
mechanism_id: RUNOFF_AND_INPUT_REDISTRIBUTION
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
slope
+ flow concentration
+ rainfall
+ soil cover
+ management
```

May influence:

- nutrient loss/redistribution;
- soil-applied product movement;
- establishment.

No product-level recommendation here.

### 8.5 `TILLAGE_TOPOGRAPHIC_CONSTRAINT`

```yaml
mechanism_id: TILLAGE_TOPOGRAPHIC_CONSTRAINT
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
slope distribution
+ concentrated flow paths
+ actual tillage operation
+ erosion context
+ machinery
```

`CORE_D` makes tillage orientation/operation mechanism relevant.

It does not prescribe a tillage operation by itself.

### 8.6 `OPERABILITY_TERRAIN_COMPONENT`

```yaml
mechanism_id: OPERABILITY_TERRAIN_COMPONENT
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
slope
+ wet accumulation/depressions
+ access geometry
+ actual wetness
+ machinery limits
+ operation timing
```

Final operability verdict belongs `CORE_E` / operations layer.

### 8.7 `SPATIAL_MANAGEMENT_ZONE_CANDIDATE`

```yaml
mechanism_id: SPATIAL_MANAGEMENT_ZONE_CANDIDATE
version: v1
source_signal: CORE_D_RELIEF
mechanism_role: ZONE_EVALUATION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an automatic prescription.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

If terrain creates stable internal zones:

```text
upper dry
lower wet
convex erosion-prone
convergent flow
```

then terrain can justify:

```text
zonal evaluation
```

not automatically zonal prescription.

---

---

## 9. `CORE_E_OPERABILITY`

**Source facets:** ENTRY_ACCESS; HEADLAND_CONSTRAINT; GEOMETRY_CONSTRAINT; OBSTACLE_CONSTRAINT; WET_TRAFFICABILITY_PATTERN; IMPASSABILITY_PATTERN; OPERATION_DELAY_PATTERN; POST_RAIN_ENTRY_LAG; OPERATION_SCOPE; CAUSE_ATTRIBUTION; COVERAGE

**Consumer envelope:** Operations; Sowing; Protection timing; Harvest; Tillage; any operation-specific feasibility consumer

**Shared-lineage obligation:** Operation-specific operability is one mechanism instance per field × operation × context. Wet trafficability may consume CORE_A/B/D carriers as one operability voice; those carriers do not stack independently.

**Named contextual records:** 7

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `ENTRY_FEASIBILITY` | `CONSTRAINT_OR_GATE` | `INACTIVE` or 7-level Force; verified physical impossibility may emit `BLOCK`. | `EXPLICIT_OUTPUT_VOCABULARY__MACHINE/GEOMETRY_BINDING_REQUIRED` | Hard gate permitted only for verified physical impossibility against the exact machine/operation envelope. |
| `HEADLAND_TURNING_CONSTRAINT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `WET_TRAFFICABILITY_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `FIELD_CAUSED_TIMING_TENSION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OBSTACLE_EXECUTION_CONSTRAINT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `GEOMETRY_EXECUTION_CONSTRAINT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `OPERABILITY_ZONE_CANDIDATE` | `ZONE_EVALUATION_ROUTER` | `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an automatic prescription. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 9.F Contract-native Force / mapping section

> Preserved from Signal 09; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 14. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 14.1 No universal `CORE_E` force

Wrong:

```text
Field A operability = STRONG CONTRA
```

Correct:

```text
Field A
× HARVEST
× heavy loaded cart
× wet context
→ VERY_STRONG wet-trafficability tension

same Field
× SPRAYING
× dry context
→ MINIMAL
```

##### 14.2 Evidence-family ceilings

###### Spatial proxy only

```text
max = MODERATE
```

unless independent operational evidence exists.

###### Declared constraint

```text
max = STRONG
```

by default.

Can be higher only when declaration refers to a directly verifiable physical condition.

###### Recurrent observed event pattern

Can support:

```text
STRONG / VERY_STRONG
```

depending on operation/context.

###### Confirmed structural impossibility

Can support:

```text
EXTREME / BLOCK
```

inside the matching operation.

##### 14.3 Force does not equal frequency

A rare constraint can be EXTREME when it activates.

A frequent minor inconvenience can remain WEAK/MODERATE.

Keep separate:

```text
recurrence
severity/force
confidence
```

##### 14.4 Small operational forces can break ties

Only:

- within same task;
- causally relevant;
- independent lineage;
- after higher-priority tasks.

No global aggregation.

---

### 9.1 `ENTRY_FEASIBILITY`

```yaml
mechanism_id: ENTRY_FEASIBILITY
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: CONSTRAINT_OR_GATE
force_mapping_status: EXPLICIT_OUTPUT_VOCABULARY__MACHINE/GEOMETRY_BINDING_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE` or 7-level Force; verified physical impossibility may emit `BLOCK`.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
entry usable width / geometry
+ permanent obstacle
+ machine transport envelope
+ required safety clearance
+ operation
```

Outputs:

```text
INACTIVE
MINIMAL
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
BLOCK
```

### Hard gate

A verified physical impossibility may legitimately produce:

```text
BLOCK
```

Example:

```text
verified bridge load/width
< required machine envelope
```

This is not a score.

It is a direct physical gate.

## 13.2 `HEADLAND_TURNING_CONSTRAINT`

Inputs:

```text
usable headland geometry
+ corner geometry
+ machine turning envelope
+ operation
```

May affect:

- overlap;
- missed area;
- maneuver count;
- execution complexity.

No universal field penalty.

## 13.3 `WET_TRAFFICABILITY_CONTEXT`

Inputs:

```text
recurrent wet-trafficability pattern
+ current wetness/rain
+ CORE_B drainage/water
+ CORE_D depression/TWI
+ CORE_A texture/structure
+ machine class / ground load
+ operation
```

This is the main reostat mechanism.

### Key rule

Current rain/moisture changes the **active force**.

It does not recalculate persistent CORE_E.

## 13.4 `FIELD_CAUSED_TIMING_TENSION`

Inputs:

```text
confirmed recurrent field delay pattern
+ operation
+ current decision window
+ crop phase / agronomic deadline
```

Example:

```text
2-day delay
```

may be:

- irrelevant for one operation;
- severe near a critical sowing/protection window.

Therefore delay duration has no universal force.

## 13.5 `OBSTACLE_EXECUTION_CONSTRAINT`

Inputs:

```text
obstacle geometry
+ operation path
+ machine
```

Can be local/zone-specific.

## 13.6 `GEOMETRY_EXECUTION_CONSTRAINT`

Inputs:

```text
field necks / disconnected sections / corners
+ operation width/turning
+ path planning
```

## 13.7 `OPERABILITY_ZONE_CANDIDATE`

Stable repeated operationally different zones can justify:

```text
zonal execution planning
```

not automatic agronomic prescription.

---

### 9.2 `HEADLAND_TURNING_CONSTRAINT`

```yaml
mechanism_id: HEADLAND_TURNING_CONSTRAINT
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
usable headland geometry
+ corner geometry
+ machine turning envelope
+ operation
```

May affect:

- overlap;
- missed area;
- maneuver count;
- execution complexity.

No universal field penalty.

### 9.3 `WET_TRAFFICABILITY_CONTEXT`

```yaml
mechanism_id: WET_TRAFFICABILITY_CONTEXT
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
recurrent wet-trafficability pattern
+ current wetness/rain
+ CORE_B drainage/water
+ CORE_D depression/TWI
+ CORE_A texture/structure
+ machine class / ground load
+ operation
```

This is the main reostat mechanism.

### Key rule

Current rain/moisture changes the **active force**.

It does not recalculate persistent CORE_E.

### 9.4 `FIELD_CAUSED_TIMING_TENSION`

```yaml
mechanism_id: FIELD_CAUSED_TIMING_TENSION
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
confirmed recurrent field delay pattern
+ operation
+ current decision window
+ crop phase / agronomic deadline
```

Example:

```text
2-day delay
```

may be:

- irrelevant for one operation;
- severe near a critical sowing/protection window.

Therefore delay duration has no universal force.

### 9.5 `OBSTACLE_EXECUTION_CONSTRAINT`

```yaml
mechanism_id: OBSTACLE_EXECUTION_CONSTRAINT
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
obstacle geometry
+ operation path
+ machine
```

Can be local/zone-specific.

### 9.6 `GEOMETRY_EXECUTION_CONSTRAINT`

```yaml
mechanism_id: GEOMETRY_EXECUTION_CONSTRAINT
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
field necks / disconnected sections / corners
+ operation width/turning
+ path planning
```

### 9.7 `OPERABILITY_ZONE_CANDIDATE`

```yaml
mechanism_id: OPERABILITY_ZONE_CANDIDATE
version: v1
source_signal: CORE_E_OPERABILITY
mechanism_role: ZONE_EVALUATION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an automatic prescription.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Stable repeated operationally different zones can justify:

```text
zonal execution planning
```

not automatic agronomic prescription.

---

---

## 10. `MEM_A_ROTATION_PATTERN`

**Source facets:** HISTORY_AVAILABILITY; CALENDAR_SEQUENCE; PREDECESSOR; CROP_IDENTITY; BOTANICAL_FAMILY; HOST_GROUPS; COUNTS/SHARES/DIVERSITY DESCRIPTORS; REPEATS/RUNS/TRANSITIONS; CROP/FAMILY/HOST RETURN_INTERVALS; COVERAGE/SPLIT-MERGE

**Consumer envelope:** Rotation; Crop Selection; Protection/disease/pest/weed host-continuity consumers

**Shared-lineage obligation:** Rotation descriptors are not forces. Host continuity combined with MEM_B biological recurrence is one named biological-pressure mechanism, not two votes. Unknown years can preserve risk but cannot manufacture safety.

**Named contextual records:** 6

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `IMMEDIATE_PREDECESSOR_COMPATIBILITY` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `RETURN_INTERVAL_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `BOTANICAL_FAMILY_RECURRENCE_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `HOST_CONTINUITY_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `ROTATION_CONCENTRATION_CONTEXT` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `ROTATION_UNKNOWN_GATE` | `CRITICAL_UNKNOWN_GATE` | `CRITICAL_UNKNOWN / HOLD` when missing history can change a load-bearing conclusion; otherwise `INACTIVE`. | `NOT_A_STANDALONE_FORCE_TABLE` | May HOLD a comparison; UNKNOWN is not a weak negative force. |

### 10.F Contract-native Force / mapping section

> Preserved from Signal 10; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 22. 7-LEVEL FORCE MAPPING

Global vocabulary remains:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 22.1 MEM_A descriptors have no intrinsic force

```text
H = 1.56
→ no force

top family share = 62.5%
→ no force

max crop run = 1
→ no PRO
```

##### 22.2 Return-interval mechanism interface

Current downstream code already uses the measured quantity:

```text
gapYears / minReturnYears
```

inside one return-interval mechanism rather than converting generic states to numbers.

This is acceptable **only as a mechanism-local comparison**, not as MEM_A state and not as a cross-mechanism score.

Final 7-band mapping must be:

```text
owned by RETURN_INTERVAL mechanism
versioned
candidate/rule specific
```

Signal 10 does not invent universal band cutoffs.

##### 22.3 Exact vs censored evidence

A censored return interval may still establish strong concern if known evidence already proves the interval cannot be satisfied.

But censored history cannot prove “safe interval observed” when an unknown year could contain a newer occurrence.

This asymmetry is canonical:

```text
UNKNOWN can preserve proven risk
UNKNOWN cannot manufacture safety
```

---

### 10.1 `IMMEDIATE_PREDECESSOR_COMPATIBILITY`

```yaml
mechanism_id: IMMEDIATE_PREDECESSOR_COMPATIBILITY
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_A immediate predecessor
+ candidate crop
+ Rotation Engine pair rule
```

If predecessor unknown:

```text
UNKNOWN_ACTIVATION
```

No use of last known crop as substitute.

## 21.2 `RETURN_INTERVAL_PRESSURE`

Inputs:

```text
MEM_A observed/censored last occurrence gap
+ candidate crop
+ candidate-specific minimum return rule
+ rule evidence
```

MEM_A does not carry the force.

## 21.3 `BOTANICAL_FAMILY_RECURRENCE_CONTEXT`

Inputs:

```text
candidate family
+ historical family sequence
+ accepted mechanism/rule
```

Family repetition by itself is not negative.

## 21.4 `HOST_CONTINUITY_PRESSURE`

Inputs:

```text
candidate host membership
+ MEM_A historical host membership
+ biological-object mechanism
+ MEM_B observed pressure if available
+ current environment where relevant
```

## 21.5 `ROTATION_CONCENTRATION_CONTEXT`

May read:

- top crop share;
- top family share;
- crop H/effective number;
- family H/effective number.

But:

```text
no universal concentration force
```

A mechanism must state **why concentration matters for this candidate/object/task**.

## 21.6 `ROTATION_UNKNOWN_GATE`

If unknown years can alter a load-bearing predecessor/return conclusion:

```text
CRITICAL_UNKNOWN
→ HOLD
```

may be correct.

Unknown is not a weak negative force.

---

### 10.2 `RETURN_INTERVAL_PRESSURE`

```yaml
mechanism_id: RETURN_INTERVAL_PRESSURE
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_A observed/censored last occurrence gap
+ candidate crop
+ candidate-specific minimum return rule
+ rule evidence
```

MEM_A does not carry the force.

### 10.3 `BOTANICAL_FAMILY_RECURRENCE_CONTEXT`

```yaml
mechanism_id: BOTANICAL_FAMILY_RECURRENCE_CONTEXT
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
candidate family
+ historical family sequence
+ accepted mechanism/rule
```

Family repetition by itself is not negative.

### 10.4 `HOST_CONTINUITY_PRESSURE`

```yaml
mechanism_id: HOST_CONTINUITY_PRESSURE
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
candidate host membership
+ MEM_A historical host membership
+ biological-object mechanism
+ MEM_B observed pressure if available
+ current environment where relevant
```

### 10.5 `ROTATION_CONCENTRATION_CONTEXT`

```yaml
mechanism_id: ROTATION_CONCENTRATION_CONTEXT
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

May read:

- top crop share;
- top family share;
- crop H/effective number;
- family H/effective number.

But:

```text
no universal concentration force
```

A mechanism must state **why concentration matters for this candidate/object/task**.

### 10.6 `ROTATION_UNKNOWN_GATE`

```yaml
mechanism_id: ROTATION_UNKNOWN_GATE
version: v1
source_signal: MEM_A_ROTATION_PATTERN
mechanism_role: CRITICAL_UNKNOWN_GATE
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `CRITICAL_UNKNOWN / HOLD` when missing history can change a load-bearing conclusion; otherwise `INACTIVE`.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

If unknown years can alter a load-bearing predecessor/return conclusion:

```text
CRITICAL_UNKNOWN
→ HOLD
```

may be correct.

Unknown is not a weak negative force.

---

---

## 11. `MEM_B_DISEASE`

**Source facets:** OBSERVATION; CANONICAL_IDENTITY; COVERAGE; DIAGNOSTIC; RECURRENCE; HOST/CROP/PHASE; SPATIAL_SCOPE; MODELLED/PROXY; RECENCY; PROVENANCE/UNCERTAINTY

**Consumer envelope:** Crop Selection; Hybrid/Variety; Protection; Scouting/Monitoring

**Shared-lineage obligation:** One canonical disease/object lineage per mechanism. MEM_A host continuity is context/corroboration inside disease recurrence, not an independent extra vote. Modelled/proxy pressure does not stack with the same observed outcome without lineage review.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `DISEASE_RECURRENCE_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `CURRENT_DISEASE_ACTIVATION` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `HYBRID_DISEASE_RESISTANCE_MATCH` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PROTECTION_DISEASE_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `DISEASE_SCOUTING_PRIORITY` | `FOLLOWUP_OR_ACQUISITION_ROUTER` | Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 11.F Contract-native Force / mapping section

> Preserved from Signal 11; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 26. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 26.1 No force from `MEM_B` state alone

Wrong:

```text
RECURRENT_OBSERVED = STRONG
```

Correct:

```text
RECURRENT_OBSERVED
× candidate host
× disease biology
× recency
× current weather
× resistance
→ contextual force
```

##### 26.2 `NO_POSITIVE_RECORD`

Produces:

```text
NO positive force
NO negative force
```

Usually:

```text
UNKNOWN / INACTIVE depending mechanism applicability
```

It never gives a crop “safety bonus”.

##### 26.3 `NOT_OBSERVED_WITH_COVERAGE`

May lower current disease concern **inside the matching scope/window**, but:

- does not erase older memory;
- does not prove future safety;
- does not create universal PRO.

##### 26.4 Modelled/proxy pressure

By Owner rule it may create even:

```text
VERY_STRONG tension
```

if the model/context justifies it.

But:

```text
hard BLOCK by default = forbidden
```

unless an independent gate contract exists.

##### 26.5 Observed recurrence

Can support:

```text
STRONG / VERY_STRONG / EXTREME
```

in a disease-specific mechanism.

But no cross-disease sum.

---

### 11.1 `DISEASE_RECURRENCE_PRESSURE`

```yaml
mechanism_id: DISEASE_RECURRENCE_PRESSURE
version: v1
source_signal: MEM_B_DISEASE
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
same canonical disease recurrence
+ recency
+ host continuity
+ disease persistence biology
+ current candidate host status
+ current environment
```

Persistent MEM_B supplies recurrence evidence.

Layer 2 decides force.

## 25.2 `CURRENT_DISEASE_ACTIVATION`

Inputs:

```text
MEM_B memory
+ current host crop
+ crop phase
+ current/forecast weather
+ current scouting
```

No current weather inside persistent memory.

## 25.3 `HYBRID_DISEASE_RESISTANCE_MATCH`

Inputs:

```text
MEM_B disease identity/history
+ candidate hybrid/variety resistance evidence
+ current disease relevance
```

This may become a high-priority Hybrid task.

No generic hybrid bonus from “more resistance traits”.

## 25.4 `PROTECTION_DISEASE_CONTEXT`

Inputs:

```text
disease observation/memory
+ current crop/phase
+ current weather
+ active ingredient/object evidence
```

Output may inform Protection layer.

MEM_B itself does not recommend a product.

## 25.5 `DISEASE_SCOUTING_PRIORITY`

If:

```text
host continuity
+ modelled pressure
+ relevant weather
+ no adequate current observation
```

system can generate:

```text
SCOUTING_TASK / DATA GAP
```

rather than invent disease presence.

---

### 11.2 `CURRENT_DISEASE_ACTIVATION`

```yaml
mechanism_id: CURRENT_DISEASE_ACTIVATION
version: v1
source_signal: MEM_B_DISEASE
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_B memory
+ current host crop
+ crop phase
+ current/forecast weather
+ current scouting
```

No current weather inside persistent memory.

### 11.3 `HYBRID_DISEASE_RESISTANCE_MATCH`

```yaml
mechanism_id: HYBRID_DISEASE_RESISTANCE_MATCH
version: v1
source_signal: MEM_B_DISEASE
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_B disease identity/history
+ candidate hybrid/variety resistance evidence
+ current disease relevance
```

This may become a high-priority Hybrid task.

No generic hybrid bonus from “more resistance traits”.

### 11.4 `PROTECTION_DISEASE_CONTEXT`

```yaml
mechanism_id: PROTECTION_DISEASE_CONTEXT
version: v1
source_signal: MEM_B_DISEASE
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
disease observation/memory
+ current crop/phase
+ current weather
+ active ingredient/object evidence
```

Output may inform Protection layer.

MEM_B itself does not recommend a product.

### 11.5 `DISEASE_SCOUTING_PRIORITY`

```yaml
mechanism_id: DISEASE_SCOUTING_PRIORITY
version: v1
source_signal: MEM_B_DISEASE
mechanism_role: FOLLOWUP_OR_ACQUISITION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

If:

```text
host continuity
+ modelled pressure
+ relevant weather
+ no adequate current observation
```

system can generate:

```text
SCOUTING_TASK / DATA GAP
```

rather than invent disease presence.

---

---

## 12. `MEM_B_PEST`

**Source facets:** OBSERVATION; PRESSURE; IDENTITY/TYPE; LIFE_STAGE; ABUNDANCE/COUNT; INJURY; TRAP; SAMPLING_METHOD/UNIT; MIGRATION/RESIDENCY; HOST/CROP/PHASE; COVERAGE; BENEFICIAL_CONTEXT; SPATIAL/RECURRENCE

**Consumer envelope:** Crop/Protection; Scouting; pest timing; soil-pest context

**Shared-lineage obligation:** One pest/object lineage per task. Trap, field count, injury and migration can be different carriers but must not stack when they describe the same current pest pressure. Beneficials modify a pest-specific mechanism only when validated.

**Named contextual records:** 6

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `PEST_CURRENT_ABUNDANCE_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PEST_HISTORICAL_RECURRENCE_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PEST_MIGRATION_ALERT` | `FOLLOWUP_OR_ACQUISITION_ROUTER` | Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PEST_INJURY_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `BIOLOGICAL_CONTROL_BUFFER` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `SOIL_PEST_ESTABLISHMENT_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 12.F Contract-native Force / mapping section

> Preserved from Signal 12; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 28. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 28.1 No force from memory state alone

Wrong:

```text
RECURRENT_OBSERVED pest
→ STRONG
```

Correct:

```text
pest memory
× crop/phase
× relevant life stage
× current abundance
× threshold rule
× weather/phenology
× beneficials
× candidate tolerance
→ Force
```

##### 28.2 No positive safety force from no record

```text
NO_POSITIVE_RECORD
```

does not create SUPPORT.

##### 28.3 Trap proxy ceiling

Trap/migration proxy alone can make scouting priority strong.

It does not usually justify a treatment `BLOCK/GATE`.

##### 28.4 Modelled/proxy load-bearing

By Owner decision:

```text
MODELLED / PROXY
```

may become very strong contextual tension if validated.

But hard treatment gate requires separate evidence/rule.

---

### 12.1 `PEST_CURRENT_ABUNDANCE_PRESSURE`

```yaml
mechanism_id: PEST_CURRENT_ABUNDANCE_PRESSURE
version: v1
source_signal: MEM_B_PEST
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
current direct abundance
+ correct stage
+ crop phase
+ threshold
+ population trend where required
```

Primary treatment-relevance mechanism.

### 12.2 `PEST_HISTORICAL_RECURRENCE_CONTEXT`

```yaml
mechanism_id: PEST_HISTORICAL_RECURRENCE_CONTEXT
version: v1
source_signal: MEM_B_PEST
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_B direct recurrence
+ recency
+ pest biology
+ host continuity
+ current crop
```

Raises relevance/scouting priority where causal.

### 12.3 `PEST_MIGRATION_ALERT`

```yaml
mechanism_id: PEST_MIGRATION_ALERT
version: v1
source_signal: MEM_B_PEST
mechanism_role: FOLLOWUP_OR_ACQUISITION_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Follow-up/scouting/measurement task, contextual alert or `UNKNOWN`; no standalone agronomic score.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
regional/trap signal
+ degree-day/stage model
+ host crop
+ current phase
```

Output:

```text
scouting timing / pressure possibility
```

not pest-observed state.

### 12.4 `PEST_INJURY_PRESSURE`

```yaml
mechanism_id: PEST_INJURY_PRESSURE
version: v1
source_signal: MEM_B_PEST
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
measured crop injury
+ confirmed/probable pest attribution
+ crop phase
+ recovery potential
```

### 12.5 `BIOLOGICAL_CONTROL_BUFFER`

```yaml
mechanism_id: BIOLOGICAL_CONTROL_BUFFER
version: v1
source_signal: MEM_B_PEST
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
pest abundance
+ beneficial abundance
+ validated pest-specific relation
```

Can modify current action.

No global predator score.

### 12.6 `SOIL_PEST_ESTABLISHMENT_PRESSURE`

```yaml
mechanism_id: SOIL_PEST_ESTABLISHMENT_PRESSURE
version: v1
source_signal: MEM_B_PEST
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

For relevant soil pests:

```text
soil-stage memory
+ crop
+ soil/temperature/moisture
+ current sampling
```

Separate from foliar pest mechanisms.

---

---

## 13. `MEM_B_WEED`

**Source facets:** OBSERVATION; PRESSURE; CANONICAL_IDENTITY; AGRONOMIC_ROLE; ABOVE_GROUND_POPULATION; GROWTH_STAGE/COHORT; DENSITY/COVER/FREQUENCY/PATCH; SEEDBANK; PERSISTENCE/PERENNIAL_PROPAGULES; REPRODUCTION/SEED_RETURN; POST_TREATMENT_SURVIVAL; RESISTANCE_SEAM; COVERAGE/RECURRENCE/SPATIAL

**Consumer envelope:** Crop/Protection; Scouting; weed management context; resistance seam to MEM_C

**Shared-lineage obligation:** One weed/object/population lineage per task. Post-treatment survival and MEM_C resistance suspicion share a resistance seam; survival ≠ resistance and must not become two votes.

**Named contextual records:** 8

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `CURRENT_WEED_COMPETITION_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `WEED_EMERGENCE_RECURRENCE_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `SEEDBANK_PERSISTENCE_CONTEXT` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PERENNIAL_PATCH_PERSISTENCE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `VOLUNTEER_CONTROL_CONTEXT` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PARASITIC_WEED_HOST_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `HERBICIDE_RESPONSE_ANOMALY` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `WEED_RESISTANCE_SELECTION_PRESSURE` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 13.F Contract-native Force / mapping section

> Preserved from Signal 13; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 33. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 33.1 No force from recurrence alone

Wrong:

```text
RECURRENT_OBSERVED
→ STRONG weed pressure
```

Correct:

```text
recurrence
× current crop
× current weed stage
× density/spatial pattern
× seedbank/persistence evidence
× control context
→ contextual force
```

##### 33.2 No safety force from no record

`NO_POSITIVE_RECORD` gives no PRO.

##### 33.3 Seedbank proxy

Can generate strong relevance/scouting pressure if validated.

No hard BLOCK by default.

##### 33.4 Confirmed resistance

Even confirmed resistance does not imply:

```text
crop BLOCK
```

universally.

It constrains specific Protection mechanisms / MoA choices.

##### 33.5 Cross-weed noncompensation

High thistle pressure is not compensated by low lambsquarters pressure.

Different species/mechanisms remain separate.

---

### 13.1 `CURRENT_WEED_COMPETITION_PRESSURE`

```yaml
mechanism_id: CURRENT_WEED_COMPETITION_PRESSURE
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
current weed identity
+ density/cover/spatial distribution
+ crop
+ crop phase
+ weed stage
+ water/nutrient context
```

Persistent memory can provide prior relevance.

Current observations drive current force.

### 13.2 `WEED_EMERGENCE_RECURRENCE_CONTEXT`

```yaml
mechanism_id: WEED_EMERGENCE_RECURRENCE_CONTEXT
version: v1
source_signal: MEM_B_WEED
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
historical recurrence
+ emergence timing
+ species biology
+ current tillage/weather
```

May raise scouting/early-control relevance.

### 13.3 `SEEDBANK_PERSISTENCE_CONTEXT`

```yaml
mechanism_id: SEEDBANK_PERSISTENCE_CONTEXT
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
measured/modelled seedbank
+ species persistence
+ current crop/management
```

Separate from current emerged density.

### 13.4 `PERENNIAL_PATCH_PERSISTENCE`

```yaml
mechanism_id: PERENNIAL_PATCH_PERSISTENCE
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
recurrent mapped patch
+ vegetative persistence mode
+ tillage/control history
```

### 13.5 `VOLUNTEER_CONTROL_CONTEXT`

```yaml
mechanism_id: VOLUNTEER_CONTROL_CONTEXT
version: v1
source_signal: MEM_B_WEED
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
volunteer crop identity
+ source trait/hybrid if known
+ current crop
+ current weed stage
+ Protection options
```

### 13.6 `PARASITIC_WEED_HOST_PRESSURE`

```yaml
mechanism_id: PARASITIC_WEED_HOST_PRESSURE
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
broomrape memory
+ sunflower host history/current crop
+ hybrid resistance/race evidence
+ field patch/seedbank proxy
```

No current product recommendation in MEM_B.

### 13.7 `HERBICIDE_RESPONSE_ANOMALY`

```yaml
mechanism_id: HERBICIDE_RESPONSE_ANOMALY
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
post-treatment survival
+ application details
+ weed stage
+ weather
+ expected spectrum
+ untreated comparator
```

Output can be:

```text
APPLICATION_CONTEXT_FAILURE_POSSIBLE
RESISTANCE_PATTERN_SUSPECTED
UNKNOWN_CAUSE
```

### 13.8 `WEED_RESISTANCE_SELECTION_PRESSURE`

```yaml
mechanism_id: WEED_RESISTANCE_SELECTION_PRESSURE
version: v1
source_signal: MEM_B_WEED
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
MEM_B weed identity/survival
+ MEM_C repeated MoA
+ resistance evidence
```

The final suspicion/confirmation belongs `MEM_C`/Protection governance.

---

---

## 14. `MEM_C_HERBICIDE_MOA_LEGACY`

**Source facets:** APPLICATION_HISTORY; AI_EXPOSURE; MOA_EXPOSURE; SEASON_EXPOSURE; REPEATED_MOA_EXPOSURE; CONSECUTIVE_MOA_EXPOSURE; WEED_LINKED_SELECTION_PRESSURE; EXPOSURE_COVERAGE; CARRYOVER_READINESS; RESISTANCE_EVIDENCE

**Consumer envelope:** Rotation/candidate crop plant-back; Protection resistance/MoA; carryover; weed resistance context

**Shared-lineage obligation:** Product → composition → active ingredient → MoA is one hierarchical lineage. Repeated MoA exposure ≠ resistance. Carryover consumes one application/AI event plus pH/OM/weather/soil context as one plant-back mechanism. MEM_B weed evidence and MEM_C resistance evidence must not duplicate.

**Named contextual records:** 5

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `WEED_SELECTION_PRESSURE_HISTORY` | `FORCE_OR_CONSTRAINT_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `RESISTANCE_SUSPICION` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `RESISTANCE_CONFIRMED_CONSTRAINT` | `CONSTRAINT_OR_GATE` | Strong contextual constraint on the matching Protection option; admission effect is mechanism-specific, not a universal field score. | `DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED` | Can strongly constrain the matching AI/MoA option when resistance identity/evidence is confirmed; do not generalize to unrelated AI/MoA. |
| `CARRYOVER_PLANTBACK` | `CONSTRAINT_OR_GATE` | `INACTIVE / UNKNOWN / Force / BLOCK`; `BLOCK` only from valid AI-specific plant-back restriction/contract. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | Hard gate permitted only with valid, applicable plant-back/legal/AI-specific contract and required application/context evidence. |
| `CARRYOVER_GROUP_FALLBACK` | `CONTEXTUAL_MECHANISM` | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it. | `UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 14.F Contract-native Force / mapping section

> Preserved from Signal 14; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 39. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 39.1 Persistent MEM_C does not carry universal Force

Wrong:

```text
HRAC 2 used 6 seasons
→ STRONG
```

Correct:

```text
6-season exposure
→ persistent descriptor
```

Current mechanism interprets it.

##### 39.2 Confirmed resistance

For a current herbicide mechanism that relies on a confirmed ineffective AI/MoA:

```text
EXTREME / BLOCK
```

can be legitimate **for that option**.

It is not a whole-crop/whole-field block.

##### 39.3 Carryover

Verified legal/physical plant-back restriction can be:

```text
BLOCK
```

for the affected candidate.

Group fallback / incomplete model cannot hard-BLOCK by default.

---

### 14.1 `WEED_SELECTION_PRESSURE_HISTORY`

```yaml
mechanism_id: WEED_SELECTION_PRESSURE_HISTORY
version: v1
source_signal: MEM_C_HERBICIDE_MOA_LEGACY
mechanism_role: FORCE_OR_CONSTRAINT_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
canonical MoA exposures
+ weed population relevance
+ exposure timing/spatial overlap
+ survivor/reproduction evidence
```

Output:

contextual tension / scouting / Protection relevance.

### 14.2 `RESISTANCE_SUSPICION`

```yaml
mechanism_id: RESISTANCE_SUSPICION
version: v1
source_signal: MEM_C_HERBICIDE_MOA_LEGACY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
selection history
+ same weed survival
+ adequate treatment context
+ repeat pattern
```

### 14.3 `RESISTANCE_CONFIRMED_CONSTRAINT`

```yaml
mechanism_id: RESISTANCE_CONFIRMED_CONSTRAINT
version: v1
source_signal: MEM_C_HERBICIDE_MOA_LEGACY
mechanism_role: CONSTRAINT_OR_GATE
force_mapping_status: DIRECTION/CEILING_PARTIAL__EXACT_CONTEXT_MAPPING_NOT_GLOBALLY_CLOSED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Strong contextual constraint on the matching Protection option; admission effect is mechanism-specific, not a universal field score.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
confirmed resistance relation
+ current weed
+ current candidate AI/MoA
```

Can strongly constrain a current Protection option.

### 14.4 `CARRYOVER_PLANTBACK`

```yaml
mechanism_id: CARRYOVER_PLANTBACK
version: v1
source_signal: MEM_C_HERBICIDE_MOA_LEGACY
mechanism_role: CONSTRAINT_OR_GATE
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / Force / BLOCK`; `BLOCK` only from valid AI-specific plant-back restriction/contract.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
last relevant AI application
+ date/rate
+ degradation context
+ candidate crop
+ elapsed time
+ candidate trait
```

Can be a hard gate when supported by a valid plant-back restriction/contract.

### 14.5 `CARRYOVER_GROUP_FALLBACK`

```yaml
mechanism_id: CARRYOVER_GROUP_FALLBACK
version: v1
source_signal: MEM_C_HERBICIDE_MOA_LEGACY
mechanism_role: CONTEXTUAL_MECHANISM
force_mapping_status: UNRESOLVED_OR_MECHANISM_SPECIFIC__DO_NOT_INVENT_FORCE_CELLS
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EXTREME`) inside this named mechanism; `BLOCK` only if a separate explicit gate contract allows it.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** Contract supplies activation limits/counter-conditions in the source-native specification below. Missing required context is not treated as falsification; it becomes UNKNOWN/HOLD or INACTIVE only where applicability is proven absent.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
HRAC group
+ MODELLED expert sensitivity mapping
+ candidate crop
```

Produces provisional tension/readiness.

No hard BLOCK by default from proxy fallback.

---

---

## 15. `MEM_D_YIELD_PERFORMANCE`

**Source facets:** OBSERVATION_READINESS; PEER/REFERENCE_SET; ANNUAL_INDEX; GENERAL_RELATIVE_INDEX; CROP_SPECIFIC_INDEX; RAW_YIELD_CV; RELATIVE_INDEX_CV; OBSERVED_MIN/MAX; ROBUST_HINGES; ANCHOR_POSITION; REFERENCE_SEPARATION; RANK/5-GROUP; BOOTSTRAP/RANK_INTERVAL; SEPARATION_CONFIDENCE; SAMPLE_MATURITY; HISTORICAL_STRESS; FIELD_RATING_FIREWALL

**Consumer envelope:** Crop/Hybrid/Seeding and other tasks only through named historical-fit/tie-break mechanisms; never future yield prediction

**Shared-lineage obligation:** Explicit one annual-index lineage: general/crop-specific index, CV_INDEX, min/max, hinges, rank/group, anchor and bootstrap are derived views, not independent votes. Stress response adds weather stratifier but shares annual indices. MEM_D + MEM_E same outcomes cannot stack automatically.

**Explicit non-mechanism / deferred dispositions:**

- General index/rank/group/anchor/observed tails remain descriptors unless one of the four named mechanisms consumes them.
- HISTORICAL_STRESS_RESPONSE_CONTEXT remains unresolved until the historical weather classifier is validated.

**Named contextual records:** 4

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `CROP_SPECIFIC_HISTORICAL_FIT` | `HISTORICAL_CONTEXT_OR_TIE_BREAK` | `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force. | `NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `DOWNSIDE_HISTORY_CONTEXT` | `HISTORICAL_CONTEXT_OR_TIE_BREAK` | `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force. | `NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `RELATIVE_STABILITY_CONTEXT` | `HISTORICAL_CONTEXT_OR_TIE_BREAK` | `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force. | `NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `HISTORICAL_STRESS_RESPONSE_CONTEXT` | `HISTORICAL_CONTEXT_OR_TIE_BREAK` | `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force. | `UNRESOLVED__CLASSIFIER_NOT_VALIDATED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 15.F Contract-native Force / mapping section

> Preserved from Signal 15; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 26. NO UNIVERSAL FORCE FROM MEM_D

Persistent MEM_D:

```text
direction = NEUTRAL
state_type = MEMORY
```

##### 26.1 Forbidden

```text
high general index
→ more N
→ higher seeding rate
→ intensive hybrid
```

without a named mechanism.

##### 26.2 Allowed named mechanisms

###### `CROP_SPECIFIC_HISTORICAL_FIT`

```text
candidate crop
× crop-specific relative history
× sample maturity
× current constraints
```

###### `DOWNSIDE_HISTORY_CONTEXT`

```text
observed minimum / lower hinge
× current risk-sensitive decision
× event quality
```

###### `RELATIVE_STABILITY_CONTEXT`

```text
CV_INDEX
× decision requiring consistency
× crop match
```

###### `HISTORICAL_STRESS_RESPONSE_CONTEXT`

Only after validated weather classifier.

##### 26.3 Tie-break role

Small MEM_D differences may break a tie only:

- inside one task;
- after higher-priority causal constraints;
- with adequate separation/maturity;
- without double counting.

---

### 15.1 `CROP_SPECIFIC_HISTORICAL_FIT`

```yaml
mechanism_id: CROP_SPECIFIC_HISTORICAL_FIT
version: v1
source_signal: MEM_D_YIELD_PERFORMANCE
mechanism_role: HISTORICAL_CONTEXT_OR_TIE_BREAK
force_mapping_status: NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
candidate crop
× crop-specific relative history
× sample maturity
× current constraints
```

### 15.2 `DOWNSIDE_HISTORY_CONTEXT`

```yaml
mechanism_id: DOWNSIDE_HISTORY_CONTEXT
version: v1
source_signal: MEM_D_YIELD_PERFORMANCE
mechanism_role: HISTORICAL_CONTEXT_OR_TIE_BREAK
force_mapping_status: NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
observed minimum / lower hinge
× current risk-sensitive decision
× event quality
```

### 15.3 `RELATIVE_STABILITY_CONTEXT`

```yaml
mechanism_id: RELATIVE_STABILITY_CONTEXT
version: v1
source_signal: MEM_D_YIELD_PERFORMANCE
mechanism_role: HISTORICAL_CONTEXT_OR_TIE_BREAK
force_mapping_status: NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

```text
CV_INDEX
× decision requiring consistency
× crop match
```

### 15.4 `HISTORICAL_STRESS_RESPONSE_CONTEXT`

```yaml
mechanism_id: HISTORICAL_STRESS_RESPONSE_CONTEXT
version: v1
source_signal: MEM_D_YIELD_PERFORMANCE
mechanism_role: HISTORICAL_CONTEXT_OR_TIE_BREAK
force_mapping_status: UNRESOLVED__CLASSIFIER_NOT_VALIDATED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual ordering or tie-break`; never future yield prediction or universal Force.

**Parameterization.** Load-bearing contextual parameterization is unresolved; runtime must return UNKNOWN/HOLD or remain inactive as contract specifies.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Only after validated weather classifier.

---

## 16. `MEM_E_MANAGEMENT_RESPONSE`

**Source facets:** HISTORY_READINESS; CAUSAL_QUESTION; INTERVENTION/COMPARATOR; TREATMENT_ASSIGNMENT/EXPOSURE; EXPERIMENTAL_UNIT; DESIGN/COUNTERFACTUAL_READINESS; OUTCOME; CONFOUNDERS/EFFECT_MODIFIERS; EPISTEMIC_STATE; EFFECT_STATE; UNCERTAINTY/MATERIALITY; DECLARED_RESPONSE; SHARED_OUTCOME_LINEAGE

**Consumer envelope:** Nutrition; Seeding; Tillage; Protection; Amendments; conditional response routing in the matching decision task

**Shared-lineage obligation:** Response mechanism owns intervention/comparator/outcome lineage. If yield outcomes are also in MEM_D, response evidence is not an independent performance vote. Bundled intervention supports bundle response only unless component effect is proven.

**Explicit non-mechanism / deferred dispositions:**

- Ordinary annual history that is confounded remains `UNRESOLVED_CONFOUNDED`; no response mechanism activates from correlation alone.

**Named contextual records:** 6

| mechanism_id | role | output | force mapping | hard-gate posture |
|---|---|---|---|---|
| `NUTRIENT_RESPONSE_LOCAL` | `LOCAL_RESPONSE_INTERPRETER` | `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state. | `NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `SEEDING_RESPONSE_LOCAL` | `LOCAL_RESPONSE_INTERPRETER` | `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state. | `NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `TILLAGE_RESPONSE_LOCAL` | `LOCAL_RESPONSE_INTERPRETER` | `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state. | `NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `PROTECTION_RESPONSE_LOCAL` | `LOCAL_RESPONSE_INTERPRETER` | `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state. | `NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `AMENDMENT_RESPONSE_LOCAL` | `LOCAL_RESPONSE_INTERPRETER` | `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state. | `NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |
| `CONDITIONAL_RESPONSE_ROUTER` | `CONTEXT_MODIFIER_OR_ROUTER` | Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself. | `NOT_A_STANDALONE_FORCE_TABLE` | No hard gate by default. Proxy/modelled/declared evidence never becomes BLOCK unless a separate accepted gate contract explicitly authorizes it. |

### 16.F Contract-native Force / mapping section

> Preserved from Signal 16; this is the authoritative contextual Force/gate policy for the mechanisms below. Where it leaves a cell open, the cell remains open.

#### 44. 7-LEVEL FORCE MAPPING

Global vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Separate:

```text
BLOCK
UNKNOWN
INACTIVE
```

##### 44.1 No universal force from MEM_E state

Wrong:

```text
positive response estimate
→ STRONG PRO for every decision
```

Correct:

```text
response claim
× current intervention/candidate
× context similarity
× transferability
× uncertainty
→ contextual force
```

##### 44.2 Historical evidence can be highly influential

A valid local randomized response matching current context can create:

```text
STRONG / VERY_STRONG
```

inside its named task.

##### 44.3 No hard BLOCK from weak evidence

Declared or association-only response does not hard-BLOCK by default.

##### 44.4 Physical/legal gate

A separate safety/legal/physical mechanism may BLOCK.

That is not MEM_E’s generic response score.

---

### 16.1 `NUTRIENT_RESPONSE_LOCAL`

```yaml
mechanism_id: NUTRIENT_RESPONSE_LOCAL
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: LOCAL_RESPONSE_INTERPRETER
force_mapping_status: NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
local nutrition trial response
+ current crop
+ soil status
+ current water context
+ intervention comparability
```

### 16.2 `SEEDING_RESPONSE_LOCAL`

```yaml
mechanism_id: SEEDING_RESPONSE_LOCAL
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: LOCAL_RESPONSE_INTERPRETER
force_mapping_status: NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
seeding-rate/density contrast
+ hybrid
+ row spacing
+ establishment
+ current water/field context
```

### 16.3 `TILLAGE_RESPONSE_LOCAL`

```yaml
mechanism_id: TILLAGE_RESPONSE_LOCAL
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: LOCAL_RESPONSE_INTERPRETER
force_mapping_status: NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
tillage contrast
+ soil/structure/water
+ crop
+ implementation details
```

### 16.4 `PROTECTION_RESPONSE_LOCAL`

```yaml
mechanism_id: PROTECTION_RESPONSE_LOCAL
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: LOCAL_RESPONSE_INTERPRETER
force_mapping_status: NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
treatment contrast
+ target object
+ stage
+ application quality
+ current pressure
```

### 16.5 `AMENDMENT_RESPONSE_LOCAL`

```yaml
mechanism_id: AMENDMENT_RESPONSE_LOCAL
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: LOCAL_RESPONSE_INTERPRETER
force_mapping_status: NO_UNIVERSAL_FORCE__EVIDENCE_CLASS/CONTEXT_MATCH_REQUIRED
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** `INACTIVE / UNKNOWN / contextual response evidence` inside the matching task; no universal “responsive field” state.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Inputs:

```text
lime/gypsum/amendment contrast
+ soil method
+ elapsed time
+ crop/outcome
```

### 16.6 `CONDITIONAL_RESPONSE_ROUTER`

```yaml
mechanism_id: CONDITIONAL_RESPONSE_ROUTER
version: v1
source_signal: MEM_E_MANAGEMENT_RESPONSE
mechanism_role: CONTEXT_MODIFIER_OR_ROUTER
force_mapping_status: NOT_A_STANDALONE_FORCE_TABLE
implementation_status: NO_CANONICAL_RUNTIME_BINDING_YET
```



**Output contract.** Modifier/readiness/context to another named mechanism; may change Force there but does not create an independent vote by itself.

**Parameterization.** Use only the accepted method/parameter records for this source signal. Any missing crop/candidate/weather/task mapping remains unresolved; no coder default.



**Falsifier / weakener.** No mechanism-specific falsifier is explicitly stated in the Signal Contract. Registry records this as an open falsifier field; implementation must not invent one.




**Contract-native specification (preserved, not silently generalized):**

Routes:

```text
response only under dry context
response only in lower zone
response only for crop X
```

No one universal “responsive Field”.

---

---

# 6. CROSS-SIGNAL SHARED-LINEAGE OBLIGATIONS

This section does **not** replace the next dedicated Shared Lineage / Double-Counting Registry. It carries only the obligations needed to make this mechanism registry safe.

| seam | allowed interpretation | forbidden duplicate vote |
|---|---|---|
| Soil substrate | CORE_A texture/BD/structure + CORE_B water proxy + OM/CEC may be carriers of one substrate/water mechanism | texture + CEC + OM as 3 independent water votes |
| Wetness / terrain / operability | CORE_B wetness + CORE_D convergence/depression + CORE_E wet trafficability can feed one operation-specific wetness mechanism | wetness + TWI + trafficability as 3 independent penalties |
| pH × nutrient | pH/base-saturation context + method-valid P/Zn/K/Mg state feed one named availability/uptake mechanism | pH penalty + nutrient penalty + interaction penalty for same pathway |
| Rotation × biological memory | MEM_A host continuity/return context + MEM_B observed disease/pest/weed evidence feed one object-specific pressure mechanism | rotation-history penalty plus the same biological recurrence as a second vote |
| Weed survival × resistance | MEM_B weed post-treatment survival routes into MEM_C resistance evidence/suspicion | survival anomaly + resistance suspicion as independent stacked resistance evidence |
| Product × AI × MoA | product is container; AI is agronomic atom; repeated MoA exposure is selection history | product, AI and MoA each adding a resistance vote |
| Carryover | MEM_C application event + AI-specific rule + pH/OM/soil/weather context = one plant-back mechanism | pH carryover + OM carryover + MEM_C carryover as independent penalties |
| MEM_D derived views | index, rank/group, CV_INDEX, tails, anchor, bootstrap are views of the same annual-index lineage | rank/group/anchor added as independent performance votes |
| MEM_D × MEM_E | same yield outcomes may support history and a response analysis with different questions | historical performance + response estimate stacked automatically from the same outcomes |

Dedicated stable lineage IDs beyond already accepted explicit IDs are **not invented here**. The next registry owns the exhaustive machine lineage map.

---

# 7. CONTEXT / RECALCULATION MATRIX

| context change | persistent Field Factor | affected mechanisms |
|---|---|---|
| candidate crop changes | unchanged | candidate/host/crop-response mechanisms re-evaluate |
| hybrid/variety changes | unchanged | trait/resistance/root/water/disease match mechanisms re-evaluate |
| crop phase changes | unchanged | phase-sensitive disease/pest/weed/protection/timing mechanisms re-evaluate |
| current weather changes | unchanged | water/wetness/erosion/disease/pest/operability mechanisms re-evaluate |
| current management/operation changes | unchanged | operation/tillage/nutrition/protection response mechanisms re-evaluate |
| new persistent evidence confirmed | candidate Field Factor → governed lifecycle | all dependent mechanisms re-evaluate after accepted state/version |
| parameter/evidence binding version changes | persistent raw evidence unchanged | only mechanisms bound to that method/parameter version re-evaluate |
| commerce/price/availability changes | unchanged | **no agronomic mechanism changes** |

---

# 8. UNKNOWN / INACTIVE / BLOCK DECISION TABLE

| condition | correct output | incorrect shortcut |
|---|---|---|
| candidate/operation demonstrably outside applicability | `INACTIVE` | `UNKNOWN` or Force |
| mechanism relevant but crop/candidate binding missing | `UNKNOWN` / possibly `HOLD` | `INACTIVE` |
| source method invalid/out of domain | `UNKNOWN / HOLD` | use value with lower Force only |
| evidence conflict crosses load-bearing boundary | preserve conflict; `HOLD/UNKNOWN` as mechanism contract requires | average the sources |
| proxy/modelled carrier indicates severe possible consequence | high Force may be legal, confidence remains separate | convert to measured or automatic BLOCK |
| verified physical/legal/plant-back impossibility under an explicit gate | `BLOCK` | weighted penalty |
| no positive disease/pest/weed record without coverage | `UNKNOWN`/no positive evidence | SAFE / zero pressure |
| unresolved contextual mapping | `UNKNOWN/HOLD` or remain unimplemented | coder-selected “reasonable” band |

---

# 9. FORCE-MAPPING CLOSURE STATUS

The registry deliberately distinguishes **mechanism existence** from **executable Force-cell completeness**.

| status | meaning | runtime permission |
|---|---|---|
| `EXPLICIT_PROVISIONAL_LOCAL` | accepted bounded table exists but is local/provisional | implement only with visible maturity/version and scope |
| `PARTIAL_EXPLICIT_REFERENCE_PRIOR` | accepted prior exists but crop/candidate/context mapping remains open | prior may seed mechanism; missing binding remains UNKNOWN |
| `DIRECTION/CEILING_PARTIAL` | direction or evidence ceiling exists, not exact force cells | do not fill cells |
| `MECHANISM_SPECIFIC_UNRESOLVED` | causal mechanism is accepted, exact mapping is not | HOLD/UNKNOWN or feature remains unbound |
| `NOT_A_STANDALONE_FORCE_TABLE` | gate/modifier/router/zone/readiness record | no independent Force |
| `NO_UNIVERSAL_FORCE__TIE_BREAK/CONTEXT_ONLY` | MEM_D-style historical context | only bounded ordering/tie-break after higher constraints |

Examples that remain intentionally open include `WATER_BUFFER_SHORTFALL` exact cells, candidate-specific return-interval 7-band mapping, many disease/pest/weed force mappings, AI-specific carryover parameterizations, and historical stress response until classifier validation. This is correct system behavior, not missing documentation to be guessed by implementation.

---

# 10. IMPLEMENTATION DELTA / BOUNDARY

Live `main` verified during assembly: `fca9e64f5bf2aa99506e2ac17b469194631324f1`. The latest move is a bounded Data Foundation efficacy pilot; it does not establish these contextual mechanism IDs in runtime.

Current implementation must therefore be treated as follows:

```text
accepted persistent Signal Contracts / Final Signal Registry / Method Registry
= TARGET AUTHORITY

current runtime mechanics and legacy threshold logic
= IMPLEMENTATION EVIDENCE / DELTA

this Contextual Mechanism Registry
= TARGET LAYER-2 CONTRACT, NOT IMPLEMENTATION AUTHORIZATION
```

No identified canonical runtime registry binds these 90 records today. Sampled live-Git searches for load-bearing IDs such as `WATER_BUFFER_SHORTFALL`, `RETURN_INTERVAL_PRESSURE` and `DISEASE_RECURRENCE_PRESSURE` returned no match. This does **not** prove that no related legacy logic exists; legacy behavior must be reconciled mechanism-by-mechanism during bounded implementation instead of being assumed equivalent.

Implementation is not authorized by this document. The later `FIELD_FACTOR_V1_IMPLEMENTATION_HANDOFF` must translate accepted registries into bounded code batches and tests.

---

# 11. ACCEPTANCE / EXIT GATE

1. all 16 canonical signal keys represented;
2. no Signal 17;
3. all 90 contract-native named contextual mechanism/gate/context records represented;
4. every load-bearing facet is dispositioned as mechanism / descriptor-only / governance-only / deferred-unknown;
5. no persistent signal stores current contextual Force;
6. no one-state Field Factor collapse;
7. 7-level Force remains ordinal and mechanism-local;
8. BLOCK is separate and only explicit gates may emit it;
9. UNKNOWN and INACTIVE are separated;
10. proxy/modelled evidence does not become measured truth;
11. confidence is not multiplied by Force;
12. no Force/severity arithmetic or weighted aggregation;
13. non-compensable gates/HOLDs cannot be averaged away;
14. shared-lineage obligations explicitly carried;
15. no commercial variable can change agronomic result;
16. no new crop/candidate/weather threshold invented;
17. unresolved parameterizations remain explicit HOLD/UNKNOWN/deferred bindings;
18. MEM_D stays historical evidence and tie-break context, not yield prediction;
19. MEM_E remains causal-response evidence only when comparator/counterfactual requirements are satisfied;
20. current weather/context changes Layer 2 but does not rewrite persistent Field Factor;
21. document is handoff-ready for the next Shared Lineage registry without re-reading chat.

```text
EXIT GATE: PASS
REGISTRY COMPLETENESS: PASS
EXECUTABLE FORCE-CELL COMPLETENESS: PARTIAL BY DESIGN
OWNER-LEVEL CONTRADICTION: NONE FOUND
RUNTIME IMPLEMENTATION: NOT AUTHORIZED / NOT COMPLETE
```

---

# 12. SOURCE MANIFEST

The following accepted local package was used. SHA-256 is recorded to make the assembly reproducible.

| source | sha256 | role |
|---|---|---|
| `FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md` | `659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1` | assembled 16-signal registry |
| `FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md` | `e36d7d1d117e3537e4734c2dc84698fed227da01df837b320d9cb54099978ac0` | math/parameter authority |
| `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md` | `313c5a7d97b4db6a5d1b2c14cac7ea5b55fcd6c8faab062e6663e250b261479d` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25.md` | `b363e4891c7f824a97d088c677ef4827cef3c86a0cb6f75ef67ab3a46fcd9fe7` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_02_CORE_B_WATER_BEHAVIOUR_2026-08-25.md` | `d2a627a2ddef17ea11c2f1550d0137455e3447e1bebfe75a05bf3340ddda3811` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_03_CORE_C_PH_2026-08-25.md` | `d1253a414e05978d34d7f266795a6bf6eab9e4cb9ab8f8aa15ca105583644d95` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_04_CORE_C_BASE_SATURATION_2026-08-25.md` | `462dc75515deb424a4b3a4786b9d642f70b734a48ab26e13c42f032aeda44e43` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_05_CORE_C_ORGANIC_MATTER_2026-08-25.md` | `3345809816e9941f4d40e3be8d4bff5c9f85fdf72ba824b19060f720500691e2` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_06_CORE_C_NUTRIENT_SUPPLY_2026-08-25.md` | `f33ebb0414d2ce9035f473a29bae4c9350ae1c1f7bb714d3a277207b9e91955a` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_07_CORE_C_SOIL_ANALYSIS_2026-08-25.md` | `58433d701c7915ab5529e5abb765c84c1b5911e12ea4e33fb8f42962ab3ba398` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_08_CORE_D_RELIEF_2026-08-25.md` | `2dcfc68da13767e9b491658c8d024fda4f2c670dbab6e548f657ac0493c4597b` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_09_CORE_E_OPERABILITY_2026-08-25.md` | `7217374c5102ca83a5976ccc89139b7bcbb9a4fbe15a0ae4bacba161c7e42845` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md` | `24848c34f35de70f225dd9a687bce5aa91cbc7972f5bcf3e7188bf6475cc0ae1` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md` | `aeccbf4e6cda18792b87bbc9a0ee3c6e9998e0eb073943ed15c4504f1a48185e` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md` | `8758d12ca566caf99599465b9673481d0ad7a72e2224a7dd078510caab1d460d` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md` | `ba2feacfb3361f5a09dfa420d6577d3063271399aa61b83ea6624fa05bc349ba` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md` | `b85078273cb49ade15615b2d23c0125bfedd5674f38e26313a7c888d170c7d7e` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md` | `c1f9a001bc4f8d6e7bba6ba2d418a119a334a3238d65cc69594dffbe025698e2` | accepted source contract |
| `FIELD_FACTOR_V1_SIGNAL_16_MEM_E_MANAGEMENT_RESPONSE_2026-08-25.md` | `7fc6efbe61530eca892c3fd3ece0129ba8ec565f804aa6aa9e59a7bd7492bd8a` | accepted source contract |

Live Git receipt at assembly is recorded in the YAML header; Git remains factual-state authority and must be re-verified before any later implementation handoff.

---

# 13. NEXT BOUNDED ACTION

```text
FIELD_FACTOR_V1_SHARED_LINEAGE_DOUBLE_COUNTING_REGISTRY_2026-08-25.md
```

That next document may assign/exhaustively map machine lineage families and arbitration protections. It must **not** reopen the 90 mechanisms, invent Force arithmetic, or treat `SOLE` as proof of causal independence.

# STOP
