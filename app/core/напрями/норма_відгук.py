# -*- coding: utf-8 -*-
"""ЕКСПЕРТНИЙ ВІДГУК НОРМИ ВИСІВУ на одному поле-сезоні.

ЧОМУ ЦЕЙ МОДУЛЬ Є. Рушій D1 умів читати лише ОПУБЛІКОВАНИЙ контраст:
або плечі досліду, або пулове відношення. На справжніх даних цього
господарства жоден такий контраст до норми висіву не підійшов — нуль
знакових відгуків норми на всіх 569 завершених поле-сезонах. Власник
рішенням від 2026-10-11 дозволив третю опору: ВЕРСІЙНУ ЕКСПЕРТНУ криву
з низькою доказовістю, явними припущеннями й діапазоном чутливості.

ЯКЕ ПИТАННЯ ЦЕЙ МОДУЛЬ ВІДПОВІДАЄ. Власник сформулював його прямо:
«Ми посіяли 80. Ми НЕ хочемо оцінити, що було б при 65 тисячах. …
виходячи з тих умов природо-кліматичних, в яких він працює, це
правильно чи неправильно. Чи втратив він, чи заробив.»

Тому первинний вихід — ПРИСУД ПРО ЗАПИСАНУ НОРМУ, а не калькулятор
«що якби». Порядок строгий і не змінюється: умови поля → ДОВІДКА УМОВ
як РЕЗУЛЬТАТ агрономічної оцінки → присуд про записану норму
(придатна / нижче / вище) → і лише після цього знакове число, якщо воно
взагалі захищуване.

ЩО З ЦЬОГО ВИХОДИТЬ. Норма ВСЕРЕДИНІ довідки умов — придатна, і
захищуваного додатного кредиту для неї НЕМА: це не нуль ефекту, а
відсутність підстав називати суму. Норма ПОЗА довідкою в бік, де модель
тримає кару, дає ВІДʼЄМНЕ діагностичне число — те саме «чи втратив».
Норма вище довідки там, де верхній бік кривої оголошений плато, кари НЕ
отримує, і це сказано словами.

ЧОГО ТУТ БІЛЬШЕ НЕ БУВАЄ. Автоматичного вибору свідомо гіршого
протилежного краю, щоб народився плюс. Оптимуму, якого джерело не
локалізувало: жоден із восьми якорів точки розвороту не знайшов, і
кожна страта це оголошує.

ЧОГО ТУТ НЕ БУВАЄ. Переводу одиниць: кілограми не стають насінинами,
посіяне не стає стоянням. Екстраполяції за опору моделі. Нуля замість
невідомого. Історично доведеної причини, P2-брони, канонічних грошей
конверта, припису сівалці, ROI чи чистого результату. Жодного мережевого
запиту.
"""
import decimal
import math
import hashlib
import json
from functools import lru_cache
from pathlib import Path

from app.core.напрями.наука import не_число  # noqa: F401

from app.core.напрями import наука as Н
from app.core.напрями import норма_книга as КН
from app.core import кухня_сівби as КС

# Числа ланки — з кухні «як є в коді» (Р5-3, коміт (а) К.5): `кухня_сівби`, ЯЄ-СІВ-054…060.
МІЖРЯДДЯ_D1_СМ = КС.значення("ЯЄ-СІВ-054")     # значення осі міжряддя D1, з яких вибирається клітинка
ДОПУСК_КРАЮ_СМУГИ = КС.значення("ЯЄ-СІВ-055")   # відхилення від краю смуги D1 без штрафу — до 2 %
# Інтервали М1000 (мін · центр · макс, г) для перерахунку кг → насінини; аркуш 05_КГ_М1000 погодженого пакета.
ІНТЕРВАЛИ_М1000 = {"Пшениця озима": КС.значення("ЯЄ-СІВ-056"), "Соя": КС.значення("ЯЄ-СІВ-057"),
                   "Горох": КС.значення("ЯЄ-СІВ-058"), "Гречка": КС.значення("ЯЄ-СІВ-059"),
                   "Жито озиме": КС.значення("ЯЄ-СІВ-060")}

ВЕРСІЯ = "rate-expert-response/2.0.0"

# ── СТАНИ ВІДПОВІДІ ──────────────────────────────────────────────────────
ОЦІНЕНО = "EXPERT_RATE_RESPONSE_ESTIMATED"
НОРМА_НА_ОПТИМУМІ = "RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM"
БЕЗ_МОДЕЛІ = "NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP"
БЕЗ_НОРМИ = "NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON"
# Записано ЩОСЬ, але одиниця не читається. Це НЕ «нічого не записано»:
# приймання §6.2 рахує ці записи окремо від 450 без норми, і зливати їх
# означало б сказати про журнал неправду.
НОРМА_НЕЧИТАНА = "RECORDED_RATE_IS_PRESENT_BUT_ITS_UNIT_CANNOT_BE_READ"
БЕЗ_ВРОЖАЮ = "NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE"
ДЖЕРЕЛО_НЕ_ВИЗНАЧАЄ_НАПРЯМУ = "SOURCE_DOES_NOT_ESTABLISH_RATE_MISFIT_FOR_THIS_CONTEXT"

# ── МАЙБУТНЄ ЧИСЛО · НАЗВАНИЙ СТАН, А НЕ ТИХЕ ДЗЕРКАЛО ──────────────────
#
# Попередня редакція називала майбутнє число невідомим, але одночасно
# повертала додатну копію історичної кари і навіть її умовну гривню.
# Інші умови наступного сезону не дозволяють робити це числом поля.
# Історичне читання й чутливість його моделі лишаються видимими;
# майбутня клітина отримує число тільки від самостійно придатного
# джерельного відгуку для майбутнього контексту.
# ── ВІДСУТНІСТЬ ЗАХИЩУВАНОЇ ДОДАТНОЇ БАЗИ · ОДНЕ ОГОЛОШЕННЯ ─────────────
#
# Цей блок читають ОБА шари відгуку — і старий експертний, і погоджений
# пакет v2. Він жив лише в одному з них, тому ворота приймання падали на
# числах v2 браком ключа. Два окремі тексти про те саме означали б дві
# правди, тому оголошення одне.
БЕЗ_ЗАХИЩУВАНОЇ_ДОДАТНОЇ_БАЗИ = {
    "no_defensible_positive_comparator_exists_in_this_origin": True,
    "why_no_positive_is_claimed_here": (
        "a positive historical contribution would need a comparator that "
        "is credible for THIS field: a tested arm nobody here would have "
        "sown is not one, and the farm's median practice is explicitly "
        "not the agronomic reference. The one meaningful basis for 'this "
        "rate turned out better' is the farm's own paired contrast in "
        "the same season, which belongs to the INTERNAL origin of the "
        "2x2 and is computed there on its own evidence"),
    "where_a_positive_could_legitimately_come_from": (
        "INTERNAL_FARM_EVIDENCE of the same pole, when matched peer arms "
        "exist in the same season"),
    "a_positive_is_permitted_by_the_directive_but_not_manufacturable_here":
        True,
}

МАЙБУТНЄ_НЕВІДОМЕ = "FUTURE_NUMERIC_UNKNOWN"
МАЙБУТНЄ_БЕЗ_ОКРЕМОГО_ВІДГУКУ = "NO_INDEPENDENT_FUTURE_RESPONSE"
МАЙБУТНЄ_ДЖЕРЕЛЬНО_ПІДТВЕРДЖЕНЕ = "FUTURE_RESPONSE_SOURCE_QUALIFIED"
# Присуди придатності живуть в одному авторитеті — `наука`.
ПРИДАТНА = Н.ПРИДАТНА
НИЖЧЕ_ДОВІДКИ = Н.НИЖЧЕ_ДОВІДКИ
ВИЩЕ_ДОВІДКИ = Н.ВИЩЕ_ДОВІДКИ
ВИЩЕ_БЕЗ_КАРИ = Н.ВИЩЕ_БЕЗ_КАРИ
ВІДГУК_ПЛОСКИЙ = Н.ВІДГУК_ПЛОСКИЙ
НЕ_ОЦІНЮВАНА = Н.НЕ_ОЦІНЮВАНА

# ── ПРИДАТНІСТЬ ВХОДІВ · НАЗВАНИЙ РІВЕНЬ, НЕ ВИГАДАНИЙ МНОЖНИК ───────────
#
# Координатор #6108302230 §2: «Where a dimension cannot affect the point
# estimate defensibly, disclose that limit and reflect justified
# applicability/uncertainty rather than claiming it was numerically
# accounted for.»
#
# Тому тут НЕМА множника розширення смуги: будь-який такий коефіцієнт
# був би ще одним вигаданим числом, а саме їх цей проєкт і не пише.
# Замість нього — НАЗВАНИЙ рівень придатності, порахований із фактів
# (що страта використовує, що прочитано, чого бракує), і пряме
# твердження, яких вимірів смуга чутливості НЕ покриває.
ПОВНА_ПРИДАТНІСТЬ = "MATCHED_ON_EVERY_DIMENSION_THE_STRATUM_USES"
ЧАСТКОВА_ПРИДАТНІСТЬ = "MATCHED_BUT_READ_DIMENSIONS_STAY_OUTSIDE_THE_MODEL"
СЛАБКА_ПРИДАТНІСТЬ = "MATCHED_WHILE_MOST_READ_DIMENSIONS_ARE_ABSENT_OR_UNUSED"

# ── ПОХІДНЕ ПЕРЕТВОРЕННЯ МАСИ В КІЛЬКІСТЬ ────────────────────────────────
#
# ПОПЕРЕДНІЙ ДОЗВІЛ ЗАМІНЕНО · РІШЕННЯ ВЛАСНИКА `D18`
#
# Уточнення Власника 2026-10-11 (координатор §5) дозволяло ПРИБЛИЗНУ масу
# тисячі насінин там, де виміряної немає, і цей шлях був реалізований.
# Пізніше пряме рішення `D18` канонічної книги його ЗАМІНИЛО:
#
#   «Норма в кг/га без фактичної МТН: історична оцінка норми / ΔY / UAH
#    — порожня з причиною.»
#   Межа застосування: «Попередній дозвіл підставляти експертну МТН для
#    історичної оцінки замінено.»
#
# І правило даних книги про `thousand_seed_weight`: «За відсутності й
# кг/га — історичний результат порожній», «Експертна МТН не відновлює
# історичний факт».
#
# ЩО ЦЕ ЗМІНЮЄ ТУТ. Інтервал і далі РАХУЄТЬСЯ і показується: читач має
# право бачити, що саме неможливо і чому. Але історичного присуду
# придатності, ΔY чи гривні з припущеної МТН більше не буває — навіть
# коли інтервал цілий лежить у опорі. Право на історичне число дає
# ВИМІРЯНА МТН партії, а не вдала геометрія інтервалу.
#
# Різниця між «припущено» і «виміряно» тут не косметична: припущена МТН
# у 20 проти 36 г на тій самій масі дає стояння, що різниться майже
# вдвічі. Назвати один із цих варіантів історичним фактом означало б
# видати вибір припущення за спостереження.
ПОХІДНЕ_В_ОПОРІ = "DERIVED_COUNT_INTERVAL_LIES_WHOLLY_INSIDE_THE_SUPPORT"
ПОХІДНЕ_ПОЗА = "DERIVED_COUNT_INTERVAL_LIES_WHOLLY_OUTSIDE_THE_SUPPORT"
ПОХІДНЕ_НА_МЕЖІ = "DERIVED_COUNT_INTERVAL_STRADDLES_THE_SUPPORT_BOUNDARY"
БЕЗ_ЯКОРЯ_ТКВ = "NO_DEFENSIBLE_THOUSAND_SEED_WEIGHT_ANCHOR_FOR_THIS_CROP"
ДРУГЕ_ПРИПУЩЕННЯ_БЕЗ_ЯКОРЯ = "THE_SECOND_CONVERSION_ASSUMPTION_HAS_NO_ANCHOR"
# `D18` · назва, якої вимагає завдання для показу в інтерфейсі.
БЕЗ_ВИМІРЯНОЇ_ТКВ = "UNKNOWN/MISSING_MEASURED_TSW"
# Ознаки, без яких МТН не є ФАКТИЧНОЮ: значення, партія, дата. Книга
# задає базис `thousand_seed_weight` як «г/1000; дата/партія», тому
# число без партії й дати — не той факт, про який говорить `D18`.
ОЗНАКИ_ВИМІРЯНОЇ_ТКВ = ("value_g", "lot", "measured_on")

# Клієнтський підпис, однаковий для кожного числа цього шару.
ПІДПИС = "умовна експертна оцінка · низька доказовість"


def умови(контекст):
    """НАЗВАНІ умови поле-сезону, які страти мають право читати.

    Нічого не домислюється: відсутній вимір лишається `None`, і страта,
    що його називає, просто не збігається. Саме тому брак ЄКО чи
    органіки НЕ стає нулем і не викидає поле з екрана.
    """
    клімат = (контекст or {}).get("seasonal_climate") or {}
    ґрунт = (контекст or {}).get("soil_context") or {}
    # ЄКО Й ОРГАНІКА ЧИТАЮТЬСЯ, АЛЕ ЖОДНА СТРАТА ЦІЄЇ БІБЛІОТЕКИ НА НИХ
    # НЕ СТОЇТЬ. Причина названа у кожному записі: універсального схилу
    # на одиницю ЄКО жодне джерело не дало, а Licht 2017 показав, що знак
    # цього члена перевертається між його ж майданчиками. Тут вони —
    # ПРОЧИТАНИЙ контекст для аудиту, а не множник.
    # ── ВЕСНА РІПАКУ · ПОГОДА РЕЗУЛЬТАТУ, НАЗВАНА ТАК ПРЯМО ──────────
    #
    # Roques & Berry 2016 розділяють відгук норми саме за суворою
    # весняною засухою, і це ДІЄВИЙ вимір для РЕАЛІЗОВАНОГО читання:
    # він пояснює, що вийшло. Весна врожайного року настає після сівби,
    # тому карати нею рішення на дату сівби заборонено (`W15`, `D24`), і
    # ex-ante читання бере не це число, а частоту дефіциту.
    весна = (контекст or {}).get("rape_spring") or {}
    return {
        "rape_spring_relative_rain": весна.get("actual_relative"),
        "rape_spring_relative_rain_is_outcome_weather": True,
        "rape_spring_deficit_frequency_is_what_was_knowable_at_sowing":
            весна.get("deficit_frequency"),
        "growing_season_precipitation_mm": клімат.get("precipitation_mm"),
        "season_et0_mm": клімат.get("et0_mm"),
        "heat_sum_above_10": клімат.get("heat_sum_above_10"),
        "solar_radiation_mj_m2": клімат.get("solar_radiation_mj_m2"),
        "days_tmax_over_30": клімат.get("days_tmax_over_30"),
        "cation_exchange_capacity": ґрунт.get("CEC_cmol_kg"),
        "organic_matter_percent": ґрунт.get("organic_matter"),
        "soil_ph": ґрунт.get("pH"),
        "soil_texture_class": (контекст or {}).get("soil_texture_class"),
        "row_spacing_cm": (контекст or {}).get("row_spacing_cm"),
        "recorded_sowing_date": (контекст or {}).get("recorded_sowing_date"),
        "nitrogen_kg_ha": (контекст or {}).get("nitrogen_kg_ha"),
        "measured_soil_zone_count": (контекст or {}).get(
            "measured_soil_zone_count"),
        "no_stratum_in_this_library_uses_exchange_capacity_as_a_slope": True,
    }


def не_можна_масштабувати(своя, цільова):
    """Чи ці дві основи — РІЗНІ виміряні речі.

    Переводити можна лише між масштабами ОДНІЄЇ речі: насінини на
    гектар і насінини на квадратний метр — те саме посіяне насіння в
    різних одиницях площі. Посіяне насіння й СТОЯННЯ рослин — різні
    речі; чисті живі насінини — третя. Між ними правила немає, і
    вигадувати його тут нікому не дозволено.
    """
    того_самого = (
        {"SOWN_SEEDS_PER_HA", "SOWN_SEEDS_PER_SQ_M"},
        {"ESTABLISHED_PLANTS_PER_HA", "ESTABLISHED_PLANTS_PER_SQ_M"},
    )
    if своя == цільова:
        return False
    return not any(своя in група and цільова in група
                   for група in того_самого)


def _основа(запис_норми):
    """Основа ЗАПИСАНОЇ норми у словнику експертних основ.

    `THOUSAND_SEEDS_PER_HA` — це ті самі посіяні насінини в іншому
    масштабі, тому множник 1000 тут законний: він не міняє виміряної
    РЕЧІ. Кілограми лишаються кілограмами, рослини — рослинами.
    """
    клас = (запис_норми or {}).get("unit_class")
    число = (запис_норми or {}).get("value")
    if число is None:
        return None, None
    if клас == Н.НАСІНИН_ГА:
        return "SOWN_SEEDS_PER_HA", float(число)
    if клас == Н.ТИС_НАСІНИН_ГА:
        return "SOWN_SEEDS_PER_HA", float(число) * 1000.0
    if клас == Н.НАСІНИН_М2:
        return "SOWN_SEEDS_PER_SQ_M", float(число)
    if клас == Н.КГ_ГА:
        return "SOWN_KG_PER_HA", float(число)
    if клас == Н.РОСЛИН_ГА:
        return "ESTABLISHED_PLANTS_PER_HA", float(число)
    return None, None


