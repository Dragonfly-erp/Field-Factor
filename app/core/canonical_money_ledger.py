# -*- coding: utf-8 -*-
"""Канонічний леджер історичної втрати · машинне представлення Блоку 3.

ЩО ЦЕ. Конверт, сили, заброньовані Cause і **неприписаний залишок** — в
ізоляції, на синтетичних входах. Це фундамент, не переключення грошей.

ЩО ЦЕ НЕ Є. Тут НЕ мігруються наявні гроші. `фактор_господарства.py`,
чинний розподільник Report, екран 03-2 і будь-який legacy-розрахунок
працюють як раніше й цим модулем не читаються. Жоден наявний споживач цей
модуль не імпортує.

ГОЛОВНИЙ ЗАКОН (Блок 3 §1):

    HOW MUCH WAS LOST?   ≠   WHY WAS IT LOST?

    DEEPER EXPLANATION CANNOT CREATE MORE LOSS.

Перше питання створює **конверт**. Друге лише **розподіляє вже існуючий**
конверт. Новий доказ може перемістити гроші `UNATTRIBUTED → ATTRIBUTED`
або `CAUSE A → CAUSE B`, але збільшити конверт — ні.

ТОЖСАМІСТЬ ЗАКОНУ СИЛИ (Блок 3 §15, Блок 1 §14, D01 §6):

    FORCE_LOSS  =  Σ valid booked Causes  +  UNATTRIBUTED

`booked = 0` і `unattributed = повний конверт сили` — **дійсний стан**, а
не збій. Штучної повноти пояснення не вимагається.

ЧОГО В ЦЬОМУ МОДУЛІ НЕМА НАВМИСНО:

  * **функції нормалізації вгору.** Легасі-шлях `вага → частка = вага/Σваг
    → грн = бюджет × частка` скасований D01 §7: він робив
    `частка_названого = 100 %` у всіх трьох силах і робив
    `UNATTRIBUTED_LOSS` структурно неможливим. Тут такої функції немає, і
    сторожа доводить це не коментарем, а перевіркою поведінки й переліку
    імен модуля;
  * **переліку активованих Cause.** Ні ґрунтових, ні водної: D01 §9 і §10
    тримають ґрунт на нулі money-ready, а `cause.water_stress` — на
    кандидаті. Права поставити тут прапорець «активовано» виконавець не
    має, тому придатність вирішують **гейти доказу по кожному claim
    окремо**, а не список у коді;
  * **округлення на користь найбільшої Cause.** D01 §8 це прямо скасовує.

Джерела влади · Product `0d4e9ce`:
  docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md   §1 §4 §6 §15 §16 §17 §24
  docs/FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0.md    §4 §6 §7 §8 §9 §13
  docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md §E4, §E5
  docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md            §14 §15 §16
"""
import decimal
import types
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core import canonical_claims as CC
from app.core import canonical_registry as R
from app.core import evidence_runtime as E

__all__ = [
    "LedgerError", "BookingBlocked", "LedgerInvariantViolated",
    "OverlapKind", "OverlapState", "ExclusionReason",
    "ДОЗВОЛЕНІ_ВИДИ_ПЕРЕТИНУ", "ДОЗВОЛЕНІ_СТАНИ_ПЕРЕТИНУ",
    "ДОЗВОЛЕНІ_ПРИЧИНИ_ВИКЛЮЧЕННЯ", "БАЗОВЕ_ЗЕРНО_ГРОШЕЙ",
    "GrainKey", "ValuationBasis", "AllocationEnvelope", "ForceEnvelope",
    "OverlapAssessment", "CauseBookingCandidate",
    "Booking", "ExcludedCandidate", "ForceLedger", "AllocationLedger",
    "book_force", "book_allocation", "round_for_presentation",
]

# Блок 3 §4 · базовий grain історичної причинної атрибуції залочений.
БАЗОВЕ_ЗЕРНО_ГРОШЕЙ = E.Grain.FIELD_CROP_YEAR


class LedgerError(Exception):
    """Базова помилка леджера."""


class BookingBlocked(LedgerError):
    """Бронювання заборонене контрактом. Гроші лишаються неприписаними."""


class LedgerInvariantViolated(LedgerError):
    """Порушено тожсамість Блоку 3 §15 / §24. Це падіння, не попередження."""


# ── ПЕРЕТИН · Блок 3 §11–13, §16; D01 §7 ─────────────────────────────
#
# Леджер НЕ здогадується про причинну незалежність. Блок 3 §16 вимагає
# спершу усунути дублі, каскадні перетини, перетини взаємодій і
# розбіжність зерна — і лише потім дозволяє низхідне узгодження. Тому
# перетин мусить бути ОЦІНЕНИЙ ЯВНО, парою, зі станом і підставою.

