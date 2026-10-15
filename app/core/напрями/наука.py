# -*- coding: utf-8 -*-
"""Світова наукова бібліотека відгуку · ОДИН авторитет, офлайн, без господарств.

ЩО ЦЕ ТАКЕ. Версійований реєстр СВІТОВИХ дослідницьких фактів про відгук
урожаю на генотип і на густоту стояння, плюс правила, за якими один такий
факт стає придатним до конкретного поле-сезону. Усе, що тут лежить, —
опубліковане; усе, що стосується господарства, лишається у приватних
даних і в цей файл не потрапляє.

ЧОТИРИ РЕЧІ, ЯКІ ЦЕЙ МОДУЛЬ РОБИТЬ.

    1. ЧИТАЄ реєстр `params/global_crop_response_evidence_v1.json`;
    2. ПЕРЕВІРЯЄ його: запис, оголошений виконуваним без напряму
       порівняння, без знаменника відсотка, без воріт культури й
       середовища або без джерела, реєстр відхиляє;
    3. ПІДБИРАЄ записи за АГРОНОМІЧНИМ контекстом поля — культура, водний
       режим, стан дефіциту в критичній фазі, позиція записаної норми
       щодо власної практики господарства. Країна в записі лишається
       провенансом і НЕ бере участі у підборі;
    4. ПЕРЕКЛАДАЄ опублікований контраст у відношення
       `R = очікуване при альтернативі / очікуване при записаному`, не
       втрачаючи орієнтації й знаменника.

ЧОГО ТУТ НЕ З'ЯВЛЯЄТЬСЯ. Жодного «за замовчуванням 3 %». Жодної
екстраполяції за межі опублікованого контрасту. Жодного переводу
насінин у рослини, кілограмів у насінини чи тренду за рік селекції в
ефект заміни названого гібрида. Жодного мережевого запиту в рантаймі.
"""
import io
import json
import os
import re

from app.core import evidence_runtime as E

ВЕРСІЯ = "screen03-global-evidence/1.0.0"
ФАЙЛ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params",
                    "global_crop_response_evidence_v1.json")

# ── РОЛІ ЗАПИСУ ───────────────────────────────────────────────────────────
ВИКОНУВАНИЙ = "ELIGIBLE_EXECUTABLE_CONTRAST"
ЛИШЕ_КОНТЕКСТ = "CONTEXT_ONLY"
# ТРЕТЯ РОЛЬ · ЕКСПЕРТНА МОДЕЛЬ ВІДГУКУ.
#
# Owner GO 2026-10-11 дозволив версійні ЕКСПЕРТНІ кількісні криві
# відгуку норми висіву з LOW-доказовістю, явними припущеннями й
# діапазонами чутливості. Це НЕ опублікований контраст: роль окрема
# саме для того, щоб експертна крива НІКОЛИ не пройшла воротами
# виконуваного запису й не вдала з себе виміряне відношення.
#
# Що вона може: знакове умовне `ΔY` і — під чинними ціновими воротами —
# умовну ВАЛОВУ гривню, обидва підписані як експертні й низькодоказові.
# Чого вона не може НІКОЛИ: історично доведеної причини, P2-брони,
# канонічних грошей конверта, припису сівалці, ROI.
ЕКСПЕРТНА_МОДЕЛЬ = "EXPERT_RESPONSE_MODEL"
# ЧЕТВЕРТА РОЛЬ · ДОВІДКОВА СМУГА В ЗАПИСАНІЙ ОДИНИЦІ.
#
# GO §C: «If wheat is in kg/ha without TKW/germination, do not invent a
# historical seed count; match a valid kg-based study if actually
# comparable, otherwise show named unknown AND a conditional sowing-rate
# reference in its own unit.»
#
# Друга половина цієї фрази — ця роль. Вона існує саме тому, що в даних
# господарства НЕМА ні ТКВ, ні схожості: кількість насінин із маси не
# виводиться ніколи, але агрономічну довідку в тій самій масі показати
# можна й треба.
#
# Ворота цієї ролі СУВОРІ У ЗВОРОТНИЙ БІК. Експертна модель мусить
# довести, що видно, ЩО в ній експертне. Довідкова смуга мусить довести,
# що вона НЕ МОЖЕ дати числа: ні форми кривої, ні множників чутливості,
# ні відношення, ні оптимуму, ні гривні. Інакше «довідка» тихо стала б
# ще одним коефіцієнтом урожайності — саме те, що GO забороняє:
# «source-only recommendations/ranges must not silently become
# scientific yield coefficients».
ДОВІДКОВА_СМУГА = "EXPERT_RATE_REFERENCE_IN_RECORDED_UNIT"
РОЛІ = (ВИКОНУВАНИЙ, ЛИШЕ_КОНТЕКСТ, ЕКСПЕРТНА_МОДЕЛЬ, ДОВІДКОВА_СМУГА)

# Станом, коли довідки для цієї культури в записаній одиниці просто
# немає, лишається НАЗВАНА відсутність, а не вигадана смуга.
БЕЗ_ДОВІДКИ = "NO_RATE_REFERENCE_EXISTS_FOR_THIS_CROP_IN_THE_RECORDED_UNIT"

# ── ЕКСПЕРТНА МОДЕЛЬ · СТАНИ Й ВИДИ НЕВИЗНАЧЕНОСТІ ───────────────────────
ЕКСПЕРТНА_ЧУТЛИВІСТЬ = "EXPERT_SENSITIVITY_NOT_A_MEASURED_INTERVAL"
# Рід форми, що йде через ВИПРОБУВАНІ плечі джерела.
ФОРМА_НА_ПЛЕЧАХ = "PIECEWISE_LINEAR_ON_SOURCE_ARMS"
# Рід чутливості, похідної зі СПОСТЕРЕЖЕНОГО розкиду джерела.
СПОСТЕРЕЖЕНИЙ_РОЗКИД = "OBSERVED_SITE_YEAR_BY_GENOTYPE_SPREAD"
# Закритий перелік: кожен рід мусить заперечувати довірчий інтервал.
РОДИ_ЧУТЛИВОСТІ = frozenset((ЕКСПЕРТНА_ЧУТЛИВІСТЬ, СПОСТЕРЕЖЕНИЙ_РОЗКИД))


def не_на_плечах_і_не_визнано(м, на_плечах):
    """Припущену форму треба визнати; форму на плечах — ні."""
    return (not на_плечах) and м.get("shape_is_an_expert_assumption") is not True


def _огортаюча_перетинає_нуль(м):
    """Чи хоч одна страта САМА показує перетин нуля спостереженим."""
    for с in (м.get("strata") or ()):
        о = с.get("observed_signed_envelope_at_the_top_arm") or {}
        if о.get("envelope_crosses_zero") is True:
            return True
    return False
ПОЗА_ОПОРОЮ_МОДЕЛІ = "RATE_IS_OUTSIDE_THE_MODEL_SUPPORT"
ОДИНИЦЯ_НЕ_ТА = "RATE_UNIT_DOES_NOT_MATCH_THE_MODEL_BASIS"
МАСА_БЕЗ_ТКВ = "RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED"
СТРАТУ_НЕ_ВИЗНАЧЕНО = "NO_STRATUM_CONDITION_MATCHES_THIS_FIELD_SEASON"
СТРАТА_БЕЗ_ЕФЕКТУ = "THE_STRATUM_ITSELF_REPORTS_NO_DETECTABLE_EFFECT"
БЕЗ_БАЗИ_ВРОЖАЮ = "NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE"

# ── ПРИДАТНІСТЬ ЗАПИСАНОЇ НОРМИ ДЛЯ УМОВ ПОЛЯ ────────────────────────────
#
# Головне питання Власника не «що було б при 65 тисячах», а «ми посіяли
# 80 — для цих умов це правильно чи неправильно, він утратив чи
# заробив». Тому первинний вихід шару — ПРИСУД про ЗАПИСАНУ норму
# проти довідки, що є РЕЗУЛЬТАТОМ агрономічної оцінки, а не входом,
# обраним заради грошей.
ПРИДАТНА = "RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS"
НИЖЧЕ_ДОВІДКИ = "RECORDED_RATE_IS_BELOW_THE_CONDITION_REFERENCE"
ВИЩЕ_ДОВІДКИ = "RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE"
ВИЩЕ_БЕЗ_КАРИ = "RECORDED_RATE_IS_ABOVE_THE_REFERENCE_BUT_NO_PENALTY_IS_SUPPORTED"
# ── ВІДГУК ПЛОСКИЙ АБО НЕВИЯВНИЙ ─────────────────────────────────────────
#
# Координатор #6108397864 §1C і §7.2 вимагають, щоб це був ОКРЕМИЙ стан,
# а не різновид невідомого й не нуль. «Джерело не виявило різниці» —
# це відповідь про МЕЖУ ЧУТЛИВОСТІ джерела, і вона не те саме, що
# «норма придатна» або «про норму нічого не відомо».
ВІДГУК_ПЛОСКИЙ = "RESPONSE_IS_FLAT_OR_UNDETECTABLE_FOR_THESE_CONDITIONS"
# ── ПРИДАТНІСТЬ НЕ ОЦІНЮВАНА ─────────────────────────────────────────────
#
# §3: «every attempted case must have a true classification». Тому
# навіть там, де ні присуду, ні числа бути не може, поле-сезон несе
# КЛАСИФІКАЦІЮ, а не тишу. Причина лежить поруч окремо.
НЕ_ОЦІНЮВАНА = "SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON"
ПРИДАТНІСТЬ_НЕВИЗНАЧЕНА = НЕ_ОЦІНЮВАНА

# Словник присудів КАНОНІЧНОЇ КНИГИ — рівно пʼять станів, як назвав
# координатор. Він не розширюється.
ПРИСУДИ = (НИЖЧЕ_ДОВІДКИ, ПРИДАТНА, ВИЩЕ_ДОВІДКИ, ВІДГУК_ПЛОСКИЙ,
           НЕ_ОЦІНЮВАНА)

# ── ШОСТИЙ ПРИСУД · ЛИШЕ В ЕКСПЕРТНОЇ БІБЛІОТЕКИ ───────────────────────
#
# ЧОМУ ВІН ОКРЕМО, А НЕ ШОСТИМ У `ПРИСУДИ`. Книга має РОЛЬ інтервалу:
# її рядок сам каже, смуга це, точка, верхня чи нижня межа, — тому
# «усередині смуги книги» завжди є агрономічним твердженням. Бібліотека
# такої ролі не мала: її `condition_reference` буває і рекомендацією
# джерела, і просто двома випробуваними плечима. Там, де друге,
# придатність НЕ ОЦІНЮЄТЬСЯ — і це не «не змогли» (`НЕ_ОЦІНЮВАНА`), а
# «орієнтира для такої оцінки не існує». Злити ці два стани означало б
# втратити саме ту різницю, яку приймання вимагає розрізняти: брак
# ДАНИХ проти межі МЕТОДУ.
#
# `ПРИСУД_У_КЛАС` у `часові_читання` читає присуди КНИГИ, тому його
# закрита множина лишається пʼятьма станами, і тест на їхню рівність
# далі чинний.
ОРІЄНТИРА_НЕМА = "SUITABILITY_NOT_ASSESSED_NO_AGRONOMIC_REFERENCE_EXISTS"
ПРИСУДИ_БІБЛІОТЕКИ = ПРИСУДИ + (ОРІЄНТИРА_НЕМА,)

# Основи, у яких експертна модель узагалі має право бути оголошеною.
# Переліку достатньо рівно тому, що ПЕРЕВІДНИХ правил між ними немає:
# модель працює у СВОЇЙ основі або не працює зовсім.
ОСНОВИ_ЕКСПЕРТНОЇ_МОДЕЛІ = (
    "SOWN_SEEDS_PER_HA",            # посіяні насінини на гектар
    "SOWN_SEEDS_PER_SQ_M",          # посіяні насінини на квадратний метр
    "ESTABLISHED_PLANTS_PER_HA",    # фактичне стояння на гектар
    "ESTABLISHED_PLANTS_PER_SQ_M",  # фактичне стояння на квадратний метр
    "GERMINABLE_SEEDS_PER_SQ_M",    # схожі насінини на квадратний метр
    "PURE_LIVE_SEEDS_PER_SQ_M",     # чисті живі насінини (PLS)
    "SOWN_KG_PER_HA",               # маса на гектар
)

# ── ПІДТИПИ НАПРЯМУ D1 ────────────────────────────────────────────────────
ГЕНОТИП = "GENOTYPE"
ГУСТОТА = "SEEDING_DENSITY"

