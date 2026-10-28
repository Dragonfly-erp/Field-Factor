FIELDFACTOR EVIDENCE & DATA-STATE CONTRACT v1.0
Block 4 · Evidence / Missing / Unknown / Provenance

Status: OWNER-APPROVED / LOCKED
Approved: 2026-09-30
Implementation status: NOT IMPLEMENTED BY THIS DOCUMENT

Depends on:
- FIELDFACTOR SEMANTIC CONTRACT v1.1
- FIELDFACTOR CANONICAL CATALOG v1.0
- FIELDFACTOR MONEY ATTRIBUTION CONTRACT v1.0

---

This contract does not change runtime, UI, formulas, money attribution, canonical
IDs or existing registries.

---

## 0.1. Relationship to `docs/policy_v2/01_КОНТРАКТ.md`

`01_КОНТРАКТ.md` описує ширший structural / policy contract і містить попередню
модель **canonical atom**.

Фінальне правило:

```
Block 4 is the normative definition of the evidence / data-state / provenance
coordinates of the canonical atom.

01_КОНТРАКТ.md remains the broader structural / policy contract.
```

Block 4 **не видаляє атом** і **не створює паралельний атом**. Він нормалізує
його evidence-семантику. Там, де старе поле

```
state   (виміряно · за правилом · оцінено · заявлено · невідомо)
```

змішує кілька понять, воно концептуально розкладається на точні поля Block 4:
`data_state`, `origin_type`, `finding_state`, `effect_evidence_class` — залежно
від claim.

**Зберігаються без змін** поля атома, яких Block 4 не переозначає:

```
decision            method_version
limit               parameter_version
```

`01_КОНТРАКТ.md` цим документом **не редагується**.

### Known stale statement · implementation note

`01_КОНТРАКТ.md` стверджує:

> «У структурі точки відбору немає жодного поля з датою.»

Станом на перевірку 30.09.2026 це твердження **застаріле** і фіксується тут як
implementation note, без правки того документа:

```
current raw zone soil records have sample dates;
some current representations preserve them;
some aggregated intermediate representations do not.
```

Перевірений факт: **63 / 63** zone records несуть `дата_відбору`
(`2026-09-02` → 46, `2026-08-12` → 17). Агрегована по полях проміжна
репрезентація date column не несе. Водночас `app/core/фактор_поля/радар_а.py` у
`_поля_із_зон()` уже переносить `дати_відбору` і `протоколи`, а `_давність()`
рахує recency від snapshot date.

Отже **не** записується як глобальна істина «pipeline втрачає дату».

---

# 0. CORE LAW

FieldFactor ніколи не стискає ці питання в один `status`:

```
DO WE HAVE DATA?
≠
HOW WAS THE VALUE OBTAINED?
≠
HOW STRONG IS THE EVIDENCE?
≠
DOES IT SUPPORT A CAUSAL EFFECT?
≠
HAS THE PRODUCT APPROVED ITS USE?
```

Canonical coordinates:

```
data_state
origin_type
effect_evidence_class
evidence_strength
conflict_state
approval_state
```

Contextual contracts:

```
coverage
grain
time / temporal validity
source provenance
method provenance
decision
limit
```

**Один універсальний `status` не створюється.** Жодна координата не підміняє іншу.

---

# 1. NON-NEGOTIABLE LAWS

```
MISSING ≠ ZERO
UNKNOWN ≠ FALSE
UNKNOWN EFFECT ≠ ZERO EFFECT
NO SIGNAL ≠ NO EFFECT
MODEL ≠ MEASUREMENT
DERIVED ≠ RAW
SOURCE ≠ EVIDENCE
APPROVED ≠ TRUE
CONFIDENCE ≠ ORIGIN
COVERAGE ≠ EVIDENCE STRENGTH
EXPOSURE ≠ EFFECT
CORRELATION ≠ CAUSAL IDENTIFICATION
RECOMMENDATION EVIDENCE ≠ CAUSE EVIDENCE
```

І:

```
absence of evidence ≠ evidence of absence
```

---

# A. EVIDENCE CONTRACT

## A1. DATA AVAILABILITY

Canonical field: `data_state`

| значення | зміст |
|---|---|
| `AVAILABLE` | Потрібні валідні дані існують для цього claim на оголошеній grain. |
| `PARTIAL` | Частина потрібних даних існує, покриття неповне. |
| `NOT_MEASURED` | Величину можна було спостерегти/виміряти, валідного спостереження немає. |
| `INSUFFICIENT_SAMPLE` | Дані є, але n / сезонів / зон / спостережень не задовольняють adequacy gate методу. |
| `INVALID` | Дані є, але не можуть бути використані: не проходять валідацію. |
| `METHOD_UNDEFINED` | Входи можуть існувати, але для цього випадку немає валідного методу / правила. |
| `NOT_APPLICABLE` | Величина або механізм логічно не стосується цієї сутності / контексту. |
| `BLOCKED` | Оцінювання заблоковане upstream-залежністю. |

Використовується саме `PARTIAL`. Паралельний machine-state `PARTIAL_COVERAGE`
**не вводиться** — покриття описує окремий контракт `coverage`
(numerator / denominator / population).

Важливо: `INFERRED`, `MODELLED`, `RULE-BASED` **не є** станами доступності даних.
Вони описують походження. Модель може одночасно мати:

```
data_state  = AVAILABLE
origin_type = MODELLED_ESTIMATE
```

---

## A2. ORIGIN / DERIVATION

Canonical field: `origin_type`

```
DIRECT_MEASUREMENT      OBSERVED_RECORD        DECLARED_VALUE
DERIVED_CALCULATION     MODELLED_ESTIMATE      LOCAL_ASSOCIATION
EXTERNAL_RESEARCH       TRANSFERRED_BENCHMARK  NORMATIVE_RULE
EXPERT_RULE             OWNER_POLICY           UNKNOWN_ORIGIN
```

**DIRECT_MEASUREMENT** — прилад, лабораторія або прямий вимір самої величини.
Приклад: `pH = 4.7` з протоколу лабораторії.

**OBSERVED_RECORD** — задокументована фактична подія/величина з операцій чи
історії. Приклад: `дата сівби = 2026-04-26`, `N = 92 кг/га`, за умови що журнал
авторитетний для цієї події.

**DECLARED_VALUE** — повідомлено господарством/користувачем, але незалежно не
підтверджено як прямий вимір. Не має тихо ставати `DIRECT_MEASUREMENT`.

**DERIVED_CALCULATION** — детерміноване перетворення інших величин: водний
баланс, відносна врожайність, баланс P/K.

