# -*- coding: utf-8 -*-
"""Сторожа вертикального зрізу P4 · кислотність → вапнування.

ЧОМУ ВОНА ЗʼЯВИЛАСЬ. P4 — перша справжня реалізація під залоченою
архітектурою системи рішень. Контракт зрізу §15 і протокол готовності §17
перелічують рівно ті підміни, якими така реалізація звично розсипається:
відсутнє стає нулем, похідне видає себе за сире, модель за вимір, одна зона
за композит поля, ціна за хімію, внесення добрив за внесення вапна,
часткове покриття за повне, господарський параметр за універсальну істину.
Сторожа ламається на кожній із них окремо.

ДАНІ ГОСПОДАРСТВА В ЦІЙ СТОРОЖІ НЕ ВИКОРИСТОВУЮТЬСЯ: усе синтетичне.
Синтетика НЕ задовольняє вимоги реального прогону — реальний прогін живе
окремо й віддає свій чек у звіті, а не тут.

ЧЕРВОНИЙ РОЗДІЛ — що саме мусить впасти:

 1. НЕЙТРАЛЬНІСТЬ ВИБОРУ ОСНОВНОЇ. Ознака, яку вирішує лабораторія над
    пробою, у ранжування ОСНОВНОЇ не заходить (NC-13).
 2. НІЧИЯ РОЗВʼЯЗУЄТЬСЯ МАСКОВАНИМ НОМЕРОМ, не площею й не нормою.
 3. ОДНА ЯВНА ЗОНА ≠ КОМПОЗИТ ПОЛЯ. Лічба опори не визначає.
 4. КОМПОЗИТ НЕ РОБИТЬСЯ ІЗ ЗОНИ.
 5. ТОЧКИ НЕ СТАЮТЬ ПОВЕРХНЕЮ САМІ.
 6. pH_KCl ≠ pH_H2O ≠ БУФЕРНИЙ pH.
 7. ВІДСУТНЄ ≠ НУЛЬ.
 8. ЧЕРНЕТКОВИЙ КАНОНІЧНИЙ ID У ЛАНЦЮГУ P4.
 9. ПЕРЕХІД ЗЕРНА БЕЗ ПРАВИЛА.
10. БИТА СТРУКТУРА DECISION CASE НЕ БУДУЄТЬСЯ.
11. БИТИЙ БЛОКЕР НЕ БУДУЄТЬСЯ. Проза-TODO блокером не є.
12. НЕДЕТЕРМІНОВАНА СЕРІАЛІЗАЦІЯ.
13. ІСТОРИЧНІ ПРИЧИННІ ГРОШІ КИСЛОТНОСТІ.
14. ІМПОРТ LEGACY-ГРОШЕЙ ҒРУНТУ.
15. ЧИТАННЯ LEGACY-АРТЕФАКТА НАПРЯМУ.
16. ХІМІЯ З ДОВІДНИКА ЦІН ПОВЕРХ КАНОНІЧНОГО ПАСПОРТА.
17. ВНЕСЕННЯ ДОБРИВ ЯК ВНЕСЕННЯ ВАПНА.
18. ПОВНА ВАРТІСТЬ ДІЇ З ЧАСТКОВИХ КОМПОНЕНТ.
19. ПЛОЩА БЕЗ ДЖЕРЕЛА, ЗЕРНА Й ПРИЗНАЧЕННЯ.
20. ГОСПОДАРСЬКИЙ ПАРАМЕТР ЯК УНІВЕРСАЛЬНЕ ЗАТВЕРДЖЕНЕ ЗАМОВЧУВАННЯ.
21. ЧИСЛОВИЙ КРИТЕРІЙ ПЕРЕВІРКИ, ЯКОГО АВТОРИТЕТ НЕ ДАЄ.
22. COV-G1 · ЧАСТКОВЕ ПОКРИТТЯ ДАЄ ПРАВО НА РОЛЬ.
23. COV-G2 · ДОПОМІЖНА НЕ ЗАДІЯЛА ЗАПИТАНОГО ШВА.
24. COV-G3 · ЧАСТКОВЕ ПОКРИТТЯ ПРОХОДИТЬ ВОРОТА.
25. ФІНАЛЬНИЙ ZONAL ІЗ P4.
26. ВИНЕСЕННЯ КОНСТАНТ ЗМІНИЛО ЧИСЛО МЕТОДУ.
"""
import dataclasses
import decimal
import io
import json
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))
sys.stdout.reconfigure(encoding="utf-8")

from app.core import canonical_claims as C  # noqa: E402
from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core import liming  # noqa: E402
from app.core import p4_decision_case as DC  # noqa: E402
from app.core import p4_readiness as RD  # noqa: E402
from app.core import p4_runner as RN  # noqa: E402
from app.core import p4_vertical_slice as VS  # noqa: E402
from app.core import parameter_authority as PA  # noqa: E402

D = decimal.Decimal
біди = []
зроблено = []


def chk(назва, умова, деталі=""):
    зроблено.append((назва, bool(умова), деталі))
    if not умова:
        біди.append("%s · %s" % (назва, деталі))
    return bool(умова)


def падає(назва, тіло, очікувані=(DC.P4Error, E.EvidenceError, ValueError,
                                  KeyError, TypeError)):
    """Червоні ворота: виклик МУСИТЬ упасти. Тихий успіх — це провал."""
    try:
        тіло()
    except очікувані as e:
        зроблено.append((назва, True, type(e).__name__))
        return True
    except Exception as e:  # падіння не тим типом — теж дефект
        зроблено.append((назва, False, "упало не тим типом: %r" % (e,)))
        біди.append("%s · упало не тим типом: %r" % (назва, e))
        return False
    зроблено.append((назва, False, "НЕ впало"))
    біди.append("%s · НЕ впало" % назва)
    return False


# ── СИНТЕТИЧНІ ФІКСТУРИ · ЖОДНОГО РЯДКА ГОСПОДАРСТВА ─────────────────
#
# Паспорт і ціна тут вигадані. Саме тому цей файл НЕ може задовольнити
# вимогу реального прогону — і не претендує на це.
СИНТ_ПАСПОРТ = VS.ProductPassport(
    product="синтетичний карбонат",
    passport={"назва": "СИНТ-карбонат", "тип": "карбонат", "CaO": 40.0,
              "MgO": 2.0, "статус": "SYNTHETIC_FIXTURE",
              "джерело": "синтетична фікстура сторожі, не протокол"})
СИНТ_ЦІНА = VS.PriceQuote(
    product="СИНТ-карбонат", amount=D("500"), currency="UAH", unit="т",
    price_date="2026-01-01", price_source="синтетична фікстура сторожі",
    declared_chemistry_text="CaO 99 % · НАВМИСНО розбіжна з паспортом")


def обсерв(unit, *, pH_KCl=4.6, pH_буф=6.2, ЄКО=12.0, H=30.0, Ca=50.0,
           pH_H2O=5.4, зона=True, координати=None, композит=False,
           площа=10.0, дата="2026-01-15", протокол="СИНТ-1",
           проба="СИНТ-1-1", текстура="LOAM"):
    return RD.SoilObservation(
        field_key="СИНТ_F%s" % unit, unit_key="СИНТ_U%s" % unit,
        unit_number=unit, protocol=протокол, sample_id=проба,
        source_kind="синтетична фікстура", source_location="пам'ять сторожі",
        sampled_at=дата,
        values={"pH_KCl": pH_KCl, "pH_буф": pH_буф, "ЄКО": ЄКО,
                "H_percent": H, "Ca_percent": Ca, "pH_H2O": pH_H2O},
        texture=текстура, zone_associated=зона, field_composite=композит,
        coordinates=координати, area_ha=площа,
        area_source="синтетичний полігон", raw_backed=True)


