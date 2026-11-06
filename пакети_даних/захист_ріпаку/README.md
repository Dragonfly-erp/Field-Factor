# Пакет даних · захист озимого ріпаку

Зібрано 2026-11-04 для розв'язувача захисту (DEC-123). Культура — озимий ріпак; зона — Лісостеп і Полісся
України, пілот у Житомирській області. Це дані, не код. Нічого з цього пакета ще не підключено до програми.

## Що в пакеті

| Файл | Що в ньому | Рядків |
|---|---|---|
| `потреби.csv` | перелік **можливих** потреб сезону (не обов'язкових обробок): вікно, BBCH, клас, об'єкти, тип рішення, «коли не потрібно» | 21 |
| `пороги.csv` | пороги й погодні умови: дослівно, числа, умова, джерело, URL, рік, країна, застосовність | 96 |
| `фенологія.csv` | **модель** календаря озимого ріпаку (не факт поля): BBCH, місяці, суми температур, джерело | 11 |

CSV — UTF-8 без BOM, роздільник кома, усі поля в лапках. Excel на Windows може показати кирилицю криво —
відкривати через «Дані → З тексту/CSV» з кодуванням UTF-8.

### Як читати застосовність

- `перевірено для України` — поріг узято з українського джерела (Держпродспоживслужба, ІСГП НААН). Це означає
  «українське джерело», а **не** «поріг перевірено дослідом в Україні»: регіональні повідомлення ДПСС
  методики обґрунтування порогу не наводять.
- `іноземне, застосовність не перевірена` — AHDB, LfL Bayern, LALLF MV, DLR RLP, LWK NRW, Teagasc, FAS.
- `немає порогу` — джерело прямо каже, що порогу немає, або рішення не числове (ризик, сорт, погода), або
  українського порогу в зібраних джерелах не знайдено (такі рядки мають порожні джерело й URL).

Розбіжності між джерелами записано окремими рядками, нічого не усереднено.

### Потреби (P01–P21)

Осінь N-1: P01 гербіцид досходовий · P02 гербіцид проти дводольних · P03 грамініцид (падалиця, злакові) ·
P04 хрестоцвіті блішки · P05 ріпакова блішка, дорослі · P06 ріпакова блішка, личинки · P07 пильщик, міль,
білани, совки · P08 попелиці й TuYV · P09 чорний капустяний прихованохоботник · P10 фомоз восени ·
P11 регулятор росту восени.
Весна N: P12 регулятор росту навесні · P13 фомоз / пероноспороз навесні · P14 стеблові прихованохоботники ·
P15 ріпаковий квіткоїд · P16 насіннєвий прихованохоботник · P17 капустяна стручкова галиця ·
P18 склеротиніоз · P19 альтернаріоз.
Літо N: P20 капустяна попелиця · P21 десикація.

Регулятор росту (P11, P12) винесено окремо від фунгіциду (P10, P13): в українській практиці (ІСГП НААН 2026,
ДПСС Хмельницька 2022) їх ставлять однією обробкою у фазу 4–6 листків, але критерії різні — регулятор за
станом посіву, фунгіцид за ризиком хвороби.

## Джерела

Українські:

1. Інститут сільського господарства Полісся НААН; Департамент АПР Житомирської ОДА — Науково-практичні
   рекомендації щодо підготовки та проведення посіву озимих с.-г. культур в агроформуваннях Житомирської
   області в умовах 2026 року (протокол вченої ради № 4 від 03.08.2026).
   https://www.isgpnaan.org/upload/rekomendatsii-posiv-2026.pdf
2. Держпродспоживслужба (Хмельницька обл.) — Прогноз фітосанітарного стану та рекомендації щодо захисту…
   в осінній період 2022 року (15.09.2022).
   https://dpss.gov.ua/news/prohnoz-fitosanitarnoho-stanu-ta-rekomendatsii-shchodo-zakhystu-osnovnykh-silskohospodarskykh-kultur-u-ahroformuvanniakh-khmelnytskoi-oblasti-v-osinnii-period-2022-roku
3. Держпродспоживслужба (Одеська обл.) — Прогноз розвитку шкідників та хвороб… на жовтень 2023 року
   (29.09.2023). Степ — інша зона, взято як друге джерело до осінніх порогів.
   https://dpss.gov.ua/news/prohnoz-rozvytku-shkidnykiv-ta-khvorob-silskohospodarskykh-kultur-v-odeskii-oblasti-na-zhovten-2023-roku
4. ГУ Держпродспоживслужби в Івано-Франківській обл. — Термінове сигналізаційне повідомлення станом на
   31.08.2023. https://www.vetif.gov.ua/images/Terminove_31.08.2023.doc
5. ГУ Держпродспоживслужби в Івано-Франківській обл. — Термінове сигналізаційне повідомлення станом на
   26.04.2022. https://www.vetif.gov.ua/images/documents/%D0%A2%D0%B5%D1%80%D0%BC%D1%96%D0%BD%D0%BE%D0%B2%D0%B5_%D1%81%D0%B8%D0%B3%D0%BD%D0%B0%D0%BB%D1%96%D0%B7%D0%B0%D1%86%D1%96%D0%B9%D0%BD%D0%B5_%D0%BF%D0%BE%D0%B2%D1%96%D0%B4%D0%BE%D0%BC%D0%BB%D0%B5%D0%BD%D0%BD%D1%8F_26_04_22.doc
6. Держпродспоживслужба (Івано-Франківська обл.) — «На полях Івано-Франківщини фіксують ранню активність
   шкідників озимого ріпаку» (16.03.2026).
   https://dpss.gov.ua/news/na-poliakh-ivano-frankivshchyny-fiksuiut-ranniu-aktyvnist-shkidnykiv-ozymoho-ripaku
7. ГУ Держпродспоживслужби в Черкаській обл. — Термінове інформаційне повідомлення №2 «Весняні шкідники
   озимого ріпаку» (11.03.2025).
   https://www.cherk-consumer.gov.ua/novyny/5298-vesniani-shkidnyky-ozymoho-ripaku-terminove-informatsiine-povidomlennia-2-stanom-na-11-bereznia-2025-roku
8. Державний фітосанітарний інспектор Г. Янюк — «Прогноз розвитку та візуальний моніторинг шкідників у
   посівах ріпаку озимого» (сайт Стрийської міської ради, Львівська обл., березень 2026).
   https://stryi-rada.gov.ua/wp-content/uploads/2026/03/ПРОГНОЗ-РОЗВИТКУ-ТА-ВІЗУАЛЬНИЙ-МОНІТОРИНГ-ШКІДНИКІВ-У-ПОСІВАХ-РІПАКУ.pdf
9. Держпродспоживслужба — Фітосанітарний стан сільськогосподарських рослин станом на 12 квітня 2019 року
   (загальнодержавний огляд).
   https://dpss.gov.ua/storage/app/sites/12/uploaded-files/fitosanitarnij-monitoring/stan-na-12042019-1.pdf
10. Держпродспоживслужба — Оперативні повідомлення щодо фітосанітарного стану… Житомирської області станом
    на 05.05.2023 і 02.11.2023 (фенологія, облік поширення).
    https://dpss.gov.ua/news/operatyvne-povidomlennia-shchodo-fitosanitarnoho-stanu-silskohospodarskykh-roslyn-v-hospodarstvakh-zhytomyrskoi-oblasti-stanom-na-5-travnia-2023-roku
    https://dpss.gov.ua/news/operatyvne-povidomlennia-shchodo-fitosanitarnoho-stanu-silskohospodarskykh-roslyn-v-hospodarstvakh-zhytomyrskoi-oblasti-stanom-na-2-lystopada-2023-roku
11. Кабінет Міністрів України — новина про завершення збирання озимого ріпаку в Житомирській обл.
    (06.08.2014). https://www.kmu.gov.ua/news/247504407
12. Украгроконсалт за даними Житомирської ОВА — «Жнива на Житомирщині стартували раніше» (10.07.2026).
    https://ukragroconsult.com/news/zhnyva-na-zhytomyrshhyni-startuvaly-ranishe/

Іноземні:

13. AHDB — Cabbage stem flea beetle (CSFB) treatment thresholds in oilseed rape.
    https://ahdb.org.uk/knowledge-library/cabbage-stem-flea-beetle-csfb-treatment-thresholds-in-oilseed-rape
14. AHDB — The management of pollen beetle in oilseed rape.
    https://ahdb.org.uk/knowledge-library/the-management-of-pollen-beetle-in-oilseed-rape
15. AHDB — Control of cabbage seed weevil on oilseed rape.
    https://ahdb.org.uk/knowledge-library/control-of-cabbage-seed-weevil-on-oilseed-rape
16. AHDB — Turnip yellow virus (TuYV) management in oilseed rape.
    https://ahdb.org.uk/knowledge-library/turnip-yellow-virus-tuyv-management-in-oilseed-rape
17. AHDB — Start monitoring oilseed rape for phoma leaf spot symptoms (29.09.2025).
    https://ahdb.org.uk/news/start-monitoring-oilseed-rape-for-phoma-leaf-spot-symptoms
18. AHDB — Sclerotinia stem rot in oilseed rape. https://ahdb.org.uk/sclerotinia
19. AHDB — Sclerotinia infection risk alerts for oilseed rape.
    https://ahdb.org.uk/sclerotinia-infection-risk-alerts-for-oilseed-rape
20. AHDB — Oilseed rape diseases (огляд). https://ahdb.org.uk/oilseed-rape-diseases
21. AHDB — Senescence and harvest of oilseed rape (GS9).
    https://ahdb.org.uk/knowledge-library/senescence-and-harvest-of-oilseed-rape-gs9
22. AHDB — Pre-harvest glyphosate: best practice in oilseed rape.
    https://ahdb.org.uk/knowledge-library/pre-harvest-glyphosate-best-practice-in-oilseed-rape
23. LfL Bayern, Institut für Pflanzenschutz — Bekämpfungsrichtwerte für Schädlinge in Winterraps (13.01.2025).
    https://lfl.bayern.de/mam/cms07/ips/dateien/bekämpfungsrichtwerte_für_die_rapsschädlinge.pdf
24. LALLF Mecklenburg-Vorpommern, Pflanzenschutzdienst — Landesweiter Hinweis 4/2021 «Schadinsekten in
    Winterraps» (24.02.2021).
    https://isip.de/resource/blob/504396/5b2b30834bc4e6aefe2fd0d18270f8f3/lw-04-2021-data.pdf
25. LALLF Mecklenburg-Vorpommern — Landesweiter Hinweis 10/2024 «Kontrolle der Sklerotinia; Blütenschädlinge»
    (10.04.2024). https://isip.de/resource/blob/507062/310135bb00fe3a8d62fbe45a28a2c2c4/mv-lw-10-bluetenbehandlung-raps-2024-data.pdf
26. LALLF Mecklenburg-Vorpommern — Landesweiter Hinweis 24/2020 «Fungizid- und Wachstumsreglereinsatz in
    Winterraps» (17.09.2020). https://isip.de/resource/blob/510824/321e5f582942387d4649f4273efe4dab/lw-27-2020-data.pdf
27. DLR Rheinland-Pfalz — Informationen für Ackerbau und Grünland 22/2024 «Rapsschädlinge im Blick behalten»;
    «Optimales Entwicklungsstadium von Winterraps im Herbst».
    https://isip.de/resource/blob/829180/40be1d80484d10d7d8f18215ecc72a9d/informationen-fuer-ackerbau-und-gruenland-2024-22-data.pdf
28. Landwirtschaftskammer NRW (M. Trometer) — «Raps im Frühjahr im Wachstum einkürzen?», Raps 1/2026 (DLG).
    https://www.dlg.org/fileadmin/images/Magazin/2026/03/Raps_im_Fruehjahr_einkuerzen_GM_1_2026.pdf
29. LfULG Sachsen — SkleroPro: Entscheidungshilfe zur Prognose der Behandlungsnotwendigkeit der
    Weißstängeligkeit an Raps (модель ISIP). https://landwirtschaft.sachsen.de/download/SKLEROPRORapsPrognoserklaerung.pdf
30. Teagasc — Oilseed rape: Weeds (дані ADAS). https://teagasc.ie/crops/crops/break-crops/oilseed-rape/weeds/
31. Scotland's Farm Advisory Service — Winter Oilseed Rape: Harvest management (07.08.2019).
    https://www.fas.scot/article/winter-oilseed-rape-harvest-management/
32. Meier U. (ред.) — Growth stages of mono- and dicotyledonous plants. BBCH Monograph. Julius Kühn-Institut,
    2018, DOI 10.5073/20180906-074619 (коди фаз).
    https://www.openagrar.de/servlets/MCRFileNodeServlet/openagrar_derivate_00016780/BBCH%20ENGLISCH_%20.pdf

## Розбіжності, які варто знати

- **Ріпаковий квіткоїд** — найбільший розкид. Українські джерела: 1–2 жуки/рослину (Івано-Франківська 2022;
  Стрий BBCH 50–52), 3–5 (Стрий BBCH 53–59), 3–4 і 10 % заселених рослин (ДПСС 2019), 6–10 (Івано-Франківська
  2026). Німеччина: >10/рослину (LfL), >5 / >10 на головний пагін залежно від стану посіву (LALLF MV). AHDB:
  7–25 за густотою рослин. Поріг, прив'язаний до густоти (AHDB), — єдиний, що пояснює розкид механізмом
  (компенсація бутонів).
- **Стеблові прихованохоботники**: на пастку 5 (C. napi, LALLF MV, із сіткою), 10 (C. napi — Україна, LfL),
  15 (C. pallidactylus — LALLF MV), 20 (C. pallidactylus — Україна). На рослини: 2–4 / 25, 3 / 25, 4 / 25,
  6 / 25, 1–2 / 40, 2 / 40, 1 / рослину. Пороги на пастку діють для пасток із сіткою; без сітки — подвійні.
- **Ріпакова блішка (дорослі)**: Україна — 10 % пошкоджених рослин; LfL — >10 % площі листя; AHDB — 25 % / 50 %
  площі листя за фазою. На пастку: 50 (DLR RLP) або 100 (LfL, AHDB) жуків.
- **ДПСС Хмельницька 2022 і Одеська 2023** ставлять стеблового капустяного прихованохоботника в осінній
  перелік (фаза «сходи — 2–4 листки»). За біологією вид шкодить навесні; рядки збережено як є з позначкою.
- **Регуляція росту восени**: українські рекомендації (ІСГП НААН 2026) подають її як обов'язкову (за ранньої
  сівби — дві обробки); німецькі (LALLF MV 2020, DLR RLP 2024) — як захід зимостійкості без доведеної прибавки
  врожаю, з переліком умов, коли від неї відмовитися.
