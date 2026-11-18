# -*- coding: utf-8 -*-
"""Копія всієї історії репозиторію одним файлом — для щоденної копії на Google Диск (DEC-209 п. 4, DEC-334, ПВ-1029).

Навіщо: щоденна копія (`перевірки/резерв.py на-диск`) дзеркалить теку `робота/`, а документи, журнал рішень, правила
й код живуть у git і на Диск не потрапляли; на GitHub збереження більше не відправляються. Цей скрипт кладе повну
історію (усі гілки, усі збереження) одним перевіреним файлом у `робота/_резерв/репозиторій/`, звідки її забирає
дзеркало. Нічого в репозиторії не змінює.

Запуск:  runtime/python.exe -X utf8 перевірки/копія_репозиторію.py [--куди <тека>] [--тримати 3]
Код 0 — файл створено й перевірено (`git bundle verify`); 1 — ні (старі файли не чіпаються).
Відновлення:  git clone <файл.bundle> <нова тека>"""
import argparse
import datetime
import hashlib
import json
import os
import subprocess
import sys

РЕПО = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ТИПОВО = os.path.join(РЕПО, "робота", "_резерв", "репозиторій")


def git(*арг):
    return subprocess.run(["git", "-C", РЕПО] + list(арг), capture_output=True, text=True, encoding="utf-8", errors="replace")


def головне(argv=None):
    п = argparse.ArgumentParser()
    п.add_argument("--куди", default=ТИПОВО)
    п.add_argument("--тримати", type=int, default=3)
    а = п.parse_args(argv)
    os.makedirs(а.куди, exist_ok=True)
    зараз = datetime.datetime.now()
    імʼя = "FieldFactor_%s.bundle" % зараз.strftime("%Y-%m-%d_%H%M")
    шлях = os.path.join(а.куди, імʼя)
    тимч = шлях + ".частина"
    р = git("bundle", "create", тимч, "--all")
    if р.returncode != 0 or not os.path.exists(тимч):
        print("ЧЕРВОНЕ · файл не створено:", (р.stderr or "").strip()[-300:])
        return 1
    перев = git("bundle", "verify", тимч)
    if перев.returncode != 0:
        os.replace(тимч, шлях + ".зіпсовано")
        print("ЧЕРВОНЕ · перевірка не пройшла:", (перев.stderr or "").strip()[-300:])
        return 1
    os.replace(тимч, шлях)
    сума = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for шмат in iter(lambda: ф.read(1 << 20), b""):
            сума.update(шмат)
    запис = {"коли": зараз.isoformat(timespec="seconds"), "файл": імʼя, "байтів": os.path.getsize(шлях),
             "sha256": сума.hexdigest(), "коміт": git("rev-parse", "HEAD").stdout.strip(),
             "гілка": git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip(),
             "незбережених_файлів": len([р_ for р_ in git("status", "--porcelain").stdout.splitlines() if р_.strip()])}
    with open(os.path.join(а.куди, "ЖУРНАЛ.jsonl"), "a", encoding="utf-8", newline="\n") as ф:
        ф.write(json.dumps(запис, ensure_ascii=False) + "\n")
    # ротація: лишаються останні N перевірених файлів; видаляються лише власні файли цього скрипта
    свої = sorted(н for н in os.listdir(а.куди) if н.startswith("FieldFactor_") and н.endswith(".bundle"))
    for старий in свої[:-max(1, а.тримати)]:
        os.remove(os.path.join(а.куди, старий))
    print("ok · %s · %.1f МБ · коміт %s · незбережених файлів у теці: %d" % (
        імʼя, запис["байтів"] / 1e6, запис["коміт"][:8], запис["незбережених_файлів"]))
    return 0


if __name__ == "__main__":
    sys.exit(головне())
