# -*- coding: utf-8 -*-
"""Шість полиць · проєкція девʼяти ключів напрямів на екран 03.

Рішення Власника 20.10.2026: шість полиць, девʼять машинних ключів не
змінюються, грошей між полицями не сумувати. Карта — КАРТА_9_ДО_6.md;
правила інструментів — K64-*; правила грошей — K61-*; слоти пояснення — §7 плану.

Картка полиці на один сезон несе: стан (support · partial · unknown),
кількість записів доказу, грошові читання (кожне окремо, зі своїм сенсом),
шість слотів пояснення (незастосовний слот названий, не намальований),
інсайти, «чого бракує» та можливі інструменти — без жодного припису.
"""
from . import контракт as К
from . import інсайти as І

ПОЛИЦІ = (
    dict(ключ="ротація", підпис="Ротація та вибір культури", напрями=("rotation",), головний="rotation",
         підпелюстки=(("черговість культур", "rotation"), ("попередник", "rotation"),
                      ("повернення культури", "rotation"), ("відповідність культури полю", "rotation")),
         дії_рішення=("action.adjust_rotation", "action.place_crop"),
         дії_обмеження=("action.evaluate_reseeding",), дії_режим=(),
         власник="Rotation Solver"),
    dict(ключ="гібрид", підпис="Гібрид / сорт і норма висіву", напрями=("hybrid",), головний="hybrid",
         підпелюстки=(("гібрид / сорт", "hybrid"), ("норма висіву", "hybrid")),
         дії_рішення=("action.select_hybrid", "action.adjust_seeding_rate"),
         дії_обмеження=("action.place_crop",), дії_режим=(),
         власник="Hybrid & Rate Solver"),
    dict(ключ="сівба", підпис="Сівба та строки", напрями=("sowing", "water"), головний="sowing",
         підпелюстки=(("строк сівби", "sowing"), ("глибина й рівномірність", "sowing"),
                      ("погодне вікно", "sowing"), ("збереження вологи", "water")),
         дії_рішення=("action.adjust_sowing_date", "action.adjust_seed_placement",
                      "action.assess_establishment", "action.evaluate_reseeding"),
         дії_обмеження=("action.adjust_seeding_rate",), дії_режим=(),
         власник="сезонне планування (строк) · Hybrid & Rate Solver (норма)"),
    dict(ключ="живлення", підпис="Живлення", напрями=("nutrition", "liming", "precision"), головний="nutrition",
         підпелюстки=(("азот N", "nutrition"), ("фосфор P", "nutrition"), ("калій K", "nutrition"),
                      ("магній Mg", "nutrition"), ("сірка S", "nutrition"),
                      ("вапнування", "liming"), ("ґрунтовий аналіз і зони", "precision")),
         дії_рішення=("action.adjust_nitrogen_rate", "action.correct_phosphorus", "action.correct_potassium",
                      "action.correct_magnesium", "action.correct_sulfur", "action.liming", "action.soil_sampling"),
         дії_обмеження=(), дії_режим=("action.calibrate_application_equipment",),
         власник="Nutrition Solver · вапнування — меліораційне планування"),
    dict(ключ="захист", підпис="Захист", напрями=("protection", "precision"), головний="protection",
         підпелюстки=(("антирезистентна стратегія", "protection"), ("гербіцидна програма", "protection"),
                      ("післядія", "protection"), ("моніторинг", "protection")),
         дії_рішення=("action.adjust_protection_program", "action.rotate_moa", "action.avoid_carryover_conflict",
                      "action.evaluate_protection_efficacy", "action.scout_crop", "action.test_pest_resistance"),
         дії_обмеження=(), дії_режим=("action.calibrate_application_equipment",),
         власник="Protection Solver"),
    dict(ключ="обробіток", підпис="Обробіток і трафік", напрями=("tillage", "water"), головний="tillage",
         підпелюстки=(("система обробітку", "tillage"), ("контроль трафіку", "tillage"),
                      ("водовідведення", "water"), ("рештки", "tillage")),
         дії_рішення=("action.adjust_tillage_system", "action.residue_management", "action.manage_field_traffic",
                      "action.relieve_verified_compaction", "action.remediate_surface_crust",
                      "action.assess_soil_structure"),
         дії_обмеження=(), дії_режим=(),
         власник="Tillage Solver"),
)
ЗА_КЛЮЧЕМ = {п["ключ"]: п for п in ПОЛИЦІ}

