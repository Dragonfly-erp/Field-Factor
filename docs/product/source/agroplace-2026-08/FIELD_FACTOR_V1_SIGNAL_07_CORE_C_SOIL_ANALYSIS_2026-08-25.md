<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 58433d701c7915ab5529e5abb765c84c1b5911e12ea4e33fb8f42962ab3ba398. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 07 · `CORE_C_SOIL_ANALYSIS`
## Soil evidence/readiness contract: sample identity, field assignment, methods, depth/date, source conflict, HOLD/UNKNOWN, Data Gap routing та Data Foundation bridge

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** сьомий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_C / CORE_C_SOIL_ANALYSIS`  
**Signal role:** `EVIDENCE_READINESS`  
**Agronomic force eligibility:** `FALSE`  
**Не є runtime authorization:** реалізація після Final Signal Registry + Method/Parameter Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 7db3d3b09b84786245ea44138278ca0b2ce821da`

Ключові live-файли, проти яких звірено контракт:

```text
lib/engine/fieldFactor.ts
lib/engine/evidenceProvenance.ts
lib/data/soil_analyses.ts
scripts/import-soil-protocols.mjs
data/soil_protocols/soil_analyses.v1.json
data/soil_protocols/README.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_C_SOIL_ANALYSIS` — **не ще одна “пелюстка родючості” і не незалежний causal vote.**

Це контрольна точка, яка відповідає:

> **Чи має AgroPlace право використовувати конкретні soil observations цього поля, для яких саме downstream facets, з якою доказовою якістю, якими обмеженнями і що треба зробити, якщо права поки немає?**

Його функція:

```text
RAW / FOUNDATION SOIL OBSERVATIONS
→ identity
→ sample/subject/field assignment
→ method/depth/date/unit integrity
→ source authority
→ conflict preservation
→ per-observation disposition
→ per-consumer readiness
→ Data Gap / HOLD
→ canonical Field Factor input
```

Він **не створює**:

```text
PRO
CONTRA
CAPACITY
LIMITATION
soil score
fertility score
```

і не компенсує жодної агрономічної сили.

Він може створити тільки **integrity/evidence gate**:

```text
PASS
PARTIAL
UNKNOWN
CONFLICTED
HOLD
```

У конкретному downstream-рішенні відсутність або конфлікт load-bearing soil evidence може стати:

```text
CRITICAL_UNKNOWN
→ HOLD
```

Це не agronomic negative force. Це заборона удавати, що ми знаємо те, чого не знаємо.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
Does this field have a traceable, method-identified, spatially and temporally scoped
soil-analysis evidence package whose individual observations may be safely consumed
by Field Factor and downstream mechanisms, and where are the unresolved conflicts,
held observations and acquisition tasks?
```

## 1.2 Людською мовою

Сигнал має дозволити відповісти:

1. Чи взагалі є soil analysis?
2. Який саме sample / protocol лежить під кожним числом?
3. Хто реально є source?
4. Який subject фактично sampled?
5. Як sample дісталася саме цього AgroPlace field?
6. Чи є GPS/field label або assignment змодельований?
7. Яка глибина?
8. Звідки ми знаємо глибину?
9. Коли sample взята / аналізована?
10. Яким методом виміряний кожен analyte?
11. Чи не втратилися method / unit / raw columns на importer→typed→runtime bridge?
12. Чи метод applicable для цього pH/depth/sample handling?
13. Чи є два джерела, що суперечать одне одному?
14. Чи можна один analyte використати, навіть якщо інший HOLD?
15. Який Data Gap треба створити?
16. Хто Data Owner?
17. Чи може конкретний downstream decision продовжити роботу, чи має HOLD?

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Це signal про доказ, а не про агрономічний стан

`CORE_C_SOIL_ANALYSIS` володіє:

```text
evidence package readiness
sample / observation identity
source identity
subject identity
field assignment
method metadata
depth/date metadata
unit integrity
schema parity
source conflicts
per-observation usability
consumer readiness
Data Gap routing
```

Він **не володіє значенням агрономічного висновку**.

### Приклад

```text
pH H2O = 5.7
```

Observation і його доказова придатність контролюються тут.

Але:

```text
PH_H2O_MODERATELY_ACID
```

належить `CORE_C_PH`.

Так само:

```text
P Bray = 9
```

readiness → тут.

```text
P_LOW_BY_METHOD
```

→ `CORE_C_NUTRIENT_SUPPLY`.

## 2.2 Він не дублює child signals

No independent vote from:

```text
SOIL_ANALYSIS_READY
+
PH
+
OM
+
P
+
K
```

`SOIL_ANALYSIS_READY` — gate/metadata only.

## 2.3 Source of truth boundary

Final direction:

```text
Data Foundation / canonical evidence release
→ Soil Canonical Input Service
→ Field Factor
```

не:

```text
random static JSON
→ local ad hoc mapping
→ fieldFactor.ts
```

На перехідному етапі repo JSON дозволено як compatibility source, але він має пройти той самий readiness contract.

## 2.4 Raw facts remain immutable

Виправлення:

```text
raw observation
≠ edit original value
```

Correct pattern:

```text
RAW PRESERVED
→ correction/adjudication layer
→ accepted observation / held observation
→ consumer release
```

Це узгоджується з Data Foundation:

```text
DELIVERY != ACCEPTANCE
EVIDENCE != RUNTIME RULE
NO SILENT CONFLICT RESOLUTION
```

---

# 3. MEASUREMENTS / ATOMS

`CORE_C_SOIL_ANALYSIS` не потребує agronomic threshold. Він потребує **структурних atoms**, які роблять число осмисленим.

## 3.1 Observation identity

Кожне soil observation повинно мати stable identity.

Recommended semantic shape:

```yaml
observation_id:
sample_id:
analyte_key:
raw_value:
raw_unit:
source_id:
source_version_id:
source_record_ref:
```

`observation_id` не може бути просто:

```text
field_id + analyte
```

бо на одному полі можуть існувати:

- кілька дат;
- кілька лабораторій;
- кілька методів;
- кілька зон;
- конфліктні джерела.

## 3.2 Sample identity

```yaml
sample:
  sample_id:
  protocol_id:
  source_file_ref:
  collection_date:
  analysis_date:
  depth_top_cm:
  depth_bottom_cm:
  spatial_scope:
  sample_type:
  composite_or_point:
  lab:
```

## 3.3 Subject identity — окремо від field assignment

Це критично.

Потрібно розрізняти:

```text
SOURCE PROVIDER
SAMPLED SUBJECT
TARGET FARM
TARGET FIELD
```

Machine field:

```text
sample_subject_origin:
  SAME_FIELD
  SAME_FARM_UNASSIGNED
  EXTERNAL_ANALOG
  UNKNOWN
```

І окремо:

```text
field_assignment_origin:
  MEASURED
  IMPORTED_EXACT
  DECLARED
  MODELLED
  EXTERNAL_PROXY
  UNKNOWN
```

### Чому це потрібно саме зараз

Current soil importer читає протоколи **двох десятків реальних компаній**, але записує:

```text
sourceOrganisation = "ТОВ Господарство-пілот"
```

бо Owner дозволив використовувати набір як ГОСПОДАРСТВО-ПІЛОТ soil context.

Для final v1 це треба розкласти чесно:

```text
source_organisation_original = actual protocol source
target_farm = ГОСПОДАРСТВО-ПІЛОТ
sample_subject_origin = EXTERNAL_ANALOG or SAME_FARM_UNASSIGNED — за фактом
field_assignment_origin = MODELLED
```

Ми **не відкидаємо Owner-рішення використовувати дані**.

Ми припиняємо втрачати provenance.

## 3.4 Metadata provenance

Не тільки nutrient value має provenance.

Кожне load-bearing metadata field також:

```yaml
depth:
  value: 30
  origin: DECLARED
  source_ref: owner_decision_2026_08_19
```

або:

```yaml
analysis_date:
  value: 2026-03-25
  origin: IMPORTED_FROM_PROTOCOL_FILENAME
```

### Current live nuance

`SAMPLING_DEPTH_CM = 30` у importer — **Owner declaration for the whole set**, не per-sample lab measurement.

Тому final v1 не має права показувати:

```text
depth 30 cm · MEASURED
```

Правильно:

```text
depth 0–30 cm · DECLARED/ASSIGNED METADATA
```

до документального підтвердження sample depth.

## 3.5 Method identity

Per observation:

```yaml
method:
  extraction:
  sample_handling:
  analytical_finish:
  ratio:
  method_standard_ref:
  method_origin:
  completeness:
```

File-level generic string:

```text
"лабораторний аналіз"
```

недостатній.

## 3.6 Units

Raw unit is part of identity.

Unit conversion, якщо потрібен:

```text
new DERIVED observation
```

з:

```text
conversion_rule
conversion_version
derived_from
```

Raw value не переписується.

## 3.7 Chain of custody

Minimal facet:

```text
KNOWN
PARTIAL
UNKNOWN
```

Для current ГОСПОДАРСТВО-ПІЛОТ protocol assignment chain of custody до конкретного field — не встановлена.

---

# 4. DATA LADDER

## 4.1 Premium

```text
field-labelled/GPS sample
+ sample ID
+ exact depth
+ collection date
+ analysis date
+ lab/source
+ exact method per analyte
+ units
+ chain of custody
+ QA/QC where relevant
```

## 4.2 Standard

```text
field-labelled sample
+ sample ID
+ depth/date
+ method
+ lab/source
```

без повного QA/QC package.

## 4.3 Partial

Package справжній, але:

- method incomplete for some analytes;
- depth is declared, not protocol-confirmed;
- chain of custody partial;
- sample handling missing;
- some typed carriers absent.

Individual observations may still be usable.

## 4.4 Modelled assignment

Real lab value:

```text
value_origin = MEASURED
```

but field mapping:

```text
assignment_origin = MODELLED
```

Both axes remain.

The observation can be:

```text
PROVISIONAL
```

but not upgraded to field-measured truth.

## 4.5 External analog

A real soil sample from another field/farm:

```text
MEASURED value
EXTERNAL_ANALOG subject relation
```

This may support:

- proxy;
- method demonstration;
- research prior;
- synthetic/provisional demo.

It cannot become:

```text
measured soil of field cf01
```

## 4.6 Declared

Owner/expert declaration may fill:

- depth;
- source mapping;
- operability of package;
- manual field assignment.

But it stays:

```text
DECLARED
```

## 4.7 Absent

No observation:

```text
ABSENT / UNKNOWN
```

Never:

```text
normal
average
safe
```

---

# 5. DERIVATIONS / READINESS LOGIC

This signal has **no agronomic calculation**.

It has deterministic integrity/readiness derivations.

## 5.1 Observation disposition

Each observation gets one:

```text
USABLE
PROVISIONAL
HELD
SUPERSEDED
UNKNOWN
```

### `USABLE`

All load-bearing metadata required by the requested interpretation is established.

### `PROVISIONAL`

Observation may be used with explicit limitation:

- assignment modelled;
- method partially known;
- source conflict exists but provisional policy names active carrier;
- depth applicability partial.

No standalone hard BLOCK.

### `HELD`

Runtime must not interpret the observation.

Typical reasons:

```text
IMPORT_IDENTITY_DEFECT
UNIT_DEFECT
ANALYTE_IDENTITY_DEFECT
METHOD_NOT_APPLICABLE
SCHEMA_LOSS
SOURCE_SUBJECT_MISMATCH
UNRESOLVED_CONFLICT_CRITICAL
```

### `SUPERSEDED`

A newer/adjudicated record replaces it for active use.

Raw original remains.

### `UNKNOWN`

No enough evidence to decide usability.

## 5.2 Package integrity status

Package-level, **not a score**:

```text
ABSENT
PRESENT_UNVERIFIED
PRESENT_PARTIAL
PRESENT_VERIFIED
CONFLICTED
INTEGRITY_HOLD
```

These are states, not ordinal points.

### `PRESENT_VERIFIED`

Means:

> the package identity and metadata structure are trustworthy enough to expose its individual observations.

It does **not** mean every nutrient is interpretable.

## 5.3 Consumer readiness

Readiness is **per consumer/facet**, not global.

Example:

```yaml
consumer_readiness:
  CORE_C_PH: PROVISIONAL
  CORE_C_ORGANIC_MATTER: PROVISIONAL
  CORE_C_BASE_SATURATION: PARTIAL
  CORE_C_NUTRIENT_SUPPLY_P: HOLD
  CORE_C_NUTRIENT_SUPPLY_K: PROVISIONAL
  CORE_C_NUTRIENT_SUPPLY_S: UNKNOWN
  CORE_B_CEC_PROXY: PROVISIONAL