def кандидат(маска, спостереження, опора=None):
    сп = tuple(спостереження)
    поле = "СИНТ_F%d" % маска
    сп = tuple(
        RD.SoilObservation(**dict(о.__dict__, field_key=поле,
                                  unit_key="%s_U%s" % (поле, о.unit_number)))
        for о in сп)
    return RD.Candidate(
        masked_number=маска, field_key=поле, observations=сп,
        support=опора or RD.класифікувати_опору(сп),
        registry_marked_analysed=True)


def справа(к, роль=DC.CaseRole.PRIMARY, **kw):
    return VS.виконати(к, роль, None, СИНТ_ПАСПОРТ, СИНТ_ЦІНА, None, **kw)


# ─────────────────────────────────────────────────────────────────────
# ЗЕЛЕНИЙ РОЗДІЛ
# ─────────────────────────────────────────────────────────────────────

# ── опора з провенансу, не з лічби ───────────────────────────────────
одна_зона = (обсерв(1),)
chk("1 одна явна зона лишається ZONE_SAMPLED",
    RD.класифікувати_опору(одна_зона) == DC.SoilSupport.ZONE_SAMPLED,
    RD.класифікувати_опору(одна_зона))
chk("1a девʼять явних зон — та сама опора",
    RD.класифікувати_опору(tuple(обсерв(i) for i in range(1, 10)))
    == DC.SoilSupport.ZONE_SAMPLED)
chk("1b композит поля без привʼязки до зони",
    RD.класифікувати_опору((обсерв(1, зона=False, композит=True),))
    == DC.SoilSupport.FIELD_COMPOSITE)
chk("1c справжні координати → GRID_OR_POINT_SAMPLED",
    RD.класифікувати_опору(
        (обсерв(1, зона=False, координати=(50.1, 28.1)),))
    == DC.SoilSupport.GRID_OR_POINT_SAMPLED)
chk("1d без опори — NONE, і це не «немає проблеми»",
    RD.класифікувати_опору((обсерв(1, зона=False),)) == DC.SoilSupport.NONE)

# ── аналітична тожсамість pH ─────────────────────────────────────────
pH_ІД = ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph")
chk("2 три pH — три РІЗНІ канонічні ID", len(set(pH_ІД)) == 3)
chk("2a загального `indicator.ph` у реєстрі немає",
    not R.has_entity("indicator.ph") and not R.has_entity("indicator.phh"))
chk("2b колонки джерела не взаємозамінні в методі",
    RD.КОЛОНКИ_pH == ("pH_KCl", "pH_H2O", "pH_буф"))

# ── канонічний ланцюг залочений ──────────────────────────────────────
ЛАНЦЮГ = ("indicator.ph_kcl", "indicator.ph_h2o", "indicator.buffer_ph",
          "indicator.cec", "indicator.h_saturation", "state.soil_acidity",
          "cause.soil_acidity_constraint", "action.liming",
          "indicator.lime_requirement", "indicator.liming_product_rate")
не_залочені = [i for i in ЛАНЦЮГ
               if R.get_entity(i).source_contract != R.BASE_CONTRACT
               or R.get_entity(i).lifecycle_state != R.LifecycleState.ACTIVE]
chk("3 усі 10 ID ланцюга P4 — із ЗАЛОЧЕНОГО каталогу й ACTIVE",
    not не_залочені, str(не_залочені))
chk("3a REGISTERED != OWNER-APPROVED: розширення лишається REGISTER_ONLY",
    all(R.get_entity(i).lifecycle_state == R.LifecycleState.REGISTER_ONLY
        for i in sorted(R.РОЗШИРЕННЯ_БЛОКУ_5)))

# ── вибір ОСНОВНОЇ · нейтральність за підписом ───────────────────────
import inspect  # noqa: E402

параметри_вибору = set(inspect.signature(RD.обрати_основну).parameters)
chk("4 вибір ОСНОВНОЇ не приймає ні методу, ні результату, ні ціни",
    параметри_вибору == {"кандидати", "ознаки"}, str(sorted(параметри_вибору)))
chk("4a усі ознаки ОСНОВНОЇ — властивості провенансного конверта",
    all(о.kind == RD.FeatureKind.PROVENANCE_ENVELOPE
        for о in RD.ОЗНАКИ_ОСНОВНОЇ))

# Нічия: три кандидати з однаковим провенансом. Площі й кислотність різні
# НАВМИСНО — вони не мусять ні на що впливати.
к_нічия = [
    кандидат(70, (обсерв(1, pH_KCl=4.0, площа=900.0),)),
    кандидат(12, (обсерв(1, pH_KCl=7.4, площа=0.5),)),
    кандидат(40, (обсерв(1, pH_KCl=5.5, площа=50.0),)),
]
обраний, чек = RD.обрати_основну(к_нічия)
chk("5 нічия розвʼязана МАСКОВАНИМ НОМЕРОМ за зростанням",
    обраний.masked_number == 12 and чек["tie_break_used"],
    "обрано %s" % обраний.safe_ref)
chk("5a найкисліший і найбільший кандидати переваги НЕ отримали",
    обраний.masked_number != 70)
chk("5b чек каже прямо, що агрономічний результат участі не брав",
    чек["agronomic_outcome_used"] is False
    and чек["agronomic_outcome_available_to_selection"] is False)
chk("5c безпечне посилання — маскований номер, не код поля",
    обраний.safe_ref == "поле №12 бази" and "ZH_" not in обраний.safe_ref)

# ── виконання синтетичної справи ─────────────────────────────────────
к_дія = кандидат(5, (обсерв(1, pH_KCl=4.4, pH_буф=6.0, ЄКО=10.0),
                     обсерв(2, pH_KCl=7.3, pH_буф=None, ЄКО=28.0,
                            pH_H2O=7.1)))
с_дія = справа(к_дія)
chk("6 справа будується й несе обидві одиниці опори",
    len(с_дія.units) == 2 and с_дія.action_applicable)
chk("6a теоретична потреба й практична норма — РІЗНІ числа",
    any(u.theoretical_caco3.is_known and u.practical_rate.is_known
        and u.theoretical_caco3.amount != u.practical_rate.amount
        for u in с_дія.units))
chk("6b задіяні шви названі машинно",
    DC.Шов.ЗАСТОСОВНІСТЬ_ДІЇ in с_дія.active_seams
    and DC.Шов.ВАРТІСТЬ_ДІЇ in с_дія.active_seams,
    str(sorted(с_дія.active_seams)))
chk("6c NO ACTION на одній одиниці не ламає справи",
    any(not u.action_applicable for u in с_дія.units))
chk("6d шар `action.liming` на незастосовній одиниці — NOT_APPLICABLE",
    any(c.finding_state == E.FindingState.NOT_APPLICABLE
        for c in с_дія.claims if c.canonical_id == "action.liming"))

# ── відсутнє ≠ нуль ──────────────────────────────────────────────────
без_буфера = справа(кандидат(6, (обсерв(1, pH_буф=None),)))
буф_claims = [c for c in без_буфера.claims
              if c.canonical_id == "indicator.buffer_ph"]
chk("7 невимірений буферний pH НЕ став нулем",
    all(not c.value.is_known and c.data_state == E.DataState.NOT_MEASURED
        and c.missing_reason == E.MissingReason.NOT_MEASURED
        for c in буф_claims), str(len(буф_claims)))
падає("RED 7a відсутня величина не віддає числа",
      lambda: E.NumericValue.unknown(E.MissingReason.NOT_MEASURED).amount,
      (E.UnknownValueError,))
