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
ОЦІНЕНО = "MODEL_RANGE_SENSITIVITY_ESTIMATED"
БЕЗ_МОДЕЛІ = "NO_EXPERT_RESPONSE_MODEL_FOR_THIS_CROP_GROUP"
БЕЗ_ДОВІДКИ = "THE_MATCHED_STRATUM_DECLARES_NO_CONDITION_REFERENCE"
БЕЗ_БАЗИ = "NO_MEASURED_YIELD_BASE_SO_TONNES_ARE_UNDEFINED"
КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА = "SOURCE_DIRECTION_CONFLICT_SO_NO_TRANSFERRED_SCENARIO"
БЕЗ_ГЕНОТИПНОЇ = "NO_EXECUTABLE_GENOTYPE_RESPONSE_MODEL_EXISTS"
# Норми не записано зовсім · це НЕ різновид оцінки.
НОРМИ_НЕ_ЗАПИСАНО = "NO_RECORDED_RATE"

# ── ОБМЕЖЕНИЙ ДЖЕРЕЛЬНИЙ АУДИТ ГЕНОТИПУ · P2 #6119801938 ────────────────
#
# Аудит проведено й НЕ дав виконуваної моделі. Нижче — що саме знайдено,
# чому цього недостатньо, і яке НАЙМЕНШЕ рішення Власника відчиняє число.
# Приватних даних у пошук не відправлялось: назви гібридів цього
# господарства в відкритий пошук не йшли.
ГЕНОТИП_АУДИТ = {
    "audit_was_performed": True,
    "no_private_identifier_was_sent_to_any_open_search": True,
    "what_the_literature_does_establish": [
        "генотип важить багато: Yurchenko та ін. 2024 (Полтавщина, "
        "Лівобережний Лісостеп, 16 гібридів, 2023-2024) приписують "
        "характеристикам гібрида 40,4 % формування врожаю проти 31,7 % "
        "погоді, а розмах між гібридами 9,02-15,28 т/га",
        "індекс ФАО — СЛАБКИЙ предиктор врожаю (r = +0,1299) і значно "
        "сильніший предиктор збиральної вологості (r = +0,3622)",
    ],
    "why_that_is_not_enough_for_a_number": [
        "це рейтинг гібридів у своєму досліді, а не знаковий контраст "
        "ЗАМІНИ одного названого гібрида іншим, переносний на поле",
        "єдиний генотипний вимір, який пише господарство, — ФАО, і саме "
        "його це джерело міряє як слабкий. Зробити з нього коефіцієнт "
        "означало б перевернути висновок джерела",
        "галузеві зведення типу «гібриди проти сортів» порівнюють ТИП, а "
        "не ідентичність, а рекомендаційні списки подають відсоток від "
        "контролю, не т/га",
    ],
    "primary_evidence_id": "ev.maize.genotype.fao_index_vs_yield.poltava.2024",
    "smallest_owner_decision_that_would_unlock_a_number": (
        "посіяти два різні генотипи ОДНІЄЇ культури в ОДНОМУ сезоні на "
        "порівнянних полях. Це створює ВЛАСНИЙ парний контраст "
        "господарства, якого внутрішнє походження 2x2 потребує й так: "
        "воно порожнє на всіх поле-сезонах. Жодного стороннього джерела "
        "для цього не треба"),
    "the_genotype_child_is_not_numerically_complete": True,
}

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
    "SOWN_KG_PER_HA",
))

# Підпис клієнта. Один на весь шар, щоб жодне число звідси не могло
# зʼявитися в екрані без слова «сценарій».
ПІДПИС = ("чутливість до смуги джерела · НЕ оцінка записаної норми")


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
        # ── ЧИМ ЦЕ ЧИСЛО НЕ Є · F1 координатора #6119801938 ──────────
        #
        # Кінці контрасту — НИЖНІЙ і ВЕРХНІЙ краї смуги ДЖЕРЕЛА, а не
        # записана норма проти альтернативи. На 450 з 569 поле-сезонів
        # записаної норми немає взагалі. Тому це чутливість моделі до
        # власної смуги, і нижче сказано прямо, чим вона НЕ є.
        "channel": "MODEL_RANGE_SENSITIVITY",
        "is_an_assessment_of_the_recorded_rate": False,
        "is_a_historical_advantage_or_disadvantage_of_the_sowing_decision":
            False,
        "is_a_selected_achievable_improvement": False,
        "is_a_calibrated_future_yield_forecast": False,
        "is_a_proven_value_of_the_recorded_rate": False,
        "counts_towards_numeric_diagnostic_coverage": False,
        "counts_towards_eligible_action_coverage": False,
        "may_not_be_summed_with_component_attribution_or_canonical_loss":
            True,
    }


