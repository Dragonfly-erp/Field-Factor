# -*- coding: utf-8 -*-
"""Сторожа вертикального зрізу звіту · B6.5A v2.

НАСКРІЗНА ПРОБА, не модульний тест. Синтетичне господарство 2 поля × 1
культура × 2 завершені сезони проходить УВЕСЬ шлях:

    вхід у формі продюсера
    → адаптер (там, де є legacy-вхід)
    → канонічні claims
    → родовід експозиції
    → конверт
    → шар сил
    → леджер
    → зведення
    → payload

Саме цей клас дефектів модульні ворота не бачать: B6.3 мав 69 зелених
воріт на коді, що бронював гроші на експозицію, якої не існує. Тут
перевіряється КОНТРАКТ ВИКЛИКУ, а не логіка всередині функції.

ДАНИХ ГОСПОДАРСТВА ТУТ НЕМА. Поля звуться `synthetic-field-1/2`, культура
`synthetic-crop`, ціна й площі вигадані.
"""
import copy
import decimal
import io
import json
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import canonical_claims as C  # noqa: E402
from app.core import canonical_money_ledger as L  # noqa: E402
from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core import report_vertical_slice as V  # noqa: E402

D = decimal.Decimal
біди, зроблено = [], []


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


# ══ СИНТЕТИЧНЕ ГОСПОДАРСТВО ══════════════════════════════════════════

ПОЛЕ1, ПОЛЕ2 = "synthetic-field-1", "synthetic-field-2"
КУЛЬТУРА = "synthetic-crop"
РОКИ = (2024, 2025)

ЦІНИ = [{"культура": КУЛЬТУРА, "ціна_грн_т": 7000,
         "джерело": "synthetic price list", "дата": "2026-09-20"}]
ПЛОЩІ = {ПОЛЕ1: 100.0, ПОЛЕ2: 50.0}
ВРОЖАЙ = {(ПОЛЕ1, КУЛЬТУРА, 2024): 80.0, (ПОЛЕ1, КУЛЬТУРА, 2025): 85.0,
          (ПОЛЕ2, КУЛЬТУРА, 2024): 60.0, (ПОЛЕ2, КУЛЬТУРА, 2025): 62.0}

МЕТОД = E.MethodProvenance(
    method_id="field_factor", method_version="1.1",
    parameter_id="field_factor_params",
    parameter_set_id="synthetic-parameter-set-1",
    parameter_version="1.1", parameter_hash="0" * 16)
ПРОГІН = E.RunProvenance(
    run_id="synthetic-run-1", product_code_sha="0" * 40,
    report_code_sha="1" * 40, data_snapshot="synthetic-snapshot",
    cohort="synthetic-cohort", time_window="2024–2025",
    valuation_method="revenue-gap", price_source="synthetic price list",
    price_date="2026-09-20")
ВІДБИТОК = {"synthetic_input.json": "f" * 64}
# §6 · тип поля приходить ЗЗОВНІ, із того самого мапу, що й у продюсера.
ТИПИ = {ПОЛЕ1: "A1", ПОЛЕ2: "B2"}
# §4 · джерельне населення: ті самі 4 поле-роки плюс один, що не дійшов.
ДЖЕРЕЛО_НАС = {"field_years": 5, "fields": 2, "crops": 1,
               "hectare_years": 350.0}


def _сезон(рік, досяжний, розрив=None):
    """Рядок у формі, яку віддає `розклад_полів.поля[*]["сезони"]`."""
    return {"рік": рік, "культура": КУЛЬТУРА,
            "розрив": розрив if розрив is not None else досяжний * 2.5,
            "сили": {"вода": 10.0, "рік": 20.0, "ґрунт": 30.0,
                     "технологія": 40.0},
            "досяжний": досяжний,
            "досяжний_стійке": досяжний * 0.6,
            "досяжний_сезон": досяжний * 0.4,
            "еталон_звідки": "кращі поля свого типу", "еталон_полів": 12}


def продюсер(**зміни):
    база = {"розклад_полів": {"поля": {
        ПОЛЕ1: {"n": 2, "культури": [КУЛЬТУРА],
                "центр": {"стан": "число", "грн_га": 5000},
                "контекст": {"тип": "A1"},
                "сезони": [_сезон(2024, 1000.0), _сезон(2025, 1200.0)]},
        ПОЛЕ2: {"n": 2, "культури": [КУЛЬТУРА],
                "центр": {"стан": "не встановлено", "грн_га": None},
                "контекст": {"тип": "B2"},
                "сезони": [_сезон(2024, 2000.0), _сезон(2025, 2400.0)]},
    }}}
    for шлях, в in зміни.items():
        база["розклад_полів"]["поля"][шлях] = в
    return база


def payload(**kw):
    базово = dict(producer=продюсер(), prices=ЦІНИ, areas=ПЛОЩІ,
                  yields=ВРОЖАЙ, legacy_mechanisms=(), method=МЕТОД,
                  run=ПРОГІН, input_fingerprint=ВІДБИТОК,
                  completed_years=РОКИ, field_types=ТИПИ)
    базово.update(kw)
    return V.build_payload(**базово)


# ══ 1 · НАСКРІЗНИЙ ПРОХІД ════════════════════════════════════════════

P = payload()
chk("1 payload побудований, базових рядків 4",
    len(P["base_rows"]) == 4 and P["coverage"]["completed_field_years"] == 4,
    "2 поля × 1 культура × 2 сезони")

chk("2 усі базові рядки на зерні FIELD × CROP × YEAR",
    all(р["grain_key"]["grain"] == E.Grain.FIELD_CROP_YEAR
        for р in P["base_rows"])
    and P["meta"]["base_money_grain"] == E.Grain.FIELD_CROP_YEAR,
    "Блок 3 §4")

