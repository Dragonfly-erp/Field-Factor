<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 7fc6efbe61530eca892c3fd3ece0129ba8ec565f804aa6aa9e59a7bd7492bd8a. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 16 · `MEM_E_MANAGEMENT_RESPONSE`
## Field-specific causal response memory: intervention identity, counterfactuals, controlled contrasts, on-farm trials, quasi-experimental evidence, declared expert response, confounding governance, shared outcome lineage та no-prediction contract

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** шістнадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_E / MEM_E_MANAGEMENT_RESPONSE`  
**Role:** пам’ять причинно встановленої або чітко класифікованої local management response конкретного поля  
**Milestone:** останній Signal Contract; після Owner acceptance — `16/16 SIGNAL CONTRACTS COMPLETE`  
**Не є runtime authorization:** реалізація лише після Final Signal / Method / Parameter / Mechanism Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = 21b17eb16c0c11a580381f82ad670fce75f7507e`

Останній merge у `main` стосується Data Foundation efficacy canonical contract. Поточний MEM_E runtime лишається у:

```text
lib/engine/fieldFactor.ts
lib/planning/fieldHistoryImport.ts
lib/planning/data/господарство-пілот_field_history.v0.json
```

Поточний `fieldFactor.ts` blob:

```text
5f4cc11184c59f687552e246078786ee55f7b3d6
```

Основні project sources:

```text
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
FIELD_FACTOR_THREE_MODELS_REVIEW_2026-08-24.md
FIELD_FACTOR_V1_SIGNAL_13_MEM_B_WEED_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_14_MEM_C_HERBICIDE_MOA_LEGACY_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_15_MEM_D_YIELD_PERFORMANCE_2026-08-25.md
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
live Field History / Field Factor runtime
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_E_MANAGEMENT_RESPONSE` у Field Factor v1 — **це не історія management actions, не кореляція “більше внесли — більше зібрали” і не response score.**

Канонічне питання:

> **Яку response конкретного поля на конкретну, точно ідентифіковану management intervention можна причинно встановити відносно конкретного comparator/counterfactual, у якому crop/soil/weather/spatial context, з яким effect estimate та uncertainty — і де наявна історія дозволяє бачити лише association або confounded bundle?**

Final v1 принципово розділяє:

```text
MANAGEMENT ACTION
OBSERVED OUTCOME
ASSOCIATION
CAUSAL RESPONSE
DECLARED EXPERT RESPONSE
UNKNOWN / CONFOUNDED
```

Ці стани не є щаблями однієї severity-драбини.

### Найкоротша правильна модель

```text
WHAT WAS DONE
→ intervention / treatment event
```

```text
WHAT HAPPENED
→ outcome observation
```

```text
WHAT MOVED TOGETHER
→ association
```

```text
WHAT WOULD HAVE HAPPENED UNDER THE COMPARATOR
→ counterfactual question
```

```text
VALID CONTRAST
+ causal assumptions
+ outcome quality
→ management-response estimate
```

### Абсолютна межа

```text
ACTION HISTORY
≠ RESPONSE

OUTCOME AFTER ACTION
≠ RESPONSE CAUSED BY ACTION

CORRELATION
≠ CAUSAL EFFECT

ONE STRIP
≠ REPLICATION

THOUSANDS OF YIELD-MONITOR POINTS
≠ THOUSANDS OF INDEPENDENT REPLICATES

STATISTICALLY NON-SIGNIFICANT
≠ NO RESPONSE

HISTORICAL POSITIVE EFFECT
≠ NEXT-YEAR PREDICTION

DECLARED RESPONSE
≠ CONTROLLED TRIAL RESULT

BUNDLED INTERVENTION RESPONSE
≠ COMPONENT RESPONSE
```

---

# 1. OWNER-LOCKED BOUNDARIES — НЕ ПЕРЕВИРІШУЄМО

## 1.1 MEM_E = response, not management history

Owner resolution:

```text
MEM_E = response, не history of actions
```

Management facts may be inputs.

They are not the response state.

## 1.2 Accepted evidence routes

Confirmed/derived response requires one of:

```text
randomized / controlled strip trial
controlled contrast
repeated comparable context
quasi-experimental evidence bundle
```

Otherwise:

```text
UNRESOLVED_CONFOUNDED
```

## 1.3 Expert knowledge is legal

Owner-approved:

```text
DECLARED_MANAGEMENT_RESPONSE
```

separate from controlled/derived response.

## 1.4 No universal sample-size magic

No global:

```text
n = 5
→ response proven
```

Each design/method owns its evidence floor.

## 1.5 No aggregate score

Forbidden:

```text
N response
+ tillage response
+ seeding response
+ Protection response
→ MANAGEMENT RESPONSE SCORE
```

## 1.6 No yield prediction

Even a high-quality historical response estimate is:

```text
historical local evidence
```

not a forecast of next season.

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 What belongs to `MEM_E`

- exact intervention/treatment identity;
- exact comparator identity;
- experimental or quasi-experimental contrast;
- treatment assignment;
- actual treatment exposure/compliance;
- spatial trial geometry;
- outcome observations;
- causal estimand;
- effect estimate;
- uncertainty interval;
- replication/block support;
- context/applicability;
- response heterogeneity;
- repeated local response pattern;
- declared expert response;
- unresolved confounding;
- response conflicts;
- provenance;
- lifecycle;
- Data Gaps.

## 2.2 What does NOT belong to `MEM_E`

- ordinary annual operation history by itself;
- raw N rate history by itself;
- raw tillage history by itself;
- raw seeding-rate history by itself;
- current product recommendation;
- fertilizer recommendation;
- commercial product ranking;
- farm margin;
- economic optimum;
- yield forecast;
- Field Rating;
- aggregate management score;
- generic “field is responsive” label.

## 2.3 Boundary with `MEM_D`

`MEM_D` owns:

```text
what historical outcome was observed
```

`MEM_E` owns:

```text
what intervention caused what outcome difference
```

The same yield observation may support both.

It must declare shared lineage and must not become two independent votes.

## 2.4 Boundary with `MEM_B`

`MEM_B` owns biological observations:

```text
weed survival
disease observation
pest count
```

MEM_E may evaluate whether a treatment caused a change in those outcomes.

The raw biological observation remains in MEM_B.

## 2.5 Boundary with `MEM_C`

`MEM_C` owns:

```text
AI / MoA exposure
selection pressure
carryover
resistance evidence
```

MEM_E may evaluate:

```text
did this treatment produce the observed control response?
```

No duplication.

## 2.6 Economics firewall

Agronomic response:

```text
+0.42 t/ha
-15 weeds/m²
+7 plants/m²
```

is independent of:

```text
input price
grain price
margin
supplier
brand preference
```

Economic ROI belongs downstream.

Positive ROI does not create an agronomic response.

Negative ROI does not erase an agronomic response.

---

# 3. FOUR EPISTEMIC OBJECTS — MUST STAY SEPARATE

## 3.1 `MANAGEMENT_ACTION`

Example:

```text
N = 120 kg/ha
```

This says what was done.

## 3.2 `OBSERVED_OUTCOME`

Example:

```text
yield = 8.0 t/ha
```

This says what happened.

## 3.3 `ASSOCIATION`

Example:

```text
years with higher N tended to have higher yield
```

This says two variables moved together.

It does not establish why.

## 3.4 `CAUSAL_RESPONSE`

Example:

```text
120 vs 80 kg N/ha
caused +0.45 t/ha
for maize on Field F
under the stated trial/context
```

This requires a counterfactual design/assumption.

## 3.5 `DECLARED_MANAGEMENT_RESPONSE`

Example:

```text
Agronomist declares that deep ripping repeatedly improved maize stand
in dry upper zones of this Field.
```

Legal evidence class.

Not a controlled estimate.

---

# 4. COUNTERFACTUAL — THE HEART OF MEM_E

A causal response always answers:

> **Compared with what would have happened to the same target under another intervention?**

For one experimental unit, both potential outcomes cannot be directly observed simultaneously.

Conceptually:

```text
Y(A) = outcome under intervention A
Y(B) = outcome under comparator B

causal effect = Y(A) - Y(B)
```

MEM_E never observes both for the exact same unit/time.

It estimates the contrast through design and assumptions.

## 4.1 Canonical causal estimand

```yaml
management_response_estimand:
  field_id:
  spatial_population:
  crop_id:
  context_scope:

  intervention_ref:
  comparator_ref:

  outcome_ref:
  outcome_window:

  effect_measure:
    DIFFERENCE
    RATIO
    PERCENT_DIFFERENCE
    OTHER

  target_estimand:
    FIELD_AVERAGE_RESPONSE
    ZONE_SPECIFIC_RESPONSE
    TREATED_UNIT_RESPONSE
    BUNDLED_RESPONSE
```

