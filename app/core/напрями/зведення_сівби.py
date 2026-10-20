# -*- coding: utf-8 -*-
"""D2 · СЕРВЕРНЕ ЗВЕДЕННЯ ПЕЛЮСТКИ СІВБИ · уся послідовність в одному місці.

    актуальна подія → перевірені факти → погодний контекст →
    кандидати-аналоги → стан профілів → J і чотири доказові клітини →
    публічна аналітична проєкція

НАВІЩО ОКРЕМИЙ МОДУЛЬ. Кожна ланка вже існувала окремо й мала власну
названу відмову. Але «модуль проєкції існує» ще не означає, що пелюстка
її віддає: доки послідовність не зібрана в одному місці й не підключена
до серверного потоку, клієнт бачить або старий вихід, або нічого.

ГОЛОВНЕ ПРАВИЛО ЦЬОГО МОДУЛЯ. Без погоджених чисел результат НЕ
згортається в одне «не оцінено». Кожна клітина несе впорядкований
перелік `blockers` — усе, що САМЕ зараз стоїть на дорозі: і структурне
блокування профілю, і брак придатної дати, і односторонній пул, і
неповний погодний контекст, і закриті цінові ворота. Коли відомо, чого
бракує, це називають.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ. Не рахує ваг, порогів і причинності. Не
активує профілів. Не торкається клієнтських файлів візуалу. Не віддає
внутрішнього блоку назовні: публічним є лише те, що пройшло
`проєкція_сівби`.
"""
from app.core.напрями import аналоги_сівби as АН
from app.core.напрями import гроші_сівби as ГС
from app.core.напрями import подія_сівби as ПСВ
from app.core.напрями import погода_сівби as ПОГ
from app.core.напрями import присуд_сівби as ПРС
from app.core.напрями import проєкція_сівби as ПРО
from app.core.напрями import профіль_сівби as ПРОФ
from app.core.напрями import контраст_сівби as КС
from app.core.напрями.розрахунок_сівби import Evaluator
from datetime import date, timedelta
import copy
from . import локальна_сівба as ЛС

ВЕРСІЯ = "d2-sowing-assembly/v1.0"

# ОГОЛОШЕНИЙ перелік потрібних показників добового ряду. Це заява про те,
# що D2 читає, а не поріг: порожній перелік робив би «повноту» порожньою
# умовою, і рік без жодного показника виглядав би готовим.
ПОКАЗНИКИ = ("temperature_2m_mean (°C)", "temperature_2m_min (°C)",
             "precipitation_sum (mm)")

# Коди блокувань · рівно ті, що мають фразу в словнику проєкції.
НЕ_ПОГОДЖЕНО = "PROFILE_PATHWAY_NOT_APPROVED"
БЕЗ_ДАТИ = "NO_FACTUAL_SOWING_DATE"
ІНТЕРВАЛ = "RECORD_IS_AN_INTERVAL_NOT_A_DAY"
ПОХОДЖЕННЯ = "PROVENANCE_NOT_ADMITTED"
ПОГОДА_НЕПОВНА = "WEATHER_CONTEXT_IS_INCOMPLETE"
ГОРИЗОНТ = "WORKING_HORIZON_IS_NOT_CHOSEN"
БЕЗ_КАНДИДАТІВ = "NO_CANDIDATES"
ОДНОБІЧНИЙ = "NO_SECOND_ARM_IN_THE_SAME_SEASON"
ЗОВНІШНІЙ_ПЛЮС = "EXTERNAL_HISTORICAL_PLUS_IS_NOT_ALLOWED_IN_V1"
ЦІНА_ЗАКРИТА = "PRICE_GATE_IS_CLOSED"
ЦІНА_ЧУЖОЇ = "PRICE_GATE_IS_FOR_ANOTHER_CROP"
БЕЗ_ПАРАМЕТРІВ = "PROFILE_PARAMETER_IS_NOT_DECLARED"
БЕЗ_БАЗИ_F = "FUTURE_BASE_IS_NOT_DECLARED"
БЕЗ_КРИВОЇ = "NO_SOURCED_RESPONSE_CURVE"
БЕЗ_ЗВЯЗКУ = "CONTRAST_EVALUATOR_NOT_CONNECTED"
БЕЗ_ДИЗАЙНУ = "LOCAL_CONTRAST_DESIGN_NOT_VALIDATED"
БЕЗ_ПОЛІТИК = "FUTURE_POLICIES_NOT_DECLARED"


def _дата_блокери(подія):
    """Чому немає придатного одного дня · саме з перевіреного контексту."""
    п = подія or {}
    if п.get("factual_single_day"):
        return []
    вхід = п.get("window_comparison_input") or {}
    стан = вхід.get("state") or ""
    якщо = [БЕЗ_ДАТИ]
    if п.get("factual_interval") or "INTERVAL" in стан:
        якщо.append(ІНТЕРВАЛ)
    причина = п.get("no_factual_date_reason") or ""
    if "PROVENANCE" in str(причина):
        якщо.append(ПОХОДЖЕННЯ)
    return якщо


def _погодні_блокери(звʼязок, погодний):
    якщо = []
    стан = (звʼязок or {}).get("state")
    if стан == ПОГ.БЕЗ_МЕТЕОТОЧКИ:
        якщо.append(ПОГ.БЕЗ_МЕТЕОТОЧКИ)
    elif стан == ПОГ.ТОЧКА_БЕЗ_РЯДУ:
        якщо.append(ПОГ.ТОЧКА_БЕЗ_РЯДУ)
    придатні = ((погодний or {}).get("admissible_years") or {}).get("years")
    if not придатні:
        якщо.append(ПОГОДА_НЕПОВНА)
    якщо.append(ГОРИЗОНТ)
    return якщо


