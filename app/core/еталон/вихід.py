# -*- coding: utf-8 -*-
"""Фізичний вихід еталона: знакове відхилення, payload 03 і шов для карти.

ЗНАКОВИЙ РЕЗУЛЬТАТ (§9.2, `DEC-030`) — і недобір, і перевищення:

    signed_deviation_t_ha = actual_t_ha − reference_t_ha
    shortfall_t_ha        = max(reference_t_ha − actual_t_ha, 0)
    outperformance_t_ha   = max(actual_t_ha − reference_t_ha, 0)

Знак НЕ обрізається. Перевищення НЕ є «відʼємними грошима втрати»: це вхід
майбутнього перекалібрування.

R1 · ТРИ СТАНИ ВЖИТКУ ЗАМІСТЬ ОДНОГО

    REFERENCE_ESTABLISHED        канонічна фізична істина сезону
    REFERENCE_DIAGNOSTIC_ONLY    число є, але канонічним воно не є
    REFERENCE_NOT_ESTABLISHED    числа немає, і це стан, а не нуль

І окремо від них — `reference_money_eligible`. «Еталон встановлено» ще не
означає «цим числом можна рахувати гроші»: історичні гроші не мають права
брати кожне числове значення без розбору.

ОДИН РОЗРАХУНОК — ДВА СПОЖИВАЧІ. Майбутня карта «Фактор поля» мусить
споживати ТУ САМУ істину, що екран 03, і не має права рахувати другу версію.
Тому шов один: `map_ready` будується з тих самих записів, що `screen_03`.

БАГАТОРІЧНИЙ ШАР — ОПИСОВИЙ. Синтетичного числа «багаторічний резерв = X т/га»
тут немає й бути не може (§9.10): сезонні записи первинні, над ними живуть
частота, персистентність, напрям, тренд і стійкість.

ВІДСУТНІСТЬ — СТАН, НЕ НУЛЬ. `NO_DATA` і `REFERENCE_NOT_ESTABLISHED` їздять
словом; нуля замість них не буває.
"""
import statistics as st

from app.core.еталон import ЗЕРНО, ВЕРСІЯ_МЕТОДУ as ВЕРСІЯ_ПАКЕТА, т_га
from app.core.еталон import профіль as ПФ
from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ
from app.core.еталон import тип_поля as ТП
from app.core.еталон import компаратор as КМ
from app.core.еталон import фронтир as ФР

СХЕМА = "fieldfactor.attainable-reference/v1.6-r6"

ВСТАНОВЛЕНО = "REFERENCE_ESTABLISHED"
ДІАГНОСТИЧНИЙ = "REFERENCE_DIAGNOSTIC_ONLY"
НЕ_ВСТАНОВЛЕНО = "REFERENCE_NOT_ESTABLISHED"
НЕМАЄ_ДАНИХ = "NO_DATA"

СТАНИ_ВЖИТКУ = (ВСТАНОВЛЕНО, ДІАГНОСТИЧНИЙ, НЕ_ВСТАНОВЛЕНО)

МЕТРИКИ = ("actual_yield", "attainable_reference", "signed_deviation",
           "shortfall", "outperformance")

ОДИНИЦЯ = "t/ha"

# Чому рядок не допущений до грошей. Вісім умов §10 R1, кожна названа.
ГРОШІ_НЕ_КАНОН = "REFERENCE_NOT_CANONICAL"
ГРОШІ_ПРОФІЛЬ = "PROFILE_NOT_ACCEPTED"
ГРОШІ_СЕЗОН = "ROUTE_NOT_TARGET_SEASON_COMPATIBLE"
ГРОШІ_ДОКАЗ = "SIMILARITY_EVIDENCE_BELOW_GATE"
ГРОШІ_ОСКАРЖЕНО = "REFERENCE_CHALLENGED_BY_OBSERVED_RESULT"
ГРОШІ_ЧЕЛЕНДЖЕР = "MATERIAL_CHALLENGER_DISAGREEMENT"
ГРОШІ_ТЕМПОРАЛЬНО = "TEMPORALLY_INVALID_STATE_FEATURE_USED"
# R2. Поріг довіри для грошей піднятий: `LOW` фізичне число лишається
# видимим там, де воно інакше захищене, але точної червоної гривні з нього
# не роблять.
ГРОШІ_ДОВІРА = "SUPPORT_CONFIDENCE_BELOW_MONEY_THRESHOLD"
# R2. Маршрут міжсезонного приведення має власні ворота: без тіньової
# валідації на цій культурі він до грошей не йде.
ГРОШІ_КРОС_СЕЗОН = "CROSS_SEASON_FALLBACK_NOT_VALIDATED"
# R3. Центральний недобір може існувати, а робастного — не бути: підтриманий
# діапазон еталона перетинає фактичний урожай. Фізичне число лишається
# видимим; грошей із нього не роблять.
ГРОШІ_НЕ_РОБАСТНО = "SHORTFALL_NOT_ROBUST_TO_REFERENCE_UNCERTAINTY"
# R3. Екстремальний розрив не обрізається, але й не створює грошей сам собою:
# спершу автоматична перевірка цілісності вихідного рядка.
ГРОШІ_ЕКСТРЕМУМ = "EXTREME_GAP_DATA_REVIEW_REQUIRED"

# Імена станів R3.
НЕВИЗНАЧЕНІСТЬ_МАСШТАБУ = "REFERENCE_SCALE_UNCERTAINTY"
РОБАСТНИЙ_НЕДОБІР = "ROBUST_SHORTFALL_ESTABLISHED"
НЕ_РОБАСТНИЙ_НЕДОБІР = "SHORTFALL_NOT_ROBUST"
БЕЗ_НЕДОБОРУ = "NO_CENTRAL_SHORTFALL"
# Рядок, де канонічного еталона немає, до питання робастності не доходить:
# його відмовив попередній рубіж, і дублювати відмову новою причиною означало б
# рахувати ту саму втрату двічі.
НЕДОБІР_БЕЗ_ЕТАЛОНА = "NO_CANONICAL_REFERENCE"
ЕКСТРЕМУМ_ПЕРЕВІРКА = "EXTREME_GAP_REVIEW_REQUIRED"
ЕКСТРЕМУМ_ОК = "SOURCE_INTEGRITY_PASS"
ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО = "INTEGRITY_NOT_ESTABLISHED"
ЕКСТРЕМУМ_НЕ_ПОТРІБНО = "NOT_REQUIRED"

# ── R4 · причини відмови грошам ─────────────────────────────────────────────
# Емпіричний фронтир не встановлений: показаного верху порівнянних полів
# цього сезону просто немає.
ГРОШІ_БЕЗ_ФРОНТИРА = "EMPIRICAL_FRONTIER_NOT_ESTABLISHED"
# Peer-полів менше пʼяти: тоді існує лише тест `top3`, а `top5` немає, і
# перевірити стійкість верхньої групи нічим.
ГРОШІ_МАЛО_PEER = "FEWER_THAN_FIVE_QUALIFYING_PEER_FIELDS"
# Факт не нижчий за НИЖНЮ межу емпіричного діапазону: центральний недобір
# може існувати, але він не переживає законного іншого способу взяти верх.
ГРОШІ_НЕ_НИЖЧЕ = "ACTUAL_NOT_BELOW_EMPIRICAL_REFERENCE_LOW"
# Склад компаратора змінює висновок.
ГРОШІ_КОМПАРАТОР = "COMPARATOR_MEMBERSHIP_UNSTABLE"
# Порівняння тримається на слабкому контексті.
ГРОШІ_СЛАБКИЙ_КОНТЕКСТ = "COMPARISON_IS_WEAK_CONTEXT_ONLY"
# Челенджер `q` перевертає грошовий висновок.
ГРОШІ_Q_ЧЕЛЕНДЖЕР = "Q_CHALLENGES_EMPIRICAL_FRONTIER"
# Міжсезонна залежність не розвʼязана.
ГРОШІ_КРОС_НЕ_ПОКАЗАНО = "CROSS_SEASON_LOCAL_DEMONSTRATION_NOT_ESTABLISHED"
# Екстремальний розрив чекає ЗМІСТОВНОГО перегляду людиною.
ГРОШІ_ПЕРЕГЛЯД = "EXTREME_GAP_SUBSTANTIVE_REVIEW_PENDING"
# R5 §7. Запасний шлях до історичних грошей не допускається ВЗАГАЛІ, доки
# окреме рішення Власника його туди не впустить. Двозначність «≥ 5 peer-полів
# АБО валідований fallback» закрита консервативно, а не розширенням.
ГРОШІ_ЗАПАСНИЙ_ШЛЯХ = "FALLBACK_NOT_ADMITTED_TO_HISTORICAL_MONEY"
# R5 §4. Канонічного числа без профілю, що обрав його peer-поля, не буває.
ГРОШІ_КОМПАРАТОР_ПРОФІЛЬ = "EMPIRICAL_COMPARATOR_PROFILE_NOT_ACCEPTED"

