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

ЩО ЗМІНИВ R1 І ЧОМУ.

    ПОРОГИ БІЛЬШЕ НЕ НІЧИЙНІ. Словник `ПОРОГИ` з дванадцятьма літералами
    пішов. Пороги приходять із `пороги.py`, де кожне число або читається з
    родини авторитету продукту, або прямо зізнається, що його автор —
    виконавець. Один із тих літералів (`p_bray_low = 80`) був просто
    неправильний: авторитет ставить критичний Bray-1 на 15, а для
    колосових на 25.

    ВОДА МІРЯЄТЬСЯ В КРИТИЧНІЙ ФАЗІ, А НЕ ЗА СЕЗОН. П3 стояв на
    `опади_сума_мм / ET0_сума_мм` за весь сезон і називав це дефіцитом
    критичної фази. Тепер він питає шов `фаза.py`, який веде добовий
    баланс FAO-56 і віддає ETa/ETc саме плато Kc.

    П5 БІЛЬШЕ НЕ МІРЯЄ ОСІНЬ ПРОТИ ВЕСНИ. Перекіс «осінь/весна» однаково
    застосовувався до озимих і ярих, хоч у ярих осені в сезоні немає.
    Тепер П5 міряє РОЗПОДІЛ усередині критичної фази — найдовшу суху смугу
    й покриття попиту опадами тієї самої фази.

    Т3 І Т4 — ДВА РІЗНІ ПОРУШЕННЯ. Один оцінювач рахував обом однакове
    число. Тепер Т3 міряє довжину монокультури поспіль, Т4 — відстань до
    попередньої появи культури, і поле-рік може порушити одне без другого.

    Т7 ОЗНАЧАЄ ЧАСТУ ОРАНКУ. Один сезон із «оранкою» в журналі ставив
    стан вираженим, хоч канонічне порушення зветься
    `frequent_inversion_tillage`. Тепер міряється ЧАСТКА сезонів із
    оранкою в записаній історії поля, а менш ніж на трьох сезонах
    механізм лишається НЕ ПЕРЕВІРЯЄТЬСЯ.

    ПОХОДЖЕННЯ ПОКАЗНИКА БІЛЬШЕ НЕ ПІДМІНЯЄТЬСЯ. Кожен канонічний
    показник оголошує своє справжнє походження в `ПОХОДЖЕННЯ_ПОКАЗНИКА`, і
    похідне число не стає `OBSERVED_RECORD` лише тому, що так простіше
    пройти валідацію.
