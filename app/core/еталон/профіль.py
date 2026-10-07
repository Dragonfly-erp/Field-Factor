# -*- coding: utf-8 -*-
"""Профіль еталона `ГОСПОДАРСТВО × КУЛЬТУРА` — життєвий цикл і рекомендація.

`DEC-031` закріпив зерно калібрування: **господарство × культура**. Профіль
одного господарства не стає автоматично профілем іншого; профіль кукурудзи не
стає профілем ріпаку. Вільне налаштування поле-за-полем не підтримується.

ЖИТТЄВИЙ ЦИКЛ:

    INITIAL / NOT YET CALIBRATED   активний, працювати можна,
                                   але вихід MUST NOT називати CALIBRATED
    CALIBRATED v1 → v2 → v3 …      лише через явне ухвалення консультантом

Тут реалізовано рівно перший стан і технічну готовність до другого. UI
Кабінету консультанта, Calibration Wizard і сезонна автоматизація — НЕ тут.

СИСТЕМНА РЕКОМЕНДАЦІЯ початкового набору параметрів — детермінований
обмежений пошук по оголошеній сітці кандидатів. Кандидати є кандидатами
КАЛІБРУВАННЯ, а не політикою Власника.

ЧОГО ПОШУК НЕ ОПТИМІЗУЄ (§10 ТЗ і §9.8 авторитету):

    не найбільший Yield Gap
    не найбільшу історичну втрату
    не найбільший еталон
    не найменший результат клієнта
    не найкращий вигляд екрана 03

Перелік ранжувальних ключів оголошений поіменно (`РАНГОВІ_КЛЮЧІ`) і
перевіряється машиною: величина розриву до нього не входить і входити не
може. Звичайна передбачувальна MAE теж не є мірилом: спостережений урожай
НЕ є спостереженим досяжним контрфактом, тому вибір багатокритеріальний,
Pareto-подібний, із детермінованим лексикографічним доборм.
"""
import datetime
import hashlib
import json
import statistics as st

from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ

ВЕРСІЯ_МЕТОДУ = "farm-crop-profile/1.0.0"

ПОЧАТКОВИЙ = "INITIAL_NOT_YET_CALIBRATED"
КАЛІБРОВАНИЙ = "CALIBRATED"
НЕ_РЕКОМЕНДОВАНО = "CALIBRATION_NOT_RECOMMENDED_INITIAL_DEFAULT_ACTIVE"

# Сітка кандидатів. 2 · 2 · 4 · 2 · 2 · 2 · 2 = 256 наборів на культуру.
# Порядок перебору оголошений і стабільний: відтворюваність не випадкова.
СІТКА = (
    ("набір_ваг", ("structural_dominant_A", "structural_dominant_rotation_B")),
    ("estimator", (Р.КВАНТИЛЬ, Р.ВЕРХНЯ_МАСА)),
    ("рівень_верху", (0.75, 0.80, 0.85, 0.90)),
    ("смуга", (0.30, 0.45)),
    ("мін_опора", (3.0, 5.0)),
    ("власна_сила", (0.0, 0.3)),
    ("штраф_іншого_типу", (0.15, 0.30)),
)

# Найпростіший кандидат сітки — проти нього міряється «складність».
ПРОСТІШИЙ = {"estimator": Р.КВАНТИЛЬ, "власна_сила": 0.0,
             "мін_опора": 3.0, "набір_ваг": "structural_dominant_A"}

# Набір за замовчуванням, коли жоден кандидат не допущений. Це НЕ калібрування
# і так не називається: `DO NOT INVENT CALIBRATION` (`DEC-031`).
ДЕФОЛТ = {"набір_ваг": "structural_dominant_A", "estimator": Р.КВАНТИЛЬ,
          "рівень_верху": 0.80, "смуга": 0.35, "мін_опора": 3.0,
          "власна_сила": 0.0, "штраф_іншого_типу": 0.20}

# Межі допуску кандидата. Реалізаційні, версійовані, інспектовні.
ДОПУСК = {
    "min_coverage": 0.50,
    "min_established_targets": 5,
    "upper_coverage_band": (0.70, 0.99),
    "max_overreach_rate": 0.40,
    "min_mean_effective_support": 2.0,
}

