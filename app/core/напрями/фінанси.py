# -*- coding: utf-8 -*-
"""Грошовий заголовок напряму · ОДИН шов на девʼять напрямів.

ЩО ЦЕ ТАКЕ. Власник читає `+ / − грн/га` першим, а тонни — другим. Цей
модуль дає КОЖНОМУ з девʼяти напрямів один і той самий заголовок: сума,
її ТОЧНИЙ сенс, знак, база порівняння, провенанс і — коли суми немає —
названа причина.

ЦЕ ПРОЄКЦІЯ, А НЕ РУШІЙ. Тут не зʼявляється ні нової онтології причин, ні
другої формули еталона, ні другого грошового леджера. Усі числа приходять
із того, що вже пораховано: сувора атрибуція — з P2 і канонічного
леджера, діагностика — з ефектів напряму, проспектива — з умовних
сценаріїв, і вся арифметика гривні живе в `гроші.py`.

ЧОТИРИ РІЗНІ ГРОШІ. Вони НІКОЛИ не змішуються в одну суму:

    СУВОРА ІСТОРИЧНА АТРИБУЦІЯ   що справді сталося, один власник
    ІСТОРИЧНА ДІАГНОСТИКА        перенесена оцінка «схоже, це»
    ПРОСПЕКТИВНА ДІЯ             що МОЖЕ дати зміна управління
    ПРОСТОРОВА ЕКОНОМІЯ          ресурс, не врожай

ГОЛОВНЕ ПРАВИЛО ВИБОРУ. Проспективна можливість НІКОЛИ не стає доказом
історичного внеску. Якщо суворого числа немає, заголовок каже це прямо, а
не підставляє майбутню вигоду на його місце.
"""
import decimal

from app.core.напрями import гроші as ГР
from app.core.напрями import зони as ЗН

ВЕРСІЯ = "screen03-direction-money/1.0.0"

# ── ЧОТИРИ ГРОШОВІ СЕНСИ ─────────────────────────────────────────────────
ТИП_СУВОРИЙ = "STRICT_HISTORICAL_ATTRIBUTION"
ТИП_ДІАГНОСТИЧНИЙ = "HISTORICAL_DIAGNOSTIC_TRANSFERRED"
ТИП_ПРОСПЕКТИВНИЙ = "PROSPECTIVE_ACTION_GROSS"
ТИП_ПРОСТОРОВИЙ = "SPATIAL_COST_AVOIDANCE"
ТИПИ = (ТИП_СУВОРИЙ, ТИП_ДІАГНОСТИЧНИЙ, ТИП_ПРОСПЕКТИВНИЙ, ТИП_ПРОСТОРОВИЙ)

# Який сенс що означає — словами, які поїдуть на екран.
СЕНС = {
    ТИП_СУВОРИЙ: ("gross value of the physical shortfall this direction is "
                  "the single strict owner of"),
    ТИП_ДІАГНОСТИЧНИЙ: ("gross value of a transferred diagnostic estimate: "
                        "it explains the field, it is not a proven "
                        "historical booking"),
    ТИП_ПРОСПЕКТИВНИЙ: ("gross pre-planning value of a named management "
                        "change against a stated baseline"),
    ТИП_ПРОСТОРОВИЙ: ("resource cost avoided by differentiating instead of "
                      "treating the field uniformly; not extra yield"),
}
# Історичне чи майбутнє. Два різні питання, і екран їх не плутає.
ІСТОРИЧНІ = (ТИП_СУВОРИЙ, ТИП_ДІАГНОСТИЧНИЙ)

# ── СТАН ЗАГОЛОВКА ───────────────────────────────────────────────────────
ОЦІНЕНО = "VALUED"
НУЛЬ = "COMPUTED_ZERO"
НЕ_ПОРАХОВАНО = "NOT_CALCULATED"
НЕ_ЗАСТОСОВНО = "NOT_APPLICABLE"
СТАНИ = (ОЦІНЕНО, НУЛЬ, НЕ_ПОРАХОВАНО, НЕ_ЗАСТОСОВНО)

# Точні причини, чому заголовка немає.
БЕЗ_ФІЗИКИ = "NO_COMPUTED_PHYSICAL_EFFECT_IN_THIS_DIRECTION"
БЕЗ_СЦЕНАРІЮ = "NO_SUPPORTED_ACTION_RESPONSE_IN_THIS_DIRECTION"
БЕЗ_ПЛОЩІ = "SPATIAL_ELIGIBLE_AREA_AND_INPUT_COST_AUTHORITY_ABSENT"
БЕЗ_ЦІНИ_РЕСУРСУ = "MATERIAL_PRICE_OUT_OF_SCOPE_AT_THIS_STAGE"
БЕЗ_РОЗПОДІЛУ = "STRICT_SHARE_DOES_NOT_RECONCILE_WITH_THE_LEDGER_TOTAL"
ОКРУГЛЕННЯ_НЕ_СХОДИТЬСЯ = "STRICT_SHARE_ROUNDING_DOES_NOT_RECONCILE_EXACTLY"
ДУБЛЬ_CLAIM = "STRICT_CLAIM_ID_OWNED_BY_MORE_THAN_ONE_DIRECTION"
ПЛЮС_НЕ_ВТРАТА = "OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS"
БЕЗ_КОМПАРАТОРА = "POSITIVE_CONTRIBUTION_NEEDS_AN_EXPLICIT_COMPARATOR"

