# -*- coding: utf-8 -*-
"""Чистий виробник кандидатних finding/v1 для двох OR-гілок Р2.

Не читає файли й не вмикає Р2. Викликач передає вже прийняті записи з їхнім
джерелом (`source_id`, `файл_sha256`, `рядок_або_json_path`) та sha коду
виробника. Коли відповідний рядок джерела не має точного походження, факт не
створюється. Olsen→Bray лишається окремою прогалиною, а не первинним Bray.
Коефіцієнти критичного рівня та виносу беруться лише з версійованого чинного
методу, без копіювання чисел у цей модуль. Норму заходу й ефект не рахує.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any

from app.core.аналітика_поля import висновки as В


def _number(x: Any, *, positive: bool = False) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and isfinite(x) and (x > 0 if positive else x >= 0)


def _source(source: Any, *, unit: str | None = None, method: str | None = None) -> dict[str, Any] | None:
    if not isinstance(source, Mapping) or not all(source.get(k) for k in ("source_id", "файл_sha256", "рядок_або_json_path")):
        return None
    if unit is not None and source.get("одиниця_у_джерелі") != unit:
        return None
    if method is not None and method.lower() not in str(source.get("метод_у_протоколі") or "").lower():
        return None
    return dict(source)


def _revision_source(source: Any) -> Any:
    """У revision входить адреса й точний запис, а SHA всього файла лишається provenance."""
    if isinstance(source, Mapping):
        if source.get("source_id") == "практика_господарства/повний_вибір":
            return {"source_id": source["source_id"],
                    "рядок_або_json_path": source.get("рядок_або_json_path"),
                    "revision_selector": source.get("revision_selector")}
        return {k: _revision_source(v) for k, v in source.items()
                if k not in ("файл_sha256", "sha256", "когорта")}
    if isinstance(source, list):
        return [_revision_source(v) for v in source]
    return source


def _fact(господарство: str, поле: str, code: str, subject: str, value: Any,
          unit: str | None, source: Mapping[str, Any], producer: Mapping[str, Any], *,
          season: str | None = None, zone: str | None = None, crop: str | None = None,
          method: str | None = None, origin: str = "виміряно",
          normalization: Mapping[str, Any] | None = None) -> dict[str, Any]:
    area = {"господарство_id": господарство, "поле_id": поле}
    if season is not None:
        area["сезон"] = season
    if zone is not None:
        area["zone_id"] = zone
    if crop is not None:
        area["культура"] = crop
    claim = {"код": code, "значення": value, "одиниця": unit, "походження": origin}
    if method is not None:
        claim["метод"] = method
    if normalization is not None:
        claim["нормалізація"] = dict(normalization)
    identifier = В.ід(господарство, поле, code, subject)
    revision_input = {"твердження": _revision_source(claim), "область": area,
                      "джерело": _revision_source(source)}
    return В._запис("факт", identifier, claim, area, {"сезон": season},
                   [dict(source)], {"статус": origin}, {"факти": []}, dict(producer), revision_input)


def створити_первинні_р2(
    господарство: str, поле: str, *,
    проби: Sequence[Mapping[str, Any]], сезони: Sequence[Mapping[str, Any]],
    критичні: Sequence[Mapping[str, Any]], норми_виносу: Sequence[Mapping[str, Any]],
    верхні_межі: Sequence[Mapping[str, Any]] = (),
    виробник_sha256: str, нормалізація_sha256: str,
) -> dict[str, Any]:
    """Повернути факти, маніфести та структуру входу для `підстави_р2`.

    `проби`: zone_id, sample_id, P_Bray, P_Bray_норм, P_method,
    джерело_Bray, джерело_норм (джерело прийнятого значення після округлення).
    `сезони`: сезон, культура, урожай_т_га, P2O5_внесено_кг_га,
    джерело_культури, джерело_урожаю, джерело_P.
    `критичні`: культура, мг_кг, джерело; `норми_виносу`: культура,
    кг_P2O5_т, джерело. Усі списки передаються з повного вибору даних;
    сам виробник не стверджує, що викликач не пропустив зону або сезон.
    """
    if not господарство or not поле or not виробник_sha256 or not нормалізація_sha256:
        raise ValueError("потрібні господарство, поле, sha виробника і коду нормалізації")
    producer = {"модуль": "аналітика_поля/первинні_р2.py", "код_sha256": виробник_sha256}
    facts: list[dict[str, Any]] = []
    gaps: list[str] = []
    zone_refs: list[str] = []
    critical_refs: list[str] = []
    balance_rows: list[dict[str, Any]] = []
    rate_refs: dict[str, str] = {}
    upper_refs: dict[str, str] = {}
    for row in критичні:
        crop, value, source = row.get("культура"), row.get("мг_кг"), _source(row.get("джерело"), unit="мг/кг")
        if not crop or not _number(value, positive=True) or not source:
            gaps.append(f"критичний Bray: немає точного рівня/джерела для {crop or '?'}")
            continue
        fact = _fact(господарство, поле, "метод.P_Bray_критичний", crop, value, "мг/кг", source, producer, crop=crop, origin="методичний_рівень")
        facts.append(fact); critical_refs.append(В.посилання(fact))
    for row in норми_виносу:
        crop, value, source = row.get("культура"), row.get("кг_P2O5_т"), _source(row.get("джерело"), unit="кг P₂O₅/т")
        if not crop or not _number(value) or not source:
            gaps.append(f"винос P₂O₅: немає норми/джерела для {crop or '?'}")
            continue
        fact = _fact(господарство, поле, "метод.P2O5_винос_осн", crop, value, "кг P₂O₅/т", source, producer, crop=crop, origin="методичний_коефіцієнт")
        facts.append(fact); rate_refs[crop] = В.посилання(fact)
    for row in проби:
        zone, sample = row.get("zone_id"), row.get("sample_id")
        actual, normalized, method = row.get("P_Bray"), row.get("P_Bray_норм"), str(row.get("P_method") or "")
        source = _source(row.get("джерело_Bray"), unit="мг/кг", method="Bray")
        normalized_source = _source(row.get("джерело_норм"), unit="мг/кг")
        if (zone and sample and _number(actual) and _number(normalized) and
                round(actual, 2) == normalized and source and normalized_source and
                method == "Bray"):
            fact = _fact(господарство, поле, "ґрунт.P_Bray", str(sample), actual, "мг/кг", source, producer,
                         zone=str(zone), method="Bray", origin="виміряно",
                         normalization={"правило": "round(P_Bray, 2)", "значення_для_Р2": normalized,
                                        "код_sha256": нормалізація_sha256,
                                        "джерело": normalized_source})
            facts.append(fact); zone_refs.append(В.посилання(fact))
        else:
            gaps.append(f"зона {zone or '?'}: використаний Р2 Bray не відтворено з первинного виміру й правила округлення; метод={method or 'невідомо'}")
        if normalized is not None and (not _number(actual) or "Olsen" in method or not source):
            gaps.append(f"зона {zone or '?'}: P_Bray_норм є перерахунком/проксі; бракує версійованого коефіцієнта Olsen→Bray")
    for row in верхні_межі:
        year, crop, value = str(row.get("сезон") or ""), row.get("культура"), row.get("макс_P_кг_га")
        sources = row.get("джерела") or []
        if (not year or not crop or not _number(value) or not sources or
                any(_source(s) is None for s in sources) or year in upper_refs):
            gaps.append(f"сезон {year or '?'}: немає повної версійованої верхньої межі внесення P")
            continue
        cohort = row.get("когорта") or []
        source = {"source_id": "практика_господарства/повний_вибір", "файл_sha256": виробник_sha256,
                  "рядок_або_json_path": f"верхні_межі[{year}]", "складові": [dict(s) for s in sources],
                  "когорта": cohort, "когорта_sha256": В.sha256(cohort),
                  "revision_selector": row.get("revision_selector")}
        fact = _fact(господарство, поле, "метод.P2O5_макс_практики", year, value,
                     "кг P₂O₅/га", source, producer, season=year, crop=crop,
                     origin="умовна_верхня_межа")
        facts.append(fact); upper_refs[year] = В.посилання(fact)
    for row in сезони:
        year, crop = str(row.get("сезон") or ""), row.get("культура")
        if not year or not crop or crop == "Чорний пар":
            continue
        refs: dict[str, Any] = {"сезон": year, "crop_ref": None, "yield_ref": None, "applied_ref": None,
                                "removal_ref": rate_refs.get(crop), "upper_ref": upper_refs.get(year)}
        for key, code, value, unit, source_key in (
            ("crop_ref", "історія.культура", crop, None, "джерело_культури"),
            ("yield_ref", "історія.урожай", row.get("урожай_т_га"), "т/га", "джерело_урожаю"),
            ("applied_ref", "історія.P2O5_внесено", row.get("P2O5_внесено_кг_га"), "кг P₂O₅/га", "джерело_P"),
        ):
            source = _source(row.get(source_key), unit=unit)
            good = bool(value) if key == "crop_ref" else _number(value, positive=key == "yield_ref")
            if not good or not source:
                if key == "applied_ref" and value is None and refs["upper_ref"]:
                    continue  # невідоме внесення збережено як невідоме; окремий факт описує лише верхню межу
                gaps.append(f"сезон {year}: немає первинного {code} з точним джерелом")
                continue
            fact = _fact(господарство, поле, code, year, value, unit, source, producer, season=year)
            facts.append(fact); refs[key] = В.посилання(fact)
        balance_rows.append(refs)
    # Маніфести версіонують саме передані повні списки. Їхній source_id —
    # дескриптор вибору, не підміна первинного лабораторного/історичного файла.
    manifest_source = {"source_id": "вибір_Р2/повний_перелік", "файл_sha256": виробник_sha256,
                       "рядок_або_json_path": "передані_зони_і_сезони"}
    zones_manifest = _fact(господарство, поле, "перелік.P_зони", "актуальні", [str(r.get("zone_id")) for r in проби], None,
                           manifest_source, producer, origin="перелік_вибору")
    seasons_manifest = _fact(господарство, поле, "перелік.P_сезони", "історія", [r["сезон"] for r in balance_rows], None,
                             manifest_source, producer, origin="перелік_вибору")
    facts.extend((zones_manifest, seasons_manifest))
    return {"факти": facts, "bray": {"manifest_ref": В.посилання(zones_manifest), "zone_refs": zone_refs,
                                   "critical_refs": critical_refs},
            "balance": {"manifest_ref": В.посилання(seasons_manifest), "seasons": balance_rows},
            "прогалини": gaps, "норма": None, "майбутній_ефект": None}
