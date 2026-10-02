# -*- coding: utf-8 -*-
"""Виконання вертикального зрізу P4 · кислотність → вапнування.

Що цей модуль ВЛАДНИЙ робити (`..._VERTICAL_SLICE_CONTRACT_V1` §0.1):
провести вже ВІДІБРАНУ й перевірену справу наскрізь —

    джерело ґрунту → вимір → канонічний показник → стан кислотності
    → кандидат-причина й альтернативи → застосовність дії
    → `action.liming` → теоретична потреба → практична норма
    → реостат / межа → перевід у продукт → просторова застосовність
    → компонента вартості дії або явний блокер
    → шов очікуваного відгуку (P10) → план перевірки

і віддати ворота `PASS` / `HOLD` / `FAIL` як ПОХІДНЕ читання структури.

Чого він НЕ робить: не обирає кандидатів (§0.2), не редизайнить агрономію
(метод живе в `app/core/liming.py` і викликається як є), не створює
історичних причинних грошей кислотності, не віддає фінального `ZONAL`, не
оголошує повної вартості дії, не реалізує екрана 03.

ТРИ ОКРЕМІ АВТОРИТЕТИ, ЯКІ ТУТ НЕ ЗЛИВАЮТЬСЯ (§12.8, §13 протоколу):

    ціна               → тільки ціна, її дата й провенанс;
    канонічний паспорт → склад, CCE, хімія переводу в продукт;
    вартість операції  → тільки операція, названа саме для вапна.

`PRICE-SOURCE CHEMISTRY MUST NOT OVERWRITE CANON PRODUCT-PASSPORT CHEMISTRY`
і `PRESENT BUT SEMANTICALLY WRONG INPUT != VALID INPUT` реалізовані як
перевірки на побудові, а не як прохання в комментарі.

Джерела влади:
  docs/product/FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1.md
  docs/product/FIELDFACTOR_OWNER_DECISION_LOG.md  DEC-016 · DEC-018
  app/core/liming.py · app/core/norms.py · app/core/parameter_authority.py
"""
import decimal
from dataclasses import dataclass
from typing import Dict, Optional, Tuple

from app.core import canonical_claims as C
from app.core import evidence_runtime as E
from app.core import liming
from app.core import norms
from app.core import p4_decision_case as DC
from app.core import p4_readiness as RD
from app.core import parameter_authority as PA

__all__ = [
    "SliceError", "ProductPassport", "PriceQuote", "OperationCost",
    "МЕТОД_ІД", "виконати", "оракул_швів", "ExitGate", "звести",
    "ЕКОНОМІЧНИЙ_БЛОКЕР_P10", "план_перевірки",
]

D = decimal.Decimal
_перевір = E.ensure_in_vocabulary


class SliceError(DC.P4Error):
    """Виконання зрізу порушило б контракт P4."""


МЕТОД_ІД = "liming.потреба+практична_норма"

# Авторитет хімії продукту. Єдине дозволене значення: канонічний паспорт.
CANON_PASSPORT = "CANON_PRODUCT_PASSPORT"

# Компоненти вартості дії. Повної вартості серед них немає й не буде, доки
# авторитет семантики вартості не назве обовʼязкового набору (§12.2).
КОМП_МАТЕРІАЛ = "MATERIAL"
КОМП_ВНЕСЕННЯ = "APPLICATION"
КОМП_РЕАЛІЗАЦІЯ = "IMPLEMENTATION"


# ── ПАСПОРТ ПРОДУКТУ · ХІМІЯ ─────────────────────────────────────────

@dataclass(frozen=True)
class ProductPassport:
    """Канонічний паспорт меліоранта. Хімія приходить ТІЛЬКИ звідси."""
    product: str
    passport: Dict
    authority: str = CANON_PASSPORT

    def __post_init__(self):
        if self.authority != CANON_PASSPORT:
            raise SliceError(
                "паспорт продукту з авторитету %r: склад і CCE належать "
                "канонічному паспорту, не довіднику цін (§12.8)"
                % (self.authority,))
        if not isinstance(self.passport, dict) or not self.passport:
            raise SliceError("порожній паспорт продукту")
        if self.passport.get("CaO") is None:
            raise SliceError("паспорт без CaO: CCE не рахується")
        if not (self.passport.get("джерело") or "").strip():
            raise SliceError(
                "паспорт без названого джерела: хімія без протоколу — "
                "оголошення, а не вимір")

    @property
    def cce(self) -> Optional[float]:
        return liming.CCE_паспорта(self.passport)

    @property
    def status(self) -> str:
        return self.passport.get("статус") or "UNDECLARED"

    @property
    def source(self) -> str:
        return self.passport["джерело"]


@dataclass(frozen=True)
class PriceQuote:
    """Ціна матеріалу. Хімії тут немає за побудовою.

    Якщо джерело ціни НЕСЕ опис діючої речовини — він приймається як
    `declared_chemistry_text` і НІКУДИ далі не йде: у перевід у продукт
    заходить лише CCE паспорта (§12.8). Текст зберігається, щоб розбіжність
    була названа, а не загубилась.
    """
    product: str
    amount: D
    currency: str
    unit: str
    price_date: str
    price_source: str
    declared_chemistry_text: Optional[str] = None

    def __post_init__(self):
        if not isinstance(self.amount, D):
            raise SliceError("ціна мусить бути Decimal (точність копійки)")
        if self.amount <= 0:
            raise SliceError("ціна ≤ 0 — це не ціна")
        for назва in ("product", "currency", "unit", "price_date",
                      "price_source"):
            if not (getattr(self, назва) or "").strip():
                raise SliceError("ціна без %s (§13 протоколу)" % назва)