def поверхня_майбутнього(модель_запис, умови_сезому, страта, норма,
                        основа, база, проксі_чому):
    """Чутливість для МИНУЛИХ умов через названий інтервал норми.

    Сумісний ключ payload `forward_response_surface` збережений, але
    обчислення спирається на вже реалізовані умови та Y0. Це не
    прогноз відгуку наступного сезону й не заповнює майбутню клітину.

    Точки тут НАЗВАНІ, а не згенеровані сіткою: межі довідки умов,
    сама записана норма й межі перевіреної опори. Крок сітки був би
    вигаданим параметром, а названа точка — ні.
    """
    м = модель_запис.get("expert_model") or {}
    дов = страта.get("condition_reference") or {}
    опора = м.get("support") or {}
    точки = [
        ("THE_RECORDED_RATE", норма,
         "what this field actually sowed"),
        ("THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE", дов.get("low"),
         "the lower edge of the band this stratum's source recommends"),
        ("THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE", дов.get("high"),
         "the upper edge of that band"),
        ("THE_LOW_EDGE_OF_THE_TESTED_SUPPORT", опора.get("low"),
         "the lowest rate the source actually tested; shown as an extreme "
         "sensitivity, not as a candidate practice"),
        ("THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT", опора.get("high"),
         "the highest rate the source actually tested; shown as an extreme "
         "sensitivity, not as a candidate practice"),
    ]
    поверхня, бачені = [], set()
    for імʼя, значення, чому in точки:
        if не_число(значення):
            continue
        ключ = round(float(значення), 6)
        if ключ in бачені:
            continue
        бачені.add(ключ)
        читання = Н.експертний_відгук(модель_запис, умови_сезому, норма,
                                      float(значення), основа)
        рядок = {
            "point": імʼя,
            "rate": float(значення),
            "rate_basis": основа,
            "why_this_point_is_named": чому,
            "state": читання.get("state"),
        }
        if (читання.get("state") == "EXPERT_RESPONSE_ESTIMATED"
                and база is not None):
            for к, суфікс in (("low", "_low"), ("central", ""),
                              ("high", "_high")):
                рядок["signed_delta_y%s_t_ha" % суфікс] = round(
                    float(база) * float(читання["relative_%s" % к]), 6)
        else:
            рядок["why_no_number_here"] = читання.get("why")
        поверхня.append(рядок)
    числові = [р["signed_delta_y_t_ha"] for р in поверхня
               if р.get("signed_delta_y_t_ha") is not None]
    return {
        "forward_response_surface": поверхня,
        "surface_points_are_named_rates_not_a_generated_grid": True,
        "surface_has_an_upside": any(ч > 1e-9 for ч in числові),
        "surface_has_a_downside": any(ч < -1e-9 for ч in числові),
        "a_downside_is_not_clipped_to_zero": True,
        "support_edges_are_extreme_sensitivities_not_candidate_practices":
            True,
        # ── БАЗА МАЙБУТНЬОГО · НАЗВАНА ПРОКСІ, НЕ ОЧІКУВАНИЙ УРОЖАЙ ──
        "forward_baseline": {
            "value_t_ha": база,
            "what_it_is": "THE_MEASURED_Y0_OF_THE_SEASON_THAT_ALREADY_"
                          "HAPPENED",
            "is_a_historical_proxy_not_an_expected_future_yield": True,
            "why_it_is_used_anyway": proxy_чому(проксі_чому),
            "its_uncertainty": (
                "a future season's yield on this field is unknown: weather, "
                "genotype and management will all differ. Every tonne figure "
                "on this surface is therefore proportional to a HISTORICAL "
                "yield, and scales with whatever the future yield turns out "
                "to be"),
            "no_future_season_observation_is_used": True,
            "no_forecast_is_implied": True,
        },
    }


def proxy_чому(_):
    return ("it is the only yield this field has actually produced under "
            "known conditions, so it is used as a declared SCALE for a "
            "relative response, never as a prediction of next season's "
            "yield")


def _що_зняло_б(похідне):
    """Що саме зняло б цей блокер · по стану, а не загальним списком."""
    стан = похідне.get("state")
    якщо = ["a measured thousand-seed weight for the actual seed lot"]
    if стан == БЕЗ_ЯКОРЯ_ТКВ:
        return якщо + ["or a verifiable published thousand-seed-weight range "
                       "for this crop, read in its primary source"]
    if стан == ДРУГЕ_ПРИПУЩЕННЯ_БЕЗ_ЯКОРЯ:
        return якщо + ["and an anchored %s, since the chain from a mass has "
                       "two unknowns here"
                       % (похідне.get("second_assumption") or "second "
                          "conversion fraction")]
    if стан == ПОХІДНЕ_НА_МЕЖІ:
        return якщо + ["a narrower thousand-seed-weight range would decide "
                       "this field one way or the other"]
    if стан == ПОХІДНЕ_ПОЗА:
        return ["nothing about this farm's records would unblock it: the "
                "recorded mass implies a stand outside what the source "
                "tested under EVERY thousand-seed weight it allows. What "
                "would help is a source whose tested support covers this "
                "region of practice"]
    return якщо


def виміряна_ткв(запис_норми):
    """ФАКТИЧНА МТН партії з журналу, або `None` із причиною.

    `D18` говорить саме про ФАКТИЧНУ МТН, а правило даних книги задає її
    базис як «г/1000; дата/партія». Тому число без партії й дати тут не
    приймається: історичний факт — це вимір КОНКРЕТНОЇ партії, яку
    висіяли, а не середня МТН культури.
    """
    запис = (запис_норми or {}).get("thousand_seed_weight") or {}
    брак = [о for о in ОЗНАКИ_ВИМІРЯНОЇ_ТКВ if запис.get(о) in (None, "")]
    if брак or не_число(запис.get("value_g")):
        return None, {
            "state": БЕЗ_ВИМІРЯНОЇ_ТКВ,
            "measured_tsw_is_present": False,
            "what_is_missing": брак or ["value_g"],
            "required_fields": list(ОЗНАКИ_ВИМІРЯНОЇ_ТКВ),
            "why": "фактичної МТН висіяної партії в журналі немає. Книга "
                   "задає цей показник як «г/1000; дата/партія», тому "
                   "значення без партії й дати не є тим виміром, про який "
                   "говорить D18",
            "an_expert_tsw_does_not_restore_a_historical_fact": True,
        }
    return float(запис["value_g"]), {
        "state": "MEASURED_TSW_PRESENT",
        "measured_tsw_is_present": True,
        "value_g": float(запис["value_g"]),
        "lot": запис.get("lot"),
        "measured_on": запис.get("measured_on"),
        "method": запис.get("method"),
    }


def похідна_кількість(модель, маса_кг_га, ткв_виміряна=None):
    """Похідний ІНТЕРВАЛ кількості з маси · окрема оцінка, не вимір.

    Повертає словник, який завжди каже, що саме сталося: інтервал цілий
    у опорі, цілий поза нею, на межі, або перетворення неможливе через
    брак якоря. Числа без інтервалу тут не буває: уся суть дозволу
    Власника в тому, що невизначеність ПРОНОСИТЬСЯ, а не ховається.

    Ніякого середнього значення як «відповіді». Середина показується
    лише як орієнтир усередині інтервалу, і підписана саме так.
    """
    п = (модель.get("derived_rate_conversion") or {})
    основа = модель.get("rate_basis")
    опора = модель.get("support") or {}
    базове = {
        "state": None,
        "recorded_mass_kg_per_ha": маса_кг_га,
        "recorded_unit_is_preserved_as_recorded": True,
        "target_basis": основа,
        "is_a_measured_seed_count": False,
        "is_a_separate_derived_low_estimate": True,
        "evidence_strength": "LOW",
        "permitted_by": п.get("permitted_by"),
    }
    ткв = п.get("thousand_seed_weight") or {}
    if не_число(ткв_виміряна):
        низ_т, верх_т = ткв.get("assumed_low_g"), ткв.get("assumed_high_g")
        базове["rests_on_an_assumed_tsw_not_a_measured_one"] = True
        базове["may_produce_a_historical_number"] = False
        базове["why_not"] = (
            "D18 · «Норма в кг/га без фактичної МТН: історична оцінка "
            "норми / ΔY / UAH — порожня з причиною». Інтервал нижче "
            "показується, щоб було видно, ЩО саме неможливо, а не щоб із "
            "нього вийшло число")
    else:
        # ВИМІРЯНА МТН — це не припущення, а перетворення одиниці. Тоді
        # «інтервал» звужується до точки, і право на історичне число є.
        низ_т = верх_т = float(ткв_виміряна)
        базове["rests_on_an_assumed_tsw_not_a_measured_one"] = False
        базове["may_produce_a_historical_number"] = True
        базове["measured_tsw_g"] = float(ткв_виміряна)
        базове["why"] = ("МТН висіяної партії виміряна, тому переведення "
                         "масової норми в кількість — перетворення одиниці, "
                         "а не підстановка припущення")
    if не_число(низ_т) or не_число(верх_т):
        return dict(базове, state=БЕЗ_ЯКОРЯ_ТКВ, why=p_чому(п),
                    no_count_is_derived_without_an_anchor=True)
    друге = п.get("second_assumption_required") or {}
    ч_низ, ч_верх = друге.get("assumed_low"), друге.get("assumed_high")
    якщо_друге = bool(друге)
    if якщо_друге and (не_число(ч_низ) or не_число(ч_верх)):
        return dict(базове, state=ДРУГЕ_ПРИПУЩЕННЯ_БЕЗ_ЯКОРЯ,
                    second_assumption=друге.get("what"),
                    why=друге.get("why_absent"),
                    no_count_is_derived_with_two_unknowns=True)
    # НАСІНИН НА ГЕКТАР із маси: кг/га → г/га → поділити на ТКВ у грамах
    # за тисячу → помножити на тисячу. Більша ТКВ дає МЕНШЕ насінин.
    маса_г = float(маса_кг_га) * 1000.0
    на_га = {"high_count": маса_г / float(низ_т) * 1000.0,
             "low_count": маса_г / float(верх_т) * 1000.0}
    def _у_основу(на_гектар):
        якщо_м2 = на_гектар / 10000.0
        if основа == "SOWN_SEEDS_PER_HA":
            return на_гектар
        if основа == "SOWN_SEEDS_PER_SQ_M":
            return якщо_м2
        if основа == "ESTABLISHED_PLANTS_PER_HA":
            return на_гектар
        if основа in ("ESTABLISHED_PLANTS_PER_SQ_M",
                      "PURE_LIVE_SEEDS_PER_SQ_M"):
            return якщо_м2
        return None
    низ = _у_основу(на_га["low_count"])
    верх = _у_основу(на_га["high_count"])
    if низ is None or верх is None:
        return dict(базове, state=БЕЗ_ЯКОРЯ_ТКВ,
                    why="the model basis %s is not a count this conversion "
                        "knows how to reach from a mass" % основа)
    if якщо_друге:
        низ, верх = низ * float(ч_низ), верх * float(ч_верх)
    низ, верх = round(min(низ, верх), 3), round(max(низ, верх), 3)
    о_низ, о_верх = float(опора["low"]), float(опора["high"])
    if верх < о_низ or низ > о_верх:
        стан = ПОХІДНЕ_ПОЗА
    elif низ >= о_низ and верх <= о_верх:
        стан = ПОХІДНЕ_В_ОПОРІ
    else:
        стан = ПОХІДНЕ_НА_МЕЖІ
    return dict(
        базове,
        state=стан,
        derived_low=низ,
        derived_high=верх,
        derived_midpoint_is_only_a_pointer_inside_the_interval=round(
            (низ + верх) / 2.0, 3),
        support_low=о_низ,
        support_high=о_верх,
        thousand_seed_weight_assumed_g=[низ_т, верх_т],
        thousand_seed_weight_source=ткв.get("source"),
        thousand_seed_weight_doi=ткв.get("source_doi"),
        thousand_seed_weight_url=ткв.get("source_url"),
        thousand_seed_weight_primary_source_read=ткв.get(
            "primary_source_read"),
        what_the_tsw_source_does_not_give=ткв.get(
            "what_the_source_does_not_give"),
        second_assumption=друге.get("what"),
        second_assumption_range=([ч_низ, ч_верх] if якщо_друге else None),
        second_assumption_source=друге.get("source"),
        the_interval_is_the_answer_not_its_midpoint=True,
        uncertainty_is_propagated_across_the_whole_assumed_range=True,
        why_this_state=_чому_стан(стан, низ, верх, о_низ, о_верх, основа),
    )


def p_чому(перетворення):
    """Причина, чому похідна кількість неможлива · з реєстру."""
    return (перетворення.get("why")
            or "no thousand-seed-weight anchor is declared for this crop")


def _чому_стан(стан, низ, верх, о_низ, о_верх, основа):
    якщо = ("the derived count interval %.1f-%.1f %s" % (низ, верх, основа))
    if стан == ПОХІДНЕ_В_ОПОРІ:
        return (якщо + " lies wholly inside the tested support %.1f-%.1f, so "
                "the model may be evaluated on it as a LOW derived estimate"
                % (о_низ, о_верх))
    if стан == ПОХІДНЕ_ПОЗА:
        return (якщо + " lies wholly OUTSIDE the tested support %.1f-%.1f. "
                "Under every thousand-seed weight the anchor allows, this "
                "recorded mass implies a stand the source never tested, so "
                "the model is not evaluated and is not extrapolated"
                % (о_низ, о_верх))
    return (якщо + " STRADDLES the support boundary %.1f-%.1f: the assumed "
            "thousand-seed weight alone decides whether the field is inside "
            "the tested range. A conversion that cannot decide does not get "
            "to produce a number" % (о_низ, о_верх))


def придатність(модель, страта, умови_сезону):
    """Що страта СПРАВДІ використовує, що лише прочитано, чого бракує.

    Нічого не множиться й не додається. Рівень придатності рахується з
    ФАКТІВ: ключі умови страти — це виміри, якими модель користується;
    усе інше з `умови()` прочитано для аудиту й у точкову оцінку не
    входить; частина з прочитаного на цьому поле-сезоні ще й відсутня.

    Причина, ЧОМУ вимір не використовується, приходить із реєстру, а не
    з цього файлу: інакше вона була б думкою коду, а не версійованим
    твердженням бібліотеки.
    """
    службові = {
        "no_stratum_in_this_library_uses_exchange_capacity_as_a_slope"}
    прочитані = [к for к in (умови_сезону or {}) if к not in службові]
    використані = sorted((страта.get("condition") or {}).keys())
    чому = (модель.get("why_these_read_dimensions_are_not_used") or {})
    поза = []
    for к in sorted(прочитані):
        if к in використані:
            continue
        поза.append({
            "dimension": к,
            "value_on_this_field_season": (умови_сезону or {}).get(к),
            "is_present": (умови_сезону or {}).get(к) is not None,
            "why_the_model_cannot_use_it": чому.get(
                к, "no stratum of this model declares a condition on it, and "
                   "no source in this library estimated a slope for it"),
        })
    відсутні = [п["dimension"] for п in поза if not п["is_present"]]
    if not поза:
        рівень = ПОВНА_ПРИДАТНІСТЬ
    elif len(відсутні) * 2 >= len(прочитані):
        рівень = СЛАБКА_ПРИДАТНІСТЬ
    else:
        рівень = ЧАСТКОВА_ПРИДАТНІСТЬ
    return {
        "input_applicability": рівень,
        "dimensions_the_stratum_uses": використані,
        "dimensions_read_but_outside_the_model": поза,
        "dimensions_absent_on_this_field_season": відсутні,
        # ГОЛОВНЕ ТВЕРДЖЕННЯ: смуга чутливості НЕ покриває те, чого
        # модель не використовує. Сказати це прямо — не те саме, що
        # порахувати, і саме цього координатор і просив.
        "sensitivity_span_does_not_cover": [п["dimension"] for п in поза],
        "the_span_covers_only_the_dimensions_the_stratum_uses": True,
        "no_widening_factor_was_invented_for_the_unmodelled_dimensions": True,
        "unmodelled_dimensions_did_not_move_the_point_estimate": True,
        "why_they_did_not_move_it": (
            "a dimension no source in this library estimated a slope for "
            "cannot move a number without that slope being invented. The "
            "limit is disclosed here instead of being hidden inside the "
            "estimate"),
    }


# ── ТРИ РІЗНІ РЕЧІ, ЯКІ ЖИЛИ В ОДНІЙ СМУЗІ ──────────────────────────────
#
# Знайдено незалежною перевіркою, і знахідка справедлива. `condition_
# reference` частини культур описує ЛИШЕ крайні ВИПРОБУВАНІ дози — у
# озимого ріпаку це 100 000-1 600 000 посіяних насінин/га, шістнадцяти-
# кратний розмах. А присуд користувався входженням у цю смугу як
# доказом «норма придатна, недобору не приписується». Тобто межі
# досліду працювали як смуга доброї практики.
#
# Тепер розділено три речі, і жодна не виводиться з іншої:
#
#   1 · ОБЛАСТЬ ЧИСЛОВОЇ ОПОРИ · де модель узагалі вміє рахувати. Це
#       випробувана опора, і входження в неї дозволяє РОЗРАХУНОК;
#   2 · АГРОНОМІЧНИЙ ОРІЄНТИР · смуга, яку джерело САМО радить для
#       оголошених умов, із власною підставою. Лише входження в НЕЇ є
#       агрономічним твердженням про придатність;
#   3 · ЕФЕКТ КОНКРЕТНОЇ ПАРИ `A/B` · число проти названої
#       альтернативи, і воно не є присудом про придатність.
#
# Де орієнтира немає, він не вигадується: присуд придатності прямо
# оголошується НЕ ВИНЕСЕНИМ, а числовий контраст лишається доступним.
# Константа живе в `наука` поруч із рештою присудів: другого визначення
# того самого стану не буває. Тут — рівно псевдонім, як у `ПРИДАТНА`.
ОРІЄНТИРА_НЕМА = Н.ОРІЄНТИРА_НЕМА


