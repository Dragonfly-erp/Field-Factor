# -*- coding: utf-8 -*-
"""Профіль еталона `ГОСПОДАРСТВО × КУЛЬТУРА` — життєвий цикл і калібрування.

`DEC-031` закріпив зерно калібрування: **господарство × культура**. Профіль
одного господарства не стає автоматично профілем іншого; профіль кукурудзи не
стає профілем ріпаку. Вільне налаштування поле-за-полем не підтримується.

ЖИТТЄВИЙ ЦИКЛ:

    INITIAL / NOT YET CALIBRATED   активний, працювати можна,
                                   але вихід MUST NOT називати CALIBRATED
    CALIBRATED v1 → v2 → v3 …      лише через явне ухвалення консультантом

І ОКРЕМО від циклу — ПРИЙНЯТІСТЬ: профіль, який не пройшов меж допуску або
не тримається поза сезонним згортком, лишається доступним для діагностики,
але канонічної істини не віддає.

R2 · ЩО ТУТ ЗМІНИЛОСЬ ПО СУТІ

Глобальної цільової смуги поводження верху більше НЕМАЄ. R1 тримав
`0,80–0,95` як прихований ярлик, і чутливість показала, що він рухає
P90 недобору на 2,8 т/га — тобто саме той масштаб, який наступний крок
перетворює на гривню. Замість нього:

1. **Канонічний estimator один — зважений умовний квантиль.** У нього є
   інтерпретована калібрувальна властивість: для добре каліброваного `q`
   частка `факт <= еталон` ПОЗА ЗГОРТКОМ мусить бути сумісною з `q`.

2. **`q` калібрується на зерні `господарство × культура`**, і сумісність
   перевіряється скінченновибірковим інтервалом Вілсона, а не ще одним
   декретованим відсотком. Вибірка, на якій калібрувальні стани не
   розрізняються, профілю не дає: `PROFILE NOT ACCEPTED`.

3. **Вкладений сезонний згорток.** Для кожного зовнішнього сезону параметри
   обираються ЛИШЕ з решти сезонів, а поведінка міряється на тому, якого
   вибір не бачив. Нестабільний по згортках `q` профілю не дає.

ЩО НЕ Є МІРИЛОМ. Спостережений урожай не є спостереженим досяжним
контрфактом, тому `q` НІКОЛИ не обирається за похибкою передбачення врожаю.
І жоден ранговий ключ не винагороджує більшого розриву.
"""
import datetime
import hashlib
import json
import math
import statistics as st

from app.core.еталон import рушій as Р
from app.core.еталон import схожість as СХ

ВЕРСІЯ_МЕТОДУ = "farm-crop-profile/1.3.0-r3"

ПОЧАТКОВИЙ = "INITIAL_NOT_YET_CALIBRATED"
КАЛІБРОВАНИЙ = "CALIBRATED"
НЕ_РЕКОМЕНДОВАНО = "CALIBRATION_NOT_RECOMMENDED"
РЕКОМЕНДОВАНО = "SYSTEM_RECOMMENDED_INITIAL_PROFILE"

# ── ПРИЙНЯТІСТЬ ПРОФІЛЮ ─────────────────────────────────────────────────────
ПРИЙНЯТИЙ = "ACCEPTED_SYSTEM_RECOMMENDED"
НЕ_ПРИЙНЯТИЙ = "PROFILE_NOT_ACCEPTED"

# Чому профіль не прийнято.
НЕМАЄ_ДОПУЩЕНИХ = "NO_ADMISSIBLE_CANDIDATE"
МАЛО_СЕЗОНІВ = "SEASON_BLOCKED_VALIDATION_NOT_CREDIBLE"
КАЛІБРУВАННЯ_НЕ_ТРИМАЄ = "OUT_OF_FOLD_QUANTILE_CALIBRATION_FAILED"
КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ = "CALIBRATION_NOT_DISCRIMINATING"
НЕСТАБІЛЬНИЙ_Q = "SELECTED_QUANTILE_UNSTABLE_ACROSS_FOLDS"
Q_НЕ_ІДЕНТИФІКОВАНИЙ = "Q_NOT_IDENTIFIED"

# ── R3 · ІДЕНТИФІКОВНІСТЬ `q` ───────────────────────────────────────────────
# R2 вирішував прийнятість культури порогом на розкид обраних по згортках `q`.
# Поріг був довільний: «IQR ≤ 1 крок» давав 14 рядків, готових до грошей,
# «≤ 2 кроки» — 38, «усі згортки однакові» — нуль. Вибір між ними ніхто не
# валідував, і він ніс економічний наслідок.
#
# R3 цього вибору не робить. Замість порога — МНОЖИНА ПІДТРИМАНИХ `q`:
# кожен рівень сітки перевіряється окремо тим самим ухваленим методом R2
# (вкладений згорток, Вілсон, опора, надмір), і підтриманим стає той, що
# цю перевірку проходить. Ширина множини НЕ вирішує допуску до грошей — вона
# ПОШИРЮЄТЬСЯ на кожен еталон і звужує робастний недобір.
Q_ДОБРЕ = "Q_WELL_IDENTIFIED"
Q_СЛАБКО = "Q_WEAKLY_IDENTIFIED"
Q_НІЯК = Q_НЕ_ІДЕНТИФІКОВАНИЙ

# Межа опису (не допуску): скільки рівнів сітки підтримано. Вона лише дає
# ІМʼЯ ширині й не вирішує ні прийнятності, ні грошей.
ШИРИНА_ДОБРОЇ_ІДЕНТИФІКАЦІЇ = 2

# ── СІТКА КАНДИДАТІВ ────────────────────────────────────────────────────────
# Канонічний estimator не шукається: він один. Шукається рівень `q` та решта
# реалізаційних параметрів. 2 · 5 · 2 · 2 · 2 · 2 · 2 = 320 наборів на культуру.
СІТКА = (
    ("набір_ваг", ("structural_dominant_A", "structural_dominant_rotation_B")),
    ("рівень_верху", (0.70, 0.75, 0.80, 0.85, 0.90)),
    ("смуга", (0.30, 0.45)),
    ("мін_опора", (3.0, 5.0)),
    ("мін_доказ", (1.0, 2.0)),
    # R4 §8. Вісь згорнута: власна траєкторія канонічного еталона не
    # множить, тому шукати її силу більше нема де. Вісь лишається названою,
    # щоб у звітах було видно, що її прибрали свідомо, а не загубили.
    ("власна_сила", (0.0,)),
    ("штраф_іншого_типу", (0.15, 0.30)),
)

