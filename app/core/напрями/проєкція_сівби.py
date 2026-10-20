# -*- coding: utf-8 -*-
"""D2 E7 · СЕРВЕРНА аналітична проєкція й перевірка приватності.

ЩО РОБИТЬ ЦЕЙ МОДУЛЬ. Перетворює внутрішню оцінку строку в те, що
дозволено віддати клієнтові, і вміє сказати «ні» з названою причиною.
Клієнтських файлів візуалу він не торкається: подання — окрема робота
погодженого виконавця.

ТРИ РУБЕЖІ, І ЖОДЕН ІЗ НИХ НЕ Є ПЕРЕЛІКОМ ЗАБОРОНЕНИХ НАЗВ.

1. ОГОЛОШЕНИЙ ПЕРЕЛІК ДОЗВОЛЕНИХ АДРЕС. Усе, чого в переліку немає, не
   виходить назовні, навіть якщо його додали всередині після цього
   модуля. Клієнтський вихід — ОДИН обʼєкт: контекст, дата, присуд,
   чотири клітини, ціна, ланки послідовності й готовність. Нічого не
   їде «поруч із проєкцією», бо все, що поруч, не перевіряється.
2. ТИП І СТРУКТУРА КОЖНОЇ ДОЗВОЛЕНОЇ АДРЕСИ. Дозволене імʼя саме по собі
   нічого не дозволяє: `class` — це один із чотирьох кодів, `reason` —
   код, `blockers` — список кодів, `factual_interval` — рівно `from` і
   `to` з датами.
3. ТЕКСТ НЕ КОПІЮЄТЬСЯ, А СКЛАДАЄТЬСЯ. Публічне пояснення будується тут
   із дозволених аналітичних фактів і кодів причин. Внутрішнє
   `explanation`, навіть якщо воно є, не потрапляє назовні ніколи.

ЧОМУ ДРУГИЙ І ТРЕТІЙ РУБЕЖІ ОБОВʼЯЗКОВІ. На коді до цієї редакції
`J.explanation` був дозволеною адресою, і внутрішній рядок
«Рекомендована дата сівби: …» виходив клієнтові дослівно; вкладений
словник на дозволеній адресі `baseline_in_words` виносив точну
альтернативну дату; а перевірка приватності дивилася лише на ІМЕНА
ключів і для такого результату повертала `passed=true`.

ЧОМУ НЕМАЄ ЖОДНОГО ТИПУ, ЗВІЛЬНЕНОГО ВІД СКАНУ НА ДАТУ. Була спроба
звільнити відпечаток і версію: «там цифри за призначенням». Рівно це й
стало дірою — `quote/2026-09-20` є природною формою відпечатка знімка
ціни, і дата виходила клієнтові з `passed=true`. Тепер скан іде по
КОЖНОМУ рядку, а відпечаток і версія мають власну форму, у якій дати
просто не буває: версія не несе чотирицифрового числа, відпечаток не
несе календарного шаблону.

ЖОДНОЇ ЦИФРИ І ЖОДНОЇ НАЗВИ МІСЯЦЯ В СКЛАДЕНОМУ ТЕКСТІ. «Сійте у
квітні» не має цифр, але називає строк; тому складений текст
перевіряється і на цифру, і на календарний слід.

ЩО ЛИШАЄТЬСЯ СЕРВЕРНИМ. Точні альтернативні дати, кандидатні вікна,
параметри політик і машинні сигнали планувальника. Їх не передають ні
полем JSON, ні текстом, ні атрибутом DOM — і це не про приховану
методику: доказ, джерело й причина відсутності числа лишаються
видимими, а фактична дата сівби публікується як факт.

МЕЖА ПЕРЕВІРКИ. Цей модуль перевіряє типізоване піддерево D2.
Зовнішню межу всього напряму забезпечує `клієнт_сівби` після канонічних
обчислень. Окремі приймальні перевірки сканують повну фактичну відповідь
Screen 03 та DOM; локальне passed=true їх не заміняє.
"""
import math
import re

ВЕРСІЯ = "d2-sowing-projection/v3.0"

# ── ТИПИ ДОЗВОЛЕНИХ ЗНАЧЕНЬ ────────────────────────────────────────────
КОД = "CODE"                   # UPPER_SNAKE, закрита форма
КОДИ = "CODE_LIST"             # список кодів
ДАТА = "ISO_DATE"              # рівно YYYY-MM-DD і календарно дійсна
ІНТЕРВАЛ = "DATE_INTERVAL"     # рівно {"from": дата, "to": дата}
ЧИСЛО = "FINITE_NUMBER"
ЛОГІЧНЕ = "BOOLEAN"
РІК = "YEAR"
НЕПРОЗОРЕ = "OPAQUE_STRING"    # ідентифікатор або назва
МІТКА = "SHORT_LABEL"          # коротка мітка презентації · до 64
ПАРАМЕТР = "PARAMETER_NAME"    # імʼя параметра профілю, lower_snake
ПАРАМЕТРИ = "PARAMETER_NAME_LIST"
# Імена клітин змішаного регістру (`S_local`), тому кодом вони не є:
# їхній тип — перелік рівно чотирьох оголошених імен.
ІМЕНА_КЛІТИН = "DECLARED_CELL_NAME_LIST"
ВЕРСІЯ_ТЕКСТ = "VERSION_STRING"
ВІДПЕЧАТОК = "FINGERPRINT"
СКЛАДЕНИЙ = "COMPOSED_TEXT"    # складає ЦЕЙ модуль; без цифр і дат

ЗАКРИТІ = {
    "class": ("CORE", "ACCEPTABLE", "OUTSIDE", "UNKNOWN"),
    "penalty_flag": ("YES", "NO", "UNKNOWN"),
    "units": ("T_HA", "UAH_PER_HA", "NONE"),
    "evidence_origin": ("LOCAL", "EXTERNAL", "UNKNOWN"),
    "currency": ("UAH",),
    "j_class": ("CORE", "ACCEPTABLE", "OUTSIDE", "UNKNOWN"),
}