def цінові_блокери(ворота_ціни, грошова_оцінка):
    """Чому гривні немає · саме з воріт ціни й грошового адаптера.

    Адаптер уже розрізняє закриті ворота й ворота ЧУЖОЇ культури;
    тут його присуд читається, а не перераховується вдруге.
    """
    в = ворота_ціни if isinstance(ворота_ціни, dict) else {}
    стан = (грошова_оцінка or {}).get("state")
    if стан == ГС.ЦІНА_ІНШОЇ_КУЛЬТУРИ:
        return [ЦІНА_ЧУЖОЇ]
    return [] if в.get("eligible") else [ЦІНА_ЗАКРИТА]


def _пулові_блокери(пул):
    баланс = (пул or {}).get("balance") or {}
    if not баланс.get("candidates"):
        return [БЕЗ_КАНДИДАТІВ]
    if not баланс.get("both_arms_present"):
        return [ОДНОБІЧНИЙ]
    return []


def _база_опис(пул):
    """Структурований код бази порівняння · текст складе проєкція."""
    баланс = (пул or {}).get("balance") or {}
    якщо_раніше = bool(баланс.get("earlier_arm_within_the_same_season"))
    якщо_пізніше = bool(баланс.get("later_arm_within_the_same_season"))
    if якщо_раніше and якщо_пізніше:
        код = "BOTH_ARMS_IN_THE_SAME_SEASON"
    elif якщо_раніше:
        код = "EARLIER_SOWING_IN_THE_SAME_SEASON"
    elif якщо_пізніше:
        код = "LATER_SOWING_IN_THE_SAME_SEASON"
    else:
        код = "NO_REFERENCE_ESTABLISHED"
    return {"reference_arm": код,
            "same_harvest_season": bool(
                баланс.get("same_harvest_season_candidates"))}


def клітини(дозволи, пул, погодний, звʼязок, подія, ворота_ціни, культура):
    """Чотири доказові читання · кожне з ПЕРЕЛІКОМ своїх блокувань."""
    дата_блок = _дата_блокери(подія)
    погода_блок = _погодні_блокери(звʼязок, погодний)
    пул_блок = _пулові_блокери(пул)
    баланс = (пул or {}).get("balance") or {}
    грошові = {ш: ГС.оцінити(культура, ш, None, ворота_ціни or {})
               for ш in ("S", "F")}
    ціна_блок = {ш: цінові_блокери(ворота_ціни, грошові[ш])
                 for ш in ("S", "F")}

    def зібрати(шлях, походження, власні, числові_факти=None):
        дозвіл = дозволи.get(шлях) or {}
        блокери = []
        if not дозвіл.get("allowed"):
            блокери.append(НЕ_ПОГОДЖЕНО)
        for код in власні:
            if код not in блокери:
                блокери.append(код)
        for код in ціна_блок[шлях]:
            if код not in блокери:
                блокери.append(код)
        if БЕЗ_КРИВОЇ not in блокери:
            блокери.append(БЕЗ_КРИВОЇ)
        блокери.append(БЕЗ_ЗВЯЗКУ)
        вміст = {
            "state": "NOT_EVALUATED" if блокери else "OPEN",
            "reason": блокери[0] if блокери else None,
            "blockers": блокери,
            "approval_state": дозвіл.get("state"),
            "evidence_origin": походження,
            "numeric_eligibility": "NOT_EVALUATED",
            "sign_is_actual_minus_reference": шлях == "S",
            "value_t_ha": None,
            "value_uah_per_ha": None,
            "units": "NONE",
            # Candidate availability is not an established comparison design.
            "baseline": {"reference_arm": "NO_REFERENCE_ESTABLISHED"},
        }
        if числові_факти:
            вміст.update(числові_факти)
        return вміст

    локальні_факти = {
        "evidence_class": (пул or {}).get("evidence_class"),
        "candidate_events": баланс.get("candidates"),
        "independent_fields": баланс.get("independent_fields"),
        "both_arms_present": bool(баланс.get("both_arms_present")),
    }
    return {
        "S_local": зібрати("S", "LOCAL", дата_блок + погода_блок + пул_блок + [БЕЗ_ДИЗАЙНУ],
                           локальні_факти),
        # The external-positive restriction is sign dependent and belongs to
        # the contrast gate. It must not blanket-block an external negative S.
        "S_external": зібрати("S", "EXTERNAL", дата_блок + погода_блок),
        # F can use an explicitly conditional policy and an independent base.
        # Historical A-date and its peer pool are not universal F prerequisites.
        "F_local": зібрати("F", "LOCAL", [БЕЗ_ПОЛІТИК, БЕЗ_БАЗИ_F, БЕЗ_ДИЗАЙНУ]),
        "F_external": зібрати("F", "EXTERNAL", [БЕЗ_ПОЛІТИК, БЕЗ_БАЗИ_F]),
    }