def рід_довідки(страта):
    """Чим є `condition_reference` цієї страти · оголошенням, не рядком.

    ЗАКРИТО ЗА ЗАМОВЧУВАННЯМ: страта, яка роду не оголошує, НЕ
    вважається рекомендацією. Інакше запис, доданий завтра без
    оголошення, мовчки повернув би присуд придатності, який цей ремонт
    і закриває.
    """
    дов = страта.get("condition_reference") or {}
    рід = дов.get("reference_kind")
    return (рід if рід in (Н.РЕКОМЕНДОВАНА_СМУГА, Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ)
            else Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ)


def орієнтир(страта):
    """Агрономічний орієнтир цієї страти · або названа його відсутність."""
    дов = страта.get("condition_reference") or {}
    рід = рід_довідки(страта)
    є = рід == Н.РЕКОМЕНДОВАНА_СМУГА
    return {
        "exists": є,
        "kind": рід,
        "low": дов.get("low") if є else None,
        "high": дов.get("high") if є else None,
        "unit": дов.get("unit"),
        "justification": дов.get("agronomic_justification") if є else None,
        "why_absent": (None if є else (
            дов.get("why_no_agronomic_reference")
            or "страта не оголошує рекомендованої смуги, і вигадувати її "
               "тут нема з чого")),
        "membership_is_an_agronomic_statement": є,
        "the_tested_span_is_not_a_band_of_good_practice": not є,
    }


def область_опори(модель_запис, страта):
    """Де модель має ЧИСЛОВУ опору · і що саме це дозволяє."""
    м = модель_запис.get("expert_model") or {}
    опора = м.get("support") or {}
    return {
        "low": опора.get("low"),
        "high": опора.get("high"),
        "unit": м.get("rate_basis"),
        "what_membership_licenses": (
            "РОЗРАХУНОК контрасту проти названої альтернативи всередині "
            "випробуваної опори, без екстраполяції"),
        "what_membership_does_not_license": (
            "присуд про придатність записаної норми. Випробувана опора — "
            "це межі досліду, а не смуга доброї практики"),
        "extrapolation_beyond_the_support_is_forbidden": True,
    }


def присуд(страта, норма):
    """ПРИСУД про записану норму проти ДОВІДКИ УМОВ цієї страти.

    Повертає `(присуд, край, чому)`. `край` — найближча межа довідки,
    проти якої рахується величина, або `None`, коли захищуваної
    величини немає взагалі.

    Три випадки, і жоден не підмінюється іншим:

    · норма ВСЕРЕДИНІ довідки → придатна. Числа немає, і це НЕ нуль
      ефекту: це відсутність підстав називати суму. Координатор просив
      цих двох не плутати;
    · норма НИЖЧЕ довідки → величина рахується проти нижньої межі;
    · норма ВИЩЕ довідки → величина рахується проти верхньої межі лише
      якщо верхній бік кривої справді тримає кару. Де він оголошений
      плато, кари немає, і це сказано словами, а не намальовано нулем.
    """
    дов = страта.get("condition_reference") or {}
    низ, верх = float(дов["low"]), float(дов["high"])
    if низ <= норма <= верх:
        # ── ВСЕРЕДИНІ ЧОГО САМЕ · І ЩО З ЦЬОГО ВИПЛИВАЄ ─────────────
        #
        # Входження в РЕКОМЕНДОВАНУ смугу є агрономічним твердженням:
        # джерело само радить ці норми для оголошених умов. Входження в
        # ДВА ВИПРОБУВАНІ ПЛЕЧА не є ним зовсім — це межі досліду.
        if рід_довідки(страта) != Н.РЕКОМЕНДОВАНА_СМУГА:
            return ОРІЄНТИРА_НЕМА, None, (
                "записана норма лежить усередині смуги, яку джерело "
                "ВИПРОБУВАЛО, і це дозволяє рахувати контраст проти "
                "названої альтернативи. Але рекомендованої смуги для цієї "
                "страти джерело не друкує, тому придатність самої норми "
                "НЕ ОЦІНЮЄТЬСЯ: ні як придатна, ні як непридатна. "
                "Можливий недобір від рішення про норму цим не "
                "виключений — він лишається невідомим")
        return ПРИДАТНА, None, (
            "the recorded rate lies inside the condition reference for the "
            "stratum this field-season matched, and that reference is the "
            "band the named source itself RECOMMENDS for these declared "
            "conditions, so the rate itself is not what held this season "
            "back. No positive amount is claimed: a suitable rate earns no "
            "quantified credit from this model, and that is NOT the same "
            "statement as a zero effect")
    if норма < низ:
        return НИЖЧЕ_ДОВІДКИ, низ, (
            "the recorded rate lies BELOW the condition reference, and the "
            "model holds an under-seeding deficit on that side")
    кара = страта.get("deficit_above_optimum")
    if кара is None or float(кара) <= 0.0:
        # Координатор назвав цей стан окремо: відгук ПЛОСКИЙ. Позиція
        # («вище довідки») не губиться — вона їде поруч, бо це інша
        # річ, ніж сам присуд.
        return ВІДГУК_ПЛОСКИЙ, None, (
            "the recorded rate lies ABOVE the condition reference, but this "
            "stratum declares the upper side of its curve a PLATEAU: the "
            "source observed no decline there. The response is FLAT on this "
            "side, which is a statement about the source's resolution, not "
            "a proven zero and not a claim that the rate was fine")
    return ВИЩЕ_ДОВІДКИ, верх, (
        "the recorded rate lies ABOVE the condition reference, and the model "
        "holds an over-seeding deficit on that side")


def _чутливість_край(страта, записана):
    """Дальший край ДОВІДКИ УМОВ — помічена чутливість, а не висновок.

    Координатор прямо заборонив народжувати вигідну суму автоматичним
    вибором свідомо гіршого протилежного краю. Тому цей край більше НЕ
    дає первинного числа. Він лишається як ПІДПИСАНА чутливість: куди
    рухається модельний відгук, якщо норма піде до дальшої межі
    довідки. Це риск-читання, а не доказ, що записане рішення щось
    заробило.

    Повертає `None`, коли записана норма збігається з дальшим краєм:
    чутливості там немає, і вигадувати її нема з чого.
    """
    дов = страта.get("condition_reference") or {}
    низ, верх = float(дов["low"]), float(дов["high"])
    край = верх if abs(записана - низ) <= abs(записана - верх) else низ
    return None if abs(край - записана) < 1e-9 else край


# ── НАЗВАНІ АЛЬТЕРНАТИВИ · ПІДСТАВА ПЕРЕД ЗНАКОМ ────────────────────────
#
# Приймання Власника, пункт 3: «Вибирати обґрунтовану альтернативу за
# контекстом ДО оцінки знака… Не підбирати контроль під бажаний знак.»
#
# Перелік НАЗВАНИЙ і фіксований. Він не залежить ні від того, що вийде,
# ні від того, що хотілося б: кожна точка має власне імʼя, власну
# підставу й власний стан придатності, а обчислюються ВСІ. Фільтра за
# знаком тут немає й бути не може.
#
# Той самий порядок, що в методичному пакеті
# `2026-10-12.5/compare_controls.py`: «Named endpoints declared before
# calculation, never selected by effect sign», і
# `chosen_universal_reference: null` — універсального контролю для
# культури не обирається.
НАЗВАНІ_АЛЬТЕРНАТИВИ = (
    ("THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE",
     "нижня межа смуги, яку named джерело рекомендує для цієї страти",
     "SOURCE_RECOMMENDED_FOR_THIS_STRATUM"),
    ("THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE",
     "верхня межа тієї самої смуги",
     "SOURCE_RECOMMENDED_FOR_THIS_STRATUM"),
    ("THE_STRATUM_CURVE_ANCHOR",
     "якір кривої цієї страти · НЕ доведений оптимум цього поля",
     "CURVE_ANCHOR_NOT_A_PROVEN_FIELD_OPTIMUM"),
    ("THE_LOW_EDGE_OF_THE_TESTED_SUPPORT",
     "найнижча норма, яку джерело справді випробувало",
     "EXTREME_SENSITIVITY_NOT_A_CANDIDATE_PRACTICE"),
    ("THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT",
     "найвища норма, яку джерело справді випробувало",
     "EXTREME_SENSITIVITY_NOT_A_CANDIDATE_PRACTICE"),
)


def _мтн_сценарій(модель_запис, страта, похідне, основа, умови, факт):
    """ОКРЕМИЙ умовний сценарій на МОДЕЛЬОВАНІЙ М1000.

    Приймання Власника, пункт 4: «Відсутність виміру має лишати
    фактичний канал UNKNOWN, але НЕ автоматично вимикати дозволений
    окремий сценарій.»

    Тому фактичний канал тут не торкається зовсім: `D18` лишається, і
    `may_produce_a_historical_number` далі хибне. Цей сценарій — інший
    канал, і він прямо каже:

      · записану масу збережено як записано;
      · М1000 ПРИПУЩЕНА, з джерелом, смугою й роллю;
      · похідна кількість показана з інтервалом, не точкою;
      · невизначеність М1000 пронесена НАСКРІЗЬ у ΔY, а не схована
        серединою інтервалу.

    Де інтервал ПЕРЕТИНАЄ межу опори, оцінюється лише та його частина,
    яка справді в опорі, і називається підсмуга М1000, яка її дає. Це
    не екстраполяція: модель рахується всередині своєї опори. Де
    інтервал цілком поза опорою, числа немає й бути не може.
    """
    м = модель_запис.get("expert_model") or {}
    дов = страта.get("condition_reference") or {}
    низ, верх = похідне.get("derived_low"), похідне.get("derived_high")
    о_низ, о_верх = похідне.get("support_low"), похідне.get("support_high")
    спільне = {
        "is_a_modelled_input_scenario": True,
        "is_not_the_factual_channel": True,
        "factual_channel_remains_unknown_under_d18": True,
        "substituting_an_assumption_does_not_make_the_tsw_measured": True,
        "produces_no_canonical_money": True,
        "produces_no_p2_booking": True,
        "recorded_mass_is_kept_as_recorded": похідne_маса(похідне),
        "assumed_tsw_g": похідне.get("thousand_seed_weight_assumed_g"),
        "assumed_tsw_role": ((м.get("derived_rate_conversion") or {})
                             .get("thousand_seed_weight") or {}).get("role"),
        "assumed_tsw_source_url": ((м.get("derived_rate_conversion") or {})
                                   .get("thousand_seed_weight") or {}).get(
                                       "source_url"),
        "derived_count_interval": [низ, верх],
        # ── ОДИНИЦЯ ПОХІДНОЇ КІЛЬКОСТІ · БАЗИС МОДЕЛІ, НЕ ЗАПИСУ ─────
        #
        # ЗНАЙДЕНО ПРИ ПІДКЛЮЧЕННІ ДО ЕКРАНА, І ЦЕ БУВ МІЙ ВЛАСНИЙ
        # ДЕФЕКТ. Тут стояла `основа` — базис ЗАПИСАНОЇ норми, тобто
        # `KG_PER_HA`. Інтервал же виражений у кількості насінин, у
        # базисі МОДЕЛІ. Підпис казав «кг/га» над числом 5 555 555, і
        # це рівно той тихий знак рівності між базисами, який `D19`
        # забороняє. Записана маса лишається в кілограмах окремим
        # ключем і нікуди не переводиться.
        "derived_count_unit": похідне.get("target_basis")
                              or м.get("rate_basis"),
        "recorded_mass_unit": основа,
        "the_derived_count_and_the_recorded_mass_are_different_bases": True,
        "formula": (м.get("derived_rate_conversion") or {}).get("formula"),
        "a_confirmed_lot_value_replaces_this_assumption": True,
    }
    if (any(Н.не_число(x) or not math.isfinite(x)
            for x in (низ, верх, о_низ, о_верх))
            or низ > верх or о_низ > о_верх):
        return dict(спільне, state="NO_DERIVED_INTERVAL_SO_NO_SCENARIO",
                    signed_delta_y_t_ha=None, conditional_span_t_ha=None,
                    why="похідного інтервалу немає, тому сценарій ні на "
                        "чому будувати")
    if (похідне.get("state") == ПОХІДНЕ_ПОЗА
            or верх < о_низ or низ > о_верх):
        return dict(спільне, state="DERIVED_INTERVAL_IS_WHOLLY_OUTSIDE_THE_"
                                   "SUPPORT_SO_NO_SCENARIO",
                    signed_delta_y_t_ha=None, conditional_span_t_ha=None,
                    why="цілий похідний інтервал лежить поза випробуваною "
                        "опорою моделі. Порахувати там означало б "
                        "екстраполювати, а не оцінити")
    # Частина інтервалу, яка СПРАВДІ в опорі.
    в_низ, в_верх = max(низ, о_низ), min(верх, о_верх)
    # Яка підсмуга М1000 дає цю частину. Більша М1000 дає МЕНШЕ насінин,
    # тому межі міняються місцями.
    маса = похідne_маса(похідне)
    підсмуга = None
    if маса:
        г = float(маса) * 1000.0 * (1.0 if основа == "SOWN_SEEDS_PER_HA"
                                    else 1.0)
        підсмуга = [round(г / в_верх * 1000.0, 3),
                    round(г / в_низ * 1000.0, 3)] if в_низ and в_верх else None
    # For a fixed B, f(B)/f(A)-1 is monotone in positive f(A).
    # The implemented curve is piecewise linear or two-sided quadratic:
    # extrema occur at interval edges, response knots or the curve anchor.
    # This is an exact finite set for those shapes, not a sampled grid.
    точки = {
        float(в_низ): "DERIVED_LOW_COUNT_CLIPPED_TO_SUPPORT",
        float(в_верх): "DERIVED_HIGH_COUNT_CLIPPED_TO_SUPPORT",
    }
    вузли = ([(float(x), "INTERIOR_RESPONSE_KNOT")
               for x, _ in страта["response_points"]]
              if страта.get("response_points") else
              [(страта.get("optimum_rate"), "INTERIOR_CURVE_ANCHOR")])
    for значення, імʼя in вузли:
        if not Н.не_число(значення) and в_низ < float(значення) < в_верх:
            точки[float(значення)] = імʼя
    ефекти, альтернативи = [], []
    рід = рід_довідки(страта)
    придатність_альт = ("SOURCE_RECOMMENDED_FOR_THIS_STRATUM"
                        if рід == Н.РЕКОМЕНДОВАНА_СМУГА
                        else "TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION")
    for альт_імʼя, альт in (("THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE",
                             дов.get("low")),
                            ("THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE",
                             дов.get("high"))):
        рядок = {
            "alternative": альт_імʼя, "alternative_rate": альт,
            "alternative_applicability": придатність_альт,
            "tsw_only_span_t_ha": None, "conditional_span_t_ha": None,
            "relative_span": None,
            "covers_the_whole_supported_interval": False,
        }
        if Н.не_число(альт):
            альтернативи.append(dict(
                рядок, state="ALTERNATIVE_IS_NOT_DECLARED_BY_THIS_STRATUM"))
            continue
        для_альт = []
        for значення, імʼя in sorted(точки.items()):
            # Identity A=B is a computed zero inside this interval,
            # not an absent effect. The factual channel remains UNKNOWN.
            відгук = Н.експертний_відгук(
                модель_запис, умови, значення, float(альт),
                м.get("rate_basis"))
            ефект = {
                "derived_endpoint": імʼя, "derived_rate": значення,
                "alternative": альт_імʼя, "alternative_rate": альт,
                "alternative_applicability": придатність_альт,
                "state": відгук.get("state"),
                "signed_delta_y_t_ha": None,
                "signed_delta_y_low_t_ha": None,
                "signed_delta_y_high_t_ha": None,
                "is_conditional_on_the_assumed_tsw": True,
            }
            if відгук.get("state") == "EXPERT_RESPONSE_ESTIMATED":
                for ключ in ("relative_low", "relative_central", "relative_high"):
                    ефект[ключ] = відгук[ключ]
                ефект["sensitivity_multipliers"] = відгук["sensitivity_multipliers"]
                ефект["state"] = ("MODELLED_PAIR_EFFECT_ESTIMATED"
                                   if факт is not None else БЕЗ_ВРОЖАЮ)
                if факт is not None:
                    ефект["signed_delta_y_t_ha"] = round(
                        float(факт) * відгук["relative_central"], 6)
                    межі = [round(float(факт) * відгук[к], 6)
                            for к in ("relative_low", "relative_high")]
                    ефект["signed_delta_y_low_t_ha"] = min(межі)
                    ефект["signed_delta_y_high_t_ha"] = max(межі)
            else:
                ефект["why"] = відгук.get("why")
            для_альт.append(ефект)
        ефекти.extend(для_альт)
        # A refused interior point invalidates a full-interval envelope.
        # Retain the refusal and the valid individual evaluations.
        повний = all("relative_central" in к for к in для_альт)
        рядок["covers_the_whole_supported_interval"] = повний
        рядок["state"] = ("MODELLED_PAIR_EFFECT_ESTIMATED"
                           if повний and факт is not None else
                           БЕЗ_ВРОЖАЮ if повний else
                           "SUPPORTED_INTERVAL_NOT_FULLY_ESTIMABLE")
        if повний:
            відносні = [к[ім] for к in для_альт
                        for ім in ("relative_low", "relative_high")]
            рядок["relative_span"] = [min(відносні), max(відносні)]
            if факт is not None:
                центри = [к["signed_delta_y_t_ha"] for к in для_альт]
                межі = [к[ім] for к in для_альт for ім in
                         ("signed_delta_y_low_t_ha", "signed_delta_y_high_t_ha")]
                рядок["tsw_only_span_t_ha"] = [min(центри), max(центри)]
                рядок["conditional_span_t_ha"] = [min(межі), max(межі)]
        альтернативи.append(рядок)
    числа = [ч for а in альтернативи
             for ч in (а["conditional_span_t_ha"] or [])]
    return dict(
        спільне,
        state=("MODELLED_TSW_SCENARIO_ESTIMATED" if числа else
               "MODELLED_TSW_SCENARIO_PRODUCED_NO_NUMBER"),
        interval_was_clipped_to_the_support=(в_низ != низ or в_верх != верх),
        clipped_count_interval=[в_низ, в_верх],
        tsw_subrange_that_puts_the_count_inside_the_support_g=підсмуга,
        why_clipping_is_not_extrapolation=(
            "модель рахується ВСЕРЕДИНІ своєї опори. Відсічено саме ту "
            "частину інтервалу, якої опора не покриває, і названо "
            "підсмугу М1000, яка дає решту"),
        effects_by_derived_endpoint=[к for к in ефекти
                                    if к["derived_endpoint"].startswith("DERIVED_")],
        effects_by_derived_rate=ефекти,
        effects_by_alternative=альтернативи,
        alternatives_must_not_be_summed=True,
        interval_method="CURVE_EDGES_AND_INTERIOR_EXTREMA_WITH_DECLARED_SENSITIVITY",
        interval_method_version="tsw-envelope/1.0.0",
        signed_delta_y_t_ha=None,
        why_no_single_number=(
            "невизначеність М1000 пронесена НАСКРІЗЬ: єдиного числа тут "
            "немає, бо немає єдиної М1000. Середина інтервалу не є "
            "відповіддю й показується лише як орієнтир"),
        conditional_span_t_ha=([min(числа), max(числа)] if числа else None),
        condition_reference_kind=рід,
        span_is_attributable_to_the_tsw_assumption=False,
        aggregate_span_sources=["ASSUMED_TSW", "ALTERNATIVE_CHOICE",
                                "DECLARED_RESPONSE_SENSITIVITY"],
        aggregate_span_is_not_a_single_action_estimate=True,
        a_span_from_an_assumption_is_not_a_confidence_interval=True,
    )


