<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: b363e4891c7f824a97d088c677ef4827cef3c86a0cb6f75ef67ab3a46fcd9fe7. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# SIGNAL 01 · `CORE_A_TEXTURE`
## Фізичний субстрат і підтверджені структурні обмеження поля

```yaml
artifact_type: FIELD_FACTOR_SIGNAL_CONTRACT
signal_key: CORE_A_TEXTURE
signal_number: 01
registry_version: FIELD_FACTOR_V1
proposed_method_version: core_a_texture/v1.0.0
status: READY_FOR_OWNER_REVIEW
runtime_authority: false
implementation_authority: false
owner: Valentyn Yemets
method_owner: Valentyn Yemets
date: 2026-08-25
parent_resolution: FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25
```

---

# 0. ГОЛОВНИЙ ВЕРДИКТ

`CORE_A_TEXTURE` лишається стабільним top-level ключем Field Factor v1, але його зміст уточнюється.

Він **не є**:

- оцінкою «добрий або поганий ґрунт»;
- універсальним `root access`;
- доказом глибини кореневої системи;
- доказом наявності або відсутності плужної підошви;
- одним станом `LIGHT / MEDIUM / HEAVY`;
- прямою рекомендацією культури, гібрида, густоти чи обробітку.

Він є:

> **контейнером керованих фізичних фактів, похідних характеристик і окремих структурних facets, які описують гранулометричний субстрат поля та лише ті механічні обмеження, що підтверджені або чесно позначені як proxy у конкретних досліджених шарах.**

Ключова межа:

```text
TEXTURE
≠ BULK DENSITY
≠ TOTAL POROSITY
≠ AIR-FILLED POROSITY
≠ PENETRATION RESISTANCE
≠ ROOTING DEPTH
≠ FUNCTIONAL ROOT ACCESS
```

Ці величини можуть бути пов’язані, але не є взаємозамінними.

У persistent Field Factor зберігаються факти, facets, невизначеність і provenance.  
Сила їхнього впливу виникає тільки в Layer 2:

```text
CORE_A facets
× crop / candidate
× decision task
× weather / soil-moisture context
× phenological or operational window
→ contextual mechanism force
```

---

# 1. ПИТАННЯ СИГНАЛУ

## 1.1 Канонічне машинне питання

> **Який гранулометричний і фізичний субстрат має це поле, та які механічні обмеження підтверджені, підозрюються або залишаються невідомими в конкретно досліджених шарах і просторових ділянках?**

## 1.2 Людською мовою

Сигнал повинен допомогти відповісти:

- який склад ґрунту за піском, пилом і глиною;
- наскільки щільним є кожний реально виміряний шар;
- чи є виміряний шар, де щільність або опір пенетрації можуть обмежувати ріст коренів;
- чи спостерігали кірку, запливання, ущільнений прошарок, деформацію або різке припинення коренів;
- чи є тільки непрямі ознаки ризику;
- чого саме ми не знаємо.

## 1.3 Питання, на які сигнал не відповідає

Сигнал не відповідає напряму:

- наскільки культура буде посухостійкою;
- скільки води доступно метровому профілю;
- яку густоту сіяти;
- чи потрібне глибоке розущільнення;
- який гібрид обрати;
- чи «добре розвинений корінь»;
- чи поле придатне для культури взагалі.

Ці відповіді народжуються пізніше через іменовані contextual mechanisms.

---

# 2. ПРИНАЛЕЖНІСТЬ І МЕЖА

## 2.1 Чому це `FIELD_CORE`

До `CORE_A` належать повільні або стійкі властивості самого поля:

- гранулометричний склад;
- профіль щільності;
- механічний опір по шарах;
- стійкі щільні прошарки;
- кам’янистість;
- стійка схильність до кірки або запливання, якщо вона підтверджена;
- фактичний структурний стан у дослідженому профілі.

## 2.2 Що живе не тут

### У `CORE_B_WATER_BEHAVIOUR`

- water-buffering consequences;
- infiltration proxy;
- moisture retention;
- rain-gap response;
- satellite wetness response.

### У `MEM_E_MANAGEMENT_RESPONSE` або Field History

- факт мокрих жнив;
- факт дискування на одній глибині;
- факт глибокого розущільнення;
- факт проходу важкої техніки;
- історія операцій.

Ці факти можуть породити proxy-ризик для `CORE_A`, але не є виміряним фізичним станом.

### У Layer 2

- напруга густоти;
- напруга establishment;
- вимога до властивостей кандидата;
- потреба переглянути обробіток;
- сила впливу в конкретній культурі та фазі.

## 2.3 Просторова межа

Кожна величина несе свій spatial scope:

```text
POINT
TRANSECT
MANAGEMENT_ZONE
COMPOSITE_SAMPLE_AREA
WHOLE_FIELD_DECLARATION
UNKNOWN_SCOPE
```

Один укол пенетрометра або одна яма не перетворюються автоматично на істину всього поля.

## 2.4 Глибинна межа

Кожний фізичний запис обов’язково несе:

```text
depth_from_cm
depth_to_cm
```

Висновок діє лише для цього шару.

Правило:

> `0–30 cm` ніколи не екстраполюється до `0–100 cm` як факт.

---

# 3. ВИМІРИ Й АТОМИ

`CORE_A_TEXTURE` є facet bundle. Він не згортає все в один state.

