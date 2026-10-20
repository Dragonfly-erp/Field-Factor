<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: da0e897b09a75eb11b4cda45666d0d6ce1d60b1601a7ce820c141e87d39e55b0. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SHARED LINEAGE / DOUBLE-COUNTING REGISTRY
## System assembly · 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_SHARED_LINEAGE_DOUBLE_COUNTING_REGISTRY
status: OWNER_REVIEW_CANDIDATE
claimed_authority: LINEAGE_GOVERNANCE_CONTRACT_ONLY
runtime_implementation_authorized: false
canonical_repo: Dragonfly-erp/agroplace-weather
branch: main
live_main_receipt: 8cc53d84752b4e4b9daad9e4da684e88e44134bc
signal_contracts: 16_of_16
contextual_records_covered: 90_of_90
lineage_families_registered: 28
dangerous_seams_classified: 44
new_force_rules_created: 0
new_thresholds_created: 0
score_or_weighted_aggregation: forbidden
next_after_owner_acceptance: FIELD_FACTOR_V1_DATA_REQUIREMENTS_AND_OWNERS_2026-08-25.md
```

> **Purpose:** prevent one physical/biological/observational cause from becoming several independent causal votes merely because it appears through several signals, facets, proxies, model outputs or contextual mechanisms.

---

# 0. VERDICT

```text
REGISTRY COMPLETENESS: PASS
16 SIGNALS: COVERED
90 CONTEXTUAL RECORDS: COVERED
LINEAGE FAMILIES: 28
DANGEROUS SEAMS: 44 CLASSIFIED
OWNER-LEVEL CONTRADICTION: NONE FOUND
RUNTIME IMPLEMENTATION: NOT COMPLETE / NOT AUTHORIZED HERE
```

The central rule is preserved exactly in meaning:

> **ONE CAUSAL LINEAGE = ONE CAUSAL VOICE.**

But this document adds the necessary precision that prevents over-collapsing:

> **same raw event / observation lineage does not automatically mean the same causal mechanism.**

Example: one herbicide application may legally feed both `WEED_SELECTION_PRESSURE_HISTORY` and `CARRYOVER_PLANTBACK` because evolutionary selection and residual chemistry are different processes. The application event is one evidence/root atom, but the two named causal mechanisms may each have one voice. The event itself never becomes a third voice.

---

# 1. GOVERNING INVARIANTS

- `NO YIELD PREDICTION`.
- `UNKNOWN ≠ SAFE`; missing lineage proof is not independence proof.
- `SOLE ≠ proven independent`; it means only that no shared family has been declared for that record.
- `ONE CAUSAL LINEAGE = ONE CAUSAL VOICE` inside the same causal question / mechanism / decision effect.
- One raw observation stays one evidence atom even when many consumers reference it.
- A model output and the exact inputs already consumed by that model do not re-enter the same mechanism as independent evidence.
- Hierarchical identities (`product → AI → MoA`) are not independent causes.
- Corroborating evidence may change epistemic state/confidence when the method allows it; it does **not** multiply Force by evidence count.
- Conflict is preserved; carriers are never averaged merely because they share lineage.
- No `sum / average / weighted score / max severity` rule is introduced here.
- Different causal mechanisms may remain separate even when they share one upstream event, but the shared event cannot add an extra vote.
- Governance/readiness/zone records never become agronomic causal voices.
- Commercial variables are absent from lineage arbitration.

---

# 2. TWO-LAYER LINEAGE MODEL — NECESSARY TO AVOID BOTH DOUBLE COUNTING AND OVER-COLLAPSE

## 2.1 Evidence / root lineage

Answers: **is this the same observation, event, source atom, identity hierarchy or derivation ancestry?**

Examples:

- one pH observation reused by nutrient and carryover consumers;
- one application represented as product, AI and MoA;
- one annual yield observation reused in MEM_D and MEM_E;
- one PTF output derived from texture + OM + other inputs.

Evidence lineage prevents copied evidence from looking independent.

## 2.2 Causal voice lineage

Answers: **does this carrier contribute to the same named causal process and same decision effect?**

If yes: one mechanism voice. If no: separate mechanism voices may coexist even when root evidence overlaps.

Therefore the target conceptual keys are:

```text
shared_lineage_id          = global evidence/causal family
shared_lineage_instance_id = subject/object × family
causal_voice_scope         = lineage instance × named mechanism × decision task/effect
```

`causal_voice_scope` is governance metadata, **not a score and not a new agronomic decision dialect**. It is required because grouping only by root lineage would incorrectly collapse causally distinct processes such as selection pressure and carryover.

## 2.3 Relationship vocabulary

| relation | meaning | voting consequence |
|---|---|---|
| `SAME_OBSERVATION` | same raw observation/event appears in several places | one evidence atom; consumers may ask different questions |
| `DERIVED_FROM` | output mathematically/model-wise uses another carrier | output + consumed input do not stack in same mechanism |
| `ALTERNATIVE_CARRIER` | different carriers observe the same mechanism | one mechanism voice; carrier disagreement remains conflict |
| `HIERARCHICAL_IDENTITY` | same event represented at product/AI/MoA or similar levels | one exposure identity, never votes per hierarchy level |
| `CAUSAL_PRECURSOR` | upstream condition can cause/enable downstream process | precursor may feed mechanism; does not automatically add second penalty |
| `OUTCOME_EVIDENCE` | downstream observation validates or records consequence | can raise maturity/confidence; not automatically another causal voice |
| `CORROBORATING_EVIDENCE` | independent evidence supports same causal claim | may change epistemic status/confidence; not severity-by-count |
| `CONTEXT_MODIFIER` | input changes applicability/magnitude of another mechanism | no standalone voice |
| `DISTINCT_MECHANISM_SHARED_EVENT` | same upstream event feeds causally distinct processes | one voice per distinct named process; event itself adds no third voice |
| `GOVERNANCE_ONLY` | identity/readiness/conflict/zone carrier | never emits agronomic Force |
| `SPATIAL_IDENTITY_INHERITANCE` | parent/child/zone spatial ancestry | identity reconciliation before evidence reuse |

## 2.4 Independence statuses

| status | meaning | default arbitration |
|---|---|---|
| `DECLARED_SHARED` | accepted contracts establish a shared pathway/seam | one voice inside matching causal scope |
| `PARTIALLY_SHARED` | some carriers/pathway overlap but questions can diverge | no automatic stacking; mechanism-specific arbitration required |
| `PROVISIONAL_SHARED` | shared family is plausible/contract-named but evidence review remains open | no automatic stacking; keep uncertainty visible |
| `DECLARED_DISTINCT_MECHANISM` | contracts distinguish causal processes despite shared event/input | separate named mechanism voices allowed; shared input does not add extra voice |
| `UNKNOWN_INDEPENDENCE` | overlap is unresolved | no automatic stacking; HOLD/UNKNOWN if decision depends on independence |
| `SOLE_REVIEWED` | no shared seam identified in accepted v1 scope | may operate as its named mechanism; does not prove universal independence |
| `NOT_APPLICABLE` | governance/readiness/zone only | no causal voice |

---

# 3. CANONICAL LINEAGE FAMILY REGISTRY

IDs already explicit in Signal Contracts are preserved. IDs assigned here exist only to give already-accepted seams a stable machine handle; they do **not** create new Forces, mechanisms, thresholds or agronomic claims.

| lineage_id | status | kind | subject / root | one-voice rule |
|---|---|---|---|---|
| `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `EXPLICIT_ACCEPTED` | `CAUSAL_SUBSTRATE` | field × soil substrate; root: texture / BD / porosity / structure / OM / CEC atoms and derivatives | One named water/mechanical/resource mechanism voice per causal question; raw inputs and a derivative that already consumed them do not stack. |
| `FFL_FIELD_WETNESS_BEHAVIOUR` | `PROVISIONAL_REVIEW_REQUIRED` | `OBSERVATION_TO_CAUSAL_BEHAVIOUR` | field × recurrent wetness behaviour; root: repeated wetness/drainage observations and their governed proxies | Observed wetness, satellite proxy and model output may support one wetness mechanism; no duplicate wetness votes. Family remains provisional until evidence review promised by Signal 02. |
| `FFL_TERRAIN_WATER_OPERABILITY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × operation/task × terrain-water pathway; root: CORE_D terrain carrier + CORE_B wetness/water behaviour + CORE_E operation outcome | Terrain proxy + water proxy + recurrent trafficability/entry outcome form one operation-specific terrain-water voice. Outcome can raise maturity/confidence, not add a second penalty. |
| `FFL_TERRAIN_EROSION_TOPOGRAPHY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_COMPONENT` | field × erosion/runoff task; root: slope length/steepness, flow/convergence, TWI and related topographic carriers | Slope/flow/TWI are carriers of a topographic component, not separate erosion votes. CORE_D alone never claims complete erosion. |
| `FFL_TERRAIN_HYDROCLIMATE_EXPOSURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_CONTEXT` | field × terrain-modified heat/water exposure; root: aspect / slope position / exposure / terrain-adjusted hydroclimate carriers | Terrain exposure is a context to a named water/heat mechanism. If a downstream terrain-adjusted model already consumes the carrier, the carrier does not re-enter as an extra penalty. |
| `FFL_SOIL_REACTION_CHEMISTRY` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_CONTEXT` | field × soil reaction chemistry; root: method-aware pH observation and reaction context | pH is a context/input to a named mechanism; do not issue pH vote plus an interaction vote that already consumed pH. |
| `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_MECHANISM` | field × acidity/exchange-complex pathway; root: pH + exchangeable acidity/H/Al/base-saturation context | Acidity carriers feed one acid-root/exchange mechanism where applicable; pH and H/Al do not become duplicate acid votes. |
| `FFL_SOIL_CARBONATE_ALKALINITY` | `PROMOTED_FROM_ACCEPTED_CANDIDATE` | `CAUSAL_CONTEXT` | field × alkaline/carbonate context; root: pH + carbonate/calcareous evidence + method interference | Alkalinity/carbonate context may modify nutrient/method mechanisms; it is not an extra generic penalty. |
| `FFL_SODICITY_STRUCTURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × sodicity/structure pathway; root: exchangeable Na/ESP + observed structure/infiltration symptoms | Na/ESP and structural symptoms are carriers of one sodicity-structure mechanism, not stacked penalties. |
| `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × element × method × task; root: direct nutrient test + valid method + exchange/pH/context inputs | One element-specific mechanism = one causal voice. Direct test owns supply evidence; shares/proxies/context cannot duplicate it. |
| `FFL_SOIL_OBSERVATION_IDENTITY` | `GOVERNANCE_ONLY` | `OBSERVATION_IDENTITY` | field/sample × analyte × observation/conflict; root: raw soil observation/sample/source/conflict identity | Never emits agronomic Force. Multiple consumers reference the same observation_id/conflict_id rather than copying evidence atoms. |
| `FFL_OPERATION_CAUSE_OUTCOME` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` | field × physical cause × operation class; root: entry/headland/obstacle/geometry cause + operation delay/outcome history | Specific physical cause owns the causal voice. Generic delay is outcome/validation evidence unless no more specific cause is established. |
| `FFL_FIELD_SPATIAL_IDENTITY` | `GOVERNANCE_ONLY` | `SPATIAL_IDENTITY` | field lineage across split/merge/geometry versions; root: field/geometry ancestry and spatial continuity | Never emits Force by itself. Prevents parent/child or duplicated spatial observations from becoming independent evidence atoms. |
| `FFL_ROTATION_RETURN_RECURRENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × candidate crop × recurrence pathway; root: same-crop repeat / return interval / rotation concentration derived from one crop calendar | Repeat and short-return descriptors are views of one recurrence cause in the same task; one RETURN mechanism voice. |
| `FFL_ROTATION_HOST_CONTINUITY` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_PRECURSOR` | field × harmful object/host group × candidate crop; root: botanical/host sequence derived from crop history | Host/family continuity is precursor/context to the object-specific biological mechanism; it does not automatically add a second biological penalty. |
| `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × canonical harmful_object × biological persistence pathway; root: host continuity + observed recurrence/abundance + modelled/proxy pressure where valid | For one canonical object and one persistence/pressure pathway, host history, recurrence and model output support one mechanism voice. Different canonical objects remain distinct. |
| `FFL_PEST_MIGRATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field/region × pest × migration window; root: adult trap signal + migration model/proxy | If model consumes trap catches, trap and model output are one migration lineage; no double vote. |
| `FFL_PEST_DAMAGE_EVENT` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` | field × pest × damage event/window; root: direct pest stage/abundance + injury observation | Larval/pest presence and injury caused by the same event are carriers of one damage mechanism, not two pest penalties. |
| `FFL_BIOLOGICAL_CONTROL` | `DECLARED_DISTINCT_MECHANISM` | `CAUSAL_MECHANISM` | field × pest × beneficial-control pathway; root: beneficial abundance/activity evidence | Biological control may be a separate mechanism when evidenced; it does not arithmetically subtract or erase the pest fact. |
| `FFL_WEED_POPULATION_PERSISTENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × canonical weed × persistence pathway; root: emergence recurrence / seed return / seedbank proxy / perennial patch-propagule evidence | Derived seedbank/persistence views and their source emergence/seed-set observations do not stack inside the same persistence task. |
| `FFL_VOLUNTEER_GENERATION` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSE_TO_OUTCOME` | field × volunteer crop identity × season; root: previous crop source + volunteer emergence event | Previous crop and volunteer event are different facts but one volunteer-generation mechanism; no duplicate volunteer pressure. |
| `FFL_HERBICIDE_APPLICATION_EXPOSURE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `HIERARCHICAL_EVENT_IDENTITY` | field × application event × active ingredient/MoA; root: application → product container → composition → AI → HRAC/MoA | One application is one exposure event. Product, AI and MoA hierarchy levels never generate three selection votes. |
| `FFL_WEED_RESISTANCE_EVIDENCE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_CLAIM_EVIDENCE` | field × weed × AI/MoA × resistance mechanism; root: post-treatment survival + repeated MoA exposure + resistance suspicion/confirmation evidence | Survival and selection history feed one resistance mechanism. Independent confirmation may upgrade epistemic state/confidence; it does not multiply severity by evidence count. |
| `FFL_CARRYOVER_PLANTBACK` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × application/AI × candidate crop × plant-back window; root: application/AI event + AI-specific persistence/label rule + pH/OM/soil/weather context | One plant-back mechanism voice. If the model consumes pH/OM/weather, those inputs cannot re-enter as extra carryover penalties. |
| `FFL_HISTORICAL_ANNUAL_INDEX` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `DERIVATION_LINEAGE` | field × annual yield-index observation set × reference-set version; root: annual indexed historical yield observations | General/crop indices, CV_INDEX, tails, hinges, rank/group, anchor and bootstrap are derived views, not independent performance votes. |
| `FFL_HISTORICAL_STRESS_RESPONSE` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `DERIVATION_WITH_STRATIFIER` | field × annual-index lineage × validated stress class; root: annual indices + weather/year classifier | Stress response may answer a distinct historical-context question, but cannot stack automatically with the same general index in one performance task. |
| `FFL_OUTCOME_OBSERVATION` | `ASSIGNED_FROM_ACCEPTED_ALIAS` | `OBSERVATION_IDENTITY` | field × outcome event/measurement; root: yield/stand/soil/other outcome observation reused across MEM_D/MEM_E | Same outcome remains one observation lineage. MEM_D and MEM_E may answer different questions, but the outcome itself is never duplicated as independent evidence. Accepted alias: SHARED_OUTCOME_LINEAGE. |
| `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `ASSIGNED_FROM_ACCEPTED_SEAM` | `CAUSAL_MECHANISM` | field × treatment/comparator × outcome × design; root: intervention identity + comparator/counterfactual + assignment/exposure + outcome + design/confounders | The response estimate is one causal-contrast voice. Shared outcomes/context do not become extra response votes; bundled interventions support bundle response only. |

