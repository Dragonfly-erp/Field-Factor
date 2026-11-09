# -*- coding: utf-8 -*-
"""Журнал перерахунку: нічого не перераховується мовчки.

Перевіряється на тимчасовій картотеці: до першого запису стан
«ніколи не перераховано»; після запису — «свіжо»; зміна будь-якого з
відпечатків (тут — файла добової погоди) робить стан «застаріло» й
називає, що саме змінилось; закриття сезону розкладає поля за Y0, не
вводячи другого визначення завершеності.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import перерахунок as ПР  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402


class Журнал(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-перерахунок-")
        self.farm = "Тестове"
        self.погода = os.path.join(self.корінь, self.farm, str(ДЖ.ДОБОВИЙ))
        os.makedirs(os.path.dirname(self.погода), exist_ok=True)
        with open(self.погода, "w", encoding="utf-8") as ф:
            json.dump({"точки": {}}, ф)

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def test_до_запису_стан_ніколи_не_перераховано(self):
        с = ПР.стан(self.корінь, self.farm)
        self.assertEqual(с["state"], "NEVER_RECALCULATED_BY_THE_JOURNAL")
        self.assertFalse(с["fresh"])
        self.assertIsNone(с["last"])

    def test_запис_робить_стан_свіжим_і_несе_версії(self):
        з = ПР.записати(self.корінь, self.farm, "закриття сезону 2026", "агроном", "еталон-тест",
                        провенанс={"method_version": "м/1", "code_commit": "abc"},
                        архів={"revision_id": "rev1"})
        self.assertEqual(з["label"], "закриття сезону 2026")
        self.assertEqual(з["assessment_archive_revision"], "rev1")
        self.assertTrue(з["code_version_is_not_the_method_version"])
        с = ПР.стан(self.корінь, self.farm, "еталон-тест")
        self.assertEqual(с["state"], "FRESH")
        self.assertTrue(с["fresh"])
        self.assertEqual(с["records"], 1)

    def test_зміна_погоди_робить_стан_застарілим_і_називає_що_змінилось(self):
        ПР.записати(self.корінь, self.farm, "перший", "x", "еталон-тест")
        with open(self.погода, "w", encoding="utf-8") as ф:
            json.dump({"точки": {"P1": {"дати": ["2026-01-01"]}}}, ф)
        с = ПР.стан(self.корінь, self.farm, "еталон-тест")
        self.assertEqual(с["state"], "STALE_INPUTS_CHANGED")
        self.assertIn("weather_daily", с["changed_since_last"])

    def test_відпечаток_коду_бачить_лише_код_розрахунку(self):
        пакет = tempfile.mkdtemp(prefix="ff-код-")
        self.addCleanup(shutil.rmtree, пакет, True)
        # Рушій входить у відбиток, бо його імпортує точка входу «Фактора поля» (ПР-1, `залежності_коду.py`).
        for відносний, текст in (("app/core/атоми/перерахунок.py", "from app.core.рушій import a\n"),
                                 ("app/core/рушій/a.py", "X = 1\n"), ("перевірки/y0_factual_data_truth.py", "Y = 1\n"),
                                 ("docs/STATE.md", "стан\n"), ("tests/check.js", "//\n")):
            шлях = os.path.join(пакет, *відносний.split("/"))
            os.makedirs(os.path.dirname(шлях), exist_ok=True)
            with open(шлях, "w", encoding="utf-8", newline="") as ф:
                ф.write(текст)
        до = ПР._відпечаток_коду(пакет)
        # Документи й тести не змінюють жодного числа — відбиток той самий.
        for відносний in ("docs/STATE.md", "tests/check.js"):
            with open(os.path.join(пакет, *відносний.split("/")), "a", encoding="utf-8") as ф:
                ф.write("ще рядок\n")
        self.assertEqual(ПР._відпечаток_коду(пакет), до)
        # Ті самі байти з CRLF — той самий код.
        with open(os.path.join(пакет, "app", "core", "рушій", "a.py"), "w", encoding="utf-8", newline="") as ф:
            ф.write("X = 1\r\n")
        self.assertEqual(ПР._відпечаток_коду(пакет), до)
        # Зміна коду ядра чи класифікатора Y0 — новий відбиток.
        with open(os.path.join(пакет, "app", "core", "рушій", "a.py"), "w", encoding="utf-8") as ф:
            ф.write("X = 2\n")
        після_ядра = ПР._відпечаток_коду(пакет)
        self.assertNotEqual(після_ядра, до)
        with open(os.path.join(пакет, "перевірки", "y0_factual_data_truth.py"), "w", encoding="utf-8") as ф:
            ф.write("Y = 2\n")
        self.assertNotEqual(ПР._відпечаток_коду(пакет), після_ядра)

    def test_новий_сезон_і_параметри_звіту_роблять_застарілим(self):
        """СЕЗ-2: поточний сезон міняє класи Y0 — він у відбитках; параметри конвеєра звіту — теж (за вмістом)."""
        змінна = "FIELDFACTOR_CURRENT_SEASON"
        старе = os.environ.get(змінна)
        self.addCleanup(lambda: os.environ.__setitem__(змінна, старе) if старе is not None else os.environ.pop(змінна, None))
        os.environ[змінна] = "2026"
        параметри = os.path.join(self.корінь, "_АІК_звіт", "pipeline", "params", "культури_погода.json")
        os.makedirs(os.path.dirname(параметри), exist_ok=True)
        with open(параметри, "w", encoding="utf-8") as ф:
            json.dump({"Пшениця": {"база": 0}}, ф)
        ПР.записати(self.корінь, self.farm, "перший", "x", "еталон-тест")
        self.assertEqual(ПР.стан(self.корінь, self.farm, "еталон-тест")["state"], "FRESH")
        os.environ[змінна] = "2027"
        self.assertEqual(ПР.стан(self.корінь, self.farm, "еталон-тест")["changed_since_last"], ["current_season"])
        os.environ[змінна] = "2026"
        with open(параметри, "w", encoding="utf-8") as ф:
            json.dump({"Пшениця": {"база": 5}}, ф)
        self.assertEqual(ПР.стан(self.корінь, self.farm, "еталон-тест")["changed_since_last"], ["pipeline_params"])

    def test_інший_знімок_теж_застаріває(self):
        ПР.записати(self.корінь, self.farm, "перший", "x", "еталон-а")
        с = ПР.стан(self.корінь, self.farm, "еталон-б")
        self.assertIn("input_snapshot", с["changed_since_last"])

    def test_журнал_читається_після_зламаного_файла(self):
        with open(ПР._шлях(self.корінь, self.farm), "w", encoding="utf-8") as ф:
            ф.write("{не json")
        с = ПР.стан(self.корінь, self.farm)
        self.assertEqual(с["records"], 0)


class ЗакриттяСезонуНадY0(unittest.TestCase):
    def test_розклад_полів_за_наявністю_завершеного_сезону(self):
        поля = {"A": {"seasons": [{"season": 2026}, {"season": 2024}]},
                "B": {"seasons": [{"season": 2025}]},
                "C": {"seasons": []}}
        завершені, очікують = ПР.розкласти_сезон(поля, 2026)
        self.assertEqual(завершені, ["A"])
        self.assertEqual(очікують, ["B", "C"])

    def test_індекс_атомів_пише_файл_на_поле_і_знаменник(self):
        from перевірки.test_атоми_полиці import payload
        корінь = tempfile.mkdtemp(prefix="ff-атоми-")
        try:
            вантаж = {"snapshot": "еталон-тест", "fields": {"П1": payload(поле="П1"), "П2": payload(поле="П2")}}
            індекс = ПР.індекс_атомів(корінь, "Г1", вантаж)
            self.assertEqual(індекс["fields_with_any_atom"], 2)
            self.assertTrue(os.path.exists(os.path.join(корінь, "Г1", ПР.ТЕКА_АТОМІВ, "П1.json")))
            self.assertIn("хімія", індекс["denominator_by_family"])
            self.assertEqual(індекс["denominator_by_family"]["склад"]["fields_with_unknown_only"], 2)
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
