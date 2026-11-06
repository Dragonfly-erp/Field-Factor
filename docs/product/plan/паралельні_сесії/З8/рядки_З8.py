# -*- coding: utf-8 -*-
"""З-8 · оцінки «речовина × обʼєкт × фаза → сила дії» з нових джерел 06.11.2026 (Д-1: `робота/_джерела_каталогів/*_2026-11-06`).

Ручні таблиці: кожен рядок — клітинка таблиці джерела, прочитана з PDF (текст — pypdf, колір чорне/сіре — рендер
сторінки Windows.Data.Pdf і перегляд очима). Нічого не вигадано: порожня клітинка джерела — рядка немає.
Запуск: `runtime/python.exe -X utf8 "docs/product/plan/паралельні_сесії/З8/рядки_З8.py"` → `З8/оцінки_З8.csv`;
далі `З8/доповнити_книги.py` вносить рядки в пакети й перераховує покриття.

Шкали (явне відображення в класи книги):
- ISIP (брошура служб Берліна, Бранденбурга, Саксонії, Саксонії-Ангальт, Тюрингії 2026), легенда на обкладинці:
  «–» keine Wirkung → немає дії; «+» Teilwirkung → слабка; «++» gute Wirkung → добра; «+++» sehr gute Wirkung →
  висока. Чорне — дія з показанням, сіре — дія без показання (позначка «сіре» в примітці, нижча впевненість).
- Terres Inovia (таблиці 2026, кольори): зелений «efficacité bonne et régulière» → добра; жовтий «moyenne ou
  irrégulière» → середня; коричневий «insuffisante» → слабка (те саме правило, що `матриця_ефективності._клас_terres`);
  «*» — «références peu nombreuses» (у примітці).
- Hessen «Wirkungsspektren von Getreidefungiziden»: x Nebenwirkung → слабка; xx mittlere → середня; xxx gute →
  добра; проміжні «x(x)», «xx(x)» — нижчий клас.
- Досліди (DEC-146 п. 2, позначка «дослід, нижча впевненість»): % зниження ураження проти контролю, розраховано
  з таблиці джерела; клас — смуги книги (≥90 висока, 80–89 добра, 65–79 середня, 40–64 слабка, <40 немає дії);
  кілька дослідів — найнижчий.
"""
import csv
import io
import os

ТУТ = os.path.dirname(os.path.abspath(__file__))
ПОЛЯ = ("пакет", "сімейство", "обʼєкт_латиною", "обʼєкт_укр", "речовина_англ", "препарат", "клас_сили", "як_написано",
        "шкала", "строк", "джерело", "сторінка", "url", "рік", "країна", "допуск_у_культурі", "примітка")
МІТКА = "[З-8]"

ISIP = "Pflanzenschutz in Ackerbau und Grünland 2026 (служби захисту рослин Берліна, Бранденбурга, Саксонії, Саксонії-Ангальт, Тюрингії)"
ISIP_ШКАЛА = "ISIP 2026: – keine Wirkung → немає дії · + Teilwirkung → слабка · ++ gute → добра · +++ sehr gute → висока"
ISIP_ЛЕГ = "https://www.isip.de/resource/blob/851270/cbf301140f27f1c418142317869f53be/25-07-grosskoernige-leguminosen-data.pdf"
ISIP_СОЛ = "https://www.isip.de/resource/blob/851272/73008725ffc810c376e5b5a5c58e241e/25-08-weitere-kulturen-data.pdf"
ISIP_МАЇС = "https://www.isip.de/resource/blob/851262/950412d973a348b36990d2270c3b6ffd/25-03-mais-data.pdf"
TI = "https://www.terresinovia.fr/fr/tableaux-des-intrants-autorises-sur-oleagineux-et-proteagineux"
TI_ШКАЛА = "Terres Inovia (колір клітинки): bonne et régulière → добра · moyenne ou irrégulière → середня · insuffisante → слабка"
HESSEN = "Pflanzenschutzdienst Hessen (RP Gießen) · Wirkungsspektren von Getreidefungiziden, Teil 1 (2025)"
HESSEN_URL = "https://pflanzenschutzdienst.rp-giessen.de/ackerbau/pflanzenschutzempfehlungen-ackerbau/"
КЛАС_ISIP = {"–": "немає дії", "+": "слабка", "++": "добра", "+++": "висока"}
КЛАС_TI = {"з": "добра", "ж": "середня", "к": "слабка"}
НАЗВА_TI = {"з": "bonne et régulière (зелений)", "ж": "moyenne ou irrégulière (жовтий)", "к": "insuffisante (коричневий)"}