падає("RED 7b NOT_MEASURED разом із відомим числом",
      lambda: C.CanonicalClaim(
          claim_id="x", canonical_id="indicator.cec", subject_id="s",
          grain=E.Grain.ZONE, value=E.NumericValue.known(0), unit="мекв/100 г",
          data_state=E.DataState.NOT_MEASURED,
          finding_state=E.FindingState.PRESENT,
          origin_type=E.OriginType.DERIVED_CALCULATION,
          effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
          evidence_strength=E.EvidenceStrength.UNASSESSED,
          conflict_state=E.ConflictState.NO_CONFLICT,
          approval_state=E.ApprovalState.NOT_REVIEWED,
          temporal=E.TemporalValidity(
              temporal_state=E.TemporalState.DATE_UNKNOWN)))

# ── історичні причинні гроші кислотності ─────────────────────────────
причини = [c for c in с_дія.claims
           if c.canonical_id == "cause.soil_acidity_constraint"]
chk("8 кандидат-причина НЕ проходить гейтів права на причинні гроші",
    причини and not any(C.claim_permits_cause_money(c) for c in причини))
chk("8a жоден claim справи не придатний до історичних причинних грошей",
    not any(C.claim_permits_cause_money(c) for c in с_дія.claims))
chk("8b `pH FINDING != PROVEN HISTORICAL YIELD LOSS`: ефект не оцінений",
    all(c.missing_reason == E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN
        for c in причини))

# ── альтернативні пояснення · без вигаданої кількості ────────────────
chk("9 альтернативи є й жодна не вигадана під лічбу",
    len(с_дія.alternatives) >= 1
    and all(a.evidence_note for a in с_дія.alternatives),
    "альтернатив %d" % len(с_дія.alternatives))

# ── реостат і межа ───────────────────────────────────────────────────
з_реостатом = [u for u in с_дія.units if u.rheostat is not None]
chk("10 реостат несе межу, стоп-умову, причину й провенанс параметрів",
    з_реостатом and all(
        u.rheostat.upper_bound.is_known and u.rheostat.stop_condition
        and u.rheostat.reason_code and u.rheostat.parameters
        for u in з_реостатом))

# ── перевід у продукт · хімія тільки з паспорта ──────────────────────
перевід = [u.conversion for u in с_дія.units if u.conversion is not None]
chk("11 CCE взято з ПАСПОРТА, не з тексту довідника цін",
    перевід and all(
        п.chemistry_authority == "CANON_PRODUCT_PASSPORT"
        and abs(float(п.cce_percent.amount) - СИНТ_ПАСПОРТ.cce) < 1e-9
        for п in перевід))
chk("11a розбіжний опис із довідника цін ЗАПИСАНИЙ, а не застосований",
    перевід and all("99" in (п.price_chemistry_seen or "") for п in перевід))

# ── вартість дії · компонента, не повна ──────────────────────────────
вартості = [u.cost for u in с_дія.units if u.cost is not None]
chk("12 оголошена область вартості — ТІЛЬКИ компоненти",
    вартості and all(в.declared_scope == "COMPONENT_ONLY"
                     and в.declares_full_total is False for в in вартості))
chk("12a компонента матеріалу порахована з провенансом",
    вартості and all(
        any(к.component == "MATERIAL" and к.amount.is_known
            and к.price_date and к.price_source and к.area
            for к in в.components) for в in вартості))
chk("12b внесення й реалізація — ЯВНІ блокери з названими входами",
    вартості and all(
        {к.component for к in в.blocked} == {"APPLICATION", "IMPLEMENTATION"}
        and all(к.blocker.required_inputs for к in в.blocked)
        for в in вартості))
# арифметика компоненти: 3 т/га × 10 га × 500 грн/т = 15 000 грн
к_арифм = кандидат(7, (обсерв(1, pH_KCl=4.0, pH_буф=5.6, ЄКО=10.0,
                              площа=10.0),))
с_арифм = справа(к_арифм)
мат = [к for к in с_арифм.units[0].cost.components
       if к.component == "MATERIAL"][0]
очікувано = (D(str(с_арифм.units[0].practical_rate.amount)) / D(1000)
             * D("10.0") * D("500")).quantize(D("0.01"))
chk("12c арифметика матеріалу точна в Decimal",
    мат.amount.amount == очікувано, "%s vs %s" % (мат.amount.amount, очікувано))
chk("12d площа несе джерело, зерно й призначення",
    мат.area.source and мат.area.grain == E.Grain.ZONE and мат.area.purpose)

# ── шов P10 ──────────────────────────────────────────────────────────
chk("13 очікуваний відгук — типізований блокер P10 з названими входами",
    с_дія.economics_seam.owner_phase == "P10"
    and len(с_дія.economics_seam.required_inputs) >= 4
    and с_дія.economics_seam.data_state == E.DataState.METHOD_UNDEFINED)

# ── план перевірки ───────────────────────────────────────────────────
chk("14 план перевірки якісний і повний",
    с_дія.verification.criterion_kind == "QUALITATIVE_RULE_BASED"
    and с_дія.verification.what_to_measure and с_дія.verification.when_rule
    and с_дія.verification.success_criterion)
chk("14a числового ΔpH у критерії немає",
    not any(с.isdigit() for с in с_дія.verification.success_criterion))

# ── просторовий шов ──────────────────────────────────────────────────
chk("15 фінального ZONAL P4 не віддає",
    с_дія.spatial.final_zonal is False
    and с_дія.spatial.interpolated is False)

# ── провенанс параметрів ─────────────────────────────────────────────
chk("16 родина liming_method оголошена в індексі авторитету",
    "liming_method" in PA.parameter_ids())
chk("16a стан родини — MIXED, а не підвищений до OWNER_APPROVED",
    PA.authority("liming_method").approval_state == PA.ApprovalState.MIXED)
chk("16b родина в переліку ДОВЕДЕНО різнорідних",
    "liming_method" in PA.РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ)
chk("16c індекс авторитету без власних порушень",
    not PA.validate_authorities(), str(PA.validate_authorities()[:2]))
chk("16d кожен використаний параметр несе область, статус і хеш",
    с_дія.parameters and all(
        p.scope and p.status and len(p.content_sha256) == 64
        for p in с_дія.parameters))
chk("16e жоден параметр не поданий як універсальний затверджений",
    not any(p.is_universal_approved for p in с_дія.parameters))
chk("16f господарські розділи справді названі FARM",
    {p.section for p in с_дія.parameters
     if p.scope == "FARM"} >= {"стеля_практичної_норми", "маса_шару",
                               "стеля_водню_за_бендом"})

# ── винесення констант не змінило методу ─────────────────────────────
_арт = json.load(io.open(
    КОРІНЬ / "app" / "core" / "фактор_поля" / "params"
    / "вапнування_параметри.json", encoding="utf-8"))
