# Локальні аудити до Y0 · intake 2026-10-06

| Статус | **PROPOSED / RESEARCH ARCHIVE / NO AUTHORITY** |
|---|---|
| Призначення | зафіксувати, як поводитися з локальними незакоміченими аудитами після merge PR #29 |
| Не робить | не додає Owner-рішення, не змінює LOCKED-контракти, не запускає Y0 |

Оригінали були знайдені як незакомічені файли в окремому dirty worktree.
Їх не перезаписано й не видалено в межах stabilization: це захищає неповʼязану
локальну роботу. Перед перенесенням у Git кожен документ проходить privacy
guard і отримує цей статус, а не статус продуктового контракту.

Три локальні Python-сторожі (`прозорість_даних_звіту.py`,
`картка_поля_дані.py`, `детальний_розбір_факторів.py`) також не перенесені.
Вони очікують незлиті local runtime/API/екранні шви: на фактичному `main`
вони не можуть перевірити чинну реалізацію і дають фальшиві провали. Це
salvage-кандидати для окремої звірки з відновленим пакетом, не active guards
цього PR.

## Класифікація intake

| Локальний документ | Статус для подальшого перенесення | Авторитет після PR #29 |
|---|---|---|
| `FIELDFACTOR_00_02_DATA_POPULATION_AUDIT_V1.md` | research evidence | DEC-021, DEC-024 і dataset composition manifest |
| `FIELDFACTOR_FACTOR_DETAILS_MIGRATION_AUDIT_V1.md` | historical migration evidence | Screen 03 semantic/UI contract; не дублює Owner approval |
| `FIELDFACTOR_FIELD_CROP_YEAR_RESERVE_DATA_AUDIT_V1.md` | **hold for sanitization** | містить заборонені ідентифікатори; не трекати до маскування |
| `FIELDFACTOR_INDEPENDENT_AUDIT_BRIEF_YIELD_LOSS_RESERVE_V1.md` | **hold for sanitization** | містить заборонені ідентифікатори; не трекати до маскування |
| `FIELDFACTOR_SCREEN_03_ENTRY_GATE_AUDIT_V1.md` | research evidence | DEC-022–024 та producer guard Screen 03 |
| `FIELDFACTOR_SCREEN_03_FIELD_READINESS_AUDIT_V1.md` | historical implementation evidence | картка поля / active guards |
| `FIELDFACTOR_SCREEN_03_FIELD_STATUS_AUDIT_V1.md` | historical implementation evidence | Screen 03 semantic/UI contract |
| `FIELDFACTOR_SCREEN_03_MONEY_DECISION_ENGINE_DESIGN_DRAFT_V1.md` | **SUPERSEDED** | Decision Case Amendment 1.2 + Screen 03 semantic/UI contract R1 |
| `FIELDFACTOR_SCREEN_03_MONEY_DECISION_READINESS_AUDIT_V1.md` | historical research | DEC-027 + Amendment 1.2 |
| `FIELDFACTOR_SCREEN_03_TAB_AUDIT_V1.md` | historical visual evidence | Screen 03 semantic/UI contract R1 |
| `FIELDFACTOR_SCREEN_07_FINDINGS_AUDIT_V1.md` | research evidence | DEC-021 route and report contracts |
| `FIELDFACTOR_SCREEN_CATALOG_AND_MIGRATION_AUDIT_V1.md` | research inventory | active route documents and migration decisions |

## Перевірка рішень

Під час intake не знайдено окремого прийнятого Owner-рішення, якого немає в
`FIELDFACTOR_OWNER_DECISION_LOG.md` або чинних контрактах. Формулювання
`OWNER-APPROVED` у локальних аудитах не є самостійним джерелом авторитету;
воно має посилатися на журнал рішень або замінюватися статусом research.

## Наступна безпечна дія

Після merge stabilization PR: окремо відкрити research/archive cleanup,
маскувати два blocked документи, перенести потрібні матеріали під цей каталог
і не відтворювати superseded money draft як активну специфікацію.