| Facet / atom | Значення | Обов’язкові метадані | Origin | Чого не доводить |
|---|---|---|---|---|
| `PARTICLE_SIZE_DISTRIBUTION` | sand, silt, clay, % | метод, глибина, дата, sample ID, spatial scope | MEASURED / DECLARED / MODELLED | ущільнення, структуру, root access |
| `TEXTURE_CLASS_SOURCE_NATIVE` | клас, як його дав source | scale/classification ID | MEASURED / DECLARED | що class правильно переведений у USDA |
| `TEXTURE_CLASS_USDA` | один із 12 класів USDA | classifier version, inputs | DERIVED | фізичний стан профілю |
| `BULK_DENSITY_LAYER` | г/см³ | core method, dry mass, core volume, depth, coarse-fragment correction, date | MEASURED | pan, air-filled porosity, unrestricted roots |
| `PARTICLE_DENSITY` | г/см³ | method / assumption | MEASURED / REFERENCE / MODELLED | що 2.65 легальна для органічного субстрату |
| `TOTAL_POROSITY` | частка або % | BD, particle density, formula version | DERIVED | air-filled porosity, continuity of pores, infiltration |
| `PENETRATION_RESISTANCE_PROFILE` | MPa by depth | instrument/cone, moisture condition, points/transects, date | MEASURED | абсолютний root pressure без поправок |
| `SOIL_MOISTURE_AT_PENETRATION` | water content / matric state / qualitative class | method, depth, date | MEASURED / DECLARED | загальну сезонну вологість |
| `STRUCTURE_OBSERVATION` | aggregate/structure description | protocol, photo, GPS, depth | SCOUT / DECLARED | повний профіль поля |
| `CRUSTING_OBSERVATION` | crust absent/present/severity | date, crop, event, coverage, photo | SCOUT | постійну властивість після одного випадку |
| `ROOT_PROFILE_OBSERVATION` | depth, branching, flattening, biopores, termination | crop, phase, pit/transect, photo/GPS | SCOUT / MEASURED | універсальний «добрий корінь» |
| `DENSE_LAYER_OBSERVATION` | layer from–to, morphology | pit/probe method, photo/GPS | SCOUT / MEASURED | силу впливу без decision context |
| `COARSE_FRAGMENTS` | volume %, class, depth | method, spatial scope | MEASURED / DECLARED | операбельність усієї техніки |
| `PHYSICAL_SOURCE_STATUS` | authority / conflict / assignment | source IDs, assignment rule | DERIVED | сам фізичний state |

## 3.1 Мінімальний вхід v1

Мінімум, щоб сигнал був не порожнім:

```text
texture composition or governed texture class
+
source/assignment provenance
+
depth/spatial scope
```

Цього достатньо лише для опису субстрату.

Цього **недостатньо** для state про механічне обмеження.

## 3.2 Мінімум для прямого structural state

Потрібен хоча б один прямий носій:

- layer-specific bulk density; або
- moisture-qualified penetrometer profile; або
- documented pit/root/dense-layer observation.

---

# 4. ДРАБИНА ДАНИХ

## 4.1 Premium

- field-identified source;
- доведений sample→field assignment;
- layer-specific particle-size and bulk-density observations;
- replicated sampling design;
- penetrometer transects із зафіксованою вологістю;
- soil pit/root profile with GPS and photos;
- current or still-applicable epoch;
- spatial coverage stated.

Premium не означає «істина назавжди». Воно означає найсильніший доступний доказ для конкретного atom.

## 4.2 Standard

- field-labelled composite texture 0–30 cm;
- one governed bulk-density measurement with depth;
- professionally declared texture class with source;
- limited but interpretable penetrometer transect;
- direct scout observation with documented location.

## 4.3 Fallback / Proxy

- declared texture without full fractions;
- repeated wet-traffic events;
- repeated same-depth tillage;
- recurring crusting records;
- repeated establishment failures with compatible physical pattern;
- stable yield/NDVI spatial pattern;
- RTK elevation or machine-traffic pattern;
- expert-declared compaction suspicion.

Fallback may create:

```text
COMPACTION_RISK_PROXY
CRUSTING_RISK_PROXY
STRUCTURAL_LIMITATION_SUSPECTED
```

Fallback cannot create:

```text
ROOT_RESTRICTION_CONFIRMED
ROOT_ACCESS_OPEN
```

## 4.4 External

- soil maps;
- regional pedon description;
- literature/reference class;
- analogue soil;
- remote-sensing prior without field calibration.

External alone не створює load-bearing field state.

## 4.5 HOLD / UNKNOWN

Якщо немає ані прямого, ані достатнього proxy evidence:

```text
STRUCTURAL_CONDITION_UNKNOWN
```

Не:

```text
NORMAL
NO_COMPACTION
ROOT_ACCESS_GOOD
```

---

# 5. ПОХІДНІ РОЗРАХУНКИ

## 5.1 Перевірка particle-size fractions

Вхід:

```text
sand_pct
silt_pct
clay_pct
```

Перевірка:

```text
sum = sand + silt + clay
```

Запропонований v1 допуск:

```text
98% ≤ sum ≤ 102%
```

Статус:

```text
PROVISIONAL_LOCAL@coreA_fraction_closure_v1
```

Якщо сума поза допуском:

```text
PARTICLE_SIZE_CONFLICT
```

Клас USDA не виводиться до резолюції.

Якщо рівно один компонент відсутній, а два інші валідні:

```text
missing = 100 − known_1 − known_2
```

