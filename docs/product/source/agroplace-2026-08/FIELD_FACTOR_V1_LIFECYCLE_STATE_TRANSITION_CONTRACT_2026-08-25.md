<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 57d56f6d24d30d309b5e546662383febe6e713b92a4d29721fc26d5682ee71c5. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# LIFECYCLE / STATE TRANSITION CONTRACT
## Persistent state integrity: RECALCULATE → CANDIDATE → DELTA → HUMAN CONFIRM → CURRENT → SNAPSHOT · 2026-08-25

```yaml
artifact_type: FIELD_FACTOR_V1_LIFECYCLE_STATE_TRANSITION_CONTRACT
status: OWNER_REVIEW_CANDIDATE
claimed_authority: PERSISTENT_FIELD_FACTOR_STATE_GOVERNANCE__IMPLEMENTATION_FACING
runtime_authorization: false
canonical_repo: Dragonfly-erp/agroplace-weather
live_main_verified_at_assembly: 6f9a782a1165750e84a1b90662002b14afbf0e48
canonical_signal_count: 16
signal_17: FORBIDDEN
contextual_mechanism_count: 90
lifecycle_object_count: 13
typed_delta_dimension_count: 19
golden_lifecycle_case_count: 32
exit_gate_count: 22
persistent_state_unit: field_id × signal_key × complete_compound_signal_package
state_version_coordinate: signal_package_version
signal_identity_rule: field_id + signal_key
state_identity_rule: state_version_is_not_signal_identity
backbone: RECALCULATE → CANDIDATE → DELTA_VS_CURRENT → HUMAN_CONFIRM → CURRENT → SNAPSHOT
override_rule: COMPUTED_CURRENT + EXPLICIT_HUMAN_OVERRIDE = EFFECTIVE_STATE_VIEW
reset_rule: RESET_OVERRIDE → LATEST_VALID_COMPUTED_CURRENT
raw_evidence_rule: IMMUTABLE_BASE__CORRECTIONS_AND_SUPERSESSION_ARE_LAYERED
owner_decision_from_prompt: NO_MATERIAL_DELTA_DOES_NOT_REWRITE_CURRENT__ANY_MATERIAL_DELTA_REQUIRES_HUMAN_REVIEW
database_ddl_authorization: false
screen_03_authorization: false
next_bounded_action_after_acceptance: FIELD_FACTOR_V1_MODELLED_PROXY_UNKNOWN_REGISTER
```

> **Purpose.** This contract defines the complete temporal life of persistent Field Factor v1 state: how a state is first created, recalculated, compared, confirmed, made current, overridden, reset, marked stale or invalid, snapshotted and replayed. It does not define formulas, thresholds, data acquisition, contextual Force mapping, UI, database DDL or recommendation logic.

> **Critical boundary.** A Field Factor persistent state is not a live weather/candidate verdict. The 90 registered contextual mechanisms are ephemeral evaluations bound to an immutable Field Factor/Decision Context snapshot. They may become stale and be recomputed; they never write their Force/Gate result back into persistent Field Factor.

> **Authority rule.** Final Resolution Sweep + 16 Signal Contracts + the five preceding System Assembly registries govern. A lifecycle gap is not permission for implementation to overwrite CURRENT, collapse UNKNOWN, treat latest data as automatically authoritative, or invent a universal reset.

---

# 0. ASSEMBLY VERDICT

```text
LIFECYCLE CENSUS: PASS
16 / 16 persistent signal packages covered; Signal 17 remains forbidden
90 / 90 contextual mechanisms assigned to the ephemeral evaluation lifecycle
four temporal planes separated: EVIDENCE · PERSISTENT STATE · CONTEXTUAL EVALUATION · CALIBRATION
raw evidence immutable; corrections/adjudications layered
candidate ≠ current ≠ override ≠ effective view ≠ snapshot
CURRENT is an accepted pointer to an immutable state version, not a mutable blob
same state_code can still carry a material delta
UNKNOWN/HOLD/conflict/identity loss are first-class transitions
no silent overwrite, automatic newest-wins, universal reset, score or severity arithmetic
no-material recalculation produces an audit receipt and does not rewrite CURRENT
any material delta requires exact-version human review
Owner-level contradiction between accepted source contracts: NONE FOUND
```

The contract deliberately allows an honest `CURRENT = UNKNOWN`. A complete lifecycle is not one that fills every state; it is one that preserves why a state is unknown and prevents an older apparently comfortable state from silently surviving after its evidence fails.

---

# 1. SCOPE AND SYSTEM ROLE

## 1.1 What this document owns

```text
RAW / GOVERNED EVIDENCE
→ versioned dependency snapshot
→ deterministic recalculation
→ immutable candidate
→ typed delta vs exact current
→ human confirmation when material
→ current pointer to accepted immutable state
→ immutable historical snapshot / replay receipt
```

Separate overlay:

```text
LATEST VALID COMPUTED CURRENT
+
ACTIVE EXPLICIT OVERRIDE
=
EFFECTIVE STATE VIEW
```

The effective view must expose **both** the computed current and override. It is not a replacement observation and not a new source of measured truth. An override normally requires a confirmed CURRENT baseline; the initial honest UNKNOWN baseline is confirmed first, then an override may be applied where authorized.

## 1.2 What this document does not own

- raw formulas, thresholds, lookup tables or method evidence — Method/Parameter Registry;
- crop/candidate/weather/task activation and Force/Gate mapping — Contextual Mechanism Registry;
- shared causal voice policy — Shared Lineage Registry;
- source/owner/fallback/acquisition map — Data Requirements & Owners Registry;
- maturity taxonomy across MEASURED/DERIVED/MODELLED/PROXY/DECLARED/UNKNOWN — next assembly register;
- database tables/migrations, API design, UI or workflow screens;
- ГОСПОДАРСТВО-ПІЛОТ v0.2 outputs;
- agronomic recommendation, product ranking or commercial choice.

## 1.3 Claimed authority

This is a **state-governance contract**, not runtime acceptance. It is sufficient to tell an implementation executor what temporal semantics must be preserved, but it does not authorize code, migration, deployment or promotion of candidates into CURRENT.

---

# 2. GOVERNING INVARIANTS

1. `RAW_EVIDENCE` is immutable. Correction, retraction, adjudication and supersession create new linked records; they never rewrite historical evidence.
2. `RECALCULATE` never mutates CURRENT. It creates a new immutable candidate or a failure receipt.
3. `CANDIDATE ≠ CURRENT`. A candidate is a reproducible proposal tied to an exact dependency snapshot.
4. `CURRENT` means human-confirmed persistent Field Factor state, not “latest computation”.
5. `CURRENT` is a pointer to an accepted immutable state version. Promotion moves the pointer; prior versions remain history.
6. `UNKNOWN ≠ SAFE`, `MISSING ≠ ZERO`, `CONFLICT ≠ AVERAGE`, `LATEST ≠ AUTHORITATIVE`.
7. Loss of evidence/coverage/identity can legitimately move a state toward UNKNOWN and is a material delta.
8. Same `state_code` does not imply no material change; method, identity, assignment, provenance, maturity, confidence, conflict, lineage, scope and reference set remain load-bearing.
9. `OVERRIDE` is an explicit overlay. It never edits computed CURRENT, raw evidence, identity, conflict or maturity.
10. `RESET` in v1 means `RESET_OVERRIDE`, not “erase/rebuild Field Factor”. No universal destructive reset exists.
11. `EFFECTIVE_STATE_VIEW` always keeps computed and overridden values separately visible.
12. All 16 top-level keys remain present. Lack of evidence is represented by explicit UNKNOWN/readiness state, not by inventing a 17th signal or silently omitting the key.
13. Compound signal facets remain compound. Promotion is atomic for the field×signal package; no internally inconsistent half-version becomes CURRENT.
14. `signal_id = field_id + signal_key` remains stable across state/method/version changes. `state_version` and `method_version` are provenance, not identity.
15. `ONE CAUSAL LINEAGE = ONE CAUSAL VOICE`; lifecycle/snapshotting cannot create duplicate votes from repeated copies.
16. Current weather, forecast, candidate crop, hybrid, sowing preview, price, supplier and availability do not recalculate persistent Field Factor.
17. Contextual mechanism results are ephemeral derived assessments; they never write back into Field Factor.
18. Calibration proposal is not calibration acceptance. No silent self-learning.
19. Field split/merge preserves ancestry and evidence scope; no blind copy or average.
20. Agronomic truth is upstream of commerce. Commercial changes do not stale or rewrite Field Factor.

