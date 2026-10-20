<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 8758d12ca566caf99599465b9673481d0ad7a72e2224a7dd078510caab1d460d. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 12 · `MEM_B_PEST`
## Pest-memory evidence contract: canonical pest identity, life stage, abundance, sampling units, trap semantics, injury, migration/proxy pressure, recurrence, thresholds and contextual activation

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** дванадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_B / MEM_B_PEST`  
**Role:** pest-specific specialization of the `MEM_B` epistemic spine established by Signal 11  
**Не є runtime authorization:** реалізація після завершення всіх 16 Signal Contracts + Final Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 89a347ab16c65fef768dd7c9c1d6bccd3399a23d`

Ключові live/project surfaces, звірені перед контрактом:

```text
lib/engine/fieldFactor.ts
lib/planning/data/господарство-пілот_field_history.v0.json
supabase/migrations/140_p0_harmful_object_canonical_identity.sql
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
FIELD_FACTOR_V1_SIGNAL_11_MEM_B_DISEASE_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_B_PEST` у Field Factor v1 — **це пам’ять доказів про шкідливі тваринні/членистоногі/нематодні об’єкти в полі**, а не один “pest pressure score” і не готовий treatment verdict.

Канонічне питання:

> **Який canonical pest реально був зафіксований на полі, у якій life stage, на якій культурі/фазі, яким sampling method, у якій sampling unit і spatial scope; де зафіксована лише injury, де лише trap/migration signal, що повторювалось у relevant host seasons, а що є modelled/proxy pressure — без перетворення відсутності запису на “шкідника не було” і без перенесення economic threshold у persistent memory?**

Final v1 зберігає shared MEM_B epistemic spine:

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
MODELLED_PRESSURE
PROXY_PRESSURE
UNKNOWN
```

але **не трактує їх як severity ladder**.

Pest-specific information is carried on independent axes:

```text
ORGANISM IDENTITY
LIFE STAGE
PRESENCE
ABUNDANCE / DENSITY
SAMPLING METHOD
SAMPLING UNIT
INJURY / DAMAGE
TRAP SIGNAL
RESIDENCY / MIGRATION CONTEXT
HOST / CROP / PHASE
SPATIAL SCOPE
RECURRENCE
COVERAGE
BENEFICIAL / NATURAL-ENEMY CONTEXT
PROVENANCE / UNCERTAINTY
```

### Абсолютна межа

```text
PEST OBSERVED
≠ PEST DENSITY MEASURED
≠ CROP INJURY OBSERVED
≠ ECONOMIC THRESHOLD EXCEEDED
≠ TREATMENT JUSTIFIED

TRAP CATCH
≠ FIELD INFESTATION

TRAP ZERO
≠ PEST ABSENT

REGIONAL MIGRATION ALERT
≠ FIELD PEST OBSERVED

BENEFICIALS PRESENT
≠ PEST NOT PRESENT

STAR
≠ COUNT
≠ DENSITY
≠ INJURY %
```

---

# 1. SHARED MEM_B EPISTEMIC INVARIANTS — INHERITED FROM SIGNAL 11

Signal 12 **does not invent a second biological-memory dialect**.

The following rules are inherited unchanged from `MEM_B_DISEASE`:

1. raw name is not canonical identity;
2. all raw observation events survive;
3. no row ≠ absence;
4. explicit zero needs source semantics;
5. `NO_POSITIVE_RECORD` ≠ `NOT_OBSERVED_WITH_COVERAGE`;
6. negative evidence requires coverage;
7. recurrence is based on distinct relevant seasons, not duplicate events;
8. calendar / host / covered-host denominators remain separate;
9. current weather/context does not rewrite persistent memory;
10. modelled/proxy evidence may coexist with observed evidence but never masquerades as it;
11. identity, coverage, spatial scope, recency and uncertainty are independent axes;
12. one causal mechanism gets one vote;
13. no cross-object aggregate biological score;
14. modelled/proxy evidence can be load-bearing with explicit confidence, but does not hard-BLOCK by default;
15. `UNKNOWN ≠ SAFE`.

### Pest specialization

Signal 12 adds the dimensions that disease memory does not need:

```text
life stage
count/density units
trap operation/exposure
injury/damage
adult migration vs resident immature stages
natural enemies
economic/action threshold separation
```

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `MEM_B_PEST`

- direct pest observation events;
- canonical pest identity / ambiguity;
- life stage;
- sex where relevant;
- count/density;
- sampling unit;
- sampling method;
- trap capture;
- trap operation/coverage;
- crop injury observations linked or unlinked to pest identity;
- spatial scope;
- crop/phase context;
- host relation;
- positive/negative/unknown semantics;
- recurrence descriptors;
- resident vs migration evidence;
- historical modelled/proxy pest pressure;
- natural-enemy observations as parallel context evidence;
- provenance and uncertainty.

## 2.2 Що НЕ належить `MEM_B_PEST`

- current economic threshold verdict;
- treatment recommendation;
- product choice;
- active ingredient ranking;
- “spray now”;
- crop-value economics;
- current weather forecast;
- current pest growth model;
- current scouting action plan;
- resistance-to-insecticide state from treatment history;
- total pest score.

## 2.3 Boundary with `MEM_A`

`MEM_A` stores:

```text
crop history
host continuity
return intervals
```

`MEM_B_PEST` stores actual pest evidence.

Repeated host crops do not prove pest presence.

## 2.4 Boundary with `MEM_C`

`MEM_C` later stores Protection Legacy:

- repeated insecticide MoA exposure where applicable;
- resistance suspicion;
- treatment legacy.

A past insecticide application does not prove that a pest was present.

## 2.5 Boundary with current Decision Layer

Current Layer 2 reads:

```text
MEM_B pest memory
+ current crop/phase
+ current pest abundance
+ current weather
+ natural enemies
+ economic/action threshold
+ Protection options
→ current decision force
```

---

# 3. OBJECT TYPE VALIDATION — SOURCE CATEGORY IS NOT AUTHORITY

This is a new pest-specific integrity requirement.

## 3.1 Current ГОСПОДАРСТВО-ПІЛОТ defect: `Вовчок`

Current Biological Memory contains:

```text
Category = PEST
Raw object = Вовчок
```

on **14 of 21 fields**.

Data Foundation canonical identity says:

```text
Вовчок соняшниковий
Orobanche cumana
object_type = WEED
```

Therefore:

```text
source category
≠ canonical object type
```

and must be validated.

## 3.2 Final type gate

Every MEM_B input object passes:

```text
RAW CATEGORY
→ canonical harmful-object identity
→ canonical object_type
→ signal routing
```

Possible results:

```text
PEST_VALIDATED
TYPE_MISMATCH_REROUTE
TYPE_AMBIGUOUS
IDENTITY_UNKNOWN
```

## 3.3 `TYPE_MISMATCH_REROUTE`

Example:

```text
raw:
  category = PEST
  name = Вовчок

canonical:
  object_type = WEED
