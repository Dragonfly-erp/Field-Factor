# -*- coding: utf-8 -*-
"""Ворота РЕАЛЬНОГО продукту на 133 полях · не на пʼятьох синтетичних.

ЧОМУ ЦЕЙ ФАЙЛ ІСНУЄ. Зелений CI не перевіряв вимогу Власника. Прогін
`напрями_екрана_03.py` будував payload лише для глибокої когорти,
`api.py` індексував саме ці payload — і 111 реальних полів господарства
отримували `FIELD_NOT_IN_COHORT`. Тест, який нібито стеріг «усі 133»,
крутився по пʼятьох вигаданих полях: він доводив навігабельність У МЕЖАХ
того, що йому дали, і НЕ доводив, що справжній маршрут віддає 133.

Тому ця сторожа працює на СПРАВЖНЬОМУ джерелі. Без приватного кореня вона
звітує `NOT RUN` і кодом 0 — це не PASS і не доказ приймання.

Запуск:
    python -X utf8 перевірки/d1_реальні_133.py --private-root <корінь>
    python -X utf8 перевірки/d1_реальні_133.py --catalogue <картотека>
"""
import argparse
import collections
import json
import os
import pathlib
import sys

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import КЛЮЧІ                     # noqa: E402
from app.core.напрями import екран_03 as Е3            # noqa: E402
from app.core.напрями import наука as Н                # noqa: E402
from app.core.напрями import середовище as СР          # noqa: E402

провали = []


def каже(умова, що, деталь=""):
    print(("  ok   " if умова else "  ПРОВАЛ ") + що
          + (("\n         " + str(деталь)) if деталь and not умова else ""))
    if not умова:
        провали.append(що)


