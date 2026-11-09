# -*- coding: utf-8 -*-
"""Порівняння двох знімків базової лінії (`знімок.py`): «рівно» або різниця по полях і блоках.

    runtime/python.exe -X utf8 перевірки/базова_лінія/порівняти.py <знімок_А> <знімок_Б> [--json звіт.json]
        [--допуск 1e-9] [--строго]

Код виходу: 0 — числа й тексти рівні (службові відмінності — мітки часу, ідентифікатори знімків і ревізій,
відбитки — показуються окремо й не валять порівняння, хіба з `--строго`); 1 — є різниця; 2 — знімки не читаються.
Поля у виводі — лише масковані номери (так їх пише знімок).

Списки обʼєктів з унікальним ключем (`key`, `ключ`, `id`, `ід`, `поле`, `field`) порівнюються за ключем, а не за
позицією: переставлений порядок — не різниця, а нове чи зникле — різниця.
"""

import argparse
import json
import math
import os
import sys

КЛЮЧІ_СПИСКІВ = ("key", "ключ", "id", "ід", "поле", "field", "canonical_field_id", "field_id")

# Службове: не зміст для господарства, а слід конкретного прогону. Порівнюється окремо.
СЛУЖБОВІ = {
    "recalculated_at", "generated_at", "created_at", "updated_at", "computed_at", "ingested_at", "почато", "оновлено",
    "станом_на", "збережено", "коли", "дата_запису", "час", "timestamp", "знімок", "snapshot", "input_snapshot_id",
    "data_snapshot_id", "snapshot_id", "revision_id", "assessment_archive_revision", "assessment_revision",
    "source_revision", "source_fingerprint", "fingerprints", "current_fingerprints", "code_commit", "commit",
    "свіжість", "freshness", "is_current_evaluation", "recalculation", "стан_запису", "running", "last_run_result",
    "готується", "відбиток", "sha256", "atoms_from_basket", "saved_at", "archived_at", "revisions",
}


def читати(шлях):
    with open(шлях, encoding="utf-8") as ф:
        return json.load(ф)


def за_ключем(список):
    if not список or not all(isinstance(е, dict) for е in список):
        return None
    for к in КЛЮЧІ_СПИСКІВ:
        значення = [е.get(к) for е in список]
        if all(isinstance(в, (str, int)) and not isinstance(в, bool) for в in значення) and len(set(значення)) == len(значення):
            return {"%s=%s" % (к, в): е for в, е in zip(значення, список)}
    return None


def сплющити(о, шлях=(), вихід=None, службове=False):
    """→ {шлях: (значення, службове)} для листків."""
    if вихід is None:
        вихід = {}
    if isinstance(о, dict):
        if not о:
            вихід[шлях] = ({}, службове)
        for к, в in о.items():
            сплющити(в, шлях + (str(к),), вихід, службове or к in СЛУЖБОВІ)
    elif isinstance(о, list):
        мапа = за_ключем(о)
        if мапа is not None:
            for к, в in мапа.items():
                сплющити(в, шлях + ("[%s]" % к,), вихід, службове)
        elif not о:
            вихід[шлях] = ([], службове)
        else:
            for і, в in enumerate(о):
                сплющити(в, шлях + ("[%d]" % і,), вихід, службове)
    else:
        вихід[шлях] = (о, службове)
    return вихід


def число(в):
    return isinstance(в, (int, float)) and not isinstance(в, bool)


def рівні(а, б, допуск):
    if число(а) and число(б):
        if isinstance(а, float) or isinstance(б, float):
            if math.isnan(а) and math.isnan(б):
                return True
            return abs(а - б) <= допуск * max(1.0, abs(а), abs(б))
        return а == б
    return а == б and type(а) is type(б)


def блок_шляху(файл, шлях):
    """Блок для звіту: у «Факторі поля» — картка пелюстки (ротація, сівба…) або розділ екрана; в інших файлах —
    перший рівень ключів."""
    ч = list(шлях)
    if файл.startswith("фактор_поля"):
        if len(ч) >= 4 and ч[0] == "екран" and ч[1] == "cards_by_season":
            return "картка " + ч[3].split("=", 1)[-1]
        if len(ч) >= 2 and ч[0] == "екран":
            return "екран." + ч[1]
        return ч[0] if ч else "—"
    if файл == "планування_дані.json" and len(ч) >= 3 and ч[0] == "дані" and ч[1] == "fields":
        return "дані.fields." + (ч[3] if len(ч) > 3 else "—")
    return ".".join(ч[:2]) if ч else "—"


def порівняти_файли(файл, а, б, допуск):
    фа, фб = сплющити(а), сплющити(б)
    р = {"змін": 0, "чисел_змінилось": 0, "додано": 0, "зникло": 0, "службових": 0, "блоки": {}, "приклади": []}
    for шлях in sorted(set(фа) | set(фб)):
        ва, сл_а = фа.get(шлях, (None, False))
        вб, сл_б = фб.get(шлях, (None, False))
        є_а, є_б = шлях in фа, шлях in фб
        if є_а and є_б and рівні(ва, вб, допуск):
            continue
        if сл_а or сл_б:
            р["службових"] += 1
            continue
        вид = "змінилось" if є_а and є_б else ("додано" if є_б else "зникло")
        р["змін"] += 1
        if вид == "додано":
            р["додано"] += 1
        elif вид == "зникло":
            р["зникло"] += 1
        elif число(ва) or число(вб):
            р["чисел_змінилось"] += 1
        бл = р["блоки"].setdefault(блок_шляху(файл, шлях), {"змін": 0, "чисел": 0})
        бл["змін"] += 1
        if вид == "змінилось" and (число(ва) or число(вб)):
            бл["чисел"] += 1
        if len(р["приклади"]) < 5:
            р["приклади"].append({"шлях": "/".join(шлях), "вид": вид, "було": _коротко(ва), "стало": _коротко(вб)})
    return р