# Смуга, у якій верхній орієнтир поводиться як верхній: він мусить стояти
# ВИЩЕ за більшість фактичних результатів, але не вище за всі — інакше це
# не досяжний орієнтир, а стеля, якої ніхто не торкався.
ЦІЛЬОВА_СМУГА_ВЕРХУ = (0.80, 0.95)

# Ключі, за якими ранжуються кандидати. Перелік закритий. Величини розриву,
# недобору, еталона чи «результату клієнта» в ньому немає.
РАНГОВІ_КЛЮЧІ = (
    "upper_coverage_band_penalty",   # як верх поводиться як верх
    "parameter_sensitivity",         # чутливість до малої зміни параметрів
    "complexity",                    # простіше за інших рівних
    "mean_effective_support",        # опора peer-полів (більше — краще)
    "fallback_depth_mean",           # глибина fallback (менше — краще)
    "overreach_rate",                # надмір / недосяжний орієнтир
    "season_instability",            # стійкість між сезонами
    "coverage",                      # покриття (більше — краще)
)

# Напрямок кожного рангового ключа: +1 — менше краще, −1 — більше краще.
НАПРЯМОК = {"upper_coverage_band_penalty": 1, "parameter_sensitivity": 1,
            "complexity": 1, "mean_effective_support": -1,
            "fallback_depth_mean": 1, "overreach_rate": 1,
            "season_instability": 1, "coverage": -1}

# Порядок лексикографічного добору серед Pareto-фронту. Оголошений, стабільний.
ПОРЯДОК_ДОБОРУ = ("upper_coverage_band_penalty", "parameter_sensitivity",
                  "complexity", "mean_effective_support", "fallback_depth_mean",
                  "overreach_rate", "season_instability", "coverage")


def кандидати():
    """Усі набори сітки в оголошеному порядку. Детерміновано, без випадковості."""
    вихід = [{}]
    for імʼя, значення in СІТКА:
        наступне = []
        for частковий in вихід:
            for v in значення:
                наступне.append({**частковий, імʼя: v})
        вихід = наступне
    for набір in вихід:
        СХ.перевірити_ваги(СХ.НАБОРИ_ВАГ[набір["набір_ваг"]])
    return [Р.Параметри(**набір) for набір in вихід]


def складність(параметри):
    """Скільки механізмів кандидат вмикає поверх найпростішого."""
    лічба = 0
    лічба += 1 if параметри.estimator != ПРОСТІШИЙ["estimator"] else 0
    лічба += 1 if параметри.власна_сила > 0 else 0
    лічба += 1 if параметри.мін_опора != ПРОСТІШИЙ["мін_опора"] else 0
    лічба += 1 if параметри.набір_ваг != ПРОСТІШИЙ["набір_ваг"] else 0
    return лічба


def _смуга_штраф(значення, смуга):
    низ, верх = смуга
    if значення is None:
        return 1.0
    if значення < низ:
        return низ - значення
    if значення > верх:
        return значення - верх
    return 0.0


