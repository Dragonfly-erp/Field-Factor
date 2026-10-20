<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 313c5a7d97b4db6a5d1b2c14cac7ea5b55fcd6c8faab062e6663e250b261479d. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# FIELD FACTOR v1 — FINAL RESOLUTION SWEEP
## Закриті рішення · залишкові роботи · готовність до складання signal-by-signal

**Дата:** 2026-08-25  
**Статус:** `OWNER RESOLUTION COMPLETE · NO OPEN ARCHITECTURAL OWNER QUESTIONS`  
**Мета:** завершити, перевірити й реалізувати Field Factor v1, повернути його в основний продукт і продовжити Screen 03.  
**Не є:** фінальним Signal Registry, implementation contract або дозволом на код. Це контрольна резолюція перед складанням v1 сигнал за сигналом.

---

# 0. ПІДСУМКОВИЙ ВЕРДИКТ

Після зіставлення:

- чинної моделі й live runtime;
- трьох документів першого розрахунку й аудиту ГОСПОДАРСТВО-ПІЛОТ;
- критики й моделі Gemini;
- пакета Claude AI `DOC0–DOC8`;
- першої та другої рецензій Claude;
- Cross-Context Architecture Vision;
- усіх Owner-коментарів;
- 71 явно закритого Owner-рішення,

**архітектурних Owner-розвилок перед складанням Field Factor v1 більше не залишилося.**

Залишилися три типи роботи:

1. **METHOD DESIGN** — точні формули, діапазони, mapping tables і evidence contracts, які треба визначити всередині кожного сигналу;
2. **EVIDENCE / RESEARCH** — перевірити джерела, методи, identities, статистику та придатність proxy;
3. **ENGINEERING** — реалізувати final registry, lifecycle, runtime joins, census і Golden Cases.

Ці три категорії не є причиною знову повертатися до загальної філософії. Вони закриваються під час і після signal-by-signal складання.

---

# 1. ДЖЕРЕЛО РІШЕНЬ І ПРАВИЛО РЕЗОЛЮЦІЇ

## 1.1 Пріоритет

1. Явна пізніша позиція Owner має пріоритет над попередньою інтерпретацією ChatGPT, Gemini, Claude або документа.
2. Якщо Owner не коментував позицію ChatGPT під час фінального review, вона вважається погодженою.
3. Якщо Owner уточнив або змінив позицію, приймається Owner-версія.
4. Прийняте рішення може бути переглянуте лише через новий конкретний доказ агрономічної, математичної, причинної або продуктової хиби.

## 1.2 Важливі резолюції попередніх суперечностей

- Раніше структура `5 CORE + 5 MEMORY` розглядалася як можливо розширювана. Фінальне рішення Owner: **для v1 структура 5+5 жорстка**.
- Раніше пропонувалося не показувати relative ranking, якщо поля статистично не розділяються. Фінальне рішення: **rank/group показується завжди, uncertainty/separation — окремо**.
- Раніше conflict різних механізмів міг завершуватися `INCOMPARABLE`. Фінальне рішення: **якщо порівняння легітимне, engine повинен пройти hierarchy і видати preferred candidate**.
- Це не скасовує `HOLD`: якщо є hard gate або critical unknown, без якого порівняння нелегітимне, переможець не вигадується.
- Раніше ET0/P−ET0 розглядалися як кандидати weather logic. Фінальна Owner-позиція: **ET0 не використовується у Field Factor v1**.
- Раніше numeric contextual comparator розглядався як можливий headline. Фінальне рішення: **внутрішня числова калькуляція дозволена; headline 0–100 у v1 не показується**.

---

# 2. ФІНАЛЬНА АРХІТЕКТУРА v1

## 2.1 Верхня структура

```text
FIELD FACTOR v1
= FIELD_CORE
+ FIELD_MEMORY
```

Жорстко:

```text
5 CORE + 5 MEMORY
```

Для v1 це незмінна верхня структура.

