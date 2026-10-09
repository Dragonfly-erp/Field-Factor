# -*- coding: utf-8 -*-
"""Зональна агрономіка · U0 / U1 / Z на ВИМІРЯНИХ зонах із РЕАЛЬНИМИ площами.

ЩО ЦЕ ВІДПОВІДАЄ. «Що дасть корекція кислотності на ЦЬОМУ полі, і що
саме додає робота по зонах». Доти точне управління вміло показати лише
РОЗКИД аналізів. Розкид сам собою — не відгук: поле з різними аналізами
може не дати нічого, якщо рівномірна норма і так близька до потрібної.

── МЕЖА ЦЬОГО ЕТАПУ · DEC-038 ───────────────────────────────────────────

ТУТ НЕМАЄ ВАРТОСТІ. Ні ціни меліоранта, ні вартості внесення, ні техніки,
ні карт, ні VRA-надбавки, ні `net`, ні ROI, ні порога окупності. Таких
достовірних витрат у господарства поки немає, і їхня відсутність НЕ є
блокером агрономічного відгуку.

ЩО Є. Для кожного сценарію — умовний фізичний відгук `ΔY` low/central/
high, а для кожного контрасту — **валовий потенціал додаткової виручки,
грн/га**, порахований ЧИННИМ авторитетом ціни тієї ж культури. Окремо й
НЕ в гривнях — фізична різниця матеріалу в кг CaCO₃-еквівалента.

ОДНАКОВИЙ ΔY — НУЛЬ ВИРУЧКИ. Якщо U1 і Z дають той самий `ΔY`, їхня
додаткова валова виручка `Z−U1` дорівнює НУЛЮ, навіть коли Z витрачає
менше матеріалу. Менший матеріал лишається видимим окремо, у кілограмах,
як сигнал для майбутнього бюджету — а не як сьогоднішній `+грн/га`.

── ТРИ СЦЕНАРІЇ, ОДНА МЕТРИКА ───────────────────────────────────────────

    U0  фактична або ЯВНО ОГОЛОШЕНА рівномірна база
    U1  покращений рівномірний КАНДИДАТ із композитної проби
    Z   зональна технологія: своя норма на кожну виміряну зону

    U1 − U0   ефект кращого рівномірного рішення
    Z  − U1   додатковий ефект САМЕ диференціації ПРОТИ ЦЬОГО U1
    Z  − U0   загальний ефект проти оголошеної бази

ЦІ ТРИ РІЗНИЦІ НЕ СКЛАДАЮТЬСЯ: вони телескопічні. Кожна може бути
відʼємною — зональна робота не вигідна за визначенням.

── ЩО ТУТ НЕ З'ЯВЛЯЄТЬСЯ ────────────────────────────────────────────────

Рівних третин поля. Вигаданих площ. Нової кривої відгуку. Другого
джерела цін. Нового канонічного `action.*`. Зонального врожаю, якого
ніхто не міряв. Солвера. Невідоме НЕ стає нулем: кожен стан має імʼя.

ЧИЙ ЦЕ ЕФЕКТ. Корекція кислотності — ОДИН механізм. Точне управління не
нараховує його вдруге: воно показує, скільки з того самого ефекту додає
саме СПОСІБ ВИКОНАННЯ.
"""
from app.core import liming as ВАП
from app.core import відгук_ґрунту as ВГ
from app.core.напрями import гроші as ГР
from app.core.напрями import кількісно as КВ

ВЕРСІЯ = "screen03-zonal-agronomy/2.0.0"

# ── СЦЕНАРІЇ ────────────────────────────────────────────────────────────
U0 = "U0_ACTUAL_OR_DECLARED_UNIFORM_BASELINE"
U1 = "U1_IMPROVED_UNIFORM_CANDIDATE"
Z = "Z_ZONE_SPECIFIC"
СЦЕНАРІЇ = (U0, U1, Z)

# ── КАНОНІЧНА ДІЯ · НОВОГО `action.*` ТУТ НЕ ЗʼЯВЛЯЄТЬСЯ ────────────────
# Вапнування — чинна канонічна дія. «По зонах» — це не інша дія, а РЕЖИМ
# ВИКОНАННЯ тієї самої дії, і він їде окремим полем.
ДІЯ = "action.liming"
ДІЯ_ОБЛАДНАННЯ = "action.calibrate_application_equipment"
РЕЖИМ_РІВНОМІРНО = "UNIFORM_EXECUTION"
РЕЖИМ_ЗОНАЛЬНО = "SPATIAL_EXECUTION"
РЕЖИМИ = {U0: РЕЖИМ_РІВНОМІРНО, U1: РЕЖИМ_РІВНОМІРНО, Z: РЕЖИМ_ЗОНАЛЬНО}

# ── СТАН ВІДГУКУ ЗОНИ · НЕВІДОМЕ Й НУЛЬ — РІЗНІ РЕЧІ ───────────────────
ВІДГУК_Є = "RESPONSE_ESTIMATED"
ВІДГУК_НУЛЬ = "EXPLICIT_NO_LIME_REQUIRED_COMPUTED_ZERO"
ПОТРЕБА_НЕ_ВИЗНАЧЕНА = "UNDETERMINED_REQUIREMENT"
НОРМА_НЕВІДОМА = "UNKNOWN_PRACTICAL_RATE"
ВІДГУК_НЕВІДОМИЙ = "UNVALUABLE_RESPONSE_CURVE_GIVES_NO_FRACTION"
БЕЗ_КИСЛОТНОСТІ = "NO_MEASURED_EXCHANGEABLE_ACIDITY"

# ── ВАПНО ПОТРІБНЕ, А ВІДГУК НЕ ВИВОДИТЬСЯ · ЦЕ НЕ «НЕ ТРЕБА ВАПНА» ────
#
# ДЕФЕКТ, ЯКИЙ ТУТ ЗАКРИТО. Попередня редакція, маючи ДОДАТНУ потребу від
# авторитету, віддавала `EXPLICIT_NO_LIME_REQUIRED_COMPUTED_ZERO` щойно
# стеля водню за бендом ЄКО була `None`. А `None` вона буває рівно тоді,
# коли норма прийшла ВОДНИМ шляхом — тобто саме тоді, коли авторитет
# вапнування сказав «вапнувати ТРЕБА». Поле читало це як «не треба».
#
# Тепер ці два висновки — різні стани, і жоден із них не несе числа:
# «вапно показане, але модель часткової корекції на цьому шляху не має
# на чому стояти» ≠ «авторитет сказав, що вапнувати не треба».
ВАПНО_БЕЗ_МОДЕЛІ = "LIMING_INDICATED_RESPONSE_NOT_DERIVABLE_ON_THIS_PATH"
ВАПНО_БЕЗ_НАДЛИШКУ = "LIMING_INDICATED_BUT_NO_MODELLED_HYDROGEN_EXCESS"

СТАНИ_ВІДГУКУ = (ВІДГУК_Є, ВІДГУК_НУЛЬ, ПОТРЕБА_НЕ_ВИЗНАЧЕНА,
                 НОРМА_НЕВІДОМА, ВІДГУК_НЕВІДОМИЙ, БЕЗ_КИСЛОТНОСТІ,
                 ВАПНО_БЕЗ_МОДЕЛІ, ВАПНО_БЕЗ_НАДЛИШКУ)
# Лише ці два стани дають число, яке можна зважувати площею.
СТАНИ_З_ЧИСЛОМ = (ВІДГУК_Є, ВІДГУК_НУЛЬ)
# Стани, у яких вапнування ПОКАЗАНЕ авторитетом, але числа відгуку немає.
СТАНИ_ПОТРІБНЕ_БЕЗ_ЧИСЛА = (ВАПНО_БЕЗ_МОДЕЛІ, ВАПНО_БЕЗ_НАДЛИШКУ,
                            НОРМА_НЕВІДОМА, ВІДГУК_НЕВІДОМИЙ)

# ── ЧОМУ ПОЛЯ НЕМА ──────────────────────────────────────────────────────
НЕМА_ПЛОЩІ = "MISSING_MEASURED_ZONE_AREA"
ПЛОЩА_НЕПРИДАТНА = "ZONE_AREA_NOT_POSITIVE_AND_FINITE"
ПЛОЩА_КОНФЛІКТ = "CONFLICTING_AREA_FOR_THE_SAME_ZONE_ID"
НЕМА_ЗОН = "FEWER_THAN_TWO_MEASURED_ZONES"
НЕ_ЗВІРЯЄТЬСЯ = "ZONE_AREA_SUM_DOES_NOT_RECONCILE_WITH_THE_CONTOUR"
НЕМА_ЦІНИ_КУЛЬТУРИ = "NO_SAME_CROP_PRICE_FOR_THIS_FIELD_SEASON"
ЧАСТКОВЕ_ПОКРИТТЯ = "PARTIAL_ZONE_COVERAGE_FIELD_TOTAL_WITHHELD"

# Допустиме розходження суми площ зон із контуром.
ДОПУСК_ЗВІРКИ = 0.10

