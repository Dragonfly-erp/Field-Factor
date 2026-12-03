# -*- coding: utf-8 -*-
"""Сторожа чисел бази знань (DEC-195 п. 3) · РЕЖИМ ЗВІТУ, без блокування.

ЩО ШУКАЄ. Агрономічні числові літерали в коді розвʼязувачів і методів `app/core`: «Фактор поля», планування,
живлення, вапнування, захист, сівба, бюджет (перелік модулів — `ОБЛАСТІ` нижче). Правило архітектури знань:
«жодного агрономічного числа в коді розвʼязувача» — програма бере числа лише з бази, за кодом запису. Знайдене тут —
основа переведення розвʼязувачів на базу після GO-2; червоне поки НЕ вмикається (код виходу завжди 0).

ЧОГО НЕ РАХУЄ (окремі кошики, не агрономічні):
  * 0, 1, −1 (і 0.0, 1.0);
  * індекси й межі зрізів (`x[2]`, `x[:3]`);
  * технічні аргументи: знаки округлення `round(x, 2)`, `range(…)`, порівняння з `len(…)`, `indent=`, `ліміт=`
    тощо, коди виходу;
  * фізичні сталі й перетворення одиниць: 10ⁿ при множенні/діленні (%, кг↔т, м²↔га, мг↔г), 60 / 24 / 3600 / 365,
    стехіометрія (CaO→CaCO₃ 1,7848; MgO→CaCO₃ 2,4833; P₂O₅↔P, K₂O↔K, еквівалентні маси Ca/Mg/K/Na), 273,15, π;
  * роки й номери версій (1900–2100 і числа в присвоєннях `ВЕРСІЯ`, `version`, `schema`).
Окремо від літералів: запасні значення `.get(ключ, число)` (число вже має ключ у даних чи параметрах, але в коді
лишається запасне) і перелік файлів `params/*.json` та звернень до бази (`довідники`), які модуль уже читає.

ВПЛИВ. Бал літерала: стала модуля +3 · типове значення аргументу функції +2 · поріг у порівнянні +2 · коефіцієнт у
множенні/діленні +1 · таблиця чисел у коді (≥ 3 числа в одному словнику чи списку) +2 · агрономічне слово в рядку
(норма, поріг, межа, урожай, азот, ціна, доза…) +2 · «неокругле» значення (0,35; 1626) +1.

Запуск:
  runtime/python.exe -X utf8 перевірки/база_числа.py
  runtime/python.exe -X utf8 перевірки/база_числа.py --докладно          # усі літерали за модулями
  runtime/python.exe -X utf8 перевірки/база_числа.py --json <файл>      # машинний звіт
"""
from __future__ import annotations

import argparse
import ast
import glob
import json
import math
import os
import re
import sys

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ЯДРО = os.path.join(КОРІНЬ, "app", "core")

# Область → шаблони модулів відносно app/core. Модуль потрапляє в першу область, що його назвала.
ОБЛАСТІ = {
    "Фактор поля": ["фактор_поля/*.py", "висновки.py", "проблеми_полів.py", "фактор_господарства.py", "інсайти.py",
                    "відгук_ґрунту.py", "атрибуція_сил.py", "причинність/*.py", "рушій/*.py", "атоми/*.py",
                    "водний_баланс.py", "нормальний_рік.py", "посушливість.py", "чутливість_погоди.py",
                    "стабільність.py", "stability.py", "productivity.py", "індекс_урожаю.py"],
    "Планування": ["планування_атлас.py", "контракт_планування.py", "комплект_плану.py", "обробіток_плану.py",
                   "ротація_господарства.py", "ротація_поля.py", "rotation.py", "робоча_черга.py"],
    "Живлення": ["живлення_зон.py", "живлення_плану.py", "cation_balance.py", "norms.py", "rx.py",
                 "ґрунт_зони.py", "зонування_ґрунту.py"],  # report_norm.py — вигляд звіту (PDF), не метод
    "Вапнування": ["liming.py"],
    "Захист": ["вибір_захисту.py", "захист_*.py", "ззр.py", "програми_захисту.py", "системи_захисту.py",
               "потреби_захисту.py", "матриця_ефективності.py", "післядія.py"],
    "Сівба": ["напрями/*.py", "сівба_плану.py", "модель_строку.py", "гібрид_поля.py"],
    "Бюджет": ["money.py", "загальні_витрати.py", "canonical_money_ledger.py", "ціни_схема.py", "бюджет_сервер.py"],
    # Кухня методу (К.1): оператори МКК — лише форма; агрономічних чисел тут бути не може.
    "Кухня": ["кухня/*.py"],
}