# Ключі, у яких напрям тримає фізичний діагностичний ефект.
ДІАГНОСТИЧНІ_КЛЮЧІ = ("diagnostic_contribution_to_yield_gap_t_ha",
                       "effect_t_ha")


def _число(x):
    try:
        if x is None or isinstance(x, bool):
            return None
        return float(x)
    except (TypeError, ValueError):
        return None


def _мінус(грн):
    """Історична сума читається як ВТРАТА: знак ставиться тут, один раз."""
    if грн is None:
        return None
    текст = str(грн)
    if текст.startswith("-") or текст in ("0.00", "0"):
        return текст
    return "-" + текст


def розподіл_суворих(напрями, сезонні_гроші=None, ворота=None,
                     атрибуція=None):
    """Розподіл суворих грошей сезону по напрямах · ЗВЕРЕНИЙ ГЛОБАЛЬНО.

    РЕГРЕСІЯ. Попередня редакція оцінювала частку КОЖНОГО напряму
    незалежно й округлювала кожну HALF_UP. Для двох бронь по
    0.1234567 т/га за 7500 грн/т кожна давала 925.93, сума 1851.86, а
    сезонний підсумок леджера для 0.2469134 т/га — 1851.85. Копійка
    розходження порушує тверду межу точного зведення, і локальна
    перевірка «не більше за конверт» її не бачила, бо кожна частка
    окремо в конверт влізала. Так само не бачила вона й того, що один
    canonical claim міг належати двом напрямам одночасно.

    ТОМУ РОЗПОДІЛ РАХУЄТЬСЯ ОДИН РАЗ НА СЕЗОН, а не в кожному напрямі:

        один власник усього підсумку  →  сума леджера ДОСЛІВНО
        кілька власників і Σ сходиться точно  →  частки
        Σ не сходиться до копійки  →  числа немає, причина названа
        той самий claim у двох напрямах  →  числа немає, причина названа

    Політика леджера не порушується: залишок округлення НЕ дописується
    жодній причині. Якщо точного розподілу немає, суворі гроші напряму
    блокуються — вони не вигадуються й не дублюються.
    """
    ворота = ворота or {}
    брони = []
    for напрям in (напрями or ()):
        ключ = напрям.get("direction_key")
        for б in (напрям.get("strict_historical_attributions") or ()):
            тонни = _число(б.get("booked_physical_loss_t_ha"))
            if (тонни or 0) <= 0:
                continue
            брони.append({
                "direction_key": ключ,
                "effect_claim_id": б.get("effect_claim_id"),
                "cause_id": б.get("cause_id"),
                "booked_physical_loss_t_ha": round(тонни, 9),
            })
    if not брони:
        return {}

    сезонні_тонни = _число((атрибуція or {}).get("strict_attributed_t_ha"))
    сума_сезону = (сезонні_гроші or {}).get(
        "strict_attributed_value_uah_per_ha")
    за_напрямом = {}
    for б in брони:
        за_напрямом.setdefault(б["direction_key"], []).append(б)
    спільне = {
        "rule": ("the per-direction strict amounts allocate the field-season "
                 "strict total; they never each repeat it, and a rounding "
                 "remainder is never written onto a cause"),
        "season_strict_total_t_ha": сезонні_тонни,
        "season_strict_total_uah_per_ha": _мінус(сума_сезону),
        "season_total_recomputed_here": False,
        "directions_with_a_booking": sorted(за_напрямом),
        "bookings": брони,
        "exact_reconciliation_required_uah": "0.00",
    }

    def заблокувати(причина, чому):
        return {к: {
            "money_type": ТИП_СУВОРИЙ,
            "meaning": СЕНС[ТИП_СУВОРИЙ],
            "physical_t_ha": round(sum(
                б["booked_physical_loss_t_ha"] for б in за_напрямом[к]), 9),
            "uah_per_ha": None,
            "state": НЕ_ПОРАХОВАНО,
            "is_strict_historical_money": True,
            "why_not_calculated": причина,
            "why": чому,
            "physical_estimate_preserved": True,
            "booked_claims": [б["effect_claim_id"] for б in за_напрямом[к]],
            "booked_causes": [б["cause_id"] for б in за_напрямом[к]],
            "reconciliation": dict(спільне),
        } for к in за_напрямом}

    # 1 · ОДИН CLAIM — ОДИН ВЛАСНИК. Той самий canonical claim у двох
    #     напрямах означає, що власність не встановлена.
    власники = {}
    for б in брони:
        if б["effect_claim_id"] is None:
            continue
        власники.setdefault(б["effect_claim_id"], set()).add(
            б["direction_key"])
    спірні = sorted(к for к, н in власники.items() if len(н) > 1)
    if спірні:
        return заблокувати(
            ДУБЛЬ_CLAIM,
            "the same canonical effect claim is booked by more than one "
            "direction (%s): strict ownership is not established, so no "
            "per-direction strict amount is shown" % ", ".join(спірні))

    if сезонні_тонни is None or сума_сезону is None:
        return заблокувати(
            БЕЗ_РОЗПОДІЛУ,
            "the field-season produced no strict money total to allocate "
            "from: the physical bookings are preserved")

    усього = round(sum(б["booked_physical_loss_t_ha"] for б in брони), 9)
    if усього - сезонні_тонни > 1e-6:
        return заблокувати(
            БЕЗ_РОЗПОДІЛУ,
            "the directions book more tonnes (%s) than the field-season "
            "strict total (%s): the allocation does not reconcile"
            % (усього, сезонні_тонни))

    def запис(ключ, сума, спосіб, частка):
        свої = за_напрямом[ключ]
        return {
            "money_type": ТИП_СУВОРИЙ,
            "meaning": СЕНС[ТИП_СУВОРИЙ],
            "physical_t_ha": round(sum(
                б["booked_physical_loss_t_ha"] for б in свої), 9),
            "uah_per_ha": _мінус(сума),
            "state": ОЦІНЕНО,
            "is_strict_historical_money": True,
            "authority": ("Cause Attribution P2 + canonical money ledger via "
                          "the field-season historical_valuation"),
            "allocation": спосіб,
            "is_a_share_of_the_season_strict_total": частка,
            "single_money_owner": not частка,
            "booked_claims": [б["effect_claim_id"] for б in свої],
            "booked_causes": [б["cause_id"] for б in свої],
            "reconciliation": dict(спільне),
        }

    # 2 · ЄДИНИЙ ВЛАСНИК УСЬОГО ПІДСУМКУ — сума леджера дослівно.
    if len(за_напрямом) == 1 and abs(усього - сезонні_тонни) <= 1e-6:
        ключ = next(iter(за_напрямом))
        return {ключ: запис(ключ, сума_сезону,
                            "SOLE_OWNER_EXACT_LEDGER_VALUE", False)}

    # 3 · КІЛЬКА ВЛАСНИКІВ — та сама ціна, і Σ мусить зійтись ДО КОПІЙКИ.
    if not ворота.get("eligible"):
        return заблокувати(ворота.get("state") or БЕЗ_РОЗПОДІЛУ,
                           ворота.get("why") or "the price gate is closed")
    ціна = decimal.Decimal(str(ворота["price_uah_t"]))
    копійка = decimal.Decimal("0.01")
    суми, разом = {}, decimal.Decimal("0.00")
    for ключ, свої in за_напрямом.items():
        тонни = decimal.Decimal(str(round(sum(
            б["booked_physical_loss_t_ha"] for б in свої), 9)))
        сума = (тонни * ціна).quantize(копійка,
                                       rounding=decimal.ROUND_HALF_UP)
        суми[ключ] = сума
        разом += сума
    підсумок = decimal.Decimal(str(сума_сезону))
    if разом != підсумок:
        return заблокувати(
            ОКРУГЛЕННЯ_НЕ_СХОДИТЬСЯ,
            "the per-direction amounts rounded to the cent sum to %s while "
            "the ledger total is %s: a rounding remainder must not be "
            "written onto a cause, so no per-direction strict amount is "
            "shown and the physical bookings are preserved"
            % (разом, підсумок))
    return {ключ: запис(ключ, str(сума),
                        "SHARE_VALUED_AT_THE_SAME_LEDGER_PRICE", True)
            for ключ, сума in суми.items()}



