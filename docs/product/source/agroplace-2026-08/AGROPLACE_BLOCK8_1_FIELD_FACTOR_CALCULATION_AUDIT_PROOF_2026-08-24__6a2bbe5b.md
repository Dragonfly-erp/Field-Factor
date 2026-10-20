<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 6a2bbe5bbd9a06e6ed8dfaf5e21b6a121fd5398b024bba3b99c87b8b71bad341. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE — BLOCK 8.1

# FIELD FACTOR CALCULATION AUDIT / PROOF

**Дата:** 2026-08-24  
**Статус:** `INDEPENDENT PRODUCT / AGRONOMIC / RUNTIME AUDIT`  
**Рішення, яке цей документ готує:** чи можна завершувати Block 8 Golden Cases і робити current Field Factor load-bearing у Screen 03 та downstream engines.

\---

## 0\. VERDICT

Поточний Field Factor **не є вигаданим макетом**. У нього вже є сильний технічний фундамент:

```text
source facts
→ one input assembler
→ deterministic Field Factor engine
→ named measurements
→ named thresholds
→ categorical states
→ causal lineage / shared lineage
→ uncertainty / UNKNOWN
→ Screen 03 projection
→ partial causal consumer proof
```

Водночас він **ще не доведений як повний canonical Field Factor v1**.

### Підсумкова оцінка

```text
ENGINE ARCHITECTURE                 PROVEN / strong
NO AGGREGATE SCORE                  PROVEN
MEASUREMENT → STATE TRACE           PROVEN structurally
ГОСПОДАРСТВО-ПІЛОТ MEM\\\_D MATH                  PROVEN descriptively
FULL SIGNAL AGRONOMIC AUTHORITY     PARTIAL
CURRENT DATA AUTHORITY / JOIN       PARTIAL + one critical conflict
FULL 5+5 REGISTRY IMPLEMENTATION    NOT COMPLETE
CURRENT/CANDIDATE/SNAPSHOT RUNTIME  NOT IMPLEMENTED
PRODUCTION RECALCULATION PATH       NOT IMPLEMENTED
```

Аудит охопив 15 current signal keys + missing `CORE\\\_E`:

```text
PROVEN          2
PARTIAL         9
WRONG           3
NOT\\\_IMPLEMENTED 2
```

`WRONG` тут не означає, що сирі дані неправильні. Це означає:

> current \\\*\\\*state wording / causal claim\\\*\\\* може сказати сильнішу річ, ніж підтримує evidence, і не повинен бути load-bearing до ремонту.

### Головний висновок

**Не переписувати Field Factor з нуля.**  
Потрібно зберегти current engine skeleton і закрити сім конкретних розривів:

1. перевести input assembly зі static ГОСПОДАРСТВО-ПІЛОТ files на canonical effective Farm/Foundation consumers;
2. розв’язати soil-source / field-assignment conflict;
3. виправити три false-strong states: nutrient, relief, rotation;
4. створити Engine Parameter Registry для thresholds/applicability;
5. реально підключити `MEM\\\_C`, спроєктувати `CORE\\\_E`;
6. додати persisted `CURRENT → CANDIDATE → CONFIRM`, snapshots, manual override/reset;
7. додати per-signal census + Golden Cases після ремонту.

До цього:

```text
Screen 03 explanatory display          GO, з чесними межами
all signals as decision-engine truth   NO-GO
Block 8 final acceptance               WAIT FOR 8.1 critical repairs
```

\---

# 1\. AUTHORITY CHAIN USED

Архів прямо задає порядок authority:

```text
live Git / active product canon
→ accepted architecture/domain contracts
→ final reconciled Owner Explanation
→ audits/evidence matrices
→ historical proposed/superseded material
```

Тому аудит не переносив старі формули поверх current runtime.

## 1.1 Live code / canon pinned for this audit

**Repository:** `Dragonfly-erp/agroplace-weather`  
**Audited visual branch:** `work/visual-screen01-workspace-2026-08-23`

At audit time the branch was:

```text
ahead of main   14 commits
behind main     25 commits
merge base      9ec87d7fa5a123311701ae96304d9d49d1dbfca2
main observed   881794df7aca7a8b3344a5e85459f4d8c036ba8f
```

This divergence is an operational reconciliation issue, not evidence that Field Factor math is wrong. The conclusions below are pinned to the visual-branch files.

Load-bearing files:

```text
docs/CROP\\\_HYBRID\\\_SEEDING\\\_DECISION\\\_CONTRACT\\\_V1.md
lib/engine/fieldFactor.ts
lib/engine/fieldFactorMeasurements.ts
lib/engine/fieldFactor.smoke.ts
lib/workspace/fieldFactorContext.ts
components/workspace/FieldFactorPanel.tsx
components/workspace/Screen03FieldHistory.tsx
lib/workspace/fieldCard.ts
data/soil\\\_protocols/soil\\\_analyses.v1.json
lib/planning/data/господарство-пілот\\\_field\\\_history.v0.json
```

Relevant historical commits:

```text
05717fc  Field Factor number taxonomy / Field Rating relation
d08dd01  seven MEM\\\_D measurements
3a6cf5d  full current 5+5 profile implementation
595fd13  first causal consumer proof
a3cbd31  repair: no numeric contribution handle
21bc339  weather binding/classifier provenance repair
```

## 1.2 Owner / archive sources

Current owner explanation and controls:

```text
02\\\_OWNER\\\_EXPLANATION\\\_CURRENT/07\\\_FIELD\\\_FACTOR\\\_LEARNING/07A
07B1–07B7
07C
03\\\_FINALIZATION\\\_CONTROL\\\_CURRENT/07\\\_RECONCILIATION\\\_PASS
01\\\_AUDITS\\\_MATRICES\\\_REFERENCE/CURRENT\\\_REFERENCE/07D
```

Historical/reference only:

```text
FIELD\\\_FACTOR\\\_CANONICAL\\\_BLUEPRINT\\\_v0\\\_3\\\_MASTER\\\_DNA
M4\\\_IMPLEMENTATION\\\_BRIEF\\\_FIELD\\\_FACTOR\\\_ATTRIBUTION\\\_RESPONSE\\\_CONTEXT
FIELD\\\_FACTOR\\\_MACRO\\\_PROFILE\\\_MODEL\\\_v0\\\_1
DYNAMIC\\\_FIELD\\\_FACTOR\\\_AND\\\_LIVE\\\_CONTEXT\\\_FOUNDATION\\\_DRAFT
FIELD\\\_MEMORY\\\_CANON\\\_V0\\\_3\\\_3
```

These historical files support glass-box, evidence, confidence, attribution and lifecycle principles. They do **not** override the current 5+5 registry or current code.

## 1.3 Actual ГОСПОДАРСТВО-ПІЛОТ data used

Owner-held Google Drive source:

```text
Історія\\\_полів\\\_ГОСПОДАРСТВО-ПІЛОТ.xlsx
Drive id: 1eKGTMER1gurGNvK265oDKzO6RTndARX1
```

Independent calculations in this audit used the workbook directly.

Runtime proof sources:

```text
21 fields
168 Field×Season yield observations
21 runtime soil analyses
current fieldFactor.smoke
```

\---

# 2\. WHO ACTUALLY CALCULATES FIELD FACTOR TODAY

The answer to the Owner’s main question is precise.

## 2.1 Current flow

```text
STATIC ГОСПОДАРСТВО-ПІЛОТ DATASET
  passport + 2018–2025 history
+
STATIC soil\\\_analyses.v1.json
+
fieldFactorContext.ts
  assembles FieldFactorInputV1
  builds all farm yield observations
  caches result in memory
↓
buildFieldFactor()               lib/engine/fieldFactor.ts
↓
buildFieldMeasurements()         lib/engine/fieldFactorMeasurements.ts
↓
FieldFactorV1
  signals
  coverage
  measurements
↓
FieldFactorPanel / Screen 03
```

The UI does not calculate the states itself. This is good.

## 2.2 Current major implementation limit

`fieldFactorContext.ts` currently reads:

```text
ГОСПОДАРСТВО-ПІЛОТ\\\_DATASET
SOIL\\\_ANALYSES
```

as static local files and caches the result for the session.

It does **not** build Field Factor from the current effective Farm Workspace package / canonical Supabase consumer views.

Consequences:

```text
user corrects Field History
→ Screen 03 history may change
→ Field Factor input does not necessarily change

user adds soil analysis
→ canonical data may change
→ cached Field Factor does not automatically see it

new Field Factor candidate
→ no persisted candidate exists

reboot
→ engine simply rebuilds from static files
```

This is the largest current product gap.

The current Screen 03 Field Factor is:

> a real deterministic engine projection over the bundled ГОСПОДАРСТВО-ПІЛОТ dataset,

but not yet:

> a production Field Factor service over current canonical truth.

\---

# 3\. WHAT THE ENGINE PRODUCES

Current canon:

```text
FIELD FACTOR = FIELD\\\_CORE + FIELD\\\_MEMORY
```

## FIELD\_CORE

```text
A Physical condition / root access
B Inherent water behavior
C Chemistry / buffering
D Spatial structure
E Inherent operability
```

## FIELD\_MEMORY

```text
A Rotation memory
B Biological memory
C Protection legacy
D Performance / stability
E Management-response memory
```

Current runtime has 15 stable signal keys and no `CORE\\\_E` key.

The signal contract is strong:

```text
signal identity
native measurements
threshold
state
direction
time/spatial scope
confidence
assignment provenance
uncertainty
causal lineage
shared lineage
evidence refs
consumer intent
method version
reference set
```

\---

# 4\. VERDICT SCALE

```text
PROVEN
  mechanically and semantically defensible for v1 within named applicability;
  provenance/UNKNOWN behavior sufficient.

PARTIAL
  useful and directionally defensible, but one or more of:
  source authority, assignment, threshold, causal scope, denominator,
  applicability or data coverage is incomplete.

UNRESOLVED
  no current conclusion is allowed; the correct product output is UNKNOWN/HOLD.

WRONG
  current state wording/semantics can create a false load-bearing claim.
  Raw measurements may still be valid.

NOT\\\_IMPLEMENTED
  contract expects it or code names it, but no working current output exists.
```

