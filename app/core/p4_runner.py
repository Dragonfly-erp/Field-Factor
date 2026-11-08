# -*- coding: utf-8 -*-
"""Прогін P4 на реальних даних · єдине місце, яке знає, ДЕ лежать дані.

Розподіл обовʼязків тримається правила `CLAUDE.md`: «крок конвеєра знає, де
лежать дані; метод про їхнє розташування нічого не припускає». Тому
`p4_readiness` і `p4_vertical_slice` не містять ані шляху, ані назви файла —
усе це живе тут, і сюди ж приходить ізоляція legacy.

ІЗОЛЯЦІЯ LEGACY — ДВА БОКИ, НЕ ОДИН (§15.2, §15.3 контракту зрізу).

  * **шлях імпорту.** Жоден модуль P4 не імпортує legacy-гроші ґрунту ні
    прямо, ні транзитивно. Сторожа доводить це обходом справжнього графа
    імпортів, а не читанням першого рядка;
  * **шлях читання файла.** Прогін читає ТІЛЬКИ через `_читати()`, і той
    відмовляє за ДВОМА семантичними правилами, а не за переліком назв:
      1. вхід не лежить у теці згенерованого виходу — `DERIVED != RAW`;
      2. вхід не несе маркерів ПРИПИСАНОЇ втрати / механізму / розподілу.
    Ціна й паспорт продукту несуть гроші законно — це ціна за одиницю, а не
    приписана втрата, тому вони проходять. Перелік назв у `ВІДОМІ_ЛЕГАСІ`
    існує тільки як підпис відомої небезпеки; сторожею він не є.

ЩО ЦЕЙ МОДУЛЬ НЕ РОБИТЬ: не правит даних господарства, нічого не записує в
`робота/`, не друкує справжніх кодів полів.

Джерела влади:
  docs/product/FIELDFACTOR_P4_REAL_CASE_AND_DATA_READINESS_PROTOCOL_V1.md §8
  docs/product/FIELDFACTOR_P4_ACIDITY_LIMING_VERTICAL_SLICE_CONTRACT_V1.md §15
  CLAUDE.md
"""
import hashlib
import io
import json
import pathlib
from dataclasses import dataclass
from decimal import Decimal
from typing import Dict, Optional, Tuple

from app.core import evidence_runtime as E
from app.core import norms
from app.core import normalization
from app.core import p4_decision_case as DC
from app.core import p4_readiness as RD
from app.core import p4_vertical_slice as VS

__all__ = [
    "RunnerError", "LegacyBoundaryError", "Джерела", "ВІДОМІ_ЛЕГАСІ",
    "МАРКЕРИ_ПРИПИСАНОЇ_ВТРАТИ", "ТЕКИ_ЗГЕНЕРОВАНОГО", "МОДУЛІ_P4",
    "побудувати_джерела", "прогін", "Прогін", "межа_імпортів",
]


class RunnerError(DC.P4Error):
    """Прогін не може бути виконаний чесно."""


class LegacyBoundaryError(RunnerError):
    """Спроба завести в P4 legacy-гроші — межа тримається на побудові."""


# ── МЕЖА LEGACY · СЕМАНТИЧНА, НЕ СПИСКОВА ────────────────────────────
#
# Правило 1 · похідне не є сирим. Тека згенерованого виходу конвеєра несе
# ПОХІДНІ артефакти, і джерелом правди P4 вони не стають (§3.1, §8.1).
ТЕКИ_ЗГЕНЕРОВАНОГО: Tuple[str, ...] = ("out", "output", "generated", "вихід")

# Правило 2 · маркери ПРИПИСАНОЇ втрати. Ціна за тонну грошима є, але
# приписаною втратою — ні. Приписану втрату видає не слово «грн», а
# структура: механізм, причина, розподіл, конверт, сума втрати.
МАРКЕРИ_ПРИПИСАНОЇ_ВТРАТИ: Tuple[str, ...] = (
    "втрат", "механізм", "причин", "розподіл", "конверт", "сума_млн",
    "сума_грн", "приписан", "attributed", "loss", "allocation",
)

# Відомі небезпеки СТАНОМ НА ЦЕЙ КОМІТ. Це підпис, а не сторожа: межу
# тримають два правила вище, і новий legacy-артефакт із іншою назвою впаде
# на них так само (§15.3).
ВІДОМІ_ЛЕГАСІ: Tuple[str, ...] = (
    "кислотність.json", "screen_03.json", "screen_03_1.json",
    "розбір_причин.json", "причини_03_1.json", "вплив_03.json",
    "тип_культура_гроші.json", "тип_культура_перерозподіл.json",
    "конверт_2025.json", "canonical_report_payload.json",
)

