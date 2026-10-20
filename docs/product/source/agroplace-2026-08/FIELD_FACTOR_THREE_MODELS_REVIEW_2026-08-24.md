<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 9cb6cbd5ac1abc239d45fc3dc41e2ea48188c1aa285aefc2e4b230dcbc1df14c. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# FIELD FACTOR v1 — РЕЦЕНЗІЯ ПАКЕТА CLAUDE AI ТА ЗВЕДЕННЯ ТРЬОХ ПІДХОДІВ

**Дата:** 2026-08-24  
**Мета:** не створити четверту концепцію, а відібрати те, що реально допомагає завершити, перевірити й реалізувати `Field Factor v1` для Screen 03 та downstream-двигунів.  
**Розглянуті підходи:**

1. поточна модель AgroPlace / ChatGPT: Owner decisions + live runtime + аудит + перший розрахунок ГОСПОДАРСТВО-ПІЛОТ;
2. критика й альтернативні пропозиції Gemini;
3. пакет Claude AI: `DOC0–DOC8` + два патчі.

---

# ВЕРДИКТ В ОДНОМУ АБЗАЦІ

Пакет Claude AI — **дуже сильний системний research-пакет**, але **не готова модель розрахунку Field Factor v1** і тим більше не готова заміна live runtime. Його найкращі частини — правила приналежності даних, контракт сигналу, метод-специфічна семантика, доказ, час, provenance, людський override і відтворюваність. Його найслабше місце — він одночасно намагається закрити Field Factor, Weather, Crop/Hybrid/Seeding, Nutrition, Protection, довідники, governance та майже всю архітектуру AgroPlace. Через це поряд із дуже сильними речами з’являються неперевірені універсальні пороги, нова паралельна система signal ID, прихований рейтинг через FFR, downstream-рекомендації всередині пакета Field Factor і правила, яких ще ніхто не перевірив на ГОСПОДАРСТВО-ПІЛОТ.

**Правильне використання пакета:** не імплементувати цілком. Розібрати на частини; сильні контракти вбудувати в уже прийняті `5 CORE + 5 MEMORY` і чинні runtime signal keys; неперевірені агрономічні правила залишити кандидатами; downstream-архітектуру винести з bounded scope Field Factor v1.

---

# ЧАСТИНА I. ЩО НАСПРАВДІ ЗРОБИВ CLAUDE AI

## 1. Це не один калькулятор, а повна карта світу

Claude AI побудував не просто формули Field Factor. Він розклав AgroPlace на:

- `[F+M]` — поле та його пам’ять;
- `[W]` — погоду;
- `[C]` — довідникові об’єкти й закономірності;
- `[T]` — технологічні рішення;
- `[$]` — комерцію;
- `[E]` — доказ;
- `[τ]` — час;
- `[H]` — людську владу.

Це корисно, бо головна причина помилок у такій системі — не погана формула, а **плутання ролей**. Наприклад:

- поточна погода помилково стає властивістю поля;
- план внесення стає історичним фактом;
- характеристика гібрида стає сигналом поля;
- ціна починає змінювати агрономічний висновок;
- модельована величина показується як виміряна.

Claude дуже добре поставив межі між цими речами. Його «тест приналежності атома» — одна з найкорисніших частин пакета. Він змушує кожну величину відповісти на просте питання: **це властивість поля, зовнішній forcing, довідникове знання, технологічна дія чи комерційний параметр?**

### Мій висновок

Цю частину треба **прийняти як архітектурну дисципліну**, але не обов’язково перетворювати всі позначення `[F]/[W]/[C]/[T]/[$]/[E]/[τ]/[H]` на нові runtime-сутності. Для v1 достатньо зберегти її як правило про межі й ownership.

---

## 2. Найсильніші знахідки пакета Claude AI

### 2.1. Вимір → стан → вимір Field Factor

Claude правильно тримає матрьошку:

```text
сирий або похідний вимір
→ правило переходу
→ керований стан
→ належність до CORE або MEMORY
```

Це значно краще, ніж:

```text
200 значень
→ середнє
→ «поле хороше на 74/100»
```

Людина може бачити число, але механізм читає не число саме по собі, а перевірений стан із методом, порогом, provenance і межею застосовності.

**Брати у v1.**

---

### 2.2. Чотири класи числових якорів

Claude поділив пороги на:

- міжнародні;
- українські, які ще треба звірити;
- локальні declared-дефолти;
- оскаржувані / contested.

Це просте, але дуже правильне рішення. Воно не дозволяє поставити поряд:

- поріг із міжнародного першоджерела;
- число з українського довідника, яке ще не перевірене;
- експертну домовленість;
- спірну агрономічну школу

і назвати все однаково «каноном».

**Брати у Method / Parameter Registry.**

---

### 2.3. Метод є частиною числа

Claude послідовно захищає те, що:

- `P = 50` без методу нічого не означає;
- pH у воді й pH у KCl — не одне число;
- Bray, Olsen, Mehlich, Чиріков, Мачигін не можна мовчки порівнювати;
- температурні суми `SAT10`, `SET6`, `GDU_F` не можна змішувати;
- шкала 9 може означати «стійкий» у одному джерелі й «сприйнятливий» в іншому.

Це не косметика. Це одна з найчастіших причин, чому «розумні» агросистеми рахують нісенітницю.

**Брати без змін як принцип.**

---

### 2.4. `LOW_BY_METHOD`, а не «дефіцит назавжди»

Попередня модель мала небезпечну тенденцію говорити:

```text
P/K достатньо
або
P/K не лімітує
```

на основі одного аналізу та робочого порога.

Claude пропонує чеснішу мову:

```text
LOW_BY_METHOD
NOT_LOW_BY_METHOD
UNKNOWN
```

Це сильне виправлення. `NOT_LOW_BY_METHOD` означає лише:

> за цим методом і цією пробою значення не перейшло нижню межу.

Воно не означає:

> культура гарантовано забезпечена, живлення не потрібне, фактор не може лімітувати.

**Брати у фінальний Signal Registry.**

