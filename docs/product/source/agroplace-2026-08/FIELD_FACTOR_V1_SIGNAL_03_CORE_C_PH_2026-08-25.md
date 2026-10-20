<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: d1253a414e05978d34d7f266795a6bf6eab9e4cb9ab8f8aa15ca105583644d95. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 03 · `CORE_C_PH`
## Реакція ґрунтового середовища: method-specific pH, source conflict, acidity/alkalinity context і механізмо-готові facets

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** третій із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_C / CORE_C_PH`  
**Не є runtime authorization:** реалізація тільки після завершення Final Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_C_PH` у Field Factor v1 **не є оцінкою "добрий/поганий ґрунт" і не є готовою рекомендацією з вапнування, фосфору, мікроелементів або вибору культури.**

Це persistent multi-facet signal, який відповідає на простіше і точніше питання:

> **Яка фактична реакція ґрунтового середовища цього поля за конкретним методом, наскільки цей факт надійно прив’язаний до поля, чи є джерельний конфлікт, і які pH-залежні механізми можуть бути активовані downstream-контекстом?**

Фінальна конструкція:

```text
CORE_C_PH
├─ PH_H2O_CURRENT
├─ PH_H2O_REACTION_CLASS
├─ PH_KCL_CURRENT
├─ METHOD_COMPLETENESS
├─ SOURCE / ASSIGNMENT STATUS
├─ PH_SOURCE_DIVERGENCE
├─ COMPARABLE_HISTORY / TREND (якщо є)
├─ CARBONATE / EXCHANGEABLE_ACIDITY CONTEXT (якщо реально виміряні)
└─ PH_MECHANISM_READINESS
```

### Головна архітектурна межа

Persistent `CORE_C_PH` зберігає **pH truth + facets**.

Він НЕ зберігає:

```text
"ячмінь заблокований"
"фосфор зафіксований"
"Zn недоступний"
"треба внести 2.5 т/га вапна"
"ALS післядія сильна"
```

Ці висновки виникають у Layer 2:

```text
CORE_C_PH
× crop / candidate
× measured nutrients
× carbonate / exchangeable acidity
× MEM_C active ingredient / label
× management context
→ contextual mechanism force
```

Це принципово: **pH є одним із найсильніших context atoms, але його сила залежить від задачі.**

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What is the field's current soil reaction by an explicitly identified pH method,
what evidence and assignment support it,
and which pH-dependent mechanisms are eligible for contextual activation?
```

## 1.2 Людською мовою

Сигнал має сказати:

- який pH реально виміряний;
- у якому середовищі: H₂O, KCl, CaCl₂, buffer або інше;
- якою процедурою і співвідношенням soil:solution, якщо воно відоме;
- з якої глибини;
- коли;
- якою лабораторією;
- чи точно проба належить цьому полю;
- чи існує інше несумісне джерело;
- до якого **descriptive reaction class** належить pH(H₂O);
- чи можна порівнювати результат з попереднім роком;
- які downstream pH-mechanisms можуть бути релевантні.

## 1.3 На що сигнал НЕ відповідає

`CORE_C_PH` сам не встановлює:

- crop suitability;
- lime rate;
- lime product;
- aluminum toxicity;
- phosphorus deficiency;
- Zn/Fe/Mn/B deficiency;
- sodicity;
- carbonate content;
- saline state;
- plant-back restriction;
- active ingredient persistence;
- nutrient application rate;
- field fertility;
- universal "capacity".

---

# 2. ПРИНАЛЕЖНІСТЬ І МЕЖА

## 2.1 Що належить `CORE_C_PH`

### Direct values

- pH in H₂O;
- pH in KCl;
- pH in CaCl₂;
- buffer pH / neutralizable acidity, якщо реально є;
- sampling depth;
- sample date;
- laboratory;
- method;
- soil:solution ratio;
- electrode / standard method reference, якщо відомо.

### Derived descriptors

- method-specific reaction class;
- within-source historical delta;
- source divergence;
- method completeness;
- evidence / assignment confidence.

### Context-enabling atoms

- carbonate measured / absent / unknown;
- exchangeable acidity measured / unknown;
- exchangeable Al measured / unknown;
- salinity/sodicity evidence — only as references, not duplicated here.

## 2.2 Що належить іншим top-level signals

### `CORE_C_BASE_SATURATION`

- Ca/Mg/K/Na/H percentages;
- exchange-complex pattern;
- Na marker.

### `CORE_C_NUTRIENT_SUPPLY`

- P/K/Mg/S/micro measurements by method.

### `CORE_C_ORGANIC_MATTER`

- OM.

### `CORE_C_SOIL_ANALYSIS`

- analysis presence;
- overall soil-source readiness/conflict.

### `MEM_C_HERBICIDE_MOA_LEGACY`

- active ingredient;
- application date;
- carryover / selection history.

### Layer 2

- crop pH fit;
- acid stress;
- alkaline nutrient tension;
- P/Zn interaction;
- substance-specific persistence modifier;
- liming/amelioration decision.

## 2.3 Temporal semantics

pH is persistent **but not immutable**.

It can change through:

- liming;
- acidifying fertilizer history;
- amendments;
- drainage/water regime changes;
- long-term nutrient removal;
- soil mixing / earthworks.

Therefore:

```text
new authorized soil test
→ RECALCULATE
→ CANDIDATE
→ delta vs CURRENT
→ CONFIRM
→ CURRENT
```

A statement such as:

```text
"lime applied → pH now 6.5"
```

is forbidden without evidence.

Performed action belongs to history; `CORE_C_PH` changes only after a governed measurement or an explicitly authorised provisional derivation with lower maturity.

---

# 3. ВИМІРИ Й АТОМИ

## 3.1 Minimum persistent carrier

```yaml
ph_measurement:
  value:
  method_medium: H2O | KCL | CACL2 | BUFFER | OTHER
  method_id:
  soil_solution_ratio:
  sampling_depth_cm:
  sample_date:
  lab:
  source_ref:
  value_origin:
  assignment_origin:
  assignment_note:
  uncertainty:
  method_completeness:
```

## 3.2 pH(H₂O)

Для v1 це основний descriptive carrier, **якщо метод підтверджений**.

Причина не в тому, що H₂O є "кращим" методом завжди, а в тому, що:

- current owner workbook має pH H₂O;
- live soil source має pH H₂O;
- reaction-class authority, яку ми використовуємо для descriptive state, прив’язана до звичайного soil pH reading;
- downstream crop/liming literature часто формулюється через water-pH.

## 3.3 pH(KCl)

Зберігається source-native.

Заборонено:

```text
pH_H2O = pH_KCl + 0.5
```

або:

```text
pH_KCl = pH_H2O - 0.7
```

як універсальне перетворення.

ISO 10390 визначає H₂O, 1 M KCl та 0.01 M CaCl₂ як **окремі легальні measurement media** у стандартизованій suspension procedure. Значення не є одним measurement з різними назвами.

Для current ГОСПОДАРСТВО-ПІЛОТ:

```text
pH KCl present
procedure details incomplete
→ raw measurement stays
→ method-specific decision use = PARTIAL
```

## 3.4 Delta pH

Якщо H₂O і KCl:

- з однієї проби;
- з однієї лабораторної кампанії;
- з підтвердженими процедурами,

можна зберігати:

```text
delta_ph = pH_H2O - pH_KCl
```

як **derived descriptor / QC-context**.

У v1 delta не створює самостійної agronomic force.

## 3.5 Historical pH

Попередній pH дозволено порівнювати лише якщо:

- same field identity;
- same sampling depth;
- same method medium;
- same/sufficiently comparable procedure;
- date known;
- source assignment known.

Інакше:

```text
PH_HISTORY_NOT_COMPARABLE
```

а не trend.

---

# 4. ДРАБИНА ДАНИХ

## 4.1 Premium

- field-labelled sample;
- GPS / traceable field assignment;
- known depth;
- known date;
- identified pH method and ratio;
- laboratory reference;
- repeatable current sample.

## 4.2 Standard

- field-labelled laboratory result;
- method medium known;
- procedure incomplete;
- depth/date known.

Current SAT LAB owner workbook сьогодні найближчий до цієї сходинки по assignment, але method procedure потребує forensic confirmation.

## 4.3 Provisional / assignment-limited

- measured values;
- sample identity known;
- field assignment modelled.

Current runtime protocol surface саме такий:

```text
value_origin = MEASURED
assignment_origin = MODELLED
```

Це важлива законна пара.

Вимір не стає modelled; **приналежність цього виміру конкретному полю є modelled.**

## 4.4 Declared

Експерт може сказати:

```text
"поле кисле"
"на цій частині карбонатний ґрунт"
```

але це:

```text
DECLARED_PH_CONTEXT
```

не числовий pH.

Hard gate із такої декларації не створюється.

## 4.5 External / map proxy

Soil map / regional soil series може бути context, але не current field pH.

```text
EXTERNAL_PH_PRIOR
```

не підміняє lab result.

## 4.6 HOLD

Якщо немає:

- pH;
- або field assignment;
- або source resolution критична для decision class,

Layer 2 може отримати:

```text
CRITICAL_UNKNOWN
```

з acquisition route.

---

# 5. DERIVATIONS / РОЗРАХУНКИ

# 5.1 Descriptive pH(H₂O) reaction class

Для v1 використовуємо USDA-NRCS reaction class vocabulary як **descriptive classification**, не як crop recommendation.

| pH H₂O | Reaction class |
|---:|---|
| <3.5 | `ULTRA_ACID` |
| 3.5–4.4 | `EXTREMELY_ACID` |
| 4.5–5.0 | `VERY_STRONGLY_ACID` |
| 5.1–5.5 | `STRONGLY_ACID` |
| 5.6–6.0 | `MODERATELY_ACID` |
| 6.1–6.5 | `SLIGHTLY_ACID` |
| 6.6–7.3 | `NEUTRAL_REACTION_CLASS` |
| 7.4–7.8 | `SLIGHTLY_ALKALINE` |
| 7.9–8.4 | `MODERATELY_ALKALINE` |
| 8.5–9.0 | `STRONGLY_ALKALINE` |
| >9.0 | `VERY_STRONGLY_ALKALINE` |

### Критично

`NEUTRAL_REACTION_CLASS` не означає:

```text
optimal
safe
capacity
nutrients adequate
```

Це лише descriptive class.

Так само:

```text
MODERATELY_ACID
```

не означає автоматично limitation для будь-якої культури.

## 5.2 pH(KCl) classification

У v1 **не копіюємо H₂O thresholds на KCl**.

Зберігаємо:

```text
PH_KCL_VALUE
+
METHOD
+
RAW
```

До появи KCl-specific governed rule.

## 5.3 Source divergence

Якщо два source surfaces описують одне поле/шар/період:

```text
source_A ph
source_B ph
```

але:

- source identities різні;
- assignments різні;
- methods incomplete;
- states materially differ,

результат:

```text
PH_SOURCE_CONFLICT_OPEN
```

Не:

```text
mean(ph_A, ph_B)
```

і не:

```text
pick higher / lower
```

## 5.4 Effective provisional carrier

До завершення soil authority reconciliation v1 допускає provisional state, бо Owner уже вирішив не паралізувати продукт.

Правило:

```text
field-labelled current owner workbook
→ provisional display/state carrier

