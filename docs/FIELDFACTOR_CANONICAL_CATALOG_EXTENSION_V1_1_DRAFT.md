# FIELDFACTOR · Canonical Catalog Extension v1.1

Status: OWNER-APPROVED / LOCKED  
Locked: 2026-09-30 · Owner decision after independent VERIFY_ONLY  
Locked at review head: `b5f27895dcad558d5722f218b130bc52195e796b`  
File name keeps the `_DRAFT` suffix from the review branch; the content is locked.  
Date: 2026-09-30  
Implementation: NOT IMPLEMENTED  
Parent: `docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md` at Product `69e38de5426043618a1d9fdd7b716e8640733b58`.

## 0. Межа повноважень

Власник доручив розширити каталог за правилом: **окрема сутність потрібна, якщо вона окремо змінює діагноз, рішення, рекомендацію або право на гроші**. Це авторизація розроблення доповнення, а не твердження, що кожна запропонована нижче деталь уже отримала фінальний lock.

Блоки 1–4 не редагуються. Типи сутностей, існуючі ID, financial grain, evidence/missing vocabulary і money contract зберігаються. Нова редакція додає визначені нижче ID і **явно пропонує дві вузькі поправки до legacy crosswalk**. До затвердження доповнення runtime не перемикається.

Усі нові сутності — модель предметної області, не встановлені факти господарства. Підтримка поля/метрики в каталозі не означає наявності даних, методу, порога чи оціненого ефекту.

## 1. Admission test — достатня глибина без довідникового розростання

Для NEW потрібні: однозначне значення; відмінність від наявних ID; окремий вплив хоча б на один із чотирьох видів рішення; незалежний життєвий цикл claim; спосіб позначити відсутність даних; зрозуміла межа права на гроші. Коли достатньо поля контексту або варіанта наявної дії — нового canonical ID не створюємо.

Загальна кількість сутностей не є метою чи показником якості. Порівнювати домени за кількістю рядків неправильно. Перевіряємо, чи система розрізняє практично різні випадки.

**Нові ID в цьому доповненні: 55.** Це не 55 нових причин: лише 4 нові Cause slots. Інші — показники, стани, практики, порушення, сигнали та дії. Усі Cause slots мають лише потенційну допустимість; сам факт включення не дає історичних грошей.

## 2. Що вже існує і не створюється повторно

У [N2] уже існують weed/disease/insect exposures і damage Causes, scouting observation, pest resistance, MOA indicators, carryover, захисні практики, soil compaction/structure, rooting restriction, water-holding, drainage/aeration, сівба й established population. Попереднє формулювання про «три-чотири сутності захисту» було надто грубим: додаємо відсутні розрізнення, а не вдруге ті самі поняття.

Повторно використовуємо, зокрема:

```
practice.protection_application     practice.protection_timing
indicator.scouting_observation      indicator.moa_streak_length
indicator.same_moa_applications_per_season
violation.moa_rotation_rule         violation.protection_timing_rule
exposure.weed_pressure              exposure.disease_pressure
exposure.insect_pressure            state.pest_resistance
cause.weed_competition              cause.disease_damage
cause.insect_damage                 cause.resistance_selection_pressure
exposure.herbicide_carryover        cause.herbicide_carryover_phytotoxicity
signal.protection_load_outlier
practice.tillage_system             indicator.ploughing_share
violation.frequent_inversion_tillage
cause.inversion_tillage_structure_degradation
state.soil_texture                  state.soil_compaction
state.soil_structure                state.rooting_restriction
state.effective_rooting_depth       state.root_zone_aeration
state.soil_drainage_capacity        indicator.soil_bulk_density
state.soil_water_holding_capacity   indicator.soil_moisture
practice.sowing_date                practice.seeding_rate
practice.seeding_depth              practice.row_spacing
practice.hybrid_selection           indicator.established_plant_population
indicator.emergence_uniformity      indicator.emergence_date
signal.poor_establishment           cause.seedbed_moisture_limitation
cause.cold_emergence_delay          cause.water_stress
cause.root_hypoxia
```

Існуючі action IDs лишаються авторитетними: adjust_protection_program, rotate_moa, avoid_carryover_conflict, adjust_tillage_system, residue_management, adjust_rotation, place_crop, select_hybrid, adjust_seeding_rate, adjust_sowing_date, soil_sampling та живлення. Вони не перетворюються на нові Causes.

## 3. Деталі запису — не нові причини

Це уточнення структури claims/events, не нові semantic types. Для наявної сутності зберігаємо потрібні виміри:

| Сфера | Контекст / атрибути / reference IDs |
|---|---|
| Ціль захисту | organism_id, organism_group, stage_scheme, target_stage, plant_organ, survey_id |
| Засіб | product_id, formulation, active_ingredient_id, concentration, MOA system/code/version, seed/soil/foliar placement |
| Застосування | application_id, actual/planned/declared provenance, dose+unit+basis, mixture components, water_batch_id, time, treated footprint |
| Доставка | nozzle/setup refs, pressure, spray_volume, speed, boom_height, measured deposition; field missed/overlap area distinct from leaf coverage |
| Умови | observation time, weather at operation, rain-after window, solution preparation/hold time, mixture compatibility evidence |
| Обробіток | operation_id, implement, actual depth, inversion flag, date, moisture at operation, pass/spatial support |
| Рух | traffic_event_id, machine, axle load if known, tire pressure if known, wheel-track geometry |
| Фізичний стан | soil layer, moisture at measurement, sampling support, restrictive-layer type; plough-pan is a layer/context of compaction, not a new full money bucket |
| Сівба | sowing_event_id, seed_lot_id, actual/setting depth, seed count/rate, measured contact, row/spacing statistic, stand assessment date |

No-till, strip-till, оранка, дискування — значення/класи практики, не автоматичні порушення. Назва препарату, виду хвороби або моделі форсунки — посилання на довідник, а не окремий Cause ID. Межі current insect slot не розширюються мовчки на нематод, кліщів чи гризунів: потрібна відповідна модель або явний METHOD_UNDEFINED для конкретного використання.

Ширші IPM рішення зв’язують існуючі rotation/tillage/protection actions; біопрепарат є типом засобу/практики, а не універсальним новим механізмом втрати.

## 4. Дві ЯВНІ поправки до crosswalk Блоку 2

### AMENDMENT-CW-01 · season count ≠ consecutive streak

У Report `1ae368170a05d2666dfb494a1a79135a093e7c3e` `pipeline/критерії.py::_захист_роки` читає `років_…`; docstring називає **кількість років із шести**, а не довжину безперервної серії. Натомість [N2] §7 спрямовує п’ять критеріїв `тріазоли_років`, `тіофанат_років`, `стробілурини_років`, `accase_років`, `als_років` у `indicator.moa_streak_length`.

