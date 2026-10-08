# -*- coding: utf-8 -*-
"""Матеріалізація оцінок у канонічні `CanonicalClaim` — увесь ланцюг.

НАВІЩО. Оцінка механізму може бути правильної ФОРМИ й водночас порушувати
інваріант Блоку 4: нести число там, де дані недоступні, оголосити себе
похідною без батьків, сказати `UNKNOWN` без причини. Форму бачить читач;
інваріант ловить `canonical_claims`. Тому кожна оцінка будується тут як
СПРАВЖНІЙ ланцюг claims і проходить валідацію рантайму.

ЛАНЦЮГ — ЦЕ Й Є CROSSWALK, ЗАПИСАНИЙ МАШИНОЮ:

    indicator.ph_kcl            вимір          · батьків не має
        ↓
    state.soil_acidity          стан           · похідний від виміру
        ↓
    cause.soil_acidity_constraint   ефект      · похідний від стану

Саме тому `pH 4,5` не може стати «втратою через кислотність» в один крок:
між ними стоять два окремі claims, і кожен має сказати про себе правду.

ЩО НЕ БУДУЄТЬСЯ. Claim ефекту для сигналу. Сигнал ефекту не має й
володіти ним не може — порожній запис у леджері був би запрошенням його
колись заповнити.

ПОХОДЖЕННЯ БІЛЬШЕ НЕ ПІДМІНЯЄТЬСЯ (R1). Перша редакція ставила кожному
claim виміру `OBSERVED_RECORD`, якщо він не був прямим виміром лабораторії.
Через це відношення ETa/ETc — число, порахуване добовим балансом, —
виглядало спостереженням, а частка оранки в історії поля виглядала
записом. Тепер походження бере `оцінка.ПОХОДЖЕННЯ_ПОКАЗНИКА`, і похідний
показник ОБОВʼЯЗКОВО називає КОРЕНІ, з яких виведений: сирі опади, подану
ET0, записану послідовність культур, записану систему обробітку. Без
коренів похідний claim не проходить інваріант E5-13 — і це правильно, бо
похідне число без батьків родоводу не має.
"""
from app.core import canonical_claims as C
from app.core import canonical_registry as R
from app.core import evidence_runtime as E
from app.core.причинність import ВЕРСІЯ_МЕТОДУ, ЗЕРНО
from app.core.причинність import механізми as М
from app.core.причинність import оцінка as О

_МЕТОД = E.MethodProvenance(method_id="cause_engine_p1",
                            method_version=ВЕРСІЯ_МЕТОДУ)

# Типи, які в ланцюгу є ВИМІРОМ, а не висновком.
_ВИМІРЯНІ = frozenset({R.SemanticType.INDICATOR})


def _прогон(профіль, run_id):
    return E.RunProvenance(
        run_id=run_id,
        data_snapshot=профіль.конверт.get("data_snapshot_id"),
        cohort="deep_profile_cohort",
        time_window=str(профіль.season))


def _підмет(профіль):
    return "%s::%s::%s" % (профіль.field, профіль.crop, профіль.season)


def _ід(профіль, canonical_id, суфікс):
    return "%s::%s::%s::%s::%s" % (профіль.field, профіль.crop, профіль.season,
                                   canonical_id, суфікс)


def походження(canonical_id, батьки):
    """СПРАВЖНЄ походження цього показника, а не найзручніше.

    Похідне й модельоване походження вимагає батьківських claims (E5-13).
    Там, де оголошене походження похідне, а батьків у ланцюгу немає,
    родовід не вигадується: походження стає `UNKNOWN_ORIGIN`. Це гірше
    виглядає і краще описує дійсність, ніж `OBSERVED_RECORD` на числі,
    якого ніхто не спостерігав.
    """
    оголошене = О.ПОХОДЖЕННЯ_ПОКАЗНИКА.get(canonical_id)
    if оголошене is None:
        return E.OriginType.UNKNOWN_ORIGIN
    if оголошене in О.ПОХІДНІ_ПОХОДЖЕННЯ and not батьки:
        return E.OriginType.UNKNOWN_ORIGIN
    return оголошене


