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
from app.core.напрями import гроші as ГР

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
БЕЗ_РОЗПОДІЛУ = "STRICT_SHARE_DOES_NOT_RECONCILE_WITH_THE_LEDGER_TOTAL"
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


def _суворе(напрям, сезонні_гроші, ворота, атрибуція):
    """Сувора історична сума ЦЬОГО напряму · звірена з сумою сезону.

    РЕГРЕСІЯ. Тут бралась УСЯ сезонна `strict_attributed_value_uah_per_ha`
    на кожен напрям, у якого є бронь. Доки бронь була одна, це збігалось
    випадково; з двома бронями у двох напрямах ОБА заголовки показали б
    повну сезонну суму й кожен назвав би себе єдиним власником.

    Тепер сума залежить від того, скільки тонн заброньовано саме тут:

        бронь == сезонна сума тонн  →  беремо суму леджера ДОСЛІВНО
        бронь <  сезонна сума тонн  →  ЧАСТКА за тією самою ціною
        бронь >  сезонна сума тонн  →  числа немає, названо причину

    Сезонний підсумок не перераховується НІКОЛИ: частка розподіляється за
    тією самою ціною й тим самим округленням, і це оголошено в payload.
    """
    брони = [б for б in (напрям.get("strict_historical_attributions") or ())
             if (_число(б.get("booked_physical_loss_t_ha")) or 0) > 0]
    if not брони:
        return None
    тонни = round(sum(_число(б.get("booked_physical_loss_t_ha")) or 0
                      for б in брони), 9)
    сезонні_тонни = _число((атрибуція or {}).get("strict_attributed_t_ha"))
    сума_сезону = (сезонні_гроші or {}).get("strict_attributed_value_uah_per_ha")
    запис = {
        "money_type": ТИП_СУВОРИЙ,
        "meaning": СЕНС[ТИП_СУВОРИЙ],
        "physical_t_ha": тонни,
        "uah_per_ha": None,
        "state": НЕ_ПОРАХОВАНО,
        "is_strict_historical_money": True,
        "authority": ("Cause Attribution P2 + canonical money ledger via "
                      "the field-season historical_valuation"),
        "season_strict_total_t_ha": сезонні_тонни,
        "season_strict_total_uah_per_ha": _мінус(сума_сезону),
        "season_total_recomputed_here": False,
        "booked_claims": [б.get("effect_claim_id") for б in брони],
        "booked_causes": [б.get("cause_id") for б in брони],
    }
    if сезонні_тонни is None or сума_сезону is None:
        запис["why_not_calculated"] = БЕЗ_РОЗПОДІЛУ
        запис["why"] = ("the direction holds a strict physical booking, but "
                        "the field-season produced no strict money total to "
                        "allocate from: the physical booking is preserved")
        return запис
    # БІЛЬШЕ ЗА КОНВЕРТ — це не гроші, а розбіжність. Числа не показуємо.
    if тонни - сезонні_тонни > 1e-6:
        запис["why_not_calculated"] = БЕЗ_РОЗПОДІЛУ
        запис["why"] = ("this direction books more tonnes than the "
                        "field-season strict total: the allocation does not "
                        "reconcile, so no per-direction amount is shown")
        запис["physical_estimate_preserved"] = True
        return запис
    # ЄДИНИЙ ВЛАСНИК — сума леджера їде дослівно, без перерахунку.
    if abs(тонни - сезонні_тонни) <= 1e-6:
        запис.update({
            "uah_per_ha": _мінус(сума_сезону),
            "state": ОЦІНЕНО,
            "allocation": "SOLE_OWNER_EXACT_LEDGER_VALUE",
            "is_a_share_of_the_season_strict_total": False,
            "single_money_owner": True,
        })
        return запис
    # ЧАСТКА. Та сама ціна, те саме округлення, і це сказано прямо.
    оцінка = ГР.оцінити_фізичний_ефект(
        тонни, ворота or {}, ТИП_СУВОРИЙ, СЕНС[ТИП_СУВОРИЙ],
        межа_т_га=сезонні_тонни)
    якщо_є = оцінка.get("state") == ГР.ОЦІНЕНО
    запис.update({
        "uah_per_ha": _мінус(оцінка.get("gross_value_uah_per_ha")),
        "state": ОЦІНЕНО if якщо_є else НЕ_ПОРАХОВАНО,
        "allocation": "SHARE_VALUED_AT_THE_SAME_LEDGER_PRICE",
        "is_a_share_of_the_season_strict_total": True,
        "single_money_owner": False,
        "valuation": оцінка,
        "reconciliation": {
            "rule": ("the per-direction strict amounts allocate the "
                     "field-season strict total; they never each repeat it"),
            "direction_booked_t_ha": тонни,
            "season_strict_total_t_ha": сезонні_тонни,
            "direction_share_of_the_strict_tonnes": round(
                тонни / сезонні_тонни, 6) if сезонні_тонни else None,
        },
    })
    if not якщо_є:
        запис["why_not_calculated"] = оцінка.get("state")
        запис["why"] = оцінка.get("why")
    return запис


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
    # НЕ СУМА. Беремо один найбільший підтриманий сценарій як заголовок і
    # віддаємо решту списком: альтернативні сценарії одного напряму — це
    # варіанти вибору, а не доданки.
    оцінені.sort(key=lambda п: п[0], reverse=True)
    число, кращий = оцінені[0]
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
        "response_class": кращий.get("response_class"),
        "response_class_why": кращий.get("response_class_why"),
        "is_execution_ready": False,
        "is_an_approved_farm_optimum": False,
        "requires_owner_method_approval_before_execution": True,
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
    }


def _просторове(напрям):
    """Просторова економія ресурсу · лише для точного управління."""
    if напрям.get("direction_key") != "precision":
        return None
    return {
        "money_type": ТИП_ПРОСТОРОВИЙ,
        "meaning": СЕНС[ТИП_ПРОСТОРОВИЙ],
        "physical_t_ha": None,
        "uah_per_ha": None,
        "state": НЕ_ПОРАХОВАНО,
        "why_not_calculated": БЕЗ_ПЛОЩІ,
        "why": ("a cost-avoidance figure needs a verified eligible zone "
                "area, a supported uniform-versus-differentiated "
                "application rate and an input-cost authority: the number of "
                "measured zones alone does not establish any of the three"),
        "is_a_yield_effect": False,
        "double_counts_yield_upside": False,
        "requires": ["verified eligible zone area",
                     "uniform versus differentiated application rate",
                     "input cost authority for the product applied"],
    }


def заголовок(напрям, знак=None, сезонні_гроші=None, ворота=None,
              атрибуція=None):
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
    розклад = {}
    for запис in (_суворе(напрям, сезонні_гроші, ворота, атрибуція),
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
        "missing_headline_reasons": sorted({
            БЕЗ_ФІЗИКИ, БЕЗ_СЦЕНАРІЮ, БЕЗ_ПЛОЩІ, ПЛЮС_НЕ_ВТРАТА,
            БЕЗ_КОМПАРАТОРА, БЕЗ_РОЗПОДІЛУ}),
    }
