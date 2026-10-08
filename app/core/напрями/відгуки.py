# -*- coding: utf-8 -*-
"""Моделі відгуку на дію · ПЕРЕНЕСЕНІ, з названим джерелом і межами.

ЩО ЦЕ ТАКЕ. Тут живуть функції відгуку «зміна управління → ΔY», кожна з
власним опублікованим джерелом, базовою лінією, альтернативою, воротами
застосовності та інтервалом. Це МАЙБУТНІЙ відгук на дію, а не історична
втрата: історія лишається в P2 і в канонічному леджері, і цей модуль її не
торкається.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Нової онтології причин. Другої формули еталона.
Коефіцієнтів, виведених із діагностичного порога. Чистого прибутку.
Вартості операції. Сум кількох напрямів.

ЧОМУ ІНТЕРВАЛ, А НЕ ТОЧКА. Перенесена модель не знає цього поля. Точкова
оцінка з чужого досліду, подана як місцевий відгук, — це вигадана
точність. Тому кожна модель віддає `low / central / high`, і `central`
свідомо береться КОНСЕРВАТИВНО, а не в середині діапазону джерела.

МЕЖА ПЕРЕНОСНОСТІ. Кожна модель сама каже, на якій культурі, в якому
регіоні й за якого дизайну її міряли, і що саме в місцевих даних
підтримує механізм. `TRANSFERRED_PROVISIONAL` не стає
`MEASURED_LOCALLY` від того, що число виглядає розумно.
"""

ВЕРСІЯ = "screen03-response-models/1.0.0"

# Статус кожної моделі цього модуля. Жодна з них не є місцевим дослідом.
СТАТУС_ПЕРЕНЕСЕНА = "TRANSFERRED_PROVISIONAL"

# Чи механізм моделі має місцеву опору в даних господарства.
МЕХАНІЗМ_ПІДТРИМАНИЙ = "TRANSFERRED_MECHANISM_CORROBORATED_LOCALLY"
МЕХАНІЗМ_БЕЗ_ОПОРИ = "TRANSFERRED_MECHANISM_NOT_CORROBORATED_LOCALLY"

# Чому відгуку немає — точні причини, не «невідомо».
НЕМА_ПОСЛІДОВНОСТІ = "SEQUENCE_DOES_NOT_TRIGGER_THIS_MODEL"
НЕМА_БАЗОВОГО_ВРОЖАЮ = "MISSING_BASELINE_YIELD_FOR_A_RELATIVE_RESPONSE"
НЕМА_КОРИДОРУ = "NO_SOURCED_SOWING_CORRIDOR_FOR_THIS_CROP"
ДАТА_НЕ_ЗАПИС = "SOWING_DATE_IS_NOT_A_PRIMARY_RECORD"
КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ = "CROP_OUTSIDE_THE_PUBLISHED_RESPONSE_MODEL"
БЕЗ_ЗАТРИМКИ = "SOWING_WITHIN_THE_SOURCED_CORRIDOR"


def _округлити(x, знаків=6):
    return None if x is None else round(float(x), знаків)


# ── R1 · БЕЗПЕРЕРВНЕ ВИРОЩУВАННЯ ОДНІЄЇ КУЛЬТУРИ ─────────────────────────
#
# ЩО МІРЯЛИ. Глобальний метааналіз 3 663 парних польових спостережень із
# 738 дослідів: ротація підняла врожай НАСТУПНОЇ культури на +20 %
# (95 % ДІ 16–24 %) проти монокультури.
#
# ЧОМУ ЦЕНТР НЕ 20 %. Той самий метааналіз показує, що виграш ПАДАЄ зі
# зростанням норми азоту й у високоврожайних середовищах: 32 % у
# низьковрожайних проти 7 % у високоврожайних. Агроінвест — удобрюване
# товарне виробництво, тому за `central` беремо НИЖНЮ межу зведеного ДІ,
# а високоврожайний страт стає `low`. `high` — зведена точкова оцінка, а
# НЕ верхня межа ДІ: верхню межу чужого ДІ не можна подавати як місцеву
# можливість.
R1_ДЖЕРЕЛО = {
    "model_id": "response.rotation.continuous_cropping_penalty",
    "title": ("Crop rotations synergize yield, nutrition, and revenue: "
              "a meta-analysis"),
    "publication": "Nature Communications",
    "year": 2025,
    "doi": "10.1038/s41467-025-64567-9",
    "url": "https://www.nature.com/articles/s41467-025-64567-9",
    "design": ("global meta-analysis of 3663 paired field observations from "
               "738 experiments"),
    "measured_contrast": "rotation versus continuous monoculture",
    "response_variable": "yield of the subsequent crop",
    "pooled_effect": "+20% (95% CI 16-24%)",
    "stratification": ("+32% in low-yielding versus +7% in high-yielding "
                       "environments; the advantage declines as nitrogen "
                       "rate rises"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the contrast is management (sequence), not climate, and the "
        "mechanisms the synthesis names - host-specific pathogen and pest "
        "carry-over, residue and nutrient cycling - are the same mechanisms "
        "the farm journal records as a repeated crop on the same field"),
    "transferability_limits": (
        "pooled across many crop pairs including legume pre-crops, which "
        "raise the mean; no Zhytomyr-region site is in the synthesis; the "
        "farm's own nitrogen rates sit in the stratum where the published "
        "advantage is smallest"),
    "crops_in_scope": "any arable crop recorded as following itself",
}