def норма(культура, контекст, знак, ворота=None,
          запис_норми=None):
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
    # Умовна чутливість теж є перенесенням джерельного відгуку на поле.
    # Для соняшнику різні гібриди й фони живлення дають протилежні
    # напрями, тому математично обчислюваний контраст двох країв
    # загальної смуги не є застосовним сценарієм цього поле-сезону.
    # Це ті самі ворота, що зупиняють числовий присуд записаної норми.
    ворота_напряму = запис.get("rate_misfit_applicability_gate") or {}
    if ворота_напряму.get("status") == "SOURCE_DIRECTION_CONFLICT":
        причина = (
            "Джерело не дозволяє визначити напрям відгуку без "
            "зіставного гібрида, фону удобрення та базису норми.")
        return dict(
            база, state=КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА,
            display_name="Норма висіву · сценарій не розраховано",
            unit="t/ha",
            horizon="наступний сезон цієї ж культури",
            signed_delta_y_central_t_ha=None,
            signed_delta_y_low_t_ha=None,
            signed_delta_y_high_t_ha=None,
            scenario_money=None,
            source_applicability="SOURCE_DIRECTION_CONFLICT",
            farm_action_feasible=False,
            method_compatible=False,
            applicable=False,
            valuation_eligible=False,
            applicability="Застосовність джерела до поля не встановлено.",
            rate_misfit_applicability_gate=ворота_напряму,
            why=причина,
            this_is_unknown_not_zero=True,
            source_range_has_no_transferable_direction_for_this_field=True)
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
            "наскільки різняться НИЖНІЙ і ВЕРХНІЙ краї смуги, яку named "
            "джерело рекомендує для цієї страти, якщо перенести цю "
            "різницю на виміряний урожай поля. Це чутливість МОДЕЛІ до "
            "власної смуги. Це НЕ оцінка норми, яку господарство "
            "записало, НЕ її історична перевага чи втрата, НЕ обраний "
            "досяжний приріст і НЕ калібрований прогноз"),
        "what_would_make_it_an_assessment": (
            "записана норма на сумісному базисі плюс обґрунтована "
            "довідка для умов цього поля. Тоді порівнюється ЗАПИСАНЕ "
            "проти довідки, а не край проти краю"),
    })
    # ── СТАН ЗАПИСАНОЇ НОРМИ · назване, а не домислене ───────────────
    #
    # F1: на 450 з 569 поле-сезонів норми немає зовсім. Вигадана оцінка
    # там неприпустима, а порожнє місце нечитабельне — тому стан
    # названий прямо, і він ЖОДНОГО числа тут не змінює.
    є_норма = not Н.не_число((запис_норми or {}).get("value")
                             if isinstance(запис_норми, dict)
                             else запис_норми)
    база.update({
        "recorded_rate_state": (НОРМИ_НЕ_ЗАПИСАНО if not є_норма
                                else "RECORDED_RATE_PRESENT"),
        "recorded_rate_is_not_an_input_to_this_sensitivity": True,
        "why_the_recorded_rate_is_not_used_here": (
            "ця чутливість міряє смугу джерела від краю до краю. "
            "Записана норма оцінюється ОКРЕМО, книгою й моделлю, і "
            "підмінювати одне одним не можна"),
    })
    # ── БАЗИС · ЗАСТЕРЕЖЕННЯ, А НЕ ВОРОТА ────────────────────────────
    #
    # Сценарій рахується у ВЛАСНОМУ базисі моделі й не переводить
    # одиниць, тому `D19` не торкнуто. Але якщо господарство цього
    # базису не пише САМЕ ЦЕ поле, діяти за таким числом воно не зможе,
    # навіть коли інше поле господарства записує такий базис.
    # F2 координатора: раніше тут жило ОДНЕ слово «застосовність», і воно
    # суперечило саме собі — `is_actionable_by_this_farm_as_recorded:
    # false` поруч із `applicable: True`, а клієнт друкував «так».
    # Насправді це ТРИ різні питання, і кожне тепер має власне поле.
    базис_моделі = м.get("rate_basis")
    клас_запису = ((запис_норми or {}).get("unit_class")
                   if isinstance(запис_норми, dict) else None)
    базис_поля = ("SOWN_SEEDS_PER_HA"
                  if клас_запису in Н.ШКАЛА_НАСІНИН else
                  "SOWN_KG_PER_HA" if клас_запису == Н.КГ_ГА else None)
    діяльний = bool(є_норма and базис_поля == базис_моделі)
    база.update({
        "scenario_is_expressed_in_the_models_own_declared_basis": True,
        "no_basis_conversion_was_performed": True,
        "no_measured_tsw_or_emergence_was_assumed": True,
        "farm_records_this_basis": базис_моделі in БАЗИСИ_ЗАПИСУ_ГОСПОДАРСТВА,
        "farm_recorded_bases": sorted(БАЗИСИ_ЗАПИСУ_ГОСПОДАРСТВА),
        "this_fields_recorded_basis": базис_поля,
        "this_fields_recorded_rate_is_present": є_норма,
        # 1 · чи взагалі порахувалось · встановлюється нижче за станом
        # 2 · чи джерело говорить про такі умови
        "source_applicability": (
            "STRATUM_MATCHED_BY_ITS_OWN_DECLARED_CONDITION"
            if (страта.get("condition") or {}) else
            "STRATUM_DECLARES_NO_CONDITION_SO_IT_ACCEPTS_EVERY_FIELD"),
        # 3 · чи господарство МОЖЕ діяти за цим числом
        "farm_action_feasible": діяльний,
        "is_actionable_by_this_farm_as_recorded": діяльний,
        "three_questions_are_not_one": (
            "чи модель порахувалась · чи джерело говорить про такі "
            "умови · чи господарство може діяти за цим базисом. "
            "Відповіді різні, і зливати їх в одну «застосовність» "
            "означає ввести читача в помилку"),
    })
    if not діяльний:
        if not є_норма:
            причина = "на цьому полі норму не записано"
        elif базис_поля is None:
            причина = "базис записаної норми цього поля не розпізнано"
        else:
            причина = ("на цьому полі записано %s, а модель працює в %s"
                       % (базис_поля, базис_моделі))
        if (базис_поля == "SOWN_KG_PER_HA"
                and базис_моделі == "SOWN_SEEDS_PER_HA"):
            застереження = ("Без виміряної М1000 кг/га не переводяться в "
                            "посіяні насінини/га (D19).")
        else:
            застереження = ("Переведення базисів без потрібних вимірів "
                            "не проводиться (D19).")
        база["transfer_caveat"] = (
            причина + "; число описує тільки смугу джерела. "
            + застереження + " Цей контраст не є дією для поля.")
        база["client_applicability_uk"] = (
            "не застосовний до записаної практики цього поля: " + причина)
    else:
        база["client_applicability_uk"] = (
            "базис запису саме цього поля сумісний із моделлю; "
            "смуга джерела все одно не є приписом")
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
        # ── F3 · ЯКІ ВИМІРИ СПРАВДІ РУХАЮТЬ ЦЮ ОЦІНКУ ────────────────
        #
        # Перевірено прогоном по реєстру: СІМ із восьми моделей мають
        # єдину числову страту БЕЗ предиката, тобто вона приймає будь-яке
        # поле. Для них різниця між полями — лише множник `Y0`, і це
        # САМО СОБОЮ не робить відгук специфічним для поля. Тому тут
        # перелічено, що є дієвим, а що лише прочитано.
        operative_dimensions=sorted((страта.get("condition") or {}).keys()),
        read_but_not_operative_dimensions=sorted(
            к for к in умови
            if к not in (страта.get("condition") or {})
            and not к.startswith("no_")
            and умови.get(к) is not None),
        the_same_relative_curve_applies_to_every_field_of_this_crop=not bool(
            страта.get("condition") or {}),
        what_differs_between_fields_of_this_crop=(
            "лише виміряний урожай як множник"
            if not (страта.get("condition") or {}) else
            "виміряний урожай як множник І страта, підібрана названою "
            "умовою"),
        a_different_y0_alone_does_not_make_this_field_specific=True,
        # ── F4 · НУЛЬ, НАКЛАДЕНИЙ МОДЕЛЛЮ, НЕ Є ВИЯВЛЕНИМ НУЛЕМ ──────
        #
        # Гречка: оптимум 300 стоїть РІВНО між двома випробуваними
        # плечима 250 і 350, а дефіцити зліва й справа однакові. Контраст
        # між цими кінцями нульовий ЗА ПОБУДОВОЮ. Дослід із двома
        # плечима центрованого симетричного оптимуму не оцінює, тому
        # звати цей нуль науково виявленим не можна.
        zero_is_imposed_by_the_assumed_symmetry=bool(
            abs(тонни["central"]) < 1e-12
            and страта.get(
                "symmetry_is_an_expert_assumption_not_an_observed_equivalence")),
        why_this_zero_is_not_a_detected_equivalence=страта.get(
            "why_the_zero_is_model_imposed"),
        shape_parameters_are_all_expert_assumptions=all(
            п.get("kind") == "EXPERT_ASSUMPTION"
            for п in (страта.get("expert_parameters") or [{}])),
        scenario_money=гривня({"low": низ, "central": тонни["central"],
                               "high": верх}, ворота),
        # ── КЛЮЧІ, ЯКІ ЧИТАЄ ЕКРАН ───────────────────────────────────
        #
        # Без них рядок рендерився б як «ΔY не передано», хоч число є:
        # поле мовчало б там, де воно саме мусить говорити цифрою.
        # Канонічне поле `preplanning_gross_uah_per_ha` тут НЕ
        # заповнюється — воно проходить власні ворота в `гроші`, і
        # підставляти його руками означало б їх обійти.
        # Назва НЕ є дією: `action.adjust_seeding_rate` читався б як
        # готовий припис сівалці, а це чутливість моделі. Тому тут
        # власний підпис, а не канонічний ідентифікатор дії.
        display_name="Чутливість до смуги джерела · не оцінка записаної норми",
        unit="t/ha",
        conditional_delta_y=тонни["central"],
        signed_conditional_delta_y=тонни["central"],
        applicability=(
            ("умовна чутливість моделі LOW від НИЖНЬОГО до ВЕРХНЬОГО "
             "краю смуги джерела. " )
            + (база.get("client_applicability_uk") or "")
            + ". Це не записана практика, не припис сівалці й не "
              "гарантований зиск"),
        horizon="наступний сезон цієї ж культури",
        # Модель порахувалась — це перше з трьох питань.
        model_is_evaluable=True,
        method_compatible=True,
        # «Застосовність» для клієнта означає САМЕ придатність до дії
        # цього господарства, тому тут стоїть здійсненність, а не
        # «математика зійшлася».
        applicable=bool(база.get("farm_action_feasible")),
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
    if not сц and (ворота or {}).get("eligible"):
        # Ціна господарства пройшла всі ворота (власність, ПДВ, базис, дата) — тим більше вона годиться
        # для умовного сценарію. Без цього поле з повністю оформленою власною ціною лишалось без гривні,
        # а поле з чужим котируванням її мало (29.10.2026, «Фактор поля»: норма висіву в т/га без грн).
        сц = {"price_class": ворота.get("price_class"), "price_uah_t": ворота.get("price_uah_t"),
              "as_of_date": ворота.get("as_of_date")}
    ціна = сц.get("price_uah_t")
    if isinstance(ціна, str):
        try:
            ціна = float(ціна.replace(",", "."))
        except ValueError:
            ціна = None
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