# ── ДВА РІЗНІ АЛГОРИТМИ ЧИННОГО АВТОРИТЕТУ ВАПНУВАННЯ ───────────────────
#
# `liming.потреба()` має ДВА шляхи, і це не деталь реалізації:
#
#   буферний  (буфер ≤ 6,75 і ЄКО ≥ 5) — водень, виведений із буферного
#             pH, стеля бенда ЄКО, потреба від надлишку водню;
#   водний    (слабкий або непридатний буфер) — потреба від ВОДНОГО pH
#             проти цілі класу ґрунту, `H_частка` може бути `None`.
#
# Містик «внесена частка норми знімає ту саму частку надлишку водню»
# осмислений лише на БУФЕРНОМУ шляху: саме там надлишок водню і є тим,
# від чого рахувалась норма. На ВОДНОМУ шляху такого надлишку в рахунку
# не було, тому перенесення містика туди — ОКРЕМЕ припущення, слабше й
# з ширшою невизначеністю, у якій НУЛЬ є допустимим результатом.
ШЛЯХ_БУФЕР = "BUFFER_DERIVED_H"
ШЛЯХ_ВОДНИЙ = "WATER_PH_WEAK_BUFFER"
ШЛЯХ_НЕВІДОМИЙ = "REQUIREMENT_PATH_NOT_IDENTIFIED"

# Ефективність нейтралізації · РІЗНА за шляхом норми.
ЕФЕКТИВНІСТЬ_БУФЕР = {"low": 0.6, "central": 0.8, "high": 1.0}
ЕФЕКТИВНІСТЬ_ВОДНИЙ = {"low": 0.0, "central": 0.5, "high": 0.9}
МІТКИ = ("low", "central", "high")

# ── ЧАСОВА ЧИННІСТЬ ПРОБИ ПРОТИ СЕЗОНУ ──────────────────────────────────
ЧАС_ДО_СЕЗОНУ = "SAMPLE_AT_OR_BEFORE_THE_BASELINE_SEASON"
ЧАС_ПІСЛЯ_СЕЗОНУ = "RETROSPECTIVE_UNDER_ASSUMED_PERSISTENCE"
ЧАС_НЕВІДОМИЙ = "SAMPLE_DATE_UNKNOWN"
# Рік проби = рік сезону. Із року НЕ видно, чи проба взята до врожаю того
# сезону, чи вже після нього; у цьому наборі вона взята у вересні, тобто
# після збирання озимини. Видавати це за «виміряно в тому сезоні» не можна.
ЧАС_ТОЙ_САМИЙ_РІК = "SAMPLE_IN_THE_BASELINE_SEASON_YEAR_ORDER_NOT_ESTABLISHED"
# Зони поля прийшли з різних дат і різних боків сезону.
ЧАС_ЗМІШАНИЙ = "MIXED_TEMPORAL_COVERAGE_ACROSS_ZONES"
# Дозволене Власником припущення: виміряний 2026 стан ґрунту переноситься
# назад на 2024/2025 як МОДЕЛЬНА стійкість, а не як лабораторний вимір
# тих років. Жодного зайвого рядка проби при цьому не зʼявляється.
ПРИПУЩЕННЯ_СТІЙКОСТІ = "ASSUMED_STABLE_2024_2025"

# ── ГОРИЗОНТ · ВАПНО РЕАГУЄ НЕ ЗА ТИЖДЕНЬ ───────────────────────────────
ГОРИЗОНТ = ("potential after effective neutralisation; the time to that "
            "response is NOT estimated here")
ГОРИЗОНТ_ЧОМУ = {
    "declared_horizon": ГОРИЗОНТ,
    "is_a_next_season_forecast": False,
    "why": ("carbonate neutralisation depends on particle size, "
            "incorporation and moisture and may take months to years; this "
            "scenario is the eventual potential, not a next-season promise"),
    "assumed_application_mode": ("incorporated into the worked layer at the "
                                 "depth the liming authority declares"),
}

# ── ОДНА ПОТОЧНА ПОДІЯ ВНЕСЕННЯ · ПРАВИЛО ВЛАСНИКА ─────────────────────
#
# Власник сказав прямо: рахується ПРАКТИЧНА норма на ОДНУ поточну подію
# вапнування. Кілька проходів розсіювача для рівномірності — це той самий
# один захід, а не кілька агрономічних РОКІВ і не підстава ділити чи
# множити дозу. Далі — новий аналіз ґрунту через відповідний інтервал і
# НОВИЙ розрахунок від нового лабораторного стану.
#
# Чому це варто сказати вголос саме тут: у моделі часткової корекції є
# відношення `внесено / потреба`. Його легко прочитати як «решту внесемо
# наступного року». Це НЕ так: воно є ЧУТЛИВІСТЮ ВІДГУКУ на те, що одна
# практична доза закриває лише частину теоретичної потреби.
ОДНА_ПОДІЯ = {
    "single_current_application_event": True,
    "multiple_spreader_passes_are_one_event": True,
    "second_event_is_scheduled_here": False,
    "annual_repeat_application_is_planned": False,
    "applied_share_of_requirement_is_a_response_sensitivity": True,
    "applied_share_of_requirement_is_a_multi_year_plan": False,
    "revisit_requires_a_new_soil_analysis": True,
    "revisit_rule": ("re-test the soil after the relevant interval and "
                     "recompute the need from the NEW laboratory state; no "
                     "second dose is derived from this calculation"),
    "authority": "app/core/liming.py · практична_норма (one practical dose)",
}


def область_методу():
    """Область, статус і джерело КОЖНОГО параметра методу вапнування.

    Навіщо це в зональному зведенні. Частина чисел авторитету вапнування
    має `scope: FARM` і була відпрацьована або залочена Власником ДЛЯ
    ІНШОГО господарства. Вони лишаються чинним методом — але поле мусить
    бачити, що стеля разової норми й стелі водню за бендом ЄКО прийшли не
    з калібрування ЦЬОГО господарства. Мовчки видати їх за універсальну
    істину означало б перенести чужий дозовий режим без доказу.
    """
    розділи = {}
    for розділ in ВАП.РОЗДІЛИ_МЕТОДУ:
        try:
            розділи[розділ] = ВАП.область(розділ)
        except (KeyError, TypeError):            # noqa: PERF203
            розділи[розділ] = {"розділ": розділ, "scope": None,
                               "статус": "NOT_DECLARED", "джерело": None}
    господарські = sorted(к for к, в in розділи.items()
                          if в.get("scope") == "FARM")
    return {
        "sections": розділи,
        "parameters_version": getattr(ВАП, "ВЕРСІЯ_ПАРАМЕТРІВ", None),
        "farm_scoped_sections": господарські,
        "calibrated_on_this_farm": False,
        "is_a_universal_fieldfactor_default": False,
        "copied_into_this_farm_as_universal_truth": False,
        "why": ("the hydrogen ceilings by CEC band and the single practical "
                "dose cap are farm-scoped: they were worked out on another "
                "farm's fields and locked by the Owner for that farm, so "
                "they are declared here as a transferred method parameter "
                "set and NOT as a calibration of this farm"),
        "owner_method_choice_needed_before_execution": True,
    }


# ── ДОВІДКОВА СПЕЦИФІКАЦІЯ · ЛИШЕ ФІЗИЧНИЙ ПЕРЕРАХУНОК ─────────────────
#
# Стеля разової норми в авторитеті виражена в кг ПРОДУКТУ, а потреба — в
# CaCO₃-еквіваленті. Щоб стеля могла взагалі застосуватись, потрібна
# нейтралізуюча здатність. Вона оголошена ТУТ як припущення моделі.
#
# ЦЕ НЕ ЗАКУПКА І НЕ ЦІНА. Жодного бюджетного рядка, жодної вартості,
# жодного господарського меліоранта: лише CaO-вміст типового карбонатного
# матеріалу, щоб перевести CaCO₃-еквівалент у масу продукту.
ДОВІДКОВА_СПЕЦИФІКАЦІЯ = {
    "CaO": 42.0, "MgO": None,
    "база": "reference carbonate liming material",
    "kind": "ASSUMED_PHYSICAL_MODEL_INPUT",
    "is_a_farm_purchase": False,
    "is_a_price": False,
    "carries_a_cost": False,
    # P1-3 · ЦЕ ПОШУКОВЕ ПРИПУЩЕННЯ, НЕ ПАСПОРТ КУПЛЕНОГО МАТЕРІАЛУ.
    # Нейтралізуюча здатність реального меліоранта в господарстві не
    # виміряна й у знімку не лежить. 42 % CaO — типове значення
    # карбонатного матеріалу, і через нього маса продукту, а з нею й
    # стеля разової норми, залежать від числа, якого ніхто не мірив.
    # Чутливість відгуку до іншої CCE лишається відкритою й перевіряється
    # підстановкою іншої специфікації в `зональна_економіка(..., спец=...)`.
    "is_exploratory": True,
    "is_a_measured_material_passport": False,
    "calibrated_on_this_farm": False,
    "response_is_sensitive_to_this_value": True,
    "how_to_test_the_sensitivity": ("pass an alternative specification as "
                                    "`спец` and compare the practical rate "
                                    "and the modelled response"),
    "why": ("the authority caps the single practical dose in kg of PRODUCT "
            "while the requirement is in CaCO3-equivalent, so a declared "
            "neutralising value is needed for the cap to apply at all"),
    "provenance": ("declared model assumption for the physical conversion "
                   "only; it is not read from a budget, an invoice or a "
                   "farm purchase and it carries no price"),
}


