# -*- coding: utf-8 -*-
"""КАНОНІЧНА МАТРИЦЯ НОРМ ВИСІВУ · рантайм `FF-D1-SEED-MATRIX/1.0`.

ЩО ЦЕ. Власник затвердив числову матрицю норм висіву для КУКУРУДЗИ НА
ЗЕРНО та ОЗИМОГО РІПАКУ. Для цих двох культур матриця — ЄДИНИЙ числовий
авторитет норми. Решта шести культур у книзі позначені як КАРТА
РОЗШИРЕННЯ (аркуш `14_Інші_культури`), тож нормою для них матриця не
керує й конкурувати з наявною бібліотекою доказів не може.

ЩО ЦЕЙ МОДУЛЬ РОБИТЬ. Читає СКОМПІЛЬОВАНИЙ JSON (ніколи не книгу, ніколи
не мережу, ніколи не екранний текст), підбирає придатні рядки за
НАЗВАНИМИ предикатами, застосовує чинні поправки G7/G8/G9 із їхньою
взаємовиключністю й віддає структуру, з якої далі будується присуд.

ТРИ РЕЧІ, ЯКИХ ТУТ НЕ БУВАЄ НІКОЛИ:
  1 · базиси не плутаються. СХОЖІ НАСІНИНИ, ФІЗИЧНО ПОСІЯНІ НАСІНИНИ й
      РОСЛИНИ НА ЗБИРАННІ — три різні виміряні речі. У цього
      господарства не записано ні схожості, ні встановлення, тому 23 із
      37 рядків кукурудзи, 26 із 43 рядків ріпаку й 39 із 63 клітинок
      ґрунт×клімат ПРИНЦИПОВО не порівнюються з його записами;
  2 · роль числа зберігається. ТОЧКА не стає жорсткою верхньою межею,
      СЦЕНАРНА ТОЧКА не стає оптимумом, ВЕРХНЯ МЕЖА не стає діапазоном;
  3 · % поправки норми — це НЕ % врожаю. Книга не створює ні `ΔY`, ні
      гривні (рішення Власника D26).
"""
import collections
import json
import os

# ── БАЗИСИ · три різні виміряні речі ────────────────────────────────────
СХОЖІ = "GERMINABLE_SEEDS_PER_HA"
ПОСІЯНІ = "SOWN_PHYSICAL_SEEDS_PER_HA"
РОСЛИНИ_ЗБИР = "ESTABLISHED_PLANTS_PER_HA_AT_HARVEST"

# ── КУЛЬТУРИ, якими матриця керує ───────────────────────────────────────
КУКУРУДЗА = "MAIZE_GRAIN"
РІПАК = "WINTER_OILSEED_RAPE"
КЕРОВАНІ = (КУКУРУДЗА, РІПАК)

# Назви культур господарства → код матриці. Інші культури сюди НЕ
# потрапляють свідомо: книга для них нормою не керує.
НАЗВА_КУЛЬТУРИ = {
    "Кукурудза на зерно": КУКУРУДЗА,
    "Ріпак озимий": РІПАК,
}

# ── СТАНИ ПІДБОРУ ───────────────────────────────────────────────────────
ПІДІБРАНО = "MATRIX_ROWS_SELECTED"
БАЗИС_НЕ_ТОЙ = "NO_ROW_SHARES_THE_RECORDED_BASIS"
НЕ_КЕРОВАНА = "CROP_IS_NOT_GOVERNED_BY_THIS_MATRIX"
БЕЗ_ПРИДАТНИХ = "NO_ROW_CONDITION_MATCHES_THIS_FIELD_SEASON"
КОНФЛІКТ = "APPLICABLE_ROWS_CONFLICT_AND_NO_TIE_BREAKER_IS_JUSTIFIED"
# Рядок придатний, але книга САМА каже, що межею він не є, тому смугою
# для присуду він бути не може.
БЕЗ_СМУГИ = "APPLICABLE_ROWS_EXIST_BUT_NONE_DECLARES_ITSELF_A_LIMIT"

# `range_role`, яким книга прямо відмовляє рядку в ролі межі. Решта
# точкових ролей теж не є твердими межами — про це дбає шар присуду, —
# але ця роль каже це СЛОВАМИ, тому такий рядок не стає смугою, проти
# якої судять придатність.
РОЛЬ_НЕ_МЕЖА = "APPROXIMATE_POINT_NOT_A_LIMIT"