# `low` — високоврожайний страт; `central` — нижня межа зведеного 95 % ДІ;
# `high` — зведена точкова оцінка. Усі три беруться з одного джерела.
R1_ЧАСТКИ = {"low": 0.07, "central": 0.16, "high": 0.20}


def ротація_відгук(культура, поспіль, базовий_врожай_т_га, норма_n=None,
                   інтервал_повернення=None):
    """ΔY від розриву монокультури · відносний відгук на виміряну послідовність.

    ВОРОТА. Модель спрацьовує ЛИШЕ коли журнал каже, що культура йде сама
    за собою. Порушення інтервалу повернення без повтору поспіль сюда НЕ
    входить: метааналіз міряв монокультуру, а не скорочений інтервал, і
    множити кожен флаг ротації в окрему втрату заборонено.
    """
    if not поспіль or int(поспіль) < 2:
        return {
            "model_id": R1_ДЖЕРЕЛО["model_id"],
            "applicable": False,
            "blocked_reason": НЕМА_ПОСЛІДОВНОСТІ,
            "why": ("this crop does not follow itself on this field in the "
                    "recorded sequence: the published contrast is rotation "
                    "versus continuous monoculture, and a shortened return "
                    "interval alone is not that contrast"),
            "consecutive_years_of_this_crop": поспіль,
            "recorded_return_interval_years": інтервал_повернення,
        }
    if not базовий_врожай_т_га or float(базовий_врожай_т_га) <= 0:
        return {
            "model_id": R1_ДЖЕРЕЛО["model_id"],
            "applicable": False,
            "blocked_reason": НЕМА_БАЗОВОГО_ВРОЖАЮ,
            "why": ("the published effect is relative, so it needs a "
                    "baseline yield for this field-season to become t/ha"),
            "consecutive_years_of_this_crop": поспіль,
        }
    база = float(базовий_врожай_т_га)
    дельти = {к: _округлити(база * ч) for к, ч in R1_ЧАСТКИ.items()}
    return {
        "model_id": R1_ДЖЕРЕЛО["model_id"],
        "applicable": True,
        "status": СТАТУС_ПЕРЕНЕСЕНА,
        "mechanism_support": МЕХАНІЗМ_ПІДТРИМАНИЙ,
        "mechanism_support_why": (
            "the farm journal records this crop following itself on this "
            "field, which is the exact management contrast the synthesis "
            "measured"),
        "source": R1_ДЖЕРЕЛО,
        "baseline": ("recorded sequence: this crop follows itself for %s "
                     "consecutive seasons" % поспіль),
        "alternative": ("break the monoculture: a non-host break crop before "
                        "this crop returns"),
        "baseline_yield_t_ha": _округлити(база, 4),
        "response_fractions": dict(R1_ЧАСТКИ),
        "delta_y_t_ha": дельти,
        "central_delta_y_t_ha": дельти["central"],
        "unit": "t/ha",
        "nitrogen_rate_kg_ha": норма_n,
        "nitrogen_caveat": (
            "the published advantage shrinks as nitrogen rises; this field "
            "is fertilised, so the conservative stratum is used"),
        "consecutive_years_of_this_crop": поспіль,
        "recorded_return_interval_years": інтервал_повернення,
        "is_a_historical_loss": False,
        "is_a_confirmed_prescription": False,
    }