def _ч(x):
    """Число або `None`. Порожнє НІКОЛИ не стає нулем."""
    try:
        if x is None or isinstance(x, bool):
            return None
        я = float(x)
    except (TypeError, ValueError):
        return None
    if я != я or я in (float("inf"), float("-inf")):
        return None
    return я


def _додатна(x):
    """Додатна скінченна величина або `None`. Нуль і мінус — не площа."""
    я = _ч(x)
    return я if (я is not None and я > 0) else None


# ── ЕКСПЕРИМЕНТАЛЬНА ЕВРИСТИКА · ЧАСТКОВА КОРЕКЦІЯ ──────────────────────
ЕВРИСТИКА = {
    "model_id": "heuristic.liming.partial_correction/2.0.0",
    "kind": "ORIGINAL_EXPLORATORY_HEURISTIC",
    "formula": ("achieved_H = zone_H * (1 - efficiency * "
                "min(applied/required, 1) * excess_share)"),
    "response_variable": ("exchangeable acidity H%, which is the column the "
                          "active response curve actually reads"),
    "why_defensible_on_the_buffer_path": (
        "on the buffer-valid path the authority computes the requirement "
        "FROM the excess of buffer-derived hydrogen over the ceiling of the "
        "CEC band, so the applied share of that requirement removing the "
        "same share of that excess stays inside one accounting; the "
        "response curve then reads the same acidity column"),
    "why_weaker_on_the_water_path": (
        "on the weak-buffer path the requirement comes from WATER pH "
        "against a soil-class target and no hydrogen excess entered the "
        "calculation, so carrying the same bridge there is a SEPARATE "
        "assumption: it is offered as exploratory sensitivity whose low "
        "bound is zero, not as a corrected pH the authority established"),
    "two_scales_of_one_acidity": (
        "buffer-derived hydrogen and the printed H% column are different "
        "methods and different numbers: the excess is measured on the scale "
        "the authority used, only the RELATIVE removal is carried over to "
        "the printed value, and the two are never equated"),
    "is_a_published_function": False,
    "is_a_measured_response": False,
    "excess_above_requirement_adds_yield": False,
    "neutralisation_efficiency_by_path": {
        ШЛЯХ_БУФЕР: dict(ЕФЕКТИВНІСТЬ_БУФЕР),
        ШЛЯХ_ВОДНИЙ: dict(ЕФЕКТИВНІСТЬ_ВОДНИЙ),
    },
    "efficiency_why": (
        "field neutralisation is less complete than laboratory CCE because "
        "of incorporation depth, particle size and contact time; on the "
        "water-pH path the low bound is zero because no effect is a "
        "credible outcome there"),
    "verification_task": (
        "a paired strip at one zone rate versus the field-uniform rate, "
        "with acidity re-tested after a full reaction period, would replace "
        "this heuristic with a local measurement"),
}

# ── СПІЛЬНА ТОЖСАМІСТЬ МЕХАНІЗМУ · НЕ ІДЕНТИФІКАТОР ЕКЗЕМПЛЯРА ─────────
ТОЖСАМІСТЬ = "effect.acidity_correction"
ПЕРЕТИН = {
    "effect_identity": ТОЖСАМІСТЬ,
    "effect_identity_is_a_shared_mechanism_key": True,
    "effect_identity_is_an_instance_id": False,
    "shared_with_directions": ["liming", "nutrition"],
    "precision_books_it_again": False,
    "what_precision_adds": (
        "precision does not re-book the acidity effect: it quantifies how "
        "much of that same effect is added or lost by the EXECUTION MODE - "
        "one uniform rate versus a rate per measured zone"),
}


def зерно(farm, поле, культура, сезон, зона=None, сценарій=None):
    """Стабільне складене зерно запису · щоб дедуп не зліпив різне.

    Механізм один на всіх (`effect.acidity_correction`), а ЗАПИС про
    конкретну дію на конкретному полі — свій. Тому поруч із механізмом
    їде це зерно: господарство, поле, культура, сезон, зона, сценарій,
    дія.
    """
    частини = [str(farm or "?"), str(поле or "?"), str(культура or "?"),
               str(сезон or "?"), str(зона or "-"), str(сценарій or "-"),
               ДІЯ]
    return "|".join(частини)


# ── ПОТРЕБА ЗОНИ · ЧИННИЙ АВТОРИТЕТ, НЕ НОВИЙ РАХУНОК ───────────────────

def потреба_зони(проба, культура):
    """Потреба зони в CaCO₃ · рівно `liming.потреба` на хімії ЦІЄЇ зони."""
    try:
        return ВАП.потреба(
            _ч(проба.get("pH_KCl")), _ч(проба.get("pH_буф")), культура,
            _ч(проба.get("ЄКО")), H_друковане=_ч(проба.get("H_percent")),
            pH_H2O=_ч(проба.get("pH_H2O")),
            гранулометрія=проба.get("USDA_texture"),
            Ca_насичення=_ч(проба.get("Ca_percent")))
    except Exception as біда:               # noqa: BLE001 — причина їде далі
        return {"статус": None, "норма_CaCO3_кг_га": None,
                "чому": "%s: %s" % (type(біда).__name__, біда)}


def шлях_норми(потреба):
    """Яким АЛГОРИТМОМ авторитет дійшов до норми, і наскільки це міцно."""
    п = потреба or {}
    буферна = _ч(п.get("H_частка"))
    якщо = {
        "requirement_status": п.get("статус"),
        "requirement_source": п.get("джерело_норми"),
        "authority_flags": list(п.get("прапорці") or ()),
        "buffer_derived_hydrogen_share": буферна,
        "cec_band_ceiling_h_percent": _ч(п.get("стеля_H")),
        "rate_is_an_undetermined_interval": (
            п.get("статус") == ВАП.НОРМА_НЕ_ВИЗНАЧЕНА),
    }
    if п.get("статус") == ВАП.НОРМА_НЕ_ВИЗНАЧЕНА:
        # Інтервал, що перетинає нуль, НЕ є впевненою практичною дозою.
        return dict(якщо, path=ШЛЯХ_НЕВІДОМИЙ,
                    efficiency=None,
                    applicability="REQUIREMENT_INTERVAL_CROSSES_ZERO",
                    confidence="NOT_A_CONFIDENT_DOSE")
    if буферна is not None and якщо["cec_band_ceiling_h_percent"] is not None:
        return dict(якщо, path=ШЛЯХ_БУФЕР,
                    efficiency=dict(ЕФЕКТИВНІСТЬ_БУФЕР),
                    applicability="EXCESS_HYDROGEN_ENTERED_THE_REQUIREMENT",
                    modelled_response_requires_a_cec_band_ceiling=True,
                    modelled_response_emitted=True,
                    confidence="EXPLORATORY_WITHIN_ONE_ACCOUNTING")
    return dict(якщо, path=ШЛЯХ_ВОДНИЙ,
                efficiency=dict(ЕФЕКТИВНІСТЬ_ВОДНИЙ),
                applicability=("REQUIREMENT_CAME_FROM_WATER_PH_NOT_FROM_A_"
                               "HYDROGEN_EXCESS"),
                # Таблиця ефективності цього шляху лишається оголошеною —
                # вона каже, НАСКІЛЬКИ слабшим був би перенесений містик.
                # Але сам містик стоїть на надлишку водню над стелею бенда,
                # і коли стелі в нормі не було, число відгуку НЕ віддається
                # і нулем не підмінюється (див. `ВАПНО_БЕЗ_МОДЕЛІ`).
                modelled_response_requires_a_cec_band_ceiling=True,
                modelled_response_emitted=(
                    якщо["cec_band_ceiling_h_percent"] is not None),
                liming_is_required_on_this_path=(
                    п.get("статус") not in (None, ВАП.НОРМА_НЕ_ВИЗНАЧЕНА)),
                confidence="EXPLORATORY_SEPARATE_ASSUMPTION_ZERO_POSSIBLE")


def практична(потреба_CaCO3, єко, спец=None):
    """ПРАКТИЧНА норма продукту · рівно `liming.практична_норма`.

    Теоретична потреба — не те, що розсівають: авторитет обрізає її
    стелею за ємністю вбирання й завжди називає причину. Специфікація
    тут потрібна ЛИШЕ для фізичного перерахунку (див.
    `ДОВІДКОВА_СПЕЦИФІКАЦІЯ`) і жодної вартості не несе.
    """
    спец = спец or ДОВІДКОВА_СПЕЦИФІКАЦІЯ
    якщо = ВАП.практична_норма(потреба_CaCO3, єко, спец)
    продукт = _ч(якщо.get("норма_продукту_кг_га"))
    CCE = ВАП.CCE_паспорта(спец)
    внесено = (продукт * (CCE / 100.0)
               if (продукт is not None and CCE) else None)
    return {
        "product_kg_ha": продукт,
        "caco3_applied_kg_ha": None if внесено is None else round(внесено, 3),
        "requirement_product_kg_ha": _ч(якщо.get("потреба_продукту_кг_га")),
        "ceiling_kg_ha": _ч(якщо.get("стеля_кг_га")),
        "ceiling_intervened": bool(якщо.get("стеля_втрутилась")),
        "closed_share_of_requirement": _ч(якщо.get("закрито_частка")),
        "reason": якщо.get("причина"),
        "reason_text": якщо.get("пояснення"),
        "specification": dict(спец),
    }


