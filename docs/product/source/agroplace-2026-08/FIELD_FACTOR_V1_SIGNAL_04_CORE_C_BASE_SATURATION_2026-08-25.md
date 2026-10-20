<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 462dc75515deb424a4b3a4786b9d642f70b734a48ab26e13c42f032aeda44e43. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 04 · `CORE_C_BASE_SATURATION`
## Обмінний комплекс ґрунту: CEC, source-reported cation shares, sodicity follow-up, method authority та anti-BCSR contract

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** четвертий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_C / CORE_C_BASE_SATURATION`  
**Не є runtime authorization:** реалізація тільки після завершення Final Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_C_BASE_SATURATION` у Field Factor v1 **не є “балансом катіонів”, fertility score, доказом достатності Ca/Mg/K або рекомендацією доводити ґрунт до “ідеальних” співвідношень.**

Це persistent multi-facet signal, який відповідає на питання:

> **Яка ємність і фактичний/заявлений склад обмінного комплексу цього поля за конкретним методом, наскільки цим значенням можна довіряти, чи є підстави для окремих механізмів — кислотності, катіонного утримання, Na/sodicity або конкретних nutrient interactions — і де закінчується доказ?**

Фінальна конструкція:

```text
CORE_C_BASE_SATURATION
├─ CEC_VALUE
├─ CEC_METHOD / DENOMINATOR
├─ CEC_METHOD_COMPLETENESS
├─ CA_SHARE_REPORTED
├─ MG_SHARE_REPORTED
├─ K_SHARE_REPORTED
├─ NA_SHARE_REPORTED
├─ H_SHARE_REPORTED
├─ AL_SHARE_REPORTED (якщо реально є)
├─ CATION_SUM_QC
├─ TOTAL_BASE_SATURATION (тільки якщо метод дозволяє порахувати)
├─ SOURCE / ASSIGNMENT STATUS
├─ SOURCE_CONFLICT
├─ RELATIVE_POSITION (optional, same-method cohort only)
└─ MECHANISM_READINESS
```

### Критичне рішення

Current runtime:

```text
Ca ≥ 85%
→ CA_DOMINANT
→ LIMITATION
→ "надлишок Ca витісняє Mg і K"
```

**відхиляється як занадто сильний causal claim.**

У final v1:

```text
Ca = 90%
→ CA_SHARE_90_SOURCE_REPORTED
→ descriptive facet
```

І тільки окремий named mechanism, який бачить:

- actual Mg/K soil-test states;
- method;
- crop;
- pH/carbonate context;
- tissue/response evidence where needed,

