<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: f2be56e2b7dc47c28f69eec7b82905990192d503d98ff52bb3e47d82d359bc43. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# FIELD FACTOR v1 — GATE A + GATE B FULL CALCULATION AUDIT (FULL_RERUN)

**Auditor:** Claude (claude.ai) · **Date:** 2026-08-26 · **Mode:** adversarial, mechanical-verification-first
**Package:** `FIELD_FACTOR_V1_CALC_AUDIT_CLAUDE_AI_2026-08-26.zip` — SHA-256 manifest verified **38/38 OK** before any content was read.
**Authority hierarchy applied (per Package Manifest):** Owner Decision Record → Final Resolution Sweep → Signal Contracts → Registries (Method/Parameter · Mechanism · Shared-Lineage · Lifecycle) → Golden Cases → ГОСПОДАРСТВО-ПІЛОТ v0.2 substrate. Legacy folder read as historical only.
**Independent recomputation harness:** Python, executed against the raw v0.2 JSON/CSV; every ✔ in this report denotes a value reproduced by that harness, not read from the report.

**Contents:** P1 Executive verdict · P2 16-signal master matrix · P3 Full per-signal specifications (§10.1–10.14 ×16) · P4 Consolidated parameter ledger · P5 Defect & gap log · P6 Gate A closures · P7 REAL/MODEL_TEST planes · P8 Seam audit · P9 90-mechanism matrix · P10 Gate B closures · P11 Ownership map · P12 Trap register · P13 Owner Decision Register · P14 Final synthesis.

---
# PART 1 — EXECUTIVE VERDICT

## Gate A (persistent mathematics of 16 signals)

**PASS_WITH_CONDITIONS.**

The accepted persistent mathematics of Field Factor v1 is agronomically sound, internally consistent, anti-fabrication by construction, and — after the enumerated production closures — executable without an engineer inventing a single agronomic number. Independent mechanical recomputation on the REAL 21-field ГОСПОДАРСТВО-ПІЛОТ substrate reproduces every load-bearing computed value that the package claims (168/168 annual yield indices, 21/21 field medians, peer medians, crop-specific medians and CVs, Tukey hinges and both anchors, midranks including the six-way tie, observed extremes, p10/p90, MEM_A counts/shares/return-interval gaps/repeats, MEM_C HRAC-2 season counts 21/21, 18 broomrape reroutes, 114 predecessor conflicts, 21/21 fraction-sum closure), and every mandated abstention holds (UNKNOWN survives 21/21 on the soil-bound CORE_C family, carryover HOLD 21/21, MEM_E UNRESOLVED_CONFOUNDED 21/21, PTF NOT_RUN pending coefficient authorization, DRY_YEAR_DELTA unresolved).

**The conditions (blocking before implementation regression is rerun):**
1. **D-1 / GA-C12** — MEM_D five-group assignment of one field (поле-пілот №17) in the accepted ГОСПОДАРСТВО-ПІЛОТ v0.2 artifact contradicts the accepted parameter formula `p=(midrank−0.5)/N` (artifact behavior matches `(midrank−1)/N`). Registry is canonical; the artifact row must be corrected (поле-пілот №17 → LOWER_MIDDLE_GROUP) or the parameter version-bumped by explicit Owner decision. Severity M (display-only ordinal; no force, no score).
2. **D-2 / GA-C12** — bootstrap interval width: parameter says two-sided 90 % percentile; artifact computes and labels 95 % throughout. Align artifact to 90 % (recommended — separation-span bands are calibrated to p95−p05) or version-bump. Severity M.
3. **Production closures with zero agronomic invention** — GA-C01 (full 12-class USDA triangle decision table, derivable from the USDA source the contract names), GA-C02 (deterministic 12-class→BD-anchor-row mapping resolving the "loams in two rows" ambiguity inherited from the NRCS source), GA-C04 (bind the exact Saxton–Rawls 2006 equation set the registry demands), GA-C12/C13 (operators and quantile estimator pins). Each is supplied in Part 6 with citation, alternatives, and required Owner sign-off.

Everything else flagged UNKNOWN/UNRESOLVED in the Method/Parameter Registry (150 method-level binding debts) is a **lawful hold with correct missing-behavior**, not a defect: in every audited case the absence routes to UNKNOWN/HOLD/descriptor-only rather than to an invented default, and the Unresolved Load-Bearing Parameter Register enumerates each stop with its runtime consequence.

## Gate B (90 contextual mechanisms)

**PASS_WITH_CONDITIONS.**

All 90 mechanism records verify against their parent Signal Contracts: no phantom identifiers, no orphan mechanisms, complete 16-signal coverage (census 4/5/6/5/5/5/6/7/7/6/5/6/8/5/4/6 = 90), every record carries the mandatory ordinal output contract (`INACTIVE/UNKNOWN` or one 7-level Force; `BLOCK` only via explicit gate contract), a falsifier/weakener, and a lineage disposition in the Shared-Lineage 90-row coverage matrix. The registry is deliberately a **boundary contract, not a force-cell cookbook**: 45/90 mappings are `UNRESOLVED_OR_MECHANISM_SPECIFIC`, 23/90 `NOT_A_STANDALONE_FORCE_TABLE`, 8/90 `NO_UNIVERSAL_FORCE`, and only 13/90 carry partial/explicit priors — which is the *correct* v1 posture (`DO_NOT_INVENT_FORCE_CELLS` is binding for CANONICAL_PRODUCTION; MTF-* test scaffolds exist only under the Owner MODEL_TEST decision). Conditions: (a) the six explicit-prior families (BD 7-band, penetration anchors, crusting ladder, pH acid/alkaline priors, ESP prior, Zn/P/K priors, evidence-force-ceiling rules) are production-closable now and are specified to executable precision in Part 10; (b) every UNRESOLVED mechanism has a verified lawful-UNKNOWN path plus a minimal-viable closure recipe (Part 10), none of which requires inventing agronomy — each is either a lookup-binding task, a calibration-lifecycle task, or an explicit Owner decision; (c) three registry-level consistency pins (Part 10: penetration 0.8–2.0 default band, boundary operators for pH/ESP band edges at full precision, one shared 5-group percentile convention) need Owner sign-off before any mechanism cell is coded.

## One-paragraph state of the mathematics

Field Factor v1's mathematics is a two-layer machine whose persistent layer stores only facts, method-scoped descriptors, typed uncertainty and explicit voids, and whose contextual layer is an ordinal, non-summable, lineage-guarded rheostat that refuses to run where its bindings are absent. On real data the machine demonstrably prefers silence to invention — 4 of 16 signals emit full computed content, 5 emit honest partial descriptors, and 7 emit structured holds — and the only defects found in this audit live in the display/uncertainty periphery of one signal's artifact, not in any agronomic derivation. The remaining distance to runtime is closure and binding work, fully enumerated, none of it a redesign.
# PART 2 — MASTER VERIFICATION MATRIX (16 signals)

| Signal | Formulas complete? | Params complete? | Units/ops OK? | REAL_ГОСПОДАРСТВО-ПІЛОТ | MODEL_TEST | Missing-data behavior | Lineage clear? | Defects | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 01 CORE_A_TEXTURE | YES (fraction closure, third-fraction, porosity, BD screen, band interpolation) | PARTIAL — USDA table & class→anchor-row mapping not inlined (derivable) | YES; ≤/< explicit in 7-band map; fraction 98–102 inclusive | REAL_PARTIAL (descriptor 21/21; sums 21/21 PASS; BD/deep UNKNOWN) | VALID (SYN_A_01/02; GC-A01–18) | Exact: STRUCTURAL_CONDITION_UNKNOWN; per-layer scoping; conflict states | YES (FFL_SUBSTRATE; S01/S02) | GA-C01/02/03 closures | **PARTIAL→CONFIRMED after GA-C01..03** |
| 02 CORE_B_WATER | YES for direct AWC, guards, groups; PTF formula family only | PARTIAL — SR coefficients = HOLD by design; sep-confidence UNRESOLVED | YES (guard inclusive bounds; ordering ≤ chain) | REAL_PARTIAL (declared+prior; PTF NOT_RUN lawful; no comparable metric) | VALID (SYN_B_01/02; GC-B01–20) | Exact per facet; OUT_OF_DOMAIN→null; PHYSICAL_CONFLICT→reject | YES (S02–S05, S12–S15) | GA-C04/05/06 | **PARTIAL** |
| 03 CORE_C_PH | YES (classes, delta, conflict) | YES for active; contextual UNKNOWNs lawful | YES; band-edge rounding pin GA-C07 | REAL_HOLD lawful (soil binding) | VALID (SYN_C_01/02) | Exact (conflict-open; provisional-carrier rule; no conversion) | YES (S06–S09, S34) | GA-C07 micro | **CONFIRMED** |
| 04 CORE_C_BASE_SAT | YES (BS formula, ESP bands) | Tolerance/interference UNKNOWN lawful | ESP band operators pin GA-C08 | REAL_HOLD lawful | VALID (SYN_C_03) | Exact (NOT_DERIVED; NA_SHARE_SOURCE_REPORTED) | YES (S09–S12) | GA-C08 micro | **CONFIRMED** |
| 05 CORE_C_OM | YES (groups, pair delta, trend floor) | Conversion/sep-conf UNKNOWN lawful; water table explicit | Percentile convention → GA-C06 | REAL_HOLD lawful (contract carries workbook grouping receipt) | VALID (SYN_C_04) | Exact (analyte preserved; no convert; pair≠trend) | YES (S12–S14; distinct mech 24) | GA-C06/C09 | **CONFIRMED** |
| 06 CORE_C_NUTRIENT | YES (all active cutoffs w/ operators) | S/B/micro UNKNOWN lawful; Olsen INACTIVE for ГОСПОДАРСТВО-ПІЛОТ | Zn band gap 0.50/0.51 → GA-C10 | REAL_HOLD lawful + P-Olsen defect named | VALID (SYN_C_05) | Exact (UNKNOWN_BY_METHOD; anti-double-count) | YES (S06–S08, S10, S15, S44) | GA-C10 micro | **CONFIRMED** |
| 07 CORE_C_SOIL_ANALYSIS | YES (deterministic readiness; no numerics) | YES (7 gates; freshness delegated) | n/a | **REAL_FULL** for its role (CONFLICTED readiness, per-analyte HOLD) | VALID (SYN_C_02/06) | Exact (typed HELD reasons; per-consumer readiness) | YES (S16; governance) | none | **CONFIRMED** |
| 08 CORE_D_RELIEF | YES for descriptors; proxy chain partially bound by design | TWI/curvature/depression UNKNOWN lawful; conditioning/routing provisional | Quantile pin GA-C11 | REAL_PARTIAL (declared parsed; DEM HOLD on geometry) | VALID (SYN_D_01) | Exact (HOLD_UNTIL_GEOMETRY; ceilings) | YES (S17/S18, S04/S05) | GA-C11 | **PARTIAL→CONFIRMED after bindings** |
| 09 CORE_E_OPERABILITY | Structure YES; numerics deliberately context-dependent | Recurrence/width/lag/force UNKNOWN lawful | n/a | REAL_HOLD lawful (hints only) | VALID (SYN_E_01/02) | Exact (family separation; cause attribution) | YES (S05, S19, S20) | none | **CONFIRMED (structure)** |
| 10 MEM_A_ROTATION | YES (all formulas exact) | YES | YES | **REAL_FULL — verified 21/21** (Shannon/family facets not yet emitted = GAP-2) | VALID (SYN_A_01) | Exact (censoring; unknown slots; endpoint vs exact) | YES (S21–S23) | GAP-2 emission | **CONFIRMED** |
| 11 MEM_B_DISEASE | YES (denominators, recurrence, coverage) | Summary/coverage UNKNOWN lawful | YES | REAL_PARTIAL (source-native; zero≠negative) | VALID (SYN_B_D_01) | Exact (NO_POSITIVE_RECORD tri-state) | YES (S23/S24, S42) | none | **CONFIRMED** |
| 12 MEM_B_PEST | YES (+trap/stage/threshold interfaces) | Trap-normalization UNKNOWN lawful | YES | REAL_PARTIAL | VALID (SYN_B_P_01) | Exact (TRAP_ZERO_INVALID; attribution gate) | YES (S25/S26, S43) | none | **CONFIRMED** |
| 13 MEM_B_WEED | YES (+roles, seedbank, survival hand-off) | Seedbank/cohort UNKNOWN lawful | YES | REAL_PARTIAL (broomrape verified 21/21) | VALID (SYN_B_W_01) | Exact (zero-emergence≠zero-seedbank) | YES (S27–S31) | none | **CONFIRMED** |
| 14 MEM_C_MOA_LEGACY | YES (3 counts, crosswalk, marker, HOLD asymmetry) | Carryover/cross-res UNKNOWN lawful; crosswalk versioned | YES | **REAL — verified** (336 exposures; HRAC2 21/21; HOLD 21/21) | VALID (SYN_C_01/02/03; FIREWALL_01) | Exact (asymmetric date rule; raw label ≠ verdict) | YES (S30–S34) | none | **CONFIRMED** |
| 15 MEM_D_YIELD | YES (every formula exact; all reproduced) | YES (incl. seed rule, ladders) | YES except boundary op pin | **REAL — verified with D-1, D-2, GAP-1** | VALID (SYN_D_01/02; LINEAGE_01) | Exact (SELF_ONLY_HOLD; UNRESOLVED stress) | YES (S35–S38) | **D-1, D-2, GAP-1 → GA-C12/13** | **DIVERGENT (bounded) → CONFIRMED after GA-C12** |
| 16 MEM_E_RESPONSE | YES (governance-complete causal contract) | Design-specific by rule; MAID/quality UNKNOWN lawful | n/a | REAL_HOLD **by design** 21/21 | VALID (SYN_E_01/02) | Exact (p>0.05 firewall; bundle rule) | YES (S38–S40) | none | **CONFIRMED** |
# PART 3 — 16 DETAILED SIGNAL SPECIFICATIONS

Conventions used in every block below: statuses per §8 of the prompt; `PARAM[...]` rows are consolidated in Part 4; REAL_ГОСПОДАРСТВО-ПІЛОТ / MODEL_TEST classifications follow §6; boundary operators are written exactly as accepted. "Contract" = the accepted `FIELD_FACTOR_V1_SIGNAL_xx_*_2026-08-25.md`.

---

## SIGNAL 01 · `CORE_A_TEXTURE`

### 10.1 Agronomic purpose
Exact question: *which granulometric and physical substrate does this field have, and which mechanical limitations are confirmed, suspected, or unknown in the specifically examined layers and spatial patches.* Represents: particle-size composition; per-layer bulk density; per-layer penetration resistance; observed structure/crusting; root-profile observations; coarse fragments; source/assignment status. Explicitly does NOT represent: good/bad soil, universal root access, rooting depth truth, pan presence without direct evidence, one LIGHT/MEDIUM/HEAVY state, any crop/hybrid/density/tillage recommendation. Time scale: slow/stable (multi-year); spatial grain: per-record scope from `POINT` to `WHOLE_FIELD_DECLARATION`; depth grain: mandatory `depth_from_cm`/`depth_to_cm` per physical record; `0–30 cm` never extrapolates to `0–100 cm` as fact.

### 10.2 Exact raw inputs
| Variable | Meaning | Unit | Method | Req | Origin | Spatial grain | Missing behavior |
|---|---|---|---|---|---|---|---|
| `sand_pct`,`silt_pct`,`clay_pct` | PSD fine-earth fractions | % w/w | lab PSD (method ID required; currently UNKNOWN for ГОСПОДАРСТВО-ПІЛОТ) | required for USDA class | MEASURED/DECLARED/MODELLED | sample scope + depth | `TEXTURE_UNKNOWN` |
| `usda_texture_raw` | source-native class | class label | source scale ID | optional | MEASURED/DECLARED | as source | ignored facet absent |
| `bulk_density` | per-layer BD | g/cm³ | ring core; dry mass/volume; coarse-fragment correction; depth | optional (required for BD facet) | MEASURED | layer × points | `BD_UNKNOWN__<LAYER>` |
| `particle_density` | for porosity | g/cm³ | measured or reference 2.65 | optional | MEASURED/REFERENCE | — | porosity not derived |
| `penetration_profile` | resistance by depth | MPa | instrument/cone + moisture condition + replication | optional | MEASURED | transects | `PENETRATION_UNKNOWN` |
| `moisture_at_penetration` | comparability qualifier | % or class | gravimetric/volumetric/governed class | required with penetrometer | MEASURED/DECLARED | as measurement | `PENETRATION_MEASUREMENT_NOT_COMPARABLE` |
| structure/crusting/root/dense-layer/coarse-fragment observations | direct observations | protocol enums | scout protocol + GPS/photo | optional | SCOUT/MEASURED | documented scope | facet `..._UNKNOWN` |
| `source_status` | authority/assignment | enum | assignment rule | required | DERIVED | field | `PHYSICAL_SOURCE_CONFLICT` |
Freshness: epoch must be "current or still-applicable"; stale → review flag, not silent reuse. Valid ranges: fractions each 0–100; BD physically plausible per method (out-of-range → `BD_METHOD_OR_DOMAIN_REVIEW`).

### 10.3 Validation & preprocessing
1) Fraction closure: `sum = sand+silt+clay`; accept iff `98 ≤ sum ≤ 102` (PARAM[CORE_A-01]); else `PARTICLE_SIZE_CONFLICT`, USDA class not derived. 2) Exactly one missing fraction with two valid: reconstruct `missing = 100 − k1 − k2`, origin=`DERIVED`. 3) No renormalization of passing sums is authorized (fractions are used as given; classifier tolerance handles ≠100). 4) Source-native vs computed class mismatch → `TEXTURE_CLASS_CONFLICT`; no silent preference. 5) BD without depth → `BD_METHOD_OR_DOMAIN_REVIEW`, never a profile state. 6) Penetrometer without moisture context → `PENETRATION_MEASUREMENT_NOT_COMPARABLE`. 7) Sample aggregation across zones is NOT authorized; each record keeps its scope. 8) Duplicate observations: kept as separate evidence records (dedup only via identical evidence_ref). 9) Conflicting same-facet records → facet `..._SOURCE_CONFLICT`; no averaging. 10) ГОСПОДАРСТВО-ПІЛОТ assignment is `SOURCE_ROW_DIRECT__CANONICAL_FIELD_BINDING_UNRESOLVED`: descriptor allowed; conflicted soil-protocol world stays HOLD (see S07).

### 10.4 Calculation / state construction
a) **USDA class**: full deterministic 12-class USDA triangle classifier (`CORE_A_TEXTURE_CLASSIFIER@v1`); the three-way `clay≥40/sand≥60/else` rule is retired as WRONG. The complete decision table with exact `<`,`≤` boundaries is supplied as closure GA-C01 (Part 6) — DERIVABLE_FROM_CANON via the USDA Soil Survey Manual definitions the contract names.
b) **Total porosity**: `total_porosity = 1 − BD / particle_density`; PD=2.65 g/cm³ only as mineral reference; organic/organo-mineral suspicion, OM out of governed domain, source conflict, or contradictory result → `TOTAL_POROSITY_NOT_ESTABLISHED`. Porosity is never called air-filled porosity/root access/infiltration.
c) **BD facet state** (per layer, per USDA texture group anchors I/A/R, PARAM[CORE_A-02]): `BD < I → BD_BELOW_IDEAL_REFERENCE` (low values still may trigger domain review); `I ≤ BD < A → BD_WITHIN_SCREENING_RANGE`; `A ≤ BD ≤ R → BD_MAY_AFFECT_ROOT_GROWTH`; `BD > R → BD_RESTRICTING_THRESHOLD_EXCEEDED`; method/domain problems → `BD_METHOD_OR_DOMAIN_REVIEW`; conflicts → `BD_SOURCE_CONFLICT`.
d) **Penetration facet**: with valid moisture/depth/replication: `<0.8 → no-major-limitation contribution`, `0.8–2.0 → PENETRATION_ELEVATED`, `≥2.0 → PENETRATION_MAJOR_LIMITATION_INDICATED`, `>3.0 → PENETRATION_EXTREME` (PARAM[CORE_A-04]).
e) **Crusting/root/proxy facets**: direct enumerated states from §6 of the contract; fallback evidence may create only `COMPACTION_RISK_PROXY / CRUSTING_RISK_PROXY / STRUCTURAL_LIMITATION_SUSPECTED`, never `ROOT_RESTRICTION_CONFIRMED`/`ROOT_ACCESS_OPEN`.
f) **Coverage status**: one of `TEXTURE_ONLY / SURFACE_SCREEN_AVAILABLE / PHYSICAL_PROFILE_PARTIAL / PHYSICAL_PROFILE_ESTABLISHED / PHYSICAL_SOURCE_CONFLICT / PHYSICAL_CONDITION_UNRESOLVED` — readiness, never force.

### 10.5 Parameter ledger (→ Part 4)
PARAM[CORE_A-01] fraction closure 98–102%; PARAM[CORE_A-02] texture-specific BD anchor table (7 rows); PARAM[CORE_A-03] 7-band BD→Force interpolation; PARAM[CORE_A-04] penetrometer anchors 0.8/2.0/3.0 MPa; PARAM[CORE_A-05] particle density 2.65; PARAM[CORE_A-06] crusting mapping ladder.

### 10.6 Output schema & semantics
Emits: `coverage_status`, facet bundle (texture, BD-by-layer, penetration, structure/crusting, root observation, proxy, source status) each with `state`, measurements, `depth_scope`, `spatial_scope`, `maturity`, `confidence`, `origin`, `assignment_origin`, uncertainty axes, `shared_lineage_instance_id`, `method_version`, `unresolved[]`. Persistent signal is **not Force-eligible**; force exists only via Layer-2 mechanisms (M-01..M-05). No numeric score exists anywhere in the payload (anti-score guard GC-A18).

### 10.7 Missing / conflicting / uncertain evidence
Completely missing physical evidence → `STRUCTURAL_CONDITION_UNKNOWN` (never NORMAL/NO_COMPACTION/ROOT_ACCESS_GOOD) — proves UNKNOWN≠SAFE. Partial: only measured layers get states. Conflict: `TEXTURE_CLASS_CONFLICT` / `BD_SOURCE_CONFLICT` / carrier disagreement → `CONFLICT`, no averaging. Method conflict → `BD_METHOD_OR_DOMAIN_REVIEW`. Unresolved identity → assignment_origin exposes it; soil-world conflict keeps S03–S06 HOLD while texture descriptor (owner workbook) remains a descriptor with visible conflict. Proxy-only → proxy facet with force ceiling MODERATE (Layer 2). Modelled-only texture → `TEXTURE_MODELLED__<CLASS>` descriptor.

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_PARTIAL**
Present: fractions 21/21 (sum=100 on 21/21, `fractions_consistency=PASS`), source-native class, soil-type label, declared origin `OWNER_WORKBOOK_DECLARED`, assignment `SOURCE_ROW_DIRECT`. Missing: BD (v0.2 emits `bulk_density.state=UNKNOWN` — the workbook BD lives in the conflicted protocol world, see D-plane note in Part 5/7), porosity, penetrometer, root profile, authoritative sampling depth. v0.2 disposition `PARTIAL_DESCRIPTOR` 21/21 conforms to contract §18.8.

### 10.9 MODEL_TEST — **MODEL_TEST_VALID**
`SYN_CORE_A_01` (direct penetrometer/root-pit creates bounded restriction facet, no gate), `SYN_CORE_A_02` (coverage-qualified "no observed restriction"), plus GC-A01…A18. Proves: facet plumbing, texture-specific thresholds, no-flip control, anti-score. Does not prove: any production BD/penetration threshold is locally calibrated.