**MODELLED_ESTIMATE** — величина, породжена моделлю: AWC за Saxton & Rawls,
похідні показники рельєфу з DEM. **Виміряні входи не перетворюють вихід моделі
на вимір.**

**LOCAL_ASSOCIATION** — спостережений локальний статистичний звʼязок: кореляція,
медіанний контраст, регресійна асоціація, патерн урожаю. Сам собою:

```
LOCAL_ASSOCIATION ≠ LOCAL CAUSAL EFFECT
```

**EXTERNAL_RESEARCH** — доказ, узятий безпосередньо з зовнішнього досліду,
випробування, систематичного огляду чи метааналізу.

**TRANSFERRED_BENCHMARK** — зовнішній дослідницький / нормативний ефект,
перенесений і застосований до контексту FieldFactor.

**NORMATIVE_RULE** — опублікований поріг / клас / правило для класифікації, не
причинна оцінка.

**EXPERT_RULE** — професійне правило, прийняте як евристика рішення.

**OWNER_POLICY** — явне продуктове рішення або рішення Власника. Це governance
truth для FieldFactor, але не автоматично науковий доказ.

Hard laws:

```
MODEL ≠ MEASUREMENT
DERIVED ≠ RAW
SOURCE ≠ EVIDENCE
```

---

## A3. PROVENANCE CHAIN

Кожен похідний claim зберігає ланцюг:

```
RAW INPUT
→ TRANSFORMATION
→ DERIVED METRIC
→ DIAGNOSTIC STATE
→ EFFECT CLAIM
→ RECOMMENDATION
```

Кожен рівень має власний provenance. Приклад:

```
texture + OM              DIRECT_MEASUREMENT
        ↓
Saxton–Rawls              MODELLED_ESTIMATE
        ↓
low water-holding state   DERIVED / RULE INTERPRETATION
        ↓
water-stress effect       LOCAL or TRANSFERRED EFFECT EVIDENCE
        ↓
seeding rate / hybrid     ACTION EVIDENCE
```

Evidence status батька не успадковується дитиною наосліп.

```
CHILD_ORIGIN
MUST NOT
IMPLICITLY UPGRADE FROM PARENT_ORIGIN
```

І симетрично:

```
CHILD RECORD MUST NOT SILENTLY DROP
PARENT PROVENANCE REQUIRED BY ITS OWN CONTRACT
```

### Machine traceability

До мінімального запису входить:

```
input_claim_ids[]
```

Правило:

```
derived / modelled / transformed claim
MUST reference its direct parent claims
or equivalent explicit source lineage.
```

Це дозволяє перевірити source provenance, date provenance, grain і method крізь
увесь ланцюг.

---

## A4. EXPOSURE / STATE ≠ EFFECT

Центральний закон Block 4. Кожне причинне використання розрізняє два claims.

**Claim A — exposure / state:**

```
indicator.soil_ph = 4.7
state.soil_acidity = PRESENT
```

**Claim B — causal effect:**

```
cause.soil_acidity_constraint → estimated −0.8 t/ha
```

Це **окремі** evidence records.

```
MEASURED EXPOSURE
DOES NOT IMPLY
MEASURED EFFECT
```

```
pH = 4.7           ≠ yield loss caused by acidity
K = 72 mg/kg       ≠ yield loss caused by K
sowing date = May 2 ≠ yield loss caused by sowing date
7 rain-free days   ≠ yield loss caused by dry start
```

---

## A5. EFFECT EVIDENCE

Canonical field: `effect_evidence_class`

```
LOCAL_IDENTIFIED
TRANSFERRED_EXTERNAL
ASSOCIATION_ONLY
RULE_ONLY
UNKNOWN_EFFECT
NOT_APPLICABLE
```

### `LOCAL_IDENTIFIED`

```
effect estimated from this farm
+
required causal-identification / reliability gates passed
```

Block 3 зберігає свою locked-назву цього money-стану:

```
ВИМІРЯНО ТУТ
```

**Уточнення machine meaning:** це не означає, що причинну втрату фізично
виміряли. Ефект **оцінено** на даних господарства. Block 3 не переписується.

Жодна проста correlation, contrast або p-value не створює `LOCAL_IDENTIFIED`.

### `TRANSFERRED_EXTERNAL`

```
local exposure / state known
+
external effect estimate available
+
transferability accepted
```

Block 3: `НОРМА З ДОСЛІДІВ`. Мінімум:

```
source · effect estimate · unit · target context
transferability · uncertainty / range · local exposure reference
```

### `ASSOCIATION_ONLY`

Локальний сигнал існує, але causal-identification gates не пройдені: кореляція,
медіанний контраст, асоціація врожаю.

Може підтримувати діагноз, пріоритизацію, вибір гіпотези, вибір зовнішньої
моделі ефекту. **Сам собою canonical causal money не створює.**

### `RULE_ONLY`

Висновок випливає з прийнятого правила, а не з продемонстрованого ефекту.
Приклад: інтервал повернення культури порушує правило. Це створює `VIOLATION`,
але не автоматичну історичну втрату врожаю.

### `UNKNOWN_EFFECT`

Експозиція може бути відома або ні, але допустимої оцінки ефекту наразі немає.

```
booked to Cause = 0
remaining money stays UNATTRIBUTED_LOSS
```

`booked_amount = 0` означає **нічого не забуковано**. Це **не** твердження, що
справжній біологічний ефект дорівнює нулю.

### Mapping до Block 3

```
LOCAL_IDENTIFIED     → ATTRIBUTED_LOCAL
TRANSFERRED_EXTERNAL → ATTRIBUTED_TRANSFERRED
anything else        → no Cause booking
                     → remaining envelope stays UNATTRIBUTED_LOSS
```

**Четвертий money evidence class не створюється.**

---

## A6. TERMINOLOGY · IMPORTANT CORRECTION

Canonical user-facing label для `LOCAL_IDENTIFIED` — **не**
«Підтверджено на господарстві».

**Причина, перевірена в коді.** `app/core/фактор_поля/радар_а.py` уже використовує
формулювання «підтверджено на господарстві» для **локальної асоціації** і прямо
пояснює: «асоціація, не дослід». Там же зафіксовано ланцюг:

```
рівень низький × індекс < 1,00  →  кандидат
кандидат + доказ на господарстві →  підтверджено на господарстві
```

Тому canonical recommended human labels:

```
LOCAL_IDENTIFIED              → «Ефект оцінено на даних господарства»
LOCAL_ASSOCIATION / ASSOCIATION_ONLY → «Є локальний сигнал»
```

