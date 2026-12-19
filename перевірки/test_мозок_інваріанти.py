# -*- coding: utf-8 -*-
"""Інваріантні перевірки архітектури «мозку поля» (пп. 1, 8, 10 завдання Кроку 1):
  1) жоден новий модуль ядра (`app/core/мозок/**`, `app/core/лічильник_ядра/**`) не читає й не згадує
     приватну теку `робота/`, а в усьому `app/core/**` заборонено будь-які звернення до приватних підтек
     `робота/_*` та появу нових звернень до `робота/` понад заморожений спадок налаштувань десктопа;
  2) самоперевірка сторожа: штучний фрагмент коду з читанням `робота/...` гарантовано ловиться сканером;
  3) чистота рушія умов `app/core/мозок/рушій.py`: жодного агрономічного слова чи агрономічного порога в коді;
  4) модулі `app/core/мозок/` використовують живі `ротація_поля` / `ротація_господарства` і не імпортують мертвий `rotation.py`.
"""
from __future__ import annotations

import ast
import pathlib
import re
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
APP_CORE = КОРІНЬ / "app" / "core"

# Суворо заморожений перелік рядків старого десктопного встановлення/пакування (до Кроку 1), де ключ налаштувань
# десктопа мав значення за замовчуванням `"робота"`. Читачі `знання.sqlite` (`кухня_захисту`, `кухня_ротації`,
# `кухня_сівби`, `бюджет_сервер`, `ґрунт_як_є`, `прийом_прайсів_постачальника`, `звірка_препаратів`) переведені
# на явні змінні `FF_KNOWLEDGE_DB` / `FIELDFACTOR_WORK_ROOT` / `FF_PRIVATE_ROOT` і вилучені звідси.
_ЗАМОРОЖЕНИЙ_СПАДОК_ДЕСКТОПА = frozenset({
    "app/core/installation.py",
    "app/core/release_package.py",
    "app/core/settings.py",
    "app/core/state.py",
    "app/core/довідники/пакети/ефективність_записи.py",
    "app/core/звіт_збірка.py",
    "app/core/зовнішні_шляхи.py",
    "app/core/напрями/ціни.py",
    "app/core/склад_звіту.py",
})

_ПРИВАТНІ_ПІДТЕКИ_РОБОТИ_RE = re.compile(
    r"(^|[/\\])робота[/\\][A-Za-zА-ЯІЇЄҐа-яіїєґ0-9_.-]+",
    flags=re.IGNORECASE,
)
_ШЛЯХ_РОБОТИ_RE = re.compile(r"(^|[/\\])робота([/\\]|$)", flags=re.IGNORECASE)
# Вузький білий список точних назв колонок Excel/UI, що не є шляхом до приватної теки робота/.
_ДОЗВОЛЕНІ_НАЗВИ_КОЛОНОК_UI = frozenset({
    ("app/core/мозок/виконання_сезону.py", "робота"),
})

_ЗАБОРОНЕНІ_АГРО_СЛОВА_У_РУШІЇ = (
    "пшениц",
    "кукурудз",
    "соняшник",
    "ріпак",
    "соя",
    "горох",
    "гречк",
    "ячмін",
    "гербіцид",
    "фунгіцид",
    "інсектицид",
    "вапн",
    "меліорант",
    "азот",
    "фосфор",
    "калій",
    "сірк",
    "гумус",
    "кислотн",
    "посух",
    "спека",
    "післяді",
    "сівозмін",
    "урожай",
    "фао",
    "hrac",
    "frac",
    "irac",
    "книги",
    "грн/га",
    "т/га",
    "кг/га",
)


def знайти_звернення_до_роботи_в_ast(source_code: str, rel_path: str) -> list[str]:
    """Повертає список порушень, якщо Python-код містить рядкові літерали шляху `робота/`."""
    tree = ast.parse(source_code, filename=rel_path)
    знахідки: list[str] = []
    # Пропускаємо лише docstring модуля та функцій/класів
    docstring_nodes: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if (
                node.body
                and isinstance(node.body[0], ast.Expr)
                and isinstance(node.body[0].value, ast.Constant)
                and isinstance(node.body[0].value.value, str)
            ):
                docstring_nodes.add(id(node.body[0].value))

    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstring_nodes:
            s = node.value.strip()
            if (rel_path, s) in _ДОЗВОЛЕНІ_НАЗВИ_КОЛОНОК_UI and not _ПРИВАТНІ_ПІДТЕКИ_РОБОТИ_RE.search(s):
                continue
            if _ПРИВАТНІ_ПІДТЕКИ_РОБОТИ_RE.search(s) or _ШЛЯХ_РОБОТИ_RE.search(s):
                знахідки.append(f"{rel_path}:{getattr(node, 'lineno', '?')} -> {s!r}")
    return знахідки