може створити contextual tension.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What is the method-specific capacity and composition of this field's soil exchange complex,
what evidence supports those measurements and their assignment,
and which exchange-complex mechanisms are eligible for contextual activation?
```

## 1.2 Людською мовою

Сигнал має відповісти:

- яка CEC/ECEC реально виміряна або розрахована;
- яким методом;
- при якому pH методу;
- які exchangeable cations реально виміряні;
- які % Ca/Mg/K/Na/H/Al повідомила лабораторія;
- від якого denominator ці проценти пораховані;
- чи сума логічно сходиться;
- чи є carbonates/salts, які роблять певний метод ненадійним;
- чи значення точно належать цьому полю;
- чи є конфлікт іншого джерела;
- чи є підтверджений Na/sodicity concern;
- чи потрібні додаткові дані для конкретного nutrient mechanism.

## 1.3 На що сигнал НЕ відповідає

Сам `CORE_C_BASE_SATURATION` не визначає:

- “ідеальний” Ca:Mg:K ratio;
- fertility score;
- nutrient sufficiency;
- fertilizer rate;
- gypsum rate;
- lime rate;
- “good/bad soil”;
- water-holding truth;
- K deficiency;
- Mg deficiency;
- Ca deficiency;
- sodicity лише з high pH;
- infiltration limitation без окремого mechanism evidence.

---

# 2. ПРИНАЛЕЖНІСТЬ І МЕЖА

## 2.1 Що належить цьому signal

### Capacity / denominator

- CEC;
- ECEC;
- CEC-7;
- sum-of-cations CEC;
- method identity;
- method pH;
- unit.

### Exchange complex composition

- Ca share;
- Mg share;
- K share;
- Na share / ESP only if denominator/method establishes that it really is ESP;
- H share;
- Al share;
- total base saturation when legitimately derivable.

### QC / authority

- cation sum;
- source method completeness;
- carbonate/salt interference flag;
- source conflict;
- assignment provenance;
- same-method historical comparability.

## 2.2 Що належить іншим signals

### `CORE_C_NUTRIENT_SUPPLY`

- Ca/Mg/K concentration/status by extraction method;
- Mg_LOW_BY_METHOD;
- K_LOW_BY_METHOD;
- element sufficiency/tension.

### `CORE_C_PH`

- pH;
- acidity/alkalinity reaction class.

### `CORE_C_ORGANIC_MATTER`

- OM.

### `CORE_B_WATER_BEHAVIOUR`

- water-related use of CEC as a proxy/context.

Important:

**Raw CEC has one source of truth in `CORE_C_BASE_SATURATION`; `CORE_B` may reference this facet but must not create a second independent CEC fact or vote.**

### Layer 2

- K–Mg uptake tension;
- sodicity/structure tension;
- cation-retention / nutrient-leaching context;
- acidity exchange-complex mechanism;
- amendment strategy.

---

# 3. ВИМІРИ Й АТОМИ

## 3.1 Canonical carrier

```yaml
exchange_complex_measurement:
  cec_value:
  cec_unit:
  cec_method:
  cec_method_ph:
  cec_denominator_kind:
  ca_value:
  mg_value:
  k_value:
  na_value:
  h_value:
  al_value:
  cation_units:
  ca_share_pct:
  mg_share_pct:
  k_share_pct:
  na_share_pct:
  h_share_pct:
  al_share_pct:
  total_base_saturation_pct:
  sampling_depth_cm:
  sample_date:
  laboratory:
  source_ref:
  value_origin:
  assignment_origin:
  assignment_note:
  carbonate_status:
  salinity_status:
  uncertainty:
```

## 3.2 CEC is method-specific

`CEC = 30` without method is incomplete.

Possible distinct carriers include:

```text
CEC_NH4OAC_PH7
ECEC
SUM_OF_CATIONS_CEC
OTHER
```

NRCS explicitly notes that CEC obtained at different method pH or with different index cations can differ; method must be known before comparing values.

## 3.3 Base saturation is denominator-dependent

Where method is legitimate:

```text
base_saturation_pct
=
sum(exchangeable_base_cations)
/
CEC_denominator
× 100
```

But this formula is only meaningful if:

- base cations and denominator are method-compatible;
- carbonates/salts do not invalidate the calculation;
- unit conversions are correct.

No generic recomputation from unrelated columns.

## 3.4 Source-reported percentages

If a laboratory/workbook reports:

```text
Ca% Mg% K% Na% H%
```

but CEC/method is absent, v1 stores them as:

```text
SOURCE_REPORTED_CATION_SHARES
```

not as fully verified:

```text
NH4OAc base saturation
ESP
```

That distinction is critical for current ГОСПОДАРСТВО-ПІЛОТ owner workbook.

## 3.5 Cation sum QC

If source-reported shares are intended to partition the exchange complex:

```text
SUM = Ca% + Mg% + K% + Na% + H% + Al%
```

Possible QC:

```text
SUM_WITHIN_TOLERANCE
SUM_NOT_100_BUT_EXPLAINED
SUM_INCOMPLETE
SUM_CONFLICT
```

Exact tolerance belongs Parameter Registry.

This is **quality control**, not agronomic force.

---

# 4. ДРАБИНА ДАНИХ

## 4.1 Premium

- field-labelled sample;
- known depth/date;
- cation extraction method;
- CEC method/denominator;
- source-native Ca/Mg/K/Na/H/Al;
- carbonates/EC status where method-sensitive;
- traceable lab/source.

## 4.2 Standard

- field-labelled lab values;
- cation shares reported;
- denominator/method partly documented;
- depth/date known.

Current owner workbook is near this class for cation shares but **CEC is blank and exact percent-saturation method is not established**.

## 4.3 Provisional / assignment-limited

- values measured by lab;
- field assignment modelled.

Current runtime protocol surface:

```text
value_origin = MEASURED
assignment_origin = MODELLED
```

Therefore the exchange-complex state remains assignment-limited.

## 4.4 Declared

Expert may declare:

```text
"солонцювата пляма"
"карбонатний ґрунт"
```

but this is context/proxy, not numeric ESP or CEC.

## 4.5 External

Soil map/series can provide:

```text
EXTERNAL_CEC_PRIOR
SODICITY_PRIOR
```

but does not replace field lab values.

## 4.6 HOLD / critical unknown

A decision that depends on confirmed sodicity or confirmed cation status can HOLD when:

- denominator unknown;
- field assignment unresolved;
- Na method unknown;
- EC/SAR context missing;
- source worlds conflict materially.

---

# 5. DERIVATIONS / РОЗРАХУНКИ

# 5.1 CEC

Persist raw method-specific CEC.

Do not normalize all methods into one “canonical CEC” unless a validated conversion exists.

## 5.2 Total base saturation

Calculate only when method contract is complete.

Otherwise:

```text
TOTAL_BASE_SATURATION_NOT_DERIVED
```

## 5.3 Ca/Mg/K/Na/H/Al shares

Source-native shares remain measurements/descriptors.

They do not become nutrient sufficiency states.

## 5.4 Relative position

For same-method, same-depth, same-source comparable cohort only:

```text
relative_rank
relative_group:
  VERY_LOW
  LOW
  MID
  HIGH
  VERY_HIGH