# ПЕРЕЛІК ЗАБОРОНЕНИХ МОДУЛІВ ЖИВЕ В СТОРОЖІ, НЕ ТУТ.
#
# Причина конкретна й перевірена: сторожа legacy-мостика ловить споживачів
# простим пошуком своєї назви в будь-якому `.py` поза текою `перевірки/`.
# Назвати заборонений модуль тут означало б самому впасти в її ворота — і
# правильно: рантайм не місце для списку табу. Обхід графа лишається тут,
# бо це інструмент; що саме заборонено — каже
# `перевірки/p4_вертикальний_зріз.py`.

# Модулі самого P4 — обхід графа імпортів починається з них.
МОДУЛІ_P4: Tuple[str, ...] = (
    "app.core.p4_decision_case", "app.core.p4_readiness",
    "app.core.p4_vertical_slice", "app.core.p4_runner",
)


def _ключі(обʼєкт, зібрано=None):
    """Усі ключі структури, рекурсивно. Потрібне правилу 2."""
    зібрано = зібрано if зібрано is not None else set()
    if isinstance(обʼєкт, dict):
        for к, в in обʼєкт.items():
            зібрано.add(str(к))
            _ключі(в, зібрано)
    elif isinstance(обʼєкт, (list, tuple)):
        for в in обʼєкт:
            _ключі(в, зібрано)
    return зібрано


def _читати(шлях, роль):
    """Єдині ворота читання. Відмовляє за двома семантичними правилами."""
    p = pathlib.Path(шлях)
    частини = {ч.lower() for ч in p.parts}
    спільне = частини & set(ТЕКИ_ЗГЕНЕРОВАНОГО)
    if спільне:
        raise LegacyBoundaryError(
            "вхід %r (роль %s) лежить у теці згенерованого виходу %s: "
            "`DERIVED != RAW`, похідний артефакт джерелом правди P4 не стає "
            "(§3.1, §8.1)" % (p.name, роль, sorted(спільне)))
    with io.open(p, encoding="utf-8") as ф:
        дані = json.load(ф)
    підозрілі = sorted(
        к for к in _ключі(дані)
        if any(м in к.lower() for м in МАРКЕРИ_ПРИПИСАНОЇ_ВТРАТИ))
    if підозрілі:
        raise LegacyBoundaryError(
            "вхід %r (роль %s) несе маркери приписаної втрати %s: P4 "
            "історичних причинних грошей кислотності не споживає (§15.3)"
            % (p.name, роль, підозрілі[:5]))
    return дані


def _хеш(шлях) -> str:
    """SHA-256 ВМІСТУ. Час зміни файла не враховується ніколи.

    Та сама угода, що в `report_vertical_slice.fingerprint`; імпорт звідти
    свідомо не робиться, бо той модуль тягне legacy-мостик, а межа імпорту
    P4 мусить лишитись чистою.
    """
    h = hashlib.sha256()
    with io.open(pathlib.Path(шлях), "rb") as ф:
        for блок in iter(lambda: ф.read(1 << 20), b""):
            h.update(блок)
    return h.hexdigest()


# ── ДЖЕРЕЛА ──────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Джерела:
    """Усе, що прогін прочитав, із відбитком вмісту кожного входу."""
    observations: Tuple[RD.SoilObservation, ...]
    analysed_fields: frozenset
    masks: Dict[str, int]
    crops: Dict[str, Optional[str]]
    derived_without_raw: Tuple[str, ...]
    passport: VS.ProductPassport
    price: Optional[VS.PriceQuote]
    operation: Optional[VS.OperationCost]
    fingerprint: Dict[str, str]
    population_note: Dict[str, int]

    @property
    def snapshot_id(self) -> str:
        зліпок = json.dumps(self.fingerprint, sort_keys=True,
                            ensure_ascii=False)
        return hashlib.sha256(зліпок.encode("utf-8")).hexdigest()[:32]