---

# 3. FOUR SEPARATE TEMPORAL PLANES

## 3.1 Evidence lifecycle — factual substrate

```text
SOURCE-NATIVE EVIDENCE
→ immutable revision
→ optional correction / retraction / adjudication / supersession
→ new evidence revision
```

A correction changes which revision is currently eligible; it does not alter the old revision. Evidence ownership remains with its source/domain authority.

## 3.2 Persistent Field Factor lifecycle — this contract's center

```text
DEPENDENCY CHANGE
→ CURRENT marked STALE or INVALIDATED
→ RECALCULATE
→ immutable CANDIDATE
→ typed DELTA
→ no-material receipt OR human review
→ CURRENT pointer update
→ SNAPSHOT / replay receipt
```

## 3.3 Contextual mechanism lifecycle — ephemeral rheostat

```text
FIELD_FACTOR_SNAPSHOT
× DECISION_CONTEXT_SNAPSHOT
→ contextual mechanism evaluation
→ INACTIVE / UNKNOWN / Force / Gate
→ decision trace
```

A weather/candidate/phase/task change creates a new contextual evaluation. It does not create a new persistent Field Factor candidate.

## 3.4 Calibration lifecycle — governed model change

```text
LOCAL EVIDENCE
→ CALIBRATION_PROPOSAL
→ old/new comparison
→ backtest / validation
→ Owner review
→ ACCEPT
→ method/parameter/mapping@new_version
→ affected persistent recalculation and/or contextual re-evaluation
```

A proposal alone changes nothing in production semantics.

---

# 4. CANONICAL LIFECYCLE OBJECTS

| Object | Canonical role | Authority / owner | Mutability |
|---|---|---|---|
| RAW_EVIDENCE_REVISION | source-native observation/claim/event version; immutable base or explicit correction/supersession layer | Source/Observation authority | append-only; never overwritten |
| DEPENDENCY_SNAPSHOT | versioned manifest/hash of all load-bearing dependencies used for one calculation | Field Factor calculation service | immutable |
| RECALCULATION_EVENT | why/when/scope of a requested calculation and its success/failure receipt | Field Factor calculation service | append-only |
| DERIVED_CANDIDATE | reproducible proposed persistent signal package computed from one dependency snapshot | Field Factor calculation service | immutable after emission |
| DELTA_SET | typed comparison between exact candidate and exact current version | Field Factor delta service | immutable |
| HUMAN_REVIEW_DECISION | accept/retain/hold/invalidate/correction-route action on an exact candidate version/hash | Owner or explicitly delegated reviewer | append-only |
| CURRENT_CONFIRMED_STATE | pointer to one accepted immutable signal-package version for field×signal | Field Factor state authority | pointer changes only by accepted promotion |
| OVERRIDE_RECORD | explicit human overlay; never a correction of computed/raw truth | Owner or authorized domain reviewer | versioned append-only |
| EFFECTIVE_STATE_VIEW | current computed package plus active authorized override overlay, both visible | derived view | recomputed; not raw truth |
| SIGNAL_STATE_SNAPSHOT | immutable prior/current receipt for one field×signal package | Field Factor archive | immutable |
| FIELD_FACTOR_SNAPSHOT | manifest of all 16 signal versions, effective overlays and dependency/registry refs at one moment | Field Factor archive | immutable |
| NO_MATERIAL_DELTA_RECEIPT | proof that a recalculation changed no load-bearing semantics and therefore did not rewrite CURRENT | Field Factor audit ledger | append-only |
| STALENESS_RECORD | reason/scope/status showing CURRENT is stale, invalidated or pending review | Field Factor state authority | append-only transitions |
## 4.1 Truth-type boundaries

```text
RAW_EVIDENCE_REVISION        = what source/observer asserted or measured
DERIVED_CANDIDATE            = what the current contract computes from exact dependencies
CURRENT_CONFIRMED_STATE      = which candidate version human authority accepted as persistent state
OVERRIDE_RECORD              = explicit human overlay with reason/scope/validity
EFFECTIVE_STATE_VIEW         = current + overlay, both visible
SNAPSHOT                     = immutable historical receipt, never new factual authority
CONTEXTUAL_MECHANISM_RESULT  = ephemeral decision-context assessment, never persistent field truth
```

No object is allowed to impersonate another.

## 4.2 Minimum conceptual record shapes

### `DependencySnapshotV1`

```yaml
DependencySnapshotV1:
  dependency_snapshot_id:
  field_id:
  signal_key:
  created_at:

  field_identity_version:
  field_geometry_version:
  field_ancestry_version:
  passport_revision:
  history_revision:

  evidence_revision_refs: []
  source_release_refs: []
  observation_ids: []
  sample_ids: []
  assignment_versions: []
  identity_mapping_versions: []
  conflict_adjudication_versions: []

  signal_contract_version:
  final_signal_registry_version:
  method_parameter_registry_version:
  method_versions: []
  parameter_versions: []
  persistent_derivation_mapping_versions: []
  lineage_registry_version:
  data_requirements_registry_version:
  lifecycle_contract_version:
  engine_version:

  reference_set_refs: []
  local_calibration_versions: []
  freshness_basis_refs: []

  canonical_hash:
```

Context-only dependencies such as today's weather, candidate hybrid and price are excluded from this persistent hash. They belong to `DecisionContextSnapshotV1`.

### `FieldFactorCandidateV1`

```yaml
FieldFactorCandidateV1:
  candidate_id:
  field_id:
  signal_key:
  signal_id:  # stable field_id + signal_key
  candidate_version:
  dependency_snapshot_id:
  dependency_hash:
  computed_at:
  engine_version:

  facet_payloads: []
  state_payload:
  maturity_payload:
  confidence_payload:
  uncertainty_payload:
  conflict_payload:
  lineage_payload:
  reference_set_refs: []
  data_gap_refs: []

  candidate_status:
  calculation_trace_ref:
  validation_receipt_ref:
```

A candidate is immutable after emission. Any correction creates a newer candidate.

### `CurrentConfirmedStateV1`

```yaml
CurrentConfirmedStateV1:
  field_id:
  signal_key:
  signal_id:
  current_state_version_ref:
  accepted_candidate_id:
  accepted_by:
  accepted_role:
  accepted_at:
  review_decision_id:
  valid_from:
  valid_until: null
  freshness_status:
  latest_revalidation_receipt_ref:
```

The pointer/validity interval may change. The accepted state payload it references does not.

### `OverrideRecordV1`

```yaml
OverrideRecordV1:
  override_id:
  override_version:
  field_id:
  signal_key:
  target_facet_or_scope:

  computed_current_ref_at_creation:
  override_payload:
  origin_class: DECLARED
  override_authority_class: OWNER | DELEGATED_EXPERT
  reason_code:
  reason_text:
  evidence_or_observation_refs: []

  author_id:
  author_role:
  created_at:
  valid_from:
  valid_until:
  review_due_at:
  status:
  supersedes_override_id:
  reset_by_event_id:
```

### `FieldFactorSnapshotV1`

```yaml
FieldFactorSnapshotV1:
  snapshot_id:
  field_id:
  created_at:
  snapshot_reason:

  signal_versions:  # exactly 16 keys; each contains a version ref or explicit CURRENT_ABSENT
    CORE_A_TEXTURE:
    CORE_B_WATER_BEHAVIOUR:
    CORE_C_PH:
    CORE_C_BASE_SATURATION:
    CORE_C_ORGANIC_MATTER:
    CORE_C_NUTRIENT_SUPPLY:
    CORE_C_SOIL_ANALYSIS:
    CORE_D_RELIEF:
    CORE_E_OPERABILITY:
    MEM_A_ROTATION_PATTERN:
    MEM_B_DISEASE:
    MEM_B_PEST:
    MEM_B_WEED:
    MEM_C_HERBICIDE_MOA_LEGACY:
    MEM_D_YIELD_PERFORMANCE:
    MEM_E_MANAGEMENT_RESPONSE:

  current_validity_manifest:
  staleness_record_refs: []
  active_override_refs: []
  effective_state_manifest:
  registry_versions:
  dependency_hash_manifest:
  human_confirmation_refs: []
  field_ancestry_ref:
  canonical_hash:
```

