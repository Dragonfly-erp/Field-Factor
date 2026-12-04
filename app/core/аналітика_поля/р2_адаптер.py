# -*- coding: utf-8 -*-
"""Ізольований міст від прийнятих записів до кандидатних підстав Р2.

Викликач подає повний набір, який прочитало чинне правило, і його фактичні
входи. Модуль не читає господарство, не змінює дію та не рахує норму заходу.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from app.core.аналітика_поля.первинні_р2 import створити_первинні_р2
from app.core.аналітика_поля.підстави_р2 import розкласти_р2


def _source(name: str, sha: str, pointer: str, unit: str | None = None,
            method: str | None = None, original: Mapping[str, Any] | None = None) -> dict[str, Any]:
    if not name or not sha or not pointer:
        raise ValueError("джерело потребує файла, sha256 та точного JSON path")
    result = {"source_id": name, "файл_sha256": sha, "рядок_або_json_path": pointer,
              "одиниця_у_джерелі": unit, "метод_у_протоколі": method}
    if original:
        result["первинний_протокол"] = dict(original)
    return result


def адаптувати_р2(
    господарство: str, поле: str, *,
    ґрунт_роки: Mapping[str, Mapping[str, Any]],
    загальне_роки: Mapping[str, Mapping[str, Any]],
    живлення_роки: Mapping[str, Mapping[str, Any]],
    критичні_чинні: Mapping[str, int | float],
    винос_чинний: Mapping[str, int | float],
    джерела_sha256: Mapping[str, str],
    виробник_sha256: str, нормалізація_sha256: str,
    дія: Mapping[str, Any], фактичне_правило: Mapping[str, Any],
) -> dict[str, Any]:
    """Побудувати первинні факти та звірити OR з фактичними входами правила.

    ``фактичне_правило``: ``P_Bray_гірша_зона``, ``культури_книги``
    (повний список), ``баланс_P_знак``, ``дія_створена``, ``зон``.
    Числа методів передаються з чинного коду, а не дублюються тут.
    ``джерела_sha256`` має ключі ґрунт, загальне, живлення, рушій,
    живлення_плану. Всі JSON шляхи вказують на прийнятий знімок.
    """
    required = ("ґрунт", "загальне", "живлення", "рушій", "живлення_плану")
    if any(not джерела_sha256.get(k) for k in required):
        raise ValueError("бракує sha256 одного з прийнятих файлів або чинних методів")
    gaps: list[str] = []
    probes: list[dict[str, Any]] = []
    seen_zones: set[str] = set()
    for year, zones in sorted(ґрунт_роки.items()):
        for key, record in sorted(zones.items()):
            if not isinstance(record, Mapping) or not record.get("zone_id"):
                continue  # службові метадані року не є пробами
            zone, sample = str(record["zone_id"]), record.get("sample_id")
            if zone in seen_zones:
                gaps.append(f"зона {zone}: кілька проб/років; відбір чинного агрегату потребує окремого id")
            seen_zones.add(zone)
            root = f"$.роки.{year}.{key}"
            lab = record.get("_джерело") or {}
            measure = (lab.get("показники") or {}).get("P_Bray") or {}
            original = {k: lab[k] for k in ("файл", "рядок_файла", "лабораторія", "глибина_см") if lab.get(k) is not None}
            probes.append({"zone_id": zone, "sample_id": sample,
                           "P_Bray": record.get("P_Bray"), "P_Bray_норм": record.get("P_Bray_норм"),
                           "P_method": record.get("P_method"),
                           "джерело_Bray": _source("прийнятий_ґрунт", джерела_sha256["ґрунт"],
                                                  root + ".P_Bray", measure.get("одиниця"),
                                                  measure.get("метод"), original),
                           "джерело_норм": _source("прийнятий_ґрунт", джерела_sha256["ґрунт"],
                                                  root + ".P_Bray_норм", "мг/кг")})
    if not probes:
        gaps.append("немає прийнятих зон ґрунту")
    seasons: list[dict[str, Any]] = []
    for year, record in sorted(загальне_роки.items()):
        if not isinstance(record, Mapping) or record.get("культура") in (None, "Чорний пар"):
            continue
        nutrition = живлення_роки.get(year) or {}
        general_path, nutrition_path = f"$.роки.{year}", f"$.роки.{year}"
        seasons.append({"сезон": year, "культура": record.get("культура"),
                        "урожай_т_га": record.get("урожай_т_га"),
                        "P2O5_внесено_кг_га": nutrition.get("P"),
                        "джерело_культури": _source("прийнята_історія", джерела_sha256["загальне"], general_path + ".культура"),
                        "джерело_урожаю": _source("прийнята_історія", джерела_sha256["загальне"], general_path + ".урожай_т_га", "т/га"),
                        "джерело_P": _source("прийняте_живлення", джерела_sha256["живлення"], nutrition_path + ".P", "кг P₂O₅/га")})
    critical = [{"культура": crop, "мг_кг": value,
                 "джерело": _source("рушій.КРИТ_P", джерела_sha256["рушій"], f"КРИТ_P[{crop!r}]", "мг/кг")}
                for crop, value in sorted(критичні_чинні.items())]
    removal = [{"культура": crop, "кг_P2O5_т": value,
                "джерело": {**_source("рушій.ВИНОС_ОСН", джерела_sha256["рушій"],
                                      f"ВИНОС_ОСН[{crop!r}]", "кг P₂O₅/т"),
                            "первинний_метод": {"файл": "app/core/живлення_плану.py",
                                                 "sha256": джерела_sha256["живлення_плану"],
                                                 "структура": "ВИНОС / P2O5"}}}
               for crop, value in sorted(винос_чинний.items())]
    package = створити_первинні_р2(господарство, поле, проби=probes, сезони=seasons,
                                   критичні=critical, норми_виносу=removal,
                                   виробник_sha256=виробник_sha256, нормалізація_sha256=нормалізація_sha256)
    trace = розкласти_р2(дія, package["факти"], bray=package["bray"], balance=package["balance"])
    branches = trace["гілки"]
    expected_crops = list(фактичне_правило.get("культури_книги") or [])
    if not expected_crops or set(expected_crops) != set(критичні_чинні):
        gaps.append("не підтверджено точний перелік культур і критичних рівнів чинної книги")
    if len(probes) != фактичне_правило.get("зон") or len(seen_zones) != len(probes):
        gaps.append("набір зон не тотожний входу чинного правила")
    if branches[0]["стан"] == "перевірено" and branches[0]["гірша_зона_мг_кг"] != фактичне_правило.get("P_Bray_гірша_зона"):
        gaps.append("Bray гіршої зони не збігається з фактичним входом правила")
    if branches[1]["стан"] == "перевірено":
        sign = "від'ємний" if branches[1]["спрацювала"] else "невід'ємний"
        if sign != фактичне_правило.get("баланс_P_знак"):
            gaps.append("знак балансу не збігається з фактичним входом правила")
    elif фактичне_правило.get("баланс_P_знак") == "від'ємний":
        gaps.append("фактична від'ємна гілка балансу потребує версійованих меж невідомого внесення")
    if bool(фактичне_правило.get("дія_створена")) != bool(any(b["спрацювала"] for b in branches)):
        gaps.append("OR-гілки не відтворюють фактичне створення дії")
    gaps.extend(package["прогалини"])
    if gaps:
        trace["стан"] = "відкрито"
        trace["чого_бракує"] = "; ".join(gaps)
    return {"пакет": package, "розклад": trace, "прогалини": gaps,
            "готове_до_приєднання": not gaps and trace["стан"] in ("простежено", "потрібне_приєднання_до_дії"),
            "норма": None, "майбутній_ефект": None}
