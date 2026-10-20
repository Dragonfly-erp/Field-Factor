<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: d2a627a2ddef17ea11c2f1550d0137455e3447e1bebfe75a05bf3340ddda3811. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 02 · `CORE_B_WATER_BEHAVIOUR`
## Водний fingerprint поля: storage, buffering, entry/retention proxies і стійкі water-response facets

```yaml
artifact_type: FIELD_FACTOR_SIGNAL_CONTRACT
signal_key: CORE_B_WATER_BEHAVIOUR
signal_number: 02
registry_version: FIELD_FACTOR_V1
proposed_method_version: core_b_water_behaviour/v1.0.0
status: READY_FOR_OWNER_REVIEW
runtime_authority: false
implementation_authority: false
owner: Valentyn Yemets
method_owner: Valentyn Yemets
date: 2026-08-25
parent_resolution: FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25
previous_signal: FIELD_FACTOR_V1_SIGNAL_01_CORE_A_TEXTURE_2026-08-25
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_B_WATER_BEHAVIOUR` лишається стабільним top-level ключем `FIELD_CORE`, але більше **не має права бути одним ярликом** на кшталт:

```text
WATER_HOLDING_HIGH
WATER_HOLDING_MEDIUM
WATER_HOLDING_LOW
```

отриманим з одного CEC, однієї декларації дренажу або одного modelled AWC.

Він є:

> **persistent multi-facet water fingerprint конкретного поля — набором виміряних, modelled, proxy та declared носіїв, які описують здатність поля приймати, утримувати, передавати та втрачати воду, разом з uncertainty, applicability, source conflicts і relative position.**

Він **не є**:

- прогнозом ґрунтової вологи;
- моделлю APSIM/DSSAT;
- водним балансом поля;
- ET0 / P−ET0;
- актуальним rain-gap;
- поточним запасом води на дату;
- поточною погодою;
- crop-specific drought verdict;
- оцінкою «посухостійкості поля» одним числом;
- універсальним `WATER SCORE`;
- доказом доступної вологи метрового профілю з аналізу 0–30 см.

Ключова архітектурна межа:

```text
PERSISTENT CORE_B
= field-side water fingerprint

WEATHER / LIVE CONTEXT
= rain amount, rain-gap, heat, actual/forecast weather,
  measured starting water of the current season

LAYER 2
= Field water fingerprint
  × Weather
  × Crop / Candidate
  × Window
  × Decision
  → contextual water mechanism force
```

Тобто **rain-gap є одним із головних water forces v1, але він не записується назад у `CORE_B`**.

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

> **Які стійкі або повторювані властивості цього поля визначають, скільки води воно може прийняти, утримати й передати рослині, де ці властивості виміряні, де лише змодельовані або проксі, та наскільки поля господарства відрізняються між собою за доступним evidence?**

## 1.2 Людською мовою

Сигнал має допомогти відповісти:

- що ми реально знаємо про water storage у дослідженому шарі;
- чи є прямі water-retention measurements;
- чи є лише PTF/modelled оцінка;
- чи modelled метод взагалі застосовний до цього ґрунту;
- як texture, OM і структура підтримують або послаблюють water buffering;
- чи CEC дає корисний proxy, а не видається за вимір води;
- чи є повторювані wetness / ponding / poor-entry patterns;
- чи є stable satellite / spatial evidence водної поведінки;
- яке відносне положення поля серед полів господарства за **порівнюваним** water metric;
- наскільки це relative position реально розділяє поля;
- що невідомо.

## 1.3 На що сигнал НЕ відповідає

`CORE_B` не відповідає:

- скільки днів конкретна кукурудза витримає без дощу;
- чи буде посуха в липні;
- чи потрібен нижчий target stand;
- який FAO обрати;
- скільки води буде в ґрунті через 14 днів;
- який буде yield;
- скільки вологи є зараз, якщо її не виміряли;
- де проходить groundwater table, якщо її не спостерігали;
- що робить нинішній rain-gap з конкретною фазою культури.

Це питання Layer 2.

---

# 2. ПРИНАЛЕЖНІСТЬ І МЕЖА

## 2.1 Що належить `CORE_B`

До persistent `CORE_B` можуть належати:

- direct water-retention characteristics по конкретних шарах;
- modelled water-retention characteristics у легальному domain;
- relative water-position descriptors;
- persistent OM-mediated buffering facet;
- texture-mediated water-storage / entry facet;
- CEC supporting proxy;
- stable structure/infiltration susceptibility proxy;
- persistent wetness / waterlogging / drainage pattern;
- permanent irrigation/drainage infrastructure presence, якщо вона справді належить полю;
- stable multi-year satellite water-response proxy;
- persistent terrain-linked accumulation / drying proxy, якщо він derived з `CORE_D`;
- explicit UNKNOWN/conflict.

## 2.2 Що належить іншим сигналам, але може бути input

### `CORE_A_TEXTURE`

- particle-size distribution;
- bulk density;
- total porosity;
- crusting/structure observations;
- compaction/root restriction.

`CORE_B` може їх читати як upstream evidence, але не дублює як незалежні голоси.

### `CORE_C_ORGANIC_MATTER`

- raw OM measurement;
- method;
- source conflict.

