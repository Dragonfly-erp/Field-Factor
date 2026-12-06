"""Контролі польової FAO-моделі на синтетичному завершеному сезоні."""
from datetime import date, timedelta
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.аналітика_поля.водний_механізм import зібрати, експозиція_сезону


class WaterHistoryTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        farm = Path(tmp.name) / "test_farm"
        self.field = farm / "field"
        self.history = self.field / "історія"
        self.weather = farm / "_прийом_погоди"
        self.history.mkdir(parents=True)
        self.weather.mkdir()
        self.start = date(2024, 5, 1)
        self.end = date(2024, 9, 1)
        self.season = {"культура": "Соя", "посів": self.start.isoformat(),
                       "збирання": self.end.isoformat(), "дата_посіву_у_джерелі": self.start.isoformat()}
        self.sample = {"field_id": "field", "zone_id": "sample-zone", "дата_відбору": "2024-04-01",
                       "пісок": 40.0, "глина": 20.0, "орг_речовина": 2.0}
        self.write_season()
        self.write_soil()
        self.write_map()
        self.write_weather()

    @staticmethod
    def write(path, obj):
        path.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    def write_season(self):
        self.write(self.history / "загальне.json", {"роки": {"2024": self.season}})

    def write_soil(self):
        self.write(self.history / "ґрунт.json", {"роки": {"2024": {"zone": self.sample}}})

    def write_map(self, ambiguous=False):
        rows = [{"ід": "meteo", "поля": ["field"]}]
        if ambiguous:
            rows.append({"ід": "other", "поля": ["field"]})
        self.write(self.weather / "метеоточки.json", {"точки": rows})

    def write_weather(self, *, missing=None, repeat=None, rain=None, et0=4.0, zero_phase=False):
        rows = ["latitude,longitude", "49.0,29.0", "",
                "time,precipitation_sum (mm),et0_fao_evapotranspiration (mm)"]
        for i in range((self.end - self.start).days):
            day = self.start + timedelta(days=i)
            precipitation = rain if rain is not None else (20.0 if i % 12 == 0 else 0.0)
            if missing == i:
                precipitation = ""
            demand = 0.0 if zero_phase and i < 55 else et0
            line = f"{day},{precipitation},{demand}"
            rows.append(line)
            if repeat == i:
                rows.append(line)
        (self.weather / "meteo.csv").write_text("\n".join(rows), encoding="utf-8")

    def calculate(self, **kwargs):
        return зібрати(self.field, сезон=2024, **kwargs)

    def calendar_fixture(self):
        self.season.update(культура="Пшениця озима", посів="2023-10-01", збирання="2024-07-12")
        self.write_season()
        rows = ["latitude,longitude", "49.0,29.0", "", "time,precipitation_sum (mm),et0_fao_evapotranspiration (mm)",
                "2023-05-01,1,3", "2023-05-02,1,3", "2024-05-01,0,4", "2024-05-02,0,5"]
        (self.weather / "meteo.csv").write_text("\n".join(rows), encoding="utf-8")
        return {"сезон": 2024, "поле": "field", "2024": dict(self.season), "погодна_зона": "meteo",
                "погода_фаз": [{"фаза": "вихід у трубку — колосіння", "вікно": ["2024-05-01","2024-05-02"],
                                 "2024": {"дні": 2, "опади_мм": 0.0, "ET0_мм": 9.0, "баланс_мм": -9.0},
                                 "проти_35_сезонів": {"баланс_мм": {"сезонів": 1, "норма_медіана": -4.0}}}]}

    def test_calendar_revision_uses_only_consulted_windows_and_columns(self):
        facts = self.calendar_fixture()
        out = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertEqual(out["стан_рішення"], "релевантно")
        csv_file = self.weather / "meteo.csv"
        with csv_file.open("a", encoding="utf8") as stream:
            stream.write("\n2025-01-01,0,5\n")
        next_day = експозиція_сезону(facts, 2024, тека_поля=self.field)
        weather_source = lambda result: next(s for s in result["джерела"] if s["тип_джерела"] == "добовий_реаналіз")
        self.assertNotEqual(weather_source(out)["файл_sha256"], weather_source(next_day)["файл_sha256"])
        self.assertEqual(out["revision"], next_day["revision"])
        self.assertEqual(weather_source(out)["підзначення_sha256"], weather_source(next_day)["підзначення_sha256"])
        facts["погода_фаз"][0]["2024"]["сонце_МДж"] = 2.3
        self.assertEqual(експозиція_сезону(facts, 2024, тека_поля=self.field)["revision"], out["revision"])
        # Інший розподіл ET0 в аналогу за незмінної суми потребує іншої ревізії.
        csv_file.write_text(csv_file.read_text(encoding="utf8").replace("2023-05-01,1,3", "2023-05-01,1,2")
                            .replace("2023-05-02,1,3", "2023-05-02,1,4"), encoding="utf8")
        changed = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertEqual(changed["фази"], out["фази"])
        self.assertNotEqual(changed["revision"], out["revision"])

    def test_zero_comparison_needs_full_season_and_missing_reference_is_unknown(self):
        facts = self.calendar_fixture()
        row = facts["погода_фаз"][0]
        row["2024"].update(опади_мм=2.0, ET0_мм=6.0, баланс_мм=-4.0)
        path = self.weather / "meteo.csv"
        path.write_text(path.read_text(encoding="utf8").replace("2024-05-01,0,4", "2024-05-01,1,3")
                        .replace("2024-05-02,0,5", "2024-05-02,1,3"), encoding="utf8")
        self.assertEqual(експозиція_сезону(facts, 2024, тека_поля=self.field)["стан_рішення"], "потрібні_дані")
        self.season.update(посів="2024-05-01", збирання="2024-05-02")
        self.write_season()
        facts["2024"] = dict(self.season)
        zero = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertTrue(zero["повне_покриття_сезону"])
        self.assertEqual(zero["стан_рішення"], "без_зміни_за_наявними_даними")
        row.pop("проти_35_сезонів")
        missing = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertEqual(missing["стан_рішення"], "потрібні_дані")
        self.assertNotEqual(missing["revision"], zero["revision"])

    def test_model_and_input_gaps_remain_distinct(self):
        self.season.update(культура="Пшениця озима")
        self.write_season()
        out = self.calculate()
        self.assertIsNone(out["для_поля"])
        state = out["стани_рішень"]["сівба"]
        self.assertEqual(state["стан"], "потрібна_перевірка")
        self.assertEqual(state["доказовість"], "непідключений придатний варіант моделі")
        self.assertIn("Виконавцю", state["чому"])
        self.write(self.history / "загальне.json", {"роки": {"2024": self.season, "2023": {"культура": "Соя"}}})
        mixed = self.calculate()
        self.assertIsNone(mixed["для_поля"])
        self.assertIn("невиконані умови", mixed["стани_рішень"]["сівба"]["чому"])
        self.assertEqual({x["вид_прогалини"] for x in mixed["перевірені_сезони"]},
                         {"межа_реалізації_методу", "умови_або_входи"})


    def test_winter_exposure_checks_calendar_and_raw_without_yield(self):
        facts = self.calendar_fixture()
        got = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertEqual(got["стан"], "оцінено")
        self.assertEqual((got["фази"][0]["контраст_мм"], got["фази"][0]["сезонів_бази"]), (-5.0, 1))
        self.assertEqual(got["пропуски"], [])
        self.assertEqual(експозиція_сезону(facts, 2023, тека_поля=self.field)["стан"], "не_оцінено")
        self.assertEqual(експозиція_сезону(facts, 2024)["стан"], "не_оцінено")
        self.assertEqual(експозиція_сезону(facts, 2024, тека_поля=self.field, дата_знань="2024-05-01")["стан"], "не_оцінено")

    def test_winter_incomplete_analog_excludes_only_comparison(self):
        facts = self.calendar_fixture()
        csv_file = self.weather / "meteo.csv"
        csv_file.write_text(csv_file.read_text(encoding="utf-8").replace("2023-05-02,1,3\n", ""), encoding="utf-8")
        got = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertEqual(got["стан"], "частково")
        self.assertEqual(got["фази"][0]["баланс_мм"], -9.0)
        self.assertIsNone(got["фази"][0]["контраст_мм"])
        self.assertTrue(got["пропуски"])

    def test_winter_missing_current_day_and_mismatched_aggregate(self):
        facts = self.calendar_fixture()
        key = {"тека_поля": self.field}
        facts["погода_фаз"][0]["2024"]["баланс_мм"] = -10.0
        self.assertFalse(експозиція_сезону(facts, 2024, **key)["фази"])
        facts = self.calendar_fixture()
        csv_file = self.weather / "meteo.csv"
        csv_file.write_text(csv_file.read_text(encoding="utf-8").replace("2024-05-02,0,5", ""), encoding="utf-8")
        self.assertFalse(експозиція_сезону(facts, 2024, **key)["фази"])
        self.assertFalse(експозиція_сезону(dict(facts, поле="elsewhere"), 2024, **key)["фази"])

    def test_joint_scenario_without_yield_price_or_area(self):
        factor = self.calculate()
        self.assertIsNone(factor["для_поля"])
        v = factor["значення_поля"]
        self.assertEqual(v["діб"], (self.end - self.start).days)
        z = v["зони"][0]
        self.assertEqual(len(z["фази"]), 4)
        self.assertAlmostEqual(z["eta_мм"] / z["etc_мм"], z["eta_etc_сезону"], places=5)
        self.assertAlmostEqual(z["модельна_нестача_врожаю_pct"],
                               100*z["Ky"]["ky"]*(1-z["eta_etc_сезону"]), places=3)
        self.assertEqual(v["пріоритет_перевірки"]["eta_etc"], min(s["eta_etc"] for s in z["фази"]))
        self.assertFalse(v["проба_як_пізніший_проксі"])
        self.assertIsNone(factor["історичний_вплив_т_га"])
        self.assertIsNone(factor["історичний_вплив_грн"])
        self.assertEqual(factor["стани_рішень"]["сівба"]["стан"], "релевантно")
        self.assertTrue(all(s.get("підзначення_sha256") for s in factor["джерела"]))
        json.dumps(factor, allow_nan=False)

    def test_neutral_control_and_active_date(self):
        baseline = self.calculate()
        self.season.update({"урожай_т_га": 1.9, "гібрид": "контроль"})
        self.write_season()
        self.assertEqual(self.calculate(), baseline)
        new_start = (self.start + timedelta(days=8)).isoformat()
        self.season.update({"посів": new_start, "дата_посіву_у_джерелі": new_start})
        self.write_season()
        new = self.calculate()
        self.assertNotEqual(new["значення_поля"]["зони"][0]["дефіцит_ET_мм"],
                            baseline["значення_поля"]["зони"][0]["дефіцит_ET_мм"])
        self.assertNotEqual(new["revision"], baseline["revision"])
        self.assertEqual(new["finding_id"], baseline["finding_id"])

    def test_unknown_vs_after_season_soil(self):
        self.sample["дата_відбору"] = "2025-01-01"
        self.write_soil()
        self.assertTrue(self.calculate()["значення_поля"]["проба_як_пізніший_проксі"])
        self.assertIsNone(self.calculate(дата_знань="2024-12-31")["значення_поля"])
        self.assertIsNone(self.calculate(режим="рішення", дата_знань="2026-04-01")["значення_поля"])

    def test_missing_or_duplicate_day_and_zero_demand_stage(self):
        for kwargs in (dict(missing=30), dict(repeat=57), dict(zero_phase=True)):
            with self.subTest(kwargs=kwargs):
                self.write_weather(**kwargs)
                self.assertIsNone(self.calculate()["значення_поля"])

    def test_genuine_zero_does_not_request_a_stress_priority(self):
        self.write_weather(rain=30.0)
        got = self.calculate()
        self.assertEqual(got["значення_поля"]["модельна_нестача_врожаю_pct"], [0.0, 0.0])
        self.assertIsNone(got["значення_поля"]["пріоритет_перевірки"])
        self.assertEqual(got["стани_рішень"]["сівба"]["стан"], "без_зміни_за_наявними_даними")

    def test_unknown_ky_shows_physical_exposure(self):
        self.season["культура"] = "Гречка"
        self.write_season()
        got = self.calculate()["значення_поля"]
        self.assertIsNotNone(got["зони"][0]["eta_etc_сезону"])
        self.assertIsNone(got["модельна_нестача_врожаю_pct"])
        self.assertIn("KY", got["зони"][0]["причина_без_відгуку"])

    def test_temporal_scope_and_station(self):
        self.assertIsNone(self.calculate(дата_знань="2024-06-01")["значення_поля"])
        self.write_map(ambiguous=True)
        self.assertIsNone(self.calculate()["значення_поля"])
        self.write_map()
        self.season.update(посів="2024-05-02")
        self.write_season()
        self.assertIn("суперечить", self.calculate()["для_поля"])

    def test_winter_records_implementation_limit_without_adopting_spring(self):
        self.season["культура"] = "Пшениця озима"
        self.write_season()
        got = self.calculate()
        self.assertIsNone(got["значення_поля"])
        self.assertEqual(got["перевірені_сезони"][0]["вид_прогалини"], "межа_реалізації_методу")

    def test_winter_readiness_checks_actual_layers_without_inventing_root_water(self):
        self.season.update(культура="Пшениця озима", посів="2023-12-30", збирання="2024-01-03")
        self.write_season()
        header = ("time,precipitation_sum (mm),et0_fao_evapotranspiration (mm),"
                  "soil_moisture_0_to_7cm_mean (m³/m³),soil_temperature_0_to_7cm_mean (°C),snowfall_sum (cm)")
        days = [(date(2023, 12, 30) + timedelta(days=i)).isoformat() for i in range(5)]
        csv_file = self.weather / "meteo.csv"
        csv_file.write_text("\n".join(["latitude,longitude", "49.0,29.0", "", header] +
                                      [f"{day},1,2,0.24,2,1" for day in days]), encoding="utf-8")
        result = self.calculate()
        readiness = result["перевірені_сезони"][0]["готовність_весняного_маршруту"]
        self.assertTrue(readiness["погодні_входи"]["опади_ET0"])
        self.assertTrue(readiness["погодні_входи"]["вологість_0_7_см"])
        self.assertTrue(readiness["погодні_входи"]["снігопад_см"])
        self.assertFalse(readiness["погодні_входи"]["SWE_мм"])
        self.assertFalse(readiness["погодні_входи"]["вологість_7_28_см"])
        self.assertEqual(readiness["стан"], "не_готово")
        self.assertIsNone(readiness["кореневий_баланс"])
        self.assertIsNone(readiness["історичний_вплив_т_га"])
        self.assertIsNone(result["значення_поля"])
        self.season["гібрид"] = "нейтральна назва"
        self.write_season()
        self.assertEqual(self.calculate()["перевірені_сезони"][0]["готовність_весняного_маршруту"], readiness)
        deep_header = header + ",soil_moisture_7_to_28cm_mean (m³/m³),soil_moisture_28_to_100cm_mean (m³/m³)"
        csv_file.write_text(csv_file.read_text(encoding="utf-8").replace(header, deep_header)
                            .replace(",0.24,2,1", ",0.24,2,1,0.23,0.22"), encoding="utf-8")
        deep = self.calculate()["перевірені_сезони"][0]["готовність_весняного_маршруту"]
        self.assertTrue(deep["погодні_входи"]["вологість_7_28_см"])
        self.assertIn("кандидат", deep["альтернативи_ініціалізації"]["ERA5_Land_шари"])
        self.assertEqual(deep["стан"], "не_готово")
        csv_file.write_text(csv_file.read_text(encoding="utf-8").replace(f"{days[2]},1,2,0.24,2,1,0.23,0.22\n", ""), encoding="utf-8")
        missing = self.calculate()["перевірені_сезони"][0]["готовність_весняного_маршруту"]
        self.assertFalse(missing["погодні_входи"]["опади_ET0"])
        self.assertFalse(missing["погодні_входи"]["вологість_0_7_см"])

    def test_verified_consecutive_calendar_anomaly_has_own_phase_denominator(self):
        facts = self.calendar_fixture()
        self.season.update(посів="2024-05-01", збирання="2024-05-04")
        self.write_season()
        facts["2024"] = dict(self.season)
        csv_file = self.weather / "meteo.csv"
        with csv_file.open("a", encoding="utf-8") as stream:
            stream.write("\n2023-05-03,1,3\n2023-05-04,1,3\n2024-05-03,0,6\n2024-05-04,0,7")
        facts["погода_фаз"].append({"фаза": "наступне вікно", "вікно": ["2024-05-03", "2024-05-04"],
                                     "2024": {"дні": 2, "опади_мм": 0.0, "ET0_мм": 13.0, "баланс_мм": -13.0},
                                     "проти_35_сезонів": {"баланс_мм": {"сезонів": 1, "норма_медіана": -4.0}}})
        result = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertTrue(result["повне_покриття_сезону"])
        sequence = result["послідовність_нижче_медіани"]
        self.assertEqual((sequence["фаз"], sequence["діб"], sequence["сума_фазових_відхилень_мм"]), (2, 4, -14.0))
        self.assertIn("не медіана сезону", sequence["база"])
        facts["погода_фаз"][1].pop("проти_35_сезонів")
        incomplete = експозиція_сезону(facts, 2024, тека_поля=self.field)
        self.assertIsNone(incomplete["послідовність_нижче_медіани"])

    def test_sparse_context_records_attempt_even_without_stamp_or_source(self):
        self.write(self.history / "загальне.json", {"роки": {}})
        out = self.calculate()
        self.assertEqual(out["стани_рішень"]["водний_режим"]["джерело"][0]["метод"], "A1.9")
        self.assertEqual(out["стани_рішень"]["сівба"]["стан"], "потрібні_дані")
        self.assertIsNone(out["значення_поля"])


if __name__ == "__main__":
    unittest.main()