```

This is one of the most important design decisions in Signal 07.

A broken `P_OLSEN` channel must not erase valid pH.

## 5.4 Conflict set

Two plausible observations about the same semantic slot are never averaged automatically.

```yaml
conflict_set:
  conflict_id:
  semantic_slot:
  observation_refs: [...]
  conflict_type:
  authority_status: OPEN
  current_policy:
  adjudication_ref:
```

Possible conflict types:

```text
VALUE_CONFLICT
METHOD_CONFLICT
SOURCE_IDENTITY_CONFLICT
SUBJECT_ASSIGNMENT_CONFLICT
DEPTH_CONFLICT
UNIT_CONFLICT
IMPORT_MAPPING_CONFLICT
```

## 5.5 Schema parity check

Required invariant:

```text
raw analyte carrier
→ canonical import
→ typed carrier
→ canonical input service
```

must not silently drop supported columns.

State:

```text
SCHEMA_PARITY_PASS
SCHEMA_PARITY_PARTIAL
SCHEMA_PARITY_HOLD
```

---

# 6. FACETS / STATES

## 6.1 Presence facet

```text
SOIL_PACKAGE_ABSENT
SOIL_PACKAGE_PRESENT
```

## 6.2 Identity facet

```text
SAMPLE_ID_VERIFIED
SAMPLE_ID_PRESENT
SAMPLE_ID_CONFLICT
SAMPLE_ID_UNKNOWN
```

## 6.3 Subject/field facet

```text
FIELD_ASSIGNMENT_VERIFIED
FIELD_ASSIGNMENT_IMPORTED_EXACT
FIELD_ASSIGNMENT_DECLARED
FIELD_ASSIGNMENT_MODELLED
FIELD_ASSIGNMENT_EXTERNAL_PROXY
FIELD_ASSIGNMENT_CONFLICTED
FIELD_ASSIGNMENT_UNKNOWN
```

## 6.4 Source facet

```text
SOURCE_IDENTITY_VERIFIED
SOURCE_IDENTITY_PARTIAL
SOURCE_IDENTITY_OVERWRITTEN
SOURCE_IDENTITY_CONFLICTED
SOURCE_IDENTITY_UNKNOWN
```

## 6.5 Method facet

Per analyte:

```text
METHOD_COMPLETE
METHOD_PARTIAL
METHOD_NOT_APPLICABLE
METHOD_CONFLICTED
METHOD_UNKNOWN
```

## 6.6 Depth facet

```text
DEPTH_VERIFIED
DEPTH_DECLARED
DEPTH_PARTIAL
DEPTH_CONFLICTED
DEPTH_UNKNOWN
```

## 6.7 Date/freshness facet

```text
DATE_VERIFIED
DATE_IMPORTED
DATE_DECLARED
DATE_UNKNOWN

FRESHNESS_CURRENT
FRESHNESS_LIMITED
FRESHNESS_EXPIRED_FOR_CONSUMER
FRESHNESS_NOT_APPLICABLE
FRESHNESS_UNKNOWN
```

Freshness is analyte/consumer-specific.

pH/OM and sulfate/nitrate do not share one expiry rule.

## 6.8 Integrity facet

```text
UNIT_PASS
UNIT_HOLD

ANALYTE_IDENTITY_PASS
ANALYTE_IDENTITY_HOLD

