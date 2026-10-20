<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 2dcfc68da13767e9b491658c8d024fda4f2c670dbab6e548f657ac0493c4597b. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 08 · `CORE_D_RELIEF`
## Terrain / spatial structure: geometry authority, DEM/RTK ladder, slope/aspect distributions, topographic position, convergence/depressions, hydrological proxies, within-field heterogeneity та contextual-force contract

**Дата:** 2026-08-25  
**Статус:** `FINAL v1 WORKING CONTRACT · OWNER-RESOLUTION ALIGNED · READY FOR OWNER REVIEW`  
**Порядок:** восьмий із 16 Signal Contracts  
**Top-level:** `FIELD_CORE / CORE_D / CORE_D_RELIEF`  
**Не є runtime authorization:** реалізація після Final Signal Registry + Method/Parameter Registry + ГОСПОДАРСТВО-ПІЛОТ v0.2 validation.

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_D_RELIEF` у Field Factor v1 **не є одним slope number і не є висновком “ерозійне / неерозійне поле”.**

Це persistent **multi-scale terrain fingerprint**, який відповідає:

> **Якою є геометрично й топографічно структура конкретного поля, наскільки цей terrain fingerprint надійно прив’язаний до правильного контуру, які spatial patterns реально derived з DEM/RTK, і які water / erosion / establishment / tillage / operability mechanisms можуть бути активовані downstream-контекстом?**

Фінальна конструкція:

```text
CORE_D_RELIEF
├─ SPATIAL_IDENTITY / GEOMETRY_AUTHORITY
├─ ELEVATION_SOURCE
│  ├─ DECLARED
│  ├─ FREE_DEM_STANDARD
│  └─ RTK_OR_MACHINE_PREMIUM
│
├─ ELEVATION_DISTRIBUTION
├─ ROBUST_RELIEF_RANGE
├─ SLOPE_DISTRIBUTION
├─ ASPECT_DISTRIBUTION
├─ RELATIVE_TOPOGRAPHIC_POSITION
│  ├─ TPI_LOCAL
│  └─ TPI_LANDSCAPE
│
├─ CURVATURE / SLOPE_SHAPE
├─ FLOW_CONVERGENCE / ACCUMULATION
├─ DEPRESSION_CANDIDATES
├─ TWI / TERRAIN_WETNESS_PROXY
├─ WITHIN_FIELD_HETEROGENEITY
├─ RELATIVE FARM POSITION (per facet)
├─ SOURCE / MODEL / RESOLUTION STATUS
└─ MECHANISM_READINESS
```

### Головна архітектурна межа

Persistent `CORE_D_RELIEF` зберігає **terrain facts і terrain proxies**.

Він НЕ зберігає:

```text
"ерозія є"
"поле буде мокре"
"поле не прохідне"
"південний схил пересушує кукурудзу"
"треба орати поперек схилу"
"гібрид X кращий"
```

Ці висновки виникають у Layer 2:

```text
CORE_D terrain facets
× rainfall / rain-gap / snowmelt
× CORE_A texture / structure
× CORE_B water behaviour
× crop / phase
× cover / tillage / residue
× actual wetness / erosion evidence
× operations context
→ named contextual mechanism
→ 7-level force
```

### Абсолютна заборона

```text
slope > 3%
→ LIMITATION
```

не є final v1 contract.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

```text
What is the field's spatially bound, source-aware terrain structure across relevant scales,
what parts are measured, derived, declared or proxy,
and which terrain-dependent mechanisms are eligible for contextual activation?
```

## 1.2 Людською мовою

Signal має дозволити відповісти:

- який polygon є authority для цього поля;
- чи polygon точно належить field ID;
- яке джерело elevation;
- resolution;
- vertical datum / CRS;
- elevation range;
- як розподіляється slope всередині поля;
- чи поле має одну експозицію чи кілька;
- де upper/midslope/lower/depression positions;
- де flow convergence / accumulation corridors;
- чи є terrain-derived wetness candidates;
- чи є convex/concave shape;
- наскільки поле heterogeneous;
- де free DEM достатній, а де потрібен RTK/machine elevation;
- які facets тільки proxy;
- що треба підтвердити actual observations.

## 1.3 На що signal НЕ відповідає

Сам `CORE_D_RELIEF` не визначає:

- actual erosion rate;
- actual runoff volume;
- actual soil water;
- actual waterlogging;
- groundwater depth;
- actual trafficability;
- machinery capability;
- soil erodibility;
- cover-management;
- crop fit;
- hybrid fit;
- tillage prescription;
- yield potential.

---

# 2. OWNERSHIP / BOUNDARY

## 2.1 Що належить `CORE_D_RELIEF`

### Spatial identity

- field geometry / polygon reference;
- geometry source;
- geometry assignment;
- geometry version;
- geometry conflict.

### Terrain observations / derivatives

- elevation raster/points;
- slope;
- aspect;
- curvature;
- relative position;
- topographic convergence;
- flow accumulation;
- depression candidates;
- TWI / comparable terrain wetness indices;
- terrain heterogeneity.

## 2.2 Що належить `CORE_B_WATER_BEHAVIOUR`

Terrain-derived water proxy може бути **referenced downstream**, але raw/derived terrain owns here.

Example:

```text
TWI_HIGH_ZONE
```

originates in `CORE_D`.

`CORE_B` can consume it in a water-behaviour mechanism but cannot create a second independent terrain fact.

## 2.3 Що належить `CORE_E_OPERABILITY`

- recurring wet entry;
- recurring impassability;
- access point constraints;
- operation delays caused by field;
- actual machinery execution history.

Terrain may explain operability, but does not own actual execution.

## 2.4 Що належить current Weather / Layer 2

- current rainfall;
- forecast;
- snowmelt;
- current wetness;
- current wind;
- actual current trafficability.

## 2.5 Що належить management / tillage

- current tillage system;
- direction;
- cover;
- contouring;
- residue.

Terrain feeds these decisions but does not prescribe them.

---

# 3. SPATIAL IDENTITY — ПЕРЕД DEM

Terrain calculation is invalid if polygon→field identity is not trustworthy.

## 3.1 Canonical geometry carrier

```yaml
field_geometry:
  geometry_id:
  field_id:
  geometry_version:
  polygon:
  crs:
  source_ref:
  geometry_origin:
  assignment_origin:
  assignment_method:
  assignment_note:
  validity_status:
  identity_conflict:
```

## 3.2 Geometry origin and assignment are two axes

Example:

```text
polygon coordinates
= measured/imported geometry

statement "this polygon belongs to cf01"
= separate assignment claim
```

Same principle as soil sample assignment.

## 3.3 Current ГОСПОДАРСТВО-ПІЛОТ geometry nuance

Current geometry dataset states:

```text
31 shapefile contours available
21 largest contours used
field assignment made by area rank
```

Therefore:

```text
geometry itself = real/imported
field↔geometry binding = modelled/derived assignment
```

It is reproducible, but not automatically measured field identity.

## 3.4 Current spatial conflict

Current `cf01` passport and geometry expose a large coordinate mismatch:

```text
passport lat/lon ≈ 49.8521, 24.1234
geometry centroid ≈ 49.7071, 33.6327
```

Therefore:

```text
SPATIAL_IDENTITY_CONFLICT_OPEN
```

at least for the current mixed surface.

This means final DEM extraction must **not** use passport point coordinates as fallback while polygon identity is unresolved.

## 3.5 No fuzzy polygon assignment

Forbidden:

- nearest field name;
- nearest centroid;
- similar area without explicit mapping;
- “looks like the right field”;
- silent rank reassignment after dataset changes.

Unknown stays unknown.

---

# 4. DATA LADDER

Owner decision fixed:

```text
free DEM = STANDARD
RTK / machine elevation = PREMIUM
manual declaration = lower evidence rung
```

## 4.1 Premium

### `RTK / MACHINE TERRAIN`

Accepted carrier may include:

- RTK survey points;
- tractor/harvester GNSS elevation;
- controlled machine telemetry;
- LiDAR/high-resolution DTM if legally available;
- validated field survey.

Required:

```text
horizontal/vertical CRS
vertical datum
antenna/receiver/source
quality flags
point density
outlier cleaning
field geometry
capture date
```

Machine elevation without quality metadata is not automatically Premium.

## 4.2 Standard

### `FREE_DEM`

Recommended v1 baseline:

```text
Copernicus DEM GLO-30
```

Properties from official Copernicus product information:

```text
nominal spacing ≈ 30 m / 1 arc-second
absolute vertical accuracy target <4 m LE90
relative vertical accuracy <2 m for slopes <=20% (global product spec)
horizontal accuracy <6 m CE90
```

Local deviations remain possible.

Use:

```text
STANDARD_DERIVED_TERRAIN
```

not measured field survey.

## 4.3 Fallback

- declared slope range;
- declared aspect;
- farmer/consultant terrain description;
- visible erosion channel / depression note;
- field name like “поле-пілот №15” only as text, never method.

## 4.4 External low-resolution proxy

90 m or coarser DEM:

```text
EXTERNAL_PROXY
```

May establish broad landscape position, but not field-scale flow-path detail.

## 4.5 Unknown

No spatial authority or elevation source:

```text
TERRAIN_UNKNOWN
```

not `RELIEF_CALM`.

---

# 5. DEM PREPROCESSING / METHOD CONTRACT

Terrain derivatives are highly sensitive to preprocessing.

Therefore source alone is not enough.

## 5.1 Projection

Before slope/hydrology:

```text
EPSG:4326 geographic DEM
→ projected metric CRS appropriate for field location
```

Do not calculate metric slope length / flow area directly in degrees.

Store:

```text
source_crs
processing_crs
vertical_crs
```

## 5.2 Analysis extent must exceed field polygon

Hydrological derivatives cannot be calculated correctly after clipping DEM exactly to field boundary.

Need:

```text
field polygon
+ surrounding terrain context / catchment buffer
→ hydrological preprocessing
→ derive terrain layers
→ clip summaries back to field
```

Otherwise upstream contributing area is artificially truncated.

## 5.3 Raw and hydrologically conditioned DEM both survive

For flow/TWI:

```text
RAW_DEM
→ hydrologically conditioned DEM
```

But conditioning can erase real closed depressions.

Therefore preserve:

```text
raw_dem_ref
conditioned_dem_ref
depression_delta
conditioning_method
```

## 5.4 Hydrological conditioning

Method must be explicit:

```text
BREACH
FILL
BREACH_THEN_FILL
OTHER
```

For v1, recommended default:

```text
BREACH_THEN_FILL / equivalent governed algorithm
```

with sensitivity checks.

Road/culvert effects can invalidate flow paths at Standard resolution.

## 5.5 Flow routing

Must be named:

```text
D8
D∞
MFD
```

Recommended v1 Standard:

```text
D∞
```

because diffuse hillslope flow should not be forced entirely into one neighbor.

But algorithm remains versioned and implementation can only become canonical after Golden Case validation.

## 5.6 Cell size

Every derivative stores:

```text
native_resolution
processing_resolution
resampling_method
```

Never compare raw TWI/curvature values across different resolutions without normalization/method contract.

---

# 6. DERIVATIONS / FACETS

# 6.1 Elevation distribution

Store:

```text
elevation_min
elevation_p05
elevation_median
elevation_p95
elevation_max
```

Decision-facing robust range:

```text
ROBUST_RELIEF_RANGE = p95 - p05
```

Why:

`max-min` is too sensitive to DEM spikes/outliers.

Raw min/max remain traceable.

## 6.2 Slope distribution

No single mean slope.

Store at minimum:

```text
slope_p25
slope_p50
slope_p75
slope_p90
slope_p95
slope_max_qc
```

and configurable area shares:

```text
area_share_slope_gt_X
```

Threshold X only exists in Parameter Registry / named mechanism.

## 6.3 Slope method

Recommended canonical derivative:

```text
3×3 local gradient
algorithm = explicit (Horn or equivalent)
unit = percent
```

Store degree if needed as derived view, but one canonical calculation.

## 6.4 Aspect distribution

Aspect is circular data.

Store:

```text
aspect_histogram_8_or_16_bins
dominant_aspect
aspect_concentration
slope_weighted_aspect
flat_area_share
```

Do not average 350° and 10° to 180°.

## 6.5 Aspect on flat terrain

Aspect becomes unstable/meaningless as slope approaches zero.

Provisional v1 handling:

```text
slope < 1%:
  ASPECT_INACTIVE_OR_UNSTABLE
