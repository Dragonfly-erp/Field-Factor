# -*- coding: utf-8 -*-
"""Вертикальний зріз звіту · канонічний payload із наявних даних.

ЩО ЦЕ. Один справжній шлях від виходу наявного продюсера до канонічного
payload: тожсамість → claims і доказ → конверт → леджер → неприписане →
детерміноване зведення → payload. Це доказ ІНТЕГРАЦІЇ, не ще один
ізольований модуль.

ЩО ЦЕ НЕ Є. Не новий метод. Жодної формули цей модуль не вводить: конверт
береться з `фактор_господарства.py` готовим числом, ціна — з даних
господарства, гейти доказу — з B6.2/B6.3. Не переключення споживачів:
`звіт_дані.py`, Radar, екрани й конвеєр Report не торкані й цей модуль не
читають.

ДАНИХ ГОСПОДАРСТВА ТУТ НЕМА. Модуль не знає, де лежать файли: усе входить
аргументами. Крок конвеєра знає шляхи, метод про них нічого не припускає.

КОНВЕРТ — ТІЛЬКИ КАНОНІЧНИЙ. `розклад_полів` віддає на кожен сезон ДВА
різні розриви:

    `розрив`    = (стеля культури − факт) × ціна   ← СТАРИЙ повний розрив
    `досяжний`  = 0,8 × відстань до кращих полів СВОГО ТИПУ   ← канонічний

Канонічним конвертом є `досяжний` і тільки він (Блок 3 §2). Старий повний
розрив лишається діагностикою й канонічний леджер НЕ фінансує (Блок 3 §3).

ЧОМУ СИЛ У PAYLOAD НЕМА. Див. `FORCE_BRIDGE` нижче: розподіл конверта між
`force.weather / force.soil / force.technology` у наявній моделі не
визначений, і вигадувати його виконавець права не має.

Джерела влади · Product `9f3c3d4`:
  docs/FIELDFACTOR_MONEY_ATTRIBUTION_CONTRACT_V1_0.md   §2 §3 §4 §5 §7 §24
  docs/FIELDFACTOR_EVIDENCE_DATA_STATE_CONTRACT_V1_0.md §A5 §E §G
  docs/FIELDFACTOR_D01_METHOD_DECISIONS_LOCK_V1_0.md    §9 §10 §11 §12
  docs/звіт/МАРШРУТ.md                                  §2.2 §2.5 (Р-22)
"""
import collections
import dataclasses
import decimal
import hashlib
import json
import pathlib
from typing import Dict, Optional, Tuple

from app.core import canonical_claims as CC
from app.core import canonical_money_ledger as L
from app.core import canonical_registry as R
from app.core import evidence_runtime as E
from app.core import legacy_canonical_adapter as A

def historical_year_window(year) -> E.TemporalValidity:
    """Часове вікно відомого історичного сезону · §7.

    `NOT_TIME_SENSITIVE` для `поле × культура × рік` було хибним: і врожай,
    і конверт привʼязані до конкретного сезону. Але дати збирання тут немає,
    і вигадувати її заборонено. Тому кодується ВІДОМЕ вікно року зі станом
    `AGE_KNOWN_VALIDITY_UNASSESSED`: вік відомий, придатність не оцінена
    (Блок 4 A15 — без правила чинності з джерела старість `STALE` не дає).
    """
    return E.TemporalValidity(
        temporal_state=E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED,
        valid_from="%d-01-01" % int(year), valid_to="%d-12-31" % int(year))


__all__ = [
    "historical_year_window", "reconcile_population",
    "FORCE_BRIDGE", "ForceBridgeBlocked",
    "БАЗОВЕ_ЗЕРНО", "СИЛА_ПОГОДА", "СИЛА_ҒРУНТ", "СИЛА_ТЕХНОЛОГІЯ",
    "КОНВЕРТ_НОСІЙ", "ПРИЧИНИ_НЕПРИПИСАНОГО",
    "fingerprint", "snapshot_id", "valuation_from_prices", "base_rows_from_producer",
    "yield_claim", "envelope_claim", "assess_legacy_mechanisms",
    "aggregate",
    "build_payload",
]

D = decimal.Decimal

# Блок 3 §4 · базовий grain історичної причинної атрибуції.
БАЗОВЕ_ЗЕРНО = E.Grain.FIELD_CROP_YEAR

# Носій конверта. Семантично INDICATOR, фінансова роль ALLOCATION_ENVELOPE.
КОНВЕРТ_НОСІЙ = "indicator.field_loss_envelope"

# ЗАВЕРШЕНІ СЕЗОНИ ТУТ НЕ ОГОЛОШУЮТЬСЯ (знято B6.5A-R1).
#
# Перша редакція тримала власний кортеж `(2021…2025)` поруч із
# `фактор_господарства.py::ПОВНІ` — два незалежні авторитети на одне
# питання, тобто рівно той дрейф, проти якого будувався Блок 6. Тепер
# `completed_years` — ОБОВʼЯЗКОВИЙ вхід: його подає запускач із ПОВНІ
# продюсера, а синтетичні тести — свій власний. 2026-й частковий не
# входить, бо його немає у ПОВНІ, а не бо так написано тут.


class ForceBridgeBlocked(Exception):
    """Розподіл конверта між силами в наявній моделі не визначений."""


