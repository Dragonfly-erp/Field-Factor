# -*- coding: utf-8 -*-
"""Сторожа канонічного леджера грошей · B6.3.

ЩО ВОНА ДОВОДИТЬ. Що тожсамість сили замикається, що нормалізації вгору
немає, що низхідний cap працює рівно за формулою D01 §7 і що власником
причинних грошей не стає ніхто, крім придатної Cause.

ВСІ ВХОДИ СИНТЕТИЧНІ. Жодного числа господарства, жодного коду поля:
підмет усіх claims — рядок `synthetic-subject-1`, суми — круглі вигадані
величини. Ця сторожа нічого не рахує про АгроІнвест.

ЧЕРВОНИЙ РОЗДІЛ — що саме мусить впасти:

 1. НОРМАЛІЗАЦІЯ ВГОРУ. `booked > raw` і `cap_factor > 1`.
 2. ПОКАЗНИК, СИГНАЛ, ДІЯ ЯК ВЛАСНИК ПРИЧИННИХ ГРОШЕЙ.
 3. `RULE_ONLY` І `ASSOCIATION_ONLY`, ЩО БРОНЮЮТЬ.
 4. ВІДʼЄМНЕ `UNATTRIBUTED` І `Σ booked > envelope`.
 5. ЧУЖЕ ЗЕРНО.
 6. НЕРОЗВʼЯЗАНИЙ ПЕРЕТИН.
 7. НЕВІДОМИЙ ЕФЕКТ, ПОДАНИЙ ЯК ПРЕТЕНЗІЯ.
 8. ЗАЛИШОК ОКРУГЛЕННЯ НАЙБІЛЬШІЙ CAUSE.
 9. РОЗІРВАНА ТОЖСАМІСТЬ `Σ force == envelope`.
"""
import dataclasses
import decimal
import io
import pathlib
import re
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import canonical_claims as C  # noqa: E402
from app.core import canonical_money_ledger as L  # noqa: E402
from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402

ДОК3 = КОРІНЬ / "docs" / "FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md"
ДОКD01 = КОРІНЬ / "docs" / "FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0.md"

біди = []
зроблено = []
D = decimal.Decimal


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s%s" % (назва, (" · " + деталі) if деталі else ""))


def червоний(назва, дія, очікуваний=Exception):
    try:
        дія()
    except очікуваний:
        chk("RED %s" % назва, True, "впало як належить")
        return
    except Exception as e:  # noqa: BLE001
        chk("RED %s" % назва, False, "впало НЕ тим класом: %r" % (e,))
        return
    chk("RED %s" % назва, False, "НЕ впало — правило не діє")


ТЕКСТ3 = io.open(ДОК3, encoding="utf-8").read() if ДОК3.is_file() else ""
ТЕКСТD01 = io.open(ДОКD01, encoding="utf-8").read() if ДОКD01.is_file() else ""


# ── СИНТЕТИЧНІ ЗАГОТОВКИ ─────────────────────────────────────────────

ПІДМЕТ = "synthetic-subject-1"
КЛЮЧ = L.GrainKey(E.Grain.FIELD_CROP_YEAR,
                  (("field", ПІДМЕТ), ("crop", "synthetic-crop"),
                   ("year", "2024")))
КЛЮЧ_НЕ_ТОЙ = L.GrainKey(E.Grain.FIELD_YEAR,
                         (("field", ПІДМЕТ), ("year", "2024")))
ОЦІНКА = L.ValuationBasis(currency="UAH", valuation_method="revenue-gap",
                          price_source="synthetic-price-list",
                          price_date="2026-09-20")
ПРОГІН = E.RunProvenance(
    run_id="synthetic-run-1", product_code_sha="0" * 40,
    data_snapshot="synthetic-snapshot", cohort="synthetic-cohort",
    time_window="2021–2025", valuation_method="revenue-gap",
    price_source="synthetic-price-list", price_date="2026-09-20")
МЕТОД = E.MethodProvenance(method_id="field_factor", method_version="1.1",
                           parameter_id="field_factor_params",
                           parameter_version="1.1", parameter_hash="0" * 16)
БЕЗ_ЧАСУ = E.TemporalValidity(
    temporal_state=E.TemporalState.NOT_TIME_SENSITIVE)
ЧАС = E.TemporalValidity(temporal_state=E.TemporalState.CURRENT_BY_RULE,
                         observed_at="2026-09-02")
ДЖЕРЕЛО = E.SourceRef(source_id="synthetic-trial-1", source_kind="paper",
                      source_version="1979")


def експозиція(claim_id="x-1", canonical_id="indicator.ph_kcl", **kw):
    базово = dict(
        claim_id=claim_id, canonical_id=canonical_id, subject_id=ПІДМЕТ,
        grain=E.Grain.FIELD, value=E.NumericValue.known("4.7"), unit="pH",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.DIRECT_MEASUREMENT,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.HIGH,
        strength_basis="лабораторний протокол",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.OWNER_APPROVED, temporal=ЧАС,
        limit="сам собою не встановлює втрати")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