parallel runtime protocol
→ retained conflicting evidence
```

Обов’язково:

```text
maturity = PROVISIONAL_LOCAL
confidence lowered
PH_SOURCE_CONFLICT_OPEN
hard_gate_permission = false
```

Це не остаточне D1 authority decision.

## 5.5 Historical delta

```text
delta = current_ph - previous_comparable_ph
```

Не створює силу без окремого mechanism.

Вихід:

```text
PH_STABLE_WITHIN_METHOD_NOISE
PH_SHIFT_UP
PH_SHIFT_DOWN
PH_HISTORY_NOT_COMPARABLE
```

Exact threshold для `SHIFT` — Method Registry task; не хардкодиться тут без precision/repeatability evidence.

---

# 6. FACETS / STATES

## 6.1 H₂O reaction facet

```text
PH_H2O_ULTRA_ACID
PH_H2O_EXTREMELY_ACID
PH_H2O_VERY_STRONGLY_ACID
PH_H2O_STRONGLY_ACID
PH_H2O_MODERATELY_ACID
PH_H2O_SLIGHTLY_ACID
PH_H2O_NEUTRAL_REACTION_CLASS
PH_H2O_SLIGHTLY_ALKALINE
PH_H2O_MODERATELY_ALKALINE
PH_H2O_STRONGLY_ALKALINE
PH_H2O_VERY_STRONGLY_ALKALINE
PH_H2O_UNKNOWN
```

## 6.2 KCl facet

```text
PH_KCL_MEASURED
PH_KCL_METHOD_INCOMPLETE
PH_KCL_UNKNOWN
```

No copied H₂O category.

## 6.3 Source / authority facet

```text
PH_SOURCE_SINGLE_CONFIRMED
PH_SOURCE_SINGLE_ASSIGNMENT_MODELLED
PH_SOURCE_MULTIPLE_CONSISTENT
PH_SOURCE_CONFLICT_OPEN
PH_SOURCE_UNRESOLVED
```

## 6.4 Method facet

```text
PH_METHOD_COMPLETE
PH_METHOD_MEDIUM_KNOWN_PROCEDURE_INCOMPLETE
PH_METHOD_UNKNOWN
PH_METHOD_CONFLICT
```

## 6.5 Historical facet

```text
PH_HISTORY_COMPARABLE
PH_HISTORY_SHIFT_UP
PH_HISTORY_SHIFT_DOWN
PH_HISTORY_STABLE
PH_HISTORY_NOT_COMPARABLE
PH_HISTORY_ABSENT
```

## 6.6 Mechanism-readiness facet

```text
PH_CONTEXT_READY
PH_CONTEXT_PROVISIONAL
PH_CONTEXT_REQUIRES_CARBONATE_DATA
PH_CONTEXT_REQUIRES_EXCHANGEABLE_ACIDITY
PH_CONTEXT_REQUIRES_MICRONUTRIENT_DATA
PH_CONTEXT_REQUIRES_CARRYOVER_IDENTITY
PH_CONTEXT_SOURCE_CONFLICT
```

Layer 2 reads specific readiness per mechanism, not one global "ready".

---

# 7. METHODS / PARAMETERS

## 7.1 Required Method Registry entries

```text
PH-M01  pH_H2O measurement method
PH-M02  pH_KCl measurement method
PH-M03  NRCS reaction-class mapping
PH-M04  comparable-history rule
PH-M05  source-conflict policy
PH-M06  acidity contextual-force mapping
PH-M07  alkalinity contextual-force mapping
PH-M08  P-availability pH interaction mapping
PH-M09  micronutrient pH interaction mapping
PH-M10  carryover pH-modifier interface
PH-M11  lime-need evidence prerequisites
PH-M12  carbonate/sodicity follow-up prerequisites
```

## 7.2 Parameters that must never hide in code

- pH class boundaries;
- method medium;
- soil:solution ratio;
- sample depth;
- crop-specific pH envelope;
- pH-to-force mapping;
- carbonate gate;
- exchangeable Al gate;
- substance-specific pH persistence rule;
- trend threshold;
- hard-gate evidence floor.

## 7.3 Forbidden v1 parameters

```text
pH_KCl + fixed constant → pH_H2O
universal lime rate from pH alone
universal P fixation score
universal crop pH score
universal herbicide DT50 multiplier from pH
```

---

# 8. MATURITY

## 8.1 pH(H₂O) measurement

If field-labelled and method confirmed:

```text
PROVEN measurement
```

If field-labelled but method procedure incomplete:

```text
PARTIAL
```

## 8.2 Reaction class

NRCS reaction-class mapping:

```text
SOURCE_SUPPORTED / PROVEN as descriptive classification
```

But the field's effective state remains limited by source authority.

## 8.3 pH(KCl)

Raw value:

```text
MEASURED_AS_REPORTED
```

Interpretation:

```text
PARTIAL until method/procedure and KCl-specific mapping are governed
```

## 8.4 Source conflict

Current ГОСПОДАРСТВО-ПІЛОТ:

```text
PROVEN conflict exists
```

Resolution:

```text
UNRESOLVED
```

## 8.5 Downstream pH mechanisms

- acidity crop tension: `PARTIAL / REFERENCE_PRIOR` until crop-specific registry;
- P availability interaction: `PARTIAL`;
- micronutrient interaction: `PARTIAL`;
- carryover modifier: `NOT_IMPLEMENTED / substance-specific evidence required`;
- liming dose: `NOT_IN_CORE_C_PH`;
- sodicity diagnosis from pH alone: `WRONG`.

---

# 9. UNCERTAINTY

## 9.1 Independent uncertainty axes

```text
value_uncertainty
method_uncertainty
assignment_uncertainty
sampling_uncertainty
spatial_uncertainty
temporal_uncertainty
source_conflict
mechanism_uncertainty
```

## 9.2 pH precision

pH should not be presented with fake precision.

One decimal place is sufficient for normal agronomic UI unless source protocol requires more for traceability.

Raw source value may preserve additional digits.

Example:

```text
source: 7.84
UI agronomic display: 7.8
```

without destroying raw value.

## 9.3 Sampling heterogeneity

One composite 0–30 cm sample is not proof that the entire 200-ha field has one pH.

Therefore:

```text
spatial_scope = sampled composite / assigned field
```

and not:

```text
whole-field exact truth
```

## 9.4 Source conflict dominates contextual certainty

If one source says:

```text
pH H2O = 5.8
```

and another source/assignment says:

```text
pH H2O ≈ 7.9
```

the uncertainty is not a ±0.2 interval.

It is a **source-world conflict**.

Averaging is forbidden.

---

# 10. SHARED LINEAGE / DOUBLE COUNTING

## 10.1 Parent lineages

Candidate shared lineages:

```text
SOIL_REACTION_CHEMISTRY
SOIL_CARBONATE_ALKALINITY
SOIL_ACIDITY_EXCHANGE_COMPLEX
```

These are not independent votes by default.

## 10.2 pH + P

If high/low pH and P state feed one `PHOSPHORUS_AVAILABILITY_TENSION` mechanism:

- pH is context;
- measured P is nutrient evidence;
- resulting mechanism is one voice.

Do not create:

```text
pH CONTRA
+
P CONTRA
+
pH×P CONTRA
```

as three votes for the same causal pathway.

## 10.3 pH + Zn

Same rule.

Named syndrome may consume:

- pH;
- Zn by method;
- carbonate/P context.

The syndrome is one mechanism instance.

## 10.4 pH + carryover

Current pH and MEM_C application history are distinct carriers, but the pH-dependent persistence mechanism is one downstream voice.

## 10.5 pH + base saturation

Base saturation must not independently "confirm" pH and then be counted again unless it answers a separate mechanism.

---

# 11. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

# 11.1 `SOIL_ACIDITY_ROOT_ENVIRONMENT`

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

# 11.2 `PHOSPHORUS_AVAILABILITY_PH_CONTEXT`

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

# 11.3 `ALKALINE_MICRONUTRIENT_AVAILABILITY_CONTEXT`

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

# 11.4 `PH_DEPENDENT_CARRYOVER_CONTEXT`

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

# 11.5 `LIME_NEED_CONTEXT`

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

# 11.6 `HIGH_PH_SODICITY_CARBONATE_FOLLOWUP`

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

# 12. 7-LEVEL FORCE MAPPING

## 12.1 Global force vocabulary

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

## 12.2 pH does not have one universal force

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

## 12.3 Reference prior for acid-context mapping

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

## 12.4 Reference prior for alkaline-context mapping

```text
≤7.3              → alkalinity mechanism usually INACTIVE/MINIMAL
7.4–7.8           → WEAK–MODERATE context
7.9–8.4           → MODERATE–STRONG context
>8.4              → STRONG follow-up context
```

This does NOT diagnose sodicity or nutrient deficiency.

## 12.5 No hard gate from provisional pH

Current soil-source conflict means:

```text
hard_gate_permission = false
```

for pH-only agronomic gates on ГОСПОДАРСТВО-ПІЛОТ until source authority is resolved or another gate contract independently supports the block.

---

# 13. CONSUMERS

## 13.1 Crop Selection

Reads:

- crop-specific pH envelope;
- acidity/alkalinity contextual mechanisms;
- hard gate only when crop + evidence contract justify it.

## 13.2 Hybrid / Variety

Usually lower direct relevance than crop-level pH tolerance.

May read:

- variety-specific acidity/Al tolerance if evidence exists;
- establishment/root environment.

No generic `pH fit score`.

## 13.3 Target Stand / Seeding

Usually indirect:

- acidity/root stress;
- nutrient availability;
- establishment risk.

pH is rarely a standalone density force.

## 13.4 Nutrition

Major consumer:

- liming assessment;
- P interpretation;
- micronutrient availability context;
- N-form / rhizosphere strategies if governed.

## 13.5 Protection

Reads pH only through:

- substance-specific persistence/carryover;
- possibly efficacy/soil activity where evidence exists.

No generic "alkaline soil = protection risk".

## 13.6 Tillage / Amendments

Can consume:

- liming need assessment;
- sodicity/carbonate follow-up.

## 13.7 Operations

Normally no direct pH consumer.

---

# 14. LOCAL CALIBRATION

## 14.1 What can be calibrated

- field/farm pH spatial variability;
- repeatability of sampling;
- local crop response to acidity;
- local nutrient response at pH bands;
- local lime response;
- substance-specific carryover observations;
- source/lab comparability.

## 14.2 What cannot be auto-learned from correlation

Example:

```text
low pH field
+
low yield
```

does not prove pH caused yield loss.

Calibration needs:

- controlled contrast;
- repeated comparable contexts;
- nutrient/crop mechanism evidence.

## 14.3 Calibration lifecycle

```text
LOCAL_EVIDENCE
→ CALIBRATION_PROPOSAL
→ old/new comparison
→ backtest
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

