# -*- coding: utf-8 -*-
"""Готовність P4 · вибір ОСНОВНОЇ справи й умовної ДОПОМІЖНОЇ на покриття.

Що цей модуль ВЛАДНИЙ робити (`..._READINESS_PROTOCOL_V1` §0.3):

  * перелічити реальних кандидатів із АВТОРИТЕТНИХ сирих спостережень ґрунту
    плюс авторитетної привʼязки до реєстру полів;
  * відкинути негідні за названою категорією;
  * класифікувати просторову опору з ПРОВЕНАНСУ;
  * ранжувати ОСНОВНУ справу нейтрально;
  * розвʼязати нічию маскованим номером поля;
  * після виконання ОСНОВНОЇ — вибрати ДОПОМІЖНУ, якщо лишились незадіяні
    обовʼязкові активні шви.

Чого він НЕ робить: не виконує справи, не рахує норм, не судить воріт P4.

ЧОМУ ВИБІР НЕ БАЧИТЬ АГРОНОМІЧНОГО РЕЗУЛЬТАТУ. Ранжування ОСНОВНОЇ справи
не має доступу до жодного виходу методу — ні до pH проти цілі, ні до норми,
ні до вартості. Нейтральність тут не обіцянка в комментарі: функція
`обрати_основну()` узагалі не приймає ні методу, ні результату.

ОКРЕМО — АУДИТ НЕЙТРАЛЬНОСТІ. `аудит_нейтральності()` бере результати ПІСЛЯ
вибору й перевіряє дві різні речі про кожну ранжувальну ознаку:

  1. СТРУКТУРНУ — чи ознака взагалі є властивістю провенансного конверта
     запису, а не того, ЯКІ аналізи лабораторія вирішила зробити над цією
     пробою. Друге — заборонений проксі (NC-13, §1.4);
  2. ЕМПІРИЧНУ — чи ознака РОЗДІЛЯЄ кандидатів за агрономічним результатом.

Перевірений приклад NC-13 у цих даних: наявність буферного pH. Лабораторія
робила буферний тест переважно на кислих пробах, тому «повнота лабораторних
даних» тут є замаскованим відбором за кислотністю. Для придатності
ДОПОМІЖНОЇ ту саму ознаку використовувати МОЖНА — відкрито й названо (§2.3).

ОРАКУЛ ПОКРИТТЯ. Вибір ДОПОМІЖНОЇ мусить знати, які шви кандидат ЗДАТЕН
задіяти. Знання це методне, тому воно приходить сюди ВПОРСКНУТИМ колбеком
`оракул_швів` від вертикального зрізу. Володіння виборoм лишається тут
(§0.3, §19): зріз каже «що можливо», готовність каже «кого беремо».

Джерела влади:
  docs/product/FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1.md
  docs/product/FIELDFACTOR_DECISION_CASE_CONTRACT_V1.md §9
  CLAUDE.md · маскований номер поля замість справжнього коду
"""
import statistics
from dataclasses import dataclass
from typing import Callable, Dict, Optional, Tuple

from app.core import evidence_runtime as E
from app.core import p4_decision_case as DC

__all__ = [
    "ReadinessError", "SoilObservation", "Candidate", "Rejection",
    "RankingFeature", "FeatureKind", "Відкинуто", "Готовність",
    "ОЗНАКИ_ОСНОВНОЇ", "ОЗНАКИ_ПОКРИТТЯ", "УМОВНІ_ПОВНОТИ",
    "класифікувати_опору", "перелічити", "обрати_основну",
    "обрати_допоміжну", "аудит_нейтральності", "безпечне_посилання",
]


class ReadinessError(DC.P4Error):
    """Готовність не може бути оцінена чесно."""


# ── БЕЗПЕЧНЕ ПОСИЛАННЯ · CLAUDE.md ───────────────────────────────────

