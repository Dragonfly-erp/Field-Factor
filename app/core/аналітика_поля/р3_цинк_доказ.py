# -*- coding: utf-8 -*-
"""Адресний доказ чинної дії Р3 Zn: первинна проба → книга → дія.

Книга вже розрахована штатним солвером. Цей адаптер лише перевіряє її
походження й не обчислює нову норму або історичний вплив Zn на врожай.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any

from app.core.аналітика_поля import р31_зони


ACTION_TEXT = "Вносити цинк за книгою"
FACTOR_ID = "живлення.Zn_первинні_проби_книга"


def _sha(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _norm(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        return None
    return float(value) if value >= 0 else None


def підготувати(поле: str, сезон: int, дія: Mapping[str, Any],
               факти: Sequence[Mapping[str, Any]], книга: Mapping[str, Any]) -> dict[str, Any] | None:
    """Дати повний адресний граф лише для Zn-дії з підтвердженою книгою.

    Вимога різних зон звужує цей маршрут до вже простежених виходів Р31.
    Якщо хоча б одну культуру з додатною потребою не простежено, дія
    лишається в загальному fallback з явною неповнотою графа.
    """
    if дія.get("правило") != "Р3" or дія.get("що") != ACTION_TEXT:
        return None
    if not isinstance(книга, Mapping) or not isinstance(факти, Sequence):
        return None
    позитивні = {}
    for культура, блок in книга.items():
        if not isinstance(блок, Mapping) or not isinstance(блок.get("елементи"), Mapping):
            continue
        norm = _norm(блок["елементи"].get("Zn", 0))
        if norm is None:
            return None
        if norm > 0:
            позитивні[str(культура)] = norm
    if not позитивні:
        return None

    coverage = р31_зони.перевірити(поле, сезон, факти, книга, [])
    виходи = {}
    for row in coverage["зональні_виходи_книги"]:
        if row.get("елемент") != "Zn":
            continue
        crop = row.get("культура")
        if crop in виходи:
            return None
        виходи[crop] = row
    if any(crop not in виходи for crop in позитивні):
        return None

    projection = [{"культура": crop, "норма_кг_га": позитивні[crop],
                   "зональний_вихід_sha256": виходи[crop]["book_output_sha256"]}
                  for crop in sorted(позитивні)]
    refs = sorted({sample["finding"] for crop in позитивні
                   for sample in виходи[crop]["проби"].values()})
    if not refs:
        return None
    return {"факти": refs, "книга_sha256": _sha(projection),
            "виходи": projection, "культур": len(позитивні),
            "норма_кг_га": [min(позитивні.values()), max(позитивні.values())]}


def фактор(доказ: Mapping[str, Any], дія_id: str, дія_revision: str,
           виробник_sha256: str) -> dict[str, Any]:
    """Якісний фактор можливості управління, без причинного або грошового ефекту."""
    value = {"культур_з_потребою": доказ["культур"],
             "діапазон_норми_книги_кг_га": доказ["норма_кг_га"],
             "книга_sha256": доказ["книга_sha256"]}
    source = {"первинні_факти": доказ["факти"], "зональні_виходи": доказ["виходи"],
              "пов'язана_дія": f"{дія_id}@{дія_revision}"}
    return {"factor_id": FACTOR_ID, "назва": "Zn: первинні проби та сигнал книги",
            "стан": "простежено_проби_до_книги_й_дії",
            "значення_поля": value, "напрям_впливу": "невідомо",
            "механізм": "Книга вказує потребу Zn за пробами; історичне обмеження врожаю не доведене.",
            "керованість": "контекст для солвера живлення; конкретну норму ядро не призначає",
            "напрями_рішень": ["живлення"], "пов'язані_дії": [дія_id],
            "тип_звязку": "первинні проби → зональні виходи книги → точна чинна дія Р3",
            "джерела": [source], "revision": _sha({"value": value, "source": source,
                                            "виробник": виробник_sha256}),
            "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
            "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
