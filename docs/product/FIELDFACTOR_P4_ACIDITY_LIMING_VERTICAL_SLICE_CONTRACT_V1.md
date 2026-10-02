# FIELDFACTOR · P4 ACIDITY / LIMING VERTICAL SLICE CONTRACT V1

**Revision:** R3
**Status:** OWNER-APPROVED / LOCKED
**Amendment 1.1 (`DEC-019`, 2026-10-02):** the downstream gate is narrowed to
`P5B` / Screen 03 / Screen 03.1. `P5A` — factor-system foundation and approved
Screen 02 changes — is **not** held by the P4 gate. **No P4 PASS / HOLD / FAIL
requirement of this contract is changed or weakened.** See §16.1 and §17.6.
**Document class:** PRODUCT / METHOD / IMPLEMENTATION EXECUTION CONTRACT
**Phase:** P4
**Scope:** one `ACIDITY → LIMING` vertical architecture validated through a mandatory neutral PRIMARY CASE and, only when required, one real AUXILIARY COVERAGE CASE
**Implementation authority:** NOT GRANTED BY THIS DOCUMENT

---

# §0 · AUTHORITY / BOUNDARY

## 0.1 Purpose

This document governs HOW real P4 cases execute after they have been selected and validated by:

`FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1`

It governs:

- validated-case intake;
- runtime construction;
- Claim progression;
- grain transitions;
- acidity interpretation;
- Action applicability;
- rheostat/parameters;
- spatial behaviour;
- Action Cost execution;
- expected-response deferral;
- verification;
- guards;
- P4 architecture PASS / HOLD / FAIL semantics.

## 0.2 Case-selection ownership

This contract owns NO candidate selection.

The Readiness Protocol owns:

- PRIMARY selection;
- PRIMARY neutrality;
- candidate rejection;
- AUXILIARY COVERAGE selection when required.

### Law

> The Readiness Protocol decides WHICH real case or cases enter P4.
> The Vertical Slice Contract decides HOW those validated cases execute.

## 0.3 OD-3 = C+ · recorded as `DEC-018`

P4 has:

### mandatory PRIMARY CASE

selected neutrally to test decision correctness;

and

### conditional AUXILIARY COVERAGE CASE

selected only when PRIMARY does not exercise P4-owned active Action/rheostat/cost seams.

The AUXILIARY case exists for architecture coverage only.

It MUST NOT alter the PRIMARY agronomic result.

## 0.4 Higher authority

P4 remains subordinate to applicable current authorities including:

- Semantic Contract;
- Canonical Catalog;
- Money Attribution Contract;
- Evidence / Data-State Contract;
- Decision Architecture;
- Decision Case Contract;
- Roadmap;
- Traceability;
- Owner Decision Log;
- Readiness Protocol.

This revision does not alter the meaning of DEC-016 or DEC-017.

## 0.5 Non-goals

P4 MUST NOT:

- implement Screen 03;
- produce final `ZONAL`;
- activate historical Cause money without separate authority;
- use legacy acidity money as future Action benefit;
- invent universal liming defaults;
- invent expected response;
- redesign product architecture;
- select its own candidate field;
- aggregate PRIMARY and AUXILIARY as farm agronomic evidence.

---

# §1 · P4 OBJECTIVE

P4 MUST prove:

> The FieldFactor decision architecture can execute a real acidity/liming case honestly, including the possibility that the correct PRIMARY decision is NO ACTION, while also exercising every P4-owned active architecture seam on real evidence before final P4 PASS.

The conceptual chain remains:

soil source
→ measurement
→ canonical indicator
→ soil-acidity state
→ interpretation / possible Cause
→ Action applicability
→ `action.liming` where applicable
→ theoretical requirement
→ practical rate
→ rheostat/constraint
→ product conversion
→ supported spatial applicability
→ Action Cost component/result or blocker
→ expected-response/economics seam
→ verification plan.

### Critical `DEC-018` law

**NO ACTION IN PRIMARY ≠ P4 FAILURE**

But:

**UNEXERCISED P4-OWNED ACTIVE SEAMS ≠ FINAL P4 PASS**

