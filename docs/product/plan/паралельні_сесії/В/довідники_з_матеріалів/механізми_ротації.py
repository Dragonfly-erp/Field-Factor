"""З-5: шість механізмів ротації (Doc06, погоджено Власником 31.08.2026) → таблиця «механізм × культура → звʼязок».

Джерело: agroplace-weather · lib/product/rotation/v1/adapter/doc06RelationManifests.v1.json (дослівний витяг Doc06,
SHA-256 документа — у полі source.documentSha256). Значення не тлумачаться: код звʼязку — як у маніфесті.
Запуск: runtime/python.exe -X utf8 -I <цей файл>
"""
import csv, hashlib, json, os

FF = r"C:\WORK D\FieldFactor"
SRC = FF + r"\робота\_з_репозиторіїв_2026-11-05\agroplace-weather\main\lib\product\rotation\v1\adapter\doc06RelationManifests.v1.json"
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(SRC, encoding="utf-8"))
SHA = hashlib.sha256(open(SRC, "rb").read()).hexdigest()

MECH = {"RMECH-005": ("Офіобольозна коренева гниль (take-all)", "Gaeumannomyces tritici"),
        "RMECH-006": ("Фузаріоз колоса (FHB)", "Fusarium graminearum та ін."),
        "RMECH-007": ("Кила капустяних", "Plasmodiophora brassicae"),
        "RMECH-008": ("Фомоз (blackleg)", "Leptosphaeria maculans"),
        "RMECH-009": ("Склеротиніоз (біла гниль)", "Sclerotinia sclerotiorum"),
        "RMECH-010": ("Кореневі гнилі гороху", "Aphanomyces euteiches, Fusarium spp. та ін.")}
CROP = {"winter_wheat": "Пшениця озима", "winter_rapeseed": "Ріпак озимий", "field_pea": "Горох", "maize": "Кукурудза",
        "sunflower": "Соняшник", "soybean": "Соя", "spring_barley": "Ячмінь ярий", "perennial_forages": "Багаторічні трави",
        "rye": "Жито", "dry_bean": "Квасоля", "triticale": "Тритикале", "oat": "Овес", "pea": "Горох",
        "all_other_resolved_planning/history_crops": "усі інші культури плану й історії",
        "volunteer_rapeseed": "падалиця ріпаку", "wild_mustard_related_brassica_weeds": "капустяні бурʼяни (гірчиця польова та ін.)",
        "named_required_hosts": "(покриття названих господарів)"}
REL = {"ACCEPTED_HOST": "господар", "ACCEPTED_BREAK": "розрив", "ACCEPTED_LOCAL_BREAK": "розрив (локально прийнятий)",
       "UNRESOLVED": "не вирішено", "ACCEPTED_RISK_PREDECESSOR": "попередник ризику (господар)", "ACCEPTED_BREAK_CLASSIFICATION": "розрив (за класифікацією)",
       "ACCEPTED_BREAK_WITH_SCOPE": "розрив (з обмеженням обсягу)", "COMPLETE": "покриття повне",
       "ACCEPTED_NON_RAPESEED_BREAK_YEAR": "розрив (рік без ріпаку)",
       "ACCEPTED_NON_RAPESEED_YEAR_ONLY": "лише рік без ріпаку (не повний розрив)", "ACCEPTED": "господар (прийнято)",
       "ACCEPTED_APHANOMYCES_BREAK": "розрив для Aphanomyces"}
FOUR = {"Пшениця озима", "Ріпак озимий", "Горох", "Кукурудза"}

rows = []
for mid, man in d["coverageManifests"].items():
    p = man["parsed"]
    sec = man["provenance"]["section"]
    rel = {}
    for k, v in p.items():
        if isinstance(v, dict) and k != "relation_only":  # покриття за історією культур господарства
            rel.update(v)
    rel_only = p.get("relation_only", {}) or {}
    for c, v in list(rel.items()) + [(c, v) for c, v in rel_only.items() if c not in rel]:
        rows.append({"механізм": mid, "хвороба": MECH.get(mid, ("", ""))[0], "збудник": MECH.get(mid, ("", ""))[1],
                     "культура": CROP.get(c, c), "звʼязок": REL.get(v, v), "код_звʼязку_джерела": v,
                     "лише_звʼязок": "так" if c in rel_only and c not in rel else "",
                     "у_плані_4_культур": "так" if CROP.get(c, c) in FOUR else "",
                     "джерело": f"Doc06 ROTATION_CROP_HISTORY_AND_CAUSAL_RELATION_MODEL_2026-08-31 · {sec}",
                     "sha256_документа": man["provenance"]["documentSha256"][:16]})
with open(os.path.join(HERE, "механізми_ротації_6.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

# бурʼяни-господарі для кили й фомозу (зелений міст)
wr = [{"бурʼян_джерела": r["hostEntity"], "кила_RMECH-007": r.get("clubrootR007", ""),
       "фомоз_RMECH-008": r.get("blacklegR008", ""), "підстава": r.get("authority", ""),
       "рядок_Doc06": r.get("line", "")} for r in d["weedHostMatrix"]]
with open(os.path.join(HERE, "механізми_ротації_бурʼяни_господарі.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(wr[0])); w.writeheader(); w.writerows(wr)
print(len(rows), "звʼязків;", len(wr), "бурʼянів-господарів; sha маніфесту", SHA[:16])
