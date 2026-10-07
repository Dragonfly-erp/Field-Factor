# -*- coding: utf-8 -*-
"""Оцінка механізму на одній цілі · від виміру до класу ефекту.

ПОРЯДОК, ЯКИЙ ТУТ НЕ ПОРУШУЄТЬСЯ:

    1. чи є ОБОВʼЯЗКОВІ входи             → ні: NOT TESTABLE, і крапка
    2. чи виражена ЕКСПОЗИЦІЯ / СТАН      → ні: ABSENT, ефекту немає
    3. який КЛАС ДОКАЗУ ефекту            → локальний? перенесений? асоціація?
    4. чи придатний цей клас до грошей     → це ще НЕ гроші

ЩО ТУТ ЗАБОРОНЕНО НАЗАВЖДИ:

    * локальна асоціація → `LOCAL_IDENTIFIED` (її там немає ніколи);
    * виміряне значення → автоматичний ефект (`pH 4,5` не є втратою);
    * порушення правила → автоматичний історичний ефект;
    * `signal.*` → будь-яка причинна атрибуція;
    * `violation.nitrogen_rate_rule` → `cause.nitrogen_limitation`;
    * пізніша проба → виміряний історичний стан;
    * сума ефектів = недобір.

ПОРОГИ СТАНУ. Числа нижче — ОГОЛОШЕНІ реалізаційні пороги виявлення
стану, не константи Власника і не ефекти. Вони вирішують, чи СТАН
виражений, і нічого не кажуть про розмір втрати.
"""
import decimal

from app.core import canonical_registry as R
from app.core import evidence_runtime as E
from app.core.причинність import ВЕРСІЯ_МЕТОДУ, ЗЕРНО
from app.core.причинність import зовнішнє as З
from app.core.причинність import механізми as М

# ── ОГОЛОШЕНІ ПОРОГИ ВИЯВЛЕННЯ СТАНУ ───────────────────────────────────────
# Вони НЕ є ефектом і не перетворюються на нього. Версійовані, звітовані.
ПОРОГИ = {
    "ph_kcl_acid": 5.5,          # нижче — кислотність виражена
    "ph_kcl_strongly_acid": 5.0,
    "p_bray_low": 80.0,          # нормалізований P, нижче — низька забезпеченість
    "k_low": 100.0,
    "mg_low": 120.0,
    "s_low": 10.0,
    "om_low": 2.5,
    "water_supply_low": 0.55,    # опади / ET0 за сезон
    "water_supply_very_low": 0.40,
    "cold_soil_c": 8.0,          # температура ґрунту на сівбі
    "precipitation_skew": 0.45,  # перекіс осінь/весна у вікні сезону
    "consecutive_same_crop": 2,  # стільки сезонів поспіль — порушення
}
ВЕРСІЯ_ПОРОГІВ = "cause-engine-detection-thresholds/p1/1.0.0"

# Межа, за якою недобір узагалі є. Нижче — пояснювати нема чого.
МІНІМАЛЬНИЙ_НЕДОБІР_Т_ГА = 0.01

# ── СТАНИ ОЦІНКИ ───────────────────────────────────────────────────────────
НЕ_ПЕРЕВІРЯЄТЬСЯ = "NOT_TESTABLE_REQUIRED_INPUT_MISSING"
СТАН_ВИРАЖЕНИЙ = "STATE_PRESENT"
СТАН_ВІДСУТНІЙ = "STATE_ABSENT"
СТАН_НЕВІДОМИЙ = "STATE_UNKNOWN"
НЕ_ЗАСТОСОВНО = "NOT_APPLICABLE"