# Храповик (план ред. 5, К.1): кількість агрономічних літералів модуля не росте. Базова лінія — у Git.
ХРАПОВИК = os.path.join(КОРІНЬ, "перевірки", "база_числа_храповик.json")

ТЕХНІЧНІ_ВИКЛИКИ = {"round", "range", "enumerate", "sleep", "exit", "zfill", "rjust", "ljust", "center", "split",
                    "rsplit", "splitlines", "int", "islice", "head", "tail", "nlargest", "nsmallest", "most_common",
                    "pop", "insert", "seek", "read", "readline", "repeat", "format", "isclose", "hexdigest",
                    "quantize",
                    # вигляд: PDF, PNG, графіки — координати, шрифти, кольори
                    "cell", "multi_cell", "set_font", "set_xy", "set_x", "set_y", "rect", "line", "text", "image",
                    "ln", "set_fill_color", "set_draw_color", "set_text_color", "set_line_width", "set_margins",
                    "set_auto_page_break", "add_page", "figure", "subplots", "savefig", "plot", "scatter", "imshow",
                    "set_size_inches", "resize", "thumbnail", "paste", "crop", "new", "ellipse", "polygon",
                    "rectangle", "truetype", "Font", "add_font", "set_title", "annotate", "bar", "barh", "hist",
                    "fill_between", "axhline", "axvline", "set_xlim", "set_ylim", "colorbar", "arc", "point"}
ТЕХНІЧНІ_КЛЮЧІ = {"ndigits", "indent", "maxsplit", "limit", "ліміт", "зсув", "offset", "start", "timeout", "protocol",
                  "max_workers", "retries", "spaces", "знаків", "rel_tol", "abs_tol", "level", "depth", "width",
                  "height", "dpi", "fontsize", "linewidth", "zorder", "alpha", "decimals", "точність", "округлення",
                  "figsize", "size", "lw", "pad", "quality", "markersize", "s", "x", "y", "w", "h", "fill", "outline",
                  "prec"}
# Технічні сталі за іменем (рецензія К.1, п. 7): межа перебору валідатора тощо — не агрономія.
ТЕХНІЧНІ_ІМЕНА = {"МАКС_АТОМІВ_ПЕРЕБОРУ", "ПІВ",
                  # бюджет_сервер (рецензія К.8, п. 4): межа запису числа JavaScript, частин підстави, допуск показу
                  "JS_МЕЖА_ЕКСПОНЕНТИ", "ЧАСТИН_ПІДСТАВИ", "ДОПУСК_РЕШТИ_ГРН_ГА",
                  # планування_атлас (ЗАХ-Р-16): схожість написання назви речовини в прайсі — звірка тексту, не агрономія
                  "СХОЖІСТЬ_НАПИСУ",
                  # ротація_господарства (ворота (в2), 02.12): місяців у році — календарне кодування «рік × 12 + місяць»
                  "МІСЯЦІВ_У_РОЦІ"}
# Число рядком у десятковому конструкторі — теж літерал: `Decimal("0.35")`, `D("0.35")`.
ДЕСЯТКОВІ = {"Decimal", "D", "десяткове"}
ВЕРСІЯ_ІМ = re.compile(r"(?i)(верс|version|schema|схема|_v\d|ревізі|revision)")
АГРО_СЛОВА = re.compile(
    r"(?i)(норм|поріг|порог|меж|стел|урожа|азот|фосфор|калі|сірк|магн|кальц|\bph\b|_ph|кислот|доз|ціна|цін|грн|"
    r"т_га|т/га|кг|ц_га|густот|насін|висів|строк|днів|опад|темпер|гумус|єко|cec|бал|ризик|втрат|ефект|окуп|"
    r"вологі|запас|ґрунт|сівоз|попередн|шкідн|бурʼ|бур'|хвороб|фунгі|гербі|інсект|щільн|маса|шар|коеф|вага|"
    r"частк|відсот|margin|yield|rate|threshold|price|dose)")
