# -*- coding: utf-8 -*-
"""Хвиля 7 · W7-B1: Детермінований аудит «число → джерело» для Точки рішення №1.

Будує прозору таблицю усіх ключових цифр мозку поля (S0..S7) із чесним статусом:
  • `факт`        — виміряне або внесене господарством значення;
  • `формула`     — обчислено детермінованим ядром / книгою SWAT / правилом Власника;
  • `орієнтовно`  — оцінка за неповними даними або модельна вартість / ШІ-оцінка;
  • `немає даних` — значення відсутнє (`None`), НІКОЛИ не замінюється нулем!

Жодних вигаданих чисел, нуль забороненої лексики (`Різниця` / `обстеження поля`).
"""
from __future__ import annotations

import html
import math
from typing import Any

STATUS_FACT = "факт"
STATUS_FORMULA = "формула"
STATUS_APPROX = "орієнтовно"
STATUS_MISSING = "немає даних"


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(float(v))


def _fmt_val(v: Any, unit: str = "", digits: int = 2) -> str:
    if v is None or v == "":
        return "немає даних"
    if isinstance(v, bool):
        return "так" if v else "ні"
    if _is_num(v):
        fv = float(v)
        if digits == 0:
            num_s = f"{int(round(fv)):,}".replace(",", " ")
        else:
            num_s = f"{fv:,.{digits}f}".replace(",", " ").rstrip("0").rstrip(".")
            if num_s == "-0":
                num_s = "0"
        return f"{num_s} {unit}".strip() if unit else num_s
    s = str(v).strip()
    return f"{s} {unit}".strip() if (s and unit) else (s or "немає даних")


def _top_variant(page: dict[str, Any] | None) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    if not isinstance(page, dict):
        return None, None
    vars_ = page.get("варіанти")
    if isinstance(vars_, list) and vars_ and isinstance(vars_[0], dict):
        v0 = vars_[0]
        dec = v0.get("рішення_етапу") if isinstance(v0.get("рішення_етапу"), dict) else {}
        return v0, dec
    dec_direct = page.get("рішення_етапу") if isinstance(page.get("рішення_етапу"), dict) else None
    return (page if dec_direct else None), dec_direct


def _add_row(
    rows: list[dict[str, Any]],
    stage: str,
    label: str,
    raw_val: Any,
    *,
    unit: str = "",
    digits: int = 2,
    source: str,
    status: str | None = None,
    note: str = "",
) -> None:
    if raw_val is None or raw_val == "" or (isinstance(raw_val, float) and not math.isfinite(raw_val)):
        st = STATUS_MISSING
        disp = "немає даних"
    else:
        st = status or STATUS_FORMULA
        disp = _fmt_val(raw_val, unit=unit, digits=digits)
    rows.append({
        "етап": stage,
        "показник": label,
        "значення": raw_val if (_is_num(raw_val) or isinstance(raw_val, (str, bool))) else None,
        "відображення": disp,
        "одиниця": unit,
        "джерело": source,
        "статус": st,
        "примітка": note,
    })


def _collect_str_list(bucket: list[str], seen: set[str], items: Any) -> None:
    if not isinstance(items, (list, tuple)):
        return
    for x in items:
        if not x:
            continue
        txt = str(x).strip()
        if not txt:
            continue
        key = txt.lower()
        if key not in seen:
            seen.add(key)
            bucket.append(txt)