def внутрішнє(ц, дані, подія=None, добові=None, показники=ПОКАЗНИКИ):
    """Уся послідовність як ВНУТРІШНІЙ блок. Назовні він не йде.

    Публічним стає лише результат `проєкція_сівби.проєкція`, і саме це
    розділення не дозволяє «просто віддати все, що зібрали».
    """
    поле, культура, сезон = ц["field"], ц["crop"], ц["season"]
    подія = подія or ПСВ.для_цілі(поле, культура, сезон, дані)
    цільова = подія.get("target_event") or {}
    день = подія.get("factual_single_day")
    реєстр_поля = (getattr(дані, "реєстр", None) or {}).get(поле)
    добові = добові if добові is not None else getattr(дані, "добові_ряди",
                                                       None)
    звʼязок = ПОГ.ряд_поля(реєстр_поля, добові, поле)
    погодний = ПОГ.контекст(звʼязок.get("series") or {}, день,
                            культура=культура,
                            метеоточка=звʼязок.get("weather_point"),
                            потрібні_показники=показники)
    пул = АН.пул(поле, культура, сезон, дані)
    дозволи = {ш: ПРОФ.дозвіл(культура, ш) for ш in ПРОФ.ШЛЯХИ}
    ворота_ціни = (дані.ворота_ціни(культура)
                   if hasattr(дані, "ворота_ціни") else {})
    # No horizon has been selected. An approval signature alone must not
    # silently turn the full weather archive into an authorized horizon.
    j = ПРС.присуд(культура, день, звʼязок.get("series") or {}, ())
    # A signed J card does not authorize choosing all available weather years.
    # The working-horizon selector is not yet implemented/approved.
    if ГОРИЗОНТ in _погодні_блокери(звʼязок, погодний):
        j = dict(j, **{"class": "UNKNOWN", "penalty_flag": "UNKNOWN"})
    межі_j = j.get("boundaries") or {}
    параметри_j = [і for і in (межі_j.get("missing_parameters") or ())
                   if isinstance(і, str)]
    # Стан меж — це окрема причина, і вона мусить дійти до клієнта:
    # «профіль не погоджено» і «у профілі немає gdd_core_low» — різні
    # речі, і друга без першої теж буває.
    стан_меж = [к for к in (ПРС.БЕЗ_ПАРАМЕТРА if параметри_j else None,
                            межі_j.get("state")) if к] \
        if межі_j.get("state") != ПРС.МЕЖІ_ВСТАНОВЛЕНО else []
    присуд_блок = {
        "class": j.get("class") or "UNKNOWN",
        "penalty_flag": j.get("penalty_flag") or "UNKNOWN",
        "boundaries_state": межі_j.get("state"),
        "missing_profile_parameters": параметри_j,
        "blockers": ([] if (дозволи["J"] or {}).get("allowed")
                     else [НЕ_ПОГОДЖЕНО])
        + стан_меж
        + _дата_блокери(подія) + _погодні_блокери(звʼязок, погодний),
        "why_not_established": [НЕ_ПОГОДЖЕНО] if not (
            дозволи["J"] or {}).get("allowed") else [],
        "weather_context_state": (погодний.get("admissible_years")
                                  or {}).get("state"),
        "working_horizon_state": (погодний.get("working_horizon")
                                  or {}).get("state"),
        "admissible_weather_years": len(
            ((погодний.get("admissible_years") or {}).get("years") or ())),
        "window_profile_id": (дозволи["J"] or {}).get("profile_id"),
        "window_version": (дозволи["J"] or {}).get("profile_version"),
    }
    в = ворота_ціни if isinstance(ворота_ціни, dict) else {}
    якщо_чужа = (в.get("crop") is not None
                 and str(в.get("crop")) != str(культура))
    if якщо_чужа:
        # Ціна чужої культури не описує цього посіву нічим, навіть
        # класом і датою: вона просто не про нього.
        в = {}
    ціна = {імʼя: значення for імʼя, значення in (
        ("price_as_of", в.get("as_of_date")),
        # Повний текст джерела ціни НЕ переписується в пелюстку:
        # він уже є у грошовому блоці payload і належить
        # грошовому контракту, не D2.
        ("price_source_is_declared", bool(в.get("source"))
         if в else None),
        ("price_class", в.get("price_class")),
        ("vat_status", в.get("vat_status")),
        ("delivery_basis", в.get("delivery_basis")),
        ("currency", "UAH" if в.get("eligible") else None),
    ) if значення is not None}
    return {
        "module_version": ВЕРСІЯ,
        "context": {
            "farm_id": getattr(дані, "farm", None),
            "canonical_field_id": поле,
            "crop": культура,
            "crop_form": (ПРОФ.картка(культура) or {}).get(
                "biological_form"),
            "harvest_season": сезон,
            "sowing_year": цільова.get("sowing_year"),
            "sowing_event_id": (подія.get("address") or {}).get("sowing_event_id") or цільова.get("sowing_event_id"),
            "input_snapshot": подія.get("input_snapshot"),
            "method_version": подія.get("method_version"),
            "assessment_id": (подія.get("assessment_identity") or {}).get(
                "assessment_id"),
        },
        "date": {
            "factual_single_day": день,
            "factual_interval": ({к: подія["factual_interval"][к] for к in ("from", "to")}
                                 if подія.get("factual_interval") else None),
            "factual_sowing_date_is_available": bool(
                подія.get("factual_sowing_date_is_available")),
            "factual_date_value_state": подія.get("factual_date_value_state"),
            "date_provenance_class": (цільова.get("date_provenance")
                                      or {}).get("provenance_class"),
            "no_factual_date_reason": подія.get("no_factual_date_reason"),
        },
        "J": присуд_блок,
        "cells": клітини(дозволи, пул, погодний, звʼязок, подія,
                         ворота_ціни, культура),
        "price": ціна,
        # ── ЛАНКИ ПОСЛІДОВНОСТІ · ПЛОСКО Й ОГОЛОШЕНО ───────────────────
        #
        # Раніше ланки й готовність їхали ПОРУЧ із проєкцією, тобто поза
        # переліком дозволеного й поза перевіркою приватності. Усе, що
        # їде поруч, не перевіряється — тому тепер вони проходять той
        # самий перелік і ту саму перевірку, що й решта.
        "chain": {
            "actual_event": (подія.get("state")
                             or ("READ" if цільова else "NO_TERMINAL_EVENT")),
            "verified_facts": подія.get("factual_date_value_state"),
            "weather_context": звʼязок.get("state"),
            "weather_point_is_declared": bool(звʼязок.get("weather_point")),
            "analog_candidates": пул.get("state"),
            "profile_state_j": (дозволи["J"] or {}).get("state"),
            "profile_state_s": (дозволи["S"] or {}).get("state"),
            "profile_state_f": (дозволи["F"] or {}).get("state"),
            "j_and_four_cells": j.get("state") or ПРС.ВОРОТА_ЗАКРИТІ,
            "public_projection": "BUILT",
        },
        "weather": погодний,
        "pool": пул,
        "profile_gates": дозволи,
        "j_detail": j,
    }