"""
import decimal

from app.core import canonical_registry as R
from app.core import evidence_runtime as E
from app.core.причинність import ВЕРСІЯ_МЕТОДУ, ЗЕРНО
from app.core.причинність import зовнішнє as З
from app.core.причинність import механізми as М
from app.core.причинність import пороги as ПР
from app.core.причинність import фаза as Ф
from app.core import відгук_ґрунту as ВГ

ВЕРСІЯ_ПОРОГІВ = ПР.ВЕРСІЯ

# Межа, за якою недобір узагалі є. Нижче — пояснювати нема чого.
МІНІМАЛЬНИЙ_НЕДОБІР_Т_ГА = 0.01

НЕ_ПЕРЕВІРЯЄТЬСЯ = "NOT_TESTABLE_REQUIRED_INPUT_MISSING"
СТАН_ВИРАЖЕНИЙ = "STATE_PRESENT"
СТАН_ВІДСУТНІЙ = "STATE_ABSENT"
СТАН_НЕВІДОМИЙ = "STATE_UNKNOWN"
НЕ_ЗАСТОСОВНО = "NOT_APPLICABLE"


# ── СПРАВЖНЄ ПОХОДЖЕННЯ КОЖНОГО КАНОНІЧНОГО ПОКАЗНИКА ─────────────────────
# Блок 4 розрізняє вимір, запис, розрахунок і модель, і ця різниця не
# косметична: `OBSERVED_RECORD` на похідному числі означає, що хтось його
# бачив, тоді як насправді його ПОРАХУВАЛИ. У першій редакції P1 усе, що не
# було прямим виміром лабораторії, ставало записом — тому відношення
# ETa/ETc виглядало спостереженням.
ПОХОДЖЕННЯ_ПОКАЗНИКА = {
    # лабораторія — справжній прямий вимір
    "indicator.ph_kcl": E.OriginType.DIRECT_MEASUREMENT,
    "indicator.soil_phosphorus": E.OriginType.DIRECT_MEASUREMENT,
    "indicator.soil_potassium": E.OriginType.DIRECT_MEASUREMENT,
    "indicator.soil_magnesium": E.OriginType.DIRECT_MEASUREMENT,
    "indicator.soil_sulfur": E.OriginType.DIRECT_MEASUREMENT,
    "indicator.organic_matter": E.OriginType.DIRECT_MEASUREMENT,
    # погодний ряд — записана величина провайдера
    "indicator.precipitation": E.OriginType.OBSERVED_RECORD,
    "indicator.soil_temperature_at_sowing": E.OriginType.OBSERVED_RECORD,
    "indicator.soil_moisture": E.OriginType.OBSERVED_RECORD,
    # ET0 за FAO-56 ніхто не міряв — її рахують. Але рахує її НЕ цей
    # продукт: вона приходить уже порахованою з погодного ряду. Тому
    # походження зветься `DECLARED_VALUE` — значення, яке нам подали, — а
    # модельна природа джерела лишається видимою в деталях кореня.
    # `MODELLED_ESTIMATE` тут був би ще й технічно невірний: інваріант
    # E5-13 вимагає від модельованої величини батьківських claims, а в
    # цього числа батьків у нашому ланцюгу немає.
    "indicator.et0": E.OriginType.DECLARED_VALUE,
    # усе, що виводиться з ряду кривою культури або арифметикою
    "indicator.critical_phase_precipitation": E.OriginType.DERIVED_CALCULATION,
    # ETa/ETc — НЕ арифметика двох колонок. Це вихід добової моделі FAO-56:
    # виснаження профілю, допуск p, коефіцієнт Ks, крива Kc. Називати його
    # `DERIVED_CALCULATION` означало б сказати, що число просто поділили.
    "indicator.crop_water_supply_ratio": E.OriginType.MODELLED_ESTIMATE,
    "indicator.consecutive_crop_years": E.OriginType.DERIVED_CALCULATION,
    "indicator.crop_return_interval": E.OriginType.DERIVED_CALCULATION,
    "indicator.ploughing_share": E.OriginType.DERIVED_CALCULATION,
    # журнал господарства — запис
    "indicator.nitrogen_rate": E.OriginType.OBSERVED_RECORD,
    "indicator.phosphorus_balance": E.OriginType.OBSERVED_RECORD,
    "indicator.potassium_balance": E.OriginType.OBSERVED_RECORD,
    "indicator.nitrogen_rate_reference": E.OriginType.UNKNOWN_ORIGIN,
    "indicator.same_moa_applications_per_season": E.OriginType.OBSERVED_RECORD,
    # практики — те, що господарство робило, як воно це записало
    "practice.crop_sequence": E.OriginType.OBSERVED_RECORD,
    "practice.tillage_system": E.OriginType.OBSERVED_RECORD,
}

# Похідне походження вимагає батьків (E5-13). Там, де показник похідний,
# механізм мусить назвати КОРЕНІ, з яких він виведений, — інакше валідація
# рантайму його не пропустить, і це правильно.
ПОХІДНІ_ПОХОДЖЕННЯ = frozenset({E.OriginType.DERIVED_CALCULATION,
                                E.OriginType.MODELLED_ESTIMATE})


class Корінь:
    """Батьківський claim показника: число, з якого виведене похідне.

    Корінь сам може бути похідним — тоді він називає СВОЇХ батьків серед
    раніших коренів. Саме так модельоване відношення ETa/ETc лишається
    `MODELLED_ESTIMATE`: у нього є родовід (опади й подана ET0), а без
    родоводу інваріант E5-13 модельовану величину не пропускає.
    """

    __slots__ = ("canonical_id", "value", "unit", "origin", "temporal",
                 "detail", "батьки")

    def __init__(self, canonical_id, value, unit=None, origin=None,
                 temporal=None, detail=None, батьки=()):
        self.canonical_id = canonical_id
        self.value = value
        self.unit = unit
        self.origin = origin or ПОХОДЖЕННЯ_ПОКАЗНИКА.get(
            canonical_id, E.OriginType.UNKNOWN_ORIGIN)
        self.temporal = temporal
        self.detail = detail or {}
        self.батьки = tuple(батьки)

    def як_словник(self):
        return {"canonical_id": self.canonical_id, "value": self.value,
                "unit": self.unit, "origin_type": self.origin,
                "parent_canonical_ids": list(self.батьки), **self.detail}


class Оцінка:
    """Одна оцінка `ціль × механізм`. Містить рівно те, що відоме."""

    __slots__ = ("механізм", "профіль", "стан", "finding", "data_state",
                 "missing_reason", "effect_class", "strength", "transferability",
                 "transferred", "показники", "відсутні_входи", "temporal",
                 "альтернативи", "нотатки", "origin", "claim_id",
                 "exposure_claim_id", "корені", "запис_ефекту")

    def __init__(self, механізм, профіль, **поля):
        self.механізм = механізм
        self.профіль = профіль
        self.корені = ()
        self.запис_ефекту = None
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
            # Там, де причина числа не отримала, причину відмови знає
            # запис ефекту — і вона називається, а не ховається за класом.
            відмова = (self.запис_ефекту or {}).get("refusal_reason")
            if відмова:
                return відмова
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
            "indicator_origins": {
                к: ПОХОДЖЕННЯ_ПОКАЗНИКА.get(к, E.OriginType.UNKNOWN_ORIGIN)
                for к in self.показники.get("indicators", {})
                if к.startswith("indicator.")},
            "root_claims": [к.як_словник() for к in self.корені],
            "temporal_state": (self.temporal.temporal_state
                               if self.temporal else None),
            # ── стан / експозиція ───────────────────────────────────────────
            "state_assessment": self.стан,
            "finding_state": self.finding,
            "observed_indicators": self.показники.get("indicators", {}),
            "detection_thresholds": self.показники.get("thresholds", []),
            "diagnostic_signals": self.показники.get("signals", []),
            "alternative_explanations": list(self.альтернативи),
            # ── ефект ───────────────────────────────────────────────────────
            "effect_state": self.effect_class,
            "evidence_strength": self.strength,
            "transferability_state": self.transferability,
            "effect_estimate": оцінка,
            "effect_range": діапазон,
            "effect_unit": "t/ha" if оцінка is not None else None,
            "effect_refusal_reason": (self.запис_ефекту or {}).get(
                "refusal_reason"),
            "effect_refusal_explained": (self.запис_ефекту or {}).get(
                "refusal_explained"),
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
        низ = (float(self.transferred.low * д)
               if self.transferred.low is not None else None)
        верх = (float(self.transferred.high * д)
                if self.transferred.high is not None else None)
        del недобір
        return round(центр, 4), {
            "low_t_ha": None if низ is None else round(низ, 4),
            "high_t_ha": None if верх is None else round(верх, 4),
            "basis": "transferred fraction of the attainable reference",
            "range_declared": низ is not None and верх is not None,
            "range_absent_reason": (self.запис_ефекту or {}).get(
                "range_absent_reason"),
            "capped_to_shortfall": False}

    def provenance(self):
        return {
            "method_id": "cause_engine_p1",
            "method_version": ВЕРСІЯ_МЕТОДУ,
            "detection_thresholds_version": ВЕРСІЯ_ПОРОГІВ,
            "critical_phase_seam_version": Ф.ВЕРСІЯ,
            "external_effect_library_version": З.ВЕРСІЯ,
            "shortfall_source": self.профіль.конверт.get("source_schema"),
            "shortfall_recomputed_here": False,
            "reference_profile_id": self.профіль.конверт.get(
                "reference_profile_id"),
            "data_snapshot_id": self.профіль.конверт.get("data_snapshot_id"),
            "external_effect": (
                З.провенанс(self.механізм.canonical_id, self.запис_ефекту)
                if self.механізм.роль == М.РОЛЬ_ПРИЧИНА else None),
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


def _не_перевіряється(механізм, профіль, бракує, нотатки=()):
    return Оцінка(
        механізм, профіль,
        стан=НЕ_ПЕРЕВІРЯЄТЬСЯ, finding=E.FindingState.UNKNOWN,
        data_state=E.DataState.NOT_MEASURED,
        missing_reason=E.MissingReason.NOT_MEASURED,
        effect_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
        strength=E.EvidenceStrength.UNASSESSED,
        transferability=None, transferred=None,
        показники={"indicators": {}, "signals": [], "inputs_used": (),
                   "thresholds": []},
        відсутні_входи=бракує, temporal=None, альтернативи=(),
        нотатки=tuple(нотатки) or (
            "required inputs missing; the mechanism is not testable, "
            "which is an answer and not a zero",),
        origin=E.OriginType.UNKNOWN_ORIGIN,
        claim_id=_ідентичність({"field": профіль.field, "crop": профіль.crop,
                                "season": профіль.season},
                               механізм.canonical_id, механізм.legacy_code),
        exposure_claim_id=None)


def _стан(механізм, профіль, виражений, показники, сигнали, входи,
          альтернативи=(), нотатки=(), temporal=None,
          origin=E.OriginType.DERIVED_CALCULATION, пороги=(), корені=()):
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
    оцінка = Оцінка(
        механізм, профіль, стан=стан, finding=finding,
        data_state=E.DataState.AVAILABLE,
        missing_reason=(None if виражений is not None
                        else E.MissingReason.NO_SIGNAL_DETECTED),
        effect_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
        strength=E.EvidenceStrength.UNASSESSED,
        transferability=None, transferred=None,
        показники={"indicators": показники, "signals": list(сигнали),
                   "inputs_used": tuple(входи),
                   "thresholds": [т.як_словник() for т in пороги if т]},
        відсутні_входи=(), temporal=temporal, альтернативи=tuple(альтернативи),
        нотатки=tuple(нотатки), origin=origin,
        claim_id=claim_id, exposure_claim_id=exposure_id)
    оцінка.корені = tuple(корені)
    return оцінка


def _відмовити(оцінка, запис):
    """Експозиція відома, числа немає — і причина названа, не замовчана."""
    оцінка.effect_class = E.EffectEvidenceClass.UNKNOWN_EFFECT
    оцінка.missing_reason = E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN
    оцінка.strength = E.EvidenceStrength.UNASSESSED
    оцінка.запис_ефекту = запис
    return оцінка


def _призначити_ефект(оцінка, переносність=None, сила=E.EvidenceStrength.LOW,
                      водне_відношення=None, контекст_фази=None,
                      параметри=None):
    """Клас ефекту для ВИРАЖЕНОГО стану причинного механізму.

    Локальної ідентифікації тут не буває: господарство не закладало
    дослідів, і асоціація нею не стає. Числовий ефект узагалі має лише
    один шлях — функція FAO-33 на ETa/ETc критичної фази, — і він
    відкривається тільки водному вузлу. Для всіх інших причин модуль
    зовнішніх ефектів повертає ІМЕНОВАНУ ВІДМОВУ, і вона доходить до
    читача разом із цитатою джерела, через яке відмова настала.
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
        # виконавець права не має: каталог залочений.
        оцінка.нотатки = оцінка.нотатки + (
            "locked crosswalk routes %s through a VIOLATION only; no "
            "canonical exposure or state step exists, so no historical "
            "effect can be attributed in P1" % м.canonical_id,)
        оцінка.missing_reason = E.MissingReason.EFFECT_AVAILABLE_EXPOSURE_UNKNOWN
        оцінка.effect_class = E.EffectEvidenceClass.UNKNOWN_EFFECT
        оцінка.strength = E.EvidenceStrength.UNASSESSED
        оцінка.запис_ефекту = dict(
            З.провенанс(м.canonical_id) or {},
            refusal_reason="LOCKED_CROSSWALK_HAS_NO_CANONICAL_EXPOSURE")
        return оцінка
    if not м.первинний:
        # Експозиція цього рядка ВИДИМА й лишається доказом. Але ефект
        # того самого причинного вузла вже належить первинному рядку.
        оцінка.нотатки = оцінка.нотатки + (
            "supporting row for %s: the effect of this causal node is "
            "carried by the primary row, not duplicated here"
            % м.canonical_id,)
        return _відмовити(оцінка, dict(
            З.провенанс(м.canonical_id) or {},
            refusal_reason="SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY",
            refusal_explained="той самий причинний вузол уже має первинний "
                              "рядок; другого запису про ту саму втрату "
                              "тут не зʼявляється"))

    if м.canonical_id != "cause.water_stress":
        return _відмовити(оцінка, З.провенанс(м.canonical_id))

    ефект, запис = З.водний_ефект(
        оцінка.профіль.crop, водне_відношення, оцінка.exposure_claim_id,
        переносність or E.TransferabilityState.LIMITED_TRANSFER,
        параметри, контекст_фази)
    оцінка.запис_ефекту = запис
    if ефект is None:
        return _відмовити(оцінка, запис)
    оцінка.transferred = ефект
    оцінка.transferability = переносність or E.TransferabilityState.LIMITED_TRANSFER
    оцінка.effect_class = E.EffectEvidenceClass.TRANSFERRED_EXTERNAL
    оцінка.strength = сила
    return оцінка