@dataclass(frozen=True)
class OperationCost:
    """Вартість операції внесення. Валідна ЛИШЕ коли названа для вапна.

    `Внесення добрив` розкидачем мінеральних добрив вартістю внесення вапна
    НЕ є. `PRESENT BUT SEMANTICALLY WRONG INPUT != VALID INPUT` (§12.4).
    """
    operation_name: str
    action_canonical_id: str
    amount: D
    currency: str
    unit: str
    source: str

    ДОЗВОЛЕНА_ДІЯ = "action.liming"

    def __post_init__(self):
        if self.action_canonical_id != self.ДОЗВОЛЕНА_ДІЯ:
            raise SliceError(
                "вартість операції %r оголошена для дії %r: вартість однієї "
                "операції не позичається іншій (§12.4, NC-15)"
                % (self.operation_name, self.action_canonical_id))
        if not isinstance(self.amount, D) or self.amount <= 0:
            raise SliceError("вартість операції мусить бути Decimal > 0")
        for назва in ("operation_name", "currency", "unit", "source"):
            if not (getattr(self, назва) or "").strip():
                raise SliceError("вартість операції без %s" % назва)


# ── ПРОВЕНАНС ПАРАМЕТРІВ · §10.3 ─────────────────────────────────────

def _використані_параметри(корінь=None) -> Tuple[DC.ParameterUse, ...]:
    """Кожен розділ методу вапнування з ЙОГО справжньою областю й статусом.

    Нічого не вигадується: `scope` і `статус` читаються з артефакту,
    `approval_state`, версія й хеш — з індексу авторитету.
    """
    а = PA.authority(liming.PARAMETER_ID)
    знімки = {s.parameter_id: s
              for s in PA.snapshot_parameter_authorities(корінь)}
    знімок = знімки[а.parameter_id]
    вихід = []
    for розділ in liming.РОЗДІЛИ_МЕТОДУ:
        о = liming.область(розділ)
        вихід.append(DC.ParameterUse(
            parameter_id=а.parameter_id, section=розділ,
            scope=о["scope"], status=о["статус"],
            approval_state=знімок.approval_state,
            owner_path=а.owner_path, version_value=знімок.version_value,
            content_sha256=знімок.content_sha256, source_note=о["джерело"]))
    return tuple(вихід)


def _провенанс_методу(параметри) -> E.MethodProvenance:
    перший = параметри[0]
    return E.MethodProvenance(
        method_id=МЕТОД_ІД,
        method_version=liming.ВЕРСІЯ_ПАРАМЕТРІВ,
        parameter_id=перший.parameter_id,
        parameter_set_id=перший.owner_path,
        parameter_version=перший.version_value,
        parameter_hash=перший.content_sha256)


# ── ЕКОНОМІЧНИЙ ШОВ · §13 ────────────────────────────────────────────

ЕКОНОМІЧНИЙ_БЛОКЕР_P10 = DC.Blocker(
    blocker_reason=E.MissingReason.BLOCKED_BY_DEPENDENCY,
    data_state=E.DataState.METHOD_UNDEFINED,
    required_inputs=(
        "оцінка ефекту вапнування на врожай із названим авторитетом",
        "сумісність ефекту з культурою й контекстом поля",
        "оцінка переносності зовнішнього ефекту",
        "невизначеність і діапазон: low · central · high",
        "horizon — горизонт рішення, на якому відгук оцінюється",
        "чинний авторитет відгуку на дію",
    ),
    grain=E.Grain.FIELD_CROP_YEAR,
    note="захищуваної моделі ефекту вапнування не існує: очікуваний відгук, "
         "додана виручка й чисте покращення лишаються шовом P10. Старі "
         "legacy-гроші кислотності сюди не підставляються (§13)",
    component="EXPECTED_RESPONSE",
    owner_phase="P10",
    evidence_note="`ACTION COST != EXPECTED BENEFIT`; "
                  "`RECOMMENDATION EVIDENCE != VALIDATED EXPECTED-BENEFIT "
                  "MODEL` (§13)")


def план_перевірки(опора: str) -> DC.VerificationPlan:
    """Якісний план перевірки — рівно те, що дає чинний авторитет (§14.2)."""
    зерно = {DC.SoilSupport.ZONE_SAMPLED: "на тій самій зональній опорі",
             DC.SoilSupport.FIELD_COMPOSITE: "на тій самій опорі поля",
             DC.SoilSupport.GRID_OR_POINT_SAMPLED: "у тих самих точках"}
    return DC.VerificationPlan(
        what_to_measure="повторити той самий аналіз кислотності (pH_KCl, "
                        "pH_H2O, буферний pH, ЄКО) %s"
                        % зерно.get(опора, "на тій самій опорі"),
        when_rule="наступна належна кампанія відбору після внесення — за "
                  "правилом, а не за вигаданим числом місяців",
        success_criterion="якісний рух активного pH у бік цілі класу "
                          "культури при незрослій частці водню від ЄКО",
        criterion_kind="QUALITATIVE_RULE_BASED")


