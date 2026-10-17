# Пріоритет джерел, байти, статуси та одна правда

## 1. Рівні авторитету

1. **Поточне рішення Власника 17.10.2026** у `machine/OWNER_NUMERIC_APPROVAL.json`: саме ці п'ять ID тепер `OWNER_APPROVED_EXPERT_LOW`, але `MERGE_GO=NO` і `DEPLOY_GO=NO`.
2. **R2.2 — незмінний продуктовий план:** `PREVIOUS_R2_2/00_READ_FIRST.md`, `PREVIOUS_R2_2/R2_2/01_DECISIONS_AND_PRECEDENCE.md`, `02_SHARED_EVENT_AND_TWO_VIEWS.md`, `03_IMPLEMENTATION_PLAN.md`, `04_VISUAL_COORDINATION.md`, `05_ACCEPTANCE.md`, `06_RESOURCE_AND_CHANGE_MAP.md`. Усі його U0–U6 і межі продовжують діяти.
3. **Єдиний числовий авторитет R2:** `PREVIOUS_R2_2/PREVIOUS_PACKAGE/D2_R2_1_CONTEXT_EXTENSION_2026-10-17/BASELINE_R2/machine/d2_numeric_rules_r2.json`, exact SHA **`3c0811fb1f99b2fe8623b0bde8126e9aaa29ac11997c2e73334fccbeecdef2a6`**, 8 профілів і 64 вузли.
4. **Єдине джерело погоджених нових G01/G02:** `PREVIOUS_G01_G02/machine/01_G01_G02_RULES.json`, SHA у `machine/SOURCE_BYTE_IDENTITIES.json`; референсний псевдокод `PREVIOUS_G01_G02/05_PSEUDOCODE.md`, контрольні погодні ряди й еталонний калькулятор там само. Звідси беруться **всі** нові пороги; це guard, не другий алгоритм урожайної реакції.
5. **Старі R1/R2.1 і первинні джерела** лишаються пояснювальним/аудиторським архівом. Якщо старий PDF/опис суперечить конкретному OWNER-APPROVED LOW числу, не підміняй ним погоджене число мовчки: це інше походження та стадія моделі.

## 2. Як трактувати старі статуси

| Де зустрічається | Історичний стан | Чинний стан |
|---|---|---|
| Оригінал R2 `owner_numeric_signature:null` | На момент складання пакета не було підпису | **Власник погодив exact SHA R2** у рішенні `FF-D2-OWNER-NUMERIC-2026-10-17-01` |
| `10_OWNER_CHOICES.csv`: OC-01 pending, OC-02/03 recommended | Тоді потрібне рішення | **Усі OC-01/02/03 APPROVED_EXPERT_LOW** |
| G01/G02 JSON `EXPERT_NUMERIC_PROPOSAL_NOT_OWNER_APPROVED` | Тоді proposed | **G01/G02 APPROVED_EXPERT_LOW** без зміни джерельного JSON |
| Старий README «numeric activation NOT approved» | На дату первісного випуску пакета | Тепер затверджені **значення**; право на інтеграцію/приймальні тести; **не** автоматичне production deploy |
| Артефакти-еталони R1, штучні weather/field vectors | Тест/пропозиція | Залишаються **synthetic**, а не перетворюються на farm observation |

Це **не** дозвіл змінювати байти старих файлів чи ретроспективно ставити старим документам «вже було погоджено». Overlay — append-only рішення, джерела — immutable.

## 3. Як застосовувати, не створюючи другу правду

Реальний runtime має один екземпляр профільного provider/registry; всередині нього:

- читаються профілі R2 за exact версією та SHA;
- підтверджуються наявні погодження за decision-ID; old proposal-status замінюється **лише у runtime projection** на effective `OWNER_APPROVED_EXPERT_LOW`;
- реалізовується G01/G02 на тому самому профілі при одних температурних входах і в заявлених областях застосовності;
- inherited `settings.temp_run_days=3` — **старий R2-пороговий запуск**, який **не є достатнім** після G01. Не переписуй R2 JSON; у runtime для весняного старту діє G01 `6/9 + 3/3`, а три дні вже містяться в новому правилі;
- inherited G02 cold `7 діб <5°C` збережено, але перший cold marker ще не фінальний без перевірки відновлення тепла;
- економічний результат обчислюється в чинному серверному money path із чинного same-crop price; фронтенд НЕ множить ціну на тонни;
- metadata містять походження `EXPERT_LOW`, crop, event, accepted snapshot, window rule version і джерельний cutoff. Ніяких нових фальшивих фактів.

У цьому архіві `machine/CROP_PROFILE_APPROVAL_INDEX.csv` і `machine/DECISION_PARAMETER_INDEX.csv` — **індекси для звірки**, не конкуренти оригінальних JSON. У коді теж не допускається дубль числового авторитету. Пряма правка Excel R2 чи нова друга «canonical» таблиця цін заборонена.

## 4. Версії й адреса оцінки

- Числове ядро: **`D2-NUMERIC/2.0.0`** (не підміняти назвою архіву R2.3; це ім'я wrapper і рішення, не нові 64 значення).
- Guard алгоритм: **`fieldfactor.d2.g01-g02.review-addendum/1.0`** (без зміни вихідних байтів).
- Owner approval / composition: **`fieldfactor.d2.owner-approved-composition/1.0.0`**; decision-ID `FF-D2-OWNER-NUMERIC-2026-10-17-01`.
- Оцінка прив'язується до **farm × canonical field × crop × harvest year × sowing event × input snapshot**, winter sowing year separately, ціновий snapshot separately.
- Переобчислення при появі нового врожаю створює **нову** оцінку, не перезаписує під виглядом минулої. Будь-яка зміна чисел або guard-параметрів після цього рішення потребує нової numbered override, не silent edit.

## 5. Не змішувати погоду для рішення й погоду для результату

**As-of J/π0/π1**: попередні завершені роки, що були відомі, + факти до дати рішення. Ні G01 cold-return після дати, ні G02 відновлення тепла далі в тому самому target year не можуть бути знанням агронома в цю дату. **Historical complete-year anchor/outcome**: для _іншого_, вже завершеного погодного року full-year можна використовувати для калібрування опор і підрахунку наслідку замороженої політики. Ці шари не підміняють один одного.

Якщо з 2025–2026 target weather немає погодного факту, старі complete 1991–2024 можуть дати позначений `CLIMATE_CONDITIONAL` при допустимій методиці, але не «actual 2026 temperature». `UNKNOWN ≠ SAFE`; `MISSING ≠ ZERO`.