class Оцінка:
    """Одна оцінка `ціль × механізм`. Містить рівно те, що відоме."""

    __slots__ = ("механізм", "профіль", "стан", "finding", "data_state",
                 "missing_reason", "effect_class", "strength", "transferability",
                 "transferred", "показники", "відсутні_входи", "temporal",
                 "альтернативи", "нотатки", "origin", "claim_id",
                 "exposure_claim_id")

    def __init__(self, механізм, профіль, **поля):
        self.механізм = механізм
        self.профіль = профіль
        for імʼя, значення in поля.items():
            setattr(self, імʼя, значення)

    @property
    def придатний_до_грошей(self):
        """НЕОБХІДНА, а не достатня умова. Бронювання живе в леджері P2."""
        if self.механізм.роль != М.РОЛЬ_ПРИЧИНА:
            return False
        if not E.effect_class_permits_cause_money(self.effect_class):
            return False
        if self.стан != СТАН_ВИРАЖЕНИЙ:
            return False
        if self.transferability and not E.transferability_permits_money(
                self.transferability):
            return False
        return True

    def чому_не_придатний(self):
        if self.механізм.роль == М.РОЛЬ_СИГНАЛ:
            return "SIGNAL_ONLY_NEVER_OWNS_CAUSAL_EFFECT"
        if self.механізм.роль == М.РОЛЬ_ПОКАЗНИК:
            return "INDICATOR_ONLY_NEVER_OWNS_CAUSAL_EFFECT"
        if self.стан == НЕ_ПЕРЕВІРЯЄТЬСЯ:
            return НЕ_ПЕРЕВІРЯЄТЬСЯ
        if self.стан == СТАН_ВІДСУТНІЙ:
            return "STATE_NOT_PRESENT"
        if self.стан == СТАН_НЕВІДОМИЙ:
            return "STATE_UNKNOWN"
        if not E.effect_class_permits_cause_money(self.effect_class):
            return "EFFECT_CLASS_%s_NOT_MONEY_ELIGIBLE" % self.effect_class
        if self.transferability and not E.transferability_permits_money(
                self.transferability):
            return "TRANSFERABILITY_%s_NOT_MONEY_ELIGIBLE" % self.transferability
        return None

    def як_словник(self):
        м = self.механізм
        недобір = self.профіль.конверт.get("physical_shortfall_central_t_ha")
        оцінка, діапазон = self._ефект(недобір)
        тип = m_semantic(м)
        return {
            "cause_id": м.canonical_id,
            "legacy_code": м.legacy_code,
            "semantic_type": тип,
            "mechanism_role": м.роль,
            "causal_path": list(м.шлях),
            "field": self.профіль.field,
            "crop": self.профіль.crop,
            "season": self.профіль.season,
            "grain": ЗЕРНО,
            "effect_claim_id": self.claim_id,
            "exposure_claim_id": self.exposure_claim_id,
            "effect_scope": (E.EffectScope.MEDIATED_PATH_SPECIFIC
                             if м.каскад_від else E.EffectScope.DIRECT),
            "cascade_upstream": list(м.каскад_від),
            "cascade_downstream": list(м.каскад_до),
            # ── дані ────────────────────────────────────────────────────────
            "data_state": self.data_state,
            "missing_reason": self.missing_reason,
            "missing_inputs": list(self.відсутні_входи),
            "inputs_used": [в.як_словник() for в in self.показники.get(
                "inputs_used", ())],
            "origin_type": self.origin,
            "temporal_state": (self.temporal.temporal_state
                               if self.temporal else None),
            # ── стан / експозиція ───────────────────────────────────────────
            "state_assessment": self.стан,
            "finding_state": self.finding,
            "observed_indicators": self.показники.get("indicators", {}),
            "diagnostic_signals": self.показники.get("signals", []),
            "alternative_explanations": list(self.альтернативи),
            # ── ефект ───────────────────────────────────────────────────────
            "effect_state": self.effect_class,
            "evidence_strength": self.strength,
            "transferability_state": self.transferability,
            "effect_estimate": оцінка,
            "effect_range": діапазон,
            "effect_unit": "t/ha" if оцінка is not None else None,
            "attribution_eligible": self.придатний_до_грошей,
            "not_eligible_reason": self.чому_не_придатний(),
            # ── межі, які тут не переступаються ─────────────────────────────
            "is_local_measurement": (
                self.effect_class == E.EffectEvidenceClass.LOCAL_IDENTIFIED),
            "money_booked_here": False,
            "effects_normalised_to_shortfall": False,
            "provenance": self.provenance(),
            "notes": list(self.нотатки),
            "semantic_type_source": "canonical_registry",
        }

    def _ефект(self, недобір):
        """Ефект у т/га · ЛИШЕ там, де клас доказу це дозволяє.

        Перенесена частка множиться на ЕТАЛОН, а не на недобір: частка
        врожаю з літератури описує врожай, а не розрив. І вона НЕ
        обрізається до недобору — нормалізації тут немає навмисно.
        """
        if self.transferred is None:
            return None, None
        еталон = self.профіль.конверт.get("reference_central_t_ha")
        if еталон is None:
            return None, None
        д = decimal.Decimal(str(еталон))
        центр = float(self.transferred.central * д)
        низ = float((self.transferred.low or self.transferred.central) * д)
        верх = float((self.transferred.high or self.transferred.central) * д)
        del недобір
        return round(центр, 4), {"low_t_ha": round(низ, 4),
                                 "high_t_ha": round(верх, 4),
                                 "basis": "transferred fraction of the "
                                          "attainable reference",
                                 "capped_to_shortfall": False}

    def provenance(self):
        з = З.провенанс(self.механізм.canonical_id) if self.transferred else None
        return {
            "method_id": "cause_engine_p1",
            "method_version": ВЕРСІЯ_МЕТОДУ,
            "detection_thresholds_version": ВЕРСІЯ_ПОРОГІВ,
            "shortfall_source": self.профіль.конверт.get("source_schema"),
            "shortfall_recomputed_here": False,
            "reference_profile_id": self.профіль.конверт.get(
                "reference_profile_id"),
            "data_snapshot_id": self.профіль.конверт.get("data_snapshot_id"),
            "external_effect": з,
            "legacy_association_module_used": False,
            "legacy_force_allocation_used": False,
        }


