# -*- coding: utf-8 -*-
"""Спостережне просторове покриття Р31; не модель ефекту урожаю.

Вхід ``просторове_покриття_Р31`` походить від ``р31_зони.перевірити``.
Адресний слід первинна проба → вихід книги можливий для K2O, Zn, B, Cu, S.
Пов'язана дія Р31 лишається частково підтвердженою: точність зональної
карти врожаю та історичний ефект не доведені.
"""
from __future__ import annotations

import hashlib
import json
import math
from collections.abc import Mapping, Sequence
from typing import Any


FACTOR_ID = "якість_даних.просторове_покриття_Р31"
ACTION_TEXT = "Перевірити походження й точність карти врожаю по зонах"
ACTION_BASIS = ("зони різні за книгою; чинне правило не перевіряє наявність і точність карти фактичного врожаю; "
                "підключений модельований розподіл, якщо він є, не є виміром урожаю по зонах")
ACTION_INSIGHT = "Зони поля різні — потрібна перевірка джерела зонального врожаю"
POTASSIUM_TARGET = "Вносити калій за книгою"
TARGET_ELEMENTS = {POTASSIUM_TARGET: "K2O", "Вносити цинк за книгою": "Zn",
                   "Вносити бор за книгою": "B", "Вносити мідь за книгою": "Cu",
                   "Вносити сірку за книгою": "S"}


def _sha(value: Any) -> str:
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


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


def _книга(покриття: Mapping[str, Any]) -> list[dict[str, Any]]:
    """Відсікти неповний або підмінений вихід просторового адаптера."""
    result = []
    for row in покриття.get("зональні_виходи_книги") or []:
        if not isinstance(row, Mapping) or row.get("елемент") not in TARGET_ELEMENTS.values():
            continue
        element = row["елемент"]
        zones, values, samples = row.get("зони"), row.get("значення"), row.get("проби")
        if (not isinstance(zones, list) or len(zones) < 2 or len(set(map(str, zones))) != len(zones)
                or not isinstance(values, list) or len(values) != len(zones)
                or not isinstance(samples, Mapping) or set(map(str, zones)) != set(samples)):
            continue
        if any(isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0
               for v in values) or len(set(values)) < 2:
            continue
        if row.get("book_output_sha256") != _sha({"культура": row.get("культура"), "елемент": element,
                                                 "зони": zones, "значення": values}):
            continue
        probes = {}
        for zone in zones:
            evidence = samples.get(str(zone))
            if (not isinstance(evidence, Mapping) or not isinstance(evidence.get("finding"), str)
                    or "@" not in evidence["finding"] or not evidence.get("sample_id")
                    or not evidence.get("source_id")
                    or (element != "K2O" and
                        (not evidence.get("підполе_sha256") or not evidence.get("метод")
                         or evidence.get("одиниця") != "мг/кг"))):
                break
            probes[str(zone)] = {"finding": evidence["finding"], "sample_id": evidence["sample_id"],
                                 "source_id": evidence["source_id"],
                                 **({"підполе_sha256": evidence["підполе_sha256"],
                                     "метод": evidence["метод"], "одиниця": evidence["одиниця"]}
                                    if element != "K2O" else {})}
        if len(probes) != len(zones):
            continue
        result.append({"культура": row.get("культура"), "елемент": element, "зони": list(zones),
                       "значення": list(values), "проби": probes,
                       "book_output_sha256": row["book_output_sha256"]})
    return result


def _зональна_ціль(повна_дія: Mapping[str, Any], дії: Sequence[Mapping[str, Any]]) -> bool:
    """Цілі є в канонічному поданні, а не в проєкції `результат.поля.дії`."""
    targets = повна_дія.get("цілі") or []
    if not isinstance(targets, list) or not targets:
        return False
    zonal = {d.get("що") for d in дії if isinstance(d, Mapping)
             and d.get("правило") == "Р3" and d.get("що") in TARGET_ELEMENTS
             and (str(d.get("режим") or "").startswith("зонально")
                  or "різна по зонах" in str(d.get("режим") or ""))}
    return bool(zonal.intersection(targets))


def _потрібні_елементи(повна_дія: Mapping[str, Any], дії: Sequence[Mapping[str, Any]]) -> set[str]:
    targets = set(повна_дія.get("цілі") or [])
    return {TARGET_ELEMENTS[d.get("що")] for d in дії if isinstance(d, Mapping)
            and d.get("правило") == "Р3" and d.get("що") in targets
            and d.get("що") in TARGET_ELEMENTS
            and (str(d.get("режим") or "").startswith("зонально")
                 or "різна по зонах" in str(d.get("режим") or ""))}


