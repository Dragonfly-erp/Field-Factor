# -*- coding: utf-8 -*-
"""Канонічний claim · незмінний запис твердження з його доказом.

ЩО ТАКЕ CLAIM. Одне твердження: **що** стверджується, **про яку канонічну
сутність**, **на якому зерні**, **з якого доказу**, **у якому стані даних**,
**з яким походженням**. Це мінімальний машинний запис Блоку 4 §E, не
академічна схема на сорок полів.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ. Не бронює грошей, не рахує врожаю, не чіпає жодного
наявного споживача. Гроші — леджер B6.3, і він вимагає від claim більшого, ніж
просто придатний клас доказу.

ДВА CLAIM, НЕ ОДИН · центральний закон Блоку 4 A4. Експозиція і причинний
ефект — **окремі записи**:

    claim A   indicator.ph_kcl = 4,7        origin DIRECT_MEASUREMENT
    claim B   cause.soil_acidity_constraint  effect_evidence_class …

    MEASURED EXPOSURE DOES NOT IMPLY MEASURED EFFECT

Тому запис B зобовʼязаний ПОСИЛАТИСЬ на запис A (`exposure_claim_ids`), а не
успадкувати його походження. Виміряний pH не робить причинну втрату виміряною.

ЧОМУ ПРИДАТНИЙ КЛАС ЕФЕКТУ ДОЗВОЛЕНИЙ ЛИШЕ НА `CAUSE`. Блок 3 §6 каже, що
власником історичних причинних грошей не є `INDICATOR`, `STATE`, `EXPOSURE`,
`SIGNAL`, `PRACTICE`, `VIOLATION`, `ACTION`. Якби claim про сигнал мав право
нести `LOCAL_IDENTIFIED`, то «великий контраст» був би виражений як причинний
ефект — рівно те, що Блок 4 A4 і Блок 3 §22 забороняють. Тут це не заборона в
комментарі, а неможливість побудувати такий запис.

Джерела влади · Product `2ad9474`:
  docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md  §E, §E1, §E5
  docs/FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md             §13, §21, §22
  docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md    §6, §9, §19
  docs/FIELDFACTOR_CANONICAL_CATALOG_V1_0.md             тожсамість
"""
import types
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core import canonical_registry as R
from app.core import evidence_runtime as E

__all__ = [
    "CanonicalClaim", "ClaimError", "DuplicateClaimId", "UnknownClaimId",
    "build_claim_index", "validate_claim_lineage", "validate_claim_set",
    "is_effect_claim", "claim_permits_cause_money",
    "ПОХОДЖЕННЯ_ЛОКАЛЬНОГО_ЕФЕКТУ", "ПОХОДЖЕННЯ_ПЕРЕНЕСЕНОГО_ЕФЕКТУ",
    "ПОХОДЖЕННЯ_ПРАВИЛА", "КЛАСИ_ЕФЕКТУ_ЛОКАЛЬНОЇ_АСОЦІАЦІЇ",
]


# Ті самі ворота словника, що в `evidence_runtime`. Копії перевірки тут
# немає навмисно: другий словник із часом розійшовся б із першим.
_перевір = E.ensure_in_vocabulary


class ClaimError(E.EvidenceError):
    """Запис claim суперечить Блоку 4 або Блоку 1."""


class DuplicateClaimId(ClaimError):
    """Один `claim_id` оголошено двічі — двох тожсамостей claim не буває."""


class UnknownClaimId(KeyError):
    """Посилання на claim, якого в наборі немає."""


# `LOCAL_IDENTIFIED` — ефект ОЦІНЕНО на даних господарства (Блок 4 A5:
# «це не означає, що причинну втрату фізично виміряли»). Отже походження
# такого claim — розрахунок або модель, і НІКОЛИ не прямий вимір: інакше
# оцінка ефекту видавала б себе за вимір втрати.
ПОХОДЖЕННЯ_ЛОКАЛЬНОГО_ЕФЕКТУ: frozenset = frozenset({
    E.OriginType.DERIVED_CALCULATION,
    E.OriginType.MODELLED_ESTIMATE,
})

