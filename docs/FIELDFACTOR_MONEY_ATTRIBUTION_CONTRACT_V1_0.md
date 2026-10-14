FIELDFACTOR MONEY ATTRIBUTION CONTRACT v1.0
Block 3 · Money Attribution / Causal Cascades / Double Counting

Status: OWNER-APPROVED / LOCKED
Approved: 2026-09-30
Amended 2026-10-07 by completed Y4 Owner decision (DEC-030): §1, §2, §3, §8 —
only the obsolete reference / 80%-dependent envelope INPUT definition.

Depends on:
- FIELDFACTOR SEMANTIC CONTRACT v1.1
- FIELDFACTOR CANONICAL CATALOG v1.0

Implementation status: NOT IMPLEMENTED BY THIS DOCUMENT

Bounded Owner amendment 2026-10-14: [D1 seed resource loss](product/implementation/d1-method/D1_SEED_RESOURCE_AMENDMENT_2026-10-14.md)
permits a separately labelled valuation of excess seed in D1. It does not
alter the causal yield ledger, Y4/P2, crop-sale prices or net-profit boundary.

---

This document defines financial attribution truth.
It does not migrate current runtime.
It does not claim current screens or formulas already comply.

---

## 0. Підпорядкування

Норматив вищого рівня — два locked-контракти:

```
docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md   OWNER-APPROVED / LOCKED
docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md   OWNER-APPROVED / LOCKED
```

Block 3 підпорядкований їм і не переписує жодного їхнього інваріанта.

---

# 1. CORE LAW

```
HOW MUCH WAS LOST?
≠
WHY WAS IT LOST?
```

Перше питання створює **LOSS ENVELOPE**.
Друге лише **розподіляє вже існуючий** envelope.

Головний інваріант:

```
DEEPER EXPLANATION CANNOT CREATE MORE LOSS.
```

Нові проби ґрунту, журнали операцій, докази, дослідження або причинні моделі
можуть перемістити гроші:

```
UNATTRIBUTED → ATTRIBUTED
CAUSE A      → CAUSE B
```

але **не можуть самі збільшити envelope**.

Envelope міняється лише тоді, коли змінився один із його власних inputs:
фактичний урожай, reference, площа, price basis, активна версія
reference-профілю, або валідована історія, яка реально зсуває reference.

> **Amended 2026-10-07 (`DEC-030`).** `Правило 80 % exploitable distance`
> більше **не** є входом канонічного envelope: воно стало
> `LEGACY COMPARATOR`. Решта законів §1 не змінена — глибше пояснення й далі
> не може створити більше втрати.

---

# 2. CANONICAL FIELD LOSS ENVELOPE

Authority: Canonical Catalog §2.1 і §3.

Канонічний носій:

```
indicator.field_loss_envelope
```

> **Amended 2026-10-07 by completed Y4 Owner decision (`DEC-030`).**
> Попередній лок цього розділу —
> `canonical allocation envelope = reachable / type-relative gap × 80 %` —
> живе в історії Git і в legacy-receipts. Як чинне визначення входу
> канонічного envelope він більше не діє.

Reference (амендовано · Canonical Catalog §2.1):

```
canonical attainable reference
for FIELD × CROP × SEASON
under the ACTUAL CONDITIONS OF THAT SEASON
```

Перший контекст порівняння там, де тип поля доступний —
`same field type × same crop × same season`, із повним виключенням
цільового поля. Далі — каскад схожості й fallback варіанта D до
`REFERENCE NOT ESTABLISHED`. Provenance peer / similarity / fallback
лишається видимим. Тип поля не є обов'язковим для кожного поля.

Фізичний вхід канонічного envelope:

```
physical_shortfall_t_ha
=
max(reference_t_ha - actual_t_ha, 0)
```

Знакове відхилення зберігається окремо й **не обрізається**:

```
signed_deviation_t_ha = actual_t_ha - reference_t_ha
outperformance_t_ha   = max(actual_t_ha - reference_t_ha, 0)
```

Лок (амендований):

```
canonical allocation envelope
=
valuation of the supported non-negative physical_shortfall_t_ha
under its declared valuation basis
```

```
БЕЗ універсального множника 0,8
```