def _непідтримані_цілі(повна_дія: Mapping[str, Any], дії: Sequence[Mapping[str, Any]]) -> set[str]:
    targets = set(повна_дія.get("цілі") or [])
    return {str(d.get("що")) for d in дії if isinstance(d, Mapping)
            and d.get("правило") == "Р3" and d.get("що") in targets
            and d.get("що") not in TARGET_ELEMENTS
            and (str(d.get("режим") or "").startswith("зонально")
                 or "різна по зонах" in str(d.get("режим") or ""))}


def _причина_цілі(повна_дія: Mapping[str, Any], дії: Sequence[Mapping[str, Any]]) -> str:
    """Пояснити чинну non-K ціль окремо від помилки канонічного висновку."""
    targets = повна_дія.get("цілі") or []
    if not isinstance(targets, list):
        return "цілі канонічної дії Р31 не мають чинної структури"
    zonal = {d.get("що") for d in дії if isinstance(d, Mapping)
             and d.get("правило") == "Р3"
             and (str(d.get("режим") or "").startswith("зонально")
                  or "різна по зонах" in str(d.get("режим") or ""))}
    matched = zonal.intersection(targets)
    if matched:
        codes = {"Вносити цинк за книгою": "Zn", "Вносити бор за книгою": "B",
                 "Вносити мідь за книгою": "Cu", "Вносити магній за книгою": "Mg",
                 "Вносити сірку за книгою": "S", "Вносити марганець за книгою": "Mn",
                 "Вносити залізо за книгою": "Fe"}
        known = [code for code in ("Zn", "B", "Cu", "Mg", "S", "Mn", "Fe")
                 if any(codes.get(name) == code for name in matched)]
        label = "/".join(known) if known and len(known) == len(matched) else "інших елементів"
        return f"зональна ціль Р31 не K; адресний первинний граф {label} не підключено"
    return "немає тотожної зональної цілі серед чинних дій поля"


