"""Deterministic admission of existing historical assessment routes.

The group water contrast (A1.8) runs directly on seasonal model outputs.
The factor test (A1.1) and soil cabinet (A1.4) supply their own results. Admission is separate
from causal attribution and from the overlap accounting in rule 08 / P9.
The registry deliberately excludes research cards, future intervention effects,
and METHOD_INVENTORY ``program_work`` entries.
"""

from __future__ import annotations

import math
from statistics import median
from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any


CATALOG_VERSION = "FieldFactor-1.1/R13-block2"
METHODOLOGY_REF = (
    "docs/product/рецензії/реанімація_проєкту_фактор_поля/"
    "05_НЕЗАЛЕЖНА_ЕКСПЕРТИЗА/"
    "2026-12-04_ПОГОДЖЕНА_МЕТОДИКА_І_МАНДАТ_ЯДРА.md"
)

# The source links are method provenance, not new scientific approvals.
METHODS: dict[str, dict[str, str]] = {
    "A1.1": {
        "name": "локальне порівняння чинника з індексом урожаю",
        "version": "1.1",
        "source_ref": METHODOLOGY_REF,
        "local_inventory_ref": "../scope/METHOD_INVENTORY.csv#A1.1",
        "implementation_ref": "app/core/аналітика_поля/фактори.py:тест",
        "result_ref": "app/core/аналітика_поля/обґрунтування.py:внесок_оцінений",
        "evidence_status": "спостережний зв'язок; причинний внесок умовний",
        "basis": "типове поле тієї самої культури й року",
    },
    "A1.8": {
        "name": "погода року проти типової за моделлю води",
        "version": "1.1",
        "source_ref": METHODOLOGY_REF,
        "local_inventory_ref": "../scope/METHOD_INVENTORY.csv#A1.8;A1.9",
        "implementation_ref": "app/core/аналітика_поля/методи.py:group_weather_contrast",
        "result_ref": "app/core/аналітика_поля/гроші.py:оцінки",
        "evidence_status": "умовна модельна оцінка історичного сезону",
        "basis": "медіана відношень типової до сезонної модельної частки урожаю в групі метеоточка × культура × рік",
    },
    "A1.4": {
        "name": "Скільки забирає бідний ґрунт",
        "version": "редакція 2 (DEC-088/091/092)",
        "source_ref": "app/core/кабінет.py",
        "local_inventory_ref": "../scope/METHOD_INVENTORY.csv#A1.4",
        "implementation_ref": "app/core/аналітика_поля/гроші.py:резерв",
        "result_ref": "app/core/аналітика_поля/обґрунтування.py:резерв_ґрунту",
        "evidence_status": "низька впевненість; умовний сценарій зовнішнього відгуку",
        "method_type": "conditional_soil_scenario",
        "basis": "те саме поле і сезон за достатнього забезпечення; лише площа зон з аналізом",
        "limits": "не атрибуція історичного розриву; не віддача майбутнього внесення добрива; не сумувати з альтернативами",
    },
}

NOT_EXECUTABLE = frozenset({
    "EXT-WATER", "EXT-PANEL", "EXT-TRANSFER", "EXT-JOINT", "WINTER-RISK",
    "A1.12",  # The effects-of-interventions lookup has no historical admission.
})


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def valid_reference_price(value: Any) -> bool:
    return _number(value) and value >= 0


def valid_water_shares(actual: Any, typical: Any) -> bool:
    """Both inputs are modelled yield fractions Ya/Yx; actual is the denominator."""
    return _number(actual) and 0 < actual <= 1 and _number(typical) and 0 <= typical <= 1