def безпечне_посилання(маскований_номер: int) -> str:
    """Маскований номер за порядком у реєстрі полів, від 1.

    Справжній код поля в жоден чек, лог чи артефакт не виходить: правило
    `CLAUDE.md` і §16.3 протоколу готовності.
    """
    if not isinstance(маскований_номер, int) or isinstance(
            маскований_номер, bool) or маскований_номер < 1:
        raise ReadinessError("маскований номер мусить бути цілим від 1")
    return "поле №%d бази" % маскований_номер


# ── КАТЕГОРІЇ ВІДКИДАННЯ · §9 крок 2, §8.3 ───────────────────────────
class Відкинуто:
    ПРИВʼЯЗКА_НЕ_РОЗВʼЯЗАНА = "UNRESOLVED_FIELD_ASSOCIATION"
    ДЖЕРЕЛО_НЕДІЙСНЕ = "INVALID_OR_CORRUPT_SOURCE"
    ПОХІДНИЙ_БЕЗ_СИРОГО = "DERIVED_RECORD_WITHOUT_RAW_BACKING"
    ОДИНИЦІ_НЕ_ЗВОДЯТЬСЯ = "IRRECONCILABLE_UNITS"
    ПЕРЕТВОРЕННЯ_БЕЗ_ПРАВИЛА = "UNSUPPORTED_TRANSFORMATION"
    КОНФЛІКТ_ПРОВЕНАНСУ = "PROVENANCE_CONFLICT"
    ОПОРИ_НЕМА = "NO_SOIL_SUPPORT"
    БРАКУЄ_ВХОДУ_ВОРІТ = "MISSING_HARD_ENTRY_INPUT"


@dataclass(frozen=True)
class Rejection:
    category: str
    safe_ref: Optional[str]
    detail: str


# ── СПОСТЕРЕЖЕННЯ ҒРУНТУ ─────────────────────────────────────────────

@dataclass(frozen=True)
class SoilObservation:
    """Одне сире спостереження ґрунту з його провенансом.

    `field_key` і `unit_key` — справжні внутрішні ключі. Вони живуть ТІЛЬКИ
    в памʼяті прогону й у жоден чек не виходять.
    """
    field_key: str
    unit_key: str
    unit_number: Optional[int]
    protocol: Optional[str]
    sample_id: Optional[str]
    source_kind: str
    source_location: str
    sampled_at: Optional[str]
    values: Dict[str, Optional[float]]
    texture: Optional[str]
    zone_associated: bool
    field_composite: bool
    coordinates: Optional[Tuple[float, float]]
    area_ha: Optional[float]
    area_source: Optional[str]
    raw_backed: bool = True

    def має(self, ключ: str) -> bool:
        в = self.values.get(ключ)
        return в is not None

    @property
    def safe_unit_ref(self) -> str:
        """Номер одиниці в межах справи. Код зони назовні не виходить."""
        if self.unit_number is not None:
            return "зона %d" % self.unit_number
        return "одиниця опори"


# ── КАНДИДАТ ─────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Candidate:
    masked_number: int
    field_key: str
    observations: Tuple[SoilObservation, ...]
    support: str
    registry_marked_analysed: bool

    def __post_init__(self):
        if not self.observations:
            raise ReadinessError("кандидат без спостережень")
        DC._перевір = DC._перевір  # явне звʼязування словникових воріт
        E.ensure_in_vocabulary(self.support, DC.ДОЗВОЛЕНІ_ОПОРИ,
                               "soil_spatial_support")

    @property
    def safe_ref(self) -> str:
        return безпечне_посилання(self.masked_number)

    @property
    def grain(self) -> str:
        return DC.ЗЕРНО_ОПОРИ[self.support]


# ── КЛАСИФІКАЦІЯ ОПОРИ · §3 ──────────────────────────────────────────