def _втрата_при_H(проба, культура, H):
    """Втрата врожаю кривою відгуку при ЗАДАНІЙ обмінній кислотності."""
    якщо = dict(проба)
    якщо["H_percent"] = H
    try:
        частка = ВГ.втрата("pH", якщо, культура)
    except Exception:                       # noqa: BLE001
        return None
    return None if частка is None else float(частка)


def відгук_зони(проба, культура, внесено_кг_га, потреба_кг_га, ефективність,
                шлях=None):
    """Відновлена частка втрати зони · СТАН, а не голе число.

    Повертає `{state, recovered, loss_now, why}`. Невідоме НЕ стає нулем:
    `UNDETERMINED_REQUIREMENT` і `EXPLICIT_NO_LIME_REQUIRED` — різні стани
    з різними наслідками для поля.
    """
    H = _ч(проба.get("H_percent"))
    if H is None:
        return {"state": БЕЗ_КИСЛОТНОСТІ, "recovered": None, "loss_now": None,
                "why": "no exchangeable acidity measured in this zone"}
    в_тепер = _втрата_при_H(проба, культура, H)
    шл = шлях or {}
    if шл.get("rate_is_an_undetermined_interval"):
        return {"state": ПОТРЕБА_НЕ_ВИЗНАЧЕНА, "recovered": None,
                "loss_now": в_тепер,
                "why": ("the authority returned a requirement interval that "
                        "crosses zero: that is not a confident dose and is "
                        "NOT treated as no lime needed")}
    потр = _ч(потреба_кг_га)
    if потр is None:
        return {"state": ПОТРЕБА_НЕ_ВИЗНАЧЕНА, "recovered": None,
                "loss_now": в_тепер,
                "why": ("the liming requirement for this zone could not be "
                        "determined; this is NOT the same as needing none")}
    if потр <= 0:
        # ЗАКОННИЙ НУЛЬ: авторитет сказав, що вапнувати не треба.
        return {"state": ВІДГУК_НУЛЬ, "recovered": 0.0, "loss_now": в_тепер,
                "why": "this zone explicitly needs no corrective liming"}
    внесено = _ч(внесено_кг_га)
    if внесено is None:
        return {"state": НОРМА_НЕВІДОМА, "recovered": None,
                "loss_now": в_тепер,
                "why": ("no practical rate could be derived for this zone, "
                        "so the applied share is unknown")}
    стеля = _ч(шл.get("cec_band_ceiling_h_percent"))
    буферна = _ч(шл.get("buffer_derived_hydrogen_share"))
    поточна = буферна if буферна is not None else H
    if стеля is None:
        # ВАПНО ПОТРІБНЕ. Потреба додатна, її назвав той самий авторитет —
        # але прийшла вона ВОДНИМ шляхом, де надлишку водню над стелею
        # бенда в рахунку не було взагалі. Містик «внесена частка норми
        # знімає ту саму частку надлишку» тут не має на чому стояти, а
        # вигадувати надлишок заради числа — означало б вигадати відгук.
        # Нулем це НЕ стає: нуль тут читався б як «вапна не треба».
        return {"state": ВАПНО_БЕЗ_МОДЕЛІ, "recovered": None,
                "loss_now": в_тепер,
                "requirement_path": шл.get("path"),
                "why": ("the authority DOES require liming here, but it "
                        "derived the rate from water pH against the soil "
                        "class target, so there is no hydrogen excess over "
                        "a CEC band ceiling for the partial-correction "
                        "model to act on: the modelled yield response is "
                        "NOT derivable on this path and is NOT reported as "
                        "no lime required")}
    if поточна <= стеля:
        # Внутрішня суперечність авторитету: норма додатна, а водню над
        # стелею немає. Не нуль і не число — названий стан.
        return {"state": ВАПНО_БЕЗ_НАДЛИШКУ, "recovered": None,
                "loss_now": в_тепер,
                "requirement_path": шл.get("path"),
                "why": ("the authority requires liming, yet the hydrogen "
                        "share is already at or below the ceiling of this "
                        "CEC band: the partial-correction model has no "
                        "excess to remove, which is NOT the same as no "
                        "lime being required")}
    надлишок = (поточна - стеля) / поточна
    частка = min(внесено / потр, 1.0)
    знято = ефективність * частка * надлишок
    в_після = _втрата_при_H(проба, культура, H * (1.0 - знято))
    if в_тепер is None or в_після is None:
        return {"state": ВІДГУК_НЕВІДОМИЙ, "recovered": None,
                "loss_now": в_тепер,
                "why": "the response curve gives no loss fraction here"}
    return {"state": ВІДГУК_Є, "recovered": max(в_тепер - в_після, 0.0),
            "loss_now": в_тепер, "applied_share_of_requirement": частка,
            "excess_share": round(надлишок, 6), "why": None}


def дельта_врожаю(врожай_т_га, втрата_тепер, відновлено):
    """ΔY за тією самою алгеброю, що `кількісно.сценарій_елемента`.

        Y_x = Y / (1 − втрата_тепер)      досяжний при нульовій втраті
        ΔY  = Y_x × відновлено
    """
    y, в, від = _ч(врожай_т_га), _ч(втрата_тепер), _ч(відновлено)
    if y is None or в is None or від is None or в >= 1.0:
        return None
    return round((y / (1.0 - в)) * від, 6)


# ── ПЛОЩІ ЗОН · ДОДАТНІ, СКІНЧЕННІ, БЕЗ КОНФЛІКТІВ ─────────────────────

def перевірити_площі(ід_зон, карта):
    """Площі зон плюс ЧЕСНИЙ звіт про те, яких і чому немає."""
    площі, біда = {}, {}
    конфлікти = list((карта or {}).get("_conflicts") or ())
    for і in ід_зон:
        сире = (карта or {}).get(і)
        if сире is None:
            біда[і] = НЕМА_ПЛОЩІ
            continue
        якщо = _додатна(сире)
        if якщо is None:
            біда[і] = ПЛОЩА_НЕПРИДАТНА
            continue
        if і in {к.get("zone_id") for к in конфлікти}:
            біда[і] = ПЛОЩА_КОНФЛІКТ
            continue
        площі[і] = якщо
    return площі, біда, конфлікти


def _сценарій_норм(зони, потреби, практичні, вид, рівномірна):
    """Внесене на кожну зону · ПРАКТИЧНА норма, без coercion у нуль."""
    норми = {}
    for ід in зони:
        if вид == U0:
            норми[ід] = {"product_kg_ha": 0.0, "caco3_applied_kg_ha": 0.0,
                         "declared_baseline": True}
        elif вид == U1:
            норми[ід] = dict(рівномірна or {})
        else:
            норми[ід] = dict(практичні.get(ід) or {})
    return норми


def _стан_зони_в_часі(рік_проби, сезон):
    """Стан ОДНІЙ зони проти сезону. Рівний рік — не «виміряно в сезоні»."""
    if рік_проби is None or сезон is None:
        return ЧАС_НЕВІДОМИЙ
    if рік_проби > сезон:
        return ЧАС_ПІСЛЯ_СЕЗОНУ
    if рік_проби == сезон:
        return ЧАС_ТОЙ_САМИЙ_РІК
    return ЧАС_ДО_СЕЗОНУ