# ── СТАНИ ЗАМІНИ НАЗВАНОГО ГЕНОТИПУ ─────────────────────────────────────
ПАРА_ОЦІНЕНО = "GENOTYPE_PAIR_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN"
ПАРА_ПОЗА_ОБЛАСТЮ = "GENOTYPE_PAIR_DOMAIN_EXCLUDES_THIS_FIELD"
ПАРА_НЕ_НАЗВАНИЙ = "GENOTYPE_IS_NOT_IN_THE_DECLARED_PAIR_SET"
ПАРА_КОНТЕКСТ = "CONTEXT_IS_NOT_DECLARED_BY_THE_SOURCE"
ПАРА_НЕ_ЗБІЖНІ = "PAIR_IS_NOT_AT_MATCHED_CONDITIONS"
ПАРА_БЕЗ_ПЛЕЧА = "THE_SOURCE_HAS_NO_ARM_FOR_THIS_GENOTYPE_HERE"

# Ключ, яким поле просить ДЕМОНСТРАЦІЙНУ пару. Поле господарства його
# не несе, і саме це робить відмову поза областю дієвою.
КЛЮЧ_ПАРИ = "genotype_pair_request"


def _генотипна_пара(база, запис, контекст):
    """ΔY заміни одного РІВНО НАЗВАНОГО генотипу іншим.

    Приймання Власника, пункт 1: era-схил «не є ефектом заміни названих
    гібридів». Цей маршрут саме ним і є: пара рівно названих генотипів
    ТОГО САМОГО досліду при ЗБІЖНИХ умовах — один рік, одне місце, та
    сама густота, те саме міжряддя. Сильнішого генотипного контрасту в
    джерелі не буває.

    Жодного нового рушія: обчислюється рівно те, що джерело виміряло,
    різницею двох його ж плечей. Ні інтерполяції, ні згладжування, ні
    вибору «найкращої» пари.

    Два роди метрики:
      · АБСОЛЮТНИЙ · різниця врожаїв двох плечей при однаковій густоті;
      · ВІДНОСНИЙ · (індекс B − індекс A)/100 × урожай спільного
        контролю, як цей рід і оголошений публікатором списку.
    """
    м = запис.get("expert_model") or {}
    область = м.get("declared_domain") or {}
    назви = м.get("named_genotypes") or []
    контексти = м.get("contexts") or {}
    рід = м.get("pair_metric")
    база = dict(
        база,
        model_id=запис.get("evidence_id"),
        model_version=запис.get("model_version"),
        evidence_strength=запис.get("evidence_strength"),
        evidence_origin="SCENARIO_PARAMETER",
        genotype_axis=м.get("genotype_axis"),
        pair_metric=рід,
        named_genotypes=назви,
        declared_contexts=sorted(контексти),
        source=запис.get("source"),
        declared_domain=область,
        client_label_uk=запис.get("client_label_uk") or ПІДПИС,
        is_a_declared_test_or_future_example=True,
        must_not_be_counted_as_farm_historical_coverage=True,
        counts_towards_numeric_diagnostic_coverage=False,
        counts_towards_eligible_action_coverage=False,
        does_not_substitute_for_the_rate_component=True,
        interpolation_between_tested_arms_permitted=False,
        bounded_source_audit=ГЕНОТИП_АУДИТ,
    )
    запит = (контекст or {}).get(КЛЮЧ_ПАРИ) or {}
    if not запит:
        return dict(
            база, state=ПАРА_ПОЗА_ОБЛАСТЮ,
            signed_delta_y_central_t_ha=None,
            model_is_evaluable=False, farm_action_feasible=False,
            applicable=False, valuation_eligible=False,
            display_name="Генотип · поле поза заявленою областю моделі",
            unit="t/ha", conditional_delta_y=None,
            refusal_is_not_a_zero_effect=True,
            applicability=("модель заміни названого генотипу оголошує "
                           "власну область, і це поле до неї не належить"),
            why=("модель рахує заміну рівно НАЗВАНИХ генотипів того самого "
                 "досліду. Поле господарства належності до цього досліду "
                 "оголосити не може: його генотипи не з нього. Це відмова "
                 "ПОЗА ОБЛАСТЮ, а не нуль і не відсутній вимір"),
            what_a_field_must_declare=область.get(
                "what_a_field_must_declare_to_enter_this_domain"))
    з, у = запит.get("from"), запит.get("to")
    ктx = запит.get("context")
    база = dict(база, requested_from=з, requested_to=у,
                requested_context=ктx)
    for роль, імʼя in (("from", з), ("to", у)):
        if імʼя not in назви:
            return dict(база, state=ПАРА_НЕ_НАЗВАНИЙ,
                        signed_delta_y_central_t_ha=None,
                        model_is_evaluable=False, applicable=False,
                        which=роль, requested=імʼя,
                        why="джерело цього генотипу не випробувало. "
                            "Переносити його контраст на генотип, якого "
                            "в досліді не було, заборонено самою карткою")
    if ктx not in контексти:
        return dict(база, state=ПАРА_КОНТЕКСТ,
                    signed_delta_y_central_t_ha=None,
                    model_is_evaluable=False, applicable=False,
                    why="такого контексту джерело не оголошує, а вигадати "
                        "його тут нема з чого")
    рядки = (контексти[ктx] or {}).get("rows") or []
    if рід == Н.ПАРА_ВІДНОСНА:
        індекси = {р[0]: р[2] for р in рядки}
        контроль = (контексти[ктx] or {}).get("control_yield_t_ha")
        if з not in індекси or у not in індекси:
            return dict(база, state=ПАРА_БЕЗ_ПЛЕЧА,
                        signed_delta_y_central_t_ha=None,
                        model_is_evaluable=False, applicable=False,
                        why="у цьому контексті джерело не дає індексу для "
                            "одного з двох названих генотипів")
        дy = round((float(індекси[у]) - float(індекси[з])) / 100.0
                   * float(контроль), 9)
        арифметика = ("ΔY = (%s − %s) / 100 × %s т/га = %.9f т/га"
                      % (індекси[у], індекси[з], контроль, дy))
        деталі = {"index_from": індекси[з], "index_to": індекси[у],
                  "shared_control_yield_t_ha": контроль,
                  "index_is_a_relative_percent_not_a_yield": True}
    else:
        # АБСОЛЮТНИЙ рід · лише при ОДНАКОВІЙ густоті в одному контексті.
        густота = запит.get("at_rate")
        своє = [р for р in рядки if р[0] == з and р[1] == густота]
        чуже = [р for р in рядки if р[0] == у and р[1] == густота]
        if not своє or not чуже:
            є_з = sorted({р[1] for р in рядки if р[0] == з})
            є_у = sorted({р[1] for р in рядки if р[0] == у})
            спільні = sorted(set(є_з) & set(є_у))
            return dict(база, state=ПАРА_НЕ_ЗБІЖНІ,
                        signed_delta_y_central_t_ha=None,
                        model_is_evaluable=False, applicable=False,
                        requested_at_rate=густота,
                        rates_tested_for_from=є_з,
                        rates_tested_for_to=є_у,
                        rates_where_both_were_tested=спільні,
                        why="абсолютні плечі порівнюються лише при "
                            "ОДНАКОВІЙ густоті в одному контексті. Інакше "
                            "в різницю зайшов би ефект густоти, і вона "
                            "перестала б бути генотипною")
        дy = round(float(чуже[0][2]) - float(своє[0][2]), 9)
        арифметика = ("ΔY = %s − %s = %.9f т/га при %s %s"
                      % (чуже[0][2], своє[0][2], дy, густота,
                         м.get("source_basis")))
        деталі = {"arm_from_outcome": своє[0][2],
                  "arm_to_outcome": чуже[0][2],
                  "both_arms_at_the_same_rate": густота,
                  "source_basis": м.get("source_basis"),
                  "conditions_are_matched_not_adjusted": True}
    return dict(
        база, state=ПАРА_ОЦІНЕНО,
        signed_delta_y_central_t_ha=дy,
        signed_delta_y_low_t_ha=дy,
        signed_delta_y_high_t_ha=дy,
        arithmetic=арифметика,
        **деталі,
        single_value_is_not_a_span_because_the_source_publishes_no_interval=(
            "джерело друкує точкові середні. Вигадувати смугу навколо "
            "різниці двох його плечей тут нема з чого, тому "
            "low = central = high, і це сказано прямо"),
        a_single_value_is_not_a_confidence_interval=True,
        operative_dimensions=["genotype_identity"],
        display_name="Заміна названого генотипу · демонстраційний приклад",
        unit="t/ha",
        conditional_delta_y=дy,
        signed_conditional_delta_y=дy,
        model_is_evaluable=True,
        method_compatible=True,
        # Усередині області це ОГОЛОШЕНИЙ демонстраційний приклад, тому
        # здійсненність господарства тут хибна за побудовою.
        farm_action_feasible=False,
        applicable=False,
        valuation_eligible=False,
        applicability=("виконуваний числовий приклад у ЗАЯВЛЕНІЙ області "
                       "моделі. Це НЕ число цього господарства й не "
                       "історичне покриття"),
        horizon="наступний сезон цієї ж культури",
    )


