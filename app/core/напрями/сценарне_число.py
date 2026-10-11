# -*- coding: utf-8 -*-
"""Явно позначене СЦЕНАРНЕ число там, де факту господарства немає.

ЧОМУ ЦЕЙ ШАР ІСНУЄ. Виміряно на справжніх даних: з 569 поле-сезонів
числовий ефект D1 отримували 13 полів зі 133, а кукурудза — 0 зі 191.
Причини законні й кожна названа: на 176 кукурудзяних поле-сезонах
журнал не несе ні гібрида, ні норми, а на тих 15, де норма є, придатні
рядки книги — ОРІЄНТОВНІ ТОЧКИ, які книга сама зве «не межею». Судити
придатність проти того, що джерело межею не вважає, означало б вигадати
межу, і цього шар не робить.

Але «числа немає» і «числа не може бути» — різні твердження. Модель
відгуку, прочитана з первинного джерела, уміє рахувати відгук на будь-якій
нормі всередині своєї опори. Тому поле може сказати, ЧОГО ВАРТЕ саме
рішення про норму на ЦЬОМУ полі, не прикидаючись, що господарство щось
таке сіяло.

ЩО ЦЕ Є І ЧИМ ВОНО НЕ Є. Це СЦЕНАРІЙ: умовний контраст між двома
кінцями смуги, яку named джерело саме рекомендує для страти, до якої це
поле-сезон потрапив ВЛАСНИМИ прочитаними умовами. Обидва кінці —
оголошені джерелом числа, не вигадані тут. Масштаб у тонни бере
ВИМІРЯНИЙ урожай поля-сезону.

Це НЕ записаний факт, НЕ спостережена історія, НЕ причинна атрибуція,
НЕ проведення у P2, НЕ канонічна гривня і НЕ припис сівалці. Жодне
число звідси не має права виглядати як виміряне.

Цей шар НЕ є другим рушієм: форму відгуку, страту, опору й множники
чутливості дає `наука`, а контраст — `контрасти`. Тут лише вибір
кінців сценарію, масштаб і чесне маркування.
"""
from . import наука as Н
from . import норма_відгук as НВ

ВЕРСІЯ = "scenario-number/1.0.0"

# ── СТАНИ · кожна відмова названа, і жодна не стає нулем ─────────────────
ОЦІНЕНО = "SCENARIO_ESTIMATED"
БЕЗ_МОДЕЛІ = "NO_EXPERT_RESPONSE_MODEL_FOR_THIS_CROP_GROUP"
БЕЗ_ДОВІДКИ = "THE_MATCHED_STRATUM_DECLARES_NO_CONDITION_REFERENCE"
БЕЗ_БАЗИ = "NO_MEASURED_YIELD_BASE_SO_TONNES_ARE_UNDEFINED"
БЕЗ_ГЕНОТИПНОЇ = "NO_EXECUTABLE_GENOTYPE_RESPONSE_MODEL_EXISTS"

# Базиси, які це господарство справді записує. Список НЕ є воротами
# сценарію — він є джерелом ЗАСТЕРЕЖЕННЯ. Різниця принципова й та сама,
# що в рішенні Р-11: названий, оголошений вимір — ворота; те, чого
# джерело не називає, — застереження.
#
# `D19` забороняє ПЕРЕВОДИТИ базиси. Сценарій нічого не переводить:
# обидва його кінці стоять у ВЛАСНОМУ оголошеному базисі моделі, і цей
# базис друкується в кожній відповіді. Тому базис, якого господарство
# не пише, робить сценарій НЕПРИКЛАДНИМ ДО ДІЇ, але не хибним і не
# відсутнім — і читач мусить бачити це словом, а не порожнім місцем.
БАЗИСИ_ЗАПИСУ_ГОСПОДАРСТВА = frozenset((
    "SOWN_SEEDS_PER_HA",
    "KG_PER_HA",
))

# Підпис клієнта. Один на весь шар, щоб жодне число звідси не могло
# зʼявитися в екрані без слова «сценарій».
ПІДПИС = "умовний сценарій · не факт господарства"


