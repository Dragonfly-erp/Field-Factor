# -*- coding: utf-8 -*-
"""Методика живлення Kansas State (K-State Extension MF-2586 — точна звірка з PDF/MF2586.txt).

Першоджерело: K-State Research and Extension Publication MF-2586 (робота/_джерела/2026-12-15_довідники_скачано/MF2586.txt):
  • N (PDF с. 5–8): N = (ie / fe) × EY − se × Profile_NO3 − (%SOM × som_credit), мін. 30 lb N/ac;
    Кукурудза ie=0.88 (богара)/0.84 (полив), Пшениця ie=1.45; fe=0.55 (розкидання)/0.65 (стрічка/інжекція);
    se=1.0 (середня текстура)/0.7 (груба/піщана); SOM=20 (кук.) / 10 (пш.) lb/ac; default NO3=30 lb/ac.
  • P2O5 (PDF с. 11–14): Mehlich-3 (Bray-1 еквівалентний; Olsen × 1.6); таблиці достатності (0–8, 9–15, 16–20, 21–30, 31+);
    Build-Maintenance (4 р.): ((20 − P) × 18) / 4 + винос (Table 1: Кук. 0.33, Пш. 0.50, Соя 0.80 lb/bu); >30 ppm = 0.
  • K2O (PDF с. 23–26): таблиці достатності (0–40, 41–80, 81–130, 131–160, 161+);
    Build-Maintenance (4 р.): ((130 − K) × 9) / 4 + винос (Table 1: Кук. 0.26, Пш. 0.30, Соя 1.40 lb/bu); >160 ppm = 0.
  • Вапно: єдине ядро (`живлення_книги.py` / `liming.py`). Стеля азоту: ЖВ-040 у `живлення_правила.py`.
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_kansas/2.0"
_LB_ACRE_TO_KG_HA = 1.12085116
_BU_CORN_KG = 25.4011727
_BU_WHEAT_SOY_KG = 27.2155422

# N формула (MF2586 с. 5–8): (ie_dry, som_credit, kg_bu, p_rem_lb_bu, k_rem_lb_bu)
_KSTATE_META: dict[str, tuple[float, float, float, float, float]] = {
    "Кукурудза": (0.88, 20.0, _BU_CORN_KG, 0.33, 0.26),        # Table 1 (P/K removal) + p. 5–8 (N)
    "Пшениця озима": (1.45, 10.0, _BU_WHEAT_SOY_KG, 0.50, 0.30),
    "Соя": (0.0, 0.0, _BU_WHEAT_SOY_KG, 0.80, 1.40),
}

# Таблиці достатності P2O5 (lb/ac) за очікуваним урожаєм (bu/ac) і класами M-3: VL(0-8), L(9-15), M(16-20)
_P_SUFF_TABLES: dict[str, tuple[tuple[float, ...], dict[str, tuple[float, ...]]]] = {
    "Кукурудза": ((80, 120, 160, 200, 240), {
        "VL": (55, 60, 65, 70, 80), "L": (25, 30, 35, 35, 40), "M": (15, 15, 15, 15, 15),
    }),  # PDF с. 11
    "Пшениця озима": ((30, 40, 50, 60, 70), {
        "VL": (45, 50, 55, 55, 60), "L": (25, 25, 25, 30, 30), "M": (15, 15, 15, 15, 15),
    }),  # PDF с. 12
    "Соя": ((40, 50, 60, 70, 80), {
        "VL": (60, 65, 70, 75, 75), "L": (30, 30, 35, 35, 40), "M": (15, 15, 15, 15, 15),
    }),  # PDF с. 14
}

# Таблиці достатності K2O (lb/ac): VL(0-40), L(41-80), M(81-130)
_K_SUFF_TABLES: dict[str, tuple[tuple[float, ...], dict[str, tuple[float, ...]]]] = {
    "Кукурудза": ((80, 120, 160, 200, 240), {
        "VL": (75, 85, 90, 95, 105), "L": (50, 50, 55, 60, 65), "M": (15, 20, 20, 20, 25),
    }),  # PDF с. 23
    "Пшениця озима": ((30, 40, 50, 60, 70), {
        "VL": (60, 60, 65, 65, 65), "L": (35, 40, 40, 40, 40), "M": (15, 15, 15, 15, 15),
    }),  # PDF с. 24
    "Соя": ((30, 40, 50, 60, 70), {
        "VL": (65, 70, 75, 85, 90), "L": (40, 45, 50, 50, 55), "M": (15, 15, 20, 20, 20),
    }),  # PDF с. 26
}


def _nearest_yield_idx(cols: tuple[float, ...], bu_ac: float) -> int:
    return min(range(len(cols)), key=lambda i: abs(cols[i] - bu_ac))


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    мірило_т_га: float | None,
    стратегія: str = "Достатність",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує норми N, P₂O₅, K₂O (кг/га) за точною методикою K-State MF-2586."""
    елементи: dict[str, dict[str, Any]] = {}
    if мірило_т_га is None or мірило_т_га <= 0:
        return {"версія_правил": ВЕРСІЯ_ПРАВИЛ, "елементи": {}, "стан": "невідомо", "чому": "немає мірила поля"}

    cp = _KSTATE_META.get(культура)
    if not cp:
        for k in ("N", "P2O5", "K2O"):
            елементи[k] = {"норма": None, "стан": "невідомо", "чому": f"немає в MF-2586 для «{культура}»"}
        return {"версія_правил": ВЕРСІЯ_ПРАВИЛ, "елементи": елементи, "стан": "невідомо"}

    ie_dry, som_cred, kg_bu, p_rem_bu, k_rem_bu = cp
    bu_acre = (мірило_т_га * 1000.0 / kg_bu) * 0.40468564224

    # 1. N (MF2586 PDF с. 5–8): N = (ie / fe) * EY - se * Profile_NO3 - (%SOM * som_cred), min 30 lb/ac
    if ie_dry == 0.0:
        елементи["N"] = {"норма": 0.0, "стан": "пораховано", "джерело": "MF-2586: бобові, 0 кг N/га"}
    else:
        fe = 0.55  # базово розкидання (0.65 — стрічка/інжекція)
        tx = str(зона.get("текстура") or "").lower()
        se = 0.7 if ("sand" in tx or "піс" in tx) else 1.0
        om = float(зона["OM"]) if isinstance(зона.get("OM"), (int, float)) else 0.0
        no3_lb = float(зона["NO3"]) * 0.3 * 8.0 if isinstance(зона.get("NO3"), (int, float)) else 30.0
        n_lb = max(30.0, (ie_dry / fe) * bu_acre - se * no3_lb - om * som_cred)
        елементи["N"] = {"норма": round(n_lb * _LB_ACRE_TO_KG_HA, 1), "стан": "пораховано", "джерело": f"MF-2586 с. 5–8: ({ie_dry}/{fe})×EY − {se}×NO3 − {som_cred}×OM"}

    # 2. P2O5 (MF2586 PDF с. 11–14): M-3 або Bray-1 (без тихої конверсії Olsen × 1.6)
    p_method = str(зона.get("P_метод") or "").strip().lower()
    p_m3 = зона.get("P_m3") if зона.get("P_m3") is not None else зона.get("P_bray")
    if p_method in ("olsen", "cal", "kirsanov", "chirikov", "unknown", "egner_riehm"):
        елементи["P2O5"] = {
            "норма": None,
            "стан": "невідомо",
            "чому": f"несумісна витяжка P ({p_method}) для методики Kansas (потрібен Mehlich-3 або Bray-1)",
        }
    elif p_m3 is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу P (Mehlich-3 або Bray-1)"}
    else:
        pv = float(p_m3)
        y_cols, p_tbl = _P_SUFF_TABLES[культура]
        yi = _nearest_yield_idx(y_cols, bu_acre)
        suff_lb = p_tbl["VL"][yi] if pv <= 8 else p_tbl["L"][yi] if pv <= 15 else p_tbl["M"][yi] if pv <= 20 else 0.0
        suff_kg = suff_lb * _LB_ACRE_TO_KG_HA
        rem_p = bu_acre * p_rem_bu * _LB_ACRE_TO_KG_HA
        build_p = (max(0.0, (20.0 - pv) * 18.0) / 4.0) * _LB_ACRE_TO_KG_HA + rem_p if pv <= 30 else 0.0
        if pv > 30:
            dose_p = 0.0
        elif стратегія == "Достатність":
            dose_p = suff_kg
        elif стратегія == "Підтримання":
            dose_p = max(suff_kg, rem_p)
        else:
            dose_p = max(suff_kg, build_p)
        елементи["P2O5"] = {"норма": round(dose_p, 1), "стан": "пораховано", "джерело": f"MF-2586 с. 11–14 P (M3={pv:.1f} ppm, {стратегія})"}

    # 3. K2O (MF2586 PDF с. 23–26)
    k_val = зона.get("K")
    if k_val is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу K"}
    else:
        kv = float(k_val)
        y_cols_k, k_tbl = _K_SUFF_TABLES[культура]
        yi_k = _nearest_yield_idx(y_cols_k, bu_acre)
        suff_k_lb = k_tbl["VL"][yi_k] if kv <= 40 else k_tbl["L"][yi_k] if kv <= 80 else k_tbl["M"][yi_k] if kv <= 130 else 0.0
        suff_k_kg = suff_k_lb * _LB_ACRE_TO_KG_HA
        rem_k = bu_acre * k_rem_bu * _LB_ACRE_TO_KG_HA
        build_k = (max(0.0, (130.0 - kv) * 9.0) / 4.0) * _LB_ACRE_TO_KG_HA + rem_k if kv <= 160 else 0.0
        if kv > 160:
            dose_k = 0.0
        elif стратегія == "Достатність":
            dose_k = suff_k_kg
        elif стратегія == "Підтримання":
            dose_k = max(suff_k_kg, rem_k)
        else:
            dose_k = max(suff_k_kg, build_k)
        елементи["K2O"] = {"норма": round(dose_k, 1), "стан": "пораховано", "джерело": f"MF-2586 с. 23–26 K (K={kv:.1f} ppm, {стратегія})"}

    if вапно_ядра is not None:
        елементи["вапно"] = dict(вапно_ядра, джерело="Єдине ядро вапнування (живлення_книги.py / liming.py)")
    else:
        елементи["вапно"] = {"норма": None, "стан": "невідомо", "чому": "методика не тримає власного калькулятора вапна"}

    return {
        "версія_правил": ВЕРСІЯ_ПРАВИЛ,
        "елементи": елементи,
        "стан": "пораховано",
        "позначки": ["Джерело: K-State Research & Extension MF-2586 (точна звірка з PDF)"],
    }