```

`1%` is a `PROVISIONAL_LOCAL@ASPECT_FLAT_V1` processing boundary, not an agronomic threshold.

Sensitivity test required.

## 6.6 Topographic Position Index

Definition:

```text
TPI = cell elevation - mean elevation of neighborhood
```

Interpretation:

```text
positive → relatively upper/ridge position
near zero → midslope/plain depending on slope
negative → relatively lower/depression position
```

TPI is scale-dependent.

Therefore v1 stores at least two scales.

Recommended provisional physical scales for Standard GLO-30:

```text
TPI_LOCAL radius ≈ 90 m
TPI_LANDSCAPE radius ≈ 300 m
```

Both:

```text
PROVISIONAL_LOCAL
```

Physical radii, not “3 cells / 10 cells”, so Premium RTK can reproduce same spatial meaning.

## 6.7 Relative landscape position

Derived field facets:

```text
UPPER_POSITION_SHARE
MID_POSITION_SHARE
LOWER_POSITION_SHARE
DEPRESSION_POSITION_SHARE
```

No universal “upper = good / lower = bad”.

## 6.8 Curvature / slope shape

Useful persistent descriptors:

```text
profile_curvature
plan_curvature
convex_share
concave_share
```

These help distinguish:

- runoff acceleration/deceleration;
- divergent/convergent terrain;
- convex vs concave slope shape.

RUSLE science explicitly recognizes slope shape as important: erosion response is not determined by slope steepness alone.

## 6.9 Flow accumulation

Derived from conditioned DEM.

Store:

```text
specific_catchment_area
flow_accumulation
concentrated_flow_corridor_candidates
```

These are geometry/hydrology proxies.

No runoff volume.

## 6.10 Topographic Wetness Index

Reference form:

```text
TWI = ln(a / tan(beta))
```

where:

```text
a = specific contributing area
beta = local slope
```

TWI predicts **topographic tendency toward wetness**, not measured soil water.

Store:

```text
TWI raw
TWI relative group within defined landscape reference
high_TWI_area_share
```

Absolute TWI cutoffs are not portable across DEM resolutions / conditioning methods.

## 6.11 Depression candidate

From raw vs conditioned DEM:

```text
fill/breach depth
candidate depression area
candidate depression volume proxy
```

At GLO-30:

```text
DEPRESSION_CANDIDATE_PROXY
```

not confirmed ponding.

## 6.12 Within-field heterogeneity

Do not compress terrain into one scalar.

Store heterogeneity per facet:

```text
slope_IQR
slope_p95_minus_p50
elevation_robust_range
aspect_concentration
TPI spread
TWI spread
```

No aggregate:

```text
RELIEF_COMPLEXITY_SCORE
```

---

# 7. RELATIVE 5-GROUP POSITION

Owner rule:

```text
VERY_LOW
LOW
MID
HIGH
VERY_HIGH
```

with:

```text
separation_confidence
reference_set
```

For CORE_D this applies **per facet**, not to whole relief.

Examples:

```text
SLOPE_P90_RELATIVE_GROUP
ROBUST_RELIEF_RANGE_RELATIVE_GROUP
LOWER_POSITION_SHARE_RELATIVE_GROUP
HIGH_TWI_SHARE_RELATIVE_GROUP
```

Do not create:

```text
CORE_D_RELIEF = VERY_HIGH
```

without naming metric.

### Same method only

Fields are rank-comparable only when:

- same DEM/source class;
- same resolution;
- same processing version;
- same geometry-authority class;
- same summary metric.

---

# 8. STATES / MACHINE FACETS

## 8.1 Geometry facet

```text
GEOMETRY_VERIFIED
GEOMETRY_IMPORTED_ASSIGNMENT_EXACT
GEOMETRY_ASSIGNMENT_MODELLED
GEOMETRY_CONFLICTED
GEOMETRY_UNKNOWN
```

## 8.2 Elevation source

```text
ELEVATION_RTK_PREMIUM
ELEVATION_MACHINE_PREMIUM
ELEVATION_DEM_STANDARD
ELEVATION_DECLARED
ELEVATION_PROXY
ELEVATION_UNKNOWN
```

## 8.3 Slope

```text
SLOPE_DISTRIBUTION_AVAILABLE
SLOPE_DECLARED_RANGE_ONLY
SLOPE_UNKNOWN
```

No persistent `SLOPE_BAD`.

## 8.4 Aspect

```text
ASPECT_DISTRIBUTION_AVAILABLE
ASPECT_DECLARED_ONLY
ASPECT_HETEROGENEOUS
ASPECT_INACTIVE_FLAT
ASPECT_UNKNOWN
```

## 8.5 Position

```text
TOPO_POSITION_AVAILABLE
TOPO_POSITION_PROXY
TOPO_POSITION_UNKNOWN
```

with subfacets upper/mid/lower/depression shares.

## 8.6 Flow / wetness

```text
FLOW_CONVERGENCE_PROXY_AVAILABLE
FLOW_PATH_PROXY_AVAILABLE
TWI_PROXY_AVAILABLE
DEPRESSION_PROXY_AVAILABLE
HYDRO_TERRAIN_UNKNOWN
```

## 8.7 Data/model status

```text
TERRAIN_MODEL_IN_DOMAIN
TERRAIN_MODEL_RESOLUTION_LIMITED
TERRAIN_MODEL_IDENTITY_CONFLICT
TERRAIN_MODEL_PROCESSING_CONFLICT
```

---

# 9. METHODS / PARAMETERS

Required Method Registry entries:

```text
REL-M01  geometry authority
REL-M02  elevation-source ladder
REL-M03  CRS / vertical datum
REL-M04  DEM resampling
REL-M05  hydrological conditioning
REL-M06  flow-routing algorithm
REL-M07  slope algorithm
REL-M08  aspect circular statistics
REL-M09  aspect flatness threshold
REL-M10  robust elevation range
REL-M11  TPI local scale
REL-M12  TPI landscape scale
REL-M13  curvature algorithm
REL-M14  flow accumulation
REL-M15  TWI
REL-M16  depression candidate
REL-M17  terrain heterogeneity
REL-M18  five relative groups
REL-M19  separation confidence
REL-M20  RTK/machine quality gate
REL-M21  Standard→Premium concordance test
REL-M22  terrain mechanism readiness
```

## 9.1 No hidden thresholds

Every relevant threshold stores:

```text
parameter_id
method
unit
resolution
applicability
authority
maturity
version
source
validation_plan
```

## 9.2 Retired global threshold

Current:

```text
slope upper bound >3%
```

is retired as a universal agronomic decision rule.

It may survive only as:

```text
historical working marker
```

for old-vs-new comparison.

---

# 10. MATURITY

## 10.1 Declared slope/aspect

Current ГОСПОДАРСТВО-ПІЛОТ:

```text
IMPORTED / DECLARED-LIKE passport context
```

Maturity:

```text
PARTIAL
```

Useful as fallback.

No hard gate.

## 10.2 Free DEM GLO-30

Terrain derivatives:

```text
DERIVED
maturity = PROVISIONAL_LOCAL until local validation
```

Standard evidence rung.

## 10.3 RTK / machine terrain

Can become:

```text
HIGH / VERY_HIGH evidence
```

only if:

- source quality;
- CRS/datum;
- point filtering;
- density;
- spatial identity

are proven.

Raw machine z-values are not automatically Premium truth.

## 10.4 TWI

```text
DERIVED / PROXY
```

not measured moisture.

## 10.5 Depression

GLO-30 depression:

```text
PROXY
```

RTK + repeated actual ponding evidence:

can support stronger named wetness mechanism.

## 10.6 Current `RELIEF_CALM`

```text
WRONG
```

when it means:

> slope range is below one threshold, therefore terrain is a capacity.

Low declared slope does not prove:

- no depressions;
- no convergence;
- no wet lower positions;
- no internal steep zones;
- no erosion;
- no operational issue.

---

# 11. UNCERTAINTY

Independent axes:

```text
geometry_identity_uncertainty
horizontal_accuracy
vertical_accuracy
resolution_uncertainty
resampling_uncertainty
datum_uncertainty
conditioning_uncertainty
flow_algorithm_uncertainty
slope_algorithm_uncertainty
scale_uncertainty
within_field_heterogeneity
proxy_uncertainty
temporal_source_uncertainty
```

## 11.1 DEM resolution is not cosmetic

A 30 m raster can:

- smooth short slopes;
- miss narrow depressions;
- shift drainage lines;
- suppress small terraces;
- misrepresent roads/ditches.

Therefore:

```text
GLO30 flow path
!= exact machinery-scale drainage line
```

## 11.2 Premium/Standard disagreement

If RTK and GLO-30 disagree materially:

```text
TERRAIN_SOURCE_CONFLICT
```

Do not average elevations or derivatives.

Premium can supersede Standard only through explicit authority/version.

## 11.3 No force × confidence

Same invariant:

```text
force
and
confidence
```

remain separate.

---

# 12. SHARED LINEAGE / DOUBLE COUNTING

## 12.1 CORE_D → CORE_B water

If:

```text
high TWI
```

feeds:

```text
TERRAIN_WATER_ACCUMULATION_TENSION
```

then CORE_B cannot add a separate “terrain wetness” vote from the same TWI.

One terrain lineage.

## 12.2 Slope + flow + TWI

These may be carriers of one mechanism.

Do not create:

```text
slope CONTRA
+
flow accumulation CONTRA
+
TWI CONTRA
```

when they describe the same convergent-water mechanism.

## 12.3 Slope + RUSLE erosion mechanism

Topography supplies only a topographic component.

USDA RUSLE:

```text
A = R × K × L × S × C × P
```

Erosion depends on:

- rainfall/runoff erosivity;
- soil erodibility;
- slope length/steepness;
- cover-management;
- support practice.

Therefore `CORE_D` cannot claim actual erosion from LS/topography alone.

## 12.4 Aspect + heat/water

Aspect influences solar-load context.

If the downstream drought mechanism already uses terrain-adjusted solar/water response, do not add a second aspect penalty.

## 12.5 CORE_D → CORE_E

Terrain slope/depression is upstream evidence.

Actual recurrent field operability remains separate observation but linked by mechanism.

---

# 13. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

# 13.1 `EROSION_TOPOGRAPHIC_EXPOSURE`

Inputs:

```text
slope distribution
+ slope length / contributing path
+ convexity/concavity
+ rainfall erosivity / event intensity
+ soil erodibility / texture/structure
+ cover
+ tillage/support practice
+ observed erosion evidence
```

Persistent terrain does not output erosion by itself.

### Force prior

Terrain-only Standard DEM:

```text
max standalone prior = MODERATE
```

once actual rainfall/cover/soil context enters:

```text
STRONG / VERY_STRONG
```

may become legitimate.

Actual mapped severe erosion may create a separate high-evidence state/mechanism.

No hard BLOCK from DEM slope alone.

## 13.2 `TERRAIN_WATER_ACCUMULATION_TENSION`

Inputs:

```text
TWI / convergence / lower position
+ depression candidate
+ CORE_A texture/structure
+ CORE_B drainage/wetness
+ rainfall/current water
+ crop/phase
```

Possible:

```text
wet establishment tension
waterlogging tension
root aeration tension
```

TWI alone is not waterlogging.

## 13.3 `TERRAIN_DRYING_EXPOSURE`

Inputs:

```text
upper/convex position
+ slope
+ aspect
+ solar/heat
+ rain-gap
+ texture/OM/water behaviour
+ crop
```

South-facing exposure becomes important only when:

- slope meaningfully exposes aspect;
- thermal/water context makes it relevant.

On flat fields:

```text
ASPECT mechanism = INACTIVE
```

## 13.4 `RUNOFF_AND_INPUT_REDISTRIBUTION`

Inputs:

```text
slope
+ flow concentration
+ rainfall
+ soil cover
+ management
```

May influence:

- nutrient loss/redistribution;
- soil-applied product movement;
- establishment.

No product-level recommendation here.

## 13.5 `TILLAGE_TOPOGRAPHIC_CONSTRAINT`

Inputs:

```text
slope distribution
+ concentrated flow paths
+ actual tillage operation
+ erosion context
+ machinery
```

`CORE_D` makes tillage orientation/operation mechanism relevant.

It does not prescribe a tillage operation by itself.

## 13.6 `OPERABILITY_TERRAIN_COMPONENT`

Inputs:

```text
slope
+ wet accumulation/depressions
+ access geometry
+ actual wetness
+ machinery limits
+ operation timing
```

Final operability verdict belongs `CORE_E` / operations layer.

## 13.7 `SPATIAL_MANAGEMENT_ZONE_CANDIDATE`

If terrain creates stable internal zones:

```text
upper dry
lower wet
convex erosion-prone
convergent flow
```

then terrain can justify:

```text
zonal evaluation
```

not automatically zonal prescription.

---

# 14. 7-LEVEL FORCE MAPPING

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

## 14.1 Relief itself has no one force

Wrong:

```text
slope 5% = STRONG CONTRA
```

Correct:

```text
slope distribution
× rainfall
× soil
× cover
→ erosion force