`outperformance` **не є** «відʼємними грошима втрати» і в envelope не
входить. Відсутня ціна **не прибирає** фізичного результату: вона лише
залишає грошовий рівень нерозрахованим.

Legacy `× 80 %` лишається `LEGACY COMPARATOR` для історичної
відтворюваності, аудиту й порівняння чутливості. Гроші цим документом
**не** перераховуються; міграція runtime потребує окремого
implementation GO.

---

# 3. CURRENT TWO-GAP MISMATCH · IMPLEMENTATION DEBT

Current runtime одночасно несе два числа польового розриву:

```
A. old / full gap to broad crop ceiling
B. reachable gap to better fields of same type × 80 %
```

> **Amended 2026-10-07 (`DEC-030`).** Обидва числа тепер **legacy**.
> `B` більше не є визначенням канонічного envelope; воно лишається
> відтворюваним `LEGACY COMPARATOR`. Канонічний вхід — амендований §2.
> Нижчий лок читається як історичний і як вимога, що legacy-гроші не
> фінансують канонічного ledger.

Лок Block 3 (історичний, редакція 2026-09-30):

```
B = canonical allocation envelope
```

`A` може лишатися historical / diagnostic metric, але:

```
OLD_FULL_GAP_MONEY
MUST NOT FUND
CANONICAL_REACHABLE_GAP_CAUSAL_LEDGER
```

без явного future migration / reconciliation rule.

Це **IMPLEMENTATION / MIGRATION DEBT**, а не відкрите методологічне питання. Код
у цьому документі не виправляється.

---

# 4. BASE MONEY GRAIN

Канонічний базовий grain historical loss attribution:

```
FIELD × CROP × YEAR
```

Саме на цьому grain одночасно відомі результат, envelope, seasonal exposure,
практика сезону і причинна атрибуція.

Вищі рівні — **тільки агрегація** canonical base rows:

```
field → crop-year → crop → farm-year → farm / multi-year
```

Закон:

```
higher-grain money = SUM(unique compatible base-grain money records)
```

Без явного aggregation rule різні grain не складаються.

**Input grain ≠ money grain.** Приклади:

```
weather      station / day  → внесок у field × crop × year × phase
pH           sample / zone  → контекст поля
rotation     історія поля   → приписується до конкретного affected season
money owner  field × crop × year attribution
```

---

# 5. ECONOMIC MEANING

Current historical loss money означає:

```
VALUE OF YIELD GAP / REVENUE-GAP VALUE
```

а **не** `lost profit`.

Обовʼязкові valuation-поля концептуально:

```
currency
price
price_date
price_source
valuation_method
```

Не змішувати два контури:

```
historical causal loss
≠ action cost
≠ expected gain
≠ ROI
≠ payback
```

---

# 6. MONEY OWNERSHIP

| semantic type | calculation / evidence role | historical causal loss owner |
|---|---|---|
| `FORCE` | upper allocation envelope | **YES** |
| `CAUSE` | causal attribution | **YES** |
| `UNATTRIBUTED_LOSS` | unresolved residual | **YES** |
| `INDICATOR` | calculation basis | NO |
| `CONDITION / STATE` | context / input | NO |
| `EXPOSURE` | seasonal input | NO |
| `PRACTICE` | observed management | NO |
| `VIOLATION` | rule result | NO |
| `SIGNAL` | diagnostic evidence | NO |
| `ACTION` | future intervention / economics | NO |
| `EVIDENCE` | supports claim | NO |
| `DOMAIN_TAG` | navigation | NO |
| Radar axis | presentation | NO |

Інваріант:

```
CALCULATION BASIS ≠ MONEY OWNER
```

Приклади:

```
pH indicator                   money owner NO
state.soil_acidity             money owner NO
cause.soil_acidity_constraint  money owner YES
action.liming                  historical loss owner NO
```

---

# 7. FORCE SEMANTICS

Канонічні Force ID лишаються:

```
force.weather
force.soil
force.technology
```

Але:

```
FORCE ≠ PURE AGRONOMIC CAUSE
```

## 7.1. `force.weather`

Current model:

```
physical water component
+
shared year effect
```