def _часова_чинність(зони, сезон):
    """Часова чинність ПО ЗОНАХ · змішане й невідоме не згортаються в одне.

    ДЕФЕКТ, ЯКИЙ ТУТ ЗАКРИТО. Попередня редакція брала `min`/`max` року по
    полю й віддавала ОДИН стан. Поле з частиною зон без дати, частиною
    до сезону й частиною після виглядало як «виміряно в тому сезоні» —
    тобто як історичний факт, якого немає. Тепер:

      · кожна зона має свій стан і він не втрачається;
      · рівний рік — окремий стан, бо з року не видно, чи проба взята
        до врожаю того сезону (у цьому наборі вона вересневa, отже вже
        після збирання озимини);
      · пізніша проба — дозволене Власником МОДЕЛЬНЕ припущення
        стійкості `ASSUMED_STABLE_2024_2025`, а не вимір того року.

    Жодна з цих оцінок не стає суворою історичною причиною P2.
    """
    роки, за_зоною, дати = [], {}, {}
    try:
        сез = int(сезон) if сезон is not None else None
    except (TypeError, ValueError):
        сез = None
    for з in зони:
        ід = з.get("zone_id")
        сира = з.get("дата_відбору")
        дати[ід] = сира
        дата = str(сира or "")
        рік = None
        try:
            рік = int(дата[:4])
        except (TypeError, ValueError):
            рік = None
        if рік is not None:
            роки.append(рік)
        за_зоною[ід] = {"sample_date": сира, "sample_year": рік,
                        "state": _стан_зони_в_часі(рік, сез)}
    стани = {з["state"] for з in за_зоною.values()} or {ЧАС_НЕВІДОМИЙ}
    якщо_один = next(iter(стани)) if len(стани) == 1 else ЧАС_ЗМІШАНИЙ
    пізніші = sorted(ід for ід, з in за_зоною.items()
                     if з["state"] == ЧАС_ПІСЛЯ_СЕЗОНУ)
    без_дати = sorted(ід for ід, з in за_зоною.items()
                      if з["state"] == ЧАС_НЕВІДОМИЙ)
    той_рік = sorted(ід for ід, з in за_зоною.items()
                     if з["state"] == ЧАС_ТОЙ_САМИЙ_РІК)
    if сез is None:
        якщо_один = ЧАС_НЕВІДОМИЙ
    причини = {
        ЧАС_ДО_СЕЗОНУ: ("the laboratory state is dated before the baseline "
                        "season"),
        ЧАС_ТОЙ_САМИЙ_РІК: ("the laboratory state is dated in the SAME "
                            "calendar year as the baseline season: the "
                            "year alone does not establish whether it "
                            "precedes that season's crop, so it is NOT "
                            "reported as the measured condition of that "
                            "season"),
        ЧАС_ПІСЛЯ_СЕЗОНУ: ("the laboratory state is true AS OF the sample "
                           "year, which is LATER than the baseline season: "
                           "pairing them is an Owner-authorised MODELLED "
                           "assumption of persistence, not a measurement "
                           "of that season"),
        ЧАС_НЕВІДОМИЙ: "no sample date, or no baseline season",
        ЧАС_ЗМІШАНИЙ: ("the zones of this field do not share one temporal "
                       "relation to the baseline season: the mixture is "
                       "preserved and not collapsed into the best case"),
    }
    модельне = якщо_один in (ЧАС_ПІСЛЯ_СЕЗОНУ, ЧАС_ТОЙ_САМИЙ_РІК,
                             ЧАС_ЗМІШАНИЙ, ЧАС_НЕВІДОМИЙ)
    return {
        "state": якщо_один,
        "per_zone": за_зоною,
        "states_present": sorted(стани),
        "sample_years": sorted(set(роки)),
        "earliest_sample_year": min(роки) if роки else None,
        "latest_sample_year": max(роки) if роки else None,
        "baseline_season": сез,
        # НЕ «True за замовчуванням». Виміряним станом того сезону
        # лишається лише проба, датована СТРОГО раніше за сезон.
        "measured_in_the_baseline_season": (якщо_один == ЧАС_ДО_СЕЗОНУ),
        "soil_state_is_modelled_for_this_season": модельне,
        "zones_later_than_the_season": пізніші,
        "zones_in_the_season_year": той_рік,
        "zones_without_a_sample_date": без_дати,
        "temporal_coverage_is_mixed": якщо_один == ЧАС_ЗМІШАНИЙ,
        # Дозвіл Власника на зворотне перенесення · саме як припущення.
        "assumed_persistence_scenario": (
            ПРИПУЩЕННЯ_СТІЙКОСТІ if пізніші else None),
        "assumed_persistence_is_a_measurement": False,
        "sample_rows_were_not_cloned_into_dated_observations": True,
        "extra_historical_samples_created": 0,
        "contradicting_interventions_checked": "LIMING_NOT_IN_THE_JOURNAL",
        "contradicting_interventions_why": (
            "the operation journal of this snapshot carries no liming "
            "column, so no recorded amendment event can be checked against "
            "the persistence assumption and none is assumed either way"),
        "is_strict_historical_p2": False,
        "why": причини.get(якщо_один),
        "uncertainty": ("AS_SAMPLED" if якщо_один == ЧАС_ДО_СЕЗОНУ
                        else "HIGH"),
    }


# ── ЗОНАЛЬНА АГРОНОМІЯ ──────────────────────────────────────────────────

