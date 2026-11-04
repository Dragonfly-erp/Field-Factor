# Кандидат книги знань · захист кукурудзи

Сесія А, 05.11.2026. **Кандидат**, не чинна книга: у програму не підключено, `пакети_даних/` не змінено.
Зразок будови — книга захисту ріпаку (`пакети_даних/захист_ріпаку/книга.json`, DEC-125, DEC-126, DEC-128): одна книга —
кілька контекстних таблиць-сімейств; для групи обʼєктів — головне авторитетне джерело, далі резерв за пріоритетом;
оцінки різних джерел не усереднюються (кожне джерело — окремий рядок); етикетка й реєстрація — лише довідка.

Файли: `оцінки.csv` — 2237 рядків; `прогалини.csv` — 25 основних обʼєктів Власника без застосовної оцінки.
CSV — UTF-8 без BOM, кома, усі поля в лапках.

## Сімейства

| Код | Сімейство | Головне джерело | Резерв (за пріоритетом) | Рядків |
|---|---|---|---|---|
| Г · PRE | гербіциди до сходів (дія через ґрунт) | LfL Bayern, Wirkungsspektren Herbizide im Mais, квітень 2026 | NDSU W253-26 (США) | 81 + 459 |
| Г · PRE/POST | ґрунтові з дією по ранніх сходах (VA / NA до BBCH 12–13) | LfL Bayern, те саме | — | 180 |
| Г · POST | гербіциди по сходах | LfL Bayern, те саме | NDSU W253-26 (США) | 657 + 493 |
| Ф | фунгіциди по вегетації (листкові хвороби) | CPN-2011-W, Corn Disease Working Group, 02/2026 (США) | досліди з кандидатів сесії Г (Anderson 2017 — фузаріоз качанів) | 169 + 3 |
| І | інсектициди — оцінка дії | досліди з кандидатів сесії Г (Ştef et al. 2020, Румунія — стебловий метелик) | — | 12 |
| І-довідка | інсектициди — **лише реєстрація** | NDSU E1143-26 (США): «●» зареєстровано | — | 114 |
| П | післядія для наступних культур | LfL Bayern, Nachbaurisiko, липень 2022 | — | 69 |
| протруйники | — | **не покрито** (див. нижче) | — | 0 |

Строк PRE / POST узято з оглядів LfL березня 2026 («Einsatztermin»: VA = PRE, NA = POST, «VA / NA bis 13» = PRE/POST).
Рядок PRE/POST — кандидат для обох таблиць (Г-ДО і Г-ПО), як у ріпаку для речовин із дією через ґрунт і по листу.
Для паків (комплектів) строк — з таблиці паків LfL (березень 2026).

## Шкали дослівно і відображення на 5 класів

| Джерело | Шкала (як у джерелі) | немає дії | слабка | середня | добра | висока |
|---|---|---|---|---|---|---|
| LfL Bayern | «1 = keine, 3 = geringe, 5 = mittlere, 7 = gute, 9 = sehr gute Wirkung»; «*) Minderwirkung gegen herbizidresistente Biotypen!» | 1 | 3 | 5 | 7 | 9 |
| NDSU W253-26 | «E = Excellent = 90 to 99% control · G = Good = 80 to 90% · F = Fair = 65 to 80% · P = Poor = 40 to 65% · N = None = No control · “-” = insufficient information»; «a Except where resistant populations have developed» | N | P | F | G | E |
| CPN-2011-W | «P = Poor; F = Fair; G = Good; VG = Very Good; E = Excellent; NL = Not labeled…; U = Labeled, but unknown efficacy…» | — | P | F | G, VG | E |
| досліди (% Abbott) | відсоток ефективності | <40 | 40–64 | 65–79 | 80–89 | ≥90 |
| LfL Nachbaurisiko | «n Schadensrisiko von Standortbedingungen abhängig · g Totalschaden hoch wahrscheinlich, kein Nachbau möglich» | не шкала дії: окремий шар ризику для наступної культури | | | | |

