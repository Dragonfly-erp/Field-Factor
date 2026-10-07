# FIELDFACTOR · Migration Matrix Contract v1.1

Status: OWNER-APPROVED / LOCKED  
Locked: 2026-09-30 · Owner decision after independent VERIFY_ONLY  
Locked at review head: `b5f27895dcad558d5722f218b130bc52195e796b`  
File name keeps the `_DRAFT` suffix from the review branch; the content is locked.  
Date: 2026-09-30  
Implementation: NOT IMPLEMENTED  
Supersedes: попередню чернетку Block 5 v1.0 у розмові — не locked Blocks 1–4.

> **Amended 2026-10-07 by completed Y4 Owner decision (`DEC-030`).**
> The canonical envelope input is no longer
> `same-type×crop reachable gap ×80%`. The universal 80% rule is now a
> `LEGACY COMPARATOR` kept for historical reproducibility, audit and
> sensitivity comparison. The parameter-provenance requirements of this
> contract are unchanged. See
> `FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1` §9.

## 0. Норматив і зафіксований зріз

| Репозиторій | Перевірений remote `main` |
|---|---|
| Dragonfly-erp/Field-Factor | `69e38de5426043618a1d9fdd7b716e8640733b58` |
| Dragonfly-erp/Field-Factor-Report | `1ae368170a05d2666dfb494a1a79135a093e7c3e` |
| Dragonfly-erp/Field-Factor-Data | `114d19b8951a2a95d63bfdfe33d64002a035f601` |

Product main містить locked Blocks 1–4. Blob hashes: Semantic `74f87ea4d295a50bb65d2a47d6415a5c725cae6e`; Catalog `1708f07f16191b919a23a4f4584b511e01486445`; Money `204895704e31b37ebbe14ded99af4547323a21cf`; Evidence `5299465c72020e516786043501dcae49042ceb56`.

Новий Catalog Extension додається поруч, не редагує ці файли. Source freeze описує те, що перевірено, а не автоматично ухвалює legacy runtime як правильний метод. Стан локальних 12 commits збережено окремою координатою.

## 1. Результат рецензії і власної перевірки

| Пункт | Рішення цієї редакції |
|---|---|
| 12 незапушених Report commits, local HEAD `1baf0c0` | Прийняти як повідомлення CodeCode. GitHub не повернув цей commit за скороченим SHA. Повний local SHA, ancestry, count і dirty state має підтвердити локальний READ-ONLY receipt. |
| D01/D02/D12 «закриті» | Уточнити: `REPORTED_LOCAL_FIX / NOT_IN_ORIGIN / NOT_INDEPENDENTLY_VERIFIED`. Вони не CLOSED для прийнятого продукту. |
| D00 синхронізація | Додати найвищим пріоритетом. Спочатку зберегти/інвентаризувати роботу, потім окремо авторизована інтеграція; не blind push дванадцяти комітів. |
| Джерело 19/19 | Product `app/core/механізми.py::МЕХАНІЗМИ`, а не Report. Для origin Report окремо обліковуються його 17 джерельних рядків. |
| Method/parameter version | Прийняти й посилити: immutable method + effective parameter hashes, resolved authority і run manifest. Версія не є полем, що змінює identity сутності. |
| Parity для 12 commits | Прийняти як окремий integration change set. Розбіжності не оголошуються прийнятними без порівняння методів і перевірки контрактів. |
| D03–D16 «усі чинні» | Номерний діапазон у рецензії включає D12; він має описаний вище окремий стан. Статуси ведуться по debt_id, не вільними діапазонами. |
| Попереднє `OWNER QUESTIONS=NONE` | Виправити: [N2] §15 має D1 — родина порогів P/K/Mg/S, D2 — правило систематичної несвоєчасної сівби. Не перевирішувати їх у міграції. |
| MOA counts → streak | Новий перевірений BLOCK 2 CROSSWALK CONFLICT. Впровадження лише після явного прийняття AMENDMENT-CW-01. |
| Tillage count → share | Виправити за AMENDMENT-CW-02; denominator не вигадувати. |

Рецензент правий, що не можна втратити зроблене. Водночас **implementation exists locally ≠ approved method ≠ integrated source ≠ deployed result**. Імпорт 19 старих mechanisms ще не робить їх канонічними причинними сутностями.


## 2. Три незалежні статуси кожного боргу

Для кожного debt/row вести `implementation_state`, `integration_state`, `contract_compliance`. Приклад D02: reported implemented locally / not in origin / pending canonical migration. Текст «погашено» не замінює цих координат.

`VERIFIED_CLOSED` дозволений після: встановлений exact head → потрібна зміна існує → інтегрована в погоджений source → інваріанти пройдені → є посилання на receipt. Наявність патча без integration не є CLOSED.

## 3. D00 — збереження та узгодження локальної роботи

D00-A: локально READ-ONLY визначити repo path, remote, поточну branch, full HEAD, origin/main після fetch, ahead/behind, merge-base, список commits і changed paths, dirty/untracked inventory без розкриття секретів. Перевірити реально `12`, а не повторити число з рецензії. Окремо перевірити Product: там теж може бути незапушена робота; історичні числа ahead не вважати актуальними.

D00-B: для кожного pending commit відділити registry reuse, money model, field-type reference, climate grain, soil response curves, UI/output changes. Позначити: compatible / legacy-to-replace / unresolved / contract conflict. Зберегти всю роботу; не reset, не stash, не clean, не rebase і не перезаписувати local main.

D00-C: створити **план** окремої інтеграції з exact-head guard і method-difference manifest. Саме цей docs-only GO не дозволяє push/merge цих runtime commits.

D00-D: лише окремий Owner GO дозволяє інтеграцію після verify. Спосіб: true merge там, де merge погоджено; не blanket cherry-pick/squash/rebase і не force-push.

D00-E: після інтеграції зафіксувати новий погоджений triple-repo snapshot і версії input data/parameters. Це implementation baseline для Block 6, а не заміна контрактів.

**Документацію Block 5 можна завершувати з D00=PENDING. Runtime cutover не починається до розв’язання D00.** Це унеможливлює і перероблення зробленого, і безконтрольне затягування старого методу.

## 4. Authority: сутності, методи, параметри, прогін