\---

# 5\. SIGNAL-BY-SIGNAL AUDIT MATRIX

|Signal|Verdict|Current calculation|Main audit finding|Required disposition|
|-|-|-|-|-|
|`CORE\\\_A\\\_TEXTURE`|**PARTIAL**|clay ≥ 40% → heavy; sand ≥ 60% → light; інакше medium|Клас текстури відтворюється; але texture не доводить доступ кореня, ущільнення чи rooting depth. `MEDIUM → CAPACITY/BUFFERS` сильніше за evidence.|Лишити texture state; не подавати root access/capacity як доведені без фізичних вимірів.|
|`CORE\\\_B\\\_WATER\\\_BEHAVIOUR`|**PARTIAL**|поганий дренаж має пріоритет; інакше CEC <12 / 12–25 / ≥25 як proxy; без носія → UNRESOLVED|Код чесно каже `CEC ≠ PAW` і має shared-lineage з texture. Але CEC — слабкий proxy водоутримання; дренаж — описова класифікація. Один compound signal втрачає другий носій.|Для v1 показувати як partial context; не називати PAW. Пізніше розвести drainage і buffering без double vote.|
|`CORE\\\_C\\\_PH`|**PARTIAL**|<5.5 acid; 5.5–6.5 slightly acid; 6.5–7.3 neutral; 7.3–8 alkaline; ≥8 strongly alkaline|Класифікація зрозуміла, але field assignment поточного протоколу MODELLED; джерело threshold — текстовий ярлик, не parameter/evidence ID. Downstream claims про P/MoA context-specific.|Зберегти descriptive pH state; підтвердити assignment; винести thresholds/applicability у Method Registry.|
|`CORE\\\_C\\\_BASE\\\_SATURATION`|**PARTIAL**|Ca ≥85% → `CA\\\_DOMINANT`; Mg <8% показується як band|Це корисний marker, але universal `LIMITATION` і causal wording про витіснення Mg/K не доведені для кожного поля. Немає симетричного state при Ca<85.|Перейменувати в descriptive marker; не робити load-bearing limitation без method/applicability proof.|
|`CORE\\\_C\\\_ORGANIC\\\_MATTER`|**PARTIAL**|<2 low; 2–3 medium; 3–4 good; ≥4 high|Значення лабораторне, але пороги оголошені як загальні для чорноземів без pinned evidence/applicability. `>=2 → CAPACITY` занадто універсально.|Показувати measurement + class; capacity/limitation — лише після context-aware method approval.|
|`CORE\\\_C\\\_NUTRIENT\\\_SUPPLY`|**WRONG**|P<10 або K<100 → LIMITED; інакше `ADEQUATE / не обмежують`|«Не нижче грубого low threshold» не доводить достатність або відсутність limitation. Crop, target, soil context і method applicability не враховані. Mg/S ігноруються в state.|До load-bearing use замінити на element-specific descriptive states: LOW\_BY\_METHOD / NOT\_LOW\_BY\_METHOD / UNKNOWN. Заборонити слово `ADEQUATE` без consumer-specific contract.|
|`CORE\\\_C\\\_SOIL\\\_ANALYSIS`|**PROVEN**|аналізу немає → UNRESOLVED|Правильно зберігає `missing ≠ normal`. Це чесний guard.|Додати окремий gap для `analysis exists but field assignment unconfirmed`.|
|`CORE\\\_D\\\_RELIEF`|**WRONG**|парситься останнє число slope; >3% → erosion exposed; інакше `RELIEF\\\_CALM / CAPACITY`|Паспортний діапазон без DEM не доводить «спокійний рельєф» або capacity. Внутрішньопольова неоднорідність невідома.|Лишити `DECLARED\\\_SLOPE\\\_RANGE`; максимум `EROSION\\\_EXPOSURE\\\_POSSIBLE`. Без DEM не видавати `RELIEF\\\_CALM/CAPACITY`.|
|`MEM\\\_A\\\_ROTATION\\\_PATTERN`|**WRONG**|повтор підряд → repeat; ≤2 unique crops → narrow; інакше `DIVERSE/SUPPORTS`|На ГОСПОДАРСТВО-ПІЛОТ всі 21 поля стають `DIVERSE`, хоча signal не рахує return intervals, crop families, pathogen bridge, residues чи biological fatigue. Відсутність consecutive repeat ≠ healthy rotation.|Signal має зберігати factual sequence/intervals. Agronomic interpretation передати Rotation engine.|
|`MEM\\\_B\\\_DISEASE`|**PARTIAL**|mean star ≥3 і присутність ≥40% сезонів → recurring pressure|Механіка відтворюється, але raw identity не зведена з Foundation; observation coverage/absence semantics не доведені; threshold — heuristic.|Потрібні harmful\_object\_id, observation event/coverage і threshold authority. До того — tentative memory, не hard fact.|
|`MEM\\\_B\\\_PEST`|**PARTIAL**|mean star ≥3 і присутність ≥40% сезонів → recurring pressure|Ті самі межі: raw identity, denominator, observer scale, missing vs absence.|Так само: canonical object + observation coverage + versioned threshold.|
|`MEM\\\_B\\\_WEED`|**PARTIAL**|mean star ≥3 і присутність ≥40% сезонів → recurring pressure|Ті самі межі; resistance/pressure не можна виводити лише зі star history.|Зберегти recurring observation marker; не підвищувати до resistance/causal truth.|
|`MEM\\\_C\\\_HERBICIDE\\\_MOA\\\_LEGACY`|**NOT\_IMPLEMENTED**|код HRAC у ≥3 seasons → selection pressure|Код існує, але current ГОСПОДАРСТВО-ПІЛОТ census 217 signals математично залишає 0 MEM\_C emissions. У workbook raw MoA repetition є на 21/21 fields — отже bridge raw label → canonical HRAC фактично не працює.|Підключити product/component/MoA canonical identity з Foundation; додати per-signal census smoke. Threshold 3 seasons лишити provisional.|
|`MEM\\\_D\\\_YIELD\\\_PERFORMANCE`|**PARTIAL**|7 measurements; state читає YIELD\_INDEX\_GENERAL через local thresholds|Математика прозора й independently reproduced. Але crop-specific index resolved лише 4/96 pairs; CV часто n=2; DRY\_YEAR\_DELTA unresolved; state thresholds мають local empirical provenance, не universal.|Прийняти descriptive math; signal-specific minima/uncertainty посилити. Не називати mature crop memory там, де 1–2 seasons.|
|`MEM\\\_E\\\_MANAGEMENT\\\_RESPONSE`|**PROVEN**|завжди UNRESOLVED, якщо management effects confounded|Це правильна відмова від false causality. На ГОСПОДАРСТВО-ПІЛОТ crop, rate, tillage та nutrition змінювались разом.|Не «доробляти формулу». Потрібні strip trials або repeated comparable contexts.|
|`CORE\\\_E\\\_OPERABILITY`|**NOT\_IMPLEMENTED**|немає signal key і runtime rule|Canonical 5+5 registry має CORE\_E, але current engine emits max CORE\_A–D. Даних про actual access/impassability/delay майже немає.|Спершу contract: evidence events, geometry constraints, operations delays; потім implementation. Не робити score з compactness/shape.|