def оцінити_кандидата(контекст, кеш, цілі, параметри, типи_цілей):
    """Поведінка одного кандидата на всіх завершених цілях культури.

    Міряємо поводження ВЕРХНЬОГО ОРІЄНТИРА, виключення цілі, опору, fallback,
    стійкість і надмір. Не міряємо «наскільки більший розрив».
    """
    встановлені, глибини, опори = 0, [], []
    верх_покрив, надмір, надмір_надлишок = 0, 0, []
    за_сезоном = {}
    for ціль in цілі:
        тип_цілі, типи = типи_цілей[(ціль["field"], ціль["season"])]
        результат = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи)
        глибини.append(результат["fallback_depth"])
        if not результат["established"]:
            continue
        встановлені += 1
        опори.append(результат["effective_peer_support"])
        еталон = результат["reference_c_ha"]
        факт = ціль["yield_c_ha"]
        верх_покрив += 1 if факт <= еталон else 0
        надмір += 1 if результат["upper_at_sample_max"] else 0
        пул = [п["row"]["yield_c_ha"] for п in результат["pool"]]
        if пул:
            найбільший = max(пул)
            надмір_надлишок.append(max(0.0, еталон / найбільший - 1.0)
                                   if найбільший > 0 else 0.0)
        за_сезоном.setdefault(ціль["season"], []).append(
            (факт - еталон) / еталон if еталон else None)
    усього = len(цілі)
    покриття = встановлені / усього if усього else 0.0
    покриття_верху = (верх_покрив / встановлені) if встановлені else None
    сезонні = [st.median([x for x in значення if x is not None])
               for значення in за_сезоном.values()
               if any(x is not None for x in значення)]
    return {
        "targets": усього,
        "established": встановлені,
        "coverage": round(покриття, 6),
        "upper_coverage": (round(покриття_верху, 6)
                           if покриття_верху is not None else None),
        "upper_coverage_band_penalty": round(
            _смуга_штраф(покриття_верху, ЦІЛЬОВА_СМУГА_ВЕРХУ), 6),
        "overreach_rate": round(надмір / встановлені, 6) if встановлені else 1.0,
        "overreach_excess_mean": (round(st.mean(надмір_надлишок), 6)
                                  if надмір_надлишок else None),
        "fallback_depth_mean": round(st.mean(глибини), 6) if глибини else None,
        "mean_effective_support": round(st.mean(опори), 6) if опори else 0.0,
        "season_instability": (round(st.pstdev(сезонні), 6)
                               if len(сезонні) >= 2 else 0.0),
        "complexity": складність(параметри),
        "parameter_sensitivity": None,
    }


def допущений(оцінка):
    """Тверді межі допуску. Недопущений кандидат у Pareto-фронт не йде."""
    if оцінка["established"] < ДОПУСК["min_established_targets"]:
        return False, "TOO_FEW_ESTABLISHED_TARGETS"
    if оцінка["coverage"] < ДОПУСК["min_coverage"]:
        return False, "COVERAGE_BELOW_ADMISSIBILITY"
    низ, верх = ДОПУСК["upper_coverage_band"]
    якщо = оцінка["upper_coverage"]
    if якщо is None or not (низ <= якщо <= верх):
        return False, "UPPER_REFERENCE_DOES_NOT_BEHAVE_AS_UPPER"
    if оцінка["overreach_rate"] > ДОПУСК["max_overreach_rate"]:
        return False, "REFERENCE_OVERREACH_TOO_FREQUENT"
    if оцінка["mean_effective_support"] < ДОПУСК["min_mean_effective_support"]:
        return False, "EFFECTIVE_PEER_SUPPORT_TOO_THIN"
    return True, None


def _вектор(оцінка, ключі):
    вихід = []
    for к in ключі:
        значення = оцінка.get(к)
        if значення is None:
            # Невідоме не вдає добре: воно отримує найгірше місце.
            вихід.append(float("inf"))
            continue
        вихід.append(НАПРЯМОК[к] * float(значення))
    return tuple(вихід)


def парето(оцінки, ключі):
    """Pareto-фронт на оголошеному векторі мінімізації. Без ваг і без балів."""
    вектори = [_вектор(о, ключі) for о in оцінки]
    фронт = []
    for і, va in enumerate(вектори):
        домінують = False
        for j, vb in enumerate(вектори):
            if і == j:
                continue
            if all(b <= a for a, b in zip(va, vb)) and any(
                    b < a for a, b in zip(va, vb)):
                домінують = True
                break
        if not домінують:
            фронт.append(і)
    return фронт


def чутливість_кандидата(контекст, кеш, цілі, параметри, типи_цілей):
    """Середня відносна зміна еталона в детермінованому околі параметрів.

    Рахується ЛИШЕ для членів Pareto-фронту: на всій сітці це був би
    пʼятикратний перерахунок господарства без нового знання.
    """
    сусіди = Р.сусідні_параметри(параметри)
    зміни = []
    for ціль in цілі:
        тип_цілі, типи = типи_цілей[(ціль["field"], ціль["season"])]
        база = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи)
        if not база["established"]:
            continue
        значення = []
        for сусід in сусіди:
            поруч = Р.оцінити(контекст, кеш, ціль, сусід, тип_цілі, типи)
            if поруч["established"]:
                значення.append(поруч["reference_c_ha"])
        if len(значення) >= 2:
            зміни.append((max(значення) - min(значення))
                         / база["reference_c_ha"])
    return round(st.mean(зміни), 6) if зміни else None


