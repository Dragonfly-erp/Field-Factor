# FieldFactor · Покажчик контексту проєкту

> **ІСТОРІЯ, не чинний керівний документ (позначено 23.11.2026).** Усе, написане до 20.11.2026, читати можна, посилатися як на правило — ні (`ПРАВИЛА/02_ПРАВИЛА.md`). Чинні правила — `ПРАВИЛА/02_ПРАВИЛА.md`; чинні рішення — `ПРАВИЛА/03_ЩО_ДІЄ_ЗАРАЗ.md`; один план — `ПРАВИЛА/06_ПЛАН.md`; поточна робота — `ЗАРАЗ.md`.

| | |
|---|---|
| **Статус** | **OPERATIONAL / LIVING INDEX** |
| **Версія** | 1.6 |
| **Дата** | **2026-10-28 · гігієна версій (DEC-074/075): один вхід** |
| **Поточний `origin/main`** | див. `git log` (покажчик не тримає SHA) |
| **Гілки** | працюємо лише в `main` (хвіст PR закрито 22–23.10; STATE, «Межі») |
| **Авторитет** | **навігація.** Це карта, а не контракт |
| **Не змінює** | нічого |

> **ПРАВИЛО ЧИТАННЯ.** Якщо покажчик суперечить залоченому контракту —
> **чинний контракт**, а покажчик помилковий і підлягає виправленню.
> Він каже, **що читати й де воно лежить**, а не що є правдою.

Покажчик **не переказує** контрактів. Формули грошей, онтологія, схема
Decision Case, ворота P4, ролі Case і зональні ворота живуть у своїх документах.

---

## 1. ЧИТАТИ ПЕРШИМ

Порядок має значення: кожен наступний спирається на попередній.

| # | документ | нащо |
|---|---|---|
| 1 | `product/implementation/майстер-план_2026-10-26/15_РОБОЧИЙ_ПОРЯДОК_ЯДРО_І_ЗРІЗИ.md` | **чинний порядок робіт** (DEC-070, DEC-074 п. 4): вертикальні зрізи, ітерації |
| 2 | `product/implementation/майстер-план_2026-10-26/16_ЖУРНАЛ_ІТЕРАЦІЙ.md` | **де ми:** журнал ітерацій і чекліст поточного зрізу |
| 3 | `product/FIELDFACTOR_OWNER_DECISION_LOG.md` | які рішення вже ухвалені — не перевідкривати; рішення живуть лише тут |
| 4 | `product/FIELDFACTOR_DECISION_SYSTEM_STATE.md` | стан одним абзацом · що працює · що далі |

**Далі — за потребою:**

| документ | нащо |
|---|---|
| `product/implementation/майстер-план_2026-10-26/00_ВХІД.md` | **майстер-план 26.10 — карта** (редакція 4, документи 00–17), не порядок |
| `product/implementation/контракт_2026-10-25/` | контракт 25.10 — **лише чинні таблиці й правила**: `00_ВХІД` (правила), 07, 08 (єдиний перелік відкладеного), 10, 11, 13–17 |
| `product/implementation/контракт_2026-10-25/11_ВІЗУАЛЬНЕ_ПОКРИТТЯ.md` | **вигляд:** реєстр погодженого вигляду й одна тека чинних макетів |
| `product/plan/ПЛАН_ЗА_МОДУЛЯМИ.md` | план робіт за модулями, редакція 2 — чекає затвердження Власника (DEC-076) |
| `product/implementation/d1-method/README.md` | вхід D1 (норма висіву) |
| `product/FIELDFACTOR_OWNER_CORE_INTENT_2026-10-06.md` | Owner source: продуктова мета під невизначеністю |
| `product/FIELDFACTOR_WORK_EXECUTION_CONTEXT_V1.md` | межа Work до planning layer і правило gross ≠ net |
| `product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md` | Y0–Y5 та єдине авторитетне визначення PAA |
| `product/FIELDFACTOR_YIELD_REFERENCE_METHOD_AMENDMENT_1_1.md` | поправка `DEC-032`: первинним верхом стає показаний peer-фронтир, `q` — челенджер |
| `product/data/FIELDFACTOR_DATASET_COMPOSITION_MANIFEST_V1.json` | версійований безособовий знімок популяцій; звіряти через `перевірки/склад_набору_даних.py` |
| `product/FIELDFACTOR_REPORT_TO_PLANNING_EXECUTION_AMENDMENT_V1.md` §§12–14 | чинна межа legacy/Y0–Y4/PAA і crosswalk `DEC-029` (порядок робіт у ньому нечинний) |
| `validation/yield-reference/y0/` | Y0 factual snapshot: privacy-safe validation receipt; not a canonical reference method |
| `product/FIELDFACTOR_PRODUCT_DECISION_ARCHITECTURE_V1.md` | що будуємо на рівні продукту |
| `product/FIELDFACTOR_DECISION_CASE_CONTRACT_V1.md` | як спостереження стає дією |
| `product/FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1.md` | як обирається реальний Case P4 і його роль |
| `product/FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1.md` | як Case P4 проводиться і судиться |
| `product/FIELDFACTOR_REPORT_DECISION_FLOW_V1.md` | роль кожного екрана й закон навігації |
| `governance/FIELDFACTOR_WORKING_AGREEMENT.md` | хто що вирішує і в якому порядку |

