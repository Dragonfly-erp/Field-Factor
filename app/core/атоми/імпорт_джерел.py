# -*- coding: utf-8 -*-
"""Імпорт зовнішніх баз джерел у довідник «Джерела» (план атомів §6, §12.3–12.5;
план робочого фактора, F1).

Три сусідні дослідницькі репозиторії власника дають бібліографію, на яку
спираються механізми й правила:

* **constellation** (`registries/revisions/archive/SOURCE/SRC-*.json`) —
  назва, автори, тип, DOI, межа виведення («must_not_infer»), географія;
* **germany research** (`germany/research.db`, таблиця `source_record`);
* **weather** (`docs/research/SOURCE_REGISTRY.md`) — рядки
  «Автори рік — *назва* — видання — doi — [для чого] — статус»;
* пестицидний репозиторій дає лише схему атома доказу — у маніфест
  позначкою, записів не дає.

Імпорт ≠ дозвіл застосувати: кожне джерело йде з
`decision_use_authorized = ні`. Дублі зводяться за DOI, інакше за назвою.
Результат — версійований знімок `params/джерела_засів.json` з маніфестом
(звідки, який коміт, скільки записів); засів довідника читає саме його,
тож програмі сусідні репозиторії під час роботи не потрібні.

Запуск (оновлення знімка):
    runtime/python.exe -X utf8 -m app.core.атоми.імпорт_джерел \\
        --constellation <тека> --germany <research.db> --weather <SOURCE_REGISTRY.md> \\
        [--pesticides <тека>]
"""

import argparse
import json
import os
import re
import sqlite3
import subprocess

ЗНІМОК = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params", "джерела_засів.json")

ТИПИ = {"PEER_REVIEWED": "рецензоване", "PEER-REVIEWED": "рецензоване", "EXTENSION": "extension",
        "REGULATORY": "регуляторне", "GOVERNMENT": "регуляторне", "STANDARD": "регуляторне",
        "DATASET": "таблиця", "BOOK": "рецензоване", "REVIEW": "рецензоване"}


def _коміт(тека):
    try:
        return subprocess.run(["git", "-C", тека, "rev-parse", "--short", "HEAD"], capture_output=True,
                              text=True, timeout=10).stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        return None


def _doi(текст):
    з = re.search(r"10\.\d{4,9}/[^\s\]\)>,;]+", str(текст or ""), flags=re.I)
    return з.group(0).rstrip(".").lower() if з else None


def _ключ(запис):
    doi = _doi(запис.get("doi_url"))
    if doi:
        return "doi:" + doi
    return "назва:" + re.sub(r"[^a-zа-яіїєґ0-9]+", " ", запис["_назва"].lower()).strip()


def _тип(сирий):
    к = str(сирий or "").upper().replace(" ", "_")
    for ознака, тип in ТИПИ.items():
        if ознака in к:
            return тип
    return "extension"


def _запис(назва, автори, рік, тип, doi_url, теги, не_виводити, перенос, де):
    підпис = назва
    хвіст = ", ".join(str(х) for х in (автори, рік) if х)
    if хвіст:
        підпис = "%s — %s" % (назва, хвіст)
    return {"_назва": назва, "назва": підпис[:300], "тип": тип, "doi_url": doi_url or "", "теги": теги,
            "рівень_доказу": "дослід" if тип == "рецензоване" else "довідник",
            "переносимість": перенос, "чого_не_виводити": (не_виводити or "")[:400],
            "decision_use_authorized": "ні", "де_вжито": де}


# ── constellation ──────────────────────────────────────────────────────────


def з_constellation(тека):
    архів = os.path.join(тека, "registries", "revisions", "archive", "SOURCE")
    останні = {}
    for ім in sorted(os.listdir(архів)):
        if ім.endswith(".json") and "@" in ім:
            ід, версія = ім[:-5].split("@", 1)
            if ід not in останні or tuple(map(int, re.findall(r"\d+", версія))) > \
                    tuple(map(int, re.findall(r"\d+", останні[ід][0]))):
                останні[ід] = (версія, ім)
    коміт = _коміт(тека)
    вихід = []
    for ід, (версія, ім) in sorted(останні.items()):
        with open(os.path.join(архів, ім), encoding="utf-8") as ф:
            д = json.load(ф)
        if not д.get("title"):
            continue
        обсяг = д.get("scope") or {}
        культури = ", ".join(обсяг.get("crops") or [])
        рік = (д.get("publication_date") or "")[:4] or None
        вихід.append(_запис(
            д["title"], д.get("author_or_body"), рік, _тип(д.get("source_type")),
            д.get("url_or_doi") or "", ", ".join(х for х in ("constellation", культури) if х),
            д.get("must_not_infer"),
            "обмежена" if "not Ukraine" in str(обсяг.get("geography") or "") or обсяг.get("geography") else "не_встановлена",
            "імпорт · constellation %s@%s%s" % (ід, версія, " · " + коміт if коміт else "")))
    return вихід, {"шлях": "registries/revisions/archive/SOURCE", "коміт": коміт, "записів": len(вихід)}


# ── germany research.db ───────────────────────────────────────────────────