ЕКСПОЗИЦІЯ = експозиція()


def локальний_ефект(claim_id, cause_id, scope=E.EffectScope.TOTAL, **kw):
    """`LOCAL_IDENTIFIED` · ефект ОЦІНЕНО на даних господарства."""
    базово = dict(
        claim_id=claim_id, canonical_id=cause_id, subject_id=ПІДМЕТ,
        grain=E.Grain.FIELD_CROP_YEAR, value=E.NumericValue.known("-0.5"),
        unit="т/га", data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
        evidence_strength=E.EvidenceStrength.MODERATE,
        strength_basis="гейти причинної ідентифікації пройдені (синтетика)",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
        effect_scope=scope, method=МЕТОД, run=ПРОГІН,
        input_claim_ids=("x-1",), exposure_claim_ids=("x-1",),
        grain_transformation_rule="поле → поле × культура × рік",
        limit="оцінено на даних господарства, не виміряно приладом")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


def перенесений_ефект(claim_id, cause_id, scope=E.EffectScope.TOTAL,
                      переносність=E.TransferabilityState.ACCEPTABLE_TRANSFER,
                      **kw):
    перенос = E.TransferredEffect(
        source=ДЖЕРЕЛО, central=D("-0.8"), unit="т/га",
        target_context="synthetic crop × synthetic zone",
        transferability_state=переносність,
        local_exposure_reference="x-1")
    базово = dict(
        claim_id=claim_id, canonical_id=cause_id, subject_id=ПІДМЕТ,
        grain=E.Grain.FIELD_CROP_YEAR, value=E.NumericValue.known("-0.8"),
        unit="т/га", data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.TRANSFERRED_BENCHMARK,
        effect_evidence_class=E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
        evidence_strength=E.EvidenceStrength.MODERATE,
        strength_basis="один зовнішній дослід",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
        transferability_state=переносність, transferred_effect=перенос,
        effect_scope=scope, method=МЕТОД, run=ПРОГІН,
        source_refs=(ДЖЕРЕЛО,), input_claim_ids=("x-1",),
        exposure_claim_ids=("x-1",),
        grain_transformation_rule="поле → поле × культура × рік",
        limit="оцінено з експозиції поля за зовнішнім ефектом")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


def конверт(сума="100", envelope_id="env-1"):
    return L.AllocationEnvelope(
        envelope_id=envelope_id,
        carrier_canonical_id="indicator.field_loss_envelope",
        grain_key=КЛЮЧ, amount=D(сума), valuation=ОЦІНКА,
        reference_rule="кращі поля того самого типу під тією самою "
                       "культурою × 80 %",
        run=ПРОГІН)


def сила(сума="100", fid="force.soil", envelope_id="env-1"):
    return L.ForceEnvelope(force_canonical_id=fid, envelope_id=envelope_id,
                           grain_key=КЛЮЧ, amount=D(сума))


def претензія(claim, сума, fid="force.soil", ключ=КЛЮЧ, оцінка=ОЦІНКА):
    return L.CauseBookingCandidate(
        claim=claim, raw_effect=E.NumericValue.known(сума), grain_key=ключ,
        force_canonical_id=fid, valuation=оцінка)


def розвʼязано(a, b, kind=L.OverlapKind.CASCADE):
    return L.OverlapAssessment(
        claim_id_a=a, claim_id_b=b, kind=kind,
        state=L.OverlapState.RESOLVED_NON_OVERLAPPING,
        basis="синтетичний доказ неперетину: різні шляхи, розведені "
              "факторним дизайном")


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ЗАКОНИ ══════════════════════════════════════════

chk("1 залочені документи на місці",
    ДОК3.is_file() and ДОКD01.is_file())

chk("2 базове зерно грошей залочене як FIELD × CROP × YEAR",
    L.БАЗОВЕ_ЗЕРНО_ГРОШЕЙ == E.Grain.FIELD_CROP_YEAR
    and "FIELD × CROP × YEAR" in ТЕКСТ3,
    "Блок 3 §4, прочитано з документа")

# ── D01 §7 · формула cap прочитана з документа, не з памʼяті
chk("3 формула низхідного cap збігається з D01 §7",
    "cap_factor = available_force_envelope / Σ raw_effect_estimate"
    in ТЕКСТD01 and "0 < cap_factor <= 1" in ТЕКСТD01,
    "чисельник — конверт, знаменник — Σ дійсних сирих оцінок")

chk("4 Блок 3 §16 забороняє нормалізацію вгору",
    "Заборонено **upward normalization**" in ТЕКСТ3
    and "booked_amount <= raw_effect_estimate" in ТЕКСТ3)