Locked Block-3 фраза `ВИМІРЯНО ТУТ` у Block 3 не переписується.

---

## A7. SOURCE ≠ EVIDENCE

Provenance розрізняє:

```
source · origin_type · effect_evidence_class
transferability · uncertainty · approval_state
```

`source = Iowa State trial` сам собою не відповідає на: сумісність культури,
ґрунту, клімату; дизайн досліду; величину ефекту; переносність; застосовність до
цього поля.

**URL сам собою не надає жодного evidence class.**

---

## A8. TRANSFERRED EVIDENCE

Мінімальна структура:

```
source
source_version / date

effect:
  central · low · high · unit

target_context

applicability:
  crop / system
  exposure definition
  relevant context

transferability_state
local_exposure_reference
```

Canonical `transferability_state`:

```
DIRECT_MATCH
ACCEPTABLE_TRANSFER
LIMITED_TRANSFER
NOT_TRANSFERABLE
UNASSESSED
```

**DIRECT_MATCH** — цільова популяція / система близько збігається з джерелом за
вимірами, суттєвими для ефекту.

**ACCEPTABLE_TRANSFER** — відмінності є, але існує захищуваний агрономічний
місток. Може підтримувати transferred attribution.

**LIMITED_TRANSFER** — доказ інформативний, але контекстна невідповідність
суттєво збільшує невизначеність. Може підтримувати діагноз або діапазон
сценарію. За замовчуванням **не** створює забукованих історичних грошей, якщо
метод явно не дозволяє цей клас.

**NOT_TRANSFERABLE** — не використовується для причинної атрибуції поля.

**UNASSESSED** — переносність не оцінена. Canonical money не створює.

Ідеального регіонального збігу не вимагається. Вимагається **явне рішення про
перенесення**.

---

## A9. EVIDENCE STRENGTH

Canonical field: `evidence_strength`

```
HIGH · MODERATE · LOW · UNASSESSED
```

Це **лише підсумкова координата**. Вона супроводжується `strength_basis` і ніколи
не замінює origin, coverage, розмір вибірки, effect evidence class, uncertainty
чи transferability.

```
n = 4, ефект великий
→ evidence_strength може бути LOW
→ effect magnitude все одно великий

покриття 100 %, слабка причинна ідентифікація
→ coverage HIGH, causal evidence LOW
```

### Legacy A/B/C/D · verdict

```
RETIRE AS CANONICAL EVIDENCE STRENGTH
```

**Підстава з коду.** У `app/core/фактор_поля/build_field_factor.py` літера
ставиться так:

```
"confidence": "D" if len(важкі) < D_коли_менше else "C"
```

тобто залежить від **кількості важких сезонів** — це sample adequacy / coverage,
а не сила наукового доказу. Змішування підтверджене фактом коду.

Автоматичне відображення `A → HIGH`, `B → MODERATE` тощо **заборонене** без
consumer-specific audit конкретного шляху обчислення.

---

## A10. APPROVAL

Canonical field: `approval_state`

```
OWNER_APPROVED · PROVISIONAL · NOT_REVIEWED · REJECTED
```

Approval відповідає лише на: чи авторизований FieldFactor використовувати цей
метод / правило / джерело / конфігурацію як product truth. Він **не** відповідає
на питання, чи наукове твердження істинне.

```
APPROVED ≠ SCIENTIFICALLY TRUE

approval_state    MUST NOT upgrade evidence_strength
evidence_strength MUST NOT imply approval_state
```

Тому `OWNER_APPROVED + LOW evidence` можливо; `NOT_REVIEWED + HIGH-quality
research` теж.

---

## A11. CONFLICT

Canonical field: `conflict_state`

```
NO_CONFLICT · NON_BLOCKING_CONFLICT · BLOCKING_CONFLICT · UNASSESSED
```

**NON_BLOCKING_CONFLICT** — докази різняться за величиною чи інтерпретацією, але
напрямково сумісні в межах захищуваної невизначеності. Система продовжує, але
невизначеність мусить відображати конфлікт.

**BLOCKING_CONFLICT** — допустимі докази для того самого claim суттєво
розходяться так, що змінюється причинний висновок: протилежний напрям ефекту,
несумісна класифікація експозиції, несумісні валідовані виміри, взаємно виключна
причинна інтерпретація.

Без явного arbitration rule:

```
BLOCKING_CONFLICT → no canonical causal money booking
```

Гроші лишаються неприписаними. Система **показує розбіжність**, а не обирає
улюблене число мовчки.

---

## A12. MULTIPLE SOURCES / ARBITRATION

Універсальної ієрархії, у якій один тип джерела завжди перемагає всі інші, немає.
Арбітраж залежить від claim.

```
1. DEFINE EXACT CLAIM
2. REMOVE INVALID / INAPPLICABLE SOURCES
3. MATCH GRAIN
4. MATCH TIME
5. MATCH EXPOSURE DEFINITION
6. DETERMINE WHAT EACH SOURCE ACTUALLY ESTIMATES
7. ASSESS CAUSAL IDENTIFICATION
8. ASSESS TRANSFERABILITY
9. ASSESS UNCERTAINTY
10. SELECT PRIMARY ESTIMATE
11. KEEP OTHERS AS SUPPORT / VALIDATION / CONFLICT
```

Прямий локальний вимір має сильний пріоритет для «який pH на цьому полі?», але
**не автоматично** для «яка реакція врожаю на вапнування?». Для другого метааналіз
може бути сильнішим доказом.

```
SOURCE HIERARCHY IS CLAIM-DEPENDENT
```

Для одного `Cause × grain × effect_scope` одна оцінка є primary для грошей;
альтернативні — validation / support / conflict, згідно з Block 3.

---

## A13. COVERAGE CONTRACT

Покриття не може бути лише `72 %`. Canonical структура:

```
coverage:
  numerator
  denominator
  denominator_definition
  grain
  time_window
  exclusions[]
  missing_reasons[]
```

Необовʼязкове похідне: `fraction`.

```
numerator = 10
denominator = 23
denominator_definition = "fields with valid soil laboratory protocol"
```

не може бути переназване на `10 / 133 fields` без зміни визначення популяції.

Покриття завжди відповідає: **покриття ЧОГО, серед ЯКОЇ популяції, за ЯКИЙ
час / grain?**

---

## A14. GRAIN

Кожен evidence record має явний `grain`. Стартовий словник:

```
SAMPLE · ZONE · FIELD · FIELD_YEAR · FIELD_CROP · FIELD_CROP_YEAR
CROP_YEAR · FARM_YEAR · FARM · OPERATION_EVENT
PHENOLOGICAL_PHASE · LITERATURE_POPULATION
```

