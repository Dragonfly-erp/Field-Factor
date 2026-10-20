<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: b85078273cb49ade15615b2d23c0125bfedd5674f38e26313a7c888d170c7d7e. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 14 · `MEM_C_HERBICIDE_MOA_LEGACY`
## Herbicide Protection Legacy: canonical active-ingredient exposure, HRAC/MoA normalization, repeated selection pressure, carryover / plant-back readiness, weed-linked resistance evidence, provenance and anti-double-counting

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** чотирнадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_C / MEM_C_HERBICIDE_MOA_LEGACY`  
**Role:** Protection-legacy memory; bridge між `MEM_B_WEED`, Data Foundation, Rotation/Crop Selection та current Protection Layer  
**Не є runtime authorization:** реалізація після завершення всіх 16 Signal Contracts + Final Signal/Method/Mechanism Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 89a347ab16c65fef768dd7c9c1d6bccd3399a23d`

Ключові live/project surfaces, звірені перед контрактом:

```text
lib/engine/fieldFactor.ts
lib/planning/fieldHistoryImport.ts
lib/planning/data/господарство-пілот_field_history.v0.json
lib/data/hrac_crop_sensitivity.ts
supabase/migrations/141_p0_active_ingredient_canonical_identity.sql
supabase/migrations/148_p0_canonical_products_composition.sql
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_10_MEM_A_ROTATION_PATTERN_2026-08-25.md
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_C_HERBICIDE_MOA_LEGACY` у Field Factor v1 — **це не “резистентність поля”, не carryover score і не оцінка якості гербіцидної програми.**

Його канонічне питання:

> **Які конкретні herbicide active ingredients і канонічні механізми дії реально експонували weed populations цього поля, у які application events / seasons, з якою completeness; який повторюваний selection-pressure pattern це створив; які residual/carryover constraints реально можна оцінити для наступної культури; і де resistance є лише pressure/suspicion, а де незалежно підтверджена — без логіки “HRAC групу використовували часто → бур’ян резистентний”.**

Final v1 **обов’язково розділяє три причинні світи**:

```text
A. EXPOSURE / SELECTION PRESSURE
B. CARRYOVER / PLANT-BACK
C. RESISTANCE EVIDENCE
```

Вони живуть паралельними facets.

Неприпустимо:

```text
MOA_SELECTION_PRESSURE
=
selection pressure
+
carryover
+
resistance
```

### Найкоротша правильна модель

```text
APPLICATION
→ PRODUCT IDENTITY
→ COMPOSITION
→ ACTIVE INGREDIENT IDENTITY
→ MoA / HRAC IDENTITY
→ EXPOSURE MEMORY
```

Далі — **три різні гілки**:

```text
EXPOSURE HISTORY
× weed population
× survivors / reproduction
→ SELECTION-PRESSURE CONTEXT
→ possible RESISTANCE SUSPICION
```

```text
AI
× rate
× exact application time
× soil / weather degradation history
× elapsed interval
× candidate crop susceptibility
→ CARRYOVER / PLANT-BACK
```

```text
survival pattern
× adequate application context
× repeated selection history
× bioassay / molecular evidence
→ RESISTANCE EVIDENCE STATE
```

---

# 1. ПИТАННЯ СИГНАЛУ

Machine question:

```text
For this Field, what herbicide application events are historically supported,
which canonical active ingredients and MoA groups they contained,
what selection-pressure exposure pattern can be established,
what carryover questions are currently assessable versus HOLD/UNKNOWN,
and what weed-specific resistance evidence exists independently of exposure frequency?
```

Людською мовою Signal має дозволити відповісти:

1. Який продукт реально внесли?
2. Чи product identity canonical?
3. Які ДР продукт реально містив за accepted source?
4. Чи composition complete або partial/conflicted?
5. Яка canonical AI identity кожного компонента?
6. Який canonical HRAC/MoA має кожна AI?
7. Яка версія HRAC classification використана?
8. Чи raw legacy code був `B/K3/F1/...`?
9. Як він був crosswalked?
10. Скільки application events реально було?
11. Скільки seasons було exposure до AI?
12. Скільки seasons було exposure до MoA?
13. Чи це один AI багато разів, чи різні AI одного MoA?
14. Чи є repeated selection-pressure pattern?
15. Який weed object реально був під selection?
16. Чи були survivors?
17. Чи application context був достатній, щоб говорити про resistance suspicion?
18. Чи resistance підтверджена independent method?
19. Чи можемо оцінити carryover для конкретного candidate crop?
20. Чи є exact date/rate?
21. Чи знаємо soil degradation context?
22. Чи є лише group-level fallback?
23. Що UNKNOWN/HOLD?
24. Який current consumer має право це використовувати?

---

# 2. OWNER-LOCKED BOUNDARIES — НЕ ПЕРЕВИРІШУЄМО

## 2.1 Three independent mechanics

Owner decision:

```text
REPEATED MOA EXPOSURE
CARRYOVER
RESISTANCE SUSPICION
```

— окремі mechanics.

## 2.2 Missing exact date asymmetry

Owner decision:

```text
season known
exact application date unknown
```

permits:

```text
MOA EXPOSURE MEMORY
SELECTION-PRESSURE HISTORY
```

but:

```text
CARRYOVER / PLANT-BACK
→ HOLD / UNKNOWN
```

unless a specific validated method can still resolve it without inventing timing.

## 2.3 Selection pressure ≠ resistance

Repeated MoA is causal selection pressure evidence.

It is **not resistant-population evidence by itself**.

## 2.4 UNKNOWN ≠ SAFE

Missing treatment data does not become:

```text
MOA_ROTATED
NO_CARRYOVER
NO_RESISTANCE
```

## 2.5 One lineage = one causal voice

Same application / same AI / same MoA must not generate duplicate votes inside one mechanism.

---

# 3. OWNERSHIP / BOUNDARY

## 3.1 `MEM_C` owns

```text
historical herbicide application events
product/composition provenance
canonical AI exposure
canonical MoA exposure
season-level MoA exposure
repeated-selection descriptors
carryover-readiness evidence
historical carryover observations / source labels
resistance-suspicion evidence package
confirmed resistance links
```

## 3.2 `MEM_B_WEED` owns

```text
weed identity
weed density / cover / patch
weed growth stage
post-treatment survivor observation
recurrent weed population
seedbank / propagule context
```

MEM_C may reference these facts.

It does not duplicate them.

## 3.3 `MEM_E` owns

```text
causal management response
```

Example:

```text
product failed because rate/timing/weather/application quality
```

is not an automatic MEM_C fact.

## 3.4 Current Protection Layer owns

```text
which herbicide / AI to use now
what rate
what product
current control option ranking
current resistance-management strategy
```

## 3.5 Rotation/Crop Selection owns

```text
candidate crop
plant-back / carryover decision
```

MEM_C supplies legacy evidence.

---

# 4. ACTIVE INGREDIENT — UNIT OF AGRONOMIC IDENTITY

Data Foundation decision is explicit:

> **active ingredient is the agronomic atom.**

Live migration `141_p0_active_ingredient_canonical_identity.sql` materializes the AI identity layer **before product composition is used for agronomic reasoning**.

## 4.1 Current Foundation facts

Current Data Foundation contains:

```text
372 canonical AI entities
```

assembled from two historical key spaces.

Important quality facts:

```text
310 UUID-space entities
62 NAME_ONLY entities
19 duplicate-conflict pairs
38 nodes in those pairs with identity_confidence = UNKNOWN
```

No silent merge is allowed.

## 4.2 Consequence for Field Factor

Final lineage:

```text
product event
→ product canonical ID
→ composition assertion
→ component canonical AI ID
→ AI claim / MoA claim
```

Never:

```text
brand string
→ guessed MoA
```

## 4.3 AI identity conflict

If Data Foundation says:

```text
DUPLICATE_CONFLICT
```

then MEM_C cannot silently choose the “likely” AI ID.

State:

```text
AI_IDENTITY_CONFLICT
```

Known raw component remains preserved.

---

# 5. PRODUCT ≠ ACTIVE INGREDIENT

A product is a container.

Selection/carryover truth lives at AI/MoA level.

## 5.1 Product composition as assertion

Live migration `148_p0_canonical_products_composition.sql` materializes composition for the **818 canonical product-source rows**.

It explicitly preserves:

- component role;
- concentration;
- basis/unit;
- source;
- unresolved component identity;
- conflicts.

It also excludes six products with **real intra-source composition divergence** from accepted composition facts pending adjudication.

Therefore:

```text
product identity known
```

does not guarantee:

```text
composition decision-ready
```

## 5.2 Product-composition status

Minimum:

```text
COMPOSITION_VERIFIED
COMPOSITION_PROVISIONAL
COMPOSITION_PARTIAL
COMPOSITION_CONFLICTED
COMPOSITION_UNKNOWN
```

## 5.3 One unresolved component in a mixture

Known components remain usable as known exposure.

Unknown component remains:

```text
UNKNOWN_COMPONENT
```

Do not drop whole product.

Do not invent the missing AI.

---

# 6. APPLICATION EVENT — PRIMARY HISTORICAL ATOM

Season presence is derived from applications.

## 6.1 Canonical application event

```yaml
herbicide_application_event:
  application_id:
  field_id:
  season_year:

  product_raw:
  product_id:
  product_identity_status:

  composition_ref:
  composition_status:

  application_date:
  date_origin:
  date_precision:

  rate:
  rate_unit:
  rate_origin:

  treated_geometry_ref:
  treated_area_ha:
  spatial_scope:

  crop_id:
  crop_phase:

  weather_ref:
  application_quality_ref:

  source_ref:
  value_origin:
  uncertainty:
```

## 6.2 Current source limitation

Current ГОСПОДАРСТВО-ПІЛОТ importer explicitly sets for protection applications:

```text
rate = null
date = null
phase = null
```

because the workbook does not contain those parameters.

This is **not a minor gap**.

It is a hard boundary for carryover and response attribution.

---

# 7. APPLICATION EVENT → AI EXPOSURE EVENTS

One application can generate several AI exposure events.

```yaml
ai_exposure_event:
  application_id:
  ai_id:
  component_position:
  component_identity_status:

  concentration:
  concentration_unit:
  basis:

  product_rate:
  estimated_ai_rate:
  ai_rate_unit:

  rate_derivation_status:
  evidence_refs:
```

## 7.1 No estimated AI rate without compatible basis

If:

- product rate unknown;
- concentration basis unknown;
- unit incompatible;

then:

```text
estimated_ai_rate = UNKNOWN
```

## 7.2 Composition quantity does not equal field dose

Product concentration:

```text
500 g/L
```

without application rate does not tell:

```text
g AI/ha
```

---

# 8. AI → CANONICAL MoA / HRAC

MoA identity is a versioned reference claim.

## 8.1 Current classification authority

HRAC Global now uses numeric HRAC/WSSA groups.

The current 2026 classification is versioned and should be the canonical reference for new runtime normalization.

## 8.2 Legacy crosswalk relevant to ГОСПОДАРСТВО-ПІЛОТ

Current v0.1 workbook uses:

```text
A  → 1
B  → 2
O  → 4
C1 → 5
F1 → 12
K3 → 15
F2 → 27
```

These mappings are consistent with HRAC Global legacy↔numeric classification.

## 8.3 Crosswalk itself must be versioned

```yaml
moa_crosswalk:
  raw_code:
  source_scheme:
  target_hrac_code:
  target_version:
  authority:
  evidence_ref:
  status:
```

## 8.4 MoA from AI is preferable to raw label

When canonical AI identity and authoritative AI→HRAC claim exist:

```text
AI-derived MoA
```

is the primary normalized carrier.

Raw `moaRaw` stays as source evidence.

---

# 9. LIVE PARSER CONTRACT MISMATCH — REAL IMPLEMENTATION DEFECT

`SeasonRowV1` currently documents examples:

```text
"HRAC 2"
"ALS (B)"
```

Yet live `hracCodesOf()` does:

```text
if string does not contain "HRAC"
→ return []
```

then parses numeric tokens only.

Therefore current parser cannot reliably consume legacy strings like:

```text
ALS (B)
K3
B+F1
F2
```

even though ГОСПОДАРСТВО-ПІЛОТ history contains legacy-style notation.

## 9.1 Correct v1 design

Do not repair this with a bigger regex.

Use:

```text
raw product
→ canonical composition
→ canonical AI
→ canonical AI→HRAC claim
```

Raw MoA crosswalk is fallback / reconciliation evidence.

## 9.2 Parser role after repair

A parser may normalize legacy source text into **candidate mappings**.

It is not the authority.

---

# 10. NORMALIZATION CONFLICT

Possible:

```text
raw MoA = B
AI canonical MoA = HRAC 4
```

This is not “pick whichever looks newer”.

Emit:

```text
MOA_IDENTITY_CONFLICT
```

with:

- raw source;
- AI identity source;
- MoA claim source;
- authority order;
- adjudication task.

No silent correction.

---

# 11. THREE EXPOSURE COUNTS — KEEP SEPARATE

Selection-pressure history cannot be represented by one integer.

## 11.1 Application event count

```text
applications_count
```

Example:

same AI sprayed twice in season:

```text
2
```

## 11.2 AI-season presence

```text
ai_seasons_exposed
```

Same AI twice same season:

```text
1 season
```

## 11.3 MoA-season presence

Two ALS AIs same season:

```text
HRAC 2 season presence = 1
```

## 11.4 Why separation matters

```text
2 applications in one year
```

and:

```text
1 application in each of two years
```

are different selection histories.

No collapse.

---

# 12. MIXTURES

A mixture is not one “mixed MoA point”.

## 12.1 HRAC 2 + HRAC 27 product

One application creates:

```text
AI exposure A
AI exposure B

MoA 2 exposure
MoA 27 exposure
```

## 12.2 Same-group mixture

Two different HRAC 2 AIs:

```text
2 AI exposures
1 group-level HRAC 2 lineage
```

inside selection pressure.

## 12.3 No averaging

Forbidden:

```text
HRAC 2 + 27
→ average HRAC 14.5
```

or:

```text
two mechanisms
→ diversity bonus
```

---

# 13. SELECTION PRESSURE — WHAT IT ACTUALLY MEANS

WSSA describes herbicide resistance as an evolutionary process:

- susceptible individuals are removed;
- naturally resistant individuals survive/reproduce;
- repeated herbicide use can increase resistant biotypes in the population.

Therefore repeated exposure is **selection pressure**.

It is not proof that a resistant biotype currently exists.

## 13.1 Selection-pressure event inputs

Minimum:

```text
MoA exposure
+ weed population potentially exposed
```

Higher-quality interpretation can add:

- actual weed identity;
- stage;
- survivors;
- reproduction;
- treatment spatial overlap.

## 13.2 Exposure without weed record

Repeated HRAC 2 exposure still proves:

```text
REPEATED_MOA_EXPOSURE
```

It does not prove which weed species was selected.

Weed-specific selection pressure becomes:

```text
UNKNOWN / PARTIAL
```

without MEM_B weed identity.

---

# 14. CURRENT `>=3 SEASONS` RULE — STATUS AND GOVERNANCE DEFECT

Current runtime:

```text
FF_THRESHOLDS.moaRepeat.times = 3
```

with text:

```text
“три й більше сезонів однієї групи HRAC — селекційний тиск на резистентність”
```

Current workbook also marks:

```text
Repeated 3+
```

## 14.1 What v1 may keep

`>=3 seasons` may remain as:

```text
PROVISIONAL_LOCAL
```

descriptor:

```text
REPEATED_SELECTION_PRESSURE_MARKER
```

## 14.2 What it cannot mean

It is not:

```text
resistance threshold
```

and not:

```text
universal biological cutoff
```

## 14.3 Method Registry defect

Current workbook Method Register contains:

```text
FF-M10 = Legacy HRAC normalization
```

but **does not have a dedicated Method entry for the 3-season repeated-selection threshold**.

`FF-M11` is Yield Index.

Therefore `3+` is presently a **load-bearing parameter used in calculation/output without its own method/parameter registration**.

Final v1 must create:

```text
MEMC-Mxx / PARAM.MEMC.REPEATED_MOA_SEASONS@v1
```

with:

- value;
- status `PROVISIONAL_LOCAL`;
- semantic meaning;
- non-meaning;
- applicability;
- Owner;
- replacement path.

---

# 15. NO `MOA_ROTATED → SUPPORTS`

Current runtime emits:

```text
MOA_ROTATED
state_type = CAPACITY
direction = SUPPORTS
```

when no group crosses 3 seasons.

This is rejected.

## 15.1 Why

No repeated group can mean:

- genuine diverse exposure;
- incomplete product history;
- failed MoA parsing;
- unknown AI identity;
- unrecorded applications.

Therefore correct persistent states are descriptive:

```text
NO_REPEATED_MOA_MARKER_OBSERVED_WITH_COVERAGE
MOA_HISTORY_PARTIAL
MOA_HISTORY_UNKNOWN
```

No positive `SUPPORTS`.

---

# 16. SELECTION-PRESSURE FACETS

Final persistent facets:

```text
APPLICATION_HISTORY
AI_EXPOSURE
MOA_EXPOSURE
SEASON_EXPOSURE
REPEATED_MOA_EXPOSURE
CONSECUTIVE_MOA_EXPOSURE
WEED_LINKED_SELECTION_PRESSURE
EXPOSURE_COVERAGE
```

## 16.1 Example machine shape

```yaml
selection_pressure:
  hrac_group: "2"
  exposed_seasons: [2018,2019,2020,2022,2023,2024]
  season_count: 6
  consecutive_run_max: 3

  ai_ids: []
  application_count:
  treated_area_coverage:

  weed_links: []
  parameter_ref: PARAM.MEMC.REPEATED_MOA_SEASONS@v1

  state:
    REPEATED_SELECTION_PRESSURE_MARKER

  maturity:
    PROVISIONAL_LOCAL
```

---

# 17. CONSECUTIVE VS NON-CONSECUTIVE EXPOSURE

These are separate descriptors.

```text
HRAC 2 in 2018,2019,2020
```

vs:

```text
HRAC 2 in 2018,2021,2024
```

both have 3 exposed seasons.

They do not have the same temporal pattern.

Store:

```text
season_count
max_consecutive_run
gaps_between_exposure
last_exposure_year
```

No global score.

---

# 18. AI-SPECIFIC VS GROUP-LEVEL SELECTION

## 18.1 Group-level pressure

Repeated MoA selects around a mechanism class.

## 18.2 AI-specific history

Different AIs within same MoA can matter for:

- actual field history;
- metabolism/cross-resistance evidence;
- residual chemistry;
- product efficacy.

Both are retained.

## 18.3 No “AI diversity bonus”

Changing AI within the same MoA does not automatically mean:

```text
resistance management adequate
```

Persistent memory records what happened.

Current Protection logic evaluates strategy.

---

# 19. CARRYOVER IS NOT SELECTION PRESSURE

Carryover is a **residual chemistry / crop susceptibility** mechanism.

It requires different evidence.

## 19.1 Core causal chain

```text
specific AI
× actual AI dose
× application date
× soil pH / OM / texture / moisture
× rainfall / temperature history
× degradation / sorption chemistry
× elapsed time
× candidate crop susceptibility
→ residual exposure / plant-back risk
```

## 19.2 External agronomic support

Iowa State carryover guidance shows carryover is affected by:

- herbicide chemistry;
- soil pH;
- organic matter;
- moisture/rainfall;
- application rate;
- environmental conditions;
- crop susceptibility.

High pH can materially alter persistence of specific herbicides, including some sulfonylureas.

Therefore:

```text
HRAC group
```

is not enough for exact carryover truth.

---

# 20. CARRYOVER READINESS CONTRACT

Before calculating current carryover, evaluate input readiness.

```text
AI identity
application date
application rate / AI rate
treated spatial scope
candidate crop
elapsed interval
soil method/context
historical degradation weather
residual-property model
```

## 20.1 Readiness states

```text
CARRYOVER_READY_AI_SPECIFIC
CARRYOVER_PARTIAL
CARRYOVER_GROUP_FALLBACK_ONLY
CARRYOVER_HOLD_MISSING_DATE
CARRYOVER_HOLD_MISSING_RATE
CARRYOVER_HOLD_AI_UNKNOWN
CARRYOVER_HOLD_SOIL_CONTEXT
CARRYOVER_HOLD_MODEL_UNAVAILABLE
CARRYOVER_INACTIVE_EXPIRED
UNKNOWN
```

No single numeric completeness score.

---

# 21. CURRENT ГОСПОДАРСТВО-ПІЛОТ — CARRYOVER IS NOT CALCULABLE EXACTLY

Live importer sets every pesticide application:

```text
date = null
rate = null
phase = null
```

Therefore current source can support:

```text
season-level exposure
```

but cannot support exact:

```text
AI dose
days since application
plant-back interval
```

## 21.1 Owner rule applies

```text
season known
date missing
→ selection-pressure history usable
→ carryover HOLD
```

This is the correct v0.2 behavior.

---

# 22. `carryoverRaw` — SOURCE-NATIVE LABEL ONLY

Current Field History also contains a source-native seasonal field:

```text
carryoverRaw
```

with values such as:

```text
Низький
Середній
Високий
```

But current importer/source contract does not provide:

- method;
- target AI;
- candidate crop;
- date basis;
- rate basis;
- threshold definition.

Therefore final carrier:

```text
SOURCE_NATIVE_DECLARED_CARRYOVER_LABEL
```

Maturity:

```text
PARTIAL / DECLARED
```

## 22.1 Forbidden

```text
carryoverRaw = Високий
→ hard crop BLOCK
```

without the underlying method.

## 22.2 Useful role

It can:

- trigger reconciliation;
- provide historical context;
- be compared with later AI-specific model;
- identify potential prior injury.

---

# 23. GROUP-LEVEL CARRYOVER FALLBACK

Current `hrac_crop_sensitivity.ts` contains:

```text
MOD.CARRYOVER.HRAC_CROP_SENSITIVITY
```

Status:

```text
MODELLED
class = EXPERT_MAPPING
```

It maps HRAC groups to ordinal crop sensitivity.

## 23.1 What it is

A **fallback expert mapping** based on international rotational-restriction practice.

## 23.2 What it is not

It is not:

- measured residue;
- Ukraine local trial;
- product label;
- AI-specific half-life model;
- exact plant-back interval.

## 23.3 Allowed use

When:

```text
canonical group known
AI/date/rate insufficient
```

it can say:

```text
candidate crop is potentially sensitive to this residual mechanism
```

with `MODELLED` provenance.

It cannot resolve actual residue remaining.

---

# 24. MIXTURE CARRYOVER — NONCOMPENSATORY

Current fallback correctly uses the **most restrictive relevant group**, not an average.

This is compatible with noncompensatory logic.

But final v1 must additionally preserve:

```text
which AI/group drove the restriction
which component was unresolved
```

## 24.1 Unknown component

A known benign/no-residue component does not cancel:

```text
UNKNOWN_COMPONENT
```

Unknown remains visible.

---

# 25. `NO_SOIL_RESIDUE` DOES NOT ERASE SELECTION HISTORY

Example:

```text
glyphosate / HRAC 9
```

may have:

```text
NO_SOIL_RESIDUE
```

in carryover mechanism.

But historical exposure still matters for:

```text
selection pressure / resistance history
```

Therefore:

```text
CARRYOVER INACTIVE
```

does not mean:

```text
MEM_C exposure erased
```

---

# 26. CARRYOVER EXPIRY

When the candidate planting date is safely beyond a validated restriction/model interval:

```text
current CARRYOVER mechanism = INACTIVE
```

Historical application remains persistent MEM_C evidence.

No deletion.

---

# 27. CANDIDATE TRAIT / HERBICIDE TOLERANCE

A candidate crop/hybrid may have verified tolerance to a specific herbicide system/mechanism.

This belongs Layer 2 candidate response.

It can alter:

```text
current crop susceptibility
```

It does not change:

```text
historical exposure
selection pressure
residue existence
```

Trait identity must be verified.

No inference from brand name.

---

# 28. RESISTANCE — THIRD CAUSAL WORLD

Resistance evidence is **weed-population specific**.

It is not an exposure-count field.

## 28.1 Minimum state ladder — epistemic, not severity

```text
NO_RESISTANCE_EVIDENCE
RESISTANCE_PATTERN_SUSPECTED
RESISTANCE_EXPERT_DECLARED
RESISTANCE_BIOASSAY_CONFIRMED
RESISTANCE_GENETIC_CONFIRMED
RESISTANCE_EVIDENCE_CONFLICTED
UNKNOWN
```

Important:

```text
NO_RESISTANCE_EVIDENCE
≠ SUSCEPTIBLE
≠ SAFE
```

---

# 29. RESISTANCE SUSPICION INPUTS

Signal 13 established:

```text
POST_TREATMENT_SURVIVAL_OBSERVED
```

as a weed-memory fact.

MEM_C may combine it with:

```text
weed canonical identity
weed stage
AI / MoA exposure
rate
application date
weather
application quality
expected spectrum
spatial survivor pattern
repeat across events
```

Only then may a named mechanism produce:

```text
RESISTANCE_PATTERN_SUSPECTED
```

## 29.1 Missing application context

If rate/date/weather/application quality absent:

```text
survival = observed
cause = unresolved
```

Resistance suspicion may remain weak/partial or HOLD.

Do not fill the gaps with repeated-MoA count.

---

# 30. RESISTANCE CONFIRMATION

Confirmation requires an independent evidence method.

Possible:

```text
bioassay / dose-response
molecular/genetic marker
validated diagnostic test
accepted external laboratory
```

## 30.1 Confirmation carrier

```yaml
resistance_evidence:
  weed_id:
  field_id:
  population_sample_ref:

  tested_ai_id:
  tested_hrac_group:

  evidence_kind:
    BIOASSAY
    DOSE_RESPONSE
    GENETIC
    MOLECULAR
    EXPERT_DECLARATION

  result:
  method_ref:
  lab_or_author:
  sampled_at:
  source_ref:
  uncertainty:
```

## 30.2 Expert declaration

Owner-approved:

```text
RESISTANCE_EXPERT_DECLARED
```

is separate from confirmed assay.

---

# 31. CONFIRMED RESISTANCE SCOPE

Confirmed resistance must say:

```text
which weed population
which AI
which MoA
which mechanism
which sample
which test
which date
```

## 31.1 No blanket product conclusion

```text
resistant to HRAC 2
```

does not automatically mean:

```text
every herbicide product ineffective
```

because:

- product may contain additional effective MoA;
- resistance may be AI-specific / target-site pattern;
- cross-resistance may be incomplete;
- product spectrum/context differs.

Current Protection Comparator evaluates each harmful object via active ingredients.

---

# 32. CROSS-RESISTANCE ≠ INFERRED AUTOMATICALLY

Cross-resistance can exist.

But it needs evidence.

Do not infer:

```text
resistance to one ALS AI
→ resistance to every HRAC 2 AI
```

unless:

- test;
- known mechanism;
- accepted cross-resistance claim

supports it.

Carrier:

```text
CROSS_RESISTANCE_CONFIRMED
CROSS_RESISTANCE_SUSPECTED
UNKNOWN
```

---

# 33. MULTIPLE RESISTANCE

Resistance to multiple MoA groups is a separate population state.

It is not:

```text
count of repeated groups
```

Need independent evidence per resistance relation.

No hidden:

```text
2 resistant groups = 2 points
```

---

# 34. EXPOSURE COVERAGE

“No exposure recorded” can only be interpreted relative to history coverage.

## 34.1 Coverage questions

For each season:

- was protection history present?
- product names complete?
- composition join complete?
- AI identity complete?
- MoA mapping complete?
- application events complete?
- spatial treatment coverage known?

## 34.2 Coverage states

```text
APPLICATION_HISTORY_COMPLETE
APPLICATION_HISTORY_PARTIAL
PRODUCT_IDENTITY_PARTIAL
COMPOSITION_PARTIAL
AI_IDENTITY_PARTIAL
MOA_MAPPING_PARTIAL
APPLICATION_TIMING_UNKNOWN
SPATIAL_SCOPE_UNKNOWN
```

## 34.3 No negative safety inference

Missing application row does not prove no herbicide used.

---

# 35. SPATIAL SCOPE

Herbicide exposure may not cover the whole field.

Possible:

```text
WHOLE_FIELD
ZONE
PATCH
HEADLAND
EDGE
SPOT_TREATMENT
UNKNOWN
```

## 35.1 Selection pressure

A 5-ha patch treatment in a 200-ha field is not whole-field exposure.

## 35.2 Carryover

Candidate crop risk can be spatially localized.

## 35.3 Resistance

Survivor patch should preserve geometry.

No whole-field promotion without evidence.

---

# 36. FIELD SPLIT / MERGE

## 36.1 Split

Whole-field historical application can be inherited by child fields as:

```text
LINEAGE_INHERITED_APPLICATION
```

if parent spatial coverage truly included both.

## 36.2 Zonal application

Only geometrically overlapping child inherits the measured exposure.

## 36.3 Merge

Application histories of parent fields remain attributable.

No averaged HRAC state.

---

# 37. SHARED LINEAGE / DOUBLE COUNTING

This Signal is especially vulnerable to duplicate causal voices.

## 37.1 Product → AI → MoA

One application is one causal exposure event.

Do not count:

```text
product exposure
+
AI exposure
+
MoA exposure
```

as three selection-pressure votes.

Product/AI/MoA are hierarchy levels.

## 37.2 Two AI same MoA

Two AI records remain.

Group-level selection mechanism gets one MoA lineage for the event/season.

## 37.3 Repeated MoA + resistance suspicion

Repeated exposure is evidence feeding resistance-suspicion mechanism.

Do not issue:

```text
selection-pressure penalty
+
same selection evidence again inside resistance penalty
```

unless tasks are causally distinct and arbitration allows them.

## 37.4 MEM_B survivor + MEM_C resistance suspicion

Survival is evidence carrier.

Suspicion is derived causal interpretation.

One resistance mechanism.

## 37.5 Carryover and selection pressure

The **same application may legitimately feed both**, because:

- selection = evolutionary population process;
- carryover = residual chemistry.

These are distinct mechanisms.

Within each mechanism, however, no duplication.

## 37.6 Soil pH / OM and carryover model

If carryover model already consumes pH/OM/weather:

do not add:

```text
model output
+
pH penalty
+
dry-weather penalty
```

as independent carryover votes.

---

# 38. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

## 38.1 `WEED_SELECTION_PRESSURE_HISTORY`

Inputs:

```text
canonical MoA exposures
+ weed population relevance
+ exposure timing/spatial overlap
+ survivor/reproduction evidence
```

Output:

contextual tension / scouting / Protection relevance.

## 38.2 `RESISTANCE_SUSPICION`

Inputs:

```text
selection history
+ same weed survival
+ adequate treatment context
+ repeat pattern
```

## 38.3 `RESISTANCE_CONFIRMED_CONSTRAINT`

Inputs:

```text
confirmed resistance relation
+ current weed
+ current candidate AI/MoA
```

Can strongly constrain a current Protection option.

## 38.4 `CARRYOVER_PLANTBACK`

