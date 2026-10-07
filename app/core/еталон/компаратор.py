# -*- coding: utf-8 -*-
"""Профіль КОМПАРАТОРА `господарство × культура` — хто з ким порівнюється.

ЧОМУ ЦЕЙ МОДУЛЬ ІСНУЄ. R4 зробив первинним числом показаний верх порівнянних
полів, а `q` — челенджером. Але пул, на якому цей верх рахується, будувався
параметрами, які обрав сам `q`-профіль: набір ваг схожості, смуга ядра,
ворота доказу й опори, штраф за інший тип. Тобто `q` перестав бути останнім
estimator-ом, але й далі керував СКЛАДОМ порівняння — а це те саме, що
керувати результатом, тільки на крок раніше.

R5 розводить ці два рішення остаточно:

    EMPIRICAL_COMPARATOR_PROFILE   хто з ким порівнюється      ← ТУТ
    Q_CHALLENGER_PROFILE           як узяти рівень квантиля    ← `профіль.py`

Жодна метрика `q` не бере участі у виборі компаратора. Величина еталона,
розриву, недобору й грошей — тим паче: перелік рангових ключів ЗАКРИТИЙ і
перевіряється машиною.

ЗЕРНО КАЛІБРУВАННЯ лишається `ГОСПОДАРСТВО × КУЛЬТУРА` (`DEC-031`). Вільного
налаштування поле-за-полем тут немає й бути не може.
"""
import hashlib
import json
import statistics as st

from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ
from app.core.еталон import тип_поля as ТП
from app.core.еталон import фронтир as ФР

ВЕРСІЯ_МЕТОДУ = "empirical-comparator-profile/1.0.0-r5"
ЗЕРНО = "FARM × CROP"

ПОЧАТКОВИЙ = "INITIAL_NOT_YET_CALIBRATED"
РЕКОМЕНДОВАНО = "SYSTEM_RECOMMENDED_INITIAL_COMPARATOR_PROFILE"
НЕ_РЕКОМЕНДОВАНО = "COMPARATOR_CALIBRATION_NOT_RECOMMENDED_DEFAULT_ACTIVE"
ПРИЙНЯТИЙ = "ACCEPTED_SYSTEM_RECOMMENDED"
НЕ_ПРИЙНЯТИЙ = "COMPARATOR_PROFILE_NOT_ACCEPTED"
НЕМАЄ_ДОПУЩЕНИХ = "NO_ADMISSIBLE_COMPARATOR_CANDIDATE"

# ── СІТКА КАНДИДАТІВ ────────────────────────────────────────────────────────
# Лише те, що формує ПУЛ. Рівня верху `q` тут немає навмисно: він не формує
# пулу й не має права його обирати.
СІТКА = (
    ("набір_ваг", ("structural_dominant_A", "structural_dominant_rotation_B")),
    ("смуга", (0.30, 0.45)),
    ("мін_опора", (3.0, 5.0)),
    ("мін_доказ", (1.0, 2.0)),
    ("штраф_іншого_типу", (0.15, 0.30)),
    ("мін_структурний_доказ", (0.3, 0.5)),
)

# Рівень верху у профілі компаратора ІНЕРТНИЙ: емпіричний шлях квантиля не
# кличе. Значення стоїть лише тому, що його вимагає спільний клас параметрів.
ІНЕРТНИЙ_РІВЕНЬ = 0.80

ПРОСТІШИЙ = {"набір_ваг": "structural_dominant_A", "мін_опора": 3.0,
             "мін_доказ": 1.0, "мін_структурний_доказ": 0.3}

ДЕФОЛТ = {"набір_ваг": "structural_dominant_A", "смуга": 0.35,
          "мін_опора": 3.0, "мін_доказ": 1.0, "штраф_іншого_типу": 0.20,
          "мін_структурний_доказ": 0.3, "рівень_верху": ІНЕРТНИЙ_РІВЕНЬ}

# Збурення для перевірки стійкості складу пулу. Це НЕ-`q` параметри, і саме
# тому перевірка законна: вона питає «чи той самий пул за трохи іншої
# смуги / воріт доказу», а не «чи той самий рівень».
ЗБУРЕННЯ = (("смуга", 0.05), ("мін_доказ", 0.25))