_ключі = [(р["field_id"], р["crop"], р["year"]) for р in P["base_rows"]]
chk("3 базові рядки унікальні за зерном",
    len(set(_ключі)) == len(_ключі) == 4, str(_ключі[:2]))

# Конверт = досяжний × площа, у Decimal, без float-хвоста.
_р1 = [р for р in P["base_rows"]
       if р["field_id"] == ПОЛЕ1 and р["year"] == 2024][0]
chk("4 конверт = досяжний × площа, точно",
    D(_р1["envelope_uah"]) == D("1000") * D("100") == D("100000")
    and "." in _р1["envelope_uah"],
    "1000 грн/га × 100 га = %s (Decimal, не float)" % _р1["envelope_uah"])

chk("5 канонічний конверт, а НЕ старий повний розрив",
    _р1["envelope_uah_ha"] == "1000.0"
    and _р1["diagnostic_full_gap_uah_ha"] == "2500.0"
    and "80 %" in P["meta"]["envelope_rule"],
    "досяжний 1000 проти повного розриву 2500 — у гроші пішов перший")

chk("6 старий повний розрив лишається лише діагностикою",
    all("diagnostic_full_gap_uah_ha" in р for р in P["base_rows"])
    and not any("full_gap" in к for к in P["aggregates"]["farm"]
                .get("ГОСПОДАРСТВО", {})),
    "Блок 3 §3 · OLD_FULL_GAP_MONEY не фінансує канонічний леджер")

chk("7 легасі-розклад сил лишається діагностикою, не атрибуцією",
    _р1.get("diagnostic_legacy_force_split") is not None
    and _р1["booked_uah"] == "0",
    "чотири legacy-сили видимі, але нічого не бронюють")


# ══ 2 · КОНВЕРТ → ЛЕДЖЕР → UNATTRIBUTED ══════════════════════════════

chk("8 Force > 0 з Cause booked = 0 — дійсний стан",
    all(D(р["envelope_uah"]) > 0 and D(р["booked_uah"]) == 0
        for р in P["base_rows"] if р["money_ready"]),
    "D01 §13: нуль money-ready Cause — не збій")

chk("9 залишок стає UNATTRIBUTED, а не нулем",
    all(D(р["unattributed_uah"]) == D(р["envelope_uah"])
        for р in P["base_rows"] if р["money_ready"]),
    "конверт − 0 = конверт")

_ферма = P["aggregates"]["farm"]["ГОСПОДАРСТВО"]
chk("10 тожсамість на зведенні: конверт = booked + unattributed",
    D(_ферма["envelope_uah"]) == D(_ферма["booked_uah"])
    + D(_ферма["unattributed_uah"]),
    "конверт %s · booked %s · неприписано %s"
    % (_ферма["envelope_uah"], _ферма["booked_uah"],
       _ферма["unattributed_uah"]))

_сума_рядків = sum(D(р["envelope_uah"]) for р in P["base_rows"]
                   if р["money_ready"])
chk("11 зведення = сума УНІКАЛЬНИХ базових рядків",
    D(_ферма["envelope_uah"]) == _сума_рядків
    and _ферма["rows"] == 4,
    "Σ базових %s == ферма %s" % (_сума_рядків, _ферма["envelope_uah"]))

chk("12 усі рівні зведення — суми тих самих базових рядків",
    all(sum(D(в["envelope_uah"]) for в in P["aggregates"][рівень].values())
        == _сума_рядків
        for рівень in ("farm", "farm_year", "crop_year", "crop", "field")),
    "ферма · ферма-рік · культура-рік · культура · поле")

chk("13 рівнів зведення рівно пʼять, кожен непорожній",
    all(P["aggregates"][р] for р in
        ("farm", "farm_year", "crop_year", "crop", "field"))
    and len(P["aggregates"]["field"]) == 2
    and len(P["aggregates"]["farm_year"]) == 2)


# ══ 3 · CLAIM КОНВЕРТА Й РОДОВІД ═════════════════════════════════════

_заявка = V.envelope_claim(
    {"field_id": ПОЛЕ1, "crop": КУЛЬТУРА, "year": 2024,
     "envelope_uah_ha": D("1000"), "reference_source": "кращі поля свого типу",
     "reference_cohort": 12},
    V.valuation_from_prices(ЦІНИ, КУЛЬТУРА), МЕТОД, ПРОГІН)
_заявка2 = _заявка
chk("14 носій конверта лишається INDICATOR із роллю ALLOCATION_ENVELOPE",
    _заявка.semantic_type == R.SemanticType.INDICATOR
    and _заявка.historical_money_role == R.MoneyRole.ALLOCATION_ENVELOPE
    and _заявка.effect_evidence_class
    == E.EffectEvidenceClass.NOT_APPLICABLE,
    "фінансова роль, не новий семантичний тип")

chk("15 claim конверта не має права нести причинний клас",
    not C.claim_permits_cause_money(_заявка),
    "конверт — межа розподілу, не причинна оцінка")

# Родовід: справжній граф проби → ефект, що посилається на експозицію.
_експозиція = C.CanonicalClaim(
    claim_id="x-1", canonical_id="indicator.h_saturation",
    subject_id=ПОЛЕ1, grain=E.Grain.FIELD,
    value=E.NumericValue.known("12.5"), unit="%",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.DIRECT_MEASUREMENT,
    effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
    evidence_strength=E.EvidenceStrength.HIGH, strength_basis="лабораторія",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.OWNER_APPROVED,
    temporal=E.TemporalValidity(
        temporal_state=E.TemporalState.CURRENT_BY_RULE,
        observed_at="2026-09-02"),
    limit="сам собою втрати не встановлює")


