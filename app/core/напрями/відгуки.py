# -*- coding: utf-8 -*-
"""Моделі відгуку на дію · ПЕРЕНЕСЕНІ, з названим джерелом і межами.

ЩО ЦЕ ТАКЕ. Тут живуть функції відгуку «зміна управління → ΔY», кожна з
власним опублікованим джерелом, базовою лінією, альтернативою, воротами
застосовності та інтервалом чутливості. Це МАЙБУТНІЙ відгук на дію, а не
історична втрата: історія лишається в P2 і в канонічному леджері, і цей
модуль її не торкається.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Нової онтології причин. Другої формули еталона.
Коефіцієнтів, виведених із діагностичного порога. Чистого прибутку.
Вартості операції. Сум кількох напрямів.

── ОДИН ESTIMAND НА ОДИН ІНТЕРВАЛ ───────────────────────────────────────

РЕГРЕСІЯ, ЯКУ ТУТ ВИПРАВЛЕНО. Перша редакція змішувала ДВА різні
метааналізи в один «польовий діапазон»: нижню межу 95 % ДІ зведеного
середнього з одного дослідження і підгрупу високоврожайних середовищ
із ІНШОГО, яке міряло взагалі інший контраст — бобовий попередник проти
небобового. Так робити не можна. Кожен інтервал тут походить із ОДНОГО
дослідження й ОДНОГО контрасту, і кожна його межа названа.

ЗВЕДЕНИЙ ДІ — НЕ ПРОГНОЗ НА ОДНЕ ПОЛЕ. Довірчий інтервал описує, де
лежить СЕРЕДНЄ по сукупності дослідів, а не де ляже врожай цього поля
наступного сезону. Тому інтервали тут називаються `scenario_sensitivity`,
а не «ймовірність 95 %», і жоден із них не подається як прогноз.

КЛАС ВІДГУКУ КАЖЕ, НАСКІЛЬКИ ДОСЛІД ПІДХОДИТЬ ЦЬОМУ ПОЛЮ. Він їде в
payload, щоб екран ніколи не показав пошукову оцінку як підтверджений
господарський оптимум.
"""

ВЕРСІЯ = "screen03-response-models/1.1.0"

# Статус кожної моделі цього модуля. Жодна з них не є місцевим дослідом.
СТАТУС_ПЕРЕНЕСЕНА = "TRANSFERRED_PROVISIONAL"

# ── КЛАС ВІДГУКУ · відповідність опублікованого контрасту цьому полю ─────
КЛАС_СУМІСНИЙ = "SOURCE_COMPATIBLE"
КЛАС_ІНШИЙ_РЕГІОН = "CROSS_REGION_TRANSFER"
КЛАС_ПОШУКОВИЙ = "CROSS_CROP_OR_POOLED_EXPLORATORY"
КЛАСИ = (КЛАС_СУМІСНИЙ, КЛАС_ІНШИЙ_РЕГІОН, КЛАС_ПОШУКОВИЙ)
# Жоден клас не робить сценарій готовим до виконання: це орієнтир для
# рішення, а не підтверджена господарська рекомендація.
КЛАС_ЧОМУ = {
    КЛАС_СУМІСНИЙ: ("the published CONTRAST matches this crop and this kind "
                    "of system. It does NOT mean the magnitude is validated "
                    "locally: the effect size is still transferred and the "
                    "study's own stratum, nitrogen and diversity conditions "
                    "are not verified on these fields"),
    КЛАС_ІНШИЙ_РЕГІОН: ("the published contrast is the same crop but another "
                        "region or cropping system: the mechanism carries, "
                        "the magnitude is only indicative"),
    КЛАС_ПОШУКОВИЙ: ("the published contrast is another crop or a pooled "
                     "mean across sequences: this is an exploratory "
                     "sensitivity probe, not a supported response"),
}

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
АЗОТ_ГАСИТЬ_ЕФЕКТ = "NITROGEN_RATE_ABOVE_THE_PUBLISHED_NULL_THRESHOLD"


def _округлити(x, знаків=6):
    return None if x is None else round(float(x), знаків)


# ── R1 · ДВА РІЗНІ ДОСЛІДЖЕННЯ, ДВА РІЗНІ КОНТРАСТИ ─────────────────────
#
# Їх НЕ можна зливати в один діапазон: вони міряли різне.

