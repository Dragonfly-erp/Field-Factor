# -*- coding: utf-8 -*-
"""ЕКСПЕРТНИЙ ВІДГУК НОРМИ ВИСІВУ на одному поле-сезоні.

ЧОМУ ЦЕЙ МОДУЛЬ Є. Рушій D1 умів читати лише ОПУБЛІКОВАНИЙ контраст:
або плечі досліду, або пулове відношення. На справжніх даних цього
господарства жоден такий контраст до норми висіву не підійшов — нуль
знакових відгуків норми на всіх 569 завершених поле-сезонах. Власник
рішенням від 2026-10-11 дозволив третю опору: ВЕРСІЙНУ ЕКСПЕРТНУ криву
з низькою доказовістю, явними припущеннями й діапазоном чутливості.

ЩО ЦЕЙ МОДУЛЬ РОБИТЬ. Бере одну таку криву з ТОГО САМОГО реєстру,
читає НАЗВАНІ умови поле-сезону, обирає страту, порівнює ЗАПИСАНУ норму
з НАЗВАНОЮ здійсненною альтернативою і віддає знакове умовне `ΔY`
low/central/high у тоннах, а під чинними ціновими воротами — умовну
ВАЛОВУ гривню, підписану експертною.

ЧОГО ТУТ НЕ БУВАЄ. Переводу одиниць: кілограми не стають насінинами,
посіяне не стає стоянням. Екстраполяції за опору моделі. Нуля замість
невідомого. Історично доведеної причини, P2-брони, канонічних грошей
конверта, припису сівалці, ROI чи чистого результату. Жодного мережевого
запиту.
"""
import decimal

from app.core.напрями import наука as Н

ВЕРСІЯ = "rate-expert-response/1.0.0"

# ── СТАНИ ВІДПОВІДІ ──────────────────────────────────────────────────────
ОЦІНЕНО = "EXPERT_RATE_RESPONSE_ESTIMATED"
НОРМА_НА_ОПТИМУМІ = "RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM"
БЕЗ_МОДЕЛІ = "NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP"
БЕЗ_НОРМИ = "NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON"
БЕЗ_ВРОЖАЮ = "NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE"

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


def _альтернатива(модель, страта):
    """НАЗВАНА здійсненна альтернатива — власний оптимум страти.

    Це не припис сівалці: це точка, проти якої модель порівнює записану
    норму, і вона підписана саме так.
    """
    опора = модель.get("support") or {}
    опт = float(страта["optimum_rate"])
    return max(float(опора["low"]), min(float(опора["high"]), опт))