def group_weather_contrast(group, *, recorded_yield_t_ha=None, price_uah_t=None, area_ha=None):
    """A1.8 on (field id, seasonal Ya/Yx, typical Ya/Yx) of one station, crop and year.

    The caller checks group identity and chronology. Transferring the group
    ratio to the field is conditional. Spread describes group dispersion.
    Positive differences use the historical loss convention.
    """
    ratios = [typical / actual for _, actual, typical in group if valid_water_shares(actual, typical)]
    if not ratios:
        return None
    ratio = median(ratios)
    relative = ratio - 1
    observed = recorded_yield_t_ha if _number(recorded_yield_t_ha) and recorded_yield_t_ha >= 0 else None
    effect = observed * relative if observed is not None else None
    per_ha = effect * price_uah_t if effect is not None and valid_reference_price(price_uah_t) else None
    return {
        "відношення": ratio, "відношення_від_до": [min(ratios), max(ratios)],
        "полів_у_групі": len(ratios), "контраст_частка": relative,
        "типовий_урожай_т_га": observed * ratio if observed is not None else None,
        "т_га": effect, "грн_га": per_ha,
        "грн": per_ha * area_ha if per_ha is not None and _number(area_ha) and area_ha > 0 else None,
        "база": METHODS["A1.8"]["basis"],
    }


def _valid_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _phase_window_consistent(stages, start, end):
    """The water model emits ordered, dated phases. A terminal-only record may omit its start."""
    phase_order = ("вегетативна", "цвітіння", "формування врожаю", "дозрівання")
    prev_idx, prev_end = -1, None
    for stage in stages:
        if not isinstance(stage, Mapping) or stage.get("фаза") not in phase_order:
            return False
        idx = phase_order.index(stage["фаза"])
        first, last = _valid_date(stage.get("з")), _valid_date(stage.get("по"))
        if len(stages) == 1 and stage.get("з") is None:
            first = start
        if not first or not last or not start <= first <= last <= end:
            return False
        if idx <= prev_idx or (prev_end is not None and first <= prev_end):
            return False
        # Чотири фази штатного добового балансу розподіляють кожну добу сезону.
        # Давній запис лише з кінцевою фазою підтверджує тільки межі вікна.
        if len(stages) == len(phase_order) and prev_end is not None and (first - prev_end).days != 1:
            return False
        if idx == 0 and first != start:
            return False
        prev_idx, prev_end = idx, last
    return True


