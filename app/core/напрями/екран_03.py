# -*- coding: utf-8 -*-
"""Збирач payload екрана 03 · ОДИН авторитетний адаптер для фронтенду.

ЩО ВІН ВІДДАЄ. На одне поле: тожсамість, покриття даними, перелік
культуро-сезонів, ЗНАКОВЕ відхилення факт–еталон по кожному з них, девʼять
напрямів управління з доказами й кандидатами дій, звʼязані канонічні claims,
підтримані числа, причини, чому числа немає.

ЩО ВІН НЕ РОБИТЬ. Не рахує еталона, не рахує причинності, не рахує води, не
рахує грошей. Усе це вже пораховано: він читає й розкладає. Другого джерела
правди тут не зʼявляється.

ЗНАК ЗБЕРІГАЄТЬСЯ ТРЬОМА ОКРЕМИМИ ЧИСЛАМИ.

    signed_deviation_t_ha = actual − reference      може бути відʼємним
    shortfall_t_ha        = max(reference − actual, 0)
    outperformance_t_ha   = max(actual − reference, 0)

Плюс НІКОЛИ не стає відʼємною грошовою втратою: сувора історична атрибуція
користується невідʼємним фізичним недобором, і це інше подання.
"""
import statistics as st

from app.core.напрями import (ЗЕРНО_ПОЛЯ, КЛЮЧІ, НЕ_ОЦІНЕНО, НЕЙТРАЛЬНО,
                              НЕВІДОМО, ОБМЕЖУЄ, ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО,
                              СПРИЯТЛИВО, СХЕМА, ВЕРСІЯ, специфікація)
from app.core.напрями import гроші as ГР
from app.core.напрями import дані as НД
from app.core.напрями import кількісно as КВ
from app.core.напрями import оцінювачі as ОЦ
from app.core.напрями import клієнт_сівби as КС

# Поля знакового відхилення, які адаптер бере з артефакту еталона. Перелік
# закритий: усе інше екранові 03 не потрібне, а зайве поле — це зайвий шанс
# розійтись із методом.
ПОЛЯ_ЕТАЛОНА = (
    "actual_t_ha", "reference_t_ha", "reference_central_t_ha",
    "signed_deviation_t_ha", "shortfall_t_ha", "outperformance_t_ha",
    "physical_shortfall_central_t_ha", "reference_status", "reference_basis",
    "support_confidence", "reference_method_version", "reference_profile_id",
    "reference_money_eligible", "shortfall_money_ready",
    "local_empirical_evidence_state", "comparability_class",
    "qualifying_peer_fields", "data_snapshot_id",
)

ВІДХИЛЕННЯ_МІНУС = "BELOW_REFERENCE"
ВІДХИЛЕННЯ_ПЛЮС = "ABOVE_REFERENCE"
ВІДХИЛЕННЯ_НУЛЬ = "AT_REFERENCE"
ВІДХИЛЕННЯ_НЕМАЄ = "NOT_ESTABLISHED"
ДОПУСК_Т_ГА = 1e-9


def _число(x):
    try:
        return None if x is None else float(x)
    except (TypeError, ValueError):
        return None


# ── КЛАС ЕТАЛОНА · прийнятий проти відтвореного ──────────────────────
ЕТАЛОН_ПРИЙНЯТИЙ = "ACCEPTED_Y4_SNAPSHOT"
# ЖОДНОГО АВТОРИТЕТУ ЗА ЗАМОВЧУВАННЯМ.
#
# Поки прийнятий знімок не названий і не звірений, еталон цього
# прогону НЕ прийнятий. Раніше відсутність оголошення читалась як
# «значить, прийнятий», і звичайний шлях API міг видати відтворену
# діагностику за прийнятий авторитет. Тепер невідоме має власне імʼя,
# а канонічні грошові ворота відкриває лише позитивна звірка.
ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ = "ACCEPTED_Y4_NOT_VERIFIED"
ЕТАЛОН_ВІДТВОРЕНИЙ = "PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT"
ЕТАЛОН_НЕ_ВСТАНОВЛЕНИЙ = "REFERENCE_NOT_ESTABLISHED"


def клас_еталона(знімок_прогону, прийнятий_знімок):
    """Чи цей еталон — ПРИЙНЯТИЙ, чи лише відтворений із джерела.

    ЧОМУ ЦЕ ОКРЕМЕ ПОЛЕ. Відтворити Y4 з авторизованого джерела можна й
    тоді, коли прийнятого артефакту під рукою немає. Таке відтворення
    корисне як фізична діагностика, але воно НЕ стає авторитетом: якщо
    відпечаток знімка не той, що прийнятий, число лишається явно
    попереднім, а канонічні грошові ворота — закритими.
    """
    if not прийнятий_знімок:
        return {"reference_class": ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ,
                "accepted_snapshot_id": None,
                "run_snapshot_id": знімок_прогону,
                "accepted_snapshot_declared": False,
                "matches_the_accepted_snapshot": None,
                "replay_silently_promoted_to_authority": False,
                "canonical_money_gate_blocked_by_the_mismatch": True,
                "fails_closed_without_a_declared_accepted_snapshot": True,
                "why": "no accepted snapshot identity was declared to this "
                       "run: the reference of this run is usable as a "
                       "physical diagnostic and is NOT an accepted "
                       "authority, so the canonical money gate stays shut"}
    збіг = str(знімок_прогону) == str(прийнятий_знімок)
    return {
        "reference_class": (ЕТАЛОН_ПРИЙНЯТИЙ if збіг
                            else ЕТАЛОН_ВІДТВОРЕНИЙ),
        "accepted_snapshot_id": прийнятий_знімок,
        "run_snapshot_id": знімок_прогону,
        "accepted_snapshot_declared": True,
        "matches_the_accepted_snapshot": збіг,
        "replay_silently_promoted_to_authority": False,
        "canonical_money_gate_blocked_by_the_mismatch": not збіг,
        "why": (None if збіг else
                "this run reproduced the reference from the available source "
                "and its fingerprint is NOT the accepted one: the physical "
                "diagnostic stays usable, the canonical money gate does not"),
    }