# ── ВИДИ ОПУБЛІКОВАНОГО ЕФЕКТУ ───────────────────────────────────────────
ВІДНОШЕННЯ = "RATIO_TREATMENT_OVER_CONTROL"
ТРЕНД_ЗА_РІК = "ABSOLUTE_DELTA_PER_BREEDING_YEAR"
# ТАБЛИЦЯ ПЛЕЧЕЙ · ДРУГА ФОРМА ЧИСЛОВОГО ДОКАЗУ.
#
# Перша редакція приймала виконуваний запис ЛИШЕ як одне пулове
# відношення. Справжній source-level доказ так не приходить: польовий
# факторний дослід публікує ТАБЛИЦЮ плечей — по врожаю на кожен рівень
# густоти, з власним LSD. Викласти її одним відношенням означало б або
# вибрати одне плече й замовчати решту, або видати один дослід за
# пʼятдесят окремих «джерел».
#
# Тому тут другий вид ефекту. Він нічого не послаблює: його гілка
# валідації вимагає БІЛЬШОГО за гілку відношення — самі плечі, оголошену
# опору, оголошену одиницю рівня й підставу значимості.
ТАБЛИЦЯ_ПЛЕЧЕЙ = "ARM_TABLE_OF_SIGNED_CONTRASTS"
ВИДИ_З_ЧИСЛОМ = (ВІДНОШЕННЯ, ТАБЛИЦЯ_ПЛЕЧЕЙ)

# ── ВОДНИЙ РЕЖИМ · із записів, не з вигаданого порога ────────────────────
БЕЗ_ПОЛИВУ = "RAINFED_NO_IRRIGATION_RECORD"
РЕЖИМ_НЕ_ЗАПИСАНИЙ = "WATER_REGIME_NOT_RECORDED"
ПОЛИВ = "IRRIGATED"
ФЕРТИГАЦІЯ = "FERTIGATED"

# ── ДЕФІЦИТ У КРИТИЧНІЙ ФАЗІ · класифікатор P1, не свій ──────────────────
ДЕФІЦИТ_ЄСТЬ = "CRITICAL_PHASE_WATER_DEFICIT_PRESENT"
ДЕФІЦИТ_НЕМА = "CRITICAL_PHASE_WATER_DEFICIT_ABSENT"
ДЕФІЦИТ_НЕВІДОМО = "CRITICAL_PHASE_WATER_DEFICIT_UNKNOWN"

# ── ПОЗИЦІЯ ЗАПИСАНОЇ НОРМИ ЩОДО ВЛАСНОЇ ПРАКТИКИ ГОСПОДАРСТВА ───────────
# Контроль джерела — «густота, найближча до місцевої практики». Тому
# відповідь на питання «чи записана норма мапиться на контроль» дають
# ВЛАСНІ записи господарства тієї самої культури того самого сезону, а не
# зовнішній регіональний орієнтир.
НА_ПРАКТИЦІ_АБО_НИЖЧЕ = "AT_OR_BELOW_LOCAL_PRACTICE"
ВИЩЕ_ПРАКТИКИ = "ABOVE_LOCAL_PRACTICE"
ПРАКТИКА_НЕ_ВСТАНОВЛЕНА = "LOCAL_PRACTICE_NOT_ESTABLISHED"

# ── КЛАСИ ОДИНИЦІ НОРМИ ВИСІВУ · чотири РІЗНІ виміри ────────────────────
# Насінини, тисячі насінин, кілограми й фактично отримані рослини — це не
# одне число в різних обгортках. Перевідного правила між ними тут немає.
НАСІНИН_ГА = "SEEDS_PER_HA"
ТИС_НАСІНИН_ГА = "THOUSAND_SEEDS_PER_HA"
НАСІНИН_М2 = "SEEDS_PER_M2"
КГ_ГА = "KG_PER_HA"
РОСЛИН_ГА = "ESTABLISHED_PLANTS_PER_HA"
БЕЗ_ОДИНИЦІ = "UNQUALIFIED"
НЕ_РОЗІБРАНО = "UNPARSEABLE"

# Класи, зведені до спільної шкали «кількість насінин на гектар». Це
# десятковий префікс того самого виміру, а не агрономічний перевід.
ШКАЛА_НАСІНИН = {НАСІНИН_ГА: 1.0, ТИС_НАСІНИН_ГА: 1000.0,
                  НАСІНИН_М2: 10000.0}

# ── ЧОМУ ЗАПИС НЕ ПІДІЙШОВ ───────────────────────────────────────────────
ІНШИЙ_ПІДТИП = "RECORD_IS_FOR_ANOTHER_D1_SUBTYPE"
КУЛЬТУРА_НЕ_ТА = "RECORD_IS_FOR_ANOTHER_CROP_GROUP"
КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА = "RECORDED_CROP_NAME_IS_NOT_MAPPED_TO_A_CROP_GROUP"
РЕЖИМ_НЕ_ТОЙ = "FIELD_WATER_REGIME_IS_OUTSIDE_THE_SOURCE_GATE"
РЕЖИМ_ВИКЛЮЧЕНО = "FIELD_WATER_REGIME_IS_EXPLICITLY_EXCLUDED_BY_THE_SOURCE"
БРАКУЄ_КОНТЕКСТУ = "REQUIRED_AGRONOMIC_CONTEXT_KEY_IS_NOT_ESTABLISHED"
БРАКУЄ_ЗАПИСУ = "REQUIRED_FARM_RECORD_IS_ABSENT"
МАПІНГ_НЕ_НА_КОНТРОЛЬ = "RECORDED_PRACTICE_DOES_NOT_MAP_TO_THE_SOURCE_CONTROL"
ЛИШЕ_КОНТЕКСТНИЙ = "RECORD_IS_CONTEXT_ONLY_AND_CARRIES_NO_TRANSFERABLE_NUMBER"
ПОЗА_ОПОРОЮ = "RECORDED_RATE_LIES_OUTSIDE_THE_TESTED_SUPPORT_OF_THE_SOURCE"
ОДИНИЦЯ_НЕ_НА_ШКАЛІ = "RECORDED_UNIT_CANNOT_BE_PLACED_ON_THE_SOURCE_SCALE"
# ТРИ РІЗНІ СТАНИ, А НЕ ОДИН НУЛЬ.
#
# Я прирівняв «|Δ| менше за LSD» до нуля й віддавав відношення рівно
# 1.0. Це статистична помилка: НЕвідхилення значимості не доводить, що
# ефект нульовий. Воно означає рівно одне — дослід НЕ ЗМІГ виявити
# різницю, менша за його власну роздільну здатність. Доведена
# еквівалентність — окреме твердження, якого це джерело не робило, бо
# equivalence-тесту в ньому немає.
НЕ_ВИЯВЛЕНО_ЕФЕКТУ = "NO_EFFECT_DETECTED_WITHIN_THE_SOURCE_RESOLUTION"
ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА = "EQUIVALENCE_WAS_NOT_TESTED_BY_THIS_SOURCE"
ПОСІВ_НЕ_СТОЯННЯ = "SOWN_SEEDS_ARE_AN_UPPER_BOUND_ON_THE_STAND_NOT_THE_STAND"

_КЕШ = {}


def _читати(шлях=ФАЙЛ):
    with io.open(шлях, encoding="utf-8") as ф:
        return json.load(ф)


# ── РОЛЬ, ЯКУ ПРОДУКТОВИЙ ЗАВАНТАЖУВАЧ ВІДХИЛЯЄ ЗАВЖДИ ──────────────────
#
# Синтетичний числовий оракул §12.1 вигаданий координатором ЛИШЕ для
# арифметичного тесту. Додаток вимагає буквально: «Production loader
# мусить відмовити запису з `SYNTHETIC_TEST_ONLY`, навіть якщо його
# schema повна.» Тому відмова стоїть у САМОМУ читачі реєстру, а не в
# якомусь місці далі за течією: повна схема не робить запис доказом, і
# пройти в рантайм він не має права за жодних умов.
СИНТЕТИЧНА_ТІЛЬКИ_ТЕСТ = "SYNTHETIC_TEST_ONLY"


def реєстр(шлях=ФАЙЛ, перечитати=False):
    """Реєстр світових доказів · синтетика відкидається на вході.

    Читається один раз на процес. Запис із роллю
    `SYNTHETIC_TEST_ONLY` до рантайму НЕ потрапляє: він викидається
    тут, а факт викидання лишається видимим у
    `synthetic_test_only_records_refused`.
    """
    if перечитати or шлях not in _КЕШ:
        дані = _читати(шлях)
        записи = дані.get("records")
        if isinstance(записи, list):
            синтетичні = [з for з in записи
                          if isinstance(з, dict)
                          and з.get("role") == СИНТЕТИЧНА_ТІЛЬКИ_ТЕСТ]
            if синтетичні:
                дані = dict(дані)
                дані["records"] = [з for з in записи if з not in синтетичні]
                дані["synthetic_test_only_records_refused"] = [
                    (з.get("model_id") or з.get("evidence_id"))
                    for з in синтетичні]
                дані["why_refused"] = (
                    "запис оголошений лише для тесту. Повна схема не "
                    "робить його доказом, і в продуктову оцінку він не "
                    "входить за жодних умов")
            else:
                дані = dict(дані)
                дані.setdefault("synthetic_test_only_records_refused", [])
        _КЕШ[шлях] = дані
    return _КЕШ[шлях]


# ── ПЕРЕВІРКА СХЕМИ · виконуваний запис без знаменника не живе ───────────

ОБОВʼЯЗКОВІ_ДЖЕРЕЛА = ("authors", "year", "title", "journal", "doi",
                        "publication_type", "design")


