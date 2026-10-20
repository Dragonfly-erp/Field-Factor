<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 5e660be99191cc3f643684e6aa862e8c6a8eb09a6e08a87bc682ddeae64b3019. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# PROMPT ДЛЯ CLAUDE AI
## Повторний глибокий аудит трьох документів Field Factor v1

Ти отримуєш повторно три документи:

1. `AGROPL_1.MD` — Model-Assisted Field Factor Calculation v0.1 на реальних даних ГОСПОДАРСТВО-ПІЛОТ;
2. `AGROPL_2.MD` — аудит live runtime / 15 signal keys;
3. `AGROPLACE_FIELD_FACTOR_MODEL_ASSISTED_CALCULATION_V0_1.xlsx` — доказова книга з формулами, inputs, Signal_Detail, Method_Register, Water_Model, Yield_Memory і Data_Gaps.

Твоя попередня рецензія була корисною як перевірка сумісності цих матеріалів із твоїм пакетом `DOC1–DOC8`, але цього недостатньо. Цього разу потрібен **незалежний, жорсткий аудит самої методики Field Factor v1**, а не відповідь «BORROW / сумісно з моєю моделлю».

---

# 1. Мета

Мета не в тому, щоб створити ще одну концепцію Field Factor.

Мета — визначити, що з трьох документів можна безпечно використати у фінальному `Field Factor v1`, що треба виправити, що треба перерахувати, а що не можна впускати в live runtime.

Фінальний Field Factor v1 повинен:

- зберегти прийнятий каркас `FIELD_FACTOR = FIELD_CORE + FIELD_MEMORY`;
- зберегти 5 CORE + 5 MEMORY і чинні runtime signal keys, якщо немає конкретного доказу їхньої хибності;
- не мати aggregate field score;
- не плутати field state, weather forcing, candidate traits і downstream decision;
- відрізняти `MEASURED / DECLARED / DERIVED / MODELLED / PROXY / UNKNOWN`;
- мати відтворюваний ланцюг `input → transformation → state`;
- працювати на реальних даних ГОСПОДАРСТВО-ПІЛОТ;
- бути придатним до live implementation і Screen 03.

---

# 2. Твоя роль

Працюй одночасно як:

- практикуючий агроном;
- ґрунтознавець і агрохімік;
- агрометеоролог;
- статистик;
- аудитор причинних моделей;
- reviewer runtime implementation;
- архітектор прозорої DSS.

Не захищай свою попередню модель `DOC1–DOC8`. Вона для цього аудиту є лише набором гіпотез, а не authority.

Не намагайся сподобатися автору документів. Шукай місця, де формулювання сильніше за доказ, де математика створює красиву, але хибну впевненість, і де документ не збігається з тим, що фактично рахує runtime.

---

# 3. Обов’язковий спосіб роботи

1. Прочитай обидва MD повністю.
2. Програмно перевір Excel:
   - усі аркуші;
   - формули;
   - розподіли state/status;
   - n;
   - thresholds;
   - source classes;
   - method versions;
   - missingness;
   - sensitivity scenarios;
   - hidden aggregates;
   - дублікати;
   - невідповідності між MD та XLSX.
3. Не роби висновок із назви колонки — перевір фактичну формулу й фактичні дані.
4. Чітко розділяй:
   - що доведено матеріалами;
   - що є твоїм inference;
   - що є новою пропозицією.
5. Якщо маєш доступ до live Git — перевір фактичний runtime і exact branch/commit. Якщо доступу немає, не приписуй runtime нічого понад те, що доведено документами.

---

# 4. Шкала вердиктів

Для кожного сигналу, методу й твердження використовуй лише:

- `PROVEN` — формула, дані, семантика й runtime узгоджені;
- `PARTIAL` — частина конструкції правильна, але є конкретна межа;
- `UNRESOLVED` — недостатньо доказів або authority;
- `WRONG` — формулювання чи розрахунок агрономічно/математично хибний;
- `NOT_IMPLEMENTED` — описано, але live runtime цього не робить.

Окремо позначай:

- `SOURCE-SUPPORTED`;
- `INFERENCE`;
- `NEW PROPOSAL`.

Не використовуй загальний вердикт `BORROW` замість предметного розбору.

---

# 5. Головна таблиця: кожен чинний сигнал

Побудуй одну таблицю для всіх 15 current signal keys і відсутнього `CORE_E`.

Для кожного вкажи:

1. current signal key;
2. яке питання про поле він має відповідати;
3. що реально рахується у документах;
4. що реально рахується в runtime;
5. inputs, depth, units, methods;
6. measured / declared / derived / modelled status;
7. фактична формула;
8. thresholds і їх authority;
9. minimum evidence;
10. applicability;
11. state vocabulary;
12. агрономічний зміст state;
13. shared lineage / double-counting risks;
14. consumer relevance;
15. verdict;
16. конкретний дефект;
17. конкретний repair;
18. exact acceptance test або Golden Case.

Не зупиняйся на словах «потрібно дослідити». Для кожного дефекту скажи, **який саме наступний вимір, формула, join, threshold review або test його закриває**.

---

# 6. Обов’язкові глибокі розбори

## 6.1 Soil authority

Розбери обидві ґрунтові поверхні окремо:

- runtime protocols;
- Drive/workbook surface.

Перевір:

- field assignment;
- sample campaign;
- depth;
- method;
- units;
- lab identity;
- spatial scope;
- dates;
- duplicate rows;
- OM;
- bulk density;
- texture;
- CEC;
- pH;
- P/K/Mg/S;
- whether any source can currently be called authority.

Не називай нетипове значення фізично неможливим без доказу. OM 12–23% і BD 0.53–0.85 можуть бути підозрілими для певного типу мінерального ґрунту, але це ще не автоматична помилка.

Дай точний reconciliation protocol і скажи, які залежні states мають бути HOLD до резолюції.

## 6.2 CORE_A

Перевір, чи `CORE_A_TEXTURE` не змішує:

- texture;
- bulk density;
- porosity;
- root restriction;
- root access;
- crusting;
- compaction.

Визнач, що є measurement, що facet, що state, а що downstream mechanism.

Окремо перевір пороги Jones/USDA, depth semantics і чи можна поверхневий BD називати root access.

## 6.3 CORE_B

Проведи окремий математичний і агрономічний аудит water model:

- шар 0–30 cm;
- відсутність subsoil profile;
- Saxton–Rawls PTF;
- FAO lookup;
- particle density 2.65;
- OM cap 8%;
- bulk density sensitivity;
- texture/OM applicability;
- effective rooting depth;
- drainage;
- groundwater/capillary contribution;
- uncertainty range;
- чи не змішується persistent field capacity з `Field × Crop × Weather × Phase`.

OM cap 8% розглядай лише як sensitivity scenario, не як correction.

Скажи, який мінімальний чесний `CORE_B v1` можна реалізувати зараз, а що має лишитися UNKNOWN.

## 6.4 CORE_C

Перевір окремо:

- `CORE_C_SOIL_ANALYSIS` — causal state чи evidence/readiness state;
- pH semantics by method;
- P/K/Mg/S method-specific interpretation;
- `LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN`;
- compound nutrient state;
- base saturation semantics;
- false-strong positive states;
- method × carbonate gates.

## 6.5 CORE_D

Перевір:

- `slopeRaw`;
- declared vs DEM-derived relief;
- aspect;
- spatial scope;
- false `RELIEF_CALM`;
- мінімальний DEM/external/manual ladder.

## 6.6 CORE_E

Запропонуй **мінімальний робочий CORE_E v1**, а не повну теорію operability.

Визнач:

- що є inherent property конкретного поля;
- що не належить Field Factor;
- direct inputs;
- acceptable proxies;
- states;
- minimum evidence;
- UNKNOWN behavior;
- refresh;
- Golden Cases.

Не включай у CORE_E кількість техніки, людей, сушарку, підрядників, бюджет або загальну логістику господарства.

## 6.7 MEM_A

Перевір різницю між:

- sequence facts;
- return intervals;
- predecessor;
- family/host sequence;
- `DIVERSE_SEQUENCE_OBSERVED`;
- Rotation Engine interpretation.

Не дозволяй факту послідовності автоматично стати позитивною оцінкою rotation health.

## 6.8 MEM_B

Розведи:

- observed pressure;
- recurrent observed;
- host-sequence proxy;
- weather-driven risk;
- not observed with coverage;
- unknown.

Не називай модельований тиск спостереженою хворобою/шкідником/бур’яном.

## 6.9 MEM_C

Окремо розбери три різні конструкції:

1. repeated MoA exposure / selection pressure;
2. carryover;
3. resistance suspicion.

Перевір:

- product identity;
- product → active ingredient;
- active ingredient → MoA;
- date;
- rate;
- label plant-back;
- environment modifiers;
- null-date behavior;
- dead joins;
- current emissions.

Не перенось MoA history з MEM_C у MEM_B лише тому, що selection pressure має біологічний наслідок. Спочатку доведи, що current Owner-accepted boundary агрономічно шкодить системі.

Не приймай універсальне `DT50 ×2` без substance/class-specific evidence.

## 6.10 MEM_D

Проведи повний статистичний аудит:

- RYI formula;
- denominator;
- median vs mean;
- reference set;
- equal-year weighting;
- thresholds 0.727 / 1.070;
- provenance from 147 fields;
- 20/21 TYPICAL;
- statistical resolution;
- crop-specific index;
- CV raw;
- CV index;
- floor/ceiling;
- n;
- missing seasons;
- field rating divergence;
- crop affinity;
- dry-year delta;
- forced quartiles;
- percentile tiers.

Важливо: слабка роздільна здатність current thresholds **не доводить**, що квартилі правильні. Порівняй щонайменше:

- current anchored thresholds;
- percentile tiers;
- confidence/indistinguishable bands;
- continuous measurements without state;
- hierarchical or crop-specific alternatives.

Покажи old-vs-proposed state distribution на ГОСПОДАРСТВО-ПІЛОТ.

## 6.11 Weather stratifier

Не вважай доведеним ні seasonal rainfall terciles, ні `P−ET0 + HTC agreement`.

Порівняй варіанти:

- rainfall totals;
- P−ET0;
- SPEI/SPI;
- HTC;
- crop-window deficit;
- phase-specific balance;
- combinations.

Для кожного покажи:

- physical meaning;
- independence of classifiers;
- number of years per class;
- crop applicability;
- coverage;
- sensitivity;
- effect on `DRY_YEAR_DELTA`;
- risk of circularity;
- whether one farm-year class is legitimate given Weather Zone binding.

До доказу кращої моделі `DRY_YEAR_DELTA` може лишитися `UNRESOLVED`.

## 6.12 MEM_E

Жорстко відрізни:

- history of management actions;
- nutrient/tillage/protection facts;
- actual field response to changed management.

Скажи, який evidence потрібен для `MANAGEMENT_RESPONSE`:

- controlled contrast;
- strip trial;
- repeated comparable contexts;
- quasi-experimental design;
- causal evidence bundle.

Якщо культура, доза, строк, обробіток і погода змінювались разом — правильний стан може бути `UNRESOLVED_CONFOUNDED`, а не response.

---

# 7. Математичний аудит

Окремим розділом перевір:

- формули;
- одиниці;
- thresholds;
- source authority;
- monotonicity;
- sensitivity;
- sample size;
- missingness;
- reference-set instability;
- forced ranking;
- hidden normalization;
- hidden score;
- double counting;
- shared lineage;
- reuse of the same source through multiple derived signals;
- whether uncertainty is propagated honestly;
- whether `MODELLED != MEASURED` is preserved.

Для кожного важливого numerical rule дай:

- exact formula;
- parameter;
- source class;
- applicability;
- minimum evidence;
- failure mode;
- proposed version;
- acceptance test.

---

# 8. Окреме питання: контекстна матриця сил і «реостат»

Власник бачить AgroPlace не як точну детерміновану формулу, а як відкриту біологічну систему, де в одному рішенні одночасно діють сили «за» і «проти», і вага кожної сили залежить від конкретного контексту.