---

### 2.5. Ворота когерентності

Claude вводить перевірки:

- texture ↔ CEC;
- BD ↔ OM;
- soil type ↔ OM;
- pH ↔ карбонати;
- метод P ↔ карбонатність;
- дубльовані джерела;
- фізично неможливі значення.

Правильна реакція на конфлікт:

```text
не усереднювати
не «підправляти»
не вибирати зручне
→ зберегти обидва
→ назвати CONFLICT
→ залежний висновок HOLD
```

Це прямо відповідає нашій проблемі двох ґрунтових surfaces ГОСПОДАРСТВО-ПІЛОТ.

**Брати. Але конкретні границі plausibility ще треба перевірити.**

---

### 2.6. Довіра і сила — різні осі

Claude дуже добре розводить:

- **довіру**: наскільки добрі входи;
- **силу**: наскільки важливий агрономічний наслідок.

Приклад:

```text
можливе ущільнення
→ потенційно дуже важливий механізм
→ але доказ лише fallback
```

Отже висновок може бути:

```text
агрономічна сила висока
довіра низька
```

а не фальшиве середнє «0,61».

Це одна з найкращих ідей пакета.

**Брати.**

---

### 2.7. `MISSING`, `ZERO`, `EMPTY`, `UNKNOWN`, `CONFLICT`

Claude формалізує те, що проєкт уже захищав словами:

- `ZERO` — реально виміряний нуль;
- `MISSING` — значення мало бути, але його нема;
- `EMPTY` — цей слот свідомо не заповнювався / не застосовується;
- `UNKNOWN` — система не може встановити стан;
- `CONFLICT` — є несумісні джерела;
- `DIVERGENCE` — очікуване/деклароване не збігається з виявленим.

Це сильна база для runtime і UI.

**Брати, але не складати всі ці поняття в одне поле `conflict_status`. Вони належать до різних осей.**

---

### 2.8. Двоканальний скаутинг

Одна польова знахідка має два різні життя:

```text
зараз
→ live evidence цього сезону

після закриття сезону
→ кандидат у довгострокову MEMORY
```

Це правильна модель. Один випадковий сезон не повинен миттєво переписати постійний Field Factor, але й не повинен бути проігнорований у поточному рішенні.

**Брати.**

---

### 2.9. Людський override не знищує engine result

Claude правильно описує:

```text
computed state
+
human override
=
effective state
```

При цьому мають лишитися доступними:

- системний стан;
- ручний стан;
- хто змінив;
- чому;
- коли;
- який доказ додано;
- як повернутися до системного стану.

Це повністю сумісно з уже прийнятим lifecycle AgroPlace.

**Брати, обов’язково додати явний Reset.**

---

### 2.10. Конфлікт не завжди треба «вирішити»

Приклад Claude:

- заробка кукурудзяних решток зменшує ризик Fusarium/DON;
- на схилі інтенсивна заробка може збільшити ерозійний ризик.

Це два різні механізми. Їх не треба складати в один бал і оголошувати переможця. Система повинна показати обидва й передати людині варіанти.

Це зріла логіка DSS.

**Брати як Golden Case для конфлікту різних механізмів.**

---

## 3. Де пакет Claude AI небезпечний

## 3.1. Він створює набагато більше, ніж Field Factor v1

У документах з’являються:

- повна карта Crop/Hybrid/Seeding;
- правила target stand;
- Nutrition strategy;
- Protection strategy;
- обробіток і REPAIR;
- 45-трейтова модель гібрида;
- 40-атрибутна модель діючої речовини;
- модель добрива;
- повний weather substrate;
- evidence database;
- ролі, permission model і escalation engine.

Усе це може знадобитися AgroPlace. Але не все це треба завершити, щоб закрити Field Factor v1 і повернутися до Screen 03.

### Ризик

Ми знову можемо зробити десять чудових документів, але не отримати:

- фінальний Signal Registry;
- перерахований ГОСПОДАРСТВО-ПІЛОТ;
- реалізацію;
- Golden Cases;
- Screen 03.

### Рішення

Розділити:

```text
необхідне для Field Factor v1
vs
downstream backlog
```

DOC3 і більша частина DOC4 не повинні блокувати завершення v1.

---

## 3.2. Нова паралельна signal vocabulary

Current owner decision тримає:

```text
5 CORE + 5 MEMORY
і чинні runtime signal keys
```

Claude створює десятки нових ID:

- A1, A2, A3, A4;
- B1–B4;
- C1–C8;
- D1–D2;
- M-B1…M-B6;
- M-D1…M-D3;
- M-E1…M-E4 тощо.

Самі поняття часто корисні. Проблема не в змісті, а в рівні.

### Правильне використання

Не створювати другий паралельний верхній реєстр. Нові елементи можуть бути:

- `native_measurements`;
- facets;
- subordinate states;
- evidence features;
- causal mechanisms;
- internal calculation steps

**усередині чинних 15 signal keys**.

Наприклад:

```text
CORE_A_TEXTURE
  ├─ texture measurement
  ├─ surface bulk-density facet
  ├─ measured root restriction
  ├─ pan evidence
  └─ crusting evidence
```

а не п’ять нових незалежних top-level сигналів для Screen 03.

---

## 3.3. Generic syndrome rule — прихований score без чисел

Claude пропонує:

```text
два сигнали одного механізму в одному вікні
→ підняти силу на один рівень
```

Це виглядає нечисловим, але залишається універсальною агрегувальною операцією.

### Чому це небезпечно

Два слабкі проксі можуть автоматично стати STRONG, хоча:

- вони походять з одного джерела;
- описують одну й ту саму причину;
- один є похідним від іншого;
- механізм не доведений;
- в іншій культурі комбінація не має того самого значення.

### Рішення

Не використовувати універсальне правило «2 → +1».

Використовувати лише **іменовані синдроми**, для кожного з яких визначено:

```text
механізм
обов’язкові входи
shared lineage
applicability
вікно
evidence floor
точний результат
```

---

## 3.4. Water model знову змішує поле й контекст