## 2.2 Persistent Field Factor і contextual Layer 2

```text
FIELD FACTOR
= persistent truth, derived state and memory of the field

CONTEXTUAL INFLUENCE CALCULUS / ROUTER
= ephemeral calculation at the intersection of:
  Field Factor × Weather × Candidate × Decision × Window
```

Field Factor не зберігає:

- силу для конкретного гібрида;
- силу для поточного погодного сценарію;
- силу для конкретної фази;
- contextual comparator result.

Contextual result ніколи не записується назад у persistent Field Factor як його властивість.

## 2.3 Стабільний top-level registry

Для v1 фіксуються 15 current runtime keys плюс `CORE_E_OPERABILITY`.

### CORE

1. `CORE_A_TEXTURE`
2. `CORE_B_WATER_BEHAVIOUR`
3. `CORE_C_PH`
4. `CORE_C_BASE_SATURATION`
5. `CORE_C_ORGANIC_MATTER`
6. `CORE_C_NUTRIENT_SUPPLY`
7. `CORE_C_SOIL_ANALYSIS`
8. `CORE_D_RELIEF`
9. `CORE_E_OPERABILITY`

### MEMORY

10. `MEM_A_ROTATION_PATTERN`
11. `MEM_B_DISEASE`
12. `MEM_B_PEST`
13. `MEM_B_WEED`
14. `MEM_C_HERBICIDE_MOA_LEGACY`
15. `MEM_D_YIELD_PERFORMANCE`
16. `MEM_E_MANAGEMENT_RESPONSE`

Top-level key є **контейнером причинного домену**, а не одним state чи числом.

Всередині дозволено:

- native measurements;
- facets;
- substates;
- derived indicators;
- source conflicts;
- uncertainty;
- maturity;
- multiple parallel states.

Нові top-level keys у v1 не створюються.

---

# 3. МАТЕМАТИКА СИЛ

## 3.1 Сім рівнів сили

```text
MINIMAL
VERY_WEAK
WEAK
MODERATE
STRONG
VERY_STRONG
EXTREME
```

Окремо, не як рівні сили:

```text
BLOCK
UNKNOWN
INACTIVE
```

`BLOCK` — decision role / hard gate, а не «сила 8».

## 3.2 П’ять рівнів evidence confidence

```text
VERY_LOW
LOW
MEDIUM
HIGH
VERY_HIGH
```

Окремо зберігається origin:

```text
MEASURED
DECLARED
DERIVED
MODELLED
PROXY
SYNTHETIC
EXTERNAL
UNKNOWN
```

## 3.3 Заборонене множення

```text
force × confidence
```

не обчислюється.

Легальний вихід:

```text
force = VERY_STRONG
confidence = LOW
```

Не:

```text
0.9 × 0.4 = 0.36
```

## 3.4 «Вага» — не одна величина

Окремо зберігаються:

1. `signal_force` — сила конкретного впливу;
2. `mechanism_importance` — наскільки задача важлива у цьому context;
3. `evidence_confidence` — наскільки віримо входам;
4. `candidate_response` — як кандидат відповідає на силу;
5. `decision_role` — gate, constraint, tension, advantage, info, critical unknown;
6. `compensability` — чи можна змінити наслідок trait/action;
7. `separation` — наскільки кандидат реально відокремився від іншого.

Вони не зводяться в universal weight.

---

# 4. РІШЕННЯ ЧЕРЕЗ ПУЧОК СИЛ

## 4.1 Загальний принцип

Не лише вода — **усі рішення, де існує причинно легітимний cross-context, будуються через пучок релевантних сил**.

Не існує наперед заданої правильної кількості факторів.

Враховується стільки сил, скільки:

- причинно релевантні;
- достатньо впливають;
- допомагають розрізнити рішення;
- не дублюють shared lineage.

Невелика сила може бути легальним tie-break.

## 4.2 Рішення розкладається на task domains

Наприклад Hybrid Selection:

- water fit;
- thermal/season fit;
- establishment fit;
- density response;
- disease fit;
- lodging/standability;
- harvest fit;
- інші mechanism surfaces.

Кожна задача має власний пучок сил.

## 4.3 Динамічний пріоритет задач

Context визначає, яка задача load-bearing.

Приклади:

- сухий контекст → water task піднімається;
- recurrent Orobanche → resistance task піднімається;
- короткий сезон → maturity/harvest task піднімається.

Дуже сильний сигнал нижчої задачі може підняти її пріоритет.

## 4.4 Різні задачі не компенсують одна одну

Soft `PRO` одного механізму не «оплачує» soft `CONTRA` іншого механізму.

Наприклад:

- drought fit не гасить disease susceptibility;
- dry-down не компенсує establishment failure;
- historical Rating не компенсує drought vulnerability.

Числова калькуляція можлива **всередині одного mechanism/task**, але не як спільна валюта між різними задачами.

## 4.5 Арбітраж

```text
L0  legal / safety / integrity gates
L1  agronomic hard gates
L2  critical unknowns
L3  active non-compensable mechanisms
L4  contextual task hierarchy
L5  within-task force comparison
L6  next task if candidates practically equal
L7  minor relevant forces / deterministic tie-break
L8  agronomic preferred candidate
L9  commerce reads result but never rewrites it
```

Якщо порівняння легітимне, engine повинен видати:

```text
preferred_candidate
+
separation
+
trace
```

Навіть при малій різниці:

```text
A preferred over B
separation = VERY_LOW
practically_equal = true
```

Якщо є hard gate або critical unknown, без якого порівняння не є чесним:

```text
HOLD
```

а не вигаданий winner.

## 4.6 Tie-break chain

1. stronger evidence;
2. more local calibrated evidence;
3. fewer unresolved critical assumptions;
4. Owner-defined agronomic priority for that decision class;
5. stable deterministic ordering with `PRACTICALLY_EQUAL`.

Ціна не є агрономічним tie-break.

---

# 5. CONTEXTUAL INFLUENCE RECORD

Мінімальний запис Layer 2:

```yaml
influence_record:
  mechanism_id:
  signal_refs:
  state_version:
  input_snapshot_hash:
  context:
    decision_class:
    crop:
    candidate:
    window:
    weather_context:
  applicability:
  activation:
  direction:
  force_band:
  evidence_confidence:
  evidence_origin:
  mechanism_importance:
  candidate_response:
  decision_role:
  compensability:
  shared_lineage:
  mapping_table_ref:
  management_levers:
  reason:
  created_from_field_factor_snapshot:
```

Обов’язково:

- `UNKNOWN_APPLICABILITY` і `UNKNOWN_ACTIVATION` не дорівнюють `INACTIVE`;
- `mapping_table_ref@version` для кожного переходу `state → force`;
- contextual numbers не переносяться між decision contexts;
- жодних commerce fields.

---

# 6. SHARED LINEAGE І SYNDROMES

## 6.1 Один lineage — один причинний голос

Дочірні signals можуть уточнювати один механізм, але не множити силу.

## 6.2 Named syndrome only

Syndrome має:

- name/id;
- mechanism;
- required inputs;
- applicability;
- temporal window;
- shared lineage;
- force mapping;
- evidence floor;
- falsifier.

Загальне правило:

```text
два сигнали → сила +1
```

заборонене.

## 6.3 Falsifier

Кожний syndrome повинен мати умову, яка його деактивує.

Без falsifier syndrome перетворюється на вічний прапор.

---

# 7. MATURITY І DECISION-USE

## 7.1 Статуси

```text
PROVEN
PARTIAL
PROVISIONAL_LOCAL
UNRESOLVED
WRONG
NOT_IMPLEMENTED
```

## 7.2 Політика

### PROVEN

Повний decision-use за mechanism contract.

### PARTIAL / PROVISIONAL_LOCAL

