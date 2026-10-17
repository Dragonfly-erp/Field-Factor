# -*- coding: utf-8 -*-
"""D2 E4/E5 · ВОРОТА перед чинною контрастною математикою.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Приймає ОГОЛОШЕНИЙ контраст — із профілем, його
версією, базою, контекстом і доказовим контуром — перевіряє кожну
складову й лише тоді кличе чинні помічники `контрасти.py`. Другого
контрастного або грошового рушія тут немає.

ЧОМУ ОГОЛОШЕНИЙ ОБ'ЄКТ, А НЕ ОКРЕМІ ЧИСЛА.

Перша редакція брала `q_actual` і `q_alternative` голими числами, а
допуск питала як «чи погоджено S цієї культури». Цього замало: дозвіл
культури перетворював БУДЬ-ЯКІ числа, названі цією культурою, на
допущені — у тому числі числа іншої, непогодженої редакції профілю, без
бази, без контексту й без доказового контуру. Тепер результат прив'язаний
до конкретної редакції профілю, конкретної бази й конкретної події, і
кожна з цих прив'язок перевіряється окремо.

ЩО ЦЕ ВИПРАВЛЯЄ В НЕЗАЛЕЖНОСТІ БАЗИ. Перша редакція вважала майбутню
базу незалежною, якщо її ЧИСЛО не дорівнює `Yobs` або `Y4`. Це хибно з
двох боків: однакові числа самі по собі не є залежністю, а різні —
нічого не доводять (`Yobs × 1,01` проходив). Незалежність перевіряється
за ПОХОДЖЕННЯМ: оголошене джерело, метод, перелік того, з чого база
виведена, і дозволене походження з носія погодження. Збіг числа
лишається спостереженням, яке видно, а не вироком.
"""
import datetime
import math
import re

from app.core.напрями import контрасти as К
from app.core.напрями import профіль_сівби as ПРОФ

ВЕРСІЯ = "d2-sowing-contrast-gates/v2.0"

_ISO = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")
ДОПУСК_ВАГ = 1e-9
ДОПУСК_ЧИСЕЛ = 1e-9

# ── стани відмови · кожен названий окремо ───────────────────────────────
НЕ_ЧИСЛО = "INPUT_IS_NOT_A_FINITE_NUMBER"
УРОЖАЙ_НЕ_ДОДАТНИЙ = "OBSERVED_YIELD_IS_NOT_POSITIVE"
ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК = "DOCUMENTED_ZERO_OR_FAILURE_IS_NOT_A_DENOMINATOR"
ВІДГУК_НЕ_ДОДАТНИЙ = "MODEL_RESPONSE_IS_NOT_POSITIVE"
ПОЗА_ОПОРОЮ = "RESPONSE_ARMS_ARE_NOT_DECLARED_WITHIN_THE_MODEL_SUPPORT"
НЕПОВНИЙ_АНСАМБЛЬ = "SCENARIO_ENSEMBLE_IS_INCOMPLETE"
НЕУНІКАЛЬНІ_ID = "SCENARIO_IDS_ARE_NOT_UNIQUE"
ПОРОЖНІЙ_ID = "SCENARIO_ID_IS_EMPTY"
ПОРОЖНІЙ_АНСАМБЛЬ = "SCENARIO_ENSEMBLE_IS_EMPTY"
ВАГИ_НЕ_ПОКРИВАЮТЬ = "WEIGHTS_DO_NOT_COVER_EXACTLY_THE_SCENARIOS"
ВАГИ_НЕ_ОДИНИЦЯ = "WEIGHTS_DO_NOT_SUM_TO_ONE"
ВАГА_ВІДЄМНА = "WEIGHT_IS_NEGATIVE"
ПОЛІТИКА_НЕ_ОГОЛОШЕНА = "POLICY_IS_NOT_DECLARED"
ПОЛІТИКА_БЕЗ_ПРАВИЛА = "POLICY_HAS_NO_DECISION_RULE"
ПОЛІТИКА_БЕЗ_ВХОДІВ = "POLICY_HAS_NO_DECLARED_INPUTS"
ПОЛІТИКИ_ОДНАКОВІ = "THE_TWO_POLICIES_ARE_THE_SAME"
ВИТІК_МАЙБУТНЬОГО = "F_BLOCKED_FUTURE_LEAKAGE"
БАЗА_БЕЗ_ПОХОДЖЕННЯ = "FUTURE_BASE_PROVENANCE_IS_NOT_DECLARED"
БАЗА_ЗАБОРОНЕНЕ_ВИВЕДЕННЯ = "FUTURE_BASE_DERIVES_FROM_A_FORBIDDEN_SOURCE"
БАЗА_ПОХОДЖЕННЯ_НЕ_ДОЗВОЛЕНЕ = (
    "FUTURE_BASE_ORIGIN_IS_NOT_PERMITTED_BY_THE_APPROVAL")