Claude правильно каже, що raw weather не належить Field Factor. Але потім його `transfer function` бере:

- буфер поля;
- попит культури;
- постачання погодного вікна

і видає `WATER_STRESS_PRIOR`.

Це вже не властивість поля. Це:

```text
Field × Crop × Weather × Window
```

тобто робота Router / Decision Context.

### Рішення

У `CORE_B` зберігати лише field-side інформацію:

- текстуру й профіль по глибинах;
- measured/modelled water constants;
- effective depth evidence;
- drainage;
- groundwater/capillary evidence;
- infiltration/runoff evidence;
- uncertainty.

А contextual `WATER_STRESS_PRIOR` рахувати зовні Field Factor.

---

## 3.5. `dry_year_delta` має неправильну адресу

У DOC2 він записаний як:

```text
F.CORE_B.dry_year_delta
```

але сам документ визнає, що це виявлена багаторічна відповідь, тобто MEMORY.

Це не дрібна назва. CORE — те, чим поле є; delta — те, як воно поводилося в історії за певним способом класифікації років.

### Правильне місце

```text
MEM_D
→ weather-conditioned historical performance
```

або subordinate facet чинного `MEM_D_YIELD_PERFORMANCE`.

---

## 3.6. Стратифікатор року не доведений

Claude пропонує:

- `P − ET0` за квітень–вересень;
- паралельно ГТК;
- якщо обидва погодились — DRY/NORMAL/WET;
- якщо ні — AMBIGUOUS.

Це акуратніше, ніж просто сума опадів. Але це ще не доведена модель.

### Проблеми

1. `P − ET0` не є балансом вологи в ґрунті.
2. Квітень–вересень не однаково описує озиму пшеницю, соняшник і кукурудзу.
3. ГТК та `P − ET0` не є незалежними свідками: обидва використовують опади й температуру.
4. Відсікання AMBIGUOUS може залишити надто мало dry years.
5. Пороги delta `−0.10 / −0.25` — declared, не перевірені на рішеннях.
6. Один тип року на господарство легальний лише за чинного ГОСПОДАРСТВО-ПІЛОТ one-zone simplification; загальна семантика має бути `Weather Zone / bound series`, не просто farm.

### Рішення

Не канонізувати D5 зараз. Зберегти `DRY_YEAR_DELTA = UNRESOLVED`, доки не буде:

- точного series binding;
- порівняння кількох класифікаторів на ГОСПОДАРСТВО-ПІЛОТ;
- coverage census;
- sensitivity;
- перевірки, чи сигнал змінює рішення осмислено.

---

## 3.7. FFR змішує Field Rating і Field Factor

Claude створює:

- центр RYI;
- надійність через inverse CV percentile;
- резильєнс через min/p10;
- percentile rating;
- A/B/C/D tiers;
- cold-start tier із CORE_B та інших сигналів.

Перша половина — корисні descriptive measurements. Друга — небезпечна.

### Найнебезпечніша частина

```text
нема yield history
→ взяти CORE_B
→ присвоїти B/C/D tier
→ зсунути tier за ущільненням або pH
```

Це фактично зводить різнорідні Field Factor стани в єдиний ordinal field rating. Саме це ми забороняли.

### Рішення

- `Field Rating` лишається окремим продуктом/descriptor.
- RYI, CV, floor, crop-specific behavior можуть жити як виміри MEM_D.
- Не створювати FFR cold-start із CORE.
- Не створювати квартильні A/B/C/D як істину поля.
- За нестачею історії Rating = UNKNOWN / declared existing rating, але не синтетичний tier із Field Factor.

---

## 3.8. Квартилі примусово роблять чверть полів поганими

Claude і Gemini тяжіють до farm-relative percentiles.

Проблема проста:

> якщо всі поля майже однакові, квартилі все одно оголосять 25% найгіршими і 25% найкращими.

Це ranking, а не доказ відмінності.

### Рішення для MEM_D v1

Зберегти:

- median RYI;
- crop-specific RYI;
- CV raw;
- CV normalized;
- floor/ceiling;
- n;
- reference set;
- uncertainty.

Стан `HIGH/LOW` давати лише за versioned method, який довів **роздільну здатність**, а не просто позицію в черзі. Середина може чесно залишитися `INDISTINGUISHABLE / TYPICAL / UNRESOLVED`.

---

## 3.9. Неперевірені downstream BLOCK-и

У DOC3 є правила на кшталт:

- stress marker → BLOCK FIXED ear × верхня третина FAO;
- light/stress field → BLOCK разового повного N;
- два STRONG → нижня чверть коридору густоти;
- REPAIR → заборона піднімати target yield;
- pH-lock → in-furrow;
- конкретні обробітки як required.

Це вже не Field Factor. Це Crop/Hybrid/Seeding/Nutrition/Tillage engines.

Деякі правила можуть бути правильними в окремому контексті. Але зараз вони:

- не перевірені на ГОСПОДАРСТВО-ПІЛОТ;
- часто не мають primary evidence;
- не мають crop-specific applicability;
- можуть виглядати як універсальна агрономія.

### Рішення

DOC3 використовувати як **список consumer hypotheses**, не як implementation contract Field Factor v1.

---

## 3.10. MEM_E знову ризикує стати просто історією дій

Claude кладе в MEM_E:

- nutrient balance;
- факти вапнування;
- історію обробітку;
- рештки.

Це корисні факти. Але канонічне питання `MEM_E_MANAGEMENT_RESPONSE` інше:

> чи є доказ, як саме це поле відповідає на зміну менеджменту?

Історія дій ≠ встановлений response.

### Рішення

Розділити:

```text
Field History / management evidence
→ факти дій

MEM_E state
→ лише causal або quasi-causal response
```

Факти можуть бути inputs для MEM_E. Але якщо культура, норма, живлення й обробіток змінювались разом, `MEM_E = UNRESOLVED` лишається правильним.

---

## 3.11. MEM_C змішує три різні питання

У пакеті поруч стоять:

1. повторення MoA;
2. carryover;
3. resistance suspicion.

