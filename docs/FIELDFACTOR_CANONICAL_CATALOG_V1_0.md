FIELDFACTOR CANONICAL CATALOG v1.0
Block 2 · Canonical Catalog

Status: OWNER-APPROVED / LOCKED
Approved: 2026-09-30
Amended 2026-10-07 by completed Y4 Owner decision (DEC-030): §2.1, §2.4, §3, §4.1, §15.
Depends on: FIELDFACTOR SEMANTIC CONTRACT v1.1
Implementation status: NOT IMPLEMENTED BY THIS DOCUMENT

---

Цей документ фіксує **semantic truth** і **legacy crosswalk**.

Він **НЕ** означає, що current runtime registry, screens, money allocation або IDs
уже мігровані до цього канону.

Знайдені розбіжності між кодом і каноном у цьому документі **документуються**, а
не виправляються.

---

## 0. Підпорядкування

Норматив вищого рівня: `docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md`
(статус `OWNER-APPROVED / LOCKED`). Цей каталог підпорядкований йому й не
переписує жодного його інваріанта.

Зокрема лишаються чинними:

```
one canonical ID = one semantic type

INDICATOR ≠ CONDITION       CONDITION ≠ CAUSE
SIGNAL ≠ CAUSE              PRACTICE ≠ CAUSE
VIOLATION ≠ proven causal effect
ACTION ≠ CAUSE              EVIDENCE ≠ COVERAGE
FORCE ≠ pure agronomic cause

INDICATOR may calculate money, but may not own causal loss
CAUSE may own explicitly attributed loss, subject to future Money Contract
UNATTRIBUTED_LOSS owns unresolved residual
Action economics ≠ loss attribution

MECHANISM = CAUSE
criterion / problem / radar axis / screen / card are not ontological authorities
PLANE is NOT canonical semantic entity
```

---

## 1. CANONICAL NAMING · LOCK

Попереднє правило з трьома частинами (`semantic_type.domain.concept`)
**скасовано**.

Чинне правило:

```
canonical_id = <semantic_type>.<stable_concept>
```

Приклади:

```
state.soil_acidity
cause.water_stress
action.liming
signal.type_crop_interaction
indicator.field_loss_envelope
```

**DOMAIN НЕ ВХОДИТЬ В IDENTITY.** Домен зберігається окремим `DOMAIN_TAG`,
звʼязок many-to-many.

**Причина:** одна сутність може одночасно стосуватися кількох доменів. Кислотність
ґрунту — це водночас `soil_chemistry`, `nutrition` і `rooting`. Вшити одну з цих
категорій у identity означало б обрати довільно й назавжди.

### Controlled starter domain tags

```
water            weather          phenology
soil_physics     soil_chemistry   nutrition
rotation         sowing           crop_genetics
crop_establishment                protection
biotic_stress    tillage          harvest
economics
```

`DOMAIN_TAG` не є Force, не є Cause, не є money owner.

### Правило назви

1. називає саме агрономічне явище;
2. не містить випадкового порога;
3. не містить оцінки «погано / добре»;
4. не підміняє причину дією;
5. не змінюється, якщо норматив зміниться.

Тому `монокультура_3`, `соняшник_повернення_4`, `pH_нижче_5_5`, `N_поза_15pct`
канонічними ID бути не можуть: число `3`, `4`, `5,5`, `15 %` живе в rule/policy, а
не в назві сутності.

---

## 2. LOCKED METHOD DECISIONS

Це **не** open questions. Це вже ухвалені рішення Власника, зафіксовані тут, щоб
не повертались у перелік відкритого.

### 2.1. Еталон поля · reference level

> **Amended 2026-10-07 by completed Y4 Owner decision (`DEC-030`).**
> Попередня редакція цього пункту — «кращі поля свого типу × 80 %
> exploitable distance» — живе в історії Git і в legacy-receipts. Як чинне
> канонічне правило фізичного еталона вона більше не діє.

**Канонічне питання:** який урожай був реалістично досяжним для **цього
поля, цієї культури, за фактичних умов цього сезону**. Канонічне зерно —
`field × crop × season`.

Еталон є **REALISTIC MODELED UPPER**, побудованим на архітектурі польової
схожості. Він не є простим середнім, медіаною, одним найкращим полем,
абсолютним максимумом, фіксованим `P80`/`P90` за декретом або
legacy-множником 80 %. Конкретний верхній estimator керується
калібруванням у межі `господарство × культура` (`DEC-031`), а не цим
документом.

**Перший контекст порівняння** там, де тип поля доступний:
`same field type × same crop × same season`. Цільове поле **повністю
виключене** з власного peer-еталона. Тип поля є **структурою порівняння**,
а не довічною біологічною стелею: історично слабке поле має право
покращитись. Тип поля також не є обов'язковим для кожного поля — за
відсутності встановленого типу дозволено `DIRECT_SIMILARITY_REFERENCE` з
нижчою довірою.

**Схожість — каскад**, а не `MATCH / NO MATCH`: структурні стійкі ознаки →
pH як повільний стан → ротація як `SOFT SIMILARITY` → `P/K/Mg/S` з нижчою
вагою → історія менеджменту як найслабший шар. Участь `P/K/Mg/S` у
схожості не є доказом причинності.

**Fallback (варіант D):** peer високої схожості в межах
`type × crop × season` → послаблення схожості → розширення внутрішньої
популяції → інший тип поля **лише як сильно штрафований fallback** →
ширша інформація за культурою / підтримана власна траєкторія →
`REFERENCE NOT ESTABLISHED`. **Provenance має лишатися видимим** на екрані
та в даних.

**Ціна не є воротами** фізичного еталона.

Повний зміст рішення:
`docs/product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md` §9.

**Legacy source** (відтворюваний comparator, не канон):
`app/core/фактор_господарства.py`,
`docs/ХЕНДОФ_2026-09-30_вечір.md`, `docs/СТАРТЕР_2026-10-01.md`.

### 2.2. Канонічних типів поля — чотири

Authority: `app/core/фактор_поля/groups.py`. Рішення Власника **28.09.2026**.

```
СВ · Стабільно високі
ВН · Високі нестабільні
НН · Низькі нестабільні
СН · Стабільно низькі
```

Підстава за кодом: рівень поля не має природних меж на три класи; третина полів
перескакувала стару межу від року до року; старі «Середні нестабільні» не були
окремим рівнем; сітка 2×2 `level × stability` дає рівно чотири групи.

### 2.3. Legacy mismatch, який документується і НЕ виправляється

`app/core/фактор_поля/params/priority_04.json` досі містить старе шестигрупове
визначення:

```
groups / group_order = ['НН', 'СН', 'СрН', 'Ср', 'ВН', 'СВ']
```

Тобто в current GitHub одночасно живуть два визначення типу поля:

| джерело | груп | статус |
|---|---|---|
| `app/core/фактор_поля/groups.py` | **4** | **CANONICAL** |
| `app/core/фактор_поля/params/priority_04.json` | 6 | **STALE LEGACY** |

**Рішення для `Ср` і `СрН`: `RETIRE / PRESENTATION_ONLY legacy`.**

Код у цьому PR не виправляється. Це migration debt для наступного блоку.