Snapshot references authoritative versions; it does not duplicate them into a competing truth store. A missing accepted version is recorded as explicit `CURRENT_ABSENT / UNKNOWN`, never omitted or serialized as neutral.

---

# 5. IDENTITY, VERSIONING AND ATOMICITY

## 5.1 Stable signal identity

```text
signal_id = field_id + signal_key
```

The following never change signal identity:

- state code;
- facet values;
- method/parameter version;
- evidence bundle;
- reference set;
- maturity/confidence;
- override;
- human label.

They create new state/candidate/snapshot versions under the same signal identity.

## 5.2 Atomic unit of persistent promotion

The minimum atomic promotion unit is:

```text
field_id × signal_key × complete compound signal package
```

Facet computation may be narrow, but CURRENT cannot contain mutually inconsistent facet versions from one compound signal. Unchanged facets may be referenced from the prior package, provided the new package manifest pins every facet version and dependency.

The entire 16-signal Field Factor need not be rewritten for one pH change. A new whole-field snapshot may reference 15 unchanged current versions plus the one newly promoted signal version.

## 5.3 Cross-field atomicity for relative methods

Reference-set methods such as MEM_D can affect many fields. One reference-set release/version must define the entire recalculation cohort. A comparison cannot mix:

```text
field A using denominator/reference-set v2
field B using denominator/reference-set v1
```

Batch review/promotion is allowed, but the decision consumer must use a coherent release or HOLD.

## 5.4 Optimistic concurrency / exact candidate rule

Human review must bind to:

```text
candidate_id
candidate_version
candidate_hash
dependency_hash
delta_hash
```

If any dependency changes before confirmation, the candidate becomes `SUPERSEDED` and cannot be promoted.

---

# 6. CANONICAL STATUS VOCABULARIES

## 6.1 CURRENT freshness/validity

| Status | Meaning |
|---|---|
| CURRENT_ABSENT | no accepted current version exists; no fallback/default may be invented |
| CURRENT_FRESH | accepted current version is supported by the latest accepted/revalidated dependency receipt |
| CURRENT_STALE | dependency changed or freshness expired; old current remains historically valid but cannot be presented as fresh |
| CURRENT_INVALIDATED | field/identity/assignment/method authority was proven invalid; current cannot be used as valid agronomic truth |

## 6.2 Candidate review/execution status

| Status | Meaning |
|---|---|
| NONE | no candidate is open |
| COMPUTING | recalculation event exists; CURRENT is unchanged |
| PENDING_REVIEW | candidate and typed delta exist; material review required |
| HELD_PENDING_EVIDENCE | candidate cannot be promoted until named evidence/adjudication exists |
| ACCEPTED_PROMOTED | candidate was accepted and became CURRENT |
| REJECTED | candidate was rejected with reason; current validity is handled separately and may remain stale or invalidated |
| SUPERSEDED | a newer dependency/candidate version made this candidate ineligible for promotion |
| FAILED | calculation failed; CURRENT is never mutated |

## 6.3 Override status

| Status | Meaning |
|---|---|
| NONE | no active override |
| ACTIVE | override applies within its exact target/scope/validity |
| REVIEW_REQUIRED | underlying current/scope/dependency materially changed; override cannot continue silently |
| EXPIRED | validity window or review date ended; history remains |
| RESET | active override was deliberately removed; effective state returns to latest valid CURRENT |
| SUPERSEDED | a newer explicit override version replaced it with lineage link |
These are lifecycle statuses, not agronomic severity and not score inputs.

---

# 7. CANONICAL STATE MACHINE

```text
CURRENT_FRESH / CURRENT_ABSENT
        |
        | load-bearing dependency changed
        v
CURRENT_STALE or CURRENT_INVALIDATED
        |
        v
RECALCULATE
        |
        +---- failure ----------------------> FAILED (CURRENT unchanged)
        |
        v
IMMUTABLE CANDIDATE
        |
        v
TYPED DELTA vs exact CURRENT
        |
        +---- NO MATERIAL DELTA -----------> append receipt; CURRENT version unchanged; freshness restored
        |
        +---- MATERIAL DELTA --------------> PENDING HUMAN REVIEW
                                              | ACCEPT → CURRENT pointer moves; prior CURRENT snapshot
                                              | RETAIN → candidate rejected; current remains stale unless lawfully revalidated
                                              | HOLD → named evidence/adjudication gap
                                              | DATA CORRECTION → correction workflow, then new candidate
```

## 7.1 Transition table

| Event | From | Condition | To | Non-negotiable consequence |
|---|---|---|---|---|
| INITIALIZE | CURRENT_ABSENT | compute complete | INITIAL_CANDIDATE | human confirmation required even when result is UNKNOWN |
| DEPENDENCY_CHANGED | CURRENT_FRESH | load-bearing dependency changes | CURRENT_STALE + RECALCULATE | mark stale before computing; no silent use as fresh |
| AUTHORITY_INVALIDATED | CURRENT_FRESH/STALE | field/identity/assignment/source authority disproven | CURRENT_INVALIDATED + RECALCULATE/HOLD | old state visible only as historical receipt |
| RECALC_SUCCESS_NO_MATERIAL_DELTA | CURRENT_STALE | typed delta contains no material axis | CURRENT_FRESH + NO_MATERIAL_DELTA_RECEIPT | CURRENT pointer/version is not rewritten; no human click |
| RECALC_SUCCESS_MATERIAL_DELTA | CURRENT_* | one or more material axes changed | CANDIDATE_PENDING_REVIEW | exact candidate/hash locked for review |
| ACCEPT_CANDIDATE | PENDING_REVIEW | authorized human accepts exact candidate | candidate→CURRENT; prior CURRENT→SNAPSHOT | promotion is append-only and atomic per signal package |
| RETAIN_CURRENT | PENDING_REVIEW | candidate is rejected for named contract/evidence defect | candidate REJECTED; CURRENT retained | CURRENT remains STALE unless revalidated by a lawful reason |
| HOLD_FOR_EVIDENCE | PENDING_REVIEW/COMPUTING | load-bearing evidence missing/conflicted | HELD_PENDING_EVIDENCE | UNKNOWN/HOLD visible; no default |
| INVALIDATE_CURRENT | PENDING_REVIEW/CURRENT_STALE | review proves prior CURRENT basis is no longer lawful | CURRENT_INVALIDATED + HOLD/RECALCULATE | old state remains historical only; no consumer fallback |
| ROUTE_TO_DATA_CORRECTION | PENDING_REVIEW | raw/source/identity/assignment defect found | candidate rejected/held; correction workflow opened | override is forbidden as a repair shortcut |
| NEW_DEPENDENCY_WHILE_PENDING | PENDING_REVIEW | newer dependency snapshot arrives | old candidate SUPERSEDED; new RECALCULATE | stale candidate cannot be promoted |
| RECALC_FAILED | COMPUTING | execution/validation failure | FAILED; CURRENT unchanged and stale/invalidated flag retained | failure receipt + retry path required |
| APPLY_OVERRIDE | CURRENT exists | authorized explicit overlay accepted | OVERRIDE ACTIVE; EFFECTIVE view changes; computed CURRENT unchanged | snapshot/decision receipt created |
| UNDERLYING_CURRENT_CHANGED_WITH_OVERRIDE | OVERRIDE ACTIVE | material new CURRENT promoted | OVERRIDE REVIEW_REQUIRED | no silent continuation or deletion |
| RESET_OVERRIDE | OVERRIDE ACTIVE/REVIEW_REQUIRED/EXPIRED | authorized reset event | override RESET; EFFECTIVE→latest valid CURRENT | history preserved; no universal reset |
| FIELD_SPLIT | parent CURRENT | new governed field identities/geometries | parent snapshots + child candidates | no blind copy; evidence inheritance by spatial/causal scope |
| FIELD_MERGE | multiple CURRENT packages | new governed merged field identity | parent snapshots + merged candidate | no average/newest-wins |
## 7.2 First initialization

When no CURRENT exists, the first calculation produces `INITIAL_CANDIDATE`. It cannot be silently promoted. Human confirmation establishes the baseline CURRENT.

For v1 baseline, all 16 canonical signal keys must exist. Missing evidence becomes structured UNKNOWN/readiness state, not omitted key and not default neutral.

## 7.3 No-material path — accepted Owner rule

