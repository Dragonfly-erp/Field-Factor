"""Методика живлення Онтаріо (OMAFRA Publication 611, Soil Fertility Handbook).

Джерело: OMAFRA Publication 611 — Soil Fertility Handbook (Ontario Ministry of
Agriculture, Food and Rural Affairs).
Обсяг у Pub 611:
- Olsen P (sodium bicarbonate): таблиця достатності для кукурудзи (Table 7-5, с. 161 / PDF с. 175)
  та формула Buildup & Maintenance (с. 163–165 / PDF с. 177–179: критичний рівень 16 ppm,
  37 кг P2O5/га на +1 ppm Olsen P за 4 роки + винос урожаєм).
- Винос елементів урожаєм для польових культур (Table 7-10, с. 175 / PDF с. 189).
- Норми N та K2O за аналізом ґрунту Pub 611 не містить (відсилає до Pub 811) -> «не з'ясовано».
"""
from __future__ import annotations

from typing import Any

ВЕРСІЯ_ПРАВИЛ = "живлення_ontario/1.0"

# Table 7-5 (book p. 161, PDF p. 175): Sufficiency recommendation for corn (kg P2O5/ha)
# Діапазони Olsen P (ppm): (верхня_межа_включно, норма_кг_га)
_OLSEN_P_CORN_SUFF: list[tuple[float, float]] = [
    (3.0, 110.0),
    (5.0, 100.0),
    (7.0, 90.0),
    (9.0, 70.0),
    (12.0, 50.0),
    (15.0, 20.0),
    (20.0, 20.0),
    (30.0, 20.0),
    (60.0, 0.0),
]

# p. 163–165 (PDF p. 177–179): Buildup & Maintenance parameters
_P_CRITICAL_OLSEN_PPM = 16.0
_P_BUILDUP_KG_PER_PPM = 37.0
_P_BUILDUP_YEARS = 4.0

# Table 7-10 (book p. 175, PDF p. 189): Field crop nutrient removal in Ontario (kg/t, середина діапазону)
ВИНОС_НА_1Т: dict[str, dict[str, float]] = {
    "Кукурудза": {"N": 14.6, "P2O5": 7.25, "K2O": 4.9, "Mg": 1.55, "S": 1.25},
    "Соя": {"N": 64.5, "P2O5": 14.0, "K2O": 23.15, "Mg": 2.65, "S": 0.67},
    "Пшениця": {"N": 20.0, "P2O5": 9.75, "K2O": 6.0, "Mg": 2.67, "S": 1.33},
    "Пшениця озима": {"N": 20.0, "P2O5": 9.75, "K2O": 6.0, "Mg": 2.67, "S": 1.33},
    "Пшениця яра": {"N": 20.0, "P2O5": 9.75, "K2O": 6.0, "Mg": 2.67, "S": 1.33},
    "Ріпак": {"N": 42.2, "P2O5": 24.45, "K2O": 12.2, "Mg": 6.0, "S": 6.67},
    "Ріпак озимий": {"N": 42.2, "P2O5": 24.45, "K2O": 12.2, "Mg": 6.0, "S": 6.67},
    "Ячмінь": {"N": 20.6, "P2O5": 8.06, "K2O": 6.25, "Mg": 1.11, "S": 1.67},
    "Ячмінь озимий": {"N": 20.6, "P2O5": 8.06, "K2O": 6.25, "Mg": 1.11, "S": 1.67},
    "Ячмінь ярий": {"N": 20.6, "P2O5": 8.06, "K2O": 6.25, "Mg": 1.11, "S": 1.67},
    "Овес": {"N": 22.3, "P2O5": 7.92, "K2O": 6.04, "Mg": 1.25, "S": 2.08},
    "Жито": {"N": 20.55, "P2O5": 7.14, "K2O": 6.25, "Mg": 1.43, "S": 2.68},
}


def _suff_olsen_corn(p_olsen: float) -> float:
    for upper, rate in _OLSEN_P_CORN_SUFF:
        if p_olsen <= upper:
            return rate
    return 0.0


