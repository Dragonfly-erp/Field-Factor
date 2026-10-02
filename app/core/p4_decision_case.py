# -*- coding: utf-8 -*-
"""Рантайм-артефакт Decision Case P4 · незмінний, валідований при побудові.

ЩО ЦЕ. Один машинний запис однієї справи рішення P4: яка роль, яке джерело,
яке зерно й опора, які канонічні claims, який агрономічний висновок, які
шви архітектури задіяні, які шари заблоковані й чим саме. Форма — рівно та,
яку вимагає `FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1` §7.3.

ЧОГО ТУТ НЕМА НАВМИСНО.

  * **жодного нового статусного словника.** `BLOCKED`, `UNKNOWN`, `MISSING`,
    `INVALID`, `NOT YET EXECUTED` із контракту §7.5 відображені на наявні
    `DataState` і `MissingReason` Блоку 4. Контрактна назва великими літерами
    машинного enum не створює — закон §7.5;
  * **жодного власного оголошення `semantic_type` і `historical_money_role`.**
    Вони читаються з реєстру через `CanonicalClaim`. Друге оголошення було б
    другою правдою про той самий ID;
  * **жодної копії семантики claim.** Шар посилається на `claim_id`, а не
    переписує собі його координати;
  * **`PASS` / `HOLD` / `FAIL` НЕ є полем.** Вихід P4 — похідне читання
    структури (`p4_vertical_slice.ExitGate`), а не збережений ярлик. §24 GO і
    §17 контракту прямо забороняють заводити enum лише під ці три слова.

ЩО ТУТ Є НОВЕ Й ЧОМУ ЦЕ НЕ ПОРУШЕННЯ §7.5.

  * `CaseRole` — `PRIMARY` / `AUXILIARY_COVERAGE`. Це не координата стану
    даних, а тожсамість РОЛІ справи, якої вимагає `DEC-018` і §7.3. Наявного
    словника ролей у репозиторії немає; контракт називає обидва значення
    поіменно й вимагає їх розрізняти;
  * `SoilSupport` — чотири опори `DECISION_CASE_CONTRACT_V1` §9. Теж не
    статус: це властивість спостереження, яку залочений контракт називає
    чотирма іменами. §3.1 протоколу готовності вимагає відобразити її на
    наявний словник «де він є» — його немає;
  * `Шов` — ідентифікатори архітектурних швів із §17.1. Потрібні, щоб
    інваріант покриття `DEC-018` був машинним, а не фразою в прозі.

Агрономічний словник рішення НЕ вводиться: беруться статуси самого
`app/core/liming.py` (`вапнування`, `без вапнування`, `на межі`, `тримати`,
`вапнування · норма не визначена`).

Джерела влади:
  docs/product/FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1.md
  docs/product/FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1.md
  docs/product/FIELDFACTOR_DECISION_CASE_CONTRACT_V1.md  §9, §10
  docs/product/FIELDFACTOR_OWNER_DECISION_LOG.md         DEC-016 · DEC-018
"""
import decimal
import json
import re
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core import canonical_claims as C
from app.core import canonical_registry as R
from app.core import evidence_runtime as E

__all__ = [
    "P4Error", "CaseError", "CaseRole", "SoilSupport", "Шов",
    "ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ", "ДОЗВОЛЕНІ_РОЛІ", "ДОЗВОЛЕНІ_ОПОРИ",
    "ДОЗВОЛЕНІ_ШВИ", "Blocker", "Area", "ParameterUse", "Rheostat",
    "ProductConversion", "CostComponent", "ActionCost", "Alternative",
    "VerificationPlan", "SpatialSeam", "ZoneResult", "DecisionCase",
    "canonical_json", "ФАЗА",
    "ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ", "назвав_величину",
]

_перевір = E.ensure_in_vocabulary
D = decimal.Decimal


class P4Error(Exception):
    """Порушення контракту P4."""


class CaseError(P4Error):
    """Структура Decision Case суперечить контракту — побудова не відбувається."""


# ── РОЛЬ СПРАВИ · DEC-018 ────────────────────────────────────────────
class CaseRole:
    PRIMARY = "PRIMARY"
    AUXILIARY_COVERAGE = "AUXILIARY_COVERAGE"


ДОЗВОЛЕНІ_РОЛІ: frozenset = frozenset({CaseRole.PRIMARY,
                                       CaseRole.AUXILIARY_COVERAGE})


# ── ПРОСТОРОВА ОПОРА ҒРУНТУ · DECISION_CASE_CONTRACT_V1 §9 ───────────
#
# Опора приходить із ПРОВЕНАНСУ, а не з лічби записів. Одна явна зона
# лишається `ZONE_SAMPLED` (§4.2 контракту зрізу, NC-05 протоколу).
class SoilSupport:
    NONE = "NONE"
    FIELD_COMPOSITE = "FIELD_COMPOSITE"
    ZONE_SAMPLED = "ZONE_SAMPLED"
    GRID_OR_POINT_SAMPLED = "GRID_OR_POINT_SAMPLED"


ДОЗВОЛЕНІ_ОПОРИ: frozenset = frozenset({
    SoilSupport.NONE, SoilSupport.FIELD_COMPOSITE, SoilSupport.ZONE_SAMPLED,
    SoilSupport.GRID_OR_POINT_SAMPLED,
})