# `TRANSFERRED_EXTERNAL` — зовнішній ефект, застосований до контексту
# FieldFactor (Блок 4 A2 · `TRANSFERRED_BENCHMARK`), або доказ, узятий
# безпосередньо з досліду / метааналізу (`EXTERNAL_RESEARCH`).
ПОХОДЖЕННЯ_ПЕРЕНЕСЕНОГО_ЕФЕКТУ: frozenset = frozenset({
    E.OriginType.TRANSFERRED_BENCHMARK,
    E.OriginType.EXTERNAL_RESEARCH,
})

# `RULE_ONLY` — висновок випливає з ПРАВИЛА, не з показаного ефекту (A5).
ПОХОДЖЕННЯ_ПРАВИЛА: frozenset = frozenset({
    E.OriginType.NORMATIVE_RULE,
    E.OriginType.EXPERT_RULE,
    E.OriginType.OWNER_POLICY,
})

# Що взагалі має право нести локальна асоціація. `LOCAL_ASSOCIATION MUST NOT
# AUTO-UPGRADE TO LOCAL_IDENTIFIED` (E5-14) — і перенесеним зовнішнім
# ефектом локальна кореляція теж не стає.
КЛАСИ_ЕФЕКТУ_ЛОКАЛЬНОЇ_АСОЦІАЦІЇ: frozenset = frozenset({
    E.EffectEvidenceClass.ASSOCIATION_ONLY,
    E.EffectEvidenceClass.UNKNOWN_EFFECT,
    E.EffectEvidenceClass.NOT_APPLICABLE,
})