def _корінь(корінь, оцінка, профіль, run_id, батьки=()):
    """Claim величини, з якої виведений похідний показник.

    Корінь сам буває похідним: відношення ETa/ETc критичної фази є виходом
    добової моделі FAO-56, і його батьками стоять записані опади та подана
    ET0. Тому походження обчислюється з ТИМИ батьками, які справді є.
    """
    значення = корінь.value
    відоме = isinstance(значення, (int, float)) and not isinstance(значення, bool)
    причина = None if відоме else E.MissingReason.NOT_MEASURED
    return C.CanonicalClaim(
        claim_id=_ід(профіль, корінь.canonical_id,
                     оцінка.механізм.legacy_code + "::root"),
        canonical_id=корінь.canonical_id, subject_id=_підмет(профіль),
        grain=ЗЕРНО,
        value=(E.NumericValue.known(значення) if відоме
               else E.NumericValue.unknown(причина)),
        unit=корінь.unit if відоме else None,
        data_state=(E.DataState.AVAILABLE if відоме
                    else E.DataState.NOT_MEASURED),
        finding_state=(E.FindingState.PRESENT if відоме
                       else E.FindingState.UNKNOWN),
        origin_type=походження(корінь.canonical_id, батьки),
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.UNASSESSED,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=(корінь.temporal or оцінка.temporal
                  or E.TemporalValidity(E.TemporalState.DATE_UNKNOWN)),
        missing_reason=причина, method=_МЕТОД, run=_прогон(профіль, run_id),
        input_claim_ids=tuple(батьки))


def _вимір(оцінка, профіль, canonical_id, run_id, батьки=()):
    """Claim ПОКАЗНИКА. Його походження оголошене, а не вгадане.

    Батьків може не бути — тоді показник і є початком ланцюга. Але якщо
    оголошене походження похідне, батьки обовʼязкові: саме вони роблять
    `DERIVED_CALCULATION` правдою, а не ярликом.
    """
    показники = оцінка.показники.get("indicators") or {}
    значення = показники.get(canonical_id)
    відоме = isinstance(значення, (int, float)) and not isinstance(значення, bool)
    причина = (None if відоме else
               (E.MissingReason.NOT_MEASURED
                if оцінка.стан == О.НЕ_ПЕРЕВІРЯЄТЬСЯ
                else E.MissingReason.NO_SIGNAL_DETECTED))
    власне = походження(canonical_id, батьки)
    # Батьки протягуються лише там, де походження справді похідне: ставити
    # родовід виміряному числу означало б сказати, що лабораторія щось
    # порахувала з опадів.
    родовід = (tuple(батьки) if власне in О.ПОХІДНІ_ПОХОДЖЕННЯ else ())
    return C.CanonicalClaim(
        claim_id=_ід(профіль, canonical_id, оцінка.механізм.legacy_code),
        canonical_id=canonical_id, subject_id=_підмет(профіль), grain=ЗЕРНО,
        value=(E.NumericValue.known(значення) if відоме
               else E.NumericValue.unknown(причина)),
        unit="measured_units" if відоме else None,
        data_state=(E.DataState.AVAILABLE if відоме
                    else E.DataState.NOT_MEASURED),
        finding_state=(E.FindingState.PRESENT if відоме
                       else E.FindingState.UNKNOWN),
        origin_type=власне,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.UNASSESSED,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=(оцінка.temporal
                  or E.TemporalValidity(E.TemporalState.DATE_UNKNOWN)),
        missing_reason=причина, method=_МЕТОД, run=_прогон(профіль, run_id),
        input_claim_ids=родовід)