# ── R4 · стани ──────────────────────────────────────────────────────────────
ОСНОВА_ЕМПІРИЧНА = "EMPIRICAL_LOCAL_PEER_FRONTIER"
ОСНОВА_Q = "Q_CONDITIONAL_FRONTIER_FALLBACK"
ОСНОВА_НЕМАЄ = "NO_REFERENCE_BASIS"
Q_ЗГОДЕН = "Q_AGREES_WITH_EMPIRICAL_FRONTIER"
Q_ОСКАРЖУЄ = "Q_CHALLENGES_EMPIRICAL_FRONTIER"
Q_НЕДОСТУПНИЙ = "Q_CHALLENGER_NOT_AVAILABLE"
ТРАЄКТОРІЯ_ЗГОДНА = "TRAJECTORY_AGREES_WITH_EMPIRICAL_FRONTIER"
ТРАЄКТОРІЯ_НЕ_ЗГОДНА = "TRAJECTORY_DISAGREES_WITH_EMPIRICAL_FRONTIER"
ТРАЄКТОРІЯ_НЕВІДОМО = "TRAJECTORY_UNKNOWN"
КРОС_ПОКАЗАНО = "CROSS_SEASON_LOCAL_DEMONSTRATION_ESTABLISHED"
КРОС_НЕ_ПОКАЗАНО = "CROSS_SEASON_LOCAL_DEMONSTRATION_NOT_ESTABLISHED"
КРОС_НЕ_ЗАСТОСОВНО = "NOT_A_CROSS_SEASON_ROUTE"
# R4 §10. Автоматична перевірка джерела — це перевірка ДЖЕРЕЛА, і нічого
# більше. Агрономічною верифікацією вона не є й ніколи нею не була.
ДЖЕРЕЛО_ОК = ЕКСТРЕМУМ_ОК
ПЕРЕГЛЯД_ЧЕКАЄ = "SUBSTANTIVE_REVIEW_PENDING"
ПЕРЕГЛЯД_НЕ_ПОТРІБЕН = "SUBSTANTIVE_REVIEW_NOT_REQUIRED"

# Межа, за якою недобір позначається як ЕКСТРЕМАЛЬНИЙ. Це ДІАГНОСТИКА, а не
# обрізання: законний фізичний розрив не обрізається через те, що він великий.
ЕКСТРЕМАЛЬНИЙ_РОЗРИВ = 0.50


def _округлити(x, знаків=4):
    return None if x is None else round(float(x), знаків)


def знакові(факт_ц_га, еталон_ц_га):
    """Пʼять фізичних чисел однієї цілі. Знак зберігається завжди."""
    факт = т_га(факт_ц_га)
    еталон = т_га(еталон_ц_га)
    if факт is None or еталон is None:
        return {"actual_t_ha": _округлити(факт),
                "reference_t_ha": _округлити(еталон),
                "signed_deviation_t_ha": None, "shortfall_t_ha": None,
                "outperformance_t_ha": None}
    знакове = факт - еталон
    return {"actual_t_ha": _округлити(факт),
            "reference_t_ha": _округлити(еталон),
            "signed_deviation_t_ha": _округлити(знакове),
            "shortfall_t_ha": _округлити(max(еталон - факт, 0.0)),
            "outperformance_t_ha": _округлити(max(факт - еталон, 0.0))}


def _темпоральне_порушення(базовий):
    """Скільки разів набутий стан узяв участь, не маючи на це права.

    За побудовою `схожість.відстань_шарів` такого не допускає. Лічильник
    лишається: інваріант, що ніхто не перевіряє, перестає бути інваріантом.
    """
    порушень = 0
    for п in базовий.get("pool") or ():
        for шар, деталь in (п.get("layers") or {}).items():
            if (деталь.get("feature_class") == СХ.НАБУТИЙ_СТАН
                    and деталь.get("features_compared")
                    and деталь.get("temporal_state") == СХ.ПІЗНІШИЙ_КОНТЕКСТ):
                порушень += 1
    return порушень


def цілісність_рядка(контекст, ціль, потрібно):
    """§9 · автоматична перевірка цілісності факту за екстремального розриву.

    Великий розрив не відкидається через те, що він великий, і не
    обрізається. Але перш ніж він стане грошима, система зобовʼязана
    перевірити, чи це взагалі факт: чи є вихідний рядок, чи збігаються
    культура й сезон, чи додатний урожай, чи визнав його `Y0` завершеним і
    чи належить поле реєстру.

    Виправленого врожаю тут не вигадується. Не вдалося встановити цілісність —
    грошей немає, фізичне число лишається, людина може переглянути пізніше.
    """
    if not потрібно:
        return {"state": ЕКСТРЕМУМ_НЕ_ПОТРІБНО, "passed": True, "checks": {},
                "means_agronomic_verification": False,
                "substantive_review_state": ПЕРЕГЛЯД_НЕ_ПОТРІБЕН}
    номер = ціль.get("source_row")
    сирий = (контекст.сирі_рядки or {}).get(номер)
    статус = (контекст.статуси_за_рядком or {}).get(номер)
    ц_га = ціль.get("yield_c_ha")
    перевірки = {
        "source_row_exists": сирий is not None,
        "field_identity_in_registry": ціль["field"] in контекст.поля,
        "crop_identity_consistent": bool(
            сирий and сирий.get("культура") == ціль["crop"]),
        "season_identity_consistent": bool(
            сирий and сирий.get("рік") == ціль["season"]),
        "units_valid": bool(
            сирий and isinstance(сирий.get("врожайність_ц_га"), (int, float))
            and not isinstance(сирий.get("врожайність_ц_га"), bool)),
        "yield_positive": bool(ц_га is not None and ц_га > 0),
        "y0_factual_status_completed": статус == "COMPLETED",
    }
    пройшло = all(перевірки.values())
    return {
        "state": ЕКСТРЕМУМ_ОК if пройшло else ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО,
        "passed": пройшло,
        "checks": перевірки,
        "failed_checks": sorted(к for к, в in перевірки.items() if not в),
        "review_flag": ЕКСТРЕМУМ_ПЕРЕВІРКА,
        "corrected_yield_invented": False,
        # R4 §10. Назва говорить саме те, що перевірено: ДЖЕРЕЛО. Це не
        # агрономічна верифікація й не дозвіл рахувати гроші.
        "means_agronomic_verification": False,
        "substantive_review_state": ПЕРЕГЛЯД_ЧЕКАЄ,
    }


