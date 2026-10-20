<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: f33ebb0414d2ce9035f473a29bae4c9350ae1c1f7bb714d3a277207b9e91955a. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 06 · `CORE_C_NUTRIENT_SUPPLY`
## Method-specific nutrient supply facets: P / K / Mg / S / micronutrients, applicability, source conflict, UNKNOWN governance та downstream mechanisms

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** шостий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_C / CORE_C_NUTRIENT_SUPPLY`  
**Не є runtime authorization:** реалізація тільки після Final Signal Registry + Method/Parameter Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_C_NUTRIENT_SUPPLY` у Field Factor v1 **не є одним висновком “живлення достатнє / обмежене” і не є nutrient score**.

Це persistent multi-facet signal, який зберігає **окрему method-specific evidence state для кожного елемента**, не змішуючи різні методи, глибини, source worlds або різні причинні механізми.

Верхня структура v1:

```text
CORE_C_NUTRIENT_SUPPLY
├─ P
│  ├─ raw observations by method
│  ├─ method applicability
│  └─ LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN_BY_METHOD
│
├─ K
│  ├─ raw observations by method
│  ├─ sample-handling/method applicability
│  └─ LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN_BY_METHOD
│
├─ Mg
│  ├─ raw observations by method
│  ├─ method applicability
│  └─ LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN_BY_METHOD
│
├─ S
│  ├─ raw observation
│  ├─ method / freshness / profile applicability
│  └─ LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN_BY_METHOD
│
└─ OPTIONAL MICRO FACETS
   ├─ Zn
   ├─ B
   ├─ Mn
   ├─ Cu
   └─ Fe
```

### Owner decision preserved

Mandatory v1 nutrient facets are exactly:

```text
P_LOW / NOT_LOW / UNKNOWN_BY_METHOD
K_LOW / NOT_LOW / UNKNOWN_BY_METHOD
MG_LOW / NOT_LOW / UNKNOWN_BY_METHOD
S_LOW / NOT_LOW / UNKNOWN_BY_METHOD
```

There is **no compound `NUTRITION_ADEQUATE` state**.

### Critical semantic rule

```text
LOW_BY_METHOD
!= plant deficiency
!= guaranteed fertilizer response
!= fertilizer rate
```

and:

```text
NOT_LOW_BY_METHOD
!= adequate
!= optimal
!= no response possible
!= SUPPORTS
```

`NOT_LOW_BY_METHOD` means only:

> **the observation did not cross the governed LOW cutoff for this exact method/applicability contract.**

`UNKNOWN_BY_METHOD` means:

> **the system cannot honestly interpret this number for the requested facet under the active method contract.**

`UNKNOWN ≠ SAFE`.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
For each nutrient facet, what soil-test observation is available,
by what exact method, depth, sampling/analytical procedure and source,
is that method applicable to this soil/sample,
and does the observation cross a governed method-specific LOW boundary?
```

## 1.2 Людською мовою

Сигнал має відповісти:

- що саме виміряли;
- в яких одиницях;
- яким extractant;
- яким analytical finish;
- яка глибина;
- dry/moist handling, якщо воно впливає;
- дата;
- лабораторія;
- чи проба точно належить полю;
- чи метод підходить для цього pH/carbonate context;
- чи є конфлікт іншого джерела;
- чи є законний LOW / NOT_LOW state;
- якщо ні — що саме треба отримати, щоб перестати бути UNKNOWN.

## 1.3 На що сигнал НЕ відповідає

Сам `CORE_C_NUTRIENT_SUPPLY` не визначає:

- fertilizer rate;
- product;
- fertilizer placement;
- economic optimum;
- yield response;
- tissue deficiency;
- visual diagnosis;
- crop-specific demand;
- removal balance;
- seasonal nitrate availability;
- universal “soil fertility”;
- relative importance of one nutrient versus another.

---

# 2. BOUNDARY: ЩО Є PERSISTENT FIELD FACTOR, А ЩО НІ

## 2.1 Persistent / semi-persistent facets

До Field Factor належать method-specific soil-test observations і governed interpretations для:

```text
P
K
Mg
S   (з окремим freshness/mobility warning)
Zn
B
Mn
Cu
Fe
```

## 2.2 Nitrogen / nitrate is NOT a normal persistent nutrient-supply facet

Current protocol contains `NO3-N`.

Але nitrate-N:

- дуже динамічний;
- залежить від сезону;
- залежить від температури, вологості, мінералізації;
- мобільний у профілі;
- має сенс тільки з depth/date/context.

Тому:

```text
NO3_N
→ seasonal / decision-context observation
→ НЕ top-level persistent CORE_C nutrient state
```

Його можна зберігати в soil evidence/data layer, але Layer 2 Nutrition читає його як current/seasonal evidence.

`NO3-N` не включається у v1 nutrient aggregate — бо aggregate заборонений взагалі.

## 2.3 Sulfur is special

Sulfate-S теж рухомий і сильно залежить від:

- профілю;
- текстури;
- опадів;
- OM;
- попередніх S applications.

Тому `S` залишається agreed facet, але:

```text
raw S observation can persist as evidence
interpretive state can expire / remain UNKNOWN
```

Freshness є частиною його method contract.

---

# 3. METHOD IDENTITY — МЕТОД Є ЧАСТИНОЮ ЧИСЛА

Однакова цифра різними методами не є однією й тією самою агрономічною величиною.

Canonical method fingerprint:

```yaml
soil_test_method:
  analyte:
  extraction_method:
  extraction_ratio:
  extraction_time:
  sample_handling:
    AIR_DRY
    FIELD_MOIST
    SLURRY
    UNKNOWN
  analytical_finish:
    COLORIMETRIC
    ICP
    AA
    OTHER
    UNKNOWN
  reporting_basis:
  unit:
  sampling_depth_cm:
  soil_ph_applicability:
  carbonate_applicability:
  region_calibration:
  crop_calibration_scope:
  method_version:
```

### Consequence

Forbidden:

```text
P = 12 ppm
```

as a decision-ready fact.

Required:

```text
P_Bray1_colorimetric = 12 ppm
depth = 0–30 cm
pH = 6.2
method applicability = PARTIAL
```

or:

```text
P_Olsen_colorimetric = 12 ppm
```

These are not interchangeable.

---

# 4. DATA LADDER

## 4.1 Premium

- field-labelled/GPS-assigned sample;
- depth known;
- sample date known;
- exact extraction;
- exact analytical finish;
- sample handling known;
- lab/source known;
- method-specific local/regional calibration;
- QA/QC metadata where relevant.

## 4.2 Standard

- field-labelled lab result;
- extractant known;
- depth/date known;
- appropriate published calibration available;
- analytical finish known or not materially ambiguous.

## 4.3 Provisional / method-partial

- nutrient value present;
- likely method known;
- one important method dimension missing:
  - sample handling;
  - analytical finish;
  - exact depth calibration;
  - carbonate applicability;
  - local response calibration.

## 4.4 Assignment-limited

```text
value_origin = MEASURED
assignment_origin = MODELLED
```

Current runtime protocol source is in this class.

## 4.5 Source-reported / method unknown

Current owner workbook K/Mg/S are visible numbers, but exact method is not yet documentary-proven.

These remain:

```text
VALUE_SOURCE_REPORTED
STATE = UNKNOWN_BY_METHOD
```

unless/until method authority is established.

## 4.6 External / proxy

Map/soil-series nutrient prior may be stored for acquisition prioritization.

It cannot replace a field test.

---

# 5. SOURCE CONFLICT — ГОСПОДАРСТВО-ПІЛОТ

Two current source surfaces materially disagree.

## 5.1 Owner field-labelled workbook

Current 21 fields, 31.03.2026:

```text
P Bray:  9 – 120 mg/kg   median 32
K:      52 – 171 mg/kg   median 125
Mg:     42 – 581 mg/kg   median 215
S:       4 – 84.4 mg/kg  median 49.1
```

Source status:

```text
OWNER_WORKBOOK_FIELD_LABELLED
SOIL_AUTHORITY_CONFLICT_OPEN
```

### Current method knowledge

```text
P: column explicitly says Bray
K: exact method not proven in workbook
Mg: exact method not proven in workbook
S: exact method not proven in workbook
sampling: 0–30 cm
```

## 5.2 Runtime protocol source

Raw protocol metadata states:

```text
P Bray    → Bray
P Olsen   → Olsen
K         → NH4Ac
Mg        → NH4Ac
Zn/Mn/Cu/Fe → DTPA
B         → Hot water
S         → method null
```

But:

```text
value_origin = MEASURED
assignment_origin = MODELLED
```

## 5.3 Example conflicts

For the same governed field IDs, source worlds differ materially.

Example `cf01`:

```text
OWNER:
P Bray 30
K      139
Mg     248
S      52.1

RUNTIME PROTOCOL ASSIGNMENT:
P Bray 10.5
K      112.4
Mg     156.5
S       9.63
```

Example `cf02`:

```text
OWNER:
P Bray 13
K      171
Mg     581
S      51.5