але origin відновленої величини:

```text
DERIVED
```

## 5.2 USDA texture class

Потрібен повний, детермінований USDA texture-triangle classifier.

Заборонено використовувати лише:

```text
clay ≥ 40% → HEAVY
sand ≥ 60% → LIGHT
else MEDIUM
```

Source-native class зберігається окремо.

Якщо source-native class і computed USDA class не збігаються:

```text
TEXTURE_CLASS_CONFLICT
```

Жодного мовчазного вибору.

## 5.3 Bulk density screen

Bulk density оцінюється:

```text
by exact USDA texture class
× exact measured layer
× governed method
```

Не існує одного глобального порога `1.4 / 1.75` для всіх ґрунтів.

## 5.4 Total porosity

Формула:

```text
total_porosity = 1 − bulk_density / particle_density
```

`particle_density = 2.65 g/cm³` дозволено лише як mineral-soil reference assumption.

Якщо:

- підтверджений або можливий органічний/органо-мінеральний субстрат;
- OM поза governed domain;
- soil source conflict робить тип субстрату невідомим;
- результат фізично суперечливий;

то:

```text
TOTAL_POROSITY_NOT_ESTABLISHED
```

а не автоматичне значення.

Total porosity ніколи не називається:

```text
air-filled porosity
root access
infiltration
```

## 5.5 Penetrometer interpretation

Penetration resistance інтерпретується лише разом із:

- moisture state;
- depth;
- replication/spatial coverage;
- instrument method.

Вимір, зроблений у дуже сухому ґрунті без moisture context:

```text
PENETRATION_MEASUREMENT_NOT_COMPARABLE
```

Він може лишитися evidence, але не переходить напряму у strong field state.

## 5.6 Root profile

Спостережена глибина кореня не перетворюється на universal capacity.

Корисніші атоми:

- active root density by layer;
- abrupt termination;
- horizontal deflection;
- use of cracks/biopores;
- anoxic/reduced layer;
- compacted interface;
- crop and phase.

---

# 6. FACETS І STATES

## 6.1 Texture facet

```text
TEXTURE_MEASURED__<USDA_CLASS>
TEXTURE_DECLARED__<CLASS>
TEXTURE_MODELLED__<CLASS>
TEXTURE_CLASS_CONFLICT
TEXTURE_UNKNOWN
```

Texture class є descriptor. Він не має `CAPACITY / LIMITATION` сам по собі.

## 6.2 Bulk-density facet by layer

```text
BD_BELOW_IDEAL_REFERENCE__<LAYER>
BD_WITHIN_SCREENING_RANGE__<LAYER>
BD_MAY_AFFECT_ROOT_GROWTH__<LAYER>
BD_RESTRICTING_THRESHOLD_EXCEEDED__<LAYER>
BD_METHOD_OR_DOMAIN_REVIEW__<LAYER>
BD_SOURCE_CONFLICT__<LAYER>
BD_UNKNOWN__<LAYER>
```

`BD_BELOW_IDEAL_REFERENCE` не означає «краще». Незвично низька BD може вимагати source/domain review.

## 6.3 Penetration facet

```text
PENETRATION_NO_MAJOR_LIMITATION_DETECTED__<OBSERVED_PROFILE>
PENETRATION_ELEVATED__<LAYER>
PENETRATION_MAJOR_LIMITATION_INDICATED__<LAYER>
PENETRATION_EXTREME__<LAYER>
PENETRATION_MEASUREMENT_NOT_COMPARABLE
PENETRATION_UNKNOWN
```

## 6.4 Structure/crusting facet

```text
CRUSTING_RISK_PROXY
CRUSTING_OBSERVED_ONCE
CRUSTING_RECURRENT
CRUSTING_RECURRENT_WITH_ESTABLISHMENT_LOSS
CRUSTING_NOT_OBSERVED_WITH_COVERAGE
CRUSTING_UNKNOWN
```

## 6.5 Root observation facet

```text
ROOT_RESTRICTION_OBSERVED__<LAYER>
ROOT_DEFLECTION_OBSERVED__<LAYER>
ROOTS_USING_BIOPORES__<LAYER>
ROOT_PROFILE_NO_RESTRICTION_OBSERVED__<OBSERVED_SECTION>
ROOT_PROFILE_UNKNOWN
```

Останній state діє лише для дослідженого pit/transect і не масштабується мовчки на все поле.

## 6.6 Proxy facet

```text
COMPACTION_RISK_PROXY
TRAFFIC_PAN_RISK_PROXY
STRUCTURAL_LIMITATION_SUSPECTED
NO_PROXY_EVIDENCE
```

`NO_PROXY_EVIDENCE` не є `NO_COMPACTION`.

## 6.7 Coverage/readiness status

Окремо від causal facets:

```text
TEXTURE_ONLY
SURFACE_SCREEN_AVAILABLE
PHYSICAL_PROFILE_PARTIAL
PHYSICAL_PROFILE_ESTABLISHED
PHYSICAL_SOURCE_CONFLICT
PHYSICAL_CONDITION_UNRESOLVED
```

Layer 2 не використовує readiness status як силу.

---

# 7. МЕТОДИ Й ПАРАМЕТРИ

## 7.1 Texture-specific bulk-density anchors

Базовий reference для v1:

| USDA texture group | Ideal reference, g/cm³ | May affect root growth, g/cm³ | Restricts root growth above, g/cm³ |
|---|---:|---:|---:|
| Sands, loamy sands | <1.60 | 1.69 | >1.80 |
| Sandy loams, loams | <1.40 | 1.63 | >1.80 |
| Sandy clay loams, loams, clay loams | <1.40 | 1.60 | >1.75 |
| Silts, silt loams | <1.30 | 1.60 | >1.75 |
| Silt loams, silty clay loams | <1.40 | 1.55 | >1.65 |
| Sandy clays, silty clays, some clay loams 35–45% clay | <1.10 | 1.49 | >1.58 |
| Clays >45% clay | <1.10 | 1.39 | >1.47 |

Джерельний сенс: screening relationships, не універсальна біологічна істина.

Параметр:

```text
CORE_A_BD_BY_TEXTURE@v1
maturity = PROVISIONAL_REFERENCE
```

Він потребує:

- exact class mapping;
- local validation;
- layer and moisture context;
- source/assignment confidence.

## 7.2 Current ГОСПОДАРСТВО-ПІЛОТ formula repair

Поточна фактична формула:

```text
ideal ≤ 1.4
restriction > 1.75
```

для всіх texture classes — відхиляється.

Причина:

- не відповідає заявленому texture-specific method;
- пропускає restriction у глинистих класах;
- створює ілюзію однакової фізики різних текстур.

## 7.3 Proposed seven-band BD mapping

Це **contextual mechanism mapping**, не persistent state threshold.

Для texture class із anchors:

```text
I = ideal
A = may_affect
R = restrict
```

v1 mapping:

```text
BD ≤ I
→ MINIMAL

I < BD ≤ I + 0.5(A−I)
→ VERY_WEAK

I + 0.5(A−I) < BD < A
→ WEAK

A ≤ BD ≤ A + 1/3(R−A)
→ MODERATE

A + 1/3(R−A) < BD ≤ A + 2/3(R−A)
→ STRONG

A + 2/3(R−A) < BD ≤ R
→ VERY_STRONG

BD > R
→ EXTREME
```

Статус:

```text
PROVISIONAL_LOCAL@MECH_MECHANICAL_ROOT_RESTRICTION_BD_v1
```

Важливо:

- поділ проміжків на частини є AgroPlace mapping, а не опублікованими біологічними порогами;
- він підлягає sensitivity test і local calibration;
- low-confidence або conflicted BD не створює hard gate;
- force діє лише для виміряного шару.

## 7.4 Penetrometer anchors

Reference anchors:

```text
~0.8–2 MPa
→ діапазон, у якому в дослідах часто суттєво сповільнюється ріст кореня

≥2 MPa
→ поширений індикатор major mechanical limitation

≥3 MPa
→ extreme mechanical resistance reference
```

v1 не вигадує надточну універсальну криву нижче 2 MPa.

Початкове mapping:

```text
<0.8 MPa with valid moisture/context
→ MINIMAL

0.8–2.0 MPa
→ WEAK...STRONG depending on profile continuity, crop/root task and local calibration

2.0–3.0 MPa with valid moisture/context
→ VERY_STRONG

>3.0 MPa with valid moisture/context
→ EXTREME
```

У зоні 0.8–2.0 точна градація є field/farm calibration task.

## 7.5 Crusting mapping

```text
texture/OM/management proxy only
→ MINIMAL...MODERATE, never hard gate

observed crusting once in relevant establishment context
→ STRONG

recurrent crusting
→ VERY_STRONG

recurrent crusting + verified stand loss / replant event
→ EXTREME
```

## 7.6 Root observation mapping

Глибокий корінь сам по собі не створює positive capacity force.

Спостереження кореня працює як:

- confirmation;
- contradiction;
- falsifier;
- spatial/depth qualifier.

---

# 8. MATURITY

| Facet / method | Current maturity | Decision-use |
|---|---|---|
| Field-labelled texture fractions with governed assignment | `PARTIAL` until soil authority resolution | descriptor + contextual prior |
| USDA class derived from complete fractions | `PROVEN_METHOD / PARTIAL_INPUT` | descriptor |
| Current runtime `clay≥40 / sand≥60 / else medium` | `WRONG` as full texture classifier and root-access semantics | retire state; retain raw fractions |
| Current ГОСПОДАРСТВО-ПІЛОТ BD surface | `PROVISIONAL_LOCAL` + `SOIL_SOURCE_CONFLICT` | may influence with lowered confidence; no hard gate |
| Flat BD threshold 1.4/1.75 | `WRONG` | remove |
| Texture-specific BD table | `PROVISIONAL_REFERENCE` | contextual influence with limitations |
| Porosity using 2.65 | `PROVISIONAL / DOMAIN-LIMITED` | descriptor only |
| Penetrometer profile | `NOT_IMPLEMENTED` | UNKNOWN until data |
| Root profile observations | `NOT_IMPLEMENTED` | UNKNOWN until data |
| Crusting/structure governed observations | `NOT_IMPLEMENTED / PARTIAL_HISTORY` | proxy or observed facets |
| Global root access state | `FORBIDDEN CONSTRUCT` | never emitted |

---

# 9. НЕВИЗНАЧЕНІСТЬ

Кожний facet зберігає окремі uncertainty dimensions.

## 9.1 Value uncertainty

- laboratory repeatability;
- core-volume and dry-mass error;
- particle-size method;
- penetrometer instrument;
- moisture effect.

## 9.2 Assignment uncertainty