def знакове_відхилення(рядок, y0_факт_т_га=None, клас=None):
    """Знак, недобір і перевищення — три окремі числа з одного еталона.

    ФАКТ НЕ ЗАЛЕЖИТЬ ВІД ЕТАЛОНА. Спостережений урожай — це факт Y0, і він
    лишається на екрані навіть тоді, коли прийнятого Y4, компаратора чи P2
    немає. Раніше факт діставався ЛИШЕ з рядка артефакту еталона, тому поле
    без еталона виглядало полем без урожаю. Тепер `y0_факт_т_га` — чесний
    запас: він приходить із Y0, а не з Y4.

    Де еталона немає, не зʼявляється нуль: зʼявляється `NOT_ESTABLISHED`.
    Вигаданий нуль виглядав би як «поле точно на еталоні», чого ми не знаємо.
    """
    рядок = рядок or {}
    y4_вкладений_факт = _число(рядок.get("actual_t_ha"))
    y0_факт = _число(y0_факт_т_га)
    # The canonical ACTUAL is Y0. Y4 is a derived/reference artifact and
    # may carry an outdated embedded actual. Missing Y0 is handled as a
    # typed fallback to that Y4 value, never by silently declaring 0.
    конфлікт = (y0_факт is not None and y4_вкладений_факт is not None
                and abs(y0_факт - y4_вкладений_факт) > 5e-5)
    факт = y0_факт if y0_факт is not None else y4_вкладений_факт
    джерело_факту = ("Y0_FACTUAL_YIELD" if y0_факт is not None
                     else "Y4_SEAM" if факт is not None else None)
    еталон = _число(рядок.get("reference_t_ha"))
    if еталон is None:
        еталон = _число(рядок.get("reference_central_t_ha"))
    клас = dict(клас or {})
    if конфлікт:
        # Keep the historical reference visible only as a diagnostic
        # comparator, but never allow its incompatible factual carrier
        # to feed Y4/P2 canonical history money.
        клас["source_reference_class_before_conflict"] = клас.get(
            "reference_class")
        клас["reference_class"] = "Y0_Y4_FACTUAL_CONFLICT"
        клас["canonical_money_gate_blocked_by_the_mismatch"] = True
        клас["why"] = ("Y0 factual yield differs from the actual yield "
                       "embedded in the Y4 reference artifact: the Y0 "
                       "fact prevails, and historical money is blocked "
                       "pending source reconciliation")
    if факт is None or еталон is None:
        return {
            "state": ВІДХИЛЕННЯ_НЕМАЄ,
            "actual_yield_t_ha": факт,
            "actual_yield_source": джерело_факту,
            "y0_actual_t_ha": y0_факт,
            "y4_embedded_actual_t_ha": y4_вкладений_факт,
            "y0_y4_factual_conflict": конфлікт,
            "historical_money_blocked_due_to_factual_conflict": конфлікт,
            "actual_yield_survives_an_absent_reference": факт is not None,
            "reference_t_ha": еталон,
            "reference_class": (клас.get("reference_class")
                                if еталон is not None
                                else ЕТАЛОН_НЕ_ВСТАНОВЛЕНИЙ),
            "reference_snapshot": клас or None,
            "signed_deviation_t_ha": None,
            "shortfall_t_ha": None,
            "outperformance_t_ha": None,
            "why_not_established": ("no factual yield" if факт is None
                                    else "no valid comparison reference"),
            "absent_reference_became_zero": False,
            "absent_actual_became_zero": False,
        }
    знак = round(факт - еталон, 6)
    недобір = round(max(еталон - факт, 0.0), 6)
    перевищення = round(max(факт - еталон, 0.0), 6)
    стан = (ВІДХИЛЕННЯ_НУЛЬ if abs(знак) <= 1e-6
            else ВІДХИЛЕННЯ_ПЛЮС if знак > 0 else ВІДХИЛЕННЯ_МІНУС)
    # Збережений недобір конверта мусить збігатись із порахованим: інакше
    # адаптер показував би інше число, ніж те, на якому стоїть атрибуція.
    збережений = _число(рядок.get("physical_shortfall_central_t_ha"))
    if збережений is None:
        збережений = _число(рядок.get("shortfall_t_ha"))
    # An accepted historical Y4 reference must value EXACTLY its approved
    # shortfall envelope. The old implementation EXPOSED disagreement as a
    # boolean, yet continued forwarding its money-eligibility flags as true:
    # that can give canonical UAH for a physical gap whose stored Y4
    # envelope says something else. Missing stored value remains UNKNOWN
    # (not automatically a contradiction); an explicit mismatched value
    # closes the dependent historical money, not the physical diagnostic.
    узгоджено_із_еталоном = (
        збережений is None or abs(збережений - недобір) <= 5e-4)
    конфлікт_конверта = not узгоджено_із_еталоном
    if конфлікт_конверта and not конфлікт:
        клас["source_reference_class_before_conflict"] = клас.get(
            "reference_class")
        клас["reference_class"] = "Y4_STORED_SHORTFALL_CONFLICT"
        клас["canonical_money_gate_blocked_by_the_mismatch"] = True
        клас["why"] = (
            "the stored Y4 physical shortfall disagrees with the gap "
            "recomputed from canonical Y0 actual and the Y4 reference; "
            "the physical diagnostic survives, the historical money "
            "gate closes pending reconciliation")
    return {
        "state": стан,
        "actual_yield_t_ha": факт,
        "actual_yield_source": джерело_факту,
        "y0_actual_t_ha": y0_факт,
        "y4_embedded_actual_t_ha": y4_вкладений_факт,
        "y0_y4_factual_conflict": конфлікт,
        "historical_money_blocked_due_to_factual_conflict": конфлікт,
        "actual_yield_survives_an_absent_reference": True,
        "reference_class": клас.get("reference_class",
                            ЕТАЛОН_НЕ_ПЕРЕВІРЕНИЙ),
        "reference_snapshot": клас or None,
        "reference_t_ha": еталон,
        "signed_deviation_t_ha": знак,
        "shortfall_t_ha": недобір,
        "outperformance_t_ha": перевищення,
        "stored_physical_shortfall_t_ha": збережений,
        "agrees_with_stored_shortfall": узгоджено_із_еталоном,
        "y4_stored_shortfall_conflict": конфлікт_конверта,
        "historical_money_blocked_due_to_stored_shortfall_conflict": (
            конфлікт_конверта),
        "positive_deviation_is_a_negative_money_loss": False,
        "absent_reference_became_zero": False,
        "absent_actual_became_zero": False,
        "reference_status": рядок.get("reference_status"),
        "reference_basis": рядок.get("reference_basis"),
        "reference_confidence": рядок.get("support_confidence"),
        "reference_method_version": рядок.get("reference_method_version"),
        "reference_profile_id": рядок.get("reference_profile_id"),
        "reference_money_eligible": (
            False if конфлікт or конфлікт_конверта
            else рядок.get("reference_money_eligible")),
        "shortfall_money_ready": (
            False if конфлікт or конфлікт_конверта
            else рядок.get("shortfall_money_ready")),
        "y4_original_reference_money_eligible": рядок.get(
            "reference_money_eligible"),
        "y4_original_shortfall_money_ready": рядок.get(
            "shortfall_money_ready"),
        "local_empirical_evidence_state": рядок.get(
            "local_empirical_evidence_state"),
        "comparability_class": рядок.get("comparability_class"),
        "qualifying_peer_fields": рядок.get("qualifying_peer_fields"),
    }