# ── ОГОЛОШЕНИЙ ПЕРЕЛІК ДОЗВОЛЕНОГО · АДРЕСА → ТИП ──────────────────────
КОНТЕКСТ = {
    "farm_id": НЕПРОЗОРЕ, "canonical_field_id": НЕПРОЗОРЕ,
    "crop": НЕПРОЗОРЕ, "crop_form": КОД,
    "harvest_season": РІК, "sowing_year": РІК,
    "sowing_event_id": НЕПРОЗОРЕ,
    "input_snapshot": ВІДПЕЧАТОК, "method_version": ВЕРСІЯ_ТЕКСТ,
    "assessment_id": НЕПРОЗОРЕ,
}
ДАТА_БЛОК = {
    "factual_single_day": ДАТА, "factual_interval": ІНТЕРВАЛ,
    "factual_sowing_date_is_available": ЛОГІЧНЕ,
    "factual_date_value_state": КОД, "date_provenance_class": КОД,
    "no_factual_date_reason": КОД,
}
ПРИСУД = {
    "class": КОД, "penalty_flag": КОД,
    "window_profile_id": НЕПРОЗОРЕ, "window_version": ВЕРСІЯ_ТЕКСТ,
    "why_not_established": КОДИ, "blockers": КОДИ,
    "weather_context_state": КОД, "working_horizon_state": КОД,
    "boundaries_state": КОД,
    "assessed_acceptable_from": ДАТА, "assessed_core_from": ДАТА,
    "assessed_core_to": ДАТА, "assessed_acceptable_to": ДАТА,
    "assessed_window_basis": КОД,
    "calendar_ceiling_rule": КОД,
    # Соя · DEC-054: погода року сівби всередині технологічного вікна.
    "soy_weather_favourable_from": ДАТА, "soy_weather_state": КОД, "soy_cold_risk": ЛОГІЧНЕ,

    "missing_profile_parameters": ПАРАМЕТРИ,
    "admissible_weather_years": ЧИСЛО,
    # Складається тут. Внутрішній текст на цю адресу не копіюється.
    "explanation": СКЛАДЕНИЙ,
}
КЛІТИНКА_СХЕМА = {
    "value_t_ha": ЧИСЛО, "value_uah_per_ha": ЧИСЛО,
    "value_uah_for_event": ЧИСЛО,
    "physical_low_t_ha": ЧИСЛО, "physical_high_t_ha": ЧИСЛО,
    "scenario_mode": КОД, "is_forecast": ЛОГІЧНЕ,
    "range_complete": ЛОГІЧНЕ, "area_state": КОД,
    "critical_unknown_count": ЧИСЛО,
    "response_extension_rule": КОД,
    "calendar_ceiling_rule": КОД,
    "low": ЧИСЛО, "central": ЧИСЛО, "high": ЧИСЛО,
    "units": КОД, "sign_is_actual_minus_reference": ЛОГІЧНЕ,
    "evidence_origin": КОД, "evidence_class": КОД,
    "evidence_strength": КОД, "conflict_state": КОД,
    "approval_state": КОД, "state": КОД, "reason": КОД,
    "blockers": КОДИ, "numeric_eligibility": КОД,
    "candidate_events": ЧИСЛО, "independent_fields": ЧИСЛО,
    "both_arms_present": ЛОГІЧНЕ,
    # Складається тут із оголошених кодів бази.
    "baseline_in_words": СКЛАДЕНИЙ,
    "reason_text": СКЛАДЕНИЙ,
}
ЦІНА = {
    "price_as_of": ДАТА, "price_class": КОД,
    "price_source_is_declared": ЛОГІЧНЕ,
    "vat_status": МІТКА, "delivery_basis": МІТКА, "currency": КОД,
    "price_snapshot": ВІДПЕЧАТОК,
}
# Ланки послідовності · ПЛОСКО й типовано. Вкладений словник станів
# профілю тут розгорнуто на три адреси саме тому, що неоголошена
# структура не перевіряється.
ЛАНКИ = {
    "actual_event": КОД, "verified_facts": КОД, "weather_context": КОД,
    "weather_point_is_declared": ЛОГІЧНЕ, "analog_candidates": КОД,
    "profile_state_j": КОД, "profile_state_s": КОД, "profile_state_f": КОД,
    "j_and_four_cells": КОД, "public_projection": КОД,
}
ПОРЯДОК_ЛАНОК = ("actual_event", "verified_facts", "weather_context",
                 "analog_candidates", "profile_state_j", "profile_state_s",
                 "profile_state_f", "j_and_four_cells", "public_projection")
ГОТОВНІСТЬ = {
    "cells_open": ІМЕНА_КЛІТИН, "cells_blocked": ІМЕНА_КЛІТИН,
    "named_blockers": КОДИ, "j_class": КОД,
}
КЛІТИНКИ = ("S_local", "S_external", "F_local", "F_external")

# Сумісність: попередня редакція віддавала кортежі імен.
КЛІТИНКА = tuple(КЛІТИНКА_СХЕМА)

# Адреси, де дата дозволена. Більше ніде в піддереві D2 дати не буває —
# ні полем, ні всередині тексту, ні всередині відпечатка.
ДОЗВОЛЕНІ_ДАТИ = (
    "sowing_date.factual_single_day",
    "sowing_date.factual_interval.from",
    "sowing_date.factual_interval.to",
    "price.price_as_of",
    "J.assessed_acceptable_from", "J.assessed_core_from",
    "J.assessed_core_to", "J.assessed_acceptable_to",
    # Соя · DEC-054: перший день сприятливого тепла ґрунту в році сівби.
    "J.soy_weather_favourable_from",
)

# Імена, яких у клієнтській проєкції не буває НІКОЛИ. Перелік дозволеного
# вище вже не пускає їх; це незалежний рубіж саме на ці імена — і він
# дивиться на ключі БЕЗ оглядки на регістр, і на значення теж.
СЛУЖБОВІ = ("planning_private", "exact_comparator_dates",
            "candidate_windows", "candidate_date", "policy_parameters",
            "machine_signals", "recommended_date", "optimal_window",
            "optimal_sowing_date", "shift_days", "solver_payload",
            "solver", "planner_signal", "suggested_date")
_СЛУЖБОВІ_НИЖНІ = tuple(і.casefold() for і in СЛУЖБОВІ)

ПРОЄКЦІЮ_ЗРОБЛЕНО = "PROJECTED_THROUGH_THE_DECLARED_ALLOWLIST"
СЛУЖБОВЕ_ЗНАЙДЕНО = "SERVER_ONLY_FIELD_FOUND_IN_THE_CLIENT_PROJECTION"
СЛУЖБОВЕ_У_ЗНАЧЕННІ = "SERVER_ONLY_NAME_FOUND_INSIDE_A_VALUE"
ДАТА_НЕ_НА_МІСЦІ = "A_DATE_APPEARS_OUTSIDE_THE_DECLARED_DATE_ADDRESSES"
ЦИФРА_В_ТЕКСТІ = "A_DIGIT_OR_A_MONTH_NAME_APPEARS_IN_COMPOSED_TEXT"
СТРУКТУРА_НЕ_ТА = "A_VALUE_HAS_A_STRUCTURE_THE_SCHEMA_DOES_NOT_DECLARE"
ЧИСТО = "NO_SERVER_ONLY_FIELD_IN_THE_CLIENT_PROJECTION"

