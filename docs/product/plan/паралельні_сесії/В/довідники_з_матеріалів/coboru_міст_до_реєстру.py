"""З-5 × З-6: міст «гібрид COBORU (Польща) → запис Держреєстру сортів України 16.10.2026» за назвою мовою заявника.

Збіг лише точний після нормалізації регістру, пробілів і дефісів (без нечіткого пошуку): міст — кандидат ідентичності,
не доказ того самого генотипу (у досьє COBORU всі рядки мають статус HOLD). Ред. 2 (06.11, В-2): читає виправлений
`coboru_кукурудза.csv` (правила П1–П7 у `coboru_кукурудза.py`) — «гібриди» з номером рядка замість назви й рядки, що не
є урожаєм зерна, у міст не входять. Запуск: runtime/python.exe -X utf8 -I <файл>
"""
import collections, csv, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "..", "сорти_2026", "реєстр_кукурудза.csv")
COB = os.path.join(HERE, "coboru_кукурудза.csv")


def n(s):
    return re.sub(r"[\s\-‐–_.]+", "", (s or "").lower())


reg = {}
for r in csv.DictReader(open(REG, encoding="utf-8")):
    for k in (r.get("назва_мовою_заявника"), r.get("назва")):
        if k:
            reg.setdefault(n(k), r)
rows = list(csv.DictReader(open(COB, encoding="utf-8")))
out, seen = [], set()
for h in sorted({r["гібрид_COBORU"] for r in rows}):
    m = reg.get(n(h))
    obs = [r for r in rows if r["гібрид_COBORU"] == h]
    out.append({"гібрид_COBORU": h, "у_реєстрі_України": "так" if m else "ні",
                "назва_реєстру": m["назва"] if m else "", "рік_реєстрації": m["рік_реєстрації"] if m else "",
                "Лісостеп": m["Лісостеп"] if m else "", "група_стиглості": m["група_стиглості"] if m else "",
                "заявник": m["заявник"] if m else "", "спостережень_COBORU": len(obs),
                "статус_мосту": "кандидат за точною назвою (не доказ генотипу)" if m else ""})
with open(os.path.join(HERE, "coboru_міст_до_реєстру.csv"), "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
c = collections.Counter(o["у_реєстрі_України"] for o in out)
print("гібридів COBORU:", len(out), dict(c), "з них придатні Лісостепу:",
      sum(1 for o in out if o["Лісостеп"] == "так"))