def _атрибуція(розклад):
    """Суворий і діагностичний шари P2 — як вони є, без перерахунку."""
    if not розклад:
        return {"state": "NO_P2_ATTRIBUTION_FOR_THIS_TARGET"}
    return {
        "state": "AVAILABLE",
        "physical_shortfall_t_ha": розклад.get("physical_shortfall_t_ha"),
        "strict_attributed_t_ha": розклад.get("attributed_total_t_ha"),
        "strict_unattributed_t_ha": розклад.get("unattributed_t_ha"),
        "raw_modelled_pressure_total_t_ha": розклад.get(
            "raw_modelled_pressure_total_t_ha"),
        "diagnostic_contribution_to_yield_gap_t_ha": розклад.get(
            "diagnostic_contribution_to_yield_gap_t_ha"),
        "identity_check": розклад.get("identity_check"),
        "reference_gate": розклад.get("reference_gate"),
        "attribution_method_version": розклад.get(
            "attribution_method_version"),
        "strict_plus_unattributed_equals_shortfall": (
            (розклад.get("identity_check") or {}).get("holds")),
        "diagnostic_reduces_strict_unattributed": False,
    }


def _неприйнятий_p2_не_є_суворою_бронею(знак, атриб, напрями):
    """Revoke the DISPLAY/API authority of a stale P2 physical carrier.

    P2 itself is LOCKED and is not recalculated here. The raw old
    decomposition may be useful as PROVISIONAL diagnostics, but it cannot
    be shown as a current strict cause booking on an unverified Y4/Y0
    field-season. Monetary valuation may be blocked elsewhere; this
    protects independent API/UI/solver consumers of physical P2 numbers.
    """
    if атриб.get("state") != "AVAILABLE":
        return атриб, напрями
    дозволено = bool(
        знак.get("reference_class") == ЕТАЛОН_ПРИЙНЯТИЙ
        and знак.get("reference_money_eligible") is True
        and знак.get("shortfall_money_ready") is True
        and знак.get("agrees_with_stored_shortfall") is not False
        and знак.get("y0_y4_factual_conflict") is not True
        and атриб.get("strict_plus_unattributed_equals_shortfall") is True)
    атриб["accepted_p2_strict_booking_for_this_y0_y4"] = дозволено
    атриб["p2_strict_booking_depends_on_accepted_reference"] = True
    if дозволено:
        return атриб, напрями
    # Keep the SOURCE's historical diagnostic evidence under separate
    # typed names; clear public strict-booking keys and false identities.
    атриб["source_p2_unverified_physical"] = {
        "reported_attributed_t_ha": атриб.get("strict_attributed_t_ha"),
        "reported_unattributed_t_ha": атриб.get("strict_unattributed_t_ha"),
        "reported_envelope_identity_holds": атриб.get(
            "strict_plus_unattributed_equals_shortfall"),
        "is_accepted_canonical_attribution": False,
        "is_a_p2_booking_for_this_reference": False,
    }
    атриб.update({
        "state": "P2_SOURCE_PROVISIONAL_NOT_CANONICAL",
        "strict_attributed_t_ha": None,
        "strict_unattributed_t_ha": None,
        "strict_plus_unattributed_equals_shortfall": None,
        "source_reference_class": знак.get("reference_class"),
        "why_not_canonical": (
            "P2 physical source exists, but the field-season's accepted Y4 "
            "and Y0 facts or stored shortfall are not jointly verified. "
            "Historic P2 SOURCE numbers remain diagnostic, not a confirmed "
            "strict booking or a newly attributable loss."),
    })
    for напрям in напрями:
        суворі = list(напрям.get("strict_historical_attributions") or ())
        if суворі:
            напрям["unverified_p2_source_qualifiers"] = [
                {"cause_id": в.get("cause_id"),
                 "effect_claim_id": в.get("effect_claim_id"),
                 "reported_source_booking_t_ha": в.get(
                     "booked_physical_loss_t_ha"),
                 "is_accepted_strict_booking": False,
                 "not_for_canonical_money": True}
                for в in суворі]
            напрям["strict_historical_attributions"] = []
        напрям["strict_attribution_reference_gate"] = (
            "P2_SOURCE_PROVISIONAL_NOT_CANONICAL")
        for доказ in напрям.get("negative_evidence") or ():
            if isinstance(доказ, dict) and "strict_booked_t_ha" in доказ:
                доказ["unverified_p2_source_booked_t_ha"] = доказ.pop(
                    "strict_booked_t_ha")
                доказ["is_a_canonical_p2_booking"] = False
        for к in ("quantities",):
            кількості = напрям.get(к) or {}
            if "strict_attributed_loss" in кількості:
                кількості["strict_attributed_loss"] = КВ.заблоковано(
                    "t/ha", КВ.ЗАМОК_КОНТРАКТУ,
                    "Y4/Y0 source not jointly verified; unaccepted P2 "
                    "booking is diagnostic-only",
                    рівень=КВ.РІВЕНЬ_СУВОРО)
        складові = напрям.get("component_assessments") or {}
        if "historical_water_loss_booked_t_ha" in складові:
            складові["p2_source_unverified_water_booking_t_ha"] = (
                складові.pop("historical_water_loss_booked_t_ha"))
            складові["p2_source_is_not_accepted_canonical_booking"] = True
    return атриб, напрями