ЛІТЕРАЛИ = {
    "СТЕЛЯ_H": {"B1": 15, "B2": 15, "B3": 13, "B4": 13, "B5": 12, "B6": 10,
                "B7": 10, "B8": 9, "B9": 9, "B10": 8, "B11": 8},
    "БУФЕР_ПРАЦЮЄ_ДО": 6.75, "ЄКО_БУФЕР_ПРАЦЮЄ_ВІД": 5.0,
    "ЦІЛІ_ВОДНОГО_pH": {"легкий": 6.0, "середній": 6.2, "важчий": 6.5},
    "ДЕФІЦИТ_БЕЗ_ДІЇ": 0.3, "ДЕФІЦИТ_СЕРЕДНІЙ": 0.6,
    "СЛАБОБУФЕРНА_МЕНША": 2000.0, "СЛАБОБУФЕРНА_БІЛЬША": 4000.0,
    "РАЗОВА_СТЕЛЯ_ПІСКІВ": 4000.0, "Ca_НАСИЧЕННЯ_ДОСИТЬ": 65.0,
    "МЕКВ_НА_25СМ": 500.43 * 3.25, "ГЛИБИНА_БАЗИ_СМ": 25.0,
    "ГЛИБИНА_ЗАРОБКИ_СМ": 20.0, "ЄКО_МЕЖА_СТЕЛІ": 25.0,
    "СТЕЛЯ_НИЗЬКОЇ_ЄКО": 3000.0, "СТЕЛЯ_ВИЩОЇ_ЄКО": 4500.0,
    "МІНІМУМ_РОЗСІВУ": 500.0, "СИГМ_ДЛЯ_РІШЕННЯ": 2.0,
    "ВАЖКІ": ("CLAY", "SILTY CLAY", "SANDY CLAY", "CLAY LOAM",
              "SILTY CLAY LOAM", "SANDY CLAY LOAM"),
    "ЛЕГКІ": ("SAND", "LOAMY SAND", "SANDY LOAM"),
    "КЛАСИ_НОРМИ": ((0.0, 1.0), (1.0, 2.0), (2.0, 3.0), (3.0, 4.0),
                    (4.0, 4.5)),
    "БЕНДИ_ЄКО": (("B1", 0, 4), ("B2", 4, 7), ("B3", 7, 10), ("B4", 10, 15),
                  ("B5", 15, 20), ("B6", 20, 25), ("B7", 25, 30),
                  ("B8", 30, 40), ("B9", 40, 50), ("B10", 50, 65),
                  ("B11", 65, float("inf"))),
}
розійшлись = [к for к, в in ЛІТЕРАЛИ.items()
              if getattr(liming, к) != в
              or type(getattr(liming, к)) is not type(в)]
chk("17 винесені константи ДОСЛІВНО ті самі, і тих самих типів",
    not розійшлись, str(розійшлись))
chk("17a артефакт не дублює norms.МЕКВ_H_CaCO3",
    "500.43" not in json.dumps(_арт, ensure_ascii=False))
chk("17b артефакт прямо каже, що числа не універсальні",
    "універсальним замовчуванням" in _арт["не_універсальні"]
    and "OD-2" in _арт["не_універсальні"])

# метод на синтетичних зонах — ті самі виходи, що в літеральної версії
# Очікування знято з ЛІТЕРАЛЬНОЇ версії методу до винесення констант і
# стоїть тут числами, а не перерахунком тим самим кодом: інакше ворота
# порівнювали б код сам із собою.
_ОЧІКУВАНО = (
    # pH_KCl · pH_буф · ЄКО · pH_H2O · статус · CaCO3 кг/га · продукт кг/га
    (4.4, 6.0, 10.0, 5.4, "вапнування", 14117.1, 3000.0),
    (7.3, None, 28.0, 7.1, "без вапнування", 0.0, 0.0),
    (5.2, 6.62, 19.75, 5.9, "вапнування", 2923.6, 3000.0),
    (6.3, None, 25.58, 6.4, "без вапнування", 0.0, 0.0),
    (4.9, None, 4.2, 5.1, "вапнування", 4000.0, 3000.0),
)
розбіг = []
for kcl, буф, еко, h2o, ст, caco3, прод in _ОЧІКУВАНО:
    п = liming.потреба(kcl, буф, None, еко, 30.0, pH_H2O=h2o,
                       гранулометрія="LOAM", Ca_насичення=50.0)
    пр = liming.практична_норма(п["норма_CaCO3_кг_га"], еко,
                                СИНТ_ПАСПОРТ.passport)
    факт = (п["статус"],
            round(п["норма_CaCO3_кг_га"], 1)
            if п["норма_CaCO3_кг_га"] is not None else None,
            round(пр["норма_продукту_кг_га"], 1)
            if пр["норма_продукту_кг_га"] is not None else None)
    if факт != (ст, caco3, прод):
        розбіг.append((kcl, буф, еко, факт, (ст, caco3, прод)))
chk("17c метод на синтетичних входах віддає ТІ САМІ числа, що до винесення",
    not розбіг, str(розбіг))

# ── детермінована серіалізація ───────────────────────────────────────
s1 = справа(к_дія).serialize()
s2 = справа(кандидат(5, (обсерв(1, pH_KCl=4.4, pH_буф=6.0, ЄКО=10.0),
                         обсерв(2, pH_KCl=7.3, pH_буф=None, ЄКО=28.0,
                                pH_H2O=7.1)))).serialize()
chk("18 однакові входи → байт-рівна семантична серіалізація",
    s1 == s2, "%d vs %d байт" % (len(s1), len(s2)))
chk("18a у семантичному вмісті немає run_id і годинника",
    "run_id" not in s1 and "timestamp" not in s1)
chk("18b Decimal передано рядком, не float",
    '"amount":"' in s1)
_пейлоад = справа(к_дія).semantic_payload()
chk("18c ключі відсортовані незалежно від порядку вставки",
    DC.canonical_json(_пейлоад)
    == DC.canonical_json(dict(reversed(list(_пейлоад.items())))))

# ── ізоляція legacy · ОБИДВА боки ────────────────────────────────────
#
# Перелік заборонених носіїв живе ТУТ, а не в рантаймі: сторожа
# legacy-мостика ловить своїх споживачів пошуком власної назви в кожному
# `.py` поза текою `перевірки/`, і назвати його в `app/core/` означало б
# самому впасти в її ворота. Місце заборони — сторожа.
ЗАБОРОНЕНІ_НОСІЇ = (
    "app.core.відгук_ґрунту",          # крива відгуку ґрунту в гроші
    "app.core.площини_поля",           # розподільник legacy-грошей
    "app.core.звіт_дані",              # збірка legacy-екранів
    "app.core." + "legacy_canonical_adapter",   # мостик тожсамостей
    "app.core.report_vertical_slice",  # канонічний звіт тягне мостик
    "app.core.canonical_money_ledger",  # бронювання історичних грошей
    "app.core.farm_report",            # звіт господарства
)
_порушення_імпорту = RN.межа_імпортів(ЗАБОРОНЕНІ_НОСІЇ)
chk("19 жоден модуль P4 не затягує legacy-грошей ґрунту навіть транзитивно",
    not _порушення_імпорту, str(_порушення_імпорту))
chk("19a CANARY обхід графа справді відбувся: власні модулі P4 видно",
    all(м in __import__("sys").modules for м in RN.МОДУЛІ_P4))
падає("19b ворота без заборон не тримають істини ні про що",
      lambda: RN.межа_імпортів(()), (RN.RunnerError,))
chk("19c перелік носіїв покриває і криву відгуку, і розподільник",
    {"app.core.відгук_ґрунту", "app.core.площини_поля"}
    <= set(ЗАБОРОНЕНІ_НОСІЇ))

# ── покриття · інваріант DEC-018 ─────────────────────────────────────
основна_без_дії = справа(кандидат(20, (обсерв(1, pH_KCl=7.3, pH_буф=None,
                                              ЄКО=30.0, pH_H2O=7.1),)))
chk("20 ОСНОВНА з NO ACTION не задіює активних швів — і це не провал",
    not основна_без_дії.action_applicable
    and основна_без_дії.active_seams == frozenset()
    and len(основна_без_дії.evaluated_layers) >= 8)