Факт переноситься між grain лише через явне `aggregation_rule` або
`inference_rule`:

```
sample → zone
zone → field
station-day → field × crop × year × phase
field × crop × year → farm-year
```

**Тихого розширення grain немає.**

---

## A15. TEMPORAL VALIDITY

Кожен часовий claim несе `observed_at`, або `valid_from` / `valid_to`, або
`as_of`.

Окреме поле `temporal_state`:

```
CURRENT_BY_RULE
AGE_KNOWN_VALIDITY_UNASSESSED
STALE_BY_RULE
DATE_UNKNOWN
NOT_TIME_SENSITIVE
```

FieldFactor **не вигадує агрономічних строків придатності**. Якщо затвердженого
або джерельного правила валідності немає:

```
старий вимір → AGE_KNOWN_VALIDITY_UNASSESSED
```

а не автоматично `STALE`. Якщо дати виміру немає в джерелі взагалі:

```
DATE_UNKNOWN
```

### Provenance situation · DROPPED_IN_TRANSFORMATION

`DATE_UNKNOWN` призначений для випадку, коли **джерело справді не містить дати**.
Він **не** описує випадок, коли дата існувала в батька й загубилась у
перетворенні. Для цього:

```
PROVENANCE_INCOMPLETE
reason = DROPPED_IN_TRANSFORMATION
```

Це операційний наслідок закону §A3 про заборону тихої втрати provenance.

---

## A16. RECOMMENDATION / ACTION EVIDENCE

Action evidence окремий від cause evidence. Запис рекомендації має власний
`action_evidence_class`:

```
STRONG_ACTION_EVIDENCE
SUPPORTED_ACTION
RULE_BASED_ACTION
EXPLORATORY_ACTION
UNKNOWN_ACTION_EFFECT
```

Підтверджена кислотність ґрунту не доводить автоматично конкретний вапняковий
продукт × точну норму × строк. Причина може бути сильною, а конкретне втручання
лишатись невизначеним.

```
CAUSE_EVIDENCE
MUST NOT
AUTO-PROPAGATE TO ACTION_EVIDENCE
```

---

# B. MISSING / UNKNOWN TAXONOMY

Це канонічні семантичні ситуації відсутності. Не всі вони є значеннями одного
поля; частина виводиться з `data_state + effect state + finding`.

| Canonical state | Зміст | Дозволено | Заборонено |
|---|---|---|---|
| `NOT_MEASURED` | Вимірювана величина не має валідного виміру. | Просити вимір; показати unknown. | Нуль, норма, «безпечно», відсутність. |
| `PARTIAL` | Частина цільової популяції виміряна, частина — ні. | Використовувати лише оголошену покриту підмножину; показати coverage. | Тихо узагальнювати на всю популяцію. |
| `INSUFFICIENT_SAMPLE` | Спостереження є, adequacy gate методу не пройдений. | Показати описово, якщо дозволено; позначити як замало даних. | Трактувати як `NO_SIGNAL`; причинні гроші без окремої підстави. |
| `METHOD_UNDEFINED` | Входи є, валідного розрахунку / правила немає. | Показати вихідні дані. | Вигадувати результат або класифікувати як добре/погано. |
| `NOT_APPLICABLE` | Поняття логічно не застосовне. | Виключити зі знаменника, де доречно. | Трактувати як відсутність або проблему. |
| `INVALID_INPUT` | Вхід існує, але не проходить валідацію. | Ізолювати й повідомити причину. | Використовувати в розрахунках. |
| `EXPOSURE_KNOWN_EFFECT_UNKNOWN` | Стан / експозиція відомі; причинна величина — ні. | Діагностувати стан; шукати допустимий зовнішній доказ. | Трактувати виміряну експозицію як виміряний ефект. |
| `EFFECT_AVAILABLE_EXPOSURE_UNKNOWN` | Модель ефекту є, експозиція поля невідома. | Показувати лише загальний доказ. | Атрибуція чи гроші на рівні поля. |
| `NO_SIGNAL_DETECTED` | Визначений детектор відпрацював і не перетнув свій поріг. | Казати «локальний сигнал не виявлено». | Казати «ефекту немає». |
| `VERIFIED_ABSENT` | Входи валідні, визначена бінарна / порогова умова перевірена й відсутня. | Справжній негативний висновок саме для цієї умови. | Узагальнювати до ширшої причинної відсутності. |
| `BLOCKED_BY_DEPENDENCY` | Батьківський вхід / claim не розвʼязаний. | Пропагувати блок із причиною. | Оцінювати дитину як false / нуль. |
| `PROVENANCE_INCOMPLETE` | Величина є, обовʼязковий provenance відсутній. Причина `DROPPED_IN_TRANSFORMATION`, якщо батько його мав. | Показати як legacy / неперевірене, де явно дозволено. | Використовувати як canonical evidence без ремонту. |
| `DATE_UNKNOWN` | Величина є, дата спостереження відсутня **в джерелі**, а час має значення. | Використовувати лише якщо метод допускає невідомий вік. | Стверджувати «чинне» або «застаріле» без підстави. |
| `CONFLICTED_EVIDENCE` | Валідні джерела суттєво розходяться. | Показати конфлікт; описові claims можливі. | Мовчки обрати улюблену відповідь. |

## B1. FINDING STATE

Block 1 уже встановив і це лишається нормативним:

```
PRESENT · ABSENT · UNKNOWN · NOT_APPLICABLE
```

Block 4 уточнює, як пояснюється `UNKNOWN`:

```
finding_state = UNKNOWN
missing_reason = NOT_MEASURED
```

або

```
finding_state = UNKNOWN
missing_reason = BLOCKED_BY_DEPENDENCY
```

## B2. UNKNOWN ≠ ZERO LAW

Для числових записів `value = 0` законне лише тоді, коли нуль сам є валідним
спостереженим / похідним результатом. Невідоме використовує `value = null` плюс
явний стан і причину.

Заборонено перетворення `null → 0`, `unknown → 0`, `missing → 0`, `invalid → 0`,
`not applicable → 0` у: середніх, сумах, оцінках, рейтингах, грошовій атрибуції,
базових лініях графіків і підписах для користувача.

## B3. NO RECORD ≠ NEGATIVE FACT

Особливо для журналів операцій: відсутність запису може означати, що операції не
було, **або** що журнал неповний.

Негативне фактичне твердження законне лише тоді, коли встановлена повнота
джерела для цього класу подій і grain:

```
journal complete for event type + period
AND no matching operation
→ VERIFIED_ABSENT

journal completeness unknown
AND no matching operation
→ UNKNOWN / NOT RECORDED
```

## B4. INSUFFICIENT SAMPLE · HARD LAW

```
INSUFFICIENT_SAMPLE
MUST NOT be presented as a positive or negative finding
about the field / cause / effect.
```

Наслідок:

```
data_state = INSUFFICIENT_SAMPLE
→ target finding_state = UNKNOWN
```

UI може показати «Замало даних», але це твердження про **здатність інструмента
зробити висновок**, а не про поле.

`NO_SIGNAL_DETECTED` дозволений лише коли:

```
detector defined
+ inputs valid
+ sample / adequacy gate passed
+ signal threshold not passed
```

Тому:

```
INSUFFICIENT_SAMPLE ≠ NO_SIGNAL_DETECTED
```

---

# C. EVIDENCE MATRIX

| Тип знання | Приклад | Evidence / origin | Висновок дозволено? | Історичні причинні гроші? | Рекомендація? |
|---|---|---|---|---|---|
| Прямий показник | pH 4.7 | `DIRECT_MEASUREMENT` | Так: виміряний pH / стан, якщо правило є | Ні, показник сам | Так, як контекст |
| Похідний показник | Saxton–Rawls AWC | `MODELLED_ESTIMATE` | Так, з міткою «модель» | Ні, модельований стан сам | Так, зі своїм action evidence |
| Локальна асоціація | K проти врожаю | `LOCAL_ASSOCIATION` / `ASSOCIATION_ONLY` | Лише діагностично | **Ні** | Може підняти пріоритет перевірки |
| Локально ідентифікований ефект | ефект пройшов causal / reliability gates | `LOCAL_IDENTIFIED` | Так | **Так**, за Block 3 | Так, якщо є action evidence |
| Зовнішній ефект + відома експозиція | pH відомий + переносна реакція на вапнування | `TRANSFERRED_EXTERNAL` | Так, явно перенесено | **Так**, за Block 3 | Так |
| Зовнішній ефект + експозиція невідома | дослідження є, поле не виміряне | лише зовнішній доказ | Лише загальне твердження | **Ні** | Спершу виміряти |
| Результат правила | інтервал повернення порушено | `RULE_ONLY` | Так: violation | Автоматичних грошей немає | Рекомендація за правилом можлива |
| Немає виміру | pH немає | `NOT_MEASURED` | Unknown | Ні | Рекомендація виміряти |
| Замала вибірка | n = 4 | `INSUFFICIENT_SAMPLE` | Слабко / описово | Локального booking немає | Може вести до перевірки |
| Перевірена відсутність | валідний pH вище порога кислотності | `VERIFIED_ABSENT` для цього стану | Так: умова відсутня за цим правилом | Атрибуції з цього правила немає | Дії з цього стану немає |
| Сигнал не виявлено | гейт кореляції K не пройдено | `NO_SIGNAL_DETECTED` | Лише «сигнал не виявлено» | Не доводить нуль | Зовнішній доказ усе одно може важити |
| Суперечливий доказ | знак локальної асоціації протилежний перенесеним дослідам | `CONFLICTED_EVIDENCE` | Твердження про конфлікт | Блок, якщо causal claim не розвʼязаний | Консервативна дія або вимір |
| Action evidence | досліди реакції на вапнування | окремий запис action evidence | Підтримує дію | Не є історичною втратою | Так |
| Owner policy | 80 % exploitable gap | `OWNER_POLICY` | Продуктове правило розрахунку | Лише в межах затвердженого методу Block 3 | Не є науковим доказом |

> **Примітка · 28.10.2026.** Рядок «80 % exploitable gap» — тепер legacy-компаратор, не чинний канонічний еталон: див. DEC-030 і DEC-031 у журналі рішень. Зміст LOCKED-контракту не змінено.

## C1. TEN REQUIRED TEST CASES

### CASE 1 · pH виміряний, локальний ефект слабкий

```
data_state    = AVAILABLE
origin_type   = DIRECT_MEASUREMENT
finding_state = PRESENT        (для кислого стану, якщо canonical rule так каже)
```

Якщо локальна причинна ідентифікація не проходить:

```
effect_evidence_class = ASSOCIATION_ONLY або UNKNOWN_EFFECT
```

Система може сказати: pH на цьому полі 4,7 і кислий стан підтверджений виміром;
дані господарства не ідентифікують ефект на врожай достатньо сильно. Вона **не**
може сказати «кислотність коштувала рівно X» лише з локального доказу.
Перенесений зовнішній доказ усе ще може дати оцінку за Block 3.

### CASE 2 · pH не виміряний

Сусідні кислі поля не роблять pH цього поля виміряним.

```
data_state    = NOT_MEASURED
finding_state = UNKNOWN
```

Якщо явно застосовано просторову інтерполяцію / модель:

```
origin_type = MODELLED_ESTIMATE
```

і це лишається позначеним. Заборонено «це поле кисле» як прямий факт лише через
сусідів. Дозволено: «навколишні виміри вказують на підвищений ризик кислотності;
саме це поле не виміряне». Грошей поля без допустимої локальної експозиції немає.

### CASE 3 · Водоутримна здатність

```
texture = DIRECT_MEASUREMENT
OM      = DIRECT_MEASUREMENT
AWC     = MODELLED_ESTIMATE, method = Saxton–Rawls
```

Причинний ефект на врожай потребує **окремого** evidence. Гроші лише за
`LOCAL_IDENTIFIED` або `TRANSFERRED_EXTERNAL` за Block 3. **Виміряні входи не
роблять AWC виміряним.**

### CASE 4 · K низький, локального сигналу немає

```
K state = виміряно + класифіковано нормативним правилом
local yield detector = NO_SIGNAL_DETECTED
```

Правильно: «K низький за прийнятою лабораторною / агрономічною шкалою. Локальної
асоціації з урожаєм у наявних даних господарства не виявлено.»

Неправильно: «K не лімітує врожай.» Перенесений доказ усе ще може бути
застосовним.

### CASE 5 · Зовнішній дослідницький ефект

```
local exposure known
+ external effect suitable
+ transferability = DIRECT_MATCH або ACCEPTABLE_TRANSFER
→ effect_evidence_class = TRANSFERRED_EXTERNAL
```

Число втрати може зʼявитись за Block 3. Обовʼязковий зміст на екрані: «оцінено з
експозиції цього поля за зовнішнім дослідницьким ефектом». Ніколи: «виміряна
втрата на цьому полі».