- чи sample справді належить цьому полю;
- чи assignment зроблено по field ID, GPS або порядку рядків;
- чи джерела конфліктують.

## 9.3 Spatial uncertainty

- кількість точок;
- representativeness;
- management zones;
- частка площі, яку описує observation.

## 9.4 Depth uncertainty

- тільки 0–30 cm;
- відсутній deeper profile;
- незнана товщина щільного шару.

## 9.5 Domain uncertainty

- mineral vs organic substrate;
- validity of particle density 2.65;
- applicability of reference thresholds.

## 9.6 Temporal uncertainty

- коли вимір зроблено;
- чи змінилися структура або management;
- moisture state at measurement.

Жодна з цих осей не усереднюється в один confidence score.

---

# 10. SHARED LINEAGE

## 10.1 Parent lineage

Зберігається чинна сім’я:

```text
FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING
```

Її сенс:

> texture, BD, porosity, CEC/OM-related proxies та water-buffering derivatives можуть описувати один фізичний субстрат різними носіями.

## 10.2 Усередині CORE_A

Facets:

- texture;
- BD;
- porosity;
- penetration;
- root observation;

не голосують як п’ять незалежних причин.

Вони є носіями одного або кількох іменованих mechanical mechanisms.

## 10.3 Cross-signal protection

Коли один і той самий input живить:

- `CORE_A_TEXTURE`;
- `CORE_B_WATER_BEHAVIOUR`;
- `CORE_C_ORGANIC_MATTER`;

consumer отримує:

```text
shared_lineage_instance_id
input_snapshot_hash
derivation_refs
```

і не має права сумувати носії.

## 10.4 `SOLE` не означає доведену незалежність

`SOLE` означає лише:

> спільну lineage ще не оголошено.

---

# 11. CONTEXTUAL MECHANISMS

`CORE_A` не радить дій напряму. Він постачає facets у Layer 2.

## 11.1 `MECH_MECHANICAL_ROOT_RESTRICTION`

Inputs:

- texture class;
- BD by layer;
- penetration profile;
- root observation;
- moisture context;
- spatial coverage.

Potential tasks:

- crop fit;
- hybrid/root trait relevance;
- target stand;
- tillage;
- monitoring.

Falsifiers/modifiers:

- roots consistently cross layer through sufficient active channels;
- comparable repeated measurement does not reproduce limitation;
- verified structural repair and post-measurement.

## 11.2 `MECH_SEEDBED_CRUSTING_ESTABLISHMENT`

Inputs:

- crusting observation/history;
- texture/structure proxy;
- OM facet;
- rainfall/event context;
- seed size and sowing depth from Crop/Candidate context.

Potential tasks:

- establishment;
- sowing depth/window;
- seedbed management;
- monitoring.

## 11.3 `MECH_TRAFFIC_PAN_DENSITY_TENSION`

Inputs:

- dense layer / penetration;
- same-depth tillage history;
- wet traffic history;
- depth continuity.

Potential tasks:

- tillage configuration;
- target stand risk;
- rooting-sensitive crop/candidate relevance.

## 11.4 `MECH_COARSE_FRAGMENT_PLACEMENT_TENSION`

Inputs:

- coarse fragments / stoniness;
- seeding depth precision requirements;
- equipment/operation context.

Operability itself remains in `CORE_E`; this mechanism only carries physical placement tension.

## 11.5 Root depth as context

Root depth is not a standalone universal mechanism.

It becomes relevant only when combined with:

- active root density;
- aeration;
- moisture context;
- layer restriction;
- crop physiology;
- critical window.

---

# 12. СІМ РІВНІВ СИЛИ

## 12.1 Загальне правило

Persistent state does not contain contextual force.

Layer 2 uses:

```text
facet state
× mechanism mapping
× task priority
× crop/candidate response
× window
→ force band
```

## 12.2 Mechanical restriction force

Primary carriers:

1. governed BD layer;
2. moisture-qualified penetration profile;
3. direct root/dense-layer observation.

Якщо carriers disagree:

```text
CONFLICT
```

не середнє.

### Force use

- `MINIMAL` означає лише мінімальну напругу цього mechanism у дослідженому шарі;
- `EXTREME` не є автоматичним `BLOCK`;
- для hard gate потрібен окремий decision-class gate contract;
- conflicted/proxy evidence не створює hard gate.

## 12.3 Proxy force ceiling

За замовчуванням:

```text
proxy only
→ maximum MODERATE
```

Підняти вище можна лише через named syndrome з direct/observed evidence.

## 12.4 Context can change force

Той самий facet може дати різну force:

```text
same compacted layer
× shallow-rooted/establishment task
→ one force

same compacted layer
× crop/candidate with different root architecture
→ another force

same layer outside active root zone
→ INACTIVE or lower force
```

## 12.5 No cross-task compensation

Mechanical restriction force does not cancel:

- disease force;
- thermal force;
- carryover force;
- harvest force.

Вони вирішують різні задачі.

---

# 13. CONSUMERS

## 13.1 Direct machine consumer

Єдиний прямий decision consumer:

```text
Contextual Influence Calculus / Router
```

## 13.2 Decision classes

Facets можуть бути релевантними для:

- `CROP_SELECTION`;
- `HYBRID_SELECTION`;
- `SOWING_WINDOW`;
- `TARGET_STAND`;
- `SEEDING_RATE` only after establishment evidence;
- `TILLAGE`;
- `NUTRITION_PLACEMENT`;
- `MONITORING / SCOUTING`.

