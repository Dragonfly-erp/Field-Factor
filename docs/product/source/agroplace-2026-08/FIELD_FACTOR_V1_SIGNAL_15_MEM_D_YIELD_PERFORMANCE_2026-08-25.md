<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: c1f9a001bc4f8d6e7bba6ba2d418a119a334a3238d65cc69594dffbe025698e2. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 15 · `MEM_D_YIELD_PERFORMANCE`
## Historical yield-performance evidence: observation quality, exact reference sets, general and crop-specific relative indices, variability, observed tails, bootstrap uncertainty, five relative groups, separation confidence, Field Rating firewall та historical-stress slot

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** п’ятнадцятий із 16 Signal Contracts  
**Top-level:** `FIELD_MEMORY / MEM_D / MEM_D_YIELD_PERFORMANCE`  
**Role:** багатовимірна пам’ять фактичної історичної результативності поля; не prediction, не Field Rating і не aggregate score  
**Не є runtime authorization:** реалізація після завершення Signal 16 + Final Signal/Method/Mechanism Registries + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

**Live Git receipt перед укладанням:**  
`main = dd0612f65f9152dfd666f60b5965576fd981a26a`

Останній merge у `main` стосується Data Foundation efficacy census. Поточна MEM_D-математика лишається в:

```text
lib/engine/fieldFactorMeasurements.ts
lib/engine/fieldFactor.ts
```

Поточний `fieldFactorMeasurements.ts` blob:

```text
b43be9ff83a8272d55ff340d44068580fdf9c23e
```

Основні project sources:

```text
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx
AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_MODEL_ASSISTED_CALCULATION_V0_1_2026-08-24.md
AGROPLACE_BLOCK8_1_FIELD_FACTOR_CALCULATION_AUDIT_PROOF_2026-08-24.md
FIELD_FACTOR_THREE_MODELS_REVIEW_2026-08-24.md
FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md
FIELD_FACTOR_V1_SIGNAL_01…14
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`MEM_D_YIELD_PERFORMANCE` у Field Factor v1 — **це багатовимірна пам’ять фактичної історичної поведінки врожайності поля відносно точно визначених peer sets.**

Він не відповідає:

```text
скільки поле дасть наступного року;
який у поля “потенціал урожайності”;
чи поле “краще взагалі”;
який hybrid/N rate/target yield треба обрати;
який у поля один performance score.
```

Канонічне питання:

> **Що валідні історичні yield observations дозволяють чесно сказати про загальну й crop-specific відносну поведінку цього поля, її мінливість, спостережений downside/upside, historical stress response, rank і статистичну роздільність — із точним reference set, sample support, uncertainty та без переходу до yield prediction?**

Final v1 має таку структуру:

```text
MEM_D_YIELD_PERFORMANCE
├─ OBSERVATION_QUALITY
├─ ANNUAL_RELATIVE_INDEX
├─ REFERENCE_SET / PEER SUPPORT
├─ SELF_INFLUENCE_SENSITIVITY
│
├─ GENERAL_RELATIVE_INDEX
├─ CROP_SPECIFIC_RELATIVE_INDEX
│
├─ RAW_YIELD_CV
├─ RELATIVE_INDEX_CV
│
├─ OBSERVED_MIN_INDEX
├─ OBSERVED_MAX_INDEX
├─ LOWER_HINGE_INDEX
├─ UPPER_HINGE_INDEX
│
├─ ANCHOR_POINT_POSITION
├─ REFERENCE_SEPARATION
│
├─ RELATIVE_RANK
├─ RELATIVE_GROUP (5 groups)
├─ BOOTSTRAP_INTERVAL
├─ BOOTSTRAP_RANK_INTERVAL
├─ SEPARATION_CONFIDENCE
├─ SAMPLE_MATURITY
│
├─ HISTORICAL_STRESS_RESPONSE
├─ FIELD_RATING_INTERFACE — separate carrier only
├─ PROVENANCE / UNCERTAINTY
└─ DATA GAPS / LIFECYCLE
```

### Головне архітектурне рішення

Persistent `MEM_D` зберігає:

```text
measurements
descriptors
rank/group
uncertainty
maturity
```

Але **не створює універсальну PRO/CONTRA force**.

Final persistent direction:

```text
NEUTRAL / MECHANISM_READY
```

Current runtime:

```text
LOCAL_PERFORMANCE_HIGH → CAPACITY / SUPPORTS
LOCAL_PERFORMANCE_LOW  → LIMITATION / CONSTRAINS
```

у final v1 **заборонений**.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне machine question

```text
Given validated historical yield observations,
what relative performance descriptors can be calculated for this Field,
against which exact crop×year×farm reference observations,
with what sample support, uncertainty and rank stability,
and which descriptors may be consumed by named downstream mechanisms
without implying future yield?
```

## 1.2 Людською мовою

Signal має дозволити відповісти:

1. Які yield observations реально існують?
2. Це weighbridge, cleaned yield monitor, declared yield чи інше?
3. Яка crop identity?
4. Яка yield basis і moisture basis?
5. Яка harvested area?
6. Чи observation whole-field?
7. Чи observation валідна, partial, conflicted або HOLD?
8. Хто входив у peer set цього crop×year?
9. Який exact denominator?
10. Скільки peers?
11. Чи field itself входить у denominator?
12. Наскільки результат чутливий до self-inclusion?
13. Який annual relative index?
14. Який general median index?
15. Який crop-specific index?
16. Скільки років стоїть під кожною величиною?
17. Який raw CV?
18. Який normalized/index CV?
19. Які спостережені min/max і в яких роках?
20. Які robust central-tail descriptors?
21. Який point rank і 5-group?
22. Чи rank статистично стабільний?
23. Чи interval відокремлюється від reference 1.0?
24. Яка maturity?
25. Чи historical stress response можна чесно порахувати?
26. Чи є Field Rating і чому він не зливається з MEM_D?
27. Що це НЕ доводить для майбутнього?

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `MEM_D`

- actual historical yield observations;
- observation quality/provenance;
- annual field-relative yield indices;
- general median relative index;
- crop-specific relative indices;
- raw-yield variability by crop;
- relative-index variability by crop;
- observed minimum/maximum annual index;
- robust lower/upper hinge descriptors;
- historical stress-conditioned descriptors;
- rank/group;
- uncertainty;
- sample support;
- exact reference set;
- split/merge continuity status.

## 2.2 Що НЕ належить `MEM_D`

- future yield forecast;
- target yield;
- yield potential claim;
- yield-gap causal diagnosis;
- economic margin;
- crop price;
- fertilizer rate;
- hybrid recommendation;
- management-response attribution;
- Field Rating 20/20;
- aggregate Field Factor score.

## 2.3 Boundary with `MEM_E`

`MEM_D`:

```text
what outcome was observed
```

`MEM_E`:

```text
what management change caused which response
```

The same yield observation may support both, but it must not become two independent causal votes.

## 2.4 Boundary with Weather

Historical weather class can stratify MEM_D only through an external, governed classifier.

Current weather/forecast belongs Layer 2 and does not rewrite historical performance.

## 2.5 Boundary with Field Rating

`Field Rating` remains a separate product construct with its own method, author, scale and provenance.

It is not a facet summed into MEM_D.

---

# 3. CURRENT LIVE RUNTIME — ЩО СИЛЬНЕ І ЩО ПОТРЕБУЄ РЕМОНТУ

## 3.1 Current seven measurements

Current `fieldFactorMeasurements.ts` already separates:

```text
YIELD_INDEX_GENERAL
YIELD_INDEX_BY_CROP
CV_RAW
CV_INDEX
INDEX_FLOOR
INDEX_CEILING
DRY_YEAR_DELTA
```

Це сильний фундамент.

## 3.2 Current annual formula

```text
annual index
=
field yield
/
median yield of same raw crop name
in same year
on same farm
```

## 3.3 Current general formula

```text
YIELD_INDEX_GENERAL
=
median of annual indices
```

## 3.4 Current compression defect

`fieldFactor.ts` потім бере лише `YIELD_INDEX_GENERAL` і створює один state:

```text
>= 1.070 → LOCAL_PERFORMANCE_HIGH  → CAPACITY / SUPPORTS
<= 0.727 → LOCAL_PERFORMANCE_LOW   → LIMITATION / CONSTRAINS
else     → LOCAL_PERFORMANCE_TYPICAL
```

Це повторно стискає сім різних measurements в один directional verdict.

Final v1 це прибирає.

## 3.5 Current crop identity defect

Current denominator uses:

```text
cropRaw
```

not canonical `cropId`.

Two spelling variants can split one real peer population.

## 3.6 Current reference-set version is incomplete

Current `ReferenceSetV1` stores:

```text
fields
years
cropScope
denominator text
version
```

but does not store the exact peer observation IDs for each annual denominator.

Final v1 requires exact membership.

## 3.7 Current floor/ceiling wording is too strong

Current:

```text
INDEX_FLOOR = min annual index
INDEX_CEILING = max annual index
```

The code comment says minimum “вирішує потребу в стабільному гібриді”.

A literal one-season minimum cannot own that conclusion.

Final names:

```text
OBSERVED_MIN_INDEX
OBSERVED_MAX_INDEX
```

## 3.8 Current Field Rating leak

Current MEM_D `native_measurements` includes:

```text
рейтинг Власника
unit = бал з 20
```

But current ГОСПОДАРСТВО-ПІЛОТ source is populated 1–10 and scale authority is unresolved.

Final MEM_D removes Rating from its native measurements and references a separate carrier only.

## 3.9 Current DRY_YEAR_DELTA behavior

`buildFieldMeasurements()` can calculate the delta if `yearClasses` are supplied.

`buildFieldFactor()` currently calls it without year classes.

Therefore current:

```text
DRY_YEAR_DELTA = UNRESOLVED
```

This is correct and remains so until a validated historical classifier exists.

---

# 4. YIELD OBSERVATION — PRIMARY FACT ATOM

No calculation is better than its yield observations.

## 4.1 Canonical carrier

```yaml
yield_observation:
  observation_id:
  field_id:
  season_year:

  crop_raw:
  crop_id:
  crop_identity_status:

  yield_value:
  yield_unit:

  yield_basis:
    GRAIN_STANDARD_MOISTURE
    GRAIN_REPORTED_MOISTURE
    DRY_MATTER
    FRESH_BIOMASS
    SEED_YIELD
    OTHER
    UNKNOWN

  measured_moisture_pct:
  standard_moisture_pct:
  moisture_conversion_ref:

  harvested_area_ha:
  field_area_ha:
  harvest_completeness:

  source_method:
    WEIGHBRIDGE
    CLEANED_YIELD_MONITOR
    RAW_YIELD_MONITOR
    FARM_RECORD
    USER_DECLARED
    ESTIMATED
    OTHER
    UNKNOWN

  calibration_ref:
  cleaning_ref:
  spatial_scope:
  source_ref:
  value_origin:
  uncertainty:
  disposition:
```

## 4.2 Observation dispositions

```text
USABLE
PROVISIONAL
HELD
CONFLICTED
SUPERSEDED
UNKNOWN
```

## 4.3 Missing ≠ zero

```text
blank / null
→ MISSING
```

A real whole-field crop failure may be:

```text
yield = 0
CROP_FAILURE_OBSERVED
```

These are different facts.

## 4.4 Partial harvest

Yield from:

- one part of field;
- test plot;
- unfinished harvest;
- only clean pass data;

does not automatically represent whole-field outcome.

## 4.5 Yield-monitor quality

Raw combine yield-monitor data can contain:

- flow-delay errors;
- start/end pass errors;
- overlap;
- wrong swath width;
- speed anomalies;
- GPS errors;
- calibration errors;
- moisture errors.

If a field yield is derived from a yield monitor, cleaning/calibration status is load-bearing.

No silent promotion:

```text
RAW_YIELD_MONITOR
→ CLEANED_WHOLE_FIELD_YIELD
```

---

# 5. DATA LADDER

## 5.1 Premium

```text
weighbridge / calibrated whole-field mass
+ verified harvested area
+ moisture basis
+ crop identity
+ date/source
```

or:

```text
cleaned/calibrated yield-monitor data
+ reconciliation to whole-field mass
+ documented filters
```

## 5.2 Standard

```text
farm-record whole-field yield
+ field/crop/year identity
+ harvested area
+ declared basis
```

## 5.3 Partial

Yield exists, but one or more are missing:

- moisture basis;
- harvested area;
- measurement method;
- whole-field completeness;
- crop canonical identity.

## 5.4 Declared

User says:

```text
“поле дало 6.2 т/га”
```

This is usable as `USER_DECLARED`, not silently `MEASURED`.

## 5.5 Held

Examples:

- yield/crop mismatch;
- impossible unit;
- denominator area unknown;
- partial harvest represented as whole field;
- conflicting source values unresolved.

---

# 6. CROP IDENTITY AND YIELD BASIS

## 6.1 Canonical crop ID

Peer grouping uses:

```text
crop_id
```

not `cropRaw`.

`cropRaw` remains provenance.

## 6.2 Crop mismatch

```text
wheat grain yield
```

cannot share reference set with:

```text
wheat silage biomass
```

## 6.3 Moisture basis

Two grain yields reported at different moisture bases are not automatically comparable.

Any conversion creates:

```text
DERIVED observation
```

with explicit formula/version.

## 6.4 Unknown basis

Unknown basis does not always make an observation unusable for a farm-local history if all source records follow one consistent convention.

But that convention must be declared and uncertainty visible.

---

# 7. PEER ELIGIBILITY / REFERENCE SET

## 7.1 Required peer match

Canonical annual comparison requires:

```text
same farm/reference population
same calendar year
same canonical crop
compatible yield basis
compatible production regime where material
valid observation disposition
```

Potential material regimes include:

```text
IRRIGATED
RAINFED
OTHER materially different systems
```

Do not split by every management detail.

Split only where the comparator would otherwise become agronomically misleading.

## 7.2 Exact reference set

For each annual index store:

```yaml
annual_reference_set:
  reference_set_id:
  farm_id:
  season_year:
  crop_id:
  production_regime:

  peer_observation_ids: []
  peer_field_ids: []
  peer_n:

  weighting_policy:
  denominator_method:
  inclusion_policy:
  quality_filter_version:

  input_hash:
  version:
```

## 7.3 No vague “same farm” provenance

Every denominator must be replayable from exact observation IDs.

## 7.4 Peer support maturity

Final v1:

```text
peer_n = 1
→ SELF_ONLY / HOLD

peer_n = 2–3
→ VERY_WEAK_REFERENCE

peer_n = 4
→ PROVISIONAL_REFERENCE

peer_n >= 5
→ SUPPORTED_REFERENCE
```

These are `PROVISIONAL_LOCAL@PEER_SUPPORT_V1`, not universal statistical laws.

---

# 8. DENOMINATOR — UNWEIGHTED MEDIAN

Final v1 keeps:

```text
unweighted median of eligible field observations
```

## 8.1 Why unweighted

The subject is a Field.

Each eligible Field contributes one peer observation.

Area weighting would answer a different question:

> What yield level dominates farm production area?

That is useful elsewhere, but it is not the same field-relative comparator.

## 8.2 Median

Median is robust against one extreme peer value.

It remains sensitive to:

- small peer sets;
- ties;
- observation quality;
- crop identity errors.

## 8.3 Area-weighted sensitivity

May be calculated as an optional audit scenario.

It does not silently replace the canonical denominator.

---

# 9. SELF-INCLUSION POLICY

Current denominator includes the subject field.

Final v1 **keeps inclusive farm median as canonical** because all peers in a crop×year share one common denominator.

## 9.1 Why not silently switch to leave-one-out

Leave-one-out would give every field a different denominator.

That may be useful as a sensitivity check, but it weakens the common-reference property.

## 9.2 Mandatory sensitivity diagnostic

For every annual observation:

```text
inclusive_index
leave_one_out_index
self_influence_delta
```

For every general index:

```text
general_inclusive
general_leave_one_out
general_self_influence_delta
```

## 9.3 Interpretation

A material delta does not automatically invalidate the inclusive index.

It lowers reference-set confidence and shows small-peer sensitivity.

---

# 10. ANNUAL RELATIVE INDEX

## 10.1 Formula

For Field `f`, crop `c`, year `y`:

```text
YI(f,c,y)
=
Yield(f,c,y)
/
Median[Yield(peers,c,y)]
```

## 10.2 Reference anchor

```text
1.000
=
farm peer median for that crop/year
```

## 10.3 Denominator zero

If denominator is zero or invalid:

```text
ANNUAL_INDEX = UNKNOWN
```

No division fallback.

## 10.4 Annual index provenance

Store:

- numerator observation;
- denominator peer set;
- formula/method;
- peer n;
- inclusion policy;
- quality flags.

---

# 11. GENERAL RELATIVE INDEX

## 11.1 Formula

```text
GENERAL_RELATIVE_INDEX
=
median of valid annual relative indices
```

## 11.2 Weighting

Each valid season gets one observation.

This is:

```text
equal-season weighting
```

not:

```text
equal-crop weighting
```

## 11.3 Meaning

It answers:

> Across observed seasons and crops, where did this Field usually sit relative to its same-crop peers in the same year?

It does not answer:

- future performance;
- crop-independent biological potential;
- management quality;
- soil capacity.

## 11.4 Crop-composition caveat

Different fields can have different crop mixes.

Crop normalization reduces, but does not erase, crop-composition and peer-quality effects.

Therefore crop-specific facets are mandatory.

---

# 12. CROP-SPECIFIC RELATIVE PERFORMANCE

## 12.1 Formula

```text
CROP_SPECIFIC_RELATIVE_INDEX[crop]
=
median annual indices for that crop on that Field
```

## 12.2 Always preserve the observations

Final v1 does not hide crop history just because n is small.

```text
n = 1
→ SINGLE_CROP_OBSERVATION