# Опора → зерно claim. Явного правила переходу без цього не буде, а тихого
# переходу зерна Блок 4 не дозволяє (E5-28).
ЗЕРНО_ОПОРИ: Dict[str, str] = {
    SoilSupport.FIELD_COMPOSITE: E.Grain.FIELD,
    SoilSupport.ZONE_SAMPLED: E.Grain.ZONE,
    SoilSupport.GRID_OR_POINT_SAMPLED: E.Grain.SAMPLE,
}


# ── ШВИ АРХІТЕКТУРИ · §17.1 ──────────────────────────────────────────
class Шов:
    ЗАСТОСОВНІСТЬ_ДІЇ = "action_applicability"
    ТЕОРЕТИЧНА_ПОТРЕБА = "theoretical_requirement"
    ПРАКТИЧНА_НОРМА = "practical_rate"
    РЕОСТАТ = "rheostat_constraint"
    ПЕРЕВІД_У_ПРОДУКТ = "product_conversion"
    ВАРТІСТЬ_ДІЇ = "action_cost"


# Обовʼязкові АКТИВНІ шви, що належать P4. Інваріант покриття `DEC-018`
# рахується саме на цій множині й ні на якій іншій.
ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ: frozenset = frozenset({
    Шов.ЗАСТОСОВНІСТЬ_ДІЇ, Шов.ТЕОРЕТИЧНА_ПОТРЕБА, Шов.ПРАКТИЧНА_НОРМА,
    Шов.РЕОСТАТ, Шов.ПЕРЕВІД_У_ПРОДУКТ, Шов.ВАРТІСТЬ_ДІЇ,
})

ДОЗВОЛЕНІ_ШВИ: frozenset = ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ

# Залочений `DECISION_CASE_CONTRACT_V1` §8: вимога `low / central / high /
# horizon` типізованим блокером НЕ знімається — вона переїжджає в
# `required_inputs` блокера разом із ефект-моделлю. «Шар або віддає всі
# чотири, або не віддає нічого й називає, чого саме бракує. Третього стану
# немає.» Отже економічний шов, що назвав три з чотирьох, контракт порушує, і
# перевіряти це мусить машина, а не уважність автора.
ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ: Tuple[str, ...] = (
    "low", "central", "high", "horizon",
)

# Величина мусить бути названа ОКРЕМИМ токеном. Перевірка підрядком пускала б
# `workflow` за `low`, `centrality` за `central`, `highlight` за `high` і
# `horizontal` за `horizon` — тобто звітувала б про виконання §8 там, де
# жодної з чотирьох величин не названо.
_ТОКЕН = re.compile(r"[^a-z0-9]+")


def назвав_величину(величина: str, рядки) -> bool:
    """Чи названа економічна величина окремим токеном, а не підрядком."""
    return any(величина in _ТОКЕН.split((рядок or "").lower())
               for рядок in рядки)

_ФАЗА = re.compile(r"^P(?:[0-9]|1[0-2])$")


def ФАЗА(значення: str) -> str:
    """Назва фази дорожньої карти. Нового словника це не створює."""
    if not _ФАЗА.match(значення or ""):
        raise CaseError("owner_phase %r не є фазою дорожньої карти P0…P12"
                        % (значення,))
    return значення


# ── БЛОКЕР · §7.4 ────────────────────────────────────────────────────