def _дія(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
         господарство: str, поле: str, сезон: int) -> tuple[dict[str, str] | None, str]:
    actions = [d for d in запис.get("дії") or [] if isinstance(d, Mapping) and d.get("правило") == "Р31"]
    if len(actions) != 1:
        return None, "для поля-сезону потрібна рівно одна чинна дія Р31"
    action = actions[0]
    if (action.get("що") != ACTION_TEXT or action.get("підстава") != ACTION_BASIS
            or action.get("площина") != "Управління знаннями"
            or not action.get("finding_id") or not action.get("revision")):
        return None, "дія Р31 не збігається з чинним правилом або не має id@revision"
    expected = f"{action['finding_id']}@{action['revision']}"
    matches = []
    for finding in висновки:
        if not isinstance(finding, Mapping) or _ref(finding) != expected:
            continue
        area, claim = finding.get("область") or {}, finding.get("твердження") or {}
        presented = (finding.get("подання") or {}).get("запис") or {}
        rules = (finding.get("залежності") or {}).get("правила") or []
        if (area.get("господарство_id") == господарство and area.get("поле_id") == поле
                and _рік(area.get("сезон")) == сезон and claim.get("код") == "дія.Р31"
                and claim.get("людською") == ACTION_TEXT and presented.get("правило") == "Р31"
                and presented.get("площина") == "Управління знаннями"
                and presented.get("що") == ACTION_TEXT
                and presented.get("підстава") == ACTION_BASIS
                and presented.get("інсайт") == ACTION_INSIGHT
                and any(isinstance(r, Mapping) and r.get("правило_id") == "Р31" for r in rules)):
            matches.append(finding)
    if len(matches) != 1:
        return None, "канонічний висновок Р31 цього поля-сезону і точної ревізії не підтверджено"
    presented = (matches[0].get("подання") or {}).get("запис") or {}
    unsupported = _непідтримані_цілі(presented, запис.get("дії") or [])
    if unsupported:
        return None, "для зональної цілі Р31 немає адресного методу: " + ", ".join(sorted(unsupported))
    if not _зональна_ціль(presented, запис.get("дії") or []):
        return None, _причина_цілі(presented, запис.get("дії") or [])
    return {"finding_id": action["finding_id"], "revision": action["revision"],
            "елементи": sorted(_потрібні_елементи(presented, запис.get("дії") or []))}, ""


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]], *,
           господарство: str, поле: str, сезон: int, виробник_sha256: str) -> dict[str, Any]:
    """Повернути один якісний фактор, навіть коли предметного зв'язку Р31 немає."""
    coverage = запис.get("просторове_покриття_Р31") or {}
    if not isinstance(coverage, Mapping):
        coverage = {}
    own_coverage = (coverage.get("schema") == "fieldfactor.r31.spatial_evidence/v1"
                    and coverage.get("поле") == поле and _рік(coverage.get("сезон")) == сезон)
    book = _книга(coverage) if own_coverage else []
    map_state = (coverage.get("модельована_карта") or {}).get("стан") if own_coverage else None
    if map_state not in ("є", "не_доведена", "недопустима_без_дати_запису"):
        map_state = "не_доведена"
    map_years = (coverage.get("модельована_карта") or {}).get("роки") if own_coverage else None
    if not isinstance(map_years, Mapping):
        map_years = {}
    # Рядкові SHA карти описують лише наявний модельний вхід, не його точність.
    map_sources = [{"рік": year, "зона": row.get("зона"), "рядок": row.get("рядок"),
                    "row_sha256": row.get("row_sha256")}
                   for year, rows in sorted(map_years.items()) if isinstance(rows, list)
                   for row in rows if isinstance(row, Mapping)]
    link, reason = _дія(запис, висновки, господарство, поле, сезон)
    if not own_coverage:
        reason = "просторове покриття іншого поля-сезону або не має чинної схеми"
    elif link is not None:
        missing = sorted(set(link["елементи"]) - {r["елемент"] for r in book})
        if missing:
            reason = "немає адресних виходів книги та первинних проб для зональних цілей " + "/".join(missing)
    elif not book and not reason.startswith("зональна ціль Р31 не K"):
        reason = "немає адресного виходу книги з різними зонами та первинними пробами"
    linked = own_coverage and bool(book) and link is not None and not reason
    if not linked:
        link = None
    state = ("частково_простежено_K2O_книгу" if {r["елемент"] for r in book} == {"K2O"} else
             "частково_простежено_зональні_виходи_книги" if book else "зональну_книгу_не_простежено")
    value = {"K2O_книга": "частково_простежено_K2O_книгу" if any(r["елемент"] == "K2O" for r in book)
             else "зональне_K2O_не_простежено", "модельована_карта": map_state,
             "елементи_книги": sorted({r["елемент"] for r in book}),
             "точність_модельованої_карти": "не_доведена",
             "наявність_комбайнової_карти": "не_встановлена"}
    semantic = {"поле": поле, "сезон": сезон, "значення": value,
                "зональні_виходи": book, "карта": map_sources,
                "дія": {"finding_id": link["finding_id"], "елементи": link["елементи"]} if linked else None,
                "причина_без_дії": None if linked else reason,
                "виробник": виробник_sha256}
    return {"factor_id": FACTOR_ID, "назва": "Просторове покриття доказів Р31",
            "стан": state, "значення_поля": value, "напрям_впливу": "невідомо",
            "механізм": ("Первинні проби простежено до різних зональних виходів книги; "
                         "це доказ покриття даних, а не причинний ефект або точність карти врожаю."
                         if book else "Просторові підстави не простежено до первинних проб і книги."),
            "керованість": "перевірити походження та точність фактичного зонального врожаю",
            # Р31 є наскрізною дією управління знаннями. Точне управління
            # потребує окремої перевірки карти; цей фактор не відкриває його.
            "напрями_рішень": [],
            "пов'язані_дії": [link["finding_id"]] if linked else [],
            "тип_звязку": ("частковий: проби зональних цілей → книга й точна чинна дія Р31; повний граф дії, карта врожаю та ефект не доведені"
                            if linked else "дію Р31 предметно не пов'язано"),
            "причина_без_дії": None if linked else reason,
            "бракує": reason if not linked and (reason.startswith("зональна ціль Р31 не K") or
                                               reason.startswith("немає адресних виходів") or
                                               reason.startswith("для зональної цілі")) else None,
            "джерела": [{"K2O_виходи_книги": [r for r in book if r["елемент"] == "K2O"],
                         "зональні_виходи_книги": book, "модельована_карта": {"стан": map_state,
                         "рядки": map_sources, "точність": "не_доведена"},
                         "пов'язана_дія": f"{link['finding_id']}@{link['revision']}" if linked else None,
                         "межа": "наявність комбайнової карти й історичний вплив не встановлено"}],
            "revision": _sha(semantic), "історичний_вплив_т_га": None,
            "історичний_вплив_грн": None, "майбутній_ефект_т_га": None,
            "майбутній_ефект_грн": None}