# A · Бобовий попередник проти небобового.
R1_БОБОВИЙ = {
    "model_id": "response.rotation.legume_break_crop",
    "title": ("Global systematic review with meta-analysis reveals yield "
              "advantage of legume-based rotations and its drivers"),
    "authors": "Zhao, Chen, Beillouin, Lambers, Yang, Smith, Zeng, "
               "Olesen, Zang",
    "publication": "Nature Communications 13:4926",
    "year": 2022,
    "doi": "10.1038/s41467-022-32464-0",
    "url": "https://doi.org/10.1038/s41467-022-32464-0",
    "design": ("global systematic review with meta-analysis · 11768 paired "
               "yield observations from 462 field experiments in 53 "
               "countries, 1959-2020"),
    "measured_contrast": ("main crop after a LEGUME pre-crop versus the same "
                          "main crop after a NON-LEGUME pre-crop"),
    "response_variable": "main crop yield",
    "reported_quantities": {
        "overall_mean": 0.204,
        "overall_median": 0.102,
        "low_yielding_environments": 0.32,
        "high_yielding_environments": 0.07,
        "maize_specific": 0.289,
        "rapeseed_not_significant": 0.039,
    },
    "nitrogen_relation": ("the advantage declines by about 7% per additional "
                          "50 kg N/ha and becomes null above roughly "
                          "236 kg N/ha regardless of crop diversity"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the contrast is management (which pre-crop), not climate, and the "
        "farm journal records both the repeated crop and the legumes the "
        "farm actually grows, so the alternative is a sequence this farm "
        "can really execute"),
    "transferability_limits": (
        "cereals are 91% of the main crops in the synthesis; no "
        "Zhytomyr-region site is included; the farm's nitrogen rates sit in "
        "the stratum where the published advantage is smallest"),
}
# Культури, для яких ЦЕЙ метааналіз показує значущий ефект.
R1_БОБОВИЙ_ПІДТРИМАНІ = ("Пшениця озима", "Жито озиме", "Кукурудза на зерно")
# Культури, для яких ТОЙ САМИЙ метааналіз показує НЕЗНАЧУЩИЙ ефект.
# Це не «немає даних» — це прямий результат дослідження, і він забороняє
# нараховувати бобовий виграш цим культурам.
R1_БОБОВИЙ_НЕЗНАЧУЩІ = {"Ріпак озимий": 0.039}
# Самі бобові: «головна культура після бобового» — не про них.
R1_БОБОВІ = ("Соя", "Горох")
# Норма азоту, вище за яку дослідження оголошує ефект нульовим.
R1_АЗОТ_НУЛЬ_КГ_ГА = 236.0
# Межі чутливості · КОЖНА з них — названа величина цього дослідження.
R1_БОБОВИЙ_ЧАСТКИ = {"low": 0.07, "central": 0.07, "high": 0.204}
R1_БОБОВИЙ_ПІДСТАВИ = {
    "low": "high-yielding environment stratum (7%)",
    # РЕГРЕСІЯ. Тут стояло «страт, у який це удобрюване товарне
    # господарство попадає». Такого доказу немає: дослідження визначає
    # страти власним порогом урожайності, і ми цього порога на полях не
    # міряли тим самим визначенням. 7 % лишаються — але як ПРИПУЩЕННЯ
    # чутливості, а не як встановлена належність до категорії.
    "central": ("high-yielding environment stratum (7%) used as a "
                "CONDITIONAL SENSITIVITY ASSUMPTION for a fertilised "
                "commercial system, not as verified stratum membership"),
    "high": "overall mean across all environments (20.4%)",
    "not_applied": ("the low-yielding environment stratum (32%) is reported "
                    "by the same study; it is not applied here, and that is "
                    "an assumption too, not a measurement"),
    "low_equals_central_why": (
        "the conservative end of the assumed stratum is used as both the low "
        "and the central value: nothing measured on these fields places them "
        "in either stratum by the study's own definition"),
    "stratum_membership_verified": False,
    "stratum_membership_why": (
        "the synthesis separates low- and high-yielding environments by its "
        "own yield criterion and also reports dependence on nitrogen rate "
        "and on the crop diversity of the system; none of those three is "
        "measured here under the same definition, so the chosen stratum is "
        "declared as an assumption and the range spans to the overall mean"),
}

# B · Ротація проти безперервної монокультури.
R1_МОНОКУЛЬТУРА = {
    "model_id": "response.rotation.break_continuous_monoculture",
    "title": ("Crop rotations synergize yield, nutrition, and revenue: "
              "a meta-analysis"),
    "authors": "Mudare, Jing, Makowski, He, Liang",
    "publication": "Nature Communications",
    "year": 2025,
    "doi": "10.1038/s41467-025-64567-9",
    "url": "https://doi.org/10.1038/s41467-025-64567-9",
    "design": ("global meta-analysis of 3663 paired field observations from "
               "738 experiments"),
    "measured_contrast": "crop rotation versus continuous monoculture",
    "response_variable": "yield of the subsequent crop",
    "reported_quantities": {
        "pooled_mean": 0.20,
        "pooled_ci_low": 0.16,
        "pooled_ci_high": 0.24,
    },
    "estimand": ("a POOLED MEAN across many crop sequences; the study itself "
                 "reports variation by actual sequence, crop pairs whose "
                 "response is not significant, and whole-rotation system "
                 "trade-offs"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the contrast is sequence, not climate, and the mechanisms named - "
        "host-specific pathogen and pest carry-over, residue and nutrient "
        "cycling - are the mechanisms the journal records as a crop "
        "following itself"),
    "transferability_limits": (
        "the pooled mean hides sequence-specific variation, so it must not "
        "be presented as this field's response; no crop-pair estimate for "
        "this particular sequence is extracted here"),
}
# ── G2 · ЗВЕДЕНИЙ ДІ — НЕ МІНІМУМ ЦЬОГО ПОЛЯ ─────────────────────────────
#
# РЕГРЕСІЯ, ЯКУ ТУТ ВИПРАВЛЕНО. Нижньою межею чутливості стояли 16 % —
# нижня межа 95 % ДІ ЗВЕДЕНОГО СЕРЕДНЬОГО. Довірчий інтервал каже, де
# лежить середнє по 738 дослідах, а НЕ яким буде найгірший результат на
# одному полі. Подане як «мінімум», це означало б: «навіть у найгіршому
# разі розрив монокультури дасть +16 %». Саме дослідження такого не
# каже — воно прямо повідомляє пари культур, для яких відгук
# НЕЗНАЧУЩИЙ, тобто нуль входить у реальні можливі наслідки.
#
# ЩО ЗРОБЛЕНО. Опублікований ДІ лишається — як ОПУБЛІКОВАНИЙ ЯКІР, під
# своєю назвою, у метаданих моделі. А чутливість РІШЕННЯ для
# некаліброваної пари культур починається з нуля: «ефекту може не бути».
# Центр (зведене середнє) не змінюється, тому вже показані провізорні
# гривні не зникають — зникає лише фальшива нижня гарантія.
R1_МОНО_ОПУБЛІКОВАНИЙ_ДІ = {"pooled_mean": 0.20, "ci_low": 0.16,
                            "ci_high": 0.24,
                            "what_it_describes": ("where the MEAN of the "
                                                  "studied population lies"),
                            "what_it_does_not_describe": (
                                "the range of outcomes for one field-season")}