# Крок сітки по `q` — потрібен і для перевірки стабільності між згортками,
# і для чутливості «±один крок» після калібрування.
КРОК_Q = 0.05

# Найпростіший кандидат сітки — проти нього міряється «складність».
ПРОСТІШИЙ = {"власна_сила": 0.0, "мін_опора": 3.0, "мін_доказ": 1.0,
             "набір_ваг": "structural_dominant_A"}

# Набір за замовчуванням, коли жоден кандидат не допущений. Це НЕ калібрування
# і так не називається: `DO NOT INVENT CALIBRATION` (`DEC-031`).
ДЕФОЛТ = {"набір_ваг": "structural_dominant_A",
          "estimator": Р.КАНОНІЧНИЙ_ESTIMATOR, "рівень_верху": 0.80,
          "смуга": 0.35, "мін_опора": 3.0, "мін_доказ": 1.0,
          "власна_сила": 0.0, "штраф_іншого_типу": 0.20}

# ── КАЛІБРУВАННЯ КВАНТИЛЯ ───────────────────────────────────────────────────
# Сумісність спостереженої частки `факт <= еталон` із номінальним `q`
# перевіряється інтервалом Вілсона. Це скінченновибірковий діагностичний
# інструмент, а не новий декретований відсоток.
Z_ВІЛСОНА = 1.96          # двобічні 95 %
МІН_РЯДКІВ_ДЛЯ_КАЛІБРУВАННЯ = 10
# Ширший за це інтервал означає, що вибірка калібрувальних станів НЕ
# РОЗРІЗНЯЄ: на ній і 0,70, і 0,90 виглядали б однаково сумісними.
МАКС_ШИРИНА_ІНТЕРВАЛУ = 0.35

# Межі допуску судять ПОВЕДІНКУ кандидата, а не кількість рядків, які він
# встиг покрити. Підлоги покриття тут свідомо немає.
ДОПУСК = {
    "min_canonical_rows": 5,
    "max_overreach_rate": 0.40,
    "min_mean_effective_support": 2.0,
    "requires_quantile_calibration_compatible": True,
    "requires_calibration_discriminating": True,
    "raw_cross_season_canonical_rows_allowed": 0,
    "coverage_floor_intentionally_absent": True,
    "global_upper_coverage_band": None,
}

# Межі ВКЛАДЕНОЇ сезонної валідації.
СЕЗОННИЙ_ДОПУСК = {
    "min_credible_folds": 3,
    "min_fold_targets": 5,
    # R3. Порога на розкид `q` тут НЕМАЄ і не буде. Розкид обраних по
    # згортках значень лишається ДІАГНОСТИКОЮ; прийнятність вирішує
    # непорожня множина підтриманих `q`, а невизначеність рівня
    # поширюється на кожен еталон (див. `підтримані_q`).
    "max_selected_q_iqr": None,
    "q_spread_is_acceptance_authority": False,
    "final_q_must_lie_within_fold_range": False,
    "requires_pooled_oof_calibration": True,
}

# Ключі, за якими ранжуються кандидати. Перелік закритий. Величини розриву,
# недобору, еталона чи «результату клієнта» в ньому немає.
РАНГОВІ_КЛЮЧІ = (
    "quantile_calibration_error",    # чи поводиться `q` як `q`
    "parameter_sensitivity",         # чутливість до малої зміни параметрів
    "complexity",                    # простіше за інших рівних
    "mean_effective_support",        # доказова опора (більше — краще)
    "fallback_depth_mean",           # глибина fallback (менше — краще)
    "overreach_rate",                # надмір / недосяжний орієнтир
    "season_instability",            # стійкість між сезонами
    "coverage",                      # покриття (більше — краще)
)

НАПРЯМОК = {"quantile_calibration_error": 1, "parameter_sensitivity": 1,
            "complexity": 1, "mean_effective_support": -1,
            "fallback_depth_mean": 1, "overreach_rate": 1,
            "season_instability": 1, "coverage": -1}

ПОРЯДОК_ДОБОРУ = ("quantile_calibration_error", "parameter_sensitivity",
                  "complexity", "mean_effective_support",
                  "fallback_depth_mean", "overreach_rate",
                  "season_instability", "coverage")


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
    # Канонічний estimator один і в сітці не шукається.
    return [Р.Параметри(estimator=Р.КАНОНІЧНИЙ_ESTIMATOR, **набір)
            for набір in вихід]


def складність(параметри):
    """Скільки механізмів кандидат вмикає поверх найпростішого."""
    лічба = 0
    лічба += 1 if параметри.власна_сила > 0 else 0
    лічба += 1 if параметри.мін_опора != ПРОСТІШИЙ["мін_опора"] else 0
    лічба += 1 if параметри.мін_доказ != ПРОСТІШИЙ["мін_доказ"] else 0
    лічба += 1 if параметри.набір_ваг != ПРОСТІШИЙ["набір_ваг"] else 0
    return лічба


def перцентиль(значення, частка):
    значення = sorted(значення)
    if not значення:
        return None
    місце = (len(значення) - 1) * частка
    низ, верх = int(місце), min(int(місце) + 1, len(значення) - 1)
    доля = місце - низ
    return значення[низ] * (1 - доля) + значення[верх] * доля


# ── калібрування квантиля ───────────────────────────────────────────────────
def вілсон(k, n, z=Z_ВІЛСОНА):
    """Інтервал Вілсона для частки. Скінченна вибірка, без нормального наближення.

    Обрано саме його: на малих `n` і частках, близьких до одиниці, звичайний
    нормальний інтервал виходить за [0; 1] і бреше впевненістю, якої немає.
    """
    if n <= 0:
        return 0.0, 1.0
    p = k / n
    знаменник = 1.0 + z * z / n
    центр = (p + z * z / (2.0 * n)) / знаменник
    напів = z * math.sqrt(p * (1.0 - p) / n + z * z / (4.0 * n * n)) / знаменник
    return max(0.0, центр - напів), min(1.0, центр + напів)


