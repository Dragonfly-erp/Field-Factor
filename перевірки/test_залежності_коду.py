# -*- coding: utf-8 -*-
"""Ключ свіжості за справжніми залежностями (ПР-1).

1. Відбиток коду «Фактора поля» — лише модулі, які імпортує його обчислення: правка Планування його не змінює,
   правка рушія — змінює; Планування бачить і своє, і «Фактор поля».
2. Текстовий розбір імпортів не губить жодного імпорту, який бачить `ast` (лише ширший).
3. Відпечаток цін — за вмістом і відносним шляхом: той самий корінь, записаний інакше, — той самий відпечаток.
"""
import ast
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import залежності_коду as ЗК  # noqa: E402
from app.core.атоми import перерахунок as ПР  # noqa: E402


def _писати(пакет, відносний, текст):
    шлях = os.path.join(пакет, *відносний.split("/"))
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "w", encoding="utf-8", newline="") as ф:
        ф.write(текст)
    # Час змін на Windows може не зсунутись у межах одного тику — розмір теж міняємо в тестах нижче.
    return шлях


class ВідбитокЗаЗалежностями(unittest.TestCase):
    def setUp(self):
        self.пакет = tempfile.mkdtemp(prefix="ff-залежності-")
        self.addCleanup(shutil.rmtree, self.пакет, True)
        for відносний, текст in (
                ("app/__init__.py", ""), ("app/core/__init__.py", ""),
                ("app/core/атоми/__init__.py", ""),
                ("app/core/атоми/перерахунок.py", "def f():\n    from app.core.рушій import a\n    return a\n"),
                ("app/core/рушій/__init__.py", ""),
                ("app/core/рушій/a.py", "X = 1\n"),
                ("app/core/напрями/__init__.py", ""),
                ("app/core/напрями/api.py", "from . import гроші as ГР\n"),
                ("app/core/напрями/гроші.py", "Y = 1\n"),
                ("app/core/перерахунок_ланцюг.py", "import json\nФАЙЛ = 'еталон_03a.py'\n"),
                ("перевірки/еталон_03a.py", "E = 1\n"),
                ("app/core/планування_атлас.py", "from app.core import ззр\n"),
                ("app/core/ззр.py", "Z = 1\n"),
                ("перевірки/y0_factual_data_truth.py", "Y0 = 1\n"),
                ("docs/STATE.md", "стан\n"), ("tests/check.js", "//\n")):
            _писати(self.пакет, відносний, текст)

    def фп(self):
        return ПР.відпечаток_коду(self.пакет)

    def пл(self):
        return ПР.відпечаток_коду(self.пакет, область="планування")

    def test_правка_планування_не_робить_фактор_поля_застарілим(self):
        фп, пл = self.фп(), self.пл()
        _писати(self.пакет, "app/core/ззр.py", "Z = 22\n")
        self.assertEqual(self.фп(), фп)
        self.assertNotEqual(self.пл(), пл)

    def test_правка_рушія_змінює_обидва(self):
        фп, пл = self.фп(), self.пл()
        _писати(self.пакет, "app/core/рушій/a.py", "X = 22\n")
        self.assertNotEqual(self.фп(), фп)
        self.assertNotEqual(self.пл(), пл)

    def test_файл_за_іменем_і_y0_входять(self):
        фп = self.фп()
        _писати(self.пакет, "перевірки/еталон_03a.py", "E = 22\n")
        після = self.фп()
        self.assertNotEqual(після, фп)
        _писати(self.пакет, "перевірки/y0_factual_data_truth.py", "Y0 = 22\n")
        self.assertNotEqual(self.фп(), після)

    def test_документи_тести_й_кінці_рядків_не_змінюють(self):
        фп = self.фп()
        _писати(self.пакет, "docs/STATE.md", "стан і ще рядок\n")
        _писати(self.пакет, "tests/check.js", "// ще\n")
        _писати(self.пакет, "app/core/рушій/a.py", "X = 1\r\n")
        self.assertEqual(self.фп(), фп)

    def test_новий_модуль_що_вже_імпортується_помітний(self):
        _писати(self.пакет, "app/core/напрями/api.py", "from . import гроші as ГР\nfrom . import ціни\n")
        фп = self.фп()
        _писати(self.пакет, "app/core/напрями/ціни.py", "Ц = 1\n")
        self.assertNotEqual(self.фп(), фп)

    def test_параметри_й_таблиці_методу_входять(self):
        """Дані методу, а не лише .py: `params/` поруч із модулем замикання і таблиця ядра, названа в коді рядком."""
        _писати(self.пакет, "app/core/рушій/params/межі.json", '{"x": 1}')
        _писати(self.пакет, "app/core/рушій/a.py", "X = 1\nТАБЛИЦЯ = 'таблиця_методу.json'\n")
        _писати(self.пакет, "app/core/довідники/таблиця_методу.json", "[1]")
        _писати(self.пакет, "app/core/планування_params/інше.json", "[1]")
        фп = self.фп()
        _писати(self.пакет, "app/core/рушій/params/межі.json", '{"x": 22}')
        після_параметра = self.фп()
        self.assertNotEqual(після_параметра, фп)
        _писати(self.пакет, "app/core/довідники/таблиця_методу.json", "[1, 22]")
        після_таблиці = self.фп()
        self.assertNotEqual(після_таблиці, після_параметра)
        _писати(self.пакет, "app/core/планування_params/інше.json", "[1, 22]")
        self.assertEqual(self.фп(), після_таблиці, "дані поза замиканням не входять")

    def test_той_самий_код_той_самий_відбиток_з_іншим_написанням_кореня(self):
        відносний = os.path.relpath(self.пакет)
        self.assertEqual(ПР.відпечаток_коду(відносний), self.фп())