# ── ПРИЧИНИ НЕПРИДАТНОСТІ · кожна названа ───────────────────────────────
ПР_БАЗИС = "ROW_BASIS_DIFFERS_FROM_THE_RECORDED_BASIS"
ПР_ЄКО = "FIELD_CEC_IS_OUTSIDE_THE_ROW_CEC_CONDITION"
ПР_ЄКО_НЕМА = "ROW_CONSTRAINS_CEC_BUT_THE_FIELD_HAS_NO_MEASURED_CEC"
ПР_ЄКО_НЕ_ВИТЯГТИ = "ROW_CEC_CONDITION_IS_NOT_MACHINE_EXTRACTABLE"
ПР_ОМ = "FIELD_ORGANIC_MATTER_IS_OUTSIDE_THE_ROW_CONDITION"
ПР_ОМ_НЕМА = "ROW_CONSTRAINS_ORGANIC_MATTER_BUT_THE_FIELD_HAS_NONE"
ПР_СПЕЙС = "FIELD_ROW_SPACING_IS_OUTSIDE_THE_ROW_CONDITION"
ПР_СПЕЙС_НЕМА = ("ROW_CONSTRAINS_ROW_SPACING_BUT_THE_OPERATION_HAS_NO_"
                 "DOCUMENTED_SPACING")
ПР_СПЕЙС_НЕ_ВИТЯГТИ = "ROW_SPACING_CONDITION_IS_NOT_MACHINE_EXTRACTABLE"
ПР_ГЕНОТИП = "ROW_IS_ONLY_FOR_A_NAMED_GENOTYPE_THAT_IS_NOT_DOCUMENTED_HERE"
ПР_СТРОК = "RECORDED_SOWING_DATE_IS_OUTSIDE_THE_ROW_SOWING_WINDOW"
ПР_СТРОК_НЕМА = "ROW_CONSTRAINS_THE_SOWING_WINDOW_BUT_NO_SOWING_DATE_IS_RECORDED"
ПР_СТРОК_НЕ_ВИТЯГТИ = "ROW_SOWING_CLASS_HAS_NO_DATES_SO_IT_CANNOT_BE_VERIFIED"

# Витяг предикатів із компілятора.
ПОВНО = "EXTRACTED"
НЕ_ЗАДАНО = "ROW_DOES_NOT_CONSTRAIN_THIS_DIMENSION"
НЕ_ВИТЯГТИ = "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT"

_ФАЙЛ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params",
                     "d1_seed_matrix_v1_0.json")
_КЕШ = {}


def матриця():
    """Скомпільована матриця. Читається один раз, з диска, без мережі."""
    if "дані" not in _КЕШ:
        with open(_ФАЙЛ, encoding="utf-8") as f:
            _КЕШ["дані"] = json.load(f)
    return _КЕШ["дані"]


def версія():
    м = матриця()
    return {
        "matrix_version": м["matrix_version"],
        "source_workbook_sha256": м["source_workbook_sha256"],
        "source_workbook_name": м["source_workbook_name"],
    }


def керована(культура):
    """Чи матриця керує нормою цієї культури."""
    return НАЗВА_КУЛЬТУРИ.get(культура)


def нормові_рядки(код_культури):
    м = матриця()
    if код_культури == КУКУРУДЗА:
        return м["maize_rate_rows"]
    if код_культури == РІПАК:
        return м["rape_rate_rows"]
    return []


def _у_межах(значення, низ, верх):
    if значення is None:
        return None
    if низ is not None and float(значення) < float(низ):
        return False
    if верх is not None and float(значення) > float(верх):
        return False
    return True


def _міжряддя_підходить(предикат, фактичне):
    """Міжряддя поля проти умови рядка.

    Повертає `(True/False/None, причина)`. `None` означає «рядок
    обмежує, а факту немає» — і це НЕ «підходить». GO прямо забороняє
    домислювати 12,5 см із переліку сівалок господарства.
    """
    стан = предикат.get("state")
    if стан == НЕ_ЗАДАНО:
        return True, None
    if стан == НЕ_ВИТЯГТИ:
        return False, ПР_СПЕЙС_НЕ_ВИТЯГТИ
    if фактичне is None:
        return False, ПР_СПЕЙС_НЕМА
    ф = float(фактичне)
    if "values_cm" in предикат:
        якщо = any(abs(ф - float(v)) < 1e-9 for v in предикат["values_cm"])
        return (True, None) if якщо else (False, ПР_СПЕЙС)
    діап = предикат.get("range_cm")
    if діап:
        якщо = float(діап[0]) - 1e-9 <= ф <= float(діап[1]) + 1e-9
        return (True, None) if якщо else (False, ПР_СПЕЙС)
    return False, ПР_СПЕЙС_НЕ_ВИТЯГТИ