# У модулі НЕМА функції нормалізації вгору. Перевіряється переліком імен,
# а не обіцянкою в коментарі.
_джерело = io.open(КОРІНЬ / "app" / "core" / "canonical_money_ledger.py",
                   encoding="utf-8").read()
_визначення = set(re.findall(r"^\s*def ([a-z_][a-z0-9_]*)", _джерело, re.M))
_підозрілі = sorted(n for n in _визначення
                    if any(s in n for s in ("normal", "scale_up", "distribute",
                                            "spread", "fill_envelope")))
chk("5 функції нормалізації вгору в модулі немає",
    not _підозрілі, "підозрілі імена: %s" % (_підозрілі or 0))

# Далі перевіряється ТІЛО модуля, без докстринга. Докстринг має право
# називати скасований легасі-шлях і статуси D01 — він їх саме заперечує;
# а от у КОДІ їх бути не повинно. Інакше ворота ловили б власне пояснення.
_тіло = _джерело.split('"""', 2)[2] if _джерело.count('"""') >= 2     else _джерело

# Легасі-шлях «вага → частка = вага/Σваг → бюджет × частка» не реалізований.
chk("6 легасі-розподільника за вагами немає в коді",
    "ваг" not in _тіло and "weight" not in _тіло.lower()
    and "частка" not in _тіло,
    "у тілі модуля немає ні ваг, ні часток — лише сирі оцінки й cap")

# ── Активаційних списків Cause немає (D01 §9, §10)
chk("7 переліку активованих Cause у коді немає",
    "water_stress" not in _тіло
    and "soil_acidity" not in _тіло
    and "FAO" not in _тіло
    and "nitrogen" not in _тіло,
    "придатність вирішують гейти доказу по кожному claim, не список у коді")


# ══ ДЕСЯТЬ ОБОВʼЯЗКОВИХ КЕЙСІВ · GO §30 ══════════════════════════════

# CASE A · конверт 100, придатних Cause немає → attributed 0, UNATTRIBUTED 100
_A = L.book_force(сила("100"), ())
chk("8 CASE A · немає придатних Cause → UNATTRIBUTED = повний конверт",
    _A.attributed_amount == 0 and _A.unattributed_amount == D("100")
    and _A.fully_unattributed,
    "D01 §13: нуль money-ready Cause — дійсний стан, не збій")

# CASE B · конверт 100, дійсна Cause A = 30 → 30 / 70. БЕЗ нормалізації вгору.
_B = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-A", "cause.soil_acidity_constraint"), "30"),))
chk("9 CASE B · A = 30 → booked 30, UNATTRIBUTED 70",
    _B.attributed_amount == D("30") and _B.unattributed_amount == D("70")
    and _B.cap_factor == 1 and not _B.capped_by_envelope,
    "недобір претензій НЕ масштабується вгору (D01 §6)")

# CASE C · A = 80, B = 70, перетин уже розвʼязаний → cap = 100/150
_A_кл = локальний_ефект("e-A", "cause.soil_acidity_constraint")
_B_кл = локальний_ефект("e-B", "cause.potassium_limitation")
_C = L.book_force(сила("100"),
                  (претензія(_A_кл, "80"), претензія(_B_кл, "70")),
                  (розвʼязано("e-A", "e-B"),))
_очік_cap = D("100") / D("150")
chk("10 CASE C · Σ 150 > 100 → cap = 100/150, разом рівно 100",
    _C.cap_factor == _очік_cap and _C.capped_by_envelope
    and _C.attributed_amount == D("100")
    and _C.unattributed_amount == 0
    and all(b.booked_amount == b.raw_effect_estimate * _очік_cap
            for b in _C.bookings),
    "cap = %s · booked разом %s" % (_C.cap_factor, _C.attributed_amount))

chk("11 CASE C · кожен booked не перевищує свого сирого",
    all(b.booked_amount < b.raw_effect_estimate for b in _C.bookings)
    and all(b.capped_by_envelope for b in _C.bookings),
    "Блок 3 §16 · booked_amount <= raw_effect_estimate")

# CASE D · ASSOCIATION_ONLY ефект 70 → грошей Cause 0
_асоц = C.CanonicalClaim(
    claim_id="e-assoc", canonical_id="cause.potassium_limitation",
    subject_id=ПІДМЕТ, grain=E.Grain.FIELD_CROP_YEAR,
    value=E.NumericValue.known("-0.7"), unit="т/га",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.LOCAL_ASSOCIATION,
    effect_evidence_class=E.EffectEvidenceClass.ASSOCIATION_ONLY,
    evidence_strength=E.EvidenceStrength.LOW,
    strength_basis="rho = -0,56 без причинної ідентифікації",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
    method=МЕТОД, run=ПРОГІН, input_claim_ids=("x-1",),
    grain_transformation_rule="поле → поле × культура × рік",
    limit="асоціація, не дослід")