### 2.4. Два числа польового розриву в current code

Current product одночасно несе:

- стару/широку **повну відстань**;
- `досяжний` gap до кращих полів свого типу × 80 %.

У цьому блоці формули **не змінюються** і числа **не зливаються**. Канонічний
allocation envelope визначається Owner-approved reference contract (§2.1).
Поточна розбіжність між повною та досяжною відстанню є **implementation /
migration debt**, а не новою онтологією.

> **Amended 2026-10-07 (`DEC-030`).** Обидва числа в current runtime тепер
> є **legacy**. `досяжний … × 80 %` зберігається як відтворюваний
> `LEGACY COMPARATOR`, а не як канонічне правило еталона. Канонічний
> напрям — амендований §2.1; міграція runtime у цьому документі **не**
> виконується і потребує окремого implementation GO.

---

## 3. FIELD LOSS ENVELOPE

У Блоці 1 бракувало носія втрати на grain `field`. Додається.

| canonical_id | Канонічна назва | semantic_type | Financial role |
|---|---|---|---|
| `indicator.field_reference_level` | Еталонний рівень поля | INDICATOR | reference |
| `indicator.field_loss_envelope` | Конверт втрати поля | INDICATOR | **ALLOCATION_ENVELOPE** |

`ALLOCATION_ENVELOPE` — **фінансова роль, а не новий semantic type.**

### Визначення

`indicator.field_loss_envelope` — сума втрати на рівні поля, яка існує **до**
розподілу між Force / Cause.

> **Amended 2026-10-07 (`DEC-030`).** Цей конверт **більше не передбачає**
> обов'язкового універсального множника 80 %. Його фізичним входом є
> канонічний **невід'ємний фізичний недобір**
> `shortfall_t_ha = max(reference_t_ha − actual_t_ha, 0)` за амендованим
> §2.1, разом із оголошеним базисом оцінювання. Знакове відхилення
> `actual − reference` зберігається окремо й **не обрізається**; додатне
> перевищення не є «відʼємними грошима втрати». Legacy-множник 80 %
> лишається comparator-ом для історичної відтворюваності.

Нова проба, новий журнал або новий Evidence **не створюють нової втрати**. Вони
лише можуть перемістити частину envelope:

```
UNATTRIBUTED → attributed Force → attributed Cause
```

### Contract target для Block 3 · НЕ реалізується тут

```
FIELD_LOSS_ENVELOPE(field)
=
Σ FORCE_LOSS(field)
```

```
FORCE_LOSS(field)
=
Σ ATTRIBUTED_CAUSE_LOSS(field)
+
UNATTRIBUTED_LOSS(field, force)
```

---

## 4. CANONICAL CATALOG

Колонки: `canonical_id` · назва · тип · domain tags · визначення · показник і
одиниця · grain · дані / evidence · дії · legacy · рішення · гроші.

### 4.1. Фінансовий рівень, продуктивність, діагностика

| canonical_id | Назва | Тип | Domain | Визначення | Показник · одиниця | Grain | Дані / evidence | Дії | Legacy | Рішення | Гроші |
|---|---|---|---|---|---|---|---|---|---|---|---|
| `force.weather` | Погодний кошик втрати | FORCE | weather | Верхній model envelope, не чиста агрономічна причина | грн | farm / farm×year | current money model | — | «погода», plane weather | KEEP | envelope YES |
| `force.soil` | Ґрунтовий кошик втрати | FORCE | soil_chemistry, soil_physics | Стабільна польова компонента моделі | грн | farm | current money model | — | «ґрунт» | KEEP | envelope YES |
| `force.technology` | Технологічний кошик втрати | FORCE | rotation, sowing, protection, tillage, nutrition | Residual field×year компонента моделі | грн | farm | current money model | — | «технологія» | KEEP | envelope YES |
| `loss.unattributed` | Неприписана втрата | UNATTRIBUTED_LOSS | — | Частина Force, якій чесно не знайдено Cause | грн | force × grain | Semantic Contract §14 | збір доказів | «причину ще не названо» | KEEP | residual YES |
| `indicator.field_reference_level` | Еталонний рівень поля | INDICATOR | economics | Специфічний для поля досяжний еталон для `field × crop × season` за фактичних сезонних умов, за активним профілем `господарство × культура` і з оголошеним peer / similarity / fallback провенансом (амендовано §2.1 · `DEC-030`) | ц/га або index | field×crop×season | §2.1 | — | «стеля типу» *(legacy)* | KEEP · AMENDED 2026-10-07 | basis only |
| `indicator.field_loss_envelope` | Конверт втрати поля | INDICATOR | economics | Втрата поля до розподілу між силами; фізичний вхід — канонічний невід'ємний `shortfall_t_ha`, **без** універсального множника 0,8 (амендовано §3 · `DEC-030`) | грн | field×crop×season | §3 | — | «розрив поля», «досяжний», «× 80 %» *(legacy comparator)* | KEEP · AMENDED 2026-10-07 | ALLOCATION_ENVELOPE |
| `indicator.shared_year_effect` | Спільний ефект року | INDICATOR | weather, economics | **Model estimate.** Не Cause і не Weather Exposure | log-effect / грн | farm×year | log-additive model | — | доданок «рік» | KEEP | basis only |
| `indicator.yield` | Урожайність | INDICATOR | harvest | Фактичний результат поле-року | ц/га | field×crop×year | history | — | урожай | KEEP | NO |
| `indicator.relative_yield` | Відносна урожайність | INDICATOR | harvest | Урожай поля відносно crop-year reference | index | field×crop×year | history; index methodology | — | `індекс` | KEEP | NO |
| `indicator.field_level` | Рівень поля | INDICATOR | harvest | Довгостроковий рівень відносної продуктивності | index | field | history | — | level | KEEP | NO |
| `indicator.field_stability` | Стабільність поля | INDICATOR | harvest | Сталість результату між сезонами | CV / dispersion | field | history | — | stability | KEEP | NO |
| `indicator.type_crop_effect` | Ефект «тип поля × культура» | INDICATOR | harvest | Розмір статистичного ефекту взаємодії | log-effect / % | field_type×crop | history | — | нове | KEEP | basis only |
| `signal.type_crop_interaction` | Сигнал залежності культури від типу поля | SIGNAL | harvest, rotation | Реакція культури залежить від типу поля | ефект + перевірка | field_type×crop | history + permutation | шукати механізм | нове | SIGNAL_ONLY | NO |
| `indicator.field_weather_sensitivity_slope` | Нахил реакції поля на водозабезпечення | INDICATOR | weather, water | Наскільки відхилення поля йде слідом за водозабезпеченням року | slope | field | history + water balance | — | нове | KEEP | basis only |
| `signal.weather_sensitivity` | Реакція поля на важкі погодні роки | SIGNAL | weather | Yield-pattern response, не погодна причина | relative-yield response | field / field×crop | history + weather classification | адаптація технології | `просідання`, `pw1` | SIGNAL_ONLY | NO |
| `signal.crop_affinity` | Історична схильність поля до культури | SIGNAL | rotation | LOO-патерн культури на полі | Δ relative yield, % | field×crop | history; ≥ seasons rule | crop placement | `affinity` | SIGNAL_ONLY | NO |
| `signal.crop_field_mismatch` | Сигнал невідповідності культури полю | SIGNAL | rotation | Культура системно слабша за інші культури цього поля | index pattern | field×crop | C25 `невідповідність` | шукати механізм | Т1 | SIGNAL_ONLY | NO |
| `signal.crop_massif_underperformance` | Сигнал слабкої роботи культури на масиві | SIGNAL | rotation | Поле провалюється під культурою разом зі слабкістю її на масиві | index pattern | field×crop | C25 `провали_під_слабкою` | шукати механізм | Т2 | SIGNAL_ONLY | NO |

