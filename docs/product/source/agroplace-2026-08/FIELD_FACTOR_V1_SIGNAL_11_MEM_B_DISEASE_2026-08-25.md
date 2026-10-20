<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: aeccbf4e6cda18792b87bbc9a0ee3c6e9998e0eb073943ed15c4504f1a48185e. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 11 · `MEM_B_DISEASE`
## Disease-memory evidence contract: canonical pathogen identity, observation events, scouting coverage, zero/absence semantics, host-aware recurrence, modelled/proxy pressure, shared lineage та contextual activation

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** одинадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_B / MEM_B_DISEASE`  
**Role:** еталонний epistemic contract для `MEM_B_DISEASE`; спільні epistemic правила потім перевикористовуються `MEM_B_PEST` і `MEM_B_WEED`  
**Не є runtime authorization:** реалізація після завершення всіх 16 Signal Contracts + Final Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 7db3d3b09b84786245ea44138278ca0b2ce821da`

Ключові live/project surfaces, звірені перед контрактом:

```text
lib/engine/fieldFactor.ts
lib/planning/data/господарство-пілот_field_history.v0.json
supabase/migrations/140_p0_harmful_object_canonical_identity.sql
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_B_DISEASE` у Field Factor v1 — **це пам’ять доказів про хвороби поля в часі**, а не один disease-pressure score і не готовий висновок “хвороба сильна/слабка”.

Канонічне питання:

> **Які канонічно ідентифіковані disease objects на цьому полі реально спостерігались, коли, на якій культурі, у якій просторовій/фенологічній області й за яким coverage; які позитивні observations повторювались; де є лише нульовий/відсутній запис; де є справжнє negative evidence з coverage; а де pressure існує лише як modelled/proxy hypothesis?**

Final v1 розводить **мінімум шість epistemic states**:

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
MODELLED / PROXY_PRESSURE
UNKNOWN
```

Але це **не шість щаблів однієї severity-драбини**.

Вони відповідають на різні питання:

```text
OBSERVED
→ позитивне field evidence існує

RECURRENT_OBSERVED
→ позитивне evidence існує в ≥2 окремих relevant seasons у визначеному window

NO_POSITIVE_RECORD
→ у доступному retained dataset немає позитивного запису
  (але coverage може бути відсутній)

NOT_OBSERVED_WITH_COVERAGE
→ був достатній disease-relevant scouting coverage,
  але об’єкт не виявлено

MODELLED / PROXY_PRESSURE
→ field evidence не спостережене напряму;
  pressure inferred/modelled from named inputs

UNKNOWN
→ не маємо права ні підтвердити, ні спростувати
```

### Абсолютна межа

```text
NO RECORD ≠ NOT OBSERVED
STAR 0 ≠ automatically NOT OBSERVED
WEATHER SUITABLE ≠ DISEASE OBSERVED
HOST PRESENT ≠ DISEASE OBSERVED
FUNGICIDE APPLIED ≠ DISEASE OBSERVED
RAW NAME MATCH ≠ CANONICAL DISEASE ID
UNKNOWN ≠ SAFE
```

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
For each canonical disease object relevant to this Field,
what positive, negative-with-coverage, unresolved, modelled or proxy evidence exists by season,
crop, phase and spatial scope; what recurrence can be established without denominator fraud;
and what evidence may safely feed downstream disease mechanisms?
```

## 1.2 Людською мовою

Signal має дозволити відповісти:

1. Який disease object мається на увазі?
2. Який raw name записав користувач?
3. Чи raw name однозначно прив’язаний до canonical harmful-object ID?
4. Яка культура була в той сезон?
5. Чи культура є підтвердженим host?
6. Коли спостерігали хворобу?
7. На якій фазі?
8. Яку частину поля/рослини реально оглянули?
9. Чи був positive observation?
10. Чи був явний zero?
11. Що саме означав zero у source-native scale?
12. Чи був достатній scouting, щоб zero став negative evidence?
13. Чи просто немає рядка?
14. Скільки relevant host seasons було?
15. Скільки relevant host seasons було реально covered?
16. Скільки позитивних host seasons?
17. Чи це одне season episode чи recurrence?
18. Яка recency?
19. Чи rating є incidence, severity чи лише source-native star?
20. Чи є lab confirmation?
21. Чи є тільки weather/model/satellite proxy?
22. Який downstream mechanism може це читати?
23. Що ще треба виміряти/звірити?

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `MEM_B_DISEASE`

- disease observation events;
- canonical disease identity / unresolved identity;
- source-native disease ratings;
- incidence observations;
- severity observations;
- pathogen detection evidence;
- field/zone spatial scope;
- crop and phase context;
- scouting coverage;
- positive/negative/unknown semantics;
- recurrent-positive descriptors;
- last positive observation;
- modelled historical pressure;
- proxy historical pressure;
- provenance;
- uncertainty.

## 2.2 Що належить `MEM_A`

- crop history;
- host crop sequence;
- return interval facts;
- family/host continuity facts.

`MEM_B` references MEM_A host sequence.

It does not duplicate crop history.

## 2.3 Що належить `MEM_C`

- Protection Legacy;
- repeated MoA;
- carryover;
- resistance suspicion.

Fungicide history may be contextual evidence, але:

```text
fungicide use
≠ disease observation
```

Профілактичне внесення особливо явно доводить цю межу.

## 2.4 Що належить current Weather / Layer 2

- current infection-period suitability;
- current rain/leaf wetness;
- current temperature;
- current forecast;
- current disease model alert.

Поточна погода **не переписує persistent MEM_B**.

## 2.5 Що належить Hybrid/Variety layer

- candidate resistance/tolerance traits;
- disease package;
- genetic resistance evidence.

MEM_B stores field history.

Hybrid/Variety provides candidate response.

## 2.6 Що не належить MEM_B

- fungicide recommendation;
- product ranking;
- “spray now” decision;
- economic treatment threshold;
- universal disease severity score;
- yield-loss estimate;
- field disease-health score.

---

# 3. OBJECT IDENTITY — RAW NAME IS NOT A KEY

Це не optional cleanup. Це load-bearing requirement.

## 3.1 Data Foundation already has canonical harmful-object identity

Live migration `140_p0_harmful_object_canonical_identity.sql` materializes:

```text
279 canonical harmful objects
stable IDs
aliases separated from identity
EPPO/external IDs where available
homonym flags
conflicts preserved
```

Therefore Field Factor must consume this existing identity spine.

Do NOT create:

```text
FieldFactorDiseaseDictionaryV1
```

as a second competing catalog.

## 3.2 Why names cannot be keys

Data Foundation explicitly records **21 homonym cases**.

Example from live migration:

```text
"борошниста роса"
```

can refer to multiple distinct pathogens, including different cereal/pea pathogens.

Likewise raw `Септоріоз` can correspond to different canonical objects, for example:

```text
Septoria helianthi              → sunflower
Zymoseptoria tritici            → wheat
Septoria glycines               → soybean
```

Therefore:

```text
nameRaw = "Септоріоз"
```

is **not disease identity**.

## 3.3 Identity carrier

```yaml
disease_identity:
  raw_name:
  source_object_id:

  canonical_harmful_object_id:
  canonical_object_type: DISEASE

  identity_status:
    EXACT_SOURCE_ID
    ALIAS_MATCHED
    CROP_CONTEXT_RESOLVED
    GROUP_LEVEL_MATCH
    AMBIGUOUS
    RAW_ONLY
    CONFLICTED

  identity_candidates: []
  mapping_ref:
  mapping_version:
  provenance:
```

## 3.4 Crop context may resolve — but cannot guess

Example:

```text
raw "Септоріоз"
crop = winter wheat
```

may permit a governed mapping to wheat STB if:

- canonical relation exists;
- alias rule exists;
- no competing valid candidate remains.

If several identities remain possible:

```text
AMBIGUOUS
```

not best guess.

## 3.5 Group-level identity is legal

Sometimes source truth is genuinely broad:

```text
Fusarium spp.
root rot complex
cereal rusts
```

If Foundation has an accepted group-level object:

```text
GROUP_LEVEL_MATCH
```

is better than invented species precision.

---

# 4. DISEASE OBSERVATION EVENT MODEL

Current two-slot season arrays are too lossy.

Final v1 uses events.

## 4.1 Canonical observation event

```yaml
disease_observation:
  observation_id:
  field_id:
  season_year:

  crop_id:
  crop_identity_status:

  raw_disease_name:
  canonical_harmful_object_id:
  identity_status:

  observation_date:
  crop_phase:
  plant_part:

  spatial_scope:
  geometry_ref:
  scouting_event_ref:

  observation_kind:
    VISUAL_POSITIVE
    VISUAL_ZERO
    INCIDENCE_MEASURED
    SEVERITY_MEASURED
    LAB_PATHOGEN_DETECTED
    LAB_DISEASE_CONFIRMED
    IMAGE_MODEL_OUTPUT
    SATELLITE_PROXY
    MODELLED_PRESSURE

  source_native_rating:
  incidence_pct:
  severity_pct:
  diagnostic_status:

  value_origin:
  observer_or_lab:
  source_ref:
  uncertainty:
```

## 4.2 Events are immutable

Two records in one season remain two records.

Do not:

- keep first;
- overwrite;
- average blindly;
- deduplicate by `nameRaw`.

## 4.3 Same disease, same season

Two observations may represent:

- two dates;
- two zones;
- two canopy layers;
- two scout stops;
- duplicated source slots.

Without evidence, we do not know which.

Therefore all raw events survive.

---

# 5. CRITICAL LIVE DEFECT — FIRST RECORD WINS

Current `fieldFactor.ts` does this inside each season:

```text
seen = Set()
for disease row:
  if same raw name already seen:
      skip
```

This means the first raw record wins.

## 5.1 Real ГОСПОДАРСТВО-ПІЛОТ case: Septoria

`cf01 · 2018 · winter wheat`:

```text
Септоріоз star 4
Септоріоз star 5
```

Current runtime keeps only:

```text
4
```

The second observation disappears.

## 5.2 More serious real case: Phomopsis

`cf01 · 2019 · sunflower`:

```text
Фомопсіс star 0
Фомопсіс star 3
```

Current runtime sees the first zero, marks the name as seen and discards the later positive `3`.

That can convert:

```text
a positive disease-year
```

into:

```text
a non-positive runtime record
```

This is a **load-bearing information-loss defect**.

## 5.3 Final rule

For a field-year-canonical-object:

```text
positive_year = TRUE
if ANY valid observation event is positive
```

But all events remain.

No event-level numeric aggregation is required to establish presence.

---

# 6. POSITIVE OBSERVATION SEMANTICS

## 6.1 Positive visual observation

Legal when source explicitly records disease/symptoms as present:

```text
OBSERVED
```

Identity confidence remains separate.

## 6.2 Lab-confirmed disease

If symptomatic sample + diagnostic assay confirms pathogen/disease:

```text
OBSERVED
diagnostic_status = LAB_CONFIRMED
```

stronger evidence.

## 6.3 Pathogen detected without disease symptoms

Important distinction:

```text
PATHOGEN_DETECTED
≠ DISEASE_OBSERVED
```

A pathogen assay, qPCR, spore trap or latent infection result may create strong **pressure/inoculum evidence**, but must not silently become symptomatic disease observation.

## 6.4 One positive event is enough for `OBSERVED`

It is not enough for:

```text
RECURRENT_OBSERVED
```

---

# 7. ZERO SEMANTICS

`star = 0` is not self-explanatory.

## 7.1 Possible meanings

A source-native zero may mean:

- specifically checked and not found;
- disease considered but absent;
- negligible;
- placeholder;
- “second slot unused”;
- default value;
- data-entry convention.

Unless source contract resolves this:

```text
STAR_ZERO_RECORDED
```

is the only safe machine fact.

## 7.2 Current ГОСПОДАРСТВО-ПІЛОТ

The current history has explicit disease rows with `star=0`.

But scouting coverage and star-scale semantics are not documented.

Therefore current zero gives:

```text
NO_POSITIVE_RECORD contribution
```

not:

```text
NOT_OBSERVED_WITH_COVERAGE
```

## 7.3 Zero + positive in same season

Example:

```text
0 + 3
```

means:

```text
positive_year = TRUE
```

The zero does not cancel the positive.

No averaging to `1.5`.

---

# 8. MISSING RECORD SEMANTICS

## 8.1 No row for disease

Means:

```text
NO_RECORD
```

not absence.

## 8.2 No disease array / empty array

Could mean:

- not scouted;
- no disease entered;
- data missing;
- source system did not support disease records;
- genuinely none observed.

Without coverage metadata:

```text
UNKNOWN / NO_POSITIVE_RECORD_IN_SOURCE
```

## 8.3 We do not materialize false negatives for every canonical disease

There are 279 harmful objects in Foundation.

We do **not** generate:

```text
279 × 21 field negatives
```

from absence of rows.

Persistent storage contains:

- actual events;
- explicit monitored-target negatives;
- model/proxy records;
- derived summaries for relevant/queryable objects.

At query time a consumer may ask:

```text
what memory exists for disease HO:X on field F?
```

and receive:

```text
NO_POSITIVE_RECORD
+
coverage_status
```

without implying absence.

---

# 9. SCOUTING COVERAGE — THE RIGHT TO SAY “NOT OBSERVED”

`NOT_OBSERVED_WITH_COVERAGE` is a stronger claim than `NO_POSITIVE_RECORD`.

It requires a coverage contract.

## 9.1 External support