def m_semantic(механізм):
    return R.get_entity(механізм.canonical_id).semantic_type


def _ідентичність(ціль, canonical_id, суфікс):
    """Стабільна тожсамість claim: той самий шлях → той самий ідентифікатор.

    Це не косметика. Без стабільної тожсамості P2 не зможе звірити
    перетин причин і не впізнає ту саму втрату, порахувану двічі.
    """
    return "%s::%s::%s::%s::%s" % (ціль["field"], ціль["crop"], ціль["season"],
                                   canonical_id, суфікс)


def _не_перевіряється(механізм, профіль, бракує):
    return Оцінка(
        механізм, профіль,
        стан=НЕ_ПЕРЕВІРЯЄТЬСЯ, finding=E.FindingState.UNKNOWN,
        data_state=E.DataState.NOT_MEASURED,
        missing_reason=E.MissingReason.NOT_MEASURED,
        effect_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
        strength=E.EvidenceStrength.UNASSESSED,
        transferability=None, transferred=None,
        показники={"indicators": {}, "signals": [], "inputs_used": ()},
        відсутні_входи=бракує, temporal=None, альтернативи=(),
        нотатки=("required inputs missing; the mechanism is not testable, "
                 "which is an answer and not a zero",),
        origin=E.OriginType.UNKNOWN_ORIGIN,
        claim_id=_ідентичність({"field": профіль.field, "crop": профіль.crop,
                                "season": профіль.season},
                               механізм.canonical_id, механізм.legacy_code),
        exposure_claim_id=None)