separation_confidence
reference_set
```

Allowed for:

- CEC;
- Ca share;
- Mg share;
- K share;
- Na share.

But relative rank **does not create agronomic force by itself**.

## 5.5 Source divergence

Two sources are not averaged.

Example:

```text
owner workbook:
  Ca share 74–92
  H share 0–20
  CEC missing

runtime protocol surface:
  CEC present
  Ca share often ~90+
  H frequently 0
  assignment modelled
```

Result:

```text
EXCHANGE_COMPLEX_SOURCE_CONFLICT_OPEN
```

until soil reconciliation.

---

# 6. FACETS / STATES

## 6.1 CEC facet

```text
CEC_MEASURED_METHOD_COMPLETE
CEC_MEASURED_METHOD_INCOMPLETE
CEC_SOURCE_REPORTED
CEC_UNKNOWN
CEC_SOURCE_CONFLICT
```

Optional descriptive relative state:

```text
CEC_RELATIVE_VERY_LOW
CEC_RELATIVE_LOW
CEC_RELATIVE_MID
CEC_RELATIVE_HIGH
CEC_RELATIVE_VERY_HIGH
```

with separation confidence.

## 6.2 Cation-share facets

```text
CA_SHARE_REPORTED(value)
MG_SHARE_REPORTED(value)
K_SHARE_REPORTED(value)
NA_SHARE_REPORTED(value)
H_SHARE_REPORTED(value)
AL_SHARE_REPORTED(value)
```

No global good/bad state.

## 6.3 Source-reported high/low flags

For UI/filtering only, not causal truth:

```text
CA_SHARE_HIGH_RELATIVE
MG_SHARE_LOW_RELATIVE
K_SHARE_LOW_RELATIVE
NA_SHARE_HIGH_RELATIVE
```

These may be farm-relative descriptors with explicit reference set.

They must never be named:

```text
CA_EXCESS
MG_DEFICIENCY
K_DEFICIENCY
SODIC
```

without mechanism-specific evidence.

## 6.4 Sodicity facet

Only if method establishes valid ESP/equivalent:

```text
ESP_MEASURED
ESP_BELOW_GENERAL_SODIC_THRESHOLD
ESP_ELEVATED
ESP_HIGH
ESP_VERY_HIGH
ESP_EXTREME
```

If source merely says `Na%=x` and denominator is unknown:

```text
NA_SHARE_SOURCE_REPORTED
```

not ESP.

## 6.5 Method facet

```text
EXCHANGE_METHOD_COMPLETE
EXCHANGE_METHOD_PARTIAL
EXCHANGE_METHOD_UNKNOWN
EXCHANGE_METHOD_CARBONATE_INTERFERENCE_RISK
EXCHANGE_METHOD_CONFLICT
```

## 6.6 Source facet

```text
EXCHANGE_SOURCE_SINGLE_CONFIRMED
EXCHANGE_SOURCE_SINGLE_ASSIGNMENT_MODELLED
EXCHANGE_SOURCE_MULTIPLE_CONSISTENT
EXCHANGE_SOURCE_CONFLICT_OPEN
```

---

# 7. METHODS / PARAMETERS

## 7.1 Required Method Registry entries

```text
BS-M01  CEC measurement / method identity
BS-M02  ECEC method
BS-M03  source-reported cation-share semantics
BS-M04  total-base-saturation calculation
BS-M05  cation-sum QC
BS-M06  source-conflict policy
BS-M07  carbonate/salt interference gate
BS-M08  ESP/sodicity method contract
BS-M09  sodium→structure contextual mapping
BS-M10  CEC→cation-retention contextual mapping
BS-M11  K–Mg interaction mechanism
BS-M12  acidity exchange-complex mechanism
BS-M13  relative-group mapping
```

## 7.2 Parameters removed from current runtime

Current hard-coded:

```text
Ca ≥85% → "calcium dominance" limitation
Mg <8% → "deficiency against Ca"
Na >5% → "sodicity"
```

are **removed as universal decision parameters**.

They may survive only as:

- source-history;
- research hypotheses;
- provisional filter labels,

if separately versioned.

## 7.3 Forbidden BCSR target parameters

No v1 parameter like:

```text
Ca = 65–75%
Mg = 10–20%
K = 2–5%
```

as an “ideal soil target”.

No:

```text
Ca:Mg = X
Ca:K = Y
Mg:K = Z
```

as a general fertilizer target.

Kopittke & Menzies (2007) reviewed the BCSR literature and found no support for the claim that prescribed Ca/Mg/K ratios define an optimum soil across normal ranges.

Land-grant extension guidance likewise recommends using nutrient-specific sufficiency/build-maintain logic rather than chasing ideal cation ratios.

---

# 8. MATURITY

## 8.1 Raw cation concentrations

When method and field assignment are confirmed:

```text
PROVEN measurement
```

## 8.2 Source-reported shares

Current owner workbook:

```text
PARTIAL
```

because the values are field-labelled but exact base-saturation denominator/method is not established.

## 8.3 Runtime protocol CEC/shares

```text
PARTIAL
```

because values are measured but assignment is modelled and some method metadata is incomplete.

## 8.4 Current `CA_DOMINANT = LIMITATION`

```text
WRONG
```

Reason:

high Ca share alone does not establish Mg/K deficiency or crop limitation.

## 8.5 Current `Mg<8% = deficiency`

```text
WRONG as universal inference
```

Reason:

Mg sufficiency belongs to method-specific Mg concentration/response, not a universal saturation ratio.

## 8.6 Current `Na>5% = sodic`

```text
WRONG as universal sodicity diagnosis
```

A lower Na share can be useful as an early follow-up marker in some soils, but the widely used general ESP definition for sodic soil is around 15%, with known soil-specific exceptions.

## 8.7 BCSR ideal ratio

```text
REJECT
```

as a v1 decision method.

---

# 9. UNCERTAINTY

## 9.1 Independent axes

```text
value_uncertainty
method_uncertainty
denominator_uncertainty
assignment_uncertainty
sampling_uncertainty
carbonate_interference
salinity_interference
source_conflict
mechanism_uncertainty
```

## 9.2 Carbonate/high-pH problem

On high-pH/calcareous soils, extraction/summation methods can distort CEC and cation saturation.

University of Minnesota Extension specifically warns that cation-summation methods may overestimate CEC in high-pH soils with free calcium.

Therefore:

```text
high pH / carbonate suspicion
+ method incomplete
→ METHOD_INTERFERENCE_REVIEW
```

not:

```text
Ca 95% = proven excess calcium
```

## 9.3 Field spatial scope

One composite 0–30 sample is not exact whole-field distribution.

Same spatial warning as other soil signals.

---

# 10. SHARED LINEAGE / DOUBLE COUNTING

## 10.1 `CEC` across CORE_B and CORE_C

One measured CEC atom.

`CORE_C_BASE_SATURATION` owns the measurement.

`CORE_B` can reference it as one proxy in water behavior.

It cannot become two independent voices.

## 10.2 Ca share + Mg share + Mg concentration

If a `K_MG_UPTAKE_TENSION` mechanism reads:

- Mg concentration;
- K concentration;
- cation shares;

it creates **one mechanism voice**.

Do not count:

```text
low Mg share
+
high Ca share
+
low Mg test
+
Ca/Mg ratio
```

as four independent negatives.

## 10.3 pH + H/Al saturation

pH and exchangeable acidity may support the same acid-root mechanism.

Shared lineage is declared.

## 10.4 Na + structure/infiltration

ESP/Na plus observed structural symptoms may form one sodicity-structure mechanism, not separate stacked votes.

---

# 11. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

# 11.1 `CEC_CATION_RETENTION_CONTEXT`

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

# 12. 7-LEVEL FORCE MAPPING

## 12.1 Global vocabulary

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

## 12.2 No universal force from Ca/Mg/K share

Forbidden:

```text
Ca 90% → STRONG CONTRA
Mg 6% → MODERATE CONTRA
```

Force exists only in a named mechanism.

## 12.3 Sodicity reference prior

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

## 12.4 CEC retention prior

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

## 12.5 K–Mg prior

No force mapping from ratios alone.

A force mapping is only created after:

```text
valid K status
+ valid Mg status
+ crop/context
```

and remains Mechanism Registry territory.

---

# 13. CONSUMERS

## 13.1 Nutrition

Main consumer:

- K/Mg/Ca interpretation;
- nutrient retention;
- liming/amendment context;
- Na follow-up.

## 13.2 Crop Selection

Reads only contextually important issues:

- confirmed sodicity;
- confirmed severe acidity exchange complex;
- other crop-specific mechanisms.

Does not read “Ca dominance”.

## 13.3 Hybrid / Variety

Normally indirect.

May read:

- sodicity tolerance;
- acidity/Al tolerance if documented.

## 13.4 Seeding / Target Stand

Indirect through:

- structure/infiltration;
- sodicity/establishment;
- nutrient stress.

## 13.5 Tillage / Amendments

Can read:

- confirmed sodicity;
- structure mechanisms;
- gypsum/amelioration assessment.

## 13.6 CORE_B / water

Reads CEC only as shared proxy/context, not independent water truth.

---

# 14. LOCAL CALIBRATION

## 14.1 What can be calibrated

- lab/method comparability;
- field-specific cation distribution;
- local K–Mg interaction evidence;
- local sodicity/structure response;
- CEC-linked nutrient response;
- amendment response.

## 14.2 What cannot be learned from simple correlation

```text
Ca share high
+
yield low
```

does not prove calcium harmed the crop.

Likewise:

```text
Mg share 6%
+
yield high
```

does not prove 6% is universally ideal.

## 14.3 Calibration lifecycle

```text
LOCAL_EVIDENCE
→ CALIBRATION_PROPOSAL
→ mechanism-level backtest
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