# ── МЕЖІ ДОПУСКУ ────────────────────────────────────────────────────────────
# Це межі ОБЧИСЛЮВАНОСТІ, а не якості: без кількох цілей із побудованим
# фронтиром метрики компаратора рахувати просто нема на чому. Підлоги
# покриття тут немає й тут вона була б підгонкою.
ДОПУСК = {
    "min_rows_with_frontier": 3,
    "min_mean_evidence_support": 1.0,
    "coverage_floor_intentionally_absent": True,
    "q_metric_in_admissibility": False,
}

# ── РАНГОВІ КЛЮЧІ ───────────────────────────────────────────────────────────
# Перелік ЗАКРИТИЙ. У ньому немає жодної метрики `q`, жодної величини
# еталона, розриву, недобору чи грошей. Машина це перевіряє.
# ПОРЯДОК має значення, і він не довільний. Першою стоїть ГЛИБИНА кроку
# свого сезону, бо саме вона каже, наскільки далеко компаратор відступив від
# «той самий тип, висока схожість». Якби першою стояла доказова опора, вибір
# систематично віддавав би перевагу ШИРШИМ пулам — а найширший пул у каскаді
# це «усі поля господарства будь-якого типу», тобто рівно те, що метод
# називає слабким контекстом. Опора міряла б тоді розмір, а не якість
# порівняння. Тому опора стоїть другою: серед однаково мілких кроків
# більше доказу — краще.
РАНГОВІ_КЛЮЧІ = (
    "same_season_fallback_depth_mean",     # мілкіший крок свого сезону
    "evidence_adjusted_peer_support",      # доказова опора пулу (більше краще)
    "comparator_membership_stability",     # збіг складу між побудовами
    "peer_membership_sensitivity",         # стійкість складу до збурень
    "complexity",                          # простіше за інших рівних
)
НАПРЯМОК = {"evidence_adjusted_peer_support": -1,
            "comparator_membership_stability": -1,
            "same_season_fallback_depth_mean": 1,
            "peer_membership_sensitivity": 1,
            "complexity": 1}

# Покриття — ЛИШЕ фінальний tie-break серед інакше однаково захищених
# кандидатів. У Pareto-фронт воно не входить.
ТАЙБРЕЙК_ПОКРИТТЯ = "frontier_coverage"

# Слова, яких у ранговому ключі компаратора бути не може.
ЗАБОРОНЕНІ_СЛОВА = ("quantile", "q_", "_q", "calibration", "gap", "shortfall",
                    "money", "loss", "uah", "reference_level", "frontier_height")


def перевірити_рангові_ключі():
    """Твердий інваріант: жодна метрика `q` чи грошей не ранжує компаратор."""
    for ключ in РАНГОВІ_КЛЮЧІ:
        низ = ключ.lower()
        for слово in ЗАБОРОНЕНІ_СЛОВА:
            if слово in низ:
                raise ValueError(
                    "ранговий ключ компаратора «%s» містить заборонене «%s»: "
                    "склад порівняння не може обиратись рівнем, розривом "
                    "чи грошима" % (ключ, слово))
    return True


перевірити_рангові_ключі()


def сітка(обмежена=None):
    """Повний декартів добуток сітки → набори параметрів пулу."""
    осі = обмежена or СІТКА
    набори = [{}]
    for імʼя, значення in осі:
        набори = [dict(н, **{імʼя: з}) for н in набори for з in значення]
    return [Р.Параметри(рівень_верху=ІНЕРТНИЙ_РІВЕНЬ, **н) for н in набори]


def складність(параметри):
    """Наскільки кандидат відійшов від найпростішого. Менше — простіше."""
    лічба = 0
    for імʼя, просте in ПРОСТІШИЙ.items():
        своє = getattr(параметри, імʼя)
        лічба += 0 if своє == просте else 1
    лічба += 0 if abs(параметри.смуга - 0.30) < 1e-9 else 1
    лічба += 0 if abs(параметри.штраф_іншого_типу - 0.15) < 1e-9 else 1
    return лічба


def _жаккар(a, b):
    a, b = set(a), set(b)
    if not a and not b:
        return 1.0
    return len(a & b) / len(a | b) if (a | b) else 1.0