def калібрування(покрито, канонічних, q):
    """Чи поводиться рівень `q` як `q` на цих рядках.

    Повертає спостережену частку, інтервал Вілсона, похибку калібрування й
    два ОКРЕМІ стани: СУМІСНО і РОЗРІЗНЯЄ. Друге важливіше за перше: на шести
    рядках сумісним буде майже все, і саме тому така вибірка профілю не дає.
    """
    if канонічних <= 0 or q is None:
        return {"canonical_rows": канонічних, "covered_rows": покрито,
                "observed_share": None, "nominal_q": q,
                "wilson_low": None, "wilson_high": None, "wilson_width": None,
                "quantile_calibration_error": None, "compatible": False,
                "discriminating": False, "state": КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ,
                "method": "Wilson score interval, two-sided 95%",
                "selected_by_prediction_mae": False}
    частка = покрито / канонічних
    низ, верх = вілсон(покрито, канонічних)
    розрізняє = (канонічних >= МІН_РЯДКІВ_ДЛЯ_КАЛІБРУВАННЯ
                 and (верх - низ) <= МАКС_ШИРИНА_ІНТЕРВАЛУ)
    сумісно = низ <= q <= верх
    return {
        "canonical_rows": канонічних,
        "covered_rows": покрито,
        "observed_share": round(частка, 6),
        "nominal_q": round(q, 6),
        "wilson_low": round(низ, 6),
        "wilson_high": round(верх, 6),
        "wilson_width": round(верх - низ, 6),
        "quantile_calibration_error": round(abs(частка - q), 6),
        "compatible": сумісно,
        "discriminating": розрізняє,
        "state": ("CALIBRATED_WITHIN_FINITE_SAMPLE_UNCERTAINTY"
                  if сумісно and розрізняє else
                  КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ if not розрізняє else
                  КАЛІБРУВАННЯ_НЕ_ТРИМАЄ),
        "method": "Wilson score interval, two-sided 95%",
        "selected_by_prediction_mae": False,
    }


# ── поведінка кандидата, розкладена по сезонах ──────────────────────────────
def метрики_по_сезонах(контекст, кеш, цілі, параметри, типи_цілей):
    """Поведінка одного кандидата, розкладена по сезонах і зводима назад.

    Розклад по сезонах потрібен для ВКЛАДЕНОЇ валідації: щоб вибір параметрів
    для згортка міг користуватись лише рештою сезонів, поведінку кожного
    кандидата треба мати окремо на кожному сезоні.
    """
    відра = {}
    for ціль in цілі:
        тип_цілі, типи = типи_цілей[(ціль["field"], ціль["season"])]
        результат = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи)
        відро = відра.setdefault(ціль["season"], {
            "targets": 0, "canonical": 0, "covered": 0, "overreach": 0,
            "raw_cross_season": 0, "cross_season": 0,
            "depths": [], "supports": [], "ratios": [], "excess": []})
        відро["targets"] += 1
        відро["depths"].append(результат["fallback_depth"])
        if not результат.get("canonical"):
            continue
        if not результат["target_season_compatible"]:
            # Сире міжсезонне обʼєднання канонічним бути не може. Якщо воно
            # тут зʼявилось — це дефект реалізації, і лічильник його покаже.
            відро["raw_cross_season"] += 1
            continue
        if результат["fallback_step"] == Р.КРОК_КРОС_СЕЗОН:
            відро["cross_season"] += 1
        відро["canonical"] += 1
        еталон = результат["reference_c_ha"]
        факт = ціль["yield_c_ha"]
        відро["covered"] += 1 if факт <= еталон else 0
        відро["overreach"] += 1 if результат["upper_at_sample_max"] else 0
        відро["supports"].append(
            результат["support"]["evidence_adjusted_effective_support"])
        відро["ratios"].append((факт - еталон) / еталон if еталон else 0.0)
        пул = [п["value_c_ha"] for п in результат["pool"]]
        найбільший = max(пул) if пул else 0.0
        if найбільший > 0:
            відро["excess"].append(max(0.0, еталон / найбільший - 1.0))
    return відра


def звести(відра, сезони, q, параметри):
    """Поведінка кандидата на заданому наборі сезонів. Зводиться й ділиться."""
    вибрані = [відра[с] for с in сезони if с in відра]
    цілей = sum(в["targets"] for в in вибрані)
    канонічних = sum(в["canonical"] for в in вибрані)
    покрито = sum(в["covered"] for в in вибрані)
    надмір = sum(в["overreach"] for в in вибрані)
    сире = sum(в["raw_cross_season"] for в in вибрані)
    глибини = [г for в in вибрані for г in в["depths"]]
    опори = [о for в in вибрані for о in в["supports"]]
    надлишки = [е for в in вибрані for е in в["excess"]]
    сезонні = [st.median(в["ratios"]) for в in вибрані if в["ratios"]]
    кал = калібрування(покрито, канонічних, q)
    return {
        "seasons": list(сезони),
        "targets": цілей,
        "canonical_rows": канонічних,
        "cross_season_canonical_rows": sum(в["cross_season"] for в in вибрані),
        "raw_cross_season_canonical_rows": сире,
        "coverage": round(канонічних / цілей, 6) if цілей else 0.0,
        "upper_coverage": кал["observed_share"],
        "calibration": кал,
        "quantile_calibration_error": кал["quantile_calibration_error"],
        "overreach_rate": (round(надмір / канонічних, 6)
                           if канонічних else 1.0),
        "overreach_excess_mean": (round(st.mean(надлишки), 6)
                                  if надлишки else None),
        "fallback_depth_mean": round(st.mean(глибини), 6) if глибини else None,
        "mean_effective_support": round(st.mean(опори), 6) if опори else 0.0,
        "mean_effective_support_basis": "evidence_adjusted_effective_support",
        "season_instability": (round(st.pstdev(сезонні), 6)
                               if len(сезонні) >= 2 else 0.0),
        "complexity": складність(параметри),
        "parameter_sensitivity": None,
        "nominal_q": q,
    }


def допущений(оцінка):
    """Тверді межі допуску. Недопущений кандидат у Pareto-фронт не йде."""
    if оцінка["canonical_rows"] < ДОПУСК["min_canonical_rows"]:
        return False, "TOO_FEW_CANONICAL_ROWS"
    if оцінка["raw_cross_season_canonical_rows"]:
        return False, "RAW_CROSS_SEASON_CANONICAL_ROWS"
    кал = оцінка["calibration"]
    if not кал["discriminating"]:
        return False, КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ
    if not кал["compatible"]:
        return False, КАЛІБРУВАННЯ_НЕ_ТРИМАЄ
    if оцінка["overreach_rate"] > ДОПУСК["max_overreach_rate"]:
        return False, "REFERENCE_OVERREACH_TOO_FREQUENT"
    if оцінка["mean_effective_support"] < ДОПУСК["min_mean_effective_support"]:
        return False, "EVIDENCE_SUPPORT_TOO_THIN"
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


