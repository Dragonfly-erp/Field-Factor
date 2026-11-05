"""З-5: пороги 4 культур з робочої книги Власника «Main diseases and pests» (05.03.2026) у форматі
`пакети_даних/захист_ріпаку/пороги.csv` + семантика з THRESHOLD_EVIDENCE_REGISTER.yaml (constellation).

Нічого не домислює: текст порогу — дослівно з клітинки книги; числа й фази BBCH не виділяються (це робить
укладач книги культури з першоджерелом). Запуск: runtime/python.exe -X utf8 -I <цей файл>
"""
import csv, glob, hashlib, os, re
import openpyxl

FF = r"C:\WORK D\FieldFactor"
BASE = FF + r"\робота\_з_репозиторіїв_2026-11-05\agroplace-constellation-research\main\research"
SRC = glob.glob(BASE + r"\owner_scope_sources\sha256\*\2026.03.05 Main diseases and pests.xlsx")[0]
YML = BASE + r"\knowledge_coverage\THRESHOLD_EVIDENCE_REGISTER.yaml"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "пороги_4_культур_з_книги_Власника.csv")
CROPS = {"Пшениця": "Пшениця озима", "Ріпак": "Ріпак озимий", "Горох": "Горох", "Кукурудза": "Кукурудза"}
SHA = hashlib.sha256(open(SRC, "rb").read()).hexdigest()

# семантика з реєстру порогів: (аркуш, рядок) -> (threshold_id, теги)
sem = {}
txt = open(YML, encoding="utf-8").read()
for block in re.split(r"\n- threshold_id: ", txt)[1:]:
    tid = block.split("\n", 1)[0].strip()
    sh = re.search(r"\n  source_sheet: (\S+)", block)
    rw = re.search(r"\n  source_row_excel_1_based: (\d+)", block)
    tags = re.search(r"\n  source_native_semantic_tags:\n((?:  - \S+\n)+)", block)
    st = re.search(r"\n  threshold_type_classification_status: (\S+)", block)
    if sh and rw:
        sem[(sh.group(1), int(rw.group(1)))] = (
            tid, ",".join(t.strip()[2:] for t in tags.group(1).splitlines()) if tags else "",
            st.group(1) if st else "")

wb = openpyxl.load_workbook(SRC, read_only=True, data_only=True)
out = []
for sheet, col_obj, col_thr in (("Хвороби", "Хвороба", "Економічний поріг шкодочинності"),
                                ("Шкідники", "Шкідник", "Економічний поріг шкодочинності"),
                                ("ЕТ", "Шкідник", "Поріг дії (ET - Action Threshold)")):
    ws = wb[sheet]
    hdr = None
    for i, r in enumerate(ws.iter_rows(values_only=True), 1):
        cells = [("" if c is None else str(c).strip()) for c in r]
        nz = [c for c in cells if c]
        if nz and nz[0] == "Культура":
            hdr = {c: j for j, c in enumerate(cells) if c}; continue
        if not hdr or not nz or nz[0] not in CROPS:
            continue
        g = lambda name: cells[hdr[name]] if name in hdr and hdr[name] < len(cells) else ""
        thr = g(col_thr)
        if not thr:
            continue
        tid, tags, status = sem.get((sheet, i), ("", "", ""))
        out.append({
            "ід_потреби": "", "об_єкт": g(col_obj), "лат": g("Латинська назва"), "культура": CROPS[nz[0]],
            "фаза_bbch": "", "метод_обстеження": "", "поріг": thr, "числа": "",
            "умова": g("Прагматика (EIL та особливості)") or g("Умови розвитку та поширення"),
            "джерело": "Робоча книга Власника «2026.03.05 Main diseases and pests.xlsx», аркуш «%s», рядок %d" % (sheet, i),
            "url": "", "рік_джерела": "2026", "країна": "підхід США / Канади (за книгою)",
            "застосовність": "книга Власника — не верифіковано першоджерелом",
            "threshold_id_реєстру": tid, "семантика_реєстру": tags, "статус_класифікації_реєстру": status,
            "sha256_книги": SHA[:16],
        })

with open(OUT, "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=list(out[0]), quoting=csv.QUOTE_ALL)
    w.writeheader(); w.writerows(out)
import collections
print(len(out), collections.Counter(o["культура"] for o in out), "з threshold_id:", sum(1 for o in out if o["threshold_id_реєстру"]))