### 3.1 Accepted aliases / source-language preservation

- `SHARED_OUTCOME_LINEAGE` from Signal 16 is preserved as an accepted alias of `FFL_OUTCOME_OBSERVATION`.
- `SOIL_REACTION_CHEMISTRY`, `SOIL_CARBONATE_ALKALINITY`, `SOIL_ACIDITY_EXCHANGE_COMPLEX` from Signal 03 are promoted here to stable `FFL_*` machine IDs without changing their meaning.
- `FFL_FIELD_WETNESS_BEHAVIOUR` stays explicitly provisional because Signal 02 required evidence review before treating recurrent wetness as a settled standalone lineage family.

---

# 4. DANGEROUS-SEAM CENSUS — 100% OF KNOWN / POTENTIALLY SHARED SEAMS

| seam | carriers / members | relationship | independence | one causal voice rule | forbidden duplicate |
|---|---|---|---|---|---|
| `S01` CORE_A internal physical facets | texture / BD / porosity / penetration / root / structure | `ALTERNATIVE_CARRIER / DERIVED_FROM` | `PARTIALLY_SHARED` | Named mechanical mechanism output is the voice; carriers do not vote independently. | texture + BD + penetration penalties |
| `S02` CORE_A ↔ CORE_B ↔ OM/CEC substrate | texture/BD/OM/CEC/PTF storage | `DERIVED_FROM_SHARED_INPUTS` | `DECLARED_SHARED` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`; one water/resource voice per mechanism. | texture + CEC + OM + PTF as four votes |
| `S03` CORE_B observed wetness ↔ satellite/model proxy | wetness recurrence / satellite / model | `ALTERNATIVE_CARRIER / MODEL_OUTPUT` | `PROVISIONAL_SHARED` | One wetness mechanism; observed evidence may validate proxy/model. | observed wetness + satellite wetness as two penalties |
| `S04` CORE_B ↔ CORE_D terrain water | TWI/flow/depression + water accumulation state | `CAUSAL_INPUT / DERIVED_OUTPUT` | `DECLARED_SHARED` | One terrain-water voice. | TWI + terrain wetness + water accumulation stacking |
| `S05` CORE_B ↔ CORE_D ↔ CORE_E wet trafficability | terrain carrier + wetness + operation outcome | `CAUSE + VALIDATING_OUTCOME` | `DECLARED_SHARED` | One operation-specific terrain-water/trafficability voice; outcome can raise maturity/confidence. | wetness + TWI + trafficability delay as three penalties |
| `S06` pH × valid P interpretation | pH + valid P test | `CONTEXT_MODIFIER + DIRECT_EVIDENCE` | `DECLARED_SHARED` | One P-availability mechanism; P test owns nutrient evidence. | pH penalty + P penalty + interaction penalty |
| `S07` pH invalidates Bray method | high-pH/carbonate + Bray result | `METHOD_APPLICABILITY` | `DECLARED_SHARED` | Invalid method → `UNKNOWN_BY_METHOD`; no P-low Force exists to amplify. | invalid Bray LOW + high-pH penalty |
| `S08` pH/carbonate × micronutrient | pH/carbonate + valid Zn/other test | `CONTEXT_MODIFIER + DIRECT_EVIDENCE` | `DECLARED_SHARED` | One element-specific availability mechanism. | pH + Zn + interaction stacking |
| `S09` pH ↔ H/Al/base-saturation acidity | pH + exchange acidity/H/Al | `ALTERNATIVE_CARRIER / CORROBORATING` | `DECLARED_SHARED` | One acid-root/exchange-complex mechanism. | pH acidity + H/Al acidity as two votes |
| `S10` Ca/Mg/K shares ↔ direct nutrient tests | cation shares/ratio + direct Mg/K concentration | `CONTEXT_MODIFIER + DIRECT_EVIDENCE` | `DECLARED_SHARED` | One K–Mg/Ca–Mg uptake mechanism; direct test owns supply evidence. | low Mg share + high Ca + low Mg test + ratio stacking |
| `S11` Na/ESP ↔ structure/infiltration | exchangeable Na + observed structural symptoms | `CAUSE + OUTCOME_EVIDENCE` | `DECLARED_SHARED` | One sodicity-structure mechanism. | Na penalty + structure penalty for same pathway |
| `S12` OM ↔ CEC | OM proxy/explanation + measured CEC | `PROXY + DIRECT_MEASUREMENT` | `DECLARED_SHARED` | Measured CEC owns capacity; OM may explain/proxy if CEC missing. | measured CEC + OM-derived CEC force |
| `S13` OM ↔ AWC/PTF | OM input + texture + modelled AWC | `MODEL_INPUT + MODEL_OUTPUT` | `DECLARED_SHARED` | If PTF consumes OM/texture, model output is the water-storage interpretation; no input re-entry. | AWC model + OM water + texture water votes |
| `S14` OM ↔ BD/structure | OM + BD/structure correlation/observations | `SAME_SUBSTRATE / PARTIAL` | `PARTIALLY_SHARED` | Within same structure/water question use one substrate voice; OM may still feed distinct mineralization/fate mechanisms. | high OM + low BD as two water votes |
| `S15` S likelihood bundle | S test/proxy + OM + texture + drainage + rainfall | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | `DECLARED_SHARED` | One S-likelihood mechanism; context carriers do not become four S votes. | OM + texture + drainage + rain as separate S penalties |
| `S16` CORE_C_SOIL_ANALYSIS raw observation reuse | one observation/sample/conflict → multiple consumers | `SAME_OBSERVATION / GOVERNANCE_ONLY` | `NOT_APPLICABLE` | Same observation_id/conflict_id everywhere; readiness never votes. | copied pH/CEC/conflict records counted as evidence multiplicity |
| `S17` CORE_D slope ↔ flow ↔ TWI | slope/flow/TWI/depression | `ALTERNATIVE_TOPOGRAPHIC_CARRIERS` | `DECLARED_SHARED` | One topographic component per named mechanism. | slope + flow + TWI penalties |
| `S18` Aspect ↔ terrain-adjusted hydroclimate model | aspect + model output | `MODEL_INPUT + MODEL_OUTPUT` | `DECLARED_SHARED` | If model already consumed aspect, no second aspect penalty. | terrain-adjusted drought + aspect penalty |
| `S19` Specific operability cause ↔ generic delay | entry/headland/geometry/obstacle cause + delay history | `CAUSE + OUTCOME_EVIDENCE` | `DECLARED_SHARED` | Specific cause owns voice; generic delay validates unless cause unresolved. | entry penalty + generic delay penalty |
| `S20` One obstacle ↔ many operations | obstacle identity + sow/spray/harvest bindings | `HIERARCHICAL_IDENTITY / MULTI_CONSUMER` | `DECLARED_SHARED` | One obstacle identity with multiple consumer bindings. | three copied obstacles from one physical obstacle |
| `S21` Rotation repeat ↔ return interval ↔ concentration | same crop calendar descriptors | `DERIVED_VIEWS_OF_ONE_SEQUENCE` | `DECLARED_SHARED` | One return/recurrence voice in same task. | repeat + short return + concentration penalties |
| `S22` Family recurrence ↔ host continuity | botanical family / mechanism-specific host group | `CAUSAL_PRECURSOR` | `PARTIALLY_SHARED` | One voice when both describe same harmful-object host pathway; otherwise keep separate facts. | family + host penalties for same object |
| `S23` MEM_A host continuity ↔ MEM_B disease/pest/weed recurrence | host crop slots + biological observations | `PRECURSOR + OUTCOME_EVIDENCE` | `PARTIALLY_SHARED` | One object-specific persistence/pressure mechanism; carriers remain distinct evidence. | rotation penalty + same biological recurrence penalty |
| `S24` Disease observed ↔ modelled pressure ↔ model inputs | host/weather + model output + observed disease | `MODEL_INPUT / MODEL_OUTPUT / CORROBORATION` | `PARTIALLY_SHARED` | One disease mechanism; observations may validate/calibrate model, not add force by count. | model pressure + same host/weather + observed pressure stacking |
| `S25` Pest trap ↔ migration model | trap catch + model output | `MODEL_INPUT + MODEL_OUTPUT` | `DECLARED_SHARED` | One migration lineage. | trap alert + model alert |
| `S26` Pest abundance/larvae ↔ injury | pest event + crop injury | `CAUSE + OUTCOME_EVIDENCE` | `DECLARED_SHARED` | One damage mechanism when same event explains injury. | larvae penalty + injury penalty |
| `S27` Weed emergence/seed set ↔ seedbank model | emergence/seed set + derived seedbank | `MODEL_INPUT + MODEL_OUTPUT` | `DECLARED_SHARED` | One persistence lineage. | seed set pressure + modelled seedbank pressure |
| `S28` Perennial patch ↔ propagule persistence | recurrent patch + root/rhizome persistence model | `ALTERNATIVE_CARRIER` | `DECLARED_SHARED` | One perennial persistence mechanism where same patch/system underlies both. | patch penalty + propagule penalty |
| `S29` Previous crop ↔ volunteer event | source crop + volunteer emergence | `CAUSE + OUTCOME_EVIDENCE` | `DECLARED_SHARED` | One volunteer-generation mechanism. | predecessor volunteer risk + volunteer event penalty |
| `S30` Post-treatment survival ↔ resistance suspicion | survival/anomaly + derived suspicion | `OUTCOME_EVIDENCE + DERIVED_INTERPRETATION` | `DECLARED_SHARED` | One resistance mechanism; survival is carrier, suspicion is interpretation. | survival penalty + resistance-suspicion penalty |
| `S31` Repeated MoA ↔ resistance mechanism | exposure history + weed survival/resistance evidence | `CAUSAL_PRECURSOR + OUTCOME_EVIDENCE` | `DECLARED_SHARED` | Selection history feeds one resistance mechanism; no selection evidence replay. | selection-pressure penalty + same evidence inside resistance penalty |
| `S32` Product → AI → MoA | one application hierarchy | `HIERARCHICAL_IDENTITY` | `DECLARED_SHARED` | One exposure event for selection mechanism; product is container, AI agronomic atom, MoA group. | product + AI + MoA as three votes |
| `S33` Selection ↔ carryover from same application | same application event feeds evolutionary and residual-chemistry processes | `DISTINCT_MECHANISM_SHARED_EVENT` | `DECLARED_DISTINCT_MECHANISM` | Two voices are allowed only because causal processes differ; shared event does not create a third voice. | collapsing selection and carryover into one OR counting application as extra third mechanism |
| `S34` Carryover model ↔ pH/OM/weather/soil inputs | application + AI rule + context + model output | `MODEL_INPUT + MODEL_OUTPUT` | `DECLARED_SHARED` | One plant-back mechanism voice. | carryover output + pH + OM + dry-weather carryover penalties |
| `S35` MEM_D general/crop/CV/tails/rank/anchor/bootstrap | same annual-index observations | `DERIVED_VIEWS_OF_ONE_SEQUENCE` | `DECLARED_SHARED` | One annual-index evidence lineage; views can display separately, not vote separately. | rank + group + anchor + CV as performance votes |
| `S36` MEM_D stress delta ↔ annual index | annual indices + weather classifier | `DERIVED_FROM + STRATIFIER` | `PARTIALLY_SHARED` | Distinct historical stress context may be shown, but no auto-stacking with same general index. | general performance + dry delta as independent evidence by default |
| `S37` Owner Field Rating ↔ MEM_D | unknown historical construction may include yield | `UNKNOWN_OVERLAP` | `UNKNOWN_INDEPENDENCE` | No independence claim until Rating method is known; no automatic stacking. | Field Rating + MEM_D treated as independent by assumption |
| `S38` MEM_D ↔ MEM_E same outcomes | same yield/stand/soil outcome observation | `SAME_OBSERVATION + DIFFERENT_QUESTION` | `PARTIALLY_SHARED` | Outcome is one evidence atom; MEM_D and MEM_E can coexist but overlapping decision influence requires arbitration. | historical performance + response estimate stacked from same outcomes |
| `S39` MEM_E ↔ MEM_B/MEM_C same event | weed survival/application event reused in response analysis | `SHARED_EVENT + DIFFERENT_QUESTION` | `PARTIALLY_SHARED` | Response contrast may use event; event is not duplicated as independent evidence. | survival + exposure + response as three votes for same causal claim |
| `S40` MEM_E response model ↔ weather/soil/terrain modifiers | context/effect modifiers already used in response model | `CONTEXT_MODIFIER / MODEL_INPUT` | `DECLARED_SHARED` | Context may explain/condition response but does not re-enter as extra response vote. | response estimate + same weather/soil/terrain factors as response penalties |
| `S41` Field split/merge/spatial lineage | parent/child field and spatial observations | `SPATIAL_IDENTITY_INHERITANCE` | `NOT_APPLICABLE` | Identity reconciliation precedes reuse; no silent whole-field inheritance or duplicate child evidence. | parent and child observations counted as independent without spatial review |
| `S42` Different canonical biological objects | disease/pest/weed object A vs B | `DISTINCT_CAUSAL_OBJECTS` | `DECLARED_DISTINCT_MECHANISM` | Objects remain distinct; do not collapse to TOTAL_DISEASE/PEST/WEED score. | sum to universal biological score |
| `S43` Pest pressure ↔ biological control | pest evidence + beneficial-control evidence | `DISTINCT_MECHANISM` | `DECLARED_DISTINCT_MECHANISM` | Can coexist as separate mechanisms when evidenced; no arithmetic cancellation. | pest 3 minus beneficial 2 |
| `S44` P/K/Mg/S/Zn mechanisms | different nutrient elements | `DISTINCT_CAUSAL_OBJECTS` | `DECLARED_DISTINCT_MECHANISM` | Element mechanisms remain separate and non-compensating. | P negative + K positive = nutrient neutral |

### 4.1 What this census does **not** claim

- It does not say every correlated signal is the same cause.
- It does not merge precursor and outcome facts into one record.
- It does not force every shared observation into one global lineage voice.
- It does not prove independence where contracts are silent.
- It does not create a graph engine.

---

# 5. 90-MECHANISM LINEAGE COVERAGE MATRIX

Every contextual record from the accepted `CONTEXTUAL_MECHANISM_REGISTRY` is dispositioned below. `SOLE_REVIEWED` means “no shared seam identified in v1”, not “scientifically independent forever”.

| # | signal | mechanism | primary shared lineage | status | relationship | voice policy | secondary lineage |
|---:|---|---|---|---|---|---|---|
| №1 | `01_CORE_A_TEXTURE` | `MECH_MECHANICAL_ROOT_RESTRICTION` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `PARTIALLY_SHARED` | `ALTERNATIVE_CARRIER / CORROBORATING_EVIDENCE` | One root-restriction mechanism voice; texture/BD/penetration/root observations do not stack. Direct/observed evidence may change maturity/confidence. | `—` |
| №2 | `01_CORE_A_TEXTURE` | `MECH_SEEDBED_CRUSTING_ESTABLISHMENT` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `PARTIALLY_SHARED` | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | Texture/structure/OM proxy + observed crusting + rainfall/candidate context resolve one establishment mechanism, not additive substrate votes. | `—` |
| №3 | `01_CORE_A_TEXTURE` | `MECH_TRAFFIC_PAN_DENSITY_TENSION` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `PARTIALLY_SHARED` | `CAUSE + VALIDATING_HISTORY` | Dense layer/penetration and repeated same-depth/wet-traffic history support one traffic-pan mechanism. | `—` |
| №4 | `01_CORE_A_TEXTURE` | `MECH_COARSE_FRAGMENT_PLACEMENT_TENSION` | `—` | `SOLE_REVIEWED` | `NO_SHARED_SEAM_ESTABLISHED` | Separate named placement/rooting mechanism in v1; SOLE is not proof of universal independence. | `—` |
| №5 | `02_CORE_B_WATER_BEHAVIOUR` | `WATER_BUFFER_SHORTFALL` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `DECLARED_SHARED` | `DERIVED_FROM_SHARED_INPUTS` | PTF/direct storage/OM/CEC/texture carriers resolve one water-buffer mechanism; model output and consumed inputs cannot stack. | `—` |
| №6 | `02_CORE_B_WATER_BEHAVIOUR` | `WATERLOG_WETNESS_TENSION` | `FFL_FIELD_WETNESS_BEHAVIOUR` | `PROVISIONAL_SHARED` | `ALTERNATIVE_CARRIER / OUTCOME_EVIDENCE` | Observed recurrent wetness, drainage and valid proxies support one wetness mechanism; no duplicate wetness vote. | `FFL_TERRAIN_WATER_OPERABILITY` |
| №7 | `02_CORE_B_WATER_BEHAVIOUR` | `WATER_ENTRY_RUNOFF_TENSION` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `PARTIALLY_SHARED` | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | Entry/infiltration/structure carriers form one water-entry mechanism; terrain runoff may be a secondary carrier and cannot add a duplicate vote. | `FFL_TERRAIN_WATER_OPERABILITY` |
| №8 | `02_CORE_B_WATER_BEHAVIOUR` | `STARTING_WATER_RESERVE_CONTEXT` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER` | Starting-water context modifies a water mechanism; no standalone causal vote. | `—` |
| №9 | `02_CORE_B_WATER_BEHAVIOUR` | `SATELLITE_WATER_RESPONSE_CONTEXT` | `FFL_FIELD_WETNESS_BEHAVIOUR` | `PROVISIONAL_SHARED` | `ALTERNATIVE_CARRIER / MODEL_OUTPUT` | Satellite response is corroborating/proxy context; if derived from same wetness response it cannot add a second vote. | `—` |
| №10 | `03_CORE_C_PH` | `SOIL_ACIDITY_ROOT_ENVIRONMENT` | `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` | `DECLARED_SHARED` | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | pH and exchange-acidity carriers resolve one acidity/root-environment mechanism. | `—` |
| №11 | `03_CORE_C_PH` | `PHOSPHORUS_AVAILABILITY_PH_CONTEXT` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `CONTEXT_MODIFIER + DIRECT_NUTRIENT_EVIDENCE` | Valid P observation owns nutrient evidence; pH is context to the same P-availability mechanism, not an extra vote. | `FFL_SOIL_REACTION_CHEMISTRY` |
| №12 | `03_CORE_C_PH` | `ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `CONTEXT_MODIFIER + DIRECT_NUTRIENT_EVIDENCE` | pH/carbonate and valid micronutrient evidence resolve one mechanism; no pH + Zn + interaction stacking. | `FFL_SOIL_REACTION_CHEMISTRY, FFL_SOIL_CARBONATE_ALKALINITY` |
| №13 | `03_CORE_C_PH` | `PH_DEPENDENT_CARRYOVER_CONTEXT` | `FFL_CARRYOVER_PLANTBACK` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER` | pH is an input to the plant-back mechanism and cannot create a second carryover vote. | `—` |
| №14 | `03_CORE_C_PH` | `LIME_NEED_CONTEXT` | `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` | `PARTIALLY_SHARED` | `DERIVED_CONTEXT` | Lime-need context shares acidity/exchange inputs; it is not an independent generic acidity penalty. | `—` |
| №15 | `03_CORE_C_PH` | `HIGH_PH_SODICITY_CARBONATE_FOLLOWUP` | `FFL_SOIL_CARBONATE_ALKALINITY` | `GOVERNANCE_ONLY` | `FOLLOWUP_ROUTER` | Follow-up/readiness context only; no standalone Force. | `—` |
| №16 | `04_CORE_C_BASE_SATURATION` | `CEC_CATION_RETENTION_CONTEXT` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `CONTEXT_ONLY` | `SHARED_OBSERVATION / CONTEXT_MODIFIER` | One measured CEC atom may inform water and cation-retention contexts; the CEC observation does not vote twice. | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` |
| №17 | `04_CORE_C_BASE_SATURATION` | `K_MG_UPTAKE_TENSION` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `MULTI_CARRIER_ONE_ELEMENT_INTERACTION` | Direct K/Mg tests + cation shares resolve one K–Mg/Ca–Mg uptake mechanism; no share/ratio/direct-test stacking. | `—` |
| №18 | `04_CORE_C_BASE_SATURATION` | `EXCHANGEABLE_SODIUM_STRUCTURE_TENSION` | `FFL_SODICITY_STRUCTURE` | `DECLARED_SHARED` | `CAUSE + STRUCTURAL_OUTCOME` | Na/ESP and structure/infiltration symptoms support one sodicity-structure mechanism. | `—` |
| №19 | `04_CORE_C_BASE_SATURATION` | `ACID_EXCHANGE_COMPLEX_CONTEXT` | `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` | `DECLARED_SHARED` | `CONTEXT_MODIFIER` | Exchange acidity and pH share the acid pathway; no duplicate acid vote. | `—` |
| №20 | `04_CORE_C_BASE_SATURATION` | `CARBONATE_METHOD_INTERFERENCE` | `FFL_SOIL_CARBONATE_ALKALINITY` | `GOVERNANCE_ONLY` | `METHOD_APPLICABILITY` | Method-interference context; invalid method yields UNKNOWN rather than a causal penalty. | `—` |
| №21 | `05_CORE_C_ORGANIC_MATTER` | `OM_WATER_BUFFER_MODIFIER` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER / MODEL_INPUT` | OM modifies water buffering; if PTF already consumed OM there is no separate OM-water vote. | `—` |
| №22 | `05_CORE_C_ORGANIC_MATTER` | `OM_STRUCTURE_SUPPORT_CONTEXT` | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` | `PARTIALLY_SHARED` | `CONTEXT_MODIFIER` | OM and BD/structure may be manifestations of one substrate in a structure task; no duplicate substrate vote. | `—` |
| №23 | `05_CORE_C_ORGANIC_MATTER` | `OM_CATION_RETENTION_CONTEXT` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER` | Measured CEC owns capacity if present; OM can explain/proxy it but cannot add a second cation-retention vote. | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` |
| №24 | `05_CORE_C_ORGANIC_MATTER` | `OM_N_MINERALIZATION_PRIOR` | `—` | `DECLARED_DISTINCT_MECHANISM` | `DISTINCT_MECHANISM_SHARED_OBSERVATION` | Same OM observation may feed a distinct N-mineralization prior; distinct causal process, no generic OM score. | `—` |
| №25 | `05_CORE_C_ORGANIC_MATTER` | `OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT` | `FFL_CARRYOVER_PLANTBACK` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER` | OM is an input/effect modifier inside pesticide-fate/plant-back; no extra OM carryover penalty. | `—` |
| №26 | `06_CORE_C_NUTRIENT_SUPPLY` | `P_SUPPLY_RESPONSE_TENSION` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `ELEMENT_SPECIFIC_ONE_VOICE` | One P-specific mechanism voice; method-valid direct test is primary nutrient evidence and substrate/pH/proxy context cannot stack as duplicate P votes. | `—` |
| №27 | `06_CORE_C_NUTRIENT_SUPPLY` | `K_SUPPLY_RESPONSE_TENSION` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `ELEMENT_SPECIFIC_ONE_VOICE` | One K-specific mechanism voice; method-valid direct test is primary nutrient evidence and substrate/pH/proxy context cannot stack as duplicate K votes. | `—` |
| №28 | `06_CORE_C_NUTRIENT_SUPPLY` | `MG_SUPPLY_TENSION` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `ELEMENT_SPECIFIC_ONE_VOICE` | One Mg-specific mechanism voice; method-valid direct test is primary nutrient evidence and substrate/pH/proxy context cannot stack as duplicate Mg votes. | `—` |
| №29 | `06_CORE_C_NUTRIENT_SUPPLY` | `S_SUPPLY_LIKELIHOOD` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `ELEMENT_SPECIFIC_ONE_VOICE` | One S-specific mechanism voice; method-valid direct test is primary nutrient evidence and substrate/pH/proxy context cannot stack as duplicate S votes. | `—` |
| №30 | `06_CORE_C_NUTRIENT_SUPPLY` | `ZN_RESPONSE_TENSION` | `FFL_NUTRIENT_ELEMENT_INTERPRETATION` | `DECLARED_SHARED` | `ELEMENT_SPECIFIC_ONE_VOICE` | One Zn-specific mechanism voice; method-valid direct test is primary nutrient evidence and substrate/pH/proxy context cannot stack as duplicate Zn votes. | `—` |
| №31 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_EVIDENCE_AVAILABILITY_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №32 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_OBSERVATION_INTEGRITY_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №33 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_METHOD_APPLICABILITY_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №34 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_SOURCE_CONFLICT_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №35 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_ASSIGNMENT_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №36 | `07_CORE_C_SOIL_ANALYSIS` | `SOIL_FRESHNESS_GATE` | `FFL_SOIL_OBSERVATION_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Evidence/readiness gate only; never an agronomic causal voice. | `—` |
| №37 | `08_CORE_D_RELIEF` | `EROSION_TOPOGRAPHIC_EXPOSURE` | `FFL_TERRAIN_EROSION_TOPOGRAPHY` | `DECLARED_SHARED` | `MULTI_CARRIER_ONE_COMPONENT` | Slope/LS/flow/TWI topographic carriers resolve one erosion-exposure component; actual erosion needs other RUSLE/process inputs. | `—` |
| №38 | `08_CORE_D_RELIEF` | `TERRAIN_WATER_ACCUMULATION_TENSION` | `FFL_TERRAIN_WATER_OPERABILITY` | `DECLARED_SHARED` | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | Terrain accumulation carrier and wetness/operation evidence resolve one terrain-water mechanism. | `—` |
| №39 | `08_CORE_D_RELIEF` | `TERRAIN_DRYING_EXPOSURE` | `FFL_TERRAIN_HYDROCLIMATE_EXPOSURE` | `PARTIALLY_SHARED` | `CONTEXT_MODIFIER / TERRAIN_EXPOSURE` | Aspect/topographic drying carrier cannot stack with a downstream terrain-adjusted water/solar model that already consumed it. | `—` |
| №40 | `08_CORE_D_RELIEF` | `RUNOFF_AND_INPUT_REDISTRIBUTION` | `FFL_TERRAIN_EROSION_TOPOGRAPHY` | `PARTIALLY_SHARED` | `CAUSAL_INPUTS_TO_ONE_MECHANISM` | Slope/flow/convergence inputs are one runoff/redistribution mechanism component, not multiple topographic votes. | `—` |
| №41 | `08_CORE_D_RELIEF` | `TILLAGE_TOPOGRAPHIC_CONSTRAINT` | `FFL_OPERATION_CAUSE_OUTCOME` | `DECLARED_DISTINCT_MECHANISM` | `DISTINCT_OPERATION_MECHANISM_SHARED_TERRAIN` | Topography may feed a distinct tillage-operability mechanism; shared terrain atom does not create a generic terrain score. | `FFL_TERRAIN_HYDROCLIMATE_EXPOSURE` |
| №42 | `08_CORE_D_RELIEF` | `OPERABILITY_TERRAIN_COMPONENT` | `FFL_TERRAIN_WATER_OPERABILITY` | `CONTEXT_ONLY` | `CONTEXT_MODIFIER` | Terrain component routes into CORE_E mechanism; no standalone Force. | `—` |
| №43 | `08_CORE_D_RELIEF` | `SPATIAL_MANAGEMENT_ZONE_CANDIDATE` | `FFL_FIELD_SPATIAL_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Spatial zoning candidate only; no causal voice. | `—` |
| №44 | `09_CORE_E_OPERABILITY` | `ENTRY_FEASIBILITY` | `FFL_OPERATION_CAUSE_OUTCOME` | `PARTIALLY_SHARED` | `CAUSE + OUTCOME_EVIDENCE` | Entry facts are the operation-specific cause; wetness/terrain context may explain it but cannot add duplicate entry penalties. | `FFL_TERRAIN_WATER_OPERABILITY` |
| №45 | `09_CORE_E_OPERABILITY` | `HEADLAND_TURNING_CONSTRAINT` | `FFL_OPERATION_CAUSE_OUTCOME` | `DECLARED_DISTINCT_MECHANISM` | `SPECIFIC_OPERATION_CAUSE` | One headland/turning cause voice per operation; generic delay outcome cannot stack on it. | `—` |
| №46 | `09_CORE_E_OPERABILITY` | `WET_TRAFFICABILITY_CONTEXT` | `FFL_TERRAIN_WATER_OPERABILITY` | `DECLARED_SHARED` | `CAUSE + VALIDATING_OUTCOME` | Wetness/terrain/trafficability outcome are carriers of one wet-trafficability mechanism. | `—` |
| №47 | `09_CORE_E_OPERABILITY` | `FIELD_CAUSED_TIMING_TENSION` | `FFL_OPERATION_CAUSE_OUTCOME` | `PARTIALLY_SHARED` | `OUTCOME_EVIDENCE` | Generic field-caused delay is outcome/validation evidence when a specific cause is known; no second delay penalty. | `—` |
| №48 | `09_CORE_E_OPERABILITY` | `OBSTACLE_EXECUTION_CONSTRAINT` | `FFL_OPERATION_CAUSE_OUTCOME` | `DECLARED_SHARED` | `HIERARCHICAL_IDENTITY / MULTI_CONSUMER_BINDING` | One obstacle identity may bind many operations but remains one obstacle cause, not duplicated obstacles. | `—` |
| №49 | `09_CORE_E_OPERABILITY` | `GEOMETRY_EXECUTION_CONSTRAINT` | `FFL_OPERATION_CAUSE_OUTCOME` | `DECLARED_DISTINCT_MECHANISM` | `SPECIFIC_OPERATION_CAUSE` | Geometry constraint is a specific cause; generic delay history cannot stack as a second cause for same event. | `—` |
| №50 | `09_CORE_E_OPERABILITY` | `OPERABILITY_ZONE_CANDIDATE` | `FFL_FIELD_SPATIAL_IDENTITY` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Operability zoning candidate only; no causal voice. | `—` |
| №51 | `10_MEM_A_ROTATION_PATTERN` | `IMMEDIATE_PREDECESSOR_COMPATIBILITY` | `—` | `SOLE_REVIEWED` | `DISTINCT_ROTATION_MECHANISM` | Immediate predecessor compatibility is a named mechanism distinct from return interval; no shared seam beyond common crop calendar established in v1. | `—` |
| №52 | `10_MEM_A_ROTATION_PATTERN` | `RETURN_INTERVAL_PRESSURE` | `FFL_ROTATION_RETURN_RECURRENCE` | `DECLARED_SHARED` | `DERIVED_VIEWS_OF_ONE_SEQUENCE` | Same-crop repeat, short return and concentration derived from same sequence cannot create multiple recurrence votes. | `—` |
| №53 | `10_MEM_A_ROTATION_PATTERN` | `BOTANICAL_FAMILY_RECURRENCE_CONTEXT` | `FFL_ROTATION_HOST_CONTINUITY` | `PARTIALLY_SHARED` | `CAUSAL_PRECURSOR` | Family recurrence is host context; when it describes the same harmful-object host pathway it shares one mechanism voice with host continuity. | `—` |
| №54 | `10_MEM_A_ROTATION_PATTERN` | `HOST_CONTINUITY_PRESSURE` | `FFL_ROTATION_HOST_CONTINUITY` | `DECLARED_SHARED` | `CAUSAL_PRECURSOR_TO_OBJECT_PRESSURE` | Host continuity feeds the object-specific persistence mechanism; it does not stack automatically with observed biological recurrence. | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` |
| №55 | `10_MEM_A_ROTATION_PATTERN` | `ROTATION_CONCENTRATION_CONTEXT` | `FFL_ROTATION_RETURN_RECURRENCE` | `PARTIALLY_SHARED` | `DERIVED_VIEWS_OF_ONE_SEQUENCE` | Concentration is another descriptor of the same crop calendar; it may inform a distinct task but not multiply a recurrence mechanism. | `—` |
| №56 | `10_MEM_A_ROTATION_PATTERN` | `ROTATION_UNKNOWN_GATE` | `—` | `NOT_APPLICABLE` | `GOVERNANCE_ONLY` | Missing/unknown rotation history gate only; no causal vote. | `—` |
| №57 | `11_MEM_B_DISEASE` | `DISEASE_RECURRENCE_PRESSURE` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `DECLARED_SHARED` | `CAUSAL_PRECURSOR + OUTCOME_EVIDENCE` | Host continuity, observed recurrence and valid model pressure support one disease persistence/inoculum mechanism per canonical pathogen. | `—` |
| №58 | `11_MEM_B_DISEASE` | `CURRENT_DISEASE_ACTIVATION` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `PARTIALLY_SHARED` | `CURRENT_CONTEXT_ACTIVATES_PERSISTENT_PATHWAY` | Current weather/phase activates the same object-specific disease pathway; persistent recurrence is context, not second force. | `—` |
| №59 | `11_MEM_B_DISEASE` | `HYBRID_DISEASE_RESISTANCE_MATCH` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `CONTEXT_ONLY` | `CANDIDATE_MODIFIER` | Hybrid resistance modifies the object-specific disease mechanism; no separate disease vote. | `—` |
| №60 | `11_MEM_B_DISEASE` | `PROTECTION_DISEASE_CONTEXT` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `CONTEXT_ONLY` | `ROUTER_TO_PROTECTION` | Disease memory routes into Protection; treatment history itself is not disease evidence. | `—` |
| №61 | `11_MEM_B_DISEASE` | `DISEASE_SCOUTING_PRIORITY` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `GOVERNANCE_ONLY` | `MONITORING_ROUTER` | Scouting priority is a monitoring output/readiness action, not an additional disease Force. | `—` |
| №62 | `12_MEM_B_PEST` | `PEST_CURRENT_ABUNDANCE_PRESSURE` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `PARTIALLY_SHARED` | `CURRENT_OBJECT_PRESSURE` | Current abundance can be a direct object-specific pressure; if same event explains injury, arbitration uses one damage pathway where appropriate. | `—` |
| №63 | `12_MEM_B_PEST` | `PEST_HISTORICAL_RECURRENCE_CONTEXT` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `DECLARED_SHARED` | `CAUSAL_PRECURSOR + OUTCOME_EVIDENCE` | Host continuity + repeated pest observation support one persistence mechanism. | `—` |
| №64 | `12_MEM_B_PEST` | `PEST_MIGRATION_ALERT` | `FFL_PEST_MIGRATION` | `DECLARED_SHARED` | `MODEL_OUTPUT + INPUT_LINEAGE` | Trap signal and migration model that consumes it are one migration lineage. | `—` |
| №65 | `12_MEM_B_PEST` | `PEST_INJURY_PRESSURE` | `FFL_PEST_DAMAGE_EVENT` | `DECLARED_SHARED` | `CAUSE + OUTCOME_EVIDENCE` | Direct pest stage/abundance and resulting injury from same event resolve one damage mechanism. | `—` |
| №66 | `12_MEM_B_PEST` | `BIOLOGICAL_CONTROL_BUFFER` | `FFL_BIOLOGICAL_CONTROL` | `DECLARED_DISTINCT_MECHANISM` | `DISTINCT_MECHANISM` | Beneficial-control pathway is distinct when evidenced; it does not numerically cancel pest pressure. | `—` |
| №67 | `12_MEM_B_PEST` | `SOIL_PEST_ESTABLISHMENT_PRESSURE` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `PARTIALLY_SHARED` | `OBJECT_PERSISTENCE_WITH_SOIL_CONTEXT` | Soil/host context and observed pest evidence feed one establishment pathway; no substrate + pest double vote for same mechanism. | `—` |
| №68 | `13_MEM_B_WEED` | `CURRENT_WEED_COMPETITION_PRESSURE` | `FFL_WEED_POPULATION_PERSISTENCE` | `PARTIALLY_SHARED` | `CURRENT_POPULATION_PRESSURE` | Current emerged population is direct pressure; seedbank/persistence views derived from same population cannot stack automatically. | `—` |
| №69 | `13_MEM_B_WEED` | `WEED_EMERGENCE_RECURRENCE_CONTEXT` | `FFL_WEED_POPULATION_PERSISTENCE` | `DECLARED_SHARED` | `OBSERVATION_TO_PERSISTENCE` | Repeated emergence is a carrier to one weed-persistence lineage. | `—` |
| №70 | `13_MEM_B_WEED` | `SEEDBANK_PERSISTENCE_CONTEXT` | `FFL_WEED_POPULATION_PERSISTENCE` | `DECLARED_SHARED` | `DERIVED_FROM / ALTERNATIVE_CARRIER` | If seedbank proxy derives from emergence/seed set, output and inputs are one persistence lineage. | `—` |
| №71 | `13_MEM_B_WEED` | `PERENNIAL_PATCH_PERSISTENCE` | `FFL_WEED_POPULATION_PERSISTENCE` | `DECLARED_SHARED` | `ALTERNATIVE_CARRIER` | Recurrent patch and modelled perennial propagule persistence may describe one mechanism. | `—` |
| №72 | `13_MEM_B_WEED` | `VOLUNTEER_CONTROL_CONTEXT` | `FFL_VOLUNTEER_GENERATION` | `DECLARED_SHARED` | `CAUSE + OUTCOME_EVIDENCE` | Previous crop source and volunteer event form one volunteer-generation mechanism. | `—` |
| №73 | `13_MEM_B_WEED` | `PARASITIC_WEED_HOST_PRESSURE` | `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` | `DECLARED_SHARED` | `HOST_CONTINUITY + OBJECT_EVIDENCE` | Host crop history and parasitic weed observation feed one host-pressure mechanism. | `—` |
| №74 | `13_MEM_B_WEED` | `HERBICIDE_RESPONSE_ANOMALY` | `FFL_WEED_RESISTANCE_EVIDENCE` | `DECLARED_SHARED` | `OUTCOME_EVIDENCE` | Post-treatment anomaly/survival is evidence for resistance mechanism; no separate anomaly penalty after resistance interpretation. | `—` |
| №75 | `13_MEM_B_WEED` | `WEED_RESISTANCE_SELECTION_PRESSURE` | `FFL_WEED_RESISTANCE_EVIDENCE` | `DECLARED_SHARED` | `CAUSAL_PRECURSOR + OUTCOME_EVIDENCE` | Weed recurrence/survival and repeated MoA exposure support one resistance-selection hypothesis, not two stacked penalties. | `FFL_HERBICIDE_APPLICATION_EXPOSURE` |
| №76 | `14_MEM_C_HERBICIDE_MOA_LEGACY` | `WEED_SELECTION_PRESSURE_HISTORY` | `FFL_HERBICIDE_APPLICATION_EXPOSURE` | `DECLARED_SHARED` | `HIERARCHICAL_EVENT_IDENTITY` | Application/product/AI/MoA hierarchy collapses to one exposure event per selection mechanism; repeated MoA evidence may feed resistance without duplicate vote. | `FFL_WEED_RESISTANCE_EVIDENCE` |
| №77 | `14_MEM_C_HERBICIDE_MOA_LEGACY` | `RESISTANCE_SUSPICION` | `FFL_WEED_RESISTANCE_EVIDENCE` | `DECLARED_SHARED` | `DERIVED_CAUSAL_INTERPRETATION` | Survival + selection history + other evidence resolve one suspicion mechanism; evidence count may change confidence, not severity arithmetic. | `—` |
| №78 | `14_MEM_C_HERBICIDE_MOA_LEGACY` | `RESISTANCE_CONFIRMED_CONSTRAINT` | `FFL_WEED_RESISTANCE_EVIDENCE` | `DECLARED_SHARED` | `INDEPENDENT_CORROBORATION_TO_SAME_CLAIM` | Confirmed evidence can upgrade epistemic state/constraint but is not an extra resistance severity vote. | `—` |
| №79 | `14_MEM_C_HERBICIDE_MOA_LEGACY` | `CARRYOVER_PLANTBACK` | `FFL_CARRYOVER_PLANTBACK` | `DECLARED_DISTINCT_MECHANISM` | `DISTINCT_MECHANISM_SHARED_EVENT` | Carryover is residual chemistry, distinct from evolutionary selection although same application event may feed both. | `FFL_HERBICIDE_APPLICATION_EXPOSURE` |
| №80 | `14_MEM_C_HERBICIDE_MOA_LEGACY` | `CARRYOVER_GROUP_FALLBACK` | `FFL_CARRYOVER_PLANTBACK` | `DECLARED_SHARED` | `FALLBACK_CARRIER` | Group fallback is an uncertainty-preserving fallback to the same plant-back question, never an extra carryover voice. | `—` |
| №81 | `15_MEM_D_YIELD_PERFORMANCE` | `CROP_SPECIFIC_HISTORICAL_FIT` | `FFL_HISTORICAL_ANNUAL_INDEX` | `DECLARED_SHARED` | `DERIVED_VIEWS_OF_SAME_OBSERVATIONS` | Derived historical views share one annual-index lineage; may be displayed separately but cannot stack as independent performance evidence. | `—` |
| №82 | `15_MEM_D_YIELD_PERFORMANCE` | `DOWNSIDE_HISTORY_CONTEXT` | `FFL_HISTORICAL_ANNUAL_INDEX` | `DECLARED_SHARED` | `DERIVED_VIEWS_OF_SAME_OBSERVATIONS` | Derived historical views share one annual-index lineage; may be displayed separately but cannot stack as independent performance evidence. | `—` |
| №83 | `15_MEM_D_YIELD_PERFORMANCE` | `RELATIVE_STABILITY_CONTEXT` | `FFL_HISTORICAL_ANNUAL_INDEX` | `DECLARED_SHARED` | `DERIVED_VIEWS_OF_SAME_OBSERVATIONS` | Derived historical views share one annual-index lineage; may be displayed separately but cannot stack as independent performance evidence. | `—` |
| №84 | `15_MEM_D_YIELD_PERFORMANCE` | `HISTORICAL_STRESS_RESPONSE_CONTEXT` | `FFL_HISTORICAL_STRESS_RESPONSE` | `PARTIALLY_SHARED` | `DERIVED_FROM + WEATHER_STRATIFIER` | Annual index + validated weather class creates stress response; cannot auto-stack with same general index in one task. | `FFL_HISTORICAL_ANNUAL_INDEX` |
| №85 | `16_MEM_E_MANAGEMENT_RESPONSE` | `NUTRIENT_RESPONSE_LOCAL` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `PARTIALLY_SHARED` | `CAUSAL_CONTRAST_USING_SHARED_OUTCOME` | One treatment/comparator/outcome contrast voice per task. Same outcome shared with MEM_D stays one observation lineage; context/effect modifiers do not add response votes. | `FFL_OUTCOME_OBSERVATION` |
| №86 | `16_MEM_E_MANAGEMENT_RESPONSE` | `SEEDING_RESPONSE_LOCAL` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `PARTIALLY_SHARED` | `CAUSAL_CONTRAST_USING_SHARED_OUTCOME` | One treatment/comparator/outcome contrast voice per task. Same outcome shared with MEM_D stays one observation lineage; context/effect modifiers do not add response votes. | `FFL_OUTCOME_OBSERVATION` |
| №87 | `16_MEM_E_MANAGEMENT_RESPONSE` | `TILLAGE_RESPONSE_LOCAL` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `PARTIALLY_SHARED` | `CAUSAL_CONTRAST_USING_SHARED_OUTCOME` | One treatment/comparator/outcome contrast voice per task. Same outcome shared with MEM_D stays one observation lineage; context/effect modifiers do not add response votes. | `FFL_OUTCOME_OBSERVATION` |
| №88 | `16_MEM_E_MANAGEMENT_RESPONSE` | `PROTECTION_RESPONSE_LOCAL` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `PARTIALLY_SHARED` | `CAUSAL_CONTRAST_USING_SHARED_OUTCOME` | One treatment/comparator/outcome contrast voice per task. Same outcome shared with MEM_D stays one observation lineage; context/effect modifiers do not add response votes. | `FFL_OUTCOME_OBSERVATION` |
| №89 | `16_MEM_E_MANAGEMENT_RESPONSE` | `AMENDMENT_RESPONSE_LOCAL` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `PARTIALLY_SHARED` | `CAUSAL_CONTRAST_USING_SHARED_OUTCOME` | One treatment/comparator/outcome contrast voice per task. Same outcome shared with MEM_D stays one observation lineage; context/effect modifiers do not add response votes. | `FFL_OUTCOME_OBSERVATION` |
| №90 | `16_MEM_E_MANAGEMENT_RESPONSE` | `CONDITIONAL_RESPONSE_ROUTER` | `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` | `GOVERNANCE_ONLY` | `CONTEXT_ROUTER` | Routes matching response evidence into another decision mechanism; no standalone Force or response vote. | `—` |

---

# 6. DECISION-ENGINE ARBITRATION RULES

## 6.1 Pairwise lineage check

Before two Field-Factor-derived effects are allowed to influence the same decision, engine logic must be able to answer:

- Do they reference the same `observation_id`, application/event ID, sample ID, spatial ancestor or derivation input snapshot?
- Does one derive from the other or does a model output already consume the other?
- Do they share a declared `shared_lineage_instance_id`?
- Are they inside the same named mechanism and same decision task/effect?
- Is one only a context modifier, readiness gate, outcome evidence or corroborating evidence?
- Are the mechanisms explicitly distinct despite a shared event?
- Is independence unknown?

## 6.2 Arbitration table

| condition | legal behavior | illegal shortcut |
|---|---|---|
| same lineage instance + same named mechanism/task | emit one causal mechanism output; carriers remain trace/evidence | sum, average, count votes or pick max severity |
| model output + its consumed inputs | use output/accepted mechanism interpretation; retain inputs in trace | output plus inputs as extra Forces |
| precursor + outcome inside same pathway | one mechanism output; outcome may increase evidence maturity/confidence | two penalties because both are “negative” |
| independent corroboration of same claim | may upgrade epistemic state/confidence according to method contract | increase Force one band per supporting source |
| same event + explicitly distinct mechanisms | one voice per distinct named causal process | collapse processes OR count event as third vote |
| context modifier already consumed | modifier stays in trace only | modifier added again after mechanism output |
| UNKNOWN_INDEPENDENCE | do not stack automatically; HOLD/UNKNOWN if material | assume independent because IDs differ |
| governance/readiness/zone record | no agronomic voice | convert gate/readiness into penalty |
| conflicting carriers | preserve conflict and apply mechanism conflict rule | average carriers to produce one clean value |

## 6.3 Force rule

```text
shared carriers
→ evidence / context / derivation trace
→ ONE named mechanism interpretation
→ at most ONE mechanism-local Force / Gate / UNKNOWN for that causal_voice_scope
```

Forbidden:

```text
WEAK = 1
MODERATE = 2
STRONG = 3
sum / average / weighted sum / evidence-count boost
```

No rule in this registry converts confidence into severity or severity into arithmetic.

---

# 7. CONFIDENCE / EPISTEMIC ARBITRATION

Multiple carriers may legitimately strengthen **knowledge**, but only when they are not merely copies/derivatives of each other.

| evidence situation | confidence/epistemic consequence | Force consequence |
|---|---|---|
| same observation copied into two consumers | none; same atom | none |
| model output plus its own inputs | none by count; lineage transparent | none |
| proxy plus independent direct observation of same mechanism | direct observation may upgrade maturity/confidence | mechanism remaps only if its contract says evidence class changes the mapping; no automatic band boost |
| two genuinely independent observations of same mechanism | may support recurrence/coverage/confidence per method | no severity-by-count rule |
| independent laboratory confirmation of suspected resistance | may change epistemic state from suspicion toward confirmed within scope | constraint/Force follows resistance contract, not “+1 evidence” |
| conflicting independent evidence | confidence/epistemic conflict remains visible | HOLD/UNKNOWN or mechanism-specific conflict rule; never average |

---

# 8. SHARED ROOT EVENT BUT DISTINCT CAUSAL PROCESS — EXPLICIT EXCEPTIONS TO OVER-COLLAPSE

These cases are especially important because a naive “same lineage = merge everything” implementation would be wrong.

| shared root | process A | process B | rule |
|---|---|---|---|
| one herbicide application | `WEED_SELECTION_PRESSURE_HISTORY` — evolutionary selection | `CARRYOVER_PLANTBACK` — residual chemistry / plant-back | both mechanisms may exist; application event is shared evidence, not an extra voice |
| same historical yield observation | `MEM_D` relative historical performance | `MEM_E` treatment-response contrast | both questions may be displayed; overlapping decision influence cannot double-count the outcome atom |
| same OM observation | water-buffer / structure context | N mineralization or pesticide-fate context | distinct causal processes may coexist; OM observation itself is not a generic positive/negative vote |
| same terrain observation | erosion/topographic exposure | operation feasibility / wet trafficability | distinct named processes may coexist; within each process slope/TWI/etc do not multiply |
| same pest object | pest abundance/damage | biological-control mechanism | distinct mechanisms; no arithmetic subtraction or compensatory score |

---

# 9. SPATIAL / IDENTITY LINEAGE

Double counting can also be created by identity, not agronomy.

Required governance:

- field split/merge ancestry must be known before parent observations are inherited by children;
- one sample/analyte imported twice must be reconciled before it can count as evidence;
- one obstacle mapped to several operations remains one obstacle identity;
- one canonical harmful object keeps one identity even when aliases/raw names differ;
- product/AI/MoA hierarchy keeps separate identity layers but one application exposure event;
- conflict records are shared by consumers rather than cloned into several independent “failures”.

No spatial or identity lineage record emits Force by itself.

---

# 10. LIVE RUNTIME DELTA

Live `main` receipt: `8cc53d84752b4e4b9daad9e4da684e88e44134bc`.

Current runtime lineage support is materially narrower than this target contract:

- `fieldFactor.ts` currently has one explicit shared family: `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`;
- other signals default to a `SOLE` family;
- current grouping is by `shared_lineage_instance_id`;
- relation type, root evidence identity, causal-object scoping and explicit `causal_voice_scope` are not yet represented as a full cross-signal contract;
- `CORE_E_OPERABILITY` is still absent from live top-level runtime;
- MEM_A/B/C/D/E dedicated cross-signal lineages are not implemented.

### Critical implementation warning

Do **not** simply extend today’s `groupBySharedLineage()` with all families in this registry and treat each family as one global group. That would over-collapse legitimate distinct mechanisms that share an upstream event. Implementation must preserve the two-layer distinction in §2.

---

# 11. GOLDEN / NEGATIVE CASES FOR THE LATER CROSS-SIGNAL TEST PACKAGE

| case | setup | expected |
|---|---|---|
| `LG-01` | texture + OM + CEC → PTF water buffer | one substrate lineage; no 4-vote water result |
| `LG-02` | high TWI + repeated wet entry + CORE_E delay | one wet-trafficability voice; delay validates, not adds |
| `LG-03` | Bray P low under invalid high-pH context | P state UNKNOWN_BY_METHOD; no P-low + pH double penalty |
| `LG-04` | low Mg test + low Mg share + high Ca share | one K/Mg or Ca/Mg uptake mechanism |
| `LG-05` | same crop repeat + short return | one RETURN pressure voice |
| `LG-06` | host continuity + recurrent Sclerotinia | one object-specific disease persistence mechanism; two evidence carriers |
| `LG-07` | trap catches consumed by migration model | one migration lineage |
| `LG-08` | larvae observed + matching crop injury | one pest-damage mechanism |
| `LG-09` | weed survival + repeated HRAC + resistance suspicion | one resistance mechanism; evidence may upgrade epistemic status only |
| `LG-10` | product + AI + MoA for one application | one selection exposure event |
| `LG-11` | same herbicide application feeds selection and carryover | two distinct causal mechanism voices allowed; no third application vote |
| `LG-12` | carryover model consumes pH/OM/weather | no model + pH + OM + dry-weather stacking |
| `LG-13` | MEM_D rank/group/anchor/bootstrap from same indices | display views, one historical-evidence lineage |
| `LG-14` | same yield outcomes in MEM_D and MEM_E | one outcome atom; different questions, arbitration required |
| `LG-15` | Field Rating + MEM_D with unknown Rating method | UNKNOWN_INDEPENDENCE; no automatic stacking |
| `LG-16` | same obstacle affects sowing/spraying/harvest | one obstacle identity, multiple consumer bindings |
| `LG-17` | proxy and direct observation conflict | preserve conflict; no averaging |
| `LG-18` | two different diseases active | distinct causal objects; both visible, no TOTAL_DISEASE_SCORE |
| `LG-19` | P strong limitation + K adequate | no cross-element compensation |
| `LG-20` | parent field split into children | no silent duplication/inheritance without spatial lineage review |

---

# 12. ACCEPTANCE / EXIT GATE

1. all 16 canonical signals represented;
2. all 90 contextual records have an explicit lineage disposition;
3. all known/potentially shared seams from the accepted contracts are classified;
4. existing explicit lineage IDs preserved;
5. candidate/unnamed seams receive stable machine IDs without creating new agronomic claims;
6. `SOLE` explicitly remains “no shared lineage declared”, not “independent proven”;
7. evidence/root lineage separated from causal voice scope;
8. model output + consumed inputs cannot double-vote;
9. product/AI/MoA hierarchy cannot triple-vote;
10. rotation repeat/return/concentration cannot multiply one recurrence cause;
11. host continuity + biological recurrence do not automatically create two penalties;
12. wetness/terrain/operability seam has one operation-specific voice;
13. pH/nutrient/method interactions cannot duplicate one pathway;
14. MEM_D derived views remain one annual-index lineage;
15. MEM_D/MEM_E shared outcomes remain one observation atom;
16. shared event but causally distinct mechanisms are not over-collapsed;
17. UNKNOWN_INDEPENDENCE forbids automatic stacking;
18. governance/readiness/zone records never emit agronomic Force;
19. confidence cannot be increased by counting copied/derived evidence;
20. no sum/average/weight/max-severity arbitration introduced;
21. conflicts remain explicit and are never silently averaged;
22. commercial variables absent;
23. runtime implementation delta named without authorizing code;
24. document is sufficient for the next Data Requirements / Owners step without rereading chat.

```text
EXIT GATE: PASS
SHARED/POTENTIAL LINEAGE CENSUS: PASS
90-MECHANISM COVERAGE: PASS
HIDDEN SCORE / ARITHMETIC: NONE
OVER-COLLAPSE PROTECTION: EXPLICIT
OWNER-LEVEL CONTRADICTION: NONE FOUND
RUNTIME IMPLEMENTATION: NOT AUTHORIZED / NOT COMPLETE
```

---

# 13. SOURCE MANIFEST

| source | sha256 | role |
|---|---|---|
| `FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md` | `659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1` | accepted assembly registry |
| `FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md` | `e36d7d1d117e3537e4734c2dc84698fed227da01df837b320d9cb54099978ac0` | accepted assembly registry |
| `FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md` | `41a4b3bd4088ab850b706b58d207776065a2df43839f61c24df653a346cd838f` | accepted assembly registry |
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

Live Git factual-state receipt is in the YAML header and must be re-verified before later implementation handoff.

---

# 14. NEXT BOUNDED ACTION

After Owner acceptance:

```text
FIELD_FACTOR_V1_DATA_REQUIREMENTS_AND_OWNERS_2026-08-25.md
```

That document owns input/source/owner/coverage/acquisition requirements. It must not reopen lineage theory, create new causal votes or invent missing data.

# STOP