БАЗА_БЕЗ_РОКУ = "FUTURE_BASE_HAS_NO_VALUE_FOR_THIS_WEATHER_YEAR"
СЦЕНАРІЙ_НЕ_ВІД_ПОЛІТИК = "SCENARIO_IS_NOT_BOUND_TO_THE_DECLARED_POLICIES"
СЦЕНАРІЙ_НЕ_ЗБІГАЄТЬСЯ = (
    "SCENARIO_DELTA_DOES_NOT_FOLLOW_FROM_THE_BASE"
    "_AND_THE_POLICY_RESPONSES")
РОКИ_НЕ_УНІКАЛЬНІ = "SCENARIO_WEATHER_YEARS_ARE_NOT_UNIQUE"
КОНТЕКСТ_НЕПОВНИЙ = "CONTEXT_IS_INCOMPLETE"
КОНТУР_НЕ_ОГОЛОШЕНИЙ = "EVIDENCE_CONTOUR_IS_NOT_DECLARED"
БАЗА_S_НЕ_ОГОЛОШЕНА = "HISTORICAL_BASELINE_IS_NOT_DECLARED"
БАЗА_S_ПІСЛЯ_ЗНАКА = "BASELINE_WAS_NOT_FIXED_BEFORE_READING_THE_EFFECT"
ЗОВНІШНІЙ_ПЛЮС = "EXTERNAL_POSITIVE_S_IS_NOT_ACTIVE_IN_V1"
ПРОФІЛЬ_ЗАКРИТИЙ = "PROFILE_PATHWAY_NOT_APPROVED"
НЕ_ГРОШОВИЙ_ШЛЯХ = "PATHWAY_IS_NOT_A_CONTRAST_PATHWAY"
ВОРОТА_ПРОЙДЕНІ = "INPUT_GATES_PASSED"
ПОЛІТИКА_ОГОЛОШЕНА = "POLICY_DECLARED"

КОНТЕКСТ_КЛЮЧІ = ("farm_id", "canonical_field_id", "crop", "harvest_season",
                  "sowing_event_id")
КОНТУРИ = ("LOCAL", "EXTERNAL")
# Виведення, після якого майбутня база перестає бути майбутньою.
ЗАБОРОНЕНІ_ВИВЕДЕННЯ = ("OBSERVED_YIELD_OF_THIS_EVENT", "Y4_REFERENCE",
                        "THE_HISTORICAL_CONTRAST_ITSELF")


def _число(значення):
    """Скінченне число, і `True` числом не є."""
    if isinstance(значення, bool) or значення is None:
        return None
    try:
        як = float(значення)
    except (TypeError, ValueError):
        return None
    return як if math.isfinite(як) else None


def _календарна(значення):
    """Справжній календарний день або `None` · без порівняння рядків."""
    if isinstance(значення, datetime.date):
        return значення
    збіг = _ISO.match(str(значення or ""))
    if not збіг:
        return None
    try:
        return datetime.date(*(int(ч) for ч in збіг.groups()))
    except ValueError:
        return None


# ── ВХІДНІ ВОРОТА · кожне окремо й кожне викликається явно ──────────────

