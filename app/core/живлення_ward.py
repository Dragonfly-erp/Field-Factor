# -*- coding: utf-8 -*-
"""Методика живлення WARD (Ward Laboratories, Ward Guide 2020 — Dr. Raymond C. Ward).

Усі формули, таблиці та коефіцієнти звірено дослівно з локальним PDF:
  `робота/_задачі/2026-12-12_підсилення_ядра/ДОВІДНИКИ_ДЛЯ_КОДЕКСУ/Ward Laboratories 2020 Ward Guide.pdf`
  • N: N_req (T17 PDF 44, T39 PDF 63) − NO3_top×0.3×depth − NO3_sub×0.3×sub_depth (PDF 43, 62); без OM-кредиту.
  • P₂O₅: формула Table 40 (PDF 64) з окремим нахилом M-3/Bray-1 та Olsen P (без множника Olsen→Bray);
          класи достатності та поріг 51+/32+ ppm → 0 (Table 18, 20 PDF 45–46).
  • K₂O: формула Table 41 (PDF 65) + поріг 200+ ppm → 0 (Table 21, 23 PDF 47–48).
  • S: (S_req − ppm_S × 0.3 × min(depth_in, 8)) / (0.8 пісок | 1.0 суглинок/глина) (Table 24, 39; PDF 62).
  • Zn: [(MZR − CRAdj) − (AZR × ppm_Zn)] × (1.4 при pH ≥ 7.4 | 1.0) (Table 25, 42; PDF 66, 68).
  • B: BR − BCF × ppm_B при ppm_B ≤ 0.25 (Table 33, 42; PDF 59, 67–68).
  • Винос урожаю: Table 34 (PDF 60). Ріпак і горох у Ward 2020 відсутні → «невідомо».
  • Вапно: без другого калькулятора — береться результат єдиного ядра (`живлення_книги.py` / `liming.py`).
"""
from __future__ import annotations

import math
from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_ward/2.0"

_LB_TO_KG = 0.45359237
_ACRE_TO_HA = 0.40468564224
_LB_ACRE_TO_KG_HA = _LB_TO_KG / _ACRE_TO_HA  # 1.12085116
_BU_CORN_KG = 25.4011727       # 56 lb/bu
_BU_WHEAT_SOY_KG = 27.2155422  # 60 lb/bu
_BU_BARLEY_KG = 21.7724338     # 48 lb/bu
_CWT_KG = 100.0 * _LB_TO_KG    # 45.359237 кг


def _yield_to_unit_ac(мірило_т_га: float, kg_per_unit: float) -> float:
    return (мірило_т_га * 1000.0 / kg_per_unit) * _ACRE_TO_HA


def _lb_per_unit_to_kg_per_t(lb_per_unit: float, kg_per_unit: float) -> float:
    return (1000.0 / kg_per_unit) * lb_per_unit * _LB_TO_KG


# Потреба N (НЕ винос!) — Table 17 (PDF 44) та Table 39 (PDF 63)
# (значення_lb_на_одиницю, кг_в_одиниці, підпис_одиниці, джерело)
_N_DEMAND_SPEC: dict[str, tuple[float, float, str, str]] = {
    "Кукурудза": (1.10, _BU_CORN_KG, "bu", "Ward 2020 T17 (PDF 44), T39 (PDF 63): 1.10 lb N/bu"),
    "Пшениця озима": (2.40, _BU_WHEAT_SOY_KG, "bu", "Ward 2020 T17 (PDF 44), T39 (PDF 63): 2.40 lb N/bu"),
    "Пшениця яра": (2.40, _BU_WHEAT_SOY_KG, "bu", "Ward 2020 T17 (PDF 44), T39 (PDF 63): 2.40 lb N/bu"),
    "Ячмінь": (1.50, _BU_BARLEY_KG, "bu", "Ward 2020 T17 Feed / T39 Barley (PDF 44, 63): 1.50 lb N/bu"),
    "Ячмінь ярий": (1.50, _BU_BARLEY_KG, "bu", "Ward 2020 T17 Feed / T39 Barley (PDF 44, 63): 1.50 lb N/bu"),
    "Ячмінь озимий": (1.50, _BU_BARLEY_KG, "bu", "Ward 2020 T17 Feed / T39 Barley (PDF 44, 63): 1.50 lb N/bu"),
    "Соняшник": (0.05, _LB_TO_KG, "lb", "Ward 2020 T17 (PDF 44), T39 (PDF 63): 0.05 lb N/lb"),
    "Соя": (
        0.0,
        _BU_WHEAT_SOY_KG,
        "bu",
        "Ward 2020 T17 (PDF 44): Soybeans 0 lb N (примітка PDF 44 про 1:3 N:P2O5 без виноски в тексті)",
    ),
}