рядки = []


def додати(**к):
    к["примітка"] = (МІТКА + " " + к.get("примітка", "")).strip()
    рядки.append({п: к.get(п, "") for п in ПОЛЯ})


# --- Бурʼяни: ISIP, колонки таблиць → латина довідника Власника ------------------------------------------------------
БУРʼЯНИ = {"Hederich": ("Raphanus raphanistrum", "редька дика"), "Kornblume": ("Centaurea cyanus", "волошка синя"),
           "Windhalm": ("Apera spica-venti", "метлюг звичайний"), "Hirtentäschel": ("Capsella bursa-pastoris", "грицики звичайні"),
           "Ausfallraps": ("Brassica napus", "ріпак озимий (падалиця)"), "Hellerkraut, Acker-": ("Thlaspi arvense", "талабан польовий"),
           "Amarant": ("Amaranthus retroflexus", "щириця звичайна"), "Kamille": ("Matricaria chamomilla", "ромашка лікарська"),
           "Klettenlabkraut": ("Galium aparine", "підмаренник чіпкий"), "Knöterich, Winden-": ("Polygonum convolvulus", "гірчак березковидний"),
           "Flughafer": ("Avena fatua", "вівсюг звичайний")}


def isip(пакет, табл, стор, url, речовина, препарат, строк, оцінки, допуск, примітка=""):
    """оцінки: {колонка: "+++" або "+++с" (с — сіре: дія без показання)}."""
    for кол, зн in оцінки.items():
        сіре = зн.endswith("с")
        знак = зн.rstrip("с")
        лат, укр = БУРʼЯНИ[кол]
        додати(пакет=пакет, сімейство="Г" if пакет == "захист_кукурудзи" else ("Г-ДО" if строк.startswith("до") else "Г-ПО"), обʼєкт_латиною=лат, обʼєкт_укр=укр,
               речовина_англ=речовина, препарат=препарат, клас_сили=КЛАС_ISIP[знак],
               як_написано="%s (колонка «%s»%s)" % (знак, кол, "; сіре — дія без показання" if сіре else "; чорне — з показанням"),
               шкала=ISIP_ШКАЛА, строк=строк, джерело="%s · %s" % (ISIP, табл), сторінка=стор, url=url, рік="2026",
               країна="Німеччина (схід)", допуск_у_культурі=допуск,
               примітка="; ".join(х for х in (примітка, "сіре: дія без показання — нижча впевненість" if сіре else "") if х))


# Соняшник · табл. 8.2.1 «Herbizide Sommerölfrüchte», с. 278–279. Лише рядки з допуском у соняшнику (● / ○ у колонці
# Sonnenblume): Bandur, Bokator, Fantasia Gold, Jura Max, Spectrum, Spectrum Plus, Stomp Aqua, Pointer SX.
Т821 = "табл. 8.2.1 Herbizide Sommerölfrüchte"
for реч, преп, строк, оц, прим in (
        ("aclonifen", "Bandur", "до сходів (VA)", {"Hederich": "+++", "Kornblume": "+++", "Windhalm": "+++"}, "HRAC 32"),
        ("aclonifen + diflufenican", "Bokator", "до сходів (VA)", {"Hederich": "++", "Windhalm": "++с"}, "HRAC 32 + 12; колонка Kornblume порожня"),
        ("prosulfocarb", "Fantasia Gold", "до сходів (VA)", {"Hederich": "+++", "Kornblume": "–", "Windhalm": "+++"}, "HRAC 15"),
        ("prosulfocarb + diflufenican", "Jura Max", "до сходів (VA)", {"Hederich": "++с", "Kornblume": "–с", "Windhalm": "+++с"}, "HRAC 15 + 12"),
        ("dimethenamid-P", "Spectrum", "до сходів (VA)", {"Hederich": "++с", "Kornblume": "++с", "Windhalm": "++с"}, "HRAC 15"),
        ("dimethenamid-P + pendimethalin", "Spectrum Plus", "до сходів (VA)", {"Hederich": "+++", "Kornblume": "++", "Windhalm": "++"}, "HRAC 15 + 3"),
        ("pendimethalin", "Stomp Aqua", "до сходів (VA)", {"Hederich": "+++", "Kornblume": "+", "Windhalm": "++с"}, "HRAC 3"),
        ("tribenuron-methyl", "Pointer SX", "по сходах (NA, BBCH 12–16)", {"Hederich": "+++", "Kornblume": "++", "Windhalm": "–с"},
         "HRAC 2; лише гібриди, толерантні до трибенурону (ExpressSun), DEC-146 п. 4")):
    isip("захист_соняшнику", Т821, "с. 278–279", ISIP_СОЛ, реч, преп, строк, оц, "так (Sonnenblume)", прим)