\---

# 6\. QUANTITATIVE ГОСПОДАРСТВО-ПІЛОТ PROOF

The audit independently rebuilt the `MEM\\\_D` input series from the Owner workbook.

## 6.1 Source census

```text
Fields                    21
Yield observations        168
Years                     2018–2025
Crops                     5
Crop observations         пшениця озима 46 · соняшник 42 · кукурудза 38 · ріпак озимий 26 · ячмінь ярий 16
```

The 168 observations equal:

```text
21 fields × 8 completed years
```

No yield was predicted or filled.

## 6.2 Field Rating source

The workbook `Рейтинг` column contains:

```text
min      1.0
max      10.0
median   7.1
```

This is a **1–10 populated scale**, not a populated 20-point scale.

Current code comments and Block 5 describe `ratingRaw` as a 20-point Owner scale.

Therefore:

```text
SOURCE DATA
!= CURRENT LABEL
```

No silent `×2` conversion is authorized.

## 6.3 Field Rating vs YIELD\_INDEX\_GENERAL

Independent workbook result:

```text
Pearson correlation    0.512
Spearman correlation   0.321
```

This is not the strong `rho ≈ 0.84–0.87` reported for the separate 147-field validation dataset.

That does not invalidate either dataset.

It proves:

> ГОСПОДАРСТВО-ПІЛОТ Field Rating and current MEM\\\_D general yield index are not interchangeable.

Examples:

```text
поле-пілот №3      Rating 1.3   General index 1.062
поле-пілот №15      Rating 1.0   General index 0.871
поле-пілот №9       Rating 10.0  General index 1.109
```

Field Rating must remain a separate carrier.

## 6.4 Current MEM\_D resolution on ГОСПОДАРСТВО-ПІЛОТ

```text
YIELD\\\_INDEX\\\_GENERAL
  resolved: 21 / 21 fields
  range:    0.871–1.109

State under current 0.727 / 1.070 thresholds:
  20 типових · 1 високий · 0 низьких
```

The state is therefore low-resolution on this farm.

It may still be legitimate as a broad local state, but it is not enough to rank the middle.

## 6.5 Crop-specific memory

There are:

```text
Field×Crop pairs             96
YIELD\\\_INDEX\\\_BY\\\_CROP resolved 4
CV\\\_RAW / CV\\\_INDEX resolvable 68
```

Only four crop-specific index cases meet the current 3-year minimum, all in winter wheat:

```text
cf03  3 years  index ≈ 1.069
cf08  3 years  index ≈ 0.944
cf12  3 years  index ≈ 0.944
cf17  3 years  index ≈ 0.889
```

Therefore:

> crop-specific memory is structurally supported, but mostly UNKNOWN on current ГОСПОДАРСТВО-ПІЛОТ history.

## 6.6 Rotation signal behavior

Current formula yields:

```text
ROTATION\\\_DIVERSE = 21 / 21 fields
```