_D = L.book_force(сила("100"), (претензія(_асоц, "70"),))
chk("12 CASE D · ASSOCIATION_ONLY = 70 → Cause money 0",
    _D.attributed_amount == 0 and _D.unattributed_amount == D("100")
    and _D.excluded[0].reason == L.ExclusionReason.EVIDENCE_NOT_ELIGIBLE,
    "E5-50: кореляція сама причинних грошей не бронює")

# CASE E · SIGNAL із великим контрастом → гроші Cause 0
_сигнал = C.CanonicalClaim(
    claim_id="e-signal", canonical_id="signal.crop_field_mismatch",
    subject_id=ПІДМЕТ, grain=E.Grain.FIELD_CROP_YEAR,
    value=E.NumericValue.known("-0.31"), unit="індекс",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.LOCAL_ASSOCIATION,
    effect_evidence_class=E.EffectEvidenceClass.ASSOCIATION_ONLY,
    evidence_strength=E.EvidenceStrength.LOW,
    strength_basis="дуже сильний патерн урожаю",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
    method=МЕТОД, run=ПРОГІН, input_claim_ids=("x-1",),
    grain_transformation_rule="поле → поле × культура × рік",
    limit="патерн, не механізм")
_E = L.book_force(сила("100"), (претензія(_сигнал, "90"),))
chk("13 CASE E · SIGNAL із великим контрастом → Cause money 0",
    _E.attributed_amount == 0
    and _E.excluded[0].reason == L.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER,
    "Блок 3 §22: навіть дуже сильний патерн не стає Cause")

# CASE F · ACTION із грошоподібним числом → історичні гроші заборонені
_дія = C.CanonicalClaim(
    claim_id="e-action", canonical_id="action.liming", subject_id=ПІДМЕТ,
    grain=E.Grain.FIELD_CROP_YEAR, value=E.NumericValue.known("1200"),
    unit="UAH/га", data_state=E.DataState.AVAILABLE,
    finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.NORMATIVE_RULE,
    effect_evidence_class=E.EffectEvidenceClass.RULE_ONLY,
    evidence_strength=E.EvidenceStrength.UNASSESSED,
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.OWNER_APPROVED, temporal=БЕЗ_ЧАСУ,
    limit="вартість дії не є історичною втратою")
_F = L.book_force(сила("100"), (претензія(_дія, "1200"),))
chk("14 CASE F · ACTION із грошоподібним числом → історичних грошей 0",
    _F.attributed_amount == 0
    and _F.excluded[0].reason == L.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER
    and _F.unattributed_amount == D("100"),
    "Блок 1 §17: ACTION_COST ≠ LOSS_ATTRIBUTION")

# CASE G · дійсна Cause з ефектом 0 → справжній нуль ЗБЕРЕЖЕНИЙ рядком
_G = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-zero", "cause.sulfur_limitation"), "0"),))
chk("15 CASE G · дійсний ефект 0 → нуль збережений рядком, не викинутий",
    len(_G.bookings) == 1 and _G.bookings[0].booked_amount == 0
    and _G.bookings[0].raw_effect_estimate == 0
    and _G.unattributed_amount == D("100"),
    "справжній нуль — валідний результат; рядок лишається видимим")

# CASE H · невідомий ефект НЕ стає нулем: він і претензією не стає
червоний("CASE H · невідомий ефект як претензія",
         lambda: L.CauseBookingCandidate(
             claim=локальний_ефект("e-unk", "cause.magnesium_limitation"),
             raw_effect=E.NumericValue.unknown(
                 E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN),
             grain_key=КЛЮЧ, force_canonical_id="force.soil",
             valuation=ОЦІНКА),
         L.LedgerError)
_H = L.book_force(сила("100"), ())
chk("16 CASE H · невідомий ефект лишається UNATTRIBUTED, не нулем",
    _H.unattributed_amount == D("100") and not _H.bookings,
    "різниця з CASE G принципова: там нуль забронювали, тут не бронювали")

# CASE I · нерозвʼязаний перетин → бронювання заблоковане
_I = L.book_force(сила("100"),
                  (претензія(_A_кл, "40"), претензія(_B_кл, "30")),
                  ())   # оцінки перетину НЕМАЄ зовсім
chk("17 CASE I · нерозвʼязаний перетин → бронювання заблоковане",
    _I.attributed_amount == 0 and _I.unattributed_amount == D("100")
    and all(x.reason == L.ExclusionReason.UNRESOLVED_OVERLAP
            for x in _I.excluded) and len(_I.excluded) == 2,
    "відсутність оцінки — це UNRESOLVED, а не «перетину немає»")

_I2 = L.book_force(сила("100"),
                   (претензія(_A_кл, "40"), претензія(_B_кл, "30")),
                   (L.OverlapAssessment("e-A", "e-B", L.OverlapKind.MEDIATOR,
                                        L.OverlapState.OVERLAP_PRESENT),))
chk("18 CASE I · названий, але не розведений перетин теж блокує",
    _I2.attributed_amount == 0 and _I2.unattributed_amount == D("100"),
    "D01 §4: якщо перетин невідомий — спірна частина лишається UNATTRIBUTED")