# ══ МІСТОК ДО СИЛ · ЗАКРИТО B6.5A-R1 ════════════════════════════════
#
# Місток не вигаданий і не є перемасштабуванням старих часток. Він —
# ПРЯМЕ СЕМАНТИЧНЕ ВІДОБРАЖЕННЯ тих самих компонент, з яких уже зроблений
# канонічний конверт.
#
# `Ядро` (рядки 198–212) розкладає логарифм факту на:
#     д_вода  фізична водна компонента
#     вр      спільний ефект року
#     вп      стійкий ефект поля
#     зл      залишок поле × рік
#
# Блок 3 §7 означує сили:
#     force.weather    = водна компонента + спільний ефект року
#     force.soil       = стійкий ефект поля
#     force.technology = залишок поле × рік
#
# Канонічний конверт зроблений (рядки 524–532) РІВНО з двох відстаней:
#     д_стійке → `досяжний_стійке`   у стійкому ефекті поля
#     д_сезону → `досяжний_сезон`    у залишку поле × рік
# а вода й рік у цьому порівнянні СКОРОЧУЮТЬСЯ (рядки 526–528), бо поле й
# його еталон того самого року мають їх однаковими.
#
# Отже відображення однозначне:
#
#     force.weather    = 0                     ← поза базисом конверта
#     force.soil       = досяжний_стійке
#     force.technology = досяжний_сезон
#
#     Σ = конверт, за побудовою конверта
#
# Це не Шеплі, не нормалізація й не старі відносні частки: жодне число не
# масштабується, обидві компоненти беруться як є.
СИЛА_ПОГОДА = "force.weather"
СИЛА_ҒРУНТ = "force.soil"
СИЛА_ТЕХНОЛОГІЯ = "force.technology"

# §4 · ЩО ОЗНАЧАЄ НУЛЬ ПОГОДИ. Це найлегше місце для хибного читання, тому
# підпис їде в payload разом із числом, а не лишається в документації.
НУЛЬ_ПОГОДИ_ПІДПИС = (
    "Нуль усередині ЦЬОГО канонічного конверта втрати поля НЕ означає, що "
    "погода не впливала на врожай. Водна компонента й спільний ефект року "
    "лежать ПОЗА базисом цього конверта за побудовою: поле порівнюється з "
    "еталоном ТОГО САМОГО року, і там вони скорочуються. Погодна "
    "експозиція й річний контекст лишаються в діагностиці.")

НУЛЬ_ПОГОДИ_ЗАБОРОНЕНЕ_ЧИТАННЯ = "погода не дала втрат"

FORCE_BRIDGE = {
    "state": "RESOLVED_BY_EXISTING_PRODUCER_SEMANTICS",
    "existing_rule_found": True,
    "mapping": {
        СИЛА_ПОГОДА: "0 · поза базисом конверта (вода й рік скорочуються)",
        СИЛА_ҒРУНТ: "досяжний_стійке · стійкий ефект поля",
        СИЛА_ТЕХНОЛОГІЯ: "досяжний_сезон · залишок поле × рік",
    },
    "identity": "force.weather + force.soil + force.technology == envelope",
    "not_this": ["Shapley", "нормалізація до 100 %",
                 "перемасштабування старих відносних часток сил"],
    "producer_ref": "app/core/фактор_господарства.py@47c0f01",
    "producer_lines": {
        "Ядро · розклад логарифма": "198–212",
        "д_стійке / д_сезону": "524–532",
        "вода й рік скорочуються": "526–528",
        "досяжний_стійке / досяжний_сезон у сезоні": "555–557",
    },
    "force_is_model_bucket": (
        "Блок 3 §7: FORCE != чиста агрономічна причина. Сила — модельний "
        "кошик; те, що вона отримала гроші, не робить названу категорію "
        "доведеною причиною."),
    "weather_zero_note": НУЛЬ_ПОГОДИ_ПІДПИС,
}


# ══ ПРИЧИНИ НЕПРИПИСАНОГО · §13 ══════════════════════════════════════
#
# Людські підписи до причин виключення леджера плюс те, що саме
# розблокувало б кожну. Формулювання «що розблокує» беруться ЛИШЕ там, де
# їх дає D01; де D01 їх не дає — стоїть None, і жодної рекомендації не
# вигадується.
ПРИЧИНИ_НЕПРИПИСАНОГО_ДОВІДКА: Dict[str, Tuple[str, Optional[str]]] = {
    L.ExclusionReason.EVIDENCE_NOT_ELIGIBLE: (
        "клас доказу не дає права на причинні гроші",
        "явна ефект-модель із джерелом: датасет або крива, культура й "
        "контекст, оцінка ефекту low/central/high (D01 §9)"),
    L.ExclusionReason.NOT_A_CAUSE_MONEY_OWNER: (
        "сутність не буває власником історичних причинних грошей",
        None),
    L.ExclusionReason.BLOCKING_CONFLICT: (
        "докази розходяться так, що міняється причинний висновок",
        "явне правило арбітражу для цього claim (Блок 4 A12, D01 §5)"),
    L.ExclusionReason.TRANSFERABILITY_NOT_PERMITTED: (
        "переносність зовнішнього ефекту не дає права на гроші",
        "оцінена переносність DIRECT_MATCH або ACCEPTABLE_TRANSFER із "
        "сумісною локальною експозицією (Блок 4 A8, D01 §10)"),
    L.ExclusionReason.WRONG_GRAIN: (
        "зерно не базове для грошей",
        "оцінка ефекту на зерні поле × культура × рік (Блок 3 §4)"),
    L.ExclusionReason.GRAIN_KEY_MISMATCH: (
        "ключ зерна не той, що в конверта", None),
    L.ExclusionReason.BASIS_MISMATCH: (
        "підстава оцінювання розходиться з конвертом", None),
    L.ExclusionReason.UNRESOLVED_OVERLAP: (
        "перетин із іншою претензією не розведений",
        "доказове розведення перетину: факторний дизайн або шлях-"
        "специфічна оцінка (D01 §7, п. 6)"),
    L.ExclusionReason.DUPLICATE_EFFECT_CLAIM: (
        "той самий claim поданий двічі з різними сумами", None),
    L.ExclusionReason.DUPLICATE_SCOPE: (
        "на ту саму Cause × область ефекту є кілька придатних оцінок, "
        "захищуваного primary немає",
        "вибір primary за послідовністю арбітражу Блоку 4 ДО леджера "
        "(D01 §5)"),
    L.ExclusionReason.MISSING_VALUATION_PROVENANCE: (
        "провенанс оцінювання неповний або суперечить підставі",
        "валюта, ціна, дата й джерело ціни в прогоні (Блок 3 §5)"),
    L.ExclusionReason.INCOMPLETE_MONEY_PROVENANCE: (
        "провенанс D01 §12 неповний",
        "method_id, method_version, parameter_set_id, parameter_version, "
        "parameter_hash, product_code_sha, report_code_sha, data_snapshot, "
        "cohort, time_window (D01 §12)"),
    L.ExclusionReason.INVALID_CLAIM_LINEAGE: (
        "родовід claim не розвʼязується проти справжніх claims",
        "виміряна або похідна експозиція на цьому полі з розвʼязаним "
        "родоводом (Блок 4 A4, E5-22)"),
    L.ExclusionReason.ZERO_ENVELOPE: (
        "конверт сили нульовий", None),
}