_КОД = re.compile(r"^[A-Z][A-Z0-9_]{0,79}$")
_ПАРАМЕТР = re.compile(r"^[a-z][a-z0-9_.]{0,63}$")
_ДАТА = re.compile(r"^(\d{4})-(\d{2})-(\d{2})$")
_ВЕРСІЯ = re.compile(r"^[A-Za-z][A-Za-z0-9._/+\- ]{0,95}$")
_ЧОТИРИ_ЦИФРИ = re.compile(r"\d{4}")
_ВІДПЕЧАТОК = re.compile(r"^[^\s]{1,160}$")
_ЦИФРА = re.compile(r"\d")

# Повні словоформи місяців · саме форми, а не корені: «трави» й
# «травостій» місяцем не є, а «травня» й «травень» є.
_ФОРМИ_МІСЯЦІВ = (
    "січень січня січні лютий лютого лютому березень березня березні "
    "квітень квітня квітні травень травня травні червень червня червні "
    "липень липня липні серпень серпня серпні вересень вересня вересні "
    "жовтень жовтня жовтні листопад листопада листопаді грудень грудня "
    "грудні january february march april june july august september "
    "october november december"
).split()
# `may` стоїть ОКРЕМО: англійське «may» — звичайне слово, і
# самостійним календарним слідом його вважати не можна. Поряд із
# числом — можна.
_МІСЯЦІ = "|".join(_ФОРМИ_МІСЯЦІВ + ["may"])
_МІСЯЦІ_САМІ = "|".join(_ФОРМИ_МІСЯЦІВ)
_РИМСЬКІ = "XII|XI|IX|IV|VIII|VII|VI|III|II|I|X|V"

# Календарний слід у рядку. Кожен шаблон додано через ВІДТВОРЕНИЙ
# пропуск, не «про всяк випадок».
_ДАТО_ПОДІБНЕ = (
    re.compile(r"\d{4}[-./]\d{1,2}[-./]\d{1,2}"),
    re.compile(r"\d{1,2}[./]\d{1,2}[./]\d{2,4}"),
    re.compile(r"\b[0-3]?\d\.(?:0?[1-9]|1[0-2])\b(?!\.\d)"),
    # «20/04», «20-04», «20 04 2026» — те саме, іншим розділювачем.
    re.compile(r"\b[0-3]?\d[-/](?:0?[1-9]|1[0-2])\b"),
    re.compile(r"\b[0-3]?\d\s+[01]?\d\s+\d{4}\b"),
    re.compile(r"\b[0-3]?\d\s*(?:%s)\b" % _МІСЯЦІ, re.I),
    re.compile(r"\b(?:%s)\b" % _МІСЯЦІ_САМІ, re.I),
    re.compile(r"\b\d{4}-(?:0[1-9]|1[0-2])\b"),
    # «20.IV.2026», «20 IV» — римський місяць.
    re.compile(r"\b[0-3]?\d\s*[.\-/ ]\s*(?:%s)\b" % _РИМСЬКІ),
)
# Єдиний шаблон, якого версія має право не проходити: `v1.1` формою
# збігається з «1 січня». Замість нього версії заборонено чотирицифрове
# число, тобто рік.
_ІНДЕКС_ДЕНЬ_МІСЯЦЬ = 2

