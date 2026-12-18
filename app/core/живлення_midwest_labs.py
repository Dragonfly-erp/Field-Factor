# -*- coding: utf-8 -*-
"""Методика живлення Midwest Laboratories (Agronomy Handbook — BCSR + Table 1/5/7/8).

Першоджерело:
  `робота/_задачі/2026-12-12_підсилення_ядра/ДОВІДНИКИ_ДЛЯ_КОДЕКСУ/Midwest Laboratories Agronomy Handbook.pdf`
  • Table 1 (PDF с. 18): Estimated Nitrogen Release (ENR, lb N/ac за % OM 0..9.9+ та типом ґрунту);
    Примітка: у Handbook немає коефіцієнтів потреби N на 1 т для культур, тому N не вигадується («невідомо»).
  • Bray P1 / Olsen P рейтинги (PDF с. 30–31) + Table 5 (PDF с. 34): P2O5 (lb/ac) за культурою і рейтингом VL/L/M/H/VH;
  • SO4-S межі (PDF с. 38): VL 0–3, L 4–7, M 8–12, H 13–17, VH 18+ ppm + Table 7 (PDF с. 42);
  • Table 8 (PDF с. 50): Balanced Saturation (BCSR) — точні цілі K High/Normal (ppm) для ЄКО 4–50 meq/100g,
    формула PDF с. 49: (ціль − факт) × 2.4 lb K2O/ac; примітка PDF с. 51 для колосових (80–90% цілі).
  • Вапно: передається з єдиного ядра (`живлення_книги.py` / `liming.py`).
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_midwest_labs/2.0"
_LB_ACRE_TO_KG_HA = 1.12085116

# Table 5 (PDF с. 34): Suggested Average P2O5 (lb/ac) [VL, L, M, H, VH]
_TABLE5_P2O5: dict[str, tuple[float, float, float, float, float]] = {
    "Кукурудза": (140.0, 105.0, 75.0, 45.0, 25.0),
    "Пшениця озима": (150.0, 100.0, 80.0, 50.0, 30.0),
    "Соя": (105.0, 85.0, 60.0, 40.0, 30.0),
    "Горох": (170.0, 130.0, 100.0, 65.0, 30.0),
}

# Table 7 (PDF с. 42): Sulfur Recommendations (lb S/ac) [VL, L, M, H, VH]
_TABLE7_S: dict[str, tuple[float, float, float, float, float]] = {
    "Кукурудза": (20.0, 15.0, 10.0, 5.0, 0.0),
    "Пшениця озима": (20.0, 15.0, 10.0, 5.0, 0.0),
    "Соя": (20.0, 15.0, 10.0, 5.0, 0.0),
    "Горох": (20.0, 15.0, 10.0, 5.0, 0.0),
}

# Table 8 (PDF с. 50 / B01_midwest_T8_BCSR.csv): CEC 4..50 -> (K_High_ppm, K_Normal_ppm)
_TABLE8_K_PPM: dict[int, tuple[int, int]] = {
    4: (110, 85), 5: (130, 108), 6: (148, 117), 7: (164, 123), 8: (177, 129),
    9: (187, 135), 10: (195, 141), 11: (208, 147), 12: (220, 152), 13: (231, 158),
    14: (240, 164), 15: (248, 170), 16: (256, 176), 17: (262, 182), 18: (267, 187),
    19: (270, 192), 20: (275, 195), 21: (282, 205), 22: (292, 215), 23: (300, 224),
    24: (309, 234), 25: (317, 244), 26: (325, 254), 27: (332, 264), 28: (339, 274),
    29: (345, 284), 30: (351, 292), 31: (358, 298), 32: (364, 304), 33: (371, 309),
    34: (377, 314), 35: (382, 319), 36: (388, 323), 37: (393, 327), 38: (397, 331),
    39: (401, 335), 40: (406, 338), 41: (413, 341), 42: (419, 344), 43: (426, 347),
    44: (433, 349), 45: (439, 351), 46: (449, 359), 47: (458, 367), 48: (468, 375),
    49: (478, 382), 50: (488, 390),
}

# Table 1 (PDF с. 18): Estimated Nitrogen Release (lb N/ac) — (hi_OM, (ClayLoam, SiltLoam, SandyLoam) середина інтервалу)
_TABLE1_ENR: list[tuple[float, tuple[float, float, float]]] = [
    (0.3, (15.0, 22.5, 27.5)),
    (0.7, (35.5, 50.5, 60.5)),
    (1.2, (45.5, 60.5, 70.5)),
    (1.7, (55.5, 70.5, 80.5)),
    (2.2, (65.5, 80.5, 90.5)),
    (2.7, (75.5, 90.5, 100.5)),
    (3.2, (85.5, 100.5, 110.5)),
    (3.7, (95.5, 110.5, 120.5)),
    (4.2, (105.5, 120.5, 130.5)),
    (4.7, (115.5, 130.5, 140.5)),
    (5.2, (125.5, 140.5, 150.5)),
    (5.7, (135.5, 150.5, 160.5)),
    (6.2, (145.5, 160.5, 170.5)),
    (6.7, (155.5, 170.5, 180.5)),
    (7.2, (165.5, 180.5, 190.5)),
    (7.7, (175.5, 190.5, 200.5)),
    (8.2, (185.5, 200.5, 210.5)),
    (8.7, (195.5, 210.5, 220.5)),
    (9.2, (205.5, 220.5, 230.5)),
    (9.8, (215.5, 230.5, 240.5)),
    (1e9, (221.0, 236.0, 246.0)),
]

_SMALL_GRAINS = {"Пшениця озима", "Пшениця яра", "Ячмінь", "Ячмінь ярий", "Ячмінь озимий"}

# Винос K2O на 1 т урожаю (кг K2O/т) строго з Table 28 (PDF с. 124 / друк. 121):
# Corn: 0.29 lb/bu (56 lb/bu -> 5.18 кг/т); Wheat: 0.35 lb/bu (60 lb/bu -> 5.83 кг/т);
# Barley: 0.35 lb/bu (48 lb/bu -> 7.29 кг/т); Soybeans: 1.45 lb/bu (60 lb/bu -> 24.17 кг/т);
# Canola: 2.37 lb/bu (50 lb/bu -> 47.40 кг/т); Sunflowers: 1.10 lb/cwt (100 lb -> 11.00 кг/т);
# Горох відсутній у Table 28 -> None (винос не вигадуємо).
_TABLE28_K2O_REMOVAL_KG_T: dict[str, float] = {
    "Кукурудза": 5.18,
    "Пшениця озима": 5.83,
    "Пшениця яра": 5.83,
    "Ячмінь": 7.29,
    "Ячмінь ярий": 7.29,
    "Ячмінь озимий": 7.29,
    "Соя": 24.17,
    "Соняшник": 11.00,
    "Ріпак озимий": 47.40,
    "Ріпак ярий": 47.40,
}


def _p_rating_idx(p_bray: float | None, p_olsen: float | None) -> int | None:
    """PDF с. 30–31: Bray P1 (0-8 VL, 9-17 L, 18-26 M, 27-39 H, 40+ VH); Olsen (0-3, 4-7, 8-13, 14-22, 22+)."""
    if p_bray is not None:
        v = float(p_bray)
        return 0 if v <= 8 else 1 if v <= 17 else 2 if v <= 26 else 3 if v <= 39 else 4
    if p_olsen is not None:
        v = float(p_olsen)
        return 0 if v <= 3 else 1 if v <= 7 else 2 if v <= 13 else 3 if v <= 22 else 4
    return None


def _s_rating_idx(s_ppm: float) -> int:
    """PDF с. 38 (друк. 35): VL 0–3, L 4–7, M 8–12, H 13–17, VH 18+ ppm SO4-S."""
    v = float(s_ppm)
    return 0 if v <= 3 else 1 if v <= 7 else 2 if v <= 12 else 3 if v <= 17 else 4


def _enr_lb_ac(om_pct: float, текстура: Any = None) -> float:
    """Table 1 (PDF с. 18): ENR lb N/ac за % OM (0..9.9+) та групою ґрунту."""
    tx = str(текстура or "").lower()
    col = 0 if ("clay" in tx or "глин" in tx) else 2 if ("sand" in tx or "піс" in tx) else 1
    for hi, triple in _TABLE1_ENR:
        if om_pct <= hi:
            return triple[col]
    return _TABLE1_ENR[-1][1][col]


def table8_k_target_ppm(cec: float) -> tuple[float, float] | None:
    """Повертає (K_High_ppm, K_Normal_ppm) з Table 8 (PDF с. 50) для ЄКО 4–50 meq/100g."""
    c = float(cec)
    if c < 4.0 or c > 50.0:
        return None
    lo = int(c)
    hi = min(50, lo + 1)
    if c == lo:
        return float(_TABLE8_K_PPM[lo][0]), float(_TABLE8_K_PPM[lo][1])
    frac = c - lo
    h_lo, n_lo = _TABLE8_K_PPM[lo]
    h_hi, n_hi = _TABLE8_K_PPM[hi]
    return round(h_lo + (h_hi - h_lo) * frac, 2), round(n_lo + (n_hi - n_lo) * frac, 2)


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    мірило_т_га: float | None,
    стратегія: str = "Підтримання",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує норми д.р. (кг/га) строго за Midwest Laboratories Agronomy Handbook."""
    елементи: dict[str, dict[str, Any]] = {}
    позначки: list[str] = ["Джерело: Midwest Laboratories Agronomy Handbook (PDF с. 18, 30–34, 38, 42, 49–51)"]
    if мірило_т_га is None or мірило_т_га <= 0:
        return {"версія_правил": ВЕРСІЯ_ПРАВИЛ, "елементи": {}, "стан": "невідомо", "чому": "немає мірила поля"}

    # 1. Азот: Handbook дає Table 1 (ENR), але не містить потреби N на 1 т урожаю
    om = зона.get("OM")
    if isinstance(om, (int, float)):
        enr_lb = _enr_lb_ac(float(om), зона.get("текстура"))
        позначки.append(f"Midwest Labs Table 1 ENR (OM={om}%): ~{enr_lb:.1f} lb N/ac ({enr_lb * _LB_ACRE_TO_KG_HA:.1f} кг/га)")
    елементи["N"] = {
        "норма": None,
        "стан": "не з'ясовано",
        "чому": "Midwest Labs Handbook (PDF 16–18) дає кредит ENR і NO3, але не містить потреби N на 1 т урожаю",
    }

    # 2. P2O5 (Table 5, PDF с. 34: Bray P1 або Olsen P, без підміни CAL/Kirsanov/M3)
    p_method = str(зона.get("P_метод") or "").strip().lower()
    p_idx = (
        None
        if p_method in ("mehlich3", "cal", "kirsanov", "chirikov", "unknown", "egner_riehm")
        else _p_rating_idx(
            None if p_method == "olsen" else зона.get("P_bray"),
            None if p_method == "bray1" else зона.get("P_olsen"),
        )
    )
    p_row = _TABLE5_P2O5.get(культура)
    if not p_row:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": f"немає в Table 5 для «{культура}»"}
    elif p_method in ("mehlich3", "cal", "kirsanov", "chirikov", "unknown", "egner_riehm"):
        елементи["P2O5"] = {
            "норма": None,
            "стан": "невідомо",
            "чому": f"несумісна витяжка P ({p_method}) для методики MidwestLabs (потрібен Bray-1 або Olsen)",
        }
    elif p_idx is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу P"}
    else:
        base_lb = p_row[p_idx]
        # Table 5 — табличні рекомендації; для Достатності при H/VH (p_idx>=3) = 0;
        # для Підтримання й Наростання використовуємо табличне значення Table 5 без вигаданих коефіцієнтів
        lb = 0.0 if (стратегія == "Достатність" and p_idx >= 3) else base_lb
        елементи["P2O5"] = {"норма": round(lb * _LB_ACRE_TO_KG_HA, 1), "стан": "пораховано", "джерело": "Midwest Labs Table 5 (PDF с. 34)"}

    # 3. K2O за Table 8 BCSR (PDF с. 50) + приклад PDF с. 49: (ціль - факт) × 2.4 + винос урожаєм (Table 28, PDF с. 124)
    k_ppm = зона.get("K")
    cec = зона.get("CEC")
    if k_ppm is None or cec is None:
        елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "немає K або ЄКО (CEC) для BCSR Table 8"}
    else:
        targets = table8_k_target_ppm(float(cec))
        if targets is None:
            елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": f"ЄКО={cec} поза межами Table 8 (4–50 meq/100g)"}
        else:
            k_high_ppm, k_norm_ppm = targets
            k_rem_per_t = _TABLE28_K2O_REMOVAL_KG_T.get(культура)
            rem_kg_ha = (float(мірило_т_га) * k_rem_per_t) if (k_rem_per_t is not None) else 0.0
            if стратегія == "Достатність":
                # PDF с. 51: для колосових на зерно достатньо 80–90% бажаного рівня (тільки добудова, без виносу)
                target_k = k_norm_ppm * (0.85 if культура in _SMALL_GRAINS else 1.0)
                col_name = "Normal×0.85 (PDF 51)" if культура in _SMALL_GRAINS else "Normal"
                def_k_ppm = max(0.0, target_k - float(k_ppm))
                dose_k_kg = def_k_ppm * 2.4 * _LB_ACRE_TO_KG_HA
                src_k = f"Midwest Labs Table 8 PDF 50 ({col_name}={target_k:.1f} ppm при CEC={cec}) × 2.4"
            elif стратегія == "Підтримання":
                # Приклад PDF с. 49: (Normal - K_ppm) × 2.4 + винос K2O урожаєм (Table 28, PDF с. 124)
                target_k = k_norm_ppm
                def_k_ppm = max(0.0, target_k - float(k_ppm))
                dose_k_kg = def_k_ppm * 2.4 * _LB_ACRE_TO_KG_HA + rem_kg_ha
                rem_txt = f"+ винос {rem_kg_ha:.1f} кг/га (Table 28 PDF 124)" if k_rem_per_t is not None else "(винос у Table 28 відсутній)"
                src_k = f"Midwest Labs PDF 49 + Table 8 PDF 50 (Normal={target_k:.1f} ppm при CEC={cec}) {rem_txt}"
            else:
                target_k = k_high_ppm
                def_k_ppm = max(0.0, target_k - float(k_ppm))
                dose_k_kg = def_k_ppm * 2.4 * _LB_ACRE_TO_KG_HA + rem_kg_ha
                rem_txt = f"+ винос {rem_kg_ha:.1f} кг/га (Table 28 PDF 124)" if k_rem_per_t is not None else "(винос у Table 28 відсутній)"
                src_k = f"Midwest Labs PDF 49 + Table 8 PDF 50 (High={target_k:.1f} ppm при CEC={cec}) {rem_txt}"
            елементи["K2O"] = {
                "норма": round(dose_k_kg, 1),
                "стан": "пораховано",
                "джерело": src_k,
            }

    # 4. S (PDF с. 38 межі + Table 7 PDF с. 42)
    s_ppm = зона.get("S")
    s_row = _TABLE7_S.get(культура)
    if not s_row:
        елементи["S"] = {"норма": None, "стан": "невідомо", "чому": f"немає в Table 7 для «{культура}»"}
    elif s_ppm is None:
        елементи["S"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу S"}
    else:
        s_idx = _s_rating_idx(float(s_ppm))
        s_lb = s_row[s_idx]
        елементи["S"] = {"норма": round(s_lb * _LB_ACRE_TO_KG_HA, 1), "стан": "пораховано", "джерело": "Midwest Labs PDF 38 + Table 7 PDF 42"}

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