def перевірити(дані=None):
    """Проблеми реєстру. Порожній список — реєстр придатний до рантайму."""
    дані = дані if дані is not None else реєстр()
    проблеми = []
    якщо = проблеми.append
    if not str(дані.get("schema") or "").startswith(
            "fieldfactor.global-crop-response-evidence/"):
        якщо({"where": "schema", "problem": "UNKNOWN_REGISTRY_SCHEMA"})
    if дані.get("farm_data_present"):
        якщо({"where": "farm_data_present",
              "problem": "FARM_DATA_MUST_NEVER_LIVE_IN_THE_WORLD_REGISTRY"})
    if дані.get("runtime_network_access"):
        якщо({"where": "runtime_network_access",
              "problem": "RUNTIME_MUST_NOT_DEPEND_ON_A_LIVE_QUERY"})
    карта = ((дані.get("crop_groups") or {}).get("map") or {})
    if not карта:
        якщо({"where": "crop_groups.map", "problem": "CROP_GROUP_MAP_EMPTY"})
    ідентифікатори = set()
    for запис in дані.get("records") or ():
        ід = запис.get("evidence_id")
        if not ід:
            якщо({"where": "records", "problem": "RECORD_WITHOUT_EVIDENCE_ID"})
            continue
        if ід in ідентифікатори:
            якщо({"where": ід, "problem": "DUPLICATE_EVIDENCE_ID"})
        ідентифікатори.add(ід)
        if запис.get("subtype") not in (ГЕНОТИП, ГУСТОТА):
            якщо({"where": ід, "problem": "UNKNOWN_D1_SUBTYPE"})
        if запис.get("role") not in РОЛІ:
            якщо({"where": ід, "problem": "UNKNOWN_RESEARCH_ROLE"})
        джерело = запис.get("source") or {}
        for поле in ОБОВʼЯЗКОВІ_ДЖЕРЕЛА:
            # DOI є не в кожного справжнього джерела: репозиторні
            # публікації мають handle. Ворота лишаються воротами —
            # відсутність DOI мусить бути НАЗВАНОЮ разом із тим
            # ідентифікатором, який справді існує. Тихо пропустити
            # порожнє поле не можна як раніше, так і тепер.
            if (поле == "doi" and джерело.get("doi") in (None, "", [])
                    and джерело.get("identifier")
                    and джерело.get("doi_absent_because")):
                continue
            # ── АТРИБУЦІЯ, ЯКОЇ НЕ ЗВІРЕНО · НАЗВАНА, А НЕ ВИГАДАНА ──
            #
            # Частина карток методичного пакета несе DOI, URL і таблицю
            # плечей, але не несе авторів із роком — або джерело
            # інституційне (описовий список AHDB), і авторів у нього
            # немає за природою. Два виходи були погані обидва: вигадати
            # прізвище (рівно той дефект, який уже закривався) або
            # відкинути справжні плечі.
            #
            # Третій вихід: оголосити ВІДСУТНІСТЬ звіреної атрибуції
            # прямо, разом із ідентифікатором, який справді існує. Тоді
            # читач бачить, що саме не звірено, і не приймає картку за
            # повну цитату.
            if (поле in ("authors", "year", "title", "journal")
                    and джерело.get(поле) in (None, "", [])
                    and джерело.get("identifier")
                    and джерело.get("attribution_is_not_verified_because")):
                continue
            if джерело.get(поле) in (None, "", []):
                якщо({"where": ід, "problem": "SOURCE_FIELD_MISSING",
                      "field": поле})
        if not (запис.get("verified") or {}).get("date"):
            якщо({"where": ід, "problem": "RECORD_NEVER_VERIFIED"})
        if not запис.get("overlap_claim_id"):
            якщо({"where": ід, "problem": "OVERLAP_CLAIM_ID_MISSING"})
        ефект = запис.get("effect") or {}
        ворота = запис.get("gates") or {}
        if запис.get("role") == ДОВІДКОВА_СМУГА:
            проблеми.extend(_перевірити_довідкову_смугу(ід, запис))
            continue
        if запис.get("role") == ЕКСПЕРТНА_МОДЕЛЬ:
            # Експертна модель має СВОЇ ворота, і виміряним відношенням
            # вона не прикидається НІКОЛИ.
            if ефект.get("ratio_treatment_over_control") is not None:
                якщо({"where": ід,
                      "problem": "EXPERT_MODEL_CARRIES_A_MEASURED_RATIO"})
            # ── ГЕНОТИП МАЄ ІНШУ ВІСЬ, ТОМУ Й ІНШІ ВОРОТА ────────────
            #
            # Вісь генотипної моделі — РІК ПЕРШОГО ВИПРОБУВАННЯ кохорти,
            # а не норма висіву. Проганяти її через воротами норми
            # означало б або послабити ворота норми, або вимагати від
            # генотипу `rate_basis`, якого в нього немає. Тому в неї
            # власні ворота, не слабші.
            if запис.get("subtype") == ГЕНОТИП:
                проблеми.extend(_перевірити_генотипну_модель(ід, запис))
                continue
            проблеми.extend(_перевірити_експертну_модель(ід, запис))
            continue
        if запис.get("role") != ВИКОНУВАНИЙ:
            # Контекстний запис не має права нести активоване число.
            if ефект.get("kind") in ВИДИ_З_ЧИСЛОМ and ефект.get(
                    "ratio_treatment_over_control") is not None:
                якщо({"where": ід,
                      "problem": "CONTEXT_ONLY_RECORD_CARRIES_AN_ACTIVE_"
                                 "RATIO"})
            continue
        # ── ворота виконуваного запису ───────────────────────────────────
        if ефект.get("kind") not in ВИДИ_З_ЧИСЛОМ:
            якщо({"where": ід, "problem": "EXECUTABLE_RECORD_WITHOUT_A_"
                                          "TRANSFERABLE_EFFECT_KIND"})
        таблиця = ефект.get("kind") == ТАБЛИЦЯ_ПЛЕЧЕЙ
        if таблиця:
            проблеми.extend(_перевірити_плечі(ід, запис))
        elif not isinstance(ефект.get("ratio_treatment_over_control"),
                            (int, float)):
            якщо({"where": ід, "problem": "EXECUTABLE_RECORD_WITHOUT_A_RATIO"})
        if not ефект.get("orientation"):
            якщо({"where": ід, "problem": "EFFECT_ORIENTATION_MISSING"})
        if not ефект.get("percent_of"):
            якщо({"where": ід, "problem": "PERCENT_DENOMINATOR_MISSING"})
        if not ефект.get("denominator"):
            якщо({"where": ід, "problem": "EFFECT_DENOMINATOR_NOT_DESCRIBED"})
        if ефект.get("is_a_percent_of_a_yield_gap"):
            якщо({"where": ід,
                  "problem": "A_PERCENT_OF_A_YIELD_GAP_IS_NOT_A_PERCENT_OF_"
                             "YIELD"})
        if ефект.get("is_a_per_year_trend"):
            якщо({"where": ід,
                  "problem": "A_PER_YEAR_BREEDING_TREND_IS_NOT_AN_EXECUTABLE_"
                             "SUBSTITUTION_CONTRAST"})
        if not ворота.get("crop_group"):
            якщо({"where": ід, "problem": "CROP_GATE_MISSING"})
        if not ворота.get("water_regime"):
            якщо({"where": ід, "problem": "ENVIRONMENT_GATE_MISSING"})
        if not ворота.get("requires_context_keys"):
            якщо({"where": ід, "problem": "NO_REQUIRED_CONTEXT_KEYS"})
        if запис.get("subtype") == ГУСТОТА:
            мапінг = запис.get("mapping") or {}
            # No source rate/stand treatment arms or source-to-farm
            # agroclimatic matching: a pooled meta-average cannot become
            # this field's numerical response.
            if not all(мапінг.get(k) is not None for k in (
                    "source_control_population", "source_treatment_population",
                    "source_population_unit")):
                якщо({"where": ід,
                      "problem": "DENSITY_SOURCE_TREATMENT_MAGNITUDE_UNKNOWN"})
            if not ворота.get("source_agroclimatic_match_rule"):
                якщо({"where": ід,
                      "problem": "DENSITY_SOURCE_ENVIRONMENT_NOT_MATCHED"})
        if запис.get("subtype") == ГУСТОТА and not (
                ворота.get("recorded_practice_must_map_to")):
            якщо({"where": ід,
                  "problem": "DENSITY_RECORD_WITHOUT_A_COMPARATOR_MAPPING_"
                             "RULE"})
        if (запис.get("mapping") or {}).get(
                "linear_scaling_to_an_arbitrary_density_change_permitted"):
            якщо({"where": ід,
                  "problem": "ARBITRARY_LINEAR_SCALING_IS_NOT_PERMITTED"})
        невизначеність = запис.get("uncertainty") or {}
        if невизначеність.get("central") is not None and не_число(
                невизначеність.get("central")):
            якщо({"where": ід, "problem": "UNCERTAINTY_CENTRAL_IS_NOT_A_"
                                          "NUMBER"})
        if not невизначеність.get("type"):
            якщо({"where": ід, "problem": "UNCERTAINTY_TYPE_NOT_DECLARED"})
    return проблеми


def експертні_моделі(культура_група, підтип=None):
    """Усі експертні моделі відгуку для цієї групи культур."""
    дані = реєстр()
    return [з for з in дані.get("records") or ()
            if з.get("role") == ЕКСПЕРТНА_МОДЕЛЬ
            and з.get("crop_group") == культура_група
            and (підтип is None or з.get("subtype") == підтип)]


def довідкові_смуги(культура_група, основа, підтип=None):
    """Довідкові смуги норми для цієї культури В ЦІЙ САМІЙ одиниці.

    `основа` — одиниця, у якій норму ЗАПИСАЛИ. Смуга в іншій одиниці не
    повертається взагалі: перевідного правила немає, і підставити сюди
    «схожу» одиницю означало б вигадати ТКВ, чого в даних немає.
    """
    дані = реєстр()
    return [з for з in дані.get("records") or ()
            if з.get("role") == ДОВІДКОВА_СМУГА
            and з.get("crop_group") == культура_група
            and ((з.get("reference_band") or {}).get("unit") == основа)
            and (підтип is None or з.get("subtype") == підтип)]


def _перевірити_довідкову_смугу(ід, запис):
    """Ворота ДОВІДКОВОЇ СМУГИ · вона мусить довести, що числа не дає.

    Тут не питається «чи є число». Тут питається протилежне: чи немає в
    записі нічого, з чого число могло б народитись, і чи сказано це
    прямо. Рекомендація, яка тихо обростає кривою, перестає бути
    рекомендацією й стає коефіцієнтом без жодного плеча позаду.
    """
    проблеми = []

    def якщо(запит):
        проблеми.append(dict(запит, where=ід))

    с = запис.get("reference_band") or {}
    if not с:
        якщо({"problem": "REFERENCE_BAND_BLOCK_IS_MISSING"})
        return проблеми
    if запис.get("evidence_strength") != E.EvidenceStrength.LOW:
        якщо({"problem": "RATE_REFERENCE_MUST_DECLARE_LOW_EVIDENCE_STRENGTH"})
    # ── СМУГА Й ЇЇ ОДИНИЦЯ ───────────────────────────────────────────
    if с.get("unit") not in ОСНОВИ_ЕКСПЕРТНОЇ_МОДЕЛІ:
        якщо({"problem": "RATE_REFERENCE_WITHOUT_A_DECLARED_UNIT",
              "unit": с.get("unit")})
    if не_число(с.get("low")) or не_число(с.get("high")):
        якщо({"problem": "RATE_REFERENCE_WITHOUT_A_NUMERIC_BAND"})
    elif float(с["low"]) >= float(с["high"]):
        якщо({"problem": "RATE_REFERENCE_BAND_IS_NOT_ASCENDING"})
    if not с.get("anchored_on"):
        якщо({"problem": "RATE_REFERENCE_WITHOUT_A_NAMED_ANCHOR_SENTENCE"})
    if с.get("unit_is_never_converted") is not True:
        якщо({"problem": "RATE_REFERENCE_DOES_NOT_FORBID_UNIT_CONVERSION"})
    # ── ЧОТИРИ ЗАПЕРЕЧЕННЯ · БЕЗ НИХ ЦЕ НЕ ДОВІДКА ───────────────────
    for ключ, проблема in (
            ("produces_no_yield_response",
             "RATE_REFERENCE_DOES_NOT_FORBID_A_YIELD_RESPONSE"),
            ("produces_no_money",
             "RATE_REFERENCE_DOES_NOT_FORBID_MONEY"),
            ("is_not_a_proven_optimum",
             "RATE_REFERENCE_DOES_NOT_DENY_BEING_AN_OPTIMUM"),
            ("is_a_recommendation_not_an_experimental_arm_table",
             "RATE_REFERENCE_DOES_NOT_DENY_BEING_AN_ARM_TABLE")):
        if с.get(ключ) is not True:
            якщо({"problem": проблема})
    # ── І НІЧОГО, З ЧОГО ЧИСЛО МОГЛО Б НАРОДИТИСЬ ────────────────────
    if запис.get("expert_model"):
        якщо({"problem": "RATE_REFERENCE_MUST_NOT_CARRY_AN_EXPERT_MODEL"})
    ефект = запис.get("effect") or {}
    if ефект.get("ratio_treatment_over_control") is not None:
        якщо({"problem": "RATE_REFERENCE_CARRIES_A_RATIO"})
    for ключ in ("shape", "sensitivity", "strata", "optimum_rate"):
        if с.get(ключ) is not None or запис.get(ключ) is not None:
            якщо({"problem": "RATE_REFERENCE_CARRIES_RESPONSE_MACHINERY",
                  "key": ключ})
    # ── ПРОВЕНАНС · ОБИДВА БОКИ, ЯК І ВСЮДИ ──────────────────────────
    якорі = запис.get("source_anchors")
    if not isinstance(якорі, list) or not якорі:
        якщо({"problem": "RATE_REFERENCE_WITHOUT_SOURCE_ANCHORS"})
        якорі = []
    for я in якорі:
        if not (я or {}).get("citation"):
            якщо({"problem": "RATE_REFERENCE_ANCHOR_WITHOUT_A_CITATION"})
        for бік in ("what_it_establishes", "what_it_does_not_establish"):
            if not (я or {}).get(бік):
                якщо({"problem": "RATE_REFERENCE_ANCHOR_WITHOUT_BOTH_SIDES",
                      "side": бік})
    return проблеми


def _страта(модель, умови):
    """Перша страта, чия НАЗВАНА умова виконується на цьому поле-сезоні.

    Умова читається буквально. Немає значення — немає збігу: страта не
    «підходить за замовчуванням», бо саме так народжуються коефіцієнти,
    застосовані там, де їх ніхто не міряв.
    """
    for страта in модель.get("strata") or ():
        умова = страта.get("condition") or {}
        if умова == {}:
            return страта, None          # явно оголошена страта-за-умовчанням
        ок = True
        причина = None
        for ключ, межа in умова.items():
            значення = (умови or {}).get(ключ)
            if не_число(значення):
                ок, причина = False, (
                    "the stratum condition names %s and the field-season "
                    "has no measured value for it" % ключ)
                break
            ч = float(значення)
            низ, верх = (межа or {}).get("at_or_above"), (межа or {}).get(
                "below")
            if не_число(низ) is False and ч < float(низ):
                ок, причина = False, "%s %.1f is below the stratum %.1f" % (
                    ключ, ч, float(низ))
                break
            if не_число(верх) is False and ч >= float(верх):
                ок, причина = False, "%s %.1f is at or above the stratum %.1f" % (
                    ключ, ч, float(верх))
                break
        if ок:
            return страта, None
    return None, СТРАТУ_НЕ_ВИЗНАЧЕНО