def класифікувати_опору(спостереження) -> str:
    """Опора з ПРОВЕНАНСУ, не з лічби записів (§3.2).

    Порядок перевірок — це сам закон §3.3: явна привʼязка до зони має
    ПЕРЕВАГУ, і одна зона лишається `ZONE_SAMPLED`. Лічба в цю функцію
    навмисно не входить жодним множником.
    """
    сп = tuple(спостереження)
    if not сп:
        return DC.SoilSupport.NONE
    if any(o.zone_associated for o in сп):
        if not all(o.zone_associated for o in сп):
            raise ReadinessError(
                "частина спостережень привʼязана до зони, частина ні: "
                "змішану опору тихо не зводять (§3.2)")
        return DC.SoilSupport.ZONE_SAMPLED
    if all(o.coordinates is not None for o in сп):
        return DC.SoilSupport.GRID_OR_POINT_SAMPLED
    if all(o.field_composite for o in сп):
        return DC.SoilSupport.FIELD_COMPOSITE
    return DC.SoilSupport.NONE


# ── ВХОДИ ВОРІТ · §6 HARD ENTRY ──────────────────────────────────────

ВХОДИ_ВОРІТ = (
    ("field_identity", "тожсамість поля в авторитетному реєстрі"),
    ("field_association", "привʼязка спостереження до поля"),
    ("raw_observation", "сире спостереження ґрунту"),
    ("spatial_support", "класифікована просторова опора"),
    ("acidity_measurement", "дійсний вимір кислотності"),
    ("analytical_identity", "названа аналітична тожсамість pH"),
)

# Аналітична тожсамість задана САМИМИ колонками джерела (§7.1): окремого
# поля `pH_method` контракт не вимагає, бо колонки не взаємозамінні.
КОЛОНКИ_pH = ("pH_KCl", "pH_H2O", "pH_буф")


def _входи_воріт(кандидат: Candidate) -> Dict[str, bool]:
    сп = кандидат.observations
    return {
        "field_identity": bool(кандидат.field_key),
        "field_association": кандидат.registry_marked_analysed,
        "raw_observation": all(o.raw_backed for o in сп),
        "spatial_support": кандидат.support != DC.SoilSupport.NONE,
        "acidity_measurement": all(
            any(o.має(к) for к in КОЛОНКИ_pH) for o in сп),
        "analytical_identity": all(
            any(o.має(к) for к in КОЛОНКИ_pH) for o in сп),
    }


# ── УМОВНІ ПОВНОТИ · §5.2 · НЕ РАНЖУЮТЬ ОСНОВНУ ──────────────────────
#
# Це те, чого МОЖЕ бракувати, не вибиваючи справу з ролі. §1.3 прямо
# застерігає: умовна повнота НЕ стає прихованим агрономічним відбором.
УМОВНІ_ПОВНОТИ = (
    ("buffer_ph", "pH_буф", "MEASUREMENT_PRESENCE"),
    ("cec", "ЄКО", "MEASUREMENT_PRESENCE"),
    ("h_saturation", "H_percent", "MEASUREMENT_PRESENCE"),
    ("ca_saturation", "Ca_percent", "MEASUREMENT_PRESENCE"),
    ("ph_h2o", "pH_H2O", "MEASUREMENT_PRESENCE"),
)


def умовні_прогалини(кандидат: Candidate) -> Tuple[str, ...]:
    прогалини = []
    for ключ, колонка, _ in УМОВНІ_ПОВНОТИ:
        бракує = sum(1 for o in кандидат.observations if not o.має(колонка))
        if бракує:
            прогалини.append("%s: немає на %d з %d одиниць"
                             % (ключ, бракує, len(кандидат.observations)))
    if not all(o.texture for o in кандидат.observations):
        прогалини.append("texture: немає на частині одиниць")
    if not all(o.sample_id for o in кандидат.observations):
        прогалини.append(
            "sample_id: партія прийшла діапазоном протоколу без номера проби "
            "на одиницю — трасування до окремого рядка лабораторії неповне")
    if not all(o.area_ha is not None for o in кандидат.observations):
        прогалини.append("zone_area: площа опори відома не на всіх одиницях")
    return tuple(прогалини)


# ── РАНЖУВАЛЬНІ ОЗНАКИ ───────────────────────────────────────────────

