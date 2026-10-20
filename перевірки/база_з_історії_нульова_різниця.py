# -*- coding: utf-8 -*-
"""База розрахунків, зібрана з історії полів, = нинішня база до байта.

Приватна сторожа (план робочого фактора, B3; DEC-056). Збирає базу
господарства з історії в тимчасову теку (`app/core/база_з_історії.py`) і
порівнює кожен файл із поточною базою. Без приватних даних — NOT RUN (код 0),
що не є PASS. Будь-яка різниця — FAIL (код 1): тоді власна база з історії
не вмикається.

Запуск: runtime/python.exe -X utf8 перевірки/база_з_історії_нульова_різниця.py [господарство]
"""
import os
import shutil
import sys
import tempfile

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import база_господарства as БГ, база_з_історії as Б  # noqa: E402

РОБОТА = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def main():
    господарства = sys.argv[1:] or [г for г in sorted(os.listdir(РОБОТА)) if not г.startswith("_")
                                   and os.path.isdir(os.path.join(РОБОТА, г))
                                   and БГ.опис(РОБОТА, г)["state"] != "NO_BASE_FOR_THIS_FARM"] \
        if os.path.isdir(РОБОТА) else []
    if not господарства:
        print("NOT RUN: немає приватних даних господарства з базою розрахунків. Це не PASS.")
        return 0
    код = 0
    for г in господарства:
        тимчасова = tempfile.mkdtemp(prefix="ff_база_з_історії_")
        try:
            в = Б.нульова_різниця(РОБОТА, г, тимчасова)
        finally:
            shutil.rmtree(тимчасова, ignore_errors=True)
        print("господарство: %s · рядків %s" % ("господарство-пілот" if БГ.спільна_належить(РОБОТА, г) else "інше",
                                               в["рядків"]))
        if в["усе_однаково"]:
            print("  PASS: кожен файл бази з історії = поточний до байта (%d файлів)" % len(в["файли"]))
        else:
            код = 1
            print("  FAIL: різняться %s" % ", ".join(в["різні"]))
    return код


if __name__ == "__main__":
    sys.exit(main())