def відносний_урожай(страта, норма):
    """Відносний урожай у точці `норма` за кривою страти.

    ФОРМА, І ЧОМУ САМЕ ТАКА. Внутрішній оптимум із двома боками:

        r(x) = 1 − d_low  · ((x* − x) / (x* − a))²   для x < x*
        r(x) = 1 − d_high · ((x − x*) / (b − x*))²   для x > x*

    `r(x*) = 1` за побудовою, тобто крива каже «частка оптимуму», а не
    урожай. Обидва боки оголошені окремо, тому НЕДОСІВ і ПЕРЕСІВ — різні
    твердження, а плато — це просто `d = 0`. Квадрат — експертне
    припущення про гладкість і НІЧИЙ не вимір; він названий у
    `expert_parameters` кожної страти.
    """
    a, b = float(страта["support_low"]), float(страта["support_high"])
    x = max(a, min(b, float(норма)))
    # ── ФОРМА НА СПРАВЖНІХ ПЛЕЧАХ · КОЛИ ДЖЕРЕЛО ЇХ ДАЛО ─────────────
    #
    # Квадрат нижче — експертне припущення про гладкість. Там, де
    # джерело дало ВЛАСНІ випробувані плечі, припускати форму не треба
    # й не можна: крива йде рівно через спостережені точки, а між
    # сусідніми плечима лінійно. Це єдине оголошене припущення цього
    # маршруту, і воно назване в паспорті.
    #
    # Перевірено на ріпаку: квадрат давав при 80 сід/м² 0,9918 проти
    # спостережених 0,9593, тобто втрату занижував утричі. Нав'язувати
    # дані формі, яка їх не описує, означало б вигадати агрономію.
    точки = страта.get("response_points")
    if точки:
        пари = sorted((float(r), float(v)) for r, v in точки)
        if x <= пари[0][0]:
            return пари[0][1]
        if x >= пари[-1][0]:
            return пари[-1][1]
        for (x1, y1), (x2, y2) in zip(пари, пари[1:]):
            if x1 <= x <= x2:
                if x2 == x1:
                    return y1
                return y1 + (y2 - y1) * (x - x1) / (x2 - x1)
        return пари[-1][1]
    опт = float(страта["optimum_rate"])
    if x <= опт:
        доля = 0.0 if опт <= a else ((опт - x) / (опт - a))
        дефіцит = float(страта["deficit_below_optimum"])
    else:
        доля = 0.0 if b <= опт else ((x - опт) / (b - опт))
        дефіцит = float(страта["deficit_above_optimum"])
    return 1.0 - дефіцит * доля * доля


def експертний_відгук(запис, умови, записана_норма, альтернатива,
                      основа_норми):
    """Знаковий ВІДНОСНИЙ відгук `альтернатива проти записаної`.

    Віддає трійку low/central/high як ЧАСТКИ врожаю (не тонни): множити
    на фактичний урожай — справа викликача, бо саме там живе Y0.

    Жодного переводу одиниць. Жодної екстраполяції за опору. Жодного
    нуля замість невідомого: кожна відмова має названу причину.
    """
    м = запис.get("expert_model") or {}
    базовий = {
        "model_id": запис.get("evidence_id"),
        "model_version": запис.get("model_version"),
        "role": ЕКСПЕРТНА_МОДЕЛЬ,
        "evidence_strength": запис.get("evidence_strength"),
        "rate_basis": м.get("rate_basis"),
        "is_an_expert_model_not_a_measurement": True,
        "is_a_historical_proven_cause": False,
        "is_a_p2_booking": False,
        "uncertainty_kind": (м.get("sensitivity") or {}).get(
            "uncertainty_kind"),
    }
    if основа_норми != м.get("rate_basis"):
        return dict(базовий, state=ОДИНИЦЯ_НЕ_ТА, relative=None,
                    why="the field records %s and the model is declared in "
                        "%s; no conversion rule exists between them"
                        % (основа_норми, м.get("rate_basis")))
    опора = м.get("support") or {}
    низ, верх = float(опора["low"]), float(опора["high"])
    поза = [("recorded", записана_норма), ("alternative", альтернатива)]
    for імʼя, значення in поза:
        if не_число(значення):
            return dict(базовий, state=ПОЗА_ОПОРОЮ_МОДЕЛІ, relative=None,
                        why="the %s rate is not a number" % імʼя)
        if not (низ <= float(значення) <= верх):
            return dict(базовий, state=ПОЗА_ОПОРОЮ_МОДЕЛІ, relative=None,
                        support=[низ, верх], which=імʼя,
                        value=float(значення),
                        why="the %s rate %.0f lies outside the model support "
                            "%.0f-%.0f and the model is not extrapolated"
                            % (імʼя, float(значення), низ, верх))
    страта, чому = _страта(м, умови)
    if страта is None:
        return dict(базовий, state=чому, relative=None,
                    why="no declared stratum condition matches this "
                        "field-season, and no stratum applies by default")
    базовий["stratum_id"] = страта.get("stratum_id")
    базовий["stratum_condition"] = страта.get("condition")
    if страта.get("state") == СТРАТА_БЕЗ_ЕФЕКТУ:
        return dict(базовий, state=СТРАТА_БЕЗ_ЕФЕКТУ, relative=None,
                    why=страта.get("why"),
                    undetected_is_not_zero=True)
    страта = dict(страта, support_low=низ, support_high=верх)
    r_зап = відносний_урожай(страта, записана_норма)
    r_альт = відносний_урожай(страта, альтернатива)
    if r_зап <= 0:
        return dict(базовий, state="MODEL_RELATIVE_YIELD_IS_NOT_POSITIVE",
                    relative=None,
                    why="the curve gives a non-positive relative yield at "
                        "the recorded rate, so no ratio is formed")
    центральний = r_альт / r_зап - 1.0
    # ── ЧУТЛИВІСТЬ СТРАТИ ПЕРЕВАЖАЄ МОДЕЛЬНУ ─────────────────────────
    #
    # Коли страти мають РІЗНИЙ спостережений розкид, одна модельна
    # трійка не може описати обидві: вона або звузить одну, або роздує
    # другу. Тому страта має право оголосити власну, і це не послаблює
    # ворота — множники так само лишаються оголошеними й названими.
    ч = страта.get("sensitivity") or м.get("sensitivity") or {}
    трійка = {}
    for імʼя in ("low", "central", "high"):
        трійка[імʼя] = round(центральний * float(ч[імʼя]), 6)
    низ_ч, верх_ч = min(трійка.values()), max(трійка.values())
    return dict(
        базовий,
        state="EXPERT_RESPONSE_ESTIMATED",
        relative=round(центральний, 6),
        relative_low=низ_ч,
        relative_central=трійка["central"],
        relative_high=верх_ч,
        relative_yield_at_recorded=round(r_зап, 6),
        relative_yield_at_alternative=round(r_альт, 6),
        optimum_rate=страта.get("optimum_rate"),
        direction=("ALTERNATIVE_WOULD_GIVE_MORE" if центральний > 1e-9 else
                   "ALTERNATIVE_WOULD_GIVE_LESS" if центральний < -1e-9 else
                   "NO_MATERIAL_DIFFERENCE_WITHIN_THE_MODEL"),
        expert_parameters=страта.get("expert_parameters"),
        sensitivity_multipliers={к: ч.get(к) for к in
                                 ("low", "central", "high")},
        a_sensitivity_span_is_not_a_confidence_interval=True,
        no_extrapolation_beyond_the_support=True)


# ── ВОРОТА ГЕНОТИПНОЇ ЕКСПЕРТНОЇ МОДЕЛІ ──────────────────────────────────
#
# Приймання §6.1 вимагає для КОЖНОЇ складової виконуваний числовий
# приклад у ЗАЯВЛЕНІЙ області плюс перевірку відмови поза нею, і прямо
# дозволяє, щоб генотипний приклад був явно тестовим/майбутнім, якщо він
# НЕ рахується історичним покриттям господарства.
#
# Головна небезпека саме тут: схил генетичного приросту виглядає як
# число, яке «можна застосувати», хоч джерело цього прямо не дозволяє.
# Тому модель мусить САМА оголосити свою область і сама сказати, що
# поза нею вона відмовляє.
ГЕНОТИПНА_ВІСЬ = "YEAR_OF_FIRST_TESTING"
# ── ДРУГА ВІСЬ · ЗАМІНА НАЗВАНОГО ГЕНОТИПУ ───────────────────────────────
#
# Приймання Власника, пункт 1: приклад кукурудзи на осі РОКУ ВИПРОБУВАННЯ
# КОХОРТИ «не є ефектом заміни названих гібридів». Це правда: era-схил
# міряє тренд програми, а не підміну одного названого гібрида іншим.
#
# Тому поруч стоїть друга вісь. Її одиниця — ІДЕНТИЧНІСТЬ: пара рівно
# названих генотипів того САМОГО досліду при збіжних умовах. Це
# найсильніший генотипний контраст, який взагалі існує в джерелі: один
# рік, одне місце, та сама густота, те саме міжряддя.
ПАРНА_ВІСЬ = "NAMED_GENOTYPE_SUBSTITUTION"
ГЕНОТИПНІ_ОСІ = frozenset((ГЕНОТИПНА_ВІСЬ, ПАРНА_ВІСЬ))

# Два роди метрики пари, і кожен має власні обовʼязки.
# ── РІД ДОВІДКИ УМОВ · ДВА РІЗНІ ТВЕРДЖЕННЯ, НЕ ОДНЕ ────────────────────
#
# `condition_reference` страти буває двома РІЗНИМИ речами, і плутати їх
# означає видавати межі досліду за смугу доброї практики:
#
#   · РЕКОМЕНДОВАНА СМУГА · джерело САМО радить ці норми для оголошених
#     умов. Входження в неї є агрономічним твердженням;
#   · ЛИШЕ ВИПРОБУВАНІ КРАЇ · нижнє й верхнє плеча, які джерело
#     випробувало. Усередині є ЧИСЛОВА опора моделі, але агрономічного
#     орієнтира немає, і придатність норми з входження не випливає.
РЕКОМЕНДОВАНА_СМУГА = "SOURCE_RECOMMENDED_BAND_FOR_THIS_STRATUM"
ЛИШЕ_ВИПРОБУВАНІ_КРАЇ = "TESTED_SUPPORT_EXTREMES_ONLY"

ПАРА_АБСОЛЮТНА = "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS"
ПАРА_ВІДНОСНА = "RELATIVE_INDEX_AGAINST_A_SHARED_CONTROL"
РОДИ_ПАРНОЇ_МЕТРИКИ = frozenset((ПАРА_АБСОЛЮТНА, ПАРА_ВІДНОСНА))