def готовність(клітини_блок, присуд_блок):
    """Готовність як ФАКТ: скільки клітин відкрито й що саме названо."""
    return {
        "cells_open": sorted(імʼя for імʼя, к in клітини_блок.items()
                             if к["state"] == "OPEN" or к.get('numeric_eligibility') == 'COMPUTED'),
        "cells_blocked": sorted(імʼя for імʼя, к in клітини_блок.items()
                                if к["state"] != "OPEN" and к.get('numeric_eligibility') != 'COMPUTED'),
        "named_blockers": sorted({код for к in клітини_блок.values()
                                  for код in к["blockers"]}
                                 | set(присуд_блок.get("blockers") or ())),
        "j_class": присуд_блок.get("class") or "UNKNOWN",
    }


def зведення(ц, дані, подія=None, добові=None, показники=ПОКАЗНИКИ):
    """Публічний результат пелюстки · проєкція плюс її перевірка.

    Внутрішній блок тут НЕ повертається, і НІЧОГО не їде поруч із
    проєкцією: ланки й готовність входять у неї й тому проходять той
    самий перелік дозволеного й ту саму перевірку приватності.
    """
    блок = внутрішнє(ц, дані, подія=подія, добові=добові,
                     показники=показники)
    _підключити_числа(блок, ц, дані, подія, добові)
    блок["readiness"] = готовність(блок["cells"], блок["J"])
    проєкція = ПРО.проєкція(блок)
    приватність = ПРО.перевірити_приватність(проєкція)
    return {
        "module_version": ВЕРСІЯ,
        "projection": проєкція,
        "privacy": приватність,
        "internal_block_is_not_published": True,
        "nothing_travels_beside_the_projection": True,
    }