# ── СПІЛЬНІ ПОМІЧНИКИ ОЦІНЮВАЧІВ ──────────────────────────────────────────

def _фаза(профіль):
    """Payload критичної фази цієї цілі. `None` — фази немає, і це відповідь."""
    вхід = профіль.вхід(М.ВХІД_ФАЗА)
    return вхід.value if вхід.є else None


def _корені_погоди(профіль, фаза, з_відношенням=False):
    """Величини, з яких виведені водні показники. Без них похідне бреше.

    Три щаблі, і кожен названий своїм походженням: записані опади, подана
    ET0 і МОДЕЛЬОВАНЕ відношення ETa/ETc критичної фази, у якого батьками
    стоять перші два.
    """
    час = профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal
    опади = (профіль.погода or {}).get("опади_сума_мм")
    et0 = (профіль.погода or {}).get("ET0_сума_мм")
    корені, батьки = [], []
    if опади is not None:
        корені.append(Корінь("indicator.precipitation", float(опади), "mm",
                             temporal=час,
                             detail={"scope": "whole_season_sum",
                                     "weather_point": (фаза or {}).get(
                                         "weather_point")}))
        батьки.append("indicator.precipitation")
    if et0 is not None:
        корені.append(Корінь("indicator.et0", float(et0), "mm", temporal=час,
                             detail={"scope": "whole_season_sum",
                                     "computed_not_observed": True,
                                     "computed_by": "weather series provider, "
                                                    "FAO-56 reference ET",
                                     "recomputed_by_fieldfactor": False,
                                     "origin_is_declared_value_because":
                                         "the value arrives already computed; "
                                         "FieldFactor neither measured nor "
                                         "recomputed it, and a parentless "
                                         "MODELLED_ESTIMATE would fail E5-13"}))
        батьки.append("indicator.et0")
    відношення = (фаза or {}).get("critical_phase_eta_etc")
    if з_відношенням and відношення is not None and батьки:
        корені.append(Корінь(
            "indicator.crop_water_supply_ratio", float(відношення), "ratio",
            temporal=час, батьки=tuple(батьки),
            detail={"scope": "critical_phase",
                    "model": "FAO-56 daily soil water depletion with Ks, "
                             "adjusted depletion fraction p and the crop Kc "
                             "curve",
                    "runtime": "app/core/водний_баланс.прогнати"}))
    return tuple(корені)


