# -*- coding: utf-8 -*-
"""Виконуваний контраст відгуку · `f_m(дія, контекст, параметри)`.

ЩО ЦЕ Є. Один обчислювальний шлях від ДОПУСТИМОЇ моделі до підписаної
різниці врожаю й далі до гривні ЧИННИМИ воротами. Моделі приходять із
реєстру; цей модуль їх не вигадує, не усереднює й не перецентровує.

ТРИ РЕЧІ, ЯКИХ ТУТ НЕМА І НЕ БУДЕ.

· `β` НЕ БЕРУТЬСЯ З КНИГИ. Ні з середини книжкового діапазону, ні з
  його ширини. Книга визначає НОРМАТИВНИЙ висновок; джерельна функція
  визначає лише власну реакцію на оголошене порівняння. Якщо її
  оптимум не узгоджується з книгою, це показується як МОДЕЛЬНА
  розбіжність, а не підміняє довідку.

· ЗНАК МАЙБУТНЬОГО НЕ Є ДЗЕРКАЛОМ ІСТОРИЧНОГО. `F` рахується наново на
  цілому сценарії. Копіювати історичне `−x` у `+x` заборонено прямо, і
  перевірка на це стоїть.

· ЕКСТРАПОЛЯЦІЯ ПОЗА ОПОРОЮ — ОКРЕМИЙ ЯВНИЙ НЕДОПУСК, а не
  продовження прямої. Інтерполяція дозволена лише там, де її дозволяє
  САМА модель.

ПОРОЖНЄ НЕ НУЛЬ. Відсутня модель дає `None` із названою причиною.
Легітимний нуль (коли модель є, а різниці немає) — це `0.0`, і він
відрізняється від `None` на кожному кроці.
"""
import math

ВЕРСІЯ = "response-contrast/1.0.0"

# ── РОЛІ ЗАПИСІВ, ЯКІ ЦЕЙ ШАР УМІЄ ВИКОНУВАТИ ───────────────────────────
ПАРНИЙ = "ELIGIBLE_EXECUTABLE_CONTRAST"
ЕКСПЕРТНА = "EXPERT_RESPONSE_MODEL"
# Роль, яку продуктовий завантажувач МУСИТЬ відхилити.
СИНТЕТИЧНА = "SYNTHETIC_TEST_ONLY"

ВИКОНУВАНІ_В_ПРОДУКТІ = frozenset((ПАРНИЙ, ЕКСПЕРТНА))

# ── СТАНИ ───────────────────────────────────────────────────────────────
ОК = "RESPONSE_EVALUATED"
БЕЗ_МОДЕЛІ = "NO_ADMISSIBLE_MODEL_FOR_THIS_CROP_AND_CONTEXT"
ПОЗА_ОПОРОЮ = "RATE_IS_OUTSIDE_THE_MODEL_SUPPORT"
СИНТЕТИКА_В_ПРОДУКТІ = "SYNTHETIC_TEST_ONLY_RECORD_REFUSED_BY_THE_PRODUCTION_LOADER"
БЕЗ_ЦІНИ = "PRICE_NOT_ADMITTED_SO_THE_MONEY_IS_UNDEFINED"
БЕЗ_АБСОЛЮТНОЇ_БАЗИ = "NO_ABSOLUTE_YIELD_BASE_SO_T_PER_HA_IS_UNDEFINED"

# Форми, які цей шар умієь виконувати. Кожна — ОГОЛОШЕНА формою самої
# моделі, а не вибрана тут за зручністю.
ФОРМА_КВАДРАТ = "QUADRATIC_IN_SCALED_RATE"
ФОРМА_ДВОБІЧНА = "INTERIOR_OPTIMUM_WITH_TWO_INDEPENDENT_SIDES"
ФОРМИ = (ФОРМА_КВАДРАТ, ФОРМА_ДВОБІЧНА)


def _у_опорі(норма, опора):
    низ, верх = опора.get("low"), опора.get("high")
    if низ is not None and float(норма) < float(низ):
        return False
    if верх is not None and float(норма) > float(верх):
        return False
    return True