def вибрати(контекст, кеш, цілі, типи_цілей, набори=None):
    """Системна рекомендація початкового набору. Детермінована й описана.

    Правило вибору:

        1. тверді межі допуску              → недопущені відпадають
        2. Pareto-фронт на оголошеному векторі (без балів і ваг)
        3. чутливість параметрів для членів фронту
        4. лексикографічний добір у ОГОЛОШЕНОМУ порядку `ПОРЯДОК_ДОБОРУ`
        5. остаточний tie-break — відсортований кортеж самих параметрів

    Крок 5 потрібен для повної відтворюваності: два кандидати з однаковими
    числами не мають права вибиратись «як вийде».
    """
    набори = list(набори if набори is not None else кандидати())
    оцінки, відмови = [], {}
    for параметри in набори:
        оцінка = оцінити_кандидата(контекст, кеш, цілі, параметри, типи_цілей)
        ок, чому = допущений(оцінка)
        if ок:
            оцінки.append((параметри, оцінка))
        else:
            відмови[чому] = відмови.get(чому, 0) + 1
    звіт = {
        "candidate_space_size": len(набори),
        "candidate_grid": {імʼя: list(значення) for імʼя, значення in СІТКА},
        "admissibility_bounds": {**ДОПУСК,
                                 "upper_coverage_band": list(
                                     ДОПУСК["upper_coverage_band"])},
        "admissible_candidates": len(оцінки),
        "rejection_reasons": dict(sorted(відмови.items())),
        "ranking_keys": list(РАНГОВІ_КЛЮЧІ),
        "tie_break_order": list(ПОРЯДОК_ДОБОРУ),
        "objective_maximises_yield_gap": False,
        "objective_uses_prediction_mae_alone": False,
        "selection_procedure": "hard admissibility → Pareto front → "
                               "parameter sensitivity → declared lexicographic "
                               "tie-break → parameter tuple tie-break",
        "method_version": ВЕРСІЯ_МЕТОДУ,
    }
    if not оцінки:
        звіт["outcome"] = НЕ_РЕКОМЕНДОВАНО
        звіт["pareto_front_size"] = 0
        return Р.Параметри(**ДЕФОЛТ), None, звіт
    фронт = парето([о for _, о in оцінки], РАНГОВІ_КЛЮЧІ)
    звіт["pareto_front_size"] = len(фронт)
    фінал = []
    for індекс in фронт:
        параметри, оцінка = оцінки[індекс]
        оцінка = dict(оцінка)
        оцінка["parameter_sensitivity"] = чутливість_кандидата(
            контекст, кеш, цілі, параметри, типи_цілей)
        фінал.append((параметри, оцінка))
    фінал.sort(key=lambda пара: (
        tuple(НАПРЯМОК[к] * (пара[1].get(к)
                             if пара[1].get(к) is not None else float("inf"))
              for к in ПОРЯДОК_ДОБОРУ),
        json.dumps(пара[0].як_словник(), sort_keys=True, ensure_ascii=False)))
    обраний, оцінка = фінал[0]
    звіт["outcome"] = "SYSTEM_RECOMMENDED_INITIAL_PROFILE"
    звіт["pareto_front_metrics"] = [
        {"parameters": п.публічно(), "metrics": о} for п, о in фінал[:8]]
    return обраний, оцінка, звіт