# Вода й точність — обмеження й режим виконання: їхні гроші не є грошима полиці (K65-4, K68-8).
КЛЮЧІ_БЕЗ_ВЛАСНИХ_ГРОШЕЙ = ("water", "precision")
ЧОМУ_БЕЗ_ГРОШЕЙ = {
    "water": "вода — обмеження, яке читають усі полиці; дощ не можна внести, тому власної гривні тут немає (DEC-033)",
    "precision": "точне управління — спосіб виконання тих самих дій; його умовна гривня належить дії, яку виконують (K68-8)",
}

# Назви 28 канонічних дій мовою агронома живуть у бекенді (K64-8).
НАЗВИ_ДІЙ = {
    "action.adjust_nitrogen_rate": "Скоригувати норму азоту",
    "action.adjust_protection_program": "Змінити програму захисту",
    "action.adjust_rotation": "Змінити черговість культур",
    "action.adjust_seed_placement": "Змінити глибину й розміщення насіння",
    "action.adjust_seeding_rate": "Змінити норму висіву",
    "action.adjust_sowing_date": "Змінити строк сівби",
    "action.adjust_tillage_system": "Змінити систему обробітку",
    "action.assess_establishment": "Оцінити сходи й густоту стояння",
    "action.assess_soil_structure": "Оцінити структуру ґрунту",
    "action.avoid_carryover_conflict": "Уникнути конфлікту післядії гербіцидів",
    "action.calibrate_application_equipment": "Відкалібрувати техніку внесення",
    "action.correct_magnesium": "Скоригувати магній",
    "action.correct_phosphorus": "Скоригувати фосфор",
    "action.correct_potassium": "Скоригувати калій",
    "action.correct_sulfur": "Скоригувати сірку",
    "action.evaluate_protection_efficacy": "Оцінити ефективність захисту",
    "action.evaluate_reseeding": "Оцінити доцільність пересіву",
    "action.liming": "Провести вапнування",
    "action.manage_field_traffic": "Керувати проходами техніки",
    "action.place_crop": "Розмістити культуру на полі",
    "action.relieve_verified_compaction": "Розущільнити підтверджене ущільнення",
    "action.remediate_surface_crust": "Зруйнувати поверхневу кірку",
    "action.residue_management": "Керувати пожнивними рештками",
    "action.rotate_moa": "Чергувати механізми дії препаратів",
    "action.scout_crop": "Провести скаутинг посіву",
    "action.select_hybrid": "Обрати гібрид / сорт",
    "action.soil_sampling": "Відібрати проби ґрунту",
    "action.test_pest_resistance": "Перевірити резистентність шкідливих організмів",
}
РОЛЬ_ПІДПИС = {"CORRECT": "коригувати після перевірки", "CANDIDATE": "кандидат для перевірки",
               "OBSERVE": "спостерігати / уточнити", "MAINTAIN": "підтримати поточну практику",
               "ADAPT": "адаптувати", "DECISION": "тут ухвалюється рішення",
               "CONSTRAINT": "обмеження для рішення", "SPATIAL_EXECUTION": "спосіб виконання"}
ОЦІНКА_ПІДПИС = {"FAVORABLE": "сприятливо", "LIMITING": "обмежує",
                 "NEUTRAL_OR_NO_MATERIAL_EFFECT_ESTABLISHED": "суттєвого ефекту не встановлено",
                 "UNKNOWN": "не встановлено", "NOT_APPLICABLE": "не застосовно"}
SUPPORT, PARTIAL, UNKNOWN = "support", "partial", "unknown"

# Причини ефектів → напрям, якому належить гроші сезону (K61-4: один власник).
ПРИЧИНА_ДО_НАПРЯМУ = (
    ("soil_acidity", "liming"), ("water_stress", "water"), ("nutrient_supply", "nutrition"),
    ("_limitation", "nutrition"), ("rotation", "rotation"), ("tillage", "tillage"),
    ("herbicide", "protection"), ("disease", "protection"), ("insect", "protection"),
    ("weed", "protection"), ("resistance", "protection"), ("seedbed", "sowing"),
    ("cold_emergence", "sowing"), ("hypoxia", "water"),
)


def _усі_дії(п):
    return tuple(п["дії_рішення"]) + tuple(п["дії_обмеження"]) + tuple(п["дії_режим"])