---

# 15. RECALCULATION TRIGGERS

Trigger candidate when:

- new soil analysis;
- corrected CEC/cation method metadata;
- corrected field assignment;
- soil authority resolution;
- carbonate/EC/SAR/Al evidence added;
- field split/merge;
- Parameter Registry update;
- Mechanism Mapping update;
- local calibration accepted.

Do not trigger persistent signal from:

- current weather;
- crop selection;
- fertilizer recommendation alone;
- gypsum application alone;
- suspected symptom without soil evidence.

---

# 16. DATA GAPS / ACQUISITION

## 16.1 Current ГОСПОДАРСТВО-ПІЛОТ gaps

### Owner workbook

- CEC column is blank for current field-labelled rows.
- Ca/Mg/K/Na/H shares are present.
- exact denominator/method of those percentages is unresolved.
- source authority conflict open.

### Runtime protocol surface

- CEC present;
- cation shares present;
- value origin measured;
- field assignment modelled;
- exact CEC method metadata incomplete in the typed carrier;
- materially different cation world from owner workbook.

## 16.2 Soil reconciliation questions

Need:

1. What exact test produced Ca/Mg/K/Na/H percentages?
2. What denominator?
3. Is CEC measured by NH4OAc pH7, ECEC, or summation?
4. Are carbonates present?
5. Is extractable Ca inflated by free Ca/carbonates?
6. How were H/Al treated?
7. Were percentages calculated by lab or imported/transformed?
8. Can sample→field identity be proven?