ПРИЧИНИ_НЕПРИПИСАНОГО = frozenset(ПРИЧИНИ_НЕПРИПИСАНОГО_ДОВІДКА)


# ══ ЗВЕДЕННЯ НАСЕЛЕННЯ · §2 ═════════════════════════════════════════

ПРИЧИНА_ВИПАДАННЯ_НЕВІДОМА = "ABSENT_FROM_PRODUCER_OUTPUT"


def reconcile_population(source_keys, producer_keys, money_ready_keys,
                         areas, reason_for=None):
    """Арифметичне зведення трьох населень · §2.

    `source_keys` / `producer_keys` / `money_ready_keys` — множини
    `(field_id, crop, year)`. `reason_for` — відображення ключа на причину
    випадання; його подає запускач, бо тільки він бачить внутрішні етапи
    продюсера (водний баланс, поріг культури). Без нього причина
    називається `ABSENT_FROM_PRODUCER_OUTPUT`, а не вгадується.

    Повертає зведення, у якому кожне випале поле-рік має культуру, рік,
    гектари й причину. Тожсамість замикається:

        джерело = money-ready + випало(джерело→продюсер) + випало(→гроші)
    """
    s, pr, mr = set(source_keys), set(producer_keys), set(money_ready_keys)
    випало_продюсер = sorted(s - pr)
    випало_гроші = sorted(pr - mr)
    зайве = sorted(pr - s)

    def _га(k):
        return float(areas.get(k[0]) or 0)

    def _звести(ключі, стадія):
        по_причині = collections.defaultdict(
            lambda: {"field_years": 0, "hectare_years": 0.0,
                     "crops": collections.Counter()})
        for k in ключі:
            причина = ((reason_for or {}).get(k)
                       or ПРИЧИНА_ВИПАДАННЯ_НЕВІДОМА)
            c = по_причині[причина]
            c["field_years"] += 1
            c["hectare_years"] += _га(k)
            c["crops"][k[1]] += 1
        return {пр: {"stage": стадія, "field_years": в["field_years"],
                     "hectare_years": round(в["hectare_years"], 1),
                     "by_crop": dict(в["crops"])}
                for пр, в in sorted(по_причині.items())}

    омісії = _звести(випало_продюсер, "source→producer")
    омісії.update(_звести(випало_гроші, "producer→money_ready"))
    return {
        "closes": len(mr) + len(випало_продюсер) + len(випало_гроші) == len(s),
        "source_field_years": len(s),
        "money_ready_field_years": len(mr),
        "omitted_source_to_producer": len(випало_продюсер),
        "omitted_producer_to_money_ready": len(випало_гроші),
        "unexpected_in_producer_not_in_source": len(зайве),
        "omissions": омісії,
        "omitted_hectare_years_total": round(
            sum(_га(k) for k in випало_продюсер + випало_гроші), 1),
    }


# ══ ВІДБИТОК ВХОДІВ · §15 ════════════════════════════════════════════

def fingerprint(paths) -> Dict[str, str]:
    """SHA-256 кожного фактично прочитаного входу.

    Не mtime і не розмір: §15 прямо забороняє тожсамість за часом зміни.
    Відбиток рахується по ВМІСТУ, тому однакові дані дають однаковий
    снапшот на будь-якій машині.
    """
    вихід = {}
    for p in paths:
        p = pathlib.Path(p)
        h = hashlib.sha256(p.read_bytes()).hexdigest()
        вихід[p.name] = h
    return dict(sorted(вихід.items()))


