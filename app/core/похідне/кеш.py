# -*- coding: utf-8 -*-
"""Кеш блюда «погода року» — окремо від даних господарства, з ключем свіжості за входами (ІП-23, ІП-26).

Ключ = sha256 від: відбитків прочитаних входів (вміст файлів, шляхи відносно кореня картотеки), версії кухні й
сировини, воріт читача, дати знання, параметрів виклику й відбитка коду цього пакета. Кеш — не джерело фактів:
пам'ять (LRU) і, за бажанням, тека, яку дає той, хто кличе; тека всередині даних господарства — відмова.
"""

import hashlib
import io
import json
import os
import threading
from collections import OrderedDict

ТЕКА_КОДУ = os.path.dirname(os.path.abspath(__file__))
МАКС_У_ПАМЯТІ = 4
_ПАМЯТЬ = OrderedDict()
_ЗАМОК = threading.Lock()


def відбиток_коду():
    h = hashlib.sha256()
    for і in sorted(os.listdir(ТЕКА_КОДУ)):
        if і.endswith(".py"):
            with io.open(os.path.join(ТЕКА_КОДУ, і), "rb") as ф:
                h.update(і.encode("utf-8") + b"\0" + hashlib.sha256(ф.read().replace(b"\r\n", b"\n")).digest())
    return h.hexdigest()


def _поля_відбиток(поля):
    return hashlib.sha256(json.dumps(поля, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def ключ_свіжості(дані, кухня, **параметри):
    вміст = {"входи": дані.get("відбитки") or {}, "ряди": {з: р.відбиток for з, р in sorted(дані["ряди"].items())},
             "поля": _поля_відбиток(дані["поля"]), "кухня": кухня.версії() if кухня is not None else None,
             "параметри": параметри, "код": відбиток_коду()}
    return hashlib.sha256(json.dumps(вміст, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def _перевірити_теку(тека, заборонені):
    т = os.path.normcase(os.path.abspath(тека))
    for з in заборонені or ():
        з = os.path.normcase(os.path.abspath(з))
        if т == з or т.startswith(з.rstrip("\\/") + os.sep):
            raise ValueError("кеш блюда не може лежати в даних господарства: %s" % тека)


def взяти_або_обчислити(дані, кухня, обчислити, тека_кешу=None, заборонені=(), **параметри):
    """→ (блюдо, ключ, звідки: «пам'ять» | «тека» | «обчислено»)."""
    ключ = ключ_свіжості(дані, кухня, **параметри)
    with _ЗАМОК:
        if ключ in _ПАМЯТЬ:
            _ПАМЯТЬ.move_to_end(ключ)
            return _ПАМЯТЬ[ключ], ключ, "пам'ять"
    шлях = None
    if тека_кешу:
        _перевірити_теку(тека_кешу, заборонені)
        шлях = os.path.join(тека_кешу, ключ + ".json")
        if os.path.isfile(шлях):
            with io.open(шлях, encoding="utf-8") as ф:
                блюдо = json.load(ф)
            _покласти(ключ, блюдо)
            return блюдо, ключ, "тека"
    блюдо = dict(обчислити(), ключ_свіжості=ключ)
    _покласти(ключ, блюдо)
    if шлях:
        os.makedirs(тека_кешу, exist_ok=True)
        тимч = шлях + ".tmp"
        with io.open(тимч, "w", encoding="utf-8", newline="\n") as ф:
            json.dump(блюдо, ф, ensure_ascii=False, sort_keys=True, indent=None, separators=(",", ":"))
        os.replace(тимч, шлях)
    return блюдо, ключ, "обчислено"


def _покласти(ключ, блюдо):
    with _ЗАМОК:
        _ПАМЯТЬ[ключ] = блюдо
        _ПАМЯТЬ.move_to_end(ключ)
        while len(_ПАМЯТЬ) > МАКС_У_ПАМЯТІ:
            _ПАМЯТЬ.popitem(last=False)


def очистити_памʼять():
    with _ЗАМОК:
        _ПАМЯТЬ.clear()