If PRIMARY does not activate them, a real AUXILIARY COVERAGE CASE is required.

---

# §2 · CASE-ROLE INTAKE

## 2.1 PRIMARY CASE

PRIMARY is always required.

It arrives from Readiness with:

- safe case reference;
- source/provenance state;
- spatial support;
- readiness result;
- known blockers;
- neutral-selection receipt.

P4 MUST execute PRIMARY even if it appears likely to return no liming Action.

P4 MUST NOT replace PRIMARY because of its outcome.

## 2.2 PRIMARY no-action result

If the evidence correctly yields:

- NO ACTION;
- NOT APPLICABLE;
- or the authorized equivalent;

that result MUST be preserved.

It is positive evidence that the decision architecture can decline an Action.

It is NOT to be overwritten by AUXILIARY results.

## 2.3 Coverage determination

After PRIMARY execution, P4 MUST identify which P4-owned active seams were actually exercised.

If all required seams were exercised:

> no AUXILIARY case required.

If one or more required active seams were not exercised:

P4 MUST request an AUXILIARY COVERAGE selection from the Readiness Protocol.

The Vertical Slice MUST NOT select that case itself.

## 2.4 AUXILIARY COVERAGE intake

The AUXILIARY case arrives with:

- role explicitly identified as coverage;
- safe reference;
- coverage-selection receipt;
- source/provenance;
- support classification;
- exact seams it is intended to exercise.

P4 MUST execute it only for architecture coverage.

## 2.5 No agronomic aggregation

PRIMARY and AUXILIARY results MUST NOT be combined to infer:

- farm prevalence;
- farm recommendation priority;
- average liming need;
- representative field condition;
- farm statistics.

They contribute jointly only to:

> P4 ARCHITECTURE VALIDATION.

---

# §3 · SOURCE / INPUT EXECUTION CONTRACT

## 3.1 Source precedence

Execution MUST consume source/provenance preserved from authoritative raw supported observations and valid field association.

A derived field aggregate with unresolved raw backing MUST NOT become source truth.

Current known feasibility gap:

- the derived field soil layer contains records without established raw backing;
- the derived FIELD representation drops sample date.

Therefore P4 MUST retain date and provenance from raw supported observations through valid transformations.

## 3.2 Analytical pH identity

P4 MUST know which pH analytical measurement is used.

A separate `pH_method` metadata field is not mandatory when authoritative source schema encodes analytical identity through distinct columns.

### Law

**COLUMN IDENTITY MAY SATISFY ANALYTICAL METHOD IDENTITY**

where source authority establishes the mapping.

Current source distinctions include:

- `pH_KCl`;
- `pH_H2O`;
- `pH_буф`.

### Law

**pH_KCl ≠ pH_H2O ≠ BUFFER pH**

They MUST remain distinct.

## 3.3 General input law

Every used value MUST preserve:

- source;
- semantic role;
- unit;
- grain/support;
- temporal provenance;
- transformation lineage where relevant;
- origin state.

Missing MUST NOT become:

- zero;
- normal;
- field average;
- default rate;
- default price.

## 3.4 Required branch input

If a branch reaches a required unavailable/invalid input:

that branch MUST terminate in an explicit machine-inspectable blocker using authorized repository vocabulary.

No unauthorized substitute may be inserted.

---

# §4 · SPATIAL SUPPORT EXECUTION CONTRACT

## 4.1 Support comes from Readiness

P4 receives spatial-support classification from the Readiness Protocol.

It MAY validate runtime consistency.

It MUST NOT re-rank cases.

## 4.2 Single-zone precedence

If the observation has explicit real zone identity/polygon association:

> support = `ZONE_SAMPLED`

regardless of zone count.

### Laws

**ONE ZONE ≠ FIELD_COMPOSITE**

**ZONE COUNT DOES NOT DETERMINE SUPPORT**

## 4.3 FIELD_COMPOSITE

Requires field-composite support and no explicit zone association.

It supports FIELD-level decisions.

It MUST NOT imply within-field uniformity.

### Law