Inputs:

```text
last relevant AI application
+ date/rate
+ degradation context
+ candidate crop
+ elapsed time
+ candidate trait
```

Can be a hard gate when supported by a valid plant-back restriction/contract.

## 38.5 `CARRYOVER_GROUP_FALLBACK`

Inputs:

```text
HRAC group
+ MODELLED expert sensitivity mapping
+ candidate crop
```

Produces provisional tension/readiness.

No hard BLOCK by default from proxy fallback.

---

# 39. 7-LEVEL FORCE MAPPING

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

## 39.1 Persistent MEM_C does not carry universal Force

Wrong:

```text
HRAC 2 used 6 seasons
→ STRONG
```

Correct:

```text
6-season exposure
→ persistent descriptor
```

Current mechanism interprets it.

## 39.2 Confirmed resistance

For a current herbicide mechanism that relies on a confirmed ineffective AI/MoA:

```text
EXTREME / BLOCK
```

can be legitimate **for that option**.

It is not a whole-crop/whole-field block.

## 39.3 Carryover

Verified legal/physical plant-back restriction can be:

```text
BLOCK
```

for the affected candidate.

Group fallback / incomplete model cannot hard-BLOCK by default.

---

# 40. METHOD / PARAMETER REGISTRY

Final Signal 14 requires explicit entries.

Recommended minimum:

```text
MEMC-M01  application-event identity
MEMC-M02  product identity
MEMC-M03  product-composition resolution
MEMC-M04  active-ingredient identity
MEMC-M05  AI identity conflict
MEMC-M06  AI→HRAC claim
MEMC-M07  HRAC classification version
MEMC-M08  legacy→numeric HRAC crosswalk
MEMC-M09  raw-MoA conflict reconciliation
MEMC-M10  AI exposure event
MEMC-M11  application count
MEMC-M12  AI-season presence
MEMC-M13  MoA-season presence
MEMC-M14  consecutive-exposure run
MEMC-M15  repeated-selection marker
MEMC-M16  selection-pressure maturity
MEMC-M17  exposure coverage
MEMC-M18  treated spatial scope
MEMC-M19  carryover input readiness
MEMC-M20  AI-specific carryover model
MEMC-M21  group-level carryover fallback
MEMC-M22  source-native carryover label
MEMC-M23  plant-back interval
MEMC-M24  candidate sensitivity
MEMC-M25  carryover expiry
MEMC-M26  weed-survivor link
MEMC-M27  resistance suspicion
MEMC-M28  expert-declared resistance
MEMC-M29  bioassay resistance
MEMC-M30  genetic/molecular resistance
MEMC-M31  cross-resistance relation
MEMC-M32  split/merge lineage
MEMC-M33  local calibration
MEMC-M34  Data Gap routing
```

## 40.1 Required new explicit parameter

```text
PARAM.MEMC.REPEATED_MOA_SEASONS@v1
value = 3
status = PROVISIONAL_LOCAL
```

Meaning:

> descriptive project marker for repeated seasonal MoA exposure.

Does not mean:

- resistance exists;
- resistance likely above a universal probability;
- current treatment ineffective.

---

# 41. CURRENT HRAC CROSSWALK STATUS

Current workbook `FF-M10`:

```text
A→1
B→2
O→4
C1→5
F1→12
K3→15
F2→27
```

Class:

```text
MODELLED_NORMALIZATION
```

Limit:

```text
Foundation join pending
```

Final v1 should upgrade source authority to:

```text
HRAC Global classification@version
```

but still retain:

```text
raw legacy label
```

for replay.

---

# 42. LOCAL CALIBRATION

## 42.1 What can be calibrated

- selection-pattern relevance for local weed populations;
- survival-pattern predictive value for resistance;
- local carryover expression under soils/weather;
- AI degradation model;
- spatial survivor patterns;
- historical source quality.

## 42.2 What cannot be calibrated from correlation alone

```text
HRAC 2 used often
+
weed present
```

does not prove resistance.

## 42.3 Local carryover observations

A repeated field history of injury after a given AI/context can improve local model.

But causal attribution requires:

- susceptible crop;
- alternative causes considered;
- timing;
- spatial overlap;
- residual/soil evidence where possible.

## 42.4 Lifecycle

```text
REFERENCE / MODEL
→ local evidence
→ calibration proposal
→ validation
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

---

# 43. RECALCULATION TRIGGERS

Persistent MEM_C recalculates on:

- new herbicide application evidence;
- product identity repair;
- product-composition adjudication;
- AI identity repair;
- AI→MoA claim version;
- HRAC classification version;
- legacy crosswalk version;
- application date recovered;
- application rate recovered;
- spatial treatment geometry recovered;
- MEM_B post-treatment survival link;
- resistance declaration;
- bioassay/genetic result;
- carryover observation;
- field split/merge;
- source correction/adjudication;
- local calibration.

## 43.1 Current weather does NOT rewrite MEM_C

Current weather may alter:

```text
carryover activation / degradation model
current Protection strategy
```

Persistent exposure remains unchanged.

---

# 44. DATA GAPS / DATA OWNERS

## `DG-MEMC-01 · CANONICAL PRODUCT JOIN`

Current history still has unmatched/partial product IDs.

Data Owner:

```text
Data Foundation / Protection History
```

## `DG-MEMC-02 · PRODUCT COMPOSITION CONFLICT`

Some canonical product compositions remain conflicted/unresolved in Foundation.

No invented component.

## `DG-MEMC-03 · AI IDENTITY`

Current legacy source still contains unmatched ingredients.

Current all-protection importer quality includes a small unresolved ingredient set.

## `DG-MEMC-04 · AI→HRAC AUTHORITY`

Need accepted AI→current HRAC claim binding.

## `DG-MEMC-05 · LEGACY CROSSWALK`

Need versioned old-code→numeric HRAC normalization.

## `DG-MEMC-06 · APPLICATION DATE`

Current importer:

```text
date = null
```

for applications.

Priority:

```text
P0 for carryover
```

## `DG-MEMC-07 · APPLICATION RATE`

Current importer:

```text
rate = null
```

Priority:

```text
P0 for AI-dose carryover / response attribution
```

## `DG-MEMC-08 · APPLICATION PHASE`

Current importer:

```text
phase = null
```

Important for response/resistance attribution.

## `DG-MEMC-09 · TREATED GEOMETRY`

Current history largely acts as whole-field application context without explicit geometry.

## `DG-MEMC-10 · REPEATED-MOA PARAMETER GOVERNANCE`

The current `3+ seasons` rule is used but lacks a dedicated Method Registry row.

## `DG-MEMC-11 · CARRYOVER RAW SEMANTICS`

Need source method behind:

```text
Низький / Середній / Високий
```

## `DG-MEMC-12 · AI RESIDUAL PARAMETERS`

Need AI-specific:

- persistence;
- degradation conditions;
- plant-back evidence;
- applicability.

## `DG-MEMC-13 · HISTORICAL WEATHER DEGRADATION INPUT`

Needed only for AI-specific carryover models that require it.

## `DG-MEMC-14 · WEED SURVIVAL LINK`

Need application→weed-survival event linkage from Signal 13.

## `DG-MEMC-15 · RESISTANCE EVIDENCE REGISTRY`

Need explicit:

- field/population;
- weed;
- AI/MoA;
- assay;
- source;
- date.

## Data Owners

```text
Product/AI identity:
  Data Foundation

Historical application:
  Field History / Protection History

Weed survival:
  MEM_B_WEED / Scouting

Resistance evidence:
  Protection Research / laboratory / Owner-reviewed external evidence

Carryover parameters:
  Method/Parameter Registry + Research

Current candidate interpretation:
  Rotation / Crop Selection / Protection Layer