def _протилежна(модель, страта, записана):
    """Альтернатива В ІНШИЙ БІК — край смуги з того боку оптимуму.

    ЧОМУ ЦЕ ОКРЕМЕ ЧИТАННЯ, А НЕ ПРИКРАСА. Порівняння «записане проти
    ОПТИМУМУ» невідʼємне ЗА ПОБУДОВОЮ: оптимум — найкраща точка кривої,
    тож рух до нього ніколи не дає мінуса. Якщо лишити тільке його,
    екран казав би «будь-яка зміна норми додає врожай», а це хибно.

    Тому друге читання бере НАЗВАНИЙ край індикативної смуги з
    протилежного боку оптимуму: воно показує, скільки можна ВТРАТИТИ,
    рухаючись не в той бік. Знак там відʼємний, і це не той самий
    висновок, що перший.
    """
    опора = модель.get("support") or {}
    смуга = модель.get("indicative_band") or {}
    низ_о, верх_о = float(опора["low"]), float(опора["high"])
    опт = float(страта["optimum_rate"])
    низ_с = float(смуга.get("low", низ_о))
    верх_с = float(смуга.get("high", верх_о))
    # Записане нижче оптимуму → протилежний бік це НИЖНІЙ край; вище →
    # верхній. Край беремо зі смуги, але ніколи не за межі опори.
    if записана <= опт:
        край = min(низ_с, записана) if записана < низ_с else низ_с
        край = max(низ_о, край)
        if край >= записана:
            край = низ_о
    else:
        край = max(верх_с, записана) if записана > верх_с else верх_с
        край = min(верх_о, край)
        if край <= записана:
            край = верх_о
    return край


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
    альт = _альтернатива(м, страта)
    відгук = Н.експертний_відгук(модель_запис, умови_сезону, норма, альт,
                                 основа)
    базовий.update({
        "named_feasible_alternative": альт,
        "alternative_is_the_model_optimum_not_a_prescription": True,
        "stratum_id": відгук.get("stratum_id"),
        "conditions_read": умови_сезону,
        "expert_parameters": відгук.get("expert_parameters"),
        "sensitivity_multipliers": відгук.get("sensitivity_multipliers"),
    })
    if відгук.get("state") != "EXPERT_RESPONSE_ESTIMATED":
        return dict(базовий, state=відгук["state"], why=відгук.get("why"),
                    undetected_is_not_zero=відгук.get(
                        "undetected_is_not_zero"),
                    support=відгук.get("support"))
    факт = (знак or {}).get("actual_yield_t_ha")
    if факт is None:
        return dict(базовий, state=БЕЗ_ВРОЖАЮ,
                    relative_central=відгук.get("relative_central"),
                    why="the relative response exists but there is no "
                        "measured yield on this field-season to scale it")
    тонни = {}
    for імʼя in ("low", "central", "high"):
        тонни[імʼя] = round(float(факт) * float(
            відгук["relative_%s" % імʼя]), 6)
    низ, верх = min(тонни.values()), max(тонни.values())
    центр = тонни["central"]
    # ЗНАК ЖИВЕ. Плюс — альтернатива дала б БІЛЬШЕ; мінус — МЕНШЕ.
    плюс = round(max(0.0, центр), 6)
    спад = round(min(0.0, центр), 6)
    на_оптимумі = abs(норма - альт) < 1e-9
    # ── ДРУГЕ ЧИТАННЯ · РУХ У ПРОТИЛЕЖНИЙ БІК ────────────────────────
    #
    # Перше читання невідʼємне за побудовою, і це сказано прямо. Друге
    # дає ВІДʼЄМНЕ число: що буває, коли норму змінити не в той бік.
    протилежний = _протилежна(м, страта, норма)
    зворотне = Н.експертний_відгук(модель_запис, умови_сезону, норма,
                                   протилежний, основа)
    спад_інший = None
    if зворотне.get("state") == "EXPERT_RESPONSE_ESTIMATED":
        спад_інший = round(float(факт) * float(
            зворотне["relative_central"]), 6)
    потрібна_зміна = ("NONE_THE_RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM"
                      if на_оптимумі else
                      "INCREASE_TOWARD_THE_MODEL_OPTIMUM" if альт > норма
                      else "DECREASE_TOWARD_THE_MODEL_OPTIMUM")
    return dict(
        базовий,
        required_change_direction=потрібна_зміна,
        comparison_toward_the_optimum_is_non_negative_by_construction=True,
        why_that_comparison_cannot_be_negative=(
            "the named alternative is the model's own optimum, which is the "
            "best point of the curve by definition, so moving to it can "
            "never lower the modelled yield. This is a property of the "
            "COMPARISON, not a finding about the recorded rate"),
        opposite_direction_alternative=протилежний,
        opposite_direction_signed_delta_y_t_ha=спад_інший,
        opposite_direction_is_a_separate_statement=True,
        opposite_direction_meaning=(
            "what the model expects to LOSE if the rate moves away from the "
            "optimum to the far edge of the indicative band"),
        opposite_direction_state=зворотне.get("state"),
        state=НОРМА_НА_ОПТИМУМІ if на_оптимумі else ОЦІНЕНО,
        recorded_rate_is_at_the_model_optimum=на_оптимумі,
        a_model_supported_zero_is_not_an_unknown=на_оптимумі or None,
        signed_delta_y_t_ha=центр,
        signed_delta_y_low_t_ha=низ,
        signed_delta_y_high_t_ha=верх,
        relative_central=відгук.get("relative_central"),
        relative_yield_at_recorded=відгук.get("relative_yield_at_recorded"),
        relative_yield_at_alternative=відгук.get(
            "relative_yield_at_alternative"),
        direction=відгук.get("direction"),
        baseline_yield_t_ha=round(float(факт), 6),
        baseline_is_the_measured_y0_not_an_assumption=True,
        positive_conditional_gross_t_ha=плюс or None,
        possible_negative_signed_downside_t_ha=спад or None,
        downside_must_not_be_shown_as_a_gain=True,
        downside_is_not_a_past_loss=True,
        a_negative_response_was_not_clipped_to_zero=True,
        expert_modelled_conditional_gross_uah_per_ha=_гривня(плюс or None,
                                                             ворота),
        money_stream="EXPERT_MODELLED_CONDITIONAL_GROSS",
        money_is_modelled_not_proven=True,
        money_withheld_because=(
            None if (плюс and (ворота or {}).get("eligible")) else
            ((ворота or {}).get("state")
             or "no positive conditional gain to value")),
        y4_shortfall_t_ha=недобір_y4,
        bounded_by_the_y4_shortfall_when_available=(
            None if недобір_y4 is None or центр <= 0 else
            round(min(центр, float(недобір_y4)), 6)),
        price_gate_state=(ворота or {}).get("state"),
        evidence_registry_version=Н.реєстр().get("model_version"),
    )