class ТестІнваріантиМозку(unittest.TestCase):
    """Перевіряє відсутність читання `робота/` з `app/core` та предметну чистоту `рушій.py`."""

    def test_самоперевірка_сканера_ловить_читання_роботи(self):
        штучний_код = 'import pathlib\np = pathlib.Path("робота/_вхід/поле.json").read_text()\nq = "робота"\n'
        порушення = знайти_звернення_до_роботи_в_ast(штучний_код, "app/core/мозок/штучний.py")
        self.assertEqual(len(порушення), 2)

    def test_жоден_модуль_мозку_і_лічильника_не_читає_роботу_і_спадок_не_росте(self):
        порушення_нові: list[str] = []
        порушення_приватних_підтек: list[str] = []

        for py_file in sorted(APP_CORE.rglob("*.py")):
            rel = py_file.relative_to(КОРІНЬ).as_posix()
            src = py_file.read_text(encoding="utf-8")
            знахідки = знайти_звернення_до_роботи_в_ast(src, rel)
            if not знахідки:
                continue

            for z in знахідки:
                if _ПРИВАТНІ_ПІДТЕКИ_РОБОТИ_RE.search(z):
                    порушення_приватних_підтек.append(z)

            if rel.startswith(("app/core/мозок/", "app/core/лічильник_ядра/")):
                порушення_нові.extend(знахідки)
            elif rel not in _ЗАМОРОЖЕНИЙ_СПАДОК_ДЕСКТОПА:
                порушення_нові.extend(знахідки)

        self.assertEqual(
            порушення_приватних_підтек,
            [],
            f"Заборонено будь-які звернення до приватних підтек робота/_* у app/core: {порушення_приватних_підтек}",
        )
        self.assertEqual(
            порушення_нові,
            [],
            f"Виявлено заборонене читання теки робота/ у app/core: {порушення_нові}",
        )

    def test_рушій_умов_не_містить_жодного_агрономічного_слова_чи_порога(self):
        шлях_рушія = APP_CORE / "мозок" / "рушій.py"
        текст = шлях_рушія.read_text(encoding="utf-8")
        текст_нижн = текст.lower()

        знайдені_слова = [w for w in _ЗАБОРОНЕНІ_АГРО_СЛОВА_У_РУШІЇ if w in текст_нижн]
        self.assertEqual(
            знайдені_слова,
            [],
            f"У коді рушія умов виявлено предметні агрономічні терміни: {знайдені_слова}",
        )

        # Перевіряємо всі числові константи AST у `рушій.py`: дозволені лише загальноматематичні / календарні константи
        tree = ast.parse(текст, filename="рушій.py")
        дозволені_числа = {0, 1, 2, 10}
        дозволені_рядкові_десяткові = {"30.4375", "0.01"}
        підозрілі_числа: list[tuple[int, object]] = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
                if node.value not in дозволені_числа:
                    підозрілі_числа.append((getattr(node, "lineno", 0), node.value))
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "Decimal"
                and node.args
                and isinstance(node.args[0], ast.Constant)
                and isinstance(node.args[0].value, str)
            ):
                if node.args[0].value not in дозволені_рядкові_десяткові:
                    підозрілі_числа.append((getattr(node, "lineno", 0), node.args[0].value))

        self.assertEqual(
            підозрілі_числа,
            [],
            f"У коді рушія умов виявлено небажані числові константи: {підозрілі_числа}",
        )

    def test_мозок_не_імпортує_мертвий_rotation(self):
        for py_file in sorted((APP_CORE / "мозок").rglob("*.py")):
            tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=py_file.name)
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        self.assertNotIn("rotation", alias.name)
                elif isinstance(node, ast.ImportFrom):
                    mod = node.module or ""
                    self.assertNotEqual(mod, "app.core.rotation")
                    for alias in node.names:
                        self.assertNotEqual(alias.name, "rotation")

    def test_один_мозок_межа_без_причинності_і_старого_плану(self):
        """Варіант А («Один мозок»): граф транзитивних імпортів `app/core/мозок/**`
        (вкл. `посів_правила -> сівба_d1`) не дотягується до замороженої `причинність/`
        та старого шляху планування (`сівба_плану`, `проблеми_полів`, `планування_атлас`, `бюджет_сервер`)."""
        заборонені_фрагменти = (
            "app.core.причинність",
            "app.core.проблеми_полів",
            "app.core.планування_атлас",
            "app.core.бюджет_сервер",
            "app.core.сівба_плану",
        )
        # Існуючі зовнішні інструменти ядра E4 (їхню внутрішню реалізацію тут не обходимо,
        # тоді як весь `app.core.мозок.*`, `app.core.сівба_d1` і `app.core.напрями.*` обходяться повністю).
        інструменти_e4 = frozenset({
            "app.core.ротація_господарства",
            "app.core.ротація_поля",
            "app.core.живлення_книги",
            "app.core.liming",
        })
        visited: set[str] = set()
        path_map: dict[str, list[str]] = {}

        def dfs(mod_name: str, trail: list[str]) -> None:
            if mod_name in visited or mod_name in інструменти_e4:
                return
            p = КОРІНЬ / (mod_name.replace(".", "/") + ".py")
            if not p.exists():
                p_init = КОРІНЬ / mod_name.replace(".", "/") / "__init__.py"
                if not p_init.exists():
                    return
                p = p_init
            visited.add(mod_name)
            path_map[mod_name] = trail
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=mod_name)
            for n in ast.walk(tree):
                next_mods: list[str] = []
                if isinstance(n, ast.Import):
                    for a in n.names:
                        if a.name.startswith("app."):
                            next_mods.append(a.name)
                elif isinstance(n, ast.ImportFrom) and n.module and n.module.startswith("app."):
                    next_mods.append(n.module)
                    for a in n.names:
                        cand = f"{n.module}.{a.name}"
                        if (КОРІНЬ / (cand.replace(".", "/") + ".py")).exists():
                            next_mods.append(cand)
                for nm in next_mods:
                    dfs(nm, trail + [nm])

        for py_file in sorted((APP_CORE / "мозок").rglob("*.py")):
            rel_mod = "app.core.мозок." + py_file.relative_to(APP_CORE / "мозок").with_suffix("").as_posix().replace("/", ".")
            dfs(rel_mod, [rel_mod])

        порушення = [
            f"{m} (ланцюг: {' -> '.join(path_map[m])})"
            for m in sorted(visited)
            if any(m == bad or m.startswith(bad + ".") for bad in заборонені_фрагменти)
        ]
        self.assertEqual(
            порушення,
            [],
            f"Порушено межу «Одного мозку»: знайдено імпорт заморожених/старих модулів: {порушення}",
        )


if __name__ == "__main__":
    unittest.main()