### 10.10 Lineage / double counting
Parent family `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`. Texture/BD/porosity/penetration/root facets are carriers of named mechanical mechanisms — never five independent votes. Cross-signal: same texture inputs feed S01+S02 (and OM feeds S02/S05) under one `shared_lineage_instance_id`; consumers must not sum carriers (GC-A13). `SOLE` ≠ proven independence.

### 10.11 Worked example (REAL, ПОЛЕ-ПІЛОТ-01)
Inputs: sand 25.0 %, silt 45.0 %, clay 30.0 % → sum 100.0 ∈ [98,102] → PASS → USDA triangle: clay 27–40 % ∧ sand 20–45 % → **clay loam**; source-native "Clay loam" → no conflict → `TEXTURE_MEASURED__CLAY_LOAM`-equivalent declared descriptor (origin DECLARED). BD absent → `BD_UNKNOWN`; porosity not derived; coverage `TEXTURE_ONLY` + soil-source conflict visible. Hypothetical BD branch: clay loam anchors I=1.40/A=1.60/R=1.75; BD=1.60 → `A ≤ BD ≤ R` → `BD_MAY_AFFECT_ROOT_GROWTH` (=GC-A04); Layer-2 band: A ≤ 1.60 ≤ A+⅓(R−A)=1.65 → MODERATE.
### 10.12 Boundary / failure vectors
1) ordinary: above. 2) boundary: sum=98.0 → PASS (`≤` inclusive); sum=97.9 → `PARTICLE_SIZE_CONFLICT`. BD exactly = A → `BD_MAY_AFFECT_ROOT_GROWTH` (A inclusive to affected band); BD exactly = R → still MAY_AFFECT band upper edge, `>R` strictly for RESTRICTING. 3) missing: no fractions → `TEXTURE_UNKNOWN`, coverage `PHYSICAL_CONDITION_UNRESOLVED`. 4) conflict: computed sandy loam vs source "loam" → `TEXTURE_CLASS_CONFLICT`, class not silently chosen. 5) GC-A08 dry penetrometer 2.2 MPa, moisture unknown → `PENETRATION_MEASUREMENT_NOT_COMPARABLE`, no VERY_STRONG. 6) GC-A10 BD=0.53, OM=22.8 %, mineral PD assumed → `TOTAL_POROSITY_NOT_ESTABLISHED` + `BD_METHOD_OR_DOMAIN_REVIEW`.

### 10.13 Verdict — **PARTIAL**
Contract mathematics is internally consistent, minimal and executable; two production closures are required for zero-invention implementation: exact 12-class USDA decision table (GA-C01) and exact 12-class→BD-anchor-row mapping (GA-C02, because "loams" appears in two anchor rows of PARAM[CORE_A-02] as inherited from the NRCS source). Penetration 0.8–2.0 MPa force sub-mapping is an explicitly lawful calibration slot; v1 default proposed in GA-C03.

### 10.14 Closures
→ Part 6: GA-C01 (USDA table, DERIVABLE_FROM_CANON), GA-C02 (class→anchor-row mapping, PROPOSED_PRODUCTION_CLOSURE), GA-C03 (penetration default band, PROPOSED_PRODUCTION_CLOSURE, Owner decision).

---

## SIGNAL 02 · `CORE_B_WATER_BEHAVIOUR`

### 10.1 Agronomic purpose
Question: *which stable/recurring properties of this field determine how much water it can accept, hold and deliver; where those are measured vs modelled vs proxy; and how the farm's fields differ on a comparable evidence basis.* Multi-facet water fingerprint: direct retention (θFC/θPWP/AWC by layer), modelled PTF storage with domain status, relative position, OM buffer facet, CEC support proxy, texture-water prior, infiltration/entry proxy, wetness/drainage pattern, groundwater observation, satellite response proxy, irrigation infrastructure, source status. NOT: soil-moisture forecast, APSIM/DSSAT, water balance, ET0/P−ET0 (Owner-forbidden), current rain-gap, current-season starting water (Layer-2 context `CURRENT_SOIL_WATER_PROFILE`), crop drought verdict, WATER SCORE, 0–30→1 m extrapolation. Temporal: slow persistent semantics; rain-gap/current water never rewrite CORE_B (GC-B09/B11/B19).

### 10.2 Raw inputs (per facet)
Retention: θ at stated potentials + lab/method/depth/sample/date (MEASURED). PTF inputs: sand, clay, OM (+BD for domain) with source refs. CEC: value + method (from S04, shared lineage). Drainage/wetness: declarations + repeated observations with years/coverage/GPS. Terrain: CORE_D derivatives (upstream). Satellite: sensor/index/years/masks/resolution/confound screen. Missing carrier → facet `..._UNKNOWN`; no carrier at all → `CORE_B profile = UNRESOLVED` + mandatory Data Gap output.

### 10.3 Validation & preprocessing
Moisture-basis/pressure/method comparability required before AWC math; mixed basis → `STORAGE_UNKNOWN/CONFLICT`. PTF domain guard (PARAM[CORE_B-02]): `OM ≤ 8 % ∧ 1.0 ≤ BD ≤ 1.8 ∧ clay ≤ 60 % ∧ sand ≤ 95 % ∧ acceptable assignment`; any fail → `MODEL_DOMAIN_STATUS=OUT_OF_DOMAIN`, canonical MODELLED_AWC=null; OM=8 cap allowed only as `SENSITIVITY_ONLY` (GC-B01). Physical ordering guard: `0 ≤ θPWP ≤ θFC ≤ θS ≤ compatible porosity`; violation → `MODEL_PHYSICAL_CONFLICT`, output rejected, never clipped (GC-B03). Comparison-cohort rule: relative position only within same carrier/method/depth cohort; mixed carriers → `UNKNOWN_NOT_COMPARABLE` (GC-B08). No renormalization or averaging anywhere.

### 10.4 Calculation / state construction
a) Direct AWC: `AWC_vv = θFC − θPWP`; `AWC_mm_layer = AWC_vv × layer_thickness_mm`; no extrapolation beyond layer (GC-B04: AWC_0–100 = UNKNOWN when subsoil unknown).
b) Saxton–Rawls 2006 PTF (CB-M02): formula family `θ1500=f(sand,clay,OM)`, `θ33=f(sand,clay,OM)`, `AWC_0_30=(θ33−θ1500)×300 mm` — **coefficient set deliberately NOT carried** in accepted text; `PARAM.COREB.SR_COEFFICIENT_SET@v1 = SOURCE_EQUATION_SET_REQUIRED → HOLD` until Owner binds the audited transcription. v0.2 correctly emitted `ptf_model = NOT_RUN__COEFFICIENT_BINDING_NOT_AUTHORIZED` on 21/21. Closure GA-C04 supplies the exact published equations for binding.
c) Relative position (CB-M05): 5 groups at p20/p40/p60/p80 (`VERY_LOW ≤ p20; LOW > p20..p40; MID > p40..p60; HIGH > p60..p80; VERY_HIGH > p80`) with rank + `SEPARATION_CONFIDENCE` always attached; separation confidence method (CB-M06) is `UNRESOLVED` → until defined rank may display, confidence = UNKNOWN.
d) OM buffer facet: 5 ordinal states, canonical mapping owned once by `PARAM.OM.WATER_MAPPING@v1` (S05) — texture-conditioned direction/ceiling table; no universal mm/%.
e) CEC proxy facet (5 states) — supporting only, ceiling MEDIUM confidence, never PAW (GC-B05).
f) Wetness facet: `WETNESS_RECURRENT_CONFIRMED / WETNESS_DECLARED / NO_WETNESS_RECORDED_WITH_COVERAGE / WETNESS_UNKNOWN`; declaration never becomes MEASURED (GC-B13/B14); "Добрий дренаж" ≠ SAFE.
g) Entry/infiltration proxy: 5 proxy states; named `INFILTRATION_ENTRY_PROXY`, never mm/h without measurement.
h) Satellite proxy states after multi-year stability contract only; single-date NDVI never persistent.
Profile-level readiness: `WATER_PROFILE_ESTABLISHED/PARTIAL/PROVISIONAL/CONFLICTED/UNRESOLVED` — maturity, not a vote.

### 10.5 Parameter ledger (→ Part 4)
CORE_B-01 direct AWC formula; CORE_B-02 S&R domain guard {8 %; 1.0–1.8; 60 %; 95 %}; CORE_B-03 SR coefficient set = HOLD; CORE_B-04 physical ordering; CORE_B-05 p20…p80 boundaries; CORE_B-06 separation confidence = UNRESOLVED; CORE_B-07 OM buffer bands → S05; CORE_B-08 CEC proxy = UNRESOLVED; CORE_B-09 infiltration proxy logic = UNRESOLVED; CORE_B-10 wetness recurrence min = UNRESOLVED; CORE_B-11 satellite min years = UNRESOLVED; CORE_B-12 comparison cohort rule; CORE_B-13 proxy Force ceiling (may reach EXTREME tension; hard_gate=false).

### 10.6 Output schema
Parallel facets, each: state, numeric value/range where lawful, method_version, `MODEL_DOMAIN_STATUS`, origin (MEASURED/MODELLED/PROXY/DECLARED/DERIVED), assignment origin, depth/spatial scope, uncertainty fields (`measurement_uncertainty, model_uncertainty, domain_status, assignment_confidence, reference_set, separation_confidence, source_conflict, proxy_limitations`), `shared_lineage_instance_id`. Force: none persistent; §12 architecture `RAIN_GAP_EXPOSURE_BAND × CORE_B state × CROP_WINDOW_SENSITIVITY × STARTING_WATER → FORCE_BAND` with cells living in Mechanism Registry `WATER_BUFFER_SHORTFALL@version`. Monotonicity invariants (5) are executable checks: larger gap exposure never lowers tension; lower buffer never lowers tension; candidate response is candidate-scoped; measured starting water lowers current-season tension only; confidence never multiplies force. Forbidden numbers: `AWC=49.8 mm + group=HIGH` without method/depth/uncertainty/reference_set/separation_confidence.

### 10.7 Missing / conflict / uncertainty
Any missing carrier → typed UNKNOWN per facet; UNKNOWN never becomes MID or SAFE. Source conflict → `WATER_PROFILE_CONFLICTED` + per-carrier conflict; provisional CORE_B under open soil conflict allowed with `SOIL_SOURCE_CONFLICT`, lowered confidence, no hard BLOCK (Resolution Sweep 9.10). Proxy-only: PROXY origin, maturity ≤ PROVISIONAL_LOCAL, hard_gate=false. `force=EXTREME, confidence=LOW` is a legal pair, never 0.2·score (GC-B18).

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_PARTIAL**
Present 21/21: drainage declaration (DECLARED), texture substrate prior (PROXY_FROM_DECLARED_TEXTURE, `CONTEXT_ONLY__NOT_PAW__NOT_HARD_GATE`). Absent/held 21/21: direct retention, AWC/PAW, infiltration, satellite series, PTF (`NOT_RUN` — lawful HOLD on coefficient binding), relative position (no comparable common metric). Contract §19 factual receipt for v0.1 legacy: 14/21 OM>8 %, 9/21 θS>porosity, only 6/21 rows clean under the guard — hence the accepted decision that v0.2 must NOT reproduce v0.1 farm-relative PTF terciles; v0.2 conforms.

### 10.9 MODEL_TEST — **MODEL_TEST_VALID**
`SYN_CORE_B_01` (direct retention stays direct; CEC/texture cannot duplicate), `SYN_CORE_B_02` (model output + inputs ≠ four voices), `SYN_UNKNOWN_01` (missing load-bearing evidence → UNKNOWN/HOLD), GC-B01…B20. Prove: domain guard, physical-conflict rejection, no-comparable-cohort behavior, rheostat (GC-B10: same rain-gap, two fields → different force), persistence firewall. Do not prove: SR coefficients, OM mapping calibration, satellite model.

### 10.10 Lineage
`FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` (texture/OM/CEC/BD + PTF output = one substrate voice; seams S02, S12, S13); `FFL_FIELD_WETNESS_BEHAVIOUR` provisional (S03); terrain water via `FFL_TERRAIN_WATER_OPERABILITY` (S04/S05); satellite proxy no second vote over observed wetness. GC-B15/B16 enforce.

### 10.11 Worked example
REAL ПОЛЕ-ПІЛОТ-05 (поле-пілот №5): drainage="Добрий" → wetness facet `WETNESS_DECLARED`-context (declared, not measured); texture prior sand 25/clay 30-class as context-only; PTF requested → guard cannot even run (coefficients HOLD) → `MODELLED_STORAGE` not emitted; storage facet `STORAGE_UNKNOWN`; relative position `UNKNOWN_NOT_COMPARABLE`. Hypothetical MODEL_TEST branch (SYN_CORE_B fixture-style): OM=22.8 % → guard fails first clause → OUT_OF_DOMAIN, canonical AWC=null, optional OM=8 sensitivity labelled SENSITIVITY_ONLY.
### 10.12 Boundary/failure vectors
OM=8.0 % → guard passes (`≤` inclusive); OM=8.01 → OUT_OF_DOMAIN. BD=1.0 and 1.8 pass (inclusive); BD=0.83 → domain flag (GC-B02). θS=porosity exactly → passes ordering (`≤`); θS>porosity → MODEL_PHYSICAL_CONFLICT. Two fields Δ=1 mm at ±10 mm model uncertainty → rank shown, separation VERY_LOW/UNKNOWN (GC-B07).

### 10.13 Verdict — **PARTIAL**
Persistent math consistent, minimal, honest. Executability blockers, all lawfully declared: SR coefficient binding (GA-C04, DERIVABLE_FROM_CANON — Saxton & Rawls 2006 published equations, Owner authorization required), separation-confidence method (GA-C05), percentile convention for p20…p80 (GA-C06 — pin quantile type; v0.2 evidence: MEM_D percentiles use linear interpolation/type-7, recommend same). OM/CEC/infiltration/wetness/satellite parameters are declared UNRESOLVED with correct HOLD behavior — lawful UNKNOWN, not defects.

### 10.14 Closures
GA-C04 (SR equations), GA-C05 (separation-confidence minimal deterministic rule), GA-C06 (quantile convention) → Part 6.

---

## SIGNAL 03 · `CORE_C_PH`

### 10.1 Purpose
Method-aware soil reaction memory: pH(H₂O) and pH(KCl) as separate analytes with method metadata, source/assignment status, descriptive reaction class, history comparability. NOT: Al toxicity proof, P-fixation score, lime rate, crop pH score, DT50 multiplier, universal H₂O↔KCl conversion (FORBIDDEN). Contextual acid/alkaline priors are carried only so they cannot hide in code; activation and final Force are Layer 2 (PH-M06/07).

### 10.2 Inputs
`pH_H2O` (value, medium, soil:solution ratio, procedure, depth, date, sample ID, source, assignment), `pH_KCl` (same), historical pH pairs, carbonate evidence (for PH-M08/M12 readiness), exchangeable Al/H (readiness), source identities. Missing method → `PH_METHOD_UNKNOWN`; missing value → `PH_H2O_UNKNOWN` / `PH_KCL_UNKNOWN`.

### 10.3 Validation
Reaction classes apply to confirmed pH(H₂O) ONLY; KCl or unknown medium → do not apply (PARAM.PH.H2O_REACTION_CLASSES applicability). History comparability (PH-M04): same medium+ratio+depth+comparable source/assignment; else no trend/delta claim. Source divergence (two surfaces, different identities/assignments) → `PH_SOURCE_CONFLICT_OPEN`; never mean(A,B), never pick higher/lower. Provisional carrier rule (Owner): owner-workbook value may act as provisional display/state carrier with `maturity=PROVISIONAL_LOCAL`, lowered confidence, conflict visible, `hard_gate_permission=false` — this is the accepted anti-paralysis rule, not D1 authority resolution.

### 10.4 State construction
a) H₂O reaction class (USDA-NRCS, PARAM[PH-01], exact bands): `<3.5 ULTRA_ACID; 3.5–4.4 EXTREMELY_ACID; 4.5–5.0 VERY_STRONGLY_ACID; 5.1–5.5 STRONGLY_ACID; 5.6–6.0 MODERATELY_ACID; 6.1–6.5 SLIGHTLY_ACID; 6.6–7.3 NEUTRAL_REACTION_CLASS; 7.4–7.8 SLIGHTLY_ALKALINE; 7.9–8.4 MODERATELY_ALKALINE; 8.5–9.0 STRONGLY_ALKALINE; >9.0 VERY_STRONGLY_ALKALINE`. One decimal-place source convention makes bands gap-free on reported values; for full-precision inputs the boundary convention must be pinned (closure GA-C07: interpret band `a–b` as `a ≤ pH ≤ b` with class edges at the printed limits, i.e., 4.45–4.4999… ambiguity resolved by rounding to source precision before classification). NEUTRAL ≠ optimal/safe/adequate.
b) KCl: value+method preserved raw; no copied H₂O categories.
c) Historical delta: `delta = current − previous_comparable`; states `PH_STABLE_WITHIN_METHOD_NOISE / PH_SHIFT_UP / PH_SHIFT_DOWN / PH_HISTORY_NOT_COMPARABLE`; SHIFT threshold = `PARAM.PH.TREND_THRESHOLD@v1 = UNKNOWN` → delta may display, trend state stays UNKNOWN (lawful).
d) Facets: H₂O reaction (12 incl. UNKNOWN), KCl (3), source/authority (5), method (4), history (6), mechanism-readiness (7 per-mechanism readiness values, no global "ready").
e) Contextual priors (registered so they can't hide): acid prior `≥6.1 MINIMAL/INACTIVE; 5.6–6.0 VERY_WEAK–WEAK; 5.1–5.5 MODERATE; 4.5–5.0 STRONG–VERY_STRONG; <4.5 VERY_STRONG–EXTREME`; alkaline prior `≤7.3 INACTIVE/MINIMAL; 7.4–7.8 WEAK–MODERATE; 7.9–8.4 MODERATE–STRONG; >8.4 STRONG follow-up`. Both `CONTEXTUAL_ONLY__NO_PH_ONLY_HARD_GATE`; Al gate, carbonate gate, crop envelope, hard-gate floor all UNRESOLVED → UNKNOWN_ACTIVATION where required.

### 10.5–10.7 Parameters / outputs / missing
Ledger: PH-01 reaction classes (USDA_NRCS_REFERENCE); PH-02 history comparability rule; PH-03 trend threshold UNKNOWN; PH-04 acid prior; PH-05 alkaline prior; PH-06 crop envelope UNKNOWN; PH-07 carbonate gate UNKNOWN; PH-08 Al gate UNKNOWN; PH-09 substance persistence UNKNOWN (no pH→DT50); PH-10 hard-gate floor UNKNOWN; PH-11 micronutrient interaction UNKNOWN. Output: facet bundle with per-mechanism readiness; no persistent force; no compound "pH ok". Missing/conflict behaviors per registry table 8.3: method unknown → preserve raw + UNKNOWN; conflict → alternatives preserved; provisional carrier per Owner rule.

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_HOLD** (lawful)
v0.2: 21/21 `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING`; facts: protocol world value_origin=MEASURED, assignment_origin=MODELLED, hold_reason = owner-workbook vs protocol conflict + no authorized field join; `field_value_used=null`. Conforms exactly to D1 posture (documentary reconciliation first). Note: v0.2 chose the stricter branch (full HOLD) rather than the contract's provisional-carrier branch — both are lawful; the provisional branch requires an explicit Owner activation which was not given for v0.2. No defect.

### 10.9 MODEL_TEST — **MODEL_TEST_VALID**
`SYN_CORE_C_01` (H₂O/KCl not converted), `SYN_CORE_C_02` (conflicting same-method samples preserved+held, not averaged). GC anchors in contract §17 (spot-verified: no-conversion, conflict, provisional-carrier, no-hard-gate cases present).

### 10.10 Lineage
`FFL_SOIL_REACTION_CHEMISTRY` (context), `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` (with S04 H/Al — seam S09), `FFL_SOIL_CARBONATE_ALKALINITY` (S07/S08 method seams), `FFL_CARRYOVER_PLANTBACK` (pH as consumed input — seam S34; no second carryover vote), `FFL_NUTRIENT_ELEMENT_INTERPRETATION` (pH as context to P/Zn — seams S06/S08; the anti-double-count rule "same pH cannot invalidate Bray AND amplify the invalid low" is the load-bearing cross-signal invariant, tested in S06 §7.3).

### 10.11–10.12 Worked example + boundaries
MODEL_TEST: pH_H2O=5.5, method complete → `PH_H2O_STRONGLY_ACID` (5.1–5.5 band incl. upper edge), acid prior MODERATE, Al gate UNRESOLVED → mechanism `UNKNOWN_ACTIVATION` for Al-specific claims; lime-need mechanism readiness `PH_CONTEXT_REQUIRES_EXCHANGEABLE_ACIDITY`. Boundary: 6.05 → with 1-dp rounding =6.1? No: 6.05 rounds to 6.1 at 1 dp (banker's vs half-up must be pinned in GA-C07); recommended half-up to source precision. pH=7.35 raw → round 7.4 → SLIGHTLY_ALKALINE. Conflict vector: workbook 6.8 vs protocol 5.9 same field/layer → `PH_SOURCE_CONFLICT_OPEN`, both preserved. KCl=5.2 alone → `PH_KCL_MEASURED`, no reaction class.

### 10.13 Verdict — **PARTIAL** (persistent math CONFIRMED; one micro-closure)
Persistent derivations fully executable. Sole precision gap: band-edge rounding convention for full-precision inputs (GA-C07, PROPOSED_PRODUCTION_CLOSURE, trivial). All UNKNOWN parameters are lawful holds with correct missing-behavior.

---

## SIGNAL 04 · `CORE_C_BASE_SATURATION`

### 10.1 Purpose
Exchange-complex memory: method-specific CEC/ECEC, source-reported cation shares (Ca/Mg/K/Na/H/Al), derived total base saturation only under a complete method contract, ESP/sodicity only with a named denominator. NOT: nutrient sufficiency, "ideal soil" (BCSR Ca 65–75/Mg 10–20/K 2–5 FORBIDDEN), universal Ca≥85 %/Mg<8 %/Na>5 % cutoffs (RETIRED), PAW.

### 10.2–10.3 Inputs & validation
CEC (value, method identity, units, depth, date, source, assignment); ECEC; shares as source facts with denominator identity; exchangeable H/Al; carbonate/salt interference evidence. Validation: method-compatibility before any derived %, carbonate/salt interference gate (method-specific, unresolved threshold → HOLD relevant derivation), cation-sum QC with `PARAM.BS.CATION_SUM_TOLERANCE@v1=UNKNOWN` → expose raw sum, QC UNKNOWN (lawful). Source divergence (workbook Ca 74–92/H 0–20/CEC missing vs protocol CEC present/Ca~90+/H≈0/assignment modelled) → `EXCHANGE_COMPLEX_SOURCE_CONFLICT_OPEN`; no averaging.

### 10.4 Construction
a) `total_base_saturation = Σ(exchangeable base cations) / compatible CEC denominator × 100` — only when method contract complete; else `TOTAL_BASE_SATURATION_NOT_DERIVED`.
b) ESP facet only with valid ESP/equivalent + explicit denominator: bands (FAO/Richards reference, PARAM[BS-03]) `<15 BELOW_GENERAL_SODIC_THRESHOLD (prior MINIMAL/WEAK); 15–30 ELEVATED (MODERATE); 30–50 HIGH (STRONG); 50–70 VERY_HIGH (VERY_STRONG); >70 EXTREME`; `Na%` with unknown denominator = `NA_SHARE_SOURCE_REPORTED`, never ESP; <15 is NOT universal SAFE.
c) Relative groups (CEC and each share) only within same-method/depth/source cohort; boundaries `UNKNOWN unless bound` → v0.2 lawfully emits none.
d) Facets: CEC (5 + optional 5 relative), shares (6 reported carriers), UI-only relative flags (never CA_EXCESS/MG_DEFICIENCY/SODIC without mechanism evidence), sodicity (6), method (5), source (4).
Boundary operators for ESP: bands as printed touch at 15/30/50/70 — pin `15 ≤ ESP < 30` etc. and `>70` strict (closure GA-C08); consequence at exactly 30: HIGH (lower-inclusive), consistent with risk-first monotonicity.