Проаналізуй цю конструкцію предметно.

Перевір архітектуру:

```text
Persistent Field Factor state
→ contextual activation / reostat
→ mechanism-specific influence
→ candidate/action arbitration
```

Відповідай:

1. Чи може така матриця бути mathematically defensible без universal aggregate score?
2. Якою має бути клітинка матриці `signal/mechanism × candidate/decision/window`?
3. Які осі потрібно зберігати окремо:
   - applicability;
   - activation;
   - direction;
   - force;
   - evidence confidence;
   - decision role;
   - compensability;
   - temporal window;
   - shared lineage;
   - management leverage?
4. Де допустимі числа або response curves?
5. Де достатньо ordinal bands?
6. Коли два сигнали можна об’єднати як syndrome?
7. Коли їх не можна складати взагалі?
8. Як уникнути прихованого score, якщо система все одно повинна порівнювати кандидати?
9. Чи потрібен bounded context-specific comparator після hard gates?
10. Якщо так — що саме він вимірює, як калібрується, як показує uncertainty і чому не стає universal Field Score?
11. Який мінімальний transparent influence calculus можна реалізувати у v1?
12. Які елементи sophisticated tuning треба відкласти до локальної калібрації?

Не відповідай загальними словами. Дай:

- формальну структуру influence record;
- порядок arbitration;
- один water example;
- один soil chemistry example;
- один conflict-between-mechanisms example;
- acceptance tests;
- список anti-patterns.

---

# 9. Runtime та lifecycle

Перевір, що потрібно для повного циклу:

```text
RECALCULATE
→ CANDIDATE
→ compare with CURRENT
→ CONFIRM
→ CURRENT
→ SNAPSHOT
→ OVERRIDE
→ RESET
```

Назви:

- що вже є;
- що відсутнє;
- які dependency hashes потрібні;
- що має тригерити recalculation;
- як field split/merge впливає на lineage;
- які data changes є load-bearing;
- які Golden Cases потрібні;
- які anti-empty tests потрібні;
- як довести, що всі current signal keys реально емітуються.

---

# 10. Обов’язкові заборони

Не роби такого:

- не давай всьому пакету blanket verdict `BORROW`;
- не оцінюй лише сумісність із `DOC1–DOC8`;
- не канонізуй percentile tiers лише тому, що current thresholds слабкі;
- не називай D5 доведеним;
- не трактуй OM cap як correction;
- не трактуй Saxton–Rawls як measured PAW;
- не виводь 1 m profile з 0–30 cm без явного MODELLED range;
- не змішуй management history і response;
- не змішуй repeated MoA, carryover і resistance;
- не називай нетипові soil values неможливими без доказу;
- не створюй нову parallel signal ontology, якщо дефект можна виправити всередині current keys;
- не розширюй роботу до повного Hybrid/Protection/Nutrition продукту;
- не завершуй відповідь новою теорією без конкретного implementation path.

---

# 11. Формат фінальної відповіді

## A. Executive verdict

Коротко:

- що в трьох документах справді сильне;
- що небезпечно;
- що треба зберегти;
- що треба перерахувати;
- що блокує final v1.

## B. Per-signal audit

Одна повна таблиця по 15 signals + CORE_E.

## C. Deep dives

За розділами §6–§9.

## D. Parameter / Method decisions

Таблиця:

```text
parameter
current value
current authority
problem
proposed action
source needed
acceptance test
status
```

## E. Borrow / Repair / Reject

Не по документах цілком, а по конкретних механізмах.

## F. Top 10 owner decisions

Тільки рішення, яких справді не можна закрити evidence.

## G. Bounded implementation sequence

Найкоротший маршрут:

```text
final registry
→ ГОСПОДАРСТВО-ПІЛОТ recalculation
→ runtime patch
→ lifecycle
→ Golden Cases
→ Screen 03 handoff
```

Пиши людською українською. Технічні таблиці допускаються, але кожен важливий висновок поясни так, щоб практикуючий агроном зрозумів, що саме система знає, чого не знає і чому.