def знак_цілі(ціль, дані):
    """ЄДИНИЙ нормалізований знак урожаю цієї цілі · один авторитет на всіх.

    ЧОМУ ЦЕ ОКРЕМА ФУНКЦІЯ. Екран рахував знак із запасом Y0 і з класом
    прийнятого еталона, а напрям D1 діставав свій знак окремо — з голого
    рядка артефакту. Два читачі того самого поле-сезону могли розійтись:
    екран бачив факт Y0 і попередній еталон, D1 — відсутній факт і
    невідомий клас, а його орієнтовна гривня не знала, що канонічні
    ворота закриті. Тепер знак рахується ТУТ, один раз на ціль, і йде
    донизу входом.

    Нормалізація одна й та сама: факт — з рядка еталона, а якщо його там
    немає, із Y0 (1 т/га = 10 ц/га); клас еталона — зі звірки відпечатка
    прогону з прийнятим знімком.
    """
    рядок = дані.еталон(ціль) or {}
    y0 = _число(ціль.get("yield_c_ha"))
    return знакове_відхилення(
        рядок, y0_факт_т_га=(None if y0 is None else round(y0 / 10.0, 6)),
        клас=клас_еталона(дані.знімок, дані.прийнятий_знімок))


def сезон_поля(ціль, дані):
    """Один `поле × культура × сезон`: знак, девʼять напрямів, атрибуція.

    ТОЖСАМІСТЬ ТУТ ЗАВЖДИ СПРАВЖНЯ. Збирач payload не вміє маскувати — і це
    навмисно: інакше той самий код міг би віддати живому екрану маску
    замість поля, а сезонні розрахунки відірвались би від поля, якому
    належать. Маскування живе рівно в одному місці — на межі tracked-
    артефакту валідації (`перевірки/напрями_екрана_03.py`).
    """
    # ЗНАК РАХУЄТЬСЯ ПЕРЕД НАПРЯМАМИ Й ЇДЕ В НИХ ВХОДОМ.
    #
    # Порядок не косметичний: доки напрями оцінювались першими, D1 не мав
    # змоги побачити той самий знак — і діставав свій власний.
    знак = знак_цілі(ціль, дані)
    оцінки = ОЦ.оцінити_ціль(ціль, дані, знак=знак)
    напрями = [о.як_словник() for о in оцінки]
    атриб = _атрибуція(дані.атрибуція_p2(ціль))
    атриб, напрями = _неприйнятий_p2_не_є_суворою_бронею(
        знак, атриб, напрями)
    # ЦІНА ЦЬОГО ГОСПОДАРСТВА Й ЦІЄЇ КУЛЬТУРИ. Підміни іншою культурою не
    # буває: ворота називають, чого саме бракує.
    ворота = дані.ворота_ціни(ціль["crop"])
    гроші = ГР.оцінити_недобір(знак, ворота, атриб)
    # ТРЕТІЙ ЕКОНОМІЧНИЙ ПОТІК · орієнтовний масштаб МОЖЛИВОГО недобору.
    # Він стоїть ПОРУЧ із канонічним числом, а не замість нього, і не
    # сумується ні з ним, ні з майбутнім сценарієм.
    орієнтовно = ГР.оцінити_орієнтовний_масштаб(знак, ворота, атриб)
    # Сценарії отримують ПРОГНОЗНУ валову вартість окремо від історії.
    for н in напрями:
        н["conditional_scenarios"] = [
            ГР.оцінити_сценарій(с, ворота)
            for с in (н.get("conditional_scenarios") or ())]
    стани = {}
    напрямки_оцінки = {}
    for о in оцінки:
        стани[о.state] = стани.get(о.state, 0) + 1
        напрямки_оцінки[о.direction] = напрямки_оцінки.get(о.direction, 0) + 1
    return {
        "canonical_field_id": ціль["field"],
        "crop": ціль["crop"],
        "crop_reconciliation": ціль.get("crop_reconciliation"),
        "season": ціль["season"],
        "signed_yield": знак,
        "historical_attribution": атриб,
        "historical_valuation": гроші,
        "indicative_gap_valuation": орієнтовно,
        "economic_streams": {
            "canonical_historical_shortfall": "historical_valuation",
            "indicative_gap_economic_scale": "indicative_gap_valuation",
            "future_action_opportunity": "directions[].conditional_scenarios",
            "streams_are_never_summed": True,
            "streams_are_never_conflated": True},
        "quantitative_coverage": _покриття_чисел(напрями),
        "directions": [КС.напрям(н) for н in напрями],
        "direction_evaluation_states": dict(sorted(стани.items())),
        "direction_assessment_directions": dict(
            sorted(напрямки_оцінки.items())),
        "directions_evaluated": sum(
            1 for о in оцінки if о.state in СТАНИ_З_ОЦІНКОЮ),
        "directions_total": len(КЛЮЧІ),
        "nine_effects_sum_to_the_shortfall": False,
    }


СТАНИ_З_ОЦІНКОЮ = (ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО)


def _сценарій(о):
    """Сценарій майбутньої дії · це НЕ величина поля.

    Він теж несе `status` і `evidence_level`, тому без цієї перевірки
    потрапляв у лічильник величин і подвійно займав і покриття чисел, і
    перелік сценаріїв.
    """
    return isinstance(о, dict) and ("action_id" in о
                                    or "conditional_delta_y" in о)


def _величини(об):
    """Усі ВЕЛИЧИНИ напряму, на будь-якій глибині вкладення.

    Сценарії сюда не входять: вони лежать у `conditional_scenarios` і
    рахуються окремо, інакше одне й те саме займало б і покриття чисел, і
    перелік сценаріїв.
    """
    якщо = []

    def обійти(о, глибина=0):
        if глибина > 4 or _сценарій(о):
            return
        if isinstance(о, dict):
            if "status" in о and "evidence_level" in о:
                якщо.append(о)
                return
            for значення in о.values():
                обійти(значення, глибина + 1)
        elif isinstance(о, list):
            for е in о:
                обійти(е, глибина + 1)

    обійти(об or {})
    return якщо


def числове(значення):
    """Чи це справді ЧИСЛО. Дата сівби й назва гібрида — не числа."""
    return (isinstance(значення, (int, float))
            and not isinstance(значення, bool))