def розрахунок_зони(
    зона: dict[str, Any],
    культура: str,
    ціль_т_га: float,
    стратегія: str = "Достатність",
    вапно_ядра: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Розраховує рекомендацію для однієї зони за OMAFRA Pub 611."""
    if культура not in ВИНОС_НА_1Т:
        return {
            "версія_правил": ВЕРСІЯ_ПРАВИЛ,
            "елементи": {},
            "стан": "невідомо",
            "позначки": [f"Культура «{культура}» відсутня у Table 7-10 OMAFRA Pub 611"],
        }

    rem = ВИНОС_НА_1Т[культура]
    p_method = str(зона.get("P_метод") or "").strip().lower()
    p_olsen = зона.get("P_olsen")
    елементи: dict[str, Any] = {
        "N": {
            "норма": None,
            "стан": "не з'ясовано",
            "чому": "OMAFRA Pub 611 не містить таблиць нормування N (лише винос у Table 7-10; норми в Pub 811)",
        },
        "K2O": {
            "норма": None,
            "стан": "не з'ясовано",
            "чому": "OMAFRA Pub 611 не містить таблиць нормування K2O (лише винос у Table 7-10; норми в Pub 811)",
        },
    }
    if p_method and p_method != "olsen":
        p_olsen = None
        елементи["P2O5"] = {
            "норма": None,
            "стан": "невідомо",
            "чому": f"несумісна витяжка P ({p_method}) для методики Онтаріо (потрібен виключно Olsen P)",
        }
    elif p_olsen is None:
        елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає аналізу Olsen P (P_olsen)"}
    else:
        pv = float(p_olsen)
        rem_p = (float(ціль_т_га) * rem["P2O5"]) if (ціль_т_га is not None and float(ціль_т_га) > 0) else None
        if стратегія == "Достатність":
            if культура == "Кукурудза":
                dose_p = _suff_olsen_corn(pv)
                src = f"Pub 611 Table 7-5 (с. 161): Olsen P={pv:.1f} ppm -> {dose_p:.0f} кг/га"
            else:
                елементи["P2O5"] = {
                    "норма": None,
                    "стан": "не з'ясовано",
                    "чому": f"Table 7-5 Pub 611 наведено лише для кукурудзи (для «{культура}» у Достатності див. Pub 811)",
                }
                dose_p = None
                src = ""
        elif стратегія == "Підтримання":
            # Вище 30 ppm Olsen P — 0; інакше винос (Table 7-10)
            if pv > 30.0:
                dose_p = 0.0
                src = f"Pub 611 с. 163–165 + Table 7-10 (с. 175): Olsen P={pv:.1f} ppm > 30 ppm -> 0"
            elif rem_p is None:
                елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає цільової врожайності (мірила)"}
                dose_p = None
                src = ""
            else:
                dose_p = rem_p
                src = f"Pub 611 с. 163–165 + Table 7-10 (с. 175): підтримання виносу P2O5 (Olsen P={pv:.1f} ppm)"
        else:
            # Наростання (Buildup & Maintenance, с. 165):
            # [(16 - Olsen P) * 37 / 4] + винос урожаєм (для <= 30 ppm; вище 30 ppm -> 0)
            if pv > 30.0:
                dose_p = 0.0
                src = f"Pub 611 с. 165: Olsen P={pv:.1f} ppm > 30 ppm -> 0"
            elif rem_p is None:
                елементи["P2O5"] = {"норма": None, "стан": "невідомо", "чому": "немає цільової врожайності (мірила)"}
                dose_p = None
                src = ""
            else:
                buildup = max(0.0, (_P_CRITICAL_OLSEN_PPM - pv) * _P_BUILDUP_KG_PER_PPM / _P_BUILDUP_YEARS)
                dose_p = buildup + rem_p
                src = (
                    f"Pub 611 с. 165: [(16 − {pv:.1f}) × 37 / 4] + винос {rem_p:.1f} "
                    "(Table 7-10, с. 175)"
                )

        if dose_p is not None:
            елементи["P2O5"] = {"норма": round(dose_p, 1), "стан": "пораховано", "джерело": src}

    if вапно_ядра is not None:
        елементи["вапно"] = dict(вапно_ядра, джерело="Єдине ядро вапнування (живлення_книги.py / liming.py)")
    else:
        елементи["вапно"] = {"норма": None, "стан": "невідомо", "чому": "методика не тримає власного калькулятора вапна"}

    return {
        "версія_правил": ВЕРСІЯ_ПРАВИЛ,
        "елементи": елементи,
        "стан": "пораховано",
        "позначки": ["Джерело: OMAFRA Publication 611 (Olsen P + Table 7-10 винос; N і K2O не з'ясовано у Pub 611)"],
    }
