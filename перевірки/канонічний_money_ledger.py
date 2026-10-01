# -*- coding: utf-8 -*-
"""Сторожа канонічного леджера грошей · B6.3 + ремонт B6.3-R1.

ЩО ВОНА ДОВОДИТЬ. Що тожсамість сили замикається, що нормалізації вгору
немає, що низхідний cap працює рівно за формулою D01 §7, що власником
причинних грошей не стає ніхто, крім придатної Cause, — і, після ремонту
R1, що гроші не бронюються без доведеного родоводу, без підстави
оцінювання конверта й без повного провенанса D01 §12.

ВСІ ВХОДИ СИНТЕТИЧНІ. Жодного числа господарства, жодного коду поля:
підмет усіх claims — рядок `synthetic-subject-1`.

СПРАВЖНІЙ ГРАФ CLAIMS (R1 · §17). Претензії більше не посилаються на
вигаданий рядок `"x-1"`. Граф будується цілим і входить у покажчик:

    s-1  проба · indicator.ph_kcl = 4,7      DIRECT_MEASUREMENT
      ↓   проба → поле
    x-1  поле  · indicator.h_saturation      DERIVED_CALCULATION
      ↓   поле → поле × культура × рік
    e-*  причина · cause.*                   ефект із класом доказу
      ↓
    претензія → бронювання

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
10. R1-A · ВИГАДАНА АБО НЕВІДОМА ЕКСПОЗИЦІЯ.
11. R1-B · ПІДСТАВА ОЦІНЮВАННЯ ВІД ПЕРШОЇ ПРЕТЕНЗІЇ.
12. R1-C · ЦІНА ВІДСУТНЯ, НЕ-Decimal АБО ВІДʼЄМНА.
13. R1-D · НЕПОВНИЙ ПРОВЕНАНС D01 §12.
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

# Підстава оцінювання · пʼять полів Блоку 3 §5, уже з ціною (R1-C).
ОЦІНКА = L.ValuationBasis(currency="UAH", valuation_method="revenue-gap",
                          price_source="synthetic-price-list",
                          price_date="2026-09-20", price=D("7000"))

# Провенанс прогону · повний перелік D01 §12, узгоджений із підставою.
ПРОГІН = E.RunProvenance(
    run_id="synthetic-run-1", product_code_sha="0" * 40,
    report_code_sha="1" * 40, data_snapshot="synthetic-snapshot",
    cohort="synthetic-cohort", time_window="2021–2025",
    valuation_method="revenue-gap", price_source="synthetic-price-list",
    price_date="2026-09-20")

# Провенанс методу · повний перелік D01 §12.
МЕТОД = E.MethodProvenance(method_id="field_factor", method_version="1.1",
                           parameter_id="field_factor_params",
                           parameter_set_id="synthetic-parameter-set-1",
                           parameter_version="1.1", parameter_hash="0" * 16)

# Мінімальний метод для НЕ-грошових claims: Блок 4 §E1 не вимагає від
# виміряного pH ні ціни, ні когорти, ні хеша параметрів.
МЕТОД_МІНІМУМ = E.MethodProvenance(method_id="field_factor",
                                   method_version="1.1")

ЧАС = E.TemporalValidity(temporal_state=E.TemporalState.CURRENT_BY_RULE,
                         observed_at="2026-09-02")
БЕЗ_ЧАСУ = E.TemporalValidity(
    temporal_state=E.TemporalState.NOT_TIME_SENSITIVE)
ДЖЕРЕЛО = E.SourceRef(source_id="synthetic-trial-1", source_kind="paper",
                      source_version="1979")


# ── ГРАФ CLAIMS · три рівні, не рядок-заглушка ───────────────────────

ПРОБА = C.CanonicalClaim(
    claim_id="s-1", canonical_id="indicator.ph_kcl", subject_id=ПІДМЕТ,
    grain=E.Grain.SAMPLE, value=E.NumericValue.known("4.7"), unit="pH",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.DIRECT_MEASUREMENT,
    effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
    evidence_strength=E.EvidenceStrength.HIGH,
    strength_basis="лабораторний протокол", conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.OWNER_APPROVED, temporal=ЧАС,
    limit="сам собою не встановлює втрати врожаю від кислотності")

# Похідний показник поля. Виміряний батько НЕ робить його виміром.
ЕКСПОЗИЦІЯ = C.CanonicalClaim(
    claim_id="x-1", canonical_id="indicator.h_saturation", subject_id=ПІДМЕТ,
    grain=E.Grain.FIELD, value=E.NumericValue.known("12.5"), unit="%",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.DERIVED_CALCULATION,
    effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
    evidence_strength=E.EvidenceStrength.MODERATE,
    strength_basis="похідне з виміряного pH", conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.PROVISIONAL, temporal=ЧАС,
    method=МЕТОД_МІНІМУМ, input_claim_ids=("s-1",),
    grain_transformation_rule="проба → поле за середнім зон",
    coverage=E.Coverage(numerator=1, denominator=1,
                        denominator_definition="це синтетичне поле",
                        grain=E.Grain.FIELD),
    limit="насиченість водню не є втратою врожаю")

# Експозиція, якої НЕ міряли. Для R1-A, кейс C.
ЕКСПОЗИЦІЯ_НЕВІДОМА = C.CanonicalClaim(
    claim_id="x-unknown", canonical_id="indicator.h_saturation",
    subject_id=ПІДМЕТ, grain=E.Grain.FIELD,
    value=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED), unit=None,
    data_state=E.DataState.NOT_MEASURED,
    finding_state=E.FindingState.UNKNOWN,
    origin_type=E.OriginType.UNKNOWN_ORIGIN,
    effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
    evidence_strength=E.EvidenceStrength.UNASSESSED,
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.NOT_REVIEWED,
    temporal=E.TemporalValidity(temporal_state=E.TemporalState.DATE_UNKNOWN),
    limit="невідома експозиція причинних грошей поля не створює")

БАЗА_ГРАФА = (ПРОБА, ЕКСПОЗИЦІЯ, ЕКСПОЗИЦІЯ_НЕВІДОМА)


def локальний_ефект(claim_id, cause_id, scope=E.EffectScope.TOTAL,
                    експозиція="x-1", **kw):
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
        input_claim_ids=(експозиція,), exposure_claim_ids=(експозиція,),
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
        transferability_state=переносність, local_exposure_reference="x-1")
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


def конверт(сума="100", envelope_id="env-1", оцінка=None, run=None):
    return L.AllocationEnvelope(
        envelope_id=envelope_id,
        carrier_canonical_id="indicator.field_loss_envelope",
        grain_key=КЛЮЧ, amount=D(сума), valuation=оцінка or ОЦІНКА,
        reference_rule="кращі поля того самого типу під тією самою "
                       "культурою × 80 %",
        run=run or ПРОГІН)


def сила(сума="100", fid="force.soil", envelope_id="env-1"):
    return L.ForceEnvelope(force_canonical_id=fid, envelope_id=envelope_id,
                           grain_key=КЛЮЧ, amount=D(сума))


def претензія(claim, сума, fid="force.soil", ключ=КЛЮЧ, оцінка=None):
    return L.CauseBookingCandidate(
        claim=claim, raw_effect=E.NumericValue.known(сума), grain_key=ключ,
        force_canonical_id=fid, valuation=оцінка or ОЦІНКА)


def бронювати(сума="100", претензії=(), перетини=(), додатково=(),
              авторитет=None, автододавати=True, fid="force.soil"):
    """Забронювати силу, зібравши СПРАВЖНІЙ покажчик claims.

    Покажчик містить граф і claims усіх претензій — рівно те, що мав би
    продюсер. `автододавати=False` навмисно лишає claim претензії поза
    набором: саме так перевіряється, що леджер відмовляє.
    """
    # Порядок складання важить: `додатково` ПЕРЕКРИВАЄ базовий граф, щоб
    # тест міг підмінити ланку (зламаний родовід батька, інший claim під
    # тим самим ID). Претензії додаються останніми й лише як відсутні.
    унікальні = {}
    for cl in БАЗА_ГРАФА:
        унікальні[cl.claim_id] = cl
    for cl in додатково:
        унікальні[cl.claim_id] = cl
    if автододавати:
        for c in претензії:
            унікальні.setdefault(c.claim.claim_id, c.claim)
    index = C.build_claim_index(унікальні.values())
    return L.book_force(сила(сума, fid=fid), претензії, перетини,
                        claim_index=index,
                        valuation_authority=авторитет or ОЦІНКА)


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

chk("3 формула низхідного cap збігається з D01 §7",
    "cap_factor = available_force_envelope / Σ raw_effect_estimate"
    in ТЕКСТD01 and "0 < cap_factor <= 1" in ТЕКСТD01,
    "чисельник — конверт, знаменник — Σ дійсних сирих оцінок")

chk("4 Блок 3 §16 забороняє нормалізацію вгору",
    "Заборонено **upward normalization**" in ТЕКСТ3
    and "booked_amount <= raw_effect_estimate" in ТЕКСТ3)

# ══ РОЗБІР ДЖЕРЕЛА ЛЕДЖЕРА · ЗАГАРТОВАНО B6.V-R1 ═════════════════════
#
# ЗАКОН. «Нічого забороненого не знайдено» не є твердженням, поки не
# доведено, що предмет огляду ЗНАЙДЕНО й розібрано:
#
#     РОЗБІР ВДАВСЯ · СТРУКТУРА НА МІСЦІ · ЗАБОРОНЕНОГО НЕМА
#
# а не лише останнє. До ремонту ворота 5–7 і 34 давали ЗЕЛЕНО на
# ПОРОЖНЬОМУ рядку замість джерела: regex віддавав порожню множину, і
# «підозрілих імен немає» ставало істиною ні про що.

_ЛЕДЖЕР_ФАЙЛ = КОРІНЬ / "app" / "core" / "canonical_money_ledger.py"
_джерело = io.open(_ЛЕДЖЕР_ФАЙЛ, encoding="utf-8").read()

# ПОЗИТИВНІ СЕМАНТИЧНІ АНКЕРИ, а не `len(text) > N`. Ці імена мусять бути
# в модулі; якщо розбір їх не бачить — розібрано не той текст, і жодне
# «не знайдено» не чинне.
_АНКЕРИ_ДЖЕРЕЛА = ("def book_force", "def book_allocation",
                   "def round_for_presentation", "class Booking",
                   "class ForceLedger", "class ValuationBasis")
_ІМЕНА_ЯКІ_МУСЯТЬ_БУТИ = frozenset({
    "book_force", "book_allocation", "round_for_presentation"})
_ЗАБОРОНЕНІ_ЧАСТКИ_ІМЕН = ("normal", "scale_up", "distribute", "spread",
                           "fill_envelope")


def _визначення_з(джерело):
    return set(re.findall(r"^\s*def ([a-z_][a-z0-9_]*)", джерело, re.M))


def _тіло_з(джерело):
    """Тіло без докстринга, або None, якщо зрізу не вийшло.

    Повертати сам текст при невдалому зрізі (як робила перша редакція)
    небезпечно: тоді «у тілі немає ваг» перевірялось би по тексту, у
    якому докстринг ще на місці.
    """
    if джерело.count('"""') < 2:
        return None
    return джерело.split('"""', 2)[2]