# CASE J · чуже зерно → бронювання заблоковане
_J = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-grain", "cause.soil_acidity_constraint"),
              "40", ключ=КЛЮЧ_НЕ_ТОЙ),))
chk("19 CASE J · чуже зерно → бронювання заблоковане",
    _J.attributed_amount == 0
    and _J.excluded[0].reason == L.ExclusionReason.WRONG_GRAIN,
    "E5-30: гроші йдуть базовим зерном Блоку 3 до будь-якої агрегації")

_J2 = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-key", "cause.soil_acidity_constraint"), "40",
              ключ=L.GrainKey(E.Grain.FIELD_CROP_YEAR,
                              (("field", "synthetic-subject-2"),
                               ("crop", "synthetic-crop"),
                               ("year", "2024")))),))
chk("20 CASE J · те саме зерно, але ІНШИЙ ключ → заблоковано",
    _J2.excluded[0].reason == L.ExclusionReason.GRAIN_KEY_MISMATCH,
    "поле-рік іншого підмета в цей конверт не бронюється")


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ТОЖСАМОСТІ Й ПРОВЕНАНС ══════════════════════════

chk("21 тожсамість сили замикається точно",
    all(f.attributed_amount + f.unattributed_amount + f.rounding_residual
        == f.force_amount for f in (_A, _B, _C, _D, _E, _F, _G, _I, _J)),
    "Блок 3 §15 · FORCE = Σ booked + UNATTRIBUTED")

# Блок 3 §24 · Σ force == envelope, на трьох силах
_алок = L.book_allocation(
    конверт("300"),
    {"force.soil": D("100"), "force.weather": D("120"),
     "force.technology": D("80")},
    {"force.soil": (претензія(_A_кл, "30"),)})
chk("22 Σ force_loss == envelope на трьох силах",
    sum((f.force_amount for f in _алок.forces), D(0)) == D("300")
    and _алок.attributed_amount == D("30")
    and _алок.unattributed_amount == D("270"),
    "приписано 30, неприписано 270 — без штучного розподілу")

chk("23 дві сили без придатних Cause лишаються повністю неприписаними",
    sum(1 for f in _алок.forces if f.fully_unattributed) == 2,
    "Блок 3 Case 8: named attributed 0, unattributed = повний конверт")

# GO §29 · запис бронювання відповідає на всі питання провенансу
_зп = _B.bookings[0]
chk("24 запис бронювання несе повний провенанс",
    all((_зп.envelope_id, _зп.force_canonical_id, _зп.owner_cause_id,
         _зп.effect_claim_id, _зп.effect_scope, _зп.evidence_money_class,
         _зп.grain_key, _зп.valuation.currency, _зп.method.method_version,
         _зп.run.data_snapshot))
    and _зп.raw_effect_estimate == D("30") and _зп.cap_factor == 1,
    "конверт · сила · Cause · claim · сире · забронне · cap · метод · дані")

chk("25 money-клас виведений із класу доказу, не оголошений окремо",
    _B.bookings[0].evidence_money_class
    == E.Block3MoneyState.ATTRIBUTED_LOCAL
    and L.book_force(сила("100"), (претензія(
        перенесений_ефект("e-tr", "cause.soil_acidity_constraint"), "20"),)
    ).bookings[0].evidence_money_class
    == E.Block3MoneyState.ATTRIBUTED_TRANSFERRED,
    "Блок 4 §H: три стани Блоку 3 виводяться з класу доказу")

# Блок 3 §19 · локальна й перенесена оцінка того самого scope не подвоюють
_дубль = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-l", "cause.soil_acidity_constraint"), "30"),
    претензія(перенесений_ефект("e-t", "cause.soil_acidity_constraint"),
              "40")),
    (розвʼязано("e-l", "e-t"),))
chk("26 та сама Cause × scope не бронюється двічі",
    len(_дубль.bookings) == 1
    and any(x.reason == L.ExclusionReason.DUPLICATE_SCOPE
            for x in _дубль.excluded)
    and _дубль.attributed_amount == D("30"),
    "одна оцінка primary, друга — support / validation")

# Каскад: upstream total і downstream шлях співіснують ЛИШЕ за розведенням
_каскад = L.book_force(сила("100"), (
    претензія(локальний_ефект("e-up", "cause.soil_acidity_constraint",
                              E.EffectScope.TOTAL), "40"),
    претензія(локальний_ефект("e-dn", "cause.phosphorus_limitation",
                              E.EffectScope.MEDIATED_PATH_SPECIFIC), "20")),
    (розвʼязано("e-up", "e-dn", L.OverlapKind.MEDIATOR),))
chk("27 upstream total і downstream шлях співіснують за розведенням",
    _каскад.attributed_amount == D("60")
    and _каскад.unattributed_amount == D("40"),
    "D01 §4: лише якщо доказово не перетинаються")