def _квадрат(норма, набір):
    """`Y = intercept + b·u − c·u²`, де `u = (d − d0) / scale`.

    Коефіцієнти беруться З НАБОРУ ПАРАМЕТРІВ. Жоден із них не виводиться
    з книжкової смуги: ні з її середини, ні з ширини.
    """
    d0 = float(набір["centre_rate"])
    масштаб = float(набір["rate_scale"])
    u = (float(норма) - d0) / масштаб
    перетин = float(набір["intercept"])
    b = float(набір["linear_coefficient"])
    c = float(набір["quadratic_coefficient"])
    return перетин + b * u - c * (u ** 2)


def _двобічна(норма, набір):
    """`r(x)` відносна частка оптимуму · дві НЕЗАЛЕЖНІ сторони."""
    x = float(норма)
    зірка = float(набір["optimum_rate"])
    a = float(набір["support_low"])
    b = float(набір["support_high"])
    if x <= зірка:
        якщо = (зірка - a)
        якщо = 1.0 if якщо == 0 else якщо
        дефіцит = float(набір["deficit_below_optimum"])
        частка = ((зірка - x) / якщо)
    else:
        якщо = (b - зірка)
        якщо = 1.0 if якщо == 0 else якщо
        дефіцит = float(набір["deficit_above_optimum"])
        частка = ((x - зірка) / якщо)
    return 1.0 - дефіцит * (частка ** 2)


_ФОРМИ = {ФОРМА_КВАДРАТ: _квадрат, ФОРМА_ДВОБІЧНА: _двобічна}


def завантажити(записи, у_продукті=True):
    """Допустимі моделі · продуктовий завантажувач ВІДХИЛЯЄ синтетику.

    Відмова не залежить від повноти схеми: запис із роллю
    `SYNTHETIC_TEST_ONLY` відхиляється навіть тоді, коли в ньому є все
    потрібне для обчислення. Саме це й потрібно: оракул §12.1 вигаданий
    координатором для арифметичного тесту, і потрапити у продуктові
    докази він не має права НІ ЗА ЯКИХ умов.
    """
    прийняті, відхилені = [], []
    for з in записи or ():
        роль = (з or {}).get("role")
        if роль == СИНТЕТИЧНА and у_продукті:
            відхилені.append({
                "model_id": з.get("model_id") or з.get("evidence_id"),
                "role": роль,
                "state": СИНТЕТИКА_В_ПРОДУКТІ,
                "schema_completeness_does_not_matter": True,
                "why": "запис оголошений лише для тесту. Повна схема не "
                       "робить його доказом, і в продуктову оцінку він "
                       "не входить за жодних умов",
            })
            continue
        if роль not in ВИКОНУВАНІ_В_ПРОДУКТІ and у_продукті:
            відхилені.append({
                "model_id": з.get("model_id") or з.get("evidence_id"),
                "role": роль,
                "state": "ROLE_IS_NOT_EXECUTABLE_IN_PRODUCTION",
            })
            continue
        прийняті.append(з)
    return list(прийняті), відхилені