def ворота_відносного(y_обс, q_факт, q_альт, роль_події=None,
                      опора=None):
    """Входи відносної форми `Yobs × (1 − q_B/q_A)`.

    `опора` — оголошення, що ОБИДВА плеча лежать у підтриманій області
    моделі: `{"support_id": ..., "both_arms_within_support": True}`.
    Без цього оголошення числа могли б бути екстраполяцією за межу
    дослідженого контрасту.
    """
    основа = {"module_version": ВЕРСІЯ, "form": "RELATIVE", "passed": False,
              "the_existing_helper_is_called_only_after_these_gates": True}
    if роль_події == "TERMINAL_DOCUMENTED_FAILURE":
        return dict(основа, state=ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК,
                    why=("документований нуль або загибель не є знаменником "
                         "відносного контрасту; це окремий маршрут, а не "
                         "доказ нульових втрат"))
    y, a, b = _число(y_обс), _число(q_факт), _число(q_альт)
    if None in (y, a, b):
        return dict(основа, state=НЕ_ЧИСЛО,
                    why="усі три входи мусять бути скінченними числами")
    if y <= 0:
        return dict(основа, state=УРОЖАЙ_НЕ_ДОДАТНИЙ, observed_yield=y,
                    why=("нульовий урожай дав би «нуль втрат», а від'ємний "
                         "інвертував би знак; невідоме нулем не стає"))
    if a <= 0 or b <= 0:
        return dict(основа, state=ВІДГУК_НЕ_ДОДАТНИЙ,
                    why="обидві відносні реакції мусять бути додатними")
    оп = опора or {}
    if not (оп.get("support_id") and оп.get("both_arms_within_support")
            is True):
        return dict(основа, state=ПОЗА_ОПОРОЮ,
                    declared_support=оп.get("support_id"),
                    why=("обидва плеча мусять бути ОГОЛОШЕНІ в підтриманій "
                         "області моделі; інакше число може бути "
                         "екстраполяцією за межу дослідженого контрасту"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                observed_yield=y, q_actual=a, q_alternative=b,
                support_id=оп.get("support_id"))


def ворота_сценаріїв(рядки, ваги):
    """Повнота ансамблю, заповнені унікальні ID, ваги ≥ 0 із сумою 1.

    Чинний помічник пропускає сценарій без результату й приймає
    ненормовані ваги. Тут неповний ансамбль, порожній або повторений ID,
    від'ємна вага й сума, відмінна від одиниці, зупиняють розрахунок.
    Мовчазної перенормалізації немає: вона переписала б оголошені ваги.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "no_silent_renormalisation": True,
              "the_existing_helper_is_called_only_after_these_gates": True}
    перелік = list(рядки or ())
    if not перелік:
        return dict(основа, state=ПОРОЖНІЙ_АНСАМБЛЬ,
                    why=("ансамбль без жодного сценарію не є зваженою "
                         "сумою; порожнє не дорівнює нулю"))
    ід = [р.get("scenario_id") for р in перелік]
    порожні = [і for і in ід if і is None or str(і).strip() == ""]
    if порожні:
        return dict(основа, state=ПОРОЖНІЙ_ID,
                    why=("сценарій без ідентифікатора не можна ні зважити, "
                         "ні перевірити: його вага не має адреси"))
    if len(set(ід)) != len(ід):
        return dict(основа, state=НЕУНІКАЛЬНІ_ID,
                    why=("однакові ідентифікатори зливають різні сценарії в "
                         "один"))
    без_числа = [і for і, р in zip(ід, перелік)
                 if _число(р.get("delta_y_t_ha")) is None]
    if без_числа:
        return dict(основа, state=НЕПОВНИЙ_АНСАМБЛЬ,
                    scenarios_without_a_number=без_числа,
                    why=("сценарій без результату не можна пропустити: його "
                         "вага лишилась би в сумі, а внесок — ні"))
    ваги = dict(ваги or {})
    if set(ваги) != set(ід):
        return dict(основа, state=ВАГИ_НЕ_ПОКРИВАЮТЬ,
                    weights_for=sorted(str(к) for к in ваги),
                    scenarios=sorted(str(і) for і in ід),
                    why="ваги мусять покривати РІВНО оголошені сценарії")
    числові = {к: _число(в) for к, в in ваги.items()}
    if any(в is None for в in числові.values()):
        return dict(основа, state=НЕ_ЧИСЛО, why="вага не є скінченним числом")
    відємні = sorted(str(к) for к, в in числові.items() if в < 0)
    if відємні:
        return dict(основа, state=ВАГА_ВІДЄМНА, negative_weights=відємні,
                    why=("від'ємна вага сценарію не має змісту: вона "
                         "відняла б внесок, а не зважила його"))
    сума = sum(числові.values())
    if abs(сума - 1.0) > ДОПУСК_ВАГ:
        return dict(основа, state=ВАГИ_НЕ_ОДИНИЦЯ, weights_sum=сума,
                    why=("сума ваг мусить бути одиницею; перенормувати її "
                         "тут означало б переписати оголошені ваги"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                scenarios=len(перелік), weights_sum=сума)


def готовність_політики(політика):
    """Чи це взагалі ОГОЛОШЕНА політика, а не порожній словник.

    Часова доступність входів — окреме питання, і воно перевіряється
    далі. Порожня `π` не є визначеною політикою: порівнювати нема чого.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "policy_id": (політика or {}).get("policy_id"),
              "temporal_availability_is_checked_separately": True}
    п = політика or {}
    if not isinstance(п, dict) or not п.get("policy_id"):
        return dict(основа, state=ПОЛІТИКА_НЕ_ОГОЛОШЕНА,
                    why="політика без ідентифікатора не є політикою")
    if not str(п.get("rule") or "").strip():
        return dict(основа, state=ПОЛІТИКА_БЕЗ_ПРАВИЛА,
                    why=("політика мусить називати правило вибору строку; "
                         "інакше невідомо, що саме порівнюється"))
    входи = п.get("inputs")
    if not isinstance(входи, (list, tuple)) or not входи:
        return dict(основа, state=ПОЛІТИКА_БЕЗ_ВХОДІВ,
                    why=("політика мусить називати входи, які читає, разом "
                         "із датами їхньої доступності"))
    return dict(основа, passed=True, state=ПОЛІТИКА_ОГОЛОШЕНА,
                inputs_declared=len(входи))