Може реально впливати на рішення.

Обов’язково:

- limitation;
- confidence;
- applicability;
- version;
- validation plan.

Не створює hard gate без окремого gate evidence contract.

### UNRESOLVED

Не створює вигадану силу.

У context може стати:

```text
CRITICAL_UNKNOWN
```

### WRONG

State не використовується; raw facts залишаються.

### NOT_IMPLEMENTED

```text
UNKNOWN + implementation/data task
```

Maturity, force і confidence — три окремі осі.

---

# 8. PROXY, SYNTHETIC І MODELLED

## 8.1 Дозволені

Дозволено створювати власні indicators, яких немає у класичній агрономії.

Потрібні:

- формула;
- causal story;
- inputs;
- provenance;
- uncertainty;
- applicability;
- sensitivity;
- version;
- validation;
- local calibration path.

## 8.2 Decision-use

Proxy/modelled/synthetic можуть реально впливати на рішення.

До validation:

- maturity = `PROVISIONAL`;
- confidence знижена;
- hard gate не створюють.

Після визначеної validation можуть стати load-bearing.

## 8.3 Low-confidence і BLOCK

Low-confidence сила не створює hard gate за замовчуванням.

Виняток — legal/safety/integrity contract, де сама відсутність факту створює HOLD.

---

# 9. WATER / CORE_B — ПРИЙНЯТІ РІШЕННЯ

## 9.1 Не APSIM/DSSAT

v1 не моделює точний water balance і не прогнозує рух кожного міліметра.

## 9.2 ET0

ET0/P−ET0 не використовуються у Field Factor v1.

## 9.3 Пучок водних сил

Може включати:

- rainfall amount and distribution;
- rain-gap duration;
- gap in critical window;
- organic matter;
- CEC;
- texture;
- structure/infiltration proxy;
- relief;
- satellite response/history;
- yield/spatial response;
- RTK terrain;
- measured starting soil water;
- expert declared knowledge;
- other validated synthetic indicators.

## 9.4 Rain-gap

Rain-gap — один із головних weather forces v1.

Можливі atoms:

- days since rainfall above threshold;
- maximum gap;
- gap in critical window;
- frequency of long gaps;
- crop/window interaction in Layer 2.

Точний threshold є method-design task, не Owner-розвилка.

## 9.5 Стартова волога

Якщо measured:

- окрема сила;
- для озимих може мати довшу вагу;
- для ярих більше залежить від подальшого summer context.

Якщо немає:

```text
UNKNOWN
```

без вигаданої точної моделі.

## 9.6 OM

OM — окрема water-buffering сила.

Не остаточна й не заміна опадам.

Популярний коефіцієнт «1% OM = X мм води» не прийнятий без source review.

## 9.7 S&R / OM > 8%

Якщо реальний OM поза domain Saxton–Rawls:

```text
OUT_OF_DOMAIN
```

Canonical AWC через цю PTF не рахується.

OM=8% дозволений лише як sensitivity scenario.

## 9.8 Представлення

Окремо:

1. фізична/modelled величина з uncertainty;
2. relative rank/group із separation confidence.

Relative group не видається за сильну фізичну різницю.

## 9.9 Relative water groups

Показуються 5 groups навіть при low separation.

Обов’язково:

```text
separation_confidence = LOW
```

## 9.10 Soil conflict

До закриття authority provisional CORE_B дозволений:

- `SOIL_SOURCE_CONFLICT`;
- lowered confidence;
- no hard BLOCK from the conflicted state.

## 9.11 Satellite, DEM, RTK

- satellite response = legal `DERIVED/PROXY`;
- free DEM = Standard;
- RTK/machine relief = Premium;
- manual declaration = lower evidence rung.

## 9.12 Root depth

Root depth не є universal dominant force.

0–30 см не екстраполюється до 1 м як факт.

Root evidence може бути facet/proxy; functionally active aerated root volume важливіший за факт одиничного глибокого кореня.

---