def оцінити_рядок(рядок, факти):
    """Чи цей рядок книги придатний до цього поле-сезону.

    Віддає `(придатний, [причини])`. Причин може бути кілька, і вони
    НАЗВАНІ: «не підійшло» без причини тут не буває.
    """
    причини = []
    п = рядок.get("predicates") or {}

    # ── БАЗИС · найсуворіші ворота в усьому модулі ───────────────────
    if рядок.get("basis") != факти.get("recorded_basis"):
        причини.append(ПР_БАЗИС)

    # ── ТІЛЬКИ НАЗВАНИЙ ГЕНОТИП ──────────────────────────────────────
    качан = рядок.get("ear_type_model")
    if качан and качан.startswith("NAMED_GENOTYPE_ONLY"):
        if not факти.get("documented_genotype"):
            причини.append(ПР_ГЕНОТИП)

    # ── ЄКО ──────────────────────────────────────────────────────────
    if п.get("cec_state") == НЕ_ВИТЯГТИ:
        причини.append(ПР_ЄКО_НЕ_ВИТЯГТИ)
    elif п.get("cec_state") == ПОВНО:
        у = _у_межах(факти.get("cec"), п.get("cec_min"), п.get("cec_max"))
        if у is None:
            причини.append(ПР_ЄКО_НЕМА)
        elif not у:
            причини.append(ПР_ЄКО)

    # ── ОРГАНІЧНА РЕЧОВИНА ───────────────────────────────────────────
    if п.get("om_state") == ПОВНО and (п.get("om_min") is not None
                                       or п.get("om_max") is not None):
        у = _у_межах(факти.get("organic_matter"), п.get("om_min"),
                     п.get("om_max"))
        if у is None:
            причини.append(ПР_ОМ_НЕМА)
        elif not у:
            причини.append(ПР_ОМ)

    # ── МІЖРЯДДЯ ─────────────────────────────────────────────────────
    ок, чому = _міжряддя_підходить(п.get("row_spacing") or {},
                                   факти.get("row_spacing_cm"))
    if not ок:
        причини.append(чому)

    # ── СТРОК СІВБИ ──────────────────────────────────────────────────
    #
    # Для озимого ріпаку це головний розрізнювач: `DT05` розносить
    # 350 / 650–700 / 800 тис. саме за строком і прямо забороняє
    # усереднювати ці сценарії. Без цього виміру три локальні рядки
    # Власника виглядали однаково придатними й давали конфлікт там, де
    # його розв'язує дата сівби, яку господарство ЗАПИСУЄ.
    ок, чому = _строк_підходить(п.get("sowing_window") or {},
                                 факти.get("sowing_date"))
    if not ок:
        причини.append(чому)

    return (not причини), причини


def застереження_рядка(рядок, факти):
    """Вимір, який ПРОЧИТАНО, але підтвердити нічим · не відмова.

    ЧОМУ ЦЕ ОКРЕМО ВІД ВІДМОВИ. Перша редакція відхиляла рядок, чий
    клас строку не має дат. Це зробило покриття ГІРШИМ, ніж було: усі
    загальні комбінаційні рядки (`G-C01`–`G-C04`) мають клас на одне
    слово («Оптимальний», «Пізній»), тому вони відпадали назавжди — не
    через брак даних господарства, який Власник може закрити записом, а
    через формулювання самої книги, якого він закрити не може.
    Застереження лишає рядок у грі й водночас не дає нічого тихо
    стверджувати.
    """
    з = []
    ст = (рядок.get("predicates") or {}).get("sowing_window") or {}
    if ст.get("state") == НЕ_ВИТЯГТИ and факти.get("sowing_date"):
        з.append({
            "dimension": "SOWING_WINDOW",
            "caveat": ПР_СТРОК_НЕ_ВИТЯГТИ,
            "row_class": ст.get("class_only") or ст.get("text"),
            "why": "рядок називає КЛАС строку без дат, тому збіг із "
                   "записаною датою сівби підтвердити нічим. Книга ніде "
                   "не задає, якими датами цей клас обмежений, і "
                   "домалювати їх самому означало б завести число, якого "
                   "в затвердженому джерелі немає",
            "this_is_not_a_match_and_not_a_mismatch": True,
        })
    return з


def _строк_підходить(предикат, дата):
    """Чи записана дата сівби лежить у вікні рядка · `(ок, причина)`.

    `дата` — `datetime.date` або `YYYY-MM-DD`. Порівнюється лише
    місяць-день: вікно книги календарне й року не має.

    Клас без дат тут НЕ відхиляє: він іде застереженням через
    `застереження_рядка`. Відхиляє лише справжня невідповідність
    витягнутому вікну або брак записаної дати проти такого вікна.
    """
    стан = предикат.get("state")
    if стан in (НЕ_ЗАДАНО, НЕ_ВИТЯГТИ):
        return True, None
    якщо = _місяць_день(дата)
    if якщо is None:
        return False, ПР_СТРОК_НЕМА
    низ, верх = предикат.get("from"), предикат.get("to")
    if низ and якщо < (низ[0], низ[1]):
        return False, ПР_СТРОК
    if верх and якщо > (верх[0], верх[1]):
        return False, ПР_СТРОК
    return True, None


