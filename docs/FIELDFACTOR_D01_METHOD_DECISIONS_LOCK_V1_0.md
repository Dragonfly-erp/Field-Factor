# FIELDFACTOR · D01 Method Decisions Lock v1.0

Status: OWNER-APPROVED / LOCKED
Implementation status: NOT IMPLEMENTED
Locked: 2026-10-01 · Owner decision «Погоджую P01 і P02»
Baseline: Product `main` = `cf34448965e7c90510751a4615ca3990baf06c46`

---

## 1. Статус · повноваження · база

Цей документ закриває два відкриті policy items Каталогу §15 (**D1 / P01** і **D2 / P02**)
і фіксує фінальні методні рішення, потрібні для входу в Блок 6.

**Нормативна база — Блоки 1–5 на Product `main`, і вони цим документом не редагуються:**

| Блок | файл | blob |
|---|---|---|
| 1 | `docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md` | `74f87ea` |
| 2 | `docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md` | `1708f07` |
| 3 | `docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md` | `2048957` |
| 4 | `docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md` | `5299465` |
| 5 | `docs/FIELDFACTOR_CANONICAL_CATALOG_EXTENSION_V1_1_DRAFT.md` | `2a51658` |
| 5 | `docs/FIELDFACTOR_MIGRATION_MATRIX_CONTRACT_V1_1_DRAFT.md` | `197567e` |
| 5 | `docs/FIELDFACTOR_BLOCK5_RECONCILIATION_RECEIPT.md` | `1afdc18` |

Де цей документ фіксує правило, яке **вже** залочене Блоком 3 або 4, він на нього
посилається і нічого не додає. Де він фіксує **нове** рішення — це сказано словом
`НОВЕ РІШЕННЯ`. Розрізняти це обовʼязково: у ревізії D01-R01 три правила були
помилково подані як locked, хоча були винаходом виконавця.

Нових методів і нових питань до Власника документ не створює.

---

## 2. P01 · канонічна політика finding для P / K / Mg / S

**OWNER-APPROVED:**

```
Canonical finding
=
literature / method-compatible sufficiency rule.

Owner / CEC bands
=
SECONDARY_DIAGNOSTIC_COMPARATOR.

NO AVERAGING
between literature sufficiency and Owner/CEC bands.
```

1. **Канонічна сутність не змінюється.** `state.soil_sulfur_supply` та решта лишаються
   тими самими ID (Каталог §15).
2. Первинний `PRESENT / ABSENT / UNKNOWN` дає **застосовне літературне /
   метод-сумісне правило достатності**.
3. Бенди Власника / бенди ємності показуються **поруч, окремим діагностичним
   компаратором**.
4. Дві родини правил **НЕ зводяться** в третій синтетичний поріг. Наявне
   `звести: середнє` для K і Mg більше не є канонічним.
5. Де сумісність джерела або витяжки не встановлена — finding лишається `UNKNOWN`
   або блокується за Контрактом доказів і станів даних (Блок 4).
6. **P01 керує лише виявленням.** Сам по собі він не дає права на історичні
   причинні гроші.
7. Грошові розбіжності від старого вибору порогів — `LEGACY_NONCANONICAL_IMPACT`,
   і вони **не є підставою** цієї політики.

**Спостереження з огляду D01-R01 на 24 рядках протоколу (22 поля, 1 454,2 га),
`UNKNOWN = 0` по всіх чотирьох елементах:**

| елемент | література | бенди Власника | рядків міняють клас |
|---|---|---|---|
| K | 13 із 24 | 13 із 24 | **0 із 24** |
| Mg | **0 із 24** | **18 із 24** | **18 із 24** |
| S | 21 із 24 (≥ 10,4) | — | 2 із 24 |
| P | 2 із 24 (≥ 15) | — | 12 із 24 |

Отже: для калію дві родини на цих даних згодні всюди; **на цьому господарстві P01 —
майже цілком питання магнію**, і саме там первинний finding і секундарний компаратор
мусять стояти поруч без зведення. Для сірки невизначеність витяжки може блокувати
finding незалежно від порога. Для фосфору редакція джерела й витяжка мусять бути
названі явно, а величина ефекту — окрема від порога finding (§9).

---

## 3. P02 · політика вікна сівби

**OWNER-APPROVED:**

```
EVENT-LEVEL TRUTH ONLY in v1.

No binary "systematic violation" threshold in v1.
```

На кожен **поле-рік** зберігається:

```
sowing date
applicable window
IN_WINDOW / OUTSIDE_WINDOW / UNKNOWN
days outside the window
```

На рівні поля й агрегату показується:

```
N outside-window events
out of M observed valid seasons
+ фактичні відхилення в добах, де це корисно
```

**Заборонено** перетворювати «2 сезони поза вікном» у «систематичне порушення»
скритим або розробницьким порогом.

Наявне розробницьке правило `>= 2 сезони поза вікном → систематичний косяк`
(поставлене 27.09.2026, `стоїть_на: ПОРІГ_РОЗРОБНИК`) **RETIRED** як канонічна
політика v1.

Сирі події лишаються дійсними даними. Канонічний ID `violation.sowing_window_rule`
вже відомий (Каталог §15 D2) — знято лише detection threshold.

Майбутнє явне Owner-approved правило повторюваності може зʼявитися пізніше як
**версіонована поправка методу**, не як тихий поріг.

---

## 4. Закон термінальної атрибуції

**Залочено Блоком 3 §10 · підтверджено D01-R01.**

```
money owner
=
Cause whose causal effect matches the effect_scope
of the estimate being booked.
```

`terminal` означає **endpoint ЦЬОГО заброньованого claim**, а не біологічно
найглибший вузол у будь-якому можливому ланцюгу.

**Ніколи не використовувати:**

```
deepest biological node wins
```

`effect_scope` може бути:

```
total
direct
mediated / path-specific
interaction
```

Причинна глибина сама **не бере участі** у виборі власника.

Той самий effect claim не бронюється двічі під жодною назвою (`effect_claim_id`).

**Співіснування upstream і downstream.** Upstream total-effect claim і downstream
path-specific claim можуть співіснувати **лише якщо доказово не перетинаються**.
Якщо перетинаються — бронює один, обраний за §5. Якщо перетин **невідомий** —
спірна частина лишається `UNATTRIBUTED`.

---

## 5. Claim-залежний арбітраж джерел

**Залочено Блоком 4 A12.**

```
SOURCE HIERARCHY IS CLAIM-DEPENDENT.
```

**Універсального правила немає:**

```
LOCAL_IDENTIFIED > TRANSFERRED_EXTERNAL     ← НЕ залочене, НЕ застосовується
```

Прямий локальний вимір має сильний пріоритет для «який pH на цьому полі?», але
**не автоматично** для «яка реакція врожаю на вапнування?» — для другого метааналіз
може бути сильнішим доказом.

Для одного `Cause × grain × effect_scope`:

1. одна оцінка обирається **primary** для грошей за послідовністю арбітражу Блоку 4
   (`DEFINE EXACT CLAIM → REMOVE INVALID → MATCH GRAIN → MATCH TIME →
   MATCH EXPOSURE DEFINITION → DETERMINE WHAT EACH SOURCE ACTUALLY ESTIMATES →
   ASSESS CAUSAL IDENTIFICATION → ASSESS TRANSFERABILITY → ASSESS UNCERTAINTY →
   SELECT PRIMARY → KEEP OTHERS`);
2. альтернативи лишаються `support` / `validation` / `conflict`;
3. якщо захищуваного primary **немає** — спірні гроші лишаються `UNATTRIBUTED`.
   Система показує розбіжність, а не обирає улюблене число молчки.

---

## 6. Недобір претензій → UNATTRIBUTED

**Залочено.**

```
if Σ valid booked Causes < Force envelope
    remainder = UNATTRIBUTED_LOSS
```

Придатні Cause **ніколи** не масштабуються вгору, щоб закрити силу.

`booked = 0` і `unattributed = повний конверт сили` — **дійсний стан**, а не збій.

---

## 7. Надпретензія · низхідний cap

**НОВЕ РІШЕННЯ · OWNER/METHOD LOCK.** Блок 3 §16 залочив *напрям* (тільки вниз,
`booked_amount <= raw_effect_estimate`, upward normalization заборонена) і
*поля запису*, але **не формулу розподілу**. Формула нижче затверджується як
правило FieldFactor v1.

**Передумова — усі шість пунктів обовʼязкові:**

```
1. claims are money-eligible
2. duplicate claims removed
3. overlapping causal / cascade claims resolved
4. overlapping interaction claims resolved
5. grain compatible
6. remaining claims are demonstrably non-overlapping
```

Якщо після цього:

```
Σ raw_effect_estimate > available Force envelope
```

то:

```
cap_factor = available_force_envelope / Σ raw_effect_estimate

booked_amount_i = raw_effect_estimate_i × cap_factor

0 < cap_factor <= 1
```