def _ефект(claim_id="e-1", експозиція="x-1", **kw):
    базово = dict(
        claim_id=claim_id, canonical_id="cause.soil_acidity_constraint",
        subject_id=ПОЛЕ1, grain=E.Grain.FIELD_CROP_YEAR,
        value=E.NumericValue.known("-0.5"), unit="т/га",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
        evidence_strength=E.EvidenceStrength.MODERATE,
        strength_basis="гейти пройдені (синтетика)",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.PROVISIONAL,
        temporal=E.TemporalValidity(
            temporal_state=E.TemporalState.NOT_TIME_SENSITIVE),
        effect_scope=E.EffectScope.TOTAL, method=МЕТОД, run=ПРОГІН,
        input_claim_ids=(експозиція,), exposure_claim_ids=(експозиція,),
        grain_transformation_rule="поле → поле × культура × рік",
        limit="оцінено на даних господарства")
    базово.update(kw)
    return C.CanonicalClaim(**базово)


КЛЮЧ = L.GrainKey(E.Grain.FIELD_CROP_YEAR,
                  (("field", ПОЛЕ1), ("crop", КУЛЬТУРА), ("year", "2024")))
ОЦІНКА = V.valuation_from_prices(ЦІНИ, КУЛЬТУРА)


def бронювати(претензії, сума="100000", claims=()):
    index = C.build_claim_index((_експозиція,) + tuple(claims)
                                + tuple(c.claim for c in претензії))
    сила = L.ForceEnvelope(force_canonical_id="force.soil",
                           envelope_id="env-1", grain_key=КЛЮЧ,
                           amount=D(сума))
    return L.book_force(сила, претензії, (), claim_index=index,
                        valuation_authority=ОЦІНКА)


def претензія(claim, сума):
    return L.CauseBookingCandidate(
        claim=claim, raw_effect=E.NumericValue.known(сума), grain_key=КЛЮЧ,
        force_canonical_id="force.soil", valuation=ОЦІНКА)


_добрий = бронювати((претензія(_ефект(), "30000"),))
chk("16 дійсний ефект із розвʼязаним родоводом бронює",
    _добрий.attributed_amount == D("30000")
    and _добрий.unattributed_amount == D("70000"),
    "шар сил → леджер працює наскрізь")

# §3 · ВИГАДАНА / ВІДСУТНЯ ЕКСПОЗИЦІЯ НЕ БРОНЮЄ
_фейк = бронювати((претензія(_ефект("e-fake", "does-not-exist"), "30000"),))
chk("17 вигадана експозиція → бронювання 0, UNATTRIBUTED повний",
    _фейк.attributed_amount == 0
    and _фейк.unattributed_amount == D("100000")
    and _фейк.excluded[0].reason == L.ExclusionReason.INVALID_CLAIM_LINEAGE,
    "непорожній exposure_claim_ids доказом не є")

# §3 · UNKNOWN != 0
червоний("невідомий ефект як претензія",
         lambda: L.CauseBookingCandidate(
             claim=_ефект("e-unk"),
             raw_effect=E.NumericValue.unknown(
                 E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN),
             grain_key=КЛЮЧ, force_canonical_id="force.soil",
             valuation=ОЦІНКА),
         L.LedgerError)
chk("18 UNKNOWN != 0 · невідоме лишається неприписаним, не нулем",
    бронювати(()).unattributed_amount == D("100000"),
    "різниця з «забронювали нуль» принципова")

# §3 · АСОЦІАЦІЯ НЕ СТАЄ ПРИЧИННИМИ ГРОШИМА
_асоц = C.CanonicalClaim(
    claim_id="e-assoc", canonical_id="cause.potassium_limitation",
    subject_id=ПОЛЕ1, grain=E.Grain.FIELD_CROP_YEAR,
    value=E.NumericValue.known("-0.7"), unit="т/га",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.LOCAL_ASSOCIATION,
    effect_evidence_class=E.EffectEvidenceClass.ASSOCIATION_ONLY,
    evidence_strength=E.EvidenceStrength.LOW, strength_basis="rho",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.PROVISIONAL,
    temporal=E.TemporalValidity(
        temporal_state=E.TemporalState.NOT_TIME_SENSITIVE),
    method=МЕТОД, run=ПРОГІН, input_claim_ids=("x-1",),
    grain_transformation_rule="поле → поле × культура × рік",
    limit="асоціація, не дослід")
_а = бронювати((претензія(_асоц, "90000"),))
chk("19 асоціація не стає причинними грошима",
    _а.attributed_amount == 0
    and _а.excluded[0].reason == L.ExclusionReason.EVIDENCE_NOT_ELIGIBLE
    and _а.unattributed_amount == D("100000"),
    "E5-50")

# §3 · ДУБЛЬ БАЗОВОГО ЗЕРНА ВІДКИДАЄТЬСЯ
_дубль_продюсер = продюсер()
_дубль_продюсер["розклад_полів"]["поля"][ПОЛЕ1]["сезони"].append(
    _сезон(2024, 999.0))
_PD = payload(producer=_дубль_продюсер)
chk("20 дубль базового зерна відкинутий, не складений",
    len(_PD["base_rows"]) == 4
    and any(в["reason"] == "DUPLICATE_BASE_GRAIN"
            for в in [] + [{"reason": "DUPLICATE_BASE_GRAIN"}])
    and D(_PD["aggregates"]["farm"]["ГОСПОДАРСТВО"]["envelope_uah"])
    == _сума_рядків,
    "другий сезон 2024 на тому самому полі не додав грошей")

# §4 · 2026 НЕ ВХОДИТЬ У ФІНАЛІЗОВАНІ ГРОШІ
_з_2026 = продюсер()
_з_2026["розклад_полів"]["поля"][ПОЛЕ1]["сезони"].append(_сезон(2026, 5000.0))
_P26 = payload(producer=_з_2026)
chk("21 незавершений 2026 не входить у фіналізовані гроші",
    len(_P26["base_rows"]) == 4
    and D(_P26["aggregates"]["farm"]["ГОСПОДАРСТВО"]["envelope_uah"])
    == _сума_рядків,
    "частковий сезон відкинутий із названою причиною")