## 4.2 No response without comparator

An intervention with no valid comparator yields:

```text
OUTCOME_AFTER_INTERVENTION
```

not:

```text
CAUSAL_RESPONSE
```

---

# 5. EXACT CAUSAL QUESTION / TARGET-TRIAL CONTRACT

Before analysis, define:

```text
WHO
WHAT A
WHAT B
WHEN
WHERE
OUTCOME
TIME HORIZON
ESTIMAND
```

Machine carrier:

```yaml
causal_question:
  question_id:

  field_id:
  eligible_spatial_units:
  eligibility_time:

  intervention_a:
  comparator_b:

  assignment_time:
  followup_start:
  followup_end:

  primary_outcome:
  secondary_outcomes: []

  estimand:
  analysis_plan_ref:

  causal_assumptions:
  applicability:
```

## 5.1 Why this matters

“Response to N” is too vague.

These are different questions:

```text
120 vs 80 kg N/ha
spring preplant
UAN incorporated
maize
whole field
yield at standard moisture
```

and:

```text
40 kg N/ha sidedress vs none
at V6
maize
N-deficient zones
canopy response at V10
```

They cannot share one response claim.

---

# 6. INTERVENTION IDENTITY — “N”, “TILLAGE” OR “SEEDING” IS NOT ENOUGH

An intervention is a versioned treatment definition.

## 6.1 Nutrition intervention

```yaml
nutrition_intervention:
  nutrient:
  source_product:
  nutrient_form:
  rate:
  rate_unit:
  timing:
  application_date:
  placement:
  incorporation:
  split_pattern:
  inhibitor_or_additive:
  treated_geometry:
```

## 6.2 Seeding intervention

```yaml
seeding_intervention:
  crop_id:
  hybrid_or_variety_id:
  seed_lot_ref:
  treatment_ref:
  target_rate:
  actual_rate:
  sowing_date:
  row_spacing:
  depth:
  speed:
  planter_configuration:
  treated_geometry:
```

## 6.3 Tillage intervention

```yaml
tillage_intervention:
  implement:
  operation_class:
  depth:
  passes:
  direction:
  timing:
  soil_moisture_context:
  residue_context:
  treated_geometry:
```

## 6.4 Protection intervention

```yaml
protection_intervention:
  product_id:
  active_ingredient_refs:
  rate:
  timing:
  target_object:
  target_stage:
  crop_phase:
  adjuvant:
  weather_context:
  application_quality:
  treated_geometry:
```

## 6.5 Soil-amendment intervention

```yaml
amendment_intervention:
  amendment_type:
  product:
  neutralizing_or_active_value:
  rate:
  timing:
  placement:
  incorporation:
  treated_geometry:
```

## 6.6 Irrigation / water-management intervention

Allowed where relevant:

```yaml
water_intervention:
  method:
  timing:
  amount:
  scheduling_rule:
  source:
  treated_geometry:
```

## 6.7 Treatment version consistency

```text
120 kg N/ha
```

is not one stable treatment if:

- source differs;
- timing differs;
- placement differs;
- split differs;
- inhibitor differs.

Pooling requires an explicit equivalence rule.

---

# 7. BUNDLED INTERVENTIONS — ATTRIBUTION CANNOT BE INVENTED

If treatment A changes:

```text
hybrid
+ seeding rate
+ starter fertilizer
```

and treatment B changes none of them, the valid claim is:

```text
BUNDLED_INTERVENTION_RESPONSE
```

Forbidden:

```text
density caused the response
```

unless the design separates density.

## 7.1 Factorial design exception

A valid factorial design may estimate:

- main effect of hybrid;
- main effect of density;
- interaction.

Only if:

- assignments support the factorial contrast;
- replication exists;
- analysis is appropriate;
- component treatments are identifiable.

## 7.2 Bundle carrier

```yaml
bundled_intervention:
  bundle_id:
  component_interventions: []
  identifiable_components:
  non_identifiable_components:
```

---

# 8. COMPARATOR / CONTROL IDENTITY

Comparator must be as precise as treatment.

Possible:

```text
standard farm practice
untreated control
zero-N control
lower rate
alternative hybrid
alternative tillage
alternative product
alternative timing
```

## 8.1 “Standard practice” is versioned

It must identify:

```text
what exactly the standard was
in that field/year
```

## 8.2 Comparator contamination

If control received:

- spray drift;
- fertilizer spread;
- planter overlap;
- wrong hybrid seed;
- carryover treatment;

its status becomes:

```text
CONTROL_CONTAMINATED
```

---

# 9. EVIDENCE / DESIGN LADDER

This is not one global confidence number.

## 9.1 `RANDOMIZED_REPLICATED_FIELD_TRIAL`

Highest v1 local causal design when properly executed.

Requires:

- explicit treatment assignment;
- randomization;
- independent replicated experimental units;
- valid control;
- outcome quality;
- treatment identity;
- spatial trace.

## 9.2 `BLOCKED_RANDOMIZED_TRIAL`

Randomization within blocks designed to control stable spatial variation.

## 9.3 `PAIRED_RANDOMIZED_STRIPS`

Paired treatment units with random assignment within each pair.

## 9.4 `CONTROLLED_NONRANDOMIZED_CONTRAST`

Can support a response estimate when:

- allocation is known;
- spatial/context bias is sufficiently addressed;
- limitations are explicit.

Lower causal maturity than randomized design.

## 9.5 `REPEATED_COMPARABLE_CONTEXT`

Same field, same intervention/comparator class, repeated over comparable seasons/contexts.

Can establish a local response pattern if confounding is adequately bounded.

## 9.6 `QUASI_EXPERIMENTAL_MATCHED_CONTRAST`

Uses a governed causal design:

- matched zones;
- contemporaneous controls;
- difference-in-differences;
- target-trial emulation;
- another approved method.

Assumptions remain explicit.

## 9.7 `ASSOCIATION_ONLY`

Ordinary historical correlation.

May be stored and shown.

Cannot be called response.

## 9.8 `DECLARED_MANAGEMENT_RESPONSE`

Expert-declared local knowledge with author/date/context.

## 9.9 `UNRESOLVED_CONFOUNDED`

Current correct state when causal identification fails.

---

# 10. RANDOMIZATION, REPLICATION, CONTROL — CORE ON-FARM RULES

On-farm research guidance from Nebraska/SARE consistently separates research from demonstration by:

```text
randomization
replication
control/comparator
```

## 10.1 Randomization

Purpose:

```text
prevent systematic placement of one treatment in better/worse field areas
```

Example:

```text
treatment always on productive east side
```

cannot distinguish field gradient from treatment effect.

## 10.2 Replication

Purpose:

```text
estimate natural/spatial variability
and distinguish treatment signal from chance/local variation
```

## 10.3 Control

Without a valid comparator:

```text
no causal difference
```

## 10.4 No universal replicate count

Extension guides may recommend example counts for particular layouts.

AgroPlace does not turn those examples into one universal rule.

Evidence floor depends on:

- design;
- expected variability;
- outcome;
- treatment;
- experimental-unit size;
- field heterogeneity;
- analysis.

---

# 11. EXPERIMENTAL UNIT — THE MOST IMPORTANT STATISTICAL IDENTITY

The experimental unit is the smallest unit independently assigned to treatment.

Examples:

```text
strip
block treatment plot
zone segment
whole field
```

## 11.1 Yield-monitor points are not independent replicates

A strip may contain thousands of GPS/yield points.

Those points are:

```text
subsamples / measurements
```

not thousands of independently randomized treatment units.

Treating every point as a replicate creates pseudoreplication and false precision.

## 11.2 Machine carrier

```yaml
experimental_unit:
  unit_id:
  geometry_ref:
  assigned_treatment:
  block_id:
  randomization_ref:
```

## 11.3 Analysis unit must match assignment unit

A model may use point-level spatial data.

But causal uncertainty must respect treatment assignment/cluster structure.

---

# 12. SPATIAL DESIGN — A “STRIP TRIAL” IS NOT AUTOMATICALLY VALID

## 12.1 Required spatial facts

```text
treatment geometry
control geometry
block geometry
randomization
replication
buffer
field edges
soil zones
terrain
drainage
historical productivity
```

## 12.2 Bad design example

```text
high-N strips only on hilltop
low-N strips only in depression
```

This cannot identify N response.

## 12.3 Blocking

Blocks may control stable spatial gradients:

- soil;
- relief;
- historical yield;
- drainage;
- EC;
- management zones.

Block variables must be pre-treatment or stable context.

## 12.4 Buffer / interference

Necessary when treatments can move across boundaries:

- spray drift;
- mobile nutrients;
- irrigation;
- root interaction;
- harvest-flow delay;
- equipment overlap.

## 12.5 Edges and headlands

Field borders, waterways, end rows and turning zones may be excluded or separately modeled.

Rule/version and raw preservation required.

---

# 13. INTERFERENCE / SPILLOVER

Causal contrast assumes treatment on unit A does not unknowingly change outcome on control B, unless the estimand includes that spillover.

Possible:

```text
fertilizer spread
spray drift
water movement
root spread
pathogen suppression
machine traffic
```

## 13.1 State

```text
INTERFERENCE_UNLIKELY
INTERFERENCE_CONTROLLED
INTERFERENCE_POSSIBLE
INTERFERENCE_CONFIRMED
UNKNOWN
```

## 13.2 Consequence

Material uncontrolled interference can:

```text
lower maturity
invalidate contrast
or redefine the estimand
```

---

# 14. ASSIGNMENT ≠ ACTUAL EXPOSURE

Need separate:

```text
ASSIGNED_TREATMENT
AS_APPLIED_TREATMENT
```

## 14.1 Deviations

- missed strip;
- wrong rate;
- overlap;
- plugged nozzle;
- planter misapplication;
- partial treatment;
- product substitution.

## 14.2 Intention-to-treat / assignment estimate

For randomized trials, a primary estimate may preserve assignment.

## 14.3 As-treated estimate

Requires actual exposure and additional assumptions.

It cannot silently replace assignment analysis.

## 14.4 Compliance carrier

```yaml
treatment_compliance:
  assigned_intervention_ref:
  applied_intervention_ref:
  deviation:
  geometry_ref:
  severity:
  source_ref:
```

---

# 15. TIME ZERO / TEMPORAL ORDER

Intervention must precede the outcome it is claimed to affect.

Store:

```text
eligibility time
assignment time
application time
outcome observation time
follow-up window
```

## 15.1 No reverse causality

Example:

```text
N rate increased because crop already looked weak
```

Later low yield cannot be interpreted as N harm without accounting for this treatment decision process.

## 15.2 Time-varying management

Multiple in-season interventions can create:

```text
treatment-confounder feedback
```

v1 does not pretend that ordinary regression automatically resolves it.

---

# 16. PERSISTENT / LAGGED INTERVENTIONS

Some management effects persist beyond one season:

- lime;
- gypsum;
- drainage;
- deep tillage;
- residue system;
- long-lived soil amendments.

## 16.1 Time horizon is explicit

```text
IMMEDIATE
IN_SEASON
POST_HARVEST
ONE_YEAR
MULTI_YEAR
UNKNOWN
```

## 16.2 Washout is not assumed

A previous treatment may contaminate later “control” seasons.

## 16.3 Cumulative sequence

Repeated management may be the treatment:

```text
three-year reduced-tillage system
```

not one isolated pass.

---

# 17. OUTCOME DOMAINS — MEM_E IS NOT YIELD-ONLY

Allowed outcome families:

```text
YIELD
YIELD_QUALITY
EMERGENCE
ESTABLISHMENT
FINAL_STAND
PLANT_DENSITY
BIOMASS / VIGOR
LODGING
WEED_CONTROL
DISEASE
PEST
NUTRIENT_STATUS
SOIL_PROPERTY
WATER_RESPONSE
HARVESTABILITY
OPERABILITY
OTHER_NAMED_AGRONOMIC_OUTCOME
```

## 17.1 Economics separate

```text
MARGIN
ROI
PAYBACK
```

are not agronomic MEM_E outcomes.

They may reference the agronomic response downstream.

## 17.2 Multiple outcomes stay separate

Forbidden:

```text
stand + yield + disease + lodging
→ RESPONSE SCORE
```

---

# 18. OUTCOME OBSERVATION MODEL

```yaml
management_outcome_observation:
  outcome_observation_id:
  experimental_unit_id:

  outcome_kind:
  metric:
  raw_value:
  unit:

  observation_time:
  crop_phase:

  method_ref:
  spatial_scope:

  source_ref:
  quality_status:
  uncertainty:
```

## 18.1 Outcomes remain observations

A treatment-level average is derived.

Raw observations remain.

---

# 19. YIELD OUTCOME QUALITY

Yield response can be valid only when outcome measurement is valid.

Required where applicable:

```text
harvested geometry
harvested area
yield source
moisture basis
grain basis
calibration
ground-truth weight
flow delay correction
swath width
headland/turn filtering
partial-harvest status
```

## 19.1 External support

Nebraska Extension identifies yield-monitor calibration as critical for on-farm trials.

Iowa State/Nebraska also warn about:

- GPS errors;
- field borders;
- swath-width changes;
- sensor delay;
- uncleaned yield data.

## 19.2 No raw point dump as causal truth

Yield points require governed cleaning.

## 19.3 Ground truth

Weigh wagon / scale ticket / calibrated cart may support trial totals.

Source and calibration remain explicit.

---

# 20. OTHER OUTCOME QUALITY EXAMPLES

## 20.1 Stand

Need:

```text
sampling area
locations
timing
plant-count method
```

## 20.2 Weed control

Need:

```text
canonical weed ID
pre/post density or control metric
stage
coverage
untreated comparator
```

## 20.3 Disease

Need:

```text
canonical disease ID
incidence/severity method
phase
scouting coverage
```

## 20.4 Soil

Need:

```text
sample identity
depth
method
baseline
follow-up
spatial comparability
```

---

# 21. CAUSAL CONFOUNDING — MATERIAL DIFFERENCES MUST BE NAMED

Possible confounders:

```text
crop
hybrid/variety
seed lot
sowing date
density
row spacing
soil zone
terrain
starting water
weather
prior crop
tillage
P/K/S/other nutrition
Protection
weed/disease/pest pressure
harvest timing
harvest method
```

## 21.1 Not every difference is fatal

A difference can be:

```text
controlled
randomized
blocked
measured/adjusted under approved method
accepted as bounded uncertainty
```

## 21.2 Unknown material difference

If an unmeasured factor could plausibly change the conclusion:

```text
UNRESOLVED_CONFOUNDED
```

---

# 22. CONFOUNDER ≠ MEDIATOR

When estimating total treatment effect, do not automatically adjust away variables caused by treatment.

Example:

```text
seeding rate
→ final stand
→ yield
```

If estimating total yield effect of seeding rate:

```text
final stand
```

may be a mediator, not a baseline confounder.

Adjustment set must be named by the causal method.

No automatic feature-selection model decides causality.

---

# 23. EFFECT MODIFICATION / CONDITIONAL RESPONSE

Response may differ by:

```text
soil zone
water context
crop
hybrid
weather
starting nutrient state
weed stage
disease pressure
```

This is not necessarily a contradiction.

## 23.1 Conditional response

```yaml
conditional_response:
  response_claim_id:
  modifier:
  subgroup_or_context:
  estimate:
  uncertainty:
```

## 23.2 No forced average

Example:

```text
dry upper zone: +0.6 t/ha
wet lower zone: -0.1 t/ha
```

Do not report only:

```text
field mean +0.25
```

if the conditional effect is decision-relevant.

---

# 24. CONTROLLED RANDOMIZED RESPONSE

## 24.1 Minimum response package

```text
causal question
treatment/comparator identity
assignment
experimental units
randomization
replication
as-applied
outcomes
analysis
effect estimate
uncertainty
context
```

## 24.2 State

```text
RANDOMIZED_RESPONSE_ESTIMATE
```

This is strong local evidence.

It is not eternal universal truth.

---

# 25. CONTROLLED NONRANDOMIZED RESPONSE

Can be useful when:

- treatment placement followed a known rule;
- stable spatial confounders are controlled/matched;
- contemporaneous comparator exists;
- treatment geometry is known;
- outcome is measured comparably.

State:

```text
CONTROLLED_RESPONSE_ESTIMATE
```

Maturity below valid randomized design by default.

---

# 26. REPEATED COMPARABLE CONTEXT

Example:

```text
same field
same crop
same treatment/comparator definition
several seasons
```

## 26.1 Required

- intervention versions comparable;
- comparator comparable;
- outcomes comparable;
- relevant confounders measured/bounded;
- exact context carried;
- no selective inclusion.

## 26.2 State

```text
REPEATED_LOCAL_RESPONSE_PATTERN
```

## 26.3 Heterogeneity preserved

Store season estimates:

```text
2023 +0.6
2024 +0.1
2025 -0.2
```

No automatic mean-only positive state.

---

# 27. QUASI-EXPERIMENTAL RESPONSE

Quasi-experimental evidence is legal but assumption-heavy.

Possible v1 routes:

```text
matched contemporaneous zones
difference-in-differences with valid comparator
target-trial emulation
predefined natural experiment
approved spatial causal model
```

