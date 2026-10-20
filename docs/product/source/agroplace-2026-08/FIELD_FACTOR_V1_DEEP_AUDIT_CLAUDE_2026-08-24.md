<!-- FieldFactor · копія джерела із серпневого хендофу Agroplace (24–26.08.2026). ЧЕРНЕТКА-ДЖЕРЕЛО, НЕ АВТОРИТЕТ: не є погодженням, контрактом чи порядком робіт. Ідентифікатори господарства-пілота замасковано. SHA-256 оригіналу: 176d95df287094a2b57ff80ce7334bae19855697f6e39ce843895ec004e3adbb. Опис теки — ЩО_ТУТ.md, перелік — ІНДЕКС.md. -->

# AGROPLACE · FIELD FACTOR v1
# НЕЗАЛЕЖНИЙ ГЛИБОКИЙ АУДИТ ТРЬОХ ДОКУМЕНТІВ
**Аудитор:** Claude (Anthropic) · **Дата:** 2026-08-24
**Вхід:** `AGROPL_1.MD` · `AGROPL_2.MD` · `AGROPLACE_ГОСПОДАРСТВО-ПІЛОТ_FIELD_FACTOR_CALCULATION_V0_1_2026-08-24.xlsx`
**Метод:** обидва MD прочитані повністю; Excel перевірено програмно — всі 14 аркушів, формули витягнуті й перераховані незалежно (Saxton–Rawls, MEM_D, терцилі, розподіли станів, bootstrap), формули Dashboard звірені з підписами.
**Межа цього аудиту:** доступу до live Git у цій сесії немає. Твердження про runtime несуться з `AGROPL_2` як документальний доказ (позначаються `RUNTIME-PER-AGROPL_2`), а не як самостійно перевірений код. Усе, що я перерахував власноруч із XLSX, позначено `RECOMPUTED`.

Теги доказовості: `SOURCE-SUPPORTED` — випливає з матеріалів; `RECOMPUTED` — незалежно відтворено мною з даних; `INFERENCE` — мій висновок з наявних фактів; `NEW PROPOSAL` — моя нова пропозиція.

---

# A. EXECUTIVE VERDICT

## Що справді сильне

1. **MEM_D математика відтворюється до третього знака.** Я перебудував усі 168 індексів з `Yield_Obs` незалежно: general index по всіх 21 полях збігся з книгою і з `AGROPL_2` (діапазон 0.871–1.109; 20 TYPICAL / 1 HIGH; crop-specific 4/96, усі — озима пшениця: 1.069 / 0.944 / 0.944 / 0.889; CV-пар 68; Pearson Rating~index 0.512, Spearman 0.321 — точно як заявлено). `RECOMPUTED`. Книга має parity-колонки — це рідкісний рівень доказової дисципліни.
2. **Saxton–Rawls транскрибовано без жодної помилки в коефіцієнтах.** Усі шість рівнянь (θ1500t, θ1500, θ33t, θ33, θ(S−33)t, θS) звірені почленно з Saxton & Rawls 2006. `RECOMPUTED`.
3. **Формули Dashboard рахують саме те, що підписано.** «Water model input-sensitive 13/21» = сума трьох станів `…INPUT_SENSITIVITY_HIGH` (8+4+1); чотирнадцятий HIGH-прапор (cf17) маскується станом `DRAINAGE_LIMITATION_DECLARED` — тому 13, не 14. Це чесно. `RECOMPUTED`.
4. Дисципліна UNKNOWN (CORE_E, MEM_E, DRY_YEAR_DELTA — 21/21), відмова MEM_E від хибної причинності, відсутність aggregate score, Source/Method Register — усе підтверджується.

## Що небезпечно (нове, знайдене цим аудитом)

1. **CORE_B: стан фактично будується на «сценарії чутливості», який Method Register оголошує неканонічним.** Формула `AWC band` читає колонку `AWC sens mm` (OM обрізане до 8%), і саме ця смуга стає станом `MODELLED_AWC_FARM_RELATIVE_*`. FF-M04B каже: «Not a canonical data correction». Отже задекларована роль методу суперечить фактичному підключенню. `SOURCE-SUPPORTED`.
2. **Фарм-відносні терцилі AWC — диференціація на рівні шуму.** Увесь розкид AWC(sens) по господарству — **7.8 мм** (44.0–51.8), межі терцилів розділяють **2.4 мм**, тоді як власна невизначеність PTF Saxton–Rawls по θ33/θ1500 — порядку 0.03–0.07 v/v, тобто **±10–20+ мм** на шарі 300 мм. Ярлики UPPER/LOWER TERCILE стверджують відмінність, якої модель роздільно не бачить. 10/21 полів міняють терциль між raw- і capped-сценарієм; cf04 з найвищим raw AWC господарства (72.5 мм) падає в НИЖНІЙ терциль після обрізання OM. `RECOMPUTED`.
3. **Raw-сценарій фізично суперечливий для високо-OM рядків:** модельована насиченість θS перевищує пористість з виміряної щільності (cf04: θS=0.942 проти пористості 0.743; cf02: 0.910 проти 0.800) — «води більше, ніж пор». Це доводить вихід за домен PTF, а не просто «чутливість». `RECOMPUTED`.
4. **Колонка «Area document» у Field_Summary, схоже, приєднана за рангом, а не за ідентичністю.** Обидві колонки площ (документна і геометрична) строго монотонно спадають по всіх 21 рядках; геометрія збігається з гектарами, зашитими в коди (B1.5-208ha ≈ 207.0; B2.2-72 ≈ 71.8), а документна — ні з кодом, ні з геометрією (дельти від −31.8 до **+91.6 га**, cf01 «EXACT»: 298.6 проти 207.0). Дві незалежно відсортовані послідовності, зшиті позиційно — той самий клас дефекту, що й «assignment by laboratory-ID order» у ґрунтових протоколах. На стани v0.1 не впливає (площа не є входом), але отруює паспортний носій і критична для CORE_E та будь-якої майбутньої економіки на гектар. `RECOMPUTED` факт монотонності; `INFERENCE` — ранговий join.
5. **CORE_A: фактичний метод — плаский поріг 1.4/1.75, а Method Register заявляє «texture-specific reference bounds (Jones 1983)».** Рядки Signal_Detail показують «BD vs reference ideal≤1.4, restriction>1.75» для всіх полів незалежно від текстури. Для clay loam поріг обмеження ~1.55–1.65, не 1.75. Станів це сьогодні не змінює (max BD = 1.38), але це розрив «метод-у-реєстрі ≠ метод-у-формулі». `SOURCE-SUPPORTED`.
6. **MEM_D: жодна порогова схема не дасть чесного ранжування середини на n=8.** Bootstrap (1000 ресемплів, 90% CI): **у всіх 21 полів довірчий інтервал general index накриває медіану господарства (1.0)**; навіть крайні cf15 (0.871) і cf09 (1.109) мають інтервали, що перетинаються. Поточні 20 TYPICAL / 1 HIGH — не «слабка роздільність порогів», а приблизно чесне відображення того, що n=8 взагалі підтримує. Примусові квартилі дали б 6/8/2/5 — вироблення рангу з шуму. `RECOMPUTED`.
7. **CEC-колонка в Soil_Inputs порожня в усіх рядках**, хоча `AGROPL_2` цитує CEC 26.3/52.9 з Drive-книги — доказова книга не донесла один із носіїв, на який спирається аудиторський текст. І три поля (cf02, cf04, cf05) мають ідентичний OM = 22.8% — схоже на стелю методу або копіювальний артефакт; має увійти в протокол резолюції ґрунту. `SOURCE-SUPPORTED`.

## Що зберегти / перерахувати / що блокує final v1

**Зберегти:** каркас 5+5 і 15 signal keys; signal contract; MEM_D формули та reference sets; UNKNOWN-поведінку; MEM_E-відмову; Source/Method Register як жанр; заборону aggregate score; воркбучні перейменування станів (nutrient → `NO_LOW_P_K_BY_WORKING_BOUNDARY`, relief → `LOW_DECLARED_SLOPE_RANGE`, rotation → `DIVERSE_SEQUENCE_OBSERVED`) — вони вже ремонтують три runtime-стани, названі WRONG у `AGROPL_2`.

**Перерахувати:** CORE_B — прибрати фарм-відносні терцилі як носій стану, перейти на interval-aware подання (нижче, §6.3); CORE_A — текстуро-специфічні пороги; area document — пере-join за ідентичністю; MEM_A — додати family-facet до стану; per-signal census формалізувати з Dashboard у smoke.

**Блокує final v1:** D1 (soil authority) — 12 з 16 сигналів прямо чи опосередковано сидять на контестованій ґрунтовій поверхні; R1 (canonical input service); R6 (persisted lifecycle); MEM_C bridge (0 емісій при 21/21 raw-повторах); DRY_YEAR_DELTA (немає легітимного стратифікатора).

---

# B. PER-SIGNAL AUDIT — 15 signal keys + CORE_E

Колонки згруповані; в кожній клітинці — пункти 1–18 з ТЗ. «Док.» = v0.1 книга+MD; «RT» = runtime за `AGROPL_2`.