**FIELD_COMPOSITE ≠ WITHIN-FIELD UNIFORMITY**

## 4.4 ZONE_SAMPLED

Preserves zone support.

Zone evidence MAY support zone-level Action applicability.

It does not authorize final `ZONAL`.

## 4.5 GRID_OR_POINT_SAMPLED

Point observations remain observations.

Interpolation requires method authority.

### Laws

**SPATIAL OBSERVATION ≠ INTERPOLATED SURFACE**

**INTERPOLATED SURFACE = MODELLED / DERIVED**

## 4.6 NONE

### Law

**NO SOIL ANALYSIS ≠ NO SOIL PROBLEM**

A real PRIMARY acidity case should not arrive as NONE from Readiness.

A runtime contradiction must be surfaced, not silently repaired.

## 4.7 Current real-data limitation

Current reviewed farm data provide real `ZONE_SAMPLED` coverage.

They do not currently establish:

- true FIELD_COMPOSITE real case;
- true coordinate/grid soil observations.

P4 MUST NOT claim those product branches were real-data validated.

Synthetic/data-free negative fixtures MAY test their guards.

### Law

**REAL DATA COVERAGE OF A BRANCH ≠ VALIDITY OF THE PRODUCT LAW**

---

# §5 · CANONICAL CLAIM CHAIN

Conceptually:

raw observation
→ authorized acidity indicator
→ soil-acidity state
→ possible acidity Cause candidate
→ `action.liming` where applicable.

Actual IDs MUST be existing locked IDs.

## 5.1 Measurement

Measurement says what was measured.

It does not prove historical yield loss.

## 5.2 State

State interprets valid evidence under an authorized rule.

It MUST preserve provenance.

## 5.3 Cause candidate

An adverse pH state MUST NOT automatically become proven historical Cause.

### Law

**pH FINDING ≠ PROVEN HISTORICAL YIELD LOSS**

All materially plausible alternatives supported or left open by evidence remain visible.

There is NO fixed minimum number.

## 5.4 Action

### Law

**ACTION ≠ CAUSE**

A prospective Action may be technically justified without historical Cause-money permission.

### Law

**RECOMMENDATION EVIDENCE ≠ HISTORICAL CAUSE EVIDENCE**

---

# §6 · GRAIN / AREA TRANSITIONS

## 6.1 Grain law

Every grain transition requires:

- source grain;
- target grain;
- transformation rule;
- provenance.

No implicit copying.

## 6.2 SAMPLE → ZONE

Requires explicit zone association or approved transformation.

## 6.3 SAMPLE → FIELD

Allowed only under valid field-level support.

## 6.4 ZONE → FIELD

Requires explicit aggregation.

Zone provenance/date MUST remain traceable.

## 6.5 POINT/GRID → MODELLED SURFACE

Requires authorized interpolation method.

Modelled output MUST remain marked derived/modelled.

## 6.6 AREA authority

Area values are also provenance-bearing inputs.

Accounting field area and geometry-derived area MAY differ.

### Law

**AREA VALUE MUST CARRY SOURCE / GRAIN / PURPOSE**

For zone-grain Action quantity/cost:

use supported zone polygon area or another explicitly authorized spatial-area source.

For field-level economics:

declare the selected field-area authority.

Do NOT silently mix:

- accounting area;
- contour area;
- zone polygon area.

---

# §7 · DECISION CASE RUNTIME ARTIFACT

## 7.1 Construction validation — MUST

P4 Decision Case construction MUST be validated.

Semantic violations must be prevented at construction where repository-native design allows it.

At minimum:

- invalid blocker structure MUST NOT construct;
- invalid Claim references MUST NOT silently pass;
- required provenance MUST NOT silently disappear.

A frozen/immutable typed repository-native representation SHOULD be used unless CodeCode later demonstrates a better repository-native equivalent.

## 7.2 Deterministic representation

Equivalent validated inputs under the same authorities MUST produce deterministically equivalent semantic serialization.

## 7.3 Logical content

The runtime artifact MUST preserve enough structure to audit:

- case role: PRIMARY or AUXILIARY COVERAGE;
- safe case reference;
- source evidence;
- support/grain;
- Claims;
- Action applicability;
- rheostat/parameters;
- spatial seam;
- Action Cost component/result/blocker;
- expected-response seam;
- verification plan;
- blockers.

## 7.4 Blocker structure

A blocked layer MUST preserve conceptually:

- blocker reason;
- required inputs;
- affected component where relevant;
- grain/context;
- evidence/provenance state;
- owner phase where deferred.

## 7.5 Contract labels versus machine vocabulary

Conceptual meanings such as:

- BLOCKED;
- UNKNOWN;
- MISSING;
- INVALID;
- NOT YET IMPLEMENTED;
- NOT YET EXECUTED;
- NOT YET OBSERVED;
- PASS;
- HOLD;
- FAIL;

do NOT create new runtime enums.

### Law

**CONTRACT MEANING ≠ AUTOMATIC NEW ENUM**

CodeCode MUST map these meanings to existing:

- `DataState`;
- `MissingReason`;
- lifecycle/status vocabulary;
- structural representation;
- or another authorized mechanism.

Current feasibility review found no requirement for a new enum.

## 7.6 Execution versus observed result

P4 must preserve the semantic distinction between:

- actual execution;
- observed result.

This MAY be represented structurally as separate concepts/fields rather than new enums.

Required invariant:

> observed result present ⇒ actual execution present.

The contract does not dictate exact class implementation.

---

# §8 · ACIDITY INTERPRETATION

Measurement, State, Cause candidate and Action remain separate layers.

A low/adverse pH finding MAY support diagnosis.

It MUST NOT automatically create historical Cause-money authority.

Alternative explanations remain visible according to evidence.

No fabricated minimum alternative count.

---

# §9 · ACTION.LIMING

## 9.1 Action applicability

`action.liming` exists only when the authorized decision logic makes the Action applicable.

PRIMARY may correctly return no Action.

### Law

**PRIMARY NO ACTION IS A VALID DECISION RESULT**

## 9.2 Required method inputs

Exact inputs come from current authorized liming logic.

Potential dependencies may include:

- pH analytical identity;
- CEC;
- buffer pH;
- exchangeable acidity;
- crop/context;
- target;
- product chemistry;
- operational constraints.

Missing required inputs create blockers.

They do not authorize defaults.

## 9.3 Historical money

Historical acidity money has no authority to populate:

- Action Cost;
- expected response;
- expected benefit.

---

# §10 · RHEOSTAT / PARAMETER CONTRACT

## 10.1 Required distinction

P4 MUST distinguish:

1. theoretical liming requirement;
2. practical current Action rate.

They MUST NOT silently collapse.

## 10.2 Rheostat concepts

Where applicable, preserve:

- Action;
- parameter;
- unit;
- working range;
- upper bound/cap;
- stop condition;
- reason;
- uncertainty;
- evidence;
- parameter provenance;
- current status.

## 10.3 Current parameter reality

Feasibility review found:

- current liming logic is usable;
- current farm-scoped limits may be used for this farm;
- registration/versioning is incomplete;
- some universal-looking values are unregistered;
- some farm-derived values live in generic implementation code.

P4 MUST preserve:

- true scope;
- true authority;
- true current status;
- provenance.

It MUST NOT invent approval.

## 10.4 Farm scope

### Law

**FARM-SCOPED PARAMETER ≠ UNIVERSAL FIELDFactor DEFAULT**

Exact final parameter storage is implementation engineering.

This contract does not dictate file architecture.

Versioned registration/extraction MAY be required.

## 10.5 OD-2

OD-2 remains deferred to P8.

This revision does not decide universal liming defaults.

---

# §11 · SPATIAL DECISION SEAM

P4 MAY evaluate:

- supported spatial evidence;
- Action applicability;
- technical feasibility.

P4 MUST NOT issue final `ZONAL`.

FIELD_COMPOSITE:

- FIELD Action may be evaluated;
- zoning remains unevaluated.

ZONE_SAMPLED:

- zone applicability may be represented;
- no automatic final zonal prescription.

GRID/POINT:

- raw observations may be represented;
- interpolation requires approved method.