# Винос на 1 т урожаю (Table 34, PDF 60: IPNI) — лише культури, наявні в Table 34
_WARD_REMOVAL_KG_T: dict[str, dict[str, Any]] = {
    "Кукурудза": {
        "N": round(_lb_per_unit_to_kg_per_t(0.67, _BU_CORN_KG), 2),
        "P2O5": round(_lb_per_unit_to_kg_per_t(0.35, _BU_CORN_KG), 2),
        "K2O": round(_lb_per_unit_to_kg_per_t(0.25, _BU_CORN_KG), 2),
        "S": round(_lb_per_unit_to_kg_per_t(0.08, _BU_CORN_KG), 2),
        "джерело": "Ward 2020 Table 34 (PDF 60): Corn N 0.67, P2O5 0.35, K2O 0.25, S 0.08 lb/bu",
    },
    "Пшениця озима": {
        "N": round(_lb_per_unit_to_kg_per_t(1.20, _BU_WHEAT_SOY_KG), 2),
        "P2O5": round(_lb_per_unit_to_kg_per_t(0.48, _BU_WHEAT_SOY_KG), 2),
        "K2O": round(_lb_per_unit_to_kg_per_t(0.29, _BU_WHEAT_SOY_KG), 2),
        "S": round(_lb_per_unit_to_kg_per_t(0.10, _BU_WHEAT_SOY_KG), 2),
        "джерело": "Ward 2020 Table 34 (PDF 60): Wheat N 1.20, P2O5 0.48, K2O 0.29, S 0.10 lb/bu",
    },
    "Пшениця яра": {
        "N": round(_lb_per_unit_to_kg_per_t(1.20, _BU_WHEAT_SOY_KG), 2),
        "P2O5": round(_lb_per_unit_to_kg_per_t(0.48, _BU_WHEAT_SOY_KG), 2),
        "K2O": round(_lb_per_unit_to_kg_per_t(0.29, _BU_WHEAT_SOY_KG), 2),
        "S": round(_lb_per_unit_to_kg_per_t(0.10, _BU_WHEAT_SOY_KG), 2),
        "джерело": "Ward 2020 Table 34 (PDF 60): Wheat N 1.20, P2O5 0.48, K2O 0.29, S 0.10 lb/bu",
    },
    "Соя": {
        "N": round(_lb_per_unit_to_kg_per_t(3.30, _BU_WHEAT_SOY_KG), 2),
        "P2O5": round(_lb_per_unit_to_kg_per_t(0.73, _BU_WHEAT_SOY_KG), 2),
        "K2O": round(_lb_per_unit_to_kg_per_t(1.20, _BU_WHEAT_SOY_KG), 2),
        "S": round(_lb_per_unit_to_kg_per_t(0.18, _BU_WHEAT_SOY_KG), 2),
        "джерело": "Ward 2020 Table 34 (PDF 60): Soybeans N 3.30, P2O5 0.73, K2O 1.20, S 0.18 lb/bu",
    },
    "Соняшник": {
        "N": round(_lb_per_unit_to_kg_per_t(2.70, _CWT_KG), 2),
        "P2O5": round(_lb_per_unit_to_kg_per_t(0.97, _CWT_KG), 2),
        "K2O": round(_lb_per_unit_to_kg_per_t(0.90, _CWT_KG), 2),
        "S": round(_lb_per_unit_to_kg_per_t(0.25, _CWT_KG), 2),
        "джерело": "Ward 2020 Table 34 (PDF 60): Sunflowers N 2.70, P2O5 0.97, K2O 0.90, S 0.25 lb/cwt",
    },
    "Ячмінь": {
        "N": None, "P2O5": None, "K2O": None, "S": None,
        "джерело": "ячмінь відсутній у Table 34 Ward 2020 (PDF 60)",
    },
    "Ріпак озимий": {
        "N": None, "P2O5": None, "K2O": None, "S": None,
        "джерело": "ріпак (canola/rapeseed) відсутній у Ward 2020",
    },
    "Горох": {
        "N": None, "P2O5": None, "K2O": None, "S": None,
        "джерело": "горох (field pea) відсутній у Ward 2020",
    },
}