def _діагностичне(напрям, ворота, конверт):
    """Діагностична історична сума · перенесена оцінка з власною гривнею."""
    найбільший = None
    for ефект in (напрям.get("effect_estimates") or ()):
        for ключ in ДІАГНОСТИЧНІ_КЛЮЧІ:
            величина = _число(ефект.get(ключ))
            if величина is None:
                continue
            if найбільший is None or величина > найбільший[0]:
                найбільший = (величина, ключ, ефект)
    if найбільший is None:
        return None
    величина, ключ, ефект = найбільший
    оцінка = ГР.оцінити_фізичний_ефект(
        величина, ворота, ТИП_ДІАГНОСТИЧНИЙ, СЕНС[ТИП_ДІАГНОСТИЧНИЙ],
        межа_т_га=конверт)
    суворе = any((_число(б.get("booked_physical_loss_t_ha")) or 0) > 0
                 for б in (напрям.get("strict_historical_attributions") or ()))
    return {
        "money_type": ТИП_ДІАГНОСТИЧНИЙ,
        "meaning": СЕНС[ТИП_ДІАГНОСТИЧНИЙ],
        "physical_t_ha": round(величина, 6),
        "physical_key": ключ,
        "uah_per_ha": _мінус(оцінка.get("gross_value_uah_per_ha")),
        "state": ОЦІНЕНО if оцінка.get("state") == ГР.ОЦІНЕНО else (
            НУЛЬ if оцінка.get("state") == "COMPUTED_ZERO"
            else НЕ_ПОРАХОВАНО),
        "valuation": оцінка,
        "is_strict_historical_money": False,
        "becomes_a_strict_historical_booking": False,
        "why_not_strict": ("a transferred or diagnostic estimate explains the "
                           "field; only P2 may book a strict historical "
                           "loss, and this number does not enter it"),
        "bounded_by_the_physical_shortfall": конверт is not None,
        "includes_the_same_tonnes_as_the_strict_booking": суворе,
        "cause_id": ефект.get("cause_id"),
    }


