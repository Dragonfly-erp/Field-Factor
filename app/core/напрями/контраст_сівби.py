# -*- coding: utf-8 -*-
"""D2 E4/E5 · ВОРОТА перед чинною контрастною математикою.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Перевіряє входи ПЕРЕД тим, як кликати чинні
помічники `контрасти.py`, і відмовляє з названою причиною. Другого
грошового або контрастного рушія тут немає: математика лишається та
сама, що в D1, разом зі своїми інваріантами.

НАВІЩО ВІН ПОТРІБЕН. Ізольовані проби чинних помічників дали три
результати, кожен із яких у D2 був би хибним числом:

    `масштабувати_відносне(0.96, 1.00, 0.0)`  → ΔY = 0.0 зі штатним станом;
    `масштабувати_відносне(0.96, 1.00, -3.0)` → ΔY = +0.125, знак ІНВЕРТОВАНО;
    `зважити_сценарії([+0.4, None], {0.5, 0.5})` → +0.2 з неповного ансамблю;
    `зважити_сценарії([+0.4, +0.4], {1, 1})`     → +0.8 за сумою ваг 2.

Це не помилка чинних результатів D1: там входи приходять із власних
воріт. Це доказ, що D2 мусить мати свої — і ось вони, в одному місці.

ЧОГО ТУТ НЕМА. Жодного коефіцієнта, жодної кривої, жодної ціни. Перший
крок кожної публічної функції — ворота культурного профілю: доки шлях
`S` або `F` не підписаний Власником, математика не викликається взагалі,
і причина повертається саме профільна.
"""
import datetime
import math
import re

from app.core.напрями import контрасти as К
from app.core.напрями import профіль_сівби as ПРОФ

_ISO = re.compile(r"^\s*(\d{4})-(\d{2})-(\d{2})")


def _календарна(значення):
    """Справжній календарний день або `None` · без порівняння рядків.

    Порівнювати дати як рядки означало б тихо помилятись на будь-якому
    іншому форматі, а тут від цього залежить саме виявлення витоку.
    """
    if isinstance(значення, datetime.date):
        return значення
    збіг = _ISO.match(str(значення or ""))
    if not збіг:
        return None
    try:
        return datetime.date(*(int(ч) for ч in збіг.groups()))
    except ValueError:
        return None

ВЕРСІЯ = "d2-sowing-contrast-gates/v1.0"

# Відмови входу · кожна названа окремо.
НЕ_ЧИСЛО = "INPUT_IS_NOT_A_FINITE_NUMBER"
УРОЖАЙ_НЕ_ДОДАТНИЙ = "OBSERVED_YIELD_IS_NOT_POSITIVE"
ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК = "DOCUMENTED_ZERO_OR_FAILURE_IS_NOT_A_DENOMINATOR"
ВІДГУК_НЕ_ДОДАТНИЙ = "MODEL_RESPONSE_IS_NOT_POSITIVE"
НЕПОВНИЙ_АНСАМБЛЬ = "SCENARIO_ENSEMBLE_IS_INCOMPLETE"
НЕУНІКАЛЬНІ_ID = "SCENARIO_IDS_ARE_NOT_UNIQUE"
ВАГИ_НЕ_ПОКРИВАЮТЬ = "WEIGHTS_DO_NOT_COVER_EXACTLY_THE_SCENARIOS"
ВАГИ_НЕ_ОДИНИЦЯ = "WEIGHTS_DO_NOT_SUM_TO_ONE"
БАЗА_НЕ_НЕЗАЛЕЖНА = "FUTURE_BASE_IS_NOT_INDEPENDENT"
ВИТІК_МАЙБУТНЬОГО = "F_BLOCKED_FUTURE_LEAKAGE"
ПРОФІЛЬ_ЗАКРИТИЙ = "PROFILE_PATHWAY_NOT_APPROVED"
ВОРОТА_ПРОЙДЕНІ = "INPUT_GATES_PASSED"

ДОПУСК_ВАГ = 1e-9


def _число(значення):
    """Скінченне число, і `True` числом не є."""
    if isinstance(значення, bool) or значення is None:
        return None
    try:
        як = float(значення)
    except (TypeError, ValueError):
        return None
    return як if math.isfinite(як) else None


