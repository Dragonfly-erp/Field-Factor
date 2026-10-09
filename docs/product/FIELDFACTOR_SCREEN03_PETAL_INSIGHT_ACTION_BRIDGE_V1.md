# FieldFactor · Screen 03 · Пелюстки → інсайти → дії → солвери · V1

| Властивість | Значення |
|---|---|
| Продуктова рамка | OWNER-APPROVED 2026-10-09; чинні рішення Власника, без перегляду дев'яти осей |
| Статус виконання | IMPLEMENTATION CONTRACT / NOT YET IMPLEMENTED; зв'язки й результати потребують тестів |
| Межа | FieldFactor → передпланувальні можливості → вхід солверів; НЕ реалізація самих солверів |
| Авторитет | Підпорядковано Semantic Contract V1.1, Catalog V1.0 + Extension V1.1, Money Attribution V1.0, Evidence/Data-State, Decision Case V1, DEC-026, DEC-027, DEC-030–032 |
| Що не змінює | Y4, P1/P2, ціновий авторитет, canonical ID, схему історичних грошей, 00–02 і затверджену геометрію Screen 03 |
| Джерело рішення | Пряме затвердження Власником 2026-10-09 після перегляду реальної дев'ятипелюсткової діаграми |

## 1. Вихідна мета: FieldFactor думає як агроном

Аграрне виробництво — відкрита, стохастична, біодинамічна система; механізми взаємодіють. FieldFactor не доводить універсальну точну гривню кожного впливу. Він **знаходить і зберігає** факти, сильні сторони, природні обмеження, порушення практики, альтернативні пояснення, ризики й можливості; оцінює можливі наслідки в **грн/га першими** (коли це захищається даними / дослідженням), називає невизначеність, а далі передає **варіанти**, не накази, солверам.

Одна модельна гіпотеза може бути корисним інсайтом без доведеної історичної причинності. Відсутність числа **не видаляє інсайт**, але й не породжує фальшивий нуль або вигадану грошову суму. Позитивна особливість поля — теж інсайт: збереження працюючої практики має бути видимою альтернативою.

Закон руху:
**поле / завершені сезони → факт / патерн → можливі механізми та конкуруючі пояснення → інсайт → канонічні кандидати ACTION → умовна відповідь, ризик і економіка → відповідальний Solver → затверджений план → перевірений факт → навчання**.

## 2. Що означає дев'ять пелюсток

Це **дев'ять діагностичних перспектив**, не дев'ять причин, незалежних леджерів чи солверів. У чинній Tab 4 «Гроші й рішення» кожна пелюстка є вузлом навігації. Радари «Природа / Практика» на інших вкладках — окремі прилади профілю, **їх не переробляємо**.

Ключі, порядок і геометрія nine-petal UI лишаються незмінними. Дві узгоджені зміни назв/підпунктів — тільки після окремої frontend-звірки із затвердженим зображенням: **hybrid «Сорт і гібрид»**, **rotation «Ротація і вибір культури»**. «Відповідність культури полю» — насамперед підпункт rotation і перехресний інсайт для hybrid, water та інших доречних напрямів, а **не** самостійне рішення про культуру в Hybrid Solver.