**`indicator.shared_year_effect` — окремий лок.** Він може містити погодні явища,
невиміряний загальний ефект року **і** management, який господарство однаково
змінило в конкретному році. Заборонений semantic shortcut:

```
shared year effect = weather cause
```

### 4.2. Вода, фізика ґрунту, рельєф

| canonical_id | Назва | Тип | Domain | Показник · одиниця | Grain | Дані | Дії | Legacy | Рішення | $ |
|---|---|---|---|---|---|---|---|---|---|---|
| `state.soil_texture` | Гранулометричний склад ґрунту | CONDITION/STATE | soil_physics | sand/clay fractions, textural class | zone→field | laboratory | адаптація культури/обробітку | `гранулометрія` | KEEP | NO |
| `indicator.soil_sand_fraction` | Частка піску | INDICATOR | soil_physics | % | zone→field | lab | — | sand | KEEP | NO |
| `indicator.soil_clay_fraction` | Частка глини | INDICATOR | soil_physics | % | zone→field | lab | — | clay | KEEP | NO |
| `state.soil_water_holding_capacity` | Водоутримна здатність ґрунту | CONDITION/STATE | water, soil_physics | через AWC | zone→field | Saxton & Rawls estimate | норма висіву, гібрид, обробіток | Radar A `water` | RENAME | NO |
| `indicator.awc_0_30` | Розрахунковий запас доступної води 0–30 см | INDICATOR | water | volume fraction | zone→field | Saxton & Rawls 2006 (texture + OM) | — | `water_0_30` | KEEP | NO |
| `indicator.soil_bulk_density` | Обʼємна щільність ґрунту | INDICATOR | soil_physics | г/см³ | zone→field | lab | перевірити ущільнення | physics | KEEP | NO |
| `state.soil_compaction` | Ущільнення ґрунту | CONDITION/STATE | soil_physics | потрібен прямий вимір опору | zone/field | **не виміряне**; код прямо забороняє виводити з текстури | обробіток | `s7` | KEEP · MISSING_DATA | NO |
| `state.soil_structure` | Структурний стан ґрунту | CONDITION/STATE | soil_physics | потрібні прямі структурні показники | zone/field | **не виміряне** | обробіток, рештки | `s7` | KEEP · MISSING_DATA | NO |
| `state.effective_rooting_depth` | Ефективна глибина вкорінення | CONDITION/STATE | soil_physics, water | см | zone/field | derived / not measured | обробіток, вапнування | нове | KEEP | NO |
| `state.rooting_restriction` | Обмеження кореневої зони | CONDITION/STATE | soil_physics | клас / глибина обмеження | zone/field | derived | усунення обмеження | нове | KEEP | NO |
| `state.root_zone_aeration` | Аерація кореневої зони | CONDITION/STATE | soil_physics, water | частка пор, зайнятих повітрям | zone/field | derived | дренаж, обробіток | нове | KEEP | NO |
| `state.soil_drainage_capacity` | Дренажна здатність ґрунту | CONDITION/STATE | water, soil_physics | клас дренажу | zone/field | derived / DEM + texture | меліорація | нове | KEEP | NO |
| `state.field_relief` | Рельєф поля | CONDITION/STATE | soil_physics, water | derived DEM metrics | field / raster | DEM | напрям обробітку, зонування | Radar A `relief` | KEEP | NO |
| `indicator.field_slope` | Схил | INDICATOR | soil_physics | degrees | raster→field | DEM | — | `схил_град` | KEEP | NO |
| `indicator.depression_share` | Частка западин | INDICATOR | water | fraction / % | field | DEM | — | `западин_частка_площі` | KEEP | NO |
| `indicator.elevation_range` | Перепад висот | INDICATOR | soil_physics | m | field | DEM | — | `перепад_м` | KEEP | NO |
| `indicator.aspect` | Експозиція схилу | INDICATOR | soil_physics | class / degree | raster→field | DEM | — | `експозиція` | KEEP | NO |
| `indicator.topographic_wetness` | Топографічний індекс зволоження | INDICATOR | water | TWI, unitless | raster | `water.py` | зонування | `індекс_зволоження` | KEEP | NO |
| `indicator.flow_accumulation` | Водозбірна площа | INDICATOR | water | m² | raster | `water.py`, D8 | зонування | `водозбір` | KEEP | NO |
| `indicator.curvature` | Кривина рельєфу | INDICATOR | soil_physics | derived curvature | raster | `water.py` | зонування | `кривина` | KEEP | NO |
| `state.within_field_soil_heterogeneity` | Внутрішньопольова неоднорідність ґрунту | CONDITION/STATE | soil_chemistry | через SD / CV | field | ≥2 sampled zones | variable rate, відбір | `zone_uniformity` | RENAME | NO |
| `indicator.zone_variability` | Варіація між зонами | INDICATOR | soil_chemistry | SD / CV з ваговим по площі | field | RA; ≥2 zones | — | Radar A atoms | KEEP | NO |

**Жорстка межа:**

```
bulk density ≠ measured compaction
```

Current code правильно визнає, що ущільнення зараз не виміряне.
`state.soil_compaction` **не видаляється**; для АІК він стоїть як
`COVERAGE=MISSING_DATA`, `FINDING_STATE=UNKNOWN`.

Radar A `physics` — **не canonical entity**, це presentation score з піску та
обʼємної щільності.

### 4.3. Хімія ґрунту й живлення