n = 2
→ EXPLORATORY_CROP_DESCRIPTOR

n = 3–4
→ PROVISIONAL_CROP_DESCRIPTOR

n >= 5
→ SUPPORTED_CROP_DESCRIPTOR
```

## 12.3 Current code repair

Current code returns crop-specific index only at:

```text
n >= 3
```

Final v1:

- retains point observations for n=1;
- may display n=2 median as exploratory;
- does not create a strong state before sufficient support.

## 12.4 Candidate relevance

A wheat-specific descriptor is not a direct input for a maize candidate.

Cross-crop transfer requires a named mechanism.

---

# 13. RAW VARIABILITY VS RELATIVE STABILITY

## 13.1 `RAW_YIELD_CV`

```text
CV_RAW[crop]
=
sample SD of raw crop yield
/
mean raw crop yield
```

It reflects:

- weather/year variation;
- field response;
- management;
- measurement variation.

## 13.2 `RELATIVE_INDEX_CV`

```text
CV_INDEX[crop]
=
sample SD of annual relative indices
/
mean annual relative index
```

It better describes how the Field’s **relative farm position** moved.

## 13.3 They are not interchangeable

```text
high CV_RAW
+
low CV_INDEX
```

can mean:

> farm yields moved strongly by year, while the Field stayed relatively stable versus peers.

## 13.4 No generic “stability score”

Final names:

```text
RAW_YIELD_CV
RELATIVE_INDEX_CV
```

Do not compress them to one `STABILITY`.

## 13.5 Sample support

```text
n = 1
→ UNRESOLVED

n = 2
→ EXPLORATORY_TWO_POINT_SPREAD

n = 3–4
→ PROVISIONAL

n >= 5
→ SUPPORTED_DESCRIPTOR
```

---

# 14. OBSERVED EXTREMES — RENAME CURRENT FLOOR/CEILING

## 14.1 Accepted facts

```text
OBSERVED_MIN_INDEX
OBSERVED_MAX_INDEX
```

Each carries:

- value;
- year;
- crop;
- observation ID;
- data-quality status;
- event context.

## 14.2 Why “floor” is too strong

One minimum can be driven by:

- hail;
- harvest error;
- partial harvest;
- crop failure;
- unusual management;
- yield-monitor artifact.

It is an observed historical extreme.

It is not a proven lower biological bound.

## 14.3 Why “ceiling” is too strong

One maximum is not a proven attainable potential.

## 14.4 Current implementation change

Rename:

```text
INDEX_FLOOR   → OBSERVED_MIN_INDEX
INDEX_CEILING → OBSERVED_MAX_INDEX
```

Remove causal statement:

```text
“minimum decides need for stable hybrid”
```

from persistent measurement method.

---

# 15. ROBUST TAIL DESCRIPTORS — DO NOT MISNAME THEM FLOOR/CEILING

Final v1 adds:

```text
LOWER_HINGE_INDEX
UPPER_HINGE_INDEX
```

## 15.1 Method

Tukey-hinge style:

- sort valid annual indices;
- lower hinge = median of lower half;
- upper hinge = median of upper half;
- for odd n, the overall median is included in both halves;
- require `n >= 5`.

## 15.2 Meaning

These are robust lower/upper historical regions.

They are not physical floors/ceilings.

## 15.3 Quantile method is part of the contract

Different software can produce different small-sample quantiles.

Method/version must be explicit.

---

# 16. ANCHORED POSITION — RETAIN, BUT NEUTRALIZE

Current thresholds:

```text
LOW anchor  = 0.727
HIGH anchor = 1.070
```

Provenance:

```text
translation of Owner 20-point scale
via regression on 147 fields
```

## 16.1 Status

```text
PROVISIONAL_LOCAL
VERSIONED
TRANSFERABILITY_PARTIAL
```

They are the strongest current empirical anchor in the project, but not universal agronomic truth.

## 16.2 Final state names

```text
BELOW_LOCAL_LOW_ANCHOR
BETWEEN_LOCAL_ANCHORS
ABOVE_LOCAL_HIGH_ANCHOR
```

## 16.3 No direction

```text
ABOVE_LOCAL_HIGH_ANCHOR
≠ CAPACITY
≠ SUPPORTS all decisions

BELOW_LOCAL_LOW_ANCHOR
≠ LIMITATION
≠ BLOCK
```

## 16.4 Point vs interval

Store:

```text
ANCHOR_POINT_POSITION
ANCHOR_INTERVAL_STATUS
```

An interval crossing a threshold prevents a strong separation claim.

---

# 17. RELATIVE RANK AND FIVE GROUPS

Owner decision:

```text
rank/group is shown even when intervals overlap
```

Uncertainty remains separate.

## 17.1 Rank

Ascending general relative index.

Ties use:

```text
MIDRANK
```

No arbitrary field-ID tie-break.

## 17.2 Plot position

```text
p = (midrank - 0.5) / N
```

## 17.3 Five groups

```text
p <= 0.20 → VERY_LOW
p <= 0.40 → LOW
p <= 0.60 → MID
p <= 0.80 → HIGH
else      → VERY_HIGH
```

## 17.4 Meaning

These groups mean only:

> ordinal position inside this exact versioned reference population for this exact metric.

They do not mean:

- 5 physical classes;
- yield potential tiers;
- severity;
- decision Force.

## 17.5 Minimum comparison population

For a five-group display:

```text
reference population N >= 5
```

If smaller:

```text
rank may be shown
5-group = UNRESOLVED_REFERENCE_LT5
```

---

# 18. BOOTSTRAP UNCERTAINTY

Point estimates alone are insufficient.

## 18.1 Final v1 method

```text
METHOD:
JOINT_CALENDAR_YEAR_CLUSTER_BOOTSTRAP

replicates:
5000

interval:
two-sided 90% percentile interval

seed:
deterministic hash(method_version + reference_set_version)
```

## 18.2 Why cluster by calendar year

All fields share annual weather/context and crop×year denominators.

Joint year resampling preserves that common seasonal structure better than independently bootstrapping each Field.

## 18.3 What this interval captures

```text
historical-season sampling variability
conditional on the accepted annual index observations
```

## 18.4 What it does not capture

- yield measurement error;
- crop identity error;
- peer-set bias;
- unobserved future climates;
- field-boundary error;
- management causal uncertainty.

These remain separate uncertainty axes.

## 18.5 Bootstrap and extremes

Do not use ordinary bootstrap to pretend min/max are stable bounds.

Tail-dependent statistics need different treatment.

---

# 19. REFERENCE SEPARATION

For general relative index:

```text
ABOVE_REFERENCE_BAND
if bootstrap lower bound > 1.0

BELOW_REFERENCE_BAND
if bootstrap upper bound < 1.0