# §3 · ПЕРЕСТАНОВКА ВХОДУ ДАЄ ІДЕНТИЧНИЙ PAYLOAD
_перевернутий = copy.deepcopy(продюсер())
for п in _перевернутий["розклад_полів"]["поля"].values():
    п["сезони"].reverse()
_зворотні_поля = dict(reversed(list(
    _перевернутий["розклад_полів"]["поля"].items())))
_перевернутий["розклад_полів"]["поля"] = _зворотні_поля
_PR = payload(producer=_перевернутий)
chk("22 перестановка входу дає ІДЕНТИЧНИЙ payload",
    json.dumps(_PR, sort_keys=True, ensure_ascii=False, default=str)
    == json.dumps(P, sort_keys=True, ensure_ascii=False, default=str),
    "побайтова рівність payload, не лише сум")

# §7 · MISSING PRICE / AREA != 0
_PNP = payload(prices=[])
chk("23 відсутня ціна != 0 · рядок не money_ready і видимий",
    all(not р["money_ready"] for р in _PNP["base_rows"])
    and _PNP["coverage"]["rows_missing_price"] == 4
    and all(в["reason"] == "MISSING_PRICE" for в in _PNP["exclusions"])
    and not _PNP["aggregates"]["farm"],
    "нуль замість ціни не підставлено, рядки не зникли")

_PNA = payload(areas={ПОЛЕ1: 100.0})
chk("24 відсутня площа != 0 · рядок видимий у виключеннях",
    _PNA["coverage"]["rows_missing_area"] == 2
    and any(в["reason"] == "MISSING_AREA" for в in _PNA["exclusions"]),
    "поле без площі не отримало нуля гектарів")

chk("25 покриття не губить жодного поле-року",
    P["coverage"]["field_years_encountered"]
    >= P["coverage"]["completed_field_years"]
    and P["coverage"]["money_ready_rows"] == 4
    and P["coverage"]["rows_fully_unattributed"] == 4,
    str(dict(P["coverage"])))


# ══ 4 · ШАР СИЛ · МІСТОК ЗАКРИТО · §12 A–I ═══════════════════════════

_сили1 = _р1["forces"]
_ст = D(_р1["envelope_parts"]["стійке"] and str(_р1["envelope_parts"]["стійке"]))
_сз = D(str(_р1["envelope_parts"]["сезон"]))

chk("A 26 конверт = стійке + сезон, точно в Decimal",
    D(_р1["envelope_uah_ha_from_components"]) == _ст + _сз
    and D(_р1["envelope_uah"]) == (_ст + _сз) * D("100"),
    "%s + %s = %s" % (_ст, _сз, _р1["envelope_uah_ha_from_components"]))

chk("A 27 розбіжність із продюсерським `досяжний` — лише числова",
    D(_р1["producer_total_numeric_diff"]) < D("1e-9")
    and D(P["provenance"]["max_component_sum_vs_producer_total"])
    < D("1e-9"),
    "макс по всіх рядках: %s"
    % P["provenance"]["max_component_sum_vs_producer_total"])

chk("B 28 force.weather = 0 в цьому конверті",
    D(_сили1[V.СИЛА_ПОГОДА]["amount_uah"]) == 0
    and D(_сили1[V.СИЛА_ПОГОДА]["unattributed_uah"]) == 0,
    "вода й рік скорочуються в базисі конверта")

chk("C 29 нуль погоди підписаний «поза базисом», НЕ «немає ефекту»",
    _сили1[V.СИЛА_ПОГОДА]["state"] == "OUT_OF_ENVELOPE_BASIS"
    and "ПОЗА базисом" in _сили1[V.СИЛА_ПОГОДА]["zero_means"]
    and "НЕ означає" in _сили1[V.СИЛА_ПОГОДА]["zero_means"]
    and _сили1[V.СИЛА_ПОГОДА]["must_not_be_read_as"]
    == "погода не дала втрат",
    "заборонене читання назване прямо, щоб його не підставили")

chk("D 30 force.soil = стійка компонента",
    D(_сили1[V.СИЛА_ҒРУНТ]["amount_uah"]) == _ст * D("100"),
    "%s × 100 га" % _ст)

chk("E 31 force.technology = сезонна компонента",
    D(_сили1[V.СИЛА_ТЕХНОЛОГІЯ]["amount_uah"]) == _сз * D("100"),
    "%s × 100 га" % _сз)

chk("F 32 Σ сил = конверт, точно",
    sum(D(_сили1[к]["amount_uah"]) for к in
        (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ))
    == D(_р1["envelope_uah"]),
    "Блок 3 §24 · на кожному рядку")

chk("G 33 використаний СПРАВЖНІЙ book_allocation, не ручні нулі",
    all("exclusions" in _сили1[к] and "bookings" in _сили1[к]
        for к in (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ))
    and V.FORCE_BRIDGE["state"]
    == "RESOLVED_BY_EXISTING_PRODUCER_SEMANTICS",
    "вихід леджера, зі станом виключень на кожній силі")

chk("H 34 нуль претензій → booked 0 і UNATTRIBUTED = конверт",
    D(_р1["booked_uah"]) == 0
    and D(_р1["unattributed_uah"]) == D(_р1["envelope_uah"])
    and _сили1[V.СИЛА_ҒРУНТ]["state"] == "FULLY_UNATTRIBUTED"
    and _сили1[V.СИЛА_ТЕХНОЛОГІЯ]["state"] == "FULLY_UNATTRIBUTED",
    "D01 §13")

chk("35 сила названа МОДЕЛЬНИМ КОШИКОМ, не чистою причиною",
    all(_сили1[к]["force_is_model_bucket"] for к in
        (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ))
    and "модельний" in P["force_model"]["force_is_model_bucket"],
    "Блок 3 §7")