| canonical_id | Назва | Тип | Domain | Показник | Grain | Дані | Дії | Legacy | Рішення | $ |
|---|---|---|---|---|---|---|---|---|---|---|
| `state.soil_acidity` | Кислотний стан ґрунту | CONDITION/STATE | soil_chemistry, nutrition, rooting | pH indicators | zone→field | lab | вапнування | `acidity`, Ґ1 | MERGE | NO |
| `indicator.ph_kcl` | pH KCl | INDICATOR | soil_chemistry | pH | zone→field | lab | — | `pH_KCl` | KEEP | NO |
| `indicator.ph_h2o` | pH H₂O | INDICATOR | soil_chemistry | pH | zone→field | lab | — | `pH_H2O` | KEEP | NO |
| `indicator.buffer_ph` | Буферний pH | INDICATOR | soil_chemistry | pH | zone | lab | — | `pH_буф` | KEEP | NO |
| `cause.soil_acidity_constraint` | Обмеження росту через кислотне середовище | CAUSE | soil_chemistry, nutrition | стан + evidence | field×crop | mechanism + evidence layer | вапнування | текст механізму Ґ1 | SPLIT from pH | Block 3 eligible |
| `state.soil_cec` | Ємність катіонного обміну | CONDITION/STATE | soil_chemistry | CEC | zone→field | lab | стратегія живлення | буферність | KEEP | NO |
| `indicator.cec` | Показник ЄКО | INDICATOR | soil_chemistry | lab CEC unit | zone→field | lab | — | `ЄКО` | KEEP | NO |
| `state.soil_organic_matter` | Стан органічної речовини | CONDITION/STATE | soil_chemistry, soil_physics | OM % | zone→field | lab | рештки, обробіток | `органіка` | RENAME | NO |
| `indicator.organic_matter` | Органічна речовина | INDICATOR | soil_chemistry | % | zone→field | lab | — | `орг_речовина` | KEEP | NO |
| `state.soil_phosphorus_supply` | Забезпеченість ґрунту фосфором | CONDITION/STATE | nutrition | P + rule | zone→field | lab | корекція P | P low | RENAME | NO |
| `indicator.soil_phosphorus` | Рухомий фосфор | INDICATOR | nutrition | mg/kg, method-aware | zone→field | Bray / Olsen → Bray | — | `P` | KEEP | NO |
| `cause.phosphorus_limitation` | Обмеження живлення фосфором | CAUSE | nutrition | стан + evidence | field×crop | evidence layer | корекція P, вапнування | Ґ3 | SPLIT | Block 3 eligible |
| `state.soil_potassium_supply` | Забезпеченість ґрунту калієм | CONDITION/STATE | nutrition | K + rule | zone→field | lab | корекція K | K low | RENAME | NO |
| `indicator.soil_potassium` | Обмінний калій | INDICATOR | nutrition | mg/kg | zone→field | lab | — | `K` | KEEP | NO |
| `cause.potassium_limitation` | Обмеження живлення калієм | CAUSE | nutrition, water | стан + evidence | field×crop | evidence layer | корекція K | Ґ4 | SPLIT | Block 3 eligible |
| `state.soil_magnesium_supply` | Забезпеченість ґрунту магнієм | CONDITION/STATE | nutrition | Mg + rule | zone→field | lab | корекція Mg | Ґ5, `s5` | KEEP | NO |
| `indicator.soil_magnesium` | Обмінний магній | INDICATOR | nutrition | mg/kg | zone→field | lab | — | `Mg` | KEEP | NO |
| `cause.magnesium_limitation` | Обмеження живлення магнієм | CAUSE | nutrition | стан + evidence | field×crop | evidence required | корекція Mg | Ґ5 | SPLIT | Block 3 eligible |
| `state.soil_sulfur_supply` | Забезпеченість ґрунту сіркою | CONDITION/STATE | nutrition | S + rule | zone→field | lab | корекція S | S low | KEEP | NO |
| `indicator.soil_sulfur` | Доступна сірка | INDICATOR | nutrition | mg/kg | zone→field | lab | — | `S` | KEEP | NO |
| `cause.sulfur_limitation` | Обмеження живлення сіркою | CAUSE | nutrition | стан + evidence | field×crop | evidence layer | корекція S | Ґ6 | SPLIT | Block 3 eligible |
| `state.soil_salinity` | Засоленість ґрунту | CONDITION/STATE | soil_chemistry | EC / солі | zone→field | lab | меліорація | `засоленість` | KEEP | NO |
| `state.soil_sodicity` | Солонцюватість ґрунту | CONDITION/STATE | soil_chemistry, soil_physics | ESP | zone→field | lab | гіпсування | ESP | KEEP | NO |
| `cause.salt_osmotic_stress` | Осмотичний стрес від солей | CAUSE | soil_chemistry, water | стан + evidence | field×crop | evidence layer | меліорація | немає | KEEP | Block 3 eligible |
| `cause.sodicity_structure_degradation` | Деградація структури через натрій | CAUSE | soil_physics | стан + evidence | field | evidence layer | гіпсування | немає | KEEP | Block 3 eligible |

### 4.4. Азот · окремий лок

`Г2 · N · «Азот не за фоном поля»` сьогодні **помилково живе як legacy ґрунтовий
механізм**. Він **не лишається Cause**.

Розведення:

| canonical_id | Назва | Тип | Domain |
|---|---|---|---|
| `indicator.nitrogen_rate` | Норма внесення азоту | INDICATOR | nutrition |
| `indicator.nitrogen_rate_reference` | Еталонна норма азоту | INDICATOR | nutrition |
| `indicator.nitrogen_overspend` | Перевитрата азоту понад еталон | INDICATOR | nutrition, economics |
| `practice.fertilizer_application` | Фактичне внесення добрив | PRACTICE/OBSERVED | nutrition |
| `violation.nitrogen_rate_rule` | Вихід норми N за прийняте правило | PRACTICE/VIOLATION | nutrition |

Окремо заводиться справжній агрономічний слот:

| canonical_id | Назва | Тип |
|---|---|---|
| `state.crop_nitrogen_status` | Азотний стан посіву | CONDITION/STATE |
| `cause.nitrogen_limitation` | Обмеження живлення азотом | CAUSE |

**Критично:**

```
Г2 ≠ cause.nitrogen_limitation
```

Current Г2 — це передусім «фактична норма N проти очікуваної здатності поля цю
норму відпрацювати», а не стан азотного живлення рослини.

Правило Власника по азоту читати в `docs/звіт/АЗОТ_ПРАВИЛО.md`. **Не рахувати N
за виносом. Не вигадувати число мінералізації.**

### 4.5. Додаткові наявні ґрунтові показники

Для всіх: `semantic_type = INDICATOR`, domain `soil_chemistry`, grain
`zone → optional field aggregation`, money owner `NO`, decision `KEEP`.
**Вони не стають Cause лише тому, що виміряні.**

```
indicator.soil_nitrate_n          indicator.soil_calcium
indicator.soil_sodium             indicator.soil_boron
indicator.soil_zinc               indicator.soil_manganese
indicator.soil_copper             indicator.soil_iron
indicator.soil_salinity           indicator.base_saturation
indicator.exchangeable_sodium_percentage
indicator.ca_saturation           indicator.mg_saturation
indicator.k_saturation            indicator.h_saturation
```

### 4.6. Погода, фенологія, експозиції