NONE:

- soil Action blocked.

Full zoning remains later-phase work.

---

# §12 · ACTION COST

## 12.1 P4 requirement

Action Cost remains inside P4.

But this contract distinguishes:

> REAL COMPONENT COST

from

> FULL TOTAL ACTION COST.

## 12.2 Current authority limitation

No authoritative Full Total Action Cost contract currently defines the mandatory complete component set.

Therefore:

> P4 MUST NOT DECLARE FULL TOTAL ACTION COST.

until a cost-semantics authority defines:

- which components are mandatory;
- how they combine;
- which input authorities satisfy them.

This is a named future method/product gap.

## 12.3 Current reachable real result

Current reviewed evidence can support a real:

> MATERIAL COST COMPONENT

when all of the following are valid:

- practical Action rate;
- supported treated area;
- material price;
- compatible units;
- source provenance.

Conceptually:

material cost
= valid rate × supported area × valid material price.

## 12.4 Other cost components

Application/implementation components MAY remain:

- missing;
- invalid for this Action;
- unknown provenance;
- blocked;

according to existing repository vocabulary.

Current reviewed evidence does NOT provide an authoritative lime-spreading operation cost.

A fertiliser-spreading price MUST NOT substitute.

### Law

**PRESENT BUT SEMANTICALLY WRONG INPUT ≠ VALID INPUT**

## 12.5 Cost-input semantic states

A cost input may conceptually be:

- AVAILABLE;
- MISSING;
- INVALID FOR THIS ACTION;
- UNKNOWN PROVENANCE;
- NOT REQUIRED FOR DECLARED COMPONENT SCOPE.

These are contract meanings.

They do not create machine enums.

## 12.6 Component-scope law

### Laws

**COMPONENT COST ≠ FULL TOTAL COST**

**MISSING COST INPUT ≠ ZERO**

P4 MUST NOT:

- omit a required component and label the result FULL TOTAL;
- treat missing application cost as zero;
- infer missing area without authority;
- infer missing rate without authority;
- silently repair incompatible units.

## 12.7 Cost blocker

For an unavailable required component, blocker structure MUST identify:

- blocker reason;
- required inputs;
- affected cost component;
- grain/context;
- evidence/provenance state;
- owner phase where applicable.

## 12.8 Product chemistry versus price authority

Current evidence contains different product descriptions in price reference versus canonical product passport.

Authority precedence is:

### PRICE SOURCE owns

- price;
- price date;
- price provenance.

### CANON PRODUCT PASSPORT owns

- composition;
- CCE;
- product chemistry used for method conversion.

### Law

**PRICE-SOURCE CHEMISTRY MUST NOT OVERWRITE CANON PRODUCT-PASSPORT CHEMISTRY**

## 12.9 Area in cost

For zone-grain material cost, use:

- supported zone polygon area;
- or another explicitly authorized spatial-area source.

Do not silently substitute accounting field area.

## 12.10 P4 PASS and cost

P4 MAY PASS with:

- a real material-cost component;
- explicit blockers for unavailable application/implementation components;

provided the result is NEVER labelled FULL TOTAL.

---

# §13 · EXPECTED RESPONSE / ECONOMICS SEAM

Expected response, added revenue and net improvement MAY remain blocked to P10.

P4 MUST NOT substitute:

- historical Cause money;
- legacy soil-response money;
- generic yield response;
- arbitrary percentages.

### Laws

**ACTION COST ≠ EXPECTED BENEFIT**

**RECOMMENDATION EVIDENCE ≠ VALIDATED EXPECTED-BENEFIT MODEL**

Later-phase blockers remain compatible with P4 PASS under existing governing decisions, including DEC-016 where applicable.

---

# §14 · VERIFICATION PLAN

## 14.1 Required plan

P4 MUST produce a future verification plan.

## 14.2 Current supported verification form

Current repository/method authority can support conceptually:

### what_to_measure

repeat relevant soil analysis at the supported grain;

### when

rule-based timing such as the next appropriate post-application sampling campaign;

### success criterion

qualitative/rule-based movement toward the applicable target.

