# -*- coding: utf-8 -*-
"""Чистий розклад OR правила Р2 на версійовані первинні залежності.

Не читає господарство й не встановлює норму/майбутній ефект. Вхідні finding/v1
мають бути створені чинним прийомом даних. Тут не робимо первинного факту з
переказу дії, не називаємо Olsen→Bray лабораторним виміром Bray.

Контракт: `bray` містить `manifest_ref`, `zone_refs`, `critical_refs`;
`balance` містить `manifest_ref`, `seasons` із `crop_ref`, `yield_ref`,
`applied_ref`, `removal_ref`. Маніфести мають точно перерахувати зони/сезони.
`critical_ref` і `removal_ref` — версійовані методичні факти з джерелом.
Історичний знак балансу рахується за основною продукцією, як рушій.py:333–376.
Невідоме внесення лишає цю гілку відкритою, поки не буде простеженої верхньої
межі з фактичної практики; не прирівнюється до нуля.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from math import isfinite
from typing import Any
from app.core.аналітика_поля import висновки as В


СХЕМА = "fieldfactor.r2-grounds/v1"
ДЖЕРЕЛО_ПРАВИЛА = "app/core/аналітика_поля/рушій.py:639-699 (Р2); баланс_P:333-376"


def _ref(record: Mapping[str, Any]) -> str | None:
    identifier, revision = record.get("id"), record.get("revision")
    return f"{identifier}@{revision}" if isinstance(identifier, str) and identifier and isinstance(revision, str) and revision else None


def _field(record: Mapping[str, Any]) -> tuple[Any, Any]:
    area = record.get("область") or {}
    return area.get("господарство_id"), area.get("поле_id")


def _number(value: Any, *, positive: bool = False) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and isfinite(value) and (value > 0 if positive else value >= 0)


def _get(index: Mapping[str, Mapping[str, Any]], ref: Any, code: str, field: tuple[Any, Any] | None = None) -> Mapping[str, Any] | None:
    record = index.get(ref) if isinstance(ref, str) else None
    if not record or _ref(record) != ref or (record.get("твердження") or {}).get("код") != code or not record.get("джерела"):
        return None
    if field is not None and _field(record) != field:
        return None
    return record


def _branch_bray(bray: Mapping[str, Any] | None, index: Mapping[str, Mapping[str, Any]], field: tuple[Any, Any]) -> dict[str, Any]:
    result = {"назва": "Bray_нижче_критичного", "стан": "невідомо", "спрацювала": None,
              "первинні_факти": [], "методичні_факти": [], "причина": None}
    if not isinstance(bray, Mapping):
        result["причина"] = "немає структурованої гілки Bray"
        return result
    zones, critical = bray.get("zone_refs") or [], bray.get("critical_refs") or []
    manifest = _get(index, bray.get("manifest_ref"), "перелік.P_зони", field)
    expected_zones = (manifest.get("твердження") or {}).get("значення") if manifest else None
    if not manifest or not zones or not critical or not isinstance(expected_zones, list) or len(set(expected_zones)) != len(expected_zones) or len(set(zones)) != len(zones):
        result["причина"] = "немає повного версійованого переліку актуальних зон і критичних рівнів"
        return result
    values, refs, seen_zones = [], [bray["manifest_ref"]], set()
    for ref in zones:
        fact = _get(index, ref, "ґрунт.P_Bray", field)
        claim = (fact or {}).get("твердження") or {}
        zone = ((fact or {}).get("область") or {}).get("zone_id")
        norm = claim.get("нормалізація") or {}
        normalized = norm.get("значення_для_Р2")
        if (not fact or not zone or zone in seen_zones or claim.get("метод") != "Bray" or
                claim.get("походження") != "виміряно" or claim.get("одиниця") != "мг/кг" or
                not _number(claim.get("значення")) or not _number(normalized) or
                norm.get("правило") != "round(P_Bray, 2)" or not norm.get("код_sha256") or
                not (norm.get("джерело") or {}).get("файл_sha256") or
                round(claim["значення"], 2) != normalized):
            result["причина"] = "Bray зони не є простеженим первинним виміром; Olsen-еквівалент потребує іншої методики"
            return result
        seen_zones.add(zone); values.append(float(normalized)); refs.append(ref)
    if seen_zones != set(expected_zones):
        result["причина"] = "не всі актуальні зони мають простежений первинний Bray"
        return result
    thresholds, method_refs, seen_crops = [], [], set()
    for ref in critical:
        fact = _get(index, ref, "метод.P_Bray_критичний", field)
        claim = (fact or {}).get("твердження") or {}
        crop = ((fact or {}).get("область") or {}).get("культура")
        if not fact or not crop or crop in seen_crops or claim.get("одиниця") != "мг/кг" or not _number(claim.get("значення"), positive=True):
            result["причина"] = "критичний рівень Bray не має версійованого джерела для культури книги"
            return result
        seen_crops.add(crop); thresholds.append((crop, float(claim["значення"]))); method_refs.append(ref)
    worst = min(values)
    below = [crop for crop, threshold in thresholds if worst < threshold]
    result.update({"стан": "перевірено", "спрацювала": bool(below), "причина": (
        "Bray гіршої зони нижче критичного рівня хоча б однієї культури книги" if below else
        "Bray гіршої зони не нижче перелічених критичних рівнів"),
        "гірша_зона_мг_кг": worst, "культури_нижче": below,
        "первинні_факти": refs, "методичні_факти": method_refs})
    return result


def _branch_balance(balance: Mapping[str, Any] | None, index: Mapping[str, Mapping[str, Any]], field: tuple[Any, Any]) -> dict[str, Any]:
    result = {"назва": "баланс_P_відємний", "стан": "невідомо", "спрацювала": None,
              "первинні_факти": [], "методичні_факти": [], "причина": None}
    if not isinstance(balance, Mapping):
        result["причина"] = "немає структурованої гілки балансу P"
        return result
    rows = balance.get("seasons") or []
    manifest = _get(index, balance.get("manifest_ref"), "перелік.P_сезони", field)
    years = [row.get("сезон") for row in rows if isinstance(row, Mapping)]
    if not manifest or not rows or (manifest.get("твердження") or {}).get("значення") != years or len(set(years)) != len(years):
        result["причина"] = "немає повного версійованого переліку сезонів P"
        return result
    applied, upper_applied, removed, unknown = 0.0, 0.0, 0.0, 0
    refs, method_refs = [balance["manifest_ref"]], []
    for row in rows:
        year = row["сезон"]
        crop = _get(index, row.get("crop_ref"), "історія.культура", field)
        yield_fact = _get(index, row.get("yield_ref"), "історія.урожай", field)
        app = _get(index, row.get("applied_ref"), "історія.P2O5_внесено", field)
        rate = _get(index, row.get("removal_ref"), "метод.P2O5_винос_осн", field)
        upper = _get(index, row.get("upper_ref"), "метод.P2O5_макс_практики", field)
        if not crop or not yield_fact or not rate or (not app and not upper):
            result["причина"] = f"сезон {year}: бракує культури, урожаю, внесення P₂O₅/верхньої межі або норми виносу з id@revision"
            return result
        if any((fact.get("область") or {}).get("сезон") != year for fact in (crop, yield_fact, app or upper)) or (rate.get("область") or {}).get("культура") != (crop.get("твердження") or {}).get("значення"):
            result["причина"] = f"сезон {year}: факти або норма належать іншому сезону/культурі"
            return result
        y, a, r = ((yield_fact.get("твердження") or {}).get("значення"),
                   (app.get("твердження") or {}).get("значення") if app else None,
                   (rate.get("твердження") or {}).get("значення"))
        if not (_number(y, positive=True) and (app is None or _number(a)) and _number(r)) or (yield_fact["твердження"].get("одиниця"), rate["твердження"].get("одиниця")) != ("т/га", "кг P₂O₅/т") or (app and app["твердження"].get("одиниця") != "кг P₂O₅/га"):
            result["причина"] = f"сезон {year}: значення або одиниці балансу P несумісні"
            return result
        if app:
            applied += a
            refs.extend((row["crop_ref"], row["yield_ref"], row["applied_ref"]))
        else:
            claim = upper["твердження"]
            upper_source = (upper.get("джерела") or [{}])[0]
            sources = upper_source.get("складові") or []
            cohort = upper_source.get("когорта") or []
            selected = [r["P2O5_кг_га"] for r in cohort
                        if isinstance(r.get("P2O5_кг_га"), (int, float)) and not isinstance(r["P2O5_кг_га"], bool)
                        and r.get("культура") == (crop.get("твердження") or {}).get("значення")]
            criterion = "той_самий_рік_і_культура" if selected else "той_самий_рік"
            if not selected:
                selected = [r["P2O5_кг_га"] for r in cohort
                            if isinstance(r.get("P2O5_кг_га"), (int, float)) and not isinstance(r["P2O5_кг_га"], bool)]
            maximum = max(selected) if selected else None
            winners = [{"поле_id": r["поле_id"], "P2O5_кг_га": maximum,
                        "P_підзначення_sha256": r.get("P_підзначення_sha256")}
                       for r in cohort if r.get("P2O5_кг_га") == maximum and
                       (criterion == "той_самий_рік" or r.get("культура") == (crop.get("твердження") or {}).get("значення"))]
            selector = {"сезон": year, "культура": (crop.get("твердження") or {}).get("значення"),
                        "критерій": criterion,
                        "поля_sha256": В.sha256(sorted(r.get("поле_id") for r in cohort)),
                        "максимум": maximum, "рядки_максимуму": winners}
            if (claim.get("походження") != "умовна_верхня_межа" or
                    claim.get("одиниця") != "кг P₂O₅/га" or not _number(claim.get("значення")) or
                    (upper.get("область") or {}).get("культура") != (crop.get("твердження") or {}).get("значення") or
                    not sources or any(not all(s.get(k) for k in ("source_id", "файл_sha256", "рядок_або_json_path", "підзначення_sha256")) for s in sources) or
                    not cohort or len({r.get("поле_id") for r in cohort}) != len(cohort) or
                    any(r.get("сезон") != year for r in cohort) or
                    upper_source.get("когорта_sha256") != В.sha256(cohort) or
                    upper_source.get("revision_selector") != selector or
                    not selected or maximum != claim.get("значення")):
                result["причина"] = f"сезон {year}: верхня межа не має повного джерела практики господарства"
                return result
            upper_applied += claim["значення"]; unknown += 1
            refs.extend((row["crop_ref"], row["yield_ref"], row["upper_ref"]))
        removed += y * r
        method_refs.append(row["removal_ref"])
    if unknown * 2 > len(rows):
        result["причина"] = "внесення P невідоме за більшість сезонів — чинний рушій лишає знак невідомим"
        return result
    if unknown and applied + upper_applied - removed >= 0:
        result["причина"] = "верхня межа практики не доводить від'ємний знак; чинний рушій лишає знак невідомим"
        return result
    negative = applied + upper_applied - removed < 0 if unknown else applied - removed < 0
    result.update({"стан": "перевірено", "спрацювала": negative, "причина": (
        "баланс від'ємний навіть за найбільшого внесення з практики господарства в невідомі роки" if negative and unknown else
        "відоме внесення P₂O₅ менше виносу основною продукцією" if negative else
        "баланс P₂O₅ за основною продукцією невід'ємний"),
        "внесено_кг_P2O5_га": applied, "верхня_межа_невідомого_кг_P2O5_га": upper_applied,
        "винос_кг_P2O5_га": removed,
        "первинні_факти": refs, "методичні_факти": list(dict.fromkeys(method_refs))})
    return result


def розкласти_р2(action: Mapping[str, Any], facts: Sequence[Mapping[str, Any]], *,
                 bray: Mapping[str, Any] | None = None,
                 balance: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """Повернути дві OR-гілки та активні id@revision; не виводити дію з тексту."""
    if (action.get("твердження") or {}).get("код") != "дія.Р2" or not _ref(action):
        raise ValueError("потрібен версійований finding/v1 дії Р2")
    index = {_ref(fact): fact for fact in facts if isinstance(fact, Mapping) and _ref(fact)}
    field = _field(action)
    b = _branch_bray(bray, index, field)
    p = _branch_balance(balance, index, field)
    branches = (b, p)
    active = [x for x in branches if x["спрацювала"] is True]
    evidence = list(dict.fromkeys(ref for x in active for ref in x["первинні_факти"] + x["методичні_факти"]))
    declared = (action.get("залежності") or {}).get("факти") or []
    attached = (action.get("залежності") or {}).get("розкладено_на_факти") == "так" and set(declared) == set(evidence) and len(declared) == len(evidence)
    return {"схема": СХЕМА, "дія": _ref(action), "правило": "Р2",
            "гілки": list(branches), "спрацювали": [x["назва"] for x in active],
            "причина_спрацювання": " АБО ".join(x["причина"] for x in active) if active else None,
            "залежності_id_revision": evidence, "стан": (
                "простежено" if active and attached else
                "потрібне_приєднання_до_дії" if active else
                "суперечність_із_дією" if all(x["стан"] == "перевірено" for x in branches) else "відкрито"),
            "чого_бракує": None if active and attached else (
                "дія не містить точного набору первинних id@revision активних гілок" if active else
                "; ".join(x["причина"] for x in branches if x["стан"] != "перевірено") or "обидві гілки не спрацювали"),
            "джерело_правила": ДЖЕРЕЛО_ПРАВИЛА, "норма": None, "майбутній_ефект": None}
