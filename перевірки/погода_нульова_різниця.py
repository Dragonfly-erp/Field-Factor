# -*- coding: utf-8 -*-
"""Погода сезону, порахована програмою, = нинішні файли бази до байта.

Приватна сторожа (план робочого фактора, B4). Рахує `weather_daily`,
`weather_season`, `weather_season_all` перенесеним кроком 5
(`app/core/погода_прийом.py`) з CSV метеоточок і бази господарства та
порівнює з файлами бази. Без приватних даних — NOT RUN (код 0), що не є
PASS. Будь-яка різниця — FAIL (код 1).

Запуск: runtime/python.exe -X utf8 перевірки/погода_нульова_різниця.py [господарство]
"""
import os
import shutil
import sys
import tempfile

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import база_господарства as БГ, погода_прийом as ПП, зміни_даних as ЗД  # noqa: E402

РОБОТА = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def main():
    господарства = sys.argv[1:] or [г for г in sorted(os.listdir(РОБОТА)) if not г.startswith("_")
                                   and os.path.isdir(os.path.join(РОБОТА, г))
                                   and БГ.опис(РОБОТА, г)["state"] != "NO_BASE_FOR_THIS_FARM"] \
        if os.path.isdir(РОБОТА) else []
    код, перевірено = 0, 0
    for г in господарства:
        тека_бази = БГ.тека_бази(РОБОТА, г)
        база = ПП.прочитати_базу(тека_бази)
        тека = ПП.тека_погоди(РОБОТА, г, база["fields_all"])
        if not тека:
            continue
        параметри = os.path.join(БГ.корінь_звіту(РОБОТА, г), "_АІК_звіт", "pipeline", "params")
        тимчасова = tempfile.mkdtemp(prefix="ff_погода_нуль_")
        try:
            ПП.записати(тимчасова, ПП.обчислити(тека, база, КОРІНЬ, параметри))
            різні = [ім for ім in ПП.ФАЙЛИ
                     if ЗД.sha256_файла(os.path.join(тимчасова, ім + ".json"))
                     != ЗД.sha256_файла(os.path.join(тека_бази, ім + ".json"))]
        finally:
            shutil.rmtree(тимчасова, ignore_errors=True)
        перевірено += 1
        print("господарство: %s · %s" % ("господарство-пілот" if БГ.спільна_належить(РОБОТА, г) else "інше",
                                         "FAIL різні: " + ", ".join(різні) if різні else "PASS 3 файли"))
        if різні:
            код = 1
    if not перевірено:
        print("NOT RUN: немає приватних даних погоди господарства. Це не PASS.")
    return код


if __name__ == "__main__":
    sys.exit(main())