### CASE 6 · Неповний журнал

Якщо операції є лише на частині господарства і повнота журналу не доведена:

```
немає запису про вапнування → UNKNOWN / NOT RECORDED
```

а не `вапнування = відсутнє`. Лише відомо-повний реєстр подій дозволяє
`VERIFIED_ABSENT`.

### CASE 7 · n = 4

```
дані є
effect magnitude потенційно великий
sample adequacy не пройдена
data_state = INSUFFICIENT_SAMPLE
```

Це **не** `NO_SIGNAL_DETECTED`: той означає, що валідний детектор відпрацював на
допустимих даних і не перетнув критерій. `INSUFFICIENT_SAMPLE` означає, що тесту
бракує даних, щоб зробити це визначення надійно.

### CASE 8 · Модель проти поведінки поля

```
modelled WHC каже «високий»
поведінка поля вказує на сильну чутливість до води
```

Жодне не стирає інше мовчки:

```
model claim     = MODELLED_ESTIMATE
behaviour claim = LOCAL_ASSOCIATION / SIGNAL
conflict_state  = NON_BLOCKING_CONFLICT або BLOCKING_CONFLICT
```

залежно від того, чи обидва стосуються того самого causal claim. Це цінна
діагностична інформація. **Не усереднювати їх в одну оцінку.**

### CASE 9 · Старий аналіз · generic

Зберігається `observed_at`. Якщо затвердженого правила валідності немає:

```
temporal_state = AGE_KNOWN_VALIDITY_UNASSESSED
```

Не вигадувати «спливає через 3 роки» без джерела чи правила. Вимір лишається
історично істинним, а поточна репрезентативність — явно невизначеною.

Цей кейс **загальний** і не є твердженням про конкретну кампанію відбору
конкретного господарства.

### CASE 10 · Причина сильна, дія слабка

```
cause evidence  = LOCAL_IDENTIFIED / сильний
action evidence = EXPLORATORY_ACTION
```

Система каже: обмеження добре підтверджене; точне втручання має слабший доказ.
Автоматичного успадкування немає.

---

# D. LEGACY EVIDENCE CROSSWALK

Живий продукт містить кілька частково перекривних словників. Аудит показав, що
логіка доказу **розпорошена, а не відсутня**: код уже несе `source`, `used_in`,
`approved / provisional`, розрізняє вимір / модель / оцінку / невідоме, а критерії
використовують `True / False / None` плюс `замало даних`.

| Current / legacy | Canonical mapping | Decision |
|---|---|---|
| `вимір` / `виміряно` | `origin_type = DIRECT_MEASUREMENT`, якщо виміряна саме ця величина | **KEEP → NORMALISE** |
| `модель` | `origin_type = MODELLED_ESTIMATE` | **KEEP → NORMALISE** |
| `оцінено` | Розкласти за методом на `DERIVED_CALCULATION`, `MODELLED_ESTIMATE`, `TRANSFERRED_BENCHMARK` тощо | **SPLIT** |
| `за правилом` | `NORMATIVE_RULE` / `EXPERT_RULE` / `OWNER_POLICY` за застосовністю | **SPLIT** |
| `з даних` | Занадто широко: вимір, запис, похідне або асоціація | **RETIRE AS CANONICAL STATE** |
| `даних немає` | Зазвичай `NOT_MEASURED`; іноді `BLOCKED` або `PARTIAL` | **SPLIT** |
| `замало даних` | `INSUFFICIENT_SAMPLE` | **KEEP → RENAME / NORMALISE** |
| `не розраховується` | `METHOD_UNDEFINED`, `NOT_APPLICABLE`, `BLOCKED` або відсутня залежність | **SPLIT** |
| `сигналу немає` | `NO_SIGNAL_DETECTED` | **KEEP → NORMALISE** |
| `True` criterion | `finding_state = PRESENT`, лише якщо покриття валідне | **RENAME** |
| `False` criterion | `finding_state = ABSENT`, лише якщо справді перевірено | **RENAME** |
| `None` criterion | `finding_state = UNKNOWN` + явна missing reason | **SPLIT / EXPAND** |
| **`кандидат`** | **diagnostic hypothesis / candidate signal** | **KEEP IN LEGACY CROSSWALK → REMAP OUT OF EVIDENCE AXIS** |
| `підтверджено на господарстві` | Залежно від шляху коду: `LOCAL_ASSOCIATION` або `LOCAL_IDENTIFIED`; автоматично не мапиться | **SPLIT** |
| **`доведено`** | Неоднозначне bare word | **SPLIT / CONTEXT-AUDIT** |
| `confidence A/B/C/D` | Legacy змішаний підсумок; лишається лише як legacy display до міграції | **RETIRE AS CANONICAL** |
| `approved=true` | `approval_state = OWNER_APPROVED`, лише якщо поле справді це означає | **RENAME** |
| `provisional` / `попереднє` | `approval_state = PROVISIONAL` | **KEEP → NORMALISE** |
| `approved=false` | Розрізнити `NOT_REVIEWED` і `REJECTED`; булеве недостатнє | **SPLIT** |
| `робочий, підтвердити` | `approval_state = PROVISIONAL` + вимога перегляду | **NORMALISE** |
| зовнішній `source` рядок | лише provenance source | **KEEP**, без автоматичного апгрейду доказу |
| локальні `p / rho / p-value` | статистичні метадані під `LOCAL_ASSOCIATION` | **KEEP**, не причинний клас |
| `не оцінюється: немає скаутингу` | `BLOCKED` або `NOT_MEASURED`, dependency = scouting | **NORMALISE** |
| `немає агрохімії — кислотність невідома` | `NOT_MEASURED` + `finding_state = UNKNOWN` | **NORMALISE** |
| `rule not available for crop` | `METHOD_UNDEFINED`, не «добре» й не «відсутнє» | **NORMALISE** |

## D1. `кандидат` · final decision

`кандидат` **лишається** в legacy crosswalk. Чинний
`app/core/фактор_поля/радар_а.py` реально використовує семантичний ланцюг:

```
рівень низький × індекс < 1,00   → кандидат
кандидат + доказ на господарстві → підтверджено на господарстві
```

Canonical meaning: **diagnostic hypothesis / candidate signal.**

```
NOT an evidence class
NOT a causal effect
NOT a money permission
```

Геометричні вживання того самого слова в інших модулях до цього crosswalk
стосунку не мають.

## D2. `підтверджено на господарстві` · special warning

Чинний код історично використовує це формулювання навколо **локальних
асоціацій** і прямо пише «асоціація, не дослід». Тому воно **не може** автоматично
прирівнюватись до `LOCAL_IDENTIFIED`.

