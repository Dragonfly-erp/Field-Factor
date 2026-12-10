# -*- coding: utf-8 -*-
"""Живлення програми проти книги SWAT Власника (етап В2.2 цілі 23.11). Власна перевірка виконавця, не приймання.

Книга лише читається (openpyxl, data_only) і ніколи не зберігається. Шлях — `FF_КНИГА_SWAT` або типовий нижче.

    runtime/python.exe -X utf8 -B перевірки/живлення_книги_звірка.py            # звірка: (1) сталі довідника = іменовані клітинки
                                                                               # книги; (2) кожен заповнений рядок аркушів полів
                                                                               # книги = кешоване значення книги
    runtime/python.exe -X utf8 -B перевірки/живлення_книги_звірка.py --витяг    # переписати довідник програми з книги
    runtime/python.exe -X utf8 -B перевірки/живлення_книги_звірка.py --excel    # перерахувати сітку входів самим Excel
                                                                               # (книга відкривається лише для читання, без
                                                                               # макросів, не зберігається) → фікстура тесту

Без книги — «не запущено» (у загальному запуску — `нема_входу`). Фікстура `--excel` містить лише синтетичні входи (сітка),
не дані господарства; тест `test_живлення_книги.py` звіряє з нею модуль без книги.
"""
from __future__ import annotations

import json
import os
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
КОРІНЬ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))

КНИГА = Path(os.environ.get("FF_КНИГА_SWAT") or r"C:/WORK D/99_Особисте/Золота нива/04_Агрохімія_3_відбір/Excel SWAT.xlsm")
ДОВІДНИК = КОРІНЬ / "app" / "core" / "довідники" / "живлення_книги.json"
ФІКСТУРА = КОРІНЬ / "перевірки" / "дані" / "живлення_книги_excel.json"

СКАЛЯРИ = ("b_target", "b_trigger", "build_years", "cu_min", "f_CaO_in_CaCO3", "f_as_N", "f_as_S", "f_boric_B", "f_cuso4_Cu",
           "f_feso4_Fe", "f_kcl_K", "f_lime_CaCO3", "f_map_N", "f_map_P", "f_mgso4_MgO", "f_mnso4_Mn", "f_urea_N", "f_znso4_Zn",
           "fe_rate", "fe_trigger", "k2o_f", "k2o_min", "k_high", "k_norm", "lime_depth", "lime_max", "lime_min", "lime_round",
           "mg_sat_min", "mgo_cap", "mgo_f", "mgo_min", "micro_depth", "mn_cu", "mn_min", "mn_zn", "n_min", "om_cap", "p_cu",
           "p_mn", "p_zn", "s_min_kg", "s_target", "s_trigger", "soil_f", "zn_cu", "zn_min", "nh4_default", "p_olsen_bray", "swat_guard",
           # правки книги 06.12 (торф, глибини, магнієвий меліорант, склад меліоранту) і 08.12 (мідь, цинк, марганець, меліорант)
           "peat_on", "peat_om", "bd_n_all", "n_depth", "p_depth", "k_depth", "mg_depth", "s_depth", "peat_p_zn", "peat_zn_ph",
           "peat_h_thr", "peat_k_lo", "peat_k_hi", "peat_k_eh", "peat_k_buf", "peat_mg_lo", "dolo_nv", "dolo_mgo", "dolo_mineral",
           "lime_nv", "new_rules_on", "cu_low", "cu_dose", "mel_h", "mel_k", "zn_low", "zn_dose", "mn_low", "mn_dose")
СТОВПЦІ = ("cond_names", "om_credit", "om_credit_P", "om_credit_S", "p_cond_mult", "cat_CEC", "cat_NK", "cat_NMg", "cat_Ksat",
           "cat_MgK", "cat_Hthr", "cat_Cathr")