```

Expected:

```text
do not emit as MEM_B_PEST
preserve raw event
create identity/type correction
route eligible event to MEM_B_WEED after adjudication
```

No silent deletion.

No silent “we know what owner meant”.

---

# 4. PEST IDENTITY — GENERIC LABELS ARE OFTEN NOT SPECIES

Data Foundation already has canonical harmful-object identity.

Field Factor must reuse it.

## 4.1 `Попелиці` is not one safe ID

Current ГОСПОДАРСТВО-ПІЛОТ Biological Memory has raw:

```text
Попелиці
```

on **20/21 fields**.

Foundation contains multiple relevant aphid entities/groups, including examples such as:

```text
Попелиця злакова
Sitobion avenae

Капустяна попелиця
Brevicoryne brassicae

Попелиці (Злакова та Кукурудзяна)
Rhopalosiphum maidis / R. padi group

Звичайна злакова попелиця (greenbug)
Schizaphis graminum
```

Therefore:

```text
raw "Попелиці"
→ GROUP_LEVEL / AMBIGUOUS
```

unless crop/context/source resolves it.

## 4.2 `Трипс` is not one safe ID

Current raw `Трипс` occurs on **19/21 fields**.

Foundation contains:

```text
Пшеничний трипс
Haplothrips tritici

Трипси (пшеничний / ячмінний)
Limothrips denticornis + Haplothrips tritici

Трипс
Frankliniella occidentalis
```

Therefore:

```text
raw "Трипс"
```

cannot be mapped to one species simply because one canonical row has the exact Ukrainian label.

## 4.3 Other generic labels

Examples:

```text
Совка
Клоп
Дротяник
```

may represent:

- group;
- species;
- life-stage complex;
- source shorthand.

Group-level canonical identity is legal if the source only supports group precision.

## 4.4 Identity carrier

```yaml
pest_identity:
  raw_name:
  raw_category:
  source_object_id:

  canonical_harmful_object_id:
  canonical_object_type:

  identity_status:
    EXACT_SOURCE_ID
    ALIAS_MATCHED
    CROP_CONTEXT_RESOLVED
    GROUP_LEVEL_MATCH
    AMBIGUOUS
    RAW_ONLY
    TYPE_MISMATCH
    CONFLICTED

  identity_candidates: []
  mapping_ref:
  mapping_version:
  provenance:
```

---

# 5. LIFE STAGE IS A FIRST-CLASS FACT

Pest presence without life stage can be insufficient for interpretation.

## 5.1 Minimum life-stage vocabulary

```text
EGG
LARVA
NYMPH
ADULT
PUPA
JUVENILE_OTHER
MIXED_STAGES
UNKNOWN_STAGE
NOT_APPLICABLE
```

Optional future refinement:

```text
INSTAR_1
INSTAR_2
...
```

only where the source actually records it.

## 5.2 Why stage matters

Agronomic meaning can differ dramatically.

Example from extension practice:

- alfalfa weevil **larvae** drive feeding injury and treatment sampling;
- adults may be present but cause minimal feeding in some contexts;
- Lygus nymphs and adults have different treatment relevance;
- cutworm adult trap capture is a migration signal while **larvae** cut seedlings.

Therefore:

```text
adult observed
≠ damaging larval stage observed
```

## 5.3 No stage imputation

Wrong:

```text
crop phase + pest name
→ assume larvae
```

Correct:

```text
stage = UNKNOWN_STAGE
```

unless direct evidence or valid model explicitly derives stage.

## 5.4 Modelled stage

Degree-day/phenology model can produce:

```text
MODELLED_STAGE
```

but it stays modelled.

It does not rewrite direct observation.

---

# 6. PEST OBSERVATION EVENT MODEL

Final v1 moves from source slots to events.

```yaml
pest_observation:
  observation_id:
  field_id:
  season_year:

  crop_id:
  crop_phase:

  raw_pest_name:
  canonical_harmful_object_id:
  identity_status:
  canonical_object_type:

  life_stage:
  stage_origin:

  observation_date:

  sampling_method:
  sampling_protocol_ref:
  sampling_unit:
  sample_effort:

  count:
  density:
  incidence_pct:

  source_native_rating:

  spatial_scope:
  geometry_ref:
  scouting_event_ref:

  observation_kind:
    DIRECT_VISUAL_PRESENCE
    DIRECT_COUNT
    DIRECT_DENSITY
    SWEEP_COUNT
    BEAT_SAMPLE
    PLANT_SAMPLE
    SOIL_SAMPLE
    TRAP_CAPTURE
    PHEROMONE_TRAP_CAPTURE
    STICKY_TRAP_CAPTURE
    LIGHT_TRAP_CAPTURE
    INJURY_OBSERVED
    DAMAGE_MEASURED
    MODELLED_PRESSURE
    REGIONAL_MIGRATION_PROXY
    REMOTE_SENSING_PROXY

  value_origin:
  observer_or_source:
  source_ref:
  uncertainty:
```

All raw events survive.

---

# 7. SAMPLING METHOD IS PART OF THE NUMBER

A pest count without method is not decision-ready.

## 7.1 Examples of non-interchangeable units

```text
20 aphids / plant
20 thrips / ear
20 larvae / m²
20 insects / 20 sweeps
20 moths / trap / week
20 beetles / trap / day
```

These are different measurements.

## 7.2 Final unit fingerprint

```yaml
sampling_measurement:
  method:
  target_stage:
  sampled_entity:
  numerator_unit:
  denominator_unit:
  effort:
  exposure_duration:
  crop_phase:
  spatial_design:
  method_version:
```

## 7.3 No universal conversion

Forbidden:

```text
1 insect/sweep
→ 10 insects/m²
```

without a validated pest/method-specific calibration.

## 7.4 Current ГОСПОДАРСТВО-ПІЛОТ star

Current history has:

```text
star 0..5
```

not counts.

Therefore:

```text
SOURCE_NATIVE_ORDINAL
```

not density.

---

# 8. SWEEP / PLANT / SOIL / TRAP COUNTS — SEPARATE CARRIERS

## 8.1 Sweep net

Useful for certain canopy-active pests and rapid presence screening.

Extension practice shows sweep-net methods are pest-specific and can be:

- good presence indicators;
- treatment-supporting for some pests;
- insufficiently accurate for thresholds for others.

Therefore:

```text
SWEEP_COUNT
```

always carries protocol.

## 8.2 Plant / stem / ear count

Examples:

```text
aphids per plant
larvae per stem
thrips per ear
```

These can directly feed threshold mechanisms if the threshold uses the same method/unit.

## 8.3 Soil sampling

For pests like wireworms or soil larvae:

```text
soil core / bait station / volume / area
```

must be explicit.

A zero from visual canopy scouting is not evidence against a soil-stage pest.

## 8.4 Trap capture

Trap counts are a separate observation class.

They may measure:

- presence;
- adult flight;
- migration timing;
- general abundance;
- biofix.

They often do **not** measure crop-damaging life stages directly.

---

# 9. TRAP SEMANTICS — `TRAP ZERO` IS NOT ABSENCE

This is a critical pest-specific rule.

## 9.1 Trap metadata

```yaml
trap_event:
  trap_id:
  field_id:
  target_pest_id:

  trap_type:
    PHEROMONE
    STICKY
    LIGHT
    PITFALL
    BUCKET
    OTHER

  lure_id:
  lure_target:
  lure_installed_at:
  lure_age_days:

  placement:
  height:
  edge_or_center:
  geometry_ref:

  exposure_start:
  exposure_end:
  exposure_days:

  trap_operability:
    ACTIVE_VALID
    LURE_EXPIRED
    DAMAGED
    FLOODED
    COVERED_WITH_DEBRIS
    MISSING
    PLACEMENT_INVALID
    UNKNOWN

  count:
  count_unit:
  observer:
  source_ref:
```

## 9.2 External evidence

Utah State Extension explicitly notes:

```text
zero trap captures do not necessarily mean no moths are present
```

because flight/weather/lure conditions can suppress captures.

For codling moth it also notes old/ineffective lures can create zero catch.

Therefore:

```text
trap count = 0
```

becomes negative evidence only when the **trap-specific negative-evidence contract** is met.

## 9.3 Trap coverage gate

A zero can contribute to:

```text
NOT_DETECTED_BY_VALID_TRAP
```

when:

1. correct target-specific trap/lure;
2. correct placement;
3. valid exposure interval;
4. trap operational;
5. lure valid;
6. target stage expected to be detectable;
7. environmental conditions do not invalidate interpretation under the method;
8. adequate number/spatial distribution of traps if required.

Even then:

```text
NOT_DETECTED_BY_VALID_TRAP
≠ FIELD_PEST_ABSENT
```

unless a pest-specific evidence contract explicitly allows stronger inference.

## 9.4 Trap count normalization

If a protocol uses:

```text
pests / trap / day
```

actual exposure days are required.

Do not compare:

```text
20 insects over 3 days
```

with:

```text
20 insects over 10 days
```

as equal abundance.

---

# 10. TRAP SIGNAL ≠ CROP INFESTATION

Pheromone traps often detect specific adult sex/stage or migration.

## 10.1 Example: black cutworm

Nebraska Extension states pheromone trapping is useful to detect migration/presence but **cannot itself be used for treatment recommendations**; it is an early warning to scout larvae.

UMN 2026 trapping guidance notes species-specific pheromone traps capture migrating **male moths** and help estimate arrival timing/size.

Therefore:

```text
adult moth trap signal
→ MIGRATION / FLIGHT PRESSURE

not:
→ damaging larvae observed in Field
```

## 10.2 Field-specificity

A regional trap network signal:

```text
REGIONAL_MIGRATION_PROXY
```

not:

```text
FIELD_OBSERVED
```

A trap on or adjacent to the field still needs spatial/protocol semantics.

## 10.3 Trap counts vs damage

High adult trap count can coexist with low/no crop damage.

Extension examples document adult moth capture without significant later crop damage.

Therefore memory stores both separately.

---

# 11. PEST PRESENCE ≠ CROP INJURY

This is one of the most important Pest differences.

## 11.1 Pest presence carrier

```text
PEST_OBSERVED
```

answers:

> organism/stage detected.

## 11.2 Injury carrier

```text
INJURY_OBSERVED
```

answers:

> crop tissue/plant damage detected.

## 11.3 Attribution axis

```text
INJURY_ATTRIBUTION:
  PEST_CONFIRMED
  PEST_PROBABLE
  MULTICAUSAL
  UNKNOWN_CAUSE
  NON_PEST_CAUSE
```

## 11.4 Injury does not invent identity

Example:

```text
leaf chewing 15%
pest not found
```

Expected:

```text
INJURY_OBSERVED
cause=UNKNOWN_CAUSE
```

not:

```text
armyworm observed
```

## 11.5 Pest observed does not imply injury

Example:

```text
adult beetles detected
no relevant feeding injury
```

Both facts coexist.

---

# 12. DAMAGE METRICS — METHOD-SPECIFIC

Possible pest-injury metrics:

```text
% plants injured
% leaf area defoliated
% stems cut
% ears damaged
% pods damaged
% plants lodged
root injury rating
tillers damaged
```

These are not interchangeable.

## 12.1 Damage scale identity

```yaml
injury_metric:
  metric_id:
  pest_scope:
  plant_part:
  crop_phase:
  unit:
  method_ref:
  source:
```

## 12.2 No hidden conversion

Forbidden:

```text
star 4
→ 40% plant injury
```

or:

```text
10 insects/plant
→ 10% damage
```

without a validated model.

---

# 13. ECONOMIC / ACTION THRESHOLD — LAYER 2 ONLY

Persistent MEM_B stores historical pest facts.

It does not store current “treat/not treat” as a stable field property.

## 13.1 External IPM semantics

UMN soybean aphid guidance defines:

```text
Economic Injury Level
→ break-even economic damage point

Economic Threshold / Action Threshold
→ earlier trigger for management action
```

and current threshold decisions depend on:

- pest abundance;
- infestation percentage;
- population trend;
- crop development;
- control lead time;
- other context.

Therefore threshold is **decision-context logic**.

## 13.2 Correct separation

Persistent:

```text
2024
soybean aphids
250 aphids/plant
90% plants infested
population increasing
crop phase R3
```

Layer 2:

```text
threshold rule@version
+ current crop/value/context
→ threshold state
```

## 13.3 Historical threshold result may be stored as provenance snapshot

If the 2024 decision system computed:

```text
THRESHOLD_EXCEEDED@RULE_V3
```

it may be preserved as an **historical decision artifact**, but it is not the canonical pest observation state.

Future rule changes do not rewrite raw pest counts.

## 13.4 Threshold method must match sampling method

A threshold defined as:

```text
aphids / plant
```

cannot be applied to:

```text
aphids / sweep
```

without validated conversion.

---

# 14. LIFE STAGE × THRESHOLD

Threshold applicability can depend on stage.

## 14.1 Examples from extension practice

- alfalfa weevil treatment assessment emphasizes larvae and tip injury;
- UC IPM Lygus thresholds differentiate nymph-focused management;
- black cutworm treatment is based on larval feeding/cutting, not moth-trap presence;
- western bean cutworm field treatment uses egg mass / larval plant incidence.

Therefore:

```text
correct pest ID
+
wrong life stage
→ threshold NOT APPLICABLE
```

## 14.2 Persistent memory

Stores:

```text
life_stage
```

not:

```text
stage-relevance penalty
```

---

# 15. NATURAL ENEMIES / BENEFICIALS — PARALLEL CONTEXT, NOT SUBTRACTION

## 15.1 Beneficial observation carrier

```yaml
beneficial_observation:
  beneficial_id:
  field_id:
  season_year:
  date:
  life_stage:
  sampling_method:
  count:
  sampling_unit:
  source_ref:
```

## 15.2 Why keep separate

Extension IPM thresholds for some pests explicitly consider predator abundance.

This means beneficials can affect **current management need**.

But:

```text
pest observed
+
many predators
```

does not mean:

```text
pest not observed
```

## 15.3 Forbidden arithmetic

No:

```text
pest count - ladybeetle count = net pest pressure
```

unless a validated pest-specific model explicitly defines such a relationship.

## 15.4 Shared mechanism

Layer 2 may create:

```text
BIOLOGICAL_CONTROL_BUFFER
```

or pest-specific management mechanism.

This modifies current action relevance, not historical pest presence.

---

# 16. HOST / CROP / PHASE SEMANTICS

## 16.1 Host relation

Same host-registry discipline as Disease.

Possible:

```text
MAJOR_HOST
CONFIRMED_HOST
ALTERNATE_HOST
EXPERIMENTAL_HOST
NON_HOST
UNKNOWN
```

## 16.2 Pest may use non-crop habitats

Some pests migrate from:

- weeds;
- grass margins;
- previous crop;
- cover crop;
- surrounding landscape.

Therefore absence of current crop host does not always make a field pest observation impossible.

A named pest biology mechanism must define denominator eligibility.

## 16.3 Phase relevance

Presence in one phase may be harmless or highly consequential in another.

Persistent memory stores phase.

Force comes later.

## 16.4 Host denominator default

For crop-infestation recurrence:

```text
known relevant host seasons
```

For migratory/trap pests:

denominator may need a different pest-specific definition.

Do not force one global denominator.

---

# 17. RESIDENT VS MIGRATORY PRESSURE

Pest biology can make “Field Memory” meaning very different.

## 17.1 Resident / locally persistent pest

Examples may include:

- soil pests;
- overwintering field-associated pests;
- pests linked to crop residue/field habitat.

Historical recurrence can be strongly field-specific.

## 17.2 Migratory pest

Examples:

- black cutworm moth migration;
- armyworm migration;
- some aphid flights.

Historical occurrence may reflect regional migration more than persistent field inoculum.

## 17.3 Memory facet

```text
pressure_origin_context:
  FIELD_RESIDENT_POSSIBLE
  LOCAL_LANDSCAPE
  REGIONAL_MIGRATION
  MIXED
  UNKNOWN
```

This is evidence context, not a permanent pest classification if biology is more complex.

## 17.4 No false persistence

Repeated migratory pest occurrence over several years does not automatically mean:

```text
field harbors persistent pest population
```

---

# 18. DIRECT OBSERVATION VS MODELLED / PROXY PRESSURE

## 18.1 Direct

```text
organism visually/physically counted on/in field crop/sample
```

## 18.2 Trap

```text
TRAP_CAPTURE
```

separate evidence class.

## 18.3 Regional proxy

Examples:

```text
regional pheromone network
nearby-field outbreak
regional migration alert
```

State:

```text
PROXY_PRESSURE
```

## 18.4 Modelled pressure

Possible inputs:

```text
degree-days
weather
migration timing
host phase
soil temperature
rotation
historical pest biology
```

State:

```text
MODELLED_PRESSURE
```

## 18.5 No promotion by model confidence

A high-confidence model remains modelled.

```text
HIGH confidence MODELLED
≠ OBSERVED
```

---

# 19. CURRENT WEATHER / PHENOLOGY MODEL — NOT PERSISTENT MEMORY

Current conditions may predict:

- egg hatch;
- larval stage;
- flight;
- population growth.

These belong Layer 2.

Historical model output may be snapshotted as historical evidence.

Current model does not alter past observation facts.

---

# 20. COVERAGE — METHOD-SPECIFIC RIGHT TO SAY “NOT OBSERVED”

Coverage must match target pest/stage/method.

## 20.1 Scouting carrier

```yaml
pest_scouting_event:
  scouting_event_id:
  field_id:
  crop_id:
  crop_phase:
  date:

  target_pest_ids: []
  detectable_stage_scope: []

  method:
  spatial_design:
  stops_count:
  plants_count:
  sweeps_count:
  trap_count:
  soil_samples_count:
  exposure_days:

  plant_parts:
  spatial_scope:

  observer:
  source_ref:
  coverage_quality:
  uncertainty:
```

## 20.2 Negative evidence

`NOT_OBSERVED_WITH_COVERAGE` requires:

1. correct pest identity/scope;
2. detectable life stage;
3. correct method;
4. valid sample effort;
5. relevant crop/phase;
6. adequate spatial coverage;
7. no method failure;
8. no positive event.

## 20.3 Wrong method = no negative evidence

Example:

```text
visual canopy scout
```

cannot establish absence of:

```text
wireworms in soil
```

## 20.4 Trap-negative is its own state

Use:

```text
NOT_DETECTED_BY_VALID_TRAP
```

not automatic whole-field `NOT_OBSERVED`.

---

# 21. RECURRENCE — KEEP OBSERVATION TYPE SEPARATE

## 21.1 Direct recurrence

```text
DIRECT_RECURRENT_OBSERVED
```

requires direct positive pest evidence in ≥2 distinct relevant seasons.

## 21.2 Trap recurrence

```text
TRAP_RECURRENT_DETECTION
```

is separate.

Repeated adult trap captures do not automatically equal repeated crop infestation.

## 21.3 Injury recurrence

```text
RECURRENT_INJURY_OBSERVED
```

can exist even if causal pest identity is uncertain.

Do not merge it into pest recurrence until attribution is valid.

## 21.4 Modelled recurrence

```text
MODELLED_PRESSURE_RECURRENT
```

is explicitly modelled.

## 21.5 Raw-label recurrence

If identity unresolved:

```text
RAW_LABEL_REPEATED
```

not canonical recurrence.

---

# 22. RECURRENCE DENOMINATORS

For pest P and a defined window:

## 22.1 Calendar detection share

```text
positive_calendar_years / calendar_years
```

## 22.2 Relevant-host detection share

```text
positive_relevant_host_years / known_relevant_host_years
```

## 22.3 Covered-host detection share

```text
positive_covered_host_years / covered_relevant_host_years
```

## 22.4 Trap-active detection share

For a trap-defined monitoring program:

```text
trap_periods_with_detection / valid_trap_periods
```

not `years`.

## 22.5 Coverage stays separate

```text
covered_host_years / relevant_host_years
```

or:

```text
valid_trap_days / planned_trap_days
```

No hidden adjustment.

---

# 23. ABUNDANCE SUMMARY — DO NOT MIX UNITS

Within same:

```text
canonical pest
life stage
sampling method
unit
protocol version
```

we may derive:

```text
season_peak_count
season_median_count
season_mean_count
```

if method defines that statistic.

Across incompatible methods:

```text
NO numeric aggregation
```

## 23.1 Example

Same season:

```text
5 aphids/plant
20 aphids/10 sweeps
```

Expected:

```text
two method-specific summaries
```

not average `12.5`.

---

# 24. SOURCE-NATIVE STAR

Current ГОСПОДАРСТВО-ПІЛОТ `star` remains:

```text
SOURCE_NATIVE_ORDINAL
```

## 24.1 Allowed

- positive if `star > 0`, subject to source semantics;
- zero event if `star = 0`;
- season peak source rating;
- positive-year count;
- recurrence descriptors;
- median positive source rating.

## 24.2 Forbidden

- `star = pest density`;
- `star = crop injury`;
- `star = threshold proximity`;
- sum stars across pest species;
- average stars across species;
- universal star→Force table.

---

# 25. FACETS / MACHINE STATES

## 25.1 Pest observation state

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
UNKNOWN
```

## 25.2 Parallel pressure state

```text
MODELLED_PRESSURE_PRESENT
PROXY_PRESSURE_PRESENT
REGIONAL_MIGRATION_SIGNAL
TRAP_DETECTION_PRESENT
```

These can coexist.

## 25.3 Identity state

```text
CANONICAL_ID_VERIFIED
CANONICAL_ID_MATCHED
GROUP_LEVEL_MATCH
IDENTITY_AMBIGUOUS
RAW_LABEL_ONLY
TYPE_MISMATCH
IDENTITY_CONFLICTED
```