def побудувати_джерела(*, ґрунт_шлях, зони_шлях, поля_шлях, агро_шлях,
                       ціни_шлях, похідний_ґрунт_шлях=None,
                       продукт="дефекат") -> Джерела:
    """Прочитати реальні дані господарства й зібрати входи P4.

    Перелік кандидатів починається з АВТОРИТЕТНИХ СИРИХ спостережень ґрунту
    плюс привʼязки до авторитетного реєстру полів (§8.1). Похідний шар поля
    джерелом правди НЕ стає; він читається лише щоб НАЗВАТИ записи без
    сирого підпертя (§8.3).
    """
    ґрунт = _читати(ґрунт_шлях, "сирі спостереження ґрунту")
    зони = _читати(зони_шлях, "геометрія зон")
    поля = _читати(поля_шлях, "реєстр полів")
    агро = _читати(агро_шлях, "план / історія культур")
    ціни = _читати(ціни_шлях, "довідник цін")

    # Маскований номер = позиція поля в реєстрі, від 1 (CLAUDE.md).
    from app.core import маска_поля

    маски = маска_поля.номери(поля)
    проаналізовані = frozenset(
        р["field_id"] for р in поля if р.get("має_аналіз") == "так")
    площі = {р["zone_id"]: р.get("площа_зони_га") for р in зони}

    культури: Dict[str, Optional[str]] = {}
    останній: Dict[str, int] = {}
    for р in агро:
        к, рік = р.get("field_id"), р.get("рік")
        if к is None or рік is None:
            continue
        if к not in останній or рік > останній[к]:
            останній[к] = рік
            картка = normalization.культура(р.get("культура"))
            культури[к] = картка.get("ключ") if картка else None

    спостереження = []
    for р in sorted(ґрунт, key=lambda x: (x.get("field_id") or "",
                                          x.get("zone_id") or "")):
        зона_ід = р.get("zone_id")
        номер = None
        if зона_ід and "_Z" in зона_ід:
            хвіст = зона_ід.rsplit("_Z", 1)[1]
            номер = int(хвіст) if хвіст.isdigit() else None
        спостереження.append(RD.SoilObservation(
            field_key=р["field_id"], unit_key=зона_ід, unit_number=номер,
            protocol=р.get("протокол"), sample_id=р.get("sample_id"),
            source_kind=р.get("джерело_протоколу") or "",
            source_location="авторитетний сирий шар ґрунту господарства",
            sampled_at=р.get("дата_відбору"),
            values={к: р.get(к) for к in (
                "pH_H2O", "pH_KCl", "pH_буф", "ЄКО", "H_percent",
                "Ca_percent", "Mg_percent", "K_percent", "BS")},
            texture=р.get("USDA_texture"),
            # Явна тожсамість зони з полігоном. Опора НЕ виводиться з лічби
            # записів: один запис із явною зоною лишається ZONE_SAMPLED (§3.3).
            zone_associated=bool(зона_ід) and зона_ід in площі,
            field_composite=False,
            # Справжніх координат проби джерело не несе, тому GRID/POINT тут
            # недосяжний — і вдавати його не можна (§4.7).
            coordinates=None,
            area_ha=площі.get(зона_ід),
            area_source="полігон зони (контур господарства, KML)",
            raw_backed=True))

    похідні_без_сирого = ()
    if похідний_ґрунт_шлях:
        похідний = _читати(похідний_ґрунт_шлях, "похідний шар ґрунту на поле")
        сирі_поля = {о.field_key for о in спостереження}
        похідні_без_сирого = tuple(sorted(
            р.get("field_id") for р in похідний
            if р.get("field_id") not in сирі_поля))

    паспорт = VS.ProductPassport(product=продукт,
                                 passport=norms.ПРОДУКТИ[продукт])
    ціна = _ціна_матеріалу(ціни, паспорт.passport.get("назва") or продукт,
                           ціни_шлях)
    операція = _вартість_внесення(ціни)

    відбиток = {}
    for шлях in (ґрунт_шлях, зони_шлях, поля_шлях, агро_шлях, ціни_шлях):
        p = pathlib.Path(шлях)
        відбиток[p.name] = _хеш(p)

    return Джерела(
        observations=tuple(спостереження), analysed_fields=проаналізовані,
        masks=маски, crops=культури,
        derived_without_raw=похідні_без_сирого,
        passport=паспорт, price=ціна, operation=операція,
        fingerprint=dict(sorted(відбиток.items())),
        population_note={
            "raw_soil_observations": len(спостереження),
            "fields_with_raw_soil": len({о.field_key for о in спостереження}),
            "zone_polygons": len(площі),
            "registry_fields": len(поля),
            "registry_fields_marked_analysed": len(проаналізовані),
            "derived_layer_records_without_raw_backing":
                len(похідні_без_сирого),
        })