# 10. SOIL І CORE_C

## 10.1 Authority

Спочатку document forensic reconciliation:

- source;
- laboratory;
- method;
- units;
- depth;
- date;
- sample ID;
- field/GPS assignment;
- chain of custody.

Тільки якщо authority не встановлюється — targeted resampling 2–3 contrast fields.

## 10.2 Provisional soil signals

Soil-based states можуть рахуватися з:

- conflict flag;
- lowered confidence;
- no standalone hard gate.

## 10.3 Nutrient facets

`CORE_C_NUTRIENT_SUPPLY` містить окремі facets:

```text
P_LOW / NOT_LOW / UNKNOWN_BY_METHOD
K_LOW / NOT_LOW / UNKNOWN_BY_METHOD
MG_LOW / NOT_LOW / UNKNOWN_BY_METHOD
S_LOW / NOT_LOW / UNKNOWN_BY_METHOD
```

Немає compound «nutrition adequate».

## 10.4 Soil-analysis key

`CORE_C_SOIL_ANALYSIS` є evidence/readiness signal, а не незалежним causal vote.

## 10.5 Method Owner

Field Factor Method Owner v1 — Owner одноосібно, з правом делегувати research/review.

Final ACCEPT thresholds, mappings, calibration versions і synthetic indicators — Owner.

## 10.6 Provisional thresholds

Корисний поріг без повної authority може працювати як:

```text
PROVISIONAL_LOCAL@version
```

з author, applicability, uncertainty і validation plan.

---

# 11. RELIEF І CORE_E

## 11.1 CORE_D

Без DEM:

- declared slope/range;
- possible exposure;
- no `RELIEF_CALM`.

З DEM/RTK:

- derived distribution;
- aspect/flow/accumulation facets;
- evidence class explicit.

## 11.2 CORE_E

Питання:

> Чи має саме поле стійкі внутрішні властивості, які повторно обмежують виконання робіт?

Може включати:

- access points;
- recurring wet entry;
- inherent obstacles;
- recurring impassability;
- field-caused operation delays;
- declared constraints;
- actual operation logs.

Не включає:

- machinery quantity;
- people;
- contractor;
- dryer;
- budget;
- general farm logistics.

## 11.3 Manual fallback

До накопичення operation logs дозволено:

```text
DECLARED_OPERABILITY_CONSTRAINT
```

з author, reason, confidence та review date.

---

# 12. MEMORY

## 12.1 MEM_A

Тільки:

- sequence;
- predecessor;
- return interval;
- crop-family share;
- host sequence;
- unknown years.

Немає:

- GOOD/BAD;
- DIVERSE as positive;
- SUPPORTS.

Інтерпретація — Rotation Engine / Layer 2.

## 12.2 MEM_B

Розрізняються:

- observed;
- recurrent observed;
- proxy/modelled pressure;
- no positive record;
- not observed with coverage;
- unknown.

`NOT_OBSERVED` легальний тільки з scouting coverage.

Proxy може впливати, але не називається observed і не стає recurrent автоматично.

## 12.3 MEM_C

Під `Protection Legacy` окремо:

1. repeated MoA exposure;
2. carryover;
3. resistance suspicion.

### Missing date

- якщо season known → repeated MoA exposure може рахуватися;
- carryover → HOLD/UNKNOWN.

### Resistance

Не виводиться з repeated MoA.

Може народитися Layer-2 syndrome:

```text
MEM_C repeated MoA
+
MEM_B recurrent target
+
control-failure evidence
→ resistance investigation
```

## 12.4 MEM_D

Зберігаються окремо:

- general relative index;
- crop-specific index;
- CV raw;
- CV normalized;
- floor/ceiling;
- n;
- reference set;
- uncertainty;
- stress-response slot.

Без одного composite performance score.

### Relative groups

```text
VERY_LOW
LOW
MID
HIGH
VERY_HIGH
```

Окремо:

```text
rank
separation_confidence
maturity
uncertainty
```

