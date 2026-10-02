# FIELDFACTOR · P4 REAL CASE & DATA READINESS PROTOCOL V1

**Revision:** R3
**Status:** OWNER-APPROVED / LOCKED
**Document class:** PRODUCT / DATA-READINESS PROTOCOL
**Phase:** immediately before and, where required for coverage, during P4 architecture validation
**Scope:** PRIMARY real-case selection + conditional AUXILIARY COVERAGE case selection + input readiness
**Implementation authority:** NOT GRANTED BY THIS DOCUMENT

---

# §0 · PURPOSE / BOUNDARY

## 0.1 Purpose

P4 validates one `ACIDITY → LIMING` vertical architecture using real farm evidence.

The protocol answers:

1. **Which real case is the neutral PRIMARY CASE?**
2. **Are that case's source data and execution inputs fit for purpose?**
3. **After PRIMARY executes, is an AUXILIARY COVERAGE CASE required to exercise P4-owned active Action/rheostat/cost seams?**
4. **If required, which real case may serve that separate coverage role?**

This document owns case selection and case-input readiness.

It does NOT execute the Decision Case.

## 0.2 Two distinct P4 case roles — OD-3 = C+ · recorded as `DEC-018`

P4 has two distinct coverage roles.

### ROLE 1 · PRIMARY CASE

The PRIMARY CASE is mandatory.

It is selected neutrally.

Its purpose is to prove:

> THE SYSTEM RETURNS THE CORRECT DECISION EVEN WHEN THE CORRECT DECISION IS NO ACTION.

PRIMARY selection MUST remain independent of:

- acidity severity;
- apparent liming need;
- Action rate;
- cost;
- expected benefit;
- field importance;
- visual interest.

A PRIMARY result equivalent in meaning to:

`NO ACTION / NOT APPLICABLE`

is a valid and important system result.

The PRIMARY CASE MUST NOT be replaced merely because it does not activate `action.liming`.

### ROLE 2 · AUXILIARY COVERAGE CASE

The AUXILIARY COVERAGE CASE is conditional.

It is selected only when the PRIMARY CASE does not exercise the P4-owned active seams required for architecture coverage.

Its sole purpose is to exercise, where supported:

soil evidence
→ `action.liming`
→ theoretical requirement
→ practical Action rate
→ relevant limit/cap/stop condition
→ product conversion
→ Action Cost result or explicit Action Cost blocker.

The AUXILIARY COVERAGE CASE MUST be:

- real;
- source-backed;
- provenance-valid;
- selected from the real candidate pool.

It is NOT:

- the recommended farm field;
- a replacement for PRIMARY;
- a representative farm case by virtue of selection;
- evidence of prevalence;
- a farm-statistical sample;
- proof that liming is generally required.

### Critical law

**PRIMARY SELECTION NEUTRALITY ≠ COVERAGE TEST CASE SELECTION**

Coverage criteria MUST remain explicit.

They MUST NOT be hidden inside PRIMARY ranking.

## 0.3 Ownership

This protocol owns BOTH:

### PRIMARY selection

including:

- candidate enumeration;
- neutral selection rule;
- candidate rejection;
- provenance validation;
- spatial-support classification;
- auditability ranking;
- tie-break;
- PRIMARY selection receipt.

### AUXILIARY COVERAGE selection

including:

- determining eligibility after a coverage need is reported;
- filtering real cases for declared method/runtime coverage;
- selecting among coverage-eligible cases;
- coverage tie-break;
- coverage selection receipt.

The Vertical Slice Contract owns neither selection.

## 0.4 Handoff law

> The Readiness Protocol decides WHICH real case or cases may enter P4.
> The Vertical Slice Contract decides HOW those validated cases execute.

Initial sequence:

Readiness
→ enumerate candidates
→ select neutral PRIMARY
→ validate PRIMARY readiness
→ hand PRIMARY to Vertical Slice.

If PRIMARY itself exercises all required P4-owned seams:

→ no AUXILIARY case.

If PRIMARY honestly ends before required active Action/rheostat/cost seam coverage:

Vertical Slice
→ reports the unexercised P4-owned seams

then Readiness
→ selects a real AUXILIARY COVERAGE CASE under the explicit coverage rule

then Vertical Slice
→ executes that coverage case only for the required seam coverage.

The two case roles MUST NOT be agronomically aggregated.

## 0.5 What this protocol does not govern

This protocol does NOT define:

- the complete P4 vertical architecture;
- canonical Claim-chain execution;
- Cause promotion rules;
- runtime Decision Case semantics;
- final Action semantics;
- final rheostat semantics;
- expected-response economics;
- P4 final PASS / HOLD / FAIL semantics;
- final ZONAL;
- Screen 03.

Those belong to the P4 Vertical Slice Contract and higher authorities.

---

# §1 · PRIMARY CASE SELECTION PRINCIPLES

## 1.1 Real-case requirement

PRIMARY MUST use real source-backed field data.

The selection process MUST NOT substitute:

- synthetic soil values;
- fabricated pH;
- invented CEC;
- invented sample dates;
- invented zones;
- fake geometry;
- arbitrary prices;
- invented method parameters.

Synthetic/data-free fixtures MAY be used later for negative guards that cannot be exercised by current real farm data.

They MUST NOT satisfy the real PRIMARY requirement.

## 1.2 Neutral purpose

PRIMARY is selected to:

> TEST DECISION CORRECTNESS, NOT FORCE A LIMING ACTION.

The PRIMARY CASE MUST NOT be selected because:

- pH is low or extreme;
- buffer pH exists;
- a lime recommendation is likely;
- theoretical requirement is non-zero;
- cost can be calculated;
- the case is visually interesting;
- it covers more active method branches.

Those may matter for AUXILIARY COVERAGE eligibility, but not PRIMARY ranking.

## 1.3 PRIMARY preferred characteristics

A strong PRIMARY candidate SHOULD have:

- valid source provenance;
- authoritative field association;
- known source support;
- real acidity evidence;
- usable temporal provenance;
- enough lineage to audit transformations;
- all hard-entry requirements.

Conditional/optional completeness MAY improve execution readiness.

It MUST NOT become a covert agronomic selection proxy.

## 1.4 Proxy-neutrality law

A seemingly technical completeness variable MUST NOT be used for PRIMARY ranking when the source/laboratory workflow makes that variable structurally dependent on the target agronomic state.

### Current known example

In the current dataset, buffer-pH presence is not neutral because the laboratory performed it preferentially on acidic samples.

Therefore:

**BUFFER-pH PRESENCE MUST NOT BE USED TO RANK PRIMARY CASES.**

### General law

**TECHNICAL-LOOKING PROXY ≠ NEUTRAL SELECTION CRITERION**

If a ranking feature is structurally triggered by acidity or another studied condition, it is prohibited from PRIMARY ranking.

---

# §2 · AUXILIARY COVERAGE CASE PRINCIPLES

## 2.1 When coverage selection runs

Coverage selection MUST NOT run merely because PRIMARY looks uninteresting.

It runs only after it is established that PRIMARY does not exercise one or more P4-owned active seams required for architecture validation.

Typical trigger:

PRIMARY honestly returns:

- no liming Action;
- not applicable;
- or otherwise ends before active Action/rheostat/cost coverage.

This does NOT invalidate PRIMARY.

## 2.2 Coverage eligibility

### Law

A real candidate is eligible as AUXILIARY COVERAGE **ONLY IF** it can exercise **EVERY** required P4-owned active seam that PRIMARY left unexercised.

**PARTIAL COVERAGE DOES NOT CONFER ELIGIBILITY.**

### Formal invariant

```
seams_exercised(PRIMARY)
∪
seams_exercised(AUXILIARY)
⊇
required_P4_owned_active_seams
```

### Illustrative full set

Where PRIMARY exercised none of them, the required set comprises:

1. `action.liming` on at least one supported spatial unit;
2. non-zero theoretical liming requirement;
3. practical-rate calculation;
4. at least one real rheostat/constraint path;
5. product conversion where applicable;
6. Action Cost seam.

This list is **illustrative of the required set when PRIMARY exercised none of it**.

It MUST NOT be treated as a separate normative checklist, and it MUST NOT be read as a weaker alternative to the complement rule above.

Where PRIMARY already exercised a subset, the required set for AUXILIARY is exactly the remainder — no less.

### No full-complement candidate

If no real candidate can exercise all remaining required seams:

Readiness MUST return the distinct contract meaning

> NO VALID AUXILIARY COVERAGE CASE FOUND

as governed by §18.3, and MUST NOT select a partially covering case.

This is a contract meaning. It does NOT create a new runtime enum.

## 2.3 Coverage optimization

