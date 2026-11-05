"""З-3: інсектициди гороху Terres Inovia 2024 — лише реєстрація й дози у Франції (без оцінок сили дії).

Вхід: робота/_джерела_каталогів/Terres_Inovia_горох_2026-11-05/витяг_тексту.txt (pdf.js, Chrome Власника 05.11;
SHA-256 оригіналу ccbe5c98…). Колонка шкідника — за горизонтальною позицією дози (легенда в шапці витягу).
Вихід: реєстрація_інсектицидів_terres_inovia_2024.csv — довідка для ключів етикеток, НЕ ефективність (DEC-128 п. 2).
"""
import csv, os, re

FF = r"C:\WORK D\FieldFactor"
SRC = FF + r"\робота\_джерела_каталогів\Terres_Inovia_горох_2026-11-05\витяг_тексту.txt"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "реєстрація_інсектицидів_terres_inovia_2024.csv")
COLS = [(419, "Thrips", "трипси", "Kakothrips pisivorus, Thrips spp."),
        (462, "Sitone", "бульбочкові довгоносики", "Sitona lineatus"),
        (504, "Bruche", "горохова зерноїдка", "Bruchus pisorum"),
        (545, "Puceron vert", "горохова (зелена) попелиця", "Acyrthosiphon pisum"),
        (586, "Tordeuse", "горохова плодожерка", "Cydia nigricana"),
        (628, "Noctuelle défoliatrice", "листогризучі совки", "Noctuidae"),
        (668, "Cécidomyie", "горохова галиця", "Contarinia pisi")]
rows = []
for line in open(SRC, encoding="utf-8"):
    parts = [p.strip() for p in line.split(" · ")]
    if len(parts) < 5 or not re.match(r"^\d", parts[4]):
        continue
    product, substance, irac, unit, cells = parts[0], parts[1], parts[2], parts[3], parts[4]
    note = " · ".join(parts[5:])
    for cell in cells.split("¦"):
        m = re.match(r"\s*(\d+):(.+)", cell)
        if not m:
            continue
        x, val = int(m.group(1)), m.group(2).strip()
        if x > 700:
            continue
        col = min(COLS, key=lambda c: abs(c[0] - x))
        rows.append({"препарат_Франція": product, "речовина": substance, "irac": irac, "шкідник_джерела": col[1],
                     "шкідник_укр": col[2], "лат": col[3], "доза": val, "одиниця": unit, "примітка": note,
                     "що_це": "реєстрація у Франції (доза homologuée), не оцінка сили дії",
                     "джерело": "Terres Inovia · Insecticides utilisables contre les principaux ravageurs du pois, 2024",
                     "url": "https://www.terresinovia.fr/sites/default/files/document_library/20126/131655/131731/156914/tableau-insecticides-pois2024.pdf"})
with open(OUT, "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0]), quoting=csv.QUOTE_ALL); w.writeheader(); w.writerows(rows)
print(len(rows), "рядків реєстрації")