`CORE_B` може породити `OM_WATER_BUFFER_FACET`, але він має shared lineage з `CORE_C_ORGANIC_MATTER`.

### `CORE_C_BASE_SATURATION / soil chemistry`

CEC — хімічний/charge descriptor. Він може бути supporting proxy water substrate, але **CEC ≠ PAW**.

### `CORE_D_RELIEF`

- slope;
- curvature;
- accumulation/wash zones;
- TWI/flow derivatives.

`CORE_B` споживає ці upstream facts для terrain-water proxy.

## 2.3 Що НЕ живе в persistent CORE_B

- поточні опади;
- current rain-gap;
- прогноз;
- heat spell;
- actual starting water current season;
- current crop;
- current hybrid;
- current BBCH;
- target stand;
- current irrigation application;
- поточне live soil-moisture sensor reading як сезонний state.

Вони живуть у Weather / live evidence / Technology і входять у Layer 2.

## 2.4 Temporal semantics

Persistent facets мають slow semantics:

```text
water-retention method        → до нового аналізу / зміни profile evidence
OM-mediated buffer            → повільно, за лабораторними кампаніями
stable satellite response     → multi-year / governed refresh
wetness/drainage recurrence   → після закриття сезонів
terrain proxy                 → до зміни geometry/DEM
```

Rain-gap і current water мають fast semantics і не переписують `CORE_B`.

---

# 3. ВИМІРИ Й АТОМИ

`CORE_B_WATER_BEHAVIOUR` — facet bundle. Механізми читають потрібні facets, а не один універсальний state.

| Facet / atom | Що зберігаємо | Metadata | Origin | Чого НЕ доводить |
|---|---|---|---|---|
| `WATER_RETENTION_CURVE_LAYER` | θ при заданих potentials / curve | method, depth, sample, lab, date | MEASURED | профіль поза виміряним шаром |
| `FIELD_CAPACITY_LAYER` | θFC | exact method/potential | MEASURED / DERIVED | water available to a crop by itself |
| `WILTING_POINT_LAYER` | θPWP | exact method/potential | MEASURED / DERIVED | root access |
| `AWC_LAYER` | θFC−θPWP або mm layer⁻¹ | method, depth, formula | MEASURED / DERIVED | actual water on a given date |
| `MODELLED_AWC_LAYER` | mm у конкретному шарі | PTF id/version, domain flags, inputs | MODELLED | measured PAW |
| `MODEL_DOMAIN_STATUS` | IN_DOMAIN / OUT_OF_DOMAIN / CONFLICT | exact criteria | DERIVED | water state |
| `WATER_RELATIVE_POSITION` | rank + 5-group | metric_ref, reference_set, n | DERIVED | large physical difference |
| `SEPARATION_CONFIDENCE` | VERY_LOW…VERY_HIGH | uncertainty method | DERIVED | field quality |
| `OM_WATER_BUFFER_FACET` | OM amount + water effect class | source OM ref, method, mapping | DERIVED / PROXY | fixed X mm per 1% OM |
| `TEXTURE_WATER_FACET` | texture-driven retention/entry prior | texture ref, rule | DERIVED | whole water behavior |
| `CEC_WATER_PROXY` | supporting substrate proxy | CEC method, rule, lineage | PROXY | PAW |
| `INFILTRATION_ENTRY_PROXY` | relative entry/runoff susceptibility | CORE_A + CORE_D + evidence | DERIVED / PROXY | measured infiltration rate |
| `WETNESS_PATTERN` | recurrent ponding/wet-entry/wet-zone behavior | years, coverage, source | OBSERVED / DERIVED | groundwater depth |
| `GROUNDWATER_OBSERVATION` | depth/time series if known | well/sensor/date | MEASURED / DECLARED | perennial support if one observation |
| `SATELLITE_WATER_RESPONSE_PROXY` | stable repeated water-response descriptor | sensor, index/model, years, masks | DERIVED / PROXY | root-zone moisture measurement |
| `IRRIGATION_INFRASTRUCTURE` | presence/capability of permanent system | infrastructure evidence | DECLARED / MEASURED | actual irrigation this season |
| `WATER_SOURCE_STATUS` | source/assignment/conflict | source ids, assignment | DERIVED | physical water state |

## 3.1 Мінімальний persistent carrier

Мінімум:

```text
one governed field-side water carrier
+
provenance
+
spatial/depth scope
+
uncertainty
```

Carrier може бути лише proxy. У такому разі maturity/confidence це показують.

## 3.2 Premium water storage carrier

Найсильніший carrier:

```text
field-identified retention measurements
by layer
with comparable method
```

або direct profile water-capacity measurement із відомими FC/PWP semantics.

## 3.3 Starting water — окремо

Measured starting soil water важливий, але це **не persistent CORE_B state**.

Запис:

```text
CURRENT_SOIL_WATER_PROFILE
```

живе у seasonal/live context і читає `CORE_B` як field-side buffer.

---

# 4. ДРАБИНА ДАНИХ

## 4.1 Premium

- field-labelled retention curve по шарах;
- direct FC/PWP за валідним методом;
- soil-moisture profile по ≥2 глибинах із каліброваними датчиками/gravimetric validation;
- repeated wetness/ponding observations з GPS;
- RTK/DEM + validated terrain-water model;
- calibrated satellite water-response model на цьому господарстві.