@dataclass(frozen=True)
class CanonicalClaim:
    """Один незмінний канонічний claim.

    Поля — мінімальний машинний запис Блоку 4 §E. Умовна обовʼязковість —
    §E1: не всі поля заповнюються для кожного claim, і вигадувати значення
    там, де їх немає, заборонено.

    Незмінність не декоративна: claim — це свідчення. Якщо його можна
    відредагувати після побудови, то провенанс нічого не гарантує.
    """
    # тожсамість
    claim_id: str
    canonical_id: str
    subject_id: str
    grain: str

    # величина
    value: E.NumericValue
    unit: Optional[str]

    # координати Блоку 4 · жодна не підміняє іншої
    data_state: str
    finding_state: str
    origin_type: str
    effect_evidence_class: str
    evidence_strength: str
    conflict_state: str
    approval_state: str

    # час
    temporal: E.TemporalValidity

    # умовні поля
    missing_reason: Optional[str] = None
    strength_basis: Optional[str] = None
    transferability_state: Optional[str] = None
    transferred_effect: Optional[E.TransferredEffect] = None
    effect_scope: Optional[str] = None
    coverage: Optional[E.Coverage] = None
    uncertainty: Optional[str] = None

    # провенанс і родовід
    method: Optional[E.MethodProvenance] = None
    run: Optional[E.RunProvenance] = None
    input_claim_ids: Tuple[str, ...] = ()
    exposure_claim_ids: Tuple[str, ...] = ()
    source_refs: Tuple[E.SourceRef, ...] = ()
    grain_transformation_rule: Optional[str] = None

    # підпис числа · canonical atom
    decision: Optional[str] = None
    limit: Optional[str] = None

    # ── похідні читання ──────────────────────────────────────────────

    @property
    def semantic_type(self) -> str:
        """Тип береться з реєстру, а не оголошується claim окремо.

        Другого оголошення типу не існує: розійтися з реєстром нічому.
        """
        return R.get_entity(self.canonical_id).semantic_type

    @property
    def historical_money_role(self) -> str:
        return R.get_entity(self.canonical_id).historical_money_role

    # ── валідація при побудові ───────────────────────────────────────

    def __post_init__(self):
        if not (self.claim_id or "").strip():
            raise ClaimError("claim_id порожній")
        if not (self.subject_id or "").strip():
            raise ClaimError(
                "subject_id порожній: claim без підмета не буває — «про що» "
                "саме це твердження")

        # 1. Тожсамість. Невідомий канонічний ID — помилка, не вигадана
        #    сутність (B6.1 `get_entity` кидає `UnknownCanonicalId`).
        сутність = R.get_entity(self.canonical_id)

        # 2. Контрольовані словники. Кожна координата перевіряється своїм
        #    словником; єдиного `status` немає (Блок 4 §I1).
        _перевір(self.grain, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")
        _перевір(self.data_state, E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ, "data_state")
        _перевір(self.finding_state, E.ДОЗВОЛЕНІ_ЗНАХІДКИ, "finding_state")
        _перевір(self.origin_type, E.ДОЗВОЛЕНІ_ПОХОДЖЕННЯ, "origin_type")
        _перевір(self.effect_evidence_class, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ,
                   "effect_evidence_class")
        _перевір(self.evidence_strength, E.ДОЗВОЛЕНІ_СИЛИ_ДОКАЗУ,
                   "evidence_strength")
        _перевір(self.conflict_state, E.ДОЗВОЛЕНІ_СТАНИ_КОНФЛІКТУ,
                   "conflict_state")
        _перевір(self.approval_state, E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ,
                   "approval_state")
        if self.missing_reason is not None:
            _перевір(self.missing_reason, E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ,
                       "missing_reason")
        if self.transferability_state is not None:
            _перевір(self.transferability_state, E.ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ,
                       "transferability_state")
        if self.effect_scope is not None:
            _перевір(self.effect_scope, E.ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ,
                       "effect_scope")
        if not isinstance(self.value, E.NumericValue):
            raise ClaimError(
                "value мусить бути NumericValue: саме він робить підміну "
                "unknown → 0 неможливою (Блок 4 B2)")
        if not isinstance(self.temporal, E.TemporalValidity):
            raise ClaimError("temporal мусить бути TemporalValidity")

        # 3. НЕВІДОМЕ ≠ НУЛЬ. Якщо величина невідома, причина обовʼязкова і
        #    мусить бути ОДНА — інакше запис нес би дві різні причини того
        #    самого невідомого.
        if not self.value.is_known:
            if self.missing_reason is None:
                object.__setattr__(self, "missing_reason",
                                   self.value.missing_reason)
            elif self.missing_reason != self.value.missing_reason:
                raise ClaimError(
                    "дві різні причини відсутності: claim %r, величина %r"
                    % (self.missing_reason, self.value.missing_reason))

        # 4. `finding_state = UNKNOWN` пояснюється явною причиною (B1).
        if self.finding_state == E.FindingState.UNKNOWN \
                and self.missing_reason is None:
            raise ClaimError(
                "finding_state = UNKNOWN без missing_reason: Блок 4 B1 "
                "вимагає сказати, ЧОГО саме бракує")

        # 5. Стан даних проти величини. Поза `AVAILABLE / PARTIAL` числа
        #    бути не може: саме тут `INVALID` не потрапляє в розрахунок
        #    (E5-3), а `NOT_MEASURED` не стає нулем (E5-1).
        if self.data_state not in E.СТАНИ_ДАНИХ_ПРИДАТНІ and self.value.is_known:
            raise ClaimError(
                "data_state = %s разом із відомим числом: величина, яка не "
                "доступна, числа не має (E5-1, E5-3)" % self.data_state)

        # 6. Стан даних проти знахідки.
        if self.data_state == E.DataState.INSUFFICIENT_SAMPLE \
                and self.finding_state != E.FindingState.UNKNOWN:
            raise ClaimError(
                "INSUFFICIENT_SAMPLE → finding_state мусить бути UNKNOWN "
                "(E5-8): замало даних — це твердження про інструмент, не "
                "про поле (E5-9)")
        if self.data_state == E.DataState.NOT_APPLICABLE \
                and self.finding_state != E.FindingState.NOT_APPLICABLE:
            raise ClaimError(
                "NOT_APPLICABLE у даних → finding_state NOT_APPLICABLE: "
                "незастосовне не є ні провалом, ні проблемою (E5-4)")
        if self.finding_state in (E.FindingState.PRESENT,
                                  E.FindingState.ABSENT) \
                and self.data_state not in E.СТАНИ_ДАНИХ_ПРИДАТНІ:
            raise ClaimError(
                "finding_state = %s при data_state = %s: PRESENT / ABSENT "
                "вимагають придатних даних (Блок 1 §13)"
                % (self.finding_state, self.data_state))

        # 7. `NOT_MEASURED` не буває прямим виміром (E5-2).
        if self.data_state == E.DataState.NOT_MEASURED \
                and self.origin_type == E.OriginType.DIRECT_MEASUREMENT:
            raise ClaimError(
                "NOT_MEASURED разом із DIRECT_MEASUREMENT (E5-2)")

        # 8. `NO_SIGNAL_DETECTED` ≠ нульовий ефект і ≠ замала вибірка.
        if self.missing_reason == E.MissingReason.NO_SIGNAL_DETECTED:
            if self.data_state == E.DataState.INSUFFICIENT_SAMPLE:
                raise ClaimError(
                    "INSUFFICIENT_SAMPLE != NO_SIGNAL_DETECTED (E5-5): "
                    "детектор або відпрацював на придатних даних, або йому "
                    "бракує даних — не обидва")
            if self.effect_evidence_class not in (
                    E.EffectEvidenceClass.UNKNOWN_EFFECT,
                    E.EffectEvidenceClass.NOT_APPLICABLE):
                raise ClaimError(
                    "NO_SIGNAL_DETECTED із класом ефекту %s: «сигналу не "
                    "виявлено» не доводить нуля ефекту (E5-7, §C)"
                    % self.effect_evidence_class)
            if self.value.is_known:
                raise ClaimError(
                    "NO_SIGNAL_DETECTED із відомим числом ефекту: NO_SIGNAL "
                    "!= ZERO_EFFECT (Блок 4 §1)")

        # 9. `VERIFIED_ABSENT` вимагає повного набору умов (E5-47, B3).
        if self.missing_reason == E.MissingReason.VERIFIED_ABSENT:
            if self.data_state not in E.СТАНИ_ДАНИХ_ПРИДАТНІ:
                raise ClaimError(
                    "VERIFIED_ABSENT при data_state = %s: перевірена "
                    "відсутність вимагає валідних входів (E5-47)"
                    % self.data_state)
            if self.finding_state != E.FindingState.ABSENT:
                raise ClaimError(
                    "VERIFIED_ABSENT із finding_state = %s: справжній "
                    "негативний висновок — це ABSENT (E5-47)"
                    % self.finding_state)
            if self.coverage is None:
                raise ClaimError(
                    "VERIFIED_ABSENT без покриття: ABSENT вимагає того самого "
                    "рівня валідності входів, що й PRESENT (§I4, E5-47)")

        # 10. `PROVENANCE_INCOMPLETE` не перейменовується на `DATE_UNKNOWN`.
        if self.missing_reason == E.MissingReason.PROVENANCE_INCOMPLETE \
                and self.temporal.temporal_state == E.TemporalState.DATE_UNKNOWN:
            raise ClaimError(
                "PROVENANCE_INCOMPLETE подано як DATE_UNKNOWN (E5-34): "
                "дата, що загубилась у перетворенні, не є датою, якої не "
                "було в джерелі")

        # 11. Одиниця. Число без одиниці — не число.
        if self.value.is_known and not (self.unit or "").strip():
            raise ClaimError(
                "відома величина без одиниці: число без одиниці не є числом")

        # 12. МОДЕЛЬ ≠ ВИМІР. Похідне походження вимагає методу й батьків
        #     (E5-13); виміряні входи вихід виміром не роблять (E5-12).
        if self.origin_type in E.ПОХОДЖЕННЯ_ПОХІДНІ:
            if self.method is None:
                raise ClaimError(
                    "origin_type = %s без method: кожна похідна або "
                    "модельована величина несе метод (E5-13)"
                    % self.origin_type)
            if not self.input_claim_ids:
                raise ClaimError(
                    "origin_type = %s без input_claim_ids: похідний claim "
                    "посилається на своїх прямих батьків (A3, E5-13)"
                    % self.origin_type)

        # 13. ЛОКАЛЬНА АСОЦІАЦІЯ НЕ ПІДІЙМАЄТЬСЯ ДО ПРИЧИННОГО ЕФЕКТУ.
        if self.origin_type == E.OriginType.LOCAL_ASSOCIATION \
                and self.effect_evidence_class \
                not in КЛАСИ_ЕФЕКТУ_ЛОКАЛЬНОЇ_АСОЦІАЦІЇ:
            raise ClaimError(
                "LOCAL_ASSOCIATION із класом ефекту %s: кореляція, контраст "
                "чи p-value самі причинного класу не створюють (E5-14, "
                "Блок 3 §20)" % self.effect_evidence_class)

        # 14. ПРИДАТНИЙ КЛАС ЕФЕКТУ — ТІЛЬКИ НА `CAUSE`.
        #     Показник, стан, експозиція, сигнал, практика, порушення й дія
        #     власниками причинних грошей не бувають (Блок 3 §6, §22), тому
        #     й причинного класу ефекту нести не можуть.
        if E.effect_class_permits_cause_money(self.effect_evidence_class):
            if сутність.semantic_type != R.SemanticType.CAUSE:
                raise ClaimError(
                    "%s на сутності типу %s: придатний до грошей клас ефекту "
                    "має право нести лише CAUSE (Блок 3 §6)"
                    % (self.effect_evidence_class, сутність.semantic_type))
            if сутність.historical_money_role != R.MoneyRole.CAUSE_ELIGIBLE:
                raise ClaimError(
                    "%s на сутності з роллю %s"
                    % (self.effect_evidence_class,
                       сутність.historical_money_role))
            # Область ефекту обовʼязкова: без неї Блок 3 §19 і D01 §4 не
            # можуть відрізнити повторне бронювання того самого ефекту.
            if self.effect_scope is None:
                raise ClaimError(
                    "придатний до грошей claim без effect_scope: без області "
                    "той самий ефект не відрізнити від іншого (Блок 3 §9, "
                    "§19; D01 §4)")
            # Експозиція мусить бути НАЗВАНА. Виміряна експозиція не робить
            # ефект виміряним, але й ефекту без експозиції не буває
            # (A4, E5-17, E5-22).
            if not self.exposure_claim_ids:
                raise ClaimError(
                    "придатний до грошей claim без exposure_claim_ids: "
                    "оцінка ефекту посилається на стан / експозицію "
                    "(A4, E5-17)")

        # 15. Походження проти класу ефекту.
        if self.effect_evidence_class == E.EffectEvidenceClass.LOCAL_IDENTIFIED:
            if self.origin_type not in ПОХОДЖЕННЯ_ЛОКАЛЬНОГО_ЕФЕКТУ:
                raise ClaimError(
                    "LOCAL_IDENTIFIED з походженням %s: ефект ОЦІНЮЄТЬСЯ на "
                    "даних господарства, а не вимірюється приладом (A5, A6)"
                    % self.origin_type)
        if self.effect_evidence_class == E.EffectEvidenceClass.RULE_ONLY \
                and self.origin_type not in ПОХОДЖЕННЯ_ПРАВИЛА:
            raise ClaimError(
                "RULE_ONLY з походженням %s: висновок за правилом походить "
                "із правила (A5)" % self.origin_type)

        # 16. ПЕРЕНЕСЕНИЙ ЗОВНІШНІЙ ЕФЕКТ · E5-18…22.
        if self.effect_evidence_class \
                == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL:
            if self.origin_type not in ПОХОДЖЕННЯ_ПЕРЕНЕСЕНОГО_ЕФЕКТУ:
                raise ClaimError(
                    "TRANSFERRED_EXTERNAL з походженням %s (A2)"
                    % self.origin_type)
            if self.transferred_effect is None:
                raise ClaimError(
                    "TRANSFERRED_EXTERNAL без структури перенесеного ефекту "
                    "(A8): джерело, діапазон, контекст і переносність "
                    "обовʼязкові")
            if self.transferability_state is None:
                raise ClaimError(
                    "TRANSFERRED_EXTERNAL без transferability_state (E5-20)")
            if self.transferability_state \
                    != self.transferred_effect.transferability_state:
                raise ClaimError(
                    "переносність claim (%s) і перенесеного ефекту (%s) "
                    "розходяться" % (self.transferability_state,
                                     self.transferred_effect.transferability_state))
            if not self.source_refs:
                raise ClaimError(
                    "TRANSFERRED_EXTERNAL без source_refs (E5-19)")

        # 17. Переносність без переносу. `UNASSESSED` за замовчуванням — це
        #     нормальний стан для claim, який нічого не переносить; але
        #     оголошувати переносність там, де переносу немає, — ні.
        if self.transferability_state is not None \
                and self.effect_evidence_class \
                != E.EffectEvidenceClass.TRANSFERRED_EXTERNAL \
                and self.transferability_state \
                != E.TransferabilityState.UNASSESSED:
            raise ClaimError(
                "transferability_state = %s без TRANSFERRED_EXTERNAL: "
                "переносність оцінюється для переносу, а не взагалі (E1)"
                % self.transferability_state)

        # 18. Сила доказу з підставою. `evidence_strength` — лише підсумок,
        #     і без названої підстави він читався б як оцінка з нічого (A9).
        if self.evidence_strength != E.EvidenceStrength.UNASSESSED \
                and not (self.strength_basis or "").strip():
            raise ClaimError(
                "evidence_strength = %s без strength_basis (A9)"
                % self.evidence_strength)

        # 19. Зерно покриття мусить бути зерном claim або мати назване
        #     правило переходу — тихого розширення зерна немає (E5-29).
        if self.coverage is not None \
                and self.coverage.grain != self.grain \
                and not (self.grain_transformation_rule or "").strip():
            raise ClaimError(
                "покриття на зерні %s при claim на зерні %s без "
                "grain_transformation_rule (E5-28, E5-29)"
                % (self.coverage.grain, self.grain))

        # 20. Обовʼязкові кортежі — справді кортежі, бо список можна
        #     дописати після побудови, і незмінність стала б декорацією.
        for назва in ("input_claim_ids", "exposure_claim_ids", "source_refs"):
            if not isinstance(getattr(self, назва), tuple):
                raise ClaimError("%s мусить бути кортежем (незмінність)"
                                 % назва)


# ── ПОХІДНІ ЧИТАННЯ ──────────────────────────────────────────────────

def is_effect_claim(claim: CanonicalClaim) -> bool:
    """Чи цей claim узагалі стверджує щось про причинний ефект."""
    return claim.effect_evidence_class != E.EffectEvidenceClass.NOT_APPLICABLE


def claim_permits_cause_money(claim: CanonicalClaim) -> bool:
    """Чи claim задовольняє гейти доказу Блоку 4 щодо права на гроші.

    `True` — необхідна, а НЕ достатня умова бронювання. Леджер B6.3
    додатково вимагає сумісного зерна, розвʼязаного перетину, конверта,
    провенанса оцінювання й відсутності дубля того самого `effect_scope`.
    Ця функція нічого не бронює й нічого не рахує.

    Що перевіряється тут:
      * клас ефекту придатний (`LOCAL_IDENTIFIED` / `TRANSFERRED_EXTERNAL`);
      * блокувальний конфлікт не пропускається (A11, E5-36);
      * переносність перенесеного ефекту дає право (E5-21);
      * `approval_state` УЧАСТІ НЕ БЕРЕ — `APPROVED ≠ TRUE` (A10, §I2).
    """
    if not E.effect_class_permits_cause_money(claim.effect_evidence_class):
        return False
    if claim.conflict_state == E.ConflictState.BLOCKING_CONFLICT:
        return False
    if claim.effect_evidence_class \
            == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL:
        if not E.transferability_permits_money(claim.transferability_state):
            return False
    return True


# ── НАБІР CLAIM І РОДОВІД ────────────────────────────────────────────

def build_claim_index(claims) -> Dict[str, CanonicalClaim]:
    """Незмінний покажчик `claim_id → claim`. Дубль ID падає."""
    вихід: Dict[str, CanonicalClaim] = {}
    for c in claims:
        if not isinstance(c, CanonicalClaim):
            raise ClaimError("у наборі не CanonicalClaim: %r" % (type(c),))
        if c.claim_id in вихід:
            raise DuplicateClaimId("дубль claim_id: %s" % c.claim_id)
        вихід[c.claim_id] = c
    return types.MappingProxyType(вихід)


def validate_claim_lineage(claim: CanonicalClaim, index) -> Tuple[str, ...]:
    """Перевірки, які вимагають БАТЬКІВ, а не лише самого claim.

    Повертає перелік бід; порожній кортеж означає «чисто». Помилки не
    кидаються, бо набір перевіряється цілим, і перший розрив не має
    ховати решти.
    """
    біди = []

    # Родовід мусить розвʼязуватись. Посилання на неіснуючий claim — це
    # провенанс, якого немає.
    усі_батьки = tuple(claim.input_claim_ids) + tuple(claim.exposure_claim_ids)
    відсутні = [p for p in усі_батьки if p not in index]
    for pid in відсутні:
        біди.append("%s: батьківського claim %s у наборі немає"
                    % (claim.claim_id, pid))
    if відсутні:
        return tuple(біди)  # далі перевіряти нічого: батьків немає

    if claim.claim_id in усі_батьки:
        біди.append("%s посилається на себе" % claim.claim_id)

    # A3 · ДИТИНА НЕ ВТРАЧАЄ ПРОВЕНАНСУ БАТЬКА МОВЧКИ (E5-15).
    # Якщо батько несе дату, а дитина оголошує `DATE_UNKNOWN`, то дата не
    # «була відсутня в джерелі» — вона загубилась у перетворенні, і це
    # називається своїм іменем.
    if claim.temporal.temporal_state == E.TemporalState.DATE_UNKNOWN:
        for pid in усі_батьки:
            p = index[pid]
            if p.temporal.observed_at or p.temporal.as_of:
                біди.append(
                    "%s оголошує DATE_UNKNOWN, хоча батько %s несе дату: це "
                    "PROVENANCE_INCOMPLETE / DROPPED_IN_TRANSFORMATION "
                    "(A15, E5-34)" % (claim.claim_id, pid))

    # A14 / E5-28, E5-29 · ПЕРЕХІД ЗЕРНА ВИМАГАЄ ЯВНОГО ПРАВИЛА.
    # Тихого підвищення зерна немає: доказ на зоні не стає фактом на полі
    # сам собою.
    інші_зерна = sorted({index[p].grain for p in усі_батьки
                         if E.grain_transformation_required(index[p].grain,
                                                            claim.grain)})
    if інші_зерна and not (claim.grain_transformation_rule or "").strip():
        біди.append(
            "%s: зерно %s проти батьківських %s без "
            "grain_transformation_rule (E5-28, E5-29)"
            % (claim.claim_id, claim.grain, інші_зерна))

    # A4 / E5-17, E5-22 · ЕФЕКТ ВИМАГАЄ ВІДОМОЇ ЕКСПОЗИЦІЇ.
    # Зовнішній ефект без відомої сумісної локальної експозиції атрибуції
    # поля не створює. І окремо: експозиція мусить бути саме експозицією
    # або станом, а не чим завгодно.
    if E.effect_class_permits_cause_money(claim.effect_evidence_class):
        for pid in claim.exposure_claim_ids:
            p = index[pid]
            тип = p.semantic_type
            if тип not in (R.SemanticType.EXPOSURE, R.SemanticType.STATE,
                           R.SemanticType.CONDITION, R.SemanticType.INDICATOR):
                біди.append(
                    "%s: exposure_claim %s має тип %s — експозицією чи "
                    "станом він не є (A4)" % (claim.claim_id, pid, тип))
            if p.data_state not in E.СТАНИ_ДАНИХ_ПРИДАТНІ:
                біди.append(
                    "%s: експозиція %s має data_state %s — невідома "
                    "експозиція причинних грошей поля не створює "
                    "(E5-22, §I3)" % (claim.claim_id, pid, p.data_state))
            if p.finding_state == E.FindingState.UNKNOWN:
                біди.append(
                    "%s: експозиція %s має finding_state UNKNOWN "
                    "(EFFECT_AVAILABLE_EXPOSURE_UNKNOWN, §B)"
                    % (claim.claim_id, pid))

        # A4 · експозиція і ефект — РІЗНІ записи. Той самий claim не може
        # бути власною експозицією навіть через інший ID.
        if claim.claim_id in claim.exposure_claim_ids:
            біди.append("%s є власною експозицією (A4)" % claim.claim_id)

    return tuple(біди)


def validate_claim_set(claims) -> Tuple[str, ...]:
    """Валідація цілого набору: тожсамість, родовід, дубль ефекту.

    Окремо ловиться те, чого не видно на одному записі: два придатні
    claims на ту саму `Cause × grain × effect_scope`. Блок 3 §19 і D01 §4
    прямо забороняють бронювати локальну й перенесену оцінку як дві
    незалежні втрати; тут це виявляється ДО леджера.
    """
    index = build_claim_index(claims)
    біди = []
    for c in index.values():
        біди.extend(validate_claim_lineage(c, index))

    бачені = {}
    for c in index.values():
        if not E.effect_class_permits_cause_money(c.effect_evidence_class):
            continue
        ключ = (c.canonical_id, c.subject_id, c.grain, c.effect_scope)
        бачені.setdefault(ключ, []).append(c.claim_id)
    for ключ, ід in sorted(бачені.items()):
        if len(ід) > 1:
            біди.append(
                "той самий Cause × subject × grain × effect_scope %s несуть "
                "кілька придатних claims %s: одна оцінка primary, решта — "
                "support / validation (Блок 3 §19, D01 §5)" % (ключ, ід))
    return tuple(біди)