def _розбір_леджера_ок(джерело):
    """Чи цей текст справді є джерелом леджера."""
    тіло = _тіло_з(джерело)
    return bool(
        тіло is not None
        and all(а in джерело for а in _АНКЕРИ_ДЖЕРЕЛА)
        and _ІМЕНА_ЯКІ_МУСЯТЬ_БУТИ <= _визначення_з(джерело)
        and "def book_force" in тіло and "class Booking" in тіло)


def _нормалізатор_угору(джерело):
    return sorted(n for n in _визначення_з(джерело)
                  if any(ч in n for ч in _ЗАБОРОНЕНІ_ЧАСТКИ_ІМЕН))


def _ваги_в_коді(джерело):
    тіло = _тіло_з(джерело)
    if тіло is None:
        return ["<тіло не виділене>"]
    знайдено = [с for с in ("ваг", "частка") if с in тіло]
    if "weight" in тіло.lower():
        знайдено.append("weight")
    return знайдено


def _активації_в_коді(джерело):
    тіло = _тіло_з(джерело)
    if тіло is None:
        return ["<тіло не виділене>"]
    знайдено = [с for с in ("water_stress", "soil_acidity", "FAO", "nitrogen")
                if с in тіло]
    if "money_ready" in джерело:
        знайдено.append("money_ready")
    return знайдено


# Умови воріт як ФУНКЦІЇ тексту — щоб ті самі ворота можна було прогнати
# на мутанті (§6) і довести, що вони мають зуби.
def _ворота5(дж):
    return _розбір_леджера_ок(дж) and not _нормалізатор_угору(дж)


def _ворота6(дж):
    return _розбір_леджера_ок(дж) and not _ваги_в_коді(дж)


def _ворота7(дж):
    return _розбір_леджера_ок(дж) and not _активації_в_коді(дж)


def _ворота34(дж):
    return (_розбір_леджера_ок(дж)
            and "def force_valuation" not in дж
            and "force_valuation" not in _визначення_з(дж))


_РОЗБІР = _розбір_леджера_ок(_джерело)
_визначення = _визначення_з(_джерело)
_тіло = _тіло_з(_джерело) or ""

chk("4a CANARY джерело леджера розібране", _РОЗБІР,
    "бракує анкерів: %s" % (", ".join(а for а in _АНКЕРИ_ДЖЕРЕЛА
                                      if а not in _джерело) or "жодного")
    + " · def-ів %d" % len(_визначення))