ОДИНИЦІ = {10, 100, 1000, 10000, 100000, 1000000, 1e-1, 1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 60, 24, 3600, 86400, 365,
           365.25, 366, 7, 1024}
ІМ_ОДИНИЦЬ = re.compile(r"(?i)(шкал[аи]_|scale|одиниц|перерах|множник_одиниц|unit)")
ФІЗИКА = [273.15, 9.81, 9.80665, math.pi, math.e, 1.7848, 2.4833, 0.4364, 2.2915, 0.8301, 1.2046, 4.427, 0.2259,
          1.2159, 1.6583, 20.04, 12.15, 39.1, 39.098, 22.99, 40.08, 24.305, 24.31, 56.08, 40.3, 100.09, 0.7147,
          0.603, 1.399, 1.348, 0.5603, 6.25,
          # мг/кг на 1 мекв/100 г (еквівалентна маса × 10): Ca, Mg, K, Na
          200.39, 200.4, 121.53, 121.5, 390.98, 391.0, 229.9, 229.9]
ТОЧНІСТЬ = 1e-5  # менші за модулем значення — технічні допуски (eps), не агрономія


def _фізика(з):
    return any(abs(з - ф) <= 1e-4 * max(1.0, abs(ф)) for ф in ФІЗИКА)


def модулі():
    """[(область, відносний шлях)] без повторів."""
    бачені, вихід = set(), []
    for обл, шаблони in ОБЛАСТІ.items():
        for ш in шаблони:
            for ф in sorted(glob.glob(os.path.join(ЯДРО, ш))):
                в = os.path.relpath(ф, КОРІНЬ).replace("\\", "/")
                if в in бачені or os.path.basename(ф) == "__init__.py":
                    continue
                бачені.add(в)
                вихід.append((обл, в))
    return вихід


def _батьки(дерево):
    б = {}
    for в in ast.walk(дерево):
        for д in ast.iter_child_nodes(в):
            б[д] = в
    return б


def _імя_виклику(в):
    ф = в.func
    return ф.attr if isinstance(ф, ast.Attribute) else (ф.id if isinstance(ф, ast.Name) else "")


def _порядок(словник):
    """Словник «рядок → 0/1…N» з послідовних цілих — порядок сортування чи показу."""
    значення = [з.value for з in словник.values if isinstance(з, ast.Constant)]
    if len(значення) != len(словник.values) or len(значення) < 3:
        return False
    if not all(type(з) is int for з in значення):
        return False
    if not all(isinstance(к, ast.Constant) and isinstance(к.value, str) for к in словник.keys):
        return False
    різні = sorted(set(значення))
    return різні[0] in (0, 1) and різні == list(range(різні[0], різні[0] + len(різні)))


_ЧИСЛІВНИКИ = {}