## 16.3 Acquisition route

Document forensic first.

Targeted resampling only if documentation fails.

## 16.4 Future minimum capture

Every exchange-complex measurement should store:

```text
field
depth
date
lab
CEC method
cation extraction method
units
raw cation values
reported percentages
denominator
carbonates/EC note
source identity
```

---

# 17. GOLDEN CASES

## GC-BS01 · high Ca share is descriptor

Input:

```text
Ca = 90%
Mg = 8%
K = 1%
Na = 1%
```

Expected:

```text
CA_SHARE_REPORTED(90)
```

Forbidden:

```text
CA_EXCESS
LIMITATION
```

---

## GC-BS02 · low Mg share is not Mg deficiency

ГОСПОДАРСТВО-ПІЛОТ-style input:

```text
Ca = 92%
Mg share = 6%
Mg test = 187 mg/kg
```

Expected:

```text
MG_SHARE_REPORTED(6)
Mg nutrient status evaluated separately by method
```

Forbidden:

```text
MG_DEFICIENT_BECAUSE_MG_SHARE_LT8
```

---

## GC-BS03 · second real counterexample

```text
Ca = 92%
Mg share = 6%
Mg = 310 mg/kg
```

Again no deficiency from percentage alone.

---

## GC-BS04 · Ca/Mg ratio not scored