def похідne_маса(похідне):
    """Записана маса, збережена як записано."""
    return (похідне or {}).get("recorded_mass_kg_per_ha")


def _названі_пари(модель_запис, страта, норма, основа, умови, факт):
    """Ефект КОЖНОЇ названої альтернативи проти записаної норми.

    Повертає список, по одному елементу на названу точку. Тотожні
    точки відкидаються з НАЗВАНОЮ причиною, а не тихо: читач мусить
    бачити, що порівняння не відбулось, і чому.

    Жодного вибору «найкращого»: усі пари повертаються разом, і
    складати їх заборонено — це незалежні читання одного рішення.
    """
    м = модель_запис.get("expert_model") or {}
    дов = страта.get("condition_reference") or {}
    опора = м.get("support") or {}
    рід = рід_довідки(страта)
    точки = {
        "THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE": дов.get("low"),
        "THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE": дов.get("high"),
        "THE_STRATUM_CURVE_ANCHOR": страта.get("optimum_rate"),
        "THE_LOW_EDGE_OF_THE_TESTED_SUPPORT": опора.get("low"),
        "THE_HIGH_EDGE_OF_THE_TESTED_SUPPORT": опора.get("high"),
    }
    # ── КРАЙ ДОВІДКИ НЕ Є РЕКОМЕНДАЦІЄЮ, ЯКЩО ДЖЕРЕЛО НЕ РАДИЛО ─────
    #
    # Перелік альтернатив називав обидва краї довідки
    # `SOURCE_RECOMMENDED_FOR_THIS_STRATUM` БЕЗУМОВНО. Там, де смуга —
    # це лише два випробувані плеча, таке твердження просто хибне:
    # джерело там нічого не рекомендує. Підстава тому виводиться з
    # ОГОЛОШЕНОГО роду смуги, а не з назви точки.
    рекомендована = рід == Н.РЕКОМЕНДОВАНА_СМУГА
    КРАЇ_ДОВІДКИ = ("THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE",
                    "THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE")
    із = []
    for імʼя, підстава, придатність_точки in НАЗВАНІ_АЛЬТЕРНАТИВИ:
        значення = точки.get(імʼя)
        if імʼя in КРАЇ_ДОВІДКИ and not рекомендована:
            підстава = ("край смуги, яку джерело лише ВИПРОБУВАЛО: "
                        "рекомендації для цієї страти воно не друкує"
                        + (" (нижній край)" if імʼя == КРАЇ_ДОВІДКИ[0]
                           else " (верхній край)"))
            придатність_точки = "TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION"
        рядок = {
            "alternative": імʼя,
            "alternative_rate": значення,
            "alternative_rate_unit": м.get("rate_basis"),
            "why_this_alternative_is_named": підстава,
            "alternative_applicability": придатність_точки,
            "condition_reference_kind": рід,
            "named_before_any_sign": True,
            "is_not_a_seeder_prescription": True,
            "is_not_a_proven_optimum_for_this_farm": True,
        }
        # Та сама точка під двома іменами · сказано прямо, а не тихо.
        if імʼя in КРАЇ_ДОВІДКИ and not Н.не_число(значення):
            край_опори = опора.get(
                "low" if імʼя == КРАЇ_ДОВІДКИ[0] else "high")
            if (not Н.не_число(край_опори)
                    and abs(float(значення) - float(край_опори)) < 1e-9):
                рядок["coincides_with_the_tested_support_edge"] = True
                рядок["why_two_names_give_one_number"] = (
                    "смуга цієї страти — це і є випробувані плеча, тому "
                    "край довідки й край опори тут та сама точка")
        if Н.не_число(значення):
            із.append(dict(рядок, state="ALTERNATIVE_IS_NOT_DECLARED_BY_THIS_STRATUM",
                           signed_delta_y_t_ha=None,
                           why="страта не оголошує цієї точки, і вигадувати "
                               "її тут нема з чого"))
            continue
        if abs(float(значення) - float(норма)) < 1e-9:
            із.append(dict(
                рядок, state="IDENTICAL_TO_THE_RECORDED_RATE",
                signed_delta_y_t_ha=None,
                this_is_a_degenerate_pair=True,
                why="ця названа точка ЗБІГАЄТЬСЯ із записаною нормою, тому "
                    "пара вироджена: вона дала б нуль тотожно й не була б "
                    "твердженням про норму"))
            continue
        відгук = Н.експертний_відгук(модель_запис, умови, норма,
                                     float(значення), основа)
        if відгук.get("state") != "EXPERT_RESPONSE_ESTIMATED":
            із.append(dict(рядок, state=відгук.get("state"),
                           signed_delta_y_t_ha=None,
                           why=відгук.get("why"),
                           support=відгук.get("support")))
            continue
        if факт is None:
            із.append(dict(рядок, state=БЕЗ_ВРОЖАЮ,
                           signed_delta_y_t_ha=None,
                           relative_central=відгук.get("relative_central"),
                           why="відносний відгук обчислено, але виміряного "
                               "врожаю немає, тому в тонни його масштабувати "
                               "нічим"))
            continue
        значення_тонн = {і: round(float(факт) * float(
            відгук["relative_%s" % і]), 6) for і in ("low", "central", "high")}
        із.append(dict(
            рядок, state="EFFECT_OF_THIS_NAMED_PAIR_ESTIMATED",
            signed_delta_y_t_ha=значення_тонн["central"],
            signed_delta_y_low_t_ha=min(значення_тонн.values()),
            signed_delta_y_high_t_ha=max(значення_тонн.values()),
            relative_central=відгук.get("relative_central"),
            direction=відгук.get("direction"),
            sensitivity_multipliers=відгук.get("sensitivity_multipliers"),
            a_sensitivity_span_is_not_a_confidence_interval=True,
            baseline_yield_t_ha=round(float(факт), 6),
            is_the_effect_of_THIS_pair_only=True,
            may_not_be_summed_with_another_pair=True))
    return із


def _гривня(тонни, ворота):
    ціна = (ворота or {}).get("price_uah_t")
    if тонни is None or not (ворота or {}).get("eligible") or ціна is None:
        return None
    return str((decimal.Decimal(str(тонни)) * decimal.Decimal(str(ціна))
                ).quantize(decimal.Decimal("0.01"),
                           rounding=decimal.ROUND_HALF_UP))


def довідка(група, основа, норма=None):
    """Агрономічна довідка норми В ТІЙ САМІЙ одиниці, що її записали.

    GO §C просить не лишати поле-сезон у тиші там, де число неможливе:
    поруч із НАЗВАНОЮ відмовою мусить стояти довідка в записаній
    одиниці. Довідка нічого не рахує: ні `ΔY`, ні гривні, ні оптимуму.
    Вона каже, що радить джерело, і де стоїть записане число відносно
    цієї смуги — відношення «нижче / у смузі / вище» і ніколи «краще».

    Немає довідки для цієї культури в цій одиниці — повертається
    НАЗВАНА відсутність, а не вигадана смуга.
    """
    смуги = Н.довідкові_смуги(група, основа, Н.ГУСТОТА) if група else []
    if not смуги:
        return {
            "state": Н.БЕЗ_ДОВІДКИ,
            "why": "no advisory sowing-rate reference is declared for this "
                   "crop group in the unit this farm records. Modern "
                   "guidance for this crop is published in seed counts, "
                   "and a mass band is not invented to fill the gap",
            "unit_looked_for": основа,
            "produces_no_yield_response": True,
            "produces_no_money": True,
        }
    з = смуги[0]
    с = з.get("reference_band") or {}
    низ, верх = с.get("low"), с.get("high")
    де = None
    if норма is not None and isinstance(низ, (int, float)) and isinstance(
            верх, (int, float)):
        if float(норма) < float(низ):
            де = "RECORDED_RATE_IS_BELOW_THE_ADVISORY_BAND"
        elif float(норма) > float(верх):
            де = "RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND"
        else:
            де = "RECORDED_RATE_IS_INSIDE_THE_ADVISORY_BAND"
    return {
        "state": "RATE_REFERENCE_IN_THE_RECORDED_UNIT_SHOWN",
        "reference_id": з.get("evidence_id"),
        "reference_version": з.get("model_version"),
        "evidence_strength": з.get("evidence_strength"),
        "client_label_uk": з.get("client_label_uk"),
        "band_low": низ,
        "band_high": верх,
        "band_unit": с.get("unit"),
        "anchored_on": с.get("anchored_on"),
        "why_the_band_is_this_wide": с.get("why_the_band_is_this_wide"),
        "sowing_window_the_recommendation_assumes": с.get(
            "sowing_window_the_recommendation_assumes"),
        "establishment_the_recommendation_assumes": с.get(
            "establishment_the_recommendation_assumes"),
        "source_anchors": з.get("source_anchors"),
        "transfer_limits": з.get("transfer_limits"),
        "where_the_recorded_rate_sits": де,
        # ЦЕ НЕ ПРИСУД. Відношення до смуги — не оцінка практики.
        "sitting_outside_the_band_is_not_a_proven_loss": True,
        "sitting_inside_the_band_is_not_a_proven_gain": True,
        "produces_no_yield_response": True,
        "produces_no_money": True,
        "is_not_a_proven_optimum": True,
        "is_not_a_response_model": True,
        "is_not_a_seeder_prescription": True,
        "unit_is_never_converted": True,
    }


# ── БАЗИС · СЛОВНИК ПРОДУКТУ ПРОТИ СЛОВНИКА КНИГИ ───────────────────────
#
# Це ВИРІВНЮВАННЯ НАЗВ, а не перевід одиниць. Продукт пише
# `SOWN_SEEDS_PER_HA`, книга — `SOWN_PHYSICAL_SEEDS_PER_HA`; за обома
# стоїть одна й та сама виміряна річ: фізично висіяні насінини на
# гектар. Відображення оголошене тут явно саме тому, що тихо зіставляти
# базиси — рівно та помилка, якої вся ця межа й не допускає.
#
# Стояння рослин і схожі насінини сюди НЕ входять: для них у книги свої
# базиси, і господарство їх не записує.
БАЗИС_У_КНИГУ = {
    "SOWN_SEEDS_PER_HA": КН.М.ПОСІЯНІ,
    "ESTABLISHED_PLANTS_PER_HA": КН.М.РОСЛИНИ_ЗБИР,
}
БАЗИС_ВИРІВНЮВАННЯ_ЧОМУ = (
    "SOWN_SEEDS_PER_HA продукту і SOWN_PHYSICAL_SEEDS_PER_HA книги — "
    "одна виміряна річ під двома назвами. Це вирівнювання словника, а не "
    "перевід одиниць: жодне число не множиться й не ділиться")


def _факти_для_книги(контекст, основа):
    """Названі факти поле-сезону у словнику книги."""
    ґрунт = (контекст or {}).get("soil_context") or {}
    return {
        "recorded_basis": БАЗИС_У_КНИГУ.get(основа, основа),
        "cec": ґрунт.get("CEC_cmol_kg"),
        "organic_matter": ґрунт.get("organic_matter"),
        "row_spacing_cm": (контекст or {}).get("row_spacing_cm"),
        "sowing_date": (контекст or {}).get("recorded_sowing_date"),
        "documented_genotype": (контекст or {}).get("documented_genotype"),
        # Генетика йде у книгу ТРЬОМА незалежними ознаками: точна
        # ідентичність для рядків «лише названий генотип», джерельне
        # ФАО для рядків, що обмежують стиглість, і вид/качан для
        # спеціалізацій. Жодна з них не виводиться з іншої.
        "genotype_identity": (контекст or {}).get("genotype_identity"),
        "genotype_characteristics": (контекст or {}).get(
            "genotype_characteristics"),
    }


def оцінити(культура, контекст, запис_норми, знак, ворота, недобір_y4=None):
    """Відповідь норми · для кукурудзи й ріпаку авторитет — КНИГА.

    ОДНА ПРАВДА ПРО ОДНЕ ЧИСЛО. Нижче працює та сама експертна
    бібліотека, що й раніше: вона дає форму відгуку, напрям і
    чутливість. Але для двох культур, якими керує канонічна книга,
    ПРИДАТНІСТЬ записаної норми й ДОВІДКОВА СМУГА беруться з книги, а
    власна смуга бібліотеки прямо позначається як НЕ довідка норми.

    Інакше в продукті жило б дві відповіді на одне питання: опора
    одного якірного досліду проти 37 рядків кукурудзи й 43 рядків
    ріпаку, затверджених Власником.
    """
    if "owner_matrix_v2" in (контекст or {}):
        return оцінити_матрицю_v2(культура, контекст, запис_норми, знак, ворота)
    відповідь = _оцінити_експертно(культура, контекст, запис_норми, знак,
                                    ворота, недобір_y4)
    код = КН.керована(культура)
    if not код:
        return dict(відповідь,
                    rate_authority="EXPERT_RESPONSE_LIBRARY",
                    crop_is_governed_by_the_canonical_workbook=False,
                    why_authority=("канонічна книга керує нормою лише "
                                   "кукурудзи на зерно й озимого ріпаку"))
    основа, норма = _основа(запис_норми)
    факти = _факти_для_книги(контекст, основа)
    ґрунт = (контекст or {}).get("soil_context") or {}
    книга = КН.присуд(культура, норма, факти, {
        "cec": ґрунт.get("CEC_cmol_kg"),
        "organic_matter": ґрунт.get("organic_matter"),
        # ТЕКСТУРА — ДРУГА ПОЛОВИНА ТРИГЕРА `G7`, і без неї поправка
        # на пісок застосовувалась до суглинку. Факт у контексті вже
        # був; у шар поправок він просто не доходив.
        "soil_texture_class": (контекст or {}).get("soil_texture_class"),
        # Ці два не домислюються: відсутнє лишається `None`, і поправка
        # без тригера не застосовується.
        "weather_limiting": (контекст or {}).get("weather_limiting"),
        "establishment_risk_defensible": (контекст or {}).get(
            "establishment_risk_defensible"),
    })
    # ── ЧУТЛИВІСТЬ ПРИСУДУ ДО УМОВ · §10 ────────────────────────────
    #
    # Показує, який МЕХАНІЗМ справді рухає присуд книги на цьому
    # поле-сезоні, а який не оцінюється зовсім. Жодного відсотка,
    # жодної ваги, жодної гривні: зміна придатності — не зміна тонн.
    чутливість = КН.чутливість_умов(
        культура, норма, факти,
        {"cec": ґрунт.get("CEC_cmol_kg"),
         "organic_matter": ґрунт.get("organic_matter"),
         "soil_texture_class": (контекст or {}).get("soil_texture_class"),
         "weather_limiting": (контекст or {}).get("weather_limiting"),
         "establishment_risk_defensible": (контекст or {}).get(
             "establishment_risk_defensible")},
        альтернативи={"row_spacing_cm": [
            v for v in МІЖРЯДДЯ_D1_СМ
            if (контекст or {}).get("row_spacing_cm") is not None]})
    смуга = відповідь.pop("indicative_band", None)
    overlay = dict(
        відповідь,
        rate_authority=КН.М.версія(),
        crop_is_governed_by_the_canonical_workbook=True,
        why_authority=(
            "книга FF-D1-SEED-MATRIX/1.0 — єдиний авторитет норми цієї "
            "культури. Дві довідки на одне число означали б дві правди"),
        workbook_rate_verdict=книга,
        workbook_condition_sensitivity=чутливість,
        # ПРИСУД — КНИЖКОВИЙ. Експертна бібліотека своєї придатності тут
        # не нав'язує.
        suitability=книга["suitability"],
        why_this_verdict=книга.get("why_this_verdict"),
        workbook_state=книга["state"],
        workbook_rule_id=книга.get("rule_id"),
        workbook_reference_band=книга.get("reference_band"),
        workbook_direction=книга.get("direction"),
        workbook_range_role=книга.get("range_role"),
        basis_vocabulary_alignment={
            "product_basis": основа,
            "workbook_basis": факти["recorded_basis"],
            "is_a_vocabulary_alignment_not_a_unit_conversion": True,
            "why": БАЗИС_ВИРІВНЮВАННЯ_ЧОМУ,
        },
        # ── ВЛАСНА СМУГА БІБЛІОТЕКИ · ЗБЕРЕЖЕНА, АЛЕ РОЗІМЕНОВАНА ────
        #
        # Її не видалено: вона лишається читабельним доказом про форму
        # відгуку й про те, що саме тестувало джерело. Але під ім'ям
        # `indicative_band` її більше немає, бо саме під цим іменем її
        # можна було прочитати як довідку норми.
        expert_band_is_not_the_rate_reference_for_this_crop=True,
        expert_indicative_band_kept_as_evidence_only=смуга,
        why_expert_band_is_not_the_reference=(
            "ця смуга виведена з опори ОДНОГО якірного досліду. Для "
            "культури, якою керує книга, довідкою норми вона бути не "
            "може: інакше поряд із 37 або 43 затвердженими рядками стояв "
            "би другий, ніким не затверджений інтервал"),
        the_expert_library_remains_an_evidence_library=True,
        what_the_expert_library_still_provides=[
            "форму відгуку густоти та її знак",
            "чутливість і межі переносу джерела",
            "зовнішні клітини матриці 2×2",
            "власне ЧИТАННЯ придатності — окремо названим полем, не "
            "замість книжкового присуду",
        ],
        # ── ЧИТАННЯ БІБЛІОТЕКИ · ЗБЕРЕЖЕНЕ, АЛЕ НЕ ГОЛОВНЕ ───────────
        #
        # Видалити його означало б втратити інформацію: бібліотека має
        # власну страту, власні умови й власний присуд, і читач має
        # право їх бачити. Але «авторитет» і «читання» — різні речі:
        # `D25` прямо дозволяє кілька НЕЗАЛЕЖНИХ читань і забороняє їх
        # складати. Головний присуд один, і він книжковий.
        expert_library_suitability=відповідь.get("suitability"),
        expert_library_state=відповідь.get("state"),
        # ── ЧИЙ САМЕ ПРИСУД СТОЇТЬ У КОЖНОМУ ВЕРХНЬОМУ ПОЛІ ──────────
        #
        # Без цих двох рядків читач payload бачив `suitability:
        # SUITABILITY_IS_NOT_ASSESSABLE...` поруч із `state:
        # RECORDED_RATE_IS_SUITABLE...` і не мав як дізнатися, що це
        # ДВА РІЗНІ авторитети: придатність оголошує книга, а стан
        # лишається станом відгуку бібліотеки. Числа не змінюються;
        # змінюється те, що кожне поле тепер названо своїм авторитетом.
        top_level_suitability_authority="CANONICAL_WORKBOOK",
        top_level_state_authority="EXPERT_LIBRARY_RESPONSE_MODEL",
        why_the_two_top_level_fields_have_different_authorities=(
            "`suitability` — присуд книги FF-D1-SEED-MATRIX, єдиного "
            "авторитету норми цієї культури. `state` — стан ВІДГУКУ "
            "експертної бібліотеки, тобто чи порахувалася її модель. "
            "Вони не суперечать одне одному й не складаються: книга "
            "каже про придатність, бібліотека — про форму відгуку"),
        expert_library_why=відповідь.get("why_this_verdict"),
        expert_reading_is_a_second_reading_not_a_second_authority=True,
        the_two_readings_are_never_added_or_averaged=True,
        why_two_readings_are_kept=(
            "D25 · минуле/майбутнє × внутрішні/зовнішні дають чотири "
            "можливі НЕЗАЛЕЖНІ читання, а не суму. Читання бібліотеки "
            "лишається видимим, але придатність записаної норми "
            "оголошує книга"),
    )
    return overlay