def грошова_придатність(стан):
    """§12 · одинадцять умов, кожна названа. Гривень тут не рахується.

    R4 переписує цей перелік, бо канонічне число більше не `q`, а показаний
    верх порівнянних полів того самого сезону. Разом із числом змінились і
    питання, які треба поставити перед тим, як фізичний недобір дозволено
    віддати грошовому шару.

    `стан` — плаский словник уже обчислених фактів рядка. Жодного нового
    числа ця функція не рахує: вона лише складає відмови й називає їх.
    """
    причини = []
    if not стан["empirical_reference_established"]:
        причини.append(ГРОШІ_БЕЗ_ФРОНТИРА)
    if not стан["sufficient_peers"]:
        причини.append(ГРОШІ_МАЛО_PEER)
    # R5 §7. Історичні гроші йдуть ЛИШЕ з показаного верху того самого
    # сезону. Запасний шлях лишається видимим числом зі своїм станом.
    if стан["reference_basis"] != ОСНОВА_ЕМПІРИЧНА:
        причини.append(ГРОШІ_ЗАПАСНИЙ_ШЛЯХ)
    if not стан["comparator_profile_accepted"]:
        причини.append(ГРОШІ_КОМПАРАТОР_ПРОФІЛЬ)
    if not стан["actual_below_empirical_low"]:
        причини.append(ГРОШІ_НЕ_НИЖЧЕ)
    if not стан["comparator_conclusion_survives_both"]:
        причини.append(ГРОШІ_КОМПАРАТОР)
    if стан["comparability_class"] == ФР.СЛАБКИЙ_КОНТЕКСТ:
        причини.append(ГРОШІ_СЛАБКИЙ_КОНТЕКСТ)
    if стан["q_reverses_money_conclusion"]:
        причини.append(ГРОШІ_Q_ЧЕЛЕНДЖЕР)
    if стан["unresolved_cross_season_dependence"]:
        причини.append(ГРОШІ_КРОС_НЕ_ПОКАЗАНО)
    if стан["material_challenger_conflict"]:
        причини.append(ГРОШІ_ЧЕЛЕНДЖЕР)
    # R5 §5. Застарілих воріт довіри тут БІЛЬШЕ НЕМАЄ. `support_confidence`
    # — описове зведення доказу, а не самостійний рубіж: його поріг
    # калібрувався до покриття шару R4 і міряє вже іншу величину. Підкручувати
    # його вниз, щоб повернути рядки, було б підгонкою; лишати як прихований
    # дубль — відмовою без названої причини. Усе, що він мав стерегти, уже
    # стережуть названі ворота: доказова опора, порівнянність, стабільність
    # складу компаратора, челенджери.
    if стан["extreme_gap_substantive_review_pending"]:
        причини.append(ГРОШІ_ПЕРЕГЛЯД)
    if стан["temporally_invalid_state_features_used"]:
        причини.append(ГРОШІ_ТЕМПОРАЛЬНО)
    # Умови, що пережили R1–R3 і лишаються чинними там, де вони чинні.
    if стан["reference_status"] != ВСТАНОВЛЕНО:
        причини.append(ГРОШІ_НЕ_КАНОН)
    if стан["reference_challenged_by_observed_result"]:
        причини.append(ГРОШІ_ОСКАРЖЕНО)
    # `q`-профіль судить калібрування `q`. На емпіричному маршруті канонічне
    # число з `q` не виходить, тому неприйнятий `q`-профіль його не
    # відмовляє — а маршрут, де канонічним числом є саме `q`, до історичних
    # грошей у R5 не допускається взагалі.
    if (стан["reference_basis"] == ОСНОВА_Q
            and not стан["q_profile_accepted"]):
        причини.append(ГРОШІ_ПРОФІЛЬ)
    if стан["source_integrity_not_established"]:
        причини.append(ГРОШІ_ЕКСТРЕМУМ)
    return {
        "reference_money_eligible": not причини,
        "money_ineligible_reasons": причини,
        "conditions_checked": [
            "canonical empirical reference established",
            "at least five qualifying same-season peer fields",
            "same-season empirical route only; fallback not admitted",
            "empirical comparator profile accepted",
            "actual below the empirical reference low",
            "comparator conclusion survives both reference-type constructions",
            "comparison is not WEAK_CONTEXT_ONLY",
            "no material q challenger reversal",
            "no unresolved cross-season dependence",
            "no material challenger conflict",
            "extreme-gap substantive review is not pending",
            "no temporally invalid acquired state was used",
        ],
        "additional_conditions_retained": [
            "reference status is ESTABLISHED",
            "reference not challenged by the observed result",
            "q profile accepted (q fallback route only)",
            "source integrity established where an extreme gap exists",
        ],
        # R5 §5. Мітка довіри ворітьми БІЛЬШЕ НЕ Є. Вона лишається описом.
        "support_confidence_is_a_money_gate": False,
        "support_confidence_role": "descriptive evidence summary only",
        "money_calculated_here": False,
        "currency_present": False,
    }


def поширити_q(контекст, кеш, ціль, профіль, тип_цілі, типи, центральний):
    """§5 · еталон цієї цілі під КОЖНИМ підтриманим рівнем `q`.

    Це НЕ довірчий інтервал і не конкурентні істини. Це невизначеність
    ВІДБОРУ МОДЕЛІ: дані не розрізняють кількох рівнів `q`, і цей факт
    поширюється на кожен окремий еталон замість того, щоб ховатись у
    довільному порозі на розкид.
    """
    значення, за_q = [], {}
    for набір in профіль.підтримані_набори:
        результат = Р.оцінити(контекст, кеш, ціль, набір, тип_цілі, типи)
        if not результат.get("canonical") or результат["reference_c_ha"] is None:
            за_q[str(набір.рівень_верху)] = None
            continue
        значення.append(результат["reference_c_ha"])
        за_q[str(набір.рівень_верху)] = round(результат["reference_c_ha"], 4)
    if центральний is not None:
        значення.append(центральний)
    if not значення:
        return None
    низ, верх = min(значення), max(значення)
    return {
        "name": НЕВИЗНАЧЕНІСТЬ_МАСШТАБУ,
        "kind": "model-selection / frontier-scale uncertainty",
        "is_statistical_confidence_interval": False,
        "supported_q_values": профіль.підтримані_q,
        "q_identification_state": профіль.стан_ідентифікації_q,
        "reference_by_q_c_ha": за_q,
        "reference_q_min_c_ha": round(низ, 4),
        "reference_q_max_c_ha": round(верх, 4),
        "reference_q_range_width_c_ha": round(верх - низ, 4),
        "profiles_evaluated": len(профіль.підтримані_набори),
        "profiles_with_canonical_reference": sum(
            1 for v in за_q.values() if v is not None),
    }


def типовий_компаратор(контекст, профіль):
    """Оголошений ПОЧАТКОВИЙ профіль компаратора, коли власного не передали.

    Це не калібрування й так не називається: `DO NOT INVENT CALIBRATION`
    (`DEC-031`). Він потрібен лише там, де запис будується поза повним
    проходом — у тестах і в діагностиці чутливості, — і його стан чесно
    каже, що системної рекомендації тут не було.
    """
    return КМ.Профіль(контекст.farm_id, профіль.crop,
                      Р.Параметри(**КМ.ДЕФОЛТ), контекст.знімок,
                      {"outcome": КМ.НЕ_РЕКОМЕНДОВАНО,
                       "profile_state": КМ.ПРИЙНЯТИЙ,
                       "declared_initial_default": True,
                       "system_recommendation_performed": False})


