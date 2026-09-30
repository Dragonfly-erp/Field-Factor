FIELDFACTOR SEMANTIC CONTRACT v1.1
Block 1 · Ontology

Status: OWNER-APPROVED / LOCKED
Approved: 2026-09-30
Scope: semantic architecture only
Implementation status: NOT IMPLEMENTED BY THIS DOCUMENT

---

Цей документ визначає семантичні типи та їхні межі. Він не мігрує існуючі
реєстри, не змінює алгоритми грошової атрибуції та не означає, що поточний код
уже відповідає цьому контракту.

---

## 0. Межа з іншими контрактами

Цей документ **не замінює** і **не суперечить**:

| документ | про що він | межа |
|---|---|---|
| `docs/policy_v2/01_КОНТРАКТ.md` | канонічний атом підпису числа (`value · state · method · coverage · evidence_strength · decision · limit`), сім шарів фактора поля, три осі рішення | він каже, **як підписане число**; цей документ каже, **чим є сутність, до якої число належить** |

Перетин один — `coverage` і `evidence_strength`. Обидва документи вимагають, щоб
вони були **різними полями**, і це вимога не змінюється.

---

# 1. Базовий принцип

FieldFactor **не має** одного дерева виду:

```
СИЛА → ПРИЧИНА → ПОКАЗНИК → РІШЕННЯ
```

Це семантично неправильно.

FieldFactor має кілька різних сутностей, пов'язаних між собою:

```
ПОКАЗНИК → СТАН / ЕКСПОЗИЦІЯ
ПОКАЗНИК → ПРАКТИКА / ПОРУШЕННЯ
СТАН / ЕКСПОЗИЦІЯ → ПРИЧИННИЙ МЕХАНІЗМ → РЕЗУЛЬТАТ
ПРАКТИКА / ПОРУШЕННЯ → ПРИЧИННИЙ МЕХАНІЗМ → РЕЗУЛЬТАТ
ДІАГНОСТИЧНИЙ СИГНАЛ → вказує, де шукати причину
ДІЯ → впливає на стан / практику / причину
ДОКАЗ → підтримує конкретне твердження або зв'язок
СИЛА → окремий верхньорівневий кошик атрибуції
```

Правило: **один канонічний ID має один семантичний тип.**

---

# 2. Canonical semantic types

### Агрономічні

```
CAUSE

CONDITION
  STATE
  EXPOSURE

INDICATOR

SIGNAL

PRACTICE
  OBSERVED
  VIOLATION

ACTION

EVIDENCE
```

### Фінансова атрибуція

```
FORCE
UNATTRIBUTED_LOSS
```

### Навігація

```
DOMAIN_TAG
```

### Обов'язкові metadata / contracts, але НЕ semantic entity

```
COVERAGE
FINDING_STATE
GRAIN
ALLOCATION_RULE
```

---

# 3. FORCE

**Force — верхньорівневий кошик розкладу втрати.**

Він відповідає на питання:

> куди allocation rule відніс частину загального недобору?

Force **не** є твердженням, що відповідна категорія є незалежною чистою
агрономічною причиною.

Поточні labels:

```
погода
ґрунт
технологія
```

є назвами **model buckets**, а не доказом чистої причинності.

### Факт із поточного методу, який фіксується тут

- **«погода»** містить воду + shared year effect;
- **shared year effect** може містити не тільки метеорологічні явища, а й те,
  що господарство однаково зробило в конкретному році;
- **«ґрунт»** поточного розкладу є stable field effect;
- **«технологія»** поточного розкладу є residual field × year.

Отже:

```
FORCE ≠ PURE AGRONOMIC CAUSE
```

---

# 4. ALLOCATION RULE

**Критичний lock.**

Реальні агрономічні механізми можуть перекриватися. Взаємно виключними мають
бути **ГРОШІ** верхньорівневого розкладу.

Виключність створюється не назвою Force, а явним:

```
allocation_rule_id
```

Обов'язковий invariant:

```
TOTAL_LOSS = Σ FORCE_LOSS
```

у межах визначеного правила округлення.

Майбутня реалізація повинна мати програмну перевірку:

- version / rule;
- inputs;
- відсутність подвійного віднесення гривні;
- exact reconciliation;
- rounding policy.

**У цьому документі нічого з цього не реалізовано.**

---

# 5. INDICATOR

**Indicator — виміряне або розраховане значення.**

Приклади:

```
pH = 4.8
K = 90 mg/kg
OM = 1.7 %
ETa/ETc = 0.61
soil temperature = 7 °C
K2O balance = −14 kg/ha
sowing date
```