def _ціна_матеріалу(ціни, назва, шлях) -> Optional[VS.PriceQuote]:
    """Ціна — і ТІЛЬКИ ціна. Опис діючої речовини з довідника забирається
    окремим текстовим полем і в хімію переводу НЕ заходить (§12.8)."""
    for м in ціни.get("матеріали", ()):
        if (м.get("назва") or "").strip().lower() != назва.strip().lower():
            continue
        if м.get("ціна") is None or м.get("дата_ціни") is None:
            return None
        return VS.PriceQuote(
            product=назва, amount=Decimal(str(м["ціна"])),
            currency="UAH", unit=м.get("одиниця") or "т",
            price_date=м["дата_ціни"],
            price_source=м.get("джерело_ціни") or pathlib.Path(шлях).name,
            declared_chemistry_text=м.get("діюча"))
    return None


def _вартість_внесення(ціни) -> Optional[VS.OperationCost]:
    """Ставка операції, НАЗВАНОЇ саме для внесення вапна.

    Нічого схожого не позичається. `Внесення добрив` розкидачем мінеральних
    добрив вартістю внесення вапна не є (§12.4, NC-15), тому цей пошук
    вимагає, щоб назва операції прямо казала про вапно чи меліорант.
    """
    слова = ("вапн", "меліорант", "дефекат", "доломіт", "lime")
    for р in ціни.get("роботи", ()):
        назва = (р.get("назва") or "").lower()
        if any(с in назва for с in слова):
            return VS.OperationCost(
                operation_name=р["назва"],
                action_canonical_id="action.liming",
                amount=Decimal(str(р["ставка_грн_га"])),
                currency="UAH", unit="грн/га",
                source="довідник цін господарства · роботи")
    return None


# ── ПРОГІН ───────────────────────────────────────────────────────────

@dataclass(frozen=True)
class Прогін:
    readiness: RD.Готовність
    primary_receipt: Dict
    coverage_receipt: Optional[Dict]
    gate: VS.ExitGate
    run: E.RunProvenance
    neutrality_audit: Tuple[Dict, ...]
    population_note: Dict[str, int]

    def payload(self) -> Dict:
        """Детермінований семантичний вихід прогону.

        Метадані прогону (`run_id`, годинник) стоять ОКРЕМО від семантики:
        на семантичну рівність вони не впливають (§23 GO).
        """
        return {
            "schema": "fieldfactor.p4_run/1",
            "readiness": {
                "candidate_count": len(self.readiness.candidates),
                "candidates": [к.safe_ref for к in self.readiness.candidates],
                "population": self.readiness.population,
                "rejections": [
                    {"category": в.category, "safe_ref": в.safe_ref,
                     "detail": в.detail}
                    for в in sorted(self.readiness.rejections,
                                    key=lambda в: (в.category,
                                                   в.safe_ref or ""))],
                "hard_entry": {к: dict(sorted(в.items())) for к, в
                               in sorted(self.readiness.hard_entry.items())},
                "conditional_gaps": {к: list(в) for к, в in sorted(
                    self.readiness.conditional_gaps.items())},
            },
            "primary_selection_receipt": self.primary_receipt,
            "coverage_selection_receipt": self.coverage_receipt,
            "primary_case": self.gate.primary.semantic_payload(),
            "auxiliary_case": (None if self.gate.auxiliary is None
                               else self.gate.auxiliary.semantic_payload()),
            "exit_gate": self.gate.payload(),
            "neutrality_audit": list(self.neutrality_audit),
            "population_note": dict(sorted(self.population_note.items())),
        }

    def run_payload(self) -> Dict:
        """Метадані прогону. СЕМАНТИКИ тут немає."""
        return {
            "run_id": self.run.run_id,
            "data_snapshot": self.run.data_snapshot,
            "cohort": self.run.cohort,
            "time_window": self.run.time_window,
        }

    def serialize(self) -> str:
        return DC.canonical_json(self.payload())