Rank показується навіть при overlapping intervals.

### Field Rating

Окремий носій.

Divergence з MEM_D не усереднюється.

Canonical product scale — 20 points; raw 1–10 зберігається source-native; conversion only explicit and versioned.

### Stress response

Slot лишається `UNRESOLVED` до validated historical classifier.

## 12.5 MEM_E

MEM_E = response, не history of actions.

Confirmed/derived response потребує:

- strip trial;
- controlled contrast;
- repeated comparable context;
- quasi-experimental bundle.

Інакше:

```text
UNRESOLVED_CONFOUNDED
```

Expert knowledge дозволено:

```text
DECLARED_MANAGEMENT_RESPONSE
```

окремо від confirmed response.

---

# 13. WEATHER

## 13.1 Два різні завдання

1. historical descriptors для MEM_D stress response;
2. live/contextual rain-gap mechanisms для Layer 2.

Один universal DRY/NORMAL/WET label не повинен вирішувати обидва.

## 13.2 Parallel descriptors

Можливі:

- rainfall rank;
- rain-gap length;
- critical-window gap;
- heat days;
- measured starting soil water;
- other non-ET0 validated descriptors.

Exact classifier — research task.

## 13.3 Weather binding

Weather series не приєднується тихо по nearest point.

Потрібні:

- declared/authorized binding;
- series ID;
- zone;
- method;
- version.

Current weather не тригерить recalculation persistent Field Factor.

---

# 14. LOCAL CALIBRATION

## 14.1 Центральний задум

```text
GLOBAL / REFERENCE PRIOR
→ REGION
→ FARM
→ FIELD
```

Field-specific mapping дозволений при достатньому evidence.

Інакше успадковується верхній mapping.

## 14.2 Evidence contract per mechanism

Немає універсального `n=5` для всіх.

Кожний mechanism має свій contract:

- strip trials;
- repeated contexts;
- component outcomes;
- domain-specific bundle.

## 14.3 Lifecycle calibration

```text
CALIBRATION_PROPOSAL
→ old/new comparison
→ backtest
→ Owner review
→ ACCEPT
→ LOCAL_MAPPING@new_version
```

Немає automatic silent self-learning.

---

# 15. FIELD FACTOR LIFECYCLE

```text
RECALCULATE
→ CANDIDATE
→ DELTA vs CURRENT
→ HUMAN CONFIRM
→ CURRENT
→ SNAPSHOT
```

Override:

```text
COMPUTED CURRENT
+
HUMAN OVERRIDE
=
EFFECTIVE STATE
```

Reset:

```text
RESET
→ COMPUTED CURRENT
```

Computed result не стирається.

## 15.1 Triggers

Планові cycles + consequential events:

- yield add/edit/delete;
- soil analysis;
- soil assignment;
- passport update;
- split/merge;
- confirmed history/scouting at cycle close;
- Foundation join repair;
- Parameter Registry version;
- local calibration version;
- reference-set change.

Current weather — не trigger persistent Field Factor.

## 15.2 Dependency hash

Має включати щонайменше:

- field history revision;
- soil source and assignment revision;
- field passport revision;
- Foundation join revision;
- parameter/mapping registry revision;
- engine version;
- reference set;
- local calibration version.

## 15.3 Split / merge

- ancestry preserved;
- CORE recomputed for child geometry/evidence;
- MEMORY inherited with provenance, not copied as independent fact;
- MEM_D gets continuity limitation where mapping is not 1:1.

---

# 16. DATA GAP OUTPUT

Кожен important UNKNOWN/HOLD по можливості має:

- missing fact;
- why it matters;
- acquisition route;
- Data Owner;
- candidate source;
- expected decision impact;
- priority;
- status.

Data gap — повноцінний product output.

---

# 17. ЩО ЗАЛИШИЛОСЯ ВІДКРИТИМ — НЕ OWNER QUESTIONS

## 17.1 METHOD DESIGN — закривається signal-by-signal

