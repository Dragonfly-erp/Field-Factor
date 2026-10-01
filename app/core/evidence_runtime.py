# -*- coding: utf-8 -*-
"""Рантайм доказу й стану даних · машинне представлення Блоку 4.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ. Блок 4 залочив координати доказу в Markdown, і
Markdown лишається владою, яку читає людина. Рантайм його НЕ розбирає: тут
стоїть явне машинне представлення тих самих значень, а сторожа
`перевірки/канонічні_claims_і_evidence.py` щоразу доводить, що словники
збігаються з документом до одного значення.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ. Він не бронює грошей, не рахує врожаю, не чіпає
жодного наявного споживача. `механізми.py`, `причини.py`, `площини_поля.py`,
`фактор_господарства.py`, Radar A/B, екрани й конвеєр Report працюють як
раніше. Це словник і незмінні записи, не перемикання.

ГОЛОВНИЙ ЗАКОН, ЯКИЙ ТУТ РЕАЛІЗОВАНИЙ СТРУКТУРНО, А НЕ НА СЛОВО
(Блок 4 §0, §1):

    DO WE HAVE DATA?      ≠ HOW WAS THE VALUE OBTAINED?
    ≠ HOW STRONG IS THE EVIDENCE?
    ≠ DOES IT SUPPORT A CAUSAL EFFECT?
    ≠ HAS THE PRODUCT APPROVED ITS USE?

Єдиного універсального `status` тут немає і не буде (Блок 4 §I1). Кожна
координата — окреме поле з власним словником, і жодна не підміняє іншої.

    MISSING ≠ ZERO · UNKNOWN ≠ FALSE · NO_SIGNAL ≠ ZERO_EFFECT
    MODEL ≠ MEASUREMENT · SOURCE ≠ EVIDENCE · APPROVED ≠ TRUE
    CORRELATION ≠ CAUSAL_IDENTIFICATION

Невідоме НЕ представляється магічним числом. Ні `-1`, ні `999`, ні `0`:
для цього є `NumericValue.unknown(...)`, який не віддає числа взагалі, а
`.amount` на ньому кидає `UnknownValueError`. Це єдиний спосіб зробити
тиху підміну `unknown → 0` неможливою, а не лише небажаною.

Джерела влади · Product `2ad9474`:
  docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md   координати доказу
  docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md              finding · coverage
  docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md     право на гроші
  docs/FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0.md      провенанс прогону
"""
import decimal
from dataclasses import dataclass
from typing import Optional, Tuple

__all__ = [
    "DataState", "OriginType", "FindingState", "EffectEvidenceClass",
    "EvidenceStrength", "TransferabilityState", "ConflictState",
    "ApprovalState", "TemporalState", "MissingReason",
    "ProvenanceIncompleteReason", "ActionEvidenceClass", "EffectScope",
    "Grain", "Block3MoneyState",
    "ДОЗВОЛЕНІ_СТАНИ_ДАНИХ", "ДОЗВОЛЕНІ_ПОХОДЖЕННЯ", "ДОЗВОЛЕНІ_ЗНАХІДКИ",
    "ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ", "ДОЗВОЛЕНІ_СИЛИ_ДОКАЗУ",
    "ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ", "ДОЗВОЛЕНІ_СТАНИ_КОНФЛІКТУ",
    "ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ", "ДОЗВОЛЕНІ_СТАНИ_ЧАСУ",
    "ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ", "ДОЗВОЛЕНІ_КЛАСИ_ДІЇ",
    "ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ", "ДОЗВОЛЕНІ_ЗЕРНА",
    "КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ", "ПЕРЕНОС_З_ПРАВОМ_НА_ГРОШІ",
    "ПОХОДЖЕННЯ_ПОХІДНІ", "ПОХОДЖЕННЯ_НЕ_ВИМІР", "СТАНИ_ДАНИХ_ПРИДАТНІ",
    "EvidenceError", "UnknownValueError", "InvalidEvidenceState",
    "NumericValue", "Coverage", "SourceRef", "TransferredEffect",
    "TemporalValidity", "MethodProvenance", "RunProvenance",
    "effect_class_permits_cause_money", "transferability_permits_money",
    "block3_money_state", "grain_transformation_required",
    "ensure_in_vocabulary",
]


class EvidenceError(Exception):
    """Базова помилка рантайму доказу."""


class UnknownValueError(EvidenceError):
    """Спроба прочитати число з невідомої величини.

    Саме тут закон `MISSING ≠ ZERO` перестає бути побажанням. Невідома
    величина числа не має; код, який хоче його взяти, падає, а не отримує
    нуль, який далі поїде в середнє, суму й гроші.
    """


class InvalidEvidenceState(EvidenceError):
    """Значення поза контрольованим словником Блоку 4."""