class FeatureKind:
    """Звідки ознака взагалі береться. Саме це вирішує її нейтральність.

    PROVENANCE_ENVELOPE  — властивість конверта запису: яке джерело, який
                           протокол, яка дата, яка привʼязка, яка опора.
                           Вирішується ДО того, як існує будь-який результат;
    MEASUREMENT_PRESENCE — які аналізи лабораторія вирішила зробити НАД ЦІЄЮ
                           пробою. Робочий процес лабораторії дивиться на
                           пробу, тому ознака структурно залежить від самого
                           стану, який вивчають. Для ОСНОВНОЇ — заборонено
                           (§1.4, NC-13);
    AGRONOMIC_OUTCOME    — сам результат методу: pH проти цілі, норма,
                           вартість, вигода. Для ОСНОВНОЇ — заборонено (§1.2);
    AREA_OR_IMPORTANCE   — площа, вага культури, «цікавість». Заборонено.
    """
    PROVENANCE_ENVELOPE = "PROVENANCE_ENVELOPE"
    MEASUREMENT_PRESENCE = "MEASUREMENT_PRESENCE"
    AGRONOMIC_OUTCOME = "AGRONOMIC_OUTCOME"
    AREA_OR_IMPORTANCE = "AREA_OR_IMPORTANCE"


ДОЗВОЛЕНІ_ДЛЯ_ОСНОВНОЇ: frozenset = frozenset({
    FeatureKind.PROVENANCE_ENVELOPE})


@dataclass(frozen=True)
class RankingFeature:
    key: str
    label: str
    kind: str
    extract: Callable[[Candidate], object]
    rationale: str

    def __post_init__(self):
        if not callable(self.extract):
            raise ReadinessError("ознака без функції читання")


def _усі(кандидат, умова) -> int:
    """1, якщо умова тримається на КОЖНІЙ одиниці; інакше 0.

    Цілим, а не булевим, щоб порівняння ознак було однорідним.
    """
    return 1 if all(умова(o) for o in кандидат.observations) else 0


# Ознаки ранжування ОСНОВНОЇ справи. Усі — властивості провенансного
# конверта, усі перевіряються на КОЖНІЙ одиниці опори. Порядок = пріоритет.
#
# ЧОГО ТУТ НЕМА І ЧОМУ. Наявності буферного pH, ЄКО, водню, кальцію, водного
# pH і текстури тут немає: це `MEASUREMENT_PRESENCE`, тобто рішення
# лабораторії над конкретною пробою. Наявності номера проби на одиницю тут
# теж немає — вона НЕ є входом воріт (§5.4: справа може бути неповною й при
# цьому готовою), а §1.3 забороняє робити з умовної повноти прихований
# агрономічний відбір. Вона лишається записаною прогалиною, не ранжиром.
ОЗНАКИ_ОСНОВНОЇ: Tuple[RankingFeature, ...] = (
    RankingFeature(
        key="named_source_protocol",
        label="кожна одиниця називає документ лабораторії та вид джерела",
        kind=FeatureKind.PROVENANCE_ENVELOPE,
        extract=lambda c: _усі(c, lambda o: bool(o.protocol and o.source_kind)),
        rationale="трасованість джерела (§9 крок 8). Залежить від того, як "
                  "партію віддала лабораторія, не від результату проби",
    ),
    RankingFeature(
        key="temporal_provenance",
        label="кожна одиниця несе дату відбору",
        kind=FeatureKind.PROVENANCE_ENVELOPE,
        extract=lambda c: _усі(c, lambda o: bool(o.sampled_at)),
        rationale="цілісність провенансу (§8.4): похідний шар поля дату "
                  "губить, тому дата береться зі сирого спостереження",
    ),
    RankingFeature(
        key="authoritative_field_association",
        label="реєстр полів авторитетно позначає поле як проаналізоване",
        kind=FeatureKind.PROVENANCE_ENVELOPE,
        extract=lambda c: 1 if c.registry_marked_analysed else 0,
        rationale="привʼязка до авторитетного реєстру (§8.1)",
    ),
    RankingFeature(
        key="support_clarity",
        label="опора кожної одиниці названа явно, а не виведена з лічби",
        kind=FeatureKind.PROVENANCE_ENVELOPE,
        extract=lambda c: _усі(
            c, lambda o: o.zone_associated or o.coordinates is not None
            or o.field_composite),
        rationale="ясність опори (§3.2): лічба опори не визначає",
    ),
    RankingFeature(
        key="declared_area_authority",
        label="площа кожної одиниці має названий авторитет",
        kind=FeatureKind.PROVENANCE_ENVELOPE,
        extract=lambda c: _усі(
            c, lambda o: o.area_ha is not None and bool(o.area_source)),
        rationale="`AREA VALUE MUST CARRY SOURCE / GRAIN / PURPOSE` (§14): "
                  "трасованість перетворення, не агрономічна вага. Сама "
                  "ВЕЛИЧИНА площі в ранжуванні участі НЕ бере",
    ),
)