Єдине управління семантикою живе в Product. Це не вимога скласти всі файли в один величезний JSON.

| Об’єкт | Що визначає | Що не визначає |
|---|---|---|
| Canonical entity registry | canonical_id, type, meaning, permissible dimensions, domain tags, legacy aliases, role eligibility | значення конкретного поля чи effect |
| Method registry | method_id/version, входи, grain, units, formula/algorithm reference+hash, applicability, gates, outputs | нову identity тієї самої агрономічної сутності |
| Parameter authority index | parameter_id → єдине authoring location, value/unit/scope/source/approval/version/hash | однакове число для всіх культур/фаз |
| Effective parameter set | усі реально використані значення після явних overrides; content hash | приховані UI defaults |
| Evidence claims | джерело/походження/стан/ефект конкретного твердження за Block 4 | true лише тому, що approved |
| Run manifest | точний набір code+data+method+parameter+valuation inputs | автоматичне підтвердження correctness |

Кожен незалежний semantic parameter має одного власника. Різні лабораторні/дослідні шкали можуть співіснувати з різними rule_id; це не дублікати, які слід стерти. Поки D1 не вирішено, немає тихого «одного правильного» finding.

### 4.1. Обов’язковий method record

```
method_id, method_version, implementation_ref, implementation_hash
input_contract, output_contract, units, input/output grain
applicability_rule_ref, validity_gates[], parameter_refs[]
aggregation_rule_ref, missing_policy_ref, evidence_role
```

### 4.2. Обов’язковий run manifest

```
run_id, schema_version, contract_bundle_version, catalog_release
product_commit, report_commit, data_commit, data_snapshot_hash
analysis_period, cohort_definition_ref, spatial_support_version
method_refs[] (id, version, hash)
effective_parameter_set_id, parameter_version, parameter_content_hash
valuation_basis_ref (currency, price/date/source/method)
source_effect_refs[], reference_population_ref
runtime/dependency_lock_ref; random_seed when stochastic
```

Кожен attribution record несе `run_id`, `method_id`, `method_version`, `parameter_version`, `effect_claim_id` і посилання на immutable effective parameter set. Прямі version-поля мусять збігатися з manifest. Усі derived claims також зберігають свої method/parameter refs за Block 4; це не тільки money gate.

Початковий інвентар параметрів: 80% exploitable-distance rule [N3] —
**LEGACY COMPARATOR після Y4 (`DEC-030`), не approved канонічне правило еталона**; реалізація reference/`Z90`; `МІН_ПОЛІВ_У_КОМІРЦІ`; fallback cohort; Ky; soil response curves; threshold families; sample-adequacy gates; clipping/capping/rounding; price/area/aggregation bases. Для `Z90`, мінімумів і кривих документувати фактичний local/origin source, а не вгадувати значення чи оголошувати їх approved.

### 4.3. Незмінність і відтворюваність

Та сама method/parameter version не може мовчки означати інший content hash. Змінився параметр — новий effective set / нова version. Змінилися дані — новий snapshot. Нова catalog entity сама собою не змінює loss envelope. Одночасна публікація несумісних run_id в одному звіті заборонена.

## 5. Ідентичність: нові ID не множать втрати

```
entity identity = canonical_id
claim identity = entity_id + grain + subject dimensions + time/window
                 + source/method/run context
legacy identity = repo + path + container + legacy key + source version
```

MOA/елемент/вид/подія/шар не губляться при MERGE. Один definition може мати тисячі claims. `legacy_aliases` не є глобальною мапою «P → один ID»: pH, показник P і код P у різних файлах можуть мати різні контексти.

`MERGE_DEFINITION` означає спільне визначення збережених окремих claims, не усереднення їхніх значень. `SPLIT` означає розведення ролей; виміряний pH не копіює PRESENT/causal certainty у Cause. `RETIRE` прибирає непридатну роль/авторитет, а не стирає історію або raw data.

## 6. Consumer map і мінімальний migration row

Кожен реалізаційний row мусить мати: source repo/path/ref+blob; symbol/JSON pointer; legacy ID/role; canonical target(s); dimensions; operation; transform; observed caller(s); target output path/schema; method/evidence transition; money role; dependencies; acceptance tests; migration status.

Наведені нижче source mappings визначені. **Повний перелік усіх локальних callers ще не засвідчений**: CodeCode у docs-only receipt доповнює його пошуком import/read/serializer/template/test references, включно з локальними commits. `NO_ACTIVE_CONSUMER` дозволено лише з evidence of search scope, не за припущенням. Це механічна перевірка посилань, не нова методологія.