def _підключити_числа(block, target, data, event=None, daily=None):
    """Replace the former numeric placeholders with the approved evaluator.

    The existing event reader, contrast gates, price service and typed public
    projection retain ownership of their respective facts and outputs.
    """
    crop = target['crop']
    numeric, admission = ПРОФ.числа(crop, 'J')
    if not admission.get('allowed') or not numeric or numeric.get('composition_version') != ПРОФ.COMPOSITION_VERSION:
        return
    event = event or ПСВ.для_цілі(target['field'], crop, target['season'], data)
    actual = event.get('target_event') or {}
    if actual.get('d2_event_role') not in ПСВ.ТЕРМІНАЛЬНІ:
        for name in block['cells']:
            _numeric_absence(block, name, 'NO_ADMITTED_TERMINAL_EVENT')
        block['J'].update({'class': 'UNKNOWN', 'penalty_flag': 'UNKNOWN',
                           'blockers': ['NO_ADMITTED_TERMINAL_EVENT']})
        return
    row = (getattr(data, 'реєстр', None) or {}).get(target['field'])
    link = ПОГ.ряд_поля(row, daily if daily is not None else getattr(data, 'добові_ряди', None), target['field'])
    engine = Evaluator()
    crop_id = ПРОФ.CROP_IDS[crop]
    price = data.ворота_ціни(crop) if hasattr(data, 'ворота_ціни') else {}
    # No inferred texture class: unknown uses the explicitly approved scenario.
    soil = 'UNKNOWN'
    day = event.get('factual_single_day')
    try:
        recorded_day = date.fromisoformat(str(day)) if day else None
    except ValueError:
        recorded_day = None
    calendar_only_late = bool(
        crop_id == 'SOY' and engine.soy_calendar_ceiling_enabled and recorded_day
        and recorded_day > date(recorded_day.year, 5, 10))
    if calendar_only_late:
        # The owner's categorical judgement does not require a weather row.
        # A missing horizon still blocks the amount of S, never this verdict.
        block['J'].update({'class': 'OUTSIDE', 'penalty_flag': 'YES',
                           'boundaries_state': 'CALENDAR_CEILING_ONLY',
                           'calendar_ceiling_rule': 'D2_SOY_CALENDAR_CEILING_V1'})
        block['cells']['S_external']['calendar_ceiling_rule'] = 'D2_SOY_CALENDAR_CEILING_V1'
    block['chain'].update(profile_state_j='OWNER_APPROVED_EXPERT_LOW',
                          profile_state_s='OWNER_APPROVED_EXPERT_LOW',
                          profile_state_f='OWNER_APPROVED_EXPERT_LOW')
    for name, cell in block['cells'].items():
        cell['approval_state'] = 'OWNER_APPROVED_EXPERT_LOW'
        cell['blockers'] = [b for b in cell.get('blockers', []) if b != НЕ_ПОГОДЖЕНО]
        cell['reason'] = next(iter(cell['blockers']), None)
    try:
        cache = getattr(data, 'd2_cache', {})
        weather_key = ('normalized_weather', getattr(data, 'знімок', None), id(link.get('series')))
        if weather_key not in cache:
            cache[weather_key] = ПОГ.числові_роки(link.get('series'))
        weather = cache[weather_key]
        if not weather:
            raise ValueError('NO_DAILY_SERIES_FOR_THIS_POINT')
    except ValueError as error:
        for name in block['cells']:
            _numeric_absence(block, name, str(error))
        if not calendar_only_late:
            block['J'].update({'class': 'UNKNOWN', 'penalty_flag': 'UNKNOWN'})
        block['J'].update({'blockers': [str(error)], 'why_not_established': [str(error)]})
        return
    horizon = None
    if day:
        try:
            horizon = engine.horizon(crop_id, weather, str(day), soil)
            cls = engine.classify(crop_id, str(day), horizon['bounds'], calendar_rule=True)
            jclass = 'OUTSIDE' if cls['state'] in ('EARLY', 'LATE') else cls['state']
            if jclass not in ('CORE', 'ACCEPTABLE', 'OUTSIDE'):
                raise ValueError(cls['state'])
            block['J'].update({'class': jclass,
                'penalty_flag': 'YES' if cls['penalty'] else 'NO',
                'boundaries_state': 'BOUNDARIES_ESTABLISHED',
                'working_horizon_state': horizon['state'],
                'weather_context_state': 'CLIMATE_CONDITIONAL',
                'admissible_weather_years': horizon['n'],
                'missing_profile_parameters': [], 'blockers': [], 'why_not_established': []})
            # The retrospective weather window is limited by the approved
            # soybean calendar rule. Never turn a cold year with no qualified
            # core before the limit into an invented calendar interval.
            dates = engine.assessed_bounds(crop_id, horizon['bounds'], date.fromisoformat(day).year)
            if dates is not None:
                block['J'].update(dict(zip(
                    ('assessed_acceptable_from', 'assessed_core_from',
                     'assessed_core_to', 'assessed_acceptable_to'),
                    [d.isoformat() for d in dates])))
                block['J']['assessed_window_basis'] = (
                    'PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING'
                    if crop_id == 'SOY' and dates[-1] < engine.actual_day(horizon['bounds'][3], date.fromisoformat(day).year)
                    else 'PRIOR_WEATHER_SELECTED_HORIZON')
            elif crop_id == 'SOY':
                block['J']['boundaries_state'] = 'NO_QUALIFIED_CORE_BEFORE_SOY_CEILING'
                block['J']['why_not_established'] = ['NO_QUALIFIED_SOY_CORE_BEFORE_CALENDAR_CEILING']
            if crop_id == 'SOY' and engine.soy_tech_window:
                # DEC-054: вікно — технологічне (20.04–10.05, бажано до 01.05);
                # погода року сівби каже, коли в ньому стало сприятливо, і
                # чи був холодний ризик. Ризик видно, межі вікна не зсуваються.
                block['J']['assessed_window_basis'] = 'OWNER_TECHNOLOGICAL_WINDOW_DEC054'
                рік = date.fromisoformat(day).year
                try:
                    вікно_року = engine.year_window(crop_id, weather[рік], soil) if рік in weather else None
                except ValueError:
                    вікно_року = None
                block['J'].update(
                    {'soy_weather_favourable_from': вікно_року.get('weather_favourable_from'),
                     'soy_weather_state': вікно_року.get('weather_state'),
                     'soy_cold_risk': вікно_року.get('cold_risk')}
                    if вікно_року else {'soy_weather_state': 'NO_DAILY_WEATHER_FOR_THE_SOWING_YEAR'})
            if crop_id == 'SOY':
                block['J']['calendar_ceiling_rule'] = 'D2_SOY_CALENDAR_CEILING_V1'
                if day[5:] > '05-10':
                    block['cells']['S_external']['calendar_ceiling_rule'] = 'D2_SOY_CALENDAR_CEILING_V1'
            block['chain']['j_and_four_cells'] = 'APPROVED_NUMERICAL_PATH_CONNECTED'
            if not cls['penalty']:
                _numeric_absence(block, 'S_external', 'NO_CONTRAST_NO_PENALTY')
            else:
                _external_s(block, crop, crop_id, engine, weather, soil,
                            str(day), horizon, cls, actual, price)
        except ValueError as error:
            _numeric_absence(block, 'S_external', str(error))
            if horizon is None:
                if not calendar_only_late:
                    block['J'].update({'class': 'UNKNOWN', 'penalty_flag': 'UNKNOWN'})
                block['J'].update({'blockers': [str(error)],
                    'why_not_established': [str(error)], 'missing_profile_parameters': []})
    elif event.get('factual_interval'):
        _interval_s(block, crop, crop_id, engine, weather, soil, target, data, event, price)
    else:
        _numeric_absence(block, 'S_external', event.get('no_factual_date_reason') or БЕЗ_ДАТИ)
        block['J'].update({'class': 'UNKNOWN', 'penalty_flag': 'UNKNOWN',
            'blockers': [event.get('no_factual_date_reason') or БЕЗ_ДАТИ],
            'working_horizon_state': 'NO_FACTUAL_DATE_FOR_J',
            'missing_profile_parameters': [], 'why_not_established': []})
    # F has its own decision cutoff and does not depend on the actual A date.
    _external_f(block, crop, crop_id, engine, weather, soil, target, data, actual, price)
    _local_cells(block, crop, crop_id, engine, weather, soil, target, data, event, price, horizon)


