"""З-5: офіційні польські випробування COBORU (кукурудза) → плоска таблиця для сівби (гібрид × вікно × норма).

Джерело: agroplace-weather · work/agroplace-research/hybrid-evidence/dossiers/51_COBORU_SOURCE_NATIVE_AGGREGATES.json
(зведення джерела по майданчиках, без похідних) і заголовки таблиць `evidence/acquired/coboru_sdoo/PARSED_SDOO.json`.
Значення — як у PDF COBORU (посилання й сторінка в кожному рядку).

Ред. 2 (06.11.2026, сесія В-2) — виправлення помилок розбору досьє. Кожне правило названо в колонці «правило» й
описано нижче з таблицею й сторінкою; рядки, що не є урожаєм зерна, — не в головному файлі, а в
`coboru_кукурудза_вилучено.csv` з причиною. Числа не перераховуються: міняються лише одиниця, вид значення, рік / роки
й вид зведення, коли будова таблиці це доводить. Самі PDF у цій ред. не перечитувались (звірка сторінок — колонка
«звірено_з_PDF: ні»); доказ правил — внутрішні звірки досьє, наведені тут і в ОПИС.md.

П1 · 19_2025_WPDO_5_KUZ.pdf с. 6, табл. 4 «Plon ziarna … lata zbioru 2023–2025» (106 рядків досьє):
    * «роки» [2023, 20252] — виноска «²» злиплась з роком 2025 → роки 2023–2025;
    * значення 96–109 — не dt/ha, а % wz. (відносно стандарту): для колонки 2025 відсоток = значення табл. 2 с. 5
      (dt/ha, той самий гібрид) / 132,5 × 100 з округленням до цілого — звірка друкується (усі збіги ±1);
    * колонку визначає еталон рядка «Wzorzec» (dt/ha): 132,5 — 2025, 140,5 — 2024, 112,1 — 2023,
      136,5 = (132,5 + 140,5) / 2 — середнє 2024–2025, 128,4 = (132,5 + 140,5 + 112,1) / 3 — середнє 2023–2025;
    * значення 14,6–29,0 на тій самій сторінці — не урожай (див. П2).
П2 · не урожай за величиною: «PLON_ZIARNA» зі значенням і еталоном < 50 (на с. 6 19_2025 — 14,6–29,0, яким
    досьє приписало еталон урожаю сусідньої колонки) — у таблицях «Plon ziarna … oraz wilgotność
    ziarna podczas zbioru» (8_2023 с. 12 табл. 9, 8_2024 с. 15 табл. 9, 8_2025 с. 17–18 табл. 10) і на с. 6 19_2025 —
    це вологість зерна під час збирання, % (еталон 20,9–28,6 — вологість стандарту); вилучено.
П3 · не урожай: 11–12 «% wz.» при еталоні 118,2 / 126,6 dt/ha (8_2024 с. 13 табл. 7, с. 15 табл. 9) — номер рядка
    чи кількість дослідів, не відсоток урожаю; вилучено.
П4 · не гібрид: назва — номер рядка («7.», «2022»); вилучено.
П5 · 8_2025_WPDO_8_KUZ.pdf с. 19, табл. 11, рядки «dt/ha · NATIONAL_MEAN» (цілі 96–106 при еталоні 118,3 dt/ha) і
    с. 20 «c.d. Tabela 11 Plon ziarna, % wzorca KRAJ» — цілі ≈ 100 біля еталона 118,3 — % wz., не dt/ha.
П6 · 8_2025_WPDO_8_KUZ.pdf с. 18, «c.d. Tabela 10» — продовження табл. 10 с. 17 (ті самі колонки: урожай по
    місцях dt/ha + вологість): десяткові 109,9–124,4 біля еталона 118,3 dt/ha — dt/ha, як на с. 17; позначку
    «% wz.» досьє взяло із заголовка колонки «KRAJ».
П7 · рік одного сезону з назви таблиці, де він є, а в досьє порожній: 8_2022 с. 12 «Kukurydza na ziarno 2022» → 2022,
    8_2023 с. 10/12 «… 2023» → 2023, 8_2024 с. 13/15 «… 2024» → 2024.
Сторожа: після правил рядок «PLON_ZIARNA» поза 50–200 dt/ha чи 50–150 % wz. — вилучено («поза межами урожаю»).

Запуск: runtime/python.exe -X utf8 -I <цей файл>
"""
import collections, csv, hashlib, json, os, re