## 27.1 Required causal assumptions

At minimum, depending on method:

```text
exchangeability / no material unmeasured confounding
positivity / overlap
consistent treatment definition
correct temporal order
valid outcome measurement
```

For difference-in-differences:

```text
parallel-trends assumption
```

must be considered.

## 27.2 State

```text
QUASI_CAUSAL_RESPONSE_ESTIMATE
```

Never relabel as randomized.

---

# 28. BEFORE–AFTER ALONE IS NOT A CONTROLLED RESPONSE

Example:

```text
before deep ripping: yield 6.5
after deep ripping: yield 7.4
```

Without contemporaneous control/comparable context:

```text
BEFORE_AFTER_ASSOCIATION
```

not causal response.

Weather/year changed.

---

# 29. ORDINARY HISTORICAL REGRESSION

Regression such as:

```text
yield ~ N + tillage + crop + year
```

does not become causal merely because coefficients exist.

## 29.1 Why

- treatment selection may depend on expected outcome;
- unmeasured weather/soil/management confounding;
- sparse repeated observations;
- treatment versions differ;
- time-varying confounding;
- positivity may fail.

## 29.2 Allowed state

```text
ASSOCIATION_MODEL_OUTPUT
```

with no causal promotion.

---

# 30. CALCULATION AVAILABLE ≠ CAUSAL CLAIM READY

A software model may return:

```text
N coefficient = +0.012 t/ha per kg N
```

That does not establish field response.

Need causal design/assumptions.

---

# 31. EFFECT ESTIMATE — NO SCORE

Allowed:

```text
difference
ratio
percent difference
dose-response parameter
```

Examples:

```text
+0.42 t/ha
+7 plants/m²
-15 weeds/m²
0.83 disease-severity ratio
```

## 31.1 Estimate carrier

```yaml
response_estimate:
  response_claim_id:
  effect_measure:
  estimate:
  unit:

  uncertainty_lower:
  uncertainty_upper:
  confidence_level:

  replicate_n:
  experimental_unit_n:

  analysis_method_ref:
  method_caveat:
```

## 31.2 No response strength score

Forbidden:

```text
response = 83/100
```

---

# 32. UNCERTAINTY — EXPERIMENTAL UNITS, NOT RAW POINTS

Uncertainty must reflect the design.

## 32.1 Replicated strips

Variance comes from independent strip/block contrasts.

## 32.2 Spatial point data

Can improve measurement/modeling.

Cannot inflate independent n.

## 32.3 Multi-year evidence

Years may be higher-level contexts, not interchangeable point replicates.

## 32.4 Multiple fields

Another field is not automatically a replicate of this Field-specific causal response.

---

# 33. `NO RESPONSE` SEMANTICS

A non-significant result may mean:

- no material effect;
- insufficient power;
- noisy outcome;
- poor compliance;
- effect heterogeneity;
- wrong timing;
- true near-zero effect.

## 33.1 Allowed states

```text
NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION
INCONCLUSIVE_RESPONSE_ESTIMATE
RESPONSE_ESTIMATE_POSITIVE
RESPONSE_ESTIMATE_NEGATIVE
RESPONSE_HETEROGENEOUS
```

## 33.2 Agronomic materiality threshold

To claim:

```text
NO_MATERIAL_RESPONSE
```

the method needs a predefined minimum agronomically important difference:

```text
MAID
```

This is not economic ROI.

## 33.3 P-value alone is insufficient

```text
p > 0.05
```

does not prove no effect.

---

# 34. DOSE / RATE RESPONSE

Multi-rate interventions may estimate:

```text
rate-response relation
```

## 34.1 No monotonic assumption by default

More input is not automatically more response.

## 34.2 Model identity

Possible:

```text
linear
quadratic
linear-plateau
quadratic-plateau
nonparametric
```

Each is versioned.

## 34.3 No economic optimum in MEM_E

Agronomic response curve may be stored.

Economic optimum belongs Economics/Decision Layer.

## 34.4 No future-yield prediction

Historical experimental response curve is local evidence.

It is not a next-season yield forecast.

---

# 35. MULTIPLE OUTCOMES / SELECTIVE REPORTING

All measured outcomes should be retained, including:

- null;
- negative;
- adverse;
- inconvenient.

## 35.1 Primary outcome

Predefine where possible.

## 35.2 Secondary outcomes

Stay separate.

## 35.3 No cherry-picking

Do not create a positive response claim from one favorable outcome while hiding:

- no yield response;
- lodging increase;
- stand loss.

---

# 36. DECLARED MANAGEMENT RESPONSE

Owner-approved expert knowledge carrier.

```yaml
declared_management_response:
  declaration_id:
  field_id:

  author_id:
  declared_at:
  review_date:

  exact_statement:

  intervention_ref:
  comparator_description:
  outcome_description:

  crop_scope:
  spatial_scope:
  context_scope:
  time_scope:

  reason_or_evidence:
  evidence_refs: []

  confidence:
  uncertainty:

  falsifier:
  status:
    CURRENT
    REVIEW_DUE
    RETIRED
```

## 36.1 Legal use

It may be decision-relevant with visible provenance.

## 36.2 Forbidden promotion

It never becomes:

```text
RANDOMIZED_RESPONSE_ESTIMATE
```

without controlled evidence.

## 36.3 Review lifecycle

Declarations are reviewed, not immortal.

---

# 37. EXTERNAL TRIALS — NOT FIELD-SPECIFIC MEM_E

A university/vendor/other-farm trial may establish:

```text
REFERENCE_RESPONSE_EVIDENCE
```

It does not prove:

```text
this Field responded
```

## 37.1 Transferability dimensions

- soil;
- climate;
- crop;
- hybrid;
- management;
- intervention version;
- outcome method;
- disease/weed pressure;
- geography.

## 37.2 Allowed role

External evidence can:

- justify a mechanism;
- define a prior;
- inform trial design;
- guide acquisition.

Not populate Field-specific confirmed response.

---

# 38. SOURCE / VENDOR CLAIM FIREWALL

Vendor response claim:

```text
product increased yield
```

is not accepted local MEM_E without source/evidence review.

Product demo ≠ controlled trial.

Registration ≠ response efficacy.

Efficacy evidence grain must remain exact:

```text
source
× trial/site/context
× crop/target
× treatment
× rate/timing
× outcome
```

---

# 39. SHARED LINEAGE WITH `MEM_D`

## 39.1 Same outcome bundle

If the same yield observations feed:

```text
MEM_D relative performance
```

and:

```text
MEM_E response estimate
```

declare:

```text
SHARED_OUTCOME_LINEAGE
```

## 39.2 No duplicated vote

Forbidden:

```text
MEM_D HIGH
+
MEM_E POSITIVE RESPONSE
```

as two independent evidence voices when the same outcomes underlie both and the decision task overlaps.

## 39.3 Different questions may still coexist

`MEM_D`:

```text
how the Field historically performed relative to peers
```

`MEM_E`:

```text
what treatment caused an outcome difference
```

They can both be displayed.

Arbitration prevents duplicate causal influence.

---

# 40. SHARED LINEAGE WITH `MEM_B` / `MEM_C`

## 40.1 Weed survival

```text
MEM_B:
POST_TREATMENT_SURVIVAL_OBSERVED

MEM_E:
treatment-response attribution
```

One causal chain.

## 40.2 MoA exposure

```text
MEM_C:
historical exposure / selection pressure

MEM_E:
did application produce control response?
```

Separate questions, shared events.

## 40.3 Resistance suspicion

Survival + application context + MEM_C selection may support one resistance mechanism.

No triple counting.

---

# 41. SHARED LINEAGE WITH WEATHER / SOIL / TERRAIN

If response analysis conditions on:

- soil zone;
- water context;
- terrain;
- weather;

those factors are:

```text
context / effect modifiers / confounders
```

not automatically extra response votes.

If a response model already uses them, do not add the same factors again inside that response mechanism.

---

# 42. RESPONSE FACETS / MACHINE STATES

`MEM_E` does not collapse to one state.

## 42.1 History readiness

```text
MANAGEMENT_HISTORY_PRESENT
MANAGEMENT_HISTORY_PARTIAL
MANAGEMENT_HISTORY_UNKNOWN
```

## 42.2 Contrast readiness

```text
CONTROLLED_CONTRAST_READY
QUASI_EXPERIMENTAL_CONTRAST_READY
REPEATED_COMPARABLE_CONTEXT_READY
CONTRAST_INCOMPLETE
NO_VALID_COUNTERFACTUAL
```

## 42.3 Epistemic state