| canonical_id | Назва | Тип | Domain | Показник | Grain | Рішення |
|---|---|---|---|---|---|---|
| `indicator.precipitation` | Опади | INDICATOR | weather | mm | station×day → field×phase | KEEP |
| `indicator.et0` | Еталонна евапотранспірація | INDICATOR | weather, water | mm | day / phase | KEEP |
| `indicator.climatic_water_balance` | Кліматичний водний баланс | INDICATOR | water | mm | period | KEEP |
| `indicator.soil_temperature_at_sowing` | Температура ґрунту на сівбі | INDICATOR | weather, sowing | °C | field×crop×year | KEEP |
| `indicator.critical_phase_precipitation` | Опади у критичну фазу | INDICATOR | weather | mm | field×crop×year×phase | KEEP |
| `indicator.crop_water_supply_ratio` | Забезпечення потреби культури водою | INDICATOR | water | ratio | field×crop×year×phase | KEEP |
| `indicator.dry_spell_length` | Тривалість сухого проміжку | INDICATOR | weather | days | field×year×phase | KEEP |
| `indicator.hot_day_count` | Кількість спекотних діб | INDICATOR | weather | days | field×crop×year×phase | KEEP |
| `indicator.solar_radiation` | Сонячна радіація | INDICATOR | weather | МДж/м² | day / phase | KEEP |
| `indicator.vapor_pressure_deficit` | Дефіцит тиску водяної пари | INDICATOR | weather, water | кПа | day / phase | KEEP |
| `indicator.soil_moisture` | Вологість ґрунту | INDICATOR | water | m³/m³ | day, шар | KEEP |
| `indicator.thermal_time` | Сума ефективних температур | INDICATOR | phenology | °C·діб | field×crop×year | KEEP |
| `indicator.emergence_date` | Дата сходів | INDICATOR | crop_establishment | date | field×crop×year | KEEP |
| `indicator.maturity_date` | Дата достигання | INDICATOR | phenology | date | field×crop×year | KEEP |
| `state.crop_development_stage` | Фаза розвитку культури | CONDITION/STATE | phenology | стадія | field×crop×year×phase | KEEP |

**Фенологічна фаза є context / grain для exposure і cause.** Не створювати одну
generic Cause «посуха» без можливості phase context: `water deficit × flowering`,
`heat × grain filling`, `frost × emergence` — різні речі.

Поточний поріг «спека 30 °C» є **display threshold**, а не валідований поріг фази
культури.

### 4.7. Погодні експозиції

```
exposure.cold_soil_at_sowing              exposure.dry_start
exposure.critical_phase_low_precipitation exposure.critical_phase_water_deficit
exposure.irregular_precipitation          exposure.critical_phase_heat
exposure.high_vpd                         exposure.low_solar_radiation
exposure.frost                            exposure.waterlogging
```

Усі: `CONDITION/EXPOSURE`, grain `field×crop×year×phase`, money owner `NO`.

### 4.8. Погодні й водні причини

| canonical_id | Назва | Тип |
|---|---|---|
| `cause.cold_emergence_delay` | Затримка та нерівномірність сходів через холод | CAUSE |
| `cause.seedbed_moisture_limitation` | Обмеження проростання вологою посівного шару | CAUSE |
| `cause.water_stress` | Фізіологічний водний стрес культури | CAUSE |
| `cause.root_hypoxia` | Кисневе голодування кореня | CAUSE |

**Causal separation, яку не можна злипати:**

```
low rainfall ≠ water deficit ≠ water stress
waterlogging ≠ drought
```

Каскад перезволоження:

```
relief / drainage / saturation
→ waterlogging exposure
→ oxygen deficit
→ root hypoxia
→ reduced uptake / growth
```

Каскад води:

```
soil water-holding state
→ weather / phase exposure
→ water deficit
→ physiological water stress
→ yield result
```

### 4.9. Сівозміна й попередник

```
practice.crop_sequence          practice.predecessor
practice.crop_placement

indicator.crop_return_interval  violation.crop_return_interval
indicator.consecutive_crop_years violation.consecutive_same_crop

violation.rotation_diversity_rule
violation.predecessor_rule

cause.rotation_biological_pressure
```

`cause.rotation_biological_pressure` — накопичення біологічного тиску через
коротку ротацію: короткий host break дозволяє наростити специфічні патогени й
шкідників. Domain `rotation`, `biotic_stress`. Block 3 eligible.

**Т1 і Т2 сюди не входять як violations.** Вони лишаються SIGNAL, бо правило там
виведене з yield pattern, а не з незалежного агрономічного обмеження.

### 4.10. Живлення як практика

```
practice.fertilizer_application
indicator.nitrogen_rate            indicator.nitrogen_rate_reference
indicator.nitrogen_overspend       violation.nitrogen_rate_rule

indicator.phosphorus_balance       indicator.potassium_balance
signal.nutrient_balance_at_low_supply

practice.liming                    violation.liming_omission
indicator.lime_requirement         indicator.liming_product_rate
```

**Відʼємний баланс P₂O₅ / K₂O не є Cause.** Це `INDICATOR`. Гроші пізніше може
отримати `cause.phosphorus_limitation` або `cause.potassium_limitation`, а не саме
число балансу.

### 4.11. Захист і біотичний тиск

```
practice.protection_application     practice.protection_timing
indicator.moa_streak_length         indicator.same_moa_applications_per_season
violation.moa_rotation_rule         violation.protection_timing_rule
cause.resistance_selection_pressure
exposure.herbicide_carryover        cause.herbicide_carryover_phytotoxicity
signal.protection_load_outlier

indicator.scouting_observation
exposure.weed_pressure   exposure.disease_pressure   exposure.insect_pressure
cause.weed_competition   cause.disease_damage        cause.insect_damage
state.pest_resistance
```

**Лок:**

```
MOA repetition → resistance selection pressure

but

MOA repetition ≠ confirmed resistance
                ≠ protection failure
                ≠ yield loss
```

Інтенсивність фунгіцидної програми зараз **не можна** канонічно назвати
«надмірною» або «недостатньою»: скаутингу немає, і код правильно повертає
`not calculable`.

### 4.12. Обробіток

```
practice.tillage_system
indicator.ploughing_share
violation.frequent_inversion_tillage
cause.inversion_tillage_structure_degradation
```

`оранка_на_легкому` **не є новою Cause**. Це conjunction:

```
state.soil_texture + practice.tillage_system + explicit rule
```

### 4.13. Сівба, гібрид, формування посіву

```
practice.sowing_date        violation.sowing_window_rule
practice.seeding_rate       violation.seeding_rate_rule
practice.hybrid_selection   indicator.hybrid_maturity_group
practice.row_spacing        practice.seeding_depth

indicator.established_plant_population
indicator.emergence_uniformity
signal.poor_establishment
```

**Сівба розведена на шість різних сутностей:**

```
дата сівби           = PRACTICE
температура ґрунту   = INDICATOR
холодний старт       = EXPOSURE
сухий старт          = EXPOSURE
вихід за вікно       = VIOLATION
норма висіву         = PRACTICE
вихід норми за правило = VIOLATION
```

**Poor establishment — SIGNAL / result pattern, не Cause.** Можливі upstream
причини: холодний старт, сухий старт, глибина заробки, ущільнення, кірка,
біотичне пошкодження, якість насіння. Не вигадувати їхній finding без даних.

`indicator.hybrid_maturity_group` — у поточному журналі є назви гібридів, але
**немає груп ФАО**: `COVERAGE=MISSING_DATA`.

---

## 5. ACTION REGISTRY

Усі: `semantic_type = ACTION`, historical causal loss money owner = **NO**.

```
action.adjust_rotation          action.place_crop
action.adjust_sowing_date       action.adjust_seeding_rate
action.select_hybrid            action.liming
action.correct_phosphorus       action.correct_potassium
action.correct_magnesium        action.correct_sulfur
action.adjust_nitrogen_rate     action.rotate_moa
action.avoid_carryover_conflict action.adjust_protection_program
action.adjust_tillage_system    action.residue_management
action.soil_sampling
```