FF = r"C:\WORK D\FieldFactor"
HE = FF + r"\робота\_з_репозиторіїв_2026-11-05\agroplace-weather\main\work\agroplace-research\hybrid-evidence"
SRC = HE + r"\dossiers\51_COBORU_SOURCE_NATIVE_AGGREGATES.json"
HERE = os.path.dirname(os.path.abspath(__file__))
d = json.load(open(SRC, encoding="utf-8"))
SHA = hashlib.sha256(open(SRC, "rb").read()).hexdigest()

ROKY_P1 = {132.5: ("2025", "", "MEAN_OF_SITES"), 140.5: ("2024", "", "MEAN_OF_SITES"), 112.1: ("2023", "", "MEAN_OF_SITES"),
           136.5: ("", "2024–2025", "MULTI_YEAR_MEAN"), 128.4: ("", "2023–2025", "MULTI_YEAR_MEAN")}
RIK_P7 = {("8_2022_WPDO_7_KUZ.pdf", 12): "2022", ("8_2023_WPDO_6_KUZ.pdf", 10): "2023", ("8_2023_WPDO_6_KUZ.pdf", 12): "2023",
          ("8_2024_WPDO_5_KUZ.pdf", 13): "2024", ("8_2024_WPDO_5_KUZ.pdf", 15): "2024"}


def файл(a):
    return (a.get("source_document") or "").rsplit("/", 1)[-1]


def рядок(a):
    gi = a.get("genotype_identity") or {}
    роки = a.get("years")
    return {
        "гібрид_COBORU": a.get("official_denomination"), "ідентичність_з_українським": gi.get("status"),
        "кандидати_укр_назв": "; ".join(gi.get("candidate_ua_names") or []), "країна": a.get("country"),
        "система_випробувань": a.get("trial_system"), "воєводство": a.get("region_voivodeship"),
        "рік": "" if a.get("year") is None else str(a.get("year")), "роки": "" if роки is None else str(роки),
        "ознака": a.get("trait"), "значення": a.get("raw_value"),
        "одиниця": a.get("unit"), "вид_значення": a.get("value_kind"), "еталон": a.get("reference_value"),
        "еталон_що": a.get("reference_label"), "вид_зведення": a.get("aggregate_kind"),
        "джерело_pdf": a.get("source_document"), "сторінка": a.get("source_page"), "таблиця": a.get("source_table") or "",
        "sha256_досьє": SHA[:16], "правило": "", "було_в_досьє": "", "звірено_з_PDF": "ні"}


def змінити(р, правило, **нове):
    було = {к: р[к] for к in нове if str(р[к]) != str(нове[к])}
    р.update(нове)
    р["правило"] = (р["правило"] + "; " if р["правило"] else "") + правило
    if було:
        р["було_в_досьє"] = ((р["було_в_досьє"] + "; ") if р["було_в_досьє"] else "") + ", ".join(
            "%s=%s" % (к, в) for к, в in було.items())