def _місяць_день(дата):
    """`(місяць, день)` із дати або рядка `YYYY-MM-DD`, інакше `None`."""
    if дата is None:
        return None
    if hasattr(дата, "month") and hasattr(дата, "day"):
        return (дата.month, дата.day)
    частини = str(дата)[:10].split("-")
    if len(частини) != 3:
        return None
    try:
        return (int(частини[1]), int(частини[2]))
    except ValueError:
        return None


# ── ПРІОРИТЕТ PR01 · конкретність перемагає загальність ─────────────────
#
# Книга, аркуш `09_Генетика_строки`: «Локально визначений сценарій →
# точна генетика → повна комбінація → загальний». Це правило
# МАРШРУТИЗАЦІЇ, а не автоматичне доведення точності (так і написано).
ПОРЯДОК_СТАТУСІВ = (
    "ACTIVE_LOCAL_ESTIMATE",       # локально визначений сценарій Власника
    "ACTIVE_SOURCE_SCENARIO",      # джерельний сценарій
    "ACTIVE_SOURCE_RATE",          # джерельна норма
    "ACTIVE_COMPUTED_SCENARIO",    # розрахунковий сценарій
    "ACTIVE_EXPERT_RULE",          # загальне експертне правило
)


def _вага(рядок):
    статус = рядок.get("rule_status")
    качан = рядок.get("ear_type_model") or ""
    п = рядок.get("predicates") or {}
    конкретність = 0
    if качан.startswith("NAMED_GENOTYPE_ONLY"):
        конкретність -= 2          # точна генетика конкретніша
    if п.get("cec_state") == ПОВНО:
        конкретність -= 1
    if (п.get("row_spacing") or {}).get("state") == ПОВНО:
        конкретність -= 1
    if (п.get("sowing_window") or {}).get("state") == ПОВНО:
        конкретність -= 1          # названий строк конкретніший за «будь-коли»
    індекс = (ПОРЯДОК_СТАТУСІВ.index(статус)
              if статус in ПОРЯДОК_СТАТУСІВ else 9)
    return (індекс, конкретність, рядок.get("rule_id") or "")