# ── СЛОВНИК СКЛАДЕНОГО ТЕКСТУ · БЕЗ ЦИФР І БЕЗ НАЗВ МІСЯЦІВ ───────────
ФРАЗИ_ПРИСУДУ = {
    "CORE": "фактична дата належить ядру погодженого вікна",
    "ACCEPTABLE": "фактична дата належить допустимій зоні вікна",
    "OUTSIDE": "фактична дата поза допустимою зоною вікна",
    "UNKNOWN": "клас своєчасності не встановлено",
}
ФРАЗИ_ПРИЧИН = {
    "INTERVAL_MIXED_J": "Підтверджений інтервал охоплює різні класи своєчасності або непідтримані дні.",
    "ABSENT_NO_OPERATION_JOURNAL_FOR_FIELD": "Для поля немає журналу операцій з фактичною датою сівби.",
    "ABSENT_NO_OPERATION_JOURNAL_FOR_EVENT": "Для цієї виробничої події немає запису фактичної дати сівби.",
    "INVALID_SELECTED_EVENT": "Обрана подія відсутня або неоднозначна в поточному знімку даних.",
    "EVENT_GRAIN_NOT_SUPPORTED_BY_D1": "Кілька виробничих подій не можна однозначно прив’язати до наявного сезонного результату.",
    "EVENT_RESULT_NOT_AVAILABLE": "Для обраної події цей результат недоступний; іншу подію не підставлено.",
    "G01_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE": "У весняному погодному ряді пропущено критичні температурні спостереження.",
    "G01_NO_PERSISTENT_SPRING_ONSET": "У погодному сценарії не підтверджено стійкого весняного прогрівання.",
    "G01_NO_COMPLETE_WINDOW": "У погодному сценарії не встановлено повного весняного вікна.",
    "G01_WINDOW_CENSORED_BY_DOMAIN": "Погодна історія є, але розраховане весняне вікно виходить за дозволену календарну межу моделі. Це обмеження моделі, а не доведене запізнення сівби.",
    "G02_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE": "У погодному ряді пропущено критичні осінні температури.",
    "G02_TERMINAL_STOP_UNCERTAIN": "Кінцевий осінній холод не підтверджено достатнім подальшим спостереженням.",
    "G02_NO_TERMINAL_AUTUMN_STOP": "У повному погодному році не підтверджено кінцевого осіннього холоду.",
    "G02_NO_THERMAL_WINDOW": "Осінній тепловий ресурс не утворює придатного вікна цього профілю.",
    "G02_WINDOW_CENSORED_BY_DOMAIN": "Осіннє вікно обрізане областю застосування профілю.",
    "NO_CONTRAST_NO_PENALTY": "Дата допустима; окремого контрасту для грошової оцінки немає.",
    "NO_ADMITTED_SOY_DATE_BEFORE_CALENDAR_CEILING": "За погодним сценарієм не встановлено придатної дати сої до календарної межі; порівняння з допустимою датою не вигадуємо.",
    "NO_QUALIFIED_SOY_CORE_BEFORE_CALENDAR_CEILING": "До календарної межі сої не встановлено повного ядра погодного вікна; межі ядра не вигадуємо.",
    "POLICY_NO_FEASIBLE_DAY_BEFORE_SOY_CEILING": "За чинною політикою до календарної межі сої не знайдено виконуваного дня принаймні в одному потрібному погодному році; повне майбутнє число не встановлено.",
    "SOY_CALENDAR_CEILING_NOT_BOUND": "Правило календарної межі сої не збігається з погодженими джерелами; оцінку зупинено.",
    "NO_INDEPENDENT_BF_SCALE": "Історії врожаїв недостатньо для незалежного масштабу майбутнього сценарію.",
    "NONPOSITIVE_BF_SCALE": "Історична база не встановлює додатного масштабу врожайності.",
    "NO_DAILY_SERIES_FOR_THIS_POINT": "Для метеоточки поля немає придатного добового ряду.",
    "NO_PRIOR_WEATHER": "Немає попередніх погодних років для кліматичного контексту.",
    "CLIMATE_TOO_OLD": "Погодний архів надто давній для цього контексту.",
    "NO_THREE_CONSECUTIVE_COMPLETE_YEARS": "Для трьох послідовних років не встановлено придатні вікна сівби; причина може бути в даних або межах моделі.",
    "DOMAIN_NOT_COVERED": "Дата виходить за область застосування погодженого профілю.",
    "OUT_OF_EXPERT_DOMAIN": "Відхилення виходить за область погодженої кривої відгуку.",
    "ZERO_OR_INVALID_Y_FOR_RATIO": "Фактичний нуль або непридатна врожайність не допускає відносного розрахунку.",
    "UNCERTAINTY_RANGE_INCOMPLETE": "Центральний сценарій обчислено; повний діапазон невизначеності не встановлено.",
    "INTERVAL_RANGE_ONLY": "Для підтвердженого інтервалу наведено діапазон без вигаданої центральної дати.",
    "INTERVAL_PARTLY_UNSUPPORTED": "Частина підтвердженого інтервалу не має числової опори; повний діапазон не встановлено.",
    "INTERVAL_NO_CONTRAST": "У допустимій частині інтервалу немає окремого контрасту; повну грошову оцінку не встановлено.",
    "POLICY_NO_FEASIBLE_DAY": "В одному з погодних сценаріїв правило не знайшло придатної можливості сівби.",
    "BASELINE_NO_FEASIBLE_DAY": "Базова практика виходить за доступну область сценарію.",
    "NO_ADMITTED_TERMINAL_EVENT": "Немає однозначної завершеної події для цієї оцінки.",
    "NO_CONFIRMED_EVENT_ID": "Ідентичність виробничої події не підтверджено.",
    "INSUFFICIENT_INDEPENDENT_PEERS": "Недостатньо незалежних зіставних полів у порівнюваних групах.",
    "LOCAL_CRITICAL_UNKNOWNS": "Забагато невідомих критичних умов для локального числового порівняння.",
    "LOCAL_REQUIRED_CONTEXT_UNKNOWN": "Не підтверджено обов’язкові факти для зіставності локальних посівів.",
    "LOCAL_CONTEXT_MISMATCH": "Відомі умови посівів не відповідають допускам локального порівняння.",
    "LOCAL_NO_REFERENCE_CLUSTER": "Немає придатної другої групи посівів у погодженій області порівняння.",
    "LOCAL_LOO_UNSTABLE": "Локальна оцінка нестійка до вилучення окремого поля.",
    "LOCAL_MODEL_MISMATCH": "Локальне відношення врожаїв виходить за погоджені межі моделі.",
    "INVALID_ARM_YIELD": "Врожайність порівняльної групи не допускає відносного розрахунку.",
    "NONINDEPENDENT_PEERS": "У порівняльних групах повторюються ті самі поля.",
    "LOCAL_DATE_CLASS_UNSUPPORTED": "Для потрібних класів строку немає локальної реакції з незалежних сезонів.",
    "NO_CURRENT_EVENT_AREA": "Площу конкретного посіву не підтверджено; сума на подію відсутня.",
    "NO_TERMINAL_EVENT_FOR_FIELD": "Немає підтвердженої завершеної події.",
    "AMBIGUOUS_LATEST_EVENT": "Останню завершену подію неможливо однозначно визначити.",
    "CONTRAST_EVALUATOR_NOT_CONNECTED":
        "розрахунок фізичного контрасту ще не підключено до виробничого зведення",
    "LOCAL_CONTRAST_DESIGN_NOT_VALIDATED":
        "зіставність умов і контроль змішування для локального ефекту не підтверджено",
    "FUTURE_POLICIES_NOT_DECLARED":
        "дві окремі політики вибору строку ще не визначено",
    "PROFILE_PATHWAY_NOT_APPROVED":
        "числовий профіль цієї культури не погоджено",
    "PROFILE_IS_REVIEW_ONLY":
        "картка профілю лишається в стані огляду",
    "NO_APPROVAL_CARRIER":
        "носія погодження Власника немає",
    "APPROVAL_DOES_NOT_COVER_THIS_PATHWAY":
        "погодження не покриває цього шляху",
    "PROFILE_PARAMETER_IS_NOT_DECLARED":
        "у профілі не оголошено потрібних параметрів вікна",
    "BIOLOGICAL_FORM_IS_NOT_DECLARED":
        "біологічну форму культури в профілі не оголошено",
    "REQUIRED_INDICATOR_IS_ABSENT_FROM_THE_SERIES":
        "оголошеного погодного показника в ряді немає",
    "NO_COMPLETE_HORIZON_YEARS":
        "жоден рік горизонту не дав величини",
    "THE_END_OF_AUTUMN_WARMTH_IS_NOT_REACHED_IN_THIS_YEAR":
        "кінця осіннього тепла у цьому ряді не досягнуто",
    "THE_THERMAL_THRESHOLD_IS_NEVER_REACHED_IN_THIS_YEAR":
        "теплового порога у цьому ряді не досягнуто",
    "WEATHER_CONTEXT_IS_INCOMPLETE":
        "погодний контекст неповний",
    "FIELD_HAS_NO_DECLARED_WEATHER_POINT":
        "для поля не оголошено метеоточки",
    "DECLARED_WEATHER_POINT_HAS_NO_DAILY_SERIES":
        "оголошена метеоточка не має добового ряду",
    "WORKING_HORIZON_IS_NOT_CHOSEN":
        "робочий горизонт не обрано",
    "NO_FACTUAL_SOWING_DATE":
        "записаної придатної дати сівби немає",
    "RECORD_IS_AN_INTERVAL_NOT_A_DAY":
        "запис є підтвердженим інтервалом, а не одним днем",
    "PROVENANCE_NOT_ADMITTED":
        "походження дати не допущене",
    "NO_SECOND_ARM_IN_THE_SAME_SEASON":
        "у межах того самого врожайного сезону другого плеча немає",
    "POOL_IS_ONE_SIDED":
        "пул кандидатів односторонній",
    "NO_CANDIDATES":
        "кандидатів порівняння немає",
    "EXTERNAL_HISTORICAL_PLUS_IS_NOT_ALLOWED_IN_V1":
        "зовнішній історичний плюс у цій версії не дозволено",
    "PRICE_GATE_IS_CLOSED":
        "цінові ворота закриті",
    "PRICE_GATE_IS_FOR_ANOTHER_CROP":
        "цінові ворота відкриті на іншу культуру",
    "FUTURE_BASE_IS_NOT_DECLARED":
        "майбутня база не оголошена",
    "NO_SOURCED_RESPONSE_CURVE":
        "джерельної кривої відгуку немає",
}
ФРАЗИ_БАЗИ = {
    "NEAREST_ACCEPTABLE_CONDITIONAL_REFERENCE":
        "порівняння з найближчою допустимою альтернативою за умовним кліматичним профілем",
    "INDEPENDENT_HISTORICAL_SCALE_POLICY_SCENARIO":
        "порівняння правил сівби на цілих історичних погодних сценаріях з незалежною базою врожайності",
    "MATCHED_LOCAL_DATE_GROUPS":
        "порівняння зіставних місцевих груп посівів того самого сезону",
    "LOCAL_DATE_RESPONSE_POLICY_SCENARIO":
        "порівняння правил сівби за місцевою реакцією класів строку з незалежних сезонів",
    "EARLIER_SOWING_IN_THE_SAME_SEASON":
        "порівняння з ранішим посівом того самого врожайного сезону",
    "LATER_SOWING_IN_THE_SAME_SEASON":
        "порівняння з пізнішим посівом того самого врожайного сезону",
    "BOTH_ARMS_IN_THE_SAME_SEASON":
        "порівняння з ранішим і пізнішим посівом того самого сезону",
    "NO_REFERENCE_ESTABLISHED":
        "бази порівняння не встановлено",
    "EXTERNAL_TRANSFERRED_CONTRAST":
        "перенесений зовнішній контраст, не місцеве плече",
    "DECLARED_FUTURE_BASE":
        "оголошена майбутня база політики",
}