| # | Signal · питання про поле · агрозміст state | Що реально рахується (Док. / RT) | Inputs · depth · units · methods · origin · формула | Thresholds · authority · min evidence · applicability | State vocabulary · lineage/double-count · consumer | Verdict | Дефект → Repair → Acceptance test |
|---|---|---|---|---|---|---|---|
| №1 | **CORE_A_TEXTURE** — «чи фізика 0–30 см обмежує корінь?» Агрозміст: скринінг щільності поверхневого шару, не root access. | Док.: texture class + BD-скрин + porosity=1−BD/2.65. RT: clay≥40→heavy, sand≥60→light, інакше medium; заявляє root access/capacity, споживаючи лише текстуру (`RUNTIME-PER-AGROPL_2`). | Declared sand/silt/clay (%), BD (г/см³, MEASURED_AS_ASSERTED, спірне джерело), 0–30 см. Формула фактична: «ideal≤1.4, restriction>1.75» — плаский поріг. Porosity: DERIVED, particle density 2.65 (провал для органіки). | Заявлено Jones 1983/USDA texture-specific — фактично плаский 1.4/1.75. Min evidence: BD профіль по глибинах + пенетрометр для root-access тверджень. Applicability: мінеральні ґрунти; 0–30 лише. | `NO_DENSITY_RESTRICTION_DETECTED_0_30` (+`__UNUSUALLY_LOW_BD_SOURCE_REVIEW` при BD<0.8 — 6 полів). Lineage: текстура ділиться з CORE_B (оголошено в RT); OM↔BD зв'язка — кандидат у lineage-review. Consumer: display. | **PARTIAL** | Дефект: реєстр ≠ формула; RT overclaim root access; PD 2.65 при можливо органічних ґрунтах. Repair: впровадити текстуро-залежну таблицю Jones/USDA як parameter-registry entry; перейменувати семантику в surface-density screen; penetrometer route (Data Gap вже стоїть). Test: заміна порога не змінює жодного стану на ГОСПОДАРСТВО-ПІЛОТ (max BD 1.38) — golden «no-flip»; для synthetic BD=1.60 clay loam → стан RESTRICTION_SUSPECTED, а при плоскому порозі був би NO_RESTRICTION. |
| №2 | **CORE_B_WATER_BEHAVIOUR** — «яка властива водна поведінка поля?» Агрозміст: модельована ємність вологи 0–30 + декларований дренаж; НЕ PAW. | Док.: S&R AWC у 2 сценаріях; band на **capped**-сценарії; drainage-пріоритет (cf17). RT: CEC-proxy <12/12–25/≥25 + drainage; чесно каже CEC≠PAW (`RUNTIME-PER-AGROPL_2`). | Sand/clay (declared, %), OM (спірне, %), BD (спірне). S&R 2006 — транскрипція вірна (`RECOMPUTED`). AWC=(θ33−θ1500)×300 мм. Band: `IF(W≤48.498; LOWER; IF(W≤50.921; MIDDLE; UPPER))` — **W = AWC_sens**. MODELLED. | Терцилі Q33/Q67 — MODELLED_REFERENCE_SET з 21 значення; Δ між межами 2.4 мм ≪ невизначеності PTF (±10–20+ мм). OM cap 8: фактично = домен застосовності S&R (їхній датасет виключав OM>8) — тобто це не «припущення аудиту», а межа самого джерела; але як **applicability gate**, не як корекція даних. Min evidence для сильнішого CORE_B: retention curve / профіль по глибинах (Gap вже стоїть). | `MODELLED_AWC_FARM_RELATIVE_{L/M/U}_TERCILE(__INPUT_SENSITIVITY_HIGH)` · `DRAINAGE_LIMITATION_DECLARED`. Lineage: texture+OM+BD — один субстрат, що живить CORE_A, CORE_B, CORE_C_OM → double-vote ризик реальний. Consumer: display. | **WRONG** (терцильна претензія + сценарне підключення); сирі величини — PARTIAL | Дефект: (а) стан на неканонічному сценарії; (б) терцилі стверджують відмінність нижче роздільності моделі; (в) θS>porosity на high-OM raw (cf04 0.942>0.743). Repair (`NEW PROPOSAL`): персистити **абсолютне** AWC(capped)±інтервал (±1.64·RMSE·300) з провенансом; band лише interval-aware: якщо інтервал перекриває межу → `INDISTINGUISHABLE`; на ГОСПОДАРСТВО-ПІЛОТ чесний v1-стан ≈ `MODELLED_AWC_NO_FARM_DIFFERENTIATION` + drainage + sensitivity прапори. Test: golden-case «інтервал накриває обидві межі → жодного терцильного ярлика»; «canonical scenario column» задекларована й одна. |
| №3 | **CORE_C_PH** — «яка реакція середовища?» Дескриптивний клас. | Док.: pH H₂O класи <5.5/5.5–6.5/6.5–7.3/7.3–8/≥8; 12 slightly acidic / 9 neutral. RT: те саме, але field assignment MODELLED. | pH H₂O + pH KCl (MEASURED_AS_ASSERTED, Drive-книга, конфлікт із протоколами: 6.3–7.2 проти 7.84–7.91). | Пороги — текстовий ярлик, не registry entry. Applicability downstream (P-доступність, MoA-персистентність) — контекстна, не в state. | `SLIGHTLY_ACIDIC/NEUTRAL_BY_PH_H2O`. Lineage-кандидат: pH↔P availability, pH↔carryover (оголосити при lineage-review). | **PARTIAL** | Дефект: конфлікт джерел робить навіть напрям (кисле проти лужного!) невизначеним — 7.8 і 6.3 це різні агрономічні світи. Repair: registry entry + HOLD до D1. Test: після резолюції — жоден pH-стан без підтвердженого assignment. |
| №4 | **CORE_C_BASE_SATURATION** — «чи є катіонний маркер?» | Ca≥85 → `CA_DOMINANT_MARKER` (11/21); Na>5 маркер; сума Ca+Mg+K+Na+H ≈ 100 ✓ (`RECOMPUTED`). RT: те саме + causal wording про витіснення Mg/K (overclaim). | %-насичення (MEASURED_AS_ASSERTED). CEC-колонка порожня — носій, на який посилається AGROPL_2, у книзі відсутній. | Ca 85 / Mg 8 / Na 5 — expert labels без evidence-package. | Маркер, не limitation ✓ у книзі. Lineage-кандидат: base sat ↔ K/Mg supply. | **PARTIAL** | Дефект: порожній CEC; несиметричний словник (немає стану при Ca<85 крім «NO_MARKER» — ок для v1). Repair: донести CEC; registry entry для 85/8/5. Test: census 11/21 стабільний після донесення CEC (маркер не залежить від CEC). |
| №5 | **CORE_C_ORGANIC_MATTER** — «скільки ОР і чи вірити джерелу?» | Класи <2/2–3/3–4/≥4; 14 полів `__SOURCE_REVIEW` (OM>8). | OM % (спірне: 1.2–22.8 у Drive проти ~3.5 у протоколах). | Класи «для чорноземів» без pinned evidence; ≥2→CAPACITY (RT) — надто універсально. | `OM_{LOW/MEDIUM/GOOD/HIGH}_BY_WORKING_CLASS(__SOURCE_REVIEW)`. Lineage: OM живить CORE_B PTF і корелює з BD → той самий субстрат тричі. | **PARTIAL** | Дефект: конфлікт 3.5% проти 12–23% — можлива методна різниця (гумус за Тюріним проти LOI, де карбонати/глина завищують LOI) плюс різний mapping — `INFERENCE`, перевіряється в протоколі §6.1. Repair: HOLD до D1; у reconciliation включити метод визначення ОР. Test: обидві кампанії з задекларованим методом на 3 полях-зондах. |
| №6 | **CORE_C_NUTRIENT_SUPPLY** — «чи є елементи нижче методної межі?» | Док.: element-specific (P Bray 10/20; K NH₄Ac 100/200), state = `NO_LOW_P_K_BY_WORKING_BOUNDARY` (12) / `ONE_OR_MORE_LOW_BY_METHOD` (9); Mg і S **вимірені й показані, але не входять у state**. RT: `ADEQUATE / не обмежують` — WRONG (`RUNTIME-PER-AGROPL_2`). | P Bray-1 мг/кг; K NH₄Ac мг/кг; Mg, S мг/кг. MEASURED_AS_ASSERTED, спірне джерело. | Пороги методні; crop/target/CEC applicability відсутня → adequacy заборонена ✓ у книзі. Min evidence для decision-use: culture-specific contract. | Compound state ховає Mg/S: cf06 Mg=50, S=10.9; cf07 Mg=42, **S=4** — реально низькі, а стан читається «нічого низького». Lineage: base sat ↔ K/Mg. | RT: **WRONG** → після ремонту **PARTIAL** (книга) | Дефект: назва compound-state чесна («P_K»), але читач бачить «no low». Repair: element-specific стани `P_/K_/MG_/S_{LOW/NOT_LOW/UNKNOWN}_BY_METHOD` без агрегату, або в compound явно перелічувати перевірені елементи. Test: cf07 має емисувати `MG_LOW_BY_METHOD`+`S_LOW_BY_METHOD` після ремонту; слово ADEQUATE відсутнє в усіх станах (grep-guard). |
| №7 | **CORE_C_SOIL_ANALYSIS** — «чи є аналіз і чи можна йому вірити як польовому?» Evidence/readiness state, не causal ✓. | `ANALYSIS_PRESENT__SOIL_SOURCE_CONFLICT_OPEN` — 21/21. RT: missing→UNRESOLVED ✓. | Дата, лабораторія, source status. | — | Правильно тримає `missing ≠ normal` і `present ≠ confirmed`. | **PROVEN** | Repair: додати окремий стан `ANALYSIS_PRESENT__ASSIGNMENT_UNCONFIRMED` для протокольної поверхні (це вже рекомендовано в AGROPL_2 — підтримую). Test: обидва прапори незалежні в census. |
| №8 | **CORE_D_RELIEF** — «чи є просторова експозиція?» | Док.: upper declared slope>3% → `EROSION_EXPOSURE_POSSIBLE...` (7) / `LOW_DECLARED_SLOPE_RANGE` (14); без DEM немає CALM ✓. RT: `RELIEF_CALM/CAPACITY` — WRONG (`RUNTIME-PER-AGROPL_2`). | Declared slope range (парсинг останнього числа — крихко), aspect declared. USER_DECLARED. | 3% — робоча межа, груба без DEM/форми/довжини схилу. | Словник книги чесний. | RT: **WRONG** → книга **PARTIAL** | Дефект: parse-last-number зламається на «0.5–3%» проти «3–5%» форматів. Repair: структуроване поле slope_upper; DEM ladder: SRTM/Copernicus 30 м → локальний DEM → manual survey. Test: golden на 3 паспортних формати схилу; після DEM — стан лише з DEM-провенансом. |
| №9 | **CORE_E_OPERABILITY** — «які властиві операційні обмеження поля?» | Не рахується ніде. `OPERABILITY_NOT_ESTABLISHED` 21/21. | Наявне: geometry (area 61–207 га), access notes відсутні. | — | — | **NOT_IMPLEMENTED** | Мінімальний CORE_E v1 — §6.6 нижче. Test: див. golden-cases §6.6. |
| №10 | **MEM_A_ROTATION_PATTERN** — «яка фактична послідовність культур?» Факт послідовності, не здоров'я ✓. | Док.: Shannon H (1.32–1.56), effective crops (3.7–4.8), top share (0.25–0.375), max consecutive repeat=1, family shares, min return intervals — повна фактологія. RT: ≤2 unique → narrow, інакше `DIVERSE/SUPPORTS` — WRONG, 21/21 DIVERSE (`RUNTIME-PER-AGROPL_2`). | Field History 2018–2025, DERIVED. | «Diverse» без family-осі: **Poaceae top-share 0.50–0.625** на тих самих полях (пшениця+ячмінь+кукурудза — одна родина) — заголовок «різноманітно» при злаковій домінанті. `RECOMPUTED`. | `DIVERSE_SEQUENCE_OBSERVED` 21/21 → нульова дискримінація. Lineage-кандидат: rotation ↔ recurrent disease/weed. Consumer: Rotation Engine (інтерпретація — там ✓). | **PARTIAL** (книга) / **WRONG** (RT) | Repair: state = факт + family-facet: `MIXED_SEQUENCE__POACEAE_DOMINANT_{share}` без оцінного слова; інтервали повернення в measurements ✓ вже є. Test: cf03 (Poaceae 5/8) отримує family-facet; заборона слова SUPPORTS у MEM_A (grep-guard). |
| №11 | **MEM_B_DISEASE** — «який записаний тиск хвороб?» | mean star≥3 & share≥40% → recurring. Розподіл: 20 INTERMITTENT / 1 RECURRENT_HIGH ✓ (`RECOMPUTED` з Field_Summary). | Raw назви (Альтернаріоз…), зірки 0–5, 2 слоти/категорію/сезон; **23 рядки з зіркою 0** у 545 — знаменник покриття не визначений. DERIVED_FROM_USER_RECORDS. | Пороги — product heuristic без authority. Identity: raw name, Foundation join pending. | `INTERMITTENT/SINGLE/RECURRENT(_HIGH)_RECORDED` — чесна мова «записано». Lineage: MEM_B↔MEM_A. | **PARTIAL** | Repair: coverage-semantics (чи можна записати «оглянуто, не виявлено»); harmful_object_id join; пороги в registry як provisional. Test: нульова зірка ≠ відсутність запису в knamennику; census після join незмінний або пояснений. |
| №12 | **MEM_B_PEST** — те саме питання для шкідників. | 14 INTERMITTENT / 6 RECURRENT_HIGH / 1 RECURRENT ✓. | Як §11. | Як §11. | Як §11. | **PARTIAL** | Як §11. |
| №13 | **MEM_B_WEED** — те саме для бур'янів. | 10 / 6 / 5 ✓. | Як §11. | Resistance з зіркової історії не виводиться ✓ — і не виводиться в книзі. | Як §11 + syndrome-кандидат з MEM_C (§H). | **PARTIAL** | Як §11. |
| №14 | **MEM_C_HERBICIDE_MOA_LEGACY** — «чи повторюється селективний тиск однакових MoA?» | Док.: legacy A/B/O/C1/F1/K3/F2 → HRAC 1/2/4/5/12/15/27 — **мапінг звірено, всі сім відповідностей вірні** (ACCase→1, ALS→2, auxins→4, PSII→5, PDS→12, VLCFA→15, HPPD→27); повтор ≥3 сезонів → marker; 21/21. RT: код є, **емісій 0** — реконструкція 217 без MEM_C збігається (`RUNTIME-PER-AGROPL_2`, арифметично перевірено: 21×9+15+13+21×3−... = 217 ✓). | Raw MoA labels + роки; MODELLED_NORMALIZATION. cf01: група 2 у 6 сезонах, група 15 у 5. | ≥3 сезони — provisional. Це маркер тиску, НЕ resistance і НЕ carryover ✓. | `REPEATED_MOA_EXPOSURE_RECORDED`. | **NOT_IMPLEMENTED** (RT) / книга PARTIAL | Дефект: міст raw label → canonical HRAC мертвий у runtime. Repair: Foundation join product→component→MoA; per-signal census smoke із заваленим до фіксу тестом `MEM_C_emissions ≥ 1 on ГОСПОДАРСТВО-ПІЛОТ fixture`. Test: після фіксу census = 21; null-date рядки — окремий лічильник. |
| №15 | **MEM_D_YIELD_PERFORMANCE** — «яка фактична відносна результативність поля?» | 7 вимірювань; index=yield/median(crop,year,farm); general=median; floor/ceiling; crop-specific ≥3р.; CV_RAW/CV_INDEX; стан за 0.727/1.070. Все відтворено точно (`RECOMPUTED`). | Actual yields т/га 2018–2025, DERIVED_FROM_ACTUAL; reference set явний. | 0.727/1.070 — локальні емпіричні (регресія на 147 полях), versioned ✓. n_min=2 для general — слабко для «зрілої» пам'яті. Bootstrap: **всі 21 CI накривають 1.0** — середина принципово нероздільна на n=8. | `LOCAL_PERFORMANCE_{TYPICAL/HIGH/LOW}`. Шість полів мають general рівно 1.000 (квантовані врожаї → маса ties у медіані). Consumer: Screen 03, yield-gap. | **PROVEN** (математика, дескриптивно) / **PARTIAL** (зрілість) | Repair: НЕ квартилі (див. §6.10 — старий-проти-нового розподіл); додати CI/indistinguishability-подання і maturity-tier (n≥5 → stable descriptor). Test: поле з n=2 ніколи не показується без `PROVISIONAL`-прапора; UI показує інтервал. |
| №16 | **MEM_E_MANAGEMENT_RESPONSE** — «чи відповіло поле на зміну менеджменту?» | Рахує лише готовність контексту; culture/rate/tillage/nutrition/рік змінювались разом → `UNRESOLVED_CONFOUNDED…` 21/21. | Field History; DERIVED_READINESS_ONLY. | Потрібні strip trials / повторювані порівнянні контексти (§6.12). | Правильна відмова. | **PROVEN** (refusal) | Не «докручувати формулу». Test: наявність будь-якого MANAGEMENT_RESPONSE-стану без evidence-bundle → провал census-guard. |