def підібрати(культура, факти):
    """Придатні рядки матриці для поле-сезону · із причинами відмов.

    Нічого не усереднюється. Коли придатні рядки дають різні інтервали
    без виправданого розв'язувача, це оголошується КОНФЛІКТОМ джерел —
    так вимагає `PR02`, і ні середнє, ні більша гривня тут не беруться.
    """
    код = керована(культура)
    базове = {
        "matrix": версія(),
        "crop": культура,
        "crop_code": код,
        "recorded_basis": факти.get("recorded_basis"),
        "percent_adjustments_are_not_yield_percent": True,
        "the_matrix_creates_no_delta_y_and_no_money": True,
    }
    if not код:
        return dict(базове, state=НЕ_КЕРОВАНА,
                    why="книга керує нормою лише кукурудзи на зерно й "
                        "озимого ріпаку; для решти культур аркуш "
                        "14_Інші_культури прямо каже «карта розширення, "
                        "не автоматична норма»")
    рядки = нормові_рядки(код)
    придатні, відхилені = [], []
    for р in рядки:
        ок, причини = оцінити_рядок(р, факти)
        (придатні if ок else відхилені).append(
            {"rule_id": р["rule_id"], "reasons": причини, "row": р,
             "caveats": застереження_рядка(р, факти) if ок else []})
    базове["rows_considered"] = len(рядки)
    базове["rejected"] = [{"rule_id": в["rule_id"], "reasons": в["reasons"]}
                          for в in відхилені]
    базове["rejection_counts"] = dict(collections.Counter(
        пр for в in відхилені for пр in в["reasons"]))
    базове["rows_sharing_the_recorded_basis"] = sum(
        1 for р in рядки if р.get("basis") == факти.get("recorded_basis"))
    if not придатні:
        стан = (БАЗИС_НЕ_ТОЙ
                if базове["rows_sharing_the_recorded_basis"] == 0
                else БЕЗ_ПРИДАТНИХ)
        return dict(базове, state=стан, selected=None, applicable=[],
                    why=("жоден рядок книги не оголошений у тій самій "
                         "одиниці, що записана норма, тому порівнювати "
                         "нема з чим" if стан == БАЗИС_НЕ_ТОЙ else
                         "рядки в тій самій одиниці є, але жоден не "
                         "описує умови цього поле-сезону"))
    придатні.sort(key=lambda в: _вага(в["row"]))
    # ── РЯДОК, ЯКИЙ КНИГА НЕ ВВАЖАЄ МЕЖЕЮ, СМУГОЮ НЕ СТАЄ ───────────
    #
    # ЗНАЙДЕНО ВЛАСНОЮ ПЕРЕВІРКОЮ НА СПРАВЖНІХ НОРМАХ. `V-K11` — це
    # локальна оцінка Власника 40 тис. із роллю `APPROXIMATE_POINT_NOT_
    # A_LIMIT` і підписом «крайній малоресурсний сценарій». За `PR01`
    # локальна оцінка стоїть вище загального правила, тому саме вона
    # ставала довідкою для звичайного поля з 75 тис. — і записана норма
    # виглядала «вищою за довідку» проти сценарію зовсім іншої
    # ситуації.
    #
    # Тут не вигадано нічого: смуга, проти якої судять придатність, —
    # це межа, а книга про цей рядок прямо каже «не межа». Рядок
    # лишається серед придатних і видимим, але довідкою не стає.
    смугові = [в for в in придатні
               if в["row"].get("range_role") != РОЛЬ_НЕ_МЕЖА]
    не_межі = [в for в in придатні
               if в["row"].get("range_role") == РОЛЬ_НЕ_МЕЖА]
    базове["rows_that_decline_to_be_a_limit"] = [{
        "rule_id": в["row"]["rule_id"],
        "rate_from": в["row"]["rate_from"],
        "rate_to": в["row"]["rate_to"],
        "range_role": в["row"]["range_role"],
        "why_not_a_reference": "книга оголошує цей рядок орієнтовною "
                               "точкою, яка НЕ є межею, тому смугою для "
                               "присуду про придатність він бути не може",
    } for в in не_межі]
    if not смугові:
        return dict(базове, state=БЕЗ_СМУГИ, selected=None,
                    applicable=[{
                        "rule_id": в["row"]["rule_id"],
                        "rate_from": в["row"]["rate_from"],
                        "rate_to": в["row"]["rate_to"],
                        "basis": в["row"]["basis"],
                        "range_role": в["row"]["range_role"],
                        "rule_status": в["row"]["rule_status"],
                        "evidence_strength": в["row"]["evidence_strength"],
                        "source_ids": в["row"]["source_ids"],
                    } for в in придатні],
                    why="придатні рядки є, але кожен із них книга оголошує "
                        "орієнтовною точкою, що НЕ є межею. Судити "
                        "придатність проти того, що джерело межею не "
                        "вважає, означало б вигадати межу")
    придатні = смугові
    обраний = придатні[0]["row"]
    # ── КОНФЛІКТ · різні інтервали на тому самому щаблі пріоритету ───
    щабель = _вага(обраний)[0]
    на_щаблі = [в for в in придатні if _вага(в["row"])[0] == щабель]
    рівні = [в["row"] for в in на_щаблі]
    інтервали = {(в.get("rate_from"), в.get("rate_to")) for в in рівні}
    конфлікт = len(інтервали) > 1
    розвʼязано = None
    if конфлікт:
        # ── ЄДИНИЙ ДОЗВОЛЕНИЙ РОЗВʼЯЗУВАЧ: ПЕРЕВІРНІСТЬ УМОВИ ────────
        #
        # `PR02` забороняє усереднювати різні придатні інтервали й брати
        # більший. Він НЕ забороняє відкласти рядок, чию власну умову
        # неможливо звірити з цим полем: це те саме правило, яке вже діє
        # для ЄКО («ЄКО близько 7» не підтверджується нічим). Тут воно
        # застосоване до строку сівби — головного розрізнювача ріпаку за
        # `DT05` (350 / 650–700 / 800 тис. — різні сценарії строку, і
        # книга прямо каже їх не усереднювати).
        #
        # Жодного вибору за величиною: якщо після відкладання лишається
        # не один рядок, конфлікт лишається конфліктом.
        перевірні = [в for в in на_щаблі if not в["caveats"]]
        інт_п = {(в["row"].get("rate_from"), в["row"].get("rate_to"))
                 for в in перевірні}
        if перевірні and len(інт_п) == 1:
            конфлікт = False
            обраний = sorted(перевірні,
                             key=lambda в: _вага(в["row"]))[0]["row"]
            відкладені = [в for в in на_щаблі if в["caveats"]]
            розвʼязано = {
                "resolver": "ONLY_ROWS_WHOSE_OWN_CONDITION_CAN_BE_VERIFIED",
                "why": "рядки, чий клас строку сівби не має дат, відкладені: "
                       "звірити їх із записаною датою нічим. Це та сама "
                       "межа, що вже діє для ЄКО, а не вибір за величиною",
                "set_aside": [{
                    "rule_id": в["row"]["rule_id"],
                    "rate_from": в["row"]["rate_from"],
                    "rate_to": в["row"]["rate_to"],
                    "caveats": в["caveats"]} for в in відкладені],
                "nothing_was_averaged": True,
                "no_row_was_preferred_for_being_larger_or_smaller": True,
            }
    базове["caveats"] = [з for в in придатні for з in в["caveats"]]
    базове["a_caveat_is_not_a_match_and_not_a_mismatch"] = True
    базове["conflict_resolution"] = розвʼязано
    базове["applicable"] = [{
        "rule_id": в["row"]["rule_id"],
        "rate_from": в["row"]["rate_from"],
        "rate_to": в["row"]["rate_to"],
        "basis": в["row"]["basis"],
        "range_role": в["row"]["range_role"],
        "rule_status": в["row"]["rule_status"],
        "evidence_strength": в["row"]["evidence_strength"],
        "source_ids": в["row"]["source_ids"],
    } for в in придатні]
    return dict(
        базове,
        state=КОНФЛІКТ if конфлікт else ПІДІБРАНО,
        selected=None if конфлікт else _обраний_опис(обраний),
        conflicting_rows=([_обраний_опис(в) for в in рівні]
                          if конфлікт else None),
        why_conflict=("кілька придатних рядків того самого щабля "
                      "пріоритету дають різні інтервали. PR02 забороняє "
                      "усереднювати їх або брати більший: конфлікт "
                      "джерел показується як конфлікт" if конфлікт
                      else None),
        priority_rule="PR01: локальний сценарій → точна генетика → "
                      "повна комбінація → загальний",
        nothing_was_averaged=True,
    )