def _дійсна_дата(значення):
    м = _ДАТА.match(значення) if isinstance(значення, str) else None
    if not м:
        return False
    рік, місяць, день = (int(ч) for ч in м.groups())
    if not 1900 <= рік <= 2100 or not 1 <= місяць <= 12:
        return False
    довгі = (1, 3, 5, 7, 8, 10, 12)
    високосний = рік % 4 == 0 and (рік % 100 != 0 or рік % 400 == 0)
    межа = 31 if місяць in довгі else 29 if (
        місяць == 2 and високосний) else 28 if місяць == 2 else 30
    return 1 <= день <= межа


def _скінченне(значення):
    return (isinstance(значення, (int, float))
            and not isinstance(значення, bool)
            and math.isfinite(значення))


def _дато_подібне(текст, крім_день_місяць=False):
    """Чи є в рядку календарний слід."""
    for індекс, шаблон in enumerate(_ДАТО_ПОДІБНЕ):
        if крім_день_місяць and індекс == _ІНДЕКС_ДЕНЬ_МІСЯЦЬ:
            continue
        if шаблон.search(текст):
            return True
    return False


def _службове_у_тексті(текст):
    низ = текст.casefold()
    return [і for і in _СЛУЖБОВІ_НИЖНІ if і in низ]


def _прийняти(значення, тип, імʼя=None):
    """Чи відповідає значення оголошеному типу. Повертає (так, причина)."""
    if значення is None:
        return False, "VALUE_IS_ABSENT"
    закритий = ЗАКРИТІ.get(імʼя)
    if тип == КОД:
        if not (isinstance(значення, str) and _КОД.match(значення)):
            return False, "NOT_A_CODE"
        if закритий and значення not in закритий:
            return False, "CODE_IS_OUTSIDE_THE_CLOSED_SET"
        return True, None
    if тип in (КОДИ, ПАРАМЕТРИ):
        шаблон = _КОД if тип == КОДИ else _ПАРАМЕТР
        причина = "NOT_A_CODE" if тип == КОДИ else "NOT_A_PARAMETER_NAME"
        if isinstance(значення, str) or not isinstance(значення,
                                                       (list, tuple)):
            return False, "NOT_A_LIST_OF_NAMES"
        if len(значення) > 32:
            return False, "TOO_MANY_NAMES"
        for к in значення:
            if not (isinstance(к, str) and шаблон.match(к)):
                return False, причина
        return True, None
    if тип == ІМЕНА_КЛІТИН:
        if isinstance(значення, str) or not isinstance(значення,
                                                       (list, tuple)):
            return False, "NOT_A_LIST_OF_NAMES"
        if len(значення) > len(КЛІТИНКИ):
            return False, "TOO_MANY_NAMES"
        for к in значення:
            if к not in КЛІТИНКИ:
                return False, "NOT_A_DECLARED_CELL_NAME"
        return True, None
    if тип == ПАРАМЕТР:
        return (True, None) if (isinstance(значення, str)
                                and _ПАРАМЕТР.match(значення)) else (
            False, "NOT_A_PARAMETER_NAME")
    if тип == ДАТА:
        return (True, None) if _дійсна_дата(значення) else (
            False, "NOT_AN_ISO_DATE")
    if тип == ІНТЕРВАЛ:
        if not isinstance(значення, dict):
            return False, "NOT_A_DATE_INTERVAL"
        # Рівно `from` і `to`, обидва обовʼязкові: інтервал із одним
        # краєм — це не інтервал, і саме з його краю раніше робили «день».
        if set(значення) != {"from", "to"}:
            return False, "INTERVAL_HAS_UNDECLARED_KEYS"
        for к in ("from", "to"):
            if not _дійсна_дата(значення[к]):
                return False, "NOT_AN_ISO_DATE"
        if значення["from"] > значення["to"]:
            return False, "INTERVAL_ENDS_BEFORE_IT_STARTS"
        return True, None
    if тип == ЧИСЛО:
        return (True, None) if _скінченне(значення) else (
            False, "NOT_A_FINITE_NUMBER")
    if тип == ЛОГІЧНЕ:
        return (True, None) if isinstance(значення, bool) else (
            False, "NOT_A_BOOLEAN")
    if тип == РІК:
        return (True, None) if (isinstance(значення, int)
                                and not isinstance(значення, bool)
                                and 1900 <= значення <= 2100) else (
            False, "NOT_A_YEAR")
    if тип in (НЕПРОЗОРЕ, МІТКА):
        межа = 160 if тип == НЕПРОЗОРЕ else 64
        if not isinstance(значення, str) or not значення.strip():
            return False, "NOT_A_NON_EMPTY_STRING"
        if len(значення) > межа:
            return False, "STRING_IS_TOO_LONG"
        if _дато_подібне(значення):
            return False, "A_DATE_IS_EMBEDDED_IN_THE_STRING"
        if _службове_у_тексті(значення):
            return False, "A_SERVER_ONLY_NAME_IS_EMBEDDED_IN_THE_STRING"
        return True, None
    if тип == ВЕРСІЯ_ТЕКСТ:
        if not (isinstance(значення, str) and _ВЕРСІЯ.match(значення)):
            return False, "NOT_A_VERSION_STRING"
        # Версія не несе чотирицифрового числа: рік у версії — це рік.
        if _ЧОТИРИ_ЦИФРИ.search(значення):
            return False, "A_FOUR_DIGIT_NUMBER_IS_NOT_A_VERSION"
        if _дато_подібне(значення, крім_день_місяць=True):
            return False, "A_DATE_IS_EMBEDDED_IN_THE_STRING"
        if _службове_у_тексті(значення):
            return False, "A_SERVER_ONLY_NAME_IS_EMBEDDED_IN_THE_STRING"
        return True, None
    if тип == ВІДПЕЧАТОК:
        if not (isinstance(значення, str) and _ВІДПЕЧАТОК.match(значення)):
            return False, "NOT_A_FINGERPRINT"
        # `quote/2026-09-20` — природна форма відпечатка знімка ціни, і
        # саме так дата виходила клієнтові. Відпечаток сканується.
        if _дато_подібне(значення):
            return False, "A_DATE_IS_EMBEDDED_IN_THE_STRING"
        if _службове_у_тексті(значення):
            return False, "A_SERVER_ONLY_NAME_IS_EMBEDDED_IN_THE_STRING"
        return True, None
    if тип == СКЛАДЕНИЙ:
        # На вхід цей тип не приймається ніколи: текст складає цей модуль.
        return False, "COMPOSED_TEXT_IS_NEVER_COPIED_FROM_THE_INPUT"
    return False, "UNDECLARED_TYPE"