def побудувати_таблицю_чисел_поля(
    назва_поля: str,
    профілі: dict[str, dict[str, Any]],
    *,
    господарство: str = "",
    архетип: str = "",
    площа_га: float | None = None,
    має_аналіз_ґрунту: bool | None = None,
) -> dict[str, Any]:
    """Збирає повну таблицю «число → джерело» (S0..S7) для одного контрольного поля."""
    rows: list[dict[str, Any]] = []
    missing_collect: list[str] = []
    missing_seen: set[str] = set()
    warnings: list[str] = []
    warn_seen: set[str] = set()

    def _warn(msg: str) -> None:
        m = msg.strip()
        if m and m.lower() not in warn_seen:
            warn_seen.add(m.lower())
            warnings.append(m)

    def _extract_page(name: str) -> dict[str, Any] | None:
        raw = профілі.get(name)
        if not isinstance(raw, dict):
            return None
        return raw["page"] if isinstance(raw.get("page"), dict) else raw

    # S0 · Розбір сезону
    p_roz = _extract_page("розбір_сезону") or {}
    sp = p_roz.get("сила_поля") if isinstance(p_roz.get("сила_поля"), dict) else {}
    bench = sp.get("мірило_сезону") if isinstance(sp.get("мірило_сезону"), dict) else {}
    gap = sp.get("розрив_до_мірила") if isinstance(sp.get("розрив_до_мірила"), dict) else (sp.get("керований_розрив") if isinstance(sp.get("керований_розрив"), dict) else (p_roz.get("керований_розрив") if isinstance(p_roz.get("керований_розрив"), dict) else {}))
    wx = sp.get("погода_року") if isinstance(sp.get("погода_року"), dict) else (sp.get("вплив_погоди") if isinstance(sp.get("вплив_погоди"), dict) else (p_roz.get("вплив_погоди") if isinstance(p_roz.get("вплив_погоди"), dict) else {}))
    fact_y = sp.get("факт_т_га") if sp.get("факт_т_га") is not None else p_roz.get("факт_т_га")
    idx_i = sp.get("індекс_поля_I") if sp.get("індекс_поля_I") is not None else sp.get("I")

    _add_row(rows, "S0 Розбір", "Сила поля (I)", idx_i, digits=3, source="мозок поля (розбір_сезону.сила_поля.індекс_поля_I)", status=STATUS_FORMULA)
    _add_row(rows, "S0 Розбір", "Мірило сезону", bench.get("центр_т_га"), unit="т/га", digits=2, source="розбір_сезону.мірило_сезону", status=STATUS_FORMULA)
    _add_row(rows, "S0 Розбір", "Факт урожаю", fact_y, unit="т/га", digits=2, source="історія господарства (факт)", status=STATUS_FACT)
    _add_row(rows, "S0 Розбір", "Керований розрив", gap.get("грн_га"), unit="грн/га", digits=0, source="розбір_сезону.розрив_до_мірила", status=STATUS_FORMULA)
    _add_row(rows, "S0 Розбір", "Вплив погоди (поза розривом)", wx.get("грн_га"), unit="грн/га", digits=0, source="розбір_сезону.погода_року", status=STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, p_roz.get("немає_в_базі"))
    _collect_str_list(missing_collect, missing_seen, p_roz.get("що_зібрати"))

    # S1 · Ротація
    p_rot = _extract_page("ротація_варіанти")
    v_rot, d_rot = _top_variant(p_rot)
    d_rot = d_rot or {}
    _add_row(rows, "S1 Ротація", "Обрана культура", d_rot.get("культура_сезону") or d_rot.get("культура") or d_rot.get("назва_культури"), source="ротація_варіанти[0]", status=STATUS_FORMULA)
    _add_row(rows, "S1 Ротація", "Попередник", d_rot.get("попередник"), source="історія сівозміни", status=STATUS_FACT)
    _add_row(rows, "S1 Ротація", "Ризик сівозміни", d_rot.get("ризик_сівозміни") or (v_rot or {}).get("підсумок_ризику"), source="ротація_варіанти[0] + правила сівозміни", status=STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, (p_rot or {}).get("що_зібрати"))

    # S2 · Посів
    p_sow = _extract_page("посів_варіанти")
    v_sow, d_sow = _top_variant(p_sow)
    d_sow = d_sow or {}
    smart_sow = d_sow.get("розумний_підбір_сорту") if isinstance(d_sow.get("розумний_підбір_сорту"), dict) else {}
    chosen_hyb = (
        d_sow.get("сорт_гібрид")
        or d_sow.get("сорт_кандидат_бд")
        or smart_sow.get("обраний_назва")
        or ((smart_sow.get("обраний") or {}).get("назва") if isinstance(smart_sow.get("обраний"), dict) else None)
        or d_sow.get("гібрид")
    )
    sow_cost = d_sow.get("вартість_посіву_грн_га") if d_sow.get("вартість_посіву_грн_га") is not None else ((v_sow or {}).get("гроші") or {}).get("базова_грн_га")
    _add_row(rows, "S2 Посів", "Гібрид / сорт", chosen_hyb, source="посів_варіанти[0] (підбір/COBORU)", status=STATUS_FORMULA)
    _add_row(rows, "S2 Посів", "Норма висіву (насінин/га)", d_sow.get("норма_насінин_га"), unit="шт/га", digits=0, source="посів_варіанти[0].рішення_етапу", status=STATUS_FORMULA)
    _add_row(rows, "S2 Посів", "Норма висіву (п.о./га)", d_sow.get("норма_по_га"), unit="п.о./га", digits=3, source="посів_варіанти[0] (МТН / п.о.)", status=STATUS_FORMULA)
    _add_row(rows, "S2 Посів", "Вартість посіву", sow_cost, unit="грн/га", digits=0, source="посів_варіанти[0] + прайс насіння", status=STATUS_APPROX if d_sow.get("орієнтовна_ціна") else STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, (p_sow or {}).get("що_зібрати"))

    # S3 · Живлення
    p_nut = _extract_page("живлення_варіанти")
    v_nut, d_nut = _top_variant(p_nut)
    d_nut = d_nut or {}
    vra = d_nut.get("vra_зони") if isinstance(d_nut.get("vra_зони"), dict) else {}
    cap_diag = vra.get("обмеження_стелі") if isinstance(vra.get("обмеження_стелі"), dict) else {}
    micro = d_nut.get("мікроелементи_і_mg") if isinstance(d_nut.get("мікроелементи_і_mg"), dict) else {}
    k_cap = cap_diag.get("K2O_стеля_книги_кг_га")
    k_src = "живлення_варіанти[0]" + (f" · стеля книги SWAT crops._CAPK = {k_cap:g} кг/га" if _is_num(k_cap) else " · живлення_книги.json → crops._CAPK")
    n_cap = cap_diag.get("N_стеля_кг_га")
    n_src = "живлення_варіанти[0] · правило ЖВ-040" + (f" (стеля {n_cap:g} кг/га)" if _is_num(n_cap) else "")
    has_soil = має_аналіз_ґрунту if має_аналіз_ґрунту is not None else (d_nut.get("є_аналіз_ґрунту") if isinstance(d_nut.get("є_аналіз_ґрунту"), bool) else None)
    is_peat = bool(micro.get("торф_правило_Mn_Cu") or d_nut.get("торф_правило_Mn_Cu"))
    if has_soil is False:
        _warn("Поле без аналізу ґрунту: норми P/K/вапна та повний бюджет живлення чесно позначені як «немає даних».")
    if is_peat:
        _warn("Торфове поле: активовано правило листкового внесення Mn / Cu (не ґрунтове).")
    if cap_diag.get("примітка"):
        _warn(str(cap_diag["примітка"]))

    _add_row(rows, "S3 Живлення", "Норма N", d_nut.get("N_кг_га"), unit="кг/га", digits=1, source=n_src, status=STATUS_FORMULA)
    _add_row(rows, "S3 Живлення", "Норма P₂O₅", d_nut.get("P2O5_кг_га"), unit="кг/га", digits=1, source="живлення_варіанти[0] · обрана методика", status=STATUS_FORMULA)
    _add_row(rows, "S3 Живлення", "Норма K₂O", d_nut.get("K2O_кг_га"), unit="кг/га", digits=1, source=k_src, status=STATUS_FORMULA)
    lime_kg_val = d_nut.get("вапно_кг_га")
    if lime_kg_val is None and _is_num(d_nut.get("вапно_перший_прохід_т_га")):
        lime_kg_val = round(float(d_nut["вапно_перший_прохід_т_га"]) * 1000.0, 1)
    _add_row(
        rows,
        "S3 Живлення",
        "Вапно (CaCO₃)",
        lime_kg_val,
        unit="кг/га",
        digits=0,
        source="app/core/liming.py (ЖВ-005; окупність не рахується)",
        status=STATUS_FORMULA,
    )
    _add_row(
        rows,
        "S3 Живлення",
        "Торфове правило Mn / Cu",
        "листково" if is_peat else ("не застосовується" if has_soil is True else None),
        source="живлення_лп.оцінити_торфяність_ґрунту",
        status=STATUS_FORMULA,
    )
    _add_row(
        rows,
        "S3 Живлення",
        "Статус зонального VRA",
        f"{vra.get('статус')} (зон: {vra.get('кількість_зон')})" if vra.get("статус") and vra.get("кількість_зон") is not None else vra.get("статус"),
        source="живлення_лп.порахувати_зональні_норми_vra",
        status=STATUS_FORMULA,
    )
    _add_row(
        rows,
        "S3 Живлення",
        "Вартість живлення",
        d_nut.get("вартість_живлення_грн_га"),
        unit="грн/га",
        digits=0,
        source="LP-кошик добрив (живлення_лп.py) + ціни господарства/прайсу",
        status=STATUS_APPROX if d_nut.get("статус_ціни") in ("частково", "орієнтовно") else STATUS_FORMULA,
    )
    _collect_str_list(missing_collect, missing_seen, (p_nut or {}).get("що_зібрати"))

    # S4 · Захист
    p_prt = _extract_page("захист_варіанти")
    _, d_prt = _top_variant(p_prt)
    d_prt = d_prt or {}
    z_cnt = len(d_prt["заходи_5"]) if isinstance(d_prt.get("заходи_5"), list) else d_prt.get("кількість_заходів")
    _add_row(rows, "S4 Захист", "Кількість заходів", z_cnt, digits=0, source="захист_варіанти[0].заходи_5", status=STATUS_FORMULA)
    _add_row(rows, "S4 Захист", "Базова вартість захисту", d_prt.get("базова_вартість_грн_га"), unit="грн/га", digits=0, source="захист_варіанти[0] (DEC-128 базова)", status=STATUS_FORMULA)
    _add_row(rows, "S4 Захист", "Можлива закупівля (за обстеженням поля)", d_prt.get("умовна_вартість_грн_га") if d_prt.get("умовна_вартість_грн_га") is not None else d_prt.get("можлива_вартість_грн_га"), unit="грн/га", digits=0, source="захист_варіанти[0] (DEC-128 окремо від бази)", status=STATUS_APPROX)
    _add_row(rows, "S4 Захист", "Максимальний PHI", d_prt.get("phi_макс_днів"), unit="днів", digits=0, source="регламенти ЗЗР / павутина захисту", status=STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, (p_prt or {}).get("що_зібрати"))

    # S5 · Обробіток
    p_til = _extract_page("обробіток_варіанти")
    v_til, d_til = _top_variant(p_til)
    d_til = d_til or {}
    ops_til = len(d_til["операції"]) if isinstance(d_til.get("операції"), list) else d_til.get("кількість_операцій")
    til_cost = d_til.get("вартість_обробітку_грн_га") if d_til.get("вартість_обробітку_грн_га") is not None else ((v_til or {}).get("гроші") or {}).get("базова_грн_га")
    _add_row(rows, "S5 Обробіток", "Кількість операцій", ops_til, digits=0, source="обробіток_варіанти[0]", status=STATUS_FORMULA)
    _add_row(rows, "S5 Обробіток", "Вартість обробітку", til_cost, unit="грн/га", digits=0, source="обробіток_варіанти[0] + тарифи робіт", status=STATUS_FORMULA)
    _add_row(rows, "S5 Обробіток", "Витрати пального", d_til.get("пальне_л_га"), unit="л/га", digits=1, source="норми техніки господарства", status=STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, (p_til or {}).get("що_зібрати"))

    # S6 · Збирання
    p_hrv = _extract_page("збирання_варіанти")
    v_hrv, d_hrv = _top_variant(p_hrv)
    d_hrv = d_hrv or {}
    hrv_cost = d_hrv.get("вартість_збирання_грн_га") if d_hrv.get("вартість_збирання_грн_га") is not None else ((v_hrv or {}).get("гроші") or {}).get("базова_грн_га")
    _add_row(rows, "S6 Збирання", "Планова врожайність / орієнтир", d_hrv.get("планова_урожайність_т_га"), unit="т/га", digits=2, source="збирання_варіанти[0] (не прогноз)", status=STATUS_APPROX)
    _add_row(rows, "S6 Збирання", "Вартість збирання й доробки", hrv_cost, unit="грн/га", digits=0, source="збирання_варіанти[0] + сушіння/транспорт", status=STATUS_FORMULA)
    _collect_str_list(missing_collect, missing_seen, (p_hrv or {}).get("що_зібрати"))

    # S7 · Бюджет (одна сума, 3 погоди, неадитивна інтелектуальна віддача за Законом Ж6)
    p_bud = _extract_page("бюджет_варіанти")
    _, d_bud = _top_variant(p_bud)
    d_bud = d_bud or {}
    wx3 = d_bud.get("три_погоди") if isinstance(d_bud.get("три_погоди"), dict) else {}
    norm_wx = wx3.get("нормальний") if isinstance(wx3.get("нормальний"), dict) else {}
    dry_wx = wx3.get("сухий") if isinstance(wx3.get("сухий"), dict) else {}
    wet_wx = wx3.get("вологий") if isinstance(wx3.get("вологий"), dict) else {}
    partial = bool(d_bud.get("частковий_бюджет") or norm_wx.get("причина_неповної_різниці"))
    if partial:
        reason_p = norm_wx.get("причина_неповної_різниці") or "бракує частини цін або аналізу ґрунту"
        _warn(f"Частковий бюджет (не видається за повний): {reason_p}.")

    _add_row(rows, "S7 Бюджет", "Повнота бюджету", "частковий" if partial else ("повний" if norm_wx else None), source="бюджет_варіанти[0].три_погоди", status=STATUS_APPROX if partial else STATUS_FORMULA)
    _add_row(rows, "S7 Бюджет", "Витрати (нормальний рік)", norm_wx.get("витрати_усього_грн_га") if "витрати_усього_грн_га" in norm_wx else norm_wx.get("витрати_грн_га"), unit="грн/га", digits=0, source="бюджет_варіанти[0].три_погоди.нормальний", status=STATUS_APPROX if partial else STATUS_FORMULA)
    _add_row(rows, "S7 Бюджет", "Виручка (нормальний рік)", norm_wx.get("виручка_грн_га"), unit="грн/га", digits=0, source="бюджет_варіанти[0].три_погоди.нормальний", status=STATUS_APPROX if partial else STATUS_FORMULA)
    _add_row(rows, "S7 Бюджет", "Різниця (нормальний рік)", norm_wx.get("різниця_грн_га"), unit="грн/га", digits=0, source="виручка − витрати (без слова про зайвий термін)", status=STATUS_APPROX if partial else STATUS_FORMULA)
    _add_row(rows, "S7 Бюджет", "Різниця (сухий рік)", dry_wx.get("різниця_грн_га"), unit="грн/га", digits=0, source="бюджет_варіанти[0].три_погоди.сухий", status=STATUS_APPROX if partial else STATUS_FORMULA)
    _add_row(rows, "S7 Бюджет", "Різниця (вологий рік)", wet_wx.get("різниця_грн_га"), unit="грн/га", digits=0, source="бюджет_варіанти[0].три_погоди.вологий", status=STATUS_APPROX if partial else STATUS_FORMULA)
    roi = d_bud.get("інтелектуальна_віддача_плану") if isinstance(d_bud.get("інтелектуальна_віддача_плану"), dict) else {}
    roi_rng = roi.get("вилка_грн_га")
    roi_disp = (
        f"{_fmt_val(roi_rng[0], digits=0)}–{_fmt_val(roi_rng[1], unit='грн/га', digits=0)}"
        if isinstance(roi_rng, list) and len(roi_rng) == 2 and _is_num(roi_rng[0]) and _is_num(roi_rng[1])
        else None
    )
    _add_row(
        rows,
        "S7 Бюджет",
        "Інтелектуальна віддача плану (окремо, Закон Ж6)",
        roi_disp,
        source="не додається до Різниці",
        status=STATUS_APPROX if roi_disp else STATUS_MISSING,
    )
    _collect_str_list(missing_collect, missing_seen, d_bud.get("відсутні_ціни"))
    _collect_str_list(missing_collect, missing_seen, (p_bud or {}).get("що_зібрати"))

    counts = {STATUS_FACT: 0, STATUS_FORMULA: 0, STATUS_APPROX: 0, STATUS_MISSING: 0}
    cls_counts: dict[str, int] = {"А": 0, "Б": 0, "В": 0, "Г": 0, "Д": 0, "Е": 0}
    for r in rows:
        st = r["статус"]
        counts[st] = counts.get(st, 0) + 1
        src_low = str(r.get("джерело") or "").lower()
        if st == STATUS_MISSING:
            cls = "Е"
        elif st == STATUS_FACT:
            cls = "А"
        elif "правил" in src_low and "власн" in src_low:
            cls = "В"
        elif "sandbox_model" in src_low or "демо" in src_low:
            cls = "Д"
        elif st == STATUS_APPROX:
            cls = "Г"
        else:
            cls = "Б"
        r["клас_даних"] = cls
        cls_counts[cls] += 1

    total_n = len(rows)
    honest_n = cls_counts["А"] + cls_counts["Б"] + cls_counts["В"] + cls_counts["Е"]
    filled_n = cls_counts["А"] + cls_counts["Б"] + cls_counts["В"]
    reality_metrics = {
        "класи": cls_counts,
        "усього": total_n,
        "чесність_відс": round(100.0 * honest_n / total_n, 1) if total_n else None,
        "наповненість_відс": round(100.0 * filled_n / total_n, 1) if total_n else None,
        "частка_А_відс": round(100.0 * cls_counts["А"] / total_n, 1) if total_n else None,
    }

    return {
        "назва_поля": назва_поля,
        "господарство": господарство,
        "архетип": архетип,
        "площа_га": round(float(площа_га), 2) if _is_num(площа_га) else None,
        "має_аналіз_ґрунту": has_soil,
        "торф": is_peat,
        "частковий_бюджет": partial,
        "рядки": rows,
        "що_зібрати": missing_collect,
        "попередження": warnings,
        "всього_рядків": len(rows),
        "фактів": counts[STATUS_FACT],
        "формул": counts[STATUS_FORMULA],
        "орієнтовних": counts[STATUS_APPROX],
        "немає_даних": counts[STATUS_MISSING],
        "метрики_реальності_даних": reality_metrics,
    }