def ворота_відносного(y_обс, q_факт, q_альт, роль_події=None):
    """Входи відносної форми · `Yobs × (1 − q_B/q_A)`.

    Нуль і від'ємний `Yobs` не пропускаються: перший дав би «нуль втрат»
    там, де втрати невідомі, другий інвертував би знак. Документована
    загибель має окремий маршрут і знаменником не стає.
    """
    основа = {"module_version": ВЕРСІЯ, "form": "RELATIVE",
              "passed": False,
              "the_existing_helper_is_called_only_after_these_gates": True}
    if роль_події == "TERMINAL_DOCUMENTED_FAILURE":
        return dict(основа, state=ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК,
                    why=("документований нуль або загибель не є знаменником "
                         "відносного контрасту; це окремий маршрут, а не "
                         "доказ нульових втрат"))
    y = _число(y_обс)
    a = _число(q_факт)
    b = _число(q_альт)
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
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                observed_yield=y, q_actual=a, q_alternative=b)


def ворота_сценаріїв(рядки, ваги):
    """Входи зваженого ансамблю · повнота, унікальність, сума ваг.

    Чинний помічник пропускає сценарій без результату й приймає
    ненормовані ваги. Тут неповний ансамбль і сума, відмінна від одиниці,
    зупиняють розрахунок; мовчазної перенормалізації немає — вона
    переписала б оголошені ваги.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "no_silent_renormalisation": True,
              "the_existing_helper_is_called_only_after_these_gates": True}
    перелік = list(рядки or ())
    ід = [р.get("scenario_id") for р in перелік]
    if len(set(ід)) != len(ід):
        return dict(основа, state=НЕУНІКАЛЬНІ_ID,
                    why="однакові ідентифікатори сценаріїв зливають різні "
                        "сценарії в один")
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
    числові = [_число(в) for в in ваги.values()]
    if any(в is None for в in числові):
        return dict(основа, state=НЕ_ЧИСЛО, why="вага не є скінченним числом")
    сума = sum(числові)
    if abs(сума - 1.0) > ДОПУСК_ВАГ:
        return dict(основа, state=ВАГИ_НЕ_ОДИНИЦЯ, weights_sum=сума,
                    why=("сума ваг мусить бути одиницею; перенормувати її "
                         "тут означало б переписати оголошені ваги"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                scenarios=len(перелік), weights_sum=сума)


def ворота_майбутньої_бази(b_f, y_обс=None, y4=None):
    """Майбутня база `B_F` мусить бути НЕЗАЛЕЖНОЮ.

    За замовчуванням вона не дорівнює ні фактичному врожаю, ні еталону:
    інакше майбутня можливість була б переписаним минулим.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "b_f_is_not_yobs_by_default": True,
              "b_f_is_not_y4_by_default": True}
    b = _число(b_f)
    if b is None or b <= 0:
        return dict(основа, state=НЕ_ЧИСЛО,
                    why="майбутня база мусить бути додатним скінченним числом")
    for назва, інше in (("observed_yield", y_обс), ("y4_reference", y4)):
        як = _число(інше)
        if як is not None and abs(як - b) <= ДОПУСК_ВАГ:
            return dict(основа, state=БАЗА_НЕ_НЕЗАЛЕЖНА, collides_with=назва,
                        why=("майбутня база збіглася з %s; це означало б, що "
                             "майбутнє — переписане минуле" % назва))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ, b_f=b)


def ворота_політики(політика, дата_рішення):
    """Політика не має права читати те, чого на дату рішення не було.

    Політика оголошує входи з їхніми датами. Будь-який вхід, датований не
    раніше за саме рішення, закриває F: інакше «краща дата» вибиралась би
    зі знанням погоди, яка ще не сталася.
    """
    основа = {"module_version": ВЕРСІЯ, "passed": False,
              "policy_id": (політика or {}).get("policy_id"),
              "decision_date": дата_рішення,
              "a_policy_may_read_only_pre_decision_information": True}
    рішення = _календарна(дата_рішення)
    if рішення is None:
        return dict(основа, state=ВИТІК_МАЙБУТНЬОГО,
                    why=("без придатної дати рішення витік не можна "
                         "виключити"))
    входи = (політика or {}).get("inputs") or []
    # Вхід без придатної дати теж є витоком: невідома дата не доводить,
    # що інформація була доступна до рішення.
    пізні = [в for в in входи
             if (_календарна(в.get("as_of")) or datetime.date.max) >= рішення]
    if пізні:
        return dict(основа, state=ВИТІК_МАЙБУТНЬОГО,
                    inputs_after_the_decision=[в.get("name") for в in пізні],
                    why=("політика читає інформацію, датовану не раніше за "
                         "саме рішення; це вибір із знанням майбутнього"))
    return dict(основа, passed=True, state=ВОРОТА_ПРОЙДЕНІ,
                inputs_checked=len(входи))