**Обовʼязкові поля запису:**

```
raw_effect_estimate
booked_amount
cap_factor
capped_by_envelope = true
```

**Правило DOWNWARD ONLY.** Його **заборонено** застосовувати, коли

```
Σ raw_effect_estimate <= envelope
```

У цьому разі:

```
cap_factor = 1
remaining envelope → UNATTRIBUTED
```

**Чому це не легасі-нормалізатор:**

- у чисельнику й знаменнику — **дійсні оцінки причинного ефекту**, а не асоціативні
  ваги;
- множник **ніколи не перевищує 1**;
- він **ніколи не наповнює** недобраний конверт;
- діагностичні та `RULE_ONLY` claims **не входять у знаменник**.

Легасі-шлях `вага → частка = вага/Σваг → грн = бюджет × частка` з дотягуванням суми
до бюджету **скасований**: він робив `частка_названого = 100 %` у всіх трьох силах
і робив `UNATTRIBUTED_LOSS` структурно неможливим.

---

## 8. Округлення

**Залочено.**

Округлення показу **ніколи не змінює власності атрибуції**.

**Жодна Cause не отримує залишок округлення.** Наявна поведінка 03-2, де залишок
віддається найбільшому механізму, скасована.

Уся звірка виконується в неокруглених величинах; залишок узгодження лишається
`UNATTRIBUTED` або суто презентаційним за контрактом леджера.

---

## 9. Матриця активації · ґрунт

Це **матриця активації реалізації**, не постійне наукове твердження. Стан доказу
може змінитися пізніше версіонованою поправкою.

```
money-ready soil Causes at D01 close: 0
```

| механізм | finding | гроші | що закриває |
|---|---|---|---|
| **P** (Г3) | поріг придатний за умови P01 і **явної** редакції джерела та витяжки | `TRANSFERRED_EXTERNAL_CANDIDATE` / `BLOCKED_FOR_MONEY` | явна ефект-модель із джерела: точний датасет або крива · культура й контекст · сумісність витяжки · оцінка ефекту або функція відгуку · low/central/high · `transferability_state` · відображення локальної експозиції · відсутність дублювання з кислотністю |
| **pH** (Г1) | придатний | `DIAGNOSTIC_ONLY` | валідований місток «обмінна кислотність ↔ насиченість алюмінієм» або пряма калібровка на `H_percent`; підстава стелі втрати |
| **K** (Г4) | придатний | `DIAGNOSTIC_ONLY` | ефект-модель; поріг за P01 більше не є середнім двох систем |
| **Mg** (Г5) | придатний, із секундарним компаратором поруч | `DIAGNOSTIC_ONLY` | ефект-модель; стеля втрати без джерела |
| **органіка** (Г7) | придатний | `DIAGNOSTIC_ONLY` | напрям причинності (джерело сам його не розводить); доведення неперетину з водним стресом за законом §4 |
| **S** (Г6) | **блокований, де витяжка невідома** | `BLOCKED` | лабораторія називає метод витяжки; інакше сумісність одиниць не встановлюється ні в який бік |
| **N** legacy Г2 | прапорець | `BLOCKED` | **не мапиться прямо на `cause.nitrogen_limitation`** (Блок 5 §5.6); наявний внутрішній rule-шлях не дає права на історичні причинні гроші |

**Ключове розділення, яке мусить пережити цей документ:** поріг ґрунтового тесту —
це точка **виявлення**, а не функція **величини ефекту**. Наявна реалізація виводить
кривизну з порога, тому зміна лише порога змінює заявлену причинну втрату в кілька
разів. Це і є підстава тримати ґрунт на нулі money-ready.

---

## 10. Матриця активації · погода

| компонент | роль |
|---|---|
| 30-річна кліматична норма | `EXPOSURE_INDEX_ONLY` |
| climate percentile / drought rank | `DIAGNOSTIC / EXPOSURE SEVERITY` — **НЕ множник грошей** |
| `cause.water_stress` через FAO-33 Ky | `TRANSFERRED_EXTERNAL_CANDIDATE` |

Persentile — емпіричний ранг, перемаслений у `[0,1]`; калібрування «ранг → врожай»
під ним немає. Множення на нього вже каліброваного водного доданка масштабує ефект
удруге нескаліброваним числом. Заборонено в грошах.

**Активація `cause.water_stress` вимагає per-Cause гейта доказу й переносності:**