Shared year effect може містити: погоду, не виділену окремо; мороз; спеку; град;
а також загальногосподарські зміни management у конкретному році.

Verdict:

```
KEEP AS FORCE / MODEL BUCKET
NOT PURE WEATHER CAUSE
```

## 7.2. `force.soil`

Current meaning:

```
stable field effect
```

Може включати: ґрунт, рельєф, дренаж, стійкий management, стійку історію, інші
неспостережені стабільні властивості поля.

Verdict:

```
KEEP AS FORCE / MODEL BUCKET
NOT PURE SOIL CAUSE
```

## 7.3. `force.technology`

Current meaning:

```
residual field × year
```

Може включати: технологію, шкідників і хвороби, локальну погоду, шум вимірювання,
інші неспостережені ефекти поле-року.

Verdict:

```
KEEP AS FORCE / MODEL BUCKET
NOT PURE TECHNOLOGY CAUSE
```

---

# 8. FORCE MONEY MUST USE SAME ENVELOPE

Hard future invariant:

```
force.envelope_id == causal_attribution.envelope_id
```

Current runtime Force money fitted до old / full gap. Canonical Cause ledger
використовуватиме канонічний envelope за амендованим §2 — оцінювання
підтриманого невід'ємного `physical_shortfall_t_ha` **без** універсального
множника 0,8 (`DEC-030`, 2026-10-07). Попередня редакція цього речення
називала входом `reachable / type-relative × 80 %`; вона лишається в історії
Git як legacy.

Отже:

```
current Force money cannot simply be reused
as canonical Cause money
```

Future implementation мусить переприв'язати Force allocation на той самий
canonical envelope. **Документується, не реалізується.**

---

# 9. ATTRIBUTION RECORD IDENTITY

```
ONE MONEY UNIT
→
ONE TERMINAL ATTRIBUTION RECORD
```

має бути machine-checkable.

Conceptual identity майбутнього attribution record містить щонайменше:

```
allocation_rule_id
envelope_id
grain_key
source_force_id

attribution_record_id
effect_claim_id
effect_scope

owner_cause_id
OR interaction cause_ids[]

evidence_money_class

raw_effect_estimate
booked_amount
```

Це **conceptual contract fields**, а не схема до реалізації.

**`effect_claim_id`** ідентифікує один causal effect claim, щоб той самий ефект не
був заброньований двічі під різними назвами.

**`effect_scope`** описує, що саме оцінено:

```
total effect
direct effect
mediated / path-specific effect
interaction effect
```

---

# 10. TERMINAL ATTRIBUTION RULE · IMPORTANT CORRECTION

**Не** писати «money always belongs to the deepest cause». Це неправильно.

Правильний закон:

> **Terminal money owner is the Cause whose causal effect matches the scope of the
> effect estimate being booked.**

`terminal` означає **endpoint of THIS booked attribution claim**, а не біологічно
найглибший вузол у будь-якому можливому ланцюгу.

### Example A · total upstream effect

```
acidic soil → restricted rooting / P availability → yield
```

Якщо evidence оцінює **total acidity effect**:

```
owner = cause.soil_acidity_constraint
```

Downstream mediator money **для того самого ефекту** = 0.

### Example B · path-specific downstream effect

Якщо evidence окремо оцінює **P-mediated yield effect**:

```
owner = cause.phosphorus_limitation
```

Upstream acidity не може вдруге забрати ту саму path-specific суму.

---

# 11. CAUSAL CASCADE LAW

Причинний ланцюг може бути довгим:

```
upstream condition → mediator → exposure → physiological mechanism → result
```

але historical loss money проходить крізь нього **один раз**.

Інваріант:

```
CAUSAL CHAIN LENGTH
DOES NOT MULTIPLY MONEY
```

## 11.1. Acidity

```
soil acidity
→ rooting / nutrient availability restriction
→ acidity constraint / nutrient limitation
→ yield
```

Money owner визначається `effect_scope`.

## 11.2. Organic matter / water

```
low OM → lower WHC / poorer structure → larger water deficit → water stress → yield
```

```
state.soil_organic_matter            money owner NO
state.soil_water_holding_capacity    money owner NO
```