def _коротко(в):
    т = json.dumps(в, ensure_ascii=False, default=str)
    return т if len(т) <= 120 else т[:117] + "…"


def файли_знімка(тека):
    вихід = []
    for корінь, теки, файли in os.walk(тека):
        теки[:] = [т for т in теки if not т.startswith("_")]
        for ф in файли:
            if ф.endswith(".json") and ф not in ("ПІДСУМОК.json",):
                вихід.append(os.path.relpath(os.path.join(корінь, ф), тека).replace("\\", "/"))
    return sorted(вихід)


def main(argv=None):
    п = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    п.add_argument("а")
    п.add_argument("б")
    п.add_argument("--json", default=None, help="записати повний звіт порівняння у файл")
    п.add_argument("--допуск", type=float, default=1e-9, help="відносний допуск для дробових чисел")
    п.add_argument("--строго", action="store_true", help="службові відмінності теж валять порівняння")
    а = п.parse_args(argv)
    try:
        фа, фб = set(файли_знімка(а.а)), set(файли_знімка(а.б))
    except OSError as помилка:
        print("Знімок не читається: %s" % помилка, file=sys.stderr)
        return 2
    if not фа or not фб:
        print("Порожній знімок: %s" % (а.а if not фа else а.б), file=sys.stderr)
        return 2
    звіт = {"а": os.path.abspath(а.а), "б": os.path.abspath(а.б), "лише_в_а": sorted(фа - фб),
            "лише_в_б": sorted(фб - фа), "файли": {}}
    for ф in sorted(фа & фб):
        р = порівняти_файли(ф, читати(os.path.join(а.а, ф)), читати(os.path.join(а.б, ф)), а.допуск)
        if р["змін"] or р["службових"]:
            звіт["файли"][ф] = р

    # Зведення: «Фактор поля» — по полях і картках; решта — по файлах і блоках.
    поля = {ф: р for ф, р in звіт["файли"].items() if ф.startswith("фактор_поля/")}
    поля_змінено = {ф: р for ф, р in поля.items() if р["змін"]}
    картки = {}
    for р in поля_змінено.values():
        for бл, в in р["блоки"].items():
            к = картки.setdefault(бл, {"полів": 0, "змін": 0, "чисел": 0})
            к["полів"] += 1
            к["змін"] += в["змін"]
            к["чисел"] += в["чисел"]
    зміст = sum(р["змін"] for р in звіт["файли"].values())
    службових = sum(р["службових"] for р in звіт["файли"].values())
    звіт["зведення"] = {
        "полів_фактора_у_знімку": len([ф for ф in фа & фб if ф.startswith("фактор_поля/")]),
        "полів_фактора_змінилось": len(поля_змінено),
        "змін_змісту": зміст, "чисел_змінилось": sum(р["чисел_змінилось"] for р in звіт["файли"].values()),
        "службових_відмінностей": службових, "фактор_поля_за_картками": картки,
        "інші_файли": {ф: {"змін": р["змін"], "чисел": р["чисел_змінилось"], "блоки": р["блоки"]}
                       for ф, р in звіт["файли"].items() if not ф.startswith("фактор_поля/") and р["змін"]},
    }
    рівно = not зміст and not звіт["лише_в_а"] and not звіт["лише_в_б"] and (not а.строго or not службових)
    звіт["рівно"] = рівно
    if а.json:
        with open(а.json, "w", encoding="utf-8", newline="\n") as ф:
            json.dump(звіт, ф, ensure_ascii=False, indent=1, sort_keys=True)

    з = звіт["зведення"]
    print("РІВНО" if рівно else "РІЗНИЦЯ")
    print("  «Фактор поля»: полів у знімку %d, змінилось %d" % (з["полів_фактора_у_знімку"], з["полів_фактора_змінилось"]))
    for бл, в in sorted(з["фактор_поля_за_картками"].items(), key=lambda х: -х[1]["полів"]):
        print("    %-34s полів %3d · змін %6d · чисел %6d" % (бл, в["полів"], в["змін"], в["чисел"]))
    for ф, в in з["інші_файли"].items():
        print("  %s: змін %d, чисел %d" % (ф, в["змін"], в["чисел"]))
        for бл, б in sorted(в["блоки"].items(), key=lambda х: -х[1]["змін"])[:12]:
            print("    %-40s змін %6d · чисел %6d" % (бл, б["змін"], б["чисел"]))
    if звіт["лише_в_а"] or звіт["лише_в_б"]:
        print("  файли лише в А: %d, лише в Б: %d" % (len(звіт["лише_в_а"]), len(звіт["лише_в_б"])))
    print("  разом змін змісту %d (чисел %d); службових відмінностей %d%s" % (
        з["змін_змісту"], з["чисел_змінилось"], з["службових_відмінностей"], " — враховано (--строго)" if а.строго else ""))
    return 0 if рівно else 1


if __name__ == "__main__":
    sys.exit(main())