def _у_числівнику(в, батьки):
    """Чи лежить вузол у функції, що вибирає мовну форму числівника (є і `% 10`, і `% 100`)."""
    ф = в
    while ф is not None and not isinstance(ф, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
        ф = батьки.get(ф)
    if ф is None:
        return False
    if ф not in _ЧИСЛІВНИКИ:
        дільники = {у.right.value for у in ast.walk(ф) if isinstance(у, ast.BinOp) and isinstance(у.op, ast.Mod)
                    and isinstance(у.right, ast.Constant)}
        _ЧИСЛІВНИКИ[ф] = {10, 100} <= дільники
    return _ЧИСЛІВНИКИ[ф]


def _цілі(присвоєння):
    if isinstance(присвоєння, ast.Assign):
        цілі = присвоєння.targets
    elif isinstance(присвоєння, (ast.AnnAssign, ast.AugAssign)):
        цілі = [присвоєння.target]
    else:
        return []
    імена = []
    for ц in цілі:
        for в in ast.walk(ц):
            if isinstance(в, ast.Name):
                імена.append(в.id)
            elif isinstance(в, ast.Attribute):
                імена.append(в.attr)
    return імена


def класифікувати(вузол, батьки):
    """(кошик, ознаки впливу). Кошики: агро · запасне · нуль_один · індекс · технічне · одиниці · версія."""
    з = вузол.value
    знак = 1
    в = вузол
    б = батьки.get(в)
    if isinstance(б, ast.UnaryOp) and isinstance(б.op, ast.USub):
        знак, в, б = -1, б, батьки.get(б)
    значення = знак * з
    if значення in (0, 1, -1):
        return "нуль_один", []
    # індекс / зріз
    п, нащадок = б, в
    while п is not None:
        if isinstance(п, ast.Subscript) and нащадок is п.slice:
            return "індекс", []
        if isinstance(п, ast.Slice):
            нащадок, п = п, батьки.get(п)
            continue
        if isinstance(п, ast.Tuple) and isinstance(батьки.get(п), ast.Subscript):
            нащадок, п = п, батьки.get(п)
            continue
        break
    # версії, роки й дати числом (20261026)
    if isinstance(з, int) and (1900 <= abs(з) <= 2100 or 19000101 <= abs(з) <= 21001231):
        return "версія", []
    # колір (R, G, B[, A]) — вигляд, не агрономія
    if isinstance(б, (ast.Tuple, ast.List)) and len(б.elts) in (3, 4) and all(
            isinstance(е, ast.Constant) and type(е.value) is int and 0 <= е.value <= 255 for е in б.elts) \
            and any(е.value > 1 for е in б.elts):
        return "технічне", []
    # мовні форми числівників («2 поля», «5 полів»): функція з n % 10 і n % 100
    if isinstance(з, int) and abs(з) in (2, 3, 4, 5, 11, 12, 13, 14, 20) and _у_числівнику(в, батьки):
        return "технічне", []
    інструкція = в
    while інструкція in батьки and not isinstance(інструкція, ast.stmt):
        інструкція = батьки[інструкція]
    цілі = _цілі(інструкція)
    if any(ВЕРСІЯ_ІМ.search(ц) for ц in цілі):
        return "версія", []
    if any(ц in ТЕХНІЧНІ_ІМЕНА for ц in цілі):
        return "технічне", []
    # середина проміжку (а + б) / 2 — технічне
    if isinstance(б, ast.BinOp) and isinstance(б.op, ast.Div) and в is б.right and значення == 2 \
            and isinstance(б.left, ast.BinOp) and isinstance(б.left.op, ast.Add):
        return "технічне", []
    if isinstance(б, ast.keyword) and б.arg and ВЕРСІЯ_ІМ.search(б.arg):
        return "версія", []
    if isinstance(б, ast.Dict) and в in б.values:
        к = б.keys[б.values.index(в)]
        if isinstance(к, ast.Constant) and isinstance(к.value, str) and ВЕРСІЯ_ІМ.search(к.value):
            return "версія", []
    if isinstance(б, ast.Dict) and в in б.keys:
        return "індекс", []  # числовий ключ словника — місце в таблиці, не величина
    if isinstance(б, ast.Dict) and в in б.values and _порядок(б):
        return "індекс", []  # {"назва": 0, "назва": 1, "назва": 2} — порядок показу, не величина
    # технічні аргументи
    if isinstance(б, ast.keyword) and (б.arg or "") in ТЕХНІЧНІ_КЛЮЧІ:
        return "технічне", []
    if isinstance(б, ast.Call) and в in б.args:
        ім = _імя_виклику(б)
        if ім in ТЕХНІЧНІ_ВИКЛИКИ and (ім != "round" or б.args.index(в) >= 1):
            return "технічне", []
    if isinstance(б, ast.Compare):
        сторони = [б.left] + list(б.comparators)
        if any(isinstance(с, ast.Call) and _імя_виклику(с) in ("len", "count") for с in сторони):
            return "технічне", []
    if isinstance(б, ast.BinOp) and isinstance(б.op, ast.Mod) and в is б.right:
        return "технічне", []  # n % 10, n % 100 — цифри числа, парність
    if isinstance(значення, float) and 0 < abs(значення) < ТОЧНІСТЬ:
        return "технічне", []
    # одиниці й фізичні сталі
    if isinstance(б, ast.BinOp) and isinstance(б.op, (ast.Mult, ast.Div, ast.FloorDiv, ast.Pow)):
        if abs(значення) in ОДИНИЦІ:
            return "одиниці", []
    if abs(значення) in ОДИНИЦІ and abs(значення) >= 10 and any(ІМ_ОДИНИЦЬ.search(ц) for ц in цілі):
        return "одиниці", []
    if _фізика(abs(значення)) and (isinstance(значення, float) or abs(значення) > 3):
        return "одиниці", []
    # запасне значення .get(ключ, число)
    if isinstance(б, ast.Call) and _імя_виклику(б) in ("get", "setdefault") and len(б.args) >= 2 and в is б.args[1]:
        return "запасне", []
    ознаки = []
    if isinstance(інструкція, (ast.Assign, ast.AnnAssign)) and isinstance(батьки.get(інструкція), ast.Module):
        ознаки.append("стала_модуля")
    п = б
    while п is not None and not isinstance(п, ast.stmt):
        if isinstance(п, ast.arguments):
            ознаки.append("типове_аргументу")
            break
        п = батьки.get(п)
    if isinstance(б, ast.Compare):
        ознаки.append("поріг")
    if isinstance(б, ast.BinOp):
        ознаки.append("коефіцієнт")
    for контейнер in (б, батьки.get(б)):
        if isinstance(контейнер, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
            елементи = контейнер.values if isinstance(контейнер, ast.Dict) else контейнер.elts
            if sum(1 for е in елементи if isinstance(е, ast.Constant) and isinstance(е.value, (int, float))
                   and not isinstance(е.value, bool)) >= 3:
                ознаки.append("таблиця")
                break
    return "агро", ознаки


def _неокругле(з):
    з = abs(з)
    if isinstance(з, int):
        return з % 10 != 0 and з > 12
    return round(з, 1) != з or (з > 10 and з % 5 != 0)


ВАГИ = {"стала_модуля": 3, "типове_аргументу": 2, "поріг": 2, "коефіцієнт": 1, "таблиця": 2}


class _Десяткові(ast.NodeTransformer):
    """`Decimal("0.35")`, `D("0.35")` → літерал 0,35 на місці виклику: класифікується як число в тому самому
    місці коду (рецензія К.1, п. 7)."""

    def visit_Call(self, вузол):
        self.generic_visit(вузол)
        if _імя_виклику(вузол) in ДЕСЯТКОВІ and len(вузол.args) == 1 and isinstance(вузол.args[0], ast.Constant) \
                and isinstance(вузол.args[0].value, str):
            т = вузол.args[0].value.strip()
            try:
                число = int(т) if re.fullmatch(r"[+-]?\d+", т) else float(т)
            except ValueError:
                return вузол
            if число < 0:
                return ast.copy_location(ast.UnaryOp(op=ast.USub(), operand=ast.copy_location(
                    ast.Constant(value=-число), вузол)), вузол)
            return ast.copy_location(ast.Constant(value=число), вузол)
        return вузол


_КОД_КУХНІ = re.compile(r"^ЯЄ-[^\W\d_]+-\d+")


class _КухняЯкЄ(ast.NodeTransformer):
    """Число коду, загорнуте в читача кухні «як є в коді» (`_я("ЯЄ-ЖИВ-273", 2)`, `КЗ.значення("ЯЄ-ЗАХ-019", 3)`;
    Р5-3, коміт (а) ланки), → той самий літерал на місці виклику: класифікується в тому самому місці коду, що й до
    обгортки (`round(x, _я(…, 2))` — технічне, `/ _я(…, 10000)` — одиниці). Обгортка число не додає й не прибирає:
    храповик бачить ту саму кількість, а переведення числа в базу — коміт (б), коли літерал зникає з коду."""

    def visit_Call(self, вузол):
        self.generic_visit(вузол)
        а = вузол.args
        if len(а) >= 2 and isinstance(а[0], ast.Constant) and isinstance(а[0].value, str) \
                and _КОД_КУХНІ.match(а[0].value):
            return ast.copy_location(а[1], вузол)
        return вузол


def сканувати(шлях):
    """Літерали одного модуля: dict(літерали=[…], кошики={…}, параметри=[…], база=bool)."""
    with open(шлях, encoding="utf-8-sig") as ф:
        текст = ф.read()
    дерево = _КухняЯкЄ().visit(_Десяткові().visit(ast.parse(текст)))
    рядки = текст.splitlines()
    батьки = _батьки(дерево)
    кошики = dict(агро=0, запасне=0, нуль_один=0, індекс=0, технічне=0, одиниці=0, версія=0)
    літерали, запасні = [], []
    for в in ast.walk(дерево):
        if not (isinstance(в, ast.Constant) and isinstance(в.value, (int, float)) and not isinstance(в.value, bool)):
            continue
        if isinstance(в.value, float) and (math.isnan(в.value) or math.isinf(в.value)):
            continue
        кошик, ознаки = класифікувати(в, батьки)
        кошики[кошик] += 1
        if кошик not in ("агро", "запасне"):
            continue
        рядок = рядки[в.lineno - 1].strip() if в.lineno - 1 < len(рядки) else ""
        знак = -1 if isinstance(батьки.get(в), ast.UnaryOp) and isinstance(батьки[в].op, ast.USub) else 1
        запис = dict(рядок=в.lineno, значення=знак * в.value, контекст=рядок[:140])
        if кошик == "запасне":
            запасні.append(запис)
            continue
        бал = sum(ВАГИ[о] for о in ознаки) + (2 if АГРО_СЛОВА.search(рядок) else 0) + (1 if _неокругле(в.value) else 0)
        запис.update(бал=бал, ознаки=ознаки)
        літерали.append(запис)
    параметри = sorted(set(re.findall(r"[\w\-]+\.json", текст)) & ВІДОМІ_ПАРАМЕТРИ)
    база = bool(re.search(r"from\s+app\.core\.довідники|довідники\s+import|from\s+\.\.?довідники|сховище\.|"
                          r"parameter_authority|from\s+\.+\s*import\s+[^\n]*довідники", текст))
    return dict(літерали=літерали, запасні=запасні, кошики=кошики, параметри=параметри, база=база)


ВІДОМІ_ПАРАМЕТРИ = {os.path.basename(ф) for ф in glob.glob(os.path.join(ЯДРО, "**", "*.json"), recursive=True)
                    if os.sep + "засів" + os.sep not in ф}


def звіт(вибрані=None):
    рядки = []
    for обл, в in модулі():
        if вибрані and not any(с in в for с in вибрані):
            continue
        р = сканувати(os.path.join(КОРІНЬ, в))
        р.update(область=обл, модуль=в)
        р["літерали"].sort(key=lambda л: (-л["бал"], л["рядок"]))
        рядки.append(р)
    return рядки


def найвпливовіші(рядки, топ=15):
    """Рядки коду з найвищим балом: літерали одного рядка — один запис (бал — найвищий у рядку)."""
    групи = {}
    for р in рядки:
        for л in р["літерали"]:
            к = (р["модуль"], л["рядок"])
            г = групи.setdefault(к, dict(бал=0, значення=[], ознаки=[], контекст=л["контекст"]))
            г["бал"] = max(г["бал"], л["бал"])
            г["значення"].append(л["значення"])
            г["ознаки"] += [о for о in л["ознаки"] if о not in г["ознаки"]]
    порядок = sorted(групи.items(), key=lambda п: (-п[1]["бал"], -len(п[1]["значення"]), п[0]))
    return [(г["бал"], м, н, г["значення"], г["ознаки"], г["контекст"]) for (м, н), г in порядок[:топ]]


def _число(з):
    return ("%g" % з).replace(".", ",") if isinstance(з, float) else str(з)


def друк(рядки, докладно=False, топ=15):
    print("# Сторожа чисел · режим звіту (не блокує)\n")
    print("| Область | Модулів | Агрономічних літералів | з них бал ≥ 5 | Запасні `.get` | Виключено (0/1 · індекси · "
          "техн. · одиниці · версії) | Модулів, що читають params / базу |")
    print("|---|---:|---:|---:|---:|---|---:|")
    for обл in ОБЛАСТІ:
        м = [р for р in рядки if р["область"] == обл]
        if not м:
            continue
        к = {к: sum(р["кошики"][к] for р in м) for к in м[0]["кошики"]}
        print("| %s | %d | %d | %d | %d | %d · %d · %d · %d · %d | %d / %d |" % (
            обл, len(м), к["агро"], sum(1 for р in м for л in р["літерали"] if л["бал"] >= 5), к["запасне"],
            к["нуль_один"], к["індекс"], к["технічне"], к["одиниці"], к["версія"],
            sum(1 for р in м if р["параметри"]), sum(1 for р in м if р["база"])))
    всього = sum(р["кошики"]["агро"] for р in рядки)
    print("\nУсього агрономічних літералів: %d у %d модулях; запасних `.get`: %d.\n"
          % (всього, sum(1 for р in рядки if р["кошики"]["агро"]), sum(р["кошики"]["запасне"] for р in рядки)))
    print("## За модулями (найбільші)\n")
    print("| Область | Модуль | Агро | бал ≥ 5 | Запасні | Читає params | База | Приклади (рядок: значення) |")
    print("|---|---|---:|---:|---:|---|---|---|")
    for р in sorted(рядки, key=lambda р: -р["кошики"]["агро"]):
        if not р["кошики"]["агро"] and not докладно:
            continue
        приклади = ", ".join("%d: %s" % (л["рядок"], _число(л["значення"])) for л in р["літерали"][:4])
        print("| %s | `%s` | %d | %d | %d | %s | %s | %s |" % (
            р["область"], р["модуль"].replace("app/core/", ""), р["кошики"]["агро"],
            sum(1 for л in р["літерали"] if л["бал"] >= 5), р["кошики"]["запасне"],
            ", ".join(р["параметри"]) or "—", "так" if р["база"] else "—", приклади or "—"))
    print("\n## Найвпливовіші (топ %d за балом)\n" % топ)
    print("| Бал | Модуль:рядок | Значення | Ознаки | Рядок коду |")
    print("|---:|---|---:|---|---|")
    for б, м, н, значення, ознаки, контекст in найвпливовіші(рядки, топ):
        print("| %d | `%s:%d` | %s | %s | `%s` |" % (б, м.replace("app/core/", ""), н,
                                                  "; ".join(_число(з) for з in значення[:6]) +
                                                  (" … (%d)" % len(значення) if len(значення) > 6 else ""),
                                                  " · ".join(ознаки) or "—",
                                                  контекст.replace("|", "\\|").replace("`", "'")))
    if докладно:
        for р in рядки:
            if not р["літерали"]:
                continue
            print("\n### %s · %s\n" % (р["область"], р["модуль"]))
            for л in sorted(р["літерали"], key=lambda л: л["рядок"]):
                print("- %d: %s (бал %d) — `%s`" % (л["рядок"], _число(л["значення"]), л["бал"],
                                                     л["контекст"].replace("`", "'")))
    print("\nРежим звіту: червоне не вмикається; код виходу 0.")


def лічби(рядки):
    """{модуль: агрономічних літералів + запасних `.get(ключ, N)`} — величина храповика (рецензія К.1, п. 7)."""
    return {р["модуль"]: р["кошики"]["агро"] + р["кошики"].get("запасне", 0) for р in рядки}


def оновити_вниз(рядки, шлях=ХРАПОВИК):
    """Підтягнути базову лінію лише вниз: модуль, де літералів поменшало, отримує нову межу; зростання не
    записується ніколи. → [(модуль, було, стало)]."""
    with open(шлях, encoding="utf-8") as ф:
        дані = json.load(ф)
    база = дані["модулі"]
    зараз = лічби(рядки)
    змінено = [(м, б, зараз[м]) for м, б in sorted(база.items()) if м in зараз and зараз[м] < б]
    if змінено:
        for м, _, н in змінено:
            база[м] = н
        with open(шлях, "w", encoding="utf-8", newline="\n") as ф:
            json.dump(dict(дані, модулі=dict(sorted(база.items()))), ф, ensure_ascii=False, indent=1)
            ф.write("\n")
    return змінено


def храповик(рядки, шлях=ХРАПОВИК):
    """Порівняння з базовою лінією: → (зросли [(модуль, було, стало)], зменшились [...]). Новий модуль — «було 0»."""
    with open(шлях, encoding="utf-8") as ф:
        база = json.load(ф)["модулі"]
    зараз = лічби(рядки)
    зросли = [(м, база.get(м, 0), н) for м, н in sorted(зараз.items()) if н > база.get(м, 0)]
    зменшились = [(м, б, зараз.get(м, 0)) for м, б in sorted(база.items()) if зараз.get(м, 0) < б]
    return зросли, зменшились


def записати_храповик(рядки, шлях=ХРАПОВИК):
    with open(шлях, "w", encoding="utf-8", newline="\n") as ф:
        json.dump({"про": "Храповик сторожі чисел (план ред. 5, К.1): агрономічних літералів у модулі не більше, ніж "
                          "тут. Зменшилось — оновити `--записати-храповик` тим самим комітом; зросло — число в базу "
                          "знань, не в код (DEC-195 п. 3).",
                   "модулі": dict(sorted(лічби(рядки).items()))}, ф, ensure_ascii=False, indent=1)
        ф.write("\n")


def головне(argv=None):
    п = argparse.ArgumentParser(description="Сторожа чисел бази знань · режим звіту")
    п.add_argument("--докладно", action="store_true", help="усі агрономічні літерали за модулями")
    п.add_argument("--модуль", action="append", help="лише модулі, шлях яких містить цей рядок")
    п.add_argument("--топ", type=int, default=15)
    п.add_argument("--json", help="записати машинний звіт у файл")
    п.add_argument("--храповик", action="store_true", help="червоне, якщо в модулі агрономічних літералів побільшало")
    п.add_argument("--записати-храповик", action="store_true", help="записати базову лінію храповика (уся заново)")
    п.add_argument("--оновити", action="store_true", help="підтягнути базову лінію лише вниз")
    а = п.parse_args(argv)
    рядки = звіт(а.модуль)
    if а.записати_храповик:
        записати_храповик(рядки)
        print("храповик записано: %d модулів, %d літералів" % (len(рядки), sum(лічби(рядки).values())))
        return 0
    if а.оновити and not а.храповик:
        for м, б, н in оновити_вниз(рядки):
            print("менше   %s: %d → %d — базову лінію підтягнуто" % (м, б, н))
        return 0
    if а.храповик:
        зросли, _ = храповик(рядки)
        for м, б, н in зросли:
            print("ЗРОСЛО  %s: %d → %d — число в базу знань, не в код" % (м, б, н))
        if not зросли and not а.модуль:
            # Зелено — зменшення підтягується автоматично (лише вниз).
            for м, б, н in оновити_вниз(рядки):
                print("менше   %s: %d → %d — базову лінію підтягнуто" % (м, б, н))
        print("храповик: %s" % ("ЧЕРВОНО" if зросли else "зелено"))
        return 1 if зросли else 0
    друк(рядки, а.докладно, а.топ)
    if а.json:
        with open(а.json, "w", encoding="utf-8") as ф:
            json.dump(рядки, ф, ensure_ascii=False, indent=1)
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(головне())