It does so because all fields have >2 crop labels and no consecutive identical crop.

This confirms the signal has almost no discriminating power and does not evaluate actual rotation health.

## 6.7 Biological memory behavior

Current formula reproduces:

```text
Fields with recurring biological pressure = 13 / 21
Signals emitted                           = 13
```

This matches the live commit report.

But the source table has exactly two named slots per category per season, including many named rows with star `0`.

Until observation coverage semantics are formalized, the denominator remains partial.

## 6.8 Protection legacy behavior

In the workbook, an exact raw MoA label repeats in ≥3 seasons on:

```text
21 / 21 fields
```

Yet the measured current Field Factor signal total is 217.

The 217 total is fully reconstructed without any `MEM\\\_C` emission:

```text
CORE\\\_A                    21
CORE\\\_B                    21
CORE\\\_C\\\_PH                 21
CORE\\\_C\\\_BASE\\\_SATURATION    15
CORE\\\_C\\\_ORGANIC\\\_MATTER     21
CORE\\\_C\\\_NUTRIENT\\\_SUPPLY    21
CORE\\\_D                    21
MEM\\\_A                     21
MEM\\\_B                     13
MEM\\\_D                     21
MEM\\\_E                     21
                          ---
TOTAL                    217
```

This is an audit inference from:

* current emission conditions;
* published ГОСПОДАРСТВО-ПІЛОТ counts;
* measured total signals.

It should be converted into an explicit per-signal census smoke.

The likely defect is:

```text
raw historical MoA label
→ hracCodesOf()
→ no canonical code
```

So `MEM\\\_C` is code-present but runtime-absent.

\---

# 7\. MEM\_D MATHEMATICS AUDIT

## 7.1 Yearly normalized index

For each observed Field×Crop×Year:

```text
index =
field yield
÷
median yield of the same crop
in the same year
in the same farm reference set
```

This is mathematically defensible for cross-crop history because raw maize/wheat/sunflower tonnes are not mixed directly.

Verdict:

```text
PROVEN as a descriptive farm-relative measurement
```

## 7.2 YIELD\_INDEX\_GENERAL

```text
median(all valid yearly crop-normalized indices of the Field)
minimum observations = 2
```

Strengths:

* robust median;
* no yield forecast;
* explicit reference set;
* every current ГОСПОДАРСТВО-ПІЛОТ Field resolves.

Limit:

* two observations are too weak for a mature long-term characterization;
* current code allows a state with n=2.

Verdict:

```text
measurement math PROVEN
maturity threshold PARTIAL
```

## 7.3 YIELD\_INDEX\_BY\_CROP

```text
median(indices within one crop)
minimum years of that crop = 3
```

The formula is correct for a crop-conditioned memory component.

Current resolution is only 4/96 Field×Crop pairs.

Verdict:

```text
PROVEN formula
mostly UNRESOLVED data coverage
```

## 7.4 CV\_RAW

```text
sample CV of raw yields
within Field×Crop
minimum n = 2
```

It answers:

> how much actual crop yield varied on this Field.

It does not answer whether the Field held its relative position in the farm.

Verdict:

```text
PROVEN statistic
PARTIAL agronomic strength at n=2
```

## 7.5 CV\_INDEX

```text
sample CV of normalized same-crop/same-year indices
within Field×Crop
```

It answers:

> how much the Field’s relative position varied.

Keeping `CV\\\_RAW` and `CV\\\_INDEX` separate is correct and important.

Verdict:

```text
PROVEN statistic
PARTIAL agronomic strength at n=2
```

## 7.6 INDEX\_FLOOR / INDEX\_CEILING

```text
min(index)
max(index)
```

These are transparent descriptive extremes.

They are sensitive to one bad/exceptional year and must retain n/year trace.

Verdict:

```text
PROVEN descriptive measures
not standalone causal truth
```

## 7.7 DRY\_YEAR\_DELTA

Intended meaning:

```text
Field index in DRY years
−
Field index in NORMAL years
```

Current safeguards:

* year class comes from outside;
* min two observations per class;
* method can carry caveat.

Current actual state:

```text
Screen 03 fieldFactorContext does not pass yearClasses
→ DRY\\\_YEAR\\\_DELTA = UNRESOLVED
```

The previous seasonal-rainfall-tercile classifier was tested and did not order yields; dry years appeared higher than normal across all three major crops. Current canon already calls the stratifier unresolved.

Verdict:

```text
UNRESOLVED
```

Do not invent another classifier inside Screen 03.

The next version requires a separate, approved historical-weather stratifier with:

```text
Weather Zone binding
series identity
year classification method
phase/exposure relevance
method version
applicability
```

\---

# 8\. MEM\_E CAUSAL ATTRIBUTION

Current `MEM\\\_E\\\_MANAGEMENT\\\_RESPONSE` does **not** calculate a response.

It counts available context and returns:

```text
UNRESOLVED
```

because in ГОСПОДАРСТВО-ПІЛОТ:

```text
crop
seeding rate
tillage
nutrition
and year/weather
```

change together.

This is exactly the anti-false-causality behavior required by archive 07B3A and the historical M4 attribution brief.

## Verdict

```text
PROVEN refusal
```