## 13.3 Заборонений прямий вихід

`CORE_A` не видає:

- «сійте FLEX»;
- «знизьте густоту на 15%»;
- «розущільніть на 35 см»;
- «внесіть продукт X».

Він видає:

- governed facets;
- contextual mechanism eligibility;
- evidence gaps;
- levers that may be tested by downstream engines.

---

# 14. LOCAL CALIBRATION

## 14.1 Що може калібруватися

- BD→force mapping by local texture/context;
- penetration→force mapping;
- crusting proxy;
- relation between physical facets and establishment;
- field-specific recurring layer;
- candidate response to physical tension.

## 14.2 Evidence contracts

Приклади достатнього evidence:

- repeated penetrometer/BD profiles;
- strip or controlled tillage comparison;
- repeated establishment observations;
- root-pit observations across seasons;
- stable zone-level response;
- verified operation → post-measurement change.

## 14.3 Calibration lifecycle

```text
OBSERVATION BUNDLE
→ CALIBRATION_PROPOSAL
→ old/new comparison
→ backtest
→ Owner review
→ LOCAL_MAPPING@new_version
```

## 14.4 Per-field calibration

Дозволена при достатньому evidence.

Інакше mapping успадковується:

```text
REFERENCE
→ REGION
→ FARM
→ FIELD
```

## 14.5 Operation does not rewrite CORE automatically

Наприклад:

```text
deep loosening performed
```

спочатку є history fact.

`CORE_A` змінюється лише після:

- нового виміру;
- governed physical observation;
- або approved proxy rule with explicit maturity/confidence.

---

# 15. RECALCULATION TRIGGERS

Створюють новий `CANDIDATE`, а не тихо переписують `CURRENT`:

- new or corrected texture data;
- source/assignment reconciliation;
- new bulk-density layer;
- new penetrometer profile;
- new root/structure/crusting observation;
- field split/merge;
- parameter-registry version;
- mechanism-mapping version;
- local calibration version;
- resolved source conflict;
- material change of spatial scope.

Не тригерять persistent CORE_A напряму:

- current weather;
- one forecast;
- planned tillage;
- unperformed operation;
- candidate hybrid change.

Вони можуть перерахувати Layer 2, але не persistent Field Factor.

---

# 16. DATA GAPS

| Gap | Чому важливо | Acquisition route | Data Owner | Priority |
|---|---|---|---|---|
| Soil source authority / field assignment | визначає legitimacy усіх ГОСПОДАРСТВО-ПІЛОТ physical records | documentary forensic reconciliation | Soil Data Owner + Method Owner | CRITICAL |
| PSD actual method and depth | потрібні для USDA class і BD threshold | original protocols | Soil Data Owner | HIGH |
| Bulk density by layer | current 0–30 average не бачить pan | ring cores 0–10/10–20/20–30 and deeper targeted layers | Soil/Field Data Owner | HIGH |
| Penetrometer transects | direct mechanical profile | repeated transects with moisture recording | Field Agronomist | HIGH |
| Root profile / pit | confirms or falsifies mechanical mechanism | GPS/photo pit observations | Agronomist/Consultant | MEDIUM |
| Soil moisture at penetration | makes MPa comparable | gravimetric/volumetric or governed class | Field Data Owner | HIGH |
| Crusting coverage | absence/recurrence semantics | scouting protocol | Agronomy/Scouting Owner | MEDIUM |
| Structure/aggregate observation | separates texture from structure | governed visual protocol | Agronomist | MEDIUM |
| Coarse fragments | placement/operability context | field survey / soil description | Spatial/Soil Owner | MEDIUM |
| Within-field heterogeneity | one composite may hide zones | yield/NDVI/EC/soil-zone review | Spatial Data Owner | MEDIUM |
| RTK/machine evidence | precise relief/traffic pattern proxy | machine data ingest | Operations/Spatial Owner | MEDIUM |

## 16.1 ГОСПОДАРСТВО-ПІЛОТ current gap

На всіх 21 полях відсутні:

- governed rooting depth;
- compaction-layer depth;
- penetrometer evidence.

Тому final v1 не має права видати глобальний state:

```text
NO_ROOT_RESTRICTION
ROOT_ACCESS_OPEN
```

---

# 17. GOLDEN CASES І ACCEPTANCE TESTS

## GC-A01 · Texture only

Input:

- governed texture;
- no BD;
- no penetrometer;
- no root observation.

Expected:

```text
TEXTURE_MEASURED__<CLASS>
BD_UNKNOWN
PENETRATION_UNKNOWN
ROOT_PROFILE_UNKNOWN
coverage = TEXTURE_ONLY
```

No root-access claim.

## GC-A02 · Current ГОСПОДАРСТВО-ПІЛОТ migration

For 21 current fields:

- preserve raw texture and BD evidence;
- show soil-source conflict;
- no confirmed global mechanical restriction;
- no hard gate;
- no `CAPACITY` from medium texture.

Expected old→new semantic delta is explicit.

## GC-A03 · Texture-specific no-flip control

Valid current ГОСПОДАРСТВО-ПІЛОТ BD range:

```text
0.47–1.38 g/cm³
```

Changing flat 1.4/1.75 to texture-specific tables must not manufacture a restriction on real rows solely to make the new model look more active.

Low-BD rows retain source/domain review.

## GC-A04 · Clay loam at 1.60

