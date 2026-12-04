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
from app.core.аналітика_поля import висновки as В


def _source(name: str, sha: str, pointer: str, unit: str | None = None,
            method: str | None = None, original: Mapping[str, Any] | None = None,
            record: Any = None) -> dict[str, Any]:
    if not name or not sha or not pointer:
        raise ValueError("джерело потребує файла, sha256 та точного JSON path")
    result = {"source_id": name, "файл_sha256": sha, "рядок_або_json_path": pointer,
              "одиниця_у_джерелі": unit, "метод_у_протоколі": method,
              "підзначення_sha256": В.sha256(record)}
    if original:
        result["первинний_протокол"] = dict(original)
    return result


def _origin(record: Mapping[str, Any]) -> dict[str, Any]:
    """Метадані якості саме історичного запису, без сторонніх полів технології."""
    return {k: record[k] for k in ("джерело", "статус", "записано", "ревізія", "_походження", "_рядок_врожаю")
            if k in record}


def _pointer(value: Any) -> str:
    return str(value).replace("~", "~0").replace("/", "~1")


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
    практика_господарства: Mapping[str, Mapping[str, Any]] | None = None,
    книга_p_tbl: Mapping[str, Any] | None = None,
    ключі_книги: Mapping[str, str] | None = None,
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
            root = f"/роки/{_pointer(year)}/{_pointer(key)}"
            lab = record.get("_джерело") or {}
            measure = (lab.get("показники") or {}).get("P_Bray") or {}
            original = {k: lab[k] for k in ("файл", "рядок_файла", "лабораторія", "глибина_см") if lab.get(k) is not None}
            bray_record = {"рік": year, "ключ": key, "zone_id": zone, "sample_id": sample,
                           "P_Bray": record.get("P_Bray"), "P_method": record.get("P_method"),
                           "метод_протоколу": measure.get("метод"), "одиниця_протоколу": measure.get("одиниця")}
            probes.append({"zone_id": zone, "sample_id": sample,
                           "P_Bray": record.get("P_Bray"), "P_Bray_норм": record.get("P_Bray_норм"),
                           "P_method": record.get("P_method"),
                           "джерело_Bray": _source("прийнятий_ґрунт", джерела_sha256["ґрунт"],
                                                  root + "/P_Bray", measure.get("одиниця"),
                                                  measure.get("метод"), original, bray_record),
                           "джерело_норм": _source("прийнятий_ґрунт", джерела_sha256["ґрунт"],
                                                  root + "/P_Bray_норм", "мг/кг",
                                                  record={"P_Bray": record.get("P_Bray"),
                                                          "P_Bray_норм": record.get("P_Bray_норм")})})
    if not probes:
        gaps.append("немає прийнятих зон ґрунту")
    seasons: list[dict[str, Any]] = []
    for year, record in sorted(загальне_роки.items()):
        if not isinstance(record, Mapping) or record.get("культура") in (None, "Чорний пар"):
            continue
        nutrition = живлення_роки.get(year) or {}
        general_path, nutrition_path = f"/роки/{_pointer(year)}", f"/роки/{_pointer(year)}"
        seasons.append({"сезон": year, "культура": record.get("культура"),
                        "урожай_т_га": record.get("урожай_т_га"),
                        "P2O5_внесено_кг_га": nutrition.get("P"),
                        "джерело_культури": _source("прийнята_історія", джерела_sha256["загальне"], general_path + "/культура",
                                                   record={"рік": year, "культура": record.get("культура"),
                                                           "походження": _origin(record)}),
                        "джерело_урожаю": _source("прийнята_історія", джерела_sha256["загальне"], general_path + "/урожай_т_га", "т/га",
                                                 record={"рік": year, "урожай_т_га": record.get("урожай_т_га"),
                                                         "походження": _origin(record)}),
                        "джерело_P": _source("прийняте_живлення", джерела_sha256["живлення"], nutrition_path + "/P", "кг P₂O₅/га",
                                           record={"рік": year, "P": nutrition.get("P"),
                                                   "походження": _origin(nutrition)})})
    book_rows = (книга_p_tbl or {}).get("рядки") or []
    book_address = str((книга_p_tbl or {}).get("адреса") or "")
    if not джерела_sha256.get("книга_p_tbl") or not book_rows or "AA3:AE21" not in book_address or not ключі_книги:
        gaps.append("критичні Bray: немає версійованого p_tbl і відповідності культур чинній книзі")
    critical = []
    for crop, value in sorted(критичні_чинні.items()):
        code = (ключі_книги or {}).get(crop)
        matches = [(i, row) for i, row in enumerate(book_rows) if isinstance(row, list) and row and row[0] == code]
        if len(matches) != 1 or len(matches[0][1]) < 3 or matches[0][1][2] != value:
            gaps.append(f"критичний Bray {crop}: чинний КРИТ_P не збігається з рядком p_tbl")
            continue
        i, _ = matches[0]
        book_source = _source("книга:p_tbl", джерела_sha256["книга_p_tbl"],
                              f"$.таблиці.p_tbl.рядки[{i}][2]", "мг/кг",
                              original={"комірка": f"Довідник_азот_мікро!AC{i + 3}"},
                              record={"код": code, "критичний_Bray": value})
        critical.append({"культура": crop, "мг_кг": value,
                         "джерело": {**_source("рушій.КРИТ_P", джерела_sha256["рушій"],
                                               f"КРИТ_P[{crop!r}]", "мг/кг",
                                               record={"культура": crop, "значення": value}),
                                     "первинний_метод": book_source}})
    removal = [{"культура": crop, "кг_P2O5_т": value,
                "джерело": {**_source("рушій.ВИНОС_ОСН", джерела_sha256["рушій"],
                                      f"ВИНОС_ОСН[{crop!r}]", "кг P₂O₅/т",
                                      record={"культура": crop, "значення": value}),
                            "первинний_метод": {"файл": "app/core/живлення_плану.py",
                                                 "sha256": джерела_sha256["живлення_плану"],
                                                 "структура": "ВИНОС / P2O5",
                                                 "підзначення_sha256": В.sha256({"культура": crop, "значення": value})}}}
               for crop, value in sorted(винос_чинний.items())]
    upper_rows = []
    unknown_years = [(s["сезон"], s["культура"]) for s in seasons if s["P2O5_внесено_кг_га"] is None]
    expected_fields = фактичне_правило.get("поля_господарства")
    if unknown_years and (not isinstance(expected_fields, list) or not практика_господарства or
                          set(expected_fields) != set(практика_господарства) or
                          len(expected_fields) != len(set(expected_fields))):
        gaps.append("макс P: немає повного переліку полів чинного вибору господарства")
    elif unknown_years:
        for year, crop in unknown_years:
            observations = []
            sources = []
            cohort = []
            for farm_field, history in sorted(практика_господарства.items()):
                field_sha = history.get("поле_sha256")
                gen_sha = history.get("загальне_sha256")
                nut_sha = history.get("живлення_sha256")
                gen = history.get("загальне_роки") or {}
                nut = history.get("живлення_роки") or {}
                if not field_sha or (gen and not gen_sha) or (nut and not nut_sha):
                    gaps.append("макс P: неповне походження файлів повного вибору господарства")
                    break
                p = (nut.get(year) or {}).get("P")
                observed_crop = (gen.get(year) or {}).get("культура")
                p_sha = В.sha256({"сезон": year, "P": p, "походження": _origin(nut.get(year) or {})})
                cohort.append({"поле_id": farm_field, "сезон": year, "культура": observed_crop,
                               "P2O5_кг_га": p, "файл_живлення_є": bool(nut_sha),
                               "файл_загального_є": bool(gen_sha), "P_підзначення_sha256": p_sha})
                sources.append(_source("поле_господарства", field_sha,
                                       f"{farm_field}/поле.json",
                                       record={"поле_id": farm_field, "присутнє": True}))
                if gen_sha:
                    sources.append(_source("історія_господарства", gen_sha,
                                           f"{farm_field}/історія/загальне.json#/роки/{_pointer(year)}/культура",
                                           record={"сезон": year, "культура": observed_crop,
                                                   "походження": _origin(gen.get(year) or {})}))
                if nut_sha:
                    sources.append(_source("живлення_господарства", nut_sha,
                                           f"{farm_field}/історія/живлення.json#/роки/{_pointer(year)}/P", "кг P₂O₅/га",
                                           record={"сезон": year, "P": p,
                                                   "походження": _origin(nut.get(year) or {})}))
                if isinstance(p, (int, float)) and not isinstance(p, bool):
                    observations.append((p, (gen.get(year) or {}).get("культура")))
            else:
                same_crop = [p for p, c in observations if c == crop]
                pool = same_crop or [p for p, _ in observations]
                if not pool:
                    gaps.append(f"сезон {year}: немає записаної практики P для верхньої межі")
                    continue
                maximum = max(pool)
                criterion = "той_самий_рік_і_культура" if same_crop else "той_самий_рік"
                winners = [{"поле_id": row["поле_id"], "P2O5_кг_га": maximum,
                            "P_підзначення_sha256": row["P_підзначення_sha256"]}
                           for row in cohort if row["P2O5_кг_га"] == maximum and
                           (criterion == "той_самий_рік" or row["культура"] == crop)]
                selector = {"сезон": year, "культура": crop, "критерій": criterion,
                            "поля_sha256": В.sha256(sorted(практика_господарства)), "максимум": maximum,
                            "рядки_максимуму": winners}
                actual_max = (фактичне_правило.get("макс_P_невідомі_роки") or {}).get(year)
                if actual_max != maximum:
                    gaps.append(f"сезон {year}: верхня межа не збігається з МАКС_P чинного рушія")
                    continue
                upper_rows.append({"сезон": year, "культура": crop, "макс_P_кг_га": maximum,
                                   "джерела": sources, "когорта": cohort,
                                   "revision_selector": selector})
    package = створити_первинні_р2(господарство, поле, проби=probes, сезони=seasons,
                                   критичні=critical, норми_виносу=removal,
                                   верхні_межі=upper_rows,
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