# Ознаки придатності ДОПОМІЖНОЇ. Тут `MEASUREMENT_PRESENCE` дозволена
# ВІДКРИТО — §2.3 і NC-13 прямо це допускають, бо це покриття тестом, а не
# агрономічне ранжування.
ОЗНАКИ_ПОКРИТТЯ: Tuple[RankingFeature, ...] = (
    RankingFeature(
        key="authorized_branch_breadth",
        label="кандидат задіює більше вже затверджених гілок методу",
        kind=FeatureKind.MEASUREMENT_PRESENCE,
        extract=lambda c: 0,   # заповнює оракул швів, не сам кандидат
        rationale="ПОКРИТТЯ ТЕСТОМ (§10 крок 4), оголошене відкрито",
    ),
)


def _перевірити_ознаки_основної(ознаки) -> None:
    погані = [о.key for о in ознаки if о.kind not in ДОЗВОЛЕНІ_ДЛЯ_ОСНОВНОЇ]
    if погані:
        raise ReadinessError(
            "ознаки %s не є властивостями провенансного конверта і для "
            "ранжування ОСНОВНОЇ справи заборонені (§1.4, NC-13)" % погані)


# ── ПЕРЕЛІК КАНДИДАТІВ · §9 кроки 1–6 ────────────────────────────────

@dataclass(frozen=True)
class Готовність:
    """Чек готовності. Усі посилання — масковані."""
    candidates: Tuple[Candidate, ...]
    rejections: Tuple[Rejection, ...]
    population: int
    hard_entry: Dict[str, Dict[str, bool]]
    conditional_gaps: Dict[str, Tuple[str, ...]]