# ── ОЦІНЮВАЧІ МЕХАНІЗМІВ ───────────────────────────────────────────────────

def оцінити_воду(механізм, профіль):
    """П3 · дефіцит води В КРИТИЧНІЙ ФАЗІ, а не за сезон.

    Відношення ETa/ETc приходить із шва `фаза.py`, тобто з того самого
    добового балансу FAO-56, яким у продукті стоїть метод А. Розмір ефекту
    рахує функція FAO-33 від цього ж відношення — не поріг і не константа.
    """
    фаза = _фаза(профіль)
    if not фаза:
        return _не_перевіряється(
            механізм, профіль, (М.ВХІД_ФАЗА,),
            нотатки=("критичної фази немає: без добового ряду й оголошеного "
                     "вікна сезону вона не рахується, і сезонне відношення "
                     "її не заміняє",))
    відношення = фаза.get("critical_phase_eta_etc")
    if відношення is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ФАЗА,))
    поріг = ПР.виконавця("critical_phase_eta_etc_deficit")
    виражений = float(відношення) < поріг.value
    глибокий = float(відношення) < _межа_глибокого()
    показники = {
        "indicator.crop_water_supply_ratio": round(float(відношення), 4),
        "indicator.critical_phase_precipitation":
            фаза.get("critical_phase_precipitation_mm"),
        "critical_phase_demand_mm": фаза.get("critical_phase_demand_mm"),
        "critical_phase_start": фаза.get("critical_phase_start"),
        "critical_phase_end": фаза.get("critical_phase_end"),
        "critical_phase_days": фаза.get("critical_phase_days"),
        "critical_phase_share_of_season":
            фаза.get("critical_phase_share_of_season"),
        "whole_season_eta_etc": фаза.get("whole_season_eta_etc"),
        "phase_evidence": фаза.get("phase_evidence"),
        # ДВІ РІЗНІ РОЛІ ДВОХ ВІДНОШЕНЬ, і плутати їх більше не можна.
        # Критична фаза ВИЯВЛЯЄ експозицію: саме в ній вирішується врожай,
        # і саме її дефіцит є агрономічною подією. Але МНОЖИТИ на неї
        # сезонний Ky не можна — у параметрах продукту Ky оголошений на
        # ВЕСЬ вегетаційний період (FAO-33, табл. 1), стадії не названо
        # жодної. Тому розмір ефекту рахується сезонним відношенням.
        "detection_scope": "CRITICAL_PHASE",
        "effect_multiplier_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
        "water_method_id": З.МЕТОД_ВОДИ,
        "critical_phase_is_the_quantitative_multiplier": False,
        "detected_inside_critical_phase": True,
        # Перетин із самим еталоном оголошений числом, а не лише словом:
        # P2 мусить його побачити машиною, а не вичитати з нотатки.
        "overlaps_same_season_empirical_reference": True,
        "overlap_resolved_here": False,
        "overlap_resolution_owner": "P2 money reconciliation",
    }
    сигнали = []
    відгук = профіль.вхід(М.ВХІД_ВІДГУК_ПОЛЯ)
    if відгук.є:
        сигнали.append({
            "signal": "own_field_dry_vs_wet_contrast",
            "prior_seasons": відгук.detail.get("prior_seasons"),
            "origin_type": E.OriginType.LOCAL_ASSOCIATION,
            # Асоціація НЕ стає локальною ідентифікацією.
            "promotes_to_local_identified": False})
    альтернативи = ["other limiting factors coinciding with the dry phase",
                    "crop and variety differences between seasons"]
    якщо_сезон = фаза.get("whole_season_eta_etc")
    if якщо_сезон is not None and float(якщо_сезон) < float(відношення):
        альтернативи.append("the season as a whole was drier than the "
                            "critical phase: the deficit may sit outside "
                            "the phase that decides yield")
    # НАЙВАЖЛИВІША АЛЬТЕРНАТИВА, І ЇЇ НЕ МОЖНА ЗАМОВЧУВАТИ. Еталон екрана
    # 03 — це рівень, якого в ТОМУ САМОМУ сезоні досягли сусідні поля тієї
    # самої культури. Вони стояли під тією ж погодою, отже частина водного
    # дефіциту вже сидить усередині еталона. Частка FAO-33 і еталон не є
    # незалежними, і множення однієї на другий не є «втратою поверх
    # еталона». P1 грошей не рахує саме тому; розвʼязати перетин мусить P2.
    альтернативи.append(
        "the same-season empirical reference already embeds this season "
        "water supply for the peer fields: the FAO-33 fraction and the "
        "reference are NOT independent, and the overlap is unresolved in P1")
    оцінка = _стан(механізм, профіль, виражений, показники, сигнали,
                   [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                    профіль.вхід(М.ВХІД_ФАЗА)],
                   альтернативи,
                   нотатки=("operations are not required for this mechanism",),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                   origin=E.OriginType.DERIVED_CALCULATION,
                   пороги=(поріг,),
                   корені=_корені_погоди(профіль, фаза, True))
    # Переносність зростає з ГЛИБИНОЮ дефіциту, а не з красою числа: FAO-33
    # найнадійніша там, де дефіцит виражений, а не на межі виявлення.
    # ВАЖЛИВО: тут фазне відношення працює як ВОРОТА ДОКАЗУ ЧАСУ, а не як
    # множник. Множник — сезонний (див. нижче). Окремого сезонного порога
    # під ці ворота не вводиться навмисно: нове число було б виконавцевим,
    # а межа «наскільки глибокий дефіцит заслуговує довіри» вже оголошена
    # один раз у `пороги.py`.
    переносність = (E.TransferabilityState.ACCEPTABLE_TRANSFER if глибокий
                    else E.TransferabilityState.LIMITED_TRANSFER)
    # Вікно, пораховане від МЕДІАННОЇ дати сівби, слабше за вікно від факту,
    # і переносність це визнає, а не замовчує.
    if фаза.get("phase_evidence") != Ф.ФАКТИЧНА_СІВБА:
        переносність = E.TransferabilityState.LIMITED_TRANSFER
    # МНОЖНИК — СЕЗОННЕ відношення. Немає його — немає й числа: підставити
    # замість нього фазне означало б повернути виправлену помилку.
    сезонне = фаза.get("whole_season_eta_etc")
    return _призначити_ефект(оцінка, переносність,
                             водне_відношення=(None if сезонне is None
                                               else float(сезонне)),
                             контекст_фази={
                                 к: фаза.get(к) for к in (
                                     "critical_phase_start",
                                     "critical_phase_end",
                                     "critical_phase_days",
                                     "critical_phase_eta_etc",
                                     "critical_phase_precipitation_mm",
                                     "critical_phase_demand_mm",
                                     "phase_evidence",
                                     "critical_phase_source",
                                     "water_model_quality")})