def емпіричний_фронтир(контекст, кеш, ціль, параметри, тип_цілі, типи,
                       повний=True):
    """R6 · strongest available SAME-SEASON empirical working level.

    Спершу використовується доказово кваліфікований peer-пул. Якщо він не
    дає трьох різних полів, система НЕ стрибає одразу в q / інший сезон:
    вона пробує same-season low-evidence pool і повертає його як
    ДІАГНОСТИЧНИЙ локальний робочий рівень. Це число видно, але воно не має
    права годувати historical money.
    """
    пул, опора, крок, _, доказ = Р.пул_локального_робочого_сезону(
        контекст, кеш, ціль, параметри, типи, тип_цілі,
        ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ, ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ)
    канон = ФР.побудова(пул, опора, крок, ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
    челенджер = None
    доказ2 = None
    if повний:
        тип2, типи2, _ = Р.типи_для_цілі(контекст, кеш, ціль, ТП.ПОПАРНИЙ)
        пул2, опора2, крок2, _, доказ2 = Р.пул_локального_робочого_сезону(
            контекст, кеш, ціль, параметри, типи2, тип2, ТП.ПОПАРНИЙ,
            ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ)
        челенджер = ФР.побудова(пул2, опора2, крок2, ТП.ПОПАРНИЙ)
    порівн = ФР.порівнянність(пул, опора, крок, Р.КРОКИ_СХОЖОСТІ,
                              тип_цілі, Р.КРОКИ_ТОГО_САМОГО_ТИПУ)
    зв = ФР.зведення(канон, челенджер, порівн, ціль["yield_c_ha"])
    зв["local_empirical_evidence_state"] = доказ
    зв["challenger_local_empirical_evidence_state"] = доказ2
    зв["canonical_empirical_evidence"] = (
        доказ == Р.ЛОКАЛЬНИЙ_КВАЛІФІКОВАНИЙ)
    зв["diagnostic_same_season_empirical"] = (
        доказ == Р.ЛОКАЛЬНИЙ_ДІАГНОСТИЧНИЙ)
    return зв, пул, опора, крок, доказ


def траєкторія_поля(контекст, кеш, ціль, базовий, центр_ц_га):
    """§8 · власна траєкторія як КОНТЕКСТ, звірена з емпіричним фронтиром."""
    власна = базовий.get("own_history") or {}
    відношення = власна.get("own_ratio")
    стан = ТРАЄКТОРІЯ_НЕВІДОМО
    if відношення is not None and центр_ц_га:
        рівень = Р.рівень_сезону(контекст, кеш, ціль["crop"], ціль["season"],
                                 ціль["field"])
        if рівень:
            очікуване = рівень * відношення
            # Згода — не збіг чисел, а збіг СПРЯМУВАННЯ: чи лежить власна
            # траєкторія поля нижче показаного верху порівнянних полів.
            стан = (ТРАЄКТОРІЯ_ЗГОДНА if очікуване <= центр_ц_га
                    else ТРАЄКТОРІЯ_НЕ_ЗГОДНА)
    return {
        "role": Р.ТРАЄКТОРІЯ,
        "prior_same_crop_seasons": власна.get("seasons_used") or [],
        "own_history_support": власна.get("own_history_support", 0),
        "relative_farm_crop_season_position": відношення,
        "trajectory_support": власна.get("own_history_weight", 0.0),
        "trajectory_agrees_with_empirical_frontier": стан,
        "applied_to_canonical_reference": False,
        "permanent_ceiling": False,
        "diagnostic_only_legacy_adjustment_factor":
            власна.get("adjustment_factor"),
    }


def локальна_демонстрація(контекст, кеш, ціль, базовий, еталон_ц_га, основа):
    """§9 · чи має міжсезонне приведення локальну демонстрацію цього сезону.

    Приведення до рівня сезону саме собою НЕ доводить, що конкретне поле
    могло стільки дати саме цього року. Тому приведене число звіряється з
    тим, що господарство того сезону за цією культурою взагалі ПОКАЗАЛО.
    Число вище показаного верху не обрізається — воно лишається видимим
    челенджером і втрачає право на гроші.
    """
    if базовий.get("fallback_step") != Р.КРОК_КРОС_СЕЗОН:
        return {"state": КРОС_НЕ_ЗАСТОСОВНО, "unresolved": False}
    широкий = Р.широкий_верх_сезону(контекст, кеш, ціль["crop"],
                                    ціль["season"], ціль["field"])
    якщо_вище = bool(широкий and еталон_ц_га is not None
                     and еталон_ц_га > широкий["observed_max_c_ha"])
    return {
        "state": КРОС_НЕ_ПОКАЗАНО if (якщо_вище or not широкий)
                 else КРОС_ПОКАЗАНО,
        "unresolved": якщо_вище or not широкий,
        "conditioned_reference_t_ha": _округлити(т_га(еталон_ц_га)),
        "broad_target_season_observed_max_t_ha": (
            _округлити(т_га(широкий["observed_max_c_ha"])) if широкий else None),
        "broad_target_season_top3_center_t_ha": (
            _округлити(т_га(широкий["top3_center_c_ha"]))
            if широкий and широкий["top3_center_c_ha"] is not None else None),
        "fields_observed": (широкий or {}).get("fields_observed", 0),
        # Виправлення мовчки не буває: число не обрізається до максимуму.
        "capped_to_target_season_maximum": False,
        # Поле-специфічного виправдання перевищення цей крок НЕ будує:
        # жодне джерело такого доказу в цьому PR не ухвалене, і вигадувати
        # його тут означало б підняти планку поля його ж минулим.
        "field_specific_justification": "NOT_ESTABLISHED_IN_THIS_PR",
        "reference_basis": основа,
    }


def запис(контекст, кеш, ціль, профіль, повний=True, компаратор=None):
    """Один запис `ПОЛЕ × КУЛЬТУРА × ЗАВЕРШЕНИЙ СЕЗОН` із станом вжитку.

    R4 змінює ОСНОВУ канонічного числа. Первинним стає показаний верх
    порівнянних полів того самого сезону (`EMPIRICAL_LOCAL_PEER_FRONTIER`);
    `q` лишається челенджером і fallback-ом там, де показаного верху
    бракує. Усі машинерії R1–R3 — доказова опора, темпоральна валідність,
    підтримані `q`, смуга, челенджери — лишаються на місці.
    """
    параметри = профіль.параметри
    # R5 §1. Склад порівняння обирає ВЛАСНИЙ профіль компаратора. Жодна
    # метрика `q` на нього не впливає — ані прямо, ані через параметри пулу.
    компаратор = компаратор or типовий_компаратор(контекст, профіль)
    пара_компаратора = компаратор.параметри
    тип_цілі, типи, обʼєкт_типу = Р.типи_для_цілі(контекст, кеш, ціль)
    базовий = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи)

    # ── R4 §5 · емпіричний фронтир на параметрах КОМПАРАТОРА ──────────────
    емп, пул_емп, опора_емп, крок_емп, емп_доказ = емпіричний_фронтир(
        контекст, кеш, ціль, пара_компаратора, тип_цілі, типи, повний)
    емп_встановлено = емп["state"] == ФР.ВСТАНОВЛЕНО
    емп_канонічний = bool(
        емп_встановлено
        and емп_доказ == Р.ЛОКАЛЬНИЙ_КВАЛІФІКОВАНИЙ
        and компаратор.канонічний_дозволено)
    # §9. Сира наявність доказу цього сезону — окремо від воріт. Вона й
    # відповідає на питання, чи відмова йде від даних, чи від реалізації.
    всесвіт = Р.всесвіт_сезону(контекст, кеш, ціль)
    чому_без_локального = Р.причина_без_локального(
        всесвіт, пул_емп, емп_доказ if емп_встановлено else None)

    # ── основа робочого числа ─────────────────────────────────────────────
    # Будь-який same-season empirical верх має пріоритет як робоче число.
    # Лише доказово кваліфікований варіант стає канонічним / money-eligible;
    # low-evidence варіант лишається діагностичним, але не зникає за q fallback.
    if емп_встановлено:
        основа = ОСНОВА_ЕМПІРИЧНА
        еталон_ц = емп["central_c_ha"]
        крок_ = крок_емп
        опора = опора_емп
        сумісний = True
    elif базовий["established"]:
        основа = ОСНОВА_Q
        еталон_ц = базовий["reference_c_ha"]
        крок_ = базовий["fallback_step"]
        опора = базовий["support"]
        сумісний = базовий["target_season_compatible"]
    else:
        основа = ОСНОВА_НЕМАЄ
        еталон_ц = None
        крок_ = базовий["fallback_step"]
        опора = базовий["support"] or Р.зведена_опора([])
        сумісний = False

    # ── §6 · емпіричний діапазон порівняння ───────────────────────────────
    межі = емп.get("empirical_range")
    факт_ц = ціль["yield_c_ha"]
    низ_ц = межі["low_c_ha"] if межі else None
    верх_ц = межі["high_c_ha"] if межі else None

    # ── челенджери, довіра, перевірка результатом ─────────────────────────
    челенджери = ([ч(контекст, ціль, параметри) for ч in Р.ЧЕЛЕНДЖЕРИ]
                  if повний else [])
    розбіжність = Р.розбіжність_челенджерів(еталон_ц, челенджери)
    складові = (Р.смуга_стійкості(контекст, кеш, ціль, параметри, базовий,
                                  тип_цілі, типи)
                if повний and базовий["established"] else {})
    смуга_ц = (Р.смуга_числом(складові, базовий["reference_c_ha"])
               if складові else None)
    # Смуга, якою перевіряється еталон спостереженим результатом. На
    # емпіричному маршруті це сам емпіричний діапазон: іншої невизначеності
    # в показаного верху немає, і вигадувати її не можна.
    смуга_перевірки = ({"high_c_ha": верх_ц} if (емп_встановлено
                                                 and верх_ц is not None)
                       else смуга_ц)
    перевірка = Р.перевірка_результатом(факт_ц, еталон_ц, смуга_перевірки)
    база_довіри = ({"established": True, "canonical": емп_канонічний,
                    "fallback_depth": Р.ГЛИБИНА.get(крок_, 4),
                    "support": опора, "target_field_type": тип_цілі}
                   if емп_встановлено else базовий)
    довіра_мітка = Р.довіра(база_довіри, параметри, розбіжність, перевірка)

    смуга = None
    if смуга_ц:
        смуга = {"central_t_ha": _округлити(т_га(смуга_ц["central_c_ha"])),
                 "half_width_t_ha": _округлити(т_га(смуга_ц["half_width_c_ha"])),
                 "low_t_ha": _округлити(т_га(смуга_ц["low_c_ha"])),
                 "high_t_ha": _округлити(т_га(смуга_ц["high_c_ha"])),
                 "aggregation": смуга_ц["aggregation"],
                 "is_statistical_confidence_interval": False,
                 "name": смуга_ц["name"],
                 "components_c_ha": складові}
    набутий = (Р.вплив_набутого(контекст, кеш, ціль, параметри, базовий,
                                тип_цілі, типи) if повний else None)
    провенанс_емпіричний = (Р.провенанс_пулу({"pool": пул_емп})
                            if пул_емп else None)

    # ── §7 · `q` як челенджер ─────────────────────────────────────────────
    невизначеність = (поширити_q(контекст, кеш, ціль, профіль, тип_цілі, типи,
                                 базовий["reference_c_ha"])
                      if базовий["established"] else None)
    q_ц = базовий["reference_c_ha"] if базовий["established"] else None
    q_низ = (невизначеність["reference_q_min_c_ha"] if невизначеність
             else q_ц)
    q_висновок = (факт_ц < q_низ) if (q_низ is not None) else None
    емп_висновок = (факт_ц < низ_ц) if низ_ц is not None else None
    # Суттєвість вимірюється ВИСНОВКОМ, а не косметичним відсотком: `q`
    # оскаржує фронтир тоді, коли під ним грошове твердження іншe.
    q_перевертає = bool(емп_встановлено and q_висновок is not None
                        and емп_висновок is not None
                        and q_висновок != емп_висновок)
    q_челенджер = {
        "state": (Q_НЕДОСТУПНИЙ if q_ц is None else
                  Q_ОСКАРЖУЄ if q_перевертає else Q_ЗГОДЕН),
        "q_challenger_reference_t_ha": _округлити(т_га(q_ц)),
        "q_supported_range_t_ha": (
            {"low_t_ha": _округлити(т_га(невизначеність["reference_q_min_c_ha"])),
             "high_t_ha": _округлити(т_га(невизначеність["reference_q_max_c_ha"])),
             "supported_q_values": невизначеність["supported_q_values"],
             "q_identification_state": невизначеність["q_identification_state"],
             "is_statistical_confidence_interval": False}
            if невизначеність else None),
        "q_disagreement_with_empirical_t_ha": (
            _округлити(т_га(q_ц - еталон_ц))
            if (q_ц is not None and еталон_ц is not None) else None),
        "q_relative_disagreement": (
            round((q_ц - еталон_ц) / еталон_ц, 4)
            if (q_ц is not None and еталон_ц) else None),
        "money_conclusion_under_q": q_висновок,
        "money_conclusion_under_empirical": емп_висновок,
        "reverses_money_conclusion": q_перевертає,
        "averaged_into_canonical": False,
        "upper_level_q": параметри.рівень_верху,
    }

    # ── §9 · локальна демонстрація міжсезонного приведення ────────────────
    демонстрація = локальна_демонстрація(контекст, кеш, ціль, базовий,
                                         еталон_ц, основа)
    # Широкий показаний контекст сезону лишається видимим ЗАВЖДИ, а не лише
    # на міжсезонному маршруті: без нього не видно, чи порожній
    # кваліфікований пул означає слабкий сезон, чи лише вузькі ворота.
    широкий = Р.широкий_верх_сезону(контекст, кеш, ціль["crop"],
                                    ціль["season"], ціль["field"])

    # ── стан вжитку ───────────────────────────────────────────────────────
    якщо_канон_q = базовий["canonical"] and профіль.канонічний_дозволено
    if еталон_ц is None:
        статус = НЕ_ВСТАНОВЛЕНО
        чому_не_канон = базовий["reason"] or ФР.НЕМАЄ_ПУЛУ
    elif емп_встановлено and емп_канонічний:
        статус = ВСТАНОВЛЕНО
        чому_не_канон = None
    elif емп_встановлено:
        статус = ДІАГНОСТИЧНИЙ
        чому_не_канон = (
            Р.КРОК_НИЗЬКИЙ_ДОКАЗ
            if емп_доказ == Р.ЛОКАЛЬНИЙ_ДІАГНОСТИЧНИЙ
            else ГРОШІ_КОМПАРАТОР_ПРОФІЛЬ)
    elif якщо_канон_q and not демонстрація["unresolved"]:
        статус = ВСТАНОВЛЕНО
        чому_не_канон = None
    else:
        статус = ДІАГНОСТИЧНИЙ
        чому_не_канон = (КРОС_НЕ_ПОКАЗАНО if демонстрація["unresolved"]
                         else ПФ.НЕ_ПРИЙНЯТИЙ
                         if not профіль.канонічний_дозволено
                         else емп["state"] if емп["state"] != ФР.ВСТАНОВЛЕНО
                         else базовий["fallback_step"])

    фізика = знакові(факт_ц, еталон_ц)
    частка_недобору = None
    if фізика["shortfall_t_ha"] and фізика["reference_t_ha"]:
        частка_недобору = round(фізика["shortfall_t_ha"]
                                / фізика["reference_t_ha"], 4)
    екстремальний = bool(частка_недобору
                         and частка_недобору >= ЕКСТРЕМАЛЬНИЙ_РОЗРИВ)
    цілість = цілісність_рядка(контекст, ціль, екстремальний)

    # ── §6 · робастний фізичний недобір ───────────────────────────────────
    недобір_низ = (max(низ_ц - факт_ц, 0.0) if низ_ц is not None else None)
    недобір_верх = (max(верх_ц - факт_ц, 0.0) if верх_ц is not None else None)
    склад = емп["comparator_membership"]
    переживає = склад.get("conclusion_survives_both_constructions")
    робастно = bool(емп_встановлено and недобір_низ and недобір_низ > 0
                    and переживає)
    стан_недобору = (
        НЕДОБІР_БЕЗ_ЕТАЛОНА if статус != ВСТАНОВЛЕНО
        else БЕЗ_НЕДОБОРУ if not (фізика["shortfall_t_ha"] or 0)
        else РОБАСТНИЙ_НЕДОБІР if робастно
        else НЕ_РОБАСТНИЙ_НЕДОБІР)

    # ── §12 · ворота до грошей ────────────────────────────────────────────
    темпоральне = _темпоральне_порушення(базовий)
    стан_грошей = {
        "reference_status": статус,
        "reference_basis": основа,
        "empirical_reference_established": емп_канонічний,
        "sufficient_peers": bool(емп["sufficient_peers_for_money"]),
        "comparator_profile_accepted": компаратор.канонічний_дозволено,
        "q_profile_accepted": профіль.канонічний_дозволено,
        "actual_below_empirical_low": bool(емп_висновок),
        "comparator_conclusion_survives_both": bool(переживає),
        "comparability_class": емп["comparability"]["comparability_class"],
        "q_reverses_money_conclusion": q_перевертає,
        "unresolved_cross_season_dependence": демонстрація["unresolved"],
        "material_challenger_conflict": bool(
            (розбіжність or {}).get("materially_disagree")),
        "support_confidence": довіра_мітка,
        "extreme_gap_substantive_review_pending": екстремальний,
        "temporally_invalid_state_features_used": темпоральне,
        "reference_challenged_by_observed_result": bool(
            (перевірка or {}).get("challenged")),
        "source_integrity_not_established": bool(
            цілість.get("passed") is False),
    }
    гроші = грошова_придатність(стан_грошей)

    траєкторія = траєкторія_поля(контекст, кеш, ціль, базовий, еталон_ц)
    канон_побудова = емп["canonical_construction"]

    return {
        "schema": СХЕМА,
        "grain": ЗЕРНО,
        "farm_id": контекст.farm_id,
        "canonical_field_id": ціль["field"],
        "crop": ціль["crop"],
        "season": ціль["season"],
        "source_row": ціль.get("source_row"),
        "area_ha": ціль.get("area_ha"),
        "area_role": "registry_accounting_area_ha",
        "reference_status": статус,
        "reference_basis": основа,
        "reference_class": (ФР.КАНОНІЧНИЙ_КЛАС if емп_встановлено
                            else Р.КАНОНІЧНИЙ_КЛАС),
        "not_canonical_reason": чому_не_канон,
        "reference_not_established_reason": базовий["reason"],
        **фізика,
        "canonical_reference_t_ha": (фізика["reference_t_ha"]
                                     if статус == ВСТАНОВЛЕНО else None),
        **гроші,
        "money_gate_state": стан_грошей,
        "price_is_a_gate": False,
        "is_pre_season_forecast": False,
        "retrospective_completed_season_fact": True,
        # ── R4 · емпіричний фронтир ───────────────────────────────────────
        "empirical_frontier": емп,
        "empirical_frontier_state": емп["state"],
        "local_empirical_evidence_state": емп_доказ,
        "diagnostic_same_season_empirical":
            емп.get("diagnostic_same_season_empirical", False),
        "same_season_empirical_working_level": емп_встановлено,
        "same_season_universe": всесвіт,
        "no_local_empirical_reason": чому_без_локального,
        "comparator_construction": ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ,
        "comparator_membership_state": склад["state"],
        "comparability_class": емп["comparability"]["comparability_class"],
        "qualifying_peer_fields": емп["qualifying_peer_fields"],
        "demonstrated_peer_upper_group_t_ha": {
            "top3_center_t_ha": _округлити(т_га(канон_побудова.get(ФР.ТОП3))),
            "top5_center_t_ha": _округлити(т_га(канон_побудова.get(ФР.ТОП5))),
            "leave_max_top3_center_t_ha": _округлити(
                т_га(канон_побудова.get(ФР.БЕЗ_МАКСИМУМУ))),
            "observed_peer_max_t_ha": _округлити(
                т_га(канон_побудова.get(ФР.МАКСИМУМ))),
            "single_maximum_is_canonical": False,
        },
        "empirical_reference_low_t_ha": (_округлити(т_га(низ_ц))
                                         if низ_ц is not None else None),
        "empirical_reference_high_t_ha": (_округлити(т_га(верх_ц))
                                          if верх_ц is not None else None),
        "empirical_comparison_range": межі,
        "broad_target_season_context_t_ha": (
            {"observed_max_t_ha": _округлити(т_га(широкий["observed_max_c_ha"])),
             "top3_center_t_ha": (_округлити(т_га(широкий["top3_center_c_ha"]))
                                  if широкий["top3_center_c_ha"] is not None
                                  else None),
             "fields_observed": широкий["fields_observed"],
             "role": "broad same-crop same-season farm context; "
                     "NOT a comparator and NOT the canonical reference"}
            if широкий else None),
        # ── §7 · `q` челенджер ────────────────────────────────────────────
        "q_challenger": q_челенджер,
        "q_challenger_state": q_челенджер["state"],
        "reference_scale_uncertainty": невизначеність,
        # ── §8 · траєкторія ───────────────────────────────────────────────
        "field_trajectory": траєкторія,
        "own_history": базовий["own_history"],
        "own_history_multiplies_reference": False,
        # ── §9 · локальна демонстрація ────────────────────────────────────
        "cross_season_local_demonstration": демонстрація,
        "field_type_for_reference": тип_цілі,
        "field_type_state": базовий["field_type_state"],
        "field_type_detail": (обʼєкт_типу.як_словник() if обʼєкт_типу
                              else None),
        "origin": базовий["origin"],
        "fallback_step": крок_,
        "fallback_depth": Р.ГЛИБИНА.get(крок_, Р.ГЛИБИНА[Р.НЕ_ВСТАНОВЛЕНО]),
        "target_season_compatible": сумісний,
        "season_conditioning": базовий["season_conditioning"],
        "raw_cross_season_pooling": False,
        "raw_peer_count": опора["raw_peer_count"],
        "weight_effective_count": опора["weight_effective_count"],
        "similarity_evidence_mass": опора["similarity_evidence_mass"],
        "evidence_adjusted_effective_support":
            опора["evidence_adjusted_effective_support"],
        "structural_evidence_mass": опора["structural_evidence_mass"],
        "mean_similarity_support": опора["mean_similarity_support"],
        "peer_frontier_t_ha": _округлити(т_га(еталон_ц)),
        "upper_estimator": (ФР.КАНОНІЧНИЙ_ЦЕНТР if емп_встановлено
                            else параметри.estimator),
        "upper_level_q": параметри.рівень_верху,
        "upper_level": параметри.рівень_верху,
        "upper_level_is_global_constant": False,
        "shortfall_share_of_reference": частка_недобору,
        "extreme_gap": екстремальний,
        "extreme_gap_threshold": ЕКСТРЕМАЛЬНИЙ_РОЗРИВ,
        "extreme_gap_review_required": екстремальний,
        "extreme_gap_data_check": цілість["state"],
        "extreme_gap_data_check_detail": цілість,
        "extreme_gap_substantive_review_state": цілість.get(
            "substantive_review_state"),
        "source_integrity_means_agronomic_verification": False,
        "physical_gap_capped": False,
        "reference_central_t_ha": фізика["reference_t_ha"],
        # §6 · три числа недобору. Низ і верх беруться з ЕМПІРИЧНОГО
        # діапазону, а не з довірчого інтервалу, якого тут немає.
        "physical_shortfall_central_t_ha": фізика["shortfall_t_ha"],
        "physical_shortfall_low_t_ha": (_округлити(т_га(недобір_низ))
                                        if недобір_низ is not None else None),
        "physical_shortfall_high_t_ha": (_округлити(т_га(недобір_верх))
                                         if недобір_верх is not None else None),
        "robust_shortfall_state": стан_недобору,
        "robust_shortfall_established": робастно,
        "shortfall_money_ready": bool(гроші["reference_money_eligible"]
                                      and робастно
                                      and (фізика["shortfall_t_ha"] or 0) > 0),
        "upper_at_observed_peer_maximum": bool(
            емп_встановлено
            and канон_побудова.get(ФР.МАКСИМУМ) is not None
            and еталон_ц is not None
            and abs(еталон_ц - канон_побудова[ФР.МАКСИМУМ]) < 1e-9),
        "raw_maximum_estimator": False,
        "universal_fixed_quantile": False,
        "legacy_80_percent_applied": False,
        "similarity_provenance": Р.провенанс_пулу(базовий),
        "temporally_invalid_state_features_used": темпоральне,
        "p_k_mg_s_influence": набутий,
        "challengers": челенджери,
        "challenger_disagreement": розбіжність,
        "reference_stability_band": смуга,
        "reference_fit": перевірка,
        "reference_fit_state": перевірка["state"],
        "support_confidence": довіра_мітка,
        "support_confidence_is_a_money_gate": False,
        "target_field_excluded_from_own_peers": True,
        "other_fields_same_season_allowed": True,
        "target_observation_excluded_from_own_type": True,
        "peer_result_excluded_from_own_comparator_type": True,
        # ── R5 §4 · ДВА профілі, кожен названий окремо ────────────────────
        **компаратор.ідентичність(),
        "empirical_comparator_provenance": провенанс_емпіричний,
        **профіль.ідентичність(),
        "q_challenger_profile_id": профіль.reference_profile_id,
        "q_challenger_profile_version": профіль.reference_profile_version,
        "q_challenger_profile_state": профіль.profile_state,
        "profile_state": профіль.profile_state,
        "empirical_peers_selected_by_q": False,
        "fallback_shortfall_money_ready": False,
    }


