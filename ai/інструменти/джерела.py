# -*- coding: utf-8 -*-
"""Звідки інструменти беруть дані: лише читання програми (`app/core`) і наявних скриптів аналітики.

Два види господарств (реєстр — приватний файл `<приватний корінь>/_ai_стенд/господарства.json`, не в Git):
* «картотека» — господарство в картотеці програми (`<корінь>/<тека>/поле.json`, історія поля через `app.core.history`);
  для аналітики (Фактор поля, медіани, погода за фазами, супутник) — скрипт фактів 01.12, якщо реєстр його називає;
* «excel_swat» — господарство, дані якого є лише в Excel SWAT Власника (значення аркуша, паспорт зон, бюджет):
  ґрунт і рекомендації по зонах, без історії врожаю.
Без реєстру кожне господарство картотеки (`*/господарство.json`) — «картотека» без скрипта фактів.
Назви господарств і коди полів у коді не пишуться — вони приходять з реєстру й даних.
"""
from __future__ import annotations

import functools
import importlib.util
import json
import pathlib
import sys
import threading

from ai.інструменти.ядро import КОРІНЬ, Відмова, приватний_корінь, тека_стенду

if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

_ЗАМОК = threading.RLock()
ДОВІДНИКИ_СКРИПТ = "_задачі/2026-12-06_AI_в_програмі/скрипти/довідники.py"


def _j(шлях):
    return json.loads(pathlib.Path(шлях).read_text("utf-8-sig"))


@functools.lru_cache(maxsize=1)
def реєстр() -> dict:
    файл = тека_стенду() / "господарства.json"
    if файл.exists():
        return _j(файл).get("господарства") or {}
    рез = {}
    for п in sorted(приватний_корінь().glob("*/господарство.json")):
        рез[п.parent.name] = {"тип": "картотека", "тека": п.parent.name}
    return рез


def опис(господарство: str) -> dict:
    о = реєстр().get(господарство)
    if not о:
        raise Відмова("господарства «%s» немає в реєстрі стенду — немає прав" % господарство, "права")
    return о


def шлях(відносний: str) -> pathlib.Path:
    return приватний_корінь() / відносний


# ---------------------------------------------------------------- картотека
@functools.lru_cache(maxsize=None)
def картотека():
    from app.core.catalog import Картотека
    return Картотека(str(приватний_корінь()))


@functools.lru_cache(maxsize=None)
def поля(господарство: str) -> tuple:
    о = опис(господарство)
    if о["тип"] == "картотека":
        return tuple(sorted(п["ключ"] for п in картотека().поля(о["тека"])))
    if о["тип"] == "excel_swat":
        return tuple(sorted({р["№ поля"] for р in excel(господарство)["рядки"]}))
    raise Відмова("невідомий тип господарства: %s" % о["тип"], "дані")


def перевірити_поле(господарство: str, поле: str) -> None:
    """Права: поле має належати господарству сесії. Інакше — відмова, без підказки, чиє воно."""
    if поле not in поля(господарство):
        raise Відмова("поле «%s» не належить господарству сесії — немає прав" % поле, "права")


def тека_поля(господарство: str, поле: str) -> pathlib.Path:
    о = опис(господарство)
    return pathlib.Path(картотека().тека_поля(о["тека"], поле))


def поле_json(господарство: str, поле: str) -> dict:
    ф = тека_поля(господарство, поле) / "поле.json"
    return _j(ф) if ф.exists() else {}


def блок_історії(господарство: str, поле: str, ключ: str) -> dict:
    from app.core import history
    return (history.блок(str(тека_поля(господарство, поле)), ключ) or {}).get("роки") or {}


def _модуль(імя: str, файл: pathlib.Path):
    with _ЗАМОК:
        if імя in sys.modules:
            return sys.modules[імя]
        спец = importlib.util.spec_from_file_location(імя, str(файл))
        м = importlib.util.module_from_spec(спец)
        sys.modules[імя] = м
        try:
            спец.loader.exec_module(м)
        except Exception:
            sys.modules.pop(імя, None)
            raise
        return м


def факти(господарство: str):
    """Модуль скрипта фактів 01.12 (рахує на імпорті все господарство; ~6 с, раз на процес) або None."""
    відн = опис(господарство).get("факти")
    if not відн or not шлях(відн).exists():
        return None
    return _модуль("_ai_факти_" + str(abs(hash(відн))), шлях(відн))


def довідники():
    """Довідники системи (база знань лише на читання) — скрипт конверта 06.12."""
    відн = реєстр().get("_довідники_скрипт") if isinstance(реєстр().get("_довідники_скрипт"), str) else ДОВІДНИКИ_СКРИПТ
    with _ЗАМОК:
        м = _модуль("_ai_довідники", шлях(відн))
        if not hasattr(м, "_ai_екземпляр"):
            м._ai_екземпляр = м.Довідники()
        return м._ai_екземпляр


# ---------------------------------------------------------------- Excel SWAT
@functools.lru_cache(maxsize=None)
def excel(господарство: str) -> dict:
    о = опис(господарство)
    if о["тип"] != "excel_swat":
        raise Відмова("у господарства немає даних Excel SWAT", "дані")
    т = шлях(о["тека"])
    рядки = [{k.split("|", 1)[1]: v for k, v in r.items() if "|" in k} for r in _j(т / "excel_значення.json")]
    зони = {(z["field"], int(z["zone"])): z for z in (_j(т / "зони.json") if (т / "зони.json").exists() else [])}
    бюджет = _j(т / "крок3.json") if (т / "крок3.json").exists() else {}
    return {"рядки": рядки, "зони": зони, "бюджет": бюджет, "дата_аналізу": о.get("дата_аналізу"),
            "джерело": "Excel SWAT Власника (значення аркуша), паспорт зон, бюджет кроку 3"}


def рядки_поля_excel(господарство: str, поле: str) -> list:
    return sorted((р for р in excel(господарство)["рядки"] if р.get("№ поля") == поле), key=lambda р: int(р["Sample"]))


def число(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None