The correct next step is not a better correlation formula.

Required evidence could include:

* strip trials;
* same crop / comparable weather / controlled change;
* repeated comparable management contrast;
* explicit intervention / control evidence.

Until then:

```text
MEM\\\_E stays UNKNOWN
```

\---

# 9\. SOIL SOURCE / ASSIGNMENT AUDIT

This is the most consequential data finding.

## 9.1 Current runtime soil source

`soil\\\_analyses.v1.json` declares:

```text
valueOrigin      MEASURED
assignmentOrigin MODELLED
```

Reason:

```text
protocols do not name Fields
→ samples assigned deterministically by laboratory-ID order
```

Therefore every soil-derived Field Factor signal has two truths:

```text
the number was measured
the field assignment was not measured
```

Current signal contract preserves both axes. That is good.

## 9.2 A second Owner-held soil surface exists

The Google Drive workbook `Аркуш1` contains:

```text
21 rows marked Актуальний
4 older rows
explicit field labels
sampling dates
SAT LAB
bulk density
pH / OM / P / K / CEC / base saturation / micros
```

The values differ materially from the runtime protocol JSON.

Example:

|Field/source|pH H₂O|OM %|P Bray|K|CEC|Ca%|Bulk density|
|-|-:|-:|-:|-:|-:|-:|-:|
|runtime `cf01` protocol assignment|7.84|3.53|10.5|112.4|28.4|94.0|not carried|
|Drive workbook `поле-пілот №1Актуальний`|6.8|12.3|30|139|26.3|90|0.83|
|runtime `cf02` protocol assignment|7.91|3.53|3.45|94.8|28.0|94.3|not carried|
|Drive workbook `поле-пілот №2Актуальний`|6.3|22.8|13|171|52.9|79|0.53|

This audit does not decide that either source is wrong.

It proves:

```text
two soil source surfaces
→ different values
→ not reconciled
→ cannot be silently merged
```

Possible explanations include:

* different campaign;
* different method/source;
* synthetic/demo sheet;
* different sample mapping;
* different spatial scope;
* one outdated or transformed surface.

## 9.3 Consequence

Until Data Owner resolution:

```text
soil-derived Field Factor states
= mechanically reproducible
but not confirmed Field truth
```

They may be shown with their assignment limitation.

They should not silently become load-bearing decisions.

## 9.4 Additional unused data

The Drive workbook contains `Bulk density`.

Current `FieldFactorInputV1` does not carry bulk density.

Current `CORE\\\_A` says root access but actually consumes only texture.

Therefore:

```text
physical evidence exists in an owner source
but is not join-ready / consumer-connected
```

Do not ingest it blindly. Reconcile source and field assignment first.

\---

# 10\. THRESHOLD / PARAMETER AUTHORITY AUDIT

Current `FF\\\_THRESHOLDS` are named in code, which is better than hidden constants.

But most are supported only by human-readable source strings.

There is no canonical Engine Parameter Registry linking:

```text
parameter\\\_id
definition
value/rule
unit
evidence refs
applicability
method version
approval authority
effective dates
consumer bindings
```

## 10.1 Current threshold classes

|Threshold|Current source label|Audit|
|-|-|-|
|clay ≥40%; sand ≥60%|USDA / texture classes|useful heuristic, not full USDA triangle and not root-access proof|
|CEC <12 / ≥25|CEC classes; reused in springSowing|reuse is not validation; CEC remains proxy, not PAW|
|pH 5.5 / 6.5 / 7.3 / 8.0|general arable-soil scale|descriptive only; downstream applicability is crop/method/context specific|
|OM 2 / 3 / 4%|classes for chernozems|context-specific; not universal capacity proof|
|P Bray 10 / 20|Bray class|method-specific; crop/soil/target context missing|
|K 100 / 200|exchangeable K class|method/CEC/texture/crop context missing|
|Ca 85%; Mg 8%; Na 5%|expert labels|no pinned evidence package in current runtime|
|slope >3%|working erosion boundary|too coarse without DEM/shape/exposure|
|bio mean star ≥3, share ≥40%|product heuristic|no canonical observation/threshold authority|
|same HRAC group ≥3 seasons|product heuristic|pressure marker only; no current working HRAC join|
|index 0.727 / 1.070|regression from Owner 20-point scale on 147 Fields|strongest current empirical provenance; still local/versioned, not universal|

## Verdict

```text
thresholds are visible
but parameter authority is PARTIAL
```

Before full decision use, create a bounded `Field Factor Parameter Registry`.

Do not wait for Data Foundation to finish every domain. Start with parameters used by current Screen 03/engine.

\---

# 11\. FIELD RATING AUDIT

## 11.1 Separate concepts

Correct:

```text
Field Rating
!=
Field Factor
```

Current engine does not derive Field Factor state from `ratingRaw`.

In `MEM\\\_D`, the rating is displayed as an additional native measurement, while the state comes from normalized yield history.

This separation is good.

## 11.2 Current mismatch

```text
code / accepted Block 5 label: 20-point scale
Owner workbook populated data: 1.0–10.0
```

The current source does not justify displaying `/20`.

## Disposition