# Соя й горох · табл. 7.2.1 «Herbizide Großkörnige Leguminosen», с. 266–267.
Т721 = "табл. 7.2.1 Herbizide Großkörnige Leguminosen"
for реч, преп, оц, соя, горох, прим in (
        ("aclonifen", "Bandur", {"Hederich": "+++", "Hirtentäschel": "+++", "Kornblume": "+++", "Windhalm": "+++"}, False, True,
         "HRAC 32; допуск Ackerbohne, Futtererbse"),
        ("dimethenamid-P + pendimethalin", "Spectrum Plus", {"Hederich": "+++", "Hirtentäschel": "+++", "Kornblume": "++", "Windhalm": "++"},
         True, True, "HRAC 15 + 3; допуск Ackerbohne, Futtererbse (NA ab 12), Sojabohne (VA, ○)"),
        ("thifensulfuron-methyl", "Harmony SX + Trend", {"Windhalm": "–"}, True, False,
         "HRAC 2; допуск Sojabohne (○, NA до BBCH 14); колонки Hederich, Hirtentäschel, Kornblume порожні"),
        ("aclonifen + clomazone", "Bandur + Novitron DamTec", {"Hederich": "+++", "Hirtentäschel": "+++", "Kornblume": "++", "Windhalm": "++"},
         False, True, "бакова суміш, HRAC 32 + 13; допуск Ackerbohne, Futtererbse"),
        ("prosulfocarb + pendimethalin", "Boxer + Stomp Aqua", {"Hederich": "+++", "Hirtentäschel": "+++", "Kornblume": "+", "Windhalm": "+++"},
         False, True, "бакова суміш, HRAC 15 + 3; допуск Ackerbohne, Futtererbse, Lupine; Boxer — стара реєстрація до 04/2027"),
        ("clomazone + pendimethalin", "Centium 36 CS + Stomp Aqua", {"Hederich": "+++", "Hirtentäschel": "+++", "Kornblume": "+", "Windhalm": "++с"},
         True, True, "бакова суміш, HRAC 13 + 3; допуск Ackerbohne, Futtererbse, Sojabohne (○)")):
    строк = "по сходах (NA)" if "thifensulfuron" in реч else "до сходів (VA)"
    if соя:
        isip("захист_сої", Т721, "с. 266–267", ISIP_ЛЕГ, реч, преп, строк, оц, "так (Sojabohne)", прим)
    if горох:
        isip("захист_гороху", Т721, "с. 266–267", ISIP_ЛЕГ, реч, преп, строк, оц, "так (Futtererbse)", прим)
# Соя: аклоніфен у сої — LfL Bayern 2026 (Chanon, рядки книги сої); у табл. 7.2.1 аклоніфен — з допуском для бобів і гороху.
isip("захист_сої", Т721, "с. 266–267", ISIP_ЛЕГ, "aclonifen", "Bandur", "до сходів (VA)",
     {"Hirtentäschel": "+++", "Kornblume": "+++", "Windhalm": "+++"}, "",
     "HRAC 32; у таблиці — препарат для бобів і гороху; толерантність сої до аклоніфену — LfL Bayern 2026 (Chanon, книга сої)")