1. точні 7-level force boundaries;
2. exact 5-group relative boundaries;
3. definitions of 5 confidence bands;
4. exact influence mappings per mechanism/task;
5. exact rain-gap thresholds;
6. OM water-force mapping;
7. satellite-response formula;
8. root/structure/infiltration proxy;
9. DEM/RTK derivations;
10. nutrient method thresholds;
11. biological recurrence thresholds;
12. MEM_D interval/maturity method;
13. exact historical stress descriptors;
14. CORE_E evidence contract;
15. calibration evidence contract per mechanism;
16. contextual tie-break registry per decision class.

## 17.2 EVIDENCE / RESEARCH

1. soil documentary reconciliation;
2. targeted soil probe only if documentary route fails;
3. P/K/Mg/S actual lab methods;
4. source review for OM-water relationship;
5. source and domain review of S&R;
6. texture-specific BD thresholds;
7. weather-series binding;
8. weather classifier comparison without ET0;
9. satellite and DEM availability;
10. RTK/machine-data extraction;
11. proper uncertainty/bootstrap for MEM_D;
12. scouting coverage semantics;
13. product→AI→MoA identity bridge;
14. carryover label/data requirements;
15. area-document identity join;
16. second/third farm validation.

## 17.3 ENGINEERING

1. canonical input service;
2. final 16-key registry with facets;
3. Parameter Registry;
4. Mechanism/Mapping Registry;
5. shared-lineage enforcement;
6. per-signal census;
7. anti-empty positive/negative controls;
8. candidate/current/snapshot persistence;
9. override/reset;
10. dependency hashes;
11. split/merge lineage;
12. data-gap queue;
13. ГОСПОДАРСТВО-ПІЛОТ v0.2 recalculation;
14. old-vs-new delta;
15. Golden Cases;
16. Screen 03 integration.

---

# 18. LIVE GIT — ФАКТИЧНА МЕЖА НА МОМЕНТ SWEEP

Перевірено live Git перед цією резолюцією:

- `main` рухався далі Data Foundation-комітами; останній побачений main commit: `47e0d1e`;
- останній релевантний Field Factor runtime slice лишається причинним consumer proof;
- числове `contributionUnits` було видалено як сумовна ручка;
- weather binding уже не дозволяє silent nearest-point join;
- historical classifier правильно маркується як derived, не measured;
- current runtime уже має одну shared-lineage family і два consumer paths;
- повний water model, final 16-key registry, Layer 2 calculus, persisted lifecycle, CORE_E і повний MEM_C bridge ще не реалізовані;
- `N3.6+` не відкрито у volatile state.

Отже фактичний стан узгоджується з нашим маршрутом:

```text
методологічно закрити v1
→ скласти signal-by-signal
→ перерахувати
→ bounded runtime implementation
→ Golden Cases
→ Screen 03
```

---

# 19. ГОТОВНІСТЬ

## Owner decisions

```text
CLOSED
```

## Final Field Factor v1 contract

```text
NOT YET WRITTEN
```

## Final Signal Registry

```text
NEXT
```

## ГОСПОДАРСТВО-ПІЛОТ final recalculation

```text
AFTER REGISTRY
```

## Runtime implementation

```text
AFTER CALCULATION VALIDATION
```

## Наступний крок

Почати складання:

# `FIELD FACTOR v1 — SIGNAL 01: CORE_A_TEXTURE`

за фіксованим шаблоном:

1. question;
2. ownership/boundary;
3. measurements/atoms;
4. data ladder;
5. derivations;
6. facets/states;
7. methods/parameters;
8. maturity;
9. uncertainty;
10. shared lineage;
11. contextual mechanisms;
12. 7-level force mappings;
13. consumers;
14. local calibration;
15. recalculation triggers;
16. data gaps;
17. Golden Cases;
18. implementation delta vs live runtime.

Після затвердження шаблону той самий формат проходить усі 16 keys.
