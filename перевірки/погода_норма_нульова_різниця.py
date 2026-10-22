# -*- coding: utf-8 -*-
"""Нульова різниця: довгий ряд і кліматична норма, перенесені в програму
(`app/core/погода_норма.py`, план «стиль A», К5), дають на даних пілота ті самі
файли до байта, що й приватні кроки конвеєра:
weather_daily_long.json, weather_norm.json, weather_norm_роки.json,
weather_norm_покриття.json. Лише після PASS новий шлях може замінити старий.

Приватна: без даних пілота — NOT RUN (код 0), це не PASS.
Запуск: runtime/python.exe -X utf8 перевірки/погода_норма_нульова_різниця.py
"""
import glob
import hashlib
import os
import sys
import tempfile

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import база_господарства as БГ, погода_норма as ПН  # noqa: E402

РОБОТА = os.path.normpath(os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота"))
ФАЙЛИ = ("weather_daily_long.json", "weather_norm.json", "weather_norm_роки.json", "weather_norm_покриття.json")


def _sha(шлях):
    with open(шлях, "rb") as ф:
        return hashlib.sha256(ф.read()).hexdigest()


def main():
    господарство = sys.argv[1] if len(sys.argv) > 1 else "Агроінвест"
    # Господарство на погодних зонах Copernicus (К5): архів і свіже — ряд зони від 1991 року.
    зони_тека = os.path.join(РОБОТА, господарство, "_прийом_погоди")
    зони = {os.path.basename(ф)[:-4]: ф for ф in glob.glob(os.path.join(зони_тека, "ПЗ_*.csv"))}
    база = БГ.тека_бази(РОБОТА, господарство)
    if зони and all(os.path.isfile(os.path.join(база, ф)) for ф in ФАЙЛИ):
        джерело = os.path.join(зони_тека, "джерело.json")
        тимчасова = tempfile.mkdtemp(prefix="ff_норма_")
        ПН.записати(тимчасова, довгий=ПН.довгий_ряд(зони, зони, джерело), норми=ПН.норма(зони, зони, джерело))
        різні = [ф for ф in ФАЙЛИ if _sha(os.path.join(база, ф)) != _sha(os.path.join(тимчасова, ф))]
        print("погода й норма (погодні зони): %s" % ("РІЗНЯТЬСЯ: " + ", ".join(різні) if різні
                                                    else "PASS · %d файли до байта" % len(ФАЙЛИ)))
        return 1 if різні else 0
    прийом = os.path.join(РОБОТА, "_прийом_погоди")
    # Пара тек пілота: «<ряд>» і «<ряд>_норма». Назва теки — дані господарства, у коді її немає.
    пари = [т[:-len("_норма")] for т in (os.listdir(прийом) if os.path.isdir(прийом) else [])
            if т.endswith("_норма") and os.path.isdir(os.path.join(прийом, т[:-len("_норма")]))]
    if not пари:
        print("NOT RUN: у прийомі погоди немає пари «ряд» / «ряд_норма». Це не PASS.")
        return 0
    ряд = пари[0]
    архів = {os.path.basename(ф)[:-4]: ф for ф in glob.glob(os.path.join(прийом, ряд + "_норма", "AIK_WX-*.csv"))}
    свіже = {os.path.basename(ф)[:-4]: ф for ф in glob.glob(os.path.join(прийом, ряд, "AIK_WX-*.csv"))}
    база = БГ.тека_бази(РОБОТА, господарство)
    if not архів or not свіже or not all(os.path.isfile(os.path.join(база, ф)) for ф in ФАЙЛИ):
        print("NOT RUN: немає рядів чи файлів норми пілота. Це не PASS.")
        return 0
    джерело = os.path.join(прийом, ряд + "_норма", "джерело.json")
    тимчасова = tempfile.mkdtemp(prefix="ff_норма_")
    ПН.записати(тимчасова, довгий=ПН.довгий_ряд(архів, свіже, джерело), норми=ПН.норма(архів, свіже, джерело))
    різні = []
    for ф in ФАЙЛИ:
        зараз, нове = _sha(os.path.join(база, ф)), _sha(os.path.join(тимчасова, ф))
        print("  %s %s" % ("ok   " if зараз == нове else "РІЗНЕ", ф))
        if зараз != нове:
            різні.append(ф)
    if різні:
        print("погода й норма: РІЗНЯТЬСЯ %d файли — перенос не тотожний, новий шлях не вмикати" % len(різні))
        return 1
    print("погода й норма: PASS · %d файли до байта" % len(ФАЙЛИ))
    return 0


if __name__ == "__main__":
    sys.exit(main())