### 10.5–10.7
Ledger: BS-01 total-BS formula; BS-02 cation-sum tolerance UNKNOWN; BS-03 ESP bands; BS-04 relative boundaries UNKNOWN; BS-05 carbonate/salt interference UNRESOLVED_BINDING; BS-06 sodium-structure mapping (general prior explicit; crop/soil adjustment + any hard gate UNKNOWN); BS-07 CEC retention mapping UNKNOWN (no double vote with CORE_B); BS-08 K–Mg interaction UNKNOWN (needs direct method-valid K/Mg + exchange context; ratio alone → no Force); BS-09 acidity exchange complex UNKNOWN. Missing/conflict: per registry; denominator unknown → raw share retained.

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_HOLD** (lawful)
21/21 `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING`; same D1 posture as S03. Workbook-vs-protocol contrast documented as the conflict exemplar in the contract itself.

### 10.9 MODEL_TEST — **MODEL_TEST_VALID**
`SYN_CORE_C_03` (BS needs named CEC denominator; does not prove sufficiency). Contract GC set (§17, 1145–1425) covers denominator, Na%≠ESP, no-BCSR, conflict preservation.

### 10.10 Lineage
`FFL_NUTRIENT_ELEMENT_INTERPRETATION` (K–Mg — seam S10: direct test owns supply evidence), `FFL_SODICITY_STRUCTURE` (S11), `FFL_SOIL_ACIDITY_EXCHANGE_COMPLEX` (S09), `FFL_SOIL_CARBONATE_ALKALINITY` (S07 interference), CEC single fact owned here and referenced by CORE_B (S12) — one CEC atom, two contexts, one vote per mechanism (mechanism #16 `CEC_CATION_RETENTION_CONTEXT` CONTEXT_ONLY).

### 10.11–10.12
MODEL_TEST worked: CEC(NH4Ac)=22 meq/100g method-complete; bases Ca 16.5+Mg 2.9+K 0.6+Na 0.2=20.2 → BS=20.2/22×100=91.8 %; ESP=0.2/22×100=0.91 % <15 → BELOW_GENERAL_SODIC_THRESHOLD (prior MINIMAL/WEAK, not SAFE). Failure vectors: shares sum 108 % with tolerance UNKNOWN → raw sum exposed, QC UNKNOWN; carbonate soil + NH4Ac pH7 CEC → `EXCHANGE_METHOD_CARBONATE_INTERFERENCE_RISK` → BS not derived; source Na%=6 without denominator → NA_SHARE_SOURCE_REPORTED only.

### 10.13 Verdict — **PARTIAL**
Persistent math executable; GA-C08 pins ESP band operators. All UNKNOWNs lawful with correct behavior.

---

## SIGNAL 05 · `CORE_C_ORGANIC_MATTER`

### 10.1 Purpose
OM-family memory with analyte identity as load-bearing: OM/SOC/HUMUS/LOI distinct; source-native absolute preserved; relative five-group position within comparable cohort; pair delta vs trend discipline. NOT: universal bands `<2/2–3/3–4/≥4` (RETIRED), SOC×1.724 or ×2.0 (FORBIDDEN without method calibration), water-mm coefficient, mineralization credit, structure verdict.

### 10.2–10.3 Inputs & validation
Value + analyte + method/calibration + depth + date + sample + source + assignment. Validation: analyte identity gate (unknown → `OM_ANALYTE_UNKNOWN`); conversion only via method/calibration-specific factor (`PARAM.OM.SOC_SOM_CONVERSION@v1 = UNKNOWN` → preserve original analyte, do not convert); pair-delta comparability = same analyte/method/depth/basis + traceable dates; cohort for relative groups = same analyte+method+depth.

### 10.4 Construction
a) Relative 5 groups by percentile position within cohort: `VERY_LOW 0–20 %; LOW 20–40 %; MID 40–60 %; HIGH 60–80 %; VERY_HIGH 80–100 %`; ties remain ties; store rank+group+reference_set+separation_confidence. Operator/percentile convention unpinned in contract → GA-C06 unifies (same convention as CORE_B/MEM_D; see Part 12 trap T-7).
b) ГОСПОДАРСТВО-ПІЛОТ workbook grouping receipt (contract §7.3): 4/4/4/4/5 with three fields tied at 22.8 % top; `separation_confidence=LOW`, `maturity=PROVISIONAL_LOCAL` — a source-authority-limited descriptor, correctly not promoted.
c) Pair delta: `PAIR_DELTA = current − previous` → POSITIVE/NEGATIVE/NEAR_ZERO/NOT_COMPARABLE (NEAR_ZERO threshold unbound → lawful: emit signed delta + NOT trend; closure optional GA-C09 defines NEAR_ZERO = |Δ| ≤ method repeatability once repeatability is bound — until then only POSITIVE/NEGATIVE/NOT_COMPARABLE are emitted, which is what the four ГОСПОДАРСТВО-ПІЛОТ pairs receive: `PAIR_DELTA_OBSERVED`).
d) Trend requires PARAM.OM.TREND_EVIDENCE: ≥3 comparable obs + span + change > method+sampling repeatability; the four historical pairs (cf01 11.8→12.3; cf05 21.5→22.8; cf10 13.8→14.2; cf14 14.8→15.6) → `PAIR_DELTA_OBSERVED`, NOT `OM_TREND_UP` — correct.
e) Facets: analyte (6), measurement (5), source (…), relative (5+UNKNOWN), history (delta/trend states).
f) Contextual: `PARAM.OM.WATER_MAPPING@v1` is the one place OM→water direction/ceiling lives (texture-conditioned 3×5 table quoted in Part 4); mineralization/pesticide/structure mappings UNKNOWN (lawful).

### 10.5–10.7
Ledger: OM-01 analyte identity; OM-02 SOC↔SOM conversion UNKNOWN; OM-03 relative boundaries p20…p80; OM-04 separation confidence UNKNOWN; OM-05 pair-delta comparability; OM-06 trend evidence (≥3, PROVISIONAL_LOCAL floor); OM-07 water mapping (explicit table); OM-08 mineralization UNKNOWN; OM-09 pesticide UNKNOWN; OM-10 structure UNKNOWN. Missing: value → OM_VALUE_UNKNOWN; incomparable cohort → no group; PTF-consumed OM → duplicate water vote suppressed (S13).

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_HOLD** (lawful)
21/21 `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING` in v0.2 (soil-world join). Workbook OM values exist source-side; the contract's §7.3 grouping is the provisional owner-workbook descriptor pending authority — v0.2 chose full HOLD; consistent with S03 note.

### 10.9 MODEL_TEST — **MODEL_TEST_VALID**
`SYN_CORE_C_04` (SOC vs OM different methods stay separate; no universal 1.724). Contract GCs cover conversion refusal, cohort refusal, tie handling, trend floor.

### 10.10 Lineage
`FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING` (S13 OM↔PTF; S14 OM↔BD/structure; S12 OM↔CEC: measured CEC owns capacity); mechanism 24 `OM_N_MINERALIZATION_PRIOR` is DECLARED_DISTINCT (same observation, distinct causal process — legal second question, not second vote).

### 10.11–10.12
MODEL_TEST worked: cohort of 21 same-method OM; field value 3.4 % ranks 13/21 → percentile position 13/21=61.9 % → HIGH (60–80 band); separation UNKNOWN until OM-04 defined. Failure: one LOI + twenty wet-oxidation values → cohort incomparable → no group for the LOI field; SOC=1.9 % asked as "OM%" → conversion refused, analyte preserved.

### 10.13 Verdict — **PARTIAL**
Executable except shared percentile-convention pin (GA-C06) and optional NEAR_ZERO definition (GA-C09). UNKNOWNs lawful.

---

## SIGNAL 06 · `CORE_C_NUTRIENT_SUPPLY`

### 10.1 Purpose
Per-element method-aware facets. Only target top-level states per element: `LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN_BY_METHOD` + source/method detail. `NOT_LOW` is neutral — never adequate/capacity/SUPPORTS (`PARAM.NUT.NOT_LOW_SEMANTICS@v1`, NO_POSITIVE_FORCE). No compound "nutrition adequate", no aggregate nutrient score (FORBIDDEN), no fertilizer rate output.

### 10.2–10.3 Inputs & validation
Per observation: element, value, unit, analytical method identity (P: `P_BRAY1_COLORIMETRIC / P_OLSEN_COLORIMETRIC / P_MEHLICH3_COLORIMETRIC / P_MEHLICH3_ICP / P_OTHER` — never merged), extraction/finish, depth, date, sample, source, assignment; pH/carbonate context for applicability. Depth firewall: published ~0–15 cm thresholds do not silently govern 0–30 cm samples (`PARAM.NUT.DEPTH_TRANSFER@v1` QC gate → unvalidated depth = PROVISIONAL_LOCAL or UNKNOWN, no hard gate). Bray applicability: acid-to-neutral, non-calcareous; ~pH 7.3+ or carbonates → `METHOD_NOT_APPLICABLE/REVIEW` → `P_UNKNOWN_BY_METHOD` — NOT P_LOW. Anti-double-count invariant (§7.3): the same high-pH condition may NOT both invalidate Bray and then amplify the invalid LOW as a second force (seams S06/S07).

### 10.4 Construction (active cutoffs, exact operators)
P Bray-1: `<10 mg/kg → P_LOW_BY_METHOD; ≥10 → P_NOT_LOW_BY_METHOD` (PROVISIONAL_LOCAL@P_BRAY_LOW_V1; display for NOT_LOW: "not below the current Bray low cutoff; adequacy not established"). P Olsen: `<8 ppm → P_LOW_BY_METHOD` (PROVISIONAL_REFERENCE, **NOT ACTIVE FOR ГОСПОДАРСТВО-ПІЛОТ** until Olsen channel repair — the known `p_olsen_schema_issue` in S07). K NH₄Ac: `≤100 mg/kg → K_LOW_BY_METHOD` (note operator: ≤, so 100 exactly = LOW). Mg NH₄Ac/compatible exchangeable: `≤50 mg/kg → MG_LOW_BY_METHOD`. S: `PARAM.NUT.S_LOW@v1 = UNKNOWN` → `S_UNKNOWN_BY_METHOD` always (HOLD; freshness also UNKNOWN). Zn DTPA reference bands: `0.00–0.50 LOW; 0.51–0.75 MARGINAL; ≥0.76 NOT_LOW_REFERENCE` (descriptor; crop response Layer 2). B hot-water: UNKNOWN → raw only. Force priors (contextual, registered): P prior STRONG/VERY_STRONG only with valid method+crop calibration, ceiling MODERATE under depth/source limitation; K prior STRONG reliable-LOW / ceiling MODERATE unresolved handling; Zn `≤0.50 → STRONG/VERY_STRong concern for sensitive crop; 0.51–0.75 MODERATE; ≥0.76 typically INACTIVE/MINIMAL`. All CONTEXTUAL_ONLY__NO_RATE.

### 10.5–10.7
Ledger rows NUT-01…16 mirror registry (quoted in Part 4). Missing/conflict: method unknown → `*_UNKNOWN_BY_METHOD`; base-saturation Mg is not exchangeable-Mg concentration → MG_UNKNOWN_BY_METHOD; Bray in calcareous → UNKNOWN not LOW; per-analyte HOLD never averages into package score (S07 non-compensatory rule).

### 10.8 REAL_ГОСПОДАРСТВО-ПІЛОТ — **REAL_HOLD** (lawful): 21/21 `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING`; additionally P-Olsen channel defect is an open named gap. 
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_CORE_C_05` (Bray in high-pH → method-limited UNKNOWN, not LOW/NOT_LOW) — the signature fixture for the S06/S07-seam invariant.

### 10.10 Lineage
`FFL_NUTRIENT_ELEMENT_INTERPRETATION`: one element = one mechanism voice (mechanisms 26–30); direct test owns supply evidence; pH/carbonate/CEC/shares are context (seams S06/S08/S10/S15); elements never compensate (S44: P negative + K positive ≠ neutral).

### 10.11–10.12
MODEL_TEST worked: Bray-P = 9 mg/kg, method confirmed, pH 6.2 non-calcareous, depth 0–30 accepted provisional → `P_LOW_BY_METHOD` (maturity PROVISIONAL_LOCAL, depth caveat) → Layer-2 P mechanism prior ceiling MODERATE until depth validated. Boundaries: Bray 10.0 → NOT_LOW (`≥`); K=100 → LOW (`≤`); Zn=0.505 → falls between printed bands 0.50/0.51 → GA-C10 pins: round to source precision (2 dp) then classify; 0.50→LOW, 0.51→MARGINAL. Failure: Bray-P=7 at pH 7.8 → P_UNKNOWN_BY_METHOD + acquisition route "valid Olsen/other calibrated method"; no P force, no double penalty.

### 10.13 Verdict — **PARTIAL**
Active cutoffs fully executable with operators as printed; two micro-pins: GA-C10 (Zn band gap 0.50/0.51 precision rule), and explicit note that Olsen cutoff mixes units in registry text ("mg/kg or ppm as source basis" — for soil these are numerically identical; state once to prevent unit doubt). S/B/micro lawful HOLD.

---

## SIGNAL 07 · `CORE_C_SOIL_ANALYSIS`

### 10.1 Purpose
Evidence/readiness signal, `force_eligible=false` always; no agronomic calculation; deterministic integrity/readiness derivations only. Owns: observation identity, sample identity, subject/farm/field assignment, source identity, metadata provenance, method completeness, unit integrity, raw→typed schema parity, conflict construction/adjudication, disposition, package integrity, per-consumer readiness, analyte freshness (delegated), chain-of-custody, Data-Gap routing, snapshots, supersession.

### 10.2–10.4 Logic
Observation disposition ∈ {USABLE, PROVISIONAL, HELD, SUPERSEDED, UNKNOWN} with typed HELD reasons (IMPORT_IDENTITY_DEFECT, UNIT_DEFECT, ANALYTE_IDENTITY_DEFECT, METHOD_NOT_APPLICABLE, SCHEMA_LOSS, SOURCE_SUBJECT_MISMATCH, UNRESOLVED_CONFLICT_CRITICAL). Package integrity ∈ {ABSENT, PRESENT_UNVERIFIED, PRESENT_PARTIAL, PRESENT_VERIFIED, CONFLICTED, INTEGRITY_HOLD} — states, not ordinal points; PRESENT_VERIFIED ≠ every analyte interpretable. Per-consumer readiness map (the key design: broken P_OLSEN must not erase valid pH) — one readiness value per consuming facet. Conflict sets: same semantic slot, alternatives preserved, per-analyte HOLD, never averaged; seven named gates (`GATE_SAMPLE_IDENTITY, GATE_FIELD_ASSIGNMENT, GATE_METHOD_IDENTITY, GATE_UNIT_INTEGRITY, GATE_SCHEMA_PARITY, GATE_SOURCE_CONFLICT, GATE_CONSUMER_APPLICABILITY`) — fail → HOLD only affected observation/consumer. Non-compensatory: no completeness score; one corrupt load-bearing analyte exposes that gate's failure regardless of pristine metadata elsewhere.

### 10.5–10.7
Ledger: seven gates (TARGET_GATE) + `PARAM.SA.ANALYTE_FRESHNESS@v1` delegated (no global package age; unknown → FRESHNESS_UNKNOWN). Output: readiness/evidence record only; prohibited: SOIL_ANALYSIS_AS_FORCE, conflict averaging, MODELLED assignment relabelled MEASURED, MISSING_ANALYTE_AS_ZERO.

### 10.8 REAL — **REAL_FULL** for its own question: 21/21 `CONFLICTED_EVIDENCE_READINESS`, record_exists=true, force_eligible=false, both worlds represented (workbook SOURCE_ROW_DIRECT vs lab MEASURED/MODELLED-assignment), conflict `OPEN__NO_AVERAGING__PER_ANALYTE_HOLD`, `p_olsen_schema_issue=OPEN_KNOWN_DATA_GAP`, sampling depth 30 cm OWNER_DECLARED. This is the signal doing exactly its job on real data.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_CORE_C_02` (conflict preserved+held), `SYN_CORE_C_06` (measured analyte + modelled assignment keeps both axes).
### 10.10 Lineage: `FFL_SOIL_OBSERVATION_IDENTITY`, GOVERNANCE_ONLY; consumers reference observation_id/conflict_id, never copy atoms (seam S16). Mechanisms 31–36 all EVIDENCE_GATE / NOT_APPLICABLE — never a causal voice.
### 10.11–10.12: worked — protocol pH obs: value MEASURED, assignment MODELLED, unit OK, schema OK, source conflict OPEN → disposition PROVISIONAL; consumer_readiness{CORE_C_PH: PROVISIONAL, NUTRIENT_P: HOLD (Olsen defect), …}. Failure vector: P record with unit lost in import → GATE_UNIT_INTEGRITY fail → HELD(UNIT_DEFECT) for P only; pH unaffected.
### 10.13 Verdict — **CONFIRMED** (fully executable; no numeric parameters to invent; freshness delegated by design).

---

## SIGNAL 08 · `CORE_D_RELIEF`

### 10.1 Purpose
Terrain memory. Geometry authority precedes DEM; declared slope/aspect are descriptors until then. Derivatives: elevation distribution, robust range, slope distribution quantiles, circular aspect summary, TPI at two physical scales, curvature/flow/TWI/depression as model proxies. NOT: `RELIEF_CALM` without DEM, universal `slope>3 %` rule (RETIRED), single mean-slope verdict, aspect arithmetic mean, DEM before geometry authority.

### 10.2–10.3 Inputs & validation
Canonical polygon (authority), DEM source+version (Standard GLO-30 / Premium RTK/machine), source CRS + vertical datum; declared slope range/aspect as fallback. Preprocessing contract: project EPSG:4326 → named metric CRS (unknown CRS/datum → affected derivations HOLD); analysis extent = polygon + catchment context buffer (clipping to boundary before hydrology is forbidden — truncates contributing area); preserve RAW_DEM + conditioned DEM + depression_delta + conditioning method (recommended default BREACH_THEN_FILL, provisional); flow routing named (D∞ recommended standard; D8/MFD explicit alternatives; canonical binding pending golden validation); every derivative stores native/processing resolution + resampling; never compare TWI/curvature across resolutions without contract.

### 10.4 Construction
a) Elevation: min/p05/median/p95/max; `ROBUST_RELIEF_RANGE = p95 − p05` (raw min/max retained). b) Slope: 3×3 Horn (or explicit equivalent), percent; store `slope_p25/p50/p75/p90/p95/slope_max_qc`; `area_share_slope_gt_X` only with separately versioned X. c) Aspect: circular histogram (8 or 16 versioned bins), dominant_aspect, aspect_concentration, slope-weighted aspect, flat_area_share; cells with slope <1 % → `ASPECT_INACTIVE_OR_UNSTABLE` (PARAM[REL-06], processing classification only); never degree means. d) TPI: cell − neighborhood mean at ≈90 m and ≈300 m physical radii (radius preserved across resolutions). e) TWI = ln(a/tanβ) — formula explicit; full binding (routing+conditioning+slope handling+resolution) required → until then proxy unavailable. f) Curvature/depression thresholds UNKNOWN → UNKNOWN. g) Relative groups p20…p80 within same metric/method/resolution cohort. h) Evidence Force ceilings (registered): declared-only → ceiling MODERATE; Standard free-DEM proxy → ceiling STRONG, hard_gate=false; validated Premium RTK → may support VERY_STRONG; EXTREME/BLOCK requires independent safety/legal/physical impossibility or validated downstream gate — geometry alone never auto-BLOCK.

### 10.5–10.7
Ledger REL-01…16 per registry (metric CRS, conditioning, routing, slope algorithm, quantile list, aspect flat 1 %, aspect summary, robust range, TPI 90/300, curvature UNKNOWN, TWI partial, depression UNKNOWN, relative boundaries, separation UNKNOWN, premium concordance UNKNOWN, force ceilings). Missing: geometry unresolved → `dem_derivatives = HOLD_UNTIL_GEOMETRY_AUTHORITY_RESOLVED` (exactly what v0.2 emits); declared slope preserved as descriptor.

### 10.8 REAL — **REAL_PARTIAL**: 21/21 `PARTIAL_DECLARED_RELIEF_DESCRIPTOR`; declared slope parsed to min/max (e.g. "1-3%"→1.0/3.0), aspect declared, coordinates declared; canonical_geometry UNKNOWN; DEM derivatives HOLD; TWI UNKNOWN_PROXY. Prohibited inferences enumerated (single-slope-as-truth, aspect mean, slope+TWI+flow triple vote, DEM-before-authority).
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_CORE_D_01` (centroid-vs-polygon conflict holds DEM derivatives).
### 10.10 Lineage: `FFL_TERRAIN_EROSION_TOPOGRAPHY` (S17: slope/flow/TWI = one topographic component; CORE_D never claims complete erosion), `FFL_TERRAIN_WATER_OPERABILITY` (S04/S05), `FFL_TERRAIN_HYDROCLIMATE_EXPOSURE` (S18: model that consumed aspect → no second aspect penalty), `FFL_FIELD_SPATIAL_IDENTITY` (zones — governance).
### 10.11–10.12: MODEL_TEST worked (Standard): GLO-30, metric CRS bound, buffer 500 m, BREACH_THEN_FILL, D∞ → slope_p50=2.1 %, p95=5.8 %, robust range = 187.4−179.1=8.3 m; flat_area_share 12 % excluded from aspect; TPI90 computed; TWI withheld (binding incomplete → lawful). Failure vectors: vertical datum unknown → elevation-derived facets HOLD; comparing TWI from 10 m RTK vs 30 m GLO → NOT_COMPARABLE; declared "схил до 7°" without DEM → descriptor + ceiling MODERATE, no gate.
### 10.13 Verdict — **PARTIAL**: persistent descriptors executable; model-proxy chain has honest unresolved bindings (conditioning/routing canonicalization via golden validation — process defined). Closure GA-C11: pin slope-quantile estimator (linear interpolation, type-7) for reproducibility across engines.

---

## SIGNAL 09 · `CORE_E_OPERABILITY`

### 10.1 Purpose
Operation-specific field-caused execution memory. Question: does the field itself have stable internal properties that repeatedly constrain performing works. Four evidence families kept separate: measured/confirmed physical facts; recurring operation-event outcomes; declared constraints; proxies (terrain/spatial). NOT: machinery/people/contractor/dryer/budget/farm logistics; no `DIFFICULT_FIELD`, no universal slope>5 %, no field-wide operability score; current wetness = Layer 2 only.

### 10.2–10.3 Inputs & validation
Operation-class taxonomy; field-vs-farm cause taxonomy (the critical distinction §5: FIELD_CAUSED vs FARM_CAUSED delay; unresolved → cause UNKNOWN, no field penalty); access points + measured usable width; headland geometry; obstacle registry (one identity, many operation bindings — S20); operation-event schema; coverage; recurrence contract (operation-specific, `PARAM.OPE.RECURRENCE_EVIDENCE@v1=UNKNOWN` → recurrence UNKNOWN until bound); wet trafficability / impassability / delay / post-rain-lag patterns; declared fallback `DECLARED_OPERABILITY_CONSTRAINT` (author, reason, confidence, review date — Resolution Sweep 11.3).

### 10.4 Construction
Facet state ladders (exact vocab): ENTRY_ACCESS{CONFIRMED, DECLARED, CANDIDATE, NO_CONSTRAINT_OBSERVED_WITH_COVERAGE, UNKNOWN}; HEADLAND{GEOMETRY_AVAILABLE, CONSTRAINT_CONFIRMED/DECLARED/CANDIDATE, UNKNOWN}; GEOMETRY{CONFIRMED, DERIVED, UNKNOWN}; OBSTACLE{PERMANENT_CONFIRMED, DECLARED, CANDIDATE, UNKNOWN}; WET_TRAFFICABILITY{RECURRENT_CONFIRMED, RECURRENT_OBSERVED, DECLARED, CANDIDATE, NO_RECURRENT_WET_LIMITATION_OBSERVED_WITH_COVERAGE, UNKNOWN}; IMPASSABILITY{RECURRENT_CONFIRMED, RECURRENT_OBSERVED, ISOLATED_EVENT, DECLARED, UNKNOWN}; OPERATION_DELAY (per class) {RECURRENT_CONFIRMED, RECURRENT_OBSERVED, DECLARED, ISOLATED, NO_FIELD_DELAY_OBSERVED_WITH_COVERAGE, UNKNOWN}; POST_RAIN_ENTRY_LAG distribution + relative states when events suffice. Evidence Force ceilings (registered): spatial/terrain proxy → max MODERATE; declared → max STRONG by default; recurrent observed → STRONG/VERY_STRONG; confirmed structural impossibility → EXTREME/BLOCK only inside the matching operation. Relative groups per metric only (`ALLOWED PER METRIC, NOT PER FIELD`).

### 10.5–10.7: ledger OPE-01…12 per registry (all recurrence/width-admissibility/lag/terrain/relative/force/expiry/machinery UNKNOWN or context-dependent — the most binding-indebted CORE signal, honestly held). Missing: everything absent → per-facet UNKNOWN + declared context hints preserved.
### 10.8 REAL — **REAL_HOLD** (lawful): 21/21 `UNKNOWN_WITH_DECLARED_CONTEXT_HINTS`; hints = drainage/slope declarations; all operational facets UNKNOWN; current wetness `OUTSIDE_PERSISTENT_SIGNAL__LAYER_2_ONLY`. Correct: generic notes ≠ operation-specific repeated evidence.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_CORE_E_01` (repeated wet-trafficability obs → persistent evidence), `SYN_CORE_E_02` (declared stays DECLARED), `SYN_UNKNOWN_01`.
### 10.10 Lineage: `FFL_OPERATION_CAUSE_OUTCOME` (S19 specific cause owns voice; generic delay validates), `FFL_TERRAIN_WATER_OPERABILITY` (S05 one wet-trafficability voice with CORE_B/D), S20 obstacle identity.
### 10.11–10.12: MODEL_TEST worked: 3 seasons documented sprayer bogging at north entry after >20 mm (operation=SPRAY, cause=FIELD wet entry, coverage OK) → `WET_TRAFFICABILITY_RECURRENT_OBSERVED` + ENTRY_CONSTRAINT_CANDIDATE→CONFIRMED after verification; Layer-2 with machinery context → STRONG for SPRAY windows; harvest unaffected unless its own evidence. Failure vectors: "поле важке" note → DECLARED ceiling STRONG, no BLOCK; delay caused by no free combine → FARM_CAUSED → no field state; entry width 3.2 m without machinery context → descriptor only.
### 10.13 Verdict — **PARTIAL** (structure CONFIRMED; parameters lawfully unbound pending operation logs — matches GAP_OPERABILITY acquisition plan).

