# -*- coding: utf-8 -*-
"""Рельєф, зібраний програмою, = нинішній `рельєф_полів.json` до байта.

Приватна сторожа (план робочого фактора, D «рельєф»). Збирає рельєф полів
і зон з контурів картотеки (`app/core/рельєф_господарства.py`) і порівнює
з файлом господарства. Без приватних даних — NOT RUN (код 0), що не є
PASS. Будь-яка різниця — FAIL (код 1).

Запуск: runtime/python.exe -X utf8 перевірки/рельєф_нульова_різниця.py [господарство]
"""
import os
import sys

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import рельєф_господарства as РГ  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

РОБОТА = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def main():
    господарства = sys.argv[1:] or ([г for г in sorted(os.listdir(РОБОТА))
                                     if os.path.isfile(os.path.join(РОБОТА, г, "_рельєф", РГ.ФАЙЛ))]
                                    if os.path.isdir(РОБОТА) else [])
    if not господарства:
        print("NOT RUN: немає приватного рельєфу господарства. Це не PASS.")
        return 0
    код = 0
    for г in господарства:
        дані, стан = РГ.зібрати(Картотека(РОБОТА), г, os.path.join(РОБОТА, "_кеш_рельєфу"))
        with open(os.path.join(РОБОТА, г, "_рельєф", РГ.ФАЙЛ), "rb") as ф:
            однаково = дані is not None and РГ.байти(дані) == ф.read()
        print("господарство №%d · полів %s · %s" % (господарства.index(г) + 1, стан.get("fields"),
                                                     "PASS" if однаково else "FAIL"))
        if not однаково:
            код = 1
    return код


if __name__ == "__main__":
    sys.exit(main())