SCHEMA_PARITY_PASS
SCHEMA_PARITY_PARTIAL
SCHEMA_PARITY_HOLD
```

## 6.9 Conflict facet

```text
NO_OPEN_CONFLICT
SOURCE_CONFLICT_OPEN
OBSERVATION_CONFLICT_OPEN
METHOD_CONFLICT_OPEN
```

## 6.10 Package disposition

```text
PRESENT_VERIFIED
PRESENT_PARTIAL
CONFLICTED
INTEGRITY_HOLD
ABSENT
```

No:

```text
SOIL_GOOD
SOIL_BAD
SOIL_80_PERCENT_COMPLETE
```

---

# 7. METHODS / PARAMETERS

## 7.1 Required Method Registry entries

```text
SA-M01  soil observation identity
SA-M02  sample identity
SA-M03  subject/farm/field assignment semantics
SA-M04  source identity semantics
SA-M05  metadata provenance
SA-M06  method completeness
SA-M07  unit integrity
SA-M08  raw→typed schema parity
SA-M09  source-conflict construction
SA-M10  conflict adjudication
SA-M11  observation disposition
SA-M12  package integrity status
SA-M13  per-consumer readiness
SA-M14  analyte-specific freshness
SA-M15  chain-of-custody status
SA-M16  Data Gap routing
SA-M17  canonical input snapshot
SA-M18  source release / supersession
```

## 7.2 No completeness score

Forbidden:

```text
soil_analysis_score = 78
method_score = 4/5
quality weighted average
```

A package with perfect metadata and one corrupt load-bearing analyte must expose that defect, not hide it inside 92%.

## 7.3 Critical gates are named

Examples:

```text
GATE_SAMPLE_IDENTITY
GATE_FIELD_ASSIGNMENT
GATE_METHOD_IDENTITY
GATE_UNIT_INTEGRITY
GATE_SCHEMA_PARITY
GATE_SOURCE_CONFLICT
GATE_CONSUMER_APPLICABILITY
```

---

# 8. MATURITY

Maturity belongs to individual claims, not package aesthetics.

## 8.1 Readiness contract logic

```text
PROVEN / final v1 contract candidate
```

The logic that `UNKNOWN != SAFE`, conflicts remain open and observations are individually gated is canonical.

## 8.2 Current owner field-labelled soil surface

Current maturity:

```text
PARTIAL / PROVISIONAL_LOCAL
```

Reasons:

- field-labelled;
- values available;
- source conflict open;
- several methods incomplete;
- chain of custody not fully recovered.

## 8.3 Current protocol source values

Raw numbers:

```text
MEASURED as lab observations
```

Field identity:

```text
MODELLED
```

Subject/source attribution:

```text
requires provenance repair
```

Overall consumer use:

```text
PROVISIONAL / HELD per observation
```

## 8.4 Current field assignment

Deterministic sorting makes mapping:

```text
REPRODUCIBLE
```

but **not proven**.

Reproducibility ≠ truth.

## 8.5 P Olsen channel

Current:

```text
WRONG / UNRESOLVED IMPORT IDENTITY
HELD
```

## 8.6 Missing soil package

```text
UNKNOWN / ABSENT
```

not neutral.

---

# 9. UNCERTAINTY

## 9.1 Independent uncertainty axes

```text
value_uncertainty
sample_identity_uncertainty
source_identity_uncertainty
subject_uncertainty
field_assignment_uncertainty
method_uncertainty
unit_uncertainty
depth_uncertainty
sampling_uncertainty
spatial_uncertainty
temporal_uncertainty
schema_uncertainty
conflict_uncertainty
consumer_applicability_uncertainty
```

## 9.2 Never collapse all axes into one confidence number

UI may show an overall evidence class for compactness, but machine truth retains axes.

Existing runtime principle:

```text
effective evidence = weakest load-bearing link
```

is useful for a consumer ceiling.

But it does not delete original provenance.

## 9.3 Conflict is not ordinary variance

Example:

```text
owner pH = 5.8
protocol-assigned pH = 7.9
```

Wrong:

```text
pH = 6.85 ± 1.05
```

Correct:

```text
SOURCE_CONFLICT_OPEN
```

## 9.4 `CONFLICTED` can be more dangerous than UNKNOWN

UNKNOWN says:

```text
we do not know
```

CONFLICTED can look like knowledge while containing incompatible source worlds.

Therefore conflict is first-class and can trigger HOLD.

---

# 10. SHARED LINEAGE / DOUBLE COUNTING

## 10.1 Readiness is not a causal lineage vote

`CORE_C_SOIL_ANALYSIS` never joins agronomic shared-lineage summation because:

```text
force_eligible = false
```

## 10.2 One raw observation, many consumers

Example:

```text
one pH H2O observation
```

may be referenced by:

- `CORE_C_PH`;
- nutrient method applicability;
- carryover mechanism.

All must reference the **same `observation_id`**.

No copied “pH facts”.

## 10.3 One CEC observation

May feed:

- `CORE_C_BASE_SATURATION`;
- `CORE_B_WATER_BEHAVIOUR`.

Same raw observation reference.

## 10.4 One source conflict

If owner/protocol pH conflict exists, each consumer references the same `conflict_id`.

Do not generate independent “pH conflict”, “nutrient conflict”, “carryover conflict” records that look like three separate evidence failures.

## 10.5 Duplicate sample records

Same sample/analyte imported twice:

```text
identity reconcile first
```

not two independent pieces of evidence.

---

# 11. CONTEXTUAL MECHANISMS

This signal has **control mechanisms**, not agronomic force mechanisms.

## 11.1 `SOIL_EVIDENCE_AVAILABILITY_GATE`

Question:

```text
Is the required soil observation available?
```

Output:

```text
PASS
PARTIAL
UNKNOWN
HOLD
```

## 11.2 `SOIL_OBSERVATION_INTEGRITY_GATE`

Checks:

- analyte identity;
- unit;
- import mapping;
- typed-carrier parity.

Example:

```text
P Olsen 2961 mg/kg
→ HOLD
```

until identity repaired.

## 11.3 `SOIL_METHOD_APPLICABILITY_GATE`

Example:

```text
Bray P
+ calcareous/high-pH context
→ METHOD_NOT_APPLICABLE
→ P consumer receives UNKNOWN_BY_METHOD
```

## 11.4 `SOIL_SOURCE_CONFLICT_GATE`

Question:

```text
Do competing source worlds change the downstream interpretation?
```

If no:

```text
PARTIAL / continue
```

If yes for a load-bearing decision:

```text
CRITICAL_UNKNOWN
→ HOLD
```

## 11.5 `SOIL_ASSIGNMENT_GATE`

Measured value with modelled field assignment:

```text
usable only at provisional evidence ceiling
```

unless consumer contract explicitly permits stronger use.

## 11.6 `SOIL_FRESHNESS_GATE`

Analyte-specific.

A stale nitrate/S observation can HOLD one nutrition pathway while pH remains usable.

---

# 12. 7-LEVEL FORCE MAPPING

## 12.1 Not applicable by design

Global agronomic force vocabulary:

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

does **not apply** to `CORE_C_SOIL_ANALYSIS`.

Canonical output:

```text
force_eligible = false
```

## 12.2 Why this matters

Wrong:

```text
poor soil-analysis readiness
→ STRONG CONTRA for a crop
```

Correct:

```text
poor readiness
→ evidence ceiling / UNKNOWN / HOLD
```

The crop is not worse because our data are worse.

## 12.3 Integrity gate can outrank agronomic forces

Owner arbitration order preserved:

```text
legal / safety / integrity gates
→ agronomic gates
→ critical unknowns
→ forces
```

Therefore this signal may stop a comparison without becoming a negative force.

---

# 13. CONSUMERS

## 13.1 `CORE_C_PH`

Needs:

- pH observation;
- method;
- depth/date;
- assignment;
- source conflict;
- applicability.

## 13.2 `CORE_C_ORGANIC_MATTER`

Needs:

- analyte identity;
- method;
- depth/date;
- source conflict;
- conversion lineage.

## 13.3 `CORE_C_BASE_SATURATION`

Needs:

- CEC method;
- cation method;
- denominator;
- unit;
- carbonate interference;
- source/assignment.

## 13.4 `CORE_C_NUTRIENT_SUPPLY`

Needs per analyte:

- method fingerprint;
- depth;
- freshness where relevant;
- source;
- assignment;
- applicability;
- import integrity.

## 13.5 `CORE_B_WATER_BEHAVIOUR`

May use:

- CEC;
- OM;
- texture-related soil observations.

Readiness signal controls whether the referenced observation is load-bearing.

## 13.6 Carryover / Protection

May need:

- pH;
- OM;
- other substance-specific soil context.

## 13.7 UI / Screen 03

Must be able to show:

```text
soil evidence: CONFLICTED
```

and then expand:

```text
what is measured
what is modelled
what is held
what is missing
what to acquire
```

without forcing user to read raw audit logs.

---

# 14. LOCAL CALIBRATION

This signal has **evidence calibration**, not agronomic response calibration.

## 14.1 What may be calibrated

### Lab/method concordance

Paired samples can establish:

```text
LAB_A_METHOD_X
vs
LAB_B_METHOD_X
```

bias/repeatability.

### Sampling variability

Repeated field samples may estimate:

- within-field variance;
- expected resampling noise;
- zone variability.

### Depth comparability

Only with real paired depth evidence.

No guessed 0–30 → 0–15 conversion.

### Source reliability

Historical error rate may influence review priority, but it **cannot rewrite provenance**.

## 14.2 What cannot be calibrated away

A modelled field assignment cannot become:

```text
MEASURED
```

because its resulting yields “look right”.

Outcome agreement is not chain of custody.

## 14.3 Lifecycle

```text
CALIBRATION_EVIDENCE
→ PROPOSAL
→ validation
→ Owner ACCEPT
→ evidence_rule@version
```

---

# 15. RECALCULATION TRIGGERS

Trigger new `CORE_C_SOIL_ANALYSIS` candidate on:

- new soil package;
- new raw protocol;
- source identity repair;
- field/sample assignment repair;
- method metadata repair;
- depth/date correction;
- unit correction;
- importer/parser version change;
- raw→typed schema change;
- source conflict adjudication;
- Data Foundation release change;
- field split/merge;
- accepted evidence calibration;
- consumer-required freshness expiry.

## 15.1 Lifecycle

```text
CURRENT
→ dependency changed
→ RECALCULATE
→ CANDIDATE
→ delta vs CURRENT
→ HUMAN CONFIRM
→ CURRENT
→ old CURRENT becomes SNAPSHOT
```

## 15.2 Dependency snapshot

Recommended:

```yaml
input_snapshot_hash:
  source_release:
  observation_ids:
  sample_ids:
  method_versions:
  assignment_versions:
  conflict_versions:
  importer_version:
  parameter_registry_version:
```

No silent re-evaluation from mutable JSON.

---

# 16. DATA GAPS

## 16.1 Structured Data Gap contract

Every important soil evidence gap:

```yaml
data_gap:
  gap_id:
  field_id:
  signal_key: CORE_C_SOIL_ANALYSIS
  affected_consumer:
  affected_analyte:

  missing_fact:
  why_it_matters:
  current_disposition:
  current_decision_effect:

  acquisition_route:
  data_owner:
  candidate_source:

  priority:
  status:

  created_from_snapshot_hash:
  resolved_by:
  resolved_at:
```

## 16.2 Priority is task priority, not agronomic score

Recommended semantic classes:

```text
P0_INTEGRITY_BLOCKER
P1_DECISION_MATERIAL
P2_CALIBRATION
P3_ENRICHMENT
```

No weighted priority score.

## 16.3 Current ГОСПОДАРСТВО-ПІЛОТ Data Gaps

### `DG-SA-01 · SOURCE_AUTHORITY`

```text
owner field-labelled workbook
vs
protocol-assigned source
```

Need documentary reconciliation.

Priority:

```text
P0_INTEGRITY_BLOCKER
```

for final soil authority.

### `DG-SA-02 · SAMPLE_SUBJECT_IDENTITY`

Current raw protocol set contains protocols of multiple real companies, while canonical importer rewrites source organisation to ГОСПОДАРСТВО-ПІЛОТ.

Need separate:

```text
original source
sample subject
target farm
field assignment
```

### `DG-SA-03 · FIELD_ASSIGNMENT`

Protocol samples assigned to 21 fields by sorted laboratory ID.

Need:

- original field labels;
- GPS;
- sample map;
- Owner/lab correspondence;
- chain of custody.

### `DG-SA-04 · DEPTH_AUTHORITY`

30 cm is globally declared in importer.

Need documentary confirmation where possible.

### `DG-SA-05 · METHOD_SCHEMA`

Current typed method surface does not match raw JSON shape.

Need canonical typed method object.

### `DG-SA-06 · RAW_TO_TYPED_PARITY`

Raw JSON contains at least:

```text
ph_buffer
salinity
p_olsen
```

that current `SoilAnalysisValuesV1` does not expose.

### `DG-SA-07 · P_OLSEN_IDENTITY`

Raw Olsen values include implausible ~2600–3400 mg/kg records.

Need raw column forensic.

### `DG-SA-08 · K/MG/S METHOD OWNER SURFACE`

Owner field-labelled workbook methods incomplete.

### `DG-SA-09 · CHAIN_OF_CUSTODY`

Need source-to-sample-to-field trace where available.

### `DG-SA-10 · FOUNDATION_RELEASE`

Need canonical Data Foundation soil observation/release path before production hardening.

---

# 17. GOLDEN CASES

## GC-SA01 · no soil package

Input:

```text
soil observations = none
```

Expected:

```text
SOIL_PACKAGE_ABSENT
force_eligible=false
Data Gap created
dependent consumers = UNKNOWN
```

Forbidden:

```text
soil normal
```

---

## GC-SA02 · real lab value, modelled field assignment

Input:

```text
value_origin=MEASURED
assignment_origin=MODELLED
```

Expected:

```text
both axes retained
observation disposition = PROVISIONAL
```

Forbidden:

```text
field value = MEASURED_HIGH_CONFIDENCE
```

---

## GC-SA03 · deterministic assignment is not truth

Input:

```text
sample sorted #1 → field sorted #1
```

Expected:

```text
reproducible mapping
assignment = MODELLED
```

No confidence promotion.

---

## GC-SA04 · 176 samples, 21 assigned

Expected:

```text
21 provisional field assignments
155 unassigned samples remain evidence inventory
```

Forbidden:

```text
155 discarded
```

or:

```text
155 silently belong to ГОСПОДАРСТВО-ПІЛОТ fields
```

---

## GC-SA05 · original source vs target farm

Raw protocol belongs to Company X but is used as ГОСПОДАРСТВО-ПІЛОТ analog/context.

Expected:

```text
source_organisation_original = Company X
target_farm = ГОСПОДАРСТВО-ПІЛОТ
sample_subject_origin = EXTERNAL_ANALOG
```

Forbidden:

```text
source_organisation_original = ГОСПОДАРСТВО-ПІЛОТ
```

unless the protocol itself says so.

---

## GC-SA06 · depth declared

Input:

```text
depth=30
origin=Owner declaration
```

Expected:

```text
DEPTH_DECLARED
```

not `DEPTH_VERIFIED`.

---

## GC-SA07 · pH usable, P held

Package:

```text
pH method valid
P Olsen import defect
```

Expected:

```text
CORE_C_PH readiness = READY/PARTIAL
P Olsen readiness = HOLD
package = PRESENT_PARTIAL / INTEGRITY issue visible
```

No whole-package destruction.

---

## GC-SA08 · one bad analyte does not poison valid others

Same rule for S method missing while K method known.

---

## GC-SA09 · pH source conflict

```text
owner pH 5.8
protocol-assigned pH 7.9
```

Expected:

```text
SOURCE_CONFLICT_OPEN
```

No average.

---

## GC-SA10 · decision not sensitive to conflict

If current consumer does not use pH:

```text
comparison may continue
```

with conflict visible.

---

## GC-SA11 · decision load-bearing on pH

If crop/active ingredient decision requires pH and source worlds change conclusion:

```text
CRITICAL_UNKNOWN
→ HOLD
```

---

## GC-SA12 · raw P Olsen anomaly

```text
2961 mg/kg
method label Olsen
```

Expected:

```text
ANALYTE_IDENTITY_HOLD
```

No decimal shift.

---

## GC-SA13 · raw-to-typed dropped analyte

Raw has `p_olsen`, typed carrier omits it.

Expected:

```text
SCHEMA_PARITY_HOLD for that channel
```

---

## GC-SA14 · typed methods shape mismatch

Raw:

```text
methods[key] = {unit, method}
```

typed contract claims:

```text
Record<string,string>
```

Expected:

```text
schema validator FAIL
```

No `as unknown as` allowed as final authority.

---

## GC-SA15 · prefix bridge

Workspace ID:

```text
farm_господарство-пілот:cf01
```

source field ID:

```text
cf01
```

Expected final:

```text
canonical identity/alias mapping
```

Temporary exact prefix logic may be reproducible, but must not become permanent identity authority.

---

## GC-SA16 · no fuzzy field matching

No sample is assigned by:

- substring;
- Levenshtein;
- nearest field name.

Unknown remains unknown.

---

## GC-SA17 · analyte-specific freshness

Old pH may remain usable under its contract while old sulfate/nitrate becomes stale.

Expected:

```text
different consumer_readiness
```

not one global expiry.

---

## GC-SA18 · new authoritative sample

New field-labelled sample arrives.

Expected:

```text
new observation
→ CANDIDATE package
→ compare old/new
→ explicit confirmation
```

Old observation remains snapshot/provenance.

---

## GC-SA19 · source adjudication

Owner resolves protocol mapping with documentation.

Expected:

```text
adjudication record
conflict closed
active carrier changes by version
```

No raw deletion.

---

## GC-SA20 · field split

Parent field has one composite soil sample; field is split into two child polygons.

Expected:

```text
sample may be inherited as MODELLED/limited contextual evidence
```

not copied as two independently measured child samples.

---

## GC-SA21 · field merge

Two parent fields with different soil packages merge.

Expected:

```text
both source packages retained
spatial conflict/heterogeneity visible
```

No average unless explicit spatial aggregation method exists.

---

## GC-SA22 · missing method

Value exists, method needed for interpretation.

Expected:

```text
raw value visible
consumer readiness = UNKNOWN/HOLD
Data Gap generated
```

---

## GC-SA23 · unit conflict

Source says mg/kg but import mapping cannot be proven.

Expected:

```text
UNIT_HOLD
```

No unit guess.

---

## GC-SA24 · no agronomic force

Even:

```text
SOIL_PACKAGE_CONFLICTED
```

must never emit:

```text
STRONG CONTRA
```

---

## GC-SA25 · no completeness score

No numeric overall soil-analysis quality score.

---

## GC-SA26 · data-gap deduplication

One unresolved sample-to-field assignment used by pH/OM/P/K creates:

```text
one underlying Data Gap / conflict
```

referenced by consumers.

Not four independent tasks.

---

## GC-SA27 · conflict resolved for one analyte only

If pH is reconciled but OM remains conflicting:

```text
pH conflict closed
OM conflict open
package still partial/conflicted
```

No all-or-nothing adjudication.

---

## GC-SA28 · consumer reads governed release

Runtime cannot bypass canonical service and read a raw source table directly for a different answer.

---

# 18. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 18.1 Current `CORE_C_SOIL_ANALYSIS` semantics are structurally incomplete

Live `fieldFactor.ts` emits:

```text
CORE_C_SOIL_ANALYSIS
```

**only when the entire `soil` object is absent**.

If `soil` exists:

```text
CORE_C_SOIL_ANALYSIS signal is not emitted at all.
```

This means today the signal cannot tell the difference between:

```text
fully verified package
modelled assignment
method-incomplete package
source conflict
partially corrupted importer
```

The mere existence of a flat `soil` object hides readiness.

### Final requirement

`CORE_C_SOIL_ANALYSIS` must emit **for every field, every time**.

---

## 18.2 Current `SoilValuesV1` is too flat

Current:

```ts
ph_h2o?: number
ph_kcl?: number
organic_matter_pct?: number
cec?: number
p_bray?: number
k?: number
mg?: number
s?: number
...
```

Lost before Field Factor:

- sample ID;
- protocol ID;
- source ID;
- source version;
- per-analyte method;
- raw unit;
- sample handling;
- depth origin;
- date/freshness;
- alternate sources;
- conflict sets;
- held observations.

### Final direction

`FieldFactorInputV1.soil` must be replaced/superseded by a canonical package with observation refs and metadata.

---

## 18.3 One global `SoilProvenanceV1` is insufficient

Current:

```text
one valueOrigin
one assignmentOrigin
one assignmentNote
```

for all soil signals.

But real package may contain:

```text
pH usable
P method invalid
S method unknown
Olsen corrupt
depth declared
field assignment modelled
```

Each load-bearing observation needs its own provenance/applicability.

---

## 18.4 Current raw→typed schema has silent information loss

Raw canonical JSON includes method/data channels such as:

```text
ph_buffer
salinity
p_olsen
```

Current `SoilAnalysisValuesV1` omits them.

This violates:

```text
EMPTY > INVENTED
```

in a subtler form:

> data exists, but the consumer is made to behave as if it does not.

Final acceptance must include **raw-to-typed parity tests**.

---

## 18.5 Current method type is structurally mismatched

Live `soil_analyses.ts` declares:

```ts
methods: Record<string, string>
```

but raw JSON stores:

```text
methods[key] = {
  unit,
  method
}
```

and the loader uses:

```ts
data as unknown as SoilAnalysesFileV1
```

Therefore TypeScript does not prove schema parity.

Final:

```text
typed schema must match raw shape
runtime validation required
```

---

## 18.6 Current source identity is overloaded

Importer hardcodes:

```text
FARM_ATTRIBUTION = "ТОВ Господарство-пілот"
```

for raw protocols from many companies.

Final:

```text
source organisation
≠ target farm
≠ sampled subject
≠ assigned field
```

All four must remain separate.

---

## 18.7 Current 30 cm depth has the wrong implicit evidence strength

Importer:

```text
SAMPLING_DEPTH_CM = 30
```

from Owner declaration.

Final carrier must preserve:

```text
depth_origin = DECLARED
```

unless protocol proves otherwise.

---

## 18.8 Current sample assignment is reproducible but synthetic/modelled

Importer:

```text
samples sorted by lab ID
fields sorted by fieldId
paired by index
```

Final readiness:

```text
assignment = MODELLED
```

No amount of deterministic replay promotes it.

---

## 18.9 Current source inventory is collapsed

Raw import reads:

```text
samplesAvailable = 176
fieldsAssigned = 21
```

Only assigned 21 are emitted into `analyses`.

Final Data Foundation must preserve:

```text
all raw observations
+
explicit assignment layer
```

Unassigned evidence stays unassigned.

---

## 18.10 Current ID bridge is local string surgery

`soilAnalysisFor()` strips the prefix after `:` to map:

```text
farm_господарство-пілот:cf01 → cf01
```

This is better than fuzzy matching but should become:

```text
canonical identity alias / mapping
```

owned by the input service.

---

## 18.11 Existing evidence bridge is useful but incomplete

`evidenceProvenance.ts` correctly preserves the principle:

```text
effective evidence = weakest load-bearing link
```

and distinguishes:

```text
MEASURED value
+
MODELLED assignment
```

But final soil readiness needs an additional explicit conflict/integrity layer:

```text
provenance axes
+
conflict status
+
method applicability
+
schema integrity
```

No one axis replaces the others.

---

## 18.12 No structured Data Gap output today

Current signal uses:

```text
unresolved_questions: ["агрохімічний аналіз поля"]
```

Final v1 requires structured Data Gap objects with:

- missing fact;
- why;
- acquisition route;
- Data Owner;
- candidate source;
- expected decision impact;
- priority;
- status.

---

# 19. CANONICAL INPUT SERVICE — MINIMUM MACHINE SHAPE

This is not a full Data Foundation database design.

It is the minimum consumer contract Field Factor needs.

```yaml
SoilEvidencePackageV1:
  field_id:
  package_id:
  package_version:
  source_release_refs: []

  package_integrity_status:
  input_snapshot_hash:

  samples:
    - sample_id:
      source_id:
      source_version_id:
      source_record_ref:

      source_organisation_original:
      sampled_subject_id:
      sample_subject_origin:

      target_farm_id:
      target_field_id:
      field_assignment_origin:
      assignment_ref:

      depth_top_cm:
      depth_bottom_cm:
      depth_origin:

      collection_date:
      analysis_date:
      date_origin:

      chain_of_custody_status:

  observations:
    - observation_id:
      sample_id:
      analyte_key:
      raw_value:
      raw_unit:

      method_ref:
      method_completeness:
      applicability_status:

      value_origin:
      uncertainty:

      conflict_ref:
      disposition:

  conflicts: []
  consumer_readiness: []
  data_gaps: []