```

---

# 45. ГОСПОДАРСТВО-ПІЛОТ v0.1 — EXACT BASELINE RECOMPUTED

Current workbook `Protection_Memory` contains exactly:

```text
131 field × HRAC rows
21 fields
7 normalized HRAC groups
```

Groups:

```text
1
2
4
5
12
15
27
```

## 45.1 Field prevalence by HRAC group

```text
HRAC 2  → 21/21 fields
HRAC 4  → 21/21
HRAC 15 → 20/21
HRAC 1  → 19/21
HRAC 27 → 18/21
HRAC 12 → 17/21
HRAC 5  → 15/21
```

## 45.2 Total field-season exposure presences

```text
HRAC 2  → 120
HRAC 15 → 56
HRAC 4  → 48
HRAC 1  → 41
HRAC 12 → 30
HRAC 27 → 29
HRAC 5  → 18
```

These are **season-presence descriptors**, not application counts and not AI-dose totals.

## 45.3 Current 3+ repeated marker

Rows marked repeated:

```text
48 / 131
```

by group:

```text
HRAC 2  → 21 fields
HRAC 15 → 11
HRAC 4  → 7
HRAC 1  → 6
HRAC 12 → 3
HRAC 5  → 0
HRAC 27 → 0
```

## 45.4 Critical finding

**All 21 ГОСПОДАРСТВО-ПІЛОТ fields have HRAC 2 in ≥3 seasons.**

Therefore under current v0.1 descriptor:

```text
21/21
→ repeated HRAC 2 selection-pressure marker
```

This is a major historical exposure pattern.

It is **not** evidence that all 21 fields have ALS-resistant weeds.

## 45.5 Number of repeated groups per field

```text
1 repeated group → 2 fields
2 repeated groups → 13 fields
3 repeated groups → 4 fields
4 repeated groups → 2 fields
```

No field has zero repeated group under the current 3+ marker.

Again:

```text
not a field score
```

---

# 46. STRONG ГОСПОДАРСТВО-ПІЛОТ EXAMPLES

## HRAC 2

Examples:

```text
cf09 → 8/8 seasons
cf20 → 8/8
cf02 → 7/8
cf03 → 7/8
cf14 → 7/8
```

This makes HRAC 2 the dominant normalized legacy exposure in current workbook.

## 46.1 What this proves

```text
under v0.1 normalization,
repeated HRAC 2 seasonal exposure is widespread
```

## 46.2 What it does not prove

- exact ALS AI exposure is fully reconciled;
- exact number of applications;
- exact AI dose;
- weed was exposed each application;
- survivor occurred;
- resistance exists;
- carryover existed.

---

# 47. ГОСПОДАРСТВО-ПІЛОТ v0.1 PROVENANCE

Current Protection Memory marks:

```text
MODELLED_NORMALIZATION_FROM_RAW_MOA__FOUNDATION_JOIN_PENDING
```

Signal Detail says:

```text
marker is pressure, not resistance/carryover proof
```

This is correct and should be preserved.

## 47.1 Current Data Gap

Every field currently has:

```text
Canonical product/component/MoA join incomplete
```

with task:

```text
Join product→components→HRAC from Foundation; preserve use dates
```

This Data Gap remains real after Data Foundation P0 work until consumer binding is actually performed.

---

# 48. ГОСПОДАРСТВО-ПІЛОТ v0.1 → v0.2 EXPECTED DELTA

v0.1 currently produces one field-level state:

```text
REPEATED_MOA_EXPOSURE_RECORDED
```

plus HRAC-year dictionaries.

v0.2 should emit **parallel facets**:

```text
APPLICATION_HISTORY
PRODUCT_IDENTITY_READINESS
COMPOSITION_READINESS

AI_EXPOSURE
MOA_EXPOSURE
SEASON_EXPOSURE
REPEATED_SELECTION_PRESSURE

CARRYOVER_READINESS
SOURCE_NATIVE_CARRYOVER_LABEL

RESISTANCE_EVIDENCE
WEED_SURVIVAL_LINK_READINESS

UNKNOWN / DATA GAPS
```

## 48.1 v0.2 must NOT fabricate

Current source cannot supply:

```text
exact application date
exact rate
AI dose/ha
weed stage at application
application weather
treated geometry
```

Therefore:

```text
selection history can improve
carryover must largely remain HOLD
resistance must remain UNKNOWN unless independent evidence exists
```

---

# 49. LIVE IMPLEMENTATION DELTA

## 49.1 Current runtime input is too shallow

`SeasonRowV1` contains:

```text
herbicideMoa: string[]
```

but not:

- product;
- canonical AI;
- application event;
- rate;
- date;
- spatial scope;
- weed link;
- resistance evidence.

This is insufficient for final MEM_C.

## 49.2 Current runtime algorithm

```text
for each season:
  parse raw herbicideMoa strings
  count each HRAC code max once per season

if group season count >= 3:
  MOA_SELECTION_PRESSURE
else:
  MOA_ROTATED
```

## 49.3 Current runtime defects

### D1 — `MOA_ROTATED → SUPPORTS`

Rejected.

### D2 — selection + carryover conflated in causal line

Rejected.

### D3 — parser mismatch

Legacy labels may not be recognized by current numeric-`HRAC` parser.

### D4 — product composition bypassed

No canonical Foundation composition binding.

### D5 — AI identity absent

### D6 — application count absent

### D7 — date/rate absent

### D8 — carryover cannot be honestly computed

### D9 — resistance evidence absent

### D10 — weed-specific link absent

### D11 — no spatial scope

### D12 — no exposure coverage semantics

### D13 — hidden/load-bearing `3+` parameter not separately registered

### D14 — no parallel facets

---

# 50. REQUIRED RUNTIME INPUT SHAPE

Conceptual minimum:

```yaml
FieldProtectionLegacyInputV1:
  application_events: []

  product_identity_refs: []
  product_composition_refs: []

  ai_identity_refs: []
  ai_moa_refs: []

  weed_survival_refs: []
  resistance_evidence_refs: []

  source_native_carryover_labels: []

  field_lineage:
  evidence_snapshot_hash:
```

## 50.1 Signal output shape

```yaml
MEM_C_HERBICIDE_MOA_LEGACY:
  application_history:
  ai_exposure:
  moa_exposure:
  selection_pressure:

  carryover_readiness:
  carryover_evidence:

  resistance_evidence:

  shared_lineage:
  provenance:
  uncertainty:
  data_gaps:
  lifecycle:
```

No one `state_code` should erase the facets.

---

# 51. GOLDEN CASES

## GC-MEMC01 · same HRAC group five seasons

```text
HRAC 2 in 5 seasons
```

Expected:

```text
REPEATED_SELECTION_PRESSURE_MARKER
```

Resistance:

```text
UNKNOWN / NOT PROVEN
```

---

## GC-MEMC02 · same AI twice in one season

Expected:

```text
application event count = 2
AI event count = 2
AI season presence = 1
MoA season presence = 1
```

No event loss.

---

## GC-MEMC03 · two different ALS AIs same season

Expected:

```text
2 AI exposures
1 HRAC 2 season presence
```

One group-selection lineage.

---

## GC-MEMC04 · mixture HRAC 2 + HRAC 27

Expected:

```text
two MoA exposure branches
```

No averaging.

---

## GC-MEMC05 · two AIs same HRAC in mixture

Expected:

```text
both AI facts retained
group-level exposure not double-counted
```

---

## GC-MEMC06 · product identity known, one component unresolved

Expected:

```text
known AI exposures preserved
unknown component preserved
composition = PARTIAL
```

No invented AI.

---

## GC-MEMC07 · product composition conflicted

Expected:

```text
COMPOSITION_CONFLICTED
```

No exposure derived from a preferred source until adjudicated, except source-scoped alternatives retained.

---

## GC-MEMC08 · AI duplicate conflict in Foundation

Expected:

```text
AI_IDENTITY_CONFLICT
```

No silent UUID choice.

---

## GC-MEMC09 · legacy B

Input:

```text
B / ALS(B)
```

Expected:

```text
raw preserved
canonical HRAC 2 through versioned HRAC mapping
```

---

## GC-MEMC10 · legacy K3

Expected:

```text
canonical HRAC 15
```

---

## GC-MEMC11 · legacy F1

Expected:

```text
canonical HRAC 12
```

---

## GC-MEMC12 · legacy F2

Expected:

```text
canonical HRAC 27
```

---

## GC-MEMC13 · unknown legacy code

Expected:

```text
MOA_UNKNOWN
Data Gap
```

No regex guess.

---

## GC-MEMC14 · raw MoA conflicts with canonical AI→MoA

Expected:

```text
MOA_IDENTITY_CONFLICT
```

Both evidence paths retained.

---

## GC-MEMC15 · season known, exact date missing

Expected:

```text
season exposure usable
selection-pressure usable
carryover = HOLD_MISSING_DATE
```

---

## GC-MEMC16 · exact date known, rate missing

Expected:

```text
carryover readiness PARTIAL/HOLD
```

according to AI-specific method.

No invented default dose.

---

## GC-MEMC17 · rate known, date missing

Same:

```text
selection usable
carryover HOLD
```

---

## GC-MEMC18 · HRAC known, AI unknown

Expected:

```text
group-level exposure provisional
AI-specific carryover unavailable
```

---

## GC-MEMC19 · AI known, product unknown

If application evidence identifies AI directly:

```text
AI exposure usable
product remains UNKNOWN
```

Product is not required when AI truth is directly evidenced.

---

## GC-MEMC20 · different brands, same AI/MoA

Expected:

```text
selection continuity
```

Brand change does not create MoA rotation.

---

## GC-MEMC21 · different AIs, same HRAC

Expected:

```text
AI diversity observed
same MoA selection lineage
```

No “rotation bonus”.

---

## GC-MEMC22 · different HRAC groups across seasons

Expected descriptive exposure history.

No `MOA_ROTATED → SUPPORTS`.

---

## GC-MEMC23 · no repeated group, complete history

Expected:

```text
NO_REPEATED_MOA_MARKER_OBSERVED_WITH_COVERAGE
```

Neutral.

---

## GC-MEMC24 · no repeated group, partial history

Expected:

```text
MOA_HISTORY_PARTIAL
```

Not safe.

---

## GC-MEMC25 · group repeated non-consecutively

Expected:

```text
season_count
max_consecutive_run
gaps
```

No collapse to same pattern as consecutive exposure.

---

## GC-MEMC26 · group repeated three consecutive seasons

Expected:

```text
3-season marker
max_run = 3
```

Still no resistance proof.

---

## GC-MEMC27 · repeated exposure, no weed observations

Expected:

```text
selection exposure exists
weed-specific resistance evidence UNKNOWN
```

---

## GC-MEMC28 · weed recurrent, no herbicide history

Expected:

```text
MEM_B recurrence
MEM_C exposure UNKNOWN
```

No resistance inference.

---

## GC-MEMC29 · one post-treatment survivor

Expected:

```text
MEM_B survival observation
MEM_C resistance = NOT PROVEN
```

---

## GC-MEMC30 · survivor but rate unknown

Expected:

```text
cause unresolved
```

No strong resistance suspicion solely from repeated MoA.

---

## GC-MEMC31 · survivor but weed stage too advanced

Expected:

```text
survival retained
stage/timing alternative cause visible
```

Resistance not promoted automatically.

---

## GC-MEMC32 · survivor after drought / poor uptake context

Same: alternative cause remains.

---

## GC-MEMC33 · same species survivors repeatedly + same MoA + adequate context

Expected:

```text
RESISTANCE_PATTERN_SUSPECTED
```

Not confirmed.

---

## GC-MEMC34 · Owner/expert declares suspected resistance

Expected:

```text
RESISTANCE_EXPERT_DECLARED
```

with source/review date.

Not bioassay-confirmed.

---

## GC-MEMC35 · bioassay confirms

Expected:

```text
RESISTANCE_BIOASSAY_CONFIRMED
```

with sample/method.

---

## GC-MEMC36 · genetic marker confirms

Expected:

```text
RESISTANCE_GENETIC_CONFIRMED
```

scope explicit.

---

## GC-MEMC37 · one HRAC 2 AI confirmed resistant

Expected:

specific resistance relation.

No automatic all-ALS cross-resistance unless evidence supports it.

---

## GC-MEMC38 · cross-resistance independently confirmed

Expected:

```text
CROSS_RESISTANCE_CONFIRMED
```

with defined AI/MoA scope.

---

## GC-MEMC39 · resistance confirmed for weed A

Weed B on same field:

```text
RESISTANCE UNKNOWN
```

No species transfer.

---

## GC-MEMC40 · repeated HRAC 2 on all 21 ГОСПОДАРСТВО-ПІЛОТ fields

Expected:

```text
selection marker on all 21
```

Never:

```text
all fields ALS-resistant
```

---

## GC-MEMC41 · current `3+` parameter

Expected:

explicit parameter ref:

```text
PROVISIONAL_LOCAL@version
```

not hidden code constant only.

---

## GC-MEMC42 · application count vs season count

Four applications in one season:

```text
applications = 4
season presence = 1
```

No season count inflation.

---

## GC-MEMC43 · partial-field application

Expected spatial exposure only on treated geometry.

No whole-field selection/carryover promotion.

---

## GC-MEMC44 · field split after zonal application

Only overlapping child inherits measured application.

---

## GC-MEMC45 · field split after true whole-field application

Children inherit lineage-qualified history.

Not new independent applications.

---

## GC-MEMC46 · field merge

Both parent exposure histories preserved.

No averaged HRAC score.

---

## GC-MEMC47 · current carryoverRaw = High

No method.

Expected:

```text
SOURCE_NATIVE_DECLARED_CARRYOVER_LABEL
```

No hard gate.

---

## GC-MEMC48 · exact AI/date/rate + validated plant-back restriction

Expected:

current carryover mechanism may produce a real Gate/BLOCK if candidate violates restriction.

---

## GC-MEMC49 · exact AI but soil degradation context missing

If model requires soil context:

```text
HOLD / UNKNOWN
```

not default average soil.

---

## GC-MEMC50 · dry historical season

If AI-specific model uses moisture/rain:

historical weather may strengthen carryover risk.

Do not rewrite exposure.

---

## GC-MEMC51 · high pH soil relevant AI

If authoritative AI model says pH affects persistence:

pH enters carryover mechanism.

No generic “high pH = carryover” signal.

---

## GC-MEMC52 · carryover restriction expired

Expected:

```text
historical exposure remains
current CARRYOVER = INACTIVE
```

---

## GC-MEMC53 · HRAC 9 no-soil-residue fallback

Expected:

```text
carryover may be INACTIVE
selection history remains
```

---

## GC-MEMC54 · candidate verified herbicide-tolerant trait

May alter candidate sensitivity for relevant mechanism.

Does not erase residual chemistry or historical selection.

---

## GC-MEMC55 · candidate trait unknown

Do not assume tolerance.

---

## GC-MEMC56 · modelled group-level carryover only

Expected:

```text
MODELLED / PROVISIONAL
```

No hard BLOCK by default.

---

## GC-MEMC57 · exact AI model + group fallback both available

AI-specific higher-authority method drives.

Group fallback is provenance/context, not second vote.

---

## GC-MEMC58 · modelled carryover already uses pH/rain

No pH + rain + model triple penalty.

One lineage.

---

## GC-MEMC59 · product + AI + HRAC all exposed

One exposure hierarchy.

No three votes.

---

## GC-MEMC60 · post-treatment survival + resistance suspicion

Survival is evidence feeding suspicion.

No double penalty.

---

## GC-MEMC61 · repeated MoA + resistance suspicion

Same selection evidence cannot be counted twice in one resistance task.

---

## GC-MEMC62 · selection pressure + carryover from same application

Allowed as two causal mechanisms:

```text
evolutionary selection
residual chemistry
```

No conflict.

---

## GC-MEMC63 · commercial product unavailable

No effect on persistent MEM_C or agronomic resistance/carryover truth.

Commerce firewall preserved.

---

## GC-MEMC64 · cheaper alternative product

Cannot alter which AI/MoA legacy exists.

---

## GC-MEMC65 · no hidden Protection Legacy score

Acceptance rejects:

```text
MoA repeats
+ carryover
+ resistance
→ LEGACY SCORE
```

---

# 52. SOURCE / AUTHORITY NOTES

## `SRC-HRAC-GLOBAL-2026`

**HRAC Global — 2026 Herbicide MoA Classification**

Use:

- current numeric HRAC/WSSA group identity;
- active ingredient ↔ MoA classification;
- versioning.

Official classification lookup:

```text
https://hracglobal.com/tools/classification-lookup
```

2026 classification page:

```text
https://hracglobal.com/tools/2026-hrac-global-herbicide-moa-classification
```

## `SRC-HRAC-LEGACY-CROSSWALK`

HRAC legacy→numeric classification establishes, among others:

```text
A  → 1
B  → 2
O  → 4
C1/C2 → 5
F1 → 12
K3 → 15
F2 → 27
```

Use as external authority for crosswalk.

## `SRC-WSSA-RESISTANCE`

Weed Science Society of America:

```text
https://wssa.net/projects/herbicide-resistance/
```

Use:

- resistance as evolutionary population outcome;
- repeated use creates selection;
- resistant biotypes survive doses normally effective on the species.

Do not convert that into a 3-season universal resistance threshold.

## `SRC-ISU-CARRYOVER`

Iowa State Extension carryover resources.

Use:

- carryover depends on herbicide chemistry, rate, soil pH/OM, moisture/rainfall, temperature/environment and candidate crop;
- specific herbicides respond differently to soil chemistry;
- plant-back is a contextual residual mechanism.

Example:

```text
https://crops.extension.iastate.edu/post/herbicide-carryover-spring
```

## `SRC-DF-AI-141`

Live migration:

```text
supabase/migrations/141_p0_active_ingredient_canonical_identity.sql
```

Authority role:

- canonical AI identity;
- duplicate conflicts;
- no silent merge.

## `SRC-DF-PRODUCT-COMPOSITION-148`

Live migration:

```text
supabase/migrations/148_p0_canonical_products_composition.sql
```

Authority role:

- product→component assertions;
- source/version;
- concentration/basis;
- composition conflicts;
- unresolved component identity.

---

# 53. ACCEPTANCE VERDICT

`MEM_C_HERBICIDE_MOA_LEGACY` final v1 is accepted as a **multi-facet Protection-Legacy memory signal** provided implementation respects all of the following:

1. `EXPOSURE / SELECTION`, `CARRYOVER`, `RESISTANCE` are separate mechanisms.
2. Product is not the agronomic truth unit.
3. Active ingredient is the primary agronomic component identity.
4. Product composition is an assertion with provenance.
5. Composition conflict is not silently resolved.
6. Partial composition preserves known components and unknowns.
7. AI identity conflicts remain conflicts.
8. Application event is the primary historical event atom.
9. Same application can expose multiple AIs.
10. Mixtures retain all AI/MoA components.
11. Same-group components do not double-count group selection.
12. Application count and season presence remain separate.
13. AI-season and MoA-season presence remain separate.
14. Legacy HRAC labels are preserved.
15. Legacy→numeric crosswalk is versioned.
16. HRAC 2026 / accepted classification is the target reference.
17. Current regex parser is not the authority.
18. Raw MoA vs AI-derived MoA conflict is explicit.
19. Repeated MoA exposure is selection-pressure evidence.
20. Repeated exposure is not resistance proof.
21. `>=3 seasons` is only a `PROVISIONAL_LOCAL` repeated marker.
22. `>=3 seasons` gets its own explicit Method/Parameter Registry entry.
23. `MOA_ROTATED → SUPPORTS` is forbidden.
24. No repeated marker does not mean resistance safety.
25. Exposure-history coverage is explicit.
26. Weed-specific selection requires MEM_B weed linkage when available.
27. Missing exact date does not block season-level selection memory.
28. Missing exact date blocks honest exact carryover.
29. Missing rate remains UNKNOWN for dose-dependent carryover.
30. Carryover is AI/date/rate/soil/weather/elapsed-time/candidate specific.
31. HRAC group alone is insufficient for exact carryover.
32. Current HRAC crop-sensitivity table remains MODELLED/EXPERT fallback.
33. Group fallback does not masquerade as measured residue.
34. Source `carryoverRaw` stays source-native/declared until method proven.
35. `carryoverRaw=High` alone cannot hard-BLOCK.
36. Expired carryover does not erase historical exposure.
37. `NO_SOIL_RESIDUE` carryover does not erase selection history.
38. Candidate herbicide tolerance is Layer-2 candidate response.
39. Resistance evidence is weed-population specific.
40. Post-treatment survival is not resistance by itself.
41. Treatment context is required for strong resistance suspicion.
42. Expert declaration is separate from assay confirmation.
43. Bioassay/genetic confirmation is separately represented.
44. Confirmed resistance is scoped to weed/AI/MoA/test.
45. Cross-resistance is not inferred automatically.
46. Multiple resistance requires separate evidence.
47. Same application hierarchy cannot vote three times as product+AI+MoA.
48. MEM_B survivor + MEM_C suspicion is one resistance lineage.
49. Repeated MoA evidence cannot be counted again inside the same resistance mechanism.
50. Carryover model inputs cannot double-vote with model output.
51. Selection and carryover may legitimately coexist because they are different causal mechanisms.
52. Spatial treatment scope is preserved.
53. Field split/merge preserves application lineage.
54. No aggregate Protection-Legacy score.
55. No severity→integer summation.
56. Commercial price/availability cannot change agronomic legacy truth.
57. ГОСПОДАРСТВО-ПІЛОТ 21/21 repeated HRAC 2 is treated as selection marker only.
58. Current ГОСПОДАРСТВО-ПІЛОТ missing date/rate means carryover remains largely HOLD.
59. All known AI/composition/HRAC identity conflicts remain visible.
60. Final runtime emits the signal even when one or more facets are UNKNOWN.

---

# 54. WHAT SIGNAL 14 NOW MAKES MACHINE-DECIDABLE

After implementation, code must be able to say:

```text
This Field has documented herbicide exposure.

