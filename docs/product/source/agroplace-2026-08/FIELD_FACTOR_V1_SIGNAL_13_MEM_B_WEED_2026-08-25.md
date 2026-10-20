<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: ba2feacfb3361f5a09dfa420d6577d3063271399aa61b83ea6624fa05bc349ba. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 13 · `MEM_B_WEED`
## Weed-memory evidence contract: canonical weed identity, agronomic role, emergence, density/cover/frequency, seedbank, perennial propagules, spatial persistence, post-treatment survival, resistance boundary and contextual activation

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** тринадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_B / MEM_B_WEED`  
**Role:** фінальний specialization of the shared `MEM_B` epistemic spine; після цього Disease/Pest/Weed memory architecture вважається концептуально закритою  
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
FIELD_FACTOR_V1_SIGNAL_12_MEM_B_PEST_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_B_WEED` у Field Factor v1 — **це пам’ять доказів про weed populations і їх просторово-часові прояви**, а не один “weed pressure score”, не herbicide-efficacy verdict і не resistance verdict.

Канонічне питання:

> **Які canonical weed objects реально спостерігались на полі, у які роки, культури й фази, у якій щільності/покритті/frequency та spatial pattern; які emergence/seed-return/persistence patterns реально повторювались; де є тільки above-ground population, де окреме evidence про seedbank чи perennial propagules, а де лише modelled/proxy pressure — без змішування weed abundance з herbicide history, treatment efficacy або resistance selection pressure?**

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

але Weed має власні паралельні axes:

```text
CANONICAL IDENTITY
AGRONOMIC ROLE
ABOVE-GROUND POPULATION
GROWTH STAGE
EMERGENCE COHORT
DENSITY
COVER
FREQUENCY
PATCH AREA / SPATIAL PATTERN
SEED PRODUCTION / SEED RETURN
SEEDBANK MEASUREMENT
SEEDBANK PROXY
PERENNIAL PROPAGULE EVIDENCE
PERSISTENCE MODE
POST-TREATMENT SURVIVAL
RESISTANCE EVIDENCE STATUS
COVERAGE
RECURRENCE
PROVENANCE / UNCERTAINTY
```

### Абсолютна межа

```text
WEED PLANTS OBSERVED
≠ SEEDBANK MEASURED

0 EMERGED WEEDS
≠ ZERO SEEDBANK

WEED DENSITY
≠ WEED COVER
≠ WEED FREQUENCY
≠ PATCH AREA

POST-TREATMENT SURVIVAL
≠ HERBICIDE FAILURE PROVEN
≠ RESISTANCE SUSPECTED
≠ RESISTANCE CONFIRMED

REPEATED MOA EXPOSURE
≠ RESISTANCE

VOLUNTEER SUNFLOWER
≠ ORDINARY WILD SUNFLOWER ROLE

RAW LABEL
≠ CANONICAL SPECIES

NO RECORD
≠ WEED-FREE FIELD
```

---

# 1. SHARED MEM_B EPISTEMIC SPINE — INHERITED FROM SIGNALS 11–12

Signal 13 does **not** create a third biological-memory dialect.

Inherited unchanged:

1. raw name is not canonical identity;
2. every raw observation event survives;
3. same-season duplicates are not first-record deduplicated;
4. no row ≠ absence;
5. zero needs source semantics;
6. `NO_POSITIVE_RECORD` ≠ `NOT_OBSERVED_WITH_COVERAGE`;
7. true negative evidence requires method-relevant coverage;
8. recurrence is distinct from intensity/severity;
9. calendar / relevant-context / covered denominators stay separate;
10. modelled/proxy evidence remains labelled as such;
11. current weather/context does not rewrite persistent memory;
12. spatial scope is first-class;
13. identity, coverage, recency, method and uncertainty remain separate axes;
14. observed + modelled/proxy evidence do not automatically double-vote;
15. no aggregate biological score;
16. persistent memory does not directly output `CONSTRAINS`;
17. `UNKNOWN ≠ SAFE`;
18. split/merge preserves evidence lineage.

### Weed specialization

Weed adds the dimensions that Disease/Pest do not:

```text
seedbank vs emerged plants
weed role vs biological identity
volunteer crops
parasitic weeds
growth stage
emergence cohorts
density / cover / frequency / patch geometry
annual seed persistence vs vegetative perennial persistence
seed return
post-treatment survival
resistance boundary with MEM_C
```

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `MEM_B_WEED`

- above-ground weed observation events;
- canonical weed/harmful-object identity;
- agronomic weed role;
- crop/weed identity cross-link for volunteers;
- parasitic-weed role;
- growth stage;
- observation date;
- emergence cohorts where evidence supports them;
- plants/m² or other density;
- % cover;
- frequency / occupied quadrats;
- patch geometry / patch area;
- weed distribution pattern;
- seed production / seed-set observations;
- seedbank measurements;
- seedbank proxies;
- perennial propagule observations/proxies;
- persistence-mode reference;
- scouting coverage;
- positive / negative-with-coverage / unknown semantics;
- recurrence descriptors;
- post-treatment survival event facts;
- historical modelled/proxy weed pressure;
- provenance / uncertainty.

## 2.2 Що НЕ належить `MEM_B_WEED`

- herbicide recommendation;
- herbicide product choice;
- active-ingredient ranking;
- current treatment threshold;
- application rate;
- crop-value economics;
- current herbicide efficacy verdict;
- confirmed herbicide resistance based only on survival;
- repeated MoA exposure;
- carryover;
- protection-response causal attribution;
- weed-control score;
- “field is clean” score.

## 2.3 Boundary with `MEM_A`

`MEM_A` owns:

```text
crop sequence
predecessor
return intervals
host/crop continuity
```

A crop history can explain volunteer probability, but it does not itself prove volunteer weeds.

## 2.4 Boundary with `MEM_C`

Owner has already fixed `MEM_C` as separate mechanics for:

```text
repeated MoA exposure
carryover
resistance suspicion
```

Therefore:

```text
MEM_B = what weed population was observed
MEM_C = what protection-selection / resistance legacy exists
```

They may feed one downstream resistance mechanism, but do not duplicate each other.

## 2.5 Boundary with `MEM_E`

Post-treatment survival can be an observation in `MEM_B`.

The conclusion:

```text
management failed
```

is causal-response attribution and belongs `MEM_E` or a downstream Protection-response mechanism.

---

# 3. CANONICAL IDENTITY — REUSE DATA FOUNDATION

Data Foundation already materializes `core.harmful_object`.

Field Factor must reuse that identity spine.

## 3.1 Current Foundation assets relevant to Weed

Examples in live canonical harmful-object migration include:

```text
Лобода біла
Chenopodium album
WEED
EPPO CHEAL

Амброзія полинолиста
Ambrosia artemisiifolia
WEED
EPPO AMBEL

Підмаренник чіпкий
Galium aparine
WEED
EPPO GALAP

Щириця звичайна
Amaranthus retroflexus
WEED
EPPO AMARE

Метлиця звичайна
Apera spica-venti
WEED
EPPO APESV

Будяк польовий
Cirsium arvense
WEED
EPPO CIRAR

Соняшник звичайний
Helianthus annuus
WEED
EPPO HELAN

Ріпак озимий
Brassica napus
WEED
```

The presence of crop species such as `Helianthus annuus` and `Brassica napus` inside the harmful-object WEED catalog proves that **agronomic role and crop identity must be explicitly linked**, not guessed from a name.

## 3.2 Current ГОСПОДАРСТВО-ПІЛОТ raw labels are not always exact canonical names

Current raw labels include:

```text
Лобода
Осот рожевий
Підмаренник
Амброзія
Щириця
Злакові бур'яни
Метлюг
Ромашка
```

Examples of lexical mismatch:

```text
raw: Осот рожевий
canonical candidate: Будяк польовий / Cirsium arvense

raw: Метлюг
canonical candidate: Метлиця звичайна / Apera spica-venti

raw: Підмаренник
canonical candidate: Підмаренник чіпкий / Galium aparine
```

These should be handled by:

```text
alias / governed mapping
```

not string equality.

## 3.3 Group-level identity is legal

Raw:

```text
Злакові бур'яни
```

may legitimately remain:

```text
GROUP_LEVEL_MATCH
```

if the source cannot support species-level precision.