## 14.3 Numeric threshold prohibition

Current authority does NOT support fabricating:

- numeric expected ΔpH;
- exact reaction rate;
- exact months-to-response target.

Therefore:

> P4 verification MAY PASS with a QUALITATIVE / RULE-BASED success criterion when that is all current authority supports.

A numeric criterion becomes valid only when supported by separate method/evidence authority.

## 14.4 Execution/result distinction

The verification structure MUST distinguish:

- Action actually executed;
- result later observed.

It MUST preserve the invariant:

> observed result present ⇒ actual execution present.

No new enum is required solely for this distinction.

---

# §15 · TEST / GUARD CONTRACT

## 15.1 Missing ≠ zero

Any missing required numeric input MUST NOT silently become zero.

## 15.2 Legacy isolation — import boundary

No P4/canonical module may import legacy soil-response/report paths in a way that introduces historical acidity/causal money into the P4 Decision Case.

## 15.3 Legacy isolation — direct artifact/read boundary

P4 MUST NOT directly consume legacy generated historical acidity/causal-money artifacts as input for:

- Cause money;
- Action Cost;
- expected response;
- expected benefit.

### Law

Legacy isolation is semantic.

It MUST cover both:

- code import path;
- direct file/artifact read path.

Filename examples MAY identify current hazards.

They MUST NOT define the entire guard.

## 15.4 Canonical-ID guard

Draft/non-authoritative IDs MUST NOT enter the canonical Claim chain.

## 15.5 Construction guard

Invalid Decision Case semantic structures MUST fail construction.

At minimum:

- malformed blocker;
- invalid Claim reference;
- dropped mandatory provenance.

## 15.6 Grain guard

No implicit FIELD ↔ ZONE copying.

## 15.7 Single-zone guard

Explicit real zone association MUST remain `ZONE_SAMPLED` even when only one zone exists.

## 15.8 Model-versus-measurement guard

Modelled/interpolated value MUST NOT be presented as measurement.

## 15.9 pH identity guard

`pH_KCl`, `pH_H2O` and buffer pH MUST remain non-interchangeable.

Source-column identity MAY satisfy analytical identity.

## 15.10 Action Cost component guard

Missing/invalid cost input MUST NOT become zero.

Incomplete components MUST NOT be declared FULL TOTAL.

## 15.11 Wrong-operation-cost guard

Fertiliser-spreading cost MUST NOT substitute for lime-spreading operation cost.

## 15.12 Product-authority guard

Price-source chemistry MUST NOT override canonical product-passport chemistry/CCE.

## 15.13 Area-authority guard

Area used in Action quantity/cost MUST preserve:

- source;
- grain;
- purpose.

## 15.14 Parameter-authority guard

Farm-scoped/unregistered parameter MUST NOT be presented as universal approved default.

## 15.15 Status-vocabulary guard

Capitalized conceptual labels MUST NOT automatically create new machine enums.

## 15.16 UI guard

No Screen 03 implementation in P4.

## 15.17 Final-ZONAL guard

No final ZONAL result from P4.

## 15.18 Coverage-role guard

AUXILIARY result MUST NOT:

- replace PRIMARY;
- modify PRIMARY conclusion;
- enter farm aggregation as representative evidence.

---

# §16 · ENTRY / EXECUTION FLOW

## 16.1 PRIMARY entry gate

Before PRIMARY execution:

- applicable authorities read;
- PRIMARY selected by Readiness;
- provenance valid;
- support classified;
- locked IDs resolved;
- legacy boundary known;
- runtime construction contract fixed;
- parameter scope/status honest;
- status meanings mapped to existing vocabulary;
- Screen 03 and Screen 03.1 closed (`DEC-019`); `P5A` is not gated.

## 16.2 PRIMARY execution

Execute PRIMARY honestly to its correct decision.

A NO ACTION result is allowed.

## 16.3 Coverage assessment

After PRIMARY:

determine whether all P4-owned required seams were exercised.

If YES:

proceed to exit evaluation.

If NO:

return to Readiness for AUXILIARY COVERAGE selection.

## 16.4 AUXILIARY entry