For AUXILIARY selection only, preference MAY be given to a real case that exercises more distinct already-authorized method/runtime branches.

This is TEST COVERAGE.

It is not agronomic ranking.

Among cases with equivalent required coverage, the same privacy-safe non-agronomic tie-break MUST be used.

## 2.4 Coverage limitations

AUXILIARY COVERAGE MUST NOT be interpreted as:

- farm recommendation priority;
- evidence that its condition is representative;
- prevalence evidence;
- an instruction to treat that field;
- replacement of the PRIMARY conclusion.

The PRIMARY agronomic result remains unchanged.

---

# §3 · SPATIAL SUPPORT CLASSIFICATION

## 3.1 Requirement

Every candidate with soil evidence MUST have soil spatial support classified from provenance.

Conceptual classes:

- `NONE`;
- `FIELD_COMPOSITE`;
- `ZONE_SAMPLED`;
- `GRID_OR_POINT_SAMPLED`.

These are contract meanings.

They MUST map to existing repository vocabulary where available.

## 3.2 Sample count does not determine support

### Law

**ZONE COUNT DOES NOT DETERMINE SUPPORT**

Support comes from:

- explicit field support;
- explicit zone identity/polygon association;
- explicit point coordinates;
- sampling protocol;
- valid lineage.

## 3.3 Explicit-zone precedence

If a soil observation is explicitly associated with a real zone identity or zone polygon:

> soil spatial support = `ZONE_SAMPLED`

regardless of zone count.

Therefore:

**ONE ZONE ≠ FIELD_COMPOSITE**

A field with one real zone remains `ZONE_SAMPLED` when the source observation is explicitly zone-associated.

## 3.4 FIELD_COMPOSITE

`FIELD_COMPOSITE` requires:

- field-level composite intent/support;
- AND absence of explicit zone association.

A composite laboratory result may originate from many physical cores.

That does not create multiple observations.

### Laws

**FIELD_COMPOSITE ≠ WITHIN-FIELD UNIFORMITY**

**FIELD_COMPOSITE ≠ SYNTHETIC ZONE**

## 3.5 ZONE_SAMPLED

Use when measurements are explicitly attached to real zone identities/polygons.

Zone support must be retained.

A zone aggregate MUST NOT silently become direct field measurement.

## 3.6 GRID_OR_POINT_SAMPLED

Use when distinct observations have real distinct coordinates.

Point observations do NOT automatically create:

- continuous surfaces;
- zones;
- whole-field values.

### Law

**SPATIAL OBSERVATION ≠ INTERPOLATED SURFACE**

**INTERPOLATED SURFACE = MODELLED / DERIVED**

## 3.7 NONE

`NONE` means no valid soil measurement support.

### Law

**NO SOIL EVIDENCE ≠ NO SOIL PROBLEM**

A `NONE` case cannot serve as PRIMARY acidity/liming P4.

---

# §4 · CURRENT FARM COVERAGE NOTE

This subsection records a current feasibility finding.

It is NOT universal product law.

Current reviewed farm data show:

- real soil evidence is zone-keyed;
- `ZONE_SAMPLED` is the real reachable soil-support mode;
- no true coordinate/grid soil observations were established;
- no true `FIELD_COMPOSITE` example was established.

Therefore current real P4 execution can validate real `ZONE_SAMPLED` behaviour.

`FIELD_COMPOSITE` and `GRID_OR_POINT_SAMPLED` remain valid product contract modes.

Their guards may require synthetic/data-free fixtures until suitable real cases exist.

### Law

**REAL DATA COVERAGE OF A BRANCH ≠ VALIDITY OF THE PRODUCT LAW**

The implementation MUST NOT claim those branches were validated on real farm data when they were not.

---

# §5 · DATA READINESS CLASSES

## 5.1 HARD ENTRY INPUT

Required to start the relevant real P4 case honestly.

Absence prevents that case from entering the required role.

## 5.2 CONDITIONAL INPUT

Required only for:

- a specific method branch;
- a specific Action branch;
- a specific spatial branch;
- a specific cost component.

Absence blocks that branch.

It does not automatically invalidate the whole case.

## 5.3 OPTIONAL / ENRICHMENT

Improves context or confidence.

Absence does not block the core chain.

## 5.4 Completeness versus readiness

### Data completeness

How many potentially useful values exist?

### P4 readiness

Can this real case execute the intended chain honestly?

A case may be incomplete but ready.