def _стан(механізм, профіль, виражений, показники, сигнали, входи,
          альтернативи=(), нотатки=(), temporal=None,
          origin=E.OriginType.DERIVED_CALCULATION):
    """Оцінка, у якої стан визначено, а клас ефекту ще належить вирішити."""
    ціль = {"field": профіль.field, "crop": профіль.crop,
            "season": профіль.season}
    claim_id = _ідентичність(ціль, механізм.canonical_id, механізм.legacy_code)
    exposure_id = (_ідентичність(ціль, механізм.шлях[-2], "exposure")
                   if len(механізм.шлях) >= 2 else None)
    стан = (СТАН_ВИРАЖЕНИЙ if виражений is True else
            СТАН_ВІДСУТНІЙ if виражений is False else СТАН_НЕВІДОМИЙ)
    finding = (E.FindingState.PRESENT if виражений is True else
               E.FindingState.ABSENT if виражений is False else
               E.FindingState.UNKNOWN)
    return Оцінка(
        механізм, профіль, стан=стан, finding=finding,
        data_state=E.DataState.AVAILABLE,
        missing_reason=(None if виражений is not None
                        else E.MissingReason.NO_SIGNAL_DETECTED),
        effect_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
        strength=E.EvidenceStrength.UNASSESSED,
        transferability=None, transferred=None,
        показники={"indicators": показники, "signals": list(сигнали),
                   "inputs_used": tuple(входи)},
        відсутні_входи=(), temporal=temporal, альтернативи=tuple(альтернативи),
        нотатки=tuple(нотатки), origin=origin,
        claim_id=claim_id, exposure_claim_id=exposure_id)


def _призначити_ефект(оцінка, переносність=E.TransferabilityState.ACCEPTABLE_TRANSFER,
                      застосовність=None, сила=E.EvidenceStrength.LOW):
    """Клас ефекту для ВИРАЖЕНОГО стану причинного механізму.

    Локальної ідентифікації тут не буває: господарство не закладало
    дослідів, і асоціація нею не стає. Тому максимум, на що має право
    виражена експозиція — `TRANSFERRED_EXTERNAL`, і лише коли бібліотека
    зовнішніх ефектів справді щось каже про цю причину.
    """
    м = оцінка.механізм
    if м.роль != М.РОЛЬ_ПРИЧИНА:
        оцінка.effect_class = E.EffectEvidenceClass.NOT_APPLICABLE
        оцінка.strength = E.EvidenceStrength.UNASSESSED
        return оцінка
    if оцінка.стан != СТАН_ВИРАЖЕНИЙ:
        оцінка.effect_class = (E.EffectEvidenceClass.NOT_APPLICABLE
                               if оцінка.стан == СТАН_ВІДСУТНІЙ
                               else E.EffectEvidenceClass.UNKNOWN_EFFECT)
        return оцінка
    if not м.має_канонічну_експозицію:
        # Залочений crosswalk веде цю причину лише через ПОРУШЕННЯ. Блок 4
        # A4 / E5-17 вимагають експозиції або стану, і вигадувати її тут
        # виконавець права не має: каталог залочений. Експозиція-порушення
        # лишається видимою, ефект — невідомим.
        оцінка.effect_class = E.EffectEvidenceClass.UNKNOWN_EFFECT
        оцінка.missing_reason = E.MissingReason.EFFECT_AVAILABLE_EXPOSURE_UNKNOWN
        оцінка.strength = E.EvidenceStrength.UNASSESSED
        оцінка.нотатки = оцінка.нотатки + (
            "locked crosswalk routes %s through a VIOLATION only; no "
            "canonical exposure or state step exists, so no historical "
            "effect can be attributed in P1" % м.canonical_id,)
        return оцінка
    if not м.первинний:
        # Експозиція цього рядка ВИДИМА й лишається доказом. Але ефект
        # того самого причинного вузла вже належить первинному рядку, і
        # другого запису про ту саму втрату тут не зʼявляється.
        оцінка.effect_class = E.EffectEvidenceClass.UNKNOWN_EFFECT
        оцінка.missing_reason = E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN
        оцінка.strength = E.EvidenceStrength.UNASSESSED
        оцінка.нотатки = оцінка.нотатки + (
            "supporting row for %s: the effect of this causal node is "
            "carried by the primary row, not duplicated here"
            % м.canonical_id,)
        return оцінка
    перенесений = З.ефект(м.canonical_id, оцінка.exposure_claim_id,
                          переносність, застосовність)
    if перенесений is None:
        # Експозиція відома, ефект — ні. Блок 4 називає це прямо.
        оцінка.effect_class = E.EffectEvidenceClass.UNKNOWN_EFFECT
        оцінка.missing_reason = E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN
        оцінка.strength = E.EvidenceStrength.UNASSESSED
        return оцінка
    оцінка.transferred = перенесений
    оцінка.transferability = переносність
    оцінка.effect_class = E.EffectEvidenceClass.TRANSFERRED_EXTERNAL
    оцінка.strength = сила
    return оцінка