Indicator сам по собі **не є**:

- cause;
- problem;
- violation;
- action.

---

# 6. CONDITION

Один тип із двома subtype.

## 6.1 STATE

**Що поле або його середовище собою являє.**

```
acidic soil
low K
low organic matter
light texture
low CEC
relief
zone heterogeneity
```

## 6.2 EXPOSURE

**Що посів пережив у конкретному сезоні або фазі.**

```
cold start
dry start
drought during critical phase
heat exposure
high VPD
```

**Condition описує умову, не механізм втрати.**

---

# 7. CAUSE

**Cause — конкретний фізичний / фізіологічний / біологічний / агрономічний
механізм, через який condition, exposure або practice може змінювати result.**

### Приклад розведення

```
pH 4.8
= INDICATOR

acidic soil
= CONDITION

acid-related root stress / Al toxicity / nutrient availability restriction
= CAUSE

liming
= ACTION
```

### Для Cause концептуально потрібні

- input condition;
- mechanism;
- direction;
- affected result;
- evidence;
- grain;
- coverage.

---

# 8. SIGNAL

**Signal — diagnostic pattern, а не причина.**

Особливо фіксується:

```
«Культура не під поле»
«Культура слабка на масиві»
```

мають трактуватись як **diagnostic signals**, якщо вони лише виявляють патерн
результату і не встановлюють механізм.

Правило:

```
strong association ≠ cause
yield pattern ≠ cause
```

---

# 9. PRACTICE / VIOLATION

**Practice — що господарство реально зробило.**

```
seeding rate
sowing date
crop return
N rate
tillage
repeated DMI use
```

**Violation** виникає тільки через:

```
PRACTICE × EXPLICIT RULE
→ compliant / violation
```

### Жорстка межа

```
what field HAS
→ CONDITION

what farm DID
→ PRACTICE

whether what farm did violated an explicit rule
→ VIOLATION
```

**Violation сам по собі не є доведеним причинним ефектом.**

---

# 10. ACTION

**Action — майбутнє управлінське втручання.**

Action **не** є рівнем причинного дерева.

Зв'язок:

```
CAUSE ↔ ACTION
```

**many-to-many.** Одна Cause може мати кілька Actions. Одна Action може
працювати з кількома Conditions / Causes.

---

# 11. EVIDENCE

**Evidence — підстава довіри до твердження або relationship.**

```
local measurement
model
local association
field trial
external research
normative source
agronomic rule
Owner-approved rule
```

### Критичне правило

```
EVIDENCE ≠ COVERAGE
```

- **Evidence** відповідає: наскільки і чому віримо?
- **Coverage** відповідає: чи взагалі мали дані, щоб перевірити?

---

# 12. COVERAGE

Coverage — **обов'язкове metadata твердження**.

Canonical states:

```
COVERED
MISSING_DATA
NOT_APPLICABLE
```

Правила:

```
MISSING_DATA ≠ FALSE
MISSING_DATA ≠ ZERO
MISSING_DATA ≠ NO_PROBLEM
NOT_APPLICABLE ≠ MISSING_DATA
```

---

# 13. FINDING_STATE

Canonical states:

```
PRESENT
ABSENT
UNKNOWN
NOT_APPLICABLE
```

Invariant:

```
coverage = COVERED
→ finding = PRESENT | ABSENT

coverage = MISSING_DATA
→ finding = UNKNOWN

coverage = NOT_APPLICABLE
→ finding = NOT_APPLICABLE
```

---

# 14. UNATTRIBUTED_LOSS

Окремий canonical financial attribution type.

**Значення:** втрата існує у Force envelope, але поточні дані, докази й метод не
дозволили чесно приписати її конкретній Cause.

Це **НЕ**:

- zero;
- error;
- hidden residual;
- unknown cause invented as entity;
- суміш слабких причин;
- число, яке треба примусово роздати.

Обов'язковий invariant для кожної Force:

```
FORCE_LOSS
=
Σ ATTRIBUTED_CAUSE_LOSS
+
UNATTRIBUTED_LOSS
```

Приклад:

```
Force = 47.5 млн
named attributed causes = 7.5 млн
UNATTRIBUTED_LOSS = 40.0 млн
```

**ЗАБОРОНЕНО:**

- нормалізувати 7.5 → 47.5;
- роздувати причинні ваги до 100 %;
- приховувати 40;
- вигадувати cause для закриття залишку.

---

# 15. ГРОШІ: CALCULATION BASIS ≠ MONEY OWNER

Окремий принцип.