def карта_дій():
    """{action_id: {"рішення": полиця, "обмеження": [...], "режим": [...]}}."""
    к = {}
    for п in ПОЛИЦІ:
        for а in п["дії_рішення"]:
            к.setdefault(а, {"рішення": None, "обмеження": [], "режим": []})
            if к[а]["рішення"] is not None:
                raise ValueError("дія %s має двох власників рішення: %s і %s" % (а, к[а]["рішення"], п["ключ"]))
            к[а]["рішення"] = п["ключ"]
        for а in п["дії_обмеження"]:
            к.setdefault(а, {"рішення": None, "обмеження": [], "режим": []})["обмеження"].append(п["ключ"])
        for а in п["дії_режим"]:
            к.setdefault(а, {"рішення": None, "обмеження": [], "режим": []})["режим"].append(п["ключ"])
    return к


def _лейбл(напрям):
    return ОЦІНКА_ПІДПИС.get(str(напрям), str(напрям or "не встановлено"))


def _кількість_доказів(н):
    return sum(len(н.get(к) or []) for к in ("positive_evidence", "negative_evidence", "neutral_evidence"))


def _стан_полиці(п, напрями_сезону, тлумачення_полиці=()):
    """support · partial · unknown — із головного ключа, чесно.

    `support` — є оцінка й хоч один підтверджений доказ (+ або −, або
    встановлений нуль); `partial` — оцінка є, але доказ лише «невідомо»
    або є тільки читання без знака; `unknown` — не оцінено. Присуд «не
    встановлено» головного напряму з числовими читаннями підпелюсток (D2
    дає числа при UNKNOWN напряму) — це partial, не unknown: число є.
    """
    г = напрями_сезону.get(п["головний"]) or {}
    оц = г.get("evaluation_state")
    напр = g_dir(г)
    докази = _кількість_доказів(г)
    невідомі = len(г.get("unknown_evidence") or [])
    з_числом = any(т.get("uah_per_ha") is not None or т.get("t_ha") is not None for т in тлумачення_полиці)
    if not г or оц in (None, "NOT_EVALUATED_REQUIRED_INPUT_MISSING", "NOT_APPLICABLE"):
        return UNKNOWN
    if напр in (None, "UNKNOWN", "NOT_APPLICABLE"):
        return PARTIAL if з_числом else UNKNOWN
    if оц == "EVALUATED" and докази > 0:
        return SUPPORT
    if докази == 0 and (невідомі > 0 or з_числом):
        return PARTIAL
    return PARTIAL if оц else UNKNOWN


def g_dir(г):
    return г.get("assessment_direction")


def _гроші_полиці(п, с, тлумачення):
    """Грошові читання полиці на сезон · кожне окремо, нічого не сумується."""
    читання = []
    for т in тлумачення:
        if not т.get("money_type"):
            continue
        ключ = т.get("direction_key")
        if ключ == "__season__":
            continue
        if ключ in КЛЮЧІ_БЕЗ_ВЛАСНИХ_ГРОШЕЙ or ключ not in п["напрями"]:
            continue
        грн = т.get("uah_per_ha")
        тон = т.get("t_ha")
        стан = ("NUMBER" if грн not in (None, 0) else "LEGITIMATE_ZERO" if грн == 0
                else "PHYSICAL_ONLY" if тон is not None else "ABSENT_WITH_REASON")
        читання.append({
            "direction_key": ключ, "money_type": т["money_type"],
            "money_type_label": К.ГРОШІ_КОРОТКО.get(т["money_type"]),
            "money_type_meaning": т.get("money_type_meaning"),
            "sign": т["sign"], "sign_label": т["sign_label"],
            "uah_per_ha": грн, "t_ha": тон, "state": стан,
            "why_no_number": т.get("why_no_number"), "condition": т.get("condition"),
            "comparison_base": т.get("comparison_base"), "confidence": т.get("confidence"),
            "source": т.get("source"), "interpretation_id": т["id"],
        })
    for ключ in п["напрями"]:
        if ключ in КЛЮЧІ_БЕЗ_ВЛАСНИХ_ГРОШЕЙ:
            читання.append({"direction_key": ключ, "money_type": None, "state": "NOT_A_MONEY_OWNER",
                            "why_no_number": ЧОМУ_БЕЗ_ГРОШЕЙ[ключ], "uah_per_ha": None, "t_ha": None,
                            "sign": None, "sign_label": None})
    return {"readings": читання,
            "readings_with_a_number": sum(1 for ч in читання if ч["state"] in ("NUMBER", "LEGITIMATE_ZERO")),
            "readings_absent": sum(1 for ч in читання if ч["state"] == "ABSENT_WITH_REASON"),
            "by_money_type": {т: sum(1 for ч in читання if ч.get("money_type") == т) for т in К.ТИПИ_ГРОШЕЙ
                              if any(ч.get("money_type") == т for ч in читання)},
            "no_total_is_computed": True, "money_types_must_not_be_summed": True,
            "directions_must_not_be_summed": True}


