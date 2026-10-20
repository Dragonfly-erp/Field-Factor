# -*- coding: utf-8 -*-
"""Реєстр контекстних механізмів — третій рівень глибини, ВИМКНЕНИЙ
(план атомів §10 крок 10; хендоф 20.10 §4.3; план робочого фактора, F4).

Серпневий реєстр (`docs/product/source/agroplace-2026-08/
FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md`) оголошує
16 сигналів і 90 названих механізмів. Тут він стає tracked даними
(`params/механізми_реєстр.json`): ідентифікатор, сигнал, роль, вихід, стан
відображення сили, позиція щодо жорстких воріт — **без власних чисел**.

ВИМКНЕНО. `УВІМКНЕНО = False`: реєстр не читається збирачем атомів,
тлумаченнями, полицями чи грошима. Сторожа
(`перевірки/test_механізми_реєстр.py`) це тримає: 90 записів, вимкнено,
жоден модуль розрахунку не імпортує реєстр. Вмикання — лише окремим GO
Власника з підписом сил.
"""

import json
import os
import re

УВІМКНЕНО = False
ДЖЕРЕЛО = os.path.join("docs", "product", "source", "agroplace-2026-08",
                       "FIELD_FACTOR_V1_CONTEXTUAL_MECHANISM_REGISTRY_2026-08-25.md")
ФАЙЛ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "params", "механізми_реєстр.json")


def розібрати(текст):
    """Markdown серпневого реєстру → записи механізмів за сигналами."""
    записи, сигнал, у_таблиці = [], None, False
    for рядок in текст.split("\n"):
        з = re.match(r"^## (\d+)\. `([A-Z0-9_]+)`", рядок)
        if з:
            сигнал, у_таблиці = {"номер": int(з.group(1)), "ключ": з.group(2)}, False
            continue
        if рядок.startswith("| mechanism_id"):
            у_таблиці = True
            continue
        if у_таблиці and not рядок.startswith("|"):
            у_таблиці = False
        if сигнал and у_таблиці and рядок.startswith("| `"):
            комірки = [к.strip() for к in рядок.strip().strip("|").split("|")]
            if len(комірки) < 5:
                continue
            чисто = lambda к: к.strip("`")
            записи.append({"mechanism_id": чисто(комірки[0]), "signal_key": сигнал["ключ"],
                           "signal_number": сигнал["номер"], "role": чисто(комірки[1]),
                           "output_contract": комірки[2], "force_mapping": чисто(комірки[3]),
                           "hard_gate_posture": комірки[4]})
    return записи


def побудувати(корінь_пакета):
    with open(os.path.join(корінь_пакета, ДЖЕРЕЛО), encoding="utf-8") as ф:
        записи = розібрати(ф.read())
    return {"schema": "fieldfactor.mechanism-registry/v1", "enabled": False,
            "source": ДЖЕРЕЛО.replace(os.sep, "/"),
            "signals": len({з["signal_key"] for з in записи}), "mechanisms": len(записи),
            "carries_no_numbers_of_its_own": True,
            "enabling_requires": "окремий GO Власника з підписом сил",
            "records": записи}


def прочитати():
    with open(ФАЙЛ, encoding="utf-8") as ф:
        return json.load(ф)


def стан():
    """Для екрана й журналу: реєстр є, вимкнений, скільки чого."""
    р = прочитати()
    return {"enabled": УВІМКНЕНО and р.get("enabled", False), "signals": р["signals"],
            "mechanisms": р["mechanisms"], "enabling_requires": р["enabling_requires"]}


if __name__ == "__main__":
    корінь = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    дані = побудувати(корінь)
    with open(ФАЙЛ, "w", encoding="utf-8", newline="\n") as ф:
        json.dump(дані, ф, ensure_ascii=False, indent=1)
        ф.write("\n")
    print("сигналів %d · механізмів %d · enabled=%s" % (дані["signals"], дані["mechanisms"], дані["enabled"]))