# Кукурудза · табл. 3.2.4 «Herbizide Mais», с. 7–9 файла розділу 3 — колонка Ausfallraps (падалиця ріпаку).
Т324 = "табл. 3.2.4 Herbizide Mais"
for реч, строк, знак in (
        ("pendimethalin", "до сходів (VA)", "+"), ("terbuthylazine + isoxaflutole", "до сходів (VA)", "+++"),
        ("dimethenamid-P", "до сходів (VA)", "–"), ("dimethenamid-P + terbuthylazine", "до сходів (VA)", "+++"),
        ("pendimethalin + dimethenamid-P", "до сходів (VA)", "+"), ("pethoxamid", "до сходів (VA)", "–с"),
        ("terbuthylazine + pethoxamid", "до сходів (VA)", "++"),
        ("mesotrione + nicosulfuron + rimsulfuron", "по сходах (NA)", "+++"), ("pyridate + mesotrione", "по сходах (NA)", "+++"),
        ("mesotrione + florasulam", "по сходах (NA)", "+++"), ("mesotrione", "по сходах (NA)", "++"),
        ("rimsulfuron", "по сходах (NA)", "+++"), ("prosulfuron + dicamba + nicosulfuron", "по сходах (NA)", "+++"),
        ("rimsulfuron + thifensulfuron-methyl", "по сходах (NA)", "+++"), ("nicosulfuron + mesotrione", "по сходах (NA)", "+++"),
        ("nicosulfuron", "по сходах (NA)", "+++"), ("tembotrione", "по сходах (NA)", "+++"),
        ("thifensulfuron-methyl", "по сходах (NA)", "+++"), ("pyridate", "по сходах (NA)", "+"),
        ("prosulfuron", "по сходах (NA)", "+++"), ("rimsulfuron + nicosulfuron + dicamba", "по сходах (NA)", "+++"),
        ("dicamba + rimsulfuron", "по сходах (NA)", "+++"), ("fluroxypyr + florasulam", "по сходах (NA)", "+++"),
        ("isoxaflutole + thiencarbazone-methyl", "до і по сходах (VA–NA)", "+++"), ("mesotrione + terbuthylazine", "до і по сходах (VA–NA)", "+++"),
        ("mesotrione + clomazone", "до і по сходах (VA–NA)", "++"),
        ("iodosulfuron-methyl + foramsulfuron + thiencarbazone-methyl", "до і по сходах (VA–NA)", "+++"),
        ("isoxaflutole", "до і по сходах (VA–NA)", "+++"), ("clopyralid", "по сходах (NA)", "–с"), ("dicamba", "по сходах (NA)", "++")):
    isip("захист_кукурудзи", Т324, "файл розділу 3, с. 7–9 (табл. 3.2.4)", ISIP_МАЇС, реч, "", строк, {"Ausfallraps": знак},
         "", "падалиця ріпаку (колонка «Ausfallraps*»; пояснення позначки «*» у розділі не знайдено)")

# Гречка · перенесення (DEC-146 п. 1: речовина × обʼєкт × толерантність). Толерантність гречки до метазахлору й
# кломазону — дослід Podolska (IUNG-PIB) 2014, PJA 19: 17–24: суміш метазахлор + кломазон «najbezpieczniejsze» для
# гречки. Сила дії речовини на вид — ISIP табл. 8.2.1 (ярі олійні, посів навесні — найближчий строк до гречки).
ПЕРЕНЕС = ("перенесено: дія речовини на вид — ISIP табл. 8.2.1 (ярі олійні); толерантність гречки — Podolska IUNG-PIB 2014 "
           "(PJA 19: 17–24, метазахлор + кломазон — найменш фітотоксичні); дослід, нижча впевненість")
for реч, преп, оц in (
        ("metazachlor", "Butisan", {"Amarant": "+++", "Hederich": "++", "Hellerkraut, Acker-": "–", "Hirtentäschel": "+", "Kamille": "+++",
                                     "Klettenlabkraut": "+", "Knöterich, Winden-": "++", "Kornblume": "–", "Flughafer": "–", "Windhalm": "+++"}),
        ("clomazone", "Centium 36 CS", {"Amarant": "–", "Hederich": "+++", "Hellerkraut, Acker-": "+++", "Hirtentäschel": "+++", "Kamille": "–",
                                         "Klettenlabkraut": "+++", "Knöterich, Winden-": "++", "Kornblume": "+", "Flughafer": "–", "Windhalm": "–с"})):
    isip("захист_гречки", Т821, "с. 278–279", ISIP_СОЛ, реч, преп, "до сходів (VA)", оц, "", ПЕРЕНЕС)

# --- Соняшник: Terres Inovia, таблиця гербіцидів 02.2026 (растр, прочитано з рендера) ---------------------------------
TI_Г = "Terres Inovia · Désherbage du tournesol — tableau herbicides, février 2026"
КОЛ_TI = {"Colza (repousses)": ("Brassica napus", "ріпак озимий (падалиця)"), "Laiteron": ("Sonchus spp.", "осоти (Sonchus)"),
          "Liseron des champs": ("Convolvulus arvensis", "березка польова"), "Ravenelle": ("Raphanus raphanistrum", "редька дика")}