- **Попелиці**: AHDB — задовільних порогів немає; українські пороги є лише для капустяної попелиці навесні
  й улітку і розходяться (5–6 особин/рослину — Черкаська 2025; 60 особин/рослину або 2 колонії/м² — ДПСС 2019).

## Чого не знайдено і чому

- **Українських порогів для хвороб** (фомоз, склеротиніоз, альтернаріоз) — немає в зібраних джерелах ДПСС і
  НААН: там рекомендують обробку за появи ознак або разом із регуляцією росту. Комерційні цифри (наприклад,
  «1 % заражених рослин» для склеротиніозу в матеріалі виробника ЗЗР) свідомо не взято — не авторитетне джерело.
- **Українського осіннього порогу для попелиць / TuYV** і **для личинок ріпакової блішки** — не знайдено.
- **Числових порогів забур'яненості для ріпаку** — ні в Україні, ні в AHDB / LfL; є лише залежність шкоди від
  густоти (Teagasc, дані ADAS). Тому P01–P03 — рішення «за історією поля й обстеженням».
- **Чинного порогу AHDB для стеблових прихованохоботників** — на сайті AHDB не знайдено.
- **Українського критерію десикації** — не знайдено; реєстрацію десикантів для ріпаку в Україні тут не
  перевіряли (у ЄС десикація гліфосатом заборонена, у Великій Британії — дозволена за етикеткою, за AHDB).