Це **BLOCK 2 CROSSWALK CONFLICT**, а не проблема назви. Пропонована вузька поправка:

```
source statistic = seasons with use
→ indicator.moa_seasons_with_use

source statistic = verified longest consecutive run
→ indicator.moa_streak_length
```

Існуючий ID streak не перейменовується й не перевизначається. Не можна перенести старе count-число у streak-поле. Пороги count не застосовуються до streak і навпаки. Для іншого перевіреного local source/version маршрут може відрізнятися — за фактичним методом, не за назвою.

**Контроль:** використання у 2021, 2023, 2025 за повністю відомого періоду → count=3, longest streak=1. Неповна історія не означає відсутності використання у пропущеному році.

### AMENDMENT-CW-02 · ploughing season count ≠ share ≠ passes

Current `_оранка` читає `оранка_років >= …сезонів`. Попередній crosswalk називає `indicator.ploughing_share`, але не зберігає вихідну лічбу.

```
legacy оранка_3 → indicator.ploughing_season_count
verified counted/observed season ratio → indicator.ploughing_share
actual operation passes → indicator.tillage_pass_count
```

Усі три величини можуть співіснувати. Частка потребує знаменника, описаного періоду й відомої повноти. Кількість сезонів не копіюється в частку. Це збереження різних статистик, не новий агрономічний поріг.

Поправки набувають нормативної сили лише після затвердження цього документа. Locked v1.0 зберігається без змін; amendment записує точні superseded mappings, решта v1.0 лишається чинною.

## 5. Повний перелік нових сутностей

У записах нижче `sources` позначає нормативну/поняттєву підставу, **не автоматично придатний числовий effect evidence**. Для нового поля data_state встановлюється після огляду реально доступних даних; дефолт PRESENT, ABSENT, 0 або high confidence заборонений.

### 5.1. Захист: ціль → виконання → результат → діагностика

| canonical_id | Назва | Тип | Самостійне рішення |
| --- | --- | --- | --- |
| `indicator.pest_density` | Щільність цільового шкідливого організму | INDICATOR | Розрізняти інтенсивність тиску, пріоритет огляду й застосовність порога. |
| `indicator.disease_incidence` | Поширеність хвороби | INDICATOR | Відділити поширення від тяжкості ураження й порівнювати сумісні обстеження. |
| `indicator.disease_severity` | Інтенсивність ураження хворобою | INDICATOR | Розрізняти слабке широке ураження та сильне локальне. |
| `indicator.pest_development_stage` | Фаза цільового організму | INDICATOR | Перевірити відповідність строку та цільового спектра практики. |
| `indicator.crop_injury_extent` | Обсяг пошкодження культури | INDICATOR | Відділити факт пошкодження від діагнозу його походження. |
| `indicator.target_control_efficacy` | Оцінка ефективності контролю цілі | INDICATOR | Відрізнити факт застосування від результату контролю. |
| `indicator.spray_target_coverage` | Покриття цільової поверхні краплями | INDICATOR | Перевірити доставку робочого розчину й потребу калібрування. |
| `indicator.spray_water_ph` | pH води для робочого розчину | INDICATOR | Перевірити застосовність вимог до конкретного продукту/суміші. |
| `indicator.spray_water_hardness` | Жорсткість води-носія | INDICATOR | Оцінити сумісність води з конкретною діючою речовиною та сумішшю. |
| `indicator.spray_water_alkalinity` | Лужність води-носія | INDICATOR | Відділити буферну здатність води від pH і від жорсткості. |
| `indicator.spray_mixture_ph` | pH готового робочого розчину | INDICATOR | Відділити хімію джерельної води від хімії фактично приготованої суміші. |
| `indicator.moa_seasons_with_use` | Кількість сезонів із застосуванням MOA | INDICATOR | Відокремити накопичену частоту використання від безперервної серії. |
| `signal.insufficient_target_control` | Сигнал недостатнього контролю цілі | SIGNAL | Розпочати диференційну діагностику: ціль, строк, доза, доставка, нова хвиля, резистентність. |
| `signal.suspected_resistance` | Підозра на резистентність | SIGNAL | Відділити підозру й необхідність тесту від встановленого стану резистентності. |
| `violation.protection_target_match_rule` | Невідповідність засобу цільовому об’єкту | PRACTICE/VIOLATION | Змінити вибір засобу або уточнити діагноз цілі. |
| `violation.protection_rate_rule` | Невідповідність норми застосування правилу | PRACTICE/VIOLATION | Виправити норму/калібрування, не підміняючи фактичний результат прогнозом. |
| `violation.protection_application_conditions_rule` | Невідповідність умов застосування правилу | PRACTICE/VIOLATION | Відокремити строк, температуру/вологість, дощове вікно, доставку й сумісність. |
| `violation.required_protection_omission` | Невиконання обґрунтовано потрібного захисту | PRACTICE/VIOLATION | Розрізнити виправдане невтручання, невідомий журнал і реальний пропуск. |
| `exposure.non_carryover_pesticide_exposure` | Поточна експозиція культури до пестициду | CONDITION/EXPOSURE | Відділити поточний контакт від carryover і від недоведеного симптому. |
| `cause.non_carryover_pesticide_phytotoxicity` | Фітотоксичне пошкодження від поточного контакту | CAUSE | Відрізнити шкоду культури від недостатнього контролю цілі. |
| `action.scout_crop` | Обстежити посів і цільові організми | ACTION | Перетворити невідомість на обґрунтований діагноз. |
| `action.evaluate_protection_efficacy` | Перевірити результат захисної операції | ACTION | Відокремити виконання від ефективності та обрати подальшу перевірку. |
| `action.test_pest_resistance` | Перевірити гіпотезу резистентності | ACTION | Змінити антирезистентну стратегію на підставі доказу. |
| `action.calibrate_application_equipment` | Перевірити й налаштувати техніку внесення | ACTION | Усунути технічну невідповідність замість безпідставної заміни діючої речовини. |

#### `indicator.pest_density`

**Значення:** Кількість ідентифікованого цільового організму на визначену одиницю обліку.

**Одиниця:** count / specified area, plant or trap. **Grain:** survey × zone/field × organism × date.

**Входи / provenance:** scouting observation; organism_id; counted unit; sampled support.

**Межа твердження:** Облік у пастці не дорівнює чисельності на м²; щільність не є втратою врожаю.

**Зв’язки:** indicator.scouting_observation; exposure.weed_pressure; exposure.insect_pressure; action.scout_crop.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N2,N4].

#### `indicator.disease_incidence`

**Значення:** Частка облікових рослин або органів з ознакою визначеної хвороби.