def _лексикографічно(пари):
    """Фінальний добір: оголошений порядок, далі сам кортеж параметрів."""
    return sorted(пари, key=lambda пара: (
        tuple(НАПРЯМОК[к] * (пара[1].get(к)
                             if пара[1].get(к) is not None else float("inf"))
              for к in ПОРЯДОК_ДОБОРУ),
        json.dumps(пара[0].як_словник(), sort_keys=True, ensure_ascii=False)))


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
        if not база.get("canonical"):
            continue
        значення = []
        for сусід in сусіди:
            поруч = Р.оцінити(контекст, кеш, ціль, сусід, тип_цілі, типи)
            if поруч.get("canonical"):
                значення.append(поруч["reference_c_ha"])
        if len(значення) >= 2:
            зміни.append((max(значення) - min(значення))
                         / база["reference_c_ha"])
    return round(st.mean(зміни), 6) if зміни else None


def _обрати(набори, відра, сезони, контекст=None, кеш=None, цілі=None,
            типи_цілей=None, з_чутливістю=True):
    """Процедура вибору на заданому наборі сезонів. Детермінована.

        1. тверді межі допуску              → недопущені відпадають
        2. Pareto-фронт на оголошеному векторі (без балів і ваг)
        3. чутливість параметрів для членів фронту
        4. лексикографічний добір у ОГОЛОШЕНОМУ порядку
        5. остаточний tie-break — відсортований кортеж самих параметрів
    """
    оцінки, відмови = [], {}
    for індекс, параметри in enumerate(набори):
        оцінка = звести(відра[індекс], сезони, параметри.рівень_верху,
                        параметри)
        ок, чому = допущений(оцінка)
        if ок:
            оцінки.append((індекс, параметри, оцінка))
        else:
            відмови[чому] = відмови.get(чому, 0) + 1
    if not оцінки:
        return None, None, {"admissible": 0, "rejections": відмови,
                            "pareto_front_size": 0}
    фронт = парето([о for _, _, о in оцінки], РАНГОВІ_КЛЮЧІ)
    фінал = []
    for місце in фронт:
        індекс, параметри, оцінка = оцінки[місце]
        оцінка = dict(оцінка)
        if з_чутливістю and контекст is not None:
            оцінка["parameter_sensitivity"] = чутливість_кандидата(
                контекст, кеш, цілі, параметри, типи_цілей)
        фінал.append((параметри, оцінка, індекс))
    упорядковані = _лексикографічно([(п, о) for п, о, _ in фінал])
    найкращий_п, найкраща_о = упорядковані[0]
    індекс = next(і for п, о, і in фінал if п is найкращий_п)
    return (найкращий_п, найкраща_о,
            {"admissible": len(оцінки), "rejections": відмови,
             "pareto_front_size": len(фронт), "winner_index": індекс,
             "pareto_front_metrics": [{"parameters": п.публічно(),
                                       "metrics": о}
                                      for п, о in упорядковані[:8]]})


# ── вкладена сезонно-блокована валідація ────────────────────────────────────
def вкладена_валідація(набори, відра, сезони):
    """Вкладений leave-one-season-out: вибір НЕ бачить сезону, на якому міряється.

    Для кожного зовнішнього сезону `s`:

        · параметри обираються ЛИШЕ з решти сезонів;
        · переможець згортка міряється на `s`, якого вибір не бачив;
        · записується калібрування квантиля й опора.

    Відтак чесна оцінка калібрування — це ЗВЕДЕНІ по згортках записи, а не
    поведінка фінального профілю на власних даних. Кандидат сам по собі ні до
    чого не підганяється; підганяється ВИБІР, і саме він тут перевіряється.

    Спостережений урожай не видається за істинний досяжний контрфакт: поза
    згортком міряються поводження верху, покриття, опора й fallback.
    """
    згортки, покрито, канонічних, номінали = [], 0, 0, []
    for сезон in сезони:
        інші = [с for с in сезони if с != сезон]
        у_згортку = відра[0].get(сезон, {}).get("targets", 0)
        if у_згортку < СЕЗОННИЙ_ДОПУСК["min_fold_targets"] or not інші:
            згортки.append({"season": сезон, "fold_targets": у_згортку,
                            "state": "FOLD_TOO_SMALL"})
            continue
        переможець, _, звіт = _обрати(набори, відра, інші, з_чутливістю=False)
        if переможець is None:
            згортки.append({"season": сезон, "fold_targets": у_згортку,
                            "state": "NO_IN_FOLD_RECOMMENDATION",
                            "in_fold_rejections": dict(sorted(
                                звіт["rejections"].items()))})
            continue
        поза = звести(відра[звіт["winner_index"]], [сезон],
                      переможець.рівень_верху, переможець)
        покрито += поза["calibration"]["covered_rows"]
        канонічних += поза["calibration"]["canonical_rows"]
        номінали.append((переможець.рівень_верху,
                         поза["calibration"]["canonical_rows"]))
        згортки.append({
            "season": сезон, "fold_targets": у_згортку, "state": "EVALUATED",
            "selected_q": переможець.рівень_верху,
            "in_fold_winner": переможець.публічно(),
            "out_of_fold": {к: поза[к] for к in
                            ("targets", "canonical_rows", "coverage",
                             "upper_coverage", "quantile_calibration_error",
                             "overreach_rate", "mean_effective_support",
                             "fallback_depth_mean",
                             "cross_season_canonical_rows",
                             "raw_cross_season_canonical_rows")},
            "out_of_fold_calibration": поза["calibration"],
        })
    оцінені = [з for з in згортки if з["state"] == "EVALUATED"]
    обрані_q = [з["selected_q"] for з in оцінені]
    вага = sum(n for _, n in номінали)
    зважений_номінал = (sum(q * n for q, n in номінали) / вага
                        if вага else None)
    return {
        "design": "nested leave-one-season-out; parameter selection re-run "
                  "inside each fold on the remaining seasons only, winner "
                  "measured on the untouched season",
        "folds": згортки,
        "credible_folds": len(оцінені),
        "selected_q_by_fold": {str(з["season"]): з["selected_q"]
                               for з in оцінені},
        "distinct_selected_q": sorted(set(обрані_q)),
        "selected_q_spread": (round(max(обрані_q) - min(обрані_q), 6)
                              if обрані_q else None),
        "selected_q_iqr": (round(перцентиль(обрані_q, 0.75)
                                 - перцентиль(обрані_q, 0.25), 6)
                           if обрані_q else None),
        "selected_q_median": (round(st.median(обрані_q), 6)
                              if обрані_q else None),
        "selected_q_range": ([min(обрані_q), max(обрані_q)]
                             if обрані_q else None),
        "pooled_out_of_fold_calibration": калібрування(
            покрито, канонічних, зважений_номінал),
        "pooled_nominal_q_weighted": (round(зважений_номінал, 6)
                                      if зважений_номінал is not None else None),
        "bounds": dict(СЕЗОННИЙ_ДОПУСК),
        "observed_yield_treated_as_counterfactual": False,
        "selected_by_prediction_mae": False,
    }