Owner/Data Owner must choose one:

```text
A. workbook is a 10-point scale → label it /10
B. source values are incomplete/normalized → restore authoritative 20-point values
C. approved conversion exists → document/version it
```

Forbidden:

```text
multiply by 2 because it looks convenient
```

This does not block Field Factor math because rating does not determine current states.

It does block truthful Field Rating display.

\---

# 12\. HIDDEN SCORE AUDIT

## 12.1 What is safe

Current Field Factor engine has no:

* weighted sum;
* average across dimensions;
* severity total;
* 0–100 Field Factor;
* numeric contribution units.

The first causal consumer repair explicitly removed a numeric `contributionUnits` handle.

Current UI shows categories/states and measurements.

Verdict:

```text
NO AGGREGATE FIELD FACTOR SCORE = PROVEN
```

## 12.2 Coverage is not a score

```text
core filled / total
memory filled / total
```

is a completeness count.

It must not be used to:

* rank Fields;
* say one Field is better;
* normalize the radar;
* feed decisions.

## 12.3 Field Rating is not hidden Field Factor

The separate Field Rating may remain numeric.

It must not become a disguised sum over Field Factor.

\---

# 13\. DOUBLE-COUNTING AUDIT

## 13.1 Current strong point

The runtime already has:

```text
shared\\\_lineage\\\_id
shared\\\_lineage\\\_instance\\\_id
groupBySharedLineage()
```

and one explicit family:

```text
texture
+
CEC-derived buffering proxy
→ one soil-substrate causal family
```

The consumer is forbidden to sum or average the two carriers.

This is strong and should remain.

## 13.2 Current limitation

Only one shared family is currently declared.

Other possible causal overlaps are not yet protected, for example:

```text
pH
↔ P availability wording

base saturation
↔ K/Mg nutrient supply

rotation pattern
↔ recurrent disease/weed pressure

protection history
↔ carryover / resistance consumer
```

This audit does **not** authorize new lineage groups.

It identifies candidates for a controlled lineage review.

Until then, downstream consumers must not assume every signal is independent merely because `shared\\\_lineage\\\_kind = SOLE`.

Important current semantic:

```text
SOLE = no shared lineage declared
not
SOLE = independence proven
```

\---

# 14\. CURRENT CONSUMER WIRING

`consumer\\\_relevance` on a signal is declared intent.

It is not proof that a consumer reads the signal.

Current confirmed consumers:

```text
Screen 03             display consumer
Yield-gap detail      display/explanation consumer
N3 first slice        one partial causal consumer proof
```

The N3 proof currently covers a bounded soil-buffering/density mechanism, not all 15 signals.

Therefore:

```text
signal says HYBRID / NUTRITION / ROTATION
!=
those engines are fully wired
```

A consumer binding registry remains needed.

\---

# 15\. DATA OWNER / READINESS MATRIX

|Data/Signal family|Current carrier|Data Owner|Method/Authority Owner|Current readiness|
|-|-|-|-|-|
|Field identity/passport|Farm Workspace + ГОСПОДАРСТВО-ПІЛОТ dataset|Farm manager/agronomist|Product domain owner|PARTIAL; static input assembly|
|Texture/physical|Field passport; Drive workbook has bulk density|Soil/Field data owner|Soil/Field Factor method owner|PARTIAL; root-access evidence incomplete|
|Soil chemistry|runtime lab protocols + second Drive sheet|Soil data owner|Nutrition/Soil method owner|CONFLICT / assignment not confirmed|
|Geometry/relief|geometry registry + passport descriptions|Spatial data owner|Spatial method owner|PARTIAL; DEM absent|
|Rotation history|Field History|Agronomy history owner|Rotation method owner|Data present; current state logic WRONG|
|Biological history|raw threat labels/stars|Scout/agronomist|Protection method owner + Foundation identity|PARTIAL|
|Protection/MoA|raw products/MoA|Agronomist|Foundation + Protection method owner|NOT JOIN-READY|
|Yield history|authorized Field History|Farmer/agronomist|Performance method owner|READY for descriptive MEM\_D|
|Weather stratifier|Weather Zone + declared series|Weather data owner|Weather/FF method owner|UNRESOLVED|
|Management response|historical management|Agronomist/experiment owner|Causal method owner|UNRESOLVED by design|
|Operability|operations/access/delay evidence|Operations/field manager|Operability method owner|NOT IMPLEMENTED|
|Field Rating|workbook rating|Owner/consultant|Rating method owner|SCALE CONFLICT|
|Field Factor model|code + parameter set|—|Product/Field Factor Method Owner|PARTIAL; no parameter registry|

\---

# 16\. WHAT CAN BE RECALCULATED TODAY

## Recalculable now, with current limits

```text
texture descriptive state
CEC/drainage partial water-behavior context
pH descriptive class
OM descriptive class
base-saturation marker
raw nutrient measurements
coarse declared slope range
rotation sequence facts
bio recurrence candidate marker
general yield index
floor / ceiling
crop-specific CV where n permits
Field Factor UNKNOWN states
MEM\\\_E honest unresolved state
```

## Must remain UNKNOWN / HOLD

