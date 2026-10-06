# FieldFactor · Покажчик контексту проєкту

| | |
|---|---|
| **Статус** | **OPERATIONAL / LIVING INDEX** |
| **Версія** | 1.3 |
| **Дата** | **2026-10-06** |
| **Поточний `origin/main`** | `e0937e57ee9c12987a968e96983188d6123fa910` |
| **Відкрита реалізація** | PR #29 · Screen 03 pre-planning boundary · OPEN; не є частиною `main` до merge |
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
| 1 | `product/FIELDFACTOR_DECISION_SYSTEM_STATE.md` | де ми зараз · що відкрито · що далі |
| 1a | `product/FIELDFACTOR_OWNER_CORE_INTENT_2026-10-06.md` | Owner source: продуктова мета під невизначеністю |
| 1b | `product/FIELDFACTOR_WORK_EXECUTION_CONTEXT_V1.md` | межа Work до planning layer і правило gross ≠ net |
| 1c | `product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md` | Y0–Y5 та єдине авторитетне визначення PAA |
| 2 | `product/FIELDFACTOR_DECISION_SYSTEM_ROADMAP_V1.md` | порядок робіт і ворота фаз |
| 3 | `product/FIELDFACTOR_PRODUCT_DECISION_ARCHITECTURE_V1.md` | що будуємо на рівні продукту |
| 4 | `product/FIELDFACTOR_DECISION_CASE_CONTRACT_V1.md` | як спостереження стає дією |
| 4в | `product/FIELDFACTOR_MASTER_EXECUTION_PLAN_TO_ZONING_V1.md` | **що робимо далі, у якому порядку й за яких воріт** |
| 4а | `product/FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1.md` | як обирається реальний Case P4 і його роль |
| 4б | `product/FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1.md` | як Case P4 проводиться і судиться |
| 5 | `product/FIELDFACTOR_REPORT_DECISION_FLOW_V1.md` | роль кожного екрана й закон навігації |
| 6 | `product/FIELDFACTOR_DECISION_TRACEABILITY_V1.md` | звідки взялося кожне число |
| 7 | `product/FIELDFACTOR_CONTRACT_RECONCILIATION_V1.md` | що чинне, а що пропонується замінити |
| 8 | `product/FIELDFACTOR_OWNER_DECISION_LOG.md` | які рішення вже ухвалені — не перевідкривати |
| 9 | `governance/FIELDFACTOR_WORKING_AGREEMENT.md` | хто що вирішує і в якому порядку |

Поруч, у корені репозиторію: **`CLAUDE.md`** — правила роботи
(приватність полів, єдине джерело складу бази, портативний рантайм,
«один GO — один коміт», читання `docs/звіт/МАРШРУТ.md` перед пакетом GO).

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
| `FIELDFACTOR_DECISION_SYSTEM_ROADMAP_V1` | OWNER-APPROVED / ACTIVE | один операційний маршрут команди |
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

Станом на знімок `e268f3cd` (після PR #24):

```
НАСТУПНИЙ ФРОНТ РЕАЛІЗАЦІЇ:  НЕ ВИБРАНО
                             наступне — блок рішень / review;
                             новий пакет реалізації вимагає рішення Власника
МЕЖА P4:                     DEC-016 · архітектурний вертикальний зріз
РОЛІ CASE:                   DEC-018 · ОСНОВНИЙ обовʼязковий і нейтральний
                             ДОПОМІЖНИЙ умовний — лише щоб покрити
                             незадіяні обовʼязкові активні шви
ВОРОТА P4:                   ПРОЙДЕНО 2026-10-02 · PR #21 злитий у f2360ef7
                             ворота DEC-019 на P5B · 03 · 03.1 знято.
                             ЗАДОВОЛЕНІ ВОРОТА != ВИДАНИЙ ДОЗВІЛ: реалізація
                             P5B / 03 / 03.1 цим НЕ авторизована
ПАКЕТ 1 / P4:                ЗАКРИТО / PASS · PR #21 · merge f2360ef7
ПАКЕТ 2 / P5A:               MERGED / PASS · PR #24 · merge e268f3cd
АКТИВНИЙ ПАКЕТ РЕАЛІЗАЦІЇ:   немає · далі блок рішень і огляду
ПРОГРАМА ВИКОНАННЯ:          MASTER_EXECUTION_PLAN_TO_ZONING_V1
                             активний пакет — у STATE
P1 (зведення авторитету):    НЕ закрита — документ досі PROPOSED
```

Останнє злиття, що зрушило продуктовий авторитет: **PR #17** — ворота P4 і
просторова опора ґрунту (`DEC-016`, `DEC-017`). Зміст воріт і опор живе в
`product/FIELDFACTOR_DECISION_SYSTEM_ROADMAP_V1.md`,
`product/FIELDFACTOR_DECISION_CASE_CONTRACT_V1.md` і
`product/FIELDFACTOR_OWNER_DECISION_LOG.md` — тут він **не переказується**.

Два контракти виконання P4 **залочені** Власником (`DEC-018`): протокол
готовності обирає Case і роль, контракт зрізу проводить Case і судить ворота.
Зміст живе в них — тут він **не переказується**.

> **MUST NOT.** Не вважати авторитетом чернетку виконання чи готовності P4,
> яка не має статусу `OWNER-APPROVED / LOCKED` і не злита. Два залочені
> контракти P4 — авторитет; ревізії до них — ні.

> **MUST.** Поточний фронт читається з
> `product/FIELDFACTOR_DECISION_SYSTEM_STATE.md`, а не з цього покажчика:
> `STATE` оновлюється щоразу, покажчик — рідше.

> **MUST NOT.** Не вважати майбутній стан доведеним. Якщо `main` зрушив
> після цього знімка — перевірити `STATE` і злиті PR, перш ніж діяти.

---

## 7. ЧОГО ТУТ НЕМАЄ НАВМИСНО

Покажчик не містить формул грошей, онтології типів, схеми Decision Case,
змісту воріт P4, зональних воріт і економіки дії. Усе це живе в документах
розділів 2–3, і дублювати його тут означало б завести друге джерело правди.
