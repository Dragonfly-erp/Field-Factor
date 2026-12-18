"""Методика живлення Польща (IUNG-PIB Puławy: IU nr 251, 2024 та IU nr 249, 2021).

Джерела:
- IUNG-PIB, Instrukcja upowszechnieniowa nr 251 «Nawożenie na gruntach ornych
  i trwałych użytkach zielonych», Puławy 2024 (P2O5, K2O, Mg, S, N-бобові).
- IUNG-PIB, Instrukcja upowszechnieniowa nr 249 «Nawożenie upraw rolniczych
  mikroelementami. Nowe liczby graniczne», Puławy 2021 (B, Zn — Tabela 2 Mehlich 3 + Tabela 5).
Примітка: старе видання 2010 р. замінено чиннішою інструкцією IU 251 (2024).
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_poland/1.0"

# Коефіцієнт перерахунку Mg -> MgO (стехіометрія 40.304 / 24.305)
_MG_TO_MGO = 1.658
_P_TO_P2O5 = 2.291
_K_TO_K2O = 1.205

# IU 251, Tabela 5 (с. 9–11, PDF с. 10–12): опорні норми (P2O5, K2O, Mg у кг/га) для СЕРЕДНЬОЇ забезпеченості
# Формат: культура -> [(врожай_т_га, P2O5, K2O, Mg), ...]
_TABELA_5: dict[str, list[tuple[float, float, float, float]]] = {
    "Пшениця озима": [(6.0, 60.0, 90.0, 17.0), (8.0, 80.0, 120.0, 22.0), (10.0, 100.0, 150.0, 28.0)],
    "Ячмінь": [(5.0, 42.0, 100.0, 18.0), (6.0, 51.0, 120.0, 22.0), (7.0, 60.0, 140.0, 25.0)],
    "Жито": [(3.0, 19.0, 60.0, 11.0), (5.0, 45.0, 80.0, 18.0), (7.0, 57.0, 107.0, 22.0)],
    "Овес": [(3.0, 27.0, 36.0, 9.0), (5.0, 45.0, 60.0, 15.0), (7.0, 63.0, 84.0, 21.0)],
    "Ріпак озимий": [(2.5, 50.0, 100.0, 17.0), (3.5, 70.0, 120.0, 24.0), (5.0, 100.0, 150.0, 34.0)],
    "Кукурудза": [(7.0, 70.0, 162.0, 45.0), (9.0, 90.0, 209.0, 62.0), (11.0, 110.0, 240.0, 75.0)],
    "Горох": [(2.5, 33.0, 48.0, 10.0), (3.0, 40.0, 64.0, 12.0), (4.0, 55.0, 96.0, 17.0)],
}

# IU 251, Tabela 6 (с. 12, PDF с. 13): коефіцієнти корекції за класом забезпеченості
_TABELA_6: dict[str, dict[str, float]] = {
    "P2O5": {"b.niska": 1.5, "niska": 1.25, "srednia": 1.0, "wysoka": 0.5, "b.wysoka": 0.25},
    "K2O": {"b.niska": 1.5, "niska": 1.25, "srednia": 1.0, "wysoka": 0.75, "b.wysoka": 0.5},
    "Mg": {"b.niska": 2.0, "niska": 1.5, "srednia": 1.0, "wysoka": 0.85, "b.wysoka": 0.7},
}

# IU 251, Tabela 7 (с. 13, PDF с. 14): дози S (кг/га) залежно від класу забезпеченості
_TABELA_7_S: dict[str, dict[str, float]] = {
    "Пшениця озима": {"b.niska": 35.0, "niska": 30.0, "srednia": 25.0, "wysoka": 0.0, "b.wysoka": 0.0},
    "Ячмінь": {"b.niska": 35.0, "niska": 30.0, "srednia": 25.0, "wysoka": 0.0, "b.wysoka": 0.0},
    "Жито": {"b.niska": 35.0, "niska": 30.0, "srednia": 25.0, "wysoka": 0.0, "b.wysoka": 0.0},
    "Овес": {"b.niska": 35.0, "niska": 30.0, "srednia": 25.0, "wysoka": 0.0, "b.wysoka": 0.0},
    "Горох": {"b.niska": 85.0, "niska": 80.0, "srednia": 75.0, "wysoka": 30.0, "b.wysoka": 0.0},
    "Соя": {"b.niska": 85.0, "niska": 80.0, "srednia": 75.0, "wysoka": 30.0, "b.wysoka": 0.0},
    "Кукурудза": {"b.niska": 60.0, "niska": 50.0, "srednia": 40.0, "wysoka": 20.0, "b.wysoka": 0.0},
    "Ріпак озимий": {"b.niska": 80.0, "niska": 70.0, "srednia": 50.0, "wysoka": 25.0, "b.wysoka": 0.0},
}

# IU 249, Tabela 5 (с. 18, PDF с. 20): позакореневе внесення при дефіциті (кількість * г/га -> кг/га)
_IU249_FOLIAR_KG: dict[str, dict[str, float]] = {
    "Пшениця озима": {"B": 0.20, "Zn": 0.50},    # 1*200 г B, 1*500 г Zn
    "Кукурудза": {"B": 0.40, "Zn": 1.00},        # 2*200 г B, 2*500 г Zn
    "Ріпак озимий": {"B": 0.60, "Zn": 0.0},      # 2*300 г B, Zn '-' (мала чутливість)
    "Горох": {"B": 0.0, "Zn": 0.0},              # '-'
    "Жито": {"B": 0.0, "Zn": 0.0},
    "Ячмінь": {"B": 0.0, "Zn": 0.0},
    "Овес": {"B": 0.0, "Zn": 0.0},
}


def _interp_tabela5(rows: list[tuple[float, float, float, float]], yield_t_ha: float) -> tuple[float, float, float]:
    """Лінійна інтерполяція / екстраполяція опорних точок Tabela 5."""
    if yield_t_ha <= rows[0][0]:
        scale = max(0.0, yield_t_ha / rows[0][0])
        return rows[0][1] * scale, rows[0][2] * scale, rows[0][3] * scale
    for i in range(len(rows) - 1):
        y0, p0, k0, m0 = rows[i]
        y1, p1, k1, m1 = rows[i + 1]
        if yield_t_ha <= y1:
            t = (yield_t_ha - y0) / (y1 - y0)
            return p0 + t * (p1 - p0), k0 + t * (k1 - k0), m0 + t * (m1 - m0)
    # Пропорційно вище верхнього стовпця
    y_top, p_top, k_top, m_top = rows[-1]
    scale = yield_t_ha / y_top
    return p_top * scale, k_top * scale, m_top * scale


def _клас_p2o5(p2o5_mg_100g: float) -> str:
    # Стандартні граничні числа IUNG (mg P2O5/100g): <=5.0 b.niska, 5.1-10.0 niska, 10.1-15.0 srednia, 15.1-20.0 wysoka, >20.0 b.wysoka
    if p2o5_mg_100g <= 5.0:
        return "b.niska"
    if p2o5_mg_100g <= 10.0:
        return "niska"
    if p2o5_mg_100g <= 15.0:
        return "srednia"
    if p2o5_mg_100g <= 20.0:
        return "wysoka"
    return "b.wysoka"


def _клас_k2o(k2o_mg_100g: float, текст_грунту: str) -> str:
    # Граничні числа IUNG для середнього ґрунту (узагальнено; для легкого межа нижча)
    is_light = any(w in (текст_грунту or "").lower() for w in ("sand", "піс", "lekk", "легк"))
    if is_light:
        t = (5.0, 10.0, 15.0, 20.0)
    else:
        t = (7.5, 12.5, 20.0, 25.0)
    if k2o_mg_100g <= t[0]:
        return "b.niska"
    if k2o_mg_100g <= t[1]:
        return "niska"
    if k2o_mg_100g <= t[2]:
        return "srednia"
    if k2o_mg_100g <= t[3]:
        return "wysoka"
    return "b.wysoka"


def _клас_mg(mg_mg_100g: float, текст_грунту: str) -> str:
    is_light = any(w in (текст_грунту or "").lower() for w in ("sand", "піс", "lekk", "легк"))
    t = (2.0, 4.0, 6.0, 8.0) if is_light else (3.0, 5.0, 7.0, 9.0)
    if mg_mg_100g <= t[0]:
        return "b.niska"
    if mg_mg_100g <= t[1]:
        return "niska"
    if mg_mg_100g <= t[2]:
        return "srednia"
    if mg_mg_100g <= t[3]:
        return "wysoka"
    return "b.wysoka"


def _клас_s(s_ppm: float) -> str:
    # Оцінка забезпеченості S (мг/кг = ppm) за IUNG (SO4-S): <5 b.niska, 5-10 niska, 10-15 srednia, 15-25 wysoka, >25 b.wysoka
    if s_ppm < 5.0:
        return "b.niska"
    if s_ppm < 10.0:
        return "niska"
    if s_ppm < 15.0:
        return "srednia"
    if s_ppm < 25.0:
        return "wysoka"
    return "b.wysoka"


def _поріг_b_mehlich3(культура: str, зони_текстура: str, ph: float, c_org: float) -> float | None:
    """IU 249, Tabela 2 (с. 12–13, PDF с. 14–15): граничне число низької забезпеченості B (mg/kg)."""
    if культура == "Кукурудза":
        t = (зони_текстура or "").lower()
        if any(w in t for w in ("clay", "глини", "важк", "ciężk")):
            return 0.80
        if any(w in t for w in ("loam", "сугл", "серед", "średn")):
            return 0.40
        return 0.20  # b. lekkie i lekkie
    if культура in ("Пшениця озима", "Ячмінь", "Овес", "Жито"):
        if ph <= 5.5:
            return 0.10
        if ph <= 6.5:
            return 0.25
        if ph <= 7.2:
            return 0.40
        return 0.55
    if культура == "Ріпак озимий":
        if c_org <= 1.0:
            return 0.30
        if c_org <= 1.5:
            return 0.50
        if c_org <= 2.0:
            return 0.70
        return 0.90
    return None


def _поріг_zn_mehlich3(культура: str, p_m3_ppm: float) -> float | None:
    """IU 249, Tabela 2 (с. 12–13, PDF с. 14–15): граничне число низької забезпеченості Zn (mg/kg)."""
    if культура == "Кукурудза":
        return 3.0 if p_m3_ppm <= 100 else 4.0 if p_m3_ppm <= 200 else 5.0 if p_m3_ppm <= 300 else 7.0
    if культура == "Пшениця озима":
        return 3.0 if p_m3_ppm <= 100 else 3.5 if p_m3_ppm <= 200 else 4.5 if p_m3_ppm <= 300 else 6.0
    if культура in ("Ячмінь", "Овес", "Жито", "Ріпак озимий"):
        return 2.5 if p_m3_ppm <= 100 else 3.0 if p_m3_ppm <= 200 else 4.0 if p_m3_ppm <= 300 else 5.5
    return None


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    ціль_т_га: float,
    стратегія: str = "Підтримання",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує рекомендацію для однієї зони за IUNG-PIB (IU 251 + IU 249)."""
    текстура = str(зона.get("текстура") or "")
    елементи: dict[str, Any] = {}

    # 1. N — IU 251 с. 6–7 (бобові — 30 кг N/га; інші — формула Nnm потребує Ng/Ndorg/Nb -> не з'ясовано)
    if культура in ("Соя", "Горох"):
        елементи["N"] = {
            "норма": 30.0,
            "стан": "пораховано",
            "джерело": "IU 251 Tabela 3 (с. 7): бобові — макс. 30 кг N/га з мінеральних добрив",
        }
    else:
        елементи["N"] = {
            "норма": None,
            "стан": "не з'ясовано",
            "чому": "IU 251 с. 6: формула Nnm потребує Ng (мінерального N), Ndorg та Nb (попередника)",
        }

    # 2. P2O5, K2O, MgO (IU 251 Tabela 5 + Tabela 6)
    rows = _TABELA_5.get(культура)
    if rows is None:
        msg = f"Культура «{культура}» відсутня у Tabela 5 IU 251 (с. 9–12)"
        for ел in ("P2O5", "K2O", "MgO"):
            елементи[ел] = {"норма": None, "стан": "не з'ясовано", "чому": msg}
    elif ціль_т_га is None:
        for ел in ("P2O5", "K2O", "MgO"):
            елементи[ел] = {"норма": None, "стан": "невідомо", "чому": "немає цільової врожайності (мірила)"}
    else:
        base_p, base_k, base_mg = _interp_tabela5(rows, float(ціль_т_га))

        # P2O5 (без тихої конверсії Olsen * 1.6 — приймаємо Egner-Riehm / Bray-1 / Mehlich-3)
        p_method = str(зона.get("P_метод") or "").strip().lower()
        p_raw = (
            зона.get("P_egner")
            if зона.get("P_egner") is not None
            else (зона.get("P_bray") if зона.get("P_bray") is not None else зона.get("P_m3"))
        )
        if p_method in ("olsen", "cal", "kirsanov", "chirikov", "unknown"):
            елементи["P2O5"] = {
                "норма": None,
                "стан": "невідомо",
                "чому": f"несумісна витяжка P ({p_method}) для методики Польща (потрібен Egner-Riehm, Mehlich-3 або Bray-1)",
            }
        elif p_raw is None:
            елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу P (Egner-Riehm / Mehlich-3 / Bray-1)"}
        else:
            p2o5_100g = float(p_raw) * _P_TO_P2O5 / 10.0
            if p2o5_100g > 40.0:
                dose_p = 0.0
            else:
                cls_p = _клас_p2o5(p2o5_100g)
                k6_p = _TABELA_6["P2O5"][cls_p]
                if стратегія == "Достатність":
                    eff_k = min(1.0, k6_p)
                elif стратегія == "Підтримання":
                    eff_k = 1.0 if cls_p in ("b.niska", "niska", "srednia") else k6_p
                else:  # Наростання
                    eff_k = k6_p
                dose_p = base_p * eff_k
            елементи["P2O5"] = {
                "норма": round(dose_p, 1),
                "стан": "пораховано",
                "джерело": f"IU 251 Tabela 5+6 (с. 9–12, P2O5={p2o5_100g:.1f} мг/100г, {стратегія})",
            }

        # K2O
        k_raw = зона.get("K")
        if k_raw is None:
            елементи["K2O"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу K"}
        else:
            k2o_100g = float(k_raw) * _K_TO_K2O / 10.0
            is_light = any(w in текстура.lower() for w in ("sand", "піс", "lekk", "легк"))
            stop_k = 40.0 if is_light else 50.0
            if k2o_100g > stop_k:
                dose_k = 0.0
            else:
                cls_k = _клас_k2o(k2o_100g, текстура)
                k6_k = _TABELA_6["K2O"][cls_k]
                if стратегія == "Достатність":
                    eff_k = min(1.0, k6_k)
                elif стратегія == "Підтримання":
                    eff_k = 1.0 if cls_k in ("b.niska", "niska", "srednia") else k6_k
                else:
                    eff_k = k6_k
                dose_k = base_k * eff_k
            елементи["K2O"] = {
                "норма": round(dose_k, 1),
                "стан": "пораховано",
                "джерело": f"IU 251 Tabela 5+6 (с. 9–12, K2O={k2o_100g:.1f} мг/100г, {стратегія})",
            }

        # MgO (у Tabela 5 наведено чистий Mg -> переведено у MgO = Mg * 1.658)
        mg_raw = зона.get("Mg")
        if mg_raw is None:
            елементи["MgO"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу Mg"}
        else:
            mg_100g = float(mg_raw) / 10.0
            cls_mg = _клас_mg(mg_100g, текстура)
            k6_mg = _TABELA_6["Mg"][cls_mg]
            if стратегія == "Достатність":
                eff_mg = min(1.0, k6_mg)
            elif стратегія == "Підтримання":
                eff_mg = 1.0 if cls_mg in ("b.niska", "niska", "srednia") else k6_mg
            else:
                eff_mg = k6_mg
            dose_mgo = base_mg * _MG_TO_MGO * eff_mg
            елементи["MgO"] = {
                "норма": round(dose_mgo, 1),
                "стан": "пораховано",
                "джерело": f"IU 251 Tabela 5+6 (с. 9–12, Mg={mg_100g:.1f} мг/100г × 1.658 MgO)",
            }

    # 3. S (IU 251 Tabela 7, с. 13)
    s_tbl = _TABELA_7_S.get(культура)
    s_raw = зона.get("S")
    if s_tbl is None:
        елементи["S"] = {"норма": None, "стан": "не з'ясовано", "чому": f"немає в Tabela 7 IU 251"}
    elif s_raw is None:
        елементи["S"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу S"}
    else:
        cls_s = _клас_s(float(s_raw))
        елементи["S"] = {
            "норма": round(s_tbl[cls_s], 1),
            "стан": "пораховано",
            "джерело": f"IU 251 Tabela 7 (с. 13, клас S={cls_s})",
        }

    # 4. B та Zn (IU 249 Tabela 2 Mehlich 3, с. 12–13 + Tabela 5, с. 18)
    foliar = _IU249_FOLIAR_KG.get(культура)
    ph = float(зона.get("pH_H2O") or зона.get("pH") or 6.0)
    om = float(зона.get("OM") or 2.5)
    c_org = om * 0.58  # перерахунок гумус -> Corg
    p_m3 = float(зона["P_bray"]) * 1.15 if isinstance(зона.get("P_bray"), (int, float)) else 120.0

    b_raw = зона.get("B")
    if foliar is None:
        елементи["B"] = {"норма": None, "стан": "не з'ясовано", "чому": "культура відсутня в IU 249"}
    elif b_raw is None:
        елементи["B"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу B"}
    else:
        thr_b = _поріг_b_mehlich3(культура, текстура, ph, c_org)
        if thr_b is None:
            елементи["B"] = {"норма": None, "стан": "не з'ясовано", "чому": "поріг B не визначено в IU 249 Tabela 2"}
        else:
            dose_b = foliar["B"] if float(b_raw) < thr_b else 0.0
            елементи["B"] = {
                "норма": round(dose_b, 2),
                "стан": "пораховано",
                "джерело": f"IU 249 Tabela 2+5 (с. 12–13, 18; B={float(b_raw):.2f} vs поріг {thr_b:.2f})",
            }

    zn_raw = зона.get("Zn")
    if foliar is None:
        елементи["Zn"] = {"норма": None, "стан": "не з'ясовано", "чому": "культура відсутня в IU 249"}
    elif zn_raw is None:
        елементи["Zn"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу Zn"}
    else:
        thr_zn = _поріг_zn_mehlich3(культура, p_m3)
        if thr_zn is None:
            елементи["Zn"] = {"норма": None, "стан": "не з'ясовано", "чому": "поріг Zn не визначено в IU 249 Tabela 2"}
        else:
            dose_zn = foliar["Zn"] if float(zn_raw) < thr_zn else 0.0
            елементи["Zn"] = {
                "норма": round(dose_zn, 2),
                "стан": "пораховано",
                "джерело": f"IU 249 Tabela 2+5 (с. 12–13, 18; Zn={float(zn_raw):.2f} vs поріг {thr_zn:.2f})",
            }

    if вапно_ядра is not None:
        елементи["вапно"] = dict(вапно_ядра, джерело="Єдине ядро вапнування (живлення_книги.py / liming.py)")
    else:
        елементи["вапно"] = {"норма": None, "стан": "невідомо", "чому": "методика не тримає власного калькулятора вапна"}

    return {
        "версія_правил": ВЕРСІЯ_ПРАВИЛ,
        "елементи": елементи,
        "стан": "пораховано",
        "позначки": ["Джерело: IUNG-PIB Puławy IU nr 251 (2024) + IU nr 249 (2021)"],
    }
