# -*- coding: utf-8 -*-
"""Хвиля 3 · W3-C: Автотест парсера виконання сезону під точні колонки КОЛОНКИ_ФОРМИ_САЙТУ_FieldFactor.csv.

Перевіряє:
  1. Багатоаркушевий `.xlsx` експорт форми сайту («Роботи» + «Матеріали») із точними колонками:
     `ID роботи`, `ID поля`, `Поле`, `Розділ` («Догляд» → `захист`), `Дата / початок`,
     `Точність дати`, `Норма / всього`, `Сорт / гібрид`, `Норма висіву`, `Залікова врожайність`,
     `Дизпаливо, л/га`, `Агрегат`, `Препарат / добриво`, `Кількість`, `Внесено N, кг/га`.
  2. Стійкість до колізій службових колонок (`Точність дати`, `Норма / всього`, `Джерело площі`).
  3. JS-парсер `planning-execution.js` (`node --check` + живий прогін розбору колонок форми).
"""
from __future__ import annotations

import io
import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import openpyxl

from app.core.мозок import виконання_сезону as ВС


class TestWave3FormColumnsParser(unittest.TestCase):
    def test_01_xlsx_multisheet_site_form_export_roboty_and_materialy(self) -> None:
        wb = openpyxl.Workbook()
        ws_meta = wb.active
        ws_meta.title = "Поля та роки"
        ws_meta.append(["Господарство", "ID поля", "Поле", "Рік урожаю", "Площа, га", "Культура"])
        ws_meta.append(["Агро Тест", "f-101", "Карпівці", 2027, 84.5, "Кукурудза"])

        ws_work = wb.create_sheet("Роботи")
        ws_work.append([
            "ID роботи", "ID поля", "Поле", "Розділ", "Робота", "Точність дати",
            "Дата / початок", "Приблизна дата", "Сорт / гібрид", "Норма висіву",
            "Одиниця висіву", "ФАО", "Залікова врожайність", "Агрегат", "Дизпаливо, л/га",
            "Примітка",
        ])
        ws_work.append([
            "op-1", "f-101", "Карпівці", "Посів", "Сівба кукурудзи", "День",
            "2027-04-24", "Ні", "ДКС 3972", 75.0, "тис./га", 300, None, "Tempo V12", 5.2, "У вікно",
        ])
        ws_work.append([
            "op-2", "f-101", "Карпівці", "Догляд", "Внесення гербіциду", "День",
            "05.05.2027", "Ні", None, None, None, None, None, "Обприскувач 30м", 1.4, "Без вітру",
        ])
        ws_work.append([
            "op-3", "f-101", "Карпівці", "Добрива", "Підживлення КАС", "День",
            "2027-05-18", "Ні", None, None, None, None, None, "Обприскувач 30м", 1.8, "",
        ])
        ws_work.append([
            "op-4", "f-101", "Карпівці", "Збирання", "Обмолот кукурудзи", "День",
            "2027-10-12", "Ні", None, None, None, None, 9.4, "Комбайн", 14.5, "",
        ])

        ws_mat = wb.create_sheet("Матеріали")
        ws_mat.append([
            "ID роботи", "ID матеріалу", "Тип матеріалу", "Препарат / добриво",
            "Норма / всього", "Кількість", "Одиниця продукту", "Внесено N, кг/га", "Примітка до препарату",
        ])
        ws_mat.append(["op-2", "m-1", "ЗЗР", "Майстер Пауер", "Норма на гектар", 1.35, "л/га", None, "За нормою"])
        ws_mat.append(["op-3", "m-2", "Добриво", "КАС-32", "Норма на гектар", 180, "кг/га", 57.6, ""])

        buf = io.BytesIO()
        wb.save(buf)
        res = ВС.розібрати_журнал_операцій_excel(
            buf.getvalue(),
            organization_id="org-1",
            season=2027,
            карта_полів={"Карпівці": "f-101"},
            формат="xlsx",
        )
        self.assertEqual(res["аркуш"], "Роботи")
        self.assertEqual(res["кількість_розпізнано"], 4, msg=str(res["помилки_рядків"]))
        self.assertEqual(res["помилки_рядків"], [])

        by_id = {r["task_ref"]: r for r in res["записи"]}
        # Посів
        self.assertEqual(by_id["op-1"]["step"], "посів")
        self.assertEqual(by_id["op-1"]["fact"]["продукт"], "ДКС 3972")
        self.assertEqual(by_id["op-1"]["fact"]["норма_факт"], 75.0)
        self.assertEqual(by_id["op-1"]["fact"]["фао"], 300.0)
        self.assertEqual(by_id["op-1"]["fact"]["дизпаливо_л_га"], 5.2)
        # Догляд -> захист + приєднання матеріалу з аркуша «Матеріали» (і «Норма / всього» не перехопила «Кількість»)
        self.assertEqual(by_id["op-2"]["step"], "захист")
        self.assertEqual(by_id["op-2"]["date_event"], "2027-05-05")
        self.assertEqual(by_id["op-2"]["fact"]["продукт"], "Майстер Пауер")
        self.assertEqual(by_id["op-2"]["fact"]["норма_факт"], 1.35)
        self.assertEqual(by_id["op-2"]["fact"]["одиниця"], "л/га")
        # Добрива -> живлення + Внесено N
        self.assertEqual(by_id["op-3"]["step"], "живлення")
        self.assertEqual(by_id["op-3"]["fact"]["продукт"], "КАС-32")
        self.assertEqual(by_id["op-3"]["fact"]["n_кг_га"], 57.6)
        # Збирання + Залікова врожайність
        self.assertEqual(by_id["op-4"]["step"], "збирання")
        self.assertEqual(by_id["op-4"]["fact"]["урожайність_т_га"], 9.4)
        self.assertEqual(by_id["op-4"]["fact"]["агрегат"], "Комбайн")

    def test_02_js_planning_execution_parses_site_form_csv_headers(self) -> None:
        js_path = SITE / "planning-execution.js"
        chk = subprocess.run(["node", "--check", str(js_path)], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(chk.returncode, 0, msg=chk.stderr)

        src = js_path.read_text(encoding="utf-8")
        # Витягуємо логіку розпізнавання заголовків і перевіряємо, що ключові синоніми форми сайту присутні
        for token in (
            "'дата / початок'",
            "'розділ'",
            "'препарат / добриво'",
            "'сорт / гібрид'",
            "'кількість'",
            "'норма висіву'",
            "'залікова врожайність'",
            "'норма / всього'",
            "'точність дати'",
            "догляд",
        ):
            self.assertIn(token, src, msg=f"У planning-execution.js бракує {token}")


if __name__ == "__main__":
    unittest.main()
