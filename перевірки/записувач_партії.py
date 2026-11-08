# -*- coding: utf-8 -*-
"""Записувач партії входу — одна черга запису в загальну базу (DEC-204 п. 2, ІП: один записувач).

Запуск з кореня репозиторію:
    runtime/python.exe -X utf8 перевірки/записувач_партії.py <тека партії> --крок "довідник|файл|джерело|джерело-колонка|автор=…;рік=…;тип=…" ... [--записати]

Кожен крок — виклик `перевірки/імпорт_довідника.py` (показ або `--записати`). Перший провал зупиняє чергу.
Після запису — `КВИТАНЦІЯ.json` партії (схема `fieldfactor.квитанція-заведення/v1`) з лічбами, SHA-256 і командою кожного кроку.
Порожнє «джерело» — для довідника «Джерела» (там джерело не потрібне).
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys

РЕПО = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ІМПОРТ = os.path.join(РЕПО, "перевірки", "імпорт_довідника.py")


def sha(шлях):
    h = hashlib.sha256()
    with open(шлях, "rb") as ф:
        for ш in iter(lambda: ф.read(1 << 20), b""):
            h.update(ш)
    return h.hexdigest()


def лічба(текст, мітка):
    з = re.search(r"^\s*%s\s+(\d+)" % re.escape(мітка), текст, re.M)
    return int(з.group(1)) if з else None


def головне():
    а = argparse.ArgumentParser()
    а.add_argument("тека")
    а.add_argument("--крок", action="append", required=True)
    а.add_argument("--хто", default="основна сесія №4 · записувач партії")
    а.add_argument("--записати", action="store_true")
    а.add_argument("--корінь")
    п = а.parse_args()
    тека = os.path.normpath(п.тека)
    заведено = []
    for крок in п.крок:
        ч = (крок.split("|") + ["", "", "", "", ""])[:5]
        довідник, файл, джерело, колонка, дод = [х.strip() for х in ч]
        шлях = os.path.join(тека, файл)
        кмд = [sys.executable, "-X", "utf8", ІМПОРТ, "--довідник", довідник, "--файл", шлях, "--хто", п.хто]
        if джерело:
            кмд += ["--джерело", джерело]
        if колонка:
            кмд += ["--джерело-колонка", колонка]
        for пара in [х for х in дод.split(";") if "=" in х]:  # напр. «автор=…;рік=2026;тип=…» → --джерело-автор …
            к, з = пара.split("=", 1)
            кмд += ["--джерело-" + к.strip(), з.strip()]
        if п.корінь:
            кмд += ["--корінь", п.корінь]
        if п.записати:
            кмд.append("--записати")
        р = subprocess.run(кмд, cwd=РЕПО, capture_output=True, text=True, encoding="utf-8")
        вивід = (р.stdout or "") + (р.stderr or "")
        print("── %s ← %s" % (довідник, файл))
        print("\n".join(л for л in вивід.splitlines() if re.search(r"нове|змінилось|без змін|помилка|Записано|Звірка|Резервна", л)))
        помилок = лічба(вивід, "помилка")
        if р.returncode != 0 or (помилок or 0) > 0:
            print("ЗУПИНЕНО: код %s, помилок %s" % (р.returncode, помилок))
            print(вивід[-3000:])
            return 1
        резерв = re.search(r"Резервна копія:\s*(.+)", вивід)
        звірка = re.search(r"Звірка:\s*(.+)", вивід)
        запис = {
            "довідник": довідник, "кошик": "загальна", "файл": файл, "sha256": sha(шлях),
            "нове": лічба(вивід, "нове"), "змінилось": лічба(вивід, "змінилось"),
            "без_змін": лічба(вивід, "без змін"), "помилок": помилок or 0,
            "джерело": джерело or "(довідник джерел)",
            "команда": " ".join(('"%s"' % х if " " in х else х) for х in
                                ["runtime/python.exe", "-X", "utf8", "перевірки/імпорт_довідника.py"] + кмд[4:]),
        }
        if резерв:
            запис["резервна_копія"] = os.path.basename(резерв.group(1).strip())
        if звірка:
            запис["звірка"] = звірка.group(1).strip()
        заведено.append(запис)
    if п.записати:
        # Повторний прогін уже заведеного кроку («без змін») не затирає справжніх лічб першого запису:
        # сторожа прийому звіряє квитанцію з журналом імпортів.
        стара = os.path.join(тека, "КВИТАНЦІЯ.json")
        if os.path.exists(стара):
            try:
                було = {(з.get("довідник"), з.get("файл"), з.get("sha256")): з
                        for з in json.load(open(стара, encoding="utf-8")).get("заведено", [])}
            except (ValueError, AttributeError):
                було = {}
            for і, з in enumerate(заведено):
                попереднє = було.get((з["довідник"], з["файл"], з["sha256"]))
                if попереднє and not (з["нове"] or з["змінилось"]) and (попереднє.get("нове") or попереднє.get("змінилось")):
                    заведено[і] = попереднє
        квитанція = {"схема": "fieldfactor.квитанція-заведення/v1", "партія": os.path.basename(тека),
                     "дата": datetime.date.today().isoformat(), "хто": п.хто, "заведено": заведено}
        with open(os.path.join(тека, "КВИТАНЦІЯ.json"), "w", encoding="utf-8") as ф:
            json.dump(квитанція, ф, ensure_ascii=False, indent=1)
        print("Квитанцію записано.")
    return 0


if __name__ == "__main__":
    sys.exit(головне())