Міграція мусить перевіряти метод під формулюванням. Локальна кореляція, що
пройшла старе правило значущості, лишається `LOCAL_ASSOCIATION`, доки causal /
reliability gates Block 3 справді не задоволені.

## D3. `доведено` · final decision

Blanket mapping `доведено → LOCAL_IDENTIFIED` **не робиться**.

Чинний `радар_а.py` прямо каже: «Слово "доведено" знято… асоціація… а не дослід».
Водночас Block 3 у `main` використовує свої три money-evidence стани. Отже bare
word неоднозначне.

```
доведено → SPLIT / CONTEXT-AUDIT
```

Правило:

```
if causal-identification + reliability gates of Block 3 passed
→ LOCAL_IDENTIFIED

if old local statistical association only
→ LOCAL_ASSOCIATION / ASSOCIATION_ONLY
```

Canonical майбутній словник **не використовує bare `доведено`** без назви того,
ЩО саме доведено і яким методом.

---

# E. MINIMUM MACHINE-READABLE RECORD

Академічна схема на сорок полів не будується.

```
claim_id
entity_id
metric_id / relationship_id

value
unit

grain
data_state
finding_state

origin_type
effect_evidence_class

method
method_version
parameter_version

input_claim_ids[]
source_refs[]

coverage

observed_at / as_of
temporal_state

evidence_strength
uncertainty

transferability_state
conflict_state
approval_state

decision
limit

missing_reason
```

## E1. Conditional requirements

Не всі поля заповнюються для кожного claim:

```
direct pH measurement        → transferability_state not applicable
external transferred effect  → transferability_state mandatory
derived / modelled claim     → method + input_claim_ids[] mandatory
unknown numeric value        → value = null + missing_reason mandatory
time-sensitive claim         → observed_at / as_of або DATE_UNKNOWN mandatory
```

## E2. `decision` та `limit`

```
decision = на яке рішення цей claim має право впливати
limit    = чого цей claim НЕ доводить
```

Обидва **повертаються** в мінімальний запис із canonical atom
`01_КОНТРАКТ.md`. Це не нова вигадка: чинний рантайм уже несе обидва поля —
`радар_а.py` має по дванадцять входжень `"decision"` і `"limit"`, `радар_б.py` —
чотирнадцять разом.

`limit` є **обовʼязковим** для: похідних і модельованих метрик, діагностичних
сигналів, effect claims, агрегованих оцінок і рекомендацій — коли існує
матеріальний ризик прочитати claim сильніше, ніж дозволяє доказ.

```
pH directly measured

limit:
does not by itself establish yield loss caused by acidity
```

## E3. `source_refs[]`

Мінімальне посилання:

```
source_id
source_kind
source_version / date
location / reference
```

Для локальних файлів це може бути `file / sheet / row`. Для досліджень —
`paper / DOI / publication / year`. Повна академічна бібліографічна система не
потрібна.

## E4. MONEY EVIDENCE LINK

Кожна canonical історична причинна атрибуція посилається на `effect_claim_id`,
чий evidence record задовольняє Block 4 і Block 3.

```
ATTRIBUTED MONEY
WITHOUT VALID EFFECT EVIDENCE
= INVALID
```

```
LOCAL_IDENTIFIED     → ATTRIBUTED_LOCAL
TRANSFERRED_EXTERNAL → ATTRIBUTED_TRANSFERRED
anything else        → no Cause booking → UNATTRIBUTED_LOSS
```

Інший клас може зʼявитись лише через майбутню затверджену редакцію Block 3.

---

# E5. MACHINE-CHECKABLE INVARIANTS

## Missing / values

```
1.  data_state != AVAILABLE/PARTIAL AND claim unresolved
    → unknown numeric value MUST NOT be coerced to 0
2.  NOT_MEASURED → origin_type != DIRECT_MEASUREMENT
3.  INVALID → value MUST NOT enter canonical calculation
4.  NOT_APPLICABLE → MUST NOT be treated as failure / problem
5.  INSUFFICIENT_SAMPLE != NO_SIGNAL_DETECTED
6.  NO_SIGNAL_DETECTED != VERIFIED_ABSENT
7.  UNKNOWN_EFFECT != effect_zero
8.  INSUFFICIENT_SAMPLE → target finding_state = UNKNOWN
9.  INSUFFICIENT_SAMPLE MUST NOT be presented as a finding about the field
```

## Origin / derivation

```
10. MODELLED_ESTIMATE != DIRECT_MEASUREMENT
11. MODELLED_ESTIMATE MUST NOT render as DIRECT_MEASUREMENT
12. measured parent inputs do not make derived child measured
13. every derived / modelled value requires method + input_claim_ids[]
14. LOCAL_ASSOCIATION MUST NOT auto-upgrade to LOCAL_IDENTIFIED
15. CHILD RECORD MUST NOT SILENTLY DROP
    PARENT PROVENANCE REQUIRED BY ITS OWN CONTRACT
```

## Exposure / effect

```
16. measured condition / exposure cannot automatically create an effect claim
17. every effect estimate references exposure/state + effect method/evidence
18. TRANSFERRED_EXTERNAL requires known compatible local exposure
19. TRANSFERRED_EXTERNAL requires source
20. TRANSFERRED_EXTERNAL requires transferability_state
21. transferability_state in {NOT_TRANSFERABLE, UNASSESSED}
    → canonical field money booking forbidden
22. external effect without known compatible local exposure
    cannot create field attribution
```

## Coverage

```
23. coverage requires numerator, denominator, denominator_definition, grain
24. numerator <= denominator
25. invalid observations do not count as valid measured numerator
26. changing denominator population requires a new coverage record
27. coverage cannot be used as evidence strength
```

## Grain

```
28. any grain transformation requires aggregation_rule or inference_rule
29. evidence from one grain must not silently become a fact at another grain
30. historical causal money follows Block 3 base grain FIELD × CROP × YEAR
    before higher-level aggregation
```

## Time

```
31. time-sensitive measurement carries observed_at/as_of or DATE_UNKNOWN
32. with no source-backed validity rule, age alone MUST NOT produce STALE
33. STALE_BY_RULE requires an explicit validity rule / source
34. provenance lost in transformation is PROVENANCE_INCOMPLETE
    with reason DROPPED_IN_TRANSFORMATION, not DATE_UNKNOWN
```

## Conflict

