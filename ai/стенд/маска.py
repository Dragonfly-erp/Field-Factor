# -*- coding: utf-8 -*-
"""Маскування для постачальника моделі (роль AI, принцип 12; паспорт форми, розд. 9).

Господарство → «Господарство»; поле розбору → «Поле-А»; інші поля господарства → «П-001…» (стабільно в межах
розбору: порядок кодів); масиви й села з картотеки, назви товариств і господарств, люди з приватного реєстру
(`робота/_ai_стенд/люди.json`) → «Місце-…», «Товариство», «Особа-…». Координати центроїдів у вихід не йдуть.
Перед відправкою — сторож: якщо в тексті запиту лишилось справжнє ім'я, розбір зупиняється (`ВитікІмені`).
Зворотне розмаскування — лише локально (звіт людині в приватній теці).
"""
from __future__ import annotations

import json
import re

from ai.інструменти import джерела as Д
from ai.інструменти.ядро import тека_стенду

КЛЮЧІ_ГЕО = ("центроїд_lat", "центроїд_lon", "lat", "lon", "координати", "геометрія", "geometry", "межа_wkt")


class ВитікІмені(Exception):
    """У тексті для постачальника лишилось справжнє ім'я — зупинка до відправки."""


def _стебло(код: str) -> str | None:
    """«Тяглів2» → «Тяглів»; «Домашів5 + Хлівчани1» → None (складені розбираються окремо). Лише літерні ≥4."""
    с = re.sub(r"[\d_.\s]+$", "", код).strip()
    return с if len(с) >= 4 and re.fullmatch(r"[A-Za-zА-Яа-яІіЇїЄєҐґ' -]+", с) else None


class Маска:
    def __init__(self, господарство: str, поле: str, люди: list | None = None):
        self.господарство, self.поле = господарство, поле
        пари: dict[str, str] = {}
        коди = list(Д.поля(господарство))
        пари[поле] = "Поле-А"
        н = 0
        for к in коди:
            if к != поле:
                н += 1
                пари[к] = "П-%03d" % н
        місця = set()
        for к in коди:
            for шматок in re.split(r"\s*\+\s*", к):
                с = _стебло(шматок)
                if с:
                    місця.add(с)
        товариства = set()
        о = Д.опис(господарство)
        if о.get("тип") == "картотека":
            for к in коди:
                пж = Д.поле_json(господарство, к)
                for ключ in ("масив",):
                    if пж.get(ключ):
                        місця.add(str(пж[ключ]).strip())
                if пж.get("товариство"):
                    товариства.add(str(пж["товариство"]).strip())
        for г in Д.реєстр():
            if not г.startswith("_"):
                товариства.update({г, г.replace("_", " "), г.replace("_", "-")})
                о_г = Д.реєстр()[г]
                if isinstance(о_г, dict) and о_г.get("тека") and "/" not in о_г["тека"]:
                    товариства.add(о_г["тека"])
        товариства |= {т.replace("-", "") for т in list(товариства)} | {т.replace("-", "").lower().capitalize() for т in list(товариства)}
        for і, м in enumerate(sorted(місця - set(пари)), 1):
            пари.setdefault(м, "Місце-%02d" % і)
        for т in sorted(товариства, key=len, reverse=True):
            пари.setdefault(т, "Господарство")
        люди = list(люди if люди is not None else _люди())
        for і, л in enumerate(люди, 1):
            пари.setdefault(л, "Особа-%02d" % і)
        абревіатури = set()
        for т in list(товариства):
            слова = [с for с in re.split(r"[\s_-]+", т) if с]
            if len(слова) >= 2:
                абревіатури.add("".join(с[0].upper() for с in слова))
        for а in абревіатури:
            пари.setdefault(а, "Господарство")
        self.пари = {к: в for к, в in пари.items() if к and len(к) >= 2}
        self._шаблони = []
        for к, в in sorted(self.пари.items(), key=lambda кв: len(кв[0]), reverse=True):
            self._шаблони.append((re.compile(_шаблон(к, к in коди)), в))
        self._назад = [(re.compile(r"(?<![\w-])%s(?!\d)" % re.escape(в)), к)
                       for к, в in sorted(self.пари.items(), key=lambda кв: len(кв[1]), reverse=True)
                       if в.startswith(("Поле-", "П-"))]

    # -- текст
    def сховати(self, текст: str) -> str:
        for ш, в in self._шаблони:
            текст = ш.sub(в, текст)
        return текст

    def відкрити(self, текст: str) -> str:
        """Лише поля (для виклику інструментів і звіту людині). Місця й господарства назад не повертаємо."""
        for ш, к in self._назад:
            текст = ш.sub(к.replace("\\", "\\\\"), текст)
        return текст

    def перевірити(self, текст: str) -> None:
        for ш, _ in self._шаблони:
            if ш.search(текст):
                raise ВитікІмені("у запиті лишилось справжнє ім'я (%d симв.)" % len(ш.pattern))

    # -- структури
    def сховати_обʼєкт(self, x):
        """JSON-об'єкт → замаскований об'єкт (без геокоординат)."""
        return json.loads(self.сховати(json.dumps(_без_гео(x), ensure_ascii=False, default=str)))

    def відкрити_обʼєкт(self, x):
        return json.loads(self.відкрити(json.dumps(x, ensure_ascii=False)))


def _шаблон(к: str, це_код: bool) -> str:
    """Код поля — цілим словом (ZH_01_102 не чіпає ZH_01_1021); числовий код («105») — лише в лапках або перед «_Z»;
    коротке ім'я (абревіатура) — цілим словом; місця й назви — як початок слова (відмінки)."""
    е = re.escape(к)
    if це_код and re.fullmatch(r"[\d.]+", к):
        return r"(?<=[\"'«])%s(?=[\"'»]|_Z)" % е
    if це_код:
        return r"(?<![\w.])%s(?!\d|\.\d)" % е
    if len(к) < 4:
        return r"(?<!\w)%s(?!\w)" % е
    return r"(?<!\w)%s" % е


def _без_гео(x):
    if isinstance(x, dict):
        return {к: _без_гео(в) for к, в in x.items() if к not in КЛЮЧІ_ГЕО}
    if isinstance(x, list):
        return [_без_гео(в) for в in x]
    return x


def _люди() -> list:
    ф = тека_стенду() / "люди.json"
    if ф.exists():
        return list(json.loads(ф.read_text("utf-8")).get("люди") or [])
    return []