chk("5 функції нормалізації вгору в модулі немає", _ворота5(_джерело),
    "підозрілі імена: %s" % (_нормалізатор_угору(_джерело) or 0))

chk("6 легасі-розподільника за вагами немає в коді", _ворота6(_джерело),
    "знайдено: %s" % (_ваги_в_коді(_джерело) or 0))

chk("7 переліку активованих Cause у коді немає", _ворота7(_джерело),
    "знайдено: %s" % (_активації_в_коді(_джерело) or 0))


# ══ ДЕСЯТЬ ОБОВʼЯЗКОВИХ КЕЙСІВ · GO §30 ══════════════════════════════

# CASE A · конверт 100, придатних Cause немає → attributed 0, UNATTRIBUTED 100
_A = бронювати("100", ())
chk("8 CASE A · немає придатних Cause → UNATTRIBUTED = повний конверт",
    _A.attributed_amount == 0 and _A.unattributed_amount == D("100")
    and _A.fully_unattributed,
    "D01 §13: нуль money-ready Cause — дійсний стан, не збій")

# CASE B · конверт 100, дійсна Cause A = 30 → 30 / 70
_A_кл = локальний_ефект("e-A", "cause.soil_acidity_constraint")
_B_кл = локальний_ефект("e-B", "cause.potassium_limitation")
_B = бронювати("100", (претензія(_A_кл, "30"),))
chk("9 CASE B · A = 30 → booked 30, UNATTRIBUTED 70",
    _B.attributed_amount == D("30") and _B.unattributed_amount == D("70")
    and _B.cap_factor == 1 and not _B.capped_by_envelope,
    "недобір претензій НЕ масштабується вгору (D01 §6)")

# CASE C · A = 80, B = 70, перетин уже розвʼязаний → cap = 100/150
_C = бронювати("100", (претензія(_A_кл, "80"), претензія(_B_кл, "70")),
               (розвʼязано("e-A", "e-B"),))