## 4.2 Standard

- governed particle-size + OM + BD, які лежать у domain approved PTF;
- field-labelled texture + OM with known methods;
- declared drainage/wetness with repeated confirmation;
- coarse DEM / Copernicus/SRTM terrain proxy;
- multi-year satellite pattern без local calibration, але з quality control.

## 4.3 Fallback / Proxy

- declared texture;
- CEC as substrate proxy;
- expert declared wetness;
- recurrent operation delay attributed to wet entry;
- recurring satellite/NDVI/SAR pattern;
- historical spatial yield pattern after confound screen;
- structure/crusting proxies from `CORE_A`.

Proxy може реально впливати на decision, але:

```text
origin = PROXY
maturity <= PROVISIONAL_LOCAL
confidence ceiling defined by method
hard_gate = false
```

## 4.4 External

- soil map;
- regional soil series;
- generic texture water table;
- literature prior.

External сам не стає field truth.

## 4.5 HOLD

Якщо жоден carrier не проходить minimum evidence:

```text
CORE_B profile = UNRESOLVED
```

але Data Gap output обов’язковий.

---

# 5. DERIVATIONS / РОЗРАХУНКИ

# 5.1 Direct AWC

Якщо є direct FC/PWP:

```text
AWC_vv = θFC − θPWP

AWC_mm_layer
= (θFC − θPWP) × layer_thickness_mm
```

Обов’язково:

- однакові moisture-basis semantics;
- exact pressure/method;
- layer;
- uncertainty;
- no extrapolation beyond layer.

## 5.2 Saxton–Rawls PTF

Saxton–Rawls 2006 може бути **MODELLED carrier**, не measured PAW.

Поточна v0.1 формула:

```text
θ1500 = f(sand, clay, OM)
θ33   = f(sand, clay, OM)
AWC_0_30 = (θ33 − θ1500) × 300 mm
```

Транскрипція формул у v0.1 була незалежно перевірена й арифметично відтворюється.

### Domain rule

У final v1 PTF має `MODEL_DOMAIN_STATUS`.

Консервативний v1 guard для S&R:

```text
OM <= 8%
1.0 <= bulk_density <= 1.8 g/cm³
clay <= 60%
sand <= 95%
+
soil/source assignment acceptable
```

Якщо guard не проходить:

```text
MODEL_DOMAIN_STATUS = OUT_OF_DOMAIN
MODELLED_AWC = null as canonical
```

### Критично

```text
OM_raw = 22.8%
→ НЕ OM_used = 8% як canonical truth
```

Можна:

```text
OM=8 sensitivity scenario
```

але лише:

```text
SENSITIVITY_ONLY
runtime_authority=false
```

## 5.3 Physical plausibility guard

Будь-який PTF output проходить:

```text
0 <= θPWP <= θFC <= θS <= physically_compatible_porosity
```

Якщо `θS > porosity` поза tolerance:

```text
MODEL_PHYSICAL_CONFLICT
→ canonical PTF output rejected
```

Не «підправляємо» output.

## 5.4 Relative position — 5 groups

Коли існує **порівнюваний common metric**:

```text
metric_ref
+
same method/depth semantics
+
reference_set
```

обчислюємо:

```text
rank
percentile
relative_group
```

v1 groups:

```text
VERY_LOW   <= p20
LOW        >p20..p40
MID        >p40..p60
HIGH       >p60..p80
VERY_HIGH  >p80
```

Це **relative position**, не доказ великої фізичної різниці.

Поруч обов’язково:

```text
SEPARATION_CONFIDENCE
```

### Якщо metric різними методами

Не змішуємо measured, PTF і satellite number в один numeric reference set.

Потрібен:

```text
COMPARISON_COHORT / metric_ref
```

Для cross-carrier position дозволений лише окремий versioned proxy comparator.

## 5.5 Separation confidence

Має враховувати щонайменше:

- method uncertainty;
- within-field uncertainty;
- distance to group boundaries;
- overlap with neighbours;
- n/reference-set stability.

Принцип:

```text
rank exists
≠ strong separation
```

Наприклад:

```text
relative_group = HIGH
separation_confidence = VERY_LOW
```

є легальним.

## 5.6 OM water-buffer facet

Owner decision:

> OM є реальною water-buffering силою, але не остаточною і не заміною rainfall.

Scientific evidence підтверджує позитивний зв’язок, але величина залежить від texture, structure, mineralogy та baseline OM.

Тому v1 забороняє:

```text
1% OM = universal X mm
```

або:

```text
3% OM = guaranteed N weeks without rain
```

`OM_WATER_BUFFER_FACET` має бути:

```text
OM raw
+
texture/context
+
versioned response class
+
uncertainty
```

Exact mapping — `PROVISIONAL_LOCAL` до local validation.

## 5.7 CEC proxy

CEC:

- відображає charge capacity;
- сильно пов’язана з clay type/amount та OM;
- може корелювати з water-holding substrate;
- **не є прямим виміром PAW**.

Final rule:

```text
CEC alone
→ never WATER_HOLDING_HIGH / MEDIUM / LOW as measured truth
```

CEC може:

- підтвердити/суперечити texture+OM interpretation;
- бути fallback proxy;
- брати участь у named water-substrate mechanism.