Do not invent a dominant grass species.

## 3.4 Generic `Ромашка`

A raw generic name may represent more than one species/common-name tradition.

Unless the source or accepted alias resolves it:

```text
AMBIGUOUS / GROUP_LEVEL
```

not forced `Matricaria chamomilla`.

## 3.5 Identity carrier

```yaml
weed_identity:
  raw_name:
  raw_category:
  source_object_id:

  canonical_harmful_object_id:
  canonical_object_type: WEED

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

# 4. BIOLOGICAL IDENTITY ≠ AGRONOMIC WEED ROLE

The same plant species can be:

- crop;
- volunteer crop acting as weed;
- escaped cultivated plant;
- parasitic weed;
- true wild weed.

## 4.1 Minimum role vocabulary

```text
TRUE_WEED
VOLUNTEER_CROP
PARASITIC_WEED
ESCAPED_CULTIVATED_PLANT
COVER_CROP_ESCAPE
UNKNOWN_ROLE
```

## 4.2 Why role matters

Example:

```text
Helianthus annuus
```

can appear as:

```text
planned sunflower crop
```

or:

```text
volunteer sunflower in wheat
```

Biological taxon is the same.

Agronomic role is different.

## 4.3 Cross-identity bridge

Recommended:

```yaml
weed_role:
  harmful_object_id:
  biological_taxon_ref:
  source_crop_id:
  agronomic_role:
  source_generation_or_trait_ref:
  role_provenance:
```

This does **not** require a universal taxonomy rewrite in v1.

It requires a stable cross-reference.

## 4.4 Volunteer trait identity

Volunteer crop may inherit a trait that changes control options:

```text
HT sunflower
Clearfield/IMI history
Express/ALS-tolerant history
glyphosate-tolerant crop
```

But:

```text
trait known from previous crop
```

must be sourced.

Do not infer resistance/tolerance from the weed’s survival alone.

---

# 5. PARASITIC WEEDS — BROOMRAPE AS ACCEPTANCE CASE

Data Foundation canonical identity:

```text
Orobanche cumana
Sunflower broomrape
EPPO ORAKM
object_type = WEED
```

EPPO confirms `Orobanche cumana` as a distinct parasitic plant taxon.

## 5.1 Role

```text
PARASITIC_WEED
```

not PEST.

This permanently resolves the routing error identified in Signal 12.

## 5.2 Observation types

Possible:

```text
emerged shoots
attachments per sunflower plant
% sunflower plants parasitized
patch area
field incidence
race/pathotype diagnostic if available
```

## 5.3 Host denominator

Unlike many ordinary weeds, broomrape interpretation can legitimately use:

```text
sunflower-host years
```

because host presence is biologically load-bearing.

## 5.4 Seedbank caveat

```text
10 emerged broomrape shoots
```

proves emerged parasitic plants.

It does not directly measure:

```text
broomrape seedbank
```

Seedbank remains:

```text
MEASURED
PROXY
UNKNOWN
```

depending on method.

---

# 6. WEED OBSERVATION EVENT MODEL

Current two-slot season arrays are not sufficient.

Final v1 uses event identity.

```yaml
weed_observation:
  observation_id:
  field_id:
  season_year:

  crop_id:
  crop_phase:

  raw_weed_name:
  canonical_harmful_object_id:
  identity_status:
  agronomic_role:

  observation_date:
  weed_growth_stage:
  stage_origin:

  observation_kind:
    PLANT_PRESENCE
    DENSITY_COUNT
    COVER_ESTIMATE
    FREQUENCY_SAMPLE
    PATCH_MAPPING
    SEEDLING_FLUSH
    SEED_PRODUCTION_OBSERVED
    SEED_RETURN_OBSERVED
    BELOW_GROUND_PROPAGULE_OBSERVED
    SEEDBANK_SOIL_SAMPLE
    SEEDBANK_GERMINATION_ASSAY
    POST_TREATMENT_SURVIVAL
    REMOTE_SENSING_PROXY
    MODELLED_PRESSURE

  density_value:
  density_unit:

  cover_pct:
  frequency_numerator:
  frequency_denominator:

  patch_area_ha:
  patch_area_pct:

  source_native_rating:

  spatial_scope:
  geometry_ref:
  scouting_event_ref:

  value_origin:
  observer_or_lab:
  source_ref:
  uncertainty:
```

All raw events remain immutable.

---

# 7. CURRENT SAME-SEASON EVENT LOSS — LIVE DEFECT

Generic `bio()` uses a season-level `seen(nameRaw)` set.

So if the same raw weed appears twice in the season:

```text
first row survives
second row disappears
```

## 7.1 Real ГОСПОДАРСТВО-ПІЛОТ example

`cf01 · 2018`:

```text
Підмаренник · star 3
Підмаренник · star 2
```

Both are real source rows.

Current runtime keeps only the first.

## 7.2 Final rule

Never deduplicate observation events by raw name alone.

A season summary may later say:

```text
positive season = TRUE
season peak source rating = 3
```

but retains both observation IDs.

## 7.3 Why `max()` is not the fix

Taking only max would still erase:

- spatial difference;
- timing difference;
- emergence cohort;
- pre/post-treatment status.

The fix is **event preservation**.

---

# 8. DENSITY ≠ COVER ≠ FREQUENCY ≠ PATCH AREA

These are independent measurement axes.

## 8.1 Density

Examples:

```text
plants/m²
plants/row-m
plants/quadrat
plants/ha
```

Method required.

## 8.2 Cover

```text
% ground cover
% crop-row cover
```

Visual/imagery method required.

## 8.3 Frequency

Example:

```text
7 of 20 quadrats occupied
= 35% frequency
```

This does not reveal density inside occupied quadrats.

## 8.4 Patch area

Examples:

```text
2.1 ha patch
6% of field
```

A patch can be dense with low whole-field area share.

## 8.5 No cross-axis arithmetic

Forbidden:

```text
10 plants/m²
+ 20% cover
+ 40% frequency
→ WEED PRESSURE 70
```

## 8.6 No automatic conversion

No universal:

```text
plants/m² ↔ cover %
```

or:

```text
frequency ↔ patch area
```

---

# 9. PLANT ≠ SEEDBANK — CENTRAL WEED RULE

This is the most important weed-specific epistemic distinction.

## 9.1 External evidence

Iowa State weed-seedbank work shows that annual emergence may represent only a fraction of the soil seedbank; in reported studies, annual emergence commonly accounted for roughly **1–30%** of seed present in soil.

Therefore:

```text
above-ground emergence
```

cannot be treated as a direct measurement of seedbank size.

## 9.2 Emerged population

```text
ABOVE_GROUND_POPULATION
```

answers:

> how many plants emerged / were visible under this season’s conditions.

## 9.3 Seedbank

```text
SEEDBANK
```

answers:

> what viable/total propagule reservoir exists in soil under a named sampling/assay method.

These are different.

## 9.4 Zero emergence

```text
0 emerged plants
```

may occur despite:

- dormant seed;
- unfavorable germination conditions;
- burial depth;
- pre-emergence control;
- crop suppression;
- delayed flush.

Therefore:

```text
ZERO_ABOVE_GROUND
≠ ZERO_SEEDBANK
```

---

# 10. SEEDBANK EVIDENCE TYPES

## 10.1 Direct seed extraction/count

Possible method:

```text
soil cores
→ physical separation/extraction
→ seed identification/count
→ optional viability test
```

Carrier:

```text
SEEDBANK_SEED_COUNT
```

Requires:

- depth;
- core count;
- area/volume;
- compositing;
- species ID;
- viability method if claimed viable.

## 10.2 Germination assay

Nebraska field research has used:

```text
random soil sampling
→ composite soil
→ greenhouse trays
→ repeated germination cycles
→ species counts
```

Carrier:

```text
SEEDBANK_GERMINATION_ASSAY
```

Important:

This estimates the **germinable/assay-responsive component** under the assay.

It should not automatically be called:

```text
total viable seedbank
```

without a method proving that.

## 10.3 Seedbank proxy

Possible inputs:

- repeated emergence history;
- known seed return;
- persistent patch;
- species biology.

State:

```text
SEEDBANK_PROXY
```

never `MEASURED`.

## 10.4 No model laundering

A modelled seedbank estimate remains:

```text
MODELLED_SEEDBANK
```

even when precise-looking.

---

# 11. PERENNIAL PROPAGULES ≠ SEEDBANK

Perennial weeds may persist primarily through vegetative structures.

## 11.1 Persistence modes

Minimum reference vocabulary:

```text
ANNUAL_SEED
BIENNIAL_SEED
PERENNIAL_SEED_DOMINANT
RHIZOME
ROOT_SUCKER
STOLON
TUBER
BULB
ROOT_FRAGMENT
MIXED_SEED_VEGETATIVE
PARASITIC_SEED
UNKNOWN
```

This comes from a biological reference, not observer guess.

## 11.2 Example: Canada thistle-type persistence

Iowa State weed-spatial literature notes that creeping perennials often spread through:

```text
rootstocks
rhizomes
stolons
```

and that perennial patches can be more spatially stable than annual patches.

Therefore:

```text
PERENNIAL_PROPAGULE_EVIDENCE
```

is a separate facet.

## 11.3 Above-ground absence after treatment

Does not prove:

```text
vegetative propagules absent
```

---

# 12. WEED GROWTH STAGE — FIRST-CLASS

Minimum v1:

```text
PRE_EMERGENCE_NOT_VISIBLE
SEEDLING
COTYLEDON
VEGETATIVE
ROSETTE
TILLERING
STEM_EXTENSION
BUD
FLOWERING
SEED_FILL
SEED_SET
MATURE
SENESCENT
UNKNOWN_STAGE
```

## 12.1 Stage belongs to observation

Stage is a historical fact.

It does not contain a herbicide recommendation.

## 12.2 Why stage matters

Current Protection response depends heavily on weed stage.

But:

```text
stage
→ treatment window
```

belongs downstream.

## 12.3 `SEED_SET`

A plant reaching viable seed production is a special memory event.

Persistent MEM_B may store:

```text
SEED_RETURN_OBSERVED
```

when actual viable/mature seed return is supported.

It does not calculate future seedbank size.

---

# 13. EMERGENCE COHORTS

Many weed species emerge in more than one temporal flush.

Iowa State weed-emergence work shows species-specific emergence patterns and delayed/extended emergence for some species.

## 13.1 Cohort carrier

```yaml
emergence_cohort:
  field_id:
  weed_id:
  season_year:

  cohort_id:
  first_observed_date:
  peak_window:
  crop_phase:
  density_method_ref:
  density_summary:
  spatial_scope:
```

## 13.2 Derived labels

Allowed only with dates/observations:

```text
EARLY_COHORT
MAIN_COHORT
LATE_COHORT
POST_TREATMENT_ESCAPE_COHORT
```

## 13.3 No invented cohort

Two star entries with no date do not prove two emergence cohorts.

They remain two events of unknown timing.

---

# 14. SEED PRODUCTION / SEED RETURN

This is distinct from simple plant survival.

Iowa State harvest weed-seed-control guidance emphasizes that preventing mature weed seed from returning to the seedbank can materially affect long-term weed population dynamics.

## 14.1 Event semantics

```text
FLOWERING_OBSERVED
SEED_SET_OBSERVED
MATURE_SEED_OBSERVED
SEED_RETURN_OBSERVED
```

## 14.2 Survival to harvest

A surviving plant does not automatically prove viable seed return.

Need:

- reproductive stage;
- viable/mature seed evidence;
- or a defined proxy.

## 14.3 Seed-return proxy

```text
mature seed-bearing escapes at harvest
```

may support:

```text
SEED_RETURN_PROXY
```

if actual deposition not measured.

---

# 15. SPATIAL DISTRIBUTION / PATCH MEMORY

Weed populations are often patchy.

Iowa State describes aggregated/patchy distribution as common and notes annual and perennial patches can behave differently over time.

## 15.1 Spatial scope

```text
POINT
QUADRAT
TRANSECT
PATCH
ZONE
EDGE
WHOLE_FIELD_REPRESENTATIVE
UNKNOWN
```

## 15.2 Patch event

```yaml
weed_patch:
  patch_id:
  weed_id:
  field_id:
  season_year:
  geometry_ref:
  area_ha:
  density_metric_ref:
  source_ref:
  spatial_uncertainty:
```

## 15.3 Cross-year patch comparison

Derived only if geometry is comparable:

```text
PATCH_RECURRENT
PATCH_EXPANDING
PATCH_CONTRACTING
PATCH_STABLE_WITHIN_TOLERANCE
PATCH_SHIFTED
```

## 15.4 No whole-field promotion

One dense 1-ha patch in a 200-ha field does not become:

```text
whole-field high weed density
```

## 15.5 Spatial stability depends on biology

Perennial vegetative patches may be more stable.

Annual patch size/location can vary with:

- seed movement;
- combine spread;
- control efficacy;
- emergence/weather.

Therefore persistence mode is part of interpretation.

---

# 16. SCOUTING COVERAGE — RIGHT TO SAY “ABOVE-GROUND NOT OBSERVED”

## 16.1 Weed survey event

```yaml
weed_scouting_event:
  scouting_event_id:
  field_id:
  crop_id:
  crop_phase:
  date:

  target_weed_ids: []
  target_group_refs: []

  spatial_design:
    WHOLE_FIELD_REPRESENTATIVE
    TRANSECT
    W_PATTERN
    GRID
    QUADRATS_RANDOM
    QUADRATS_STRATIFIED
    ZONE_TARGETED
    EDGE_ONLY
    PATCH_FOLLOWUP
    REMOTE_SENSING_FULL_FIELD
    UNKNOWN

  quadrat_size_m2:
  quadrats_count:
  transect_length_m:
  stops_count:
  imagery_resolution:

  measurement_types:
    PRESENCE
    DENSITY
    COVER
    FREQUENCY
    STAGE
    SEED_SET

  source_ref:
  coverage_quality:
  uncertainty:
```

## 16.2 External support

Iowa State scouting guidance emphasizes:

- actual field traversal;
- enough field coverage to scout accurately;
- pest/weed/host-specific methods;
- keeping records for future reference.

Penn State IPM guidance emphasizes multiple scouting timings across the rotation to characterize species, stage and infestation.

## 16.3 Negative state

Use:

```text
NOT_OBSERVED_ABOVE_GROUND_WITH_COVERAGE
```

not:

```text
WEED_ABSENT
```

## 16.4 Negative scope

It means:

> under this date/stage/spatial survey, target emerged plants were not detected.

It does not prove:

- no future flush;
- no seedbank;
- no rhizomes;
- no seeds deeper in profile.

---

# 17. ZERO SEMANTICS

## 17.1 Source-native star zero

Current ГОСПОДАРСТВО-ПІЛОТ has star zero rows.

Without source definition:

```text
STAR_ZERO_RECORDED
```

only.

## 17.2 Density zero

```text
0 plants/m²
```

can become negative above-ground evidence only if:

- method;
- area sampled;
- timing;
- target;
- spatial coverage

are known.

## 17.3 Cover zero

```text
0% cover
```

under imagery may miss:

- small seedlings;
- canopy-hidden weeds;
- species below resolution.

Method-specific.

## 17.4 Seedbank zero

Requires a seedbank method.

Above-ground zero never substitutes.

---

# 18. RECURRENCE DENOMINATORS — WEED-SPECIFIC

Weed recurrence cannot be copied blindly from Disease.

## 18.1 Calendar recurrence

```text
positive_calendar_years / calendar_years
```

Descriptor only.

## 18.2 Surveyed-year recurrence

```text
positive_surveyed_years / surveyed_years
```

Stronger denominator when survey evidence exists.

## 18.3 Covered-context recurrence

```text
positive_covered_contexts / covered_relevant_contexts
```

May use:

- crop-specific context;
- pre-emergence survey;
- post-emergence survey;
- late-season escape survey.

## 18.4 Parasitic-weed host recurrence

For broomrape-like systems:

```text
positive_host_years / known_host_years
```

can be biologically appropriate.

## 18.5 Volunteer denominator

For crop volunteers, relevant denominator may include:

```text
years after source crop
```

not all calendar years.

## 18.6 No universal denominator

Each recurrence summary states:

```text
denominator_type
denominator_n
coverage
```

---

# 19. `RECURRENT_OBSERVED` — STRUCTURAL FACT ONLY

## 19.1 Minimum semantic rule

Same canonical weed object/role observed positively in:

```text
≥2 distinct calendar seasons
```

within stated window:

```text
RECURRENT_OBSERVED
```

if identity is stable enough.

## 19.2 No universal 40% threshold

Current v0.1/runtime uses 40% patterns.

Final recurrence does not.

Frequency descriptors remain separate.

## 19.3 Role matters

Same species as crop in one year and volunteer weed in next:

only the volunteer-role years enter:

```text
VOLUNTEER_WEED recurrence
```

## 19.4 Raw-label recurrence

If identity unresolved:

```text
RAW_LABEL_REPEATED
```

not canonical recurrence.

---

# 20. SOURCE-NATIVE STAR

Current ГОСПОДАРСТВО-ПІЛОТ:

```text
star 0..5
```

with no formal scale definition.

## 20.1 Allowed

- preserve each event star;
- positive event if `star > 0`, subject to source semantics;
- season peak source rating;
- median positive source rating;
- positive-year count.

## 20.2 Forbidden

- call star “weed density”;
- call star “weed severity” universally;
- convert star to plants/m²;
- convert star to % cover;
- average stars across species;
- sum stars across species;
- star→Force global table.

---

# 21. POST-TREATMENT SURVIVAL — FACT, NOT CAUSAL VERDICT

This is the key seam with `MEM_C`.

## 21.1 Event carrier

```yaml
post_treatment_survival:
  survival_event_id:
  field_id:
  season_year:
  weed_id:
  weed_stage:

  treatment_event_ref:
  observation_date:
  days_after_treatment:

  survived_plants:
  sampled_plants:
  survival_pct:

  spatial_pattern:
  source_ref:
  uncertainty:
```

## 21.2 What it proves

```text
weed plants remained alive / recovered after treatment
```

under an observed context.

## 21.3 What it does NOT prove

It does not by itself prove:

```text
HERBICIDE_FAILED
HERBICIDE_RESISTANCE
APPLICATION_ERROR
WRONG_RATE
```

---

# 22. HERBICIDE FAILURE — REQUIRES CAUSAL CONTEXT

Potential explanations for survival:

- weed stage too advanced;
- drought/stress;
- low temperature;
- wrong dose;
- poor coverage;
- antagonism;
- rainfastness failure;
- timing;
- wrong species spectrum;
- formulation/adjuvant;
- application error;
- herbicide resistance.

Therefore:

```text
survival observation
→ causal evaluation
```

not direct verdict.

## 22.1 Protection-response mechanism inputs

Need:

```text
product / AI / MoA
rate
date
weather
weed stage
application quality
expected spectrum
survival pattern
untreated comparator if available
```

This is outside raw MEM_B.

---

# 23. RESISTANCE: SURVIVAL ≠ SUSPICION ≠ CONFIRMATION

## 23.1 WSSA definition context

WSSA describes resistant biotypes as plants able to survive herbicide doses that normally provide effective control, and resistance evolves through selection under repeated herbicide use.

But field-identification guidance treats suspected resistance as something requiring follow-up, not a conclusion from any isolated survivor.

## 23.2 Final evidence ladder

```text
POST_TREATMENT_SURVIVAL_OBSERVED
RESISTANCE_PATTERN_SUSPECTED
RESISTANCE_EXPERT_DECLARED
RESISTANCE_BIOASSAY_CONFIRMED
RESISTANCE_GENETIC_CONFIRMED
UNKNOWN
```

## 23.3 `MEM_B` ownership

MEM_B owns:

```text
survival observation
population/patch pattern
weed identity
```

## 23.4 `MEM_C` ownership

MEM_C owns:

```text
repeated MoA exposure
selection-pressure history
resistance suspicion state
confirmed resistance link
```

after integrating evidence.

## 23.5 No resistance inference from repeated presence

Weed observed year after year despite herbicide programs:

```text
RECURRENT_WEED_OBSERVED
```

not automatically:

```text
RESISTANT
```

---

# 24. RESISTANCE PATTERN CLUES — EVIDENCE, NOT PROOF

Possible clues:

```text
same species survives while other susceptible species controlled
patches expand after same MoA
survivors show otherwise healthy growth
repeated failure under apparently adequate conditions
```

These can support:

```text
RESISTANCE_PATTERN_SUSPECTED
```

only after treatment/context checks.

No universal hidden score.

---

# 25. VOLUNTEER CROP MEMORY

## 25.1 Volunteer event

```yaml
volunteer_event:
  observation_id:
  biological_taxon_ref:
  source_crop_id:
  weed_harmful_object_id:

  agronomic_role: VOLUNTEER_CROP

  inferred_source_season_ref:
  source_hybrid_or_trait_ref:

  growth_stage:
  density:
  spatial_scope:

  provenance:
  uncertainty:
```

## 25.2 Source season may be uncertain

Volunteer sunflower can come from:

- immediately preceding sunflower crop;
- earlier seedbank;
- harvest losses.

Do not force source year without evidence.

## 25.3 Trait / herbicide-tolerance memory

If previous crop identity/hybrid trait is documented, it can contextualize control.

But:

```text
volunteer survived ALS herbicide
```

does not by itself prove an ALS-tolerant source hybrid or evolved resistance.

---

# 26. MODELLED / PROXY WEED PRESSURE

## 26.1 Modelled emergence

Possible inputs:

- soil temperature;
- moisture;
- species emergence biology;
- tillage;
- accumulated thermal time.

Carrier:

```text
MODELLED_EMERGENCE_PRESSURE
```

## 26.2 Remote sensing / vision

Possible:

```text
weed patch detection
green cover anomaly
species classifier
```

Carrier:

```text
REMOTE_SENSING_PROXY
```

unless species identity is independently validated.

## 26.3 Historical seedbank model

Possible:

```text
emergence
+ seed return
+ decay
+ management
→ modelled seedbank
```

remains `MODELLED`.

## 26.4 Model input lineage

If model already uses:

- historical weed emergence;
- seed return;
- weather;

downstream cannot add all three again as independent votes.

---

# 27. FACETS / MACHINE STATES

## 27.1 Observation state

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_ABOVE_GROUND_WITH_COVERAGE
UNKNOWN
```

## 27.2 Parallel pressure state

```text
MODELLED_PRESSURE_PRESENT
PROXY_PRESSURE_PRESENT
MODELLED_SEEDBANK_PRESENT
SEEDBANK_PROXY_PRESENT
```

## 27.3 Population carrier

```text
ABOVE_GROUND_POPULATION_OBSERVED
ABOVE_GROUND_DENSITY_MEASURED
COVER_MEASURED
FREQUENCY_MEASURED
PATCH_MAPPED
ABOVE_GROUND_QUANTITY_UNKNOWN
```

## 27.4 Seedbank carrier

```text
SEEDBANK_SEED_COUNT_MEASURED
SEEDBANK_GERMINATION_ASSAY
SEEDBANK_MODELLED
SEEDBANK_PROXY
SEEDBANK_UNKNOWN
```

## 27.5 Persistence carrier

```text
ANNUAL_SEED_PERSISTENCE_CONTEXT
VEGETATIVE_PERENNIAL_CONTEXT
MIXED_PERSISTENCE_CONTEXT
PARASITIC_SEED_CONTEXT
PERSISTENCE_MODE_UNKNOWN
```

## 27.6 Reproduction carrier

```text
SEED_SET_OBSERVED
SEED_RETURN_OBSERVED
SEED_RETURN_PROXY
REPRODUCTIVE_ESCAPE_UNKNOWN
```

## 27.7 Resistance seam

```text
POST_TREATMENT_SURVIVAL_OBSERVED
RESISTANCE_EVIDENCE_NONE
RESISTANCE_PATTERN_SUSPECTED
RESISTANCE_CONFIRMATION_EXTERNAL
```

The last two are handed to MEM_C governance.

---

# 28. METHODS / PARAMETERS

Required Method Registry entries:

```text
WED-M01  weed observation event
WED-M02  harmful-object canonical join
WED-M03  raw-name alias/ambiguity
WED-M04  biological identity ↔ agronomic role
WED-M05  volunteer crop role
WED-M06  parasitic weed role
WED-M07  growth-stage vocabulary
WED-M08  emergence-cohort derivation
WED-M09  density sampling
WED-M10  cover estimation
WED-M11  frequency sampling
WED-M12  patch mapping
WED-M13  spatial patch comparison
WED-M14  seed-set observation
WED-M15  seed-return evidence
WED-M16  seedbank soil sampling
WED-M17  seed extraction/count
WED-M18  seedbank germination assay
WED-M19  seedbank proxy/model
WED-M20  perennial-propagule evidence
WED-M21  persistence-mode mapping
WED-M22  scouting coverage
WED-M23  zero semantics
WED-M24  recurrence
WED-M25  denominator selection
WED-M26  source-native star
WED-M27  post-treatment survival
WED-M28  herbicide-failure causal interface
WED-M29  resistance-evidence handoff to MEM_C
WED-M30  local calibration
WED-M31  split/merge lineage
WED-M32  Data Gap routing
```

### Retired inherited runtime threshold

Do not use:

```text
meanStar >= 3
AND
share >= 40% of all seasons
→ RECURRING_PRESSURE
```

as final weed-memory semantics.

---

# 29. MATURITY

## 29.1 Current raw weed star row

```text
SOURCE_REPORTED
RAW_NAME
SOURCE_NATIVE_ORDINAL
coverage UNKNOWN
maturity PARTIAL
```

## 29.2 Canonical species observation

After validated identity:

```text
OBSERVED
```

identity improves.

Density/coverage remain independent.

## 29.3 Mapped patch

Can become high-evidence spatial observation if geometry is verified.

## 29.4 Seedbank assay

Can be high evidence for:

```text
that method / depth / sampling design
```

but does not become universal future emergence prediction.

## 29.5 Seedbank proxy

```text
MODELLED / PROXY
```

can be load-bearing with explicit uncertainty, no hard gate by default.

## 29.6 Post-treatment survival

```text
OBSERVED EVENT
```

resistance maturity remains separate.

---

# 30. UNCERTAINTY

Independent axes:

```text
weed_identity_uncertainty
role_uncertainty
stage_uncertainty
sampling_method_uncertainty
sampling_unit_uncertainty
density_uncertainty
cover_uncertainty
frequency_uncertainty
spatial_uncertainty
seedbank_sampling_uncertainty
seedbank_viability_uncertainty
persistence_mode_uncertainty
cohort_uncertainty
coverage_uncertainty
post_treatment_causality_uncertainty
resistance_uncertainty
history_coverage
```

No hidden multiplication.

---

# 31. SHARED LINEAGE / DOUBLE COUNTING

## 31.1 Above-ground recurrence + seedbank proxy

If seedbank proxy is derived from above-ground recurrence:

```text
one lineage
```

Do not double vote.

## 31.2 Weed patch + perennial propagule mechanism

A recurrent Cirsium-type patch and a modelled root-sucker persistence state may describe one persistence mechanism.

## 31.3 Post-treatment survival + resistance suspicion

Survival is evidence feeding the resistance mechanism.

It is not a separate second penalty after resistance suspicion.

## 31.4 MEM_B + MEM_C repeated MoA

```text
weed survives / recurs
+
same MoA repeated
```

can strengthen one resistance-selection hypothesis.

No automatic two-vote penalty.

## 31.5 MEM_A source crop + volunteer weed

Previous sunflower crop and volunteer sunflower event are different facts, but one volunteer-generation mechanism.

## 31.6 Seed set + seedbank model

If model uses observed seed set:

no separate “seed set pressure” plus “modelled seedbank pressure” in the same task unless the mechanism explicitly separates causal steps.

---

# 32. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

## 32.1 `CURRENT_WEED_COMPETITION_PRESSURE`

Inputs:

```text
current weed identity
+ density/cover/spatial distribution
+ crop
+ crop phase
+ weed stage
+ water/nutrient context
```

Persistent memory can provide prior relevance.

Current observations drive current force.

## 32.2 `WEED_EMERGENCE_RECURRENCE_CONTEXT`

Inputs:

```text
historical recurrence
+ emergence timing
+ species biology
+ current tillage/weather
```

May raise scouting/early-control relevance.

## 32.3 `SEEDBANK_PERSISTENCE_CONTEXT`

Inputs:

```text
measured/modelled seedbank
+ species persistence
+ current crop/management
```

Separate from current emerged density.

## 32.4 `PERENNIAL_PATCH_PERSISTENCE`

Inputs:

```text
recurrent mapped patch
+ vegetative persistence mode
+ tillage/control history
```

## 32.5 `VOLUNTEER_CONTROL_CONTEXT`

Inputs:

```text
volunteer crop identity
+ source trait/hybrid if known
+ current crop
+ current weed stage
+ Protection options
```

## 32.6 `PARASITIC_WEED_HOST_PRESSURE`

Inputs:

```text
broomrape memory
+ sunflower host history/current crop
+ hybrid resistance/race evidence
+ field patch/seedbank proxy
```

No current product recommendation in MEM_B.

## 32.7 `HERBICIDE_RESPONSE_ANOMALY`

Inputs:

```text
post-treatment survival
+ application details
+ weed stage
+ weather
+ expected spectrum
+ untreated comparator
```

Output can be:

```text
APPLICATION_CONTEXT_FAILURE_POSSIBLE
RESISTANCE_PATTERN_SUSPECTED
UNKNOWN_CAUSE
```

## 32.8 `WEED_RESISTANCE_SELECTION_PRESSURE`

Inputs:

```text
MEM_B weed identity/survival
+ MEM_C repeated MoA
+ resistance evidence
```

The final suspicion/confirmation belongs `MEM_C`/Protection governance.

---

# 33. 7-LEVEL FORCE MAPPING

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

## 33.1 No force from recurrence alone

Wrong:

```text
RECURRENT_OBSERVED
→ STRONG weed pressure
```

Correct:

```text
recurrence
× current crop
× current weed stage
× density/spatial pattern
× seedbank/persistence evidence
× control context
→ contextual force
```

## 33.2 No safety force from no record

`NO_POSITIVE_RECORD` gives no PRO.

## 33.3 Seedbank proxy

Can generate strong relevance/scouting pressure if validated.

No hard BLOCK by default.

## 33.4 Confirmed resistance

Even confirmed resistance does not imply:

```text
crop BLOCK
```

universally.

It constrains specific Protection mechanisms / MoA choices.

## 33.5 Cross-weed noncompensation

High thistle pressure is not compensated by low lambsquarters pressure.

Different species/mechanisms remain separate.

---

# 34. LOCAL CALIBRATION

Weed memory is highly suitable for local calibration.

## 34.1 What can be calibrated

- star vs actual density/cover;
- imagery cover vs quadrat counts;
- patch persistence;
- emergence timing;
- seedbank assay vs field emergence;
- seed return vs future emergence;
- post-treatment survival vs resistance confirmation;
- volunteer source-trait prediction;
- control response by weed stage;
- local species-specific spatial patterns.

## 34.2 What cannot be inferred from yield correlation

```text
high weed star
+
low yield
```

does not prove yield loss caused by weeds.

Need causal context.

## 34.3 Resistance calibration

Confirmed bioassay/genetic outcomes can calibrate:

```text
which survival patterns are predictive
```

but do not rewrite historical observations.

## 34.4 Lifecycle

```text
LOCAL EVIDENCE
→ calibration proposal
→ backtest
→ Owner ACCEPT
→ mapping@version
```

---

# 35. RECALCULATION TRIGGERS

Persistent MEM_B_WEED recalculates on:

- new weed observation;
- identity repair;
- agronomic-role correction;
- volunteer source link;
- growth-stage correction;
- density/cover/frequency update;
- patch geometry update;
- emergence cohort evidence;
- seed-set/seed-return event;
- seedbank sample;
- seedbank model version;
- perennial propagule evidence;
- post-treatment survival event;
- resistance evidence update if reference-linked;
- field split/merge;
- source adjudication;
- local calibration version.

Does NOT recalc from:

- current herbicide price;
- supplier;
- current product availability;
- today’s weather alone;
- a new Protection recommendation.

---

# 36. FIELD SPLIT / MERGE

## 36.1 Point/patch evidence

After split:

```text
patch geometry determines child field ownership
```

No duplication.

## 36.2 Whole-field historic observation

Can be inherited with:

```text
LINEAGE_INHERITED
spatial uncertainty
```

## 36.3 Seedbank sample

Sample location/area determines inheritance.

A composite parent-field seedbank sample cannot become two independently measured child values.

## 36.4 Merge

Parent patch histories remain spatially separate inside merged field.

No averaged weed pressure score.

---

# 37. DATA GAPS / DATA OWNERS

## 37.1 `DG-WED-01 · CANONICAL OBJECT JOIN`

Current live field history:

```text
objectId = null
```

for weed rows.

Data Owner:

```text
Data Foundation
```

## 37.2 `DG-WED-02 · RAW ALIAS RESOLUTION`

Current labels need governed mapping:

```text
Лобода
Осот рожевий
Підмаренник
Амброзія
Щириця
Метлюг
Ромашка
```

## 37.3 `DG-WED-03 · GROUP IDENTITY`

```text
Злакові бур'яни
```

must remain group-level unless source supports species.

## 37.4 `DG-WED-04 · AGRONOMIC ROLE`

Need explicit:

```text
true weed vs volunteer crop vs parasitic weed
```

## 37.5 `DG-WED-05 · VOLUNTEER CROSS-LINK`

Need:

```text
crop_id ↔ weed harmful_object ↔ taxon
```

for sunflower/rapeseed/etc.

## 37.6 `DG-WED-06 · GROWTH STAGE`

Current star rows have no weed stage.

## 37.7 `DG-WED-07 · OBSERVATION DATE`

No dates/cohort timing.

## 37.8 `DG-WED-08 · SAMPLING METHOD / UNIT`

No density/cover/frequency method.

## 37.9 `DG-WED-09 · STAR SCALE`

0–5 semantics unresolved.

## 37.10 `DG-WED-10 · ZERO SEMANTICS`

Current no-positive rows cannot become weed-free claims.

## 37.11 `DG-WED-11 · COVERAGE`

No quadrat/transect/grid/scouting metadata.

## 37.12 `DG-WED-12 · SPATIAL PATCH`

Current source is field-level raw star only.

## 37.13 `DG-WED-13 · SEEDBANK`

No direct seedbank measurements.

## 37.14 `DG-WED-14 · PERSISTENCE MODE`

Need canonical biology claims for annual/perennial/vegetative modes.

## 37.15 `DG-WED-15 · POST-TREATMENT SURVIVAL`

No linked treatment→survival observation model.

## 37.16 `DG-WED-16 · RESISTANCE EVIDENCE`

Need separate bioassay/genetic/expert evidence path.

## 37.17 Data Owners

### Weed observations

```text
Scouting / Field History
```

### Identity and biology

```text
Data Foundation
```

### Herbicide history / MoA / resistance

```text
MEM_C / Protection evidence
```

### Treatment response

```text
Operations / MEM_E / Protection response
```

### Methods / Force mapping

```text
Field Factor Method Owner = Owner
```

---

# 38. GOLDEN CASES

## GC-WED01 · one positive weed event

```text
canonical Galium aparine
star 3
```

Expected:

```text
OBSERVED
SINGLE_POSITIVE_SEASON
```

No pressure force.

---

## GC-WED02 · same weed twice same season

```text
Підмаренник star 3
Підмаренник star 2
```

Expected:

```text
2 events retained
1 positive season
peak source rating 3
```

No first-record deletion.

---

## GC-WED03 · same event different zones

Two observations, same date/species, different patches.

Expected:

two spatial events.

No max-only collapse.

---

## GC-WED04 · raw `Лобода`

Canonical `Chenopodium album` exists, but raw label is shorter.

Expected:

```text
ALIAS_MATCHED only if governed alias exists
otherwise AMBIGUOUS/RAW_ONLY
```

---

## GC-WED05 · raw `Осот рожевий`

Canonical candidate uses `Будяк польовий / Cirsium arvense`.

Expected:

alias-resolution path.

No string-equality failure or guess.

---

## GC-WED06 · raw `Метлюг`

Canonical candidate `Apera spica-venti` uses another Ukrainian canonical name.

Expected:

alias mapping required.

---

## GC-WED07 · raw `Ромашка`

If species cannot be resolved:

```text
AMBIGUOUS / GROUP_LEVEL
```

not forced chamomile species.

---

## GC-WED08 · `Злакові бур'яни`

Expected:

```text
GROUP_LEVEL_MATCH
```

No invented species.

---

## GC-WED09 · volunteer sunflower

Biological taxon:

```text
Helianthus annuus
```

Agronomic role:

```text
VOLUNTEER_CROP
```

not ordinary planned crop.

---

## GC-WED10 · planned sunflower crop

Same biological species.

Role:

```text
CROP
```

not `MEM_B_WEED`.

---

## GC-WED11 · volunteer rapeseed

Foundation already contains Brassica napus as WEED harmful object.

Expected role/link to source crop identity.

---

## GC-WED12 · broomrape routed from Pest

Raw old category PEST, canonical `Orobanche cumana` = WEED.

Expected:

```text
TYPE_MISMATCH_REROUTE
PARASITIC_WEED
```

---

## GC-WED13 · broomrape shoots observed

Expected:

```text
ABOVE_GROUND_POPULATION_OBSERVED
```

No seedbank measured.

---

## GC-WED14 · broomrape 0 on non-sunflower year

Does not establish broomrape absence.

Host-context denominator matters.

---

## GC-WED15 · 10 weeds/m²

Expected:

```text
DENSITY_MEASURED
```

with method/unit.

No cover inferred.

---

## GC-WED16 · 20% cover

Expected:

```text
COVER_MEASURED
```

No density inferred.

---

## GC-WED17 · 7/20 quadrats occupied

Expected:

```text
FREQUENCY = 35%
```

No density inside occupied quadrats inferred.

---

## GC-WED18 · 2-ha dense thistle patch

Expected patch facts.

No whole-field density promotion.

---

## GC-WED19 · annual patch

Patch recurrence may vary.

No perennial-persistence assumption.

---

## GC-WED20 · perennial patch

Canonical persistence mode supports vegetative persistence.

Can activate perennial-patch mechanism.

---

## GC-WED21 · above-ground zero

Representative survey:

```text
0 plants
```

Expected:

```text
NOT_OBSERVED_ABOVE_GROUND_WITH_COVERAGE
```

not seedbank zero.

---

## GC-WED22 · zero weeds, no scouting metadata

Expected:

```text
NO_POSITIVE_RECORD / UNKNOWN
```

---

## GC-WED23 · seedbank assay positive, field zero

Expected:

```text
SEEDBANK_GERMINATION_ASSAY positive
ABOVE_GROUND negative-with-coverage
```

Both coexist.

---

## GC-WED24 · field positive, seedbank unknown

Expected:

above-ground evidence only.

---

## GC-WED25 · germination assay zero

Does not necessarily prove total seedbank zero unless assay contract supports that strength.

---

## GC-WED26 · soil extraction count

Requires depth/core/area/viability semantics.

No undocumented “seeds/ha” conversion.

---

## GC-WED27 · seedling stage

Persistent event records stage.

No herbicide choice yet.

---

## GC-WED28 · seed-set stage

Can create:

```text
SEED_SET_OBSERVED
```

No future seedbank count invented.

---

## GC-WED29 · mature escape at harvest

May create:

```text
SEED_RETURN_PROXY
```

if deposition not measured.

---

## GC-WED30 · two emergence flushes with dates

Expected:

```text
multiple cohorts
```

---

## GC-WED31 · two star slots no dates

Expected:

two events.

No cohort derivation.

---

## GC-WED32 · post-treatment survivor

Expected:

```text
POST_TREATMENT_SURVIVAL_OBSERVED
```

No resistance verdict.

---

## GC-WED33 · survivor due to large stage

Treatment context supports application/timing explanation.

Resistance remains unproven.

---

## GC-WED34 · survivor after drought stress

Same: survival fact remains, causal interpretation separate.

---

## GC-WED35 · repeated same-MoA survival pattern

MEM_B survival + MEM_C repeated MoA can create:

```text
RESISTANCE_PATTERN_SUSPECTED
```

No duplicate penalty.

---

## GC-WED36 · confirmed resistance bioassay

Expected:

resistance confirmation linked into MEM_C/Protection.

Raw MEM_B observations remain unchanged.

---