_очік_cap = D("100") / D("150")
chk("10 CASE C · Σ 150 > 100 → cap = 100/150, разом рівно 100",
    _C.cap_factor == _очік_cap and _C.capped_by_envelope
    and _C.attributed_amount == D("100") and _C.unattributed_amount == 0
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
_D_л = бронювати("100", (претензія(_асоц, "70"),))
chk("12 CASE D · ASSOCIATION_ONLY = 70 → Cause money 0",
    _D_л.attributed_amount == 0 and _D_л.unattributed_amount == D("100")
    and _D_л.excluded[0].reason == L.ExclusionReason.EVIDENCE_NOT_ELIGIBLE,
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
_E_л = бронювати("100", (претензія(_сигнал, "90"),))
chk("13 CASE E · SIGNAL із великим контрастом → Cause money 0",
    _E_л.attributed_amount == 0
    and _E_л.excluded[0].reason == L.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER,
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
_F_л = бронювати("100", (претензія(_дія, "1200"),))
chk("14 CASE F · ACTION із грошоподібним числом → історичних грошей 0",
    _F_л.attributed_amount == 0
    and _F_л.excluded[0].reason == L.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER
    and _F_л.unattributed_amount == D("100"),
    "Блок 1 §17: ACTION_COST ≠ LOSS_ATTRIBUTION")

# CASE G · дійсна Cause з ефектом 0 → справжній нуль ЗБЕРЕЖЕНИЙ рядком
_G = бронювати("100", (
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
_H = бронювати("100", ())
chk("16 CASE H · невідомий ефект лишається UNATTRIBUTED, не нулем",
    _H.unattributed_amount == D("100") and not _H.bookings,
    "різниця з CASE G принципова: там нуль забронювали, тут не бронювали")

# CASE I · нерозвʼязаний перетин → бронювання заблоковане
_I = бронювати("100", (претензія(_A_кл, "40"), претензія(_B_кл, "30")), ())
chk("17 CASE I · нерозвʼязаний перетин → бронювання заблоковане",
    _I.attributed_amount == 0 and _I.unattributed_amount == D("100")
    and all(x.reason == L.ExclusionReason.UNRESOLVED_OVERLAP
            for x in _I.excluded) and len(_I.excluded) == 2,
    "відсутність оцінки — це UNRESOLVED, а не «перетину немає»")

_I2 = бронювати("100", (претензія(_A_кл, "40"), претензія(_B_кл, "30")),
                (L.OverlapAssessment("e-A", "e-B", L.OverlapKind.MEDIATOR,
                                     L.OverlapState.OVERLAP_PRESENT),))
chk("18 CASE I · названий, але не розведений перетин теж блокує",
    _I2.attributed_amount == 0 and _I2.unattributed_amount == D("100"),
    "D01 §4: якщо перетин невідомий — спірна частина лишається UNATTRIBUTED")

# CASE J · чуже зерно → бронювання заблоковане
_J = бронювати("100", (
    претензія(локальний_ефект("e-grain", "cause.soil_acidity_constraint"),
              "40", ключ=КЛЮЧ_НЕ_ТОЙ),))
chk("19 CASE J · чуже зерно → бронювання заблоковане",
    _J.attributed_amount == 0
    and _J.excluded[0].reason == L.ExclusionReason.WRONG_GRAIN,
    "E5-30: гроші йдуть базовим зерном Блоку 3 до будь-якої агрегації")

_J2 = бронювати("100", (
    претензія(локальний_ефект("e-key", "cause.soil_acidity_constraint"), "40",
              ключ=L.GrainKey(E.Grain.FIELD_CROP_YEAR,
                              (("field", "synthetic-subject-2"),
                               ("crop", "synthetic-crop"),
                               ("year", "2024")))),))
chk("20 CASE J · те саме зерно, але ІНШИЙ ключ → заблоковано",
    _J2.excluded[0].reason == L.ExclusionReason.GRAIN_KEY_MISMATCH,
    "поле-рік іншого підмета в цей конверт не бронюється")


# ══ R1-A · РОДОВІД ДОКАЗУ ════════════════════════════════════════════

# A · дійсний родовід: граф справжній, усі ланки в наборі
chk("21 R1-A · дійсний граф claims: родовід чистий і Cause бронює",
    C.validate_claim_set(БАЗА_ГРАФА[:2] + (_A_кл,)) == ()
    and _B.attributed_amount == D("30")
    and _B.bookings[0].effect_claim_id == "e-A",
    "проба → поле → причина → претензія → бронювання")

chk("22 R1-A · похідна експозиція НЕ стає виміром",
    ЕКСПОЗИЦІЯ.origin_type == E.OriginType.DERIVED_CALCULATION
    and ПРОБА.origin_type == E.OriginType.DIRECT_MEASUREMENT
    and ЕКСПОЗИЦІЯ.input_claim_ids == ("s-1",),
    "виміряний батько похідного дитяти виміром не робить (E5-12)")

# B · ВИГАДАНА експозиція
_фейк = бронювати("100", (претензія(
    локальний_ефект("e-fake", "cause.soil_acidity_constraint",
                    експозиція="does-not-exist"), "40"),))
chk("23 R1-A · вигадана експозиція → бронювання 0, UNATTRIBUTED 100",
    _фейк.attributed_amount == 0 and _фейк.unattributed_amount == D("100")
    and _фейк.excluded[0].reason == L.ExclusionReason.INVALID_CLAIM_LINEAGE
    and "does-not-exist" in _фейк.excluded[0].detail,
    "непорожній exposure_claim_ids доказом НЕ є")

# C · експозиція ВІДОМА як невідома
_невідома = бронювати("100", (претензія(
    локальний_ефект("e-unk-exp", "cause.soil_acidity_constraint",
                    експозиція="x-unknown"), "40"),))
chk("24 R1-A · невідома експозиція → бронювання 0",
    _невідома.attributed_amount == 0
    and _невідома.excluded[0].reason
    == L.ExclusionReason.INVALID_CLAIM_LINEAGE
    and _невідома.unattributed_amount == D("100"),
    "E5-22: зовнішній/локальний ефект без відомої експозиції атрибуції "
    "поля не створює")

chk("25 R1-A · це НЕ нульовий причинний ефект",
    not _невідома.bookings and _невідома.excluded[0].raw_effect_estimate
    == D("40"),
    "претензія була 40 і лишилась видимою; забронювали 0, а не «ефект = 0»")

# claim претензії взагалі поза набором
_поза = бронювати("100", (претензія(_A_кл, "40"),), автододавати=False,
                  додатково=())
chk("26 R1-A · claim претензії поза канонічним набором → бронювання 0",
    _поза.attributed_amount == 0
    and _поза.excluded[0].reason == L.ExclusionReason.INVALID_CLAIM_LINEAGE
    and "відсутн" in _поза.excluded[0].detail,
    "леджер не вірить претензії на слово")

# той самий claim_id, але ІНШИЙ claim у наборі
_підмінений = локальний_ефект("e-A", "cause.potassium_limitation")
_підміна = бронювати("100", (претензія(_A_кл, "40"),), автододавати=False,
                     додатково=(_підмінений,))
chk("27 R1-A · той самий claim_id розвʼязується в ІНШИЙ claim → 0",
    _підміна.attributed_amount == 0
    and _підміна.excluded[0].reason
    == L.ExclusionReason.INVALID_CLAIM_LINEAGE,
    "тожсамість claim перевіряється, а не лише наявність ключа")

# неоголошений перехід зерна
_без_правила = бронювати("100", (претензія(
    локальний_ефект("e-nogr", "cause.soil_acidity_constraint",
                    grain_transformation_rule=None), "40"),))
chk("28 R1-A · неоголошений перехід зерна → бронювання 0",
    _без_правила.attributed_amount == 0
    and _без_правила.excluded[0].reason
    == L.ExclusionReason.INVALID_CLAIM_LINEAGE,
    "E5-28: поле → поле × культура × рік без правила не проходить")

# родовід БАТЬКА теж перевіряється
_батько_битий = dataclasses.replace(ЕКСПОЗИЦІЯ,
                                    input_claim_ids=("s-missing",))
_битий = бронювати("100", (претензія(_A_кл, "40"),), автододавати=False,
                   додатково=(_A_кл, _батько_битий))
chk("29 R1-A · зламаний родовід ЕКСПОЗИЦІЇ теж блокує",
    _битий.attributed_amount == 0
    and _битий.excluded[0].reason == L.ExclusionReason.INVALID_CLAIM_LINEAGE,
    "ефект не стоїть на експозиції зі зламаним власним родоводом")

chk("30 R1-A · claim_index обовʼязковий — родовід не виводиться з претензії",
    "claim_index" in str(__import__("inspect").signature(L.book_force)),
    "іменований і без значення за замовчуванням")


# ══ R1-B · ВЛАДА ОЦІНЮВАННЯ ══════════════════════════════════════════

ІНША_ВАЛЮТА = L.ValuationBasis(currency="USD", valuation_method="revenue-gap",
                               price_source="synthetic-price-list",
                               price_date="2026-09-20", price=D("7000"))
ІНША_ЦІНА = L.ValuationBasis(currency="UAH", valuation_method="revenue-gap",
                             price_source="synthetic-price-list",
                             price_date="2026-09-20", price=D("9000"))

# D · конверт UAH, Cause USD
_валюта = бронювати("100", (претензія(_A_кл, "30", оцінка=ІНША_ВАЛЮТА),))
chk("31 R1-B · конверт UAH, Cause USD → бронювання 0, BASIS_MISMATCH",
    _валюта.attributed_amount == 0
    and _валюта.excluded[0].reason == L.ExclusionReason.BASIS_MISMATCH
    and "currency" in _валюта.excluded[0].detail
    and _валюта.unattributed_amount == D("100"),
    "дві різні валюти ніколи не складаються")

chk("32 R1-C · розбіжність ЦІНИ тепер ловиться",
    бронювати("100", (претензія(_A_кл, "30", оцінка=ІНША_ЦІНА),)
              ).excluded[0].reason == L.ExclusionReason.BASIS_MISMATCH
    and "price" in бронювати(
        "100", (претензія(_A_кл, "30", оцінка=ІНША_ЦІНА),)
    ).excluded[0].detail,
    "до R1-C ціна в підставі не зберігалась, тому розбіжність була невидима")

# ПЕРША претензія підставою НЕ є: USD першим нічого не змінює
_usd_перший = бронювати("100", (претензія(_A_кл, "30", оцінка=ІНША_ВАЛЮТА),
                                претензія(_B_кл, "20")),
                        (розвʼязано("e-A", "e-B"),))
chk("33 R1-B · перша претензія НЕ стає авторитетом",
    _usd_перший.attributed_amount == D("20")
    and [b.owner_cause_id for b in _usd_перший.bookings]
    == ["cause.potassium_limitation"]
    and any(x.reason == L.ExclusionReason.BASIS_MISMATCH
            for x in _usd_перший.excluded),
    "USD стоїть першим і все одно виключений: авторитет — конверт")

chk("34 R1-B · force_valuation() знята з модуля",
    not hasattr(L, "force_valuation") and _ворота34(_джерело),
    "означення функції немає; у тілі лишився лише запис, що її знято")

chk("35 R1-B · valuation_authority обовʼязковий і типізований",
    "valuation_authority" in str(
        __import__("inspect").signature(L.book_force)),
    "підстава спускається згори: конверт → сила → бронювання")

# book_allocation передає підставу КОНВЕРТА
_алок_оцінка = L.book_allocation(
    конверт("100"), {"force.soil": D("100")},
    {"force.soil": (претензія(_A_кл, "30", оцінка=ІНША_ВАЛЮТА),)},
    claim_index=C.build_claim_index(БАЗА_ГРАФА + (_A_кл,)))
chk("36 R1-B · book_allocation теж бере підставу з конверта",
    _алок_оцінка.attributed_amount == 0
    and _алок_оцінка.unattributed_amount == D("100"),
    "USD-претензія в UAH-конверті не бронюється на жодному рівні")


# ══ E · НЕЗАЛЕЖНІСТЬ ВІД ПОРЯДКУ ═════════════════════════════════════

_пари = (розвʼязано("e-A", "e-B"),)
_прямо = бронювати("100", (претензія(_A_кл, "80"), претензія(_B_кл, "70")),
                   _пари)
_навпаки = бронювати("100", (претензія(_B_кл, "70"), претензія(_A_кл, "80")),
                     _пари)
chk("37 E · перевернутий вхід дає ТОЖДЕСТВЕННО той самий леджер",
    _прямо == _навпаки,
    "рівність цілих обʼєктів, не лише сум")

chk("38 E · власники, суми, виключення й UNATTRIBUTED ті самі",
    [(b.owner_cause_id, b.booked_amount) for b in _прямо.bookings]
    == [(b.owner_cause_id, b.booked_amount) for b in _навпаки.bookings]
    and _прямо.unattributed_amount == _навпаки.unattributed_amount
    and [x.reason for x in _прямо.excluded]
    == [x.reason for x in _навпаки.excluded])

chk("39 E · тожсамість запису не залежить від позиції у вході",
    all(b.attribution_record_id.endswith(b.effect_claim_id)
        for b in _прямо.bookings)
    and {b.attribution_record_id for b in _прямо.bookings}
    == {b.attribution_record_id for b in _навпаки.bookings},
    "attribution_record_id виводиться з effect_claim_id, не з номера")

# Дубль scope: виключаються ОБИДВІ, тому порядок не вибирає переможця
_дубль_прямо = бронювати("100", (
    претензія(локальний_ефект("e-l", "cause.soil_acidity_constraint"), "30"),
    претензія(перенесений_ефект("e-t", "cause.soil_acidity_constraint"),
              "40")), (розвʼязано("e-l", "e-t"),))
_дубль_навпаки = бронювати("100", (
    претензія(перенесений_ефект("e-t", "cause.soil_acidity_constraint"),
              "40"),
    претензія(локальний_ефект("e-l", "cause.soil_acidity_constraint"), "30")),
    (розвʼязано("e-l", "e-t"),))
chk("40 E · дубль Cause × scope виключає ОБИДВІ, а не «всі крім першої»",
    _дубль_прямо == _дубль_навпаки
    and _дубль_прямо.attributed_amount == 0
    and _дубль_прямо.unattributed_amount == D("100")
    and all(x.reason == L.ExclusionReason.DUPLICATE_SCOPE
            for x in _дубль_прямо.excluded),
    "D01 §5: захищуваного primary немає → спірні гроші лишаються "
    "UNATTRIBUTED, а не дістаються тому, хто стояв першим")

# Той самий claim_id із РІЗНИМИ сумами — обрати нема підстав
_дубль_claim = бронювати("100", (претензія(_A_кл, "30"),
                                 претензія(_A_кл, "40")))
chk("41 E · той самий claim_id із різними сумами виключає обидві",
    _дубль_claim.attributed_amount == 0
    and all(x.reason == L.ExclusionReason.DUPLICATE_EFFECT_CLAIM
            for x in _дубль_claim.excluded),
    "Блок 3 §24 · той самий effect_claim не бронюється двічі")

chk("42 E · ідентичний повтор претензії зводиться в один запис",
    бронювати("100", (претензія(_A_кл, "30"), претензія(_A_кл, "30"))
              ).attributed_amount == D("30"),
    "ідентичні претензії — це один і той самий запис, не два")


# ══ R1-D · ПРОВЕНАНС ГРОШЕЙ D01 §12 ══════════════════════════════════

def _без_провенансу(**kw):
    """Придатна Cause, у якої зіпсований саме провенанс."""
    return бронювати("100", (претензія(
        локальний_ефект("e-prov", "cause.soil_acidity_constraint", **kw),
        "40"),))


# ЩО САМЕ БУЛО ДОСЯЖНОЮ ДІРКОЮ. B6.2 вже не дозволяє `method = None`
# ПОХІДНОМУ claim (E5-13), тому `LOCAL_IDENTIFIED` без методу не
# збирається взагалі. Але `TRANSFERRED_EXTERNAL` має право на походження
# `EXTERNAL_RESEARCH`, яке похідним не є, — і такий claim збирався без
# жодного провенанса, лишаючись придатним до грошей. Саме цю комбінацію
# закриває R1-D.
_зовн_без_методу = бронювати("100", (претензія(
    перенесений_ефект("e-ext", "cause.soil_acidity_constraint",
                      origin_type=E.OriginType.EXTERNAL_RESEARCH,
                      method=None, run=None), "40"),))
chk("43 F · придатний claim без методу (EXTERNAL_RESEARCH) → бронювання 0",
    _зовн_без_методу.attributed_amount == 0
    and _зовн_без_методу.excluded[0].reason
    == L.ExclusionReason.INCOMPLETE_MONEY_PROVENANCE
    and _зовн_без_методу.unattributed_amount == D("100"),
    "досяжна дірка до R1-D: зовнішній доказ не є похідним, тому B6.2 "
    "методу від нього не вимагала")

червоний("похідний claim без методу B6.2 не збирає взагалі",
         lambda: локальний_ефект("e-nom", "cause.soil_acidity_constraint",
                                 method=None),
         C.ClaimError)
червоний("method_id порожній у MethodProvenance",
         lambda: E.MethodProvenance(method_id="  ", method_version="1.1"),
         E.InvalidEvidenceState)
червоний("method_version порожня у MethodProvenance",
         lambda: E.MethodProvenance(method_id="m", method_version=""),
         E.InvalidEvidenceState)

_G_поля = {}
for поле in ("parameter_set_id", "parameter_version", "parameter_hash"):
    л = _без_провенансу(method=dataclasses.replace(МЕТОД, **{поле: None}))
    _G_поля[поле] = (
        "0" if л.attributed_amount == 0
        and л.excluded[0].reason
        == L.ExclusionReason.INCOMPLETE_MONEY_PROVENANCE else "ЗАБРОНЮВАВ")

chk("44 G · брак parameter_set_id / version / hash → бронювання 0",
    all(v == "0" for v in _G_поля.values()),
    " · ".join("%s=%s" % (k, v) for k, v in sorted(_G_поля.items()))
    + " · method_id / method_version не дають себе спорожнити вже в "
      "MethodProvenance (B6.2)")

_run_поля = {}
for поле in ("product_code_sha", "report_code_sha", "data_snapshot",
             "cohort", "time_window", "valuation_method", "price_source",
             "price_date"):
    л = _без_провенансу(run=dataclasses.replace(ПРОГІН, **{поле: None}))
    очік = (L.ExclusionReason.MISSING_VALUATION_PROVENANCE
            if поле in ("valuation_method", "price_source", "price_date")
            else L.ExclusionReason.INCOMPLETE_MONEY_PROVENANCE)
    _run_поля[поле] = ("0" if л.attributed_amount == 0
                       and л.excluded[0].reason == очік else "ЗАБРОНЮВАВ")

chk("45 H–L · брак будь-якого поля прогону D01 §12 → бронювання 0",
    all(v == "0" for v in _run_поля.values()),
    " · ".join("%s=%s" % (k, v) for k, v in sorted(_run_поля.items())))

_run_нема = _без_провенансу(run=None)
chk("46 L · run = None → бронювання 0",
    _run_нема.attributed_amount == 0
    and _run_нема.excluded[0].reason
    == L.ExclusionReason.INCOMPLETE_MONEY_PROVENANCE)

_суперечка = _без_провенансу(
    run=dataclasses.replace(ПРОГІН, price_date="2026-01-01"))
chk("47 R1-D · прогін, що СУПЕРЕЧИТЬ підставі оцінювання → 0",
    _суперечка.attributed_amount == 0
    and _суперечка.excluded[0].reason
    == L.ExclusionReason.MISSING_VALUATION_PROVENANCE
    and "price_date" in _суперечка.excluded[0].detail,
    "неповнота й суперечність — різні біди, обидві блокують")

# §12 · НЕ кожен claim зобовʼязаний нести повний грошовий провенанс
chk("48 §12 · виміряний pH живе без грошового провенанса",
    ПРОБА.method is None and ПРОБА.run is None
    and C.validate_claim_set(БАЗА_ГРАФА[:2]) == (),
    "Блок 4 §E1: не всі поля заповнюються для кожного claim")

chk("49 §12 · похідна експозиція має метод, але не грошовий провенанс",
    ЕКСПОЗИЦІЯ.method is not None and ЕКСПОЗИЦІЯ.run is None
    and ЕКСПОЗИЦІЯ.method.parameter_hash is None,
    "гейт грошей живе в леджері, не в CanonicalClaim")

chk("50 R1-D · запис бронювання несе ПОВНИЙ провенанс D01 §12",
    all(getattr(_B.bookings[0].method, п) for п in
        ("method_id", "method_version", "parameter_set_id",
         "parameter_version", "parameter_hash"))
    and all(getattr(_B.bookings[0].run, п) for п in
            ("product_code_sha", "report_code_sha", "data_snapshot",
             "cohort", "time_window", "valuation_method", "price_source",
             "price_date"))
    and _B.bookings[0].valuation.price == D("7000"),
    "пʼять полів методу + вісім прогону + ціна")


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ТОЖСАМОСТІ Й ПРОВЕНАНС ══════════════════════════

chk("51 тожсамість сили замикається точно",
    all(f.attributed_amount + f.unattributed_amount + f.rounding_residual
        == f.force_amount for f in (_A, _B, _C, _D_л, _E_л, _F_л, _G, _I,
                                    _J, _фейк, _невідома, _валюта)),
    "Блок 3 §15 · FORCE = Σ booked + UNATTRIBUTED")

_алок = L.book_allocation(
    конверт("300"),
    {"force.soil": D("100"), "force.weather": D("120"),
     "force.technology": D("80")},
    {"force.soil": (претензія(_A_кл, "30"),)},
    claim_index=C.build_claim_index(БАЗА_ГРАФА + (_A_кл,)))
chk("52 Σ force_loss == envelope на трьох силах",
    sum((f.force_amount for f in _алок.forces), D(0)) == D("300")
    and _алок.attributed_amount == D("30")
    and _алок.unattributed_amount == D("270"),
    "приписано 30, неприписано 270 — без штучного розподілу")

chk("53 дві сили без придатних Cause лишаються повністю неприписаними",
    sum(1 for f in _алок.forces if f.fully_unattributed) == 2,
    "Блок 3 Case 8: named attributed 0, unattributed = повний конверт")

_зп = _B.bookings[0]
chk("54 запис бронювання несе повний провенанс",
    all((_зп.envelope_id, _зп.force_canonical_id, _зп.owner_cause_id,
         _зп.effect_claim_id, _зп.effect_scope, _зп.evidence_money_class,
         _зп.grain_key, _зп.valuation.currency, _зп.method.method_version,
         _зп.run.data_snapshot))
    and _зп.raw_effect_estimate == D("30") and _зп.cap_factor == 1,
    "конверт · сила · Cause · claim · сире · забронне · cap · метод · дані")

chk("55 money-клас виведений із класу доказу, не оголошений окремо",
    _B.bookings[0].evidence_money_class
    == E.Block3MoneyState.ATTRIBUTED_LOCAL
    and бронювати("100", (претензія(
        перенесений_ефект("e-tr", "cause.soil_acidity_constraint"), "20"),)
    ).bookings[0].evidence_money_class
    == E.Block3MoneyState.ATTRIBUTED_TRANSFERRED,
    "Блок 4 §H: три стани Блоку 3 виводяться з класу доказу")

# Каскад: upstream total і downstream шлях співіснують ЛИШЕ за розведенням
_каскад = бронювати("100", (
    претензія(локальний_ефект("e-up", "cause.soil_acidity_constraint",
                              scope=E.EffectScope.TOTAL), "40"),
    претензія(локальний_ефект("e-dn", "cause.phosphorus_limitation",
                              scope=E.EffectScope.MEDIATED_PATH_SPECIFIC),
              "20")),
    (розвʼязано("e-up", "e-dn", L.OverlapKind.MEDIATOR),))
chk("56 upstream total і downstream шлях співіснують за розведенням",
    _каскад.attributed_amount == D("60")
    and _каскад.unattributed_amount == D("40"),
    "D01 §4: лише якщо доказово не перетинаються")

_конфл = бронювати("100", (претензія(
    локальний_ефект("e-cf", "cause.soil_acidity_constraint",
                    conflict_state=E.ConflictState.BLOCKING_CONFLICT),
    "40"),))
chk("57 блокувальний конфлікт блокує бронювання",
    _конфл.attributed_amount == 0
    and _конфл.excluded[0].reason == L.ExclusionReason.BLOCKING_CONFLICT,
    "E5-36")

_ліміт = бронювати("100", (претензія(
    перенесений_ефект("e-lim", "cause.soil_acidity_constraint",
                      переносність=E.TransferabilityState.LIMITED_TRANSFER),
    "40"),))
chk("58 LIMITED_TRANSFER грошей не бронює",
    _ліміт.attributed_amount == 0
    and _ліміт.excluded[0].reason
    == L.ExclusionReason.TRANSFERABILITY_NOT_PERMITTED,
    "A8: явного дозволу цьому класу контракт не дає")


# ── ОКРУГЛЕННЯ · Блок 3 §17, D01 §8 ─────────────────────────────────

_окр = L.round_for_presentation(_C)
_найбільший = max(_C.bookings, key=lambda b: b.booked_amount)
_найбільший_окр = max(_окр.bookings, key=lambda b: b.booked_amount)
chk("59 округлення показу не збільшує жодної Cause",
    all(n.booked_amount <= o.booked_amount
        for n, o in zip(_окр.bookings, _C.bookings)),
    "ROUND_DOWN: жоден запис не росте, тому конверт не переповнюється")

chk("60 залишок округлення НЕ йде найбільшій Cause",
    _найбільший_окр.booked_amount <= _найбільший.booked_amount
    and _окр.rounding_residual >= 0
    and _окр.attributed_amount + _окр.unattributed_amount
    + _окр.rounding_residual == _окр.force_amount,
    "D01 §8: поведінка 03-2 скасована; залишок %s лишається поза Cause"
    % _окр.rounding_residual)

chk("61 звірка стоїть на неокруглених величинах",
    _C.attributed_amount == D("100")
    and all(b.raw_effect_estimate == o.raw_effect_estimate
            for b, o in zip(_окр.bookings, _C.bookings)),
    "точні величини лишаються в леджері, округлення — лише показ")

chk("62 власність атрибуції округленням не змінюється",
    [b.owner_cause_id for b in _окр.bookings]
    == [b.owner_cause_id for b in _C.bookings],
    "Блок 3 §17 · presentation rounding MUST NOT alter ownership")


# ══ ЧЕРВОНИЙ РОЗДІЛ ══════════════════════════════════════════════════

# R1-A · обхід гейтів неможливий
червоний("book_force без claim_index",
         lambda: L.book_force(сила("100"), (),
                              valuation_authority=ОЦІНКА),
         TypeError)

червоний("book_force без valuation_authority",
         lambda: L.book_force(сила("100"), (), claim_index={}),
         TypeError)

червоний("claim_index = None",
         lambda: L.book_force(сила("100"), (), claim_index=None,
                              valuation_authority=ОЦІНКА),
         L.LedgerError)

червоний("зіпсований claim_index (ключ != claim_id)",
         lambda: L.book_force(сила("100"), (), claim_index={"не-той": _A_кл},
                              valuation_authority=ОЦІНКА),
         L.LedgerError)

червоний("valuation_authority не ValuationBasis",
         lambda: L.book_force(сила("100"), (), claim_index={},
                              valuation_authority="UAH"),
         L.LedgerError)

# R1-C · ціна
червоний("ValuationBasis без ціни",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src",
                                  "2026-09-20"),
         TypeError)
червоний("ціна як float",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "2026-09-20",
                                  7000.0),
         L.LedgerError)
червоний("ціна як рядок",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "2026-09-20",
                                  "7000"),
         L.LedgerError)
червоний("ціна None",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "2026-09-20",
                                  None),
         L.LedgerError)
червоний("відʼємна ціна",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "2026-09-20",
                                  D("-1")),
         L.LedgerError)