def _оцінити_експертно(культура, контекст, запис_норми, знак, ворота,
                        недобір_y4=None):
    """Експертна відповідь бібліотеки · форма відгуку, не авторитет норми."""
    група = Н.група_культури(культура)
    моделі = Н.експертні_моделі(група, Н.ГУСТОТА) if група else []
    базовий = {
        "module_version": ВЕРСІЯ,
        "crop": культура,
        "crop_group": група,
        "client_label_uk": ПІДПИС,
        "is_an_expert_model_not_a_measurement": True,
        "is_a_historical_proven_cause": False,
        "is_a_p2_booking": False,
        "is_canonical_envelope_money": False,
        "is_a_seeder_prescription": False,
        "is_a_return_on_investment": False,
        "summable_with_any_other_stream": False,
    }
    if not моделі:
        return dict(базовий, state=БЕЗ_МОДЕЛІ,
                    suitability=НЕ_ОЦІНЮВАНА,
                    why_this_verdict="no expert response model is declared "
                                     "for this crop group, so the recorded "
                                     "rate cannot be assessed at all",
                    why="no expert response model is declared for this crop "
                        "group in the versioned authority")
    модель_запис = моделі[0]
    м = модель_запис.get("expert_model") or {}
    базовий.update({
        "model_id": модель_запис.get("evidence_id"),
        "model_version": модель_запис.get("model_version"),
        "evidence_strength": модель_запис.get("evidence_strength"),
        "model_rate_basis": м.get("rate_basis"),
        "indicative_band": м.get("indicative_band"),
        "band_is_a_recommendation_anchor_not_a_response": True,
        "source_anchors": модель_запис.get("source_anchors"),
        "transfer_limits": модель_запис.get("transfer_limits"),
        "uncertainty_kind": (м.get("sensitivity") or {}).get(
            "uncertainty_kind"),
    })
    основа, норма = _основа(запис_норми)
    базовий["recorded_rate"] = норма
    базовий["recorded_rate_basis"] = основа
    базовий["recorded_rate_unit_text"] = (запис_норми or {}).get("unit_text")
    if норма is None:
        # ── ЗАПИСАНО, АЛЕ НЕ ПРОЧИТАНО · ОКРЕМИЙ СТАН ────────────────
        #
        # Знайдено прогоном по справжніх даних: на чотирьох поле-сезонах
        # журнал несе число з одиницею, яка не є нормою висіву (мішки,
        # обрізаний текст). Шар казав про них `NO_RECORDED_SEEDING_RATE`,
        # тобто «нічого не записано», — а це неправда про журнал і
        # ховає рівно ті записи, які варто виправити в даних.
        написано = (запис_норми or {}).get("value")
        якщо_нечитане = написано is not None
        if якщо_нечитане:
            return dict(
                базовий, state=НОРМА_НЕЧИТАНА,
                suitability=НЕ_ОЦІНЮВАНА,
                why_this_verdict=(
                    "журнал несе запис на цьому поле-сезоні, але його "
                    "одиниця не читається як норма висіву, тому "
                    "порівнювати її з довідкою умов нема в чому"),
                why=("записане значення є, одиниця не розібрана: "
                     "див. `recorded_rate_unit_text`. Жодна одиниця тут "
                     "не домислюється й не підставляється"),
                a_record_exists_but_its_unit_is_unreadable=True,
                this_is_not_the_same_as_no_record=True,
                no_unit_is_assumed_for_an_unreadable_record=True,
                no_historical_rate_is_invented=True,
                smallest_action_that_would_unblock_it=(
                    "виправити одиницю цього рядка журналу на одну з "
                    "читаних: насінин/га, тис. насінин/га, насінин/м² "
                    "або кг/га"))
        return dict(базовий, state=БЕЗ_НОРМИ,
                    suitability=НЕ_ОЦІНЮВАНА,
                    why_this_verdict="there is no recorded rate to assess; "
                                     "no historical rate is invented in its "
                                     "place",
                    why=(запис_норми or {}).get("why")
                        or "the operation journal records no seeding rate",
                    a_record_exists_but_its_unit_is_unreadable=False,
                    no_historical_rate_is_invented=True)
    # ── ОСНОВА МУСИТЬ ЗБІГАТИСЬ ДО БУДЬ-ЯКОГО ПРИСУДУ ───────────────
    #
    # Знайдено власним контролем невідповідності джерела (§7.1): норма,
    # записана як СТОЯННЯ рослин, порівнювалась із довідкою, оголошеною
    # в ПОСІЯНИХ насінинах, і виходила «придатною». Це рівно те тихе
    # рівняння стояння з посівом, яке §3 забороняє. Перевірка одиниці
    # жила всередині `експертний_відгук`, тобто ПІСЛЯ присуду — тому
    # присуд уже був хибним. Тепер вона стоїть перед ним.
    #
    # Маса — окремий випадок нижче: для неї існує оголошений похідний
    # шлях, тож вона не відсікається тут.
    if (основа != м.get("rate_basis")
            and основа != "SOWN_KG_PER_HA"
            and не_можна_масштабувати(основа, м.get("rate_basis"))):
        return dict(базовий, state=Н.ОДИНИЦЯ_НЕ_ТА,
                    suitability=НЕ_ОЦІНЮВАНА,
                    why_this_verdict=(
                        "the field records %s and this model's reference is "
                        "declared in %s. These are different measured things, "
                        "no conversion rule exists between them, and placing "
                        "one on the other's band would silently equate a "
                        "stand with a sowing" % (основа, м.get("rate_basis"))),
                    why="the recorded basis does not match the model basis "
                        "and no conversion rule exists",
                    recorded_basis=основа,
                    model_basis=м.get("rate_basis"),
                    no_basis_is_silently_equated_with_another=True,
                    what_would_unblock_it=[
                        "a record in %s" % м.get("rate_basis"),
                        "or a model declared in %s" % основа])
    if основа == "SOWN_KG_PER_HA" and м.get("rate_basis") != "SOWN_KG_PER_HA":
        # ── МАСОВА НОРМА · РІШЕННЯ ВЛАСНИКА `D18` ────────────────────
        #
        # Раніше тут діяв дозвіл підставляти ПРИБЛИЗНУ МТН із джерела й
        # виносити історичний присуд, коли похідний інтервал цілий лягав
        # у опору моделі. `D18` цей дозвіл ЗАМІНИЛО прямо: без фактичної
        # МТН історична оцінка норми, ΔY і гривня — ПОРОЖНІ З ПРИЧИНОЮ.
        #
        # Інтервал і далі рахується та показується: він і є причина,
        # видима читачеві. Але геометрія інтервалу більше не дає права
        # на історичне число — його дає тільки вимір партії.
        ткв_факт, ткв_стан = виміряна_ткв(запис_норми)
        похідне = похідна_кількість(м, норма, ткв_факт)
        спільне = dict(
            базовий,
            derived_count_from_mass=похідне,
            measured_thousand_seed_weight=ткв_стан,
            recorded_mass_is_kept_as_recorded=True,
            recorded_unit_is_retained_as_kg_per_ha=True,
            no_measured_seed_count_exists_in_this_farm_data=True,
            # Довідка в ЗАПИСАНІЙ одиниці лишається доступною завжди:
            # Власник прямо сказав, що native-unit matching нікуди не
            # зникає, і `D18` її не скасовує — вона в кг/га, не в
            # насінинах, тому припущеної МТН не потребує.
            rate_reference_in_the_recorded_unit=довідка(
                група, основа, норма),
            a_conditional_band_in_the_recorded_unit_is_shown=True)
        if ткв_факт is None:
            # `D18` · ПОРОЖНЯ З ПРИЧИНОЮ, а не з нулем і не з припущенням.
            #
            # Але відсутність виміру НЕ вимикає дозволеного ОКРЕМОГО
            # сценарію на модельованій М1000 (приймання, пункт 4). Він
            # їде поруч, у власному каналі, і фактичного не торкається.
            спільне = dict(
                спільне,
                modelled_tsw_scenario=_мтн_сценарій(
                    модель_запис, Н._страта(м, умови(контекст))[0] or {},
                    похідне, основа, умови(контекст), 
                    (знак or {}).get("actual_yield_t_ha")),
                the_modelled_scenario_is_a_separate_channel=True,
                the_modelled_scenario_does_not_restore_the_factual_number=(
                    "D18 говорить про ФАКТИЧНУ МТН партії. Модельований "
                    "якір відчиняє умовний сценарій, а не історичне "
                    "число: підстановка припущення не робить М1000 "
                    "виміряною"))
            return dict(
                спільне, state=Н.МАСА_БЕЗ_ТКВ,
                suitability=НЕ_ОЦІНЮВАНА,
                thousand_seed_weight_state=БЕЗ_ВИМІРЯНОЇ_ТКВ,
                why_this_verdict=(
                    "норма записана як %s, а довідка моделі оголошена в %s. "
                    "Перейти від маси до кількості можна лише через МТН, і "
                    "фактичної МТН висіяної партії в даних немає. Рішення "
                    "Власника D18: без фактичної МТН історична оцінка "
                    "норми, ΔY і гривня порожні з причиною, а попередній "
                    "дозвіл підставляти експертну МТН замінено"
                    % (основа, м.get("rate_basis"))),
                why=ткв_стан["why"],
                derived_conversion_state=похідне["state"],
                an_assumed_tsw_may_not_produce_a_historical_verdict=True,
                an_expert_tsw_does_not_restore_a_historical_fact=True,
                no_delta_y_is_produced_from_an_assumed_tsw=True,
                no_money_is_produced_from_an_assumed_tsw=True,
                superseded_permission=(
                    "уточнення координатора §5 від 2026-10-11 дозволяло "
                    "приблизну МТН для історичної оцінки; D18 це замінило"),
                # ЗНАХІДКА ІНТЕРВАЛУ НЕ ВИКИДАЄТЬСЯ. Те, що записана
                # маса під КОЖНОЮ дозволеною МТН дає стояння поза
                # перевіреною опорою, — окреме твердження про цілий
                # діапазон, а не наслідок одного припущення. `D18`
                # забирає право на число, але не скасовує цього факту,
                # тому він лишається видимим поруч.
                derived_interval_finding=похідне.get("why_this_state")
                                          or похідне.get("why"),
                what_would_unblock_it=(
                    ["виміряна МТН висіяної партії: значення в г/1000, "
                     "номер партії й дата виміру",
                     "або запис норми безпосередньо в %s"
                     % м.get("rate_basis")]
                    + [п for п in _що_зняло_б(похідне)
                       if "measured thousand-seed weight for the actual "
                          "seed lot" not in п]),
                a_conversion_that_cannot_decide_produces_no_number=True)
        if похідне["state"] != ПОХІДНЕ_В_ОПОРІ:
            return dict(
                спільне, state=Н.МАСА_БЕЗ_ТКВ,
                suitability=НЕ_ОЦІНЮВАНА,
                why_this_verdict=(похідне.get("why_this_state")
                                  or похідне.get("why")),
                why=похідне.get("why_this_state") or похідне.get("why"),
                derived_conversion_state=похідне["state"],
                what_would_unblock_it=_що_зняло_б(похідне),
                a_conversion_that_cannot_decide_produces_no_number=True)
        # Сюди доходить лише випадок із ВИМІРЯНОЮ МТН партії, тому
        # «інтервал» тут — точка, а переведення маси в кількість є
        # перетворенням одиниці, а не підстановкою припущення.
        основа = м["rate_basis"]
        норма = похідне[
            "derived_midpoint_is_only_a_pointer_inside_the_interval"]
        базовий = dict(
            спільне,
            rate_used_by_the_model_is_derived_not_recorded=True,
            derived_rate_used=норма,
            derived_rate_basis=основа,
            rate_rests_on_a_measured_thousand_seed_weight=True,
            measured_thousand_seed_weight_g=ткв_факт,
            why_a_derived_rate_may_be_used_here=(
                "МТН висіяної партії виміряна, тому кількість насінин "
                "отримана перетворенням одиниці, а не припущенням. D18 "
                "забороняє саме підставлену експертну МТН; вимір партії "
                "він не забороняє. Оцінка лишається експертною моделлю "
                "відгуку, бо LOW тут дає модель, а не одиниця"))
    # ── СТРАТА Й ВІДГУК ──────────────────────────────────────────────
    умови_сезону = умови(контекст)
    страта, _ = Н._страта(м, умови_сезону)
    if страта is None:
        return dict(базовий, state=Н.СТРАТУ_НЕ_ВИЗНАЧЕНО,
                    suitability=НЕ_ОЦІНЮВАНА,
                    why_this_verdict="no declared stratum condition matches "
                                     "this field-season, so there is no "
                                     "context-specific reference to assess "
                                     "the recorded rate against",
                    conditions_read=умови_сезону,
                    why="no declared stratum condition matches this "
                        "field-season and no stratum applies by default")
    # СТРАТА, ЯКА САМА КАЖЕ «ЕФЕКТУ НЕ ВИЯВЛЕНО», НЕ МАЄ ОПТИМУМУ, І
    # ШУКАТИ ЙОГО ТАМ — ЗНАЧИТЬ ВИГАДАТИ ЙОГО.
    if страта.get("state"):
        базовий["stratum_id"] = страта.get("stratum_id")
        базовий["conditions_read"] = умови_сезону
        # §1C · КЛАСИФІКАЦІЯ Є НАВІТЬ ТУТ. «Джерело різниці не
        # виявило» — це окремий присуд, а не різновид невідомого й не
        # нуль.
        #
        # Довідки умов тут немає й бути не може: референсувати нічого,
        # коли джерело відгуку не знайшло. Але ПРОЧИТАНІ умови видимі,
        # бо читач мусить бачити, на яких саме даних страта спрацювала.
        базовий.update(придатність(м, страта, умови_сезону))
        базовий["no_condition_reference_exists_for_a_no_effect_stratum"] = True
        базовий["why_no_condition_reference"] = (
            "this stratum reports no detectable response to the rate, so "
            "there is no band to reference the recorded rate against. That "
            "is a statement about the source's resolution, not a missing "
            "value we failed to fill")
        return dict(базовий, state=страта["state"], why=страта.get("why"),
                    suitability=ВІДГУК_ПЛОСКИЙ,
                    why_this_verdict=страта.get("why"),
                    response_is_flat_or_undetectable=True,
                    this_is_a_detection_limit_not_a_proven_zero=True,
                    undetected_is_not_zero=True,
                    no_optimum_is_invented_for_a_no_effect_stratum=True)
    # ── ДОВІДКА УМОВ · РЕЗУЛЬТАТ ОЦІНКИ, А НЕ ОБРАНИЙ ВХІД ──────────
    #
    # Координатор: «Comparator identity, why it is credible in THIS
    # environment, and comparison meaning must precede effect/sign
    # selection.» Тому все це кладеться в відповідь ДО того, як узагалі
    # зʼявиться знак.
    дов = страта.get("condition_reference") or {}
    базовий.update({
        "condition_reference_low": дов.get("low"),
        "condition_reference_high": дов.get("high"),
        "condition_reference_unit": дов.get("unit"),
        "condition_reference_derived_from": дов.get("derived_from"),
        "comparator": "THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM",
        "why_this_comparator_is_credible_here": дов.get(
            "why_it_is_credible_here"),
        "comparator_is_not_the_farm_median_practice": True,
        "comparator_was_not_chosen_to_produce_a_monetary_comparison": True,
        "comparison_meaning": (
            "whether the rate this field ACTUALLY sowed was appropriate for "
            "the conditions this field ACTUALLY had. It is not an estimate "
            "of what a different rate would have produced"),
        "the_comparator_is_declared_before_any_sign": True,
        "optimum_is_a_located_turning_point": страта.get(
            "optimum_is_a_located_turning_point"),
        "why_no_turning_point_was_located": страта.get(
            "why_no_turning_point_was_located"),
        "the_highest_tested_rate_is_not_this_field_optimum": True,
        "stratum_id": страта.get("stratum_id"),
        "stratum_condition": страта.get("condition"),
        "conditions_read": умови_сезону,
        "expert_parameters": страта.get("expert_parameters"),
        "sensitivity_multipliers": {
            к: (м.get("sensitivity") or {}).get(к)
            for к in ("low", "central", "high")},
    })
    # ── ТРИ РІЗНІ РЕЧІ · НАЗВАНІ ОКРЕМО В КОЖНІЙ ВІДПОВІДІ ──────────
    #
    # Стоять тут, а не лише в гілці присуду: читач (і машинний читач)
    # мусить бачити розділення навіть там, де числа немає зовсім.
    базовий.update({
        "numerically_supported_domain": область_опори(модель_запис, страта),
        "agronomic_reference": орієнтир(страта),
        "condition_reference_kind": рід_довідки(страта),
        "membership_of_the_tested_support_is_not_a_suitability_verdict": True,
        "three_things_are_kept_apart": (
            "1 · область числової опори — де модель вміє рахувати; "
            "2 · агрономічний орієнтир — смуга, яку джерело САМО радить, "
            "із власною підставою; 3 · ефект конкретної пари A/B. Жодна "
            "з трьох не виводиться з іншої"),
    })
    # ── ПРИДАТНІСТЬ ВХОДІВ · ЩО МОДЕЛЬ СПРАВДІ ВИКОРИСТАЛА ──────────
    базовий.update(придатність(м, страта, умови_сезону))
    # Реєстр може зберігати дослід і форму кривої, але заборонити
    # ПЕРЕНОСИТИ її знак на поле. Це окремі права. Для соняшнику той
    # самий дослід мав протилежні оптимуми за гібридом і удобренням.
    # Перевірка стоїть ПІСЛЯ читання фактичної норми й умов, але ДО
    # присуду та будь-якого множення на врожай.
    ворота_напряму = модель_запис.get("rate_misfit_applicability_gate") or {}
    if ворота_напряму.get("status") == "SOURCE_DIRECTION_CONFLICT":
        причина = ворота_напряму.get("why_uk") or (
            "Джерело не встановлює, чи записана норма була завеликою або "
            "замалою саме за цих умов.")
        return dict(
            базовий,
            state=ДЖЕРЕЛО_НЕ_ВИЗНАЧАЄ_НАПРЯМУ,
            suitability=НЕ_ОЦІНЮВАНА,
            why_this_verdict=причина,
            why=причина,
            rate_misfit_applicability_gate=ворота_напряму,
            a_low_expert_curve_is_not_a_verdict_without_direction=True,
            signed_delta_y_t_ha=None,
            forward_opportunity_signed_delta_y_t_ha=None,
            expert_modelled_conditional_gross_uah_per_ha=None,
            this_is_not_a_zero_effect=True)
    # ── ПРИСУД · І ЛИШЕ ПОТІМ ЧИСЛО ─────────────────────────────────
    вердикт, край, чому_присуд = присуд(страта, норма)
    базовий.update({
        "suitability": вердикт,
        "why_this_verdict": чому_присуд,
        "recorded_rate_was_assessed_not_replaced": True,
    })
    факт = (знак or {}).get("actual_yield_t_ha")
    # ── ЧУТЛИВІСТЬ · ПІДПИСАНА, НЕ ВИСНОВОК ─────────────────────────
    чут_край = _чутливість_край(страта, норма)
    чут_відгук = (Н.експертний_відгук(модель_запис, умови_сезону, норма,
                                      чут_край, основа)
                  if чут_край is not None else {})
    чут_тонни = None
    if (факт is not None
            and чут_відгук.get("state") == "EXPERT_RESPONSE_ESTIMATED"):
        чут_тонни = round(float(факт) * float(
            чут_відгук["relative_central"]), 6)
    базовий.update({
        "sensitivity_edge_of_the_condition_reference": чут_край,
        "sensitivity_signed_delta_y_t_ha": чут_тонни,
        "sensitivity_is_a_labelled_reading_not_the_finding": True,
        "sensitivity_meaning": (
            "where the modelled response moves if the rate goes to the "
            "farther edge of the condition reference. It is a risk reading "
            "and it is NOT proof that the recorded decision earned anything"),
        "no_opposite_endpoint_was_chosen_to_manufacture_a_positive": True,
    })
    # ── ДОДАТНИЙ ІСТОРИЧНИЙ ВНЕСОК · ДОЗВОЛЕНИЙ, АЛЕ НЕ ЗВІДСИ ──────
    #
    # Координатор #6108397864 §1D дозволяє додатний внесок там, де
    # записана практика СПРАВДІ перемагає ЗАХИЩУВАНУ альтернативу — і
    # забороняє народжувати плюс із «гіршого протилежного краю».
    #
    # Захищуваної додатної альтернативи в ЦЬОМУ походженні немає, і це
    # не недогляд, а властивість походження. Плече досліду, якого на
    # цьому господарстві ніхто не сіяв, не є осмисленою базою
    # порівняння; медіану практики господарства координатор прямо
    # відкинув як агрономічний еталон. Єдина осмислена база для «ця
    # норма виявилась кращою» — ВЛАСНИЙ парний контраст господарства в
    # тому самому сезоні, і він живе у ВНУТРІШНЬОМУ походженні 2×2,
    # де рахується самостійно й де сьогодні порожньо з названих
    # причин. Тому тут стоїть НАЗВАНА відсутність, а не вигадане число.
    базовий.update(БЕЗ_ЗАХИЩУВАНОЇ_ДОДАТНОЇ_БАЗИ)
    # ── НОРМА ВСЕРЕДИНІ ДОВІДКИ · ЯКІСНИЙ ПРИСУД ПЛЮС НАЗВАНІ ПАРИ ──
    #
    # ЩО БУЛО НЕ ТАК І ЧОМУ ЦЕ СЕРЙОЗНО. Попередня редакція сама
    # призначала `B := A` для КОЖНОЇ норми всередині смуги й писала
    # отриманий нуль у `signed_delta_y_t_ha`. Приймання Власника
    # (пункт 3, 12.10.2026) відкинуло це прямо: тест «при заданих A=B
    # результат нуль» НЕ дозволяє робити `B` рівною `A` для всіх норм
    # усередині смуги. Вироджена пара дає нуль тотожно, тому такий нуль
    # не є твердженням про норму — він є твердженням про те, що шар
    # сам вибрав порівняння, яке нічого не порівнює.
    #
    # ЩО ТУТ ТЕПЕР. Дві РІЗНІ речі, і вони більше не зливаються:
    #
    #   1 · ЯКІСНИЙ присуд: «норма придатна, недобору від рішення про
    #       норму модель не приписує». Це висновок, і він НЕ число;
    #   2 · ЧИСЛОВИЙ ефект КОНКРЕТНОЇ пари `A/B`, де `B` — НАЗВАНА
    #       альтернатива з власною підставою й власним станом
    #       придатності, оголошена ДО будь-якого знака.
    #
    # Тотожне порівняння лишається видимим окремим рядком, але воно
    # прямо заперечує, що доводить відсутність ефекту щодо ІНШОЇ
    # альтернативи. Жодна альтернатива не фільтрується за знаком:
    # перелік названий заздалегідь і обчислюється цілком.
    if край is None and вердикт in (ПРИДАТНА, ОРІЄНТИРА_НЕМА):
        пари = _названі_пари(модель_запис, страта, норма, основа,
                             умови_сезону, факт)
        орієнтир_є = вердикт == ПРИДАТНА
        return dict(
            базовий,
            state=вердикт,
            # ── 1 · ЯКІСНИЙ ПРИСУД · НЕ ЧИСЛО ───────────────────────
            #
            # І присуд тут ДВА РІЗНІ, бо смуги різні. Входження в
            # рекомендовану смугу є твердженням про придатність;
            # входження у випробувані плеча ним не є, і присуд прямо
            # оголошується НЕ ВИНЕСЕНИМ.
            qualitative_verdict=(
                "RATE_IS_INSIDE_THE_SOURCE_RECOMMENDED_BAND" if орієнтир_є
                else "RATE_IS_INSIDE_THE_TESTED_SUPPORT_ONLY"),
            qualitative_verdict_uk=(
                "записана норма лежить у смузі, яку джерело САМО радить "
                "для цих умов, тому недобору від рішення про норму модель "
                "не приписує" if орієнтир_є else
                "записана норма лежить усередині ВИПРОБУВАНОЇ смуги, але "
                "рекомендованої смуги джерело для цієї страти не друкує. "
                "Придатність норми НЕ оцінюється, і можливий недобір не "
                "виключений"),
            no_shortfall_is_attributed_to_the_rate_decision=орієнтир_є,
            suitability_is_not_assessed_here=not орієнтир_є,
            why_suitability_is_not_assessed=(None if орієнтир_є else (
                "входження у ВИПРОБУВАНУ опору дозволяє розрахунок, але "
                "не є агрономічним твердженням про придатність. "
                "Вигадувати орієнтир, якого джерело не друкує, "
                "заборонено")),
            unknown_is_not_zero_and_not_suitable=not орієнтир_є,
            the_qualitative_verdict_is_not_a_number=True,
            # ── 2 · ЧИСЛО · ЛИШЕ ЗА НАЗВАНОЮ ПАРОЮ ──────────────────
            #
            # Верхнє поле лишається порожнім НАВМИСНЕ: єдиного числа
            # тут немає, бо немає єдиної обґрунтованої альтернативи.
            signed_delta_y_t_ha=None,
            why_no_single_number=(
                "єдиного числа немає, бо немає ЄДИНОЇ обґрунтованої "
                "альтернативи: кожна названа альтернатива має власну "
                "підставу, власний стан придатності й власний ефект. "
                "Призначити `B := A` означало б вибрати порівняння, яке "
                "нічого не порівнює, і видати його нуль за висновок"),
            numeric_effects_by_named_alternative=пари,
            alternatives_were_named_before_any_sign=True,
            no_alternative_was_filtered_by_its_sign=True,
            no_universal_control_is_chosen_for_this_crop=True,
            control_choice_follows_the_method_package_qualification=(
                "`2026-10-12.5/compare_controls.py` оголошує названі "
                "політики контролю з власними станами придатності й "
                "лишає `chosen_universal_reference: null`. Той самий "
                "порядок тут: спершу підстава контролю, потім знак"),
            # ── ТОТОЖНЕ ПОРІВНЯННЯ · ВИДИМЕ Й ЗАПЕРЕЧЕНЕ ────────────
            identity_comparison={
                "alternative": "THE_RECORDED_RATE_ITSELF",
                "alternative_rate": норма,
                "signed_delta_y_t_ha": 0.0,
                "is_exact_and_needs_no_scale": (
                    "B := A, тому r(B) - r(A) = 0 тотожно"),
                "this_is_shown_explicitly_because_it_was_asked_for": True,
                "proves_nothing_about_any_other_alternative": True,
                "is_not_evidence_of_absence_of_effect": True,
                "why_it_is_not_the_headline_number": (
                    "порівняння норми із собою не є оцінкою норми"),
            },
            no_quantified_credit_is_defensible=True,
            this_is_not_a_zero_effect=True,
            this_is_not_a_proven_advantage_of_the_recorded_rate=True,
            a_suitable_rate_is_a_finding_not_a_missing_value=True,
            baseline_yield_t_ha=(None if факт is None
                                 else round(float(факт), 6)),
            baseline_is_the_measured_y0_not_an_assumption=факт is not None,
            money_withheld_because=(
                "єдиного числа тонн тут немає, тому й єдиної гривні "
                "немає. Кожна названа пара несе власний ефект окремо, і "
                "складати їх заборонено"),
            price_gate_state=(ворота or {}).get("state"),
            y4_shortfall_t_ha=недобір_y4,
            evidence_registry_version=Н.реєстр().get("model_version"),
        )
    # ── ПЛАТО · ЧИСЛА НЕМА, І ЦЕ НЕ НУЛЬ ────────────────────────────
    if край is None:
        return dict(
            базовий,
            state=вердикт,
            signed_delta_y_t_ha=None,
            no_quantified_credit_is_defensible=False,
            no_penalty_is_supported_on_this_side=(вердикт == ВИЩЕ_БЕЗ_КАРИ),
            this_is_not_a_zero_effect=True,
            this_is_a_detection_limit_not_a_proven_zero=True,
            why_no_number=чому_присуд,
            a_suitable_rate_is_a_finding_not_a_missing_value=False,
            baseline_yield_t_ha=(None if факт is None
                                 else round(float(факт), 6)),
            baseline_is_the_measured_y0_not_an_assumption=факт is not None,
            money_withheld_because=(
                "no over-seeding penalty is supported on this side of the "
                "curve"),
            price_gate_state=(ворота or {}).get("state"),
            y4_shortfall_t_ha=недобір_y4,
            evidence_registry_version=Н.реєстр().get("model_version"),
        )
    # ── ПОЗА ДОВІДКОЮ · ВЕЛИЧИНА ПРОТИ НАЙБЛИЖЧОЇ МЕЖІ ──────────────
    відгук = Н.експертний_відгук(модель_запис, умови_сезону, норма, край,
                                 основа)
    базовий["reference_edge_compared_against"] = край
    if відгук.get("state") != "EXPERT_RESPONSE_ESTIMATED":
        # Присуд про ПОЛОЖЕННЯ норми вже винесено вище й лишається
        # чинним; не оцінюваною стає сама ВЕЛИЧИНА.
        return dict(базовий, state=відгук["state"], why=відгук.get("why"),
                    magnitude_is_not_assessable=True,
                    why_the_magnitude_is_not_assessable=відгук.get("why"),
                    undetected_is_not_zero=відгук.get(
                        "undetected_is_not_zero"),
                    support=відгук.get("support"))
    if факт is None:
        return dict(базовий, state=БЕЗ_ВРОЖАЮ,
                    relative_central=відгук.get("relative_central"),
                    why="the suitability verdict stands, but there is no "
                        "measured yield on this field-season to scale the "
                        "relative shortfall into tonnes")
    # Межа довідки краща за записану норму, тому відносна різниця тут
    # додатна. ІСТОРИЧНЕ читання — це те, чого записаній нормі
    # НЕ ВИСТАЧИЛО, тому знак перевертається у мінус.
    величини = {}
    for імʼя in ("low", "central", "high"):
        величини[імʼя] = round(float(факт) * float(
            відгук["relative_%s" % імʼя]), 6)
    масштаб = abs(величини["central"])
    кара = -round(масштаб, 6)
    кара_низ = -round(max(abs(в) for в in величини.values()), 6)
    кара_верх = -round(min(abs(в) for в in величини.values()), 6)
    return dict(
        базовий,
        state=вердикт,
        # ── МИНУЛЕ · ВІДʼЄМНЕ ДІАГНОСТИЧНЕ ЧИТАННЯ ──────────────────
        signed_delta_y_t_ha=кара,
        signed_delta_y_low_t_ha=кара_низ,
        signed_delta_y_high_t_ha=кара_верх,
        signed_reading_is_what_the_recorded_rate_fell_short_by=True,
        is_a_noncanonical_hypothetical_diagnostic_counterfactual=True,
        a_negative_past_is_not_proven_historical_loss=True,
        # ── МАЙБУТНЄ · ІСТОРИЧНА КАРА НЕ Є ПРОГНОЗОМ ─────────────────
        forward_opportunity_signed_delta_y_t_ha=None,
        **поверхня_майбутнього(модель_запис, умови_сезону, страта, норма,
                               основа, round(float(факт), 6), None),
        forward_opportunity_meaning=(
            "майбутній відгук не оцінено: реалізовані умови та врожай "
            "минулого сезону не є умовами або врожаєм наступного. "
            "Поверхня нижче є чутливістю моделі для минулих умов, "
            "а не прогнозом чи приписом"),
        the_past_penalty_and_the_forward_opportunity_are_one_magnitude_read_twice=False,
        they_must_never_be_summed=True,
        # ── СТАН МАЙБУТНЬОГО ЧИСЛА · НАЗВАНИЙ ───────────────────────
        forward_numeric_state=МАЙБУТНЄ_НЕВІДОМЕ,
        forward_magnitude_origin=МАЙБУТНЄ_БЕЗ_ОКРЕМОГО_ВІДГУКУ,
        is_an_independently_validated_future_response=False,
        why_future_is_not_independently_validated=(
            "історична кара не є окремим відгуком наступного сезону. "
            "Без джерельної моделі, придатної до майбутнього контексту, "
            "його величина невідома; дзеркальне число й гривня не видаються"),
        is_a_source_qualified_response_model=False,
        no_forecast_is_implied_by_the_forward_reading=True,
        relative_central=відгук.get("relative_central"),
        relative_yield_at_recorded=відгук.get("relative_yield_at_recorded"),
        relative_yield_at_the_reference_edge=відгук.get(
            "relative_yield_at_alternative"),
        baseline_yield_t_ha=round(float(факт), 6),
        baseline_is_the_measured_y0_not_an_assumption=True,
        a_negative_response_was_not_clipped_to_zero=True,
        downside_must_not_be_shown_as_a_gain=True,
        expert_modelled_conditional_gross_uah_per_ha=None,
        money_stream="EXPERT_MODELLED_CONDITIONAL_GROSS",
        money_is_modelled_not_proven=True,
        money_is_the_magnitude_of_the_shortfall_not_a_booked_loss=False,
        money_withheld_because=(
            "майбутній відгук не оцінено незалежно від історичної кари; "
            "підстав для майбутньої гривні немає"),
        y4_shortfall_t_ha=недобір_y4,
        bounded_by_the_y4_shortfall_when_available=(
            None if недобір_y4 is None else
            round(min(масштаб, float(недобір_y4)), 6)),
        price_gate_state=(ворота or {}).get("state"),
        evidence_registry_version=Н.реєстр().get("model_version"),
    )