Plant disease scouting guidance repeatedly requires representative sampling across the field.

UNL wheat disease guidance recommends:

- representative area;
- X/W/Z field traversal patterns;
- frequent stops;
- upper/lower canopy inspection;
- repeated scouting through season.

Penn State IPM guidance likewise emphasizes:

- representative plants throughout the field;
- multiple locations;
- disease/crop-specific scouting methods.

Therefore a negative disease statement has meaning only relative to:

```text
where
when
what crop/phase
what plant part
what method
how much coverage
what target disease scope
```

## 9.2 Coverage carrier

```yaml
scouting_event:
  scouting_event_id:
  field_id:
  crop_id:

  date:
  crop_phase:

  purpose:
    TARGET_DISEASE
    DISEASE_SET
    GENERAL_CROP_SCOUTING

  target_object_ids: []
  detectable_object_scope_ref:

  spatial_design:
    WHOLE_FIELD_REPRESENTATIVE
    TRANSECT
    W_PATTERN
    X_PATTERN
    Z_PATTERN
    ZONE_TARGETED
    EDGE_ONLY
    HOTSPOT_ONLY
    POINT_ONLY
    UNKNOWN

  stops_count:
  plants_or_units_assessed:
  plant_parts_assessed:
  canopy_layers:

  spatial_coverage:
  phase_coverage:
  detection_method:

  observer:
  source_ref:
  coverage_quality:
  uncertainty:
```

## 9.3 Negative-evidence eligibility

For disease object D in host season Y:

```text
NOT_OBSERVED_WITH_COVERAGE
```

requires all:

1. host crop relevant;
2. scouting occurred;
3. disease D or appropriate disease set was within detectable scope;
4. crop phase/plant part was appropriate enough for that protocol;
5. spatial coverage passed the method-specific negative-evidence gate;
6. no positive event was recorded.

No universal “10 plants = sufficient” rule is adopted.

Different diseases require different methods.

## 9.4 Edge/hotspot scouting

A targeted hotspot visit can prove:

```text
disease observed in hotspot
```

but cannot prove:

```text
disease not observed across whole field
```

---

# 10. INCIDENCE ≠ SEVERITY ≠ SOURCE-NATIVE STAR

## 10.1 Disease incidence

American Phytopathological Society terminology:

```text
incidence
= proportion/percentage of sampled units diseased
```

Example carrier:

```text
18 diseased plants / 100 assessed = 18% incidence
```

## 10.2 Disease severity

APS terminology:

```text
severity
= amount/proportion of plant tissue affected
```

The sampling unit and scale must be named.

## 10.3 Star

Current ГОСПОДАРСТВО-ПІЛОТ:

```text
star 0–5 source-native ordinal rating
```

But there is no proven definition such as:

```text
3 stars = 30% leaf area
```

Therefore:

```text
STAR
≠ INCIDENCE
≠ SEVERITY %
```

## 10.4 Future scale metadata

```yaml
rating_scale:
  scale_id:
  min:
  max:
  category_definitions:
  measured_quantity:
  observer_training:
  reference_diagram:
  version:
```

## 10.5 Current star maturity

```text
SOURCE_NATIVE_ORDINAL
PARTIAL
```

It may order observations on the **same known source scale**.

It must not become universal disease severity.

---

# 11. WITHIN-SEASON SUMMARY — NO EVENT LOSS

For a canonical disease object in one field-year:

```yaml
disease_season_summary:
  field_id:
  season_year:
  crop_id:
  disease_id:

  observation_ids: []

  positive_event_count:
  zero_event_count:
  measured_incidence_events:
  measured_severity_events:

  positive_observed:
  negative_with_coverage:
  coverage_status:

  source_rating_values: []
  season_peak_source_rating:
  season_median_positive_source_rating:

  spatial_scopes: []
  diagnostic_statuses: []
```

## 11.1 `positive_observed`

```text
TRUE if any valid positive event exists
```

## 11.2 Peak source rating

May be stored as descriptive:

```text
max positive source-native star
```

Name it explicitly:

```text
SEASON_PEAK_SOURCE_RATING
```

not `disease severity`.

## 11.3 Same-year duplicates do not count as recurrence

Ten positive observations in 2024:

```text
= one positive season
```

for seasonal recurrence.

---

# 12. HOST SEMANTICS

Recurrence needs a meaningful denominator.

## 12.1 Host relation comes from a versioned registry

Source candidates include:

- Data Foundation accepted host relation;
- EPPO Global Database host lists;
- disease-specific literature.

EPPO host categories themselves are qualitative and distinguish:

```text
Major host
Host
Alternate
Wild/weed
Experimental
Doubtful host
Non-host
```

AgroPlace must retain this nuance.

## 12.2 Host carrier

```yaml
host_relation:
  harmful_object_id:
  crop_id:

  status:
    CONFIRMED_HOST
    MAJOR_HOST
    ALTERNATE_HOST
    EXPERIMENTAL_HOST
    DOUBTFUL_HOST
    NON_HOST
    UNKNOWN

  source_ref:
  version:
```

## 12.3 Denominator eligibility

Default host-year denominator includes:

```text
CONFIRMED_HOST
MAJOR_HOST
```

Other categories require mechanism-specific policy.

Do not count `DOUBTFUL_HOST` as known host silently.

## 12.4 Crop identity unresolved

If crop identity is unresolved:

```text
HOST_STATUS_UNKNOWN
```

The year cannot quietly enter or leave denominator.

---

# 13. THREE RECURRENCE DENOMINATORS — KEEP ALL THREE

For disease D over window W:

## 13.1 Calendar positive share

```text
calendar_positive_share
=
positive_calendar_years / calendar_years_in_window
```

Useful descriptive history density.

## 13.2 Host-year positive share

```text
host_positive_share
=
positive_host_years / known_host_years
```

This says how often positive records occurred among years where a confirmed host was present.

If some host years lack coverage, this is **not detection probability**.

## 13.3 Covered-host positive share

```text
covered_host_positive_share
=
positive_covered_host_years / covered_host_years
```

This is the strongest observation-frequency descriptor when negative coverage is valid.

## 13.4 Host-year coverage

```text
host_year_coverage
=
covered_host_years / known_host_years
```

Separate.

### Example

```text
8 calendar years
4 host years
3 positive host years
3 host years adequately scouted
```

Then:

```text
calendar positive share = 3/8
host positive share     = 3/4
host-year coverage      = 3/4
covered-host positive   = 3/3
```

If all 4 host years were covered and one was negative:

```text
host-year coverage      = 4/4
covered-host positive   = 3/4
```

These are not interchangeable.

---

# 14. RECURRENT_OBSERVED — FACT, NOT “HIGH PRESSURE”

## 14.1 Minimum semantic definition

For a **same canonical disease object** in a stated window:

```text
RECURRENT_OBSERVED
```