Через shared lineage він не дає окремий independent vote поруч із texture/OM.

## 5.8 Infiltration / water-entry proxy

Вимір infiltration рідко доступний.

Тому v1 дозволяє synthetic/derived proxy з:

```text
texture
+ structure/crusting
+ compaction
+ slope/flow
+ recurrent ponding/runoff
+ satellite evidence
```

Але він називається:

```text
INFILTRATION_ENTRY_PROXY
```

не:

```text
INFILTRATION_RATE_MM_H
```

без виміру.

## 5.9 Satellite proxy

Remote sensing може давати valuable field-scale proxy, але surface response ≠ root-zone measurement.

`SATELLITE_WATER_RESPONSE_PROXY` вимагає:

- sensor/product;
- cloud/vegetation mask;
- temporal window;
- years;
- spatial resolution;
- crop/management confound screen;
- local validation if load-bearing.

Single-date NDVI не стає persistent water property.

---

# 6. FACETS / STATES

`CORE_B` не має одного substantive state. Він має parallel facets.

## 6.1 Profile-level state

```text
WATER_PROFILE_ESTABLISHED
WATER_PROFILE_PARTIAL
WATER_PROFILE_PROVISIONAL
WATER_PROFILE_CONFLICTED
WATER_PROFILE_UNRESOLVED
```

Це maturity/readiness container, не agronomic vote.

## 6.2 Storage facet

```text
DIRECT_STORAGE_MEASURED
MODELLED_STORAGE_IN_DOMAIN
MODELLED_STORAGE_OUT_OF_DOMAIN
STORAGE_UNKNOWN
```

+ numeric value/range.

## 6.3 Relative position

```text
VERY_LOW
LOW
MID
HIGH
VERY_HIGH
UNKNOWN_NOT_COMPARABLE
```

+ rank + separation confidence.

## 6.4 OM-buffer facet

Для v1 state names:

```text
OM_BUFFER_VERY_LOW
OM_BUFFER_LOW
OM_BUFFER_MID
OM_BUFFER_HIGH
OM_BUFFER_VERY_HIGH
OM_BUFFER_UNKNOWN
```

Але exact mapping не hardcoded у signal contract — живе в Parameter Registry.

## 6.5 CEC proxy facet

```text
CEC_PROXY_SUPPORTS_LOWER_BUFFER
CEC_PROXY_NEUTRAL
CEC_PROXY_SUPPORTS_HIGHER_BUFFER
CEC_PROXY_CONFLICT
CEC_PROXY_UNKNOWN
```

Це supporting proxy, не самостійний capacity verdict.

## 6.6 Wetness/drainage facet

```text
WETNESS_RECURRENT_CONFIRMED
WETNESS_DECLARED
NO_WETNESS_RECORDED_WITH_COVERAGE
WETNESS_UNKNOWN
```

Не:

```text
GOOD_DRAINAGE = SAFE
```

## 6.7 Infiltration/entry facet

```text
ENTRY_RAPID_PROXY
ENTRY_INTERMEDIATE_PROXY
ENTRY_SLOW_PROXY
RUNOFF_PRONE_PROXY
ENTRY_UNKNOWN
```

Усі proxy states несуть provenance і confidence.

## 6.8 Satellite response

```text
SAT_WATER_RESPONSE_HIGH_BUFFER_PROXY
SAT_WATER_RESPONSE_MID_PROXY
SAT_WATER_RESPONSE_LOW_BUFFER_PROXY
SAT_WATER_RESPONSE_CONFLICT
SAT_WATER_RESPONSE_UNKNOWN
```

Тільки після multi-year/stability contract.

---

# 7. METHODS / PARAMETERS

## 7.1 Method Registry entries

Мінімальний набір:

```text
CB-M01 DIRECT_WATER_RETENTION
CB-M02 SAXTON_RAWLS_2006_PTF
CB-M03 S_R_DOMAIN_GUARD
CB-M04 PHYSICAL_PLAUSIBILITY_GUARD
CB-M05 WATER_RELATIVE_POSITION_P20
CB-M06 SEPARATION_CONFIDENCE
CB-M07 OM_WATER_BUFFER_MAPPING
CB-M08 CEC_SUPPORT_PROXY
CB-M09 INFILTRATION_ENTRY_PROXY
CB-M10 WETNESS_RECURRENCE
CB-M11 SATELLITE_WATER_RESPONSE
CB-M12 WATER_SOURCE_CONFLICT
```

## 7.2 Параметри, які НЕ можна сховати у code

- S&R applicability boundaries;
- relative p20/p40/p60/p80 method;
- OM water-buffer bands;
- CEC proxy mapping;
- infiltration proxy logic;
- wetness recurrence minimum evidence;
- satellite stability minimum years;
- comparison-cohort rule;
- separation-confidence method.

## 7.3 Заборонені параметри v1

- ET0;
- P−ET0;
- universal `1% OM → X mm`;
- universal `DT50`-подібні water multipliers;
- global `CEC≥25 → water high` як field truth;
- 14/21/28 dry-spell days as universal field-factor constants;
- 0–30 → 1 m extrapolation;
- hidden water score.

---

# 8. MATURITY

## 8.1 Direct retention

```text
maturity = PROVEN / PARTIAL
```

