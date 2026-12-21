# -*- coding: utf-8 -*-
"""Хвиля 16: чистота UI картки поля, «Що-якщо», VRA та спільних підписів кабінету."""
from __future__ import annotations

import importlib.util
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent.parent
W16_FILES = ("cabinet-common.js", "field-card-brain.js", "field-card-whatif.js", "vra.php", "planning-nutrition.js")


def _завантажити_сканер():
    шлях = КОРІНЬ / "перевірки" / "сканер_сторінок_планування.py"
    spec = importlib.util.spec_from_file_location("ff_plan_scanner_w16", шлях)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _тека_сайту_для_тесту() -> Path | None:
    for кандидат in (
        КОРІНЬ.parent / "FieldFactor_сайт_Antigravity" / "код",
        КОРІНЬ.parent / "FieldFactor_сайт" / "код",
    ):
        if кандидат.exists():
            return кандидат
    return None


class TestWave16CardAndVraUiClean(unittest.TestCase):
    def setUp(self):
        self.scanner = _завантажити_сканер()
        self.site_dir = _тека_сайту_для_тесту()

    def test_scanner_catches_codes_and_jargon_in_w16_files(self):
        зразки = {
            "field-card-brain.js": [
                "const a = 'Крос-аудит технології S1..S7';",
                "const b = 'віддача Ж6: +500 грн/га';",
                "const c = 'правило ЖВ-040';",
                "const d = 'liming.py (окупність не рахується)';",
                "const e = 'Картка (S0)';",
            ],
            "field-card-whatif.js": [
                "const a = 'вузьке місце плану';",
                "const b = 'Чистий прибуток';",
                "const c = 'Результати скаутингу';",
                "const d = 'Очікує воркер';",
            ],
            "cabinet-common.js": [
                "const a = 'розрахунок ядра Python S1..S7';",
            ],
            "vra.php": [
                '<option value="посів">Посів (S2 · норма висіву)</option>',
                '<p class="muted">Оформлення норм плану S2/S3/S4</p>',
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            for імʼя, рядки in зразки.items():
                p = Path(td) / імʼя
                for рядок in рядки:
                    p.write_text(рядок + "\n", encoding="utf-8")
                    errs = [r for r in self.scanner.сканувати_файл(p) if r[2] == "ПОМИЛКА"]
                    self.assertGreaterEqual(len(errs), 1, f"Сканер не спіймав у {імʼя}: {рядок}")

    def test_w16_files_zero_scanner_errors_and_internal_keys_kept(self):
        self.assertIsNotNone(self.site_dir, "тека сайту не знайдена")
        помилки = []
        for імʼя in W16_FILES:
            ф = self.site_dir / імʼя
            self.assertTrue(ф.is_file(), f"Відсутній файл: {ф}")
            for зн in self.scanner.сканувати_файл(ф):
                if зн[2] == "ПОМИЛКА":
                    помилки.append(зн)
        self.assertEqual(помилки, [], f"Залишилися помилки сканера: {помилки}")

        # Перевірка, що службові підписи джерел не світяться в таблиці аудиту чисел field-card-brain.js
        brain_src = (self.site_dir / "field-card-brain.js").read_text(encoding="utf-8")
        for forbidden_label in (
            "Зведена картка із brain_field_latest",
            "ротація_варіанти[0]",
            "посів_варіанти[0]",
            "живлення_варіанти[0]",
            "захист_варіанти[0]",
            "обробіток_варіанти[0]",
            "збирання_варіанти[0]",
            "бюджет_варіанти[0]",
            "правило ЖВ-040",
            "liming.py",
            "неадитивно з Ж6",
        ):
            self.assertNotIn(forbidden_label, brain_src, f"Лишився тех. підпис: {forbidden_label}")

        # Перевірка збереження внутрішніх ключів у field-card-whatif.js
        whatif_src = (self.site_dir / "field-card-whatif.js").read_text(encoding="utf-8")
        for internal_key in (
            "потрібен_перерахунок_S1_S7",
            "вузьке_місце_і_аудит",
            "інтелектуальна_віддача_Ж6_грн_га",
        ):
            self.assertIn(internal_key, whatif_src, f"Втрачено внутрішній ключ: {internal_key}")

    def test_scanner_allows_service_lookups_but_catches_visible_zhv(self):
        with tempfile.TemporaryDirectory() as td:
            p_ok = Path(td) / "planning-svc.js"
            p_ok.write_text(
                "const a = mechsYes.includes('ЖВ-001');\n"
                "const b = sup.rules['ЖВ-040'];\n"
                "const c = sup.rules['ЖВ-010'] && sup.rules['ЖВ-005'];\n",
                encoding="utf-8",
            )
            errs_ok = [r for r in self.scanner.сканувати_файл(p_ok) if r[2] == "ПОМИЛКА"]
            self.assertEqual(errs_ok, [], f"Хибні спрацювання на службових пошуках: {errs_ok}")

            p_bad = Path(td) / "planning-bad.js"
            for рядок in (
                "const t1 = 'Стеля азоту ЖВ-040: не з’ясовано';",
                "const t2 = `економія на родючості ЖВ-059: ${x} грн/га`;",
            ):
                p_bad.write_text(рядок + "\n", encoding="utf-8")
                errs_bad = [r for r in self.scanner.сканувати_файл(p_bad) if r[2] == "ПОМИЛКА"]
                self.assertGreaterEqual(len(errs_bad), 1, f"Сканер не спіймав: {рядок}")

    def test_js_syntax_and_vra_module_script_and_php_balance(self):
        self.assertIsNotNone(self.site_dir, "тека сайту не знайдена")
        node_bin = shutil.which("node")
        self.assertIsNotNone(node_bin, "node не знайдено")
        for імʼя in ("cabinet-common.js", "field-card-brain.js", "field-card-whatif.js", "planning-nutrition.js"):
            res = subprocess.run([node_bin, "--check", str(self.site_dir / імʼя)],
                                 capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, f"node --check {імʼя}: {res.stderr}")

        vra_src = (self.site_dir / "vra.php").read_text(encoding="utf-8")
        self.assertEqual(vra_src.count("<?php") + vra_src.count("<?="), vra_src.count("?>"),
                         "Незбалансовані PHP-теги у vra.php")
        m_mod = re.search(r'<script type="module">(.*?)</script>', vra_src, re.S)
        self.assertIsNotNone(m_mod, "Не знайдено <script type=\"module\"> у vra.php")
        js_clean = re.sub(r"<\?=.*?\?>", "0", m_mod.group(1), flags=re.S)
        with tempfile.TemporaryDirectory() as td:
            tmp_js = Path(td) / "vra_inline.mjs"
            tmp_js.write_text(js_clean, encoding="utf-8")
            res = subprocess.run([node_bin, "--check", str(tmp_js)],
                                 capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, f"node --check vra.php inline module: {res.stderr}")

        # Структурний баланс дужок у PHP-блоці (до <!doctype html>)
        php_head = vra_src.split("<!doctype html>", 1)[0]
        php_no_str = re.sub(r"'(?:\\.|[^'\\])*'|\"(?:\\.|[^\"\\])*\"|//.*?$", "", php_head, flags=re.M)
        self.assertEqual(php_no_str.count("{"), php_no_str.count("}"))
        self.assertEqual(php_no_str.count("("), php_no_str.count(")"))
        self.assertEqual(php_no_str.count("["), php_no_str.count("]"))

    def test_build_cabinet_includes_all_w16_files(self):
        self.assertIsNotNone(self.site_dir, "тека сайту не знайдена")
        bc = (self.site_dir / "build_cabinet.cjs").read_text(encoding="utf-8")
        for імʼя in W16_FILES:
            self.assertIn(f"'{імʼя}'", bc, f"build_cabinet.cjs не копіює {імʼя}")


if __name__ == "__main__":
    unittest.main()