# Блокувальний конфлікт блокує гроші, класу доказу не знижує
_конфл = L.book_force(сила("100"), (претензія(
    локальний_ефект("e-cf", "cause.soil_acidity_constraint",
                    conflict_state=E.ConflictState.BLOCKING_CONFLICT),
    "40"),))
chk("28 блокувальний конфлікт блокує бронювання",
    _конфл.attributed_amount == 0
    and _конфл.excluded[0].reason == L.ExclusionReason.BLOCKING_CONFLICT,
    "E5-36")

# Переносність без права на гроші
_ліміт = L.book_force(сила("100"), (претензія(
    перенесений_ефект("e-lim", "cause.soil_acidity_constraint",
                      переносність=E.TransferabilityState.LIMITED_TRANSFER),
    "40"),))
chk("29 LIMITED_TRANSFER грошей не бронює",
    _ліміт.attributed_amount == 0
    and _ліміт.excluded[0].reason
    == L.ExclusionReason.TRANSFERABILITY_NOT_PERMITTED,
    "A8: явного дозволу цьому класу контракт не дає")

# Дві різні підстави оцінювання не складаються
_інша_оцінка = L.ValuationBasis(currency="USD",
                                valuation_method="revenue-gap",
                                price_source="synthetic-price-list",
                                price_date="2026-09-20")
_валюти = L.book_force(сила("100"), (
    претензія(_A_кл, "30"),
    претензія(_B_кл, "20", оцінка=_інша_оцінка)),
    (розвʼязано("e-A", "e-B"),))
chk("30 дві різні валюти не складаються",
    _валюти.attributed_amount == D("30")
    and any(x.reason == L.ExclusionReason.BASIS_MISMATCH
            for x in _валюти.excluded),
    "Блок 3 §24 · та сама підстава оцінювання в дітей одного конверта")


# ── ОКРУГЛЕННЯ · Блок 3 §17, D01 §8 ─────────────────────────────────

_окр = L.round_for_presentation(_C)
_найбільший = max(_C.bookings, key=lambda b: b.booked_amount)
_найбільший_окр = max(_окр.bookings, key=lambda b: b.booked_amount)
chk("31 округлення показу не збільшує жодної Cause",
    all(n.booked_amount <= o.booked_amount
        for n, o in zip(_окр.bookings, _C.bookings)),
    "ROUND_DOWN: жоден запис не росте, тому конверт не переповнюється")

chk("32 залишок округлення НЕ йде найбільшій Cause",
    _найбільший_окр.booked_amount <= _найбільший.booked_amount
    and _окр.rounding_residual >= 0
    and _окр.attributed_amount + _окр.unattributed_amount
    + _окр.rounding_residual == _окр.force_amount,
    "D01 §8: поведінка 03-2 скасована; залишок %s лишається поза Cause"
    % _окр.rounding_residual)

chk("33 звірка стоїть на неокруглених величинах",
    _C.attributed_amount == D("100")
    and all(b.raw_effect_estimate == o.raw_effect_estimate
            for b, o in zip(_окр.bookings, _C.bookings)),
    "точні величини лишаються в леджері, округлення — лише показ")

chk("34 власність атрибуції округленням не змінюється",
    [b.owner_cause_id for b in _окр.bookings]
    == [b.owner_cause_id for b in _C.bookings],
    "Блок 3 §17 · presentation rounding MUST NOT alter ownership")


# ══ ЧЕРВОНИЙ РОЗДІЛ ══════════════════════════════════════════════════

# НОРМАЛІЗАЦІЯ ВГОРУ · неможлива навіть ручним записом
червоний("booked > raw у записі бронювання",
         lambda: L.Booking(
             attribution_record_id="r", envelope_id="env-1",
             force_canonical_id="force.soil",
             owner_cause_id="cause.soil_acidity_constraint",
             effect_claim_id="e-A", effect_scope=E.EffectScope.TOTAL,
             evidence_money_class=E.Block3MoneyState.ATTRIBUTED_LOCAL,
             grain_key=КЛЮЧ, raw_effect_estimate=D("30"),
             booked_amount=D("100"), cap_factor=D("1"),
             capped_by_envelope=False, valuation=ОЦІНКА, method=МЕТОД,
             run=ПРОГІН),
         L.LedgerInvariantViolated)

червоний("cap_factor > 1",
         lambda: L.Booking(
             attribution_record_id="r", envelope_id="env-1",
             force_canonical_id="force.soil",
             owner_cause_id="cause.soil_acidity_constraint",
             effect_claim_id="e-A", effect_scope=E.EffectScope.TOTAL,
             evidence_money_class=E.Block3MoneyState.ATTRIBUTED_LOCAL,
             grain_key=КЛЮЧ, raw_effect_estimate=D("30"),
             booked_amount=D("30"), cap_factor=D("3.33"),
             capped_by_envelope=False, valuation=ОЦІНКА, method=МЕТОД,
             run=ПРОГІН),
         L.LedgerInvariantViolated)