# Table 40 (PDF 64): формула P2O5: exp[intercept - slope * ppm] + (YG - StdY) * adj
# (intercept, m3_bray_slope, olsen_slope, std_yield, kg_per_unit, adj_factor)
_TABLE40_P: dict[str, tuple[float, float, float, float, float, float]] = {
    "Кукурудза": (4.60, 0.064, 0.102, 120.0, _BU_CORN_KG, 0.25),
    "Соя": (4.25, 0.064, 0.102, 40.0, _BU_WHEAT_SOY_KG, 0.50),
    "Пшениця озима": (4.44, 0.055, 0.088, 45.0, _BU_WHEAT_SOY_KG, 0.32),
    "Пшениця яра": (4.08, 0.047, 0.074, 35.0, _BU_WHEAT_SOY_KG, 0.32),
    "Ячмінь": (4.44, 0.047, 0.074, 60.0, _BU_BARLEY_KG, 0.20),
    "Ячмінь ярий": (4.44, 0.047, 0.074, 60.0, _BU_BARLEY_KG, 0.20),
    "Ячмінь озимий": (4.44, 0.047, 0.074, 60.0, _BU_BARLEY_KG, 0.20),
    # У T20: Std 1800 lb, 1.2 lb/100 lb = 0.012 lb/lb; у T40 зазначено 18 cwt з фактором 0.012
    "Соняшник": (3.80, 0.036, 0.058, 1800.0, _LB_TO_KG, 0.012),
}

# Table 41 (PDF 65): формула K2O: exp[intercept - slope * ppm] + (YG - StdY) * adj
# (intercept, slope, std_yield, kg_per_unit, adj_factor)
_TABLE41_K: dict[str, tuple[float, float, float, float, float]] = {
    "Кукурудза": (5.00, 0.0140, 120.0, _BU_CORN_KG, 0.20),
    "Соя": (4.97, 0.0140, 40.0, _BU_WHEAT_SOY_KG, 0.65),
    "Пшениця озима": (4.59, 0.0130, 45.0, _BU_WHEAT_SOY_KG, 0.25),
    "Пшениця яра": (4.59, 0.0130, 35.0, _BU_WHEAT_SOY_KG, 0.30),
    "Ячмінь": (4.59, 0.0130, 60.0, _BU_BARLEY_KG, 0.25),
    "Ячмінь ярий": (4.59, 0.0130, 60.0, _BU_BARLEY_KG, 0.25),
    "Ячмінь озимий": (4.59, 0.0130, 60.0, _BU_BARLEY_KG, 0.25),
    "Соняшник": (4.59, 0.0160, 1800.0, _LB_TO_KG, 0.012),
}

# Table 24 (PDF 49–50) та Table 39 (PDF 63): S (lb на одиницю врожаю)
_S_COEF_SPEC: dict[str, tuple[float, float]] = {
    "Кукурудза": (0.20, _BU_CORN_KG),
    "Соя": (0.49, _BU_WHEAT_SOY_KG),
    "Пшениця озима": (0.45, _BU_WHEAT_SOY_KG),
    "Пшениця яра": (0.40, _BU_WHEAT_SOY_KG),
    "Ячмінь": (0.22, _BU_BARLEY_KG),
    "Ячмінь ярий": (0.22, _BU_BARLEY_KG),
    "Ячмінь озимий": (0.22, _BU_BARLEY_KG),
    "Соняшник": (0.008, _LB_TO_KG),
}

# Table 42 (PDF 68) та формула PDF 66–67: Zn (MZR=10, AZR=9, CRAdj) і B (BR, BCF=5)
_ZN_CRADJ: dict[str, float] = {
    "Кукурудза": 0.0,
    "Соя": 0.0,
    "Пшениця озима": 5.0,
    "Пшениця яра": 7.0,
    "Ячмінь": 7.0,
    "Ячмінь ярий": 7.0,
    "Ячмінь озимий": 7.0,
    "Соняшник": 4.0,
}