Правила: діапазон («G-E», «VG-E», «F-VG») — нижча межа (як у `матриця_ефективності.py`); «-», NL, U — клас не присвоєно
(рядок лишається як доказ відсутності оцінки); зірочка LfL і «a» NDSU — у примітці, клас не знижено.
CPN: VG і G обидва → «добра» (рішення сесії Г; у CPN п'ять ступенів дії, у книзі — чотири ненульові). **Розвилка для
Власника:** чи лишати VG у «добрій», чи підняти до «високої».

Досліди сесії Г (Ştef 2020) перераховано за смугами книги; де клас змінився, у примітці стоїть клас сесії Г.

## Джерела

1. LfL Bayern, IPS. Wirkungsspektren Herbizide im Mais — Unkräuter und Ungräser, Stand April 2026, с. 1–4.
   https://www.lfl.bayern.de/mam/cms07/ips/dateien/5_unkraut_wirkungseinstufung_mono_dikot.pdf
   (30 препаратів і паків × 21 бурʼян).
2. LfL Bayern, IPS. Wirkungsspektren Herbizide im Mais — Unkräuter, Stand April 2026, с. 1–2.
   https://www.lfl.bayern.de/mam/cms07/ips/dateien/4_unkraut_wirkungseinstufung_dikot.pdf
   (16 препаратів × 18 дводольних; додає жабрій, глуху кропиву, щавель, березку). Для Merlin Duo, Spectrum Gold і
   Merlin Flexx оцінки в двох таблицях різні (різні норми в оглядах I і II) — збережено обидві.
3. Для строку й норми — огляди LfL березня 2026: «Ausgewählte Herbizide … in Mais 2026» I (злакові й дводольні), II
   (дводольні), III (паки) і «Eigenschaften und Behandlungsansprüche ausgewählter Maisherbizide 2026» (тека
   `LfL_IPS_2026-11-05`). Оцінки в оглядах (числа 1–9) вибірково звірено з символами Wirkungsspektren (Adengo, Auxo Plus,
   Diniro, Dragster, Task, усі 9 паків) — збігаються.
4. NDSU Extension W253-26 North Dakota Weed Control Guide 2026, зведена таблиця Herbicide Effectiveness, с. 114–119;
   реєстрація в кукурудзі — розділи с. 22–30. https://www.ndsu.edu/agriculture/sites/default/files/2026-03/W-253%20-%20ND%20Weed%20Control%20Guide%20-%20Final_Color%20cover%20-%202026%20-%20March%2016.pdf
   Взято лише 56 рядків таблиці з препаратами, що є в розділі кукурудзи, і лише стовпці основних обʼєктів Власника.
   Препарати США без українських аналогів (Acuron, Resicore, Storen, Surtain тощо) лишено — це знання про речовини;
   країна «США». Гліфосат, Enlist Duo, Halex GT, Liberty — лише для стійких гібридів (позначено в речовині).
5. Crop Protection Network CPN-2011-W, Fungicide Efficacy for Control of Corn Foliar Diseases, 02/2026, с. 2.
   https://cropprotectionnetwork.s3.amazonaws.com/corn-foliar-efficacy-guide-2026-1774465867.pdf (24 препарати × 7 хвороб).
6. NDSU Extension E1143-26 Field Crop Insect Management Guide 2026, с. 37–42 (матриця «речовина × шкідник: зареєстровано»).
   https://www.ndsu.edu/agriculture/sites/default/files/2026-01/2026%20Insecticide%20Guide%20ONLINE%20V2.pdf — **довідка,
   не оцінка сили**.
7. LfL Bayern, IPS. Nachbaurisiko bzw. Ausschluss von Nachbaukulturen beim Herbizideinsatz, Stand Juli 2022, с. 1–4.
   https://www.lfl.bayern.de/mam/cms07/ips/dateien/herbizid_nachbaurisiko_22.pdf — препарати з допуском у кукурудзі.
8. Кандидати сесії Г (`docs/product/plan/паралельні_сесії/Г/захист_фунгіциди_інсектициди_кандидати.csv`): Ştef et al. 2020
   (Ostrinia nubilalis, Abbott %), Anderson et al. 2017 (гіберельозна гниль качанів, текстова оцінка).

## Як читано

PDF LfL і CPN прочитано витягом із самого файлу (pypdf), не з картинки: у Wirkungsspektren оцінки — символи шрифту
Sym_HS1 з таблицею ToUnicode (F031 = 1 … F039 = 9), їх розкладено по клітинках за координатами; у CPN — за координатами
стовпців. Клітинка, якої немає в тексті PDF, — «нечитко», не вгадувалась (CPN: Forcivo — немає жодної оцінки).

## Нечітке й застереження

- LfL Wirkungsspektren (квітень 2026) має стовпець **Flughafer** (вівсюг), а огляд I березня 2026 на тому ж місці —
  **Weidelgras** (пажитниця); оцінки однакові в усіх рядках. Взято як написано у Wirkungsspektren; чи це справді оцінка для
  вівсюга, а не перейменований стовпець, — не перевірено.
- NDSU «Nightshade, E/Black» — Solanum ptycanthum (східний чорний паслін), не S. nigrum; «Smartweed, Annual» — група
  однорічних гірчаків; «Vol. Cereals» — падалиця зернових загалом. Позначки «G/N», «PG» і надрядкову «1» в NDSU не пояснено —
  клас не присвоєно (2 + 1 рядки).
- CPN «VG--E» (Veltyma, сіра плямистість) прочитано як VG-E. Xyway LFR / 3D і Fortix / Preemptor мають одну обʼєднану клітинку.
- CPN — американські гібриди й раси; гельмінтоспоріоз (NCLB) і іржа звичайна там є, але застосовність до України не перевірена.
- IOR-PIB «Metodyka integrowanej ochrony kukurydzy» 2019, табл. 17 (с. 95–99) перелічує чутливі бурʼяни для речовин, але
  джерело таблиці — «aktualne etykiety herbicydów… Czubiński i Paradowski (2014)», тобто етикетки. За правилом книги — лише
  довідка; в оцінки не перенесено.
- LfL Infos zum Mais (шкідники, протруйники) — переліки допусків і норм, без порівняльної шкали; не перенесено.

## Що не покрито

- **Протруйники**: порівняльної таблиці для кукурудзи немає (LfL `mais_1_saatgutbehandlung` — лише допуск: Redigo M,
  Vibrance 500 FS «Kopfbrand» = летюча сажка). Летюча й пухирчаста сажка лишаються прогалинами.
- **Фузаріоз качанів** (у Власника — Gibberella fujikuroi): у CPN прямо сказано, що ear rots у таблиці немає; Anderson 2017 —
  про G. zeae (F. graminearum), інший вид.
- **Шкідники**: порівняльної таблиці речовин немає ні для діабротики, ні для бавовникової совки (у США — інший вид,
  Helicoverpa zea), ні для звичайної злакової попелиці. E1143 дає лише реєстрацію.
- **Бурʼяни**: 19 основних видів не мають оцінки ні в LfL, ні в рядках NDSU для кукурудзи (редька дика, волошка, грицики,
  кучерявець, мак, метлюг, падалиця ріпаку, талабан, канатник, осот жовтий, свинорий, хвощ, очерет, ваточник, льонок,
  молочай, два полини, суріпиця) — `прогалини.csv`, з пунктом пошуку. Найближчий кандидат на закриття — LKSH
  Versuchsdatenbank Mais 2026 (уже на диску) і NDSU с. 28–30 (падалиця ріпаку).
- Рядки NDSU с. 28–30 (партнери гліфосату в RR-кукурудзі) не перенесено.