незадіяні = DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ - основна_без_дії.active_seams
chk("20a незадіяними лишились усі шість обовʼязкових активних швів",
    незадіяні == DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ)

повний = кандидат(30, (обсерв(1, pH_KCl=4.4, pH_буф=6.0, ЄКО=10.0),))
частковий = кандидат(31, (обсерв(1, pH_KCl=4.4, pH_буф=6.0, ЄКО=10.0),))


def оракул_повний(к):
    return VS.оракул_швів(к, None, СИНТ_ПАСПОРТ, СИНТ_ЦІНА, None)


def оракул_частковий(к):
    """Той самий кандидат, але здатен лише на частину швів."""
    return frozenset({DC.Шов.ЗАСТОСОВНІСТЬ_ДІЇ, DC.Шов.ПРАКТИЧНА_НОРМА})


обр, чек_п = RD.обрати_допоміжну([повний], незадіяні, оракул_повний)
chk("21 повне доповнення дає право на роль покриття",
    обр is not None and чек_п["result"] == "AUXILIARY COVERAGE CASE SELECTED")
chk("21a чек покриття прямо каже, що це не рекомендація господарству",
    "НЕ ПОЛЕ РЕКОМЕНДАЦІЇ" in чек_п["statement"])

# COV-G1 · часткове покриття права на роль НЕ дає
обр_ч, чек_ч = RD.обрати_допоміжну([частковий], незадіяні, оракул_частковий)
chk("COV-G1 часткове покриття НЕ дає права на роль допоміжної",
    обр_ч is None
    and чек_ч["result"] == "NO VALID AUXILIARY COVERAGE CASE FOUND"
    and чек_ч["partially_covering_rejected"],
    str(чек_ч["result"]))
chk("COV-G1a відкинутий частковий названий поіменно зі своїми прогалинами",
    чек_ч["partially_covering_rejected"][0]["misses"])

# COV-G3 · часткове покриття НІКОЛИ не проходить воріт
ворота_часткові = VS.звести(
    primary=основна_без_дії, auxiliary=None,
    primary_completed_honestly=True, coverage_search_ran=True,
    coverage_case_found=False)
chk("COV-G3 без повного доповнення ворота P4 дають HOLD, не PASS",
    ворота_часткові.result == "HOLD"
    and ворота_часткові.uncovered_seams == DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ,
    ворота_часткові.result)
chk("COV-G3a причина HOLD названа словами контракту",
    "ПОВНИМ доповненням" in (ворота_часткові.hold_reason or ""))

# повне доповнення → PASS
допоміжна_повна = справа(
    повний, роль=DC.CaseRole.AUXILIARY_COVERAGE,
    мета_покриття="покриття обовʼязкових активних швів",
    запитані_шви=tuple(sorted(незадіяні)))
ворота_повні = VS.звести(
    primary=основна_без_дії, auxiliary=допоміжна_повна,
    primary_completed_honestly=True, coverage_search_ran=True,
    coverage_case_found=True)
chk("22 ОСНОВНА(NO ACTION) + повна ДОПОМІЖНА → PASS",
    ворота_повні.result == "PASS"
    and ворота_повні.coverage_complement_holds, ворота_повні.result)
chk("22a інваріант покриття рахується саме на обовʼязкових активних швах",
    ворота_повні.covered_seams >= DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ)
chk("22b PASS не оголошує повної вартості й фінального ZONAL",
    ворота_повні.payload()["full_total_action_cost_declared"] is False
    and ворота_повні.payload()["final_zonal_issued"] is False
    and ворота_повні.payload()["farm_aggregation_of_two_roles"] is False)
chk("22c допоміжна НЕ переписує висновку основної",
    ворота_повні.primary.agronomic_decision
    == основна_без_дії.agronomic_decision
    and ворота_повні.primary.action_applicable is False)
chk("22d `PASS` / `HOLD` / `FAIL` — похідне читання, не збережене поле",
    "result" not in {f for f in VS.ExitGate.__dataclass_fields__})

# ── словники Блоку 4 не розросталися ─────────────────────────────────
chk("23 жодного нового значення в словниках стану даних і причин",
    len(E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ) == 8
    and len(E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ) == 14
    and len(E.ДОЗВОЛЕНІ_ЗНАХІДКИ) == 4
    and len(E.ДОЗВОЛЕНІ_ЗЕРНА) == 12,
    "%d/%d/%d/%d" % (len(E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ),
                     len(E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ),
                     len(E.ДОЗВОЛЕНІ_ЗНАХІДКИ), len(E.ДОЗВОЛЕНІ_ЗЕРНА)))
chk("23a блокери P4 говорять словником Блоку 4, а не своїм",
    all(б.blocker_reason in E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ
        and б.data_state in E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ
        for б in (VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10,)))
chk("ECON-G1 блокер економіки називає ВСІ ЧОТИРИ входи §8",
    all(т in " ".join(VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10.required_inputs).lower()
        for т in DC.ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ),
    "обовʼязкові: %s" % ", ".join(DC.ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ))
chk("ECON-G1a горизонт названий ОКРЕМИМ входом, не хвостом діапазону",
    any("horizon" in x.lower()
        for x in VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10.required_inputs))

chk("23b нові словники P4 — це роль, опора й шов, і вони не статусні",
    DC.ДОЗВОЛЕНІ_РОЛІ == {"PRIMARY", "AUXILIARY_COVERAGE"}
    and len(DC.ДОЗВОЛЕНІ_ОПОРИ) == 4
    and len(DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ) == 6
    and not (DC.ДОЗВОЛЕНІ_РОЛІ | DC.ДОЗВОЛЕНІ_ОПОРИ | DC.ДОЗВОЛЕНІ_ШВИ)
    & (E.ДОЗВОЛЕНІ_СТАНИ_ДАНИХ | E.ДОЗВОЛЕНІ_ПРИЧИНИ_ВІДСУТНОСТІ))

# ── аудит нейтральності ──────────────────────────────────────────────
аудит = RD.аудит_нейтральності(
    к_нічия, RD.ОЗНАКИ_ОСНОВНОЇ,
    {к.safe_ref: False for к in к_нічия},
    {к.safe_ref: 5.0 for к in к_нічия})
chk("24 аудит нейтральності перевіряє кожну ознаку двічі",
    len(аудит) == len(RD.ОЗНАКИ_ОСНОВНОЇ)
    and all("structurally_allowed_for_primary" in a
            and "separates_by_outcome" in a for a in аудит))

# ─────────────────────────────────────────────────────────────────────
# ЧЕРВОНИЙ РОЗДІЛ · кожна підміна мусить упасти
# ─────────────────────────────────────────────────────────────────────

# 1 · проксі лабораторії в ранжуванні ОСНОВНОЇ
проксі = RD.RankingFeature(
    key="buffer_ph_presence", label="буферний pH є на всіх одиницях",
    kind=RD.FeatureKind.MEASUREMENT_PRESENCE,
    extract=lambda c: 1 if all(о.має("pH_буф") for о in c.observations) else 0,
    rationale="НАВМИСНО заборонена ознака: лабораторія робила буфер "
              "переважно на кислих пробах (NC-13)")
падає("RED 1 наявність буферного pH у ранжуванні ОСНОВНОЇ",
      lambda: RD.обрати_основну(к_нічия, ознаки=(проксі,)))
вигода = RD.RankingFeature(
    key="expected_rate", label="очікувана норма вапна",
    kind=RD.FeatureKind.AGRONOMIC_OUTCOME, extract=lambda c: 1,
    rationale="НАВМИСНО заборонена ознака (§1.2, NC-02)")
падає("RED 1a агрономічний результат у ранжуванні ОСНОВНОЇ", lambda:
      RD.обрати_основну(к_нічия, ознаки=(вигода,)))
