# -*- coding: utf-8 -*-
"""Методика живлення Midwest (Tri-State Fertilizer Recommendations, Bulletin 974, 2020 — OSU/MSU/Purdue).

Склад методики «Midwest» (звірено з Bulletin 974 с. 8 / ANR-75 / ANR-96):
  • P₂O₅, K₂O: екстрагент Mehlich-3 (Bray→M3 × 1.35, AA-K→M3 × 1.14 за ANR-75 Table 1–2;
    множник Olsen→Bray 1.30 вилучено — відсутній у джерелі).
    Річні формули наростання (ANR-96 Table 3 — БЕЗ ділення на 4):
      Build-up P2O5 = (Yield × Removal) + [(CL − STP) × 5]
      Build-up K2O  = (Yield × Removal + 20) + [(CL − STK) × (1 + 0.05 × CEC)]  (для зернових IN/OH)
      Вище ML → 0 («Do not fertilize»).
  • N: Пшениця озима = max(0, 1.33 × Yield_bu_ac − 13) lb N/ac (ANR-96 Table 5; далі обрізається ЖВ-040);
    Кукурудза = MRTN потребує співвідношення ціни N/зерно → «невідомо»; Соя = 0 (бобові).
  • Вапно: без другого калькулятора — передається результат єдиного ядра (`живлення_книги.py` / `liming.py`).
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_midwest/2.0"

_LB_TO_KG = 0.45359237
_ACRE_TO_HA = 0.40468564224
_LB_ACRE_TO_KG_HA = _LB_TO_KG / _ACRE_TO_HA  # 1.12085116
_BU_CORN_KG = 25.4011727
_BU_WHEAT_SOY_KG = 27.2155422

# Перерахунок у Mehlich-3 згідно з OSU ANR-75 Table 1–2 / Bulletin 974 с. 8
_BRAY_TO_M3 = 1.35
_NH4OAC_TO_M3_K = 1.14
_K2O_GRAIN_BASE_LB_AC = 20.0  # ANR-96 Table 3 (IN/OH): +20 lb K2O/ac до виносу зерном

# Винос на 1 т (Bulletin 974, 2020 с. 8 / ANR-96 Table 1: lb/bu → кг/т)
_MIDWEST_REMOVAL_KG_T: dict[str, dict[str, Any]] = {
    "Кукурудза": {
        "P2O5": round(0.35 * _LB_TO_KG * 1000.0 / _BU_CORN_KG, 2),       # 6.25 кг/т
        "K2O": round(0.20 * _LB_TO_KG * 1000.0 / _BU_CORN_KG, 2),        # 3.57 кг/т
        "джерело": "Tri-State Bulletin 974 (2020) с. 8 / ANR-96 Table 1: 0.35 lb P2O5/bu, 0.20 lb K2O/bu",
    },
    "Соя": {
        "P2O5": round(0.80 * _LB_TO_KG * 1000.0 / _BU_WHEAT_SOY_KG, 2),  # 13.33 кг/т
        "K2O": round(1.15 * _LB_TO_KG * 1000.0 / _BU_WHEAT_SOY_KG, 2),   # 19.17 кг/т
        "джерело": "Tri-State Bulletin 974 (2020) с. 8 / ANR-96 Table 1: 0.80 lb P2O5/bu, 1.15 lb K2O/bu",
    },
    "Пшениця озима": {
        "P2O5": round(0.50 * _LB_TO_KG * 1000.0 / _BU_WHEAT_SOY_KG, 2),  # 8.33 кг/т
        "K2O": round(0.25 * _LB_TO_KG * 1000.0 / _BU_WHEAT_SOY_KG, 2),   # 4.17 кг/т
        "джерело": "Tri-State Bulletin 974 (2020) с. 8 / ANR-96 Table 1: 0.50 lb P2O5/bu, 0.25 lb K2O/bu",
    },
}

# Критичні рівні (CL) та верхні межі підтримання (ML) у Mehlich-3 ppm (Bulletin 974 с. 8 / ANR-96 Table 2)
_P_LIMITS_M3: dict[str, tuple[float, float]] = {
    "Кукурудза": (20.0, 40.0),
    "Соя": (20.0, 40.0),
    "Пшениця озима": (30.0, 50.0),
}


def винос_на_тонну(культура: str) -> dict[str, Any]:
    return dict(_MIDWEST_REMOVAL_KG_T.get(культура, {"джерело": "немає в Tri-State Bulletin 974"}))


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    мірило_т_га: float | None,
    стратегія: str = "Підтримання",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує норми д.р. (кг/га) для однієї зони строго за Tri-State Bulletin 974 / ANR-96."""
    елементи: dict[str, dict[str, Any]] = {}
    позначки: list[str] = ["Джерело: Tri-State Bulletin 974 (2020), ANR-75, ANR-96"]

    if мірило_т_га is None or мірило_т_га <= 0:
        return {
            "версія_правил": ВЕРСІЯ_ПРАВИЛ,
            "елементи": {},
            "стан": "невідомо",
            "чому": "немає цільової врожайності (мірила поля)",
            "позначки": позначки,
        }

    # 1. Азот (N)
    if культура in ("Соя", "Горох"):
        елементи["N"] = {"норма": 0.0, "стан": "пораховано", "джерело": "бобові (у витягу ANR-96 поле N для сої порожнє)"}
    elif культура == "Пшениця озима":
        yg_bu_ac = (мірило_т_га * 1000.0 / _BU_WHEAT_SOY_KG) * _ACRE_TO_HA
        n_lb_ac = max(0.0, 1.33 * yg_bu_ac - 13.0)
        елементи["N"] = {
            "норма": round(n_lb_ac * _LB_ACRE_TO_KG_HA, 1),
            "стан": "пораховано",
            "джерело": f"Tri-State ANR-96 Table 5: 1.33×{yg_bu_ac:.1f}−13 = {n_lb_ac:.1f} lb N/ac",
        }
    elif культура == "Кукурудза":
        елементи["N"] = {"норма": None, "стан": "невідомо", "чому": "потребує співвідношення ціни N/зерно для MRTN (cornnratecalc.org)"}
    else:
        елементи["N"] = {"норма": None, "стан": "невідомо", "чому": f"немає в Tri-State Bulletin 974 для «{культура}»"}

    # 2. Фосфор (P2O5) — Mehlich-3, річне Buildup = (CL - STP) * 5 (БЕЗ /4; Olsen×1.30 видалено)
    rem = _MIDWEST_REMOVAL_KG_T.get(культура)
    p_lim = _P_LIMITS_M3.get(культура)
    p_method = str(зона.get("P_метод") or "").strip().lower()
    p_m3_raw = зона.get("P_m3")
    p_bray = None if p_method == "mehlich3" else зона.get("P_bray")
    if not rem or not p_lim:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": f"немає в Tri-State Bulletin 974 для «{культура}»"}
    elif p_method in ("olsen", "cal", "kirsanov", "chirikov", "unknown", "egner_riehm"):
        елементи["P2O5"] = {
            "норма": None,
            "стан": "невідомо",
            "чому": f"несумісна витяжка P ({p_method}) для методики Midwest (потрібен Mehlich-3 або Bray-1)",
        }
    elif p_m3_raw is None and p_bray is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу P Mehlich-3 або Bray-P1 (перерахунку Olsen у 974/ANR-75 немає)"}
    else:
        p_m3 = float(p_m3_raw) if p_m3_raw is not None else float(p_bray) * _BRAY_TO_M3
        cl_p, ml_p = p_lim
        rem_p_kg = rem["P2O5"] * мірило_т_га
        buildup_yr_kg = max(0.0, (cl_p - p_m3) * 5.0) * _LB_ACRE_TO_KG_HA if p_m3 < cl_p else 0.0
        if p_m3 > ml_p:
            dose_p = 0.0
        elif стратегія == "Достатність":
            dose_p = buildup_yr_kg if p_m3 < cl_p else 0.0
        elif p_m3 < cl_p:
            # ANR-96 Table 3: нижче CL застосовується повний Build-up = (Yield × Removal) + [(CL − STP) × 5]
            dose_p = rem_p_kg + buildup_yr_kg
        else:
            dose_p = rem_p_kg
        елементи["P2O5"] = {"норма": round(dose_p, 1), "стан": "пораховано", "джерело": f"Tri-State 974/ANR-96 P (M3={p_m3:.1f} ppm, CL={cl_p}, ML={ml_p})"}

    # 3. Калій (K2O) — Mehlich-3 K, річне Buildup = (CL - STK) * (1 + 0.05 * CEC) + 20 lb K2O/ac до виносу (IN/OH)
    k_m3_raw = зона.get("K_m3")
    k_raw = зона.get("K")
    cec = зона.get("CEC")
    if not rem:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": f"немає в Tri-State Bulletin 974 для «{культура}»"}
    elif (k_m3_raw is None and k_raw is None) or cec is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "бракує K або ЄКО (CEC) для формули Tri-State"}
    else:
        k_m3 = float(k_m3_raw) if k_m3_raw is not None else float(k_raw) * _NH4OAC_TO_M3_K
        cec_v = float(cec)
        cl_k, ml_k = (100.0, 130.0) if cec_v < 5.0 else (120.0, 170.0)
        rem_k_kg = rem["K2O"] * мірило_т_га + _K2O_GRAIN_BASE_LB_AC * _LB_ACRE_TO_KG_HA
        buildup_k_yr = max(0.0, (cl_k - k_m3) * (1.0 + 0.05 * cec_v)) * _LB_ACRE_TO_KG_HA if k_m3 < cl_k else 0.0
        if k_m3 > ml_k:
            dose_k = 0.0
        elif стратегія == "Достатність":
            dose_k = buildup_k_yr if k_m3 < cl_k else 0.0
        elif k_m3 < cl_k:
            dose_k = rem_k_kg + buildup_k_yr
        else:
            dose_k = rem_k_kg
        елементи["K2O"] = {"норма": round(dose_k, 1), "стан": "пораховано", "джерело": f"Tri-State 974/ANR-96 K (M3={k_m3:.1f} ppm, CEC={cec_v:.1f}, CL={cl_k}, ML={ml_k})"}

    # 4. Вапно: без другого калькулятора — беремо результат єдиного ядра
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