# ── ОЦІНЮВАЧІ МЕХАНІЗМІВ ───────────────────────────────────────────────────
def _вода(профіль):
    п = профіль.погода or {}
    опади, et0 = п.get("опади_сума_мм"), п.get("ET0_сума_мм")
    return (float(опади) / float(et0)) if (опади is not None and et0) else None


def оцінити_воду(механізм, профіль):
    забезпечення = _вода(профіль)
    if забезпечення is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    дуже = забезпечення < ПОРОГИ["water_supply_very_low"]
    виражений = забезпечення < ПОРОГИ["water_supply_low"]
    показники = {"indicator.crop_water_supply_ratio": round(забезпечення, 4),
                 "indicator.precipitation": (профіль.погода or {}).get(
                     "опади_сума_мм"),
                 "threshold": ПОРОГИ["water_supply_low"]}
    сигнали = []
    відгук = профіль.вхід(М.ВХІД_ВІДГУК_ПОЛЯ)
    if відгук.є:
        сигнали.append({
            "signal": "own_field_dry_vs_wet_contrast",
            "prior_seasons": відгук.detail.get("prior_seasons"),
            "origin_type": E.OriginType.LOCAL_ASSOCIATION,
            # Асоціація НЕ стає локальною ідентифікацією. Це сказано тут,
            # а не лишено на здогад читача.
            "promotes_to_local_identified": False})
    альтернативи = ["other limiting factors coinciding with the dry season",
                    "crop and variety differences between seasons"]
    if дуже:
        альтернативи.append("whole-season deficit rather than a "
                            "critical-phase deficit")
    оцінка = _стан(механізм, профіль, виражений, показники, сигнали,
                   [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ)],
                   альтернативи,
                   нотатки=("operations are not required for this mechanism",),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                   origin=E.OriginType.DERIVED_CALCULATION)
    переносність = (E.TransferabilityState.ACCEPTABLE_TRANSFER if дуже
                    else E.TransferabilityState.LIMITED_TRANSFER)
    return _призначити_ефект(
        оцінка, переносність,
        застосовність="measured season water supply ratio %.2f against the "
                      "declared detection threshold %.2f"
                      % (забезпечення, ПОРОГИ["water_supply_low"]))


def оцінити_нерівні_опади(механізм, профіль):
    """П5 · той самий причинний вузол, ІНША експозиція.

    Нерівність розподілу — не те саме, що сумарний дефіцит: сезон може
    зібрати норму опадів і все одно лишити культуру без води в потрібний
    момент. Тому П5 міряє перекіс між осіннім і весняним вікном, а не
    суму, і копією П3 не є.
    """
    п = профіль.погода or {}
    осінь, весна = п.get("опади_осінь_мм"), п.get("опади_весна_мм")
    if осінь is None or весна is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    разом = float(осінь) + float(весна)
    if разом <= 0:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    перекіс = abs(float(осінь) - float(весна)) / разом
    виражений = перекіс > ПОРОГИ["precipitation_skew"]
    оцінка = _стан(механізм, профіль, виражений,
                   {"indicator.precipitation": разом,
                    "autumn_mm": осінь, "spring_mm": весна,
                    "seasonal_skew": round(перекіс, 4),
                    "threshold": ПОРОГИ["precipitation_skew"]},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ)],
                   альтернативи=["crop phenology shifting the demand window",
                                 "soil water storage buffering the skew"],
                   нотатки=("same causal node as П3, different exposure: "
                            "distribution rather than total deficit",),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal)
    return _призначити_ефект(
        оцінка, E.TransferabilityState.LIMITED_TRANSFER,
        застосовність="seasonal precipitation skew %.2f against the declared "
                      "detection threshold %.2f"
                      % (перекіс, ПОРОГИ["precipitation_skew"]))