залежно від method/coverage.

## 8.2 S&R

```text
IN_DOMAIN + source authority
→ PARTIAL / PROVISIONAL_LOCAL

OUT_OF_DOMAIN
→ WRONG_FOR_THIS_INPUT
```

Не entire method wrong; його застосування до конкретного input wrong.

## 8.3 OM buffer

```text
PARTIAL / PROVISIONAL_LOCAL
```

до local calibration.

## 8.4 CEC proxy

```text
PROVISIONAL_LOCAL
confidence ceiling = MEDIUM
```

самостійний hard gate заборонений.

## 8.5 Satellite proxy

До local calibration:

```text
PROVISIONAL_LOCAL
hard_gate = false
```

## 8.6 Wetness declaration

```text
DECLARED
```

може реально впливати, але не стає `MEASURED`.

---

# 9. UNCERTAINTY

`CORE_B` має найбільший ризик false precision серед CORE.

## 9.1 Обов’язкові uncertainty fields

```text
measurement_uncertainty
model_uncertainty
domain_status
assignment_confidence
depth_scope
spatial_scope
reference_set
separation_confidence
source_conflict
proxy_limitations
```

## 9.2 Критична заборона

Не можна мати:

```text
AWC = 49.8 mm
relative_group = HIGH
```

без:

```text
method
depth
uncertainty
reference_set
separation_confidence
```

## 9.3 Asymmetric uncertainty

У v1 не вводимо складну окрему `uncertainty_shape` як обов’язкове поле.

Але conservative handling rules можуть бути mechanism-specific у Layer 2.

---

# 10. SHARED LINEAGE / DOUBLE COUNTING

## 10.1 Parent lineage

```text
FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING
```

може включати upstream:

- texture;
- OM;
- CEC;
- bulk density/structure where relevant.

## 10.2 Правило

Texture, OM і CEC **не є трьома незалежними голосами water buffering**.

Вони можуть бути трьома evidence carriers одного water-substrate mechanism.

## 10.3 Drainage/wetness

Persistent recurrent wetness може мати окремий lineage:

```text
FFL_FIELD_WETNESS_BEHAVIOUR
```

тільки після доказового review.

## 10.4 Satellite

Satellite proxy, якщо побудований з тієї ж water response, не дає окремий голос поверх observed wetness без lineage review.

## 10.5 Topography

CORE_D-derived terrain water proxy має shared lineage із `CORE_D_RELIEF` і не множиться як незалежний slope vote.

---

# 11. CONTEXTUAL MECHANISMS / ЩУПАЛЬЦЯ

Persistent `CORE_B` сам не каже «менша густота» або «ранній FAO».

Він живить named Layer-2 mechanisms.

## 11.1 `WATER_BUFFER_SHORTFALL`

```text
CORE_B water storage/buffer facets
× rain-gap / weather exposure
× crop window sensitivity
× current starting water if measured
× candidate response
→ water tension force
```

Potential consumers:

- Crop Selection;
- Hybrid/Variety;
- Target Stand;
- Sowing;
- Nutrition timing;
- Protection timing;
- Operations.

## 11.2 `WATERLOG_WETNESS_TENSION`

```text
recurrent wetness / accumulation
× crop/candidate susceptibility
× sowing/operation window
× current wet weather
→ wetness force
```

## 11.3 `WATER_ENTRY_RUNOFF_TENSION`

```text
entry/infiltration proxy
× rainfall intensity/event
× slope/terrain
× residue/tillage context
→ runoff / establishment / erosion-linked tension
```

## 11.4 `STARTING_WATER_RESERVE_CONTEXT`

Measured starting water:

- is not `CORE_B`;
- uses `CORE_B` to interpret persistence/value;
- may be more load-bearing for winter crops;
- for spring crops remains highly dependent on later rainfall.

## 11.5 `SATELLITE_WATER_RESPONSE_CONTEXT`

Stable satellite proxy can alter mechanism importance/confidence, but:

```text
proxy ≠ measured root-zone moisture
```

---

# 12. 7-LEVEL FORCE MAPPING

## 12.1 Force scale

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

`BLOCK` is separate.

## 12.2 No universal water-force table inside CORE_B

Signal 02 **не hardcode-ить** crop-independent table:

```text
LOW_BUFFER → STRONG
```

бо сила народжується тільки в context.

## 12.3 Mapping architecture

For `WATER_BUFFER_SHORTFALL`:

```text
RAIN_GAP_EXPOSURE_BAND
× CORE_B relative/storage state
× CROP_WINDOW_SENSITIVITY
× STARTING_WATER_CONTEXT if measured
→ FORCE_BAND
```

Exact cells живуть у:

```text
Mechanism Registry:
WATER_BUFFER_SHORTFALL@version
```

## 12.4 Monotonicity invariants

Для однієї культури/вікна:

1. більший rain-gap exposure не може автоматично зменшити water tension;
2. нижчий field buffer не може автоматично зменшити tension;
3. better candidate water response може зменшити candidate-specific tension, але не переписує field state;
4. measured high starting water може зменшити current-season tension, але не підвищує persistent CORE_B;
5. confidence не множиться на force.

## 12.5 Proxy ceiling

Proxy-only water signal:

```text
may reach EXTREME tension
confidence may remain LOW/MEDIUM
hard gate = false unless separate gate contract
```

Це зберігає Owner rule:

> сильний можливий наслідок ≠ сильний доказ.

---

# 13. CONSUMERS

## 13.1 Crop Selection

Читає:

- water-buffer facets;
- recurrent wetness;
- current weather through Layer 2.

Не читає `CORE_B` як один `GOOD/BAD`.

## 13.2 Hybrid/Variety

Може активувати candidate traits:

- drought response;
- maturity/season placement;
- density plasticity;
- root/canopy response;
- stay-green;
- wetness tolerance.

Traits active contextually, не завжди.

## 13.3 Target Stand / Seeding

Water mechanism може змінювати feasible envelope.

Не видає seed rate сам.

## 13.4 Nutrition

Може впливати на:

- timing;
- placement;
- split strategy;
- leaching/runoff risk context.

Не обчислює nutrient dose з CORE_B.

## 13.5 Protection

Може впливати на:

- wetness/disease exposure;
- spray windows;
- uptake/activation context.

Не генерує generic programme.

## 13.6 Tillage / Residue / Operations

Може активувати:

- runoff;
- wet-entry;
- trafficability;
- residue/water retention tensions.

Commerce не змінює agronomic result.

---

# 14. LOCAL CALIBRATION

`CORE_B` — один із головних кандидатів для local calibration.

## 14.1 Що калібруємо

Не raw facts.

Калібруємо mappings:

```text
field water facet
× weather exposure
× crop/window
→ observed component outcome
```

## 14.2 Допустимі outcomes

- emergence/establishment;
- days to visible stress;
- canopy persistence;
- measured soil-water depletion;
- recurrent wetness;
- harvest moisture context;
- crop-specific relative response;
- actual operation delay.

Yield може бути historical observation, але calibration не стає yield prediction.

## 14.3 Evidence contract

Кожний mechanism має свій contract:

- repeated comparable seasons;
- strip/field contrasts;
- in-situ water measurements;
- satellite + ground validation;
- local scouting.

## 14.4 Lifecycle

```text
CALIBRATION_PROPOSAL
→ old/new comparison
→ backtest
→ Owner review
→ ACCEPT
→ LOCAL_MAPPING@new_version
```

---

# 15. RECALCULATION TRIGGERS

Persistent `CORE_B` recalculates when load-bearing inputs change:

- new soil/retention analysis;
- soil assignment resolution;
- texture/OM/CEC correction;
- new validated satellite multi-year model;
- new DEM/RTK terrain model;
- recurring wetness evidence closes season;
- parameter/method version changes;
- local calibration version changes;
- field split/merge;
- reference set changes for relative groups.

Does NOT trigger persistent recalculation:

- today’s rain;
- current rain-gap;
- forecast;
- one live soil-water reading.

These trigger Layer 2 only.

---

# 16. DATA GAPS / ACQUISITION

## 16.1 Current critical gaps

1. soil authority reconciliation;
2. actual lab method for OM/texture/CEC carriers;
3. direct retention/FC/PWP absent;
4. subsoil profile mostly absent;
5. measured infiltration absent;
6. groundwater usually unknown;
7. validated satellite water model absent;
8. stable wetness coverage incomplete;
9. weather binding must remain explicit;
10. exact rain-gap method belongs downstream registry.

## 16.2 Acquisition routes

### Direct

- retention curve;
- gravimetric water profile;
- calibrated probes;
- soil pits/structure;
- repeated field wetness observations.

### Derived

- texture/OM PTF in domain;
- DEM/TWI/flow;
- RTK terrain;
- satellite time series.

### Proxy

- CEC;
- declared drainage;
- operation delays;
- recurring wet spots;
- spatial yield/satellite patterns.

### Manual

- expert-declared wetness/water-behaviour notes with author and date.

## 16.3 Data Gap output example

```yaml
gap:
  signal: CORE_B_WATER_BEHAVIOUR
  facet: WATER_STORAGE_PROFILE
  missing: direct retention/profile evidence
  why_it_matters: "0–30 cm model cannot establish full field water buffer"
  acquisition_route:
    - "retention measurement by layer"
    - "calibrated soil-water profile"
  data_owner: FARM / SOIL_DATA_OWNER
  expected_decision_impact:
    - Hybrid
    - TargetStand
  priority: HIGH
```

---

# 17. GOLDEN CASES

## GC-B01 · OM > 8%

Input:

```text
OM = 22.8%
S&R requested
```

Expected:

```text
MODEL_DOMAIN_STATUS = OUT_OF_DOMAIN
canonical MODELLED_AWC = null
sensitivity OM=8 may be shown separately
```

## GC-B02 · BD outside conservative PTF domain

```text
BD = 0.83 g/cm³
```

Expected:

```text
PTF domain flag
no silent canonical model
```

## GC-B03 · Physical contradiction

```text
θS model > porosity
```

Expected:

```text
MODEL_PHYSICAL_CONFLICT
output rejected
```

## GC-B04 · 0–30 does not become 0–100

```text
AWC_0_30 = known
subsoil = unknown
```

Expected:

```text
AWC_0_100 = UNKNOWN
```

## GC-B05 · CEC alone

```text
CEC = 30
texture/OM unclear
```

Expected:

```text
CEC_WATER_PROXY may be high-support
NO direct WATER_HOLDING_HIGH truth
```

## GC-B06 · High OM does not create universal mm

```text
OM 2% → 4%
```

Expected:

```text
no fixed +X mm rule unless mapping/source explicitly selected
```

## GC-B07 · Relative rank + low separation

Two fields differ by 1 mm with model uncertainty ±10 mm.

Expected:

```text
rank/group shown if common metric exists
separation_confidence = VERY_LOW
```

## GC-B08 · No comparable metric

Field A direct retention, Field B unrelated satellite metric, no approved cross-carrier comparator.

Expected:

```text
cross-field numeric water rank = UNKNOWN_NOT_COMPARABLE
```

## GC-B09 · Current rain-gap

Same field, two seasons:

```text
year A short gap
year B long critical gap
```

Expected:

```text
persistent CORE_B unchanged
Layer-2 water force changes
```

## GC-B10 · Same rain-gap, two fields

Same crop/window/weather.

Field 1 stronger field buffer than Field 2.

Expected:

```text
different contextual water force
```

This is a core proof of the rheostat.

## GC-B11 · Starting water

Measured high starting water this spring.

Expected:

```text
current Layer-2 context changes
CORE_B CURRENT does not auto-rewrite
```

## GC-B12 · Satellite proxy

Stable multi-year satellite pattern, no ground calibration.

Expected:

```text
origin = PROXY
maturity = PROVISIONAL_LOCAL
hard_gate = false
```

## GC-B13 · Poor drainage declaration

```text
drainageRaw = "Поганий"
no repeated measured wetness
```

Expected:

```text
WETNESS_DECLARED
not MEASURED
not automatic hard BLOCK
```

## GC-B14 · Recurrent wetness with coverage

3 seasons documented ponding/wet-entry.

Expected:

```text
WETNESS_RECURRENT_CONFIRMED
higher confidence
```

## GC-B15 · Texture + OM + CEC double counting

All three point to low buffer.

Expected:

```text
one substrate lineage
not 3 votes
```

## GC-B16 · CORE_D topography

High TWI/accumulation proxy and recurrent wetness.

Expected:

```text
terrain evidence may strengthen wetness mechanism
slope not counted twice
```

## GC-B17 · Candidate changes

Same field/weather, two hybrids with different drought response.

Expected:

```text
CORE_B identical
candidate-specific contextual force differs
```

## GC-B18 · Confidence not multiplied

```text
force = EXTREME
confidence = LOW
```

Expected:

```text
both fields preserved
no 0.2/0.3 reduced score
```

## GC-B19 · Current weather no persistence

Large rainfall tomorrow.

Expected:

```text
no persistent CORE_B mutation
```

## GC-B20 · Parameter bump

Change `OM_WATER_BUFFER_MAPPING@v1 → v2`.

Expected:

```text
RECALCULATE
→ CANDIDATE
→ delta
→ human confirm
→ CURRENT
old snapshot reproducible
```

---

# 18. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 18.1 Що live runtime робить зараз

Current runtime `fieldFactor.ts` має один active carrier для `CORE_B`:

```text
DRAINAGE
or
CEC_PROXY
or
NONE
```

Якщо drainage declared poor:

```text
state = DRAINAGE_LIMITED
```

Якщо ні — CEC через `holdingByCec()`:

```text
CEC <12  → LIGHT
12–<25   → MEDIUM
>=25     → HEAVY
```

і signal стає:

```text
WATER_HOLDING_LOW / MEDIUM / HIGH
```

Сам current code уже чесно коментує:

```text
CEC ≠ PAW
root access not established
```

але state vocabulary все одно виглядає сильніше, ніж evidence.

Коли drainage є active carrier, CEC measurement лишається видимим, але його water context не має окремого state. Code прямо називає це:

```text
CORE_B_COMPOUND_INFORMATION_LOSS
```

## 18.2 Що міняє final v1

### Було

```text
one carrier wins
→ one state
```

### Стає

```text
one top-level key
→ multiple parallel facets
→ no carrier suppression
```

### Було

```text
CEC proxy
→ WATER_HOLDING_HIGH/MEDIUM/LOW
```

### Стає

```text
CEC
→ CEC_WATER_PROXY
→ shared substrate lineage
→ no direct PAW claim
```

### Було

```text
drainage declaration
→ DRAINAGE_LIMITED
```

### Стає

```text
drainage declaration
→ WETNESS_DECLARED
```

Repeated actual evidence can later become:

```text
WETNESS_RECURRENT_CONFIRMED
```

### Було

No AWC/OM/BD water carrier in live engine.

### Стає

Input/service must expose:

- texture reference;
- OM reference;
- CEC reference;
- direct/modelled retention;
- model-domain status;
- relative-position metric;
- separation confidence;
- wetness evidence;
- satellite/terrain proxy when available.

## 18.3 Runtime contract changes required

1. `FieldFactorSignalV1` or successor must support parallel facets/substates.
2. `CORE_B` cannot use single `WaterCarrierV1` as final architecture.
3. `holdingByCec()` remains historical/provisional utility, not final source of water truth.
4. `CORE_B_COMPOUND_INFORMATION_LOSS` eliminated structurally.
5. shared-lineage refs become facet-level.
6. current Weather remains outside Field Factor.
7. current rain-gap mechanism is a Layer-2 consumer, not signal state.
8. parameter/mapping references become versioned.
9. per-facet provenance/confidence required.
10. no aggregate CORE_B score.