A data-rich case may still be invalid because provenance is wrong.

---

# §6 · DATA READINESS MATRIX

The matrix is conceptual.

Existing repository vocabulary controls machine representation.

| INPUT | WHY NEEDED | CLASS | EXPECTED GRAIN | VALID AUTHORITY | MISSING/INVALID EFFECT |
|---|---|---|---|---|---|
| Field identity | Real case identity | HARD ENTRY | FIELD | Authoritative registry | Case not ready |
| Soil-to-field association | Prove record belongs to case | HARD ENTRY | SOURCE→FIELD/ZONE | Raw observation + authoritative field association | Case not ready |
| Raw soil observation | Evidence source | HARD ENTRY | SAMPLE/ZONE | Authoritative raw soil source | Case not ready |
| Soil spatial support | Prevent grain laundering | HARD ENTRY | FIELD/ZONE/POINT | Source provenance | Case not ready |
| Valid acidity measurement | Start acidity chain | HARD ENTRY | supported observation | Authoritative lab/source | Case not ready |
| Analytical pH identity | Know which pH measurement is used | HARD ENTRY where applicable | observation | Source schema/metadata | Interpretation blocked/not ready |
| Sample date / temporal state | Evidence provenance | CONDITIONAL / high priority | observation/source | Raw source | Dependent branch blocked if authority requires it |
| Field geometry | Field spatial operations | CONDITIONAL | FIELD | Authorized geometry | Dependent branch blocked |
| Zone geometry | Zone support/area | CONDITIONAL for zone path | ZONE | Authorized zone polygon | Zone/cost branch blocked |
| `pH_KCl` | Distinct analytical measurement | CONDITIONAL by method | observation | Source column | Relevant branch |
| `pH_H2O` | Distinct analytical measurement | CONDITIONAL by method | observation | Source column | Relevant branch |
| `pH_буф` / buffer pH | Distinct analytical measurement | CONDITIONAL by method | observation | Source column | Relevant branch |
| CEC | Method/context input | CONDITIONAL | supported grain | Valid source | Relevant branch blocked |
| Exchangeable acidity/H | Method input where used | CONDITIONAL | supported grain | Valid source | Relevant branch blocked |
| Ca-related values | Method/context where used | CONDITIONAL | supported grain | Valid source | Relevant branch blocked |
| Texture/granulometry | Modifier where used | CONDITIONAL | supported grain | Valid source/model with provenance | Relevant branch blocked |
| Crop/context | Crop-dependent interpretation | CONDITIONAL | FIELD×CROP/context | Authoritative planning/history | Relevant branch blocked |
| Material identity | Practical Action | CONDITIONAL | PRODUCT/ACTION | Authorized product identity | Rate/cost branch blocked |
| Product passport | Product chemistry authority | CONDITIONAL | PRODUCT | Canon product passport | Conversion blocked |
| CCE/composition | Product conversion | CONDITIONAL | PRODUCT | Canon product passport | Conversion blocked |
| Practical Action rate | Material quantity | CONDITIONAL | ACTION/ZONE/FIELD | Authorized method output | Cost component blocked |
| Supported treated area | Material quantity | CONDITIONAL | ACTION spatial grain | Authorized spatial area | Cost component blocked |
| Material price | Material cost | CONDITIONAL | PRICE/PRODUCT | Valid price source | Material cost blocked |
| Price date/source | Price provenance | CONDITIONAL | PRICE | Valid price source | Material cost blocked |
| Application/operation cost | Full operational cost component | CONDITIONAL | ACTION/COST | Valid action-specific source | Component blocked |
| Implementation cost | Additional implementation component | CONDITIONAL | ACTION/COST | Valid source | Component blocked |
| Units/currency | Valid cost arithmetic | CONDITIONAL | COST/PRICE | Valid source/method | Component blocked |
| Cost provenance | Trust cost result | CONDITIONAL | COST | Valid lineage | Component blocked |
| Additional soil context | Enrichment | OPTIONAL | relevant grain | Valid source | No core block |

---

# §7 · pH ANALYTICAL IDENTITY

## 7.1 Required law

P4 MUST know WHICH pH analytical measurement is being used.

A separate `pH_method` metadata field is NOT required when authoritative source schema itself encodes analytical identity through distinct non-interchangeable columns.

### Law

**COLUMN IDENTITY MAY SATISFY ANALYTICAL METHOD IDENTITY**

when source/repository authority establishes that mapping.