def _стан(оцінка, профіль, canonical_id, батьки, run_id):
    """Claim СТАНУ або ЕКСПОЗИЦІЇ. Похідний — і своїх батьків називає."""
    відоме = оцінка.стан in (О.СТАН_ВИРАЖЕНИЙ, О.СТАН_ВІДСУТНІЙ)
    причина = (None if відоме else
               (оцінка.missing_reason or E.MissingReason.NOT_MEASURED))
    # Нуль тут СПРАВЖНІЙ: «перевірено, стан відсутній». Він будується через
    # `known(0)`, а не підставляється замість невідомого.
    величина = (E.NumericValue.known(
        1 if оцінка.стан == О.СТАН_ВИРАЖЕНИЙ else 0) if відоме
        else E.NumericValue.unknown(причина))
    return C.CanonicalClaim(
        claim_id=_ід(профіль, canonical_id, оцінка.механізм.legacy_code),
        canonical_id=canonical_id, subject_id=_підмет(профіль), grain=ЗЕРНО,
        value=величина, unit="presence_flag" if відоме else None,
        data_state=(E.DataState.AVAILABLE if відоме
                    else E.DataState.NOT_MEASURED),
        finding_state=(E.FindingState.PRESENT if оцінка.стан == О.СТАН_ВИРАЖЕНИЙ
                       else E.FindingState.ABSENT if відоме
                       else E.FindingState.UNKNOWN),
        # Похідний claim мусить назвати своїх батьків (E5-13). Там, де
        # батьків немає — як у сигналів, для яких P1 правила виявлення не
        # оголошує, — походження чесно лишається невідомим. Вигадати
        # «похідність» без джерела означало б вдати родовід.
        origin_type=(E.OriginType.DERIVED_CALCULATION if батьки
                     else E.OriginType.UNKNOWN_ORIGIN),
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.UNASSESSED,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=(оцінка.temporal
                  or E.TemporalValidity(E.TemporalState.DATE_UNKNOWN)),
        missing_reason=причина, method=_МЕТОД, run=_прогон(профіль, run_id),
        input_claim_ids=tuple(батьки))


_ТИПИ_ЕКСПОЗИЦІЇ = frozenset({R.SemanticType.EXPOSURE, R.SemanticType.STATE,
                              R.SemanticType.CONDITION})


def _лише_експозиції(батьки, індекс_типів):
    """`exposure_claim_ids` приймає ЛИШЕ експозицію чи стан (A4).

    Порушення правила не є експозицією: воно описує технологію, а не те, під
    чим поле стояло. У родоводі (`input_claim_ids`) воно лишається.
    """
    return tuple(ід for ід in батьки
                 if індекс_типів.get(ід) in _ТИПИ_ЕКСПОЗИЦІЇ)


def _ефект(оцінка, профіль, батьки, run_id, індекс_типів):
    """Claim ЕФЕКТУ. Число тут буває лише там, де клас доказу це дозволяє."""
    словник = оцінка.як_словник()
    центр = словник["effect_estimate"]
    має_число = центр is not None
    причина = оцінка.missing_reason
    if not має_число and причина is None:
        причина = (E.MissingReason.NOT_APPLICABLE
                   if оцінка.effect_class == E.EffectEvidenceClass.NOT_APPLICABLE
                   else E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN)
    finding = (E.FindingState.PRESENT if має_число else
               E.FindingState.NOT_APPLICABLE
               if оцінка.effect_class == E.EffectEvidenceClass.NOT_APPLICABLE
               else E.FindingState.UNKNOWN)
    дані = (E.DataState.AVAILABLE if має_число else
            E.DataState.NOT_APPLICABLE
            if finding == E.FindingState.NOT_APPLICABLE
            else E.DataState.NOT_MEASURED)
    return C.CanonicalClaim(
        claim_id=оцінка.claim_id,
        canonical_id=оцінка.механізм.canonical_id,
        subject_id=_підмет(профіль), grain=ЗЕРНО,
        value=(E.NumericValue.known(центр) if має_число
               else E.NumericValue.unknown(причина)),
        unit="t/ha" if має_число else None,
        data_state=дані, finding_state=finding,
        # Перенесений ефект НЕ є виміром ЦЬОГО поля, і походження це каже.
        origin_type=(E.OriginType.TRANSFERRED_BENCHMARK if має_число
                     else E.OriginType.DERIVED_CALCULATION),
        effect_evidence_class=оцінка.effect_class,
        evidence_strength=оцінка.strength,
        # A9: сила доказу мусить сказати, НА ЧОМУ вона стоїть. Тут вона
        # стоїть на перенесеній нормі, а не на локальному вимірі — і
        # підстава називає це прямо, щоб підсумкова мітка не виглядала
        # сильнішою за свій фундамент.
        strength_basis=(
            "transferred external agronomic norm applied to a locally "
            "observed exposure; no local causal identification exists"
            if оцінка.strength != E.EvidenceStrength.UNASSESSED else None),
        conflict_state=E.ConflictState.UNASSESSED,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=(оцінка.temporal
                  or E.TemporalValidity(E.TemporalState.DATE_UNKNOWN)),
        missing_reason=None if має_число else причина,
        transferability_state=оцінка.transferability,
        transferred_effect=оцінка.transferred,
        effect_scope=словник["effect_scope"],
        method=_МЕТОД, run=_прогон(профіль, run_id),
        input_claim_ids=tuple(батьки),
        exposure_claim_ids=_лише_експозиції(батьки, індекс_типів),
        # E5-19: перенесений ефект без названого джерела не існує.
        # Джерело береться з самого перенесеного ефекту, а не вигадується
        # поруч: двох джерел того самого числа не буває.
        source_refs=((оцінка.transferred.source,)
                     if оцінка.transferred is not None else ()))