def перелічити(спостереження, реєстр_проаналізованих, маски,
               похідні_без_сирого=()) -> Готовність:
    """Кандидати з авторитетних СИРИХ спостережень + привʼязки реєстру.

    Похідний агрегат поля джерелом правди НЕ стає (§8.1). Похідні записи
    без сирого підпертя отримують свою категорію відкидання (§8.3) і в
    кандидати не йдуть.
    """
    за_полем: Dict[str, list] = {}
    відкинуто = []
    for o in спостереження:
        if not o.raw_backed:
            відкинуто.append(Rejection(
                Відкинуто.ПОХІДНИЙ_БЕЗ_СИРОГО,
                безпечне_посилання(маски[o.field_key])
                if o.field_key in маски else None,
                "запис похідного шару без установленого сирого підпертя"))
            continue
        if o.field_key not in маски:
            відкинуто.append(Rejection(
                Відкинуто.ПРИВʼЯЗКА_НЕ_РОЗВʼЯЗАНА, None,
                "спостереження не розвʼязується в авторитетний реєстр полів"))
            continue
        за_полем.setdefault(o.field_key, []).append(o)

    for ключ in похідні_без_сирого:
        відкинуто.append(Rejection(
            Відкинуто.ПОХІДНИЙ_БЕЗ_СИРОГО,
            безпечне_посилання(маски[ключ]) if ключ in маски else None,
            "похідний запис шару поля без установленого сирого підпертя — "
            "прогалина чистоти даних, не блокер P4 (§8.3)"))

    кандидати = []
    ворота: Dict[str, Dict[str, bool]] = {}
    прогалини: Dict[str, Tuple[str, ...]] = {}
    for ключ, сп in за_полем.items():
        сп = tuple(sorted(сп, key=lambda o: o.unit_key))
        try:
            опора = класифікувати_опору(сп)
        except ReadinessError as e:
            відкинуто.append(Rejection(
                Відкинуто.КОНФЛІКТ_ПРОВЕНАНСУ,
                безпечне_посилання(маски[ключ]), str(e)))
            continue
        if опора == DC.SoilSupport.NONE:
            відкинуто.append(Rejection(
                Відкинуто.ОПОРИ_НЕМА, безпечне_посилання(маски[ключ]),
                "опора не класифікується з провенансу; «немає доказу ґрунту» "
                "не означає «немає проблеми ґрунту» (§3.7)"))
            continue
        к = Candidate(masked_number=маски[ключ], field_key=ключ,
                      observations=сп, support=опора,
                      registry_marked_analysed=ключ in реєстр_проаналізованих)
        в = _входи_воріт(к)
        бракує = [н for н, добре in в.items() if not добре]
        if бракує:
            відкинуто.append(Rejection(
                Відкинуто.БРАКУЄ_ВХОДУ_ВОРІТ, к.safe_ref,
                "бракує входів воріт: %s" % ", ".join(sorted(бракує))))
            continue
        кандидати.append(к)
        ворота[к.safe_ref] = в
        прогалини[к.safe_ref] = умовні_прогалини(к)

    кандидати.sort(key=lambda c: c.masked_number)
    return Готовність(
        candidates=tuple(кандидати), rejections=tuple(відкинуто),
        population=len(за_полем), hard_entry=ворота, conditional_gaps=прогалини)


# ── ВИБІР ОСНОВНОЇ · §9 кроки 7–10 ───────────────────────────────────

def обрати_основну(кандидати, ознаки=ОЗНАКИ_ОСНОВНОЇ):
    """ОСНОВНА справа. Жодного агрономічного входу тут НЕМА за підписом.

    Функція не приймає ні методу, ні результату, ні площі, ні ціни — тому
    зранжувати за ними неможливо, а не лише не дозволено.

    Повертає `(кандидат, чек)`.
    """
    кандидати = tuple(кандидати)
    if not кандидати:
        raise ReadinessError(
            "жодного придатного кандидата: NO SUITABLE CASE FOUND (§18.1)")
    _перевірити_ознаки_основної(ознаки)

    бали = {к.safe_ref: tuple(о.extract(к) for о in ознаки) for к in кандидати}
    найкращий_бал = max(бали.values())
    лідери = [к for к in кандидати if бали[к.safe_ref] == найкращий_бал]
    нічия = len(лідери) > 1
    обраний = min(лідери, key=lambda к: к.masked_number)

    розрізнили = []
    for i, о in enumerate(ознаки):
        значення = {бали[к.safe_ref][i] for к in кандидати}
        if len(значення) > 1:
            розрізнили.append(о.key)

    чек = {
        "role": DC.CaseRole.PRIMARY,
        "safe_ref": обраний.safe_ref,
        "candidate_count": len(кандидати),
        "soil_spatial_support": обраний.support,
        "grain": обраний.grain,
        "ranking_features": [
            {"key": о.key, "label": о.label, "kind": о.kind,
             "rationale": о.rationale} for о in ознаки],
        "features_that_discriminated": розрізнили,
        "all_features_tied": not розрізнили,
        "tie_break_used": "masked field number ascending" if нічия else None,
        "tied_candidates": sorted(к.safe_ref for к in лідери) if нічия else [],
        "agronomic_outcome_used": False,
        "agronomic_outcome_available_to_selection": False,
        "excluded_feature_kinds": sorted(
            k for k in (FeatureKind.MEASUREMENT_PRESENCE,
                        FeatureKind.AGRONOMIC_OUTCOME,
                        FeatureKind.AREA_OR_IMPORTANCE)),
        "excluded_features_named": [
            {"feature": "buffer_ph_presence",
             "kind": FeatureKind.MEASUREMENT_PRESENCE,
             "why": "лабораторія робила буферний тест переважно на кислих "
                    "пробах — це замаскований відбір за кислотністю "
                    "(NC-13, §1.4)"},
            {"feature": "per_sample_id_granularity",
             "kind": FeatureKind.PROVENANCE_ENVELOPE,
             "why": "справжня різниця трасованості, але НЕ вхід воріт: §5.4 "
                    "каже, що неповна справа може бути готовою, а §1.3 "
                    "забороняє робити з умовної повноти прихований "
                    "агрономічний відбір. Лишається записаною прогалиною"},
            {"feature": "ph_severity · lime_requirement · rate · cost · "
                        "benefit · area · crop_importance",
             "kind": FeatureKind.AGRONOMIC_OUTCOME,
             "why": "§1.2 і NC-01 / NC-02 / NC-12"},
        ],
        "statement": "агрономічний результат у виборі ОСНОВНОЇ справи участі "
                     "не брав: функція вибору його не отримує",
    }
    return обраний, чек