RUNTIME PROTOCOL ASSIGNMENT:
P Bray 3.45
K       94.8
Mg     148.6
S        5.57
```

These are not “ordinary lab noise”.

Final state:

```text
NUTRIENT_SOURCE_CONFLICT_OPEN
```

No averaging.

No hidden source preference.

## 5.4 Owner resolution policy

Until soil authority is reconciled:

- provisional field-labelled state may be displayed/used softly;
- conflicting source remains visible;
- confidence is lower;
- no soil-only hard BLOCK;
- critical decisions may HOLD if conflict crosses an important decision boundary.

---

# 6. SAMPLING DEPTH IS PART OF METHOD APPLICABILITY

This is a major v1 rule.

Many land-grant P/K calibration tables are based on approximately:

```text
0–6 inches ≈ 0–15 cm
```

Current ГОСПОДАРСТВО-ПІЛОТ soil surface is:

```text
0–30 cm
```

A 0–30 sample can dilute or otherwise alter a stratified P/K concentration compared with the calibration depth.

Therefore:

```text
published threshold
× different sampling depth
≠ automatically valid production threshold
```

## 6.1 Final v1 behavior

Every threshold stores:

```text
calibration_depth
observed_depth
depth_applicability
```

Possible:

```text
MATCH
PARTIAL
NOT_APPLICABLE
UNKNOWN
```

## 6.2 Current ГОСПОДАРСТВО-ПІЛОТ

Until SAT LAB/local calibration authority is recovered:

```text
0–30 cm P/K/Mg thresholds
→ PROVISIONAL_LOCAL only
→ no hard gate
```

This does not block product development; it makes the limitation explicit.

---

# 7. PHOSPHORUS FACET

# 7.1 Supported method identities

At minimum:

```text
P_BRAY1_COLORIMETRIC
P_OLSEN_COLORIMETRIC
P_MEHLICH3_COLORIMETRIC
P_MEHLICH3_ICP
P_OTHER
```

Do not merge them.

## 7.2 Bray-1 applicability

Bray-1 is designed for acid to neutral/non-calcareous soils.

Iowa State current guidance:

```text
Bray-1 should not be used for calcareous soils / soil pH about 7.3+
```

University of Minnesota operationally uses Olsen above about pH 7.4.

Therefore:

```text
P_Bray1
+ pH >= method boundary / carbonate evidence
→ METHOD_NOT_APPLICABLE or METHOD_REVIEW
```

not:

```text
P_LOW
```

## 7.3 Critical anti-double-count rule

If Bray under-extracts P because soil is calcareous:

Wrong:

```text
LOW Bray P
+
HIGH pH tension
→ two negative forces
```

Correct:

```text
Bray method invalid under high-pH/carbonate context
→ P state UNKNOWN_BY_METHOD
→ acquire/use valid Olsen/other calibrated method
```

The same pH condition cannot both invalidate the measurement and then independently amplify that invalid measurement.

## 7.4 v1 Bray LOW cutoff

Current project threshold:

```text
P Bray <10 mg/kg
```

is retained only as:

```text
PROVISIONAL_LOCAL@P_BRAY_LOW_V1
```

Applicability:

```text
method = confirmed Bray-1
non-calcareous / pH within method domain
depth = matched or explicitly accepted provisional
source conflict visible
```

State:

```text
<10  → P_LOW_BY_METHOD
>=10 → P_NOT_LOW_BY_METHOD
```

Display for `NOT_LOW`:

> not below the current Bray low cutoff; adequacy not established.

### Why not call ≥10 adequate?

Because published crop-response calibrations differ by:

- region;
- crop;
- depth;
- method;
- analytical finish;
- local soils.

For example, land-grant calibrations commonly distinguish several categories above 10 ppm.

The v1 binary state is intentionally conservative and narrow.

## 7.5 v1 Olsen LOW cutoff

Candidate reference:

```text
Olsen 0–7 ppm
→ LOW / VERY LOW in several North-Central calibrations
```

For v1 machine state:

```text
P_OLSEN <8 ppm
→ P_LOW_BY_METHOD
```

Status:

```text
PROVISIONAL_REFERENCE
NOT ACTIVE FOR ГОСПОДАРСТВО-ПІЛОТ
```

until the Olsen data channel is repaired and depth/applicability is accepted.

---

# 8. `P_OLSEN` DATA DEFECT — MUST NOT BE SILENTLY REPAIRED

Raw runtime JSON declares:

```text
p_olsen
unit = mg/kg
method = Olsen
```

but some raw values are approximately:

```text
2658
2899
2961
3015
3095
3396 mg/kg
```

This is incompatible with the stated test scale and the same method's normal reporting range.

Additionally:

- the typed runtime `SoilAnalysisValuesV1` does not carry `p_olsen`;
- `FieldFactorInputV1` / `SoilValuesV1` does not carry it;
- current Field Factor therefore cannot correctly choose Olsen on high-pH fields.

Final classification:

```text
P_OLSEN_IMPORT_IDENTITY_DEFECT = OPEN
P_OLSEN_RUNTIME_CONSUMER = NOT_READY
```

Forbidden:

- divide by 100;
- move decimal;
- assume it is Ca;
- transform into a plausible number;
- silently fall back to Bray on high-pH soil.

Acquisition task:

```text
raw protocol → column identity → importer mapping → unit → typed carrier → method registry
```

Only after proof.

---

# 9. POTASSIUM FACET

## 9.1 Method identity

Current runtime metadata:

```text
K = NH4Ac
```

But potassium interpretation also depends on sample handling.

Iowa State field research shows that:

```text
air-dried
vs
field-moist / slurry
```

can materially change soil-test K and therefore uses different calibrations.

Required method fingerprint:

```text
K_NH4OAC
+ sample_handling
+ depth
+ analytical_finish
```

## 9.2 Current v1 LOW cutoff

Current project uses:

```text
K <100 mg/kg
```

For final v1:

```text
K <=100 mg/kg
→ K_LOW_BY_METHOD
```

only when the NH4Ac method is established.

Status:

```text
PROVISIONAL_REFERENCE / PROVISIONAL_LOCAL
```

because:

- local Ukraine response calibration is not yet in Foundation;
- ГОСПОДАРСТВО-ПІЛОТ depth is 0–30 cm;
- owner workbook K method is unresolved;
- runtime protocol assignment is modelled;
- sample handling is not currently carried into Field Factor.

No current ГОСПОДАРСТВО-ПІЛОТ owner field has exactly 100 mg/kg, so this inclusive-boundary correction creates no observed 21-field flip versus current `<100` logic.

## 9.3 `NOT_LOW` remains neutral

```text
K >100
→ K_NOT_LOW_BY_METHOD
```

does not produce:

```text
CAPACITY
SUPPORTS
no K response
```

A crop may still respond depending on crop, local calibration, placement, CEC/clay, moisture and other context.

---

# 10. MAGNESIUM FACET

## 10.1 Method identity

Current runtime protocol:

```text
Mg = NH4Ac
```

Owner workbook:

```text
method not documentary-confirmed
```

## 10.2 Reference LOW cutoff

Minnesota field-crop guidance uses exchangeable Mg roughly:

```text
0–50 ppm = low
```

For v1:

```text
Mg <=50 mg/kg
→ MG_LOW_BY_METHOD
```

only if:

```text
method = compatible exchangeable Mg / NH4Ac
depth/applicability accepted
```

Status:

```text
PROVISIONAL_REFERENCE
```

## 10.3 No base-saturation shortcut

Forbidden:

```text
Mg base saturation <8%
→ MG_LOW_BY_METHOD
```

`CORE_C_BASE_SATURATION` already established that low Mg share is not equivalent to low exchangeable Mg concentration or crop deficiency.

## 10.4 ГОСПОДАРСТВО-ПІЛОТ example

Owner surface includes:

```text
cf07 Mg = 42 mg/kg
cf06 Mg = 50 mg/kg
```

If — and only if — NH4Ac + compatible depth were confirmed, these would cross the reference low boundary.

Today:

```text
OWNER Mg method unresolved
→ MG_UNKNOWN_BY_METHOD
```

The numbers remain visible.

---

# 11. SULFUR FACET

## 11.1 Current data

Owner workbook:

```text
S = 4–84.4 mg/kg
method unknown
```

Runtime protocol:

```text
S method = null
```

Therefore current final state:

```text
21/21 current owner rows:
S_VALUE_PRESENT
S_UNKNOWN_BY_METHOD
```

until method authority is established.

## 11.2 Even a sulfate-S number may not be a reliable general predictor

North-Central research and extension guidance repeatedly show that surface sulfate-S soil tests can be poor predictors of crop response.

Drivers include:

- soil texture;
- profile depth;
- OM;
- rainfall/leaching;
- previous S;
- crop;
- drainage.

Therefore v1 does **not** adopt a universal:

```text
S <10 ppm = S_LOW
S >=10 = NOT_LOW
```

for all fields/crops.

## 11.3 Future valid S pathway

A later S state may become load-bearing if the contract names:

```text
method
profile depth
sample date
soil texture
freshness
crop calibration
regional calibration
```

Until then:

```text
S_UNKNOWN_BY_METHOD
```

is the correct state.

### Important

This is not “we ignore sulfur”.

It means S becomes a **contextual acquisition/decision mechanism**, rather than fake certainty from a weak standalone number.

---

# 12. MICROELEMENT FACETS

Micros are allowed inside the same top-level signal, but they do not create new top-level Field Factor keys.

## 12.1 Zinc — strongest current candidate

Current runtime protocol:

```text
Zn = DTPA
```

DTPA Zn has useful response calibration for Zn-sensitive crops, especially corn.

Reference:

```text
0.00–0.50 ppm → strong low/response concern
0.51–0.75     → marginal
>=0.76        → not low by this reference
```

Persistent facets:

```text
ZN_DTPA_LOW_REFERENCE
ZN_DTPA_MARGINAL_REFERENCE
ZN_DTPA_NOT_LOW_REFERENCE
```

But applicability includes:

```text
crop sensitivity
region
depth
pH context
```

`Zn low for corn` is not automatically `Zn low for soybean`.

## 12.2 Boron

Current runtime:

```text
B = hot-water extractable
```

B has:

- narrow margin between deficiency and toxicity;
- strong crop dependence;
- texture/OM/moisture dependence.

No universal v1 crop-neutral LOW cutoff is activated.

Store:

```text
B_HOT_WATER_VALUE
B_METHOD_READY
B_CROP_INTERPRETATION_REQUIRED
```

## 12.3 Manganese / Copper / Iron

Current runtime:

```text
Mn/Cu/Fe = DTPA
```

These are valuable observations.

But generalized crop-neutral critical thresholds are not sufficiently robust for v1 across the target decision universe.

Therefore:

```text
RAW VALUE + METHOD + REFERENCE RANGE
```

may be stored.

A decision state activates only through a crop/soil-specific parameterization.

## 12.4 Micronutrient philosophy

Do not create:

```text
MICROS_LOW_COUNT = 3
```

or:

```text
MICRONUTRIENT_SCORE
```

Three weak/unknown micro concerns do not become one strong agronomic vote.

---

# 13. FACETS / STATES

Each element has independent state.

## 13.1 Mandatory P/K/Mg/S state vocabulary

```text
LOW_BY_METHOD
NOT_LOW_BY_METHOD
UNKNOWN_BY_METHOD
```

Optional metadata:

```text
METHOD_COMPLETE
METHOD_PARTIAL
METHOD_NOT_APPLICABLE
SOURCE_CONFLICT
FRESHNESS_LIMITED
DEPTH_MISMATCH
ASSIGNMENT_MODELLED
```

## 13.2 `NOT_LOW_BY_METHOD`

Machine semantics:

```text
value did not cross the active LOW boundary
under the stated method contract
```

Direction:

```text
NEUTRAL
```

Never:

```text
SUPPORTS
CAPACITY
```

## 13.3 `LOW_BY_METHOD`

Machine semantics:

```text
value crossed a method-specific low boundary
```

Persistent direction:

```text
NEUTRAL / MECHANISM_READY
```

Layer 2 generates actual force.

## 13.4 `UNKNOWN_BY_METHOD`

Reasons include:

```text
METHOD_UNKNOWN
METHOD_NOT_APPLICABLE
DEPTH_NOT_APPLICABLE
SOURCE_CONFLICT_CRITICAL
IMPORT_DEFECT
STALE_DYNAMIC_TEST
NO_VALID_THRESHOLD
```

The reason is structured, not free text only.

---

# 14. METHODS / PARAMETERS

Required registry entries:

```text
NUT-M01  nutrient observation identity
NUT-M02  method fingerprint schema
NUT-M03  sampling-depth applicability
NUT-M04  source-conflict policy