# Порядок довіри до класу відгуку: сумісний із джерелом → перенос між
# регіонами → пошукова проба. Менше число — вище довіра.
_РАНГ_КЛАСУ = {"SOURCE_COMPATIBLE": 0, "CROSS_REGION_TRANSFER": 1,
               "CROSS_CROP_OR_POOLED_EXPLORATORY": 2}


def _ранг(клас):
    return _РАНГ_КЛАСУ.get(клас, 1)


def _проспективне(напрям):
    """Найкраще підтримана проспективна сума · сценарії НЕ складаються."""
    оцінені = []
    for сцен in (напрям.get("conditional_scenarios") or ()):
        грн = сцен.get("preplanning_gross_uah_per_ha")
        if грн is None:
            continue
        число = _число(грн)
        if число is None:
            continue
        оцінені.append((число, сцен))
    if not оцінені:
        return None
    # НЕ СУМА І НЕ «НАЙБІЛЬШЕ ЧИСЛО». Альтернативні сценарії одного
    # напряму — варіанти вибору, а не доданки; а пошукова проба не має
    # права витіснити сумісний із джерелом сценарій лише тому, що її
    # гривня більша. Тому спершу КЛАС, і лише потім величина.
    оцінені.sort(key=lambda п: (_ранг(п[1].get("response_class")), -п[0]))
    число, кращий = оцінені[0]
    клас = кращий.get("response_class")
    пошуковий = клас == "CROSS_CROP_OR_POOLED_EXPLORATORY"
    return {
        "money_type": ТИП_ПРОСПЕКТИВНИЙ,
        "meaning": СЕНС[ТИП_ПРОСПЕКТИВНИЙ],
        "physical_t_ha": кращий.get("conditional_delta_y"),
        "uah_per_ha": кращий.get("preplanning_gross_uah_per_ha"),
        "state": ОЦІНЕНО,
        "action_id": кращий.get("action_id"),
        "baseline": кращий.get("baseline"),
        "alternative": кращий.get("alternative"),
        "horizon": кращий.get("horizon"),
        "response_model": кращий.get("response_model"),
        "uncertainty": кращий.get("uncertainty"),
        "risk": кращий.get("risk"),
        # ── НАСКІЛЬКИ ДОСЛІД ПІДХОДИТЬ ЦЬОМУ ПОЛЮ ───────────────────────
        # Без цього екран не відрізнив би перенесену оцінку того самого
        # виду від пошукової проби з іншої культури.
        "response_class": клас,
        "response_class_why": кращий.get("response_class_why"),
        "is_execution_ready": False,
        "is_an_approved_farm_optimum": False,
        "requires_owner_method_approval_before_execution": True,
        # ── ПОШУКОВА ПРОБА НЕ ВИГЛЯДАЄ ПІДТВЕРДЖЕНОЮ ────────────────────
        # Owner дозволив умовні орієнтири в грн/га. Умова — щоб їх не
        # можна було прочитати як рівні сумісному з джерелом результату.
        "headline_is_exploratory_only": пошуковий,
        "is_equivalent_to_a_source_compatible_estimate": not пошуковий,
        "headline_selected_by": ("response class first, amount second: a "
                                 "larger exploratory amount never displaces "
                                 "a source-compatible scenario"),
        "uncertainty_is_high": пошуковий,
        # Діапазон поруч із числом: центр без діапазону читається як точність.
        "sensitivity_range_t_ha": (кращий.get("uncertainty") or {}).get(
            "interval_t_ha"),
        # ── G1 · ТОЙ САМИЙ ДІАПАЗОН У ГРИВНІ ────────────────────────────
        # Гривня перша, тонни другі — отже й невизначеність мусить бути
        # читабельна в гривні. Числа тут НЕ рахуються: вони приходять
        # готовими від єдиного цінового авторитету, бо інакше зʼявився б
        # другий калькулятор грошей (у фінансах або, ще гірше, в UI).
        "sensitivity_range_uah_per_ha": кращий.get(
            "preplanning_gross_range_uah_per_ha"),
        "sensitivity_range_uah_state": кращий.get(
            "preplanning_gross_range_state"),
        "sensitivity_range_uah_why": кращий.get(
            "preplanning_gross_range_why"),
        "sensitivity_range_uah_blocked_bounds": кращий.get(
            "preplanning_gross_range_blocked_bounds"),
        "sensitivity_range_uah_computed_by": кращий.get(
            "preplanning_gross_range_computed_by"),
        "sensitivity_range_uah_central_matches_headline": кращий.get(
            "preplanning_gross_range_central_matches_headline"),
        "sensitivity_range_price_uah_t": кращий.get(
            "preplanning_price_uah_t"),
        "sensitivity_range_is_a_probability": False,
        "sensitivity_range_is_a_guaranteed_minimum": False,
        "ui_must_not_multiply_bounds_by_price": True,
        "sensitivity_basis": (кращий.get("uncertainty") or {}).get(
            "sensitivity_basis"),
        "sensitivity_is_a_statistical_prediction_interval": False,
        # ── БАЗА · зворотна проєкція, не прогноз ────────────────────────
        "baseline_yield_t_ha": кращий.get("baseline_yield_t_ha"),
        "baseline_basis": кращий.get("baseline_basis"),
        "baseline_provenance": кращий.get("baseline_provenance"),
        "baseline_is_an_expected_yield_forecast": False,
        "is_strict_historical_money": False,
        "is_a_recovered_historical_loss": False,
        "why_not_historical": ("this is the value of a change that has not "
                               "happened: it is not evidence of what the "
                               "direction did to the past season"),
        "valued_scenarios": len(оцінені),
        "scenarios_are_not_additive": True,
        "headline_is_the_single_best_supported_scenario": True,
        "includes_input_cost": False,
        "is_a_net_budget": False,
        # ── P0-C · ЗА ЯКИЙ ГЕКТАР ЦЕЙ ЗАГОЛОВОК ────────────────────────
        #
        # ДЕФЕКТ, ЯКИЙ ТУТ ЗАКРИТО. Сценарій точного управління рахується
        # на ПОКРИТИХ зонами гектарах. Коли зони не вкривають заявлену
        # площу поля, це «+N грн на покритий гектар», а не «+N грн/га
        # поля» — і помножити це на площу поля НЕ можна. Заголовок
        # віддавав число без знаменника, тому екран не міг цього знати.
        **_обсяг(кращий)
    }