# ── R3 · множина підтриманих `q` ────────────────────────────────────────────
def _звести_згортки(сезонне):
    """Зведені позазгорткові числа, зважені канонічними рядками згортків."""
    оцінені = [з for з in сезонне["folds"] if з["state"] == "EVALUATED"]
    вага = sum(з["out_of_fold"]["canonical_rows"] for з in оцінені)
    якщо = lambda ключ: (
        sum(з["out_of_fold"][ключ] * з["out_of_fold"]["canonical_rows"]
            for з in оцінені if з["out_of_fold"][ключ] is not None) / вага
        if вага else None)
    return {
        "out_of_fold_canonical_rows": вага,
        "out_of_fold_mean_effective_support": (round(
            якщо("mean_effective_support"), 6) if вага else None),
        "out_of_fold_overreach_rate": (round(якщо("overreach_rate"), 6)
                                       if вага else None),
        "out_of_fold_fallback_depth_mean": (round(
            якщо("fallback_depth_mean"), 6) if вага else None),
        "out_of_fold_raw_cross_season_canonical_rows": sum(
            з["out_of_fold"]["raw_cross_season_canonical_rows"]
            for з in оцінені),
        "out_of_fold_cross_season_canonical_rows": sum(
            з["out_of_fold"]["cross_season_canonical_rows"] for з in оцінені),
    }


def валідація_q(набори, відра, сезони, q):
    """Вкладена перевірка ОДНОГО рівня `q` — методом, ухваленим у R2.

    `q` тримається фіксованим; усередині кожного зовнішнього згортка решта
    параметрів обирається ЛИШЕ з тренувальних сезонів, а поведінка міряється
    на сезоні, якого вибір не бачив. Потім позазгорткові результати зводяться.
    """
    місця = [і for і, п in enumerate(набори)
             if abs(п.рівень_верху - q) < 1e-9]
    if not місця:
        return {"q": q, "supported": False, "reason": "NO_CANDIDATES_AT_Q"}
    сезонне = вкладена_валідація([набори[і] for і in місця],
                                 [відра[і] for і in місця], сезони)
    зведене = _звести_згортки(сезонне)
    кал = сезонне["pooled_out_of_fold_calibration"]
    причина = None
    if сезонне["credible_folds"] < СЕЗОННИЙ_ДОПУСК["min_credible_folds"]:
        причина = МАЛО_СЕЗОНІВ
    elif not кал or not кал["discriminating"]:
        причина = КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ
    elif not кал["compatible"]:
        причина = КАЛІБРУВАННЯ_НЕ_ТРИМАЄ
    elif зведене["out_of_fold_raw_cross_season_canonical_rows"]:
        причина = "RAW_CROSS_SEASON_CANONICAL_ROWS"
    elif (зведене["out_of_fold_mean_effective_support"] is None
          or зведене["out_of_fold_mean_effective_support"]
          < ДОПУСК["min_mean_effective_support"]):
        причина = "EVIDENCE_SUPPORT_TOO_THIN"
    # Нуль надміру — найкращий можливий результат, а не відсутність числа.
    # `0.0 or 1.0` дало б одиницю; та сама пастка хибної нульовості, що
    # колись з'їла смугу типу 0 у дослідному зчитувачі Y1.
    elif (зведене["out_of_fold_overreach_rate"] is None
          or зведене["out_of_fold_overreach_rate"]
          > ДОПУСК["max_overreach_rate"]):
        причина = "REFERENCE_OVERREACH_TOO_FREQUENT"
    return {
        "q": q,
        "supported": причина is None,
        "reason": причина,
        "credible_folds": сезонне["credible_folds"],
        "pooled_out_of_fold_calibration": кал,
        "quantile_calibration_error": (кал or {}).get(
            "quantile_calibration_error"),
        "selected_q_by_fold": сезонне["selected_q_by_fold"],
        **зведене,
        "folds": [{к: з.get(к) for к in ("season", "fold_targets", "state")}
                  for з in сезонне["folds"]],
    }


def підтримані_q(набори, відра, сезони):
    """§3 · множина рівнів `q`, що витримали вкладену позазгорткову перевірку.

    Жодного нового порога на розкид. Рівень або проходить ухвалену перевірку,
    або не проходить — і причина називається.
    """
    рівні = sorted(set(п.рівень_верху for п in набори))
    перевірки = {q: валідація_q(набори, відра, сезони, q) for q in рівні}
    # Підтриманий рівень мусить ще й мати допустимий повносезонний набір
    # НЕ-q параметрів: без нього немає ні центрального числа, ні профілю для
    # поширення невизначеності. Це та сама ухвалена перевірка допуску, а не
    # новий поріг.
    for q, в in перевірки.items():
        if not в["supported"]:
            continue
        місця = [і for і, п in enumerate(набори)
                 if abs(п.рівень_верху - q) < 1e-9]
        переможець, _, _ = _обрати([набори[і] for і in місця],
                                   [відра[і] for і in місця], сезони,
                                   з_чутливістю=False)
        if переможець is None:
            в["supported"] = False
            в["reason"] = "NO_FULL_SEASON_ADMISSIBLE_CANDIDATE"
        else:
            в["full_season_parameters"] = переможець.публічно()
    підтримані = sorted(q for q, в in перевірки.items() if в["supported"])
    ширина = len(підтримані)
    стан = (Q_НІЯК if not підтримані else
            Q_ДОБРЕ if ширина <= ШИРИНА_ДОБРОЇ_ІДЕНТИФІКАЦІЇ else Q_СЛАБКО)
    return {
        "grid": рівні,
        "supported_q_values": підтримані,
        "unsupported_q_values": {str(q): в["reason"]
                                 for q, в in sorted(перевірки.items())
                                 if not в["supported"]},
        "q_min": min(підтримані) if підтримані else None,
        "q_max": max(підтримані) if підтримані else None,
        "q_count": ширина,
        "q_identification_state": стан,
        "width_decides_money": False,
        "spread_threshold_used": None,
        "per_q": {str(q): {к: в[к] for к in в
                           if к not in ("folds", "selected_q_by_fold")}
                  for q, в in sorted(перевірки.items())},
        "selected_q_by_fold_diagnostic": {
            str(q): в.get("selected_q_by_fold")
            for q, в in sorted(перевірки.items())},
    }