# ── СТАНИ ГЕНОТИПНОЇ ЕПОХИ ───────────────────────────────────────────────
ЕПОХА_ОЦІНЕНО = "GENOTYPE_ERA_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN"
ЕПОХА_ПОЗА_ОБЛАСТЮ = "GENOTYPE_ERA_SLOPE_DOMAIN_EXCLUDES_THIS_FIELD"
ЕПОХА_ПОЗА_ОПОРОЮ = "GENOTYPE_ERA_YEAR_IS_OUTSIDE_THE_MODEL_SUPPORT"
ЕПОХА_БЕЗ_КОХОРТ = "GENOTYPE_ERA_NEEDS_TWO_COHORT_YEARS"
ЕПОХА_БЕЗ_СЕРЕДОВИЩА = "GENOTYPE_ERA_NEEDS_A_NAMED_STRESS_ENVIRONMENT"

# Ключ, яким поле оголошує належність до серії випробувань моделі.
# Поле господарства його не несе й нести не може — і саме це робить
# відмову поза областю ДІЄВОЮ, а не декоративною.
КЛЮЧ_СЕРІЇ = "genotype_era_trial_series"


def _генотипна_епоха(база, запис, контекст):
    """ΔY між двома кохортами РОКУ ПЕРШОГО ВИПРОБУВАННЯ.

    Виконуваний числовий маршрут складової ГЕНОТИП у ЗАЯВЛЕНІЙ області
    (приймання §6.1), плюс дієва відмова поза нею. Область оголошена
    самою моделлю й цього господарства НЕ включає: схил абсолютний, у
    кг/га, виміряний на власному рівні врожаю серії CIMMYT у східній і
    південній Африці. Тому на кожному справжньому поле-сезоні тут
    стоїть відмова, а число зʼявляється лише на оголошеному
    ТЕСТОВОМУ прикладі всередині області.

    Жодного нового рушія: формула — рівно те, що джерело опублікувало
    як результат регресії, і жодного параметра тут не калібрується.
    """
    м = запис.get("expert_model") or {}
    область = м.get("declared_domain") or {}
    опора = м.get("support") or {}
    схили = м.get("slopes_kg_ha_per_year") or {}
    база = dict(
        база,
        model_id=запис.get("evidence_id"),
        model_version=запис.get("model_version"),
        evidence_strength=запис.get("evidence_strength"),
        evidence_origin="SCENARIO_PARAMETER",
        genotype_axis=м.get("genotype_axis"),
        axis_is_not_hybrid_identity=True,
        source=запис.get("source"),
        declared_domain=область,
        slopes_kg_ha_per_year=схили,
        client_label_uk=запис.get("client_label_uk") or ПІДПИС,
        # Жодне число звідси не є історією цього господарства.
        is_a_declared_test_or_future_example=True,
        must_not_be_counted_as_farm_historical_coverage=True,
        counts_towards_numeric_diagnostic_coverage=False,
        counts_towards_eligible_action_coverage=False,
        does_not_substitute_for_the_rate_component=True,
        transfer_limits=запис.get("transfer_limits"),
        what_would_make_a_farm_facing_genotype_number_possible=м.get(
            "what_would_make_a_farm_facing_genotype_number_possible"),
        bounded_source_audit=ГЕНОТИП_АУДИТ,
    )
    # ── ВОРОТА ОБЛАСТІ · ПЕРШІ, І ДІЄВІ ──────────────────────────────
    серія = (контекст or {}).get(КЛЮЧ_СЕРІЇ)
    потрібна = "CIMMYT_ESA_EARLY_MAIZE_2000_2018"
    if серія != потрібна:
        return dict(
            база, state=ЕПОХА_ПОЗА_ОБЛАСТЮ,
            signed_delta_y_central_t_ha=None,
            model_is_evaluable=False, farm_action_feasible=False,
            applicable=False, valuation_eligible=False,
            field_declared_trial_series=серія,
            domain_requires_trial_series=потрібна,
            display_name="Генотип · поле поза заявленою областю моделі",
            unit="t/ha", conditional_delta_y=None,
            applicability=("модель генотипної епохи оголошує власну "
                           "область, і це поле до неї не належить"),
            why=("схил генетичного приросту абсолютний, у кг/га, і "
                 "виміряний на ВЛАСНОМУ рівні врожаю серії CIMMYT у "
                 "східній і південній Африці. Поле цього господарства "
                 "належності до тієї серії оголосити не може, тому "
                 "число не рахується. Це відмова ПОЗА ОБЛАСТЮ, а не "
                 "нуль і не відсутній вимір"),
            why_this_domain_and_no_wider=область.get(
                "why_this_domain_and_no_wider"),
            refusal_is_not_a_zero_effect=True)
    # ── ДВІ КОХОРТИ ──────────────────────────────────────────────────
    давніша = (контекст or {}).get("genotype_release_year")
    новіша = (контекст or {}).get("alternative_genotype_release_year")
    if Н.не_число(давніша) or Н.не_число(новіша):
        return dict(база, state=ЕПОХА_БЕЗ_КОХОРТ,
                    signed_delta_y_central_t_ha=None,
                    model_is_evaluable=False, applicable=False,
                    recorded_cohort_year=давніша,
                    alternative_cohort_year=новіша,
                    why="схил — це різниця МІЖ ДВОМА роками першого "
                        "випробування. Один рік не є контрастом, і "
                        "другий тут не домислюється")
    низ, верх = float(опора["low"]), float(опора["high"])
    for імʼя, рік in (("recorded", давніша), ("alternative", новіша)):
        if not (низ <= float(рік) <= верх):
            return dict(база, state=ЕПОХА_ПОЗА_ОПОРОЮ,
                        signed_delta_y_central_t_ha=None,
                        model_is_evaluable=False, applicable=False,
                        which=імʼя, value=float(рік),
                        support=[низ, верх],
                        why="рік першого випробування %.0f лежить поза "
                            "опорою моделі %.0f-%.0f, а екстраполяція "
                            "схилу за межі регресії заборонена"
                            % (float(рік), низ, верх))
    # ── СЕРЕДОВИЩЕ · ДІЄВИЙ ВИМІР, НЕ ОФОРМЛЕННЯ ─────────────────────
    середовище = (контекст or {}).get("genotype_era_stress_environment")
    if середовище not in схили:
        return dict(база, state=ЕПОХА_БЕЗ_СЕРЕДОВИЩА,
                    signed_delta_y_central_t_ha=None,
                    model_is_evaluable=False, applicable=False,
                    environments_the_source_names=sorted(схили),
                    field_declared_environment=середовище,
                    why="той самий інтервал років дає РІЗНЕ число "
                        "залежно від середовища стресу (46 кг/га/рік під "
                        "керованою засухою проти 118 за оптимуму). Без "
                        "названого середовища схил не вибирається")
    схил = float(схили[середовище])
    роки = float(новіша) - float(давніша)
    дy = round(роки * схил / 1000.0, 9)
    return dict(
        база, state=ЕПОХА_ОЦІНЕНО,
        signed_delta_y_central_t_ha=дy,
        signed_delta_y_low_t_ha=дy,
        signed_delta_y_high_t_ha=дy,
        recorded_cohort_year=float(давніша),
        alternative_cohort_year=float(новіша),
        cohort_year_span=роки,
        slope_kg_ha_per_year=схил,
        operative_dimensions=["genotype_era_stress_environment"],
        genotype_era_stress_environment=середовище,
        arithmetic="ΔY = (%.0f - %.0f) × %.0f кг/га/рік ÷ 1000 = %.9f т/га"
                   % (float(новіша), float(давніша), схил, дy),
        single_value_is_not_a_span_because_no_standard_error_is_published=(
            "джерело друкує значущість (p < 0,01), але не стандартну "
            "помилку схилу. Вигадувати смугу навколо нього тут нема з "
            "чого, тому low = central = high, і це сказано прямо"),
        a_single_value_is_not_a_confidence_interval=True,
        display_name="Генотипна епоха · тестовий приклад у заявленій області",
        unit="t/ha",
        conditional_delta_y=дy,
        signed_conditional_delta_y=дy,
        model_is_evaluable=True,
        method_compatible=True,
        # Поле всередині області — це оголошений ТЕСТОВИЙ приклад, тому
        # «здійсненність господарства» тут хибна за побудовою.
        farm_action_feasible=False,
        applicable=False,
        valuation_eligible=False,
        applicability=("виконуваний числовий приклад у ЗАЯВЛЕНІЙ області "
                       "моделі. Це НЕ число цього господарства й не "
                       "історичне покриття"),
        horizon="наступний сезон цієї ж культури",
    )