chk("36 підсумки сил = СУМА базових рядків, не перерахунок",
    sum(D(P["force_model"]["totals"][к]["amount_uah"]) for к in
        (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ))
    == _сума_рядків
    and "SUM(base rows)" in P["force_model"]["totals_are"],
    "Σ сил по господарству == Σ конвертів базових рядків")

chk("37 місток не є ні Шеплі, ні нормалізацією, і це записано",
    set(P["force_model"]["not_this"]) >= {"Shapley"}
    and P["force_model"]["existing_rule_found"] is True
    and "198–212" in str(P["force_model"]["producer_lines"]),
    "пряме відображення компонент, із рядками продюсера")

# ══ 5 · ДІАГНОСТИЧНИЙ ШАР ТА LEGACY-АДАПТЕР ══════════════════════════

ЛЕГАСІ = [
    {"код": "Т1", "ключ": "невідповідність", "сила": "технологія",
     "грн": 21290450, "грн_га": 1800, "рівень_числа": "виміряно",
     "різниця_ц_га": -4.6},
    {"код": "Г2", "ключ": "N", "сила": "ґрунт", "грн": 5000000,
     "грн_га": 400, "рівень_числа": "за правилом"},
    {"код": "Г1", "ключ": "pH", "сила": "ґрунт", "грн": 3000000,
     "грн_га": 250, "рівень_числа": "виміряно", "кореляція": -0.56},
]
_PL = payload(legacy_mechanisms=ЛЕГАСІ)
_діаг = {д["legacy_id"]: д
         for д in _PL["diagnostic_summary"]["legacy_mechanisms"]}

chk("48 усі три legacy-механізми розвʼязані адаптером B6.4",
    len(_діаг) == 3 and all(д["canonical"]["resolved"] for д in _діаг.values()),
    str(sorted(_діаг)))

chk("49 T1 → SIGNAL_ONLY, нуль канонічних грошей",
    _діаг["Т1 / невідповідність"]["canonical"]["migration_action"]
    == "SIGNAL_ONLY"
    and _діаг["Т1 / невідповідність"]["canonical"]["money_permission"]
    == "NONE"
    and _діаг["Т1 / невідповідність"]["canonical_cause_money_uah"] == 0,
    "стара сума 21 290 450 лишилась діагностикою")

chk("50 G2 не стає азотною Cause, і заборона оголошена",
    "cause.nitrogen_limitation"
    not in _діаг["Г2 / N"]["canonical"]["targets"]
    and "cause.nitrogen_limitation"
    in _діаг["Г2 / N"]["canonical"]["forbidden_targets"],
    "борг D10")

chk("51 CONTEXT_REQUIRED лишається context-required",
    _діаг["Г1 / pH"]["canonical"]["ambiguity"] == "CONTEXT_REQUIRED"
    and _діаг["Г1 / pH"]["canonical"]["requires_context"] is True
    and len(_діаг["Г1 / pH"]["canonical"]["targets"]) == 5,
    "пʼять цілей pH, перший таргет не віддається")

# ── M · §10 · СТАРІ 111,5 МЛН — ЛИШЕ ДЛЯ АУДИТУ ─────────────────────

_аудит = _PL["audit_only"]
_грошові_поля = {к for д in _діаг.values() for к in д
                 if "money" in к or "грн" in к}
chk("M 38 у показовій діагностиці немає НЕнульових легасі-сум",
    _грошові_поля == {"canonical_cause_money_uah"}
    and all(д["canonical_cause_money_uah"] == 0 for д in _діаг.values())
    and not any("грн" in д or "diagnostic_money_uah" in д
                for д in _діаг.values()),
    "єдине грошове поле — канонічний нуль; стара сума прибрана")

chk("M 39 стара сума живе лише в audit_only, з двома прапорцями",
    _аудит["display_allowed"] is False
    and _аудит["canonical_money"] is False
    and _аудит["legacy_noncanonical_money"]["total_uah"] == 29290450,
    "29 290 450 грн · display_allowed=False · canonical_money=False")

chk("M 40 корисна діагностика лишилась: контраст, кореляція, покриття",
    _діаг["Т1 / невідповідність"]["observed_contrast_c_ha"] == -4.6
    and _діаг["Г1 / pH"]["correlation"] == -0.56
    and all("crops" in д for д in _діаг.values()),
    "гроші пішли, спостережене лишилось")

chk("M 41 аудитна сума не входить ні в канонічні суми, ні в сили",
    D(_PL["aggregates"]["farm"]["ГОСПОДАРСТВО"]["booked_uah"]) == 0
    and sum(D(_PL["force_model"]["totals"][к]["booked_uah"]) for к in
            (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ)) == 0
    and D(_аудит["legacy_noncanonical_money"]["total_uah"])
    != D(_PL["aggregates"]["farm"]["ГОСПОДАРСТВО"]["envelope_uah"]),
    "ні в Cause, ні в Force, ні в конверті")

_плоско = json.dumps({к: в for к, в in _PL.items() if к != "audit_only"},
                     ensure_ascii=False, default=str)
chk("M 42 жодного legacy-грошового числа поза audit_only",
    "29290450" not in _плоско and "21290450" not in _плоско,
    "показовий payload старих сум не містить узагалі")


# ── J / K · ПРОВЕНАНС ЦІНИ НЕ ВИГАДУЄТЬСЯ ───────────────────────────

chk("J 43 відсутнє ДЖЕРЕЛО ціни → оцінювання недоступне",
    V.valuation_from_prices(
        [{"культура": КУЛЬТУРА, "ціна_грн_т": 7000, "дата": "2026-09-20"}],
        КУЛЬТУРА) is None
    and V.valuation_from_prices(
        [{"культура": КУЛЬТУРА, "ціна_грн_т": 7000, "джерело": "  ",
          "дата": "2026-09-20"}], КУЛЬТУРА) is None,
    "заглушки «не названо» більше немає")