```text
NO MATERIAL DELTA
→ no human confirmation required
→ CURRENT pointer/version is not rewritten
→ append NO_MATERIAL_DELTA_RECEIPT
→ link exact new dependency snapshot/hash
→ restore CURRENT_FRESH where lawful
```

This path is allowed only when **all load-bearing delta dimensions are non-material**. A same state label is not enough.

## 7.4 Material path

```text
ANY MATERIAL DELTA
→ HUMAN REVIEW REQUIRED
```

No automatic “safe change”, “confidence-only change”, “identity-only change” or “UNKNOWN downgrade” shortcut exists.

## 7.5 Rejection does not make old truth fresh

A reviewer may reject a candidate because it is contract-invalid, uses unaccepted evidence, contains a calculation defect or needs correction. The reason is recorded.

If the candidate is valid but merely undesirable, it must not be rejected to preserve a preferred old state. Correct path:

```text
accept valid candidate as CURRENT
→ apply explicit override if contractually authorized
```

Retaining CURRENT after a valid material delta leaves it `CURRENT_STALE` or `CURRENT_INVALIDATED`; the system cannot relabel it fresh by preference.

---

# 8. RECALCULATION TRIGGER CONTRACT

## 8.1 Global trigger classes

Persistent recalculation is triggered by a load-bearing change in one or more of:

```text
FIELD IDENTITY / GEOMETRY / ANCESTRY
FIELD PASSPORT / VERIFIED HISTORY / GOVERNED OBSERVATION
SOURCE RELEASE / EVIDENCE REVISION / ASSIGNMENT / ADJUDICATION
CANONICAL ENTITY IDENTITY / JOIN
PERSISTENT DERIVATION METHOD / PARAMETER
REFERENCE SET / WINDOW / ELIGIBILITY
LOCAL CALIBRATION ACCEPTANCE
FRESHNESS / COVERAGE / CONSUMER READINESS
ENGINE CONTRACT VERSION
```

Planned periodic cycles may check dependencies, but they do not force a new CURRENT if no material delta exists.

## 8.2 Explicit non-triggers for persistent Field Factor

```text
current weather or forecast
current soil moisture as one unaccepted live reading
candidate crop / hybrid / sowing preview / phase / task
current machine/labour/contractor availability
current protection or nutrition recommendation
price / supplier / commercial availability / market pressure
calibration proposal not yet accepted
contextual state→Force mapping change that does not alter persistent facet semantics
```

These may trigger contextual re-evaluation or operational review, never persistent overwrite.

## 8.3 Persistent derivation mapping vs contextual mapping

Some Signal Contracts name “mapping version” as a trigger. The lifecycle distinguishes:

```text
PERSISTENT_DERIVATION_MAPPING
raw/facet evidence → persistent descriptor/state
→ persistent RECALCULATE

CONTEXTUAL_MECHANISM_MAPPING
persistent state × crop/candidate/weather/task → Force/Gate
→ contextual re-evaluation only
```

Implementation must not use one generic `mapping_version` to blur these two planes.

---

# 9. SIGNAL-SPECIFIC TRIGGER MATRIX — 16 / 16

| # | signal_key | Persistent candidate triggers | Explicit non-triggers | Special lifecycle rule |
|---|---|---|---|---|
| №1 | `CORE_A_TEXTURE` | new/corrected texture fractions or class; source/field assignment reconciliation; new bulk-density layer; new penetrometer profile; new root/structure/crusting observation; field split/merge; persistent parameter or derivation-method version; accepted local calibration; resolved source conflict; material spatial-scope change | current weather/forecast; planned but unperformed tillage; candidate hybrid change | Current weather and candidate choice re-evaluate contextual mechanisms only. A pure state→Force mapping revision is contextual; it does not rewrite CORE_A unless persistent facet semantics changed. |
| №2 | `CORE_B_WATER_BEHAVIOUR` | new soil/retention observation; soil assignment resolution; texture/OM/CEC correction; new validated multi-year satellite model; new DEM/RTK terrain model; closed recurring wetness evidence; persistent method/parameter version; accepted local calibration; field split/merge; reference-set change for relative facets | today's rain; current rain gap/forecast; one live soil-water reading | One live water reading belongs context unless governed ingestion promotes it into a persistent observation series. CEC/texture/model outputs retain carrier lineage. |
| №3 | `CORE_C_PH` | new pH test; sample assignment correction; method metadata correction; soil-source authority resolution; field split/merge; new field-labelled sample; persistent method/parameter update; accepted local calibration; amendment followed by actual remeasurement; source conflict resolution | rain/forecast; one crop symptom; lime application alone; product recommendation; current crop choice | An amendment event does not change persistent pH without a new governed measurement. pH(H2O) and pH(KCl) remain method-specific carriers. |
| №4 | `CORE_C_BASE_SATURATION` | new soil analysis; CEC/cation-method metadata correction; field assignment correction; soil authority resolution; carbonate/EC/SAR/Al evidence added; field split/merge; persistent parameter update; accepted local calibration; source conflict resolution | current weather; crop selection; fertilizer recommendation alone; gypsum application alone; symptom without soil evidence | A changed contextual mechanism mapping does not itself change exchange-complex facts. A denominator/method change is always a material provenance/method delta. |
| №5 | `CORE_C_ORGANIC_MATTER` | new comparable OM/SOC test; analyte/method correction; field-assignment correction; soil-source authority resolution; new comparable historical sample; field split/merge; persistent parameter version; accepted local calibration | rain; one cover-crop season; residue application alone; forecast; visual dark-soil impression; fertilizer recommendation | OM/SOC/humus/LOI are not silently converted. A new method family creates a new candidate with METHOD/COMPARABILITY delta, not a fake trend. |
| №6 | `CORE_C_NUTRIENT_SUPPLY` | new soil test; method/depth/sample-handling correction; source assignment correction; soil authority resolution; P Olsen importer repair; persistent parameter version; accepted local calibration; field split/merge; facet-specific freshness expiry or major leaching event where contractually relevant | generic current weather for stable P/K/Mg facets; fertilizer recommendation; crop choice alone | Freshness is analyte/facet/consumer-specific; no global package expiry. Sulfate-S may become stale while pH/P/K remain usable. |
| №7 | `CORE_C_SOIL_ANALYSIS` | new soil package/raw protocol; source identity repair; field/sample assignment repair; method/depth/date/unit correction; importer/parser or raw→typed schema version; source conflict adjudication; Data Foundation release change; field split/merge; accepted evidence calibration; consumer-required freshness expiry | current crop/candidate; weather/forecast; commercial changes | This is evidence/readiness governance with force_eligible=false. Per-analyte readiness can change without a global package score. |
| №8 | `CORE_D_RELIEF` | geometry authority repair; field split/merge; new polygon; new DEM version; new RTK/machine elevation; datum/CRS correction; conditioning/flow/TPI/TWI method version; accepted local calibration; source conflict resolution | rainfall; current crop; one wet event; tillage change; current machinery | Geometry authority precedes DEM. Current wetness changes contextual mechanisms, not terrain fingerprint. |
| №9 | `CORE_E_OPERABILITY` | new/reconstructed access point; bridge/culvert/gate change; permanent obstacle add/remove; drainage infrastructure change; field split/merge; geometry authority change; new relevant operation logs/telemetry; new repeated wet-entry evidence; accepted local calibration; declared constraint review/update; recurring pattern no longer supported by recent covered evidence | today's rain/tomorrow's forecast; current crop; current machinery/labour/contractor availability; fuel price/market pressure | Declared operability evidence is legal but remains DECLARED. A new fleet changes contextual feasibility, not persistent field structure. |
| №10 | `MEM_A_ROTATION_PATTERN` | new accepted actual crop episode; crop identity/role correction; unknown year resolved; plan→executed actual transition; fallow confirmed/corrected; family/host taxonomy mapping version; field split/merge; window roll-forward; historical source correction; identity/adjudication change | weather; current candidate/recommendation; disease forecast; fertilizer/protection recommendation | Plan is not actual. Immediate predecessor is not nearest known predecessor. Window roll-forward creates a new candidate while old history remains replayable. |
| №11 | `MEM_B_DISEASE` | new disease/scouting observation; coverage metadata change; lab diagnostic result; harmful-object/crop identity repair; alias or host-mapping version; unknown year resolved; historical model/proxy version; field split/merge; source correction/adjudication; accepted local calibration | today's weather/forecast; candidate hybrid; fungicide price/product availability | Loss of valid scouting coverage can move NOT_OBSERVED_WITH_COVERAGE to UNKNOWN and is always a material delta. Modelled pressure never becomes observed disease. |
| №12 | `MEM_B_PEST` | new direct observation/trap/injury event; life-stage/count/unit/sampling-method correction; trap operability correction; injury attribution update; harmful-object/type/host mapping repair; historical proxy/model update; persisted beneficial observation; field split/merge; source adjudication; accepted local calibration | commodity/insecticide price; current spray capacity; economic-threshold version alone; today's forecast | Current threshold/economics alter contextual interpretation. Trap zero requires operability; no row never becomes absence. |
| №13 | `MEM_B_WEED` | new weed observation; identity/agronomic-role correction; volunteer source link; growth-stage or density/cover/frequency update; patch geometry or emergence cohort evidence; seed-set/seed-return event; seedbank sample/model version; perennial propagule evidence; post-treatment survival/resistance evidence update; field split/merge; source adjudication; local calibration version | herbicide price/supplier/product availability; today's weather alone; new Protection recommendation | Post-treatment survival does not automatically become resistance. Weed role/category corrections (including broomrape routing) are identity/material deltas. |
| №14 | `MEM_C_HERBICIDE_MOA_LEGACY` | new herbicide application evidence; product/composition/AI identity adjudication; AI→MoA/HRAC/crosswalk version; application date/rate/treated geometry recovered; MEM_B survival link; resistance declaration or bioassay/genetic result; carryover observation; field split/merge; source correction/adjudication; accepted local calibration | current weather rewriting exposure history; current Protection strategy; commercial availability | Current weather can re-evaluate carryover activation/degradation, but does not rewrite persistent exposure. Product→AI→MoA identity repairs are material and lineage-aware. |
| №15 | `MEM_D_YIELD_PERFORMANCE` | yield observation add/edit/retraction; yield-quality/crop identity/moisture basis/harvested area correction; peer eligibility/reference population change; field added/removed; denominator/anchor/bootstrap version; field split/merge; historical stress-classifier version; source adjudication | current weather; current candidate/hybrid; market price | Reference-set changes can invalidate many fields at once and require one coherent release/version. Same yield observations shared with MEM_E retain one evidence lineage. |
| №16 | `MEM_E_MANAGEMENT_RESPONSE` | new experiment/contrast; treatment/comparator/assignment/as-applied correction; outcome/yield-map cleaning/geometry correction; confounder/context data added; analysis-method version; response declaration; field split/merge; accepted local calibration; response conflict resolution | current weather alone; external evidence alone as Field-specific response; commercial recommendation | External evidence may trigger review but not fabricate a Field-specific response. Candidate association remains candidate until causal-design/quality review and human acceptance. |
## 9.1 Trigger scope rule