def _рядок_спостереження(спост):
    from . import мова as М
    що = str(М.укр(спост.get("what")) or "").strip()
    частини = []
    for к, v in спост.items():
        if к in ("what", "origin_type", "sources", "journal_present") or v in (None, "", [], {}):
            continue
        if isinstance(v, dict):
            v = ", ".join("%s %s" % (кк, вв) for кк, вв in v.items() if вв is not None)[:120]
        elif isinstance(v, list):
            v = ", ".join(str(x) for x in v[:6])[:120]
        частини.append("%s: %s" % (к, v))
        if len(частини) >= 4:
            break
    return (що + (" — " if що and частини else "") + "; ".join(частини))[:260]


def _пояснення(п, payload, с, напрями_сезону, тлумачення, атоми_сезону):
    """Шість слотів в одному порядку читання; незастосовний слот названий із причиною."""
    головні = [напрями_сезону[к] for к in п["напрями"] if к in напрями_сезону]
    зробили = []
    проти = []
    for н in головні:
        for спост in н.get("observations") or []:
            if isinstance(спост, dict):
                зробили.append(_рядок_спостереження(спост))
        for список in ("positive_evidence", "negative_evidence", "neutral_evidence"):
            for д in н.get(список) or []:
                if isinstance(д, dict) and д.get("threshold") is not None:
                    проти.append("%s: виміряно %s проти порогу %s (%s)" % (
                        д.get("element") or д.get("indicator") or д.get("what"), д.get("measured"),
                        д.get("threshold"), д.get("threshold_authority") or "авторитет"))
    for т in тлумачення:
        if т.get("direction_key") in п["напрями"] and т.get("comparison_base") and т.get("money_type"):
            проти.append(т["comparison_base"])
    проти = list(dict.fromkeys(п_ for п_ in проти if п_))[:8]
    зн = с.get("signed_yield") or {}
    орієнтир = ["еталон урожайності: %s · знімок %s" % (
        зн.get("reference_class") or "не встановлено",
        (зн.get("reference_snapshot") or {}).get("accepted_snapshot_id") or payload.get("data_snapshot_id") or "—")]
    for н in головні:
        if н.get("method_version") or н.get("source_version"):
            орієнтир.append("%s: метод %s · джерело %s" % (н["direction_key"], н.get("method_version") or "—",
                                                            н.get("source_version") or "—"))
    по_роках = []
    for с2 in payload.get("seasons") or []:
        г = next((н for н in с2.get("directions") or [] if н.get("direction_key") == п["головний"]), None)
        if г is None:
            continue
        грн_читань = sum(1 for т in тлумачення_сезону(payload, с2, тлумачення) if т.get("direction_key") in п["напрями"]
                         and т.get("money_type") and т.get("uah_per_ha") is not None)
        по_роках.append({"season": с2.get("season"), "crop": с2.get("crop"),
                         "assessment": _лейбл(г.get("assessment_direction")),
                         "evidence_count": _кількість_доказів(г), "money_readings_with_a_number": грн_читань,
                         "is_selected": с2.get("season") == с.get("season") and с2.get("crop") == с.get("crop")})
    інші = []
    if п["головний"] == "hybrid":
        for т in тлумачення:
            if т.get("direction_key") == "hybrid" and "власні поля" in str(т.get("comparison_base")):
                інші.append("%s · %s" % (т.get("condition"), т.get("sign_label")))
    if п["головний"] == "sowing":
        ka = (напрями_сезону.get("sowing") or {}).get("component_assessments") or {}
        for назва, кл in ((ka.get("d2_client_projection") or {}).get("cells") or {}).items():
            if isinstance(кл, dict) and кл.get("evidence_origin") == "LOCAL":
                інші.append("клітина %s: подій %s · незалежних полів %s · %s" % (
                    назва, кл.get("candidate_events"), кл.get("independent_fields"),
                    кл.get("headline") or кл.get("state")))
    погода = [а for а in атоми_сезону if а["family"] == "погода" and а["state"] == К.ВІДОМО]
    погода_рядки = ["%s: %s %s" % (а["name"], а["value"], а.get("unit") or "") for а in погода[:8]]
    j = (((напрями_сезону.get("sowing") or {}).get("component_assessments") or {}).get("d2_client_projection") or {}).get("J") or {}
    if j.get("weather_context_state"):
        погода_рядки.append("погодний контекст вікна сівби: %s" % j["weather_context_state"])

    def слот(ключ, підпис, рядки, чому_ні):
        є = bool(рядки)
        return {"key": ключ, "label": підпис, "applies": є, "lines": рядки if є else [],
                "why_not": None if є else чому_ні, "is_drawn_when_empty": False}
    return [
        слот("what_was_done", "Що зробили", list(dict.fromkeys(зробили))[:10],
             "записів практики за цим напрямом у сезоні немає"),
        слот("against_what", "Проти чого порівнюємо", проти,
             "жодного порогу чи бази порівняння для цього напряму не встановлено"),
        слот("reference", "Що визначає орієнтир", орієнтир, "орієнтир не названий"),
        слот("by_year", "По роках", по_роках, "інших сезонів цієї культури немає"),
        слот("peer_fields", "Інші поля", інші[:8],
             "порівняння з іншими полями є лише в нормі висіву й строку сівби"
             if п["головний"] not in ("hybrid", "sowing") else "зіставних полів для цього сезону не знайдено"),
        слот("weather", "Що ще впливало · погода", погода_рядки, "погодних атомів для цього сезону немає"),
    ]


