# -*- coding: utf-8 -*-
"""Контрольні лічби (контракт 25.10, крок Е0.1).

Сторожа незмінних чисел стереже числа екранів. Ця — лічби, на які спираються кроки плану:
- загальна база консультанта: непорожні довідники й активні записи — по кожному довіднику
  (етап 2: «29 груп і 23 631 запис»);
- кухня атомів господарства: значень усього й за станом, прогонів (етап 3: нульова різниця);
- полів у базі господарства;
- головне число показаного звіту — з еталона сторожі незмінних чисел (вона його й перевіряє).

Приватна: знімок лежить у `робота/_знімки_до/контрольні_лічби.json` і в Git не потрапляє.
Без даних — NOT RUN (код 0), це не PASS.

Запуск:
    runtime/python.exe -X utf8 перевірки/контрольні_лічби.py --знімок   # записати знімок
    runtime/python.exe -X utf8 перевірки/контрольні_лічби.py            # звірити зі знімком
Код виходу 1 — лічба зрушила. Зрушення, яке робить сам крок (новий довідник, імпорт знань),
фіксується новим знімком і записом причини в журналі ходу виконання.
"""
import argparse
import contextlib
import datetime
import json
import os
import sqlite3
import subprocess
import sys

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core import база_господарства as БГ  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402

РОБОТА = os.path.normpath(os.path.abspath(os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")))
ЗНІМОК = os.path.join(РОБОТА, "_знімки_до", "контрольні_лічби.json")


def _лише_читати(шлях):
    # closing: «with» самого з'єднання лише фіксує транзакцію, а файл лишає відкритим.
    return contextlib.closing(sqlite3.connect("file:%s?mode=ro" % шлях.replace("\\", "/"), uri=True))


def довідники():
    шлях = os.path.join(РОБОТА, "_база_знань", "знання.sqlite")
    if not os.path.isfile(шлях):
        return None
    with _лише_читати(шлях) as з:
        групи = dict(з.execute("select довідник, count(*) from записи where архів = 0 group by довідник"))
    return {"груп": len(групи), "записів": sum(групи.values()), "по_довідниках": dict(sorted(групи.items()))}


def кухня(господарство):
    шлях = os.path.join(РОБОТА, господарство, "_кухня", "атоми.sqlite")
    if not os.path.isfile(шлях):
        return None
    with _лише_читати(шлях) as з:
        за_станом = dict(з.execute("select стан, count(*) from значення group by стан"))
        прогонів = з.execute("select count(*) from прогони").fetchone()[0]
    return {"значень": sum(за_станом.values()), "за_станом": dict(sorted(за_станом.items())), "прогонів": прогонів}


def головне_число(господарство):
    шлях = os.path.join(РОБОТА, "_приватні_перевірки", "незмінні_числа", господарство + ".json")
    if not os.path.isfile(шлях):
        return None
    with open(шлях, encoding="utf-8") as ф:
        return json.load(ф).get("головне_число")


def зняти(господарство):
    return {
        "довідники": довідники(),
        "кухня_атомів": кухня(господарство),
        "полів": len(НД.номери_бази(БГ.корінь_бази(РОБОТА, господарство))),
        "головне_число": головне_число(господарство)}


def _коміт():
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=КОРІНЬ, text=True).strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def _розбіжності(було, стало, шлях=""):
    if isinstance(було, dict) and isinstance(стало, dict):
        for к in sorted(set(було) | set(стало)):
            yield from _розбіжності(було.get(к), стало.get(к), шлях + "/" + к)
    elif було != стало:
        yield "%s: було %s, стало %s" % (шлях, було, стало)


def main():
    п = argparse.ArgumentParser()
    п.add_argument("господарство", nargs="?", default="Агроінвест")
    п.add_argument("--знімок", action="store_true", help="записати новий знімок лічб")
    а = п.parse_args()
    if not os.path.isdir(БГ.тека_бази(РОБОТА, а.господарство)):
        print("NOT RUN: бази господарства немає. Це не PASS.")
        return 0
    зараз = зняти(а.господарство)
    д, к = зараз["довідники"] or {}, зараз["кухня_атомів"] or {}
    print("довідників %s · записів %s · значень атомів %s · прогонів %s · полів %s · головне число %s"
          % (д.get("груп"), д.get("записів"), к.get("значень"), к.get("прогонів"), зараз["полів"], зараз["головне_число"]))
    if а.знімок:
        os.makedirs(os.path.dirname(ЗНІМОК), exist_ok=True)
        зараз.update({"господарство": а.господарство, "знято": datetime.datetime.now().isoformat(timespec="seconds"),
                      "коміт": _коміт()})
        with open(ЗНІМОК, "w", encoding="utf-8") as ф:
            json.dump(зараз, ф, ensure_ascii=False, indent=1)
        print("знімок записано")
        return 0
    if not os.path.isfile(ЗНІМОК):
        print("NOT RUN: знімка немає — спершу --знімок. Це не PASS.")
        return 0
    with open(ЗНІМОК, encoding="utf-8") as ф:
        знімок = json.load(ф)
    різні = list(_розбіжності({к: знімок.get(к) for к in зараз}, зараз))
    print("знімок від %s (коміт %s)" % (знімок.get("знято"), знімок.get("коміт")))
    if not різні:
        print("контрольні лічби: усе тримає")
        return 0
    for р in різні[:40]:
        print("  ПРОВАЛ " + р)
    print("контрольні лічби: ЗРУШИЛО у %d місцях" % len(різні))
    return 1


if __name__ == "__main__":
    sys.exit(main())