Input:

```text
Ca:Mg = 15:1
```

Expected:

```text
descriptor only
```

No BCSR penalty.

---

## GC-BS05 · source-reported percentages without CEC

Owner workbook:

```text
Ca/Mg/K/Na/H present
CEC missing
```

Expected:

```text
SOURCE_REPORTED_CATION_SHARES
TOTAL_BASE_SATURATION_NOT_DERIVED
```

---

## GC-BS06 · measured CEC with modelled field assignment

Expected both provenance axes preserved.

---

## GC-BS07 · unverified Na%

Input:

```text
Na share = 8%
method denominator unknown
```

Expected:

```text
NA_SHARE_SOURCE_REPORTED
SODICITY_METHOD_REQUIRED
```

Forbidden:

```text
SODIC
```

---

## GC-BS08 · confirmed ESP 18

With valid method:

Expected:

```text
ESP_ELEVATED
```

Layer 2 produces context-specific sodicity tension.

---

## GC-BS09 · high pH is not ESP

```text
pH 8.6
ESP unknown
```

No sodicity diagnosis.

---

## GC-BS10 · carbonate method interference

High pH + carbonates + cation summation method:

Expected:

```text
METHOD_INTERFERENCE_REVIEW
```

not `Ca excess`.

---

## GC-BS11 · same CEC measurement used in CORE_B

The same CEC q_id/reference is consumed by CORE_B proxy.

Expected:

```text
one shared lineage instance
```

not two votes.

---

## GC-BS12 · K high + Mg low

A named `K_MG_UPTAKE_TENSION` may activate only from valid nutrient states + context.

Not from ratios alone.

---

## GC-BS13 · Mg share low but Mg not low

Falsifier prevents strong Mg-deficiency syndrome.

---

## GC-BS14 · cation sum QC

Input shares total 100 ± accepted tolerance:

```text
SUM_WITHIN_TOLERANCE
```

QC only, no agronomic force.

---

## GC-BS15 · cation sum 118%

Expected:

```text
SUM_CONFLICT / METHOD_INTERFERENCE_REVIEW
```

No normalization back to 100.

---