def тлумачення_сезону(payload, с, усі):
    ключ_сезону = (с.get("season"), с.get("crop"))
    # тлумачення посилаються на атоми; адресу сезону несе атом — тут фільтруємо за
    # полями season/crop, які збирач кладе в адресу першого атома тлумачення
    return [т for т in усі if т.get("_season_key") == ключ_сезону]


def _розкласти_за_сезонами(зібране):
    """Додає тлумаченням ключ сезону з адреси їхнього першого атома."""
    за_ід = {а["id"]: а for а in зібране["atoms"]}
    for т in зібране["interpretations"]:
        а = за_ід.get((т.get("atoms") or [None])[0])
        адр = (а or {}).get("address") or {}
        т["_season_key"] = (адр.get("harvest_season"), адр.get("crop"))
    return за_ід


def _бракує(п, напрями_сезону):
    from app.core.напрями import причини as П
    from . import мова as М
    from .збирач import НАЗВА_ВХОДУ
    рядки = []
    for к in п["напрями"]:
        н = напрями_сезону.get(к) or {}
        підписи = н.get("missing_input_labels") or []
        for i, код in enumerate(н.get("missing_inputs") or []):
            підпис = (підписи[i] if i < len(підписи) else
                      П.ВХОДИ.get(str(код)) or НАЗВА_ВХОДУ.get(str(код), (None, None))[1] or str(код))
            рядки.append({"direction_key": к, "kind": П.БРАКУЄ_ДАНИХ, "code": str(код),
                          "label": підпис,
                          "what_to_do": н.get("what_to_do") or "Заповнити запис у формі прийому даних."})
        for пр in н.get("missing_model_reasons") or []:
            if not isinstance(пр, dict):
                continue
            код = str(пр.get("reason") or "")
            рядки.append({"direction_key": к, "kind": П.клас(код) if код else П.НЕВІДОМО, "code": код,
                          "label": str(М.укр(пр.get("what_is_missing")) or М.укр(код))[:200],
                          "reason_label": М.укр(код) if код else None,
                          "consequence": str(М.укр_рядок(пр.get("consequence") or ""))[:240],
                          "what_to_do": П.ЩО_РОБИТИ.get(П.клас(код)) if код else None})
    return рядки


# Дії, які належать Плануванню й не виходять на екран 03 (контракт D2:
# строк сівби не пропонується як інструмент чи варіант — лише вікно й факт).
ЛИШЕ_ПЛАНУВАННЯ = frozenset({"action.adjust_sowing_date"})


