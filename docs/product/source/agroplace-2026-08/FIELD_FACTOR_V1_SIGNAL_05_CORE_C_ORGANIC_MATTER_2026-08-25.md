<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 3345809816e9941f4d40e3be8d4bff5c9f85fdf72ba824b19060f720500691e2. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 05 · `CORE_C_ORGANIC_MATTER`
## Organic Matter / Organic Carbon: method identity, source conflict, water-buffering force, CEC lineage, comparable trend та local calibration

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** п’ятий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_C / CORE_C_ORGANIC_MATTER`  
**Не є runtime authorization:** реалізація тільки після завершення Final Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_C_ORGANIC_MATTER` у Field Factor v1 **не є одним ярликом `LOW / MEDIUM / GOOD / HIGH`, не є універсальним “плюсом родючості” і не має права автоматично створювати `CAPACITY`.**

Це persistent multi-facet signal, який відповідає на питання:

> **Що саме було виміряно — organic matter, organic carbon, humus або operational method value; яким методом, на якій глибині й коли; чи належить значення цьому полю; чи можна порівнювати його з іншими джерелами й роками; і які OM-залежні механізми можуть бути активовані downstream-контекстом?**

Фінальна конструкція:

```text
CORE_C_ORGANIC_MATTER
├─ ANALYTE_KIND
│  ├─ SOC
│  ├─ SOM / OM
│  ├─ HUMUS
│  ├─ LOI_MASS_LOSS
│  └─ METHOD_DEFINED_ORGANIC_INDEX
├─ RAW_VALUE
├─ METHOD_ID / METHOD_COMPLETENESS
├─ DEPTH / DATE / LAB
├─ VALUE_ORIGIN
├─ ASSIGNMENT_ORIGIN
├─ SOURCE_CONFLICT
├─ RELATIVE_RANK
├─ RELATIVE_GROUP (5 groups)
├─ SEPARATION_CONFIDENCE
├─ COMPARABLE_HISTORY
├─ PAIR_DELTA / TREND_STATUS
├─ WATER_MECHANISM_READINESS
├─ CEC_LINEAGE_REFERENCE
├─ STRUCTURE_MECHANISM_READINESS
└─ MODEL_APPLICABILITY FLAGS
```

### Головна архітектурна межа

Persistent `CORE_C_ORGANIC_MATTER` зберігає **method-specific organic-matter/carbon truth + facets**.

Він НЕ зберігає:

```text
"ґрунт добре тримає воду"
"поле витримає 3 тижні без дощу"
"CEC висока через органіку"
"N мінералізується X кг/га"
"структура добра"
"біологія активна"
"гербіцид розкладеться швидше"
```

Ці висновки виникають у named Layer-2 mechanisms:

```text
OM / SOC
× texture
× bulk density / structure
× rainfall / rain-gap
× CEC
× crop
× nutrient context
× active ingredient
× local evidence
→ contextual force
```

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What method-specific organic matter / organic carbon property has been established for this field,
with what provenance, source authority, comparability and uncertainty,
and which organic-matter-dependent mechanisms are eligible for contextual activation?
```

## 1.2 Людською мовою

Сигнал має сказати:

- що саме написано в протоколі: OM, SOM, SOC, humus чи інший показник;
- значення;
- метод;
- correction/calibration, якщо застосовувалась;
- чи видаляли / враховували inorganic carbon;
- глибину;
- дату;
- лабораторію;
- чи проба точно належить полю;
- чи є інше джерело з іншою величиною;
- де поле стоїть відносно інших полів **у порівнюваному reference set**;
- чи можна говорити про історичну зміну;
- де OM є лише context atom, а не самостійним доказом механізму.

## 1.3 На що сигнал НЕ відповідає

Сам `CORE_C_ORGANIC_MATTER` не визначає:

- plant-available water;
- rain-gap tolerance у днях;
- infiltration;
- aggregate stability;
- rooting depth;
- bulk density;
- CEC;
- N mineralization rate;
- microbial activity;
- soil health score;
- yield potential;
- fertilizer rate;
- pesticide persistence;
- universal “good soil” class.

---

# 2. ПРИНАЛЕЖНІСТЬ І МЕЖА

## 2.1 Що належить `CORE_C_ORGANIC_MATTER`

### Direct / source-native atoms

- OM / SOM %;
- SOC % or g/kg;
- humus %;
- LOI loss %;
- wet-oxidation result;
- dry-combustion organic carbon;
- method identity;
- correction factor;
- carbonate treatment;
- depth/date/lab;
- field assignment.

### Derived descriptors

- comparable-source relative rank;
- 5-group relative position;
- separation confidence;
- same-method pair delta;
- governed trend;
- source divergence;
- method completeness;
- model-applicability flags.

## 2.2 Що належить `CORE_B_WATER_BEHAVIOUR`

- modelled / measured water storage;
- rainfall/rain-gap contextual water response;
- satellite water-response proxy;
- persistent water-behaviour facets.

`CORE_B` may **reference** OM as one atom in a water mechanism.

It must not copy OM into a second independent “OM water score”.

## 2.3 Що належить `CORE_C_BASE_SATURATION`

- measured CEC;
- exchange-complex composition.

OM can explain part of CEC mechanistically, but measured CEC remains the actual CEC carrier.

## 2.4 Що належить `CORE_A_TEXTURE`

- texture;
- bulk density;
- physical/root evidence.

OM can interact with structure and BD, but does not own those measurements.

## 2.5 Що належить `MEM_E`

- actual response to management intervention.

An increase in OM after a management change is an observation, but causal attribution to a specific practice belongs to MEM_E and requires an evidence contract.

## 2.6 Layer 2

- OM water-buffer modifier;
- OM × texture structure mechanism;
- OM contribution to nutrient-retention context;
- OM-based N-mineralization prior;
- OM/pesticide sorption-degradation context;
- OM × local calibration.

---

# 3. АНАЛІТ / METHOD IDENTITY: OM ≠ SOC ≠ HUMUS

## 3.1 `SOC`

`Soil Organic Carbon` is a mass fraction of carbon in organic forms.

Preferred future high-authority carrier:

```text
SOC_BY_DRY_COMBUSTION
```

with inorganic-carbon handling where carbonates are relevant.

USDA-ARS reviews recommend automated dry combustion as the accurate reference approach for organic C/N determination.

## 3.2 `SOM / OM`

“Organic matter %” is often an **operational laboratory result**, not a fundamental single chemical analyte.

Its meaning depends on how it was derived:

- LOI;
- wet oxidation + conversion;
- combustion carbon × conversion factor;
- laboratory-specific calibration;
- other method.

Therefore:

```text
OM = 4.0%
```

without method is incomplete.

## 3.3 `HUMUS`

A source-reported “humus %” stays:

```text
HUMUS_SOURCE_REPORTED
```

until its method is known.

It is not silently renamed to:

```text
OM
SOC
```

## 3.4 `LOI`

Loss-on-ignition measures mass lost under a defined ignition procedure.

It can be useful, but:

- structural water;
- carbonates;
- clay mineral effects;
- ignition temperature/time

can affect the result.

LOI→SOC requires local/method calibration.

## 3.5 Wet oxidation / “Ox-Red”

Current runtime protocol metadata says:

```text
organic_matter_pct method = "Ox-Red"
```

This label is **not enough** to know:

- exact reagent/procedure;
- whether the value is OC or converted OM;
- oxidation recovery;
- correction factor;
- carbonate treatment.

Therefore current runtime OM carries:

```text
METHOD_LABEL_OX_RED
METHOD_PROCEDURE_INCOMPLETE
```

until documentary reconciliation.

## 3.6 No universal SOC↔SOM conversion

Forbidden:

```text
SOM = SOC × 1.724
```

as an automatic universal conversion.

The traditional 1.724 factor assumes 58% C in organic matter. Reviews show the conversion varies substantially among soils and methods; empirical factors around ~1.9–2.0 are common, but **no single factor is universal**.

Final rule:

```text
conversion allowed only by explicit method/calibration @ version
```

Otherwise preserve source-native analyte.

---

# 4. CANONICAL CARRIER

```yaml
organic_matter_carrier:
  analyte_kind:
    SOC
    SOM_OM
    HUMUS
    LOI_MASS_LOSS
    METHOD_DEFINED_ORGANIC_INDEX

  raw_value:
  raw_unit:

  method_id:
  method_family:
  method_procedure:
  correction_factor:
  carbonate_treatment:
  method_completeness:

  sampling_depth_cm:
  sample_date:
  laboratory:
  source_ref:

  value_origin:
  assignment_origin:
  assignment_note:

  uncertainty:
  source_conflict:
  comparable_reference_set:
```

### Rule

`raw_value` is never overwritten by a converted estimate.

A conversion creates a **new derived carrier** with:

```text
derived_from
conversion_rule
conversion_version
uncertainty
```

---

# 5. ДРАБИНА ДАНИХ

## 5.1 Premium

- field-labelled / GPS-traceable sample;
- depth/date known;
- dry-combustion SOC or another validated direct carbon method;
- carbonate handling known;
- lab/source known;
- uncertainty/repeatability available.

## 5.2 Standard

- field-labelled lab OM/humus value;
- exact analytical method documented;
- depth/date known;
- method-specific calibration documented.

## 5.3 Partial / method-incomplete

- field-labelled source value;
- analyte labelled OM;
- exact method unknown.

Current owner workbook is here.

## 5.4 Assignment-limited

- laboratory value measured;
- field assignment modelled.

Current runtime protocol surface is here.

## 5.5 Declared

Expert may declare:

```text
"органічний ґрунт"
"торфова ділянка"
"дуже малогумусний"
```

This is context/proxy only.

No numeric OM is invented.

## 5.6 External

Soil series / soil map may give an external organic-carbon/organic-matter prior.

It never replaces current field measurement.

## 5.7 HOLD

A mechanism can HOLD when:

- analyte identity is unresolved;
- two source worlds are incompatible;
- a PTF is outside its OM domain;
- trend requires comparable method but methods differ.

---

# 6. CURRENT ГОСПОДАРСТВО-ПІЛОТ SOURCE CONFLICT

## 6.1 Owner field-labelled workbook

Current 21 rows:

```text
OM range = 1.2–22.8%
```

Distribution:

```text
OM > 8%  = 14 / 21
OM ≥ 4%  = 19 / 21
OM < 2%  = 1 / 21
```

The source is:

```text
field-labelled
SAT LAB
31.03.2026
SOIL_AUTHORITY_CONFLICT_OPEN
```

but exact OM method is not documented in the workbook.

## 6.2 Internal coherence of the owner surface

Within those 21 rows:

```text
Pearson(OM, bulk density) ≈ -0.94
```

Higher OM and lower BD move together very strongly.

This is **not proof that the source is authoritative**, but it is important evidence that the high OM rows are not safely dismissible as random typos.

Possible explanations remain open:

- real organo-mineral / organic-rich soils;
- method-defined OM;
- transformed data;
- different campaign/spatial scope;
- source identity issue.

Correct response:

```text
FORENSIC RECONCILIATION
```

not arbitrary clipping.

## 6.3 Runtime protocol surface

Examples:

```text
cf01 protocol-assigned OM = 3.53%
cf02 protocol-assigned OM = 3.53%
```

The protocol source is:

```text
value_origin = MEASURED
assignment_origin = MODELLED
method label = Ox-Red
```

The same fields in the owner workbook are:

```text
cf01 = 12.3%
cf02 = 22.8%
```

These are materially different source worlds.

## 6.4 Final v1 behavior

```text
OM_SOURCE_CONFLICT_OPEN
```

No average.

No preference hidden in code.

Until authority resolution:

- field-labelled owner value may be used as provisional Field Factor carrier;
- conflicting protocol value remains visible evidence;
- confidence is reduced;
- OM alone cannot create hard gate;
- model applicability must respect the selected source’s domain.

---

# 7. DERIVATIONS / РОЗРАХУНКИ

# 7.1 Absolute value

Always preserve source-native absolute measurement.

No universal absolute “good/high” class is load-bearing in v1.

Current runtime thresholds:

```text
<2
2–3
3–4
≥4%
```

are retired as universal `LIMITATION/CAPACITY` states.

They may remain only as historical/source display until a method/soil-specific authority is accepted.

# 7.2 Relative rank and five groups

Owner decision: relative field differentiation remains useful even when separation is weak.

For a **same-method, same-depth, same-source comparable cohort**:

```text
percentile_position
→ VERY_LOW   0–20%
→ LOW       20–40%
→ MID       40–60%
→ HIGH      60–80%
→ VERY_HIGH 80–100%
```

Ties remain ties.

Always store:

```text
rank
group
reference_set
separation_confidence
```

The group is a **relative position**, not an absolute OM sufficiency class.

## 7.3 ГОСПОДАРСТВО-ПІЛОТ owner-workbook relative groups

Using current 21 field-labelled OM values:

```text
VERY_LOW   4 fields
LOW        4
MID        4
HIGH       4
VERY_HIGH  5
```

Three fields at `22.8%` remain tied at the top.

Because method identity and source authority are unresolved:

```text
separation_confidence = LOW
maturity = PROVISIONAL_LOCAL
```

## 7.4 Pair delta

Two comparable observations:

```text
PAIR_DELTA = current - previous
```

Output:

```text
PAIR_DELTA_POSITIVE
PAIR_DELTA_NEGATIVE
PAIR_DELTA_NEAR_ZERO
PAIR_NOT_COMPARABLE
```

This is **not a trend**.

## 7.5 Trend

`TREND_UP / TREND_DOWN` requires at minimum:

- ≥3 comparable observations;
- same analyte;
- same method/calibration;
- comparable depth;
- same field/spatial scope;
- time span sufficient to exceed short-term sampling noise;
- change larger than method + sampling repeatability.

The “≥3” rule is a `PROVISIONAL_LOCAL` v1 evidence floor, not a universal soil-science law.

## 7.6 Current four historical pairs

Owner workbook has two comparable-looking entries for:

```text
cf01  11.8 → 12.3
cf05  21.5 → 22.8
cf10  13.8 → 14.2
cf14  14.8 → 15.6
```

Final v1:

```text
PAIR_DELTA_OBSERVED
```

not:

```text
OM_TREND_UP
```

until method comparability and repeatability are established.

---

# 8. FACETS / STATES

## 8.1 Analyte facet

```text
OM_ANALYTE_SOC
OM_ANALYTE_SOM
OM_ANALYTE_HUMUS
OM_ANALYTE_LOI
OM_ANALYTE_METHOD_DEFINED
OM_ANALYTE_UNKNOWN
```

## 8.2 Measurement facet

```text
OM_VALUE_MEASURED_METHOD_COMPLETE
OM_VALUE_MEASURED_METHOD_PARTIAL
OM_VALUE_SOURCE_REPORTED
OM_VALUE_DECLARED
OM_VALUE_UNKNOWN
```

## 8.3 Source facet

```text
OM_SOURCE_SINGLE_CONFIRMED
OM_SOURCE_SINGLE_ASSIGNMENT_MODELLED
OM_SOURCE_MULTIPLE_CONSISTENT
OM_SOURCE_CONFLICT_OPEN
OM_SOURCE_UNRESOLVED
```

## 8.4 Relative-position facet

```text
OM_RELATIVE_VERY_LOW
OM_RELATIVE_LOW
OM_RELATIVE_MID
OM_RELATIVE_HIGH
OM_RELATIVE_VERY_HIGH
```

with:

```text
rank
reference_set
separation_confidence
```

## 8.5 History facet

```text
OM_HISTORY_ABSENT
OM_PAIR_DELTA_POSITIVE
OM_PAIR_DELTA_NEGATIVE
OM_PAIR_DELTA_NEAR_ZERO
OM_TREND_UP
OM_TREND_DOWN
OM_TREND_STABLE
OM_HISTORY_NOT_COMPARABLE
```

## 8.6 Model-applicability facet

```text
OM_MODEL_IN_DOMAIN
OM_MODEL_OUT_OF_DOMAIN
OM_MODEL_DOMAIN_UNKNOWN
```

Named per model:

```text
SR2006_OM_OUT_OF_DOMAIN
```

## 8.7 Mechanism readiness

```text
OM_WATER_CONTEXT_READY
OM_WATER_CONTEXT_PROVISIONAL
OM_CEC_CONTEXT_READY
OM_STRUCTURE_CONTEXT_REQUIRES_EVIDENCE
OM_MINERALIZATION_CONTEXT_PROVISIONAL
OM_PESTICIDE_CONTEXT_REQUIRES_AI
```

---

# 9. METHODS / PARAMETERS

## 9.1 Required Method Registry entries

```text
OM-M01  analyte identity / source-native semantics
OM-M02  SOC dry-combustion method
OM-M03  wet-oxidation method identity
OM-M04  LOI method identity
OM-M05  SOC↔SOM conversion rule
OM-M06  source-conflict policy
OM-M07  5-group relative mapping
OM-M08  separation-confidence method
OM-M09  pair-delta comparability
OM-M10  trend evidence contract
OM-M11  OM-water contextual mapping
OM-M12  OM×CEC shared-lineage rule
OM-M13  OM-structure mechanism
OM-M14  OM-mineralization interface
OM-M15  OM-pesticide interface
OM-M16  model-domain gate (Saxton–Rawls etc.)
```

## 9.2 Parameters removed from current runtime

Retire as universal decision thresholds:

```text
OM <2 = LIMITATION
OM 2–3 = MEDIUM
OM 3–4 = GOOD
OM ≥4 = HIGH/CAPACITY
```

They do not have enough method/soil applicability authority to drive v1 decisions globally.

## 9.3 Forbidden conversion constants

No global:

```text
SOC × 1.724 → SOM
SOC × 2.0 → SOM
```

without method calibration.

## 9.4 Forbidden water coefficient

No global:

```text
1% OM = 15 mm water
1% OM = 20 mm water
1% OM = X rain-free days
```

as a persistent or universal rule.

---

# 10. MATURITY

## 10.1 Source-native direct measurement

If analyte/method/field assignment fully known:

```text
PROVEN measurement
```

## 10.2 Current owner workbook OM

```text
PARTIAL / PROVISIONAL_LOCAL
```

Why:

- field-labelled;
- current values available;
- method identity incomplete;
- source conflict open.

## 10.3 Current runtime protocol OM

```text
PARTIAL
```

Why:

- measured value;
- method label `Ox-Red`;
- exact procedure incomplete;
- field assignment modelled.

## 10.4 Current `OM ≥2% → CAPACITY`

```text
WRONG
```

as universal Field Factor semantics.

## 10.5 OM water role

```text
SOURCE_SUPPORTED direction
PROVISIONAL_LOCAL force mapping
```

Direction is supported; exact contextual force requires texture/context/local validation.

## 10.6 OM→CEC role

```text
SOURCE_SUPPORTED causal contribution
```

but does not become an independent positive vote when CEC is already measured.

---

# 11. UNCERTAINTY

## 11.1 Independent axes

```text
analyte_uncertainty
method_uncertainty
conversion_uncertainty
assignment_uncertainty
sampling_uncertainty
spatial_uncertainty
temporal_uncertainty
source_conflict
mechanism_uncertainty
```

## 11.2 Method differences are not ordinary measurement error

If one source reports 3.5% and another 12–23%, do not create:

```text
OM = 12 ± 9
```

This is:

```text
SOURCE / METHOD WORLD CONFLICT
```

## 11.3 High OM values

Very high values trigger:

```text
SOURCE_REVIEW
MODEL_DOMAIN_REVIEW
SOIL_TYPE / SUBSTRATE REVIEW
```

They do not trigger automatic rejection.

## 11.4 Spatial scope

Composite 0–30 cm sample is not exact whole-field OM.

Future zonal sampling should preserve zone identity.

---

# 12. SHARED LINEAGE / DOUBLE COUNTING

## 12.1 OM across `CORE_B`, `CORE_C_BASE_SATURATION`, `CORE_A`

One OM measurement = one atom.

It may inform:

- water mechanism;
- CEC explanation;
- structure mechanism;
- BD interpretation.

But those are **different contextual mechanisms**, not four independent positive votes in one task.

## 12.2 OM + CEC

If measured CEC exists:

```text
CEC_CATION_RETENTION_CONTEXT
```

must not add:

```text
measured CEC force
+
OM-derived CEC force
```

OM explains the substrate; CEC carries the measured capacity.

If CEC is missing, OM + texture may create:

```text
CEC_PROXY_CONTEXT
```

with lower confidence.

## 12.3 OM + AWC

If a PTF already uses OM as input:

```text
AWC_PTF(OM, texture...)
```

do not additionally add an independent OM-water contribution to the **same water-storage mechanism**.

The contextual engine must know:

```text
OM consumed_inside_PTF = true
```

to prevent double counting.

OM may still be relevant to a separate structure/infiltration mechanism.

## 12.4 OM + bulk density / structure

Strong OM–BD correlation in current owner data does not mean:

```text
high OM
+
low BD
= two independent water votes
```

They may be manifestations of one substrate state.

Shared lineage must be explicit.

---

# 13. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

# 13.1 `OM_WATER_BUFFER_MODIFIER`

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

# 14. 7-LEVEL FORCE MAPPING — GENERAL RULES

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

## 14.1 OM itself does not have a global force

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

## 14.2 Current soil conflict

Current OM source conflict means:

```text
hard_gate_permission = false
```

for OM-only gates.

A contextual water force may still be high, but confidence/source maturity remains low/partial.

---

# 15. CONSUMERS

## 15.1 Water / Crop / Hybrid / Seeding

Reads OM only through named water/structure mechanisms.

High OM does not automatically raise:

```text
crop score
hybrid score
density
```

## 15.2 Nutrition

Reads:

- OM/SOC level;
- trend;
- mineralization prior;
- CEC shared context;
- amendment/management history via MEM_E where relevant.

No numeric N recommendation from OM alone.

## 15.3 Protection

Reads OM only through substance-specific sorption/degradation mechanisms.

## 15.4 Tillage / Residue

Can read OM as one structural/residue-management context.

## 15.5 Field Rating / MEM_D

OM does not directly increase Field Rating.

Any observed performance relation remains separate evidence and can become local calibration only after proper analysis.

---

# 16. LOCAL CALIBRATION

## 16.1 Central role

OM is a particularly strong candidate for local calibration because:

- total OM is stable enough to persist;
- water/structure response is field-specific;
- method/source can be standardized over time;
- repeated actuals can test contextual mappings.

## 16.2 What can be calibrated

- OM-water force by texture;
- OM × rain-gap response;
- OM × establishment;
- OM × BD/structure;
- OM × CEC retention behavior;
- local OM trend;
- management response to residue/cover/tillage.

## 16.3 What is not causal evidence

```text
high OM field
+
high yield
```

does not prove OM caused yield.

Need:

- cross-context mechanism;
- repeated comparable years;
- within-field changes;
- trials/contrasts where possible.

## 16.4 Calibration lifecycle

```text
LOCAL_EVIDENCE
→ CALIBRATION_PROPOSAL
→ old/new mapping comparison
→ backtest
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