WITHIN_REFERENCE_BAND
if interval includes 1.0
```

This is separate from the five relative groups.

A Field may be:

```text
VERY_HIGH relative group
+
WITHIN_REFERENCE_BAND
```

That is not a contradiction.

It means:

> point rank is near the top, but available history does not separate it confidently from the farm reference.

---

# 20. BOOTSTRAP RANK INTERVAL

For each bootstrap replicate:

1. compute one general median per Field;
2. midrank all Fields;
3. preserve ties;
4. record rank/group.

Store:

```text
RANK_P05
RANK_P95
RANK_SPAN
RANK_SPAN_FRACTION
SAME_GROUP_PROBABILITY
```

## 20.1 Rank-span fraction

```text
rank_span_fraction
=
(rank_p95 - rank_p05)
/
(N - 1)
```

---

# 21. SEPARATION CONFIDENCE — EXACT v1 METHOD

This confidence describes **ordinal rank stability**, not physical or agronomic distance.

`PROVISIONAL_LOCAL@MEMD_SEPARATION_V1`:

```text
rank_span_fraction <= 0.10 → VERY_HIGH
<= 0.20                    → HIGH
<= 0.35                    → MODERATE
<= 0.50                    → LOW
> 0.50                     → VERY_LOW
```

Also store:

```text
same_group_probability
```

without converting it into another decision score.

## 21.1 Important nuance

A stable tie can have a relatively narrow rank interval while still being:

```text
WITHIN_REFERENCE_BAND
```

Therefore UI shows:

```text
group
rank interval
separation confidence
reference separation
```

together.

---

# 22. SAMPLE MATURITY

Maturity and separation answer different questions.

## 22.1 History support

```text
n = 0      → UNRESOLVED
n = 1      → OBSERVED_ONLY
n = 2–4    → PROVISIONAL
n >= 5     → SUPPORTED_DESCRIPTOR
```

## 22.2 Peer support

Stored separately by annual reference set.

## 22.3 Crop-specific maturity

Same n ladder, per crop.

## 22.4 Overall compact maturity

UI may show a compact ceiling derived from the weakest load-bearing axis.

Machine truth retains all axes:

```text
observation quality
history n
peer support
crop identity
reference-set quality
uncertainty
```

## 22.5 ГОСПОДАРСТВО-ПІЛОТ nuance

All general descriptors have:

```text
n = 8
→ SUPPORTED_DESCRIPTOR
```

But statistical separation remains mostly very low.

This is valid:

```text
enough history to describe
not enough separation to distinguish strongly
```

---

# 23. HISTORICAL STRESS RESPONSE

Final top-level facet:

```text
HISTORICAL_STRESS_RESPONSE
```

`DRY_YEAR_DELTA` is one possible measurement inside it.

## 23.1 Current status

```text
UNRESOLVED
```

for all ГОСПОДАРСТВО-ПІЛОТ Fields.

## 23.2 External classifier requirement

MEM_D does not classify years internally.

It receives:

```yaml
historical_year_context:
  weather_zone_id:
  series_id:
  season_year:
  crop_scope:
  descriptor_values:
  class:
  method_id:
  method_version:
  uncertainty:
```

## 23.3 Anti-circularity

Year class must not use:

- Field yield;
- farm yield;
- rank;
- the outcome being explained.

## 23.4 Parallel descriptors

Potential future descriptors:

- rainfall rank;
- longest rain gap;
- critical-window gap;
- heat days;
- crop-window water deficit;
- measured starting soil water.

No one universal DRY/NORMAL/WET label must erase them.

## 23.5 Minimum class support

Current legacy minimum:

```text
>=2 dry
>=2 normal
```

may calculate an exploratory delta.

Final maturity:

```text
2 per class → EXPLORATORY
3 per class → PROVISIONAL
>=4 per class → SUPPORTED_DESCRIPTOR
```

Exact classifier remains a separate research contract.

---

# 24. FIELD RATING FIREWALL

## 24.1 Separate carrier

```yaml
field_rating:
  field_id:
  rating_value:
  raw_value:
  scale_min:
  scale_max:
  method_id:
  author:
  source_ref:
  version:
  uncertainty:
```

## 24.2 Current ГОСПОДАРСТВО-ПІЛОТ conflict

Source workbook values:

```text
1.0–10.0
median 7.1
```

Current code labels:

```text
20-point scale
```

No silent `×2`.

## 24.3 Current empirical divergence

On ГОСПОДАРСТВО-ПІЛОТ:

```text
Pearson Rating vs General Index  = 0.512
Spearman                         = 0.321
```

This proves the carriers are not interchangeable.

## 24.4 Validation allowed

Field Rating may be compared against MEM_D as external validation.

Forbidden circularity:

```text
Yield Index
→ convert to Rating
→ use Rating to validate Yield Index
```

## 24.5 No averaging

```text
high Rating
+
ordinary MEM_D
```

remains a divergence requiring explanation.

---

# 25. FACETS / MACHINE STATES

## 25.1 Observation readiness

```text
YIELD_HISTORY_PRESENT
YIELD_HISTORY_PARTIAL
YIELD_HISTORY_CONFLICTED
YIELD_HISTORY_ABSENT
```

## 25.2 General descriptor

```text
GENERAL_RELATIVE_INDEX_AVAILABLE
GENERAL_RELATIVE_INDEX_PROVISIONAL
GENERAL_RELATIVE_INDEX_UNKNOWN
```

## 25.3 Crop-specific

```text
CROP_SINGLE_OBSERVATION
CROP_DESCRIPTOR_EXPLORATORY
CROP_DESCRIPTOR_PROVISIONAL
CROP_DESCRIPTOR_SUPPORTED
CROP_DESCRIPTOR_UNKNOWN
```

## 25.4 Anchor

```text
BELOW_LOCAL_LOW_ANCHOR
BETWEEN_LOCAL_ANCHORS
ABOVE_LOCAL_HIGH_ANCHOR
ANCHOR_POSITION_UNKNOWN
```

## 25.5 Reference separation

```text
BELOW_REFERENCE_BAND
WITHIN_REFERENCE_BAND
ABOVE_REFERENCE_BAND
REFERENCE_SEPARATION_UNKNOWN
```

## 25.6 Relative group

```text
VERY_LOW
LOW
MID
HIGH
VERY_HIGH
RELATIVE_GROUP_UNKNOWN
```

## 25.7 Tail

```text
OBSERVED_MIN_AVAILABLE
OBSERVED_MAX_AVAILABLE
HINGES_AVAILABLE
TAIL_DESCRIPTOR_PROVISIONAL
TAIL_DESCRIPTOR_UNKNOWN
```

## 25.8 Stress

```text
STRESS_RESPONSE_AVAILABLE
STRESS_RESPONSE_EXPLORATORY
STRESS_RESPONSE_UNRESOLVED
```

---

# 26. NO UNIVERSAL FORCE FROM MEM_D

Persistent MEM_D:

```text
direction = NEUTRAL
state_type = MEMORY
```

## 26.1 Forbidden

```text
high general index
→ more N
→ higher seeding rate
→ intensive hybrid
```

without a named mechanism.

## 26.2 Allowed named mechanisms

### `CROP_SPECIFIC_HISTORICAL_FIT`

```text
candidate crop
× crop-specific relative history
× sample maturity
× current constraints
```

### `DOWNSIDE_HISTORY_CONTEXT`

```text
observed minimum / lower hinge
× current risk-sensitive decision
× event quality
```

### `RELATIVE_STABILITY_CONTEXT`

```text
CV_INDEX
× decision requiring consistency
× crop match
```

### `HISTORICAL_STRESS_RESPONSE_CONTEXT`

Only after validated weather classifier.

## 26.3 Tie-break role

Small MEM_D differences may break a tie only:

- inside one task;
- after higher-priority causal constraints;
- with adequate separation/maturity;
- without double counting.

---

# 27. SHARED LINEAGE / DOUBLE COUNTING

## 27.1 One annual-index lineage

These derive from the same annual index sequence:

```text
GENERAL_RELATIVE_INDEX
CROP_SPECIFIC_RELATIVE_INDEX
CV_INDEX
OBSERVED_MIN/MAX
HINGES
RANK/GROUP
ANCHOR POSITION
BOOTSTRAP INTERVAL
```

They are not independent votes.

## 27.2 Rank/group is a view

```text
general index
→ rank/group
```

Rank does not add evidence.

## 27.3 Stress delta

```text
annual indices
+ weather classifier
→ stress response
```

Do not add general index + dry delta as two performance votes in the same task without explicit mechanism.

## 27.4 Field Rating lineage unknown

If Rating was historically built partly from yields, it may overlap with MEM_D.

Until Rating method is known:

```text
NO INDEPENDENCE CLAIM
```

## 27.5 MEM_E

A management-response estimate using the same yield observations does not automatically stack with MEM_D historical performance.

---

# 28. LOCAL CALIBRATION

## 28.1 What can be calibrated

- denominator choice;
- inclusive vs leave-one-out sensitivity;
- anchor thresholds;
- peer-support maturity;
- crop-specific transferability;
- rank stability method;
- weather-conditioned response;
- Rating relationship;
- observation-quality effects.

## 28.2 No future-label calibration

Do not optimize MEM_D to predict future yield and then call it historical memory.

Predictive research may exist elsewhere, but `NO YIELD PREDICTION` remains binding here.

## 28.3 Out-of-sample validation

Any new threshold/mapping needs:

- separate farm/period;
- method version;
- decision consequence;
- Owner review.

---

# 29. RECALCULATION TRIGGERS

Trigger a new MEM_D candidate on:

- yield observation add/edit/delete;
- yield-quality status change;
- crop identity correction;
- moisture/yield-basis correction;
- harvested-area correction;
- peer eligibility change;
- reference-population change;
- new field added/removed;
- denominator method version;
- anchor parameter version;
- bootstrap method version;
- Field split/merge;
- historical weather classifier version;
- source adjudication.

## 29.1 Current weather is not a trigger

Current weather changes Layer 2.

It does not rewrite historical memory.

## 29.2 Reference-set changes are global

Adding/removing/correcting one peer can alter multiple annual denominators and all dependent field summaries.

Every affected Field gets:

```text
RECALCULATE
→ CANDIDATE
→ delta
→ HUMAN CONFIRM
→ CURRENT
→ old CURRENT = SNAPSHOT
```

---

# 30. SPLIT / MERGE

## 30.1 Split

Historical yield can be inherited only with explicit lineage.

```text
SPLIT_ANCESTOR(parent_field_id)
```

If parent yield represented the whole old polygon:

- children may inherit contextual history;
- not as independent measured child observations.

State:

```text
REFERENCE_CONTINUITY_LIMITED
```

unless 1:1 spatial mapping exists.

## 30.2 Spatial yield map

If cleaned spatial yield data exist, observations may be reaggregated to child geometry.

That creates new derived child observations with lineage.

## 30.3 Merge

Different parent yields in the same year remain spatially distinct.

Do not average without a governed area-weighted aggregation method and compatible basis.

---

# 31. METHODS / PARAMETERS

Required registry entries:

```text
MEMD-M01  yield-observation identity
MEMD-M02  yield basis / moisture basis
MEMD-M03  harvested-area completeness
MEMD-M04  yield-source quality
MEMD-M05  canonical crop identity
MEMD-M06  peer eligibility
MEMD-M07  peer-support maturity
MEMD-M08  unweighted median denominator
MEMD-M09  inclusive-reference policy
MEMD-M10  leave-one-out sensitivity
MEMD-M11  annual relative index
MEMD-M12  reference-set version/hash
MEMD-M13  general relative index
MEMD-M14  crop-specific relative index
MEMD-M15  raw yield CV
MEMD-M16  relative index CV
MEMD-M17  observed min/max
MEMD-M18  Tukey hinges
MEMD-M19  anchored position
MEMD-M20  5-group midrank mapping
MEMD-M21  joint year-cluster bootstrap
MEMD-M22  reference separation
MEMD-M23  bootstrap rank interval
MEMD-M24  separation confidence
MEMD-M25  sample maturity
MEMD-M26  Field Rating interface
MEMD-M27  historical stress interface
MEMD-M28  split/merge lineage
MEMD-M29  local calibration
MEMD-M30  Data Gap routing
```

## 31.1 Explicit parameters

```text
PARAM.MEMD.ANCHOR_LOW@v1             = 0.727
PARAM.MEMD.ANCHOR_HIGH@v1            = 1.070
PARAM.MEMD.BOOTSTRAP_REPLICATES@v1   = 5000
PARAM.MEMD.BOOTSTRAP_INTERVAL@v1     = 90%
PARAM.MEMD.GROUP_BOUNDARIES@v1       = 0.20 / 0.40 / 0.60 / 0.80
PARAM.MEMD.SEPARATION_SPANS@v1       = 0.10 / 0.20 / 0.35 / 0.50
PARAM.MEMD.HISTORY_SUPPORTED_N@v1    = 5
PARAM.MEMD.PEER_SUPPORTED_N@v1       = 5
PARAM.MEMD.HINGE_MIN_N@v1            = 5
```

All nontrivial boundaries are:

```text
PROVISIONAL_LOCAL
versioned
Owner-approved
```

unless a stronger authority is established.

---

# 32. DATA GAPS / DATA OWNERS

## `DG-MEMD-01 · YIELD SOURCE METHOD`

Need:

```text
weighbridge / yield monitor / declared / other
```

## `DG-MEMD-02 · MOISTURE BASIS`

Need crop/source-specific basis.

## `DG-MEMD-03 · HARVESTED AREA`

Need whole-field vs partial-harvest truth.

## `DG-MEMD-04 · YIELD-MONITOR CLEANING`

If monitor-derived:

- calibration;
- flow delay;
- overlaps;
- swath;
- outlier filters;
- whole-field reconciliation.

## `DG-MEMD-05 · CANONICAL CROP ID`

Current runtime comparator uses `cropRaw`.

## `DG-MEMD-06 · PEER REGIME`

Need whether irrigated/rainfed or other regime must split the reference.

## `DG-MEMD-07 · OBSERVATION EXCEPTIONS`

Need structured reasons:

- crop failure;
- hail;
- partial harvest;
- replant;
- abandoned area;
- measurement defect.

## `DG-MEMD-08 · FIELD RATING SCALE`

Current source 1–10 vs product 20-point contract.

## `DG-MEMD-09 · HISTORICAL WEATHER CLASSIFIER`

Need:

- Weather Zone binding;
- series ID;
- method;
- long enough historical context;
- no yield leakage.

## `DG-MEMD-10 · FIELD LINEAGE`

Need split/merge ancestry and spatial continuity.

## `DG-MEMD-11 · SECOND FARM VALIDATION`

Needed for threshold/rank/maturity transferability.

## Data Owners

```text
Yield observation / harvested area:
  Farm History / Operations / Harvest evidence