def weather_member_calendar(field_id, crop, season, model, history):
    """Match a saved model's zero-offset season to the same field's harvest journal."""
    row = history.get(str(season)) or {}
    previous = history.get(str(season - 1)) or {}
    sow, harvest = _valid_date(row.get("посів")), _valid_date(row.get("збирання"))
    prior = _valid_date(previous.get("збирання")) if previous.get("рід") != "план" else None
    zero = [r for r in model.get("строки") or [] if isinstance(r, Mapping)
            and _number(r.get("зсув")) and r["зсув"] == 0]
    start = _valid_date(zero[0].get("дата")) if len(zero) == 1 else None
    stages = model.get("стадії") or []
    final = stages[-1] if isinstance(stages, list) and stages and isinstance(stages[-1], Mapping) else {}
    end = _valid_date(final.get("по")) if final.get("фаза") == "дозрівання" else None
    reason = None
    if row.get("рід") == "план" or row.get("культура") != crop:
        reason = "журнал не підтверджує фактичну культуру цього поле-сезону"
    elif not sow or not harvest or harvest.year != season or sow > harvest:
        reason = "журнал не підтверджує календар сівби та фактичного збирання цього сезону"
    elif not start or not end or end < start:
        reason = "у моделі немає однозначних меж сезону для нульового зсуву сівби"
    elif (row.get("впевненість_дати_посіву") == "низька"
          or "аналог" in str(row.get("джерело_дати_посіву", "")).lower()
          or "медіана" in str(model.get("дата_сівби", "")).lower()
          or row.get("дата_посіву_у_джерелі") not in (None, "", sow.isoformat())):
        reason = "дату сівби реконструйовано або вона не збігається з первинним джерелом"
    elif start != sow:
        reason = "початок моделі не збігається з записаною сівбою"
    elif end > harvest:
        reason = "модельний сезон закінчується після фактичного збирання"
    elif end.year != season or end <= start:
        reason = "кінцева фаза не належить року врожаю або завершується вже в день сівби"
    elif not _phase_window_consistent(stages, start, end):
        reason = "межі або порядок фаз суперечать календарю моделі цього поле-сезону"
    elif any("днів" in segment and (type(segment["днів"]) is not int or
             segment["днів"] != (end - start).days + 1) for segment in (model, zero[0])):
        reason = "тривалість моделі або нульового зсуву суперечить датам фаз"
    elif "частка" in zero[0] and (not valid_water_shares(zero[0]["частка"], model.get("норма"))
                                 or zero[0]["частка"] != model.get("частка")):
        reason = "частка урожаю нульового зсуву не збігається з виходом цього сезону"
    elif prior and start < prior:
        reason = "модель починається раніше фактичного збирання попередника"
    elif crop == "Ріпак озимий" and season == 2026 and not prior:
        reason = "для ріпаку 2026 немає фактичної дати збирання попередника"
    elif not valid_water_shares(model.get("частка"), model.get("норма")):
        reason = "у моделі немає придатних сезонної та типової часток урожаю"
    return {"поле": field_id, "рік": season, "культура": crop, "причина": reason,
            "запис_моделі": f"{field_id}/модель_строку.json#/{season}|{crop}",
            "запис_журналу": f"{field_id}/історія/загальне.json#/роки/{season}",
            "посів": sow.isoformat() if sow else None, "збирання": harvest.isoformat() if harvest else None,
            "початок_моделі": start.isoformat() if start else None, "закінчення_моделі": end.isoformat() if end else None,
            "збирання_попередника": prior.isoformat() if prior else None}


def _common_reasons(context: Mapping[str, Any], *, require_yield: bool = True) -> list[str]:
    reasons = []
    if not isinstance(context.get("crop"), str) or not context["crop"].strip():
        reasons.append("не визначено історичну культуру")
    if not isinstance(context.get("season"), int) or isinstance(context.get("season"), bool) or context["season"] <= 0:
        reasons.append("не визначено історичний сезон")
    if not require_yield:
        return reasons
    if not _number(context.get("yield_t_ha")) or context["yield_t_ha"] < 0:
        reasons.append("немає придатного історичного урожаю, т/га")
    if context.get("yield_status") not in ("recorded", "modelled"):
        reasons.append("не визначено походження урожаю: recorded або modelled")
    return reasons


def _factor_reasons(data: Mapping[str, Any]) -> list[str]:
    reasons = []
    if not isinstance(data.get("factor"), str) or not data["factor"].strip():
        reasons.append("не названо чинник тесту")
    if data.get("test_status") != "оцінено":
        reasons.append("тест чинника не має статусу «оцінено»")
    if data.get("factor_kind") == "group":
        if not isinstance(data.get("factor_value"), str) or not data["factor_value"].strip():
            reasons.append("немає категорії чинника на полі")
        elif data["factor_value"] not in (data.get("comparison_groups") or {}):
            reasons.append("категорії поля немає серед груп порівняння")
    else:
        if not _number(data.get("factor_value")):
            reasons.append("немає числового значення чинника на полі")
        if not _number(data.get("reference_value")):
            reasons.append("немає числової бази чинника у когорті")
    if not isinstance(data.get("cohort_n"), int) or isinstance(data.get("cohort_n"), bool) or data["cohort_n"] <= 0:
        reasons.append("немає розміру когорти тесту")
    if not _number(data.get("effect_t_ha")):
        reasons.append("тест не повернув скінченну оцінку т/га зі знаком")
    if data.get("rejection_detail"):
        reasons.append(str(data["rejection_detail"]))
    return reasons