same slope
× dry hot aspect
× crop
→ drying force

same slope
× machinery
× wetness
→ operability force
```

## 14.2 Evidence ceilings

### Declared slope/aspect only

```text
contextual force ceiling = MODERATE
```

unless independent observed evidence strengthens mechanism.

### Standard free DEM

```text
terrain-only proxy ceiling = STRONG
hard_gate = false
```

### Premium RTK/machine

Can support:

```text
VERY_STRONG
```

in a validated named mechanism.

### EXTREME / BLOCK

Requires more than terrain geometry:

- safety/legal/physical impossibility;
- actual severe field condition;
- validated downstream gate.

## 14.3 Small forces

Minor terrain differences can break ties **inside the same decision task** if:

- mechanisms independent;
- evidence sufficient;
- no shared-lineage duplicate.

No global sum.

---

# 15. CONSUMERS

## 15.1 CORE_B / Water

Major consumer:

- convergence;
- TWI;
- upper/lower position;
- depression;
- drying exposure.

## 15.2 Crop Selection

Consumes terrain only through:

- waterlogging;
- drought exposure;
- erosion/establishment;
- thermal exposure.

No “relief crop score”.

## 15.3 Hybrid / Variety

May consume:

- drought/heat interaction;
- waterlogging tolerance;
- lodging/wind exposure later if evidence exists.

## 15.4 Seeding / Target Stand

Can consume:

- wet establishment zones;
- runoff/erosion;
- spatial heterogeneity.

No automatic density change from slope.

## 15.5 Nutrition

Can consume:

- runoff/redistribution;
- lower-zone accumulation;
- zonal management candidate.

No fertilizer rate from topography alone.

## 15.6 Protection

Potential consumers only through a named mechanism:

- runoff/soil-active product movement;
- humidity/wetness microcontext;
- operation access.

Not generic v1 direct ranking.

## 15.7 Tillage

Major consumer:

- erosion exposure;
- concentrated flow;
- slope direction;
- structure/wetness context.

## 15.8 Operations / CORE_E

Major consumer:

- grade;
- terrain obstacles;
- wet convergence;
- access path.

---

# 16. LOCAL CALIBRATION

## 16.1 What can be calibrated

- DEM vs RTK terrain agreement;
- TWI vs observed wet zones;
- flow corridors vs actual runoff/erosion;
- aspect/upper-position vs satellite crop response;
- terrain zones vs field yield/performance patterns;
- terrain × rain-gap response;
- operation delays by slope/wetness.

## 16.2 Local calibration is not reverse causation

Example:

```text
low terrain position
+
low yield
```

does not prove waterlogging.

Need:

- wetness observations;
- weather context;
- soil/drainage;
- repeated seasons.

## 16.3 Calibration hierarchy

```text
GLOBAL TERRAIN METHOD
→ REGION
→ FARM
→ FIELD / ZONE
```

## 16.4 Lifecycle

```text
OBSERVED LINK
→ CALIBRATION PROPOSAL
→ cross-year validation
→ Owner ACCEPT
→ LOCAL_MAPPING@version
```

---

# 17. RECALCULATION TRIGGERS

Trigger `CORE_D_RELIEF` candidate on:

- geometry authority repair;
- field split/merge;
- new polygon;
- new DEM version;
- new RTK/machine elevation;
- datum/CRS correction;
- new conditioning method;
- flow algorithm version;
- TPI/TWI parameter version;
- accepted local calibration;
- source conflict resolution.

Do NOT recalc persistent terrain from:

- rainfall;
- current crop;
- one wet event;
- tillage change;
- current machinery.

Those change Layer-2 mechanisms, not terrain.

---

# 18. DATA GAPS / ACQUISITION

## 18.1 Current ГОСПОДАРСТВО-ПІЛОТ terrain gaps

### `DG-REL-01 · GEOMETRY_AUTHORITY`

Need canonical field↔polygon binding.

Current contour geometry is imported, but assignment logic contains modelled/rank-based binding.

Priority:

```text
P0_INTEGRITY_BLOCKER
```

before DEM-derived field truth.

### `DG-REL-02 · PASSPORT_COORDINATE_CONFLICT`

Passport points and polygon surface are not consistently spatially aligned.

Need decide:

```text
retire placeholder coordinates
or
bind them to correct geometry/source
```

### `DG-REL-03 · DEM`

No canonical DEM terrain package exists for current 21 fields.

Acquisition:

```text
Copernicus DEM GLO-30
```

after geometry authority.

### `DG-REL-04 · RTK/MACHINE`

Inventory:

- planting tractor GNSS;
- sprayer;
- combine;
- RTK correction source;
- yield-map raw z;
- machine log point density.

### `DG-REL-05 · HYDROLOGY`

Need approved preprocessing:

- context extent;
- breach/fill;
- flow routing;
- cell resolution.

### `DG-REL-06 · WETNESS VALIDATION`

Need actual:

- ponding/wet-entry;
- drainage;
- satellite/SAR response;
- operator records.

### `DG-REL-07 · EROSION VALIDATION`

Need:

- mapped rills/gullies;
- erosion observations;
- cover/tillage;
- rain context.

## 18.2 Data Owners

### Raw spatial data

```text
Data Foundation / GIS evidence layer
```

### Terrain method

```text
Field Factor Method Owner = Owner
```

with delegated GIS/research review.

### Runtime consumer

```text
Field Factor canonical input
```

### Downstream mechanisms

```text
Context Router
```

No downstream engine recomputes terrain differently.

---

# 19. GOLDEN CASES

## GC-REL01 · no DEM, declared slope 1–3%

Expected:

```text
SLOPE_DECLARED_RANGE_ONLY
terrain maturity = PARTIAL
```

Forbidden:

```text
RELIEF_CALM / CAPACITY
```

---

## GC-REL02 · declared slope 4–6%

Expected:

```text
declared slope context
erosion mechanism APPLICABLE
```

Forbidden:

```text
EROSION_CONFIRMED
```

---

## GC-REL03 · slope below 3 but depression exists in DEM

Expected:

```text
low slope
+ depression/convergence facet
```

This proves why `slope <=3 → calm` is wrong.

---

## GC-REL04 · slope above 3 but dense cover / low erosive event

Expected:

terrain exposure exists; actual erosion force may remain low/moderate.

---

## GC-REL05 · free DEM standard

Input:

```text
Copernicus GLO-30
```

Expected:

```text
ELEVATION_DEM_STANDARD
DERIVED
resolution metadata retained
```

---

## GC-REL06 · machine elevation without quality metadata

Expected:

```text
ELEVATION_MACHINE_SOURCE_PARTIAL
```

not Premium automatically.

---

## GC-REL07 · validated RTK elevation

Expected:

```text
ELEVATION_RTK_PREMIUM
```

and Standard DEM may remain comparison/snapshot, not second vote.

---

## GC-REL08 · passport coordinate / polygon conflict

Expected:

```text
SPATIAL_IDENTITY_CONFLICT_OPEN
DEM extraction HOLD
```

No silent use of point coordinate.

---

## GC-REL09 · geometry rank assignment

Real polygon assigned by area rank:

```text
geometry_origin = IMPORTED
assignment_origin = MODELLED
```

Axes retained.

---

## GC-REL10 · hydrology clipped to field before flow accumulation

Acceptance test must fail.

Need surrounding context first.

---

## GC-REL11 · raw depression and conditioned DEM

Real-looking sink:

Expected:

```text
raw depression retained
conditioned flow DEM separate
```

No destructive fill-only truth.

---

## GC-REL12 · TWI

High TWI zone:

Expected:

```text
TERRAIN_WETNESS_PROXY
```

not measured soil moisture.

---

## GC-REL13 · TWI changes under DEM resolution

Expected:

method/version conflict or recomputation.

No cross-resolution raw comparison.

---

## GC-REL14 · aspect 359° and 1°

Circular mean near North.

Forbidden arithmetic mean 180°.

---

## GC-REL15 · flat field

Slope < provisional flatness threshold:

```text
ASPECT_INACTIVE_FLAT
```

No south/north exposure force.

---

## GC-REL16 · heterogeneous aspects

Field with opposing hillsides:

```text
ASPECT_HETEROGENEOUS
```

not one dominant direction if concentration is low.

---

## GC-REL17 · p95-p05 relief

Single noisy elevation spike cannot dominate robust relief range.

---

## GC-REL18 · relative group

Slope p90 can be `VERY_HIGH` relative to farm but still physically gentle.

Expected:

```text
relative group + separation confidence
```

No automatic strong force.

---

## GC-REL19 · same TWI consumed by CORE_B

One `observation/derivation_ref`.

No second terrain vote.

---

## GC-REL20 · erosion bundle

Slope + flow + rainfall + erodible soil + bare cover:

may create strong named erosion force.

No sum of four severity integers.

---

## GC-REL21 · dry south-facing upper position

Only under heat/rain-gap context may drying force activate.

---

## GC-REL22 · same south-facing field in wet cool season

Aspect effect may be minimal/inactive.

This proves reostat.

---

## GC-REL23 · lower position without wetness

Negative TPI alone does not prove waterlogging.

---

## GC-REL24 · lower position + repeated ponding

Terrain + observed wetness may create strong waterlogging mechanism.

---

## GC-REL25 · flow path crossing field

Creates zonal candidate.

No automatic whole-field state.

---

## GC-REL26 · field split

One terrain raster clipped to two new child geometries:

```text
new CANDIDATE terrain states
```

not copy parent summary.

---

## GC-REL27 · field merge

Two terrain distributions combine spatially from geometry.

No average of old field state labels.

---

## GC-REL28 · no hidden relief score

Structural acceptance rejects:

```text
slope score
+ TWI score
+ aspect score
+ TPI score
→ RELIEF SCORE
```

---

## GC-REL29 · source upgrade

GLO-30 → RTK:

```text
RECALCULATE
→ CANDIDATE
→ delta
→ confirm
```

No silent overwrite.

---

## GC-REL30 · old 3% rule regression

Synthetic field:

```text
declared range = 2–4%
DEM p90 slope = 2.5%
no convergence
```

Expected final terrain facets from DEM.

Old upper-bound parsing `4% >3%` must not force erosion exposure.

---

# 20. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 20.1 Live runtime today

Current `fieldFactor.ts`:

```text
slopeRaw string
→ take LAST numeric number
→ slopeNum
→ if slopeNum >3:
     EROSION_EXPOSED / SENSITIVITY
   else:
     RELIEF_CALM / CAPACITY