## GC-WED37 · crop trait inferred from survival

Forbidden.

A sunflower volunteer surviving ALS does not prove Express-tolerant hybrid identity without source.

---

## GC-WED38 · source crop trait known

Previous crop hybrid documented as tolerant.

May feed volunteer-control mechanism with provenance.

---

## GC-WED39 · recurrence 3/8 calendar, surveys only 5 years

Expected:

```text
calendar 3/8
surveyed 3/5
coverage 5/8
```

No denominator collapse.

---

## GC-WED40 · broomrape host denominator

Sunflower only 3 of 8 years.

Broomrape recurrence can use host years when method contract says so.

---

## GC-WED41 · no universal host denominator for lambsquarters

Do not copy disease host-year model.

Use surveyed/relevant context.

---

## GC-WED42 · remote image detects patch

Expected:

```text
PROXY_PRESSURE / PATCH_PROXY
```

unless species classifier validated to observed-equivalent standard.

---

## GC-WED43 · modelled seedbank

Expected:

```text
MODELLED_SEEDBANK
```

not measured.

---

## GC-WED44 · observed seed return feeds model

One shared lineage.

No separate seed-return penalty + modelled-seedbank penalty by default.

---

## GC-WED45 · field split with mapped patch

Patch goes to geometrically matching child.

No duplication.

---

## GC-WED46 · field split with whole-field star only

Both child histories may inherit with spatial uncertainty.

Not new independent observations.

---

## GC-WED47 · field merge

Parent patches retained as separate geometries.

No average weed score.

---

## GC-WED48 · no hidden score

Acceptance rejects:

```text
density
+ cover
+ frequency
+ recurrence
+ seedbank
→ WEED SCORE
```

---

## GC-WED49 · no cross-species sum

Thistle + lambsquarters + ragweed stars are not summed.

---

## GC-WED50 · no positive cleanliness score

High-quality survey finds no emerged target weed.

Expected:

negative-with-coverage for that survey.

No universal `FIELD_CLEAN = SUPPORTS`.

---

## GC-WED51 · current herbicide efficacy

Current decision sees:

```text
weed identity
stage
density
treatment
weather
```

MEM_B persistent history remains unchanged.

---

## GC-WED52 · same Field, different crop

Persistent weed memory same.

Current relevance/force can differ sharply.

This proves compass/reostat separation.

---

# 39. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 39.1 Current live path

`MEM_B_WEED` is the third call to generic `bio()` in `fieldFactor.ts`.

Current algorithm:

```text
rows = season.weeds
group by raw name
first same-name record per season wins
years = number of seasons in map
meanStar = average retained star
share = years / ALL seasons
if meanStar >= 3 and share >= 40%
  → RECURRING_PRESSURE
  → direction CONSTRAINS
```

## 39.2 Defects

### D1 — raw name is identity

No canonical harmful-object join.

### D2 — same-season event loss

`seen(nameRaw)` discards later observations.

### D3 — mean star acts as severity scalar

Scale not defined.

### D4 — all-year denominator

Wrong for many weed contexts and parasitic weeds.

### D5 — threshold-crossers-only memory

Non-recurring weed evidence can disappear from top-level Field Factor.

### D6 — persistent layer emits `CONSTRAINS`

Interpretation belongs contextual mechanism.

### D7 — no weed role

Cannot distinguish volunteer crop / true weed / parasitic weed.

### D8 — no growth stage

### D9 — no density/cover/frequency distinction

### D10 — no patch/spatial persistence

### D11 — no seedbank axis

### D12 — no perennial-propagule axis

### D13 — no emergence cohorts

### D14 — no seed-return evidence

### D15 — no post-treatment survival carrier

### D16 — no resistance seam with MEM_C

### D17 — no scouting coverage

### D18 — no split/merge spatial lineage

## 39.3 Required persistent runtime direction

```text
raw weed events
→ canonical identity / role
→ event preservation
→ method-specific population facets
→ recurrence / spatial / seedbank / survival facts
→ MEM_B_WEED
```

Then:

```text
MEM_B_WEED
+ MEM_C
+ current crop/weather/stage
+ Protection method
→ contextual Force
```

---

# 40. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

## 40.1 Current Biological_Memory weed inventory

Exact current workbook baseline:

```text
142 field × raw-weed summary rows
21 fields
8 distinct raw weed labels
```

State distribution:

```text
INTERMITTENT_RECORDED       65
SINGLE_RECORDED             57
RECURRENT_RECORDED           8
RECURRENT_RECORDED_HIGH      6
NO_POSITIVE_RECORDS          6
```

## 40.2 Current field-level top state

Across 21 fields:

```text
10 → INTERMITTENT_RECORDED
6  → RECURRENT_RECORDED
5  → RECURRENT_RECORDED_HIGH
```

This is old v0.1 aggregation only.

## 40.3 Raw-label field prevalence

```text
Осот рожевий     → 21 fields
Амброзія         → 21
Підмаренник      → 20
Метлюг           → 20
Лобода           → 19
Щириця           → 19
Ромашка          → 12
Злакові бур'яни  → 10
```

High raw prevalence makes canonical alias/group resolution a major task.

## 40.4 Current recurrent-high rows

```text
cf01 · Лобода       · 4/8 positive years · median star 3
cf06 · Осот рожевий · 4/8                · median 4
cf09 · Лобода       · 4/8                · median 3.5
cf11 · Осот рожевий · 4/8                · median 4
cf19 · Лобода       · 5/8                · median 3
cf19 · Осот рожевий · 4/8                · median 4
```

These are **raw-label recurrence summaries**, not yet fully canonical weed-population states.

## 40.5 Additional old recurrent rows

```text
8 rows = RECURRENT_RECORDED
```

including examples for:

- Лобода;
- Осот рожевий;
- Щириця.

Again: recurrence ≠ high pressure.

## 40.6 No-positive rows

Current:

```text
cf05 · Щириця
cf06 · Метлюг
cf10 · Метлюг
cf10 · Підмаренник
cf12 · Щириця
cf18 · Лобода
```

These remain:

```text
NO_POSITIVE_RECORD
```

not weed-free claims.

## 40.7 Current same-season duplicate

`cf01 2018`:

```text
Підмаренник star 3
Підмаренник star 2
```

v0.2 preserves both events.

## 40.8 Current object IDs

Live field-history rows:

```text
objectId = null
```

Therefore v0.2 must perform Foundation join or retain ambiguity.

## 40.9 Current missing dimensions

ГОСПОДАРСТВО-ПІЛОТ v0.1 has no authoritative:

```text
weed growth stage
observation date
plants/m²
cover %
frequency
patch geometry
seedbank
seed return
post-treatment survival link
scouting coverage
```

Therefore v0.2 should show **more structured UNKNOWN**, not fabricate.

## 40.10 Expected v0.2 field output

All 21 fields emit:

```text
MEM_B_WEED
```

with:

```text
event inventory
identity status
agronomic role
above-ground recurrence
source-native ratings
coverage
spatial readiness
seedbank state
persistence-mode readiness
post-treatment/resistance readiness
Data Gaps
```

No field gets a one-line universal:

```text
RECURRING_PRESSURE → CONSTRAINS
```

from persistent memory.

---

# 41. SOURCE / AUTHORITY NOTES

## `SRC-DF-HARMFUL-OBJECT-140`

Live:

```text
supabase/migrations/140_p0_harmful_object_canonical_identity.sql
```

Use:

- stable harmful-object IDs;
- canonical `object_type`;
- aliases separate from identity;
- EPPO/external identifiers;
- weed species/group identity;
- volunteer crop species represented as harmful-object WEED entities.

Important examples:

```text
Helianthus annuus → WEED harmful object exists
Brassica napus    → WEED harmful object exists
Orobanche cumana  → WEED
```

## `SRC-ISU-SEEDBANK-FATE`

Iowa State University Extension:
**Fate of weed seeds in the soil**

https://crops.extension.iastate.edu/encyclopedia/fate-weed-seeds-soil

Use:

- emerged plants are only a fraction of seedbank;
- emergence and seed persistence are different population compartments;
- annual emergence in cited studies often represents only a minority of stored seed.

This supports:

```text
PLANT ≠ SEEDBANK
```

## `SRC-ISU-EMERGENCE`

Iowa State:
**Weed emergence patterns**