def _звести_класи_рядків(rows: list[dict[str, Any]], *, block_key: str) -> dict[str, Any]:
    cls_c: dict[str, int] = {"А": 0, "Б": 0, "В": 0, "Г": 0, "Д": 0, "Е": 0}
    for r in rows:
        ck = str(r.get("клас_даних") or "Е")
        if ck not in cls_c:
            ck = "Е"
        cls_c[ck] += 1
    total_n = len(rows)
    honest_n = cls_c["А"] + cls_c["Б"] + cls_c["В"] + cls_c["Е"]
    filled_n = cls_c["А"] + cls_c["Б"] + cls_c["В"]
    honest_pct = round(100.0 * honest_n / total_n, 1) if total_n else None
    a_pct = round(100.0 * cls_c["А"] / total_n, 1) if total_n else None
    filled_pct = round(100.0 * filled_n / total_n, 1) if total_n else None
    bv_pct = round(100.0 * (cls_c["Б"] + cls_c["В"]) / total_n, 1) if total_n else None
    e_pct = round(100.0 * cls_c["Е"] / total_n, 1) if total_n else None
    if a_pct is not None and a_pct >= 55.0:
        level = "висока"
    elif filled_pct is not None and filled_pct >= 50.0:
        level = "середня"
    else:
        level = "низька"
    rm: dict[str, Any] = {
        "блок": block_key,
        "класи": cls_c,
        "усього": total_n,
        "чесність_відс": honest_pct,
        "наповненість_відс": filled_pct,
        "частка_А_відс": a_pct,
        "частка_БВ_відс": bv_pct,
        "частка_Е_відс": e_pct,
        "рівень": level,
    }
    if total_n > 0:
        rm["підпис"] = (
            f"Дані господарства (А): {a_pct:.1f} % · "
            f"джерела/правила (Б/В): {bv_pct:.1f} % · "
            f"не з’ясовано (Е): {e_pct:.1f} %"
        )
    else:
        rm["підпис"] = "Реальність даних: не з’ясовано"
    return rm