_B_BR: dict[str, float] = {
    "Кукурудза": 1.75,
    "Соя": 1.50,
    "Пшениця озима": 1.50,
    "Пшениця яра": 1.50,
    "Ячмінь": 1.50,
    "Ячмінь ярий": 1.50,
    "Ячмінь озимий": 1.50,
    "Соняшник": 1.50,
}


def _is_sandy(зона: dict[str, Any]) -> bool:
    tx = str(зона.get("текстура") or "").lower()
    return ("sand" in tx and "loam" not in tx) or ("піс" in tx)


def потреба_N_на_тонну(культура: str) -> float | None:
    rec = _N_DEMAND_SPEC.get(культура)
    if not rec:
        return None
    lb_u, kg_u, _, _ = rec
    return round(_lb_per_unit_to_kg_per_t(lb_u, kg_u), 2)


def винос_на_тонну(культура: str) -> dict[str, Any]:
    return dict(_WARD_REMOVAL_KG_T.get(культура, {"джерело": "відсутня у Ward 2020 Table 34"}))


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    мірило_т_га: float | None,
    стратегія: str = "Достатність",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує норми д.р. (кг/га) для однієї зони строго за Ward Guide 2020."""
    елементи: dict[str, dict[str, Any]] = {}
    позначки: list[str] = ["Джерело: Ward Laboratories 2020 Ward Guide (PDF с. 43–68)"]

    if мірило_т_га is None or мірило_т_га <= 0:
        return {
            "версія_правил": ВЕРСІЯ_ПРАВИЛ,
            "елементи": {},
            "стан": "невідомо",
            "чому": "немає цільової врожайності (мірила поля)",
            "позначки": позначки,
        }

    is_sand = _is_sandy(зона)
    top_depth_in = float(зона["глибина_см"]) / 2.54 if isinstance(зона.get("глибина_см"), (int, float)) else 6.0

    # 1. Азот (N): Table 17 / PDF 43, 62 — без кредиту OM, верхній шар + підґрунтя
    n_spec = _N_DEMAND_SPEC.get(культура)
    if n_spec is None:
        елементи["N"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 T17/T39"}
    elif n_spec[0] == 0.0:
        елементи["N"] = {"норма": 0.0, "стан": "пораховано", "джерело": n_spec[3]}
    else:
        n_fac, kg_u, _, src_n = n_spec
        yg_u = _yield_to_unit_ac(мірило_т_га, kg_u)
        demand_lb = yg_u * n_fac
        no3_top = зона.get("NO3")
        no3_sub = зона.get("NO3_підґрунтя")
        sub_depth_in = (
            float(зона["глибина_підґрунтя_см"]) / 2.54
            if isinstance(зона.get("глибина_підґрунтя_см"), (int, float))
            else 18.0
        )
        top_cr_lb = float(no3_top) * 0.3 * top_depth_in if isinstance(no3_top, (int, float)) else 0.0
        if isinstance(no3_sub, (int, float)):
            sub_cr_lb = float(no3_sub) * 0.3 * sub_depth_in
            sub_note = f"NO3_sub×0.3×{sub_depth_in:.0f}\""
        elif isinstance(no3_top, (int, float)):
            sub_default_ppm = 2.0 if is_sand else 5.0
            sub_cr_lb = sub_default_ppm * 0.3 * sub_depth_in
            sub_note = f"підґрунтя припущено {sub_default_ppm} ppm×0.3×{sub_depth_in:.0f}\" (PDF 43, 62)"
        else:
            sub_cr_lb = 0.0
            sub_note = "NO3 не виміряно"
            позначки.append("NO3 не виміряно — кредит нітратів не віднято (формула PDF 43, 62)")
        n_kg_ha = max(0.0, (demand_lb - top_cr_lb - sub_cr_lb) * _LB_ACRE_TO_KG_HA)
        елементи["N"] = {
            "норма": round(n_kg_ha, 1),
            "стан": "пораховано",
            "джерело": f"{src_n}; NO3×0.3×{top_depth_in:.0f}\"; {sub_note}",
        }

    # 2. P2O5 (Table 40 PDF 64, Table 18/20 PDF 45–46 — окремий Olsen slope без конверсії)
    rem = _WARD_REMOVAL_KG_T.get(культура, {})
    t40 = _TABLE40_P.get(культура)
    p_bray = зона.get("P_bray") if зона.get("P_bray") is not None else зона.get("P_m3")
    p_olsen = зона.get("P_olsen")
    p_method = str(зона.get("P_метод") or "").strip().lower()
    if p_method == "olsen":
        p_bray = None
    elif p_method in ("bray1", "mehlich3"):
        p_olsen = None
    if t40 is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 Table 40"}
    elif p_method in ("cal", "kirsanov", "chirikov", "unknown", "egner_riehm"):
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": f"несумісна витяжка P ({p_method}) для методики WARD (потрібен Bray-1/Mehlich-3 або Olsen)"}
    elif p_bray is None and p_olsen is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу P (Bray-1/M-3 або Olsen)"}
    else:
        intercept, m3_slope, ols_slope, std_y, kg_u_p, adj_p = t40
        if p_bray is not None:
            p_val = float(p_bray)
            slope_used = m3_slope
            vh_limit = 50.0  # Table 18/20: 51+ = Very High -> 0
            extr_note = f"M-3/Bray-1={p_val:.1f} ppm, slope={slope_used}"
        else:
            p_val = float(p_olsen)
            slope_used = ols_slope
            vh_limit = 31.0  # Table 18: 32+ = Very High -> 0
            extr_note = f"Olsen={p_val:.1f} ppm, slope={slope_used}"

        is_vh_p = p_val > vh_limit
        if is_vh_p:
            suff_p_kg = 0.0
        else:
            yg_p = _yield_to_unit_ac(мірило_т_га, kg_u_p)
            suff_p_lb = max(0.0, math.exp(intercept - slope_used * p_val) + (yg_p - std_y) * adj_p)
            suff_p_kg = suff_p_lb * _LB_ACRE_TO_KG_HA

        rem_p_per_t = rem.get("P2O5")
        if стратегія == "Достатність":
            dose_p = suff_p_kg
            p_src = f"Ward 2020 Table 40 PDF 64 ({extr_note})"
        elif is_vh_p:
            dose_p = 0.0
            p_src = f"Ward 2020 Table 18/20 Very High ({extr_note} -> 0)"
        elif rem_p_per_t is None:
            # У ячменю в T40 є достатність, але немає виносу в Table 34
            dose_p = suff_p_kg
            p_src = f"Ward 2020 Table 40 PDF 64 ({extr_note}; виносу для {культура} у T34 немає)"
        else:
            rem_p_kg = float(rem_p_per_t) * мірило_т_га
            dose_p = max(suff_p_kg, rem_p_kg)
            p_src = f"Ward 2020 Table 40 + винос Table 34 PDF 60 ({extr_note}, {стратегія})"
        елементи["P2O5"] = {"норма": round(dose_p, 1), "стан": "пораховано", "джерело": p_src}

    # 3. K2O (Table 41 PDF 65, Table 21/23 PDF 47–48)
    t41 = _TABLE41_K.get(культура)
    k_val = зона.get("K")
    if t41 is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 Table 41"}
    elif k_val is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу K"}
    else:
        k_ppm = float(k_val)
        intercept_k, slope_k, std_yk, kg_u_k, adj_k = t41
        is_vh_k = k_ppm > 200.0  # Table 21/23: 200+ -> 0
        if is_vh_k:
            suff_k_kg = 0.0
        else:
            yg_k = _yield_to_unit_ac(мірило_т_га, kg_u_k)
            suff_k_lb = max(0.0, math.exp(intercept_k - slope_k * k_ppm) + (yg_k - std_yk) * adj_k)
            suff_k_kg = suff_k_lb * _LB_ACRE_TO_KG_HA

        rem_k_per_t = rem.get("K2O")
        if стратегія == "Достатність":
            dose_k = suff_k_kg
            k_src = f"Ward 2020 Table 41 PDF 65 (K={k_ppm:.1f} ppm)"
        elif is_vh_k:
            dose_k = 0.0
            k_src = f"Ward 2020 Table 21/23 Very High (K={k_ppm:.1f} > 200 ppm -> 0)"
        elif rem_k_per_t is None:
            dose_k = suff_k_kg
            k_src = f"Ward 2020 Table 41 PDF 65 (K={k_ppm:.1f} ppm; виносу у T34 немає)"
        else:
            rem_k_kg = float(rem_k_per_t) * мірило_т_га
            dose_k = max(suff_k_kg, rem_k_kg)
            k_src = f"Ward 2020 Table 41 + винос Table 34 PDF 60 ({стратегія})"
        елементи["K2O"] = {"норма": round(dose_k, 1), "стан": "пораховано", "джерело": k_src}

    # 4. Сірка (S): Table 24/39 (PDF 49, 63) і формула PDF 62
    s_soil = зона.get("S")
    if s_soil is None:
        елементи["S"] = {"норма": None, "стан": "невідомо", "чому": "немає SO4-S в аналізі ґрунту"}
    elif культура in _S_COEF_SPEC:
        coef_s, kg_bu_s = _S_COEF_SPEC[культура]
        yg_s = _yield_to_unit_ac(мірило_т_га, kg_bu_s)
        s_req_lb = yg_s * coef_s
        s_depth_in = min(top_depth_in, 8.0)
        soil_s_lb = float(s_soil) * 0.3 * s_depth_in
        div_s = 0.8 if is_sand else 1.0
        s_rec_lb = max(0.0, (s_req_lb - soil_s_lb) / div_s)
        елементи["S"] = {
            "норма": round(s_rec_lb * _LB_ACRE_TO_KG_HA, 1),
            "стан": "пораховано",
            "джерело": f"Ward 2020 T24/T39 + PDF 62 (S×0.3×{s_depth_in:.1f}\" / {div_s})",
        }
    else:
        елементи["S"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 Table 24/39"}

    # 5. Цинк (Zn): Table 42 (PDF 68) та формула PDF 66
    zn_val = зона.get("Zn")
    ph_val = зона.get("pH_H2O") if зона.get("pH_H2O") is not None else зона.get("pH")
    if культура not in _ZN_CRADJ:
        елементи["Zn"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 Table 25/42"}
    elif zn_val is None:
        елементи["Zn"] = {"норма": None, "стан": "невідомо", "чому": "немає DTPA Zn в аналізі ґрунту"}
    else:
        zn_ppm = float(zn_val)
        if zn_ppm >= 1.01:
            dose_zn_lb = 0.0
        else:
            cradj = _ZN_CRADJ[культура]
            dose_zn_lb = max(0.0, (10.0 - cradj) - (9.0 * zn_ppm))
            if isinstance(ph_val, (int, float)) and float(ph_val) >= 7.4 and dose_zn_lb > 0.0:
                dose_zn_lb *= 1.4
        елементи["Zn"] = {
            "норма": round(dose_zn_lb * _LB_ACRE_TO_KG_HA, 2),
            "стан": "пораховано",
            "джерело": "Ward 2020 Table 42 PDF 68 + формула PDF 66 (MZR=10, AZR=9)",
        }

    # 6. Бор (B): Table 33 (PDF 59), Table 42 (PDF 68), формула PDF 67
    b_val = зона.get("B")
    if культура not in _B_BR:
        елементи["B"] = {"норма": None, "стан": "невідомо", "чому": f"культура «{культура}» відсутня у Ward 2020 Table 33/42"}
    elif b_val is None:
        елементи["B"] = {"норма": None, "стан": "невідомо", "чому": "немає B в аналізі ґрунту"}
    else:
        b_ppm = float(b_val)
        br = _B_BR[культура]
        b_lb = max(0.0, br - 5.0 * b_ppm) if b_ppm <= 0.25 else 0.0
        елементи["B"] = {
            "норма": round(b_lb * _LB_ACRE_TO_KG_HA, 2),
            "стан": "пораховано",
            "джерело": f"Ward 2020 Table 33/42 PDF 59, 67–68 (BR={br}, BCF=5)",
        }

    # 7. Вапно: без другого калькулятора — беремо результат єдиного ядра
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