# ПОКАЗНИК / СИГНАЛ / ДІЯ / СИЛА ЯК ВЛАСНИК
for _ід, _підпис in (("indicator.ph_kcl", "показник"),
                     ("signal.crop_field_mismatch", "сигнал"),
                     ("state.soil_acidity", "стан"),
                     ("exposure.dry_start", "експозиція"),
                     ("practice.sowing_date", "практика"),
                     ("violation.moa_rotation_rule", "порушення"),
                     ("action.liming", "дія"),
                     ("force.soil", "сила"),
                     ("loss.unattributed", "неприписане")):
    червоний("%s як власник у записі бронювання" % _підпис,
             (lambda ід=_ід: L.Booking(
                 attribution_record_id="r", envelope_id="env-1",
                 force_canonical_id="force.soil", owner_cause_id=ід,
                 effect_claim_id="e", effect_scope=E.EffectScope.TOTAL,
                 evidence_money_class=E.Block3MoneyState.ATTRIBUTED_LOCAL,
                 grain_key=КЛЮЧ, raw_effect_estimate=D("10"),
                 booked_amount=D("10"), cap_factor=D("1"),
                 capped_by_envelope=False, valuation=ОЦІНКА, method=МЕТОД,
                 run=ПРОГІН)),
             L.LedgerInvariantViolated)

червоний("money-клас NO_BOOKING у записі бронювання",
         lambda: L.Booking(
             attribution_record_id="r", envelope_id="env-1",
             force_canonical_id="force.soil",
             owner_cause_id="cause.soil_acidity_constraint",
             effect_claim_id="e", effect_scope=E.EffectScope.TOTAL,
             evidence_money_class=E.Block3MoneyState.NO_BOOKING,
             grain_key=КЛЮЧ, raw_effect_estimate=D("10"),
             booked_amount=D("10"), cap_factor=D("1"),
             capped_by_envelope=False, valuation=ОЦІНКА, method=МЕТОД,
             run=ПРОГІН),
         L.LedgerInvariantViolated)

# ВІДʼЄМНЕ НЕПРИПИСАНЕ Й ПЕРЕВИЩЕННЯ КОНВЕРТА
def _відʼємне_неприписане():
    L.ForceLedger(
        force_canonical_id="force.soil", envelope_id="env-1", grain_key=КЛЮЧ,
        force_amount=D("100"), bookings=_B.bookings, excluded=(),
        unattributed_amount=D("-5"),
        unattributed_carrier_id="loss.unattributed",
        cap_factor=D("1"), capped_by_envelope=False)


червоний("відʼємне UNATTRIBUTED", _відʼємне_неприписане,
         L.LedgerInvariantViolated)


def _розірвана_тожсамість():
    L.ForceLedger(
        force_canonical_id="force.soil", envelope_id="env-1", grain_key=КЛЮЧ,
        force_amount=D("100"), bookings=_B.bookings, excluded=(),
        unattributed_amount=D("0"),
        unattributed_carrier_id="loss.unattributed",
        cap_factor=D("1"), capped_by_envelope=False)


червоний("тожсамість сили не замикається (30 + 0 != 100)",
         _розірвана_тожсамість, L.LedgerInvariantViolated)


def _сума_понад_конверт():
    L.ForceLedger(
        force_canonical_id="force.soil", envelope_id="env-1", grain_key=КЛЮЧ,
        force_amount=D("10"), bookings=_B.bookings, excluded=(),
        unattributed_amount=D("0"),
        unattributed_carrier_id="loss.unattributed",
        cap_factor=D("1"), capped_by_envelope=False)


червоний("Σ booked > конверт сили", _сума_понад_конверт,
         L.LedgerInvariantViolated)

червоний("носій неприписаного не UNATTRIBUTED_BUCKET",
         lambda: L.ForceLedger(
             force_canonical_id="force.soil", envelope_id="env-1",
             grain_key=КЛЮЧ, force_amount=D("100"), bookings=(),
             excluded=(), unattributed_amount=D("100"),
             unattributed_carrier_id="cause.soil_acidity_constraint",
             cap_factor=D("1"), capped_by_envelope=False),
         L.LedgerInvariantViolated)

# Σ force != envelope
червоний("Σ force_loss != envelope",
         lambda: L.AllocationLedger(
             envelope=конверт("300"),
             forces=(L.book_force(сила("100"), ()),)),
         L.LedgerInvariantViolated)

червоний("сила посилається на інший конверт",
         lambda: L.AllocationLedger(
             envelope=конверт("100"),
             forces=(L.book_force(сила("100", envelope_id="env-2"), ()),)),
         L.LedgerInvariantViolated)