No silent learning.

---

# 15. RECALCULATION TRIGGERS

Trigger `CORE_C_PH` candidate:

- new pH test;
- corrected sample assignment;
- corrected method metadata;
- soil-source authority resolution;
- field split/merge;
- new field-labelled sample;
- method/parameter registry update;
- accepted local calibration;
- amendment followed by actual remeasurement;
- source conflict resolution.

Do NOT trigger persistent pH from:

- rain;
- forecast;
- one crop symptom;
- lime application alone;
- product recommendation;
- current crop choice.

---

# 16. DATA GAPS / ACQUISITION

## 16.1 Current ГОСПОДАРСТВО-ПІЛОТ critical gaps

1. Soil authority conflict.
2. pH H₂O procedure details incomplete in both surfaces.
3. pH KCl procedure details incomplete.
4. Protocol sample→field assignment is modelled.
5. Carbonate measurement not carried in the current Field Factor input.
6. Exchangeable acidity / Al not systematically carried.
7. Spatial within-field pH variability unknown.
8. Soil-source methods require documentary reconciliation.

## 16.2 Acquisition route

### First: forensic documents

Get:

- original SAT LAB protocol;
- exact pH method;
- soil:solution ratio;
- H₂O/KCl concentration/procedure;
- sample IDs;
- field labels / GPS;
- sampling plan;
- depth;
- chain of custody.