| key / пелюстка | Головне запитання й діагностичні зв'язки | Головні існуючі canonical ACTION | Власник рішення |
|---|---|---|---|
| hybrid · Сорт і гібрид | Генетика, стиглість, адаптація до води/ґрунту/хвороб; обрана культура — ВХІД від ротації | action.select_hybrid | Hybrid & Rate Solver |
| sowing · Сівба | Дата, густота, глибина, сходи, посівне ложе, холод/волога | action.adjust_sowing_date; action.adjust_seeding_rate | Hybrid & Rate Solver — норма; сезонне планування — строк |
| nutrition · Система живлення | N/P/K/Mg/S, забезпеченість, відповідь, неминучі обмеження та уникнення надмірних витрат | action.adjust_nitrogen_rate; action.correct_phosphorus; action.correct_potassium; action.correct_magnesium; action.correct_sulfur; action.soil_sampling | Nutrition Solver |
| rotation · Ротація і вибір культури | Crop Affinity, попередник, повернення, біологічний тиск, гербіцидна післядія, вибір альтернативи | action.adjust_rotation; action.place_crop | Rotation Solver — **єдиний власник розміщення культури** |
| protection · Система захисту | Реальний тиск, фактична програма, резистентність, післядія, межа доказу ефективності | action.adjust_protection_program; action.rotate_moa; action.avoid_carryover_conflict | Protection Solver; обмеження для Rotation Solver |
| tillage · Обробіток і трафік | Фізика, ущільнення, рештки, seedbed, вода; без подвійного ефекту | action.adjust_tillage_system; action.residue_management | Tillage Solver |
| liming · Вапнування | pH/кислотність, укорінення, доступність P/Mg; перекриття з живленням | action.liming | Nutrition / меліораційне планування |
| water · Водний режим | Погода, дефіцит/надлишок, водоутримання та вразливість культури; дощ сам по собі некерований | Спільні посилання на action.place_crop, action.select_hybrid, action.adjust_sowing_date, action.adjust_seeding_rate, action.residue_management, action.adjust_tillage_system | Обмеження та адаптаційні варіанти **для декількох** солверів; окремого Water Solver не створюємо |
| precision · Точне управління | Валідація зон і економіки uniform vs improved uniform vs zonal, НЕ автоматичний yield bonus | action.soil_sampling; просторовий режим тих самих action.correct_*, action.liming, action.adjust_nitrogen_rate, action.adjust_tillage_system, action.adjust_protection_program | Просторова придатність і спосіб виконання у відповідних солверах / плані |

**Принцип зв'язування:** одна ACTION (canonical action_id) має одного основного **власника остаточного вибору у плані**, але може відображатися в кількох напрямках з різною роллю: PRIMARY_DECISION / DIAGNOSTIC_LINK / CONSTRAINT / SPATIAL_EXECUTION. Повторна поява ACTION не породжує нової дії чи другої вигоди.

## 3. Реєстр інструментів та статус

**28 canonical action IDs уже затверджено за тожсамістю**, хоча в різних життєвих циклах:
- **17 ACTIVE** із Catalog V1.0: усі прямо названі в таблиці пелюсток / міжнапрямних зв'язках: action.adjust_rotation, action.place_crop, action.adjust_sowing_date, action.adjust_seeding_rate, action.select_hybrid, action.liming, action.correct_phosphorus, action.correct_potassium, action.correct_magnesium, action.correct_sulfur, action.adjust_nitrogen_rate, action.rotate_moa, action.avoid_carryover_conflict, action.adjust_protection_program, action.adjust_tillage_system, action.residue_management, action.soil_sampling.
- **11 REGISTER_ONLY** із **OWNER-APPROVED/LOCKED** Extension V1.1 (назва файла історично має суфікс DRAFT): action.scout_crop; action.evaluate_protection_efficacy; action.test_pest_resistance; action.calibrate_application_equipment; action.assess_soil_structure; action.manage_field_traffic; action.relieve_verified_compaction; action.remediate_surface_crust; action.adjust_seed_placement; action.assess_establishment; action.evaluate_reseeding. Усі ID затверджені, але **ще не підключені до виконання** — жоден такий варіант не називати READY.

Зв'язки додаткових 11 як **майбутніх** інструментів:
- Захист: scout_crop, evaluate_protection_efficacy, test_pest_resistance, calibrate_application_equipment;
- Обробіток/вода: assess_soil_structure, manage_field_traffic, relieve_verified_compaction, remediate_surface_crust;
- Сівба/формування посіву: adjust_seed_placement, assess_establishment, evaluate_reseeding;
- Точне управління: calibrate_application_equipment, assess_soil_structure — посилання на ті самі ID, без клонування.