Crop identity:
  Data Foundation

Field identity / lineage:
  Spatial Data Foundation

Historical weather context:
  Weather evidence layer

Method / parameters:
  Field Factor Method Owner = Owner

Field Rating:
  Rating Method Owner / Owner
```

---

# 33. ГОСПОДАРСТВО-ПІЛОТ v0.1 — EXACT BASELINE

Current workbook:

```text
Fields               21
Calendar years        2018–2025
Yield observations    168
Observations/Field    8
Crops                 5
```

Crop observations:

```text
winter wheat   46
sunflower      42
maize          38
winter rape    26
spring barley  16
```

All current yield values are recorded to one decimal place.

This quantization contributes to ties.

## 33.1 Current peer-set support

There are:

```text
31 crop×year peer sets
```

| Peer fields in crop×year | Crop×year groups | Yield observations | Final maturity |
|---:|---:|---:|---|
| №4 | 19 | 76 | `PROVISIONAL_REFERENCE_N4` |
| №5 | 5 | 25 | `SUPPORTED_REFERENCE_N5PLUS` |
| №8 | 2 | 16 | `SUPPORTED_REFERENCE_N5PLUS` |
| №9 | 3 | 27 | `SUPPORTED_REFERENCE_N5PLUS` |
| №12 | 2 | 24 | `SUPPORTED_REFERENCE_N5PLUS` |

Thus:

```text
76 / 168 annual indices
```

stand on exactly four peer Fields and are `PROVISIONAL_REFERENCE_N4`.

## 33.2 Current exact ties

```text
29 / 168 annual indices = exactly 1.000
6 / 21 general indices  = exactly 1.000
```

These ties must use midrank.

No arbitrary ordering.

---

# 34. ГОСПОДАРСТВО-ПІЛОТ GENERAL PERFORMANCE

Current general-index range:

```text
0.871–1.109
```

Current anchored state:

```text
0 BELOW_LOW
20 BETWEEN_ANCHORS
1 ABOVE_HIGH_ANCHOR
```

The one point estimate above the high anchor is:

```text
cf09 = 1.109
```

But its 90% bootstrap interval still includes 1.0:

```text
0.949–1.131
```

Therefore:

```text
ANCHOR_POINT_POSITION = ABOVE_LOCAL_HIGH_ANCHOR
REFERENCE_SEPARATION  = WITHIN_REFERENCE_BAND
```

Both facts must be shown.

---

# 35. ГОСПОДАРСТВО-ПІЛОТ FIVE-GROUP DISTRIBUTION

Using midrank and tie preservation:

```text
VERY_LOW   4
LOW        4
MID        6
HIGH       3
VERY_HIGH  4
```

The six exact `1.000` Fields remain one tied MID group.

No forced split.

---

# 36. ГОСПОДАРСТВО-ПІЛОТ BOOTSTRAP RESULT — NEW FINAL PASS

Method used for this contract:

```text
5000 joint calendar-year cluster bootstrap replicates
90% percentile intervals
deterministic seed 20260825
```

Result:

```text
21 / 21 general-index intervals include 1.000
```

Thus:

```text
21 / 21 = WITHIN_REFERENCE_BAND
```

This reproduces the earlier independent audit conclusion with a joint-year bootstrap formulation.

## 36.1 Rank stability

Using the final rank-span method:

```text
VERY_LOW separation confidence  18
LOW                              2
MODERATE                         1
HIGH                             0
VERY_HIGH                        0
```

This describes ordinal rank stability only.

It does not override:

```text
21/21 WITHIN_REFERENCE_BAND
```

---

# 37. ГОСПОДАРСТВО-ПІЛОТ FIELD TABLE

| Field | General | Anchor | Group | 90% CI | Rank 90% | Sep. | Rating raw | Observed min–max |
|---|---:|---|---|---|---|---|---:|---|
| `cf15` | 0.871 | `BETWEEN_ANCHORS` | `VERY_LOW` | 0.776–1.085 | 1–19 | `VERY_LOW` | 1 | 0.730–1.231 |
| `cf19` | 0.891 | `BETWEEN_ANCHORS` | `VERY_LOW` | 0.869–1.028 | 2–13 | `VERY_LOW` | 3.9 | 0.846–1.375 |
| `cf11` | 0.914 | `BETWEEN_ANCHORS` | `VERY_LOW` | 0.821–1.114 | 3–20 | `VERY_LOW` | 2.6 | 0.804–1.187 |
| `cf07` | 0.920 | `BETWEEN_ANCHORS` | `VERY_LOW` | 0.811–1.062 | 2–17 | `VERY_LOW` | 1.6 | 0.742–1.156 |
| `cf17` | 0.943 | `BETWEEN_ANCHORS` | `LOW` | 0.881–1.130 | 1–21 | `VERY_LOW` | 7.2 | 0.815–1.321 |
| `cf10` | 0.949 | `BETWEEN_ANCHORS` | `LOW` | 0.876–1.066 | 2–18.5 | `VERY_LOW` | 7.6 | 0.865–1.320 |
| `cf18` | 0.970 | `BETWEEN_ANCHORS` | `LOW` | 0.896–1.110 | 3–20 | `VERY_LOW` | 7 | 0.822–1.172 |
| `cf06` | 0.973 | `BETWEEN_ANCHORS` | `LOW` | 0.940–1.136 | 6–21 | `VERY_LOW` | 9.2 | 0.844–1.320 |
| `cf01` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 0.920–1.063 | 4–17 | `VERY_LOW` | 7.1 | 0.776–1.143 |
| `cf02` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 1.000–1.066 | 10–18.5 | `LOW` | 9.4 | 0.917–1.185 |
| `cf05` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 0.920–1.057 | 4–15.5 | `VERY_LOW` | 6.9 | 0.776–1.143 |
| `cf08` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 0.938–1.057 | 6–17 | `VERY_LOW` | 7.4 | 0.929–1.079 |
| `cf12` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 0.938–1.049 | 6–15.5 | `LOW` | 7.1 | 0.929–1.064 |
| `cf14` | 1.000 | `BETWEEN_ANCHORS` | `MID` | 1.000–1.061 | 10–16 | `MODERATE` | 9.4 | 0.917–1.185 |
| `cf04` | 1.006 | `BETWEEN_ANCHORS` | `HIGH` | 0.869–1.158 | 3–20 | `VERY_LOW` | 8.2 | 0.768–1.207 |
| `cf13` | 1.030 | `BETWEEN_ANCHORS` | `HIGH` | 0.874–1.093 | 1–19 | `VERY_LOW` | 7.5 | 0.793–1.193 |
| `cf16` | 1.031 | `BETWEEN_ANCHORS` | `HIGH` | 0.868–1.179 | 2–21 | `VERY_LOW` | 7.5 | 0.768–1.196 |
| `cf20` | 1.043 | `BETWEEN_ANCHORS` | `VERY_HIGH` | 0.844–1.109 | 1–20 | `VERY_LOW` | 6.2 | 0.714–1.124 |
| `cf21` | 1.056 | `BETWEEN_ANCHORS` | `VERY_HIGH` | 0.889–1.084 | 3–19 | `VERY_LOW` | 6.8 | 0.793–1.174 |
| `cf03` | 1.062 | `BETWEEN_ANCHORS` | `VERY_HIGH` | 0.709–1.100 | 1–20 | `VERY_LOW` | 1.3 | 0.678–1.130 |
| `cf09` | 1.109 | `ABOVE_HIGH_ANCHOR` | `VERY_HIGH` | 0.949–1.131 | 8–21 | `VERY_LOW` | 10 | 0.776–1.154 |

### How to read

```text
Group
→ point-estimate ordinal position