def _local_cells(block, crop, crop_id, engine, weather, soil, target, data, event, price, horizon):
    day = event.get('factual_single_day')
    if event.get('factual_interval') and not day:
        pass  # S already assessed over every admitted factual day.
    elif not day:
        _numeric_absence(block, 'S_local', event.get('no_factual_date_reason') or БЕЗ_ДАТИ)
    elif horizon is None:
        _numeric_absence(block, 'S_local', next(iter(block['J'].get('blockers') or []), 'NO_PRIOR_WEATHER'))
    else:
        try:
            peers = ЛС.candidates(data, target, event, engine)
            design = ЛС.select_groups(engine, crop_id, day, horizon['bounds'], peers)
            y = ЛС.number((event.get('target_event') or {}).get('recorded_yield_c_ha'))
            result = engine.local_ratio_result(None if y is None else y / 10,
                ЛС.join_yields(data, design['A']), ЛС.join_yields(data, design['B']), len(design['unknown']))
            cell = _valued_cell(crop, 'S', (result['S'], result['S_min'], result['S_max']),
                                price, 'MATCHED_LOCAL_DATE_GROUPS')
            cell.update(evidence_origin='LOCAL', evidence_class='CONDITIONAL_LOCAL_MODEL',
                        critical_unknown_count=len(design['unknown']))
            block['cells']['S_local'] = cell
        except ValueError as error:
            _numeric_absence(block, 'S_local', str(error))
    try:
        cutoff = date.today().isoformat()
        peers = ЛС.candidates(data, target, event, engine, same_season=False, cutoff=cutoff)
        curve = ЛС.local_curve(engine, crop_id, weather, soil, peers, data)
        rows = _history_rows(data, target, cutoff)
        bf = engine.BF(rows, crop_id, cutoff, block['context'].get('sowing_event_id'), target['field'])
        h = engine.horizon(crop_id, weather, cutoff, soil)
        result = ЛС.future(engine, crop_id, weather, h, rows, bf, curve, cutoff, soil)
        limits = [result[1], result[2]]
        incomplete = False
        for sc_soil, shift, gdd in _uncertainty_scenarios(engine, crop_id, soil):
            try:
                sc_h = engine.horizon(crop_id, weather, cutoff, sc_soil, shift, gdd)
                sc_h = dict(sc_h, years=h['years'])
                sc_curve = ЛС.local_curve(engine, crop_id, weather, sc_soil, peers, data, shift, gdd)
                sc = ЛС.future(engine, crop_id, weather, sc_h, rows, bf, sc_curve, cutoff, sc_soil, shift, gdd)
                limits.extend(sc[1:])
            except ValueError:
                incomplete = True
        cell = _valued_cell(crop, 'F', (result[0], min(limits), max(limits)), price, 'LOCAL_DATE_RESPONSE_POLICY_SCENARIO')
        if incomplete:
            cell.update(low=None, high=None, physical_low_t_ha=None, physical_high_t_ha=None,
                        range_complete=False, conflict_state='UNCERTAINTY_RANGE_INCOMPLETE',
                        blockers=cell['blockers'] + ['UNCERTAINTY_RANGE_INCOMPLETE'])
        cell.update(evidence_origin='LOCAL', evidence_class='CONDITIONAL_LOCAL_MODEL',
                    scenario_mode='CURRENT_POLICY_SCENARIO', is_forecast=False)
        block['cells']['F_local'] = cell
    except ValueError as error:
        _numeric_absence(block, 'F_local', str(error))


def _interval_s(block, crop, crop_id, engine, weather, soil, target, data, event, price):
    interval = event['factual_interval']
    first, last = (date.fromisoformat(interval[k]) for k in ('from', 'to'))
    results = {'S_external': [], 'S_local': []}
    classes, penalties = set(), set()
    for i in range((last-first).days+1):
        day = (first+timedelta(days=i)).isoformat()
        current = copy.deepcopy(block)
        try:
            h = engine.horizon(crop_id, weather, day, soil)
            cls = engine.classify(crop_id, day, h['bounds'], calendar_rule=True)
            classes.add('OUTSIDE' if cls['state'] in ('EARLY', 'LATE') else cls['state'])
            penalties.add(cls.get('penalty'))
            if cls.get('penalty'):
                _external_s(current, crop, crop_id, engine, weather, soil, day, h, cls,
                            event.get('target_event') or {}, price)
            else:
                _numeric_absence(current, 'S_external', 'NO_CONTRAST_NO_PENALTY')
            try:
                peers = ЛС.candidates(data, target, event, engine)
                design = ЛС.select_groups(engine, crop_id, day, h['bounds'], peers)
                y = ЛС.number((event.get('target_event') or {}).get('recorded_yield_c_ha'))
                result = engine.local_ratio_result(None if y is None else y/10,
                    ЛС.join_yields(data, design['A']), ЛС.join_yields(data, design['B']), len(design['unknown']))
                current['cells']['S_local'] = _valued_cell(crop, 'S',
                    (result['S'], result['S_min'], result['S_max']), price, 'MATCHED_LOCAL_DATE_GROUPS')
                current['cells']['S_local'].update(evidence_origin='LOCAL', evidence_class='CONDITIONAL_LOCAL_MODEL')
            except ValueError as error:
                _numeric_absence(current, 'S_local', str(error))
        except ValueError as error:
            classes.add('UNKNOWN')
            penalties.add(None)
            for name in results:
                _numeric_absence(current, name, str(error))
        for name in results:
            results[name].append(current['cells'][name])
    for name, cells in results.items():
        if not cells or any(c.get('physical_low_t_ha') is None or c.get('physical_high_t_ha') is None for c in cells):
            _numeric_absence(block, name, 'INTERVAL_PARTLY_UNSUPPORTED')
            continue
        cell = dict(cells[0])
        if any(c.get('response_extension_rule') == 'D2_LOW_BOUNDARY_PENALTY_V1' for c in cells):
            cell['response_extension_rule'] = 'D2_LOW_BOUNDARY_PENALTY_V1'
        cell.update(value_t_ha=None, value_uah_per_ha=None, value_uah_for_event=None,
                    central=None, low=min(c['low'] for c in cells), high=max(c['high'] for c in cells),
                    physical_low_t_ha=min(c['physical_low_t_ha'] for c in cells),
                    physical_high_t_ha=max(c['physical_high_t_ha'] for c in cells),
                    state='COMPUTED_INTERVAL_RANGE', reason='INTERVAL_RANGE_ONLY',
                    blockers=sorted({b for c in cells for b in c['blockers']}))
        block['cells'][name] = cell
    jclass = next(iter(classes)) if len(classes) == 1 else 'UNKNOWN'
    block['J'].update({'class': jclass if jclass in ('CORE','ACCEPTABLE','OUTSIDE') else 'UNKNOWN',
        'penalty_flag': ('YES' if True in penalties else 'NO') if len(penalties) == 1 and None not in penalties else 'UNKNOWN',
        'blockers': [] if len(classes) == 1 and 'UNKNOWN' not in classes else ['INTERVAL_MIXED_J'],
        'missing_profile_parameters': [], 'why_not_established': []})