def ворота_політики(політика, дата_рішення):
    """ЧАСОВА доступність входів оголошеної політики.

    Викликається ПІСЛЯ `готовність_політики`. Будь-який вхід, датований
    не раніше за саме рішення, закриває F; вхід без придатної дати — теж,
    бо невідома дата не доводить доступності.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "policy_id": (політика or {}).get("policy_id"),
              "decision_date": дата_рішення,
              "this_gate_checks_only_temporal_availability": True,
              "a_policy_may_read_only_pre_decision_information": True}
    рішення = _календарна(дата_рішення)
    if рішення is None:
        return dict(основа, state=ВИТІК_МАЙБУТНЬОГО,
                    why="без придатної дати рішення витік не виключається")
    входи = (політика or {}).get("inputs") or []
    пізні = [в for в in входи
             if (_календарна((в or {}).get("as_of")) or datetime.date.max)
             >= рішення]
    if пізні:
        return dict(основа, state=ВИТІК_МАЙБУТНЬОГО,
                    inputs_after_the_decision=[(в or {}).get("name")
                                               for в in пізні],
                    why=("політика читає інформацію, датовану не раніше за "
                         "саме рішення; це вибір зі знанням майбутнього"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                inputs_checked=len(входи))


def ворота_майбутньої_бази(база, дозволені_походження=(), y_обс=None,
                           y4=None):
    """Незалежність майбутньої бази за ПОХОДЖЕННЯМ, не за числом.

    Перевіряється: оголошене джерело й метод; перелік того, з чого база
    виведена, без заборонених виведень; походження з переліку, названого
    носієм погодження. Збіг числа з `Yobs` або `Y4` лишається
    СПОСТЕРЕЖЕННЯМ: однакове число не є залежністю, а різне не є
    доказом незалежності.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "independence_is_judged_by_provenance_not_by_value": True,
              "equal_values_are_not_a_dependency": True,
              "different_values_are_not_a_proof_of_independence": True}
    б = база if isinstance(база, dict) else {}
    якщо = _число(б.get("value_t_ha"))
    спостереження = {}
    for назва, інше in (("observed_yield", y_обс), ("y4_reference", y4)):
        як = _число(інше)
        if як is not None and якщо is not None \
                and abs(як - якщо) <= ДОПУСК_ЧИСЕЛ:
            спостереження[назва] = як
    основа["value_coincides_with"] = спостереження or None
    if not (б.get("base_id") and б.get("origin") and б.get("method")):
        return dict(основа, state=БАЗА_БЕЗ_ПОХОДЖЕННЯ,
                    why=("майбутня база мусить оголосити ідентифікатор, "
                         "джерело походження й метод; без цього незалежність "
                         "не перевіряється"))
    виведена = [str(д) for д in (б.get("derived_from") or ())]
    заборонені = [д for д in виведена if d_в_забороні(д)]
    if заборонені:
        return dict(основа, state=БАЗА_ЗАБОРОНЕНЕ_ВИВЕДЕННЯ,
                    forbidden_derivations=заборонені,
                    why=("база виведена з того, що робить майбутнє "
                         "переписаним минулим"))
    дозволені = tuple(дозволені_походження or ())
    if not дозволені:
        return dict(основа, state=БАЗА_ПОХОДЖЕННЯ_НЕ_ДОЗВОЛЕНЕ,
                    declared_origin=б.get("origin"),
                    why=("носій погодження не називає жодного дозволеного "
                         "походження майбутньої бази"))
    if б.get("origin") not in дозволені:
        return dict(основа, state=БАЗА_ПОХОДЖЕННЯ_НЕ_ДОЗВОЛЕНЕ,
                    declared_origin=б.get("origin"),
                    permitted_origins=list(дозволені),
                    why="оголошене походження бази не входить у дозволені")
    if якщо is None or якщо <= 0:
        return dict(основа, state=НЕ_ЧИСЛО,
                    why="значення бази мусить бути додатним скінченним")
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                base_id=б.get("base_id"), origin=б.get("origin"),
                value_t_ha=якщо)