Coverage case must arrive selected and validated by Readiness.

The Vertical Slice MUST NOT choose it.

## 16.5 AUXILIARY execution

Execute only the required architecture coverage.

Do not rewrite PRIMARY.

---

# §17 · EXIT GATE

P4 final architecture result has contract meanings:

- PASS;
- HOLD;
- FAIL.

These do not automatically create runtime enums.

## 17.1 PASS under OD-3 = C+ (`DEC-018`)

P4 PASS requires BOTH:

### A. PRIMARY decision coverage

The neutrally selected PRIMARY completed honestly.

Its correct result MAY be:

- active liming Action;
- NO ACTION;
- NOT APPLICABLE;
- another authorized equivalent.

### AND

### B. P4-owned architecture seam coverage

Every required P4-owned active seam has been exercised on real data either:

- by PRIMARY itself;
- OR by a real AUXILIARY COVERAGE CASE.

Required active coverage includes, where applicable to the authorized P4 design:

- Action applicability;
- theoretical requirement;
- practical Action rate;
- real rheostat/constraint;
- product conversion;
- Action Cost result or Action Cost blocker.

If PRIMARY covers all these:

no AUXILIARY case is required.

If PRIMARY ends before these seams:

final PASS MUST NOT be issued until a valid AUXILIARY case exercises them.

## 17.2 Later-phase blockers

P9/P10/P12 seams MAY remain honest typed blockers under existing governing decisions.

P4 PASS does not require:

- final zoning;
- expected-benefit model;
- execution-feedback persistence.

## 17.3 Action Cost at PASS

PASS does NOT require fabricated FULL TOTAL Action Cost.

PASS MAY include:

- real MATERIAL COST COMPONENT;
- explicit blocked application/implementation components;
- no FULL TOTAL declaration.

## 17.4 HOLD

HOLD applies when architecture validation cannot complete honestly without violating P4 requirements.

Examples:

- no valid PRIMARY handoff;
- source/provenance contradiction;
- core canonical authority unavailable;
- required runtime blocker/provenance representation impossible;
- PRIMARY does not exercise required active seams AND Readiness cannot provide a valid real AUXILIARY COVERAGE CASE that exercises ALL remaining required P4-owned active seams.

This prevents a partially covering AUXILIARY from falling into an undefined state between PASS and HOLD.

A missing application-cost component alone does NOT force HOLD if the component blocker is represented honestly and P4's cost seam is exercised correctly.

## 17.5 FAIL

FAIL includes:

- semantic laundering;
- synthetic case presented as real;
- legacy-money contamination;
- missing→zero;
- invalid source accepted;
- derived record without raw backing treated as authority;
- grain loss;
- fake zone;
- fake interpolation;
- invented parameter authority;
- unauthorized universal default;
- incomplete component labelled FULL TOTAL;
- wrong operation cost substituted;
- price chemistry overwriting canonical passport chemistry;
- area source/grain laundering;
- invented enum from contract capitalization;
- AUXILIARY changing PRIMARY conclusion;
- Screen 03 scope expansion.

## 17.6 Downstream gate

**Amended by `DEC-019`.**

```
P4 PASS is NOT required to execute P5A
   (factor-system foundation, approved Screen 02 changes)

P4 PASS IS required before approval and implementation of
   P5B / Screen 03 / Screen 03.1
```

Untested PR functionality is **not** a source of production truth. The PASS /
HOLD / FAIL requirements of §17.1–§17.5 are **unchanged**.

---

# §18 · IMPLEMENTATION DELIVERABLES

After later approval, P4 implementation is expected to provide conceptually:

## 18.1 Runtime executor

Repository-native execution path for validated case roles.

## 18.2 Typed validated Decision Case

Construction MUST enforce required semantic/provenance constraints.

## 18.3 PRIMARY execution receipt

Including:

- safe PRIMARY reference;
- executed path;
- agronomic Decision result;
- seams exercised;
- blockers;
- verification plan.

## 18.4 Coverage assessment receipt

States:

- AUXILIARY required? YES / NO;
- exact uncovered seams.