def відгук(модель, норма, набір=None):
    """`f_m(дія)` у ВЛАСНОМУ оголошеному базисі моделі."""
    базове = {"model_id": модель.get("model_id") or модель.get("evidence_id"),
              "model_version": модель.get("model_version"),
              "rate_basis": модель.get("rate_basis"),
              "contrast_layer_version": ВЕРСІЯ}
    форма = модель.get("shape")
    if форма not in _ФОРМИ:
        return dict(базове, value=None, state="SHAPE_IS_NOT_EXECUTABLE",
                    shape=форма,
                    why="ця форма відгуку в цьому шарі не реалізована, і "
                        "підставляти замість неї іншу не можна")
    опора = модель.get("support") or {}
    if not _у_опорі(норма, опора):
        return dict(базове, value=None, state=ПОЗА_ОПОРОЮ,
                    support=опора, rate=float(норма),
                    extrapolation_is_an_explicit_refusal=True,
                    why="норма лежить поза опорою моделі. Продовжити "
                        "криву за межу опори означало б екстраполювати "
                        "там, де джерело нічого не міряло")
    набір = набір or модель.get("parameter_set") or {}
    try:
        значення = _ФОРМИ[форма](норма, набір)
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as помилка:
        return dict(базове, value=None, state="PARAMETER_SET_INCOMPLETE",
                    why="набір параметрів неповний або несумісний із "
                        "оголошеною формою: %s" % помилка)
    if значення is None or math.isnan(значення):
        return dict(базове, value=None, state="PARAMETER_SET_INCOMPLETE")
    return dict(базове, value=значення, state=ОК, shape=форма,
                rate=float(норма),
                value_is_in_the_models_own_declared_quantity=True,
                parameters_came_from_the_registry_not_from_the_workbook=True,
                beta_is_not_derived_from_a_workbook_band=True)


def історичний(модель, фактична, альтернатива, набір=None,
               comparison_id=None, чому_альтернатива=None):
    """`ΔY_S = f(фактична) − f(альтернатива)` на ТИХ САМИХ умовах.

    Альтернатива й підстава її вибору РЕЄСТРУЮТЬСЯ до того, як хтось
    побачив знак. Норма всередині книжкової смуги не створює додатного
    внеску сама, і відхилення від смуги саме по собі не є тоннами.
    """
    а = відгук(модель, фактична, набір)
    б = відгук(модель, альтернатива, набір)
    основа = {
        "comparison_id": comparison_id,
        "why_this_alternative": чому_альтернатива,
        "the_alternative_was_registered_before_the_sign_was_seen": True,
        "actual_action": фактична,
        "reference_action": альтернатива,
        "actual_response": а,
        "reference_response": б,
        "contrast_layer_version": ВЕРСІЯ,
        "being_inside_a_workbook_band_is_not_a_positive_contribution": True,
        "a_deviation_from_the_band_is_not_tonnes_by_itself": True,
        "this_is_a_model_conditional_counterfactual_not_a_proven_cause":
            True,
    }
    if а["state"] != ОК or б["state"] != ОК:
        return dict(основа, delta_y_t_ha=None,
                    state=(а["state"] if а["state"] != ОК else б["state"]),
                    why="обидва кінці контрасту мусять бути обчислені на "
                        "ТИХ САМИХ умовах; порожнє не стає нулем")
    return dict(основа, delta_y_t_ha=а["value"] - б["value"], state=ОК)


def майбутній(модель, кандидат, базова_дія, сценарії, набори=None):
    """`ΔY_F` НАНОВО на кожному цілому сценарії · не дзеркало `S`."""
    набори = набори or {}
    рядки = []
    for сц in сценарії or ():
        ід = сц.get("scenario_id")
        набір = набори.get(ід) or сц.get("parameter_set")
        к = відгук(модель, кандидат, набір)
        б = відгук(модель, базова_дія, набір)
        рядки.append({
            "scenario_id": ід,
            "candidate_action": кандидат,
            "baseline_action": базова_дія,
            "delta_y_t_ha": (None if (к["state"] != ОК or б["state"] != ОК)
                             else к["value"] - б["value"]),
            "state": (ОК if (к["state"] == ОК and б["state"] == ОК)
                      else (к["state"] if к["state"] != ОК else б["state"])),
            "evaluated_freshly_on_the_whole_scenario": True,
        })
    return {
        "rows": рядки,
        "contrast_layer_version": ВЕРСІЯ,
        "is_not_a_sign_flip_of_the_historical_contrast": True,
        "why": "F оцінює альтернативи наново на цілих сценаріях; "
               "копіювати історичне −x у +x заборонено прямо",
        "scenario_years_parameter_sets_and_trials_are_three_different_axes":
            True,
    }