---

## SIGNAL 10 · `MEM_A_ROTATION_PATTERN`

### 10.1 Purpose
Fact-only calendar memory: sequence, predecessor, identities (crop / botanical family / mechanism-specific host group — deliberately distinct axes), counts, shares, Shannon/effective numbers, repeats, runs, transitions, return intervals with censoring, coverage, split/merge lineage. NOT: GOOD/BAD, DIVERSE=SUPPORTS, NARROW=CONSTRAINS, family-share>50 % limitation, any normative return threshold (`PARAM.ROT.NORMATIVE_THRESHOLDS@v1 = NONE inside MEM_A; FORBIDDEN_IN_MEM_A`).

### 10.2–10.3 Inputs & validation
Calendar slots (ROLLING_8_CALENDAR_YEARS + FULL_AVAILABLE_HISTORY; ГОСПОДАРСТВО-ПІЛОТ 2018–2025); per slot: primary crop_id (canonical), crop_raw, predecessor_id/raw; unknown years remain explicit slots. Identity gates: canonical crop mapping precedes any derivation; family mapping with `family_mapped_slots / family_unknown_slots` denominators reported; host-group mapping mechanism-specific. Predecessor semantics: source predecessor is a **claim**, cross-checked against previous-year crop → statuses MATCH / CONFLICT / OUTSIDE_OBSERVED_WINDOW (conflicts preserved as facts — the 114 ГОСПОДАРСТВО-ПІЛОТ conflicts).

### 10.4 Construction (exact formulas; all verified on REAL)
Counts `crop_count[crop_id]`; shares `p_i = count_i / known_primary_slots` (+ `lower_bound = count/all slots`, `unknown_share`); `TOP_CROP_SHARE = max(p_i)`; family analogs on mapped slots only. Shannon `H = −Σ p_i ln p_i` (nats, known slots); `N_eff = exp(H)`; edge cases: no known slots → UNKNOWN; one category → H=0, N_eff=1 (descriptive, no penalty); partial coverage → compute on known + carry coverage_fraction. Repeats: `ADJACENT_CROP_REPEAT_EVENT` only for adjacent known years (unknown between breaks adjacency); `adjacent_crop_repeat_events` count vs `max_consecutive_crop_run` kept distinct (W→W→W = 2 events, run 3); family analogs. Transitions: counts of ordered known pairs. Return intervals: event carrier {entity_kind CROP/FAMILY/HOST_GROUP, from_year, to_year, `gap_years` = calendar endpoint difference, `exact` = true iff every intervening slot known and entity-free, `unknown_years_inside[]`}; censored example: 2020 & 2024 with 2022 unknown → gap 4, exact=false; store `minimum_exact_return_interval` and `minimum_known_endpoint_gap` separately — endpoint gap never proves true minimum under unknowns.

### 10.5–10.7
Ledger ROT-01…07: windows; known-share formulas; Shannon; N_eff; adjacent-repeat rule; return-interval rule; normative=FORBIDDEN. Output: descriptor facets + `descriptor_authority = FACT_ONLY__NO_GOOD_BAD_STATE`; consumers = mechanisms 51–56 only. Missing: zero known denominator → UNKNOWN; unknown adjacency → repeat UNKNOWN.

### 10.8 REAL — **REAL_FULL** (verified): v0.2 emits crop_sequence, counts, shares, return_intervals (endpoint gaps; crops with <2 occurrences → empty list — correct "no interval event" representation), consecutive_repeat_events, unknown_years=[], predecessor_consistency. Mechanical recomputation: counts/shares/intervals/repeats reproduce 21/21 (my earlier "RI mismatches" were dict-shape only: emitted structure includes empty lists for single-occurrence crops; numeric gaps identical). Coverage gap (not defect): Shannon/N_eff/family/host facets (ROT-M09–M13, M20–M21) not emitted in v0.2 — registry TARGET methods pending implementation; recorded in Part 5 as GAP-2.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_A_01` (short return stays fact until candidate+host activate a mechanism); contract GC block (lines 1890–2389) covers censoring, unknown-slot, family-denominator, split/merge.
### 10.10 Lineage: `FFL_ROTATION_RETURN_RECURRENCE` (S21 repeat/return/concentration = one recurrence voice), `FFL_ROTATION_HOST_CONTINUITY` (S22/S23 precursor to object mechanisms; no rotation+biology double penalty).
### 10.11–10.12: REAL worked (ПОЛЕ-ПІЛОТ-01): 8 known slots, counts {maize2, sunflower2, wr2, ww2}, shares 0.25 each → H = −4·0.25·ln0.25 = ln4 = 1.3863; N_eff = 4.0 (would-be values; v0.2 omits — GAP-2); return gaps all [4]; repeats []; 2020–2025 predecessor claims CONFLICT ×6 + MATCH 2019 + OUTSIDE 2018 — preserved. Boundary: sequence ww(2018) ? (2019 unknown) ww(2020) → adjacency broken → repeat UNKNOWN, gap 2 with exact=false.
### 10.13 Verdict — **CONFIRMED** (formulas exact, verified; emission subset noted as implementation gap, not math defect).

---

## SIGNAL 11 · `MEM_B_DISEASE`

### 10.1 Purpose
Disease memory with strict epistemics: raw event identity vs canonical pathogen identity; host relation; scouting coverage as the right to say "not observed"; zero vs missing semantics; incidence ≠ severity ≠ source-native star; within-season summary without event loss; positive seasons; recurrence; three denominators; recency; spatial/diagnostic status; lab detection; modelled/proxy pressure never called observed. RETIRED: `meanStar≥3 AND share≥40 %`.

### 10.2–10.4 Inputs, validation, construction
Observation event: raw label + canonical harmful_object join (ambiguity policy — raw name is not a key), crop context, date/phase, carrier (incidence %, severity, source star 0–3 ГОСПОДАРСТВО-ПІЛОТ scale), spatial scope, diagnostic status, observer/source. Scouting event carrier (full schema §9.2: purpose, target scope, spatial design W/X/Z/transect/…, stops, plants assessed, parts, canopy layers, coverage, method). Semantics ladder: `OBSERVED` (positive record) → `RECURRENT_OBSERVED` = ≥2 distinct calendar **host** seasons with positive evidence for same canonical disease (PARAM[DIS-01]; factual memory, NOT high-pressure force) → `NOT_OBSERVED_WITH_COVERAGE` only when host relevant + scouting occurred + design/coverage adequate for that object (negative-evidence gate; bare zero or missing row = `NO_POSITIVE_RECORD`, which yields NO force in either direction) → `UNKNOWN`. Three denominators, all kept: calendar positive share = positive calendar years / calendar years; host positive share = positive host years / known host years; covered-host positive share = positive covered host years / covered host years (+ coverage = covered/known host years). Within-season summary method UNKNOWN → retain events (no collapse). Recency: dates preserved; NO universal decay (PARAM.DIS.RECENCY_DECAY = NONE). Modelled/proxy pressure legal, labelled, may reach VERY_STRONG contextual tension, never observed, never default hard BLOCK.

### 10.5–10.8
Ledger DIS-01…08 per registry. REAL — **REAL_PARTIAL**: 21/21 `PARTIAL_SOURCE_NATIVE_RECORD_MEMORY`; source-native stars preserved (903 positive / 105 zero across biology; 18 unique disease labels), zero≠negative (no coverage), recurrence eligible only as calendar-fact where identity holds; no incidence/severity invented from stars — conforms.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_B_D_01` (zero + documented coverage → NOT_OBSERVED_WITH_COVERAGE; bare zero cannot).
### 10.10 Lineage: `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` (S23/S24 — host continuity + observation + model = one object-specific voice; observations validate model, no count-boost); mechanisms 57–61.
### 10.11–10.12: worked (REAL pattern): Септоріоз stars {2021:2★, 2024:3★} on wheat host seasons {2018,2022,…} — wait, host seasons are the crop's; with wheat seasons 2018/2022 only and stars recorded on those hosts → recurrence requires 2 positive host seasons of same canonical object → if both wheat seasons positive → RECURRENT_OBSERVED (fact). Denominators: calendar share 2/8; host share 2/2; covered share UNKNOWN (no scouting coverage in substrate). Failure: star 0 in 2019 → `ZERO_STAR_RECORD`, not negative evidence; missing 2020 row → NO_POSITIVE_RECORD.
### 10.13 Verdict — **CONFIRMED** for target math (formulas exact, semantics closed); emission on REAL is source-native subset by design; summary-method and coverage parameters lawfully UNKNOWN.

---

## SIGNAL 12 · `MEM_B_PEST`

### 10.1 Purpose & construction (delta vs S11)
Same epistemic spine as S11 plus: life stage vocabulary + stage provenance (larva vs adult are different agronomic facts); sampling method/unit identity (sweep, plant/stem/ear, soil); trap layer — trap identity, lure identity/expiry, operability, exposure normalization (per trap-day UNKNOWN until bound), `TRAP_NEGATIVE` gate: zero valid only with operable trap + valid lure/exposure + known window, else `TRAP_ZERO_INVALID/UNKNOWN`; trap detection ≠ crop infestation; injury observation + attribution gate (`INJURY_OBSERVED_CAUSE_UNKNOWN` when cause unresolved); recurrence = ≥2 relevant seasons with comparable organism/life-stage/carrier (scope retained); beneficials recorded separately, arithmetic subtraction FORBIDDEN; economic/action thresholds are external versioned Layer-2 records (pest×crop×phase×stage×method×unit×conditions×authority×region×version) — never persistent field states; memory alone → no treatment gate.

### 10.5–10.8
Ledger PST-01…08 per registry. REAL — **REAL_PARTIAL**: 21/21 source-native record memory; 14 unique pest labels; Вовчок correctly rerouted out (see S13); stars preserved; no thresholds applied.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_B_P_01` (trap zero interpretable only with operability+exposure proven).
### 10.10 Lineage: `FFL_PEST_MIGRATION` (S25 trap+model one lineage), `FFL_PEST_DAMAGE_EVENT` (S26 cause+injury one damage mechanism), `FFL_BIOLOGICAL_CONTROL` (S43 distinct, no cancellation), `FFL_BIOLOGICAL_OBJECT_PERSISTENCE`; mechanisms 62–67.
### 10.11–10.12: worked (MODEL_TEST): pheromone trap, lure valid 28 d, exposure 7 trap-days, catch 0, window matches flight → valid negative for adult flight (that window only) — not "no larvae in soil". Failure: same trap, lure expired → TRAP_ZERO_INVALID; дротяники star 2★ (2019) + injury "зріджені сходи" same season → attribution required before one damage voice; star alone stays record.
### 10.13 Verdict — **CONFIRMED** structurally; sampling/trap normalization parameters lawfully UNKNOWN.

---

## SIGNAL 13 · `MEM_B_WEED`

### 10.1 Purpose & construction (delta vs S11/S12)
Weed biological identity ≠ agronomic role (volunteer crop role; parasitic role — Broomrape/Вовчок is agronomically weed-routed even when source category says PEST: routing rule verified on REAL, 18 records). Carriers kept distinct: emerged density, cover, frequency, patch area/mapping, seed set, seed-return evidence, seedbank sampling/extraction/assay, seedbank proxy/model (UNKNOWN model → SEEDBANK_UNKNOWN; emerged plants never directly converted), perennial propagule evidence, persistence-mode mapping. Zero semantics: zero emergence ≠ zero seedbank; any zero needs method/coverage scope. Recurrence = ≥2 relevant seasons, canonical identity + comparable carrier, no universal severity threshold. Post-treatment survival: evidence requiring linked application/exposure/identity/context; NOT resistance by itself; governed hand-off to MEM_C (WED-M28/29 → NEXT_MECHANISM_REGISTRY). Cohort/emergence-timing rule UNKNOWN → no cohort claim.

### 10.5–10.8
Ledger WED-01…06 per registry. REAL — **REAL_PARTIAL**: 21/21; 8 unique weed labels + Вовчок(+18 rerouted); stars preserved; per-field broomrape corrections verified against dataset audit (21/21 match CSV).
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_B_W_01` (broomrape→WEED despite source PEST).
### 10.10 Lineage: `FFL_WEED_POPULATION_PERSISTENCE` (S27/S28), `FFL_VOLUNTEER_GENERATION` (S29), `FFL_WEED_RESISTANCE_EVIDENCE` (S30/S31 with MEM_C), `FFL_BIOLOGICAL_OBJECT_PERSISTENCE` (parasitic host pressure); mechanisms 68–75.
### 10.11–10.12: worked: Вовчок star 3★ on sunflower 2023 → canonical Orobanche, role PARASITIC_WEED, host=sunflower; host-continuity context from MEM_A (sunflower 2019/2023) feeds mechanism 73 as ONE voice. Failure: berezka absent in 2024 walk with EDGE_ONLY design → zero not field-negative; ALS survivor patch without linked application record → survival event held, resistance hand-off blocked (missing causal carrier).
### 10.13 Verdict — **CONFIRMED** structurally; seedbank/cohort models lawfully UNKNOWN.

---

## SIGNAL 14 · `MEM_C_HERBICIDE_MOA_LEGACY`

### 10.1 Purpose
Three causal worlds, never one severity: EXPOSURE/SELECTION (evolutionary), CARRYOVER/PLANT-BACK (residual chemistry), RESISTANCE EVIDENCE (population claim). Identity hierarchy: application event (primary atom) → product (container) → composition → active ingredient (agronomic atom) → HRAC/MoA (versioned classification). One application never becomes product+AI+MoA = three votes (S32).

### 10.2–10.4 Inputs & construction
Application event: year(+date when available), product raw, AI assertion raw, MoA raw, rate, treated geometry, source; identity authority recorded (ГОСПОДАРСТВО-ПІЛОТ: `SOURCE_ASSERTION__PRODUCT_COMPOSITION_NOT_ADJUDICATED`). Legacy→HRAC-2020 crosswalk (versioned subset, raw retained): `A→1; B→2; O→4; C1/C2→5; F1→12; K3→15; F2→27`; unresolved token → preserve raw + identity conflict, never guessed. Three exposure counts kept separate: `applications_count` (2 sprays same AI same season = 2); `ai_seasons_exposed` (same = 1); `moa_seasons` (two ALS AIs same season = 1 HRAC-2 season). Mixtures: HRAC 2+27 product = AI-A exposure + AI-B exposure + MoA-2 + MoA-27 records; same-group mixture = 2 AI exposures, 1 group lineage; averaging (2+27→14.5) and diversity bonus FORBIDDEN. Consecutive-run derivation on season-presence vector. Repeated-selection marker: `PARAM.MEMC.REPEATED_MOA_SEASONS@v1 = 3` seasons presence (PROVISIONAL_LOCAL; descriptive marker, `does_not_establish: RESISTANCE / CROSS_RESISTANCE / PRODUCT_FAILURE`). Carryover readiness: requires exact AI + application date + rate + soil/context + weather + candidate + accepted source rule → any missing → **HOLD** (missing date may still allow season-presence selection memory — the accepted asymmetric rule). `carryoverRaw` (Середній/Високий…) = source-native label only, never a computed verdict. Group fallback: only via explicit governed fallback, weaker authority, no hard block by default. Mixture carryover noncompensatory (safest-AI never dilutes strictest constraint). `NO_SOIL_RESIDUE` never erases selection history. Resistance: suspicion (survival+selection+context) vs expert-declared vs bioassay vs molecular — separate rungs; cross-resistance never automatic; confirmed resistance may EXTREME/BLOCK only the affected current option (gate-eligibility rule); verified legal plant-back may BLOCK the affected candidate only.

### 10.5–10.8
Ledger MEMC-01…11 per registry. REAL — **REAL_PARTIAL** (verified): 336 exposure records; 16 products / 15 AI assertions / 8 MoA labels; per-field HRAC-2 season counts reproduce CSV 21/21 (range 3–8); `3+` marker on 21/21 as PROVISIONAL_LOCAL selection marker; carryover HOLD 21/21 with named missing {application_date, application_rate, treated_geometry, accepted_ai_specific_rule} + raw labels preserved; unresolved crosswalk tokens: none on field 01 (spot), dataset-level list empty↔raw retained where applicable; resistance_evidence absent → no resistance claims.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_C_01` (3 ALS seasons = exposure memory only), `SYN_MEM_C_02` (confirmed resistance needs scoped test; no auto cross-resistance), `SYN_MEM_C_03` (complete exact inputs may create candidate-specific gate), `SYN_FIREWALL_01` (price cannot change validity).
### 10.10 Lineage: `FFL_HERBICIDE_APPLICATION_EXPOSURE` (S32), `FFL_WEED_RESISTANCE_EVIDENCE` (S30/S31 — selection history feeds one resistance mechanism, no replay), `FFL_CARRYOVER_PLANTBACK` (S33 distinct-mechanism-shared-event: selection and carryover are two lawful voices from one application, no third; S34 model consumes pH/OM/weather → inputs never re-enter).
### 10.11–10.12: REAL worked (field 01, 2018): Гроділ Максі (B→2) + Алістер Гранд (B→2, F1→12) → applications 2; AI-seasons: амідосульфурон 1, мезосульфурон 1 (two products, one AI-season for мезосульфурон), дифлуфенікан 1; MoA-seasons: HRAC-2 = 1, HRAC-12 = 1. Field totals: HRAC-2 seasons = 6 → marker active. Carryover for сандидат soybean 2026: date null → HOLD (exact), source label "Високий (2021)" displayed as raw claim. Failure vectors: token "Z" unmapped → raw preserved + conflict, no guess; same-season double ALS → still 1 MoA-season (no inflation); attempt to read 6 seasons as resistance → prohibited_inferences fires.
### 10.13 Verdict — **CONFIRMED** (all active math exact and verified; carryover/cross-resistance lawfully HOLD until bindings; crosswalk explicitly versioned and Foundation-join-pending).

---

## SIGNAL 15 · `MEM_D_YIELD_PERFORMANCE`

### 10.1 Purpose
Historical relative outcome memory; never prediction, never composite score. Separately stored: annual inclusive relative index per season, inclusive-vs-leave-one-out diagnostics, general index, crop-specific indices, CV_RAW & CV_INDEX per crop, observed extremes (never floor/ceiling), Tukey hinges, local anchors, midrank + 5-group ordinal display, joint year-cluster bootstrap CI, reference separation, rank interval, separation-confidence bands, maturity ladders, Field Rating firewall, historical-stress interface (HOLD).

### 10.2–10.4 Formulas (exact; verified)
Annual index = `Yield(field,crop,year) / unweighted inclusive median of eligible same-crop×same-year×same-farm peers` (invalid/zero denominator → UNKNOWN); leave-one-out median + `inclusive_minus_loo_index` required diagnostics; peer-support maturity ladder n=1 SELF_ONLY_HOLD / 2–3 VERY_WEAK / 4 PROVISIONAL / ≥5 SUPPORTED. General index = median of valid annual indices (equal season weight); crop index = median of that crop's annual indices with crop ladder (1 SINGLE / 2 EXPLORATORY / 3–4 PROVISIONAL / ≥5 SUPPORTED). CV = sample SD/mean (n−1), separately raw & index, per crop (all-crop raw CV explicitly not meaningful — v0.2 encodes `CROP_MIXED_RAW_CV_IS_NOT_MEANINGFUL`); variability ladder 0–1 UNRESOLVED / 2 EXPLORATORY_TWO_POINT / 3–4 PROVISIONAL / ≥5 SUPPORTED. Observed extremes = min/max valid annual indices with year/crop/obs-ID/quality/event context; names OBSERVED_MIN/MAX_INDEX only. Tukey hinges (odd n: overall median included in both halves; n≥5) → Q1,Q3,IQR; anchors LOW=Q1−1.5·IQR, HIGH=Q3+1.5·IQR; point/interval position vs anchors → `WITHIN_LOCAL_REFERENCE_RANGE` etc. Legacy anchors 0.727/1.070 retained only as OWNER_LOCAL_EMPIRICAL provisional markers (contextual CAPACITY/LIMITATION reading RETIRED). Reference separation from bootstrap index CI: lower>1 ABOVE; upper<1 BELOW; includes 1 → WITHIN_REFERENCE_BAND (v0.2 label `OVERLAPS_REFERENCE`). 5-group midrank mapping: `p=(midrank−0.5)/N`, boundaries 0.20/0.40/0.60/0.80, ties midrank, `GROUP_MIN_REFERENCE_N=5`. Bootstrap: joint calendar-year cluster resampling, replicates 5000, deterministic seed = hash(method_version+reference_set_version) (v0.2 literal seed 20260825 versioned in artifact), interval parameter = **two-sided 90 % percentile**; rank interval → `rank_span_fraction=(p95−p05)/(N−1)` → separation bands ≤0.10 VERY_HIGH / ≤0.20 HIGH / ≤0.35 MODERATE / ≤0.50 LOW / >0.50 VERY_LOW. Field Rating firewall: separate source-native carrier (ГОСПОДАРСТВО-ПІЛОТ raw 1.0–10.0; legacy 20-point label); no silent ×2, no averaging, no circular validation; divergence preserved. Historical stress: classifier UNKNOWN → `HISTORICAL_STRESS_RESPONSE UNRESOLVED`, `DRY_YEAR_DELTA` not executable (v0.2 conforms: state UNRESOLVED, delta null).