R1_МОНО_ЧАСТКИ = {"low": 0.0, "central": 0.20, "high": 0.24}
R1_МОНО_ПІДСТАВИ = {
    "low": ("NO POSITIVE EFFECT (0%). The same meta-analysis reports crop "
            "pairs whose rotation response is not statistically "
            "significant, and this crop pair is not calibrated on these "
            "fields: zero is therefore a valid lower sensitivity, and the "
            "pooled CI's 16% is NOT a floor for one field"),
    "central": ("pooled mean point estimate (20%) · a published global "
                "anchor, used to scale the scenario, not a prediction for "
                "this field"),
    "high": ("upper bound of the 95% CI of the POOLED MEAN (24%) · an "
             "exploration and comparison bound against the published "
             "population, NOT a credible upper bound for this field"),
    "lower_bound_is_the_published_ci_low": False,
    "zero_is_inside_the_decision_sensitivity": True,
    "published_pooled_ci": R1_МОНО_ОПУБЛІКОВАНИЙ_ДІ,
    "published_ci_is_separate_from_the_decision_sensitivity": True,
    "warning": ("the published interval bounds the pooled MEAN; the "
                "sensitivity shown for the decision deliberately includes "
                "no-effect, because this crop pair is uncalibrated here"),
}


def _чутливість(частки, база, підстави, джерело):
    """Інтервал чутливості сценарію · не статистичний прогноз."""
    return {
        "response_fractions": dict(частки),
        "delta_y_t_ha": {к: _округлити(база * ч) for к, ч in частки.items()},
        "sensitivity_basis": dict(підстави),
        "sensitivity_is_a_statistical_prediction_interval": False,
        "sensitivity_is_a_scenario_range": True,
        "all_bounds_come_from_one_study": джерело["doi"],
    }