---

# 17. RECALCULATION TRIGGERS

Trigger `CORE_C_ORGANIC_MATTER` candidate on:

- new comparable OM/SOC test;
- analyte/method correction;
- field-assignment correction;
- soil-source authority resolution;
- new historical comparable sample;
- field split/merge;
- Parameter Registry version;
- accepted local calibration.

Do not change persistent OM from:

- rain;
- one cover crop season;
- residue application alone;
- forecast;
- visual “dark soil” impression;
- fertilizer recommendation.

---

# 18. DATA GAPS / ACQUISITION

## 18.1 Current critical gaps

1. Exact owner-workbook OM method.
2. Exact semantics of SAT LAB “OM %”.
3. Exact procedure behind runtime `Ox-Red`.
4. Whether runtime result is direct OM, OC, or converted value.
5. Correction factor / recovery.
6. Carbonate treatment.
7. Sample→field assignment for protocol source.
8. Explanation of owner vs protocol source-world divergence.
9. Method repeatability needed for trend.
10. Spatial within-field OM distribution.

## 18.2 Forensic route first

Obtain original lab documentation for both surfaces:

- protocol;
- analytical method;
- lab reporting definition;
- calibration/conversion;
- sample identifiers;
- depth;
- GPS/field labels;
- chain of custody.