# Обсяг заголовка · знаменник їде РАЗОМ із числом, не поруч із ним.
ОБСЯГ_ПОЛЕ = "FULL_FIELD"
ОБСЯГ_ПОКРИТЕ = "COVERED_AREA_ONLY"
ОБСЯГ_НЕ_ОГОЛОШЕНО = "SCOPE_NOT_DECLARED_BY_THE_SCENARIO"


def _обсяг(сцен):
    """Чи це «на гектар поля», чи «на покритий гектар» — і чи це оголошено."""
    основа = сцен.get("per_hectare_basis")
    ціле = сцен.get("represents_the_whole_field")
    if основа is None and ціле is None:
        # Напрям не оголосив обсягу. Це НЕ означає «усе поле»: це
        # означає, що питання не поставлене, і множити число на площу
        # поля на цій підставі не можна.
        return {
            "headline_scope": ОБСЯГ_НЕ_ОГОЛОШЕНО,
            "per_hectare_basis": None,
            "per_hectare_denominator_ha": None,
            "represents_the_whole_field": None,
            "may_be_multiplied_by_the_declared_field_area": False,
            "scope_why": ("this direction does not declare the area its "
                          "per-hectare figure stands on, so a field total "
                          "is not derivable from it"),
        }
    повне = bool(ціле)
    return {
        "headline_scope": ОБСЯГ_ПОЛЕ if повне else ОБСЯГ_ПОКРИТЕ,
        "per_hectare_basis": основа,
        "per_hectare_denominator_ha": сцен.get("per_hectare_denominator_ha"),
        "declared_field_area_ha": сцен.get("declared_field_area_ha"),
        "coverage_fraction_of_declared_area": сцен.get(
            "coverage_fraction_of_declared_area"),
        "represents_the_whole_field": повне,
        "may_be_multiplied_by_the_declared_field_area": bool(
            сцен.get("may_be_multiplied_by_the_declared_field_area")),
        "uah_per_ha_is_per_covered_hectare": not повне,
        "scope_why": сцен.get("per_hectare_basis_why"),
        "delta_y_coverage": сцен.get("delta_y_coverage"),
        "spatial_support": сцен.get("spatial_support"),
        # ── P1-2 · ЧИЙ ЦЕ СТАН ҐРУНТУ ──────────────────────────────────
        "soil_state_is_modelled_for_this_season": сцен.get(
            "soil_state_is_modelled_for_this_season"),
        "soil_state_temporal_state": сцен.get("soil_state_temporal_state"),
        "assumed_persistence_scenario": сцен.get(
            "assumed_persistence_scenario"),
        # Повні блоки живуть у `quantities.zonal_agronomy`; у заголовку —
        # рівно той мінімум, без якого екран зробив би неправильний
        # висновок. Дублювати сюди всю область параметрів методу означало
        # б носити її в кожному payload дев'яти напрямів без потреби.
        "single_current_application_event": сцен.get(
            "single_current_application_event"),
        "method_parameters_calibrated_on_this_farm": сцен.get(
            "method_parameters_calibrated_on_this_farm"),
        "method_parameter_scope_is_in_quantities": сцен.get(
            "method_parameter_scope_is_in_quantities"),
        "delta_y_baseline_is_the_y4_reference": сцен.get(
            "delta_y_baseline_is_the_y4_reference"),
    }