```

Measurements:

```text
declared slope string
declared aspect string
area
```

Causal line:

```text
slope and aspect
→ runoff, warming, within-field unevenness
```

## 20.2 Defects

### D1 — upper bound becomes field truth

```text
"2–4%" → 4
```

and 4 becomes the field’s effective slope.

### D2 — `>3` has no sufficient authority as universal agronomic cutoff

### D3 — `RELIEF_CALM` is overclaim

It converts missing DEM/hydrological information into positive capacity.

### D4 — whole-field binary state

No within-field distribution.

### D5 — aspect is one string

No circular/heterogeneity logic.

### D6 — no DEM / elevation source

### D7 — no spatial identity gate

### D8 — no flow/TPI/TWI/depression/curvature

### D9 — no method/version

### D10 — no separation between terrain exposure and actual erosion

### D11 — no shared-lineage machine contract with CORE_B

### D12 — no Standard/Premium ladder

---

# 21. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2

## 21.1 Current declared slope inventory

21 fields:

```text
0–1% : 5
1–2% : 5
1–3% : 1
2–3% : 3
2–4% : 3
3–5% : 3
4–6% : 1
```

Old rule:

```text
upper bound >3%
```

produces:

```text
7/21 EROSION_EXPOSURE_POSSIBLE
14/21 LOW_DECLARED_SLOPE_RANGE
```

This remains **baseline audit output only**.

## 21.2 Current aspect inventory

Declared:

```text
South              5
Flat/Plain         5
West               4
North              2
SW                  1
NE                  1
SE                  1
NW                  1
East                1
```

Final v0.2:

```text
DECLARED_ASPECT_CONTEXT
```

until DEM/RTK.

No thermal/water force directly from these strings.

## 21.3 Current geometry

Geometry dataset:

```text
31 available contours
21 used
assignment by area rank
```

Therefore before terrain ingest:

```text
21/21:
  declared terrain fallback exists
  DEM facets = UNKNOWN
  geometry assignment must be reviewed