## 25.4 Stage state

```text
STAGE_KNOWN
STAGE_MIXED
STAGE_MODELLED
STAGE_UNKNOWN
```

## 25.5 Count state

```text
ABUNDANCE_MEASURED
COUNT_PRESENT_METHOD_INCOMPLETE
SOURCE_ORDINAL_ONLY
ABUNDANCE_UNKNOWN
```

## 25.6 Injury state

```text
INJURY_OBSERVED_PEST_CONFIRMED
INJURY_OBSERVED_PEST_PROBABLE
INJURY_OBSERVED_CAUSE_UNKNOWN
NO_INJURY_OBSERVED_WITH_COVERAGE
INJURY_UNKNOWN
```

## 25.7 Trap state

```text
TRAP_DETECTION
TRAP_ZERO_VALID
TRAP_ZERO_INVALID
TRAP_OPERABILITY_UNKNOWN
TRAP_NOT_DEPLOYED
```

---

# 26. METHODS / PARAMETERS

Required Method Registry entries:

```text
PST-M01  pest observation identity
PST-M02  harmful-object canonical join
PST-M03  object-type validation
PST-M04  raw generic-name policy
PST-M05  life-stage vocabulary
PST-M06  stage provenance
PST-M07  scouting event
PST-M08  sampling-method identity
PST-M09  sampling-unit identity
PST-M10  sweep sampling
PST-M11  plant/stem/ear sampling
PST-M12  soil sampling
PST-M13  trap identity
PST-M14  lure identity / expiry
PST-M15  trap operability
PST-M16  trap exposure normalization
PST-M17  trap-negative evidence
PST-M18  injury observation
PST-M19  injury attribution
PST-M20  source-native star
PST-M21  recurrence by direct observation
PST-M22  trap recurrence
PST-M23  injury recurrence
PST-M24  host denominator
PST-M25  migratory-pressure context
PST-M26  modelled historical pressure
PST-M27  regional proxy pressure
PST-M28  beneficial observation
PST-M29  economic-threshold interface
PST-M30  local calibration
PST-M31  split/merge lineage
PST-M32  Data Gap routing
```

### Retired inherited runtime threshold

Do not use generic:

```text
meanStar >= 3
AND share >= 40% of all seasons
→ RECURRING_PRESSURE
```

as final pest memory logic.

---

# 27. ECONOMIC-THRESHOLD REGISTRY INTERFACE

Thresholds are real and useful, but live outside persistent MEM_B.

## 27.1 Threshold identity

```yaml
pest_action_threshold:
  threshold_id:
  pest_id:
  crop_id:
  crop_phase:
  life_stage:
  sampling_method:
  sampling_unit:
  condition_set:
  threshold_value:
  authority:
  region_scope:
  version:
```

## 27.2 Example of multi-condition threshold

UMN soybean aphid guidance uses multiple conditions:

```text
average aphids/plant
+ % plants infested
+ population increasing
```

This proves that:

```text
one pest count
```

can be insufficient for a decision.

## 27.3 Natural enemies may alter action rule

Some IPM systems explicitly incorporate predator abundance.

This reinforces:

```text
beneficials belong current mechanism
```

not subtraction from persistent pest count.

---

# 28. 7-LEVEL FORCE MAPPING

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

## 28.1 No force from memory state alone

Wrong:

```text
RECURRENT_OBSERVED pest
→ STRONG
```

Correct:

```text
pest memory
× crop/phase
× relevant life stage
× current abundance
× threshold rule
× weather/phenology
× beneficials
× candidate tolerance
→ Force
```

## 28.2 No positive safety force from no record

```text
NO_POSITIVE_RECORD
```

does not create SUPPORT.

## 28.3 Trap proxy ceiling

Trap/migration proxy alone can make scouting priority strong.

It does not usually justify a treatment `BLOCK/GATE`.

## 28.4 Modelled/proxy load-bearing

By Owner decision:

```text
MODELLED / PROXY
```

may become very strong contextual tension if validated.

But hard treatment gate requires separate evidence/rule.

---

# 29. SHARED LINEAGE / DOUBLE COUNTING

## 29.1 Adult trap + migration model

If the model directly consumes trap catches:

```text
TRAP_SIGNAL
+
MODEL_OUTPUT
```

are one lineage inside migration mechanism.

No double vote.

## 29.2 Direct larvae + crop injury

If larval presence explains measured cutting:

```text
larvae
+
injury
```

are evidence carriers for one damage mechanism.

Do not automatically count two separate pest penalties.

## 29.3 Host continuity + pest recurrence

Repeated host crops and repeated pest observation can support one pest-persistence mechanism.

## 29.4 Beneficials

Beneficials create a separate biological-control mechanism only where evidence supports it.

They do not cancel the pest fact.

## 29.5 MEM_C Protection Legacy

Repeated insecticide exposure/resistance suspicion is a different mechanism from pest abundance.

Can coexist, no collapse.

---

# 30. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

## 30.1 `PEST_CURRENT_ABUNDANCE_PRESSURE`

Inputs:

```text
current direct abundance
+ correct stage
+ crop phase
+ threshold
+ population trend where required
```

Primary treatment-relevance mechanism.

## 30.2 `PEST_HISTORICAL_RECURRENCE_CONTEXT`

Inputs:

```text
MEM_B direct recurrence
+ recency
+ pest biology
+ host continuity
+ current crop
```

Raises relevance/scouting priority where causal.

## 30.3 `PEST_MIGRATION_ALERT`

Inputs:

```text
regional/trap signal
+ degree-day/stage model
+ host crop
+ current phase
```

Output:

```text
scouting timing / pressure possibility
```

not pest-observed state.

## 30.4 `PEST_INJURY_PRESSURE`

Inputs:

```text
measured crop injury
+ confirmed/probable pest attribution
+ crop phase
+ recovery potential
```

## 30.5 `BIOLOGICAL_CONTROL_BUFFER`

Inputs:

```text
pest abundance
+ beneficial abundance
+ validated pest-specific relation
```

Can modify current action.

No global predator score.

## 30.6 `SOIL_PEST_ESTABLISHMENT_PRESSURE`

For relevant soil pests:

```text
soil-stage memory
+ crop
+ soil/temperature/moisture
+ current sampling
```

Separate from foliar pest mechanisms.

---

# 31. LOCAL CALIBRATION

Pest memory is strongly farm-calibratable.

## 31.1 What can be calibrated

- raw star vs actual count/density;
- sweep count vs plant count;
- trap catch vs field infestation;
- regional migration signal vs field detection;
- life-stage model accuracy;
- field-specific recurrence;
- beneficial/pest interaction;
- injury vs abundance;
- threshold performance.

## 31.2 What cannot be calibrated by hindsight alone

```text
pest observed
+
yield low
```

does not prove pest caused yield loss.

Need:

- stage;
- abundance;
- timing;
- injury;
- controls;
- weather;
- comparator.

## 31.3 Trap calibration

Same trap/lure/protocol across years is needed for meaningful trend comparison.

Changing:

- trap type;
- lure;
- height;
- placement;
- exposure;

requires method/version break.

---

# 32. RECALCULATION TRIGGERS