For the current reviewed source schema, distinct source columns include:

- `pH_KCl`;
- `pH_H2O`;
- `pH_буф`.

## 7.2 Non-interchangeability

### Law

**pH_KCl ≠ pH_H2O ≠ BUFFER pH**

They MUST NOT be silently substituted or collapsed.

---

# §8 · SOURCE AUTHORITY / PROVENANCE GATE

## 8.1 Current P4 source-precedence law

For current P4 readiness:

PRIMARY candidate enumeration MUST begin from:

> authoritative raw soil observations
> + authoritative field-registry association

NOT from an unresolved derived field aggregate.

Derived aggregates MAY be consumed only when their lineage to valid source observations is established.

## 8.2 Current feasibility finding

The feasibility review found, in the current farm dataset:

- 63 raw zone-soil observations across 22 fields;
- 22 registry fields marked with soil analysis;
- 24 records in a derived field layer;
- two derived records without established raw backing.

The exact private paths are current implementation evidence, not permanent product architecture.

## 8.3 Derived record without raw backing

Add rejection category:

**DERIVED RECORD WITHOUT RAW BACKING**

Such a record MUST NOT qualify as a real P4 candidate.

The unexplained extra derived records are an evidence/data cleanup gap.

They do not block P4 when authoritative raw observations and valid field association are used instead.

## 8.4 Derived field provenance gap

Current review also found that the derived FIELD representation drops sample date.

Therefore that derived layer MUST NOT serve as P4 readiness source of truth.

P4 must preserve temporal provenance from raw supported observations through any valid grain transition.

## 8.5 General provenance laws

**MODEL ≠ MEASUREMENT**

**DERIVED ≠ RAW**

**DECLARED ≠ DIRECT MEASUREMENT**

**UNKNOWN ≠ ZERO**

Every used input MUST retain enough lineage to identify:

- source;
- origin type;
- date/temporal state;
- grain/support;
- transformations;
- method provenance where modelled.

---

# §9 · PRIMARY CASE-SELECTION ALGORITHM

## Step 1 — Enumerate

Enumerate real candidates from authoritative raw soil observations + authoritative field association.

Do NOT begin from unresolved derived aggregates.

## Step 2 — Reject invalid lineage

Reject:

- unresolved field association;
- invalid/corrupt source;
- derived record without raw backing;
- irreconcilable units;
- unsupported transformation;
- provenance conflict.

## Step 3 — Classify support

Determine:

- FIELD_COMPOSITE;
- ZONE_SAMPLED;
- GRID_OR_POINT_SAMPLED;
- NONE

from provenance.

Explicit zone identity has precedence regardless of zone count.

## Step 4 — Establish analytical identity

Confirm which real acidity measurement is used.

Column identity MAY satisfy method identity.

## Step 5 — Evaluate hard-entry readiness

Retain cases capable of starting the core chain honestly.

## Step 6 — Record conditional gaps

Record branch-specific missing inputs without automatically rejecting the candidate.

## Step 7 — Exclude non-neutral ranking features

Do NOT rank using:

- pH severity;
- liming need;
- Action rate;
- expected cost/benefit;
- buffer-pH presence in the current dataset;
- any other agronomic proxy disguised as completeness.

## Step 8 — Rank by neutral auditability

PRIMARY ranking MAY use genuinely neutral differences in:

- source traceability;
- provenance integrity;
- support clarity;
- transformation auditability.

A criterion shown to be structurally linked to acidity MUST be removed.

## Step 9 — Tie-break

When neutral auditability/provenance criteria tie, use the existing governance-defined:

> masked field number ascending

as the privacy-safe stable tie-break.

Masked number is based on the repository-governed stable field ordering.

Private field identity MUST NOT be exposed in a public receipt.

## Step 10 — Select PRIMARY

The first valid case under this declared neutral process becomes PRIMARY.

No manual replacement is permitted because its agronomic result is inconvenient.

---

# §10 · AUXILIARY COVERAGE CASE-SELECTION ALGORITHM

This algorithm runs only when Vertical Slice execution reports that PRIMARY did not exercise required P4-owned active seams.

## Step 1 — Name the uncovered seams

The Vertical Slice MUST explicitly identify what remains unexercised.

## Step 2 — Enumerate real eligible candidates

Use the same authoritative source/provenance gate as PRIMARY selection.

Synthetic candidates are prohibited.

## Step 3 — Apply coverage eligibility