# ── A1 · ДОСТУПНІСТЬ ДАНИХ ───────────────────────────────────────────
#
# Блок 4 A1. `INFERRED`, `MODELLED`, `RULE-BASED` тут НЕ зʼявляються: вони
# описують походження, не доступність. Модель законно має одночасно
# `data_state = AVAILABLE` і `origin_type = MODELLED_ESTIMATE`.
#
# Паралельного `PARTIAL_COVERAGE` теж немає — контракт прямо каже
# використовувати `PARTIAL`, а покриття описує окремий контракт `Coverage`.
class DataState:
    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    NOT_MEASURED = "NOT_MEASURED"
    INSUFFICIENT_SAMPLE = "INSUFFICIENT_SAMPLE"
    INVALID = "INVALID"
    METHOD_UNDEFINED = "METHOD_UNDEFINED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    BLOCKED = "BLOCKED"


ДОЗВОЛЕНІ_СТАНИ_ДАНИХ: frozenset = frozenset({
    DataState.AVAILABLE, DataState.PARTIAL, DataState.NOT_MEASURED,
    DataState.INSUFFICIENT_SAMPLE, DataState.INVALID,
    DataState.METHOD_UNDEFINED, DataState.NOT_APPLICABLE, DataState.BLOCKED,
})

# Стани, за яких claim вважається розвʼязаним у сенсі інваріанта E5-1.
СТАНИ_ДАНИХ_ПРИДАТНІ: frozenset = frozenset({
    DataState.AVAILABLE, DataState.PARTIAL,
})


# ── A2 · ПОХОДЖЕННЯ ──────────────────────────────────────────────────
class OriginType:
    DIRECT_MEASUREMENT = "DIRECT_MEASUREMENT"
    OBSERVED_RECORD = "OBSERVED_RECORD"
    DECLARED_VALUE = "DECLARED_VALUE"
    DERIVED_CALCULATION = "DERIVED_CALCULATION"
    MODELLED_ESTIMATE = "MODELLED_ESTIMATE"
    LOCAL_ASSOCIATION = "LOCAL_ASSOCIATION"
    EXTERNAL_RESEARCH = "EXTERNAL_RESEARCH"
    TRANSFERRED_BENCHMARK = "TRANSFERRED_BENCHMARK"
    NORMATIVE_RULE = "NORMATIVE_RULE"
    EXPERT_RULE = "EXPERT_RULE"
    OWNER_POLICY = "OWNER_POLICY"
    UNKNOWN_ORIGIN = "UNKNOWN_ORIGIN"


ДОЗВОЛЕНІ_ПОХОДЖЕННЯ: frozenset = frozenset({
    OriginType.DIRECT_MEASUREMENT, OriginType.OBSERVED_RECORD,
    OriginType.DECLARED_VALUE, OriginType.DERIVED_CALCULATION,
    OriginType.MODELLED_ESTIMATE, OriginType.LOCAL_ASSOCIATION,
    OriginType.EXTERNAL_RESEARCH, OriginType.TRANSFERRED_BENCHMARK,
    OriginType.NORMATIVE_RULE, OriginType.EXPERT_RULE,
    OriginType.OWNER_POLICY, OriginType.UNKNOWN_ORIGIN,
})

# Похідне / модельоване походження вимагає методу й батьківських claims
# (інваріант E5-13). Виміряні входи НЕ роблять вихід виміром (E5-12).
ПОХОДЖЕННЯ_ПОХІДНІ: frozenset = frozenset({
    OriginType.DERIVED_CALCULATION, OriginType.MODELLED_ESTIMATE,
    OriginType.LOCAL_ASSOCIATION, OriginType.TRANSFERRED_BENCHMARK,
})

# Походження, яке НІКОЛИ не є прямим виміром. Тримається окремим переліком,
# щоб `MODELLED_ESTIMATE != DIRECT_MEASUREMENT` (E5-10) не покладалось на
# порівняння двох рядків десь у виклику.
ПОХОДЖЕННЯ_НЕ_ВИМІР: frozenset = frozenset(
    ДОЗВОЛЕНІ_ПОХОДЖЕННЯ - {OriginType.DIRECT_MEASUREMENT})


# ── B1 · СТАН ЗНАХІДКИ ───────────────────────────────────────────────
#
# Блок 1 §13 встановив ці чотири, і Блок 4 їх не переозначає — лише
# уточнює, що `UNKNOWN` супроводжується явною `missing_reason`.
class FindingState:
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    UNKNOWN = "UNKNOWN"
    NOT_APPLICABLE = "NOT_APPLICABLE"


ДОЗВОЛЕНІ_ЗНАХІДКИ: frozenset = frozenset({
    FindingState.PRESENT, FindingState.ABSENT,
    FindingState.UNKNOWN, FindingState.NOT_APPLICABLE,
})