def _перевірити_парну_модель(ід, запис, м):
    """Ворота моделі ЗАМІНИ НАЗВАНОГО ГЕНОТИПУ.

    Що мусить бути видно: рівно названі генотипи, рівно названі
    контексти джерела, рід метрики, заборона інтерполяції між
    випробуваними плечима, оголошена область, явна тестовість і
    заборона рахувати це історією господарства.

    Чого тут НЕ вимагається: схилу. Його в цієї осі немає.
    """
    проблеми = []

    def якщо(запит):
        проблеми.append(dict(запит, where=ід))

    рід = м.get("pair_metric")
    if рід not in РОДИ_ПАРНОЇ_МЕТРИКИ:
        якщо({"problem": "PAIR_MODEL_WITHOUT_A_DECLARED_METRIC_KIND",
              "pair_metric": рід})
    назви = м.get("named_genotypes") or []
    if len(назви) < 2:
        якщо({"problem": "PAIR_MODEL_NEEDS_AT_LEAST_TWO_NAMED_GENOTYPES",
              "named": len(назви)})
    контексти = м.get("contexts") or {}
    if not контексти:
        якщо({"problem": "PAIR_MODEL_WITHOUT_DECLARED_SOURCE_CONTEXTS"})
    for імʼя, ктx in контексти.items():
        рядки = ктx.get("rows") or []
        if not рядки:
            якщо({"problem": "PAIR_MODEL_CONTEXT_HAS_NO_ARMS",
                  "context": імʼя})
            continue
        for р in рядки:
            if not isinstance(р, list) or len(р) != 3:
                якщо({"problem": "PAIR_MODEL_ARM_IS_NOT_A_TRIPLE",
                      "context": імʼя, "arm": р})
                break
            if р[0] not in назви:
                якщо({"problem": "PAIR_MODEL_ARM_NAMES_AN_UNDECLARED_"
                                 "GENOTYPE", "context": імʼя,
                      "genotype": р[0]})
                break
            if не_число(р[2]):
                якщо({"problem": "PAIR_MODEL_ARM_HAS_NO_NUMERIC_OUTCOME",
                      "context": імʼя, "arm": р})
                break
        if рід == ПАРА_ВІДНОСНА and не_число(
                ктx.get("control_yield_t_ha")):
            якщо({"problem": "RELATIVE_PAIR_MODEL_CONTEXT_WITHOUT_A_"
                             "CONTROL_YIELD", "context": імʼя})
    if м.get("interpolation_between_tested_arms_permitted") is not False:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_FORBID_INTERPOLATION"})
    if м.get("arms_are_the_sources_own_transcribed_values") is not True:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_DECLARE_ITS_ARMS_"
                         "TRANSCRIBED"})
    if рід == ПАРА_АБСОЛЮТНА and m_збіжність(м) is not True:
        якщо({"problem": "ABSOLUTE_PAIR_MODEL_DOES_NOT_REQUIRE_MATCHED_"
                         "CONDITIONS"})
    область = м.get("declared_domain") or {}
    for ключ in ("source_trial", "region",
                 "why_this_domain_and_no_wider",
                 "what_a_field_must_declare_to_enter_this_domain"):
        if not область.get(ключ):
            якщо({"problem": "PAIR_MODEL_DOMAIN_IS_INCOMPLETE",
                  "missing": ключ})
    if м.get("domain_excludes_fields_that_cannot_declare_membership") \
            is not True:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_CLOSE_ITS_DOMAIN"})
    if м.get("is_a_declared_test_or_future_example") is not True:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_DECLARE_ITSELF_A_TEST_"
                         "EXAMPLE"})
    if м.get("must_not_be_counted_as_farm_historical_coverage") is not True:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_FORBID_COUNTING_IT_AS_FARM_"
                         "HISTORY"})
    if м.get("does_not_substitute_for_the_rate_component") is not True:
        якщо({"problem": "PAIR_MODEL_DOES_NOT_DENY_SUBSTITUTING_THE_RATE"})
    дж = запис.get("source") or {}
    if not (дж.get("doi") or дж.get("identifier") or дж.get("url")):
        якщо({"problem": "PAIR_MODEL_SOURCE_HAS_NO_IDENTIFIER"})
    return проблеми


def m_збіжність(м):
    """Чи абсолютна парна модель вимагає ЗБІЖНИХ умов."""
    return м.get("pair_requires_matched_conditions")


def _перевірити_генотипну_модель(ід, запис):
    """Ворота генотипної моделі · вісь, область і явна тестовість."""
    проблеми = []

    def якщо(запит):
        проблеми.append(dict(запит, where=ід))

    м = запис.get("expert_model") or {}
    if not м:
        якщо({"problem": "GENOTYPE_MODEL_BLOCK_IS_MISSING"})
        return проблеми
    if запис.get("evidence_strength") != E.EvidenceStrength.LOW:
        якщо({"problem": "GENOTYPE_MODEL_MUST_DECLARE_LOW_EVIDENCE_STRENGTH"})
    # ── ВІСЬ · ОДНА З ДВОХ ОГОЛОШЕНИХ ────────────────────────────────
    вісь = м.get("genotype_axis")
    if вісь not in ГЕНОТИПНІ_ОСІ:
        якщо({"problem": "GENOTYPE_MODEL_WITHOUT_A_DECLARED_AXIS",
              "genotype_axis": вісь})
    if вісь == ПАРНА_ВІСЬ:
        # Парна вісь має ВЛАСНІ ворота: era-обовʼязки до неї не
        # застосовуються, бо схилу в неї немає й бути не може.
        проблеми.extend(_перевірити_парну_модель(ід, запис, м))
        return проблеми
    if м.get("axis_is_not_hybrid_identity") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_DENY_BEING_A_NAMED_"
                         "HYBRID_SUBSTITUTION"})
    # ── ОПОРА ОСІ · ЧИСЛОВА Й ЗРОСТАЮЧА ──────────────────────────────
    опора = м.get("support") or {}
    if (не_число(опора.get("low")) or не_число(опора.get("high"))
            or опора.get("unit") != вісь):
        якщо({"problem": "GENOTYPE_MODEL_WITHOUT_A_NUMERIC_AXIS_SUPPORT"})
    elif float(опора["low"]) >= float(опора["high"]):
        якщо({"problem": "GENOTYPE_MODEL_SUPPORT_IS_NOT_ASCENDING"})
    if опора.get("no_extrapolation_permitted") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_FORBID_EXTRAPOLATION"})
    if not опора.get("outside_support_returns"):
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_NAME_ITS_REFUSAL_STATE"})
    # ── СХИЛИ · ЗА НАЗВАНИМ СЕРЕДОВИЩЕМ, І ВСІ ДОДАТНІ АБСОЛЮТНІ ─────
    схили = м.get("slopes_kg_ha_per_year") or {}
    if not схили:
        якщо({"problem": "GENOTYPE_MODEL_WITHOUT_PER_ENVIRONMENT_SLOPES"})
    for середовище, схил in схили.items():
        if не_число(схил):
            якщо({"problem": "GENOTYPE_MODEL_SLOPE_IS_NOT_A_NUMBER",
                  "environment": середовище})
    if м.get("slopes_are_absolute_kg_ha_not_a_fraction") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_DECLARE_ITS_SLOPES_"
                         "ABSOLUTE"})
    if not м.get("why_a_relative_slope_is_not_encoded"):
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_SAY_WHY_NO_RELATIVE_"
                         "SLOPE_IS_CARRIED"})
    # ── ОБЛАСТЬ · ОГОЛОШЕНА Й ОБМЕЖЕНА ──────────────────────────────
    область = м.get("declared_domain") or {}
    for ключ in ("germplasm_series", "region", "years_of_first_testing",
                 "why_this_domain_and_no_wider",
                 "what_a_field_must_declare_to_enter_this_domain"):
        if not область.get(ключ):
            якщо({"problem": "GENOTYPE_MODEL_DOMAIN_IS_INCOMPLETE",
                  "missing": ключ})
    if м.get("domain_excludes_fields_that_cannot_declare_membership") \
            is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_CLOSE_ITS_DOMAIN"})
    # ── ЯВНА ТЕСТОВІСТЬ · І ЗАБОРОНА РАХУВАТИ ЇЇ ІСТОРІЄЮ ───────────
    if м.get("is_a_declared_test_or_future_example") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_DECLARE_ITSELF_A_TEST_"
                         "EXAMPLE"})
    if м.get("must_not_be_counted_as_farm_historical_coverage") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_FORBID_COUNTING_IT_AS_"
                         "FARM_HISTORY"})
    if м.get("does_not_substitute_for_the_rate_component") is not True:
        якщо({"problem": "GENOTYPE_MODEL_DOES_NOT_DENY_SUBSTITUTING_THE_"
                         "RATE"})
    # ── ДЖЕРЕЛО · ІДЕНТИФІКОВНЕ ─────────────────────────────────────
    дж = запис.get("source") or {}
    if not (дж.get("doi") or дж.get("identifier")):
        якщо({"problem": "GENOTYPE_MODEL_SOURCE_HAS_NO_IDENTIFIER"})
    return проблеми


