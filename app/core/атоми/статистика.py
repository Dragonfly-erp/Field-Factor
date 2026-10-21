# -*- coding: utf-8 -*-
"""Статистика для похідних атомів: тренд, мінливість, кореляція, регресія (план 21.10.2026, Е5).

Лише стандартна бібліотека. Кожна функція повертає `None`, якщо спостережень
замало або ряд виродився (усі значення однакові) — невідомо не дорівнює нулю.
"""

import math
import statistics


def _пари(xs, ys):
    return [(float(x), float(y)) for x, y in zip(xs, ys) if x is not None and y is not None]


def тейл_сен(xs, ys, мінімум=4):
    """Нахил Тейла–Сена: медіана нахилів усіх пар; стійкий до одного аномального року."""
    п = _пари(xs, ys)
    if len(п) < мінімум:
        return None
    нахили = [(y2 - y1) / (x2 - x1) for i, (x1, y1) in enumerate(п) for x2, y2 in п[i + 1:] if x2 != x1]
    return statistics.median(нахили) if нахили else None


def cv(значення, мінімум=3):
    """Коефіцієнт варіації, % (стандартне відхилення вибірки / середнє)."""
    в = [float(v) for v in значення if v is not None]
    if len(в) < мінімум:
        return None
    середнє = statistics.fmean(в)
    if середнє == 0:
        return None
    return statistics.stdev(в) / abs(середнє) * 100


def пірсон(xs, ys, мінімум=5):
    """Коефіцієнт кореляції Пірсона r або None."""
    п = _пари(xs, ys)
    if len(п) < мінімум:
        return None
    x̄ = statistics.fmean(x for x, _ in п)
    ȳ = statistics.fmean(y for _, y in п)
    sxy = sum((x - x̄) * (y - ȳ) for x, y in п)
    sxx = sum((x - x̄) ** 2 for x, _ in п)
    syy = sum((y - ȳ) ** 2 for _, y in п)
    if sxx == 0 or syy == 0:
        return None
    return sxy / math.sqrt(sxx * syy)


def мнк(xs, ys, мінімум=5):
    """Лінійна регресія найменших квадратів → {нахил, перетин, r2, n} або None."""
    п = _пари(xs, ys)
    if len(п) < мінімум:
        return None
    x̄ = statistics.fmean(x for x, _ in п)
    ȳ = statistics.fmean(y for _, y in п)
    sxx = sum((x - x̄) ** 2 for x, _ in п)
    if sxx == 0:
        return None
    нахил = sum((x - x̄) * (y - ȳ) for x, y in п) / sxx
    перетин = ȳ - нахил * x̄
    syy = sum((y - ȳ) ** 2 for _, y in п)
    залишок = sum((y - перетин - нахил * x) ** 2 for x, y in п)
    r2 = 1 - залишок / syy if syy else None
    return {"нахил": нахил, "перетин": перетин, "r2": r2, "n": len(п)}


def довіра_за_кількістю(n, мінімум):
    """Довіра похідного атома за кількістю спостережень: дані свої (B), але вибірка мала.

    ≥ 2×мінімум → B; ≥ мінімум+2 → C; ≥ мінімум → D; менше → None (атом невідомий).
    """
    if n is None or n < мінімум:
        return None
    if n >= 2 * мінімум:
        return "B"
    if n >= мінімум + 2:
        return "C"
    return "D"