# Власник 2026-10-13: параметри v2 погоджені як LOW. Оригінал пропозиції
# зберігається без змін; дозвіл прив'язаний до його точних байтів.
@lru_cache(maxsize=1)
def пакет_v2():
    корінь = Path(__file__).parent / "params"
    сире = (корінь / "d1_owner_expert_v2.json").read_bytes()
    дозвіл = json.loads((корінь / "d1_owner_approval_v2.json").read_text("utf-8"))
    if (дозвіл.get("status") != "OWNER_APPROVED_LOW" or
            hashlib.sha256(сире).hexdigest() != дозвіл.get("approved_package_sha256")):
        raise ValueError("OWNER_V2_APPROVAL_DOES_NOT_MATCH_PACKAGE")
    пакет = json.loads(сире.decode("utf-8-sig"))
    return пакет, дозвіл


@lru_cache(maxsize=1)
def доповнення_штрафу_v1():
    """Separate owner amendment; original parameter bytes remain immutable."""
    path = Path(__file__).parent / "params" / "d1_low_boundary_penalty_v1.json"
    amendment = json.loads(path.read_text("utf-8"))
    _, approval = пакет_v2()
    if (amendment.get("status") != "OWNER_APPROVED_LOW" or
            amendment.get("rule") != "HOLD_LAST_APPROVED_KNOT" or
            amendment.get("approved_package_sha256") != approval["approved_package_sha256"]):
        raise ValueError("LOW_BOUNDARY_PENALTY_APPROVAL_MISMATCH")
    return amendment