# Порядок добору центрального `q`. Оголошений, детермінований, і в ньому
# немає жодної величини розриву, недобору чи грошей.
ПОРЯДОК_ЦЕНТРАЛЬНОГО_Q = ("quantile_calibration_error",
                          "out_of_fold_mean_effective_support",
                          "out_of_fold_fallback_depth_mean")


def центральний_q(множина):
    """§4 · центральний рівень — ЛИШЕ з підтриманої множини.

    Мінімальна позазгорткова похибка калібрування → сильніша доказова опора →
    мілкіший fallback → детермінований tie-break за самим значенням `q`.
    Більший еталон, більший недобір і більше грошей на вибір не впливають.
    """
    підтримані = множина["supported_q_values"]
    if not підтримані:
        return None, None
    рядки = [множина["per_q"][str(q)] for q in підтримані]

    def _чи_немає(значення, замість):
        """`None` — це «немає», а НУЛЬ — це найкращий можливий результат.

        Конструкція `значення or 9.9` перетворювала ідеальну нульову похибку
        калібрування на найгірший можливий ранг. Це та сама пастка хибної
        хибності, що й смуга 0 у Y1, і тут вона знята явною перевіркою.
        """
        return замість if значення is None else значення

    впорядковані = sorted(
        рядки,
        key=lambda в: (
            round(_чи_немає(в["quantile_calibration_error"], 9.9), 6),
            -round(_чи_немає(в["out_of_fold_mean_effective_support"], 0.0), 6),
            round(_чи_немає(в["out_of_fold_fallback_depth_mean"], 9.9), 6),
            в["q"]))
    обраний = впорядковані[0]
    пояснення = {
        "selected_q": обраний["q"],
        "selected_from": підтримані,
        "order": list(ПОРЯДОК_ЦЕНТРАЛЬНОГО_Q) + ["q value"],
        "quantile_calibration_error": обраний["quantile_calibration_error"],
        "out_of_fold_mean_effective_support":
            обраний["out_of_fold_mean_effective_support"],
        "out_of_fold_fallback_depth_mean":
            обраний["out_of_fold_fallback_depth_mean"],
        "runners_up": [{"q": в["q"],
                        "quantile_calibration_error":
                            в["quantile_calibration_error"],
                        "out_of_fold_mean_effective_support":
                            в["out_of_fold_mean_effective_support"]}
                       for в in впорядковані[1:]],
        "chosen_for_bigger_reference_or_money": False,
    }
    return обраний["q"], пояснення


def _вердикт(сезонне, фінальний_q=None):
    """ДІАГНОСТИЧНИЙ вердикт вкладеної валідації змішаного вибору `q`.

    R3 прийнятності ним НЕ вирішує: її вирішує непорожня множина підтриманих
    рівнів `q`. Функція лишається, бо її числа корисні як сигнал, і тому що
    на ній стоять перевірки R2.
    """
    if сезонне["credible_folds"] < СЕЗОННИЙ_ДОПУСК["min_credible_folds"]:
        return МАЛО_СЕЗОНІВ
    кал = сезонне["pooled_out_of_fold_calibration"]
    if not кал or not кал["discriminating"]:
        return КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ
    if not кал["compatible"]:
        return КАЛІБРУВАННЯ_НЕ_ТРИМАЄ
    return ПРИЙНЯТИЙ


def вибрати(контекст, кеш, цілі, типи_цілей, набори=None, сезонно=True):
    """Системна рекомендація початкового профілю `господарство × культура`.

    Повертає `(параметри, оцінка, звіт)`. Звіт несе все, що потрібно, щоб
    рішення можна було перевірити: сітку, межі допуску, причини відмов,
    ранговий вектор, Pareto-фронт, вкладені згортки, обраний `q` по кожному
    згортку й зведене позазгорткове калібрування.
    """
    набори = list(набори if набори is not None else кандидати())
    сезони = sorted({ц["season"] for ц in цілі})
    відра = [метрики_по_сезонах(контекст, кеш, цілі, п, типи_цілей)
             for п in набори]
    звіт = {
        "candidate_space_size": len(набори),
        "candidate_grid": {імʼя: list(значення) for імʼя, значення in СІТКА},
        # R5 §9. Це estimator ЧЕЛЕНДЖЕРА. Канонічним первинним числом
        # він більше не є, і профіль мусить казати це сам про себе.
        "q_challenger_estimator": Р.КАНОНІЧНИЙ_ESTIMATOR,
        "is_canonical_primary_estimator": False,
        "role": "challenger / diagnostic / fallback only",
        "estimators_averaged": False,
        "upper_level_is_global_constant": False,
        "upper_level_calibrated_at": "FARM × CROP",
        "admissibility_bounds": dict(ДОПУСК),
        "calibration_method": {
            "interval": "Wilson score, two-sided 95%",
            "min_rows_to_discriminate": МІН_РЯДКІВ_ДЛЯ_КАЛІБРУВАННЯ,
            "max_interval_width_to_discriminate": МАКС_ШИРИНА_ІНТЕРВАЛУ,
            "selected_by_prediction_mae": False,
        },
        "ranking_keys": list(РАНГОВІ_КЛЮЧІ),
        "tie_break_order": list(ПОРЯДОК_ДОБОРУ),
        "objective_maximises_yield_gap": False,
        "objective_uses_prediction_mae_alone": False,
        "selection_procedure": "hard admissibility → Pareto front → parameter "
                               "sensitivity → declared lexicographic tie-break "
                               "→ parameter tuple tie-break",
        "seasons": сезони,
        "method_version": ВЕРСІЯ_МЕТОДУ,
    }
    # R3 · множина підтриманих `q` рахується завжди: навіть відмова мусить
    # назвати, який рівень чому не підтриманий.
    множина = підтримані_q(набори, відра, сезони)
    звіт["q_support"] = множина
    звіт["q_spread_is_acceptance_authority"] = False
    центр, пояснення = центральний_q(множина)
    звіт["central_q_selection"] = пояснення
    переможець, оцінка, деталі = _обрати(набори, відра, сезони, контекст, кеш,
                                         цілі, типи_цілей)
    звіт["admissible_candidates"] = деталі["admissible"]
    звіт["rejection_reasons"] = dict(sorted(деталі["rejections"].items()))
    звіт["pareto_front_size"] = деталі["pareto_front_size"]
    if переможець is None:
        звіт["outcome"] = НЕ_РЕКОМЕНДОВАНО
        звіт["profile_state"] = НЕ_ПРИЙНЯТИЙ
        звіт["not_accepted_reason"] = НЕМАЄ_ДОПУЩЕНИХ
        звіт["canonical_reference_allowed"] = False
        звіт["season_blocked"] = None
        звіт["selected_q"] = None
        звіт["supported_q_profiles"] = {}
        звіт["supported_parameter_sets"] = []
        return Р.Параметри(**ДЕФОЛТ), None, звіт
    звіт["outcome"] = РЕКОМЕНДОВАНО
    звіт["pareto_front_metrics"] = деталі["pareto_front_metrics"]
    звіт["in_sample"] = оцінка
    звіт["selected_q"] = переможець.рівень_верху
    if not сезонно:
        звіт["season_blocked"] = None
        звіт["profile_state"] = НЕ_ПРИЙНЯТИЙ
        звіт["not_accepted_reason"] = МАЛО_СЕЗОНІВ
        звіт["canonical_reference_allowed"] = False
        звіт["supported_q_profiles"] = {}
        звіт["supported_parameter_sets"] = []
        return переможець, оцінка, звіт
    # Змішаний вибір `q` лишається ДІАГНОСТИКОЮ: його числа корисні, але
    # прийнятності він більше не вирішує.
    сезонне = вкладена_валідація(набори, відра, сезони)
    сезонне["verdict"] = _вердикт(сезонне)
    сезонне["is_acceptance_authority"] = False
    звіт["season_blocked"] = сезонне

    # R3 · прийнятність = НЕПОРОЖНЯ множина підтриманих `q`.
    набори_за_q = {}
    for q in множина["supported_q_values"]:
        місця = [і for і, п in enumerate(набори)
                 if abs(п.рівень_верху - q) < 1e-9]
        п, о, _ = _обрати([набори[і] for і in місця], [відра[і] for і in місця],
                          сезони, з_чутливістю=False)
        if п is not None:
            набори_за_q[q] = (п, о)
    звіт["supported_q_profiles"] = {str(q): п.публічно()
                                    for q, (п, _) in sorted(набори_за_q.items())}

    прийнято = bool(множина["supported_q_values"]) and центр in набори_за_q
    if прийнято:
        переможець, оцінка = набори_за_q[центр]
        звіт["selected_q"] = центр
        звіт["in_sample"] = оцінка
    звіт["profile_state"] = ПРИЙНЯТИЙ if прийнято else НЕ_ПРИЙНЯТИЙ
    звіт["not_accepted_reason"] = (
        None if прийнято else
        множина["q_identification_state"] if not множина["supported_q_values"]
        else "NO_CENTRAL_Q_PROFILE")
    звіт["canonical_reference_allowed"] = прийнято
    звіт["supported_parameter_sets"] = [п for _, (п, _) in
                                        sorted(набори_за_q.items())]
    return переможець, оцінка, звіт