### Second: targeted resampling only if unresolved

2–3 contrast fields, not full-campaign first.

### Third: future operational capture

Each new pH sample records:

```text
field_id
geometry / zone if relevant
depth
method
lab
date
sample_id
source
```

## 16.3 Data-gap output example

```yaml
gap:
  signal: CORE_C_PH
  field: cf05
  missing: confirmed soil-source authority
  why: current sources place field in materially different pH worlds
  current_effect: provisional reaction class allowed; no pH-only hard gate
  acquisition: documentary reconciliation first
  data_owner: Field Factor Method Owner / soil data owner
```

---

# 17. GOLDEN CASES

## GC-PH01 · H₂O class is descriptor

Input:

```text
pH H2O = 6.8
```

Expected:

```text
PH_H2O_NEUTRAL_REACTION_CLASS
```

Forbidden:

```text
CAPACITY
OPTIMAL
SAFE
```

---

## GC-PH02 · moderately acid is not universal limitation

Input:

```text
pH H2O = 5.8
```

Expected:

```text
PH_H2O_MODERATELY_ACID
```

Layer 2 determines crop-specific force.

---

## GC-PH03 · pH KCl not converted

Input:

```text
pH KCl = 5.5
pH H2O missing
```

Expected:

```text
PH_KCL_MEASURED
PH_H2O_UNKNOWN
```