# ── ВИБІР ДОПОМІЖНОЇ · §10 ───────────────────────────────────────────

def обрати_допоміжну(кандидати, незадіяні_шви, оракул_швів,
                     виключити=()):
    """ДОПОМІЖНА справа на покриття. Володіння виборoм лишається тут.

    `оракул_швів(кандидат) -> frozenset` приходить від вертикального зрізу:
    що саме кандидат ЗДАТЕН задіяти. Зріз каже «що можливо», готовність
    каже «кого беремо» (§0.3, §19).

    ЗАКОН ПРИДАТНОСТІ (§2.2): кандидат придатний ЛИШЕ тоді, коли здатен
    задіяти КОЖЕН незадіяний обовʼязковий активний шов. **Часткове покриття
    права на роль не дає.** Немає повного доповнення — роль не заповнюється,
    і це окреме контрактне значення, а не новий enum.

    Повертає `(кандидат або None, чек)`.
    """
    незадіяні = frozenset(незадіяні_шви)
    for ш in незадіяні:
        E.ensure_in_vocabulary(ш, DC.ДОЗВОЛЕНІ_ШВИ, "uncovered_seam")
    виключити = frozenset(виключити)

    розглянуті, придатні, часткові = [], [], []
    for к in sorted(кандидати, key=lambda c: c.masked_number):
        if к.field_key in виключити:
            continue
        здатен = frozenset(оракул_швів(к))
        for ш in здатен:
            E.ensure_in_vocabulary(ш, DC.ДОЗВОЛЕНІ_ШВИ, "seam")
        покриває = незадіяні & здатен
        запис = {"safe_ref": к.safe_ref,
                 "covers": sorted(покриває),
                 "misses": sorted(незадіяні - здатен),
                 "authorized_branches": len(здатен)}
        розглянуті.append(запис)
        if незадіяні <= здатен:
            придатні.append((к, здатен))
        elif покриває:
            часткові.append(запис)

    чек = {
        "role": DC.CaseRole.AUXILIARY_COVERAGE,
        "coverage_required": True,
        "reason_coverage_required":
            "ОСНОВНА справа чесно не задіяла обовʼязкових активних швів, "
            "що належать P4 (§2.1, §18.2). Це НЕ провал ОСНОВНОЇ",
        "uncovered_required_seams": sorted(незадіяні),
        "eligibility_rule":
            "кандидат придатний ЛИШЕ якщо здатен задіяти КОЖЕН незадіяний "
            "обовʼязковий активний шов; часткове покриття права на роль не "
            "дає (§2.2)",
        "candidates_considered": розглянуті,
        "partially_covering_rejected": часткові,
        "eligible": sorted(к.safe_ref for к, _ in придатні),
        "coverage_selection_is_openly_biased": True,
        "statement": "ЦЕ СПРАВА ДЛЯ ПОКРИТТЯ ТЕСТОМ, А НЕ ПОЛЕ РЕКОМЕНДАЦІЇ "
                     "ГОСПОДАРСТВУ",
    }
    if not придатні:
        чек["result"] = "NO VALID AUXILIARY COVERAGE CASE FOUND"
        чек["safe_ref"] = None
        чек["note"] = ("часткова справа НЕ обирається (§18.3); фінальне "
                       "проходження P4 судить вихідний закон зрізу §17.4")
        return None, чек

    # §10 крок 4 · ширше покриття затверджених гілок — ВІДКРИТО як тест.
    # §10 крок 5 · при рівному покритті — маскований номер за зростанням.
    найширше = max(len(з) for _, з in придатні)
    фінал = [к for к, з in придатні if len(з) == найширше]
    обраний = min(фінал, key=lambda к: к.masked_number)
    чек["result"] = "AUXILIARY COVERAGE CASE SELECTED"
    чек["safe_ref"] = обраний.safe_ref
    чек["soil_spatial_support"] = обраний.support
    чек["grain"] = обраний.grain
    чек["preference_rule"] = ("ширше покриття вже затверджених гілок методу "
                              "(ПОКРИТТЯ ТЕСТОМ, §10 крок 4)")
    чек["tie_break_used"] = ("masked field number ascending"
                             if len(фінал) > 1 else None)
    чек["tied_candidates"] = (sorted(к.safe_ref for к in фінал)
                              if len(фінал) > 1 else [])
    return обраний, чек