https://crops.extension.iastate.edu/encyclopedia/weed-emergence-patterns

Use:

- species-specific emergence timing;
- extended/late emergence;
- emergence cohort logic.

## `SRC-UNL-SEEDBANK-ASSAY`

University of Nebraska CropWatch:
**Winter Cover Crop Impacts on Weed Dynamics**

https://cropwatch.unl.edu/2022/expanding-integrated-weed-management-toolbox-winter-cover-crop-impacts-weed-dynamics-eastern/

Use:

- soil seedbank sampling as separate procedure;
- randomized soil sampling;
- greenhouse germination assay;
- above-ground weed density measured separately.

Supports separate:

```text
SEEDBANK_ASSAY
vs
FIELD EMERGENCE
```

## `SRC-ISU-SPATIAL-WEEDS`

Iowa State:
**Spatial weed distribution: Can it be used to improve weed management**

https://crops.extension.iastate.edu/encyclopedia/spatial-weed-distribution-can-it-be-used-improve-weed-management

Use:

- weed populations are often patchy/aggregated;
- annual and perennial patch dynamics differ;
- perennial patches can be more stable;
- vegetative structures are important for perennial persistence;
- field-average density can hide spatial pattern.

## `SRC-ISU-SCOUTING`

Iowa State:
**Early season scouting**

https://crops.extension.iastate.edu/encyclopedia/early-season-scouting

Use:

- field traversal/coverage;
- methods can be weed/host specific;
- records are needed for future interpretation.

## `SRC-PSU-IWM-SCOUTING`

Penn State Extension:
**IPM Program for Soybean in Pennsylvania**

https://extension.psu.edu/ipm-program-for-soybean-in-pennsylvania-a-comprehensive-approach-to-controlling-invertebrate-pests-weeds-and-diseases

Use:

- repeated scouting across timings;
- weed species identity;
- weed growth stage;
- infestation characterization.

## `SRC-ISU-SEED-RETURN`

Iowa State:
**Harvest Weed Seed Control**

https://crops.extension.iastate.edu/post/harvest-weed-seed-control

Use:

- mature seed return to seedbank is a meaningful long-term population process;
- survival, seed production and seedbank entry are distinct stages.

## `SRC-WSSA-RESISTANCE`

Weed Science Society of America:
**Herbicide Resistance**

https://wssa.net/projects/herbicide-resistance/

Use:

- resistance is an evolved biotype property;
- repeated herbicide use creates selection;
- resistant biotypes survive doses normally effective on the species.

## `SRC-WSSA-RESISTANCE-FIELD-ID`

WSSA:
**How does herbicide resistance occur? / field-identification guidance**

https://wssa.net/wp-content/uploads/52618-27_WSSA_HRM_FieldIdentification_Infographic_V8.pdf

Use:

- field failure/survival can suggest resistance;
- follow-up scouting/investigation is needed;
- suspected resistance is not established from one unexplained survivor.

## `SRC-EPPO-ORAKM`

EPPO Global Database:
**Orobanche cumana (ORAKM)**

https://gd.eppo.int/taxon/ORAKM

Use:

- canonical taxon / EPPO code / parasitic plant identity.

---

# 42. ACCEPTANCE VERDICT

`MEM_B_WEED` final v1 is accepted as a **weed-population evidence memory contract**, provided implementation respects all of the following:

1. Signals 11–12 epistemic spine is reused.
2. No second harmful-object catalog is created.
3. Raw name is not canonical identity.
4. Alias mismatches are resolved by governed mappings.
5. Group-level weed identity is legal.
6. Ambiguous raw labels remain ambiguous.
7. Biological identity and agronomic role are separate.
8. Volunteer crops have explicit weed role.
9. Parasitic weeds have explicit role.
10. Broomrape is routed to WEED, not PEST.
11. Every raw observation event is preserved.
12. Same-season duplicate weed rows are not first-record deduplicated.
13. Density, cover, frequency and patch area remain separate measurements.
14. No cross-axis numeric conversion without validated method.
15. Above-ground weed population is not seedbank.
16. Zero emerged weeds is not zero seedbank.
17. Seedbank measurements require explicit method/depth/sampling design.
18. Germination assay is not silently called total seedbank.
19. Seedbank model/proxy remains modelled/proxy.
20. Perennial propagules are separate from seedbank.
21. Persistence mode is source-backed, not guessed.
22. Growth stage is first-class.
23. Stage does not contain a Protection recommendation.
24. Emergence cohorts require timing evidence.
25. Two undated source slots do not prove cohorts.
26. Seed set/seed return are separate from mere survival.
27. Mature escape does not automatically quantify future seedbank.
28. Spatial scope is first-class.
29. One patch is not whole-field pressure.
30. Cross-year patch states require comparable geometry.
31. Negative above-ground evidence requires scouting coverage.
32. `NOT_OBSERVED_WITH_COVERAGE` does not prove seedbank absence.
33. Star zero is not automatically weed absence.
34. Recurrence uses explicit denominator type.
35. Weed recurrence is not copied blindly from disease host-year logic.
36. Broomrape/volunteers may use host/source-crop specific denominators where appropriate.
37. `RECURRENT_OBSERVED` is a structural fact, not HIGH pressure.
38. Source-native star remains ordinal.
39. No star sum/average across weed species.
40. Post-treatment survival is an observation, not resistance proof.
41. Herbicide failure requires causal context.
42. Resistance suspicion is separate from resistance confirmation.
43. Repeated MoA exposure belongs MEM_C.
44. Resistance confirmation is linked to MEM_C/Protection.
45. Repeated weed presence does not prove resistance.
46. Volunteer trait identity is not inferred from survival.
47. Current herbicide efficacy remains Layer 2 / response mechanism.
48. Modelled/proxy weed pressure never masquerades as observed.
49. Current weather does not rewrite persistent MEM_B.
50. One model lineage cannot double-vote through its own inputs and output.
51. No aggregate weed score.
52. No whole-field `CLEAN = SUPPORTS` state.
53. No cross-species compensation.
54. All 21 ГОСПОДАРСТВО-ПІЛОТ fields emit MEM_B_WEED, regardless of old threshold.
55. v0.2 exposes identity/stage/method/spatial/seedbank/resistance Data Gaps honestly.
56. After this contract, the shared MEM_B Disease/Pest/Weed epistemic architecture is considered closed at signal-contract level.

---

# 43. MEM_B COMPLETION CHECK

With Signal 13 complete:

```text
MEM_B_DISEASE
MEM_B_PEST
MEM_B_WEED
```

share one epistemic foundation:

```text
OBSERVED
RECURRENT_OBSERVED
NO_POSITIVE_RECORD
NOT_OBSERVED_WITH_COVERAGE
MODELLED/PROXY
UNKNOWN
```

but preserve domain-specific measurement semantics:

```text
DISEASE:
  incidence / severity / diagnosis / scouting

PEST:
  life stage / abundance / sampling unit / trap / injury

WEED:
  role / stage / density-cover-frequency / patch / seedbank / survival
```

This is the intended architecture.

---

# 44. NEXT SIGNAL

Після Owner review:

# `SIGNAL 14 · MEM_C_HERBICIDE_MOA_LEGACY`

Це вже **не ще одна biological-memory table**.

Головне питання:

> **Який Protection legacy реально створило поле: які herbicide MoA/active ingredients повторювались, які exact exposures відомі, які plant-back/carryover constraints можуть залишатись, і де існує лише selection pressure, а де вже є independent resistance suspicion/confirmation — без перетворення “часто використовували HRAC 2” на “бур’ян резистентний”.**

Critical axes:

```text
ACTIVE INGREDIENT IDENTITY
HRAC / MOA IDENTITY
EXPOSURE BY SEASON
EXACT APPLICATION DATE
RATE / PRODUCT CONTEXT
REPEATED SELECTION PRESSURE
CARRYOVER / PLANT-BACK
RESISTANCE SUSPICION
RESISTANCE CONFIRMATION
WEED-SPECIFIC LINK
UNKNOWN
```

Main seam from Signal 13:

```text
MEM_B:
weed survival / recurrence / identity

MEM_C:
MoA exposure / resistance-selection legacy / resistance evidence

MEM_E:
causal management response

Protection Layer:
current herbicide choice/action
```