def _numeric_absence(block, name, reason):
    cell = block['cells'][name]
    cell.update(state='NOT_EVALUATED', numeric_eligibility='NOT_EVALUATED',
                reason=reason, blockers=[reason], value_t_ha=None,
                value_uah_per_ha=None, value_uah_for_event=None,
                physical_low_t_ha=None, physical_high_t_ha=None,
                low=None, central=None, high=None, units='NONE')


def _valued_cell(crop, pathway, values, price, baseline, area=None):
    central, low, high = values
    if not isinstance(price, dict) or not price:
        price = {'eligible': False, 'state': 'PRICE_GATE_IS_CLOSED', 'crop': crop}
    money = ГС.оцінити(crop, pathway, central, price, площа_події_га=area)
    value = КС._число(money.get('signed_uah_per_ha'))
    if value is not None:
        limits = [КС._число(ГС.оцінити(crop, pathway, v, price).get('signed_uah_per_ha'))
                  for v in (low, high)]
    else:
        limits = [low, high]
    blockers = цінові_блокери(price, money) if value is None else []
    return {'state': 'COMPUTED_CONDITIONAL_LOW', 'numeric_eligibility': 'COMPUTED',
            'approval_state': 'OWNER_APPROVED_EXPERT_LOW', 'evidence_strength': 'LOW',
            'evidence_origin': 'EXTERNAL', 'evidence_class': 'EXPERT_CONDITIONAL_MODEL',
            'value_t_ha': central, 'value_uah_per_ha': value,
            'value_uah_for_event': КС._число(money.get('signed_uah_for_the_event')),
            'physical_low_t_ha': low, 'physical_high_t_ha': high,
            'low': limits[0], 'central': value if value is not None else central,
            'high': limits[1], 'units': 'UAH_PER_HA' if value is not None else 'T_HA',
            'sign_is_actual_minus_reference': pathway == 'S',
            'reason': next(iter(blockers), None), 'blockers': blockers,
            'range_complete': True,
            'area_state': 'CONFIRMED_EVENT_AREA' if (money.get('event_area') or {}).get('passed') else 'NO_CURRENT_EVENT_AREA',
            'baseline': {'reference_arm': baseline},
            'conflict_state': 'SIGN_UNCERTAIN' if low < 0 < high else 'NO_SIGN_CONFLICT'}


def _external_s(block, crop, crop_id, engine, weather, soil, day, horizon, cls, actual, price):
    boundary_calls_before = engine.boundary_penalty_calls
    b = engine.admitted_boundary(crop_id, cls['side'], horizon['bounds'],
                                 date.fromisoformat(day).year)
    raw_yield = actual.get('recorded_yield_c_ha')
    yield_t_ha = float(raw_yield) / 10 if engine.finite(raw_yield) else None
    card = ПРОФ.картка(crop)
    context = block['context']
    def evaluate(bounds, severity):
        if crop_id == 'SOY':
            engine.admitted_boundary(crop_id, cls['side'], bounds, date.fromisoformat(day).year)
        qa, qb = (engine.q(crop_id, candidate, bounds, severity, calendar_rule=True)
                  for candidate in (day, b))
        result = КС.умовний_контраст({
            'crop': crop, 'pathway': 'S',
            'profile': {'profile_id': card['profile_id'], 'version': card['version']},
            'model_id': 'D2-NUMERIC/2.0.0', 'context': context,
            'contour': {'origin': 'EXTERNAL', 'evidence_class': 'EXPERT_CONDITIONAL_MODEL'},
            'baseline': {'baseline_id': 'D2_NEAREST_ACCEPTABLE_BOUNDARY', 'origin': 'EXPERT_RULE',
                'method': 'NEAREST_ADMITTED_BOUNDARY_BEFORE_YIELD', 'chosen_before_reading_the_effect': True},
            'observed': {'yield_t_ha': yield_t_ha, 'event_role': actual.get('d2_event_role')},
            'response': {'q_actual': qa, 'q_alternative': qb,
                'support_id': card['profile_id'], 'both_arms_within_support': True}})
        if result.get('delta_y_t_ha') is None:
            raise ValueError(result['state'])
        return result['delta_y_t_ha']
    central = evaluate(horizon['bounds'], 'central')
    values = [evaluate(horizon['bounds'], severity) for severity in ('low', 'central', 'high')]
    # The comparison B remains fixed when changing an entire uncertainty scenario.
    incomplete = False
    scenarios = _uncertainty_scenarios(engine, crop_id, soil)
    for sc_soil, shift, gdd in scenarios:
        try:
            h = engine.horizon(crop_id, weather, day, sc_soil, shift, gdd)
            values.extend(evaluate(h['bounds'], sev) for sev in ('low', 'central', 'high'))
            for candidate in h['candidates']:
                bounds = engine.med_bounds([engine.year_window(crop_id, weather[y], sc_soil, shift, gdd)
                                            for y in candidate['years']], True)
                values.extend(evaluate(bounds, sev) for sev in ('low', 'central', 'high'))
        except ValueError:
            incomplete = True
    cell = _valued_cell(crop, 'S', (central, min(values), max(values)), price,
                        'NEAREST_ACCEPTABLE_CONDITIONAL_REFERENCE')
    if incomplete:
        cell.update(low=None, high=None, physical_low_t_ha=None, physical_high_t_ha=None, range_complete=False,
                    conflict_state='UNCERTAINTY_RANGE_INCOMPLETE',
                    blockers=cell['blockers'] + ['UNCERTAINTY_RANGE_INCOMPLETE'])
    if engine.boundary_penalty_calls > boundary_calls_before:
        cell['response_extension_rule'] = 'D2_LOW_BOUNDARY_PENALTY_V1'
    if crop_id == 'SOY' and day[5:] > '05-10':
        cell['calendar_ceiling_rule'] = 'D2_SOY_CALENDAR_CEILING_V1'
    block['cells']['S_external'] = cell