chk("RED ціна 0 дозволена як справжній нуль",
    L.ValuationBasis("UAH", "revenue-gap", "src", "2026-09-20",
                     D(0)).price == 0,
    "нуль — валідне значення; заборонена саме відсутність і відʼємність")

# R1-B / R1-D · конверт, що суперечить своєму прогону
червоний("конверт, підстава якого суперечить його прогону",
         lambda: конверт(
             "100", оцінка=L.ValuationBasis(
                 "UAH", "інший-метод", "synthetic-price-list",
                 "2026-09-20", D("7000"))),
         L.LedgerError)

# R1-D · запис атрибуції без провенанса
def _запис(**kw):
    базово = dict(
        attribution_record_id="r", envelope_id="env-1",
        force_canonical_id="force.soil",
        owner_cause_id="cause.soil_acidity_constraint",
        effect_claim_id="e-A", effect_scope=E.EffectScope.TOTAL,
        evidence_money_class=E.Block3MoneyState.ATTRIBUTED_LOCAL,
        grain_key=КЛЮЧ, raw_effect_estimate=D("30"),
        booked_amount=D("30"), cap_factor=D("1"),
        capped_by_envelope=False, valuation=ОЦІНКА, method=МЕТОД,
        run=ПРОГІН)
    базово.update(kw)
    return L.Booking(**базово)


