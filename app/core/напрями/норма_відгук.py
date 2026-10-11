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

from app.core.напрями import наука as Н

ВЕРСІЯ = "rate-expert-response/2.0.0"

# ── СТАНИ ВІДПОВІДІ ──────────────────────────────────────────────────────
ОЦІНЕНО = "EXPERT_RATE_RESPONSE_ESTIMATED"
НОРМА_НА_ОПТИМУМІ = "RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM"
БЕЗ_МОДЕЛІ = "NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP"
БЕЗ_НОРМИ = "NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON"
БЕЗ_ВРОЖАЮ = "NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE"
# Присуди придатності живуть в одному авторитеті — `наука`.
ПРИДАТНА = Н.ПРИДАТНА
НИЖЧЕ_ДОВІДКИ = Н.НИЖЧЕ_ДОВІДКИ
ВИЩЕ_ДОВІДКИ = Н.ВИЩЕ_ДОВІДКИ
ВИЩЕ_БЕЗ_КАРИ = Н.ВИЩЕ_БЕЗ_КАРИ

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
    return {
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
        return ПРИДАТНА, None, (
            "the recorded rate lies inside the condition reference for the "
            "stratum this field-season matched, so the rate itself is not "
            "what held this season back. No positive amount is claimed: a "
            "suitable rate earns no quantified credit from this model, and "
            "that is NOT the same statement as a zero effect")
    if норма < низ:
        return НИЖЧЕ_ДОВІДКИ, низ, (
            "the recorded rate lies BELOW the condition reference, and the "
            "model holds an under-seeding deficit on that side")
    кара = страта.get("deficit_above_optimum")
    if кара is None or float(кара) <= 0.0:
        return ВИЩЕ_БЕЗ_КАРИ, None, (
            "the recorded rate lies ABOVE the condition reference, but this "
            "stratum declares the upper side of its curve a PLATEAU: the "
            "source observed no decline there. No penalty is asserted where "
            "none is supported, and no zero is drawn in its place")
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


def оцінити(культура, контекст, запис_норми, знак, ворота, недобір_y4=None):
    """Повна експертна відповідь норми для одного поле-сезону."""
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
        return dict(базовий, state=БЕЗ_НОРМИ,
                    why=(запис_норми or {}).get("why")
                        or "the operation journal records no seeding rate",
                    no_historical_rate_is_invented=True)
    if основа == "SOWN_KG_PER_HA" and м.get("rate_basis") != "SOWN_KG_PER_HA":
        return dict(базовий, state=Н.МАСА_БЕЗ_ТКВ,
                    why="the field records a MASS per hectare while the model "
                        "is declared in %s. Thousand-seed weight and "
                        "germination are not recorded anywhere in this farm's "
                        "data, so no seed count can be derived and none is "
                        "invented" % м.get("rate_basis"),
                    what_would_unblock_it=["recorded thousand-seed weight",
                                           "recorded germination or purity"],
                    # GO §C: НАЗВАНА відмова — і довідка в тій самій
                    # одиниці поруч, замість тиші. Довідка не скасовує
                    # відмови й не дає числа.
                    rate_reference_in_the_recorded_unit=довідка(
                        група, основа, норма),
                    a_conditional_band_in_the_recorded_unit_is_shown=True)
    # ── СТРАТА Й ВІДГУК ──────────────────────────────────────────────
    умови_сезону = умови(контекст)
    страта, _ = Н._страта(м, умови_сезону)
    if страта is None:
        return dict(базовий, state=Н.СТРАТУ_НЕ_ВИЗНАЧЕНО,
                    conditions_read=умови_сезону,
                    why="no declared stratum condition matches this "
                        "field-season and no stratum applies by default")
    # СТРАТА, ЯКА САМА КАЖЕ «ЕФЕКТУ НЕ ВИЯВЛЕНО», НЕ МАЄ ОПТИМУМУ, І
    # ШУКАТИ ЙОГО ТАМ — ЗНАЧИТЬ ВИГАДАТИ ЙОГО.
    if страта.get("state"):
        базовий["stratum_id"] = страта.get("stratum_id")
        базовий["conditions_read"] = умови_сезону
        return dict(базовий, state=страта["state"], why=страта.get("why"),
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
    # ── ПРИДАТНІСТЬ ВХОДІВ · ЩО МОДЕЛЬ СПРАВДІ ВИКОРИСТАЛА ──────────
    базовий.update(придатність(м, страта, умови_сезону))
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
    # ── ПРИДАТНА Й ПЛАТО · ЧИСЛА НЕМА, І ЦЕ НЕ НУЛЬ ─────────────────
    if край is None:
        return dict(
            базовий,
            state=вердикт,
            signed_delta_y_t_ha=None,
            no_quantified_credit_is_defensible=(вердикт == ПРИДАТНА),
            no_penalty_is_supported_on_this_side=(вердикт == ВИЩЕ_БЕЗ_КАРИ),
            this_is_not_a_zero_effect=True,
            why_no_number=чому_присуд,
            a_suitable_rate_is_a_finding_not_a_missing_value=True,
            baseline_yield_t_ha=(None if факт is None
                                 else round(float(факт), 6)),
            baseline_is_the_measured_y0_not_an_assumption=факт is not None,
            money_withheld_because=(
                "a suitable rate earns no quantified credit from this model"
                if вердикт == ПРИДАТНА else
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
        return dict(базовий, state=відгук["state"], why=відгук.get("why"),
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
        # ── МАЙБУТНЄ · ТА САМА ВЕЛИЧИНА, ІНШЕ ТВЕРДЖЕННЯ ────────────
        forward_opportunity_signed_delta_y_t_ha=round(масштаб, 6),
        forward_opportunity_meaning=(
            "what moving the rate to the near edge of the condition "
            "reference could add in a FUTURE season under the stated "
            "conditions. It is conditional and it is not a prescription"),
        the_past_penalty_and_the_forward_opportunity_are_one_magnitude_read_twice=True,
        they_must_never_be_summed=True,
        relative_central=відгук.get("relative_central"),
        relative_yield_at_recorded=відгук.get("relative_yield_at_recorded"),
        relative_yield_at_the_reference_edge=відгук.get(
            "relative_yield_at_alternative"),
        baseline_yield_t_ha=round(float(факт), 6),
        baseline_is_the_measured_y0_not_an_assumption=True,
        a_negative_response_was_not_clipped_to_zero=True,
        downside_must_not_be_shown_as_a_gain=True,
        expert_modelled_conditional_gross_uah_per_ha=_гривня(
            round(масштаб, 6), ворота),
        money_stream="EXPERT_MODELLED_CONDITIONAL_GROSS",
        money_is_modelled_not_proven=True,
        money_is_the_magnitude_of_the_shortfall_not_a_booked_loss=True,
        money_withheld_because=(
            None if (ворота or {}).get("eligible")
            else ((ворота or {}).get("state") or "no eligible price")),
        y4_shortfall_t_ha=недобір_y4,
        bounded_by_the_y4_shortfall_when_available=(
            None if недобір_y4 is None else
            round(min(масштаб, float(недобір_y4)), 6)),
        price_gate_state=(ворота or {}).get("state"),
        evidence_registry_version=Н.реєстр().get("model_version"),
    )