**Одиниця:** % affected sampled units. **Grain:** survey × zone/field × disease × organ × date.

**Входи / provenance:** survey numerator/denominator; disease_id; sampling protocol.

**Межа твердження:** Не замінює відсоток ураженої поверхні; симптом не підтверджує збудника автоматично.

**Зв’язки:** exposure.disease_pressure; indicator.scouting_observation; action.scout_crop.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N2,N4].

#### `indicator.disease_severity`

**Значення:** Частка ураженої тканини або оцінка за названою шкалою тяжкості.

**Одиниця:** % tissue affected OR named scale; never silently interchangeable. **Grain:** survey × zone/field × disease × organ × date.

**Входи / provenance:** disease/organ identification; severity method and scale.

**Межа твердження:** Шкали й органи не усереднюються без правила перетворення.

**Зв’язки:** cause.disease_damage; action.evaluate_protection_efficacy.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N2,N4].

#### `indicator.pest_development_stage`

**Значення:** Спостережена стадія розвитку бур’яну або тваринного шкідника за названою системою.

**Одиниця:** stage/category. **Grain:** survey × organism × field/zone × date.

**Входи / provenance:** organism_id; stage scheme; observation.

**Межа твердження:** Фаза культури не замінює фазу цілі; невідомий вид не отримує вигаданий поріг.

**Зв’язки:** practice.protection_timing; violation.protection_timing_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N2,N4].

#### `indicator.crop_injury_extent`

**Значення:** Спостережена частка пошкоджених рослин/органів або площі з описаним симптомом.

**Одиниця:** % and explicit denominator OR named injury scale. **Grain:** survey × field/zone × crop × organ × date.

**Входи / provenance:** survey; injury phenotype; extent; optional photos.

**Межа твердження:** Не встановлює фітотоксичність, хворобу чи втрату врожаю самим виглядом симптому.

**Зв’язки:** signal.poor_establishment; cause.non_carryover_pesticide_phytotoxicity; action.scout_crop.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A6].

#### `indicator.target_control_efficacy`

**Значення:** Результат названого методу оцінки контролю на зіставній цілі та у визначене вікно після операції.

**Одиниця:** %; method-specific. **Grain:** application/treatment × target × spatial support × assessment window.

**Входи / provenance:** linked treatment; baseline/follow-up or compatible control; method; target stage.

**Межа твердження:** До/після без контролю не стає причинним ефектом; efficacy не дорівнює врожайному ефекту.

**Зв’язки:** practice.protection_application; signal.insufficient_target_control; action.evaluate_protection_efficacy.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N3,N4,A1].

#### `indicator.spray_target_coverage`

**Значення:** Частка дослідженої цільової поверхні, вкрита краплями за названим методом.

**Одиниця:** % assessed target surface. **Grain:** application × target layer/surface × sample.

**Входи / provenance:** water-sensitive paper/image or measurement; sample representativeness.

**Межа твердження:** Не дорівнює частці обприсканої площі поля і не доводить біологічну ефективність.

**Зв’язки:** action.calibrate_application_equipment; practice.protection_application.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A6].

#### `indicator.spray_water_ph`

**Значення:** Вимір pH конкретної партії води-носія.

**Одиниця:** pH. **Grain:** water sample/batch × time.

**Входи / provenance:** source water measurement; batch/source link.

**Межа твердження:** Не дає універсальної команди підкислювати; pH води й готового розчину — різні claims.

**Зв’язки:** practice.protection_application; violation.protection_application_conditions_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A7].

#### `indicator.spray_water_hardness`

**Значення:** Жорсткість конкретної проби води із зазначеним методом та основою одиниці.

**Одиниця:** mg/L as CaCO3 equivalent, or explicit convertible original unit. **Grain:** water sample/batch × time.

**Входи / provenance:** water test; unit basis; source and application linkage.

**Межа твердження:** Не є pH або лужністю; сама по собі не доводить невдалу обробку.

**Зв’язки:** practice.protection_application; action.adjust_protection_program.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4; design distinction, no new agronomic threshold].

#### `indicator.spray_water_alkalinity`

**Значення:** Кислотонейтралізуюча, буферна здатність конкретної проби або партії води-носія.

**Одиниця:** mg/L as CaCO3 equivalent, or explicit convertible original laboratory unit. **Grain:** water sample/source/batch × time.

**Входи / provenance:** measured source; analytical method where available; original unit; water source/batch identity; relation to the intended application, коли показник використовується діагностично.

**Межа твердження:** Лужність не є pH і не є жорсткістю. Сама по собі не доводить невдалий захист. Не створює універсальної команди підкислювати воду. Порогів для поливної води тут не переносимо на пестицидне внесення.

**Зв’язки:** indicator.spray_water_ph; indicator.spray_water_hardness; indicator.spray_mixture_ph; practice.protection_application; action.adjust_protection_program.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A8; хімічне розведення понять, без нового агрономічного порога].

#### `indicator.spray_mixture_ph`

**Значення:** Вимір pH приготованого робочого розчину після внесення відповідних препаратів, кондиціонерів, буферів, AMS, підкислювачів чи інших компонентів суміші.

**Одиниця:** pH. **Grain:** application batch × mixture × time.

**Входи / provenance:** actual prepared mixture or representative test; mixture/batch identity; measurement time; relevant components where known; measurement method/device where available.

**Межа твердження:** pH джерельної води не є pH готової суміші. pH суміші сам по собі не встановлює ні ефективності, ні пошкодження культури. Універсальної цільової величини pH тут не створюємо; чинною лишається етикетка та доказ по конкретному продукту.

**Зв’язки:** indicator.spray_water_ph; indicator.spray_water_alkalinity; practice.protection_application; violation.protection_application_conditions_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A7,A9; розведення джерельної води й готової суміші, без універсального цільового pH].

#### `indicator.moa_seasons_with_use`

**Значення:** Число різних спостережених сезонів у заданому періоді, в яких був принаймні один запис застосування визначеного MOA.

**Одиниця:** seasons. **Grain:** field × MOA classification+code × observation period.

**Входи / provenance:** events; seasons covered; classification version; source completeness.

**Межа твердження:** Три не суміжні сезони не є серією довжини три.

**Зв’язки:** indicator.moa_streak_length; violation.moa_rotation_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [G3,N2 §7,N4].

#### `signal.insufficient_target_control`

**Значення:** Результат зіставлення оціненого контролю з явним очікуванням для цього контексту.

**Одиниця:** finding + applicable reference. **Grain:** field/zone × crop × target × treatment/assessment window.

**Входи / provenance:** target_control_efficacy; expected performance rule; adequacy gates.

**Межа твердження:** Не є cause.protection_failure і не має власних історичних грошей.