def _weather_reasons(data: Mapping[str, Any]) -> list[str]:
    reasons = []
    if data.get("model_status") != "calculated":
        reasons.append("модель води для цього поля, культури й сезону не розрахована")
    if not _number(data.get("effect_t_ha")) and not _number(data.get("relative_effect")):
        reasons.append("модель не повернула придатного відносного контрасту або оцінки т/га зі знаком")
    if not isinstance(data.get("weather_reference"), str) or not data["weather_reference"].strip():
        reasons.append("не названо типовий погодний сценарій порівняння")
    if data.get("group_chronology_status") == "unverified":
        reasons.append("хронологію всіх членів групи не звірено з польовими журналами")
    start = _valid_date(data.get("model_start_date"))
    harvest = _valid_date(data.get("previous_harvest_date"))
    if data.get("model_start_date") is not None and start is None:
        reasons.append("некоректна дата початку моделі")
    if data.get("previous_harvest_date") is not None and harvest is None:
        reasons.append("некоректна дата збирання попередника")
    if start and harvest and start < harvest:
        reasons.append("модель починає сезон раніше збирання попередника")
    # The approved inventory records a concrete 2026 winter-rapeseed chronology defect.
    # Missing field phenology elsewhere widens uncertainty; it is not a universal veto.
    if data.get("crop") == "Ріпак озимий" and data.get("season") == 2026 and (not start or not harvest):
        reasons.append("для ріпаку 2026 немає дат початку моделі й збирання попередника для перевірки хронології")
    if data.get("rejection_detail"):
        reasons.append(str(data["rejection_detail"]))
    return reasons


def _cabinet_reasons(data: Mapping[str, Any]) -> list[str]:
    reasons = []
    if data.get("element") not in ("P", "K", "Mg", "S"):
        reasons.append("елемент не має виконуваного сценарію в резерві ґрунту")
    if not _number(data.get("covered_area_ha")) or data["covered_area_ha"] <= 0:
        reasons.append("немає додатної площі зон із придатним аналізом")
    methods = data.get("lab_methods")
    if not isinstance(methods, (list, tuple)) or not methods or not all(
        isinstance(method, str) and method.strip() and method.lower() not in ("невідомо", "unknown")
        for method in methods
    ):
        reasons.append("не записано метод лабораторного визначення елемента в зонах")
    if data.get("scenario_status") != "calculated":
        reasons.append("кабінет не розрахував умовний сценарій для елемента")
    if not _number(data.get("effect_t_ha")):
        reasons.append("кабінет не повернув скінченну фізичну оцінку т/га зі знаком")
    # Coverage is not an admission gate for a physical estimate on analysed
    # zones. A bad/missing whole-field area only limits the field-money total.
    if data.get("rejection_detail"):
        reasons.append(str(data["rejection_detail"]))
    return reasons