```text
RANDOMIZED_RESPONSE_ESTIMATE
CONTROLLED_RESPONSE_ESTIMATE
QUASI_CAUSAL_RESPONSE_ESTIMATE
REPEATED_LOCAL_RESPONSE_PATTERN
DECLARED_MANAGEMENT_RESPONSE
ASSOCIATION_ONLY
UNRESOLVED_CONFOUNDED
UNKNOWN
```

## 42.4 Effect state

Per outcome/contrast:

```text
POSITIVE_RESPONSE_ESTIMATE
NEGATIVE_RESPONSE_ESTIMATE
NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION
INCONCLUSIVE_RESPONSE_ESTIMATE
HETEROGENEOUS_RESPONSE
```

These are not global Field labels.

---

# 43. MATURITY

## 43.1 Randomized replicated local trial

Can become:

```text
HIGH / VERY_HIGH local causal evidence
```

if execution/outcome quality pass.

## 43.2 Controlled nonrandomized

```text
MEDIUM / HIGH
```

depending on confounding control.

## 43.3 Quasi-experimental

```text
PROVISIONAL / SUPPORTED
```

depending on assumptions/diagnostics.

## 43.4 Repeated comparable contexts

May become useful local evidence.

Must preserve context and remaining confounding.

## 43.5 Declared

```text
DECLARED / PARTIAL
```

## 43.6 Ordinary history

```text
ASSOCIATION_ONLY / UNRESOLVED_CONFOUNDED
```

---

# 44. 7-LEVEL FORCE MAPPING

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

## 44.1 No universal force from MEM_E state

Wrong:

```text
positive response estimate
→ STRONG PRO for every decision
```

Correct:

```text
response claim
× current intervention/candidate
× context similarity
× transferability
× uncertainty
→ contextual force
```

## 44.2 Historical evidence can be highly influential

A valid local randomized response matching current context can create:

```text
STRONG / VERY_STRONG
```

inside its named task.

## 44.3 No hard BLOCK from weak evidence

Declared or association-only response does not hard-BLOCK by default.

## 44.4 Physical/legal gate

A separate safety/legal/physical mechanism may BLOCK.

That is not MEM_E’s generic response score.

---

# 45. CONTEXTUAL MECHANISMS / “ЩУПАЛЬЦЯ”

## 45.1 `NUTRIENT_RESPONSE_LOCAL`

Inputs:

```text
local nutrition trial response
+ current crop
+ soil status
+ current water context
+ intervention comparability
```

## 45.2 `SEEDING_RESPONSE_LOCAL`

Inputs:

```text
seeding-rate/density contrast
+ hybrid
+ row spacing
+ establishment
+ current water/field context
```

## 45.3 `TILLAGE_RESPONSE_LOCAL`

Inputs:

```text
tillage contrast
+ soil/structure/water
+ crop
+ implementation details
```

## 45.4 `PROTECTION_RESPONSE_LOCAL`

Inputs:

```text
treatment contrast
+ target object
+ stage
+ application quality
+ current pressure
```

## 45.5 `AMENDMENT_RESPONSE_LOCAL`

Inputs:

```text
lime/gypsum/amendment contrast
+ soil method
+ elapsed time
+ crop/outcome
```

## 45.6 `CONDITIONAL_RESPONSE_ROUTER`

Routes:

```text
response only under dry context
response only in lower zone
response only for crop X
```

No one universal “responsive Field”.

---

# 46. RESPONSE CONFLICT / HETEROGENEITY

Evidence can disagree.

Example:

```text
2023 +0.6
2024 +0.1
2025 -0.2
```

Possible states:

```text
RESPONSE_HETEROGENEOUS
RESPONSE_CONTEXT_MODIFIED
RESPONSE_CONFLICT_OPEN
```

## 46.1 No silent averaging

Average may be displayed.

It does not erase individual effects.

## 46.2 Explainable heterogeneity

Context differences may explain sign change.

## 46.3 Unexplained conflict

Preserve.

Do not choose the favorable result.

---

# 47. LOCAL CALIBRATION / LEARNING

MEM_E is the main local-learning surface.

## 47.1 What can be learned

- local treatment response;
- conditional response;
- response by zone;
- response stability;
- transferability from external evidence;
- proxy/model calibration.

## 47.2 Learning does not rewrite history

Raw assignments, treatments and outcomes remain immutable.

New mapping creates a version.

## 47.3 Lifecycle

```text
RAW TRIAL / CONTRAST
→ quality review
→ causal-design review
→ response claim candidate
→ Owner review
→ ACCEPT
→ CURRENT response claim
→ old claim SNAPSHOT
```

No silent self-learning.

---

# 48. RECALCULATION TRIGGERS

Trigger MEM_E candidate when:

- new experiment/contrast;
- treatment identity corrected;
- comparator corrected;
- assignment corrected;
- as-applied corrected;
- outcome corrected;
- yield-map cleaning version;
- geometry correction;
- confounder/context data added;
- analysis method version;
- response declaration;
- external evidence does not by itself recalc Field response, but may trigger review;
- field split/merge;
- local calibration accepted;
- response conflict resolved.

Current weather alone does not rewrite persistent MEM_E.

---

# 49. FIELD SPLIT / MERGE

## 49.1 Point/strip experiment after split

Treatment/outcome geometry assigns evidence to the matching child.

## 49.2 Trial crosses split boundary

Child-specific reanalysis may be possible.

Original trial remains parent-lineage evidence.

## 49.3 Whole-field historic contrast

Children inherit:

```text
LINEAGE_INHERITED
```

with spatial uncertainty.

Not independent child response experiments.

## 49.4 Merge

Parent response claims remain attributable to original geometries/contexts.

No averaged response score.

---

# 50. DATA FOUNDATION / CANONICAL CARRIERS

Recommended stable identities:

```text
experiment_id
causal_question_id
intervention_id
comparator_id
treatment_assignment_id
experimental_unit_id
block_id
application_id
outcome_observation_id
contrast_id
analysis_id
response_claim_id
declaration_id
```

## 50.1 Separation of objects

```text
experiment
≠ treatment
≠ assignment
≠ exposure
≠ outcome
≠ analysis
≠ response claim
```

## 50.2 Raw preserved

Corrections layer over raw evidence.

## 50.3 Delivery ≠ acceptance

Trial data in Foundation is not automatically a runtime response claim.

---

# 51. CANONICAL MACHINE INPUT

```yaml
ManagementResponseInputV1:
  field_id:

  experiments: []
  causal_questions: []

  interventions: []
  comparators: []

  experimental_units: []
  blocks: []
  assignments: []
  actual_exposures: []

  outcome_observations: []
  analyses: []

  declared_responses: []
  external_response_priors: []

  field_lineage:
  evidence_snapshot_hash:
```

---

# 52. CANONICAL SIGNAL OUTPUT

```yaml
MEM_E_MANAGEMENT_RESPONSE:
  history_readiness:
  contrast_readiness:

  response_claims:
    - response_claim_id:
      domain:
      intervention_ref:
      comparator_ref:
      outcome_ref:
      context_scope:
      epistemic_state:
      effect_state:
      estimate:
      uncertainty:
      maturity:
      shared_lineage:
      applicability:

  association_only: []
  declared_responses: []
  unresolved_confounding: []
  response_conflicts: []

  provenance:
  data_gaps:
  lifecycle:
```

No one compound `state_code` may erase all facets.

---

# 53. METHODS / PARAMETERS

Minimum Method Registry:

```text
MRE-M01  causal-question identity
MRE-M02  intervention identity
MRE-M03  comparator identity
MRE-M04  bundled intervention
MRE-M05  treatment assignment
MRE-M06  actual exposure/compliance
MRE-M07  experimental-unit identity
MRE-M08  randomization
MRE-M09  blocking
MRE-M10  replication
MRE-M11  buffer/interference
MRE-M12  controlled strip trial
MRE-M13  paired-strip design
MRE-M14  split-field contrast
MRE-M15  repeated comparable context
MRE-M16  matched quasi-experiment
MRE-M17  difference-in-differences
MRE-M18  target-trial emulation
MRE-M19  confounder governance
MRE-M20  effect-modifier governance
MRE-M21  yield outcome quality
MRE-M22  stand outcome
MRE-M23  biological-control outcome
MRE-M24  soil-response outcome
MRE-M25  effect estimate
MRE-M26  uncertainty
MRE-M27  agronomic materiality threshold
MRE-M28  no-material-response claim
MRE-M29  response heterogeneity
MRE-M30  declared management response
MRE-M31  shared outcome lineage
MRE-M32  split/merge lineage
MRE-M33  local calibration
MRE-M34  Data Gap routing
```

## 53.1 No universal n parameter

No single:

```text
MIN_N = 5
```

for every response method.

## 53.2 Design-specific parameters

May include:

- minimum block support;
- buffer width;
- yield-quality thresholds;
- MAID;
- context similarity rules.

All named/versioned.

---

# 54. CURRENT LIVE RUNTIME — WHAT IT DOES

Current `fieldFactor.ts`:

```text
withN =
seasons where nitrogenKgHa != null
and yieldTHa != null
```

Then emits:

```text
MEM_E_MANAGEMENT_RESPONSE
state = UNRESOLVED
```

with measurements:

```text
number of seasons with N + yield
number of distinct primary tillage values
```

and uncertainty:

```text
no series is a trial;
rate, tillage and crop changed together;
correlation is not response.
```

## 54.1 What is correct

The refusal to estimate a causal response is correct.

## 54.2 What is incomplete

Runtime does not have a carrier for:

- experiments;
- intervention identity;
- comparator;
- assignment;
- replication;
- geometry;
- outcome linkage;
- causal claim;
- declared response;
- quasi-experimental evidence.

---

# 55. CURRENT INPUT LOSS

Current `SeasonRowV1` passed to Field Factor contains:

```text
cropRaw
yieldTHa
primaryTillageRaw
nitrogenKgHa
```

plus biological/MoA arrays.

It does not carry into MEM_E:

- hybrid;
- sowing date;
- seeding rate;
- P/K/Mg/S;
- amendments;
- presowing tillage;
- product applications;
- rates/dates/phases;
- weather;
- experiment design.

The raw Field History has some of these annual facts.

But annual facts still do not create a counterfactual.

---

# 56. ГОСПОДАРСТВО-ПІЛОТ v0.1 — EXACT BASELINE

Current calculation workbook:

```text
21 fields
8 seasons per field
168 field-seasons
```

Every field:

```text
MEM_E = UNRESOLVED_CONFOUNDED_MANAGEMENT_HISTORY
```

Therefore:

```text
21 / 21 UNRESOLVED_CONFOUNDED
```

## 56.1 N + yield coverage

Current readiness counters:

```text
165 / 168 field-seasons
have N value + yield
```

Distribution:

```text
18 fields → 8 of 8 seasons
3 fields  → 7 of 8 seasons
```

This is good action/outcome coverage.

It is not causal identification.

## 56.2 Crop variation

Per field:

```text
4 crop categories → 9 fields
5 crop categories → 12 fields
```

## 56.3 Tillage variation

Distinct primary-tillage raw values per field:

```text
4 types → 1 field
5 types → 3 fields
6 types → 8 fields
7 types → 8 fields
8 types → 1 field
```

Median:

```text
6 tillage types per Field across 8 seasons
```

This demonstrates management variation.

It does not isolate tillage response.

## 56.4 Missing causal carriers

Current dataset has no canonical:

```text
trial ID
treatment assignment
randomization
replicated blocks
control ID
as-applied geometry
contrast ID
causal estimand
response estimate
```

---

# 57. ГОСПОДАРСТВО-ПІЛОТ v0.1 → v0.2 EXPECTED DELTA

## 57.1 Correct result may remain unresolved

After v0.2:

```text
21 / 21
may still be UNRESOLVED_CONFOUNDED
```

This is acceptable.

## 57.2 But unresolved becomes structured

Each field should show:

```text
management history coverage
candidate intervention histories
candidate outcomes
identified confounders
missing counterfactual
potential acquisition design
declared-response status
```

## 57.3 No retroactive causal mining by intuition

Do not scan annual rows and invent:

```text
N response
tillage response
seeding response
```

## 57.4 Potential observational contrasts

They may be registered as:

```text
CANDIDATE_ASSOCIATION
```

for future causal review.

Not promoted automatically.

---

# 58. FIRST PRACTICAL V1 ACQUISITION PATH

Signal 16 does not require waiting for years.

A bounded first response-evidence batch can be:

```text
one management question
one Field
one crop
one comparator
randomized replicated strips
one primary outcome
clean yield/stand data
```

## 58.1 Good first domains

- N rate;
- seeding rate;
- starter fertilizer;
- simple product/no-product Protection contrast;
- tillage comparison where implementation permits.

## 58.2 Progressive elaboration

```text
controlled one-factor trials
→ repeated contexts
→ zone response
→ conditional local response
```

---

# 59. DATA GAPS / DATA OWNERS

## `DG-MRE-01 · EXPERIMENT REGISTRY`

Need canonical trial identity and protocol.

Owner:

```text
Experiment / Agronomy Data Owner
```

## `DG-MRE-02 · CAUSAL QUESTION`

Need exact intervention/comparator/outcome/context.

## `DG-MRE-03 · TREATMENT IDENTITY`

Need exact management parameters.

## `DG-MRE-04 · CONTROL`

Need contemporaneous comparator.

## `DG-MRE-05 · RANDOMIZATION`

Need assignment record.

## `DG-MRE-06 · REPLICATION`

Need experimental-unit/block identity.

## `DG-MRE-07 · TREATMENT GEOMETRY`

Need strip/zone spatial carrier.

## `DG-MRE-08 · AS-APPLIED`

Need actual application/seeding/tillage evidence.

## `DG-MRE-09 · OUTCOME QUALITY`

Need calibrated/cleaned outcome.

## `DG-MRE-10 · CONTEXT`

Need crop, hybrid, soil zone, weather and material management differences.

## `DG-MRE-11 · CONFOUNDING`

Need causal-review checklist/DAG.

## `DG-MRE-12 · RESPONSE CLAIM`

Need accepted analysis with estimate/uncertainty.

## `DG-MRE-13 · DECLARED RESPONSE`

Need author/date/context/falsifier interface.

## `DG-MRE-14 · SHARED LINEAGE`

Need MEM_D/MEM_B/MEM_C outcome/evidence references.

## Current ГОСПОДАРСТВО-ПІЛОТ Data Gap

```text
Management effects confounded
Owner: Agronomist/Experiment Data Owner
Acquisition: strip trials or repeated comparable contrasts
```

remains correct for all 21 fields.

---

# 60. GOLDEN CASES

## GC-MRE01 · action only

```text
N = 120 kg/ha
```

Expected:

```text
MANAGEMENT_ACTION_RECORDED
```

No response.

---

## GC-MRE02 · outcome only

```text
yield = 8.0 t/ha
```

Expected:

```text
OUTCOME_OBSERVED
```

No response.

---

## GC-MRE03 · action followed by outcome

```text
N 120
yield 8.0
```

No comparator.

Expected:

```text
OUTCOME_AFTER_ACTION
```

not causal response.

---

## GC-MRE04 · historical association

Higher-N years yield more.

Expected:

```text
ASSOCIATION_ONLY
```

---

## GC-MRE05 · same Field, crop changes

N differs and crop differs.

Expected:

```text
UNRESOLVED_CONFOUNDED
```

---

## GC-MRE06 · same crop, different years

Weather/context differs.

Expected:

```text
ASSOCIATION / candidate repeated contrast
```

not automatic response.

---

## GC-MRE07 · same year randomized N strips

Valid design, replicated.

Expected:

```text
RANDOMIZED_RESPONSE_ESTIMATE
```

after QC.

---

## GC-MRE08 · treatment always on better side

Expected:

```text
SPATIAL_ALLOCATION_CONFOUNDED
```

---

## GC-MRE09 · paired strips randomized within pair

Expected valid paired design if replication/outcome pass.

---

## GC-MRE10 · one treatment strip, one control strip

Expected:

```text
DESCRIPTIVE_CONTRAST
insufficient independent replication
```

---

## GC-MRE11 · 10,000 yield points in each of two strips

Still:

```text
1 treatment unit
1 control unit
```

No 20,000 replicates.

---

## GC-MRE12 · four randomized blocks

Expected four block-level replicates.

---

## GC-MRE13 · duplicate yield points

No replicate inflation.

---

## GC-MRE14 · treatment without control

No causal effect.

---

## GC-MRE15 · control without documented treatment identity

Contrast incomplete.

---

## GC-MRE16 · comparator = “standard” but undefined

Expected:

```text
COMPARATOR_IDENTITY_INCOMPLETE
```

---

## GC-MRE17 · hybrid + density + starter changed

Expected:

```text
BUNDLED_INTERVENTION_RESPONSE
```

No component attribution.

---

## GC-MRE18 · valid 2×2 factorial

Can estimate main effects/interactions if design supports.

---

## GC-MRE19 · different N source/timing pooled

Expected treatment-version conflict unless equivalence rule exists.

---

## GC-MRE20 · planned rate differs from applied

Assignment and actual exposure retained separately.

---

## GC-MRE21 · missed treatment strip

Compliance deviation visible.

---

## GC-MRE22 · spray drift into control

Expected:

```text
INTERFERENCE / CONTROL_CONTAMINATION
```

---