**Зв’язки:** action.evaluate_protection_efficacy; action.test_pest_resistance.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A1].

#### `signal.suspected_resistance`

**Значення:** Діагностична гіпотеза після перевірки альтернативних пояснень недостатнього контролю.

**Одиниця:** finding / hypothesis. **Grain:** field/population × organism × active/MOA × period.

**Входи / provenance:** control history; exposure/application checks; competing explanations.

**Межа твердження:** Не заповнює state.pest_resistance=PRESENT без відповідного доказу.

**Зв’язки:** state.pest_resistance; action.test_pest_resistance.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N2,N4,A1].

#### `violation.protection_target_match_rule`

**Значення:** Порушення конкретного правила відповідності продукту/методу культурі, цілі та контексту застосування.

**Одиниця:** finding. **Grain:** application × crop × target × rule version.

**Входи / provenance:** actual application; identified target; applicable rule with authority/date.

**Межа твердження:** Немає правила/ідентифікації → UNKNOWN; не робити правового висновку з іноземної агрономічної довідки.

**Зв’язки:** action.adjust_protection_program; practice.protection_application.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `violation.protection_rate_rule`

**Значення:** Порушення явно застосовного правила норми для продукту/формуляції, культури та цілі.

**Одиниця:** finding. **Grain:** application × crop × target × rate rule.

**Входи / provenance:** actual rate; product concentration/formulation; units; rule.

**Межа твердження:** Л/га продукту не дорівнює г/га діючої речовини; пропущена норма не є нулем.

**Зв’язки:** action.calibrate_application_equipment; action.adjust_protection_program.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `violation.protection_application_conditions_rule`

**Значення:** Порушення названої умови застосування або приготування суміші.

**Одиниця:** finding with rule_id. **Grain:** application × condition_rule × time window.

**Входи / provenance:** weather/solution/equipment condition; rule source; actual event.

**Межа твердження:** Не вводить єдиного порога для всіх продуктів; причина порушення й ефект — окремі claims.

**Зв’язки:** practice.protection_application; action.adjust_protection_program.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A6,A7].

#### `violation.required_protection_omission`

**Значення:** Підтверджений пропуск дії, обов’язковість якої встановлено застосовним правилом у відомому контексті.

**Одиниця:** finding. **Grain:** field × crop × target × required window.

**Входи / provenance:** need/risk rule; target evidence; COMPLETE relevant event source; no matching action.

**Межа твердження:** Відсутність препарату в журналі сама по собі не є порушенням; prophylactic need needs its own applicable rule.

**Зв’язки:** action.adjust_protection_program; action.scout_crop.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `exposure.non_carryover_pesticide_exposure`

**Значення:** Контакт культури з поточним застосуванням, перекриттям, заносом або забрудненою сумішшю; без післядії попередньої обробки.

**Одиниця:** agent + dose/contact/route evidence; no generic numeric score. **Grain:** field/zone × crop × agent × event/window.

**Входи / provenance:** application/drift/contact evidence; affected support; timing.

**Межа твердження:** Сам контакт не доводить токсичної дії; історична післядія лишається existing exposure.herbicide_carryover.

**Зв’язки:** cause.non_carryover_pesticide_phytotoxicity; indicator.crop_injury_extent.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A6].

#### `cause.non_carryover_pesticide_phytotoxicity`

**Значення:** Причинний механізм ушкодження культури від поточної пестицидної експозиції, виключаючи legacy carryover scope.

**Одиниця:** effect claim unit; not a preset coefficient. **Grain:** field × crop × year; effect scope includes event+area.

**Входи / provenance:** known compatible exposure; injury; identified/transferred effect evidence.

**Межа твердження:** Не бронює гроші лише за симптомом або перекриттям; не дублює carryover чи downstream crop loss.

**Зв’язки:** exposure.non_carryover_pesticide_exposure; action.adjust_protection_program.

**Гроші:** `ELIGIBLE_ONLY_AFTER_BLOCK_3_4_GATES`. **Підстава:** [N3,N4,A6].

#### `action.scout_crop`

**Значення:** Дія зі встановлення цілі, тиску, фази та пошкодження з явною схемою спостережень.

**Одиниця:** action specification. **Grain:** field/zone × crop × target × planned window.

**Входи / provenance:** diagnostic gap; sampling design; own action evidence.

**Межа твердження:** Не є автоматичним дозволом на застосування або обіцянкою врожайного приросту.

**Зв’язки:** indicator.scouting_observation; existing biotic exposures.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `action.evaluate_protection_efficacy`

**Значення:** Дія з оцінки контролю цілі у визначене вікно після операції.

**Одиниця:** action specification. **Grain:** application × target × assessment window.

**Входи / provenance:** target identity; treatment record; assessment method.

**Межа твердження:** Не призначає повторну обробку автоматично.

**Зв’язки:** indicator.target_control_efficacy; signal.insufficient_target_control.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `action.test_pest_resistance`

**Значення:** Дія з одержання придатного доказу чутливості визначеної популяції до речовини/MOA.

**Одиниця:** action specification. **Grain:** population/sample × organism × agent.

**Входи / provenance:** hypothesis; suitable testing method; sample traceability.

**Межа твердження:** Тест іншого виду/регіону не стає прямим виміром цього поля.

**Зв’язки:** signal.suspected_resistance; state.pest_resistance.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A1].

#### `action.calibrate_application_equipment`

**Значення:** Дія з перевірки фактичної норми, рівномірності й доставки робочого розчину.

**Одиниця:** action specification. **Grain:** machine × setup × application context.

**Входи / provenance:** calibration/coverage evidence; target and product requirements.

**Межа твердження:** Не успадковує ефект захисту; параметри форсунок не є універсальними.

**Зв’язки:** indicator.spray_target_coverage; violation.protection_rate_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A6].

### 5.2. Обробіток та фізичні умови виконання