# ── A5 · КЛАС ДОКАЗУ ЕФЕКТУ ──────────────────────────────────────────
#
# Це найгостріша координата: саме вона вирішує право на історичні причинні
# гроші. Але САМА ВОНА ГРОШЕЙ НЕ БРОНЮЄ — вона лише виражає клас доказу.
# Бронювання живе в леджері (B6.3) і вимагає ще експозиції, зерна,
# конфлікту й розвʼязаного перетину.
class EffectEvidenceClass:
    LOCAL_IDENTIFIED = "LOCAL_IDENTIFIED"
    TRANSFERRED_EXTERNAL = "TRANSFERRED_EXTERNAL"
    ASSOCIATION_ONLY = "ASSOCIATION_ONLY"
    RULE_ONLY = "RULE_ONLY"
    UNKNOWN_EFFECT = "UNKNOWN_EFFECT"
    NOT_APPLICABLE = "NOT_APPLICABLE"


ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ: frozenset = frozenset({
    EffectEvidenceClass.LOCAL_IDENTIFIED,
    EffectEvidenceClass.TRANSFERRED_EXTERNAL,
    EffectEvidenceClass.ASSOCIATION_ONLY,
    EffectEvidenceClass.RULE_ONLY,
    EffectEvidenceClass.UNKNOWN_EFFECT,
    EffectEvidenceClass.NOT_APPLICABLE,
})

# Блок 4 A5 / E4 і Блок 3 §18: рівно два класи придатні до історичних
# причинних грошей. Четвертого money-класу не створюється (Блок 4 §H).
КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ: frozenset = frozenset({
    EffectEvidenceClass.LOCAL_IDENTIFIED,
    EffectEvidenceClass.TRANSFERRED_EXTERNAL,
})


class Block3MoneyState:
    """Три money-стани Блоку 3, виведені з класу доказу Блоку 4.

    Блок 3 §18 лишається авторитетним і не переписується. Блок 4 §H лише
    каже, з чого ці стани виводяться.
    """
    ATTRIBUTED_LOCAL = "ATTRIBUTED_LOCAL"            # «ВИМІРЯНО ТУТ»
    ATTRIBUTED_TRANSFERRED = "ATTRIBUTED_TRANSFERRED"  # «НОРМА З ДОСЛІДІВ»
    NO_BOOKING = "NO_BOOKING"                        # «НЕВІДОМО» → UNATTRIBUTED


# ── A9 · СИЛА ДОКАЗУ ─────────────────────────────────────────────────
#
# Лише підсумкова координата. Вона НЕ замінює походження, покриття,
# розміру вибірки, класу ефекту, невизначеності чи переносності (A9).
# Legacy A/B/C/D тут немає: Блок 4 A9 його `RETIRE AS CANONICAL`, і
# автоматичне `A → HIGH` заборонене.
class EvidenceStrength:
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"
    UNASSESSED = "UNASSESSED"


ДОЗВОЛЕНІ_СИЛИ_ДОКАЗУ: frozenset = frozenset({
    EvidenceStrength.HIGH, EvidenceStrength.MODERATE,
    EvidenceStrength.LOW, EvidenceStrength.UNASSESSED,
})


# ── A8 · ПЕРЕНОСНІСТЬ ────────────────────────────────────────────────
class TransferabilityState:
    DIRECT_MATCH = "DIRECT_MATCH"
    ACCEPTABLE_TRANSFER = "ACCEPTABLE_TRANSFER"
    LIMITED_TRANSFER = "LIMITED_TRANSFER"
    NOT_TRANSFERABLE = "NOT_TRANSFERABLE"
    UNASSESSED = "UNASSESSED"


ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ: frozenset = frozenset({
    TransferabilityState.DIRECT_MATCH,
    TransferabilityState.ACCEPTABLE_TRANSFER,
    TransferabilityState.LIMITED_TRANSFER,
    TransferabilityState.NOT_TRANSFERABLE,
    TransferabilityState.UNASSESSED,
})

# Блок 4 A8 + інваріант E5-21. `LIMITED_TRANSFER` за замовчуванням грошей
# НЕ створює: «не створює забукованих історичних грошей, якщо метод явно
# не дозволяє цей клас». Явного дозволу в залочених документах немає,
# тому тут його немає теж — вигадувати його виконавець не має права.
ПЕРЕНОС_З_ПРАВОМ_НА_ГРОШІ: frozenset = frozenset({
    TransferabilityState.DIRECT_MATCH,
    TransferabilityState.ACCEPTABLE_TRANSFER,
})


# ── A11 · КОНФЛІКТ ───────────────────────────────────────────────────
class ConflictState:
    NO_CONFLICT = "NO_CONFLICT"
    NON_BLOCKING_CONFLICT = "NON_BLOCKING_CONFLICT"
    BLOCKING_CONFLICT = "BLOCKING_CONFLICT"
    UNASSESSED = "UNASSESSED"