requires:

```text
positive evidence
in at least 2 distinct calendar host seasons
```

This is a structural recurrence fact.

It does **not** mean:

```text
high pressure
economic damage
strong force
```

## 14.2 Why no 40% threshold here

Current runtime uses:

```text
mean star ≥3
AND
positive share ≥40% of all seasons
```

That mixes:

- recurrence;
- source-native rating;
- denominator;
- severity-like interpretation.

Final v1 separates them.

## 14.3 Temporal separation

Two observation dates in the same season:

```text
OBSERVED episode
```

not recurrence across seasons.

## 14.4 Identity must be canonical enough

Repeated raw label:

```text
"Борошниста роса"
```

across different crops does not automatically prove recurrence of the same pathogen.

Until canonical identity join:

```text
RAW_LABEL_REPEATED
```

not:

```text
RECURRENT_OBSERVED_CANONICAL_DISEASE
```

---

# 15. RECENCY

Persistent disease memory must preserve time.

Per disease:

```text
first_positive_year
last_positive_year
positive_years[]
years_since_last_positive
```

## 15.1 Exactness

If field history has unknown recent years:

```text
last_positive_known_year
```

can remain a fact.

But:

```text
years_since_last_positive exact
```

may be false because disease could have occurred in an unknown year.

Store:

```text
recency_exact: true/false
unknown_years_since_last_positive: []
```

## 15.2 No universal decay

MEM_B does not invent:

```text
disease memory halves every 3 years
```

Disease-specific persistence belongs to named mechanisms:

- soilborne inoculum;
- residue-borne inoculum;
- airborne recurrent regional disease;
- seedborne disease.

---

# 16. SPATIAL SCOPE

Disease observation must carry spatial meaning.

Possible:

```text
WHOLE_FIELD_REPRESENTATIVE
ZONE
PATCH
EDGE
TRANSECT
POINT
UNKNOWN
```

## 16.1 Patch observation

Can prove:

```text
disease exists somewhere in Field
```

It cannot prove whole-field severity.

## 16.2 Zone recurrence

If the same zone repeatedly expresses disease:

```text
ZONE_RECURRENT_OBSERVED
```

may be useful.

No whole-field promotion without a method.

## 16.3 Field split

A historical point/zone observation moves to child field only if geometry lineage places it there.

Whole-field old observation inherited to children carries:

```text
LINEAGE_INHERITED
spatial_uncertainty
```

---

# 17. MODELLED / PROXY PRESSURE — LEGAL BUT NEVER “OBSERVED”

Owner decision allows modelled/proxy pressure in MEM_B.

## 17.1 `MODELLED_PRESSURE`

May use historical inputs:

```text
host crop
+ disease biology
+ historical weather
+ residue/rotation context
+ soil context
+ model parameters
```

Required:

```yaml
modelled_pressure:
  disease_id:
  field_id:
  season_year:

  model_id:
  model_version:
  input_refs:
  output_native:
  output_band:

  value_origin: MODELLED
  provenance:
  uncertainty:
```

## 17.2 `PROXY_PRESSURE`

Possible:

- satellite symptom pattern;
- regional disease alert;
- neighboring-field pressure;
- residue-risk proxy;
- historical treatment-response clue.

Each proxy must say what it is.

## 17.3 Weather suitability is not disease

APS disease triangle requires:

```text
susceptible host
+ virulent pathogen
+ favorable environment
```

Therefore:

```text
weather favorable
```

alone proves neither pathogen presence nor disease occurrence.

## 17.4 Historical vs current model

Historical modelled pressure can persist as a past-season memory facet.

Current disease forecast:

```text
Layer 2
```

not persistent MEM_B update.

---

# 18. PATHOGEN / SYMPTOM / PRESSURE EVIDENCE AXES

These must remain distinguishable.

```text
SYMPTOMS_OBSERVED
DISEASE_DIAGNOSIS_DECLARED
LAB_DISEASE_CONFIRMED
PATHOGEN_DETECTED
MODELLED_PRESSURE
PROXY_PRESSURE
```

### Example

```text
symptoms compatible with root rot
```

is not the same evidence class as:

```text
Rhizoctonia solani isolated/confirmed
```

## 18.1 Diagnostic conflict

If visual diagnosis and lab diagnosis disagree:

```text
DIAGNOSTIC_CONFLICT
```

Raw observation survives.

No silent overwrite.

---

# 19. CURRENT ГОСПОДАРСТВО-ПІЛОТ STAR SCALE

## 19.1 Current source

Field History stores disease rows like:

```text
kind = disease
nameRaw
objectId = null
star = 0..5
```

## 19.2 Current known status

```text
scale = SOURCE_NATIVE_ORDINAL
scale definition = not established
coverage = not established
object identity = raw name only
```

## 19.3 Allowed current derivations

Allowed:

```text
positive event if star > 0
zero event if star = 0
season peak source rating
positive-season count
median of positive season-peak rating
max source rating
```

All are descriptive.

## 19.4 Forbidden

```text
star 5 = severe disease
star 3 = 30% affected leaf area
mean star = disease severity
star sum
star average across disease objects
```

unless source scale is later formally defined.

---

# 20. FACETS / STATES

## 20.1 Observation state per canonical disease

```text
OBSERVED
RECURRENT_OBSERVED

NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE

MODELLED_PRESSURE_PRESENT
PROXY_PRESSURE_PRESENT

UNKNOWN
```

Parallel facets are allowed.

Example:

```text
OBSERVED
+
MODELLED_PRESSURE_PRESENT
```

can coexist.

## 20.2 Identity facet

```text
CANONICAL_ID_VERIFIED
CANONICAL_ID_MATCHED
GROUP_LEVEL_MATCH
IDENTITY_AMBIGUOUS
RAW_LABEL_ONLY
IDENTITY_CONFLICTED
```

## 20.3 Coverage facet

```text
COVERAGE_CONFIRMED
COVERAGE_PARTIAL
COVERAGE_TARGETED_ZONE_ONLY
COVERAGE_UNKNOWN
```

## 20.4 Diagnostic facet

```text
VISUAL_FIELD_DIAGNOSIS
LAB_CONFIRMED
PATHOGEN_DETECTED_ONLY
DIAGNOSTIC_AMBIGUOUS
DIAGNOSTIC_CONFLICT
```

## 20.5 Recurrence facet

```text
SINGLE_POSITIVE_SEASON
MULTIPLE_POSITIVE_SEASONS
RECURRENCE_CENSORED_BY_IDENTITY
RECURRENCE_CENSORED_BY_HOST_MAPPING
RECURRENCE_CENSORED_BY_HISTORY
```

---

# 21. METHODS / PARAMETERS

Required Method Registry entries:

```text
DIS-M01  disease observation event identity
DIS-M02  harmful-object canonical join
DIS-M03  raw-name ambiguity policy
DIS-M04  crop-context identity resolution
DIS-M05  host relation
DIS-M06  scouting event
DIS-M07  negative-evidence coverage gate
DIS-M08  zero semantics
DIS-M09  missing-record semantics
DIS-M10  incidence
DIS-M11  severity
DIS-M12  source-native ordinal rating
DIS-M13  within-season event summary
DIS-M14  positive season
DIS-M15  recurrence
DIS-M16  calendar denominator
DIS-M17  host-year denominator
DIS-M18  covered-host denominator
DIS-M19  recency
DIS-M20  spatial scope
DIS-M21  diagnostic status
DIS-M22  lab pathogen detection
DIS-M23  modelled historical pressure
DIS-M24  proxy historical pressure
DIS-M25  model/current-layer separation
DIS-M26  shared lineage
DIS-M27  local calibration
DIS-M28  split/merge lineage
DIS-M29  data-gap routing
```

## 21.1 Retired universal runtime threshold

Retire as canonical disease-memory state rule:

```text
meanStar >= 3
AND
positive seasons share >= 40%
```

It may remain as an old-v0.1 audit comparator only.

---

# 22. MATURITY

## 22.1 Raw current user-recorded disease row

```text
OBSERVED / SOURCE_REPORTED event
identity = RAW_ONLY
rating = SOURCE_NATIVE_ORDINAL
coverage = UNKNOWN
maturity = PARTIAL
```

## 22.2 Canonical identity matched

Once row maps to stable `core.harmful_object` identity:

```text
identity maturity improves
```

but observation coverage does not magically improve.

## 22.3 Lab-confirmed disease event

Can be:

```text
HIGH / VERY_HIGH evidence
```

for identity/presence at sampled location/time.

Spatial representativeness remains separate.

## 22.4 `NOT_OBSERVED_WITH_COVERAGE`

Can be strong negative evidence for that:

```text
field/zone
crop
phase
date/window
method
```

It is not eternal proof of absence.

## 22.5 Modelled/proxy pressure

May influence decisions with explicit confidence/provenance.

By Owner decision:

```text
MODELLED/PROXY may be load-bearing
but no hard BLOCK by default
```

## 22.6 Current old runtime `RECURRING_PRESSURE`

```text
PARTIAL / SEMANTICALLY OVERCOMPRESSED
```

not accepted final state.

---

# 23. UNCERTAINTY

Independent axes:

```text
object_identity_uncertainty
diagnostic_uncertainty
rating_scale_uncertainty
scouting_coverage_uncertainty
host_mapping_uncertainty
crop_identity_uncertainty
spatial_uncertainty
phase_uncertainty
temporal_uncertainty
history_coverage
model_uncertainty
proxy_uncertainty
```

## 23.1 Do not collapse

Never:

```text
confidence = 0.63
```

from hidden multiplication of these axes.

## 23.2 Conflict is first-class

Examples:

- visual vs lab diagnosis;
- two canonical identity candidates;
- positive event vs explicit negative on same date;
- source disagreement.

Store conflict.

Do not average.

---

# 24. SHARED LINEAGE / DOUBLE COUNTING

## 24.1 MEM_A host continuity + MEM_B disease

Example:

```text
MEM_A:
same disease host crops repeated

MEM_B:
same disease observed repeatedly
```

These can strengthen one:

```text
DISEASE_RECURRENCE / INOCULUM mechanism
```

They are not automatically two penalties.

## 24.2 Weather model + modelled pressure

If historical model already uses:

```text
weather
+ host
```

do not add:

```text
modelled pressure force
+
same weather force
+
same host continuity force
```

inside the same disease mechanism.

Model input lineage must be declared.

## 24.3 Observed disease + modelled pressure

Observed evidence can validate/calibrate model.

It does not automatically create two independent forces.

## 24.4 Fungicide history

Treatment history does not become disease evidence.

If a protection-response mechanism consumes both:

- disease observation;
- treatment;

it gets one named mechanism output.

## 24.5 Multiple disease objects

Different canonical diseases are different causal objects.

But they still may affect different tasks and must not be summed into:

```text
TOTAL_DISEASE_SCORE
```

---

# 25. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

# 25.1 `DISEASE_RECURRENCE_PRESSURE`

Inputs:

```text
same canonical disease recurrence
+ recency
+ host continuity
+ disease persistence biology
+ current candidate host status
+ current environment
```

Persistent MEM_B supplies recurrence evidence.

Layer 2 decides force.

## 25.2 `CURRENT_DISEASE_ACTIVATION`

Inputs:

```text
MEM_B memory
+ current host crop
+ crop phase
+ current/forecast weather
+ current scouting
```

No current weather inside persistent memory.

## 25.3 `HYBRID_DISEASE_RESISTANCE_MATCH`

Inputs:

```text
MEM_B disease identity/history
+ candidate hybrid/variety resistance evidence
+ current disease relevance
```

This may become a high-priority Hybrid task.

No generic hybrid bonus from “more resistance traits”.

## 25.4 `PROTECTION_DISEASE_CONTEXT`

Inputs:

```text
disease observation/memory
+ current crop/phase
+ current weather
+ active ingredient/object evidence
```

Output may inform Protection layer.

MEM_B itself does not recommend a product.

## 25.5 `DISEASE_SCOUTING_PRIORITY`

If:

```text
host continuity
+ modelled pressure
+ relevant weather
+ no adequate current observation
```

system can generate:

```text
SCOUTING_TASK / DATA GAP
```

rather than invent disease presence.

---

# 26. 7-LEVEL FORCE MAPPING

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

## 26.1 No force from `MEM_B` state alone

Wrong:

```text
RECURRENT_OBSERVED = STRONG
```

Correct:

```text
RECURRENT_OBSERVED
× candidate host
× disease biology
× recency
× current weather
× resistance
→ contextual force
```

## 26.2 `NO_POSITIVE_RECORD`

Produces:

```text
NO positive force
NO negative force
```

Usually:

```text
UNKNOWN / INACTIVE depending mechanism applicability
```

It never gives a crop “safety bonus”.

## 26.3 `NOT_OBSERVED_WITH_COVERAGE`

May lower current disease concern **inside the matching scope/window**, but:

- does not erase older memory;
- does not prove future safety;
- does not create universal PRO.

## 26.4 Modelled/proxy pressure

By Owner rule it may create even:

```text
VERY_STRONG tension
```

if the model/context justifies it.

But:

```text
hard BLOCK by default = forbidden
```

unless an independent gate contract exists.

## 26.5 Observed recurrence

Can support:

```text
STRONG / VERY_STRONG / EXTREME
```

in a disease-specific mechanism.

But no cross-disease sum.

---

# 27. LOCAL CALIBRATION

Disease memory is a prime local-calibration domain.

## 27.1 What can be calibrated