def багаторічне(записи):
    """Описові атрибути багаторічної картини поля. Без синтетичного резерву.

    Беруться ЛИШЕ канонічні сезонні записи: діагностичне число багаторічної
    картини не описує.
    """
    за_полем = {}
    for з in записи:
        за_полем.setdefault(з["canonical_field_id"], []).append(з)
    вихід = {}
    for поле, рядки in за_полем.items():
        рядки = sorted(рядки, key=lambda з: (з["season"], з["crop"]))
        встановлені = [з for з in рядки
                       if з["reference_status"] == ВСТАНОВЛЕНО
                       and з["signed_deviation_t_ha"] is not None]
        if not встановлені:
            вихід[поле] = {
                "seasons_recorded": len(рядки), "seasons_established": 0,
                "seasons_diagnostic_only": sum(
                    1 for з in рядки
                    if з["reference_status"] == ДІАГНОСТИЧНИЙ),
                "state": НЕ_ВСТАНОВЛЕНО,
                "synthetic_multi_year_reserve_t_ha": None,
                "note": "сезонні записи первинні; описові атрибути потребують "
                        "щонайменше одного канонічного еталона"}
            continue
        знаки = [з["signed_deviation_t_ha"] for з in встановлені]
        недобори = sum(1 for x in знаки if x < 0)
        перевищення = sum(1 for x in знаки if x > 0)
        # Напрям — не середнє. Він називає, чого більше, і скільки разів.
        напрям = ("PREDOMINANTLY_SHORTFALL" if недобори > перевищення else
                  "PREDOMINANTLY_OUTPERFORMANCE" if перевищення > недобори
                  else "MIXED")
        роки = [з["season"] for з in встановлені]
        тренд = None
        if len(встановлені) >= 3:
            # Нахил Тейла–Сена: медіана попарних нахилів. Один провальний
            # сезон його не перекидає.
            нахили = [(знаки[j] - знаки[і]) / (роки[j] - роки[і])
                      for і in range(len(роки)) for j in range(і + 1, len(роки))
                      if роки[j] != роки[і]]
            тренд = round(st.median(нахили), 4) if нахили else None
        вихід[поле] = {
            "seasons_recorded": len(рядки),
            "seasons_established": len(встановлені),
            "seasons_diagnostic_only": sum(
                1 for з in рядки if з["reference_status"] == ДІАГНОСТИЧНИЙ),
            "shortfall_frequency": round(недобори / len(встановлені), 4),
            "outperformance_frequency": round(перевищення / len(встановлені), 4),
            "persistent_shortfall": недобори == len(встановлені),
            "persistent_outperformance": перевищення == len(встановлені),
            "direction": напрям,
            "trend_t_ha_per_season": тренд,
            "stability_sd_t_ha": (round(st.pstdev(знаки), 4)
                                  if len(знаки) >= 2 else None),
            "median_signed_deviation_t_ha": round(st.median(знаки), 4),
            "state": "DESCRIPTIVE_ONLY",
            "synthetic_multi_year_reserve_t_ha": None,
            "replaces_season_level_truth": False,
        }
    return вихід