def зональна_економіка(дані, ціль, спец=None, горизонт=None):
    """U0 / U1 / Z на виміряних зонах · ФІЗИКА. Вартості тут немає."""
    поле, культура, сезон = ціль["field"], ціль["crop"], ціль["season"]
    зони_рядки = дані.унікальні_зони(поле)
    карта = дані.площі_зон(поле) or {}
    контур = _додатна(((дані.реєстр or {}).get(поле) or {}).get("площа_га"))
    рядок = дані.еталон(ціль) or {}
    базовий_т = _ч(рядок.get("actual_t_ha"))
    # ── ДВІ РІЗНІ ВЕЛИЧИНИ ОДНОГО ПОЛЯ · НЕ СКЛАДАЮТЬСЯ ────────────────
    #
    # `базовий_т` — ФАКТИЧНИЙ урожай сезону. Він тут потрібен рівно для
    # зворотної проєкції `Y / (1 − втрата)`: щоб сказати, скільком тоннам
    # відповідає знята частка втрати.
    #
    # Еталон Y4 (`reference_t_ha`) і знаковий недобір — ІНША величина й
    # інший авторитет. Він меряє, скільком поле недобрало проти чинного
    # еталона. Другого рахунку еталона тут не зʼявляється: числа беруться
    # з того ж канонічного рядка Y4 і їдуть ПОРУЧ, щоб їх було видно, а
    # не щоб їх додавали до проспективного приросту.
    вихідна_база = {
        "delta_y_baseline_t_ha": базовий_т,
        "delta_y_baseline_is": "FIELD_ACTUAL_YIELD_OF_THE_BASELINE_SEASON",
        "delta_y_baseline_is_the_y4_reference": False,
        "y4_reference_t_ha": _ч(рядок.get("reference_t_ha")),
        "y4_canonical_reference_t_ha": _ч(
            рядок.get("canonical_reference_t_ha")),
        "y4_reference_status": рядок.get("reference_status"),
        "y4_reference_basis": рядок.get("reference_basis"),
        "y4_reference_method_version": рядок.get("reference_method_version"),
        "y4_signed_deviation_t_ha": _ч(рядок.get("signed_deviation_t_ha")),
        "y4_shortfall_t_ha": _ч(рядок.get("shortfall_t_ha")),
        "y4_shortfall_money_ready": рядок.get("shortfall_money_ready"),
        "second_yield_gap_created": False,
        "second_reference_authority_created": False,
        "action_upside_is_not_the_historical_shortfall": True,
        "action_upside_must_not_be_added_to_the_shortfall": True,
        "why": ("the conditional action response is valued against the "
                "field's own actual yield; the Y4 reference and its signed "
                "gap are the canonical HISTORICAL envelope and are carried "
                "here only so the two are visibly different quantities"),
    }

    основа = {
        "schema": "fieldfactor.screen03-zonal-agronomy/v2.0",
        "version": ВЕРСІЯ,
        "canonical_field_id": поле, "crop": культура, "season": сезон,
        "data_snapshot_id": дані.знімок, "farm": дані.farm,
        "case_grain": зерно(дані.farm, поле, культура, сезон),
        "canonical_action": ДІЯ,
        "new_canonical_action_created": False,
        "effect_identity": ТОЖСАМІСТЬ, "overlap": dict(ПЕРЕТИН),
        "scenarios_are_telescoping_not_additive": True,
        "zonal_yield_was_measured": False,
        "zonal_yield_is_modelled": True,
        "equal_area_split_used": False,
        "heuristic": dict(ЕВРИСТИКА),
        "horizon": dict(ГОРИЗОНТ_ЧОМУ, declared_horizon=горизонт or ГОРИЗОНТ),
        "zone_area_source": (карта or {}).get("_source"),
        "contains_any_cost": False,
        "contains_net_or_roi_or_break_even": False,
    }

    ід_зон = [з.get("zone_id") for з in зони_рядки if з.get("zone_id")]
    if len(ід_зон) < 2:
        return dict(основа, state="NOT_CALCULATED", blocked_reason=НЕМА_ЗОН,
                    why=("fewer than two identified measured zones on this "
                         "field: there is nothing to differentiate between"),
                    measured_zones=len(ід_зон))

    площі, біда_площ, конфлікти = перевірити_площі(ід_зон, карта)
    if not площі:
        return dict(основа, state="NOT_CALCULATED", blocked_reason=НЕМА_ПЛОЩІ,
                    why=("no usable measured area for any zone, and the "
                         "field is NOT split into equal shares to invent "
                         "one"),
                    zone_area_problems=біда_площ,
                    zone_area_conflicts=конфлікти,
                    measured_zones=len(ід_зон))

    сума_площ = round(sum(площі.values()), 4)
    частка_покриття = (round(сума_площ / контур, 4) if контур else None)
    покриття_площ = {
        "zones_total": len(ід_зон),
        "zones_with_a_usable_area": len(площі),
        "zone_area_sum_ha": сума_площ,
        # ── ПРОТИ ЧОГО ЗВІРЯЄМО · ЦЕ НЕ ВИМІРЯНИЙ КОНТУР ────────────────
        # `реєстр[поле].площа_га` приходить із КАРТКИ ПОЛЯ господарства, а
        # не з обміру геометрії. Називати її «контуром» означало б видати
        # облікову площу за вимір. Старий ключ лишається заради читачів,
        # які вже на нього дивляться, але істина названа поруч.
        "declared_field_area_ha": контур,
        "declared_field_area_source": "FARM_FIELD_CARD_DECLARED_AREA",
        "declared_field_area_is_a_measured_contour": False,
        "field_contour_ha": контур,
        "ratio_to_declared_area": частка_покриття,
        "ratio_to_contour": частка_покриття,
        "coverage_fraction_of_declared_area": частка_покриття,
        "reconciles_with_the_declared_area": (
            abs(сума_площ / контур - 1.0) <= ДОПУСК_ЗВІРКИ
            if контур else None),
        "reconciles_with_the_contour": (
            abs(сума_площ / контур - 1.0) <= ДОПУСК_ЗВІРКИ
            if контур else None),
        # Допуск звірки й частка покриття — РІЗНІ числа, і екран не має
        # права прочитати одне як друге.
        "tolerance": ДОПУСК_ЗВІРКИ,
        "tolerance_is_not_the_coverage_fraction": True,
        "problems": біда_площ,
        "conflicts": конфлікти,
        "zones_were_not_rescaled": True,
        "missing_hectares_were_not_invented": True,
        "why": ("zone areas come from the zonal polygon geometry, not from "
                "a share of the field; the sum is reported against the "
                "farm's DECLARED field area and zones are never rescaled "
                "to make it fit"),
    }
    # ── ПРОСТОРОВА ОПОРА ПРОБИ · ЧИМ ВОНА Є НАСПРАВДІ ───────────────────
    #
    # Питання Власника: полігони зон — це справжні межі керованих зон, чи
    # лише контури ділянок, де ходили з пробовідбірником? Відповідь для
    # ЦЬОГО набору даних читається з самих даних: у кожній зоні рівно одна
    # композитна лабораторна проба, і сума площ зон збігається з
    # заявленою площею поля. Отже зона і є одиницею, яку проба
    # представляє; інтерполяції чи моделі призначення не потрібно, і
    # рівних часток ніхто не вигадує.
    опора = {
        "sample_support_grain": "MANAGEMENT_ZONE_COMPOSITE",
        "one_composite_sample_per_zone": True,
        "zone_polygon_meaning": "MANAGEMENT_ZONE_EXTENT",
        "zone_polygons_are_sample_collection_footprints": False,
        "assignment_model": "NONE_NEEDED_THE_ZONE_IS_THE_SAMPLED_UNIT",
        "spatial_interpolation_used": False,
        "equal_share_split_used": False,
        "sample_count_is_not_the_zone_count": True,
        "basis": ("each zone carries exactly one composite laboratory "
                  "protocol and the zone polygons sum to the declared field "
                  "area, so the laboratory value describes the whole zone "
                  "rather than the walked sub-area"),
        "evidence_for_this_classification": {
            "zone_area_sum_ha": сума_площ,
            "declared_field_area_ha": контур,
            "coverage_fraction_of_declared_area": частка_покриття,
        },
        "when_the_fraction_is_well_below_one": (
            "the zoning covers only part of the declared field: the "
            "unzoned remainder has no laboratory state at all and is NOT "
            "described by these zones"),
    }
    площі_повні = (not біда_площ
                   and покриття_площ["reconciles_with_the_contour"] is True)

    за_ід = {з["zone_id"]: з for з in зони_рядки if з.get("zone_id")}
    потреби, шляхи, практичні = {}, {}, {}
    for і in площі:
        потреби[і] = потреба_зони(за_ід[і], культура)
        шляхи[і] = шлях_норми(потреби[і])
        практичні[і] = практична(
            потреби[і].get("норма_CaCO3_кг_га"), _ч(за_ід[і].get("ЄКО")),
            спец)

    # ── U1 · РІВНОМІРНИЙ КАНДИДАТ ІЗ КОМПОЗИТНОЇ ПРОБИ ──────────────────
    поле_проба = dict(дані.ознаки(поле) or {})
    поле_проба.update({к: в for к, в in (дані.хімія_плюс(поле) or {}).items()
                       if в is not None})
    польова = потреба_зони(поле_проба, культура)
    шлях_польовий = шлях_норми(польова)
    рівномірна = практична(польова.get("норма_CaCO3_кг_га"),
                           _ч(поле_проба.get("ЄКО")), спец)

    часова = _часова_чинність([за_ід[і] for і in площі], сезон)

    зональні = {}
    for вид in СЦЕНАРІЇ:
        норми = _сценарій_норм(sorted(площі), потреби, практичні, вид,
                               рівномірна)
        рядки = []
        ресурс_кг = 0.0
        продукт_кг = 0.0
        дельта_га = {к: 0.0 for к in МІТКИ}
        площа_з_числом = 0.0
        площа_обробки = 0.0
        стани = {}
        for і in sorted(площі):
            внесення = норми.get(і) or {}
            # P0-A · ОДНА ЗОНА — ОДИН ФІЗИЧНИЙ МЕТОД ВІДГУКУ.
            #
            # ДЕФЕКТ, ЯКИЙ ТУТ ЗАКРИТО. Попередня редакція підставляла в
            # U1 шлях норми КОМПОЗИТНОЇ проби — разом із його часткою
            # водню, стелею бенда ЄКО і таблицею ефективності. Виходило,
            # що та сама зона при ТІЙ САМІЙ внесеній нормі CaCO₃ давала в
            # U1 і в Z різний модельний врожай, бо під нею мінявся не
            # агрегат, а сама модель. Контраст `Z−U1` тоді частково
            # мірив підміну методу, а не зональне виконання.
            #
            # Композитна проба змінює РІВНО ОДНЕ: яку НОРМУ отримує зона
            # в сценарії U1. Фізичний відгук зони завжди лишається її
            # власним: `шляхи[і]`, її стеля, її частка водню, її потреба.
            шл = шляхи[і]
            еф = шл.get("efficiency") or {}
            норма = _ч(внесення.get("caco3_applied_kg_ha"))
            продукт_га = _ч(внесення.get("product_kg_ha"))
            потр = _ч((потреби.get(і) or {}).get("норма_CaCO3_кг_га"))
            га = площі[і]
            if норма is not None:
                ресурс_кг += норма * га
                if норма > 0:
                    площа_обробки += га
            if продукт_га is not None:
                продукт_кг += продукт_га * га
            зона_дy, зона_стан, чому = {}, None, None
            for мітка in МІТКИ:
                відг = відгук_зони(за_ід[і], культура, норма, потр,
                                   еф.get(мітка, 0.0), шлях=шл)
                зона_стан, чому = відг["state"], відг["why"]
                д = (0.0 if відг["state"] == ВІДГУК_НУЛЬ
                     else дельта_врожаю(базовий_т, відг["loss_now"],
                                        відг["recovered"]))
                зона_дy[мітка] = д
            стани[зона_стан] = стани.get(зона_стан, 0) + 1
            if зона_стан in СТАНИ_З_ЧИСЛОМ and all(
                    зона_дy[м] is not None for м in МІТКИ):
                площа_з_числом += га
                for м in МІТКИ:
                    дельта_га[м] += зона_дy[м] * га
            рядки.append({
                "zone_id": і, "area_ha": га,
                "response_state": зона_стан,
                "why_no_response": чому,
                "rate_caco3_applied_kg_ha": норма,
                "rate_product_kg_ha": продукт_га,
                "zone_requirement_caco3_kg_ha": потр,
                "requirement_status": (потреби.get(і) or {}).get("статус"),
                "requirement_path": шл.get("path"),
                "requirement_path_confidence": шл.get("confidence"),
                "authority_flags": шл.get("authority_flags"),
                # ── ЩО ЗВІДКИ · НОРМА І МЕТОД ВІДГУКУ ОКРЕМО ────────────
                # Сценарій обирає НОРМУ. Метод відгуку завжди власний
                # зони, інакше `Z−U1` мірив би підміну моделі.
                "rate_source": (
                    "DECLARED_BASELINE_ZERO" if вид == U0 else
                    "FIELD_COMPOSITE_UNIFORM_RATE" if вид == U1 else
                    "ZONE_OWN_PRACTICAL_RATE"),
                "response_method_path": шл.get("path"),
                "response_method_is_the_zone_own_in_every_scenario": True,
                "response_method_borrowed_from_the_composite": False,
                "modelled_response_emitted_on_this_path": шл.get(
                    "modelled_response_emitted"),
                "practical_rate_ceiling_intervened": bool(
                    внесення.get("ceiling_intervened")),
                "practical_rate_reason": внесення.get("reason"),
                "closed_share_of_requirement": внесення.get(
                    "closed_share_of_requirement"),
                "delta_y_t_ha": зона_дy,
                "delta_y_is_modelled_not_measured": True,
                "baseline_yield_is_the_field_yield_not_a_zone_yield": True,
                "exchangeable_acidity_percent": _ч(
                    за_ід[і].get("H_percent")),
                "buffer_derived_hydrogen_share": шл.get(
                    "buffer_derived_hydrogen_share"),
                "cec_band_ceiling_h_percent": шл.get(
                    "cec_band_ceiling_h_percent"),
                "p_method": за_ід[і].get("P_method"),
                "sampled_at": за_ід[і].get("дата_відбору"),
                "case_grain": зерно(дані.farm, поле, культура, сезон, і, вид),
                "origin": "DIRECT_MEASUREMENT_FOR_CHEMISTRY_MODELLED_FOR_"
                          "RESPONSE",
            })
        усі_з_числом = площа_з_числом >= сума_площ - 1e-9
        дy = ({м: round(дельта_га[м] / сума_площ, 6) for м in МІТКИ}
              if (усі_з_числом and сума_площ) else
              {м: None for м in МІТКИ})
        зональні[вид] = {
            "scenario": вид,
            "execution_mode": РЕЖИМИ[вид],
            "canonical_action": ДІЯ,
            "zones": рядки,
            "zone_response_states": dict(sorted(стани.items())),
            "resource_caco3_kg_field": round(ресурс_кг, 2),
            "resource_caco3_kg_ha_field_average": (
                round(ресурс_кг / сума_площ, 3) if сума_площ else None),
            "product_kg_field": round(продукт_кг, 2),
            "product_kg_ha_field_average": (
                round(продукт_кг / сума_площ, 3) if сума_площ else None),
            "product_mass_uses_a_declared_specification_not_a_purchase": True,
            "resource_quantity_rule": "sum(zone_area_ha * practical rate)",
            "treated_area_ha": round(площа_обробки, 4),
            "delta_y_t_ha_area_weighted": дy,
            "delta_y_is_modelled_not_measured": True,
            # ЗА ЯКИЙ ГЕКТАР ЦЕ ЧИСЛО. Коли сума площ зон не звіряється з
            # контуром, знаменник — ПОКРИТІ зонами гектари, а не все поле.
            # Подавати таке як «на гектар поля» означало б вдавати, що
            # непокрита частина поводиться так само.
            "per_hectare_basis": ("FULL_FIELD_RECONCILED" if площі_повні
                                  else "COVERED_ZONE_AREA_ONLY"),
            "per_hectare_denominator_ha": сума_площ,
            "declared_field_area_ha": контур,
            "field_contour_ha": контур,
            "coverage_fraction_of_declared_area": частка_покриття,
            "represents_the_whole_field": bool(площі_повні),
            # Коли покриття часткове, помножити це число на заявлену площу
            # поля означало б розтягнути зональний результат на гектари,
            # про які лабораторія не сказала нічого.
            "may_be_multiplied_by_the_declared_field_area": bool(площі_повні),
            "per_hectare_basis_why": (
                "the zone areas reconcile with the farm's declared field "
                "area, so the per-hectare figure is a field average"
                if площі_повні else
                "the zone areas do NOT reconcile with the farm's declared "
                "field area: this per-hectare figure is per COVERED hectare "
                "and the uncovered part of the field is not described"),
            "delta_y_coverage": {
                "area_with_a_number_ha": round(площа_з_числом, 4),
                "area_total_ha": сума_площ,
                "share": (round(площа_з_числом / сума_площ, 4)
                          if сума_площ else None),
                "all_zones_quantified": усі_з_числом,
                "field_total_withheld_reason": (
                    None if усі_з_числом else ЧАСТКОВЕ_ПОКРИТТЯ),
                # ЧОМУ саме зона без числа · названо станом, не нулем.
                "zones_without_a_number": {
                    с: к for с, к in sorted(стани.items())
                    if с not in СТАНИ_З_ЧИСЛОМ},
                "liming_is_indicated_but_unmodelled_zones": sum(
                    к for с, к in стани.items()
                    if с in СТАНИ_ПОТРІБНЕ_БЕЗ_ЧИСЛА),
                "a_zone_without_a_number_is_not_a_zone_without_a_need": True,
                "why": ("a field total is emitted ONLY when every zone has a "
                        "number: a partially known field must not become a "
                        "field-wide amount through an implicit zero"),
            },
        }

    усі_повні = all(
        зональні[в]["delta_y_coverage"]["all_zones_quantified"]
        for в in СЦЕНАРІЇ)
    return dict(
        основа, state="EVALUATED", measured_zones=len(ід_зон),
        area_coverage=покриття_площ,
        area_is_complete_and_reconciled=bool(площі_повні),
        spatial_support=опора,
        temporal_validity=часова,
        all_zones_quantified=усі_повні,
        evaluated_means_every_zone_quantified=False,
        uniform_candidate={
            "rate_caco3_kg_ha": _ч(польова.get("норма_CaCO3_кг_га")),
            "practical": рівномірна,
            "requirement_path": шлях_польовий,
            "basis": ("the same liming authority run on the FIELD COMPOSITE "
                      "laboratory sample, applied as ONE rate everywhere"),
            "is_the_optimal_uniform_rate": False,
            # P0-A · композит задає РІВНО НОРМУ.
            "composite_supplies_the_rate_only": True,
            "composite_does_not_supply_the_response_method": True,
            "zone_response_method_is_always_the_zone_own": True,
            "caveat": ("U1 is a composite-derived candidate, so Z-U1 is the "
                       "gain relative to THAT specified uniform rate - it is "
                       "not a universal verdict on spatial execution, "
                       "because the composite sample knows less than the "
                       "zones do"),
        },
        u0_basis=("declared scenario baseline of no corrective liming: the "
                  "operation journal of this snapshot carries no liming "
                  "column at all, so an actual uniform lime rate is NOT "
                  "documented and is not assumed to be zero as a fact"),
        u0_is_a_documented_practice=False,
        u0_is_an_explicit_scenario_baseline=True,
        u0_is_observed_field_practice=False,
        u0_why_not_observed=("preserved field yield is not proof that no "
                             "lime was ever applied: with no liming column "
                             "in the journal the absence of an application "
                             "is UNRECORDED, not established"),
        baseline_yield_t_ha=базовий_т,
        yield_baseline=вихідна_база,
        single_application_event=ОДНА_ПОДІЯ,
        method_parameter_scope=область_методу(),
        scenarios=зональні)


