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
    шлях = pathlib.Path(__file__).resolve().parents[2] / "перевірки" / файл
    spec = importlib.util.spec_from_file_location(імʼя, шлях)
    модуль = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(модуль)
    return модуль


def база(корінь, господарство):
    """Крок 1 · історія → власна база господарства."""
    власна = os.path.join(корінь, господарство, "_АІК_база", "проміжне")
    if БГ.власна_є(корінь, господарство):
        тимчасова = tempfile.mkdtemp(prefix="ff_база_")
        try:
            кількість = Б.зібрати(корінь, господарство, тимчасова)
            for ім in Б.ПОБУДОВАНІ:
                os.replace(os.path.join(тимчасова, ім), os.path.join(власна, ім))
        finally:
            shutil.rmtree(тимчасова, ignore_errors=True)
        return {"step": "base_from_history", "state": "REBUILT_FROM_HISTORY", "rows": кількість}
    if БГ.опис(корінь, господарство)["state"] == "NO_BASE_FOR_THIS_FARM":
        # Нове господарство: базу зібрати з історії, нічого порівнювати.
        if not any(os.path.isdir(os.path.join(корінь, господарство, п, "історія"))
                   for п in os.listdir(os.path.join(корінь, господарство))):
            return {"step": "base_from_history", "state": "NO_HISTORY_YET"}
        кількість = Б.зібрати(корінь, господарство, власна)
        return {"step": "base_from_history", "state": "BUILT_FOR_NEW_FARM", "rows": кількість,
                "note": "решта ролей бази (реєстр, погода, захист) — через свої форми"}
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


def погода(корінь, господарство):
    """Крок 1б · погода сезону з добового ряду й нових дат посіву (B4).

    Лише для власної бази господарства. Перераховує `weather_daily`,
    `weather_season`, `weather_season_all` і замінює тільки ті, що змінились.
    """
    from app.core import погода_прийом as ПП, зміни_даних as ЗД
    if not БГ.власна_є(корінь, господарство):
        return {"step": "weather", "state": "NO_OWN_BASE"}
    тека_бази = БГ.тека_бази(корінь, господарство)
    база_ = ПП.прочитати_базу(тека_бази)
    тека = ПП.тека_погоди(корінь, господарство, база_["fields_all"])
    if not тека:
        return {"step": "weather", "state": "NO_WEATHER_SOURCE",
                "why": "немає CSV метеоточок, що покривають усі поля"}
    корінь_звіту = БГ.корінь_звіту(корінь, господарство)
    параметри = os.path.join(корінь_звіту, "_АІК_звіт", "pipeline", "params")
    корінь_продукту = str(pathlib.Path(__file__).resolve().parents[2])
    таблиці = ПП.обчислити(тека, база_, корінь_продукту, параметри)
    тимчасова = tempfile.mkdtemp(prefix="ff_погода_")
    змінені = []
    try:
        ПП.записати(тимчасова, таблиці)
        for ім in ПП.ФАЙЛИ:
            нове, старе = os.path.join(тимчасова, ім + ".json"), os.path.join(тека_бази, ім + ".json")
            if not os.path.isfile(старе) or ЗД.sha256_файла(нове) != ЗД.sha256_файла(старе):
                os.replace(нове, старе)
                змінені.append(ім)
    finally:
        shutil.rmtree(тимчасова, ignore_errors=True)
    return {"step": "weather", "state": "UPDATED" if змінені else "UNCHANGED", "changed": змінені,
            "season_rows": len(таблиці["weather_season"])}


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
    стане = знімок_бази(корінь, господарство)
    if було == стане:
        return {"step": "reference", "state": "UNCHANGED_SAME_SNAPSHOT", "snapshot": стане}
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
    return {"step": "reference", "state": "REBUILT_NEW_SNAPSHOT", "snapshot_before": було,
            "snapshot": контекст.знімок,
            "y4_acceptance": "новий знімок не прийнятий: сувора гривня закрита до приймання Власником"}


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
    for крок in (база, погода, еталон):
        try:
            кроки.append(крок(корінь, господарство))
        except Exception as помилка:  # noqa: BLE001 — крок звітує, а не валить перерахунок мовчки
            кроки.append({"step": крок.__name__, "state": "FAILED",
                          "error": "%s: %s" % (type(помилка).__name__, помилка)})
            break
    return кроки
