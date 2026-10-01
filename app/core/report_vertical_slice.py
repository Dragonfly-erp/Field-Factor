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

__all__ = [
    "FORCE_BRIDGE", "ForceBridgeBlocked",
    "БАЗОВЕ_ЗЕРНО", "ПЕРІОД_ЗАВЕРШЕНИХ_СЕЗОНІВ",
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

# Завершені історичні сезони. 2026-й частковий і у фіналізовані історичні
# гроші не входить (§4 GO). Перелік НЕ зашитий: він приходить із виходу
# продюсера полем `період`, а це значення — лише перевірка, що прогін
# справді на завершених роках.
ПЕРІОД_ЗАВЕРШЕНИХ_СЕЗОНІВ = (2021, 2022, 2023, 2024, 2025)


class ForceBridgeBlocked(Exception):
    """Розподіл конверта між силами в наявній моделі не визначений."""


# ══ §8 · МІСТОК ДО СИЛ · МЕХАНІЧНА ВІДПОВІДЬ ══════════════════════════
#
# Питання GO §8 A–E, відповіді з ЧИТАННЯ `app/core/фактор_господарства.py`
# на `9f3c3d4`, а не з міркувань:
#
# A. Чи є сирі покомпонентні величини ДО грошового масштабування?
#    ТАК. `сирі` (рядки 535–540): чотири логарифмічні дефіцити
#    `вода / рік / ґрунт / технологія`, кожен обрізаний у нуль.
#
# B. Чи вони на спільній негрошовій шкалі?
#    ТАК. Логарифмічна шкала ефектів, невідʼємні.
#
# C. Чи є в моделі ДЕТЕРМІНОВАНЕ відношення розподілу, застосовне до
#    НОВОГО конверта без додавання методу?
#    НІ.
#    `_підігнати(розрив, частки)` (рядки 398–412) справді детерміноване й
#    пропорційне, але його перший аргумент — `розрив` (рядок 534):
#        розрив = (стеля культури − факт) / 10 × ціна
#    тобто СТАРИЙ повний розрив до 90-го процентиля культури.
#    Канонічний конверт `досяжний` — ОКРЕМА величина того самого циклу
#    (рядки 518–530, 555) з іншою точкою відліку (кращі поля СВОГО ТИПУ)
#    і з власним розкладом на ДВІ частини (`досяжний_стійке`,
#    `досяжний_сезон`) на базисі `д_стійке / д_сезону` — це ІНШИЙ набір
#    компонент, не ті чотири.
#    ВИРІШАЛЬНЕ. Рядки 526–528 кажуть прямо: у виведенні досяжного розриву
#    вода й рік СКОРОЧУЮТЬСЯ за побудовою — «вона однакова для цього поля
#    й для еталона того самого року… Рік теж: він спільний». Отже
#    канонічний конверт структурно НЕ містить ні водної, ні річної
#    компоненти. Призначити з нього гроші `force.weather`, яку Блок 3 §7.1
#    означує як «водна компонента + спільний ефект року», означало б
#    приписати гроші тому, чого виведення конверта доводить відсутність.
#
# D. Чи відношення незалежне від порядку й невідʼємне?
#    Саме `_підігнати` — так. Але це не має значення: C не виконано.
#
# E. Чи зберігає Σ Force = конверт?
#    `_підігнати` зберігає Σ = свого першого аргументу, тому підстановка
#    конверта зберегла б. Але це і є той самий рух «узяти старі відносні
#    частки сил і перемасштабувати їх на новий конверт», який GO §8
#    називає НЕ авторизованим.
#
# НЕЗАЛЕЖНО ВІД C–E · ДВА ЗАЛОЧЕНІ АВТОРИТЕТИ СУПЕРЕЧАТЬ ОДИН ОДНОМУ:
#
#   Блок 3 §24:        `Σ force_loss == envelope`
#   МАРШРУТ ред. 5 §2.5 (Р-22, ухвалено Власником 30.09.2026):
#     «Нормалізація часток до 100 % бюджету сили видаляється. Шеплі теж
#      знято… Замість розкладу: власне число кожної сили з названим
#      покриттям… сума власних чисел має право не дорівнювати цілому.»
#
# Перше вимагає, щоб сили складались у конверт; друге прямо дозволяє їм не
# складатись і скасовує пропорційний розклад. Обидва ухвалені Власником.
# Вибір між ними — методне рішення, не інженерне.
FORCE_BRIDGE: Dict[str, object] = {
    "state": "FORCE_REBINDING_METHOD_DECISION_REQUIRED",
    "existing_rule_found": False,
    "raw_components_exist": True,
    "common_non_money_scale": True,
    "deterministic_relation_applicable": False,
    "order_independent": True,
    "preserves_sum": True,
    "producer_ref": "app/core/фактор_господарства.py@9f3c3d4",
    "producer_lines": {
        "_підігнати": "398–412",
        "сирі (4 log deficits)": "535–540",
        "розрив = old full gap": "534",
        "канонічний конверт досяжний": "518–530, 555",
        "вода й рік скорочуються в досяжному": "526–528",
    },
    "why_blocked": (
        "Пропорційне відношення `_підігнати` привʼязане до СТАРОГО повного "
        "розриву; канонічний конверт має інший базис і власний розклад на "
        "дві частини, а його виведення структурно скорочує воду й рік — "
        "саме ті компоненти, з яких Блок 3 §7.1 складає force.weather."),
    "contract_conflict": {
        "Блок 3 §24": "Σ force_loss == envelope",
        "МАРШРУТ ред.5 §2.5 Р-22": (
            "нормалізація часток скасована; сума власних чисел сил має "
            "право не дорівнювати цілому"),
    },
    "consequence": (
        "Сили в payload не заповнюються. Це НЕ впливає на суму "
        "неприписаного: при нулі придатних Cause `UNATTRIBUTED` дорівнює "
        "конверту за будь-якого розподілу (Блок 3 §15), тому базовий рядок "
        "лишається повним і чесним без вибору розподілу."),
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
        return L.ValuationBasis(
            currency=currency,
            valuation_method=valuation_method,
            price_source=str(p.get("джерело") or "")[:200] or "не названо",
            price_date=str(p.get("дата") or "") or "не названо",
            price=D(str(ціна)))
    return None


# ══ БАЗОВІ РЯДКИ · §4, §5 ════════════════════════════════════════════

def base_rows_from_producer(producer, areas, yields=None,
                            completed_years=ПЕРІОД_ЗАВЕРШЕНИХ_СЕЗОНІВ):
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
                "field_type": (з.get("контекст") or {}).get("тип"),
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
        temporal=E.TemporalValidity(
            temporal_state=E.TemporalState.NOT_TIME_SENSITIVE),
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
        temporal=E.TemporalValidity(
            temporal_state=E.TemporalState.NOT_TIME_SENSITIVE),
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
            # НЕ канонічні гроші. Лишається видимим як діагностика.
            "diagnostic_money_uah": м.get("грн"),
            "diagnostic_uah_ha": м.get("грн_га"),
            "canonical_cause_money_uah": 0,
            "blocked_reason": причина,
            "what_would_unlock": ПРИЧИНИ_НЕПРИПИСАНОГО_ДОВІДКА.get(
                причина, (None, None))[1],
        })
    return вихід, dict(підсумок)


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
                  completed_years=ПЕРІОД_ЗАВЕРШЕНИХ_СЕЗОНІВ,
                  force_bridge=FORCE_BRIDGE):
    """Повний канонічний payload. Нічого не пише на диск.

    Гроші Cause беруться НЕ з legacy-механізмів і не з старого розриву:
    кожен базовий рядок проходить гейти B6.3-R1, і за D01 жодна Cause їх
    сьогодні не проходить. Тому `booked = 0`, а `unattributed = конверт` —
    і це дійсний стан, не збій (D01 §13).
    """
    рядки, відкинуті = base_rows_from_producer(
        producer, areas, yields, completed_years)

    базові, виключення = [], []
    claims = []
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

        конверт_грн = р["envelope_uah_ha"] * р["area_ha"]
        батько = yield_claim(р, method, run)
        claim = envelope_claim(р, оцінка, method, run, батько.claim_id)
        claims.extend((батько, claim))

        # ── Cause-претензій базового зерна НЕМА. Це не прогалина збірки, а
        # стан D01: жодна Cause не має оцінки ефекту на `поле × культура ×
        # рік` із розвʼязаним родоводом і повним провенансом. Тому леджер
        # не викликається з претензіями, а `booked` дорівнює нулю за
        # законом, а не за округленням.
        booked = D(0)
        неприписане = конверт_грн - booked
        покриття["money_ready_rows"] += 1
        покриття["rows_fully_unattributed"] += 1
        # ГЕКТАРО-РОКИ, не гектари: той самий гектар входить у стільки
        # рядків, скільки сезонів він відпрацював. Складати їх як гектари
        # означало б показати господарству площу, якої воно не має.
        покриття["eligible_hectare_years"] += float(р["area_ha"])

        базові.append(dict(
            р, money_ready=True, blocked=[], grain_key=ключ_зерна,
            envelope_uah=конверт_грн, booked_uah=booked,
            unattributed_uah=неприписане,
            valuation=оцінка, claim_id=claim.claim_id,
            evidence_money_class=E.Block3MoneyState.NO_BOOKING))

    діагностика, діаг_підсумок = assess_legacy_mechanisms(legacy_mechanisms)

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
        "base_rows": [_серіалізувати(р) for р in базові],
        "force_model": force_bridge,
        "aggregates": зведення,
        "exclusions": виключення,
        "unattributed_reasons": неприписані_причини,
        "diagnostic_summary": {
            "legacy_mechanisms": діагностика,
            "note": "Гроші legacy-механізмів — діагностика. У канонічні "
                    "суми Cause вони не входять (Блок 3 §21, §11 GO).",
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