def attempts_from_money_record(record: Mapping[str, Any], season: int) -> list[dict[str, Any]]:
    """Adapt one existing ``гроші.json`` field row without adding evidence.

    ``частки`` contains only quantified tests, while ``перевірено`` also lists
    unstable/impossible tests. We retain attempts for both. The current weather
    row carries no field phenology validation; this remains an evidence caveat.
    The recorded 2026 rapeseed chronology defect is an applicability gate.
    """
    if not isinstance(record, Mapping):
        raise TypeError("record must be a mapping")
    base = record.get("база") or {}
    if not isinstance(base, Mapping):
        base = {}
    crop = base.get("культура")
    field = record.get("поле")
    checked = {x.get("чинник"): x for x in record.get("перевірено") or []
               if isinstance(x, Mapping) and x.get("чинник")}
    attempts = []
    seen = set()
    for index, fraction in enumerate(record.get("частки") or []):
        if not isinstance(fraction, Mapping) or not fraction.get("чинник"):
            continue
        factor = fraction["чинник"]
        test = checked.get(factor) or {}
        groups = test.get("групи")
        attempts.append({"method_id": "A1.1", "target": factor, "data": {
            "factor": factor, "factor_kind": "group" if isinstance(groups, Mapping) and groups else "number",
            "factor_value": fraction.get("значення_поля"),
            "reference_value": fraction.get("типове_поле"),
            "comparison_groups": groups,
            "test_status": test.get("висновок"),
            "cohort_n": test.get("поле_сезонів"),
            "effect_t_ha": fraction.get("т_га"), "crop": crop, "season": season,
            "result_source": f"гроші.json#поля/{field}/частки/{index}",
            "result_revision": record.get("revision"),
            "dependencies": (f"гроші.json#поля/{field}/перевірено/{factor}",),
            "rejection_detail": test.get("для_поля") or test.get("чому_нестійко"),
        }})
        seen.add(factor)
    for factor, test in checked.items():
        if factor in seen:
            continue
        detail = test.get("для_поля") or test.get("бракує") or test.get("чому_нестійко")
        if isinstance(detail, (list, tuple)):
            detail = "; ".join(map(str, detail))
        if test.get("висновок") == "оцінено" and not detail:
            detail = "оцінений тест не має кількісної частки для цього поля"
        attempts.append({"method_id": "A1.1", "target": factor, "data": {
            "factor": factor, "factor_kind": "group" if test.get("групи") else "number",
            "factor_value": test.get("значення_поля"),
            "reference_value": None, "comparison_groups": test.get("групи"),
            "test_status": test.get("висновок"),
            "cohort_n": test.get("поле_сезонів"),
            "effect_t_ha": None, "crop": crop, "season": season,
            "result_source": f"гроші.json#поля/{field}/перевірено/{factor}",
            "result_revision": record.get("revision"),
            "rejection_detail": detail,
        }})
    weather = record.get("погода_року")
    if isinstance(weather, Mapping) or record.get("погода_року_не_оцінено"):
        weather = weather if isinstance(weather, Mapping) else {}
        attempts.append({"method_id": "A1.8", "target": "погода сезону", "data": {
            "model_status": "calculated" if weather else "not_calculated",
            "effect_t_ha": weather.get("т_га"), "crop": crop, "season": season,
            "weather_reference": weather.get("база"), "relative_effect": weather.get("контраст_частка"),
            "group_chronology_status": ("unverified" if weather.get("полів_у_групі") and
                                        not weather.get("календар_групи") else None),
            "model_start_date": weather.get("model_start_date") or weather.get("початок_моделі"),
            "previous_harvest_date": weather.get("previous_harvest_date") or weather.get("збирання_попередника"),
            "phenology_checked": (weather.get("phenology_checked") is True or
                                  weather.get("фенологія_перевірена") is True),
            "result_source": f"гроші.json#поля/{field}/погода_року",
            "result_revision": record.get("revision"),
            "rejection_detail": record.get("погода_року_не_оцінено"),
        }})
    soil = record.get("резерв_ґрунту")
    if isinstance(soil, Mapping):
        if soil.get("_не_оцінено"):
            attempts.append({"method_id": "A1.4", "target": "ґрунт", "data": {
                "element": None, "scenario_status": "not_calculated", "crop": crop, "season": season,
                "rejection_detail": soil["_не_оцінено"],
                "result_source": f"гроші.json#поля/{field}/резерв_ґрунту",
            }})
        for element, result in soil.items():
            if element.startswith("_") or not isinstance(result, Mapping):
                continue
            cabinet = result.get("кабінет") or {}
            if not isinstance(cabinet, Mapping):
                cabinet = {}
            attempts.append({"method_id": "A1.4", "target": f"ґрунт:{element}", "data": {
                "element": element, "scenario_status": "calculated" if cabinet else "not_calculated",
                "covered_area_ha": result.get("охоплено_га"),
                "covered_fraction": result.get("частка_площі"),
                "lab_methods": result.get("методи"),
                "effect_t_ha": cabinet.get("т_га"), "crop": crop, "season": season,
                "result_source": f"гроші.json#поля/{field}/резерв_ґрунту/{element}/кабінет",
                "result_revision": record.get("revision"),
                "dependencies": (f"гроші.json#поля/{field}/резерв_ґрунту/{element}/методи",),
            }})
    return attempts


