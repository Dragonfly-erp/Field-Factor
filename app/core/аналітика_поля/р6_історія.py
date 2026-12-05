# -*- coding: utf-8 -*-
"""Спостережний азот у пшениці для Р6; не оцінка втрати чи майбутньої дози.

Модуль читає два первинні журнали того самого поля, звіряє всі роки, які
рушій вкладає в підставу Р6, і тільки тоді пов'язує фактор з канонічною дією.
Ціна і грошова частина дії не є частиною цього предметного доказу.
"""
from __future__ import annotations

import ast
import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from datetime import date
from pathlib import Path
from typing import Any


КУЛЬТУРА = "Пшениця озима"


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def _ref(record: Mapping[str, Any]) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if identifier and revision else None


def _рік(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        year = int(value)
    except (ValueError, TypeError):
        return None
    return year if str(value) == str(year) and 1900 <= year <= 2200 else None


def _число(value: Any) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) and value >= 0 else None


def _блок(path: Path, expected: str) -> tuple[dict[str, Any], str] | None:
    if not path.is_file():
        return None
    raw = path.read_bytes()
    try:
        document = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError):
        return None
    if (not isinstance(document, Mapping) or document.get("блок") not in (None, expected)
            or not isinstance(document.get("роки"), dict)):
        return None
    return document["роки"], hashlib.sha256(raw).hexdigest()


def _межа_рушія(path: Path) -> tuple[int, str] | None:
    """Читати буквальну чинну межу без імпорту рушія та його побічних дій."""
    if not path.is_file():
        return None
    raw = path.read_bytes()
    try:
        tree = ast.parse(raw.decode("utf-8-sig"))
    except (UnicodeError, SyntaxError):
        return None
    assignments = [node.value.value for node in tree.body
                   if isinstance(node, ast.Assign)
                   and any(isinstance(target, ast.Name) and target.id == "МЕЖА_N_ПШЕНИЦЯ"
                           for target in node.targets)
                   and isinstance(node.value, ast.Constant)]
    if (len(assignments) != 1 or isinstance(assignments[0], bool)
            or not isinstance(assignments[0], int) or assignments[0] <= 0):
        return None
    return assignments[0], hashlib.sha256(raw).hexdigest()


def _відомо_на_дату(record: Mapping[str, Any], cutoff: date | None) -> bool:
    if cutoff is None:
        return True
    recorded = record.get("записано")
    if not isinstance(recorded, str):
        return False
    try:
        return date.fromisoformat(recorded) <= cutoff
    except ValueError:
        return False