падає("RED 1b жодного придатного кандидата — це окремий результат",
      lambda: RD.обрати_основну([]))

# 3-4 · опора не з лічби
падає("RED 3 змішана опора в межах однієї справи",
      lambda: RD.класифікувати_опору((обсерв(1), обсерв(2, зона=False))))
chk("RED 4 композит НЕ робиться з явної зони навіть при одному записі",
    RD.класифікувати_опору((обсерв(1, композит=True),))
    == DC.SoilSupport.ZONE_SAMPLED,
    "явна зона має перевагу над прапорцем композита")
падає("RED 4a опора NONE не заходить у справу P4", lambda: DC.DecisionCase(
    case_role=DC.CaseRole.PRIMARY, case_ref="поле №1 бази",
    soil_support=DC.SoilSupport.NONE, grain=E.Grain.FIELD,
    source_refs=(), claims=(), units=(), interpretation="x",
    alternatives=(), spatial=с_дія.spatial,
    economics_seam=VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10,
    verification=с_дія.verification, method=с_дія.method, parameters=()))

# 5 · інтерполяція
падає("RED 5 інтерполяція без затвердженого методу", lambda: DC.SpatialSeam(
    support=DC.SoilSupport.GRID_OR_POINT_SAMPLED, applicable_units=1,
    total_units=1, note="x", interpolated=True))
падає("RED 5a фінальний ZONAL із P4", lambda: DC.SpatialSeam(
    support=DC.SoilSupport.ZONE_SAMPLED, applicable_units=1, total_units=1,
    note="x", final_zonal=True))

# 8 · чернетковий канонічний ID
чернетковий = sorted(R.РОЗШИРЕННЯ_БЛОКУ_5)[0]
_чернеткові = tuple(
    [C.CanonicalClaim(
        claim_id="draft", canonical_id=чернетковий, subject_id="s",
        grain=E.Grain.ZONE,
        value=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED), unit=None,
        data_state=E.DataState.NOT_MEASURED,
        finding_state=E.FindingState.UNKNOWN,
        origin_type=E.OriginType.UNKNOWN_ORIGIN,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.UNASSESSED,
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.NOT_REVIEWED,
        temporal=E.TemporalValidity(
            temporal_state=E.TemporalState.DATE_UNKNOWN))]
    + list(с_дія.claims))
падає("RED 8 чернетковий канонічний ID у ланцюгу P4",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 claims=_чернеткові)))

# 11 · битий блокер
падає("RED 11 блокер без названих входів", lambda: DC.Blocker(
    blocker_reason=E.MissingReason.NOT_MEASURED,
    data_state=E.DataState.NOT_MEASURED, required_inputs=(),
    grain=E.Grain.ZONE, note="колись зробимо"))
падає("RED 11a блокер при ПРИДАТНИХ даних", lambda: DC.Blocker(
    blocker_reason=E.MissingReason.NOT_MEASURED,
    data_state=E.DataState.AVAILABLE, required_inputs=("x",),
    grain=E.Grain.ZONE, note="x"))
падає("RED 11b блокер поза словником Блоку 4", lambda: DC.Blocker(
    blocker_reason="ПОТІМ_РОЗБЕРЕМОСЬ",
    data_state=E.DataState.NOT_MEASURED, required_inputs=("x",),
    grain=E.Grain.ZONE, note="x"))
падає("RED 11c фаза поза дорожньою картою", lambda: DC.Blocker(
    blocker_reason=E.MissingReason.NOT_MEASURED,
    data_state=E.DataState.NOT_MEASURED, required_inputs=("x",),
    grain=E.Grain.ZONE, note="x", owner_phase="P99"))

# 13 · причинні гроші кислотності
_гроші = C.CanonicalClaim(
    claim_id="money", canonical_id="cause.soil_acidity_constraint",
    subject_id="s", grain=E.Grain.FIELD_CROP_YEAR,
    value=E.NumericValue.known(100000), unit="UAH",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.DERIVED_CALCULATION,
    effect_evidence_class=E.EffectEvidenceClass.LOCAL_IDENTIFIED,
    evidence_strength=E.EvidenceStrength.MODERATE,
    strength_basis="синтетична фікстура сторожі",
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.NOT_REVIEWED,
    effect_scope=E.EffectScope.TOTAL,
    temporal=E.TemporalValidity(
        temporal_state=E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
        observed_at="2026-01-01"),
    method=с_дія.method, input_claim_ids=(с_дія.claims[0].claim_id,),
    exposure_claim_ids=(с_дія.claims[0].claim_id,))
chk("RED 13 синтетичний грошовий claim СПРАВДІ проходить гейти доказу",
    C.claim_permits_cause_money(_гроші),
    "інакше наступні ворота перевіряли б не те")
падає("RED 13a історичні причинні гроші кислотності у справі P4",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 claims=с_дія.claims + (_гроші,))))

# 15 · читання legacy-артефакта напряму
_тимчасова = КОРІНЬ / "перевірки" / "_синт_легасі_тимчасово.json"
io.open(_тимчасова, "w", encoding="utf-8").write(json.dumps(
    {"про": "синтетика", "сума_грн_рік": 1, "механізми": {"кислотність": 1}},
    ensure_ascii=False))
try:
    падає("RED 15 вхід із маркерами приписаної втрати",
          lambda: RN._читати(_тимчасова, "синтетичний legacy"),
          (RN.LegacyBoundaryError,))
finally:
    _тимчасова.unlink()
_тека = КОРІНЬ / "перевірки" / "out"
_тека.mkdir(exist_ok=True)
_згенерований = _тека / "_синт_вихід_тимчасово.json"
io.open(_згенерований, "w", encoding="utf-8").write('{"a":1}')
try:
    падає("RED 15a вхід із теки згенерованого виходу — похідне не є сирим",
          lambda: RN._читати(_згенерований, "синтетичний похідний"),
          (RN.LegacyBoundaryError,))
finally:
    _згенерований.unlink()
    _тека.rmdir()
chk("RED 15b перелік назв — підпис небезпеки, а не сторожа",
    "кислотність.json" in RN.ВІДОМІ_ЛЕГАСІ
    and len(RN.МАРКЕРИ_ПРИПИСАНОЇ_ВТРАТИ) >= 8)

# 16 · хімія з довідника цін
падає("RED 16 паспорт продукту з авторитету довідника цін",
      lambda: VS.ProductPassport(product="x", passport={"CaO": 42.0,
                                                        "джерело": "ціни"},
                                 authority="PRICE_REFERENCE"))
падає("RED 16a перевід у продукт на хімії не з паспорта",
      lambda: DC.ProductConversion(
          product="x", cce_percent=E.NumericValue.known(75),
          chemistry_authority="PRICE_REFERENCE",
          chemistry_source="довідник цін", chemistry_status="WORKING",
          product_rate=E.NumericValue.known(3000), rate_unit="кг/га"))
падає("RED 16b паспорт без названого джерела хімії",
      lambda: VS.ProductPassport(product="x", passport={"CaO": 42.0}))

# 17 · внесення добрив як внесення вапна
падає("RED 17 ставка операції, оголошена для іншої дії",
      lambda: VS.OperationCost(
          operation_name="Внесення добрив",
          action_canonical_id="action.correct_potassium",
          amount=D("180"), currency="UAH", unit="грн/га", source="x"))
chk("RED 17a пошук ставки внесення НЕ бере «Внесення добрив»",
    RN._вартість_внесення(
        {"роботи": [{"назва": "Внесення добрив", "ставка_грн_га": 180}]})
    is None)
