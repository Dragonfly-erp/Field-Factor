# Контрольне приймання числового погодження, D1/D2 та release-gates

## A. Що перевірено автором цього пакета (без доступу до продуктового runtime)

- Незмінний R2 JSON: 8 культур, **64** вузли відгуку, SHA-256 `3c0811fb...def2a6`.
- Незалежний R2 Decimal-набір: **24** синтетичні числові приклади, **512/512** арифметичних тверджень; існуючий reference-calculator: **731/731** поведінкова перевірка. П'ять contract-only пунктів лишаються `NOT_RUN_IN_PRODUCT`.
- G01/G02: **27/27** очікуваних сценаріїв і **33/33** контрольних твердження, включно із двома незалежними no-lookahead-парами та знаками грошей.
- Погодження Власника: п'ять named IDs, exact-hash прив'язки та статус APPROVED; перевірено локальним окремим overlay-тестом.
- Архів R2.2 та G01/G02 включені байт-у-байт; 168 + 15 первинних файлів розпаковано також без змін. Контроль `VERIFY_COMPLETE_PACKAGE.py`.

**Не перевірено тут:** фактичний checkout/CI, реальні записи Agro Invest, 133 real fields in the running application, prices in private DB, browser DOM/payload, Windows installation, final live D1/D2 linkage. Статуси `NOT_RUN` не стають PASS від цієї таблиці.

## B. Обов'язкові еталонні числа

| ID | Синтетичні умови | Правильний результат |
|---|---|---|
| NUM-01 | WHEAT_W `14 d late`, qA=.94, qB=1, Yobs=6, P=8000 | **S=−0.3829787234 т/га; −3063.83 грн/га** |
| NUM-02 | MAIZE `7 d early`, qA=.98, qB=1, Yobs=6, P=8000 | **S=−0.1224489796 т/га; −979.59 грн/га** |
| NUM-03 | WHEAT_W `7 d late`, qA=.97, qB=1, Yobs=5, P=8000 | **S=−0.1546391753 т/га; −1237.11 грн/га** |
| NUM-04 | BF=7, Δq=.04, P=8000 | **F=+0.28 т/га; +2240 грн/га** |
| NUM-05 | BF min=5.6, max=8.4, Δq=.04 | **+1792..+2688 грн/га** (діапазон умовний) |
| OC03-01 | Tmin=8, Tmax=12, soil=LIGHT, жодної Tsoil | **T*=9°C**, source EXPERT_PROXY |
| OC03-02 | Tmin=8, Tmax=12, soil=MEDIUM | **T*=8°C**, source EXPERT_PROXY |
| OC03-03 | Tmin=8, Tmax=12, soil=HEAVY | **T*=7°C**, source EXPERT_PROXY |
| OC03-04 | Tsoil_measured=11°C за тих самих Tmin/Tmax | **T*=11°C**, без повторного −k |
| OC03-05 | soil=UNKNOWN, air mean=10°C | центрально **8°C**, альтернативи **9/8/7°C**, не measured |
| G01-01 | Коротка березнева 3-добова відлига, потім холод | Історична anchor-кваліфікація **02.05.2020**, а не 18.03, у заданому synthetic scenario |
| G01-03 | Стале тепло, повторний холод 4+ діб у 10-денному хвості | Попередня historical опора **відхилена**, у синтетичному випадку обрана **12.05.2020** |
| G02-01 | 15–21.09 cold, повернення тепла 5+ діб, фінальний cold 20.11 | Historical final marker **20.11.2020** |
| G02-06 | 7 діб холоду 25–31.12, немає 14 діб підтвердження | `G02_TERMINAL_STOP_UNCERTAIN`, не маркер 25.12 |
| ASOF-01 | Два сценарії мають ідентичну погоду до рішення, різну — після | **Однакове рішення станом на дату**, навіть якщо ретроспективні маркери різні |
| MONEY-01 | Є ΔY, немає придатної ціни тієї ж культури | UAH **null**, ΔY зберегти |
| MONEY-02 | Є фактичний запис посіву без дати | Не брати дату зі старішого сезону / погодного ряду; для залежного J/S UNKNOWN/NULL |
| CROSS-01 | D1 показує wheat 2025, D2 latest rape 2026, користувач вибрав wheat 2025 | D2 **wheat 2025** або named-unavailable для цієї події; **не** rape 2026 у цій деталі |
| HISTORY-01 | Є декілька різних культур і років з частковими даними | `Історичний портрет` показує правильне покриття й знаменники, не підсумовує т/га/грн/га |

Точні повні кліматичні вектори — `PREVIOUS_G01_G02/machine/02_SYNTHETIC_DAILY_WEATHER.csv`, очікувані — `03_EXPECTED_BEHAVIOR.json`, реалізований демонстраційний guard — `reference/guard_reference.py` (НЕ продукційний код). R2 повні 24 приклади — `PREVIOUS_R2_2/.../BASELINE_R2/checks/test_vectors.json`. R2.2 48 подій/портрета — `PREVIOUS_R2_2/R2_2/machine/acceptance_cases.json`.

## C. Продуктові gates до ACCEPTED та будь-якого пізнішого GO на реліз

1. **Source/binding:** точна числова версія/хеш і decision-ID; статус approved відповідає лише цим байтам. Пошкоджений SHA => `BLOCKED_VERSION_MISMATCH`, не silently fallback.
2. **Y0/event:** latest/explicit event, crop identity, sowing year/harvest season, пересіва; зміна event не лишає старі гроші. Не використовувати старішу багатшу даними подію як default.
3. **J/G01/G02:** всі 8 культур мають відповідний guard, same crop thresholds, без lookahead; missing critical days -> `UNKNOWN`, не `0`.
4. **S/F:** 64 вузли незмінні; 24 числові приклади; `q` інтерполяція; `S+` тільки за допустимим локальним контрастом; незалежні future π/BF; low/central/high — чутливість моделі, не імовірність.
5. **Економіка:** same-crop farm price із джерелом/датою/ПДВ/basis, область господарства; ніякої другої таблиці цін; 4 читання не складати; Y4/P2 залишити без змін; тільки валова різниця.
6. **Історія/portrait:** результати того самого вибраного сезону у D1/D2, а історичний профіль окремо; знаменники/кількість і статуси даних.
7. **Privacy:** внутрішні оптимальні межі й planner signals не присутні навіть у client JSON/DOM/скритому HTML. У Git не з'являються приватні farm-файли, особові маски або ціни.
8. **Real runtime:** фактичне source-required приймання, зріз 133 полів, наявні записи посіву, кінцеві врожаї, локальний браузер, Windows BAT, CI; чесно позначити кожне `NOT_RUN`.
9. **Visual branch:** зв'язок узгоджених API fixtures із конкретним visual head; не накладати на незатверджений макет чужі зміни JS/CSS.
10. **Release:** exact-head review Власника перед merge. Ніякого автоматичного merge, deploy, update основного Windows чи reset/clean.

## D. Виконання тестів однією командою

`python VERIFY_COMPLETE_PACKAGE.py` — повний перерахунок checksum і збереження 168+15 оригіналів.

`python tests/RUN_ALL_REFERENCE_TESTS.py` — перевірка OWNER approval overlay + копій оригінальних R2 Decimal/behavior та G01/G02 vectors у тимчасовій теці, без редагування source files. Повертає PASS/FAIL та лічильники. **Не означає, що FieldFactor runtime протестовано.**

**Додаткова обов'язкова робота Work** — впровадити ці кейси як справжні Python/JS integration tests у чинній реалізації, а не тільки запускати скопійований reference.