class СправжнійКод(unittest.TestCase):
    def test_фактор_поля_не_залежить_від_планування(self):
        фп = set(ЗК.файли(ЗК.ФАКТОР_ПОЛЯ))
        пл = set(ЗК.файли(ЗК.ПЛАНУВАННЯ))
        for модуль in ("app/core/планування_атлас.py", "app/core/ззр.py", "app/core/системи_захисту.py",
                       "app/core/матриця_ефективності.py", "app/core/вибір_захисту.py"):
            self.assertNotIn(модуль, фп)
            self.assertIn(модуль, пл)
        self.assertIn("перевірки/y0_factual_data_truth.py", фп)
        self.assertIn("app/core/рушій/напрями_екрана_03.py", фп)
        self.assertTrue(фп <= пл)
        self.assertNotIn("app/main.py", пл)

    def test_текстовий_розбір_ширший_за_ast(self):
        """Кожен імпорт, який бачить `ast`, текстовий розбір теж бачить (інакше — хибна свіжість)."""
        for ф in ЗК.файли(ЗК.ПЛАНУВАННЯ):
            if not ф.endswith(".py"):
                continue   # параметри й таблиці методу — дані, імпортів у них немає
            шлях = os.path.join(ЗК.КОРІНЬ_ПАКЕТА, *ф.split("/"))
            with open(шлях, "rb") as в:
                дерево = ast.parse(в.read())
            імена, _ = ЗК._імпорти(ЗК.КОРІНЬ_ПАКЕТА, os.path.normpath(шлях))
            пакет = ЗК._пакет_модуля(ЗК.КОРІНЬ_ПАКЕТА, шлях)
            for в in ast.walk(дерево):
                if isinstance(в, ast.Import):
                    for а in в.names:
                        if а.name.startswith("app."):
                            self.assertIn(а.name, імена, "%s: import %s" % (ф, а.name))
                elif isinstance(в, ast.ImportFrom):
                    if в.level:
                        if пакет is None:
                            continue
                        ч = пакет.split(".")
                        if в.level > 1:
                            ч = ч[:-(в.level - 1)]
                        основа = ".".join(ч + ([в.module] if в.module else []))
                    else:
                        основа = в.module or ""
                    if not основа.startswith("app"):
                        continue
                    self.assertIn(основа, імена, "%s: from %s" % (ф, основа))
                    for а in в.names:
                        if а.name != "*":
                            self.assertIn(основа + "." + а.name, імена, "%s: from %s import %s" % (ф, основа, а.name))


class ВідпечатокЦін(unittest.TestCase):
    def test_написання_кореня_не_змінює_відпечатку(self):
        from app.core.напрями import гроші as ГР
        корінь = tempfile.mkdtemp(prefix="ff-ціни-")
        self.addCleanup(shutil.rmtree, корінь, True)
        os.makedirs(os.path.join(корінь, "Г"))
        with open(os.path.join(корінь, "Г", "ціни.json"), "w", encoding="utf-8") as ф:
            json.dump([{"crop": "пшениця", "price_uah_t": 7000}], ф)
        абсолютний = ГР.відпечаток_джерел(корінь, "Г")
        self.assertEqual(ГР.відпечаток_джерел(os.path.relpath(корінь), "Г"), абсолютний)
        self.assertEqual(ГР.відпечаток_джерел(корінь + os.sep, "Г"), абсолютний)
        with open(os.path.join(корінь, "Г", "ціни.json"), "w", encoding="utf-8") as ф:
            json.dump([{"crop": "пшениця", "price_uah_t": 9500}], ф)
        self.assertNotEqual(ГР.відпечаток_джерел(корінь, "Г"), абсолютний)


if __name__ == "__main__":
    unittest.main()