def оцінити_низьке_опадами(механізм, профіль):
    """П4 · експозиція, не причина. Власного ефекту не має за визначенням."""
    забезпечення = _вода(профіль)
    if забезпечення is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    оцінка = _стан(механізм, профіль,
                   забезпечення < ПОРОГИ["water_supply_low"],
                   {"indicator.crop_water_supply_ratio": round(забезпечення, 4)},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ)],
                   нотатки=("RENAME · exposure only; the causal node is "
                            "cause.water_stress",),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal)
    return _призначити_ефект(оцінка)


def оцінити_холодний_старт(механізм, профіль):
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    t = (профіль.погода or {}).get("T_ґрунту_на_посіві")
    if t is None:
        return _не_перевіряється(механізм, профіль,
                                 (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    оцінка = _стан(механізм, профіль, float(t) < ПОРОГИ["cold_soil_c"],
                   {"indicator.soil_temperature_at_sowing": float(t),
                    "threshold": ПОРОГИ["cold_soil_c"]},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                        профіль.вхід(М.ВХІД_ДАТА_СІВБИ)],
                   альтернативи=["seed quality", "seedbed preparation"],
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal)
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def оцінити_сухий_старт(механізм, профіль):
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    осінь = (профіль.погода or {}).get("опади_осінь_мм")
    весна = (профіль.погода or {}).get("опади_весна_мм")
    старт = осінь if осінь is not None else весна
    if старт is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    вологість = (профіль.погода or {}).get("вологість_ґрунту_середня")
    виражений = (вологість is not None and float(вологість) < 0.20)
    оцінка = _стан(механізм, профіль,
                   виражений if вологість is not None else None,
                   {"indicator.precipitation": старт,
                    "soil_moisture_mean": вологість},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                        профіль.вхід(М.ВХІД_ДАТА_СІВБИ)],
                   альтернативи=["sowing depth", "seedbed consolidation"],
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal)
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


_ХІМІЯ = {
    "cause.soil_acidity_constraint": ("pH_KCl", "ph_kcl_acid", "below",
                                      "indicator.ph_kcl"),
    "cause.phosphorus_limitation": ("P_Bray_норм", "p_bray_low", "below",
                                    "indicator.soil_phosphorus"),
    "cause.potassium_limitation": ("K", "k_low", "below",
                                   "indicator.soil_potassium"),
    "cause.magnesium_limitation": ("Mg", "mg_low", "below",
                                   "indicator.soil_magnesium"),
    "cause.sulfur_limitation": ("S", "s_low", "below", "indicator.soil_sulfur"),
    "state.soil_organic_matter": ("орг_речовина", "om_low", "below",
                                  "indicator.organic_matter"),
}