for реч, преп, строк, оц, прим in (
        ("pendimethalin + dimethenamid-P", "Dakota-P 2,5–3 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "к", "Laiteron": "з", "Liseron des champs": "к*", "Ravenelle": "к"}, "HRAC 3 + 15"),
        ("aclonifen", "Challenge 600 / Colt 4 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Liseron des champs": "ж", "Ravenelle": "з"}, "HRAC 32"),
        ("metazachlor + quinmerac", "Novall 1,5–1,8 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "к", "Laiteron": "з", "Ravenelle": "к"}, "HRAC 15 + 4 (склад Novall — Terres Inovia, гід ріпаку 2026); Liseron — «-» (немає даних)"),
        ("pendimethalin + aclonifen", "Atic-Aqua 2 l/ha + Challenge 600 2–3 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Ravenelle": "з*"}, "бакова суміш, HRAC 3 + 32"),
        ("pendimethalin + metobromuron", "Atic-Aqua 2 l/ha + Proman 2 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Liseron des champs": "к*", "Ravenelle": "з"}, "бакова суміш, HRAC 3 + 5"),
        ("pendimethalin + dimethenamid-P + aclonifen", "Dakota-P 2 l/ha + Challenge 600 2 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Liseron des champs": "ж", "Ravenelle": "з"}, "бакова суміш, HRAC 3 + 15 + 32"),
        ("pendimethalin + dimethenamid-P + metobromuron", "Dakota-P 2 l/ha + Proman 2 l/ha", "до сходів (prélevée, одразу після сівби)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Ravenelle": "з"}, "бакова суміш, HRAC 3 + 15 + 5"),
        ("imazamox", "Pulsar 40 1,25 l/ha / Davaï 0,65 l/ha / Passat Plus 1,6 l/ha", "по сходах (4 листки)",
         {"Colza (repousses)": "з", "Laiteron": "ж", "Liseron des champs": "к", "Ravenelle": "з"},
         "HRAC 2; лише гібриди Clearfield / Clearfield Plus; «(5)» — фракціонування покращує дію"),
        ("tribenuron-methyl", "Express SX 45 g/ha + Illustra 0,5 l/ha", "по сходах (4 листки)",
         {"Colza (repousses)": "з", "Laiteron": "з", "Liseron des champs": "к", "Ravenelle": "з"},
         "HRAC 2; лише гібриди ExpressSun (DEC-146 п. 4)")):
    for кол, зн in оц.items():
        лат, укр = КОЛ_TI[кол]
        додати(пакет="захист_соняшнику", сімейство="Г-ДО" if строк.startswith("до") else "Г-ПО", обʼєкт_латиною=лат,
               обʼєкт_укр=укр, речовина_англ=реч, препарат=преп, клас_сили=КЛАС_TI[зн[0]],
               як_написано="efficacité %s%s (колонка «%s»)" % (НАЗВА_TI[зн[0]], "; * références peu nombreuses" if "*" in зн else "", кол),
               шкала=TI_ШКАЛА, строк=строк, джерело=TI_Г, сторінка="с. 1", url=TI, рік="2026", країна="Франція",
               допуск_у_культурі="так", примітка=прим + ("; мало дослідів — нижча впевненість" if "*" in зн else ""))

# --- Соняшник: фомоз і фомопсис, Terres Inovia 02.2026 -------------------------------------------------------------
TI_Ф = "Terres Inovia · Produits de traitement contre le phomopsis et le phoma (collet, tige), février 2026"
for лат, укр, зн, кол in (("Phoma macdonaldii / Phoma oleracea var. helianthi", "фомоз (чорна плямистість)", "з", "Phoma"),
                          ("Phomopsis helianthi", "фомопсис", "ж", "Phomopsis")):
    додати(пакет="захист_соняшнику", сімейство="Ф", обʼєкт_латиною=лат, обʼєкт_укр=укр,
           речовина_англ="azoxystrobin + difenoconazole", препарат="Amistar Gold / Priori Gold 0,8–1 l/ha",
           клас_сили="добра" if зн == "з" else "слабка",
           як_написано="колонка «%s»: %s" % (кол, "bonne efficacité (зелений)" if зн == "з" else "efficacité insuffisante (жовтий)"),
           шкала="Terres Inovia: bonne efficacité → добра · efficacité insuffisante → слабка · без кольору — non évaluée",
           строк="до BBCH 39 (DAR — BBCH 39)", джерело=TI_Ф, сторінка="с. 1", url=TI, рік="2026", країна="Франція",
           допуск_у_культурі="так",
           примітка="FRAC 11 + 3; Revydas (boscalid + mefentrifluconazole) і Belanty — не оцінено Terres Inovia; "
                    "латина фомозу: Phoma macdonaldii (Leptosphaeria lindquistii) — та сама хвороба, що Phoma oleracea var. helianthi довідника (тлумачення назви)")