def _просторове(напрям):
    """Просторова економія РЕСУРСУ · фізичний обсяг, без гривень.

    РЕГРЕСІЯ, ЯКУ ТУТ ВИПРАВЛЕНО. Попередня редакція множила різницю
    норм на ціну меліоранта з бюджетного довідника й віддавала це як
    `uah_per_ha`. За DEC-038 вартості матеріалу, внесення, техніки й карт
    на цьому етапі НЕ рахуються, і їхня відсутність не є блокером. Тому
    тут лишається САМЕ ТЕ, що є фізикою: різниця кількості меліоранта в
    кілограмах. Гривня — `null` до майбутнього бюджету.

    ЩО ТУТ НЕ ЖИВЕ. Врожайна виручка. Вона належить тій самій
    `effect.acidity_correction` і їде проспективним сценарієм напряму;
    точне управління її вдруге не нараховує.
    """
    if напрям.get("direction_key") != "precision":
        return None
    зв = ((напрям.get("quantities") or {}).get("zonal_agronomy")) or {}
    основа = {
        "money_type": ТИП_ПРОСТОРОВИЙ,
        "meaning": СЕНС[ТИП_ПРОСТОРОВИЙ],
        "physical_t_ha": None,
        "is_a_yield_effect": False,
        "double_counts_yield_upside": False,
        "effect_identity": зв.get("effect_identity"),
        "overlap": зв.get("overlap"),
        "crop_response_belongs_to_the_liming_effect_identity": True,
        # ── МЕЖА ЕТАПУ ──────────────────────────────────────────────────
        "uah_per_ha": None,
        "state": НЕ_ПОРАХОВАНО,
        "why_not_calculated": БЕЗ_ЦІНИ_РЕСУРСУ,
        "why": ("material quantity is real and shown in kilograms, but the "
                "amendment price, the application cost and any "
                "variable-rate surcharge are out of scope at this stage and "
                "are NOT inferred: the money stays null until budgeting"),
        "net_profitability": "NOT_ASSESSED",
        "includes_input_cost": False,
        "is_a_saving_in_money": False,
    }
    if зв.get("state") != "EVALUATED":
        return dict(
            основа,
            why_not_calculated=зв.get("blocked_reason") or БЕЗ_ПЛОЩІ,
            why=(зв.get("why")
                 or "no zonal agronomy is available for this field"),
            requires=["two or more measured soil zones",
                      "a positive finite measured area for every zone"])
    контраст = (зв.get("contrasts") or {}).get("Z-U1") or {}
    матеріал = контраст.get("material_difference") or {}
    покриття = ((зв.get("scenarios") or {}).get(ЗН.Z) or {}).get(
        "delta_y_coverage") or {}
    return dict(
        основа,
        # ФІЗИКА: скільки МЕНШЕ матеріалу потребує зональна норма проти
        # рівномірного кандидата. Відʼємна різниця = економія.
        material_difference_caco3_kg_field=матеріал.get("caco3_kg_field"),
        material_difference_caco3_kg_ha=матеріал.get("caco3_kg_ha"),
        material_difference_product_kg_field=матеріал.get(
            "product_kg_field"),
        material_saving=(None if матеріал.get("caco3_kg_field") is None
                         else матеріал["caco3_kg_field"] < 0),
        resource_quantity_rule="sum(zone_area_ha * practical rate)",
        zone_area_coverage=зв.get("area_coverage"),
        zone_area_source=зв.get("zone_area_source"),
        area_is_complete_and_reconciled=зв.get(
            "area_is_complete_and_reconciled"),
        measured_zones=зв.get("measured_zones"),
        all_zones_quantified=зв.get("all_zones_quantified"),
        delta_y_coverage=покриття,
        equal_area_split_used=False,
        temporal_validity=зв.get("temporal_validity"),
        canonical_action=зв.get("canonical_action"),
        execution_mode_compared=контраст.get("execution_mode_compared"),
        case_grain=зв.get("case_grain"),
        is_execution_ready=False)