def поміряти(контекст, кеш, цілі, параметри, карта_типів, карта_попарних):
    """Поведінка ОДНОГО кандидата компаратора на цілях однієї культури.

    Міряється рівно те, що стосується складу порівняння: скільки доказу
    тримає пул, наскільки той самий пул дає друга законна побудова типу,
    наскільки мілкий крок свого сезону. Висота еталона тут не рахується
    взагалі — її просто немає в жодному числі.
    """
    опори, глибини, стабільності = [], [], []
    з_фронтиром, усього = 0, 0
    for ціль in цілі:
        усього += 1
        ключ = (ціль["field"], ціль["season"])
        тип_цілі, типи = карта_типів[ключ]
        пул, опора, крок, _ = Р.пул_цільового_сезону(
            контекст, кеш, ціль, параметри, типи, тип_цілі,
            ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
        if not пул:
            continue
        опори.append(опора["evidence_adjusted_effective_support"])
        глибини.append(Р.ГЛИБИНА.get(крок, len(Р.КАСКАД)))
        поля_канону = sorted(ФР.поля_пулу(пул))
        if len(поля_канону) >= ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ:
            з_фронтиром += 1
        тип2, типи2 = карта_попарних[ключ]
        пул2, _, _, _ = Р.пул_цільового_сезону(
            контекст, кеш, ціль, параметри, типи2, тип2, ТП.ПОПАРНИЙ)
        стабільності.append(_жаккар(поля_канону, ФР.поля_пулу(пул2)))
    return {
        "targets": усього,
        "rows_with_pool": len(опори),
        "rows_with_frontier": з_фронтиром,
        ТАЙБРЕЙК_ПОКРИТТЯ: (round(з_фронтиром / усього, 6) if усього else 0.0),
        "evidence_adjusted_peer_support": (round(st.mean(опори), 6)
                                           if опори else 0.0),
        "comparator_membership_stability": (round(st.mean(стабільності), 6)
                                            if стабільності else 0.0),
        "same_season_fallback_depth_mean": (round(st.mean(глибини), 6)
                                            if глибини else float(
                                                len(Р.КАСКАД))),
        "peer_membership_sensitivity": None,
        "complexity": складність(параметри),
        "measured_on": "same-season qualifying peer pools only",
        "frontier_height_measured": False,
    }


def чутливість_складу(контекст, кеш, цілі, параметри, карта_типів):
    """Наскільки склад пулу тримається при РОЗУМНОМУ збуренні НЕ-`q` параметрів.

    Нуль означає, що сусідні значення смуги й воріт доказу дають той самий
    склад порівняння. Велике число означає, що склад тримається на точному
    значенні параметра, і довіряти такому компаратору не можна.
    """
    базові = {}
    for ціль in цілі:
        ключ = (ціль["field"], ціль["season"])
        тип_цілі, типи = карта_типів[ключ]
        пул, _, _, _ = Р.пул_цільового_сезону(
            контекст, кеш, ціль, параметри, типи, тип_цілі,
            ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
        базові[ключ] = sorted(ФР.поля_пулу(пул)) if пул else []
    розбіжності = []
    for імʼя, крок in ЗБУРЕННЯ:
        for знак in (-1, 1):
            зсунуті = параметри.копія(
                **{імʼя: max(getattr(параметри, імʼя) + знак * крок, 0.01)})
            збіги = []
            for ціль in цілі:
                ключ = (ціль["field"], ціль["season"])
                тип_цілі, типи = карта_типів[ключ]
                пул, _, _, _ = Р.пул_цільового_сезону(
                    контекст, кеш, ціль, зсунуті, типи, тип_цілі,
                    ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
                збіги.append(_жаккар(базові[ключ],
                                     ФР.поля_пулу(пул) if пул else []))
            розбіжності.append(1.0 - st.mean(збіги) if збіги else 1.0)
    return round(max(розбіжності), 6) if розбіжності else 1.0


def допущений(оцінка):
    """Межі ОБЧИСЛЮВАНОСТІ. Жодна з них не є метрикою `q` чи грошей."""
    if оцінка["rows_with_frontier"] < ДОПУСК["min_rows_with_frontier"]:
        return False, "TOO_FEW_ROWS_WITH_EMPIRICAL_FRONTIER"
    if (оцінка["evidence_adjusted_peer_support"]
            < ДОПУСК["min_mean_evidence_support"]):
        return False, "COMPARATOR_EVIDENCE_SUPPORT_TOO_THIN"
    return True, None


def _парето(оцінки):
    """Фронт недомінованих кандидатів на ОГОЛОШЕНОМУ векторі. Без ваг і балів."""
    def вектор(о):
        return tuple(НАПРЯМОК[к] * (о[к] if о[к] is not None else 1e9)
                     for к in РАНГОВІ_КЛЮЧІ)
    фронт = []
    for і, о in enumerate(оцінки):
        v = вектор(о)
        домінований = False
        for j, інша in enumerate(оцінки):
            if і == j:
                continue
            u = вектор(інша)
            if all(x <= y for x, y in zip(u, v)) and any(
                    x < y for x, y in zip(u, v)):
                домінований = True
                break
        if not домінований:
            фронт.append(і)
    return фронт


def _лексикографічно(пари):
    """Оголошений порядок, далі покриття, далі сам кортеж параметрів."""
    def ключ(пара):
        п, о = пара
        основа = tuple(НАПРЯМОК[к] * round(о[к] if о[к] is not None else 1e9, 6)
                       for к in РАНГОВІ_КЛЮЧІ)
        # Покриття — ТІЛЬКИ тут, і тільки як tie-break.
        return основа + (-round(о[ТАЙБРЕЙК_ПОКРИТТЯ], 6),
                         json.dumps(п.як_словник(), sort_keys=True,
                                    ensure_ascii=False))
    return sorted(пари, key=ключ)


def обрати(контекст, кеш, цілі, карта_типів, карта_попарних, набори=None):
    """Системна рекомендація початкового профілю компаратора.

    Процедура та сама, що в ухваленому калібруванні: тверді межі → Pareto на
    оголошеному векторі → чутливість складу для членів фронту →
    лексикографічний добір → покриття як останній tie-break → кортеж
    параметрів як остаточний детермінований розвʼязувач нічиїх.
    """
    кандидати = набори if набори is not None else сітка()
    оцінки, відмови = [], {}
    for параметри in кандидати:
        оцінка = поміряти(контекст, кеш, цілі, параметри, карта_типів,
                          карта_попарних)
        ок, чому = допущений(оцінка)
        if ок:
            оцінки.append((параметри, оцінка))
        else:
            відмови[чому] = відмови.get(чому, 0) + 1
    звіт = {"method_version": ВЕРСІЯ_МЕТОДУ, "grain": ЗЕРНО,
            "candidate_space_size": len(кандидати),
            "admissible_candidates": len(оцінки),
            "rejection_reasons": dict(sorted(відмови.items())),
            "ranking_keys": list(РАНГОВІ_КЛЮЧІ),
            "coverage_role": "final tie-break only",
            "q_metric_is_ranking_key": False,
            "optimises_yield_gap": False,
            "optimises_frontier_height": False,
            "optimises_money": False,
            "optimises_q_calibration": False,
            "per_field_tuning": False}
    if not оцінки:
        звіт.update({"outcome": НЕ_РЕКОМЕНДОВАНО,
                     "profile_state": НЕ_ПРИЙНЯТИЙ,
                     "not_accepted_reason": НЕМАЄ_ДОПУЩЕНИХ,
                     "pareto_front_size": 0,
                     "canonical_comparator_allowed": False})
        return Р.Параметри(**ДЕФОЛТ), None, звіт
    фронт = _парето([о for _, о in оцінки])
    фінал = []
    for місце in фронт:
        параметри, оцінка = оцінки[місце]
        оцінка = dict(оцінка)
        оцінка["peer_membership_sensitivity"] = чутливість_складу(
            контекст, кеш, цілі, параметри, карта_типів)
        фінал.append((параметри, оцінка))
    упорядковані = _лексикографічно(фінал)
    переможець, найкраща = упорядковані[0]
    звіт.update({
        "outcome": РЕКОМЕНДОВАНО,
        "profile_state": ПРИЙНЯТИЙ,
        "not_accepted_reason": None,
        "pareto_front_size": len(фронт),
        "canonical_comparator_allowed": True,
        "selected_metrics": найкраща,
        "pareto_front_metrics": [{"parameters": п.публічно(), "metrics": о}
                                 for п, о in упорядковані[:8]],
    })
    return переможець, найкраща, звіт


class Профіль:
    """Версійований профіль компаратора `господарство × культура`.

    Канонічне число НЕ МОЖЕ існувати без профілю, який обрав його peer-поля:
    саме тому цей обʼєкт має власний ідентифікатор, власну версію й власний
    стан, окремі від `q`-профілю.
    """

    __slots__ = ("farm_id", "crop", "параметри", "data_snapshot_id",
                 "рекомендація", "оцінка", "status", "profile_state",
                 "comparator_profile_version", "parameter_set_id")

    def __init__(self, farm_id, crop, параметри, data_snapshot_id,
                 рекомендація=None, оцінка=None, версія=1,
                 status=ПОЧАТКОВИЙ):
        self.farm_id = farm_id
        self.crop = crop
        self.параметри = параметри
        self.data_snapshot_id = data_snapshot_id
        self.рекомендація = рекомендація or {}
        self.оцінка = оцінка
        self.status = status
        self.comparator_profile_version = версія
        self.parameter_set_id = hashlib.sha256(json.dumps(
            параметри.як_словник(), sort_keys=True,
            ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        self.profile_state = self.рекомендація.get("profile_state",
                                                   НЕ_ПРИЙНЯТИЙ)

    @property
    def comparator_profile_id(self):
        return "%s::%s::comparator::%s" % (self.farm_id, self.crop,
                                           self.parameter_set_id)

    @property
    def канонічний_дозволено(self):
        return self.profile_state == ПРИЙНЯТИЙ

    def ідентичність(self):
        """Те, без чого канонічне число не має права існувати."""
        return {
            "empirical_comparator_profile_id": self.comparator_profile_id,
            "empirical_comparator_profile_version":
                self.comparator_profile_version,
            "empirical_comparator_profile_state": self.profile_state,
            "empirical_comparator_profile_status": self.status,
            "empirical_comparator_method_version": "%s · %s" % (
                ВЕРСІЯ_МЕТОДУ, СХ.ВЕРСІЯ_МЕТОДУ),
            "empirical_comparator_parameters": self.параметри.публічно(),
            "empirical_comparator_grain": ЗЕРНО,
        }

    def як_словник(self):
        return {**self.ідентичність(),
                "data_snapshot_id": self.data_snapshot_id,
                "system_recommendation": self.рекомендація,
                "selected_metrics": self.оцінка,
                "selected_by_q_calibration": False,
                "selected_by_reference_magnitude": False,
                "selected_by_money": False}


def рекомендувати(контекст, кеш, культура, цілі, карта_типів, карта_попарних,
                  набори=None, попередня_версія=None):
    """Повний цикл: виміряти кандидатів, обрати, зібрати версійований профіль."""
    параметри, оцінка, звіт = обрати(контекст, кеш, цілі, карта_типів,
                                     карта_попарних, набори)
    версія = (попередня_версія + 1) if попередня_версія else 1
    return Профіль(контекст.farm_id, культура, параметри, контекст.знімок,
                   звіт, оцінка, версія)


def специфікація():
    return {
        "method_version": ВЕРСІЯ_МЕТОДУ,
        "grain": ЗЕРНО,
        "role": "selects WHO is compared with WHOM; never HOW HIGH the "
                "reference is",
        "candidate_axes": [імʼя for імʼя, _ in СІТКА],
        "upper_level_is_an_axis": False,
        "ranking_keys": list(РАНГОВІ_КЛЮЧІ),
        "coverage_role": "final tie-break only",
        "admissibility_bounds": dict(ДОПУСК),
        "perturbation_axes": [імʼя for імʼя, _ in ЗБУРЕННЯ],
        "q_metric_is_ranking_key": False,
        "optimises_yield_gap": False,
        "optimises_frontier_height": False,
        "optimises_money": False,
        "optimises_q_calibration": False,
        "per_field_tuning": False,
    }