Це не одне.

### Правильне розведення

```text
повтор MoA
→ selection-pressure marker

д.р. + дата + доза + label + середовище
→ carryover status

повтор MoA + конкретний вид + невдача контролю + виключені execution causes
→ resistance suspicion
```

Не можна з «група 2 використовувалась шість років» одразу отримати resistance або carryover.

---

## 3.12. Universal `DT50 ×2` не можна канонізувати

Фраза «DT50 ×2 у сухий рік» надто груба для всіх речовин. Поведінка залежить від:

- конкретної д.р.;
- pH;
- температури;
- вологості;
- мікробної активності;
- сорбції;
- формуляції;
- шару;
- label restrictions.

Може існувати як candidate sensitivity scenario для окремих класів, але не універсальна формула Field Factor.

---

## 3.13. DOC6 частково веде до event sourcing, якого Owner не просив

Append-only raw evidence і manifests — добре.

Але canonical Field History за чинним Owner decision може просто виправити помилкове значення. Не потрібно перетворювати кожне виправлення врожайності з 8.2 на 8.6 у видиму бізнес-версію.

### Рішення

Розвести:

```text
raw/source/audit evidence
→ append-only, якщо доступно

canonical operational fact
→ поточне підтверджене значення
```

Field Factor snapshot і calculation manifest зберігаються. Це не означає, що вся Farm History мусить стати event-sourced.

---

## 3.14. Ригідні епохи не збігаються з прийнятим lifecycle

Claude пропонує:

- серпень;
- січень–лютий.

Owner уже прийняв:

- перед осінньою посівною;
- після завершення основного сезону приблизно листопад–грудень;
- event-driven recalculation при consequential evidence.

### Рішення

Зберегти Owner lifecycle. Усередині нього окремі сигнали можуть мати свої natural refresh windows, але не підмінювати бізнес-процес двома новими жорсткими епохами.

---

## 3.15. «Скаут завжди виграє» — занадто сильне

Скаутинг часто кращий за модельну фазу. Але скаут також може бути:

- одиничним;
- неправильно прив’язаним до поля;
- неповним;
- зробленим у нетиповій зоні;
- помилково визначеним.

### Рішення

Не «скаут виграє автоматично», а:

```text
model vs scout conflict
→ evidence arbitration
→ source quality + spatial coverage + timestamp
→ confirmed phase or DIVERGENCE
```

---

# 4. РЕЦЕНЗІЯ КОЖНОГО ДОКУМЕНТА

## DOC0 — Навігатор

### Що добре

- пакет реально зшитий;
- показані залежності;
- видно відкриті Owner decisions;
- `[UA-звірити]` і `[DECLARED-дефолт]` винесені в черги;
- знайдено два внутрішні патчі.

### Що слабко

Навігатор говорить, що ланцюжок «замкнутий». Він замкнутий **документально**, але не доказово:

- пороги не звірені;
- ГОСПОДАРСТВО-ПІЛОТ не перераховано за цією моделлю;
- transfer matrix не наповнена;
- CORE_E порожній;
- runtime не змінений;
- Golden Cases не пройдені.

### Придатність

Висока як карта research-пакета. Низька як receipt готовності v1.

---

## DOC1 — Карта всесвіту

### Що добре

Найкращий документ для boundaries:

- Field/Weather/Catalog/Technology/Commerce;
- evidence/time/human overlays;
- plan ≠ actual;
- current Weather ≠ Field Factor;
- action changes CORE only after evidence;
- scouting has live and memory channels;
- clear ownership test.

### Що виправити

- не робити твердження «інших потоків немає» абсолютним runtime canon;
- performed action не повинна автоматично ставати Field Memory — лише eligible effect/evidence;
- crop affinity чітко підпорядкувати MEM_D;
- business refresh не замінювати новими epoch dates;
- не називати contextual water transfer частиною persistent Field Factor.

### Придатність

**Висока як boundary contract після звуження.**

---

## DOC2 — Signal Registry

### Що добре

Найбільша цінність пакета для майбутнього final registry:

- фіксована картка сигналу;
- method-specific values;
- min evidence;
- data ladder;
- coherence gates;
- false-strong repair;
- окремі disease/pest/weed mechanisms;
- чесний CORE_E gap;
- explicit provenance.

### Що виправити

- не замінювати current 15 keys десятками new top-level signals;
- dry-year delta перенести в MEM_D;
- water profile не прив’язувати до crop root depth усередині CORE;
- generic syndrome escalation прибрати;
- усі scientific thresholds звірити;
- MEM_E facts не називати response;
- nutrient balance не видавати за стан запасу;
- carryover/resistance/selection pressure розвести;
- contextual impacts винести в consumer contracts.

### Придатність

**Сильний draft внутрішнього Method Registry; не готовий canonical Signal Registry.**

---

## DOC3 — Influence map, FFR, cascade

### Що добре

- non-compensatory logic;
- corridors intersect, not average;
- FFR cannot erase a constraint;
- lexicographic comparison;
- conflict remains visible;
- output says what can remove a limitation.

### Що виправити

- FFR не є частиною Field Factor;
- cold-start FFR від CORE — відхилити;
- A/B/C/D quartiles — не канонізувати;
- hard rules for hybrid, N, density, tillage — downstream candidates only;
- REPAIR gate with target-yield ceiling — поза scope v1;
- generic “one STRONG beats any number” can guide ordering, but not become universal biological truth outside named mechanism.

### Придатність

**Середня як downstream design inventory; низька як Field Factor calculation contract.**

---

## DOC4 — Models of reference objects

### Що добре

- rich trait storage;
- source-native scales;
- explicit direction;
- thermal systems typed;
- active ingredient ≠ product;
- plant-back numbers live only in LABEL;
- conflict not averaged;
- agronomy/commercial envelopes separated.

### Що виправити

- 45 traits / 40 attributes are not v1 blockers;
- vendor claims must not become load-bearing;
- most content belongs Data Foundation / Hybrid / Protection / Nutrition lanes;
- for Field Factor now extract only minimal dependencies needed by MEM_C and consumers.