Filter for cases that **MUST** exercise **ALL** remaining required P4-owned active seams named in Step 1.

A candidate exercising only some of them is NOT eligible (§2.2).

For reference, where PRIMARY exercised none of them, the required set comprises:

- real `action.liming`;
- non-zero theoretical requirement;
- practical rate;
- real constraint/rheostat path;
- product conversion where applicable;
- Action Cost seam.

The list above is **illustrative of the required set, not a weaker alternative to the complement rule** of §2.2.

## Step 4 — Prefer broader authorized branch coverage

Where useful, preference MAY be given to candidates exercising more of the already-authorized required method branches.

This preference MUST be documented as TEST COVERAGE.

## Step 5 — Coverage tie-break

Among candidates with equivalent required coverage, use:

> masked field number ascending.

## Step 6 — Select AUXILIARY COVERAGE

Record the case as:

`AUXILIARY_COVERAGE`

or existing authorized equivalent.

Do NOT hard-code a specific masked field in this contract.

Current observations about a candidate that appears suitable are not Owner selection.

---

# §11 · CASE READINESS STATES

Labels below are contract meanings only.

They MUST map to existing `DataState`, `MissingReason`, lifecycle/status or other authorized repository vocabulary where possible.

## 11.1 READY_FOR_P4

Hard-entry evidence and provenance are valid.

## 11.2 READY_WITH_BLOCKERS

The role can execute honestly, but named downstream inputs are missing/invalid.

## 11.3 NOT_READY

A hard-entry requirement for that role is absent.

## 11.4 INVALID_SOURCE

Data exist but cannot be trusted because source/provenance is invalid.

### Law

**CONTRACT MEANING ≠ AUTOMATIC NEW ENUM**

---

# §12 · ACTION COST READINESS

## 12.1 Component-scoped readiness

P4 Action Cost readiness MUST be assessed by component.

A cost input may be conceptually:

- available;
- missing;
- invalid for this Action;
- unknown provenance;
- not required for the declared component scope.

These meanings MUST map to existing repository vocabulary where possible.

## 12.2 Current feasibility finding

Current reviewed data provide:

- real material price;
- real canonical product passport/CCE;
- a path to real Action rate;
- real zone area.

Current reviewed data do NOT establish:

- valid lime-spreading operation cost;
- authoritative implementation-cost source;
- an authoritative Full Total Action Cost component contract.

A fertiliser-spreading price is not valid authority for lime-spreading cost.

### Law

**PRESENT BUT SEMANTICALLY WRONG INPUT ≠ VALID INPUT**

## 12.3 Current reachable cost scope

Current P4 may support a real:

> MATERIAL COST COMPONENT

based on:

valid Action rate
× supported treated area
× valid material price

with provenance.

Other components may remain explicitly blocked/invalid/missing.

## 12.4 Full-total gate

P4 MUST NOT claim:

> FULL TOTAL ACTION COST

until:

1. a cost-semantics authority defines the mandatory component set; and
2. those required inputs are available or otherwise handled under that authority.

### Law

**COMPONENT COST ≠ FULL TOTAL COST**

## 12.5 Cost blocker contents

A cost blocker MUST identify conceptually:

- blocker reason;
- required input;
- affected component;
- grain/context;
- evidence/provenance state;
- future owner phase where applicable.

## 12.6 Prohibitions

**MISSING COST INPUT ≠ ZERO**

Do NOT:

- infer missing area without authority;
- infer missing rate without authority;
- treat missing application cost as zero;
- substitute fertiliser spreading for lime spreading;
- silently omit a missing component while declaring FULL TOTAL.

---

# §13 · COST / PRODUCT SOURCE AUTHORITY

Different sources may own different facts.

For P4:

### PRICE SOURCE owns

- material price;
- price date;
- price-source provenance.

### CANON PRODUCT PASSPORT owns

- product composition;
- CCE;
- other authoritative product chemistry used by the method.

If a price reference contains chemistry that conflicts with the canonical product passport:

> price-source chemistry MUST NOT overwrite passport chemistry.

### Law

**PRICE AUTHORITY ≠ PRODUCT-CHEMISTRY AUTHORITY**

---

# §14 · AREA AUTHORITY

Accounting field area and geometry-derived/zone area MAY differ.

They MUST NOT be silently treated as interchangeable.

## 14.1 Zone-grain result

For a zone-grain material/cost result:

use:

- supported zone polygon area;
- or another explicitly authorized spatial area source.

## 14.2 Field-level result

For field-level economics or Action quantity:

the selected area source MUST be declared.

### Law

**AREA VALUE MUST CARRY SOURCE / GRAIN / PURPOSE**

No silent mixing of:

- accounting area;
- field contour area;
- zone polygon area.

---

# §15 · PARAMETER READINESS

## 15.1 Data versus parameter

P4 MUST distinguish:

### DATA INPUT

measurement/source fact.

### METHOD PARAMETER

rule/value used to interpret or calculate.

## 15.2 Current feasibility finding

Current liming logic is usable for P4, but review found:

- farm-scoped limits can be used honestly for this farm;
- registration/versioning is incomplete;
- some universal-looking values are not formally registered;
- some farm-derived values exist in generic implementation code.

## 15.3 P4 requirement

For every used parameter, preserve:

- true scope;
- true authority;
- true current status;
- provenance.

Do NOT:

- invent approval;
- promote farm-scoped value to universal default;
- claim stronger registration than actually exists.

Versioned registration/extraction MAY be required during implementation engineering.

This contract does not dictate final storage/file architecture.

## 15.4 OD-2

OD-2 remains deferred to P8.

This revision does NOT decide universal liming defaults.

---

# §16 · CASE-SELECTION RECEIPT

P4 readiness MUST support distinct case-role receipts.

## 16.1 PRIMARY receipt

Record:

- safe case reference;
- role = PRIMARY;
- candidate count;
- rejected-candidate reason categories;
- authoritative source/provenance summary;
- spatial-support class;
- hard inputs;
- conditional gaps;
- cost readiness;
- parameter readiness;
- neutral ranking criteria used;
- masked-number tie-break where needed;
- statement that agronomic outcome was NOT used;
- readiness result.

## 16.2 AUXILIARY COVERAGE receipt

Record:

- coverage required? YES / NO;
- reason coverage is required;
- exact P4-owned seams not exercised by PRIMARY;
- coverage eligibility rule;
- safe case reference when selected;
- source/provenance summary;
- exact seams intended to be exercised;
- tie-break if multiple cases were eligible;
- explicit statement:

> THIS IS A TEST-COVERAGE CASE, NOT THE FARM RECOMMENDATION CASE.

## 16.3 Privacy

Public/committed receipts MUST use the governance-approved masked reference.

Private identity MUST remain protected under existing repository rules.

---

# §17 · NEGATIVE CONTROLS

## NC-01 · Extreme-pH cherry-pick

PRIMARY selected because pH is extreme.

**FAIL.**

## NC-02 · Recommendation cherry-pick

PRIMARY selected because liming is expected.

**FAIL.**

## NC-03 · Missing soil = no problem

**FAIL.**

## NC-04 · Composite becomes zone

**FAIL.**

## NC-05 · Zone count defines support

One explicit zone misclassified as FIELD_COMPOSITE because count = 1.

**FAIL.**

## NC-06 · Automatic interpolation

Point samples automatically become continuous surface.

**FAIL.**

## NC-07 · Missing cost input = zero

**FAIL.**

## NC-08 · Missing CEC arbitrary default

**FAIL**, unless existing authority explicitly defines that parameter for the exact role.

## NC-09 · Farm override becomes universal

**FAIL.**

## NC-10 · Model becomes measurement

**FAIL.**

## NC-11 · Provenance ignored

**FAIL.**

## NC-12 · Outcome-based PRIMARY tie-break

PRIMARY tie broken using agronomic outcome, area, rate, cost or benefit.

**FAIL.**

## NC-13 · AGRONOMIC PROXY IN “DATA COMPLETENESS”

A candidate MUST NOT rank higher in PRIMARY because a technical-looking feature is structurally triggered by the agronomic state being studied.

Current example:

buffer-pH presence MUST NOT rank PRIMARY because current laboratory workflow preferentially generated it on acidic samples.

### Law

**TECHNICAL-LOOKING PROXY ≠ NEUTRAL SELECTION CRITERION**

The same feature MAY be used for AUXILIARY COVERAGE eligibility when openly required to exercise that method branch.

## NC-14 · Derived record without raw backing

An unresolved derived field record is used as a real candidate source.

**FAIL.**

## NC-15 · Wrong operation-cost substitution

A fertiliser-spreading price is used as lime-spreading cost.

**FAIL.**