ДОЗВОЛЕНІ_СТАНИ_КОНФЛІКТУ: frozenset = frozenset({
    ConflictState.NO_CONFLICT, ConflictState.NON_BLOCKING_CONFLICT,
    ConflictState.BLOCKING_CONFLICT, ConflictState.UNASSESSED,
})


# ── A10 · ЗАТВЕРДЖЕННЯ ───────────────────────────────────────────────
#
# УВАГА · ЦЕ НЕ ТОЙ САМИЙ СЛОВНИК, ЩО В `parameter_authority.py`.
#
# Блок 4 A10 описує затвердження ОДНОГО claim і має рівно чотири значення.
# `parameter_authority.ApprovalState` описує, що про себе каже ДЖЕРЕЛО
# РОДИНИ ПАРАМЕТРІВ, і має пʼять інших (`MIXED`, `DRAFT`, `UNDECLARED`).
# Це дві різні осі двох різних обʼєктів. Автоматичного відображення між
# ними НЕМА і бути не може: `MIXED` означає «всередині різне, дивись
# поіменно», і звести його до жодного з чотирьох станів claim не можна.
# Сторожа тримає окремі ворота саме на те, щоб ці словники не злилися.
#
# І головне (A10): `APPROVED ≠ SCIENTIFICALLY TRUE`. Затвердження не
# підіймає силу доказу, а сила доказу не дає затвердження.
class ApprovalState:
    OWNER_APPROVED = "OWNER_APPROVED"
    PROVISIONAL = "PROVISIONAL"
    NOT_REVIEWED = "NOT_REVIEWED"
    REJECTED = "REJECTED"


ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ: frozenset = frozenset({
    ApprovalState.OWNER_APPROVED, ApprovalState.PROVISIONAL,
    ApprovalState.NOT_REVIEWED, ApprovalState.REJECTED,
})


# ── A15 · ЧАСОВА ЧИННІСТЬ ────────────────────────────────────────────
class TemporalState:
    CURRENT_BY_RULE = "CURRENT_BY_RULE"
    AGE_KNOWN_VALIDITY_UNASSESSED = "AGE_KNOWN_VALIDITY_UNASSESSED"
    STALE_BY_RULE = "STALE_BY_RULE"
    DATE_UNKNOWN = "DATE_UNKNOWN"
    NOT_TIME_SENSITIVE = "NOT_TIME_SENSITIVE"


ДОЗВОЛЕНІ_СТАНИ_ЧАСУ: frozenset = frozenset({
    TemporalState.CURRENT_BY_RULE,
    TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
    TemporalState.STALE_BY_RULE, TemporalState.DATE_UNKNOWN,
    TemporalState.NOT_TIME_SENSITIVE,
})


# ── B · ТАКСОНОМІЯ ВІДСУТНОСТІ ───────────────────────────────────────
#
# Блок 4 §B. Контракт прямо каже: «не всі вони є значеннями одного поля;
# частина виводиться з `data_state + effect state + finding`». Тому це
# контрольований словник ПРИЧИНИ, який стоїть ПОРУЧ із `data_state`, а не
# замість нього, і жодну з координат не підміняє.
class MissingReason:
    NOT_MEASURED = "NOT_MEASURED"
    PARTIAL = "PARTIAL"
    INSUFFICIENT_SAMPLE = "INSUFFICIENT_SAMPLE"
    METHOD_UNDEFINED = "METHOD_UNDEFINED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    INVALID_INPUT = "INVALID_INPUT"
    EXPOSURE_KNOWN_EFFECT_UNKNOWN = "EXPOSURE_KNOWN_EFFECT_UNKNOWN"
    EFFECT_AVAILABLE_EXPOSURE_UNKNOWN = "EFFECT_AVAILABLE_EXPOSURE_UNKNOWN"
    NO_SIGNAL_DETECTED = "NO_SIGNAL_DETECTED"
    VERIFIED_ABSENT = "VERIFIED_ABSENT"
    BLOCKED_BY_DEPENDENCY = "BLOCKED_BY_DEPENDENCY"
    PROVENANCE_INCOMPLETE = "PROVENANCE_INCOMPLETE"
    DATE_UNKNOWN = "DATE_UNKNOWN"
    CONFLICTED_EVIDENCE = "CONFLICTED_EVIDENCE"


ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ: frozenset = frozenset({
    MissingReason.NOT_MEASURED, MissingReason.PARTIAL,
    MissingReason.INSUFFICIENT_SAMPLE, MissingReason.METHOD_UNDEFINED,
    MissingReason.NOT_APPLICABLE, MissingReason.INVALID_INPUT,
    MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN,
    MissingReason.EFFECT_AVAILABLE_EXPOSURE_UNKNOWN,
    MissingReason.NO_SIGNAL_DETECTED, MissingReason.VERIFIED_ABSENT,
    MissingReason.BLOCKED_BY_DEPENDENCY,
    MissingReason.PROVENANCE_INCOMPLETE, MissingReason.DATE_UNKNOWN,
    MissingReason.CONFLICTED_EVIDENCE,
})