Persistent MEM_B_PEST recalculates on:

- new direct pest observation;
- life-stage correction;
- count/unit correction;
- sampling method correction;
- trap event;
- trap-operability correction;
- injury event;
- injury-attribution update;
- harmful-object identity repair;
- type mismatch correction;
- host mapping update;
- historical proxy/model update;
- beneficial observation if persisted;
- field split/merge;
- source adjudication;
- accepted local calibration.

Does NOT recalc persistent memory from:

- today’s commodity price;
- current insecticide cost;
- current spray capacity;
- current economic threshold version alone;
- today’s forecast.

Those alter decision interpretation.

---

# 33. DATA GAPS / DATA OWNERS

## 33.1 `DG-PST-01 · CANONICAL OBJECT JOIN`

Current ГОСПОДАРСТВО-ПІЛОТ pest rows:

```text
objectId = null
```

Need Data Foundation join.

## 33.2 `DG-PST-02 · TYPE MISMATCH`

Current `Вовчок` is classified PEST in Biological Memory but canonical Foundation identifies sunflower broomrape as WEED.

This is a **P0 semantic routing defect**.

## 33.3 `DG-PST-03 · GENERIC APHID IDENTITY`

Raw:

```text
Попелиці
```

on 20/21 fields.

Need crop/context-aware group/species resolution.

## 33.4 `DG-PST-04 · GENERIC THRIPS IDENTITY`

Raw:

```text
Трипс
```

on 19/21 fields.

Need crop/stage/context resolution.

## 33.5 `DG-PST-05 · LIFE STAGE`

Current source does not record:

```text
egg / larva / nymph / adult
```

## 33.6 `DG-PST-06 · SAMPLING METHOD`

Current source does not record:

- sweep;
- plant count;
- ear count;
- trap;
- visual estimate.

## 33.7 `DG-PST-07 · SAMPLING UNIT`

Current source-native stars cannot be compared to external thresholds.

## 33.8 `DG-PST-08 · STAR SCALE`

Need source semantics of 0–5.

## 33.9 `DG-PST-09 · ZERO SEMANTICS`

Nine current pest summary rows are `NO_POSITIVE_RECORDS`.

They cannot become true negatives until zero/coverage semantics are established.

## 33.10 `DG-PST-10 · SCOUTING COVERAGE`

Need representative field method/effort.

## 33.11 `DG-PST-11 · TRAP REGISTRY`

If trap data are acquired, need:

- trap;
- lure;
- deployment;
- operability;
- exposure;
- count unit.

## 33.12 `DG-PST-12 · INJURY CARRIER`

Current source has stars but no explicit pest-injury metric.

## 33.13 `DG-PST-13 · HOST/PHASE REGISTRY`

Need pest × crop × damaging/relevant phase relationships.

## 33.14 Data Owners

### Direct scouting/observations

```text
Field History / Scouting / Operations evidence
```

### Harmful-object identity/type

```text
Data Foundation
```

### Host relation

```text
Data Foundation + Protection/Pest research
```

### Trap/migration model

```text
Weather / Pest Monitoring evidence
```

### Thresholds

```text
Pest Method/Parameter Registry
Owner approval
```

---

# 34. GOLDEN CASES

## GC-PST01 · one adult observed

```text
canonical pest
adult
visual
```

Expected:

```text
OBSERVED
stage=ADULT
```

No density unless counted.

---

## GC-PST02 · adult vs larva

Same pest species:

```text
adult trap capture
larvae on crop
```

Expected:

two stage-specific event types.

No merging.

---

## GC-PST03 · generic `Трипс` on wheat

Foundation has multiple thrips identities.

Expected:

```text
crop-aware mapping candidate
identity may remain GROUP_LEVEL/AMBIGUOUS
```

No automatic Western flower thrips.

---

## GC-PST04 · generic `Попелиці`

Expected:

```text
GROUP_LEVEL / AMBIGUOUS
```

unless context resolves.

---

## GC-PST05 · `Вовчок` in PEST source column

Canonical type = WEED.

Expected:

```text
TYPE_MISMATCH
do not emit as canonical MEM_B_PEST
raw event retained
Data Gap / reroute
```

---

## GC-PST06 · count per plant

```text
250 aphids/plant
```

Stored with:

```text
sampling_unit=PER_PLANT
```

No action verdict in MEM_B.

---

## GC-PST07 · sweep count

```text
25 insects / 20 sweeps
```

Expected method-specific measurement.

No conversion to per-plant.

---

## GC-PST08 · two sampling methods same season

```text
5 aphids/plant
12 aphids/10 sweeps
```

Expected:

two parallel method summaries.

No average.

---

## GC-PST09 · star only

```text
star=4
```

Expected:

```text
SOURCE_NATIVE_ORDINAL
```

No count/density.

---

## GC-PST10 · life stage unknown

Count known, stage absent.

Expected:

```text
STAGE_UNKNOWN
```

Threshold requiring larvae/nymphs = not applicable.

---

## GC-PST11 · trap positive

Adult moth pheromone trap capture.

Expected:

```text
TRAP_DETECTION
```

not larvae observed.

---

## GC-PST12 · valid trap zero

All trap-operability requirements met.

Expected:

```text
NOT_DETECTED_BY_VALID_TRAP
```

not global pest absence.

---

## GC-PST13 · expired lure zero

Expected:

```text
TRAP_ZERO_INVALID
```

No negative evidence.

---

## GC-PST14 · damaged trap zero

Same.

---

## GC-PST15 · no wind/cold flight conditions

Pest-specific trap method says zero capture can occur despite moth presence.

Expected:

negative inference limited/unknown.

---

## GC-PST16 · regional migration alert

Expected:

```text
PROXY_PRESSURE
```

not Field observed.

---

## GC-PST17 · regional trap network high + field zero

Expected:

```text
regional proxy high
field direct evidence unknown/negative only if valid scouting
```

No forced merge.

---

## GC-PST18 · adult migration + no larvae

Expected:

scouting priority can rise.

No treatment fact.

---

## GC-PST19 · injury observed, pest unknown

```text
20% plants cut
```

Expected:

```text
INJURY_OBSERVED
cause=UNKNOWN
```

No cutworm identity invented.

---

## GC-PST20 · pest observed, no injury

Both facts coexist.

No assumption injury exists.

---

## GC-PST21 · confirmed pest + injury

Can feed one pest-damage mechanism.

No double vote.

---

## GC-PST22 · beneficials high

Pest presence remains unchanged.

Layer-2 management force may be buffered.

---

## GC-PST23 · threshold exceeded historically

Raw count and historical threshold verdict preserved separately.

MEM_B does not become “always dangerous”.

---

## GC-PST24 · threshold method mismatch

Threshold:

```text
aphids/plant
```

Observation:

```text
aphids/sweep
```

Expected:

```text
THRESHOLD_NOT_APPLICABLE
```

unless conversion validated.

---

## GC-PST25 · crop phase mismatch

Pest observed outside damaging phase.

Persistent observation remains.

Current force may be inactive.

---

## GC-PST26 · same pest, different stage threshold

Adult count cannot satisfy larval threshold.

---

## GC-PST27 · no row, no scouting

Expected:

```text
NO_POSITIVE_RECORD
coverage UNKNOWN
```