## 18.5 AUXILIARY execution receipt — only if required

Including:

- safe coverage reference;
- exact coverage purpose;
- seams exercised;
- explicit statement that it does not alter PRIMARY.

## 18.6 One architecture validation result

The two role receipts MAY support one P4 architecture result.

They MUST NOT become one farm agronomic aggregate.

## 18.7 Claim chain

Inspectable canonical references.

## 18.8 Rheostat/parameter result

With honest scope/status/provenance.

## 18.9 Spatial result

Preserves real support.

## 18.10 Action Cost

Current acceptable shape may include:

- real material-cost component;
- explicit blockers for other components;
- no unsupported FULL TOTAL.

## 18.11 Verification plan

Qualitative/rule-based where that is the current authority limit.

## 18.12 Tests/guards

Executable or otherwise falsifiable guards from §15.

## 18.13 Exclusions

No:

- candidate selection inside Vertical Slice;
- Screen 03;
- final ZONAL;
- invented benefit;
- P12 full persistence;
- invented universal defaults.

---

# §19 · CURRENT FEASIBILITY NOTES / OPEN GAPS

These notes describe current reviewed repository/data reality.

They are not universal product laws.

## 19.1 Real support coverage

Current real farm soil evidence reaches `ZONE_SAMPLED`.

FIELD_COMPOSITE and GRID/POINT product laws remain valid but are not currently real-data validated.

## 19.2 Derived field layer

Current derived field representation has:

- records without established raw backing;
- loss of sample date.

It is not P4 source of truth.

## 19.3 Cost scope

Current evidence supports material-cost computation inputs.

It does not support authoritative Full Total Action Cost.

Full-total component semantics remain a future method/product gap.

## 19.4 Operation-cost gap

No current valid authority establishes lime-spreading operation cost.

A fertiliser-spreading price is invalid for that role.

## 19.5 Product source conflict

Price-source chemistry does not own composition/CCE.

Canonical product passport does.

## 19.6 Parameter registration

Current logic is usable but parameter registration/versioning is incomplete.

P4 must expose true provenance/status.

It must not solve final parameter storage architecture.

OD-2 remains P8.

## 19.7 Expected-response model

P4 does not create a P10 benefit model.

## 19.8 Verification threshold

Current authority supports qualitative/rule-based verification.

It does not authorize invented numeric ΔpH or reaction timing.

---

# §20 · OWNER DECISION LOG REFERENCE

The Owner decision behind this contract is recorded, append-only, as:

> **`DEC-018` · P4 PRIMARY + conditional AUXILIARY COVERAGE**

in `docs/product/FIELDFACTOR_OWNER_DECISION_LOG.md`.

`DEC-018` records:

> P4 retains a neutrally selected PRIMARY CASE.
> If PRIMARY does not activate the required active liming/rheostat/cost seams, a separately labelled real AUXILIARY COVERAGE CASE is selected explicitly for method/runtime coverage, and that case must exercise every required seam PRIMARY left unexercised.
> The auxiliary case does not alter PRIMARY's agronomic conclusion and is not a farm recommendation case.

`DEC-018` amends `DEC-014`, `DEC-015` and `DEC-016`. The `DEC-016` per-layer real-or-blocked law remains valid per Case; `DEC-018` adds the cross-case architecture-coverage requirement.

---

# DOCUMENT STATUS

**OWNER-APPROVED / LOCKED**

Locked by Owner GO on 2026-10-02, recorded as `DEC-018`.

This document is NOT:

- Git authorization;
- implementation authorization;
- permission to create new runtime enums;
- permission to choose candidate fields;
- permission to implement Screen 03;
- permission to decide OD-2.

Final intended P4 model:

READINESS
→ neutral PRIMARY

VERTICAL SLICE
→ execute PRIMARY

IF PRIMARY covers all P4-owned seams
→ no AUXILIARY

ELSE

READINESS
→ real AUXILIARY COVERAGE selection

VERTICAL SLICE
→ execute required coverage

P4 PASS
= neutral decision behaviour proven
+ required P4-owned seams exercised on real data
+ later-phase blockers represented honestly.