### 10.8 REAL — **REAL_FULL with two divergences and one gap (mechanically established)**
Reproduced exactly: 168/168 annual inclusive indices; peer medians; 21/21 field medians; crop medians & CVs (spot maize 0.8934/0.1193/0.1866); observed extremes; p10/p90 (linear interpolation); Tukey Q1/Q3/IQR/anchors (Q3 report 1.0308 vs exact 1.03075 — half-up rounding, cosmetic); midranks incl. six-way tie at 11.5. **D-1 (DIVERGENCE):** five-group assignment of поле-пілот №17 — canonical `p=(midrank−0.5)/N` gives p=(5−0.5)/21=0.2143 → LOWER_MIDDLE_GROUP; v0.2 emitted LOWEST_RELATIVE_GROUP; the emitted 21-field partition is reproducible only under plot position `(midrank−1)/N` (поле-пілот №17 4/21=0.1905≤0.20). One field affected; display-only ordinal, no force, no score — severity M. **D-2 (DIVERGENCE):** interval width — parameter says 90 % percentile; artifact computes/labels 95 % (`index_ci_95`, `rank_ci_95`, report "95 % CI"); separation bands are calibrated to (p95−p05) 90 % span — severity M (uncertainty display), authority = registry. **GAP-1:** separation-confidence ordinal band (MEMD-M24 TARGET) not emitted in v0.2 despite rank CI being available (e.g., поле-пілот №3 span=(21−1)/20=1.00 → VERY_LOW; поле-пілот №1 (17.5−3.5)/20=0.70 → VERY_LOW; поле-пілот №2 0.45 → LOW) — the honest weak-separation story exists but is not surfaced as the contracted band.
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_D_01` (reference-set change material without point-label change), `SYN_MEM_D_02` (stress unresolved until validated classifier), `SYN_LINEAGE_01`.
### 10.10 Lineage: `FFL_HISTORICAL_ANNUAL_INDEX` (S35 all derived views one lineage), `FFL_HISTORICAL_STRESS_RESPONSE` (S36), Field Rating S37 UNKNOWN_OVERLAP (no independence claim), outcomes shared with MEM_E S38 via `FFL_OUTCOME_OBSERVATION`.
### 10.11–10.12
REAL worked (поле-пілот №17): 8 indices → median 0.9426; midrank 5; canonical p=0.2143 → **LOWER_MIDDLE_GROUP** (correction of v0.2); bootstrap index CI [0.8723, 1.1412] includes 1 → WITHIN_REFERENCE_BAND; rank CI → span → separation VERY_LOW (to be emitted). Boundary vectors: N=21 six-way tie midrank 11.5 handled ✓; p exactly 0.20 impossible at N=21 but possible elsewhere → operator pinned in GA-C12 (≤ boundary belongs to lower group, matching CORE_B "≤p20" convention). Failure: peer group n=1 → SELF_ONLY_HOLD, index UNKNOWN; missing crop identity → observation excluded with named reason.
### 10.13 Verdict — **DIVERGENT (bounded)**: target mathematics CONFIRMED and fully executable; two artifact-level divergences (D-1 grouping convention on one field; D-2 interval width) + one emission gap (separation band). Authority: Method/Parameter Registry over ГОСПОДАРСТВО-ПІЛОТ artifact → corrections defined in GA-C12; no agronomic-truth impact (display/uncertainty layer only), but reproducibility discipline requires the fix before Golden-Case regression is rerun.
### 10.14 Closures: GA-C12 (boundary operator ≤ + regenerate поле-пілот №17 → LOWER_MIDDLE; align interval to 90 % percentile p05–p95 or version-bump the parameter to 95 with recalibrated separation bands — Owner decision, recommendation: keep registry 90 %), GA-C13 (pin quantile estimator = linear interpolation/type-7 for p05/p95/p10/p90 — evidenced by v0.2 behavior).

---

## SIGNAL 16 · `MEM_E_MANAGEMENT_RESPONSE`

### 10.1 Purpose
Causal response memory, not action history. A response claim must name: causal question, intervention identity, comparator/counterfactual, assignment, actual exposure/compliance, experimental unit, design (controlled strip / paired strip / split-field / repeated comparable context / matched quasi-experiment / DiD / target-trial emulation), confounders, effect modifiers, outcome quality, effect estimate, uncertainty, materiality. Ordinary annual history = ASSOCIATION_ONLY → `UNRESOLVED_CONFOUNDED` (legal indefinitely; no farm is forced to run trials). Bundled intervention → bundle response only, no component attribution. Expert knowledge = `DECLARED_MANAGEMENT_RESPONSE`, separate from confirmed.

### 10.2–10.4 Rules (all governance-exact)
NO universal MIN_N (design-specific support; insufficient → UNRESOLVED_CONFOUNDED). Buffer/interference contract UNKNOWN → causal claim weakened/HOLD for strip designs. Yield-quality gate UNKNOWN → no causal yield response until bound. `NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION` only when estimate precision sufficient vs explicit MAID; `p>0.05` alone NEVER becomes "no response" (FORBIDDEN). Context-similarity rule UNKNOWN → quasi designs stay ASSOCIATION_ONLY. Shared outcome lineage: outcomes reused from MEM_D = one lineage; missing lineage → HOLD implementation acceptance. Force ceilings: valid local randomized response matching current context → STRONG/VERY_STRONG inside its task; declared/association → never hard-BLOCK.

### 10.5–10.8
Ledger MRE-01…09 per registry. REAL — **REAL_HOLD by design**: 21/21 `UNRESOLVED_CONFOUNDED` — the correct verdict for ordinary annual history; no comparator design exists in substrate (`management_comparator_design_available=false`).
### 10.9 MODEL_TEST — **MODEL_TEST_VALID**: `SYN_MEM_E_01` (paired replicated treatment + named comparator → causal response memory), `SYN_MEM_E_02` (bundle → bundle-only attribution), `SYN_LINEAGE_01` (same yield feeds MEM_D and MEM_E as one carrier).
### 10.10 Lineage: `FFL_MANAGEMENT_RESPONSE_CAUSAL_CONTRAST` + `FFL_OUTCOME_OBSERVATION` (S38–S40); mechanisms 85–90 (router 90 governance-only).
### 10.11–10.12: MODEL_TEST worked: paired strips ±N40, 6 pairs, buffer declared, yield-monitor quality bound, Δ=+0.42 t/ha, 90 % CI [0.15, 0.69], MAID=0.3 → CONFIRMED_LOCAL_RESPONSE (positive, material) with context envelope. Failure vectors: 2019 "більше N → більше врожай" across years → confounded (year/weather) → ASSOCIATION_ONLY; Δ=0.1, CI [−0.4, 0.6], MAID=0.3 → cannot claim no-response (precision insufficient); MAID absent → claim gate closed.
### 10.13 Verdict — **CONFIRMED** (governance-complete; all numeric slots lawfully design-specific/UNKNOWN with correct HOLD behavior).

# PART 4 — CONSOLIDATED PARAMETER LEDGER

Authority note: the accepted `METHOD_PARAMETER_REGISTRY` is itself the canonical machine-readable ledger (371 methods, per-signal parameter tables, Unresolved Register, Retired/Forbidden Register). This Part does three audit jobs on top of it: (A) confirms every load-bearing number/formula in the 16 contracts has a registry row (census cross-check PASS: no numeric threshold found in any contract §5–§7/§12 that lacks a `PARAM.*@v1` binding; the eight Signal-01 assembly IDs are identifier-only normalizations, verified semantically identical to contract text); (B) reproduces the **active** numeric parameters verbatim with status; (C) flags the three places where a printed value needs an operator/precision pin (closures in Part 6). Rows marked ✔ were additionally verified against ГОСПОДАРСТВО-ПІЛОТ v0.2 behavior.

## 4.1 Active numeric parameters (CANONICAL unless stated)

| ID | Value / rule (exact) | Unit | Status · Source-of-authority | Fail behavior |
|---|---|---|---|---|
| PARAM.COREA.PARTICLE_FRACTION_CLOSURE@v1 ✔ | 98 ≤ sand+silt+clay ≤ 102 | % | PROVISIONAL_LOCAL · Owner contract | outside → PARTICLE_SIZE_CONFLICT; no USDA class |
| PARAM.COREA.THIRD_FRACTION_DERIVATION@v1 | missing = 100 − k1 − k2 (exactly one missing, two valid same basis) | % | TARGET_FORMULA | else UNKNOWN/CONFLICT; derived origin=DERIVED |
| PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1 | Sands/loamy sands I<1.60 A=1.69 R>1.80 · Sandy loams/loams I<1.40 A=1.63 R>1.80 · Sandy clay loams/loams/clay loams I<1.40 A=1.60 R>1.75 · Silts/silt loams I<1.30 A=1.60 R>1.75 · Silt loams/silty clay loams I<1.40 A=1.55 R>1.65 · Sandy clays/silty clays/some clay loams 35–45 % clay I<1.10 A=1.49 R>1.58 · Clays >45 % I<1.10 A=1.39 R>1.47 | g/cm³ | PROVISIONAL_REFERENCE · USDA-NRCS screening (Jones 1983; NRCS 2001/2008) | class/method/layer conflict → BD_METHOD_OR_DOMAIN_REVIEW/UNKNOWN. **Ambiguity inherited from source: "loams", "silt loams", "clay loams" each appear in two rows → GA-C02 pins one row per USDA class** |
| PARAM.COREA.MINERAL_PARTICLE_DENSITY@v1 | 2.65 | g/cm³ | DOMAIN_LIMITED reference assumption | organic/conflicted → TOTAL_POROSITY_NOT_ESTABLISHED |
| PARAM.COREA.BD_FORCE_SEGMENTS@v1 | BD≤I MINIMAL; I<BD≤I+0.5(A−I) VERY_WEAK; …<A WEAK; A≤BD≤A+⅓(R−A) MODERATE; +⅓..⅔ STRONG; ..R VERY_STRONG; >R EXTREME | 7-Force | PROVISIONAL_LOCAL · Owner mapping (contextual only) | conflicted/low-conf BD → no hard gate |
| PARAM.COREA.PENETRATION_ANCHORS@v1 | <0.8 MINIMAL; 0.8–2.0 WEAK…STRONG (calibration slot); 2.0–3.0 VERY_STRONG; >3.0 EXTREME | MPa | PROVISIONAL_REFERENCE_LOCAL (Bengough 2011 review anchors) | no moisture/comparability → NOT_COMPARABLE. **Open band default → GA-C03** |
| PARAM.COREA.CRUSTING_EVIDENCE_LADDER@v1 | proxy MINIMAL…MODERATE; 1 relevant obs STRONG; recurrent VERY_STRONG; recurrent+verified stand loss EXTREME | ladder | PROVISIONAL_LOCAL | no evidence → UNKNOWN |
| PARAM.COREA.PROXY_FORCE_CEILING@v1 | proxy-only carrier → max MODERATE; EXTREME never auto-BLOCK; hard gate needs separate gate contract | ceiling | TARGET_RULE | proxy/conflicted → no gate |
| PARAM.COREB.DIRECT_AWC_FORMULA@v1 | AWC_vv=θFC−θPWP; AWC_mm=AWC_vv×thickness_mm | vv; mm | TARGET_FORMULA | mixed basis → STORAGE_UNKNOWN/CONFLICT |
| PARAM.COREB.SR_DOMAIN_GUARD@v1 ✔(NOT_RUN path) | OM≤8; 1.0≤BD≤1.8; clay≤60; sand≤95; assignment acceptable | %, g/cm³ | PROVISIONAL_LOCAL | fail → OUT_OF_DOMAIN; canonical AWC=null; OM=8 only SENSITIVITY_ONLY |
| PARAM.COREB.SR_COEFFICIENT_SET@v1 ✔ | SOURCE_EQUATION_SET_REQUIRED (family θ1500,θ33=f(sand,clay,OM)) | set | **HOLD** — reconstruction from memory/legacy forbidden | CB-M02 not production-authorized (v0.2: NOT_RUN) → GA-C04 supplies audited source equations for Owner binding |
| PARAM.COREB.PTF_PHYSICAL_ORDERING@v1 | 0≤θPWP≤θFC≤θS≤compatible porosity | vv | TARGET_GUARD (no tolerance authorized) | violation → MODEL_PHYSICAL_CONFLICT; reject not clip |
| PARAM.COREB.RELATIVE_GROUP_BOUNDARIES@v1 | ≤p20 / >p20..p40 / >p40..p60 / >p60..p80 / >p80 | percentile | PROVISIONAL_LOCAL | mixed carriers → UNKNOWN_NOT_COMPARABLE |
| PARAM.PH.H2O_REACTION_CLASSES@v1 | 11 NRCS bands (<3.5 … >9.0, exact table in S03 §10.4) | pH(H₂O) | REFERENCE · USDA-NRCS | KCl/unknown method → do not apply |
| PARAM.PH.ACID_CONTEXT_PRIOR@v1 | ≥6.1 MINIMAL/INACTIVE; 5.6–6.0 VERY_WEAK–WEAK; 5.1–5.5 MODERATE; 4.5–5.0 STRONG–VERY_STRONG; <4.5 VERY_STRONG–EXTREME | prior | PROVISIONAL_REFERENCE · contextual only, no pH-only gate | missing crop/Al/context → UNKNOWN_ACTIVATION |
| PARAM.PH.ALKALINE_CONTEXT_PRIOR@v1 | ≤7.3 INACTIVE/MINIMAL; 7.4–7.8 WEAK–MODERATE; 7.9–8.4 MODERATE–STRONG; >8.4 STRONG follow-up | prior | PROVISIONAL_REFERENCE | no sodicity/deficiency diagnosis |
| PARAM.BS.TOTAL_BASE_SATURATION_FORMULA@v1 | Σ(exch. base cations)/compatible CEC ×100 | % | TARGET_FORMULA | else TOTAL_BASE_SATURATION_NOT_DERIVED |
| PARAM.BS.ESP_THRESHOLDS@v1 | <15 BELOW_GENERAL_SODIC (MINIMAL/WEAK prior); 15–30 ELEVATED (MODERATE); 30–50 HIGH (STRONG); 50–70 VERY_HIGH (VERY_STRONG); >70 EXTREME | %ESP | PROVISIONAL_REFERENCE · FAO/Richards + Owner | unknown denominator → NA_SHARE_SOURCE_REPORTED; no ESP class; <15 ≠ SAFE. Edge pin GA-C08 |
| PARAM.OM.RELATIVE_GROUP_BOUNDARIES@v1 | p20/p40/p60/p80 within same analyte/method/depth cohort | percentile | PROVISIONAL_LOCAL | incomparable → no group |
| PARAM.OM.TREND_EVIDENCE@v1 | ≥3 comparable obs; same analyte/method/calibration/depth/scope; sufficient span; Δ > method+sampling repeatability | rule | PARTIAL_EXPLICIT | <3 or unresolved → pair delta only; trend UNKNOWN |
| PARAM.OM.WATER_MAPPING@v1 | COARSE: VL VERY_STRONG_CONTRA · L STRONG_CONTRA · M NEUTRAL · H STRONG_PRO · VH VERY_STRONG_PRO / MEDIUM: STRONG_C · MODERATE_C · NEUTRAL · MODERATE_P · STRONG_P / FINE: MODERATE_C · WEAK_C · NEUTRAL · WEAK_P · MODERATE_P | ordinal influence | PROVISIONAL_LOCAL@OM_WATER_V1 · Owner (no mm/%) | incomparable group / PTF already consumed OM → UNKNOWN / suppress duplicate |
| PARAM.NUT.P_BRAY_LOW@v1 | <10 → LOW; ≥10 → NOT_LOW | mg/kg | PROVISIONAL_LOCAL · project reference | Bray N/A → UNKNOWN_BY_METHOD |
| PARAM.NUT.P_BRAY_APPLICABILITY@v1 | acid–neutral, non-calcareous; ~pH 7.3+/carbonates → NOT_APPLICABLE/REVIEW | rule | PROVISIONAL_REFERENCE (ISU/UMN guidance) | fail → P UNKNOWN_BY_METHOD |
| PARAM.NUT.P_OLSEN_LOW@v1 | <8 → LOW (0–7 low reference) | mg/kg=ppm (soil) | PROVISIONAL_REFERENCE · **NOT ACTIVE FOR ГОСПОДАРСТВО-ПІЛОТ** (Olsen channel defect) | anomalous/conflicted → UNKNOWN/HOLD |
| PARAM.NUT.K_NH4AC_LOW@v1 | ≤100 → LOW | mg/kg | PROVISIONAL_REFERENCE_LOCAL | method/handling unknown → UNKNOWN_BY_METHOD |
| PARAM.NUT.MG_NH4AC_LOW@v1 | ≤50 → LOW | mg/kg | PROVISIONAL_REFERENCE | BS-share Mg or unknown method → UNKNOWN_BY_METHOD |
| PARAM.NUT.ZN_DTPA_REFERENCE_BANDS@v1 | 0.00–0.50 LOW; 0.51–0.75 MARGINAL; ≥0.76 NOT_LOW_REFERENCE | mg/kg | PROVISIONAL_REFERENCE | precision pin GA-C10 (0.505 case) |
| PARAM.NUT.{P,K,ZN}_FORCE_PRIOR@v1 | see S06 §10.4 (STRONG/VERY_STRONG with calibration; MODERATE ceilings; NOT_LOW → INACTIVE/MINIMAL never SUPPORT) | prior | PROVISIONAL_REFERENCE_LOCAL · CONTEXTUAL_ONLY__NO_RATE | missing binding → UNKNOWN_ACTIVATION |
| PARAM.NUT.NOT_LOW_SEMANTICS@v1 | NOT_LOW is neutral; never adequacy/capacity/support | rule | TARGET_RULE · NO_POSITIVE_FORCE | — |
| PARAM.REL.ROBUST_ELEVATION_RANGE@v1 | p95 − p05 (raw min/max retained) | m | TARGET_FORMULA | missing quantiles → UNKNOWN |
| PARAM.REL.SLOPE_SUMMARY_QUANTILES@v1 | store p25/p50/p75/p90/p95/max_qc; area_share_gt_X only with versioned X | %/share | TARGET_RULE | no single mean-slope verdict |
| PARAM.REL.ASPECT_FLAT_THRESHOLD@v1 | slope <1 % → ASPECT_INACTIVE_OR_UNSTABLE | % | PROVISIONAL_LOCAL (processing only) | sensitivity test required |
| PARAM.REL.ASPECT_SUMMARY@v1 | circular histogram 8/16 versioned bins; dominant; concentration; slope-weighted; flat share; never degree mean | — | PROVISIONAL_LOCAL | incomparable → UNKNOWN |
| PARAM.REL.TPI_LOCAL/LANDSCAPE@v1 | radii ≈90 m / ≈300 m; TPI=cell−neighborhood mean; physical radius preserved | m | PROVISIONAL_LOCAL (GLO-30) | scale missing → no state |
| PARAM.REL.TWI_ALGORITHM@v1 | TWI=ln(a/tanβ); routing/conditioning/resolution binding required | formula+binding | PARTIAL_EXPLICIT | incomplete → proxy unavailable |
| PARAM.REL.EVIDENCE_FORCE_CEILINGS@v1 | declared→≤MODERATE; Standard DEM proxy→≤STRONG,no gate; Premium RTK→may VERY_STRONG; EXTREME/BLOCK only via safety/legal/impossibility/validated gate | ceilings | TARGET_RULE | geometry alone never auto-BLOCK |
| PARAM.OPE.EVIDENCE_FORCE_CEILINGS@v1 | proxy→≤MODERATE; declared→≤STRONG default; recurrent observed→STRONG/VERY_STRONG; confirmed impossibility→EXTREME/BLOCK matching operation only | ceilings | TARGET_RULE | missing attribution → UNKNOWN |
| PARAM.ROT.WINDOWS@v1 ✔ | ROLLING_8_CALENDAR_YEARS + FULL_AVAILABLE_HISTORY (ГОСПОДАРСТВО-ПІЛОТ 2018–2025) | yr | TARGET_RULE | unknown years explicit |
| PARAM.ROT.KNOWN_SHARE@v1 ✔ | p=count/known slots; lower_bound=count/all; unknown_share | share | TARGET_FORMULA | zero denom → UNKNOWN |
| PARAM.ROT.SHANNON@v1 / EFFECTIVE_NUMBER@v1 | H=−Σp lnp (nats, known slots); N_eff=e^H; 1 category→H=0,N=1 | nats/# | TARGET_FORMULA | no slots → UNKNOWN |
| PARAM.ROT.ADJACENT_REPEAT@v1 ✔ | adjacent known slots only; unknown breaks exactness | count | TARGET_RULE | unknown adjacency → UNKNOWN |
| PARAM.ROT.RETURN_INTERVAL@v1 ✔ | endpoint calendar gap; exact iff all intervening slots known & entity-free; else censored (unknown_years_inside) | yr | TARGET_RULE | unknown slot → censored |
| PARAM.DIS.RECURRENCE@v1 | ≥2 distinct positive host seasons, same canonical disease | seasons | TARGET_RULE (fact-memory only) | identity/coverage unresolved → UNKNOWN |
| PARAM.DIS.{CALENDAR,HOST,COVERED_HOST}_POSITIVE_SHARE@v1 | positives/denominator, three denominators kept | share | TARGET_FORMULA | missing denom → UNKNOWN |
| PARAM.DIS.RECENCY_DECAY@v1 | NONE universal | — | NOT_AUTHORIZED | preserve dates |
| PARAM.PST.DIRECT_RECURRENCE@v1 | ≥2 comparable seasons (organism+stage+carrier) | seasons | PROVISIONAL_RULE | incomparable → UNKNOWN |
| PARAM.PST.TRAP_NEGATIVE@v1 | zero valid only with operable trap + valid lure/exposure + known window | gate | TARGET_RULE | else TRAP_ZERO_INVALID/UNKNOWN |
| PARAM.PST.BENEFICIAL_SUBTRACTION@v1 | FORBIDDEN | — | NO_SCORE | — |
| PARAM.WED.RECURRENCE@v1 / ZERO_SEMANTICS@v1 / POST_TREATMENT_SURVIVAL@v1 | ≥2 seasons comparable carrier · zero emergence ≠ zero seedbank · survival needs linked application/exposure/identity/context, not resistance | rules | TARGET/PROVISIONAL | UNKNOWN / hand-off only |
| PARAM.MEMC.REPEATED_MOA_SEASONS@v1 ✔ | 3 seasons presence | seasons | PROVISIONAL_LOCAL · descriptor, NOT_RESISTANCE | coverage incomplete → lowered/UNKNOWN |
| PARAM.MEMC.SEASON_PRESENCE@v1 ✔ | 1 AI/MoA presence per season; app-count separate | binary | TARGET_RULE | identity conflict → no silent presence |
| PARAM.MEMC.LEGACY_HRAC_CROSSWALK@v1 ✔ | A→1;B→2;O→4;C1/C2→5;F1→12;K3→15;F2→27 (HRAC_2020; ГОСПОДАРСТВО-ПІЛОТ subset; raw retained) | map | PROVISIONAL__FOUNDATION_JOIN_PENDING | unresolved token → raw+conflict |
| PARAM.MEMC.CARRYOVER_INPUT_READINESS@v1 ✔ | exact AI+date+rate+soil/context+weather+candidate+source rule | gate | TARGET_RULE | missing → **CARRYOVER HOLD** (selection memory may remain) |
| PARAM.MEMD.ANNUAL_INDEX@v1 ✔ | yield / unweighted inclusive same-crop×year×farm peer median | idx | TARGET_FORMULA | zero/invalid denom → UNKNOWN |
| PARAM.MEMD.INCLUSIVE_REFERENCE@v1 ✔ | inclusive canonical; LOO + delta = required diagnostics | policy | TARGET_RULE | sensitivity lowers confidence only |
| PARAM.MEMD.GENERAL/CROP_INDEX@v1 ✔ | medians (equal season weight) | idx | TARGET_FORMULA | none valid → UNKNOWN |
| PARAM.MEMD.CV@v1 ✔ | sample SD/mean (n−1), raw & index, per crop; n≥2 nonzero mean | frac | TARGET_FORMULA | else unresolved |
| PARAM.MEMD.HINGES@v1 ✔ | Tukey (odd n: median in both halves); n≥5 | idx | PROVISIONAL_LOCAL | n<5 → unresolved |
| PARAM.MEMD.ANCHOR_LOW/HIGH@v1 | 0.727 / 1.070 | idx | OWNER_LOCAL_EMPIRICAL provisional (contextual reading RETIRED) | crossing anchor blocks strong claim |
| PARAM.MEMD.GROUP_BOUNDARIES@v1 ✔ | 0.20/0.40/0.60/0.80; p=(midrank−0.5)/N; ties midrank; N≥5 | pos | PROVISIONAL_LOCAL · **operator pin + one-field artifact divergence → GA-C12 (D-1)** | N<5 → group unresolved |
| PARAM.MEMD.BOOTSTRAP_REPLICATES/INTERVAL/SEED@v1 ✔ | 5000 · **two-sided 90 % percentile** · deterministic hash(method+refset) | — | PROVISIONAL_LOCAL/TARGET | **artifact used 95 % → GA-C12 (D-2)** |
| PARAM.MEMD.REFERENCE_SEPARATION@v1 ✔ | lb>1 ABOVE; ub<1 BELOW; incl.1 WITHIN | idx CI | TARGET_RULE | unknown CI → UNKNOWN |
| PARAM.MEMD.SEPARATION_SPANS@v1 | (p95−p05)/(N−1): ≤.10 VH; ≤.20 H; ≤.35 M; ≤.50 L; >.50 VL | frac | PROVISIONAL_LOCAL · **not emitted in v0.2 → GAP-1** | unknown CI → UNKNOWN |
| PARAM.MEMD.HISTORY/CROP/VARIABILITY/STRESS/GROUP_MIN/PEER/HINGE ladders ✔ | as quoted in S15 §10.2 (support 5; crop 1/2/3–4/5; var 2-point; stress 2/3/4 per class; group N≥5; peer 1/2–3/4/5; hinge 5) | n | PROVISIONAL_LOCAL (retire generic MIN_OBS=2 etc.) | explicit n; no promotion |
| PARAM.MEMD.FIELD_RATING_FIREWALL@v1 ✔ | source-native raw 1.0–10.0 vs legacy 20-pt label; no ×2/averaging/circular validation; divergence preserved | contract | TARGET_RULE | conflict → preserve/HOLD |
| PARAM.MRE.NO_MATERIAL_RESPONSE@v1 | precision vs explicit MAID required; p>0.05 alone insufficient | gate | TARGET_RULE | else no claim |
| PARAM.MRE.DECLARED_RESPONSE@v1 / SHARED_OUTCOME_LINEAGE@v1 | DECLARED stays separate · one outcome lineage with MEM_D | rules | TARGET_RULE | missing lineage → HOLD acceptance |

## 4.2 Unresolved Load-Bearing Register — audit confirmation
All 56 rows of Registry §6 were walked; for each, the audited contract text specifies the identical stop behavior (UNKNOWN/HOLD/descriptor-only) — **no row permits a default**, and none is silently consumed by any Golden Case as if resolved. Cross-system rule confirmed: facet-specific UNKNOWN never collapses a whole signal into zero/medium/safe (verified structurally on all 336 v0.2 packages: every package carries `unknowns[]` + `prohibited_inferences[]`).

## 4.3 Retired/Forbidden Register — audit confirmation
All 27 rows verified target-inactive: none of the retired constants (3-way texture, flat 1.4/1.75, collapsed pH bands, Ca≥85/Mg<8/Na>5, BCSR, OM bands, ×1.724, slope>3 %, meanStar≥3∧40 %, MIN_OBS=2 family, INDEX_FLOOR/CEILING, anchors-as-capacity) appears as active logic in any contract §5/§6/§12, any registry TARGET row, or any v0.2 payload. Legacy folder confirms their historical provenance only.
# PART 5 — DEFECT & GAP LOG

Classes per audit prompt §6: MODEL_REQUIREMENT_DEFECT (the accepted mathematics itself demands something wrong) / DIVERGENCE (accepted artifact contradicts accepted canon) / GAP (canon defines, artifact/implementation does not yet emit) / DOC_DEFECT (text inconsistency without runtime consequence). Severity: H (could change an agronomic state/force), M (display/uncertainty layer), L (cosmetic).

**MODEL_REQUIREMENT_DEFECT count: 0.** No accepted formula, parameter, guard, or missing-data rule was found that would fabricate a value, bias toward optimism, collapse UNKNOWN into safe, or double-count a cause. The four historically identified live-runtime defects (parser drops second MoA token; disease first-record-wins; zero-star treated as negative; product/AI/MoA triple counting) are all *documented as defects inside the canon itself* with correct target behavior — they are implementation debts of the legacy runtime, not requirements of the model.

| # | Class | Sev | Where | Finding (exact) | Authority resolution | Closure |
|---|---|---|---|---|---|---|
| D-1 | DIVERGENCE | M | MEM_D five-group display, ГОСПОДАРСТВО-ПІЛОТ v0.2, field поле-пілот №17 | Canon: `p=(midrank−0.5)/N` vs boundaries .20/.40/.60/.80 → p=(5−0.5)/21=0.2143 → LOWER_MIDDLE_GROUP. Artifact emitted LOWEST_RELATIVE_GROUP; full 21-field partition (5/3/6/3/4) reproduces only under `(midrank−1)/N` (0.1905). 20/21 fields unaffected. Display-only; `decision_authority=DISPLAY_ONLY__NO_SCORE__NO_ADMISSION_AUTHORITY` holds, so no downstream state/force is touched. | Method/Parameter Registry > ГОСПОДАРСТВО-ПІЛОТ artifact (Manifest hierarchy). Artifact is the deviating object. | GA-C12: pin operator (`p ≤ boundary` → lower group), regenerate поле-пілот №17 row, add regression fixture `N=21, midrank=5`. Owner may instead version-bump the plot-position formula — Part 13 decision D-06. |
| D-2 | DIVERGENCE | M | MEM_D bootstrap interval, ГОСПОДАРСТВО-ПІЛОТ v0.2 (all 21 fields; JSON keys `index_ci_95`, `rank_ci_95`; report/CSV say "95 % CI") | Canon `PARAM.MEMD.BOOTSTRAP_INTERVAL@v1` = two-sided **90 %** percentile interval; canonical `SEPARATION_SPANS` are defined on (p95−p05), i.e., the 90 % rank span. Artifact computed 95 % intervals. Effect: intervals are systematically wider than canon; any future separation-band emission on these CIs would understate separation by construction. No point estimate, rank, anchor, or state is affected. | Registry > artifact. | GA-C12: recompute intervals at p05/p95 with the same seed/replicates (deterministic — bootstrap replicable), rename keys `index_ci_90`/`rank_ci_90`; or Owner version-bumps the parameter to 95 % and recalibrates the five span bands (not recommended). |
| G-1 | GAP | M | MEM_D separation-confidence band | Canon defines MEMD-M24 (`rank_span_fraction=(p95−p05)/(N−1)` → VERY_HIGH…VERY_LOW). v0.2 emits rank CI but not the ordinal band. The substantive story — separation on ГОСПОДАРСТВО-ПІЛОТ is weak to nonexistent (e.g., поле-пілот №3 span 1.00 → VERY_LOW; поле-пілот №1 0.70 → VERY_LOW; best fields ≈0.45 → LOW) — is therefore present in raw numbers but not surfaced in the contracted vocabulary. | Canon defines; artifact subset. | Emit band in next artifact rev, after D-2 fix (bands are calibrated to the 90 % span). |
| G-2 | GAP | L | MEM_A derived descriptors | Canon defines Shannon H, N_eff, family counts/shares/intervals, host-group memory, transition counts (ROT-M09–M13, M20–M21). v0.2 emits the core sequence facts only. All emitted values verify; nothing wrong is emitted; the omitted descriptors are pure additions. | Canon defines; artifact subset. | Include in next artifact rev; family/host require the identity-mapping bindings already registered as unresolved (family map version; host-group registry) — emission without those stays crop-level only, which is lawful. |
| N-1 | DOC_DEFECT | L | ГОСПОДАРСТВО-ПІЛОТ v0.2 report table (MEM_D hinges) | Q3 printed 1.0308; exact Tukey value 1.03075 (half-up display rounding); JSON stores 1.0308 too. All downstream anchors consistent with the rounded value (HIGH=1.1581=1.0308+1.5·0.0849 exactly). | Cosmetic; note the rounding step in method text so re-computation at full precision doesn't read as mismatch. | Fold into GA-C13 (precision/rounding conventions). |
| N-2 | DOC_DEFECT | L | S06 Olsen cutoff unit phrasing | "<8 ppm" vs registry "mg/kg (or ppm as reported)" — numerically identical for soil mass basis; single sentence pinning equivalence prevents future unit doubt. Parameter INACTIVE for ГОСПОДАРСТВО-ПІЛОТ anyway. | none needed beyond editorial pin | GA-C10 note |
| N-3 | DOC_DEFECT | L | Three five-group systems, three phrasings | CORE_B "≤p20 / >p20..p40…", OM "0–20 % / 20–40 %…", MEM_D "boundaries .20/.40/.60/.80 on (midrank−0.5)/N" — same intent, three notations, no shared operator statement. This is precisely the soil in which D-1 grew. | Registry internal consistency | GA-C06 unifies notation + GA-C12 pins MEM_D operator; one shared convention statement in registry §5 preamble. |

**Judgment on the historically accepted "no model defects" claim:** upheld for the model plane. The two divergences found are artifact-execution deviations from canon in the display/uncertainty periphery of one signal, plus two emission gaps — the model's requirements themselves remain defect-free, and both divergences are detectable *only because* the canon is precise enough to recompute against, which is itself evidence the specification discipline is working.
# PART 6 — GATE A PRODUCTION CLOSURES (§18 protocol)

Each closure follows the mandated form. None invents agronomy: every proposed value is either derivable from a source the canon already names, a deterministic operator pin, or an explicit Owner decision between enumerated lawful options.

---
## GA-C01 — USDA 12-class texture decision table
**CURRENT AUTHORITY:** S01 CA-M02 `USDA_TEXTURE_CLASS_V1` = "full USDA texture-triangle decision table (12 classes)"; table not inlined. **GAP:** engineer cannot classify without an external lookup. **IS MATH REQUIRED:** yes — deterministic classification. **MINIMUM REPRESENTATION:** boolean rules on (sand, clay); silt=100−sand−clay. **PROPOSED_PRODUCTION_CLOSURE (verbatim USDA Soil Survey Manual, Agr. Handbook 18, ch.3 definitions; evaluate top-down, first match):**
```
CLAY:            clay ≥ 40 ∧ sand ≤ 45 ∧ silt < 40
SILTY CLAY:      clay ≥ 40 ∧ silt ≥ 40
SANDY CLAY:      clay ≥ 35 ∧ sand > 45
SILTY CLAY LOAM: 27 ≤ clay < 40 ∧ sand ≤ 20
CLAY LOAM:       27 ≤ clay < 40 ∧ 20 < sand ≤ 45
SANDY CLAY LOAM: 20 ≤ clay < 35 ∧ silt < 28 ∧ sand > 45
SILT:            silt ≥ 80 ∧ clay < 12
SILT LOAM:       (silt ≥ 50 ∧ 12 ≤ clay < 27) ∨ (50 ≤ silt < 80 ∧ clay < 12)
LOAM:            7 ≤ clay < 27 ∧ 28 ≤ silt < 50 ∧ sand ≤ 52
SAND:            silt + 1.5·clay < 15
LOAMY SAND:      15 ≤ silt + 1.5·clay ∧ silt + 2·clay < 30
SANDY LOAM:      (7 ≤ clay < 20 ∧ sand > 52 ∧ silt + 2·clay ≥ 30) ∨ (clay < 7 ∧ silt < 50 ∧ silt + 2·clay ≥ 30)
```
Inputs on the accepted basis (mineral fine-earth, closure 98–102 renormalized to 100 for classification only, raw preserved). **EVIDENCE:** USDA Soil Survey Manual class definitions (public canonical text; identical logic ships in USDA soil-texture calculator). **UNCERTAINTY:** none — deterministic; boundary cases resolve by the ∧/∨ operators above. **OWNER DECISION REQUIRED:** confirm adoption verbatim (D-01, Part 13). Regression: all 21 ГОСПОДАРСТВО-ПІЛОТ fraction triplets classify without fallthrough (verified in this audit's harness: 21/21 single-match).

---
## GA-C02 — 12-class → BD-anchor-row mapping
**AUTHORITY:** PARAM.COREA.BD_ANCHORS_BY_TEXTURE@v1 (7 NRCS rows). **GAP:** NRCS row labels overlap ("loams" rows 2 & 3; "silt loams" rows 4 & 5; "clay loams" rows 3 & 6 for 35–45 % clay). **MATH REQUIRED:** deterministic surjection class→row. **MINIMUM:** 12-entry map + one clay-split. **PROPOSED (risk-first: where two rows compete, take the row with the LOWER restrictive threshold so compaction concern activates earlier):**
```
sand, loamy_sand                    → R1 (1.60/1.69/1.80)
sandy_loam                          → R2 (1.40/1.63/1.80)
loam                                → R3 (1.40/1.60/1.75)   [R2∨R3 conflict → R3: lower R]
sandy_clay_loam                     → R3
clay_loam: clay < 35                → R3
clay_loam: 35 ≤ clay ≤ 45           → R6 (1.10/1.49/1.58)   [per NRCS "some clay loams 35–45%"]
silt                                → R4 (1.30/1.60/1.75)
silt_loam                           → R5 (1.40/1.55/1.65)   [R4∨R5 → R5: lower R=1.65]
silty_clay_loam                     → R5
sandy_clay, silty_clay              → R6
clay (>45 % by class rule ≥40; row demands >45): clay > 45 → R7 (1.10/1.39/1.47); 40 ≤ clay ≤ 45 → R6
```
**EVIDENCE:** the 7-row table itself (already accepted); the split rules only disambiguate its own labels; the "lower restrictive first" tie-break is the codified risk-first invariant, not new agronomy. **UNCERTAINTY:** none once pinned. **OWNER DECISION:** D-02 — accept mapping incl. both tie-breaks (alternative: higher-R rows, rejected as optimism-biased).

---
## GA-C03 — Penetration 0.8–2.0 MPa default sub-mapping
**AUTHORITY:** PARAM.COREA.PENETRATION_ANCHORS@v1 — band 0.8–2.0 is an explicit "calibration slot" (WEAK…STRONG) with no default. **GAP:** without a rule, a 1.5 MPa reading has no Force. **MATH REQUIRED:** only if Owner wants pre-calibration output. **MINIMUM:** one PROVISIONAL_LOCAL rule + lifecycle to replace it. **PROPOSED:** single flat `0.8 ≤ CI ≤ 2.0 → MODERATE (PROVISIONAL_LOCAL@PEN_MID_V1, confidence ceiling MEDIUM, hard_gate=false)` — deliberately not a graded ramp, because grading inside the band is exactly the calibration the canon says is missing; flat MODERATE is honest "elevated but unproven". Alternative A: leave HOLD (`PENETRATION_MID_BAND_UNCALIBRATED`) — zero risk, zero information. **EVIDENCE:** Bengough et al. 2011 (J. Exp. Bot. 62:59–68) supports 2 MPa as the onset of substantial root elongation impedance; below 2 the literature is moisture-confounded — hence flat, not graded. **UNCERTAINTY:** explicit ceiling. **OWNER DECISION:** D-03 (recommend flat MODERATE; consequence of deferral: mid-band measurements produce UNKNOWN force).

---
## GA-C04 — Saxton–Rawls 2006 equation binding
**AUTHORITY:** PARAM.COREB.SR_COEFFICIENT_SET@v1 = HOLD, "source equation set required; memory reconstruction forbidden". **GAP:** CB-M02 cannot run. **MATH REQUIRED:** yes when Owner authorizes PTF. **MINIMUM:** the two moisture equations + adjustment forms, coefficients verbatim. **PROPOSED_PRODUCTION_CLOSURE (verbatim Saxton & Rawls 2006, SSSAJ 70:1569–1578, doi:10.2136/sssaj2005.0117; S,C = sand,clay as decimal fractions; OM = organic matter %):**
```
θ1500t = −0.024·S + 0.487·C + 0.006·OM + 0.005·(S·OM) − 0.013·(C·OM) + 0.068·(S·C) + 0.031
θ1500  = θ1500t + (0.14·θ1500t − 0.02)
θ33t   = −0.251·S + 0.195·C + 0.011·OM + 0.006·(S·OM) − 0.027·(C·OM) + 0.452·(S·C) + 0.299
θ33    = θ33t + (1.283·θ33t² − 0.374·θ33t − 0.015)
AWC_vv = θ33 − θ1500 ;  AWC_0–30_mm = AWC_vv × 300
```
(θS/(θS−33) equations may be bound in the same act if θS is wanted for the ordering guard; same source, Table 1.) Domain guard PARAM.COREB.SR_DOMAIN_GUARD stays in force; physical-ordering guard rejects, never clips. **EVIDENCE:** the named peer-reviewed source itself; transcription must be verified against the paper's Table 1 at binding time (audit step: one independent re-typing + diff — the exact anti-memory rule the canon demands; the equations above are supplied for that comparison, not as a bypass of it). **UNCERTAINTY:** paper reports RMSE ≈0.02–0.03 vv; carry as model_uncertainty. **OWNER DECISION:** D-04 authorize binding + the verification step; consequence of deferral: PTF stays NOT_RUN (current lawful state).

---
## GA-C05 — CORE_B separation-confidence minimal rule
**AUTHORITY:** CB-M06 UNRESOLVED. **PROPOSED:** reuse the MEM_D machinery verbatim on the water metric cohort: bootstrap the ranking within the comparable cohort (same replicates/seed rule), rank_span_fraction=(p95−p05)/(N−1), same five bands. Zero new constants; one method, one place (also closes N-3 unification for CORE_B). **OWNER DECISION:** D-05 (adopt shared machinery). Deferral: rank displays with separation UNKNOWN (current lawful state).

## GA-C06 — One percentile/grouping convention (system-wide)
**PROPOSED:** registry preamble sentence: *"All percentile computations use linear interpolation between order statistics (Hyndman–Fan type 7). All five-group assignments use position p in (0,1] with groups G1 p≤0.20; G2 0.20<p≤0.40; G3 0.40<p≤0.60; G4 0.60<p≤0.80; G5 p>0.80. Rank-based signals compute p=(midrank−0.5)/N."* Evidence: type-7 is what v0.2 demonstrably used for p10/p90 (verified); the ≤-lower-inclusive operator matches CORE_B's printed "≤p20". **OWNER DECISION:** folded into D-06.

## GA-C07 — pH band-edge precision pin
**PROPOSED:** classify after rounding half-up to the printed band precision (1 dp): `round_half_up(pH,1)` then table lookup; bands therefore gap-free by construction (…6.0|6.1…). Raw full-precision value always stored. Deterministic; no agronomic content. **OWNER DECISION:** D-07 rubber-stamp.

## GA-C08 — ESP band operators
**PROPOSED:** `ESP<15; 15≤ESP<30; 30≤ESP<50; 50≤ESP<70; ESP≥70→EXTREME` (lower-inclusive; ≥70 closes the ">70" gap at exactly 70 in the risk-first direction). **OWNER DECISION:** D-07.

## GA-C09 — OM NEAR_ZERO (optional)
**PROPOSED:** activate NEAR_ZERO only when method repeatability is bound: `|Δ| ≤ repeatability → NEAR_ZERO`; until then emit signed delta with POSITIVE/NEGATIVE only (current v0.2-compatible behavior). **OWNER DECISION:** optional; deferral costless.

## GA-C10 — Zn band precision
**PROPOSED:** classify after rounding half-up to 2 dp (band precision): 0.504→0.50→LOW; 0.505→0.51→MARGINAL. Same pattern as GA-C07. Add the Olsen mg/kg≡ppm sentence (N-2). **OWNER DECISION:** D-07.

## GA-C11 — Terrain quantile estimator pin
**PROPOSED:** slope/elevation quantiles via type-7 (per GA-C06); store estimator id in each derivative record. Deterministic. **OWNER DECISION:** D-07.

## GA-C12 — MEM_D corrections (D-1, D-2, G-1)
**PROPOSED (three concrete edits):** (1) registry text of PARAM.MEMD.GROUP_BOUNDARIES gains the GA-C06 operator sentence; (2) ГОСПОДАРСТВО-ПІЛОТ artifact rev: поле-пілот №17 → LOWER_MIDDLE_GROUP; regression fixture `(N=21, midrank=5) → G2`; (3) recompute bootstrap intervals at p05/p95 (same seed 20260825, same 5000 replicates — bit-reproducible), rename `*_ci_90`, then emit `separation_confidence` from rank spans. Sensitivity note for the Owner: under the 90 % convention the ГОСПОДАРСТВО-ПІЛОТ spans shrink; from the 95 % CIs already in hand the band census is ≈ 2 fields LOW, 19 VERY_LOW — i.e., the honest headline "one season-set cannot rank these fields" becomes machine-visible, which is the intended behavior, not a regression. **OWNER DECISION:** D-06 (recommend: keep registry 90 %; correct artifact).

## GA-C13 — Precision & rounding conventions
**PROPOSED:** one registry sentence: *"Stored numeric outputs are rounded half-up to 4 dp (indices/fractions), 2 dp (mg/kg bands), 1 dp (pH); comparisons/classification run on the rounded value at band precision; raw precision retained in provenance."* Covers N-1 and both GA-C07/C10 mechanically. **OWNER DECISION:** D-07.
# PART 7 — REAL vs MODEL_TEST PLANE MATRIX

Owner Decision Record governs the split: MODEL_TEST is a validation plane for the target model on synthetic fixtures (29 fixtures, MTF-* scaffolds); REAL_ГОСПОДАРСТВО-ПІЛОТ is the substrate plane where only source-supported computation may run and every absence must surface as a typed hold. The two planes must never blend: no fixture value may leak into a field package, and no ГОСПОДАРСТВО-ПІЛОТ gap may be "closed" by a fixture default. Audit verification: v0.2 package contains zero fixture identifiers, zero MTF-* force cells, zero `yearClassifier` outputs (classifier is MODEL_TEST-only per Owner decision) — checked by string-scan over the full JSON. Fixture manifest covers all 16 signals and all `SYN_*` families cited in the contracts (29/29 present; ids cross-referenced in Part 3 §10.9 per signal).

| Signal | REAL_ГОСПОДАРСТВО-ПІЛОТ v0.2 disposition | What REAL actually exercises | What only MODEL_TEST exercises | Plane verdict |
|---|---|---|---|---|
| №01 | REAL_PARTIAL — descriptor: fraction closure 21/21, class-basis prep; BD/penetration/crusting UNKNOWN | closure guard, conflict absence, per-layer scoping | porosity math, BD screen bands, class boundary vectors | CLEAN |
| №02 | REAL_PARTIAL — declared drainage + texture prior; `ptf_model=NOT_RUN` | HOLD discipline on coefficient authority; prior ceilings | domain guard, ordering rejection, rheostat monotonicity | CLEAN |
| 03–06 | REAL_HOLD — `UNKNOWN_DUE_TO_UNRESOLVED_FIELD_SOIL_BINDING` 21/21 | D1 posture: conflict-open, no averaging, no provisional promotion without Owner activation | band classification, cutoffs, anti-double-count, conversions refusal | CLEAN |
| №07 | REAL_FULL — CONFLICTED readiness, per-analyte HOLD, Olsen gap named | the signal's entire real job | typed HELD reasons across all 7 gates | CLEAN |
| №08 | REAL_PARTIAL — declared slope parsed; DEM chain HOLD_UNTIL_GEOMETRY | geometry-authority firewall | full derivative chain, ceilings, resolution comparability | CLEAN |
| №09 | REAL_HOLD — declared context hints only | family separation (hints ≠ evidence) | recurrence ladders, cause attribution | CLEAN |
| №10 | REAL_FULL — verified 21/21 (G-2 emission subset) | all sequence math incl. censor-free window | censored intervals, unknown slots, split/merge | CLEAN |
| 11–13 | REAL_PARTIAL — source-native record memory; 903+/105 zero; broomrape rerouted 18 | identity joins, zero≠negative, star preservation | coverage-based negatives, traps, seedbank, survival hand-off | CLEAN |
| №14 | REAL verified — 336 exposures; HRAC2 21/21; marker 21/21; carryover HOLD 21/21 | three counts, crosswalk, asymmetric HOLD | resistance rungs, plant-back gate, firewall fixture | CLEAN |
| №15 | REAL_FULL — all formulas reproduced; D-1/D-2/G-1 logged | index chain end-to-end on real yields | reference-set sensitivity fixture, stress classifier refusal | CLEAN (with Part 5 items) |
| №16 | REAL_HOLD by design — UNRESOLVED_CONFOUNDED 21/21 | the honest verdict on annual history | causal designs, MAID gate, bundle rule | CLEAN |

Expected-gap reconciliation: the v0.2 report's own 16-row gap table matches this matrix line-for-line (audit walked it; no signal claims more on REAL than its evidence basis permits, none claims less than the substrate supports — with the single exception class already logged as G-1/G-2 emission subsets, which under-claim, never over-claim). Under-claiming is the safe direction and is not a plane violation.
# PART 8 — DOUBLE-COUNTING SEAM AUDIT

Method: the Shared-Lineage Registry's Dangerous-Seam Census (S01–S44) was walked in full; the twelve seams the audit prompt mandates are classified below with the census verdict, the enforcing rule, and my independent check that the enforcement actually exists in the contracts (rule quoted or fixture present). Global Force rule verified as stated: causes sharing lineage carriers speak through ONE mechanism voice per decision question; PRO/CONTRA summation is impossible at the type level (7-level ordinal, no arithmetic anywhere in canon).

| # | Mandated seam | Census id(s) | Classification | Enforcement (verified) |
|---|---|---|---|---|
| №1 | Texture ↔ Water behaviour | S02 | LEGITIMATE_SHARED (one substrate lineage) | `FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING`: texture prior is CONTEXT_ONLY once PTF/measured storage exists; GC-B15 blocks the second vote |
| №2 | OM ↔ CEC ↔ Water | S12, S13 | LEGITIMATE_SHARED | PTF that consumed OM suppresses separate OM-water vote (S13 rule, GC-B16); measured CEC owns capacity, OM-derived CEC talk forbidden (S12); mechanism 24 (OM→N) is DECLARED_DISTINCT — different causal process, lawful second question |
| №3 | pH ↔ nutrient availability | S06, S07, S08 | CLEAN with guarded context | anti-double-count invariant S06 §7.3: pH may invalidate Bray OR contextualize valid P — never both amplify; fixture SYN_CORE_C_05 |
| №4 | Na ↔ structure ↔ infiltration | S11 | LEGITIMATE_SHARED | `FFL_SODICITY_STRUCTURE`: ESP evidence + structural symptoms = one sodicity-structure voice; Na% without denominator can't even enter |
| №5 | Relief ↔ drainage ↔ operability | S04, S05 | LEGITIMATE_SHARED | `FFL_TERRAIN_WATER_OPERABILITY`: TWI/slope wetness proxy and observed wet-trafficability converge into ONE wetness voice per operation question; observation validates proxy, never adds |
| №6 | Rotation ↔ disease pressure | S22, S23 | LEGITIMATE_SHARED (precursor pattern) | MEM_A host-continuity is context INPUT to object mechanisms 57–61; `FFL_ROTATION_HOST_CONTINUITY` bars a standalone rotation penalty next to a disease-object voice |
| №7 | Pest abundance ↔ injury | S26 | LEGITIMATE_SHARED | `FFL_PEST_DAMAGE_EVENT`: abundance + attributed injury = one damage mechanism; unattributed injury stays `CAUSE_UNKNOWN` (attribution gate) |
| №8 | Weed emergence ↔ seedbank | S27 | LEGITIMATE_SHARED | emergence never converts to seedbank (model UNKNOWN → SEEDBANK_UNKNOWN); both carriers feed one population-persistence voice |
| №9 | Product ↔ AI ↔ MoA | S32 | CLEAN | one application → one exposure lineage; three counts are facets of it, not three forces; live triple-count defect documented as defect with target fix |
| №10 | Selection ↔ resistance ↔ carryover | S31, S33 | DISTINCT_SHARED_EVENT (two lawful voices) | one application lawfully feeds selection (evolutionary) AND carryover (chemical) — different mechanisms, both may speak; a third voice from the same event forbidden; resistance consumes selection history without replaying it (S30/S31) |
| №11 | MEM_D ↔ MEM_E outcomes | S38 | LEGITIMATE_SHARED | `FFL_OUTCOME_OBSERVATION`: same yield atom, one lineage instance id; SYN_LINEAGE_01 fixture; MEM_E missing lineage → HOLD acceptance |
| №12 | Historical stress ↔ current stress | S36 | CLEAN (temporally firewalled) | MEM_D stress response is UNRESOLVED until classifier validation; Layer-2 current stress never rewrites persistent memory; `DRY_YEAR_DELTA=null` on REAL confirms the firewall is real, not aspirational |

Additional census findings worth surfacing: S37 (MEM_D index ↔ Field Rating) is honestly `UNKNOWN_INDEPENDENCE` — the registry refuses to claim the rating is an independent signal, so it can never be used to "confirm" the index (circularity pre-blocked); S44 (nutrient elements among themselves) pins non-compensation (P LOW + K NOT_LOW ≠ neutral), consistent with NOT_LOW-is-neutral semantics. The 90-row lineage coverage matrix has no orphan mechanism (every mechanism row names its lineage families or DECLARED_DISTINCT status — recomputed count 90/90; two SOLE_REVIEWED singletons #4, #51 are lawful single-voice mechanisms).

**Verdict: no double-count path exists in the accepted canon; every historically dangerous seam is either structurally closed (type-level) or closed by a named one-voice rule with a fixture.**
# PART 9 — 90-MECHANISM AUDIT MATRIX

Every row cross-checked against: (a) its parent Signal Contract's «Контекстуальні механізми» section (identifier, inputs, role — 90/90 exact match; zero phantoms, zero orphans, full 16-signal coverage 4/5/6/5/5/5/6/7/7/6/5/6/8/5/4/6); (b) the Shared-Lineage 90-row coverage matrix (lineage family or DECLARED_DISTINCT present for every row; singletons #4 COARSE_FRAGMENT and #51 IMMEDIATE_PREDECESSOR are lawful SOLE_REVIEWED single voices); (c) the Owner rule `DO_NOT_INVENT_FORCE_CELLS` — no unauthorized force table ships for any UNRESOLVED row, and MTF-* scaffolds exist only on the MODEL_TEST plane; (d) mandatory output contract — all 90 rows carry `INACTIVE/UNKNOWN` or exactly one 7-level Force, with `BLOCK` reachable only through an explicit gate contract; (e) falsifier/weakener present 90/90. `Implementation` is uniformly `NO_CANONICAL_RUNTIME_BINDING_YET` — the correct v1 posture. Force-mapping census: UNRESOLVED_OR_MECH_SPECIFIC 45 · NOT_A_STANDALONE 23 · NO_UNIVERSAL 8 · PARTIAL/EXPLICIT 13 · UNRESOLVED 1.

| # | Mechanism ID | Signal | Ownership layer | Consumer questions | FF inputs | Extra binding needed | Role | Output contract | Force-mapping status | Lineage | Verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1.1 | `MECH_MECHANICAL_ROOT_RESTRICTION` | CORE A TEXTURE | FF contextual (Layer 2) | crop fit; hybrid/root trait relevance; target stand; tilla… | texture class; BD by layer; penetration profile; root observation;… | Some accepted priors/bands exist in the Signal Contract… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT | row 1.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 1.2 | `MECH_SEEDBED_CRUSTING_ESTABLISHMENT` | CORE A TEXTURE | FF contextual (Layer 2) | establishment; sowing depth/window; seedbed management; mo… | crusting observation/history; texture/structure proxy; OM facet; r… | Some accepted priors/bands exist in the Signal Contract… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT | row 1.2 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 1.3 | `MECH_TRAFFIC_PAN_DENSITY_TENSION` | CORE A TEXTURE | FF contextual (Layer 2) | tillage configuration; target stand risk; rooting-sensitiv… | dense layer / penetration; same-depth tillage history; wet traffic… | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 1.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 1.4 | `MECH_COARSE_FRAGMENT_PLACEMENT_TENSION` | CORE A TEXTURE | FF contextual (Layer 2) | — | coarse fragments / stoniness; seeding depth precision requirements… | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 1.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 2.1 | `WATER_BUFFER_SHORTFALL` | CORE B WATER BEHAVIOUR | FF contextual (Layer 2) | Crop Selection; Hybrid/Variety; Target Stand; Sowing; Nutr… | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 2.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 2.2 | `WATERLOG_WETNESS_TENSION` | CORE B WATER BEHAVIOUR | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 2.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 2.3 | `WATER_ENTRY_RUNOFF_TENSION` | CORE B WATER BEHAVIOUR | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 2.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 2.4 | `STARTING_WATER_RESERVE_CONTEXT` | CORE B WATER BEHAVIOUR | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 2.4 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 2.5 | `SATELLITE_WATER_RESPONSE_CONTEXT` | CORE B WATER BEHAVIOUR | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 2.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 3.1 | `SOIL_ACIDITY_ROOT_ENVIRONMENT` | CORE C PH | FF contextual (Layer 2) | — | — | Some accepted priors/bands exist in the Signal Contract… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT_PH_PRIOR | row 3.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 3.2 | `PHOSPHORUS_AVAILABILITY_PH_CONTEXT` | CORE C PH | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 3.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 3.3 | `ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT` | CORE C PH | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 3.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 3.4 | `PH_DEPENDENT_CARRYOVER_CONTEXT` | CORE C PH | FF memory → Protection/Rotation | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 3.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 3.5 | `LIME_NEED_CONTEXT` | CORE C PH | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FOLLOWUP_OR_ACQUISITION_ROUTER | Follow-up/scouting/measurement task, contextual alert… | NOT_A_STANDALONE_FORCE_TABLE | row 3.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 3.6 | `HIGH_PH_SODICITY_CARBONATE_FOLLOWUP` | CORE C PH | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FOLLOWUP_OR_ACQUISITION_ROUTER | Follow-up/scouting/measurement task, contextual alert… | NOT_A_STANDALONE_FORCE_TABLE | row 3.6 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 4.1 | `CEC_CATION_RETENTION_CONTEXT` | CORE C BASE SATURATION | FF contextual (Layer 2) | nutrient split strategy; loss/leaching risk; placement/tim… | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 4.1 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 4.2 | `K_MG_UPTAKE_TENSION` | CORE C BASE SATURATION | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | DIRECTION/CEILING_PARTIAL | row 4.2 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 4.3 | `EXCHANGEABLE_SODIUM_STRUCTURE_TENSION` | CORE C BASE SATURATION | FF contextual (Layer 2) | — | — | Some accepted priors/bands exist in the Signal Contract… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT_ESP_PRIOR | row 4.3 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 4.4 | `ACID_EXCHANGE_COMPLEX_CONTEXT` | CORE C BASE SATURATION | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 4.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 4.5 | `CARBONATE_METHOD_INTERFERENCE` | CORE C BASE SATURATION | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 4.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 5.1 | `OM_WATER_BUFFER_MODIFIER` | CORE C ORGANIC MATTER | FF contextual (Layer 2) | — | — | Some accepted priors/bands exist in the Signal Contract… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | EXPLICIT_PROVISIONAL_LOCAL | row 5.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 5.2 | `OM_STRUCTURE_SUPPORT_CONTEXT` | CORE C ORGANIC MATTER | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 5.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 5.3 | `OM_CATION_RETENTION_CONTEXT` | CORE C ORGANIC MATTER | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 5.3 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 5.4 | `OM_N_MINERALIZATION_PRIOR` | CORE C ORGANIC MATTER | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 5.4 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 5.5 | `OM_PESTICIDE_SORPTION_DEGRADATION_CONTEXT` | CORE C ORGANIC MATTER | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 5.5 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 6.1 | `P_SUPPLY_RESPONSE_TENSION` | CORE C NUTRIENT SUPPLY | FF state → Nutrition | — | — | Some accepted priors/bands exist in the Signal Contract… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT_REFERENCE_PRIOR | row 6.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 6.2 | `K_SUPPLY_RESPONSE_TENSION` | CORE C NUTRIENT SUPPLY | FF state → Nutrition | — | — | Some accepted priors/bands exist in the Signal Contract… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT_REFERENCE_PRIOR | row 6.2 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 6.3 | `MG_SUPPLY_TENSION` | CORE C NUTRIENT SUPPLY | FF state → Nutrition | — | — | Use only the accepted method/parameter records for this… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | DIRECTION/CEILING_PARTIAL | row 6.3 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 6.4 | `S_SUPPLY_LIKELIHOOD` | CORE C NUTRIENT SUPPLY | FF state → Nutrition | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 6.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 6.5 | `ZN_RESPONSE_TENSION` | CORE C NUTRIENT SUPPLY | FF state → Nutrition | — | — | Some accepted priors/bands exist in the Signal Contract… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | PARTIAL_EXPLICIT_REFERENCE_PRIOR | row 6.5 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 7.1 | `SOIL_EVIDENCE_AVAILABILITY_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.1 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 7.2 | `SOIL_OBSERVATION_INTEGRITY_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.2 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 7.3 | `SOIL_METHOD_APPLICABILITY_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.3 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 7.4 | `SOIL_SOURCE_CONFLICT_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.4 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 7.5 | `SOIL_ASSIGNMENT_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 7.6 | `SOIL_FRESHNESS_GATE` | CORE C SOIL ANALYSIS | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | EVIDENCE_GATE | `READY / PARTIAL / HOLD / UNKNOWN` for the affected ev… | NOT_A_STANDALONE_FORCE_TABLE | row 7.6 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 8.1 | `EROSION_TOPOGRAPHIC_EXPOSURE` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | DIRECTION/CEILING_PARTIAL | row 8.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 8.2 | `TERRAIN_WATER_ACCUMULATION_TENSION` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 8.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 8.3 | `TERRAIN_DRYING_EXPOSURE` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 8.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 8.4 | `RUNOFF_AND_INPUT_REDISTRIBUTION` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 8.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 8.5 | `TILLAGE_TOPOGRAPHIC_CONSTRAINT` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 8.5 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 8.6 | `OPERABILITY_TERRAIN_COMPONENT` | CORE D RELIEF | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 8.6 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 8.7 | `SPATIAL_MANAGEMENT_ZONE_CANDIDATE` | CORE D RELIEF | FF context → Crop/Hybrid | — | — | Use only the accepted method/parameter records for this… | ZONE_EVALUATION_ROUTER | `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an au… | NOT_A_STANDALONE_FORCE_TABLE | row 8.7 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 9.1 | `ENTRY_FEASIBILITY` | CORE E OPERABILITY | FF memory → Operations | — | — | Use only the accepted method/parameter records for this… | CONSTRAINT_OR_GATE | `INACTIVE` or 7-level Force; verified physical impossi… | EXPLICIT_OUTPUT_VOCABULARY | row 9.1 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 9.2 | `HEADLAND_TURNING_CONSTRAINT` | CORE E OPERABILITY | FF memory → Operations | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 9.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 9.3 | `WET_TRAFFICABILITY_CONTEXT` | CORE E OPERABILITY | FF memory → Operations | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 9.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 9.4 | `FIELD_CAUSED_TIMING_TENSION` | CORE E OPERABILITY | FF memory → Operations | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 9.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 9.5 | `OBSTACLE_EXECUTION_CONSTRAINT` | CORE E OPERABILITY | FF memory → Operations | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 9.5 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 9.6 | `GEOMETRY_EXECUTION_CONSTRAINT` | CORE E OPERABILITY | FF memory → Operations | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 9.6 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 9.7 | `OPERABILITY_ZONE_CANDIDATE` | CORE E OPERABILITY | FF memory → Operations | — | — | Use only the accepted method/parameter records for this… | ZONE_EVALUATION_ROUTER | `ZONAL_EVALUATION_CANDIDATE` / `INACTIVE`; never an au… | NOT_A_STANDALONE_FORCE_TABLE | row 9.7 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 10.1 | `IMMEDIATE_PREDECESSOR_COMPATIBILITY` | MEM A ROTATION PATTERN | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 10.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 10.2 | `RETURN_INTERVAL_PRESSURE` | MEM A ROTATION PATTERN | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 10.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 10.3 | `BOTANICAL_FAMILY_RECURRENCE_CONTEXT` | MEM A ROTATION PATTERN | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 10.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 10.4 | `HOST_CONTINUITY_PRESSURE` | MEM A ROTATION PATTERN | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 10.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 10.5 | `ROTATION_CONCENTRATION_CONTEXT` | MEM A ROTATION PATTERN | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 10.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 10.6 | `ROTATION_UNKNOWN_GATE` | MEM A ROTATION PATTERN | FF evidence gate | — | — | Use only the accepted method/parameter records for this… | CRITICAL_UNKNOWN_GATE | `CRITICAL_UNKNOWN / HOLD` when missing history can cha… | NOT_A_STANDALONE_FORCE_TABLE | row 10.6 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 11.1 | `DISEASE_RECURRENCE_PRESSURE` | MEM B DISEASE | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 11.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 11.2 | `CURRENT_DISEASE_ACTIVATION` | MEM B DISEASE | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 11.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 11.3 | `HYBRID_DISEASE_RESISTANCE_MATCH` | MEM B DISEASE | FF evidence → Protection | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 11.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 11.4 | `PROTECTION_DISEASE_CONTEXT` | MEM B DISEASE | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 11.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 11.5 | `DISEASE_SCOUTING_PRIORITY` | MEM B DISEASE | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FOLLOWUP_OR_ACQUISITION_ROUTER | Follow-up/scouting/measurement task, contextual alert… | NOT_A_STANDALONE_FORCE_TABLE | row 11.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 12.1 | `PEST_CURRENT_ABUNDANCE_PRESSURE` | MEM B PEST | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 12.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 12.2 | `PEST_HISTORICAL_RECURRENCE_CONTEXT` | MEM B PEST | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 12.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 12.3 | `PEST_MIGRATION_ALERT` | MEM B PEST | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | FOLLOWUP_OR_ACQUISITION_ROUTER | Follow-up/scouting/measurement task, contextual alert… | NOT_A_STANDALONE_FORCE_TABLE | row 12.3 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 12.4 | `PEST_INJURY_PRESSURE` | MEM B PEST | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 12.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 12.5 | `BIOLOGICAL_CONTROL_BUFFER` | MEM B PEST | FF contextual (Layer 2) | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 12.5 of lineage matrix | VERIFIED — context/gate only; no force table by design |
| 12.6 | `SOIL_PEST_ESTABLISHMENT_PRESSURE` | MEM B PEST | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 12.6 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.1 | `CURRENT_WEED_COMPETITION_PRESSURE` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.2 | `WEED_EMERGENCE_RECURRENCE_CONTEXT` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.3 | `SEEDBANK_PERSISTENCE_CONTEXT` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.3 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.4 | `PERENNIAL_PATCH_PERSISTENCE` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.5 | `VOLUNTEER_CONTROL_CONTEXT` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.5 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.6 | `PARASITIC_WEED_HOST_PRESSURE` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.6 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.7 | `HERBICIDE_RESPONSE_ANOMALY` | MEM B WEED | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.7 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 13.8 | `WEED_RESISTANCE_SELECTION_PRESSURE` | MEM B WEED | FF evidence → Protection | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 13.8 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 14.1 | `WEED_SELECTION_PRESSURE_HISTORY` | MEM C HERBICIDE MOA LEGACY | FF contextual (Layer 2) | — | — | Load-bearing contextual parameterization is unresolved;… | FORCE_OR_CONSTRAINT_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 14.1 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 14.2 | `RESISTANCE_SUSPICION` | MEM C HERBICIDE MOA LEGACY | FF evidence → Protection | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 14.2 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 14.3 | `RESISTANCE_CONFIRMED_CONSTRAINT` | MEM C HERBICIDE MOA LEGACY | FF evidence → Protection | — | — | Use only the accepted method/parameter records for this… | CONSTRAINT_OR_GATE | Strong contextual constraint on the matching Protectio… | DIRECTION/CEILING_PARTIAL | row 14.3 of lineage matrix | VERIFIED — explicit/partial prior registered (spec in Part 10) |
| 14.4 | `CARRYOVER_PLANTBACK` | MEM C HERBICIDE MOA LEGACY | FF memory → Protection/Rotation | — | — | Load-bearing contextual parameterization is unresolved;… | CONSTRAINT_OR_GATE | `INACTIVE / UNKNOWN / Force / BLOCK`; `BLOCK` only fro… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 14.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 14.5 | `CARRYOVER_GROUP_FALLBACK` | MEM C HERBICIDE MOA LEGACY | FF memory → Protection/Rotation | — | — | Load-bearing contextual parameterization is unresolved;… | CONTEXTUAL_MECHANISM | `INACTIVE / UNKNOWN` or one 7-level Force (`MINIMAL…EX… | UNRESOLVED_OR_MECHANISM_SPECIFIC | row 14.5 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 15.1 | `CROP_SPECIFIC_HISTORICAL_FIT` | MEM D YIELD PERFORMANCE | FF descriptor → shared context | — | — | Use only the accepted method/parameter records for this… | HISTORICAL_CONTEXT_OR_TIE_BREAK | `INACTIVE / UNKNOWN / contextual ordering or tie-break… | NO_UNIVERSAL_FORCE | row 15.1 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 15.2 | `DOWNSIDE_HISTORY_CONTEXT` | MEM D YIELD PERFORMANCE | FF descriptor → shared context | — | — | Use only the accepted method/parameter records for this… | HISTORICAL_CONTEXT_OR_TIE_BREAK | `INACTIVE / UNKNOWN / contextual ordering or tie-break… | NO_UNIVERSAL_FORCE | row 15.2 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 15.3 | `RELATIVE_STABILITY_CONTEXT` | MEM D YIELD PERFORMANCE | FF descriptor → shared context | — | — | Use only the accepted method/parameter records for this… | HISTORICAL_CONTEXT_OR_TIE_BREAK | `INACTIVE / UNKNOWN / contextual ordering or tie-break… | NO_UNIVERSAL_FORCE | row 15.3 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 15.4 | `HISTORICAL_STRESS_RESPONSE_CONTEXT` | MEM D YIELD PERFORMANCE | FF descriptor → shared context | — | — | Load-bearing contextual parameterization is unresolved;… | HISTORICAL_CONTEXT_OR_TIE_BREAK | `INACTIVE / UNKNOWN / contextual ordering or tie-break… | UNRESOLVED | row 15.4 of lineage matrix | VERIFIED — lawful UNKNOWN until binding (recipe in Part 10) |
| 16.1 | `NUTRIENT_RESPONSE_LOCAL` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | LOCAL_RESPONSE_INTERPRETER | `INACTIVE / UNKNOWN / contextual response evidence` in… | NO_UNIVERSAL_FORCE | row 16.1 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 16.2 | `SEEDING_RESPONSE_LOCAL` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | LOCAL_RESPONSE_INTERPRETER | `INACTIVE / UNKNOWN / contextual response evidence` in… | NO_UNIVERSAL_FORCE | row 16.2 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 16.3 | `TILLAGE_RESPONSE_LOCAL` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | LOCAL_RESPONSE_INTERPRETER | `INACTIVE / UNKNOWN / contextual response evidence` in… | NO_UNIVERSAL_FORCE | row 16.3 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 16.4 | `PROTECTION_RESPONSE_LOCAL` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | LOCAL_RESPONSE_INTERPRETER | `INACTIVE / UNKNOWN / contextual response evidence` in… | NO_UNIVERSAL_FORCE | row 16.4 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 16.5 | `AMENDMENT_RESPONSE_LOCAL` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | LOCAL_RESPONSE_INTERPRETER | `INACTIVE / UNKNOWN / contextual response evidence` in… | NO_UNIVERSAL_FORCE | row 16.5 of lineage matrix | VERIFIED — universal cell prohibited; binding path defined |
| 16.6 | `CONDITIONAL_RESPONSE_ROUTER` | MEM E MANAGEMENT RESPONSE | FF causal-memory → downstream engines | — | — | Use only the accepted method/parameter records for this… | CONTEXT_MODIFIER_OR_ROUTER | Modifier/readiness/context to another named mechanism;… | NOT_A_STANDALONE_FORCE_TABLE | row 16.6 of lineage matrix | VERIFIED — context/gate only; no force table by design |
# PART 10 — GATE B CLOSURES (mechanism-level)