- **Сум температур для фаз ріпаку в Лісостепу / Поліссі** — не знайдено (є лише поріг відновлення вегетації
  +2…+3 °C). Статтю М. Штанька «Особливості формування агроценозу сортів і гібридів ріпаку озимого в осінній
  період під впливом кліматичних чинників» (2025, DOI 10.32636/01308521.2025-(77)-1-12) повним текстом
  відкрити не вдалося — можливе джерело осінніх сум температур.
- **Дат кінця цвітіння, розвитку стручків і дозрівання для Житомирщини** — прямих джерел немає, місяці в
  `фенологія.csv` для BBCH 70–89 виведено між цвітінням (травень) і збиранням (липень) і так позначено.
- Недоступні сторінки: стаття журналу «Захист і карантин рослин» (zkr.ipp.gov.ua, 403), огляд офіційних
  порогів LTZ Augustenberg 2024 і рекомендації RP Tübingen (ISIP, 404), PDF ХНАУ (переадресація на localhost).
- Слизні, хрестоцвіті клопи, кила — у перелік потреб не входили; пороги для них не збирались.

## Застереження

- Пороги регіональних повідомлень ДПСС змінюються з року в рік і від області до області; у кожному рядку
  стоїть рік і область.
- Назви препаратів у джерелах (ІСГП НААН, LALLF, DLG) у пакет не перенесено: вибір препарату — окремий шар
  (Державний реєстр, `пакети_даних/держреєстр_*`).