# --- Горох: Terres Inovia «Herbicides utilisables sur pois protéagineux», 09.2025 (6 кольорів; колір клітинки —
# найчастіший піксель у межах клітинки рендера, звірено очима). Шкала: bonne → добра; moyenne à satisfaisante,
# moyenne → середня; moyenne à insuffisante, insuffisante → слабка. Програма «Prowl puis Basagran» (послідовно) не взята.
TI_ГОРОХ = "Terres Inovia · Herbicides utilisables sur pois protéagineux, septembre 2025"
TI_6 = {"ТЗ": ("добра", "bonne efficacité"), "СЗ": ("середня", "efficacité moyenne à satisfaisante"),
        "Ж": ("середня", "efficacité moyenne"), "О": ("слабка", "efficacité moyenne à insuffisante"),
        "Ч": ("слабка", "efficacité insuffisante")}
КОЛ_ГОРОХ = {"Repousses de colza": ("Brassica napus", "ріпак озимий (падалиця)"), "Coquelicot": ("Papaver rhoeas", "мак дикий"),
             "Laiteron": ("Sonchus spp.", "осоти (Sonchus)")}
for реч, преп, строк, оц in (
        ("aclonifen", "Challenge 600 / Colt 3–4 l", "до сходів (prélevée)", ("ТЗ", "ТЗ", "ТЗ")),
        ("imazamox + pendimethalin", "Nirvana S 4 l", "до сходів (prélevée)", ("ТЗ", "ТЗ", "СЗ*")),
        ("clomazone", "Centium 36 CS 0,2–0,25 l", "до сходів (prélevée)", ("Ч", "Ч", "Ж*")),
        ("pendimethalin", "Prowl 400 3 l", "до сходів (prélevée)", ("О", "ТЗ", "Ч")),
        ("pendimethalin + clomazone", "Stallion Sync Tec 2,5 l", "до сходів (prélevée)", ("Ч", "СЗ*", "")),
        ("aclonifen + imazamox + pendimethalin", "Challenge 600 + Nirvana S", "до сходів (prélevée)", ("ТЗ", "СЗ", "ТЗ*")),
        ("aclonifen + clomazone", "Toutatis DamTec 2,4 kg", "до сходів (prélevée)", ("О", "Ж", "СЗ*")),
        ("aclonifen + pendimethalin", "Challenge 600 + Prowl 400", "до сходів (prélevée)", ("Ж", "ТЗ", "СЗ*")),
        ("imazamox + pendimethalin + clomazone", "Nirvana S + Centium 36 CS", "до сходів (prélevée)", ("ТЗ", "СЗ", "СЗ*")),
        ("aclonifen + imazamox + pendimethalin + clomazone", "Challenge 600 + Nirvana S + Centium 36 CS", "до сходів (prélevée)",
         ("Ж", "СЗ", "ТЗ*")),
        ("aclonifen + clomazone + pendimethalin", "Challenge 600 + Bismark CS", "до сходів (prélevée)", ("О*", "", "")),
        ("bentazone", "Basagran SG 1–1,1 kg", "по сходах (NA)", ("ТЗ", "О", "Ж*")),
        ("aclonifen + bentazone", "Colt / Challenge 600 0,5 l + Basagran SG 0,3 kg", "по сходах (NA)", ("Ж", "ТЗ", "")),
        ("imazamox + bentazone", "Corum 0,8–1,25 l + Dash HC", "по сходах (NA)", ("ТЗ", "Ж", "ТЗ"))):
    for кол, зн in zip(КОЛ_ГОРОХ, оц):
        if not зн:
            continue  # «-» — absence de références
        лат, укр = КОЛ_ГОРОХ[кол]
        клас, назва = TI_6[зн.rstrip("*")]
        додати(пакет="захист_гороху", сімейство="Г-ДО" if строк.startswith("до") else "Г-ПО", обʼєкт_латиною=лат,
               обʼєкт_укр=укр, речовина_англ=реч, препарат=преп, клас_сили=клас,
               як_написано="%s%s (колонка «%s»)" % (назва, "; * références peu nombreuses" if "*" in зн else "", кол),
               шкала="Terres Inovia 6 кольорів: bonne → добра · moyenne à satisfaisante / moyenne → середня · moyenne à insuffisante / insuffisante → слабка",
               строк=строк, джерело=TI_ГОРОХ, сторінка="с. 1", url=TI, рік="2025", країна="Франція", допуск_у_культурі="так",
               примітка="мало дослідів — нижча впевненість" if "*" in зн else "")

# --- Соняшник: пероноспороз — протруйники, дослід NDSU 2015 (NSA poster 2016) --------------------------------------
NSA = ("Humann, Belles, Gilley, Halvorson, Markell (NDSU) · Evaluation of fungicide seed treatment efficacy against three "
       "Plasmopara halstedii races in inoculated field trials (NSA Research Forum 2016)")