Якщо ефект оцінено через water stress — owner `cause.water_stress`. Якщо дослід
оцінює total independent OM effect, upstream Cause може бути owner **тільки для
цього total-effect claim**, без повторного downstream booking.

## 11.3. Relief

```
relief → runoff → lower root-zone water → water stress
depression / drainage restriction → waterlogging → oxygen deficit → root hypoxia
```

`state.field_relief` historical loss money не отримує.

## 11.4. Sowing

```
practice.sowing_date + soil temperature
→ cold exposure
→ delayed / uneven emergence
→ yield
```

Money може отримати `cause.cold_emergence_delay`, а не дата сівби чи показник
температури.

## 11.5. Rotation

```
short host break / repeated crop → biological pressure → disease/insect mechanism → yield
```

Money owner — Cause на scope оціненого ефекту.

## 11.6. Protection

```
MOA repetition → resistance-selection pressure
```

**не** дорівнює автоматичній втраті врожаю. Для historical yield money потрібен
downstream causal bridge.

## 11.7. Tillage

```
frequent inversion → structure degradation → rooting / water consequence → yield
```

Не дозволяти одночасне booking повного tillage effect і повного downstream water
effect для тієї самої causal claim.

---

# 12. ONE-MONEY-UNIT LAW

```
one money unit from one envelope
can be booked to only one terminal attribution record
```

Приклад: `acidity → P availability → yield`. Одна тисяча гривень не може
одночасно бути 1 000 acidity **і** 1 000 phosphorus для того самого effect claim.

---

# 13. INTERACTIONS

**INTERACTION не є новим canonical semantic type.**

Це `ATTRIBUTION RECORD MODE / CAUSAL RELATIONSHIP`, який посилається на
`cause_ids[]`.

Приклади: `low K × drought`, `early sowing × cold soil`,
`light soil × low OM × drought`, `herbicide carryover × sensitive crop`.

## Rule 1 · interaction effect unknown

```
interaction booked money = 0
```

Один фактор може бути modifier, але вигаданої interaction-суми не отримує.

## Rule 2 · only joint effect known

Створюється концептуально **один** terminal attribution record:

```
mode = interaction
cause_ids = [A, B, ...]
booked_amount = X
```

Не `X to A + X to B` і не автоматичне `50 / 50`.

## Rule 3 · factorial / path-specific evidence

Якщо evidence справді розділяє `A main effect`, `B main effect`, `A×B interaction`
— це можуть бути окремі non-overlapping claims.

---

# 14. CROSS-FORCE INTERACTION

Кожна booked money unit уже має `source_force_id`. Тому interaction між Causes,
які концептуально належать різним Force, **не дає права** довільно переміщувати
або ділити Force money.

Заборонено:

```
cross-force interaction → arbitrary 50/50 force split
```

Якщо defensible allocation rule немає:

```
money remains UNATTRIBUTED
inside the affected Force envelope(s)
```

до майбутнього rule або evidence.

---

# 15. UNATTRIBUTED LOSS

`UNATTRIBUTED_LOSS` — обовʼязкова нормальна сутність.

Для кожного Force:

```
FORCE_LOSS
=
Σ BOOKED_ATTRIBUTED_LOSS
+
UNATTRIBUTED_LOSS
```

ЗАБОРОНЕНО:

```
named causes = 2.1m
force        = 10m

2.1m → normalize → 10m
```

Правильно:

```
attributed   = 2.1m
unattributed = 7.9m
```

`UNATTRIBUTED` не є error, не є zero, не є hidden bucket, не є cause і не є
підставою вигадати механізм.

---

# 16. OVER-CLAIM / CAP RULE

Якщо raw candidate cause effects сумарно перевищують available envelope, спершу
усуваються: duplicate claims, overlapping cascade claims, overlapping interaction
claims, grain mismatch.

Після цього дозволено **тільки**:

```
DOWNWARD RECONCILIATION
```

Hard rule:

```
booked_amount <= raw_effect_estimate
```

Заборонено **upward normalization**, щоб закрити 100 % envelope.

Якщо cap застосований, conceptual future record зберігає:

```
raw_effect_estimate
booked_amount
cap_factor <= 1
capped_by_envelope = true
```

---

# 17. ROUNDING

Current 03-2 віддає rounding residual найбільшому механізму. Для canonical causal
ledger це заборонено.

