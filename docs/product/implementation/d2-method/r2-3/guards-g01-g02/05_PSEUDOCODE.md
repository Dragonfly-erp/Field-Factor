# G01/G02 · точний псевдокод · proposed numerical guards

**Статус:** `EXPERT_PROPOSED_NOT_OWNER_SIGNED`. Це **адресне доповнення** до R2, а не нова метеологічна/грошова система. Використай існуючі `погода_сівби.py`, `присуд_сівби.py`, `профіль_сівби.py`, поточний shared event selector. Всі числа неявно беруться зі спільного R2 `D2-NUMERIC/2.0.0`, окрім **нових параметрів сторожів** у `machine/01_G01_G02_RULES.json`.

## 1. Різні режими часу — **обов'язкова умова**

```
A. DECISION_AS_OF(d):
    1. source_available_at < decision_clock(d) або гарантовано завершене до початку d
    2. прогноз погоди, майбутні Tmean, майбутній результат урожайності — НЕ читати
    3. біологічне рішення J: кліматичний контекст лише з ПОВНИХ погодних років,
       які завершилися і стали відомі ДО сівби, плюс позначені сигнали фактичних
       попередніх днів. Непідтверджене вікно -> CLIMATE_CONDITIONAL / UNKNOWN, не факт.
    4. ніколи не переписувати J(d) внаслідок похолодання після d.

B. HISTORICAL_FULL_YEAR(y), ТІЛЬКИ якщо whole weather year y завершений:
    1. усі добові температури в потрібному інтервалі перевірити на missing/duplicate
    2. перевірити коротку відлигу / рецидив холоду В МЕЖАХ ТІЄЇ завершеної
       історичної осені/весни (включно з погодою після candidate date)
    3. це дозволено лише для навчальних / калібрувальних минулих років,
       які були відомі станом на cutoff, або ex post фізичного наслідку політики.
    4. заборонено використовувати target year future для оцінки J as-of target.

C. F_POLICY_REPLAY(test_year):
    1. frozen policy π0/π1 тренувати на prior-to-test-year доступних роках
    2. у кожен день можливого рішення policies() бачать лише завершені дні < d
    3. ЗАФІКСУВАТИ дати обох політик
    4. лише ПІСЛЯ цього відкрити whole test_year для outcome-window q0/q1
    5. BF незалежно від target Yobs та Y4; F=BF*mean_over_complete_heldouts(q1−q0).
```

У реальному коді PR #78 `_перетин_ярий(...)` читає серію `[d..d+N−1]` **від кандидатного дня вперед**. Це можна використовувати як ретроспективну ознаку минулого року, але це **не еквівалент** рішенню на день `d`. В R2 reference `thermal_run(r,d)` читає `[d−3..d−1]`; запропонований G01 читає `[d−9..d−1]`. Замінювати лише число `3→9` без семантичної звірки індексів — помилка.

## 2. G01 · Ярі: кукурудза, соняшник, соя, горох, гречка

```
input: crop, field-soil-class, qualified daily temperature (°C), time cutoff
T*(t) = original R2 soil temp selection, **without** adding a new crop threshold
threshold ∈ {R2.tacc(crop), R2.tcore(crop)}

spring_gate_asof(d, threshold):
    require every completed day [d−9 ... d−1] with source timestamp <= cutoff
    if 1+ missing: return G01_CRITICAL_TEMPERATURE_GAP
    warm9 = [T*(d−k)>=threshold for k in (9,...,1)]
    if count(warm9)>=6 and all(warm9[-3:]):
        return G01_PERSISTENT_AS_OF
    if all(warm9[-3:]):
        return G01_SHORT_WARM_PULSE_UNCONFIRMED
    return G01_NOT_PERSISTENT_AS_OF

spring_anchor_of_completed_past_year(y,threshold):
    require every day from (crop.calendar_start−9d)
      through (crop.calendar_end+10d): no gap, else year not qualified
    for candidate d increasing within R2 calendar domain:
        if spring_gate_asof(d,threshold) != PERSISTENT_AS_OF: continue
        # This line is strictly for already completed PRIOR weather years:
        if >=4 consecutive days with T*(t) <= threshold−2°C
            anywhere within [d ... d+9]: reject candidate as false onset
        else return d
    return G01_NO_PERSISTENT_SPRING_ONSET

historical_year_window:
    a=anchor(tacc); c=anchor(tcore)
    ce=c+R2.span−1; b=ce+R2.tail
    verify a<=c<=ce<=b, and R2 noncensoring domain gates
    return a,c,ce,b

candidate d on target year:
    may use spring_gate_asof(d) observed prefix, but never relapse test
    using actual d+1...d+9. A future cold spell may update later context,
    NOT label the historical judgement at d as a farmer's mistake.
```