def шов_карти(записи):
    """Один структурований шов метрик поля. Карта споживає ЦЕ, не свій розрахунок."""
    вихід = []
    для_метрик = {
        "actual_yield": ("actual_t_ha", "measured completed result"),
        "attainable_reference": ("reference_t_ha", Р.КАНОНІЧНИЙ_КЛАС),
        "signed_deviation": ("signed_deviation_t_ha", "actual − reference"),
        "shortfall": ("shortfall_t_ha", "max(reference − actual, 0)"),
        "outperformance": ("outperformance_t_ha", "max(actual − reference, 0)"),
    }
    for з in записи:
        for метрика in МЕТРИКИ:
            ключ, зміст = для_метрик[метрика]
            значення = з.get(ключ)
            if метрика == "actual_yield":
                статус = ВСТАНОВЛЕНО if значення is not None else НЕМАЄ_ДАНИХ
            elif значення is None:
                статус = з["reference_status"]
            else:
                статус = з["reference_status"]
            вихід.append({
                "farm_id": з["farm_id"],
                "canonical_field_id": з["canonical_field_id"],
                "crop": з["crop"],
                "season": з["season"],
                "metric_id": метрика,
                "value": значення,
                "unit": ОДИНИЦЯ,
                "sign": (None if значення is None else
                         "+" if значення > 0 else "-" if значення < 0 else "0"),
                "status": статус,
                "origin": з["origin"],
                "meaning": зміст,
                "money_eligible": (з["reference_money_eligible"]
                                   if метрика != "actual_yield" else None),
                "support": {
                    "raw_peer_count": з["raw_peer_count"],
                    "weight_effective_count": з["weight_effective_count"],
                    "evidence_adjusted_effective_support":
                        з["evidence_adjusted_effective_support"],
                    "similarity_evidence_mass": з["similarity_evidence_mass"],
                    "similarity_support": з["mean_similarity_support"],
                    "fallback_step": з["fallback_step"],
                    "target_season_compatible": з["target_season_compatible"],
                    "confidence": з["support_confidence"],
                    "reference_fit_state": з["reference_fit_state"],
                    "upper_level_q": з["upper_level_q"],
                },
                "reference_profile_id": з["reference_profile_id"],
                "reference_profile_version": з["reference_profile_version"],
                "reference_method_version": з["reference_method_version"],
                "profile_state": з["profile_state"],
                "data_snapshot_id": з["data_snapshot_id"],
                "calculated_at": з["calculated_at"],
                "zero_substituted_for_unknown": False,
            })
    return вихід


