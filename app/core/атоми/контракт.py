# -*- coding: utf-8 -*-
"""Контракт атома, тлумачення й інсайту · план §3, контракти K61/K65/K68/K69.

Атом — факт із провенансом, не оцінка. Один запис не може бути водночас
фактом, тлумаченням, причиною і заготовкою рішення (рецензія 20.10, п. 2).
Тому три будівники й три перевірки. Кожна перевірка кидає ValueError з
переліком того, чого бракує, — мовчазного атома без джерела не буває.
"""
import hashlib
import json

from . import ВЕРСІЯ

# ── РОДИНИ · вирівняні з сімʼями серпневих сигналів (КАРТА_16_СИГНАЛІВ_ДО_КОДУ) ──
CORE, MEMORY, CONTEXT = "CORE", "MEMORY", "CONTEXT"
РОДИНИ = {
    "склад":       {"група": CORE,    "підпис": "Склад ґрунту",        "сигнали": ("CORE_A_TEXTURE",)},
    "вода":        {"група": CORE,    "підпис": "Вода",                "сигнали": ("CORE_B_WATER_BEHAVIOUR",)},
    "хімія":       {"група": CORE,    "підпис": "Хімія ґрунту",
                    "сигнали": ("CORE_C_PH", "CORE_C_BASE_SATURATION", "CORE_C_ORGANIC_MATTER",
                                "CORE_C_NUTRIENT_SUPPLY", "CORE_C_SOIL_ANALYSIS")},
    "рельєф":      {"група": CORE,    "підпис": "Рельєф",              "сигнали": ("CORE_D_RELIEF",)},
    "прохідність": {"група": CORE,    "підпис": "Прохідність",         "сигнали": ("CORE_E_OPERABILITY",)},
    "ротація":     {"група": MEMORY,  "підпис": "Ротація",             "сигнали": ("MEM_A_ROTATION_PATTERN",)},
    "біологія":    {"група": MEMORY,  "підпис": "Біологічний тиск",
                    "сигнали": ("MEM_B_DISEASE", "MEM_B_PEST", "MEM_B_WEED")},
    "післядія":    {"група": MEMORY,  "підпис": "Післядія захисту",    "сигнали": ("MEM_C_HERBICIDE_MOA_LEGACY",)},
    "урожайність": {"група": MEMORY,  "підпис": "Урожайність",         "сигнали": ("MEM_D_YIELD_PERFORMANCE",)},
    "відгук":      {"група": MEMORY,  "підпис": "Відгук на управління", "сигнали": ("MEM_E_MANAGEMENT_RESPONSE",)},
    # Запис практики (що робили: обробіток, внесення, обробки, сівба) — вхід
    # для відгуку, а не сам відгук. У серпневому реєстрі це input carriers MEM_E.
    "практика":    {"група": MEMORY,  "підпис": "Практика господарства", "сигнали": ("MEM_E_MANAGEMENT_RESPONSE",)},
    "погода":      {"група": CONTEXT, "підпис": "Погода",              "сигнали": ()},
}

# ── СТАН ФАКТУ · невідомо ≠ 0; суперечність джерел — окремий стан (R17) ──
ВІДОМО = "KNOWN"
НЕВІДОМО = "UNKNOWN"
СУПЕРЕЧНІСТЬ = "CONFLICTING_SOURCES"
СТАНИ = (ВІДОМО, НЕВІДОМО, СУПЕРЕЧНІСТЬ)

