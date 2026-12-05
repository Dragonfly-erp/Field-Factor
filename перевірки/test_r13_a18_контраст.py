"""A1.8 signed contrasts, missing baselines and independent primary reconstruction."""
import pathlib
import statistics
import sys
import types
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from перевірки.test_r13_блок1_фізичні_впливи import actual_functions, fixture, output_of_main, FIELD, CROP, YEAR
from перевірки.test_r13_методи import METHODS
from перевірки.test_r13_інтеграція_методів import production_route, selected

PRIMARY = pathlib.Path(__file__).resolve().parents[1] / "app/core/аналітика_поля/гроші_первинні.py"


class GroupWeatherTests(unittest.TestCase):
    def test_signed_contrasts_same_yield_price_area(self):
        for actual, expected in [(0.8, -1), (0.6, 0), (0.4, 2)]:
            with self.subTest(actual=actual):
                estimate = METHODS.group_weather_contrast([("field", actual, 0.6)], recorded_yield_t_ha=4,
                                                          price_uah_t=1000, area_ha=2)
                self.assertAlmostEqual(estimate["т_га"], expected)
                self.assertAlmostEqual(estimate["типовий_урожай_т_га"], 4 + expected)
                self.assertAlmostEqual(estimate["грн"], expected * 2000)

    def test_group_median_excludes_invalid_model_members(self):
        rows = [("a", 0.5, 0.5), ("b", 0.5, 0.75), ("c", 0.8, 0.4)]
        invalid = [(str(i), x, y) for i, (x, y) in enumerate(
            [(0, 1), (-0.5, 0.5), (None, 0.5), ("0.5", 0.5), (True, 0.5), (1, float("nan")), (1, 1.1)])]
        out = METHODS.group_weather_contrast(rows + invalid)
        self.assertEqual(out["полів_у_групі"], 3)
        self.assertEqual(out["контраст_частка"], 0)
        self.assertEqual(out["відношення_від_до"], [0.5, 1.5])
        self.assertIsNone(METHODS.group_weather_contrast(invalid))

    def test_relative_without_yield_money_without_area(self):
        group = [("a", 0.8, 0.6)]
        out = METHODS.group_weather_contrast(group)
        self.assertAlmostEqual(out["контраст_частка"], -0.25)
        self.assertIsNone(out["типовий_урожай_т_га"])
        self.assertIsNone(out["т_га"])
        out = METHODS.group_weather_contrast(group, recorded_yield_t_ha=4, price_uah_t=1000)
        self.assertAlmostEqual(out["грн_га"], -1000)
        self.assertIsNone(out["грн"])

    def test_no_field_median_independent_route_and_rapeseed_chronology(self):
        ns = fixture(yield_t_ha=4.0)
        ns["МЕДІАНА"] = {}
        ns["БАЗА"][FIELD] = ns["база_поля"](FIELD)
        ns["МЕТОДИ"] = METHODS
        ns["ПОЛЯ"][FIELD]["поле"]["метеоточка_id"] = "station"
        key = ("station", CROP, YEAR)
        ns["ВОДА"] = {key: [(FIELD, 0.8, 0.6)]}
        ns["КАЛЕНДАРІ_ВОДИ"] = {key: {FIELD: {"причина": None, "початок_моделі": "2025-10-01",
                                             "збирання_попередника": "2025-09-01"}}}
        actual_functions(ns, names=["погода_року"])
        result = output_of_main(ns)["поля"][FIELD]
        self.assertFalse(result["база"]["в_базі"])
        self.assertAlmostEqual(result["погода_року"]["т_га"], -1)
        self.assertEqual(result["методичний_відбір"]["methods"][0]["decision"], "chosen")
        for crop, expected in [(CROP, "chosen"), ("Ріпак озимий", "rejected")]:
            row = {"поле": FIELD, "база": {"культура": crop},
                   "погода_року": METHODS.group_weather_contrast([("a", 0.8, 0.6)])}
            row["погода_року"]["календар_групи"] = [{**ns["КАЛЕНДАРІ_ВОДИ"][key][FIELD], "поле": FIELD}]
            attempts = METHODS.attempts_from_money_record(row, 2026)
            checked = METHODS.select_historical_methods({"crop": crop, "season": 2026}, attempts)["methods"][0]
            self.assertEqual(checked["decision"], expected)
            self.assertIsNone(checked["effect_t_ha"])

    def test_complete_group_calendar_and_rejected_raw_audit(self):
        model = {"строки": [{"зсув": 0, "дата": "2025-10-01"}], "стадії": [{"фаза": "дозрівання", "по": "2026-07-20"}],
                 "частка": 0.8, "норма": 0.6}
        history = {YEAR: {"культура": CROP, "посів": "2025-10-01", "збирання": "2026-07-20"}}
        valid = METHODS.weather_member_calendar(FIELD, CROP, int(YEAR), model, history)
        self.assertIsNone(valid["причина"])
        group = ("station", CROP, YEAR)
        for changes in [{"збирання": None}, {"збирання": "2026-07-01"},
                        {"культура": "інша"}, {"посів": "2025-11-01"}, {"рід": "план"}]:
            with self.subTest(changes=changes):
                other = METHODS.weather_member_calendar("other", CROP, int(YEAR), model,
                                                        {YEAR: {**history[YEAR], **changes}})
                self.assertTrue(other["причина"])
                ns = fixture(yield_t_ha=4.0)
                ns["МЕТОДИ"] = METHODS
                ns["ПОЛЯ"][FIELD]["поле"]["метеоточка_id"] = "station"
                ns["ВОДА"] = {group: [(FIELD, 0.8, 0.6), ("other", 0.8, 0.6)]}
                ns["КАЛЕНДАРІ_ВОДИ"] = {group: {FIELD: valid, "other": other}}
                actual_functions(ns, names=["погода_року"])
                record = output_of_main(ns)["поля"][FIELD]
                self.assertNotIn("погода_року", record)
                self.assertAlmostEqual(record["погода_року_аудит"]["модельне_відношення_до_перевірки"], 0.75)
                self.assertEqual(record["методичний_відбір"]["methods"][0]["decision"], "rejected")

    def test_four_daily_model_phases_cannot_contain_a_calendar_gap(self):
        from datetime import date, timedelta
        from app.core import водний_баланс as water

        start, days, crop = date(2026, 5, 2), 130, "Соя"
        end = start + timedelta(days=days - 1)
        stages = water.стадії_доби(water.параметри()["культури"][crop], days)
        windows = [{"фаза": name, "з": (start + timedelta(days=stages.index(i))).isoformat(),
                    "по": (end - timedelta(days=stages[::-1].index(i))).isoformat()}
                   for i, name in enumerate(water.СТАДІЇ)]
        history = {"2026": {"культура": crop, "посів": start.isoformat(), "збирання": end.isoformat()}}
        model = {"частка": 0.8, "норма": 0.6, "днів": days, "стадії": windows,
                 "строки": [{"зсув": 0, "дата": start.isoformat(), "днів": days, "частка": 0.8}]}
        self.assertIsNone(METHODS.weather_member_calendar(FIELD, crop, 2026, model, history)["причина"])
        windows[1]["з"] = (date.fromisoformat(windows[1]["з"]) + timedelta(days=1)).isoformat()
        self.assertIn("фаз", METHODS.weather_member_calendar(FIELD, crop, 2026, model, history)["причина"])

    def test_missing_model_window_is_not_a_zero_effect(self):
        row = {YEAR: {"культура": CROP, "посів": "2025-10-01", "збирання": "2026-07-20"}}
        model = {"строки": [], "стадії": [], "частка": 0.9, "норма": 0.9}
        check = METHODS.weather_member_calendar(FIELD, CROP, int(YEAR), model, row)
        self.assertIn("меж сезону", check["причина"])

    def test_bad_price_never_turns_signed_group_effect_into_money(self):
        route = production_route()
        for price in ("invalid", -100, True, float("inf")):
            with self.subTest(price=price):
                quote = {"crop": CROP, "quote_date": "2026-01-01", "price_class": "farm",
                         "source_vat_treatment": "SOURCE_STATES_VAT_INCLUDED", "price_uah_t": price}
                ref = {key: quote[key] for key in ("quote_date", "price_class")}
                ns = {"ЦІНИ_Ф": {"active_reference": {CROP: {**ref, "source": "fixture"}}, "records": [quote]},
                      "МЕТОДИ": METHODS}
                actual_functions(ns, names=["ціни"])
                self.assertNotIn(CROP, ns["ціни"]())
                record = selected(weather="chosen", price=price)
                record["погода_року"] = METHODS.group_weather_contrast(
                    [("field", 0.8, 0.6)], recorded_yield_t_ha=4, price_uah_t=price, area_ha=2)
                row = next(item for item in route(FIELD, record) if item.get("method_id") == "A1.8")
                self.assertAlmostEqual(row["т_га"], -1)
                self.assertIsNone(row["грн_га"])
                self.assertIsNone(row["грн"])

    def test_model_stages_belong_to_same_zero_offset_and_harvest_year(self):
        crop = "Пшениця озима"
        start, end = "2025-10-01", "2026-07-20"
        history = {YEAR: {"культура": crop, "посів": start, "збирання": end}}
        stages = [{"фаза": "вегетативна", "з": start, "по": "2026-06-01"},
                  {"фаза": "дозрівання", "з": "2026-06-02", "по": end}]
        model = {"строки": [{"зсув": 0, "дата": start, "днів": 293, "частка": 0.8}],
                 "днів": 293, "стадії": stages, "частка": 0.8, "норма": 0.6}
        check = lambda value, rows=history: METHODS.weather_member_calendar(FIELD, crop, int(YEAR), value, rows)["причина"]
        self.assertIsNone(check(model))
        self.assertIsNone(check({**model, "стадії": [{"фаза": "дозрівання", "по": end}]}))
        for variant in [
            {"стадії": [{"фаза": "дозрівання", "по": start}]},
            {"стадії": [{"фаза": "дозрівання", "по": "2025-12-15"}]},
            {"стадії": [stages[0], {**stages[-1], "з": "2026-05-01"}]},
            {"стадії": [{**stages[0], "по": "2025-09-01"}, stages[1]]},
            {"днів": 200}, {"строки": [{**model["строки"][0], "частка": 0.7}]},
            {"дата_сівби": "медіана дат господарства (дати сівби в журналі немає)"},
        ]:
            with self.subTest(variant=variant):
                self.assertTrue(check({**model, **variant}))
        for key, value in [("впевненість_дати_посіву", "низька"), ("джерело_дати_посіву", "аналог"),
                           ("дата_посіву_у_джерелі", "2025-10-05")]:
            self.assertTrue(check(model, {YEAR: {**history[YEAR], key: value}}))

    def test_primary_reproduction_and_two_signed_range_endpoints(self):
        members = [("a", 0.8, 0.4), ("b", 0.8, 0.6)]
        group = {("station", CROP, YEAR): members}
        gross = types.SimpleNamespace(ВОДА=group, ПОЛЯ={FIELD: {"поле": {"метеоточка_id": "station"}}}, j=lambda p: {})
        gross.ПОЛЯ.update({name: {"заг": {YEAR: {"культура": CROP, "посів": "2025-10-01",
                                                     "збирання": "2026-07-20"}}} for name in ("a", "b")})
        ns = {"ГР": gross, "Р": YEAR, "ЗАГ": {name: pathlib.Path(".") for name in ("a", "b")}, "С": types.SimpleNamespace(Г=pathlib.Path(".")),
              "дж": lambda *a, **kw: {}, "сег": str, "st": statistics, "ДОПУСК_ГРН": 0.01}
        actual_functions(ns, PRIMARY, ["погода", "діапазон", "чутливість", "близько"])
        base = {"урожай": 4, "площа": 2, "ціна": 1000, "культура": CROP, "записаний": True}
        weather = METHODS.group_weather_contrast(members, recorded_yield_t_ha=4, price_uah_t=1000, area_ha=2)
        _, check, _ = ns["погода"](FIELD, base, weather)
        self.assertTrue(check["відтворено"])
        row = {"питання": "резерв", "що": "погода сезону", "грн": weather["грн"]}
        interval = ns["чутливість"](row, base, {"погода_року": weather})["діапазон"]
        self.assertAlmostEqual(interval["від"], -4000)
        self.assertAlmostEqual(interval["до"], -2000)
        self.assertLess(interval["від"], weather["грн"])
        self.assertGreater(interval["до"], weather["грн"])


if __name__ == "__main__":
    unittest.main()