def _взяти(джерело, схема):
    """Рівно оголошені адреси, і лише значення дозволеного типу.

    Повертає (взяте, відкинутих). ІМЕНА відкинутих адрес назовні не
    виходять: інакше заборонена назва зʼявилася б у клієнтському виході
    саме через звіт про те, що її прибрали.
    """
    д = джерело if isinstance(джерело, dict) else {}
    взяте, відкинуті = {}, []
    for імʼя, тип in схема.items():
        if тип == СКЛАДЕНИЙ or імʼя not in д:
            continue
        так, причина = _прийняти(д[імʼя], тип, імʼя)
        if так:
            взяте[імʼя] = д[імʼя]
        elif причина != "VALUE_IS_ABSENT":
            відкинуті.append(причина)
    return взяте, відкинуті


def _без_сліду(фрази):
    """Складений текст без цифр і без назв місяців. Порожній — це None."""
    цілі = [ф for ф in фрази if ф]
    текст = "; ".join(цілі)
    if not текст or _ЦИФРА.search(текст) or _дато_подібне(текст):
        return None
    return текст


# Соя · DEC-054. Без цифр і назв місяців: дата — окремим полем.
ФРАЗИ_СОЇ = {
    "FAVOURABLE_INSIDE_PREFERRED_PART": "Для сої вікно технологічне; у році сівби тепло ґрунту стало сприятливим уже в бажаній частині вікна.",
    "FAVOURABLE_ONLY_AFTER_PREFERRED_PART_COLD_RISK": "Для сої вікно технологічне; у році сівби тепло ґрунту стало сприятливим лише після бажаної частини вікна — ранній висів мав холодний ризик.",
    "NO_FAVOURABLE_DAY_IN_TECH_WINDOW_COLD_RISK": "Для сої вікно технологічне; у році сівби всередині вікна не було дня зі сприятливим теплом ґрунту — холодний ризик.",
    "NO_DAILY_WEATHER_FOR_THE_SOWING_YEAR": "Погоди року сівби немає — сприятливість усередині вікна сої не оцінено.",
}


def пояснення(присуд):
    """Публічне пояснення присуду · складене, не скопійоване."""
    п = присуд if isinstance(присуд, dict) else {}
    клас = п.get("class") if п.get("class") in ФРАЗИ_ПРИСУДУ else "UNKNOWN"
    коди = []
    for адреса in ("why_not_established", "blockers"):
        for к in (п.get(адреса) or ()):
            if isinstance(к, str) and к not in коди:
                коди.append(к)
    фрази = [ФРАЗИ_ПРИСУДУ[клас]]
    if п.get("soy_weather_state") in ФРАЗИ_СОЇ:
        фрази.append(ФРАЗИ_СОЇ[п["soy_weather_state"]])
    названі = [к for к in коди if к in ФРАЗИ_ПРИЧИН]
    фрази.extend(ФРАЗИ_ПРИЧИН[к] for к in названі)
    безіменні = [к for к in коди if к not in ФРАЗИ_ПРИЧИН]
    return {
        "explanation": _без_сліду(фрази),
        "explanation_is_composed_from_codes_not_copied": True,
        "explanation_facts": коди,
        "codes_without_a_phrase": безіменні,
        "composed_text_carries_no_digit_and_no_month_name": True,
    }


def опис_бази(вміст):
    """Публічний опис бази порівняння · складений із оголошених кодів."""
    в = вміст if isinstance(вміст, dict) else {}
    код = в.get("reference_arm")
    фраза = ФРАЗИ_БАЗИ.get(код) if isinstance(код, str) else None
    if фраза is None:
        фраза = ФРАЗИ_БАЗИ["NO_REFERENCE_ESTABLISHED"]
        код = "NO_REFERENCE_ESTABLISHED"
    if в.get("same_harvest_season") is False:
        фраза = "%s (поза межами одного врожайного сезону)" % фраза
    return {
        "baseline_in_words": _без_сліду([фраза]),
        "baseline_code": код if isinstance(код, str) else None,
        "baseline_in_words_is_composed_not_copied": True,
    }