```
presentation rounding
MUST NOT alter attribution ownership
```

Future ledger працює з достатньою precision / minor currency units. Жодна Cause не
отримує грошей лише через округлення.

---

# 18. THREE MONEY-EVIDENCE STATES

Повний Evidence Contract — це Block 4. Тут фіксуються лише три стани **щодо права
на гроші**.

## 18.1 · ВИМІРЯНО ТУТ

```
effect estimated from this farm
AND causal-identification / reliability gates passed
```

Критично:

```
OWN DATA ≠ LOCALLY IDENTIFIED CAUSAL EFFECT
```

Observed median contrast або correlation сам по собі causal money не стає.

## 18.2 · НОРМА З ДОСЛІДІВ

Дозволено отримувати causal money, якщо:

```
local exposure / state is known
+
external agronomic effect is defensibly transferable
```

Conceptual record несе щонайменше:

```
source
transferability
low
central
high
```

Display / provenance: `TRANSFERRED / EXTERNAL`.

## 18.3 · НЕВІДОМО

Якщо exposure невідома, condition невідомий, ефект не оцінюється, механізм не
встановлений або overlap не розвʼязаний:

```
cause booked money = 0
money remains UNATTRIBUTED
```

І:

```
UNKNOWN ≠ ZERO
```

---

# 19. LOCAL + EXTERNAL MONEY

В одному envelope можуть співіснувати:

```
ATTRIBUTED_LOCAL
ATTRIBUTED_TRANSFERRED
UNATTRIBUTED
```

і:

```
ENVELOPE
=
ATTRIBUTED_LOCAL
+
ATTRIBUTED_TRANSFERRED
+
UNATTRIBUTED
```

Але для **того самого** Cause × grain × `effect_scope` не можна book локальну й
зовнішню оцінку як дві незалежні втрати. Один estimate є primary; другий —
validation / support.

---

# 20. EFFECT MAGNITUDE ≠ EVIDENCE STRENGTH

Розводяться чотири різні речі, і в один score вони не зводяться:

```
effect magnitude
evidence strength
coverage
attribution status
```

```
великий contrast   ≠ strong causal evidence
висока correlation ≠ causal identification
low p-value        ≠ protection from confounding
```

---

# 21. CURRENT 03-2 VERDICT

Фактична current логіка:

```
force budget × mechanism relative weight
```

де weights походять із observed contrast / correlation і далі нормалізуються до
всього Force budget.

Вердикт для canonical causal money attribution:

```
REPLACE
```

### KEEP

Observed contrasts і correlations лишаються `DIAGNOSTIC / ASSOCIATION EVIDENCE`.
Вони можуть підвищити пріоритет перевірки, підтримати гіпотезу, показати напрям,
допомогти вибрати зовнішню модель ефекту. Але:

```
association weight ≠ causal money allocator
```

### Important

Цей документ **не видаляє і не змінює** current 03-2. Після lock current
implementation має статус:

```
KNOWN LEGACY / NOT COMPLIANT WITH BLOCK 3 TARGET
```

до майбутньої міграції.

Provenance current-model verdict:
`app/core/фактор_господарства.py` (Field-Factor) і
`pipeline/build_розбір_причин.py` (Field-Factor-Report).

---

# 22. RADARS / SIGNALS

```
Radar A   field portrait / presentation        money owner = NO
Radar B   management-fit presentation          money owner = NO
```

SIGNAL_ONLY сутності, зокрема:

```
signal.crop_field_mismatch
signal.crop_massif_underperformance
signal.weather_sensitivity
signal.crop_affinity
signal.poor_establishment
```

Historical causal loss money:

```
0
```

Signal може вказувати, **де шукати** Cause.

---

# 23. CONTROL CASES

## Case 1 · Acidity + low P

pH і P indicators money не own. При total acidity evidence owner —
`cause.soil_acidity_constraint`, і P дубля не отримує. При незалежно
ідентифікованому P-mediated effect `cause.phosphorus_limitation` може отримати
**тільки** non-overlapping / path-specific частину.

## Case 2 · Low OM + water

```
low OM → lower WHC → water deficit → water stress
```

