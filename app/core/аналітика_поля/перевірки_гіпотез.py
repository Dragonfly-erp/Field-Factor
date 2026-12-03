# -*- coding: utf-8 -*-
"""Порівняння господарства, які читає рушій (асоціації, не причини). Лише читання.

Ядро (02.12): лишено ті порівняння, які читає рушій (`pH_усі культури`, `ndvi_урожай_пшениця_2026`, `CL=True/False`,
`пшениця_всередині_року`) і загальні порівняння господарства. За нестачі даних зберігається «чому_немає».
"""
import sys, json, statistics as st, pathlib, math
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import середовище as С
import факти as Ф
out = {}
# 1. Індекс поле-сезонів проти класу pH KCl (ґрунт 2026 — виміряно після; асоціація)
def клас_pH(p): return None if p is None else ("<4,6" if p < 4.6 else "4,6–5,5" if p < 5.6 else "≥5,6")
for назва, фільтр in (("усі культури", lambda r: True), ("пшениця", lambda r: r["культура"] == "Пшениця озима")):
    g = {}
    for r in Ф.РЯДКИ:
        gr = Ф.ҐРУНТ.get(r["поле"])
        if gr and фільтр(r):
            g.setdefault(клас_pH(gr["pH_KCl"]), []).append(r["індекс"])
    out["pH_" + назва] = {k: {"медіана_індексу": round(st.median(v), 3), "поле_сезонів": len(v), "полів": None} for k, v in g.items() if k}
# поля за класом pH: рівень поля (геом.)
g = {}
for f, gr in Ф.ҐРУНТ.items():
    if f in Ф.РІВЕНЬ:
        g.setdefault(клас_pH(gr["pH_KCl"]), []).append(Ф.РІВЕНЬ[f])
out["pH_рівень_поля"] = {k: {"медіана_рівня": round(st.median(v), 3), "полів": len(v)} for k, v in g.items()}
# 2. Пшениця 2026: після ріпаку з імазамоксом 2025 проти без — відхилення від власного рівня поля
рядки = []
for f, d in Ф.ПОЛЯ.items():
    v = d["заг"].get(С.Р) or {}
    if v.get("культура") != "Пшениця озима" or (d["заг"].get(С.Р_1) or {}).get("культура") != "Ріпак озимий":
        continue
    зах = (d["зах"].get(С.Р_1) or {}).get("_події", [])
    if not зах:
        continue
    cl = any("імазамокс" in str(Ф.діючі(e.get("препарат"))[1]) for e in зах)
    і26 = next((x["індекс"] for x in Ф.ІНД[f] if x["рік"] == С.Р and x["індекс"]), None)
    інші = [x["індекс"] for x in Ф.ІНД[f] if x["рік"] != С.Р and x["індекс"]]
    if і26 and len(інші) >= 2:
        рядки.append({"поле": f, "Clearfield": cl, "індекс_" + С.Р: round(і26, 3), "власний_рівень": round(Ф.геом(інші), 3), "відхилення": round(і26 / Ф.геом(інші) - 1, 3)})
out[f"пшениця_{С.Р}_після_ріпаку"] = рядки
for cl in (True, False):
    v = [r["відхилення"] for r in рядки if r["Clearfield"] == cl]
    out[f"CL={cl}"] = {"медіана_відхилення": round(st.median(v), 3) if v else None, "полів": len(v)}
# 3. Супутник → урожай: пшениця 2026, середнє NDVI 1 травня — 20 червня відносно медіани полів
def сер(v, a, b):
    x = [y for d, y in v["ndvi"].items() if a <= d <= b and y > 0.25]
    return st.mean(x) if x else None
п = []
for k, v in Ф.НДВІ.items():
    if v["рік"] == С.РІК and v["культура"] == "Пшениця озима" and v.get("урожай"):
        s = сер(v, С.дата("05-01"), С.дата("06-20"))
        if s:
            п.append((v["поле"], s, v["урожай"]))