червоний("запис атрибуції без методу", lambda: _запис(method=None),
         L.LedgerInvariantViolated)
червоний("запис атрибуції без прогону", lambda: _запис(run=None),
         L.LedgerInvariantViolated)
червоний("запис атрибуції з мінімальним методом",
         lambda: _запис(method=МЕТОД_МІНІМУМ), L.LedgerInvariantViolated)
червоний("запис атрибуції з прогоном без когорти",
         lambda: _запис(run=dataclasses.replace(ПРОГІН, cohort=None)),
         L.LedgerInvariantViolated)
червоний("запис атрибуції, прогін якого суперечить підставі",
         lambda: _запис(run=dataclasses.replace(ПРОГІН,
                                                price_source="інше")),
         L.LedgerInvariantViolated)

# НОРМАЛІЗАЦІЯ ВГОРУ
червоний("booked > raw у записі бронювання",
         lambda: _запис(booked_amount=D("100")),
         L.LedgerInvariantViolated)
червоний("cap_factor > 1", lambda: _запис(cap_factor=D("3.33")),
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
             (lambda ід=_ід: _запис(owner_cause_id=ід)),
             L.LedgerInvariantViolated)

червоний("money-клас NO_BOOKING у записі бронювання",
         lambda: _запис(
             evidence_money_class=E.Block3MoneyState.NO_BOOKING),
         L.LedgerInvariantViolated)