```text
actual root access
compaction/rooting-depth limitation
PAW / true available-water capacity
confirmed field-specific soil state where assignment unresolved
nutrient adequacy for a crop/target
terrain calmness / within-field relief without DEM
true rotation health from current simple rule
confirmed recurring biological pressure without observation coverage/identity
MEM\\\_C protection legacy until canonical HRAC join
DRY\\\_YEAR\\\_DELTA until approved weather stratifier
management response without comparable intervention evidence
CORE\\\_E operability
mature crop-specific memory for 92/96 current Field×Crop pairs
```

\---

# 17\. CRITICAL REPAIRS BEFORE BLOCK 8 GOLDEN CASES

## R1 — Canonical Field Factor input service

Replace:

```text
static ГОСПОДАРСТВО-ПІЛОТ files + session cache
```

with:

```text
effective Farm truth
+ controlled Foundation consumer views
+ input snapshot
+ dependency hash
```

Golden Case must prove that an authorized data change changes the candidate calculation.

## R2 — Soil source reconciliation

Determine relationship/authority between:

```text
runtime soil\\\_protocols source
Drive workbook Аркуш1
```

Confirm field assignment.

Until then, soil signals remain assignment-limited.

## R3 — Repair false-strong states

Mandatory before load-bearing use:

```text
CORE\\\_C\\\_NUTRIENT\\\_SUPPLY
  remove ADEQUATE / “does not limit”

CORE\\\_D\\\_RELIEF
  remove RELIEF\\\_CALM / CAPACITY without DEM

MEM\\\_A\\\_ROTATION\\\_PATTERN
  remove DIVERSE / SUPPORTS from the current shallow rule
```

Preserve raw facts.

## R4 — Field Factor Parameter Registry v1

Register only active current parameters.

Each must have:

```text
parameter\\\_id
rule/value
source/evidence
applicability
method\\\_version
approval status
consumer bindings
```

## R5 — Complete registry truth

```text
MEM\\\_C
  fix canonical product/component/MoA bridge

CORE\\\_E
  define evidence contract, then implement
```

## R6 — Persisted Field Factor lifecycle

Implement accepted Block 5 behavior:

```text
recalculate
→ CANDIDATE
→ compare
→ confirm
→ CURRENT

manual adjustment
→ RESET
→ system result

snapshots retained
```

## R7 — Anti-vacuous calculation acceptance

Add:

```text
per-signal-key census
positive and negative controls
source assignment checks
parameter-version checks
consumer-binding checks
no-score checks
double-counting instance checks
```

\---

# 18\. OWNER DECISIONS REQUIRED

Only consequential decisions:

## D1 — Soil source authority

What is the relationship between:

```text
soil\\\_analyses.v1.json protocols
and
Drive workbook Аркуш1 current soil rows?
```

No automatic merge.

## D2 — Field Rating scale

Is the ГОСПОДАРСТВО-ПІЛОТ source rating:

```text
1–10
or
0–20 with missing conversion/source?
```

No silent scaling.

## D3 — Method authority

Name the role that approves Field Factor parameters and versions.

Recommended:

```text
Field Factor Method Owner
```

This is not the farm Data Owner and not Data Foundation alone.

## D4 — Interim use policy

Recommended:

```text
PROVEN signals       may become load-bearing
PARTIAL signals      display + named limitation; consumer-specific approval
WRONG signals        raw facts only until repaired
NOT\\\_IMPLEMENTED      UNKNOWN / task
```

\---

# 19\. BLOCK 8 DISPOSITION

The Owner accepted the Golden Case concept.

But Block 8 should not certify the current engine unchanged.

Correct sequence:

```text
Block 8.1 audit              DONE
Owner decisions D1–D4        NEXT
R1–R6 bounded repair         THEN
Block 8 Golden Cases         AFTER REPAIR
Screen 03 final acceptance   AFTER GOLDEN CASES
```

A Golden Case must then use:

```text
GIVEN
→ expected source truth
→ expected measurement
→ expected state
→ expected UI
→ forbidden behavior
→ expected writeback/task
```

\---

# 20\. FINAL CONCLUSION

The current Field Factor is **worth saving**.

Its strongest parts are:

* clean 5+5 conceptual frame;
* deterministic signal identity;
* measurement/state separation;
* actual-only yield math;
* reference sets;
* no aggregate score;
* UNKNOWN behavior;
* causal/shared lineage;
* honest MEM\_E refusal;
* one shared UI/engine assembly path.

Its weakest parts are not “a few commas.”

They are:

* static/noncanonical input assembly;
* unresolved soil authority;
* heuristic thresholds without parameter authority;
* three false-strong states;
* missing MEM\_C and CORE\_E;
* unresolved weather stratifier;
* no persisted lifecycle;
* rating scale mismatch.

So the correct v1 verdict is:

```text
FIELD FACTOR ENGINE SKELETON   ACCEPT
CURRENT FULL CALCULATION       PARTIAL
FULL DECISION AUTHORITY        NOT YET
REWRITE FROM ZERO              REJECT
BOUNDED REPAIR + PROOF         GO
```

This is the calculation map needed before final Block 8 acceptance.