def d_в_забороні(джерело):
    return str(джерело).strip().upper() in ЗАБОРОНЕНІ_ВИВЕДЕННЯ


def ворота_контексту(контекст):
    """Канонічна адреса події мусить бути повною."""
    к = контекст if isinstance(контекст, dict) else {}
    # Значення з одних пробілів є відсутнім: воно не адресує нічого.
    бракує = [ключ for ключ in КОНТЕКСТ_КЛЮЧІ
              if к.get(ключ) is None
              or (isinstance(к.get(ключ), str) and not к[ключ].strip())]
    if бракує:
        return {"module_version": ВЕРСІЯ, "passed": False,
                "state": КОНТЕКСТ_НЕПОВНИЙ, "missing": бракує,
                "why": ("результат без повної адреси не можна ні відтворити, "
                        "ні віднести до події")}
    return {"module_version": ВЕРСІЯ, "passed": True,
            "state": ВОРОТА_ПРОЙДЕНІ, "context": dict(к)}


def ворота_контуру(контур):
    """Доказовий контур: походження й клас доказу названі."""
    к = контур if isinstance(контур, dict) else {}
    if к.get("origin") not in КОНТУРИ or not к.get("evidence_class"):
        return {"module_version": ВЕРСІЯ, "passed": False,
                "state": КОНТУР_НЕ_ОГОЛОШЕНИЙ,
                "declared": {"origin": к.get("origin"),
                             "evidence_class": к.get("evidence_class")},
                "why": ("контур мусить назвати походження LOCAL або EXTERNAL "
                        "і клас доказу; походження не є силою доказу")}
    if к.get("evidence_class") in ("ASSOCIATION_ONLY", "POOL_ONLY", "UNKNOWN"):
        return {"module_version": ВЕРСІЯ, "passed": False,
                "state": "EVIDENCE_DOES_NOT_SUPPORT_A_NUMERIC_CONTRAST",
                "why": "пул або асоціація не є перевіреним контрастом"}
    return {"module_version": ВЕРСІЯ, "passed": True,
            "state": ВОРОТА_ПРОЙДЕНІ, "origin": к["origin"],
            "evidence_class": к["evidence_class"],
            "origin_is_not_strength": True}


def ворота_бази_s(база):
    """Історична база `B` оголошена й зафіксована ДО перегляду знака."""
    б = база if isinstance(база, dict) else {}
    if not (б.get("baseline_id") and б.get("origin") and б.get("method")):
        return {"module_version": ВЕРСІЯ, "passed": False,
                "state": БАЗА_S_НЕ_ОГОЛОШЕНА,
                "why": ("база порівняння мусить мати ідентифікатор, джерело "
                        "й метод вибору; інакше її можна підібрати після "
                        "сезону")}
    if б.get("chosen_before_reading_the_effect") is not True:
        return {"module_version": ВЕРСІЯ, "passed": False,
                "state": БАЗА_S_ПІСЛЯ_ЗНАКА,
                "why": ("база мусить бути зафіксована до перегляду знака й "
                        "величини ефекту; інакше вибір максимуму після "
                        "сезону неможливо виключити")}
    return {"module_version": ВЕРСІЯ, "passed": True,
            "state": ВОРОТА_ПРОЙДЕНІ, "baseline_id": б["baseline_id"],
            "origin": б["origin"]}