червоний("та сама сила двічі в конверті",
         lambda: L.AllocationLedger(
             envelope=конверт("200"),
             forces=(L.book_force(сила("100"), ()),
                     L.book_force(сила("100"), ()))),
         L.LedgerInvariantViolated)

# КОНВЕРТИ
червоний("носій конверта не ALLOCATION_ENVELOPE",
         lambda: L.AllocationEnvelope(
             envelope_id="env-1", carrier_canonical_id="force.soil",
             grain_key=КЛЮЧ, amount=D("100"), valuation=ОЦІНКА,
             reference_rule="r", run=ПРОГІН),
         L.LedgerError)

червоний("відʼємний конверт",
         lambda: конверт("-1"), L.LedgerError)

червоний("конверт не на базовому зерні грошей",
         lambda: L.AllocationEnvelope(
             envelope_id="env-1",
             carrier_canonical_id="indicator.field_loss_envelope",
             grain_key=КЛЮЧ_НЕ_ТОЙ, amount=D("100"), valuation=ОЦІНКА,
             reference_rule="r", run=ПРОГІН),
         L.LedgerError)

червоний("конверт без провенанса оцінювання",
         lambda: L.AllocationEnvelope(
             envelope_id="env-1",
             carrier_canonical_id="indicator.field_loss_envelope",
             grain_key=КЛЮЧ, amount=D("100"), valuation=ОЦІНКА,
             reference_rule="r",
             run=E.RunProvenance(run_id="r-2")),
         L.LedgerError)

червоний("сила з роллю не FORCE_ENVELOPE",
         lambda: L.ForceEnvelope(
             force_canonical_id="cause.soil_acidity_constraint",
             envelope_id="env-1", grain_key=КЛЮЧ, amount=D("100")),
         L.LedgerError)

# ОЦІНЮВАННЯ
червоний("оцінювання без валюти",
         lambda: L.ValuationBasis("", "revenue-gap", "src", "2026-09-20"),
         L.LedgerError)
червоний("оцінювання без дати ціни",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "  "),
         L.LedgerError)

# ПЕРЕТИН
червоний("розвʼязаний перетин без підстави",
         lambda: L.OverlapAssessment(
             "a", "b", L.OverlapKind.CASCADE,
             L.OverlapState.RESOLVED_NON_OVERLAPPING),
         L.LedgerError)
червоний("оцінка перетину claim із самим собою",
         lambda: L.OverlapAssessment("a", "a", L.OverlapKind.DUPLICATE,
                                     L.OverlapState.UNRESOLVED),
         L.LedgerError)
червоний("вид перетину поза словником",
         lambda: L.OverlapAssessment("a", "b", "МОЖЕ_БУТЬ",
                                     L.OverlapState.UNRESOLVED),
         E.InvalidEvidenceState)

# ПРЕТЕНЗІЇ
червоний("відʼємна претензія",
         lambda: претензія(_A_кл, "-10"), L.LedgerError)
червоний("претензія чужої сили",
         lambda: L.book_force(сила("100"),
                              (претензія(_A_кл, "10", fid="force.weather"),)),
         L.LedgerError)

# НЕЗМІННІСТЬ
def _мутація_леджера():
    _B.unattributed_amount = D("0")  # noqa


червоний("мутація леджера сили", _мутація_леджера,
         dataclasses.FrozenInstanceError)


def _мутація_бронювання():
    _B.bookings[0].booked_amount = D("100")  # noqa


червоний("мутація заброньованої суми", _мутація_бронювання,
         dataclasses.FrozenInstanceError)

# Після всіх червоних контролів справжні леджери не змінились.
chk("RED червоні контролі не зачепили зелених леджерів",
    _B.attributed_amount == D("30") and _C.attributed_amount == D("100")
    and _A.fully_unattributed and len(R.canonical_ids()) == 238,
    "B = 30/70 · C = 100/0 · A повністю неприписана · реєстр 238")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА КАНОНІЧНОГО ЛЕДЖЕРА ГРОШЕЙ · B6.3")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-56s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
print("  базове зерно грошей: %s" % L.БАЗОВЕ_ЗЕРНО_ГРОШЕЙ)
print("  CASE A 0/100 · B 30/70 · C cap=%s разом %s · D 0 · E 0 · F 0 · "
      "G нуль-рядок · H 0/100 · I заблок. · J заблок."
      % (_C.cap_factor.quantize(D("0.0001")), _C.attributed_amount))
print("  воріт усього %d · зелених %d · червоних %d"
      % (len(зроблено),
         sum(1 for н, _, _ in зроблено if not н.startswith("RED")),
         sum(1 for н, _, _ in зроблено if н.startswith("RED"))))

if біди:
    print()
    print("ЧЕРВОНО · %d" % len(біди))
    for б in біди:
        print("  · %s" % б)
    sys.exit(1)

print()
print("ЗЕЛЕНО · FORCE = Σ booked + UNATTRIBUTED · нормалізації вгору немає · "
      "cap лише вниз")
sys.exit(0)