def обчислити_реальність_даних_розбору(mem: ПМ.FieldMemoryView, page: dict[str, Any]) -> dict[str, Any]:
    """Компактний підсумок класів даних (А..Е) для блоку «Картка / Розбір (S0)»."""
    f_name = str(getattr(mem, "field_name", "") or getattr(mem, "field_id", "") or "поле")
    tbl = побудувати_таблицю_чисел_поля(
        f_name,
        {"розбір_сезону": {"page": page}},
        господарство=str(getattr(mem, "farm_name", "") or ""),
        площа_га=getattr(mem, "area_ha", None),
        має_аналіз_ґрунту=bool(getattr(mem, "soil_zones", None)),
    )
    s0_rows = [r for r in (tbl.get("рядки") or []) if str(r.get("етап") or "").startswith("S0")]
    return _звести_класи_рядків(s0_rows, block_key="картка_розбір")


def обчислити_реальність_даних_по_блоках(
    mem: ПМ.FieldMemoryView,
    профілі: dict[str, Any],
) -> dict[str, Any]:
    """Хвиля 11: Окрема реальність даних для 3 блоків продукту (картка S0 · кроки планування S1–S6 · бюджет S7).

    У підсумок `усього_по_наявних_блоках` входять ЛИШЕ ті блоки, чиї профілі реально передані
    (непораховані блоки ніколи не роздувають частку «Е»).
    """
    f_name = str(getattr(mem, "field_name", "") or getattr(mem, "field_id", "") or "поле")
    clean_profs = {k: v for k, v in (профілі or {}).items() if isinstance(v, dict)}
    tbl = побудувати_таблицю_чисел_поля(
        f_name,
        clean_profs,
        господарство=str(getattr(mem, "farm_name", "") or ""),
        площа_га=getattr(mem, "area_ha", None),
        має_аналіз_ґрунту=bool(getattr(mem, "soil_zones", None)),
    )
    all_rows = list(tbl.get("рядки") or [])
    has_card = "розбір_сезону" in clean_profs
    has_plan = any(
        k in clean_profs
        for k in (
            "ротація_варіанти",
            "посів_варіанти",
            "живлення_варіанти",
            "захист_варіанти",
            "обробіток_варіанти",
            "збирання_варіанти",
        )
    )
    has_bud = "бюджет_варіанти" in clean_profs

    card_rows = [r for r in all_rows if str(r.get("етап") or "").startswith("S0")] if has_card else []
    plan_rows = [
        r for r in all_rows
        if any(str(r.get("етап") or "").startswith(p) for p in ("S1", "S2", "S3", "S4", "S5", "S6"))
    ] if has_plan else []
    bud_rows = [r for r in all_rows if str(r.get("етап") or "").startswith("S7")] if has_bud else []

    out: dict[str, Any] = {}
    present_rows: list[dict[str, Any]] = []
    if has_card:
        out["картка_розбір"] = _звести_класи_рядків(card_rows, block_key="картка_розбір")
        present_rows.extend(card_rows)
    if has_plan:
        out["кроки_планування"] = _звести_класи_рядків(plan_rows, block_key="кроки_планування")
        present_rows.extend(plan_rows)
    if has_bud:
        out["бюджет"] = _звести_класи_рядків(bud_rows, block_key="бюджет")
        present_rows.extend(bud_rows)
    out["усього_по_наявних_блоках"] = _звести_класи_рядків(present_rows, block_key="усього_по_наявних_блоках")
    return out


_REAL_FARM_SOURCES = frozenset({
    "farm_journal",
    "farm_summary",
    "contour_gis",
    "soil_protocol",
    "farm_resource",
    "farm_machine",
    "execution_log",
})

_MODELED_TOKENS = ("sandbox", "demo", "тест-демо", "mock", "змодельован", "пісочниц", "model")


def _класифікувати_запис_походження(rec: dict[str, Any], *, sbx_farm: bool) -> str:
    origin = str(rec.get("data_origin") or rec.get("dataOrigin") or "").lower()
    note_blob = " ".join(
        str(rec.get(k) or "")
        for k in ("note", "notes", "title", "source", "price_source", "origin_note", "джерело", "примітка")
    ).lower()
    if (
        any(tok in origin for tok in ("sandbox", "demo", "model"))
        or bool(rec.get("is_modeled"))
        or bool(rec.get("modeled"))
        or bool(rec.get("is_sandbox"))
        or (bool(rec.get("indicative")) and sbx_farm)
        or any(tok in note_blob for tok in ("[тест-демо]", "sandbox_model", "змодельован", "пісочниц", "демо"))
    ):
        return "sandbox_model"
    if origin == "real_farm":
        return "real_farm"
    if origin == "reference":
        return "reference"
    has_val = any(rec.get(k) is not None for k in ("price", "price_uah", "ціна", "rate", "rate_uah_ha", "amount", "amount_uah_ha", "tariff"))
    if has_val and not rec.get("indicative") and not sbx_farm:
        return "real_farm"
    return "reference"