## GC-BS16 · source conflict

Owner workbook and protocol source materially disagree.

Expected:

```text
EXCHANGE_SOURCE_CONFLICT_OPEN
```

No averaging.

---

## GC-BS17 · relative rank

Same-method CEC cohort:

```text
rank/group shown
separation confidence shown
```

No force from rank alone.

---

## GC-BS18 · amendment applied

Gypsum/lime applied:

persistent exchange complex does not silently change until evidence/recalculation.

---

## GC-BS19 · no hidden score

Structural test proves no:

```text
Ca score + Mg score + K score + CEC score
→ CORE_C_BASE_SCORE
```

---

## GC-BS20 · method version change

New CEC interpretation:

```text
CANDIDATE
```

not silent CURRENT rewrite.

---

# 18. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 18.1 Live runtime today

Current `fieldFactor.ts`:

```text
baseCa.dominant = 85
baseMg.low = 8
baseNa.sodic = 5
```

and for Ca ≥85 emits:

```text
CORE_C_BASE_SATURATION
state_code = CA_DOMINANT
state_type = LIMITATION
direction = CONSTRAINS
causal_lineage =
  "excess Ca displaces Mg and K from exchange complex → uptake antagonism"
```

This is too strong.

It also means fields with Ca <85 do not get a full exchange-complex signal from this branch.

## 18.2 Final v1 change

### Current

```text
Ca ≥85
→ CA_DOMINANT
→ LIMITATION
```

### Final

```text
Ca share
Mg share
K share
Na share
H/Al share
CEC
method
source
→ parallel neutral/mechanism-ready facets
```

All fields with exchange-complex data get the signal.

## 18.3 Threshold changes

Retire from global runtime decision logic:

```text
Ca 85
Mg 8
Na 5
```

as universal agronomic cutoffs.

Replace with:

- descriptive raw values;
- optional relative groups;
- valid ESP thresholds where method supports;
- nutrient-specific state from `CORE_C_NUTRIENT_SUPPLY`;
- named mechanisms.

## 18.4 Required runtime changes

1. `CORE_C_BASE_SATURATION` becomes multi-facet container.
2. Add CEC method fields.
3. Add denominator semantics.
4. Add raw cation shares for all fields.
5. Add cation-sum QC.
6. Add method/source conflict.
7. Remove `CA_DOMINANT` limitation.
8. Remove causal claim “Ca displaces Mg/K” as persistent truth.
9. Remove `Mg<8 = deficiency` global interpretation.
10. Remove `Na>5 = sodic` global interpretation.
11. Add valid ESP pathway.
12. Add Mechanism Registry references.
13. Share CEC atom with CORE_B.
14. Add Golden Cases BS01–BS20.

---

# 19. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 19.1 Owner workbook, 21 current field-labelled rows

Observed source-reported ranges:

```text
Ca%  66–92
Mg%   6–10
K%    1–6
Na%   0–1
H%    0–20
CEC   missing
```

Old working marker:

```text
Ca ≥85: 11/21
```

Old v0.1:

```text
11 CA_DOMINANT_MARKER
10 NO_CA_DOMINANCE_MARKER
```

Final v0.2:

```text
21/21 exchange-complex descriptor present
11/21 may show CA_SHARE_GE85_SOURCE_REPORTED as a neutral filter/descriptive tag
0/21 get Ca-based limitation from that fact alone
```

## 19.2 Mg share

```text
Mg <8: 4/21
```

These do **not** become Mg-deficient automatically.

Real ГОСПОДАРСТВО-ПІЛОТ counterexamples:

```text
cf08  Mg share 6% · Mg 187 mg/kg
cf14  Mg share 6% · Mg 310 mg/kg
cf20  Mg share 7% · Mg 265 mg/kg
```

This is exactly why base cation ratios and method-specific nutrient sufficiency must remain separate.

## 19.3 Na

Current owner workbook:

```text
Na 0–1%
```

No Na/sodicity concern from this surface.

But because method/denominator and soil authority remain unresolved:

```text
NOT_SODIC_PROVEN
```

is too strong.

Correct:

```text
NO_ELEVATED_NA_IN_THIS_SOURCE
```