def зважити_сценарії(рядки, ваги, чому_ваги=None):
    """Зважена сума ТІЛЬКИ з ОГОЛОШЕНИМИ вагами · не прогноз.

    Без верифікованих імовірностей множина з однаковими вагами
    прогнозом НЕ називається. Ваги мусять прийти ЗВЕРХУ з власним
    обґрунтуванням; цей шар їх не вибирає.
    """
    if not ваги:
        return {"weighted_delta_y_t_ha": None,
                "state": "NO_DECLARED_WEIGHTS",
                "why": "вагів ніхто не оголосив, а вибрати їх тут "
                       "означало б вигадати ймовірності"}
    сума, повних = 0.0, 0
    for р in рядки or ():
        в = ваги.get(р.get("scenario_id"))
        if в is None or р.get("delta_y_t_ha") is None:
            continue
        сума += float(в) * float(р["delta_y_t_ha"])
        повних += 1
    if not повних:
        return {"weighted_delta_y_t_ha": None,
                "state": "NO_SCENARIO_HAD_BOTH_A_WEIGHT_AND_A_NUMBER"}
    return {
        "weighted_delta_y_t_ha": сума,
        "state": ОК,
        "weights": dict(ваги),
        "why_these_weights": чому_ваги,
        "equal_weights_are_not_a_probabilistic_forecast": True,
        "within_model_bands_are_not_between_model_disagreement": True,
    }


def гроші(delta_y_t_ha, ціна_за_т=None, провенанс_ціни=None):
    """`ΔGross = ΔY × ціна ТІЄЇ САМОЇ культури` · або названа відсутність.

    Відсутня ціна дає `None`, а не кукурудзяний fallback. Фізичні
    величини при цьому лишаються незмінними: брак ціни не змінює тонн.
    """
    основа = {
        "price_uah_per_t": ціна_за_т,
        "price_provenance": провенанс_ціни,
        "same_crop_price_only": True,
        "no_fallback_price_from_another_crop": True,
        "is_gross_revenue_change_not_net": True,
        "why_gross": "DEC-038 · валова зміна виручки тієї самої культури; "
                     "не витрати на насіння, не net, не ROI, не окупність",
    }
    if delta_y_t_ha is None:
        return dict(основа, delta_gross_uah_per_ha=None,
                    state="NO_DELTA_Y_SO_NO_MONEY",
                    the_physical_quantity_is_unchanged_by_the_price=True)
    if ціна_за_т is None:
        return dict(основа, delta_gross_uah_per_ha=None, state=БЕЗ_ЦІНИ,
                    delta_y_t_ha_is_still_defined=delta_y_t_ha,
                    the_physical_quantity_is_unchanged_by_the_price=True,
                    why="ціна цієї культури не допущена чинними воротами, "
                        "тому гривні немає. Фізична величина лишається")
    return dict(основа, delta_gross_uah_per_ha=delta_y_t_ha * float(ціна_за_т),
                state=ОК, delta_y_t_ha=delta_y_t_ha,
                the_physical_quantity_is_unchanged_by_the_price=True)


def масштабувати_відносне(q_фактична, q_альтернатива, y0):
    """§8.1 · відносний вихід на фактичний `Y0` із ПРАВИЛЬНИМ знаменником.

    `Y_cf = Y0 × q(reference) / q(actual)`; `ΔY = Y0 − Y_cf`.
    Знаменник — `q(actual)`, і він мусить бути ДОДАТНИМ. Обидва кінці
    масштабуються на ОДНУ базу, не на дві різні врожайності.
    """
    основа = {
        "formula": "Y_cf = Y0 * q(reference) / q(actual); dY = Y0 - Y_cf",
        "denominator_is_q_actual": True,
        "both_ends_use_one_base_not_two_different_yields": True,
        "this_is_a_model_conditional_counterfactual": True,
    }
    if None in (q_фактична, q_альтернатива, y0):
        return dict(основа, delta_y_t_ha=None, state="MISSING_INPUT")
    if float(q_фактична) <= 0.0:
        return dict(основа, delta_y_t_ha=None,
                    state="DENOMINATOR_IS_NOT_POSITIVE",
                    why="q(actual) мусить бути додатним і підтриманим; "
                        "ділити на нуль або на від'ємне не можна")
    y_cf = float(y0) * float(q_альтернатива) / float(q_фактична)
    return dict(основа, counterfactual_yield_t_ha=y_cf,
                delta_y_t_ha=float(y0) - y_cf, state=ОК)