90% CI
→ historical-season uncertainty around general index

Rank 90%
→ bootstrap rank interval

Sep.
→ stability of ordinal rank, not agronomic effect

Observed min–max
→ historical extrema, not physical floor/ceiling
```

---

# 38. SELF-INCLUSION SENSITIVITY — NEW AUDIT RESULT

Current method uses an inclusive median.

A leave-one-out audit on ГОСПОДАРСТВО-ПІЛОТ shows:

```text
median absolute change in general index  ≈ 0.024
mean absolute change                     ≈ 0.026
maximum absolute change                  ≈ 0.068
Fields with |delta| >= 0.03              7
Fields with |delta| >= 0.05              6
```

Under the same old `1.070` high anchor:

```text
inclusive method:
1 HIGH

leave-one-out sensitivity:
4 HIGH
```

Three additional Fields would cross solely because denominator policy changed:

```text
cf03
cf13
cf21
```

Conclusion:

```text
inclusive shared median remains canonical
leave-one-out must be visible as sensitivity
denominator policy must be versioned
```

---

# 39. CROP-SPECIFIC ГОСПОДАРСТВО-ПІЛОТ MEMORY

Current Field×Crop pairs:

```text
96
```

Current code resolves only:

```text
4 / 96
```

All four have exactly three years and all are winter wheat.

| Field | Crop | n | Crop-specific index | CV raw | CV index | Maturity |
|---|---|---:|---:|---:|---:|---|
| `cf03` | Пшениця озима | 3 | 1.069 | 0.061 | 0.036 | `PROVISIONAL_N3` |
| `cf08` | Пшениця озима | 3 | 0.944 | 0.069 | 0.038 | `PROVISIONAL_N3` |
| `cf12` | Пшениця озима | 3 | 0.944 | 0.069 | 0.038 | `PROVISIONAL_N3` |
| `cf17` | Пшениця озима | 3 | 0.889 | 0.223 | 0.264 | `PROVISIONAL_N3` |

Final interpretation:

```text
all four = PROVISIONAL_N3
```

Not strong crop-fit states.

The other 92 pairs still retain their annual observations and n.

They are not erased.

---

# 40. ГОСПОДАРСТВО-ПІЛОТ VARIABILITY

Current crop-specific CV pairs with `n >= 2`:

```text
68
```

Support:

```text
64 pairs have n = 2
4 pairs have n = 3
0 pairs have n >= 5
```

Therefore:

```text
no ГОСПОДАРСТВО-ПІЛОТ crop-specific CV is a mature stability descriptor
```

Current ranges:

```text
CV_RAW    0.042–0.294
CV_INDEX  0.000–0.337
```

All must remain:

```text
EXPLORATORY / PROVISIONAL
```

---

# 41. ГОСПОДАРСТВО-ПІЛОТ OBSERVED EXTREMES

Across Fields:

```text
lowest observed Field minimum   ≈ 0.678
highest observed Field minimum  ≈ 0.929

lowest observed Field maximum   ≈ 1.064
highest observed Field maximum  = 1.375
```

These are historical extrema.

No current data-quality metadata proves that every extreme is a stable field property.

---

# 42. ГОСПОДАРСТВО-ПІЛОТ FIELD RATING DIVERGENCE

Current source Rating:

```text
range 1.0–10.0
```

Current relation with General Index:

```text
Pearson  0.512
Spearman 0.321
```

Strong divergence example:

```text
cf03
Rating raw = 1.3
General index = 1.062
Point rank = 20 / 21
```

This is exactly why Rating and MEM_D remain separate.

---

# 43. ГОСПОДАРСТВО-ПІЛОТ v0.1 → v0.2 EXPECTED DELTA

## v0.1

One top-level state:

```text
LOCAL_PERFORMANCE_TYPICAL / HIGH / LOW
```

driven only by general point estimate.

## v0.2

All 21 Fields emit a multi-facet bundle:

```text
observation quality
annual indices
exact peer sets
peer support
self-influence sensitivity

general index
crop-specific index
raw/index CV
observed min/max
hinges

anchor point position
reference separation

rank
five-group
bootstrap interval
rank interval
separation confidence
maturity