# ── CLAIMS · §5 ──────────────────────────────────────────────────────

_ПОКАЗНИКИ = (
    # колонка джерела · канонічний ID · одиниця · підпис
    ("pH_KCl", "indicator.ph_kcl", "од. pH", "активний pH у 1 M KCl"),
    ("pH_H2O", "indicator.ph_h2o", "од. pH", "pH водної суспензії"),
    ("pH_буф", "indicator.buffer_ph", "од. pH", "буферний pH"),
    ("ЄКО", "indicator.cec", "мекв/100 г", "ємність катіонного обміну"),
    ("H_percent", "indicator.h_saturation", "% ЄКО", "частка водню від ЄКО"),
)


def _час(спостереження) -> E.TemporalValidity:
    """Час claim. Правила чинності ґрунтового аналізу ми не вигадуємо."""
    if спостереження.sampled_at:
        return E.TemporalValidity(
            temporal_state=E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
            observed_at=спостереження.sampled_at)
    return E.TemporalValidity(temporal_state=E.TemporalState.DATE_UNKNOWN)


def _джерело(спостереження) -> E.SourceRef:
    return E.SourceRef(
        source_id=спостереження.protocol or "протокол не названий",
        source_kind=спостереження.source_kind,
        source_version=спостереження.sample_id,
        location=спостереження.source_location)