def прогін(джерела: Джерела, *, run_id="p4-local", коренева_тека=None) -> Прогін:
    """Готовність → ОСНОВНА → оцінка покриття → умовна ДОПОМІЖНА → ворота."""
    готовність = RD.перелічити(
        джерела.observations, джерела.analysed_fields, джерела.masks,
        похідні_без_сирого=джерела.derived_without_raw)

    основна_кандидат, чек_основної = RD.обрати_основну(готовність.candidates)
    культура_основної = джерела.crops.get(основна_кандидат.field_key)
    основна = VS.виконати(
        основна_кандидат, DC.CaseRole.PRIMARY, культура_основної,
        джерела.passport, джерела.price, джерела.operation,
        коренева_тека=коренева_тека)

    незадіяні = DC.ОБОВʼЯЗКОВІ_АКТИВНІ_ШВИ - основна.active_seams
    допоміжна = None
    чек_покриття = None
    шукали = bool(незадіяні)
    знайшли = False
    if незадіяні:
        def оракул(к):
            return VS.оракул_швів(к, джерела.crops.get(к.field_key),
                                  джерела.passport, джерела.price,
                                  джерела.operation)

        допоміжний_кандидат, чек_покриття = RD.обрати_допоміжну(
            готовність.candidates, незадіяні, оракул,
            виключити=(основна_кандидат.field_key,))
        if допоміжний_кандидат is not None:
            знайшли = True
            допоміжна = VS.виконати(
                допоміжний_кандидат, DC.CaseRole.AUXILIARY_COVERAGE,
                джерела.crops.get(допоміжний_кандидат.field_key),
                джерела.passport, джерела.price, джерела.operation,
                коренева_тека=коренева_тека,
                мета_покриття="задіяти обовʼязкові активні шви P4, які "
                              "ОСНОВНА справа чесно не задіяла: %s"
                              % ", ".join(sorted(незадіяні)),
                запитані_шви=tuple(sorted(незадіяні)))
    else:
        чек_покриття = {
            "role": DC.CaseRole.AUXILIARY_COVERAGE,
            "coverage_required": False,
            "reason": "ОСНОВНА справа задіяла всі обовʼязкові активні шви "
                      "P4 — допоміжна справа не потрібна (§18.2)",
            "uncovered_required_seams": [],
        }

    ворота = VS.звести(
        primary=основна, auxiliary=допоміжна,
        primary_completed_honestly=True,
        coverage_search_ran=шукали, coverage_case_found=знайшли)

    # ── АУДИТ НЕЙТРАЛЬНОСТІ · після вибору, на вибір не впливає ────────
    дія, тяжкість = {}, {}
    for к in готовність.candidates:
        шви = VS.оракул_швів(к, джерела.crops.get(к.field_key),
                             джерела.passport, джерела.price, джерела.operation)
        дія[к.safe_ref] = DC.Шов.ЗАСТОСОВНІСТЬ_ДІЇ in шви
        значення = [о.values.get("pH_KCl") for о in к.observations
                    if о.має("pH_KCl")]
        тяжкість[к.safe_ref] = (sum(значення) / len(значення)
                                if значення else None)
    аудит = RD.аудит_нейтральності(
        готовність.candidates, RD.ОЗНАКИ_ОСНОВНОЇ, дія, тяжкість)

    прогін_провенанс = E.RunProvenance(
        run_id=run_id, data_snapshot=джерела.snapshot_id,
        cohort="поля господарства з авторитетним сирим аналізом ґрунту",
        time_window="аналіз ґрунту 2026 року")

    return Прогін(
        readiness=готовність, primary_receipt=чек_основної,
        coverage_receipt=чек_покриття, gate=ворота, run=прогін_провенанс,
        neutrality_audit=аудит, population_note=джерела.population_note)


def межа_імпортів(заборонені, модулі=МОДУЛІ_P4):
    """Транзитивний обхід графа імпортів модулів P4.

    Повертає перелік порушень. Перший рядок файла тут не читається: беруться
    справді імпортовані модулі з `sys.modules` кожного пакета P4, бо саме
    вони заходять у рантайм.
    """
    import importlib
    import sys
    заборонені = tuple(заборонені)
    if not заборонені:
        raise RunnerError(
            "порожній перелік заборонених модулів: ворота без заборон "
            "тримали б істину ні про що")
    порушення = []
    for назва in модулі:
        importlib.import_module(назва)
    бачені, черга = set(), list(модулі)
    while черга:
        поточний = черга.pop()
        if поточний in бачені:
            continue
        бачені.add(поточний)
        м = sys.modules.get(поточний)
        if м is None:
            continue
        for атрибут in vars(м).values():
            імʼя = getattr(атрибут, "__name__", None)
            if (isinstance(імʼя, str) and імʼя.startswith("app.core.")
                    and імʼя not in бачені):
                черга.append(імʼя)
    for з in заборонені:
        if з in бачені:
            порушення.append(
                "модулі P4 транзитивно затягують %s: legacy-гроші ґрунту "
                "межу імпорту не перетинають (§15.2)" % з)
    return tuple(порушення)