def ротація_відгук(культура, поспіль, базовий_врожай_т_га, норма_n=None,
                   інтервал_повернення=None, бобові_в_ротації=(),
                   сезон_базового_врожаю=None):
    """ΔY від розриву монокультури · КОНТРАСТ ОБИРАЄТЬСЯ ЗА КУЛЬТУРОЮ.

    ВОРОТА. Модель спрацьовує ЛИШЕ коли журнал каже, що культура йде сама
    за собою. Скорочений інтервал повернення без повтору сюда НЕ входить:
    опубліковані контрасти міряли монокультуру й попередника, а не
    скорочений інтервал, і множити кожен флаг ротації в окрему втрату
    заборонено.

    ЯКИЙ ДОСЛІД ЗАСТОСОВУЄТЬСЯ:

    * культура, для якої Zhao 2022 показує значущий ефект бобового
      попередника, І господарство справді вирощує бобові → бобовий
      контраст, клас `SOURCE_COMPATIBLE`;
    * культура, для якої той самий метааналіз дає НЕЗНАЧУЩИЙ ефект
      (ріпак) → бобовий контраст ЗАБОРОНЕНО, лишається зведений,
      клас `EXPLORATORY`;
    * сама бобова культура після себе → «після бобового» не про неї;
    * усе інше → зведений контраст монокультури, клас `EXPLORATORY`.
    """
    спільне = {
        "crop": культура,
        "consecutive_years_of_this_crop": поспіль,
        "recorded_return_interval_years": інтервал_повернення,
        "legumes_in_the_recorded_rotation": list(бобові_в_ротації or ()),
        "nitrogen_rate_kg_ha": норма_n,
    }
    if not поспіль or int(поспіль) < 2:
        return dict(спільне, applicable=False,
                    model_id=R1_МОНОКУЛЬТУРА["model_id"],
                    blocked_reason=НЕМА_ПОСЛІДОВНОСТІ,
                    why=("this crop does not follow itself on this field in "
                         "the recorded sequence: the published contrasts are "
                         "rotation versus continuous monoculture and legume "
                         "versus non-legume pre-crop, and a shortened return "
                         "interval alone is neither"))
    if not базовий_врожай_т_га or float(базовий_врожай_т_га) <= 0:
        return dict(спільне, applicable=False,
                    model_id=R1_МОНОКУЛЬТУРА["model_id"],
                    blocked_reason=НЕМА_БАЗОВОГО_ВРОЖАЮ,
                    why=("both published effects are relative, so they need "
                         "a baseline yield for this field-season to become "
                         "t/ha"))
    база = float(базовий_врожай_т_га)
    бобові = [б for б in (бобові_в_ротації or ()) if б]

    # ── вибір контрасту ──────────────────────────────────────────────────
    if культура in R1_БОБОВИЙ_НЕЗНАЧУЩІ:
        джерело, частки, підстави, клас = (
            R1_МОНОКУЛЬТУРА, R1_МОНО_ЧАСТКИ, R1_МОНО_ПІДСТАВИ,
            КЛАС_ПОШУКОВИЙ)
        чому_контраст = (
            "the legume pre-crop meta-analysis reports a NON-SIGNIFICANT "
            "effect for this crop (%.1f%%), so its legume advantage must not "
            "be applied here; only the pooled monoculture contrast remains, "
            "and it is exploratory"
            % (R1_БОБОВИЙ_НЕЗНАЧУЩІ[культура] * 100))
        бобовий_застосовано = False
    elif культура in R1_БОБОВІ:
        джерело, частки, підстави, клас = (
            R1_МОНОКУЛЬТУРА, R1_МОНО_ЧАСТКИ, R1_МОНО_ПІДСТАВИ,
            КЛАС_ПОШУКОВИЙ)
        чому_контраст = (
            "this crop is itself a legume, so 'main crop after a legume "
            "pre-crop' is not the contrast that applies; only the pooled "
            "monoculture contrast remains, and it is exploratory")
        бобовий_застосовано = False
    elif культура in R1_БОБОВИЙ_ПІДТРИМАНІ and бобові:
        if норма_n is not None and float(норма_n) >= R1_АЗОТ_НУЛЬ_КГ_ГА:
            return dict(спільне, applicable=False,
                        model_id=R1_БОБОВИЙ["model_id"],
                        blocked_reason=АЗОТ_ГАСИТЬ_ЕФЕКТ,
                        why=("the legume pre-crop meta-analysis reports the "
                             "advantage becoming null above about "
                             "%.0f kg N/ha, and this field-season is at or "
                             "above that rate: no response is claimed"
                             % R1_АЗОТ_НУЛЬ_КГ_ГА))
        джерело, частки, підстави, клас = (
            R1_БОБОВИЙ, R1_БОБОВИЙ_ЧАСТКИ, R1_БОБОВИЙ_ПІДСТАВИ,
            КЛАС_СУМІСНИЙ)
        чому_контраст = (
            "this crop is one the legume pre-crop meta-analysis reports a "
            "significant effect for, and the farm's own recorded rotation "
            "contains a legume (%s), so the alternative is executable here"
            % ", ".join(sorted(set(бобові))))
        бобовий_застосовано = True
    else:
        джерело, частки, підстави, клас = (
            R1_МОНОКУЛЬТУРА, R1_МОНО_ЧАСТКИ, R1_МОНО_ПІДСТАВИ,
            КЛАС_ПОШУКОВИЙ)
        чому_контраст = (
            "no legume is recorded in this farm's rotation for this crop, or "
            "the crop is outside the legume meta-analysis scope: only the "
            "pooled monoculture contrast remains, and it is exploratory")
        бобовий_застосовано = False

    чутл = _чутливість(частки, база, підстави, джерело)
    альтернатива = ("precede this crop with a legume break crop (%s)"
                    % ", ".join(sorted(set(бобові))) if бобовий_застосовано
                    else "break the monoculture with a non-host break crop")
    return dict(
        спільне,
        applicable=True,
        model_id=джерело["model_id"],
        status=СТАТУС_ПЕРЕНЕСЕНА,
        response_class=клас,
        response_class_why=КЛАС_ЧОМУ[клас],
        is_execution_ready=False,
        contrast_choice_why=чому_контраст,
        legume_contrast_applied=бобовий_застосовано,
        # ПЕРЕЛІКИ КУЛЬТУР ТУТ НЕ ЇДУТЬ. Статична область застосування
        # моделі живе в `специфікація()`, а не в payload кожного
        # поле-сезону: інакше назва культури ІНШОГО господарства
        # потрапляла б у payload цього й сторожа ізоляції читала б це
        # як перетік даних.
        mechanism_support=МЕХАНІЗМ_ПІДТРИМАНИЙ,
        mechanism_support_why=(
            "the farm journal records this crop following itself on this "
            "field, which is the management situation both syntheses "
            "describe"),
        source=джерело,
        baseline=("recorded sequence: this crop follows itself for %s "
                  "consecutive seasons" % поспіль),
        alternative=альтернатива,
        # ── P1-G · БАЗА Є ЗВОРОТНОЮ ПРОЄКЦІЄЮ, НЕ ПРОГНОЗОМ ─────────────
        baseline_yield_t_ha=_округлити(база, 4),
        baseline_basis="RETROSPECTIVE_YIELD_PROXY",
        baseline_provenance=("observed yield of the completed season %s on "
                             "this field" % (сезон_базового_врожаю
                                             if сезон_базового_врожаю
                                             is not None else "(unstated)")),
        baseline_is_an_expected_yield_forecast=False,
        baseline_why=("the next return of this crop will meet a different "
                      "season, a different predecessor and a different "
                      "yield potential: the observed yield is a proxy scale "
                      "for the relative effect, not a forecast"),
        multi_year_crop_mix_tradeoff=(
            "lengthening the interval changes the whole rotation, not one "
            "field-season: the published syntheses report whole-system "
            "trade-offs, and the market mix of the displaced crop is not "
            "valued here"),
        central_delta_y_t_ha=чутл["delta_y_t_ha"]["central"],
        unit="t/ha",
        nitrogen_null_threshold_kg_ha=R1_АЗОТ_НУЛЬ_КГ_ГА,
        nitrogen_relation=джерело.get("nitrogen_relation"),
        is_a_historical_loss=False,
        is_a_confirmed_prescription=False,
        **чутл)


