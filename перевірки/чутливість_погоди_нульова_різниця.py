# -*- coding: utf-8 -*-
"""Чутливість до погоди, порахована програмою, = приватний крок 13 бази до байта.

Приватна сторожа (рішення Власника 23.10.2026 — уся програма на погоді Copernicus).
Копіює теку бази господарства в тимчасову, проганяє там приватний крок 13 і
перенесений модуль `app/core/чутливість_погоди.py` на ТИХ САМИХ входах і порівнює
`weather_sensitivity` і `важкість_років` побайтно. Без приватних даних — NOT RUN
(код 0), що не є PASS. Будь-яка різниця — FAIL (код 1).

Запуск: runtime/python.exe -X utf8 перевірки/чутливість_погоди_нульова_різниця.py [господарство]
"""
import os
import shutil
import sys
import tempfile

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import база_господарства as БГ, чутливість_погоди as ЧП, зміни_даних as ЗД  # noqa: E402

РОБОТА = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def main():
    господарство = sys.argv[1] if len(sys.argv) > 1 else "Агроінвест"
    крок13 = os.path.join(РОБОТА, "_АІК_база", "крок13_нові_аркуші.py")
    тека_бази = БГ.тека_бази(РОБОТА, господарство)
    if not (os.path.isfile(крок13) and тека_бази and os.path.isdir(тека_бази)):
        print("NOT RUN: потрібні приватний крок 13 і база господарства. Це не PASS.")
        return 0
    тимчасова = tempfile.mkdtemp(prefix="ff_чутливість_")
    try:
        стара, нова = os.path.join(тимчасова, "крок13"), os.path.join(тимчасова, "програма")
        shutil.copytree(тека_бази, стара)
        os.makedirs(нова)
        текст = open(крок13, encoding="utf-8").read().replace(
            'ВИХІД = pathlib.Path(__file__).parent / "проміжне"', "ВИХІД = pathlib.Path(%r)" % стара)
        if "ВИХІД = pathlib.Path(%r)" % стара not in текст:
            print("FAIL: крок 13 змінився — не знайдено, куди він пише")
            return 1
        вихід_stdout = sys.stdout
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
        try:
            exec(compile(текст, крок13, "exec"), {"__name__": "__main__", "__file__": крок13})
        finally:
            sys.stdout.close()
            sys.stdout = вихід_stdout
        ЧП.записати(нова, *ЧП.з_бази(тека_бази))
        різні = [ім for ім in ЧП.ФАЙЛИ
                 if ЗД.sha256_файла(os.path.join(стара, ім + ".json")) != ЗД.sha256_файла(os.path.join(нова, ім + ".json"))]
        if різні:
            print("господарство: господарство-пілот · FAIL різні: " + ", ".join(різні))
            return 1
        print("господарство: господарство-пілот · PASS: weather_sensitivity, важкість_років до байта")
        return 0
    finally:
        shutil.rmtree(тимчасова, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