```
35. multiple incompatible valid estimates cannot be silently collapsed
36. BLOCKING_CONFLICT → causal money booking blocked
    unless an approved arbitration rule resolves it
37. BLOCKING_CONFLICT cannot silently create causal attribution
38. conflict must preserve all material source references
```

## Approval

```
39. approval_state MUST NOT change evidence_strength
40. evidence_strength MUST NOT change approval_state
41. boolean approved=false is insufficient: NOT_REVIEWED != REJECTED
```

## Recommendations

```
42. every canonical recommendation / action claim has its own evidence record
43. cause evidence cannot be copied to action evidence automatically
44. a strong cause with weak action evidence remains exactly that
```

## Negative facts

```
45. absence of operation record cannot become ABSENT
    unless source completeness is known for that event class and period
46. missing journal row != verified operation did not occur
47. VERIFIED_ABSENT requires valid applicable inputs + defined check
    + adequate coverage + negative result
```

## Money

```
48. every booked Cause amount references a valid effect_claim_id
49. attributed money requires valid effect_claim evidence
50. ASSOCIATION_ONLY cannot independently book causal money
51. RULE_ONLY cannot independently book historical causal loss
52. UNKNOWN_EFFECT produces no Cause booking
53. unbooked causal uncertainty remains UNATTRIBUTED_LOSS per Block 3
54. for one Cause × grain × effect_scope, local and transferred estimates
    cannot independently create duplicate money
```

---

# F. OPEN QUESTIONS FOR OWNER

```
NONE
```

Фінальна read-only перевірка не виявила справжнього конфлікту з locked
Blocks 1–3. Технічні рішення на Власника не перекладаються.

Одне формулювання може бути підтверджене пізніше під час продуктової роботи й
**не** змінює Block 3:

> Block-3 locked phrase `ВИМІРЯНО ТУТ` проти рекомендованого користувацького
> підпису «Ефект оцінено на даних господарства».

---

# G. USER-FACING DERIVED STATES

Це лише presentation views.

| Користувацький підпис | Машинна основа |
|---|---|
| **Виміряно** | прямий вимір саме цієї метрики |
| **Записано в журналі** | авторитетний операційний запис |
| **Оцінено моделлю** | `MODELLED_ESTIMATE` |
| **Розраховано** | `DERIVED_CALCULATION` |
| **Є локальний сигнал** | `LOCAL_ASSOCIATION` / `ASSOCIATION_ONLY` |
| **Ефект оцінено на даних господарства** | `LOCAL_IDENTIFIED` |
| **Норма з дослідів** | `TRANSFERRED_EXTERNAL` |
| **За правилом** | нормативне / експертне правило або рішення Власника |
| **Не виміряно** | `NOT_MEASURED` |
| **Замало даних** | `INSUFFICIENT_SAMPLE` |
| **Не застосовується** | `NOT_APPLICABLE` |
| **Метод не визначений** | `METHOD_UNDEFINED` |
| **Сигнал не виявлено** | `NO_SIGNAL_DETECTED` |
| **Перевірено — ознаки немає** | `VERIFIED_ABSENT` |
| **Ефект невідомий** | експозиція відома, ефект невідомий |
| **Потрібен вимір** | зовнішній ефект відомий, локальна експозиція — ні |
| **Суперечливі дані** | blocking / non-blocking conflict |
| **Давність невідома** | `DATE_UNKNOWN` |
| **Попереднє** | `approval_state = PROVISIONAL` |

UI може спрощувати. **Змінювати зміст — ні.**

---

# H. BLOCK 1 / 2 / 3 COMPATIBILITY

**Block 1** — сумісно. Block 1 уже каже `EVIDENCE ≠ COVERAGE`,
`MISSING_DATA ≠ ZERO`, `MISSING_DATA ≠ FALSE`. Block 4 деталізує `MISSING_DATA`
явними причинами, не змінюючи онтології.

**Block 2** — сумісно. Canonical IDs і semantic types лишаються незмінними.
Block 4 привʼязує provenance / evidence до canonical claims.

**Block 3** — сумісно. Три money-evidence стани Block 3 лишаються авторитетними:

```
ВИМІРЯНО ТУТ · НОРМА З ДОСЛІДІВ · НЕВІДОМО
```

Block 4 пояснює, як вони виводяться:

```
LOCAL_IDENTIFIED · TRANSFERRED_EXTERNAL · UNKNOWN_EFFECT / blocking state
```

**Block 4 не додає четвертого money class.**

---

# I. ARCHITECTURAL CONSEQUENCES

## I1. No universal `status`

Заборонено єдине поле `status`, від якого одночасно очікують відповіді на: чи є
дані; як виведено величину; чи ефект причинний; чи джерело затверджене; чи
впевненість висока. Це різні виміри.

## I2. No confidence-only gates

Заборонено `confidence = A → allow money`. Дозвіл на гроші дається
`effect_evidence_class` + локальна експозиція + grain + conflict + придатність за
Block 3, а не літерою впевненості.

## I3. Missingness propagates, truth is not invented

```
pH unknown → acidity condition unknown → acidity effect blocked      ✔
pH unknown → acidity absent → acidity effect = 0                     ✘
```

## I4. Positive and negative evidence must be symmetric

FieldFactor однаково здатний сказати `PRESENT` і `ABSENT`, але `ABSENT` вимагає
того самого рівня валідності входів, що й `PRESENT`.

## I5. Unknown is a normal product result

`UNKNOWN`, `UNATTRIBUTED`, `INSUFFICIENT_SAMPLE`, `BLOCKED` — валідні виходи. Це
не помилки, які треба косметично закрити.

---

# J. STATUS OF LEGACY RUNTIME

Цей контракт не стверджує, що чинний рантайм йому відповідає.

Чинний продукт містить цінні фрагменти, але кілька словників:

```
вимір · модель · правило · оцінено · даних немає · замало даних
не розраховується · сигналу немає · кандидат
підтверджено на господарстві · A/B/C/D · approved / provisional
```

Вони трактуються як:

```
LEGACY SEMANTICS TO BE MAPPED
```

а не як паралельні canonical стандарти.

Фактична міграція належить до:

```
BLOCK 5 · MIGRATION MATRIX
```

не до Block 4.

---

# K. NOT DONE BY THIS DOCUMENT

- не змінено runtime, формул, UI, money attribution, canonical IDs;
- не змінено data files, report pipeline, Radar A/B, screens 03, 03-2, 04;
- не відредаговано жоден із locked Blocks 1–3;
- не відредаговано `docs/policy_v2/01_КОНТРАКТ.md`;
- не виконано жодної міграції.

```
NEXT:
BLOCK 5 · MIGRATION MATRIX
```