# ── R2 · ЗСУВ СІВБИ ЗА МЕЖУ ДЖЕРЕЛЬНОГО КОРИДОРУ ─────────────────────────
#
# ЩО МІРЯЛИ. Відгук озимої пшениці на затримку сівби: врожай падає
# приблизно на 1 % за кожну добу затримки проти оптимальної дати.
#
# ЧОМУ ЦЕ ПЕРЕНОСИТЬСЯ. Механізм — недобрана осіння вегетація до входу в
# зиму. Саме цей механізм у господарства має ВЛАСНУ опору: конфігурація
# агронома вже несе `потреба_тепла_до_зими_C` (300 °C пшениця, 500 °C
# ріпак) і зональний коридор сівби з регіональних рекомендацій. Місцеві
# дані підтверджують не РОЗМІР, а МЕХАНІЗМ.
R2_ПШЕНИЦЯ = {
    "model_id": "response.sowing.corridor_displacement.winter_wheat",
    "title": ("Yield penalty due to delayed sowing of winter wheat and the "
              "mitigatory role of increased seeding rate"),
    "authors": "Shah, Coulter, Ye, Wu",
    "publication": "European Journal of Agronomy",
    "year": 2020,
    "doi": "10.1016/j.eja.2020.126120",
    "url": "https://doi.org/10.1016/j.eja.2020.126120",
    "design": ("four-season winter wheat sowing-date field experiment in a "
               "winter wheat-maize DOUBLE-CROPPING system"),
    "measured_contrast": "delayed sowing versus the optimal sowing date",
    "response_variable": "grain yield",
    "reported_quantities": {"loss_per_day_of_delay": 0.01},
    # ЗНАМЕННИК ВІДСОТКА. Публікації рахують втрату ВІДНОСНО врожаю
    # оптимального (ранішого) строку, а не відносно того, що вийшло при
    # запізненій сівбі. Тому відновлення не дорівнює `факт × p × d`.
    "relative_to": "the yield of the optimal (earlier) sowing date",
    "corroboration": ("an independent multi-season field study reported "
                      "0.97% per day of deviation from the normal sowing "
                      "date"),
    "seeding_rate_note": (
        "a raised seeding rate offset a one-week delay and only partly "
        "offset two weeks; beyond two weeks it did not compensate"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the mechanism is lost autumn vegetative development before winter, "
        "and the farm's own agronomist configuration already declares the "
        "pre-winter heat requirement for this crop"),
    "transferability_limits": (
        "the experiment is a winter wheat-maize double-cropping system, not "
        "a Zhytomyr rainfed regional response function: the magnitude is "
        "indicative, not a local calibration"),
}
R2_РІПАК = {
    "model_id": "response.sowing.corridor_displacement.winter_rape",
    "title": ("Quantification of loss in oilseed rape yield caused by "
              "delayed sowing date in a Mediterranean environment"),
    "authors": "Rodrigues, Afonso, Tipewa, Almeida, Arrobas",
    "publication": "Archives of Agronomy and Soil Science",
    "year": 2019,
    "doi": "10.1080/03650340.2019.1572119",
    "url": "https://doi.org/10.1080/03650340.2019.1572119",
    "design": "sowing-date series at a single Mediterranean site",
    "measured_contrast": "delayed sowing versus early September sowing",
    "response_variable": "seed yield",
    "reported_quantities": {
        "loss_per_day_of_delay": 0.015,
        "loss_per_week_of_delay": 0.107,
        # Той самий дослід дає й АБСОЛЮТНИЙ нахил площадки.
        "absolute_site_slope_kg_ha_per_day": 68.9,
        "absolute_site_slope_kg_ha_per_week": 482.3,
        "seed_yield_range_first_september_sowing_t_ha": [3.4, 6.2],
        "seed_yield_range_last_november_sowing_t_ha": [0.3, 1.0],
    },
    "relative_to": ("the yield of the earliest (early September) sowing "
                    "date; the site also reports the loss as an absolute "
                    "slope of 68.9 kg/ha per day"),
    "supports_a_causal_response": True,
    "why_transferable": (
        "the same autumn-development mechanism applies, and the farm's "
        "configuration declares a 500 C pre-winter heat requirement for "
        "this crop"),
    "transferability_limits": (
        "a single Mediterranean site: winter kill and autumn thermal time "
        "differ from the Zhytomyr forest-steppe, so the magnitude is only "
        "indicative"),
}
R2_ЖИТО = {
    "model_id": "response.sowing.corridor_displacement.winter_rye.exploratory",
    "title": ("no rye-specific sowing-DATE response function was found; the "
              "nearest rye evidence is a seeding-DENSITY study"),
    "nearest_rye_evidence": {
        "title": ("Impact of highly varying seeding densities on grain yield "
                  "and yield stability of winter rye cultivars"),
        "authors": "Macholdt, Honermeier",
        "publication": "Archives of Agronomy and Soil Science",
        "year": 2017,
        "doi": "10.1080/03650340.2017.1319048",
        "url": "https://doi.org/10.1080/03650340.2017.1319048",
        "design": "three-year winter rye trial on sandy soil",
        "what_it_actually_reports": (
            "strong cultivar x density x weather interaction, and IMPROVED "
            "yield stability with a two-week sowing delay"),
        "why_it_does_not_support_a_rye_penalty": (
            "it points the opposite way from a simple per-day penalty, so it "
            "is recorded here as counter-evidence rather than as support"),
    },
    "borrowed_from": R2_ПШЕНИЦЯ["doi"],
    "relative_to": ("inherited from the winter wheat source: the yield of "
                    "the optimal (earlier) sowing date"),
    "supports_a_causal_response": False,
    "why_transferable": (
        "winter rye shares the autumn-development mechanism and the farm "
        "declares the same 300 C pre-winter requirement as for wheat, but no "
        "rye-specific published rate exists"),
    "transferability_limits": (
        "the rate is BORROWED from winter wheat and the nearest rye study "
        "reports better stability with delay: this is a cross-crop "
        "exploratory probe, never a source-compatible result"),
}