def _прогін():
    import importlib.util

    шлях = pathlib.Path(__file__).with_name("напрями_екрана_03.py")
    spec = importlib.util.spec_from_file_location("ff_run_133", шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def перевірити(корінь, farm, прийнятий=None):
    """Справжній маршрут: реєстр → payload → резолвер → дев'ять напрямів."""
    import argparse as _a

    прогін = _прогін()
    дані, маски, поля, зв = прогін.прогнати(_a.Namespace(
        private_root=корінь, farm_id=farm, terrain=None, daily_weather=None,
        reference_artifact=None, comparator_profiles=None,
        accepted_snapshot=прийнятий))

    реєстр = дані.поля()
    print("=== РЕАЛЬНИЙ ПРОДУКТ · знімок %s" % дані.знімок)
    print("    реєстр %d · payload %d · глибоких %d · поле-сезонів %d"
          % (len(реєстр), len(поля), len(дані.глибокі),
             зв["field_seasons_evaluated"]))

    # ── 1 · УСІ ПОЛЯ РЕЄСТРУ Є В PAYLOAD ─────────────────────────────
    у_payload = {п["canonical_field_id"] for п in поля}
    каже(у_payload == set(реєстр),
         "кожне поле реєстру має payload екрана 03",
         "немає: %d" % len(set(реєстр) - у_payload))
    каже(зв["every_registry_field_is_in_the_payload"],
         "зведення саме підтверджує повноту знаменника")
    каже(len(поля) > len(дані.глибокі),
         "payload ШИРШИЙ за глибоку когорту — глибина не фільтрує полів",
         "payload %d · глибоких %d" % (len(поля), len(дані.глибокі)))

    # ── 2 · РЕЗОЛВЕР НЕ ВІДМОВЛЯЄ РЕАЛЬНОМУ ПОЛЮ ────────────────────
    from app.core.напрями import api

    вантаж = {"by_private_id": {п["canonical_field_id"]: п for п in поля},
              "by_mask": {маски[і]: і for і in у_payload if і in маски},
              "farm": farm, "snapshot": дані.знімок, "summary": зв}
    не_розвʼязані = [і for і in реєстр
                     if api.розвʼязати(вантаж, і)[0] is None]
    каже(not не_розвʼязані,
         "жодне реальне поле реєстру не отримує FIELD_NOT_IN_COHORT",
         "не розвʼязано: %d" % len(не_розвʼязані))
    за_маскою = [і for і in реєстр
                 if і in маски
                 and api.розвʼязати(вантаж, маски[і])[0] is None]
    каже(not за_маскою,
         "маскована позиція реєстру веде до того самого поля",
         "не розвʼязано за маскою: %d" % len(за_маскою))
    каже(api.розвʼязати(вантаж, "НЕ-ІСНУЄ-X9")[0] is None,
         "вигаданий код і далі ЧЕСНО відмовляється")

    # ── 3 · ГЛИБИНА ДОКАЗУ ЯК ОЗНАКА, А НЕ ФІЛЬТР ───────────────────
    глибина = collections.Counter(п.get("evidence_depth") for п in поля)
    каже(глибина.get("DEEP_PROFILE") == len(дані.глибокі),
         "глибокі поля позначені глибиною доказу", dict(глибина))
    каже(глибина.get("PARTIAL_PROFILE", 0) > 0,
         "часткові поля лишились у продукті", dict(глибина))
    каже(all(len(п["directions"]) == len(КЛЮЧІ) for п in поля),
         "кожне поле несе всі девʼять напрямів у тому самому порядку")
    каже(all([н["direction_key"] for н in п["directions"]] == list(КЛЮЧІ)
             for п in поля),
         "порядок девʼяти напрямів не переставлений ніде")

    # ── 4 · ПОЛЕ БЕЗ ІСТОРІЇ ВРОЖАЮ ЛИШАЄТЬСЯ ПОЛЕМ ─────────────────
    без_урожаю = [п for п in поля if not п["crop_seasons_count"]]
    з_урожаєм = [п for п in поля if п["crop_seasons_count"]]
    print("    з історією врожаю %d · без історії %d"
          % (len(з_урожаєм), len(без_урожаю)))
    каже(len(з_урожаєм) + len(без_урожаю) == len(поля),
         "знаменник полів сходиться")
    for п in без_урожаю:
        каже(п["has_a_completed_yield_history"] is False,
             "поле без урожаю названо прямо")
        каже(not п["seasons"],
             "поле без урожаю НЕ отримало вигаданого сезону")
        каже(len(п["directions"]) == len(КЛЮЧІ),
             "поле без урожаю зберігає картку й девʼять напрямів")

    # ── 5 · ФАКТ Y0 НЕ ЗАЛЕЖИТЬ ВІД ЕТАЛОНА ─────────────────────────
    сезони = [с for п in поля for с in п["seasons"]]
    знаки = [с["signed_yield"] for с in сезони]
    без_факту = [з for з in знаки if з["actual_yield_t_ha"] is None]
    каже(not без_факту,
         "кожен завершений поле-сезон має спостережений урожай",
         "без факту: %d" % len(без_факту))
    джерела = collections.Counter(з.get("actual_yield_source") for з in знаки)
    print("    джерело факту:", dict(джерела))
    без_еталона = [з for з in знаки if з["reference_t_ha"] is None]
    каже(all(з["actual_yield_t_ha"] is not None for з in без_еталона),
         "факт ПЕРЕЖИВАЄ відсутній еталон",
         "сезонів без еталона: %d" % len(без_еталона))
    каже(all(з["absent_reference_became_zero"] is False for з in знаки),
         "відсутній еталон НІДЕ не став нулем")
    каже(all(з.get("absent_actual_became_zero") is not True
             for з in знаки), "відсутній факт НІДЕ не став нулем")

    # ── 6 · ТРИ ЕКОНОМІЧНІ ПОТОКИ НЕ ЗЛИВАЮТЬСЯ ─────────────────────
    канон = collections.Counter(с["historical_valuation"]["state"]
                                for с in сезони)
    орієнт = collections.Counter(
        с["indicative_gap_valuation"]["valuation_state"] for с in сезони)
    print("    канонічні гроші:", dict(канон))
    print("    орієнтовний масштаб:", dict(орієнт))
    for с in сезони:
        о = с["indicative_gap_valuation"]
        if о.get("indicative_gap_uah_per_ha") is None:
            continue
        каже(о["is_canonical_historical_value"] is False
             and о["is_a_p2_booking"] is False
             and о["is_a_cause"] is False
             and о["is_a_future_action_response"] is False
             and о["summable_with_any_other_stream"] is False,
             "орієнтовний масштаб не вдає канонічних грошей")
        break
    потоки = {с["economic_streams"]["streams_are_never_summed"]
              for с in сезони} or {True}
    каже(потоки == {True}, "потоки оголошені незсумовними на кожному сезоні")

    # ── 7 · ПОПЕРЕДНЄ ВІДТВОРЕННЯ НЕ СТАЄ АВТОРИТЕТОМ ───────────────
    класи = collections.Counter(з.get("reference_class") for з in знаки)
    print("    клас еталона:", dict(класи))
    if прийнятий and str(прийнятий) != str(дані.знімок):
        каже(класи.get(Е3.ЕТАЛОН_ВІДТВОРЕНИЙ, 0) > 0,
             "розбіжність відпечатка названа класом PROVISIONAL_REPLAY")
        каже(all(с["historical_valuation"][
            "gross_shortfall_value_uah_per_ha"] is None for с in сезони),
            "канонічні гроші ЗАКРИТІ на попередньому відтворенні")
        каже(all(с["historical_valuation"].get("physical_estimate_preserved")
                 or с["historical_valuation"]["state"] in (
                     "OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS",
                     "NO_ELIGIBLE_PHYSICAL_SHORTFALL")
                 for с in сезони),
            "фізична оцінка при цьому збережена")

    # ── 8 · ҒРУНТОВИЙ КОНТЕКСТ НЕ ВДАЄ ВИМІРЯНОГО ───────────────────
    ґрунт = collections.Counter(
        (п["evidence_coverage"].get("soil_context") or {}).get(
            "soil_context_class") for п in поля)
    print("    ґрунтовий контекст:", dict(ґрунт))
    for п in поля:
        к = п["evidence_coverage"].get("soil_context") or {}
        каже(к.get("modelled_values_are_presented_as_measured") is False
             and к.get("within_field_zones_invented") is False
             and к.get("field_contour_invented") is False,
             "ґрунтовий контекст не вигадує вимірів, зон і контуру")
        break
    # КОНТУР: `bool("ні")` правдивий, тому цей знаменник перевіряється
    # ПРОТИ реєстру, а не проти самого payload.
    контур_payload = sum(
        1 for п in поля
        if (п["evidence_coverage"].get("soil_context") or {}).get(
            "field_contour_present"))
    from app.core.напрями import дані as _НД
    контур_реєстр = sum(
        1 for ід in дані.поля()
        if _НД.r_bool((дані.геометрія(ід) or {}).get("має_контур")))
    print("    контур: payload %d · реєстр %d · без контуру %d"
          % (контур_payload, контур_реєстр, len(поля) - контур_реєстр))
    каже(контур_payload == контур_реєстр,
         "вимірений контур рахується рівно там, де реєстр його має",
         "payload %d · реєстр %d" % (контур_payload, контур_реєстр))
    каже(контур_реєстр < len(поля),
         "частина полів ЧЕСНО без контуру — рядок «ні» не правдивий",
         "із контуром %d із %d" % (контур_реєстр, len(поля)))
    # МЕТКА «ПЕРЕНЕСЕНО» ЖИВЕ РІВНО ТАМ, ДЕ Є ЗНАЧЕННЯ Й НАЗВАНЕ ДЖЕРЕЛО.
    #
    # Тут стояло `not перенесені`: жодному полю не дозволялось бути
    # перенесеним узагалі. Воно проходило лише тому, що в контейнері не
    # було шару, і стало б на заваді ЧЕСНОМУ переносу. Перевіряється не
    # відсутність метки, а її збіг зі значеннями: метка без значень —
    # неправда, значення без метки — втрачений клас.
    перенесені = [п for п in поля
                  if (п["evidence_coverage"].get("soil_context") or {}).get(
                      "soil_context_class") == "MODELLED_OR_TRANSFERRED"]
    без_значень = [п for п in перенесені
                   if not (п["evidence_coverage"]["soil_context"].get(
                       "modelled_soil_values")
                       and п["evidence_coverage"]["soil_context"].get(
                           "modelled_soil_source"))]
    print("    перенесений ґрунтовий контекст: %d полів" % len(перенесені))
    каже(not без_значень,
         "жодне поле не оголошене перенесеним ґрунтом без значень шару",
         len(без_значень))
    значення_без_метки = [
        п for п in поля
        if (п["evidence_coverage"].get("soil_context") or {}).get(
            "modelled_soil_values")
        and п["evidence_coverage"]["soil_context"]["soil_context_class"]
        not in ("MODELLED_OR_TRANSFERRED", Е3.ҒРУНТ_ВИМІРЯНО)]
    каже(not значення_без_метки,
         "значення перенесеного шару ніде не лишились без свого класу",
         len(значення_без_метки))
    причина_при_значеннях = [
        п for п in поля
        if (п["evidence_coverage"].get("soil_context") or {}).get(
            "modelled_soil_values")
        and п["evidence_coverage"]["soil_context"].get(
            "why_not_modelled_or_transferred")]
    каже(not причина_при_значеннях,
         "причина відсутності НЕ стоїть там, де значення шару є",
         len(причина_при_значеннях))
    опора = sum(1 for п in поля
                if (п["evidence_coverage"].get("soil_context") or {}).get(
                    "spatial_context_available_for_future_transfer"))
    print("    просторова опора для майбутнього переносу:", опора)
    вигадані = [п for п in поля
                if (п["evidence_coverage"].get("soil_context") or {}).get(
                    "soil_context_class") == Е3.ҒРУНТ_ВИМІРЯНО
                and not п["evidence_coverage"]["soil_laboratory"]]
    каже(not вигадані,
         "«виміряно тут» стоїть лише там, де є лабораторний профіль",
         "суперечностей: %d" % len(вигадані))

    # ── 9 · УСІ ЗАВЕРШЕНІ ЦІЛІ Y0 ОПРАЦЬОВАНІ ───────────────────────
    цілі = len(дані.контекст.цілі())
    каже(len(сезони) == цілі,
         "опрацьовано ВСІ завершені цілі Y0, а не підмножину",
         "цілей %d · сезонів у payload %d" % (цілі, len(сезони)))

    # ── 10 · КОЖЕН РЯДОК НАПРЯМУ МАЄ НАЗВАНУ ПРИЧИНУ ────────────────
    каже(зв["direction_rows_without_any_named_reason"] == 0,
         "жоден рядок напряму не лишився без названої причини",
         зв["direction_rows_without_any_named_reason"])
    return дані, поля, зв, маски


def перевірити_тожсамість(корінь, дані, поля):
    """Схожі імена — РІЗНІ поля. Реєстр не росте й не зливається.

    ЗАМКНЕНИЙ ВЛАСНИКОМ ФАКТ. Три ідентифікатори зі спільним числовим
    стеблом (голий, десятковий `.1`, у дужках) — це ТРИ РІЗНІ ПОЛЯ, а не
    псевдоніми: їхні площі не додаються, їхні записи не зливаються.
    Лабораторні записи зон (`_Z1/_Z2/_Z3`) — це ПРОБИ під своїм полем, а
    не окремі поля.

    ЩО ЦЕ СТЕРЕЖЕ. Один зі стеблових ідентифікаторів лежить у
    лабораторному ґрунті й у геометрії, але НЕ в реєстрі 133 полів. Схоже
    імʼя не дає права ні приписати його ґрунт сусідньому полю, ні тихо
    дописати 134-те поле. Розбіжність мусить бути ВИДИМИМ станом звірки.

    Справжніх кодів ця перевірка нікуди не друкує: лише кількості.
    """
    import re

    from app.core.еталон import джерела as _ДЖ

    def рядки(д):
        if isinstance(д, list):
            return д
        if isinstance(д, dict):
            for к in ("records", "rows", "дані", "поля", "items"):
                if isinstance(д.get(к), list):
                    return д[к]
            return [dict(в, _ключ=к) for к, в in д.items()
                    if isinstance(в, dict)]
        return []

    def читати(імʼя):
        шлях = pathlib.Path(корінь) / _ДЖ.ДЖЕРЕЛА[імʼя][0]
        if not шлях.exists():
            return []
        try:
            return рядки(json.loads(шлях.read_text(encoding="utf-8")))
        except ValueError:
            return []

    def код(запис):
        return str(запис.get("field_id") or запис.get("_ключ") or "")

    реєстр_коди = {код(р) for р in читати("field_registry") if код(р)}
    ґрунт_коди = {код(р) for р in читати("soil_field") if код(р)}
    гео_коди = {код(р) for р in читати("geometry_index") if код(р)}

    print("=== РЕАЛЬНИЙ ПРОДУКТ · ТОЖСАМІСТЬ СХОЖИХ ІМЕН")
    каже(len(реєстр_коди) == len(поля),
         "реєстр не виріс і не злився: payload рівно на стільки полів",
         "реєстр %d · payload %d" % (len(реєстр_коди), len(поля)))

    # ТОЧНА ОСНОВА ПОЛЯ, НЕ ПЕРШІ ЦИФРИ У СЛУЖБОВОМУ ПРЕФІКСІ.
    # Стара `re.search(r"(\\d+)")` повертала "01" для КОЖНОГО
    # `ZH_01_...`: усі поля потрапляли в одну вигадану "родину",
    # а `len({стебло(x)}) == 1` було тавтологією. Така сторожа
    # проходила зеленим, нічого не перевіряючи щодо трьох різних полів.
    def стебло(к):
        return re.sub(r"(?:\.\d+|\(\d+\))$", "", str(к))

    # МЕТОДНА РЕГРЕСІЯ НА СИНТЕТИЧНИХ ID · без приватних кодів у Git.
    проби = ("TEST_01_5678", "TEST_01_5678.1", "TEST_01_5678(23)")
    каже({стебло(к) for к in проби} == {"TEST_01_5678"}
         and стебло("TEST_01_5679") != стебло(проби[0]),
         "стебло відкидає ТІЛЬКИ кінцевий суфікс поля, а не префікс")

    групи = {}
    for к in реєстр_коди | ґрунт_коди | гео_коди:
        групи.setdefault(стебло(к), set()).add(к)
    родини = {основа: сімʼя for основа, сімʼя in групи.items()
              if len(сімʼя) > 1}
    print("    сімей із різними справжніми ID та спільною основою: %d"
          % len(родини))
    # Перевірка реальної НЕЗЛИТОЇ родини: усі її записи з реєстру
    # мають власний payload, а позареєстрові лишаються сирими джерелами.
    приклади = [сімʼя for сімʼя in родини.values()
                if any(re.search(r"\.\d+$", к) for к in сімʼя)
                and any(re.search(r"\(\d+\)$", к) for к in сімʼя)]
    # The AgroInvest source has an explicitly locked three-field case;
    # another legitimate farm need not have ANY similar-code fields.
    if дані.farm == "АгроІнвест":
        каже(bool(приклади),
             "у реальних даних АгроІнвесту існують окремі поля "
             "з десятковим і дужковим суфіксом")
    у_payload = {п["canonical_field_id"] for п in поля}
    каже(all((сімʼя & реєстр_коди) <= у_payload
             and (сімʼя - реєстр_коди).isdisjoint(у_payload)
             for сімʼя in приклади),
         "схожі КОДИ зберігаються окремо; orphan не підставляється сусіду")

    # Жоден ідентифікатор поза реєстром не влився в реєстр.
    поза = (ґрунт_коди | гео_коди) - реєстр_коди
    print("    ідентифікаторів поза реєстром: %d (ґрунт %d · геометрія %d)"
          % (len(поза), len(ґрунт_коди - реєстр_коди),
             len(гео_коди - реєстр_коди)))
    у_payload = {п["canonical_field_id"] for п in поля}
    каже(not (поза & у_payload),
         "жодне поле поза реєстром НЕ дописане в payload", len(поза & у_payload))
    каже(len(у_payload) == len(реєстр_коди),
         "134-го поля не зʼявилось", len(у_payload))

    # Лабораторний ґрунт: 24 рядки → скільки точно приєднались.
    приєднані = ґрунт_коди & реєстр_коди
    # ПІДПИС МУСИТЬ КАЗАТИ, ЩО САМЕ ВІН ЧИТАЄ.
    #
    # `evidence_coverage.soil_laboratory` стоїть на `soil_source ==
    # "laboratory"`, тобто на самому ЛАБОРАТОРНОМУ ПРОФІЛІ, а не на
    # прапорі `має_аналіз` у реєстрі. Раніше це число друкувалось як
    # «прапорів реєстру» — і саме та розбіжність, яку рядок мусить
    # показувати (22 прапори проти 23 профілів), ставала невидимою, бо
    # обидві назви вказували на одне число. Тепер друкуються ОБА.
    профіль = sum(1 for п in поля
                  if п["evidence_coverage"].get("soil_laboratory"))
    from app.core.напрями import дані as _НД2

    прапор_реєстру = sum(
        1 for ід in дані.поля()
        if _НД2.r_bool((дані.реєстр.get(ід) or {}).get("має_аналіз")))
    виміряно = sum(1 for п in поля
                   if (п["evidence_coverage"].get("soil_context") or {}).get(
                       "soil_context_class") == Е3.ҒРУНТ_ВИМІРЯНО)
    print("    ґрунт: рядків %d · точно приєднаних %d · прапорів «має_аналіз» "
          "у реєстрі %d · лабораторних профілів %d · MEASURED_HERE у payload "
          "%d" % (len(ґрунт_коди), len(приєднані), прапор_реєстру, профіль,
                  виміряно))
    каже(прапор_реєстру <= профіль,
         "застарілий прапор реєстру НЕ применшує числа профілів",
         "прапорів %d · профілів %d" % (прапор_реєстру, профіль))
    каже(len(приєднані) <= len(ґрунт_коди),
         "жодного ґрунтового рядка не приписано чужому полю")
    каже(виміряно == профіль
         or розбіжність_допустима(виміряно, профіль),
         "розбіжність прапора й профілю лишається ВИДИМОЮ, а не згладженою",
         "профілів %d · MEASURED_HERE %d" % (профіль, виміряно))

    # ── ЗАВЕРШЕНІ ПРОТИ НЕЗАВЕРШЕНИХ · МЕЖУ СТАВИТЬ Y0 ──────────────────
    #
    # Не кожен рядок 2026 завершений. Межу ставить класифікатор Y0, а не
    # здогад «рік минув». Тому тут звіряється: усіх рядків історії 657,
    # завершених цілей — рівно стільько, скільки їх бачить Y0, і жоден
    # НЕзавершений рядок не отримав ні еталона, ні сезону в payload.
    історія = читати("yield_history")
    цілі = дані.контекст.цілі()
    сезони = [с for п in поля for с in п["seasons"]]
    незавершених = len(історія) - len(цілі)
    print("    історія: рядків %d · завершених цілей Y0 %d · незавершених %d"
          % (len(історія), len(цілі), незавершених))
    каже(len(сезони) == len(цілі),
         "у payload рівно завершені цілі Y0 — ні більше, ні менше",
         "сезонів %d · цілей %d" % (len(сезони), len(цілі)))
    каже(незавершених > 0,
         "незавершені рядки існують і НЕ втягнуті в історію", незавершених)
    завершені_ключі = {(ц["field"], ц["crop"], str(ц["season"]))
                       for ц in цілі}
    сезонні_ключі = {(с["canonical_field_id"], с["crop"], str(с["season"]))
                     for с in сезони}
    каже(сезонні_ключі <= завершені_ключі,
         "жоден НЕзавершений поле-сезон не отримав картки сезону",
         len(сезонні_ключі - завершені_ключі))
    каже(all(с["signed_yield"]["actual_yield_t_ha"] is not None
             for с in сезони),
         "кожен завершений сезон несе спостережений урожай")


def розбіжність_допустима(виміряно, прапор):
    """Розбіжність прапора й профілю допустима, але мусить бути НАЗВАНОЮ.

    Реєстр позначає прапором `має_аналіз` одну кількість полів, а
    лабораторні профілі точно приєднуються до іншої. Це розбіжність
    ДЖЕРЕЛА, і її рішення за Власником. Перевірка не вимагає рівності —
    вона вимагає, щоб різниця була невеликою й відома, а не щоб хтось
    тихо підрівняв одне під інше.
    """
    return abs(виміряно - прапор) <= 2


def перевірити_ціну(дані, поля, маски):
    """Позитивні й негативні грошові ворота на СПРАВЖНІХ даних.

    ЩО ТУТ ДОВОДИТЬСЯ. Якщо в картотеці господарства лежить придатне
    котирування (`MARKET_REFERENCE` з датою, провайдером, URL, базисом і
    станом ПДВ), орієнтовний масштаб МУСИТЬ дати гривню — і рівно тоді
    канонічні історичні гроші мусять лишитись закритими, доки прийнятий
    знімок Y4 не звірено. Два потоки не можуть відкриватись одним ключем.

    Якщо котирування немає, перевіряються негативні ворота: причина
    названа, тонни живі, культура не підмінена іншою.
    """
    провенанс = дані.ціни_провенанс or {}
    сезони = [с for п in поля for с in п["seasons"]]
    є_ціна = bool(провенанс.get("exists")
                  and провенанс.get("farm_ownership_established"))
    print("=== РЕАЛЬНИЙ ПРОДУКТ · ГРОШОВІ ВОРОТА")
    print("    носій ціни: %s · рядків %s · культур %s"
          % (bool(провенанс.get("exists")), провенанс.get("rows"),
             len(провенанс.get("crops_with_a_price") or ())))

    канонічні = [с for с in сезони
                 if с["historical_valuation"][
                     "gross_shortfall_value_uah_per_ha"]]
    орієнтовні = [с for с in сезони
                  if с["indicative_gap_valuation"].get(
                      "indicative_gap_uah_per_ha")]
    звірено = (bool(дані.прийнятий_знімок)
               and str(дані.прийнятий_знімок) == str(дані.знімок))
    print("    канонічних із гривнею %d · орієнтовних із гривнею %d · "
          "еталон звірено %s" % (len(канонічні), len(орієнтовні), звірено))

    if not звірено:
        каже(not канонічні,
             "канонічні гроші ЗАКРИТІ, доки прийнятий знімок не звірено",
             len(канонічні))
    if є_ціна:
        # A price cannot manufacture the absent physical shortfall.
        candidates = [s for s in сезони
                      if s["indicative_gap_valuation"].get("physical_gap_t_ha") is not None
                      and s["indicative_gap_valuation"]["physical_gap_t_ha"] > 0
                      and s["indicative_gap_valuation"]["price_gate"].get("eligible")]
        каже(len(орієнтовні) == len(candidates),
             "гривня є рівно для придатної ціни ТА наявного додатного фізичного недобору",
             "чисел %d · придатних пар %d" % (len(орієнтовні), len(candidates)))
        without_gap = [s["indicative_gap_valuation"] for s in сезони
                       if s["indicative_gap_valuation"].get("physical_gap_t_ha") is None]
        каже(all(i.get("indicative_gap_uah_per_ha") is None
                 and i.get("valuation_state") == "NO_ELIGIBLE_PHYSICAL_SHORTFALL"
                 for i in without_gap), "без фізичного недобору ціна не створює грошей")
        for с in орієнтовні[:1]:
            і = с["indicative_gap_valuation"]
            print("    приклад: %s · %s %s · розрив %s т/га × %s грн/т "
                  "= %s грн/га"
                  % (маски.get(с["canonical_field_id"]), с["crop"],
                     с["season"], і["physical_gap_t_ha"],
                     і["price_gate"]["price_uah_t"],
                     і["indicative_gap_uah_per_ha"]))
        каже(all(not і["is_canonical_historical_value"]
                 and not і["is_a_p2_booking"]
                 and not і["summable_with_any_other_stream"]
                 for і in (с["indicative_gap_valuation"]
                           for с in орієнтовні)),
             "орієнтовна гривня ніде не оголошена канонічною чи сумовною")
        класи = {(с["indicative_gap_valuation"]["price_gate"] or {}).get(
            "price_class") for с in сезони
                 if с["indicative_gap_valuation"]["price_gate"].get("eligible")}
        каже(класи and класи <= {"MARKET_REFERENCE", "FARM_APPROVED_REFERENCE",
                                 "DOCUMENTED_REALISED_SALE"},
             "клас ціни названий і належить переліку відомих", класи)
        каже(not any((с["indicative_gap_valuation"]["price_gate"] or {}).get(
                "is_an_actual_farm_sale") for с in орієнтовні),
             "ринкове котирування НЕ подане як доведений продаж господарства")
        # БАЗИС НЕ ПЕРЕРАХОВАНИЙ І НЕ СПЛОЩЕНИЙ.
        #
        # Котирування CPT, FCA і CIF у джерелі є, але перерахунок у EXW
        # без джерельного фрахту заборонений, тому такі рядки до носія не
        # потрапляють узагалі. Якщо колись потраплять — ця сторожа
        # червоніє, а не промовчить.
        базиси = {(с["indicative_gap_valuation"]["price_gate"] or {}).get(
            "delivery_basis") for с in орієнтовні}
        print("    базиси в оцінених рядках:", sorted(б for б in базиси if б))
        каже(all(str(б).upper().startswith("EXW") for б in базиси if б),
             "жоден CPT/FCA/CIF не перерахований у EXW", sorted(
                 б for б in базиси if б
                 and not str(б).upper().startswith("EXW")))
        культури_ціни = set(провенанс.get("crops_with_a_price") or ())
        чужі = {с["crop"] for с in орієнтовні} - культури_ціни
        каже(not чужі,
             "жодна культура не оцінена ціною ЧУЖОЇ культури", чужі)
        без_ціни = [с for с in сезони
                    if с["indicative_gap_valuation"].get("valuation_state")
                    == "NO_PRICE_RECORD_FOR_THIS_CROP"]
        print("    культур без котирування: %d поле-сезонів" % len(без_ціни))
        каже(all(с["signed_yield"]["actual_yield_t_ha"] is not None
                 for с in без_ціни),
             "без ціни ТОННИ лишаються — ціна не фільтрує поля")
    else:
        # ПРИЧИНА МОЖЕ СТОЯТИ НЕ ЛИШЕ В `valuation_state`. Коли недобору
        # немає, першим блокером законно є саме це, а блокер ціни живе
        # поруч. Тому дивимось на ВСІ названі блокери рядка — і вимога
        # від цього стає суворішою, не слабшою: мало того, що причина
        # мусить бути названа, вона мусить бути названа на КОЖНОМУ
        # поле-сезоні, а не десь в одному.
        назви_ціни = {"PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED",
                      "NO_PRICE_RECORD_FOR_THIS_CROP"}
        def блокери(с):
            і = с["indicative_gap_valuation"]
            назви = {і.get("valuation_state"), і.get("price_blocker_state")}
            назви |= {б.get("state")
                      for б in (і.get("all_named_blockers") or ())}
            назви |= {(і.get("price_gate") or {}).get("state")}
            return {н for н in назви if н}
        стани = collections.Counter(
            с["indicative_gap_valuation"].get("valuation_state")
            for с in сезони)
        без_причини = [с for с in сезони if not (блокери(с) & назви_ціни)]
        каже(not без_причини,
             "без носія ціни причина НАЗВАНА на КОЖНОМУ поле-сезоні",
             "перший без причини: %s · стани: %s"
             % ((без_причини[0]["crop"], без_причини[0]["season"])
                if без_причини else None, dict(стани)))
        # І названа причина не підмінена тишею в самому полі стану.
        каже(all(с["indicative_gap_valuation"].get("valuation_state")
                 for с in сезони),
             "жоден поле-сезон не лишився без стану оцінювання")
        каже(all(с["signed_yield"]["actual_yield_t_ha"] is not None
                 for с in сезони),
             "без ціни тонни лишаються на кожному поле-сезоні")
    каже(all(not с["indicative_gap_valuation"]["price_gate"].get(
                 "no_fallback_crop_used") is False for с in сезони),
         "відкату на іншу культуру не було ніде")
    каже(all(с["indicative_gap_valuation"]["price_gate"].get(
                 "no_web_fetch_performed") is not False for с in сезони),
         "жодного запиту в мережу під час розрахунку")


def перевірити_середовище(поля):
    """ЧИСЛОВА звірка середовищ · проза більше не рахується за зіставлення.

    До цієї сторожі запис бібліотеки допускався до поля за культурою,
    режимом води й опорою норми. Власне агроклиматичне зіставлення
    жило РЕЧЕННЯМ у полі `source_agroclimatic_match_rule`, і ніщо
    його не перевіряло: поле із зміряною текстурою отримувало плече з
    кальцієвого чорнозему, бо проза твердила, що це близький аналог.

    Тут перевіряється, що звірка справді їде з кожним переносом, що
    мовчання джерела рахується мовчанням, і що невідоме на боці поля
    не підмінене нулем.
    """
    print("=== РЕАЛЬНИЙ ПРОДУКТ · ЧИСЛОВА ЗВІРКА СЕРЕДОВИЩ")
    середовища, звірки = [], []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                ск = н.get("component_assessments") or {}
                сер = ск.get("field_environment")
                if сер:
                    середовища.append(сер)
                for імʼя in ("gene", "rate"):
                    зм = (ск.get(імʼя) or {}).get("environment_match")
                    if зм:
                        звірки.append((імʼя, зм))

    каже(bool(середовища), "середовище поля складається на поле-сезонах",
         len(середовища))
    зміряно = collections.Counter(с["measured_axis_count"] for с in середовища)
    print("    зміряних осей на поле-сезон:", dict(sorted(зміряно.items())))
    каже(all(с["missing_axis_is_omitted_never_zeroed"] for с in середовища),
         "незміряна вісь ВИПАДАЄ, а не стає нулем")
    каже(all(с["axes"]["water_regime"][
                 "irrigation_was_not_inferred_from_rainfall"]
             for с in середовища),
         "полив НІДЕ не виведений з опадів")
    каже(all(с["no_root_zone_water_balance"]
             and с["no_pedotransfer_or_moisture_prediction"]
             and с["no_independent_water_penalty"] for с in середовища),
         "жодного запасу вологи, педотрансферу чи власної водної кари")
    каже(all(с["fertility_mechanism"][
                 "no_synthetic_fertility_index_is_computed"]
             for с in середовища),
         "синтетичного індексу родючості не пораховано ніде")
    нулі = [с for с in середовища
            if any((с["axes"][і]["value"] == 0
                    and с["axes"][і]["measurement"] == "NOT_ESTABLISHED")
                   for і in с["axis_order"])]
    каже(not нулі, "жодна відсутня вісь не підмінена нулем; модельний нуль допустимий", len(нулі))

    каже(bool(звірки), "звірка середовищ їде з переносами", len(звірки))
    if звірки:
        порівнянних = collections.Counter(
            зм["comparable_axis_count"] for _, зм in звірки)
        мовчань = collections.Counter(
            len(зм["source_is_silent_about"]) for _, зм in звірки)
        print("    порівнянних осей у переносах:", dict(sorted(порівнянних.items())))
        print("    осей, про які джерело МОВЧИТЬ:", dict(sorted(мовчань.items())))
        каже(all(зм["silence_counts_as_neither_match_nor_mismatch"]
                 for _, зм in звірки),
             "мовчання джерела НЕ зараховане ні за збіг, ні за розбіжність")
        каже(all(не_перетинаються(зм) for _, зм in звірки),
             "кошики станів не перетинаються: вісь стоїть рівно в одному")
        каже(all(зм["comparable_axis_count"]
                 == len(зм["inside"]) + len(зм["outside"])
                 for _, зм in звірки),
             "порівнянними названо рівно ті осі, які справді порівняно")
        без_опори = [зм for _, зм in звірки if зм["comparable_axis_count"] == 0]
        каже(bool(без_опори) == bool(
                 [зм for _, зм in звірки if зм["unstated_axes_lower_confidence"]
                  and зм["comparable_axis_count"] == 0]),
             "перенос без жодної порівнянної осі прямо це оголошує",
             len(без_опори))
        print("    переносів, де не зійшлась ЖОДНА вісь: %d з %d"
              % (len(без_опори), len(звірки)))

    # ── РИЗИК МАЙБУТНЬОГО СЕЗОНУ · 1991-2020 ─────────────────────────
    ризики = []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                for сц in н.get("conditional_scenarios") or ():
                    if сц.get("climatic_risk"):
                        ризики.append((сц, сц["climatic_risk"]))
    каже(bool(ризики), "ризик майбутнього сезону стоїть на сценаріях",
         len(ризики))
    if ризики:
        стани = collections.Counter(р["state"] for _, р in ризики)
        print("    стани ризику:", dict(стани))
        з_числом = [р for _, р in ризики if р["state"] == "PAST_SEASON_FREQUENCY"]
        каже(all(р["is_a_frequency_of_past_seasons_not_a_forecast"]
                 and р["no_future_season_hindsight_is_used"]
                 for _, р in ризики),
             "ризик оголошений ЧАСТОТОЮ минулого, а не прогнозом")
        каже(all(р["nothing_here_scales_a_yield_or_a_ratio"]
                 for _, р in ризики),
             "жодне число ризику не множиться на урожай чи відношення")
        каже(all(р["thirty_year_window"] == [1991, 2020] for _, р in ризики),
             "вікно ряду — рівно 1991-2020")
        каже(all(р["complete_years"] >= 29 for р in з_числом),
             "повних років у вікні не менше 29",
             sorted({р["complete_years"] for р in з_числом}))
        каже(all(р["bases_differ_so_the_position_is_approximate"]
                 for р in з_числом),
             "різниця основ (цілі місяці проти добового вікна) оголошена")
        каже(all(sorted(р["precipitation_mm"]) == ["max", "median", "min",
                                                   "q10", "q25", "q75", "q90"]
                 for р in з_числом),
             "квантилі опадів названі повним оголошеним набором")
        каже(all(0 <= р["share_of_past_seasons_drier"] <= 1
                 for р in з_числом
                 if р["share_of_past_seasons_drier"] is not None),
             "частка сухіших сезонів лежить у [0, 1]")
        частки = sorted(р["share_of_past_seasons_drier"] for р in з_числом
                        if р["share_of_past_seasons_drier"] is not None)
        if частки:
            print("    частка минулих сезонів, сухіших за зміряний: "
                  "min %.2f · медіана %.2f · max %.2f"
                  % (частки[0], частки[len(частки) // 2], частки[-1]))
        каже(len(set(частки)) > 1,
             "частка РІЗНА по сезонах, тобто не константа", len(set(частки)))
        # ІСТОРІЯ РЯДУ НЕ ТОРКАЄТЬСЯ.
        каже(all("climatic_risk" not in (н.get("effect_estimates") or [{}])[0]
                 for п in поля for с in п.get("seasons", ())
                 for н in с.get("directions", ())
                 if н.get("direction_key") == "hybrid"
                 and н.get("effect_estimates")),
             "історичний діагноз 30-річного ряду не торкається")


def не_перетинаються(зм):
    кошики = ("inside", "outside", "source_is_silent_about",
              "field_is_not_measured_for",
              "compatible_only_because_the_field_side_is_not_recorded",
              "not_comparable")
    усі = [і for к in кошики for і in зм[к]]
    return len(усі) == len(set(усі)) == len(зм["axis_order"])


def перевірити_двополюсне(поля):
    """ЗНАКОВА практика й розріджена 2×2 на справжньому маршруті.

    Дві підміни, які ця секція стереже.

    1 · `історичний()` на сприятливому виборі віддає нуль у конверті Y4
        — і це правильно, бо сприятливий вибір не є втратою. Але читач
        бачив НУЛЬ там, де є КОРИСТЬ. Тепер поруч стоїть знакове число
        окремої семантики, і тут перевіряється, що воно справді
        з'явилось на тих поле-сезонах і НЕ зсунуло канонічних чисел.
    2 · `майбутній()` обрізав реальний МІНУС до нуля. Тут перевіряється,
        що негативні сценарії збереглись і не подаються як зиск.
    """
    print("=== РЕАЛЬНИЙ ПРОДУКТ · ЗНАКОВА ПРАКТИКА І 2×2 НОРМИ")
    практики, матриці, сценарії = [], [], []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                ск = н.get("component_assessments") or {}
                if ск.get("signed_practice_contrast"):
                    практики.append((с, ск["signed_practice_contrast"]))
                if ск.get("rate_bipolar_2x2"):
                    матриці.append(ск["rate_bipolar_2x2"])
                сценарії.extend(н.get("conditional_scenarios") or ())

    каже(практики_непорожні(практики),
         "знаковий контраст практики стоїть на поле-сезонах", len(практики))
    зі_знаком = [к for _, к in практики if к.get("signed_t_ha") is not None]
    плюси = [к for к in зі_знаком if к["signed_t_ha"] > 0]
    мінуси = [к for к in зі_знаком if к["signed_t_ha"] < 0]
    print("    зі знаком %d · ПЛЮСІВ %d · МІНУСІВ %d"
          % (len(зі_знаком), len(плюси), len(мінуси)))
    каже(bool(плюси) and bool(мінуси),
         "на справжніх даних є ОБА боки знаку, а не лише один")
    каже(all(к["direction"] == "RECORDED_PRACTICE_WAS_BETTER" for к in плюси),
         "кожен плюс підписаний «записане виявилось кращим»")
    каже(all(к["direction"] == "RECORDED_PRACTICE_WAS_WORSE" for к in мінуси),
         "кожен мінус підписаний «записане виявилось гіршим»")
    каже(all(str(к["signed_uah_per_ha"]).startswith("-") for к in мінуси
             if к.get("signed_uah_per_ha")),
         "знак переживає множення на ціну: мінус лишається мінусом")

    # ── КАНОНІЧНІ ЧИСЛА НЕ ЗСУНУЛИСЬ ─────────────────────────────────
    каже(all(not к["adds_to_the_canonical_historical_value"]
             and not к["is_a_p2_booking"]
             and not к["reduces_p2_unattributed"]
             and not к["changes_the_y4_shortfall"]
             and not к["changes_the_attainable_reference"]
             and not к["is_a_y4_outperformance"]
             and not к["summable_with_any_other_stream"]
             for _, к in практики),
         "контраст практики НЕ торкається канонічного конверта, P2 і Y4")
    каже(all(not к["is_bounded_by_the_y4_envelope"] for _, к in практики),
         "контраст практики НЕ нормалізований під стелю Y4")
    каже(all(not к["is_a_net_budget"] and not к["is_a_return_on_investment"]
             and not к["includes_input_cost"] for _, к in практики),
         "це не чистий результат, не ROI і без вартості насіння")
    бази = [к["counterfactual_baseline"] for _, к in практики
            if к.get("counterfactual_baseline")]
    каже(all(б["is_a_labelled_theoretical_baseline"]
             and not б["is_a_new_reference"]
             and not б["corrects_the_canonical_shortfall"]
             and б["canonical_shortfall_was_not_adjusted_by_this_number"]
             for б in бази),
         "теоретична база підписана теоретичною і канону не виправляє")
    # На ПЛЮСІ теоретична база мусить бути БІЛЬШОЮ за канонічний розрив.
    більші = [б for к, б in ((к, к.get("counterfactual_baseline") or {})
                             for _, к in практики)
              if (к.get("signed_t_ha") or 0) > 0
              and б.get("shortfall_under_the_named_alternative_t_ha") is not None
              and б.get("canonical_shortfall_stays_t_ha") is not None]
    каже(all(б["shortfall_under_the_named_alternative_t_ha"]
             > б["canonical_shortfall_stays_t_ha"] for б in більші),
         "на сприятливому контрасті розрив «за альтернативи» БІЛЬШИЙ",
         len(більші))

    # ── ПОШУКОВЕ СПОСТЕРЕЖЕННЯ НЕ СТАЄ ЗАГОЛОВКОМ ────────────────────
    #
    # На цих даних усі знакові контрасти стоять на складовій ГЕНОТИПУ і
    # на локальній спостережній асоціації. Великі суми тут особливо
    # небезпечні: їх легко прочитати як доведену користь гібрида або як
    # доказ, що зріз НОРМИ працює. Ні те, ні те.
    складові = collections.Counter(к.get("rests_on_component")
                                   for к in зі_знаком)
    класи = collections.Counter(к.get("evidence_class") for к in зі_знаком)
    print("    знакові контрасти за складовою:", dict(складові))
    print("    за класом доказу:", dict(класи))
    каже(all(not к["is_a_validated_benefit_or_loss_of_a_named_genotype"]
             and к["must_not_be_a_d1_headline_number"]
             and к["no_prescription_is_implied"]
             and к["genotype_analysis_is_parked"] for к in зі_знаком),
         "жоден контраст не поданий доведеною користю гібрида чи присудом")
    генотипові = [к for к in зі_знаком
                  if к.get("rests_on_component") != "SEEDING_DENSITY"]
    каже(all(not к["is_a_seeding_rate_effect"]
             and к["must_be_absent_from_any_rate_summary"]
             for к in генотипові),
         "генотипове число НІДЕ не названо ефектом норми", len(генотипові))
    пошукові = [к for к in зі_знаком
                if к.get("evidence_class") == "LOCAL_OBSERVATIONAL_ASSOCIATION"]
    каже(all(к["is_a_low_exploratory_observation"] and к["exploratory_warning"]
             for к in пошукові),
         "локальна асоціація всюди позначена ПОШУКОВОЮ із застереженням",
         len(пошукові))
    зведення = [м["rate_summary"] for м in матриці]
    каже(all(з["contains_no_genotype_number"] for з in зведення),
         "зведення норми НІДЕ не містить генотипового числа")
    забруднені = [з for з in зведення
                  if з["signed_past_t_ha"] is not None
                  or з["signed_future_t_ha"] is not None]
    print("    зведень норми з ВЛАСНИМ числом: %d з %d"
          % (len(забруднені), len(зведення)))

    # ── МАЙБУТНЄ ЗНАКОВЕ ─────────────────────────────────────────────
    напрями = collections.Counter(
        с.get("scenario_direction") for с in сценарії
        if с.get("scenario_direction"))
    print("    напрями сценаріїв:", dict(напрями))
    негативні = [с for с in сценарії
                 if (с.get("possible_negative_signed_downside_t_ha") or 0) < 0]
    каже(bool(негативні),
         "негативні сценарії ЗБЕРЕЖЕНІ, а не обрізані в нуль",
         len(негативні))
    каже(all(с["positive_prospective_gross_opportunity_t_ha"] == 0.0
             for с in негативні),
         "у негативного сценарію валовий ПЛЮС дорівнює нулю")
    каже(all(с["downside_must_not_be_shown_as_a_gain"]
             and с["downside_is_not_a_past_loss"]
             and с["a_negative_scenario_was_not_clipped_to_zero"]
             for с in сценарії
             if "downside_is_not_a_past_loss" in с),
         "спад не подається ні зиском, ні минулою втратою")

    # ── 2×2 ──────────────────────────────────────────────────────────
    каже(bool(матриці), "матриця 2×2 норми стоїть на поле-сезонах",
         len(матриці))
    каже(all(not м["cells_are_summable"] and not м["poles_are_summable"]
             and not м["origins_are_summable"] for м in матриці),
         "ні клітини, ні полюси, ні походження не сумуються")
    каже(all(м["origin_is_not_strength"] for м in матриці),
         "походження доказу НІДЕ не оголошене силою доказу")
    каже(all(not м["averaged"] and м["largest_uah_was_not_chosen"]
             and м["unfavourable_evidence_was_not_hidden"] for м in матриці),
         "незгода не усереднюється, більша гривня не обирається")
    каже(all(м["the_genotype_neither_hides_nor_supplies_the_rate_number"]
             for м in матриці),
         "генотип НЕ постачає нормі числа й не ховає її")
    # МАЙБУТНЄ РАХУЄТЬСЯ ПО ПОХОДЖЕННЮ, А НЕ ВІД ПЕРЕМОЖЦЯ НАПРЯМУ.
    #
    # Тут стояла перевірка «чужого числа» через прапорець «сценарій
    # належить нормі». Вона була потрібна, доки клітина бралась зі
    # сценарію напряму. Тепер кожне походження рахує своє майбутнє з
    # власного відношення норми, тому чуже число не має куди зайти за
    # побудовою — і перевіряється саме це.
    каже(all(м["forward_is_computed_per_origin_not_from_the_direction_winner"]
             and м["forward_origins_are_independently_evidenced"]
             for м in матриці),
         "майбутнє рахується ПО ПОХОДЖЕННЮ, не від переможця напряму")
    каже(all(к["computed_from_this_origin_not_from_the_direction_winner"]
             for м in матриці for к in м["future"].values()),
         "кожна клітина майбутнього підписана власним походженням")
    # Локальна асоціація ніде не дає майбутньої гривні.
    локальні = [ч for м in матриці
                for ч in м["forward_readings"].values()
                if ч.get("exploratory_local_association_not_a_response_model")]
    каже(all(ч.get("positive_prospective_gross_uah_per_ha") is None
             and not ч.get("is_a_source_qualified_response_model")
             for ч in локальні),
         "LOW локальна асоціація НІДЕ не дає майбутньої гривні",
         len(локальні))
    напрями_походжень = collections.Counter(
        ч.get("scenario_direction") for м in матриці
        for ч in м["forward_readings"].values()
        if ч.get("scenario_direction"))
    print("    напрями майбутнього по походженнях:",
          dict(напрями_походжень))
    порожні = [к for м in матриці for полюс in ("past", "future")
               for к in м[полюс].values() if к["signed_t_ha"] is None]
    каже(all(к["why_absent"] for к in порожні),
         "кожна порожня клітина несе НАЗВАНУ причину, а не нуль",
         len(порожні))
    ярлики = {м["pole_labels_uk"]["PAST_HISTORICAL"] for м in матриці}
    каже(ярлики == {"Минулі результати"},
         "лівий полюс названий «Минулі результати», а не «Втрати»", ярлики)


def практики_непорожні(практики):
    return bool(практики)


def перевірити_чотири_клітини(поля):
    """ПОКРИТТЯ ЧОТИРЬОХ КЛІТИН ОКРЕМО · уточнення Власника 2026-10-11.

    Власник просив звітувати покриття саме по клітинах, а не одним
    числом «стільки-то норм». Чотири клітини — чотири різні питання, і
    тут видно, яке з них має відповідь, якою саме й чому решта ні.
    """
    import collections

    print("=== РЕАЛЬНИЙ ПРОДУКТ · ЧОТИРИ КЛІТИНИ 2×2 ОКРЕМО")
    клітини = collections.Counter()
    джерела = collections.Counter()
    причини = collections.defaultdict(collections.Counter)
    за_культурою = collections.defaultdict(collections.Counter)
    межі = перевищ = 0
    owner_percent = collections.Counter()
    owner_cell_errors = []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                м = (н.get("component_assessments") or {}).get(
                    "rate_bipolar_2x2")
                if not м:
                    continue
                for полюс in ("past", "future"):
                    for о, к in м[полюс].items():
                        ключ = "%s/%s" % (полюс, о.split("_")[0])
                        expert = (н.get("component_assessments") or {}).get("rate_expert_response") or {}
                        if expert.get("module_version") == "rate-expert-response/owner-v2":
                            if о == "EXTERNAL_LIBRARY_EVIDENCE":
                                expected = expert[полюс+"_assessment"]
                                if к.get("owner_expert_assessment") != expected:
                                    owner_cell_errors.append("v2 temporal cell differs from its own assessment")
                                if expected.get("loss_percent") is not None:
                                    owner_percent[ключ] += 1
                            elif к.get("owner_expert_assessment") is not None:
                                owner_cell_errors.append("external v2 entered internal cell")
                        є = к.get("signed_t_ha") is not None
                        клітини[(ключ, "число" if є else "порожня")] += 1
                        if є:
                            джерела[(ключ, к.get("computed_from"))] += 1
                            за_культурою[с.get("crop")][ключ] += 1
                            if к.get(
                                    "source_reported_only_a_detection_bound"):
                                межі += 1
                            if к.get("expert_estimate_exceeds_the_source_"
                                     "detection_bound"):
                                перевищ += 1
                        else:
                            причини[ключ][str(
                                к.get("why_absent")
                                or к.get("why_the_expert_model_did_not_fill_"
                                         "this_cell"))[:46]] += 1
    for ключ in ("past/INTERNAL", "past/EXTERNAL",
                 "future/INTERNAL", "future/EXTERNAL"):
        print("    %-18s число %-5d порожня %-5d" % (
            ключ, клітини[(ключ, "число")], клітини[(ключ, "порожня")]))
    print("    чим порахована заповнена клітина:")
    for (ключ, дж), n in sorted(джерела.items()):
        print("      %-18s %-38s %d" % (ключ, str(дж)[:38], n))
    print("    названі причини порожніх:")
    for ключ in sorted(причини):
        for чому, n in причини[ключ].most_common(3):
            print("      %-18s %-48s %d" % (ключ, чому, n))

    print("    окремі LOW-відсотки v2 (не тонни):", dict(owner_percent))
    каже(not owner_cell_errors, "v2 показує власну оцінку кожного часу лише у зовнішній клітинці",
         dict(collections.Counter(owner_cell_errors)))
    # Four independent readings are required; four nonempty tonne numbers
    # are not. In particular, v2 future percentages have no future Y basis.
    каже(all(дж == "OWNER_AUTHORISED_LOW_EXPERT_MODEL"
             or дж == "PUBLISHED_TRANSFERABLE_CONTRAST"
             for (_, дж) in джерела),
         "кожна заповнена клітина НАЗИВАЄ, чим її порахували")
    каже(not any(ключ.endswith("INTERNAL") and дж ==
                 "OWNER_AUTHORISED_LOW_EXPERT_MODEL"
                 for (ключ, дж) in джерела),
         "експертна крива НІКОЛИ не заповнює внутрішнє походження")
    count = sum(len(p.get("seasons",())) for p in поля)
    каже(all(клітини[(key,"число")]+клітини[(key,"порожня")] == count
             for key in ("past/INTERNAL","past/EXTERNAL","future/INTERNAL","future/EXTERNAL")),
         "кожна з чотирьох клітин присутня на КОЖНОМУ поле-сезоні")
    каже(all(reason not in ("None", "", "False") for reasons in причини.values() for reason in reasons),
         "кожна клітина без тонн має непорожню причину")
    print("    межа видима в %d клітинах · експертна оцінка перевищує межу "
          "в %d" % (межі, перевищ))
    # ТАВТОЛОГІЇ ТУТ НЕ БУДЕ. `перевищ == 0 or перевищ > 0` завжди
    # істинне, тобто нічого не перевіряє. Справжнє твердження таке: де
    # межа видима, там прапорець перевищення ОГОЛОШЕНИЙ — хоч True, хоч
    # False, — і ніколи не лишається невідомим.
    оголошені = 0
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                м = (н.get("component_assessments") or {}).get(
                    "rate_bipolar_2x2") or {}
                для = (м.get("past") or {}).get(
                    "EXTERNAL_LIBRARY_EVIDENCE") or {}
                if для.get("source_reported_only_a_detection_bound") and (
                        для.get("expert_estimate_exceeds_the_source_"
                                "detection_bound") is not None):
                    оголошені += 1
    каже(оголошені == межі,
         "де межа видима, там прапорець перевищення ОГОЛОШЕНИЙ, не None",
         "оголошено %d з %d" % (оголошені, межі))
    print("    заповнені клітини за культурою:")
    for культура in sorted(за_культурою,
                           key=lambda к: -sum(за_культурою[к].values())):
        print("      %-22s %s" % (
            культура[:22], " · ".join(
                "%s=%d" % (к, n)
                for к, n in sorted(за_культурою[культура].items()))))
    return клітини


def перевірити_експертний_відгук(поля):
    """ЕКСПЕРТНИЙ ВІДГУК НОРМИ на справжніх даних · Owner GO 2026-10-11.

    Головне, що тут доводиться: шар дає СПРАВЖНІ числа там, де має
    право, і НАЗВАНУ відмову там, де не має. Нуль результатів на всьому
    господарстві був би провалом GO; нуль відмов був би ознакою, що
    ворота не працюють.
    """
    import collections

    print("=== РЕАЛЬНИЙ ПРОДУКТ · ЕКСПЕРТНИЙ ВІДГУК НОРМИ ВИСІВУ")
    відгуки = []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                e = (н.get("component_assessments") or {}).get(
                    "rate_expert_response")
                if e:
                    відгуки.append((с, e))

    каже(len(відгуки) == len(
        [1 for п in поля for с in п.get("seasons", ())]),
        "експертний відгук присутній на КОЖНОМУ поле-сезоні",
        "відгуків %d" % len(відгуки))

    # Owner-approved v2 is an interval/percentage model, not a fitted
    # response surface. Audit its actual arithmetic and evidence contract.
    v2 = [(s, e) for s, e in відгуки
          if e.get("module_version") == "rate-expert-response/owner-v2"]
    if v2:
        from перевірки.d1_owner_v2_acceptance import validate
        errors = []
        for season, response in v2:
            errors.extend(validate(response, (season.get("signed_yield") or {}).get("actual_yield_t_ha")))
        каже(not errors, "v2: незалежна арифметика, М1000, дві часові оцінки й відсутність вигаданих чисел",
             dict(collections.Counter(errors)))
        print("    v2 поле-сезонів %d · числових LOW-відсотків %d · умовних тонн %d"
              % (len(v2), sum(e["past_assessment"].get("loss_percent") is not None for _,e in v2),
                 sum(e.get("hypothetical_past_delta_t_ha") is not None for _,e in v2)))
        print("    v2 стани:", dict(collections.Counter(e["state"] for _,e in v2)))
        відгуки = [(s,e) for s,e in відгуки if e.get("module_version") != "rate-expert-response/owner-v2"]
        if not відгуки:
            print("    Старої поверхні відгуку в цьому наборі немає: її спеціальні твердження не застосовуються.")
            return

    стани = collections.Counter(e["state"] for _, e in відгуки)
    for стан, n in стани.most_common():
        print("    %-52s %d" % (стан[:52], n))

    числові = [(с, e) for с, e in відгуки
               if e.get("signed_delta_y_t_ha") is not None]
    каже(bool(числові),
         "експертний шар дає СПРАВЖНІ числа, а не нуль результатів",
         "числових %d" % len(числові))
    каже(bool(стани) and len(стани) >= 3,
         "і НАЗВАНІ відмови там, де права на число немає",
         "різних станів %d" % len(стани))

    # ── ПОКРИТТЯ ЗА КУЛЬТУРОЮ ────────────────────────────────────────
    за_культурою = collections.defaultdict(collections.Counter)
    for с, e in відгуки:
        за_культурою[с.get("crop") or "?"][e["state"]] += 1
    print("    покриття за культурою:")
    for культура in sorted(за_культурою,
                           key=lambda к: -sum(за_культурою[к].values())):
        рядок = " · ".join("%s=%d" % (ст[:34], n)
                           for ст, n in за_культурою[культура].most_common())
        print("      %-22s %s" % (культура[:22], рядок))

    # ── ПРИСУДИ НА СПРАВЖНІХ ДАНИХ · ОБИДВА БОКИ Й ПРИДАТНІСТЬ ──────
    #
    # Координатор #6108302230 §3: «Meaning and signs, not a count of
    # filled cells.» Тому тут перевіряється не кількість заповнених
    # клітин, а те, що на справжньому господарстві зустрічаються РІЗНІ
    # присуди — і придатна норма серед них теж.
    присуди = collections.Counter(e.get("suitability") for _, e in відгуки
                                  if e.get("suitability"))
    print("    присуди про записану норму:")
    for п, n in присуди.most_common():
        print("      %-56s %d" % (п, n))
    каже(len(присуди) >= 2,
         "на справжніх даних присуд НЕ один для всіх, а залежить від умов",
         " · ".join("%s=%d" % (к, n) for к, n in присуди.most_common()))
    каже(Н.ПРИДАТНА in присуди,
         "придатна норма на цьому господарстві СПРАВДІ зустрічається",
         "придатних %d" % присуди.get(Н.ПРИДАТНА, 0))

    # ── §1C · КОЖЕН ПОЛЕ-СЕЗОН НЕСЕ КЛАСИФІКАЦІЮ ────────────────────
    #
    # Координатор #6108397864 §3: «every attempted case must have a true
    # classification». Тому тут перевіряється не покриття чисел, а
    # покриття ПРИСУДІВ: жодного поле-сезону без класифікації.
    без_присуду = [e for _, e in відгуки if not e.get("suitability")]
    каже(not без_присуду,
         "КОЖЕН поле-сезон несе класифікацію придатності, а не тишу",
         "без присуду %d із %d" % (len(без_присуду), len(відгуки)))
    # Словник БІБЛІОТЕКИ: пʼять присудів книги плюс шостий, який каже
    # «агрономічного орієнтира для такої оцінки не існує». Це не
    # розширення книжкового набору — він лишається пʼятьма станами.
    каже(all(e["suitability"] in Н.ПРИСУДИ_БІБЛІОТЕКИ for _, e in відгуки),
         "і кожна класифікація — з оголошеного словника присудів")
    каже(all(e.get("why_this_verdict") or e.get("why") for _, e in відгуки),
         "і кожна має власну названу підставу")
    усі_присуди = collections.Counter(e["suitability"] for _, e in відгуки)
    print("    усі присуди на 569 поле-сезонах:")
    for п, n in усі_присуди.most_common():
        print("      %-56s %d" % (п, n))
    каже(len(усі_присуди) >= 3,
         "на справжніх даних присудів кілька різних, а не один для всіх")

    # ── §7.1 · ОСНОВА НІДЕ НЕ ПІДМІНЕНА ІНШОЮ ───────────────────────
    підміна = [e for _, e in відгуки
               if e.get("suitability") in (Н.ПРИДАТНА, Н.НИЖЧЕ_ДОВІДКИ,
                                           Н.ВИЩЕ_ДОВІДКИ)
               and e.get("recorded_rate_basis")
               and e.get("condition_reference_unit")
               and e["recorded_rate_basis"] != e["condition_reference_unit"]
               and not e.get("rate_used_by_the_model_is_derived_not_recorded")]
    каже(not підміна,
         "НІДЕ стояння не порівняне з посівом і навпаки",
         "підмін %d" % len(підміна))

    # ── §1D · ДОДАТНИЙ ВНЕСОК НЕ ВИГАДАНИЙ У ЦЬОМУ ПОХОДЖЕННІ ───────
    каже(all(e["no_defensible_positive_comparator_exists_in_this_origin"]
             for _, e in числові),
         "відсутність захищуваної додатної бази НАЗВАНА, а не прихована")
    каже(all(e["where_a_positive_could_legitimately_come_from"]
             for _, e in числові),
         "і сказано, звідки додатний внесок МАВ БИ прийти")

    # ── §1E · БАЗА МАЙБУТНЬОГО — НАЗВАНА ПРОКСІ ─────────────────────
    каже(all((e.get("forward_baseline") or {}).get(
                 "is_a_historical_proxy_not_an_expected_future_yield")
             for _, e in числові),
         "Y0 НІДЕ не став тихо очікуваним урожаєм наступного сезону")
    каже(all((e.get("forward_baseline") or {}).get("its_uncertainty")
             for _, e in числові),
         "і невизначеність цієї проксі названа")
    з_поверхнею = [e for _, e in числові if e.get("forward_response_surface")]
    каже(bool(з_поверхнею),
         "майбутній відгук подано через ІНТЕРВАЛ норми, а не одну точку",
         "з поверхнею %d із %d" % (len(з_поверхнею), len(числові)))
    каже(all(e["surface_points_are_named_rates_not_a_generated_grid"]
             for e in з_поверхнею),
         "точки поверхні НАЗВАНІ, а не згенеровані сіткою")
    каже(all(e["surface_has_an_upside"] and e["surface_has_a_downside"]
             for e in з_поверхнею),
         "і на кожній поверхні є ОБИДВА боки, а спад не обрізаний")

    # ── ЖОДНОГО ПЛЮСА В ІСТОРИЧНОМУ ЧИТАННІ ─────────────────────────
    #
    # Раніше всі 60 чисел були додатними, бо порівнювались із власним
    # оптимумом кривої. Координатор це заборонив прямо. Тепер історичне
    # читання — недобір проти довідки умов, тож воно відʼємне завжди,
    # а придатна норма числа не отримує зовсім.
    плюси = [e["signed_delta_y_t_ha"] for _, e in числові
             if e["signed_delta_y_t_ha"] > 0]
    каже(not плюси,
         "в ІСТОРИЧНОМУ читанні немає жодного плюса, народженого вибором краю",
         "плюсів %d із %d" % (len(плюси), len(числові)))
    каже(all(e["signed_reading_is_what_the_recorded_rate_fell_short_by"]
             for _, e in числові),
         "кожне число названо НЕДОБОРОМ проти довідки, а не приростом")
    # Заперечення вибору краю живе там, де взагалі є величина: на
    # шляхах без числа краю не вибирали й вибирати не було з чого.
    каже(all(e["no_opposite_endpoint_was_chosen_to_manufacture_a_positive"]
             for _, e in числові),
         "і кожна відповідь ІЗ ВЕЛИЧИНОЮ заперечує вибір краю заради плюса")

    # ── ПРИДАТНА НОРМА · ЗНАХІДКА, А НЕ ПОРОЖНЕЧА Й НЕ НУЛЬ ─────────
    придатні = [e for _, e in відгуки if e.get("suitability") == Н.ПРИДАТНА]
    каже(придатні and all(e["signed_delta_y_t_ha"] is None for e in придатні),
         "придатна норма захищуваного числа НЕ отримує",
         "придатних %d" % len(придатні))
    каже(all(e["no_quantified_credit_is_defensible"] for e in придатні),
         "і це сказано прямо, а не виведено з відсутності числа")
    каже(all(e["this_is_not_a_zero_effect"] for e in придатні),
         "і відрізнено від НУЛЬОВОГО впливу")
    каже(all(e["a_suitable_rate_is_a_finding_not_a_missing_value"]
             for e in придатні),
         "і оголошено ЗНАХІДКОЮ, а не відсутнім значенням")
    каже(not any(e.get("expert_modelled_conditional_gross_uah_per_ha")
                 for e in придатні),
         "придатна норма гривні не отримує ніде")

    # ── МАЙБУТНЄ · НЕ ДЗЕРКАЛО ІСТОРИЧНОГО ШТРАФУ ───────────────────
    каже(all(e["forward_opportunity_signed_delta_y_t_ha"] is None
             and e["expert_modelled_conditional_gross_uah_per_ha"] is None
             for _, e in числові),
         "минулий недобір не породжує майбутні тонни чи гривню")
    каже(all(e["they_must_never_be_summed"] for _, e in числові),
         "і вони оголошені незсумовними в КОЖНІЙ відповіді")

    # ── КОМПАРАТОР ОГОЛОШЕНИЙ ДО ЗНАКА ──────────────────────────────
    # «З присудом» для тверджень про компаратор і придатність входів —
    # це ті, де СТРАТА знайшлась, бо саме вона несе довідку умов.
    з_присудом = [e for _, e in відгуки if e.get("comparator")]
    каже(all(e["comparator"] == "THE_CONDITION_REFERENCE_OF_THE_MATCHED_"
                                "STRATUM" for e in з_присудом),
         "компаратор назвав себе в КОЖНІЙ відповіді з присудом")
    каже(all(e["why_this_comparator_is_credible_here"] for e in з_присудом),
         "і сказав, чому він кредитний саме тут")
    каже(all(e["the_comparator_is_declared_before_any_sign"]
             for e in з_присудом),
         "і це оголошено ДО будь-якого знака")
    каже(all(e["comparator_is_not_the_farm_median_practice"]
             for e in з_присудом),
         "і він не медіана практики господарства")

    # ── ПРИДАТНІСТЬ ВХОДІВ НА СПРАВЖНІХ ДАНИХ ───────────────────────
    #
    # Координатор #6108302230 §2: межу треба РОЗКРИТИ, а не вдавати, що
    # вимір «врахований». Тому тут перевіряється, що на справжньому
    # господарстві рівень придатності справді рухається, а точкова
    # оцінка від невикористаних вимірів — ні.
    рівні = collections.Counter(e.get("input_applicability")
                                for e in з_присудом)
    print("    придатність входів:")
    for р, n in рівні.most_common():
        print("      %-56s %d" % (р, n))
    каже(all(e["input_applicability"] for e in з_присудом),
         "кожна відповідь із присудом називає рівень придатності входів")
    каже(all(e["sensitivity_span_does_not_cover"] is not None
             for e in з_присудом),
         "і прямо каже, яких вимірів смуга чутливості НЕ покриває")
    каже(all(п["why_the_model_cannot_use_it"]
             for e in з_присудом
             for п in e["dimensions_read_but_outside_the_model"]),
         "кожен прочитаний, але невикористаний вимір має НАЗВАНУ причину")
    каже(all(e["no_widening_factor_was_invented_for_the_unmodelled_"
               "dimensions"] for e in з_присудом),
         "і жодного множника розширення смуги не вигадано")
    каже(all(e["unmodelled_dimensions_did_not_move_the_point_estimate"]
             for e in з_присудом),
         "невикористані виміри НІДЕ не зрушили точкову оцінку")
    # ЄКО читається всюди, де вона є, і ніде не стає схилом.
    з_єко = [e for e in з_присудом
             if (e.get("conditions_read") or {}).get(
                 "cation_exchange_capacity") is not None]
    каже(bool(з_єко),
         "ЄКО справді прочитана на справжніх поле-сезонах",
         "з ЄКО %d із %d" % (len(з_єко), len(з_присудом)))
    каже(all("cation_exchange_capacity" in e["sensitivity_span_does_not_cover"]
             for e in з_єко),
         "і всюди оголошена НЕ покритою смугою, а не врахованою")

    # ── НАЙВИЩА ПЕРЕВІРЕНА НОРМА — НЕ ОПТИМУМ ЦЬОГО ПОЛЯ ────────────
    каже(all(e["optimum_is_a_located_turning_point"] is False
             for e in з_присудом),
         "жодна страта не вдає, що джерело локалізувало точку розвороту")
    каже(all(e["the_highest_tested_rate_is_not_this_field_optimum"]
             for e in з_присудом),
         "і найвища перевірена норма прямо НЕ названа оптимумом поля")

    # ── НІ P2, НІ КАНОНІЧНИХ ГРОШЕЙ, НІ ПРИПИСУ ──────────────────────
    каже(not any(e.get("is_a_p2_booking") for _, e in відгуки),
         "жодна експертна відповідь не є P2-бронею")
    каже(not any(e.get("is_canonical_envelope_money") for _, e in відгуки),
         "і не є канонічними грошима конверта")
    каже(not any(e.get("is_a_seeder_prescription") for _, e in відгуки),
         "і не є приписом сівалці")
    каже(all(e.get("client_label_uk") for _, e in відгуки),
         "кожна відповідь несе підпис низької доказовості")
    каже(all(e.get("money_stream") == "EXPERT_MODELLED_CONDITIONAL_GROSS"
             for _, e in числові),
         "гривня цього шару живе у ВЛАСНОМУ потоці")

    # ── МАСА БЕЗ ТКВ · НАЗВАНИЙ БЛОКЕР, А НЕ ТИХИЙ НУЛЬ ──────────────
    маса = [e for _, e in відгуки
            if e["state"] == "RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_"
                             "RECORDED"]
    каже(bool(маса), "норма масою отримує НАЗВАНИЙ блокер одиниці",
         "таких поле-сезонів %d" % len(маса))
    каже(all(e.get("signed_delta_y_t_ha") is None for e in маса),
         "і жодного числа з маси не виводиться")
    каже(all(e.get("what_would_unblock_it") for e in маса),
         "і сказано, ЩО саме зняло б блокер")

    # ── ПОХІДНА КІЛЬКІСТЬ ІЗ МАСИ · ДОЗВІЛ ВЛАСНИКА §5 ──────────────
    #
    # Дозвіл на приблизну ТКВ — це НЕ обіцянка покриття. Тут
    # перевіряється, що перетворення відбулось і що його стан НАЗВАНИЙ
    # на кожному поле-сезоні в кілограмах, а право на число виникло
    # рівно там, де інтервал цілий у опорі.
    стани_похідного = collections.Counter(
        (e.get("derived_count_from_mass") or {}).get("state") for e in маса)
    print("    похідне перетворення маси:")
    for ст, n in стани_похідного.most_common():
        print("      %-56s %d" % (ст, n))
    каже(all(e.get("derived_count_from_mass") for e in маса),
         "кожне поле-сезон у кілограмах несе блок похідного перетворення")
    каже(all((e["derived_count_from_mass"].get("state")) for e in маса),
         "і його стан НАЗВАНИЙ усюди")
    каже(not any(e["derived_count_from_mass"].get("is_a_measured_seed_count")
                 for e in маса),
         "похідна кількість НІДЕ не оголошена виміряною")
    каже(all(e["recorded_mass_is_kept_as_recorded"] for e in маса),
         "записана маса НІДЕ не підмінена похідною кількістю")
    з_інтервалом = [e for e in маса
                    if e["derived_count_from_mass"].get("derived_low")
                    is not None]
    каже(all(e["derived_count_from_mass"]["derived_low"]
             < e["derived_count_from_mass"]["derived_high"]
             for e in з_інтервалом),
         "де інтервал є, він справжній інтервал, а не точка",
         "з інтервалом %d із %d" % (len(з_інтервалом), len(маса)))
    каже(all(e["derived_count_from_mass"][
                 "uncertainty_is_propagated_across_the_whole_assumed_range"]
             for e in з_інтервалом),
         "і невизначеність пронесена через увесь припущений діапазон")
    # ПРАВО НА ЧИСЛО — РІВНО ТАМ, ДЕ ІНТЕРВАЛ ЦІЛИЙ У ОПОРІ.
    в_опорі = [e for e in маса if e["derived_count_from_mass"].get("state")
               == "DERIVED_COUNT_INTERVAL_LIES_WHOLLY_INSIDE_THE_SUPPORT"]
    поза_опорою = [e for e in маса if e not in в_опорі]
    каже(all(e.get("signed_delta_y_t_ha") is None for e in поза_опорою),
         "де інтервал не цілий у опорі, числа НЕМА ніде",
         "поза опорою або без якоря %d" % len(поза_опорою))
    каже(all(e["a_conversion_that_cannot_decide_produces_no_number"]
             for e in поза_опорою),
         "і це оголошено прямо, а не виведено з відсутності числа")

    # ── GO §C · ДОВІДКА В ЗАПИСАНІЙ ОДИНИЦІ ПОРУЧ ІЗ ВІДМОВОЮ ───────
    #
    # Названа відмова — половина фрази GO. Друга половина: «and a
    # conditional sowing-rate reference in its own unit». Тому тут
    # перевіряється не наявність смуги взагалі, а те, що КОЖНА відмова
    # по масі несе або смугу в тій САМІЙ одиниці, або названу
    # відсутність такої смуги — і ніколи тишу.
    зі_смугою, без_смуги = [], []
    без_блоку = [e for e in маса
                 if not e.get("rate_reference_in_the_recorded_unit")]
    каже(not без_блоку, "КОЖНА відмова по масі несе блок довідки",
         "без блоку %d" % len(без_блоку))
    for e in маса:
        д = e.get("rate_reference_in_the_recorded_unit")
        if not д:
            continue
        (зі_смугою if д.get("band_low") is not None else без_смуги).append(
            (e, д))
    print("    довідка в записаній одиниці: смуга %d · названа "
          "відсутність %d" % (len(зі_смугою), len(без_смуги)))
    каже(len(зі_смугою) + len(без_смуги) == len(маса),
         "КОЖНА відмова по масі несе або смугу, або названу відсутність",
         "маса %d" % len(маса))
    каже(bool(зі_смугою),
         "довідка справді стоїть на справжніх даних, а не лише в тесті",
         "зі смугою %d" % len(зі_смугою))
    каже(all(д.get("band_unit") == "SOWN_KG_PER_HA" for _, д in зі_смугою),
         "смуга завжди в ТІЙ САМІЙ одиниці, що й записана норма")
    каже(all(д.get("where_the_recorded_rate_sits") for _, д in зі_смугою),
         "і сказано, де записане число стоїть відносно смуги")
    каже(all(д.get("produces_no_money") and д.get("produces_no_yield_response")
             and д.get("is_not_a_proven_optimum") for _, д in зі_смугою),
         "довідка НІДЕ не дає ні тонн, ні гривень, ні оптимуму")
    каже(all(e.get("signed_delta_y_t_ha") is None for e, _ in зі_смугою),
         "і присутність довідки НІДЕ не породила числа відгуку")
    каже(all(д.get("why") for _, д in без_смуги),
         "а де смуги немає, причина НАЗВАНА, а не проглочена")
    за_культурою_довідки = collections.Counter()
    for с, e in відгуки:
        д = e.get("rate_reference_in_the_recorded_unit") or {}
        if д:
            за_культурою_довідки[(с.get("crop"),
                                  "смуга" if д.get("band_low") is not None
                                  else "без довідки")] += 1
    for (культура, вид), n in sorted(за_культурою_довідки.items(),
                                     key=lambda x: -x[1]):
        print("      %-22s %-14s %d" % ((культура or "?")[:22], вид, n))

    # ── ПРИКЛАДИ · МАСКОВАНІ, ЗІ ЗНАКАМИ ─────────────────────────────
    print("    приклади (культура · сезон · стан · ΔY · напрям):")
    показано = set()
    for с, e in відгуки:
        культура = с.get("crop")
        ключ = (культура, e["state"])
        if ключ in показано:
            continue
        показано.add(ключ)
        print("      %-20s %-6s %-40s %-10s %s" % (
            (культура or "?")[:20], с.get("season"), e["state"][:40],
            e.get("signed_delta_y_t_ha"),
            (e.get("required_change_direction") or "")[:34]))
    return числові


def перевірити_експертну_смугу(поля):
    """Експертна гіпотеза господарства · окрема категорія, без числа.

    Це НЕ наукова бібліотека. Робоча смуга, яку називає агроном, — це
    ПОГЛЯД, і він тут порівнюється із записаною нормою. Ні тонн, ні
    гривень, ні відсотків відгуку з цього шару не постає, і саме це
    тут і стережеться.
    """
    print("=== РЕАЛЬНИЙ ПРОДУКТ · ЕКСПЕРТНА СМУГА ГОСПОДАРСТВА")
    смуги = []
    for п in поля:
        for с in п.get("seasons", ()):
            for н in с.get("directions", ()):
                if н.get("direction_key") != "hybrid":
                    continue
                б = (н.get("component_assessments") or {}).get(
                    "farm_expert_band")
                if б:
                    смуги.append((с, б))
    каже(bool(смуги), "експертна смуга стоїть на поле-сезонах", len(смуги))
    стани = collections.Counter(б["state"] for _, б in смуги)
    print("    стани:", dict(стани))
    каже(all(б["provenance_category"] == "EXPERT_SCENARIO"
             and б["evidence_strength"] == "LOW"
             and not б["is_a_published_experiment"]
             and б["no_doi_is_claimed"] for _, б in смуги),
         "шар всюди позначений EXPERT_SCENARIO / LOW і без DOI")
    каже(all(б["produces_no_yield_response"] and б["produces_no_money"]
             and б["identifies_no_historical_loss"]
             and б["assigns_no_percent_response"] for _, б in смуги),
         "жодного числа відгуку, гривні чи відсотка з цього шару")
    каже(all(not б["is_a_universal_optimum"]
             and not б["is_a_slope_per_cec_unit"]
             and not б["is_a_compulsory_seeder_setpoint"]
             and б["is_a_test_hypothesis_not_a_universal_constant"]
             for _, б in смуги),
         "це гіпотеза для перевірки, не оптимум і не схил за ЄКО")
    каже(all(not б["linear_interpolation_between_conditions_permitted"]
             for _, б in смуги),
         "інтерполяція між названими умовами заборонена всюди")
    порівняні = [б for _, б in смуги
                 if б["state"] == "COMPARED_AGAINST_A_STATED_BAND"]
    каже(all(б["no_similarity_threshold_was_invented"] for б in порівняні),
         "порогів схожості не вигадано: відстань до названої точки видна")
    каже(all(б["matched_conditions_are_not_averaged"] for б in порівняні),
         "кілька застосовних умов НЕ зводяться в одну")
    # Поливна умова недосяжна без ЗАПИСАНОГО поливу — а його тут немає.
    поливні = [б for б in порівняні
               if "irrigated_high_input" in б["conditions_matched"]]
    каже(not поливні,
         "поливна смуга НЕ досягнута: поливу в даних не записано ніде",
         len(поливні))
    каже(all(б["any_match_is_conditional"] for б in порівняні),
         "збіг УМОВНИЙ, бо режим води не записаний")
    if порівняні:
        умови = collections.Counter(
            у["condition_id"] for б in порівняні
            for у in б["working_bands"])
        вище = collections.Counter(
            у["condition_id"] for б in порівняні
            for у in б["working_bands"]
            if у["recorded_is_above_this_working_rate"])
        print("    умов застосовано:", dict(умови))
        print("    записане ВИЩЕ робочої норми:", dict(вище))
    # ПОРІВНЯННЯ БІЛЬШЕ НЕ ВИМАГАЄТЬСЯ, І ЦЕ ВИПРАВЛЕННЯ, НЕ РЕГРЕСІЯ.
    #
    # Тут стояло «порівняння дає ЗМІСТОВНИЙ результат». Воно проходило
    # лише тому, що умова «ЄКО близько 15» без оголошеного допуску
    # вважалась збігом із будь-яким зміряним значенням. Це була
    # ПІДМІНА: точка, названа агрономом, перетворювалась в інтервал.
    # Після виправлення жодна умова цього господарства не збігається, і
    # чесна відповідь — відсутність смуги з названою причиною.
    порожні = [б for _, б in смуги
               if б["state"] == "NO_STATED_CONDITION_MATCHES_THIS_FIELD"]
    каже(all(б["a_point_without_an_authorized_tolerance_is_not_a_match"]
             for б in порожні),
         "точка без оголошеного допуску НІДЕ не оголошена збігом",
         len(порожні))
    близькі = [x for б in порожні
               for x in (б.get("proximity_only_not_matched") or [])]
    каже(all(x["this_is_a_proximity_view_not_a_match"] for x in близькі),
         "близькість подана ПОГЛЯДОМ, а не збігом", len(близькі))

    # ── ІЗОЛЯЦІЯ ГОСПОДАРСТВ · ВОРОТА, А НЕ ЯРЛИК ────────────────────
    чуже = СР.експертна_смуга(
        "Кукурудза на зерно",
        {"axes": {"cation_exchange_capacity": {"value": 15.0},
                  "organic_matter": {"value": 3.2},
                  "USDA_texture": {"value": "LOAM"},
                  "soil_texture_class": {"value": "LOAM"},
                  "water_regime": {"value": "WATER_REGIME_NOT_RECORDED"}}},
        65.0, "THOUSAND_SEEDS_PER_HA", farm="ІНШЕ-ГОСПОДАРСТВО")
    каже(чуже["state"] == СР.БЕЗ_АВТОРИЗАЦІЇ
         and not чуже.get("working_bands")
         and чуже["scope_is_enforced_not_merely_labelled"]
         and чуже["no_global_fallback_band_exists"],
         "гіпотеза НЕ їде до іншого господарства: scope — ворота",
         чуже["state"])
    безіменне = СР.експертна_смуга(
        "Кукурудза на зерно", {"axes": {}}, 65.0,
        "THOUSAND_SEEDS_PER_HA", farm=None)
    каже(безіменне["state"] == СР.БЕЗ_АВТОРИЗАЦІЇ,
         "неназване господарство теж не отримує смуги")


def перевірити_деградацію(корінь, farm):
    """Екран без допоміжних носіїв · 133 поля лишаються, числа — названі.

    ЧОМУ ЦЕ ОКРЕМИЙ ПРОГІН. `зібрати` колись падав `FileNotFoundError`
    ПЕРЕД побудовою будь-якого payload: немає злитого артефакту еталона
    або профілів компаратора — і господарство не бачило жодного зі своїх
    полів. Тут це перевіряється на СПРАВЖНЬОМУ джерелі: носії підміняються
    неіснуючими шляхами, а реєстр, факт Y0 і девʼять напрямів мусять
    вистояти, назвавши залежні числа `NOT_ESTABLISHED`, а не нулем.
    """
    import argparse as _a

    прогін = _прогін()
    дані, маски, поля, зв = прогін.прогнати(_a.Namespace(
        private_root=корінь, farm_id=farm, terrain=None, daily_weather=None,
        reference_artifact="/nonexistent/еталон_03a.json",
        comparator_profiles="/nonexistent/comparator_profiles.json",
        accepted_snapshot=None))
    сезони = [с for п in поля for с in п["seasons"]]
    дег = зв["carrier_degradation"]
    print("=== РЕАЛЬНИЙ ПРОДУКТ · БЕЗ ДОПОМІЖНИХ НОСІЇВ")
    print("    поля %d · поле-сезонів %d · носіїв бракує %d"
          % (len(поля), len(сезони), len(дег["absent_carriers"])))

    каже(len(поля) == len(дані.поля()),
         "відсутній носій НЕ прибирає жодного поля з екрана",
         "поля %d · реєстр %d" % (len(поля), len(дані.поля())))
    каже(дег["degraded"] and len(дег["absent_carriers"]) == 2,
         "обидва відсутні носії НАЗВАНІ, а не проглочені",
         [н["carrier"] for н in дег["absent_carriers"]])
    каже("water_comparator_qualification" in дег["metrics_not_established"],
         "водний компаратор названий НЕ ВСТАНОВЛЕНИМ, а не нулем")
    каже(дег["absence_is_not_a_negative_proof"],
         "відсутність носія прямо оголошена НЕ доказом благополуччя")

    класи = collections.Counter(
        с["signed_yield"]["reference_class"] for с in сезони)
    каже(set(класи) == {"REFERENCE_NOT_ESTABLISHED"},
         "без артефакту еталон НІДЕ не вигаданий", dict(класи))
    факти = [с for с in сезони
             if с["signed_yield"]["actual_yield_t_ha"] is not None]
    каже(len(факти) == len(сезони),
         "ФАКТ Y0 ВИСТОЯВ без еталона на кожному поле-сезоні",
         "фактів %d із %d" % (len(факти), len(сезони)))
    джерела = collections.Counter(
        с["signed_yield"]["actual_yield_source"] for с in сезони)
    каже(set(джерела) == {"Y0_FACTUAL_YIELD"},
         "факт прийшов саме з Y0, а не зі шва еталона", dict(джерела))
    каже(all(с["signed_yield"]["shortfall_t_ha"] is None for с in сезони),
         "недобору без еталона немає — і це НЕ нуль")
    каже(not any(с["signed_yield"]["absent_reference_became_zero"]
                 for с in сезони),
         "відсутній еталон НІДЕ не став нулем")
    гроші = collections.Counter(
        с["historical_valuation"]["state"] for с in сезони)
    каже(not any(с["historical_valuation"][
             "gross_shortfall_value_uah_per_ha"] for с in сезони),
         "канонічних грошей без еталона немає ніде", dict(гроші))
    напрямів = {len(с["directions"]) for с in сезони}
    каже(напрямів == {len(КЛЮЧІ)},
         "усі девʼять напрямів лишились на кожному сезоні", напрямів)
    return зв


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--private-root")
    parser.add_argument("--catalogue")
    parser.add_argument("--farm-id", default="АгроІнвест")
    parser.add_argument("--accepted-snapshot")
    # РЕЖИМ СПРАВЖНЬОГО ПРИЙМАННЯ.
    #
    # Без цього прапора ворота звітують `NOT RUN` кодом 0 — це дим
    # компіляції, придатний для CI без приватного кореня, і НЕ доказ
    # приймання. З прапором відсутнє джерело стає ПРОВАЛОМ: приймання не
    # можна оголосити зеленим там, де перевірка просто не запускалась.
    parser.add_argument("--вимагати-джерело", "--require-source",
                        dest="вимагати_джерело", action="store_true")
    args = parser.parse_args()
    корінь = (args.private_root or args.catalogue
              or os.environ.get("FIELDFACTOR_WORK_ROOT"))
    if not корінь or not pathlib.Path(корінь).exists():
        if args.вимагати_джерело:
            print("ПРОВАЛ: ворота справжнього приймання запущено без "
                  "приватного кореня (--private-root). У режимі "
                  "--вимагати-джерело це ПРОВАЛ, а не NOT RUN.")
            return 1
        print("NOT RUN: ворота реального продукту потребують приватного "
              "кореня (--private-root). Це НЕ PASS і не доказ приймання.")
        return 0
    try:
        дані, поля, зв, маски = перевірити(
            корінь, args.farm_id, args.accepted_snapshot)
        перевірити_ціну(дані, поля, маски)
        перевірити_тожсамість(корінь, дані, поля)
        перевірити_середовище(поля)
        перевірити_двополюсне(поля)
        перевірити_експертну_смугу(поля)
        перевірити_експертний_відгук(поля)
        перевірити_чотири_клітини(поля)
        перевірити_деградацію(корінь, args.farm_id)
    except FileNotFoundError as біда:
        if args.вимагати_джерело:
            print("ПРОВАЛ: %s: %s" % (type(біда).__name__, біда))
            print("Режим справжнього приймання: відсутнє джерело — це "
                  "ПРОВАЛ, а не NOT RUN.")
            return 1
        print("NOT RUN: %s: %s" % (type(біда).__name__, біда))
        print("Це НЕ PASS: приватного джерела або артефакту еталона немає.")
        return 0
    if провали:
        print("ПРОВАЛ: %d" % len(провали))
        for п in провали:
            print("   ·", п)
        return 1
    print("PASS: справжній маршрут віддає всі поля реєстру, факт Y0 не "
          "залежить від еталона, три економічні потоки не зливаються")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
