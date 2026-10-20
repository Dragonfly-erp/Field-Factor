# -*- coding: utf-8 -*-
"""Прийом ґрунту дає ті самі рядки, що вже читають розрахунки.

Приватна сторожа (зауваження Власника №5): справжній протокол лабораторії
господарства-пілота, прочитаний `app/core/прийом_ґрунту.py`, має збігтися
з рядками цього протоколу в `робота/_АІК_база/проміжне/ґрунт.json`
значення в значення. Без протоколу або без ґрунт.json — NOT RUN (код 0),
що не є PASS. Розбіжність — FAIL (код 1).

Запуск: runtime/python.exe -X utf8 перевірки/ґрунт_прийом_нульова_різниця.py <протокол.xlsx>
"""
import json
import math
import os
import sys

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import прийом_ґрунту  # noqa: E402

ҐРУНТ = os.path.join(os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота"),
                     "_АІК_база", "проміжне", "ґрунт.json")


def однакові(а, б):
    if isinstance(а, float) and isinstance(б, float):
        return math.isclose(а, б, rel_tol=0, abs_tol=1e-9)
    return а == б


def main():
    if len(sys.argv) < 2 or not os.path.isfile(sys.argv[1]) or not os.path.isfile(ҐРУНТ):
        print("NOT RUN: потрібні протокол лабораторії і приватний ґрунт.json. Це не PASS.")
        return 0
    прочитано = прийом_ґрунту.прочитати_протокол(sys.argv[1])
    номер = прочитано["протокол"]["номер"]
    еталон = {р["zone_id"]: р for р in json.load(open(ҐРУНТ, encoding="utf-8"))
              if р.get("протокол") == номер}
    нові = {р["zone_id"]: р for р in прочитано["рядки"]}
    розбіжності = []
    for зона, е in еталон.items():
        н = нові.get(зона)
        if н is None:
            розбіжності.append((зона, "немає в прочитаному"))
            continue
        for ключ, значення in е.items():
            if not однакові(значення, н.get(ключ)):
                розбіжності.append((зона, "%s: %r ≠ %r" % (ключ, значення, н.get(ключ))))
        зайві = set(н) - set(е)
        if зайві:
            розбіжності.append((зона, "зайві ключі: %s" % sorted(зайві)))
    поза = sorted(set(нові) - set(еталон))
    print("протокол %s · у розрахунках %d зон · прочитано %d · поза розрахунками %d"
          % (номер, len(еталон), len(нові), len(поза)))
    for р in розбіжності[:30]:
        print("  РІЗНИЦЯ", *р)
    if розбіжності or not еталон:
        print("FAIL: прочитане розходиться з рядками розрахунків")
        return 1
    print("PASS: кожна зона протоколу в розрахунках збігається значення в значення")
    return 0


if __name__ == "__main__":
    sys.exit(main())