def оцінити_хімію(механізм, профіль):
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    ключ, поріг, _, показник = _ХІМІЯ[механізм.canonical_id]
    лаб = профіль.вхід(М.ВХІД_ЛАБОРАТОРІЯ)
    значення = (лаб.value or {}).get(ключ)
    if значення is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ЛАБОРАТОРІЯ,))
    історичний = bool(лаб.detail.get("measured_before_target_season"))
    нотатки = ["measured value establishes a STATE; it does not by itself "
               "prove a historical yield loss"]
    if not історичний:
        нотатки.append(
            "laboratory sample is not earlier than the target season: it "
            "serves as CONTEXT for this season, not as a measured historical "
            "state")
    оцінка = _стан(механізм, профіль, float(значення) < ПОРОГИ[поріг],
                   {показник: float(значення), "threshold": ПОРОГИ[поріг],
                    "measured_at": лаб.detail.get("measured_at"),
                    "measured_before_target_season": історичний},
                   [], [лаб],
                   альтернативи=["other nutrients co-limiting",
                                 "within-field variability of the protocol"],
                   нотатки=нотатки, temporal=лаб.temporal,
                   origin=E.OriginType.DIRECT_MEASUREMENT)
    # Пізніша проба переносності не отримує: контекст не є історичним станом.
    переносність = (E.TransferabilityState.ACCEPTABLE_TRANSFER if історичний
                    else E.TransferabilityState.LIMITED_TRANSFER)
    return _призначити_ефект(
        оцінка, переносність,
        застосовність="measured %s = %s against the declared detection "
                      "threshold %s%s" % (ключ, значення, ПОРОГИ[поріг],
                                          "" if історичний else
                                          "; sample later than the target "
                                          "season, context only"))


def оцінити_ротацію(механізм, профіль):
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    рот = профіль.вхід(М.ВХІД_РОТАЦІЯ).value or {}
    попередники = [п for п in (рот.get("predecessors") or ()) if п]
    поспіль = 0
    for п in попередники:
        if п == профіль.crop:
            поспіль += 1
        else:
            break
    виражений = поспіль >= ПОРОГИ["consecutive_same_crop"]
    оцінка = _стан(механізм, профіль, виражений,
                   {"indicator.consecutive_crop_years": поспіль,
                    "indicator.crop_return_interval": (
                        попередники.index(профіль.crop) + 1
                        if профіль.crop in попередники else None),
                    "threshold": ПОРОГИ["consecutive_same_crop"]},
                   [], [профіль.вхід(М.ВХІД_РОТАЦІЯ)],
                   альтернативи=["pathogen pressure unrelated to rotation",
                                 "variety susceptibility"],
                   нотатки=("a breached rotation rule is a VIOLATION; it does "
                            "not by itself establish a historical effect",),
                   temporal=профіль.вхід(М.ВХІД_РОТАЦІЯ).temporal)
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def оцінити_сигнал(механізм, профіль):
    """Сигнал. Причинної атрибуції не отримує ніколи — ні тут, ні в P2."""
    оцінка = _стан(механізм, профіль, None, {}, [], [],
                   нотатки=("SIGNAL_ONLY · a reason to look, never a cause "
                            "of loss and never money",),
                   origin=E.OriginType.DERIVED_CALCULATION)
    оцінка.effect_class = E.EffectEvidenceClass.NOT_APPLICABLE
    оцінка.missing_reason = E.MissingReason.NOT_APPLICABLE
    return оцінка