Forbidden:

```text
pH H2O = 6.1 guessed
```

---

## GC-PH04 · two pH worlds

Input:

```text
owner workbook: pH H2O = 5.8
runtime protocol surface: pH H2O = 7.96
assignment_origin(protocol) = MODELLED
```

Expected:

```text
PH_SOURCE_CONFLICT_OPEN
provisional owner-workbook reaction class visible
alternate source retained
hard_gate_permission=false
```

Forbidden: average.

---

## GC-PH05 · measured value, modelled assignment

Input:

```text
value_origin=MEASURED
assignment_origin=MODELLED
```

Expected both axes preserved.

Forbidden:

```text
confidence = MEASURED therefore field assignment proven
```

---

## GC-PH06 · low pH + no exchangeable Al

Input:

```text
pH H2O = 5.2
Al = unknown
```

Expected:

```text
acidity mechanism active
Al toxicity = NOT CONFIRMED
```

---

## GC-PH07 · low pH + measured high exchangeable Al

Expected:

- same pH descriptor;
- acidity/root mechanism force can rise;
- one mechanism voice, not pH + Al + syndrome three times.

---

## GC-PH08 · high pH + Zn unknown

Input:

```text
pH = 7.9
Zn = unknown
```

Expected:

```text
alkaline micronutrient mechanism applicability = APPLIES
activation = UNKNOWN_ACTIVATION
```