### Придатність

**Висока as Foundation backlog; low as immediate FF v1 task.**

---

## DOC5 — Weather

### Що добре

- weather forcing outside Field Factor;
- actual/forecast/climatology separated;
- weather events remain pure meteorological facts;
- phenology, not calendar;
- no forecast writes MEMORY;
- series/method/version awareness;
- prior vs observed response divergence.

### Що виправити

- transfer function output belongs contextual router;
- matrix is not specified until actual cells/rules exist;
- D5 not validated;
- `P−ET0` is descriptor, not soil-water balance;
- farm-year type should really be zone/series-year;
- dry-year thresholds need validation;
- AMBIGUOUS may destroy coverage.

### Придатність

**Strong boundary contract; calculation method remains research candidate.**

---

## DOC6 — Evidence

### Що добре

Це, на мою думку, **найсильніший документ пакета**:

- Q record;
- method, unit, direction;
- source classes;
- uncertainty;
- derivation DAG;
- conflict gates;
- trust ≠ force;
- manifest;
- glass-box explanation;
- what removes limitation.

### Що виправити

- use a lightweight version compatible with current runtime;
- do not force all Farm History into append-only event sourcing;
- weakest-link applies to conjunctive prerequisites, not every possible evidence combination;
- `AMBIGUOUS` is not the same axis as `CONFLICT`;
- crypto chain is useful but can be deferred behind dependency/method hash;
- distinguish intentionally not applicable from “not planned measurement”.

### Придатність

**Very high after simplification.**

---

## DOC7 — Time

### Що добре

- fast layer cannot silently mutate slow layer;
- plan/season/done/settled separated;
- GDD carries base/cap/system;
- winter crops need autumn and spring-regrowth anchors;
- live evidence has TTL;
- actual scout observation can recalibrate model placement;
- harvest, not calendar year, closes a crop cycle.

### Що виправити

- preserve Owner refresh schedule;
- not every persistent signal needs an intrinsic phenological window;
- scout does not automatically win;
- raw observation can remain history after live modifier expires;
- new verified lab evidence may trigger event-driven recalculation immediately;
- VVV authority must be explicit.

### Придатність

**High as temporal contract after reconciliation.**

---

## DOC8 — Human authority

### Що добре

- human action has author and reason;
- declaration does not overwrite measurement;
- override does not erase engine state;
- constitutional invariants cannot be bypassed in one run;
- explicit escalation criteria;
- Method Owner and decision log.

### Що виправити

- distinguish agronomic-risk BLOCK from legal/safety/integrity BLOCK;
- add explicit Reset;
- retain a fallback escalation for a new consequential conflict;
- private author reputation is unnecessary for v1;
- “system is silent after decision” must not suppress alerts after facts change;
- Method Owner = Valentyn is an Owner decision, not a fact produced by Claude.

### Придатність

**High as governance proposal, not calculation.**

---

# 5. ВЕРДИКТ ЩОДО ДВОХ ПАТЧІВ

## P2.1 — B4 points to DOC5, not DOC3

**Прийняти.**

Це чисте виправлення посилання. Воно не змінює агрономію, лише повертає читача до фактичного місця опису transfer function.

---

## P6.1 — add `AMBIGUOUS`

**Прийняти зміст, змінити технічне місце.**

Правильне розрізнення:

```text
AMBIGUOUS
= classifiers disagree
→ exclude from this derived method

DIVERGENCE
= prior/declaration/model and discovered reality disagree
→ investigate
```

Але `AMBIGUOUS` не обов’язково має бути глобальним `conflict_status` Q-запису. Краще:

```text
classification_status = AMBIGUOUS
```

для конкретного classifier result.

---

# ЧАСТИНА II. ЗВЕДЕННЯ ТРЬОХ ПІДХОДІВ

# 6. ЩО СИЛЬНОГО В КОЖНОМУ

## 6.1. Поточна модель AgroPlace / ChatGPT

### Найсильніше

1. Вона сидить на **реальному owner-accepted каркасі**:
   - long-lived Field;
   - `FIELD_CORE + FIELD_MEMORY`;
   - 5+5;
   - current signal vocabulary;
   - Rating окремо;
   - no aggregate score;
   - candidate→confirm→current;
   - snapshots;
   - override/reset;
   - current weather outside;
   - persistent response may enter Memory.

2. Вона має **live runtime**, а не тільки документи.

3. Вона вже пройшла перший реальний аудит:

```text
PROVEN / PARTIAL / WRONG / NOT_IMPLEMENTED
```

4. Вона має перший ГОСПОДАРСТВО-ПІЛОТ calculation proof:
   - 21 fields;
   - 336 signal rows;
   - 168 real yield observations;
   - 231 data-gap tasks;
   - explicit MEASURED / DECLARED / DERIVED / MODELLED / REFERENCE / UNKNOWN.

5. Вона чесно залишила:
   - soil authority conflict;
   - CORE_E unresolved;
   - MEM_E unresolved;
   - DRY_YEAR_DELTA unresolved.

### Найслабше

1. Чинні signal keys місцями compound і занадто широкі.
2. CORE_B ще не має сильної фізичної water/profile model.
3. PTF calculation 0–30 cm чутлива до дивних OM/BD.
4. soil source conflict не закритий.
5. current nutrient/relief/rotation semantics були false-strong.
6. MEM_C bridge modelled, Foundation join pending.
7. MEM_D state thresholds ще потребують validation.
8. lifecycle не реалізований повністю.

### Правильна роль у фінальній v1

**Це скелет і executable baseline. Його не зносимо.**

---

## 6.2. Gemini

### Найсильніше

1. Gemini добре атакував слабкі місця, які легко не помітити:
   - AWC лише 0–30 cm;
   - porosity ≠ root access;
   - CEC ≠ PAW;
   - shallow rotation labels;
   - weak HRAC bridge;
   - management attribution;
   - crop-specific performance;
   - need for broader data acquisition.

2. Він корисно наполягав:

```text
нема direct
→ шукай derived/modelled/proxy/external/manual
→ лише потім UNKNOWN
```

3. Його evidence ladder стала хорошою основою, яку Claude формалізував.

4. Він правильно підштовхнув до richer Physical/Hydrological/Chemical/Spatial/Operability view.

### Найслабше

1. Часто змішує Field Factor і downstream recommendation.
2. Пропонує універсальні пороги без достатньої authority.
3. Квартилі MEM_D створюють ranking, а не field truth.
4. Екстраполяція до 1 m може вигадати profile.
5. Fuzzy/LLM product→AI→HRAC не є canonical identity.
6. Простий seasonal rainfall не описує phase-specific drought.
7. Деякі формули/коефіцієнти схожі на «правдоподібну агрономію», а не доказ.

### Правильна роль у фінальній v1

**Gemini — adversarial reviewer і генератор acquisition routes, не автор фінального калькулятора.**

---

## 6.3. Claude AI

### Найсильніше

1. Найкраща систематизація.
2. Найкращий Signal Card format.
3. Найкращий evidence/time/human contract.
4. Найкраще розведення trust/force.
5. Найкраща метод-специфічна семантика.
6. Найкращі coherence gates.
7. Хороший механізм conflict/divergence.
8. Сильна downstream explainability.

### Найслабше

1. Scope explosion.
2. Нова parallel vocabulary.
3. Багато неперевірених rules.
4. Немає власного ГОСПОДАРСТВО-ПІЛОТ rerun.
5. Немає live implementation.
6. FFR/cold start змішує Rating і Factor.
7. transfer function виходить за межу Field Factor.
8. downstream BLOCK-и виглядають канонічними раніше evidence.
9. rigid epochs не збігаються з Owner lifecycle.
10. частина infrastructure overbuilt for v1.

### Правильна роль у фінальній v1

**Claude — contract designer і formalizer. Його структура має посилити чинну модель, а не замінити її.**

---

# 7. ПОРІВНЯННЯ В ОДНІЙ ТАБЛИЦІ

| Критерій | Поточна модель / ChatGPT | Gemini | Claude AI |
|---|---|---|---|
| Відповідність Owner decisions | Найвища | Часткова | Висока на каркасі, але scope розширений |
| Live runtime | Є | Немає | Немає |
| Реальний ГОСПОДАРСТВО-ПІЛОТ calculation | Є | Немає повного | Немає |
| Агрономічна критичність | Сильна, але bounded | Дуже сильна й агресивна | Широка, системна |
| Evidence/provenance | Сильна | Корисна, але менш формальна | Найсильніша |
| Signal Registry format | Неповний | Ескізний | Найкращий |
| Threshold authority | Часткова | Часто слабка | Змішана: добре маркована, але багато не звірено |
| No-score discipline | Сильна | Нерівна | Сильна, крім FFR/cold start і generic escalation |
| Water model | Реальний, але крихкий | Правильно атакує, ризикує вигадати 1 m | Гарна межа, але transfer/D5 не доведені |
| MEM_D | Реально відтворений | Пропонує невдалу квартильність | Корисні facets, небезпечний FFR tier |
| MEM_E | Чесно UNRESOLVED | Правильно вимагає causality | Ризик змішати raw history і response |
| MEM_C | Реальний bridge, але modelled | Справедливо критикує identity | Сильна схема, але не закритий join |
| Product readiness | Найвища, але не завершена | Низька | Низька без pruning та implementation |
| Найкраща роль | executable baseline | adversarial stress-test | formal contract source |

---

# 8. ЯКИМ МАЄ БУТИ ФІНАЛЬНИЙ FIELD FACTOR v1

## 8.1. Не нова онтологія

Залишається:

```text
FIELD_FACTOR
= FIELD_CORE
+ FIELD_MEMORY

CORE_A Physical / root access
CORE_B Water behavior
CORE_C Chemistry / buffering
CORE_D Spatial structure
CORE_E Inherent operability

MEM_A Rotation memory
MEM_B Biological memory
MEM_C Protection legacy
MEM_D Performance / stability
MEM_E Management response
```

Залишаються current top-level runtime signal keys.

Нові ідеї Claude живуть як:

- measurements;
- facets;
- subordinate states;
- rules;
- evidence;
- mechanisms;
- consumer mappings.

---

## 8.2. Чотири рівні, які не можна змішувати

```text
1. SOURCE FACT
2. DERIVED / MODELLED MEASUREMENT
3. FIELD FACTOR STATE
4. CONTEXTUAL CONSEQUENCE / DECISION
```

Приклад:

```text
texture + BD by depth
→ modelled profile-capacity range
→ CORE_B_PROFILE_CAPACITY_LIMITED
→ у контексті maize × dry flowering window стає density/maturity tension
```

Третій рівень належить Field Factor. Четвертий — Router / downstream engine.

---

# 9. РЕКОМЕНДОВАНА ФІНАЛЬНА СЕМАНТИКА ПО 5+5

## CORE_A — Physical / root access

### У v1 має містити

- texture як вимір;
- bulk density лише з depth/method;
- measured restriction by horizon;
- penetrometer evidence, якщо є;
- crusting/compaction history як fallback, окремо маркований;
- effective rooting depth лише measured/modelled з чесним діапазоном.

### Не має стверджувати

- пористість = root access;
- 0–30 cm = весь root profile;
- good surface BD = no root restriction;
- tillage history = measured pan.

---

## CORE_B — Water behavior

### У v1 має містити

- active carrier:
  - drainage;
  - measured/modelled profile water capacity;
  - groundwater/capillary evidence;
  - infiltration/runoff where available;
  - UNKNOWN.
- capacity by depth layers / range;
- source class and sensitivity;
- no crop-specific root envelope inside master state.

### Downstream, не Field Factor

```text
field profile
× crop rooting envelope
× weather window
→ contextual water stress prior
```

### Заборонити

- CEC = PAW;
- 0–30 AWC extrapolated to 1 m as fact;
- transfer matrix output stored as persistent Field Factor;
- current drought mutating CORE_B.