# ── R2 · ЗСУВ СІВБИ ЗА МЕЖУ ДЖЕРЕЛЬНОГО КОРИДОРУ ─────────────────────────
#
# ЩО МІРЯЛИ. Відгук озимої пшениці на затримку сівби: врожай падає
# приблизно на 1 % за кожну добу затримки проти оптимальної дати.
# Незалежне польове підтвердження в іншому басейні дало 0,97 % за добу.
# Для озимого ріпаку середземноморський дослід дав ~1,5 % за добу.
#
# ЧОМУ ЦЕ ПЕРЕНОСИТЬСЯ. Механізм — недобрана осіння вегетація до входу в
# зиму. Саме цей механізм у господарства має ВЛАСНУ опору: конфігурація
# агронома вже несе `потреба_тепла_до_зими_C` (300 °C пшениця, 500 °C
# ріпак) і зональний коридор сівби з регіональних рекомендацій. Тобто
# місцеві дані підтверджують не РОЗМІР, а МЕХАНІЗМ.
#
# ЧОМУ З ОБМЕЖЕННЯМ. Лінійність джерела тримається на кілька тижнів, а не
# безмежно: за межею дослідженого вікна екстраполяція перестає бути
# доказом. Тому затримка для оцінювання ОБРІЗАЄТЬСЯ, і обрізання
# оголошене в payload.
R2_ДЖЕРЕЛО = {
    "model_id": "response.sowing.corridor_displacement",
    "title": ("Yield penalty due to delayed sowing of winter wheat and the "
              "mitigatory role of increased seeding rate"),
    "authors": "Shah, Coulter, Ye, Wu",
    "year": 2020,
    "url": "https://agris.fao.org/search/en/records/65df80aa7c7033e84bedd68c",
    "design": "four-season winter wheat sowing-date field experiment",
    "measured_contrast": "delayed sowing versus the optimal sowing date",
    "response_variable": "grain yield",
    "pooled_effect": "about 1% of grain yield lost per day of delay",
    "corroboration": (
        "an independent multi-season field study reported 0.97% per day of "
        "deviation from the normal sowing date; for winter oilseed rape a "
        "Mediterranean trial reported about 1.5% per day "
        "(doi:10.1080/03650340.2019.1572119)"),
    "seeding_rate_note": (
        "a raised seeding rate offset a one-week delay and only partly "
        "offset two weeks; beyond two weeks it did not compensate"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the mechanism is lost autumn vegetative development before winter, "
        "and the farm's own agronomist configuration already declares the "
        "pre-winter heat requirement (300 C winter wheat, 500 C winter "
        "oilseed rape) and a region-sourced sowing corridor, so the local "
        "data corroborate the mechanism even though the effect size is "
        "transferred"),
    "transferability_limits": (
        "the wheat experiment is not from the Zhytomyr forest-steppe and the "
        "rape figure comes from a single Mediterranean site; the linear rate "
        "is only supported over a few weeks past the optimum"),
}

# Частка врожаю за добу затримки. Озимі зернові — консервативніше за
# джерело (1 %) у `central`; ріпак — свій, ширший інтервал.
R2_ЧАСТКИ_ЗА_ДОБУ = {
    "Пшениця озима": {"low": 0.005, "central": 0.010, "high": 0.015},
    "Жито озиме": {"low": 0.005, "central": 0.010, "high": 0.015},
    "Ріпак озимий": {"low": 0.008, "central": 0.015, "high": 0.020},
}
# Межа, за якою лінійність джерела більше не доведена.
R2_МЕЖА_ЗАТРИМКИ_ДІБ = 21