# Частка врожаю за добу затримки, і КЛАС кожної культури окремо.
R2_КУЛЬТУРИ = {
    "Пшениця озима": {
        "source": R2_ПШЕНИЦЯ, "class": КЛАС_ІНШИЙ_РЕГІОН,
        "fractions": {"low": 0.005, "central": 0.010, "high": 0.015},
        "basis": {
            "low": "half the published rate, as a conservative probe",
            "central": ("the published ~1%/day, corroborated independently "
                        "at 0.97%/day"),
            "high": "one and a half times the published rate",
            "warning": ("the band is an operational sensitivity around one "
                        "published rate, NOT a confidence interval")},
    },
    "Ріпак озимий": {
        "source": R2_РІПАК, "class": КЛАС_ІНШИЙ_РЕГІОН,
        "fractions": {"low": 0.008, "central": 0.015, "high": 0.020},
        "basis": {
            "low": "about half the published Mediterranean rate",
            "central": "the published ~1.5%/day at a single Mediterranean site",
            "high": "a third above the published rate",
            "warning": ("single-site evidence from another climate: the band "
                        "is a sensitivity probe, not a confidence interval")},
    },
    "Жито озиме": {
        "source": R2_ЖИТО, "class": КЛАС_ПОШУКОВИЙ,
        "fractions": {"low": 0.0, "central": 0.005, "high": 0.010},
        "basis": {
            "low": ("zero: the nearest rye study reports IMPROVED yield "
                    "stability with a two-week delay"),
            "central": ("half the winter wheat rate, as a deliberately "
                        "damped cross-crop probe"),
            "high": "the winter wheat rate, borrowed unchanged",
            "warning": ("no rye-specific sowing-date function exists; this "
                        "whole range is exploratory and the lower bound is "
                        "zero on purpose")},
    },
}
# Межа, за якою лінійність джерела більше не доведена. ЦЕ ОПЕРАЦІЙНЕ
# ДОПУЩЕННЯ, а не встановлена біологічна межа: жодне з джерел не
# оголошувало лінійність до 21-ї доби й не далі.
R2_МЕЖА_ЗАТРИМКИ_ДІБ = 21
R2_МЕЖА_ЧОМУ = {
    "kind": "OPERATIONAL_ASSUMPTION",
    "is_an_established_biological_limit": False,
    "why": ("the published studies describe the loss over a few weeks past "
            "the optimum and report that a raised seeding rate stops "
            "compensating after about two weeks; the cap is set just beyond "
            "that as an operational guard against extrapolation, and it is "
            "an assumption of this implementation, not a finding"),
}

# ── ЗНАМЕННИК · ЩО САМЕ МНОЖИТЬСЯ НА ВІДСОТОК ────────────────────────────
#
# РЕГРЕСІЯ, ЯКУ ТУТ ВИПРАВЛЕНО. Перша редакція рахувала
# `ΔY = факт × p × d`, тобто брала відсоток від урожаю ЗАПІЗНЕНОГО
# сезону. Джерела рахують втрату відносно врожаю ОПТИМАЛЬНОГО строку.
# Якщо модель джерела записати як
#
#     факт = оптимум × (1 − p·d),
#
# то відновлення, яке обіцяє повернення сівби в коридор, дорівнює
#
#     ΔY = оптимум − факт = факт × p·d / (1 − p·d),
#
# і це БІЛЬШЕ за `факт × p·d`. Стара формула лишається в payload як
# свідомо консервативна зворотна проєкція, а не як «відновлена
# дослідна втрата».
#
# ГРАНИЦЯ ІНВЕРСІЇ. При p·d, що наближається до 1, оптимум прямує в
# безмежність. Тому інверсія дозволена лише до оголошеної межі; за нею
# число не показується, а причина називається.
R2_МЕЖА_ІНВЕРСІЇ = 0.5
R2_ЗНАМЕННИК = {
    "published_percentages_are_relative_to": (
        "the yield of the optimal (earlier) sowing date, NOT to the yield "
        "actually obtained in the delayed season"),
    "recovery_formula": "delta_y = actual * (p*d) / (1 - p*d)",
    "conservative_proxy_formula": "delta_y_proxy = actual * p * d",
    "proxy_is_the_recovered_experimental_loss": False,
    "proxy_why": ("multiplying the DELAYED yield by the published fraction "
                  "understates the recovery, because the published fraction "
                  "belongs to the larger optimum-sown yield; it is kept as a "
                  "deliberately conservative retrospective proxy"),
    "inversion_limit_p_times_d": R2_МЕЖА_ІНВЕРСІЇ,
    "inversion_limit_why": ("as p*d approaches 1 the implied optimum diverges; "
                            "beyond the declared limit the inversion would be "
                            "extrapolation, so no number is shown"),
}
ІНВЕРСІЯ_ПОЗА_МЕЖЕЮ = "SOWING_RECOVERY_INVERSION_OUTSIDE_THE_DECLARED_LIMIT"