ТАБЛИЦІ = ("crops", "p_tbl", "steps", "p_cec_tbl", "lime_nv_tbl")
# сталі, вписані в самі формули аркуша (не іменовані клітинки) — з адресою формули
У_ФОРМУЛАХ = {
    "P_у_P2O5": (2.29, "аркуш поля, Rec P2O5: × 2.29"),
    "K_експонента_a": (5, "аркуш поля, Rec K2O: EXP(5 − 0.014 × K)"),
    "K_експонента_b": (0.014, "аркуш поля, Rec K2O: EXP(5 − 0.014 × K)"),
    "K_множник": (1.12, "аркуш поля, Rec K2O: × 1.12"),
    "K_приріст_на_т": (3.6, "аркуш поля, Rec K2O: (Yield plan − Yield reg) × 3.6"),
    "K_культура_основа": ("corn", "аркуш поля, Rec K2O: VLOOKUP(\"corn\", crops, 8)"),
    "вапно_г_CaCO3_на_мекв": (0.5, "аркуш поля, RECOM CaCO3: × 0.5"),
    "вапно_Ca_у_CaCO3": (0.40043, "аркуш поля, RECOM CaCO3: / 0.40043"),
    "P_баланс_мінімум": (10, "аркуш поля, Rec P2O5: IF(bal < 10, 0, ROUNDUP(bal))"),
}
# клас походження там, де його розібрано (`робота/_дослідне_ядро/етап1/РОЗБІР_SWAT.md`, ядро `yadro/zhyvlennia.py`)
КЛАС = {
    "lime_depth": "експертне Власника", "lime_min": "експертне Власника", "lime_round": "експертне Власника", "lime_max": "експертне Власника",
    "f_lime_CaCO3": "походження невідоме", "cat_Hthr": "походження невідоме",
    "cat_Cathr": "джерельний (таблиця Іллі, Ca_Low_max)", "p_olsen_bray": "джерельний (NDSU, Ф-10)",
    "om_credit_P": "експертне Власника (Р-02)", "om_cap": "експертне Власника (Р-02)", "p_cec_tbl": "походження невідоме",
    "p_cond_mult": "оцінка Claude (С-09)", "zn_min": "експертне Власника (Р-03)", "p_zn": "експертне Власника (Р-03)",
    "micro_depth": "експертне Власника", "nh4_default": "правило Власника (лабораторія NH4 не вимірює)",
    "peat_h_thr": "рішення Власника 06.12", "peat_om": "оцінка виконавця книги (06.12)", "peat_p_zn": "оцінка (джерел для торфу немає)",
    "lime_nv": "протокол випробувань меліоранту № 04007 від 13.11.2026", "new_rules_on": "слово Власника 08.12",
    "cu_low": "слово Власника 08.12", "cu_dose": "слово Власника 08.12", "mel_h": "слово Власника 08.12", "mel_k": "слово Власника 08.12",
    "zn_low": "слово Власника 08.12", "zn_dose": "слово Власника 08.12", "mn_low": "слово Власника 08.12", "mn_dose": "слово Власника 08.12",
    "p_tbl": "коефіцієнт ґрунту підібрано формулою (у книзі — «оцінка Claude», Ф-09); винос — джерельний",
}


def _книга(дані=True):
    import openpyxl
    return openpyxl.load_workbook(КНИГА, data_only=дані)


def _значення(wb, назва):
    from openpyxl.utils.cell import range_boundaries
    dn = wb.defined_names[назва]
    (аркуш, діап), = list(dn.destinations)
    ws = wb[аркуш]
    c0, r0, c1, r1 = range_boundaries(діап.replace("$", ""))
    рядки = [[ws.cell(r, c).value for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)]
    return f"{аркуш}!{діап.replace('$', '')}", рядки