NSA_URL = "https://www.sunflowernsa.com/uploads/research/1295/3Humann-2016NSASyngentaposter.pdf"
for реч, преп, клас, як in (
        ("oxathiapiprolin", "експериментальний (18,8 µg ai/насінина)", "висока",
         "99 % зниження ураження (розраховано, найнижче з 3 дослідів: 0 / 0,5 / 0 % проти 35 / 38 / 42 % у контролі; 9,4 µg — 97–99 %)"),
        ("azoxystrobin", "Dynasty (100 µg ai/насінина)", "слабка",
         "57 % зниження ураження (розраховано, найнижче з 3 дослідів: 12 / 16 / 18 % проти 35 / 38 / 42 %)"),
        ("acibenzolar-S-methyl", "Bion (25 µg ai/насінина)", "середня",
         "69 % зниження ураження (розраховано, найнижче з 3 дослідів: 9 / 11 / 13 % проти 35 / 38 / 42 %)")):
    додати(пакет="захист_соняшнику", сімейство="П-НАСІННЯ", обʼєкт_латиною="Plasmopara halstedii / Plasmopara helianthi",
           обʼєкт_укр="несправжня борошниста роса (пероноспороз)", речовина_англ=реч, препарат=преп, клас_сили=клас,
           як_написано=як, шкала="досліди: % зниження ураження проти контролю → смуги книги", строк="обробка насіння",
           джерело=NSA, сторінка="постер, табл. / рис. 1", url=NSA_URL, рік="2016", країна="США (Північна Дакота)",
           допуск_у_культурі="",
           примітка="дослід, нижча впевненість; 3 польові досліди 2015 з інокуляцією расами 710, 734, 710+ — дія не залежить від раси; "
                    "металаксил / мефеноксам: з кінця 1990-х — резистентні ізоляти (Humann 2014, NSA), оцінки не дано")

# --- Соя: шкідники, Terres Inovia «Guide de culture soja 2026», с. 22–23 (словесні оцінки інституту) ---------------
TI_СОЯ = "Terres Inovia · Guide de culture soja 2026"
додати(пакет="захист_сої", сімейство="І", обʼєкт_латиною="Vanessa cardui", обʼєкт_укр="чортополохівка",
       речовина_англ="lambda-cyhalothrin", препарат="Karaté Zéon та ін., 0,075 l/ha", клас_сили="слабка",
       як_написано="«a une certaine efficacité contre les vanesses présentes» (обробка проти клопа Nezara viridula)",
       шкала="словесна оцінка інституту: «une certaine efficacité» → слабка", строк="BBCH 51–75 (проти клопів до R6)",
       джерело=TI_СОЯ, сторінка="с. 22", url=TI, рік="2026", країна="Франція", допуск_у_культурі="так",
       примітка="словесна оцінка, нижча впевненість; там само: проти Helicoverpa armigera лямбда-цигалотрин неефективний (резистентність)")
додати(пакет="захист_сої", сімейство="І", обʼєкт_латиною="Etiella zinckenella", обʼєкт_укр="акацієва (бобова) вогнівка",
       речовина_англ="Bacillus thuringiensis", препарат="", клас_сили="немає дії",
       як_написано="«La stratégie de lutte avec Bacillus thuringiensis n'est pas efficace, car la larve pénètre rapidement dans la gousse»",
       шкала="словесна оцінка інституту: «n'est pas efficace» → немає дії", строк="розвиток бобів",
       джерело=TI_СОЯ, сторінка="с. 22", url=TI, рік="2026", країна="Франція", допуск_у_культурі="так",
       примітка="словесна оцінка; хімічних рішень проти вогнівки Terres Inovia не дає («des essais sont en cours»); головне — зрошення й обробіток")

# --- З-9: словесні оцінки Terres Inovia, гіди соняшнику й сої 2026 (бавовникова совка, пероноспороз) -------------
TI_СОН = "Terres Inovia · Guide de culture tournesol 2026"
for пакет, дж, стор in (("захист_соняшнику", TI_СОН, "с. 21"), ("захист_сої", TI_СОЯ, "с. 23")):
    додати(пакет=пакет, сімейство="І", обʼєкт_латиною="Helicoverpa armigera", обʼєкт_укр="бавовникова совка",
           речовина_англ="Bacillus thuringiensis", препарат="Dipel DF, Costar WG (var. kurstaki); XenTari (var. aizawai) 1 kg/ha",
           клас_сили="добра", як_написано="«sont efficaces sur les jeunes chenilles … (stades larvaires 1 et 2)»",
           шкала="словесна оцінка інституту: «efficaces» → добра (лише L1–L2)", строк="молоді гусениці L1–L2",
           джерело=дж, сторінка=стор, url=TI, рік="2026", країна="Франція", допуск_у_культурі="так",
           примітка="З-9; словесна оцінка, нижча впевненість; на старших гусеницях і за сильного тиску — недостатньо (Terres Inovia, гід сої)")