| Група | Перевірюваний source | Target consumers / наслідок |
|---|---|---|
| M | Product app/core/механізми.py::МЕХАНІЗМИ | compatibility adapter; без власної semantic authority |
| R | Report pipeline/build_розбір_причин.py::ПРИЧИНИ на origin | звірити з local import М.ПРИЧИНИ; не реалізувати повторно |
| C | Report pipeline/params/criteria_03.json + критерії.py | build_03/build_04: typed findings, not causes |
| A/B | Product радар_а.py / радар_б.py; Report wrappers | presentation axis IDs зберегти; inputs/claims/evidence canonical |
| L/P/T | Product priority_04.json levers/problems/tools | many-to-many entity/action links; own action evidence |
| Field loss | Product фактор_господарства.py | legacy reference+reachable gap+80% → **амендовано `DEC-030`:** canonical attainable reference (field×crop×season) → non-negative physical_shortfall → base-grain canonical envelope, без універсального ×0,8 |
| Legacy 03-2 money | Report build_розбір_причин.py, local revised paths | replace non-compliant allocator; keep diagnostic contrasts |
| Planes | Product площини_поля.py; механізми.py plane tables; screen04 fields | no semantic entity/second ledger; optional display grouping only |
| Generated outputs | Report pipeline/out/*.json and consuming presentation paths | rebuild from one run manifest; no manual semantic patch |

## 7. Повна migration matrix — legacy items

У таблицях нижче стрілка/кілька target IDs означають relation/mapping, а не автоматичне створення всіх findings. Для MONEY eligibility завжди діють [N3,N4]. `s7 → action.assess_soil_structure` — нове relationship доповнення, а не тихе виправлення current runtime.

### 7.1. Product: 19 mechanisms; source of 19/19 gate

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| M01 | П1 / холодний_старт | `exposure.cold_soil_at_sowing`; `cause.cold_emergence_delay` | SPLIT · Окремо exposure та effect; температура/дата не власники грошей. |
| M02 | П2 / сухий_старт | `exposure.dry_start`; `cause.seedbed_moisture_limitation` | SPLIT · Вікно старту, spatial support і crop-year не губляться. |
| M03 | П3 / посуха_в_критичну | `exposure.critical_phase_water_deficit`; `cause.water_stress` | SPLIT · Фазова експозиція не є уже встановленим effect. |
| M04 | П4 / мало_опадів_у_критичну | `exposure.critical_phase_low_precipitation` | RENAME · Недостатні опади не є автоматично водним стресом. |
| M05 | П5 / опади_нерівно | `exposure.irregular_precipitation`; `cause.water_stress` | SPLIT · Посилання на water_stress — можливий causal path, не копія finding. |
| M06 | Т1 / невідповідність | `signal.crop_field_mismatch` | SIGNAL_ONLY · Прибрати Cause-role; діагностичний contrast зберегти. |
| M07 | Т2 / провали_під_слабкою | `signal.crop_massif_underperformance` | SIGNAL_ONLY · Не переносити стару суму в canonical causal ledger. |
| M08 | Т3 / монокультура_3 | `indicator.consecutive_crop_years`; `violation.consecutive_same_crop`; `cause.rotation_biological_pressure` | SPLIT · Виявлене порушення не доводить downstream damage. |
| M09 | Т4 / соняшник_повернення | `indicator.crop_return_interval`; `violation.crop_return_interval`; `cause.rotation_biological_pressure` | SPLIT · Crop/host context зберегти; не додавати другий повний ефект до T3. |
| M10 | Т5 / баланс_відємний | `indicator.phosphorus_balance`; `indicator.potassium_balance` | SPLIT · P та K окремо; зберегти P/P2O5 і K/K2O basis. Не добривна норма. |
| M11 | Т6 / тріазоли_за_сезон | `indicator.same_moa_applications_per_season`; `violation.moa_rotation_rule`; `cause.resistance_selection_pressure` | SPLIT · application/event/MOA dimensions; не підтверджена резистентність. |
| M12 | Т7 / оранка_3 | `indicator.ploughing_season_count`; `indicator.ploughing_share`; `violation.frequent_inversion_tillage`; `cause.inversion_tillage_structure_degradation` | SPLIT · CW-02: count і share різні; частка лише з явним denominator. |
| M13 | Г1 / pH | `indicator.ph_kcl`; `indicator.ph_h2o`; `indicator.buffer_ph`; `state.soil_acidity`; `cause.soil_acidity_constraint` | SPLIT · Метод pH KCl/H2O/buffer не взаємозамінний. |
| M14 | Г2 / N | `indicator.nitrogen_rate`; `indicator.nitrogen_rate_reference`; `indicator.nitrogen_overspend`; `practice.fertilizer_application`; `violation.nitrogen_rate_rule` | SPLIT / RETIRE_CAUSE_ROLE · Не мапити прямо в cause.nitrogen_limitation; окремий resource contour. |
| M15 | Г3 / P | `indicator.soil_phosphorus`; `state.soil_phosphorus_supply`; `cause.phosphorus_limitation` | SPLIT · Вимір/стан/ефект різні; метод аналізу і D1 не губляться. |
| M16 | Г4 / K | `indicator.soil_potassium`; `state.soil_potassium_supply`; `cause.potassium_limitation` | SPLIT · Не дублювати water-stress effect. |
| M17 | Г5 / Mg | `indicator.soil_magnesium`; `state.soil_magnesium_supply`; `cause.magnesium_limitation` | SPLIT · Слот існує незалежно від наявності у Report/origin. |
| M18 | Г6 / S | `indicator.soil_sulfur`; `state.soil_sulfur_supply`; `cause.sulfur_limitation` | SPLIT · Не прирівнювати різні threshold families. |
| M19 | Г7 / органіка | `indicator.organic_matter`; `state.soil_organic_matter` | SPLIT · Downstream water/structure cascade, а не самостійний повний OM money. |

### 7.2. Remote Report: 17 окремо облікованих rows

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| R01 | холодний_старт | `exposure.cold_soil_at_sowing`; `cause.cold_emergence_delay` | SPLIT · Окремо exposure та effect; температура/дата не власники грошей. |
| R02 | сухий_старт | `exposure.dry_start`; `cause.seedbed_moisture_limitation` | SPLIT · Вікно старту, spatial support і crop-year не губляться. |
| R03 | посуха_в_критичну | `exposure.critical_phase_water_deficit`; `cause.water_stress` | SPLIT · Фазова експозиція не є уже встановленим effect. |
| R04 | мало_опадів_у_критичну | `exposure.critical_phase_low_precipitation` | RENAME · Недостатні опади не є автоматично водним стресом. |
| R05 | опади_нерівно | `exposure.irregular_precipitation`; `cause.water_stress` | SPLIT · Посилання на water_stress — можливий causal path, не копія finding. |
| R06 | невідповідність | `signal.crop_field_mismatch` | SIGNAL_ONLY · Прибрати Cause-role; діагностичний contrast зберегти. |
| R07 | провали_під_слабкою | `signal.crop_massif_underperformance` | SIGNAL_ONLY · Не переносити стару суму в canonical causal ledger. |
| R08 | монокультура_3 | `indicator.consecutive_crop_years`; `violation.consecutive_same_crop`; `cause.rotation_biological_pressure` | SPLIT · Виявлене порушення не доводить downstream damage. |
| R09 | соняшник_повернення | `indicator.crop_return_interval`; `violation.crop_return_interval`; `cause.rotation_biological_pressure` | SPLIT · Crop/host context зберегти; не додавати другий повний ефект до T3. |
| R10 | баланс_відємний | `indicator.phosphorus_balance`; `indicator.potassium_balance` | SPLIT · P та K окремо; зберегти P/P2O5 і K/K2O basis. Не добривна норма. |
| R11 | тріазоли_за_сезон | `indicator.same_moa_applications_per_season`; `violation.moa_rotation_rule`; `cause.resistance_selection_pressure` | SPLIT · application/event/MOA dimensions; не підтверджена резистентність. |
| R12 | оранка_3 | `indicator.ploughing_season_count`; `indicator.ploughing_share`; `violation.frequent_inversion_tillage`; `cause.inversion_tillage_structure_degradation` | SPLIT · CW-02: count і share різні; частка лише з явним denominator. |
| R13 | pH | `indicator.ph_kcl`; `indicator.ph_h2o`; `indicator.buffer_ph`; `state.soil_acidity`; `cause.soil_acidity_constraint` | SPLIT · Метод pH KCl/H2O/buffer не взаємозамінний. |
| R14 | P | `indicator.soil_phosphorus`; `state.soil_phosphorus_supply`; `cause.phosphorus_limitation` | SPLIT · Вимір/стан/ефект різні; метод аналізу і D1 не губляться. |
| R15 | K | `indicator.soil_potassium`; `state.soil_potassium_supply`; `cause.potassium_limitation` | SPLIT · Не дублювати water-stress effect. |
| R16 | S | `indicator.soil_sulfur`; `state.soil_sulfur_supply`; `cause.sulfur_limitation` | SPLIT · Не прирівнювати різні threshold families. |
| R17 | органіка | `indicator.organic_matter`; `state.soil_organic_matter` | SPLIT · Downstream water/structure cascade, а не самостійний повний OM money. |

### 7.3. Screen 03: 25 detector definitions

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| C01 | гранулометрія | `state.soil_texture`; `indicator.soil_sand_fraction`; `indicator.soil_clay_fraction` | SPLIT · grain sample/zone→field; domain tags не force ownership |
| C02 | органіка | `indicator.organic_matter`; `state.soil_organic_matter` | SPLIT · метод/дата/coverage |
| C03 | ЄКО | `indicator.cec`; `state.soil_cec` | SPLIT · unit+method |
| C04 | просідання | `signal.weather_sensitivity` | SIGNAL_ONLY · сумісні season cohorts |
| C05 | pH | `indicator.ph_kcl`; `indicator.ph_h2o`; `indicator.buffer_ph`; `state.soil_acidity` | SPLIT · pH method explicit |
| C06 | P | `indicator.soil_phosphorus`; `state.soil_phosphorus_supply` | SPLIT · laboratory method + threshold family/version; D1 |
| C07 | K | `indicator.soil_potassium`; `state.soil_potassium_supply` | SPLIT · laboratory method + threshold family/version; D1 |
| C08 | Mg | `indicator.soil_magnesium`; `state.soil_magnesium_supply` | SPLIT · laboratory method + threshold family/version; D1 |
| C09 | S | `indicator.soil_sulfur`; `state.soil_sulfur_supply` | SPLIT · laboratory method + threshold family/version; D1 |
| C10 | провали_під_слабкою | `signal.crop_massif_underperformance` | SIGNAL_ONLY · field×crop context |
| C11 | невідповідність | `signal.crop_field_mismatch` | SIGNAL_ONLY · field×crop context |
| C12 | соняшник_повернення | `violation.crop_return_interval` | RENAME · crop-specific interval + rule |
| C13 | монокультура_3 | `violation.consecutive_same_crop` | RENAME · valid consecutive history |
| C14 | тріазоли_років | `indicator.moa_seasons_with_use` | MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion |
| C15 | тіофанат_років | `indicator.moa_seasons_with_use` | MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion |
| C16 | стробілурини_років | `indicator.moa_seasons_with_use` | MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion |
| C17 | accase_років | `indicator.moa_seasons_with_use` | MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion |
| C18 | als_років | `indicator.moa_seasons_with_use` | MERGE_DEFINITION / PRESERVE_DIMENSIONS · CW-01: MOA system+code+version; count window; no count→streak coercion |
| C19 | тріазоли_за_сезон | `indicator.same_moa_applications_per_season`; `violation.moa_rotation_rule` | SPLIT · season+MOA+application deduplication |
| C20 | післядія | `exposure.herbicide_carryover`; `cause.herbicide_carryover_phytotoxicity` | SPLIT · exposure≠effect; current contact separate |
| C21 | баланс_відємний | `indicator.phosphorus_balance`; `indicator.potassium_balance` | SPLIT · element+chemical basis+period |
| C22 | баланс_при_низькому | `signal.nutrient_balance_at_low_supply` | SIGNAL_ONLY · element+threshold policy |
| C23 | фао | `indicator.hybrid_maturity_group` | RENAME · hybrid identity; no guessed maturity |
| C24 | оранка_3 | `indicator.ploughing_season_count`; `indicator.ploughing_share`; `violation.frequent_inversion_tillage` | SPLIT · CW-02: raw count preserved; share derived explicitly |
| C25 | оранка_на_легкому | `state.soil_texture`; `practice.tillage_system` | SPLIT · conjunction detector with explicit rule, not new Cause |

### 7.4. Radar A: 7 presentation axes

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| A01 | water | `state.soil_water_holding_capacity`; `indicator.awc_0_30` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A02 | physics | `state.soil_texture`; `indicator.soil_sand_fraction`; `indicator.soil_clay_fraction`; `indicator.soil_bulk_density`; `state.soil_structure`; `state.soil_compaction` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A03 | acidity | `indicator.ph_kcl`; `indicator.ph_h2o`; `indicator.buffer_ph`; `state.soil_acidity` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A04 | limiting_elements | `indicator.soil_phosphorus`; `state.soil_phosphorus_supply`; `indicator.soil_potassium`; `state.soil_potassium_supply`; `indicator.soil_magnesium`; `state.soil_magnesium_supply`; `indicator.soil_sulfur`; `state.soil_sulfur_supply`; `state.soil_cec`; `indicator.cec` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A05 | organic_matter | `state.soil_organic_matter`; `indicator.organic_matter` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A06 | relief | `state.field_relief`; `indicator.field_slope`; `indicator.depression_share`; `indicator.elevation_range`; `indicator.aspect`; `indicator.topographic_wetness`; `indicator.flow_accumulation`; `indicator.curvature` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| A07 | zone_uniformity | `state.within_field_soil_heterogeneity`; `indicator.zone_variability` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |

### 7.5. Radar B: 5 presentation axes

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| B01 | rotation | `practice.crop_sequence`; `practice.predecessor`; `indicator.crop_return_interval`; `violation.crop_return_interval`; `violation.consecutive_same_crop`; `violation.rotation_diversity_rule`; `violation.predecessor_rule` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| B02 | nutrition | `practice.fertilizer_application`; `practice.liming`; `violation.nitrogen_rate_rule`; `violation.liming_omission`; `indicator.soil_phosphorus`; `state.soil_phosphorus_supply`; `indicator.soil_potassium`; `state.soil_potassium_supply`; `indicator.soil_magnesium`; `state.soil_magnesium_supply`; `indicator.soil_sulfur`; `state.soil_sulfur_supply` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| B03 | protection | `practice.protection_application`; `practice.protection_timing`; `violation.moa_rotation_rule`; `violation.protection_timing_rule`; `exposure.herbicide_carryover`; `exposure.weed_pressure`; `exposure.disease_pressure`; `exposure.insect_pressure`; `state.pest_resistance` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| B04 | tillage | `practice.tillage_system`; `indicator.ploughing_share`; `violation.frequent_inversion_tillage`; `state.soil_structure`; `state.soil_compaction` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |
| B05 | sowing | `practice.sowing_date`; `practice.seeding_rate`; `practice.seeding_depth`; `practice.row_spacing`; `practice.hybrid_selection`; `indicator.established_plant_population`; `indicator.emergence_uniformity`; `signal.poor_establishment` | PRESENTATION_ONLY · Зберегти axis ID як presentation. Formula parity окремо від evidence/semantic repair. |

### 7.6. Screen 04: 21 levers

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| L01 | w1 | `action.adjust_tillage_system` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L02 | w2 | `action.adjust_seeding_rate` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L03 | w3 | `action.select_hybrid` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L04 | w4 | `action.place_crop` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L05 | w5 | `action.adjust_sowing_date` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L06 | s1 | `action.liming` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L07 | s2 | `state.soil_potassium_supply`; `action.correct_potassium` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L08 | s3 | `state.soil_phosphorus_supply`; `state.soil_acidity`; `action.correct_phosphorus` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L09 | s4 | `state.soil_sulfur_supply`; `action.correct_sulfur` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L10 | s5 | `state.soil_magnesium_supply`; `action.correct_magnesium` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L11 | s6 | `state.soil_organic_matter`; `action.residue_management`; `action.adjust_tillage_system` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L12 | s7 | `state.soil_structure`; `state.soil_compaction`; `action.assess_soil_structure` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L13 | s8 | `action.soil_sampling` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L14 | t1 | `action.place_crop` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L15 | t2 | `action.adjust_rotation` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L16 | t3 | `action.adjust_protection_program` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L17 | t4 | `action.rotate_moa` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L18 | t5 | `exposure.herbicide_carryover`; `action.avoid_carryover_conflict` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L19 | t6 | — | RETIRE_AS_DOSE_RATIONALE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L20 | t7 | `action.select_hybrid` | MERGE_DEFINITION · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| L21 | t8 | `action.adjust_tillage_system` | MERGE_DEFINITION · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |

### 7.7. Screen 04: 18 problems

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| P01 | pw1 | `signal.weather_sensitivity` | SIGNAL_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P02 | pw0 | `state.soil_texture` | PRESENTATION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P03 | ps0 | `action.soil_sampling` | RETIRE_AS_ENTITY / DATA_STATE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P04 | ps1 | `state.soil_acidity` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P05 | ps2 | `state.soil_phosphorus_supply` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P06 | ps3 | `state.soil_potassium_supply` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P07 | ps4 | `state.soil_sulfur_supply` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P08 | ps5 | `state.soil_magnesium_supply` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P09 | ps6 | `state.soil_organic_matter` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P10 | pt1 | `indicator.consecutive_crop_years`; `violation.consecutive_same_crop` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P11 | pt2 | `violation.crop_return_interval` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P12 | pt3 | `violation.rotation_diversity_rule` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P13 | pt4 | `violation.frequent_inversion_tillage` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P14 | pt5 | `violation.moa_rotation_rule` | MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P15 | pt6 | `violation.moa_rotation_rule` | MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P16 | pt7 | `violation.moa_rotation_rule` | MERGE_DEFINITION / PRESERVE_RULE_AND_MOA · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P17 | pt8 | `exposure.herbicide_carryover` | RENAME · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| P18 | pt9 | `indicator.phosphorus_balance`; `indicator.potassium_balance` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |

### 7.8. Screen 04: 15 tools

| Row | Legacy ID / key | Canonical target(s) | Operation / guard |
| --- | --- | --- | --- |
| T01 | x_seed | `action.adjust_seeding_rate` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T02 | x_hyb | `action.select_hybrid` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T03 | x_win | `action.adjust_sowing_date`; `action.place_crop` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T04 | x_lime | `action.liming` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T05 | x_K | `state.soil_potassium_supply`; `action.correct_potassium` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T06 | x_P | `state.soil_phosphorus_supply`; `action.correct_phosphorus` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T07 | x_SMg | `state.soil_magnesium_supply`; `action.correct_magnesium`; `state.soil_sulfur_supply`; `action.correct_sulfur` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T08 | x_om | `state.soil_organic_matter`; `action.adjust_tillage_system`; `action.residue_management` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T09 | x_lab | `action.soil_sampling` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T10 | x_rot | `action.adjust_rotation`; `action.place_crop` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T11 | x_till | `action.adjust_tillage_system` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T12 | x_fung | `action.adjust_protection_program` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T13 | x_herb | `exposure.herbicide_carryover`; `action.avoid_carryover_conflict` | SPLIT · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T14 | x_rem | — | RETIRE_AS_DOSE_RATIONALE · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |
| T15 | x_moa | `action.rotate_moa` | ACTION_ONLY · Зберегти пояснювальні зв’язки й context; не копіювати evidence стану в action. |

## 8. Нові сутності: не плутати реєстрацію з активацією

Усі записи Catalog Extension мають `legacy_ref=null`, `migration_operation=REGISTER_ONLY`, `runtime_activation=NOT_AUTHORISED_BY_THIS_DOCUMENT`. Таблиця §5 доповнення є точним переліком; CodeCode не додає «ще корисні» ID.

У Block 6 новий slot одержує реальні дані, якщо вони є і придатні; інакше чесний data_state. Не вимагати нових вимірів як умови існування каталогу. Не підміняти невідомість нулем і не розширювати Radar/UI без окремого UI scope. Новий ID не вимагає нової осі радара.

## 9. Evidence migration — контекст, не пошук/заміна слів

| Legacy | Перетворення |
|---|---|
| `виміряно` | DIRECT_MEASUREMENT лише для виміряної величини; observed/derived/model/association за фактичним шляхом |
| `з даних` | розкласти по реальному origin, не лишати canonical class |
| `оцінено` / `модель` | DERIVED_CALCULATION або MODELLED_ESTIMATE за методом; measured inputs не підвищують child |
| `за правилом` | NORMATIVE_RULE / EXPERT_RULE / OWNER_POLICY; зовнішній numeric effect — окремий TRANSFERRED_EXTERNAL за gates |
| `даних немає` | NOT_MEASURED / PARTIAL / BLOCKED з причиною конкретного claim |
| `замало даних` | INSUFFICIENT_SAMPLE; target finding UNKNOWN |
| `не розраховується` | METHOD_UNDEFINED / NOT_APPLICABLE / BLOCKED / missing dependency |
| `сигналу немає` | NO_SIGNAL_DETECTED; не zero effect |
| criterion True / False / None | PRESENT / ABSENT / UNKNOWN лише за валідним coverage/check |
| `кандидат` | hypothesis/signal; не evidence class або money permission |
| `підтверджено на господарстві`, `доведено` | context-audit: association ≠ identified causal effect |
| `confidence A/B/C/D` | зберегти legacy display тимчасово; не A→HIGH, не money gate |
| `approved=true` | OWNER_APPROVED лише за підтвердженим governance meaning |
| `approved=false` | відділити NOT_REVIEWED від REJECTED; unknown intention не вгадувати |
| `provisional`, `робочий, підтвердити` | PROVISIONAL; не сила доказу |
| `source` | provenance only; structured refs; source_version/location/hash where applicable |

Рекомендація має власні decision/limit/evidence. Зберегти method_version, parameter_version, input_claim_ids, coverage denominator і temporal provenance. Не «виправляти» нібито глобально відсутні дати проб: [N4] уже фіксує, що частина representations зберігає дати, частина їх утрачає.

## 10. Гроші, planes і той самий envelope

Historical loss = value of yield gap, не profit, не resource overspend і не ROI. **Амендовано 2026-10-07 (`DEC-030`):** канонічний envelope — оцінювання підтриманого невід'ємного `physical_shortfall_t_ha = max(reference − actual, 0)` за канонічним досяжним еталоном `field × crop × season`, **без** універсального множника 0,8; `reachable same-type×crop gap ×80%` з [N3] лишається legacy comparator. Старий broad/full gap не фінансує новий ledger. Базовий grain FIELD×CROP×YEAR, вищі гроші — сума унікальних сумісних base rows.

Force — модельні кошики, не чисті причини: shared-year effect не є автоматично погодною Cause; soil component не дорівнює лабораторній хімії; residual не дорівнює виміряному ефекту технології.

```
Force envelope = sum(valid terminal Cause bookings) + loss.unattributed
```

Повний розподіл за association weights знищується саме як canonical causal allocator, не як корисна діагностика. `UNKNOWN_EFFECT` → не бронювати Cause, гроші зберегти у remainder. Придатні LOCAL_IDENTIFIED і TRANSFERRED_EXTERNAL можуть співіснувати без дубля одного scope.

Domain tags many-to-many, не визначають Force і не є money owners. Старі п’ять planes можуть лишатися display grouping без другого грошового ledger; не копіювати один amount у два стовпці, що потім складаються. **Cutover нового causal ledger і відключення legacy plane allocation як джерела грошей — один узгоджений release unit**, а не два несумісні послідовні production стани.

## 11. Parameter drift — не blind deletion

Product `field_factor_params.json` v1.1 і Report v1.0-кандидат; Product `priority_04` 2026-09-26 і Report 2026-09-21 — різні source snapshots попереднього перевіреного зрізу. Перед retire перевірити actual imports/readers, у тому числі в незапушеній роботі. Файл може бути активним owner, generated snapshot, wrapper input або невикористаним legacy — статус не визначається тільки датою.

Після міграції — один authoring owner для кожного parameter/rule ID; generated snapshot дозволений з source hash/version і перевіркою drift. Fallback до stale локального JSON за відсутності нового source заборонений. Це НЕ забороняє співіснування різних явних threshold rules.

## 12. Parity і журнал свідомих відмінностей

Три окремі порівняння:

**I — integration delta:** remote Report origin → reviewed local pending head. Рецензент повідомляє про within-type technology contrasts, правило незгашення мінуса плюсом, field/season weather split, soil response curves і 7 soil mechanism rows. Це повідомлені зміни, які треба підтвердити diff. Вони не є автоматично затвердженими методами.

**M — migration delta:** погоджений після D00 source snapshot → canonical adapter/output з незміненими inputs. Для rename/reference/provenance-only — value parity, де семантика еквівалентна. Для normalized evidence label, count/streak correction, T1/T2/G2 role, canonical envelope, causal allocator/planes — дозволені лише точно описані зміни.

**A — approved method amendment:** окрема зміна методу/параметра потребує нового version+approval. Не ховається під назвою «синхронізація» чи «міграція».

Кожна дозволена difference: before/after refs; affected output keys; old/new method/parameter/data versions; reason; expected direction or scope; invariants still required; verification evidence. Не вимагати старих неправильних чисел, але й не давати blanket `all differences expected`.

## 13. Перенесені відкриті policy items

**P01 / Block 2 D1:** authoritative threshold family для findings P/K/Mg/S не визначена. Технічна міграція може зберегти всі rule-specific оцінки, не обираючи переможця. Canonical ID вже є; інтерпретація, що залежить від вибору, pending policy.

**P02 / Block 2 D2:** поріг систематичного порушення строку сівби pending Owner. Окремі дати/вікна зберігаються; developer threshold не підвищується до approved.

**P03:** дві запропоновані crosswalk amendments цього extension мають одержати lock перед застосуванням. CodeCode не підписує їх як самостійно approved.

Ці локальні dependencies не блокують весь каталог або всю документальну роботу; блокують конкретні залежні рішення/cutover.

## 14. Борги з точними статусами

| ID | Предмет | Поточний статус / closing evidence |
|---|---|---|
| D00 | local/origin reconciliation | PENDING LOCAL RECEIPT + SEPARATE INTEGRATION GO |
| D01 | Product19 / Report17 | open on origin; reported local fix; no duplicate implementation |
| D02 | власний Report tuple | open on origin; reported replaced by import locally |
| D03 | criterion force overlap | migrate to typed claims/domain tags, not money ownership |
| D04 | radar legacy evidence | normalize by source method, preserve presentation |
| D05 | field_factor_params divergence | caller audit + parameter authority mapping |
| D06 | priority_04 divergence | caller audit + schema/parameter owner mapping |
| D07 | plane semantic role | retire canonical role; optional display only |
| D08 | plane money | coordinated ledger cutover, no second owner |
| D09 | non-compliant causal allocator | local method audit + replace canonical booking path |
| D10 | G2 nitrogen | separate rate/overspend from nitrogen limitation |
| D11 | T1/T2 | signal-only; no canonical causal money |
| D12 | Mg absent in old Report | open on origin; reported restored locally; canonical slot already exists |
| D13 | screen04 plane=Force field | semantic mapping per source, not global text substitution |
| D14 | problem/lever/tool mixing | typed many-to-many relationships |
| D15 | generated outputs provenance | regenerate with manifest; active source role checked per file |
| D16 | source/confidence/approval mixing | normalized Block4 claim coordinates |
| D17 | method/parameter run drift | immutable versions/hashes + run manifest |
| D18 | MOA count vs streak | explicit AMENDMENT-CW-01 + tests |
| D19 | ploughing count/share/passes | AMENDMENT-CW-02 + explicit denominator |
| D20 | depth of protection/tillage/establishment | exact new extension entries; REGISTER_ONLY until activation |
| D21 | inherited policy choices | carry P01/P02; no invented threshold |
| D22 | merge loses dimensions | claim identity / qualified aliases / no raw-value collapse |
| D23 | mixed-version release | atomic published run+schemas+ledger/plane compatibility |

## 15. Черговість Block 6 — план, НЕ дозвіл на виконання

| Крок | Результат | Передумова |
|---|---|---|
| PRE-0 | D00 inventory/commit classification + preserved work | local read; no runtime writes |
| PRE-1 | окремо погоджена інтеграція або збережений explicit baseline plan | Owner GO; review of method deltas |
| B6.0 | exact triple-repo/data/contract baseline | D00 resolved for selected runtime scope |
| B6.1 | canonical registry + extension; method/parameter authority index | docs locked; no UI/money change |
| B6.2 | compatibility adapters; reused local registry work | namespace-aware aliases; no duplicate implementation |
| B6.3 | canonical claims/evidence+run manifest in shadow output | Block4 invariants; no mixed canonical/legacy labels |
| B6.4 | detectors and radars refer to claims | CW-01/CW-02 accepted; applicable P01/P02 gating |
| B6.5 | Screen04 typed actions/links; Report source consumption | preserve presentation until UI scope |
| B6.6 | candidate canonical money ledger + remainder + envelope reconciliation | evidence/parameter/model gates |
| B6.7 | atomic cutover: ledger + plane-money retirement + published report manifest | old/new difference manifest PASS; Owner GO |
| B6.8 | regenerate coherent outputs; full consumer/negative controls | schema/run consistency |
| B6.9 | retire inactive authoring duplicates/adapters | zero active consumers; rollback snapshot preserved |

Окремі bounded кроки й verify-only між ними. Не створювати «новий evidence, але старі causal гроші під новою назвою». Rollback — повернення до узгодженого попереднього versioned bundle, не змішування файлів різних прогонів.

## 16. Acceptance gates

Це специфікація майбутніх тестів. Наявність переліку не означає, що runtime вже їх пройшов.

1. Кожний canonical_id унікальний; type/meaning існуючих IDs незмінні.
2. Кожна NEW entity рівно з затвердженого extension; додавання не активує numeric effect.
3. 19/19 legacy Product mechanisms взято з Product МЕХАНІЗМИ, не з Report.
4. 17 origin Report rows обліковані у своєму namespace; local 19 не вважаються origin-перевіреними.
5. 25/25 criteria, 7/7 Radar A, 5/5 Radar B, 21/21 levers, 18/18 problems, 15/15 tools мають mapping/tombstone.
6. Full source item sets перевіряються як множини qualified keys, а не тільки кількість.
7. Не існує runtime target invariant canonical mechanism count==17/19.
8. MERGE не стирає element/MOA/organism/rule/event/layer dimensions.
9. SPLIT не копіює exposure certainty у effect certainty.
10. Бездоказове нове словникове ім’я не створює money owner.
11. T1/T2/signals/radar axes/criteria/actions/domain tags не бронюють historical causal loss.
12. G2 не мапиться прямо в cause.nitrogen_limitation.
13. Mg слот існує незалежно від даних і legacy Report list.
14. Немає джерельного дублювання authority per entity/method/parameter key.
15. Generated snapshots мають immutable source version/hash; немає silent stale fallback.
16. Кожний derived claim має method+versions+input lineage за Block4.
17. Кожний attribution має method_version+parameter_version, що resolve в immutable authority.
18. Hash не змінюється під тією самою незмінною version identity.
19. Run manifest містить product/report/data snapshots, cohort, window і valuation basis.
20. Effective overrides матеріалізовані у параметричному hash; прихованих UI defaults немає.
21. Канонічний envelope — **амендовано `DEC-030` (2026-10-07):** оцінювання підтриманого невід'ємного physical shortfall за канонічним досяжним еталоном `field × crop × season`, без універсального ×0,8; `same-type×crop reachable gap ×80%` — legacy comparator. Старий full gap не джерело нового ledger.
22. Force totals і Cause rows мають той самий canonical base/valuation basis.
23. Вищий grain складає лише унікальні сумісні base rows FIELD×CROP×YEAR.
24. Force = valid Cause bookings + unattributed; unsupported booking не роздуває envelope.
25. Кожна Cause booking має valid effect_claim_id і effect_scope.
26. LOCAL_IDENTIFIED/TRANSFERRED_EXTERNAL допускаються лише за gates; association/rule-only не бронюють loss.
27. Відсутність local causal identification не блокує придатний зовнішній evidence шлях.
28. Немає double booking upstream/downstream або local/external того самого scope.
29. Немає arbitrary interaction 50/50, upward normalization чи заповнення всього envelope слабкими вагами.
30. Legacy plane allocation не читається як другий canonical money ledger.
31. Старі діагностичні contrasts можна зберегти без причинної назви й booking permission.
32. UNKNOWN value не стає 0; UNKNOWN finding не стає ABSENT.
33. MODELLED_ESTIMATE не відображається як DIRECT_MEASUREMENT.
34. NO_SIGNAL_DETECTED не дорівнює zero effect; INSUFFICIENT_SAMPLE → target finding UNKNOWN.
35. approved/confidence/source не підміняють evidence class.
36. Coverage має знаменник, population і grain; invalid observations не counted valid.
37. Temporal data/source lineage не губляться; lost-in-transform не називається source never had date.
38. Відсутність події стає negative fact лише за completeness відповідного source/class/window.
39. Action recommendation має власний evidence/decision/limit; нема automatic inheritance.
40. P01/P02 pending rules не позначаються OWNER_APPROVED автоматично.
41. AMENDMENT-CW-01: роки 2021/2023/2025 → count3/streak1 за повної історії.
42. AMENDMENT-CW-02: count3 за 6 повних сезонів → share0.5; не 3 або 3 passes.
43. Raw metric + explicit unit/method зберігаються, навіть коли canonical interpretation blocked.
44. Disease incidence не плутається із severity; denominator/organ/method задані.
45. Control efficacy не прирівнюється до yield effect; before/after лише з належним method class.
46. Poor control не підтверджує resistance; MOA repetition не підтверджує failure.
47. Spray leaf coverage не плутається з field application footprint.
48. Water pH/hardness/alkalinity та water-vs-final-mixture source distinctions не зливаються. Машинно це чотири окремі claims — `indicator.spray_water_ph`, `indicator.spray_water_hardness`, `indicator.spray_water_alkalinity`, `indicator.spray_mixture_ph`, — і вони НЕ мають тихо згортатися в одну метрику. Універсальних порогів жоден із них не отримує, money eligibility не змінюється.
49. Поточна pesticide phytotoxicity scope не дублює carryover.
50. Назва системи обробітку не дає автоматичного порушення чи знака effect.
51. Compaction/penetration evidence містить layer+measurement conditions; bulk density не стає direct proof of compaction.
52. Surface crust не зливається з deep compaction; corrective actions не однакові за замовчуванням.
53. Встановлене ущільнення не гарантує benefit глибокого розпушування.
54. Seed lot, germination і vigour не перетворюються в field emergence без моделі.
55. Фактична норма, планова норма, рослини і стебла не взаємозамінні.
56. Establishment fraction має тотожну support/event basis і не враховує germination двічі.
57. Пропуски рослин після сходів не означають пропуски насіння сівалкою.
58. Integration delta і migration delta порівнюються окремо; усі дозволені differences мають register.
59. Немає blanket acceptance усіх numerical differences із 12 pending commits.
60. Published outputs належать одному узгодженому manifest/schema bundle.
61. Видалення legacy authority тільки після zero-consumer proof, tests і rollback snapshot.
62. Docs-only PR/commit не містить runtime/config/data/generated output edits і не успадковує local pending commits.
63. Contract approval, docs merge, runtime implementation і deployment — різні completion states.

## 17. Що не виконується в цьому блоці

Не змінюємо runtime, formulas, coefficients, actual JSON configs, datasets, UI, tests in repository, calculated money або deployment. Не інтегруємо local pending commits. Не перейменовуємо locked canonical IDs. Документ затверджений Власником як нормативний контракт Block 5 v1.1, але це затвердження **контракту**, не реалізації: runtime лишається непереключеним, і жоден дозвіл на впровадження з цього lock не випливає.

## 18. Статус завершення

Документальна готовність: повний каталог доповнення + revised matrix + local/origin receipt з явними невідомими. Runtime readiness окрема: D00 інтегровано/погоджено, amendments і P01/P02 застосовно вирішено, canonical test gates реалізовано й пройдено. Невідомість локальних commits не заважає завершити документ, але не має права зникнути з receipt.

Фінальний lock/merge цього нового normative bundle — лише explicit Owner GO на конкретні head/diff. Після lock CodeCode у Block6 реалізує визначене, а не створює нову агрономічну семантику.

## 19. Джерела і provenance

[REVIEW-LOCAL] — повний текст рецензії CodeCode, наданий Власником у цій розмові: local `1baf0c0`, 12 unpushed commits. Це не незалежний remote receipt. Зовнішні наукові підстави розширення наведені в Catalog Extension, не замінюють локальну перевірку.

- [N1] Semantic Contract v1.1. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md
- [N2] Canonical Catalog v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md
- [N3] Money Attribution Contract v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md
- [N4] Evidence & Data-State Contract v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md
- [G1] Product: механізми.py. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/app/core/механізми.py
- [G2] Report: build_розбір_причин.py. https://github.com/Dragonfly-erp/Field-Factor-Report/blob/1ae368170a05d2666dfb494a1a79135a093e7c3e/pipeline/build_розбір_причин.py
- [G3] Report: критерії.py, особливо _захист_роки / _оранка. https://github.com/Dragonfly-erp/Field-Factor-Report/blob/1ae368170a05d2666dfb494a1a79135a093e7c3e/pipeline/критерії.py
- [G4] Report: criteria_03.json. https://github.com/Dragonfly-erp/Field-Factor-Report/blob/1ae368170a05d2666dfb494a1a79135a093e7c3e/pipeline/params/criteria_03.json
- [G5] Product: площини_поля.py. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/app/core/площини_поля.py
- [G6] Product: фактор_господарства.py. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/app/core/фактор_господарства.py