Forbidden:

```text
Zn deficiency
```

---

## GC-PH09 · high pH + Zn low by method

Expected:

named mechanism/syndrome may activate according to registry.

No independent double vote.

---

## GC-PH10 · P high/low interaction

pH and P state feed one P-availability mechanism.

No pH CONTRA + P CONTRA + combo CONTRA triple count.

---

## GC-PH11 · high pH does not mean sodic

Input:

```text
pH H2O = 8.6
ESP/SAR unknown
```

Expected:

```text
HIGH_PH_SODICITY_FOLLOWUP
```

Forbidden:

```text
SODIC_SOIL_CONFIRMED
```

---

## GC-PH12 · pH does not calculate lime rate

Input:

```text
pH = 5.3
buffer pH unknown
```

Expected:

```text
LIME_REQUIREMENT_ASSESSMENT_NEEDED
```

Forbidden numeric lime dose.

---

## GC-PH13 · lime applied

Input:

```text
lime applied yesterday
```

Expected:

```text
CORE_C_PH unchanged
```

until measured/authorized evidence.

---

## GC-PH14 · comparable history

Same field/lab/method/depth:

```text
2025 = 6.4
2026 = 6.5
```

Expected:

historical descriptor generated only through comparable-history rule.

---

## GC-PH15 · non-comparable history

Different method/depth:

no trend.

---

## GC-PH16 · crop context changes force

Same pH state, two crops with different acidity tolerance.

Expected:

different contextual force.

This proves reostat.

---

## GC-PH17 · pH signal never becomes aggregate chemistry score

No payload field can sum:

```text
pH
+ P
+ Zn
+ base saturation
```

into `CORE_C score`.

---

## GC-PH18 · pH + MEM_C carryover

pH is context input to substance-specific carryover mechanism.

No universal DT50 multiplier.

---

## GC-PH19 · critical unknown

If decision class requires confirmed pH and source conflict spans acid vs alkaline worlds:

```text
CRITICAL_UNKNOWN
→ HOLD
```

even though provisional display state exists.

---

## GC-PH20 · parameter bump

Reaction-class or mechanism-mapping version changes:

```text
new CANDIDATE
```

not silent rewrite of CURRENT.

---

# 18. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 18.1 Live runtime today

Current runtime:

- has `CORE_C_PH`;
- reads `soil.ph_h2o`;
- also displays `soil.ph_kcl`;
- classifies H₂O with hard-coded working boundaries:
  - acid <5.5;
  - slightly acid 5.5–6.49;
  - neutral 6.5–7.29;
  - alkaline 7.3–7.99;
  - strongly alkaline ≥8.0;
- assigns `CAPACITY` to neutral/slightly acidic;
- assigns `LIMITATION` to acid/alkaline;
- hardcodes causal wording:
  - pH → phosphorus/micronutrients;
  - pH → herbicide residue decay;
- uses generic `confidence: MEASURED` while preserving assignment axis separately after prior repair.

This is better than old silent assignment but still too strong semantically.

## 18.2 Final v1 change

### Было / було

```text
PH_NEUTRAL
state_type = CAPACITY
```

### Стає

```text
PH_H2O_NEUTRAL_REACTION_CLASS
facet_kind = DESCRIPTOR
```

No positive agronomic claim.

---

### Було

```text
PH_ALKALINE
→ LIMITATION
```

### Стає

```text
PH_H2O_SLIGHTLY/MODERATELY_ALKALINE
→ descriptor
→ Layer 2 mechanism may become tension
```

---

### Було

```text
one pH state
```

### Стає

parallel facets:

```text
H2O reaction
KCl raw
method
source conflict
history
mechanism readiness
```

---

### Було

```text
pH → P/micro/carryover in causal_lineage text
```

### Стає

named mechanism registry links.

No causal consequence is stored in persistent pH state.

## 18.3 Runtime changes required

1. Replace one scalar `state_code` semantics with pH facet bundle.
2. Add `DESCRIPTOR` or equivalent neutral facet kind.
3. Move H₂O reaction classes to Parameter Registry.
4. Preserve raw H₂O and KCl separately.
5. Add method metadata.
6. Add source conflict / source alternatives.
7. Add mechanism readiness references.
8. Remove `CAPACITY` from neutral pH.
9. Remove generic pH `LIMITATION` from persistent layer.
10. Remove universal causal-lineage prose as executable meaning.
11. Add per-facet census.
12. Add Golden Cases PH01–PH20.