def витяг() -> dict:
    wb = _книга()
    out = {"_що": "Сталі й таблиці книги SWAT Власника, прочитані з її іменованих клітинок (не переписані руками). "
                  "Пише `перевірки/живлення_книги_звірка.py --витяг`; та сама перевірка звіряє довідник із книгою.",
           "_книга": "книга SWAT Власника (особиста тека Власника; єдиний примірник; лише читання)",
           "скаляри": {}, "стовпці": {}, "таблиці": {}, "у_формулах": {}}
    for н in СКАЛЯРИ:
        адр, р = _значення(wb, н)
        out["скаляри"][н] = {"знач": р[0][0], "адреса": адр, **({"клас": КЛАС[н]} if н in КЛАС else {})}
    for н in СТОВПЦІ:
        адр, р = _значення(wb, н)
        out["стовпці"][н] = {"знач": [x[0] for x in р], "адреса": адр, **({"клас": КЛАС[н]} if н in КЛАС else {})}
    for н in ТАБЛИЦІ:
        адр, р = _значення(wb, н)
        р = [x for x in р if x[0] is not None and (н != "crops" or isinstance(x[1], (int, float)))]
        out["таблиці"][н] = {"рядки": р, "адреса": адр, **({"клас": КЛАС[н]} if н in КЛАС else {})}
    ws = wb["Довідник_азот_мікро"]
    out["таблиці"]["crops"]["колонки"] = [ws.cell(1, c).value for c in range(1, 14)]
    out["таблиці"]["p_tbl"]["колонки"] = [ws.cell(2, c).value for c in range(27, 32)]
    for н, (v, де) in У_ФОРМУЛАХ.items():
        out["у_формулах"][н] = {"знач": v, "адреса": де}
    # порядок рішення — не з книги, а з ядра (`робота/_дослідне_ядро/yadro/zhyvlennia.py`): таблиця співвідношень Власника
    out["з_ядра"] = {"P_до_Zn_верхня": {"знач": 15, "адреса": "таблиця співвідношень Власника (лабораторна книга господарства, шапка "
                                        "колонок 44–57); слово Власника 21.11 «15 до 1 — це крайній вищий поріг»; ядро yadro/zhyvlennia.py"}}
    return out


def звірити_довідник(wb_дані) -> list:
    розб = []
    свіже = витяг()
    було = json.loads(ДОВІДНИК.read_text(encoding="utf-8"))
    for розділ in ("скаляри", "стовпці", "таблиці"):
        for н, v in свіже[розділ].items():
            б = було[розділ].get(н)
            ключ = "рядки" if розділ == "таблиці" else "знач"
            if б is None or б[ключ] != v[ключ] or б["адреса"] != v["адреса"]:
                розб.append(("довідник", розділ, н))
    return розб


def _рядки_аркушів(wb):
    """Заповнені рядки аркушів полів книги з умовами року аркуша (sheet-scoped `cond_sheet`)."""
    for ws in wb.worksheets:
        h = {str(ws.cell(1, c).value).strip(): c for c in range(1, ws.max_column + 1) if ws.cell(1, c).value}
        if "Rec N" not in h or "RECOM CaCO3 60%" not in h:
            continue
        умови = None
        if "cond_sheet" in ws.defined_names:
            умови = ws.defined_names["cond_sheet"].attr_text.strip('"')
        for r in range(2, ws.max_row + 1):
            g = lambda n: ws.cell(r, h[n]).value if n in h else None  # noqa: E731
            if g("№ поля") in (None, "") or g("CEC") in (None, ""):
                continue
            yield ws.title, r, умови, g


ВХІД = {"crop": "Crop", "yreg": "Yield reg", "yplan": "Yield plan", "BD": "BD", "NO3": "NO3", "NH4": "NH4", "P_bray": "P (Bray 1)",
        "P_olsen": "P (Olsen)", "K": "K", "Ca": "Ca", "Mg": "Mg", "S": "S", "B": "B", "Cu": "Cu", "Fe": "Fe", "Mn": "Mn", "Zn": "ZN",
        "OM": "OM", "CEC": "CEC", "Kp": "K%", "Mgp": "Mg%", "Hp": "H%", "pH_W": "pH W 1:1", "pH_buf": "pH Buff"}
ВИХІД = {"N": "Rec N", "P2O5": "Rec P2O5", "K2O": "Rec K2O", "MgO": "Rec MgO", "CaO": "Rec CaO", "S": "Rec SO4", "B": "Rec B",
         "Zn": "Rec Zn", "Mn": "Rec Mn", "Fe": "Rec Fe", "Cu": "Rec Cu"}
ДОБРИВА = {"карбамід": "RECOM NH2 46%", "сульфат амонію": "RECOM AMMSULF S24%", "амофос": "RECOM PLANT P2O5 46%",
           "калій хлористий": "RECOM PLANT KCl", "сульфат магнію": "RECOM PLANT MgO22% SO3", "меліорант": "RECOM CaCO3 60%",
           "сульфат цинку": "RECOM PLANT ZnSO4", "сульфат міді": "RECOM PLANT CuSO4", "сульфат марганцю": "RECOM PLANT MnSO4",
           "сульфат заліза": "RECOM PLANT FeSO4", "борна кислота": "RECOM PLANT Boric acid 17%",
           "меліорант магнієвий": "RECOM Меліорант магнієвий, кг", "меліорант звичайний": "RECOM Меліорант (звичайний), кг"}