---

## GC-PST28 · valid targeted scouting, zero

Expected:

```text
NOT_OBSERVED_WITH_COVERAGE
```

for that stage/method/scope.

---

## GC-PST29 · canopy scout for wireworms

Expected:

no valid negative wireworm evidence.

Wrong method.

---

## GC-PST30 · soil bait sample for wireworms

Method-specific zero may support negative evidence if coverage contract passes.

---

## GC-PST31 · repeated adult trap catches only

Expected:

```text
TRAP_RECURRENT_DETECTION
```

not direct crop-infestation recurrence.

---

## GC-PST32 · repeated direct larvae in host seasons

Expected:

```text
RECURRENT_OBSERVED
```

for canonical pest/stage scope.

---

## GC-PST33 · raw label repeated, identity unresolved

Expected:

```text
RAW_LABEL_REPEATED
```

not canonical recurrence.

---

## GC-PST34 · non-host crop

Host denominator policy excludes unless pest biology says otherwise.

---

## GC-PST35 · migratory pest on non-host trap

Trap signal can still exist.

Host infestation denominator remains separate.

---

## GC-PST36 · high modelled pressure, no observation

Expected:

```text
MODELLED_PRESSURE_PRESENT
OBSERVED=unknown/no
```

---

## GC-PST37 · observed + modelled pressure

Same mechanism may use both.

No double vote.

---

## GC-PST38 · MEM_A host continuity + pest recurrence

One persistence mechanism if causal lineage overlaps.

---

## GC-PST39 · current weather changes

Persistent memory unchanged.

Current developmental/migration force changes.

---

## GC-PST40 · field split

Point/zone pest observations assigned only where geometry supports lineage.

---

## GC-PST41 · whole-field historical observation on split

Inherited with spatial uncertainty, not duplicated as two new measured observations.

---

## GC-PST42 · field merge

Two parent histories retained spatially.

No average pest score.

---

## GC-PST43 · identity corrected PEST→WEED

Expected:

```text
RECALCULATE
CANDIDATE
old raw evidence preserved
```

---

## GC-PST44 · no hidden pest score

Acceptance rejects:

```text
aphids stars
+ thrips stars
+ cutworm stars
→ PEST SCORE
```

---

## GC-PST45 · no cross-pest compensation

Low aphid pressure does not “compensate” high cutworm pressure.

Different mechanisms/tasks.

---

## GC-PST46 · current action threshold

A threshold can create:

```text
STRONG / VERY_STRONG current treatment tension
```

but this output belongs Layer 2, not persistent MEM_B.

---

# 35. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 35.1 Current live runtime

`MEM_B_DISEASE`, `MEM_B_PEST` and `MEM_B_WEED` all use the same generic `bio()` function.

It:

```text
groups by raw name
keeps first same-name row per season
counts seasons with raw name
calculates mean star
calculates share over ALL seasons
filters meanStar >=3 AND share >=40%
emits RECURRING_PRESSURE
direction = CONSTRAINS
```

## 35.2 Pest-specific defects inherited from generic `bio()`

### D1 — raw name is treated as object identity

Unsafe for:

```text
Попелиці
Трипс
Совка
```

### D2 — no canonical object-type validation

Allows:

```text
Вовчок → PEST
```

despite Foundation canonical type WEED.

### D3 — first duplicate wins

Generic event-loss defect from Signal 11 applies structurally to pests too.

### D4 — no life stage

### D5 — no sampling method

### D6 — no sampling unit

### D7 — star behaves as severity-like scalar

### D8 — all-season denominator

### D9 — no host/phase denominator

### D10 — no scouting coverage

### D11 — no trap semantics

### D12 — no injury distinction

### D13 — no migration/resident distinction

### D14 — no natural-enemy context

### D15 — threshold interface absent

### D16 — only threshold-crossing objects survive top-level output

Non-recurrent pest observations can disappear from Field Factor memory.

### D17 — persistent state directly `CONSTRAINS`

Context should activate force later.

---

# 36. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 36.1 Current Biological_Memory pest inventory

Current workbook contains:

```text
182 field × raw-pest summary rows
21 fields
14 distinct raw pest labels
```

Current row-state distribution:

```text
SINGLE_RECORDED             106
INTERMITTENT_RECORDED        60
NO_POSITIVE_RECORDS           9
RECURRENT_RECORDED_HIGH       6
RECURRENT_RECORDED            1
```

## 36.2 Current field-level old summary

Using current strongest raw-pest state:

```text
6 / 21 fields → RECURRENT_RECORDED_HIGH
15 / 21       → INTERMITTENT_RECORDED
```

All 21 have some positive pest record in the current synthetic/workbook surface.

This does **not** prove all 21 had adequate scouting coverage.

## 36.3 Current recurrent-high raw labels

Current `RECURRENT_RECORDED_HIGH` rows:

```text
cf01 → Попелиці · 6 positive years · median 4
cf07 → Попелиці · 5 positive years · median 4
cf08 → Попелиці · 6 positive years · median 4
cf09 → Трипс    · 4 positive years · median 3.5
cf12 → Попелиці · 4 positive years · median 4.5
cf13 → Попелиці · 5 positive years · median 4
```

Additional:

```text
cf15 → Попелиці · 4 positive years · median 2.5
       state RECURRENT_RECORDED
```

### Critical identity limitation

Because:

```text
Попелиці
Трипс
```

are generic/ambiguous raw labels,

these are **not yet canonical pest recurrence facts**.

Interim v0.2:

```text
RAW_LABEL_REPEATED
IDENTITY_JOIN_REQUIRED
```

unless crop-aware mapping resolves identity.

## 36.4 Generic label prevalence

Current raw-label coverage:

```text
Попелиці → 20 fields
Трипс    → 19 fields
```

This makes canonical identity one of the largest MEM_B_PEST data-quality tasks.

## 36.5 Current cross-type defect

`Вовчок` appears as PEST summary on:

```text
14 fields
```

Current state distribution among those rows:

```text
11 SINGLE_RECORDED
2  INTERMITTENT_RECORDED
1  NO_POSITIVE_RECORDS
```

Canonical Foundation:

```text
Orobanche cumana
→ WEED
```

Therefore current v0.1 Pest surface contains **known category contamination**.

v0.2 must quarantine/reroute this before pest recurrence.

## 36.6 Current zero rows

Nine PEST rows are:

```text
NO_POSITIVE_RECORDS
```

They remain:

```text
NO_POSITIVE_RECORD
```

not:

```text
NOT_OBSERVED_WITH_COVERAGE
```

because current source has no method/coverage contract.

## 36.7 Expected v0.2

All 21 fields emit `MEM_B_PEST`.

But output changes from one raw-name pressure verdict to:

```text
raw event inventory
canonical/type identity state
life-stage state
sampling-method state
abundance state
injury state
trap/proxy state
recurrence state
coverage
recency
Data Gaps
```

No generic:

```text
RECURRING_PRESSURE → CONSTRAINS
```

at persistent layer.

---

# 37. SOURCE / AUTHORITY NOTES

## `SRC-DF-HARMFUL-OBJECT-140`

Live Data Foundation migration:

```text
supabase/migrations/140_p0_harmful_object_canonical_identity.sql
```