Архів (`docs/_АРХІВ/`, `робота/_АРХІВ/`) не читати, хіба на прохання Власника (DEC-074 п. 1, DEC-075 п. 7); туди
пішли, зокрема, `DECISION_SYSTEM_ROADMAP_V1` і `MASTER_EXECUTION_PLAN_TO_ZONING_V1` (28.10). Зведення
`CONTRACT_RECONCILIATION_V1` і трасування `DECISION_TRACEABILITY_V1` — `PROPOSED`, **не карта чинності** (розділ 3).

Поруч, у корені репозиторію: **`CLAUDE.md`** — правила роботи
(приватність полів, межа між приватним джерелом і tracked composition
manifest, портативний рантайм, current route перед пакетом і legacy
`docs/звіт/МАРШРУТ.md` як метод/receipt, а не самостійний current order).

---

## 2. ФУНДАМЕНТАЛЬНИЙ АВТОРИТЕТ

Нормативна методологія. Усе інше стоїть на ній.

| документ | статус | предмет |
|---|---|---|
| `FIELDFACTOR_SEMANTIC_CONTRACT_V1_1` | OWNER-APPROVED / LOCKED | онтологія: канонічні типи й межі між ними |
| `FIELDFACTOR_CANONICAL_CATALOG_V1_0` | OWNER-APPROVED / LOCKED | канонічні ID; crosswalk legacy-механізмів |
| `FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0` | OWNER-APPROVED / LOCKED | конверт, причинне володіння, `UNATTRIBUTED`, анти-подвоєння |
| `FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0` | OWNER-APPROVED / LOCKED | координати доказу, стану даних і провенансу |
| `FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0` | OWNER-APPROVED / LOCKED | залочені рішення методу |
| `CANONICAL_CATALOG_EXTENSION_V1_1` | **OWNER-APPROVED / LOCKED** · 2026-09-30 | 55 додаткових **залочених** тожсамостей; життєвий цикл `REGISTER_ONLY`. Суфікс `_DRAFT` у назві файла — історичний слід гілки огляду |
| `MIGRATION_MATRIX_CONTRACT_V1_1` | **OWNER-APPROVED / LOCKED** · 2026-09-30 | матриця переходу legacy → канонічне; той самий слід у назві файла |

> **АВТОРИТЕТ ТОЖСАМОСТІ ≠ ЖИТТЄВИЙ ЦИКЛ РАНТАЙМУ.**
>
> ```
> авторитет тожсамості   183 базових + 55 розширення = 238 ЗАЛОЧЕНИХ
> життєвий цикл          база переважно ACTIVE · розширення REGISTER_ONLY
> ```
>
> `REGISTER_ONLY` = залочена тожсамість, **не підключена до рантайму**. Це не
> `DRAFT` і не «не ухвалено».
>
> `action.*`: **17** базових (`ACTIVE`) + **11** розширення (`REGISTER_ONLY`) =
> **28** залочених тожсамостей дій.
>
> **REGISTERED ≠ OWNER-APPROVED** лишається чинним: присутність ID у реєстрі чи
> в коді сама по собі ухваленим його не робить. Деталі —
> `PRODUCT_DECISION_ARCHITECTURE_V1` §2C.

---

## 3. ПРОДУКТОВИЙ АВТОРИТЕТ

Злиті документи `docs/product/` і їхні ролі.

| документ | статус | роль |
|---|---|---|
| `FIELDFACTOR_PRODUCT_DECISION_ARCHITECTURE_V1` | OWNER-APPROVED / LOCKED | як канонічні сутності рухаються продуктом |
| `FIELDFACTOR_DECISION_CASE_CONTRACT_V1` | OWNER-APPROVED / LOCKED | логічний контейнер спостереження → дія |
| `FIELDFACTOR_REPORT_DECISION_FLOW_V1` | OWNER-APPROVED / LOCKED | ролі стадій звіту, закон навігації |
| `FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1` | **OWNER-APPROVED / LOCKED** | вибір реального Case P4 і ролі: ОСНОВНИЙ · ДОПОМІЖНИЙ |
| `FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1` | **OWNER-APPROVED / LOCKED** | проведення Case P4 і ворота `PASS` / `HOLD` / `FAIL` |
| `FIELDFACTOR_CONTRACT_RECONCILIATION_V1` | **PROPOSED / REVIEW REQUIRED** | аудит чинності; **нічого не скасовує** |
| `FIELDFACTOR_DECISION_TRACEABILITY_V1` | **PROPOSED / REVIEW REQUIRED** | аудит трасування чисел; **нічого не змінює** |

