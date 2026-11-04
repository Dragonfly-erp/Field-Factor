# -*- coding: utf-8 -*-
"""Імпорт перевірених довідників Власника (04.11.2026) у пакети даних — лише копія й перетворення, оригінали не
змінюються. Запуск: python перевірки/імпорт_довідників_власника.py <тека з файлами>.

* `09_шкодочинні_обєкти.csv` → `пакети_даних/шкодочинні_обʼєкти/обʼєкти.csv` (канон: латина, EPPO, тип).
* «Бур'яни, хвороби, шкідники» (02.02.2026) → `пакети_даних/захист_ріпаку/основні_обʼєкти.csv` (усі культури).
* «Довідник ЗЗР» (30.01.2026), лист «Довідник» → `пакети_даних/довідник_ззр_2026-01-30/препарати.csv`.
Маніфести з SHA-256 оригіналів."""
import csv
import hashlib
import io
import json
import os
import re
import shutil
import sys

import openpyxl

РЕПО = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ПД = os.path.join(РЕПО, "пакети_даних")


def sha(шлях):
    with open(шлях, "rb") as ф:
        return hashlib.sha256(ф.read()).hexdigest()


def писати(шлях, поля, рядки):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with io.open(шлях, "w", encoding="utf-8", newline="") as ф:
        п = csv.DictWriter(ф, fieldnames=поля)
        п.writeheader()
        for р in рядки:
            п.writerow({к: ("" if р.get(к) is None else str(р.get(к)).strip()) for к in поля})


def _т(в):
    return re.sub(r"\s+", " ", str(в)).strip() if в is not None else ""


def головне(тека):
    вихід = {}
    # 1. Шкодочинні обʼєкти (канон).
    д = os.path.join(тека, "09_шкодочинні_обєкти.csv")
    ціль = os.path.join(ПД, "шкодочинні_обʼєкти")
    os.makedirs(ціль, exist_ok=True)
    shutil.copyfile(д, os.path.join(ціль, "обʼєкти.csv"))
    вихід["обʼєкти"] = {"файл": os.path.basename(д), "sha256": sha(д),
                        "рядків": sum(1 for _ in open(д, encoding="utf-8")) - 1}
    # 2. Основні обʼєкти за культурами.
    д = os.path.join(тека, "2026.02.02 Бур'яни, хвороби, шкідники.xlsx")
    кн = openpyxl.load_workbook(д, read_only=True, data_only=True)
    рядки = []
    ws = кн["Бур'яни"]
    категорія = None
    for р in ws.iter_rows(values_only=True):
        в = [_т(с) for с in р if с is not None and _т(с)]
        if not в or в[0].startswith("Основні"):
            continue
        if len(в) >= 2 and в[1] == "Latin name":
            категорія = в[0]
            continue
        if категорія and len(в) >= 2:
            рядки.append({"культура": "усі", "тип": "бурʼян", "категорія": категорія, "укр": в[0], "лат": в[1],
                          "код": в[2] if len(в) > 2 else "", "родина": в[3] if len(в) > 3 else ""})
    for лист, тип in (("Хвороби", "хвороба"), ("Шкідники", "шкідник")):
        культура = None
        for р in кн[лист].iter_rows(values_only=True):
            в = [_т(с) for с in р if с is not None and _т(с)]
            if not в or в[0].startswith("Основні"):
                continue
            if len(в) == 1:
                культура = в[0]
                continue
            if len(в) == 3:
                культура, в = в[0], в[1:]
            рядки.append({"культура": культура, "тип": тип, "категорія": "", "укр": в[0], "лат": в[1], "код": "",
                          "родина": ""})
    писати(os.path.join(ПД, "захист_ріпаку", "основні_обʼєкти.csv"),
           ["культура", "тип", "категорія", "укр", "лат", "код", "родина"], рядки)
    вихід["основні_обʼєкти"] = {"файл": os.path.basename(д), "sha256": sha(д), "рядків": len(рядки)}
    # 3. Довідник ЗЗР.
    д = os.path.join(тека, "2026.01.30 Довідник ЗЗР (1).xlsx")
    кн = openpyxl.load_workbook(д, read_only=True, data_only=True)
    рр = list(кн["Довідник"].iter_rows(values_only=True))
    поля = ["виробник", "група", "препарат", "спосіб_дії", "діюча_речовина", "форма", "пакування", "культура", "норма",
            "спектр", "обмеження"]
    дані = []
    for р in рр[4:]:
        в = [_т(с) for с in р[1:12]]
        if not any(в) or not в[2]:
            continue
        дані.append(dict(zip(поля, в)))
    ціль = os.path.join(ПД, "довідник_ззр_2026-01-30")
    писати(os.path.join(ціль, "препарати.csv"), поля, дані)
    вихід["довідник_ззр"] = {"файл": os.path.basename(д), "sha256": sha(д), "рядків": len(дані), "лист": "Довідник"}
    for папка, ключ in ((os.path.join(ПД, "шкодочинні_обʼєкти"), "обʼєкти"), (ціль, "довідник_ззр")):
        with io.open(os.path.join(папка, "маніфест.json"), "w", encoding="utf-8") as ф:
            json.dump({"джерело": вихід[ключ], "передано": "Власник, 04.11.2026 — перевірені дані",
                       "оригінал": "копія з теки завантажень Власника; оригінал не змінено"}, ф, ensure_ascii=False, indent=1)
    print(json.dumps(вихід, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    головне(sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser("~/Downloads"))