Action може мати `cost`, `expected benefit`, `ROI`, `payback`. Але:

```
ACTION_COST ≠ HISTORICAL LOSS ATTRIBUTION
```

---

## 6. LEGACY CROSSWALK · УСІ 19 МЕХАНІЗМІВ

Фактичний source: `app/core/механізми.py`. **Реєстр містить 19 записів, не 17.**

| # | legacy | canonical | Decision |
|---|---|---|---|
| 1 | `П1` · `холодний_старт` | `exposure.cold_soil_at_sowing` → `cause.cold_emergence_delay` | **SPLIT** |
| 2 | `П2` · `сухий_старт` | `exposure.dry_start` → `cause.seedbed_moisture_limitation` | **SPLIT** |
| 3 | `П3` · `посуха_в_критичну` | `exposure.critical_phase_water_deficit` → `cause.water_stress` | **SPLIT** |
| 4 | `П4` · `мало_опадів_у_критичну` | `exposure.critical_phase_low_precipitation` | **RENAME** |
| 5 | `П5` · `опади_нерівно` | `exposure.irregular_precipitation` → possible `cause.water_stress` | **SPLIT** |
| 6 | `Т1` · `невідповідність` | `signal.crop_field_mismatch` | **SIGNAL_ONLY** |
| 7 | `Т2` · `провали_під_слабкою` | `signal.crop_massif_underperformance` | **SIGNAL_ONLY** |
| 8 | `Т3` · `монокультура_3` | `indicator.consecutive_crop_years` → `violation.consecutive_same_crop` → `cause.rotation_biological_pressure` | **SPLIT** |
| 9 | `Т4` · `соняшник_повернення` | `indicator.crop_return_interval` → `violation.crop_return_interval` → `cause.rotation_biological_pressure` | **SPLIT** |
| 10 | `Т5` · `баланс_відємний` | `indicator.phosphorus_balance` + `indicator.potassium_balance` | **SPLIT** |
| 11 | `Т6` · `тріазоли_за_сезон` | `indicator.same_moa_applications_per_season` → `violation.moa_rotation_rule` → `cause.resistance_selection_pressure` | **SPLIT** |
| 12 | `Т7` · `оранка_3` | `indicator.ploughing_share` → `violation.frequent_inversion_tillage` → `cause.inversion_tillage_structure_degradation` | **SPLIT** |
| 13 | `Г1` · `pH` | `indicator.ph_kcl` / `indicator.ph_h2o` / `indicator.buffer_ph` → `state.soil_acidity` → `cause.soil_acidity_constraint` | **SPLIT** |
| 14 | `Г2` · `N` · «Азот не за фоном поля» | `indicator.nitrogen_rate` + `indicator.nitrogen_rate_reference` + `indicator.nitrogen_overspend` + `practice.fertilizer_application` + `violation.nitrogen_rate_rule` | **SPLIT** · legacy cause-role **RETIRE** · **DO NOT map directly to `cause.nitrogen_limitation`** |
| 15 | `Г3` · `P` | `indicator.soil_phosphorus` → `state.soil_phosphorus_supply` → `cause.phosphorus_limitation` | **SPLIT** |
| 16 | `Г4` · `K` | `indicator.soil_potassium` → `state.soil_potassium_supply` → `cause.potassium_limitation` | **SPLIT** |
| 17 | `Г5` · `Mg` | `indicator.soil_magnesium` → `state.soil_magnesium_supply` → `cause.magnesium_limitation` | **SPLIT** |
| 18 | `Г6` · `S` | `indicator.soil_sulfur` → `state.soil_sulfur_supply` → `cause.sulfur_limitation` | **SPLIT** |
| 19 | `Г7` · `органіка` | `indicator.organic_matter` → `state.soil_organic_matter` → downstream water / structure cascades | **SPLIT** |

```
19 legacy rows · 19/19 accounted for · 0 lost
```

**Висновок:** після контракту список механізмів **не може лишатися списком CAUSE**.

### 6.1. Старі позиційні коди

`П1…П5`, `Т1…Т7`, `Г1…Г7` можуть лишатися legacy display codes, але:

```
P / T / G positional code ≠ canonical identity
```

Decision: **PRESENTATION_ONLY / LEGACY_ID**. Канонічний ID не змінюється, якщо
порядок списку зміниться.

---

## 7. SCREEN 03 · 25 КРИТЕРІЇВ

Фактичний source: `pipeline/params/criteria_03.json` — **25 записів**.

| criterion | canonical target | Decision |
|---|---|---|
| `гранулометрія` | `state.soil_texture` + sand/clay indicators | SPLIT |
| `органіка` | `indicator.organic_matter` + `state.soil_organic_matter` | SPLIT |
| `ЄКО` | `indicator.cec` + `state.soil_cec` | SPLIT |
| `просідання` | `signal.weather_sensitivity` | SIGNAL_ONLY |
| `pH` | pH indicators + `state.soil_acidity` | SPLIT |
| `P` | `indicator.soil_phosphorus` + `state.soil_phosphorus_supply` | SPLIT |
| `K` | `indicator.soil_potassium` + `state.soil_potassium_supply` | SPLIT |
| `Mg` | `indicator.soil_magnesium` + `state.soil_magnesium_supply` | SPLIT |
| `S` | `indicator.soil_sulfur` + `state.soil_sulfur_supply` | SPLIT |
| `провали_під_слабкою` | `signal.crop_massif_underperformance` | SIGNAL_ONLY |
| `невідповідність` | `signal.crop_field_mismatch` | SIGNAL_ONLY |
| `соняшник_повернення` | `violation.crop_return_interval` | RENAME |
| `монокультура_3` | `violation.consecutive_same_crop` | RENAME |
| `тріазоли_років` | `indicator.moa_streak_length` | MERGE |
| `тіофанат_років` | `indicator.moa_streak_length` | MERGE |
| `стробілурини_років` | `indicator.moa_streak_length` | MERGE |
| `accase_років` | `indicator.moa_streak_length` | MERGE |
| `als_років` | `indicator.moa_streak_length` | MERGE |
| `тріазоли_за_сезон` | `indicator.same_moa_applications_per_season` + `violation.moa_rotation_rule` | SPLIT |
| `післядія` | `exposure.herbicide_carryover` + `cause.herbicide_carryover_phytotoxicity` | SPLIT |
| `баланс_відємний` | `indicator.phosphorus_balance` + `indicator.potassium_balance` | SPLIT |
| `баланс_при_низькому` | `signal.nutrient_balance_at_low_supply` | SIGNAL_ONLY |
| `фао` | `indicator.hybrid_maturity_group` | RENAME |
| `оранка_3` | `indicator.ploughing_share` + `violation.frequent_inversion_tillage` | SPLIT |
| `оранка_на_легкому` | `state.soil_texture` + `practice.tillage_system` + explicit rule | SPLIT |

`criterion` лишається **detection / calculation rule**, а не canonical entity.

---

## 8. RADAR A · 7 ОСЕЙ · PRESENTATION_ONLY