def _звірити_дію(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
                 *, господарство: str, поле: str, ряд: list[dict[str, Any]],
                 поріг: int) -> dict[str, str] | None:
    останній = ряд[-1]
    if останній["N_кг_га"] <= поріг:
        return None
    підстава = ("практика поля на пшениці: " +
                ", ".join(f"{x['рік']} — {x['N_кг_га']:.0f} кг N" for x in ряд) +
                f"; межа Власника {поріг}; якщо практика {останній['рік']} повториться — "
                f"{останній['N_кг_га'] - поріг:.0f} кг понад межу")
    текст = f"Азот на пшениці — не вище межі {поріг} кг"
    інсайт = "Азот на пшениці вище межі Власника"
    by_ref = {_ref(x): x for x in висновки if isinstance(x, Mapping) and _ref(x)}
    matches = []
    for action in запис.get("дії") or []:
        if (not isinstance(action, Mapping) or action.get("правило") != "Р6"
                or action.get("що") != текст or action.get("підстава") != підстава):
            continue
        ref = f"{action.get('finding_id')}@{action.get('revision')}"
        finding = by_ref.get(ref)
        if not finding:
            continue
        area, claim = finding.get("область") or {}, finding.get("твердження") or {}
        presentation = (finding.get("подання") or {}).get("запис") or {}
        if (area.get("господарство_id") != господарство or area.get("поле_id") != поле
                or claim.get("код") != "дія.Р6" or claim.get("людською") != текст
                or presentation.get("підстава") != підстава or presentation.get("інсайт") != інсайт
                or not any(r.get("правило_id") == "Р6" for r in
                           (finding.get("залежності") or {}).get("правила") or [])):
            continue
        matches.append({"finding_id": action["finding_id"], "revision": action["revision"]})
    return matches[0] if len(matches) == 1 else None


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
           знімок: Path, *, господарство: str, поле: str, сезон: int,
           виробник_sha256: str, рушій_path: Path,
           дата_знань: str | None = None) -> dict[str, Any] | None:
    """Повернути фактор фактичної практики N на пшениці з частковим зв'язком Р6.

    `знімок` — прийнятий корінь входу прогону, не каталог результату. При явній
    даті знань недатований або пізніший первинний рік не входить у фактор.
    Приватні адреси й значення з виходу залишаються тільки в локальному прогоні.
    """
    if (not isinstance(запис, Mapping) or not isinstance(сезон, int)
            or isinstance(сезон, bool) or not виробник_sha256):
        return None
    rule = _межа_рушія(Path(рушій_path))
    if not rule:
        return None
    threshold, рушій_sha256 = rule
    try:
        cutoff = date.fromisoformat(дата_знань) if дата_знань else None
    except ValueError:
        return None
    base = Path(знімок) / господарство / поле / "історія"
    general, nutrition = _блок(base / "загальне.json", "загальне"), _блок(base / "живлення.json", "живлення")
    if not general or not nutrition:
        return None
    crops, doses = general[0], nutrition[0]
    accepted = {}
    for y, record in crops.items():
        year = _рік(y)
        if year is None or not isinstance(record, Mapping):
            return None
        if year <= сезон:
            if not _відомо_на_дату(record, cutoff):
                return None
            accepted[str(year)] = record
    history = (запис.get("історичний_ряд") or {}).get("сезони")
    if not isinstance(history, list) or len(history) != len(accepted):
        return None
    if any(not isinstance(item, Mapping) for item in history):
        return None
    history_years = [str(item.get("рік")) for item in history]
    if (len(set(history_years)) != len(history_years) or set(history_years) != set(accepted)
            or any(item.get("культура") != accepted[str(item["рік"])].get("культура")
                   for item in history)):
        return None
    ряд = []
    for year, crop in sorted(accepted.items(), key=lambda item: int(item[0])):
        if crop.get("культура") != КУЛЬТУРА:
            continue
        dose = doses.get(year)
        if not isinstance(dose, Mapping):
            continue
        n = _число(dose.get("N"))
        if n is None:
            continue
        if not _відомо_на_дату(dose, cutoff):
            return None
        if any(not isinstance(x.get("статус"), str) or not x["статус"].strip() or
               not isinstance(x.get("джерело"), str) or not x["джерело"].strip()
               for x in (crop, dose)):
            return None
        ряд.append({"рік": int(year), "N_кг_га": n,
                    "загальне": {"статус": crop["статус"], "джерело": crop["джерело"],
                                   "підзначення_sha256": _sha({"рік": year, "культура": КУЛЬТУРА,
                                                              "статус": crop["статус"], "джерело": crop["джерело"]})},
                    "живлення": {"статус": dose["статус"], "джерело": dose["джерело"],
                                   "підзначення_sha256": _sha({"рік": year, "N": n,
                                                              "статус": dose["статус"], "джерело": dose["джерело"]})}})
    if not ряд:
        return None
    latest = ряд[-1]
    link = _звірити_дію(запис, висновки, господарство=господарство, поле=поле,
                       ряд=ряд, поріг=threshold)
    value = {"культура": КУЛЬТУРА, "остання_пшениця_з_N": latest["рік"],
             "N_кг_га": latest["N_кг_га"], "межа_Власника_кг_га": threshold,
             "понад_межу_кг_га": max(0, latest["N_кг_га"] - threshold),
             "сезонів_з_N": len(ряд)}
    # Повний SHA файла залишається в provenance, не в revision: сторонній рік
    # або інший елемент живлення не змінює ідентичність цієї практики N.
    revision = _sha({"значення": value,
                     "первинні": [(x["рік"], x["загальне"]["підзначення_sha256"],
                                   x["живлення"]["підзначення_sha256"]) for x in ряд],
                     "виробник": виробник_sha256})
    return {"factor_id": "живлення.N_історична_практика_пшениці",
            "назва": "Фактичний азот на озимій пшениці",
            "стан": "спостережний_історичний_розрахунок",
            "значення_поля": value,
            "напрям_впливу": "невідомо",
            "механізм": ("Перевищення межі Власника описує минулу практику N. "
                         "Без придатного методу це не доводить втрату врожаю чи користь зміни норми."),
            "керованість": "факт для солвера живлення; нову норму призначає солвер",
            "напрями_рішень": ["живлення"],
            "пов'язані_дії": [link["finding_id"]] if link else [],
            "тип_звязку": ("частковий: первинні роки, N, межа і канонічна дія Р6 збігаються; "
                            "грошову частину дії та її повні залежності не розкладено"
                            if link else "дію Р6 не підтверджено предметно"),
            "джерела": [{"загальне": {"шлях": f"{господарство}/{поле}/історія/загальне.json",
                                         "файл_sha256": general[1]},
                         "живлення": {"шлях": f"{господарство}/{поле}/історія/живлення.json",
                                          "файл_sha256": nutrition[1]},
                         "роки": ряд,
                         "межа": {"значення": threshold, "одиниця": "кг N/га",
                                   "правило": "Р6", "код_рушія_sha256": рушій_sha256},
                         "пов'язана_дія": (f"{link['finding_id']}@{link['revision']}" if link else None)}],
            "revision": revision,
            "історичний_вплив_т_га": None, "історичний_вплив_грн": None,
            "майбутній_ефект_т_га": None, "майбутній_ефект_грн": None}