stress response status
Data Gaps
```

No direct `SUPPORTS / CONSTRAINS`.

---

# 44. GOLDEN CASES

## GC-MEMD01 · missing yield

Input:

```text
yield = null
```

Expected:

```text
MISSING
```

Forbidden:

```text
yield = 0
```

---

## GC-MEMD02 · real zero crop outcome

Whole-field crop failure documented as zero.

Expected:

```text
ZERO_YIELD_OBSERVED
```

with event reason.

Not missing.

---

## GC-MEMD03 · partial harvest

Only 60% field harvested.

Expected:

```text
PARTIAL_HARVEST
whole-field comparator HOLD
```

unless governed aggregation exists.

---

## GC-MEMD04 · raw yield-monitor data

No cleaning/calibration.

Expected:

```text
RAW_YIELD_MONITOR
PROVISIONAL/HOLD
```

---

## GC-MEMD05 · cleaned monitor

Cleaning/provenance documented.

Expected:

```text
CLEANED_YIELD_MONITOR
```

---

## GC-MEMD06 · weighbridge conflict

Weighbridge and monitor whole-field yield differ materially.

Expected:

```text
SOURCE_CONFLICT
```

No average.

---

## GC-MEMD07 · moisture-basis mismatch

Two wheat yields at incompatible moisture bases.

Expected:

```text
not peer-compatible
```

until conversion.

---

## GC-MEMD08 · explicit moisture conversion

Creates derived observation with formula/version.

Raw remains.

---

## GC-MEMD09 · crop alias

```text
Кукурудза
corn
```

same canonical crop ID.

Expected same peer set.

---

## GC-MEMD10 · raw crop names differ, IDs same

No split by spelling.

---

## GC-MEMD11 · crop identity unresolved

Yield remains evidence.

Annual peer index:

```text
UNKNOWN
```

until crop identity resolved.

---

## GC-MEMD12 · one peer only

Field is the only crop observation that year.

Expected:

```text
SELF_ONLY_REFERENCE
annual index HOLD
```

No automatic 1.0.

---

## GC-MEMD13 · two peers

Point may be calculated for audit.

Reference maturity:

```text
VERY_WEAK
```

No load-bearing state.

---

## GC-MEMD14 · four peers

Expected:

```text
PROVISIONAL_REFERENCE_N4
```

---

## GC-MEMD15 · five peers

Expected:

```text
SUPPORTED_REFERENCE_N5PLUS
```

---

## GC-MEMD16 · area-weighted median

May be calculated as sensitivity.

Does not replace unweighted field median silently.

---

## GC-MEMD17 · inclusive median

All fields in crop×year share one denominator.

Expected canonical index.

---

## GC-MEMD18 · leave-one-out sensitivity

Expected separate diagnostic.

No silent denominator switch.

---

## GC-MEMD19 · self-inclusion changes anchor state

Expected:

```text
METHOD_SENSITIVITY
```

not quiet reclassification.

---

## GC-MEMD20 · denominator zero

Expected:

```text
ANNUAL_INDEX_UNKNOWN
```

---

## GC-MEMD21 · general n=1

Expected:

```text
OBSERVED_ONLY
```

No general memory state.

---

## GC-MEMD22 · general n=2

Point estimate visible.

Maturity:

```text
PROVISIONAL
```

---

## GC-MEMD23 · general n=5

Expected:

```text
SUPPORTED_DESCRIPTOR
```

Separation still calculated independently.

---

## GC-MEMD24 · general n=8, broad interval

Expected:

```text
SUPPORTED_DESCRIPTOR
+
LOW/VERY_LOW separation
```

No contradiction.

---

## GC-MEMD25 · crop-specific n=1

Store one annual crop observation.

No crop median state.

---

## GC-MEMD26 · crop-specific n=2

Median may be displayed as exploratory.

No strong mechanism input.

---

## GC-MEMD27 · crop-specific n=3

Expected:

```text
PROVISIONAL_CROP_DESCRIPTOR
```

---

## GC-MEMD28 · crop-specific n=5

Expected:

```text
SUPPORTED_CROP_DESCRIPTOR
```

---

## GC-MEMD29 · high general, low maize-specific

Both facets preserved.

General cannot erase maize-specific result.

---

## GC-MEMD30 · high wheat, low sunflower

Candidate-specific mechanisms read matching crop only.

---

## GC-MEMD31 · high CV_RAW, low CV_INDEX

Expected:

```text
raw outcomes variable
relative farm position stable
```

No one stability score.

---

## GC-MEMD32 · CV n=2

Expected:

```text
EXPLORATORY_TWO_POINT_SPREAD
```

---

## GC-MEMD33 · same CV point, different n

Higher n has higher maturity.

---

## GC-MEMD34 · one catastrophic year

`OBSERVED_MIN_INDEX` records it with year/event.

It does not become physical Field floor.

---

## GC-MEMD35 · bad yield record creates minimum

Quality flag remains.

No silent deletion.

---

## GC-MEMD36 · observed maximum

No future potential claim.

---

## GC-MEMD37 · lower hinge

Robust lower-tail descriptor.

Not named floor.

---

## GC-MEMD38 · upper hinge

Robust upper-tail descriptor.

Not named ceiling.

---

## GC-MEMD39 · n<5 for hinges

Expected:

```text
HINGES_UNRESOLVED
```

---

## GC-MEMD40 · bootstrap interval includes 1

Expected:

```text
WITHIN_REFERENCE_BAND
```

even if point group is VERY_HIGH.

---

## GC-MEMD41 · interval entirely above 1

Expected:

```text
ABOVE_REFERENCE_BAND
```

Still no future prediction.

---

## GC-MEMD42 · interval entirely below 1

Expected:

```text
BELOW_REFERENCE_BAND
```

No universal BLOCK.

---

## GC-MEMD43 · tied point estimates

Use midrank.

Same relative group.

---

## GC-MEMD44 · tie crosses nominal group boundary

Tied fields stay together.

Group counts become unequal.

---

## GC-MEMD45 · all Fields identical

All rank/group output may collapse to MID through one tie.

No forced 20% worst/best.

---

## GC-MEMD46 · reference population N=4

Rank may be shown.

Five-group unresolved.

---

## GC-MEMD47 · overlapping intervals

Rank/group still displayed by Owner decision.

Separation shown separately.

---

## GC-MEMD48 · very wide rank interval

Expected:

```text
SEPARATION_CONFIDENCE = VERY_LOW
```

---

## GC-MEMD49 · narrow rank interval but CI includes 1

Possible:

```text
rank stable
reference position indistinguishable
```

Both shown.

---

## GC-MEMD50 · anchor high, CI includes 1

Expected:

```text
ABOVE_LOCAL_HIGH_ANCHOR
+
WITHIN_REFERENCE_BAND
```

No CAPACITY.

---

## GC-MEMD51 · anchor low

Point marker only.

No LIMITATION by itself.

---

## GC-MEMD52 · anchor parameter changes

All affected Fields:

```text
RECALCULATE → CANDIDATE
```

---

## GC-MEMD53 · Rating high, MEM_D ordinary

Divergence preserved.

No average.

---

## GC-MEMD54 · Rating raw 1–10

Stored source-native.

No `×2`.

---

## GC-MEMD55 · explicit 1–10→20 conversion

Allowed only with:

- Owner approval;
- method/version;
- raw retained.

---

## GC-MEMD56 · Rating method partly uses yield

Independence from MEM_D remains UNKNOWN.

No double vote.

---

## GC-MEMD57 · no historical weather classifier

Expected:

```text
STRESS_RESPONSE_UNRESOLVED
```

---

## GC-MEMD58 · classifier uses yield

Rejected for circularity.

---

## GC-MEMD59 · external weather class

Series/zone/method present.

Stress delta may calculate.

---

## GC-MEMD60 · two dry and two normal years

Delta may be exploratory.

Not mature.

---

## GC-MEMD61 · current weather changes

Persistent MEM_D unchanged.

---

## GC-MEMD62 · field split without spatial yield map

Child inherits lineage-limited history.

No independent child measurement.

---

## GC-MEMD63 · field split with cleaned map

Reaggregate to child geometry.

New derived observations with lineage.

---

## GC-MEMD64 · field merge

Parent histories remain traceable.

No simple average state.

---

## GC-MEMD65 · new Field enters farm

Reference sets change.

Affected snapshots recalculate.

---

## GC-MEMD66 · peer yield corrected

Every dependent annual index recalculates.

---

## GC-MEMD67 · crop ID corrected

Peer membership changes by exact identity.

---

## GC-MEMD68 · historical high index

Forbidden output:

```text
next-year yield will be 12% higher
```

---

## GC-MEMD69 · VERY_HIGH relative group

No automatic higher N rate, density or intensive hybrid.

---

## GC-MEMD70 · VERY_LOW relative group

No automatic crop BLOCK.

---

## GC-MEMD71 · multiple MEM_D facets

Forbidden:

```text
general + crop + CV + floor + dry delta
→ PERFORMANCE SCORE
```

---

## GC-MEMD72 · rank as second vote

Forbidden:

```text
general index force
+
rank-group force
```

Rank is derived view.

---

## GC-MEMD73 · MEM_D + MEM_E same yield

Shared outcome lineage declared.

No duplicated causal evidence.

---

## GC-MEMD74 · outlier excluded

Exclusion requires:

- exact reason;
- source;
- rule/version;
- raw preservation.

---

## GC-MEMD75 · yield rounded to 0.1

Ties remain legitimate.

No artificial jitter for ranking.

---

# 45. LIVE IMPLEMENTATION DELTA

## 45.1 Input upgrade

Current:

```ts
YieldObservationV1 {
  fieldId
  fieldName
  areaHa
  year
  cropId
  cropRaw
  yieldTHa
}
```

Final needs:

- observation ID;
- source method;
- yield/moisture basis;
- harvested area;
- quality disposition;
- spatial scope;
- uncertainty;
- source ref.

## 45.2 Canonical crop comparator

Current:

```ts
o.cropRaw === obs.cropRaw
```

Final:

```text
canonical crop_id
```

with raw preserved.

## 45.3 Exact reference membership

Current version hash uses fields/years/scope.

Final includes exact peer observation IDs and quality rules.

## 45.4 Peer n / maturity

Add per annual index.

## 45.5 Self-influence

Add inclusive + leave-one-out diagnostic.

## 45.6 General state

Retire:

```text
CAPACITY / LIMITATION / SUPPORTS / CONSTRAINS
```

for MEM_D point state.

## 45.7 Crop-specific data

Do not hide all n<3 history.

Expose observations and maturity.

## 45.8 CV names

Rename semantics explicitly.

## 45.9 Min/max

Rename floor/ceiling.

Add trace and hinges.

## 45.10 Bootstrap

Add interval/rank uncertainty.

## 45.11 Rank/group

Add midrank, ties, 5 groups, exact reference.

## 45.12 Rating

Remove Rating from MEM_D native measurements.

Link separate carrier.

## 45.13 Stress

Keep unresolved until external classifier binding.

---

# 46. SOURCE / AUTHORITY NOTES

## `SRC-ГОСПОДАРСТВО-ПІЛОТ-YIELD-V01`

`AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx`

Use:

- 168 actual-as-reported yield observations;
- parity formulas;
- current MEM_D measurements;
- Rating divergence;
- current method/register state.

## `SRC-LIVE-MEMD`

Live:

```text
lib/engine/fieldFactorMeasurements.ts
lib/engine/fieldFactor.ts
```

Use:

- current formulas;
- current thresholds;
- current state compression;
- current cropRaw comparator;
- current unresolved stress behavior.

## `SRC-EFRON-1979`

Bradley Efron.  
**Bootstrap Methods: Another Look at the Jackknife.**  
The Annals of Statistics 7(1):1–26.  
DOI: `10.1214/aos/1176344552`

Use:

- bootstrap as resampling method for uncertainty of statistics such as the median.

## `SRC-NIST-BOOTSTRAP`

NIST/SEMATECH e-Handbook:

```text
https://www.itl.nist.gov/div898/handbook/eda/section3/bootplot.htm
```

Use:

- percentile bootstrap confidence intervals;
- uncertainty display;
- caution for tail-dependent statistics such as range.

## `SRC-HYNDMAN-FAN-1996`

Hyndman, R.J. & Fan, Y.  
**Sample Quantiles in Statistical Packages.**  
The American Statistician 50:361–365.  
DOI: `10.1080/00031305.1996.10473566`

Use:

- quantile method must be explicit;
- small-sample software definitions can differ.

## `SRC-SUDDUTH-DRUMMOND-2007`

Sudduth, K.A. & Drummond, S.T.  
**Yield Editor: Software for Removing Errors from Crop Yield Maps.**  
Agronomy Journal 99:1471–1482.  
DOI: `10.2134/agronj2006.0326`

Use:

- raw yield maps contain systematic errors;
- cleaning/calibration is necessary before decision use.

## Project authority

- Final Resolution Sweep;
- Three Models Review;
- deep independent audit;
- Owner decisions;
- Signals 01–14.

---

# 47. ACCEPTANCE VERDICT

`MEM_D_YIELD_PERFORMANCE` final v1 is accepted as a **multi-facet historical yield-performance evidence signal**, provided implementation respects all of the following:

1. NO YIELD PREDICTION.
2. No aggregate performance score.
3. No automatic CAPACITY/LIMITATION from general index.
4. No automatic SUPPORTS/CONSTRAINS from general index.
5. Yield observation quality is first-class.
6. Missing yield is not zero.
7. Crop failure zero is distinct from missing.
8. Partial harvest is distinct from whole-field yield.
9. Yield/moisture basis is explicit.
10. Yield-monitor cleaning/calibration is provenance.
11. Canonical crop ID drives peer matching.
12. Raw crop name remains source evidence.
13. Peer set is exact and replayable.
14. Peer observation IDs are versioned.
15. Unweighted field median is canonical.
16. Area-weighted comparator is separate sensitivity.
17. Inclusive median remains canonical.
18. Leave-one-out sensitivity is mandatory.
19. Peer support is explicit.
20. Self-only reference cannot create index 1.0.
21. Annual index stores numerator/denominator lineage.
22. General index is median of annual indices.
23. General index is equal-season, not equal-crop weighting.
24. General index is descriptive, not field potential.
25. Crop-specific facets are mandatory.
26. n=1/2 crop history is retained, not erased.
27. Crop-specific maturity is explicit.
28. CV_RAW and CV_INDEX remain separate.
29. No one stability score.
30. Current INDEX_FLOOR is renamed OBSERVED_MIN_INDEX.
31. Current INDEX_CEILING is renamed OBSERVED_MAX_INDEX.
32. Min/max carry year/crop/event trace.
33. Min/max are not physical floor/ceiling.
34. Lower/upper hinges are separate robust tail descriptors.
35. Quantile/hinge method is versioned.
36. 0.727/1.070 remain local/versioned anchor markers.
37. Anchor position remains neutral.
38. Relative rank/group is always shown when reference N permits.
39. Ties use midrank.
40. Ties are never arbitrarily split.
41. Five groups are ordinal views, not physical classes.
42. Bootstrap uncertainty is mandatory for mature general descriptors.
43. Joint calendar-year cluster resampling is used in v1.
44. Bootstrap confidence level and replicate count are parameters.
45. Bootstrap interval uncertainty is not measurement-error uncertainty.
46. Reference separation is separate from relative group.
47. Rank interval is explicit.
48. Separation confidence describes ordinal stability only.
49. Sample maturity is separate from separation.
50. n>=5 may support a descriptor while separation remains very low.
51. Field Rating is a separate carrier.
52. ГОСПОДАРСТВО-ПІЛОТ raw 1–10 Rating is not silently called 20-point.
53. Rating/MEM_D divergence is preserved.
54. No circular Rating validation.
55. Historical stress slot remains unresolved without classifier.
56. Year classification cannot use yield.
57. Current weather does not recalc MEM_D.
58. All MEM_D facets declare shared lineage from annual outcomes.
59. Rank/group cannot vote separately from general index.
60. Stress delta cannot double-vote with its parent indices.
61. MEM_E outcome lineage is declared.
62. Field split/merge preserves ancestry.
63. Reference-set changes create candidates, not silent rewrites.
64. Outlier exclusion is governed and raw-preserving.
65. One-decimal ties remain ties.
66. Commercial/economic priority cannot change historical agronomic evidence.
67. ГОСПОДАРСТВО-ПІЛОТ 21/21 intervals covering 1.0 remains visible.
68. ГОСПОДАРСТВО-ПІЛОТ five groups remain visible despite low separation.
69. v0.2 replaces one compressed state with the complete facet bundle.
70. Runtime must be able to explain every value from raw observation to current descriptor.

---

# 48. WHAT SIGNAL 15 NOW MAKES MACHINE-DECIDABLE

After implementation, code must be able to say:

```text
This Field has 8 valid-as-reported historical yield observations.