def _межа_глибокого():
    """Межа, нижче якої водний дефіцит зветься ГЛИБОКИМ.

    Вона не нове число: це той самий оголошений поріг виявлення, відсунутий
    на пʼятнадцять пунктів відношення. Переносності FAO-33 біля самої межі
    виявлення довіряти менше, ніж при вираженому дефіциті, і саме це
    різниця між `LIMITED_TRANSFER` і `ACCEPTABLE_TRANSFER`.
    """
    return ПР.виконавця("critical_phase_eta_etc_deficit").value - 0.15


def оцінити_нерівні_опади(механізм, профіль):
    """П5 · РОЗПОДІЛ опадів усередині критичної фази, не перекіс по сезону.

    Старий П5 міряв «осінь проти весни» однаково для озимих і ярих — а в
    ярих осені в сезоні немає взагалі, тож для половини культур число
    описувало не той сезон. Нерівність, яка справді важить, живе всередині
    фази: сезон може зібрати норму опадів і все одно лишити культуру без
    води в потрібні десять діб.
    """
    фаза = _фаза(профіль)
    if not фаза:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ФАЗА,))
    суха = фаза.get("critical_phase_longest_dry_spell_days")
    діб = фаза.get("critical_phase_days")
    if суха is None or not діб:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ФАЗА,))
    поріг = ПР.виконавця("critical_phase_half_rule")
    опади = фаза.get("critical_phase_precipitation_mm")
    попит = фаза.get("critical_phase_demand_mm")
    покриття = (round(float(опади) / float(попит), 4)
                if опади is not None and попит else None)
    # Частка фази, а не кількість діб: критична фаза триває від 43 до 66
    # діб, і десять діб у короткій та довгій фазі означають різне.
    частка_сухої = round(int(суха) / float(діб), 4)
    виражений = частка_сухої >= поріг.value
    оцінка = _стан(
        механізм, профіль, виражений,
        {"indicator.critical_phase_precipitation": опади,
         "critical_phase_longest_dry_spell_days": int(суха),
         "critical_phase_dry_spell_share_of_phase": частка_сухої,
         "critical_phase_dry_spell_from": фаза.get(
             "critical_phase_dry_spell_from"),
         "critical_phase_dry_spell_to": фаза.get("critical_phase_dry_spell_to"),
         "critical_phase_days": діб,
         "critical_phase_demand_mm": попит,
         "critical_phase_rain_covers_demand": покриття,
         "autumn_versus_spring_skew_used": False,
         "measured_inside_critical_phase_not_whole_season": True},
        [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ), профіль.вхід(М.ВХІД_ФАЗА)],
        альтернативи=["soil water storage buffering the dry spell",
                      "crop phenology shifting the demand window"],
        нотатки=("same causal node as П3, different exposure: the "
                 "DISTRIBUTION of rain inside the critical phase rather "
                 "than the depth of the deficit",),
        temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
        пороги=(поріг,),
        корені=_корені_погоди(профіль, фаза))
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def оцінити_низьке_опадами(механізм, профіль):
    """П4 · експозиція, не причина. Власного ефекту не має за визначенням."""
    фаза = _фаза(профіль)
    if not фаза:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ФАЗА,))
    опади = фаза.get("critical_phase_precipitation_mm")
    попит = фаза.get("critical_phase_demand_mm")
    поріг = ПР.виконавця("critical_phase_half_rule")
    покриття = (round(float(опади) / float(попит), 4)
                if опади is not None and попит else None)
    # «Опади НИЗЬКІ» не означає «опади не покрили попит»: у богарі попит
    # майже ніколи не покривається дощем, решту дає запас профілю. На
    # когорті правило «дощ < попит» виражалось на 117 поле-роках зі 118 —
    # тобто не розрізняло нічого. Низькими звуться опади, які покрили
    # менше за половину попиту тієї самої фази.
    якщо = (покриття < поріг.value) if покриття is not None else None
    оцінка = _стан(механізм, профіль, якщо,
                   {"indicator.critical_phase_precipitation": опади,
                    "critical_phase_demand_mm": попит,
                    "critical_phase_rain_covers_demand": покриття,
                    "critical_phase_start": фаза.get("critical_phase_start"),
                    "critical_phase_end": фаза.get("critical_phase_end"),
                    "measured_inside_critical_phase_not_whole_season": True},
                   [], [профіль.вхід(М.ВХІД_ФАЗА)],
                   нотатки=("RENAME · exposure only; the causal node is "
                            "cause.water_stress",
                            "whether water was ACTUALLY limiting is answered "
                            "by cause.water_stress through critical-phase "
                            "ETa/ETc, which accounts for water stored in the "
                            "profile; rain alone does not answer it"),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                   пороги=(поріг,),
                   корені=_корені_погоди(профіль, фаза))
    return _призначити_ефект(оцінка)


def оцінити_холодний_старт(механізм, профіль):
    """П1 · холодний ґрунт на сівбі. Поріг покультурний, не один на всіх."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    t = (профіль.погода or {}).get("T_ґрунту_на_посіві")
    поріг = ПР.холодний_ґрунт(профіль.crop)
    if t is None:
        return _не_перевіряється(механізм, профіль, (М.ВХІД_ПОГОДА_СЕЗОНУ,))
    if поріг is None:
        # Порога культури в авторитеті немає. Підставити «8 °C на всіх»
        # означало б вигадати агрономічну норму, тому стан лишається
        # НЕВІДОМИМ, а не «теплим».
        оцінка = _стан(механізм, профіль, None,
                       {"indicator.soil_temperature_at_sowing": float(t),
                        "threshold_declared_for_crop": False},
                       [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                            профіль.вхід(М.ВХІД_ДАТА_СІВБИ)],
                       нотатки=("the crop has no declared soil temperature "
                                "threshold in the product authority; a "
                                "single number for every crop would be an "
                                "invented agronomic norm",),
                       temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                       origin=E.OriginType.OBSERVED_RECORD)
        return _призначити_ефект(оцінка)
    оцінка = _стан(механізм, профіль, float(t) < поріг.value,
                   {"indicator.soil_temperature_at_sowing": float(t),
                    "threshold_declared_for_crop": True},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                        профіль.вхід(М.ВХІД_ДАТА_СІВБИ)],
                   альтернативи=["seed quality", "seedbed preparation"],
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                   origin=E.OriginType.OBSERVED_RECORD,
                   пороги=(поріг,))
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def оцінити_сухий_старт(механізм, профіль):
    """П2 · сухе посівне ложе у ВІКНІ СТАРТУ, а не «осінь або весна»."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    фаза = _фаза(профіль)
    вологість = (профіль.погода or {}).get("вологість_ґрунту_середня")
    поріг_вологи = ПР.виконавця("seedbed_soil_moisture")
    вікно, дощ = ПР.сухий_старт()
    опади_старту = (фаза or {}).get("start_window_precipitation_mm")
    суха_старту = (фаза or {}).get("start_window_longest_dry_spell_days")
    якщо = (float(вологість) < поріг_вологи.value
            if вологість is not None else None)
    оцінка = _стан(механізм, профіль, якщо,
                   {"indicator.precipitation": опади_старту,
                    "indicator.soil_moisture": вологість,
                    "start_window_days": (фаза or {}).get("start_window_days"),
                    "start_window_longest_dry_spell_days": суха_старту,
                    "start_window_measured": фаза is not None},
                   [], [профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ),
                        профіль.вхід(М.ВХІД_ДАТА_СІВБИ)],
                   альтернативи=["sowing depth", "seedbed consolidation"],
                   нотатки=("the start window comes from the same daily "
                            "balance as the critical phase; the autumn / "
                            "spring season split is not used here",),
                   temporal=профіль.вхід(М.ВХІД_ПОГОДА_СЕЗОНУ).temporal,
                   origin=E.OriginType.OBSERVED_RECORD,
                   пороги=(поріг_вологи, вікно, дощ))
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