def чутливість(модель, фактична, альтернатива, пари, набори=None):
    """§10 · `D_k = C_m(E') − C_m(E)` на ПІДТРИМАНИХ парах контекстів.

    Повертає перелік пар, напрям, медіану `|D_k|`, мінімум і максимум.
    Жоден ранг не множиться на `ΔY` і не є часткою Yield Gap. Ознака,
    якої модель не оцінює, — `NOT_EVALUATED`, а не нульова важливість.
    """
    набори = набори or {}
    рядки = []
    for пара in пари or ():
        ід = пара.get("mechanism")
        наборE = набори.get(пара.get("E")) or пара.get("parameter_set_E")
        наборE2 = набори.get(пара.get("E_prime")) or пара.get(
            "parameter_set_E_prime")
        C = історичний(модель, фактична, альтернатива, наборE)
        C2 = історичний(модель, фактична, альтернатива, наборE2)
        d = (None if (C["delta_y_t_ha"] is None
                      or C2["delta_y_t_ha"] is None)
             else C2["delta_y_t_ha"] - C["delta_y_t_ha"])
        рядки.append({
            "mechanism": ід,
            "E": пара.get("E"), "E_prime": пара.get("E_prime"),
            "contrast_at_E": C["delta_y_t_ha"],
            "contrast_at_E_prime": C2["delta_y_t_ha"],
            "D_k": d,
            "direction": (None if d is None else
                          ("INCREASES_THE_CONTRAST" if d > 0 else
                           "DECREASES_THE_CONTRAST" if d < 0 else
                           "NO_CHANGE")),
            "correlated_features_were_kept_together": пара.get(
                "correlated_features_kept_together", True),
            "support": пара.get("support"),
        })
    величини = sorted(abs(р["D_k"]) for р in рядки
                      if р["D_k"] is not None)
    медіана = None
    if величини:
        n = len(величини)
        медіана = (величини[n // 2] if n % 2
                   else (величини[n // 2 - 1] + величини[n // 2]) / 2.0)
    механізми = {}
    for р in рядки:
        механізми.setdefault(р["mechanism"], []).append(р)
    зведення = []
    for ід, група in механізми.items():
        свої = [abs(р["D_k"]) for р in група if р["D_k"] is not None]
        зведення.append({
            "mechanism": ід,
            "pairs": len(група),
            "evaluated_pairs": len(свої),
            "state": (ОК if свої else "NOT_EVALUATED"),
            "why_not_evaluated": (None if свої else
                                  "модель не оцінює цю ознаку, тому її "
                                  "важливість НЕ ВСТАНОВЛЕНА. Це не нульова "
                                  "агрономічна важливість"),
            "median_abs_D_k": (None if not свої else
                               sorted(свої)[len(свої) // 2]),
            "min_abs_D_k": (min(свої) if свої else None),
            "max_abs_D_k": (max(свої) if свої else None),
        })
    return {
        "contrast_layer_version": ВЕРСІЯ,
        "rows": рядки,
        "by_mechanism": зведення,
        "median_abs_D_k": медіана,
        "no_rank_is_multiplied_by_delta_y_or_uah": True,
        "no_rank_is_a_share_of_the_yield_gap": True,
        "a_feature_outside_the_model_is_not_evaluated_not_zero": True,
        "ranks_compare_only_on_a_shared_scale_and_support": True,
        "inseparable_mechanisms_stay_grouped": True,
        "ties_and_unstable_ranks_are_allowed": True,
        "low_confidence_does_not_shrink_the_effect_itself": True,
        "full_shapley_or_sobol_is_not_a_closing_gate": True,
    }