Use:

- stable harmful-object identity;
- aliases;
- canonical object type;
- EPPO/external IDs;
- homonym warnings;
- type-mismatch detection.

Project-critical example:

```text
Вовчок соняшниковий / Orobanche cumana → WEED
```

not PEST.

## `SRC-UMN-SOYBEAN-APHID`

University of Minnesota Extension:
**Fact-based soybean aphid insecticide recommendations**

https://extension.umn.edu/agriculture/crop-production/soybean/fact-based-soybean-aphid-insecticide-recommendations

Use:

- economic injury level vs economic/action threshold;
- threshold as management trigger;
- multi-condition threshold:
  - aphids/plant;
  - % plants infested;
  - population increasing;
- treatment decision is current context, not persistent pest memory.

## `SRC-UMN-ALFALFA-INSECTS`

University of Minnesota Extension:
**Alfalfa insects: What to look for and how to scout**

https://extension.umn.edu/agriculture/crop-production/forages/alfalfa-insects-what-to-look-for-and-how-to-scout

Use:

- correct identification;
- efficient sampling;
- population estimates compared with economic thresholds;
- life-stage relevance;
- sweep-net presence vs more precise threshold sampling.

## `SRC-UCIPM-SWEEP`

UC Statewide IPM:
**Sampling With a Sweep Net**

https://ipm.ucanr.edu/agriculture/alfalfa/sampling-with-a-sweep-net/

Use:

- sampling must cover multiple representative field areas;
- methods differ by pest;
- sweep counts are method-specific.

## `SRC-USU-PHEROMONE-ZERO`

Utah State University Extension:
**Peach Twig Borer** / pheromone trap interpretation

https://extension.usu.edu/planthealth/research/peach-twig-borer

Use:

- zero trap catch does not necessarily mean pest absent;
- weather/flight conditions matter;
- lure/liner maintenance;
- same trap/lure across years improves comparability.

Also:

https://extension.usu.edu/planthealth/research/codling-moth-in-Utah-Orchards

Use:

- old/ineffective lure can produce zero catch.

These are trap-method examples, not direct Ukraine threshold authority.

## `SRC-UNL-MIGRATION-TRAP`

Nebraska CropWatch:
**Cutworm Pheromone Trapping Network Update**

https://cropwatch.unl.edu/2020/pheromone-trapping-network-starting-show-low-levels-cutworm-moths/

Use:

- pheromone trapping provides early warning;
- trapping alone does not justify treatment;
- larvae must be scouted;
- trap flight signal can drive degree-day timing.

## `SRC-UMN-MIGRATION-2026`

University of Minnesota Extension:
**2026 UMN Cooperative Black Cutworm and True Armyworm Trapping Network**

https://blog-crop-news.extension.umn.edu/2026/04/2026-umn-cooperative-black-cutworm-and.html

Use:

- traps capture male moths;
- trap data estimate migration timing/relative size;
- migration signal is not direct field infestation.

## `SRC-UCIPM-LYGUS-STAGE`

UC Statewide IPM:
Lygus guidance.

Use:

- treatment thresholds depend on monitoring method;
- life stage matters;
- nymph/adult treatment relevance differs.

## `SRC-UMN-BENEFICIALS`

University of Minnesota / UC IPM aphid guidance.

Use:

- natural enemies can alter management need;
- beneficials remain parallel current context, not subtraction from historical pest observation.

---

# 38. ACCEPTANCE VERDICT

`MEM_B_PEST` final v1 is accepted as a **pest-evidence memory contract** provided implementation respects all of the following:

1. Signal 11 epistemic spine is reused.
2. No local competing harmful-object catalog is created.
3. Canonical object type is validated before routing.
4. Source category is not authoritative.
5. `Вовчок` PEST contamination is detected/rerouted.
6. Raw generic names are not silently promoted to species.
7. `Попелиці` remains group/ambiguous unless context resolves.
8. `Трипс` remains group/ambiguous unless context resolves.
9. Life stage is first-class.
10. Unknown stage stays unknown.
11. Modelled stage remains modelled.
12. Sampling method is part of the measurement.
13. Sampling unit is part of the measurement.
14. Counts with different denominators are not averaged.
15. Sweep counts are not automatically converted to plant density.
16. Trap counts remain trap counts.
17. Trap exposure duration is preserved.
18. Trap operability is first-class.
19. Valid zero trap catch is not automatic pest absence.
20. Invalid/expired lure zero gives no negative evidence.
21. Adult trap capture does not prove damaging larvae in crop.
22. Regional trap/migration signal is PROXY, not FIELD OBSERVED.
23. Pest presence and crop injury are separate.
24. Injury without pest identity does not invent a pest.
25. Pest presence does not invent crop injury.
26. Damage metrics remain method-specific.
27. Source-native star is ordinal only.
28. Star does not become count/density/injury.
29. No row does not mean pest absent.
30. `NOT_OBSERVED_WITH_COVERAGE` requires pest/stage/method-specific coverage.
31. Wrong sampling method cannot create negative evidence.
32. Direct recurrence and trap recurrence are distinct.
33. Raw-label recurrence is not canonical pest recurrence.
34. Calendar, host, covered-host and trap denominators remain separate.
35. Migratory and resident pressure contexts remain distinguishable.
36. Historical modelled/proxy pressure is legal and explicit.
37. Current degree-day/migration model remains Layer 2 unless stored as historical snapshot.
38. Economic/action threshold is Layer 2.
39. Threshold method/unit must match observation method/unit.
40. Historical threshold verdict does not replace raw counts.
41. Natural enemies do not erase pest observation.
42. Beneficials can modify a current mechanism only through a validated pest-specific relationship.
43. No generic pest score.
44. No star sum/average across pest species.
45. No cross-pest compensation.
46. Same causal event does not double-vote through trap/model/injury carriers.
47. Proxy/modelled evidence may be load-bearing but does not hard-BLOCK by default.
48. Persistent MEM_B does not directly emit `CONSTRAINS`.
49. All 21 ГОСПОДАРСТВО-ПІЛОТ fields emit the signal, regardless of old recurrence threshold.
50. ГОСПОДАРСТВО-ПІЛОТ v0.2 must explicitly expose identity/type/stage/method/coverage Data Gaps.

---

# 39. NEXT SIGNAL

Після Owner review:

# `SIGNAL 13 · MEM_B_WEED`

Signal 13 reuses the same epistemic spine but **cannot be a Pest copy**.

Weed-specific differences to close:

```text
weed plant vs seedbank
density vs cover
seedling vs mature/reproductive stage
patch vs field distribution
crop volunteer vs true weed
herbicide-resistant volunteer
species identity / genus group
emergence cohorts
persistent seedbank vs current flush
NO_POSITIVE_RECORD vs real weed survey
crop phase + weed growth stage
weed pressure vs herbicide efficacy
resistance evidence ≠ repeated MoA exposure (MEM_C)
broomrape correctly routed as WEED
```

Special acceptance focus:

- seedbank cannot be inferred from one above-ground observation;
- zero emerged plants ≠ zero seedbank;
- density methods/units remain explicit;
- crop volunteers have crop identity + weed role;
- resistance suspicion belongs in evidence/Protection interface, not hidden in weed abundance;
- no universal weed score.