rows, out = [], []
for a in d["aggregates"]:
    р, ф, с, v, е = рядок(a), файл(a), a.get("source_page"), float(a.get("raw_value")), float(a.get("reference_value") or 0)
    if re.fullmatch(r"\d+\.?", (р["гібрид_COBORU"] or "").strip()):
        out.append(dict(р, правило="П4", причина="назва — номер рядка таблиці, не гібрид")); continue
    if р["ознака"] == "PLON_ZIARNA" and v < 50 and (е < 50 or (ф == "19_2025_WPDO_5_KUZ.pdf" and с == 6)):
        out.append(dict(р, правило="П2", причина="не урожай: значення й еталон < 50 — вологість зерна під час "
                                                 "збирання, % (таблиця «Plon ziarna … oraz wilgotność ziarna»)")); continue
    if р["ознака"] == "PLON_ZIARNA" and v < 50 and v == int(v) and е >= 100:
        out.append(dict(р, правило="П3", причина="не урожай: %g «%s» при еталоні %g dt/ha — номер рядка чи кількість "
                                                 "дослідів" % (v, р["одиниця"], е))); continue
    if ф == "19_2025_WPDO_5_KUZ.pdf" and с == 6:
        рік, роки, вид = ROKY_P1[е]
        змінити(р, "П1", рік=рік, роки=роки or "", одиниця="% wz.", вид_значення="RELATIVE_TO_STANDARD", вид_зведення=вид)
    if ф == "8_2025_WPDO_8_KUZ.pdf" and с in (19, 20) and р["вид_зведення"] == "NATIONAL_MEAN" and v == int(v) and е > 110:
        змінити(р, "П5", одиниця="% wz.", вид_значення="RELATIVE_TO_STANDARD")
    if ф == "8_2025_WPDO_8_KUZ.pdf" and с == 18 and р["одиниця"] == "% wz." and v != int(v) and е > 110:
        змінити(р, "П6", одиниця="dt/ha", вид_значення="ABSOLUTE")
    if (ф, с) in RIK_P7 and not р["рік"] and not р["роки"]:
        змінити(р, "П7", рік=RIK_P7[(ф, с)])
    межі = (50, 200) if р["одиниця"] == "dt/ha" else (50, 150)
    if р["ознака"] == "PLON_ZIARNA" and not (межі[0] <= v <= межі[1]):
        out.append(dict(р, причина="поза межами урожаю %s–%s %s" % (межі[0], межі[1], р["одиниця"]))); continue
    rows.append(р)

# Звірка П1: колонка 2025 табл. 4 (%) проти табл. 2 с. 5 (dt/ha) того самого гібрида.
абс = {a["official_denomination"]: float(a["raw_value"]) for a in d["aggregates"]
       if файл(a) == "19_2025_WPDO_5_KUZ.pdf" and a.get("source_page") == 5}
звірка = [(р["гібрид_COBORU"], float(р["значення"]), round(абс[р["гібрид_COBORU"]] / 132.5 * 100, 1)) for р in rows
          if р["правило"].startswith("П1") and р["рік"] == "2025" and р["гібрид_COBORU"] in абс]
збіг = sum(1 for _, в, о in звірка if abs(в - о) <= 1.0)
print("П1 звірка 2025: %d з %d у межах ±1 %%" % (збіг, len(звірка)), [з for з in звірка if abs(з[1] - з[2]) > 1.0])

поля = list(rows[0])
with open(os.path.join(HERE, "coboru_кукурудза.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=поля); w.writeheader(); w.writerows(rows)
with open(os.path.join(HERE, "coboru_кукурудза_вилучено.csv"), "w", encoding="utf-8", newline="") as h:
    w = csv.DictWriter(h, fieldnames=поля + ["причина"]); w.writeheader(); w.writerows(out)
print("лишилось:", len(rows), "вилучено:", len(out), dict(collections.Counter(р["правило"] for р in out)))
print("виправлено:", dict(collections.Counter(р["правило"] for р in rows if р["правило"])))
print("одиниці:", dict(collections.Counter(р["одиниця"] for р in rows)), "гібридів:", len({р["гібрид_COBORU"] for р in rows}))
print("роки:", sorted({р["рік"] or р["роки"] or "—" for р in rows}))