def підсумувати_походження_даних(
    mem: ПМ.FieldMemoryView,
    extra_records: list[dict[str, Any]] | None = None,
    *,
    budget_records: list[dict[str, Any]] | None = None,
    is_sandbox_farm: bool | None = None,
    budget_page: dict[str, Any] | None = None,
    farm_resources: list[dict[str, Any]] | None = None,
    op_rates: list[dict[str, Any]] | None = None,
    farm_cost_items: list[dict[str, Any]] | None = None,
    area_ha: float | None = None,
) -> dict[str, Any]:
    """Єдина матриця `data_origin` (`real_farm` / `sandbox_model` / `reference`) для API та екранів кабінету.

    Хвиля 11–12:
      - коректно враховує `is_modeled`, `indicative` у пісочниці, `[ТЕСТ-ДЕМО]`;
      - не дозволяє ~900 глобальним довідниковим рядкам (`organization_id is None`) розмивати частку господарства;
      - за наявності `budget_page` рахує `походження_бюджету.частки_відс` **за гривнями бюджету** (`метод: за_гривнями_бюджету`).
    """
    sbx_farm = (
        bool(is_sandbox_farm)
        if is_sandbox_farm is not None
        else ("пісочниц" in str(getattr(mem, "farm_name", "") or "").lower())
    )
    real_cnt = 0
    sandbox_cnt = 0
    ref_cnt = 0

    for atom in (getattr(mem, "atoms", None) or {}).values():
        sk = str(getattr(atom, "source_kind", "") or "").lower()
        sr = str(getattr(atom, "source_ref", "") or "").lower()
        blob = f"{sk} {sr}"
        if any(tok in blob for tok in _MODELED_TOKENS):
            sandbox_cnt += 1
        elif sk in _REAL_FARM_SOURCES:
            real_cnt += 1
        elif sk:
            ref_cnt += 1

    extra_list = [r for r in (extra_records or []) if isinstance(r, dict)]
    for rec in extra_list:
        cls = _класифікувати_запис_походження(rec, sbx_farm=sbx_farm)
        if cls == "sandbox_model":
            sandbox_cnt += 1
        elif cls == "real_farm":
            real_cnt += 1
        else:
            ref_cnt += 1

    total = real_cnt + sandbox_cnt + ref_cnt
    if sandbox_cnt > 0:
        main = "sandbox_model"
    elif real_cnt > 0 and real_cnt >= ref_cnt:
        main = "real_farm"
    elif ref_cnt > 0:
        main = "reference"
    else:
        main = "unknown"

    out: dict[str, Any] = {
        "матриця_версія": "data_origin/1.0",
        "основне": main,
        "є_демо_або_модельні": sandbox_cnt > 0,
        "лічильники": {
            "real_farm": real_cnt,
            "sandbox_model": sandbox_cnt,
            "reference": ref_cnt,
        },
        "частки_відс": {
            "real_farm": round(100.0 * real_cnt / total, 1) if total else None,
            "sandbox_model": round(100.0 * sandbox_cnt / total, 1) if total else None,
            "reference": round(100.0 * ref_cnt / total, 1) if total else None,
        },
    }

    def _is_global_catalog_row(rec: dict[str, Any]) -> bool:
        if "organization_id" not in rec or rec.get("organization_id") is not None:
            return False
        return _класифікувати_запис_походження(rec, sbx_farm=sbx_farm) == "reference"

    def _dominant_class(recs: list[dict[str, Any]] | None) -> str:
        c_sbx = c_real = c_ref = 0
        for r in (recs or []):
            if not isinstance(r, dict) or _is_global_catalog_row(r):
                continue
            cls = _класифікувати_запис_походження(r, sbx_farm=sbx_farm)
            if cls == "sandbox_model":
                c_sbx += 1
            elif cls == "real_farm":
                c_real += 1
            else:
                c_ref += 1
        tot_r = c_sbx + c_real + c_ref
        if tot_r == 0:
            return "reference"
        if c_sbx / tot_r >= 0.5 or c_sbx > max(c_real, c_ref):
            return "sandbox_model"
        if c_real / tot_r >= 0.5 or c_real > c_ref:
            return "real_farm"
        return "reference"

    if budget_records is not None:
        b_real = b_sbx = b_ref = b_catalog = 0
        for rec in budget_records:
            if not isinstance(rec, dict):
                continue
            if _is_global_catalog_row(rec):
                b_catalog += 1
                continue
            cls = _класифікувати_запис_походження(rec, sbx_farm=sbx_farm)
            if cls == "sandbox_model":
                b_sbx += 1
            elif cls == "real_farm":
                b_real += 1
            else:
                b_ref += 1
        b_tot = b_real + b_sbx + b_ref
        row_shares = {
            "real_farm": round(100.0 * b_real / b_tot, 1) if b_tot else None,
            "sandbox_model": round(100.0 * b_sbx / b_tot, 1) if b_tot else None,
            "reference": round(100.0 * b_ref / b_tot, 1) if b_tot else None,
        }
        bud_block: dict[str, Any] = {
            "метод": "за_рядками_господарства",
            "лічильники": {"real_farm": b_real, "sandbox_model": b_sbx, "reference": b_ref},
            "каталог_довідників_рядків": b_catalog,
            "частки_за_рядками_відс": row_shares,
            "частки_відс": row_shares,
            "основне": "sandbox_model" if b_sbx > 0 else ("real_farm" if b_real >= b_ref and b_real > 0 else ("reference" if b_ref > 0 else "unknown")),
        }

        if isinstance(budget_page, dict):
            _, d_bud = _top_variant(budget_page)
            d_bud = d_bud or {}
            mult = float(area_ha) if (isinstance(area_ha, (int, float)) and float(area_ha) > 0) else 1.0
            uah_map: dict[str, float] = {"real_farm": 0.0, "sandbox_model": 0.0, "reference": 0.0}

            # Виручка (нормальна погода)
            wx3 = d_bud.get("три_погоди") if isinstance(d_bud.get("три_погоди"), dict) else {}
            rev_ha = (wx3.get("нормальний") or {}).get("виручка_грн_га") if isinstance(wx3.get("нормальний"), dict) else None
            if isinstance(rev_ha, (int, float)) and float(rev_ha) > 0:
                p_info = d_bud.get("ціна_походження") if isinstance(d_bud.get("ціна_походження"), dict) else {}
                p_src_type = str(p_info.get("джерело_тип") or p_info.get("посилання") or "").lower()
                p_has_explicit = bool(
                    p_info.get("data_origin")
                    or p_info.get("dataOrigin")
                    or p_info.get("is_modeled")
                    or p_info.get("modeled")
                    or p_info.get("is_sandbox")
                    or p_info.get("indicative")
                )
                if p_has_explicit:
                    rev_cls = _класифікувати_запис_походження(p_info, sbx_farm=sbx_farm)
                elif "господар" in p_src_type:
                    rev_cls = "sandbox_model" if sbx_farm else "real_farm"
                elif p_info.get("орієнтовна") and sbx_farm:
                    rev_cls = "sandbox_model"
                else:
                    rev_cls = _класифікувати_запис_походження(p_info, sbx_farm=sbx_farm) if p_info else "reference"
                uah_map[rev_cls] += float(rev_ha) * mult

            # Матеріали та загальні витрати
            items_ha = d_bud.get("статті_матеріалів_грн_га") if isinstance(d_bud.get("статті_матеріалів_грн_га"), dict) else {}
            mat_cls = _dominant_class(farm_resources if farm_resources is not None else budget_records)
            ops_recs = [*(op_rates or []), *(farm_cost_items or [])]
            ops_cls = _dominant_class(ops_recs if ops_recs else budget_records)
            for k_it in ("насіння", "добрива", "вапно", "захист_база", "захист_резерв"):
                val_it = items_ha.get(k_it)
                if isinstance(val_it, (int, float)) and float(val_it) > 0:
                    uah_map[mat_cls] += float(val_it) * mult
            gen_val = items_ha.get("загальні")
            if isinstance(gen_val, (int, float)) and float(gen_val) > 0:
                uah_map[ops_cls] += float(gen_val) * mult

            uah_tot = sum(uah_map.values())
            if uah_tot > 0:
                bud_block["метод"] = "за_гривнями_бюджету"
                bud_block["грн_за_походженням"] = {k: round(v, 0) for k, v in uah_map.items()}
                bud_block["усього_грн"] = round(uah_tot, 0)
                bud_block["частки_відс"] = {k: round(100.0 * v / uah_tot, 1) for k, v in uah_map.items()}
                if uah_map["sandbox_model"] > 0:
                    bud_block["основне"] = "sandbox_model"

        out["походження_бюджету"] = bud_block
        if b_sbx > 0 or (bud_block.get("грн_за_походженням") or {}).get("sandbox_model", 0) > 0:
            out["є_демо_або_модельні"] = True
            out["основне"] = "sandbox_model"

    return out