def select_historical_methods(
    context: Mapping[str, Any], attempts: Sequence[Mapping[str, Any]]
) -> dict[str, Any]:
    """Assess attempts independently; never add their effects or rank unlike bases.

    Each attempt has ``method_id``, optional ``target`` and ``data``. ``data`` is
    an envelope around the respective method result. ``chosen`` means
    technically applicable for presentation with its stated evidence status;
    it does not mean a proven causal contribution or admissibility in a sum.
    Price and total field area are intentionally not admission gates.
    """
    if not isinstance(context, Mapping) or not isinstance(attempts, Sequence):
        raise TypeError("context must be a mapping and attempts a sequence")
    assessed = []
    for attempt in attempts:
        if not isinstance(attempt, Mapping):
            raise TypeError("each attempt must be a mapping")
        method_id = attempt.get("method_id")
        data = attempt.get("data")
        if not isinstance(data, Mapping):
            data = {}
        definition = METHODS.get(method_id)
        if definition is None:
            reason = ("метод або картка ще не підключені до історичного розрахунку"
                      if method_id in NOT_EXECUTABLE else "методу немає в реєстрі виконуваних історичних шляхів")
            assessed.append({"method_id": method_id, "target": attempt.get("target"),
                             "decision": "rejected", "reason": [reason],
                             "evidence_status": "технічний стан методу; не агрономічне невідомо"})
            continue
        checker = {"A1.1": _factor_reasons, "A1.8": _weather_reasons,
                   "A1.4": _cabinet_reasons}[method_id]
        relative_only = (method_id == "A1.8" and data.get("effect_t_ha") is None
                         and _number(data.get("relative_effect")))
        reasons = _common_reasons(context, require_yield=not relative_only) + checker(data)
        if method_id == "A1.8" and not relative_only and context.get("yield_status") == "modelled":
            reasons.append("погоду року на полі з модельним урожаєм чинний метод не рахує")
        if data.get("crop") is not None and data["crop"] != context.get("crop"):
            reasons.append("культура результату методу не збігається з історичною культурою поля")
        if data.get("season") is not None and data["season"] != context.get("season"):
            reasons.append("сезон результату методу не збігається з історичним сезоном поля")
        assessed.append({
            "method_id": method_id, "target": attempt.get("target"),
            "decision": "rejected" if reasons else "chosen", "reason": reasons,
            "method": dict(definition),
            "method_type": definition.get("method_type", "historical_assessment"),
            "evidence_status": (definition["evidence_status"] +
                                ("; урожай також модельний" if context.get("yield_status") == "modelled" else "") +
                                ("; фенологію поля не підтверджено" if method_id == "A1.8" and data.get("phenology_checked") is not True else "") +
                                ("; частка охоплення зон не узгоджується з площею поля — гроші на поле не оцінювати"
                                 if method_id == "A1.4" and data.get("covered_fraction") is not None and
                                 (not _number(data["covered_fraction"]) or not 0 < data["covered_fraction"] <= 1) else "")),
            "effect_t_ha": data.get("effect_t_ha") if not reasons else None,
            **({"relative_effect": data["relative_effect"]} if method_id == "A1.8" and not reasons and
               _number(data.get("relative_effect")) else {}),
            "result_source": data.get("result_source"),
            "result_revision": data.get("result_revision"),
            "dependencies": tuple(data.get("dependencies") or ()),
        })
    return {"catalog_version": CATALOG_VERSION, "methods": assessed,
            "accounting_status": "окремі оцінки; сумісність і перекриття перевіряє блок 3"}