- raw star scale vs measured incidence/severity;
- observer bias;
- modelled pressure vs actual scouting;
- weather model performance;
- disease recurrence relevance;
- host-return effects;
- hybrid resistance response;
- fungicide response;
- zone-specific recurrence.

## 27.2 Calibration should not rewrite observations

If model predicted disease and scouting found none:

```text
observation remains NOT_OBSERVED_WITH_COVERAGE
model performance record is updated
```

Do not change the past event.

## 27.3 Observer scale calibration

If future paired data exist:

```text
source star
+
measured incidence/severity
```

can calibrate a mapping.

Until then, stars stay ordinal.

## 27.4 Lifecycle

```text
LOCAL EVIDENCE
→ calibration proposal
→ out-of-sample/backtest
→ Owner ACCEPT
→ mapping@version
```

---

# 28. RECALCULATION TRIGGERS

Persistent `MEM_B_DISEASE` candidate recalculates on:

- new disease observation;
- new scouting event/coverage metadata;
- lab diagnostic result;
- harmful-object identity repair;
- alias mapping update;
- crop identity correction;
- host mapping version;
- previously unknown year resolved;
- historical modelled-pressure version;
- proxy evidence added/corrected;
- field split/merge;
- source correction/adjudication;
- accepted local calibration.

Do NOT recalc persistent disease memory merely from:

- today’s weather;
- current forecast;
- candidate hybrid;
- fungicide price;
- product availability.

---

# 29. DATA GAPS / DATA OWNERS

## 29.1 `DG-DIS-01 · OBJECT JOIN`

Current ГОСПОДАРСТВО-ПІЛОТ event rows:

```text
objectId = null
```

Need:

```text
raw disease event
→ Data Foundation `core.harmful_object`
```

Data Owner:

```text
Data Foundation
```

## 29.2 `DG-DIS-02 · RAW HOMONYM RESOLUTION`

High-priority raw labels:

```text
Борошниста роса
Септоріоз
Альтернаріоз
```

may map differently by crop/pathogen.

Need crop-aware canonical identity.

## 29.3 `DG-DIS-03 · STAR SCALE`

Need source definition of:

```text
0,1,2,3,4,5 stars
```

If unavailable, preserve ordinal only.

## 29.4 `DG-DIS-04 · ZERO SEMANTICS`

Need to know whether zero means:

- actively not observed;
- placeholder;
- absent second slot;
- other.

## 29.5 `DG-DIS-05 · SCOUTING COVERAGE`

Current history has no:

- route;
- stops;
- plants assessed;
- dates;
- phase;
- spatial coverage;
- target list.

Therefore no current `NOT_OBSERVED_WITH_COVERAGE`.

## 29.6 `DG-DIS-06 · OBSERVATION DATE / PHASE`

Needed for disease-specific detection context.

## 29.7 `DG-DIS-07 · SPATIAL SCOPE`

Whole field vs patch/zone unknown.

## 29.8 `DG-DIS-08 · HOST REGISTRY`

Need accepted:

```text
crop ↔ harmful object host status
```

with source/version.

## 29.9 `DG-DIS-09 · DUPLICATE SLOT SEMANTICS`

Current same disease can appear in both season slots with different stars.

Need source semantics.

Until then:

```text
events retained separately
```

## 29.10 `DG-DIS-10 · SCOUTING INPUT SERVICE`

Need canonical observation/coverage service:

```text
Field History / Scouting
→ Data Foundation identities
→ MEM_B
```

## 29.11 Data Owners

### Observation events

```text
Field History / Scouting / Execution evidence
```

### Harmful-object identity

```text
Data Foundation
```

### Host relations

```text
Data Foundation + disease research authority
```

### Weather/modelled pressure

```text
Weather / model evidence layer
```

### Method/force mapping

```text
Field Factor Method Owner = Owner
```

---

# 30. GOLDEN CASES

## GC-DIS01 · one positive event

```text
wheat
Septoria wheat canonical ID
star 3
```

Expected:

```text
OBSERVED
SINGLE_POSITIVE_SEASON
```

No recurrence.

---

## GC-DIS02 · two observations, same disease, same season

```text
star 4
star 5
```

Expected:

```text
2 events retained
positive season = yes
season peak = 5
season count for recurrence = 1
```

---

## GC-DIS03 · live cf01 Phomopsis 0 + 3

Expected:

```text
both events retained
positive season = TRUE
zero event count = 1
positive event count = 1
```

Forbidden first-record-wins.

---

## GC-DIS04 · two positive seasons

Same canonical disease in 2021 and 2024.

Expected:

```text
RECURRENT_OBSERVED
```

No universal “HIGH”.

---

## GC-DIS05 · same raw name, different canonical disease

```text
"Септоріоз" on wheat
"Септоріоз" on sunflower
```

If canonical mapping differs:

```text
two disease identities
```

No false recurrence.

---

## GC-DIS06 · ambiguous raw name

Raw:

```text
Борошниста роса
```

crop/context insufficient.

Expected:

```text
IDENTITY_AMBIGUOUS
RAW_LABEL_REPEATED if repeated
```

not canonical recurrence.

---

## GC-DIS07 · no row

No disease record, no scouting coverage.

Expected:

```text
NO_POSITIVE_RECORD / UNKNOWN_COVERAGE
```

not `NOT_OBSERVED`.

---

## GC-DIS08 · star zero, semantics unknown

Expected:

```text
STAR_ZERO_RECORDED
NO_POSITIVE_RECORD
```

not negative evidence.

---

## GC-DIS09 · explicit targeted scout, zero

Disease targeted, representative scouting adequate, no symptoms.

Expected:

```text
NOT_OBSERVED_WITH_COVERAGE
```

for that scope/date/phase.

---

## GC-DIS10 · edge-only scout

No disease found on field edge.

Expected:

```text
negative whole-field evidence = NOT ESTABLISHED
```

---

## GC-DIS11 · hotspot positive

One patch positive.

Expected:

```text
OBSERVED at PATCH scope
```

No whole-field severity.

---

## GC-DIS12 · non-host year

Disease D, crop is confirmed non-host.

Expected:

```text
year excluded from host denominator
```

---

## GC-DIS13 · host status unknown

Expected:

```text
HOST_STATUS_UNKNOWN
```

Year not silently included/excluded.

---

## GC-DIS14 · recurrence denominators

8 calendar years, 4 host years, 3 positive.

Expected all separate:

```text
3/8 calendar
3/4 host
coverage separately
```

---

## GC-DIS15 · partial coverage

4 host years, only 2 adequately scouted, 1 positive.

Expected:

```text
host_positive = 1/4
host_coverage = 2/4
covered_host_positive = 1/2
```

---

## GC-DIS16 · fungicide used prophylactically

Expected:

```text
no disease observation inferred
```

---

## GC-DIS17 · lab pathogen detection only