| canonical_id | Назва | Тип | Самостійне рішення |
| --- | --- | --- | --- |
| `practice.field_traffic` | Фактичний рух техніки | PRACTICE/OBSERVED | Відокремити рух техніки від назви системи обробітку. |
| `practice.residue_management` | Фактичне поводження з рештками | PRACTICE/OBSERVED | Розрізнити дію з рештками та фактичний покрив після неї. |
| `indicator.tillage_depth` | Фактична глибина обробітку | INDICATOR | Перевірити відповідність шару обробітку проблемному шару. |
| `indicator.tillage_pass_count` | Кількість проходів обробітку | INDICATOR | Відокремити інтенсивність проходів від частки сезонів з оранкою. |
| `indicator.ploughing_season_count` | Кількість сезонів з оранкою | INDICATOR | Зберегти зміст legacy оранка_3; окремо розраховувати частку. |
| `indicator.surface_residue_cover` | Покриття поверхні рештками | INDICATOR | Розрізнити стан поверхні, потребу розподілу решток і підготовку насіннєвого ложа. |
| `indicator.soil_penetration_resistance` | Опір ґрунту проникненню | INDICATOR | Відрізнити механічне обмеження шару від властивостей текстури. |
| `indicator.soil_infiltration_rate` | Швидкість інфільтрації | INDICATOR | Відокремити приймання води поверхнею від водоутримної здатності профілю. |
| `state.soil_infiltration_constraint` | Обмеження надходження води у ґрунт | CONDITION/STATE | Розрізнити втрату води на поверхні та малий запас доступної води в профілі. |
| `state.surface_crusting` | Поверхнева ґрунтова кірка | CONDITION/STATE | Відділити кірку від глибокого ущільнення та обрати інший інструмент. |
| `state.seedbed_condition` | Стан насіннєвого ложа | CONDITION/STATE | Розрізнити проблему підготовки посівного шару та налаштування сівалки. |
| `cause.mechanical_root_restriction` | Механічне обмеження росту коренів | CAUSE | Відокремити фізичний бар’єр від кислотного чи гіпоксичного обмеження. |
| `cause.crust_limited_emergence` | Обмеження сходів поверхневою кіркою | CAUSE | Відділити від сухого/холодного старту та низької якості насіння. |
| `violation.soil_workability_rule` | Невідповідність стану ґрунту умовам операції | PRACTICE/VIOLATION | Змінити час чи спосіб виконання без універсального засудження обробітку. |
| `violation.tillage_depth_rule` | Невідповідність глибини обробітку правилу | PRACTICE/VIOLATION | Розрізнити недосягнутий проблемний шар і необґрунтовану надмірну глибину. |
| `action.assess_soil_structure` | Обстежити фізичний стан ґрунту | ACTION | Одержати підставу для фізичного втручання. |
| `action.manage_field_traffic` | Змінити організацію руху техніки | ACTION | Впливати на джерело повторного ущільнення. |
| `action.relieve_verified_compaction` | Усунути підтверджене ущільнення | ACTION | Обирати адресне втручання, а не глибоке розпушування всіх полів. |
| `action.remediate_surface_crust` | Усунути поверхневу кірку | ACTION | Відділити поверхневу допомогу сходам від глибокого обробітку. |

#### `practice.field_traffic`

**Значення:** Задокументовані проходи/колії з прив’язкою до машини, часу й просторового сліду.

**Одиниця:** event record. **Grain:** field/zone × machine × event.

**Входи / provenance:** traffic track; actual axle load/tire pressure if known; soil moisture/time context.

**Межа твердження:** Плановий маршрут не є фактичним проходом; відсутнє навантаження не вигадується.

**Зв’язки:** action.manage_field_traffic; state.soil_compaction.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A2].

#### `practice.residue_management`

**Значення:** Запис подрібнення, розподілу, заробки або видалення решток.

**Одиниця:** event record. **Grain:** field/zone × operation × date.

**Входи / provenance:** operations; residue type; actual treatment.

**Межа твердження:** Назва операції не доводить покриву або ефекту на OM.

**Зв’язки:** indicator.surface_residue_cover; action.residue_management.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A3].

#### `indicator.tillage_depth`

**Значення:** Глибина виконаної операції на названій ділянці.

**Одиниця:** cm. **Grain:** operation × sample/zone/field.

**Входи / provenance:** measurement or explicitly declared/recorded setup.

**Межа твердження:** Налаштування агрегата й вимір фактичної глибини мають різне origin.

**Зв’язки:** practice.tillage_system; violation.tillage_depth_rule.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A3].

#### `indicator.tillage_pass_count`

**Значення:** Число виконаних проходів у визначений період і на визначеній площі.

**Одиниця:** passes. **Grain:** field/zone × observation period.

**Входи / provenance:** events; overlap interpretation; completeness.

**Межа твердження:** Кількість операцій у журналі не завжди дорівнює кількості проходів.

**Зв’язки:** practice.tillage_system; action.adjust_tillage_system.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `indicator.ploughing_season_count`

**Значення:** Кількість спостережених сезонів із наявністю оранки у фіксованому періоді.

**Одиниця:** seasons. **Grain:** field × observation period.

**Входи / provenance:** tillage events; season coverage.

**Межа твердження:** Число сезонів не є часткою або числом проходів.

**Зв’язки:** indicator.ploughing_share; violation.frequent_inversion_tillage.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [G3,N2 §7,N4].

#### `indicator.surface_residue_cover`

**Значення:** Частка визначеної поверхні ґрунту, фактично вкрита рослинними рештками.

**Одиниця:** %. **Grain:** sample/zone/field × date.

**Входи / provenance:** transect/image or explicit estimate; support.

**Межа твердження:** Не дорівнює запасу OM або гарантованій водозберігальній дії.

**Зв’язки:** practice.residue_management; state.seedbed_condition.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A3].

#### `indicator.soil_penetration_resistance`

**Значення:** Вимір опору зондом у визначеному шарі за названим протоколом.

**Одиниця:** MPa. **Grain:** point/profile × depth × date.

**Входи / provenance:** instrument; moisture; depth; repeats; spatial support.

**Межа твердження:** Не тлумачити без умов виміру; не переносити точку на все поле без правила.

**Зв’язки:** state.soil_compaction; cause.mechanical_root_restriction; action.assess_soil_structure.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A2].

#### `indicator.soil_infiltration_rate`

**Значення:** Вимір або оцінка швидкості проникнення води через поверхню за названим протоколом.

**Одиниця:** mm/h. **Grain:** sample/zone × test window.

**Входи / provenance:** infiltration method; initial moisture; spatial support.

**Межа твердження:** Не є AWC, дренажем або причиною посухи сама по собі.

**Зв’язки:** state.soil_infiltration_constraint; action.assess_soil_structure.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A2].

#### `state.soil_infiltration_constraint`

**Значення:** Стан, встановлений зіставленням інфільтрації та явного контекстного правила.

**Одиниця:** finding with rule reference. **Grain:** zone/field × context/window.

**Входи / provenance:** infiltration evidence; surface condition; applicability rule.

**Межа твердження:** Без правила — UNKNOWN; не автоматична cause.water_stress.

**Зв’язки:** cause.water_stress; state.surface_crusting; action.assess_soil_structure.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A2].

#### `state.surface_crusting`

**Значення:** Встановлений стан поверхневого ущільненого/зцементованого шару.

**Одиниця:** finding + measured thickness/strength where known. **Grain:** sample/zone/field × date.

**Входи / provenance:** field observation; layer description; support.

**Межа твердження:** Не виводити з текстури або факту дощу автоматично.