Гроші **можуть** математично рахуватись через:

- Indicator;
- Condition;
- Practice;
- model;
- response curve.

Але це **не означає**, що ці сутності є власниками причинної втрати.

### Приклад

```
H saturation / pH indicator
→ response function
→ estimated yield loss
→ UAH
```

Тут Indicator є:

```
calculation_basis
```

а відповідний Cause є:

```
money_owner
```

Отже:

```
INDICATOR CAN CALCULATE MONEY
INDICATOR CANNOT OWN CAUSAL LOSS MONEY
```

---

# 16. Money ownership

```
FORCE
  may own money as envelope = YES

CAUSE
  may own attributed loss = YES
  subject to future Money Contract

UNATTRIBUTED_LOSS
  may own residual money = YES

INDICATOR
  may be calculation basis = YES
  may own causal loss = NO

CONDITION / EXPOSURE
  may be calculation basis = YES
  may own causal loss = NO

PRACTICE / VIOLATION
  may be calculation basis = YES
  may own causal loss directly = NO

SIGNAL
  may be statistical input = YES
  may own causal loss = NO

ACTION
  may have cost / expected benefit / ROI
  may own historical loss = NO

EVIDENCE
  money owner = NO

DOMAIN_TAG
  money owner = NO
```

---

# 17. Два різні economic contours

Не змішувати:

```
LOSS ATTRIBUTION
```

та:

```
DECISION ECONOMICS
```

Action може мати cost, expected gain, ROI, payback. Але:

```
ACTION_COST ≠ LOSS_ATTRIBUTION
```

---

# 18. CAUSAL CASCADE

Дозволені causal chains:

```
low OM
→ lower available water
→ water stress
→ yield loss
```

або:

```
acidic soil
→ root restriction
→ P availability restriction
→ yield loss
```

Але: наявність causal relation **не** дає кожному вузлу право незалежно
отримати повну суму втрати.

Правила фінансового каскаду — **Block 3**, не цей документ.

---

# 19. PLANE / ПЛОЩИНА

Рішення Власника:

```
PLANE IS NOT A CANONICAL SEMANTIC ENTITY
```

**Причина:** у поточному продукті слово вже має конфліктні значення і місцями
просто дублює Force.

Для навігації дозволений необов'язковий:

```
DOMAIN_TAG
```

наприклад:

```
water
nutrition
soil_physics
rotation
protection
sowing
```

Domain tag:

- many-to-many;
- не визначає Force;
- не визначає Cause;
- не отримує грошей.

---

# 20. Не створювати окремі типи

```
MECHANISM = CAUSE
```

- `criterion` — detection / calculation rule, не semantic entity;
- `problem` — UI term, за яким мусить стояти реальний canonical type;
- `radar axis` — representation / aggregation, не semantic truth.

---

# 21. GRAIN

Кожне твердження повинно мати grain:

```
farm
farm × year
field
zone
field × year
field × crop
field × crop × year
operation/event
phenological phase
```

**Не дозволяється непомітне перенесення твердження між grain.**

---

# 22. Незмінні invariants

1. One canonical ID = one semantic type.
2. Indicator ≠ Condition.
3. Condition ≠ Cause.
4. Signal ≠ Cause.
5. Practice ≠ Cause.
6. Violation ≠ proven causal effect.
7. Action ≠ Cause.
8. Evidence ≠ Coverage.
9. Missing data ≠ zero.
10. Missing data ≠ absence.
11. Force ≠ pure agronomic cause.
12. Real causal mechanisms may overlap.
13. Force money buckets may not overlap.
14. Financial exclusivity is created by explicit Allocation Rule.
15. Indicator may calculate money but may not own causal loss.
16. Cause owns only explicitly attributed loss.
17. Unexplained residual MUST become `UNATTRIBUTED_LOSS`.
18. `Force = attributed causes + unattributed`.
19. Never normalize named causes merely to close Force to 100 %.
20. Never hide residual.
21. Action economics ≠ loss attribution.
22. UI cannot change semantic type.
23. Radar / criterion / screen / card are representations, not ontological
    authorities.

---

# 23. NOT DONE BY THIS CONTRACT

- не класифіковано всі поточні 17 / 25 / Radar A / Radar B / Screen 04 entities;
- не створено canonical mechanism catalog;
- не визначено остаточний causal cascade money rule;
- не мігровано IDs;
- не змінено поточний Force algorithm;
- не змінено money attribution;
- не змінено product / UI;
- не змінено current registers.

Наступний методологічний фронт:

```
BLOCK 2 · CANONICAL CATALOG
```