No visible symptoms.

Expected:

```text
PATHOGEN_DETECTED
```

not `OBSERVED_DISEASE`.

---

## GC-DIS18 · symptomatic + lab confirmed

Expected high-confidence positive disease event.

---

## GC-DIS19 · incidence and severity

Input:

```text
incidence=30%
severity=5%
```

Both retained separately.

No averaging to 17.5.

---

## GC-DIS20 · star not percent

```text
star=4
```

No conversion to 80% severity.

---

## GC-DIS21 · weather favorable only

Expected:

```text
WEATHER_SUITABILITY / model input
```

not disease observation.

---

## GC-DIS22 · host continuity only

Repeated host crops, no disease record.

Expected:

```text
HOST_CONTINUITY_CONTEXT
```

not disease observed.

---

## GC-DIS23 · modelled historical pressure

Model says high pressure in 2022, no scouting.

Expected:

```text
MODELLED_PRESSURE_PRESENT
OBSERVED = false/unknown
```

---

## GC-DIS24 · satellite anomaly

Expected:

```text
PROXY_PRESSURE
```

not canonical diagnosis unless independently confirmed.

---

## GC-DIS25 · observed + modelled same disease

One shared mechanism can use both.

No double vote.

---

## GC-DIS26 · MEM_A host continuity + observed disease

Can strengthen one disease recurrence/inoculum mechanism.

No stacked duplicate penalty.

---

## GC-DIS27 · recent vs old recurrence

Same count, different recency.

Persistent facts differ.

Layer-2 force may differ.

---

## GC-DIS28 · unknown recent year

Last known positive 2022, 2024 unknown.

Expected:

```text
last_known_positive=2022
recency_exact=false
```

---

## GC-DIS29 · current weather changes

Persistent MEM_B unchanged.

Layer-2 disease activation changes.

---

## GC-DIS30 · resistant hybrid

Same Field memory.

Candidate resistance changes downstream force.

MEM_B does not change.

---

## GC-DIS31 · susceptible hybrid

Same persistent memory, stronger downstream relevance possible.

---

## GC-DIS32 · no positive record is not PRO

Consumer cannot award candidate a benefit because disease was never recorded.

---

## GC-DIS33 · adequate negative coverage does not erase history

Disease observed 2022, not observed with coverage 2025.

Expected:

```text
2022 positive remains
2025 negative-with-coverage remains
```

No overwrite.

---

## GC-DIS34 · diagnostic conflict

Visual Septoria, lab confirms another pathogen.

Expected:

```text
DIAGNOSTIC_CONFLICT
```

Raw visual observation retained.

---

## GC-DIS35 · field split

Patch observation assigned by geometry to one child.

Other child does not inherit point observation as measured.

---

## GC-DIS36 · whole-field old observation on split

May be inherited to children with:

```text
LINEAGE_INHERITED
spatial uncertainty
```

---

## GC-DIS37 · field merge

Two parent disease histories remain spatially attributable.

No averaged disease score.

---

## GC-DIS38 · identity mapping update

Raw disease gets canonical ID.

Expected:

```text
RECALCULATE
→ CANDIDATE
```

No silent rewrite.

---

## GC-DIS39 · no hidden score

Acceptance rejects:

```text
disease A star
+ disease B star
+ recurrence count
→ DISEASE SCORE
```

---

## GC-DIS40 · modelled very strong tension

A validated model may produce very strong contextual tension.

Expected:

```text
evidence remains MODELLED
hard BLOCK absent unless separate gate exists
```

---

# 31. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 31.1 Current live algorithm

Current `fieldFactor.ts` `bio()`:

1. receives `season.diseases`;
2. groups by `nameRaw`;
3. inside each season uses `seen` to keep only the first same-name row;
4. stores one `star` per raw name per season;
5. calculates:
   - number of seasons with the name;
   - mean star;
   - share = seasons with name / all seasons;
6. calls raw name “recurring” if:

```text
meanStar >= 3
AND
share >= 40%
```

7. emits one `MEM_B_DISEASE` only if at least one raw name passes;
8. gives:

```text
direction = CONSTRAINS
```

and causal claim:

```text
recurring pressure
→ candidate resistance requirement
→ protection strategy
```

## 31.2 Defects

### D1 — first duplicate wins

Can lose stronger or positive same-season evidence.

### D2 — raw name is identity

Unsafe with known homonyms.

### D3 — recurrence denominator is all seasons

Not host-aware.

### D4 — no scouting denominator

Missing row and actual negative scouting are conflated.

### D5 — mean star acts severity-like

But star scale is undefined ordinal.

### D6 — recurrence mixes frequency + rating

One state carries two distinct axes.

### D7 — non-recurring observations disappear

20/21 current v0.1 field summaries are `INTERMITTENT_RECORDED`; live Field Factor may omit them if nothing crosses the runtime recurring threshold.

That violates:

```text
Field Memory should preserve observations
```

### D8 — zero semantics absent

### D9 — no incidence/severity distinction

### D10 — no event/date/phase/spatial scope

### D11 — no negative-with-coverage state

### D12 — no modelled/proxy parallel carrier

### D13 — causal conclusion emitted before candidate/context

`CONSTRAINS` belongs downstream.

## 31.3 Final runtime direction

Persistent layer:

```text
events
→ per-object season summaries
→ recurrence/coverage/recency facets
```

No direct `CONSTRAINS`.

Layer 2:

```text
memory
+ host
+ current weather
+ candidate resistance
→ Force
```

---

# 32. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 32.1 Current Biological_Memory inventory

Current workbook contains:

```text
221 field × raw-disease summary rows
21 fields
18 distinct raw disease labels
```

State distribution:

```text
SINGLE_RECORDED            160
INTERMITTENT_RECORDED       52
NO_POSITIVE_RECORDS          8
RECURRENT_RECORDED_HIGH      1
```

Every row carries current warning:

```text
RAW_NAME__FOUNDATION_JOIN_PENDING
Missing vs true absence not fully resolved
```

This warning is correct and must be upgraded into machine semantics.

## 32.2 Current top-level `MEM_B_DISEASE` by field

Current model-assisted summary:

```text
20 / 21 → INTERMITTENT_RECORDED
1 / 21  → RECURRENT_RECORDED_HIGH
```

The one old “recurrent high” field is:

```text
cf02
raw top label = Борошниста роса
positive years = 4/8
median positive star = 5
```

### Critical identity issue

Data Foundation explicitly documents multiple distinct pathogens sharing the name:

```text
Борошниста роса
```

Therefore this current strongest summary **cannot yet be accepted as one canonical pathogen recurrence**.

Correct v0.2 interim:

```text
RAW_LABEL_REPEATED
IDENTITY_JOIN_REQUIRED
```

until crop-aware harmful-object resolution.

## 32.3 Eight no-positive rows

Current rows with zero positive years remain:

```text
NO_POSITIVE_RECORD
```

They do **not** upgrade to:

```text
NOT_OBSERVED_WITH_COVERAGE
```

because coverage is absent.

## 32.4 Current object IDs

Raw field history:

```text
objectId = null
```

for disease observations.

v0.2 must join to Foundation canonical harmful-object IDs or retain ambiguity.

## 32.5 Same-season duplicates

Real current examples prove event loss risk:

```text
cf01 2018:
  Септоріоз 4
  Септоріоз 5

cf01 2019:
  Фомопсіс 0
  Фомопсіс 3
```

v0.2 preserves all four raw events.

## 32.6 Expected v0.2 field behavior

All 21 fields emit:

```text
MEM_B_DISEASE
```

even if no canonical recurrence is resolved.

For each field:

```text
raw evidence inventory
identity status
coverage status
positive-season facts
recency
model/proxy facets if available
Data Gaps
```

No silent absence.

## 32.7 What v0.2 should NOT do yet

Until host registry + object join + scouting coverage exist:

```text
no trustworthy host-year recurrence for current ГОСПОДАРСТВО-ПІЛОТ
no NOT_OBSERVED_WITH_COVERAGE
no species-level recurrence from ambiguous raw names
no universal disease force
```

That is correct incompleteness.

---

# 33. SOURCE / AUTHORITY NOTES

## `SRC-DF-HARMFUL-OBJECT-140`

Live Data Foundation migration:

```text
140_p0_harmful_object_canonical_identity.sql
```

Use:

- canonical harmful-object IDs;
- aliases separate from identity;
- 279 canonical objects;
- homonym flags;
- EPPO/external authority IDs;
- preserve name conflicts.

Important project fact:

```text
names cannot be keys
```

because Ukrainian homonyms exist.

## `SRC-EPPO-GD`

EPPO Global Database.

Use:

- scientific names / synonyms / EPPO codes;
- host lists where available;
- host-status categories;
- external identity/host evidence.

EPPO itself notes host classifications are qualitative and evidence-dependent.

## `SRC-APS-ASSESSMENT`

American Phytopathological Society disease assessment terminology.

Use:

```text
disease incidence
= proportion of sampled units diseased

disease severity
= amount/area of sampling unit affected
```

Supports strict separation of incidence, severity and source-native ordinal rating.

## `SRC-UNL-SCOUTING`

University of Nebraska CropWatch wheat disease scouting guidance.

Use:

- representative field area;
- X/W/Z traversal;
- repeated field stops;
- canopy inspection;
- repeated scouting.

Supports requirement that a negative disease statement needs named coverage.

## `SRC-PSU-IPM-SCOUTING`

Penn State Extension IPM scouting guidance.

Use:

- representative plants throughout field;
- multiple locations;
- crop/pest/disease-specific methods;
- field pattern and spatial representativeness.

## Project sources

- ГОСПОДАРСТВО-ПІЛОТ Field History;
- Biological_Memory v0.1;
- Method Register `FF-M09`;
- Signal 10 `MEM_A_ROTATION_PATTERN`;
- Final Resolution Sweep.

---

# 34. ACCEPTANCE VERDICT

`MEM_B_DISEASE` final v1 is accepted as a **disease-evidence memory signal**, provided implementation respects all of the following:

1. Raw disease name is not canonical identity.
2. Data Foundation harmful-object identity is reused; no second local catalog.
3. Homonyms remain visible.
4. Crop context may resolve identity only through governed mapping.
5. Ambiguous disease identity stays ambiguous.
6. Group-level identity is allowed when source precision is broad.
7. Every raw observation event is preserved.
8. Same-season duplicate raw names are not first-record deduplicated.
9. A later positive cannot be erased by an earlier zero.
10. Any positive valid event makes the season positive for that object.
11. Multiple positive events in one season count as one positive season for recurrence.
12. One positive season = OBSERVED, not recurrence.
13. RECURRENT_OBSERVED requires ≥2 distinct positive seasons of the same canonical disease in the stated window.
14. Recurrence is a fact, not HIGH pressure.
15. Current 40% + mean-star rule is retired from canonical recurrence semantics.
16. Star is source-native ordinal, not incidence/severity.
17. Star zero does not automatically mean disease absent.
18. No row does not mean disease absent.
19. NO_POSITIVE_RECORD is distinct from NOT_OBSERVED_WITH_COVERAGE.
20. NOT_OBSERVED_WITH_COVERAGE requires disease-relevant scouting coverage.
21. Negative evidence is spatial/temporal/phase/method scoped.
22. Edge/hotspot scouting cannot prove whole-field absence.
23. Incidence and severity are stored separately.
24. Pathogen detection without symptoms is not automatically disease observation.
25. Visual diagnosis and lab diagnosis can conflict.
26. Calendar positive share is retained.
27. Host positive share is retained.
28. Covered-host positive share is retained.
29. Host-year coverage is retained separately.
30. Host relation is versioned/provenanced.
31. Unknown host mapping does not silently enter/exclude denominator.
32. Recency and exactness are explicit.
33. Unknown recent years can make recency censored.
34. No universal disease-memory decay is invented.
35. Spatial scope is first-class.
36. Modelled historical pressure is allowed.
37. Proxy historical pressure is allowed.
38. Modelled/proxy pressure never masquerades as observed disease.
39. Current weather remains Layer 2.
40. Fungicide use does not prove disease presence.
41. Host continuity does not prove disease presence.
42. Observed + modelled evidence do not automatically double-vote.
43. MEM_A + MEM_B can feed one named shared-lineage mechanism.
44. No aggregate disease score.
45. No sum/average of different disease severities.
46. NO_POSITIVE_RECORD never becomes a positive candidate force.
47. Modelled/proxy evidence may become load-bearing but does not hard-BLOCK by default.
48. Local calibration changes interpretation mappings, not raw historical evidence.
49. All 21 ГОСПОДАРСТВО-ПІЛОТ fields must emit MEM_B_DISEASE, not only threshold-crossing fields.
50. Current ГОСПОДАРСТВО-ПІЛОТ object identity/coverage gaps remain explicit until resolved.

---

# 35. NEXT SIGNAL

Після Owner review:

# `SIGNAL 12 · MEM_B_PEST`

The **epistemic spine from Signal 11 is reused**, not rewritten:

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
MODELLED / PROXY_PRESSURE
UNKNOWN
```

But pest-specific differences must be added:

- life stage;
- count/density vs damage;
- trap vs sweep vs plant counts;
- migrating vs resident pest;
- threshold is current decision-layer, not persistent memory;
- beneficials/natural enemies do not erase pest observation;
- trap zero requires trap-operability/exposure coverage;
- pest presence vs crop injury;
- regional migration alert vs field observation;
- object identity and stage;
- same shared-lineage / anti-double-count principles.