A trigger recalculates only affected signals/facets/fields unless the dependency is genuinely shared. Examples:

- one pH sample → affected field's `CORE_C_PH` + readiness package, not all 16 signals;
- one peer-set change → all affected MEM_D fields because denominator lineage is shared;
- one harmful-object identity adjudication → only records/signals referencing that identity;
- one accepted calibration version → every state/mechanism governed by that version, no more.

---

# 10. DEPENDENCY SNAPSHOT AND HASH

## 10.1 Minimum dependency content

The accepted Final Resolution requires at least:

- field history revision;
- soil source and assignment revision;
- field passport revision;
- Foundation join revision;
- parameter/mapping registry revision;
- engine version;
- reference set;
- local calibration version.

This contract expands that minimum into the `DependencySnapshotV1` record in §4 without changing its meaning.

## 10.2 Canonical hash rules

- canonical field ordering and stable serialization;
- IDs and versions, never human labels as identity;
- no mutable-file-path-only reference;
- hash includes explicit absence/UNKNOWN where load-bearing;
- context-only values excluded;
- one hash per field×signal candidate plus a whole-field snapshot manifest hash;
- source release and assignment versions are separate;
- value provenance and field assignment provenance are separate;
- same observation reused across signals retains the same evidence revision ID/lineage.

## 10.3 No silent re-evaluation from mutable JSON

A candidate/snapshot is invalid for replay if it references only “current file contents”. It must pin exact versions/hashes. Re-running old code on today's mutable source is not replay.

---

# 11. TYPED DELTA CONTRACT

A delta compares the exact immutable candidate against the exact current version. It is not a text diff and not a severity score.

| delta_type | What changed | Materiality rule |
|---|---|---|
| STATE_DELTA | state code/epistemic state changed | ALWAYS_MATERIAL |
| FACET_DELTA | facet added/removed or internal facet disposition changed | ALWAYS_MATERIAL |
| VALUE_DELTA | native measurement/descriptor changed | MATERIAL_BY_METHOD_TOLERANCE; if no authorized tolerance, any change is material |
| EVIDENCE_DELTA | evidence carrier set changed | MATERIAL when authority, independence, coverage or claim support changes; otherwise auditable corroboration |
| PROVENANCE_DELTA | source/origin/jurisdiction/release/author changed | ALWAYS_MATERIAL when load-bearing |
| ASSIGNMENT_DELTA | value→field/sample/geometry assignment changed | ALWAYS_MATERIAL |
| IDENTITY_DELTA | field/crop/object/product/AI/organism identity or mapping changed | ALWAYS_MATERIAL |
| METHOD_DELTA | analytical/derivation/cleaning/model method version changed | ALWAYS_MATERIAL unless explicitly declared non-semantic patch |
| PARAMETER_DELTA | threshold/lookup/anchor/eligibility/coverage parameter changed | ALWAYS_MATERIAL |
| MATURITY_DELTA | MEASURED/DERIVED/MODELLED/PROXY/DECLARED/UNKNOWN or claim maturity changed | ALWAYS_MATERIAL |
| CONFIDENCE_DELTA | evidence confidence/separation/precision changed | ALWAYS_MATERIAL when it changes legal consumer use; downgrades always material |
| REFERENCE_SET_DELTA | peer membership/denominator/window/version changed | ALWAYS_MATERIAL for relative outputs |
| CONFLICT_DELTA | conflict opened/closed/adjudicated or conflict scope changed | ALWAYS_MATERIAL |
| UNKNOWN_DELTA | UNKNOWN/HOLD appeared, resolved or changed cause/scope | ALWAYS_MATERIAL |
| LINEAGE_DELTA | shared causal/evidence lineage membership or independence changed | ALWAYS_MATERIAL |
| SCOPE_DELTA | spatial/temporal/crop/operation/applicability scope changed | ALWAYS_MATERIAL when load-bearing |
| FRESHNESS_DELTA | analyte/facet/consumer readiness expired or was restored | ALWAYS_MATERIAL for affected consumer |
| ENGINE_CONTRACT_DELTA | persistent derivation engine/contract version changed | ALWAYS_MATERIAL |
| NON_LOAD_BEARING_METADATA_DELTA | spelling/comment/retrieval metadata changed without semantic/provenance effect | NON_MATERIAL; append receipt only |
## 11.1 Materiality decision

```text
MATERIAL = any load-bearing semantic, authority, scope, uncertainty or consumer-use change
NON_MATERIAL = metadata-only change that cannot change interpretation, provenance or decision eligibility
```

Where a Method/Parameter Registry tolerance exists, it governs `VALUE_DELTA`. Where no tolerance exists, any value change is material; lifecycle does not invent one.

## 11.2 Same-label trap

Example:

```text
CURRENT.state_code   = LOW_BY_METHOD
CANDIDATE.state_code = LOW_BY_METHOD
```

Still material if any of the following changed:

```text
Bray → Olsen
0–20 cm → 0–30 cm
field assignment modelled → field-labelled
canonical crop/object identity
source conflict opened
MEASURED → MODELLED
reference-set membership
lineage membership
freshness/consumer readiness
```

## 11.3 Delta cannot become a score

Forbidden:

```text
count(delta dimensions)
weight(delta types)
sum severity of changes
materiality percentage
```

Materiality is rule-based/non-compensatory: one critical identity or UNKNOWN delta is enough to require review.

---

# 12. HUMAN CONFIRMATION CONTRACT

## 12.1 What the human confirms

The human does **not** confirm that raw evidence magically became true. The reviewer confirms:

> this exact reproducible candidate, computed under this exact evidence/method/parameter/reference/identity snapshot, is accepted as the CURRENT persistent Field Factor state.

## 12.2 Allowed review actions