class Профіль:
    """Активний профіль `господарство × культура`. Версійований, привʼязаний.

    Жоден результат не існує без цієї ідентичності: інакше після появи `v2`
    не було б як відтворити число, пораховане під `v1`.
    """

    __slots__ = ("farm_id", "crop", "reference_profile_id",
                 "reference_profile_version", "reference_method_version",
                 "parameter_set_id", "parameter_set_version", "data_snapshot_id",
                 "calculated_at", "status", "параметри", "рекомендація",
                 "оцінка", "попередня_версія")

    def __init__(self, farm_id, crop, параметри, data_snapshot_id,
                 рекомендація, оцінка, версія=1, status=ПОЧАТКОВИЙ,
                 попередня_версія=None, calculated_at=None):
        self.farm_id = farm_id
        self.crop = crop
        self.параметри = параметри
        self.data_snapshot_id = data_snapshot_id
        self.рекомендація = рекомендація
        self.оцінка = оцінка
        self.reference_profile_version = версія
        self.reference_method_version = "%s · %s · %s" % (
            Р.ВЕРСІЯ_МЕТОДУ, СХ.ВЕРСІЯ_МЕТОДУ, ВЕРСІЯ_МЕТОДУ)
        self.parameter_set_id = hashlib.sha256(json.dumps(
            параметри.як_словник(), sort_keys=True,
            ensure_ascii=False).encode("utf-8")).hexdigest()[:16]
        self.parameter_set_version = "%s/v%d" % (self.parameter_set_id, версія)
        self.reference_profile_id = "%s::%s::%s" % (
            farm_id, crop, self.parameter_set_id)
        self.status = status
        self.попередня_версія = попередня_версія
        self.calculated_at = calculated_at or datetime.datetime.now(
            datetime.timezone.utc).isoformat()

    @property
    def калібрований(self):
        return self.status == КАЛІБРОВАНИЙ

    def ідентичність(self):
        """Мінімальний набір, до якого мусить зводитися кожен результат."""
        return {"farm_id": self.farm_id, "crop": self.crop,
                "reference_profile_id": self.reference_profile_id,
                "reference_profile_version": self.reference_profile_version,
                "reference_method_version": self.reference_method_version,
                "parameter_set_id": self.parameter_set_id,
                "parameter_set_version": self.parameter_set_version,
                "data_snapshot_id": self.data_snapshot_id,
                "calculated_at": self.calculated_at,
                "status": self.status}

    def як_словник(self):
        return {**self.ідентичність(),
                "calibration_grain": "FARM × CROP",
                "field_by_field_tuning_supported": False,
                "parameters": self.параметри.публічно(),
                "system_recommendation": self.рекомендація,
                "recommended_candidate_metrics": self.оцінка,
                "previous_profile_version": self.попередня_версія,
                "may_call_itself_calibrated": self.калібрований,
                "governance": ["SYSTEM RECOMMENDATION", "GUIDED VALIDATION",
                               "CONSULTANT REVIEW", "CONSULTANT APPROVAL",
                               "FROZEN FARM × CROP PROFILE VERSION"]}

    def __repr__(self):
        return "Профіль(%s × %s, v%d, %s)" % (
            self.farm_id, self.crop, self.reference_profile_version,
            self.status)


def рекомендувати(контекст, кеш, культура, цілі, типи_цілей, набори=None):
    """Початковий профіль `господарство × культура` за системною рекомендацією.

    Статус лишається `INITIAL / NOT YET CALIBRATED`. Профіль МОЖЕ віддавати
    еталони там, де опора достатня, але НЕ МОЖЕ називати себе `CALIBRATED`
    (`DEC-031`).
    """
    параметри, оцінка, звіт = вибрати(контекст, кеш, цілі, типи_цілей, набори)
    return Профіль(контекст.farm_id, культура, параметри, контекст.знімок,
                   звіт, оцінка)


ПЕРЕРАХУНОК = "RECALCULATE"
ПЕРЕБАЗУВАННЯ = "REBASE"


def застосувати_версію(збережені, нові, операція=None):
    """Нова версія профілю НЕ МОЖЕ мовчки перезаписати старі результати.

    Історичний перерахунок — ЯВНА операція (`RECALCULATE` / `REBASE`), яка
    зберігає попередній результат і його версію. Без явної операції спроба
    перезапису падає, а не «оновлює».
    """
    if not збережені:
        return {"records": list(нові), "superseded": [], "operation": "INITIAL"}
    стара_версія = {з.get("reference_profile_version") for з in збережені}
    нова_версія = {н.get("reference_profile_version") for н in нові}
    if стара_версія == нова_версія:
        return {"records": list(нові), "superseded": [], "operation": "REFRESH"}
    if операція not in (ПЕРЕРАХУНОК, ПЕРЕБАЗУВАННЯ):
        raise ValueError(
            "нова версія профілю не має права мовчки перезаписати збережені "
            "історичні результати: потрібна явна операція RECALCULATE / REBASE")
    return {"records": list(нові), "superseded": list(збережені),
            "operation": операція,
            "previous_versions": sorted(v for v in стара_версія if v)}