if len(п) >= 3:
    мs, му = st.median(x[1] for x in п), st.median(x[2] for x in п)
    xs = [x[1] / мs for x in п]; ys = [x[2] / му for x in п]
    mx, my = st.mean(xs), st.mean(ys)
    b = sum((a - mx) * (c - my) for a, c in zip(xs, ys)) / sum((a - mx) ** 2 for a in xs); a0 = my - b * mx
    r = sum((a - mx) * (c - my) for a, c in zip(xs, ys)) / math.sqrt(sum((a - mx) ** 2 for a in xs) * sum((c - my) ** 2 for c in ys))
    зал = [c - (a0 + b * a) for a, c in zip(xs, ys)]
    out["ndvi_урожай_пшениця_" + С.Р] = {"полів": len(п), "нахил": round(b, 3), "r": round(r, 3), "залишок_sd": round(st.stdev(зал), 3),
        "поля": [{"поле": f, "ndvi_відн": round(s / мs, 3), "урожай_відн": round(u / му, 3), "прогноз_відн": round(a0 + b * s / мs, 3),
                  "прогноз_т_га": round((a0 + b * s / мs) * му, 2), "записано_т_га": u} for f, s, u in п]}
else:
    out["ndvi_урожай_пшениця_" + С.Р] = {"полів": len(п), "поля": [], "чому_немає": f"менше 3 полів пшениці {С.Р} з рядом NDVI і записаним урожаєм" + ("" if Ф.НДВІ else " (супутникового ряду для господарства немає)")}
# 4. Дата збирання пшениці 2026
дати = sorted((d["заг"].get(С.Р) or {}).get("збирання") for d in Ф.ПОЛЯ.values() if (d["заг"].get(С.Р) or {}).get("культура") == "Пшениця озима" and (d["заг"].get(С.Р) or {}).get("збирання"))
out["збирання_пшениці_" + С.Р] = {"медіана": дати[len(дати) // 2], "від": дати[0], "до": дати[-1], "полів": len(дати)} if дати else {"полів": 0, "чому_немає": f"дат збирання пшениці {С.Р} немає"}
# 5. Гербіциди 2025 на полях гороху 2026
out[f"горох_{С.Р}_гербіциди_{С.Р_1}"] = {f: [e.get("препарат") for e in (d["зах"].get(С.Р_1) or {}).get("_події", []) if e.get("клас") == "гербіцид"]
                                   for f, d in Ф.ПОЛЯ.items() if (d["заг"].get(С.Р) or {}).get("культура") == "Горох"}
p = С.ДАНІ / "перевірки_гіпотез.json"
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf8")
print(json.dumps(out, ensure_ascii=False, indent=0)[:6000])

# ── Після рецензії 01.12 ─────────────────────────────────────────────────────
д = {}
# 7. Порівняння ВСЕРЕДИНІ року (кошики між роками — це порівняння років): пшениця, за роками
import collections
def норм_сорт(s):
    s = (s or "").strip()
    return s.replace("РЖТ ", "").strip() or None
for ключ, f_ in (("N", lambda r: r["N"]), ("K", lambda r: r["K"]), ("норма", lambda r: r["норма"] if r["одиниця"] == "кг/га" else None),
                 ("попередник", lambda r: r["попередник"]), ("основний", lambda r: r["основний"]), ("сорт", lambda r: норм_сорт(r["сорт"])),
                 ("посів_до_01.10", lambda r: (r["посів"] or "")[5:10] < "10-01" if r["посів"] and r["посів"][5:7] in ("08", "09", "10", "11") else None)):
    по_року = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in Ф.РЯДКИ:
        if r["культура"] == "Пшениця озима":
            v = f_(r)
            if v is not None:
                по_року[r["рік"]][str(v)].append(round(r["індекс"], 3))
    д[ключ] = {y: {k: {"медіана": round(st.median(v), 3), "n": len(v)} for k, v in g.items()} for y, g in sorted(по_року.items())}
out["пшениця_всередині_року"] = д
p.write_text(json.dumps(out, ensure_ascii=False, indent=1), "utf8")
print(json.dumps(д, ensure_ascii=False)[:3500])