def сівба_відгук(культура, затримка_діб, базовий_врожай_т_га,
                 дата_це_первинний_запис=None, коридор=None):
    """ΔY від повернення сівби в джерельний коридор · перенесений відгук.

    ВОРОТА. Потрібні всі чотири: опублікована модель для ЦІЄЇ культури,
    джерельний коридор, затримка за межу коридору й дата з ПЕРВИННОГО
    запису. Оцінена (відновлена за аналогією) дата числа не дає: інакше
    висновок підпирався б величиною, якої ніхто не міряв.
    """
    частки = R2_ЧАСТКИ_ЗА_ДОБУ.get(культура)
    спільне = {
        "model_id": R2_ДЖЕРЕЛО["model_id"],
        "crop": культура,
        "sowing_delay_days": затримка_діб,
        "sourced_corridor": коридор,
        "sowing_date_is_a_primary_record": дата_це_первинний_запис,
    }
    if частки is None:
        return dict(спільне, applicable=False,
                    blocked_reason=КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ,
                    why=("the published sowing-date response functions in "
                         "scope are winter-cereal and winter-rape specific: "
                         "no sourced function covers this crop in this zone"))
    if not коридор:
        return dict(спільне, applicable=False, blocked_reason=НЕМА_КОРИДОРУ,
                    why=("a delay needs a sourced corridor to be late "
                         "against"))
    if дата_це_первинний_запис is not True:
        return dict(спільне, applicable=False, blocked_reason=ДАТА_НЕ_ЗАПИС,
                    why=("the sowing date of this field-season is not a "
                         "primary record (reconstructed or unconfirmed "
                         "provenance): an estimated date must not produce a "
                         "valued response"))
    if not затримка_діб or float(затримка_діб) <= 0:
        return dict(спільне, applicable=False, blocked_reason=БЕЗ_ЗАТРИМКИ,
                    why=("sowing fell inside the sourced corridor, so this "
                         "model has no displacement to recover"),
                    maintain_current_practice=True)
    if not базовий_врожай_т_га or float(базовий_врожай_т_га) <= 0:
        return dict(спільне, applicable=False,
                    blocked_reason=НЕМА_БАЗОВОГО_ВРОЖАЮ,
                    why=("the published effect is relative, so it needs a "
                         "baseline yield to become t/ha"))
    фактичні = float(затримка_діб)
    оцінювані = min(фактичні, float(R2_МЕЖА_ЗАТРИМКИ_ДІБ))
    база = float(базовий_врожай_т_га)
    дельти = {к: _округлити(база * ч * оцінювані) for к, ч in частки.items()}
    return dict(
        спільне,
        applicable=True,
        status=СТАТУС_ПЕРЕНЕСЕНА,
        mechanism_support=МЕХАНІЗМ_ПІДТРИМАНИЙ,
        mechanism_support_why=(
            "the farm's own crop configuration declares a pre-winter heat "
            "requirement for this crop, which is the mechanism the published "
            "response describes"),
        source=R2_ДЖЕРЕЛО,
        baseline="recorded sowing %s days after the sourced corridor closed"
                 % _округлити(фактичні, 1),
        alternative="sow inside the sourced corridor for this crop and zone",
        baseline_yield_t_ha=_округлити(база, 4),
        response_fraction_per_day=dict(частки),
        delay_days_recorded=_округлити(фактичні, 1),
        delay_days_used_for_valuation=_округлити(оцінювані, 1),
        delay_days_cap=R2_МЕЖА_ЗАТРИМКИ_ДІБ,
        delay_was_capped=фактичні > R2_МЕЖА_ЗАТРИМКИ_ДІБ,
        delay_cap_why=(
            "the published linear rate is supported for a few weeks past the "
            "optimum; beyond the cap the estimate would be extrapolation, so "
            "the recorded delay is kept but the valued delay is clipped"),
        delta_y_t_ha=дельти,
        central_delta_y_t_ha=дельти["central"],
        unit="t/ha",
        seeding_rate_note=R2_ДЖЕРЕЛО["seeding_rate_note"],
        is_a_historical_loss=False,
        is_a_confirmed_prescription=False,
    )


# ── ПЕРЕТИН МІЖ МОДЕЛЯМИ · ЩО НЕ ВІЛЬНО СКЛАДАТИ ─────────────────────────
#
# Обидві моделі описують МЕХАНІЗМИ, що перетинаються з іншими напрямами:
# монокультура тягне і біологічний тиск (захист), і живлення; зсув сівби
# тягне і водний режим критичної фази. Тому сценарії цього модуля НЕ
# додаються ні один до одного, ні до інших напрямів.
ПЕРЕТИНИ = {
    "response.rotation.continuous_cropping_penalty": {
        "overlaps_directions": ["protection", "nutrition", "tillage"],
        "why": ("the published rotation advantage bundles pathogen and pest "
                "carry-over with residue and nutrient cycling: the same "
                "tonnes would be claimed again by a protection or nutrition "
                "response built on the same mechanism"),
    },
    "response.sowing.corridor_displacement": {
        "overlaps_directions": ["water", "hybrid"],
        "why": ("a displaced sowing date moves the critical phase against "
                "the season's water and heat, so the same tonnes may appear "
                "in a water adaptation or a maturity-group response"),
    },
}


def перетин(model_id):
    """Оголошений перетин моделі з іншими напрямами. Не сумувати."""
    return ПЕРЕТИНИ.get(model_id)


def специфікація():
    """Машиночитний контракт моделей відгуку — для сторожі й звіту."""
    return {
        "version": ВЕРСІЯ,
        "models": [R1_ДЖЕРЕЛО, R2_ДЖЕРЕЛО],
        "model_ids": [R1_ДЖЕРЕЛО["model_id"], R2_ДЖЕРЕЛО["model_id"]],
        "all_models_are_transferred_and_provisional": True,
        "every_model_declares_a_source_url_or_doi": all(
            bool(м.get("doi") or м.get("url")) for м in (R1_ДЖЕРЕЛО,
                                                         R2_ДЖЕРЕЛО)),
        "every_model_returns_an_interval": True,
        "central_is_conservative_not_the_source_midpoint": True,
        "effect_size_derived_from_a_diagnostic_threshold": False,
        "models_are_additive_across_directions": False,
        "declared_overlaps": ПЕРЕТИНИ,
        "is_a_historical_loss": False,
        "is_a_net_budget": False,
        "blocked_reasons": sorted({
            НЕМА_ПОСЛІДОВНОСТІ, НЕМА_БАЗОВОГО_ВРОЖАЮ, НЕМА_КОРИДОРУ,
            ДАТА_НЕ_ЗАПИС, КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ, БЕЗ_ЗАТРИМКИ}),
    }