# ── ПОХОДЖЕННЯ · K61-8, K65-6 ──────────────────────────────────────────────
ВИМІРЯНО = "MEASURED_HERE"          # лабораторія, вага, GPS на цьому полі
ЗАПИСАНО = "RECORDED"               # запис господарства: журнал, таблиця
МОДЕЛЬ = "MODELLED"                 # обчислено з інших фактів або реаналіз
ПЕРЕНЕСЕНО = "TRANSFERRED"          # взято з літератури чи іншого регіону
ПРИПУЩЕННЯ = "ASSUMED"              # підставлено за браком запису
ПЕРЕРАХОВАНО = "CONVERTED_FROM_MEASURED"  # вимір цього поля, зведений до іншого методу правилом (Olsen → Bray)
ПОХОДЖЕННЯ = (ВИМІРЯНО, ЗАПИСАНО, МОДЕЛЬ, ПЕРЕНЕСЕНО, ПРИПУЩЕННЯ, ПЕРЕРАХОВАНО)
ПОХОДЖЕННЯ_ПІДПИС = {
    ВИМІРЯНО: "виміряно на цьому полі", ЗАПИСАНО: "записано господарством",
    МОДЕЛЬ: "модель або реаналіз", ПЕРЕНЕСЕНО: "перенесено з літератури",
    ПРИПУЩЕННЯ: "припущення за браком запису",
    ПЕРЕРАХОВАНО: "перераховано з виміру іншого методу",
}

# ── ДОВІРА · A–D, як у компасі. Береться з провенансу ряду, не константа ──
ДОВІРА = ("A", "B", "C", "D")
ДОВІРА_ПІДПИС = {
    "A": "виміряно тут і звірено незалежним джерелом",
    "B": "виміряно або записано тут, без незалежної звірки",
    "C": "модель, реаналіз або перенесене джерело",
    "D": "припущення; потрібен запис або вимір",
}
# Коли виробник довіри не назвав, стартова оцінка йде від походження, і
# атом про це каже вголос (`confidence_source`).
# Перераховане — той самий вимір поля, лише зведений правилом до іншого методу: довіра як у виміру.
ДОВІРА_ЗА_ПОХОДЖЕННЯМ = {ВИМІРЯНО: "B", ЗАПИСАНО: "B", МОДЕЛЬ: "C",
                         ПЕРЕНЕСЕНО: "C", ПРИПУЩЕННЯ: "D", ПЕРЕРАХОВАНО: "B"}

# ── ЧОТИРИ СЕНСИ ГРОШЕЙ · K61-1 · ніколи не сумуються ─────────────────────
СУВОРА_ІСТОРИЧНА = "STRICT_HISTORICAL_ATTRIBUTION"
ІСТОРИЧНА_ДІАГНОСТИКА = "HISTORICAL_DIAGNOSTIC"
ПРОСПЕКТИВНА_ВАЛОВА = "PROSPECTIVE_ACTION_GROSS"
ПРОСТОРОВА_ЕКОНОМІЯ = "SPATIAL_RESOURCE_SAVING"
# Пʼятий сенс додано фундаментом: ресурсні гроші насіння (D1, DEC-049) —
# перевитрата посівного матеріалу. Це не врожай і не просторова економія;
# Власник 20.10: «ресурсні гроші насіння — окремий стан, не згортається».
РЕСУРСНІ = "RESOURCE_MONEY_NOT_YIELD"
ТИПИ_ГРОШЕЙ = (СУВОРА_ІСТОРИЧНА, ІСТОРИЧНА_ДІАГНОСТИКА, ПРОСПЕКТИВНА_ВАЛОВА,
               ПРОСТОРОВА_ЕКОНОМІЯ, РЕСУРСНІ)
ГРОШІ_ПІДПИС = {
    СУВОРА_ІСТОРИЧНА: "сувора історична атрибуція — що справді сталось, один власник",
    ІСТОРИЧНА_ДІАГНОСТИКА: "перенесена діагностика — «схоже, це», не бронь",
    ПРОСПЕКТИВНА_ВАЛОВА: "можлива валова додаткова виручка від зміни управління, не чистий прибуток",
    ПРОСТОРОВА_ЕКОНОМІЯ: "економія ресурсу при зональному виконанні — кілограми, не врожай",
    РЕСУРСНІ: "ресурсні гроші — перевитрата посівного матеріалу, не врожай і не втрата врожаю",
}
ГРОШІ_КОРОТКО = {
    СУВОРА_ІСТОРИЧНА: "історія · суворо", ІСТОРИЧНА_ДІАГНОСТИКА: "історія · діагностика",
    ПРОСПЕКТИВНА_ВАЛОВА: "можливість · валово", ПРОСТОРОВА_ЕКОНОМІЯ: "ресурс · зонально",
    РЕСУРСНІ: "ресурс · насіння",
}

