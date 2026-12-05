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
                 *, господарство: str, поле: str, сезон: int, ряд: list[dict[str, Any]],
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
                or area.get("сезон") != сезон
                or claim.get("код") != "дія.Р6" or claim.get("людською") != текст
                or presentation.get("підстава") != підстава or presentation.get("інсайт") != інсайт
                or not any(r.get("правило_id") == "Р6" for r in
                           (finding.get("залежності") or {}).get("правила") or [])):
            continue
        matches.append({"finding_id": action["finding_id"], "revision": action["revision"]})
    return matches[0] if len(matches) == 1 else None


def _грошовий_звязок(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
                    *, господарство: str, поле: str, сезон: int,
                    останній: Mapping[str, Any], поріг: int,
                    дія: Mapping[str, str] | None) -> dict[str, Any]:
    """Зв'язок двох наявних виходів Р6; це витрати за умовою, не урожай.

    Грошовий рядок має власний первинний слід у ``гроші_первинні.py``.
    Тут звіряємо той самий сезон/N/межу, точний канонічний ref та арифметику.
    Різні ціни N не зливаємо в одну суму.
    """
    if дія is None or останній["рік"] != сезон:
        return {"стан": "не_повязано", "чому": "дія Р6 або N поточного сезону не підтверджені"}
    action_ref = f"{дія['finding_id']}@{дія['revision']}"
    actions = [a for a in запис.get("дії") or []
               if isinstance(a, Mapping) and f"{a.get('finding_id')}@{a.get('revision')}" == action_ref]
    if len(actions) != 1:
        return {"стан": "не_повязано", "чому": "точна дія Р6 у результаті неоднозначна"}
    action_money = _число(actions[0].get("грн"))
    if action_money is None:
        return {"стан": "частково", "чому": "ціни N для гривень дії Р6 немає"}
    expected_name = (f"азот понад межу Власника ({останній['N_кг_га']:.0f} кг/га д. р. "
                     f"при межі {поріг})")
    by_ref = {_ref(x): x for x in висновки if isinstance(x, Mapping) and _ref(x)}
    action_finding = by_ref.get(action_ref) or {}
    canonical_money = _число(((action_finding.get("твердження") or {}).get("значення") or {}).get("грн"))
    presented_money = _число((((action_finding.get("подання") or {}).get("запис") or {}).get("грн")))
    if action_money != canonical_money or action_money != presented_money:
        return {"стан": "не_повязано", "чому": "гривні дії Р6 не збігаються з каноном і поданням"}
    matches = []
    for row in запис.get("гроші") or []:
        if (not isinstance(row, Mapping) or row.get("питання") != "витрати"
                or row.get("що") != expected_name):
            continue
        ref = f"{row.get('finding_id')}@{row.get('revision')}"
        finding = by_ref.get(ref)
        if (not finding or (finding.get("твердження") or {}).get("код") != "гроші.витрати"
                or (finding.get("твердження") or {}).get("людською") != expected_name):
            continue
        area = finding.get("область") or {}
        value = (finding.get("твердження") or {}).get("значення") or {}
        economics = (finding.get("економіка") or {}).get("оцінки") or []
        sources = finding.get("джерела") or []
        if (area.get("господарство_id") != господарство or area.get("поле_id") != поле
                or area.get("сезон") != сезон or value.get("грн") != row.get("грн")
                or len(economics) != 1 or economics[0].get("тип") != "потенціал_економії"
                or economics[0].get("статус") != "окремо: гроші витрат, не урожаю"):
            continue
        arithmetic = economics[0].get("арифметика_з_первинних") or {}
        dose = [s for s in sources if s.get("роль") == "норма азоту сезону"]
        limit = [s for s in sources if s.get("роль") == "межа"]
        sizes = [s for s in sources if s.get("роль") == "площа поля"]
        prices = [s for s in sources if str(s.get("роль") or "").startswith("ціна азоту")]
        if (arithmetic.get("відтворено") is not True or len(dose) != 1
                or len(limit) != 1 or len(sizes) != 1 or len(prices) != 1
                or any(not (s.get("підполе_sha256") or s.get("дескриптор_sha256"))
                       for s in dose + limit + sizes + prices)
                or dose[0].get("рядок_або_json_path") != f"роки/{сезон}/N"
                or not str(dose[0].get("source_id") or "").replace("\\", "/").endswith(
                    f"/{поле}/історія/живлення.json#роки/{сезон}/N")
                or _число(dose[0].get("значення")) != останній["N_кг_га"]
                or _число(limit[0].get("значення")) != поріг):
            continue
        hectares = _число(sizes[0].get("значення"))
        total = _число(value.get("грн"))
        price = _число(prices[0].get("ціна_N_грн_кг", prices[0].get("значення")))
        primary_total = _число(arithmetic.get("грн_з_первинних"))
        if (not hectares or total is None or price is None or primary_total is None
                or not math.isclose(total, primary_total, rel_tol=1e-9, abs_tol=0.01)
                or not math.isclose(total, (останній["N_кг_га"] - поріг) * hectares * price,
                                    rel_tol=1e-9, abs_tol=0.01)):
            continue
        same_price = math.isclose(action_money, (останній["N_кг_га"] - поріг) * price,
                                  rel_tol=1e-9, abs_tol=0.01)
        matches.append({"стан": "частково_числовий_збіг" if same_price else "частково_різні_грошові_бази",
                        "оцінка_id_revision": ref, "дія_id_revision": action_ref,
                        "N_кг_га": останній["N_кг_га"], "межа_кг_га": поріг,
                        "площа_га": hectares, "ціна_оцінки_грн_кг": price,
                        "грн_га_дії": action_money, "грн_га_оцінки": total / hectares,
                        "ціна_дії_грн_кг_виведена": action_money / (останній["N_кг_га"] - поріг),
                        "грн_на_поле_оцінки": total,
                        "ціна_джерело": prices[0].get("source_id"),
                        "чому_частково": (
                            "суми чисельно збігаються, але ціна дії виведена з гривень; "
                            "джерело параметра ціни в canonical Р6 не адресоване"
                            if same_price else
                            "суми за гектар не збігаються; ціна дії виведена з суми, її джерело тут не адресоване"),
                        "межа_висновку": "умовні витрати при повторенні практики; не історична втрата врожаю, не гарантована економія"})
    if len(matches) != 1:
        return {"стан": "не_повязано", "чому": "точну грошову оцінку Р6 з первинною арифметикою не встановлено"}
    link = matches[0]
    link["revision"] = _sha({k: v for k, v in link.items() if k != "revision"})
    return link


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
    link = _звірити_дію(запис, висновки, господарство=господарство, поле=поле, сезон=сезон,
                       ряд=ряд, поріг=threshold)
    money_link = _грошовий_звязок(
        запис, висновки, господарство=господарство, поле=поле,
        сезон=сезон, останній=latest, поріг=threshold, дія=link)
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
            "грошовий_звязок": money_link,
            "тип_звязку": (
                "частковий: первинні роки, N і межа збігаються; грошовий рядок чисельно збігається з дією, "
                "але джерело ціни дії в canonical Р6 не адресоване"
                if link and money_link["стан"] == "частково_числовий_збіг" else
                "частковий: первинні роки, N і межа збігаються; грошова оцінка стосується тієї ж практики, "
                "але суми або бази різні й джерело ціни дії не адресоване"
                if link and money_link["стан"] == "частково_різні_грошові_бази" else
                "частковий: первинні роки, N, межа і канонічна дія Р6 збігаються; "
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