# ── ЄДИНІ ВХОДИ · оголошений контраст, потім математика ─────────────────

def умовний_контраст(контраст):
    """Історичний `S` з ОГОЛОШЕНОГО контрасту · або названа відмова.

    Порядок воріт: шлях, профіль із версією, контекст, контур, база,
    опора й входи. Лише після всіх — чинна математика. Знак `A − B`.
    """
    к = контраст if isinstance(контраст, dict) else {}
    культура = к.get("crop")
    профіль = к.get("profile")
    дозвіл = ПРОФ.дозвіл(культура, "S", профіль)
    основа = {
        "module_version": ВЕРСІЯ, "pathway": "S", "crop": культура,
        "declared_profile": профіль, "model_id": к.get("model_id"),
        "profile_gate": дозвіл, "delta_y_t_ha": None,
        "no_money_is_produced_here": True,
        "pathway_eligibility": "NOT_APPROVED",
        "result_is_bound_to": ["profile_id", "profile_version", "model_id",
                               "baseline_id", "support_id", "context",
                               "evidence_contour"],
    }
    if к.get("pathway") not in (None, "S"):
        return dict(основа, state=НЕ_ГРОШОВИЙ_ШЛЯХ,
                    why="ця функція обчислює лише історичний S")
    if not дозвіл.get("allowed"):
        return dict(основа, state=ПРОФІЛЬ_ЗАКРИТИЙ, why=дозвіл.get("why"))
    for ворота, стан in ((ворота_контексту(к.get("context")), "context_gate"),
                         (ворота_контуру(к.get("contour")), "contour_gate"),
                         (ворота_бази_s(к.get("baseline")), "baseline_gate")):
        if not ворота["passed"]:
            return dict(основа, state=ворота["state"], why=ворота.get("why"),
                        **{стан: ворота})
    спост = к.get("observed") or {}
    відгук = к.get("response") or {}
    входи = ворота_відносного(спост.get("yield_t_ha"),
                              відгук.get("q_actual"),
                              відгук.get("q_alternative"),
                              спост.get("event_role"), відгук)
    if not входи["passed"]:
        return dict(основа, state=входи["state"], input_gate=входи,
                    why=входи.get("why"))
    результат = К.масштабувати_відносне(входи["q_actual"],
                                        входи["q_alternative"],
                                        входи["observed_yield"])
    дельта = результат.get("delta_y_t_ha")
    контур = ворота_контуру(к.get("contour"))
    # I3 · історичний ЗОВНІШНІЙ плюс у v1 не публікується.
    if контур["origin"] == "EXTERNAL" and дельта is not None and дельта > 0:
        return dict(основа, state=ЗОВНІШНІЙ_ПЛЮС, contour_gate=контур,
                    input_gate=входи,
                    why=("зовнішній історичний плюс без придатного місцевого "
                         "контрасту у першій версії не активується; премія "
                         "за потрапляння у вікно не дарується"))
    return dict(основа, state=результат.get("state"), input_gate=входи,
                context_gate=ворота_контексту(к.get("context")),
                contour_gate=контур,
                baseline_gate=ворота_бази_s(к.get("baseline")),
                delta_y_t_ha=дельта,
                counterfactual_yield_t_ha=результат.get(
                    "counterfactual_yield_t_ha"),
                sign_is_actual_minus_reference=True,
                pathway_eligibility="PROFILE_APPROVED")