```text
ACCEPT_AND_PROMOTE
RETAIN_CURRENT_REJECT_CANDIDATE
HOLD_PENDING_EVIDENCE
INVALIDATE_CURRENT
ROUTE_TO_DATA_CORRECTION_OR_ADJUDICATION
```

`ACCEPT_UNKNOWN` is not a separate special action: an honestly UNKNOWN candidate may be accepted through `ACCEPT_AND_PROMOTE`. `INVALIDATE_CURRENT` is used when review establishes that the prior CURRENT has lost lawful identity/evidence/method support; it is not a preference action.

## 12.3 Minimum review receipt

```yaml
HumanReviewDecisionV1:
  review_decision_id:
  candidate_id:
  candidate_hash:
  dependency_hash:
  delta_hash:
  previous_current_ref:

  action:
  reason_code:
  reason_text:
  evidence_or_issue_refs: []

  reviewer_id:
  reviewer_role:
  reviewed_at:
```

## 12.4 Authority

Owner is final authority. Routine confirmation may be performed only by a role explicitly delegated by product governance. The lifecycle record stores actor and role; it does not invent RBAC policy.

Accepted local calibration/method/parameter changes still require the Owner path defined in source contracts.

## 12.5 Batch confirmation

A reviewer may accept a coherent batch, such as the 21-field ГОСПОДАРСТВО-ПІЛОТ v0.2 baseline or a shared MEM_D reference-set release, provided:

- every field×signal candidate remains individually addressable;
- every material delta and UNKNOWN is visible;
- one batch action references the exact candidate manifest/hash;
- no aggregate score substitutes for review;
- partial failures do not cause partial hidden promotion.

---

# 13. CURRENT CONFIRMED STATE

## 13.1 CURRENT is not “latest result”

CURRENT is the last accepted immutable state version. A newer candidate may coexist while CURRENT is stale/review-required.

## 13.2 UNKNOWN may be CURRENT

A legitimate current state can be:

```text
UNKNOWN
UNRESOLVED
NO_POSITIVE_RECORD
MODELLED / PROXY with visible maturity
CONFLICTED
```

depending on the Signal Contract. CURRENT does not mean “positive” or “complete”.

## 13.3 Stale current use

`CURRENT_STALE` may remain visible with its accepted date/dependencies, but consumers must receive the stale flag and candidate/recalculation status. A consumer may HOLD when stale evidence is load-bearing.

`CURRENT_INVALIDATED` cannot be silently consumed as valid agronomic truth. It is historical only until a lawful new current/override path exists.

## 13.4 Validity intervals

Promotion closes the prior current validity interval and opens the new one. Historical intervals are never rewritten to imply the new state was always known.

---

# 14. OVERRIDE CONTRACT

## 14.1 Canonical equation

```text
COMPUTED CURRENT
+
EXPLICIT ACTIVE OVERRIDE
=
EFFECTIVE STATE VIEW
```

The view exposes:

```text
computed_current
active_override
effective_payload
override_origin/reason/author/scope/validity
```

## 14.2 What override may do

- express an explicit expert/Owner decision where the Signal Contract permits human-declared or governance overlay;
- choose an effective descriptor/state for an exact field×signal×facet/scope;
- carry local field knowledge not yet present in machine-computable evidence;
- preserve the computed state side by side;
- trigger contextual re-evaluation using the effective overlay, with override provenance visible.

## 14.3 What override may never do

- edit/delete raw evidence;
- relabel DECLARED/PROXY/MODELLED as MEASURED/OBSERVED;
- silently resolve entity identity or source conflict;
- change method/parameter/reference-set provenance;
- fabricate scouting coverage/negative evidence;
- turn a proxy into hard BLOCK unless an explicit gate contract permits it;
- bypass legal/safety/integrity authority;
- hide UNKNOWN;
- create a universal field score;
- act as a correction mechanism for bad data.

## 14.4 Override scope and multiplicity

One active override per exact target/scope is the safe v1 default. A new override must explicitly supersede the old one; no timestamp-only latest-wins.

A whole-field override is forbidden in v1. A signal-level override is allowed only when the signal is effectively single-facet for that target, or when every affected facet/scope is explicitly named and justified. For compound signals, the default target is the smallest meaningful facet/state scope.

## 14.5 Override under changing CURRENT

Any material promotion of underlying CURRENT marks active override `REVIEW_REQUIRED`. It is neither automatically deleted nor silently carried forward.

A `CURRENT_INVALIDATED` event also marks the override `REVIEW_REQUIRED` unless the override has an independently valid, contract-authorized basis outside the invalidated dependency. Even then, the invalidated computed current and the override's declared origin remain visible; the override cannot make the invalid current look measured or fresh.

During review, effective view shows both values and the review-required flag. If the override is load-bearing and cannot be validated for the new current/scope, downstream decision may HOLD.

---

# 15. RESET SEMANTICS

## 15.1 Closed v1 meaning

```text
RESET = RESET_OVERRIDE
```

Effect:

```text
close active override
→ preserve override history/reason/author/version
→ effective state returns to LATEST VALID COMPUTED CURRENT
```

## 15.2 No universal destructive reset

Forbidden meanings:

```text
delete evidence
delete candidates
delete snapshots
restore factory defaults
set UNKNOWN to neutral
recalculate and auto-accept
return to computed state from override creation time
```

Reset uses the latest valid CURRENT at reset time. If CURRENT is absent/invalidated, effective state becomes UNKNOWN/HOLD according to the contract; reset cannot resurrect invalid history.

---

# 16. SNAPSHOT CONTRACT

## 16.1 Two snapshot levels

### Signal snapshot

Immutable receipt for one field×signal package/version, including prior current, candidate, dependencies, confirmation and override state where relevant.

### Whole Field Factor snapshot

Immutable manifest of all 16 current signal versions and active/effective overrides at a point in time.

## 16.2 Snapshot creation events

Create immutable snapshot receipts on:

- initial baseline acceptance;
- every material candidate promotion;
- explicit override apply/supersede/reset/expiry decision;
- field split/merge ancestry transition;
- explicit release/batch acceptance;
- creation of a Decision Context that requires a replayable Field Factor anchor, if no suitable snapshot already exists.

A no-material recalculation creates a lightweight audit receipt, not unnecessary full version churn.

## 16.3 Snapshot minimum contents

- field/signal stable IDs and versions;
- full compound facet package refs;
- computed CURRENT and effective override view refs;
- evidence/source/assignment/identity refs;
- method/parameter/engine/registry versions;
- reference-set/calibration/lineage versions;
- uncertainty/conflict/UNKNOWN/Data Gap refs;
- human confirmation/override/reset refs;
- dependency hashes;
- field ancestry;
- timestamp/reason/canonical hash.

## 16.4 Snapshot is not factual authority

Snapshot answers:

> what did the system know, compute, accept and effectively expose at that time?

It does not replace source evidence, Field History or Data Foundation identity truth.

## 16.5 Replay

Historical replay must use exact pinned versions. If a dependency is unavailable, replay status is `UNREPLAYABLE_WITH_CURRENT_ASSETS`, not a reconstructed guess.

Two modes remain explicitly separate:

```text
AS_KNOWN_THEN
→ replay the exact snapshot with its historical evidence, identities, methods, parameters and overrides

RECOMPUTE_AS_KNOWN_NOW
→ apply today's accepted contract to selected historical evidence as a new analytical candidate/receipt
→ never mutate or replace the historical snapshot
```

---

# 17. STALENESS, INVALIDATION AND FAILURE

## 17.1 STALE vs INVALIDATED

```text
STALE
= previously accepted state remains historically valid, but a newer dependency/freshness condition requires review/recalculation

INVALIDATED
= the authority/identity/assignment/method basis was proven wrong or unusable for this field/scope
```

Examples of STALE:

- new comparable soil sample;
- new season close;
- reference-set update;
- accepted parameter version;
- analyte freshness expiry.

Examples of INVALIDATED:

- soil sample assigned to wrong field;
- geometry identity disproven;
- harmful object/product/AI identity mapping overturned;
- unit/method corruption;
- source package retracted for integrity.

## 17.2 Candidate failure

Failure never clears staleness and never mutates CURRENT. Required receipt:

```yaml
RecalculationFailureV1:
  recalculation_event_id:
  dependency_snapshot_id:
  affected_field_signal_refs: []
  failure_class:
  validation_errors: []
  retryable:
  failed_at:
```