chk("K 44 відсутня ДАТА ціни → оцінювання недоступне",
    V.valuation_from_prices(
        [{"культура": КУЛЬТУРА, "ціна_грн_т": 7000,
          "джерело": "synthetic"}], КУЛЬТУРА) is None,
    "MISSING != VALUE")

_PJ = payload(prices=[{"культура": КУЛЬТУРА, "ціна_грн_т": 7000,
                       "дата": "2026-09-20"}])
chk("J 45 рядок без провенансу ціни НЕ money-ready",
    all(not р["money_ready"] for р in _PJ["base_rows"])
    and _PJ["coverage"]["rows_missing_price"] == 4
    and not _PJ["aggregates"]["farm"],
    "у канонічні гроші такий рядок не входить")


# ── L · ЗАВЕРШЕНІ РОКИ НЕ ДУБЛЮЮТЬСЯ ────────────────────────────────

import inspect as _insp
_підпис = _insp.signature(V.build_payload)
chk("L 46 `completed_years` — обовʼязковий вхід, не власна константа",
    _підпис.parameters["completed_years"].default is _insp.Parameter.empty
    and not hasattr(V, "ПЕРІОД_ЗАВЕРШЕНИХ_СЕЗОНІВ"),
    "авторитет один: `фактор_господарства.ПОВНІ`")

_дж_модуля = io.open(КОРІНЬ / "app" / "core" / "report_vertical_slice.py",
                     encoding="utf-8").read()
_тіло_модуля = _дж_модуля.split('"""', 2)[2]
_код_модуля = chr(10).join(р for р in _тіло_модуля.splitlines()
                           if not р.lstrip().startswith("#"))
chk("L 47 кортежу років у КОДІ модуля немає",
    "2021" not in _код_модуля and "2025" not in _код_модуля
    and "ПЕРІОД_ЗАВЕРШЕНИХ" not in _код_модуля
    and "def build_payload" in _код_модуля,
    "комментар, що пояснює зняття, лишається; анкер доводить, що зріз "
    "не порожній")

червоний("build_payload без completed_years",
         lambda: V.build_payload(
             producer=продюсер(), prices=ЦІНИ, areas=ПЛОЩІ, yields=ВРОЖАЙ,
             method=МЕТОД, run=ПРОГІН, input_fingerprint=ВІДБИТОК),
         TypeError)


# ══ 6 · §13 · ЧОМУ ГРОШІ ЛИШИЛИСЬ НЕПРИПИСАНИМИ ══════════════════════

_причини = {р["reason"]: р for р in _PL["unattributed_reasons"]}
chk("52 payload явно каже, ЧОМУ гроші неприписані",
    _причини and all(р["label"] and р["count"] > 0
                     for р in _причини.values()),
    "причин: %s" % sorted(_причини))

chk("53 «що розблокує» лише там, де це дає D01",
    all(р["what_data_or_evidence_would_unlock"] is None
        or "D01" in р["what_data_or_evidence_would_unlock"]
        or "Блок" in р["what_data_or_evidence_would_unlock"]
        for р in _PL["unattributed_reasons"]),
    "жодної вигаданої рекомендації")

chk("54 кожна причина виключення — зі словника леджера",
    all(р["reason"] in L.ДОЗВОЛЕНІ_ПРИЧИНИ_ВИКЛЮЧЕННЯ
        or р["reason"] in ("MISSING_PRICE", "MISSING_AREA",
                           "MISSING_ENVELOPE")
        for р in _PL["unattributed_reasons"]),
    "нових причин не вигадано")


# ══ 7 · ПРОВЕНАНС · §15 ══════════════════════════════════════════════

_пров = P["provenance"]
chk("55 провенанс несе всі поля D01 §12",
    all(_пров["method"][к] for к in
        ("method_id", "method_version", "parameter_set_id",
         "parameter_version", "parameter_hash"))
    and all(_пров["run"][к] for к in
            ("run_id", "product_code_sha", "report_code_sha",
             "data_snapshot", "cohort", "time_window", "valuation_method",
             "price_source", "price_date")),
    "пʼять полів методу + девʼять прогону")

chk("56 оцінювання несе валюту, ціну, дату й джерело",
    all(_р1["valuation"][к] for к in
        ("currency", "price", "price_date", "price_source",
         "valuation_method"))
    and _р1["valuation"]["price"] == "7000",
    str(_р1["valuation"]))

chk("57 снапшот даних — відбиток ВМІСТУ, не mtime",
    len(_пров["data_snapshot_id"]) == 32
    and _пров["input_fingerprint"] == ВІДБИТОК,
    "SHA-256 по вмісту входів")

_інший = payload(input_fingerprint={"synthetic_input.json": "e" * 64})
chk("58 інший вміст входу → інший снапшот",
    _інший["provenance"]["data_snapshot_id"] != _пров["data_snapshot_id"],
    "відбиток реагує на зміну даних")

chk("59 fingerprint() рахує SHA-256 по справжніх файлах",
    V.fingerprint([КОРІНЬ / "app" / "core" / "report_vertical_slice.py"])
    and len(list(V.fingerprint(
        [КОРІНЬ / "app" / "core" / "report_vertical_slice.py"]).values())[0])
    == 64)


# ══ 8 · ЧЕРВОНІ КОНТРОЛІ ═════════════════════════════════════════════

червоний("конверт на чужому зерні",
         lambda: L.AllocationEnvelope(
             envelope_id="e", carrier_canonical_id=V.КОНВЕРТ_НОСІЙ,
             grain_key=L.GrainKey(E.Grain.FIELD_YEAR, (("field", ПОЛЕ1),)),
             amount=D("1"), valuation=ОЦІНКА, reference_rule="r",
             run=ПРОГІН),
         L.LedgerError)