def _зсув_зони(wb):
    """Вихід «Паспорта зон» книги (зсув умов, множник плану, множник стелі N за ключем «поле|зразок») і план поля."""
    import openpyxl  # noqa: F401
    зони = {}
    _, ключі = _значення(wb, "pz_key")
    _, зсув = _значення(wb, "pz_shift")
    _, план = _значення(wb, "pz_fac")
    _, стеля = _значення(wb, "pz_capf")
    for к, з, п, с in zip(ключі, зсув, план, стеля):
        if к[0] not in (None, ""):
            зони[str(к[0])] = {"зсув": з[0] or 0, "множник_плану": п[0], "множник_стелі_N": с[0]}
    _, поля = _значення(wb, "pf_field")
    _, плани = _значення(wb, "pf_plan")
    план_поля = {str(п[0]): пл[0] for п, пл in zip(поля, плани) if п[0] not in (None, "") and пл[0] not in (None, "")}
    return зони, план_поля


def _ключ(поле, зразок):
    з = зразок
    if isinstance(з, float) and з.is_integer():
        з = int(з)
    return f"{поле}|{з}"


def звірити_рядки(wb) -> tuple:
    from app.core import живлення_книги as ЖК
    зони, план_поля = _зсув_зони(wb)
    рядків, розб, пояснені = 0, [], []
    for аркуш, r, умови, g in _рядки_аркушів(wb):
        вхід = {к: g(н) for к, н in ВХІД.items()}
        ключ = _ключ(g("№ поля"), g("Sample"))
        swat = зони.get(ключ)
        if swat is not None:
            swat = {**swat, "план_поля": план_поля.get(str(g("№ поля")), g("Yield reg"))}
        о = ЖК.розрахунок(вхід, умови=умови, swat=swat, як_книга=True, поле=g("№ поля"))
        рядків += 1
        for к, н in ВИХІД.items():
            кн = g(н) or 0
            мій = о["д.р."][к]["знач"]
            if мій is None:
                пояснені.append((аркуш, r, н, кн, о["д.р."][к]["стан"]))
                continue
            if abs(мій - кн) > 0.011:
                розб.append((аркуш, r, н, кн, мій))
        for к, н in ДОБРИВА.items():
            кн = g(н) or 0
            мій = о["продукти"][к]
            if мій is None:
                continue
            if abs(мій - кн) > 0.051:
                розб.append((аркуш, r, н, кн, мій))
    return рядків, розб, пояснені


# ---------- сітка входів для перерахунку самим Excel (синтетична; не дані господарства) ----------
def сітка() -> list:
    import itertools
    import random
    from app.core import живлення_книги as ЖК
    культури = [р[0] for р in ЖК.ДОВІДНИК["таблиці"]["crops"]["рядки"]]
    rnd = random.Random(20261124)
    out = []
    for правила, умови, культура in itertools.product(("нові", "старі"), ("посушливі", "нормальні", "добре зволожені"), культури):
        урожай = {р[0]: р for р in ЖК.ДОВІДНИК["таблиці"]["p_tbl"]["рядки"]}[культура][3]
        for i in range(6):
            CEC = rnd.choice([2.3, 6.5, 11.9, 12, 18.4, 24.9, 25, 31.7, 47.2])
            bray = rnd.choice([0, 4.1, 9.8, 18.7, 26.3, 44.0, 93.5])
            торф = rnd.random() < 0.3
            out.append({"crop": культура, "умови": умови, "правила": правила, "pH_W": rnd.choice([4.9, 5.6, 6.4, 7.0, 7.6]),
                        "pH_buf": rnd.choice([6.1, 6.5, 6.8, 7.0, 7.2]), "yreg": урожай, "yplan": round(урожай * rnd.choice([0.7, 1, 1.25, 1.6]), 1),
                        "BD": rnd.choice([0.44, 0.62, 0.9]) if торф else rnd.choice([0.95, 1.12, 1.31]), "NO3": rnd.choice([0, 2.7, 8.4, 21.6]), "NH4": 3,
                        "P_bray": bray, "P_olsen": 0 if bray else rnd.choice([3.2, 11.7, 22.3, 48.0]),
                        "K": rnd.choice([48, 81, 129, 171, 260, 410]), "Ca": rnd.choice([280, 950, 1600, 2726, 4400, 8000]),
                        "Mg": rnd.choice([28, 60, 141, 230, 390]), "S": rnd.choice([2.1, 4.6, 9.7, 15.5, 30.0]),
                        "B": rnd.choice([0, 0.21, 0.48, 1.2]), "Cu": rnd.choice([0.2, 0.43, 1.1, 2.6]), "Fe": rnd.choice([3.1, 18.0, 75.0]),
                        "Mn": rnd.choice([1.4, 7.2, 22.0, 61.0]), "Zn": rnd.choice([0.3, 0.6, 1.4, 3.9]), "OM": rnd.choice([17.0, 19.4, ">21.6"]) if торф else rnd.choice([1.4, 2.3, 3.3, 4.9, 12.5]),
                        "CEC": CEC, "Kp": rnd.choice([0.9, 2.0, 3.4, 6.1]), "Mgp": rnd.choice([2.2, 5.5, 9.8, 16.0]),
                        "Hp": rnd.choice([0, 5.8, 13.5, 19.5, 28.6, 52.5])})
    return out