def _обраний_опис(рядок):
    return collections.OrderedDict([
        ("rule_id", рядок["rule_id"]),
        ("rate_from", рядок["rate_from"]),
        ("rate_to", рядок["rate_to"]),
        ("basis", рядок["basis"]),
        ("basis_original", рядок["basis_original"]),
        ("range_role", рядок["range_role"]),
        ("range_role_original", рядок["range_role_original"]),
        ("rule_status", рядок["rule_status"]),
        ("rule_status_original", рядок["rule_status_original"]),
        ("evidence_strength", рядок["evidence_strength"]),
        ("ear_type_model", рядок["ear_type_model"]),
        ("genotype_or_scenario", рядок["genotype_or_scenario"]),
        ("sowing_date_class", рядок["sowing_date_class"]),
        ("row_spacing_cm_text", рядок["row_spacing_cm_text"]),
        ("soil_cec_om_text", рядок["soil_cec_om_text"]),
        ("weather_phase_text", рядок["weather_phase_text"]),
        ("applies_where", рядок["applies_where"]),
        ("included_mechanisms", рядок["included_mechanisms"]),
        ("source_ids", рядок["source_ids"]),
        ("reading_rule_priority", рядок["reading_rule_priority"]),
        ("origin_row", рядок["origin_row"]),
        ("a_point_is_not_a_hard_limit",
         рядок["range_role"] in ("POINT", "SCENARIO_POINT",
                                 "APPROXIMATE_POINT",
                                 "APPROXIMATE_POINT_NOT_A_LIMIT")),
    ])


# ══ АРИФМЕТИКА КНИГИ ═══════════════════════════════════════════════════
#
# Усе нижче відтворює рівно ті формули, які книга сама перевіряє на
# аркуші `13_Контроль` (Q01–Q24). Жодної іншої агрономії тут немає.

def геометрія(насінин_га, міжряддя_см):
    """Геометрія висіву · перевірки книги Q21/Q22.

    Нічого агрономічного: метри рядка на гектар, насінини на метр рядка
    й інтервал у рядку. Книга прямо каже (аркуш 07), що це геометрія
    «без агрономічного присуду».
    """
    if насінин_га is None or not міжряддя_см:
        return None
    м_рядка_на_га = 10000.0 / (float(міжряддя_см) / 100.0)
    насінин_на_м = float(насінин_га) / м_рядка_на_га
    return {
        "row_metres_per_ha": м_рядка_на_га,
        "seeds_per_m2": float(насінин_га) / 10000.0,
        "seeds_per_row_metre": насінин_на_м,
        "in_row_interval_cm": (100.0 / насінин_на_м) if насінин_на_м else None,
        "is_geometry_without_an_agronomic_verdict": True,
    }


def схожі_в_рослини(схожих_га, p_до_зими=None, q_до_збирання=None):
    """СХОЖІ насінини → рослини/м² за етапами · Q13/Q14.

    Кожен коефіцієнт має ФАЗУ, і фази не змішуються. Немає коефіцієнта
    фази — густота цієї фази ПОРОЖНЯ, а не нуль (Q15/Q16).
    """
    якщо = {
        "germinable_per_ha": схожих_га,
        "p_to_winter": p_до_зими,
        "q_to_harvest": q_до_збирання,
        "each_factor_carries_its_phase": True,
        "a_missing_phase_factor_leaves_that_density_empty_not_zero": True,
    }
    if схожих_га is None or p_до_зими is None:
        return dict(якщо, plants_per_m2_to_winter=None,
                    plants_per_m2_at_harvest=None,
                    why="без коефіцієнта p до зими густота порожня")
    до_зими = float(схожих_га) * float(p_до_зими) / 10000.0
    if q_до_збирання is None:
        return dict(якщо, plants_per_m2_to_winter=до_зими,
                    plants_per_m2_at_harvest=None,
                    why="без коефіцієнта q до збирання густота збирання "
                        "порожня")
    return dict(якщо, plants_per_m2_to_winter=до_зими,
                plants_per_m2_at_harvest=до_зими * float(q_до_збирання))