def _claims_одиниці(префікс, суб, о, зерно, параметри, метод, результат):
    """Канонічний ланцюг однієї одиниці опори.

    Вимір і ефект — РІЗНІ записи (Блок 4 A4). Показники несуть
    `DIRECT_MEASUREMENT`; стан — `DERIVED_CALCULATION` із методом і
    батьками; кандидат-причина НЕ несе придатного до грошей класу ефекту.
    """
    claims = []
    час = _час(о)
    джерело = _джерело(о)
    показники = {}

    for колонка, cid, одиниця, підпис in _ПОКАЗНИКИ:
        в = о.values.get(колонка)
        claim_id = "%s.%s" % (префікс, cid.split(".", 1)[1])
        if в is None:
            claims.append(C.CanonicalClaim(
                claim_id=claim_id, canonical_id=cid, subject_id=суб,
                grain=зерно, value=E.NumericValue.unknown(
                    E.MissingReason.NOT_MEASURED), unit=None,
                data_state=E.DataState.NOT_MEASURED,
                finding_state=E.FindingState.UNKNOWN,
                origin_type=E.OriginType.UNKNOWN_ORIGIN,
                effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
                evidence_strength=E.EvidenceStrength.UNASSESSED,
                conflict_state=E.ConflictState.NO_CONFLICT,
                approval_state=E.ApprovalState.NOT_REVIEWED,
                temporal=час, source_refs=(джерело,),
                decision=підпис + " · не вимірювався"))
            continue
        claims.append(C.CanonicalClaim(
            claim_id=claim_id, canonical_id=cid, subject_id=суб, grain=зерно,
            value=E.NumericValue.known(в), unit=одиниця,
            data_state=E.DataState.AVAILABLE,
            finding_state=E.FindingState.PRESENT,
            origin_type=E.OriginType.DIRECT_MEASUREMENT,
            effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
            evidence_strength=E.EvidenceStrength.UNASSESSED,
            conflict_state=E.ConflictState.NO_CONFLICT,
            approval_state=E.ApprovalState.NOT_REVIEWED,
            temporal=час, source_refs=(джерело,), decision=підпис))
        показники[колонка] = claim_id

    виміряні = tuple(sorted(показники.values()))
    if not виміряні:
        raise SliceError("одиниця без жодного виміряного показника")

    п, пр = результат["потреба"], результат["практична"]

    # ── СТАН КИСЛОТНОСТІ · похідне, з методом і батьками (E5-13) ──────
    стан_id = "%s.state.soil_acidity" % префікс
    claims.append(C.CanonicalClaim(
        claim_id=стан_id, canonical_id="state.soil_acidity", subject_id=суб,
        grain=зерно,
        value=(E.NumericValue.known(п["H_частка"])
               if п.get("H_частка") is not None
               else E.NumericValue.unknown(E.MissingReason.PARTIAL)),
        unit="% ЄКО" if п.get("H_частка") is not None else None,
        data_state=(E.DataState.AVAILABLE if п.get("H_частка") is not None
                    else E.DataState.PARTIAL),
        finding_state=(E.FindingState.PRESENT if п.get("H_частка") is not None
                       else E.FindingState.UNKNOWN),
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        missing_reason=(None if п.get("H_частка") is not None
                        else E.MissingReason.PARTIAL),
        temporal=час, method=метод, input_claim_ids=виміряні,
        source_refs=(джерело,),
        decision=п["статус"], limit=п.get("підстава")))

    # ── КАНДИДАТ-ПРИЧИНА · НЕ придатний до грошей класу ефекту ────────
    #
    # `pH FINDING != PROVEN HISTORICAL YIELD LOSS` (§5.3). Ефект не
    # оцінений, тому величини немає, а причина відсутності названа:
    # експозиція відома, ефект — ні.
    причина_id = "%s.cause.soil_acidity_constraint" % префікс
    claims.append(C.CanonicalClaim(
        claim_id=причина_id, canonical_id="cause.soil_acidity_constraint",
        subject_id=суб, grain=зерно,
        value=E.NumericValue.unknown(
            E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN),
        unit=None,
        data_state=E.DataState.NOT_MEASURED,
        finding_state=E.FindingState.UNKNOWN,
        origin_type=E.OriginType.EXPERT_RULE,
        effect_evidence_class=E.EffectEvidenceClass.UNKNOWN_EFFECT,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=час, input_claim_ids=(стан_id,), source_refs=(джерело,),
        decision="кандидат-причина · історичний ефект НЕ оцінений",
        limit="історичних причинних грошей кислотності P4 не створює"))

    # ── ТЕОРЕТИЧНА ПОТРЕБА ────────────────────────────────────────────
    потреба_id = "%s.indicator.lime_requirement" % префікс
    т = п["норма_CaCO3_кг_га"]
    claims.append(C.CanonicalClaim(
        claim_id=потреба_id, canonical_id="indicator.lime_requirement",
        subject_id=суб, grain=зерно,
        value=(E.NumericValue.known(т) if т is not None
               else E.NumericValue.unknown(E.MissingReason.PARTIAL)),
        unit="кг CaCO₃-екв/га" if т is not None else None,
        data_state=E.DataState.AVAILABLE if т is not None
        else E.DataState.PARTIAL,
        finding_state=(E.FindingState.PRESENT if (т or 0) > 0
                       else (E.FindingState.ABSENT if т is not None
                             else E.FindingState.UNKNOWN)),
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        missing_reason=None if т is not None else E.MissingReason.PARTIAL,
        temporal=час, method=метод, input_claim_ids=(стан_id,),
        source_refs=(джерело,),
        decision=п["статус"], limit=п.get("джерело_норми")))

    # ── ПРАКТИЧНА НОРМА ПРОДУКТУ ──────────────────────────────────────
    норма_id = "%s.indicator.liming_product_rate" % префікс
    н = пр["норма_продукту_кг_га"]
    claims.append(C.CanonicalClaim(
        claim_id=норма_id, canonical_id="indicator.liming_product_rate",
        subject_id=суб, grain=зерно,
        value=(E.NumericValue.known(н) if н is not None
               else E.NumericValue.unknown(E.MissingReason.PARTIAL)),
        unit="кг продукту/га" if н is not None else None,
        data_state=E.DataState.AVAILABLE if н is not None
        else E.DataState.PARTIAL,
        finding_state=(E.FindingState.PRESENT if (н or 0) > 0
                       else (E.FindingState.ABSENT if н is not None
                             else E.FindingState.UNKNOWN)),
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        missing_reason=None if н is not None else E.MissingReason.PARTIAL,
        temporal=час, method=метод, input_claim_ids=(потреба_id,),
        source_refs=(джерело,),
        decision=пр["причина"], limit=пр.get("пояснення")))

    # ── ДІЯ · застосовна або прямо незастосовна ───────────────────────
    дія_id = "%s.action.liming" % префікс
    площа = о.area_ha
    застосовна = (н or 0) > 0
    if застосовна and площа is not None:
        claims.append(C.CanonicalClaim(
            claim_id=дія_id, canonical_id="action.liming", subject_id=суб,
            grain=зерно, value=E.NumericValue.known(н * площа),
            unit="кг продукту",
            data_state=E.DataState.AVAILABLE,
            finding_state=E.FindingState.PRESENT,
            origin_type=E.OriginType.DERIVED_CALCULATION,
            effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
            evidence_strength=E.EvidenceStrength.UNASSESSED,
            conflict_state=E.ConflictState.NO_CONFLICT,
            approval_state=E.ApprovalState.NOT_REVIEWED,
            temporal=час, method=метод, input_claim_ids=(норма_id,),
            source_refs=(джерело,),
            decision="дія застосовна на цій одиниці опори",
            limit=пр["причина"]))
    else:
        claims.append(C.CanonicalClaim(
            claim_id=дія_id, canonical_id="action.liming", subject_id=суб,
            grain=зерно,
            value=E.NumericValue.unknown(E.MissingReason.NOT_APPLICABLE),
            unit=None,
            data_state=E.DataState.NOT_APPLICABLE,
            finding_state=E.FindingState.NOT_APPLICABLE,
            origin_type=E.OriginType.DERIVED_CALCULATION,
            effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
            evidence_strength=E.EvidenceStrength.UNASSESSED,
            conflict_state=E.ConflictState.NO_CONFLICT,
            approval_state=E.ApprovalState.NOT_REVIEWED,
            temporal=час, method=метод, input_claim_ids=(норма_id,),
            source_refs=(джерело,),
            decision="дія не застосовна — і це ДІЙСНИЙ результат (§9.1)",
            limit=пр["причина"]))
    return tuple(claims), {"state": стан_id, "cause": причина_id,
                           "requirement": потреба_id, "rate": норма_id,
                           "action": дія_id}


# ── МЕТОД НА ОДНІЙ ОДИНИЦІ ───────────────────────────────────────────

