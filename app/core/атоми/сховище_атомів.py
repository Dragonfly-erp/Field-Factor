# -*- coding: utf-8 -*-
"""Сховище значень атомів господарства — кухня, не загальна база (план 21.10.2026, Е5 · §1.5 п. 2).

`робота/<господарство>/_кухня/атоми.sqlite`. Кожен рядок — одне значення:
вид атома + адреса (поле, культура, сезон, зона) + значення + одиниця + довіра
+ походження + джерело + метод і його версія + час перерахунку. Перерахунок
замінює знімок цілком однією транзакцією; попередній знімок лишається в
таблиці `прогони` як підсумок (скільки значень, коли), щоб було видно рух.

JSON-атоми збирача (`_атоми/<поле>.json`) лишаються читабельними; це сховище —
те, з чого читають довідник «Атоми», граф і знеособлення.
"""

import datetime as _dt
import json
import os
import sqlite3

from . import види as В

СХЕМА = """
CREATE TABLE IF NOT EXISTS значення (
    ід TEXT, вид TEXT NOT NULL, поле TEXT NOT NULL, культура TEXT, сезон INTEGER, зона TEXT,
    назва TEXT, значення TEXT, одиниця TEXT, стан TEXT, довіра TEXT, походження TEXT,
    джерело TEXT, метод TEXT, версія_методу TEXT, спостережень INTEGER, примітка TEXT, перераховано TEXT);
CREATE INDEX IF NOT EXISTS значення_вид ON значення(вид);
CREATE INDEX IF NOT EXISTS значення_поле ON значення(поле);
CREATE TABLE IF NOT EXISTS прогони (коли TEXT, значень INTEGER, видів INTEGER, полів INTEGER, знімок TEXT);
"""


def шлях(корінь, господарство):
    return os.path.join(корінь, господарство, "_кухня", "атоми.sqlite")


def _зєднання(шлях_):
    os.makedirs(os.path.dirname(шлях_), exist_ok=True)
    з = sqlite3.connect(шлях_)
    з.executescript(СХЕМА)
    return з


def _рядок(а, коли):
    адр = а.get("address") or {}
    код = а.get("kind") or В.вид_атома(а)
    if код in (None, "невідомий"):
        return None
    сезон = адр.get("harvest_season")
    return (а.get("id"), код, адр.get("field"), адр.get("crop"), сезон if isinstance(сезон, int) else None,
            адр.get("zone"), а.get("name"), json.dumps(а.get("value"), ensure_ascii=False, default=str),
            а.get("unit"), а.get("state"), а.get("confidence"), а.get("origin"),
            None if а.get("source") is None else str(а.get("source")),
            None if а.get("method") is None else str(а.get("method")), адр.get("method_version"),
            а.get("observations"), None if а.get("note") is None else str(а.get("note")), коли)


def записати(корінь, господарство, атоми_за_полями, знімок=None):
    """Замінити знімок значень атомів господарства. → підсумок {значень, видів, полів, службових}."""
    коли = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    рядки, службових = [], 0
    for атоми in (атоми_за_полями or {}).values():
        for а in атоми:
            р = _рядок(а, коли)
            if р is None:
                службових += 1
            else:
                рядки.append(р)
    з = _зєднання(шлях(корінь, господарство))
    try:
        with з:
            з.execute("DELETE FROM значення")
            з.executemany("INSERT INTO значення VALUES (%s)" % ",".join("?" * 18), рядки)
            видів = len({р[1] for р in рядки})
            полів = len({р[2] for р in рядки})
            з.execute("INSERT INTO прогони VALUES (?,?,?,?,?)", (коли, len(рядки), видів, полів, знімок))
    finally:
        з.close()
    return {"значень": len(рядки), "видів": видів, "полів": полів, "службових": службових, "коли": коли}