def _мітки():
    """Маркування, спільне для КОЖНОЇ відповіді цього шару."""
    return {
        "scenario_layer_version": ВЕРСІЯ,
        "client_label_uk": ПІДПИС,
        "is_a_labelled_scenario": True,
        "is_an_observed_record": False,
        "is_observed_history": False,
        "is_a_historical_proven_cause": False,
        "is_a_p2_booking": False,
        "reduces_p2_unattributed": False,
        "is_canonical_envelope_money": False,
        "is_a_seeder_prescription": False,
        "impersonates_no_recorded_rate": True,
        "impersonates_no_measured_lot_tsw": True,
        "impersonates_no_genotype_trait": True,
        "impersonates_no_actual_emergence": True,
        "impersonates_no_season_fact": True,
        "impersonates_no_accepted_y4": True,
        "summable_with_any_other_stream": False,
        "null_is_never_zero": True,
    }


def норма(культура, контекст, знак, ворота=None):
    """Сценарій ВАРТОСТІ РІШЕННЯ про норму на цьому поле-сезоні.

    Кінці сценарію — `condition_reference` страти, до якої поле-сезон
    потрапив власними умовами. Вони оголошені джерелом; тут не
    вибирається ні поріг, ні квантиль, ні «оптимум для цієї фарми».
    """
    база = dict(_мітки(), component="SEEDING_DENSITY", crop=культура)
    група = Н.група_культури(культура)
    моделі = Н.експертні_моделі(група, Н.ГУСТОТА) if група else []
    база["crop_group"] = група
    if not моделі:
        return dict(база, state=БЕЗ_МОДЕЛІ,
                    signed_delta_y_central_t_ha=None,
                    why="для цієї групи культур у версійованому авторитеті "
                        "не оголошено жодної експертної моделі відгуку, і "
                        "вигадувати її тут немає з чого")
    запис = моделі[0]
    м = запис.get("expert_model") or {}
    база.update({
        "model_id": запис.get("evidence_id"),
        "model_version": запис.get("model_version"),
        "evidence_strength": запис.get("evidence_strength"),
        "evidence_origin": "SCENARIO_PARAMETER",
        "model_rate_basis": м.get("rate_basis"),
        "primary_source_read": (запис.get("verified") or {}).get(
            "primary_source_read"),
        "source": запис.get("source"),
    })
    умови = НВ.умови(контекст)
    база["conditions_read"] = умови
    # Страта читається ТИМ САМИМ кодом, що й на фактичному маршруті:
    # сценарій не має права збігтися зі стратою, з якою не збігся факт.
    страта, чому_страта = Н._страта(м, умови)
    if страта is None:
        return dict(база, state=чому_страта,
                    signed_delta_y_central_t_ha=None,
                    why="жодна оголошена умова страти не виконується на "
                        "цьому поле-сезоні, і страти «за умовчанням» тут "
                        "немає")
    база["stratum_id"] = страта.get("stratum_id")
    база["stratum_condition"] = страта.get("condition")
    if страта.get("state"):
        return dict(база, state=страта["state"],
                    signed_delta_y_central_t_ha=None,
                    why=страта.get("why"),
                    undetected_is_not_zero=True,
                    this_is_a_detection_limit_not_a_proven_zero=True)
    дов = страта.get("condition_reference") or {}
    від, до = дов.get("low"), дов.get("high")
    if Н.не_число(від) or Н.не_число(до):
        return dict(база, state=БЕЗ_ДОВІДКИ,
                    signed_delta_y_central_t_ha=None,
                    why="страта не оголошує смуги умов, тому сценарію немає "
                        "між чим будувати")
    база.update({
        "scenario_from_rate": від,
        "scenario_to_rate": до,
        "scenario_rate_unit": дов.get("unit"),
        "endpoints_are_source_declared_not_invented": True,
        "endpoints_came_from": дов.get("derived_from"),
        "why_these_endpoints_are_credible_here": дов.get(
            "why_it_is_credible_here"),
        "endpoints_are_not_the_farm_median_practice": True,
        "endpoints_are_not_a_proven_optimum_for_this_farm": True,
        "scenario_meaning": (
            "чого варте саме РІШЕННЯ про норму на цьому полі: наскільки "
            "різняться два кінці смуги, яку named джерело рекомендує для "
            "умов цієї страти. Це НЕ те, що господарство сіяло, і НЕ те, "
            "що воно отримало"),
    })
    # ── БАЗИС · ЗАСТЕРЕЖЕННЯ, А НЕ ВОРОТА ────────────────────────────
    #
    # Сценарій рахується у ВЛАСНОМУ базисі моделі й не переводить
    # одиниць, тому `D19` не торкнуто. Але якщо господарство цього
    # базису не пише, діяти за таким числом воно не зможе, і це
    # сказано прямо.
    базис_моделі = м.get("rate_basis")
    діяльний = базис_моделі in БАЗИСИ_ЗАПИСУ_ГОСПОДАРСТВА
    база.update({
        "scenario_is_expressed_in_the_models_own_declared_basis": True,
        "no_basis_conversion_was_performed": True,
        "farm_records_this_basis": діяльний,
        "farm_recorded_bases": sorted(БАЗИСИ_ЗАПИСУ_ГОСПОДАРСТВА),
        "is_actionable_by_this_farm_as_recorded": діяльний,
    })
    if not діяльний:
        база["transfer_caveat"] = (
            "модель оголошена в %s, а господарство цього базису не "
            "записує. Число лишається чинним твердженням ДЖЕРЕЛА про його "
            "власну смугу, але сіяти за ним господарство не може, і "
            "переводити базиси заборонено (D19)" % базис_моделі)
    відгук = Н.експертний_відгук(запис, умови, від, до, базис_моделі)
    база["model_response"] = відгук
    if відгук.get("state") != "EXPERT_RESPONSE_ESTIMATED":
        return dict(база, state=відгук["state"],
                    signed_delta_y_central_t_ha=None,
                    why=відгук.get("why"))
    факт = (знак or {}).get("actual_yield_t_ha")
    if Н.не_число(факт):
        return dict(база, state=БЕЗ_БАЗИ,
                    signed_delta_y_central_t_ha=None,
                    relative_central=відгук.get("relative_central"),
                    why="відносний відгук обчислено, але виміряного врожаю "
                        "цього поля-сезону немає, тому в тонни його "
                        "масштабувати нічим")
    # ── МАСШТАБ · ВИМІРЯНИЙ Y0, не припущення ────────────────────────
    тонни = {}
    for імʼя in ("low", "central", "high"):
        тонни[імʼя] = round(float(факт) * float(
            відгук["relative_%s" % імʼя]), 6)
    низ, верх = min(тонни.values()), max(тонни.values())
    return dict(
        база,
        state=ОЦІНЕНО,
        baseline_yield_t_ha=round(float(факт), 6),
        baseline_is_the_measured_y0_not_an_assumption=True,
        signed_delta_y_central_t_ha=тонни["central"],
        signed_delta_y_low_t_ha=низ,
        signed_delta_y_high_t_ha=верх,
        direction=відгук.get("direction"),
        relative_central=відгук.get("relative_central"),
        sensitivity_multipliers=відгук.get("sensitivity_multipliers"),
        a_sensitivity_span_is_not_a_confidence_interval=True,
        no_extrapolation_beyond_the_support=True,
        expert_parameters=страта.get("expert_parameters"),
        the_span_is_a_sensitivity_not_a_credible_interval=True,
        scenario_money=гривня({"low": низ, "central": тонни["central"],
                               "high": верх}, ворота),
        # ── КЛЮЧІ, ЯКІ ЧИТАЄ ЕКРАН ───────────────────────────────────
        #
        # Без них рядок рендерився б як «ΔY не передано», хоч число є:
        # поле мовчало б там, де воно саме мусить говорити цифрою.
        # Канонічне поле `preplanning_gross_uah_per_ha` тут НЕ
        # заповнюється — воно проходить власні ворота в `гроші`, і
        # підставляти його руками означало б їх обійти.
        action_id="action.adjust_seeding_rate",
        unit="t/ha",
        conditional_delta_y=тонни["central"],
        signed_conditional_delta_y=тонни["central"],
        applicability=(
            "умовний сценарій на моделі LOW: наскільки різняться два "
            "кінці смуги, яку джерело рекомендує для умов цієї страти. "
            "Це не записана практика й не припис сівалці"),
        horizon="наступний сезон цієї ж культури",
        method_compatible=True,
        applicable=True,
        # Для КАНОНІЧНОЇ гривні цей рядок справді не допущений, і так
        # і написано. Умовна гривня стоїть окремим рядком із власним
        # класом ціни.
        valuation_eligible=False,
        baseline={"indicator": "нижній кінець смуги джерела",
                  "measured": від, "unit": дов.get("unit"),
                  "horizon": "наступний сезон цієї ж культури"},
        alternative={"target": "верхній кінець смуги джерела",
                     "target_level": до, "unit": дов.get("unit")},
    )