NUT-P01  Bray-1 applicability
NUT-P02  Bray low cutoff
NUT-P03  Olsen applicability
NUT-P04  Olsen low cutoff
NUT-P05  P method-selection rule

NUT-K01  NH4Ac K method
NUT-K02  dry/moist handling
NUT-K03  K low cutoff

NUT-MG01 NH4Ac Mg method
NUT-MG02 Mg low cutoff

NUT-S01  sulfate-S method identity
NUT-S02  S freshness
NUT-S03  S interpretability gate

NUT-ZN01 DTPA Zn method
NUT-ZN02 Zn crop-specific response mapping

NUT-B01  hot-water B method
NUT-MICRO01 generic micro crop-applicability rule

NUT-FRESH01 sample-age policy by analyte/method
NUT-CAL01  local calibration lifecycle
```

## 14.1 No magic thresholds hidden in code

Every threshold carries:

```text
parameter_id
value
unit
method
depth
sample_handling
soil_applicability
crop_scope
region_scope
authority
maturity
version
effective_date
source_refs
validation_plan
```

---

# 15. MATURITY

## 15.1 P Bray current owner surface

```text
value = SOURCE_REPORTED / field-labelled
method label = Bray
depth = 0–30
soil authority conflict = OPEN
local calibration = absent
```

Final maturity:

```text
PROVISIONAL_LOCAL
```

## 15.2 P Bray runtime protocol

On high-pH assigned fields:

```text
METHOD_NOT_APPLICABLE / UNKNOWN_BY_METHOD
```

if pH/carbonate context crosses method applicability.

It must not be classified low just because the number is small.

## 15.3 P Olsen runtime

Current data channel:

```text
WRONG / UNRESOLVED IMPORT IDENTITY
NOT_IMPLEMENTED as runtime carrier
```

## 15.4 K

- method known in raw protocol: `PARTIAL`;
- method absent in owner workbook: `UNKNOWN_BY_METHOD`;
- final threshold: `PROVISIONAL_REFERENCE/LOCAL`.

## 15.5 Mg

Same split.

## 15.6 S

Current:

```text
UNKNOWN_BY_METHOD
```

Interpretation maturity:

```text
UNRESOLVED for general v1 crop-neutral use
```

## 15.7 Zn

DTPA reference:

```text
SOURCE_SUPPORTED for sensitive-crop context
```

But crop-specific force remains Layer 2.

## 15.8 Other micros

```text
RAW_EVIDENCE_READY
GLOBAL_DECISION_MAPPING_UNRESOLVED
```

---

# 16. UNCERTAINTY

Independent axes:

```text
value_uncertainty
method_uncertainty
analytical_finish_uncertainty
sample_handling_uncertainty
depth_uncertainty
assignment_uncertainty
spatial_uncertainty
temporal_uncertainty
source_conflict
local_calibration_uncertainty
crop_response_uncertainty
```

## 16.1 Lab repeatability

Current Iowa guidance notes routine within-lab variation for P/K on the order of roughly ±10%.

Therefore thresholds should not pretend that:

```text
9.9 vs 10.1 ppm
```

is a biologically sharp cliff.

The deterministic state still exists for code, but:

```text
boundary_proximity
```

is stored and can lower separation/confidence.

## 16.2 No confidence multiplication

Never:

```text
force × confidence
```

Confidence is displayed/used as evidence quality, not hidden arithmetic.

---

# 17. SHARED LINEAGE / DOUBLE COUNTING

## 17.1 P × pH

High pH can:

1. invalidate Bray;
2. affect P chemistry/availability.

These are separate roles.

If it invalidates the method, P is UNKNOWN and no P-low force is created.

If a valid P method exists, pH may participate with P in one named availability mechanism.

No double vote.

## 17.2 K × CEC / clay

K soil test and K-retention context may share substrate lineage.

Do not count:

```text
K low
+
low CEC
+
sandy texture
```

as three copies of the same leaching/retention mechanism.

## 17.3 Mg × base saturation

`Mg concentration` owns nutrient supply evidence.

`Mg share` from Base Saturation is contextual exchange-complex evidence.

A named K–Mg or Ca–Mg mechanism can read both.

No separate stacked penalties.

## 17.4 S × OM × texture × drainage

Sulfur likelihood is a bundle.

OM, texture, drainage and rainfall do not become four unrelated S votes.

## 17.5 P/K/Mg/S do not compensate each other

Owner decision preserved:

> **Сили вирішують різні задачі.**

Wrong:

```text
P STRONG CONTRA
+ K STRONG PRO
= nutrient neutral
```

There is no cross-element compensation.

Each mechanism remains visible.

---

# 18. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

# 18.1 `P_SUPPLY_RESPONSE_TENSION`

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

# 19. 7-LEVEL FORCE CONTRACT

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

### Rules

1. No nutrient has a universal field-level force.
2. `LOW_BY_METHOD` is an input to a mechanism, not itself a force.
3. `NOT_LOW_BY_METHOD` never creates a compensating PRO.
4. `UNKNOWN_BY_METHOD` can become `CRITICAL_UNKNOWN` only in a specific decision context.
5. Provisional soil evidence cannot alone create a hard BLOCK.
6. Several nutrient tensions remain separate tasks; they are not summed.

---

# 20. CONSUMERS

## 20.1 Nutrition

Primary consumer.

Reads:

- all element facets;
- methods;
- source;
- pH applicability;
- uncertainty;
- local calibration.

Outputs later:

- decision space;
- application logic;
- placement/timing;
- rates;
- product-independent agronomic requirement.

## 20.2 Crop Selection

Consumes only strong crop-specific soil constraints/tensions.

Does not read aggregate nutrient score.

## 20.3 Hybrid / Variety

Usually indirect.

May consume:

- nutrient-use efficiency traits;
- Zn/Fe stress tolerance where real evidence exists;
- response under specific nutrient tension.

## 20.4 Seeding / Target Stand

Can consume severe nutrient/establishment context if causal evidence exists.

No automatic:

```text
low P → lower density
```

without mechanism.

## 20.5 Protection

Nutrient supply does not directly rank protection products.

Only genuine nutrition×disease/plant-health mechanisms can connect later.

## 20.6 Tillage / Placement

May consume P/K stratification / placement context, but that requires depth/zonal data beyond current single 0–30 sample.

---

# 21. LOCAL CALIBRATION

## 21.1 Central requirement

Soil-test interpretation is fundamentally calibration against crop response.

Therefore AgroPlace local calibration is especially important here.

Hierarchy:

```text
GLOBAL / METHOD REFERENCE
→ REGION
→ FARM
→ FIELD (only with evidence)
```

## 21.2 What can be calibrated

Per nutrient/method:

- response probability;
- LOW cutoff;
- force mapping;
- depth correction;
- soil-type interaction;
- crop interaction;
- placement response;
- temporal persistence.

## 21.3 Accepted local evidence

Examples:

- replicated strips;
- repeated field contrasts;
- soil test + tissue + response;
- controlled build-maintain history;
- multi-year paired observations.

## 21.4 What cannot be calibration

```text
low soil P
+
low yield
```

alone.

Yield is confounded.

Need mechanism and controlled context.

## 21.5 Lifecycle

```text
REFERENCE PARAMETER
→ LOCAL CALIBRATION PROPOSAL
→ backtest
→ Owner review
→ ACCEPT
→ parameter@version
```

No silent self-learning.

---

# 22. RECALCULATION TRIGGERS

Trigger nutrient candidate when:

- new soil test;
- method metadata corrected;
- depth corrected;
- sample handling identified;
- source assignment corrected;
- soil authority resolved;
- P Olsen importer repaired;
- Parameter Registry version changes;
- local calibration accepted;
- field split/merge.

### Additional freshness triggers

For dynamic facets like sulfate-S:

- new season/date threshold;
- major leaching period;
- sampling outside valid freshness window.

Exact expiry is Method Registry territory; v1 does not invent a universal number of months/years.

---

# 23. DATA GAPS / DATA OWNERS

## 23.1 Current critical Data Gaps

### DG-NUT-01 — soil source authority

Need documentary reconciliation between:

```text
owner field-labelled workbook
runtime protocol source
```

### DG-NUT-02 — owner K/Mg/S methods

Need exact lab method.

### DG-NUT-03 — 0–30 calibration

Need SAT LAB / regional interpretation compatible with actual sampling depth.

### DG-NUT-04 — P Olsen importer

Need raw protocol mapping forensic.

### DG-NUT-05 — K sample handling

Need:

```text
air-dry / field-moist / slurry
```

### DG-NUT-06 — S method

Need exact extractant, depth, timing.

### DG-NUT-07 — micro method completeness

Raw protocol names DTPA/hot-water, but field assignment/source authority still unresolved.

### DG-NUT-08 — Ukraine/local response calibration

Needed for production-strength thresholds/forces.

## 23.2 Data Owner path

### Raw observation owner

```text
Data Foundation / soil-analysis evidence layer
```

Responsibilities:

- raw immutable values;
- method identity;
- units;
- sample/depth/date;
- source;
- assignment;
- conflicts.

### Method / Parameter Owner

```text
Field Factor Method Owner = Owner
```

May delegate research/review.

Accepts:

- thresholds;
- applicability;
- local calibrations;
- force mappings.

### Runtime consumer

```text
Field Factor
```

May consume only published/accepted parameters.

### Downstream consumer

```text
Context Router / Nutrition / Crop / Hybrid / Seeding
```

Cannot reinterpret raw ppm ad hoc.

---

# 24. GOLDEN CASES

## GC-NUT01 · no compound adequacy

Input:

```text
P NOT_LOW
K NOT_LOW
Mg UNKNOWN
S UNKNOWN
```

Expected:

```text
four independent facets
```

Forbidden:

```text
NUTRITION_ADEQUATE
```

---

## GC-NUT02 · NOT_LOW is neutral

```text
K = NOT_LOW_BY_METHOD
```

Expected direction:

```text
NEUTRAL
```

Forbidden:

```text
CAPACITY / SUPPORTS
```

---

## GC-NUT03 · LOW is not fertilizer rate

```text
P_LOW_BY_METHOD
```

Expected:

```text
P mechanism ready
```

No kg P/ha.

---

## GC-NUT04 · Bray high-pH invalidity

Input:

```text
pH 7.9
P Bray = 3.5 ppm
```

Expected:

```text
P_UNKNOWN_BY_METHOD
reason=BRAY_NOT_APPLICABLE
```

Forbidden:

```text
P_LOW
```

---

## GC-NUT05 · invalid test not double-counted with pH

No:

```text
Bray low contra + high pH contra
```

from the same method failure.

---

## GC-NUT06 · owner P Bray 9

Input:

```text
P Bray = 9
pH 5.8
depth 0–30
source conflict open
```

Expected:

```text
P_LOW_BY_METHOD
maturity=PROVISIONAL_LOCAL
depth_applicability=PARTIAL
hard_gate=false
```

---

## GC-NUT07 · owner P Bray 13

Expected:

```text
P_NOT_LOW_BY_METHOD
```

Display:

```text
not below low cutoff
```

not adequate.

---

## GC-NUT08 · K value but method unknown

```text
K = 88
method = UNKNOWN
```

Expected:

```text
K_UNKNOWN_BY_METHOD
raw value preserved
```

---

## GC-NUT09 · K NH4Ac 88

If exact method and accepted depth:

```text
K_LOW_BY_METHOD
```

---

## GC-NUT10 · K dry/moist unknown

```text
NH4Ac known
sample handling unknown
```

Expected:

```text
METHOD_PARTIAL
```

No claim of high-confidence calibration.

---

## GC-NUT11 · Mg 42, method unknown

Expected:

```text
MG_UNKNOWN_BY_METHOD
```

not low.

---

## GC-NUT12 · Mg 42, confirmed NH4Ac

Expected:

```text
MG_LOW_BY_METHOD
```

under active reference parameter.

---

## GC-NUT13 · Mg share 6%, Mg concentration high

Expected:

```text
base-saturation share does not overwrite Mg supply facet
```

No duplicate Mg deficiency.

---

## GC-NUT14 · S = 4 mg/kg, method unknown

Expected:

```text
S_UNKNOWN_BY_METHOD
```

---

## GC-NUT15 · sulfate-S 14 ppm

Without valid crop/soil calibration:

```text
S state may remain UNKNOWN_BY_METHOD / interpretation limited
```

No automatic NOT_LOW.

---

## GC-NUT16 · S bundle

Coarse texture + low OM + wet/leaching season + responsive crop:

S mechanism may become stronger even when standalone soil S is not decisive.

---

## GC-NUT17 · P Olsen anomaly

Input:

```text
p_olsen = 2961 mg/kg
```

Expected:

```text
IMPORT_IDENTITY_DEFECT
HOLD
```

Forbidden arithmetic “repair”.

---

## GC-NUT18 · p_olsen omitted by typed runtime

Schema test must fail if raw data has a supported method observation that canonical input silently drops.

---

## GC-NUT19 · Zn DTPA 0.4 + corn

Expected:

```text
ZN_LOW_REFERENCE
→ strong contextual Zn response concern
```

---

## GC-NUT20 · Zn DTPA 0.4 + crop without validated response mapping

Expected:

```text
raw low-reference evidence
context force = UNKNOWN / no universal strong force
```

---

## GC-NUT21 · B raw value

No global boron fertilizer recommendation from Field Factor.

---

## GC-NUT22 · nitrate present

`NO3-N` remains seasonal evidence, not persistent P/K/Mg/S aggregate.

---

## GC-NUT23 · source conflict

Owner source says:

```text
K 171
```

alternate assigned source:

```text
K 94.8
```

Expected:

```text
NUTRIENT_SOURCE_CONFLICT_OPEN
```

No average 132.9.

---

## GC-NUT24 · critical decision conflict

If a crop/decision is highly sensitive to K and two source worlds lie on opposite sides of a validated boundary:

```text
CRITICAL_UNKNOWN
→ HOLD
```

may be valid.

---

## GC-NUT25 · no cross-element compensation

```text
P STRONG tension
K inactive
Mg inactive
```

does not become “nutrition medium”.

---

## GC-NUT26 · no hidden score

Structural acceptance test rejects:

```text
P severity + K severity + Mg severity + S severity
```

any sum/average/weighted aggregate.

---

## GC-NUT27 · same P atom in multiple mechanisms

P measurement may feed:

- P supply;
- pH×P availability;
- placement.

Shared lineage prevents duplicated voting inside the same decision task.

---

## GC-NUT28 · parameter change

Threshold/method version bump:

```text
RECALCULATE
→ CANDIDATE
```

not silent CURRENT rewrite.

---

# 25. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 25.1 Live runtime today

Current code:

```text
P Bray <10
K <100
```

and outputs one compound state:

```text
NUTRIENT_SUPPLY_LIMITED
or
NUTRIENT_SUPPLY_ADEQUATE
```

It is emitted only if P or K exists.

Mg and S are shown as measurements, but do not own states.

The causal text collapses:

```text
element stock
→ need for application
+ alkaline pH lowers P availability
```

into one persistent signal.

## 25.2 Defects

### D1 — aggregate state

```text
NUTRIENT_SUPPLY_ADEQUATE
```

violates Owner decision.

### D2 — `NOT_LOW` becomes positive

Current `ADEQUATE / SUPPORTS` overclaims.

### D3 — Mg/S information loss

They have values but no independent state.

### D4 — signal presence depends on P/K

Mg/S-only data cannot create the top-level signal correctly.

### D5 — method metadata lost

`SoilValuesV1` carries numeric values, not method fingerprints.

### D6 — P Bray applicability ignored

High-pH assigned protocol rows can be interpreted even when Bray is not appropriate.

### D7 — P Olsen missing from typed runtime

Raw JSON and typed consumer disagree.

### D8 — P Olsen raw anomaly uncontained

No explicit HOLD carrier.

### D9 — micros missing from FieldFactor input

Zn/Mn/Cu/Fe/B exist in raw data but are not available to the signal contract.

### D10 — source conflict not facet-level

Whole soil provenance exists, but nutrient-specific alternative observations/conflicts are not represented.

### D11 — no sampling-depth applicability

0–30 values are classified by thresholds without calibration-depth contract.

### D12 — no K sample-handling semantics

Dry/moist K issue is invisible.

## 25.3 Required runtime shape

Conceptual:

```yaml
CORE_C_NUTRIENT_SUPPLY:
  facets:
    P:
      observations: [...]
      active_observation:
      state:
      method_applicability:
      source_conflict:
      maturity:
      uncertainty:

    K: ...
    MG: ...
    S: ...

    micros:
      ZN: ...
      B: ...
      MN: ...
      CU: ...
      FE: ...