# ── ҐРУНТ ──────────────────────────────────────────────────────────────────
_ҐРУНТ_КОЛОНКА = {
    "cause.soil_acidity_constraint": ("pH_KCl", "indicator.ph_kcl"),
    "cause.phosphorus_limitation": ("P_Bray_норм", "indicator.soil_phosphorus"),
    "cause.potassium_limitation": ("K", "indicator.soil_potassium"),
    "cause.magnesium_limitation": ("Mg", "indicator.soil_magnesium"),
    "cause.sulfur_limitation": ("S", "indicator.soil_sulfur"),
    "state.soil_organic_matter": ("орг_речовина", "indicator.organic_matter"),
}


def _кислотність(механізм, профіль, лаб, історичний, нотатки):
    """Г1 · реакція ґрунту тим виміром, який авторитет справді калібрував.

    Авторитет `soil_response` веде КИСЛИЙ бік обмінною кислотністю у
    відсотках ємності (Zhang et al. 2018 · Kamprath 1970, поріг 15 %), а
    лужний — таблицею відносного врожаю по ВОДНОМУ pH (USDA-NRCS 2011).
    Жодне з цих джерел не калібрувало pH у витяжці KCl, а наша лабораторія
    дала саме його. Підставити KCl у водну таблицю означало б міряти
    сольовий вимір чужою шкалою — систематично в бік «кислотність є».
    Тому: є водень — міряємо воднем; немає водню, але є водний pH —
    міряємо ним; є лише KCl — стан лишається НЕВІДОМИМ.
    """
    значення = лаб.value or {}
    H = значення.get("H_percent")
    pH_води = значення.get("pH_H2O")
    pH_kcl = значення.get("pH_KCl")
    п = ВГ.параметри()
    водень = п["показники"]["pH"]["водень"]
    лужний_поріг = ПР.ґрунтовий("cause.soil_acidity_constraint", None, None, п)
    показники = {
        "indicator.ph_kcl": None if pH_kcl is None else float(pH_kcl),
        "exchangeable_acidity_percent_of_cec": (
            None if H is None else float(H)),
        "water_ph": None if pH_води is None else float(pH_води),
        "measured_at": лаб.detail.get("measured_at"),
        "measured_before_target_season": історичний,
        "acidity_measure_used": None,
    }
    пороги = [лужний_поріг] if лужний_поріг else []

    if H is not None:
        показники["acidity_measure_used"] = (
            "exchangeable_acidity_percent_of_cec")
        показники["acid_side_threshold_percent_of_cec"] = водень["поріг_відс"]
        виражений = float(H) >= float(водень["поріг_відс"])
        нотатки = нотатки + [
            "acid side judged by exchangeable acidity as a share of CEC, "
            "which is what the product authority calibrated; the sources "
            "themselves measure aluminium saturation and the authority "
            "says so"]
    elif pH_води is not None:
        показники["acidity_measure_used"] = "water_ph"
        виражений = None
        якщо_лужний = (лужний_поріг is not None
                       and float(pH_води) > лужний_поріг.value)
        if якщо_лужний:
            виражений = True
            нотатки = нотатки + [
                "alkaline side: water pH above the declared start of "
                "alkaline damage"]
        else:
            # Кислий бік без водню джерело веде ТАБЛИЦЕЮ відносного врожаю
            # по культурі, а не порогом. Таблиця дає розмір, не межу
            # «є / немає», тому стан лишається невідомим, а не нульовим.
            нотатки = нотатки + [
                "acid side without exchangeable acidity: the authority "
                "reads a relative-yield table by crop, not a presence "
                "threshold, so presence stays UNKNOWN rather than absent"]
    else:
        показники["acidity_measure_used"] = "kcl_ph_only"
        виражений = None
        нотатки = нотатки + [
            "only KCl pH is available. Neither authority source calibrated "
            "the KCl extraction: the acid side is calibrated on exchangeable "
            "acidity and the alkaline side on water pH. Reading a KCl value "
            "against a water-pH table would bias the answer towards "
            "«acidity present», so the state stays UNKNOWN"]
    return виражений, показники, пороги, нотатки