class Профіль:
    """Активний профіль `господарство × культура`. Версійований, привʼязаний.

    Жоден результат не існує без цієї ідентичності: інакше після появи `v2`
    не було б як відтворити число, пораховане під `v1`.
    """

    __slots__ = ("farm_id", "crop", "reference_profile_id",
                 "reference_profile_version", "reference_method_version",
                 "parameter_set_id", "parameter_set_version", "data_snapshot_id",
                 "calculated_at", "status", "параметри", "рекомендація",
                 "оцінка", "попередня_версія", "profile_state", "крос_сезон",
                 "підтримані_набори")

    def __init__(self, farm_id, crop, параметри, data_snapshot_id,
                 рекомендація, оцінка, версія=1, status=ПОЧАТКОВИЙ,
                 попередня_версія=None, calculated_at=None, крос_сезон=None):
        self.farm_id = farm_id
        self.crop = crop
        self.параметри = параметри
        self.data_snapshot_id = data_snapshot_id
        # Обʼєкти наборів параметрів виймаються з рекомендації: у звіт іде
        # лише їхня публічна форма (`supported_q_profiles`), а самі обʼєкти
        # живуть полем профілю. Інакше артефакт не серіалізується.
        self.рекомендація = dict(рекомендація) if рекомендація else рекомендація
        обʼєкти_наборів = (
            self.рекомендація.pop("supported_parameter_sets", None)
            if self.рекомендація else None)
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
        # Прийнятість — ОКРЕМА від статусу життєвого циклу річ.
        self.profile_state = (рекомендація or {}).get(
            "profile_state", НЕ_ПРИЙНЯТИЙ)
        # Валідація міжсезонного приведення — окреме рішення, окремий стан.
        self.крос_сезон = крос_сезон or {}
        # R3. Набори параметрів усіх ПІДТРИМАНИХ рівнів `q`. Саме по них
        # поширюється невизначеність рівня на кожен окремий еталон.
        self.підтримані_набори = list(обʼєкти_наборів or [])
        if not self.підтримані_набори:
            self.підтримані_набори = [параметри]
        self.попередня_версія = попередня_версія
        self.calculated_at = calculated_at or datetime.datetime.now(
            datetime.timezone.utc).isoformat()

    @property
    def калібрований(self):
        return self.status == КАЛІБРОВАНИЙ

    @property
    def канонічний_дозволено(self):
        """Чи має цей профіль право віддавати канонічний `ESTABLISHED`."""
        return self.profile_state == ПРИЙНЯТИЙ

    @property
    def підтримані_q(self):
        """Рівні `q`, що витримали вкладену позазгорткову перевірку.

        Джерело — сама перевірка, а не набори параметрів: коли множина
        порожня, `підтримані_набори` тримає один резервний набір лише щоб
        поширення мало з чим працювати, і видавати його за підтриманий
        не можна.
        """
        множина = (self.рекомендація or {}).get("q_support")
        if множина is not None:
            return list(множина.get("supported_q_values") or [])
        return sorted({round(п.рівень_верху, 6)
                       for п in self.підтримані_набори})

    @property
    def стан_ідентифікації_q(self):
        return ((self.рекомендація or {}).get("q_support") or {}).get(
            "q_identification_state")

    @property
    def крос_сезон_для_грошей(self):
        """Чи допущене міжсезонне приведення цієї культури до грошей."""
        return bool(self.крос_сезон.get("money_ready"))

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
                "upper_level_q": self.параметри.рівень_верху,
                "supported_q_values": self.підтримані_q,
                "q_identification_state": self.стан_ідентифікації_q,
                "q_support": (self.рекомендація or {}).get("q_support"),
                "central_q_selection": (self.рекомендація or {}).get(
                    "central_q_selection"),
                "q_spread_is_acceptance_authority": False,
                "system_recommendation": self.рекомендація,
                "recommended_candidate_metrics": self.оцінка,
                "cross_season_validation": self.крос_сезон,
                "previous_profile_version": self.попередня_версія,
                "may_call_itself_calibrated": self.калібрований,
                "profile_state": self.profile_state,
                "canonical_reference_allowed": self.канонічний_дозволено,
                "cross_season_money_ready": self.крос_сезон_для_грошей,
                "not_accepted_reason": (self.рекомендація or {}).get(
                    "not_accepted_reason"),
                "governance": ["SYSTEM RECOMMENDATION", "GUIDED VALIDATION",
                               "CONSULTANT REVIEW", "CONSULTANT APPROVAL",
                               "FROZEN FARM × CROP PROFILE VERSION"]}

    def __repr__(self):
        return "Профіль(%s × %s, q=%s, %s)" % (
            self.farm_id, self.crop, self.параметри.рівень_верху,
            self.profile_state)