def сівба_відгук(культура, затримка_діб, базовий_врожай_т_га,
                 дата_це_первинний_запис=None, коридор=None,
                 сезон_базового_врожаю=None):
    """ΔY від повернення сівби в джерельний коридор · перенесений відгук.

    ВОРОТА. Потрібні всі чотири: опублікована модель для ЦІЄЇ культури,
    джерельний коридор, затримка за межу коридору й дата з ПЕРВИННОГО
    запису. Оцінена (відновлена за аналогією) або виведена з погодного
    вікна дата числа не дає: інакше висновок підпирався б величиною,
    якої ніхто не міряв.
    """
    запис = R2_КУЛЬТУРИ.get(культура)
    спільне = {
        "crop": культура,
        "sowing_delay_days": затримка_діб,
        "sourced_corridor": коридор,
        "sowing_date_is_a_primary_record": дата_це_первинний_запис,
    }
    if запис is None:
        return dict(спільне, applicable=False,
                    model_id="response.sowing.corridor_displacement",
                    blocked_reason=КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ,
                    why=("the published sowing-date response functions in "
                         "scope are winter-crop specific: no sourced "
                         "function covers this crop in this zone"))
    джерело = запис["source"]
    if not коридор:
        return dict(спільне, applicable=False, model_id=джерело["model_id"],
                    blocked_reason=НЕМА_КОРИДОРУ,
                    why=("a delay needs a sourced corridor to be late "
                         "against"))
    if дата_це_первинний_запис is not True:
        return dict(спільне, applicable=False, model_id=джерело["model_id"],
                    blocked_reason=ДАТА_НЕ_ЗАПИС,
                    why=("the sowing date of this field-season is not a "
                         "primary record (reconstructed, derived from the "
                         "weather window, or of unconfirmed provenance): an "
                         "estimated date must not produce a valued response"))
    if not затримка_діб or float(затримка_діб) <= 0:
        return dict(спільне, applicable=False, model_id=джерело["model_id"],
                    blocked_reason=БЕЗ_ЗАТРИМКИ,
                    why=("sowing fell inside the sourced corridor, so this "
                         "model has no displacement to recover"),
                    maintain_current_practice=True)
    if not базовий_врожай_т_га or float(базовий_врожай_т_га) <= 0:
        return dict(спільне, applicable=False, model_id=джерело["model_id"],
                    blocked_reason=НЕМА_БАЗОВОГО_ВРОЖАЮ,
                    why=("the published effect is relative, so it needs a "
                         "baseline yield to become t/ha"))
    фактичні = float(затримка_діб)
    оцінювані = min(фактичні, float(R2_МЕЖА_ЗАТРИМКИ_ДІБ))
    база = float(базовий_врожай_т_га)
    частки = запис["fractions"]
    клас = запис["class"]
    # ВІДНОВЛЕННЯ ЗА ЗНАМЕННИКОМ ДЖЕРЕЛА, не від запізненого врожаю.
    дельти, проксі, поза_межею = {}, {}, []
    for к, ч in частки.items():
        доля = ч * оцінювані
        проксі[к] = _округлити(база * доля)
        if доля >= R2_МЕЖА_ІНВЕРСІЇ:
            дельти[к] = None
            поза_межею.append(к)
        else:
            дельти[к] = _округлити(база * доля / (1.0 - доля))
    if дельти.get("central") is None:
        return dict(спільне, applicable=False, model_id=джерело["model_id"],
                    blocked_reason=ІНВЕРСІЯ_ПОЗА_МЕЖЕЮ,
                    why=("the implied optimum-sown yield cannot be recovered "
                         "within the declared limit (p*d >= %s) for this "
                         "delay: no number is shown, and the recorded delay "
                         "is preserved" % R2_МЕЖА_ІНВЕРСІЇ),
                    delay_days_recorded=_округлити(фактичні, 1),
                    conservative_proxy_t_ha=проксі,
                    denominator=dict(R2_ЗНАМЕННИК))
    return dict(
        спільне,
        applicable=True,
        model_id=джерело["model_id"],
        status=СТАТУС_ПЕРЕНЕСЕНА,
        response_class=клас,
        response_class_why=КЛАС_ЧОМУ[клас],
        is_execution_ready=False,
        mechanism_support=МЕХАНІЗМ_ПІДТРИМАНИЙ,
        mechanism_support_why=(
            "the farm's own crop configuration declares a pre-winter heat "
            "requirement for this crop, which is the mechanism the published "
            "response describes"),
        source=джерело,
        baseline="recorded sowing %s days after the sourced corridor closed"
                 % _округлити(фактичні, 1),
        alternative="sow inside the sourced corridor for this crop and zone",
        # ── P1-G · БАЗА Є ЗВОРОТНОЮ ПРОЄКЦІЄЮ, НЕ ПРОГНОЗОМ ─────────────
        baseline_yield_t_ha=_округлити(база, 4),
        baseline_basis="RETROSPECTIVE_YIELD_PROXY",
        baseline_provenance=("observed yield of the completed season %s on "
                             "this field" % (сезон_базового_врожаю
                                             if сезон_базового_врожаю
                                             is not None else "(unstated)")),
        baseline_is_an_expected_yield_forecast=False,
        baseline_why=("the next sowing of this crop will meet a different "
                      "season and a different yield potential: the observed "
                      "yield is a proxy scale for the relative effect, not a "
                      "forecast"),
        response_fraction_per_day=dict(частки),
        sensitivity_basis=dict(запис["basis"]),
        sensitivity_is_a_statistical_prediction_interval=False,
        sensitivity_is_a_scenario_range=True,
        delay_days_recorded=_округлити(фактичні, 1),
        delay_days_used_for_valuation=_округлити(оцінювані, 1),
        delay_days_cap=R2_МЕЖА_ЗАТРИМКИ_ДІБ,
        delay_was_capped=фактичні > R2_МЕЖА_ЗАТРИМКИ_ДІБ,
        delay_cap=dict(R2_МЕЖА_ЧОМУ),
        delta_y_t_ha=дельти,
        central_delta_y_t_ha=дельти["central"],
        # ЗНАМЕННИК І КОНСЕРВАТИВНА ЗВОРОТНА ПРОЄКЦІЯ — поруч із числом.
        denominator=dict(R2_ЗНАМЕННИК),
        source_relative_to=джерело.get("relative_to"),
        conservative_proxy_t_ha=проксі,
        bounds_outside_the_inversion_limit=sorted(поза_межею),
        unit="t/ha",
        seeding_rate_note=джерело.get("seeding_rate_note"),
        corridor_confirmed_by_the_farm_chief_agronomist=bool(
            (коридор or {}).get("confirmed_by_the_farm_chief_agronomist")),
        corridor_status=(коридор or {}).get("status"),
        corridor_is_an_approved_farm_optimum=False,
        is_a_historical_loss=False,
        is_a_confirmed_prescription=False)