def _метод_на_одиниці(о: RD.SoilObservation, культура, паспорт: ProductPassport):
    """Виклик чинного авторитетного методу. Агрономія тут не переписується."""
    п = liming.потреба(
        о.values.get("pH_KCl"), о.values.get("pH_буф"), культура,
        о.values.get("ЄКО"), о.values.get("H_percent"),
        pH_H2O=о.values.get("pH_H2O"), гранулометрія=о.texture,
        Ca_насичення=о.values.get("Ca_percent"))
    пр = liming.практична_норма(п["норма_CaCO3_кг_га"],
                                о.values.get("ЄКО"), паспорт.passport)
    return {"потреба": п, "практична": пр}


# ── ВАРТІСТЬ ДІЇ НА ОДИНИЦІ · §12 ────────────────────────────────────

def _вартість(о, норма, паспорт, ціна: Optional[PriceQuote],
              операція: Optional[OperationCost], зерно) -> DC.ActionCost:
    """Реальна КОМПОНЕНТА матеріалу плюс явні блокери решти компонент.

    `MISSING COST INPUT != ZERO` (§12.6): чого немає — те блокер із
    названими входами, а не нуль.
    """
    площа = DC.Area(
        value=(E.NumericValue.known(о.area_ha) if о.area_ha is not None
               else E.NumericValue.unknown(E.MissingReason.NOT_MEASURED)),
        unit="га",
        source=о.area_source or "джерело площі не назване",
        grain=зерно,
        purpose="площа під дією для кількості матеріалу й вартості")

    компоненти = []
    # ── матеріал ──────────────────────────────────────────────────────
    бракує = []
    if норма is None or норма <= 0:
        бракує.append("практична норма продукту > 0")
    if not площа.value.is_known:
        бракує.append("площа опори з названим авторитетом")
    if ціна is None:
        бракує.append("дійсна ціна матеріалу з датою й джерелом")
    if бракує:
        компоненти.append(DC.CostComponent(
            component=КОМП_МАТЕРІАЛ,
            amount=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
            currency=(ціна.currency if ціна else "UAH"),
            blocker=DC.Blocker(
                blocker_reason=E.MissingReason.NOT_MEASURED,
                data_state=E.DataState.NOT_MEASURED,
                required_inputs=tuple(бракує), grain=зерно,
                note="компонента матеріалу не рахується: бракує входу. "
                     "Нулем відсутній вхід не стає (§12.6)",
                component=КОМП_МАТЕРІАЛ)))
    else:
        # кг/га → т/га × га × грн/т. Одиниці зводяться явно, не тихо.
        кг_на_га = D(str(норма))
        га = D(str(о.area_ha))
        якщо_т = кг_на_га / D(1000)
        сума = (якщо_т * га * ціна.amount).quantize(D("0.01"))
        компоненти.append(DC.CostComponent(
            component=КОМП_МАТЕРІАЛ,
            amount=E.NumericValue.known(сума),
            currency=ціна.currency,
            rate=E.NumericValue.known(кг_на_га), rate_unit="кг продукту/га",
            area=площа,
            price=E.NumericValue.known(ціна.amount), price_unit=ціна.unit,
            price_date=ціна.price_date, price_source=ціна.price_source))

    # ── внесення ──────────────────────────────────────────────────────
    if операція is None:
        компоненти.append(DC.CostComponent(
            component=КОМП_ВНЕСЕННЯ,
            amount=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
            currency=(ціна.currency if ціна else "UAH"),
            blocker=DC.Blocker(
                blocker_reason=E.MissingReason.NOT_MEASURED,
                data_state=E.DataState.NOT_MEASURED,
                required_inputs=(
                    "ставка операції, НАЗВАНОЇ саме для внесення вапна",
                    "джерело ставки з датою",
                ), grain=_зерно_ворота(зерно),
                note="авторитетної вартості внесення вапна немає. Ставка "
                     "внесення мінеральних добрив вартістю внесення вапна НЕ "
                     "є і не позичається (§12.4, NC-15)",
                component=КОМП_ВНЕСЕННЯ)))
    else:
        компоненти.append(DC.CostComponent(
            component=КОМП_ВНЕСЕННЯ,
            amount=E.NumericValue.known(
                (операція.amount * D(str(о.area_ha))).quantize(D("0.01"))),
            currency=операція.currency,
            rate=E.NumericValue.known(операція.amount),
            rate_unit=операція.unit, area=площа,
            price=E.NumericValue.known(операція.amount),
            price_unit=операція.unit, price_date="—",
            price_source=операція.source))

    # ── реалізація ────────────────────────────────────────────────────
    компоненти.append(DC.CostComponent(
        component=КОМП_РЕАЛІЗАЦІЯ,
        amount=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
        currency=(ціна.currency if ціна else "UAH"),
        blocker=DC.Blocker(
            blocker_reason=E.MissingReason.NOT_MEASURED,
            data_state=E.DataState.NOT_MEASURED,
            required_inputs=(
                "авторитетне джерело вартості реалізації дії",
                "авторитет семантики вартості, який називає обовʼязковий "
                "набір компонент",
            ), grain=_зерно_ворота(зерно),
            note="авторитету повної вартості дії не існує; `COMPONENT COST "
                 "!= FULL TOTAL COST` (§12.2, §12.6)",
            component=КОМП_РЕАЛІЗАЦІЯ)))
    return DC.ActionCost(components=tuple(компоненти))