def оцінити_хімію(механізм, профіль):
    """Г1 · Г3 · Г4 · Г5 · Г6 · Г7 — рівень показника ґрунту проти авторитету.

    Поріг НЕ константа цього модуля. Для калію й магнію він рахується від
    ємності обміну саме цього поля, для фосфору — від групи культури, і в
    обох випадках його дає `відгук_ґрунту.критичний_рівень()`, тобто той
    самий авторитет, яким користується решта продукту.
    """
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    колонка, показник = _ҐРУНТ_КОЛОНКА[механізм.canonical_id]
    лаб = профіль.вхід(М.ВХІД_ЛАБОРАТОРІЯ)
    історичний = bool(лаб.detail.get("measured_before_target_season"))
    нотатки = ["measured value establishes a STATE; it does not by itself "
               "prove a historical yield loss"]
    if not історичний:
        нотатки.append(
            "laboratory sample is not earlier than the target season: it "
            "serves as CONTEXT for this season, not as a measured historical "
            "state")

    if механізм.canonical_id == "cause.soil_acidity_constraint":
        виражений, показники, пороги, нотатки = _кислотність(
            механізм, профіль, лаб, історичний, нотатки)
    else:
        значення = (лаб.value or {}).get(колонка)
        if значення is None:
            return _не_перевіряється(механізм, профіль, (М.ВХІД_ЛАБОРАТОРІЯ,))
        поріг = ПР.ґрунтовий(механізм.canonical_id, профіль.crop,
                             (лаб.value or {}).get("ЄКО"))
        if поріг is None:
            # Поріг залежить від ємності, а ємності в протоколі немає.
            # «Немає порога» не означає «рівень достатній».
            показники = {показник: float(значення),
                         "threshold_resolved": False,
                         "cec": (лаб.value or {}).get("ЄКО")}
            виражений, пороги = None, []
            нотатки.append(
                "the authority derives this threshold from the field cation "
                "exchange capacity, and CEC is not in the protocol: no "
                "threshold means the state is UNKNOWN, not sufficient")
        else:
            виражений = float(значення) < поріг.value
            пороги = [поріг]
            показники = {показник: float(значення),
                         "threshold_resolved": True,
                         "threshold_value": поріг.value,
                         "threshold_basis": поріг.note,
                         "cec": (лаб.value or {}).get("ЄКО"),
                         "measured_at": лаб.detail.get("measured_at"),
                         "measured_before_target_season": історичний}

    оцінка = _стан(механізм, профіль, виражений, показники, [], [лаб],
                   альтернативи=["other nutrients co-limiting",
                                 "within-field variability of the protocol"],
                   нотатки=нотатки, temporal=лаб.temporal,
                   origin=E.OriginType.DIRECT_MEASUREMENT, пороги=пороги)
    # Пізніша проба переносності не отримує: контекст не є історичним станом.
    переносність = (E.TransferabilityState.ACCEPTABLE_TRANSFER if історичний
                    else E.TransferabilityState.LIMITED_TRANSFER)
    return _призначити_ефект(оцінка, переносність)


# ── РОТАЦІЯ · ДВА РІЗНІ ПОРУШЕННЯ ─────────────────────────────────────────

def _корінь_ротації(профіль, рот):
    час = профіль.вхід(М.ВХІД_РОТАЦІЯ).temporal
    return (Корінь("practice.crop_sequence", 1, "presence_flag", temporal=час,
                   detail={"predecessors": list(рот.get("predecessors") or ()),
                           "horizon_seasons": len(
                               рот.get("predecessors") or ())}),)


