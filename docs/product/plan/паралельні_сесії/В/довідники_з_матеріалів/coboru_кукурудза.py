"""З-5: офіційні польські випробування COBORU (кукурудза) → плоска таблиця для сесії С (гібрид × вікно × норма).

Джерело: agroplace-weather · work/agroplace-research/hybrid-evidence/dossiers/51_COBORU_SOURCE_NATIVE_AGGREGATES.json
(зведення джерела по майданчиках, без похідних). Значення — як у PDF COBORU (посилання в кожному рядку).
Запуск: runtime/python.exe -X utf8 -I <цей файл>
"""
import collections, csv, hashlib, json, os

FF = r"C:\WORK D\FieldFactor"
SRC = FF + r"\робота\_з_репозиторіїв_2026-11-05\agroplace-weather\main\work\agroplace-research\hybrid-evidence\dossiers\51_COBORU_SOURCE_NATIVE_AGGREGATES.json"
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(SRC, encoding="utf-8"))
SHA = hashlib.sha256(open(SRC, "rb").read()).hexdigest()
rows = []
for a in d["aggregates"]:
    gi = a.get("genotype_identity") or {}
    rows.append({
        "гібрид_COBORU": a.get("official_denomination"), "ідентичність_з_українським": gi.get("status"),
        "кандидати_укр_назв": "; ".join(gi.get("candidate_ua_names") or []), "країна": a.get("country"),
        "система_випробувань": a.get("trial_system"), "воєводство": a.get("region_voivodeship"),
        "рік": a.get("year"), "роки": a.get("years"), "ознака": a.get("trait"), "значення": a.get("raw_value"),
        "одиниця": a.get("unit"), "вид_значення": a.get("value_kind"), "еталон": a.get("reference_value"),
        "еталон_що": a.get("reference_label"), "вид_зведення": a.get("aggregate_kind"),
        "джерело_pdf": a.get("source_document"), "сторінка": a.get("source_page"),
        "sha256_досьє": SHA[:16]})
with open(os.path.join(HERE, "coboru_кукурудза.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print(len(rows), collections.Counter(r["ознака"] for r in rows), collections.Counter(r["ідентичність_з_українським"] for r in rows))
print("гібридів:", len({r["гібрид_COBORU"] for r in rows}), "роки:", sorted({str(r["рік"]) for r in rows}))