# ── ВАЛОВИЙ ПОТЕНЦІАЛ · ТІЛЬКИ ВРОЖАЙ, ТІЛЬКИ ЧИННИЙ АВТОРИТЕТ ─────────

def валовий_потенціал(зведення, ворота_культури, горизонт=None):
    """Валова виручка контрастів `ΔY` · через `гроші.оцінити_сценарій`.

    ВАРТОСТІ ТУТ НЕМА. Ні меліоранта, ні внесення, ні техніки, ні `net`,
    ні порога окупності. Гривня тільки одна: ціна ТІЄЇ Ж культури на
    РІЗНИЦЮ врожаю, і рахує її чинний авторитет, а не цей модуль.

    ОДНАКОВИЙ ΔY — НУЛЬ. Якщо різниця врожаю нульова, валова виручка
    дорівнює нулю, а не «невідомо»; фізична різниця матеріалу при цьому
    лишається видимою окремо й у кілограмах.
    """
    if зведення.get("state") != "EVALUATED":
        return dict(зведення)
    сценарії = зведення["scenarios"]
    площа = (зведення.get("area_coverage") or {}).get("zone_area_sum_ha")
    гор = горизонт or (зведення.get("horizon") or {}).get(
        "declared_horizon") or ГОРИЗОНТ

    def контраст(а, б, мітка, сенс):
        са, сб = сценарії[а], сценарії[б]
        да = са["delta_y_t_ha_area_weighted"] or {}
        дб = сб["delta_y_t_ha_area_weighted"] or {}
        вихід = {
            "contrast": мітка, "meaning": сенс,
            "canonical_action": ДІЯ,
            "execution_mode_compared": [РЕЖИМИ[б], РЕЖИМИ[а]],
            "is_an_independent_benefit": False,
            "telescoping_with_the_other_contrasts": True,
            "money_type": "PROSPECTIVE_ACTION_GROSS",
            "label": "CONDITIONAL_FUTURE_GROSS",
            "is_net": False, "includes_input_cost": False,
            "includes_application_or_equipment_cost": False,
            "horizon": гор,
            "delta_y_t_ha": {}, "gross_uah_per_ha": {},
            "gross_state": {},
            "per_hectare_basis": са.get("per_hectare_basis"),
            "per_hectare_denominator_ha": са.get(
                "per_hectare_denominator_ha"),
            "declared_field_area_ha": са.get("declared_field_area_ha"),
            "coverage_fraction_of_declared_area": са.get(
                "coverage_fraction_of_declared_area"),
            "represents_the_whole_field": са.get("represents_the_whole_field"),
            "may_be_multiplied_by_the_declared_field_area": са.get(
                "may_be_multiplied_by_the_declared_field_area"),
            "per_hectare_basis_why": са.get("per_hectare_basis_why"),
            "delta_y_coverage": са.get("delta_y_coverage"),
        }
        for м in МІТКИ:
            ва, вб = да.get(м), дб.get(м)
            різниця = (round(ва - вб, 6)
                       if (ва is not None and вб is not None) else None)
            вихід["delta_y_t_ha"][м] = різниця
            # Гроші рахує ЧИННИЙ авторитет на канонічному сценарії.
            сцен = КВ.сценарій(
                ДІЯ, "%s execution" % РЕЖИМИ[б], "%s execution" % РЕЖИМИ[а],
                різниця, застосовність=сенс, модель=ЕВРИСТИКА["model_id"],
                рівень=КВ.РІВЕНЬ_ДІАГНОЗ, horizon=гор,
                valuation_eligible=True)
            оцінений = ГР.оцінити_сценарій(сцен, ворота_культури or {})
            вихід["gross_uah_per_ha"][м] = оцінений.get(
                "preplanning_gross_uah_per_ha")
            вихід["gross_state"][м] = стан_гривні(оцінений, різниця)
        # ФІЗИЧНА різниця матеріалу · окремо, у кілограмах, БЕЗ гривень.
        вихід["material_difference"] = {
            "caco3_kg_field": round(
                (са["resource_caco3_kg_field"] or 0.0)
                - (сб["resource_caco3_kg_field"] or 0.0), 2),
            "caco3_kg_ha": _різниця_на_га(са, сб, "resource_caco3_kg_ha_"
                                                  "field_average"),
            "product_kg_field": round(
                (са["product_kg_field"] or 0.0)
                - (сб["product_kg_field"] or 0.0), 2),
            "field_area_ha": площа,
            # Сума ресурсу порахована на ПОКРИТИХ зонами гектарах. Коли
            # зони не вкривають заявлену площу поля, це «по покритих
            # зонах», а не «по полю», і називати це треба так.
            "covered_zone_area_ha": площа,
            "quantity_scope": ("WHOLE_FIELD" if са.get(
                "represents_the_whole_field") else "COVERED_ZONES_ONLY"),
            "quantity_scope_why": са.get("per_hectare_basis_why"),
            "uah_per_ha": None,
            "uah_state": "NOT_ASSESSED_NO_MATERIAL_PRICE_IN_SCOPE",
            "why": ("material quantity is shown in kilograms only: the "
                    "amendment price, the application cost and any "
                    "variable-rate surcharge are out of scope at this stage "
                    "and are NOT inferred"),
            "is_a_gross_crop_revenue": False,
            "is_a_saving_in_money": False,
        }
        return вихід

    контрасти = {
        "U1-U0": контраст(U1, U0, "U1-U0",
                          "effect of a better UNIFORM decision, before any "
                          "differentiation"),
        "Z-U1": контраст(Z, U1, "Z-U1",
                         "extra effect of executing per measured zone rather "
                         "than at the specified uniform rate"),
        "Z-U0": контраст(Z, U0, "Z-U0",
                         "total effect against the declared baseline"),
    }
    придатність = {
        "meaning": ("agronomic and technical applicability plus gross "
                    "opportunity potential"),
        "is_a_claim_of_net_profitability": False,
        "net_profitability": "NOT_ASSESSED",
        "net_why": ("whether zonal execution is ultimately net profitable "
                    "is downstream budgeting work and is not inferred from "
                    "gross"),
        "differentiation_adds_gross": {
            м: (None if контрасти["Z-U1"]["delta_y_t_ha"][м] is None
                else контрасти["Z-U1"]["delta_y_t_ha"][м] > 0)
            for м in МІТКИ},
        "differentiation_saves_material": (
            контрасти["Z-U1"]["material_difference"]["caco3_kg_field"] < 0),
    }
    return dict(зведення, contrasts=контрасти,
                precision_suitability=придатність,
                money_is_gross_crop_revenue_only=True,
                contains_any_cost=False,
                contains_net_or_roi_or_break_even=False)


