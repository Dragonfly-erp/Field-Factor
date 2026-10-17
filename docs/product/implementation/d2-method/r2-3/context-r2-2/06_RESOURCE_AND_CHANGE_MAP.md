# R2.2 · Навігатор матеріалів і карта змін

## 1. Функції частин архіву

| Частина | Роль | Як використовувати |
|---|---|---|
| `00_READ_FIRST.md` у корені | Єдиний поточний старт і bounded GO | Прочитати першим; не запускати старі launch-файли як нові команди |
| `R2_2/01_DECISIONS_AND_PRECEDENCE.md` | Нові Owner-рішення й точкові AMENDS | Визначає, що саме змінюється, а що ні |
| `R2_2/02_SHARED_EVENT_AND_TWO_VIEWS.md` | Вибір події, temporal semantics, два режими, history aggregation | Робочі правила для реалізації |
| `R2_2/03_IMPLEMENTATION_PLAN.md` | U0–U6, seams, dependences, результат | Виконувати; не переказувати як новий план |
| `R2_2/04_VISUAL_COORDINATION.md` | Розподіл файлів, пошук visual, обмін між гілками | До першої shared-file зміни |
| `R2_2/05_ACCEPTANCE.md` | Рівні перевірки й чесне завершення | Разом із 48 машинними cases |
| `R2_2/machine/` | Tasks, acceptance, context contract, dependency graph, fixtures, coordination template | Машинна специфікація. Не runtime-профілі врожайності |
| `EVIDENCE/SOURCE_RECEIPT.json` | Які GitHub refs/ділянки читались у цій підготовці | Вихідні докази; не заміна майбутньої live-звірки |
| `PREVIOUS_PACKAGE/` | Усі 144 файли повного попереднього архіву | Незмінна історія, методи, таблиці, калькулятор, тести, первісний супровід |
| `ORIGINAL_ARCHIVE/` | Оригінальний ZIP попереднього пакета | Байтова перевірка/відновлення; Work не мусить розпаковувати вдруге |
| `PACKAGE_MANIFEST.csv`, `SHA256SUMS.txt`, `VERIFY_PACKAGE.py` | Цілісність і навігація | Запуск verifier лише читає файли |

## 2. Швидкий маршрут до попередньої основи

База нижче відносна до `PREVIOUS_PACKAGE/D2_R2_1_CONTEXT_EXTENSION_2026-10-17/`.

| Що потрібно | Шлях |
|---|---|
| Методика №1 | `BASELINE_R2/originals/FIELDFACTOR_D2_01_SOWING_WINDOW_METHOD_DRAFT_2026-10-16.md` |
| Матриця №2 R1 | `BASELINE_R2/originals/FIELDFACTOR_D2_02_DYNAMIC_MATRIX_R1_2026-10-16.xlsx` |
| Докази/гроші №3 | `BASELINE_R2/originals/FIELDFACTOR_D2_03_EVIDENCE_PHYSICAL_MONEY_METHOD_R1_2026-10-16.md` |
| Майстер-план №4 E0–E8 | `CONTEXT/FIELDFACTOR_D2_04_MASTER_IMPLEMENTATION_PLAN_R1.md` |
| Числовий R2 Excel (11 аркушів) | `BASELINE_R2/D2_NUMERIC_RULES_R2.xlsx` |
| Числовий rulebook R2 | `BASELINE_R2/method/NUMERIC_RULEBOOK_R2.md` |
| Машинний R2 та таблиці | `BASELINE_R2/machine/d2_numeric_rules_r2.json`, `BASELINE_R2/tables/` |
| 4D-контекст, G01–G15 та старі контрольні випадки | `ADDENDUM_R2_1/01_METHOD_AUDIT_AND_PROPOSAL.md`, `ADDENDUM_R2_1/02_WORK_INTEGRATION_DELTA.md` |
| Excel R2.1 та граф | `ADDENDUM_R2_1/D2_R2_1_4D_CONTEXT_REVIEW.xlsx`, `ADDENDUM_R2_1/06_4D_DEPENDENCY_GRAPH.png` |
| Числові межі погодження R2.1 | `ADDENDUM_R2_1/03_OWNER_BOUNDARIES.md` |

Повний супровід кожного аркуша/таблиці R2 та R2.1: `PREVIOUS_PACKAGE/02_TABLE_AND_DATA_GUIDE.md`. Реєстр ресурсів старого пакета: `PREVIOUS_PACKAGE/03_RESOURCE_MAP.csv`. Його відносні шляхи рахуються **від PREVIOUS_PACKAGE**, бо старий файл не редагувався.

Історичні R1/Work research/reconciliation/запити/додатки №4 є в `PREVIOUS_PACKAGE/HISTORY_*`. Вони зберігають сенс і попередні аргументи, але не скасовують явні нові AMENDS.

## 3. Чи треба переписувати документи 1–4

**У цьому архіві жоден оригінал не переписаний.** Замість небезпечного масового replace створено адресне доповнення. У майбутньому продуктовому PR Work відображає погоджену delta в чинних документах:

| Документ/частина | Яка delta потрібна | Що лишити |
|---|---|---|
| Методика №1, визначення поточної події | latest — default спільного selector; explicit event поважати; два режими | Культурні/погодні правила |
| Матриця №2 / R2 / R2.1 | Додати context mapping у виконавчий адаптер, не у числові клітинки | Усі параметри, формули, 64 вузли, fixtures |
| Документ №3, показ грошей | Кожен S/F має правильну selected event; portrait не змішує cohorts | Ratio, знак, ціни, BF, LOW/HIGH, non-additivity |
| Майстер-план №4 | Додати U0–U6 і visual coordination як integration delta | E0–E8 та незавершені numeric/4D перевірки |
| Product state/decision log у Git | Короткий append-only запис R2.2-принципів із походженням | Старі DEC і numerical approvals |
| UI contract | Два режими, одна подія, head↔node↔detail consistency | Прийнятий дизайн; не новий planner |

Не вносити всі архівні копії як конкуруючі чинні контракти в Git. Краще один addressed addendum з посиланнями з існуючого маршруту. Технічні імена цього пакета — mapping, не нові canonical Cause/Action IDs.

## 4. Як пов’язано старий і новий план

- U0 — продовження старої технічної звірки E0; не повтор усього наукового огляду.
- U1/U2 — адресне розширення data/event/assembler етапів E1–E5: спільна ціль замість D2-only latest.
- U3 — новий описовий historical portrait на готових історичних результатах.
- U4 — координована frontend-інтеграція; не відновлення закритого редизайну.
- U5/U6 — нові cross-petal тести й final receipt поряд зі старими E7/E8.
- G01–G15, числові профілі 8 культур, межі 4D та реальні acceptance старого пакета не вважаються завершеними тільки через проходження U-кроків.

## 5. Що не включає новий пакет

Нових таблиць crop-response, нових температур/буферів, нового дозволу numerical activation, реального коду FieldFactor, приватної Windows-копії, нового знімка фактів господарства чи фактичного результату production-тестів. Наявні research calculators у старій частині — ті самі незмінені файли. Нові JSON/CSV — виконавчі контракти й синтетичні очікування, не виробничі польові дані.

## 6. Не втратити при переході до Work

Оригінальний ZIP і 144 розпаковані файли перевіряються незалежно. Оригінальні nested manifests залишилися на своїх відносних місцях. Новий manifest описує і legacy-файли, і добавлені документи. Це одна самодостатня передача; Власнику не потрібно окремо переказувати ні зміст двох режимів, ні порядок читання, ні вимогу домовитися з visual-сесією.