# ── ПЕРЕТИН МІЖ МОДЕЛЯМИ · ЩО НЕ ВІЛЬНО СКЛАДАТИ ─────────────────────────
#
# Обидві моделі описують МЕХАНІЗМИ, що перетинаються з іншими напрямами:
# монокультура тягне і біологічний тиск (захист), і живлення; зсув сівби
# тягне і водний режим критичної фази. Тому сценарії цього модуля НЕ
# додаються ні один до одного, ні до інших напрямів.
_РОТАЦІЯ_ПЕРЕТИН = {
    "overlaps_directions": ["protection", "nutrition", "tillage"],
    "why": ("the published rotation advantage bundles pathogen and pest "
            "carry-over with residue and nutrient cycling: the same tonnes "
            "would be claimed again by a protection or nutrition response "
            "built on the same mechanism"),
}
_СІВБА_ПЕРЕТИН = {
    "overlaps_directions": ["water", "hybrid"],
    "why": ("a displaced sowing date moves the critical phase against the "
            "season's water and heat, so the same tonnes may appear in a "
            "water adaptation or a maturity-group response"),
}
ПЕРЕТИНИ = {
    R1_БОБОВИЙ["model_id"]: _РОТАЦІЯ_ПЕРЕТИН,
    R1_МОНОКУЛЬТУРА["model_id"]: _РОТАЦІЯ_ПЕРЕТИН,
    R2_ПШЕНИЦЯ["model_id"]: _СІВБА_ПЕРЕТИН,
    R2_РІПАК["model_id"]: _СІВБА_ПЕРЕТИН,
    R2_ЖИТО["model_id"]: _СІВБА_ПЕРЕТИН,
}


def перетин(model_id):
    """Оголошений перетин моделі з іншими напрямами. Не сумувати."""
    return ПЕРЕТИНИ.get(model_id)


ДЖЕРЕЛА = (R1_БОБОВИЙ, R1_МОНОКУЛЬТУРА, R2_ПШЕНИЦЯ, R2_РІПАК, R2_ЖИТО)


def специфікація():
    """Машиночитний контракт моделей відгуку — для сторожі й звіту."""
    return {
        "version": ВЕРСІЯ,
        "models": list(ДЖЕРЕЛА),
        "model_ids": [м["model_id"] for м in ДЖЕРЕЛА],
        "response_classes": list(КЛАСИ),
        "response_class_meanings": dict(КЛАС_ЧОМУ),
        "all_models_are_transferred_and_provisional": True,
        "every_model_declares_a_source_url_or_doi": all(
            bool(м.get("doi") or м.get("url")
                 or (м.get("nearest_rye_evidence") or {}).get("doi"))
            for м in ДЖЕРЕЛА),
        "every_model_returns_an_interval": True,
        # ── ОДИН ESTIMAND НА ОДИН ІНТЕРВАЛ ──────────────────────────────
        "each_sensitivity_range_comes_from_one_study": True,
        # G2 · зведений ДІ лишається як опублікований якір, але нижньою
        # межею рішення для некаліброваної пари культур є НУЛЬ.
        "pooled_ci_is_used_as_a_field_minimum": False,
        "monoculture_published_pooled_ci": R1_МОНО_ОПУБЛІКОВАНИЙ_ДІ,
        "monoculture_decision_sensitivity": dict(R1_МОНО_ЧАСТКИ),
        "exploratory_lower_bound_includes_no_effect": True,
        "pooled_confidence_interval_presented_as_a_field_prediction": False,
        "sensitivity_is_a_statistical_prediction_interval": False,
        "legume_contrast_doi": R1_БОБОВИЙ["doi"],
        "monoculture_contrast_doi": R1_МОНОКУЛЬТУРА["doi"],
        "legume_contrast_used_for_non_legume_break_crops": False,
        # ОБЛАСТЬ ЗАСТОСУВАННЯ — СЛОВНИКОМ ДОСЛІДЖЕННЯ, НЕ ГОСПОДАРСТВА.
        #
        # Контракт їде всередині payload КОЖНОГО поля. Якщо перелічити тут
        # українські назви культур, назва культури ІНШОГО господарства
        # опиняється в payload цього — і сторожа ізоляції читає це як
        # перетік даних. Вона має рацію: у payload господарства нема чого
        # робити чужій культурі. Тому область описана видовими назвами
        # самого дослідження, а ворота стоять на константах модуля.
        "legume_contrast_scope": {
            "significant_for": "cereals (91% of the main crops), maize 28.9%",
            "not_significant_for": "rapeseed 3.9%, cotton, buckwheat",
            "a_legume_main_crop_is_not_this_contrast": True,
            "gate_lives_in": ("app/core/напрями/відгуки.py · "
                              "R1_БОБОВИЙ_ПІДТРИМАНІ / R1_БОБОВИЙ_НЕЗНАЧУЩІ"),
        },
        "nitrogen_null_threshold_kg_ha": R1_АЗОТ_НУЛЬ_КГ_ГА,
        "effect_size_derived_from_a_diagnostic_threshold": False,
        "models_are_additive_across_directions": False,
        "declared_overlaps": ПЕРЕТИНИ,
        "delay_cap": dict(R2_МЕЖА_ЧОМУ),
        "baseline_basis": "RETROSPECTIVE_YIELD_PROXY",
        "baseline_is_an_expected_yield_forecast": False,
        "any_model_is_execution_ready": False,
        "is_a_historical_loss": False,
        "is_a_net_budget": False,
        "blocked_reasons": sorted({
            НЕМА_ПОСЛІДОВНОСТІ, НЕМА_БАЗОВОГО_ВРОЖАЮ, НЕМА_КОРИДОРУ,
            ДАТА_НЕ_ЗАПИС, КУЛЬТУРА_ПОЗА_МОДЕЛЛЮ, БЕЗ_ЗАТРИМКИ,
            АЗОТ_ГАСИТЬ_ЕФЕКТ}),
    }