def визначити_діри_даних_поля(
    mem: ПМ.FieldMemoryView,
    профілі: dict[str, Any],
    *,
    farm_resources: list[dict[str, Any]] | None = None,
    op_rates: list[dict[str, Any]] | None = None,
    farm_cost_items: list[dict[str, Any]] | None = None,
    is_sandbox_farm: bool | None = None,
) -> list[dict[str, Any]]:
    """Визначає, яких даних господарства найбільше бракує для реального бюджету та плану (простою мовою)."""
    sbx_farm = (
        bool(is_sandbox_farm)
        if is_sandbox_farm is not None
        else ("пісочниц" in str(getattr(mem, "farm_name", "") or "").lower())
    )
    bud_prof = (профілі or {}).get("бюджет_варіанти")
    p_bud = (bud_prof.get("page") if isinstance(bud_prof, dict) and isinstance(bud_prof.get("page"), dict) else bud_prof) if isinstance(bud_prof, dict) else {}
    _, d_bud = _top_variant(p_bud if isinstance(p_bud, dict) else None)
    d_bud = d_bud or {}
    missing_bud_prices = d_bud.get("відсутні_ціни") if isinstance(d_bud.get("відсутні_ціни"), list) else []

    def _modeled_or_unknown_share(records: list[dict[str, Any]] | None) -> tuple[int, int]:
        valid = [r for r in (records or []) if isinstance(r, dict)]
        if not valid:
            return (0, 0)
        weak = 0
        for r in valid:
            cls = _класифікувати_запис_походження(r, sbx_farm=sbx_farm)
            if cls != "real_farm":
                weak += 1
        return (weak, len(valid))

    gaps: list[dict[str, Any]] = []

    res_weak, res_tot = _modeled_or_unknown_share(farm_resources)
    if missing_bud_prices or res_tot == 0 or (res_tot > 0 and res_weak / res_tot >= 0.5):
        is_mod = res_tot > 0 and not missing_bud_prices
        gaps.append({
            "код": "material_prices",
            "назва": "Ціни на насіння, добрива і засоби захисту",
            "пояснення": (
                "Більшість цін зараз умовні — внесіть фактичні ціни господарства, щоб бюджет показав справжні витрати."
                if is_mod
                else "Не вистачає власних цін на матеріали — через це витрати й грошова різниця рахуються не повністю."
            ),
            "причина": "змодельовані" if is_mod else "відсутні",
            "вплив_балів": 100,
            "вплив_на_бюджет": True,
            "розділ_кабінету": "resources.php",
        })

    farm_prices = getattr(mem, "farm_prices", None) or {}
    has_real_crop_price = False
    if isinstance(farm_prices, dict) and farm_prices:
        for v in farm_prices.values():
            if isinstance(v, (int, float)) and float(v) > 0:
                has_real_crop_price = True
                break
            if isinstance(v, dict):
                num_v = v.get("price") if v.get("price") is not None else v.get("ціна")
                orig_v = str(v.get("data_origin") or "").lower()
                if isinstance(num_v, (int, float)) and float(num_v) > 0 and not any(t in orig_v for t in _MODELED_TOKENS):
                    has_real_crop_price = True
                    break
    if not has_real_crop_price:
        is_mod_cp = isinstance(farm_prices, dict) and bool(farm_prices)
        gaps.append({
            "код": "crop_prices",
            "назва": "Власні ціни продажу врожаю",
            "пояснення": (
                "Використовуються орієнтовні або умовні ціни врожаю — заміна на реальні ціни реалізації одразу уточнює виручку."
                if is_mod_cp
                else "Немає власних цін продажу врожаю господарства — виручка й грошова різниця залежать від довідникових значень."
            ),
            "причина": "змодельовані" if is_mod_cp else "відсутні",
            "вплив_балів": 95,
            "вплив_на_бюджет": True,
            "розділ_кабінету": "planning.php",
        })

    rate_weak, rate_tot = _modeled_or_unknown_share(op_rates)
    if rate_tot == 0 or (rate_tot > 0 and rate_weak / rate_tot >= 0.5):
        is_mod_rt = rate_tot > 0
        gaps.append({
            "код": "machine_rates",
            "назва": "Розцінки на роботу власної техніки",
            "пояснення": (
                "Розцінки на роботи переважно умовні — внесіть фактичну вартість гектара чи пального для точнішої собівартості."
                if is_mod_rt
                else "Не вказані власні розцінки на механізовані роботи — бюджет не бачить повної вартості операцій."
            ),
            "причина": "змодельовані" if is_mod_rt else "відсутні",
            "вплив_балів": 85,
            "вплив_на_бюджет": True,
            "розділ_кабінету": "resources.php",
        })

    if not getattr(mem, "soil_zones", None):
        gaps.append({
            "код": "soil_analysis",
            "назва": "Аналізи ґрунту по полях",
            "пояснення": "Без протоколів ґрунту норми добрив і обмеження по кислотності рахуються обережніше й менш точно.",
            "причина": "відсутні",
            "вплив_балів": 75,
            "вплив_на_бюджет": False,
            "розділ_кабінету": "campaign.php",
        })

    if not getattr(mem, "yield_history", None):
        gaps.append({
            "код": "yield_history",
            "назва": "Історія врожайності за минулі роки",
            "пояснення": "Немає фактичної врожайності господарства — прогноз виручки спирається лише на загальні орієнтири.",
            "причина": "відсутні",
            "вплив_балів": 70,
            "вплив_на_бюджет": True,
            "розділ_кабінету": "history.php",
        })

    if not getattr(mem, "crop_history", None):
        gaps.append({
            "код": "crop_history",
            "назва": "Історія попередників по полях",
            "пояснення": "Без переліку минулих культур складніше точно перевірити чергування культур і хвороби.",
            "причина": "відсутні",
            "вплив_балів": 65,
            "вплив_на_бюджет": False,
            "розділ_кабінету": "history.php",
        })

    j_atom = (getattr(mem, "atoms", None) or {}).get("operations.journal_present")
    if not bool(j_atom and j_atom.value):
        gaps.append({
            "код": "operations_journal",
            "назва": "Журнал робіт і внесених засобів захисту",
            "пояснення": "Без журналу робіт не можна точно перевірити післядію гербіцидів і порівняти план із фактом.",
            "причина": "відсутні",
            "вплив_балів": 55,
            "вплив_на_бюджет": False,
            "розділ_кабінету": "history.php",
        })

    gaps.sort(key=lambda g: (-int(g["вплив_балів"]), str(g["код"])))
    return gaps