def профіль_v2(rule_id, норма, *, allow_penalty_extension=True):
    """Єдина арифметика погодженого LOW-профілю; не оцінює наявність умов."""
    пакет, _ = пакет_v2()
    клітина = next((р for р in пакет["matrix_cells"] if р["rule_id"] == rule_id), None)
    відповідь = {"rule_id": rule_id, "loss_percent": None, "deviation_fraction": None}
    if клітина is None or клітина["physical_sown_seeds_min_ha"] is None:
        return dict(відповідь, state="NO_MATRIX")
    L, U = (float(клітина[к]) for к in
            ("physical_sown_seeds_min_ha", "physical_sown_seeds_max_ha"))
    відповідь.update(reference_low=L, reference_high=U,
                    matrix_status=клітина["matrix_status"])
    if норма is None:
        return dict(відповідь, state="NO_RECORDED_RATE")
    if (не_число(норма) or isinstance(норма, bool) or
            not math.isfinite(float(норма)) or float(норма) <= 0):
        return dict(відповідь, state="INVALID_RECORDED_RATE")
    S = float(норма)
    if L <= S <= U:
        return dict(відповідь, state="NO_MISMATCH_DETECTED", side="INSIDE")
    сторона = "LOW" if S < L else "HIGH"
    delta = (L-S)/L if S < L else (S-U)/U
    відповідь.update(side=сторона, deviation_fraction=delta)
    if delta <= ДОПУСК_КРАЮ_СМУГИ + 1e-12:
        return dict(відповідь, state="NEAR_BOUNDARY_NO_NUMERIC")
    п = next((р for р in пакет["response_proposals"]
              if р["response_id"] == rule_id + "|" + сторона), None)
    if п is None or п["knot1_fraction_outside_boundary"] is None:
        return dict(відповідь, state="NO_RESPONSE_PROFILE")
    k1, k2 = п["knot1_fraction_outside_boundary"], п["knot2_fraction_stop"]
    відповідь.update(response_id=п["response_id"], supported_max_deviation=k2,
                    reference_url=п["reference_url"],
                    reference_limitations=п["reference_limitations"],
                    shape_provenance=п["shape_provenance"])
    if delta > k2 + 1e-12:
        if not allow_penalty_extension:
            return dict(відповідь, state="OUTSIDE_APPROVED_RESPONSE_DOMAIN")
        amendment = доповнення_штрафу_v1()
        # This is a capped expert penalty, not an empirically fitted tail.
        відповідь["response_extension"] = dict(amendment,
            applied_boundary_fraction=k2, actual_deviation_fraction=delta,
            central_is_capped=True,
            boundary_effect_percent={key: п["knot2_"+key+"_effect_percent"]
                                     for key in ("min", "central", "max")})
    числа = {}
    for к in ("min", "central", "max"):
        p1, p2 = п["knot1_"+к+"_effect_percent"], п["knot2_"+к+"_effect_percent"]
        if delta <= k1 + 1e-12:
            p = p1 * (min(delta, k1)-.02)/(k1-.02)
        else:
            p = p1 + (p2-p1)*(min(delta, k2)-k1)/(k2-k1)
        числа[к] = round(p, 10)
    return dict(відповідь, state="OWNER_LOW_RESPONSE_ESTIMATED", loss_percent=числа)


def _кількість_v2(культура, запис, модельна_м1000=None):
    """Фізичне висіяне; М1000 з аркуша 05 — видиме припущення, не схожість."""
    raw = (запис or {}).get('value')
    базове = {"recorded_basis": None, "recorded_value": raw,
              "recorded_unit_class": (запис or {}).get('unit_class'),
              "modelled": False, "count_basis": "SOWN_PHYSICAL_SEEDS_PER_HA"}
    if raw is None:
        return dict(базове, state="NO_RECORDED_RATE", values=None)
    try:
        numeric = float(raw)
    except (TypeError, ValueError, OverflowError):
        return dict(базове, state="INVALID_RECORDED_RATE", values=None)
    if isinstance(raw, bool) or not math.isfinite(numeric) or numeric <= 0:
        return dict(базове, state="INVALID_RECORDED_RATE", values=None)
    основа, число = _основа(запис)
    if основа is None:
        return dict(базове, state="NOT_A_PHYSICAL_SEEDING_UNIT", values=None)
    базове.update(recorded_basis=основа, recorded_value=число)
    if не_число(число) or not math.isfinite(число) or число <= 0:
        return dict(базове, state="INVALID_RECORDED_RATE", values=None)
    if основа in ("SOWN_SEEDS_PER_HA", "SOWN_SEEDS_PER_SQ_M"):
        n = число * (10000 if основа == "SOWN_SEEDS_PER_SQ_M" else 1)
        return dict(базове, state="RECORDED_PHYSICAL_COUNT", values=[n, n, n])
    if основа != "SOWN_KG_PER_HA":
        return dict(базове, state="NOT_A_PHYSICAL_SEEDING_UNIT", values=None)
    # Числа дослівно з погодженого пакета, аркуш 05_КГ_М1000 (через кухню, ЯЄ-СІВ-056…060).
    інтервали = ІНТЕРВАЛИ_М1000
    вимір, провенанс = виміряна_ткв(запис)
    припущення = модельна_м1000 or {}
    маса = припущення.get("value_g")
    власник = (припущення.get("crop") == культура
               and припущення.get("origin") == "OWNER_APPROVED_FARM_TSW_ASSUMPTION"
               and not isinstance(маса, bool) and isinstance(маса, (int, float))
               and math.isfinite(маса) and маса > 0)
    if вимір is not None and вимір > 0:
        t = (вимір, вимір, вимір)
    elif власник:
        t = (маса, маса, маса)
    else:
        t = інтервали.get(культура)
    if t is None:
        return dict(базове, state="NO_TSW_INPUT", values=None)
    return dict(базове, state="MODELLED_TSW" if вимір is None else "MEASURED_TSW",
                modelled=вимір is None, tsw_g=list(t),
                tsw_source=(провенанс if вимір is not None else
                            припущення.get("source_locator") if власник else
                            "Expert Decision Method v2 · 05_КГ_М1000"),
                owner_tsw_assumption=припущення if власник and вимір is None else None,
                mass_purity_assumption="Записані кг/га трактуються як маса насіння; домішки не виміряні",
                germination_is_not_used=True,
                values=[число*1e6/t[2], число*1e6/t[1], число*1e6/t[0]])


def _інтервал_v2(rule_id, кількість):
    if кількість.get("values") is None:
        return {"state": кількість["state"], "loss_percent": None}
    точки = [профіль_v2(rule_id, n) for n in кількість["values"]]
    центр = dict(точки[1], evaluated_count_interval=кількість["values"])
    if len({т.get("side") for т in точки}) > 1:
        return dict(центр, state="AMBIGUOUS_MODEL_TSW", loss_percent=None)
    if кількість["modelled"]:
        if any(т["state"] != "OWNER_LOW_RESPONSE_ESTIMATED" for т in точки):
            # Не видавати центральний штраф, коли край потрапляє за підтримку.
            if len({т["state"] for т in точки}) != 1:
                return dict(центр, state="MODEL_TSW_NOT_FULLY_SUPPORTED", loss_percent=None)
            return центр
        # Нижній/верхній сценарій за крайніми відхиленнями. Центральна
        # оцінка — середина δ, як вимагає §15 пакета, не p від середньої М1000.
        delta = sum(т["deviation_fraction"] for т in (точки[0], точки[2]))/2
        L, U = центр["reference_low"], центр["reference_high"]
        середня = профіль_v2(rule_id, L*(1-delta) if центр["side"] == "LOW" else U*(1+delta))
        if any(т.get("response_extension") for т in точки):
            центр["response_extension"] = dict(доповнення_штрафу_v1(),
                applies_to_modelled_count_interval=True,
                central_is_capped=bool(середня.get("response_extension")),
                capped_count_scenarios=[bool(т.get("response_extension")) for т in точки],
                applied_boundary_fraction=центр["supported_max_deviation"])
        центр.update(loss_percent={"min": min(т["loss_percent"]["min"] for т in точки),
                                  "central": середня["loss_percent"]["central"],
                                  "max": max(т["loss_percent"]["max"] for т in точки)},
                     central_is_midpoint_deviation_not_probability=True)
    return центр


@lru_cache(maxsize=1)
def ціни_насіння_v1():
    """One dated, owner-approved seed price registry; never crop sale prices."""
    package = json.loads((Path(__file__).parent / "params" /
                          "d1_seed_resource_prices_v1.json").read_text("utf-8"))
    if package.get("approval", {}).get("status") != "OWNER_APPROVED_LOW":
        raise ValueError("SEED_REFERENCE_PRICE_APPROVAL_MISSING")
    return package


def _ціна_насіння(category, контекст, запис):
    """Scoped invoice > approved farm price > dated market reference.

    Optional private prices arrive only through the existing farm/registry
    verified practice carrier. An invoice additionally needs the SAME lot.
    Conflicting prices at the winning level are not resolved by row order.
    """
    package = ціни_насіння_v1()
    reference = next((p for p in package["prices"] if p["id"] == category), None)
    if reference is None:
        return None, "Немає погодженої ціни цього типу насіння"
    candidates = []
    for p in контекст.get("seed_price_records") or []:
        if not isinstance(p, dict) or p.get("id") != category:
            continue
        if not контекст.get("farm_id") or p.get("farm_id") != контекст["farm_id"]:
            continue
        scope = p.get("applies_to_seasons")
        if scope != "ALL_RECORDED_SEASONS" and not (
                isinstance(scope, list) and контекст.get("season") in scope):
            continue
        if p.get("field_id") and p["field_id"] != контекст.get("field_id"):
            continue
        if not all(p.get(k) for k in ("as_of", "source", "vat", "version")):
            continue
        cls = p.get("price_class")
        if cls == "VERIFIED_SAME_LOT_INVOICE":
            lot = (запис or {}).get("seed_lot_id")
            if not lot or p.get("lot_id") != lot or p.get("verified") is not True:
                continue
            priority = 0
        elif cls == "FARM_SCOPED_SEED_PRICE" and p.get("status") == "OWNER_APPROVED":
            priority = 1
        else:
            continue
        candidates.append((priority, p))
    if candidates:
        best = min(k for k, _ in candidates)
        selected = [p for k, p in candidates if k == best]
        if len(selected) != 1:
            return None, "Кілька цін одного пріоритету; чинну ціну не визначено"
        return dict(selected[0]), None
    return dict(reference), None


_ПРИЧИНИ_НЕПРИДАТНОЇ_КІЛЬКОСТІ = {
    "NO_RECORDED_RATE": "Норму висіву не записано; її не виводимо з урожайності",
    "INVALID_RECORDED_RATE": "Записана норма не є додатним скінченним числом",
    "NOT_A_PHYSICAL_SEEDING_UNIT": "Одиницю запису або вміст упаковки не підтверджено, тому кількість насінин на гектар невідома. Штраф і прибавку не обчислюємо; довідкові норми наведено окремо",
    "NO_TSW_INPUT": "Немає придатної М1000 для переведення записаної маси",
}