**Нові експертні параметри G01:** `warm>=6/9` діб, останні `3/3` теплі; для завершених минулих років рецидив `≥4` послідовні доби `T*<=R2.threshold−2°C` у найближчих `10` днях. Ці числа **поки не схвалені Власником**. На синтетиці 3-денна березнева відлига не відкриває вікно, але підтверджене потепління вже після шести завершених теплих днів може використовуватися без очікування майбутніх 10 днів. Рецидив не можна «знати наперед».

## 3. G02 · Озимі: пшениця, ріпак, жито

```
input: sowing_year, qualified daily Tmean_C, prior complete season(s)
stop_candidate(y,d):
    R2: date >= 07.09, previous/current daily Tmean<5°C for ALL 7 consecutive
    days starting at d (the candidate is identified only after all seven
    cold days completed, not on their first day).

terminal_stop_of_completed_past_year(y):
    require unbroken qualified daily Tmean from R2 sowing calendar_start
        through 31 December, else G02_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE
    for each first day d of 7-day cold streak, increasing from 07.09 to 25.12:
        later = [d+7 ... 31.12]
        if later contains ANY run of >=5 consecutive days Tmean >=7°C:
             reject d as G02_TEMPORARY_COLD_WITH_RECOVERY
             continue scanning subsequent cold streaks
        if len(later) < 14 calendar days:
             mark candidate as G02_TERMINAL_STOP_UNCERTAIN
             continue
        return G02_TERMINAL_STOP_QUALIFIED, stop=d
    if any too-late candidates: return G02_TERMINAL_STOP_UNCERTAIN
    return G02_NO_TERMINAL_AUTUMN_STOP

winter_GDD(crop,d) = Σ[max(Tmean(t)−R2.gdd_base(crop),0)]
    for days t ∈ [d, chosen_stop−1] of the prior completed whole weather year

winter_window: R2 original gmin/gcorelo/gcorehi/gmax unchanged;
    if no stop/thermal range/domain validity: named UNKNOWN, never assumed Dec31.

live_asof(d):
    if a 7-day cold streak has fully occurred by d−1:
        return G02_COLD_RUN_OBSERVED_TERMINALITY_UNKNOWN_AS_OF
    # never infer 'final autumn stop' based on the unknown weather d..Dec31
    else return G02_NO_COLD_RUN_AS_OF

historical_J for target sowing decision d:
    use climatic autumn-end windows from PREVIOUS fully completed years
    known before d; do not use actual target year's Nov/Dec hindsight.
```

**Нові експертні параметри G02:** базова холодна серія R2 `7` діб при `Tmean<5°C` збережена; **додано** критерій повернення тепла `5` послідовних діб при `Tmean>=7°C`, огляд до 31.12 та не менше `14` діб після завершення холодної серії для підтвердження її кінцевості. Пропуск дати/маркеру — **UNKNOWN, не 0 і не «кінець року»**. Числа 5,7,14 — **пропозиція**, не дозвіл на production.

## 4. J / q / S / F та блокування за залежностями

```
classify(J): R2 CORE / ACCEPTABLE / EARLY / LATE / UNKNOWN
    + evidence basis and numeric profile version
    + seasonal window state, cutoff, selected event ID

q(crop,A,window,severity): EXISTING R2 nodes, 0..21 days from outer boundary
    inside acceptable: q=1 model simplification (not proven equal yield)
    missing/unqualified window: q=null with reason, not q=0 or 1

S_external = Yobs*(1-qB/qA) for positive Yobs and eligible dated event.
    Reuse R2 alternative B, evidence gates, same-crop price.
    No valid A -> no historical S; missing actual TARGET weather does not
    by itself forbid explicit prior-climate LOW when sufficient prior years exist.
    Local independent contrast can remain eligible if its own design valid.

F_external = BF × mean_years(q(π1, heldout_outcome_window)
                             −q(π0, heldout_outcome_window))
    Policy π1 for spring must use G01 **as-of** gate when considering d.
    Winter π1 uses prior trained autumn bounds, not the actual future stop.
    BF independent of target Yobs; do not set F=-S.

Value = delta_y_t_ha * approved_same_crop_price_uah_t
    no price => UAH=null with physical delta preserved
    no new ledger; no D1+D2 or S+F or local+external sums
```

**Межі дії цього доповнення:** воно не затверджує G01/G02, не змінює 64 R2 вузли, BF, ціни, кількість культур, crop calendars, розрахунок GDD, Y0/Y4/P2 або правила власних контрастів. Production guard лише після одного конкретного числового погодження; до того runnable code/test/projection integration виконуються за наявним U0–U6 GO без активації чисел.