def рослини_в_схожі(рослин_м2, p_до_зими, q_до_збирання):
    """Зворотний розрахунок · Q17/Q18. Без коефіцієнтів — порожньо."""
    if рослин_м2 is None or not p_до_зими or not q_до_збирання:
        return None
    return float(рослин_м2) * 10000.0 / (float(p_до_зими)
                                         * float(q_до_збирання))


# ── ЧИННІ ПОПРАВКИ · G7 / G8 / G9 ──────────────────────────────────────
#
# Рішення Власника D05–D08 і аркуш `04_Чинні_поправки`:
#   · G7 і G8 — ОДИН механізм `SOIL_RESOURCE`, і вони ВЗАЄМОВИКЛЮЧНІ
#     (D07: «або-або; не подвоювати»);
#   · ні G7, ні G8 не кладуться поверх уже ґрунтово-скоригованої бази,
#     тобто поверх готової клітинки `03_Ґрунт_клімат` (Q06);
#   · G8 не працює, якщо погода ОБМЕЖУЄ або невідома (Q05/Q12);
#   · G9 — рівно ОДИН раз і лише якщо компенсація ще не в базі (Q08);
#   · % поправки норми — це НЕ % врожаю (D26).
SOIL_RESOURCE = "SOIL_RESOURCE"
ESTABLISHMENT = "ESTABLISHMENT"
ROW_CROWDING = "ROW_CROWDING"


def поправки(код_культури):
    return [п for п in матриця()["active_adjustments"]
            if п["crop"] in (код_культури, "BOTH", "ALL")]


def _поправка(ід):
    for п in матриця()["active_adjustments"]:
        if п["adjustment_id"] == ід:
            return п
    return None


