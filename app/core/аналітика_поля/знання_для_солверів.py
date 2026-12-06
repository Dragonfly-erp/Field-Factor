# -*- coding: utf-8 -*-
"""Канонічний пакет знань поля для споживачів (R13, пункт 11).

Це передача перевірених станів і відкритих питань, а не запуск солвера чи
прогноз ефекту заходу. Кожен рядок зберігає походження чинника та стан
релевантності для всіх дев'яти погоджених напрямів Р-01.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from copy import deepcopy
import hashlib
import json
from typing import Any


СХЕМА = "fieldfactor.core-knowledge-handoff/v1"
СТАНИ_ДО_РОЗГЛЯДУ = {"релевантно", "релевантно_без_визначеної_дії", "контекст_для_оцінювання",
                      "контекст_без_оцінки", "потрібні_дані", "потрібна_перевірка"}


def _revision(запис: Mapping[str, Any]) -> str:
    # Ревізія всього переданого знання, включно з клітинками, діями й оцінками.
    # Джерельні revision зберігаються окремо, щоб відбиток не підміняв finding/v1.
    payload = json.dumps(запис, ensure_ascii=False, sort_keys=True, default=str).encode("utf8")
    return hashlib.sha256(payload).hexdigest()


def зібрати(матриця: Mapping[str, Any], оцінки: Sequence[Mapping[str, Any]] = (),
           предметні_звязки: Sequence[Mapping[str, Any]] = ()) -> dict[str, Any]:
    """Перетворити чинну матрицю R13 в незмінювані посилання для солверів."""
    if not isinstance(матриця, Mapping) or матриця.get("схема") != "fieldfactor.factor-decision-relevance/v1":
        raise ValueError("очікується чинна матриця релевантності v1")
    if not isinstance(оцінки, Sequence) or isinstance(оцінки, (str, bytes)) or not all(isinstance(x, Mapping) for x in оцінки):
        raise TypeError("історичні оцінки мають бути послідовністю записів")
    if not isinstance(предметні_звязки, Sequence) or isinstance(предметні_звязки, (str, bytes)) or not all(isinstance(x, Mapping) for x in предметні_звязки):
        raise TypeError("предметні зв'язки мають бути послідовністю записів")
    напрями = tuple(матриця.get("напрями") or ())
    cells = матриця.get("матриця") or []
    factors = матриця.get("фактори") or []
    if len(cells) != len(factors) * len(напрями):
        raise ValueError("матриця не має клітинки для кожної пари чинник × напрям")
    by_pair = {}
    for cell in cells:
        key = (cell.get("factor_id"), cell.get("напрям_рішення"))
        if key in by_pair or key[1] not in напрями:
            raise ValueError("повтор або невідомий напрям у матриці")
        by_pair[key] = cell
    записи = []
    for factor in factors:
        fid = factor.get("factor_id")
        if not fid or any((fid, напрям) not in by_pair for напрям in напрями):
            raise ValueError("чинник не має ID або повного набору напрямів")
        decisions = []
        for direction in напрями:
            cell = by_pair[(fid, direction)]
            decisions.append({
                "напрям": direction, "стан": cell.get("статус"),
                "для_розгляду_солвером": (cell.get("статус") in СТАНИ_ДО_РОЗГЛЯДУ or
                                         (cell.get("пріоритет") or {}).get("стан") == "зберегти_і_спостерігати"),
                "роль": cell.get("роль"), "умова_або_причина": cell.get("чому"),
                "доказ_зв'язку": deepcopy(cell.get("доказ_зв'язку") or []),
                "дії_id": deepcopy(cell.get("дії_id") or []),
                "клас_інструмента": cell.get("клас_інструмента"),
                **{k: deepcopy(cell[k]) for k in ("чутливість", "доказовість", "масштаб", "пріоритет") if k in cell},
                "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None,
            })
        record = {
            "factor_id": fid,
            "назва": factor.get("назва"), "стан": factor.get("стан"),
            "характер_чинника": factor.get("напрям_впливу"),
            "механізм": factor.get("механізм"),
            "чому_механізм_невідомий": factor.get("чому_механізм_невідомий"),
            "керованість": factor.get("керованість"),
            "підстава_стану": factor.get("підстава_стану"),
            "значення_поля": deepcopy(factor.get("значення_поля")),
            "походження": deepcopy(factor.get("походження") or []),
            "історичні_оцінки": [
                {"запис": deepcopy(x), "тлумачення": "історичний вплив; не прогноз ефекту заходу"}
                for x in оцінки if (x.get("чинник") or x.get("factor_id")) == fid
                and x.get("питання") in ("обмеження", "перевага")],
            "напрями": decisions,
        }
        for слід in record["походження"]:
            if слід.get("method_id") == "A1.8" and слід.get("значення_поля") is not None:
                record["історичні_оцінки"].append({
                    "запис": {**deepcopy(слід["значення_поля"]), "method_id": "A1.8",
                              "finding_id": слід["finding_id"], "revision": слід["revision"]},
                    "тлумачення": "умовний історичний контраст групи; власна база, окремий облік"})
        if "грошовий_звязок" in factor:
            record["грошовий_звязок"] = deepcopy(factor["грошовий_звязок"])
        record["джерельні_revision"] = sorted({str(p["revision"]) for p in record["походження"]
                                                if isinstance(p, Mapping) and p.get("revision")})
        record["revision"] = _revision(record)
        record["тип_revision"] = "відбиток_всього_переданого_знання"
        записи.append(record)
    return {
        "схема": СХЕМА, "записи": записи,
        "сигнали_дій": deepcopy(матриця.get("сигнали_дій") or []),
        "можливості": deepcopy(матриця.get("можливості") or []),
        "міжнапрямний_пріоритет": deepcopy(матриця.get("міжнапрямний_пріоритет") or {}),
        "відкриті_питання": deepcopy(матриця.get("відкриті_питання") or []),
        "предметні_звязки": deepcopy(предметні_звязки),
        "покриття": {"чинників": len(записи), "напрямів": len(напрями),
                    "клітинок": len(cells),
                    "до_розгляду": sum(d["для_розгляду_солвером"] for r in записи for d in r["напрями"]),
                    "не_оцінено": sum(d["стан"] == "не_оцінено" for r in записи for d in r["напрями"])},
        "межа": "Знання для солверів; статус релевантності не є технологічним призначенням, а історичний вплив не є прогнозом ефекту заходу. Операційне підключення кожного солвера перевіряється окремо.",
    }
