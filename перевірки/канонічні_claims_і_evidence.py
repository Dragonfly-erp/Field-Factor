# -*- coding: utf-8 -*-
"""Сторожа канонічних claims і рантайму доказу · B6.2.

ЧОМУ ВОНА ЗʼЯВИЛАСЬ. Рантайм не розбирає Markdown, тому словники Блоку 4
стоять у `app/core/evidence_runtime.py` явним переліком. Виникає той самий
ризик, що й у B6.1: перелік і документ можуть тихо розійтися. Сторожа
закриває саме його — вона розбирає ЗАЛОЧЕНИЙ документ ТУТ, у тесті, і
порівнює МНОЖИНАМИ, а не кількістю.

Порівняння множинами принципове. «Шість класів ефекту» саме по собі нічого
не гарантує: можна втратити `RULE_ONLY` і додати `RULE_BASED`, і лічба
зійдеться. Тому кожні ворота кажуть, чого лишнє і чого бракує.

ЧЕРВОНИЙ РОЗДІЛ — що саме мусить впасти:

 1. НЕВІДОМИЙ КАНОНІЧНИЙ ID. Claim не вигадує сутності.
 2. ЗНАЧЕННЯ ПОЗА СЛОВНИКОМ. Будь-яка координата Блоку 4.
 3. МУТАЦІЯ ЗАПИСУ. Claim — свідчення; редагувати його не можна.
 4. `unknown → 0`. Невідоме числа не має взагалі.
 5. МОДЕЛЬ ЯК ВИМІР. `LOCAL_IDENTIFIED` не буває прямим виміром.
 6. ПОКРИТТЯ БЕЗ ПОПУЛЯЦІЇ. Нульовий чи відʼємний знаменник.
 7. ЗЕРНО ПОЗА СЛОВНИКОМ І ТИХЕ ПІДВИЩЕННЯ ЗЕРНА.
 8. АСОЦІАЦІЯ ЯК ПРИЧИННИЙ ЕФЕКТ. Кореляція не стає `LOCAL_IDENTIFIED`.
 9. ПРАВИЛО ЯК ПРИЧИННИЙ ЕФЕКТ. `RULE_ONLY` не вдягає локальний ефект.
10. СИГНАЛ ІЗ ПРИЧИННИМ КЛАСОМ. Тільки `CAUSE` має на це право.
11. `NO_SIGNAL` ЯК НУЛЬ ЕФЕКТУ.
12. ПЕРЕНЕСЕНИЙ ЕФЕКТ БЕЗ ЛОКАЛЬНОЇ ЕКСПОЗИЦІЇ.
13. ДУБЛЬ `claim_id` І ДУБЛЬ ТОГО САМОГО `effect_scope`.
14. ВТРАЧЕНА ДАТА БАТЬКА, ПОДАНА ЯК `DATE_UNKNOWN`.
15. ЗАТВЕРДЖЕННЯ, ЩО МІНЯЄ КЛАС ДОКАЗУ.

Дані господарства в тестах НЕ використовуються: усе синтетичне.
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
from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core import parameter_authority as PA  # noqa: E402

ДОКИ = КОРІНЬ / "docs"
ДОК4 = ДОКИ / "FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md"
ДОК3 = ДОКИ / "FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md"
ДОК1 = ДОКИ / "FIELDFACTOR_SEMANTIC_CONTRACT_V1_1.md"

біди = []
зроблено = []


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s%s" % (назва, (" · " + деталі) if деталі else ""))


def множини(назва, рантайм, документ):
    """Порівняння МНОЖИНАМИ. Лічба нічого не доводить."""
    лишнє = sorted(set(рантайм) - set(документ))
    бракує = sorted(set(документ) - set(рантайм))
    chk(назва, not лишнє and not бракує,
        "лишнє=%s бракує=%s (%d значень)"
        % (лишнє or 0, бракує or 0, len(set(рантайм))))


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


def _текст(шлях):
    return io.open(шлях, encoding="utf-8").read()


# ── РОЗБІР ЗАЛОЧЕНОГО ДОКУМЕНТА ──────────────────────────────────────

ТЕКСТ4 = _текст(ДОК4) if ДОК4.is_file() else ""
ТЕКСТ3 = _текст(ДОК3) if ДОК3.is_file() else ""
ТЕКСТ1 = _текст(ДОК1) if ДОК1.is_file() else ""


def фенс_після(txt, анкер, номер=1):
    """Вміст `номер`-го ``` блоку після анкера.

    Саме «після анкера», а не «будь-де в документі»: інакше ворота
    доводили б, що значення десь у файлі є, а не що документ оголошує їх
    ПІД цим полем.
    """
    i = txt.find(анкер)
    if i < 0:
        return ""
    хвіст = txt[i + len(анкер):]
    блоки = re.findall(r"```[a-z]*\n(.*?)```", хвіст, re.S)
    return блоки[номер - 1] if len(блоки) >= номер else ""


def токени(блок):
    return set(re.findall(r"\b[A-Z][A-Z0-9_]{2,}\b", блок))


def рядки_таблиці(txt, від, до):
    """ID у першій колонці таблиці між двома заголовками."""
    i, j = txt.find(від), txt.find(до)
    if i < 0 or j < 0:
        return set()
    return set(re.findall(r"^\| `([A-Z][A-Z0-9_]*)` \|", txt[i:j], re.M))


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ПАРИТЕТ СЛОВНИКІВ ═══════════════════════════════

chk("1 залочені документи на місці",
    ДОК4.is_file() and ДОК3.is_file() and ДОК1.is_file(),
    "Блок4=%s Блок3=%s Блок1=%s"
    % (ДОК4.is_file(), ДОК3.is_file(), ДОК1.is_file()))

# A1 · data_state · таблиця під «Canonical field: `data_state`»
_i = ТЕКСТ4.find("Canonical field: `data_state`")
док_дані = set(re.findall(r"^\| `([A-Z][A-Z0-9_]*)` \|",
                          ТЕКСТ4[_i:_i + 2500], re.M)) if _i >= 0 else set()
множини("2 A1 data_state", E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ, док_дані)

# A1 прямо каже, що паралельного `PARTIAL_COVERAGE` не вводиться.
chk("3 PARTIAL_COVERAGE не заведений",
    "PARTIAL_COVERAGE" not in E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ
    and "Паралельний machine-state `PARTIAL_COVERAGE`" in ТЕКСТ4,
    "документ прямо забороняє, рантайм його не має")

# A2 · origin_type
множини("4 A2 origin_type", E.ДОЗВОЛЕНІ_ПОХОДЖЕННЯ,
        токени(фенс_після(ТЕКСТ4, "Canonical field: `origin_type`")))

# A5 · effect_evidence_class
множини("5 A5 effect_evidence_class", E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ,
        токени(фенс_після(ТЕКСТ4, "Canonical field: `effect_evidence_class`")))

# A8 · transferability_state
множини("6 A8 transferability_state", E.ДОЗВОЛЕНІ_СТАНИ_ПЕРЕНОСУ,
        токени(фенс_після(ТЕКСТ4, "Canonical `transferability_state`:")))

# A9 · evidence_strength
множини("7 A9 evidence_strength", E.ДОЗВОЛЕНІ_СИЛИ_ДОКАЗУ,
        токени(фенс_після(ТЕКСТ4, "Canonical field: `evidence_strength`")))

# A10 · approval_state
множини("8 A10 approval_state", E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ,
        токени(фенс_після(ТЕКСТ4, "Canonical field: `approval_state`")))

# A11 · conflict_state
множини("9 A11 conflict_state", E.ДОЗВОЛЕНІ_СТАНИ_КОНФЛІКТУ,
        токени(фенс_після(ТЕКСТ4, "Canonical field: `conflict_state`")))

# A14 · grain
множини("10 A14 grain", E.ДОЗВОЛЕНІ_ЗЕРНА,
        токени(фенс_після(ТЕКСТ4, "Стартовий словник:")))

# Голого `CROP` у словнику зерна немає: Блок 3 §4 називає його рівнем
# АГРЕГАЦІЇ грошей, не зерном evidence-запису.
chk("11 голого CROP у зернах немає",
    "CROP" not in E.ДОЗВОЛЕНІ_ЗЕРНА,
    "агрегація Блоку 3 §4 не є зерном Блоку 4 A14")

# A15 · temporal_state
множини("12 A15 temporal_state", E.ДОЗВОЛЕНІ_СТАНИ_ЧАСУ,
        токени(фенс_після(ТЕКСТ4, "Окреме поле `temporal_state`:")))

# A16 · action_evidence_class
множини("13 A16 action_evidence_class", E.ДОЗВОЛЕНІ_КЛАСИ_ДІЇ,
        токени(фенс_після(ТЕКСТ4, "`action_evidence_class`:")))

# B1 · finding_state · Блок 1 §13 установив, Блок 4 повторює
док_знахідки = токени(фенс_після(
    ТЕКСТ4, "Block 1 уже встановив і це лишається нормативним:"))
множини("14 B1 finding_state (Блок 4)", E.ДОЗВОЛЕНІ_ЗНАХІДКИ, док_знахідки)
множини("15 finding_state той самий у Блоці 1 §13", E.ДОЗВОЛЕНІ_ЗНАХІДКИ,
        токени(фенс_після(ТЕКСТ1, "# 13. FINDING_STATE")))

# §B · таксономія відсутності
множини("16 §B таксономія відсутності", E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ,
        рядки_таблиці(ТЕКСТ4, "# B. MISSING / UNKNOWN TAXONOMY",
                      "## B1. FINDING STATE"))

# A15 · DROPPED_IN_TRANSFORMATION
chk("17 DROPPED_IN_TRANSFORMATION названий документом",
    "DROPPED_IN_TRANSFORMATION" in ТЕКСТ4
    and E.ProvenanceIncompleteReason.DROPPED_IN_TRANSFORMATION
    == "DROPPED_IN_TRANSFORMATION")

# E4 · рівно два класи з правом на гроші, прочитано з документа
# Мапа стоїть у ДРУГОМУ фенсі §E4: перший каже «ATTRIBUTED MONEY
# WITHOUT VALID EFFECT EVIDENCE = INVALID».
_мап = фенс_після(ТЕКСТ4, "# E4. MONEY EVIDENCE LINK", 2)
док_придатні = set(re.findall(r"^([A-Z_]+)\s+→ ATTRIBUTED_", _мап, re.M))
множини("18 E4 класи з правом на гроші",
        E.КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ, док_придатні)
chk("19 четвертого money-класу немає",
    len(E.КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ) == 2
    and "**Четвертий money evidence class не створюється.**" in ТЕКСТ4,
    "рівно 2, і документ це прямо каже")

# Блок 3 §9 · області ефекту названі документом (там вони прозою)
_обл = фенс_після(ТЕКСТ3, "**`effect_scope`** описує, що саме оцінено:")
chk("20 Блок 3 §9 називає чотири області ефекту",
    all(ф in _обл for ф in ("total effect", "direct effect",
                            "path-specific effect", "interaction effect"))
    and len(E.ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ) == 4,
    "рантайм має 4: %s" % " · ".join(sorted(E.ДОЗВОЛЕНІ_ОБЛАСТІ_ЕФЕКТУ)))

# §I1 · ЄДИНОГО `status` НЕМАЄ. Це перевіряється не вірою, а полями.
_поля = {f.name for f in dataclasses.fields(C.CanonicalClaim)}
chk("21 єдиного поля status не існує",
    "status" not in _поля and "state" not in _поля,
    "Блок 4 §I1 забороняє один універсальний status")

# Тип НЕ оголошується claim окремо — він БЕРЕТЬСЯ з реєстру. Розійтися
# нічому, бо другого оголошення не існує.
chk("22 semantic_type не є полем claim, а читанням реєстру",
    "semantic_type" not in _поля
    and isinstance(C.CanonicalClaim.semantic_type, property),
    "одна тожсамість типу, не дві")

# `PLANE` не існує як семантичний тип — ні в Блоці 1, ні в реєстрі.
chk("23 PLANE не є семантичним типом",
    "PLANE" not in R.ДОЗВОЛЕНІ_ТИПИ
    and "PLANE IS NOT A CANONICAL SEMANTIC ENTITY" in ТЕКСТ1)

# ── ДВА РІЗНІ СЛОВНИКИ ЗАТВЕРДЖЕННЯ · НЕ ЗЛИВАТИ ─────────────────────
#
# Блок 4 A10 описує затвердження ОДНОГО claim; `parameter_authority`
# описує, що про себе каже ДЖЕРЕЛО РОДИНИ ПАРАМЕТРІВ. `MIXED` означає
# «всередині різне» і ні до якого стану claim не зводиться.
chk("24 словники затвердження claim і параметра РІЗНІ",
    E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ != PA.ДОЗВОЛЕНІ_СТАНИ
    and "MIXED" not in E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ
    and "NOT_REVIEWED" not in PA.ДОЗВОЛЕНІ_СТАНИ,
    "claim: %d · параметр: %d · спільних: %s"
    % (len(E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ), len(PA.ДОЗВОЛЕНІ_СТАНИ),
       sorted(E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ & PA.ДОЗВОЛЕНІ_СТАНИ)))

chk("25 стани параметра й claim не взаємозамінні",
    PA.ApprovalState.MIXED not in E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ
    and PA.ApprovalState.DRAFT not in E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ
    and PA.ApprovalState.UNDECLARED not in E.ДОЗВОЛЕНІ_СТАНИ_ЗАТВЕРДЖЕННЯ
    and E.ApprovalState.NOT_REVIEWED not in PA.ДОЗВОЛЕНІ_СТАНИ
    and E.ApprovalState.REJECTED not in PA.ДОЗВОЛЕНІ_СТАНИ,
    "MIXED означає «всередині різне» і ні до якого стану claim не "
    "зводиться")


# ══ ЗЕЛЕНИЙ РОЗДІЛ · ПОВЕДІНКА ═══════════════════════════════════════

# `MISSING ≠ ZERO` структурно, а не на слово.
_нуль = E.NumericValue.known(0)
chk("26 справжній нуль лишається нулем",
    _нуль.is_known and _нуль.amount == decimal.Decimal(0),
    "нуль — валідний спостережений результат (B2)")

_невідомо = E.NumericValue.unknown(E.MissingReason.NOT_MEASURED)
chk("27 невідоме числа НЕ має",
    not _невідомо.is_known
    and _невідомо.amount_raw is None
    and _невідомо.missing_reason == E.MissingReason.NOT_MEASURED,
    "магічних -1 / 999 / 0 не існує")

chk("28 точність десяткова, не двійкова",
    E.NumericValue.known("0.1").amount * 3 == decimal.Decimal("0.3"),
    "леджер B6.3 зведе копійки точно")

# A13 · покриття
_покр = E.Coverage(numerator=10, denominator=23,
                   denominator_definition="поля з валідним протоколом ґрунту",
                   grain=E.Grain.FIELD, time_window="2021–2025")
chk("29 покриття несе популяцію, не лише відсоток",
    _покр.denominator_definition and _покр.grain == E.Grain.FIELD
    and abs(float(_покр.fraction) - 10 / 23) < 1e-12,
    "10 / 23 із названим знаменником; частка похідна")

# §H · відображення в три money-стани Блоку 3
chk("30 LOCAL_IDENTIFIED → ATTRIBUTED_LOCAL",
    E.block3_money_state(E.EffectEvidenceClass.LOCAL_IDENTIFIED)
    == E.Block3MoneyState.ATTRIBUTED_LOCAL)
chk("31 TRANSFERRED_EXTERNAL → ATTRIBUTED_TRANSFERRED",
    E.block3_money_state(E.EffectEvidenceClass.TRANSFERRED_EXTERNAL)
    == E.Block3MoneyState.ATTRIBUTED_TRANSFERRED)
chk("32 решта → NO_BOOKING (залишок UNATTRIBUTED)",
    all(E.block3_money_state(k) == E.Block3MoneyState.NO_BOOKING
        for k in (E.EffectEvidenceClass.ASSOCIATION_ONLY,
                  E.EffectEvidenceClass.RULE_ONLY,
                  E.EffectEvidenceClass.UNKNOWN_EFFECT,
                  E.EffectEvidenceClass.NOT_APPLICABLE)))

# A8 · `LIMITED_TRANSFER` за замовчуванням грошей НЕ дає
chk("33 переносність: право на гроші лише в двох станів",
    E.transferability_permits_money(E.TransferabilityState.DIRECT_MATCH)
    and E.transferability_permits_money(
        E.TransferabilityState.ACCEPTABLE_TRANSFER)
    and not E.transferability_permits_money(
        E.TransferabilityState.LIMITED_TRANSFER)
    and not E.transferability_permits_money(
        E.TransferabilityState.NOT_TRANSFERABLE)
    and not E.transferability_permits_money(
        E.TransferabilityState.UNASSESSED),
    "LIMITED_TRANSFER явного дозволу в контракті не має — і тут не має")

# A14 · будь-яка зміна зерна вимагає правила
chk("34 будь-яка зміна зерна вимагає правила",
    E.grain_transformation_required(E.Grain.ZONE, E.Grain.FIELD)
    and E.grain_transformation_required(E.Grain.FIELD, E.Grain.ZONE)
    and not E.grain_transformation_required(E.Grain.FIELD, E.Grain.FIELD),
    "поблажки «вниз можна» контракт не дає")


# ── СИНТЕТИЧНІ CLAIM ─────────────────────────────────────────────────
#
# Усе нижче — вигадані числа на вигаданому полі. Даних господарства тут
# немає: `ПОЛЕ` не є кодом поля, а рядком тесту.

ПОЛЕ = "synthetic-subject-1"
ЧАС = E.TemporalValidity(temporal_state=E.TemporalState.CURRENT_BY_RULE,
                         observed_at="2026-09-02")
БЕЗ_ЧАСУ = E.TemporalValidity(
    temporal_state=E.TemporalState.NOT_TIME_SENSITIVE)
МЕТОД = E.MethodProvenance(method_id=PA.MethodId.FIELD_FACTOR,
                           method_version="1.1",
                           parameter_id="field_factor_params",
                           parameter_version="1.1",
                           parameter_hash="0" * 16)
ДЖЕРЕЛО = E.SourceRef(source_id="synthetic-trial-1", source_kind="paper",
                      source_version="1979", location="FAO-33 табл. 1")


def експозиція(**kw):
    """Виміряний показник / стан. Claim A з Блоку 4 A4."""
    базово = dict(
        claim_id="c-exposure", canonical_id="indicator.ph_kcl",
        subject_id=ПОЛЕ, grain=E.Grain.FIELD,
        value=E.NumericValue.known("4.7"), unit="pH",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.DIRECT_MEASUREMENT,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.HIGH,
        strength_basis="лабораторний протокол",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.OWNER_APPROVED,
        temporal=ЧАС,
        limit="сам собою не встановлює втрати врожаю від кислотності")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


def перенесений_ефект(**kw):
    """Claim B: перенесений зовнішній причинний ефект."""
    перенос = kw.pop("перенос", E.TransferredEffect(
        source=ДЖЕРЕЛО, central=decimal.Decimal("-0.8"), unit="т/га",
        target_context="synthetic crop × synthetic zone",
        transferability_state=E.TransferabilityState.ACCEPTABLE_TRANSFER,
        local_exposure_reference="c-exposure",
        low=decimal.Decimal("-1.2"), high=decimal.Decimal("-0.4")))
    базово = dict(
        claim_id="c-effect", canonical_id="cause.soil_acidity_constraint",
        subject_id=ПОЛЕ, grain=E.Grain.FIELD_CROP_YEAR,
        value=E.NumericValue.known("-0.8"), unit="т/га",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.TRANSFERRED_BENCHMARK,
        effect_evidence_class=E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
        evidence_strength=E.EvidenceStrength.MODERATE,
        strength_basis="один зовнішній дослід, переносність прийнята",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.PROVISIONAL,
        temporal=БЕЗ_ЧАСУ,
        transferability_state=E.TransferabilityState.ACCEPTABLE_TRANSFER,
        transferred_effect=перенос,
        effect_scope=E.EffectScope.TOTAL,
        method=МЕТОД, source_refs=(ДЖЕРЕЛО,),
        input_claim_ids=("c-exposure",),
        exposure_claim_ids=("c-exposure",),
        grain_transformation_rule="поле → поле × культура × рік за сезоном",
        limit="оцінено з експозиції цього поля за зовнішнім ефектом")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


_експ = експозиція()
_еф = перенесений_ефект()

chk("35 виміряна експозиція будується й лишається виміром",
    _експ.origin_type == E.OriginType.DIRECT_MEASUREMENT
    and _експ.semantic_type == R.SemanticType.INDICATOR
    and _експ.historical_money_role == R.MoneyRole.NONE,
    "показник числа рахує, причинних грошей не володіє (Блок 1 §15)")

chk("36 причинний ефект — ОКРЕМИЙ запис, що посилається на експозицію",
    _еф.claim_id != _експ.claim_id
    and _еф.exposure_claim_ids == ("c-exposure",)
    and _еф.origin_type != _експ.origin_type,
    "A4: виміряна експозиція не робить ефект виміряним")

chk("37 придатний claim проходить гейти доказу",
    C.claim_permits_cause_money(_еф),
    "необхідна, не достатня умова — бронює леджер B6.3")

chk("38 набір із двох claims чистий",
    C.validate_claim_set([_експ, _еф]) == (),
    "родовід, зерно, експозиція — усе розвʼязане")

# A10 / §I2 · ЗАТВЕРДЖЕННЯ НЕ МІНЯЄ КЛАСУ ДОКАЗУ.
_відхилений = перенесений_ефект(approval_state=E.ApprovalState.REJECTED)
_не_переглянутий = перенесений_ефект(
    approval_state=E.ApprovalState.NOT_REVIEWED)
chk("39 approval_state не міняє класу доказу",
    _відхилений.effect_evidence_class == _еф.effect_evidence_class
    and _не_переглянутий.effect_evidence_class == _еф.effect_evidence_class
    and C.claim_permits_cause_money(_відхилений)
    == C.claim_permits_cause_money(_не_переглянутий)
    == C.claim_permits_cause_money(_еф),
    "APPROVED ≠ TRUE: право на гроші дає клас ефекту, не літера дозволу")

_слабкий = перенесений_ефект(evidence_strength=E.EvidenceStrength.LOW,
                            strength_basis="n = 4, ефект великий")
chk("40 evidence_strength не міняє класу доказу і права",
    _слабкий.effect_evidence_class
    == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL
    and C.claim_permits_cause_money(_слабкий),
    "A9: сила — підсумкова координата, не дозвіл; §I2 забороняє гейт "
    "по впевненості")

# A11 · КОНФЛІКТ ЛИШАЄТЬСЯ КОНФЛІКТОМ
_конфл = перенесений_ефект(
    conflict_state=E.ConflictState.BLOCKING_CONFLICT)
chk("41 блокувальний конфлікт лишається блокувальним",
    _конфл.conflict_state == E.ConflictState.BLOCKING_CONFLICT
    and not C.claim_permits_cause_money(_конфл)
    and _конфл.effect_evidence_class
    == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
    "клас доказу не знижується, але гроші блокуються (E5-36)")

_неблок = перенесений_ефект(
    conflict_state=E.ConflictState.NON_BLOCKING_CONFLICT)
chk("42 неблокувальний конфлікт не блокує",
    C.claim_permits_cause_money(_неблок),
    "A11: напрямково сумісні докази роботу не зупиняють")

# A15 · ЧАСОВА ЧИННІСТЬ ЗБЕРІГАЄТЬСЯ
chk("43 часова чинність збережена",
    _експ.temporal.observed_at == "2026-09-02"
    and _експ.temporal.temporal_state == E.TemporalState.CURRENT_BY_RULE,
    "дата не губиться в записі")

_старий = експозиція(
    claim_id="c-old",
    temporal=E.TemporalValidity(
        temporal_state=E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
        observed_at="2019-04-01"))
chk("44 старий вимір НЕ стає STALE сам собою",
    _старий.temporal.temporal_state
    == E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
    "E5-32: без правила чинності з джерела старість STALE не дає")

# §B · невідоме лишається невідомим
_не_міряно = експозиція(
    claim_id="c-unmeasured",
    value=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
    unit=None,
    data_state=E.DataState.NOT_MEASURED,
    finding_state=E.FindingState.UNKNOWN,
    origin_type=E.OriginType.UNKNOWN_ORIGIN,
    evidence_strength=E.EvidenceStrength.UNASSESSED,
    strength_basis=None,
    temporal=E.TemporalValidity(temporal_state=E.TemporalState.DATE_UNKNOWN))
chk("45 не виміряне лишається невідомим із причиною",
    _не_міряно.missing_reason == E.MissingReason.NOT_MEASURED
    and _не_міряно.finding_state == E.FindingState.UNKNOWN
    and not _не_міряно.value.is_known,
    "B1: UNKNOWN пояснюється причиною, не нулем")

# B4 · замало даних — твердження про інструмент, не про поле
_замало = експозиція(
    claim_id="c-insufficient",
    value=E.NumericValue.unknown(E.MissingReason.INSUFFICIENT_SAMPLE),
    unit=None,
    data_state=E.DataState.INSUFFICIENT_SAMPLE,
    finding_state=E.FindingState.UNKNOWN,
    origin_type=E.OriginType.OBSERVED_RECORD,
    evidence_strength=E.EvidenceStrength.UNASSESSED, strength_basis=None)
chk("46 INSUFFICIENT_SAMPLE → finding UNKNOWN",
    _замало.finding_state == E.FindingState.UNKNOWN,
    "E5-8, E5-9")

# §C · сигнал із великим контрастом причинним ефектом не стає
_сигнал = C.CanonicalClaim(
    claim_id="c-signal", canonical_id="signal.crop_field_mismatch",
    subject_id=ПОЛЕ, grain=E.Grain.FIELD_CROP,
    value=E.NumericValue.known("-0.31"), unit="індекс",
    data_state=E.DataState.AVAILABLE,
    finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.LOCAL_ASSOCIATION,
    effect_evidence_class=E.EffectEvidenceClass.ASSOCIATION_ONLY,
    evidence_strength=E.EvidenceStrength.LOW,
    strength_basis="контраст без причинної ідентифікації",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
    method=МЕТОД, input_claim_ids=("c-exposure",),
    grain_transformation_rule="поле → поле × культура",
    limit="патерн урожаю, не механізм")
chk("47 сигнал несе асоціацію і нуль права на гроші",
    not C.claim_permits_cause_money(_сигнал)
    and _сигнал.historical_money_role == R.MoneyRole.NONE
    and E.block3_money_state(_сигнал.effect_evidence_class)
    == E.Block3MoneyState.NO_BOOKING,
    "Блок 3 §22: сигнал показує, ДЕ шукати причину")

# §C · порушення за правилом
_порушення = C.CanonicalClaim(
    claim_id="c-violation", canonical_id="violation.crop_return_interval",
    subject_id=ПОЛЕ, grain=E.Grain.FIELD_CROP_YEAR,
    value=E.NumericValue.known(2), unit="сезонів",
    data_state=E.DataState.AVAILABLE,
    finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.NORMATIVE_RULE,
    effect_evidence_class=E.EffectEvidenceClass.RULE_ONLY,
    evidence_strength=E.EvidenceStrength.UNASSESSED,
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.OWNER_APPROVED, temporal=БЕЗ_ЧАСУ,
    limit="порушення правила не є доведеною втратою врожаю")
chk("48 RULE_ONLY права на причинні гроші не дає",
    not C.claim_permits_cause_money(_порушення)
    and _порушення.semantic_type == R.SemanticType.VIOLATION,
    "E5-51")

# A16 · доказ дії — окрема вісь, не успадкування
chk("49 клас доказу дії — окремий словник",
    E.ДОЗВОЛЕНІ_КЛАСИ_ДІЇ.isdisjoint(E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ),
    "CAUSE_EVIDENCE не копіюється в ACTION_EVIDENCE (E5-43)")

# D01 §12 · провенанс протягується, значень параметрів не копіює
chk("50 провенанс методу посилається на авторитет, не копіює значень",
    _еф.method.parameter_id in PA.parameter_ids()
    and not any("=" in str(v) for v in
                (_еф.method.parameter_version, _еф.method.parameter_hash)),
    "parameter_authority лишається єдиним джерелом значень")

_прогін = E.RunProvenance(
    run_id="synthetic-run-1", product_code_sha="0" * 40,
    data_snapshot="synthetic-snapshot", cohort="synthetic-cohort",
    time_window="2021–2025", valuation_method="revenue-gap",
    price_source="synthetic-price-list", price_date="2026-09-20")
chk("51 провенанс прогону несе контур оцінювання",
    _прогін.has_valuation and _прогін.run_id,
    "Блок 3 §5: число без валюти й дати ціни — не число")


# ══ ЧЕРВОНИЙ РОЗДІЛ · ЩО МУСИТЬ ВПАСТИ ═══════════════════════════════

червоний("невідомий канонічний ID у claim",
         lambda: експозиція(canonical_id="indicator.вигадана"),
         R.UnknownCanonicalId)

червоний("невідомий семантичний тип у фільтрі реєстру",
         lambda: R.entities_by_type("PLANE"), ValueError)

червоний("значення поза словником (data_state)",
         lambda: експозиція(data_state="ЧАСТКОВО"), E.InvalidEvidenceState)

червоний("зерно поза словником",
         lambda: експозиція(grain="FIELD_MONTH"), E.InvalidEvidenceState)


def _мутація_claim():
    """Claim — свідчення. Редагувати його після побудови не можна."""
    _еф.effect_evidence_class = E.EffectEvidenceClass.LOCAL_IDENTIFIED  # noqa


червоний("мутація класу доказу в claim", _мутація_claim,
         dataclasses.FrozenInstanceError)


def _мутація_величини():
    _невідомо.amount_raw = decimal.Decimal(0)  # noqa


червоний("мутація невідомої величини", _мутація_величини,
         dataclasses.FrozenInstanceError)

червоний("unknown → 0 при читанні числа",
         lambda: E.NumericValue.unknown(E.MissingReason.NOT_MEASURED).amount,
         E.UnknownValueError)

червоний("невідоме без причини",
         lambda: E.NumericValue(None, None), E.InvalidEvidenceState)

червоний("причина відсутності поза словником",
         lambda: E.NumericValue.unknown("НЕМА_ТА_Й_НЕ_БУЛО"),
         E.InvalidEvidenceState)

червоний("невідома величина з відомим числом у claim",
         lambda: експозиція(
             value=E.NumericValue.known("4.7"),
             data_state=E.DataState.NOT_MEASURED,
             origin_type=E.OriginType.UNKNOWN_ORIGIN,
             finding_state=E.FindingState.UNKNOWN,
             missing_reason=E.MissingReason.NOT_MEASURED),
         C.ClaimError)

# МОДЕЛЬ ≠ ВИМІР · оцінка ефекту не вдягає прямого виміру
червоний("LOCAL_IDENTIFIED із походженням DIRECT_MEASUREMENT",
         lambda: перенесений_ефект(
             effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
             origin_type=E.OriginType.DIRECT_MEASUREMENT,
             transferability_state=None, transferred_effect=None,
             source_refs=()),
         C.ClaimError)

червоний("NOT_MEASURED разом із DIRECT_MEASUREMENT",
         lambda: експозиція(
             value=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
             unit=None, data_state=E.DataState.NOT_MEASURED,
             finding_state=E.FindingState.UNKNOWN),
         C.ClaimError)

# АСОЦІАЦІЯ НЕ ПІДІЙМАЄТЬСЯ ДО ПРИЧИННОГО ЕФЕКТУ
червоний("LOCAL_ASSOCIATION підіймається до LOCAL_IDENTIFIED",
         lambda: C.CanonicalClaim(
             claim_id="c-bad", canonical_id="cause.soil_acidity_constraint",
             subject_id=ПОЛЕ, grain=E.Grain.FIELD_CROP_YEAR,
             value=E.NumericValue.known("-0.8"), unit="т/га",
             data_state=E.DataState.AVAILABLE,
             finding_state=E.FindingState.PRESENT,
             origin_type=E.OriginType.LOCAL_ASSOCIATION,
             effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
             evidence_strength=E.EvidenceStrength.LOW, strength_basis="rho",
             conflict_state=E.ConflictState.NO_CONFLICT,
             approval_state=E.ApprovalState.PROVISIONAL, temporal=БЕЗ_ЧАСУ,
             effect_scope=E.EffectScope.TOTAL, method=МЕТОД,
             input_claim_ids=("c-exposure",),
             exposure_claim_ids=("c-exposure",),
             grain_transformation_rule="поле → поле × культура × рік"),
         C.ClaimError)

# `RULE_ONLY` НЕ ВДЯГАЄ ЛОКАЛЬНОГО ЕФЕКТУ
червоний("RULE_ONLY маскується під LOCAL_IDENTIFIED",
         lambda: перенесений_ефект(
             effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
             origin_type=E.OriginType.NORMATIVE_RULE,
             transferability_state=None, transferred_effect=None,
             source_refs=()),
         C.ClaimError)

червоний("RULE_ONLY із походженням моделі",
         lambda: C.CanonicalClaim(
             claim_id="c-bad2",
             canonical_id="violation.crop_return_interval",
             subject_id=ПОЛЕ, grain=E.Grain.FIELD_CROP_YEAR,
             value=E.NumericValue.known(2), unit="сезонів",
             data_state=E.DataState.AVAILABLE,
             finding_state=E.FindingState.PRESENT,
             origin_type=E.OriginType.MODELLED_ESTIMATE,
             effect_evidence_class=E.EffectEvidenceClass.RULE_ONLY,
             evidence_strength=E.EvidenceStrength.UNASSESSED,
             conflict_state=E.ConflictState.NO_CONFLICT,
             approval_state=E.ApprovalState.OWNER_APPROVED,
             temporal=БЕЗ_ЧАСУ, method=МЕТОД,
             input_claim_ids=("c-exposure",)),
         C.ClaimError)

# ТІЛЬКИ `CAUSE` МАЄ ПРАВО НЕСТИ ПРИДАТНИЙ КЛАС ЕФЕКТУ
for _ід, _підпис in (("signal.crop_field_mismatch", "сигнал"),
                     ("indicator.ph_kcl", "показник"),
                     ("state.soil_acidity", "стан"),
                     ("exposure.dry_start", "експозиція"),
                     ("practice.sowing_date", "практика"),
                     ("violation.moa_rotation_rule", "порушення"),
                     ("action.liming", "дія"),
                     ("force.soil", "сила")):
    червоний("%s із класом TRANSFERRED_EXTERNAL" % _підпис,
             (lambda ід=_ід: перенесений_ефект(canonical_id=ід)),
             C.ClaimError)

# `NO_SIGNAL` ≠ НУЛЬ ЕФЕКТУ
червоний("NO_SIGNAL_DETECTED як нульовий ефект",
         lambda: перенесений_ефект(
             value=E.NumericValue.known(0),
             effect_evidence_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
             origin_type=E.OriginType.DERIVED_CALCULATION,
             missing_reason=E.MissingReason.NO_SIGNAL_DETECTED,
             transferability_state=None, transferred_effect=None,
             source_refs=(), effect_scope=None, exposure_claim_ids=()),
         C.ClaimError)

червоний("INSUFFICIENT_SAMPLE поданий як NO_SIGNAL_DETECTED",
         lambda: експозиція(
             value=E.NumericValue.unknown(
                 E.MissingReason.NO_SIGNAL_DETECTED),
             unit=None, data_state=E.DataState.INSUFFICIENT_SAMPLE,
             finding_state=E.FindingState.UNKNOWN,
             origin_type=E.OriginType.OBSERVED_RECORD,
             evidence_strength=E.EvidenceStrength.UNASSESSED,
             strength_basis=None),
         C.ClaimError)

червоний("INSUFFICIENT_SAMPLE із знахідкою PRESENT",
         lambda: експозиція(
             value=E.NumericValue.unknown(
                 E.MissingReason.INSUFFICIENT_SAMPLE),
             unit=None, data_state=E.DataState.INSUFFICIENT_SAMPLE,
             finding_state=E.FindingState.PRESENT),
         C.ClaimError)

червоний("VERIFIED_ABSENT без покриття",
         lambda: експозиція(
             value=E.NumericValue.known("6.4"),
             finding_state=E.FindingState.ABSENT,
             missing_reason=E.MissingReason.VERIFIED_ABSENT),
         C.ClaimError)

# ПОКРИТТЯ
червоний("покриття з нульовим знаменником",
         lambda: E.Coverage(1, 0, "популяція", E.Grain.FIELD),
         E.InvalidEvidenceState)
червоний("покриття з чисельником більшим за знаменник",
         lambda: E.Coverage(24, 23, "популяція", E.Grain.FIELD),
         E.InvalidEvidenceState)
червоний("покриття без визначення знаменника",
         lambda: E.Coverage(10, 23, "   ", E.Grain.FIELD),
         E.InvalidEvidenceState)

# ПЕРЕНЕСЕНИЙ ЕФЕКТ
червоний("перенесений ефект без локальної експозиції в джерелі",
         lambda: E.TransferredEffect(
             source=ДЖЕРЕЛО, central=decimal.Decimal("-0.8"), unit="т/га",
             target_context="synthetic",
             transferability_state=E.TransferabilityState.DIRECT_MATCH,
             local_exposure_reference=""),
         E.InvalidEvidenceState)

червоний("перенесений причинний claim без exposure_claim_ids",
         lambda: перенесений_ефект(exposure_claim_ids=()),
         C.ClaimError)

червоний("TRANSFERRED_EXTERNAL без структури перенесеного ефекту",
         lambda: перенесений_ефект(transferred_effect=None),
         C.ClaimError)

червоний("TRANSFERRED_EXTERNAL без джерела",
         lambda: перенесений_ефект(source_refs=()), C.ClaimError)

червоний("переносність claim розходиться з переносом",
         lambda: перенесений_ефект(
             transferability_state=E.TransferabilityState.DIRECT_MATCH),
         C.ClaimError)

червоний("придатний claim без effect_scope",
         lambda: перенесений_ефект(effect_scope=None), C.ClaimError)

червоний("похідне походження без методу",
         lambda: перенесений_ефект(method=None), C.ClaimError)

червоний("похідне походження без батьківських claims",
         lambda: перенесений_ефект(input_claim_ids=()), C.ClaimError)

червоний("STALE_BY_RULE без правила чинності",
         lambda: E.TemporalValidity(
             temporal_state=E.TemporalState.STALE_BY_RULE,
             observed_at="2019-04-01"),
         E.InvalidEvidenceState)

червоний("DATE_UNKNOWN разом із датою",
         lambda: E.TemporalValidity(
             temporal_state=E.TemporalState.DATE_UNKNOWN,
             observed_at="2019-04-01"),
         E.InvalidEvidenceState)

червоний("втрачений провенанс названий DATE_UNKNOWN",
         lambda: E.TemporalValidity(
             temporal_state=E.TemporalState.DATE_UNKNOWN,
             provenance_incomplete_reason=(
                 E.ProvenanceIncompleteReason.DROPPED_IN_TRANSFORMATION)),
         E.InvalidEvidenceState)

червоний("сила доказу без підстави",
         lambda: експозиція(evidence_strength=E.EvidenceStrength.HIGH,
                            strength_basis=None),
         C.ClaimError)

червоний("переносність оголошена без переносу",
         lambda: експозиція(
             transferability_state=E.TransferabilityState.DIRECT_MATCH),
         C.ClaimError)

червоний("дубль claim_id у наборі",
         lambda: C.build_claim_index([_експ, експозиція()]),
         C.DuplicateClaimId)


def _вставка_в_покажчик():
    """Покажчик claims незмінний знадвору."""
    C.build_claim_index([_експ])["c-hack"] = None  # noqa


червоний("вставка в незмінний покажчик claims", _вставка_в_покажчик,
         TypeError)

# ── ЧЕРВОНІ КОНТРОЛІ НА НАБІР · родовід ──────────────────────────────

_нема_батька = C.validate_claim_set([перенесений_ефект()])
chk("RED ефект без батька в наборі ловиться",
    any("батьківського claim" in b for b in _нема_батька),
    "біди: %d" % len(_нема_батька))

# ТИХЕ ПІДВИЩЕННЯ ЗЕРНА
_без_правила = C.validate_claim_set(
    [експозиція(grain=E.Grain.ZONE),
     перенесений_ефект(grain_transformation_rule=None)])
chk("RED тихе підвищення зерна ловиться",
    any("grain_transformation_rule" in b for b in _без_правила),
    "зона → поле × культура × рік без правила")

# ЕКСПОЗИЦІЯ НЕВІДОМА → ПРИЧИННИХ ГРОШЕЙ ПОЛЯ НЕМАЄ
_невідома_експ = C.validate_claim_set([
    експозиція(value=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
               unit=None, data_state=E.DataState.NOT_MEASURED,
               finding_state=E.FindingState.UNKNOWN,
               origin_type=E.OriginType.UNKNOWN_ORIGIN,
               evidence_strength=E.EvidenceStrength.UNASSESSED,
               strength_basis=None,
               temporal=E.TemporalValidity(
                   temporal_state=E.TemporalState.DATE_UNKNOWN)),
    перенесений_ефект()])
chk("RED перенесений ефект без ВІДОМОЇ локальної експозиції ловиться",
    any("невідома" in b or "UNKNOWN" in b for b in _невідома_експ),
    "E5-22: зовнішній ефект + невиміряне поле = атрибуції немає")

# ВТРАЧЕНА ДАТА БАТЬКА
_втрачена_дата = C.validate_claim_set([
    експозиція(),
    перенесений_ефект(temporal=E.TemporalValidity(
        temporal_state=E.TemporalState.DATE_UNKNOWN))])
chk("RED дата батька, втрачена дитиною, ловиться",
    any("DROPPED_IN_TRANSFORMATION" in b for b in _втрачена_дата),
    "A15: це PROVENANCE_INCOMPLETE, не «джерело не мало дати»")

# ДУБЛЬ ТОГО САМОГО `effect_scope`
_дубль_області = C.validate_claim_set([
    експозиція(),
    перенесений_ефект(),
    перенесений_ефект(
        claim_id="c-effect-local",
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
        transferability_state=None, transferred_effect=None,
        source_refs=())])
chk("RED локальна й перенесена оцінка того самого scope ловиться",
    any("effect_scope" in b for b in _дубль_області),
    "Блок 3 §19: одна оцінка primary, решта support / validation")

# Справжні записи після червоного розділу не змінились.
chk("RED синтетичні побудови не зачепили реєстру",
    len(R.canonical_ids()) == 238
    and _еф.effect_evidence_class == E.EffectEvidenceClass.TRANSFERRED_EXTERNAL
    and not _невідомо.is_known,
    "реєстр 238 · claim незмінний · невідоме досі невідоме")



# ══ МУТАЦІЙНІ КОНТРОЛІ · B6.V-R1 §6 ══════════════════════════════════
#
# Канарка тут не потрібна: усі ворота на документі — або порівняння
# МНОЖИН (порожній розбір робить «лишнє» цілим словником і валить ворота),
# або перевірка НАЯВНОСТІ фрази (порожній текст валить її сам). Потрібен
# доказ зубів. Мутується КОПІЯ тексту в памʼяті; Блок 4 не торканий.

def мутація(назва, умова_на_мутанті, що_зіпсовано):
    chk("MUT %s" % назва, not умова_на_мутанті, що_зіпсовано)


def _паритет(txt, анкер, словник, номер=1):
    """Та сама логіка воріт паритету, але як функція ТЕКСТУ."""
    док = токени(фенс_після(txt, анкер, номер))
    return bool(док) and not (set(словник) - док) and not (док - set(словник))


_АНКЕР_ЕФЕКТУ = "Canonical field: `effect_evidence_class`"
_АНКЕР_ЗЕРНА = "Стартовий словник:"

chk("MUT справжній Блок 4 дає паритет",
    _паритет(ТЕКСТ4, _АНКЕР_ЕФЕКТУ, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ)
    and _паритет(ТЕКСТ4, _АНКЕР_ЗЕРНА, E.ДОЗВОЛЕНІ_ЗЕРНА),
    "класи ефекту й зерна збігаються до одного значення")

мутація("порожній Блок 4 ловиться",
        _паритет("", _АНКЕР_ЕФЕКТУ, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ),
        "ТЕКСТ4 → порожній рядок")
мутація("Блок 4 без анкера поля ловиться",
        _паритет(ТЕКСТ4.replace(_АНКЕР_ЕФЕКТУ, "Canonical field: `xxx`"),
                 _АНКЕР_ЕФЕКТУ, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ),
        "прибрано анкер поля effect_evidence_class")
мутація("прибраний клас ефекту в копії ловиться",
        _паритет(ТЕКСТ4.replace("RULE_ONLY", "RULE_BASED"),
                 _АНКЕР_ЕФЕКТУ, E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ),
        "RULE_ONLY → RULE_BASED у КОПІЇ: лічба та сама, множина інша")
мутація("прибране зерно в копії ловиться",
        _паритет(ТЕКСТ4.replace("FIELD_CROP_YEAR", "FIELD_CROP_SEASON"),
                 _АНКЕР_ЗЕРНА, E.ДОЗВОЛЕНІ_ЗЕРНА),
        "FIELD_CROP_YEAR → FIELD_CROP_SEASON у КОПІЇ")

# Перевірки НАЯВНОСТІ фрази: порожній текст мусить їх валити.
мутація("порожній Блок 1 валить перевірку наявності",
        "PLANE IS NOT A CANONICAL SEMANTIC ENTITY" in "",
        "ТЕКСТ1 → порожній рядок")
мутація("порожній Блок 3 валить перевірку областей ефекту",
        all(ф in фенс_після("", "**`effect_scope`** описує, що саме оцінено:")
            for ф in ("total effect", "direct effect")),
        "ТЕКСТ3 → порожній рядок")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА КАНОНІЧНИХ CLAIMS І РАНТАЙМУ ДОКАЗУ · B6.2")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-56s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
print("  словники Блоку 4: data_state %d · origin_type %d · effect %d · "
      "grain %d" % (len(E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ), len(E.ДОЗВОЛЕНІ_ПОХОДЖЕННЯ),
                    len(E.ДОЗВОЛЕНІ_КЛАСИ_ЕФЕКТУ), len(E.ДОЗВОЛЕНІ_ЗЕРНА)))
print("  придатні до грошей класи ефекту: %s"
      % " · ".join(sorted(E.КЛАСИ_ЕФЕКТУ_З_ПРАВОМ_НА_ГРОШІ)))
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
print("ЗЕЛЕНО · словники збігаються з Блоком 4 до одного значення, "
      "координати не зливаються")
sys.exit(0)