Окремий рядок поза 5+5: **DRY_YEAR_DELTA** — `UNRESOLVED` (yearClasses не подаються; попередній rainfall-tercile класифікатор не впорядкував урожаї — `RUNTIME-PER-AGROPL_2`). Залишається UNRESOLVED до окремого затвердженого стратифікатора (§6.11).

---

# C. DEEP DIVES

## C.1 Soil authority (§6.1)

**Дві поверхні — два внутрішньо когерентні, але несумісні світи.**

Runtime-протоколи (значення MEASURED, assignment MODELLED за порядком лабораторних ID): pH 7.84–7.91, OM ~3.5%, CEC ~28, Ca ~94% — когерентний портрет карбонатного чорнозему. Drive/workbook-поверхня (field-labelled, SAT LAB): pH 5.7–7.2, OM 1.2–22.8%, BD 0.47–1.38 — і тут ключова перевірка, якої не було в жодному документі: **зв'язка OM↔BD усередині Drive-поверхні внутрішньо узгоджена** за відомою емпіричною залежністю (BD падає з ростом OM приблизно як у моделі змішування Adams: для OM=22.8 очікувано ~0.65–0.70, виміряно 0.47–0.68; для OM=2.0 очікувано ~1.45, виміряно 1.38; для OM=12.3 очікувано ~0.9, виміряно 0.83). `RECOMPUTED`+`INFERENCE`. Тобто Drive-поверхня — не «шумні числа», а послідовний портрет **органо-мінеральних / осушено-торфових ґрунтів**, які в Україні реально існують. Прошу зважити: це НЕ означає, що вона правдива для ГОСПОДАРСТВО-ПІЛОТ — це означає, що конфлікт кампанійно-методичного рівня, а не рівня одруківки, і його не можна закрити «здоровим глуздом».

Гіпотеза механізму розбіжності OM (перевіряється, не стверджується): протоколи могли нести **гумус за Тюріним** (~1.7×OC), а SAT LAB — **LOI**, який у глинистих/карбонатних ґрунтах завищується структурною водою і карбонатами; плюс різний sample→field mapping. `INFERENCE`.

Додаткові факти книги, що мають увійти в резолюцію: ідентичний OM=22.8 на cf02/cf04/cf05 (стеля методу? копіювання?); порожня CEC-колонка Soil_Inputs при цитованих CEC в AGROPL_2; BD<0.8 на 6 полях; 21 «Актуальний» рядок + 4 історичні (cf01, cf05, cf10, cf14) з малими дельтами між кампаніями — внутрішня повторюваність Drive-поверхні висока, що теж аргумент «не шум».

**Reconciliation protocol (`NEW PROPOSAL`, конкретно):**