## 18.3 Targeted resampling if unresolved

Contrast fields:

```text
cf02  owner OM 22.8 / very low BD
cf06  owner OM 2.0 / high BD
cf17  high OM + drainage/wetness context
```

Preferred new analysis bundle:

```text
SOC dry combustion
+ source-lab OM method in parallel
+ bulk density by depth
+ texture
+ inorganic carbon/carbonate where relevant
```

This directly tests source/method worlds.

---

# 19. GOLDEN CASES

## GC-OM01 · OM without method

Input:

```text
OM = 8%
method = unknown
```

Expected:

```text
OM_VALUE_SOURCE_REPORTED
OM_METHOD_UNKNOWN
```

Forbidden:

```text
OM_HIGH_CAPACITY
```

---

## GC-OM02 · SOC ≠ OM

Input:

```text
SOC = 2.5%
```

Expected:

```text
SOC measured
```

No automatic:

```text
OM = 4.31%
```

---

## GC-OM03 · 1.724 conversion forbidden

Unless explicit source calibration exists.

---

## GC-OM04 · LOI without calibration

Expected:

```text
LOI_MASS_LOSS
```

not canonical SOC.

---

## GC-OM05 · owner vs runtime source conflict

```text
cf02 owner = 22.8%
protocol = 3.53%
```