# ── валідація міжсезонного приведення ───────────────────────────────────────
КРОС_НЕ_ВСТАНОВЛЕНО = "CROSS_SEASON_MONEY_VALIDATION_NOT_ESTABLISHED"
КРОС_НЕ_ВАЛІДОВАНО = "CROSS_SEASON_FALLBACK_NOT_VALIDATED"
КРОС_ВАЛІДОВАНО = "CROSS_SEASON_FALLBACK_VALIDATED"

# Скільки перекриттів потрібно, щоб узагалі судити про приведення, і наскільки
# близько приведене число мусить відтворювати число цільового сезону.
# Реалізаційні допуски: оголошені, звітовані, перевірені в чутливості.
КРОС_ДОПУСК = {
    "min_overlap_cases": 10,
    "max_median_absolute_relative_difference": 0.15,
    "max_p90_absolute_relative_difference": 0.35,
    "max_absolute_median_bias": 0.10,
}


def валідувати_крос_сезон(контекст, кеш, цілі, параметри, типи_цілей):
    """Тіньова перевірка приведення: чи відтворює воно число цільового сезону.

    На цілях, де захищене число цільового сезону ІСНУЄ, рахуємо двічі:

        1. звичайний шлях у межах цільового сезону;
        2. тіньовий прогін із вилученим доказом цільового сезону, примусово
           через `CROSS_SEASON_TARGET_SEASON_CONDITIONED`.

    Порівнюються ДВА ЕТАЛОНИ між собою. Фактичний урожай цілі мірилом тут не
    виступає: він не є спостереженим досяжним контрфактом, і підставляти його
    як істину означало б міряти не те.

    Приведення, яке не підтверджене, може лишатись діагностичним числом, але
    до грошей не допускається.
    """
    різниці, відносні, по_сезонах = [], [], {}
    for ціль in цілі:
        тип_цілі, типи = типи_цілей[(ціль["field"], ціль["season"])]
        свій = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи,
                         Р.КРОКИ_ЦІЛЬОВОГО_СЕЗОНУ)
        if not свій.get("canonical"):
            continue
        тінь = Р.оцінити(контекст, кеш, ціль, параметри, тип_цілі, типи,
                         (Р.КРОК_КРОС_СЕЗОН,))
        if not тінь.get("canonical"):
            continue
        а, б = свій["reference_c_ha"], тінь["reference_c_ha"]
        if not а or а <= 0:
            continue
        різниці.append(б - а)
        відносні.append((б - а) / а)
        по_сезонах.setdefault(ціль["season"], []).append((б - а) / а)
    n = len(відносні)
    абсолютні = [abs(в) for в in відносні]
    медіана_відносна = st.median(відносні) if відносні else None
    зведення = {
        "overlap_cases": n,
        "median_signed_difference_c_ha": (round(st.median(різниці), 4)
                                          if різниці else None),
        "median_absolute_difference_c_ha": (
            round(st.median([abs(р) for р in різниці]), 4) if різниці else None),
        "median_relative_difference": (round(медіана_відносна, 6)
                                       if медіана_відносна is not None else None),
        "median_absolute_relative_difference": (
            round(st.median(абсолютні), 6) if абсолютні else None),
        "p90_absolute_relative_difference": (
            round(перцентиль(абсолютні, 0.90), 6) if абсолютні else None),
        "bias_direction": (None if медіана_відносна is None else
                           "CROSS_SEASON_HIGHER" if медіана_відносна > 0.01 else
                           "CROSS_SEASON_LOWER" if медіана_відносна < -0.01 else
                           "NO_MATERIAL_BIAS"),
        "per_season_median_relative_difference": {
            str(с): round(st.median(в), 6)
            for с, в in sorted(по_сезонах.items())},
        "season_instability": (round(st.pstdev(
            [st.median(в) for в in по_сезонах.values()]), 6)
            if len(по_сезонах) >= 2 else 0.0),
        "benchmark": "same-season canonical reference; the target actual yield "
                     "is NOT used as the benchmark",
        "bounds": dict(КРОС_ДОПУСК),
    }
    if n < КРОС_ДОПУСК["min_overlap_cases"]:
        зведення.update({"state": КРОС_НЕ_ВСТАНОВЛЕНО, "money_ready": False})
        return зведення
    тримає = (
        зведення["median_absolute_relative_difference"]
        <= КРОС_ДОПУСК["max_median_absolute_relative_difference"]
        and зведення["p90_absolute_relative_difference"]
        <= КРОС_ДОПУСК["max_p90_absolute_relative_difference"]
        and abs(медіана_відносна) <= КРОС_ДОПУСК["max_absolute_median_bias"])
    зведення.update({"state": КРОС_ВАЛІДОВАНО if тримає else КРОС_НЕ_ВАЛІДОВАНО,
                     "money_ready": тримає})
    return зведення


def рекомендувати(контекст, кеш, культура, цілі, типи_цілей, набори=None):
    """Початковий профіль `господарство × культура` за системною рекомендацією.

    Статус лишається `INITIAL / NOT YET CALIBRATED`. Профіль МОЖЕ віддавати
    еталони там, де опора достатня, але НЕ МОЖЕ називати себе `CALIBRATED`
    (`DEC-031`).

    Прийнятість — друга вісь: профіль без допущених кандидатів, із нестабільним
    між згортками `q` або з позазгортковим калібруванням, що не тримається,
    лишається активним для діагностики й канонічних `ESTABLISHED` не породжує.
    """
    параметри, оцінка, звіт = вибрати(контекст, кеш, цілі, типи_цілей, набори)
    крос = валідувати_крос_сезон(контекст, кеш, цілі, параметри, типи_цілей)
    return Профіль(контекст.farm_id, культура, параметри, контекст.знімок,
                   звіт, оцінка, крос_сезон=крос)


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