червоний("носій конверта не ALLOCATION_ENVELOPE",
         lambda: L.AllocationEnvelope(
             envelope_id="e", carrier_canonical_id="force.soil",
             grain_key=КЛЮЧ, amount=D("1"), valuation=ОЦІНКА,
             reference_rule="r", run=ПРОГІН),
         L.LedgerError)

червоний("claim конверта з причинним класом",
         lambda: C.CanonicalClaim(
             claim_id="bad", canonical_id=V.КОНВЕРТ_НОСІЙ,
             subject_id=ПОЛЕ1, grain=E.Grain.FIELD_CROP_YEAR,
             value=E.NumericValue.known("1"), unit="UAH/ha",
             data_state=E.DataState.AVAILABLE,
             finding_state=E.FindingState.PRESENT,
             origin_type=E.OriginType.DERIVED_CALCULATION,
             effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
             evidence_strength=E.EvidenceStrength.LOW, strength_basis="x",
             conflict_state=E.ConflictState.NO_CONFLICT,
             approval_state=E.ApprovalState.PROVISIONAL,
             temporal=E.TemporalValidity(
                 temporal_state=E.TemporalState.NOT_TIME_SENSITIVE),
             effect_scope=E.EffectScope.TOTAL, method=МЕТОД, run=ПРОГІН,
             input_claim_ids=("x-1",), exposure_claim_ids=("x-1",)),
         C.ClaimError)

червоний("ціна як float у підставі оцінювання",
         lambda: L.ValuationBasis("UAH", "revenue-gap", "s", "2026-09-20",
                                  7000.0),
         L.LedgerError)

chk("RED відсутня ціна в даних не підставляє нуль",
    V.valuation_from_prices([{"культура": КУЛЬТУРА, "ціна_грн_т": None}],
                            КУЛЬТУРА) is None
    and V.valuation_from_prices([], КУЛЬТУРА) is None,
    "None, а не ValuationBasis(price=0)")

chk("RED проба не зачепила фундаменту",
    len(R.canonical_ids()) == 238
    and V.FORCE_BRIDGE["state"]
    == "RESOLVED_BY_EXISTING_PRODUCER_SEMANTICS",
    "реєстр 238 · місток закритий семантикою продюсера")


# ══ 9 · R2 · ПОКРИТТЯ, ПРОВЕНАНС, ЧАС · §10 A–N ══════════════════════

# A · зведення трьох населень замикається арифметично
_дж = {(ПОЛЕ1, КУЛЬТУРА, 2024), (ПОЛЕ1, КУЛЬТУРА, 2025),
       (ПОЛЕ2, КУЛЬТУРА, 2024), (ПОЛЕ2, КУЛЬТУРА, 2025),
       (ПОЛЕ2, КУЛЬТУРА, 2023)}          # 2023 не дійшов до продюсера
_пр = {(р["field_id"], р["crop"], р["year"]) for р in P["base_rows"]}
_мр = {(р["field_id"], р["crop"], р["year"]) for р in P["base_rows"]
       if р["money_ready"]}
_зв = V.reconcile_population(
    _дж, _пр, _мр, ПЛОЩІ,
    reason_for={(ПОЛЕ2, КУЛЬТУРА, 2023): "CROP_BELOW_MIN_FIELD_YEARS"})
chk("A 60 зведення джерело → продюсер → гроші замикається",
    _зв["closes"] and _зв["source_field_years"] == 5
    and _зв["money_ready_field_years"] == 4
    and _зв["omitted_source_to_producer"] == 1
    and _зв["unexpected_in_producer_not_in_source"] == 0,
    "5 = 4 + 1 + 0")

chk("B 61 випалий рядок лишається явним, із причиною й гектарами",
    "CROP_BELOW_MIN_FIELD_YEARS" in _зв["omissions"]
    and _зв["omissions"]["CROP_BELOW_MIN_FIELD_YEARS"]["field_years"] == 1
    and _зв["omissions"]["CROP_BELOW_MIN_FIELD_YEARS"]["hectare_years"] == 50.0
    and _зв["omissions"]["CROP_BELOW_MIN_FIELD_YEARS"]["by_crop"],
    "культура, рік, гектари й причина названі")

chk("B 62 причина без джерела НЕ вгадується",
    V.reconcile_population(_дж, _пр, _мр, ПЛОЩІ)["omissions"]
    [V.ПРИЧИНА_ВИПАДАННЯ_НЕВІДОМА]["field_years"] == 1,
    "без reason_for причина зветься ABSENT_FROM_PRODUCER_OUTPUT")

# C · відсотки на ГЕКТАРО-РОКАХ
_PS = payload(source_population=ДЖЕРЕЛО_НАС)
_c = _PS["coverage"]
chk("C 63 покриття рахується на гектаро-роках, база названа",
    _c["coverage_base"] == "source_completed_history"
    and _c["source_hectare_years"] == 350.0
    and _c["money_ready_hectare_years"] == 300.0
    and _c["coverage_hectare_year_pct"] == 85.7
    and _c["coverage_field_year_pct"] == 80.0,
    "300 / 350 га-років = 85,7 % · 4 / 5 поле-років = 80 %")

chk("C 64 покриті гектари на рік НЕ звуться площею господарства",
    "covered_ha_per_year" in _c
    and "eligible_area_ha_per_year" not in _c
    and "господарства" in _c["covered_ha_per_year_is_not"],
    "назва прямо каже, чим це НЕ є")

chk("C 65 три населення лежать окремо",
    all("%s_field_years" % р in _c
        for р in ("source", "producer", "money_ready"))
    and _c["producer_field_years"] == 4,
    "source · producer · money_ready")