додати(пакет="захист_сої", сімейство="І", обʼєкт_латиною="Helicoverpa armigera", обʼєкт_укр="бавовникова совка",
       речовина_англ="lambda-cyhalothrin", препарат="", клас_сили="немає дії",
       як_написано="«est inefficace contre héliothis (résistance)»", шкала="словесна оцінка інституту: «inefficace» → немає дії",
       строк="налив", джерело=TI_СОЯ, сторінка="с. 22", url=TI, рік="2026", країна="Франція", допуск_у_культурі="так",
       примітка="З-9; резистентність популяцій до піретроїдів")
додати(пакет="захист_соняшнику", сімейство="П-НАСІННЯ", обʼєкт_латиною="Plasmopara halstedii / Plasmopara helianthi",
       обʼєкт_укр="несправжня борошниста роса (пероноспороз)", речовина_англ="oxathiapiprolin", препарат="Lumisena / Plenaris",
       клас_сили="висока", як_написано="«Lumisena/Plenaris sont deux traitements de semences identiques et très efficaces»",
       шкала="словесна оцінка інституту: «très efficaces» → висока", строк="обробка насіння", джерело=TI_СОН, сторінка="с. 33",
       url=TI, рік="2026", країна="Франція", допуск_у_культурі="так",
       примітка="З-9; Terres Inovia радить другий механізм дії в суміші й чергування (ризик резистентності)")

# --- Жито: септоріоз колоса (Septoria nodorum), Hessen Teil 1 — лише препарати з допуском у Ro ----------------------
for реч, преп, зн in (
        ("prothioconazole + bixafen + fluopyram", "Ascra Xpro", "xxx"), ("fluxapyroxad + prothioconazole", "Avastel Pack", "xxx"),
        ("mefentrifluconazole + pyraclostrobin", "Balaya", "xxx"), ("metconazole", "Caramba / Plexeo", "xx"),
        ("prothioconazole + trifloxystrobin + spiroxamine", "Delaro Forte", "xx"),
        ("benzovindiflupyr + prothioconazole", "Elatus Era", "xxx"), ("benzovindiflupyr", "Elatus Plus", "xx"),
        ("benzovindiflupyr + metconazole", "Elatus Plus + Plexeo", "xx"),
        ("benzovindiflupyr + prothioconazole + tebuconazole", "Elatus Era + Sympara", "xxx"),
        ("fluoxastrobin + prothioconazole", "Fandango", "xxx"), ("prothioconazole + bixafen + spiroxamine", "Jordi", "xxx")):
    додати(пакет="захист_жита", сімейство="фунгіциди · вегетація", обʼєкт_латиною="Parastagonospora nodorum",
           обʼєкт_укр="септоріоз колоса", речовина_англ=реч, препарат=преп,
           клас_сили={"x": "слабка", "xx": "середня", "xxx": "добра"}[зн],
           як_написано="%s (колонка «Septoria nodorum»; допуск у Ro — «+»)" % зн,
           шкала="Hessen: x Nebenwirkung → слабка · xx mittlere → середня · xxx gute Wirkung → добра",
           строк="BBCH 37–69 (T2–T3)", джерело=HESSEN, сторінка="аркуш 1", url=HESSEN_URL, рік="2025",
           країна="Німеччина (Гессен)", допуск_у_культурі="так (Winterroggen)",
           примітка="таблиця для озимих зернових (WW, GW, Tri, Ro); колонка не розділяє культури — оцінка спільна")


if __name__ == "__main__":
    шлях = os.path.join(ТУТ, "оцінки_З8.csv")
    with io.open(шлях, "w", encoding="utf-8", newline="") as ф:
        п = csv.DictWriter(ф, fieldnames=ПОЛЯ, quoting=csv.QUOTE_ALL, lineterminator="\n")
        п.writeheader()
        п.writerows(рядки)
    за = {}
    for р in рядки:
        за[р["пакет"]] = за.get(р["пакет"], 0) + 1
    print("рядків %d: %s" % (len(рядки), за))
