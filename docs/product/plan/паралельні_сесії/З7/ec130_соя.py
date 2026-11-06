# -*- coding: utf-8 -*-
"""Nebraska EC130 2026 (куплено Власником 06.11) · соя · реакція бурʼянів на гербіциди → рядки книги сої.

Рядки переписано з `pdftotext -table` сторінок PDF 146 (друк. с. 144, «Broadleaf Weed Response To Soil-Applied
Herbicides») і 148 (друк. с. 146, «… To Postemergence Herbicides»); порядок 18 колонок — алфавітний, як у шапці;
звірено за відомими парами (Command → velvetleaf 10, Basagran → cocklebur 9, smartweed 9, waterhemp 2).
Беруться лише колонки видів, що є в довіднику Власника або в групі його виду; американські популяції з резистентністю
(Palmer, waterhemp, kochia, marestail) і види, яких немає в Україні, — ні. Продукти лише для ГМ-сої (гліфосат, Enlist,
дикамба, глуфосинат) — ні. Склад продукту — діючі речовини за торговою назвою (EC130, Properties and Trade Names).

Шкала EC130: 10 = 96–100 %, 9 = 90–95 %, 8 = 85–90 %, 7 = 80–84 %, 6 = 70–79 %, 5 = 60–69 %, 4–2 = < 60 %, 1 = 0.
Класи книги — за нижньою межею відсотка смугами книги (≥90 висока, 80–89 добра, 65–79 середня, 40–64 слабка, <40 —
немає дії): 10, 9 → висока; 8, 7 → добра; 6 → середня; 5 → слабка; 4–2 («< 60 %», нижня межа не названа) і 1 → немає дії.
"""
import csv
import io
import os

ДЖЕРЕЛО = "University of Nebraska–Lincoln Extension · EC130 Guide for Weed, Disease and Insect Management in Nebraska 2026"
КЛАС = {"10": "висока", "9": "висока", "8": "добра", "7": "добра", "6": "середня", "5": "слабка", "4": "немає дії",
        "3": "немає дії", "2": "немає дії", "1": "немає дії"}
ШКАЛА = "EC130 0–10: 10 = 96–100 %, 9 = 90–95 %, 8 = 85–90 %, 7 = 80–84 %, 6 = 70–79 %, 5 = 60–69 %, 4–2 = < 60 %, 1 = 0 → нижня межа % смугами книги"

# (стовпець 1-based → латина, укр, англ. назва колонки)
ҐРУНТ_КОЛ = {1: ("Xanthium strumarium", "нетреба звичайна", "Cocklebur"), 5: ("Chenopodium album", "лобода біла", "Lambsquarters"),
            11: ("Ambrosia artemisiifolia", "амброзія полинолиста", "Ragweed, Common and Giant"),
            13: ("Persicaria spp.", "гірчаки однорічні", "Smartweed"), 14: ("Helianthus annuus", "соняшник (падалиця)", "Sunflower"),
            15: ("Abutilon theophrasti", "канатник Теофраста", "Velvetleaf")}
ПО_КОЛ = {1: ("Xanthium strumarium", "нетреба звичайна", "Cocklebur"), 7: ("Chenopodium album", "лобода біла", "Lambsquarters"),
          13: ("Persicaria spp.", "гірчаки однорічні", "Smartweed"), 14: ("Helianthus annuus", "соняшник (падалиця)", "Sunflower"),
          15: ("Abutilon theophrasti", "канатник Теофраста", "Velvetleaf")}