Expected:

```text
OM_SOURCE_CONFLICT_OPEN
```

No average.

---

## GC-OM06 · high OM + low BD not rejected

```text
OM = 22.8
BD = 0.53
```

Expected:

```text
SOURCE_REVIEW
SUBSTRATE_REVIEW
```

not automatic `REJECTED`.

---

## GC-OM07 · relative group

Same-source cohort ranks `cf07=1.2%` very low.

Expected:

```text
OM_RELATIVE_VERY_LOW
reference_set present
separation confidence present
```

No absolute deficiency claim.

---

## GC-OM08 · tied top fields

Three `22.8%` fields remain tied.

No arbitrary rank 1/2/3.

---

## GC-OM09 · pair delta is not trend

```text
cf01 11.8 → 12.3
```

Expected:

```text
PAIR_DELTA_POSITIVE
```

not `TREND_UP`.

---

## GC-OM10 · non-comparable methods

2025 LOI, 2026 wet oxidation.

Expected:

```text
OM_HISTORY_NOT_COMPARABLE
```

---

## GC-OM11 · Saxton–Rawls out of domain

OM source >8%:

```text
SR2006_OM_OUT_OF_DOMAIN
```

No canonical clipping to 8%.

---

## GC-OM12 · sensitivity scenario

`OM_used=8%` may be shown only as:

```text
SENSITIVITY_SCENARIO
```

not field truth.

---

## GC-OM13 · OM water force varies with texture

Same OM relative group:

```text
sandy field → stronger water-buffer force
clayey field → weaker incremental water force
```

This proves contextual mapping.

---

## GC-OM14 · OM already consumed by PTF

If water storage model already includes OM:

```text
OM_WATER_BUFFER_MODIFIER
```

cannot independently add the same storage contribution.

---

## GC-OM15 · measured CEC exists

OM cannot add a second cation-retention vote.

---

## GC-OM16 · CEC missing

OM + texture may create a low-confidence CEC proxy.

---

## GC-OM17 · high OM does not prove good structure

No aggregate/infiltration evidence:

```text
STRUCTURE = UNKNOWN
```

---

## GC-OM18 · OM does not create numeric N credit

No automatic kg N/ha.

---

## GC-OM19 · pesticide context

Without active ingredient identity:

```text
OM_PESTICIDE_CONTEXT = UNKNOWN/INACTIVE
```

No generic carryover force.

---

## GC-OM20 · no hidden score

Structural test proves no:

```text
OM water +
OM CEC +
OM structure +
OM biology
→ OM SCORE
```

---

## GC-OM21 · parameter bump

New OM-water mapping version:

```text
CANDIDATE
```

not silent CURRENT rewrite.

---

# 20. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 20.1 Live runtime today

Current `fieldFactor.ts`:

```text
om.low  = 2.0
om.good = 3.0
om.high = 4.0
```

and emits:

```text
OM_LOW
OM_MEDIUM
OM_GOOD
OM_HIGH
```

with:

```text
OM <2     → LIMITATION / CONSTRAINS
OM ≥2     → CAPACITY / BUFFERS
```

Causal text:

```text
organic matter
→ water and cation retention
→ microbial degradation of residues
```

This compresses several different mechanisms into one persistent force.

## 20.2 Final v1 change

### Current

```text
OM = 4.2%
→ OM_HIGH
→ CAPACITY
→ BUFFERS
```

### Final

```text
OM / SOC value
+ analyte
+ method
+ source
+ relative group
+ trend/comparability
+ model applicability
→ neutral/mechanism-ready facets
```

Layer 2 decides force.

## 20.3 Required runtime changes

1. Replace scalar OM state with facet bundle.
2. Add analyte identity.
3. Add method family/procedure.
4. Add conversion provenance.
5. Add field assignment/source alternatives.
6. Add source conflict.
7. Add 5 relative groups + reference set.
8. Add separation confidence.
9. Add pair delta / trend evidence.
10. Add model-domain flags.
11. Remove universal 2/3/4 decision semantics.
12. Remove `CAPACITY` merely because OM≥2.
13. Remove generic “water + cations + microbial decay” as one causal voice.
14. Add OM shared-lineage with CORE_B/CEC/PTF.
15. Add Mechanism Registry links.
16. Add Golden Cases OM01–OM21.

---

# 21. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 21.1 Old v0.1

```text
OM_HIGH_BY_WORKING_CLASS__SOURCE_REVIEW  14
OM_HIGH_BY_WORKING_CLASS                  5
OM_MEDIUM_BY_WORKING_CLASS                1
OM_LOW_BY_WORKING_CLASS                   1
```

The old `<2 / 2–3 / 3–4 / ≥4` class has almost no discrimination because 19/21 fields are ≥4% in the owner source.

## 21.2 Final v0.2

All 21 fields carry:

```text
raw OM source value
analyte/method status
source conflict
relative rank
5-group position
separation confidence
water/CEC/structure readiness
```

Expected relative-group distribution from owner field-labelled source:

```text
VERY_LOW   4
LOW        4
MID        4
HIGH       4
VERY_HIGH  5
```

This is **descriptive position**, not soil-health scoring.

## 21.3 Source conflict

Expected:

```text
21/21:
OM_SOURCE_CONFLICT_OPEN
```

