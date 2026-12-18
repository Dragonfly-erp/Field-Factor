# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-D: Автотести виконання сезону («План ↔ Факт»), Excel-журналу та фіксу Діамофосу.

100% офлайн ($0.00), 0 пропусків (`skipTest` заборонено), 0 забороненої лексики.
"""
from __future__ import annotations

import json
import pathlib
import re
import sys
import tempfile
import unittest

import openpyxl

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import виконання_сезону as ВС
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import живлення_лп as ЖЛП
from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import збирання_варіанти as ЗбВ
from app.core.мозок import обробіток_варіанти as ОВ
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВ


def _mk_memory(field_id: str = "f_w2d", area_ha: float | None = 80.0) -> ПМ.FieldMemoryView:
    return ПМ.FieldMemoryView(
        organization_id="org_w2d",
        farm_name="Тест W2-D",
        field_id=field_id,
        field_name="Поле W2-D",
        season=2025,
        as_of_date="2025-12-01",
        memory_revision="rev_w2d",
        area_ha=area_ha,
        atoms={},
        crop_history={2024: "Соя", 2025: "Пшениця озима"},
        yield_history={
            2024: {"yield_t_ha": 3.0, "crop": "Соя"},
            2025: {"yield_t_ha": 6.2, "crop": "Пшениця озима"},
        },
        peer_yields_by_year={},
        peer_records_by_year={},
        soil_zones=[{"zone_id": "Z1", "площа_га": area_ha or 50.0, "pH": 6.5, "pH_H2O": 6.5, "OM": 3.6, "P": 18.0, "K": 120.0, "NO3": 14.0}],
        soil_raw_for_core={"pH": 6.5, "OM": 3.6, "P": 18.0, "K": 120.0},
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={},
        provenance_tag="test_w2d",
        warnings=[],
        missing_in_db=[],
        weather_meta={"lat": 49.9, "lon": 28.0},
        used_ai_ids=[],
        used_products=[],
        used_varieties=[],
    )


class TestWave2SeasonExecution(unittest.TestCase):
    def test_01_extract_planned_tasks_from_real_solvers_s2_s6(self) -> None:
        mem = _mk_memory()
        stage_outs = {
            "посів": ПВ.оцінити_варіанти_посіву(mem, культура="Кукурудза", target_season=2027),
            "живлення": ЖВ.оцінити_варіанти_живлення(mem, культура="Кукурудза", методика="SWAT"),
            "захист": ЗВ.оцінити_варіанти_захисту(mem, культура="Кукурудза", target_season=2027),
            "обробіток": ОВ.оцінити_варіанти_обробітку(mem, культура="Кукурудза", target_season=2027),
            "збирання": ЗбВ.оцінити_варіанти_збирання(mem, культура="Кукурудза", target_season=2027),
        }
        tasks = ВС.витягти_планові_завдання(
            stage_outs,
            organization_id="org_w2d",
            field_id=mem.field_id,
            season=2027,
            snapshot_sha256="abc123",
            area_ha=mem.area_ha,
        )
        steps_present = {t["step"] for t in tasks}
        self.assertIn("посів", steps_present)
        self.assertIn("захист", steps_present)
        for t in tasks:
            self.assertIn(t["step"], ВС.ДОПУСТИМІ_КРОКИ)
            self.assertTrue(t["task_ref"].startswith("f_w2d:2027:"))
            self.assertTrue(t["plan_approval_ref"].startswith("org_w2d:2027:"))
            self.assertEqual(t["snapshot_sha256"], "abc123")

    def test_02_record_fact_validates_check_constraints_and_deltas(self) -> None:
        task = {
            "organization_id": "org_1",
            "field_id": "f1",
            "season": 2027,
            "step": "посів",
            "task_ref": "f1:2027:посів:sow_1",
            "area_ha": 100.0,
            "продукт": "23М",
            "дата_план": "2027-04-20",
            "норма_план": 1.0,
            "одиниця": "п.о./га",
            "вартість_план_грн_га": 5200.0,
        }
        with self.assertRaises(ValueError):
            ВС.зафіксувати_факт_виконання(task, status="невідомий", date_event="2027-04-22")
        with self.assertRaises(ValueError):
            ВС.зафіксувати_факт_виконання(task, status="за_планом", date_event="2027-04-22", source="телеграм")
        with self.assertRaises(ValueError):
            ВС.зафіксувати_факт_виконання(task, status="за_планом", date_event="не_дата")

        rec = ВС.зафіксувати_факт_виконання(
            task,
            status="зі_змінами",
            date_event="2027-05-02",
            fact={"продукт": "23М", "норма_факт": 1.2, "вартість_факт_грн_га": 6240.0},
            source="клік",
            date_known="2027-05-02T10:00:00+00:00",
        )
        self.assertEqual(rec["відхилення"]["зсув_днів"], 12)
        self.assertAlmostEqual(rec["відхилення"]["дельта_норми_відс"], 20.0, places=1)
        self.assertAlmostEqual(rec["відхилення"]["дельта_вартості_грн_га"], 1040.0, places=2)
        self.assertEqual(rec["fact"]["вартість_факт_грн"], 624000.0)
        codes = {a["код"] for a in rec["попередження"]}
        self.assertIn("ДОЗА_ВІДХИЛЕННЯ", codes)
        self.assertIn("ЗАТРИМКА_СТРОКУ", codes)

    def test_03_budget_reconciliation_overrun_and_reserve_pass(self) -> None:
        tasks = [
            {"organization_id": "o", "field_id": "f1", "season": 2027, "step": "посів", "task_ref": "t1", "режим": "база", "вартість_план_грн_га": 5000.0, "area_ha": 50.0},
            {"organization_id": "o", "field_id": "f1", "season": 2027, "step": "живлення", "task_ref": "t2", "режим": "база", "вартість_план_грн_га": 4000.0, "area_ha": 50.0},
            {"organization_id": "o", "field_id": "f1", "season": 2027, "step": "захист", "task_ref": "t3", "режим": "резерв", "вартість_план_грн_га": 1500.0, "area_ha": 50.0},
        ]
        f1 = ВС.зафіксувати_факт_виконання(tasks[0], status="зі_змінами", date_event="2027-04-21", fact={"вартість_факт_грн_га": 5500.0})
        f3 = ВС.зафіксувати_факт_виконання(tasks[2], status="за_планом", date_event="2027-06-15", fact={"вартість_факт_грн_га": 1400.0})
        s = ВС.звести_виконання_поля(tasks, [f1, f3], field_id="f1", season=2027, area_ha=50.0, виручка_план_грн_га=30000.0)
        b = s["бюджет"]
        self.assertEqual(b["статус_бюджету"], "повний")
        self.assertEqual(b["план_база_грн_га"], 9000.0)  # резерв не роздуває базу
        self.assertEqual(b["факт_резерв_грн_га"], 1400.0)
        self.assertEqual(b["факт_на_дату_грн_га"], 6900.0)
        self.assertEqual(b["залишок_плану_грн_га"], 4000.0)
        self.assertEqual(b["прогноз_підсумку_грн_га"], 10900.0)
        self.assertEqual(b["відхилення_бюджету_грн_га"], 1900.0)
        self.assertEqual(b["перерахована_різниця_грн_га"], 19100.0)
        self.assertEqual(b["прогноз_підсумку_грн"], 545000.0)

    def test_04_honest_unknown_missing_prices_area_and_lime_isolation(self) -> None:
        tasks = [
            {"organization_id": "o", "field_id": "f2", "season": 2027, "step": "посів", "task_ref": "t1", "режим": "база", "вартість_план_грн_га": 5000.0},
            {"organization_id": "o", "field_id": "f2", "season": 2027, "step": "живлення", "task_ref": "t_lime", "режим": "база", "вапно": True, "вартість_план_грн_га": 3000.0},
            {"organization_id": "o", "field_id": "f2", "season": 2027, "step": "захист", "task_ref": "t_no_price", "режим": "база", "вартість_план_грн_га": None},
        ]
        f1 = ВС.зафіксувати_факт_виконання(tasks[0], status="за_планом", date_event="2027-04-20")
        fl = ВС.зафіксувати_факт_виконання(tasks[1], status="за_планом", date_event="2026-10-10")
        s = ВС.звести_виконання_поля(tasks, [f1, fl], field_id="f2", season=2027, area_ha=None, виручка_план_грн_га=28000.0)
        b = s["бюджет"]
        self.assertEqual(b["статус_бюджету"], "частковий (бракує цін)")
        self.assertIsNone(b["перерахована_різниця_грн_га"])
        self.assertIsNone(b["прогноз_підсумку_грн"])
        self.assertIsNone(b["відомий_факт_грн"])
        self.assertEqual(b["відомий_факт_грн_га"], 5000.0)
        self.assertEqual(b["вапно_план_грн_га"], 3000.0)
        self.assertEqual(b["вапно_факт_грн_га"], 3000.0)
        self.assertFalse(b["вапно_окупність_рахується"])

    def test_05_agronomic_alerts_imi_sdhi_and_phi(self) -> None:
        t_imi = {"organization_id": "o", "field_id": "f3", "season": 2027, "step": "захист", "task_ref": "p2", "режим": "база", "діючі_речовини": ["бентазон"], "phi_днів": 30}
        t_sd1 = {"organization_id": "o", "field_id": "f3", "season": 2027, "step": "захист", "task_ref": "p3", "режим": "база", "діючі_речовини": ["біксафен"], "moa_codes": ["FRAC:7"], "phi_днів": 35}
        t_sd2 = {"organization_id": "o", "field_id": "f3", "season": 2027, "step": "захист", "task_ref": "p4", "режим": "резерв", "діючі_речовини": ["боскалід"], "moa_codes": ["FRAC:7"], "phi_днів": 45}
        t_harv = {"organization_id": "o", "field_id": "f3", "season": 2027, "step": "збирання", "task_ref": "h1", "режим": "база", "дата_план": "2027-07-20"}

        f_imi = ВС.зафіксувати_факт_виконання(t_imi, status="зі_змінами", date_event="2027-05-15", fact={"продукт": "Євро-Лайтнінг", "діючі_речовини": ["імазамокс"]})
        f_sd1 = ВС.зафіксувати_факт_виконання(t_sd1, status="за_планом", date_event="2027-05-25")
        f_sd2 = ВС.зафіксувати_факт_виконання(t_sd2, status="за_планом", date_event="2027-07-01")  # до 2027-07-20 лише 19 дн. < PHI 45

        s = ВС.звести_виконання_поля([t_imi, t_sd1, t_sd2, t_harv], [f_imi, f_sd1, f_sd2], field_id="f3", season=2027, sdhi_макс_сезон=1)
        codes = {a["код"] for a in s["попередження"]}
        self.assertIn("ВЛ-ЗАХИСТ-ЗАБОРОНА-ІМІ", codes)
        self.assertIn("ВЛ-ЗАХИСТ-SDHI-МАКС-СЕЗОН", codes)
        self.assertIn("PHI_ПОРУШЕННЯ", codes)

    def test_06_downstream_brain_rerun_triggers(self) -> None:
        tasks = [
            {"organization_id": "o", "field_id": "f4", "season": 2027, "step": "посів", "task_ref": "sow", "режим": "база", "культура": "Кукурудза"},
            {"organization_id": "o", "field_id": "f4", "season": 2027, "step": "живлення", "task_ref": "n1", "режим": "база", "n_кг_га": 100.0},
            {"organization_id": "o", "field_id": "f4", "season": 2027, "step": "захист", "task_ref": "p1", "режим": "база", "продукт": "Препарат А"},
        ]
        fs = ВС.зафіксувати_факт_виконання(tasks[0], status="зі_змінами", date_event="2027-04-28", fact={"культура_факт": "Соняшник"})
        fn = ВС.зафіксувати_факт_виконання(tasks[1], status="зі_змінами", date_event="2027-04-15", fact={"n_кг_га_факт": 130.0})
        fp = ВС.зафіксувати_факт_виконання(tasks[2], status="зі_змінами", date_event="2027-05-01", fact={"продукт": "Препарат Б"})
        s = ВС.звести_виконання_поля(tasks, [fs, fn, fp], field_id="f4", season=2027)
        reasons = {tr["причина"] for tr in s["тригери_перерахунку_мозку"]}
        self.assertEqual(reasons, {"зміна_культури_у_факті", "істотна_зміна_дози_азоту", "зміна_схеми_захисту_у_факті"})

    def test_07_excel_xlsx_and_csv_operation_log_parser(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            xlsx_path = pathlib.Path(tmp) / "log.xlsx"
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "Польові роботи"
            ws.append(["Поле", "Дата", "Операція", "Препарат", "Норма", "Одиниця", "Площа", "Вартість грн/га", "Статус"])
            ws.append(["Поле 1.2", "2027-04-20", "Сівба кукурудзи", "23М", 1.0, "п.о./га", 30.21, 5200, "за планом"])
            ws.append(["Невідоме поле", "2027-05-01", "Обприскування", "Гербіцид X", 1.5, "л/га", 10, 900, "зі змінами"])
            ws.append(["Поле 1.2", "погана_дата", "Підживлення", "КАС-32", 150, "кг/га", 30.21, 2700, "за планом"])
            wb.save(xlsx_path)

            res_x = ВС.розібрати_журнал_операцій_excel(
                xlsx_path,
                organization_id="org_x",
                season=2027,
                карта_полів={"Поле 1.2": "27f2770c"},
            )
            self.assertEqual(res_x["аркуш"], "Польові роботи")
            self.assertEqual(res_x["кількість_розпізнано"], 1)
            self.assertEqual(res_x["записи"][0]["source"], "excel")
            self.assertEqual(res_x["записи"][0]["step"], "посів")
            self.assertEqual(res_x["нерозпізнані_поля"], ["Невідоме поле"])
            self.assertEqual(len(res_x["помилки_рядків"]), 2)

            csv_bytes = "Поле;Дата;Операція;Матеріал;Норма;Статус\nПоле 1.2;15.05.2027;Фунгіцидний захист;Фунг Y;0,8;зі змінами\n".encode("utf-8-sig")
            res_c = ВС.розібрати_журнал_операцій_excel(csv_bytes, organization_id="org_x", season=2027, карта_полів={"Поле 1.2": "27f2770c"}, формат="csv")
            self.assertEqual(res_c["кількість_розпізнано"], 1)
            self.assertEqual(res_c["записи"][0]["date_event"], "2027-05-15")
            self.assertEqual(res_c["записи"][0]["step"], "захист")
            self.assertEqual(res_c["записи"][0]["status"], "зі_змінами")

    def test_08_farm_rollup_excludes_fields_without_contour_dec129(self) -> None:
        t1 = [{"organization_id": "o", "field_id": "f1", "season": 2027, "step": "посів", "task_ref": "a", "режим": "база", "вартість_план_грн_га": 5000.0}]
        t2 = [{"organization_id": "o", "field_id": "f2", "season": 2027, "step": "посів", "task_ref": "b", "режим": "база", "вартість_план_грн_га": 4000.0}]
        t3 = [{"organization_id": "o", "field_id": "f3_no_geom", "season": 2027, "step": "посів", "task_ref": "c", "режим": "база", "вартість_план_грн_га": 9999.0}]
        s1 = ВС.звести_виконання_поля(t1, [ВС.зафіксувати_факт_виконання(t1[0], status="за_планом", date_event="2027-04-20")], field_id="f1", season=2027, area_ha=10.0)
        s2 = ВС.звести_виконання_поля(t2, [], field_id="f2", season=2027, area_ha=30.0)
        s3 = ВС.звести_виконання_поля(t3, [], field_id="f3_no_geom", season=2027, area_ha=None)

        farm = ВС.звести_виконання_господарства([s1, s2, s3])
        self.assertEqual(farm["полів_у_розрахунку"], 2)
        self.assertEqual(farm["площа_га"], 40.0)
        self.assertEqual(len(farm["поля_без_контуру"]), 1)
        self.assertEqual(farm["поля_без_контуру"][0]["field_id"], "f3_no_geom")
        self.assertEqual(farm["план_база_грн"], 170000.0)  # 10*5000 + 30*4000, без f3
        self.assertEqual(farm["факт_на_дату_грн"], 50000.0)
        self.assertEqual(farm["зважений_прогрес_відс"], 25.0)

    def test_09_memory_accumulator_and_w2b_diamofos_whole_word_sync(self) -> None:
        # Перевірка синхронізованого фіксу 3557c2d2: «Діамофос (DAP)» НЕ бере ціну «Діамофоски»
        res_map = {"діамофоска": {"price_uah": 29000.0}, "кас-32": {"price_uah": 18500.0}, "карбамід": {"price_uah": 22000.0}}
        self.assertIsNone(ЖЛП._пошук_ресурсу_локально(res_map, "Діамофос (DAP)"))
        self.assertIsNotNone(ЖЛП._пошук_ресурсу_локально(res_map, "КАС-32"))
        self.assertIsNotNone(ЖЛП._пошук_ресурсу_локально(res_map, "Карбамід (46%)"))

        tasks = [
            {"organization_id": "o", "field_id": "fm", "season": 2027, "step": "посів", "task_ref": "s1", "режим": "база", "культура": "Кукурудза", "продукт": "23М"},
            {"organization_id": "o", "field_id": "fm", "season": 2027, "step": "живлення", "task_ref": "f1", "режим": "база", "продукт": "КАС-32", "n_кг_га": 96.0},
            {"organization_id": "o", "field_id": "fm", "season": 2027, "step": "захист", "task_ref": "p1", "режим": "база", "продукт": "Гербіцид А", "діючі_речовини": ["мезотріон"]},
        ]
        recs = [
            ВС.зафіксувати_факт_виконання(tasks[0], status="за_планом", date_event="2027-04-22"),
            ВС.зафіксувати_факт_виконання(tasks[1], status="за_планом", date_event="2027-05-10"),
            ВС.зафіксувати_факт_виконання(tasks[2], status="за_планом", date_event="2027-05-18", fact={"обстеження_поля": "Осередки плоскухи по краю"}),
        ]
        s = ВС.звести_виконання_поля(tasks, recs, field_id="fm", season=2027)
        acc = s["накопичення_пам_яті_t1"]
        self.assertEqual(acc["actual_crop"], "Кукурудза")
        self.assertEqual(acc["used_varieties"], ["23М"])
        self.assertIn("КАС-32", acc["used_products"])
        self.assertIn("мезотріон", acc["used_ai_ids"])
        self.assertEqual(acc["applied_nutrients_kg_ha"]["N"], 96.0)
        self.assertEqual(acc["field_observations"], ["Осередки плоскухи по краю"])

    def test_10_json_serializable_and_zero_forbidden_lexicon(self) -> None:
        task = {"organization_id": "o", "field_id": "fj", "season": 2027, "step": "посів", "task_ref": "t1", "режим": "база", "вартість_план_грн_га": 5200.0}
        rec = ВС.зафіксувати_факт_виконання(task, status="за_планом", date_event="2027-04-20")
        s = ВС.звести_виконання_поля([task], [rec], field_id="fj", season=2027, area_ha=40.0, виручка_план_грн_га=32000.0)
        dumped = json.dumps(s, ensure_ascii=False)
        self.assertGreater(len(dumped), 200)

        code_txt = (ROOT / "app" / "core" / "мозок" / "виконання_сезону.py").read_text(encoding="utf-8")
        hits = re.findall(r"(прибут\w*|скаутинг\w*)", code_txt, flags=re.IGNORECASE)
        self.assertEqual(hits, [], msg=f"Заборонена лексика у виконання_сезону.py: {hits}")


if __name__ == "__main__":
    unittest.main()