def ресурсна_втрата_v2(культура, контекст, кількість, запис=None):
    """Excess seed replacement value, independent of the yield-loss curve.

    The existing qualified matrix and physical count own all agronomy. This
    line never enters yield tonnes, 2x2 causal effects, Y4/P2 or future money.
    """
    matrix = контекст.get("owner_matrix_v2") or {}
    rule = matrix.get("past_rule_id")
    result = {
        "state": "NOT_CALCULATED", "why_absent": None,
        "label": "Втрати через надлишкове використання посівного матеріалу",
        "money_stream": "SEED_RESOURCE_REPLACEMENT_VALUE",
        "confidence": "LOW", "rule_id": rule,
        "recorded_rate": кількість.get("recorded_value"),
        "recorded_basis": кількість.get("recorded_basis"),
        "count_input": кількість, "upper_bound_seeds_ha": None,
        "excess_seeds_ha": None, "excess_kg_ha": None,
        "loss_uah_ha": None, "loss_uah_field": None,
        "price": None, "candidate_prices": [],
        "area_ha": None, "area_source": None,
        "area_missing_reason": "Немає підтвердженої площі поля",
        "price_registry_version": ціни_насіння_v1()["version"],
        "is_historical_purchase_amount": False, "is_yield_loss": False,
        "is_p2_booking": False, "changes_y4": False,
        "is_future_gain": False, "summable_with_any_other_stream": False,
        "uses_yield_loss_percent": False,
        "reference_is_not_a_biological_or_economic_optimum": True,
        "past_context_is_retrospective_not_hindsight_judgement": True,
    }
    def absent(reason):
        return dict(result, why_absent=reason)
    def dec(value):
        if isinstance(value, bool) or value is None:
            raise ValueError("invalid numeric input")
        x = decimal.Decimal(str(value))
        if not x.is_finite() or x < 0:
            raise ValueError("invalid numeric input")
        return x
    def amount(x):
        return str(x.quantize(decimal.Decimal("0.01"), rounding=decimal.ROUND_HALF_UP))
    count_reason = _ПРИЧИНИ_НЕПРИДАТНОЇ_КІЛЬКОСТІ.get(кількість.get("state"))
    if not rule:
        return absent(count_reason or matrix.get("past_missing_reason") or "Не визначено застосовну клітинку матриці")
    package, _ = пакет_v2()
    row = next((r for r in package["matrix_cells"] if r["rule_id"] == rule), None)
    if (not row or row.get("crop") != культура or
            row.get("matrix_status") != "OWNER_APPROVED_EXPERT_REFERENCE" or
            row.get("physical_sown_seeds_max_ha") is None):
        return absent("Немає погодженої верхньої межі саме цієї культури й умов")
    U = dec(row["physical_sown_seeds_max_ha"])
    result["upper_bound_seeds_ha"] = float(U)
    values = кількість.get("values")
    try:
        if not isinstance(values, (list, tuple)) or len(values) != 3:
            raise ValueError()
        counts = [dec(x) for x in values]
        if any(x <= 0 for x in counts) or counts != sorted(counts):
            raise ValueError()
    except (ValueError, decimal.InvalidOperation):
        return absent(count_reason or "Немає придатної записаної норми у фізичних насінинах або перерахунку М1000")
    excess = [max(decimal.Decimal(0), x-U) for x in counts]
    labels = ("min", "central", "max")
    result["excess_seeds_ha"] = dict(zip(labels, map(float, excess)))
    crop_ids = {"Кукурудза": "MAIZE_F1", "Соняшник": "SUNFLOWER_F1",
                "Пшениця озима": "WHEAT_WINTER", "Соя": "SOYBEAN",
                "Горох": "PEA", "Гречка": "BUCKWHEAT"}
    category = crop_ids.get(культура)
    if культура in ("Ріпак озимий", "Жито озиме"):
        category = {"F1": "RAPE_F1", "ПОПУЛЯЦІЙНИЙ": "RAPE_OP"}.get(row.get("genotype_subtype")) if культура == "Ріпак озимий" else {
            "F1_ГІБРИДНЕ": "RYE_F1", "СОРТОВЕ_ДИПЛОЇДНЕ": "RYE_OP"}.get(row.get("genotype_subtype"))
    if category is None:
        result["candidate_prices"] = [p for p in ціни_насіння_v1()["prices"] if p["crop"] == культура]
        return absent("Тип посівного матеріалу не встановлений; ціну навмання не обрано")
    price, why = _ціна_насіння(category, контекст, запис)
    result["price"] = price
    if why:
        return absent(why)
    result["price_category_is_reference_not_genotype_identification"] = True
    if price.get("currency") != "UAH":
        return absent("Ціна не в гривнях; погодженого валютного перерахунку немає")
    basis = price.get("pack_basis")
    if basis == "GERMINABLE_SEEDS_PER_PACK":
        return absent("Ціна за схожі насінини; зв'язок із фізично посіяною кількістю партії не встановлений")
    tsw = кількість.get("tsw_g")
    if tsw is None:
        measured, source = виміряна_ткв(запис or {})
        assumed = контекст.get("owner_tsw_assumption") or {}
        if measured is not None and measured > 0:
            tsw = [measured]*3
            result["mass_conversion"] = {"tsw_g": tsw, "modelled": False, "source": source}
        elif (assumed.get("origin") == "OWNER_APPROVED_FARM_TSW_ASSUMPTION"
              and assumed.get("crop") == культура):
            tsw = [assumed.get("value_g")]*3
            result["mass_conversion"] = {"tsw_g": tsw, "modelled": True, "source": assumed.get("source_locator")}
    mass = None
    try:
        if tsw is not None:
            masses = [dec(x) for x in tsw]
            if len(masses) != 3 or any(x <= 0 for x in masses) or masses != sorted(masses):
                raise ValueError()
            if кількість.get("recorded_basis") == "SOWN_KG_PER_HA":
                # Pair each count with its own mass: do not multiply two
                # unrelated extremes and manufacture a wider money range.
                recorded = dec(кількість["recorded_value"])
                mass = [max(decimal.Decimal(0), recorded-U*t/1000000) for t in reversed(masses)]
            else:
                mass = [excess[i]*masses[i]/1000000 for i in range(3)]
            result["excess_kg_ha"] = dict(zip(labels, map(float, mass)))
        if basis == "PHYSICAL_SOWN_SEEDS_PER_PACK":
            size, cost = dec(price.get("pack_count")), dec(price.get("pack_uah"))
            if size <= 0:
                raise ValueError()
            money = [x*cost/size for x in excess]
        elif basis == "KG_OF_SEED":
            if mass is None:
                return absent("Для ціни за кілограм немає придатної М1000; фізичний надлишок показано окремо")
            cost = dec(price.get("uah_per_kg"))
            money = [x*cost for x in mass]
        else:
            return absent("Одиниця ціни насіння не сумісна з фізичною перевитратою")
    except (ValueError, decimal.InvalidOperation, TypeError):
        return absent("Некоректна М1000 або ціна посівного матеріалу")
    result["loss_uah_ha"] = dict(zip(labels, map(amount, money)))
    result["state"] = "NO_EXCESS" if all(x == 0 for x in excess) else "RESOURCE_LOSS_ESTIMATED"
    area = контекст.get("resource_area") or {}
    try:
        hectares = dec(area.get("value"))
        if hectares > 0 and area.get("source") == "CANONICAL_FIELD_REGISTRY":
            result.update(area_ha=float(hectares), area_source=area["source"], area_missing_reason=None,
                          loss_uah_field=dict(zip(labels, (amount(x*hectares) for x in money))))
    except (ValueError, decimal.InvalidOperation):
        pass
    return result


def причина_відсутності_тонн_v2(експертний, temporal):
    """Explain the actual blocking stage of this horizon, without changing it."""
    assessment = експертний[temporal + "_assessment"]
    if assessment.get("loss_percent") is not None:
        if експертний["count_input"]["modelled"]:
            return "Кількість насінин залежить від модельної М1000; умовну оцінку показано окремо"
        if temporal == "future":
            return "Немає придатної власної бази врожаю для умовного майбутнього розрахунку"
        return "Немає придатної фактичної врожайності для переведення відсотка в тонни"
    state = assessment["state"]
    if state == "MATRIX_CONTEXT_UNRESOLVED":
        return (експертний["matrix_context"].get(temporal + "_missing_reason")
                or "Не встановлено умови для вибору погодженої смуги норми")
    return {
        **_ПРИЧИНИ_НЕПРИДАТНОЇ_КІЛЬКОСТІ,
        "AMBIGUOUS_MODEL_TSW": "Дозволений інтервал М1000 змінює висновок про норму; єдиного присуду немає",
        "MODEL_TSW_NOT_FULLY_SUPPORTED": "Не весь інтервал М1000 має підтриманий числовий відгук",
        "NO_MISMATCH_DETECTED": "Норма всередині погодженої смуги; окремий ефект у тоннах не встановлено",
        "NEAR_BOUNDARY_NO_NUMERIC": "Норма близька до межі погодженої смуги; числовий відгук для такого відхилення не задано",
        "OUTSIDE_APPROVED_RESPONSE_DOMAIN": "Відхилення норми поза погодженими опорними точками; відгук не продовжуємо",
        "NO_RESPONSE_PROFILE": "Для цих умов немає погодженого числового профілю відгуку",
    }.get(state, "Для цього горизонту немає придатного числового профілю v2")


def оцінити_матрицю_v2(культура, контекст, запис, знак, ворота):
    """Вхід чинного producer. Неповний контекст ніколи не стає типовим фактом."""
    пакет, дозвіл = пакет_v2()
    к = контекст["owner_matrix_v2"]
    культура = к.get("matrix_crop", культура)
    кількість = _кількість_v2(культура, запис, контекст.get("owner_tsw_assumption"))
    минуле = (_інтервал_v2(к["past_rule_id"], кількість) if к.get("past_rule_id")
               else {"state": "MATRIX_CONTEXT_UNRESOLVED", "loss_percent": None})
    майбутнє = (_інтервал_v2(к["future_rule_id"], кількість) if к.get("future_rule_id")
                 else {"state": "MATRIX_CONTEXT_UNRESOLVED", "loss_percent": None})
    if кількість.get('values') is None:
        минуле = {"state": кількість["state"], "loss_percent": None}
        майбутнє = dict(минуле)
    присуд = {"LOW": НИЖЧЕ_ДОВІДКИ, "HIGH": ВИЩЕ_ДОВІДКИ,
               "INSIDE": ПРИДАТНА}.get(минуле.get("side"), НЕ_ОЦІНЮВАНА)
    if минуле["state"] == "AMBIGUOUS_MODEL_TSW":
        присуд = НЕ_ОЦІНЮВАНА
    # ── ПІДСТАВА ПРИСУДУ · РОЗВʼЯЗАНА КЛІТИНКА ТЕЖ ЇЇ МАЄ ───────────
    #
    # `past_missing_reason` існує САМЕ ТОДІ, коли клітинку не підібрано.
    # Коли вона підібралась, присуд приходив без власної підстави, і
    # ворота приймання це називали прямо. Підстава тут не вигадана: вона
    # складена з уже обчислених полів клітинки — бік, смуга, відхилення
    # й номер правила погодженого пакета.
    бік = минуле.get("side")
    слово = {"LOW": "нижче", "HIGH": "вище", "INSIDE": "всередині"}.get(бік)
    підстава = к.get("past_missing_reason")
    if підстава is None and слово is not None:
        відх = минуле.get("deviation_fraction")
        підстава = (
            "записана норма — %s погодженої смуги %s–%s насінин/га "
            "(клітинка %s пакета v2, LOW)%s. Смуга погоджена Власником "
            "як експертний орієнтир, а не доведена причина втрат"
            % (слово, минуле.get("reference_low"), минуле.get("reference_high"),
               минуле.get("rule_id"),
               "" if відх is None else ", відхилення δ=%s" % round(відх, 6)))
    # A missing matrix reason cannot explain a missing record or an ambiguous
    # mass conversion. Every v2 outcome keeps its own agronomic explanation.
    if присуд == НЕ_ОЦІНЮВАНА or підстава is None:
        підстава = {
            "NO_RECORDED_RATE": "Норму висіву не записано; її не виводимо з урожайності",
            "INVALID_RECORDED_RATE": "Записана норма не є додатним скінченним числом",
            "NOT_A_PHYSICAL_SEEDING_UNIT": "Одиницю запису або вміст упаковки не підтверджено, тому кількість насінин на гектар невідома. Штраф і прибавку не обчислюємо; довідкові норми наведено окремо",
            "NO_TSW_INPUT": "Немає придатної М1000 для переведення записаної маси",
            "AMBIGUOUS_MODEL_TSW": "Дозволений інтервал М1000 змінює висновок про норму; єдиного присуду немає",
            "MODEL_TSW_NOT_FULLY_SUPPORTED": "Не весь інтервал М1000 має підтриманий числовий відгук",
        }.get(минуле["state"], підстава)
    if підстава is None:
        підстава = "Для цих записаних умов немає придатного числового профілю v2"
    # Модель рахувала ПОХІДНУ кількість там, де журнал несе не
    # посіяні насінини/га. Без цього прапорця порівняння з довідкою в
    # насінинах читалось як підміна базису, хоч переведення оголошене.
    похідне = (кількість.get("values") is not None
               and кількість.get("recorded_basis") != "SOWN_SEEDS_PER_HA")
    факт = (знак or {}).get("actual_yield_t_ha")
    p = минуле.get("loss_percent")
    тонни = None
    if (p is not None and факт is not None and not не_число(факт)
            and math.isfinite(float(факт)) and float(факт) > 0):
        тонни = {ім: float(факт)*v/(100-v) for ім, v in p.items()}
    # Модельований вхід не потрапляє до каналу історичного факту.
    baseline = к.get("future_yield_baseline") or {}
    fy = baseline.get("yield_t_ha")
    fp = майбутнє.get("loss_percent")
    future_tonnes = None
    if (baseline.get("state") == "OWNER_APPROVED_CONDITIONAL_MEDIAN" and fp
            and fy is not None and not не_число(fy) and math.isfinite(float(fy)) and fy >= 0):
        future_tonnes = {key: float(fy)*v/(100-v) for key, v in fp.items()}
    історичний_знак = -тонни["central"] if тонни and not кількість["modelled"] else None
    from app.core.напрями.гроші import умовна_вартість
    гроші = умовна_вартість(
        -тонни["central"] if тонни else None, -тонни["max"] if тонни else None,
        -тонни["min"] if тонни else None, ворота,
        stream="EXPERT_MODELLED_CONDITIONAL_GROSS", modelled_input=кількість["modelled"])
    future_money = умовна_вартість(
        future_tonnes["central"] if future_tonnes else None,
        future_tonnes["min"] if future_tonnes else None,
        future_tonnes["max"] if future_tonnes else None, ворота,
        stream="EXPERT_MODELLED_CONDITIONAL_GROSS", modelled_input=кількість["modelled"])
    gap = (знак or {}).get("shortfall_t_ha")
    valid_gap = (gap is not None and not не_число(gap) and math.isfinite(float(gap))
                 and gap >= 0 and (знак or {}).get("reference_class") == "ACCEPTED_Y4_SNAPSHOT"
                 and (знак or {}).get("reference_money_eligible") is True)
    contribution = ({key: min(float(gap), value) for key, value in тонни.items()}
                    if valid_gap and тонни else None)
    result = {
        "seed_resource_loss": ресурсна_втрата_v2(культура, контекст, кількість, запис),
        "yield_gap_relation": {
            "accepted_shortfall_t_ha": gap if valid_gap else None,
            "possible_contribution_t_ha": contribution,
            "exceeds_gap": bool(valid_gap and тонни and тонни["central"] > gap),
            "is_proven_attribution": False, "changes_y4": False, "reduces_p2_unattributed": False,
            "why_absent": None if contribution else "Немає прийнятого придатного Y4 або умовної оцінки в тоннах",
            "future_is_independent_not_capped_or_added": True,
        },
        "module_version": "rate-expert-response/owner-v2",
        "model_version": "2026-10-18-v2-boundary-penalty-v1",
        "penalty_amendment": доповнення_штрафу_v1(),
        "uncertainty_kind": "OWNER_APPROVED_EXPERT_RANGE_NOT_STATISTICAL_INTERVAL",
        "transfer_limits": ["Погодження власником не є причинним доказом для конкретного поля",
                            "Поза опорними точками діє окреме припущення: штраф утримується на останньому погодженому відсотку; це не виміряна втрата"],
        "indicative_band": [минуле.get("reference_low"), минуле.get("reference_high")],
        "owner_matrix_version": "2026-10-13-v2", "crop": культура,
        "approval_status": дозвіл["status"], "approval_package_sha256": дозвіл["approved_package_sha256"],
        "state": минуле["state"], "suitability": присуд,
        "why": к.get("past_missing_reason"), "why_this_verdict": підстава,
        "rate_used_by_the_model_is_derived_not_recorded": похідне,
        "derived_count_basis": (кількість.get("count_basis") if похідне else None),
        **БЕЗ_ЗАХИЩУВАНОЇ_ДОДАТНОЇ_БАЗИ,
        "client_label_uk": "Погоджена експертна оцінка · LOW",
        "evidence_strength": "LOW", "model_id": минуле.get("response_id", минуле.get("rule_id")),
        "recorded_rate": кількість["recorded_value"], "recorded_rate_basis": кількість["recorded_basis"],
        "condition_reference_low": минуле.get("reference_low"),
        "condition_reference_high": минуле.get("reference_high"),
        "condition_reference_unit": "SOWN_SEEDS_PER_HA",
        "count_input": кількість, "matrix_context": к,
        "past_assessment": минуле, "future_assessment": майбутнє,
        "hypothetical_past_delta_t_ha": тонни,
        "signed_delta_y_t_ha": історичний_знак,
        "signed_delta_y_low_t_ha": -тонни["max"] if історичний_знак is not None else None,
        "signed_delta_y_high_t_ha": -тонни["min"] if історичний_знак is not None else None,
        "future_yield_baseline": baseline,
        "future_conditional_delta_t_ha": future_tonnes,
        "future_money_valuation": future_money,
        "future_comparison": {
            "a": "Повторення записаної норми за медіанних умов",
            "b": "Усунення її невідповідності погодженому діапазону без призначення точної норми",
            "effect": "Умовний усувний недобір за профілем v2",
            "not_a_guaranteed_recovery": True},
        "forward_opportunity_signed_delta_y_t_ha": future_tonnes["central"] if future_tonnes else None,
        "forward_numeric_state": "OWNER_MEDIAN_CONTEXT_EXPERT_SCENARIO" if future_tonnes else МАЙБУТНЄ_НЕВІДОМЕ,
        "forward_numeric_missing_reason": None if future_tonnes else "NO_QUALIFIED_FUTURE_PERCENT_OR_OWN_CROP_BASELINE",
        "future_is_not_capped_by_historical_yield_gap": True,
        "future_is_not_added_to_historical_yield_gap": True,
        "future_uses_its_own_percent_and_baseline": True,
        "future_percent_is_a_separate_median_climate_scenario": True,
        "past_is_explanation_not_hindsight_judgement_of_the_decision": True,
        "is_an_expert_model_not_a_measurement": True,
        "is_a_historical_proven_cause": False, "is_a_p2_booking": False,
        "is_canonical_envelope_money": False, "is_a_seeder_prescription": False,
        "is_a_return_on_investment": False, "summable_with_any_other_stream": False,
        "source_anchors": [минуле.get("reference_url")],
        "loss_percent_is_not_a_statistical_confidence_interval": True,
        "past_money_valuation": гроші,
        "money_stream": "EXPERT_MODELLED_CONDITIONAL_GROSS",
        "money_is_modelled_not_proven": True,
        "money_withheld_because": гроші["money_withheld_because"],
        "future_money_withheld_because": future_money["money_withheld_because"],
    }

    from . import неповні_умови as PC
    if кількість.get('values') is None:
        # A reference is useful without a recorded rate, but is never an effect.
        result['reference_scenarios'] = {}
        for horizon in ('past', 'future'):
            cases, domains, total, error = PC.variants(культура, к, horizon)
            for case in cases:
                case['reference'] = профіль_v2(case['rule_id'], None)
            result['reference_scenarios'][horizon] = {
                'scenarios': cases, 'variant_count': total, 'error': error,
                'is_operation_assessment': False, 'is_yield_gain': False,
                'all_variants_retained': len(cases) == total}
    result['context_scenarios'] = {
        horizon: PC.evaluate(культура, к, horizon, кількість, факт, ворота)
        for horizon in ('past', 'future')
        if not к.get(horizon + '_rule_id') and кількість.get('values') is not None
    }
    return result