def _зерно_ворота(зерно):
    """Зерно блокера = зерно шару. Окрема функція, щоб словникові ворота
    стояли в одному місці."""
    return _перевір(зерно, E.ДОЗВОЛЕНІ_ЗЕРНА, "grain")


# ── ВИКОНАННЯ СПРАВИ ─────────────────────────────────────────────────

def виконати(кандидат: RD.Candidate, роль: str, культура,
             паспорт: ProductPassport, ціна: Optional[PriceQuote] = None,
             операція: Optional[OperationCost] = None,
             коренева_тека=None, мета_покриття=None,
             запитані_шви=()) -> DC.DecisionCase:
    """Провести вже ВІДІБРАНУ справу наскрізь і віддати Decision Case."""
    _перевір(роль, DC.ДОЗВОЛЕНІ_РОЛІ, "case_role")
    параметри = _використані_параметри(коренева_тека)
    метод = _провенанс_методу(параметри)
    зерно = кандидат.grain
    суб_справи = кандидат.safe_ref

    усі_claims, одиниці, джерела = [], [], {}
    for індекс, о in enumerate(кандидат.observations, start=1):
        безпечна = о.safe_unit_ref
        суб = "%s · %s" % (суб_справи, безпечна)
        префікс = "p4.m%d.u%d" % (кандидат.masked_number, індекс)
        результат = _метод_на_одиниці(о, культура, паспорт)
        claims, ід = _claims_одиниці(префікс, суб, о, зерно, параметри,
                                     метод, результат)
        усі_claims.extend(claims)
        джерела[_джерело(о).source_id] = _джерело(о)

        п, пр = результат["потреба"], результат["практична"]
        норма = пр["норма_продукту_кг_га"]
        застосовна = (норма or 0) > 0

        реостат = None
        перевід = None
        вартість = None
        блокери = []
        if застосовна:
            стеля, причина_стелі = liming.стеля_за_ємністю(о.values.get("ЄКО"))
            реостат = DC.Rheostat(
                action_canonical_id="action.liming",
                parameter="практична разова норма продукту",
                unit="кг продукту/га",
                working_value=E.NumericValue.known(норма),
                upper_bound=(E.NumericValue.known(стеля) if стеля is not None
                             else E.NumericValue.unknown(
                                 E.MissingReason.NOT_MEASURED)),
                bound_intervened=bool(пр["стеля_втрутилась"]),
                stop_condition="норма нижча за мінімум розсіву %.0f кг/га — "
                               "краще не везти нічого"
                               % liming.МІНІМУМ_РОЗСІВУ,
                reason_code=пр["причина"], reason_text=пр["пояснення"],
                parameters=параметри,
                uncertainty=("інтервал теоретичної потреби %s"
                             % (п.get("інтервал"),)))
            перевід = DC.ProductConversion(
                product=паспорт.product,
                cce_percent=E.NumericValue.known(паспорт.cce),
                chemistry_authority=CANON_PASSPORT,
                chemistry_source=паспорт.source,
                chemistry_status=паспорт.status,
                product_rate=E.NumericValue.known(норма),
                rate_unit="кг продукту/га",
                price_chemistry_seen=(ціна.declared_chemistry_text
                                      if ціна else None))
            вартість = _вартість(о, норма, паспорт, ціна, операція, зерно)
            блокери = [к.blocker for к in вартість.blocked]

        одиниці.append(DC.ZoneResult(
            unit_ref=безпечна, support=кандидат.support, grain=зерно,
            area=DC.Area(
                value=(E.NumericValue.known(о.area_ha)
                       if о.area_ha is not None
                       else E.NumericValue.unknown(
                           E.MissingReason.NOT_MEASURED)),
                unit="га", source=о.area_source or "джерело площі не назване",
                grain=зерно,
                purpose="площа опори для кількості дії й вартості"),
            claim_ids=tuple(c.claim_id for c in claims),
            liming_decision=п["статус"], decision_basis=п["підстава"],
            norm_source=п.get("джерело_норми"),
            theoretical_caco3=(
                E.NumericValue.known(п["норма_CaCO3_кг_га"])
                if п["норма_CaCO3_кг_га"] is not None
                else E.NumericValue.unknown(E.MissingReason.PARTIAL)),
            theoretical_interval=(
                tuple(str(x) for x in п["інтервал"]) if п.get("інтервал")
                else None),
            practical_rate=(E.NumericValue.known(норма) if норма is not None
                            else E.NumericValue.unknown(
                                E.MissingReason.PARTIAL)),
            rheostat=реостат, conversion=перевід, cost=вартість,
            blockers=tuple(б for б in блокери if б is not None),
            flags=tuple(п.get("прапорці") or ())))

    задіяних = sum(1 for u in одиниці if u.action_applicable)
    опора = кандидат.support
    просторовий = DC.SpatialSeam(
        support=опора, applicable_units=задіяних, total_units=len(одиниці),
        note="застосовність показана на опорі %s; фінального ZONAL P4 не "
             "віддає, повне зонування — пізніша фаза (§11)" % опора)

    альтернативи = _альтернативи(кандидат)
    інтерпретація = (
        "%d із %d одиниць опори %s несуть кислотність, за якою чинний метод "
        "робить вапнування застосовним; решта — ні. Вимір, стан, "
        "кандидат-причина й дія лишаються окремими шарами: виміряний pH "
        "історичної втрати врожаю не доводить (§5.1, §5.3)"
        % (задіяних, len(одиниці), опора))

    return DC.DecisionCase(
        case_role=роль, case_ref=суб_справи, soil_support=опора, grain=зерно,
        source_refs=tuple(джерела[k] for k in sorted(джерела)),
        claims=tuple(усі_claims), units=tuple(одиниці),
        interpretation=інтерпретація, alternatives=альтернативи,
        spatial=просторовий, economics_seam=ЕКОНОМІЧНИЙ_БЛОКЕР_P10,
        verification=план_перевірки(опора), method=метод,
        parameters=параметри,
        blockers=(),
        coverage_purpose=мета_покриття,
        requested_seams=tuple(запитані_шви),
        not_farm_recommendation=(роль == DC.CaseRole.AUXILIARY_COVERAGE))