chk("RED 17b названа саме для вапна ставка приймається",
    RN._вартість_внесення(
        {"роботи": [{"назва": "Внесення вапна", "ставка_грн_га": 900}]})
    is not None)

# 18 · повна вартість із часткових компонент
падає("RED 18 компонента, названа повною вартістю",
      lambda: DC.CostComponent(
          component="FULL_TOTAL", amount=E.NumericValue.known(1),
          currency="UAH", rate=E.NumericValue.known(1), rate_unit="кг/га",
          area=мат.area, price=E.NumericValue.known(1), price_unit="т",
          price_date="2026-01-01", price_source="x"))
падає("RED 18a оголошення області вартості як повної",
      lambda: DC.ActionCost(components=вартості[0].components,
                            declared_scope="FULL_TOTAL"))
падає("RED 18b невідома компонента без блокера",
      lambda: DC.CostComponent(
          component="APPLICATION",
          amount=E.NumericValue.unknown(E.MissingReason.NOT_MEASURED),
          currency="UAH"))
падає("RED 18c порахована компонента без провенансу ціни",
      lambda: DC.CostComponent(
          component="MATERIAL", amount=E.NumericValue.known(100),
          currency="UAH"))

# 19 · площа без провенансу
падає("RED 19 площа без джерела", lambda: DC.Area(
    value=E.NumericValue.known(10), unit="га", source="", grain=E.Grain.ZONE,
    purpose="x"))
падає("RED 19a площа без призначення", lambda: DC.Area(
    value=E.NumericValue.known(10), unit="га", source="x",
    grain=E.Grain.ZONE, purpose=""))

# 20 · господарський параметр як універсальна істина
падає("RED 20 параметр оголошений UNIVERSAL без OWNER_APPROVED",
      lambda: DC.ParameterUse(
          parameter_id="liming_method", section="s", scope="UNIVERSAL",
          status="WORKING", approval_state="MIXED", owner_path="p",
          version_value=None, content_sha256="0" * 64, source_note="n"))
_підняті = (
    DC.ParameterUse(
        parameter_id="liming_method", section="стеля_практичної_норми",
        scope="UNIVERSAL", status="OWNER_LOCK_FARM",
        approval_state="OWNER_APPROVED", owner_path="p", version_value=None,
        content_sha256="0" * 64, source_note="n"),)
падає("RED 20a справа з параметром як універсальним затвердженим",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 parameters=_підняті)))
chk("RED 20b сторожа індексу впала б на підвищенні родини вапнування",
    "liming_method" in PA.РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ)

# 21 · числовий критерій перевірки
падає("RED 21 числовий критерій перевірки без авторитету",
      lambda: DC.VerificationPlan(
          what_to_measure="pH", when_rule="через 6 місяців",
          success_criterion="ΔpH ≥ 0,5", criterion_kind="NUMERIC_THRESHOLD"))
падає("RED 21a спостережений результат без фактичного виконання",
      lambda: DC.VerificationPlan(
          what_to_measure="pH", when_rule="x", success_criterion="x",
          observed_result="pH зріс"))

# 23 · COV-G2 · допоміжна не задіяла запитаного шва
_недотяг = справа(
    кандидат(40, (обсерв(1, pH_KCl=7.3, pH_буф=None, ЄКО=30.0, pH_H2O=7.1),)),
    роль=DC.CaseRole.AUXILIARY_COVERAGE,
    мета_покриття="НАВМИСНО недотягнуте покриття",
    запитані_шви=tuple(sorted(DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ)))
ворота_g2 = VS.звести(
    primary=основна_без_дії, auxiliary=_недотяг,
    primary_completed_honestly=True, coverage_search_ran=True,
    coverage_case_found=True)
chk("COV-G2 виконана допоміжна, що не задіяла запитаних швів → FAIL",
    ворота_g2.result == "FAIL"
    and any("COV-G2" in в for в in ворота_g2.all_violations),
    "%s · %s" % (ворота_g2.result, ворота_g2.all_violations))

# 24 · роль покриття мусить говорити про себе
падає("RED 24 допоміжна справа без оголошеної мети покриття",
      lambda: справа(повний, роль=DC.CaseRole.AUXILIARY_COVERAGE))
падає("RED 24a основна справа з метою покриття",
      lambda: справа(повний, роль=DC.CaseRole.PRIMARY,
                     мета_покриття="x", запитані_шви=("action_cost",)))
падає("RED 24b шов поза словником швів",
      lambda: RD.обрати_допоміжну([повний], {"ВИГАДАНИЙ_ШОВ"},
                                  оракул_повний))

# 25 · незмінність справи
падає("RED 25 справу не можна відредагувати після побудови",
      lambda: setattr(с_дія, "case_ref", "поле №999 бази"),
      (Exception,))
падає("RED 25a одиницю опори не можна відредагувати",
      lambda: setattr(с_дія.units[0], "liming_decision", "вапнування"),
      (Exception,))

# 9 · перехід зерна без правила
_зона_батько = [c for c in с_дія.claims
                if c.canonical_id == "indicator.ph_kcl"][0]
_без_правила = C.CanonicalClaim(
    claim_id="поле.без.правила", canonical_id="state.soil_acidity",
    subject_id="s", grain=E.Grain.FIELD,
    value=E.NumericValue.known(30.0), unit="% ЄКО",
    data_state=E.DataState.AVAILABLE, finding_state=E.FindingState.PRESENT,
    origin_type=E.OriginType.DERIVED_CALCULATION,
    effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
    evidence_strength=E.EvidenceStrength.UNASSESSED,
    conflict_state=E.ConflictState.NO_CONFLICT,
    approval_state=E.ApprovalState.NOT_REVIEWED,
    temporal=E.TemporalValidity(temporal_state=E.TemporalState.DATE_UNKNOWN),
    method=с_дія.method, input_claim_ids=(_зона_батько.claim_id,))
chk("RED 9 перехід ZONE → FIELD без правила ловиться родоводом",
    any("grain_transformation_rule" in б for б in C.validate_claim_set(
        с_дія.claims + (_без_правила,))),
    str(C.validate_claim_set(с_дія.claims + (_без_правила,))[:1]))
падає("RED 9a справа з тихим переходом зерна не будується",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 claims=с_дія.claims + (_без_правила,))))
chk("RED 9b будь-яка зміна зерна вимагає правила, не лише «вгору»",
    E.grain_transformation_required(E.Grain.FIELD, E.Grain.ZONE)
    and E.grain_transformation_required(E.Grain.ZONE, E.Grain.FIELD))

# 10 · бита структура Decision Case
for поле, порожнє in (("claims", ()), ("units", ()), ("parameters", ()),
                      ("source_refs", ()), ("interpretation", "  ")):
    падає("RED 10 справа без %s не будується" % поле,
          lambda поле=поле, порожнє=порожнє: DC.DecisionCase(
              **dict({f: getattr(с_дія, f) for f in
                      DC.DecisionCase.__dataclass_fields__},
                     **{поле: порожнє})))
падає("RED 10a одиниця, що посилається на чужий claim",
      lambda: DC.ZoneResult(
          **dict({f: getattr(с_дія.units[0], f) for f in
                  DC.ZoneResult.__dataclass_fields__},
                 claim_ids=())))
падає("RED 10b справа з одиницею, чиї claims у наборі відсутні",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 units=(DC.ZoneResult(
                     **dict({f: getattr(с_дія.units[0], f) for f in
                             DC.ZoneResult.__dataclass_fields__},
                            claim_ids=("ЧУЖИЙ_CLAIM",))),))))