def _перевірити_експертну_модель(ід, запис):
    """Ворота ЕКСПЕРТНОЇ моделі відгуку · власні, не позичені.

    Expert-модель дозволена Owner GO, але лише як ЯВНА конструкція. Тому
    тут перевіряється не «чи є число», а чи видно, ЩО саме в ній
    експертне: форма кривої, її параметри, множники чутливості, межі
    опори й кожна страта умов. Невидиме припущення — це те саме, що
    вигаданий коефіцієнт, лише гірше: воно виглядає як вимір.
    """
    проблеми = []

    def якщо(запит):
        проблеми.append(dict(запит, where=ід))

    м = запис.get("expert_model") or {}
    if not м:
        якщо({"problem": "EXPERT_MODEL_BLOCK_IS_MISSING"})
        return проблеми
    if запис.get("evidence_strength") != E.EvidenceStrength.LOW:
        якщо({"problem": "EXPERT_MODEL_MUST_DECLARE_LOW_EVIDENCE_STRENGTH"})
    # ── ФОРМА · ДВА РОДИ, ОБИДВА З ОБОВ'ЯЗКАМИ ───────────────────────
    #
    # Форма або ПРИПУЩЕНА (і тоді це визнається прямо), або йде рівно
    # через ВИПРОБУВАНІ плечі джерела (і тоді визнавати нема чого, але
    # плечі мусять бути справжніми й перевіреними). Ворота не слабшають:
    # вони лише перестають вимагати визнання припущення там, де
    # припущення немає.
    на_плечах = bool(м.get("shape") == ФОРМА_НА_ПЛЕЧАХ)
    if не_на_плечах_і_не_визнано(м, на_плечах):
        якщо({"problem": "EXPERT_MODEL_DOES_NOT_ADMIT_ITS_SHAPE_IS_EXPERT"})
    if not м.get("shape"):
        якщо({"problem": "EXPERT_MODEL_WITHOUT_A_NAMED_SHAPE"})
    # ── ОДИНИЦЯ Й ОПОРА ──────────────────────────────────────────────
    основа = м.get("rate_basis")
    if основа not in ОСНОВИ_ЕКСПЕРТНОЇ_МОДЕЛІ:
        якщо({"problem": "EXPERT_MODEL_WITHOUT_A_DECLARED_RATE_BASIS",
              "rate_basis": основа})
    if м.get("rate_basis_is_never_converted") is not True:
        якщо({"problem": "EXPERT_MODEL_DOES_NOT_FORBID_UNIT_CONVERSION"})
    опора = м.get("support") or {}
    if (не_число(опора.get("low")) or не_число(опора.get("high"))
            or not опора.get("unit")):
        якщо({"problem": "EXPERT_MODEL_WITHOUT_A_NUMERIC_SUPPORT_RANGE"})
    elif float(опора["low"]) >= float(опора["high"]):
        якщо({"problem": "EXPERT_MODEL_SUPPORT_RANGE_IS_NOT_ASCENDING"})
    if опора.get("unit") and опора.get("unit") != основа:
        якщо({"problem": "EXPERT_MODEL_SUPPORT_UNIT_DIFFERS_FROM_THE_BASIS"})
    # ── ЧУТЛИВІСТЬ · НЕ ДОВІРЧИЙ ІНТЕРВАЛ ────────────────────────────
    ч = м.get("sensitivity") or {}
    рід = ч.get("uncertainty_kind")
    if рід not in РОДИ_ЧУТЛИВОСТІ:
        якщо({"problem": "EXPERT_SENSITIVITY_IS_NOT_DECLARED_AS_SUCH",
              "kind": рід})
    if рід == СПОСТЕРЕЖЕНИЙ_РОЗКИД:
        # Похідна з розкиду трійка не є «експертним припущенням», але
        # мусить прямо сказати, що вона похідна, і не вдавати виміром
        # невизначеності.
        if ч.get("multipliers_are_derived_from_the_observed_spread") is not True:
            якщо({"problem": "OBSERVED_SPREAD_SENSITIVITY_NOT_DECLARED_DERIVED"})
    elif ч.get("multipliers_are_expert_assumptions") is not True:
        якщо({"problem": "EXPERT_SENSITIVITY_MULTIPLIERS_NOT_ADMITTED"})
    if ч.get("a_sensitivity_span_is_not_a_confidence_interval") is not True:
        якщо({"problem": "SENSITIVITY_DOES_NOT_DENY_BEING_A_CONFIDENCE_INTERVAL"})
    низ, центр, верх = ч.get("low"), ч.get("central"), ч.get("high")
    if any(не_число(в) for в in (низ, центр, верх)):
        якщо({"problem": "EXPERT_SENSITIVITY_WITHOUT_THREE_MULTIPLIERS"})
    elif not (float(низ) <= float(центр) <= float(верх)):
        # Неупорядкована трійка допустима ЛИШЕ коли сама страта
        # показує, що спостережена огортаюча перетинає нуль. Інакше це
        # просто помилка, і ворота мусять її ловити.
        if not _огортаюча_перетинає_нуль(м):
            якщо({"problem": "EXPERT_SENSITIVITY_MULTIPLIERS_NOT_ORDERED"})
    # ── СТРАТИ УМОВ ──────────────────────────────────────────────────
    страти = м.get("strata")
    if not isinstance(страти, list) or not страти:
        якщо({"problem": "EXPERT_MODEL_WITHOUT_CONDITION_STRATA"})
        страти = []
    for страта in страти:
        сід = (страта or {}).get("stratum_id")
        if not сід:
            якщо({"problem": "STRATUM_WITHOUT_AN_ID"})
            continue
        if страта.get("condition") is None:
            якщо({"problem": "STRATUM_WITHOUT_A_NAMED_CONDITION",
                  "stratum": сід})
        стан = страта.get("state")
        if стан == СТРАТА_БЕЗ_ЕФЕКТУ:
            if not страта.get("why"):
                якщо({"problem": "NO_EFFECT_STRATUM_WITHOUT_A_REASON",
                      "stratum": сід})
            continue
        if стан is not None:
            якщо({"problem": "STRATUM_WITH_AN_UNKNOWN_STATE",
                  "stratum": сід, "state": стан})
            continue
        # Крива страти: оптимум і два боки, обидва оголошені експертними.
        точки = страта.get("response_points")
        if на_плечах or точки:
            if not isinstance(точки, list) or len(точки) < 2:
                якщо({"problem": "ARMS_SHAPE_WITHOUT_AT_LEAST_TWO_ARMS",
                      "stratum": сід})
            else:
                норми = [п[0] for п in точки]
                if норми != sorted(норми) or len(set(норми)) != len(норми):
                    якщо({"problem": "ARMS_ARE_NOT_STRICTLY_ASCENDING",
                          "stratum": сід})
                if any(не_число(п[1]) or float(п[1]) <= 0 for п in точки):
                    якщо({"problem": "ARM_RELATIVE_YIELD_IS_NOT_POSITIVE",
                          "stratum": сід})
            for ключ in ("response_points_are_the_sources_own_observed_arms",
                         "only_assumption_is_linear_interpolation_"
                         "between_adjacent_arms"):
                if страта.get(ключ) is not True:
                    якщо({"problem": "ARMS_SHAPE_WITHOUT_ITS_OWN_DECLARATION",
                          "missing": ключ, "stratum": сід})
            if not страта.get("observed_spread_by_arm"):
                якщо({"problem": "ARMS_SHAPE_WITHOUT_THE_OBSERVED_SPREAD",
                      "stratum": сід})
            if не_число(страта.get("optimum_rate")):
                якщо({"problem": "STRATUM_WITHOUT_A_NUMERIC_OPTIMUM",
                      "stratum": сід})
            continue
        if не_число(страта.get("optimum_rate")):
            якщо({"problem": "STRATUM_WITHOUT_A_NUMERIC_OPTIMUM",
                  "stratum": сід})
        # ── ОПТИМУМ НА КРАЮ ОПОРИ — НЕ ОПТИМУМ ───────────────────────
        #
        # Найвища ПЕРЕВІРЕНА норма не є автоматично оптимумом цього
        # поля. Коли джерело не побачило спаду до свого найвищого
        # плеча, воно встановило НАПРЯМ і стелю величини, а не точку
        # розвороту. Назвати край опори оптимумом означає стверджувати
        # розворот, якого джерело не знаходило — і саме тому страта
        # мусить прямо оголосити, знайдене воно чи ні.
        знайдений = страта.get("optimum_is_a_located_turning_point")
        if знайдений not in (True, False):
            якщо({"problem": "STRATUM_DOES_NOT_DECLARE_WHETHER_ITS_OPTIMUM_"
                             "WAS_LOCATED_BY_THE_SOURCE", "stratum": сід})
        elif знайдений is True and not не_число(страта.get("optimum_rate")):
            межі = (опора.get("low"), опора.get("high"))
            if not any(не_число(м) for м in межі) and not (
                    float(межі[0]) < float(страта["optimum_rate"])
                    < float(межі[1])):
                якщо({"problem": "A_LOCATED_OPTIMUM_MUST_LIE_STRICTLY_INSIDE_"
                                 "THE_TESTED_SUPPORT", "stratum": сід})
        elif знайдений is False and not страта.get(
                "why_no_turning_point_was_located"):
            якщо({"problem": "AN_UNLOCATED_OPTIMUM_WITHOUT_A_REASON",
                  "stratum": сід})
        # ── ДОВІДКА УМОВ · РЕЗУЛЬТАТ ОЦІНКИ, А НЕ ОБРАНИЙ ВХІД ───────
        дов = страта.get("condition_reference") or {}
        if (не_число(дов.get("low")) or не_число(дов.get("high"))
                or not дов.get("unit")):
            якщо({"problem": "STRATUM_WITHOUT_A_NUMERIC_CONDITION_REFERENCE",
                  "stratum": сід})
        else:
            if float(дов["low"]) > float(дов["high"]):
                якщо({"problem": "CONDITION_REFERENCE_IS_NOT_ASCENDING",
                      "stratum": сід})
            if дов["unit"] != основа:
                якщо({"problem": "CONDITION_REFERENCE_UNIT_DIFFERS_FROM_THE_"
                                 "BASIS", "stratum": сід})
            if not дов.get("derived_from"):
                якщо({"problem": "CONDITION_REFERENCE_WITHOUT_A_DERIVATION",
                      "stratum": сід})
            # ── РІД ДОВІДКИ · ОГОЛОШЕНИЙ, А НЕ ВГАДАНИЙ ──────────────
            #
            # Знайдено незалежною перевіркою: `condition_reference`
            # частини культур описує ЛИШЕ крайні ВИПРОБУВАНІ дози, а
            # присуд придатності користувався входженням у цю смугу як
            # доказом. Для озимого ріпаку це 100 000-1 600 000 посіяних
            # насінин/га — шістнадцятикратний розмах, у якому «усередині»
            # не означає нічого.
            #
            # Тому рід тепер ОБОВʼЯЗКОВИЙ і перевіряється тут: страта
            # мусить сказати, чи її смуга є рекомендацією джерела, чи
            # лише двома випробуваними плечима. І кожен рід мусить нести
            # власну підставу — інакше оголошення було б етикеткою.
            рід = дов.get("reference_kind")
            if рід not in (РЕКОМЕНДОВАНА_СМУГА, ЛИШЕ_ВИПРОБУВАНІ_КРАЇ):
                якщо({"problem": "CONDITION_REFERENCE_DOES_NOT_DECLARE_"
                                 "WHETHER_IT_IS_A_RECOMMENDATION_OR_ONLY_"
                                 "THE_TESTED_EXTREMES", "stratum": сід})
            elif рід == РЕКОМЕНДОВАНА_СМУГА and not дов.get(
                    "agronomic_justification"):
                якщо({"problem": "A_RECOMMENDED_BAND_WITHOUT_ITS_OWN_"
                                 "AGRONOMIC_JUSTIFICATION", "stratum": сід})
            elif рід == ЛИШЕ_ВИПРОБУВАНІ_КРАЇ and not дов.get(
                    "why_no_agronomic_reference"):
                якщо({"problem": "TESTED_EXTREMES_WITHOUT_A_NAMED_REASON_"
                                 "WHY_NO_AGRONOMIC_REFERENCE_EXISTS",
                      "stratum": сід})
            межі = (опора.get("low"), опора.get("high"))
            if not any(не_число(м) for м in межі) and (
                    float(дов["low"]) < float(межі[0])
                    or float(дов["high"]) > float(межі[1])):
                якщо({"problem": "CONDITION_REFERENCE_LIES_OUTSIDE_THE_TESTED_"
                                 "SUPPORT", "stratum": сід})
        for бік in ("deficit_below_optimum", "deficit_above_optimum"):
            if не_число(страта.get(бік)):
                якщо({"problem": "STRATUM_SIDE_IS_NOT_NUMERIC",
                      "stratum": сід, "side": бік})
            elif not (0.0 <= float(страта[бік]) < 1.0):
                якщо({"problem": "STRATUM_SIDE_IS_NOT_A_FRACTION_BELOW_ONE",
                      "stratum": сід, "side": бік})
        if not isinstance(страта.get("expert_parameters"), list) or not страта[
                "expert_parameters"]:
            якщо({"problem": "STRATUM_DOES_NOT_LIST_ITS_EXPERT_PARAMETERS",
                  "stratum": сід})
        else:
            for пар in страта["expert_parameters"]:
                if not (пар or {}).get("parameter"):
                    якщо({"problem": "EXPERT_PARAMETER_WITHOUT_A_NAME",
                          "stratum": сід})
                elif not пар.get("anchored_on"):
                    якщо({"problem": "EXPERT_PARAMETER_WITHOUT_AN_ANCHOR",
                          "stratum": сід, "parameter": пар["parameter"]})
    # ── ЯКОРІ ДЖЕРЕЛ · ЩО ВОНИ ДОВОДЯТЬ І ЧОГО НЕ ДОВОДЯТЬ ───────────
    якорі = запис.get("source_anchors")
    if not isinstance(якорі, list) or not якорі:
        якщо({"problem": "EXPERT_MODEL_WITHOUT_SOURCE_ANCHORS"})
        якорі = []
    for я in якорі:
        if not ((я or {}).get("doi") or (я or {}).get("url")):
            якщо({"problem": "SOURCE_ANCHOR_WITHOUT_A_DOI_OR_URL"})
        if not (я or {}).get("what_it_establishes"):
            якщо({"problem": "SOURCE_ANCHOR_WITHOUT_WHAT_IT_ESTABLISHES"})
        if not (я or {}).get("what_it_does_not_establish"):
            якщо({"problem": "SOURCE_ANCHOR_WITHOUT_ITS_OWN_LIMIT"})
    # ── МЕЖІ ВИКОРИСТАННЯ ────────────────────────────────────────────
    if not запис.get("transfer_limits"):
        якщо({"problem": "EXPERT_MODEL_WITHOUT_TRANSFER_LIMITS"})
    забороняє = set(запис.get("may_never_produce") or [])
    for обовʼязкова in ("HISTORICAL_PROVEN_CAUSE", "P2_BOOKING",
                        "CANONICAL_HISTORICAL_MONEY",
                        "A_SEEDER_PRESCRIPTION", "RETURN_ON_INVESTMENT"):
        if обовʼязкова not in забороняє:
            якщо({"problem": "EXPERT_MODEL_DOES_NOT_FORBID_WHAT_IT_MUST",
                  "missing_prohibition": обовʼязкова})
    if м.get("band_is_a_recommendation_anchor_not_a_response") is not True:
        якщо({"problem": "INDICATIVE_BAND_NOT_SEPARATED_FROM_THE_RESPONSE"})
    return проблеми


def _перевірити_плечі(ід, запис):
    """Ворота ТАБЛИЦІ ПЛЕЧЕЙ · строгіші за ворота одного відношення.

    Кожне плече мусить нести знакову дельту, свій знаменник і підставу
    значимості. Без оголошеної опори таблиця не має права виконуватись:
    інакше перше ж поле поза дослідженим діапазоном отримає число, якого
    дослід не міряв.
    """
    ефект = запис.get("effect") or {}
    мапінг = запис.get("mapping") or {}
    проблеми = []
    якщо = проблеми.append
    поверхні = ефект.get("arms_by_row_spacing_cm") or ефект.get("arms") or {}
    if not isinstance(поверхні, dict) or not поверхні:
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_ARMS"})
        return проблеми
    опора = ефект.get("tested_support") or {}
    if not опора:
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_A_DECLARED_SUPPORT"})
    if not ефект.get("source_unit_of_the_rate"):
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_A_DECLARED_RATE_UNIT"})
    if not (запис.get("uncertainty") or {}).get("type"):
        якщо({"where": ід, "problem": "ARM_TABLE_WITHOUT_AN_UNCERTAINTY_TYPE"})
    if мапінг.get("sown_seeds_equal_established_stand"):
        якщо({"where": ід,
              "problem": "ARM_TABLE_CLAIMS_SOWN_SEEDS_ARE_THE_STAND"})
    if мапінг.get("interpolation_between_tested_steps_permitted"):
        якщо({"where": ід,
              "problem": "ARM_TABLE_PERMITS_INTERPOLATION_BETWEEN_STEPS"})
    for імʼя, поверхня in поверхні.items():
        плечі = (поверхня or {}).get("arms") if isinstance(поверхня, dict) \
            else поверхня
        if not плечі:
            якщо({"where": ід, "problem": "ARM_SURFACE_WITHOUT_ARMS",
                  "surface": імʼя})
            continue
        for плече in плечі:
            for ключ in ("delta_yield_t_ha", "denominator_yield_t_ha",
                         "significant_at_lsd5", "direction"):
                if плече.get(ключ) is None:
                    якщо({"where": ід, "problem": "ARM_FIELD_MISSING",
                          "surface": імʼя, "field": ключ})
    return проблеми