def _покриття_чисел(напрями):
    """Що саме пораховано · ЧИСЛА окремо від записаних фактів.

    ЦЕ НЕ ЛІЧИЛЬНИК ЗАПОВНЕНИХ КАРТОК. 1080 заповнених записів — не 1080
    кількісно встановлених ефектів. І «пораховано» теж не одне: записана
    дата сівби — це ФАКТ, а не порахована величина, і змішувати їх в
    одному числі покриття означало б завищити кількісне покриття.

        numeric_computed          справжнє число (включно з нулем)
        recorded_facts            текст або дата з протоколу/журналу
        legitimate_zeros          пораховано рівно нуль
        transferred_diagnostics   перенесена модель · рівень B
        conditional_scenarios     умовні сценарії майбутньої дії
        strict_attributions       сувора історична бронь · рівень C
        blocked                   числа немає, перешкода названа
    """
    статуси, перешкоди, рівні = {}, {}, {}
    сценаріїв = оцінених_сценаріїв = 0
    d1_low_past_money = d1_low_future_money = 0
    separate = {k:0 for k in ['d1_genotype_past_money', 'd1_genotype_future_money', 'd1_context_past_money', 'd1_context_future_money']}
    суворих = діагностичних = 0
    числових = фактів = нулів = перенесених = 0
    for н in напрями:
        for в in _величини(н.get("quantities")):
            статуси[в["status"]] = статуси.get(в["status"], 0) + 1
            рівні[в["evidence_level"]] = рівні.get(в["evidence_level"], 0) + 1
            if в.get("obstruction"):
                перешкоди[в["obstruction"]] = перешкоди.get(
                    в["obstruction"], 0) + 1
            if в["status"] == КВ.ЗАБЛОКОВАНО:
                continue
            if числове(в.get("value")):
                числових += 1
                if в["status"] == КВ.ПОРАХОВАНО_НУЛЬ:
                    нулів += 1
                if в["status"] == КВ.ПЕРЕНЕСЕНА_МОДЕЛЬ:
                    перенесених += 1
            elif в.get("value") is not None:
                фактів += 1
        for с in (н.get("conditional_scenarios") or ()):
            сценаріїв += 1
            if с.get("preplanning_gross_uah_per_ha"):
                оцінених_сценаріїв += 1
        expert = (н.get("component_assessments") or {}).get("rate_expert_response") or {}
        for horizon in ("past", "future"):
            value = (expert.get(horizon + "_money_valuation") or {}).get("signed_uah_per_ha")
            if value is not None:
                if horizon == "past":
                    d1_low_past_money += 1
                else:
                    d1_low_future_money += 1
        components = н.get('component_assessments') or {}
        for horizon in ('past','future'):
            genotype = (components.get('genotype_bipolar_2x2') or {}).get(horizon) or {}
            for cell in genotype.values():
                money = cell.get('conditional_money_valuation') or {}
                if money.get('signed_uah_per_ha') is not None and not money.get('money_withheld_because'):
                    separate['d1_genotype_'+horizon+'_money'] += 1
            context = (expert.get('context_scenarios') or {}).get(horizon) or {}
            money = context.get('conditional_money_valuation') or {}
            if (money.get('signed_low_uah_per_ha') is not None and money.get('signed_high_uah_per_ha') is not None
                    and not money.get('money_withheld_because')):
                separate['d1_context_'+horizon+'_money'] += 1
        суворих += len(н.get("strict_historical_attributions") or ())
        for е in (н.get("effect_estimates") or ()):
            if е.get("result_status") == КВ.ЛИШЕ_ДІАГНОСТИКА:
                діагностичних += 1
    усього = sum(статуси.values())
    return {
        "quantities_examined": усього,
        "numeric_values_computed": числових,
        "legitimate_zeros": нулів,
        "recorded_text_or_date_facts": фактів,
        "transferred_model_values": перенесених,
        "quantities_blocked": статуси.get(КВ.ЗАБЛОКОВАНО, 0),
        "by_status": dict(sorted(статуси.items())),
        "by_evidence_level": dict(sorted(рівні.items())),
        "obstructions": dict(sorted(перешкоди.items())),
        "conditional_scenarios": сценаріїв,
        "conditional_scenarios_valued": оцінених_сценаріїв,
        **separate,
        "d1_low_past_money": d1_low_past_money,
        "d1_low_future_money": d1_low_future_money,
        "strict_attributions": суворих,
        "diagnostic_effects": діагностичних,
        "populated_entries_are_not_quantified_causal_effects": True,
        "recorded_facts_are_not_counted_as_numeric_coverage": True,
    }


# ── КЛАСИ ҒРУНТОВОГО КОНТЕКСТУ ───────────────────────────────────────
ҒРУНТ_ВИМІРЯНО = "MEASURED_HERE"
ҒРУНТ_ПЕРЕНЕСЕНО = "MODELLED_OR_TRANSFERRED"
ҒРУНТ_НЕ_ВСТАНОВЛЕНО = "NOT_ESTABLISHED"