class OverlapKind:
    DUPLICATE = "DUPLICATE"          # той самий ефект під двома назвами
    MEDIATOR = "MEDIATOR"            # upstream total проти downstream шляху
    CASCADE = "CASCADE"              # ланцюг: глибина не множить грошей
    INTERACTION = "INTERACTION"      # спільний ефект двох чинників
    GRAIN = "GRAIN"                  # різне зерно того самого ефекту


ДОЗВОЛЕНІ_ВИДИ_ПЕРЕТИНУ: frozenset = frozenset({
    OverlapKind.DUPLICATE, OverlapKind.MEDIATOR, OverlapKind.CASCADE,
    OverlapKind.INTERACTION, OverlapKind.GRAIN,
})


class OverlapState:
    """Стан оцінки перетину пари претензій.

    RESOLVED_NON_OVERLAPPING — доказово НЕ перетинаються (D01 §7, п. 6);
    OVERLAP_PRESENT          — перетин є і кількісно НЕ розведений;
    UNRESOLVED               — перетин не оцінений.

    Двох останніх достатньо, щоб бронювання не відбулось. D01 §4: «якщо
    перетин НЕВІДОМИЙ — спірна частина лишається UNATTRIBUTED».
    """
    RESOLVED_NON_OVERLAPPING = "RESOLVED_NON_OVERLAPPING"
    OVERLAP_PRESENT = "OVERLAP_PRESENT"
    UNRESOLVED = "UNRESOLVED"


ДОЗВОЛЕНІ_СТАНИ_ПЕРЕТИНУ: frozenset = frozenset({
    OverlapState.RESOLVED_NON_OVERLAPPING, OverlapState.OVERLAP_PRESENT,
    OverlapState.UNRESOLVED,
})

# Єдиний стан, що пускає пару до знаменника низхідного cap.
ПЕРЕТИН_ПРОПУСКАЄ: frozenset = frozenset({
    OverlapState.RESOLVED_NON_OVERLAPPING,
})


class ExclusionReason:
    """Чому претензія НЕ забронювана. Причина називається, не ховається.

    Блок 4 §I5: `UNKNOWN`, `UNATTRIBUTED`, `BLOCKED` — валідні виходи
    продукту, а не помилки, які треба косметично закрити. Тому виключена
    претензія лишається в леджері рядком із причиною, а не зникає.
    """
    EVIDENCE_NOT_ELIGIBLE = "EVIDENCE_NOT_ELIGIBLE"
    NOT_A_CAUSE_MONEY_OWNER = "NOT_A_CAUSE_MONEY_OWNER"
    BLOCKING_CONFLICT = "BLOCKING_CONFLICT"
    TRANSFERABILITY_NOT_PERMITTED = "TRANSFERABILITY_NOT_PERMITTED"
    WRONG_GRAIN = "WRONG_GRAIN"
    GRAIN_KEY_MISMATCH = "GRAIN_KEY_MISMATCH"
    BASIS_MISMATCH = "BASIS_MISMATCH"
    UNRESOLVED_OVERLAP = "UNRESOLVED_OVERLAP"
    DUPLICATE_EFFECT_CLAIM = "DUPLICATE_EFFECT_CLAIM"
    DUPLICATE_SCOPE = "DUPLICATE_SCOPE"
    MISSING_VALUATION_PROVENANCE = "MISSING_VALUATION_PROVENANCE"
    # Конверт сили = 0. Бронювати нема з чого, і це НЕ помилка: Блок 3 §24
    # дозволяє `force_loss >= 0`. Причина називається, щоб претензія не
    # зникла безслідно й читач бачив, що її розглядали.
    ZERO_ENVELOPE = "ZERO_ENVELOPE"


ДОЗВОЛЕНІ_ПРИЧИНИ_ВИКЛЮЧЕННЯ: frozenset = frozenset({
    ExclusionReason.EVIDENCE_NOT_ELIGIBLE,
    ExclusionReason.NOT_A_CAUSE_MONEY_OWNER,
    ExclusionReason.BLOCKING_CONFLICT,
    ExclusionReason.TRANSFERABILITY_NOT_PERMITTED,
    ExclusionReason.WRONG_GRAIN, ExclusionReason.GRAIN_KEY_MISMATCH,
    ExclusionReason.BASIS_MISMATCH, ExclusionReason.UNRESOLVED_OVERLAP,
    ExclusionReason.DUPLICATE_EFFECT_CLAIM, ExclusionReason.DUPLICATE_SCOPE,
    ExclusionReason.MISSING_VALUATION_PROVENANCE,
    ExclusionReason.ZERO_ENVELOPE,
})


# ── ЗЕРНО ГРОШЕЙ ─────────────────────────────────────────────────────