```text
RP-1  Дістати первинні PDF обох джерел: протоколи (лаб, метод по елементу,
      sample IDs, дати) і SAT LAB звіти. Порівняти МЕТОДИ: OM (Тюрін/LOI/ДСТУ),
      P (Bray-1/Чиріков/Мачигін!), K (NH4Ac/Чиріков), pH (H2O/KCl/сольова).
      Українські лаби часто дають Чиріков/Мачігін — якщо так, «P Bray» у книзі
      вже методологічно неправильно підписаний.
RP-2  Chain of custody: хто відбирав, GPS-треки, глибина, кількість уколів,
      дата кожної кампанії → sample→field mapping доказово, не за порядком ID.
RP-3  Польовий зонд істини на 3 полях-екстремумах: cf02 (OM 22.8, BD 0.53),
      cf06 (OM 2.0, BD 1.38), cf17 (декларований поганий дренаж).
      Відбір з GPS, паралельно у 2 лабораторії, OM двома методами (Тюрін + LOI),
      BD кільцями по 0–10/10–20/20–30.
RP-4  Матриця рішення: (а) зонд підтверджує високий OM → ґрунти органо-мінеральні
      → S&R незастосовний, PD 2.65 хибна, CORE_B переходить на retention-curve
      шлях; (б) зонд підтверджує низький OM → Drive-поверхня трансформована/
      демо/чужа → повертаємось до протокольних значень, але assignment ЛИШАЄТЬСЯ
      MODELLED → потрібен field-labelled перевідбір; (в) змішано → карта ґрунтових
      відмін, поля належать різним світам.
RP-5  Версіювати результат як soil_source_rev у dependency hash.
```

**HOLD до резолюції:** CORE_A (через BD), CORE_B, CORE_C_PH, CORE_C_BASE_SATURATION, CORE_C_ORGANIC_MATTER, CORE_C_NUTRIENT_SUPPLY — показувати можна з прапором конфлікту (як зараз), load-bearing — ні. **Не HOLD:** CORE_C_SOIL_ANALYSIS (конфлікт — сам його зміст), CORE_D, усі MEM_* (історійні), CORE_E.

## C.2 CORE_A (§6.2)

Розплутування: **measurement** = sand/silt/clay (тут — declared, не measured!), BD; **facet** = texture class, porosity(derived); **state** = surface-density screen 0–30; **downstream mechanism** = root restriction, crusting, plow pan — жоден не доведений цими входами. RT-твердження «root access» з самої текстури — заборонити (вже вимога R3-класу). Пороги: плаский 1.4/1.75 замінити текстуро-залежними (Jones 1983 growth-limiting BD як функція глини; USDA/NRCS таблиця) — параметр-реєстрова заміна, що сьогодні не фліпає жодного стану (max BD 1.38 < навіть clay-специфічної межі ~1.47) → дешевий ремонт із golden «no-flip». Поверхневий BD ≠ root access: без пенетрометра/профілю глибин максимум чесного — «у 0–30 см обмеження щільністю не виявлено». Depth semantics: явно нести layer у кожному вимірі (вже є «0–30 cm only» ✓).

## C.3 CORE_B (§6.3) — математичний і агрономічний аудит water model

1. **Шар 0–30 без підґрунтя.** AWC 0–30 ≈ 44–52 мм — це третина-чверть реального кореневого буфера. Виводити 1 м з 0–30 заборонено (згоден); efficient rooting depth залишається UNKNOWN до пенетрометра. Якщо колись показується профільна оцінка — лише як `MODELLED range` з явним припущенням про підґрунтя.
2. **S&R транскрипція вірна; монотонність перевірена**: похідна квадратичної корекції θ33 = 1+2.566·θ33t−0.374 > 0 у робочому діапазоні → без немонотонних сюрпризів. `RECOMPUTED`.
3. **Домен PTF.** Датасет S&R 2006 обмежений мінеральними ґрунтами з OM ≤ 8% — отже cap 8% слід трактувати не як «корекцію даних» (заборонено, згоден), а як **межу застосовності джерела**: при OM>8 модель формально не визначена. Доказ виходу за домен на raw: θS>porosity на 8 полях (макс. розрив 0.199 на cf04) — модель «наливає» води більше, ніж є пор. `RECOMPUTED`.
4. **Particle density 2.65** — хибна для органічних ґрунтів (реальна ~1.4–1.5 для органічної фракції); якщо RP-4(а), porosity-формула теж іде під заміну (мінерально-органічна суміш) або у відмову.
5. **Фарм-відносна смуга.** Розкид 7.8 мм, межі через 2.4 мм, невизначеність моделі ±10–20+ мм → терцильні ярлики без роздільної здатності; 10/21 фліпів між сценаріями; band до того ж читає sens-колонку всупереч FF-M04B. Це головний ремонт CORE_B.
6. **Drainage** — окремий носій: декларація (USER_DECLARED), не вимір; пріоритет над band (cf17) правильний як консервативний, але compound-стан втрачає другий носій (band для cf17 зникає) — розвести на два виміри в одному signal (band + drainage-facet) без подвійного голосу (одна lineage-родина «водний субстрат»).
7. **Groundwater/capillary contribution** — UNKNOWN, не моделювати.
8. **Мінімальний чесний CORE_B v1 (`NEW PROPOSAL`):**

```text
Персистити: AWC_0_30_modelled_capped (мм) ± interval; scenario=OM_CAPPED_8_SR_DOMAIN;
           OM_raw, OM_used, BD, sand/clay + провенанс кожного;
           drainage_declared; sensitivity_flags {OM_OUT_OF_DOMAIN, THETA_S_GT_POROSITY}
Стан:      MODELLED_AWC_WITHIN_SR_DOMAIN__NO_FARM_DIFFERENTIATION   (якщо інтервали полів
           взаємно перекриваються — випадок ГОСПОДАРСТВО-ПІЛОТ сьогодні)
           або interval-aware band, лише коли інтервал поля не перекриває межу
           + DRAINAGE_LIMITATION_DECLARED як facet
UNKNOWN:   до RP-4 всі значення з прапором SOIL_SOURCE_CONFLICT_OPEN; PAW = UNKNOWN завжди
```

## C.4 CORE_C (§6.4)

`CORE_C_SOIL_ANALYSIS` — evidence/readiness state, і це правильно; він PROVEN саме тому, що не претендує на causal. pH-семантика: метод нести в назві стану (`_BY_PH_H2O` ✓); KCl показувати поруч ✓. P/K/Mg/S: метод-специфічні класи — але перевірити RP-1, чи це справді Bray-1 (див. ризик Чиріков/Мачигін). Словник `LOW_BY_METHOD / NOT_LOW_BY_METHOD / UNKNOWN` — правильний; compound-стан або елементний розпис (моя рекомендація — елементний: cf06/cf07 кейси Mg/S доводять сліпу зону compound). Base saturation: маркер без causal wording ✓ (книга), RT-wording ремонтувати. False-strong: у книзі вже немає ADEQUATE — заборону закріпити grep-guard'ом у CI. Method × carbonate gates: до підтвердження pH-світу (кислий чи карбонатний — D1!) жодних carbonate-логік не вмикати.

## C.5 CORE_D (§6.5)

`slopeRaw` парсинг останнього числа — крихкий (golden на формати «1-3%», «0.5–3%», «3-5%»). Declared проти DEM: declared дає лише «можливу експозицію» (7/21) і «низький декларований діапазон» (14) — обидва чесні; `RELIEF_CALM` без DEM заборонено (RT-ремонт). Aspect declared є в паспорті (нести як facet, без стану). Spatial scope: внутрішньопольова неоднорідність UNKNOWN. Ladder: SRTM/Copernicus GLO-30 (безкоштовно, ~30 м — достатньо для slope-розподілу й flow accumulation на полях 60–200 га) → комерційний DEM/дрон → manual. Мінімальний DEM-крок закриває CORE_D до PARTIAL-strong за один спринт даних.

## C.6 CORE_E (§6.6) — мінімальний робочий v1

**Inherent property поля:** точки доступу та їх якість; внутрішні перешкоди (опори, яри, мочарі); декларований мокрий вхід/дренаж як activation-контекст; геометрична форма — лише descriptive facet (без compactness-score, згоден із забороною). **Не належить Field Factor:** техніка, люди, сушарка, підрядники, бюджет, логістика господарства, відстань до бригади (властивість структури господарства, не поля).

```text
Direct inputs:   access inventory (де в'їзди, тверде покриття), operation log
                 {planned_date, actual_date, operation, delay_cause_code},
                 impassability events
Proxies:         drainage declaration + geometry — ЛИШЕ як activation context
States v1:       OPERABILITY_NOT_ESTABLISHED (default)
                 ACCESS_CONSTRAINT_DECLARED
                 WET_ENTRY_DELAY_RECORDED_{n}_SEASONS
                 NO_DELAY_RECORDED_WITH_COVERAGE   (потребує coverage-семантики!)
Min evidence:    ≥1 повний сезон операційних логів з причинами
UNKNOWN:         лишається NOT_ESTABLISHED; ніколи не SAFE
Refresh:         закриття сезону
Golden Cases:    (1) cf17: декларований поганий дренаж + 2 записані весняні затримки
                     → WET_ENTRY_DELAY_RECORDED_2_SEASONS
                 (2) ідеальна геометрія без логів → NOT_ESTABLISHED
                 (3) зміна кількості тракторів → стан НЕ змінюється (виключений вхід)
```

## C.7 MEM_A (§6.7)

Sequence facts (книга має всі: H, effective crops, top share, family shares, repeats, min return intervals — багатше за RT) ≠ rotation health. Факт «немає consecutive repeat + >2 культур» дав 21/21 DIVERSE → нульова дискримінація, підтверджено. Family-вісь показує Poaceae 50–62.5% — заголовок «різноманітно» вводить в оману навіть як факт. Repair: family-facet у стані; return intervals по host-групах (соняшник min interval 4 — добре; але це факт, не оцінка); Rotation Engine інтерпретує. `DIVERSE_SEQUENCE_OBSERVED` не має автоматично ставати позитивом ніде downstream — закріпити в consumer-binding registry.

## C.8 MEM_B (§6.8)