def заголовок(напрям, знак=None, сезонні_гроші=None, ворота=None,
              атрибуція=None, розподіл=None):
    """Один грошовий заголовок напряму · чотири сенси, один вибір.

    Повертає і РОЗКЛАД за сенсами, і один `primary` для екрана. Якщо
    підтриманої суми немає, `primary` каже `NOT_CALCULATED` і несе точну
    причину — замість того, щоб показати майбутню вигоду як історію.
    """
    ворота = ворота or {}
    конверт = None
    for джерело in (атрибуція or {}), (знак or {}):
        if конверт is None:
            конверт = _число(джерело.get("physical_shortfall_t_ha"))
    # СУВОРІ ГРОШІ ПРИХОДЯТЬ ІЗ СЕЗОННОГО РОЗПОДІЛУ, а не рахуються тут:
    # звести їх можна лише разом, усі напрями одночасно.
    розклад = {}
    for запис in ((розподіл or {}).get(напрям.get("direction_key")),
                  _діагностичне(напрям, ворота, конверт),
                  _проспективне(напрям),
                  _просторове(напрям)):
        if запис is not None:
            розклад[запис["money_type"]] = запис

    # ПОРЯДОК ВИБОРУ. Суворе → діагностичне → проспективне → просторове.
    # Проспективне ніколи не підміняє історичного: воно стає заголовком
    # лише тоді, коли історичного числа НЕ існує, і тоді його тип це
    # прямо каже.
    первинний = None
    for тип in ТИПИ:
        запис = розклад.get(тип)
        if запис and запис.get("state") in (ОЦІНЕНО, НУЛЬ):
            первинний = dict(запис)
            break

    # Підтвердженої суми немає. Якщо історичний запис САМ назвав, чому
    # його не можна показати, він і стає заголовком: він несе фізику,
    # зведення й точну причину, і підміняти це коротким «не пораховано»
    # означало б загубити розбір.
    if первинний is None:
        for тип in ІСТОРИЧНІ:
            запис = розклад.get(тип)
            if запис and запис.get("why_not_calculated"):
                первинний = dict(запис)
                break

    if первинний is None:
        причина, чому = _чому_немає(напрям, знак, сезонні_гроші, розклад)
        первинний = {
            "money_type": None,
            "state": НЕ_ПОРАХОВАНО,
            "uah_per_ha": None,
            "physical_t_ha": None,
            "why_not_calculated": причина,
            "why": чому,
            "is_strict_historical_money": False,
        }

    сума = первинний.get("uah_per_ha")
    число = _число(сума)
    первинний["sign"] = ("0" if число in (0.0,) else
                         "-" if (число or 0) < 0 else
                         "+" if число else None)
    первинний["currency"] = ГР.ВАЛЮТА
    первинний["is_historical"] = первинний.get("money_type") in ІСТОРИЧНІ
    первинний["is_prospective"] = (
        первинний.get("money_type") == ТИП_ПРОСПЕКТИВНИЙ)

    return {
        "schema": "fieldfactor.screen03-direction-money/v1.0",
        "version": ВЕРСІЯ,
        "direction_key": напрям.get("direction_key"),
        "crop": напрям.get("crop"),
        "season": напрям.get("season"),
        "primary_unit": "UAH/ha",
        "secondary_unit": "t/ha",
        "primary": первинний,
        "by_money_type": розклад,
        "money_types_present": sorted(розклад),
        # ── P0-C · ОБСЯГ ЗАГОЛОВКА НА ВЕРХНЬОМУ РІВНІ ───────────────────
        # Екран читає `primary.uah_per_ha`. Щоб він не міг помножити
        # «на покритий гектар» на площу поля, обсяг оголошений тут же,
        # поруч із числом, а не лише в глибині запису.
        "primary_scope": первинний.get("headline_scope"),
        "primary_per_hectare_denominator_ha": первинний.get(
            "per_hectare_denominator_ha"),
        "primary_represents_the_whole_field": первинний.get(
            "represents_the_whole_field"),
        "primary_may_be_multiplied_by_the_declared_field_area": bool(
            первинний.get("may_be_multiplied_by_the_declared_field_area")),
        "a_per_covered_hectare_amount_is_not_a_field_amount": True,
        # ── межі, які екран не має права забути ──────────────────────────
        "money_types_are_separate_meanings": True,
        "money_types_must_not_be_summed": True,
        "directions_must_not_be_summed": True,
        "prospective_is_not_evidence_of_a_historical_contribution": True,
        "nine_headlines_sum_to_the_physical_shortfall": False,
        "includes_input_cost": False,
        "is_a_net_budget": False,
        "price_gate": ворота,
        "comparison_basis": _база_порівняння(напрям, знак),
        "evidence_origin": напрям.get("evidence_origin"),
        "evidence_strength": напрям.get("evidence_strength"),
        "transferability": напрям.get("transferability"),
        "temporal_validity": напрям.get("temporal_validity"),
        "method_version": напрям.get("method_version"),
    }


def _база_порівняння(напрям, знак):
    """Проти ЧОГО міряно. Сума без бази порівняння сенсу не має."""
    з = знак or {}
    return {
        "historical_reference_t_ha": з.get("reference_t_ha"),
        "historical_reference_basis": з.get("reference_basis"),
        "historical_reference_status": з.get("reference_status"),
        "actual_yield_t_ha": з.get("actual_yield_t_ha"),
        "signed_deviation_t_ha": з.get("signed_deviation_t_ha"),
        "prospective_baselines": [
            с.get("baseline") for с in
            (напрям.get("conditional_scenarios") or ())
            if с.get("baseline")],
    }