def _інструменти(п, напрями_сезону):
    from app.core import canonical_registry as КР
    карта = карта_дій()
    ролі_з_напрямів = {}
    for к in п["напрями"]:
        for д in (напрями_сезону.get(к) or {}).get("possible_actions") or []:
            if isinstance(д, dict) and д.get("action_id"):
                ролі_з_напрямів.setdefault(д["action_id"], d_role(д, к))
    рядки = []
    for роль_полиці, список in (("DECISION", п["дії_рішення"]), ("CONSTRAINT", п["дії_обмеження"]),
                                ("SPATIAL_EXECUTION", п["дії_режим"])):
        for а in список:
            if а in ЛИШЕ_ПЛАНУВАННЯ:
                continue
            сутність = КР.find_entity(а)
            життєвий = getattr(сутність, "lifecycle_state", None) if сутність else None
            з_напряму = ролі_з_напрямів.get(а) or {}
            інші = [k for k, v in карта.items() if k == а] and карта[а]
            де_ще = sorted(set((інші["обмеження"] + інші["режим"] + ([інші["рішення"]] if інші["рішення"] else []))
                               ) - {п["ключ"]})
            рядки.append({
                "action_id": а, "display_name": НАЗВИ_ДІЙ.get(а, "Інструмент не названий"),
                "shelf_role": роль_полиці, "shelf_role_label": РОЛЬ_ПІДПИС[роль_полиці],
                "decision_owner": карта[а]["рішення"], "solver_owner": п["власник"] if роль_полиці == "DECISION" else
                ЗА_КЛЮЧЕМ[карта[а]["рішення"]]["власник"] if карта[а]["рішення"] else None,
                "role_in_this_season": з_напряму.get("role"), "role_label": РОЛЬ_ПІДПИС.get(з_напряму.get("role"), з_напряму.get("role")),
                "why": з_напряму.get("why"), "conditions": з_напряму.get("conditions"),
                "named_by_the_evaluator_this_season": bool(з_напряму),
                "lifecycle_state": життєвий, "catalog_identity_is_approved": сутність is not None,
                "is_register_only": життєвий == "REGISTER_ONLY",
                "runtime_readiness": "NOT_VERIFIED_FOR_THIS_FIELD",
                "readiness_is_verified_for_this_field": False,
                "is_an_executable_prescription": False, "is_a_confirmed_recommendation": False,
                "visible_in_other_shelves": де_ще, "repeated_visibility_creates_a_second_action": False,
            })
    return рядки


def d_role(д, к):
    return {"role": д.get("role"), "why": д.get("why"), "conditions": д.get("conditions"), "direction_key": к}


def _атом(атоми, назва):
    """Значення першого атома з такою назвою або None (невідоме — не нуль)."""
    return next((а.get("value") for а in атоми if а.get("name") == назва), None)


def _зони_ґрунту(атоми_ґрунту):
    """Зонові виміри ґрунту (атоми без сезону) → рядок на зону: pH, P, K, дата."""
    зони = {}
    for а in атоми_ґрунту:
        адр = а.get("address") or {}
        р = зони.setdefault(адр.get("zone"), {"zone": адр.get("zone"),
                                              "sampled": str(адр.get("temporal_view") or "").replace("дата відбору ", "")})
        for ключ, назва in (("pH_KCl", "ph"), ("P_Bray_норм", "p"), ("K", "k")):
            if а.get("name") == "measured · %s" % ключ:
                р[назва] = а.get("value")
        # Фосфор за Olsen — число Olsen і свій метод: до Bray не зводиться (слово Власника 29.10.2026).
        if а.get("name") == "measured · P_Olsen" and а.get("value") is not None:
            р.setdefault("p", а.get("value"))
            р["p_method"] = "Olsen"
        if а.get("name") == "рівень · P":
            р["p_level"] = а.get("value")
    return [зони[к] for к in sorted(зони, key=str)]