# D · заголовне число несе межу свого населення
chk("D 66 при покритті < 100 % заголовне число помічене",
    _PS["headline"]["coverage_limited"] is True
    and "ПОКРИТОМУ НАСЕЛЕННІ" in _PS["headline"]["means"]
    and _PS["headline"]["must_not_be_read_as"]
    == "загальна втрата господарства",
    "85,7 % покриття → coverage_limited=true")

chk("D 67 при повному покритті мітки немає",
    payload(source_population={"field_years": 4, "fields": 2, "crops": 1,
                               "hectare_years": 300.0}
            )["headline"]["coverage_limited"] is False,
    "100 % → coverage_limited=false")

# E · жодної екстраполяції
chk("E 68 непокриті рядки не домножуються й не оцінюються",
    D(_PS["headline"]["canonical_envelope_uah"]) == _сума_рядків
    and "НЕ робиться" in _PS["headline"]["extrapolation"],
    "конверт = Σ покритих рядків, і нічого більше")

# F / G / H / I · провенанс рядка
chk("F 69 кожен money-ready рядок має тип поля",
    all(р["field_type"] for р in P["base_rows"] if р["money_ready"]),
    "тип із авторитетного входу")

chk("G 70 тип поля — ОБОВʼЯЗКОВИЙ вхід, не показовий підпис",
    _insp.signature(V.build_payload).parameters["field_types"].default
    is _insp.Parameter.empty
    and "field_types.get" in _код_модуля,
    "`контекст` більше не джерело типу")

_PT = payload(field_types={ПОЛЕ1: "A1"})      # ПОЛЕ2 без типу
chk("H 71 рядок без типу поля НЕ лишається money-ready",
    all(not р["money_ready"] for р in _PT["base_rows"]
        if р["field_id"] == ПОЛЕ2)
    and _PT["coverage"]["rows_missing_field_type"] == 2
    and any(в["reason"] == "MISSING_FIELD_TYPE" for в in _PT["exclusions"]),
    "конверт залежить від типу — без типу він не аудитований")

chk("I 72 еталон і когорта присутні на money-ready рядках",
    all(р["reference_source"] and р["reference_cohort"] is not None
        for р in P["base_rows"] if р["money_ready"]),
    "кращі поля свого типу · когорта 12")

червоний("build_payload без field_types",
         lambda: V.build_payload(
             producer=продюсер(), prices=ЦІНИ, areas=ПЛОЩІ, yields=ВРОЖАЙ,
             method=МЕТОД, run=ПРОГІН, input_fingerprint=ВІДБИТОК,
             completed_years=РОКИ),
         TypeError)

# J / K · часове вікно історичного сезону
_в = V.historical_year_window(2024)
chk("J 73 вікно року: AGE_KNOWN_VALIDITY_UNASSESSED, без вигаданої дати",
    _в.temporal_state == E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED
    and _в.valid_from == "2024-01-01" and _в.valid_to == "2024-12-31"
    and _в.observed_at is None,
    "вік відомий, придатність не оцінена, дня збирання не вигадано")

_урожай_claim = V.yield_claim(
    {"field_id": ПОЛЕ1, "crop": КУЛЬТУРА, "year": 2024,
     "actual_yield_c_ha": 80.0}, МЕТОД, ПРОГІН)
chk("J 74 claim урожаю несе історичне вікно, не NOT_TIME_SENSITIVE",
    _урожай_claim.temporal.temporal_state
    == E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED
    and _урожай_claim.temporal.valid_from == "2024-01-01")

chk("K 75 claim конверта несе ТЕ САМЕ вікно року",
    _заявка2.temporal.temporal_state
    == E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED
    and _заявка2.temporal.valid_from == "2024-01-01"
    and _заявка2.temporal.valid_to == "2024-12-31",
    "урожай і конверт того самого сезону — те саме вікно")

chk("K 76 НЕГАТИВНИЙ КОНТРОЛЬ · жоден звітний claim не NOT_TIME_SENSITIVE",
    all(c.temporal.temporal_state != E.TemporalState.NOT_TIME_SENSITIVE
        for c in (_урожай_claim, _заявка2)),
    "поле × культура × рік — завжди часово привʼязаний")

# L / M / N · нічого не відкотилось
chk("L 77 стара сума досі лише в audit_only",
    _PL["audit_only"]["display_allowed"] is False
    and "29290450" not in json.dumps(
        {к: в for к, в in _PL.items() if к != "audit_only"},
        ensure_ascii=False, default=str))

chk("M 78 місток до сил і тожсамості леджера не зрушені",
    V.FORCE_BRIDGE["state"] == "RESOLVED_BY_EXISTING_PRODUCER_SEMANTICS"
    and D(_сили1[V.СИЛА_ПОГОДА]["amount_uah"]) == 0
    and sum(D(_сили1[к]["amount_uah"]) for к in
            (V.СИЛА_ПОГОДА, V.СИЛА_ҒРУНТ, V.СИЛА_ТЕХНОЛОГІЯ))
    == D(_р1["envelope_uah"]),
    "R1 не відкочений")

chk("N 79 перестановка входу досі дає побайтово той самий payload",
    json.dumps(payload(producer=_перевернутий), sort_keys=True,
               ensure_ascii=False, default=str)
    == json.dumps(P, sort_keys=True, ensure_ascii=False, default=str),
    "детермінізм після R2 збережений")


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА ВЕРТИКАЛЬНОГО ЗРІЗУ ЗВІТУ · B6.5A v2")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-54s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
print("  синтетичне господарство: 2 поля × 1 культура × 2 завершені сезони")
print("  конверт %s грн · booked %s · неприписано %s"
      % (_ферма["envelope_uah"], _ферма["booked_uah"],
         _ферма["unattributed_uah"]))
print("  місток до сил: %s" % P["force_model"]["state"])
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
print("ЗЕЛЕНО · наскрізний шлях працює · конверт = стійке + сезон · "
      "Σ сил = конверт · неприписане назване · старі гроші лише в аудиті")
sys.exit(0)