class ProvenanceIncompleteReason:
    """Блок 4 A15 · `DATE_UNKNOWN` і «загубилось у перетворенні» — різне.

    `DATE_UNKNOWN` — джерело справді не містило дати.
    `DROPPED_IN_TRANSFORMATION` — дата в батька БУЛА і загубилась.
    Інваріант E5-34 забороняє називати друге першим.
    """
    DROPPED_IN_TRANSFORMATION = "DROPPED_IN_TRANSFORMATION"


# ── A16 · ДОКАЗ ДІЇ ──────────────────────────────────────────────────
#
# Окрема вісь. `CAUSE_EVIDENCE MUST NOT AUTO-PROPAGATE TO ACTION_EVIDENCE`
# (A16, інваріанти E5-42…44). Сильна причина зі слабкою дією лишається
# саме цим.
class ActionEvidenceClass:
    STRONG_ACTION_EVIDENCE = "STRONG_ACTION_EVIDENCE"
    SUPPORTED_ACTION = "SUPPORTED_ACTION"
    RULE_BASED_ACTION = "RULE_BASED_ACTION"
    EXPLORATORY_ACTION = "EXPLORATORY_ACTION"
    UNKNOWN_ACTION_EFFECT = "UNKNOWN_ACTION_EFFECT"


ДОЗВОЛЕНІ_КЛАСИ_ДІЇ: frozenset = frozenset({
    ActionEvidenceClass.STRONG_ACTION_EVIDENCE,
    ActionEvidenceClass.SUPPORTED_ACTION,
    ActionEvidenceClass.RULE_BASED_ACTION,
    ActionEvidenceClass.EXPLORATORY_ACTION,
    ActionEvidenceClass.UNKNOWN_ACTION_EFFECT,
})


# ── ОБЛАСТЬ ЕФЕКТУ ───────────────────────────────────────────────────
#
# Блок 3 §9 перелічує, що саме оцінено; D01 §4 повторює той самий перелік
# і додає закон: причинна глибина у виборі власника участі НЕ бере.
class EffectScope:
    TOTAL = "TOTAL"
    DIRECT = "DIRECT"
    MEDIATED_PATH_SPECIFIC = "MEDIATED_PATH_SPECIFIC"
    INTERACTION = "INTERACTION"


ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ: frozenset = frozenset({
    EffectScope.TOTAL, EffectScope.DIRECT,
    EffectScope.MEDIATED_PATH_SPECIFIC, EffectScope.INTERACTION,
})


# ── A14 · ЗЕРНО ──────────────────────────────────────────────────────
#
# Стартовий словник Блоку 4 A14, рівно дванадцять значень. Голого `CROP`
# тут немає: Блок 3 §4 називає `crop` рівнем АГРЕГАЦІЇ грошей, а не
# зерном evidence-запису, і додавати його до цього словника виконавець
# права не має.
class Grain:
    SAMPLE = "SAMPLE"
    ZONE = "ZONE"
    FIELD = "FIELD"
    FIELD_YEAR = "FIELD_YEAR"
    FIELD_CROP = "FIELD_CROP"
    FIELD_CROP_YEAR = "FIELD_CROP_YEAR"
    CROP_YEAR = "CROP_YEAR"
    FARM_YEAR = "FARM_YEAR"
    FARM = "FARM"
    OPERATION_EVENT = "OPERATION_EVENT"
    PHENOLOGICAL_PHASE = "PHENOLOGICAL_PHASE"
    LITERATURE_POPULATION = "LITERATURE_POPULATION"


ДОЗВОЛЕНІ_ЗЕРНА: frozenset = frozenset({
    Grain.SAMPLE, Grain.ZONE, Grain.FIELD, Grain.FIELD_YEAR,
    Grain.FIELD_CROP, Grain.FIELD_CROP_YEAR, Grain.CROP_YEAR,
    Grain.FARM_YEAR, Grain.FARM, Grain.OPERATION_EVENT,
    Grain.PHENOLOGICAL_PHASE, Grain.LITERATURE_POPULATION,
})


def grain_transformation_required(from_grain: str, to_grain: str) -> bool:
    """Чи потрібне явне `aggregation_rule` / `inference_rule` (A14, E5-28).

    Будь-яка зміна зерна потребує явного правила. Тихого розширення зерна
    немає — тому функція каже `True` на кожну відмінність, а не лише на
    «підозрілі» напрямки. Односторонньої поблажки «вниз можна» контракт
    не дає.
    """
    _перевір_зерно(from_grain)
    _перевір_зерно(to_grain)
    return from_grain != to_grain