**Зв’язки:** cause.crust_limited_emergence; action.remediate_surface_crust.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A2,A5].

#### `state.seedbed_condition`

**Значення:** Описаний фізичний стан посівного шару: грудкуватість, рівність і придатність розміщення насіння.

**Одиниця:** named observations; no universal score. **Grain:** sample/zone/field × sowing window.

**Входи / provenance:** seedbed inspection; layer; observation protocol.

**Межа твердження:** Не створювати агрегований бал «якості» без окремого методу.

**Зв’язки:** state.seed_soil_contact; action.adjust_seed_placement; action.adjust_tillage_system.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A5].

#### `cause.mechanical_root_restriction`

**Значення:** Причинний механізм обмеження кореневої системи механічним бар’єром у визначеному шарі.

**Одиниця:** effect claim unit. **Grain:** field × crop × year; layer/path scope.

**Входи / provenance:** verified compatible restriction; roots/physical context; identified/transferred effect.

**Межа твердження:** Не дублювати повний downstream водний/поживний ефект або upstream tillage effect.

**Зв’язки:** state.soil_compaction; state.rooting_restriction; action.relieve_verified_compaction.

**Гроші:** `ELIGIBLE_ONLY_AFTER_BLOCK_3_4_GATES`. **Підстава:** [N3,N4,A2].

#### `cause.crust_limited_emergence`

**Значення:** Причинний механізм перешкоджання виходу сходів поверхневим бар’єром.

**Одиниця:** effect claim unit. **Grain:** field × crop × year; affected area/window.

**Входи / provenance:** crusting; sowing/emergence observations; effect evidence.

**Межа твердження:** Не бронювати повну втрату і тут, і під poor establishment.

**Зв’язки:** state.surface_crusting; action.remediate_surface_crust.

**Гроші:** `ELIGIBLE_ONLY_AFTER_BLOCK_3_4_GATES`. **Підстава:** [N3,N4,A2,A4].

#### `violation.soil_workability_rule`

**Значення:** Порушення застосовного правила проведення операції за фактичного фізичного/вологісного стану.

**Одиниця:** finding. **Grain:** operation × field/zone × rule version.

**Входи / provenance:** actual operation; soil condition at operation; defined rule.

**Межа твердження:** Немає даних про вологість/правила → UNKNOWN, не автоматичне порушення.

**Зв’язки:** action.adjust_tillage_system; action.manage_field_traffic.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A3].

#### `violation.tillage_depth_rule`

**Значення:** Порушення визначеного для задачі, ґрунту й агрегата правила глибини.

**Одиниця:** finding. **Grain:** operation × soil layer × rule version.

**Входи / provenance:** tillage_depth; target layer/problem; applicable rule.

**Межа твердження:** Немає єдиної оптимальної глибини для всіх полів.

**Зв’язки:** action.adjust_tillage_system; indicator.tillage_depth.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A3].

#### `action.assess_soil_structure`

**Значення:** Цільова діагностична дія: профіль/корені/опір/інфільтрація за проблемою.

**Одиниця:** action specification. **Grain:** field/zone × depth × diagnostic window.

**Входи / provenance:** diagnostic question; measurement design.

**Межа твердження:** Не дублює action.soil_sampling як автоматично повне агрохімічне обстеження.

**Зв’язки:** state.soil_structure; state.soil_compaction; indicator.soil_infiltration_rate.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4,A2].

#### `action.manage_field_traffic`

**Значення:** Запланована зміна маршрутів, повторного використання колій або навантаження.

**Одиниця:** action specification. **Grain:** field × fleet × season/operation.

**Входи / provenance:** traffic diagnosis; machine/context constraints.

**Межа твердження:** Не є вимогою купити техніку або універсальною нормою тиску.

**Зв’язки:** practice.field_traffic; state.soil_compaction.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A2].

#### `action.relieve_verified_compaction`

**Значення:** Дія проти встановленого проблемного шару з вибором придатного способу.

**Одиниця:** action specification. **Grain:** zone/field × layer × operation window.

**Входи / provenance:** verified location/depth; suitable moisture/method; own action evidence.

**Межа твердження:** Ущільнення не гарантує окупності розпушування; результат оцінюється окремо.

**Зв’язки:** cause.mechanical_root_restriction; action.manage_field_traffic.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N3,N4,A2,A3].

#### `action.remediate_surface_crust`

**Значення:** Окреме втручання проти встановленої кірки з перевіркою ризику пошкодження посіву.

**Одиниця:** action specification. **Grain:** field/zone × crop stage × window.

**Входи / provenance:** crusting and stand state; safe method applicability.

**Межа твердження:** Не автоматичний дозвіл боронувати будь-яку культуру у будь-якій фазі.

**Зв’язки:** state.surface_crusting; cause.crust_limited_emergence.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A4].

### 5.3. Сівба й формування посіву

| canonical_id | Назва | Тип | Самостійне рішення |
| --- | --- | --- | --- |
| `state.seed_physiological_quality` | Фізіологічна якість партії насіння | CONDITION/STATE | Відділити якість насіння від умов ґрунту й виконання сівби. |
| `indicator.seed_germination` | Лабораторна схожість насіння | INDICATOR | Перевірити вихідні характеристики посівного матеріалу. |
| `indicator.seed_vigour` | Сила росту насіння | INDICATOR | Відрізнити результати тестів схожості та стресової здатності до формування сходів. |
| `state.seed_soil_contact` | Контакт насіння з ґрунтом | CONDITION/STATE | Розрізнити погане закриття борозни й загальний дефіцит води. |
| `indicator.seeding_depth_variability` | Нерівномірність глибини загортання | INDICATOR | Відокремити неправильну середню глибину від великого розкиду. |
| `indicator.seed_spacing_variability` | Нерівномірність розміщення насіння | INDICATOR | Відрізнити пропуски висіву від пізнішої загибелі рослин. |
| `indicator.establishment_fraction` | Частка насіння, що сформувала обліковані рослини | INDICATOR | Розрізнити норму висіву і фактичне формування посіву. |
| `violation.seeding_depth_rule` | Невідповідність глибини сівби правилу | PRACTICE/VIOLATION | Вибрати зміну глибини або способу виконання. |
| `cause.seed_viability_limitation` | Обмеження формування сходів життєздатністю насіння | CAUSE | Відокремити насіннєвий фактор від ґрунтового або технічного. |
| `action.assess_establishment` | Перевірити формування посіву | ACTION | Вибрати між спостереженням, допомогою сходам, корекцією наступної операції та оцінкою пересіву. |
| `action.adjust_seed_placement` | Відкоригувати розміщення насіння | ACTION | Адресувати глибину, контакт або просторову нерівномірність. |
| `action.evaluate_reseeding` | Оцінити доцільність пересіву | ACTION | Відокремити діагноз поганого старту від економічного рішення. |