def застосувати_поправки(база, код_культури, умови, вже_враховано=()):
    """Чинні поправки до БАЗОВОЇ НОРМИ НАСІННЯ · не до врожаю.

    `умови` — названі факти поле-сезону:
      `cec`, `organic_matter`, `weather_limiting` (True/False/None),
      `establishment_risk_defensible` (True/False/None).
    `вже_враховано` — механізми, які базовий рядок уже вмістив
      (`included_mechanisms` рядка книги або клітинки ґрунт×клімат).

    Віддає межі скоригованої норми й ПОВНИЙ журнал: що застосовано, що
    ні, і чому саме. Відмова тут завжди названа.
    """
    журнал = []
    застосовано = []
    механізми_бази = {str(м).upper() for м in (вже_враховано or ())}
    ґрунт_у_базі = "SOIL" in механізми_бази
    встановлення_у_базі = "ESTABLISHMENT" in механізми_бази

    def запис(ід, стан, чому, коеф=None):
        журнал.append({"adjustment_id": ід, "state": стан, "why": чому,
                       "factor_range": коеф})

    # ── G7 / G8 · один механізм, взаємовиключні ──────────────────────
    if код_культури == КУКУРУДЗА:
        g7 = _поправка("G7")
        g8 = _поправка("G8")
        єко = умови.get("cec")
        ом = умови.get("organic_matter")
        погода_обмежує = умови.get("weather_limiting")
        g7_тригер = єко is not None and float(єко) < 10.0
        g8_тригер = ом is not None and float(ом) > 4.0
        if ґрунт_у_базі:
            for ід in ("G7", "G8"):
                запис(ід, "NOT_APPLIED",
                      "базовий рядок уже містить ґрунтовий механізм "
                      "(SOIL), а поверх готової ґрунтової бази ці "
                      "поправки не кладуться — рішення D07, перевірка "
                      "Q06")
        elif g7_тригер and g8_тригер:
            # Суперечливі тригери одного механізму. Книга дозволяє лише
            # одну поправку, і вигадувати перевагу тут не можна.
            for ід in ("G7", "G8"):
                запис(ід, "NOT_APPLIED",
                      "тригери G7 і G8 спрацювали одночасно, а це ОДИН "
                      "механізм SOIL_RESOURCE: D07 дозволяє лише одну "
                      "поправку й забороняє подвоєння, тому жодна не "
                      "застосовується без окремої підстави")
        elif g7_тригер:
            застосовано.append(("G7", float(g7["factor_from"]),
                                float(g7["factor_to"])))
            запис("G7", "APPLIED",
                  "ЄКО %.3g < 10 на піску/супіску: база норми "
                  "коригується" % float(єко),
                  [g7["factor_from"], g7["factor_to"]])
            запис("G8", "NOT_APPLIED",
                  "G7 уже застосовано; це той самий механізм "
                  "SOIL_RESOURCE, і разом вони не беруться")
        elif g8_тригер:
            if погода_обмежує is True:
                запис("G8", "NOT_APPLIED",
                      "органіка >4 %, але погода ОБМЕЖУЄ: за погодного "
                      "обмеження надбавка не застосовується — перевірка "
                      "Q05")
            elif погода_обмежує is None:
                запис("G8", "NOT_APPLIED",
                      "органіка >4 %, але погодні умови НЕВІДОМІ: "
                      "невідоме не дає надбавки — перевірка Q12")
            else:
                застосовано.append(("G8", float(g8["factor_from"]),
                                    float(g8["factor_to"])))
                запис("G8", "APPLIED",
                      "органіка %.3g %% > 4 за непригнічувальної погоди"
                      % float(ом), [g8["factor_from"], g8["factor_to"]])
            запис("G7", "NOT_APPLIED",
                  "тригер G7 не встановлено (ЄКО не < 10 або невідома)")
        else:
            for ід, чому in (
                    ("G7", "тригер не встановлено: ЄКО не < 10 або її "
                           "не виміряно"),
                    ("G8", "тригер не встановлено: органіка не > 4 % або "
                           "її не виміряно")):
                запис(ід, "NOT_APPLIED", чому)

    # ── G9 · рівно один раз, лише ріпак ──────────────────────────────
    if код_культури == РІПАК:
        g9 = _поправка("G9")
        ризик = умови.get("establishment_risk_defensible")
        if встановлення_у_базі:
            запис("G9", "NOT_APPLIED",
                  "базовий рядок уже містить механізм ESTABLISHMENT: "
                  "G9 не кладеться поверх уже врахованої компенсації — "
                  "рішення D08, перевірка Q08")
        elif ризик is True:
            застосовано.append(("G9", float(g9["factor_from"]),
                                float(g9["factor_to"])))
            запис("G9", "APPLIED",
                  "обґрунтований ризик неповних сходів, і компенсації "
                  "в базі ще немає", [g9["factor_from"], g9["factor_to"]])
        else:
            запис("G9", "NOT_APPLIED",
                  "ризик неповних сходів не встановлено як обґрунтований; "
                  "поправки без тригера не застосовуємо")

    # ── G12 · СИГНАЛ РИЗИКУ, не число ────────────────────────────────
    if код_культури == РІПАК:
        запис("G12", "RISK_SIGNAL_ONLY",
              "G12 — сигнал ризику скупчення в рядку НИЗЬКОЇ "
              "доказовості. Він не прогнозує ні загибелі, ні відсотка "
              "втрат і норму не змінює")

    # ── РЕЗУЛЬТАТ ────────────────────────────────────────────────────
    якщо = {
        "base_rate": база,
        "applied": [{"adjustment_id": і, "factor_from": a,
                     "factor_to": b} for і, a, b in застосовано],
        "log": журнал,
        "mechanisms_already_in_the_base": sorted(механізми_бази),
        "soil_resource_adjustments_are_mutually_exclusive": True,
        "no_adjustment_is_applied_on_an_already_adjusted_base": True,
        "a_percent_of_seed_rate_is_not_a_percent_of_yield": True,
        "this_block_creates_no_delta_y_and_no_money": True,
    }
    if база is None or not застосовано:
        return dict(якщо, adjusted_from=None, adjusted_to=None,
                    adjusted_equals_base=bool(база is not None))
    низ = верх = float(база)
    for _, a, b in застосовано:
        низ *= (1.0 + min(a, b))
        верх *= (1.0 + max(a, b))
    return dict(якщо, adjusted_from=низ, adjusted_to=верх,
                adjusted_equals_base=False)


def маршрут_качана(задокументований):
    """`UNKNOWN → GENERIC` · GN01/D03 і перевірки Q09–Q11.

    Тип качана не вгадується ні з назви гібрида, ні з ФАО, і двох
    вигаданих сценаріїв FIXED/FLEX тут не буває.
    """
    т = (задокументований or "").strip().upper()
    if т in ("FIXED", "FLEX"):
        return {"ear_type": т, "route": т,
                "documented": True,
                "no_morphotype_was_guessed": True}
    return {"ear_type": "UNKNOWN", "route": "GENERIC",
            "documented": False,
            "no_morphotype_was_guessed": True,
            "why": "тип качана не задокументований: маршрут GENERIC без "
                   "вгадування FIXED/FLEX і без двох паралельних "
                   "сценаріїв (GN01, рішення D03)"}