def з_germany(шлях_бд):
    # Лише читання: запити нижче — select; файл бази не змінюється.
    зʼєднання = sqlite3.connect(шлях_бд)
    try:
        рядки = зʼєднання.execute("select id, title, author_or_body, source_type, url, year, must_not_infer "
                                  "from source_record order by id").fetchall()
    finally:
        зʼєднання.close()
    коміт = _коміт(os.path.dirname(os.path.abspath(шлях_бд)))
    вихід = []
    for ід, назва, автори, тип, url, рік, не_виводити in рядки:
        if not назва:
            continue
        вихід.append(_запис(назва, автори, рік, _тип(тип), url or "", "germany research, Німеччина/Європа",
                            не_виводити, "обмежена",
                            "імпорт · germany research.db %s%s" % (ід, " · " + коміт if коміт else "")))
    return вихід, {"шлях": "germany/research.db · source_record", "коміт": коміт, "записів": len(вихід)}


# ── weather SOURCE_REGISTRY.md ────────────────────────────────────────────


def з_реєстру_погоди(шлях):
    with open(шлях, encoding="utf-8") as ф:
        рядки = ф.read().split("\n")
    пункти, поточний = [], None
    for р in рядки:
        if р.startswith("- "):
            if поточний:
                пункти.append(поточний)
            поточний = р[2:].strip()
        elif поточний is not None and р.startswith("  ") and р.strip():
            поточний += " " + р.strip()
        else:
            if поточний:
                пункти.append(поточний)
            поточний = None
    if поточний:
        пункти.append(поточний)
    коміт = _коміт(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(шлях)))))
    вихід = []
    for п in пункти:
        назва = re.search(r"\*([^*]+)\*", п)
        статус = re.search(r"—\s*(PRIMARY|SECONDARY|STANDARD|TODO-VERIFY)\b[^—]*$", п)
        if not назва or not статус or "EMPTY" in п:
            continue
        автори = п.split("—", 1)[0].strip()
        для_чого = re.search(r"\[([^\]]+)\]", п)
        doi = re.search(r"10\.\d{4,9}/[^\s\]\)>,;]+", п)
        тип = "регуляторне" if статус.group(1) == "STANDARD" else "рецензоване"
        вихід.append(_запис(назва.group(1).strip(), автори, None, тип,
                            ("https://doi.org/" + doi.group(0).rstrip(".")) if doi else "",
                            "weather, %s" % (для_чого.group(1) if для_чого else "погода"),
                            "статус у реєстрі: %s; не перенесено на поле без звірки" % статус.group(1),
                            "обмежена", "імпорт · weather SOURCE_REGISTRY%s" % (" · " + коміт if коміт else "")))
    return вихід, {"шлях": "docs/research/SOURCE_REGISTRY.md", "коміт": коміт, "записів": len(вихід)}


# ── збірка знімка ─────────────────────────────────────────────────────────


def зібрати(constellation=None, germany=None, weather=None, pesticides=None):
    записи, маніфест = [], {}
    for ім, шлях, функція in (("constellation", constellation, з_constellation),
                               ("germany", germany, з_germany), ("weather", weather, з_реєстру_погоди)):
        if not шлях:
            маніфест[ім] = {"стан": "NOT_IMPORTED", "чому": "шлях не задано"}
            continue
        рядки, опис = функція(шлях)
        записи.extend(рядки)
        маніфест[ім] = dict(опис, стан="IMPORTED")
    маніфест["pesticides"] = {"стан": "SCHEMA_ONLY",
                              "чому": "репозиторій дає схему атома доказу, а не бібліографію",
                              "коміт": _коміт(pesticides) if pesticides else None}
    унікальні, дублів = {}, 0
    for з in записи:
        к = _ключ(з)
        if к in унікальні:
            дублів += 1
            унікальні[к]["де_вжито"] += " | " + з["де_вжито"]
            continue
        унікальні[к] = з
    вихід = []
    for з in унікальні.values():
        з = dict(з)
        з.pop("_назва", None)
        вихід.append(з)
    вихід.sort(key=lambda з: з["назва"].lower())
    маніфест["зведення"] = {"записів_до_дедуплікації": len(записи), "дублів": дублів, "записів": len(вихід),
                            "decision_use_authorized": "ні для всіх"}
    return {"маніфест": маніфест, "записи": вихід}


def прочитати_знімок(шлях=ЗНІМОК):
    try:
        with open(шлях, encoding="utf-8") as ф:
            return json.load(ф)
    except (OSError, ValueError):
        return {"маніфест": {}, "записи": []}


def main():
    р = argparse.ArgumentParser()
    р.add_argument("--constellation")
    р.add_argument("--germany")
    р.add_argument("--weather")
    р.add_argument("--pesticides")
    р.add_argument("--вихід", default=ЗНІМОК)
    а = р.parse_args()
    знімок = зібрати(а.constellation, а.germany, а.weather, а.pesticides)
    os.makedirs(os.path.dirname(а.вихід), exist_ok=True)
    with open(а.вихід, "w", encoding="utf-8", newline="\n") as ф:
        json.dump(знімок, ф, ensure_ascii=False, indent=1)
        ф.write("\n")
    print(json.dumps(знімок["маніфест"], ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