---

## CORE_C — Chemistry / buffering

### У v1

- pH by method;
- base saturation marker, not universal balance truth;
- OM by method;
- analyte-specific nutrient state:
  - LOW_BY_METHOD;
  - NOT_LOW_BY_METHOD;
  - UNKNOWN;
- soil-analysis availability/conflict as evidence status;
- method/carbonate gates;
- salinity/sodicity only where actual data exists.

### Важлива межа

`CORE_C_SOIL_ANALYSIS` не є агрономічною «якістю поля». Це evidence/readiness state. Він може залишитися current key, але не повинен голосувати як незалежний causal constraint.

---

## CORE_D — Spatial structure

### У v1

- DEM-derived slope/aspect/curvature where available;
- declared range where no DEM;
- depressions/wet spots as declared/scouted;
- erosion events as evidence;
- spatial scope.

### Не можна

- `RELIEF_CALM` без spatial evidence;
- slopeRaw називати measured DEM;
- геометрію автоматично перетворювати в operability score.

---

## CORE_E — Inherent operability

### Мінімальний v1, який реально можна реалізувати

Питання:

> чи має конкретне поле стійкі внутрішні властивості, через які доступ або виконання робіт повторно обмежуються незалежно від кількості техніки господарства?

Inputs:

- access points / permanent obstacles;
- field shape and headlands, але не synthetic score;
- recurring impassability;
- recurring wetness/access delay linked to this field;
- slope/drainage-caused operational delay;
- repeated actual execution records;
- declared expert state with author where data absent.

States можуть бути:

```text
OPERABILITY_LIMITATION_CONFIRMED
OPERABILITY_LIMITATION_RECURRENT
DECLARED_OPERABILITY_LIMITATION
NOT_ESTABLISHED
UNKNOWN
```

Не входять:

- кількість тракторів;
- сушарка;
- labour;
- contractor availability;
- logistics capacity;
- budget.

---

## MEM_A — Rotation memory

### У v1

- actual crop sequence;
- explicit unknown years;
- predecessor;
- return interval facts;
- host-family history;
- provenance.

### Не у Field Factor state

- `DIVERSE`;
- `SUPPORTS`;
- «rotation healthy».

Це інтерпретує Rotation Engine.

---

## MEM_B — Biological memory

### Обов’язково розвести

```text
OBSERVED
RECURRENT_OBSERVED
NOT_OBSERVED_WITH_COVERAGE
UNKNOWN
MODELLED_PRESSURE_SUSPECT
```

Не називати host sequence або wet weather «спостереженою хворобою».

Disease, pest і weed keys залишаються окремими.

Shared lineage не дає одному pressure три незалежні голоси.

---

## MEM_C — Protection legacy

### Мінімальна послідовність truth

```text
actual product/application fact
→ canonical product identity
→ component / active ingredient
→ MoA group
```

Поки identity bridge не доведений:

```text
MODELLED_NORMALIZATION
не CURRENT canonical truth
```

Окремі виходи:

1. repeated MoA exposure;
2. carryover restriction;
3. resistance suspicion.

Для carryover потрібні щонайменше:

- active ingredient;
- application date;
- rate where relevant;
- label plant-back;
- environment modifier with source;
- planned candidate crop.

Null date = HOLD.

---

## MEM_D — Performance / stability

### Залишити measurements

- `YIELD_INDEX_GENERAL`;
- `YIELD_INDEX_BY_CROP`;
- `CV_RAW`;
- `CV_INDEX`;
- `INDEX_FLOOR`;
- `INDEX_CEILING`;
- weather-conditioned facets only after validated method;
- n and reference set.

### Не робити

- forced quartiles;
- FFR cold-start from CORE;
- one composite field quality score;
- crop affinity from 1–2 випадкових років as strong state.

### v1 state logic

Поточний empirically anchored method можна лишити як `PROVISIONAL_LOCAL@version`, якщо він має documented provenance. Новий method приймається лише після side-by-side ГОСПОДАРСТВО-ПІЛОТ/147-field validation.

Середина, яку дані не розрізняють, має право бути:

```text
TYPICAL / INDISTINGUISHABLE
```

а не штучно B або C tier.

---

## MEM_E — Management response

### У v1

Стан з’являється лише за:

- controlled contrast;
- strip trial;
- repeated comparable contexts;
- quasi-experimental design;
- або сильний causal evidence bundle.

### Інакше

```text
UNRESOLVED_CONFOUNDED_MANAGEMENT_HISTORY
```

Це не дефект. Це правильний результат.

Raw fertilizer/tillage/protection facts залишаються Field History та evidence inputs.

---

# 10. ЩО БРАТИ З CLAUDE AI ЗАРАЗ

## Прийняти майже без змін

1. atom ownership test;
2. signal-card template;
3. anchor classes;
4. `LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN`;
5. coherence gates;
6. trust separate from force;
7. typed MISSING/ZERO/EMPTY;
8. measured/declared/derived/modelled distinctions;
9. derivation lineage;
10. conflict preserved, no averaging;
11. computed state + human override;
12. live vs persistent memory separation;
13. method/version/reference-set requirement;
14. P2.1 patch;
15. semantic difference AMBIGUOUS vs DIVERGENCE.

## Прийняти після адаптації

1. Q-schema — lightweight and compatible with live runtime;
2. calculation manifest — dependency/method hash first, crypto chain later;
3. time model — Owner refresh schedule + signal-specific triggers;
4. water profile — by depth/range, not one point;
5. biological sub-signals — as internal facets under current keys;
6. CORE_E evidence contract;
7. catalog direction/scale rules — via Foundation;
8. named syndromes only;
9. DIVERGENCE queues;
10. human role model with block classes and Reset.

## Не приймати у Field Factor v1