until D1 reconciliation.

## 21.4 Historical pair data

Only four fields have current+prior rows in the workbook.

They remain:

```text
PAIR_DELTA
```

not trend.

## 21.5 Water PTF

For owner-source OM:

```text
14/21 >8%
```

therefore Saxton–Rawls 2006 OM applicability gate is open/problematic.

No production AWC from clipped OM.

---

# 22. SOURCE / AUTHORITY NOTES

## `SRC-MINASNY-MCBRATNEY-2018`

Minasny, B. & McBratney, A.B.  
*Limited effect of organic matter on soil available water capacity.*  
European Journal of Soil Science 69:39–47.  
DOI: `10.1111/ejss.12475`

Use:

- OM/OC water effect is real but modest on average;
- texture dependence is substantial;
- no universal popular “X mm per 1% OM” coefficient.

## `SRC-HUDSON-1994`

Hudson, B.D.  
*Soil organic matter and available water capacity.*  
Journal of Soil and Water Conservation 49:189–194.  
DOI: `10.1080/00224561.1994.12456850`

Use:

- strong positive OM–AWC association within texture groups in historical data;
- confirms that OM belongs in the water-mechanism bundle.

Interpret together with later meta-analysis, not as universal conversion.

## `SRC-PRIBYL-2010`

Pribyl, D.W.  
*A critical review of the conventional SOC to SOM conversion factor.*  
Geoderma 156:75–83.

Use:

- reject universal 1.724 SOC→SOM conversion.

## `SRC-JENSEN-2018`

Jensen et al.  
*Converting loss-on-ignition to organic carbon content in arable topsoil: pitfalls and proposed procedure.*  
European Journal of Soil Science.

Use:

- LOI→SOC conversion is soil/method dependent;
- generic 0.58/1.724 conversion can be misleading.

## `SRC-USDA-ARS-OM-METHOD`

USDA-ARS review on measurement of soil organic C/N.

Use:

- dry combustion recommended as accurate direct C method;
- LOI/wet oxidation are method-specific alternatives with limitations.

## `SRC-NRCS-CEC-OM`

USDA-NRCS Soil Survey Laboratory Methods / CEC guidance.

Use:

- organic matter contributes strongly to exchange capacity;
- OM CEC ranges are broad;
- no direct “OM% → measured field CEC” shortcut.

## Project evidence

- ГОСПОДАРСТВО-ПІЛОТ calculation workbook v0.1;
- Block 8.1 audit;
- Claude deep audit;
- Final Resolution Sweep;
- `SIGNAL 02 CORE_B_WATER_BEHAVIOUR`;
- `SIGNAL 04 CORE_C_BASE_SATURATION`;
- live `fieldFactor.ts`;
- live `soil_analyses.v1.json`.

---

# 23. ACCEPTANCE VERDICT

`CORE_C_ORGANIC_MATTER` final v1 is accepted as a **method-specific, source-aware, multi-facet organic matter/carbon signal**, provided implementation respects:

1. OM, SOC, humus and LOI are not silently interchangeable.
2. Method is part of the number.
3. No universal SOC↔SOM conversion.
4. No automatic `OM≥2 → CAPACITY`.
5. No universal `1% OM = X mm water`.
6. OM remains a real contextual water-buffering force.
7. OM-water force is texture/context dependent.
8. Relative 5-group position is descriptive and carries reference set + separation confidence.
9. Source conflict remains first-class.
10. High OM values are reviewed, not arbitrarily clipped.
11. Saxton–Rawls out-of-domain values generate a model gate, not data correction.
12. OM consumed inside a PTF cannot vote again in the same water-storage mechanism.
13. OM and measured CEC share lineage; no double vote.
14. OM alone does not prove good structure.
15. OM alone does not produce numeric N mineralization.
16. OM/pesticide effects are substance-specific.
17. Two observations create pair delta, not trend.
18. Trend requires method/depth/spatial comparability and repeatability.
19. All force is contextual Layer 2 output.
20. Local calibration is governed and versioned.

---

# 24. NEXT SIGNAL

Після Owner review:

# `SIGNAL 06 · CORE_C_NUTRIENT_SUPPLY`

Головні задачі:

- окремі P/K/Mg/S/micro facets;
- exact method identity;
- `LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN`;
- не називати `NOT_LOW` “adequate”;
- method × pH/carbonate applicability;
- crop/context-specific force;
- antagonism only as named mechanisms;
- no nutrient score;
- source conflict and Foundation/data-owner path.