def звести_топ_діри_даних_господарства(
    gaps_by_field: dict[str, list[dict[str, Any]]],
    *,
    field_names: dict[str, str] | None = None,
    top_n: int = 3,
) -> list[dict[str, Any]]:
    """Зводить діри даних по всіх полях господарства й повертає топ-N із найбільшим впливом."""
    total_fields = len(gaps_by_field or {})
    if total_fields == 0:
        return []
    grouped: dict[str, dict[str, Any]] = {}
    fnames = field_names or {}
    for fid, g_list in (gaps_by_field or {}).items():
        if not isinstance(g_list, list):
            continue
        seen_codes: set[str] = set()
        for g in g_list:
            if not isinstance(g, dict) or not g.get("код"):
                continue
            code = str(g["код"])
            if code in seen_codes:
                continue
            seen_codes.add(code)
            slot = grouped.setdefault(code, {
                "код": code,
                "назва": str(g.get("назва") or code),
                "пояснення": str(g.get("пояснення") or ""),
                "причина": str(g.get("причина") or "відсутні"),
                "вплив_на_бюджет": bool(g.get("вплив_на_бюджет")),
                "розділ_кабінету": str(g.get("розділ_кабінету") or ""),
                "вага_сума": 0.0,
                "кількість_полів": 0,
                "приклади_полів": [],
            })
            slot["вага_сума"] += float(g.get("вплив_балів") or 0.0)
            slot["кількість_полів"] += 1
            if g.get("причина") == "відсутні":
                slot["причина"] = "відсутні"
            disp_name = str(fnames.get(fid) or fid)
            if len(slot["приклади_полів"]) < 5:
                slot["приклади_полів"].append(disp_name)

    ranked: list[dict[str, Any]] = []
    for slot in grouped.values():
        cnt = int(slot["кількість_полів"])
        avg_w = slot["вага_сума"] / cnt if cnt else 0.0
        score = round(avg_w * (cnt / total_fields), 1)
        ranked.append({
            "код": slot["код"],
            "назва": slot["назва"],
            "пояснення": slot["пояснення"],
            "причина": slot["причина"],
            "вплив_на_бюджет": slot["вплив_на_бюджет"],
            "розділ_кабінету": slot["розділ_кабінету"],
            "кількість_полів": cnt,
            "всього_полів": total_fields,
            "частка_полів_відс": round(100.0 * cnt / total_fields, 1),
            "рейтинг_впливу": score,
            "приклади_полів": slot["приклади_полів"],
        })

    ranked.sort(key=lambda x: (-float(x["рейтинг_впливу"]), -int(x["кількість_полів"]), str(x["код"])))
    return ranked[:max(1, int(top_n))]