def _ґрунтовий_контекст(ознаки, геометрія, зони, модельований=None):
    """Звідки взявся ґрунтовий контекст цього поля — і чого в ньому немає."""
    виміряно = (ознаки or {}).get("soil_source") == "laboratory"
    # МЕТЕОТОЧКА — ЦЕ НЕ ПЕРЕНЕСЕНИЙ ҒРУНТ.
    #
    # Тут стояла підміна: наявність метеоточки оголошувала клас
    # `MODELLED_OR_TRANSFERRED`, хоч `modelled_soil_values` дорівнює None.
    # На справжніх даних це дало 110 полів, яким продукт приписував
    # перенесений ґрунтовий шар, якого не існує. Присутність просторової
    # опори означає рівно одне: перенос БУДЕ можливий, коли зʼявиться
    # верифіковане джерело. Поки значень немає, клас — `NOT_ESTABLISHED`,
    # а готовність опори живе окремим, чесно названим полем.
    метеоточка = bool((геометрія or {}).get("метеоточка_id"))
    контур = НД.r_bool((геометрія or {}).get("має_контур"))
    координати_джерело = str(
        (геометрія or {}).get("джерело_координат") or "")
    # A known mean of contoured fields in the village is a WEAK spatial
    # proxy, never a measured individual field centre. Unlike a village
    # centre, it lies within documented farmland and can be considered for
    # provisional raster sampling if the coordinates are valid.
    слабка_просторова_опора = (
        координати_джерело
        == "геокод масиву (середнє по полях села з контуром)")
    широта = _число((геометрія or {}).get("центроїд_lat"))
    довгота = _число((геометрія or {}).get("центроїд_lon"))
    координати_коректні = (
        широта is not None and довгота is not None
        and широта == широта and довгота == довгота
        and 40.0 <= широта <= 60.0 and 20.0 <= довгота <= 45.0)
    поле_можна_просторово_привязати = (
        контур or (слабка_просторова_опора and координати_коректні))
    # МОДЕЛЬОВАНИЙ КЛАС ДАЮТЬ ЛИШЕ ЗНАЧЕННЯ, А НЕ НАМІР.
    #
    # Приватний шар (`перевірки/ґрунт_модельований.py`) кладе числа,
    # узяті з КРУПНОЇ публічної плитки області й вибрані локально в
    # центроїді. Якщо для цього поля значень немає — клас лишається
    # `NOT_ESTABLISHED`, бо наявність метеоточки перенесеним ґрунтом не є.
    модельований = модельований or {}
    значення = {к: в for к, в in модельований.items()
                if isinstance(в, dict) and в.get("value") is not None}
    клас = (ҒРУНТ_ВИМІРЯНО if виміряно else
            ҒРУНТ_ПЕРЕНЕСЕНО if значення else ҒРУНТ_НЕ_ВСТАНОВЛЕНО)
    return {
        "soil_context_class": клас,
        "measured_here": виміряно,
        "laboratory_profile_present": виміряно,
        "measured_zones_present": bool(зони),
        # ОПОРА ДЛЯ ПЕРЕНОСУ — ЦЕ ТОЧКА ПОЛЯ, А НЕ МЕТЕОСТАНЦІЯ.
        #
        # Тут стояло `bool(метеоточка_id)`: метеоточка є у всіх 133 полів,
        # тому поле з лише сільським геокодом звітувало готовність до
        # переносу, якої немає. Розташування метеостанції не є точкою
        # відбору ґрунту — воно взагалі не про ґрунт.
        #
        # Придатна точка є рівно тоді, коли або є ВИМІРЯНИЙ контур (отже
        # справжній центроїд поля), або шар уже дістав значення в цій
        # точці. У 51 поля з геокодом «центр села» немає ні того, ні
        # того — і саме їх цей прапор більше не підписує готовими.
        "spatial_context_available_for_future_transfer": bool(
            поле_можна_просторово_привязати or значення),
        "spatial_point_provenance_class": (
            "MEASURED_FIELD_CONTOUR" if контур
            else "VILLAGE_CONTOURED_FIELDS_MEAN_WEAK"
            if слабка_просторова_опора and координати_коректні
            else "VILLAGE_CENTRE_UNUSABLE"
            if "центр села" in координати_джерело
            else "UNVERIFIED_FIELD_POINT"),
        "weather_point_present": метеоточка,
        "weather_point_is_not_a_soil_sampling_point": True,
        "spatial_basis_is_not_a_modelled_soil_layer": True,
        "weather_point_presence_was_read_as_modelled_soil": False,
        "weather_point_presence_was_read_as_transfer_readiness": False,
        # «так» / «ні» з реєстру — РЯДКИ, і `bool("ні")` правдивий. Той
        # самий нормалізатор, що в тожсамості поля: інакше продукт
        # оголошував би виміряний контур на 88 полях, де його немає.
        "field_contour_present": НД.r_bool((геометрія or {}).get(
            "має_контур")),
        "spatial_basis_available": {
            "weather_point": (геометрія or {}).get("метеоточка_id"),
            "distance_to_weather_point_km": (геометрія or {}).get(
                "відстань_до_метеоточки_км"),
            "area_ha": (геометрія or {}).get("площа_га")},
        "modelled_soil_values": значення or None,
        "modelled_soil_source": (
            (модельований.get("_provenance") or {}).get("source_product")
            if значення else None),
        # ЯКІСТЬ ШАРУ ЇДЕ РАЗОМ ІЗ ШАРОМ — АЛЕ ЦЕ НЕ ЗСУВ МОДЕЛІ.
        #
        # Я писав тут «звірка показала систематичний зсув». Це було
        # неправильно, і координатор це виправив: порівнюються ОДНА
        # комірка растра 0–5 см у точці й ЛАБОРАТОРНИЙ агрегат поля,
        # глибина якого в нормалізованому вході не записана. Верхні 5 см
        # не те саме, що орний шар, а точка не те саме, що середнє по
        # полю, тому різниця між ними не є ні зсувом моделі, ні
        # калібруванням.
        #
        # Числа лишаються видимими разом із шаром; непридатність для
        # польових рішень стоїть на НЕрівності опор і точковій підставі
        # 250 м, а не на доведеному зсуві.
        "modelled_soil_validation": (
            (модельований.get("_provenance") or {}).get("lab_comparison")
            if значення else None),
        "modelled_soil_is_fit_for_agronomic_decisions": False,
        "modelled_soil_why_absent": (
            None if виміряно or значення else
            "no verified external soil or landscape source is registered in "
            "this build, and the runtime performs no network query: a "
            "modelled value would be invented, so the state is named instead"),
        # ПРИЧИНА ВІДСУТНОСТІ НЕ МОЖЕ СТОЯТИ ТАМ, ДЕ ЗНАЧЕННЯ Є.
        #
        # Цей рядок тверджував «NO transferred numeric soil layer» щоразу,
        # коли поле не має лабораторії — тобто й на 59 полях, у яких
        # перенесений шар САМЕ Є. Твердження було просто неправдиве.
        "why_not_modelled_or_transferred": (
            None if виміряно or значення else
            "a measured field contour provides a field sampling point, "
            "but the private soil layer contains no validated numeric "
            "prediction for this field" if контур else
            "a weak farmland-position proxy is recorded, but no valid "
            "modelled soil value is present for this field; a village "
            "mean is not an individual measured centroid"
            if слабка_просторова_опора and координати_коректні else
            "the only location is a village-centre geocode, not an "
            "individual field soil sampling point"
            if "центр села" in координати_джерело else
            "there is no verified field-level soil sampling position "
            "and no valid modelled soil prediction for this field"),
        "modelled_values_are_presented_as_measured": False,
        "within_field_zones_invented": False,
        "field_contour_invented": False,
        "provenance_contract_required_for_a_modelled_value": [
            "source identity", "spatial resolution", "observation date",
            "transfer method", "MODELLED_OR_TRANSFERRED label"],
    }