For each year:
- this was the canonical crop;
- these exact peer observations formed the denominator;
- peer support was N;
- this was the annual relative index;
- this is the self-inclusion sensitivity.

Across years:
- general relative index = X;
- crop-specific descriptors = ...
- raw and relative variability = ...
- observed historical min/max = ...
- lower/upper hinge = ...

Point anchor position = ...
Relative rank/group = ...
90% bootstrap interval = ...
90% rank interval = ...
separation confidence = ...
maturity = ...

Historical stress response = UNKNOWN because the classifier is not validated.

Field Rating is separate and may disagree.

None of this is a future yield prediction.
```

It must never reduce that to:

```text
“Field performance = 82/100”
```

---

# 49. NEXT SIGNAL

Після Owner review:

# `SIGNAL 16 · MEM_E_MANAGEMENT_RESPONSE`

Це останній Signal Contract.

Головне питання:

> **Яку response конкретного поля на конкретну management intervention реально можна причинно встановити — і де historical correlation лишається confounded?**

It must close:

```text
controlled strip trial
repeated comparable contexts
quasi-experimental evidence
counterfactual / control
one-factor change
treatment identity
weather/crop/soil comparability
component outcomes
effect interval
declared expert response
UNRESOLVED_CONFOUNDED
no yield prediction
no causal claim from ordinary history
MEM_D outcome lineage
```

Після Signal 16:

```text
16 / 16 Signal Contracts complete
```

і далі починається Final Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 + implementation package.