def excel_com(вихід: Path = ФІКСТУРА) -> int:
    """Перерахунок сітки самою книгою в Excel (PowerShell + COM). Книга відкривається лише для читання, макроси вимкнено,
    закривається без збереження."""
    import subprocess
    import tempfile
    рядки = сітка()
    with tempfile.TemporaryDirectory() as т:
        вхід_ф = Path(т) / "вхід.json"
        вих_ф = Path(т) / "вихід.json"
        вхід_ф.write_text(json.dumps(рядки, ensure_ascii=False), encoding="utf-8")
        скрипт = КОРІНЬ / "перевірки" / "живлення_книги_excel.ps1"
        код = subprocess.call(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(скрипт),
                               str(КНИГА), str(вхід_ф), str(вих_ф)])
        if код:
            return код
        вих = json.loads(вих_ф.read_text(encoding="utf-8-sig"))
    фікс = {"_що": "Сітка синтетичних входів (не дані господарства) і значення, які порахував сам Excel на книзі SWAT Власника "
                  "(аркуш «Ставки SWAT», рядок без паспорта зон; поле — умовне, не з таблиці меліорантів; «правила»: нові — "
                  "new_rules_on = 1, старі — 0, перемикач лише в пам'яті; книгу не збережено). Пише `перевірки/живлення_книги_звірка.py --excel`.",
            "рядки": [{"вхід": в, "excel": е} for в, е in zip(рядки, вих)]}
    вихід.parent.mkdir(parents=True, exist_ok=True)
    вихід.write_text(json.dumps(фікс, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"фікстура: {len(рядки)} рядків → {вихід.relative_to(КОРІНЬ).as_posix()}")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not КНИГА.exists():
        print(f"не запущено: немає книги {КНИГА}")
        return 0
    if "--витяг" in sys.argv:
        ДОВІДНИК.write_text(json.dumps(витяг(), ensure_ascii=False, indent=1), encoding="utf-8")
        print("довідник переписано з книги:", ДОВІДНИК.relative_to(КОРІНЬ).as_posix())
        return 0
    if "--excel" in sys.argv:
        return excel_com()
    wb = _книга()
    розб_д = звірити_довідник(wb)
    print(f"довідник програми = іменовані клітинки книги: {'так' if not розб_д else 'НІ'}")
    for x in розб_д[:20]:
        print("   ", x)
    рядків, розб, пояснені = звірити_рядки(wb)
    print(f"рядків аркушів полів книги: {рядків}; розбіжностей: {len(розб)}; «невідомо» замість нуля книги: {len(пояснені)}")
    for x in розб[:30]:
        print("   ", x)
    for x in пояснені[:10]:
        print("    невідомо:", x)
    return 0 if рядків and not розб and not розб_д else 1


if __name__ == "__main__":
    raise SystemExit(main())
