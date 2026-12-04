"""Deterministic admission of existing historical assessment routes.

This module does not calculate effects. Callers pass results from the existing
factor test (A1.1), weather comparison (A1.8), or approved soil cabinet (A1.4). Admission is separate
from causal attribution and from the overlap accounting in rule 08 / P9.
The registry deliberately excludes research cards, future intervention effects,
and METHOD_INVENTORY ``program_work`` entries.
"""

from __future__ import annotations

import math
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
        "implementation_ref": "app/core/аналітика_поля/гроші.py:погода_року",
        "result_ref": "app/core/аналітика_поля/гроші.py:оцінки",
        "evidence_status": "умовна модельна оцінка історичного сезону",
        "basis": "те саме поле й культура за типової забезпеченості водою",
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


def _valid_date(value: Any) -> date | None:
    if isinstance(value, date):
        return value
    if isinstance(value, str):
        try:
            return date.fromisoformat(value)
        except ValueError:
            return None
    return None


def _common_reasons(context: Mapping[str, Any]) -> list[str]:
    reasons = []
    if not isinstance(context.get("crop"), str) or not context["crop"].strip():
        reasons.append("не визначено історичну культуру")
    if not isinstance(context.get("season"), int) or isinstance(context.get("season"), bool) or context["season"] <= 0:
        reasons.append("не визначено історичний сезон")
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
    if not _number(data.get("effect_t_ha")):
        reasons.append("модель не повернула скінченну оцінку т/га зі знаком")
    if not isinstance(data.get("weather_reference"), str) or not data["weather_reference"].strip():
        reasons.append("не названо типовий погодний сценарій порівняння")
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
            "weather_reference": weather.get("база"),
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
    an adapter envelope around an *already computed* result. ``chosen`` means
    technically applicable for presentation with its stated evidence status;
    it does not mean a proven causal contribution or admissibility in a sum.
    Price and total field area are intentionally not admission gates.
    """
    if not isinstance(context, Mapping) or not isinstance(attempts, Sequence):
        raise TypeError("context must be a mapping and attempts a sequence")
    common = _common_reasons(context)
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
        reasons = common + checker(data)
        if method_id == "A1.8" and context.get("yield_status") == "modelled":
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
            "result_source": data.get("result_source"),
            "result_revision": data.get("result_revision"),
            "dependencies": tuple(data.get("dependencies") or ()),
        })
    return {"catalog_version": CATALOG_VERSION, "methods": assessed,
            "accounting_status": "окремі оцінки; сумісність і перекриття перевіряє блок 3"}