def гривня(тонни, ворота):
    """Умовна гривня сценарію · НІКОЛИ не канонічна й не фактична.

    Тожсамість та сама, що в канонічному конверті:
    `ΔY × ціна тієї самої культури = знакова валова гривня`. Різниця
    лише в КЛАСІ ціни: тут вона оголошена сценарною, бо належність
    котирування цьому господарству не доведена.

    Якщо ціни немає — лишається `None`. Нуль тут не з'являється ніколи:
    порожня ціна означає «невідомо», а не «нуль гривень».
    """
    сц = (ворота or {}).get("hypothetical_price_scenario") or {}
    ціна = сц.get("price_uah_t")
    база = {
        "pricing_class": сц.get("price_class"),
        "price_uah_t": ціна,
        "price_as_of_date": сц.get("as_of_date"),
        "identity": "SIGNED_DELTA_Y_T_HA x SAME_CROP_PRICE_UAH_T",
        "is_farm_actual_money": False,
        "is_canonical_envelope_money": False,
        "may_not_be_booked_in_p2": True,
        "canonical_uah_remains_null": True,
        "null_is_never_zero": True,
    }
    if Н.не_число(ціна) or not тонни:
        return dict(база, gross_uah_ha=None,
                    state=("NO_SCENARIO_PRICE_FOR_THIS_CROP"
                           if Н.не_число(ціна) else
                           "NO_SIGNED_DELTA_Y_SO_MONEY_IS_UNDEFINED"),
                    why=("котирування цієї культури немає навіть як "
                         "сценарного входу" if Н.не_число(ціна) else
                         "фізичного ΔY немає, тому множити нічого"))
    гр = {}
    for імʼя in ("low", "central", "high"):
        т = тонни.get(імʼя)
        гр[імʼя] = None if Н.не_число(т) else round(float(т) * float(ціна), 2)
    return dict(база, state="SCENARIO_MONEY_ESTIMATED",
                gross_uah_ha=гр["central"],
                gross_uah_ha_low=гр["low"],
                gross_uah_ha_high=гр["high"],
                the_price_class_is_what_makes_this_a_scenario=True)