## GC-MRE23 · fertilizer spread crosses border

Same.

---

## GC-MRE24 · no buffer for mobile treatment

Maturity reduced / contrast may fail.

---

## GC-MRE25 · strips follow soil zones

Treatment confounded with zone.

---

## GC-MRE26 · blocks balance soil gradient

Valid design improvement.

---

## GC-MRE27 · edge rows included

Expected outcome-QC flag.

---

## GC-MRE28 · treatment geometry and harvested geometry mismatch

Expected:

```text
OUTCOME_ASSIGNMENT_HOLD
```

---

## GC-MRE29 · yield monitor uncalibrated

Yield response HOLD/low maturity.

---

## GC-MRE30 · calibrated monitor, cleaned data

Outcome quality improved.

---

## GC-MRE31 · moisture basis differs between treatments

No direct yield comparison until normalized by governed method.

---

## GC-MRE32 · partial harvest in one treatment

Response unresolved or partial-scope estimate.

---

## GC-MRE33 · combine flow delay shifts points

Needs governed spatial correction.

---

## GC-MRE34 · same yield observations feed MEM_D and MEM_E

Shared outcome lineage.

No double vote.

---

## GC-MRE35 · stand response but no yield response

Both outcomes preserved separately.

---

## GC-MRE36 · yield positive, lodging negative

No response score.

---

## GC-MRE37 · weed control positive, crop injury negative

Both separate.

---

## GC-MRE38 · treatment response measured as star only

Source-native ordinal retained.

No invented percent.

---

## GC-MRE39 · N rate randomized, stand measured before N applied

Stand cannot be outcome of later N intervention.

Temporal-order failure.

---

## GC-MRE40 · intervention chosen because crop looked weak

Confounding by indication/treatment decision.

---

## GC-MRE41 · before-after deep ripping only

Expected:

```text
BEFORE_AFTER_ASSOCIATION
```

---

## GC-MRE42 · before-after with contemporaneous untreated matched area

Potential quasi-experimental contrast.

Assumptions explicit.

---

## GC-MRE43 · difference-in-differences without parallel trends evidence

Expected:

```text
QUASI_EXPERIMENTAL_ASSUMPTION_HOLD
```

---

## GC-MRE44 · matched zones lack overlap

Positivity/overlap failure.

No extrapolated effect.

---

## GC-MRE45 · historical regression coefficient

Stored as association model output.

No causal promotion.

---

## GC-MRE46 · model includes many covariates

More covariates do not prove no unmeasured confounding.

---

## GC-MRE47 · adjusts for final stand in total seeding-rate effect

Potential mediator adjustment.

Method review required.

---

## GC-MRE48 · repeated same contrast three years, same direction

May create:

```text
REPEATED_LOCAL_RESPONSE_PATTERN
```

if comparability passes.

---

## GC-MRE49 · repeated responses change sign

Expected:

```text
RESPONSE_HETEROGENEOUS
```

---

## GC-MRE50 · sign change explained by water context

Expected conditional response facets.

---

## GC-MRE51 · average positive hides zone-negative effect

Conditional results must remain visible.

---

## GC-MRE52 · one season effect

Valid local trial estimate.

No universal persistence claim.

---

## GC-MRE53 · external university trial

Reference evidence only.

Not Field-specific MEM_E.

---

## GC-MRE54 · neighboring Field trial

External/local prior.

Not measured response of this Field.

---

## GC-MRE55 · vendor demo without randomization

Expected:

```text
DECLARED / ASSOCIATION / DEMO
```

not controlled response.

---

## GC-MRE56 · agronomist declaration

Expected:

```text
DECLARED_MANAGEMENT_RESPONSE
```

with author/context/review.

---

## GC-MRE57 · anonymous declaration

Rejected as load-bearing.

---

## GC-MRE58 · declaration lacks comparator

May remain qualitative declared response.

Not numeric effect.

---

## GC-MRE59 · declaration later contradicted by trial

Conflict preserved.

No silent overwrite.

---

## GC-MRE60 · p > 0.05, wide interval

Expected:

```text
INCONCLUSIVE_RESPONSE_ESTIMATE
```

not no response.

---

## GC-MRE61 · interval excludes agronomically material effect

Expected:

```text
NO_MATERIAL_RESPONSE_DETECTED_WITH_PRECISION
```

if MAID predefined.

---

## GC-MRE62 · no MAID defined

Cannot claim no material response.

---

## GC-MRE63 · positive point, interval crosses zero

Estimate preserved.

Effect state inconclusive.

---

## GC-MRE64 · negative effect

Negative response retained.

No suppression.

---

## GC-MRE65 · four N rates

Dose-response model may be fitted with named method.

No “higher is always better”.

---

## GC-MRE66 · economic optimum requested

Outside agronomic MEM_E.

Uses response curve downstream.

---

## GC-MRE67 · historical +0.42 t/ha

Forbidden:

```text
next year +0.42 t/ha
```

---

## GC-MRE68 · current context differs materially

Transferability reduced/unknown.

Historical claim remains.

---

## GC-MRE69 · candidate hybrid differs

Response applicability reviewed.

No automatic transfer.

---

## GC-MRE70 · field split with strip geometry

Reassign by geometry.

No duplicate independent trial.

---

## GC-MRE71 · field split without geometry

Inherited lineage with spatial uncertainty.

---

## GC-MRE72 · field merge

Parent response claims retained separately.

No averaged Field response.

---

## GC-MRE73 · treatment persists across years

Washout not assumed.

Later control may be contaminated.

---

## GC-MRE74 · lime response measured one year only

Time horizon explicit.

No permanent Field label.

---

## GC-MRE75 · same application feeds MEM_C and MEM_E

Application event shared.

Selection/carryover and response remain separate mechanisms.

---

## GC-MRE76 · weed survivor feeds MEM_B and MEM_E

Observation shared.

No duplicate penalty.

---

## GC-MRE77 · agronomic positive, economic negative

Agronomic response remains positive.

Economics separate.

---

## GC-MRE78 · agronomic null, economic claim positive

Economics cannot invent agronomic effect.

---

## GC-MRE79 · no hidden response score

Acceptance rejects:

```text
N response + tillage response + seeding response
→ MEM_E SCORE
```

---

## GC-MRE80 · ГОСПОДАРСТВО-ПІЛОТ annual history

8 years, multiple crops/tillage/N values, no valid counterfactual.

Expected:

```text
UNRESOLVED_CONFOUNDED_MANAGEMENT_HISTORY
```

---

# 61. LIVE IMPLEMENTATION DELTA

## 61.1 Keep the honest refusal

Current:

```text
UNRESOLVED
```

is correct for current ГОСПОДАРСТВО-ПІЛОТ.

Do not replace it with regression-based pseudo-response.

## 61.2 Upgrade input

Current `SeasonRowV1` is annual and shallow.

Final needs experiment/contrast carriers.

## 61.3 Emit facets, not one state

Always emit MEM_E:

```text
history readiness
contrast readiness
response claims
declared responses
associations
unresolved confounding
Data Gaps
```

## 61.4 Structured reasons

Replace generic text-only unresolved with machine reasons:

```text
NO_COUNTERFACTUAL
CROP_CONFOUNDED
YEAR_WEATHER_CONFOUNDED
HYBRID_CONFOUNDED
MULTI_FACTOR_BUNDLE
NO_REPLICATION
SPATIAL_CONFOUNDING
OUTCOME_QUALITY_HOLD
TREATMENT_IDENTITY_INCOMPLETE
```

## 61.5 Shared lineage

Add exact observation/application references linking MEM_D/B/C/E.

---

# 62. SOURCE / AUTHORITY NOTES

## `SRC-HERNAN-ROBINS-WHATIF`

Hernán, M.A. & Robins, J.M.  
**Causal Inference: What If.**

Official author site:

```text
https://miguelhernan.org/whatifbook
```

Use:

- causal effect as counterfactual contrast;
- association versus causation;
- randomized and observational designs;
- causal questions/assumptions must be explicit;
- observational causal inference is not a data-analysis recipe alone.

## `SRC-SARE-ONFARM`

SARE.  
**How to Conduct Research on Your Farm or Ranch.**

```text
https://www.sare.org/publications/how-to-conduct-research-on-your-farm-or-ranch/
```

Use:

- experimental design;
- controls;
- replication;
- randomization;
- basic on-farm statistical analysis.

## `SRC-UNL-ONFARM-DESIGN`

Nebraska Extension.  
**Use On-Farm Research to Evaluate Profitability** and **10 Steps for On-Farm Research Success.**

```text
https://cropwatch.unl.edu/use-farm-research-evaluate-profitability/
https://cropwatch.unl.edu/2016/10-steps-farm-research-success/
```

Use:

- randomization prevents treatment-placement favoritism;
- replication separates treatment signal from chance/field variation;
- buffers;
- randomized/replicated layouts;
- treatment geometry/implement widths.

Example replication recommendations in these guides are design examples, **not universal AgroPlace thresholds**.

## `SRC-ISU-PRECISION-TRIALS`

Iowa State University Extension.  
**Using precision agriculture to improve soil fertility management and on-farm research.**

```text
https://crops.extension.iastate.edu/encyclopedia/using-precision-agriculture-improve-soil-fertility-management-and-farm-research
```

Use:

- field variation alone cannot establish nutrient response;
- replicated treatment applications are required for valid strip-trial conclusions;
- spatial variation and yield-monitor quality must be addressed;
- strip size does not replace replication.

## `SRC-UNL-YIELD-CALIBRATION`

Nebraska Extension.  
**Importance of Yield Monitor Calibrations for Accurate Yield Data Collection.**

```text
https://cropwatch.unl.edu/2018/best-management-practices-collecting-accurate-yield-data/
```

Use:

- calibration is critical for trial/yield decision use.

## `SRC-UNL-YIELD-MAPPING`

Nebraska Extension.  
**Yield Monitoring and Mapping.**

```text
https://cropwatch.unl.edu/yield-monitoring-and-mapping/
```

Use:

- sensor/GPS calibration;
- turn points;
- flow-delay/spatial mismatch;
- raw yield data require processing.

## Project authority

- Final Resolution Sweep;
- Three Models Review;
- Signals 13–15;
- current ГОСПОДАРСТВО-ПІЛОТ workbook;
- live Field Factor runtime;
- Owner decisions.

---

# 63. ACCEPTANCE VERDICT

`MEM_E_MANAGEMENT_RESPONSE` final v1 is accepted as a **field-specific causal-response memory signal**, provided implementation respects all of the following:

1. MEM_E is response, not action history.
2. Action, outcome, association and causal response remain separate.
3. Every causal response names intervention and comparator.
4. Every causal response names outcome and time horizon.
5. Every causal response names spatial/context scope.
6. Treatment identity is exact and versioned.
7. Comparator identity is exact and versioned.
8. Bundled interventions produce bundle response only.
9. Component attribution requires a separable design.
10. Factorial interactions require factorial support.
11. No comparator means no causal response.
12. Randomization is explicit.
13. Replication is explicit.
14. Control/comparator is explicit.
15. Experimental unit is explicit.
16. Yield-monitor points are not independent replicates.
17. Analysis unit respects assignment unit.
18. Strip trial is not automatically valid.
19. Spatial allocation/confounding is checked.
20. Buffer/interference is checked.
21. Assignment and actual exposure remain separate.
22. Compliance deviations are preserved.
23. Temporal order is explicit.
24. Reverse causality/confounding by indication is considered.
25. Persistent interventions carry multi-year horizon/washout.
26. Yield is not the only outcome.
27. Outcomes remain separate; no response score.
28. Economic outcomes remain outside agronomic MEM_E.
29. Yield outcome quality is first-class.
30. Calibrated/cleaned yield data is required for strong yield response.
31. Partial harvest is not whole-field response.
32. Moisture/yield basis is explicit.
33. Confounders and effect modifiers are distinct.
34. Unknown material confounding yields UNRESOLVED.
35. Mediators are not automatically adjusted away.
36. Randomized response remains local/context-specific.
37. Controlled nonrandomized response is explicitly lower-assumption/maturity.
38. Repeated comparable context preserves individual-season effects.
39. Quasi-experimental claims name assumptions.
40. Before-after alone is not causal.
41. Ordinary regression remains association unless causal design proves otherwise.
42. Calculation availability does not equal causal readiness.
43. Effect estimates keep native units.
44. No numeric response score.
45. Uncertainty uses independent experimental units.
46. Point-level spatial data does not inflate n.
47. Non-significant does not mean no response.
48. No-material-response requires precision and a predefined agronomic materiality threshold.
49. Dose-response model identity is versioned.
50. Economic optimum is downstream.
51. Historical response is not yield prediction.
52. Primary/secondary outcomes are retained.
53. Null/negative/adverse outcomes are preserved.
54. Declared expert response is legal.
55. Declaration carries author/date/context/review/falsifier.
56. Declaration never masquerades as randomized evidence.
57. External trial is not Field-specific MEM_E.
58. Vendor/demo evidence does not bypass review.
59. Same outcome bundle declares MEM_D shared lineage.
60. Same weed/application evidence declares MEM_B/MEM_C lineage.
61. Model inputs cannot double-vote with model output.
62. Response heterogeneity/conflict remains visible.
63. No silent averaging of conflicting effects.
64. Local learning is versioned and Owner-approved.
65. Raw trial data remains immutable.
66. Field split/merge preserves geometry/ancestry.
67. Structured Data Gaps replace free-text-only unknowns.
68. Current ГОСПОДАРСТВО-ПІЛОТ 21/21 unresolved state remains acceptable.
69. ГОСПОДАРСТВО-ПІЛОТ annual history is not retroactively mined into causal response by intuition.
70. All MEM_E facets emit even when response is unresolved.
71. No hidden aggregate score.
72. No severity→integer summation.
73. No cross-domain compensation.
74. Commercial price/availability cannot change agronomic response truth.
75. Runtime can explain every accepted response from assignment to outcome and claim.

---

# 64. WHAT SIGNAL 16 NOW MAKES MACHINE-DECIDABLE

After implementation, code must be able to say:

```text
This Field has management history.

These interventions were recorded.
These outcomes were observed.

No valid counterfactual exists for the ordinary annual history.
Crop, weather, hybrid, tillage and other management changed together.

Therefore:
association may be shown,
but causal response is UNRESOLVED_CONFOUNDED.

Separately, this randomized replicated strip trial exists:
- exact intervention A;
- exact comparator B;
- exact experimental units;
- treatment assignment;
- actual exposure;
- outcome observations;
- effect estimate;
- uncertainty;
- applicability.

This declared agronomist response also exists,
but remains DECLARED and is reviewed separately.

The same yield/weed/application evidence is linked to MEM_D/MEM_B/MEM_C
and is not counted twice.

No historical response has been converted into a future-yield prediction.
```

It must never reduce that to:

```text
“Field response = 78/100”
```

---

# 65. SIGNAL-CONTRACT COMPLETION CHECK

With Signal 16 complete, the full v1 Signal Contract set is:

```text
01 CORE_A_TEXTURE
02 CORE_B_WATER_BEHAVIOUR

03 CORE_C_PH
04 CORE_C_BASE_SATURATION
05 CORE_C_ORGANIC_MATTER
06 CORE_C_NUTRIENT_SUPPLY
07 CORE_C_SOIL_ANALYSIS

08 CORE_D_RELIEF
09 CORE_E_OPERABILITY

10 MEM_A_ROTATION_PATTERN

11 MEM_B_DISEASE
12 MEM_B_PEST
13 MEM_B_WEED

14 MEM_C_HERBICIDE_MOA_LEGACY
15 MEM_D_YIELD_PERFORMANCE
16 MEM_E_MANAGEMENT_RESPONSE
```

Therefore, after Owner acceptance:

```text
16 / 16 SIGNAL CONTRACTS COMPLETE
```

This does **not** yet mean:

- runtime implemented;
- ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculated;
- all methods/parameters authorized;
- Data Gaps closed;
- Screen 03 finished.

---

# 66. NEXT BOUNDED PHASE

After Owner review, do **not** open Signal 17.

There is no Signal 17 in v1.

The next phase is system assembly:

```text
1. FINAL SIGNAL REGISTRY
2. METHOD / PARAMETER REGISTRY
3. CONTEXTUAL MECHANISM REGISTRY
4. SHARED LINEAGE / DOUBLE-COUNTING REGISTRY
5. DATA REQUIREMENTS + DATA OWNERS
6. LIFECYCLE / CANDIDATE→CONFIRM→CURRENT→SNAPSHOT
7. MODELLED / PROXY / UNKNOWN REGISTER
8. ГОСПОДАРСТВО-ПІЛОТ v0.2 RECALCULATION
9. CROSS-SIGNAL GOLDEN CASES
10. BOUNDED LIVE IMPLEMENTATION
11. SCREEN 03 HANDOFF
```

Recommended immediate next bounded document after Owner acceptance:

# `FIELD_FACTOR_V1_FINAL_SIGNAL_REGISTRY_2026-08-25.md`

Its job is **not** to repeat 16 contracts.

It will mechanically consolidate:

```text
signal key
role
facets
inputs
states
methods
parameters
confidence
shared lineage
consumers
Data Gaps
implementation delta
```

into one implementation-facing registry.