# ── ПЕРЕВІРКИ СЛОВНИКІВ ──────────────────────────────────────────────

def ensure_in_vocabulary(значення, словник, назва):
    """Значення мусить стояти в контрольованому словнику Блоку 4.

    Публічна саме тому, що `canonical_claims` і леджер B6.3 перевіряють
    ТИМИ САМИМИ воротами. Друга копія перевірки — це другий словник, який
    з часом розійдеться з першим.
    """
    if значення not in словник:
        raise InvalidEvidenceState(
            "%s: %r поза контрольованим словником Блоку 4" % (назва, значення))
    return значення


_перевір = ensure_in_vocabulary   # коротка назва для внутрішніх викликів


def _перевір_зерно(g):
    return _перевір(g, ДОЗВОЛЕНІ_ЗЕРНА, "grain")


# ── ЧИСЛО, ЯКЕ МОЖЕ БУТИ НЕВІДОМИМ ───────────────────────────────────

@dataclass(frozen=True)
class NumericValue:
    """Числова величина, у якій «невідомо» не є числом.

    Блок 4 B2: `value = 0` законне ЛИШЕ тоді, коли нуль сам є валідним
    спостереженим або похідним результатом. Невідоме — це `value = null`
    плюс явна причина.

    Реалізація робить підміну структурно неможливою:

      * `NumericValue.known(0)`   → справжній нуль, `.amount == 0`;
      * `NumericValue.unknown(r)` → `.amount` кидає `UnknownValueError`.

    Магічних чисел (`-1`, `999`, `0`) для «невідомо» не існує. Причина
    відсутності обовʼязкова саме тут, а не десь у виклику: без неї
    невідоме знову стало б безпричинним, а з часом — нулем.

    Числа тримаються в `Decimal`, а не у float: леджер B6.3 має право
    зводити копійки точно, а float цього не дає. Конвертація йде через
    `str()`, тому `0.1` не перетворюється на `0.1000000000000000055…`.
    """
    amount_raw: Optional[decimal.Decimal]
    missing_reason: Optional[str] = None

    @classmethod
    def known(cls, amount) -> "NumericValue":
        if amount is None:
            raise InvalidEvidenceState(
                "known(None): відоме число не буває None — це unknown()")
        if isinstance(amount, bool):
            raise InvalidEvidenceState(
                "known(bool): булеве не є числовою величиною")
        return cls(decimal.Decimal(str(amount)), None)

    @classmethod
    def unknown(cls, missing_reason: str) -> "NumericValue":
        _перевір(missing_reason, ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ,
                 "missing_reason")
        return cls(None, missing_reason)

    @property
    def is_known(self) -> bool:
        return self.amount_raw is not None

    @property
    def amount(self) -> decimal.Decimal:
        if self.amount_raw is None:
            raise UnknownValueError(
                "величина невідома (%s) — числа немає; нуль тут заборонений "
                "Блоком 4 B2" % (self.missing_reason,))
        return self.amount_raw

    def __post_init__(self):
        if self.amount_raw is None and self.missing_reason is None:
            raise InvalidEvidenceState(
                "невідома величина без причини: Блок 4 B1 вимагає "
                "missing_reason при finding UNKNOWN")
        if self.amount_raw is not None and self.missing_reason is not None:
            raise InvalidEvidenceState(
                "відома величина з причиною відсутності: або число, або "
                "причина, не обидва")


# ── A13 · ПОКРИТТЯ ───────────────────────────────────────────────────

@dataclass(frozen=True)
class Coverage:
    """Покриття ЧОГО, серед ЯКОЇ популяції, за ЯКИЙ час і зерно (A13).

    `72 %` саме по собі покриттям не є. Тому `fraction` тут — похідна
    величина, а не поле: перейменувати `10 / 23` на `10 / 133`, не
    змінивши визначення популяції, неможливо за побудовою (E5-26).

    І окремо (E5-27): покриття НЕ є силою доказу. Покриття 100 % зі
    слабкою причинною ідентифікацією — нормальний стан.
    """
    numerator: int
    denominator: int
    denominator_definition: str
    grain: str
    time_window: Optional[str] = None
    exclusions: Tuple[str, ...] = ()
    missing_reasons: Tuple[str, ...] = ()

    def __post_init__(self):
        _перевір_зерно(self.grain)
        if not isinstance(self.numerator, int) or isinstance(
                self.numerator, bool):
            raise InvalidEvidenceState("numerator мусить бути цілим")
        if not isinstance(self.denominator, int) or isinstance(
                self.denominator, bool):
            raise InvalidEvidenceState("denominator мусить бути цілим")
        if self.denominator <= 0:
            raise InvalidEvidenceState(
                "denominator = %r: покриття без популяції не буває (A13)"
                % (self.denominator,))
        if self.numerator < 0:
            raise InvalidEvidenceState("numerator відʼємний")
        if self.numerator > self.denominator:
            raise InvalidEvidenceState(
                "numerator %d > denominator %d (E5-24)"
                % (self.numerator, self.denominator))
        if not (self.denominator_definition or "").strip():
            raise InvalidEvidenceState(
                "denominator_definition порожнє: «покриття ЧОГО серед ЯКОЇ "
                "популяції» мусить бути сказане (A13)")
        for r in self.missing_reasons:
            _перевір(r, ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ, "missing_reason")

    @property
    def fraction(self) -> decimal.Decimal:
        return (decimal.Decimal(self.numerator)
                / decimal.Decimal(self.denominator))


