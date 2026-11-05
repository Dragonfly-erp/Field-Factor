"""З-5: звірка основних обʼєктів 4 культур з робочою книгою Власника «Main diseases and pests» (05.03.2026)."""
import csv, glob, hashlib, os, re
import openpyxl

FF = r"C:\WORK D\FieldFactor"
SRC = glob.glob(FF + r"\робота\_з_репозиторіїв_2026-11-05\agroplace-constellation-research\main\research\owner_scope_sources\sha256\*\2026.03.05 Main diseases and pests.xlsx")[0]
OUT = FF + r"\docs\product\plan\паралельні_сесії\В\довідники_з_матеріалів"
OUTP = FF + r"\docs\product\plan\паралельні_сесії\В\книга_гороху"
os.makedirs(OUT, exist_ok=True); os.makedirs(OUTP, exist_ok=True)
SHA = hashlib.sha256(open(SRC, "rb").read()).hexdigest()

CROPS = {"Пшениця": "Пшениця озима", "Ріпак": "Ріпак озимий", "Горох": "Горох", "Кукурудза": "Кукурудза"}
wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)


def rows(ws):
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        cells = [str(c).strip() for c in r if c is not None and str(c).strip()]
        yield i, cells


def norm(s):
    s = (s or "").lower().replace("ё", "е")
    s = re.sub(r"\(.*?\)", "", s)
    s = re.sub(r"\b(f\. ?sp\.|pv\.|var\.)\s*\S+", "", s)
    return re.sub(r"\s+", " ", s).strip(" .,")


def latins(s):
    """'Fusarium spp., Gibberella zeae' -> ['fusarium spp', 'gibberella zeae']"""
    out = []
    for p in re.split(r"[,;/]| та | and ", s or ""):
        p = norm(p)
        if p:
            out.append(p)
    return out


# --- 1. рядки книги: аркуші «Хвороби», «Шкідники» (опис + ЕП), «ЕТ» (поріг дії), аркуш культури (рівень)
book = {}  # (crop, latin_key) -> dict


def key(crop, lat):
    ls = latins(lat)
    return (crop, ls[0] if ls else norm(lat))


for sheet, typ in (("Хвороби", "хвороба"), ("Шкідники", "шкідник")):
    ws = wb[sheet]
    hdr = None
    for i, c in rows(ws):
        if c and c[0] == "Культура":
            hdr = c; continue
        if hdr and c and c[0] in CROPS:
            rec = dict(zip(hdr, c))
            lat = rec.get("Латинська назва", "")
            k = key(CROPS[c[0]], lat)
            book[k] = {"культура": CROPS[c[0]], "тип": typ, "укр": rec.get("Хвороба") or rec.get("Шкідник"),
                       "лат": lat, "англ": rec.get("Англійська назва", ""),
                       "поріг_книги": rec.get("Економічний поріг шкодочинності", ""),
                       "аркуш": f"{sheet}!{i}", "рівень": "", "поріг_дії_ET": "", "рядок_ET": ""}

# аркуш «ЕТ»: культура | шкідник | поріг дії | прагматика (без латини — зводимо за укр. назвою)
ws = wb["ЕТ"]
et = []
for i, c in rows(ws):
    if len(c) >= 3 and c[0] in CROPS:
        et.append((CROPS[c[0]], c[1], c[2], i))

# аркуш культури: рівень (🔴/🟡/🟢) за класифікацією «Підхід США/Канади»
LEVEL = {"🔴": "критичний", "🟡": "середній", "🟢": "низький"}
for wsname, crop in CROPS.items():
    ws = wb[wsname]
    typ, lev = None, None
    for i, c in rows(ws):
        line = " ".join(c)
        if "Класифікація хвороб" in line: typ = "хвороба"
        if "Класифікація шкідників" in line: typ = "шкідник"
        for sym, name in LEVEL.items():
            if line.startswith(sym): lev = name
        if len(c) >= 4 and c[0] != "Англійська назва" and typ and lev and not line.startswith(("🔴", "🟡", "🟢")):
            eng, ukr, lat, why = c[0], c[1], c[2], c[3]
            k = key(crop, lat)
            if k in book:
                book[k]["рівень"] = lev
                book[k]["аркуш_рівня"] = f"{wsname}!{i}"
            else:
                book[k] = {"культура": crop, "тип": typ, "укр": ukr, "лат": lat, "англ": eng, "поріг_книги": "",
                           "аркуш": "", "рівень": lev, "аркуш_рівня": f"{wsname}!{i}", "поріг_дії_ET": "", "рядок_ET": ""}

# ET → за першим словом укр. назви
for crop, name, thr, i in et:
    stem = norm(name).split()[0][:6]
    for k, b in book.items():
        if b["культура"] == crop and b["тип"] == "шкідник" and norm(b["укр"]).startswith(stem):
            b["поріг_дії_ET"] = thr; b["рядок_ET"] = f"ЕТ!{i}"; break
    else:
        book[(crop, "ET:" + name)] = {"культура": crop, "тип": "шкідник", "укр": name, "лат": "", "англ": "",
                                      "поріг_книги": "", "аркуш": "", "рівень": "", "поріг_дії_ET": thr,
                                      "рядок_ET": f"ЕТ!{i}"}