> **MUST.** Два документи зі статусом `PROPOSED` **не є авторитетом**.
> Їхні класифікації (`SUPERSEDE`, `AMEND`, `PARTIAL_SUPERSEDE`) описують,
> що **пропонується**, а не що вирішено.

---

## 4. ОПЕРАТИВНА ПАМʼЯТЬ

Не контракти. Памʼять про стан і процес.

| документ | статус | що дає |
|---|---|---|
| `product/FIELDFACTOR_DECISION_SYSTEM_STATE.md` | OPERATIONAL / LIVING CHECKPOINT | **де ми стоїмо** |
| `product/FIELDFACTOR_OWNER_DECISION_LOG.md` | APPEND-ONLY / LIVING RECORD | **коли і чим ухвалено** |
| `product/FIELDFACTOR_DECISION_TRACEABILITY_V1.md` | PROPOSED / REVIEW REQUIRED | **звідки взялося число** |
| `governance/FIELDFACTOR_WORKING_AGREEMENT.md` | OWNER-APPROVED / OPERATING RULE | **хто вирішує і в якому порядку** |

Жоден із чотирьох не підміняє трьох інших і жоден не стоїть над залоченим
контрактом.

---

## 5. ВІЗУАЛЬНІ ЧЕКПОЙНТИ

Чинний вигляд усієї програми — реєстр `product/implementation/контракт_2026-10-25/11_ВІЗУАЛЬНЕ_ПОКРИТТЯ.md` (одна тека
чинних макетів). Нижче — ухвалені екрани звіту 00–02.

| екран | статус | PR | merge |
|---|---|---|---|
| **00 · Резюме власника** | OWNER-APPROVED візуальний чекпойнт | #11 | `66e157d3` |
| **01 · Реальна картина** | OWNER-APPROVED візуальний чекпойнт | #11 | `66e157d3` |
| **02 · Типи полів** | OWNER-APPROVED візуальний чекпойнт | #12 | `ce7cd2f9` |

> Після ухвалення діє `ВІДТВОРЮВАТИ, НЕ ТЛУМАЧИТИ`. Міняти композицію,
> ієрархію, щільність, формулювання чи взаємодію можна лише окремим GO або
> як виправлення явної технічної поломки.

Екрани **03**, **03.1**, **04**, зони, план і перевірка мають залочені
**ролі**, але **не реалізовані** за злитою архітектурою. Наявність коду не
робить legacy-екран канонічним.

---

## 6. ПОТОЧНИЙ ФРОНТ

Поточний фронт покажчик не тримає: порядок — документ 15, де ми — журнал 16, стан — абзац угорі STATE. Знімок
нижче (до 28.10) — історія.

```
ПОТОЧНА РОБОТА:               зріз З-1 «поле як сутність» (документ 15 §5, журнал 16)
АКТИВНИЙ ПОРЯДОК:             документ 15 (DEC-070, DEC-074 п. 4); майстер-план 26.10 — карта
LEGACY МЕЖА:                  GO-3/GO-4 не розширюють canonical losses/reserve
                              без окремого GO Y5; 80 % = LEGACY COMPARATOR,
                              не канонічний еталон (DEC-030)
НЕ РЕАЛІЗОВАНО:               рушій нового еталона, калібрування
                              господарство × культура — потрібен окремий implementation GO
```

Оперативна позиція, деталі поточних меж і фактів — у
`product/FIELDFACTOR_DECISION_SYSTEM_STATE.md`. Зміст P4, P5A та історичні
чеки зберігаються нижче як історія й не є описом поточного фронту.

Два контракти виконання P4 **залочені** Власником (`DEC-018`): протокол
готовності обирає Case і роль, контракт зрізу проводить Case і судить ворота.
Зміст живе в них — тут він **не переказується**.

> **MUST NOT.** Не вважати авторитетом чернетку виконання чи готовності P4,
> яка не має статусу `OWNER-APPROVED / LOCKED` і не злита. Два залочені
> контракти P4 — авторитет; ревізії до них — ні.

> **MUST.** Поточний фронт читається з
> `product/FIELDFACTOR_DECISION_SYSTEM_STATE.md` разом із
> `REPORT_TO_PLANNING_EXECUTION_AMENDMENT_V1` §§12–14; покажчик лише веде до них.

> **MUST NOT.** Не вважати майбутній стан доведеним. Якщо `main` зрушив
> після цього знімка — перевірити `STATE` і злиті PR, перш ніж діяти.

---

## 7. ЧОГО ТУТ НЕМАЄ НАВМИСНО

Покажчик не містить формул грошей, онтології типів, схеми Decision Case,
змісту воріт P4, зональних воріт і економіки дії. Усе це живе в документах
розділів 2–3, і дублювати його тут означало б завести друге джерело правди.