def стан_гривні(оцінений, різниця):
    """Стан гривні контрасту · нуль — це НУЛЬ, не «невідомо»."""
    if різниця is None:
        return "DELTA_Y_UNKNOWN"
    if оцінений.get("preplanning_state") == ГР.ОЦІНЕНО:
        return "COMPUTED_ZERO" if abs(різниця) <= 1e-12 else "VALUED"
    return оцінений.get("preplanning_state") or НЕМА_ЦІНИ_КУЛЬТУРИ


def _різниця_на_га(са, сб, ключ):
    а, б = _ч(са.get(ключ)), _ч(сб.get(ключ))
    return round(а - б, 3) if (а is not None and б is not None) else None


def специфікація():
    """Машиночитний контракт зональної агрономії."""
    return {
        "schema": "fieldfactor.screen03-zonal-agronomy/v2.0",
        "version": ВЕРСІЯ,
        "scenarios": list(СЦЕНАРІЇ),
        "execution_modes": dict(РЕЖИМИ),
        "canonical_action": ДІЯ,
        "canonical_action_for_equipment": ДІЯ_ОБЛАДНАННЯ,
        "new_canonical_action_created": False,
        "contrasts": ["U1-U0", "Z-U1", "Z-U0"],
        "contrasts_are_telescoping_not_additive": True,
        "all_three_contrasts_may_be_negative": True,
        "zonal_management_is_profitable_by_definition": False,
        # ── МЕЖА ЕТАПУ · DEC-038 ────────────────────────────────────────
        "money_is_gross_crop_revenue_only": True,
        "contains_any_cost": False,
        "contains_net_or_roi_or_break_even": False,
        "material_saving_is_shown_in_kilograms_only": True,
        "equal_delta_y_gives_zero_incremental_gross": True,
        "gross_is_computed_by": "app/core/напрями/гроші.оцінити_сценарій",
        "second_money_calculator_created": False,
        # ── ФІЗИКА ──────────────────────────────────────────────────────
        "equal_area_split_used": False,
        "zone_area_must_be_positive_finite_and_unique": True,
        "zone_areas_are_never_rescaled": True,
        "per_hectare_basis_is_declared": True,
        "unreconciled_area_is_reported_per_covered_hectare": True,
        "zonal_yield_was_measured": False,
        "resource_quantity_rule": "sum(zone_area_ha * practical rate)",
        "response_authority": "app/core/liming.py + app/core/відгук_ґрунту.py",
        "second_response_curve_created": False,
        "second_price_source_created": False,
        "reference_specification": dict(ДОВІДКОВА_СПЕЦИФІКАЦІЯ),
        # ── СТАНИ ───────────────────────────────────────────────────────
        "zone_response_states": list(СТАНИ_ВІДГУКУ),
        "states_that_carry_a_number": list(СТАНИ_З_ЧИСЛОМ),
        "states_where_liming_is_indicated_without_a_number": list(
            СТАНИ_ПОТРІБНЕ_БЕЗ_ЧИСЛА),
        "explicit_no_lime_requires_a_non_positive_authority_requirement":
            True,
        "a_missing_cec_band_ceiling_is_not_no_lime_required": True,
        "unknown_becomes_zero": False,
        "evaluated_means_every_zone_quantified": False,
        # P0-A · метод відгуку зони не підмінюється в жодному сценарії.
        "zone_response_method_is_the_zone_own_in_every_scenario": True,
        "composite_supplies_the_u1_rate_only": True,
        "requirement_paths": [ШЛЯХ_БУФЕР, ШЛЯХ_ВОДНИЙ, ШЛЯХ_НЕВІДОМИЙ],
        "temporal_states": [ЧАС_ДО_СЕЗОНУ, ЧАС_ТОЙ_САМИЙ_РІК,
                            ЧАС_ПІСЛЯ_СЕЗОНУ, ЧАС_ЗМІШАНИЙ, ЧАС_НЕВІДОМИЙ],
        "temporal_states_are_per_zone": True,
        "assumed_persistence_scenario": ПРИПУЩЕННЯ_СТІЙКОСТІ,
        "assumed_persistence_is_a_measurement": False,
        "single_application_event": dict(ОДНА_ПОДІЯ),
        "method_parameter_scope": область_методу(),
        "spatial_support_grain": "MANAGEMENT_ZONE_COMPOSITE",
        "declared_field_area_is_a_measured_contour": False,
        "effect_identity": ТОЖСАМІСТЬ,
        "effect_identity_is_a_shared_mechanism_key": True,
        "overlap": dict(ПЕРЕТИН),
        "heuristic": dict(ЕВРИСТИКА),
        "horizon": dict(ГОРИЗОНТ_ЧОМУ),
        "blocked_reasons": sorted({
            НЕМА_ПЛОЩІ, ПЛОЩА_НЕПРИДАТНА, ПЛОЩА_КОНФЛІКТ, НЕМА_ЗОН,
            НЕ_ЗВІРЯЄТЬСЯ, НЕМА_ЦІНИ_КУЛЬТУРИ, ЧАСТКОВЕ_ПОКРИТТЯ}),
    }