## 19.4 H

H share varies:

```text
0–20%
```

It remains source-reported exchange-complex context.

pH/acidity mechanism uses it only through named shared-lineage logic.

## 19.5 Runtime protocol source

Carries:

- CEC;
- Ca/Mg/K/Na/H shares;
- measured values;
- modelled field assignment.

It remains an alternate conflicting source until D1 resolution.

---

# 20. SOURCE / AUTHORITY NOTES

## `SRC-KOPITTKE-MENZIES-2007`

Kopittke, P.M. & Menzies, N.W.  
*A Review of the Use of the Basic Cation Saturation Ratio and the “Ideal” Soil.*  
Soil Science Society of America Journal 71:259–265.  
DOI: `10.2136/sssaj2006.0186`

Use:

- reject universal BCSR “ideal soil” targets;
- reject the idea that normal-range Ca/Mg/K ratios are independent yield/fertility truth.

## `SRC-UW-BASE-SATURATION`

University of Wisconsin–Madison Soil Science Extension.  
*Base Saturation: What is it? Should I be concerned? Does it affect my fertility program?*

Use:

- base saturation is useful descriptive/context data;
- land-grant nutrient programs do not rely on BCSR ideal ratios.

## `SRC-ISU-CAMG`

Iowa State University Extension.  
*Soil calcium:magnesium ratios.*

Use:

- field trials found no consistent crop-yield benefit from targeting Ca:Mg ratios;
- sufficient individual nutrients matter more than prescribed ratio.

## `SRC-UMN-BASESAT-2025`

University of Minnesota Extension.  
*Base saturation and cation ratios: Can you use them to better manage nutrients like potassium?* (2025)

Use:

- K base-saturation target does not outperform soil-test K;
- high-pH/free-Ca conditions can distort CEC by cation-summation methods;
- ratio-chasing can lead to unnecessary inputs.

## `SRC-NRCS-CEC`

USDA-NRCS:
- National Agronomy Manual;
- National Soil Survey Handbook / Part 618;
- Soil Survey Laboratory Methods.

Use:

- CEC definition;
- method-dependence;
- NH4OAc CEC-7;
- base saturation calculation;
- warning that salts/carbonates affect validity.

## `SRC-FAO-SODICITY`

FAO salt-affected soil guidance.

Use:

- ESP as sodicity carrier;
- general threshold around ESP 15 for sodic soil;
- structure/infiltration consequences;
- higher hazard bands.

Important:

soil-specific effects can occur below the generic 15 threshold, therefore `<15` does not mean universal SAFE.

---

# 21. ACCEPTANCE VERDICT

`CORE_C_BASE_SATURATION` final v1 is accepted as an **exchange-complex multi-facet signal**, provided implementation respects:

1. CEC is method-specific.
2. Source-reported Ca/Mg/K/Na/H shares are preserved raw.
3. Unknown denominator ≠ verified base saturation.
4. High Ca share is not a persistent limitation.
5. Low Mg share is not nutrient deficiency.
6. No ideal BCSR/Ca:Mg:K target.
7. Valid ESP is distinguished from generic Na%.
8. Sodicity mechanism is contextual and method-bound.
9. CEC is one shared atom across CORE_C and CORE_B.
10. Source conflict is first-class.
11. Carbonate/high-pH method interference lowers confidence rather than creating “Ca excess”.
12. Nutrient sufficiency stays in `CORE_C_NUTRIENT_SUPPLY`.
13. All force is generated by named Layer-2 mechanisms.
14. No hidden exchange-complex score.
15. Local calibration is governed and versioned.

---

# 22. NEXT SIGNAL

Після Owner review:

# `SIGNAL 05 · CORE_C_ORGANIC_MATTER`

Головні питання:

- method identity: OM vs humus vs OC vs LOI / oxidation method;
- source conflict 1.2–22.8% vs ~3.5%;
- water-buffering force without universal “1% OM = X mm” coefficient;
- CEC contribution without double-counting;
- physical/biological effects as separate contextual mechanisms;
- applicability limits for modelled water functions;
- trends only with comparable methods and sampling.