Structure: (A) the thirteen explicit/partial-prior families brought to executable precision — these can be coded now; (B) the lawful-UNKNOWN + minimal-viable-closure recipe classes covering all 45 UNRESOLVED_OR_MECHANISM_SPECIFIC rows; (C) the 8 NO_UNIVERSAL and 23 NOT_A_STANDALONE confirmations; (D) three registry-level pins. Nothing here invents a force cell: (A) ships only what the canon already registered; (B) defines *processes* that end in an Owner-versioned binding.

## A. Production-closable now (explicit/partial priors — full executable spec)

**A1. Mech 1 `MECH_MECHANICAL_ROOT_RESTRICTION` (bounded parts).** Executable today: BD 7-segment contextual band from PARAM.COREA.BD_FORCE_SEGMENTS over class-matched anchors (after GA-C02): given class→(I,A,R): `BD≤I→MINIMAL; ≤I+0.5(A−I)→VERY_WEAK; <A→WEAK; ≤A+⅓(R−A)→MODERATE; ≤A+⅔(R−A)→STRONG; ≤R→VERY_STRONG; >R→EXTREME`; penetration overlay `<0.8→MINIMAL; 0.8–2.0→MODERATE(GA-C03)|HOLD; 2.0–3.0→VERY_STRONG; >3.0→EXTREME` valid only with moisture-comparability; combination rule: the two carriers share `FFL_SOIL_PHYSICAL_LIMITATION` lineage → ONE voice = max(severity of admissible carriers), confidence = weakest link; ceiling: proxy/single-season → ≤MODERATE hard-gate-free; EXTREME never auto-BLOCK (needs the gate contract). Candidate/root-trait modifier remains UNRESOLVED → emit mechanism state without candidate scaling (lawful).

