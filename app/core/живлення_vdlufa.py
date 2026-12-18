# -*- coding: utf-8 -*-
"""Методика живлення Німеччина (TLLLR Thüringen / VDLUFA — Düngung P, K, Mg).

Першоджерело:
  `робота/_задачі/2026-12-12_підсилення_ядра/ДОВІДНИКИ_ДЛЯ_КОДЕКСУ/TLLLR Thüringen — Düngung P K Mg за VDLUFA (класи A-E, пороги за групами ґрунту).pdf`
  • Tabelle 3 (PDF с. 4): перерахунок елемент → оксид (P→P2O5 2.291; K→K2O 1.205; Mg→MgO 1.658).
  • Tabelle 4 (PDF с. 5): Gehaltsklassen CAL-P (mg P/100 g) та надбавки/знижки до виносу (kg P2O5/ha);
  • Tabelle 6 (PDF с. 6): Gehaltsklassen CAL-K (mg K/100 g) по 6 групах ґрунту (S, l'S, lS, sL/uL/L, t'L/T, Mo) та kg K2O/ha;
  • Tabelle 8 (PDF с. 8): Gehaltsklassen CaCl2-Mg (mg Mg/100 g) по 6 групах ґрунту — вимагає витяжку CaCl2!
  • Übersicht 1, 3 (PDF с. 9, 11): точний винос Пшениці озимої та Ріпаку озимого в елементній формі (kg/dt FM).
  • Обсяг: P₂O₅, K₂O, MgO (N у цьому довіднику відсутній → «невідомо»; Mg з іншої витяжки → «не з'ясовано»).
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_vdlufa/2.0"

# Tabelle 3 (PDF с. 4): коефіцієнти перерахунку елемент -> оксид
_P_TO_P2O5 = 2.291
_K_TO_K2O = 1.205
_MG_TO_MGO = 1.658

# Tabelle 4 (PDF с. 5): CAL-Phosphor (mg P/100 g) -> (верхня_межа, надбавка_P2O5_кг_га, клас)
_P_CAL_CLASSES: list[tuple[float, float, str]] = [
    (2.5, +57.0, "A"),
    (5.0, +34.0, "B"),
    (7.5, 0.0, "C"),
    (10.0, -57.0, "D"),
    (1e9, 0.0, "E"),
]

# Tabelle 6 (PDF с. 6): CAL-Kalium (mg K/100 g) по 6 групах ґрунту -> (верхня_межа, надбавка_K2O_кг_га, клас)
_K_CAL_BY_GROUP: dict[int, list[tuple[float, float, str]]] = {
    1: [(2.9, +84.0, "A"), (6.9, +54.0, "B"), (10.9, 0.0, "C"), (15.9, 0.0, "D"), (1e9, -72.0, "E")],
    2: [(3.9, +102.0, "A"), (7.9, +54.0, "B"), (11.9, 0.0, "C"), (18.9, -42.0, "D"), (1e9, 0.0, "E")],
    3: [(4.9, +120.0, "A"), (9.9, +60.0, "B"), (14.9, 0.0, "C"), (22.9, -72.0, "D"), (1e9, 0.0, "E")],
    4: [(5.9, +120.0, "A"), (10.9, +60.0, "B"), (16.9, 0.0, "C"), (25.9, -84.0, "D"), (1e9, 0.0, "E")],
    5: [(7.9, +120.0, "A"), (14.9, +60.0, "B"), (23.9, 0.0, "C"), (36.9, -72.0, "D"), (1e9, 0.0, "E")],
    6: [(4.9, +84.0, "A"), (9.9, +54.0, "B"), (16.9, 0.0, "C"), (24.9, 0.0, "D"), (1e9, 0.0, "E")],
}

# Tabelle 8 (PDF с. 8): CaCl2-Magnesium (mg Mg/100 g) по групах -> (верхня_межа, надбавка_MgO_кг_га, клас)
_MG_BY_GROUP: dict[int, list[tuple[float, float, str]]] = {
    1: [(2.0, +80.0, "A"), (3.5, +50.0, "B"), (5.0, +30.0, "C"), (1e9, 0.0, "D+E")],
    2: [(2.5, +80.0, "A"), (4.5, +50.0, "B"), (6.5, +30.0, "C"), (1e9, 0.0, "D+E")],
    3: [(3.0, +70.0, "A"), (5.5, +45.0, "B"), (8.0, +25.0, "C"), (1e9, 0.0, "D+E")],
    4: [(4.0, +70.0, "A"), (7.5, +45.0, "B"), (11.0, +25.0, "C"), (1e9, 0.0, "D+E")],
    5: [(5.0, +60.0, "A"), (9.5, +40.0, "B"), (14.0, +20.0, "C"), (1e9, 0.0, "D+E")],
    6: [(2.0, +80.0, "A"), (3.5, +50.0, "B"), (5.0, +30.0, "C"), (1e9, 0.0, "D+E")],
}

# Винос основної продукції на 1 т FM (Übersicht 1 PDF с. 9, Übersicht 3 PDF с. 11: kg/dt × 10 × Tabelle 3)
_REMOVAL_KG_T: dict[str, dict[str, float]] = {
    "Пшениця озима": {
        "P2O5": 0.35 * 10.0 * _P_TO_P2O5,  # 8.0185 кг P2O5/т
        "K2O": 0.50 * 10.0 * _K_TO_K2O,    # 6.025 кг K2O/т
        "MgO": 0.12 * 10.0 * _MG_TO_MGO,   # 1.9896 кг MgO/т
    },
    "Ріпак озимий": {
        "P2O5": 0.78 * 10.0 * _P_TO_P2O5,  # 17.8698 кг P2O5/т
        "K2O": 0.83 * 10.0 * _K_TO_K2O,    # 10.0015 кг K2O/т
        "MgO": 0.30 * 10.0 * _MG_TO_MGO,   # 4.974 кг MgO/т
    },
}


def _soil_group(зона: dict[str, Any]) -> int:
    """Визначає групу ґрунту TLLLR (1..6) за текстурою або OM."""
    om = зона.get("OM")
    if isinstance(om, (int, float)) and float(om) >= 15.0:
        return 6
    tx = str(зона.get("текстура") or "").lower()
    if ("sand" in tx and "loam" not in tx) or ("піс" in tx and "суп" not in tx):
        return 1
    if "loamy sand" in tx or "супіс" in tx:
        return 2
    if "clay" in tx or "глин" in tx:
        return 5
    return 4


def _lookup(tbl: list[tuple[float, float, str]], val: float) -> tuple[float, str]:
    for hi, adj, cls in tbl:
        if val <= hi:
            return adj, cls
    return 0.0, "E"


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    мірило_т_га: float | None,
    стратегія: str = "Підтримання",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує P₂O₅, K₂O, MgO (кг/га) строго за TLLLR Thüringen / VDLUFA."""
    елементи: dict[str, dict[str, Any]] = {
        "N": {"норма": None, "стан": "невідомо", "чому": "методика TLLLR VDLUFA охоплює лише P, K, Mg (N — не з'ясовано)"},
    }
    позначки: list[str] = ["Джерело: TLLLR Thüringen — Düngung P, K, Mg за VDLUFA (PDF с. 3–11)"]
    if мірило_т_га is None or мірило_т_га <= 0:
        return {"версія_правил": ВЕРСІЯ_ПРАВИЛ, "елементи": {}, "стан": "невідомо", "чому": "немає мірила поля"}

    grp = _soil_group(зона)
    rem = _REMOVAL_KG_T.get(культура)

    # P2O5 (Tabelle 4 PDF с. 5: виключно CAL-P без тихої підміни іншими витяжками)
    p_cal = зона.get("P_cal")
    p_method = str(зона.get("P_метод") or "").strip().lower()
    if p_cal is not None and (not p_method or p_method == "cal"):
        p_100g = float(p_cal)
        p_note = f"CAL-P {p_100g:.1f} mg/100g"
    else:
        p_100g = None
        p_note = ""

    if p_100g is None:
        msg_p = (
            f"несумісна витяжка P ({p_method}) для методики Німеччина TLLLR/VDLUFA (потрібен CAL-P)"
            if (p_method and p_method != "cal")
            else "немає аналізу CAL-P (перерахунку з інших витяжок у TLLLR немає)"
        )
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": msg_p}
    else:
        adj_p, cls_p = _lookup(_P_CAL_CLASSES, p_100g)
        if cls_p in ("D", "E"):
            # Виноски 2–3 (PDF 5): у класах D і E мінеральне внесення P не рекомендується
            dose_p: float | None = 0.0
            p_src = f"TLLLR Tabelle 4 PDF 5 (клас {cls_p}: без мінерального P)"
        elif rem is None:
            if стратегія == "Достатність":
                dose_p = max(0.0, adj_p)
                p_src = f"TLLLR Tabelle 4 PDF 5 (клас {cls_p}, {p_note})"
            else:
                dose_p = None
                p_src = f"виносу для «{культура}» немає у TLLLR Übersicht 1/3"
        else:
            entzug_p = rem["P2O5"] * мірило_т_га
            if стратегія == "Достатність":
                dose_p = max(0.0, adj_p)
            elif стратегія == "Підтримання":
                dose_p = max(0.0, adj_p, entzug_p)
            else:
                dose_p = max(0.0, entzug_p + adj_p)
            p_src = f"TLLLR Tabelle 4 + Übersicht 1 PDF 5,9 (клас {cls_p}, {p_note})"

        if dose_p is None:
            елементи["P2O5"] = {"норма": None, "стан": "не з'ясовано", "чому": p_src}
        else:
            елементи["P2O5"] = {"норма": round(dose_p, 1), "стан": "пораховано", "джерело": p_src}

    # K2O (Tabelle 6 PDF с. 6: CAL-K)
    k_cal = зона.get("K_cal")
    k_ppm = зона.get("K")
    if k_cal is not None:
        k_100g = float(k_cal)
        k_note = f"CAL-K {k_100g:.1f} mg/100g"
    elif k_ppm is not None:
        k_100g = float(k_ppm) / 10.0
        k_note = f"примітка: використано K {k_100g:.1f} mg/100g (таблиця вимагає CAL-K)"
    else:
        k_100g = None
        k_note = ""

    if k_100g is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу K"}
    else:
        adj_k, cls_k = _lookup(_K_CAL_BY_GROUP[grp], k_100g)
        if cls_k == "E":
            dose_k: float | None = 0.0
            k_src = f"TLLLR Tabelle 6 PDF 6 (група {grp}, клас E: без внесення)"
        elif rem is None:
            if стратегія == "Достатність":
                dose_k = max(0.0, adj_k)
                k_src = f"TLLLR Tabelle 6 PDF 6 (група {grp}, клас {cls_k}, {k_note})"
            else:
                dose_k = None
                k_src = f"виносу для «{культура}» немає у TLLLR Übersicht 1/3"
        else:
            entzug_k = rem["K2O"] * мірило_т_га
            if стратегія == "Достатність":
                dose_k = max(0.0, adj_k)
            elif стратегія == "Підтримання":
                dose_k = max(0.0, adj_k, entzug_k)
            else:
                dose_k = max(0.0, entzug_k + adj_k)
            k_src = f"TLLLR Tabelle 6 + Übersicht 3 PDF 6,11 (група {grp}, клас {cls_k}, {k_note})"

        if dose_k is None:
            елементи["K2O"] = {"норма": None, "стан": "не з'ясовано", "чому": k_src}
        else:
            елементи["K2O"] = {"норма": round(dose_k, 1), "стан": "пораховано", "джерело": k_src}

    # MgO (Tabelle 8 PDF с. 8: СТРОГО витяжка CaCl2-Mg; інша витяжка -> «не з'ясовано», не 0)
    mg_cacl2 = зона.get("Mg_CaCl2")
    mg_method = str(зона.get("Mg_метод") or "").lower()
    if mg_cacl2 is not None:
        mg_100g = float(mg_cacl2)
    elif зона.get("Mg") is not None and "cacl2" in mg_method:
        mg_100g = float(зона["Mg"]) / 10.0
    else:
        mg_100g = None

    if mg_100g is None:
        why_mg = (
            "Tabelle 8 вимагає витяжку CaCl2-Mg; інша витяжка не підлягає перерахунку в TLLLR"
            if зона.get("Mg") is not None
            else "немає аналізу CaCl2-Mg"
        )
        елементи["MgO"] = {"норма": None, "стан": "не з'ясовано", "чому": why_mg}
    else:
        adj_mg, cls_mg = _lookup(_MG_BY_GROUP[grp], mg_100g)
        if cls_mg == "D+E":
            dose_mg: float | None = 0.0
            mg_src = f"TLLLR Tabelle 8 PDF 8 (група {grp}, клас D+E: без внесення)"
        elif rem is None:
            if стратегія == "Достатність":
                dose_mg = max(0.0, adj_mg)
                mg_src = f"TLLLR Tabelle 8 PDF 8 (група {grp}, клас {cls_mg})"
            else:
                dose_mg = None
                mg_src = f"виносу для «{культура}» немає у TLLLR Übersicht 1/3"
        else:
            entzug_mg = rem["MgO"] * мірило_т_га
            if стратегія == "Достатність":
                dose_mg = max(0.0, adj_mg)
            elif стратегія == "Підтримання":
                dose_mg = max(0.0, adj_mg, entzug_mg)
            else:
                dose_mg = max(0.0, entzug_mg + adj_mg)
            mg_src = f"TLLLR Tabelle 8 + Übersicht 3 PDF 8,11 (група {grp}, клас {cls_mg})"

        if dose_mg is None:
            елементи["MgO"] = {"норма": None, "стан": "не з'ясовано", "чому": mg_src}
        else:
            елементи["MgO"] = {"норма": round(dose_mg, 1), "стан": "пораховано", "джерело": mg_src}

    if вапно_ядра is not None:
        елементи["вапно"] = dict(вапно_ядра, джерело="Єдине ядро вапнування (живлення_книги.py / liming.py)")
    else:
        елементи["вапно"] = {"норма": None, "стан": "невідомо", "чому": "методика не тримає власного калькулятора вапна"}

    return {
        "версія_правил": ВЕРСІЯ_ПРАВИЛ,
        "елементи": елементи,
        "стан": "пораховано",
        "позначки": позначки,
    }