def _uncertainty_scenarios(engine, crop_id, soil):
    if engine.P[crop_id]['winter']:
        return [(soil, 0, g) for g in engine.K['winter_gdd_shifts']]
    return [(s, shift, 0) for s in (('LIGHT', 'MEDIUM', 'HEAVY') if soil == 'UNKNOWN' else (soil,))
            for shift in engine.K['temperature_proxy_sensitivity_C']]


def _history_rows(data, target, cutoff):
    cache = getattr(data, 'd2_cache', {})
    key = ('history', getattr(data, 'знімок', None), cutoff)
    def for_target(rows):
        return [dict(r, target_field=r['field_id'] == target['field'],
                     context_compatible=ЛС.scale_context_matches(data, target['field'],
                         r['field_id'], r['harvest_year'], cutoff)) for r in rows]
    if key in cache:
        return for_target(cache[key])
    rows = []
    for field in data.поля():
        events = ПСВ.події_поля(field, data)
        for raw in events:
            if raw.get('d2_event_role') not in ПСВ.ТЕРМІНАЛЬНІ:
                continue
            crop_id = ПРОФ.CROP_IDS.get(raw.get('crop'))
            if crop_id is None:
                continue
            context = ПСВ.для_цілі(field, raw['crop'], raw['harvest_season'], data)
            event = context.get('target_event')
            if not event:
                continue
            event_id = (context.get('address') or {}).get('sowing_event_id')
            y = event.get('recorded_yield_c_ha')
            if КС._число(y) is None or not event_id:
                continue
            # Use a recorded harvest date when present. A year-end availability
            # bound is conservative for older completed harvest seasons.
            available = event.get('recorded_harvest_date')
            try:
                available = date.fromisoformat(str(available)[:10]).isoformat()
            except ValueError:
                available = str(event['harvest_season'] + 1) + '-01-01'
            if available >= cutoff:
                continue
            rows.append({'event_id': event_id, 'field_id': field, 'crop': crop_id,
                'harvest_year': event['harvest_season'], 'completed': True,
                'yield_t_ha': float(y) / 10, 'available_at': available,
                'target_field': field == target['field'],
                'sowing_date': context.get('factual_single_day'),
                'sowing_year': event.get('sowing_year') or event['harvest_season'],
                'context_compatible': False})
    cache[key] = rows
    return for_target(rows)


def _external_f(block, crop, crop_id, engine, weather, soil, target, data, actual, price):
    boundary_calls_before = engine.boundary_penalty_calls
    cutoff = date.today().isoformat()
    try:
        if actual.get('d2_event_role') not in ПСВ.ТЕРМІНАЛЬНІ:
            raise ValueError('NO_ADMITTED_TERMINAL_EVENT')
        rows = _history_rows(data, target, cutoff)
        event_id = block['context'].get('sowing_event_id')
        if not event_id:
            raise ValueError('NO_CONFIRMED_EVENT_ID')
        bf = engine.BF(rows, crop_id, cutoff, event_id, target['field'])
        h = engine.horizon(crop_id, weather, cutoff, soil)
        result = engine.future_replay(crop_id, weather, h['years'], rows, bf, soil,
                                       train_cutoff=cutoff, mode='CURRENT_POLICY_SCENARIO',
                                       calendar_rule=True)
        limits = [result['F_min'], result['F_max']]
        incomplete = False
        for sc_soil, shift, gdd in _uncertainty_scenarios(engine, crop_id, soil):
            try:
                scenario = engine.future_replay(crop_id, weather, h['years'], rows, bf, sc_soil,
                    train_cutoff=cutoff, mode='CURRENT_POLICY_SCENARIO', temp_shift=shift, gdd_shift=gdd,
                    calendar_rule=True)
                limits.extend((scenario['F_min'], scenario['F_max']))
            except ValueError:
                incomplete = True
        cell = _valued_cell(crop, 'F', (result['F'], min(limits), max(limits)),
                            price, 'INDEPENDENT_HISTORICAL_SCALE_POLICY_SCENARIO')
        if incomplete:
            cell.update(low=None, high=None, physical_low_t_ha=None, physical_high_t_ha=None,
                        range_complete=False, conflict_state='UNCERTAINTY_RANGE_INCOMPLETE',
                        blockers=cell['blockers'] + ['UNCERTAINTY_RANGE_INCOMPLETE'])
        cell['scenario_mode'] = 'CURRENT_POLICY_SCENARIO'
        cell['is_forecast'] = False
        if crop_id == 'SOY':
            cell['calendar_ceiling_rule'] = 'D2_SOY_CALENDAR_CEILING_V1'
        if engine.boundary_penalty_calls > boundary_calls_before:
            cell['response_extension_rule'] = 'D2_LOW_BOUNDARY_PENALTY_V1'
        block['cells']['F_external'] = cell
    except ValueError as error:
        _numeric_absence(block, 'F_external', str(error))


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "chain": list(ПРО.ПОРЯДОК_ЛАНОК),
        "declared_required_indicators": list(ПОКАЗНИКИ),
        "what_it_never_does": [
            "не згортає відсутність оцінки в одне «не оцінено»",
            "не активує профілів",
            "не віддає внутрішнього блоку клієнтові",
            "не торкається клієнтських файлів візуалу"],
        "blocker_codes_have_a_phrase_in_the_projection_vocabulary": True,
    }