ҐРУНТ = {  # продукт: (діючі речовини, рядок значень)
    "Authority Assist": ("sulfentrazone + imazethapyr", "8 9 9 9 9 5 8 9 9 9 6 8 9 7 8 9 9 9"),
    "Authority Elite/Broadaxe XC": ("sulfentrazone + s-metolachlor", "4 8 9 9 9 3 6 9 9 9 4 7 8 1 4 9 9 9"),
    "Authority First/Sonic": ("sulfentrazone + cloransulam-methyl", "8 8 9 9 8 8 8 9 9 9 8 9 7 8 7 9 9 9"),
    "Authority MTZ": ("sulfentrazone + metribuzin", "6 8 9 9 9 7 8 9 9 9 7 8 8 5 6 9 9 9"),
    "Boundary/Tailwind": ("s-metolachlor + metribuzin", "4 7 4 2 9 7 2 9 9 8 9 7 8 4 6 9 9 7"),
    "Canopy DF": ("chlorimuron-ethyl + metribuzin", "8 4 9 7 9 7 9 8 5 5 4 7 8 8 8 6 9 9"),
    "Command": ("clomazone", "6 4 9 9 8 4 2 2 2 2 4 5 8 4 10 2 2 2"),
    "Dual II Magnum/Parallel PCS": ("s-metolachlor", "2 7 2 2 8 2 1 8 8 8 5 3 2 2 2 8 8 8"),
    "Fierce/Fierce EZ": ("flumioxazin + pyroxasulfone", "7 7 8 8 8 7 8 9 9 9 8 7 7 1 8 9 9 9"),
    "Metribuzin (Dimetric/Glory/Tricor)": ("metribuzin", "5 5 8 3 8 7 4 8 8 3 9 8 8 6 8 7 7 2"),
    "Outlook": ("dimethenamid-p", "2 6 2 2 7 2 2 8 8 8 5 3 2 2 2 8 8 8"),
    "Prowl H2O + Metribuzin": ("pendimethalin + metribuzin", "4 2 7 7 9 7 2 9 9 7 9 9 7 4 7 9 9 7"),
    "Pursuit + Dual II Magnum": ("imazethapyr + s-metolachlor", "6 8 8 9 9 4 6 9 4 9 9 - 9 8 8 7 9 9"),
    "Scepter + Dual II Magnum": ("imazaquin + s-metolachlor", "9 8 6 4 9 5 7 9 4 9 9 - 9 8 7 7 9 9"),
    "Valor SX / EZ / Outlank": ("flumioxazin", "2 9 8 8 8 8 6 9 9 8 7 7 6 3 7 9 9 9"),
    "Valor XLT": ("flumioxazin + chlorimuron-ethyl", "9 9 9 9 9 8 9 8 5 9 8 8 9 9 9 9 9 9"),
    "Warrant / Enversa": ("acetochlor", "6 8 6 6 9 6 6 9 9 9 7 6 6 6 7 8 8 8"),
    "Zidua": ("pyroxasulfone", "6 7 7 7 7 6 5 8 8 8 6 6 5 5 8 8 8 8"),
}
ПО = {
    "Basagran": ("bentazone", "9 2 7 6 7 7 7 4 3 2 2 7 9 8 9 2 2 2"),
    "Cadet": ("fluthiacet-methyl", "7 7 5 6 7 7 7 6 7 4 4 7 7 5 10 4 4 4"),
    "Cobra/ Phoenix": ("lactofen", "8 8 7 7 7 7 2 6 6 6 6 6 7 4 4 9 9 9"),
    "FirstRate": ("cloransulam-methyl", "9 2 9 8 4 4 3 8 5 5 1 3 8 9 9 1 4 4"),
    "Pursuit + Ultra Blazer": ("imazethapyr + acifluorfen", "9 8 9 7 8 5 4 4 5 7 2 5 9 7 7 8 9 9"),
    "Raptor + Ultra Blazer": ("imazamox + acifluorfen", "9 9 9 8 8 8 8 6 6 7 2 5 9 9 9 9 9 9"),
    "Reflex/Flexstar": ("fomesafen", "7 8 9 6 4 4 5 7 5 7 7 5 8 7 7 8 8 8"),
    "Resource": ("flumiclorac-pentyl", "7 4 7 6 3 3 7 5 5 5 5 3 4 4 10 4 4 4"),
    "Ultra Blazer": ("acifluorfen", "6 8 9 6 4 4 4 6 6 7 7 5 9 4 4 8 8 8"),
}


def рядки():
    вихід = []
    for таблиця, колонки, сім, строк, стор in ((ҐРУНТ, ҐРУНТ_КОЛ, "Г-ДО", "до сходів (soil-applied, PRE / PPI)", "с. 144 (PDF 146)"),
                                              (ПО, ПО_КОЛ, "Г-ПО", "після сходів (POST)", "с. 146 (PDF 148)")):
        for продукт, (речовини, значення) in таблиця.items():
            зз = значення.split()
            assert len(зз) == 18, (продукт, len(зз))
            for кол, (лат, укр, англ) in колонки.items():
                з = зз[кол - 1]
                if з not in КЛАС:
                    continue
                вихід.append({"сімейство": сім, "обʼєкт_латиною": лат, "обʼєкт_укр": укр, "речовина_англ": речовини,
                              "препарат": продукт, "клас_сили": КЛАС[з],
                              "як_написано": "%s (колонка «%s»)" % (з, англ), "шкала": ШКАЛА, "строк": строк,
                              "джерело": ДЖЕРЕЛО, "сторінка": стор, "url": "",
                              "рік": "2026", "країна": "США (Небраска)",
                              "примітка": "Weed Control: Soybean; оцінки для помірної щільності й сприятливих умов; "
                                          "приватна копія Власника (робота/_джерела_каталогів/Nebraska_EC130_2026)"})
    return вихід


if __name__ == "__main__":
    рр = рядки()
    шлях = os.path.join(os.path.dirname(os.path.abspath(__file__)), "соя", "додаткові_оцінки.csv")
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with io.open(шлях, "w", encoding="utf-8", newline="") as ф:
        п = csv.DictWriter(ф, fieldnames=list(рр[0]), quoting=csv.QUOTE_ALL, lineterminator="\n")
        п.writeheader()
        п.writerows(рр)
    print(len(рр), "рядків →", шлях)