def ланцюг(оцінка, профіль, run_id):
    """Повний ланцюг claims однієї оцінки, від кореня до ефекту."""
    м = оцінка.механізм
    вихід, батьки, типи = [], (), {}
    # КОРЕНІ ЙДУТЬ ПЕРШИМИ. Сирі опади, подана ET0, записана послідовність
    # культур, записана система обробітку — те, з чого похідний показник
    # справді виведений. Без них `DERIVED_CALCULATION` був би ярликом.
    за_тожсамістю = {}
    for корінь in оцінка.корені:
        свої = tuple(за_тожсамістю[і] for і in корінь.батьки
                     if і in за_тожсамістю)
        claim = _корінь(корінь, оцінка, профіль, run_id, свої)
        вихід.append(claim)
        за_тожсамістю[корінь.canonical_id] = claim.claim_id
        типи[claim.claim_id] = R.get_entity(корінь.canonical_id).semantic_type
        батьки = батьки + (claim.claim_id,)
    for крок in м.шлях:
        тип = R.get_entity(крок).semantic_type
        останній = крок == м.шлях[-1] and крок == м.canonical_id
        if останній and тип == R.SemanticType.CAUSE:
            вихід.append(_ефект(оцінка, профіль, батьки, run_id, типи))
            continue
        if останній and м.роль == М.РОЛЬ_СИГНАЛ:
            # Сигнал ефекту не має. Порожнього запису в леджері не буде.
            вихід.append(_стан(оцінка, профіль, крок, батьки, run_id))
            continue
        claim = (_вимір(оцінка, профіль, крок, run_id, батьки)
                 if тип in _ВИМІРЯНІ
                 else _стан(оцінка, профіль, крок, батьки, run_id))
        вихід.append(claim)
        типи[claim.claim_id] = тип
        батьки = (claim.claim_id,)
    return вихід


def побудувати(профіль, оцінки, run_id):
    """Усі claims однієї цілі. Порядок стабільний і відтворюваний."""
    вихід = []
    for о in оцінки:
        вихід.extend(ланцюг(о, профіль, run_id))
    return вихід


def перевірити(claims):
    """Валідація набору рантаймом. Порушення повертаються, не ховаються."""
    унікальні, бачені = [], set()
    for c in claims:
        if c.claim_id in бачені:
            continue
        бачені.add(c.claim_id)
        унікальні.append(c)
    індекс = C.build_claim_index(унікальні)
    проблеми = list(C.validate_claim_set(унікальні))
    for claim in унікальні:
        проблеми.extend(C.validate_claim_lineage(claim, індекс))
    return tuple(проблеми)


def підсумок(claims, проблеми):
    бачені, унікальні = set(), []
    for c in claims:
        if c.claim_id not in бачені:
            бачені.add(c.claim_id)
            унікальні.append(c)
    ефекти = [c for c in унікальні if C.is_effect_claim(c)]
    return {
        "claims_built": len(унікальні),
        "effect_claims": len(ефекти),
        "measurement_and_state_claims": len(унікальні) - len(ефекти),
        "runtime_validation_problems": list(проблеми),
        "claims_permitting_cause_money": sum(
            1 for c in ефекти if C.claim_permits_cause_money(c)),
        "money_booked_here": False,
        "chain_is_indicator_state_cause": True,
    }
