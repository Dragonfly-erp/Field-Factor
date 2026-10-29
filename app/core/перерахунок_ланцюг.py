# -*- coding: utf-8 -*-
"""Ланцюг «Перерахувати» (план робочого фактора, B6; DEC-056).

Одна кнопка — і програма сама проходить шлях від введених даних до
екранів. Кроки перед когортою екрана 03:

1. **База з історії.** Історія полів (форма історії, форма ґрунту, ручні
   правки) → `<господарство>/_АІК_база/проміжне` (`база_з_історії`).
   Першого разу власна база вмикається лише якщо збігається з поточною до
   байта; далі — просто перезбирається з історії, і нові дані доходять до
   розрахунків.
2. **Еталон урожайності.** Перераховується лише тоді, коли змінився знімок
   даних бази: ті самі дані — той самий еталон, прийнятий Y4 не зачіпається.
   Нові дані — новий знімок і новий еталон; сувора гривня тоді закрита до
   окремого приймання Власником (DEC-030/031) — це не помилка, а правило.

Далі `атоми/перерахунок.перерахувати` робить когорту, атоми й журнал.
Кожен крок повертає свій стан — його видно в журналі й на сторінці.
"""

import argparse
import importlib.util
import json
import os
import pathlib
import shutil
import tempfile

from app.core import база_господарства as БГ, база_з_історії as Б

АРТЕФАКТ = "еталон_03a.json"