Заборонено створювати \`action.crop_affinity\`, \`action.variable_rate\` або другий канонічний каталог без окремого рішення Власника. **Crop Affinity є інсайтом**, а spatial/VRA — режимом виконання конкретної ACTION.

## 4. Інсайт і Decision Case: один доказ, різні навігаційні шляхи

«Інсайт» — **продуктове представлення/вихід наявного Decision Case**, не новий канонічний semantic type. Реалізувати одну machine-readable мережу:
- **контекст і адреса:** farm / canonical field / crop / completed season / zone (якщо підтримано) / grain; версія даних;
- **спостережене:** measured/observed/derived/stated, позитивний/негативний/нейтральний/UNKNOWN стан; числа й знаменники coverage;
- **тлумачення:** підтримані механізми, сигнали, practice/violation, альтернативні пояснення, можливі взаємодії, часові обмеження;
- **навігація:** direction_keys[] із ролями, link до action_id[], один solver_owner на тип фінального управлінського рішення, рішення чому саме ця ACTION може вплинути;
- **варіанти:** MAINTAIN / INFLUENCE / ADAPT / AVOID_COST / MONITOR / EXPERIMENT із застосовністю, межами дії, залежностями, ризиками, статусом готовності та методом перевірки;
- **економіка:** окремий історичний strict/diagnostic контур і окремий перспективний conditional gross/savings; підстави порівняння, джерела, ціни, UAH/ha low/central/high де defensible, т/га — другорядно, null+reason — якщо ні;
- **простежуваність:** IDs існуючих canonical entities та claims, effect mechanism/overlap-group, action+scope+comparison+season; не створювати дубль одного Case або сценарію через те, що ACTION виведено з різних пелюсток.

**Один Case має бути доступний двосторонньо:** поле → пелюстка → інсайт → ACTION → Solver та ACTION → пов'язані поля/пелюстки/Case. Результати не повинні розходитись за числами на різних екранах.

## 5. Подвійні гроші кожної пелюстки

НІКОЛИ не підміняти одну вісь іншою:
1. **Історичне / діагностичне −грн/га**, лише коли підтримано: суворе Cause-booking з P2 / canonical ledger, або окремо позначена модельна діагностика. Реальний знак врожайності й outperformance зберігати.
2. **Умовна можливість +грн/га**, прив'язана до названого ACTION/альтернативи та джерельної моделі; дохід або уникнена вартість ресурсів — різні типи грошей. Low/central/high — чутливість, НЕ вигадана статистична ймовірність.

Обидва показники можуть співіснувати, бути недоступними або з різних часових горизонтів. **Історичний мінус ≠ майбутній плюс.** Дев'ять оцінок не зобов'язані складатись у yield gap, а сценарії, що перекриваються, не додаються. Немає ціни тієї самої культури або фізичного ефекту — UAH НЕ РОЗРАХОВАНО (не нуль); гіпотеза при цьому залишається.

**UI-інваріант:** на API-backed дев'ятипелюстковій діаграмі чинне \`+N\` є **лічильником доказів**, а не грошовим плюсом. Його не можна перейменувати на гривні. Потрібно явно відображати два різні контури за бекендними полями, не виконувати клієнтських формул і не замінювати подвійний зміст одним випадково вибраним monetary_headline.primary.

## 6. Crop Affinity — перший наскрізний доказ реалізації

**Питання:** чи є підстава розглянути іншу культуру на цьому самому полі?

- Почати з історії field×crop×completed season, порівняння кожної культури з ТІЄЮ САМОЮ культурою на фізично/поведінково підтриманих аналогах у фактичних сезонах, а не з порівняння сирих т/га соняшника й кукурудзи.
- Зберігати n та роки, відсутню культуру як MISSING/UNKNOWN (не поганий результат), погодні й технологічні відмінності, проблеми малого n, альтернативні пояснення. Дозволено попередню гіпотезу/кандидата без причинної ідентифікації.
- Адаптація культури можлива як варіант для Rotation Solver, з урахуванням повернення культури, попередника, herbicide carryover, ґрунту, води та можливості вирощування. Вибір сорту/гібрида — лише ПІСЛЯ вибору культури в Hybrid & Rate Solver.
- Медіанна / типова погода може входити до окремого **майбутнього сценарію**; не змінювати історичний Y4 reference під ФАКТИЧНУ погоду.
- Гроші різних культур не зводити як \`same-crop ΔY × same-crop price\`. Спершу кожна має власний crop-specific physical/revenue basis; різницю за культурами без власних витрат НЕ називати чистим прибутком. Якщо cross-crop валова економіка не має погодженого шва, залишити гіпотезу і названий blocker, не вигадувати новий клас грошей.

Приймальний кейс: соняшник на полі відносно слабший за порівнянні соняшникові поля; кукурудза як правдоподібна альтернатива — інсайт «розглянути», а не припис «посіяти». Відобразити, **звідки** цей висновок і за яких умов він може виявитись неправильним.

## 7. Карта косяків і межа із солверами

Майбутня «карта косяків і можливостей» є **похідною добіркою цих самих Insight/Decision Case**:
- доведені порушення/практики (те, що справді зробили неправильно, якщо є правило);
- природні/сезонні обмеження (не називати «косяком агронома»);
- ризики й можливості поліпшення, у тому числі збереження добрих практик;
- прогалини доказів/збір даних.

Кожен запис зберігає Case ID, версію, причинне/непричинне пояснення, досяжну дію й її solver_owner, окремі історичні/умовні грн/га або named missing. Жодних власних нових порогів, cause engine чи грошей у «карті косяків».

**Solver interface** одержує: candidate_action_id, поля/культури/плани, доказ/припущення/ризики, поля конфліктів, response basis й uncertainty, blocking constraints, spatial eligibility та дані про те, що рішення ще НЕ прийнято. Solver оптимізує в межах власної відповідальності, враховує обмеження від інших Solver; фінальне рішення/норма/продукт/бюджет не є output Screen 03.

## 8. Приймання та порядок фактичної реалізації

**Спочатку завершити PR #61**, не розширювати його новою мережею інсайтів. Це числовий backend: останні зауваження G1–G3 у #61 (грн/га low–central–high; zero-possible exploration; farm config cache) + safe integration із merged PR #60. Суворі історичні суми, Y4, farm prices та прийнятий data snapshot не міняти мовчки.

Наступні окремі bounded implementation PR:
- **FF-A · ACTION-DIRECTION-SOLVER BINDING:** одна machine-readable матриця 9 directions × всі 28 canonical action IDs; на кожному edge роль, механізм/перекриття, status, solver_owner, cross-links; підтвердження 17 ACTIVE + 11 REGISTER_ONLY, tests не допускають cloning/collisions та неправильного owner для place_crop/select_hybrid.
- **FF-B · FIELD INSIGHT/CASE SEAM:** машинний зв'язок observation → interpretation/alternatives → action option → risk/economics/verification, усі 9 напрямів, 133 полів з різною глибиною; реальні 22×120×9 там, де deep data. Один source of truth.
- **FF-C · CROP AFFINITY VERTICAL SLICE:** порівняння всередині кожної культури, реальні field/crop/season дані, сценарні альтернативи, ніякого витоку майбутніх років/чужого господарства, дослідницька економіка лише за погодженим basis.
- **FF-D · NINE-PETAL DUAL MONEY / VISUAL:** тільки після прийнятого backend, Work виконує frontend із збереженням композиції; уточнення двох власником погоджених назв, історія/можливість окремо, гривні перші, точна звірка на localhost, ніякого client arithmetic.
- **FF-E · FINDINGS / COСЯКИ / OPPORTUNITIES:** той самий Case у наступних екранах і плані; без другого двигуна причин, без виконання солверів до їхнього окремого GO.

**Мінімальна перевірка кожного релевантного backend PR:** authoritative source/data snapshot, source-required manifest PASS, isolated farms, temporal/crop/field grain, full 9-key API, 28 IDs stable, precision of scenario ownership, no double money, +/- historical vs prospect, price authority, deterministic output + honest unknown; локальні тести та фактичні польові кейси. Лише Owner погоджує нові суттєві методичні/продуктові зміни. Coordinator review → bounded repair → exact-head true merge → post-merge verification. Візуал — Work, код/агрономія/дані — Claude Code; не паралелити edits to one file.

**Не перетворювати цей документ на самодостатню альтернативну архітектуру**: він виконуваний додаток до чинних залочених контрактів і Owner approval, не override. Ніяких нових canonical ID, другого леджера, нового Y4 або нових Solver алгоритмів у цьому пакеті.