def payload_03(записи, багаторічні, поля):
    """Payload польового досьє екрана 03, ключований канонічним ідентифікатором.

    Вкладка «Результат і практика» бере звідси: сезон, культуру, факт, еталон,
    знакове відхилення, недобір, перевищення, СТАН ВЖИТКУ, опору, стан
    перевірки результатом, грошову придатність і версію профілю.

    Композиції екрана цей шов не міняє: він дає числа й їхній стан, а не верстку.
    """
    за_полем = {}
    for з in записи:
        за_полем.setdefault(з["canonical_field_id"], []).append(з)
    вихід = {}
    for ключ, поле in поля.items():
        рядки = sorted(за_полем.get(ключ, []),
                       key=lambda з: (з["season"], з["crop"]))
        вихід[ключ] = {
            "canonical_field_id": ключ,
            "display_name": поле.display_name,
            "geometry_state": поле.geometry_state,
            "seasons": [{
                "season": з["season"],
                "crop": з["crop"],
                "actual_t_ha": з["actual_t_ha"],
                "reference_t_ha": з["reference_t_ha"],
                "canonical_reference_t_ha": з["canonical_reference_t_ha"],
                "signed_deviation_t_ha": з["signed_deviation_t_ha"],
                "shortfall_t_ha": з["shortfall_t_ha"],
                "outperformance_t_ha": з["outperformance_t_ha"],
                "reference_status": з["reference_status"],
                "not_canonical_reason": з["not_canonical_reason"],
                "reference_not_established_reason":
                    з["reference_not_established_reason"],
                "reference_fit_state": з["reference_fit_state"],
                "reference_money_eligible": з["reference_money_eligible"],
                "money_ineligible_reasons": з["money_ineligible_reasons"],
                "support_confidence": з["support_confidence"],
                "upper_level_q": з["upper_level_q"],
                # ── R4 · показаний верх, робоча планка, діапазон ──────────
                "reference_basis": з["reference_basis"],
                "reference_central_t_ha": з["reference_central_t_ha"],
                "demonstrated_peer_upper_group_t_ha":
                    з["demonstrated_peer_upper_group_t_ha"],
                "qualifying_peer_fields": з["qualifying_peer_fields"],
                "empirical_reference_low_t_ha": з["empirical_reference_low_t_ha"],
                "empirical_reference_high_t_ha":
                    з["empirical_reference_high_t_ha"],
                "empirical_frontier_state": з["empirical_frontier_state"],
                "local_empirical_evidence_state":
                    з["local_empirical_evidence_state"],
                "diagnostic_same_season_empirical":
                    з["diagnostic_same_season_empirical"],
                "same_season_universe": з["same_season_universe"],
                "no_local_empirical_reason": з["no_local_empirical_reason"],
                "comparator_membership_state": з["comparator_membership_state"],
                "comparability_class": з["comparability_class"],
                "physical_shortfall_central_t_ha":
                    з["physical_shortfall_central_t_ha"],
                "physical_shortfall_low_t_ha": з["physical_shortfall_low_t_ha"],
                "physical_shortfall_high_t_ha": з["physical_shortfall_high_t_ha"],
                "robust_shortfall_state": з["robust_shortfall_state"],
                "shortfall_money_ready": з["shortfall_money_ready"],
                "extreme_gap_review_required": з["extreme_gap_review_required"],
                "extreme_gap_data_check": з["extreme_gap_data_check"],
                "empirical_range_is_confidence_interval": False,
                # `q` живе в доказах, не в головному поясненні (§13).
                "q_challenger": з["q_challenger"],
                "field_trajectory": з["field_trajectory"],
                "cross_season_local_demonstration":
                    з["cross_season_local_demonstration"],
                "shortfall_share_of_reference": з["shortfall_share_of_reference"],
                "extreme_gap": з["extreme_gap"],
                "evidence_adjusted_effective_support":
                    з["evidence_adjusted_effective_support"],
                "weight_effective_count": з["weight_effective_count"],
                "raw_peer_count": з["raw_peer_count"],
                "fallback_step": з["fallback_step"],
                "target_season_compatible": з["target_season_compatible"],
                "origin": з["origin"],
                "field_type_for_reference": з["field_type_for_reference"],
                "field_type_state": з["field_type_state"],
                "stability_band": (
                    {"low_t_ha": (з["reference_stability_band"] or {}).get("low_t_ha"),
                     "high_t_ha": (з["reference_stability_band"] or {}).get("high_t_ha"),
                     "is_statistical_confidence_interval": False}
                    if з.get("reference_stability_band") else None),
                "reference_profile_id": з["reference_profile_id"],
                "reference_profile_version": з["reference_profile_version"],
                "reference_method_version": з["reference_method_version"],
                "profile_status": з["status"],
                "profile_state": з["profile_state"],
                "data_snapshot_id": з["data_snapshot_id"],
            } for з in рядки],
            "multi_season": багаторічні.get(ключ) or {
                "seasons_recorded": 0, "seasons_established": 0,
                "state": НЕМАЄ_ДАНИХ,
                "synthetic_multi_year_reserve_t_ha": None},
        }
    return вихід