def умовний_контраст(культура, y_обс, q_факт, q_альт, роль_події=None):
    """ЄДИНИЙ вхід до історичного S · профіль, потім входи, потім математика.

    Доки шлях `S` цієї культури не підписаний, математика не викликається
    взагалі: відмова приходить профільна, а не арифметична.
    """
    дозвіл = ПРОФ.дозвіл(культура, "S")
    основа = {"module_version": ВЕРСІЯ, "crop": культура,
              "profile_gate": дозвіл, "delta_y_t_ha": None,
              "no_money_is_produced_here": True,
              "numeric_eligibility": "NOT_EVALUATED",
              "pathway_eligibility": "NOT_APPROVED"}
    if not дозвіл.get("allowed"):
        return dict(основа, state=ПРОФІЛЬ_ЗАКРИТИЙ,
                    why=дозвіл.get("why"))
    ворота = ворота_відносного(y_обс, q_факт, q_альт, роль_події)
    if not ворота["passed"]:
        return dict(основа, state=ворота["state"], input_gate=ворота,
                    why=ворота.get("why"))
    результат = К.масштабувати_відносне(ворота["q_actual"],
                                        ворота["q_alternative"],
                                        ворота["observed_yield"])
    return dict(основа, state=результат.get("state"), input_gate=ворота,
                delta_y_t_ha=результат.get("delta_y_t_ha"),
                counterfactual_yield_t_ha=результат.get(
                    "counterfactual_yield_t_ha"),
                sign_is_actual_minus_reference=True,
                pathway_eligibility="PROFILE_APPROVED")


def умовне_майбутнє(культура, політика0, політика1, дата_рішення,
                    b_f=None, сценарії=(), ваги=None, y_обс=None, y4=None):
    """ЄДИНИЙ вхід до майбутнього F · і він не дзеркало S.

    Порядок воріт: профіль, витік майбутнього, незалежна база, ансамбль.
    Кожна відмова названа своєю причиною; `F = −S` тут неможливе
    структурно, бо історичний контраст сюди не передається взагалі.
    """
    дозвіл = ПРОФ.дозвіл(культура, "F")
    основа = {"module_version": ВЕРСІЯ, "crop": культура,
              "profile_gate": дозвіл, "delta_y_t_ha": None,
              "f_is_never_minus_s": True,
              "the_historical_contrast_is_not_an_input_here": True,
              "no_money_is_produced_here": True,
              "numeric_eligibility": "NOT_EVALUATED",
              "pathway_eligibility": "NOT_APPROVED"}
    if not дозвіл.get("allowed"):
        return dict(основа, state=ПРОФІЛЬ_ЗАКРИТИЙ, why=дозвіл.get("why"))
    for політика in (політика0, політика1):
        витік = ворота_політики(політика, дата_рішення)
        if not витік["passed"]:
            return dict(основа, state=витік["state"], leakage_gate=витік,
                        why=витік.get("why"))
    база = ворота_майбутньої_бази(b_f, y_обс, y4)
    if not база["passed"]:
        return dict(основа, state=база["state"], base_gate=база,
                    why=база.get("why"))
    ансамбль = ворота_сценаріїв(сценарії, ваги)
    if not ансамбль["passed"]:
        return dict(основа, state=ансамбль["state"], ensemble_gate=ансамбль,
                    why=ансамбль.get("why"))
    зважене = К.зважити_сценарії(list(сценарії), dict(ваги or {}))
    return dict(основа, state=зважене.get("state"), base_gate=база,
                ensemble_gate=ансамбль,
                delta_y_t_ha=зважене.get("weighted_delta_y_t_ha"),
                a_negative_f_stays_negative=True,
                pathway_eligibility="PROFILE_APPROVED")


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "what_it_guards": [
            "Yobs скінченний і строго додатний",
            "обидві відносні реакції додатні",
            "документована загибель не стає знаменником",
            "ансамбль сценаріїв повний, ID унікальні",
            "сума ваг дорівнює одиниці, без мовчазної перенормалізації",
            "майбутня база не дорівнює ні Yobs, ні Y4",
            "політика не читає інформації після свого рішення",
        ],
        "reuses": "app/core/напрями/контрасти.py",
        "creates_no_second_contrast_or_money_engine": True,
        "profile_gate_runs_before_any_arithmetic": True,
    }