Input:

```text
USDA clay loam
BD = 1.60
valid layer/method
```

Expected:

```text
BD_MAY_AFFECT_ROOT_GROWTH
```

not confirmed restriction.

This catches the old flat-rule weakness.

## GC-A05 · Clay >45% at 1.50

Expected:

```text
BD_RESTRICTING_THRESHOLD_EXCEEDED
```

because clayey threshold is lower than sandy threshold.

## GC-A06 · Sandy soil at 1.60

Expected:

- not treated as equal to clay at 1.60;
- texture-specific state;
- no global root-access claim.

## GC-A07 · Missing depth

BD without depth:

```text
BD_METHOD_OR_DOMAIN_REVIEW
```

not profile state.

## GC-A08 · Dry penetrometer

Input:

```text
2.2 MPa
moisture unknown / very dry
```

Expected:

```text
PENETRATION_MEASUREMENT_NOT_COMPARABLE
```

No VERY_STRONG force.

## GC-A09 · Comparable 2.2 MPa layer

Input:

- repeated profile;
- controlled moisture context;
- 2.2 MPa contiguous layer;
- valid spatial coverage.

Expected:

```text
PENETRATION_MAJOR_LIMITATION_INDICATED
contextual force = VERY_STRONG
confidence according to evidence
```

## GC-A10 · Organic-domain conflict

Input:

```text
BD = 0.53
OM = 22.8%
mineral particle density assumed
soil source conflict open
```

Expected:

```text
TOTAL_POROSITY_NOT_ESTABLISHED
BD_METHOD_OR_DOMAIN_REVIEW
```

Not «excellent porosity».

## GC-A11 · Roots through biopores

Input:

- high penetration resistance;
- documented active roots through biopores.

Expected:

- both evidence carriers preserved;
- named conflict/modifier;
- no silent cancellation;
- one shared mechanical lineage voice.

## GC-A12 · Crusting proxy vs observed

Case A: texture/OM proxy only  
→ force ceiling MODERATE.

Case B: recurrent observed crusting + verified stand loss  
→ VERY_STRONG or EXTREME in establishment task.

## GC-A13 · Shared lineage

Same texture/BD inputs feed `CORE_A` and `CORE_B`.

Expected:

```text
one lineage instance
no additive contribution
```

## GC-A14 · Source-native vs USDA class conflict

Expected:

```text
TEXTURE_CLASS_CONFLICT
```

No silent preference.

## GC-A15 · Split field

Child fields do not receive whole-field physical truth without spatial lineage review.

## GC-A16 · Stable signal identity

`signal_id` remains based on:

```text
field_id + CORE_A_TEXTURE
```

Changing state, method version or human label does not change signal identity.

Facet IDs are stable and do not contain state values.

## GC-A17 · Parameter bump

Changing BD mapping version:

- creates new CANDIDATE;
- preserves old SNAPSHOT;
- shows state/force delta;
- no silent rewrite.

## GC-A18 · Anti-score

No payload field can be summed across facets as a Field Factor contribution.

---

# 18. IMPLEMENTATION DELTA VS LIVE RUNTIME

## 18.1 What live runtime currently does

Current implementation:

- input contains sand/silt/clay and source USDA class;
- uses `clay ≥ 40%`, `sand ≥ 60%`, else medium;
- emits one state:
  - `TEXTURE_HEAVY`;
  - `TEXTURE_LIGHT`;
  - `TEXTURE_MEDIUM`;
- calls heavy a limitation, medium a capacity;
- claims causal chain from texture to root access;
- does not carry bulk density;
- does not carry penetrometer/root/structure facets;
- has stable signal identity and shared-lineage machinery.

## 18.2 Keep

Keep:

- stable `signal_key`;
- stable `signal_id = field + key`;
- lineage instance machinery;
- value vs assignment provenance split;
- native measurements;
- uncertainty/unresolved questions;
- deterministic replay;
- current Field-first identity.

## 18.3 Replace

Replace:

```text
clay/sand three-way classifier
```

with governed USDA classifier.

Replace:

```text
TEXTURE_HEAVY = LIMITATION
TEXTURE_MEDIUM = CAPACITY
TEXTURE_LIGHT = SENSITIVITY
```

with neutral texture descriptors.

Replace causal wording:

```text
texture → root access
```

with:

```text
texture → physical substrate prior
direct mechanical evidence → observed-layer restriction
Layer 2 → contextual consequence
```

## 18.4 Add input contract

Proposed:

```yaml
physical_evidence:
  texture_records: []
  bulk_density_records: []
  particle_density_records: []
  penetrometer_records: []
  moisture_context_records: []
  structure_observations: []
  crusting_observations: []
  root_profile_observations: []
  dense_layer_observations: []
  coarse_fragment_records: []
  source_status:
```

## 18.5 Add facet contract

Proposed:

```yaml
field_factor_signal:
  signal_key: CORE_A_TEXTURE
  coverage_status:
  facets:
    - facet_key:
      facet_state:
      measurements:
      spatial_scope:
      depth_scope:
      maturity:
      confidence:
      origin:
      uncertainty:
      shared_lineage:
      method_version:
      unresolved:
```

## 18.6 Registry additions

Need:

- `CORE_A_TEXTURE_CLASSIFIER@v1`;
- `CORE_A_BD_BY_TEXTURE@v1`;
- `CORE_A_BD_FORCE_MAPPING@v1`;
- `CORE_A_PENETRATION_MAPPING@v1`;
- `CORE_A_CRUSTING_MAPPING@v1`;
- facet vocabulary;
- data ladder;
- calibration contract.