# ВІДʼЄМНЕ НЕПРИПИСАНЕ Й ПЕРЕВИЩЕННЯ КОНВЕРТА
def _леджер(**kw):
    базово = dict(
        force_canonical_id="force.soil", envelope_id="env-1",
        grain_key=КЛЮЧ, force_amount=D("100"), bookings=_B.bookings,
        excluded=(), unattributed_amount=D("70"),
        unattributed_carrier_id="loss.unattributed",
        cap_factor=D("1"), capped_by_envelope=False)
    базово.update(kw)
    return L.ForceLedger(**базово)


червоний("відʼємне UNATTRIBUTED",
         lambda: _леджер(unattributed_amount=D("-5")),
         L.LedgerInvariantViolated)
червоний("тожсамість сили не замикається (30 + 0 != 100)",
         lambda: _леджер(unattributed_amount=D("0")),
         L.LedgerInvariantViolated)
червоний("Σ booked > конверт сили",
         lambda: _леджер(force_amount=D("10"),
                         unattributed_amount=D("0")),
         L.LedgerInvariantViolated)
червоний("носій неприписаного не UNATTRIBUTED_BUCKET",
         lambda: _леджер(
             bookings=(), unattributed_amount=D("100"),
             unattributed_carrier_id="cause.soil_acidity_constraint"),
         L.LedgerInvariantViolated)