| axis | canonical truth underneath |
|---|---|
| `water` | `state.soil_water_holding_capacity` + `indicator.awc_0_30` |
| `physics` | `state.soil_texture` + sand/clay + `indicator.soil_bulk_density` + слоти `state.soil_structure` / `state.soil_compaction` |
| `acidity` | `state.soil_acidity` + pH indicators |
| `limiting_elements` | P/K/Mg/S states + indicators + CEC context |
| `organic_matter` | `state.soil_organic_matter` + `indicator.organic_matter` |
| `relief` | `state.field_relief` + DEM indicators |
| `zone_uniformity` | `state.within_field_soil_heterogeneity` + `indicator.zone_variability` |

Старе `буферність` як вісь: **SPLIT / RETIRE AS AXIS** — water-holding → водний
стан; CEC → контекст утримання елементів; bulk density → фізичний показник.

---

## 9. RADAR B · 5 ОСЕЙ · PRESENTATION_ONLY

| axis | canonical truth |
|---|---|
| `rotation` | crop sequence, predecessor, return interval, violations |
| `nutrition` | стани елементів + практики внесення й вапнування |
| `protection` | практика обробок + MOA indicators / violations + carryover + біотичні слоти |
| `tillage` | практика обробітку + фізичні наслідки |
| `sowing` | дата / норма / гібрид / формування посіву |

---

## 10. SCREEN 04 · 21 LEVER

Фактичний source: `app/core/фактор_поля/params/priority_04.json` → `levers`,
**21 запис**: `w1–w5`, `s1–s8`, `t1–t8`. Жоден не загублено.

| lever | canonical | Decision |
|---|---|---|
| `w1` | `action.adjust_tillage_system` | ACTION_ONLY |
| `w2` | `action.adjust_seeding_rate` | ACTION_ONLY |
| `w3` | `action.select_hybrid` | ACTION_ONLY |
| `w4` | `action.place_crop` | ACTION_ONLY |
| `w5` | `action.adjust_sowing_date` | ACTION_ONLY |
| `s1` | `action.liming` | ACTION_ONLY |
| `s2` | `state.soil_potassium_supply` + `action.correct_potassium` | SPLIT |
| `s3` | `state.soil_phosphorus_supply` + acidity dependency + `action.correct_phosphorus` | SPLIT |
| `s4` | `state.soil_sulfur_supply` + `action.correct_sulfur` | SPLIT |
| `s5` | `state.soil_magnesium_supply` + `action.correct_magnesium` | SPLIT |
| `s6` | `state.soil_organic_matter` + `action.residue_management` / `action.adjust_tillage_system` | SPLIT |
| `s7` | `state.soil_structure` + `state.soil_compaction` + operation context | SPLIT |
| `s8` | `action.soil_sampling` | ACTION_ONLY |
| `t1` | `action.place_crop` | ACTION_ONLY |
| `t2` | `action.adjust_rotation` | ACTION_ONLY |
| `t3` | `action.adjust_protection_program` | ACTION_ONLY · недостатньо скаутингу |
| `t4` | `action.rotate_moa` | ACTION_ONLY |
| `t5` | `exposure.herbicide_carryover` + `action.avoid_carryover_conflict` | SPLIT |
| `t6` | — | **RETIRE** як самостійна підстава дози за виносом |
| `t7` | `action.select_hybrid` | MERGE with `w3` |
| `t8` | `action.adjust_tillage_system` | MERGE with `w1` |

---

## 11. SCREEN 04 · 18 PROBLEMS

Фактичний source: `priority_04.json` → `problems`, **18 записів**:
`pw1`, `pw0`, `ps0–ps6`, `pt1–pt9`.

| problem | canonical | Decision |
|---|---|---|
| `pw1` | `signal.weather_sensitivity` | SIGNAL_ONLY |
| `pw0` | `state.soil_texture` + evidence | PRESENTATION_ONLY |
| `ps0` | `COVERAGE=MISSING_DATA` + `action.soil_sampling` | **RETIRE AS ENTITY** |
| `ps1` | `state.soil_acidity` | RENAME |
| `ps2` | `state.soil_phosphorus_supply` | RENAME |
| `ps3` | `state.soil_potassium_supply` | RENAME |
| `ps4` | `state.soil_sulfur_supply` | RENAME |
| `ps5` | `state.soil_magnesium_supply` | RENAME |
| `ps6` | `state.soil_organic_matter` | RENAME |
| `pt1` | `indicator.consecutive_crop_years` + `violation.consecutive_same_crop` | RENAME |
| `pt2` | `violation.crop_return_interval` | RENAME |
| `pt3` | `violation.rotation_diversity_rule` | RENAME |
| `pt4` | `violation.frequent_inversion_tillage` | RENAME |
| `pt5` | `violation.moa_rotation_rule` | MERGE |
| `pt6` | `violation.moa_rotation_rule` | MERGE |
| `pt7` | `violation.moa_rotation_rule` | MERGE |
| `pt8` | `exposure.herbicide_carryover` | RENAME |
| `pt9` | `indicator.phosphorus_balance` + `indicator.potassium_balance` | SPLIT |

**Правила класифікації problems:**

```
«ґрунт не виміряно»        → COVERAGE state, не агрономічна сутність
soil low / high            → CONDITION/STATE
practice проти явного правила → VIOLATION
yield pattern              → SIGNAL
```

Низький K/P/Mg/S **не є технологічним косяком** — поточний код це вже виконує:
«косяк — це те, що ЗРОБИЛИ, а не те, що в ґрунті».

---

## 12. SCREEN 04 · 15 TOOLS

Фактичний source: `priority_04.json` → `tools`, **15 записів**.

| tool | canonical | Decision |
|---|---|---|
| `x_seed` | `action.adjust_seeding_rate` | ACTION_ONLY |
| `x_hyb` | `action.select_hybrid` | ACTION_ONLY |
| `x_win` | `action.adjust_sowing_date` + `action.place_crop` | **SPLIT** |
| `x_lime` | `action.liming` | ACTION_ONLY |
| `x_K` | `state.soil_potassium_supply` + `action.correct_potassium` | SPLIT |
| `x_P` | `state.soil_phosphorus_supply` + `action.correct_phosphorus` | SPLIT |
| `x_SMg` | Mg state/action + S state/action | **SPLIT** |
| `x_om` | `state.soil_organic_matter` + tillage / residue actions | SPLIT |
| `x_lab` | `action.soil_sampling` | ACTION_ONLY |
| `x_rot` | `action.adjust_rotation` + `action.place_crop` | SPLIT |
| `x_till` | `action.adjust_tillage_system` | ACTION_ONLY |
| `x_fung` | `action.adjust_protection_program` | ACTION_ONLY · даних недостатньо |
| `x_herb` | `exposure.herbicide_carryover` + `action.avoid_carryover_conflict` | SPLIT |
| `x_rem` | — | **RETIRE** як окрема dose rationale |
| `x_moa` | `action.rotate_moa` | ACTION_ONLY |

**Два локи, які випливають із Semantic Contract і не є Owner Open Question:**

```
x_win  → SPLIT, бо crop placement ≠ sowing timing
x_SMg  → SPLIT, бо Mg ≠ S
```

---

## 13. CAUSAL CASCADE REGISTER

Це **не правила грошей**. Це реєстр місць, де Block 3 ризикує двічі порахувати
одну втрату.