## 17.3 Consumer behavior

- fresh CURRENT may be consumed under its contract;
- stale CURRENT is visible with warning and candidate/recalc state;
- invalidated CURRENT cannot be presented as active truth;
- pending material candidate is not CURRENT;
- critical unknown/stale dependency may HOLD a decision;
- consumer never silently falls back to old CURRENT as SAFE.

## 17.4 Downstream staleness

When CURRENT/effective Field Factor changes, every dependent `DecisionContextSnapshot`/influence result is checked by dependency hash. Only affected contextual mechanisms/decisions become stale; unrelated decisions are not globally invalidated.

---

# 18. FIELD SPLIT / MERGE / ANCESTRY

## 18.1 Split

```text
parent field CURRENT
→ immutable parent snapshot / ancestry relation
→ new child field identities/geometries
→ child candidates
```

Rules:

- CORE recomputed from child geometry/field-assigned evidence;
- spatially assignable observations may follow exact geometry/provenance;
- whole-field/non-spatial evidence is not blindly duplicated;
- MEMORY inheritance records `INHERITED_FROM_PARENT` and scope limitation;
- child unknown is legal;
- MEM_D continuity is limited where yield/history mapping is not 1:1;
- parent history remains historical; no back-edit.

## 18.2 Merge

```text
multiple parent CURRENT states
→ immutable parent snapshots / ancestry refs
→ new merged-field candidate
```

No average of state codes, confidence or severity. Recompute from underlying evidence where method permits. Otherwise preserve separate carriers/conflicts and emit UNKNOWN/HOLD.

## 18.3 Geometry authority first

Split/merge cannot be finalized from area rank/nearest-name heuristics. Unresolved geometry identity produces candidates/HOLD, not silent ancestry.

---

# 19. CALIBRATION / METHOD / PARAMETER VERSION TRANSITIONS

## 19.1 Proposal is not active version

```text
CALIBRATION_PROPOSAL
≠
LOCAL_MAPPING@accepted_version
```

Proposal, experiment or external evidence does not stale persistent state merely by existing.

## 19.2 Acceptance effect

After governed validation/backtest/Owner acceptance:

- create new immutable method/parameter/mapping/calibration version;
- identify exact affected persistent signals and contextual mechanisms;
- persistent derivation change → candidate lifecycle;
- contextual state→Force change → contextual re-evaluation only;
- preserve old version for replay;
- never rewrite raw observations to fit new mapping.

## 19.3 No silent self-learning

Verified actuals may generate calibration proposals. No one season, correlation or model output directly changes production mapping.

---

# 20. CONTEXTUAL MECHANISM LIFECYCLE — 90 / 90

All 90 accepted contextual mechanisms follow one common temporal rule:

```text
immutable FieldFactorSnapshot/current-version manifest
× immutable DecisionContextSnapshot
× mechanism/mapping version
→ immutable influence/evaluation record
```

A contextual record carries at least:

```yaml
mechanism_id:
mechanism_version:
field_factor_snapshot_ref:
source_signal_state_version_refs: []
decision_context_snapshot_ref:
input_dependency_hash:
applicability:
activation:
output: INACTIVE | UNKNOWN | Force | Gate
confidence_uncertainty:
lineage_refs: []
created_at:
staleness:
```

Triggers for contextual re-evaluation include weather, forecast, candidate, hybrid, crop phase, sowing preview, task, management, operation capability, accepted effective override and persistent CURRENT change.

Forbidden:

```text
contextual Force/Gate → persistent Field Factor state
candidate-specific verdict → field memory
current weather → persistent water/terrain/history rewrite
```

---

# 21. SPECIAL HIGH-RISK TRANSITIONS

## 21.1 Negative biological evidence loses coverage

A previous negative-with-coverage state cannot survive if coverage/operability becomes unresolved. The candidate may become UNKNOWN/NO_POSITIVE_RECORD; old CURRENT becomes stale/invalid as applicable.

## 21.2 Identity adjudication

Identity change is never “metadata only”. It can reroute biological category, host relation, product composition, AI/MoA or field assignment. Candidate + material delta required.

## 21.3 Method change without state-code change

Always material by default. Human review verifies comparability and authority.

## 21.4 Reference-set change

Relative outputs are versioned. Old rank/index remains historical; new cohort creates new candidates. No silent recomputation of history.

## 21.5 External evidence and MEM_E

External research may create a reference/evidence intake or review request. It does not create Field-specific CURRENT response without treatment/comparator/outcome/transferability support.

## 21.6 Current operation becomes verified history

Live operation/scouting remains context until accepted as verified actual/observation at cycle close. Only then may it trigger persistent MEMORY/CORE_E candidate.

---

# 22. GOLDEN LIFECYCLE CASES

| ID | Case | Expected contract behavior |
|---|---|---|
| LC-GC01 | Initial ГОСПОДАРСТВО-ПІЛОТ v0.2 baseline has no CURRENT | All 16 signal packages are emitted as candidates, including structured UNKNOWN; Owner/delegated reviewer confirms; baseline CURRENT and FIELD_FACTOR_SNAPSHOT created. |
| LC-GC02 | New soil protocol changes pH state | Old CURRENT marked stale; candidate + STATE/METHOD/PROVENANCE delta; human review; prior current snapshot preserved. |
| LC-GC03 | Exact source mirror/re-release keeps content hash, authority, assignment, method and semantic provenance unchanged | NON_LOAD_BEARING_METADATA_DELTA only; NO_MATERIAL_DELTA_RECEIPT restores freshness; CURRENT pointer/version unchanged; no full snapshot churn. |
| LC-GC04 | Method version changes but state label remains LOW_BY_METHOD | METHOD_DELTA is material; candidate requires review despite same state code. |
| LC-GC05 | Soil sample assignment to field is disproven | CURRENT becomes INVALIDATED; old state cannot remain fresh; new assignment/candidate or UNKNOWN/HOLD required. |
| LC-GC06 | Disease NOT_OBSERVED_WITH_COVERAGE loses valid coverage metadata | Candidate becomes UNKNOWN/NO_POSITIVE_RECORD as contract allows; UNKNOWN_DELTA is material; old negative state cannot persist silently. |
| LC-GC07 | Today's rain changes water stress | Persistent CORE_B unchanged; contextual mechanisms re-evaluate against the same Field Factor snapshot. |
| LC-GC08 | Candidate crop/hybrid changes | No persistent recalc; new DecisionContextSnapshot/influence records only. |
| LC-GC09 | Agronomist declares recurring access constraint while computed CORE_E is UNKNOWN | Computed CURRENT stays UNKNOWN; explicit DECLARED override changes effective view; no measured claim fabricated. |
| LC-GC10 | Raw field name/geometry is wrong | Route to source/identity correction; override is forbidden as repair; raw history preserved with correction/adjudication layer. |
| LC-GC11 | RESET_OVERRIDE | Active override is closed with reset event; effective view uses latest valid CURRENT; all override versions remain replayable. |
| LC-GC12 | Second override arrives | No silent latest-wins; prior override explicitly SUPERSEDED; scope/reason/author/version lineage retained. |
| LC-GC13 | Candidate pending review when newer evidence arrives | Old candidate SUPERSEDED; review cannot promote it; new dependency snapshot/candidate required. |
| LC-GC14 | MEM_D peer set changes | All affected field candidates use one reference-set release/version; mixed denominators are forbidden in one comparison. |
| LC-GC15 | Field split | Parent states/snapshots retained; child CORE recomputed; MEMORY inherited only where scope is assignable; non-1:1 MEM_D marked continuity-limited/UNKNOWN. |
| LC-GC16 | Field merge | No averaging of state codes; new merged candidate computed from underlying evidence with ancestry; parent snapshots retained. |
| LC-GC17 | Exact herbicide application date recovered | MEM_C candidate recalculates; selection history stays persistent; carryover readiness/context can improve; current weather still contextual. |
| LC-GC18 | External trial published for management practice | May trigger MEM_E review/reference intake; it does not automatically create Field-specific response CURRENT. |
| LC-GC19 | Calibration proposal created but not accepted | No method/parameter/mapping version change; no persistent recalc and no contextual production change. |
| LC-GC20 | Calibration accepted after backtest/Owner review | New governed version is created; only affected signals/mechanisms recalc; old version remains replayable. |
| LC-GC21 | Recalculation crashes | CURRENT unchanged; stale/invalidated status remains visible; failure receipt exists; no partial write. |
| LC-GC22 | Freshness expiry affects sulfate-S only | Affected nutrient facet/readiness becomes stale/UNKNOWN; pH/P/K/Mg are not globally expired. |
| LC-GC23 | Conflict opens but numeric state happens to stay same | CONFLICT_DELTA is material; human review required; no same-label shortcut. |
| LC-GC24 | Conflict adjudicated | New candidate cites adjudication/version; rejected source remains historical evidence; no erasure/newest-wins. |
| LC-GC25 | Active override exists when new computed CURRENT is promoted | Override enters REVIEW_REQUIRED; effective view exposes both; no silent carry-forward. |
| LC-GC26 | Valid candidate is unpopular to reviewer | Truth cannot be rejected for preference. Accept candidate as CURRENT, then apply explicit override if contractually allowed. |
| LC-GC27 | Candidate is legitimately UNKNOWN | UNKNOWN may be accepted as CURRENT; it is not zero/safe and may drive Data Gap/HOLD downstream. |
| LC-GC28 | Current invalidated and no candidate can be computed | Effective state is UNKNOWN/HOLD unless a contract-authorized override independently supports it; old current is historical only. |
| LC-GC29 | Decision engine stores STRONG return-interval Force back into MEM_A | FAIL: contextual output is ephemeral and cannot write back into persistent Field Factor. |
| LC-GC30 | Snapshot replay after methods and registries changed | Replay uses exact evidence/method/parameter/reference/lineage versions from snapshot and reproduces the historical candidate/current/effective view. |
| LC-GC31 | Yield observation is retracted | Retraction/tombstone is appended; original observation remains; MEM_D candidate recalculates; no physical historical erasure. |
| LC-GC32 | Current field operation log closes a season | Verified actual can enter Field History and trigger affected MEMORY/CORE_E candidate; unverified live operation remains contextual/operational. |
# 23. CURRENT RUNTIME IMPLEMENTATION DELTA