def генотип(культура, контекст):
    """Сценарій генотипу · НАЗВАНА неможливість, а не вигадане число.

    Реєстр не несе жодного ВИКОНУВАНОГО запису відгуку генотипу: наявні
    генотипні записи оголошені `CONTEXT_ONLY`, і продуктовий
    завантажувач таку роль не виконує. Паспорт ідентичності числом не є.

    Тому тут стоїть пряма відмова з причиною. Вигадати схил «ФАО на
    тонни» було б рівно тим коефіцієнтом, якого межа не допускає.
    """
    група = Н.група_культури(культура)
    виконувані = [з for з in (Н.експертні_моделі(група, "GENOTYPE") or ())
                  if (з.get("expert_model") or {}).get("shape")]
    база = dict(_мітки(), component="GENOTYPE", crop=культура,
                crop_group=група)
    if виконувані:
        # Межа лишається відчиненою: якщо колись зʼявиться виконувана
        # генотипна модель, цей шар її побачить, а не проігнорує.
        return dict(база, state="EXECUTABLE_GENOTYPE_MODELS_ARE_PRESENT",
                    signed_delta_y_central_t_ha=None,
                    executable_model_ids=[з.get("evidence_id")
                                          for з in виконувані],
                    why="виконувані генотипні моделі зʼявилися в реєстрі; "
                        "сценарій генотипу тут ще не реалізований і число "
                        "не вигадується")
    return dict(база, state=БЕЗ_ГЕНОТИПНОЇ,
                signed_delta_y_central_t_ha=None,
                action_id="action.select_hybrid",
                unit="t/ha",
                conditional_delta_y=None,
                method_compatible=False,
                applicable=False,
                valuation_eligible=False,
                applicability=(
                    "кількісного сценарію генотипу немає: у реєстрі "
                    "немає виконуваної моделі відгуку генотипу"),
                a_genotype_passport_is_not_a_quantified_effect=True,
                why="у реєстрі немає жодного ВИКОНУВАНОГО запису відгуку "
                    "генотипу: наявні генотипні записи оголошені "
                    "CONTEXT_ONLY, і продуктовий завантажувач цю роль не "
                    "виконує. Схил «ФАО на тонни» тут не вигадується")