These exact canonical active ingredients are known.
These components are unresolved.
These canonical HRAC groups were exposed in these seasons.

HRAC 2 repeats under PROVISIONAL_LOCAL marker.
That is selection pressure — not resistance.

For weed X:
survivor evidence exists / does not exist / is unknown.

Resistance:
suspected / expert-declared / bioassay-confirmed / genetic-confirmed / unknown.

Carryover:
AI-specific ready / group fallback only / HOLD missing date / HOLD missing rate / inactive expired.

No product-brand, raw legacy code, or missing record was allowed to become agronomic truth silently.
```

It must never collapse that into:

```text
“Protection legacy = bad”
```

or:

```text
“ALS resistance = high”
```

without the required evidence.

---

# 55. NEXT SIGNAL

Після Owner review:

# `SIGNAL 15 · MEM_D_YIELD_PERFORMANCE`

This is the mathematically heaviest remaining Field Factor signal.

Its central question:

> **What can actual historical yield observations prove about this Field relative to valid reference sets, crop/context and uncertainty — without turning historical performance into yield prediction or one universal Field score?**

Must fully close:

```text
Yield Index
Field Rating 20/20 — separate
Stability
floor / ceiling
crop-specific performance
sample size
reference-set versioning
bootstrap / uncertainty
forced rank groups
DRY_YEAR_DELTA / historical stress classifier
unknown years
outliers / missing yield
no future yield prediction
no global composite
```

Current known audit warning:

```text
n=8 histories are often statistically indistinguishable;
forced quartiles can manufacture rank differences.
```

That will be the next bounded proof.