def артефакт(контекст, профілі, записи, поля):
    """Повний артефакт для конвеєра: payload 03, шов карти і самоопис методу."""
    багаторічні = багаторічне(записи)
    return {
        "схема": СХЕМА,
        "метод": "LOCAL PEER FRONTIER · REALISTIC MODELED UPPER",
        "версія_пакета": ВЕРСІЯ_ПАКЕТА,
        "зерно": ЗЕРНО,
        "farm_id": контекст.farm_id,
        "data_snapshot_id": контекст.знімок,
        "одиниця": ОДИНИЦЯ,
        "перерахунок": "1 t/ha = 10 ц/га",
        "гроші": False,
        "причини": False,
        "прогноз_до_збирання": False,
        "стани_вжитку": list(СТАНИ_ВЖИТКУ),
        # R5 §9. Канонічним первинним estimator-ом є ПОКАЗАНИЙ ВЕРХ.
        # `q` лишається челенджером, і артефакт мусить казати саме це.
        "канонічний_estimator": ФР.КАНОНІЧНИЙ_ЦЕНТР,
        "canonical_primary_estimator": {
            "method": ФР.ВЕРСІЯ_МЕТОДУ,
            "reference_class": ФР.КАНОНІЧНИЙ_КЛАС,
            "central": "median of the top 3 qualifying same-season peer fields",
            "single_maximum_is_canonical": False,
        },
        "q_role": "challenger / diagnostic / fallback only",
        "q_challenger_estimator": Р.КАНОНІЧНИЙ_ESTIMATOR,
        "рівень_верху_глобальна_константа": False,
        "профілі": {культура: п.як_словник()
                    for культура, п in sorted(профілі.items())},
        "схожість": СХ.специфікація(),
        "поля": payload_03(записи, багаторічні, поля),
        "map_ready": шов_карти(записи),
        "map_ready_metrics": list(МЕТРИКИ),
        "map_recalculates_field_factor": False,
    }