def _альтернативи(кандидат) -> Tuple[DC.Alternative, ...]:
    """Матеріально можливі альтернативні пояснення — за ДОКАЗОМ, не за лічбою.

    Фіксованої кількості немає (§5.3). Альтернатива, якої доказ не лишає
    відкритою, тут не вигадується лише щоб заповнити тест.
    """
    сп = кандидат.observations
    альт = []
    if any(not о.має("pH_буф") for о in сп):
        альт.append(DC.Alternative(
            label="кислотність є, але буферний тест на цих одиницях не "
                  "робився — «скільки» могло б виявитись іншим",
            evidence_note="буферного pH немає на %d з %d одиниць; метод "
                          "переходить на правило слабобуферних за водним pH"
                          % (sum(1 for о in сп if not о.має("pH_буф")), len(сп)),
            data_state=E.DataState.PARTIAL,
            finding_state=E.FindingState.UNKNOWN,
            discriminating_input="буферний pH на тих самих одиницях"))
    if any(о.має("Ca_percent") for о in сп):
        альт.append(DC.Alternative(
            label="обмеження не кислотністю, а катіонним балансом "
                  "(кальцій / магній / калій)",
            evidence_note="частка кальцію від ЄКО виміряна; ворота "
                          "антагонізму — не підстава для норми (BCSR "
                          "оспорено, norms.СТАТУСИ)",
            data_state=E.DataState.AVAILABLE,
            finding_state=E.FindingState.UNKNOWN,
            discriminating_input="відгук урожайності на катіонний баланс "
                                 "при вирівняному pH"))
    альт.append(DC.Alternative(
        label="виміряна кислотність поточна й історичної втрати врожаю не "
              "датує",
        evidence_note="ґрунт відібраний 2026 року; це поточний стан, а не "
                      "стан минулих сезонів (liming.оцінити · метод · ґрунт)",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.UNKNOWN,
        discriminating_input="ряд історичних аналізів того самого зерна"))
    return tuple(альт)


# ── ОРАКУЛ ШВІВ · здатність, не вибір ────────────────────────────────

def оракул_швів(кандидат: RD.Candidate, культура, паспорт: ProductPassport,
                ціна: Optional[PriceQuote] = None,
                операція: Optional[OperationCost] = None) -> frozenset:
    """Які обовʼязкові активні шви кандидат ЗДАТЕН задіяти.

    Знання методне, тому живе тут. Рішення, кого брати, лишається в
    `p4_readiness.обрати_допоміжну` (§0.2, §19): зріз каже «що можливо»,
    готовність каже «кого беремо».
    """
    шви = set()
    for о in кандидат.observations:
        результат = _метод_на_одиниці(о, культура, паспорт)
        п, пр = результат["потреба"], результат["практична"]
        норма = пр["норма_продукту_кг_га"]
        if (норма or 0) <= 0:
            continue
        шви.add(DC.Шов.ЗАСТОСОВНІСТЬ_ДІЇ)
        if (п["норма_CaCO3_кг_га"] or 0) > 0:
            шви.add(DC.Шов.ТЕОРЕТИЧНА_ПОТРЕБА)
        шви.add(DC.Шов.ПРАКТИЧНА_НОРМА)
        шви.add(DC.Шов.РЕОСТАТ)
        if паспорт.cce:
            шви.add(DC.Шов.ПЕРЕВІД_У_ПРОДУКТ)
        шви.add(DC.Шов.ВАРТІСТЬ_ДІЇ)
    return frozenset(шви)


# ── ВОРОТА ВИХОДУ · §17 ──────────────────────────────────────────────