**A2. Mech 2 crusting establishment.** Ladder as registered: texture/structure proxy → MINIMAL–MODERATE; one relevant confirmed crusting/emergence-loss observation → STRONG; recurrent → VERY_STRONG; recurrent + verified stand loss → EXTREME (still no auto-BLOCK). Consumer scope: establishment/sowing questions only.

**A3. Mech 12/13 pH acid & alkaline context priors.** Tables verbatim (Part 4). Activation contract executable: acid prior activates only with (confirmed H₂O method) ∧ (crop context present); Al-specific claims stay UNKNOWN_ACTIVATION until Al gate binds; alkaline prior likewise; neither may hard-gate; both are single-voice within `FFL_SOIL_REACTION_CHEMISTRY`.

**A4. Mech 19 sodicity structure prior.** ESP bands → prior (Part 4) with GA-C08 operators; requires valid denominator; NA_SHARE_SOURCE_REPORTED never activates; crop/soil modifier UNRESOLVED → band prior only, ceiling STRONG without site confirmation.

**A5. Mechs 26–30 nutrient priors (P, K, Zn active; Mg partial; S closed-UNKNOWN).** Executable: state machine per element (LOW/NOT_LOW/UNKNOWN_BY_METHOD with all method/applicability/depth gates of S06) + prior activation: P LOW(valid Bray, in-domain) → base STRONG, ceiling MODERATE while depth-transfer unvalidated (ГОСПОДАРСТВО-ПІЛОТ 0–30 case → MODERATE cap active); K LOW → STRONG under reliable method, else MODERATE cap; Zn ≤0.50 → STRONG for sensitive crop context (crop sensitivity list = external Nutrition-consumer input; absent → MODERATE cap), 0.51–0.75 → MODERATE, ≥0.76 → INACTIVE/MINIMAL; NOT_LOW → INACTIVE always (never SUPPORTS — type-enforced); S → permanently UNKNOWN_BY_METHOD until PARAM.NUT.S_LOW binds.