def клітинка(вміст):
    """Одна з чотирьох клітин `S/F × local/external`.

    Порожня клітина — це НАЗВАНА відсутність, а не нуль: `state`,
    `reason` і перелік блокувань лишаються, значення немає.
    """
    в = вміст if isinstance(вміст, dict) else {}
    якщо, відкинуті = _взяти(в, КЛІТИНКА_СХЕМА)
    якщо.setdefault("state", "NOT_EVALUATED")
    якщо.setdefault("value_t_ha", None)
    якщо.setdefault("value_uah_per_ha", None)
    якщо.update(опис_бази(в.get("baseline")))
    codes = list(dict.fromkeys([*(якщо.get('blockers') or []), якщо.get('reason')]))
    якщо['reason_text'] = ' '.join(ФРАЗИ_ПРИЧИН[c] for c in codes if c in ФРАЗИ_ПРИЧИН)
    if якщо.get('response_extension_rule') == 'D2_LOW_BOUNDARY_PENALTY_V1':
        якщо['reason_text'] = (якщо['reason_text'] + ' За великих відхилень штраф обмежено останнім погодженим рівнем. Це експертне припущення, не виміряна втрата врожаю.').strip()
    if якщо.get('calendar_ceiling_rule') == 'D2_SOY_CALENDAR_CEILING_V1':
        якщо['reason_text'] = (якщо['reason_text'] + ' Для сої строк після календарної межі є пізнім незалежно від погоди.').strip()
        if str(якщо.get('state') or '').startswith('COMPUTED'):
            якщо['reason_text'] += ' Числовий сценарій застосовує чинну експертну LOW-криву, а не нові коефіцієнти.'
    якщо["value_is_absent_not_zero"] = (
        якщо.get("value_t_ha") is None
        and якщо.get("value_uah_per_ha") is None
        and якщо.get('low') is None and якщо.get('high') is None)
    якщо["rejected_by_the_type_check"] = sorted(set(відкинуті))
    return якщо


def проєкція(оцінка):
    """Внутрішня оцінка строку → клієнтська аналітична проєкція.

    Чотири клітини виходять окремо й не сумуються. Урожайний сезон
    названий завжди: без нього читач не знає, про який посів число.
    Ланки й готовність — ЧАСТИНА цього обʼєкта, а не супутній блок:
    усе, що їде поруч, не перевіряється.
    """
    о = оцінка if isinstance(оцінка, dict) else {}
    контекст, в_к = _взяти(о.get("context"), КОНТЕКСТ)
    дата, в_д = _взяти(о.get("date"), ДАТА_БЛОК)
    присуд, в_п = _взяти(о.get("J"), ПРИСУД)
    ціна, в_ц = _взяти(о.get("price"), ЦІНА)
    ланки, в_л = _взяти(о.get("chain"), ЛАНКИ)
    готовність, в_г = _взяти(о.get("readiness"), ГОТОВНІСТЬ)
    # The date permission is limited to the assessed recorded event. Reject
    # incomplete, wrong-year, unordered or classification-inconsistent windows.
    window_keys = ('assessed_acceptable_from', 'assessed_core_from',
                   'assessed_core_to', 'assessed_acceptable_to')
    window = [присуд.get(k) for k in window_keys]
    factual = дата.get('factual_single_day')
    valid = (isinstance(factual, str) and all(isinstance(v, str) for v in window)
             and all(v[:4] == factual[:4] for v in window)
             and window == sorted(window)
             and присуд.get('boundaries_state') == 'BOUNDARIES_ESTABLISHED'
             and присуд.get('assessed_window_basis') in (
                 'PRIOR_WEATHER_SELECTED_HORIZON',
                 'PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING',
                 'OWNER_TECHNOLOGICAL_WINDOW_DEC054'))
    if valid and присуд.get('assessed_window_basis') == 'OWNER_TECHNOLOGICAL_WINDOW_DEC054':
        valid = (контекст.get('crop') == 'Соя'
                 and присуд.get('calendar_ceiling_rule') == 'D2_SOY_CALENDAR_CEILING_V1'
                 and window[0][5:] == '04-20' and window[3][5:] == '05-10')
    if valid and присуд.get('assessed_window_basis') == 'PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING':
        valid = (контекст.get('crop') == 'Соя'
                 and присуд.get('calendar_ceiling_rule') == 'D2_SOY_CALENDAR_CEILING_V1'
                 and window[3][5:] == '05-10')
    if valid:
        kind = ('OUTSIDE' if factual < window[0] or factual > window[3]
                else 'CORE' if window[1] <= factual <= window[2] else 'ACCEPTABLE')
        valid = kind == присуд.get('class')
    if not valid:
        for key in (*window_keys, 'assessed_window_basis'):
            присуд.pop(key, None)
    присуд.update(пояснення(присуд))
    вихід = {
        "module_version": ВЕРСІЯ,
        "projection": ПРОЄКЦІЮ_ЗРОБЛЕНО,
        "context": контекст,
        "sowing_date": дата,
        "J": присуд,
        "cells": {імʼя: клітинка((о.get("cells") or {}).get(імʼя))
                  for імʼя in КЛІТИНКИ},
        "price": ціна,
        "chain": ланки,
        "chain_order": list(ПОРЯДОК_ЛАНОК),
        "readiness": готовність,
        "the_four_cells_are_separate_readings_not_four_incomes": True,
        "cells_are_never_summed": True,
        # Прапорець стоїть на ВИХОДІ, не на вході. Інакше рядок "2026",
        # відкинутий за типом, усе одно звітував би, що врожайний сезон
        # названий.
        "harvest_season_is_always_named": ("harvest_season" in контекст),
        # Прапорці НЕ містять службових імен: інакше вони самі ловилися б
        # у перевірці як знахідка.
        "no_prescription_is_projected": True,
        "the_evidence_and_the_reason_stay_visible": True,
        "allowlist_is_declared_not_derived": True,
        "every_allowed_address_is_typed": True,
        "free_text_is_composed_here_not_copied_from_the_input": True,
        "no_type_is_exempt_from_the_date_scan": True,
        "nothing_travels_beside_this_object": True,
        # Лише ПРИЧИНИ відмов, без імен відкинутих адрес: назва
        # забороненого поля не має зʼявлятися у виході навіть у звіті
        # про те, що її прибрали.
        "rejected_by_the_type_check": sorted(
            set(в_к + в_д + в_п + в_ц + в_л + в_г)),
    }
    return вихід