```

No single `state_code` represents all nutrients.

---

# 26. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 26.1 Current owner surface under old working cutoffs

Current 21 field-labelled rows:

```text
P <10     → 1 field
K <100    → 8 fields
P or K old-low → 9 fields
```

But this old count is **not** final method truth.

Why:

```text
P depth = 0–30 vs external calibration depth mismatch
K method absent in owner workbook
soil source conflict open
```

## 26.2 Final v0.2 expected owner-source states

### P

If `Bray` label is documentary confirmed:

```text
raw P visible 21/21
method = Bray
depth applicability = PARTIAL
source conflict = OPEN

1/21 crosses current provisional <10 cutoff
20/21 NOT_LOW_BY_METHOD under that narrow provisional cutoff
```

No `ADEQUATE`.

### K

Until SAT LAB method is proven:

```text
21/21 K raw values visible
21/21 K_UNKNOWN_BY_METHOD
```

The old 8/21 `<100` count remains a working audit statistic only.

### Mg

```text
21/21 raw visible
21/21 MG_UNKNOWN_BY_METHOD
```

until method is proven.

### S

```text
21/21 raw visible
21/21 S_UNKNOWN_BY_METHOD
```

because method is absent and general sulfate-S interpretation is weak.

## 26.3 Runtime protocol surface

Potentially:

- K/Mg can be method-classified as NH4Ac, but assignment remains modelled and depth/sample-handling limits apply;
- Bray P on high-pH fields becomes UNKNOWN rather than low;
- Olsen channel remains HOLD until repaired;
- Zn/Mn/Cu/Fe/B become visible method-aware facets;
- S remains UNKNOWN_BY_METHOD because method is null.

## 26.4 Net expected effect

v0.2 will likely show **more structured UNKNOWN and fewer false “adequate/limited” summaries**.

This is not loss of product value.

It is the correct basis for:

```text
Data Gap
→ acquisition
→ local calibration
→ stronger downstream decisions
```

---

# 27. SOURCE / AUTHORITY NOTES

## `SRC-NCERA13-SOIL-METHODS`

**Recommended Chemical Soil Test Procedures for the North Central Region**, NCERA-13 / NCR publication.

Use:

- method identity;
- Bray/Olsen;
- K and exchangeable cations;
- sulfate-S;
- DTPA micros;
- hot-water B;
- laboratory procedure is part of the result.

Role:

```text
METHOD REFERENCE
not Ukraine calibration authority
```

## `SRC-ISU-PM1688`

Iowa State University Extension.  
**A General Guide for Crop Nutrient and Limestone Recommendations in Iowa**.

Use:

- Bray not recommended in calcareous/high-pH soils;
- Olsen P separate scale;
- K NH4Ac calibrations;
- dry vs moist K difference;
- routine P/K lab variation;
- requirement that soil test interpretation be field-response calibrated.

Role:

```text
REFERENCE CALIBRATION
not direct ГОСПОДАРСТВО-ПІЛОТ production canon
```

## `SRC-UMN-SOIL-LAB`

University of Minnesota Soil Testing Laboratory methods.

Use:

- Bray-1 method;
- Olsen method for highly calcareous/high-pH soils;
- NH4Ac K/Ca/Mg;
- DTPA Zn/Cu/Fe/Mn;
- hot-water B.

## `SRC-UMN-CORN-NUTRIENTS`

University of Minnesota Extension, corn nutrient-management guidance.

Use as reference evidence for:

- P method category scales;
- K NH4Ac categories;
- Mg low reference around 0–50 ppm;
- DTPA Zn response reference, especially ≤0.5 / marginal to 0.75 ppm.

Crop applicability stays explicit.

## `SRC-NDSU-SULFUR`

North Dakota State University Extension.  
**Limitations of the Sulfate-sulfur Soil Test as a Predictor of Sulfur Response**.

Use:

- reject universal crop-neutral S soil-test threshold;
- make texture/OM/weather/history/crop context part of S mechanism.

## Project sources

- `AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx`;
- `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md`;
- Signal 03 pH;
- Signal 04 Base Saturation;
- Signal 05 Organic Matter;
- live `lib/engine/fieldFactor.ts`;
- live `lib/data/soil_analyses.ts`;
- live `data/soil_protocols/soil_analyses.v1.json`;
- current `main` verified before this contract.

---

# 28. ACCEPTANCE VERDICT

`CORE_C_NUTRIENT_SUPPLY` final v1 is accepted as a **method-specific multi-facet evidence signal** provided implementation respects all of the following:

1. P/K/Mg/S are independent mandatory facets.
2. No compound nutrient state.
3. No nutrient score.
4. `NOT_LOW_BY_METHOD` is neutral, not “adequate”.
5. `LOW_BY_METHOD` is not plant deficiency.
6. `LOW_BY_METHOD` does not calculate fertilizer rate.
7. `UNKNOWN_BY_METHOD ≠ SAFE`.
8. Method identity is part of the value.
9. Sampling depth is part of threshold applicability.
10. P Bray is not interpreted when method applicability fails.
11. Invalid Bray cannot then be double-counted with high-pH P tension.
12. P Olsen raw anomaly is HOLD, not guessed/repaired.
13. K dry/moist sample handling must be preserved.
14. Mg supply is not inferred from Mg base saturation.
15. S is not forced into a universal standalone threshold.
16. Zn is the strongest current micro candidate but remains crop/context scoped.
17. Other micros remain raw/method-aware unless a valid parameterization exists.
18. NO3-N stays seasonal/contextual, not persistent nutrient score.
19. Source conflict is first-class.
20. Provisional soil evidence cannot alone hard-block.
21. Cross-element forces never compensate.
22. Shared lineage prevents duplicate pH/P, CEC/K, Mg/base-saturation and S/OM votes.
23. Local calibration is versioned and Owner-approved.
24. Data Foundation owns raw/method/provenance; runtime consumes governed release truth.
25. Every threshold has authority, applicability, version and validation path.

---

# 29. NEXT SIGNAL

Після Owner review:

# `SIGNAL 07 · CORE_C_SOIL_ANALYSIS`

Це буде **evidence/readiness signal**, а не ще одна агрономічна сила.

Головні задачі:

- чи існує валідний soil-analysis package;
- sample identity / field assignment;
- lab/method completeness;
- depth/date/freshness;
- source conflicts;
- required/optional analyte coverage;
- quality flags;
- Data Gap routing;
- no double vote with pH/OM/nutrients/base saturation;
- direct bridge from Data Foundation → Field Factor canonical input service.