#### `state.seed_physiological_quality`

**Значення:** Стан партії за окремими даними життєздатності/схожості/сили росту.

**Одиниця:** finding; separate underlying metrics. **Grain:** seed lot × sampling/test date.

**Входи / provenance:** lot linkage; germination/vigour tests; relevant rules.

**Межа твердження:** Не об’єднує схожість і vigor в один невизначений бал; не доводить польового ефекту.

**Зв’язки:** indicator.seed_germination; indicator.seed_vigour; cause.seed_viability_limitation.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `indicator.seed_germination`

**Значення:** Частка насіння, що виконала критерій схожості названого лабораторного тесту.

**Одиниця:** % of tested seeds. **Grain:** seed lot × test/date.

**Входи / provenance:** certificate/test; sample and denominator; method.

**Межа твердження:** Не дорівнює польовій появі рослин; сертифікат іншої партії непридатний як прямий вимір.

**Зв’язки:** state.seed_physiological_quality; practice.seeding_rate.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4].

#### `indicator.seed_vigour`

**Значення:** Результат названого тесту vigor для конкретної партії.

**Одиниця:** test-specific unit/scale. **Grain:** seed lot × test/date.

**Входи / provenance:** method-specific test and source.

**Межа твердження:** Різні тести не усереднюються і не переносяться на культуру без правила.

**Зв’язки:** state.seed_physiological_quality; practice.hybrid_selection.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `state.seed_soil_contact`

**Значення:** Встановлений стан контакту на місці розміщення насіння.

**Одиниця:** finding / named observations. **Grain:** seed/sample × row/zone × sowing event.

**Входи / provenance:** seed placement inspection; moisture/residue/clod context.

**Межа твердження:** Не виводити з назви сівалки, no-till або сходів автоматично.

**Зв’язки:** cause.seedbed_moisture_limitation; action.adjust_seed_placement.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A5].

#### `indicator.seeding_depth_variability`

**Значення:** Оголошена статистика фактичної глибини на зіставній вибірці.

**Одиниця:** cm for SD/range or explicit other statistic. **Grain:** sowing event × sampled row/zone.

**Входи / provenance:** actual depths; sample positions; statistic.

**Межа твердження:** Середнє значення не описує розкиду; CV і SD не плутаються.

**Зв’язки:** practice.seeding_depth; violation.seeding_depth_rule; action.adjust_seed_placement.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A5].

#### `indicator.seed_spacing_variability`

**Значення:** Статистика просторового розміщення висіяного насіння за придатним до способу сівби протоколом.

**Одиниця:** cm / CV / skips / doubles, with explicit metric selector. **Grain:** sowing event × row/zone × crop.

**Входи / provenance:** seed positions or verified planter records; statistic; spatial support.

**Межа твердження:** Розташування рослин після сходів не доводить точності висіву насіння.

**Зв’язки:** action.adjust_seed_placement; signal.poor_establishment.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `indicator.establishment_fraction`

**Значення:** Кількість облікованих рослин / фактично висіяних насінин на тій самій площі і для тієї самої події; строк обліку явний.

**Одиниця:** fraction. **Grain:** sowing event × crop × support × assessment date.

**Входи / provenance:** actual sown seed count/rate with valid conversion; established plant count; matching area.

**Межа твердження:** Планова норма не є actual; стебла/пагони не є рослинами; лабораторну схожість не враховувати двічі.

**Зв’язки:** indicator.established_plant_population; action.assess_establishment.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `violation.seeding_depth_rule`

**Значення:** Порушення контекстного правила фактичної глибини розміщення насіння.

**Одиниця:** finding. **Grain:** sowing event × crop × soil/seedbed context × rule.

**Входи / provenance:** actual depth evidence; applicable crop/context rule.

**Межа твердження:** Немає універсального порога; глибина обробітку не є глибиною сівби.

**Зв’язки:** practice.seeding_depth; action.adjust_seed_placement.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N1,N4].

#### `cause.seed_viability_limitation`

**Значення:** Причинний механізм втрати потенційних рослин через непридатність насіння конкретної партії.

**Одиниця:** effect claim unit. **Grain:** field × crop × year; seed lot/path scope.

**Входи / provenance:** lot-linked quality evidence; sowing/establishment context; valid effect estimate.

**Межа твердження:** Не приписувати автоматично весь недостій якості насіння або двічі seedborne disease damage.

**Зв’язки:** state.seed_physiological_quality; action.assess_establishment.

**Гроші:** `ELIGIBLE_ONLY_AFTER_BLOCK_3_4_GATES`. **Підстава:** [N3,N4].

#### `action.assess_establishment`

**Значення:** Дія з обліку густоти, строків та рівномірності сходів і перевірки альтернативних причин.

**Одиниця:** action specification. **Grain:** field/zone × crop × assessment window.

**Входи / provenance:** sowing event; stand sampling design.

**Межа твердження:** Не означає автоматичної потреби пересівати.

**Зв’язки:** indicator.established_plant_population; indicator.emergence_uniformity; signal.poor_establishment.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A4].

#### `action.adjust_seed_placement`

**Значення:** Дія зі зміни конкретних налаштувань/практики загортання й закриття борозни.

**Одиниця:** action specification. **Grain:** planter/setup × crop × field context.

**Входи / provenance:** placement diagnosis; equipment applicability; own action evidence.

**Межа твердження:** Не перетворює назву агрегата чи налаштування на доведений приріст.

**Зв’язки:** practice.seeding_depth; state.seed_soil_contact.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N4,A5].

#### `action.evaluate_reseeding`

**Значення:** Окреме порівняння варіантів збереження/пересіву з явним горизонтом і витратами.

**Одиниця:** scenario/action specification. **Grain:** field/zone × crop × decision date.

**Входи / provenance:** stand state; remaining window; crop response evidence; costs/risks.

**Межа твердження:** Очікувана вигода пересіву не додається до історичних втрат і не є гарантією.

**Зв’язки:** action.assess_establishment; signal.poor_establishment.

**Гроші:** `NOT_A_HISTORICAL_LOSS_OWNER`. **Підстава:** [N3,N4,A4].

## 6. Правила для діагнозу і причинного каскаду

**Захист.** Ціль/тиск → рішення й практика → доставка → спостережений результат контролю → діагностичні гіпотези → установлений механізм шкоди врожаю. Поганий контроль — сигнал, не нова generic `cause.protection_failure`. Причина може бути в цілі, строку, дозі, доставці, новому заселенні, резистентності або іншому факторі. Вони не стають доведеними за самою наявністю сигналу.