- Цитати — короткі уривки для дослівності порогу; повні тексти джерел у пакет не копіювались.

## Матриця ефективності «обʼєкт × речовина» (DEC-125, 04.11.2026)

Основа вибору речовин у розвʼязувачі захисту (`app/core/матриця_ефективності.py`). Будується з двох наявних пакетів
бази (`ефективність_записи`, `ефективність_фунгіцидів_інсектицидів`) за такими файлами:

| Файл | Що в ньому |
|---|---|
| `джерела_матриці.csv` | основне джерело й пріоритет наступних для гербіцидів, фунгіцидів, інсектицидів; шкала кожного й чому воно |
| `оцінки_записів.csv` | словесні оцінки → клас (з обґрунтуванням рядка); роль запису: оцінка · резистентність · поріг · стратегія · інше; англійські назви речовин для записів українською |
| `обʼєкти_потреб.csv` | обʼєкти кожної потреби латиною (бурʼяни — групою: види беруться з обстеження поля, інакше типові види групи з матриці) |
| `ключі_етикеток.csv` | лише для правового статусу: чи називає етикетка обʼєкт; на силу дії не впливає |
| `матриця_ефективності.csv` | версійований знімок робочої матриці (сторожа `перевірки/test_матриця_ефективності.py`) |
| `коди_EPPO.csv` | коди EPPO для всіх рядків `основні_обʼєкти.csv` у тому самому порядку, звірені з gd.eppo.int (латка З-4 сесії Б, 06.11); довідник Власника лишається дослівним, розбіжності — у колонці «стан» |

Основні джерела: гербіциди й фунгіциди — LfL Bayern (шкала 1–9), інсектициди — JKI/BVL. Пара отримує оцінку з
джерела найвищого пріоритету, яке її має; нижчі лишаються в доказах, розбіжність на два класи — позначка
«суперечність». Суміш успадковує оцінку складника, якщо власної немає. Етикетка, реєстрація, ціна й норма в
матриці участі не беруть.