def оцінити_монокультуру(механізм, профіль):
    """Т3 · скільки сезонів ПОСПІЛЬ на полі стояла та сама культура."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    рот = профіль.вхід(М.ВХІД_РОТАЦІЯ).value or {}
    попередники = list(рот.get("predecessors") or ())
    поспіль = 0
    for п in попередники:
        if п == профіль.crop:
            поспіль += 1
        else:
            break
    поріг = ПР.виконавця("consecutive_same_crop_seasons")
    оцінка = _стан(механізм, профіль, поспіль >= поріг.value,
                   {"indicator.consecutive_crop_years": поспіль,
                    "predecessor_horizon_seasons": len(попередники),
                    "declared_predecessors": sum(
                        1 for п in попередники if п is not None),
                    "measures": "LENGTH_OF_UNBROKEN_SAME_CROP_RUN"},
                   [], [профіль.вхід(М.ВХІД_РОТАЦІЯ)],
                   альтернативи=["pathogen pressure unrelated to rotation",
                                 "variety susceptibility"],
                   нотатки=("a breached rotation rule is a VIOLATION; it does "
                            "not by itself establish a historical effect",
                            "Т3 and Т4 are different violations: this row "
                            "counts the unbroken run, Т4 measures the "
                            "distance back to the previous appearance"),
                   temporal=профіль.вхід(М.ВХІД_РОТАЦІЯ).temporal,
                   пороги=(поріг,), корені=_корінь_ротації(профіль, рот))
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def оцінити_інтервал_повернення(механізм, профіль):
    """Т4 · через скільки сезонів культура повернулась на те саме поле.

    Це ІНШЕ порушення, ніж монокультура. Соняшник через два сезони на те
    саме поле порушує інтервал повернення, не будучи монокультурою; дві
    кукурудзи поспіль порушують монокультуру при інтервалі один. Міряти їх
    одним числом означало б оголосити два рядки crosswalk одним.
    """
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    рот = профіль.вхід(М.ВХІД_РОТАЦІЯ).value or {}
    попередники = list(рот.get("predecessors") or ())
    інтервал = None
    for крок, п in enumerate(попередники, 1):
        if п == профіль.crop:
            інтервал = крок
            break
    поріг = ПР.виконавця("crop_return_interval_seasons")
    горизонт = len(попередники)
    оголошених = sum(1 for п in попередники if п is not None)
    якщо = None
    if інтервал is not None:
        якщо = інтервал < поріг.value
    elif оголошених >= горизонт and горизонт >= поріг.value:
        # Культура в усьому оголошеному горизонті не зустрілась, і горизонт
        # не коротший за поріг: порушення справді відсутнє, а не невідоме.
        якщо = False
    нотатки = ["Т4 measures the DISTANCE back to the previous appearance of "
               "this crop, not the length of an unbroken run"]
    if якщо is None:
        нотатки.append(
            "the operation journal carries only %d predecessor seasons and "
            "%d of them are declared: a return interval longer than the "
            "horizon is NOT MEASURED, which is not the same as absent"
            % (горизонт, оголошених))
    оцінка = _стан(механізм, профіль, якщо,
                   {"indicator.crop_return_interval": інтервал,
                    "predecessor_horizon_seasons": горизонт,
                    "declared_predecessors": оголошених,
                    "measures": "DISTANCE_TO_PREVIOUS_APPEARANCE"},
                   [], [профіль.вхід(М.ВХІД_РОТАЦІЯ)],
                   альтернативи=["pathogen pressure unrelated to rotation",
                                 "variety susceptibility"],
                   нотатки=tuple(нотатки),
                   temporal=профіль.вхід(М.ВХІД_РОТАЦІЯ).temporal,
                   пороги=(поріг,), корені=_корінь_ротації(профіль, рот))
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


# ── ОПЕРАЦІЇ ──────────────────────────────────────────────────────────────
_СЛОВА_ОРАНКИ = ("оран", "плуг")


def _чи_оранка(операції):
    return any(any(слово in str(о).lower() for слово in _СЛОВА_ОРАНКИ)
               for о in (операції or ()))


def оцінити_оранку(механізм, профіль):
    """Т7 · ЧАСТА оранка в історії поля, а не один записаний сезон.

    Канонічне порушення зветься `violation.frequent_inversion_tillage`:
    частота сидить у самій тожсамості. Один сезон із оранкою в журналі є
    записом практики, а не частотою — у знаменнику нічого немає. Тому
    міряється частка сезонів із оранкою серед записаних, а менш ніж на
    трьох сезонах механізм лишається НЕ ПЕРЕВІРЯЄТЬСЯ.
    """
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    історія = профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ).value or ()
    мінімум = ПР.виконавця("inversion_tillage_min_seasons")
    частка_поріг = ПР.виконавця("inversion_tillage_share")
    з_оранкою = [з for з in історія if _чи_оранка(з.get("tillage"))]
    якщо_цей = _чи_оранка((профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).value or {}).get(
        "обробіток"))
    показники = {
        "indicator.ploughing_share": (round(len(з_оранкою) / float(len(історія)), 4)
                                      if історія else None),
        "seasons_with_tillage_record": len(історія),
        "seasons_with_inversion_tillage": len(з_оранкою),
        "inversion_tillage_seasons": [з["season"] for з in з_оранкою],
        "target_season_has_inversion_tillage": якщо_цей,
        "history_up_to_target_season_only": True,
        "measures": "FREQUENCY_ACROSS_RECORDED_HISTORY",
    }
    if len(історія) < мінімум.value:
        оцінка = _стан(механізм, профіль, None, показники, [],
                       [профіль.вхід(М.ВХІД_ОПЕРАЦІЇ),
                        профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ)],
                       нотатки=("frequency needs a denominator: %d recorded "
                                "tillage seasons is below the declared "
                                "minimum of %d, so FREQUENT inversion "
                                "tillage is NOT MEASURED — which is not the "
                                "same as absent"
                                % (len(історія), мінімум.value),),
                       temporal=профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ).temporal,
                       origin=E.OriginType.OBSERVED_RECORD,
                       пороги=(мінімум, частка_поріг),
                       корені=_корінь_оранки(профіль, історія))
        return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)
    частка = len(з_оранкою) / float(len(історія))
    оцінка = _стан(механізм, профіль, частка >= частка_поріг.value,
                   показники, [],
                   [профіль.вхід(М.ВХІД_ОПЕРАЦІЇ),
                    профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ)],
                   альтернативи=["compaction from traffic rather than from "
                                 "inversion tillage",
                                 "one deep loosening pass recorded under the "
                                 "same word"],
                   нотатки=("a frequent practice is a VIOLATION of the "
                            "tillage rule, not a proven structural "
                            "degradation effect",),
                   temporal=профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ).temporal,
                   origin=E.OriginType.OBSERVED_RECORD,
                   пороги=(мінімум, частка_поріг),
                   корені=_корінь_оранки(профіль, історія))
    return _призначити_ефект(оцінка, E.TransferabilityState.LIMITED_TRANSFER)


def _корінь_оранки(профіль, історія):
    час = профіль.вхід(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ).temporal
    return (Корінь("practice.tillage_system", 1, "presence_flag", temporal=час,
                   detail={"recorded_seasons": len(історія),
                           "seasons": [з.get("season") for з in історія]}),)


def оцінити_баланс(механізм, профіль):
    """Т5 · ПОКАЗНИК. І це не баланс: винесення в журналі не оголошене."""
    бракує = профіль.бракує(механізм)
    if бракує:
        return _не_перевіряється(механізм, профіль, бракує)
    журнал = профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).value or {}
    оцінка = _стан(механізм, профіль, None,
                   {"indicator.phosphorus_balance": журнал.get("P2O5_кг_га"),
                    "indicator.potassium_balance": журнал.get("K2O_кг_га"),
                    "removal_side_declared": False},
                   [], [профіль.вхід(М.ВХІД_ОПЕРАЦІЇ)],
                   нотатки=("balance is an INDICATOR; removal arithmetic is "
                            "not a yield effect",
                            "the journal declares what was APPLIED; the "
                            "removal side is not declared, so this row is "
                            "the application record and not a computed "
                            "balance"),
                   temporal=профіль.вхід(М.ВХІД_ОПЕРАЦІЇ).temporal,
                   origin=E.OriginType.OBSERVED_RECORD)
    оцінка.effect_class = E.EffectEvidenceClass.NOT_APPLICABLE
    return оцінка


def оцінити_MOA(механізм, профіль):
    """Т6 · вимагає журналу захисту з оголошеними MOA. Його в знімку немає."""
    return _не_перевіряється(
        механізм, профіль, (М.ВХІД_ЖУРНАЛ_MOA,),
        нотатки=("the operation journal exists, but mode-of-action records "
                 "are not declared in it at all: saying «no journal» would "
                 "name the wrong absence",))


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
    ("Т3", "cause.rotation_biological_pressure"): оцінити_монокультуру,
    ("Т4", "cause.rotation_biological_pressure"): оцінити_інтервал_повернення,
    ("Т1", "signal.crop_field_mismatch"): оцінити_сигнал,
    ("Т2", "signal.crop_massif_underperformance"): оцінити_сигнал,
    ("Т5", "indicator.phosphorus_balance"): оцінити_баланс,
    ("Т6", "cause.resistance_selection_pressure"): оцінити_MOA,
    ("Т7", "cause.inversion_tillage_structure_degradation"): оцінити_оранку,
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


def специфікація():
    """Машиночитний опис оцінювача — для звіту й для сторожі."""
    return {
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "thresholds": ПР.специфікація(),
        "external_effects": З.специфікація(),
        "critical_phase_seam": Ф.специфікація(),
        "indicator_origins": dict(sorted(ПОХОДЖЕННЯ_ПОКАЗНИКА.items())),
        "derived_origins_require_parent_claims": sorted(ПОХІДНІ_ПОХОДЖЕННЯ),
        "water_detected_inside_critical_phase": True,
        "water_effect_multiplier_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
        "water_method_id": З.МЕТОД_ВОДИ,
        "seasonal_ky_applied_to_phase_only_ratio": False,
        "critical_phase_is_the_quantitative_multiplier": False,
        "critical_phase_role": "exposure detection and timing evidence; the "
                               "transferability gate reads its depth, the "
                               "effect size does not",
        "autumn_versus_spring_skew_used": False,
        "rotation_evaluators": {
            "Т3": "LENGTH_OF_UNBROKEN_SAME_CROP_RUN",
            "Т4": "DISTANCE_TO_PREVIOUS_APPEARANCE"},
        "inversion_tillage_measures": "FREQUENCY_ACROSS_RECORDED_HISTORY",
        "causes_with_a_numeric_effect_path": sorted(З.доступні()),
        "money_booked_here": False,
    }
