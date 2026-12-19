# -*- coding: utf-8 -*-
"""Хвиля 7 · Пакет W7-B2: автотести одиниць врожайності за культурою, ASCII `field_id`,
детекції торфу з OM понад межу приладу (`>21.6`) та очищення дубльованих `ризики` у `planning.php`.
"""
from __future__ import annotations

import io
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import виконання_сезону as ВС  # noqa: E402
from app.core.мозок import живлення_лп as ЖЛ  # noqa: E402

PHP_EXE = Path(r"C:\WORK D\FieldFactor\runtime\php\php.exe")
SITE_CODE = Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код")


def _find_site() -> Path:
    env_s = os.environ.get("FF_SITE_CODE")
    if env_s and Path(env_s).is_dir():
        return Path(env_s)
    if SITE_CODE.is_dir():
        return SITE_CODE
    alt = ROOT.parent / "FieldFactor_сайт" / "код"
    return alt


class TestWave7B2YieldPeatAndBudgetSlim(unittest.TestCase):
    def test_01_yield_units_per_crop_thresholds(self) -> None:
        # Кукурудза: > 16 т/га → ц/га ÷ 10; < 1.5 → підозріло низька; порожнє → None
        r1 = ВС.нормалізувати_врожайність_за_культурою(95.0, "Кукурудза", заголовок_одиниці="Урожайність, ц/га")
        self.assertEqual(r1["значення_т_га"], 9.5)
        self.assertEqual(r1["визначена_одиниця"], "ц/га→т/га")
        self.assertFalse(r1["підозріло_низька"])

        r2 = ВС.нормалізувати_врожайність_за_культурою(8.4, "Кукурудза", заголовок_одиниці="Урожайність, ц/га")
        self.assertEqual(r2["значення_т_га"], 8.4)
        self.assertEqual(r2["визначена_одиниця"], "т/га")
        self.assertFalse(r2["підозріло_низька"])
        self.assertIn("ц/га", r2["примітка"] or "")

        r3 = ВС.нормалізувати_врожайність_за_культурою(0.9, "Кукурудза")
        self.assertEqual(r3["значення_т_га"], 0.9)
        self.assertEqual(r3["визначена_одиниця"], "т/га")
        self.assertTrue(r3["підозріло_низька"])

        # Соняшник / соя: > 5.5 → ц/га ÷ 10; < 1.0 → підозріло низька
        r4 = ВС.нормалізувати_врожайність_за_культурою(28.5, "Соняшник")
        self.assertEqual(r4["значення_т_га"], 2.85)
        self.assertEqual(r4["визначена_одиниця"], "ц/га→т/га")
        self.assertFalse(r4["підозріло_низька"])

        r5 = ВС.нормалізувати_врожайність_за_культурою(0.65, "Соя")
        self.assertEqual(r5["значення_т_га"], 0.65)
        self.assertTrue(r5["підозріло_низька"])

        # Пшениця / овес / жито / буряк / невідома культура
        self.assertEqual(ВС.нормалізувати_врожайність_за_культурою(64.0, "Пшениця озима")["значення_т_га"], 6.4)
        self.assertEqual(ВС.нормалізувати_врожайність_за_культурою(45.0, "Овес")["значення_т_га"], 4.5)
        self.assertEqual(ВС.нормалізувати_врожайність_за_культурою(520.0, "Буряк цукровий")["значення_т_га"], 52.0)
        self.assertEqual(ВС.нормалізувати_врожайність_за_культурою(55.0, "Невідома культура")["значення_т_га"], 5.5)

        # Порожнє та нечислове значення → None (ніколи не 0)
        for empty in (None, "", "   ", "н/д"):
            re_empty = ВС.нормалізувати_врожайність_за_культурою(empty, "Кукурудза")
            self.assertIsNone(re_empty["значення_т_га"])
            self.assertIsNone(re_empty["визначена_одиниця"])
            self.assertFalse(re_empty["підозріло_низька"])

        # Від'ємне → None з приміткою
        r_neg = ВС.нормалізувати_врожайність_за_культурою(-2.0, "Кукурудза")
        self.assertIsNone(r_neg["значення_т_га"])
        self.assertTrue(bool(r_neg["примітка"]))

    def test_02_excel_parser_mixed_yield_units_and_crop_sheet(self) -> None:
        import openpyxl  # noqa: PLC0415

        wb = openpyxl.Workbook()
        ws_fy = wb.active
        ws_fy.title = "Поля та роки"
        ws_fy.append(["ID поля", "Поле", "Рік", "Культура"])
        ws_fy.append(["10301", "Поле 10301", 2025, "Кукурудза"])
        ws_fy.append(["10120", "Поле 10120", 2025, "Соя"])

        ws_op = wb.create_sheet("Польові роботи")
        ws_op.append(["ID поля", "Поле", "Дата", "Розділ", "Операція", "Залікова врожайність, ц/га", "Статус"])
        ws_op.append(["10301", "Поле 10301", "2025-10-12", "збирання", "Збирання врожаю", 92.0, "виконано"])
        ws_op.append(["10120", "Поле 10120", "2025-09-25", "збирання", "Збирання врожаю", 0.7, "виконано"])
        ws_op.append(["10120", "Поле 10120", "2025-09-28", "збирання", "Збирання врожаю", "", "виконано"])

        buf = io.BytesIO()
        wb.save(buf)
        res = ВС.розібрати_журнал_операцій_excel(
            buf.getvalue(),
            organization_id="org_test",
            season=2025,
            формат="xlsx",
        )
        self.assertEqual(res["кількість_розпізнано"], 3, msg=str(res["помилки_рядків"]))
        rec1, rec2, rec3 = res["записи"]

        self.assertEqual(rec1["fact"]["урожайність_т_га"], 9.2)
        self.assertEqual(rec1["fact"]["урожайність_одиниця_джерело"], "ц/га→т/га")
        self.assertNotIn("урожайність_підозріло_низька", rec1["fact"])

        self.assertEqual(rec2["fact"]["урожайність_т_га"], 0.7)
        self.assertEqual(rec2["fact"]["урожайність_одиниця_джерело"], "т/га")
        self.assertTrue(rec2["fact"]["урожайність_підозріло_низька"])
        self.assertIn("Підозріло низька", rec2["notes"] or "")

        self.assertNotIn("урожайність_т_га", rec3["fact"])
        self.assertNotIn("урожайність_одиниця_джерело", rec3["fact"])

    def test_03_ascii_field_id_normalizer(self) -> None:
        pat = re.compile(r"^[A-Za-z0-9_.:-]{1,150}$")
        # Вже валідні ASCII — без змін
        for ok_id in ("KA-Voroniv1", "KA-Ugniv4", "10301", "field_01.a:2"):
            self.assertEqual(ВС.нормалізувати_field_id_ascii(ok_id), ok_id)

        # Кирилиця → транслітерація, валідна за regex БД
        for raw_id in ("КА-Воронів 1", "Поле №5 / Угнів", "Ділянка_їжак_Щорс"):
            norm = ВС.нормалізувати_field_id_ascii(raw_id)
            self.assertRegex(norm, pat, msg=f"Невалідний field_id для {raw_id!r}: {norm!r}")

        self.assertEqual(ВС.нормалізувати_field_id_ascii("КА-Воронів 1"), "KA-Voroniv-1")
        # Порожній → prefix-unknown
        self.assertEqual(ВС.нормалізувати_field_id_ascii("", prefix="KA"), "KA-unknown")
        self.assertEqual(ВС.нормалізувати_field_id_ascii("   ", prefix="F"), "F-unknown")
        # Надто довгий → обрізається до <= 150
        long_id = "Поле_" * 60
        norm_long = ВС.нормалізувати_field_id_ascii(long_id)
        self.assertLessEqual(len(norm_long), 150)
        self.assertRegex(norm_long, pat)

    def test_04_peat_detection_om_above_instrument_limit(self) -> None:
        # Числовий парсер
        self.assertEqual(ЖЛ._parse_om_value(">21.6"), (21.6, True))
        self.assertEqual(ЖЛ._parse_om_value(">= 21,6"), (21.6, True))
        self.assertEqual(ЖЛ._parse_om_value("21.6+"), (21.6, True))
        self.assertEqual(ЖЛ._parse_om_value("понад 21,6%"), (21.6, True))
        self.assertEqual(ЖЛ._parse_om_value("більше 21.6"), (21.6, True))
        self.assertEqual(ЖЛ._parse_om_value(17.4), (17.4, False))
        self.assertEqual(ЖЛ._parse_om_value(None), (None, False))

        # Детекція торфу
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"OM": ">21.6"}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"om_pct": "понад 21,6%"}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"гумус": "21.6+"}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"OM": 16.2}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"OM": None, "примітка": "OM > 21.6 (вище межі приладу)"}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"OM": None, "note": "понад 21.6%"}]))
        self.assertTrue(ЖЛ.оцінити_торфяність_ґрунту([{"OM": None, "текстура": "торфяний ґрунт"}]))

        # Мінеральний ґрунт
        self.assertFalse(ЖЛ.оцінити_торфяність_ґрунту([{"OM": 3.4, "текстура": "суглинок"}]))
        self.assertFalse(ЖЛ.оцінити_торфяність_ґрунту([{"OM": None, "примітка": "аналіз без перевищення"}]))

    def test_05_planning_php_strips_duplicate_risks(self) -> None:
        site = _find_site()
        p_php = site / "planning.php"
        src = p_php.read_text(encoding="utf-8")
        self.assertIn("function ff_strip_unused_risks", src)
        self.assertIn("$slimPipe['selected_package']['ризики']", src)
        self.assertIn("$slimPipe['обраний_пакет']['ризики']", src)

        if not PHP_EXE.is_file():
            return

        r_lint = subprocess.run([str(PHP_EXE), "-l", str(p_php)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r_lint.returncode, 0, msg=r_lint.stdout + r_lint.stderr)

        m = re.search(r"function ff_strip_unused_risks\(array \$page\): array \{.*?\n\}", src, flags=re.DOTALL)
        self.assertIsNotNone(m, "Не знайдено тіло ff_strip_unused_risks")
        php_code = (
            m.group(0)
            + "\n$in = ['ризики' => ['a' => 1], 'keep' => 'ok', 'варіанти' => [['id' => 1, 'ризики' => ['b' => 2]], ['id' => 2]]];"
            + "\n$out = ff_strip_unused_risks($in);"
            + "\necho json_encode($out, JSON_UNESCAPED_UNICODE);"
        )
        r_run = subprocess.run([str(PHP_EXE), "-r", php_code], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r_run.returncode, 0, msg=r_run.stdout + r_run.stderr)
        out = json.loads(r_run.stdout)
        self.assertNotIn("ризики", out)
        self.assertEqual(out["keep"], "ok")
        self.assertNotIn("ризики", out["варіанти"][0])
        self.assertEqual(out["варіанти"][0]["id"], 1)
        self.assertEqual(out["варіанти"][1]["id"], 2)

    def test_06_live_site_and_k2o_cap_untouched(self) -> None:
        # Стеля K2O книги SWAT = 90 кг/га для польових культур
        books = json.loads((ROOT / "app" / "core" / "довідники" / "живлення_книги.json").read_text(encoding="utf-8"))
        rows = books["таблиці"]["crops"]["рядки"]
        cap_by_crop = {str(r[0]).lower(): r[12] for r in rows if len(r) > 12}
        for c in ("corn", "wheat", "sunflower", "soy", "barley", "canola"):
            self.assertEqual(cap_by_crop.get(c), 90, msg=f"Стеля K2O для {c} має лишатися 90")

        # Кошик release/ без змін у робочій копії сайту (якщо це git-репозиторій)
        site_repo = _find_site().parent
        if (site_repo / ".git").exists():
            r_git = subprocess.run(
                ["git", "-C", str(site_repo), "status", "--short", "--", "код/release"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(r_git.returncode, 0, msg=r_git.stderr)
            self.assertEqual(r_git.stdout.strip(), "", msg=f"Зміни в код/release/: {r_git.stdout}")


if __name__ == "__main__":
    unittest.main()