# Σ force != envelope
червоний("Σ force_loss != envelope",
         lambda: L.AllocationLedger(
             envelope=конверт("300"), forces=(бронювати("100", ()),)),
         L.LedgerInvariantViolated)

червоний("сила посилається на інший конверт",
         lambda: L.AllocationLedger(
             envelope=конверт("100"),
             forces=(L.book_force(
                 сила("100", envelope_id="env-2"), (),
                 claim_index=C.build_claim_index(БАЗА_ГРАФА),
                 valuation_authority=ОЦІНКА),)),
         L.LedgerInvariantViolated)

червоний("та сама сила двічі в конверті",
         lambda: L.AllocationLedger(
             envelope=конверт("200"),
             forces=(бронювати("100", ()), бронювати("100", ()))),
         L.LedgerInvariantViolated)

# КОНВЕРТИ
червоний("носій конверта не ALLOCATION_ENVELOPE",
         lambda: L.AllocationEnvelope(
             envelope_id="env-1", carrier_canonical_id="force.soil",
             grain_key=КЛЮЧ, amount=D("100"), valuation=ОЦІНКА,
             reference_rule="r", run=ПРОГІН),
         L.LedgerError)
червоний("відʼємний конверт", lambda: конверт("-1"), L.LedgerError)
червоний("конверт не на базовому зерні грошей",
         lambda: L.AllocationEnvelope(
             envelope_id="env-1",
             carrier_canonical_id="indicator.field_loss_envelope",
             grain_key=КЛЮЧ_НЕ_ТОЙ, amount=D("100"), valuation=ОЦІНКА,
             reference_rule="r", run=ПРОГІН),
         L.LedgerError)
червоний("конверт без провенанса оцінювання",
         lambda: конверт("100", run=E.RunProvenance(run_id="r-2")),
         L.LedgerError)
червоний("сила з роллю не FORCE_ENVELOPE",
         lambda: L.ForceEnvelope(
             force_canonical_id="cause.soil_acidity_constraint",
             envelope_id="env-1", grain_key=КЛЮЧ, amount=D("100")),
         L.LedgerError)

# ОЦІНЮВАННЯ
червоний("оцінювання без валюти",
         lambda: L.ValuationBasis("", "revenue-gap", "src", "2026-09-20",
                                  D("1")),
         L.LedgerError)
червоний("оцінювання без дати ціни",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "src", "  ",
                                  D("1")),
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
червоний("відʼємна претензія", lambda: претензія(_A_кл, "-10"),
         L.LedgerError)
червоний("претензія чужої сили",
         lambda: бронювати("100",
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


def _мутація_підстави():
    ОЦІНКА.price = D("1")  # noqa


червоний("мутація ціни в підставі оцінювання", _мутація_підстави,
         dataclasses.FrozenInstanceError)

chk("RED червоні контролі не зачепили зелених леджерів",
    _B.attributed_amount == D("30") and _C.attributed_amount == D("100")
    and _A.fully_unattributed and len(R.canonical_ids()) == 238
    and ОЦІНКА.price == D("7000"),
    "B = 30/70 · C = 100/0 · A повністю неприписана · реєстр 238")


# ══ МУТАЦІЙНІ КОНТРОЛІ · B6.V-R1 §6 ══════════════════════════════════
#
# Ворота мусять мати ЗУБИ, і це доводиться не словом. Кожен контроль
# подає тим самим воротам ЗІПСОВАНУ КОПІЮ входу (в памʼяті; залочені
# документи й справжні модулі не торкані) і вимагає, щоб ворота ВПАЛИ.
# Зелений мутант — це FAIL контролю.
#
# Контролі розрізняють два випадки, які §6 велить не змішувати:
#   «розбір нічого не знайшов»  → канарка валить ворота;
#   «розбір знайшов структуру, забороненого в ній немає» → ворота зелені.

def мутація(назва, умова_на_мутанті, що_зіпсовано):
    chk("MUT %s" % назва, not умова_на_мутанті, що_зіпсовано)


# ── розбір нічого не знайшов → ворота мусять упасти
мутація("порожнє джерело не вважається розібраним",
        _розбір_леджера_ок(""), "джерело → порожній рядок")
мутація("ворота 5 на порожньому джерелі", _ворота5(""),
        "до ремонту тут було ЗЕЛЕНО")
мутація("ворота 6 на порожньому джерелі", _ворота6(""),
        "до ремонту тут було ЗЕЛЕНО")
мутація("ворота 7 на порожньому джерелі", _ворота7(""),
        "до ремонту тут було ЗЕЛЕНО")
мутація("ворота 34 на порожньому джерелі", _ворота34(""),
        "до ремонту тут було ЗЕЛЕНО")
мутація("джерело без анкера book_force не розібране",
        _розбір_леджера_ок(_джерело.replace("def book_force", "def ___")),
        "прибрано анкер `def book_force`")
мутація("джерело без докстринга не дає тіла",
        _розбір_леджера_ок(_джерело.replace('"""', "'''")),
        "лапки докстринга підмінені — зріз тіла неможливий")

# ── розбір знайшов структуру, але в ній Є заборонене → ворота впадуть
мутація("вставлений нормалізатор ловиться",
        _ворота5(_джерело + "\n\ndef normalize_to_envelope():\n    pass\n"),
        "додано `def normalize_to_envelope`")
мутація("вставлений розподільник за вагами ловиться",
        _ворота6(_джерело + "\n\nчастка = 1\n"),
        "додано змінну `частка` в тіло")
мутація("вставлений активаційний прапорець ловиться",
        _ворота7(_джерело + "\n\nmoney_ready = True\n"),
        "додано `money_ready`")
мутація("повернута force_valuation ловиться",
        _ворота34(_джерело + "\n\ndef force_valuation(f, c):\n    return None\n"),
        "повернуто `def force_valuation`")

# ── і навпаки: СПРАВЖНІЙ вхід мусить лишатись зеленим
chk("MUT справжнє джерело лишається зеленим",
    _ворота5(_джерело) and _ворота6(_джерело) and _ворота7(_джерело)
    and _ворота34(_джерело),
    "мутації не зламали чинної перевірки")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА КАНОНІЧНОГО ЛЕДЖЕРА ГРОШЕЙ · B6.3 + R1")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-56s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
print("  базове зерно грошей: %s" % L.БАЗОВЕ_ЗЕРНО_ГРОШЕЙ)
print("  CASE A 0/100 · B 30/70 · C cap=%s разом %s · D 0 · E 0 · F 0 · "
      "G нуль-рядок · H 0/100 · I заблок. · J заблок."
      % (_C.cap_factor.quantize(D("0.0001")), _C.attributed_amount))
print("  R1 · родовід: вигадана/невідома експозиція → 0 · підстава з "
      "конверта · ціна в підставі · провенанс D01 §12 твердий")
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
      "cap лише вниз · гроші без доведеного родоводу й провенанса не йдуть")
sys.exit(0)