def покриття_поля(поле, дані):
    """Які шари даних це поле справді має. Без них жоден напрям не бреше."""
    ознаки = дані.ознаки(поле) or {}
    геометрія = дані.геометрія(поле) or {}
    сезони = дані.сезони_поля(поле)
    з_журналом = [с for с in сезони
                  if (дані.сезон(поле, с["season"]) or {}).get(
                      "management_source")]
    зони = дані.унікальні_зони(поле)
    покриття = {
        "yield_history_seasons": len(сезони),
        "seasons_with_an_operation_record": len(з_журналом),
        "soil_laboratory": ознаки.get("soil_source") == "laboratory",
        "soil_protocol_date": ознаки.get("state_measured_at"),
        "soil_protocol_is_later_than_every_season": bool(
            ознаки.get("state_as_of_year") and сезони
            and int(ознаки["state_as_of_year"]) >= max(
                int(с["season"]) for с in сезони)),
        "measured_soil_zones": len(зони),
        "zonal_rows_read": len(дані.зони(поле)),
        "terrain_derivatives": ознаки.get("terrain_source"),
        # «так» / «ні» з реєстру — РЯДКИ, і `bool("ні")` правдивий. Тому
        # тут стоїть той самий нормалізатор, що й у тожсамості поля:
        # інакше продукт оголошував би виміряний контур там, де його немає.
        "field_contour": НД.r_bool(геометрія.get("має_контур")),
        "field_contour_source": геометрія.get("джерело_координат"),
        "field_area_ha": геометрія.get("площа_га"),
        "weather_point": геометрія.get("метеоточка_id"),
        "deep_profile_cohort": поле in дані.глибокі,
        "deep_profile_is_an_evidence_depth_not_a_field_filter": True,
        "field_traffic_layer": False,
        "measured_zonal_yield": False,
        # ── ҒРУНТОВИЙ КОНТЕКСТ · ТРИ РІЗНІ ВІДПОВІДІ ────────────────
        #
        # «Виміряно ТУТ», «перенесено / змодельовано» і «не встановлено» —
        # це три різні твердження, і друге НІКОЛИ не має права виглядати
        # першим. Поле без лабораторного профілю не вилітає з продукту:
        # воно лишається з тим просторовим контекстом, який справді є.
        #
        # ЧОГО ТУТ НЕМА. Жодного змодельованого ЧИСЛА ґрунту: у цьому
        # контейнері немає зареєстрованого перевіреного зовнішнього
        # ґрунтового джерела, а мережі в рантаймі немає взагалі. Тому
        # зʼявляється названий стан і провенансний контракт, а не вигадана
        # величина. Контур і внутрішньопольові зони не вигадуються ніде:
        # їх мають лише ті поля, де вони справді зняті.
        "soil_context": _ґрунтовий_контекст(
            ознаки, геометрія, зони,
            дані.ґрунт_модельований.get(поле)),
    }
    # ПОКРИТТЯ ЗАХИСТОМ — З РЕАЛЬНИХ ДЖЕРЕЛ, НЕ З КОНСТАНТИ.
    #
    # Чотири різні твердження, які не можна зливати в одну двійку: шар є в
    # господарстві · записи є в цього поля · обробки є в цьому сезоні ·
    # скаутинг і ефективність є взагалі. Остання відповідь — ні.
    покриття.update(покриття_захисту(поле, дані))
    return покриття


def покриття_захисту(поле, дані):
    """Чим саме підтверджений захист цього поля. Записана обробка — не доказ,
    що тиск був контрольований."""
    джерела = дані.джерела_захисту()
    сезони = дані.сезони_поля(поле)
    з_обробками = [с for с in сезони
                   if дані.захист_сезону(поле, с["season"])]
    усього = sum(len(дані.захист_сезону(поле, с["season"])) for с in сезони)
    return {
        "protection_source_available_for_the_farm": bool(джерела),
        "protection_sources": джерела,
        "protection_records_for_this_field": усього > 0,
        "protection_applications_recorded": усього,
        "seasons_with_a_protection_application": len(з_обробками),
        "seasons_without_a_protection_application": len(сезони) - len(
            з_обробками),
        "field_resistance_verdict_available": bool(дані.резистентність(поле)),
        "scouting_records": False,
        "measured_protection_efficacy": False,
        "recorded_application_proves_pressure_was_controlled": False,
        # Сумісність зі старим ключем: тепер він ПОХОДИТЬ із даних.
        "protection_layer": усього > 0,
    }