def _візуал(п, напрями_сезону, тл, атоми=(), атоми_ґрунту=()):
    """Свій вид полиці (план §7; план робочого фактора, C5/F2) — лише з наявних даних.

    Гібрид / норма: стан 2×2 D1 (норма й гібрид × минуле й майбутнє).
    Сівба: дата сівби проти вікна D2 (і погодна сприятливість для сої).
    Ротація: культура сезону й попередники. Живлення: внесено кг/га за
    елементами й виміри ґрунту. Захист: обробки за класами й механізми дії.
    Обробіток: записані операції. Нічого не рахує: бере вже пораховані
    тлумачення, присуд вікна й атоми сезону; порожнє лишається порожнім.
    """
    атоми = [а for а in атоми if not (а.get("address") or {}).get("zone")]
    if п["головний"] == "rotation":
        культура, попередники = _атом(атоми, "crop"), _атом(атоми, "predecessors_most_recent_first")
        if not культура and not попередники:
            return None
        return {"kind": "rotation_seq", "crop": культура, "predecessors": list(попередники or []),
                "consecutive_years": _атом(атоми, "indicator.consecutive_crop_years")}
    if п["головний"] == "nutrition":
        внесено = [{"element": е, "kg_ha": _атом(атоми, "applied_kg_per_ha · %s" % е)}
                   for е in ("N", "P2O5", "K2O", "Mg", "S")]
        виміряно = [{"key": к, "label": л, "value": _атом(атоми, "measured · %s" % к)}
                    for к, л in (("pH_KCl", "pH KCl"), ("P_Bray", "P, мг/кг"), ("K", "K, мг/кг"),
                                 ("Mg", "Mg, мг/кг"), ("S", "S, мг/кг"), ("organic_matter", "гумус, %"))]
        if all(в["kg_ha"] is None for в in внесено) and all(в["value"] is None for в in виміряно) and not атоми_ґрунту:
            return None
        return {"kind": "nutrient_bars", "applied": внесено, "measured": [в for в in виміряно if в["value"] is not None],
                "measured_zones": _атом(атоми, "measured_soil_zones"), "unknown_is_not_zero": True,
                # Зонові виміри — за датою відбору, не за сезоном (атоми ґрунту, F3).
                "zones": _зони_ґрунту(атоми_ґрунту)}
    if п["головний"] == "protection":
        обробок = _атом(атоми, "pesticide_events")
        if обробок is None:
            return None
        класи = {а["name"].split(" · ", 1)[1]: а.get("value") for а in атоми
                 if str(а.get("name") or "").startswith("events_by_class · ")}
        return {"kind": "protection_events", "events": обробок, "by_class": класи,
                "modes_of_action": list(_атом(атоми, "distinct_modes_of_action") or [])}
    if п["головний"] == "tillage":
        операції = _атом(атоми, "operations")
        if not операції:
            return None
        return {"kind": "tillage_ops", "operations": list(операції),
                "seasons_with_record": _атом(атоми, "seasons_with_a_tillage_record_up_to_this_season")}
    if п["головний"] == "hybrid":
        рядки = []
        for складова, підпис in (("норма висіву", "Норма висіву"), ("гібрид / сорт", "Гібрид / сорт")):
            клітини = []
            for полюс in ("минуле", "майбутнє"):
                відповідні = [т for т in тл if т.get("direction_key") == "hybrid"
                              and str(т.get("condition") or "").startswith(складова)
                              and ("читання %s" % полюс) in str(т.get("condition") or "")]
                з_числом = next((т for т in відповідні if т.get("uah_per_ha") is not None or т.get("t_ha") is not None), None)
                т = з_числом or (відповідні[0] if відповідні else None)
                клітини.append({"pole": полюс,
                                "uah_per_ha": (т or {}).get("uah_per_ha"), "t_ha": (т or {}).get("t_ha"),
                                "sign": (т or {}).get("sign"),
                                "state": "NUMBER" if з_числом else "NO_NUMBER" if т else "NO_READING",
                                "why_no_number": (т or {}).get("why_no_number") if not з_числом else None})
            рядки.append({"label": підпис, "cells": клітини})
        return {"kind": "d1_grid", "rows": рядки, "readings_are_not_summed": True}
    if п["головний"] == "sowing":
        ka = (напрями_сезону.get("sowing") or {}).get("component_assessments") or {}
        проєкція = ka.get("d2_client_projection") or {}
        j = проєкція.get("J") or {}
        вікно = [j.get(к) for к in ("assessed_acceptable_from", "assessed_core_from",
                                    "assessed_core_to", "assessed_acceptable_to")]
        return {"kind": "d2_window",
                "window": вікно if all(вікно) else None,
                "factual": (проєкція.get("sowing_date") or {}).get("factual_single_day"),
                "class": j.get("class"),
                "soy_weather_favourable_from": j.get("soy_weather_favourable_from"),
                "soy_cold_risk": j.get("soy_cold_risk")}
    return None