def замінити_поля(корінь, господарство, атоми_за_полями, знімок=None, крім_видів=()):
    """Замінити значення лише цих полів (перерахунок залежного, Е3.3); решта полів не чіпається.
    → підсумок {значень, видів, полів, службових}."""
    коли = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    рядки, службових = [], 0
    for атоми in (атоми_за_полями or {}).values():
        for а in атоми:
            р = _рядок(а, коли)
            if р is None:
                службових += 1
            else:
                рядки.append(р)
    з = _зєднання(шлях(корінь, господарство))
    try:
        with з:
            крім = list(крім_видів)
            з.executemany("DELETE FROM значення WHERE поле = ?" + (" AND вид NOT IN (%s)" % ",".join("?" * len(крім)) if крім else ""),
                          [(п, *крім) for п in атоми_за_полями])
            з.executemany("INSERT INTO значення VALUES (%s)" % ",".join("?" * 18), рядки)
            видів = len({р[1] for р in рядки})
            з.execute("INSERT INTO прогони VALUES (?,?,?,?,?)", (коли, len(рядки), видів, len(атоми_за_полями), знімок))
    finally:
        з.close()
    return {"значень": len(рядки), "видів": видів, "полів": len(атоми_за_полями), "службових": службових, "коли": коли}


def замінити_види(корінь, господарство, види, атоми_за_полями):
    """Замінити значення лише цих видів на цих полях (висновки «Фактора поля», Е3.4); решта не чіпається."""
    коли = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    рядки = [р for атоми in (атоми_за_полями or {}).values() for р in (_рядок(а, коли) for а in атоми) if р is not None]
    види = list(види)
    з = _зєднання(шлях(корінь, господарство))
    try:
        with з:
            з.executemany("DELETE FROM значення WHERE поле = ? AND вид IN (%s)" % ",".join("?" * len(види)),
                          [(п, *види) for п in атоми_за_полями])
            з.executemany("INSERT INTO значення VALUES (%s)" % ",".join("?" * 18), рядки)
    finally:
        з.close()
    return {"значень": len(рядки), "полів": len(атоми_за_полями), "коли": коли}


def покриття(корінь, господарство, види):
    """Скільки полів мають хоч одне відоме значення будь-якого з видів, і скільки полів у сховищі.
    → (з_відомим, усього) — для паспорта розв'язувача «бере з кошика · повнота»."""
    ш = шлях(корінь, господарство)
    if not os.path.isfile(ш):
        return 0, 0
    з = _зєднання(ш)
    try:
        усього = з.execute("SELECT COUNT(DISTINCT поле) FROM значення").fetchone()[0]
        види = list(види)
        відомих = з.execute("SELECT COUNT(DISTINCT поле) FROM значення WHERE стан = 'KNOWN' AND вид IN (%s)"
                            % ",".join("?" * len(види)), види).fetchone()[0] if види else 0
        return відомих, усього
    finally:
        з.close()


def читати(корінь, господарство, поле=None, вид=None):
    """→ список значень (словники) за полем і/або видом."""
    ш = шлях(корінь, господарство)
    if not os.path.isfile(ш):
        return []
    умови, аргументи = [], []
    if поле:
        умови.append("поле = ?")
        аргументи.append(поле)
    if вид:
        умови.append("вид = ?")
        аргументи.append(вид)
    з = _зєднання(ш)
    try:
        з.row_factory = sqlite3.Row
        sql = "SELECT * FROM значення" + (" WHERE " + " AND ".join(умови) if умови else "")
        вихід = []
        for р in з.execute(sql + " ORDER BY поле, вид, сезон", аргументи):
            д = dict(р)
            д["значення"] = json.loads(д["значення"]) if д["значення"] is not None else None
            вихід.append(д)
        return вихід
    finally:
        з.close()


def за_видами(корінь, господарство):
    """→ {вид: {значень, відомих, полів}} — покриття для довідника «Атоми»."""
    ш = шлях(корінь, господарство)
    if not os.path.isfile(ш):
        return {}
    з = _зєднання(ш)
    try:
        return {р[0]: {"значень": р[1], "відомих": р[2], "полів": р[3]} for р in з.execute(
            "SELECT вид, COUNT(*), SUM(стан = 'KNOWN'), COUNT(DISTINCT поле) FROM значення GROUP BY вид")}
    finally:
        з.close()


def прогони(корінь, господарство):
    ш = шлях(корінь, господарство)
    if not os.path.isfile(ш):
        return []
    з = _зєднання(ш)
    try:
        return [dict(zip(("коли", "значень", "видів", "полів", "знімок"), р))
                for р in з.execute("SELECT * FROM прогони ORDER BY коли")]
    finally:
        з.close()