def _модуль(імʼя, файл):
    # Рушії розрахунку — у ядрі (`app/core/рушій`, B2); сторожі й закріплений
    # класифікатор Y0 — у `перевірки`.
    корінь = pathlib.Path(__file__).resolve().parents[2]
    шлях = корінь / "app" / "core" / "рушій" / файл
    if not шлях.is_file():
        шлях = корінь / "перевірки" / файл
    spec = importlib.util.spec_from_file_location(імʼя, шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


МІТКА_РЕЄСТРУ = "_реєстр_з_картотеки.json"


def _реєстр_з_картотеки(корінь, господарство, власна):
    """Новому господарству `fields_all` збирається з картотеки (межі, назви,
    координати) — той самий ID поля в картотеці й базі. Пілота не стосується."""
    from app.core import реєстр_полів as РП
    from app.core.catalog import Картотека
    os.makedirs(власна, exist_ok=True)
    рядки = РП.рядки(Картотека(корінь), господарство,
                     os.path.join(корінь, господарство, "_прийом_погоди"))
    with open(os.path.join(власна, "fields_all.json"), "wb") as ф:
        ф.write(Б._байти(рядки, True))
    with open(os.path.join(власна, МІТКА_РЕЄСТРУ), "w", encoding="utf-8") as ф:
        json.dump({"джерело": "картотека господарства", "полів": len(рядки)}, ф, ensure_ascii=False)
    return len(рядки)


def база(корінь, господарство):
    """Крок 1 · історія → власна база господарства."""
    власна = os.path.join(корінь, господарство, "_АІК_база", "проміжне")
    if БГ.власна_є(корінь, господарство):
        if os.path.isfile(os.path.join(власна, МІТКА_РЕЄСТРУ)):
            _реєстр_з_картотеки(корінь, господарство, власна)
        тимчасова = tempfile.mkdtemp(prefix="ff_база_")
        try:
            кількість = Б.зібрати(корінь, господарство, тимчасова)
            for ім in кількість:
                os.replace(os.path.join(тимчасова, ім), os.path.join(власна, ім))
        finally:
            shutil.rmtree(тимчасова, ignore_errors=True)
        return {"step": "base_from_history", "state": "REBUILT_FROM_HISTORY", "rows": кількість}
    if БГ.опис(корінь, господарство)["state"] == "NO_BASE_FOR_THIS_FARM":
        # Нове господарство: базу зібрати з історії, нічого порівнювати.
        if not any(os.path.isdir(os.path.join(корінь, господарство, п, "історія"))
                   for п in os.listdir(os.path.join(корінь, господарство))):
            return {"step": "base_from_history", "state": "NO_HISTORY_YET"}
        полів = _реєстр_з_картотеки(корінь, господарство, власна)
        кількість = Б.зібрати(корінь, господарство, власна)
        кількість["fields_all.json"] = полів
        return {"step": "base_from_history", "state": "BUILT_FOR_NEW_FARM", "rows": кількість,
                "note": "реєстр полів — з картотеки; погода — сторінка «Погода»"}
    тимчасова = tempfile.mkdtemp(prefix="ff_база_")
    try:
        звірка = Б.нульова_різниця(корінь, господарство, тимчасова)
        if not звірка["усе_однаково"]:
            return {"step": "base_from_history", "state": "NOT_ENABLED_DIFFERS",
                    "differs": звірка["різні"],
                    "why": "база з історії не збігається з поточною до байта — лишається поточна"}
        shutil.copytree(тимчасова, власна, dirs_exist_ok=True)
    finally:
        shutil.rmtree(тимчасова, ignore_errors=True)
    return {"step": "base_from_history", "state": "ENABLED_ZERO_DIFF", "rows": звірка["рядків"]}


def _зони_в_реєстр(корінь, господарство, тека_бази, база_):
    """Погодні зони Copernicus (К5) → реєстр полів бази: кожне поле бере СВОЮ зону з
    маніфесту, відстань — до центру клітинки зони. Поруч — `метеоточки.json` бази
    (точка → координати клітинки, висота, файл) для довідника клімату.

    Діє лише там, де в теці погоди господарства лежать зони; пілот із рядами
    AIK_WX без зон не зачіпається. Пише лише якщо щось змінилось.
    """
    from app.core import погода_прийом as ПП, реєстр_полів as РП
    тека = os.path.join(корінь, господарство, "_прийом_погоди")
    маніфест = ПП.маніфест(тека) or {}
    зони = [т for т in маніфест.get("точки", []) if str(т.get("ід", "")).startswith("ПЗ_")]
    if not зони:
        return False
    точки = РП.точки_погоди(тека)
    своя = {к: з["ід"] for з in зони for к in з.get("поля", [])}
    рядки = []
    for р in база_["fields_all"]:
        р = dict(р)
        ід = своя.get(р["field_id"])
        р["метеоточка_id"] = ід
        р["відстань_до_метеоточки_км"] = (round(РП.відстань_км(р["центроїд_lat"], р["центроїд_lon"], *точки[ід]), 2)
                                          if ід in точки and р.get("центроїд_lat") is not None else None)
        рядки.append(р)
    висоти = {}
    for з in зони:
        with open(os.path.join(тека, з["ід"] + ".csv"), encoding="utf-8") as ф:
            мета = dict(zip(ф.readline().strip().split(","), ф.readline().strip().split(",")))
        висоти[з["ід"]] = float(мета["elevation"]) if мета.get("elevation") else None
    точки_бази = {з["ід"]: {"lat": точки[з["ід"]][0], "lon": точки[з["ід"]][1], "висота_м": висоти[з["ід"]],
                            "файл": з["ід"] + ".csv"} for з in зони if з["ід"] in точки}
    змінено = False
    for ім, дані in (("fields_all.json", рядки), ("метеоточки.json", точки_бази)):
        шлях = os.path.join(тека_бази, ім)
        нове = Б._байти(дані, Б._стиль(шлях))
        try:
            with open(шлях, "rb") as ф:
                старе = ф.read()
        except OSError:
            старе = None
        if нове != старе:
            with open(шлях + ".новий", "wb") as ф:
                ф.write(нове)
            os.replace(шлях + ".новий", шлях)
            змінено = True
    база_["fields_all"] = рядки
    return змінено


def погода(корінь, господарство):
    """Крок 1б · погода сезону з добового ряду й нових дат посіву (B4).

    Лише для власної бази господарства. Перераховує `weather_daily`,
    `weather_season`, `weather_season_all` і замінює тільки ті, що змінились.
    """
    from app.core import погода_прийом as ПП, погода_норма as ПН, зміни_даних as ЗД
    if not БГ.власна_є(корінь, господарство):
        return {"step": "weather", "state": "NO_OWN_BASE"}
    тека_бази = БГ.тека_бази(корінь, господарство)
    база_ = ПП.прочитати_базу(тека_бази)
    реєстр_змінено = _зони_в_реєстр(корінь, господарство, тека_бази, база_)
    тека = ПП.тека_погоди(корінь, господарство, база_["fields_all"])
    if not тека:
        return {"step": "weather", "state": "NO_WEATHER_SOURCE",
                "why": "немає CSV метеоточок, що покривають усі поля"}
    # Параметри культур (база GDD для межі вегетації) — звіту господарства;
    # нового господарства ще без звіту — чинна конфігурація звіту картотеки.
    параметри = next((т for т in (
        os.path.join(БГ.корінь_звіту(корінь, господарство), "_АІК_звіт", "pipeline", "params"),
        os.path.join(корінь, "_АІК_звіт", "pipeline", "params"))
        if os.path.isfile(os.path.join(т, "культури_погода.json"))), None)
    if параметри is None:
        return {"step": "weather", "state": "NO_CROP_WEATHER_PARAMS",
                "why": "немає конфігурації культур для погоди сезону"}
    корінь_продукту = str(pathlib.Path(__file__).resolve().parents[2])
    таблиці = ПП.обчислити(тека, база_, корінь_продукту, параметри)
    тимчасова = tempfile.mkdtemp(prefix="ff_погода_")
    змінені, норма = (["fields_all", "метеоточки"] if реєстр_змінено else []), None
    try:
        ПП.записати(тимчасова, таблиці)
        for ім in ПП.ФАЙЛИ:
            нове, старе = os.path.join(тимчасова, ім + ".json"), os.path.join(тека_бази, ім + ".json")
            if not os.path.isfile(старе) or ЗД.sha256_файла(нове) != ЗД.sha256_файла(старе):
                os.replace(нове, старе)
                змінені.append(ім)
        # Погодні зони Copernicus (К5): ряд кожної зони — один файл від 1991 року, тож довгий
        # ряд і кліматична норма будуються з нього самого (архів = свіже). Ряди пілота, що
        # прийшли іншим шляхом, тут не чіпаються. Ворота норми не пройдено — погода сезону
        # однаково оновлена, а норма лишається попередньою, і причина видна.
        зони = {ім[:-4]: os.path.join(тека, ім) for ім in sorted(os.listdir(тека))
                if ім.startswith("ПЗ_") and ім.endswith(".csv")}
        if зони:
            try:
                джерело = os.path.join(тека, "джерело.json")
                ПН.записати(тимчасова, довгий=ПН.довгий_ряд(зони, зони, джерело), норми=ПН.норма(зони, зони, джерело))
                норма = "UPDATED"
                for ім in ("weather_daily_long", "weather_norm", "weather_norm_роки", "weather_norm_покриття"):
                    нове, старе = os.path.join(тимчасова, ім + ".json"), os.path.join(тека_бази, ім + ".json")
                    if not os.path.isfile(старе) or ЗД.sha256_файла(нове) != ЗД.sha256_файла(старе):
                        os.replace(нове, старе)
                        змінені.append(ім)
            except (ValueError, KeyError, ZeroDivisionError) as п:  # ВоротаПогоди — теж ValueError
                норма = "NORM_GATE_FAILED: %s" % п
        # Чутливість поля до погоди й важкість років — з щойно порахованої погоди сезону
        # (перенесено з приватного кроку 13, до байта; рішення Власника 23.10.2026).
        from app.core import чутливість_погоди as ЧП
        if all(os.path.isfile(os.path.join(тека_бази, ім + ".json")) for ім in ЧП.ВХОДИ):
            ЧП.записати(тимчасова, *ЧП.з_бази(тека_бази))
            for ім in ЧП.ФАЙЛИ:
                нове, старе = os.path.join(тимчасова, ім + ".json"), os.path.join(тека_бази, ім + ".json")
                if not os.path.isfile(старе) or ЗД.sha256_файла(нове) != ЗД.sha256_файла(старе):
                    os.replace(нове, старе)
                    змінені.append(ім)
    finally:
        shutil.rmtree(тимчасова, ignore_errors=True)
    return {"step": "weather", "state": "UPDATED" if змінені else "UNCHANGED", "changed": змінені, "norm": норма,
            "season_rows": len(таблиці["weather_season"])}


def рельєф(корінь, господарство):
    """Крок 1в · рельєф полів і зон з контурів картотеки (D «рельєф»).

    Входить у знімок даних, тому стоїть перед еталоном. Новий контур чи
    зона — новий рельєф; той самий — файл не чіпається.
    """
    from app.core import рельєф_господарства as РГ
    from app.core.catalog import Картотека
    дані, стан = РГ.зібрати(Картотека(корінь), господарство, os.path.join(корінь, "_кеш_рельєфу"))
    if дані is None:
        return dict(стан, step="terrain")
    шлях = os.path.join(корінь, господарство, "_рельєф", РГ.ФАЙЛ)
    нове = РГ.байти(дані)
    try:
        with open(шлях, "rb") as ф:
            однаково = ф.read() == нове
    except OSError:
        однаково = False
    if not однаково:
        os.makedirs(os.path.dirname(шлях), exist_ok=True)
        with open(шлях + ".новий", "wb") as ф:
            ф.write(нове)
        os.replace(шлях + ".новий", шлях)
    return dict(стан, step="terrain", state="UNCHANGED" if однаково else "UPDATED")


def знімок_бази(корінь, господарство):
    """Ідентифікатор знімка даних бази — той самий, що рахує еталон."""
    from app.core.еталон import джерела as ДЖ
    прогін = _модуль("ff_напрями_екрана_03", "напрями_екрана_03.py")
    # Рельєф входить у знімок так само, як у прогоні екрана 03.
    рельєф = прогін.рельєф(pathlib.Path(корінь), господарство, None)
    контекст = ДЖ.прочитати(БГ.корінь_бази(корінь, господарство), господарство, "",
                            рельєф, (), прогін._y0(), корінь_носіїв=корінь)
    return контекст.знімок


def еталон(корінь, господарство):
    """Крок 2 · еталон урожайності — лише коли змінився знімок даних."""
    корінь_звіту = БГ.корінь_звіту(корінь, господарство)
    шлях = os.path.join(корінь_звіту, "_АІК_звіт", "pipeline", "out", АРТЕФАКТ)
    try:
        with open(шлях, encoding="utf-8") as ф:
            було = json.load(ф).get("data_snapshot_id")
    except (OSError, ValueError):
        було = None
    # Еталон перебудовується на КОЖНОМУ підписаному перерахунку (DEC-058):
    # він залежить не лише від знімка даних, а й від коду розрахунку
    # (наприклад, правила «сезон закривається по полю»). Прийняття
    # записується тут же, за версійованим правилом Власника.
    модуль = _модуль("ff_еталон_03a", "еталон_03a.py")
    прогін = _модуль("ff_напрями_екрана_03", "напрями_екрана_03.py")
    args = argparse.Namespace(private_root=БГ.корінь_бази(корінь, господарство), farm_id=господарство,
                              field_prefix="", terrain=прогін.рельєф(pathlib.Path(корінь), господарство, None),
                              extra_codes=(), crops=(), fast=True, light=False, no_sensitivity=False,
                              verbose=False, source=None, screen02=None, pipeline_out=None,
                              tracked_output_dir=None, write_private=True, carriers_root=str(корінь))
    контекст, профілі, записи, артефакт, зведення, компаратори = модуль.прогнати(args)
    вихід = pathlib.Path(корінь_звіту) / "_АІК_звіт" / "pipeline" / "out"
    модуль._записати(вихід / АРТЕФАКТ, артефакт)
    приватне = pathlib.Path(корінь_звіту) / "_АІК_звіт" / "validation" / "y4" / контекст.знімок
    модуль._записати(приватне / "records.json", записи)
    модуль._записати(приватне / "profiles.json", {к: п.як_словник() for к, п in профілі.items()})
    модуль._записати(приватне / "comparator_profiles.json", {к: п.як_словник() for к, п in компаратори.items()})
    модуль._записати(приватне / "money_ready_review_pack.json",
                     модуль.грошовий_пакет(записи, модуль.номери_приватно(контекст)))
    модуль._записати(приватне / "summary.json", зведення)
    прийняття = _записати_прийняття(корінь_звіту, господарство, контекст,
                                    вихід / АРТЕФАКТ, приватне / "comparator_profiles.json")
    return {"step": "reference",
            "state": "REBUILT_SAME_SNAPSHOT" if було == контекст.знімок else "REBUILT_NEW_SNAPSHOT",
            "snapshot_before": було, "snapshot": контекст.знімок, "y4_acceptance": прийняття}


def _записати_прийняття(корінь_звіту, господарство, контекст, артефакт, профілі):
    """DEC-058 · прийняття еталона підписаним перерахунком.

    Пише приватний носій прийняття з відбитками саме цих файлів, джерел і
    коду. Без версійованого правила (`Y4_STANDING_ACCEPTANCE_RULE.json`)
    нічого не пише: прийняття лишається за попереднім носієм. Попередній
    носій не губиться — архівується поруч із датою.
    """
    import datetime as _dt
    import hashlib
    from app.core.атоми import перерахунок as ПР
    прогін = _модуль("ff_напрями_екрана_03", "напрями_екрана_03.py")
    рішення = прогін.правило_постійного_прийняття()
    if not рішення:
        return {"state": "NOT_ACCEPTED_NO_STANDING_RULE"}

    def sha(шлях):
        with open(шлях, "rb") as ф:
            return hashlib.sha256(ф.read()).hexdigest()

    носій = pathlib.Path(корінь_звіту).joinpath(*прогін.ШЛЯХ_НОСІЯ_ПРИЙНЯТОГО)
    носій.parent.mkdir(parents=True, exist_ok=True)
    зараз = _dt.datetime.now(_dt.timezone.utc).isoformat(timespec="seconds")
    if носій.exists():
        архів = носій.parent / "_архів_прийнять"
        архів.mkdir(exist_ok=True)
        shutil.copy2(носій, архів / ("прийнятий_еталон_%s.json" % зараз.replace(":", "-")))
    запис = {
        "accepted_snapshot_id": контекст.знімок,
        "farm_id": господарство,
        "accepted_at": зараз,
        "accepted_decision": рішення,
        "accepted_calculation_code_sha256": ПР.відпечаток_коду(),
        "accepted_reference_artifact_sha256": sha(артефакт),
        "accepted_comparator_profiles_sha256": sha(профілі),
        "source_state_sha256": {роль: з.get("sha256") for роль, з
                                in sorted((контекст.стан_джерел or {}).items()) if з.get("sha256")},
        "owner_acceptance_scope": {
            "decision_id": "DEC-058",
            "rule_document": "docs/validation/yield-reference/y4/Y4_STANDING_ACCEPTANCE_RULE.json",
            "accepted_by": "signed recalculation of the program"},
    }
    with open(носій, "w", encoding="utf-8") as ф:
        json.dump(запис, ф, ensure_ascii=False, indent=1)
    return {"state": "ACCEPTED_BY_STANDING_RULE_DEC_058", "accepted_at": зараз}


def покриття_d1(корінь, господарство, вантаж):
    """Крок після когорти · покриття D1 для черги «Чого бракує» (C4).

    Те саме, що сторожа `перевірки/d1_числове_покриття.py`, але на вже
    порахованій когорті — без другого прогону. Пише лише в приватний корінь.
    """
    try:
        модуль = _модуль("ff_d1_покриття", "d1_числове_покриття.py")
        із, _, _ = модуль.рядки(вантаж["_analysis_data"], list((вантаж.get("fields") or {}).values()))
        модуль.записати_приватно(корінь, вантаж.get("farm") or господарство, із)
    except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить перерахунок
        return {"step": "d1_coverage", "state": "FAILED", "error": "%s: %s" % (type(помилка).__name__, помилка)}
    return {"step": "d1_coverage", "state": "REFRESHED", "rows": len(із)}


def звіт(корінь, господарство):
    """Крок після когорти · екрани звіту — кандидат у пісочниці (B5).

    Показаний звіт не змінюється: збіглося — нічого робити; розійшлося —
    кандидат чекає рішення Власника (`звіт_збірка.прийняти_кандидата`).
    """
    from app.core import звіт_збірка as ЗЗ
    try:
        підсумок = ЗЗ.зібрати_кандидата(корінь, господарство)
    except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить перерахунок
        return {"step": "report_screens", "state": "FAILED",
                "error": "%s: %s" % (type(помилка).__name__, помилка)}
    return {к: підсумок[к] for к in ("step", "state", "failed_scripts", "changed_files", "new_files",
                                      "headline_before", "headline_after", "base_files_from_farm_history")
            if к in підсумок}


def підготувати(корінь, господарство):
    """Кроки 1–2 перед когортою. Помилка кроку не губиться — вона в журналі."""
    кроки = []
    for крок in (база, погода, рельєф, еталон):
        try:
            кроки.append(крок(корінь, господарство))
        except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить перерахунок мовчки
            кроки.append({"step": крок.__name__, "state": "FAILED",
                          "error": "%s: %s" % (type(помилка).__name__, помилка)})
            # Без бази далі нічого; збій погоди не має зупиняти рельєф і еталон (аудит 30.10, A9-3).
            if крок is база:
                break
    return кроки