падає("RED 10c опора справи розходиться з зерном",
      lambda: DC.DecisionCase(
          **dict({f: getattr(с_дія, f) for f in
                  DC.DecisionCase.__dataclass_fields__},
                 grain=E.Grain.FIELD)))
падає("RED 10d норма продукту без переводу в продукт",
      lambda: DC.ZoneResult(
          **dict({f: getattr(с_арифм.units[0], f) for f in
                  DC.ZoneResult.__dataclass_fields__},
                 conversion=None)))
падає("RED 10e норма продукту без реостата",
      lambda: DC.ZoneResult(
          **dict({f: getattr(с_арифм.units[0], f) for f in
                  DC.ZoneResult.__dataclass_fields__},
                 rheostat=None)))


def _шов_без(токен):
    """Економічний шов, у якого вилучено названий обовʼязковий вхід §8."""
    лишок = tuple(x for x in VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10.required_inputs
                  if токен not in x.lower())
    return dataclasses.replace(VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10,
                               required_inputs=лишок)


for _т in DC.ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ:
    падає("RED ECON-%s шов економіки без входу «%s» не будується"
          % (_т, _т),
          lambda т=_т: dataclasses.replace(с_арифм,
                                           economics_seam=_шов_без(т)))

# Величина мусить бути названа ОКРЕМИМ токеном. Слово, що лише МІСТИТЬ назву
# підрядком, вимоги §8 не виконує — інакше сторожа звітувала б про виконання
# там, де жодної з чотирьох величин не названо.
ПІДРЯДКОВІ_ПІДМІНИ = {
    "low": "workflow", "central": "centrality",
    "high": "highlight", "horizon": "horizontal",
}

# ── ворота DOWNSTREAM · рантайм не везе доDEC-019 формулювання ────────
_ворота_payload = ворота_повні.payload()
_дг = _ворота_payload.get("downstream_gate", {})
chk("GATE-G1 рантайм НЕ везе формулювання «екран 03 і P5 закриті»",
    "screen_03_and_p5" not in _ворота_payload
    and "P5 закриті" not in json.dumps(_ворота_payload,
                                             ensure_ascii=False))
chk("GATE-G2 ворота названі за DEC-019: закриті P5B/03/03.1, P5A вільна",
    set(_дг.get("closed_until_final_p4_pass", ())) ==
    {"P5B", "screen_03", "screen_03_1"}
    and list(_дг.get("not_held_by_p4_gate", ())) == ["P5A"]
    and "DEC-019" in _дг.get("authority", ""),
    json.dumps(_дг, ensure_ascii=False))

chk("ECON-G1b підміни справді МІСТЯТЬ назву підрядком — інакше тест пустий",
    all(т in п for т, п in ПІДРЯДКОВІ_ПІДМІНИ.items()),
    ", ".join("%s⊂%s" % (т, п) for т, п in ПІДРЯДКОВІ_ПІДМІНИ.items()))

chk("ECON-G1c назвав_величину не приймає підрядка за назву",
    not any(DC.назвав_величину(т, (п,))
            for т, п in ПІДРЯДКОВІ_ПІДМІНИ.items())
    and all(DC.назвав_величину(т, ("діапазон %s · межа" % т,))
            for т in ПІДРЯДКОВІ_ПІДМІНИ))


def _шов_з_підміною(токен):
    """Шов, у якого назву величини підмінено словом, що містить її підрядком."""
    лишок = tuple(x for x in VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10.required_inputs
                  if токен not in x.lower())
    return dataclasses.replace(
        VS.ЕКОНОМІЧНИЙ_БЛОКЕР_P10,
        required_inputs=лишок + ("%s report" % ПІДРЯДКОВІ_ПІДМІНИ[токен],))


for _т in DC.ЕКОНОМІЧНІ_ВХОДИ_ОБОВʼЯЗКОВІ:
    падає("RED ECON-%s підрядок «%s» вимоги §8 НЕ виконує"
          % (_т, ПІДРЯДКОВІ_ПІДМІНИ[_т]),
          lambda т=_т: dataclasses.replace(
              с_арифм, economics_seam=_шов_з_підміною(т)))

# ── ТРИ НАЗВАНІ СТОРОЖІ ДАНИХ І МЕТОДУ · окремо, поіменно ────────────
chk("DATA-G1 хімія довідника цін НЕ перекриває CCE канонічного паспорта",
    перевід
    and all(п.chemistry_authority == "CANON_PRODUCT_PASSPORT" for п in перевід)
    and all(abs(float(п.cce_percent.amount) - СИНТ_ПАСПОРТ.cce) < 1e-9
            for п in перевід)
    and all("99" in (п.price_chemistry_seen or "") for п in перевід),
    "CCE %.4f з паспорта при «CaO 99 %%» у ціні" % СИНТ_ПАСПОРТ.cce)
chk("DATA-G2 ставка внесення добрив НЕ підміняє ставки внесення вапна",
    RN._вартість_внесення(
        {"роботи": [{"назва": "Внесення добрив", "ставка_грн_га": 180},
                    {"назва": "Обприскування", "ставка_грн_га": 160}]}) is None
    and all("APPLICATION" in {к.component for к in в.blocked}
            for в in вартості))
chk("METHOD-G1 параметр вапнування не підіймається до універсальної істини",
    PA.authority("liming_method").approval_state != PA.ApprovalState.OWNER_APPROVED
    and "liming_method" in PA.РОДИНИ_ДОВЕДЕНО_РІЗНОРІДНІ
    and not any(p.is_universal_approved for p in с_дія.parameters)
    and {p.scope for p in с_дія.parameters} <= {
        "FARM", "UNIVERSAL_METHOD_REFERENCE", "PRESENTATION"},
    str(sorted({p.scope for p in с_дія.parameters})))

# 26 · безпека приватності в серіалізації
chk("26 у семантичному виході немає справжнього коду поля",
    "ZH_" not in s1 and "СИНТ_F" not in s1,
    "перевірено %d байт" % len(s1))


# ── ВИСНОВОК ─────────────────────────────────────────────────────────

print("СТОРОЖА ВЕРТИКАЛЬНОГО ЗРІЗУ P4 · кислотність → вапнування")
print("=" * 78)
for назва, добре, деталі in зроблено:
    print("  %s  %-62s %s" % ("ok " if добре else "FAIL", назва, деталі))
print("=" * 78)
print("  обовʼязкові активні шви P4: %s"
      % " · ".join(sorted(DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ)))
print("  опори ґрунту: %s" % " · ".join(sorted(DC.ДОЗВОЛЕНІ_ОПОРИ)))
print("  ролі справи: %s" % " · ".join(sorted(DC.ДОЗВОЛЕНІ_РОЛІ)))
print("  родина параметрів вапнування: %s · %s"
      % (liming.PARAMETER_ID, PA.authority(liming.PARAMETER_ID).approval_state))
print("  воріт усього %d · зелених %d · червоних %d"
      % (len(зроблено),
         sum(1 for н, _, _ in зроблено if not н.startswith(("RED", "COV-G"))),
         sum(1 for н, _, _ in зроблено if н.startswith(("RED", "COV-G")))))
print()
print("  ДАНІ ГОСПОДАРСТВА ТУТ НЕ ВИКОРИСТАНІ: усе синтетичне.")
print("  Синтетика вимоги РЕАЛЬНОГО прогону P4 НЕ задовольняє.")

if біди:
    print()
    print("ЧЕРВОНО · %d" % len(біди))
    for б in біди:
        print("  · %s" % б)
    sys.exit(1)

print()
print("ЗЕЛЕНО · підміни, названі §15 контракту й §17 протоколу, не проходять")
sys.exit(0)