@dataclass(frozen=True)
class GrainKey:
    """Ключ зерна. Гроші базового рівня живуть на `FIELD × CROP × YEAR`.

    Ключ загальний навмисно: саме тому леджер МОЖЕ впізнати чуже зерно й
    відмовити, а не тихо прийняти його за своє (Блок 3 §4, E5-30).
    """
    grain: str
    parts: Tuple[Tuple[str, str], ...]

    def __post_init__(self):
        E.ensure_in_vocabulary(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        if not self.parts:
            raise LedgerError("GrainKey без складових: зерно без ключа не буває")
        if len(set(k for k, _ in self.parts)) != len(self.parts):
            raise LedgerError("повторена назва складової в GrainKey")

    @property
    def is_money_base_grain(self) -> bool:
        return self.grain == БАЗОВЕ_ЗЕРНО_ГРОШЕЙ


# ── ОЦІНЮВАННЯ · Блок 3 §5 ───────────────────────────────────────────

@dataclass(frozen=True)
class ValuationBasis:
    """Підстава оцінювання. Історична втрата = вартість недобору врожаю.

    Блок 3 §5 прямо каже: це **НЕ** втрачений прибуток, не вартість дії,
    не очікуваний виграш, не ROI і не окупність. Тому `valuation_method`
    обовʼязковий і називається словом, а не припускається.
    """
    currency: str
    valuation_method: str
    price_source: str
    price_date: str

    def __post_init__(self):
        for назва in ("currency", "valuation_method", "price_source",
                      "price_date"):
            if not (getattr(self, назва) or "").strip():
                raise LedgerError(
                    "%s порожнє: число без валюти й без дати ціни — не число "
                    "(Блок 3 §5)" % назва)


# ── КОНВЕРТИ · Блок 3 §2, §8, §24 ────────────────────────────────────

@dataclass(frozen=True)
class AllocationEnvelope:
    """Конверт розподілу · `indicator.field_loss_envelope`.

    Носій лишається семантично `INDICATOR` із фінансовою роллю
    `ALLOCATION_ENVELOPE`: це фінансова роль, а не новий семантичний тип
    (Каталог §2.1, Блок 6 глобальна семантична сторожа).
    """
    envelope_id: str
    carrier_canonical_id: str
    grain_key: GrainKey
    amount: decimal.Decimal
    valuation: ValuationBasis
    reference_rule: str
    run: E.RunProvenance

    def __post_init__(self):
        сутність = R.get_entity(self.carrier_canonical_id)
        if сутність.historical_money_role != R.MoneyRole.ALLOCATION_ENVELOPE:
            raise LedgerError(
                "носій конверта %s має роль %s, а не ALLOCATION_ENVELOPE"
                % (self.carrier_canonical_id, сутність.historical_money_role))
        if not isinstance(self.amount, decimal.Decimal):
            raise LedgerError("amount конверта мусить бути Decimal (§17)")
        if self.amount < 0:
            raise LedgerError("envelope >= 0 (Блок 3 §24)")
        if not self.grain_key.is_money_base_grain:
            raise LedgerError(
                "конверт на зерні %s: базовий grain грошей — %s (Блок 3 §4)"
                % (self.grain_key.grain, БАЗОВЕ_ЗЕРНО_ГРОШЕЙ))
        if not (self.reference_rule or "").strip():
            raise LedgerError("reference_rule порожнє (Блок 3 §24)")
        if not self.run.has_valuation:
            raise LedgerError(
                "конверт без провенанса оцінювання в прогоні (D01 §12)")


@dataclass(frozen=True)
class ForceEnvelope:
    """Кошик сили всередині конверта розподілу.

    Блок 3 §7: `FORCE ≠ PURE AGRONOMIC CAUSE`. Сила — модельний кошик, і
    те, що вона отримала гроші, не означає, що названа категорія є чистою
    агрономічною причиною.

    Блок 3 §8: `force.envelope_id == causal_attribution.envelope_id`. Тому
    сила несе `envelope_id` конверта, а не свій власний.
    """
    force_canonical_id: str
    envelope_id: str
    grain_key: GrainKey
    amount: decimal.Decimal

    def __post_init__(self):
        сутність = R.get_entity(self.force_canonical_id)
        if сутність.historical_money_role != R.MoneyRole.FORCE_ENVELOPE:
            raise LedgerError(
                "%s має роль %s, а не FORCE_ENVELOPE"
                % (self.force_canonical_id, сутність.historical_money_role))
        if not isinstance(self.amount, decimal.Decimal):
            raise LedgerError("amount сили мусить бути Decimal")
        if self.amount < 0:
            raise LedgerError("force_loss >= 0 (Блок 3 §24)")
        if not self.grain_key.is_money_base_grain:
            raise LedgerError(
                "сила на зерні %s замість %s"
                % (self.grain_key.grain, БАЗОВЕ_ЗЕРНО_ГРОШЕЙ))


# ── ОЦІНКА ПЕРЕТИНУ ──────────────────────────────────────────────────

@dataclass(frozen=True)
class OverlapAssessment:
    """Явна оцінка перетину ПАРИ претензій.

    Порядок у парі не має значення — леджер нормалізує його при пошуку.
    Підстава обовʼязкова для розвʼязаного стану: «доказово не
    перетинаються» без сказаної підстави — це здогад, а D01 §7 вимагає
    доказовості.
    """
    claim_id_a: str
    claim_id_b: str
    kind: str
    state: str
    basis: Optional[str] = None

    def __post_init__(self):
        E.ensure_in_vocabulary(self.kind, ДОЗВОЛЕНІ_ВИДИ_ПЕРЕТИНУ, "kind")
        E.ensure_in_vocabulary(self.state, ДОЗВОЛЕНІ_СТАНИ_ПЕРЕТИНУ, "state")
        if self.claim_id_a == self.claim_id_b:
            raise LedgerError("оцінка перетину claim із самим собою")
        if self.state == OverlapState.RESOLVED_NON_OVERLAPPING \
                and not (self.basis or "").strip():
            raise LedgerError(
                "RESOLVED_NON_OVERLAPPING без підстави: «доказово не "
                "перетинаються» мусить сказати, чим доказово (D01 §7)")

    @property
    def pair(self) -> Tuple[str, str]:
        return tuple(sorted((self.claim_id_a, self.claim_id_b)))


# ── ПРЕТЕНЗІЯ ────────────────────────────────────────────────────────

@dataclass(frozen=True)
class CauseBookingCandidate:
    """Претензія Cause на частину конверта сили.

    `raw_effect` — оцінка причинного ефекту В ГРОШАХ, уже оцінена за
    `valuation`. Леджер оцінювання НЕ виконує: воно не є його предметом, і
    вигадувати тут функцію ціни виконавець права не має.

    `raw_effect` — `NumericValue`, а не число. Причина: невідомий ефект не
    має права стати нулем (Блок 4 §1, Case H), тому невідоме сюди просто
    не заходить — воно лишається неприписаним, а не забронюється нулем.
    """
    claim: CC.CanonicalClaim
    raw_effect: E.NumericValue
    grain_key: GrainKey
    force_canonical_id: str
    valuation: ValuationBasis

    def __post_init__(self):
        if not isinstance(self.claim, CC.CanonicalClaim):
            raise LedgerError("претензія без канонічного claim")
        if not isinstance(self.raw_effect, E.NumericValue):
            raise LedgerError("raw_effect мусить бути NumericValue")
        if not self.raw_effect.is_known:
            raise LedgerError(
                "невідомий ефект не є претензією на гроші (%s): невідоме "
                "лишається UNATTRIBUTED, а не бронюється нулем "
                "(Блок 3 §18.3, Блок 4 Case H)"
                % self.raw_effect.missing_reason)
        if self.raw_effect.amount < 0:
            raise LedgerError(
                "відʼємна претензія: гроші втрати додатні, напрям несе "
                "сама втрата")
        R.get_entity(self.force_canonical_id)

    @property
    def effect_claim_id(self) -> str:
        return self.claim.claim_id

    @property
    def cause_canonical_id(self) -> str:
        return self.claim.canonical_id

    @property
    def effect_scope(self) -> Optional[str]:
        return self.claim.effect_scope


# ── ЗАПИСИ ЛЕДЖЕРА ───────────────────────────────────────────────────

@dataclass(frozen=True)
class Booking:
    """Один заброньований запис атрибуції.

    Несе стільки провенанса, щоб відповісти на всі питання GO §29: який
    конверт, яка сила, яка Cause, який claim, сирий ефект, забронований
    ефект, множник cap, провенанс методу / параметра / даних / оцінювання.
    """
    attribution_record_id: str
    envelope_id: str
    force_canonical_id: str
    owner_cause_id: str
    effect_claim_id: str
    effect_scope: str
    evidence_money_class: str
    grain_key: GrainKey
    raw_effect_estimate: decimal.Decimal
    booked_amount: decimal.Decimal
    cap_factor: decimal.Decimal
    capped_by_envelope: bool
    valuation: ValuationBasis
    method: Optional[E.MethodProvenance]
    run: Optional[E.RunProvenance]

    def __post_init__(self):
        # Блок 3 §16 · тверде правило, яке не має винятків.
        if self.booked_amount > self.raw_effect_estimate:
            raise LedgerInvariantViolated(
                "booked_amount %s > raw_effect_estimate %s: нормалізація "
                "вгору заборонена (Блок 3 §16)"
                % (self.booked_amount, self.raw_effect_estimate))
        if not (decimal.Decimal(0) < self.cap_factor <= decimal.Decimal(1)):
            raise LedgerInvariantViolated(
                "cap_factor = %s поза (0; 1] (D01 §7)" % self.cap_factor)
        if self.booked_amount < 0:
            raise LedgerInvariantViolated("booked_amount відʼємний")
        # Власником причинних грошей буває лише придатна Cause.
        сутність = R.get_entity(self.owner_cause_id)
        if сутність.semantic_type != R.SemanticType.CAUSE:
            raise LedgerInvariantViolated(
                "власник %s має тип %s: причинними грошима володіє лише "
                "CAUSE (Блок 3 §6)"
                % (self.owner_cause_id, сутність.semantic_type))
        if сутність.historical_money_role != R.MoneyRole.CAUSE_ELIGIBLE:
            raise LedgerInvariantViolated(
                "власник %s має роль %s"
                % (self.owner_cause_id, сутність.historical_money_role))
        if self.evidence_money_class not in (
                E.Block3MoneyState.ATTRIBUTED_LOCAL,
                E.Block3MoneyState.ATTRIBUTED_TRANSFERRED):
            raise LedgerInvariantViolated(
                "money-клас %s не бронює (Блок 4 §E4)"
                % self.evidence_money_class)
        E.ensure_in_vocabulary(self.effect_scope, E.ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ,
                               "effect_scope")


@dataclass(frozen=True)
class ExcludedCandidate:
    """Претензія, яку НЕ забронювано, з названою причиною."""
    effect_claim_id: str
    cause_canonical_id: str
    raw_effect_estimate: Optional[decimal.Decimal]
    reason: str
    detail: str = ""

    def __post_init__(self):
        E.ensure_in_vocabulary(self.reason, ДОЗВОЛЕНІ_ПРИЧИНИ_ВИКЛЮЧЕННЯ,
                              "reason")


@dataclass(frozen=True)
class ForceLedger:
    """Леджер однієї сили. Тожсамість перевіряється при побудові.

        FORCE_LOSS = Σ booked + UNATTRIBUTED

    `unattributed` — не помилка, не нуль, не схований кошик і не підстава
    вигадати механізм (Блок 1 §14).
    """
    force_canonical_id: str
    envelope_id: str
    grain_key: GrainKey
    force_amount: decimal.Decimal
    bookings: Tuple[Booking, ...]
    excluded: Tuple[ExcludedCandidate, ...]
    unattributed_amount: decimal.Decimal
    unattributed_carrier_id: str
    cap_factor: decimal.Decimal
    capped_by_envelope: bool
    rounding_residual: decimal.Decimal = decimal.Decimal(0)

    def __post_init__(self):
        носій = R.get_entity(self.unattributed_carrier_id)
        if носій.historical_money_role != R.MoneyRole.UNATTRIBUTED_BUCKET:
            raise LedgerInvariantViolated(
                "носій неприписаного %s має роль %s"
                % (self.unattributed_carrier_id,
                   носій.historical_money_role))
        if self.unattributed_amount < 0:
            raise LedgerInvariantViolated(
                "unattributed_loss = %s: відʼємного неприписаного не буває "
                "(Блок 3 §24)" % self.unattributed_amount)
        сума = sum((b.booked_amount for b in self.bookings),
                   decimal.Decimal(0))
        if сума > self.force_amount:
            raise LedgerInvariantViolated(
                "Σ booked %s > force %s" % (сума, self.force_amount))
        разом = сума + self.unattributed_amount + self.rounding_residual
        if разом != self.force_amount:
            raise LedgerInvariantViolated(
                "тожсамість сили не замикається: %s + %s + %s != %s "
                "(Блок 3 §15)" % (сума, self.unattributed_amount,
                                  self.rounding_residual, self.force_amount))

    @property
    def attributed_amount(self) -> decimal.Decimal:
        return sum((b.booked_amount for b in self.bookings),
                   decimal.Decimal(0))

    @property
    def fully_unattributed(self) -> bool:
        """Нуль придатних Cause — дійсний стан (D01 §13)."""
        return not self.bookings and self.unattributed_amount \
            == self.force_amount


@dataclass(frozen=True)
class AllocationLedger:
    """Конверт і його сили. Блок 3 §24: `Σ force_loss == envelope`."""
    envelope: AllocationEnvelope
    forces: Tuple[ForceLedger, ...]

    def __post_init__(self):
        if not self.forces:
            raise LedgerError("конверт без сил")
        for f in self.forces:
            if f.envelope_id != self.envelope.envelope_id:
                raise LedgerInvariantViolated(
                    "сила %s посилається на конверт %s, а не %s "
                    "(Блок 3 §8)" % (f.force_canonical_id, f.envelope_id,
                                     self.envelope.envelope_id))
            if f.grain_key != self.envelope.grain_key:
                raise LedgerInvariantViolated(
                    "сила %s на іншому ключі зерна (Блок 3 §24)"
                    % f.force_canonical_id)
        if len({f.force_canonical_id for f in self.forces}) != len(self.forces):
            raise LedgerInvariantViolated("та сама сила двічі в конверті")
        сума = sum((f.force_amount for f in self.forces), decimal.Decimal(0))
        if сума != self.envelope.amount:
            raise LedgerInvariantViolated(
                "Σ force_loss %s != envelope %s (Блок 3 §24)"
                % (сума, self.envelope.amount))

    @property
    def attributed_amount(self) -> decimal.Decimal:
        return sum((f.attributed_amount for f in self.forces),
                   decimal.Decimal(0))

    @property
    def unattributed_amount(self) -> decimal.Decimal:
        return sum((f.unattributed_amount + f.rounding_residual
                    for f in self.forces), decimal.Decimal(0))


# ── ПЕРВИНИ ПЕРЕВІРКИ ПЕРЕТИНУ ───────────────────────────────────────

def _покажчик_перетинів(assessments) -> Dict[Tuple[str, str], Tuple]:
    вихід: Dict[Tuple[str, str], list] = {}
    for a in assessments:
        if not isinstance(a, OverlapAssessment):
            raise LedgerError("оцінка перетину не є OverlapAssessment")
        вихід.setdefault(a.pair, []).append(a)
    return types.MappingProxyType({k: tuple(v) for k, v in вихід.items()})


def _пара_розвʼязана(pair, покажчик) -> Tuple[bool, str]:
    """Чи пара доказово НЕ перетинається за ВСІМА оціненими видами.

    Відсутність оцінки — це `UNRESOLVED`, а не «перетину немає». Саме тут
    леджер відмовляється здогадуватись про причинну незалежність
    (GO §28, Блок 3 §16).
    """
    оцінки = покажчик.get(pair)
    if not оцінки:
        return False, "перетин пари %s не оцінений" % (pair,)
    погані = [o for o in оцінки if o.state not in ПЕРЕТИН_ПРОПУСКАЄ]
    if погані:
        return False, "; ".join(
            "%s=%s" % (o.kind, o.state) for o in погані)
    return True, ""


# ── БРОНЮВАННЯ СИЛИ ──────────────────────────────────────────────────

def book_force(force: ForceEnvelope, candidates, overlaps=(),
               unattributed_carrier_id="loss.unattributed",
               attribution_prefix="attr") -> ForceLedger:
    """Побудувати леджер однієї сили з претензій.

    Порядок кроків — рівно передумови D01 §7, і жоден не переставлений:

      1. придатність доказу по кожному claim (Блок 4 §E4);
      2. власник — придатна Cause (Блок 3 §6);
      3. зерно базове й ключ той самий (Блок 3 §4);
      4. та сама підстава оцінювання (Блок 3 §24);
      5. дублі `effect_claim_id` і дублі `Cause × scope` усунені;
      6. перетини доказово розвʼязані — ІНАКШЕ претензія не бронюється;
      7. і лише тепер — низхідний cap.

    Нормалізації вгору немає ні на якому кроці. Якщо `Σ raw < envelope`,
    залишок лишається `UNATTRIBUTED` (D01 §6).
    """
    if not isinstance(force, ForceEnvelope):
        raise LedgerError("book_force вимагає ForceEnvelope")
    candidates = tuple(candidates)
    покажчик = _покажчик_перетинів(overlaps)
    # Еталон оцінювання беремо ОДИН раз: перша претензія цієї сили задає
    # підставу, решта з нею зіставляється (Блок 3 §24).
    еталон_оцінювання = force_valuation(force, candidates)

    придатні = []
    виключені = []

    def викинути(c, причина, деталь=""):
        виключені.append(ExcludedCandidate(
            effect_claim_id=c.effect_claim_id,
            cause_canonical_id=c.cause_canonical_id,
            raw_effect_estimate=c.raw_effect.amount,
            reason=причина, detail=деталь))

    # ── 1–4 · гейти по одній претензії
    for c in candidates:
        if not isinstance(c, CauseBookingCandidate):
            raise LedgerError("претензія не є CauseBookingCandidate")
        if c.force_canonical_id != force.force_canonical_id:
            raise LedgerError(
                "претензія %s належить силі %s, а не %s"
                % (c.effect_claim_id, c.force_canonical_id,
                   force.force_canonical_id))

        сутність = R.get_entity(c.cause_canonical_id)
        # Власник причинних грошей — ЛИШЕ придатна Cause. Показник, стан,
        # експозиція, сигнал, практика, порушення, дія і радар тут падають,
        # і роль береться з реєстру, а не з префікса назви.
        if сутність.semantic_type != R.SemanticType.CAUSE \
                or сутність.historical_money_role != R.MoneyRole.CAUSE_ELIGIBLE:
            викинути(c, ExclusionReason.NOT_A_CAUSE_MONEY_OWNER,
                     "тип %s · роль %s" % (сутність.semantic_type,
                                           сутність.historical_money_role))
            continue

        клас = c.claim.effect_evidence_class
        if not E.effect_class_permits_cause_money(клас):
            викинути(c, ExclusionReason.EVIDENCE_NOT_ELIGIBLE,
                     "effect_evidence_class = %s" % клас)
            continue
        if c.claim.conflict_state == E.ConflictState.BLOCKING_CONFLICT:
            викинути(c, ExclusionReason.BLOCKING_CONFLICT,
                     "докази розходяться так, що міняється висновок")
            continue
        if клас == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL \
                and not E.transferability_permits_money(
                    c.claim.transferability_state):
            викинути(c, ExclusionReason.TRANSFERABILITY_NOT_PERMITTED,
                     "transferability_state = %s"
                     % c.claim.transferability_state)
            continue
        if not c.grain_key.is_money_base_grain:
            викинути(c, ExclusionReason.WRONG_GRAIN,
                     "зерно %s, а базове — %s"
                     % (c.grain_key.grain, БАЗОВЕ_ЗЕРНО_ГРОШЕЙ))
            continue
        if c.grain_key != force.grain_key:
            викинути(c, ExclusionReason.GRAIN_KEY_MISMATCH,
                     "ключ претензії не той, що в сили")
            continue
        if c.valuation != еталон_оцінювання:
            викинути(c, ExclusionReason.BASIS_MISMATCH,
                     "інша підстава оцінювання")
            continue
        придатні.append(c)

    # ── 5 · дублі
    бачені_claim = {}
    бачені_scope = {}
    без_дублів = []
    for c in придатні:
        if c.effect_claim_id in бачені_claim:
            викинути(c, ExclusionReason.DUPLICATE_EFFECT_CLAIM,
                     "той самий effect_claim_id уже в леджері")
            continue
        ключ = (c.cause_canonical_id, c.effect_scope)
        if ключ in бачені_scope:
            викинути(c, ExclusionReason.DUPLICATE_SCOPE,
                     "та сама Cause × effect_scope уже забронована: одна "
                     "оцінка primary, решта support / validation "
                     "(Блок 3 §19)")
            continue
        бачені_claim[c.effect_claim_id] = c
        бачені_scope[ключ] = c
        без_дублів.append(c)

    # ── 6 · перетини. Жодного здогаду про незалежність.
    заблоковані = {}
    for i, a in enumerate(без_дублів):
        for b in без_дублів[i + 1:]:
            ок, чому = _пара_розвʼязана(
                tuple(sorted((a.effect_claim_id, b.effect_claim_id))),
                покажчик)
            if not ок:
                заблоковані.setdefault(a.effect_claim_id, []).append(чому)
                заблоковані.setdefault(b.effect_claim_id, []).append(чому)
    до_cap = []
    for c in без_дублів:
        if c.effect_claim_id in заблоковані:
            викинути(c, ExclusionReason.UNRESOLVED_OVERLAP,
                     " | ".join(sorted(set(заблоковані[c.effect_claim_id]))))
            continue
        до_cap.append(c)

    # ── 7 · НИЗХІДНИЙ CAP · D01 §7
    #
    # У знаменнику стоять ЛИШЕ дійсні, доказово неперетинні оцінки
    # причинного ефекту. Діагностичні й `RULE_ONLY` претензії до нього не
    # входять — вони вже виключені вище (D01 негативний контроль 10).
    if force.amount == 0 and до_cap:
        # Нульова сила не бронює нічого. Множник 0 був би поза (0; 1], тому
        # претензії виключаються з названою причиною, а не підганяються.
        for c in до_cap:
            викинути(c, ExclusionReason.ZERO_ENVELOPE,
                     "конверт сили нульовий — бронювати нема з чого")
        до_cap = []

    сума_сирих = sum((c.raw_effect.amount for c in до_cap), decimal.Decimal(0))
    if сума_сирих > force.amount:
        cap = force.amount / сума_сирих
        обрізано = True
    else:
        # Σ raw <= envelope → cap_factor = 1 і НІЧОГО не масштабується
        # вгору. Залишок стає UNATTRIBUTED (D01 §6, §7).
        cap = decimal.Decimal(1)
        обрізано = False

    bookings = []
    for n, c in enumerate(до_cap, 1):
        booked = c.raw_effect.amount * cap
        bookings.append(Booking(
            attribution_record_id="%s-%s-%d"
                                  % (attribution_prefix,
                                     force.force_canonical_id.split(".")[-1],
                                     n),
            envelope_id=force.envelope_id,
            force_canonical_id=force.force_canonical_id,
            owner_cause_id=c.cause_canonical_id,
            effect_claim_id=c.effect_claim_id,
            effect_scope=c.effect_scope,
            evidence_money_class=E.block3_money_state(
                c.claim.effect_evidence_class),
            grain_key=c.grain_key,
            raw_effect_estimate=c.raw_effect.amount,
            booked_amount=booked,
            cap_factor=cap,
            capped_by_envelope=обрізано,
            valuation=c.valuation,
            method=c.claim.method,
            run=c.claim.run))

    заброньовано = sum((b.booked_amount for b in bookings),
                       decimal.Decimal(0))
    return ForceLedger(
        force_canonical_id=force.force_canonical_id,
        envelope_id=force.envelope_id,
        grain_key=force.grain_key,
        force_amount=force.amount,
        bookings=tuple(bookings),
        excluded=tuple(виключені),
        unattributed_amount=force.amount - заброньовано,
        unattributed_carrier_id=unattributed_carrier_id,
        cap_factor=cap,
        capped_by_envelope=обрізано)


def force_valuation(force: ForceEnvelope, candidates) -> Optional[
        ValuationBasis]:
    """Підстава оцінювання сили — та сама, що в її претензій.

    Функція існує, щоб «та сама підстава» (Блок 3 §24) перевірялась одним
    місцем. Якщо претензії несуть РІЗНІ підстави, перша задає еталон, а
    решта виключаються з причиною `BASIS_MISMATCH` — мовчазного зведення
    двох валют в одну не буває (правило «дві різні валюти ніколи не
    складаються»).
    """
    for c in candidates:
        if isinstance(c, CauseBookingCandidate) \
                and c.force_canonical_id == force.force_canonical_id:
            return c.valuation
    return None


def book_allocation(envelope: AllocationEnvelope, force_amounts,
                    candidates_by_force, overlaps_by_force=None,
                    unattributed_carrier_id="loss.unattributed"
                    ) -> AllocationLedger:
    """Побудувати леджер конверта з кількох сил.

    `force_amounts` — `{force_canonical_id: Decimal}`. Їхня сума мусить
    дорівнювати конверту (Блок 3 §24); леджер цього не «підганяє», а
    падає, якщо не сходиться.
    """
    overlaps_by_force = overlaps_by_force or {}
    сили = []
    for fid in sorted(force_amounts):
        f = ForceEnvelope(force_canonical_id=fid,
                          envelope_id=envelope.envelope_id,
                          grain_key=envelope.grain_key,
                          amount=force_amounts[fid])
        сили.append(book_force(
            f, candidates_by_force.get(fid, ()),
            overlaps_by_force.get(fid, ()),
            unattributed_carrier_id=unattributed_carrier_id))
    return AllocationLedger(envelope=envelope, forces=tuple(сили))


# ── ОКРУГЛЕННЯ ПОКАЗУ · Блок 3 §17, D01 §8 ───────────────────────────

def round_for_presentation(ledger: ForceLedger,
                           quant=decimal.Decimal("0.01")) -> ForceLedger:
    """Округлити ДЛЯ ПОКАЗУ, не змінивши власності атрибуції.

    Правила, які тут виконуються дослівно:

      * жодна Cause не отримує залишку округлення (D01 §8). Наявна
        поведінка 03-2, де залишок віддається найбільшому механізму,
        скасована;
      * звірка виконується в неокруглених величинах — вони лишаються в
        `raw_effect_estimate` і в вихідному леджері;
      * залишок узгодження лишається `UNATTRIBUTED` — саме це D01 §8
        прямо дозволяє.

    ЧОМУ `ROUND_DOWN`, А НЕ `ROUND_HALF_EVEN`. Половинне округлення могло
    б підняти окремі записи вгору, і тоді `Σ booked` перевищила б конверт,
    а `UNATTRIBUTED` стало б відʼємним — тобто Cause отримала б гроші
    рівно через округлення. `ROUND_DOWN` цього не допускає за побудовою:
    кожен забронований запис не більший за точний, тому залишок завжди
    невідʼємний і завжди неприписаний. Семантичного переможця це не
    створює: вниз ідуть усі однаково.
    """
    нові = []
    for b in ledger.bookings:
        нові.append(Booking(
            attribution_record_id=b.attribution_record_id,
            envelope_id=b.envelope_id,
            force_canonical_id=b.force_canonical_id,
            owner_cause_id=b.owner_cause_id,
            effect_claim_id=b.effect_claim_id,
            effect_scope=b.effect_scope,
            evidence_money_class=b.evidence_money_class,
            grain_key=b.grain_key,
            raw_effect_estimate=b.raw_effect_estimate,
            booked_amount=b.booked_amount.quantize(
                quant, rounding=decimal.ROUND_DOWN),
            cap_factor=b.cap_factor,
            capped_by_envelope=b.capped_by_envelope,
            valuation=b.valuation, method=b.method, run=b.run))
    заброньовано = sum((b.booked_amount for b in нові), decimal.Decimal(0))
    неприписане = (ledger.unattributed_amount + ledger.rounding_residual
                   ).quantize(quant, rounding=decimal.ROUND_DOWN)
    залишок = ledger.force_amount - заброньовано - неприписане
    return ForceLedger(
        force_canonical_id=ledger.force_canonical_id,
        envelope_id=ledger.envelope_id,
        grain_key=ledger.grain_key,
        force_amount=ledger.force_amount,
        bookings=tuple(нові),
        excluded=ledger.excluded,
        unattributed_amount=неприписане,
        unattributed_carrier_id=ledger.unattributed_carrier_id,
        cap_factor=ledger.cap_factor,
        capped_by_envelope=ledger.capped_by_envelope,
        rounding_residual=залишок)