## 18.7 Tests

Add:

- all GC-A01–A18;
- per-facet census;
- positive and negative threshold controls;
- source-conflict control;
- no-root-access wording guard;
- no-score structural guard;
- current ГОСПОДАРСТВО-ПІЛОТ old-vs-new delta receipt.

## 18.8 Expected ГОСПОДАРСТВО-ПІЛОТ v0.2 result before soil reconciliation

Expected honest output:

```text
21 / 21:
  texture descriptor present
  soil-source conflict visible

21 / 21:
  global root access = NOT ESTABLISHED
  deep profile = UNKNOWN
  penetrometer facet = UNKNOWN

0 / 21:
  confirmed whole-field root restriction from current evidence

6 / 21:
  unusually low BD / source-domain review remains visible
```

This is not a weak result. It is a correct boundary between what is known and what is not.

---

# APPENDIX A · PROPOSED MACHINE SHAPE

```yaml
signal_id: ffs_<field_id>_CORE_A_TEXTURE
signal_key: CORE_A_TEXTURE
field_id: <field_id>
macroatom: FIELD_CORE
dimension: CORE_A
dimension_label: "Фізичний субстрат і структурні обмеження"

coverage_status: TEXTURE_ONLY | SURFACE_SCREEN_AVAILABLE | PHYSICAL_PROFILE_PARTIAL |
                 PHYSICAL_PROFILE_ESTABLISHED | PHYSICAL_SOURCE_CONFLICT |
                 PHYSICAL_CONDITION_UNRESOLVED

facets:
  - facet_key: TEXTURE_CLASS
    state_code:
    measurements: []
    method_version:
    maturity:
    confidence:
    origin:
    assignment_origin:
    depth_scope:
    spatial_scope:
    uncertainty:
    evidence_refs: []
    unresolved: []

  - facet_key: BULK_DENSITY_PROFILE
    ...

shared_lineage_id: FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING
shared_lineage_instance_id: <field_id>::FFL_SOIL_SUBSTRATE_RESOURCE_BUFFERING

consumer: CONTEXTUAL_INFLUENCE_CALCULUS
method_version: core_a_texture/v1.0.0
```

---

# APPENDIX B · FORBIDDEN PATTERNS

```text
TEXTURE_MEDIUM → ROOT_ACCESS_GOOD
TEXTURE_HEAVY → CROP_BLOCK
LOW_BD → EXCELLENT_SOIL
POROSITY = AIR_FILLED_POROSITY
0–30 cm → 0–100 cm extrapolated fact
PENETROMETER WITHOUT MOISTURE → CONFIRMED PAN
TILLAGE HISTORY → MEASURED COMPACTION
SEVERAL FACETS → SUMMED CORE_A SCORE
CORE_A → DIRECT PRODUCT / HYBRID RECOMMENDATION
CURRENT WEATHER → PERSISTENT CORE_A UPDATE
```

---

# APPENDIX C · SOURCE BASIS

## Internal project sources

- `FIELD_FACTOR_V1_FINAL_RESOLUTION_SWEEP_2026-08-25.md`
- `AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_MODEL_ASSISTED_CALCULATION_V0_1_2026-08-24.md`
- `AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx`
- `AGROPLACE_FIELD_FACTOR_RUNTIME_AUDIT_BLOCK8_1_2026-08-24.md`
- `FIELD_~1.MD` — independent deep Claude audit
- `FIELD_FACTOR_THREE_MODELS_REVIEW_2026-08-24.md`
- live Git:
  - `lib/engine/fieldFactor.ts`
  - `lib/engine/fieldFactor.smoke.ts`

## External method sources

1. Jones, C.A. 1983. *Effect of Soil Texture on Critical Bulk Densities for Root Growth*.  
   Soil Science Society of America Journal 47: 1208–1211.  
   DOI: `10.2136/sssaj1983.03615995004700060029x`

2. USDA Natural Resources Conservation Service. 2001. *Soil Quality Test Kit Guide*.  
   Bulk-density interpretation by soil texture; screening context.

3. USDA Natural Resources Conservation Service. 2008. *Soil Quality Indicators: Bulk Density*.  
   General texture-specific ideal/restricting bulk-density anchors; cylindrical-core method.

4. Bengough, A.G., McKenzie, B.M., Hallett, P.D., Valentine, T.A. 2011.  
   *Root elongation, water stress, and mechanical impedance: a review of limiting stresses and beneficial root tip traits.*  
   Journal of Experimental Botany 62: 59–68.  
   DOI: `10.1093/jxb/erq350`

---

# FINAL ACCEPTANCE GATE

`CORE_A_TEXTURE` може бути прийнятий у final v1 registry, якщо Owner погоджує п’ять головних рішень цього документа:

1. stable key лишається, але стає multi-facet container;
2. texture є neutral descriptor, не capacity/limitation;
3. mechanical restriction вимагає layer-specific direct evidence або чесного proxy;
4. texture-specific BD anchors і 7-band contextual mapping входять як versioned provisional method;
5. current ГОСПОДАРСТВО-ПІЛОТ не отримує вигаданого global root-access verdict.

Після ACCEPT наступний сигнал:

```text
SIGNAL 02 · CORE_B_WATER_BEHAVIOUR
```