```
локальна експозиція / стан сумісні
означення ETa / ETm сумісне з обраним ефектом FAO
Ky культури та фази застосовний
невизначеність і провенанс записані
БЕЗ масштабування на climate percentile
```

`indicator.shared_year_effect` грошей не бронює (Блок 3 §5.7): спільний ефект року
не є чистою погодною причиною.

---

## 11. Матриця активації · технологія

Наявні контрасти **всередині культура × рік × тип поля**:

```
ASSOCIATION_ONLY
```

**Дозволено:** діагностична пріоритизація · генерація гіпотез ·
конфаундер-свідомий показ · вибір доказу та моделі ефекту ·
виявлення прогалин виміру.

**Не дозволено:** канонічне історичне бронювання Cause.

Стратифікація по типу поля — справжнє виправлення конфаундера порівняно з пуленим
контрастом, але **не** identification design: немає ефекту поля, коваріатів поза
стратою, кластера на поле, кількісної невизначеності.

`T1` / `T2` лишаються `SIGNAL_ONLY` (Блок 5 §5.6).

**Блок 6 МУСИТЬ мати право віддати інфраструктуру з залишком сили «технологія» в
`UNATTRIBUTED`.** Майбутній within-field / FE дизайн ідентифікації — **опційне
дослідження**, а не передумова інфраструктури Блоку 6.

---

## 12. Провенанс параметрів і прогону

Наявні upstream-шаблони придатні до повторного використання, але **записи
атрибуції не несуть повного походження**.

Реалізація Блоку 6 мусить протягнути або створити щонайменше:

```
method_id
method_version
parameter_set_id
parameter_version
parameter_hash

product_code_sha
report_code_sha

data_snapshot_id / hash
cohort_definition
time_window

valuation_method
price_source
price_date
```

Кожна грошова атрибуція мусить розвʼязувати ці поля до незмінного або
версіонованого джерела.

Це **інженерна вимога всередині Блоку 6**, не відкрите питання до Власника.

---

## 13. Готовність інфраструктури проти готовності грошей по Cause

Два різні поняття, і їх не можна змішувати.

### BLOCK-6 INFRASTRUCTURE READINESS

```
READY
```

Підстави: Блоки 1–5 залочені · D00 звірка завершена · локальна робота збережена ·
D01 методна адʼюдикація завершена й виправлена · **P01 закритий** · **P02 закритий** ·
семантика леджера визначена · **низхідний cap залочений** · непідперті гроші можуть
безпечно лишатися `UNATTRIBUTED`.

### PER-CAUSE MONEY READINESS

Незалежна від готовності інфраструктури.

Cause бронює гроші **тільки** коли проходять її власні гейти доказу й переносності
за Блоком 4.

**Блок 6 НЕ МУСИТЬ вимагати, щоб кожна Cause була money-ready.**

Нуль придатних Cause claims для сили — **дійсний стан**:

```
booked = 0
unattributed = full Force envelope
```

---

## 14. Негативні контролі

Кожен із них мусить лишатися хибним у реалізації.

```
 1. literature threshold != causal effect magnitude
 2. finding PRESENT != Cause money permission
 3. deepest node does not automatically own money
 4. local evidence does not automatically beat external evidence
 5. same effect_scope cannot be booked twice
 6. association / rule-only does not book historical causal money
 7. climate percentile does not multiply money
 8. under-claimed Force is NOT normalized upward
 9. over-claimed valid non-overlapping Causes may be capped only downward
10. diagnostic claims are excluded from cap denominator
11. rounding residual does not go to the largest Cause
12. P01 does not average literature and Owner/CEC thresholds
13. P02 does not create a hidden >=2-seasons "systematic" rule
14. zero money-ready Causes is a valid state; remainder remains UNATTRIBUTED
15. G2 legacy N does not map directly to cause.nitrogen_limitation
```

---

## 15. Цей документ не реалізує рантайм

```
Implementation status: NOT IMPLEMENTED
```

Не змінено й не запущено: рантайм · формули · коефіцієнти · конфіги JSON ·
набори даних · UI · тести · згенеровані виходи · розрахункові гроші · деплой.

Не інтегровано локальні pending-коміти Report. Не змінено `app/core/механізми.py`,
`groups.py`, Radar A/B, екран 04, 03-2. Не перейменовано жодного locked canonical ID.
Блок 6 цим GO не починався.

Затвердження тут — це затвердження **методу й політики**, не реалізації. Жодного
дозволу перемикати рантайм із цього lock не випливає.