def не_число(x):
    return not isinstance(x, (int, float)) or isinstance(x, bool)


# ── КУЛЬТУРА → НАУКОВА ГРУПА ─────────────────────────────────────────────

def група_культури(назва, дані=None):
    """Наукова група записаної культури, або `None`. Родини не вгадуються."""
    дані = дані if дані is not None else реєстр()
    карта = ((дані.get("crop_groups") or {}).get("map") or {})
    ключ = " ".join(str(назва or "").strip().lower().split())
    return карта.get(ключ)


# ── ОДИНИЦЯ НОРМИ ВИСІВУ · чотири різні виміри, без переводу ────────────

_ЧИСЛО = re.compile(r"-?\d+(?:[.,]\d+)?")

_ОДИНИЦІ = (
    (РОСЛИН_ГА, ("рослин/га", "рослин на га", "рослин га", "plants/ha",
                 "plants per ha", "стояння")),
    (ТИС_НАСІНИН_ГА, ("тис.нас", "тис нас", "тис. нас", "тис. шт/га", "тис.шт/га", "тис шт/га", "тис. шт", "тис.шт", "тис/га", "тис. /га",
                      "тис./га", "thousand seeds", "тис. насінин")),
    (НАСІНИН_М2, ("насінин/м2", "нас/м2", "насінин на м2", "seeds/m2",
                  "шт/м2")),
    (НАСІНИН_ГА, ("насінин/га", "нас/га", "насінин на га", "seeds/ha",
                  "seeds per ha", "шт/га")),
    (КГ_ГА, ("кг/га", "кг на га", "kg/ha", "kg per ha", "ц/га")),
)


def одиниця_норми(значення):
    """Що саме записано в нормі висіву. Нічого не домислюється.

    ЧОТИРИ РІЗНІ ВИМІРИ. Насінини на гектар, тисячі насінин на гектар,
    кілограми на гектар і ФАКТИЧНО отримані рослини на гектар — це чотири
    різні речі. Схожість чисел між ними не є перевідним правилом, маса
    тисячі насінин і схожість у продукті не записані, тому ні кілограми в
    насінини, ні норма висіву в стояння тут не переводяться.
    """
    if значення is None:
        return {"value": None, "unit_class": None, "unit_text": None,
                "seeds_per_ha_scale": None,
                "why": "no seeding rate in the operation journal"}
    if isinstance(значення, (int, float)) and not isinstance(значення, bool):
        return {"value": float(значення), "unit_class": БЕЗ_ОДИНИЦІ,
                "unit_text": None, "seeds_per_ha_scale": None,
                "why": "the journal records a bare number with no unit: what "
                       "it counts is not stated"}
    текст = " ".join(str(значення).strip().lower().split())
    if not текст:
        return {"value": None, "unit_class": None, "unit_text": None,
                "seeds_per_ha_scale": None, "why": "empty seeding rate"}
    знайдено = _ЧИСЛО.search(текст.replace(" ", " "))
    число = float(знайдено.group(0).replace(",", ".")) if знайдено else None
    клас = None
    for імʼя, маркери in _ОДИНИЦІ:
        if any(м in текст for м in маркери):
            клас = імʼя
            break
    if клас is None:
        # A numeric value with an unknown TEXT unit (e.g. "47,8мішк")
        # is not a comparable bare seeding rate. Bare numbers remain
        # LOW-confidence and are compared within their original column only.
        стороння_одиниця = bool(re.search(r"[a-zа-яіїєґ]", текст, re.I))
        клас = (НЕ_РОЗІБРАНО if число is None or стороння_одиниця
                else БЕЗ_ОДИНИЦІ)
    return {
        "value": число,
        "unit_class": клас,
        "unit_text": текст,
        "seeds_per_ha_scale": ШКАЛА_НАСІНИН.get(клас),
        "why": (None if число is not None else
                "the recorded seeding rate carries no readable number"),
        "seed_count_is_not_a_plant_stand": True,
        "kg_per_ha_was_not_converted_to_seeds": True,
    }


def порівнянні_норми(записи):
    """Норми, які МОЖНА поставити в один ряд · спільна шкала насінин.

    Порівнюються лише записи того самого класу одиниці. Клас без
    оголошеної одиниці порівнюється лише з таким самим класом, і це
    ОГОЛОШЕНЕ припущення про одну колонку журналу, а не перевід одиниць.
    """
    за_класом = {}
    for ід, сире in записи:
        розбір = одиниця_норми(сире)
        клас, число = розбір["unit_class"], розбір["value"]
        if клас in (None, НЕ_РОЗІБРАНО, РОСЛИН_ГА) or число is None:
            continue
        масштаб = розбір["seeds_per_ha_scale"]
        шкала = (число * масштаб) if масштаб else число
        за_класом.setdefault(клас, []).append((ід, число, шкала))
    return за_класом


# ── ПІДБІР ЗАПИСІВ ЗА АГРОНОМІЧНИМ КОНТЕКСТОМ ───────────────────────────

def підібрати(підтип, контекст, дані=None):
    """Виконувані й контекстні записи для цього підтипу й цього контексту.

    Повертає `(виконувані, контекстні, відхилені)`. Відхилення завжди
    несе ПРИЧИНУ: тихого «нічого не знайшлось» тут не буває.
    """
    дані = дані if дані is not None else реєстр()
    виконувані, контекстні, відхилені = [], [], []
    for запис in дані.get("records") or ():
        причина = _чому_не(запис, підтип, контекст)
        if причина is None:
            if запис.get("role") == ВИКОНУВАНИЙ:
                виконувані.append(запис)
            else:
                контекстні.append(запис)
            continue
        if причина["reason"] == ЛИШЕ_КОНТЕКСТНИЙ:
            контекстні.append(запис)
        відхилені.append(причина)
    return виконувані, контекстні, відхилені


def _чому_не(запис, підтип, контекст):
    ід = запис.get("evidence_id")
    ворота = запис.get("gates") or {}
    якщо = lambda причина, **д: dict(  # noqa: E731 — короткий конструктор
        {"evidence_id": ід, "reason": причина}, **д)
    if запис.get("subtype") != підтип:
        return якщо(ІНШИЙ_ПІДТИП, record_subtype=запис.get("subtype"),
                    asked_for=підтип)
    група = контекст.get("crop_group")
    if група is None:
        return якщо(КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА,
                    recorded_crop=контекст.get("crop"))
    if група not in (ворота.get("crop_group") or ()):
        return якщо(КУЛЬТУРА_НЕ_ТА, field_crop_group=група,
                    record_crop_group=ворота.get("crop_group"))
    режим = контекст.get("water_regime")
    if режим in (ворота.get("water_regime_excluded") or ()):
        return якщо(РЕЖИМ_ВИКЛЮЧЕНО, field_water_regime=режим)
    if режим not in (ворота.get("water_regime") or ()):
        return якщо(РЕЖИМ_НЕ_ТОЙ, field_water_regime=режим,
                    record_water_regime=ворота.get("water_regime"))
    for ключ in ворота.get("requires_context_keys") or ():
        if контекст.get(ключ) in (None, "", ПРАКТИКА_НЕ_ВСТАНОВЛЕНА):
            return якщо(БРАКУЄ_КОНТЕКСТУ, context_key=ключ,
                        context_value=контекст.get(ключ))
    for ключ in ворота.get("requires_recorded") or ():
        if контекст.get(ключ) in (None, ""):
            return якщо(БРАКУЄ_ЗАПИСУ, record_key=ключ)
    мапінг = ворота.get("recorded_practice_must_map_to")
    if мапінг == "CONTROL" and контекст.get(
            "local_practice_rank") != НА_ПРАКТИЦІ_АБО_НИЖЧЕ:
        return якщо(МАПІНГ_НЕ_НА_КОНТРОЛЬ,
                    local_practice_rank=контекст.get("local_practice_rank"),
                    source_control=(запис.get("source") or {}).get(
                        "comparator_control"),
                    why="the source excluded densities below its own control, "
                        "so it carries no evidence for a density already at "
                        "or above comparable local practice")
    if запис.get("role") != ВИКОНУВАНИЙ:
        return якщо(ЛИШЕ_КОНТЕКСТНИЙ,
                    why=(запис.get("mapping") or {}).get("why_context_only"))
    return None


# ── ПЕРЕКЛАД ОПУБЛІКОВАНОГО КОНТРАСТУ В R ───────────────────────────────

def відношення(запис, записане_це="CONTROL"):
    """`R = очікуване при альтернативі / очікуване при записаному`.

    ОРІЄНТАЦІЯ НЕ ГУБИТЬСЯ. Джерело публікує `treated / control`. Якщо
    записана практика господарства мапиться на КОНТРОЛЬ, то R — це саме
    опубліковане відношення. Якщо вона мапиться на ОБРОБКУ, напрям
    обертається (`1 / R`), і це окреме твердження, а не те саме число.
    """
    ефект = запис.get("effect") or {}
    опубліковане = ефект.get("ratio_treatment_over_control")
    if ефект.get("kind") not in ВИДИ_З_ЧИСЛОМ or не_число(опубліковане):
        return {"ratio_alternative_over_recorded": None,
                "why": "this record publishes no transferable ratio",
                "effect_kind": ефект.get("kind")}
    опубліковане = float(опубліковане)
    if записане_це == "CONTROL":
        r = опубліковане
        орієнтація = "RECORDED_PRACTICE_IS_THE_SOURCE_CONTROL"
    elif записане_це == "TREATMENT":
        if опубліковане == 0:
            return {"ratio_alternative_over_recorded": None,
                    "why": "published ratio of zero cannot be inverted"}
        r = 1.0 / опубліковане
        орієнтація = "RECORDED_PRACTICE_IS_THE_SOURCE_TREATMENT_INVERTED"
    else:
        return {"ratio_alternative_over_recorded": None,
                "why": "the recorded practice maps to neither arm of this "
                       "contrast"}
    return {
        "ratio_alternative_over_recorded": round(r, 6),
        "published_ratio_treatment_over_control": опубліковане,
        "published_percent": ефект.get("percent"),
        "percent_of": ефект.get("percent_of"),
        "published_orientation": ефект.get("orientation"),
        "recorded_practice_maps_to": записане_це,
        "applied_orientation": орієнтація,
        "denominator": ефект.get("denominator"),
        "inverted": записане_це == "TREATMENT",
        "percent_of_a_yield_gap": False,
    }