```

## 19.1 Field Factor stores refs, not copied raw truth

Signal facets should reference:

```text
observation_id
sample_id
conflict_id
method_ref
```

Raw measurements can be shown in UI, but lineage remains recoverable.

---

# 20. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2

## 20.1 Every field gets Signal 07

Expected:

```text
21 / 21 CORE_C_SOIL_ANALYSIS emitted
```

not only missing-soil fields.

## 20.2 Current package-level status

Before D1 soil reconciliation:

```text
21 / 21:
  SOIL_PACKAGE_PRESENT
  SOIL_SOURCE_CONFLICT_OPEN
  package_integrity = CONFLICTED / PARTIAL
```

No field is marked:

```text
SOIL_PACKAGE_VERIFIED
```

solely because values exist.

## 20.3 Protocol-assigned source

Expected:

```text
21 / 21:
  value origin = MEASURED
  field assignment = MODELLED
```

## 20.4 Source inventory

Current import:

```text
176 samples available
21 assigned to fields
155 remain unassigned
```

Final evidence inventory preserves the 155 as unassigned evidence, not field facts.

## 20.5 Depth

Protocol package:

```text
depth = 30 cm
depth_origin = DECLARED
```

until source documentation proves it.

## 20.6 Method readiness

Expected current picture:

```text
pH      → method partial / source conflict
OM      → method partial / source conflict
CEC     → method incomplete / source conflict
BaseSat → method/denominator partial / source conflict
P Bray  → method named, applicability/depth/source limits
P Olsen → HELD import identity defect
K/Mg    → protocol method named, owner-source method unresolved
S       → method unknown
Zn/Mn/Cu/Fe → protocol method named, assignment-limited
B       → protocol method named, assignment-limited
```

## 20.7 Net result

Field Factor v0.2 becomes **more useful despite showing more UNKNOWN** because every UNKNOWN has:

```text
reason
owner
route
impact
```

and no longer contaminates downstream logic as false certainty.

---

# 21. SOURCE / AUTHORITY NOTES

## `SRC-NRCS-KSSL`

USDA-NRCS Kellogg Soil Survey Laboratory guidance and current Laboratory Methods Manual.

Use:

- sample identification;
- layer/depth recording;
- method traceability;
- replicate/QA logic;
- laboratory documentation.

Role:

```text
REFERENCE FOR EVIDENCE / METHOD GOVERNANCE
```

not a ГОСПОДАРСТВО-ПІЛОТ-specific agronomic calibration.

## `SRC-NCERA13-SB1001`

**Recommended Chemical Soil Test Procedures for the North Central Region**.

Use:

- soil sample preparation;
- extraction methods;
- analyte-specific procedures;
- laboratory QA/QC;
- proof that method identity is part of soil-test meaning.

Role:

```text
METHOD REFERENCE
```

not Ukraine production threshold authority.

## Project authority

- `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md`
- Signal 03 `CORE_C_PH`
- Signal 04 `CORE_C_BASE_SATURATION`
- Signal 05 `CORE_C_ORGANIC_MATTER`
- Signal 06 `CORE_C_NUTRIENT_SUPPLY`
- Data Foundation permanent instruction
- live `fieldFactor.ts`
- live `evidenceProvenance.ts`
- live `soil_analyses.ts`
- live soil importer
- raw/canonical soil protocol package.

---

# 22. ACCEPTANCE VERDICT

`CORE_C_SOIL_ANALYSIS` final v1 is accepted as a **non-causal evidence/readiness signal** provided implementation respects all of the following:

1. It emits for every field, not only when soil is absent.
2. It never produces agronomic PRO/CONTRA force.
3. It never produces a soil/fertility score.
4. Package presence does not imply readiness.
5. Observation readiness is per analyte/consumer.
6. One held analyte does not automatically destroy valid others.
7. `UNKNOWN != SAFE`.
8. Raw value, method, unit, sample, source and assignment remain traceable.
9. Metadata fields have their own provenance.
10. Source provider, sampled subject, target farm and target field are distinct identities.
11. Real external samples are not relabelled as same-field measurements.
12. Deterministic assignment remains `MODELLED`.
13. 30-cm depth stays `DECLARED` until source confirmation.
14. Conflicting sources are never averaged or silently resolved.
15. Conflict can create `CRITICAL_UNKNOWN → HOLD` only when decision-context load-bearing.
16. Raw-to-typed schema parity is tested.
17. No `as unknown` cast may serve as final schema proof.
18. `p_olsen` import defect is HELD, not guessed.
19. Valid pH/K/etc. can remain usable while P Olsen is held.
20. Unassigned raw samples remain unassigned evidence.
21. Canonical field identity mapping replaces permanent prefix string surgery.
22. Data Foundation owns raw observations/provenance/conflicts.
23. Field Factor consumes a governed canonical release/service.
24. Existing weakest-link evidence logic is preserved but does not erase original axes.
25. Method applicability is separate from source provenance.
26. Freshness is analyte-specific.
27. Structured Data Gaps replace free-text-only unresolved questions.
28. Data Gap tasks are deduplicated by underlying missing fact/conflict.
29. Lifecycle is `RECALCULATE → CANDIDATE → CONFIRM → CURRENT → SNAPSHOT`.
30. Dependency/input hashes make every Field Factor state replayable.

---

# 23. NEXT SIGNAL

Після Owner review:

# `SIGNAL 08 · CORE_D_RELIEF`

Головні задачі:

- поле не дорівнює одному slope number;
- DEM-derived terrain facets;
- slope / aspect / relative position / convergence-depression / flow-path proxies;
- free DEM = Standard, RTK/machine elevation = Premium;
- terrain evidence vs actual erosion/wetness;
- relief × rainfall × soil-water mechanism;
- no universal `slope >3% = limitation`;
- within-field heterogeneity and zonal scope;
- shared lineage with water/erosion/operability;
- exact implementation delta vs current `RELIEF_CALM / EROSION_EXPOSED`.