## 23.1 Known live state

Current `lib/engine/fieldFactor.ts` is a calculation-oriented runtime surface with 15 legacy signal keys and no `CORE_E_OPERABILITY`. The accepted target registry has 16 keys.

Repository/file review found no Field Factor-specific persisted contract for:

```text
candidate versions
current confirmed pointer
material delta object
human confirmation receipt
override/effective view/reset
staleness/invalidation
signal/whole-field snapshots
no-material revalidation receipt
```

This absence is implementation debt, not permission to invent lifecycle semantics during coding.

## 23.2 Minimum later implementation capabilities

Later bounded implementation must provide, without changing this contract:

- append-only evidence/correction references;
- deterministic dependency snapshot/hash;
- idempotent scoped recalculation;
- immutable candidate packages;
- typed material delta;
- exact-version human review/promotion;
- current pointer and validity intervals;
- stale/invalidated/failure states;
- explicit override/effective/reset lifecycle;
- signal + whole-field snapshots;
- split/merge ancestry;
- contextual snapshot binding and downstream staleness;
- anti-vacuous tests proving each target state actually occurred.

## 23.3 Explicitly not authorized here

- database DDL/migrations;
- API/UX design;
- code edits;
- automatic promotion of ГОСПОДАРСТВО-ПІЛОТ v0.2;
- broad event-sourcing framework;
- generic workflow engine;
- implementation merge/deployment.

---

# 24. ГОСПОДАРСТВО-ПІЛОТ v0.2 CONSEQUENCE

When ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculation eventually runs, its output is a **candidate batch**, not CURRENT truth.

Required sequence:

```text
21-field governed input snapshot
→ 16-signal candidates per field
→ typed old-vs-new / initial delta
→ audit report
→ Owner/delegated human review
→ baseline/current promotion
→ immutable snapshots
```

Do not force non-UNKNOWN outputs. Do not overwrite current legacy/runtime observations in place. A candidate computation can legitimately conclude that a prior confident state must become UNKNOWN.

---

# 25. EXIT GATE

| # | Gate | Result | Evidence |
|---|---|---|---|
| №1 | canonical backbone preserved | PASS | RECALCULATE→CANDIDATE→DELTA→HUMAN_CONFIRM→CURRENT→SNAPSHOT |
| №2 | raw evidence never overwritten | PASS | evidence revision/correction/supersession separation |
| №3 | all 16 signals covered | PASS | §9 matrix |
| №4 | contextual 90 mechanisms kept ephemeral | PASS | §20 |
| №5 | candidate/current/override/effective/snapshot separated | PASS | §4–§16 |
| №6 | no-material path does not rewrite CURRENT | PASS | §7.3 |
| №7 | any material delta requires review | PASS | §11–§12 |
| №8 | same label can still be material | PASS | §11.2 |
| №9 | UNKNOWN/conflict/identity loss protected | PASS | §2, §11, §17, §21 |
| №10 | override preserves computed state | PASS | §14 |
| №11 | RESET means RESET_OVERRIDE only | PASS | §15 |
| №12 | stale vs invalidated distinguished | PASS | §17 |
| №13 | field split/merge ancestry governed | PASS | §18 |
| №14 | calibration proposal cannot self-promote | PASS | §19 |
| №15 | dependency hash complete and context-separated | PASS | §4, §10 |
| №16 | compound facets promoted atomically | PASS | §5.2 |
| №17 | reference-set cohort consistency protected | PASS | §5.3, §21.4 |
| №18 | candidate supersession/concurrency defined | PASS | §5.4, §7 |
| №19 | failure cannot partially write | PASS | §7, §17.2 |
| №20 | ГОСПОДАРСТВО-ПІЛОТ v0.2 remains candidate batch | PASS | §24 |
| №21 | no universal score/weighting | PASS | §2, §11.3 |
| №22 | implementation-ready without chat intuition | PASS | objects, transitions, triggers, deltas, GCs |
```text
LIFECYCLE_STATE_TRANSITION_EXIT_GATE = PASS
```

No Owner-level contradiction was found between the accepted 16 Signal Contracts and the locked lifecycle backbone. This document closes the state-governance seam; it does not claim that runtime already implements it.

---

# 26. SOURCE MANIFEST

- Live Git `main` verified during assembly: `6f9a782a1165750e84a1b90662002b14afbf0e48`.
- `STATE.md` / `docs/CURRENT_EXECUTION.md`: writer/executor `NONE`; no next product batch auto-authorized.
- Governing architecture: `docs/ACTIVE_OWNER_PRODUCT_DIRECTIVE.md`, `docs/ACTIVE_PRODUCT_ROADMAP.md`, `ARCHITECTURE_PLAN.md`.
- Final Resolution lifecycle backbone: §15; calibration lifecycle: §14.3.
- Signal-specific recalculation triggers and special lifecycle rules: all 16 Signal Contracts.

| SHA-256 | Source file |
|---|---|
| `659ac528a58f5015ba6ab23b24565e8d5195089ae2dacd590947b6e8e58db8f1` | `FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md` |
| `e36d7d1d117e3537e4734c2dc84698fed227da01df837b320d9cb54099978ac0` | `FIELD_FACTOR_V1_METHOD_PARAMETER_REGISTRY_2026-08-25.md` |
| `41a4b3bd4088ab850b706b58d207776065a2df43839f61c24df653a346cd838f` | `FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md` |
| `da0e897b09a75eb11b4cda45666d0d6ce1d60b1601a7ce820c141e87d39e55b0` | `FIELD_FACTOR_V1_SHARED_LINEAGE_DOUBLE_COUNTING_REGISTRY_2026-08-25.md` |
| `14e099fe459c687bc3d2e15b312b468dc8451503b6fcb86d808fb2538d35e744` | `FIELD_FACTOR_V1_DATA_REQUIREMENTS_AND_OWNERS_2026-08-25.md` |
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

---

# 27. NEXT BOUNDED ACTION — AND STOP

After Owner review/acceptance, the next planned System Assembly artifact is:

```text
FIELD_FACTOR_V1_MODELLED_PROXY_UNKNOWN_REGISTER_2026-08-25.md
```

Its job is to provide one cross-system inventory of `MEASURED / DERIVED / MODELLED / PROXY / DECLARED / UNKNOWN / CONFLICTED` maturity without reopening lifecycle, methods, mechanisms, lineages or data ownership.

Do not begin ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculation, runtime implementation or Screen 03 before that remaining assembly register is accepted.

```text
STOP
```