1. wholesale DOC1–DOC8 runtime ontology;
2. FFR cold-start from CORE;
3. A/B/C/D quartile rating as Field Factor;
4. generic 2-signals→rank-up syndrome;
5. universal `DT50 ×2`;
6. D5 `(b)+(d)` as current truth;
7. transfer output inside Field Factor;
8. fixed-ear/FAO hard block without separate validated engine;
9. universal N single-dose block;
10. REPAIR target-yield ceiling;
11. full 45/40 catalogs as v1 blocker;
12. rigid Aug/Jan epoch replacement;
13. scout always wins;
14. event-sourcing requirement for all Farm History;
15. author reputation system.

---

# 11. РЕКОМЕНДОВАНІ OWNER-РІШЕННЯ ПО ЧЕРЗІ D1–D5

## D1 — Soil source authority

**Не обирати джерело по красі або по field labels.**

Потрібен bounded reconciliation:

- source identity;
- sample campaign;
- date;
- depth;
- method;
- field assignment;
- spatial scope;
- transformation history;
- currentness.

До резолюції залежні soil states = `CONFLICT/HOLD`.

---

## D2 — Manual rating scale

Не створювати новий Claude FFR tier.

Зберегти governed `Field Rating` окремо від Field Factor, у чинній 20-point semantics продукту. Якщо source workbook має 1–10, спочатку встановити його реальну шкалу; не конвертувати мовчки.

---

## D3 — Method Owner

Для v1 логічно, щоб Method Owner був один — Owner/Валентин — із можливістю делегування. Це прискорює канонізацію й не створює committee paralysis.

Але Method Owner затверджує не «правдоподібне число», а evidence bundle:

- source;
- method;
- applicability;
- version;
- test;
- consequence.

---

## D4 — FFR number or tier

**Зняти як питання Field Factor lane.**

FFR у Claude-формі не потрібен для завершення Field Factor. Field Rating уже окрема сутність. MEM_D measurements можуть бути числовими; Field Factor aggregate tier не потрібен.

---

## D5 — Year stratifier

Не приймати `(P−ET0)+(HTC agreement)` зараз.

Потрібний separate research/calculation slice:

- correct Weather Zone binding;
- classifiers compared;
- years per class;
- crop/phase applicability;
- sensitivity;
- ГОСПОДАРСТВО-ПІЛОТ result;
- effect on decisions.

До цього `DRY_YEAR_DELTA = UNRESOLVED`.

---

# 12. НАСТУПНИЙ BOUNDED МАРШРУТ ДО ГОТОВОГО v1

## Крок 1 — Final scope reconciliation

Створити один короткий mapping:

```text
current 15 signal keys
→ final meaning
→ Claude internal facets accepted
→ Gemini critiques addressed
→ excluded downstream logic
```

Без нового universe document.

---

## Крок 2 — Final Signal Registry

Для кожного current key заповнити:

- питання;
- required/optional inputs;
- source/Data Owner;
- method;
- measured/derived/modelled;
- state vocabulary;
- thresholds;
- applicability;
- min evidence;
- failure/UNKNOWN;
- shared lineage;
- consumers;
- refresh trigger.

Порогові твердження з `[UA-звірити]` та `[DECLARED]` не стають current без рішення.

---

## Крок 3 — Resolve load-bearing data authorities

У такому порядку:

1. soil authority;
2. field identity/geometry links;
3. MEM_C active-ingredient/MoA bridge;
4. Weather Zone/series binding;
5. CORE_E evidence carriers.

---

## Крок 4 — Recalculate ГОСПОДАРСТВО-ПІЛОТ

Показати для кожного сигналу:

```text
source facts
→ transformations
→ state
→ confidence
→ unresolved
```

Обов’язково зробити old-vs-new delta.

---

## Крок 5 — Agronomic stress tests

- no false strong;
- no hidden score;
- no double counting;
- method/depth conflict;
- modelled vs measured;
- sensitivity;
- insufficient n;
- split/merge;
- current weather does not mutate Factor.

---

## Крок 6 — Implement lifecycle

```text
RECALCULATE
→ CANDIDATE
→ compare delta
→ CONFIRM
→ CURRENT
→ SNAPSHOT

HUMAN OVERRIDE
→ effective state
→ RESET
→ computed state restored
```

Dependency hash includes only load-bearing inputs/rules.

---

## Крок 7 — Golden Cases and Screen 03

Мінімум:

1. soil conflict;
2. only 0–30 cm water evidence;
3. no DEM, declared slope only;
4. missing predecessor year;
5. repeated MoA but no resistance proof;
6. carryover with null date;
7. MEM_E confounded;
8. Rating vs detected MEM_D divergence;
9. current drought does not rewrite Field Factor;
10. human override/reset;
11. split/merge lineage;
12. CORE_E recurrent access limitation.

Після зелених Golden Cases — live implementation receipt і handoff назад у Screen 03.

---

# ФІНАЛЬНИЙ ВИСНОВОК

Три підходи не треба усереднювати.

Правильна збірка така:

```text
ПОТОЧНА МОДЕЛЬ / CHATGPT
→ дає accepted product skeleton, runtime і реальний calculation proof

GEMINI
→ атакує агрономічні слабкості й змушує шукати дані/моделі

CLAUDE AI
→ дає найкращі formal contracts для signal/evidence/time/human governance
```

Фінальний Field Factor v1 має бути:

```text
CURRENT 5+5 + current signal keys
+
Claude signal/evidence discipline
+
Gemini stress-tests and acquisition imagination
+
ГОСПОДАРСТВО-ПІЛОТ verification
+
live implementation
```

Але він **не** має містити:

- нову universe ontology як обов’язковий runtime;
- FFR cold-start;
- generic syndrome algebra;
- неперевірені hard downstream rules;
- повний Hybrid/Protection/Nutrition catalog як умову завершення;
- weather contextual calculation, замаскований під persistent Field Factor;
- красиві thresholds без primary evidence або local validation.

**Отже пакет Claude AI не відкидаємо. Навпаки: з нього можна взяти приблизно третину як дуже сильний фундамент final contracts, ще частину — як research backlog, а решту треба свідомо не впускати у v1. Саме так він прискорить завершення Field Factor, а не відкриє ще один безкінечний цикл теорії.**