```
organic matter → water holding → water deficit → water stress → yield
texture → water holding → water deficit → water stress
relief → runoff / redistribution → local water availability → water stress
relief / drainage → waterlogging → root hypoxia → yield
acidity → root restriction / Al stress → nutrient availability → yield
CEC → nutrient retention → nutrient supply → limitation
short crop return → biological pressure → damage → yield
MOA repetition → selection pressure → resistance → protection failure → yield
herbicide use → carryover exposure → phytotoxicity → yield
tillage → structure / OM → rooting / water constraint → yield
sowing timing → temperature / moisture exposure → emergence mechanism → yield
```

**Causal edge does not give every node independent right to the full same loss.**
Block 3 вирішить money allocation.

---

## 14. STANDARD STARTER SET

Для кожного нового господарства канонічний набір існує **з першого дня**.
**Data coverage не визначає existence entity.**

Метадані відсутності:

```
немає вимірювання      → COVERAGE=MISSING_DATA · FINDING_STATE=UNKNOWN · reason=not measured
inputs incomplete      → COVERAGE=MISSING_DATA · FINDING_STATE=UNKNOWN · reason=not calculable
замало observations    → COVERAGE=COVERED     · FINDING_STATE=UNKNOWN · reason=insufficient evidence
нерелевантно контексту → NOT_APPLICABLE
```

```
NEVER:  missing = zero
NEVER:  missing = absent
```

### Продуктивність і діагностика

```
indicator.yield                  indicator.relative_yield
indicator.field_level            indicator.field_stability
indicator.type_crop_effect       signal.type_crop_interaction
indicator.field_weather_sensitivity_slope
signal.weather_sensitivity       signal.crop_affinity
signal.crop_field_mismatch       signal.crop_massif_underperformance
```

### Ґрунт і природа поля

```
state.soil_texture               state.soil_water_holding_capacity
state.soil_structure             state.soil_compaction
state.effective_rooting_depth    state.rooting_restriction
state.root_zone_aeration         state.soil_drainage_capacity
state.soil_acidity               state.soil_cec
state.soil_organic_matter
state.soil_phosphorus_supply     state.soil_potassium_supply
state.soil_magnesium_supply      state.soil_sulfur_supply
state.soil_salinity              state.soil_sodicity
state.field_relief               state.within_field_soil_heterogeneity
```

### Погода й фенологія

```
state.crop_development_stage     indicator.thermal_time
exposure.cold_soil_at_sowing     exposure.dry_start
exposure.critical_phase_low_precipitation
exposure.critical_phase_water_deficit
exposure.irregular_precipitation exposure.critical_phase_heat
exposure.high_vpd                exposure.low_solar_radiation
exposure.frost                   exposure.waterlogging
```

### Формування посіву

```
indicator.established_plant_population
indicator.emergence_uniformity
signal.poor_establishment
```

### Практики

```
practice.crop_sequence     practice.predecessor      practice.crop_placement
practice.sowing_date       practice.seeding_rate     practice.row_spacing
practice.seeding_depth     practice.hybrid_selection
practice.fertilizer_application  practice.liming
practice.protection_application  practice.protection_timing
practice.tillage_system
```

### Порушення правил

```
violation.crop_return_interval   violation.consecutive_same_crop
violation.rotation_diversity_rule violation.predecessor_rule
violation.sowing_window_rule     violation.seeding_rate_rule
violation.nitrogen_rate_rule     violation.liming_omission
violation.moa_rotation_rule      violation.frequent_inversion_tillage
violation.protection_timing_rule
```

### Біотичний тиск

```
indicator.scouting_observation
exposure.weed_pressure   exposure.disease_pressure   exposure.insect_pressure
state.pest_resistance
```

### Cause slots

Існують у довіднику навіть коли finding = `UNKNOWN`:

```
cause.cold_emergence_delay        cause.seedbed_moisture_limitation
cause.water_stress                cause.root_hypoxia
cause.soil_acidity_constraint     cause.phosphorus_limitation
cause.potassium_limitation        cause.magnesium_limitation
cause.sulfur_limitation           cause.nitrogen_limitation
cause.salt_osmotic_stress         cause.sodicity_structure_degradation
cause.rotation_biological_pressure
cause.resistance_selection_pressure
cause.herbicide_carryover_phytotoxicity
cause.inversion_tillage_structure_degradation
cause.weed_competition            cause.disease_damage
cause.insect_damage
```

Плюс `state.crop_nitrogen_status`.

### Фінансовий рівень

```
indicator.field_reference_level  indicator.field_loss_envelope
indicator.shared_year_effect
force.weather  force.soil  force.technology
loss.unattributed
```

Вони не залежать від того, наскільки добре господарство заповнило журнал.

---

## 15. OPEN QUESTIONS FOR OWNER

Блок 2 погоджений. Нових питань не додається. Лишаються рівно два справжні
невирішені policy items.

### D1 · Яка родина порогів визначає finding для P/K/Mg/S

> **Лишається ВІДКРИТИМ після Y4 (2026-10-07).** `Y4.5` обрав `P/K/Mg/S`
> першими чотирма механізмами (`DEC-030`), але механізм ≠ поріг finding.
> Це питання **не закрите** й потребує власного рішення Власника.

У current product одночасно живуть: лабораторна шкала, Tri-State, CEC-based bands.
Вони інколи дають різні класи на тій самій зоні, особливо по S.

Canonical entity від цього **не змінюється**: `state.soil_sulfur_supply` лишається
тим самим. Але без рішення немає одного нормативного правила
`indicator → finding PRESENT/ABSENT`.

Це **не блокує каталог**.

### D2 · Що вважаємо систематичним порушенням строку сівби

У current `звіт_дані.py` стоїть developer rule: **від двох сезонів поза вікном →
систематичний технологічний косяк.** Коментар у коді прямо каже, що межа поставлена
розробником 27.09.2026 і чекає слова Власника.

Canonical ID уже відомий: `violation.sowing_window_rule`. Відкритий лише detection
threshold.

### Що НЕ є відкритими питаннями

```
17 чи 19 механізмів   → факт коду = 19
4 чи 6 типів поля     → canonical authority = 4
Т1 / Т2 cause чи signal → SIGNAL
чи split x_win        → так, Semantic Contract уже вирішує
чи split x_SMg        → так
еталон поля           → Owner-approved (Y4 · DEC-030 · 2026-10-07):
                        досяжний еталон field × crop × season за фактичних
                        умов сезону; modeled upper на польовій схожості;
                        калібрування господарство × культура;
                        80 % = LEGACY COMPARATOR, не канон
```

---

## 16. NOT DONE BY THIS DOCUMENT

- не змінено `app/core/механізми.py` і реєстр з 19 механізмів;
- не змінено `groups.py` і не прибрано stale шість груп із `priority_04.json`;
- не змінено Radar A / Radar B, screens, UI;
- не змінено формул, порогів, allocation, грошей;
- не мігровано жодного ID;
- не перемкнено allocation з full gap на reachable gap;
- не вирішено Block 3;
- не перераховано жодної гривні.

Наступний методологічний фронт:

```
BLOCK 3 · MONEY CONTRACT
```