```

## 21.4 Expected first Standard terrain release

After canonical polygon binding + GLO-30 ingest, every field should receive:

```text
elevation distribution
robust relief range
slope distribution
aspect distribution
TPI local
TPI landscape
curvature
flow accumulation
TWI proxy
depression candidates
heterogeneity
provenance
model version
```

No field receives `RELIEF_CALM`.

## 21.5 Standard→Premium delta

When RTK/machine elevation becomes available:

- recompute same physical facets;
- compare GLO-30 vs Premium;
- retain Standard history;
- identify mechanisms whose conclusions change;
- local-calibrate Standard bias where legitimate.

---

# 22. SOURCE / AUTHORITY NOTES

## `SRC-COPERNICUS-DEM`

Copernicus Data Space Ecosystem — Copernicus DEM.

Official product page:
https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM

Use:

- GLO-30 as free Standard DEM;
- nominal resolution and published accuracy characteristics;
- source/CRS metadata.

Important:

global product accuracy does not guarantee field-specific local accuracy.

## `SRC-COPERNICUS-DEM-HANDBOOK`

Copernicus DEM Product Handbook v5.0.

Use:

- GLO-30 1 arc-second grid;
- vertical/horizontal accuracy metadata;
- vertical CRS/EGM2008.

## `SRC-USDA-RUSLE`

USDA-ARS Revised Universal Soil Loss Equation documentation.

Official:
https://www.ars.usda.gov/southeast-area/oxford-ms/national-sedimentation-laboratory/watershed-physical-processes-research/docs/revised-universal-soil-loss-equation-106-description-of-rusle106c/

Use:

- erosion requires climate, soil, topography, cover and support-practice factors;
- slope length, steepness and shape matter;
- slope alone does not establish erosion.

## `SRC-TWI-BEVEN-KIRKBY`

Topographic Wetness Index lineage:

```text
TWI = ln(a / tan(beta))
```

Beven & Kirkby framework; modern DEM application and resolution sensitivity documented in hydrological literature.

Reference implementation discussion:
https://hess.copernicus.org/articles/26/4837/2022/

Use:

- TWI as terrain-driven soil-moisture tendency proxy;
- hydrological conditioning / flow-routing dependency;
- not measured water.

## `SRC-TPI-WEISS`

Topographic Position Index:

```text
cell elevation - neighborhood mean elevation
```

Use:

- relative upper/lower landscape position;
- multi-scale logic;
- neighborhood size is part of method.

TPI is a terrain descriptor, not hydrological truth.

## Project authority

- `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md`
- Signal 01 `CORE_A_TEXTURE`
- Signal 02 `CORE_B_WATER_BEHAVIOUR`
- Signal 07 `CORE_C_SOIL_ANALYSIS` principles for identity/evidence
- ГОСПОДАРСТВО-ПІЛОТ calculation workbook v0.1
- live `fieldFactor.ts`
- live `господарство-пілот_field_geometry.v0.json`
- live `господарство-пілот_field_history.v0.json`.

---

# 23. ACCEPTANCE VERDICT

`CORE_D_RELIEF` final v1 is accepted as a **source-aware, multi-scale terrain fingerprint** provided implementation respects:

1. Geometry authority is established before DEM-derived field truth.
2. Polygon geometry origin and field assignment remain separate provenance axes.
3. Passport coordinate conflict cannot be silently ignored.
4. Free DEM = Standard.
5. RTK/machine elevation = Premium only after quality gate.
6. Declared slope/aspect = fallback evidence.
7. No `RELIEF_CALM` from absence of DEM.
8. No universal `slope >3% = limitation`.
9. No single slope value replaces a distribution.
10. Robust relief uses distributions, not only max-min.
11. Aspect is circular and becomes inactive/unstable on flat terrain.
12. TPI is multi-scale.
13. Hydrology is calculated with terrain context outside field boundary.
14. Raw and conditioned DEM are both retained.
15. Flow-routing/conditioning algorithms are versioned.
16. TWI is a proxy, not soil-moisture measurement.
17. Depressions from GLO-30 are candidates, not ponding truth.
18. Curvature/slope shape remain separate facets.
19. Within-field heterogeneity is preserved.
20. Five relative groups apply per metric with `reference_set` and `separation_confidence`.
21. Cross-resolution raw indices are not compared without method normalization.
22. CORE_D terrain facets share lineage with CORE_B terrain-water mechanisms.
23. Slope/TWI/flow carriers do not multiply the same mechanism.
24. Actual erosion needs rainfall + soil + topography + cover/management evidence.
25. Terrain-only proxy cannot hard-BLOCK by default.
26. Aspect force is contextual, not persistent.
27. Operability result stays in CORE_E/operations.
28. Terrain can justify zonal evaluation but not automatic prescription.
29. No hidden relief/terrain score.
30. All upgrades follow `RECALCULATE → CANDIDATE → CONFIRM → CURRENT → SNAPSHOT`.

---

# 24. NEXT SIGNAL

Після Owner review:

# `SIGNAL 09 · CORE_E_OPERABILITY`

Це останній CORE signal.

Головні задачі:

- відокремити **intrinsic field operability** від ресурсів господарства;
- access points / entrances;
- recurring wet entry;
- recurring impassability;
- permanent obstacles;
- headlands / narrow zones / geometry constraints;
- terrain contribution from CORE_D without double count;
- actual operation logs;
- `DECLARED_OPERABILITY_CONSTRAINT` fallback;
- weather/current wetness belongs Layer 2;
- machinery quantity / people / contractor / dryer do NOT belong CORE_E;
- no generic “field difficult” score;
- operation-specific contextual forces;
- exact handoff into Screen 03 and downstream Operations/Tillage/Seeding.