@dataclass(frozen=True)
class ExitGate:
    """Вихід P4. `PASS` / `HOLD` / `FAIL` — ПОХІДНЕ читання структури.

    Збереженого поля-ярлика тут немає навмисно: §17 і §24 GO забороняють
    заводити машинний enum лише під ці три слова.
    """
    primary: DC.DecisionCase
    auxiliary: Optional[DC.DecisionCase]
    primary_completed_honestly: bool
    coverage_search_ran: bool
    coverage_case_found: bool
    violations: Tuple[str, ...] = ()

    def __post_init__(self):
        if self.primary.case_role != DC.CaseRole.PRIMARY:
            raise SliceError("ворота виходу без ОСНОВНОЇ справи")
        if self.auxiliary is not None:
            if self.auxiliary.case_role != DC.CaseRole.AUXILIARY_COVERAGE:
                raise SliceError(
                    "друга справа не оголошена як роль покриття (§2.4)")
            if self.auxiliary.case_ref == self.primary.case_ref:
                raise SliceError(
                    "допоміжна справа та сама, що основна: покриття вимагає "
                    "іншої справи")

    @property
    def covered_seams(self) -> frozenset:
        """`шви(ОСНОВНА) ∪ шви(ДОПОМІЖНА)` — інваріант покриття `DEC-018`."""
        s = self.primary.active_seams
        if self.auxiliary is not None:
            s = s | self.auxiliary.active_seams
        return s

    @property
    def uncovered_seams(self) -> frozenset:
        return DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ - self.covered_seams

    @property
    def coverage_complement_holds(self) -> bool:
        return not self.uncovered_seams

    @property
    def all_violations(self) -> Tuple[str, ...]:
        біди = list(self.violations)
        # COV-G2 · виконана ДОПОМІЖНА мусить задіяти КОЖЕН запитаний шов.
        if self.auxiliary is not None:
            запитані = frozenset(self.auxiliary.requested_seams)
            не_задіяні = запитані - self.auxiliary.active_seams
            if не_задіяні:
                біди.append(
                    "COV-G2: допоміжна справа не задіяла запитаних швів %s — "
                    "оракул покриття розійшовся з виконанням"
                    % sorted(не_задіяні))
            # §18.5 · допоміжна НЕ змінює висновку основної.
            if self.auxiliary.case_ref == self.primary.case_ref:
                біди.append("COV-G3: допоміжна підмінила основну")
        # Агрономічного зведення двох справ немає й бути не може (§2.5).
        if self.primary.coverage_purpose is not None:
            біди.append("основна справа несе мету покриття (§0.2)")
        return tuple(біди)

    @property
    def result(self) -> str:
        """`FAIL` → `HOLD` → `PASS`. Порядок не випадковий: порушення
        контракту старше за нестачу покриття."""
        if self.all_violations:
            return "FAIL"
        if not self.primary_completed_honestly:
            return "HOLD"
        if not self.coverage_complement_holds:
            return "HOLD"
        return "PASS"

    @property
    def hold_reason(self) -> Optional[str]:
        if self.result != "HOLD":
            return None
        if not self.primary_completed_honestly:
            return "ОСНОВНА справа не дійшла чесно до свого рішення (§17.4)"
        if self.coverage_search_ran and not self.coverage_case_found:
            return ("ОСНОВНА не задіяла обовʼязкових активних швів, а "
                    "справжньої ДОПОМІЖНОЇ з ПОВНИМ доповненням немає. "
                    "Часткова справа не обирається (§17.4, §18.3)")
        return ("обовʼязкові активні шви P4 не задіяні цілком: %s"
                % sorted(self.uncovered_seams))

    def payload(self) -> Dict:
        return {
            "schema": "fieldfactor.p4_exit_gate/1",
            "result": self.result,
            "hold_reason": self.hold_reason,
            "violations": list(self.all_violations),
            "primary_completed_honestly": self.primary_completed_honestly,
            "primary_safe_ref": self.primary.case_ref,
            "primary_decision": self.primary.agronomic_decision,
            "primary_action_applicable": self.primary.action_applicable,
            "primary_seams": sorted(self.primary.active_seams),
            "coverage_search_ran": self.coverage_search_ran,
            "coverage_case_found": self.coverage_case_found,
            "auxiliary_safe_ref": (None if self.auxiliary is None
                                   else self.auxiliary.case_ref),
            "auxiliary_seams": (None if self.auxiliary is None
                                else sorted(self.auxiliary.active_seams)),
            "auxiliary_requested_seams": (
                None if self.auxiliary is None
                else sorted(self.auxiliary.requested_seams)),
            "required_active_seams": sorted(DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ),
            "covered_seams": sorted(self.covered_seams),
            "uncovered_seams": sorted(self.uncovered_seams),
            "coverage_complement_holds": self.coverage_complement_holds,
            "later_phase_blockers_allowed_by": "DEC-016 · §17.2",
            # Поправлено DEC-019: ворота звужені. Старе формулювання казало
            # «P5» цілком і тепер суперечило б ухваленому рішенню.
            "downstream_gate": {
                "closed_until_final_p4_pass": ["P5B", "screen_03",
                                               "screen_03_1"],
                "not_held_by_p4_gate": ["P5A"],
                "authority": "DEC-019 · §17.6 поправка 1.1",
            },
            "full_total_action_cost_declared": False,
            "final_zonal_issued": False,
            "farm_aggregation_of_two_roles": False,
        }


def звести(primary, auxiliary, primary_completed_honestly,
           coverage_search_ran, coverage_case_found, violations=()):
    """Один архітектурний результат P4 з двох рольових чеків (§18.6).

    Агрономічним зведенням по господарству це НЕ стає (§2.5).
    """
    return ExitGate(primary=primary, auxiliary=auxiliary,
                    primary_completed_honestly=primary_completed_honestly,
                    coverage_search_ran=coverage_search_ran,
                    coverage_case_found=coverage_case_found,
                    violations=tuple(violations))