@dataclass(frozen=True)
class Blocker:
    """Заблокований шар, придатний до машинного огляду.

    Проза-TODO заборонена: `blocker_reason` — значення `MissingReason`
    Блоку 4, `data_state` — значення `DataState`, і без названих
    `required_inputs` блокер не будується. «Колись зробимо» без переліку
    входів — це не блокер, а відкладена порожнеча.
    """
    blocker_reason: str
    data_state: str
    required_inputs: Tuple[str, ...]
    grain: str
    note: str
    component: Optional[str] = None
    owner_phase: Optional[str] = None
    evidence_note: Optional[str] = None

    def __post_init__(self):
        _перевір(self.blocker_reason, E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ,
                 "blocker_reason")
        _перевір(self.data_state, E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ, "data_state")
        _перевір(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        if self.data_state in E.СТАНИ_ДАНИХ_ПРИДАТНІ:
            raise CaseError(
                "блокер із data_state = %s: придатні дані шар не блокують "
                "(E5-1)" % self.data_state)
        if not isinstance(self.required_inputs, tuple):
            raise CaseError("required_inputs мусить бути кортежем")
        if not self.required_inputs or not all(
                (x or "").strip() for x in self.required_inputs):
            raise CaseError(
                "блокер без названих required_inputs: що саме розблокує шар — "
                "обовʼязкове (§7.4). Проза-TODO не блокер")
        if not (self.note or "").strip():
            raise CaseError("блокер без note (§7.4)")
        if self.owner_phase is not None:
            ФАЗА(self.owner_phase)


# ── ПЛОЩА · §6.6 · AREA VALUE MUST CARRY SOURCE / GRAIN / PURPOSE ────

@dataclass(frozen=True)
class Area:
    """Площа — теж вхід із провенансом. Без джерела, зерна й призначення
    облікова площа поля й площа полігона зони змішались би тихо."""
    value: E.NumericValue
    unit: str
    source: str
    grain: str
    purpose: str

    def __post_init__(self):
        _перевір(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        if not isinstance(self.value, E.NumericValue):
            raise CaseError("Area.value мусить бути NumericValue")
        for назва in ("unit", "source", "purpose"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("Area без %s (§6.6)" % назва)


# ── ВИКОРИСТАНИЙ ПАРАМЕТР · §10.3 ────────────────────────────────────

@dataclass(frozen=True)
class ParameterUse:
    """Один використаний параметр методу з ЙОГО справжньою областю.

    `scope` і `approval_state` беруться з артефакту й індексу авторитету, не
    з бажання рантайму. `FARM-SCOPED PARAMETER != UNIVERSAL DEFAULT` (§10.4).
    """
    parameter_id: str
    section: str
    scope: str
    status: str
    approval_state: str
    owner_path: str
    version_value: Optional[str]
    content_sha256: str
    source_note: str

    def __post_init__(self):
        for назва in ("parameter_id", "section", "scope", "status",
                      "approval_state", "owner_path", "content_sha256",
                      "source_note"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("ParameterUse без %s" % назва)
        if self.scope == "UNIVERSAL" and self.approval_state != "OWNER_APPROVED":
            raise CaseError(
                "параметр оголошений UNIVERSAL без OWNER_APPROVED: "
                "універсальність без затвердження — вигадана влада (§10.3)")

    @property
    def is_universal_approved(self) -> bool:
        return (self.scope == "UNIVERSAL"
                and self.approval_state == "OWNER_APPROVED")


# ── РЕОСТАТ · §10.2 ──────────────────────────────────────────────────

@dataclass(frozen=True)
class Rheostat:
    """Реостат дії: межа, стоп-умова, причина, провенанс параметра."""
    action_canonical_id: str
    parameter: str
    unit: str
    working_value: E.NumericValue
    upper_bound: E.NumericValue
    bound_intervened: bool
    stop_condition: Optional[str]
    reason_code: str
    reason_text: str
    parameters: Tuple[ParameterUse, ...]
    uncertainty: Optional[str] = None

    def __post_init__(self):
        R.get_entity(self.action_canonical_id)
        for назва in ("parameter", "unit", "reason_code", "reason_text"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("Rheostat без %s (§10.2)" % назва)
        if not isinstance(self.parameters, tuple) or not self.parameters:
            raise CaseError(
                "реостат без провенансу параметрів: межа без авторитету — "
                "вигадана влада (§10.3)")
        if self.bound_intervened and not self.upper_bound.is_known:
            raise CaseError("межа втрутилась, а значення межі невідоме")


# ── ПЕРЕВІД У ПРОДУКТ · §12.8 ────────────────────────────────────────

@dataclass(frozen=True)
class ProductConversion:
    """CaCO₃-еквівалент → продукт. Хімія — ТІЛЬКИ з канонічного паспорта.

    `PRICE-SOURCE CHEMISTRY MUST NOT OVERWRITE CANON PRODUCT-PASSPORT
    CHEMISTRY` (§12.8). Тому тут обовʼязкове джерело хімії, і воно
    перевіряється на побудові, а не в комментарі.
    """
    product: str
    cce_percent: E.NumericValue
    chemistry_authority: str
    chemistry_source: str
    chemistry_status: str
    product_rate: E.NumericValue
    rate_unit: str
    price_chemistry_seen: Optional[str] = None

    ДОЗВОЛЕНИЙ_АВТОРИТЕТ_ХІМІЇ = "CANON_PRODUCT_PASSPORT"

    def __post_init__(self):
        if self.chemistry_authority != self.ДОЗВОЛЕНИЙ_АВТОРИТЕТ_ХІМІЇ:
            raise CaseError(
                "хімія продукту з авторитету %r: склад і CCE належать "
                "канонічному паспорту продукту, а не джерелу ціни (§12.8)"
                % (self.chemistry_authority,))
        for назва in ("product", "chemistry_source", "chemistry_status",
                      "rate_unit"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("ProductConversion без %s" % назва)


# ── ВАРТІСТЬ ДІЇ · §12 ───────────────────────────────────────────────

_ЗАБОРОНЕНІ_КОМПОНЕНТИ = ("FULL_TOTAL", "TOTAL", "FULL_TOTAL_ACTION_COST",
                          "ПОВНА", "ПОВНА_ВАРТІСТЬ")


@dataclass(frozen=True)
class CostComponent:
    """Одна компонента вартості дії. Повної вартості тут не буває нікде."""
    component: str
    amount: E.NumericValue
    currency: str
    rate: Optional[E.NumericValue] = None
    rate_unit: Optional[str] = None
    area: Optional[Area] = None
    price: Optional[E.NumericValue] = None
    price_unit: Optional[str] = None
    price_date: Optional[str] = None
    price_source: Optional[str] = None
    blocker: Optional[Blocker] = None

    def __post_init__(self):
        if not (self.component or "").strip():
            raise CaseError("CostComponent без назви компоненти")
        if self.component.upper() in _ЗАБОРОНЕНІ_КОМПОНЕНТИ:
            raise CaseError(
                "компонента названа %r: `COMPONENT COST != FULL TOTAL COST` "
                "(§12.6). Повної вартості дії P4 не оголошує" % self.component)
        if not (self.currency or "").strip():
            raise CaseError("вартість без валюти — не число (Блок 3 §5)")
        if self.amount.is_known:
            if self.blocker is not None:
                raise CaseError(
                    "компонента має і число, і блокер: або порахована, або "
                    "заблокована")
            бракує = [н for н in ("rate", "area", "price", "price_date",
                                  "price_source")
                      if getattr(self, н) is None]
            if бракує:
                raise CaseError(
                    "порахована компонента без %s: число без провенансу не "
                    "трасується (§12.3)" % ", ".join(бракує))
            if not self.area.value.is_known:
                raise CaseError("порахована компонента з невідомою площею")
        else:
            if self.blocker is None:
                raise CaseError(
                    "невідома компонента без блокера: `MISSING COST INPUT != "
                    "ZERO` вимагає сказати, чого бракує (§12.6, §12.7)")
            if self.blocker.component != self.component:
                raise CaseError(
                    "блокер указує на компоненту %r, а стоїть на %r"
                    % (self.blocker.component, self.component))


@dataclass(frozen=True)
class ActionCost:
    """Набір компонент. Поля «повна вартість» тут немає за побудовою."""
    components: Tuple[CostComponent, ...]
    declared_scope: str = "COMPONENT_ONLY"

    def __post_init__(self):
        if not isinstance(self.components, tuple) or not self.components:
            raise CaseError("ActionCost без компонент")
        if self.declared_scope != "COMPONENT_ONLY":
            raise CaseError(
                "declared_scope = %r: доки авторитет семантики вартості не "
                "назве обовʼязковий набір компонент, P4 оголошує лише "
                "компоненти (§12.2, §12.4)" % (self.declared_scope,))
        назви = [к.component for к in self.components]
        if len(set(назви)) != len(назви):
            raise CaseError("дубль компоненти вартості: %s" % назви)

    @property
    def declares_full_total(self) -> bool:
        """Завжди `False`. Властивість існує, щоб сторожа могла це довести."""
        return False

    @property
    def known(self) -> Tuple[CostComponent, ...]:
        return tuple(к for к in self.components if к.amount.is_known)

    @property
    def blocked(self) -> Tuple[CostComponent, ...]:
        return tuple(к for к in self.components if not к.amount.is_known)


# ── АЛЬТЕРНАТИВНІ ПОЯСНЕННЯ · §5.3 ───────────────────────────────────

@dataclass(frozen=True)
class Alternative:
    """Матеріально можливе альтернативне пояснення, підперте доказом або
    лишене доказом відкритим. Фіксованої кількості немає: 0, 1, 2 чи більше
    — усе законно залежно від доказу (§5.3, §8)."""
    label: str
    evidence_note: str
    data_state: str
    finding_state: str
    discriminating_input: Optional[str] = None

    def __post_init__(self):
        _перевір(self.data_state, E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ, "data_state")
        _перевір(self.finding_state, E.ДОЗВОЛЕНІ_ЗНАХІДКИ, "finding_state")
        for назва in ("label", "evidence_note"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("Alternative без %s" % назва)


# ── ПЛАН ПЕРЕВІРКИ · §14 ─────────────────────────────────────────────

@dataclass(frozen=True)
class VerificationPlan:
    """Майбутня перевірка. Числового ΔpH тут немає й бути не може (§14.3).

    Інваріант §14.4: спостережений результат без фактичного виконання
    неможливий. Це структурна вимога, не новий enum.
    """
    what_to_measure: str
    when_rule: str
    success_criterion: str
    criterion_kind: str = "QUALITATIVE_RULE_BASED"
    actual_execution: Optional[str] = None
    observed_result: Optional[str] = None

    def __post_init__(self):
        for назва in ("what_to_measure", "when_rule", "success_criterion",
                      "criterion_kind"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("VerificationPlan без %s (§14.1)" % назва)
        if self.criterion_kind != "QUALITATIVE_RULE_BASED":
            raise CaseError(
                "criterion_kind = %r: числовий критерій стає чинним лише з "
                "окремим авторитетом методу / доказу (§14.3)"
                % (self.criterion_kind,))
        if self.observed_result is not None and self.actual_execution is None:
            raise CaseError(
                "спостережений результат без фактичного виконання (§14.4)")


# ── ПРОСТОРОВИЙ ШОВ · §11 ────────────────────────────────────────────

@dataclass(frozen=True)
class SpatialSeam:
    """Просторова застосовність. Фінального `ZONAL` P4 не віддає (§11)."""
    support: str
    applicable_units: int
    total_units: int
    note: str
    final_zonal: bool = False
    interpolated: bool = False

    def __post_init__(self):
        _перевір(self.support, ДОЗВОЛЕНІ_ОПОРИ, "soil_spatial_support")
        if self.final_zonal:
            raise CaseError("P4 не віддає фінального ZONAL (§11, §15.17)")
        if self.interpolated:
            raise CaseError(
                "інтерполяція вимагає затвердженого методу; затвердженого "
                "методу інтерполяції ґрунту не існує (§4.5)")
        if self.total_units <= 0:
            raise CaseError("просторовий шов без жодної одиниці опори")
        if not 0 <= self.applicable_units <= self.total_units:
            raise CaseError("applicable_units поза межами total_units")
        if not (self.note or "").strip():
            raise CaseError("SpatialSeam без note")


# ── РЕЗУЛЬТАТ НА ОДИНИЦІ ОПОРИ ───────────────────────────────────────

@dataclass(frozen=True)
class ZoneResult:
    """Результат на одній одиниці просторової опори.

    `unit_ref` — БЕЗПЕЧНЕ посилання (номер зони в межах справи). Справжній
    код поля чи зони тут не зʼявляється ніколи: `CLAUDE.md` і §16.3
    протоколу готовності.
    """
    unit_ref: str
    support: str
    grain: str
    area: Area
    claim_ids: Tuple[str, ...]
    liming_decision: str
    decision_basis: str
    norm_source: Optional[str]
    theoretical_caco3: E.NumericValue
    theoretical_interval: Optional[Tuple[str, str]]
    practical_rate: E.NumericValue
    rheostat: Optional[Rheostat]
    conversion: Optional[ProductConversion]
    cost: Optional[ActionCost]
    blockers: Tuple[Blocker, ...] = ()
    flags: Tuple[str, ...] = ()

    def __post_init__(self):
        _перевір(self.support, ДОЗВОЛЕНІ_ОПОРИ, "soil_spatial_support")
        _перевір(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        if not (self.unit_ref or "").strip():
            raise CaseError("ZoneResult без безпечного посилання")
        if not isinstance(self.claim_ids, tuple) or not self.claim_ids:
            raise CaseError("ZoneResult без жодного claim")
        for назва in ("liming_decision", "decision_basis"):
            if not (getattr(self, назва) or "").strip():
                raise CaseError("ZoneResult без %s" % назва)
        if self.practical_rate.is_known and self.practical_rate.amount > 0:
            if self.conversion is None:
                raise CaseError(
                    "норма продукту без переводу в продукт: без CCE числа "
                    "немає (§12.8)")
            if self.rheostat is None:
                raise CaseError(
                    "норма продукту без реостата: межа, стоп-умова й причина "
                    "обовʼязкові (§10.2)")

    @property
    def action_applicable(self) -> bool:
        return self.practical_rate.is_known and self.practical_rate.amount > 0

    @property
    def seams(self) -> frozenset:
        """Які обовʼязкові АКТИВНІ шви задіяла саме ця одиниця."""
        s = set()
        if not self.action_applicable:
            return frozenset()
        s.add(Шов.ЗАСТОСОВНІСТЬ_ДІЇ)
        if self.theoretical_caco3.is_known and self.theoretical_caco3.amount > 0:
            s.add(Шов.ТЕОРЕТИЧНА_ПОТРЕБА)
        s.add(Шов.ПРАКТИЧНА_НОРМА)
        if self.rheostat is not None:
            s.add(Шов.РЕОСТАТ)
        if self.conversion is not None:
            s.add(Шов.ПЕРЕВІД_У_ПРОДУКТ)
        if self.cost is not None:
            s.add(Шов.ВАРТІСТЬ_ДІЇ)
        return frozenset(s)


# ── DECISION CASE ────────────────────────────────────────────────────

@dataclass(frozen=True)
class DecisionCase:
    """Одна справа рішення P4 · незмінна, валідована при побудові (§7.1)."""
    case_role: str
    case_ref: str
    soil_support: str
    grain: str
    source_refs: Tuple[E.SourceRef, ...]
    claims: Tuple[C.CanonicalClaim, ...]
    units: Tuple[ZoneResult, ...]
    interpretation: str
    alternatives: Tuple[Alternative, ...]
    spatial: SpatialSeam
    economics_seam: Blocker
    verification: VerificationPlan
    method: E.MethodProvenance
    parameters: Tuple[ParameterUse, ...]
    blockers: Tuple[Blocker, ...] = ()
    coverage_purpose: Optional[str] = None
    requested_seams: Tuple[str, ...] = ()
    not_farm_recommendation: bool = False

    def __post_init__(self):
        _перевір(self.case_role, ДОЗВОЛЕНІ_РОЛІ, "case_role")
        _перевір(self.soil_support, ДОЗВОЛЕНІ_ОПОРИ, "soil_spatial_support")
        _перевір(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        if not (self.case_ref or "").strip():
            raise CaseError("DecisionCase без безпечного посилання")
        if self.soil_support == SoilSupport.NONE:
            raise CaseError(
                "опора NONE не несе ґрунтової дії: справа кислотності з такою "
                "опорою до P4 не входить (§4.6)")
        if ЗЕРНО_ОПОРИ[self.soil_support] != self.grain:
            raise CaseError(
                "опора %s при зерні %s: тихого переходу зерна немає (§6.1)"
                % (self.soil_support, self.grain))
        for назва in ("source_refs", "claims", "units", "alternatives",
                      "parameters", "blockers", "requested_seams"):
            if not isinstance(getattr(self, назва), tuple):
                raise CaseError("%s мусить бути кортежем (незмінність)" % назва)
        if not self.source_refs:
            raise CaseError("DecisionCase без джерела (§3.3)")
        if not self.claims:
            raise CaseError("DecisionCase без жодного canonical claim")
        if not self.units:
            raise CaseError("DecisionCase без жодної одиниці опори")
        if not self.parameters:
            raise CaseError(
                "DecisionCase без провенансу параметрів: метод без авторитету "
                "параметрів — вигадана влада (§10.3)")
        if not (self.interpretation or "").strip():
            raise CaseError("DecisionCase без інтерпретації")

        # 1. ТІЛЬКИ ЗАЛОЧЕНІ КАНОНІЧНІ ID. `REGISTERED != OWNER-APPROVED`:
        #    розширення каталогу живе як `REGISTER_ONLY` і до P4 не входить.
        for c in self.claims:
            сутність = R.get_entity(c.canonical_id)
            if сутність.source_contract != R.BASE_CONTRACT:
                raise CaseError(
                    "claim %s несе ID %s із контракту %s: чернеткові ID до "
                    "канонічного ланцюга P4 не входять (§15.4)"
                    % (c.claim_id, c.canonical_id, сутність.source_contract))
            if сутність.lifecycle_state != R.LifecycleState.ACTIVE:
                raise CaseError(
                    "claim %s несе ID %s у стані %s: до рантайму він не "
                    "підключений (§15.4)"
                    % (c.claim_id, c.canonical_id, сутність.lifecycle_state))

        # 2. Родовід мусить розвʼязуватись і не ламати законів Блоку 4.
        біди = C.validate_claim_set(self.claims)
        if біди:
            raise CaseError("родовід claims битий: %s" % "; ".join(біди[:4]))

        # 3. P4 НЕ СТВОРЮЄ ІСТОРИЧНИХ ПРИЧИННИХ ГРОШЕЙ КИСЛОТНОСТІ.
        #    `pH FINDING != PROVEN HISTORICAL YIELD LOSS` (§5.3).
        for c in self.claims:
            if C.claim_permits_cause_money(c):
                raise CaseError(
                    "claim %s (%s) проходить гейти права на історичні "
                    "причинні гроші: P4 причинних грошей кислотності не "
                    "створює (§9.3, §15.2)" % (c.claim_id, c.canonical_id))

        # 4. Усі claim_ids одиниць мусять існувати в наборі.
        індекс = {c.claim_id for c in self.claims}
        for u in self.units:
            відсутні = [i for i in u.claim_ids if i not in індекс]
            if відсутні:
                raise CaseError(
                    "одиниця %s посилається на claims, яких у справі немає: %s"
                    % (u.unit_ref, відсутні))
            if u.support != self.soil_support:
                raise CaseError(
                    "одиниця %s має опору %s при опорі справи %s"
                    % (u.unit_ref, u.support, self.soil_support))

        # 5. Просторовий шов мусить сходитись із одиницями.
        if self.spatial.support != self.soil_support:
            raise CaseError("просторовий шов несе іншу опору")
        if self.spatial.total_units != len(self.units):
            raise CaseError(
                "просторовий шов каже %d одиниць, а справа несе %d"
                % (self.spatial.total_units, len(self.units)))
        if self.spatial.applicable_units != sum(
                1 for u in self.units if u.action_applicable):
            raise CaseError("applicable_units не сходиться з одиницями")

        # 6. Економічний шов P10 — ЧЕСНИЙ ТИПІЗОВАНИЙ БЛОКЕР (§13).
        if self.economics_seam.owner_phase != "P10":
            raise CaseError(
                "шов очікуваного відгуку мусить належати P10 (§13, §17.2)")
        # 6a. Блокер економіки називає ВСІ ЧОТИРИ входи (§8 контракту справи).
        бракує = [x for x in ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ
                  if not назвав_величину(
                      x, self.economics_seam.required_inputs)]
        if бракує:
            raise CaseError(
                "блокер економіки не назвав обовʼязкових входів %s: вимога "
                "low/central/high/horizon типізованим блокером не знімається "
                "(DECISION_CASE_CONTRACT §8)" % ", ".join(бракує))

        # 7. ПАРАМЕТР ГОСПОДАРСТВА НЕ СТАЄ УНІВЕРСАЛЬНИМ ЗАМОВЧУВАННЯМ.
        підняті = [p.section for p in self.parameters if p.is_universal_approved]
        if підняті:
            raise CaseError(
                "параметри %s подані як універсальні затверджені: "
                "`FARM-SCOPED PARAMETER != UNIVERSAL FieldFactor DEFAULT` "
                "(§10.4, OD-2 відкладено до P8)" % підняті)

        # 8. РОЛЬ ПОКРИТТЯ ГОВОРИТЬ ПРО СЕБЕ ВІДКРИТО (§16.2 протоколу).
        if self.case_role == CaseRole.AUXILIARY_COVERAGE:
            if not (self.coverage_purpose or "").strip():
                raise CaseError(
                    "допоміжна справа без оголошеної мети покриття (§2.4)")
            if not self.requested_seams:
                raise CaseError(
                    "допоміжна справа без переліку швів, які вона мусить "
                    "покрити (§16.2)")
            for ш in self.requested_seams:
                _перевір(ш, ДОЗВОЛЕНІ_ШВИ, "requested_seam")
            if not self.not_farm_recommendation:
                raise CaseError(
                    "допоміжна справа мусить прямо сказати, що вона НЕ є "
                    "полем рекомендації господарству (§16.2, §20 GO)")
        else:
            if self.coverage_purpose is not None or self.requested_seams:
                raise CaseError(
                    "основна справа не несе мети покриття: покриття — роль "
                    "допоміжної (§0.2)")

    # ── похідні читання ──────────────────────────────────────────────

    @property
    def active_seams(self) -> frozenset:
        """Обовʼязкові активні шви, задіяні цією справою на РЕАЛЬНИХ даних."""
        s = frozenset()
        for u in self.units:
            s |= u.seams
        return s

    @property
    def evaluated_layers(self) -> Tuple[str, ...]:
        """Шари, які справа ПРОЙШЛА, навіть не активувавши дії.

        Це не шви покриття: `NO ACTION` — дійсний результат, але активних
        швів він не задіює (§17.1 B).
        """
        шари = ["soil_source", "acidity_measurement", "canonical_indicator",
                "soil_acidity_state", "cause_candidate",
                "alternative_explanations", "action_applicability_evaluated",
                "spatial_applicability", "economics_seam",
                "verification_plan"]
        return tuple(шари)

    @property
    def action_applicable(self) -> bool:
        return any(u.action_applicable for u in self.units)

    @property
    def agronomic_decision(self) -> str:
        """Агрономічний висновок справи словником самого `liming`."""
        рішення = sorted({u.liming_decision for u in self.units})
        return " · ".join(рішення)

    # ── ДЕТЕРМІНОВАНА СЕМАНТИЧНА СЕРІАЛІЗАЦІЯ · §7.2 ─────────────────

    def semantic_payload(self) -> Dict:
        """Семантичний вміст справи. Метаданих прогону тут НЕМА.

        `run_id`, годинник і випадкові ідентифікатори семантичної рівності
        не міняють (§23 GO): вони живуть у `provenance` прогону, не тут.
        """
        return {
            "schema": "fieldfactor.p4_decision_case/1",
            "case_role": self.case_role,
            "case_ref": self.case_ref,
            "soil_spatial_support": self.soil_support,
            "grain": self.grain,
            "coverage_purpose": self.coverage_purpose,
            "requested_seams": sorted(self.requested_seams),
            "not_farm_recommendation": self.not_farm_recommendation,
            "interpretation": self.interpretation,
            "agronomic_decision": self.agronomic_decision,
            "action_applicable": self.action_applicable,
            "active_seams_exercised": sorted(self.active_seams),
            "layers_evaluated": list(self.evaluated_layers),
            "sources": [
                {"source_id": s.source_id, "source_kind": s.source_kind,
                 "source_version": s.source_version, "location": s.location}
                for s in sorted(self.source_refs, key=lambda x: x.source_id)],
            "claims": [_claim_payload(c)
                       for c in sorted(self.claims, key=lambda c: c.claim_id)],
            "units": [_unit_payload(u)
                      for u in sorted(self.units, key=lambda u: u.unit_ref)],
            "alternatives": [
                {"label": a.label, "evidence_note": a.evidence_note,
                 "data_state": a.data_state, "finding_state": a.finding_state,
                 "discriminating_input": a.discriminating_input}
                for a in sorted(self.alternatives, key=lambda a: a.label)],
            "spatial_seam": {
                "support": self.spatial.support,
                "applicable_units": self.spatial.applicable_units,
                "total_units": self.spatial.total_units,
                "final_zonal": self.spatial.final_zonal,
                "interpolated": self.spatial.interpolated,
                "note": self.spatial.note,
            },
            "economics_seam": _blocker_payload(self.economics_seam),
            "verification_plan": {
                "what_to_measure": self.verification.what_to_measure,
                "when_rule": self.verification.when_rule,
                "success_criterion": self.verification.success_criterion,
                "criterion_kind": self.verification.criterion_kind,
                "actual_execution": self.verification.actual_execution,
                "observed_result": self.verification.observed_result,
            },
            "case_blockers": [_blocker_payload(b) for b in sorted(
                self.blockers, key=lambda b: (b.component or "",
                                              b.blocker_reason, b.note))],
            "method": {
                "method_id": self.method.method_id,
                "method_version": self.method.method_version,
                "parameter_id": self.method.parameter_id,
                "parameter_set_id": self.method.parameter_set_id,
                "parameter_version": self.method.parameter_version,
                "parameter_hash": self.method.parameter_hash,
            },
            "parameters": [
                {"parameter_id": p.parameter_id, "section": p.section,
                 "scope": p.scope, "status": p.status,
                 "approval_state": p.approval_state,
                 "owner_path": p.owner_path,
                 "version_value": p.version_value,
                 "content_sha256": p.content_sha256,
                 "source_note": p.source_note}
                for p in sorted(self.parameters,
                                key=lambda p: (p.parameter_id, p.section))],
            "declared_cost_scope": "COMPONENT_ONLY",
            "full_total_action_cost_declared": False,
        }

    def serialize(self) -> str:
        return canonical_json(self.semantic_payload())


# ── ПОМІЧНИКИ СЕРІАЛІЗАЦІЇ ───────────────────────────────────────────

def _num(v: Optional[E.NumericValue]):
    """`NumericValue` → словник. Decimal передається РЯДКОМ, як у
    `report_vertical_slice._серіалізувати`: float загубив би точність."""
    if v is None:
        return None
    return ({"known": True, "amount": str(v.amount)} if v.is_known
            else {"known": False, "missing_reason": v.missing_reason})


def _area_payload(a: Optional[Area]):
    if a is None:
        return None
    return {"value": _num(a.value), "unit": a.unit, "source": a.source,
            "grain": a.grain, "purpose": a.purpose}


def _blocker_payload(b: Blocker):
    return {"blocker_reason": b.blocker_reason, "data_state": b.data_state,
            "required_inputs": list(b.required_inputs), "grain": b.grain,
            "component": b.component, "owner_phase": b.owner_phase,
            "note": b.note, "evidence_note": b.evidence_note}


def _claim_payload(c: C.CanonicalClaim):
    return {
        "claim_id": c.claim_id, "canonical_id": c.canonical_id,
        "semantic_type": c.semantic_type,
        "historical_money_role": c.historical_money_role,
        "subject_id": c.subject_id, "grain": c.grain,
        "value": _num(c.value), "unit": c.unit,
        "data_state": c.data_state, "finding_state": c.finding_state,
        "origin_type": c.origin_type,
        "effect_evidence_class": c.effect_evidence_class,
        "evidence_strength": c.evidence_strength,
        "strength_basis": c.strength_basis,
        "conflict_state": c.conflict_state,
        "approval_state": c.approval_state,
        "missing_reason": c.missing_reason,
        "temporal": {"temporal_state": c.temporal.temporal_state,
                     "observed_at": c.temporal.observed_at,
                     "as_of": c.temporal.as_of,
                     "validity_rule": c.temporal.validity_rule},
        "input_claim_ids": list(c.input_claim_ids),
        "exposure_claim_ids": list(c.exposure_claim_ids),
        "grain_transformation_rule": c.grain_transformation_rule,
        "decision": c.decision, "limit": c.limit,
        "permits_cause_money": C.claim_permits_cause_money(c),
    }


def _unit_payload(u: ZoneResult):
    return {
        "unit_ref": u.unit_ref, "support": u.support, "grain": u.grain,
        "area": _area_payload(u.area), "claim_ids": list(u.claim_ids),
        "liming_decision": u.liming_decision,
        "decision_basis": u.decision_basis,
        "norm_source": u.norm_source,
        "theoretical_caco3_kg_ha": _num(u.theoretical_caco3),
        "theoretical_interval": (list(u.theoretical_interval)
                                 if u.theoretical_interval else None),
        "practical_product_rate_kg_ha": _num(u.practical_rate),
        "action_applicable": u.action_applicable,
        "seams_exercised": sorted(u.seams),
        "rheostat": None if u.rheostat is None else {
            "action_canonical_id": u.rheostat.action_canonical_id,
            "parameter": u.rheostat.parameter, "unit": u.rheostat.unit,
            "working_value": _num(u.rheostat.working_value),
            "upper_bound": _num(u.rheostat.upper_bound),
            "bound_intervened": u.rheostat.bound_intervened,
            "stop_condition": u.rheostat.stop_condition,
            "reason_code": u.rheostat.reason_code,
            "reason_text": u.rheostat.reason_text,
            "uncertainty": u.rheostat.uncertainty,
            "parameter_sections": sorted(p.section
                                         for p in u.rheostat.parameters),
        },
        "product_conversion": None if u.conversion is None else {
            "product": u.conversion.product,
            "cce_percent": _num(u.conversion.cce_percent),
            "chemistry_authority": u.conversion.chemistry_authority,
            "chemistry_source": u.conversion.chemistry_source,
            "chemistry_status": u.conversion.chemistry_status,
            "product_rate": _num(u.conversion.product_rate),
            "rate_unit": u.conversion.rate_unit,
            "price_chemistry_seen_and_rejected":
                u.conversion.price_chemistry_seen,
        },
        "action_cost": None if u.cost is None else {
            "declared_scope": u.cost.declared_scope,
            "full_total_declared": u.cost.declares_full_total,
            "components": [
                {"component": к.component, "amount": _num(к.amount),
                 "currency": к.currency, "rate": _num(к.rate),
                 "rate_unit": к.rate_unit, "area": _area_payload(к.area),
                 "price": _num(к.price), "price_unit": к.price_unit,
                 "price_date": к.price_date, "price_source": к.price_source,
                 "blocker": (None if к.blocker is None
                             else _blocker_payload(к.blocker))}
                for к in sorted(u.cost.components, key=lambda к: к.component)],
        },
        "blockers": [_blocker_payload(b) for b in sorted(
            u.blockers, key=lambda b: (b.component or "", b.blocker_reason))],
        "flags": list(u.flags),
    }


def canonical_json(payload) -> str:
    """Детермінований JSON за прецедентом `report_vertical_slice`.

    `sort_keys=True` робить порядок ключів незалежним від порядку вставки
    й від версії інтерпретатора; `ensure_ascii=False` тримає українські
    підписи читальними; `Decimal` уже перетворений у рядок вище.
    """
    return json.dumps(payload, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"))
