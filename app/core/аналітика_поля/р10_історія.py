# -*- coding: utf-8 -*-
"""Спостережний інтервал повернення культури для Р10.

Не оцінює причинну втрату врожаю, придатність майбутньої культури чи користь заходу.
Довідник Р10 має попередній статус; зв'язок із дією частковий, доки сама дія
не має предметних залежностей від фактів сезону й рядка довідника.
"""
from __future__ import annotations

import hashlib
import json
from collections import defaultdict
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any


def _sha(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True,
                                     separators=(",", ":"), default=str).encode("utf-8")).hexdigest()


def _ref(record: Mapping[str, Any]) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if identifier and revision else None


def _джерело(джерело: Mapping[str, Any] | None) -> bool:
    return bool(isinstance(джерело, Mapping) and джерело.get("шлях")
                and isinstance(джерело.get("файл_sha256"), str)
                and len(джерело["файл_sha256"]) == 64)


def _рік(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    try:
        result = int(value)
    except (TypeError, ValueError):
        return None
    return result if str(value) == str(result) and 1900 <= result <= 2200 else None


def прочитати_первинні_роки(path: Path) -> dict[str, Any]:
    """Пошкоджений первинний блок не зупиняє аналіз інших чинників."""
    try:
        документ = json.loads(Path(path).read_text("utf-8-sig"))
    except (OSError, UnicodeError, ValueError):
        return {}
    роки = документ.get("роки") if isinstance(документ, Mapping) else None
    return роки if isinstance(роки, dict) else {}


def _назва_для_довідника(crop: str) -> str:
    # Той самий єдиний alias, що в рушій.py:Р10.
    return "Кукурудза" if crop == "Кукурудза на зерно" else crop


def _первинне_походження(seasons: list[Mapping[str, Any]],
                         роки: Mapping[str, Any] | None,
                         джерело: Mapping[str, Any] | None) -> tuple[dict[int, str], str]:
    """Звірити прийняті первинні роки без залежності revision від усього файла."""
    if not isinstance(роки, Mapping) or not _джерело(джерело):
        return {}, "первинний файл або його точний SHA недоступний"
    if not str(джерело["шлях"]).replace("\\", "/").endswith("/історія/загальне.json"):
        return {}, "адреса первинного файла не є історія/загальне.json"
    expected = {_рік(season.get("рік")) for season in seasons}
    actual = {_рік(year) for year in роки}
    if None in expected or None in actual or expected != actual:
        return {}, "набір прийнятих первинних років не збігається з похідним рядом"
    digests = {}
    for season in seasons:
        year = _рік(season["рік"])
        raw = роки.get(str(year), роки.get(year))
        if not isinstance(raw, Mapping) or raw.get("культура") != season.get("культура"):
            return {}, "культура первинного року не збігається з похідним рядом"
        status, source = raw.get("статус"), raw.get("джерело")
        if not isinstance(status, str) or not status.strip() or not isinstance(source, str) or not source.strip():
            return {}, "у первинному році немає статусу або джерела"
        # Підзначення, яке справді визначає цей фактор. Повний SHA файла
        # зберігається в provenance, але не змінює revision при сторонній правці.
        digests[year] = _sha({"рік": year, "культура": raw["культура"],
                             "статус": status, "джерело": source})
    return digests, "підтверджено"


def _повязана_дія(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
                  *, господарство: str, поле: str, crop: str, роки: list[int],
                  найм: int, мін: int) -> dict[str, str] | None:
    текст = f"{crop} — не частіше ніж раз на {мін} " + ("роки" if мін < 5 else "років")
    інсайт = f"{crop} повертається частіше за таблицю ротації"
    початок_підстави = f"{crop.lower()} у {', '.join(map(str, роки))} (найменший інтервал {найм});"
    matches = []
    by_ref = {_ref(x): x for x in висновки if isinstance(x, Mapping) and _ref(x)}
    for action in запис.get("дії") or []:
        if not isinstance(action, Mapping) or action.get("правило") != "Р10" or action.get("що") != текст:
            continue
        ref = f"{action.get('finding_id')}@{action.get('revision')}"
        finding = by_ref.get(ref)
        if not finding:
            continue
        область = finding.get("область") or {}
        твердження = finding.get("твердження") or {}
        подання = (finding.get("подання") or {}).get("запис") or {}
        if (твердження.get("код") != "дія.Р10" or твердження.get("людською") != текст
                or область.get("господарство_id") != господарство
                or область.get("поле_id") != поле or подання.get("інсайт") != інсайт
                or not str(подання.get("підстава") or "").startswith(початок_підстави)
                or action.get("підстава") != подання.get("підстава")
                or not any(rule.get("правило_id") == "Р10" for rule in
                           (finding.get("залежності") or {}).get("правила") or [])):
            continue
        resolved = (finding.get("предметний_розклад") or {}).get("джерела_id_revision") or []
        refs = (finding.get("залежності") or {}).get("факти") or []
        canonical = (all(isinstance(ref, str) and ref in by_ref
                         and by_ref[ref].get("тип") == "факт"
                         and (by_ref[ref].get("область") or {}).get("господарство_id") == господарство
                         and (by_ref[ref].get("область") or {}).get("поле_id") == поле
                         for ref in refs))
        status = str((finding.get("залежності") or {}).get("розкладено_на_факти") or "")
        exact_refs = (bool(resolved) and len(resolved) == len(refs) == len(set(refs))
                      and sorted(resolved) == sorted(refs) and canonical)
        addressed = (exact_refs and (status.startswith("частково: первинні роки і рядок Р10")
                                      or status == "так"))
        facts_by_code = defaultdict(list)
        if exact_refs:
            for ref in refs:
                fact = by_ref[ref]
                facts_by_code[(fact.get("твердження") or {}).get("код")].append(fact)
        indexed = {int(s["рік"]): s["індекс"] for s in
                   (запис.get("історичний_ряд") or {}).get("сезони") or []
                   if s.get("культура") == crop and _рік(s.get("рік")) in роки
                   and s.get("індекс") is not None}
        year_facts = facts_by_code["історія.культура_року"]
        index_facts = facts_by_code["історія.індекс_когорти"]
        table_facts = facts_by_code["довідник.Р10.інтервал"]
        full = (addressed and status == "так"
                and len(year_facts) == len(роки)
                and {_рік((f.get("область") or {}).get("сезон")) for f in year_facts} == set(роки)
                and all((f.get("твердження") or {}).get("значення") == crop for f in year_facts)
                and len(table_facts) == 1
                and (table_facts[0].get("твердження") or {}).get("значення") == мін
                and len(index_facts) == len(indexed)
                and {_рік((f.get("область") or {}).get("сезон")) for f in index_facts} == set(indexed)
                and all((f.get("твердження") or {}).get("значення") ==
                        indexed[_рік((f.get("область") or {}).get("сезон"))]
                        for f in index_facts)
                and len(refs) == len(роки) + 1 + len(indexed))
        matches.append({"finding_id": action["finding_id"], "revision": action["revision"],
                        "адресні_роки_й_довідник": addressed,
                        "повний_розклад": full})
    return matches[0] if len(matches) == 1 else None


def зібрати(запис: Mapping[str, Any], висновки: Sequence[Mapping[str, Any]],
           факти_прогону: Mapping[str, Any] | None, джерело_фактів: Mapping[str, Any] | None,
           рядки_довідника: Sequence[Mapping[str, Any]], джерело_довідника: Mapping[str, Any] | None,
           *, господарство: str, поле: str, виробник_sha256: str,
           первинні_роки: Mapping[str, Any] | None = None,
           джерело_первинне: Mapping[str, Any] | None = None) -> list[dict[str, Any]]:
    """Повернути повторювані культури з фактичним мінімальним інтервалом.

    Вхідний ряд уже обмежений датою знань у факти.py; тут перевіряємо його
    тотожність прийнятому `історичний_ряд` та не використовуємо урожай/медіану.
    """
    if (not isinstance(факти_прогону, Mapping) or not _джерело(джерело_фактів)
            or not _джерело(джерело_довідника) or not виробник_sha256):
        return []
    seasons = факти_прогону.get("сезони")
    historical = запис.get("історичний_ряд") or {}
    if (not isinstance(seasons, list) or historical.get("сезони") != seasons
            or historical.get("джерело") != джерело_фактів["шлях"] + "#сезони"
            or historical.get("файл_sha256") != джерело_фактів["файл_sha256"]):
        return []
    первинні_sha, стан_первинного = _первинне_походження(
        seasons, первинні_роки, джерело_первинне)
    years_by_crop: dict[str, list[int]] = defaultdict(list)
    last_year = None
    for season in seasons:
        if not isinstance(season, Mapping):
            return []
        year = _рік(season.get("рік"))
        if year is None or (last_year is not None and year <= last_year):
            return []
        last_year = year
        crop = season.get("культура")
        if isinstance(crop, str) and crop and crop != "Чорний пар":
            years_by_crop[crop].append(year)
    reference = {}
    for row in рядки_довідника:
        try:
            name, minimum = row["crop"], int(row["minReturnYears"])
        except (KeyError, TypeError, ValueError):
            return []
        if not isinstance(name, str) or not 1 <= minimum <= 20 or name in reference:
            return []
        reference[name] = minimum
    result = []
    for crop, years in sorted(years_by_crop.items()):
        if len(years) < 2:
            continue
        intervals = [{"від": a, "до": b, "років": b - a} for a, b in zip(years, years[1:])]
        minimum_observed = min(item["років"] for item in intervals)
        minimum_reference = reference.get(_назва_для_довідника(crop))
        signal = minimum_reference is not None and minimum_observed < minimum_reference
        linked = (_повязана_дія(запис, висновки, господарство=господарство,
                                 поле=поле, crop=crop, роки=years,
                                 найм=minimum_observed, мін=minimum_reference)
                  if signal and стан_первинного == "підтверджено" else None)
        linked_refs = [f"{linked['finding_id']}@{linked['revision']}"] if linked else []
        value = {"культура": crop, "роки": years, "інтервали": intervals,
                 "найменший_інтервал_років": minimum_observed,
                 "попередній_орієнтир_років": minimum_reference,
                 "стан_щодо_орієнтира": ("бракує_рядка_довідника" if minimum_reference is None else
                                       "коротший" if signal else "не_коротший")}
        revision = _sha({"значення": value, "джерело_сезонів": джерело_фактів["шлях"],
                         "джерело_довідника": джерело_довідника["шлях"],
                         "первинні_підзначення": [первинні_sha.get(y) for y in years],
                         "стан_первинного": стан_первинного,
                         # Ранг/подання дії може змінити її revision без зміни
                         # спостережного інтервалу. Точний ref лишається в
                         # джерелах; семантика фактора залежить від сталої id.
                         "дія": [linked["finding_id"]] if linked else [],
                         "адресні_роки_й_довідник": linked["адресні_роки_й_довідник"] if linked else False,
                         "повний_розклад": linked["повний_розклад"] if linked else False,
                         "виробник": виробник_sha256})
        result.append({
            "factor_id": "ротація.інтервал_повернення." + _sha(crop)[:16],
            "назва": f"Історичний інтервал повернення: {crop}",
            "стан": "спостережний_історичний_розрахунок",
            "значення_поля": value,
            "напрям_впливу": "невідомо",
            "механізм": ("Інтервал між посівами тієї самої культури обчислено з прийнятої історії. "
                         "Поріг із попередньої таблиці Р10 не доводить шкоди або користі."),
            "керованість": "історичний контекст; вибір майбутньої ротації належить солверу",
            "напрями_рішень": ["ротація"],
            "пов'язані_дії": [linked["finding_id"]] if linked else [],
            "тип_звязку": (("повний: роки, попередній рядок довідника та індекси когорт адресно пов'язані з дією"
                             if linked["повний_розклад"] else
                             "частковий: первинні роки і рядок Р10 адресно пов'язані з дією; "
                             "індекси врожайності потребують когортних фактів Р5"
                             if linked["адресні_роки_й_довідник"] else
                             "частковий: збігаються історичний інтервал, поріг, правило і дія Р10; "
                             "залежності дії від фактів сезону та рядка довідника ще не розкладено")
                            if linked else "не підключено: " + стан_первинного
                            if стан_первинного != "підтверджено" else "немає підтвердженої дії Р10"),
            "джерела": [{"історія": {**джерело_фактів, "json_path": "сезони"},
                         "первинне": ({**джерело_первинне, "json_path": "роки",
                                        "підзначення_sha256": {str(y): первинні_sha[y] for y in years}}
                                       if стан_первинного == "підтверджено" else
                                       {"стан": "не_підтверджено", "причина": стан_первинного}),
                         "довідник": dict(джерело_довідника),
                         "рядок_довідника": _назва_для_довідника(crop) if minimum_reference else None,
                         "пов'язані_дії": linked_refs}],
            "revision": revision,
            "історичний_вплив_т_га": None,
            "історичний_вплив_грн": None,
            "майбутній_ефект_т_га": None,
            "майбутній_ефект_грн": None,
        })
    return result