# --- 2. канон EPPO і чинні основні обʼєкти
canon = list(csv.DictReader(open(FF + r"\пакети_даних\шкодочинні_обʼєкти\обʼєкти.csv", encoding="utf-8")))
by_lat = {}
for r in canon:
    for f in ("name_latin", "old_name_latin"):
        ls = latins(r.get(f))
        if len(ls) == 1:
            by_lat.setdefault(ls[0], r)
for r in canon:  # складені записи канону («A, B») — лише як цілий рядок, не за частинами
    for f in ("name_latin", "old_name_latin"):
        ls = latins(r.get(f))
        if len(ls) > 1:
            by_lat.setdefault(" + ".join(ls), r)
main = list(csv.DictReader(open(FF + r"\пакети_даних\захист_ріпаку\основні_обʼєкти.csv", encoding="utf-8")))


def canon_for(lat):
    ls = latins(lat)
    if " + ".join(ls) in by_lat: return by_lat[" + ".join(ls)]
    for l in ls:
        if l in by_lat: return by_lat[l]
    for l in ls:
        w = l.split()
        if len(w) == 1 or w[-1] in ("spp", "sp"):  # у книзі вказано лише рід / родину
            for cand in (w[0], w[0] + " spp", w[0] + " sp"):
                if cand in by_lat: return by_lat[cand]
    return None


def main_for(crop, lat, ukr):
    for r in main:
        if r["культура"] != crop: continue
        if set(latins(r["лат"])) & set(latins(lat)):
            return r, "латина"
    for r in main:
        if r["культура"] != crop: continue
        cr = canon_for(r["лат"]); cb = canon_for(lat)
        if cr and cb and cr["uuid"] == cb["uuid"]:
            return r, "канон (синонім)"
    for r in main:
        if r["культура"] == crop and norm(r["укр"])[:7] == norm(ukr)[:7]:
            return r, "українська назва"
    return None, ""


out = []
for b in sorted(book.values(), key=lambda b: (b["культура"], b["тип"], b["укр"])):
    m, how = main_for(b["культура"], b["лат"], b["укр"])
    c = canon_for(b["лат"])
    out.append({
        "культура": b["культура"], "тип": b["тип"], "укр_книги": b["укр"], "лат_книги": b["лат"],
        "рівень_книги": b["рівень"], "поріг_книги": b["поріг_книги"], "поріг_дії_ET": b["поріг_дії_ET"],
        "у_основних_обʼєктах": "так" if m else "ні",
        "зведено_як": how, "укр_основних": m["укр"] if m else "", "лат_основних": m["лат"] if m else "",
        "eppo_канону": c["eppo_code"] if c else "", "укр_канону": c["name_ua"] if c else "",
        "місце_в_книзі": "; ".join(x for x in (b.get("аркуш"), b.get("аркуш_рівня"), b.get("рядок_ET")) if x),
    })
# обʼєкти основних, яких немає в книзі
seen = {(o["культура"], o["лат_основних"]) for o in out if o["лат_основних"]}
for r in main:
    if r["культура"] in CROPS.values() and (r["культура"], r["лат"]) not in seen:
        c = canon_for(r["лат"])
        out.append({"культура": r["культура"], "тип": r["тип"], "укр_книги": "", "лат_книги": "", "рівень_книги": "",
                    "поріг_книги": "", "поріг_дії_ET": "", "у_основних_обʼєктах": "так (немає в книзі)",
                    "зведено_як": "", "укр_основних": r["укр"], "лат_основних": r["лат"],
                    "eppo_канону": c["eppo_code"] if c else "", "укр_канону": c["name_ua"] if c else "",
                    "місце_в_книзі": ""})

f = os.path.join(OUT, "звірка_основних_обʼєктів_4_культур.csv")
with open(f, "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)

# --- 3. рядки гороху у форматі основні_обʼєкти.csv (культура,тип,категорія,укр,лат,код,родина)
pea = []
for o in out:
    if o["культура"] != "Горох" or not o["лат_книги"]: continue
    c = canon_for(o["лат_книги"])
    pea.append({"культура": "Горох", "тип": o["тип"], "категорія": o["рівень_книги"], "укр": o["укр_книги"],
                "лат": o["лат_книги"], "код": c["eppo_code"] if c else "", "родина": c["family"] if c else "",
                "eppo_з_канону": "так" if c else "ні — немає в каноні", "джерело": "робоча книга Власника 2026.03.05 «Main diseases and pests» · " + o["місце_в_книзі"]})
with open(os.path.join(OUTP, "основні_обʼєкти_горох.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(pea[0])); w.writeheader(); w.writerows(pea)

import collections
cnt = collections.Counter((o["культура"], o["у_основних_обʼєктах"]) for o in out)
print("SHA", SHA)
for k in sorted(cnt): print(k, cnt[k])
print("pea rows", len(pea), "with eppo", sum(1 for p in pea if p["код"]))