**A6. Evidence-force ceilings as executable clamps (REL, OPE, DIS, PST, WED, MRE).** Single shared clamp function: `force_out = min(force_in, ceiling(evidence_class))` with the per-signal ceiling tables of Part 4; plus the universal rules `hard_gate ⇒ evidence_class ∈ {confirmed_structural, safety/legal, validated_gate}` and `proxy ⇒ hard_gate=false`. This one clamp implements the ceiling text of ~14 mechanisms (44–50, 57–61 model-pressure branch, 62–67 trap branch, 68–75 proxy branches) without any new numbers.

**A7. Mech 43/50 zone governance + 31–36/56 gates.** Pure governance: emit gate states (per S07 dispositions; ROTATION_UNKNOWN_GATE = unknown-slot presence flag for consumers); no force; executable as-is.

**A8. Mechs 81–84 MEM_D descriptors as shared context.** Executable now = exactly the verified v0.2 math + GA-C12 corrections; consumers receive descriptors with `DISPLAY_ONLY__NO_ADMISSION_AUTHORITY`; stress mech 84 stays HOLD (classifier lifecycle below).

**A9. Mech 76 selection-pressure marker.** Executable: 3-season presence marker per Part 4, `does_not_establish` list attached; consecutive-run facet from season vector.

**A10. Mech 79 carryover readiness + 80 plant-back gate.** Executable as gates: readiness checklist (Part 4) → HOLD with named missing (v0.2-proven); the gate itself (BLOCK for affected candidate) activates only when readiness complete ∧ accepted AI-specific rule bound — rule store is a Protection-side registry (class B2 below).

**A11. Mech 21 (OM relative context) & 24 (OM→N prior).** 21: executable via cohort grouping + PARAM.OM.WATER_MAPPING when the water question asks and PTF didn't consume OM; 24: DECLARED_DISTINCT question — executable only as direction-of-interest flag (no rate) until mineralization binding; ships as `OM_N_PRIOR_UNKNOWN_MAGNITUDE`.

**A12. Mech 59 candidate-hybrid physical fit.** Router: consumes A1 output + candidate trait sheet (external Crop-Hybrid input); no internal numbers; executable as pass-through with UNKNOWN when trait sheet absent.

**A13. Mech 90 MEM_E router.** Governance-only pass-through of causal-memory states to downstream engines; executable as-is.

## B. UNRESOLVED classes — lawful-UNKNOWN verified + minimal-viable closure recipes

Every one of the 45 UNRESOLVED rows was checked for its stop behavior: **all emit typed UNKNOWN/HOLD and none is consumed downstream as if resolved** (mechanical scan: no v0.2 field, no Golden Case, no fixture references an unresolved cell's would-be output). Recipes by class:

**B1. Lookup-binding class (≈17 rows: TWI/curvature/depression thresholds, seedbank models, trap normalization, sampling comparability, family/host maps, crosswalk completion, freshness tables, crop pH envelopes, Al/carbonate gates).** Recipe: source-of-authority named in registry → transcribe → three-AI cross-verification (Owner's standing parallel-audit model) → Owner ACCEPT → `PARAM.*@v2` with lifecycle INITIAL_CANDIDATE→CURRENT. No agronomy invented; work = retrieval + verification. Estimated: each is a bounded document task.

**B2. External-registry class (≈9 rows: pest economic thresholds; plant-back AI rules; resistance case registry; beneficial context; candidate trait sheets; machinery envelopes).** Recipe: these live outside Field Factor by design (Protection/Operations/Crop consumers); FF ships the interface contract (already written); closure = stand up the consumer-side registry with the same provenance discipline; FF needs zero change.

**B3. Calibration-lifecycle class (≈12 rows: separation-confidence for CORE_B/OM (→GA-C05 shortcut), recurrence minimums for OPE, post-rain lag bands, DEM conditioning/routing canonicalization, premium-DEM concordance, within-season disease summary, penetration mid-band grading, satellite stability years).** Recipe: PROVISIONAL_LOCAL@v1 default only where Part 6 proposes one (GA-C03/05); otherwise data-driven calibration gated by Golden-Case regression + Owner ACCEPT; until then UNKNOWN stands.

**B4. Validated-model class (≈7 rows: historical stress classifier (mech 84 + DRY_YEAR_DELTA), disease pressure models, pest phenology models, weed emergence cohort, quasi-experiment context-similarity).** Recipe: model may run only in MODEL_TEST until a validation record (null-distribution discipline per Owner learnings) is ACCEPTED; then Layer-2 activation with `MODELLED` provenance and ceiling per A6. The yearClassifier remains MODEL_TEST-only per the standing Owner decision until this lifecycle completes.

## C. NO_UNIVERSAL (8) and NOT_A_STANDALONE (23) — confirmations
The 8 NO_UNIVERSAL rows (e.g., rotation normative thresholds, recency decay, beneficial subtraction, universal MIN_N, universal severity cutoffs) are *prohibitions*, verified enforced (Part 4 §4.3; no fixture violates them). The 23 NOT_A_STANDALONE rows are context/gate/router roles whose whole contract is "never a separate force" — verified by role field + absence of any force table; they close by construction.

## D. Registry pins required before coding any cell (Owner sign-off)
P-1 Penetration mid-band default (GA-C03) — D-03. P-2 Band-edge operator conventions for pH/ESP/Zn at full precision (GA-C07/08/10/13) — D-07. P-3 One 5-group percentile convention system-wide incl. MEM_D operator (GA-C06/12) — D-06.

**Gate B closure verdict:** with A1–A13 coded, D pins signed, and B-class recipes scheduled, the mechanism layer reaches runtime with zero invented agronomy and zero silent defaults; unresolved rows keep speaking UNKNOWN, which downstream arbitration already knows how to hear (L1 CRITICAL_UNKNOWN path).
# PART 11 — DOWNSTREAM OWNERSHIP MAP (FF exports vs consumer adds)

| Consumer engine | FIELD FACTOR EXPORTS (persistent states + mechanism contexts) | CONSUMER ADDS (its own registries/logic) | Firewall confirmed |
|---|---|---|---|
| Crop / Rotation selection | MEM_A facts (sequence, intervals, censoring); host-continuity contexts (m51–56); carryover HOLD/gate states (m79–80); MEM_D descriptors (display-only); ROTATION_UNKNOWN_GATE | candidate return-interval requirements; candidate lists; rotation arbitration (L0–L4); the «flower» diagram semantics | Normative thresholds FORBIDDEN_IN_MEM_A — verified; MEM_D `NO_ADMISSION_AUTHORITY` — verified |
| Hybrid selection | texture/physical mechanism outputs (m1 via router m59); pH/nutrient contexts; MEM_D crop-specific descriptors | trait sheets, maturity-group weather layer, threshold sliders | candidate-specific response never stored in FF — verified |
| Protection (herbicide/fungicide/insecticide) | MEM_B object memories + coverage semantics; MEM_C three counts, selection marker, resistance-evidence rungs, carryover readiness; anti-double-count seam states | EPV/action thresholds registry (external, versioned); AI plant-back rule store; product composition adjudication; resistance case registry | thresholds never persist in FF (S12 rule) — verified; marker `does_not_establish` — verified |
| Nutrition | per-element states LOW/NOT_LOW/UNKNOWN_BY_METHOD + method/depth caveats; pH/BS/OM contexts; priors A5 with ceilings | rate logic, crop demand curves, product selection; depth-transfer validation program | NOT_LOW never SUPPORTS; no rate in FF — verified |
| Operations / logistics | CORE_E facet states + ceilings; CORE_D terrain descriptors; obstacle registry identities | machinery envelopes, scheduling, farm-cause layer | FIELD vs FARM cause firewall — verified |
| Weather / Layer-2 context | persistent states only as rheostat inputs; monotonicity invariants | rain-gap bands, starting-water, GDD clock, syndrome/cascade engine | Layer-2 never rewrites persistent memory (GC-B09/11; S36) — verified |
| Economics | nothing force-bearing; display descriptors only | margins post-decision | commercial firewall: SYN_FIREWALL_01 fixture — price cannot alter validity/force — verified |
# PART 12 — IMPLEMENTATION TRAP REGISTER (for Claude Code)

| T | Trap | Wrong code (will pass casual review) | Canonical behavior | Guard/fixture |
|---|---|---|---|---|
| T-1 | SR coefficients "from any repo" | import pedotransfer lib defaults | ONLY Owner-bound GA-C04 set; else NOT_RUN | string-scan for coefficient literals outside PARAM binding; SYN_CORE_B fixtures |
| T-2 | Flat BD 1.4/1.75 fallback when class unknown | `if not cls: I,A,R=1.4,…` | class unknown → BD context UNKNOWN | Retired-register test |
| T-3 | `clay>=40 → hard problem` legacy | 3-way texture verdicts | 12-class + per-mechanism context only | GC-A boundary vectors |
| T-4 | KCl→H₂O convert (+0.5 etc.) | unit "harmonization" | FORBIDDEN; separate analytes | SYN_CORE_C_01 |
| T-5 | NOT_LOW → positive weight | any SUPPORTS from adequacy | NOT_LOW = INACTIVE | type test: no PRO from S06 |
| T-6 | zero-star → negative evidence | `star==0 → absent` | ZERO_STAR_RECORD ≠ NOT_OBSERVED_WITH_COVERAGE | SYN_MEM_B_D_01 |
| T-7 | Three percentile conventions drift | per-module quantile code | GA-C06 single convention, type-7, ≤-lower-inclusive; MEM_D p=(midrank−0.5)/N | D-1 regression fixture (N=21, mr=5→G2) |
| T-8 | `(midrank−1)/N` plot position | copies v0.2 behavior | canon formula only | same fixture |
| T-9 | 95 % CI habit | `np.percentile(...,[2.5,97.5])` | 90 % (p05/p95) per PARAM; spans calibrated to it | D-2 regression: seed 20260825 reproduces canon interval |
| T-10 | Clip PTF outputs into physical range | `theta=min(theta,porosity)` | reject → MODEL_PHYSICAL_CONFLICT | GC-B03 |
| T-11 | UNKNOWN → neutral/0.5/median | any default imputation | typed UNKNOWN propagates; L1 arbitration | package `unknowns[]` non-empty assertions |
| T-12 | force×confidence arithmetic | `0.2*score` softening | ordinal pair (force, confidence); clamp only via ceilings | GC-B18; type system forbids product |
| T-13 | product+AI+MoA = 3 exposures | naive row explosion | one lineage, three facet counts | S14 worked example test (Гроділ+Алістер 2018) |
| T-14 | 3 MoA-seasons → "resistance risk HIGH" | marker inflation | marker + `does_not_establish` | SYN_MEM_C_01 |
| T-15 | Field Rating ×2 / averaging with index | scale "fix" | firewall; divergence preserved | S37 test |
| T-16 | Depth-transfer of 0–15 cm cutoffs to 0–30 silently | threshold reuse | QC gate → PROVISIONAL/UNKNOWN, MODERATE cap | A5 ceiling test |
| T-17 | DRY_YEAR_DELTA before classifier ACCEPT | compute from ad-hoc dry list | UNRESOLVED; MODEL_TEST-only classifier | v0.2 null assertion |
| T-18 | Contextual force written into persistent state | caching Layer-2 results in FF tables | persistent stores states/absolutes only | schema review; lifecycle contract |
| T-19 | Carryover from `carryoverRaw` label | "Високий" → BLOCK | raw label display-only; readiness gate governs | v0.2 HOLD 21/21 regression |
| T-20 | Averaging conflicting soil sources | mean(workbook, protocol) | conflict-open; per-analyte HOLD; provisional carrier only by Owner rule | S07 REAL regression |
| T-21 | Hydrology on boundary-clipped DEM | clip-then-derive | buffer-then-derive-then-clip | S08 method contract test |
| T-22 | Aspect mean in degrees | `mean(aspect)` | circular summary only | REL param test |
| T-23 | Broomrape left in pests because source says so | trust source category | role-routing to WEED (18 recs) | dataset-audit regression 21/21 |
| T-24 | Bray LOW + high-pH tension as two forces | double negative | method-invalid → UNKNOWN_BY_METHOD, single voice | SYN_CORE_C_05 |
| T-25 | Emitting Shannon on unknown-slot denominator | divide by 8 always | known-slots denominator + coverage_fraction | GAP-2 emission tests |
# PART 13 — OWNER DECISION REGISTER

| # | Decision | Why you (not the auditor) | Options | Recommendation | Consequence if deferred |
|---|---|---|---|---|---|
| D-01 | Adopt USDA 12-class table verbatim (GA-C01) | canonical-source adoption is an authority act | adopt / adopt-with-local-name-map | **Adopt verbatim**; ГОСПОДАРСТВО-ПІЛОТ regression already passes 21/21 single-match (18 clay loam · 2 silty clay loam · 1 loam) | texture class stays basis-only; every class-conditioned mechanism (BD anchors, priors) stays UNKNOWN |
| D-02 | Class→BD-row mapping incl. two lower-R tie-breaks (GA-C02) | tie-break direction is a risk-policy choice | lower-R (risk-first) / higher-R | **Lower-R** — matches codified pessimism-safe invariant | BD context UNKNOWN for loam/silt-loam/clay-loam fields (i.e., ~all of ГОСПОДАРСТВО-ПІЛОТ) |
| D-03 | Penetration 0.8–2.0 default (GA-C03) | filling a declared calibration slot | flat MODERATE PROVISIONAL_LOCAL / keep HOLD | **Flat MODERATE**, ceiling MEDIUM, no gate | mid-band measurements yield no context at all |
| D-04 | Authorize S&R-2006 equation binding + independent re-typing verification (GA-C04) | canon explicitly reserves this authorization to you | authorize now / stay NOT_RUN | **Authorize**, with the paper-diff step executed and archived | CORE_B modelled storage remains absent; water comparisons stay descriptor-level |
| D-05 | Reuse MEM_D bootstrap machinery for CORE_B/OM separation confidence (GA-C05) | method reuse across signals is architectural | reuse / design separate | **Reuse** — one machine, one convention | ranks display with separation UNKNOWN indefinitely |
| D-06 | MEM_D corrections: keep 90 % interval, pin ≤-operator + (midrank−0.5)/N, regenerate поле-пілот №17, emit separation bands (GA-C12/06) | resolves a canon-vs-artifact conflict — authority act | fix artifact to canon / version-bump canon to artifact behavior (95 %, (mr−1)/N) | **Fix artifact to canon.** Note honestly: under canon the emitted separation story becomes "≈19/21 VERY_LOW" — this is the truthful output, and it is the strongest live demonstration of your no-rank-from-noise principle | D-1/D-2 stay open; Golden-Case regression can't be rerun cleanly; any future consumer of the group labels inherits a wrong row |
| D-07 | Precision/operator pins bundle (GA-C07/08/10/11/13) | pure conventions, but conventions are law here | sign / edit | **Sign as proposed** (half-up to band precision; lower-inclusive bands; ≥70 EXTREME; type-7 quantiles) | boundary inputs non-deterministic across engines |
| D-08 | Schedule B-class recipes (Part 10 B1–B4) into backlog with the three-AI verification loop | resourcing/priority is yours | now / phased | **Phased**: B1 lookup-bindings first (cheap, unblocks many mechanisms), B4 model lifecycles last | unresolved rows keep speaking UNKNOWN — lawful but information-poor |
| D-09 | Confirm v0.2 strict-HOLD (vs provisional-carrier) stance for soil world remains policy until documentary reconciliation | you set D1 posture | keep strict / activate provisional carriers per S03 rule | **Keep strict** until the workbook-vs-protocol reconciliation you already planned | none — current state is lawful |
# PART 14 — FINAL SYNTHESIS

**Formal answer to the audit question:** the accepted mathematics of Field Factor v1 is **READY_WITH_EXPLICIT_PRODUCTION_HOLDS** — and after this FULL_RERUN the holds are not only enumerated but mechanically evidenced.

What "ready" means here, concretely: every formula that is allowed to run has been independently re-executed on the real 21-field substrate and reproduces to the digit; every formula that is not allowed to run fails closed into a typed hold that downstream arbitration is built to consume; every historically dangerous shortcut is either type-impossible (no arithmetic over ordinals, no composite anywhere) or fixture-guarded; and the two genuine divergences this audit surfaced (D-1 grouping convention on one field, D-2 interval width) live in the display/uncertainty periphery, are registry-resolvable by one Owner decision (D-06), and — tellingly — were findable only because the canon is precise enough to be falsified. A specification that can catch its own artifact at one field out of twenty-one is doing exactly what an audit-grade specification is for.

**The explicit production holds (all lawful, all enumerated):** SR coefficient binding (D-04); historical-stress classifier lifecycle (B4); soil authority reconciliation for CORE_C on ГОСПОДАРСТВО-ПІЛОТ (D-09); carryover AI-rule store and the wider B2 external registries; S/B nutrient cutoffs and the remaining ~56 unresolved registry slots — each with a verified UNKNOWN path and a closure recipe that requires retrieval, verification, or an Owner signature, never invention.

**Blocking conditions before the implementation regression is rerun:** close D-1/D-2 via GA-C12; sign GA-C01/02/04 (D-01/02/04) so the texture→BD→PTF spine can execute; sign the convention pins (D-06/07). That is the entire distance between this package and a canonical runtime binding pass.

**One sentence for the record:** the system refuses to know what it does not know, proves what it claims to know, and — as of this rerun — has been caught keeping both promises on live farm data.

*Checklist compliance (§21): no Signal 17 invented; no aggregate score anywhere in this report; Part 9 contains exactly 90 mechanism rows; both Gate verdicts stated in Part 1; all defects carry class/severity/authority; all closures follow the §18 form; REAL/MODEL_TEST planes never blended.*
