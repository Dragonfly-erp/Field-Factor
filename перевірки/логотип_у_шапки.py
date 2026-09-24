# -*- coding: utf-8 -*-
"""Логотип Власника в шапці КОЖНОЇ сторінки продукту і у вкладці браузера.

До 24.09 три сторінки несли тимчасовий SVG-знак, а решта — жодного. Слово
Власника: скрізь має бути його логотип (той самий PNG, що в блоці колій).
Скрипт ідемпотентний: другий запуск нічого не міняє.

    <img class="знак" src="/web/логотип.png" alt="">   — у .шапка-ряд
    <link rel="icon" href="/web/знак.png">              — у <head>

Запуск:  python перевірки/логотип_у_шапки.py
"""
import io
import pathlib
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ТЕКА = pathlib.Path(__file__).resolve().parent.parent / "app" / "web"
СВГ = re.compile(r'\s*<svg class="знак"[\s\S]*?</svg>\s*', re.S)
IMG = '<img class="знак" src="/web/логотип.png" alt="">'
ICON = '<link rel="icon" type="image/png" href="/web/знак.png">'

змінено = []
for ф in sorted(ТЕКА.glob("*.html")):
    т = io.open(ф, encoding="utf-8").read()
    було = т
    if СВГ.search(т):
        т = СВГ.sub("\n    " + IMG + "\n    ", т, count=1)
    if 'class="шапка-ряд"' in т and IMG not in т:
        т = т.replace('<div class="шапка-ряд">', '<div class="шапка-ряд">\n    ' + IMG, 1)
    if ICON not in т and "<head>" in т:
        т = т.replace('<meta charset="utf-8">', '<meta charset="utf-8">\n' + ICON, 1)
    if т != було:
        io.open(ф, "w", encoding="utf-8").write(т)
        змінено.append(ф.name)
print("сторінок змінено %d: %s" % (len(змінено), ", ".join(змінено) or "—"))
лишилось = [ф.name for ф in ТЕКА.glob("*.html") if 'class="шапка-ряд"' in io.open(ф, encoding="utf-8").read()
            and IMG not in io.open(ф, encoding="utf-8").read()]
print("шапок без логотипа: %d %s" % (len(лишилось), лишилось or ""))
sys.exit(1 if лишилось else 0)