---

# 19. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 19.1 Owner workbook current pH(H₂O)

Current 21 field-labelled rows span approximately:

```text
5.7–7.2
```

Using NRCS descriptive reaction classes, expected distribution:

```text
MODERATELY_ACID   5
SLIGHTLY_ACID     9
NEUTRAL           7
```

This replaces the previous coarse working distribution based on 5.5/6.5 boundaries.

## 19.2 Runtime protocol world

The protocol carrier contains a materially different world, with examples near:

```text
7.7–8.0 pH H₂O
```

and:

```text
value_origin = MEASURED
assignment_origin = MODELLED
```

Therefore v0.2 must not silently overwrite owner-workbook pH.

Expected:

```text
21/21 soil-source conflict flag remains
```

until D1 reconciliation.

## 19.3 pH KCl

Current owner workbook contains KCl values roughly:

```text
5.2–7.2
```

These stay source-native.

No fixed conversion.

## 19.4 Decision-use

Before soil reconciliation:

```text
display: YES
contextual soft influence: YES, provisional
pH-only hard gate: NO
critical decisions may HOLD: YES
```

---

# 20. SOURCE / AUTHORITY NOTES

## `SRC-NRCS-SSM2017`

USDA-NRCS Soil Survey Manual, Table 3-15.

Use:

- descriptive reaction-class vocabulary;
- method recording as required practice.

Authority:

```text
SOURCE_SUPPORTED / descriptive classification
```

## `SRC-ISO10390-2021`

ISO 10390:2021.

Specifies instrumental pH measurement in a 1:5 soil suspension using:

- water;
- 1 mol/L KCl;
- 0.01 mol/L CaCl₂.

Use:

- proof that measurement medium/procedure is part of the number;
- separate method identities.

## `SRC-NRCS-SSIR51`

USDA-NRCS Soil Survey Field and Laboratory Methods Manual.

Use:

- agronomic interpretation anchor:
  - low pH can be associated with Ca/Mg deficiency, Al toxicity risk, P issues;
  - 7.5–8.4 often carries carbonate / P-micro availability context;
  - >8.4 triggers sodicity follow-up.

Important:

These are **context anchors**, not automatic Field Factor diagnoses.

## `SRC-PSU-ACIDITY`

Penn State Extension, Soil Acidity and Aglime.

Use:

- active pH ≠ total/reserve acidity;
- lime requirement needs exchangeable/reserve acidity context;
- low pH can increase Al/Mn toxicity risk;
- pH affects P/micro availability.

## `SRC-UMN-LIMING`

University of Minnesota Extension.

Use:

- water pH describes active acidity;
- buffer pH / acidity is needed for robust lime-rate determination;
- crop target pH differs.

## Project evidence

- ГОСПОДАРСТВО-ПІЛОТ calculation workbook v0.1;
- Block 8.1 audit;
- Claude deep audit;
- Final Resolution Sweep;
- live `lib/engine/fieldFactor.ts`;
- live `lib/data/soil_analyses.ts`;
- live `data/soil_protocols/soil_analyses.v1.json`.

---

# 21. ACCEPTANCE VERDICT

`CORE_C_PH` final v1 is accepted as a **multi-facet soil-reaction signal**, provided implementation respects:

1. H₂O and KCl stay separate measurements.
2. Reaction class is descriptive, not capacity/limitation.
3. Source conflict remains first-class.
4. Measured value and field assignment remain separate evidence axes.
5. No universal H₂O↔KCl conversion.
6. pH alone does not diagnose nutrient deficiency, Al toxicity, sodicity or carryover.
7. Lime dose is never calculated from pH alone.
8. All agronomic force is contextual Layer 2 output.
9. 7-level force mapping is per named mechanism, not global pH score.
10. pH-related syndromes obey shared-lineage and falsifier rules.
11. Provisional soil state cannot alone create a hard gate.
12. Local calibration is governed and versioned.

---

# 22. NEXT SIGNAL

Після Owner review:

# `SIGNAL 04 · CORE_C_BASE_SATURATION`

Там головне завдання:

- відділити exchange-complex descriptor від BCSR/"ideal ratio" claims;
- не зробити Ca dominance окремим псевдо-голосом;
- розвести CEC, base saturation, Na/sodicity follow-up і nutrient sufficiency;
- прив’язати усе до method/source authority і shared lineage.