def поле(ід, дані, selected_event=None):
    """Повний payload одного поля для екрана 03 · справжня тожсамість."""
    якщо = дані.цілі_поля(ід)
    сезони = [сезон_поля(ц, дані) for ц in якщо]
    from . import контекст_події as СП
    from . import портрет_поля as ПП
    selection = СП.select(ід, дані, selected_event)
    event_bindings = СП.bind(selection, сезони, дані)
    portrait = ПП.build(ід, дані, selection, сезони)
    знаки = [с["signed_yield"] for с in сезони]
    встановлені = [з for з in знаки if з["state"] != ВІДХИЛЕННЯ_НЕМАЄ]
    розподіл = {}
    for з in знаки:
        розподіл[з["state"]] = розподіл.get(з["state"], 0) + 1
    напрями_поля = {}
    for ключ in КЛЮЧІ:
        свої = [н for с in сезони for н in с["directions"]
                if н["direction_key"] == ключ]
        стани = {}
        оцінки = {}
        for н in свої:
            стани[н["evaluation_state"]] = стани.get(
                н["evaluation_state"], 0) + 1
            оцінки[н["assessment_direction"]] = оцінки.get(
                н["assessment_direction"], 0) + 1
        # Напрям поля оцінений, якщо його оцінили хоч на одному сезоні.
        оцінений = any(н["evaluation_state"] in СТАНИ_З_ОЦІНКОЮ for н in свої)
        переважний = (ОБМЕЖУЄ if оцінки.get(ОБМЕЖУЄ) else
                      СПРИЯТЛИВО if оцінки.get(СПРИЯТЛИВО) else
                      НЕЙТРАЛЬНО if оцінки.get(НЕЙТРАЛЬНО) else НЕВІДОМО)
        напрями_поля[ключ] = {
            "direction_key": ключ,
            "evaluated_on_any_season": оцінений,
            "evaluation_state": (ОЦІНЕНО if оцінений else НЕ_ОЦІНЕНО),
            "field_level_assessment_direction": переважний,
            "seasons_evaluated": len(свої),
            "evaluation_states_by_season": dict(sorted(стани.items())),
            "assessment_directions_by_season": dict(sorted(оцінки.items())),
            "scope": (ЗЕРНО_ПОЛЯ if свої and свої[0]["assessment_scope"]
                      == ЗЕРНО_ПОЛЯ else "FIELD_CROP_SEASON"),
        }
    return {
        "schema": СХЕМА,
        "version": ВЕРСІЯ,
        "canonical_field_id": ід,
        "field_identity": дані.тожсамість(ід),
        # ГЛИБИНА ДОКАЗУ, А НЕ ФІЛЬТР ПОЛІВ. Поле з повним шаром P1/P2,
        # ґрунту й операцій називається глибоким; поле без якогось шару
        # лишається в продукті з тим, що про нього справді відомо, і
        # з названими прогалинами.
        "evidence_depth": ("DEEP_PROFILE" if ід in (дані.глибокі or ())
                           else "PARTIAL_PROFILE"),
        "evidence_depth_is_a_field_filter": False,
        "has_a_completed_yield_history": bool(якщо),
        "evidence_coverage": покриття_поля(ід, дані),
        "crop_seasons": [{"crop": ц["crop"], "season": ц["season"]}
                         for ц in якщо],
        "crop_seasons_count": len(якщо),
        "signed_yield_states": dict(sorted(розподіл.items())),
        "signed_deviation_summary": _зведення_знаку(встановлені),
        "seasons": сезони,
        "shared_selection": selection,
        "event_bindings": event_bindings,
        "historical_portrait": portrait,
        "d2_current": КС.обране(selection, event_bindings, сезони),
        "directions": [напрями_поля[к] for к in КЛЮЧІ],
        "direction_keys": list(КЛЮЧІ),
        "contract": специфікація(),
        "evaluator_inputs": ОЦ.специфікація_оцінювачів(),
        "data_snapshot_id": дані.знімок,
        "farm": дані.farm,
        "quantitative_coverage": _звести_покриття(сезони),
        "historical_valuation_summary": _звести_гроші(сезони),
        "price_authority": дані.ціни_провенанс,
        "quantities_contract": КВ.специфікація(),
        "valuation_contract": ГР.специфікація(),
        "money_present": True,
        "money_is_gross_shortfall_value_not_net_profit": True,
        # ПЕРЕТИН ДІЙ. Сценарії різних напрямів НЕ складаються: вапнування
        # підіймає pH і цим міняє доступність фосфору, тому їхні ΔY
        # перетинаються. Поділу перетину тут немає, і сума була б
        # подвійним обліком.
        "scenarios_must_not_be_summed": True,
        "why_scenarios_must_not_be_summed": (
            "actions interact: liming changes phosphorus availability, so "
            "their conditional gains overlap and no overlap split exists"),
        "nine_direction_effects_sum_to_the_signed_gap": False,
    }


def _звести_покриття(сезони):
    """Покриття числами по полю: чисельник і знаменник, не відсоток."""
    разом = {"quantities_examined": 0, "numeric_values_computed": 0,
             "legitimate_zeros": 0, "recorded_text_or_date_facts": 0,
             "transferred_model_values": 0,
             "quantities_blocked": 0, "conditional_scenarios": 0,
             "conditional_scenarios_valued": 0, "strict_attributions": 0,
             "diagnostic_effects": 0, "d1_low_past_money": 0, "d1_low_future_money": 0,
             'd1_genotype_past_money': 0, 'd1_genotype_future_money': 0, 'd1_context_past_money': 0, 'd1_context_future_money': 0}
    статуси, перешкоди = {}, {}
    for с in сезони:
        п = с.get("quantitative_coverage") or {}
        for к in разом:
            разом[к] += п.get(к, 0)
        for к, в in (п.get("by_status") or {}).items():
            статуси[к] = статуси.get(к, 0) + в
        for к, в in (п.get("obstructions") or {}).items():
            перешкоди[к] = перешкоди.get(к, 0) + в
    разом["by_status"] = dict(sorted(статуси.items()))
    разом["obstructions"] = dict(sorted(перешкоди.items()))
    разом["field_seasons"] = len(сезони)
    return разом


def _звести_гроші(сезони):
    """Історична оцінка по полю · тонни й гривні окремо, роки не складаються."""
    стани = {}
    оцінених = 0
    валова = 0.0
    недобір = 0.0
    for с in сезони:
        г = с.get("historical_valuation") or {}
        стани[г.get("state")] = стани.get(г.get("state"), 0) + 1
        якщо = г.get("gross_shortfall_value_uah_per_ha")
        if якщо is not None:
            оцінених += 1
            валова += float(якщо)
        if г.get("eligible_physical_shortfall_t_ha"):
            недобір += float(г["eligible_physical_shortfall_t_ha"])
    return {
        "field_seasons": len(сезони),
        "by_state": dict(sorted((str(к), в) for к, в in стани.items())),
        "field_seasons_valued": оцінених,
        "eligible_physical_shortfall_sum_t_ha": round(недобір, 6),
        "gross_shortfall_value_sum_uah_per_ha": (round(валова, 2)
                                                 if оцінених else None),
        "sum_is_over_field_seasons_not_one_season": True,
        "t_ha_is_not_summed_across_years_as_one_season": True,
    }


def _зведення_знаку(знаки):
    """Знак по сезонах поля. Тонни на гектар за роки НЕ складаються в один."""
    якщо = [з["signed_deviation_t_ha"] for з in знаки
            if з.get("signed_deviation_t_ha") is not None]
    if not якщо:
        return {"n": 0, "state": "NO_ESTABLISHED_SIGNED_DEVIATION"}
    return {
        "n": len(якщо),
        "seasons_below_reference": sum(1 for в in якщо if в < -1e-6),
        "seasons_above_reference": sum(1 for в in якщо if в > 1e-6),
        "seasons_at_reference": sum(1 for в in якщо if abs(в) <= 1e-6),
        "mean_signed_deviation_t_ha": round(st.mean(якщо), 6),
        "median_signed_deviation_t_ha": round(st.median(якщо), 6),
        "min_signed_deviation_t_ha": round(min(якщо), 6),
        "max_signed_deviation_t_ha": round(max(якщо), 6),
        "sum_over_field_seasons_t_ha": round(sum(якщо), 6),
        "sum_is_not_a_single_season_quantity": True,
    }