**Обробіток.** Практика + умови виконання → стан ґрунту → конкретне обмеження → effect claim. `ploughing`, `no-till`, низька/висока частота проходів не мають універсального знака користі чи шкоди. Root restriction, hypoxia та водний стрес не отримують три повні суми за одну втрату.

**Сівба.** Партія насіння + посівний шар + фактичне розміщення → обліковані сходи. Missing plants, пропуски висіву, загибель та пізні сходи — не взаємозамінні. Норма насіння не є густотою рослин; стебла не є рослинами. `signal.poor_establishment` лишається сигналом, навіть коли кількість рослин достовірно виміряна.

**Правило terminal claim.** Нові Cause slots підпорядковані Block 3: один effect_scope/path, одна забукована сума. Підтримувальні стани, практики, сигнали й проміжні механізми можуть бути численними, але це не збільшує envelope.

**Без зайвих обмежень на зовнішні дані.** Локальна ідентифікація не є єдиним шляхом до ефекту. Придатний зовнішній дослід/модель може підтримати TRANSFERRED_EXTERNAL за відомої сумісної локальної експозиції, оціненої переносності й невизначеності. Каталог цього не блокує, але й не робить сам факт посилання дозволом на гроші.

## 7. Політика методів і доказу

Нове indicator визначає, ЩО вимірюємо. Method/parameter registry визначає, ЯК. Effect evidence визначає, що дозволено стверджувати. Не додаємо універсальних dose, pH-water, emergence, compaction, tillage-depth, disease-severity чи spray-weather thresholds.

`value=null + reason` — допустимий результат. Наявна експозиція не створює effect; новий action має власний evidence claim. `NOT_MEASURED`, `METHOD_UNDEFINED`, `INSUFFICIENT_SAMPLE` не маскуються як негативний результат.

Для `violation.required_protection_omission` потрібна встановлена потреба/застосовне правило і відома повнота джерела відповідних операцій у періоді. Відсутність скаутингу не доводить ні потреби в обробці, ні її непотрібності. Прогнозна потреба, коли її допускає метод, позначається як модельна/правилова, а не польовий прямий вимір.

## 8. Де зупиняється це розширення

Це достатня предметна глибина для погодженого розширення трьох доменів, а не твердження про закриття всієї агрономії. Не створюємо енциклопедію видів, брендів і технологій, універсальні causal multipliers або глобальний FF-score.

Повноту інших доменів перевіряємо на наявність слотів, не на паритет кількості: вода/погода, хімія/живлення, фізика/рельєф, сівозміна вже представлені [N2]. Спеціальні подальші причини пошкодження теплом/морозом, нематодами чи іншими класами не підміняються найближчим неправильним ID. Наявні exposures і коректний UNKNOWN/METHOD_UNDEFINED дозволяють показати відоме без вигаданих причинних грошей.

## 9. Джерельна основа — що підтверджує дослідження, а що є дизайном

IRAC відділяє успадковану зміну чутливості популяції від простого факту застосувань; для оцінки невдачі важливі умови належного використання. Це підтримує розведення repetition, suspected resistance, measured sensitivity і control outcome [A1].

Матеріали University of Minnesota описують залежність фізичних наслідків руху/обробітку від вологості та стану профілю. Вони також не дають універсальної гарантії відповіді на глибоке розпушування. Для нашого дизайну це підстава тримати practice, physical state, root/water mechanism та action окремо [A2,A3].

Purdue/NCH-36 розрізняють дефіцит густоти і нерівномірну появу рослин; матеріал Purdue про germination/emergence окремо розглядає вологу, температуру, контакт насіння та поверхневі перешкоди [A4,A5]. Числові ефекти цих дослідів тут не переносяться в FieldFactor.

Pesticide Environmental Stewardship відділяє доставку на ціль від заносу та описує окрему роль умов робочої суміші. Це підтримує окремі записи delivery/context та crop-contact injury, але не встановлює універсальні параметри для українського господарства [A6,A7].

Матеріали Penn State Extension тримають pH, лужність і жорсткість води як три окремі параметри якості води й описують окремо приготування бакової суміші з буферами та кондиціонерами. Це підстава мати окремі `indicator.spray_water_alkalinity` та `indicator.spray_mixture_ph` [A8,A9]. Числових діапазонів pH з цих матеріалів у FieldFactor не переносимо: [A8] описаний для теплиць і розсадників, а [A9] дає продуктозалежні орієнтири й відсилає до етикетки. Обидва ID додані за результатом незалежного огляду (REVIEW-R01): мова приймання вже вимагала не зливати ці твердження, а канонічних ID під них у чернетці не було.

**ID, кількість сутностей, правила їхнього зв’язування і запропоновані тест-кейси — наш дизайн для FieldFactor. Це не цитата і не готова онтологія із цих публікацій.**

- [N1] Semantic Contract v1.1. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md
- [N2] Canonical Catalog v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md
- [N3] Money Attribution Contract v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md
- [N4] Evidence & Data-State Contract v1.0. https://github.com/Dragonfly-erp/Field-Factor/blob/69e38de5426043618a1d9fdd7b716e8640733b58/docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md
- [G3] Report: критерії.py, особливо _захист_роки / _оранка. https://github.com/Dragonfly-erp/Field-Factor-Report/blob/1ae368170a05d2666dfb494a1a79135a093e7c3e/pipeline/критерії.py
- [A1] IRAC: Introduction to Resistance. https://irac-online.org/training/resistance/
- [A2] University of Minnesota: Soil compaction. https://extension.umn.edu/natural-resources/conservation/agricultural-soil-and-water/soil-compaction
- [A3] University of Minnesota: Tillage implements: purpose and ideal use. https://extension.umn.edu/natural-resources/conservation/agricultural-soil-and-water/tillage-implements-purpose-and-ideal-use
- [A4] Carter, Nafziger, Hicks: Effects of Uneven Seedling Emergence in Corn, NCH-36. https://www.extension.purdue.edu/extmedia/NCH/NCH-36.html
- [A5] Purdue, R. L. Nielsen: Requirements for Uniform Germination and Emergence of Corn, April 2020. https://agry.purdue.edu/ext/corn/news/timeless/GermEmergReq.html
- [A6] Pesticide Environmental Stewardship: Pesticide Drift, Jim Wilson / SDSU. https://pesticidestewardship.org/pesticide-drift/
- [A7] Pesticide Environmental Stewardship: Terminology, water / spray mixture definitions. https://pesticidestewardship.org/terms/terminology/
- [A8] Penn State Extension: A Water Quality Toolkit for Greenhouse and Nursery Production. https://extension.psu.edu/a-water-quality-toolkit-for-greenhouse-and-nursery-production
- [A9] Penn State Extension: Proper Tank Mixing Procedures. https://extension.psu.edu/proper-tank-mixing-procedures