# ── АУДИТ НЕЙТРАЛЬНОСТІ · NC-13 ──────────────────────────────────────

def аудит_нейтральності(кандидати, ознаки, результат_на_кандидата,
                        тяжкість_на_кандидата):
    """Чи котрась ранжувальна ознака є замаскованим агрономічним відбором.

    Запускається ПІСЛЯ вибору й на сам вибір не впливає — інакше результат
    зайшов би в ранжування з чорного ходу.

    Дві різні перевірки:

      * СТРУКТУРНА — вид ознаки. `MEASUREMENT_PRESENCE` для ОСНОВНОЇ
        заборонена завжди, бо її вирішує лабораторія, дивлячись на пробу;
      * ЕМПІРИЧНА — чи ознака РОЗДІЛЯЄ кандидатів за агрономічним
        результатом. Кореляція сама по собі ознаки не вбиває (вона може
        бути наслідком змішування партій), але вона називається вголос, і
        ознака, яка сортує кандидатів за тяжкістю, падає.
    """
    висновки = []
    for о in ознаки:
        бал = {к.safe_ref: о.extract(к) for к in кандидати}
        групи = {}
        for к in кандидати:
            групи.setdefault(бал[к.safe_ref], []).append(к)
        рядок = {"feature": о.key, "kind": о.kind,
                 "structurally_allowed_for_primary":
                     о.kind in ДОЗВОЛЕНІ_ДЛЯ_ОСНОВНОЇ,
                 "distinct_values": len(групи),
                 "groups": []}
        for значення, група in sorted(групи.items(), key=lambda п: str(п[0])):
            тяжкості = [тяжкість_на_кандидата[к.safe_ref] for к in група
                        if тяжкість_на_кандидата.get(к.safe_ref) is not None]
            дії = [результат_на_кандидата.get(к.safe_ref) for к in група]
            рядок["groups"].append({
                "feature_value": значення,
                "candidates": len(група),
                "action_cases": sum(1 for д in дії if д),
                "no_action_cases": sum(1 for д in дії if д is False),
                "mean_severity": (("%.3f" % statistics.mean(тяжкості))
                                  if тяжкості else None),
            })
        # Ознака СОРТУЄ за тяжкістю, якщо кожна її група однорідна за дією
        # і групи різні. Саме це робить проксі небезпечним.
        однорідні = [г for г in рядок["groups"]
                     if г["candidates"] > 0
                     and (г["action_cases"] == 0 or г["no_action_cases"] == 0)]
        рядок["separates_by_outcome"] = (
            len(групи) > 1 and len(однорідні) == len(рядок["groups"]))
        висновки.append(рядок)
    return tuple(висновки)