def генотип(культура, контекст):
    """Сценарій генотипу · два маршрути, і обидва оголошують свою область.

    ЗАМІНА НАЗВАНОГО ГЕНОТИПУ (`NAMED_GENOTYPE_SUBSTITUTION`) — перший і
    головний: пара рівно названих генотипів того самого досліду при
    збіжних умовах. Приймання Власника, пункт 1, вимагає саме цього:
    era-схил «не є ефектом заміни названих гібридів».

    ГЕНОТИПНА ЕПОХА (`YEAR_OF_FIRST_TESTING`) лишається поруч як інше
    питання — тренд селекційної програми, не підміна назв. Вона не
    замінює парного маршруту й не замінюється ним.

    Де жодної виконуваної моделі немає, стоїть пряма відмова з причиною.
    Вигадати схил «ФАО на тонни» було б рівно тим коефіцієнтом, якого
    межа не допускає, і джерело аудиту його прямо заперечує.
    """
    група = Н.група_культури(культура)
    усі = Н.експертні_моделі(група, "GENOTYPE") or ()
    парні = [з for з in усі
             if (з.get("expert_model") or {}).get("genotype_axis")
             == Н.ПАРНА_ВІСЬ]
    епохальні = [з for з in усі
                 if (з.get("expert_model") or {}).get("genotype_axis")
                 == Н.ГЕНОТИПНА_ВІСЬ]
    база = dict(_мітки(), component="GENOTYPE", crop=культура,
                crop_group=група)
    база["genotype_routes_available"] = sorted(
        (з.get("expert_model") or {}).get("genotype_axis") for з in усі
        if (з.get("expert_model") or {}).get("genotype_axis"))
    # ── ДВА НЕЗАЛЕЖНІ ЧИТАННЯ, А НЕ ОДНЕ ЗАМІСТЬ ІНШОГО ──────────────
    #
    # Парний маршрут — головна відповідь складової: він і є ефектом
    # ЗАМІНИ названих генотипів. Епохальний лишається ПОРУЧ як інше
    # питання — тренд селекційної програми.
    #
    # Віддавати лише один було б гірше за тестову незручність: модель,
    # до якої продукт не доходить, є мертвим кодом на межі, і читач
    # ніколи не побачив би, що питання взагалі ставилось. `D25` прямо
    # дозволяє кілька НЕЗАЛЕЖНИХ читань і забороняє їх складати.
    інші = []
    if епохальні and парні:
        # ПОВНЕ читання, не зведення. Читання, якого читач не може
        # розглянути, не є збереженим читанням: саме тому тут цілий
        # словник епохального маршруту, а не кілька полів із нього.
        епоха = _генотипна_епоха(dict(база), епохальні[0], контекст)
        інші.append(dict(
            епоха,
            reading="GENOTYPE_ERA_TREND",
            this_is_a_different_genotype_question=(
                "era-схил міряє ТРЕНД селекційної програми за роком "
                "першого випробування кохорти, а не підміну одного "
                "названого гібрида іншим"),
            is_not_a_named_hybrid_substitution_effect=True,
            may_not_be_summed_with_the_pair_reading=True,
            is_a_sibling_reading_not_the_headline=True,
        ))
    if парні:
        г = _генотипна_пара(база, парні[0], контекст)
        if інші:
            г = dict(г, other_genotype_readings=інші,
                     readings_are_independent_not_additive=True)
        return г
    if епохальні:
        return _генотипна_епоха(база, епохальні[0], контекст)
    return dict(база, state=БЕЗ_ГЕНОТИПНОЇ,
                signed_delta_y_central_t_ha=None,
                display_name="Генотип · числа немає, причина названа",
                unit="t/ha",
                conditional_delta_y=None,
                model_is_evaluable=False,
                method_compatible=False,
                farm_action_feasible=False,
                applicable=False,
                valuation_eligible=False,
                applicability=(
                    "кількісного сценарію генотипу немає: у реєстрі "
                    "немає виконуваної моделі відгуку генотипу"),
                a_genotype_passport_is_not_a_quantified_effect=True,
                # ── ЧОМУ · І ЦЕ НЕ ЛИШЕ ПРИНЦИП, А ДЖЕРЕЛО ──────────
                #
                # Обмежений джерельний аудит (P2 координатора
                # #6119801938) проведено. Єдиний генотипний вимір, який
                # це господарство записує для своїх гібридів, — індекс
                # ФАО. Джерело нижче міряє САМЕ цей зв'язок у тій самій
                # агрозоні й знаходить його СЛАБКИМ. Тому схил
                # «ФАО на тонни» не просто заборонений — він
                # суперечив би прочитаному джерелу.
                why=("у реєстрі немає жодного ВИКОНУВАНОГО запису відгуку "
                     "генотипу: наявні генотипні записи оголошені "
                     "CONTEXT_ONLY. Єдиний генотипний вимір, який пише це "
                     "господарство, — індекс ФАО, і джерело міряє цей "
                     "зв'язок як СЛАБКИЙ (r = +0,1299), тому схил «ФАО на "
                     "тонни» суперечив би прочитаному"),
                bounded_source_audit=ГЕНОТИП_АУДИТ)