OM state і WHC state money = 0. `cause.water_stress` може own ефект, якщо саме цей
ефект оцінено.

## Case 3 · Relief

Runoff path: `relief → water deficit → water stress`.
Waterlogging path: `depression → waterlogging → root hypoxia`.
Relief сам money не own.

## Case 4 · Sowing date × soil temperature

Practice, indicator і exposure historical loss не own. Money може отримати
`cause.cold_emergence_delay`.

## Case 5 · Negative P/K balance

Якщо відʼємний баланс є, запас ґрунту достатній і yield response не встановлений:

```
attributed historical loss = 0
```

Баланс лишається management / nutrient-sustainability signal.

## Case 6 · Low K × dry year

Не рахувати full K-loss і full drought-loss двічі. Interaction money зʼявляється
тільки з identified interaction effect.

## Case 7 · «Культура не під поле»

```
signal.crop_field_mismatch   money = 0
```

Навіть дуже сильний yield pattern не стає Cause. Signal запускає пошук механізму.

## Case 8 · Даних немає

```
LOSS ENVELOPE            8 000 грн/га
NAMED ATTRIBUTED CAUSES      0 грн/га
UNATTRIBUTED             8 000 грн/га
```

Без штучного розподілу між pH, K, сівбою й ротацією лише тому, що вони є в
каталозі.

---

# 24. MACHINE-CHECKABLE INVARIANTS

Майбутні автоматичні ворота.

## Envelope

```
envelope >= 0
Σ force_loss == envelope
```

у межах визначеної precision.

## Force

```
force_loss >= 0

force_loss
=
Σ booked_attribution_records
+
unattributed_loss

unattributed_loss >= 0
```

## Same basis

Діти одного envelope мусять мати сумісні:

```
envelope_id
grain_key
reference_rule
valuation_method
currency
```

## Owner types

```
SIGNAL     historical_loss_money = 0
INDICATOR  historical_loss_money = 0
CONDITION  historical_loss_money = 0
EXPOSURE   historical_loss_money = 0
PRACTICE   historical_loss_money = 0
VIOLATION  historical_loss_money = 0
ACTION     historical_loss_money = 0
RADAR      historical_loss_money = 0
```

## Missing

```
missing exposure cannot create booked causal money
UNKNOWN ≠ ZERO
```

## Association

```
observed contrast alone cannot book causal money
correlation alone cannot book causal money
p-value alone cannot book causal money
```

## Unique claim

```
same effect_claim_id
cannot be booked twice
for overlapping effect_scope
```

## Cascade

```
same causal path / same effect scope
cannot book both upstream and downstream full effect
```

## Interaction

```
unknown interaction magnitude → interaction money = 0
known joint effect            → one interaction attribution record
no automatic 50/50
```

## No upward normalization

```
booked_amount <= raw_effect_estimate
```

## Remainder

```
remaining envelope → UNATTRIBUTED
```

не найбільшій Cause.

## Local / external

```
same cause + grain + effect_scope
cannot independently book both local and external estimates
```

## Old / new envelope

```
old_full_gap force money
cannot fund
canonical reachable-gap cause ledger
```

без явного migration rule.

## Rounding

```
presentation rounding
cannot change money owner
```

---

# 25. OPEN QUESTIONS FOR OWNER

```
BLOCKING OPEN QUESTIONS FOR OWNER: NONE
```

Методологія Block 3 залочена.

Один неблокуючий продуктовий вибір записаний окремо і **не змінює** Money
Contract:

> чи лишати стару трійку `погода / ґрунт / технологія` видимою як statistical
> diagnostic view поряд із майбутньою causal attribution.

---

# 26. NOT DONE BY THIS DOCUMENT

- не змінено runtime, формул, порогів, allocation, UI, даних;
- не змінено `Field-Factor-Report` і current 03-2;
- не мігровано жодного ID;
- не перемкнено allocation з full gap на reachable gap;
- не перераховано жодної гривні;
- не побудовано повний Evidence Contract.

```
NEXT:
BLOCK 4 · EVIDENCE / MISSING / DATA-STATE CONTRACT
```

Block 4 визначить повну спільну схему evidence і data-state. Block 3 визначає лише
те, що стани evidence означають **для права на гроші**.