def оцінити_норму_N(механізм, профіль):
    """Г2 · порушення норми азоту. У `cause.nitrogen_limitation` НЕ переходить."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    норма = профіль.вхід(М.ВХІД_НОРМА_N).value
    оцінка = _стан(механізм, профіль, None,
                   {"indicator.nitrogen_rate": норма,
                    "indicator.nitrogen_rate_reference": None},
                   [], [профіль.вхід(М.ВХІД_НОРМА_N)],
                   нотатки=("legacy G2 cause-role RETIRED · a rate rule "
                            "needs an authorised reference to be judged, and "
                            "none is declared; it never becomes "
                            "cause.nitrogen_limitation",),
                   temporal=профіль.вхід(М.ВХІД_НОРМА_N).temporal,
                   origin=E.OriginType.OBSERVED_RECORD)
    оцінка.effect_class = E.EffectEvidenceClass.NOT_APPLICABLE
    оцінка.missing_reason = E.MissingReason.EFFECT_AVAILABLE_EXPOSURE_UNKNOWN
    return оцінка


def оцінити_операційний(механізм, профіль):
    """Т5 · Т6 · Т7 — механізми, що живуть журналом операцій."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    журнал = профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).value or {}
    обробіток = журнал.get("обробіток") or ()
    if механізм.canonical_id == "cause.inversion_tillage_structure_degradation":
        оранка = any("оран" in str(о).lower() for о in обробіток)
        оцінка = _стан(механізм, профіль, оранка,
                       {"indicator.ploughing_share": (
                           1.0 if оранка else 0.0),
                        "tillage_operations": list(обробіток)},
                       [], [профіль.вхід(М.ВХІД_ОПЕРАЦІЇ)],
                       альтернативи=["compaction from traffic rather than "
                                     "from inversion tillage"],
                       нотатки=("one season of inversion tillage is a "
                                "practice record, not a proven structural "
                                "degradation effect",),
                       temporal=профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).temporal,
                       origin=E.OriginType.OBSERVED_RECORD)
        return _призначити_ефект(оцінка,
                                 E.TransferabilityState.LIMITED_TRANSFER)
    if механізм.canonical_id == "cause.resistance_selection_pressure":
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ЖУРНАЛ_MOA,))
    # Т5 · баланс винесення — показник.
    оцінка = _стан(механізм, профіль, None,
                   {"indicator.phosphorus_balance": журнал.get("P2O5_кг_га"),
                    "indicator.potassium_balance": журнал.get("K2O_кг_га")},
                   [], [профіль.вхід(М.ВХІД_ОПЕРАЦІЇ)],
                   нотатки=("balance is an INDICATOR; removal arithmetic is "
                            "not a yield effect",),
                   temporal=профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).temporal,
                   origin=E.OriginType.OBSERVED_RECORD)
    оцінка.effect_class = E.EffectEvidenceClass.NOT_APPLICABLE
    return оцінка


_ОЦІНЮВАЧІ = {
    ("П3", "cause.water_stress"): оцінити_воду,
    ("П5", "cause.water_stress"): оцінити_нерівні_опади,
    ("П4", "exposure.critical_phase_low_precipitation"): оцінити_низьке_опадами,
    ("П1", "cause.cold_emergence_delay"): оцінити_холодний_старт,
    ("П2", "cause.seedbed_moisture_limitation"): оцінити_сухий_старт,
    ("Г1", "cause.soil_acidity_constraint"): оцінити_хімію,
    ("Г3", "cause.phosphorus_limitation"): оцінити_хімію,
    ("Г4", "cause.potassium_limitation"): оцінити_хімію,
    ("Г5", "cause.magnesium_limitation"): оцінити_хімію,
    ("Г6", "cause.sulfur_limitation"): оцінити_хімію,
    ("Г7", "state.soil_organic_matter"): оцінити_хімію,
    ("Г2", "violation.nitrogen_rate_rule"): оцінити_норму_N,
    ("Т3", "cause.rotation_biological_pressure"): оцінити_ротацію,
    ("Т4", "cause.rotation_biological_pressure"): оцінити_ротацію,
    ("Т1", "signal.crop_field_mismatch"): оцінити_сигнал,
    ("Т2", "signal.crop_massif_underperformance"): оцінити_сигнал,
    ("Т5", "indicator.phosphorus_balance"): оцінити_операційний,
    ("Т6", "cause.resistance_selection_pressure"): оцінити_операційний,
    ("Т7", "cause.inversion_tillage_structure_degradation"): оцінити_операційний,
}


def оцінити_ціль(профіль):
    """Усі 19 механізмів на одній цілі. Жоден не пропускається мовчки."""
    вихід = []
    for м in М.КАТАЛОГ:
        оцінювач = _ОЦІНЮВАЧІ.get((м.legacy_code, м.canonical_id))
        if оцінювач is None:
            raise KeyError("механізм без оцінювача: %s / %s"
                           % (м.legacy_code, м.canonical_id))
        бракує = профіль.бракує(м)
        оцінка = (_не_перевіряється(м, профіль, бракує) if бракує
                  else оцінювач(м, профіль))
        вихід.append(оцінка)
    return вихід