def побудувати_html_досьє_точки1(
    поля_аудити: list[dict[str, Any]],
    *,
    заголовок: str = "Точка рішення №1 · Перевірка 6 контрольних полів",
    дата: str = "2026-12-19",
) -> str:
    """Формує самодостатнє офлайн HTML-досьє «число → джерело» для рецензії Власника."""
    e = html.escape
    total_fields = len(поля_аудити)
    with_soil = sum(1 for f in поля_аудити if f.get("має_аналіз_ґрунту") is True)
    without_soil = sum(1 for f in поля_аудити if f.get("має_аналіз_ґрунту") is False)
    peat_cnt = sum(1 for f in поля_аудити if f.get("торф"))
    total_rows = sum(int(f.get("всього_рядків") or 0) for f in поля_аудити)
    known_rows = sum(int(f.get("фактів") or 0) + int(f.get("формул") or 0) + int(f.get("орієнтовних") or 0) for f in поля_аудити)
    pct_known = f"{(100.0 * known_rows / total_rows):.0f}%" if total_rows > 0 else "немає даних"

    stages = sorted({r["етап"] for f in поля_аудити for r in (f.get("рядки") or [])})
    field_opts = "".join(
        f'<option value="{e(str(i))}">{e(f.get("господарство", ""))} · {e(f.get("назва_поля", ""))}</option>'
        for i, f in enumerate(поля_аудити)
    )
    stage_opts = "".join(f'<option value="{e(st)}">{e(st)}</option>' for st in stages)

    status_cls = {
        STATUS_FACT: "st-fact",
        STATUS_FORMULA: "st-formula",
        STATUS_APPROX: "st-approx",
        STATUS_MISSING: "st-miss",
    }

    cards_html: list[str] = []
    for i, f in enumerate(поля_аудити):
        badges: list[str] = []
        if f.get("архетип"):
            badges.append(f'<span class="badge b-arch">{e(str(f["архетип"]))}</span>')
        if f.get("має_аналіз_ґрунту") is False:
            badges.append('<span class="badge b-miss">Без аналізу ґрунту</span>')
        elif f.get("має_аналіз_ґрунту") is True:
            badges.append('<span class="badge b-ok">Є аналіз ґрунту</span>')
        if f.get("торф"):
            badges.append('<span class="badge b-warn">Торфовище (Mn/Cu листково)</span>')
        if f.get("частковий_бюджет"):
            badges.append('<span class="badge b-warn">Частковий бюджет</span>')
        area_s = _fmt_val(f.get("площа_га"), unit="га", digits=1) if f.get("площа_га") is not None else "площа невідома"

        trs = []
        for r in f.get("рядки") or []:
            st = str(r.get("статус") or STATUS_MISSING)
            trs.append(
                f'<tr data-stage="{e(str(r.get("етап", "")))}" data-status="{e(st)}">'
                f'<td>{e(str(r.get("етап", "")))}</td>'
                f'<td>{e(str(r.get("показник", "")))}</td>'
                f'<td class="num"><b>{e(str(r.get("відображення", "немає даних")))}</b></td>'
                f'<td>{e(str(r.get("джерело", "")))}</td>'
                f'<td><span class="pill {status_cls.get(st, "st-miss")}">{e(st)}</span></td>'
                f"</tr>"
            )
        warn_html = ""
        if f.get("попередження"):
            warn_html = '<ul class="warns">' + "".join(f"<li>{e(str(w))}</li>" for w in f["попередження"]) + "</ul>"
        collect_html = ""
        if f.get("що_зібрати"):
            collect_html = (
                '<div class="collect"><strong>Що зібрати:</strong> '
                + e("; ".join(str(x) for x in f["що_зібрати"][:12]))
                + "</div>"
            )
        cards_html.append(
            f'<section class="field-card" data-field-idx="{i}">'
            f'<div class="fhead"><div><h2>{e(str(f.get("назва_поля", "")))}</h2>'
            f'<p class="meta">{e(str(f.get("господарство", "")))} · {e(area_s)} · '
            f'рядків: {int(f.get("всього_рядків") or 0)} (фактів {int(f.get("фактів") or 0)}, '
            f'формул {int(f.get("формул") or 0)}, орієнтовних {int(f.get("орієнтовних") or 0)}, '
            f'немає даних {int(f.get("немає_даних") or 0)})</p></div>'
            f'<div class="badges">{"".join(badges)}</div></div>'
            f"{warn_html}"
            f'<div class="twrap"><table><thead><tr><th>Етап</th><th>Показник</th><th class="num">Значення</th><th>Джерело / формула</th><th>Статус</th></tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>'
            f"{collect_html}</section>"
        )

    return f"""<!doctype html>
<html lang="uk">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(заголовок)}</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{ font-family: Arial, "Segoe UI", sans-serif; margin: 0; padding: 18px 22px; background: #f6f7f2; color: #1f2a22; font-size: 13px; line-height: 1.42; }}
  .head {{ display: flex; justify-content: space-between; align-items: baseline; flex-wrap: wrap; gap: 8px; border-bottom: 2px solid #355d35; padding-bottom: 8px; margin-bottom: 14px; }}
  h1 {{ margin: 0; font-size: 21px; color: #1c3d28; }}
  .meta {{ margin: 2px 0 0; font-size: 12px; color: #546357; }}
  .kpi {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin-bottom: 12px; }}
  .kpi div {{ background: #fff; border: 1px solid #d8e1d5; border-radius: 8px; padding: 8px 12px; }}
  .kpi b {{ display: block; font-size: 18px; color: #1c3d28; margin-top: 2px; }}
  .filters {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin-bottom: 14px; background: #fff; border: 1px solid #d8e1d5; border-radius: 8px; padding: 9px 12px; }}
  .filters select, .filters button {{ font: inherit; font-size: 12px; padding: 6px 10px; border: 1px solid #bdc9ba; border-radius: 6px; background: #fafcf9; color: #1f2a22; cursor: pointer; }}
  .filters button.primary {{ background: #355d35; color: #fff; border-color: #355d35; font-weight: 600; }}
  .field-card {{ background: #fff; border: 1px solid #d8e1d5; border-radius: 10px; padding: 14px 16px; margin-bottom: 14px; }}
  .fhead {{ display: flex; justify-content: space-between; align-items: flex-start; flex-wrap: wrap; gap: 8px; margin-bottom: 8px; }}
  .fhead h2 {{ margin: 0; font-size: 17px; color: #1c3d28; }}
  .badges {{ display: flex; flex-wrap: wrap; gap: 6px; }}
  .badge {{ font-size: 11px; font-weight: 600; padding: 3px 8px; border-radius: 999px; background: #eef3ec; color: #2d4c33; }}
  .b-warn {{ background: #fdf3dc; color: #7a4c0b; }}
  .b-miss {{ background: #f3efeb; color: #645448; }}
  .b-ok {{ background: #e6f2e8; color: #20572c; }}
  .warns {{ margin: 6px 0 8px; padding-left: 18px; color: #7a4c0b; font-size: 12px; }}
  .twrap {{ overflow-x: auto; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  th, td {{ border-bottom: 1px solid #e5ece3; padding: 6px 8px; text-align: left; vertical-align: top; }}
  th {{ background: #eef4ec; color: #25402a; position: sticky; top: 0; }}
  td.num, th.num {{ text-align: right; white-space: nowrap; font-variant-numeric: tabular-nums; }}
  .pill {{ display: inline-block; font-size: 11px; font-weight: 600; padding: 2px 7px; border-radius: 5px; white-space: nowrap; }}
  .st-fact {{ background: #e3f0e5; color: #1e5729; }}
  .st-formula {{ background: #e7eef4; color: #244a68; }}
  .st-approx {{ background: #fdf2da; color: #7b4d0b; }}
  .st-miss {{ background: #f1efec; color: #625d56; }}
  .collect {{ margin-top: 8px; padding: 7px 10px; background: #f7f9f5; border-left: 3px solid #355d35; font-size: 12px; color: #314034; }}
  @media print {{ .filters {{ display: none; }} body {{ background: #fff; padding: 0; }} .field-card {{ break-inside: avoid; }} }}
</style>
</head>
<body>
  <div class="head">
    <div>
      <h1>{e(заголовок)}</h1>
      <p class="meta">FieldFactor · рецензія Власника · {e(дата)} · Відсутні дані чесно позначено «немає даних» (ніколи не 0)</p>
    </div>
  </div>
  <div class="kpi">
    <div>Контрольних полів<b>{total_fields}</b></div>
    <div>З аналізом ґрунту<b>{with_soil}</b></div>
    <div>Без аналізу ґрунту<b>{without_soil}</b></div>
    <div>Торфових полів<b>{peat_cnt}</b></div>
    <div>Показників із джерелом<b>{e(pct_known)}</b></div>
  </div>
  <div class="filters">
    <select id="f-field" aria-label="Поле"><option value="">Усі поля ({total_fields})</option>{field_opts}</select>
    <select id="f-stage" aria-label="Етап"><option value="">Усі етапи (S0–S7)</option>{stage_opts}</select>
    <select id="f-status" aria-label="Статус">
      <option value="">Усі статуси</option>
      <option value="факт">факт</option>
      <option value="формула">формула</option>
      <option value="орієнтовно">орієнтовно</option>
      <option value="немає даних">немає даних</option>
    </select>
    <button type="button" id="f-reset">Скинути</button>
    <button type="button" class="primary" onclick="window.print()">Друкувати / PDF</button>
  </div>
  {"".join(cards_html)}
<script>
(function(){{
  const ff = document.getElementById('f-field');
  const fs = document.getElementById('f-stage');
  const fst = document.getElementById('f-status');
  function apply() {{
    const fv = ff.value, sv = fs.value, stv = fst.value;
    document.querySelectorAll('.field-card').forEach(card => {{
      const showCard = !fv || card.dataset.fieldIdx === fv;
      card.hidden = !showCard;
      if (!showCard) return;
      card.querySelectorAll('tbody tr').forEach(tr => {{
        const okS = !sv || tr.dataset.stage === sv;
        const okSt = !stv || tr.dataset.status === stv;
        tr.hidden = !(okS && okSt);
      }});
    }});
  }}
  [ff, fs, fst].forEach(el => el.addEventListener('change', apply));
  document.getElementById('f-reset').addEventListener('click', () => {{ ff.value = ''; fs.value = ''; fst.value = ''; apply(); }});
}})();
</script>
</body>
</html>"""