Шість чесних рівнів: observed (записано) / recurrent observed (share≥40%, star≥3 — provisional пороги) / host-sequence proxy (з MEM_A — НЕ вводити в MEM_B, лише як syndrome у матриці) / weather-driven risk (не тут — це Layer 2) / not observed with coverage (потребує протоколу «оглянуто-не виявлено»; сьогодні неможливий: 2 слоти/категорію/сезон + 23 нульові зірки без семантики) / unknown. Модельований тиск ≠ спостережена хвороба — у книзі дотримано.

## C.9 MEM_C (§6.9)

Три різні конструкції, які не можна плутати:

1. **Selection pressure** (є): повтор HRAC-групи ≥3 сезонів. Ланцюг product→AI→MoA у runtime мертвий (0 емісій, реконструкція 217 сходиться) — ремонт: Foundation join + census-smoke, який СЬОГОДНІ червоний (`MEM_C ≥ 1 on fixture`) і зеленіє лише після мосту.
2. **Carryover** (немає): потребує product→AI→**label plant-back** + rate + date + середовищні модифікатори. Універсальний `DT50×2` заборонений — і правильно, бо напрям середовищного ефекту різний за класами: сульфонілсечовини персистять довше на **високому** pH, імідазолінони — на **низькому**; тобто одна поправка на всі речовини фізично неможлива. Робити class/substance-specific lookup (REFERENCE-клас, label як мінімальний authority). Null-date: запис без дати не входить у сезонні лічильники, окремий census `NULL_DATE_ROWS`.
3. **Resistance suspicion** (немає): потребує efficacy-спостережень (повторна обробка + вціліла популяція), не виводиться з лічильника MoA. Перетин MEM_C×MEM_B (повтор групи + рекурентний бур'ян) — це **named syndrome у Layer 2** (див. §H, `WEED_RECURRENCE_WITH_MOA_MONOTONY` → decision_role=INVESTIGATE), а не перенос MoA-історії в MEM_B. Owner-boundary зберігається; доказів, що вона агрономічно шкодить, немає — навпаки, синдромний шлях дає біологічний наслідок без забруднення онтології.

## C.10 MEM_D (§6.10) — повний статистичний аудит

Формула, знаменник (медіана того ж crop×year×farm), медіана замість середнього (робастність до one-off), reference set, equal-year weighting — усе відтворено і дескриптивно PROVEN. Провенанс порогів 0.727/1.070 — регресія проти 20-бальної шкали Власника на 147 полях: найсильніший емпіричний авторитет у системі, але **локальний і версійований**, перенесений на інший reference set (21 поле) — законно лише як anchored thresholds з явним походженням.

**Ключовий тест роздільності (`RECOMPUTED`, bootstrap 1000×, 90% CI):**

```text
Поле    general   90% CI            Поле    general   90% CI
cf15    0.871     [0.776, 1.085]    cf09    1.109     [0.949, 1.131]
cf19    0.891     [0.869, 1.028]    cf03    1.062     [0.709, 1.100]
cf11    0.914     [0.821, 1.114]    cf21    1.056     [0.889, 1.084]
... всі 21 CI накривають 1.0; крайні пари перекриваються.
```

**Порівняння схем (вимога ТЗ), розподіл старий-проти-запропонованого на ГОСПОДАРСТВО-ПІЛОТ:**

| Схема | Розподіл на ГОСПОДАРСТВО-ПІЛОТ | Оцінка |
|---|---|---|
| Anchored 0.727/1.070 (поточна) | 0 LOW / 20 TYPICAL / 1 HIGH | Чесна за фактом: середина нероздільна. Слабкість — не в порогах, а в n=8. |
| Percentile tiers (терцилі) | 7 / 7 / 7 механічно | Вироблення рангу з шуму: сусідні поля з ΔCI≫Δmedian отримають різні ярлики. **Відхилити** для стану. |
| Forced quartiles | 6 / 8 / 2 / 5 (нерівно через ties: шість полів = рівно 1.000) | Те саме + артефакти ties. **Відхилити.** |
| Confidence/indistinguishable bands (`NEW PROPOSAL`) | 21 `WITHIN_REFERENCE_BAND`; 0 сепарабельних; UI показує point+interval | Рекомендована v1: стан лишається anchored, дисплей — інтервальний; поле виходить із band лише коли CI не накриває 1.0. |
| Continuous без стану | 21 чисел 0.871–1.109 | Допустимо як measurement-only режим Screen 03; стан тоді не емітується. |
| Hierarchical / crop-specific | 4/96 пар вирішено (все — озима пшениця) | Правильний шлях зростання; сьогодні майже весь UNKNOWN — чесно. |

CV_RAW проти CV_INDEX розведені правильно (абсолютна мінливість проти мінливості позиції); n=2 → `EXPLORATORY_N2` у книзі — залишити; floor/ceiling — дескриптивні екстремуми з обов'язковим year-trace. Field rating divergence: r=0.512/ρ=0.321 підтверджує — Rating і index не взаємозамінні, окремі носії (поле-пілот №3: Rating 1.3 при index 1.062 — реальний кейс розбіжності). Crop affinity, dry-year delta — UNKNOWN чесно. Maturity: додати tier `n≥5 STABLE / n<5 PROVISIONAL` (`NEW PROPOSAL`).

## C.11 Weather stratifier (§6.11)

Ні rainfall-терцилі, ні `P−ET0+HTC agreement` не вважаю доведеними — порівняння кандидатів (усе `INFERENCE/NEW PROPOSAL`, бо погодних рядів у пакеті немає):

| Кандидат | Фізичний зміст | Незалежність від урожаю | Років/клас на 8р. | Придатність по культурах | Ризик циркулярності | Оцінка |
|---|---|---|---|---|---|---|
| Rainfall totals (сезон) | лише пропозиція вологи | так | ~2–3 | погана (ігнорує попит) | низький | Уже емпірично провалився (не впорядкував урожаї) — відхилити як primary |
| P−ET0 (сезон) | водний баланс пропозиція−попит | так | ~2–3 | краща, але вікно-сліпа | низький | Кандидат-основа |
| SPEI/SPI | стандартизований баланс | так | — | добра | низький | Потребує ≥30 р. для фітування розподілу — 8 локальних років недостатньо; лише з зовнішнім довгим рядом |
| HTC (Селянінов) | регіонально рідний для України, T>10°C | так | ~2–3 | добра для ярих вікон | низький | Кандидат-верифікатор |
| Crop-window deficit | причинно найправильніший | так, якщо вікна **календарно-кліматологічні** | ~2–3 | найкраща | **високий, якщо вікна беруться з фенології кандидата** — вікна фіксувати кліматологічно per crop, не per candidate | Цільова v2 |
| Phase-specific balance | те саме глибше | — | — | — | той самий | v2+ |
| Комбінації (agreement) | консенсус-класи | так | менше (класи «згоди») | — | низький | Правило agreement звужує n — на 8 роках може лишити 1 рік/клас → delta знов UNRESOLVED |

Головні структурні вимоги: (а) класифікація тільки з погодних величин — жодного класу, що бачив урожай (циркулярність); (б) прив'язка до Weather Zone: один клас на господарство-рік легітимний, лише якщо господарство в одній зоні — інакше per-zone; (в) серія: 8 років дає 2–3 роки/клас → мінімум 2 obs/клас ледь досяжний → **до придбання зовнішнього довгого ряду (~30 р.) по зоні `DRY_YEAR_DELTA` лишається UNRESOLVED** — і це вердикт, не тимчасова незручність. Рішення про придбання ряду — власницьке (D6).

## C.12 MEM_E (§6.12)

Драбина доказів для `MANAGEMENT_RESPONSE` (від сильного до слабкого): controlled contrast (strip trial на тому ж полі, один змінений фактор) → repeated comparable contexts (та сама культура, той самий погодний клас, одна зміна, ≥3 повтори) → quasi-experimental (diff-in-diff між полями одного погодного класу — потребує більше полів і дисципліни) → нічого → `UNRESOLVED_CONFOUNDED`. На ГОСПОДАРСТВО-ПІЛОТ культура, доза, строк, обробіток і погода змінювались разом → правильний стан саме `UNRESOLVED_CONFOUNDED`, не response. Мінімум для v1-стану: ≥2 сезони strip-даних або ≥3 порівнянні повтори; ефект звітується інтервалом на компонентному наслідку (сходи, вилягання, фактичні strip-урожаї як історичний факт) — без прогнозу.

---

# C.13 Математичний аудит (§7, наскрізний)

- **Одиниці:** AWC мм = (v/v)×300 мм ✓; porosity безрозмірна ✓; індекси безрозмірні ✓.
- **Формули:** S&R звірені почленно ✓; MEM_D звірена й відтворена ✓; Shannon H (cf01: 4 рівні частки → H=1.386=ln4 ✓, effective=4 ✓) `RECOMPUTED`.
- **Thresholds/authority:** зведено в таблиці D; головні дірки — плаский BD-поріг проти заявленого texture-specific; терцилі AWC як MODELLED_REFERENCE_SET з 21 точки.
- **Monotonicity:** θ33-корекція монотонна в домені ✓; band-функція монотонна за AWC ✓.
- **Sensitivity:** зроблено правильно як два сценарії, але сценарій підключено до стану всупереч реєстру (головний §7-дефект); 10/21 band-фліпів.
- **Sample size / missingness:** n=8 general (bootstrap: середина нероздільна); crop-specific 4/96; CV n=2 «EXPLORATORY» ✓; 23 zero-star без семантики; null-date у MEM_C не полічені окремо.
- **Reference-set instability:** двічі — (1) терцильні межі AWC зсуваються від зміни OM-політики: поле міняє ярлик, бо змінились сусіди; (2) пороги 0.727/1.070 із 147-польного сету перенесені на 21-польний. Обидва мають бути видимі в провенансі стану.
- **Forced ranking:** відсутній ✓ і не вводити (квартильна спокуса відхилена доказово).
- **Hidden normalization/score:** не знайдено; Dashboard — лічильники, не бали (формули перевірені) ✓; coverage не використовується як ранг ✓.
- **Double counting / shared lineage:** оголошена одна родина (texture+CEC). Кандидати на контрольований lineage-review (НЕ авторизую тут, лише називаю): {texture, OM, BD} — один субстрат живить CORE_A, CORE_B і CORE_C_OM; pH↔P-availability; base saturation↔K/Mg supply; MEM_A↔MEM_B recurrence; MEM_C↔майбутній carryover-consumer. Семантика `SOLE = не оголошено`, а не `незалежність доведена` — критично для Layer 2 (§H).
- **Uncertainty propagation:** НЕ пропагується у band (стан з точкових оцінок при інтервалі ширшому за міжкласові відстані) — головний чесний ремонт CORE_B і дисплейний ремонт MEM_D.
- **MODELLED ≠ MEASURED:** збережено в ярликах ✓; порушено «в дусі» терцильною подачею — ремонт вище.

---

# C.14 Runtime та lifecycle (§9)

**Є** (`RUNTIME-PER-AGROPL_2`): детермінований engine, signal contract (identity, thresholds, states, lineage, confidence, method version), один шлях збирання UI/engine, smoke, часткове causal-consumer доведення (N3 slice).

**Немає:** canonical input service (статичні файли + кеш сесії), persisted CANDIDATE/CURRENT/SNAPSHOT, override/reset, dependency hashes, per-signal census, MEM_C-міст, CORE_E.

**Dependency hash (`NEW PROPOSAL`):**

```text
input_snapshot_hash = H(
  farm_history_rev,          # версія Field History
  soil_source_rev,           # версія значень + assignment_rev ОКРЕМО
  foundation_join_rev,       # product/component/MoA/harmful-object joins
  parameter_registry_rev,    # усі активні пороги/таблиці
  engine_semver,
  reference_set_id           # склад полів/років фарм-еталона
)
```

**Тригери recalculation → CANDIDATE:** будь-яка авторизована зміна в load-bearing класах: рядок урожаю (add/edit/delete), новий ґрунтовий аналіз або зміна assignment, зміна паспорта (схил/дренаж/текстура), foundation-join update, зміна версії параметра, зміна reference set (поле додано/вилучено — бо межі терцилів і фарм-медіани залежать від складу!). Зміна погоди НЕ тригерить Field Factor (погода — Layer 2).

**Split/merge lineage:** дитина успадковує MEMORY з провенансом `SPLIT_ANCESTOR(parent_id, share)`; CORE перераховується по геометрії дитини; MEM_D несе прапор `REFERENCE_CONTINUITY_BREAK`, якщо історія предка не 1:1 мапиться; area — з геометрії, документна площа після пере-join (§A.4).

**Golden Cases (мінімальний набір):**

```text
G1  зміна авторизованого рядка врожаю → новий CANDIDATE ≠ CURRENT; CONFIRM → CURRENT; SNAPSHOT збережено
G2  RESET після manual override → системний результат відновлено
G3  census: кожен із 15 keys ≥1 на ГОСПОДАРСТВО-ПІЛОТ fixture; MEM_C ≥1 (сьогодні ЧЕРВОНИЙ — драйвер ремонту)
G4  негативний контроль: поле без soil-аналізу → CORE_C_* = UNRESOLVED, не «типово»
G5  no-score guard: жодного числового агрегату по вимірах у payload (структурна перевірка)
G6  shared-lineage guard: N3-consumer не сумує texture і CEC-носій
G7  parameter bump (BD-таблиця) → no-flip на ГОСПОДАРСТВО-ПІЛОТ, flip на synthetic BD=1.60
G8  reference-set change (прибрати одне поле) → терцильні/медіанні стани перераховані, старий SNAPSHOT відтворюваний
G9  area re-join → |doc−geometry| у допуску або явний structural exception
G10 slope-парсер: три паспортні формати дають правильний upper
```

**Anti-empty:** G3 + позитив/негатив контролі на кожен threshold (по одному synthetic-полю обабіч межі) + `NULL_DATE`, `ZERO_STAR`, `ASSIGNMENT_UNCONFIRMED` лічильники в census. Доведення «всі keys реально емітуються» = G3, виконаний у CI на замороженому fixture, а не інференція з суми 217.

---

# D. PARAMETER / METHOD DECISIONS

| Parameter | Current value | Current authority | Problem | Proposed action | Source needed | Acceptance test | Status |
|---|---|---|---|---|---|---|---|
| BD ideal/restriction | плаский 1.4 / 1.75 | «Jones 1983 / USDA» (заявлено, не реалізовано) | реєстр ≠ формула; для clay loam межа ~1.55–1.65 | текстуро-залежна таблиця в Parameter Registry | Jones 1983 + NRCS table, pinned | G7 no-flip/flip | REPAIR |
| Particle density | 2.65 | mineral assumption | хибна при OM>8–10% | умовна: мінеральна 2.65; при підтвердженій органіці — mixture або відмова від porosity | RP-4 результат | porosity≤1 і θS≤porosity guard | HOLD→D1 |
| S&R OM cap | 8% «sensitivity» | audit assumption | де-факто канон (band на sens) всупереч FF-M04B | перекваліфікувати в **applicability gate** домену S&R; одна задекларована канонічна колонка | S&R 2006 domain statement | band читає лише canonical column | OWNER D5′ |
| AWC терцилі Q33/Q67 | 48.498 / 50.921 мм | MODELLED_REFERENCE_SET (21 точка) | Δ2.4 мм ≪ ±10–20 мм невизначеності; 10/21 фліпів | замінити на interval-aware подання; на ГОСПОДАРСТВО-ПІЛОТ — no-differentiation стан | — | golden «інтервал накриває межі → без ярлика» | RECALC |
| pH класи | 5.5/6.5/7.3/8.0 | текстовий ярлик | немає registry entry; crop-context відсутній | registry entry, descriptive-only | загальна аграрна шкала, pinned | стани лише descriptive | REPAIR |
| P пороги | Bray 10/20 | working | метод під питанням (Bray чи Чиріков/Мачигін?) | RP-1 верифікація методу; registry per-method | лаб-протоколи | назва стану містить фактичний метод | HOLD→RP-1 |
| K пороги | NH₄Ac 100/200 | working | CEC/texture/crop context відсутній | registry, element-specific states | метод-довідник | cf07 K=62 → K_LOW_BY_METHOD | REPAIR |
| Mg/S у stані | відсутні | — | сліпа зона compound (cf06 Mg50 S10.9; cf07 Mg42 S4) | елементні стани MG_/S_ | робочі межі за методом | cf07 емітує MG_LOW+S_LOW | REPAIR |
| Ca/Mg/Na маркери | 85 / 8 / 5 % | expert labels | немає evidence package | registry + descriptive-marker-only | pinned довідник | без causal wording (grep-guard) | REPAIR |
| Slope межа | >3% declared | working | грубо без DEM; парсер крихкий | лишити як «possible exposure»; DEM ladder | Copernicus GLO-30 | G10 формати; RELIEF_CALM лише з DEM | REPAIR |
| Bio пороги | star≥3 & share≥40% | product heuristic | без authority; знаменник покриття | registry provisional + coverage semantics | протокол скаутингу | zero-star ≠ absence у census | PROVISIONAL |
| HRAC repeat | ≥3 сезони | product heuristic | міст мертвий | Foundation join; поріг provisional | HRAC Global (мапінг звірений ✓) | G3 MEM_C≥1 | REPAIR |
| MEM_D пороги | 0.727 / 1.070 | 147-полів регресія, versioned | перенос reference set; середина нероздільна | зберегти anchored + CI-дисплей + maturity tier n≥5 | — | UI показує інтервали; квартилі заборонені | KEEP+AUGMENT |
| MEM_D min n (general) | 2 | current code | n=2 надто слабко для «зрілої» пам'яті | tier: n<5 PROVISIONAL | — | прапор у payload | AUGMENT |
| Weather stratifier | немає | — | попередній rainfall-tercile провалився | придбати довгий зональний ряд; кандидат P−ET0 + HTC-верифікатор; вікна кліматологічні per crop | ~30-річний ряд по зоні | класи без урожайних входів; ≥2 obs/клас | OWNER D6 |
| DT50 carryover | не впроваджувати ×2 | — | напрям pH-ефекту різний за класами | class/substance lookup, label plant-back як мінімум | labels + довідники | немає універсальної константи в registry | FORBID UNIVERSAL |
| Area document | ранговий join (інференція) | — | дельти до ±92 га | пере-join за field_id/code | первинний boundary export | G9 | REPAIR |
| Field Rating scale | 1–10 у джерелі, /20 у коді | конфлікт | заборонений тихий ×2 | Owner вибір A/B/C (за AGROPL_2 D2) | автор шкали | дисплей відповідає рішенню | OWNER D2 |

---

# E. BORROW / REPAIR / REJECT — по механізмах

**BORROW (безпечно у final v1):** MEM_D дескриптивна математика + parity-книга; UNKNOWN-дисципліна і MEM_E-відмова; CORE_C_SOIL_ANALYSIS guard; воркбучні перейменування трьох false-strong станів; rotation-статистика як факти (H, effective, family, intervals); HRAC legacy-мапінг (звірений) як REFERENCE для моста; двоколонковий sensitivity-патерн (за умови однієї задекларованої канонічної колонки); Source/Method/Data-Gap реєстри як жанр; drainage-пріоритет як консервативне правило.

**REPAIR (перед load-bearing):** CORE_B подача (interval-aware, no-differentiation на ГОСПОДАРСТВО-ПІЛОТ, сценарна чесність); CORE_A пороги (текстуро-залежні) і семантика (surface screen, не root access); нутрієнти — елементні стани з Mg/S; MEM_A family-facet; MEM_B знаменник/ідентичність; MEM_C міст + census; slope-парсер; area re-join; rating scale; Dashboard→CI-census; lineage-review п'яти родин-кандидатів.

**REJECT (для v1):** фарм-відносні AWC-терцилі як стан; raw-OM PTF-виходи в будь-якій ролі, крім sensitivity-евіденсу; percentile/quartile tiers для MEM_D; `RELIEF_CALM` без DEM; `ADEQUATE`; `DIVERSE→SUPPORTS`; універсальний DT50×2; тихий ×2 для Rating; документна площа до пере-join; будь-який новий класифікатор років усередині Screen 03.

---

# F. TOP 10 OWNER DECISIONS (лише ті, що не закриваються доказами без вас)

1. **D1 — Soil authority:** авторизувати RP-1…RP-5 (включно з польовим зондом на cf02/cf06/cf17 і двометодним OM). Це витрати й доступ до первинки — рішення власника.
2. **D2 — Rating scale:** 1–10 / відновити 20-бальну / задокументована конверсія. Без тихого ×2.
3. **D3 — Field Factor Method Owner:** назвати роль, що затверджує параметри/версії (не farm Data Owner і не Foundation).
4. **D4 — Interim use policy:** підтвердити PROVEN→load-bearing; PARTIAL→display+named limitation; WRONG→raw facts; NOT_IMPLEMENTED→UNKNOWN/task.
5. **D5′ — Статус OM-cap:** applicability gate домену S&R (моя рекомендація) чи повний HOLD CORE_B до RP-4. Це семантичне рішення канону.
6. **D6 — Придбання зонального кліматичного ряду (~30 р.)** і прив'язка Weather Zone — без нього DRY_YEAR_DELTA лишається UNRESOLVED назавжди.
7. **D7 — CORE_E evidence contract:** підтвердити межу «властиве полю» (мій §C.6) і запуск операційного логування з наступного сезону.
8. **D8 — MEM_B coverage-протокол:** чи запроваджуємо запис «оглянуто — не виявлено» у скаутинг (без нього «absence» недоказова назавжди).
9. **D9 — Ухвалення Layer 2 (Contextual Force Matrix)** як окремого шару з registry-дисципліною; v1-пілот на gates/CRITICAL_UNKNOWN (див. §H) — це зміна карти системи, тільки ваша.
10. **D10 — Авторизація lineage-review** п'яти родин-кандидатів (субстрат{texture,OM,BD}; pH↔P; base sat↔K/Mg; MEM_A↔MEM_B; MEM_C↔carryover-consumer) — розширення shared lineage міняє права всіх consumers.

---

# G. BOUNDED IMPLEMENTATION SEQUENCE

```text
КРОК 0  Рішення D1–D5′ (D2, D4, D5′ — миттєві; D1 — запуск RP)
КРОК 1  FINAL REGISTRY: 15 keys + CORE_E contract; перейменовані стани
        (nutrient елементні, MEM_A family-facet, CORE_B no-differentiation/interval);
        Parameter Registry v1, засіяний таблицею D (кожен активний поріг = entry)
КРОК 2  ГОСПОДАРСТВО-ПІЛОТ RECALCULATION: книга v0.2 з (а) canonical scenario column,
        (б) інтервалами AWC, (в) елементними нутрієнт-станами, (г) пере-join площ,
        (д) CEC донесено; парність книга↔engine
КРОК 3  RUNTIME PATCH: R1 input service (effective truth + snapshot + dependency hash);
        R3 три false-strong; MEM_C міст; census-smoke G3 (червоний→зелений)
КРОК 4  LIFECYCLE R6: CANDIDATE→CONFIRM→CURRENT, SNAPSHOT, OVERRIDE/RESET
КРОК 5  GOLDEN CASES G1–G10 на замороженому ГОСПОДАРСТВО-ПІЛОТ fixture
КРОК 6  SCREEN 03 HANDOFF: display policy за D4; soil-стани з конфлікт-прапором
        до закриття RP; паралельно — Layer 2 пілот §H.11 (він споживає стани,
        тому не блокується кроками 2–4)
```


---

# H. КОНТЕКСТНА МАТРИЦЯ СИЛ І «РЕОСТАТ» (§8 ТЗ + окремий розбір ідеї Власника)

## H.0 Вердикт по ідеї

Ідея архітектурно правильна, і це не комплімент, а перевірюваний висновок: **три найважчі емпіричні знахідки цього аудиту — це саме ті дефекти, які матрична конструкція усуває за побудовою.**

1. Фарм-відносні AWC-терцилі провалились, бо контекстне рішення («відносно кого і для чого це багато чи мало») було зашите в персистентний стан. У матричній архітектурі Field Factor зберігає механізмо-готову величину (AWC ± інтервал + провенанс), а «багато це чи мало» вирішує реостат per decision — і терцильний дефект зникає структурно.
2. Bootstrap MEM_D показав: на n=8 чесний результат порівняння полів — це tie/interval, а не ранг. Ваша теза про частковий порядок замість переможця — не філософська обережність, вона **емпірично примусова** на реальних даних ГОСПОДАРСТВО-ПІЛОТ.
3. Три false-strong стани (nutrient/relief/rotation) — це рівно випадок «direction+force заявлені без осей applicability/activation». Схема клітинки з розділеними осями робить цей клас помилки неможливим для запису.

Отже: **не Field Factor працює як матриця — матриця є відсутнім середнім шаром (Layer 2, Context Router) між персистентним Field Factor і арбітражем рішень.** Реостат не живе всередині збереженого профілю — тут нотатка права, і канон (Field Factor read-only, погода окремо) це підтверджує. Але ухвалення матриці має **зворотний ефект на реєстр Field Factor**: стани мають стати «кормом для механізмів» — абсолютні величини + невизначеність + провенанс, без попередньо запечених контекстних смуг. Це і є відповідь «чи використовувати підхід у Філд Факторі в принципі»: так, і він не ускладнює, а **очищує** персистентний шар.

## H.1–H.12 Відповіді на дванадцять питань ТЗ

**1. Чи може матриця бути mathematically defensible без universal aggregate score?** Так, і це не екзотика. Формальний об'єкт: для контексту рішення — множина influence records; арбітраж = лексикографічний каскад фільтрів (gates → critical unknown → некомпенсовані обмеження) + частковий порядок Парето по механізмах серед вцілілих. Лексикографічні й Парето-структури — класика теорії рішень із відомими властивостями; вони саме тим і сильні, що не вимагають спільної шкали. Небезпека не в математиці, а у двох витоках: компенсаційному (сильне гаситься сумою слабких) і ре-нормалізаційному (частковий порядок тихо добивається до повного). Обидва закриваються правилами H.7/H.8.

**2. Клітинка матриці = influence record**, не число. Схема нотатки правильна; мої доповнення (`NEW PROPOSAL`) жирним:

```text
InfluenceRecord v1
  id
  mechanism_id                → Mechanism Registry (named, versioned)
  signal_refs[]               → { signal_key, state_code, **state_version, input_snapshot_hash** }
  lineage_refs[]              → спожиті shared-lineage instances
  context                     → { decision_class, crop, candidate_ref?, window_ref, weather_scenario_ref }
  applicability               → APPLIES | NOT_APPLICABLE | UNKNOWN_APPLICABILITY
  activation                  → ACTIVE | INACTIVE | **UNKNOWN_ACTIVATION** (+ refs активуючих фактів)
  direction                   → PRO | CONTRA | NEUTRAL_INFO
  force_band                  → WEAK | MODERATE | STRONG | BLOCK   (**mapping_table_ref@version**)
  evidence_confidence         → band + basis {MEASURED|DECLARED|DERIVED|MODELLED|PROXY}
  **uncertainty_shape**       → SYMMETRIC | WORSE_CASE_HEAVY | BETTER_CASE_HEAVY
  decision_role               → GATE | CONSTRAINT | TENSION | ADVANTAGE | INFO | CRITICAL_UNKNOWN
  compensability              → NONE | BY_ACTION(list) | BY_TRAIT(list)
  window                      → фаза/календар чинності
  management_levers[]         → агрономічні дії, що змінюють силу (**без комерційних полів — firewall**)
  reason                      → людське речення + evidence refs
  **created_from**            → snapshot id Field Factor CURRENT, з якого запис породжено
```

Чому доповнення обов'язкові: без `state_version/hash` запис переживає зміну стану і бреше; без `UNKNOWN_ACTIVATION` «застосовний, але активатор невідомий» тихо стає нулем сили (а це різні речі — див. H-приклад Zn); без `mapping_table_ref@version` матриця стане найбільшим у системі складом неавторизованих констант — **це головний ризик усієї ідеї**: кількість параметрів ~ механізми × decision classes, і без registry-дисципліни ви відтворите проблему thresholds у квадраті; `uncertainty_shape` потрібен, бо невідомий водний буфер для пізньої кукурудзи — асиметричний ризик (гірший хвіст важчий), і симетричне «±» це ховає.

**3. Осі, що зберігаються окремо** — список нотатки підтверджую повністю, з трьома жорсткими правилами роздільності: (а) **force ⊥ confidence, ніколи не множити** — добуток це і є прихований expected-value-score, «сильний наслідок × слабкий доказ = 0.54» заборонений за побудовою; показуються обидва; (б) **direction ⊥ role** — PRO не може бути gate; перевага ніколи не блокує; (в) **applicability ⊥ activation** — «незастосовно» (механізм не про це поле/культуру) і «застосовно, але активатор невідомий» мають різну UNKNOWN-поведінку: перше — тиша, друге — CRITICAL_UNKNOWN або INFO+task залежно від decision class.

**4. Де допустимі числа/криві:** всередині одного механізму — монотонні response-криві з registry-авторитетом (глибина перевищення порога ущільнення → інтенсивність root restriction; дефіцит вологи в критичному вікні → water tension); виміряні дельти; лічильники сезонів. Числа описують одну причинну вісь — легально.

**5. Де достатньо ordinal bands:** скрізь між механізмами; в UI; у v1 — усе крос-механізмове. Смуга WEAK/MODERATE/STRONG/BLOCK не створює ілюзії, що 71≠73 має біологічний сенс — згоден з нотаткою дослівно.

**6. Коли два сигнали можна об'єднати як syndrome:** тільки іменований, версійований, з (а) механістичним обґрунтуванням єдиної причини або задокументованої взаємодії, (б) повним списком required inputs, (в) shared-lineage декларацією, (г) — моє доповнення — **falsifier**: явна умова, яка синдром деактивує (для CARBONATE_ZN_LOCK: виміряний Zn вище методної межі → синдром гасне). Синдром без фальсифікатора — це вічний прапор.

**7. Коли складати не можна взагалі:** різні причинні родини (Fusarium-ризик і ерозійний ризик не мають спільної одиниці); різна компенсовність; різні вікна; і — дзеркально — **той самий lineage instance**: тоді це не «два аргументи», а один голос у двох носіях (texture+CEC вже оголошені; після D10 — субстратна родина цілком). Матриця повинна відхиляти арифметику і в різнорідному, і в спорідненому випадку — з різних причин.

**8. Як уникнути прихованого score при порівнянні кандидатів:** порівняння відбувається **по-механізмово** → частковий порядок; ties показуються як результат, не як дефект; будь-який tie-break — named+versioned+per-decision-class (правило «один STRONG > будь-які MODERATE» — саме такий об'єкт, не закон природи: згоден з нотаткою, три незалежні помірні механізми інколи справді системна проблема, а інколи — три відображення однієї причини, і відрізняє їх lineage, а не арифметика); компоненти будь-якого порівняння видимі; заборона транспорту чисел між контекстами.

**9–10. Bounded context-specific comparator після hard gates:** так, можливий і, ймовірно, корисний — **у v2, не у v1**. Він вимірює вузьке: «наскільки цей уже допустимий кандидат відповідає активним вимогам цього поля в цьому сценарії». Калібрується на компонентних перевірюваних наслідках (сходи, вилягання, повторний тиск, carryover event, стабільність відносної позиції, виконання операційного вікна — список нотатки правильний і не порушує NO YIELD PREDICTION). Невизначеність — інтервалом; при нероздільності — tie/interval, не 82 проти 81. Чому він не стає universal Field Score: (а) прив'язаний до одного decision context і не транспортується; (б) кандидато-відносний, не польовий; (в) компоненти видимі; (г) gates і CRITICAL_UNKNOWN стоять до нього і не компенсуються ним; (д) він ніколи не персиститься у Field Factor. Тут я жорсткіший за нотатку: **у v1 числового comparator не давати взагалі, навіть як інтерфейс** — перший-ліпший скріншот «68 балів» стане в голові дистрибутора «оцінкою поля», і соціальний механізм зламає те, що математика чесно розділила. Частковий порядок + названі конфлікти достатні для v1.

**11. Мінімальний прозорий influence calculus v1** — див. H.5: тип запису + Mechanism Registry на 3–5 механізмів + лексикографічний арбітраж + частковий порядок + trace. І одна корекція масштабу, яку дає аудит: майже всі «смачні» механізми (вода, хімія) сидять на HOLD через ґрунтовий конфлікт. Тому **правильний пілот v1 — на gates і CRITICAL_UNKNOWN-маршрутизації**, яка споживає стани, що вижили в аудиті вже сьогодні: `CORE_C_SOIL_ANALYSIS`-конфлікт → HOLD нутрієнт-порівнянь; мертвий MEM_C-міст → HOLD MoA-ротаційних порад; `DRAINAGE_LIMITATION_DECLARED` (cf17) → операційно-віконна TENSION; MEM_B-рекурентність → TENSION з low confidence. Це доводить каркас без жодного спірного числа — і реально змінює Screen 03.

**12. Що відкласти до локальної калібрації:** навчені response-криві; будь-яке крос-механізмове зважування; числовий comparator; локальне тюнінгування force-мапінгів; автоматичне відкриття синдромів (v1 — тільки рукою названі). Порядок дозрівання нотатки (правила → sensitivity/калібрація порогів → навчання кривих з human approval) підтверджую.

## H.5 Порядок арбітражу (формально)

```text
L0  HARD GATES        юридичні/безпекові/агрономічні BLOCK; некомпенсовні
L1  CRITICAL_UNKNOWN  перелік «без чого порівняння нелегітимне» — властивість
                      decision class, не сигналу; результат: HOLD або звуження
L2  STRONG некомпенсовні CONSTRAINT
L3  MODERATE/WEAK tensions & advantages → по-механізмовий частковий порядок
L4  (v2) bounded comparator / tie-break — named, versioned, per decision class
TRACE  кожен рівень пише, кого і чому відсіяв — це і є glass box
```

## H.6 Три приклади на реальних полях ГОСПОДАРСТВО-ПІЛОТ

**Вода (cf04, поле-пілот №4).** Field Factor: AWC raw 72.5 мм (найвище в господарстві) / capped 48.2 мм (нижня частина), OM 22.8 спірне, конфлікт джерел відкритий. Рішення: пізній ФАО кукурудзи, сухий сценарій, цвітіння в липневому вікні. Records: `WATER_BUFFER_TENSION` → applicability APPLIES (кукурудза, критичне вікно), activation ACTIVE (сухий сценарій), direction CONTRA, force STRONG (пізнє цвітіння + низький capped-буфер), evidence_confidence **LOW** (MODELLED + SOIL_SOURCE_CONFLICT_OPEN), uncertainty_shape WORSE_CASE_HEAVY, role TENSION + паралельний `CRITICAL_UNKNOWN(soil authority)` для цього decision class; compensability BY_TRAIT(ранній ФАО) / BY_ACTION(підтверджений полив → force ↓ до MODERATE). Та сама клітинка для раннього соняшнику: force MODERATE; після фізіологічної стиглості пшениці: INACTIVE. Система показує «наслідок потенційно сильний, доказ слабкий» двома полями — не 0.54.

**Хімія (Zn-lock, cf06/cf07).** pH 6.2/6.0 — карбонатна активація Zn-lock НЕ виконана (на цьому господарстві механізм здебільшого INACTIVE — і матриця має чесно це показати, а не шукати драму). Але P Bray 109/120 — високий P-фон, а Zn не виміряний. Для рішення «стартове добриво під кукурудзу»: applicability APPLIES, activation **UNKNOWN_ACTIVATION** (немає Zn-виміру; pH-гілка неактивна, P-гілка активна) → role INFO + measurement task у звичайному класі рішень, або CRITICAL_UNKNOWN, якщо клас рішення оголошує Zn обов'язковим. Не STRONG і не SAFE — рівно те, чого вимагала нотатка, тепер з адресою поля.

**Конфлікт механізмів (cf02, поле-пілот №2).** Реальне поле, де зійшлося обидва: MEM_B_DISEASE `RECURRENT_RECORDED_HIGH` (єдине в господарстві) і `EROSION_EXPOSURE_POSSIBLE_FROM_DECLARED_SLOPE`. Рішення про заробку кукурудзяних решток: `RESIDUE_PATHOGEN_CARRYOVER` → PRO заробки (Fusarium/DON), MODERATE, confidence MEDIUM (записана рекурентність, ідентичність raw); `EROSION_EXPOSURE` → CONTRA заробки, MODERATE, confidence LOW (declared slope, без DEM). Це не «12 балів проти 9» — арбітраж виносить обидва як конфлікт із простором компромісних дій (strip-till, покривна culture, напрямок обробітку) і віддає людині. Частковий порядок як чесний результат.

## H.7 Acceptance tests матриці

```text
GC-M1  той самий стан поля, два decision classes → різні force bands (доказ реостата)
GC-M2  UNKNOWN вхід → жодної дефолтної сили; CRITICAL_UNKNOWN блокує comparator,
       якщо клас рішення так оголошує
GC-M3  два records з одним lineage instance → в арбітражі один голос
GC-M4  жодна комбінація PRO не переважує BLOCK (некомпенсовність структурно)
GC-M5  bump версії mapping table → інша сила, видима в trace; старий snapshot
       відтворює стару силу
GC-M6  сконструйований A>B по воді, B>A по хворобах → вихід = конфліктна поверхня,
       не переможець
GC-M7  applicability=APPLIES, activation-факт відсутній → UNKNOWN_ACTIVATION,
       не тихий нуль
GC-M8  зміна Field Factor CURRENT → усі records з старим created_from інвалідовані
GC-M9  grep-guard: жодного комерційного поля (ціна, маржа, сток) в InfluenceRecord
GC-M10 жодне число не перетинає межу context (структурна перевірка payload)
```

## H.8 Anti-patterns (заборонений список)

Глобальна вага сигналу (`weight(CORE_B)=0.3` — неправильно за конструкцією, підтверджую); множення force×confidence; усереднення смуг; синдром як лічильник прапорців; comparator, що мандрує між контекстами; сили з CANDIDATE-станів, подані як CURRENT; клітинки поза Parameter/Mapping Registry; UNKNOWN→0; арифметика смуг (STRONG+WEAK=…); ре-нормалізація часткового порядку до повного «щоб красиво»; радар, донормований до повноти; комерційні поля в records; персистенція будь-якого contextual-числа у Field Factor.

## H.9 Термінологія

«Скоринг Field Factor» — неправильна назва і по суті, і політично. «**Контекстна калькуляція впливів**» (нотатка) — точна. У канон я б вніс пару: **Field Factor = польовий полюс (persistent, read-only)**; **Contextual Influence Calculus = реостат на стику Field Factor × Weather × Candidate × Decision (ephemeral, traced, ніколи не персиститься назад)**.

---

*Кінець аудиту. Всі RECOMPUTED-числа відтворювані з доданого XLSX; скрипти перерахунку — за запитом.*