def картка(п, payload, с, зібране, за_ід):
    напрями_сезону = {н.get("direction_key"): н for н in с.get("directions") or []}
    тл = тлумачення_сезону(payload, с, зібране["interpretations"])
    атоми_сезону = [а for а in зібране["atoms"]
                    if (а["address"].get("harvest_season"), а["address"].get("crop")) == (с.get("season"), с.get("crop"))]
    свої_тл = [т for т in тл if т.get("direction_key") in п["напрями"]]
    стан = _стан_полиці(п, напрями_сезону, свої_тл)
    головний = напрями_сезону.get(п["головний"]) or {}
    гроші = _гроші_полиці(п, с, тл)
    бракує = _бракує(п, напрями_сезону)
    інстр = _інструменти(п, напрями_сезону)
    адр = К.адреса(farm=payload.get("farm"), field=payload.get("canonical_field_id"), crop=с.get("crop"),
                   harvest_season=с.get("season"), input_snapshot=payload.get("data_snapshot_id"),
                   method_version=payload.get("version"))
    інс = І.інсайти_полиці(адр, п, [т for т in тл if т.get("direction_key") in п["напрями"]],
                           бракує, інстр, за_ід)
    підсумок = ((payload.get("petal_field_summary") or {}).get(п["головний"]) or {})
    return {
        "shelf_key": п["ключ"], "label": п["підпис"], "direction_keys": list(п["напрями"]),
        "main_direction_key": п["головний"],
        "sub_petals": [{"label": l, "direction_key": k} for l, k in п["підпелюстки"]],
        "status": стан, "assessment": головний.get("assessment_direction"),
        "assessment_label": _лейбл(головний.get("assessment_direction")),
        "evaluation_state": головний.get("evaluation_state"),
        "evidence_count": sum(_кількість_доказів(напрями_сезону.get(к) or {}) for к in п["напрями"]),
        "evidence_count_by_key": {к: _кількість_доказів(напрями_сезону.get(к) or {}) for к in п["напрями"]},
        "evidence_count_is_not_money": True,
        "headline": підсумок.get("sentence") or І.заголовок_полиці(п, головний, гроші),
        "money": гроші,
        "explanation": _пояснення(п, payload, с, напрями_сезону, тл, атоми_сезону),
        "visual": _візуал(п, напрями_сезону, свої_тл, атоми_сезону,
                          [а for а in зібране["atoms"] if (а.get("address") or {}).get("zone")
                           and а.get("family") in ("хімія", "склад")]),
        "insights": інс,
        "missing": бракує,
        "instruments": інстр,
        "atom_count": len(атоми_сезону), "interpretation_count": len([т for т in тл if т.get("direction_key") in п["напрями"]]),
        "money_is_never_summed_across_shelves": True,
    }


def проєкція(payload, зібране):
    """Шість карток на кожен сезон payload + зведення по полю."""
    за_ід = _розкласти_за_сезонами(зібране)
    за_сезоном = {}
    for с in payload.get("seasons") or []:
        за_сезоном["%s|%s" % (с.get("season"), с.get("crop"))] = [картка(п, payload, с, зібране, за_ід) for п in ПОЛИЦІ]
    поле = []
    for п in ПОЛИЦІ:
        стани = {}
        for ключ_с, картки in за_сезоном.items():
            к = next(x for x in картки if x["shelf_key"] == п["ключ"])
            стани[к["status"]] = стани.get(к["status"], 0) + 1
        поле.append({"shelf_key": п["ключ"], "label": п["підпис"], "direction_keys": list(п["напрями"]),
                     "status_by_season": стани,
                     "status": SUPPORT if стани.get(SUPPORT) else PARTIAL if стани.get(PARTIAL) else UNKNOWN,
                     "seasons": len(за_сезоном)})
    for т in зібране["interpretations"]:
        т.pop("_season_key", None)
    return {"schema": "fieldfactor.six-shelves/v1", "version": К.ВЕРСІЯ,
            "shelf_order": [п["ключ"] for п in ПОЛИЦІ],
            "shelves_by_season": за_сезоном, "field_shelves": поле,
            # Карта дій для екрана 03 — без дій Планування (контракт D2);
            # лічба канонічних дій лишається повною, з позначкою, скільки приховано.
            "action_map": {к: в for к, в in карта_дій().items() if к not in ЛИШЕ_ПЛАНУВАННЯ},
            "canonical_action_count": len(карта_дій()),
            "planning_only_actions_hidden": len(ЛИШЕ_ПЛАНУВАННЯ),
            "no_total_across_shelves": True, "shelves_are_summable": False,
            "nine_direction_keys_unchanged": True}


def специфікація():
    карта = карта_дій()
    return {"schema": "fieldfactor.six-shelves/v1", "version": К.ВЕРСІЯ,
            "shelves": [{"key": п["ключ"], "label": п["підпис"], "direction_keys": list(п["напрями"]),
                         "main": п["головний"], "decision_actions": list(п["дії_рішення"]),
                         "constraint_actions": list(п["дії_обмеження"]), "mode_actions": list(п["дії_режим"]),
                         "owner": п["власник"]} for п in ПОЛИЦІ],
            "canonical_actions_placed": sorted(карта), "canonical_action_count": len(карта),
            "every_action_has_exactly_one_decision_owner": all(v["рішення"] for v in карта.values()
                                                               if not v["режим"] or v["рішення"]),
            "actions_without_a_decision_owner_are_execution_modes": sorted(
                a for a, v in карта.items() if v["рішення"] is None),
            "keys_without_own_money": list(КЛЮЧІ_БЕЗ_ВЛАСНИХ_ГРОШЕЙ),
            "action_display_names_live_in_the_backend": True,
            "money_is_summed_across_shelves": False, "statuses": [SUPPORT, PARTIAL, UNKNOWN]}