---

# 19. ГОСПОДАРСТВО-ПІЛОТ v0.1 → EXPECTED v0.2 DELTA

Current workbook v0.1 has 21 `CORE_B` rows.

Recomputed facts from `Water_Model`:

```text
21 fields total
14/21 OM > 8%
14/21 input_sensitivity = HIGH
9/21 raw θS > porosity
AWC_raw range 44.0–72.5 mm (0–30)
AWC_sensitivity range 44.0–51.8 mm
current AWC bands: 7 lower / 8 middle / 6 upper
```

Using conservative S&R domain guard:

```text
OM <= 8
BD 1.0–1.8
clay <=60
sand <=95
```

only **6/21** current workbook rows are cleanly eligible before soil-authority review.

Therefore v0.2 must NOT simply reproduce the existing 21 farm-relative PTF terciles.

Expected:

```text
21/21:
  WATER_PROFILE with explicit source/conflict status

majority:
  S&R canonical output OUT_OF_DOMAIN or CONFLICTED
  sensitivity can remain visible but non-authoritative

all:
  no 0–30 → 1 m extrapolation
  CEC becomes proxy facet, not water truth
  drainage/wetness does not suppress other facets
```

Relative 5-group water position is calculated only from a governed **common comparable metric** or an explicitly approved proxy comparator.

Until then:

```text
rank may exist per comparable cohort
cross-carrier group may be UNKNOWN_NOT_COMPARABLE
```

This is not failure; it is the cost of honest method semantics.

---

# 20. SOURCE / AUTHORITY NOTES

## Scientific anchors

### `SRC-SR2006`

Saxton, K.E.; Rawls, W.J. (2006).  
**Soil Water Characteristic Estimates by Texture and Organic Matter for Hydrologic Solutions.**  
Soil Science Society of America Journal 70:1569–1578. DOI: `10.2136/sssaj2005.0117`.

Use in v1:

- PTF candidate;
- equations;
- explicit model/domain governance;
- not measured PAW.

### `SRC-HUDSON1994`

Hudson, B.D. (1994).  
**Soil organic matter and available water capacity.**  
Journal of Soil and Water Conservation 49(2):189–194. DOI: `10.1080/00224561.1994.12456850`.

Use:

- evidence that OM and AWC relationship is real;
- effect differs by texture;
- not a universal 1%-to-mm rule.

### `SRC-LIBOHOVA2018`

Libohova, Z. et al. (2018).  
**Reevaluating the effects of soil organic matter and other properties on available water-holding capacity using the National Cooperative Soil Survey Characterization Database.**  
Journal of Soil and Water Conservation 73(4):411–421. DOI: `10.2489/jswc.73.4.411`.

Use:

- OM effect is real but complex;
- texture/mineralogy/BD matter;
- warnings against exaggerated universal OM-water claims.

### `SRC-REMOTE2023`

Field-scale soil moisture review (Smart Agricultural Technology, 2023, 100330).

Use:

- no single operational method provides perfect continuous 3D field-scale soil moisture;
- satellite/remote sensing is useful but method/depth/spatial semantics matter.

### `SRC-TWI2021`

Topographic Wetness Index method evaluation, Science of the Total Environment 757 (2021), 143785.

Use:

- DEM/TWI is a terrain-driven soil-moisture proxy;
- algorithm choice affects performance;
- TWI is not measured soil water.

## Project authority

Owner decisions in `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25` dominate where they are product-method choices:

- no ET0 v1;
- rain-gap as major Layer-2 force;
- OM as separate water-buffering force;
- proxy/satellite allowed;
- 5 relative groups + separation confidence;
- no 0–30→1m extrapolation;
- local calibration;
- 7-level force;
- persistent Field Factor separate from contextual Router.

---

# 21. ACCEPTANCE VERDICT

`CORE_B_WATER_BEHAVIOUR v1` is acceptable for final Registry if Owner accepts these load-bearing decisions:

1. `CORE_B` is a **multi-facet water fingerprint**, not one water-holding state.
2. CEC is supporting proxy, not PAW.
3. S&R is canonical only inside explicit domain; OM=8 cap is sensitivity only.
4. Current rain-gap and starting water are Layer-2/live inputs, not persistent state.
5. Relative water position uses 5 groups + separation confidence and requires comparable metric semantics.
6. OM is a real water-buffer force but no universal mm-per-1% constant is canonized.
7. Satellite/terrain/infiltration carriers are legal proxies with explicit ceilings and lineage.
8. No 0–30 cm extrapolation to 1 m.
9. Current runtime’s single-carrier architecture is replaced by parallel facets.
10. Water influence downstream is generated only by named contextual mechanisms and 7-level force mappings.

---

# 22. NEXT SIGNAL

After Owner review:

```text
Signal 03
CORE_C_PH
```

It must reuse:

- soil-authority protocol;
- method-as-part-of-number;
- descriptive state ≠ nutrient recommendation;
- pH water/chemistry lineage where relevant;
- Layer-2 activation for crop/nutrient/carryover mechanisms.