def умовне_майбутнє(майбутнє):
    """Майбутній `F` з ОГОЛОШЕНОГО контрасту політик · або відмова.

    Порядок воріт: шлях, профіль із версією, контекст, контур,
    готовність обох політик, їхня відмінність, часова доступність,
    походження майбутньої бази, прив'язка сценаріїв до названих політик і
    до бази свого року, повнота ансамблю й ваги. `F = −S` неможливе:
    історичний контраст на вхід не подається взагалі.
    """
    м = майбутнє if isinstance(майбутнє, dict) else {}
    культура = м.get("crop")
    профіль = м.get("profile")
    дозвіл = ПРОФ.дозвіл(культура, "F", профіль)
    основа = {
        "module_version": ВЕРСІЯ, "pathway": "F", "crop": культура,
        "declared_profile": профіль, "model_id": м.get("model_id"),
        "profile_gate": дозвіл, "delta_y_t_ha": None,
        "f_is_never_minus_s": True,
        "the_historical_contrast_is_not_an_input_here": True,
        "no_money_is_produced_here": True,
        "pathway_eligibility": "NOT_APPROVED",
    }
    if м.get("pathway") not in (None, "F"):
        return dict(основа, state=НЕ_ГРОШОВИЙ_ШЛЯХ,
                    why="ця функція обчислює лише майбутній F")
    if not дозвіл.get("allowed"):
        return dict(основа, state=ПРОФІЛЬ_ЗАКРИТИЙ, why=дозвіл.get("why"))
    for ворота, імʼя in ((ворота_контексту(м.get("context")), "context_gate"),
                         (ворота_контуру(м.get("contour")), "contour_gate")):
        if not ворота["passed"]:
            return dict(основа, state=ворота["state"], why=ворота.get("why"),
                        **{імʼя: ворота})
    п0, п1 = м.get("policy0"), м.get("policy1")
    for політика, імʼя in ((п0, "policy0_readiness"),
                           (п1, "policy1_readiness")):
        готовність = готовність_політики(політика)
        if not готовність["passed"]:
            return dict(основа, state=готовність["state"],
                        why=готовність.get("why"), **{імʼя: готовність})
    if (п0 or {}).get("policy_id") == (п1 or {}).get("policy_id"):
        return dict(основа, state=ПОЛІТИКИ_ОДНАКОВІ,
                    why=("порівняння політики з собою не є контрастом: "
                         "різниця дорівнювала б нулю за побудовою"))
    for політика, імʼя in ((п0, "policy0_leakage"), (п1, "policy1_leakage")):
        витік = ворота_політики(політика, м.get("decision_date"))
        if not витік["passed"]:
            return dict(основа, state=витік["state"], why=витік.get("why"),
                        **{імʼя: витік})
    дозволені = ((дозвіл.get("approved_entry") or {})
                 .get("permitted_future_base_origins") or ())
    база = ворота_майбутньої_бази(м.get("future_base"), дозволені,
                                  м.get("observed_yield_t_ha"),
                                  м.get("y4_reference_t_ha"))
    if not база["passed"]:
        return dict(основа, state=база["state"], base_gate=база,
                    why=база.get("why"))
    час_бази = ворота_політики(
        {"inputs": [{"as_of": (м.get("future_base") or {}).get("as_of")}]},
        м.get("decision_date"))
    if not час_бази["passed"]:
        return dict(основа, state="FUTURE_BASE_NOT_AVAILABLE_AT_DECISION",
                    base_time_gate=час_бази)
    дата_рішення = _календарна(м.get("decision_date"))
    if any(not isinstance(с.get("weather_year"), int)
           or isinstance(с.get("weather_year"), bool)
           or с["weather_year"] >= дата_рішення.year
           for с in (м.get("scenarios") or ())):
        return dict(основа, state="SCENARIO_YEAR_NOT_COMPLETED_BEFORE_DECISION")
    прив = ворота_прив_язки_сценаріїв(м.get("scenarios"), п0, п1,
                                      м.get("future_base"))
    if not прив["passed"]:
        return dict(основа, state=прив["state"], binding_gate=прив,
                    why=прив.get("why"))
    ансамбль = ворота_сценаріїв(м.get("scenarios"), м.get("weights"))
    if not ансамбль["passed"]:
        return dict(основа, state=ансамбль["state"], ensemble_gate=ансамбль,
                    why=ансамбль.get("why"))
    зважене = К.зважити_сценарії(list(м.get("scenarios") or ()),
                                 dict(м.get("weights") or {}))
    return dict(основа, state=зважене.get("state"), base_gate=база,
                binding_gate=прив, ensemble_gate=ансамбль,
                context_gate=ворота_контексту(м.get("context")),
                contour_gate=ворота_контуру(м.get("contour")),
                delta_y_t_ha=зважене.get("weighted_delta_y_t_ha"),
                a_negative_f_stays_negative=True,
                pathway_eligibility="PROFILE_APPROVED")