## NC-16 · Price chemistry overwrites passport chemistry

**FAIL.**

## NC-17 · Area laundering

Accounting area and spatial area are mixed without source/grain/purpose declaration.

**FAIL.**

---

# §18 · PROTOCOL RESULTS / HANDOFF

## 18.1 PRIMARY stage

The initial protocol run produces conceptually:

- P4 CASE READY;
- P4 CASE READY WITH NAMED BLOCKERS;
- NO SUITABLE CASE FOUND;
- SOURCE/PROVENANCE CONFLICT.

These are contract meanings, not automatic enums.

## 18.2 Coverage requirement after PRIMARY execution

If PRIMARY exercises all P4-owned seams:

> AUXILIARY COVERAGE REQUIRED = NO

If PRIMARY honestly does not activate required active Action/rheostat/cost seams:

> AUXILIARY COVERAGE REQUIRED = YES

This is not a failure of PRIMARY.

## 18.3 Coverage-stage failure

If coverage is required but no real case satisfies the declared eligibility criteria:

the Readiness Protocol MUST report that no valid AUXILIARY COVERAGE case was found.

It MUST NOT:

- fabricate one;
- relax provenance;
- silently convert a non-action case into an action case.

Final P4 PASS is then governed by the Vertical Slice exit law.

---

# §19 · RELATIONSHIP TO VERTICAL SLICE

The final model is:

READINESS
→ enumerate real candidates
→ select neutral PRIMARY

VERTICAL SLICE
→ execute PRIMARY

IF PRIMARY covers all P4-owned seams:

→ no AUXILIARY selection.

IF PRIMARY does not cover required active seams:

READINESS
→ select real AUXILIARY COVERAGE

VERTICAL SLICE
→ execute that case for seam coverage only.

The Vertical Slice MUST NOT own:

- PRIMARY ranking;
- PRIMARY neutrality;
- PRIMARY rejection;
- AUXILIARY candidate selection.

Results from PRIMARY and AUXILIARY may be combined only for:

> P4 ARCHITECTURE VALIDATION

not farm agronomic aggregation.

---

# §20 · CODECODE REVIEW REQUIREMENTS

CodeCode MUST verify implementation feasibility for:

1. authoritative raw-observation + field-registry candidate enumeration;
2. rejection of derived records without raw backing;
3. explicit-zone precedence regardless of zone count;
4. analytical identity from source-column identity;
5. masked-number ascending PRIMARY tie-break;
6. NC-13 proxy detection;
7. post-PRIMARY invocation of coverage selection;
8. coverage eligibility without hard-coded field identity;
9. role-separated receipts;
10. current `ZONE_SAMPLED` real-data limitation;
11. material-component cost readiness;
12. Full Total prohibition in absence of cost-semantics authority;
13. product-passport versus price-source authority separation;
14. area source/grain/purpose tracking;
15. honest farm-scoped parameter provenance;
16. existing repository vocabulary mapping for all conceptual readiness/blocker states.

CodeCode MUST challenge contradictions rather than merely confirm the draft.

---

# §21 · OWNER DECISION LOG REFERENCE

The Owner decision behind this protocol is recorded, append-only, as:

> **`DEC-018` · P4 PRIMARY + conditional AUXILIARY COVERAGE**

in `docs/product/FIELDFACTOR_OWNER_DECISION_LOG.md`.

`DEC-018` records:

> P4 keeps a neutrally selected PRIMARY CASE.
> If PRIMARY does not activate required active liming/rheostat/cost seams, P4 adds a separately labelled real AUXILIARY COVERAGE CASE selected explicitly for method/runtime coverage, and that case must exercise every required seam PRIMARY left unexercised.
> The auxiliary case does not alter the PRIMARY agronomic conclusion and is not a farm recommendation case.

`DEC-018` amends `DEC-014`, `DEC-015` and `DEC-016`.

---

# DOCUMENT STATUS

**OWNER-APPROVED / LOCKED**

Locked by Owner GO on 2026-10-02, recorded as `DEC-018`.

This document is NOT:

- Git authorization;
- runtime implementation authorization;
- authority to create new machine enums;
- authority to hard-code a coverage field;
- authority to repair source data;
- authority to decide OD-2.

It owns:

> PRIMARY CASE SELECTION
> + AUXILIARY COVERAGE CASE SELECTION WHEN REQUIRED
> + INPUT READINESS.

It does not execute P4.