def snapshot_id(відбиток: Dict[str, str]) -> str:
    зліпок = json.dumps(відбиток, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(зліпок.encode("utf-8")).hexdigest()[:32]


# ══ ОЦІНЮВАННЯ · §7 ═════════════════════════════════════════════════

def valuation_from_prices(prices, crop: str, currency="UAH",
                          valuation_method="revenue-gap") -> Optional[
                              L.ValuationBasis]:
    """Підстава оцінювання для культури з даних господарства.

    Повертає `None`, якщо ціни на культуру НЕМА. Нуль замість відсутньої
    ціни не ставиться: `Missing price != 0` (§7).
    """
    for p in prices:
        if p.get("культура") != crop:
            continue
        ціна = p.get("ціна_грн_т")
        if ціна is None:
            return None
        # ЗМІНЕНО B6.5A-R1 · заглушок більше немає. Перша редакція ставила
        # «не названо» замість відсутнього джерела чи дати — тобто
        # підставляла ЗНАЧЕННЯ на місце відсутності й робила рядок
        # money-ready без справжнього провенансу. MISSING != VALUE.
        джерело = str(p.get("джерело") or "").strip()
        дата = str(p.get("дата") or "").strip()
        if not джерело or not дата:
            return None
        return L.ValuationBasis(
            currency=currency, valuation_method=valuation_method,
            price_source=джерело[:200], price_date=дата, price=D(str(ціна)))
    return None


# ══ БАЗОВІ РЯДКИ · §4, §5 ════════════════════════════════════════════

def base_rows_from_producer(producer, areas, yields, completed_years,
                            field_types):
    """Рядки `FIELD × CROP × YEAR` із виходу `розклад_полів`.

    Конверт береться ГОТОВИМ числом із `сезони[*]["досяжний"]` — це
    канонічний досяжний розрив (кращі поля свого типу × 80 %). Формула не
    повторюється й не переписується.

    Повертає `(рядки, відкинуті)`. Нічого не зникає молчки: кожен
    відкинутий сезон несе причину.
    """
    поля = ((producer.get("розклад_полів") or {}).get("поля") or {})
    рядки, відкинуті = [], []
    бачені = {}
    for поле in sorted(поля):
        з = поля[поле]
        площа = areas.get(поле)
        for с in (з.get("сезони") or []):
            рік, культура = с.get("рік"), с.get("культура")
            ключ = (поле, культура, рік)
            if рік not in completed_years:
                відкинуті.append({"grain_key": ключ,
                                  "reason": "NOT_COMPLETED_SEASON"})
                continue
            if ключ in бачені:
                # §21.3 · базові рядки унікальні. Дубль не складається.
                відкинуті.append({"grain_key": ключ,
                                  "reason": "DUPLICATE_BASE_GRAIN"})
                continue
            бачені[ключ] = True
            конверт_га = с.get("досяжний")
            рядок = {
                "field_id": поле, "crop": культура, "year": рік,
                # §6 · тип поля — із ТОГО САМОГО мапу, що пішов у
                # `розклад_полів`, а не з показового підпису `контекст`:
                # `контекст` заповнений лише для полів з одним сезоном.
                "field_type": field_types.get(поле),
                "area_ha": None if площа is None else D(str(площа)),
                "actual_yield_c_ha": (yields or {}).get(ключ),
                "envelope_uah_ha": (None if конверт_га is None
                                    else D(str(конверт_га))),
                "reference_source": с.get("еталон_звідки"),
                "reference_cohort": с.get("еталон_полів"),
                "centre_state": (з.get("центр") or {}).get("стан"),
                # СТАРИЙ повний розрив — ТІЛЬКИ діагностика (Блок 3 §3).
                "diagnostic_full_gap_uah_ha": (
                    None if с.get("розрив") is None else D(str(с["розрив"]))),
                "diagnostic_legacy_force_split": с.get("сили"),
                "envelope_parts": {
                    "стійке": с.get("досяжний_стійке"),
                    "сезон": с.get("досяжний_сезон"),
                },
            }
            рядки.append(рядок)
    рядки.sort(key=lambda р: (р["field_id"], р["crop"], р["year"]))
    return рядки, відкинуті


def yield_claim(row, method, run) -> CC.CanonicalClaim:
    """Claim фактичної врожайності · БАТЬКО конверта.

    Конверт — величина ПОХІДНА, і B6.2 (E5-13) не дає похідному claim
    існувати без названих батьків. Це не формальність: без цього запису
    конверт стояв би ні на чому, і саме таку дірку ремонт B6.3-R1
    закривав у грошах. Врожайність — `OBSERVED_RECORD`, тому власних
    батьків не потребує.
    """
    cid = "yield-%s-%s-%s" % (row["field_id"], row["crop"], row["year"])
    return CC.CanonicalClaim(
        claim_id=cid, canonical_id="indicator.yield",
        subject_id=row["field_id"], grain=БАЗОВЕ_ЗЕРНО,
        value=E.NumericValue.known(row["actual_yield_c_ha"]),
        unit="ц/га",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.OBSERVED_RECORD,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.HIGH,
        strength_basis="облік господарства · залікова вага",
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.OWNER_APPROVED,
        temporal=historical_year_window(row["year"]),
        method=method, run=run,
        limit="факт урожаю; сам собою ні розриву, ні причини не встановлює")


def envelope_claim(row, valuation, method, run,
                   parent_claim_id=None) -> CC.CanonicalClaim:
    """Claim носія конверта. Семантично INDICATOR, не Cause.

    Конверт — не причинна оцінка, тому `effect_evidence_class` у нього
    `NOT_APPLICABLE`, а `historical_money_role` з реєстру —
    `ALLOCATION_ENVELOPE`. Нести причинний клас носій конверта не має
    права (B6.2 ворота 14).

    `parent_claim_id` — claim фактичної врожайності. Похідний claim без
    батьків B6.2 не приймає, і це правильно.
    """
    cid = "env-%s-%s-%s" % (row["field_id"], row["crop"], row["year"])
    батьки = ((parent_claim_id,) if parent_claim_id else
              ("yield-%s-%s-%s" % (row["field_id"], row["crop"],
                                   row["year"]),))
    return CC.CanonicalClaim(
        claim_id=cid, canonical_id=КОНВЕРТ_НОСІЙ,
        subject_id=row["field_id"], grain=БАЗОВЕ_ЗЕРНО,
        value=E.NumericValue.known(row["envelope_uah_ha"]),
        unit="UAH/ha",
        data_state=E.DataState.AVAILABLE,
        finding_state=E.FindingState.PRESENT,
        origin_type=E.OriginType.DERIVED_CALCULATION,
        effect_evidence_class=E.EffectEvidenceClass.NOT_APPLICABLE,
        evidence_strength=E.EvidenceStrength.MODERATE,
        strength_basis="конверт із моделі продюсера; еталон %s, когорта %s"
                       % (row["reference_source"], row["reference_cohort"]),
        conflict_state=E.ConflictState.NO_CONFLICT,
        approval_state=E.ApprovalState.PROVISIONAL,
        temporal=historical_year_window(row["year"]),
        coverage=None, method=method, run=run,
        input_claim_ids=батьки, exposure_claim_ids=(),
        limit="конверт — межа розподілу, не причинна втрата; старий повний "
              "розрив канонічний леджер не фінансує (Блок 3 §3)")


# ══ ДІАГНОСТИЧНИЙ ШАР · §10, §11 ═════════════════════════════════════

def assess_legacy_mechanisms(mechanisms):
    """Legacy-механізми → канонічна тожсамість + чому не бронюють.

    Гроші legacy-механізму (`грн`) НІКОЛИ не входять у канонічні суми
    Cause: вони лишаються в `diagnostic_money_uah` і позначені як
    діагностика (§11). Тожсамість бере адаптер B6.4, а не здогад.
    """
    вихід = []
    аудит = {}
    підсумок = collections.Counter()
    for м in mechanisms:
        код, ключ = м.get("код"), м.get("ключ")
        legacy_id = "%s / %s" % (код, ключ) if код else (ключ or "")
        r = A.find(A.LegacySystem.PRODUCT_MECHANISMS, legacy_id)
        рівень = str(м.get("рівень_числа") or "")
        стан = str(м.get("стан") or "")
        # Клас доказу — за кросвоком Блоку 4, а не за словом у legacy-полі.
        if r is not None and r.migration_action == A.MigrationAction.SIGNAL_ONLY:
            клас = E.EffectEvidenceClass.ASSOCIATION_ONLY
            підпис = "Є локальний сигнал"
        elif м.get("кореляція") is not None or м.get("різниця_ц_га") is not None:
            клас = E.EffectEvidenceClass.ASSOCIATION_ONLY
            підпис = "Є локальний сигнал"
        elif рівень == "за правилом":
            клас = E.EffectEvidenceClass.RULE_ONLY
            підпис = "За правилом"
        else:
            клас = E.EffectEvidenceClass.UNKNOWN_EFFECT
            підпис = "Ефект невідомий"
        причина = (L.ExclusionReason.EVIDENCE_NOT_ELIGIBLE
                   if not E.effect_class_permits_cause_money(клас)
                   else L.ExclusionReason.WRONG_GRAIN)
        підсумок[причина] += 1
        вихід.append({
            "legacy_system": A.LegacySystem.PRODUCT_MECHANISMS,
            "legacy_id": legacy_id,
            "legacy_force": м.get("сила"),
            "canonical": {
                "resolved": r is not None,
                "migration_action": r.migration_action if r else None,
                "targets": list(r.canonical_targets) if r else [],
                "ambiguity": r.ambiguity_state if r else None,
                "requires_context": bool(r.requires_context) if r else None,
                "money_permission": r.money_permission if r else None,
                "forbidden_targets": list(r.forbidden_targets) if r else [],
            },
            "effect_evidence_class": клас,
            "user_label": підпис,
            "legacy_level_word": рівень or None,
            "legacy_state_word": стан or None,
            # §10 · ГРОШЕЙ ТУТ НЕМА. Стара сума — вихід знятого
            # розподільника за асоціативними вагами, тому в показовий шар
            # вона не йде ЗОВСІМ: лише в `audit_only`. Корисна діагностика
            # лишається — контраст, кореляція, покриття, тожсамість.
            "canonical_cause_money_uah": 0,
            "observed_contrast_c_ha": м.get("різниця_ц_га"),
            "correlation": м.get("кореляція"),
            "measured_on": (м.get("виміряно_на") or {}).get("полів"),
            "coverage": м.get("покриття"),
            "crops": м.get("культури"),
            "blocked_reason": причина,
            "what_would_unlock": ПРИЧИНИ_НЕПРИПИСАНОГО_ДОВІДКА.get(
                причина, (None, None))[1],
        })
        if м.get("грн"):
            аудит[legacy_id] = м.get("грн")
    return вихід, dict(підсумок), аудит


# ══ ЗВЕДЕННЯ · §21.13 ════════════════════════════════════════════════

def aggregate(rows):
    """Детерміноване зведення: суми УНІКАЛЬНИХ базових рядків.

    Жодного рівня не рахується окремою формулою — усі вищі рівні є
    сумами тих самих базових рядків (Блок 3 §4).
    """
    def нуль():
        return {"envelope_uah": D(0), "booked_uah": D(0),
                "unattributed_uah": D(0), "area_ha": D(0), "rows": 0}

    рівні = {"farm": collections.defaultdict(нуль),
             "farm_year": collections.defaultdict(нуль),
             "crop_year": collections.defaultdict(нуль),
             "crop": collections.defaultdict(нуль),
             "field": collections.defaultdict(нуль)}
    for р in rows:
        if not р.get("money_ready"):
            continue
        внесок = (р["envelope_uah"], р["booked_uah"], р["unattributed_uah"],
                  р["area_ha"])
        for рівень, ключ in (("farm", "ГОСПОДАРСТВО"),
                             ("farm_year", р["year"]),
                             ("crop_year", "%s · %s" % (р["crop"], р["year"])),
                             ("crop", р["crop"]),
                             ("field", р["field_id"])):
            с = рівні[рівень][ключ]
            с["envelope_uah"] += внесок[0]
            с["booked_uah"] += внесок[1]
            с["unattributed_uah"] += внесок[2]
            с["area_ha"] += внесок[3]
            с["rows"] += 1
    return {к: {str(kk): {п: (str(vv) if isinstance(vv, D) else vv)
                          for п, vv in v.items()}
                for kk, v in sorted(в.items(), key=lambda x: str(x[0]))}
            for к, в in рівні.items()}


# ══ PAYLOAD · §12 ════════════════════════════════════════════════════

def build_payload(*, producer, prices, areas, yields=None,
                  legacy_mechanisms=(), method, run, input_fingerprint,
                  producer_reported_field_years=None,
                  completed_years, field_types,
                  source_population=None, population_reconciliation=None,
                  force_bridge=FORCE_BRIDGE):
    """Повний канонічний payload. Нічого не пише на диск.

    Гроші Cause беруться НЕ з legacy-механізмів і не з старого розриву:
    кожен базовий рядок проходить гейти B6.3-R1, і за D01 жодна Cause їх
    сьогодні не проходить. Тому `booked = 0`, а `unattributed = конверт` —
    і це дійсний стан, не збій (D01 §13).
    """
    рядки, відкинуті = base_rows_from_producer(
        producer, areas, yields, completed_years, field_types)

    базові, виключення = [], []
    claims = []
    числові_розбіжності = []
    покриття = collections.Counter()
    покриття["field_years_encountered"] = len(рядки) + len(відкинуті)
    покриття["completed_field_years"] = len(рядки)
    # Поле-роки, які продюсер НЕ віддав узагалі, цей шар побачити не може.
    # Тому їхня кількість називається явно, а не ховається в різниці.
    if producer_reported_field_years is not None:
        покриття["producer_reported_field_years"] = int(
            producer_reported_field_years)
        покриття["field_years_absent_from_producer"] = max(
            0, int(producer_reported_field_years)
            - покриття["field_years_encountered"])
        поза = (producer.get("розклад_полів") or {}).get("поза_моделлю")
        покриття["producer_out_of_model"] = поза or None

    for р in рядки:
        оцінка = valuation_from_prices(prices, р["crop"])
        бракує = []
        if оцінка is None:
            бракує.append("MISSING_PRICE")
            покриття["rows_missing_price"] += 1
        if р["area_ha"] is None:
            бракує.append("MISSING_AREA")
            покриття["rows_missing_area"] += 1
        if р["envelope_uah_ha"] is None:
            бракує.append("MISSING_ENVELOPE")
            покриття["rows_missing_envelope"] += 1
        # §6 · КОНВЕРТ ЗАЛЕЖИТЬ ВІД ТИПУ ПОЛЯ, тому рядок без відомого
        # типу або без провенансу еталона канонічно НЕ аудитований і
        # money-ready лишатися не має права.
        if not р.get("field_type"):
            бракує.append("MISSING_FIELD_TYPE")
            покриття["rows_missing_field_type"] += 1
        if not р.get("reference_source"):
            бракує.append("MISSING_REFERENCE_SOURCE")
            покриття["rows_missing_reference_source"] += 1
        if р.get("reference_cohort") is None:
            бракує.append("MISSING_REFERENCE_COHORT")
            покриття["rows_missing_reference_cohort"] += 1
        if р["actual_yield_c_ha"] is None:
            # Конверт похідний від урожаю; без батька claim не будується
            # (B6.2, E5-13). Нуль замість урожаю не підставляється.
            бракує.append("MISSING_YIELD")
            покриття["rows_missing_yield"] += 1

        ключ_зерна = L.GrainKey(БАЗОВЕ_ЗЕРНО, (
            ("field", р["field_id"]), ("crop", р["crop"]),
            ("year", str(р["year"]))))

        if бракує:
            виключення.append({
                "grain": [р["field_id"], р["crop"], р["year"]],
                "reason": бракує[0], "detail": ", ".join(бракує),
                "envelope_uah": None})
            базові.append(dict(р, money_ready=False, blocked=бракує,
                               grain_key=ключ_зерна))
            continue

        # ── КОНВЕРТ БУДУЄТЬСЯ З ДВОХ КОМПОНЕНТ, А НЕ З ОКРУГЛЕНОГО ЦІЛОГО
        #
        # §5: конверт = `досяжний_стійке + досяжний_сезон`, обидві величини
        # посезонні й неокруглені. Так `Σ Force == envelope` виходить
        # ТОЧНОЮ в Decimal за побудовою, а не з точністю до копійки.
        # Різниця з продюсерським `досяжний` — лише представлення float, і
        # вона МІРЯЄТЬСЯ й виводиться, а не припускається.
        стійке_га = D(str(р["envelope_parts"]["стійке"]))
        сезон_га = D(str(р["envelope_parts"]["сезон"]))
        конверт_га = стійке_га + сезон_га
        розбіжність = abs(конверт_га - р["envelope_uah_ha"])
        числові_розбіжності.append(розбіжність)

        конверт_грн = конверт_га * р["area_ha"]
        ґрунт_грн = стійке_га * р["area_ha"]
        технологія_грн = сезон_га * р["area_ha"]
        погода_грн = D(0)          # поза базисом конверта, не «нуль ефекту»

        # Провенанс прогону НА РЯДКУ несе ціну САМЕ ЦІЄЇ культури: конверт
        # перевіряє узгодженість підстави з прогоном, і спільний прогін із
        # ціною однієї культури був би тут розбіжністю.
        прогін_рядка = dataclasses.replace(
            run, valuation_method=оцінка.valuation_method,
            price_source=оцінка.price_source, price_date=оцінка.price_date)

        батько = yield_claim(р, method, прогін_рядка)
        claim = envelope_claim(р, оцінка, method, прогін_рядка,
                               батько.claim_id)
        claims.extend((батько, claim))

        # ── СПРАВЖНІЙ КАНОНІЧНИЙ ЛЕДЖЕР, не ручні нулі (§6).
        #
        # Cause-претензій немає, і це стан D01, а не прогалина збірки. Але
        # нулі більше не ставляться рукою: їх дає `book_allocation`, отже
        # тожсамості Блоку 3 §15 і §24 перевіряє ЛЕДЖЕР, а не цей модуль.
        конверт = L.AllocationEnvelope(
            envelope_id="env-%s-%s-%s" % (р["field_id"], р["crop"],
                                          р["year"]),
            carrier_canonical_id=КОНВЕРТ_НОСІЙ, grain_key=ключ_зерна,
            amount=конверт_грн, valuation=оцінка,
            reference_rule="кращі поля того самого типу під тією самою "
                           "культурою × 80 % досяжної відстані",
            run=прогін_рядка)
        леджер = L.book_allocation(
            конверт,
            {СИЛА_ПОГОДА: погода_грн, СИЛА_ҒРУНТ: ґрунт_грн,
             СИЛА_ТЕХНОЛОГІЯ: технологія_грн},
            candidates_by_force={},
            claim_index=CC.build_claim_index((батько, claim)))

        сили = {}
        for f in леджер.forces:
            сили[f.force_canonical_id] = {
                "amount_uah": str(f.force_amount),
                "booked_uah": str(f.attributed_amount),
                "unattributed_uah": str(f.unattributed_amount),
                "bookings": len(f.bookings),
                "exclusions": [{"reason": x.reason, "detail": x.detail}
                               for x in f.excluded],
                "state": ("OUT_OF_ENVELOPE_BASIS" if f.force_amount == 0
                          else "FULLY_UNATTRIBUTED" if f.fully_unattributed
                          else "PARTIALLY_ATTRIBUTED"),
                "force_is_model_bucket": True,
            }
        сили[СИЛА_ПОГОДА]["zero_means"] = НУЛЬ_ПОГОДИ_ПІДПИС
        сили[СИЛА_ПОГОДА]["must_not_be_read_as"] = (
            НУЛЬ_ПОГОДИ_ЗАБОРОНЕНЕ_ЧИТАННЯ)

        покриття["money_ready_rows"] += 1
        if леджер.attributed_amount == 0:
            покриття["rows_fully_unattributed"] += 1
        else:
            покриття["rows_with_cause_bookings"] += 1
        # ГЕКТАРО-РОКИ, не гектари: той самий гектар входить у стільки
        # рядків, скільки сезонів він відпрацював.
        покриття["eligible_hectare_years"] += float(р["area_ha"])

        базові.append(dict(
            р, money_ready=True, blocked=[], grain_key=ключ_зерна,
            envelope_uah=конверт_грн,
            envelope_uah_ha_from_components=конверт_га,
            producer_total_numeric_diff=розбіжність,
            booked_uah=леджер.attributed_amount,
            unattributed_uah=леджер.unattributed_amount,
            forces=сили, valuation=оцінка, claim_id=claim.claim_id,
            evidence_money_class=E.Block3MoneyState.NO_BOOKING))

    діагностика, діаг_підсумок, легасі_аудит = assess_legacy_mechanisms(
        legacy_mechanisms)

    # Усі базові рядки мусять бути унікальні за зерном (§21.3).
    ключі = [(р["field_id"], р["crop"], р["year"]) for р in базові]
    if len(set(ключі)) != len(ключі):
        raise L.LedgerError("базові рядки не унікальні за FIELD×CROP×YEAR")

    зведення = aggregate([р for р in базові if р.get("money_ready")])

    # Середньорічна придатна площа — гектаро-роки, поділені на кількість
    # років, які справді зустрілись у придатних рядках.
    _роки_у_рядках = {р["year"] for р in базові if р.get("money_ready")}
    if _роки_у_рядках:
        покриття["eligible_area_ha_per_year"] = round(
            покриття["eligible_hectare_years"] / len(_роки_у_рядках), 1)
        покриття["years_in_money_ready_rows"] = len(_роки_у_рядках)

    # ══ §4 · НАСЕЛЕННЯ Й ПОКРИТТЯ · ТРИ РІВНІ, ЗВЕДЕНІ АРИФМЕТИЧНО ═══
    def _нас(рядки_):
        return {
            "field_years": len(рядки_),
            "fields": len({r[0] for r in рядки_}),
            "crops": len({r[1] for r in рядки_}),
            "hectare_years": round(sum(
                float(areas.get(r[0]) or 0) for r in рядки_), 1),
        }

    _гр = [(р["field_id"], р["crop"], р["year"]) for р in базові]
    _мр = [(р["field_id"], р["crop"], р["year"]) for р in базові
           if р.get("money_ready")]
    населення = {
        "producer": _нас(_гр),
        "money_ready": _нас(_мр),
    }
    if source_population is not None:
        населення["source"] = dict(source_population)
    for рівень, дані in населення.items():
        for к, в in дані.items():
            покриття["%s_%s" % (рівень, к)] = в

    # Відсотки — від ДЖЕРЕЛА, якщо воно подане; інакше від продюсера, і
    # це сказано полем `coverage_base`.
    база_покриття = населення.get("source") or населення["producer"]
    покриття["coverage_base"] = ("source_completed_history"
                                 if "source" in населення
                                 else "producer_output")
    покриття["coverage_field_year_pct"] = (
        round(100.0 * населення["money_ready"]["field_years"]
              / база_покриття["field_years"], 1)
        if база_покриття["field_years"] else None)
    покриття["coverage_hectare_year_pct"] = (
        round(100.0 * населення["money_ready"]["hectare_years"]
              / база_покриття["hectare_years"], 1)
        if база_покриття["hectare_years"] else None)

    # §4 · покриті гектари НА РІК — це НЕ площа господарства. Прибрана
    # площа господарства тут не рахується й так не зветься.
    покриття["covered_ha_per_year"] = покриття.get("eligible_area_ha_per_year")
    покриття["covered_ha_per_year_is_not"] = (
        "прибрана площа господарства за рік · це лише покрита частина")
    покриття.pop("eligible_area_ha_per_year", None)

    причини = collections.Counter(в["reason"] for в in виключення)
    причини.update(діаг_підсумок)
    неприписані_причини = []
    for причина, лічба in sorted(причини.items()):
        підпис, розблокує = ПРИЧИНИ_НЕПРИПИСАНОГО_ДОВІДКА.get(
            причина, (причина, None))
        неприписані_причини.append({
            "reason": причина, "label": підпис, "count": лічба,
            "what_data_or_evidence_would_unlock": розблокує})

    return {
        "meta": {
            "schema": "fieldfactor.canonical_report_payload/1",
            "base_money_grain": БАЗОВЕ_ЗЕРНО,
            "envelope_rule": "кращі поля того самого типу під тією самою "
                             "культурою × 80 % досяжної відстані "
                             "(Блок 3 §2)",
            "completed_years": list(completed_years),
            "cause_activation": "D01: money-ready soil Causes = 0; "
                                "cause.water_stress = "
                                "TRANSFERRED_EXTERNAL_CANDIDATE, не активована",
        },
        "coverage": dict(покриття),
        "population_reconciliation": population_reconciliation,
        # ══ §5 · ЗАГОЛОВНЕ ЧИСЛО НЕСЕ МЕЖУ СВОГО НАСЕЛЕННЯ ════════════
        "headline": {
            "canonical_envelope_uah": str(sum(
                (р["envelope_uah"] for р in базові if р.get("money_ready")),
                D(0))),
            "coverage_limited": bool(
                (покриття.get("coverage_field_year_pct") or 0) < 100.0),
            "means": ("канонічний конверт НА ПОКРИТОМУ НАСЕЛЕННІ"
                      if (покриття.get("coverage_field_year_pct") or 0) < 100.0
                      else "канонічний конверт на всьому авторизованому "
                           "населенні"),
            "must_not_be_read_as": "загальна втрата господарства",
            "extrapolation": "НЕ робиться: непокриті рядки не домножуються "
                            "й не оцінюються за покритими",
            "coverage_field_year_pct":
                покриття.get("coverage_field_year_pct"),
            "coverage_hectare_year_pct":
                покриття.get("coverage_hectare_year_pct"),
        },
        "base_rows": [_серіалізувати(р) for р in базові],
        "force_model": dict(
            force_bridge,
            totals={
                к: {
                    "amount_uah": str(sum(
                        (D(р["forces"][к]["amount_uah"]) for р in базові
                         if р.get("money_ready")), D(0))),
                    "booked_uah": str(sum(
                        (D(р["forces"][к]["booked_uah"]) for р in базові
                         if р.get("money_ready")), D(0))),
                    "unattributed_uah": str(sum(
                        (D(р["forces"][к]["unattributed_uah"])
                         for р in базові if р.get("money_ready")), D(0))),
                }
                for к in (СИЛА_ПОГОДА, СИЛА_ҒРУНТ, СИЛА_ТЕХНОЛОГІЯ)
            },
            totals_are="SUM(base rows) · не перерахунок на вищому рівні"),
        "aggregates": зведення,
        "exclusions": виключення,
        "unattributed_reasons": неприписані_причини,
        "diagnostic_summary": {
            "legacy_mechanisms": діагностика,
            "note": "Контрасти, кореляції, покриття й тожсамість — корисна "
                    "діагностика. ГРОШЕЙ тут немає: стара сума знятого "
                    "розподільника живе лише в `audit_only` (Блок 3 §21).",
            "display_allowed": True,
            "canonical_money": False,
        },
        # ══ §10 · ЛИШЕ ДЛЯ АУДИТУ ═════════════════════════════════════
        # Стара механізмова сума — відомий НЕканонічний вихід знятого
        # розподільника за асоціативними вагами. Вона не має права
        # зʼявитись ні в канонічних сумах Cause, ні в силах, ні в
        # заголовку звіту, ні в звичайному показовому payload. Тут вона
        # лежить окремо й помічена двома прапорцями.
        "audit_only": {
            "display_allowed": False,
            "canonical_money": False,
            "legacy_noncanonical_money": {
                "total_uah": sum(легасі_аудит.values()) or 0,
                "per_mechanism_uah": легасі_аудит,
                "source": "знятий розподільник за асоціативними вагами; "
                          "нормалізація часток до 100 % бюджету сили",
                "why_not_canonical":
                    "Блок 3 §21 зве цю логіку REPLACE: association weight "
                    "!= causal money allocator. Числа лишені для звірки "
                    "«було / стало», не для показу.",
            },
        },
        "provenance": {
            "method": {
                "method_id": method.method_id,
                "method_version": method.method_version,
                "parameter_set_id": method.parameter_set_id,
                "parameter_version": method.parameter_version,
                "parameter_hash": method.parameter_hash,
            },
            "run": {
                "run_id": run.run_id,
                "product_code_sha": run.product_code_sha,
                "report_code_sha": run.report_code_sha,
                "data_snapshot": run.data_snapshot,
                "cohort": run.cohort,
                "time_window": run.time_window,
                "valuation_method": run.valuation_method,
                "price_source": run.price_source,
                "price_date": run.price_date,
            },
            "input_fingerprint": input_fingerprint,
            "data_snapshot_id": snapshot_id(input_fingerprint),
            # §5 · максимальна ЧИСЛОВА розбіжність між конвертом, зібраним
            # із двох компонент, і продюсерським `досяжний`. Це допуск
            # представлення float, не агрономічний допуск.
            "max_component_sum_vs_producer_total": (
                str(max(числові_розбіжності)) if числові_розбіжності
                else "0"),
        },
    }


def _серіалізувати(р):
    """Decimal → рядок, щоб JSON не втратив точності на float."""
    вихід = {}
    for к, в in р.items():
        if isinstance(в, D):
            вихід[к] = str(в)
        elif isinstance(в, L.GrainKey):
            вихід[к] = {"grain": в.grain, "parts": dict(в.parts)}
        elif isinstance(в, L.ValuationBasis):
            вихід[к] = {"currency": в.currency, "price": str(в.price),
                        "price_date": в.price_date,
                        "price_source": в.price_source,
                        "valuation_method": в.valuation_method}
        else:
            вихід[к] = в
    return вихід