def ворота_прив_язки_сценаріїв(сценарії, політика0, політика1, база):
    """Кожен сценарій походить ВІД названих політик і бази свого року.

    Перевіряється не лише наявність числа, а його ПОХОДЖЕННЯ: сценарій
    називає ті самі дві політики, свій погодний рік і дві відносні
    реакції, а оголошена різниця справді дорівнює
    `B_F,рік × (q(π1) − q(π0))`. Інакше «результат сценарію» міг би
    прийти звідки завгодно.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "each_scenario_must_come_from_the_named_policies": True}
    перелік = list(сценарії or ())
    якщо0 = (політика0 or {}).get("policy_id")
    якщо1 = (політика1 or {}).get("policy_id")
    роки = []
    for с in перелік:
        рік = с.get("weather_year")
        роки.append(рік)
        if с.get("policy0_id") != якщо0 or с.get("policy1_id") != якщо1:
            return dict(основа, state=СЦЕНАРІЙ_НЕ_ВІД_ПОЛІТИК,
                        scenario_id=с.get("scenario_id"),
                        why=("сценарій не називає тих самих двох політик, "
                             "між якими рахується різниця"))
        # Якщо база оголосила значення ПО РОКАХ, пропущений рік є
        # пропуском, а не підставою взяти загальне значення: тиха
        # підміна зробила б відсутній рік невидимим.
        значення = ((база or {}).get("per_year") or {})
        якщо_по_роках = bool(значення)
        своє = _число(значення.get(рік, значення.get(str(рік))))
        if своє is None and not якщо_по_роках:
            своє = _число((база or {}).get("value_t_ha"))
        if своє is None or своє <= 0:
            return dict(основа, state=БАЗА_БЕЗ_РОКУ,
                        scenario_id=с.get("scenario_id"), weather_year=рік,
                        base_declares_per_year_values=якщо_по_роках,
                        why=("для цього погодного року база не оголошена; "
                             "загальне значення бази пропущеного року не "
                             "заміняє"))
        q0, q1 = _число(с.get("q_policy0")), _число(с.get("q_policy1"))
        дельта = _число(с.get("delta_y_t_ha"))
        if None in (q0, q1, дельта) or q0 < 0 or q1 < 0:
            return dict(основа, state=НЕ_ЧИСЛО,
                        scenario_id=с.get("scenario_id"),
                        why=("сценарій мусить назвати обидві відносні "
                             "реакції й свою різницю"))
        if abs(своє * (q1 - q0) - дельта) > 1e-6:
            return dict(основа, state=СЦЕНАРІЙ_НЕ_ЗБІГАЄТЬСЯ,
                        scenario_id=с.get("scenario_id"),
                        declared_delta=дельта,
                        recomputed=своє * (q1 - q0),
                        why=("оголошена різниця не дорівнює "
                             "B_F,рік × (q(π1) − q(π0)); число прийшло не з "
                             "названих політик і бази"))
    if len(set(роки)) != len(роки):
        return dict(основа, state=РОКИ_НЕ_УНІКАЛЬНІ, weather_years=роки,
                    why=("один погодний рік двічі зважився б двічі й подвоїв "
                         "власний внесок"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                scenarios=len(перелік), weather_years=роки)


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "what_it_guards": [
            "шлях контрасту — лише S або F",
            "профіль і його ВЕРСІЯ названі та погоджені",
            "канонічна адреса події повна",
            "доказовий контур названий; походження не є силою доказу",
            "історична база оголошена й зафіксована до перегляду знака",
            "обидва плеча оголошені в підтриманій області моделі",
            "Yobs скінченний і строго додатний",
            "документована загибель не стає знаменником",
            "зовнішній історичний плюс у v1 не публікується",
            "обидві політики оголошені, різні, без витоку майбутнього",
            "незалежність майбутньої бази — за походженням, не за числом",
            "кожен сценарій походить від названих політик і бази свого року",
            "ансамбль повний, ID заповнені й унікальні",
            "ваги невід'ємні, сума 1, без мовчазної перенормалізації",
            "погодні роки сценаріїв унікальні",
        ],
        "reuses": "app/core/напрями/контрасти.py",
        "creates_no_second_contrast_or_money_engine": True,
        "profile_gate_runs_before_any_arithmetic": True,
        "independence_is_judged_by_provenance_not_by_value": True,
    }