def конверт_плечей(запис, норма, клас_одиниці, сходість=None):
    """Знакова відповідь ТАБЛИЦІ ПЛЕЧЕЙ на записану норму господарства.

    ЩО САМЕ ТУТ ВІДБУВАЄТЬСЯ. Плечі індексовані густотою СТОЯННЯ, а
    господарство записує НОРМУ ВИСІВУ. Це різні величини, і перевідного
    коефіцієнта тут немає: посіяні насінини — лише ВЕРХНЯ межа стояння.
    Тому замість вигаданої сходості повертається конверт:

      · `stand_upper_bound` — стояння при 100 % сходості, тобто сама норма;
      · плечі, застосовні САМЕ при цій верхній межі;
      · плечі, застосовні при будь-якому стоянні від найнижчого
        дослідженого рівня до цієї межі;
      · знаковий конверт лише з тих плечей, які джерело оголосило
        ЗНАЧИМИМИ за власним LSD.

    Якщо сходість справді виміряна, викликач передає її, і конверт
    звужується до одного рівня. Без неї точкового числа не буває.

    Нуль тут — РЕЗУЛЬТАТ. Коли жодне застосовне плече не значиме,
    відповідь — «немає матеріального ефекту», а не відмова.
    """
    ефект = запис.get("effect") or {}
    if ефект.get("kind") != ТАБЛИЦЯ_ПЛЕЧЕЙ:
        return {"state": "RECORD_IS_NOT_AN_ARM_TABLE",
                "effect_kind": ефект.get("kind")}
    масштаб = ШКАЛА_НАСІНИН.get(клас_одиниці)
    if масштаб is None or не_число(норма):
        return {"state": ОДИНИЦЯ_НЕ_НА_ШКАЛІ,
                "recorded_unit_class": клас_одиниці,
                "scale_known_for": sorted(ШКАЛА_НАСІНИН),
                "why": "the recorded rate cannot be expressed on the seed "
                       "scale, so it cannot be compared with a stand at all"}
    насінин = float(норма) * масштаб
    опора = ефект.get("tested_support") or {}
    низ = опора.get("min_tested_plants_per_ha")
    верх = опора.get("max_tested_plants_per_ha")
    стояння_межа = насінин if сходість is None else насінин * float(сходість)
    if низ is not None and стояння_межа < низ:
        return {"state": ПОЗА_ОПОРОЮ, "sown_seeds_per_ha": насінин,
                "stand_upper_bound_plants_per_ha": стояння_межа,
                "tested_support_plants_per_ha": [низ, верх],
                "side": "BELOW", "emergence_measured": сходість is not None,
                "why": "even at full emergence this stand is below the "
                       "lowest density the source tested"}
    if верх is not None and (сходість is not None and стояння_межа > верх):
        return {"state": ПОЗА_ОПОРОЮ, "sown_seeds_per_ha": насінин,
                "stand_plants_per_ha": стояння_межа,
                "tested_support_plants_per_ha": [низ, верх],
                "side": "ABOVE", "emergence_measured": True,
                "why": "the measured stand is above the highest density the "
                       "source tested"}
    стеля = min(стояння_межа, верх) if верх is not None else стояння_межа
    # Ключ поверхні НЕ прив'язаний до міжряддя. Міжряддя — фактор ОДНОГО
    # досліду, а не властивість таблиці плечей: інший факторний дослід
    # може класти свої плечі на іншу поверхню (маргінальний ефект,
    # гібрид, строк сівби). Тому тут читається те саме, що й у
    # валідатора: спершу іменована поверхня міжрядь, інакше загальна.
    поверхні = (ефект.get("arms_by_row_spacing_cm")
                or ефект.get("arms") or {})
    при_межі, у_діапазоні = [], []
    for імʼя, поверхня in sorted(поверхні.items()):
        for плече in (поверхня or {}).get("arms") or ():
            звідки = плече.get("from_plants_per_ha")
            куди = плече.get("to_plants_per_ha")
            if звідки is None or куди is None:
                continue
            запис_плеча = dict(плече, surface=імʼя)
            # УСІ плечі таблиці лежать у дослідженій опорі за побудовою.
            # Обмежувати їх стоянням поля не можна: питання «що дасть
            # зміна густоти» саме й означає рух ВГОРУ від того рівня, де
            # поле стоїть, тобто `куди` має право перевищувати стеля.
            у_діапазоні.append(запис_плеча)
            if abs(звідки - стеля) < 1e-6:
                при_межі.append(запис_плеча)
    # ── РІШЕННЯ БЕРЕТЬСЯ ВІД ТОГО РІВНЯ, ДЕ ПОЛЕ СТОЇТЬ ─────────────────
    #
    # Перша редакція брала НАЙВИГІДНІШЕ плече з усього припустимого
    # діапазону. Для поля, яке сіє 78 тис., це означало плече «від 50
    # тис. угору» — тобто обіцянку приросту, якого там немає, бо поле вже
    # стоїть набагато вище. Саме про цю підміну й попереджав Власник.
    #
    # Тому вирішальні плечі — ті, що починаються з НАЙВИЩОГО дослідженого
    # рівня, який не перевищує стояння поля. Решта лишається окремо
    # названою ЧУТЛИВІСТЮ на випадок, коли стояння справді нижче, і
    # вимірювання стояння цю невизначеність закриває.
    рівні = sorted({п["from_plants_per_ha"] for п in у_діапазоні})
    опорний = max([р for р in рівні if р <= стеля], default=None)
    вирішальні = [п for п in у_діапазоні
                  if опорний is not None
                  and п["from_plants_per_ha"] == опорний]
    значимі = [п for п in вирішальні if п.get("significant_at_lsd5")]
    чутливість = [п for п in у_діапазоні
                  if опорний is not None
                  and п["from_plants_per_ha"] < опорний]
    вище_опори = (опорний is None or not вирішальні)
    дельти = [float(п["delta_yield_t_ha"]) for п in значимі]
    # Роздільна здатність джерела — його власний LSD на тій поверхні,
    # з якої взяті вирішальні плечі. Саме вона, а не нуль, є чесною
    # межею твердження «різниці не видно».
    поріг = [(поверхні.get(п["surface"]) or {}).get("lsd5_density_t_ha")
             for п in вирішальні]
    поріг = max([x for x in поріг if x is not None], default=None)
    return {
        "state": (НЕ_ВИЯВЛЕНО_ЕФЕКТУ if not значимі
                  else "SIGNED_ARM_ENVELOPE"),
        "equivalence": ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА,
        "smallest_detectable_difference_t_ha": поріг,
        "why_not_a_zero": (
            None if значимі else
            "the source could not detect a difference between these "
            "densities; its own LSD is the smallest difference it could "
            "have seen, so the effect lies somewhere inside that band and "
            "is NOT established as zero"),
        "undetected_is_not_zero": True,
        "decision_level_plants_per_ha": опорний,
        "decision_arms": вирішальні,
        "stand_is_at_or_above_the_highest_tested_level": вище_опори,
        "why_the_decision_level": (
            "the arms that start at the highest tested density not above "
            "this field's stand: a field already standing there cannot be "
            "promised the gain of moving up from the lowest tested density"),
        "sensitivity_arms_if_the_stand_is_lower": чутливість,
        "measuring_the_stand_would_close_this": bool(чутливість)
        and сходість is None,
        "sown_seeds_per_ha": насінин,
        "recorded_unit_class": клас_одиниці,
        "source_rate_unit": ефект.get("source_unit_of_the_rate"),
        "emergence_measured": сходість is not None,
        "stand_upper_bound_plants_per_ha": стояння_межа,
        "stand_used_plants_per_ha": стеля,
        "tested_support_plants_per_ha": [низ, верх],
        "sown_seeds_are_an_upper_bound_on_the_stand": сходість is None,
        "why_not_a_point_estimate": (
            None if сходість is not None else ПОСІВ_НЕ_СТОЯННЯ),
        "arms_applicable_at_the_stand_bound": при_межі,
        "arms_applicable_across_the_admissible_range": у_діапазоні,
        "significant_arms": значимі,
        "signed_envelope_t_ha": {
            "lower": (round(min(дельти), 6) if дельти
                      else (-поріг if поріг is not None else None)),
            "upper": (round(max(дельти), 6) if дельти
                      else (поріг if поріг is not None else None)),
            "central_is_not_invented": True,
            "is_a_detection_bound_not_an_effect": not значимі,
            "meaning": ("with significant arms: the smallest and largest "
                        "published deltas admissible for this stand. "
                        "Without them: the source's own detection limit "
                        "(plus and minus its LSD), which bounds where the "
                        "effect may lie and is NOT a zero effect"),
        },
        "no_effect_detected": not значимі,
        # Ключа `no_material_effect` тут НЕМА свідомо: він читався як
        # «матеріального ефекту немає», тобто як встановлений нуль, і
        # саме цим приховував те, що джерело віддало лише МЕЖУ.
        "lsd_basis": {імʼя: (п or {}).get("lsd5_density_t_ha")
                      for імʼя, п in sorted(поверхні.items())},
        "surfaces_kept_separate_because": (запис.get("mapping") or {}).get(
            "why_row_spacing_matters"),
    }


def дельта_y(база_t_ha, r):
    """`ΔY = Y_база × (R − 1)`. Знаменник — урожай, а не розрив еталона."""
    if база_t_ha is None or не_число(r):
        return None
    return round(float(база_t_ha) * (float(r) - 1.0), 6)


# ── ПРОВЕНАНС ОДНОГО ЗАПИСУ ДЛЯ PAYLOAD ─────────────────────────────────

def провенанс(запис):
    """Рівно те, що робить число перевірюваним читачем. Без таблиць джерела."""
    джерело = запис.get("source") or {}
    ефект = запис.get("effect") or {}
    перенос = запис.get("transfer") or {}
    return {
        "evidence_id": запис.get("evidence_id"),
        "evidence_model_version": запис.get("model_version"),
        "subtype": запис.get("subtype"),
        "research_role": запис.get("role"),
        "authors": джерело.get("authors"),
        "year": джерело.get("year"),
        "title": джерело.get("title"),
        "journal": джерело.get("journal"),
        "doi": джерело.get("doi"),
        "publication_type": джерело.get("publication_type"),
        "studies": джерело.get("studies"),
        "observations": джерело.get("observations"),
        "sites": джерело.get("sites"),
        "countries": джерело.get("countries"),
        "comparator_control": джерело.get("comparator_control"),
        "comparator_treatment": джерело.get("comparator_treatment"),
        "experimental_source_environment": запис.get("source_environment"),
        "experimental_density_levels": (запис.get("mapping") or {}).get(
            "source_population_treatments"),
        "experimental_density_unit": (запис.get("mapping") or {}).get(
            "source_population_unit"),
        "source_is_context_not_a_numeric_field_effect": (
            запис.get("role") != ВИКОНУВАНИЙ),
        "field_agroclimatic_similarity_confirmed": False,
        "effect_kind": ефект.get("kind"),
        "published_percent": ефект.get("percent"),
        "percent_of": ефект.get("percent_of"),
        "uncertainty": запис.get("uncertainty"),
        "transferability": перенос.get("state"),
        "transfer_note": перенос.get("note"),
        "source_limitations": list(перенос.get("limitations") or ()),
        "sampling_bias": перенос.get("sampling_bias"),
        "overlap_claim_id": запис.get("overlap_claim_id"),
        "verified": запис.get("verified"),
        "origin_type": E.OriginType.EXTERNAL_RESEARCH,
        "country_decided_the_match": False,
        "network_was_queried_at_runtime": False,
    }


_ПЕРЕНОС = {
    "LIMITED_TRANSFER": E.TransferabilityState.LIMITED_TRANSFER,
    "ACCEPTABLE_TRANSFER": E.TransferabilityState.ACCEPTABLE_TRANSFER,
    "DIRECT_MATCH": E.TransferabilityState.DIRECT_MATCH,
    "NOT_TRANSFERABLE": E.TransferabilityState.NOT_TRANSFERABLE,
}


def стан_переносу(запис):
    """Стан переносу словником чинного evidence-рантайму, не своїм."""
    стан = (запис.get("transfer") or {}).get("state")
    return _ПЕРЕНОС.get(стан, E.TransferabilityState.UNASSESSED)


def специфікація():
    """Машиночитний контракт бібліотеки — для сторожі й для звіту."""
    дані = реєстр()
    записи = дані.get("records") or ()
    return {
        "version": ВЕРСІЯ,
        "registry_schema": дані.get("schema"),
        "registry_model_version": дані.get("model_version"),
        "registry_last_verified": дані.get("last_verified"),
        "registry_file": "app/core/напрями/params/"
                         "global_crop_response_evidence_v1.json",
        "records_total": len(записи),
        "records_executable": sum(1 for з in записи
                                  if з.get("role") == ВИКОНУВАНИЙ),
        "records_context_only": sum(1 for з in записи
                                    if з.get("role") == ЛИШЕ_КОНТЕКСТ),
        "executable_by_crop_group": sorted({
            з.get("crop_group") for з in записи
            if з.get("role") == ВИКОНУВАНИЙ}),
        "crop_groups_mapped": len(
            ((дані.get("crop_groups") or {}).get("map") or {})),
        "crop_groups_without_executable_evidence": list(
            (дані.get("crop_groups") or {}).get(
                "groups_without_executable_evidence_in_this_version") or ()),
        "subtypes": [ГЕНОТИП, ГУСТОТА],
        "seeding_rate_unit_classes": [НАСІНИН_ГА, ТИС_НАСІНИН_ГА, НАСІНИН_М2,
                                      КГ_ГА, РОСЛИН_ГА, БЕЗ_ОДИНИЦІ,
                                      НЕ_РОЗІБРАНО],
        "seed_count_converted_to_plant_stand": False,
        "kg_per_ha_converted_to_seed_count": False,
        "emergence_fraction_assumed": False,
        "country_or_region_is_a_matching_rule": False,
        "runtime_network_access": False,
        "second_evidence_authority_created": False,
        "registry_problems": перевірити(дані),
        "rejection_reasons": sorted({
            ІНШИЙ_ПІДТИП, КУЛЬТУРА_НЕ_ТА, КУЛЬТУРА_НЕ_ВІДОБРАЖЕНА,
            РЕЖИМ_НЕ_ТОЙ, РЕЖИМ_ВИКЛЮЧЕНО, БРАКУЄ_КОНТЕКСТУ, БРАКУЄ_ЗАПИСУ,
            МАПІНГ_НЕ_НА_КОНТРОЛЬ, ЛИШЕ_КОНТЕКСТНИЙ}),
        "next_verification_targets": list(
            дані.get("next_verification_targets") or ()),
    }