# ── A7 / E3 · ДЖЕРЕЛО ────────────────────────────────────────────────

@dataclass(frozen=True)
class SourceRef:
    """Посилання на джерело. `SOURCE ≠ EVIDENCE` (A7).

    URL сам собою не надає жодного класу доказу, тому тут немає і не буде
    поля, яке підіймало б клас доказу за фактом наявності джерела.
    """
    source_id: str
    source_kind: str
    source_version: Optional[str] = None
    location: Optional[str] = None

    def __post_init__(self):
        if not (self.source_id or "").strip():
            raise InvalidEvidenceState("source_id порожній")
        if not (self.source_kind or "").strip():
            raise InvalidEvidenceState("source_kind порожній")


# ── A8 · ПЕРЕНЕСЕНИЙ ЕФЕКТ ───────────────────────────────────────────

@dataclass(frozen=True)
class TransferredEffect:
    """Мінімальна структура перенесеного зовнішнього ефекту (A8).

    Обовʼязкові за інваріантами E5-18…22: джерело, переносність і
    посилання на ВІДОМУ локальну експозицію. Зовнішній ефект без відомої
    сумісної локальної експозиції атрибуції поля не створює — тому
    `local_exposure_reference` тут не необовʼязкове поле.
    """
    source: SourceRef
    central: decimal.Decimal
    unit: str
    target_context: str
    transferability_state: str
    local_exposure_reference: str
    low: Optional[decimal.Decimal] = None
    high: Optional[decimal.Decimal] = None
    applicability: Optional[str] = None

    def __post_init__(self):
        _перевір(self.transferability_state, ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ,
                 "transferability_state")
        if not (self.unit or "").strip():
            raise InvalidEvidenceState(
                "перенесений ефект без одиниці: число без одиниці — не число")
        if not (self.target_context or "").strip():
            raise InvalidEvidenceState("target_context порожній (A8)")
        if not (self.local_exposure_reference or "").strip():
            raise InvalidEvidenceState(
                "local_exposure_reference порожнє: зовнішній ефект без "
                "відомої локальної експозиції атрибуції поля не створює "
                "(E5-22)")
        if self.low is not None and self.high is not None:
            if self.low > self.high:
                raise InvalidEvidenceState("low > high у діапазоні ефекту")


# ── A15 · ЧАСОВА ЧИННІСТЬ ЗАПИСУ ─────────────────────────────────────

@dataclass(frozen=True)
class TemporalValidity:
    """Час claim. FieldFactor НЕ вигадує агрономічних строків придатності.

    Інваріанти E5-32 / E5-33: без явного правила чинності з джерела
    старість сама по собі `STALE_BY_RULE` НЕ дає. Тому `STALE_BY_RULE`
    тут вимагає названого `validity_rule`, а не лише дати.
    """
    temporal_state: str
    observed_at: Optional[str] = None
    valid_from: Optional[str] = None
    valid_to: Optional[str] = None
    as_of: Optional[str] = None
    validity_rule: Optional[str] = None
    provenance_incomplete_reason: Optional[str] = None

    def __post_init__(self):
        _перевір(self.temporal_state, ДОЗВОЛЕНІ_СТАНИ_ЧАСУ, "temporal_state")
        має_дату = any((self.observed_at, self.valid_from, self.as_of))
        if self.temporal_state == TemporalState.STALE_BY_RULE:
            if not (self.validity_rule or "").strip():
                raise InvalidEvidenceState(
                    "STALE_BY_RULE без validity_rule: старість сама не "
                    "робить вимір застарілим (E5-32, E5-33)")
        if self.temporal_state == TemporalState.DATE_UNKNOWN and має_дату:
            raise InvalidEvidenceState(
                "DATE_UNKNOWN разом із датою: DATE_UNKNOWN означає, що "
                "ДЖЕРЕЛО дати не містило (A15)")
        if self.temporal_state in (
                TemporalState.CURRENT_BY_RULE,
                TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED) and not має_дату:
            raise InvalidEvidenceState(
                "%s без observed_at / valid_from / as_of (E5-31)"
                % self.temporal_state)
        if self.provenance_incomplete_reason is not None:
            _перевір(self.provenance_incomplete_reason,
                     frozenset({
                         ProvenanceIncompleteReason.DROPPED_IN_TRANSFORMATION}),
                     "provenance_incomplete_reason")
            if self.temporal_state == TemporalState.DATE_UNKNOWN:
                raise InvalidEvidenceState(
                    "втрачений у перетворенні провенанс називається "
                    "PROVENANCE_INCOMPLETE / DROPPED_IN_TRANSFORMATION, а не "
                    "DATE_UNKNOWN (A15, E5-34)")