# ── ЗНАК ТЛУМАЧЕННЯ ────────────────────────────────────────────────────────
ПЛЮС, МІНУС, НУЛЬ, ЗНАК_НЕВІДОМИЙ = "POSITIVE", "NEGATIVE", "NEUTRAL", "UNKNOWN"
ЗНАКИ = (ПЛЮС, МІНУС, НУЛЬ, ЗНАК_НЕВІДОМИЙ)
ЗНАК_ПІДПИС = {ПЛЮС: "+", МІНУС: "−", НУЛЬ: "0", ЗНАК_НЕВІДОМИЙ: "?"}

# ── РІВЕНЬ ГЛИБИНИ (орієнтир Власника: простий факт → складений → механізм) ──
ПРОСТИЙ, СКЛАДЕНИЙ, МЕХАНІЗМ = "SIMPLE_FACT", "COMPOUND", "MECHANISM"

МЕЖІ = {"is_not_a_recommendation": True, "is_not_a_prescription": True,
        "not_summable_with_other_atoms": True, "unknown_is_not_zero": True}


def _ід(*частини):
    сирий = json.dumps(частини, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha1(сирий.encode("utf-8")).hexdigest()[:16]


def адреса(farm=None, field=None, crop=None, harvest_season=None, sowing_year=None,
           sowing_event=None, zone=None, weather_point=None, scenario=None,
           temporal_view=None, input_snapshot=None, method_version=None):
    """Адреса контексту атома · та сама тожсамість, що в `оцінювачі.адреса_контексту`,
    плюс зона й метеоточка. Поле обовʼязкове; усе інше — коли є."""
    if not field:
        raise ValueError("адреса атома без поля не існує")
    а = {"farm": farm, "field": field, "crop": crop, "harvest_season": harvest_season,
         "sowing_year": sowing_year, "sowing_event": sowing_event, "zone": zone,
         "weather_point": weather_point, "scenario": scenario, "temporal_view": temporal_view,
         "input_snapshot": input_snapshot, "method_version": method_version}
    а["key"] = _ід(*[а[k] for k in sorted(а) if k != "key"])
    return а


def атом(адреса_, родина, назва, значення, одиниця=None, метод=None, стан=None,
         origin=None, довіра=None, джерело=None, голос=None, версії=None,
         межі_значення=None, джерело_поняття=None, рівень=ПРОСТИЙ, примітка=None):
    """Факт про поле з провенансом. Невідоме значення → стан НЕВІДОМО, не 0."""
    if стан is None:
        стан = ВІДОМО if значення is not None else НЕВІДОМО
    if origin is None and стан == НЕВІДОМО:
        origin = ПРИПУЩЕННЯ
    confidence_source = "producer"
    if довіра is None and origin in ДОВІРА_ЗА_ПОХОДЖЕННЯМ:
        довіра = ДОВІРА_ЗА_ПОХОДЖЕННЯМ[origin]
        confidence_source = "derived_from_origin"
    if стан == НЕВІДОМО:
        довіра = довіра or "D"
    а = {
        "schema": "fieldfactor.atom/v1", "version": ВЕРСІЯ,
        "address": адреса_, "family": родина,
        "family_group": РОДИНИ.get(родина, {}).get("група"),
        "concept_source": джерело_поняття,
        "name": назва, "value": значення, "unit": одиниця, "method": метод,
        "state": стан, "origin": origin, "confidence": довіра,
        "confidence_source": confidence_source,
        "source": джерело,                      # id запису довідника «Джерела» або господарства
        "voice": голос or {"origin_key": None, "confirmations": []},
        "versions": dict({"input_snapshot": адреса_.get("input_snapshot"),
                          "method_version": адреса_.get("method_version"),
                          "code_commit": None, "signature": None}, **(версії or {})),
        "value_bounds": межі_значення, "depth": рівень, "note": примітка,
        **МЕЖІ,
    }
    а["id"] = _ід(адреса_["key"], родина, назва, значення, одиниця, джерело)
    перевірити_атом(а)
    return а


def перевірити_атом(а):
    бракує = []
    if not (а.get("address") or {}).get("field"):
        бракує.append("address.field")
    if а.get("family") not in РОДИНИ:
        бракує.append("family ∈ РОДИНИ")
    if not а.get("name"):
        бракує.append("name")
    if а.get("state") not in СТАНИ:
        бракує.append("state ∈ СТАНИ")
    if а.get("origin") not in ПОХОДЖЕННЯ:
        бракує.append("origin ∈ ПОХОДЖЕННЯ")
    if а.get("confidence") not in ДОВІРА:
        бракує.append("confidence ∈ A–D")
    if а.get("source") in (None, ""):
        бракує.append("source")
    if а["state"] == ВІДОМО and а.get("value") is None:
        бракує.append("value (стан KNOWN без значення)")
    if а["state"] == НЕВІДОМО and а.get("value") not in (None, ""):
        бракує.append("state UNKNOWN зі значенням — невідоме не несе числа")
    if бракує:
        raise ValueError("атом неповний: " + "; ".join(бракує))
    return True


def тлумачення(атоми, знак, умова, база, метод, довіра, джерело, тип_грошей=None,
               сума_грн_га=None, фізика_т_га=None, напрям=None, причина_відсутності=None,
               рівень=ПРОСТИЙ):
    """Прочитання атомів зі знаком. Посилається на атоми, не копіює їх."""
    т = {
        "schema": "fieldfactor.interpretation/v1", "version": ВЕРСІЯ,
        "atoms": [а["id"] if isinstance(а, dict) else str(а) for а in атоми],
        "sign": знак, "sign_label": ЗНАК_ПІДПИС.get(знак),
        "condition": умова, "comparison_base": база, "method": метод,
        "confidence": довіра, "source": джерело, "direction_key": напрям,
        "money_type": тип_грошей,
        "money_type_meaning": ГРОШІ_ПІДПИС.get(тип_грошей),
        "uah_per_ha": сума_грн_га, "t_ha": фізика_т_га,
        "why_no_number": причина_відсутності,
        "depth": рівень,
        "money_types_must_not_be_summed": True,
        "directions_must_not_be_summed": True,
        "is_a_proven_cause": False,
        **МЕЖІ,
    }
    т["id"] = _ід(т["atoms"], знак, умова, база, напрям, тип_грошей, сума_грн_га)
    перевірити_тлумачення(т)
    return т


def перевірити_тлумачення(т):
    бракує = []
    if т.get("sign") not in ЗНАКИ:
        бракує.append("sign ∈ ЗНАКИ")
    if not т.get("atoms"):
        бракує.append("atoms (тлумачення без фактів не існує)")
    if not т.get("comparison_base"):
        бракує.append("comparison_base")
    if not т.get("method"):
        бракує.append("method")
    if т.get("confidence") not in ДОВІРА:
        бракує.append("confidence ∈ A–D")
    if т.get("source") in (None, ""):
        бракує.append("source")
    if т.get("money_type") is not None and т["money_type"] not in ТИПИ_ГРОШЕЙ:
        бракує.append("money_type ∈ ТИПИ_ГРОШЕЙ")
    if т.get("uah_per_ha") is not None and т.get("money_type") is None:
        бракує.append("uah_per_ha без money_type — гроші без сенсу не показуються")
    if бракує:
        raise ValueError("тлумачення неповне: " + "; ".join(бракує))
    return True


def інсайт(адреса_, полиця, спостережене, тлумачення_, навігація, варіанти,
           економіка, простежуваність, речення, ризик=None, можливість=None,
           довіра="C", рівень=ПРОСТИЙ):
    """Decision Case за Bridge §4: адреса · спостережене · тлумачення · навігація ·
    варіанти · економіка · простежуваність. Варіанти — без наказів."""
    і = {
        "schema": "fieldfactor.insight/v1", "version": ВЕРСІЯ,
        "case_id": _ід(адреса_["key"], полиця, [т["id"] if isinstance(т, dict) else т
                                                for т in тлумачення_]),
        "grain": адреса_, "shelf": полиця,
        "observed": [а["id"] if isinstance(а, dict) else str(а) for а in спостережене],
        "interpretations": [т["id"] if isinstance(т, dict) else str(т) for т in тлумачення_],
        "navigation": dict({"direction_keys": [], "action_ids": [], "solver_owner": None},
                           **(навігація or {})),
        "options": [dict(в, is_an_executable_prescription=False,
                         is_selected_by_any_planner=False) for в in варіанти],
        "economics": dict({"money_type": None, "uah_per_ha": None, "t_ha": None,
                           "state": None}, **(економіка or {})),
        "traceability": dict({"input_snapshot": адреса_.get("input_snapshot"),
                              "method_version": адреса_.get("method_version"),
                              "code_commit": None, "sources": []},
                             **(простежуваність or {})),
        "sentence": речення, "risk": ризик, "opportunity": можливість,
        "confidence": довіра, "depth": рівень,
        "planning_readiness": ["NOT_SELECTED", "NOT_A_PRESCRIPTION"],
        **МЕЖІ,
    }
    перевірити_інсайт(і)
    return і


def перевірити_інсайт(і):
    бракує = []
    if not і.get("sentence"):
        бракує.append("sentence")
    if not і.get("interpretations"):
        бракує.append("interpretations (інсайт без тлумачення — здогад)")
    if not (і.get("grain") or {}).get("field"):
        бракує.append("grain.field")
    if not і.get("shelf"):
        бракує.append("shelf")
    if і.get("confidence") not in ДОВІРА:
        бракує.append("confidence ∈ A–D")
    е = і.get("economics") or {}
    if е.get("uah_per_ha") is not None and е.get("money_type") not in ТИПИ_ГРОШЕЙ:
        бракує.append("economics.money_type")
    for в in і.get("options") or ():
        if в.get("is_an_executable_prescription"):
            бракує.append("option is_an_executable_prescription=True — заборонено")
    if бракує:
        raise ValueError("інсайт неповний: " + "; ".join(бракує))
    return True


def специфікація():
    return {
        "schema": "fieldfactor.atoms-contract/v1", "version": ВЕРСІЯ,
        "families": {к: dict(v, сигнали=list(v["сигнали"])) for к, v in РОДИНИ.items()},
        "states": list(СТАНИ), "origins": list(ПОХОДЖЕННЯ), "confidence": list(ДОВІРА),
        "confidence_from_origin_when_producer_is_silent": dict(ДОВІРА_ЗА_ПОХОДЖЕННЯМ),
        "money_types": list(ТИПИ_ГРОШЕЙ), "money_type_meanings": dict(ГРОШІ_ПІДПИС),
        "signs": list(ЗНАКИ), "depth_levels": [ПРОСТИЙ, СКЛАДЕНИЙ, МЕХАНІЗМ],
        "atom_requires": ["address.field", "family", "name", "state", "origin",
                          "confidence", "source", "versions.input_snapshot"],
        "interpretation_requires": ["atoms", "sign", "comparison_base", "method",
                                    "confidence", "source"],
        "insight_requires": ["grain.field", "shelf", "interpretations", "sentence"],
        "unknown_is_zero": False, "atoms_are_summable": False,
        "money_types_are_summable": False, "directions_are_summable": False,
        "shelves_are_summable": False, "an_atom_is_an_interpretation": False,
        "an_interpretation_is_a_proven_cause": False,
        "an_insight_is_a_recommendation": False,
        "mechanism_depth_is_enabled": False,
        "mechanism_depth_requires": "окремий GO Власника і підпис сил (план §10, крок 10)",
    }
