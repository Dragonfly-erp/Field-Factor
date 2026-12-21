# -*- coding: utf-8 -*-
"""Хвиля 15: чистота екранів планування (0 технічних кодів), 2 гілки сівби й запуск «Прогноз → Факт»."""
from __future__ import annotations

import importlib.util
import re
import tempfile
import unittest
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent.parent


def _завантажити_сканер():
    шлях = КОРІНЬ / "перевірки" / "сканер_сторінок_планування.py"
    spec = importlib.util.spec_from_file_location("ff_plan_scanner_w15", шлях)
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


class TestWave15UiCleanAndCalibrationUi(unittest.TestCase):
    def setUp(self):
        self.scanner = _завантажити_сканер()
        self.site_dir = _тека_сайту_для_тесту()

    def test_scanner_catches_visible_codes_and_banned_words(self):
        зразки = [
            "const a = 'DEC-145';",
            "const b = 'Картка (S0)';",
            "const c = '<span class=\"x\">Закон Ж6</span>';",
            "const d = 'Власна сушарка (ВЛ-СУШІННЯ-ВЛАСНА)';",
            "const e = 'Очікує воркер мозку';",
            "const f = 'Чистий прибуток поля';",
            "const g = 'Результати скаутингу';",
            "const h = 'Знайдено вузьке місце графіка';",
            "const i = 'Отримано сигнал перегляду';",
        ]
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "planning-test.js"
            for рядок in зразки:
                p.write_text(рядок + "\n", encoding="utf-8")
                res = self.scanner.сканувати_файл(p)
                errs = [r for r in res if r[2] == "ПОМИЛКА"]
                self.assertGreaterEqual(len(errs), 1, f"Сканер не спіймав: {рядок}")

    def test_scanner_allows_comments_keys_and_normalizer(self):
        код = "\n".join([
            "// S1..S7 DEC-145 ВЛ-СУШІННЯ-ВЛАСНА воркер прибуток скаутинг",
            "/* Багаторядковий коментар: Закон Ж6, КК-1, DEC-129",
            "   S0..S7, сигнал, вузьке місце */",
            "if (blob.includes(m)) alerts.push({ code: 'ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ', text: 'Заборонена група' });",
            "const ax = { key: 'захист_ґрунту_S5', label: 'Без колій' };",
            "const st7 = arr.find(x => String(x['етап'] || '').toUpperCase() === 'S7');",
            "const clean = txt.replace(/сигналів/gi, 'неузгоджень');",
            "const m = { rotation: 'S1', sowing: 'S2' };",
        ]) + "\n"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "planning-clean.js"
            p.write_text(код, encoding="utf-8")
            res = self.scanner.сканувати_файл(p)
            errs = [r for r in res if r[2] == "ПОМИЛКА"]
            self.assertEqual(errs, [], f"Хибні спрацювання сканера: {errs}")

    def test_antigravity_site_planning_zero_errors(self):
        if self.site_dir is None:
            self.skipTest("тека сайту не знайдена")
        помилки = []
        файли = sorted(self.site_dir.glob("planning*.js"))
        self.assertGreaterEqual(len(файли), 9)
        for ф in файли:
            for зн in self.scanner.сканувати_файл(ф):
                if зн[2] == "ПОМИЛКА":
                    помилки.append(зн)
        self.assertEqual(помилки, [], f"Залишилися помилки сканера: {помилки}")

    def test_sowing_two_branch_interactive_buttons(self):
        if self.site_dir is None:
            self.skipTest("тека сайту не знайдена")
        src = (self.site_dir / "planning-sowing.js").read_text(encoding="utf-8")
        for token in (
            "function isTwoBranchCrop(",
            "function shiftDayMonth(",
            'id="btnSowLate12"',
            'id="btnSowEarlyDense"',
            "late_sow_stale_seedbed",
            "early_dense",
            "Пізній посів (+12 діб)",
            "Ранній посів (+12 % густоти)",
            "sowStrategy: dr.sowStrategy || null",
        ):
            self.assertIn(token, src, f"Бракує в planning-sowing.js: {token}")
        m_fn = re.search(r"function shiftDayMonth\(.*?\n  \}", src, re.S)
        self.assertIsNotNone(m_fn)
        self.assertIsNone(re.search(r"\b20[2-3]\d\b", m_fn.group(0)), "shiftDayMonth не має хардкодити рік")

    def test_php_season_calibration_endpoints_and_admin_rls(self):
        if self.site_dir is None:
            self.skipTest("тека сайту не знайдена")
        src = (self.site_dir / "planning.php").read_text(encoding="utf-8")
        self.assertIn("$act === 'enqueue_season_calibration'", src)
        self.assertIn("if (!$admin) ff_json(403, ['error' => 'Звірку сезону мозком запускає адміністратор господарства.']);", src)
        self.assertIn("isset($hiddenIds[$fid])", src)
        self.assertIn("'reason' => 'вручну'", src)
        self.assertIn("'mode' => 'season_calibration'", src)
        self.assertIn("if ($act === 'poll_season_calibration')", src)
        # poll_season_calibration не має фільтрувати field_id is null
        m_poll = re.search(r"if \(\$act === 'poll_season_calibration'\)(.*?)\n  \}", src, re.S)
        self.assertIsNotNone(m_poll)
        self.assertNotIn("field_id' => 'is.null'", m_poll.group(1))
        for tok in ("isAdmin:", "onEnqueueCalibration:", "onPollCalibration:"):
            self.assertIn(tok, src)

    def test_execution_js_calibration_ui_and_no_worker_jargon(self):
        if self.site_dir is None:
            self.skipTest("тека сайту не знайдена")
        src = (self.site_dir / "planning-execution.js").read_text(encoding="utf-8")
        for tok in (
            'id="ffe-run-cal"',
            "Звірити сезон (Прогноз → Факт)",
            "Потребує підтвердження консультанта; правила господарства автоматично не змінюються.",
            "opts.onEnqueueCalibration",
            "opts.onPollCalibration",
            "opts.isAdmin === false",
        ):
            self.assertIn(tok, src, f"Бракує в planning-execution.js: {tok}")
        self.assertNotIn("воркер", src.lower())

    def test_build_cabinet_lists_all_planning_files(self):
        if self.site_dir is None:
            self.skipTest("тека сайту не знайдена")
        bc_path = self.site_dir / "build_cabinet.cjs"
        if not bc_path.exists():
            self.skipTest("build_cabinet.cjs відсутній")
        bc = bc_path.read_text(encoding="utf-8")
        planning_files = sorted(
            f.name for f in self.site_dir.iterdir()
            if f.is_file() and re.match(r"^planning.*\.(js|php)$", f.name)
        )
        self.assertGreaterEqual(len(planning_files), 11)
        missing = [name for name in planning_files if name not in bc]
        self.assertEqual(missing, [], f"build_cabinet.cjs пропускає: {missing}")


if __name__ == "__main__":
    unittest.main()