def _чому_немає(напрям, знак, сезонні_гроші, розклад=None):
    """Точна причина відсутньої суми — ПРО ЦЕЙ напрям, не про сезон.

    ПОРЯДОК ВАЖЛИВИЙ. Історичний стан сезону («еталон не придатний до
    грошей») є причиною лише для напряму, що МАВ фізичний ефект і не зміг
    його оцінити. Для напряму, у якого ефекту немає взагалі, та сама
    фраза була б підміною: вона говорить про історичні гроші там, де
    бракує моделі відгуку на дію.
    """
    з = знак or {}
    г = сезонні_гроші or {}
    розклад = розклад or {}
    # Перевищення еталона: плюс лишається фактом, а не відʼємними грошима.
    if (_число(з.get("outperformance_t_ha")) or 0) > 0 and not (
            _число(з.get("shortfall_t_ha")) or 0) > 0:
        return ПЛЮС_НЕ_ВТРАТА, (
            "the field performed above its reference: there is no shortfall "
            "for this direction to carry, and outperformance is not a "
            "negative loss")
    if напрям.get("assessment_direction") == "FAVORABLE":
        return БЕЗ_КОМПАРАТОРА, (
            "the direction is favorable, but a positive monetary "
            "contribution needs an explicit counterfactual comparator: "
            "without one the benefit cannot be sized, and it is not invented")
    # 1 · Фізичний ефект БУВ, але оцінити його не вдалося — тоді причина
    #     справді лежить у воротах історичних грошей.
    for тип in ІСТОРИЧНІ:
        запис = розклад.get(тип)
        if not запис:
            continue
        оцінка = запис.get("valuation") or {}
        if оцінка.get("state") and оцінка["state"] != ГР.ОЦІНЕНО:
            return оцінка["state"], оцінка.get("why")
        if запис.get("why"):
            # Своя названа причина старша за загальний стан: інакше
            # «не пораховано» підмінило б «частка не сходиться з леджером».
            return (запис.get("why_not_calculated") or запис.get("state")
                    or БЕЗ_ФІЗИКИ), запис["why"]
    # 2 · Ефекту не було — причина в тому, чого бракує САМОМУ напряму.
    причини = [п.get("reason") if isinstance(п, dict) else п
               for п in (напрям.get("missing_model_reasons") or ())]
    причини = [п for п in причини if п]
    if причини:
        return причини[0], (
            "the direction reports no monetisable quantity; its own named "
            "obstructions are: %s" % ", ".join(sorted(set(причини))))
    if not (напрям.get("conditional_scenarios") or ()):
        return БЕЗ_СЦЕНАРІЮ, (
            "no supported action response exists for this direction on this "
            "field-season")
    # 3 · Сценарій є, але без гривні — тоді вже чинний стан сезону.
    if г.get("state") and г["state"] != ГР.ОЦІНЕНО:
        return г["state"], г.get("why")
    return БЕЗ_ФІЗИКИ, (
        "the direction computed no physical effect that may be valued")


def специфікація():
    """Машиночитний контракт грошового шва напрямів."""
    return {
        "schema": "fieldfactor.screen03-direction-money/v1.0",
        "version": ВЕРСІЯ,
        "money_types": list(ТИПИ),
        "money_type_meanings": dict(СЕНС),
        "historical_money_types": list(ІСТОРИЧНІ),
        "headline_states": list(СТАНИ),
        "primary_unit": "UAH/ha",
        "secondary_unit": "t/ha",
        "selection_order": list(ТИПИ),
        "prospective_may_substitute_for_a_historical_headline": False,
        "money_types_must_not_be_summed": True,
        "directions_must_not_be_summed": True,
        "nine_headlines_sum_to_the_physical_shortfall": False,
        "strict_money_recomputed_outside_the_ledger": False,
        "diagnostic_money_becomes_a_strict_booking": False,
        "diagnostic_money_is_bounded_by_the_physical_shortfall": True,
        "outperformance_valued_as_negative_loss": False,
        "favorable_direction_invents_a_positive_amount": False,
        "second_money_ledger_created": False,
        "second_cause_ontology_created": False,
        # ── СУВОРІ ГРОШІ · ВЛАСНІСТЬ І РОЗПОДІЛ ─────────────────────────
        "strict_season_total_recomputed_outside_the_ledger": False,
        "strict_share_allocated_at_the_ledger_price": True,
        "two_directions_may_each_show_the_full_season_strict_total": False,
        "strict_allocation_modes": ["SOLE_OWNER_EXACT_LEDGER_VALUE",
                                    "SHARE_VALUED_AT_THE_SAME_LEDGER_PRICE"],
        "strict_breakdown_reconciles_exactly_or_is_blocked": True,
        "strict_exact_reconciliation_tolerance_uah": "0.00",
        "rounding_remainder_written_onto_a_cause": False,
        "one_canonical_claim_may_have_two_direction_owners": False,
        "strict_allocation_is_computed_per_season_not_per_direction": True,
        # ── ОБСЯГ ЗАГОЛОВКА · ЗНАМЕННИК ЇДЕ З ЧИСЛОМ ────────────────────
        "headline_scopes": [ОБСЯГ_ПОЛЕ, ОБСЯГ_ПОКРИТЕ, ОБСЯГ_НЕ_ОГОЛОШЕНО],
        "headline_declares_its_per_hectare_denominator": True,
        "undeclared_scope_is_read_as_the_whole_field": False,
        "a_per_covered_hectare_amount_is_not_a_field_amount": True,
        "partial_coverage_may_be_multiplied_by_the_field_area": False,
        "missing_headline_reasons": sorted({
            БЕЗ_ФІЗИКИ, БЕЗ_СЦЕНАРІЮ, БЕЗ_ПЛОЩІ, ПЛЮС_НЕ_ВТРАТА,
            БЕЗ_КОМПАРАТОРА, БЕЗ_РОЗПОДІЛУ}),
    }