# ── D01 §12 · ПРОВЕНАНС МЕТОДУ Й ПРОГОНУ ─────────────────────────────

@dataclass(frozen=True)
class MethodProvenance:
    """Походження методу claim. Значень параметрів тут НЕМА.

    Авторитет параметра живе в `parameter_authority.py` (B6.1), і цей
    запис на нього ПОСИЛАЄТЬСЯ, а не копіює значень. Копія була б другим
    джерелом істини — рівно те, від чого B6.1 будувався.
    """
    method_id: str
    method_version: str
    parameter_id: Optional[str] = None
    parameter_set_id: Optional[str] = None
    parameter_version: Optional[str] = None
    parameter_hash: Optional[str] = None

    def __post_init__(self):
        if not (self.method_id or "").strip():
            raise InvalidEvidenceState("method_id порожній")
        if not (self.method_version or "").strip():
            raise InvalidEvidenceState(
                "method_version порожня: версію не вигадуємо, але й "
                "безіменного методу не буває")


@dataclass(frozen=True)
class RunProvenance:
    """Провенанс прогону · перелік D01 §12 і Блок 5 §4.2.

    Оцінювання (`valuation_*`) тут необовʼязкове: claim про pH грошей не
    оцінює. Леджер B6.3 вимагатиме його на грошовому записі окремо —
    саме тому це поле не робиться обовʼязковим тут, де воно частіше не
    застосовне.
    """
    run_id: str
    product_code_sha: Optional[str] = None
    report_code_sha: Optional[str] = None
    data_snapshot: Optional[str] = None
    cohort: Optional[str] = None
    time_window: Optional[str] = None
    valuation_method: Optional[str] = None
    price_source: Optional[str] = None
    price_date: Optional[str] = None

    def __post_init__(self):
        if not (self.run_id or "").strip():
            raise InvalidEvidenceState("run_id порожній")

    @property
    def has_valuation(self) -> bool:
        """Чи повний контур оцінювання (Блок 3 §5 · «число без валюти»)."""
        return all((self.valuation_method, self.price_source, self.price_date))


# ── ПРАВО НА ГРОШІ · ЛИШЕ ВИСЛОВЛЕННЯ КЛАСУ, НЕ БРОНЮВАННЯ ───────────

def effect_class_permits_cause_money(effect_evidence_class: str) -> bool:
    """Чи клас доказу взагалі ПРИДАТНИЙ до історичних причинних грошей.

    `True` НЕ означає, що гроші є. Це необхідна, а не достатня умова:
    леджер B6.3 додатково вимагає локальної експозиції, сумісного зерна,
    розвʼязаного перетину й неблокувального конфлікту.
    """
    _перевір(effect_evidence_class, ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ,
             "effect_evidence_class")
    return effect_evidence_class in КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ


def transferability_permits_money(transferability_state: str) -> bool:
    """Інваріант E5-21 плюс поведінка `LIMITED_TRANSFER` за замовчуванням."""
    _перевір(transferability_state, ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ,
             "transferability_state")
    return transferability_state in ПЕРЕНОС_З_ПРАВОМ_НА_ГРОШІ


def block3_money_state(effect_evidence_class: str) -> str:
    """Відображення Блоку 4 §H у три money-стани Блоку 3.

    Четвертого класу немає: усе, що не два придатні, дає `NO_BOOKING`, і
    залишок лишається `UNATTRIBUTED_LOSS`.
    """
    _перевір(effect_evidence_class, ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ,
             "effect_evidence_class")
    if effect_evidence_class == EffectEvidenceClass.LOCAL_IDENTIFIED:
        return Block3MoneyState.ATTRIBUTED_LOCAL
    if effect_evidence_class == EffectEvidenceClass.TRANSFERRED_EXTERNAL:
        return Block3MoneyState.ATTRIBUTED_TRANSFERRED
    return Block3MoneyState.NO_BOOKING