def _карта_типів():
    типи = {}
    for розділ, схема in (("context", КОНТЕКСТ), ("sowing_date", ДАТА_БЛОК),
                          ("J", ПРИСУД), ("price", ЦІНА), ("chain", ЛАНКИ),
                          ("readiness", ГОТОВНІСТЬ)):
        for імʼя, тип in схема.items():
            типи[(розділ, імʼя)] = тип
    for імʼя, тип in КЛІТИНКА_СХЕМА.items():
        for клітина in КЛІТИНКИ:
            типи[("cells", клітина, імʼя)] = тип
    return типи


_ТИПИ = _карта_типів()
# Оголошені типи, які НЕ бувають словником чи списком.
_СКАЛЯРНІ = (КОД, ДАТА, ЧИСЛО, ЛОГІЧНЕ, РІК, НЕПРОЗОРЕ, МІТКА,
             ПАРАМЕТР, ВЕРСІЯ_ТЕКСТ, ВІДПЕЧАТОК, СКЛАДЕНИЙ)


def перевірити_приватність(проєкція_або_блок, шлях=("d2",)):
    """Чи немає у ПІДДЕРЕВІ D2 службового поля, дати не на місці,
    календарного сліду у складеному тексті або структури не того виду.

    Перевіряються не лише ІМЕНА, а й ЗНАЧЕННЯ, і імена порівнюються без
    оглядки на регістр: саме на точному регістрі й на самих іменах ця
    перевірка й пропускала `Recommended_Date` та внутрішній текст із
    точною альтернативною датою на дозволеній адресі.

    Результат стосується лише типізованої проєкції. Повний транспорт
    і DOM перевіряють окремі інтеграційні тести.
    """
    службові, у_значеннях, дати, цифри, структура = [], [], [], [], []
    корінь = tuple(шлях)

    def відносна(адреса):
        return ".".join(адреса[len(корінь):])

    def тип_адреси(адреса):
        хвіст = адреса[len(корінь):]
        if len(хвіст) >= 3 and хвіст[0] == "cells":
            return _ТИПИ.get(("cells",) + хвіст[1:3])
        if len(хвіст) >= 2:
            return _ТИПИ.get((хвіст[0], хвіст[1]))
        return None

    def обійти(вузол, адреса):
        if isinstance(вузол, (dict, list, tuple)):
            if тип_адреси(адреса) in _СКАЛЯРНІ:
                структура.append(".".join(адреса))
        if isinstance(вузол, dict):
            for ключ, значення in вузол.items():
                нова = адреса + (str(ключ),)
                if str(ключ).casefold() in _СЛУЖБОВІ_НИЖНІ:
                    службові.append(".".join(нова))
                обійти(значення, нова)
        elif isinstance(вузол, (list, tuple)):
            for індекс, значення in enumerate(вузол):
                обійти(значення, адреса + ("[%d]" % індекс,))
        elif isinstance(вузол, str):
            адр = ".".join(адреса)
            тип = тип_адреси(адреса)
            if _службове_у_тексті(вузол):
                у_значеннях.append(адр)
            if тип == СКЛАДЕНИЙ:
                # Складений текст не має ні цифри, ні назви місяця:
                # «сійте у квітні» цифр не містить, а строк називає.
                if _ЦИФРА.search(вузол) or _дато_подібне(вузол):
                    цифри.append(адр)
                return
            if відносна(адреса) in ДОЗВОЛЕНІ_ДАТИ:
                if not _дійсна_дата(вузол):
                    структура.append(адр)
                return
            if _дато_подібне(вузол, крім_день_місяць=(тип == ВЕРСІЯ_ТЕКСТ)):
                дати.append(адр)
            elif тип == ВЕРСІЯ_ТЕКСТ and _ЧОТИРИ_ЦИФРИ.search(вузол):
                дати.append(адр)

    обійти(проєкція_або_блок, корінь)
    знахідки = {СЛУЖБОВЕ_ЗНАЙДЕНО: службові,
                СЛУЖБОВЕ_У_ЗНАЧЕННІ: у_значеннях,
                ДАТА_НЕ_НА_МІСЦІ: дати, ЦИФРА_В_ТЕКСТІ: цифри,
                СТРУКТУРА_НЕ_ТА: структура}
    стани = [с for с, адреси in знахідки.items() if адреси]
    return {
        "module_version": ВЕРСІЯ,
        "passed": not стани,
        "state": стани[0] if стани else ЧИСТО,
        "states": стани,
        "server_only_fields_found": службові,
        "server_only_names_inside_values": у_значеннях,
        "dates_outside_the_declared_addresses": дати,
        "digits_in_composed_text": цифри,
        "malformed_values_at_declared_addresses": структура,
        "scope": ".".join(шлях),
        "names_and_values_are_both_checked": True,
        "names_are_compared_without_case": True,
        "no_type_is_exempt_from_the_date_scan": True,
        "scope_is_the_d2_subtree_not_the_whole_screen_payload": True,
        "why_scoped": "типізована проєкція; повна відповідь і DOM перевіряються окремо",
        "hiding_a_field_with_css_is_not_a_privacy_measure": True,
    }


def специфікація():
    return {
        "module_version": ВЕРСІЯ,
        "principle": ("перелік дозволеного, тип кожної адреси і текст, "
                      "складений тут, а не скопійований"),
        "allowlist": {"context": dict(КОНТЕКСТ),
                      "sowing_date": dict(ДАТА_БЛОК),
                      "J": dict(ПРИСУД), "cell": dict(КЛІТИНКА_СХЕМА),
                      "price": dict(ЦІНА), "chain": dict(ЛАНКИ),
                      "readiness": dict(ГОТОВНІСТЬ),
                      "cells": list(КЛІТИНКИ)},
        "closed_sets": {к: list(v) for к, v in ЗАКРИТІ.items()},
        "date_addresses": list(ДОЗВОЛЕНІ_ДАТИ),
        "server_only_names": list(СЛУЖБОВІ),
        "composed_text_addresses": sorted(
            імʼя for схема in (ПРИСУД, КЛІТИНКА_СХЕМА)
            for імʼя, тип in схема.items() if тип == СКЛАДЕНИЙ),
        "composed_text_vocabulary": {
            "verdict": dict(ФРАЗИ_ПРИСУДУ), "reason": dict(ФРАЗИ_ПРИЧИН),
            "baseline": dict(ФРАЗИ_БАЗИ)},
        "chain_order": list(ПОРЯДОК_ЛАНОК),
        "privacy_scope": "піддерево D2, не весь payload екрана",
        "privacy_checks_names_and_values": True,
        "privacy_compares_names_without_case": True,
        "no_type_is_exempt_from_the_date_scan": True,
        "composed_text_carries_no_digit_and_no_month_name": True,
        "client_files_are_not_touched_by_this_module": True,
        "four_cells_are_never_summed": True,
    }
