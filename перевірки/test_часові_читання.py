# -*- coding: utf-8 -*-
"""Три читання одного контексту · J, S, F · і одна адреса.

Що стережуть ці перевірки:

· ОДНА АДРЕСА. Ключ контексту містить усі дев'ять складників, і для
  озимих рік сівби живе окремо від сезону збирання. Кеш реально
  інвалідується кожним складником — включно з версією приватних
  оголошень, бо інакше зміна оголошеного міжряддя мовчки повертала б
  старий висновок;
· J НЕ БАЧИТЬ ФАКТИЧНОЇ ПОГОДИ СЕЗОНУ. Зміна лише фактичного сезону
  не змінює J ні на байт (A11);
· ЧАСТОТИ — НЕ ДОСЛІДИ. `n_in/n_below/n_above/n_conflict/n_unknown`
  і `N` рахуються окремо, жодного `p_min` не вводиться;
· ПОРОЖНЯ ОПОРА НЕ ЗГОДА. Нуль повністю оцінених років дає
  `agreement = None`, а не `True`;
· ОДНАКОВІСТЬ ПРИСУДІВ ≠ СТІЙКІСТЬ. Якщо погодний клас не
  обчислюється ні для одного року, продукт КАЖЕ, що погода у ворота
  не входить, замість вдавати стійке рішення;
· ПОГОДА СПРАВДІ РУХАЄ ЧИСЛО. Той самий записаний висів отримує
  РІЗНІ смуги книги в класах A і C — і це пороги `W09`, не вигадані;
· F НЕ ДЗЕРКАЛО S. Майбутнє рахується наново на цілих сценаріях, а
  без абсолютної бази т/га й гривня лишаються невизначеними;
· РОБОЧИЙ ПЕРІОД НЕ ВИРІШЕНО. 30/20/15 років — технічні кандидати, а
  не три затверджені норми, і період не підбирається під норму.
"""
import datetime
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import генотип as Г          # noqa: E402
from app.core.напрями import матриця as М          # noqa: E402
from app.core.напрями import норма_книга as КН     # noqa: E402
from app.core.напрями import погода_фази as ПФ     # noqa: E402
from app.core.напрями import часові_читання as ЧЧ  # noqa: E402

ҒРУНТ = {"cec": 18.0, "organic_matter": 3.4}
ГІБРИД = "насіння кукурудзи ЛГ30273 Форс Зеа Україна"


def факти(базис=М.ПОСІЯНІ, гібрид=ГІБРИД, **інше):
    і = Г.розібрати(гібрид)
    основа = dict({"recorded_basis": базис, "row_spacing_cm": 70.0,
                   "sowing_date": "2024-04-26",
                   "genotype_identity": і,
                   "genotype_characteristics": Г.характеристики(і)}, **ҒРУНТ)
    основа.update(інше)
    return основа


def _ряд(роки, опади_липня):
    """Синтетичний добовий ряд · рівно стільки, скільки треба вікну."""
    дати, опади, t, tmax, рад = [], [], [], [], []
    for рік in роки:
        д = datetime.date(рік, 1, 1)
        while д.year == рік:
            дати.append(д.isoformat())
            у_липні = д.month == 7
            # Рівний розподіл по липню, щоб сума була рівно заданою.
            опади.append((опади_липня[рік] / 31.0) if у_липні else 0.0)
            t.append(20.0)
            tmax.append(25.0)
            рад.append(20.0)
            д += datetime.timedelta(days=1)
    return {"дати": дати,
            "ряди": {ПФ.ОПАДИ: опади, ПФ.T_СЕРЕДНЯ: t,
                     ПФ.T_МАКС: tmax, ПФ.РАДІАЦІЯ: рад}}


class Адреса(unittest.TestCase):

    def test_усі_складники_названі(self):
        а = ЧЧ.адреса("ГОСП", "F-1", "MAIZE_GRAIN", 2024,
                      sowing_event="EV-1", temporal_view=ЧЧ.J,
                      scenario=None, input_snapshot="snap-1",
                      sowing_year=2024)
        for ключ in ("farm_id", "canonical_field_id", "crop_id",
                     "harvest_season", "sowing_year", "sowing_event_id",
                     "temporal_view", "scenario_id", "input_snapshot",
                     "method_version"):
            self.assertIn(ключ, а, ключ)

    def test_озимі_тримають_роки_окремо(self):
        """Ріпак, засіяний у серпні 2023-го, збирають у 2024-му."""
        а = ЧЧ.адреса("ГОСП", "F-1", "WINTER_OILSEED_RAPE", 2024,
                      sowing_year=2023)
        self.assertEqual(а["harvest_season"], 2024)
        self.assertEqual(а["sowing_year"], 2023)
        self.assertTrue(а["winter_crops_keep_sowing_and_harvest_years_apart"])
        self.assertTrue(
            а["a_resown_or_second_pass_is_not_merged_by_field_and_year"])

    def test_невідоме_читання_відхилено(self):
        with self.assertRaises(ValueError):
            ЧЧ.адреса("ГОСП", "F-1", "MAIZE_GRAIN", 2024,
                      temporal_view="J_SOMETHING_ELSE")

    def test_кеш_інвалідується_кожним_складником(self):
        а = ЧЧ.адреса("ГОСП", "F-1", "MAIZE_GRAIN", 2024,
                      temporal_view=ЧЧ.J, input_snapshot="snap-1")
        базовий = ЧЧ.ключ_кешу(а, "rules/1", "decl/1")
        # Версія ПРИВАТНИХ ОГОЛОШЕНЬ мусить рухати ключ: інакше зміна
        # оголошеного міжряддя мовчки повернула б старий висновок.
        self.assertNotEqual(базовий, ЧЧ.ключ_кешу(а, "rules/1", "decl/2"))
        self.assertNotEqual(базовий, ЧЧ.ключ_кешу(а, "rules/2", "decl/1"))
        інший_знімок = ЧЧ.адреса("ГОСП", "F-1", "MAIZE_GRAIN", 2024,
                                 temporal_view=ЧЧ.J,
                                 input_snapshot="snap-2")
        self.assertNotEqual(базовий,
                            ЧЧ.ключ_кешу(інший_знімок, "rules/1", "decl/1"))
        сценарій = ЧЧ.адреса("ГОСП", "F-1", "MAIZE_GRAIN", 2024,
                             temporal_view=ЧЧ.J, input_snapshot="snap-1",
                             scenario="SCN-1")
        self.assertNotEqual(базовий,
                            ЧЧ.ключ_кешу(сценарій, "rules/1", "decl/1"))

    def test_читання_входить_у_ключ(self):
        спільне = dict(farm="ГОСП", field="F-1", crop="MAIZE_GRAIN",
                       harvest_season=2024, input_snapshot="s")
        ключі = {ЧЧ.ключ_кешу(ЧЧ.адреса(temporal_view=ч, **спільне))
                 for ч in ЧЧ.ЧИТАННЯ}
        self.assertEqual(len(ключі), 3)


class ПогодаРухаєЧисло(unittest.TestCase):
    """Головне: контекст доходить до ОБЧИСЛЕННЯ, не лише до тексту."""

    def test_класи_A_і_C_дають_РІЗНІ_смуги_книги(self):
        ф = факти(базис=М.СХОЖІ)
        результати = {}
        for клас in ("A", "B", "C"):
            п = КН.присуд("Кукурудза на зерно", 75000.0,
                          dict(ф, weather_class=клас), ҒРУНТ)
            результати[клас] = (п["rule_id"],
                                п["reference_band"]["adjusted_from"],
                                п["reference_band"]["adjusted_to"],
                                п["suitability"])
        # Вологий клас: 75 000 всередині смуги 75 000–92 000.
        self.assertEqual(результати["A"][0], "C-K29")
        self.assertEqual(результати["A"][1], 75000.0)
        self.assertEqual(результати["A"][2], 92000.0)
        self.assertEqual(результати["A"][3],
                         "RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS")
        # Посушливий клас: інший рядок, інша смуга, інший присуд.
        self.assertEqual(результати["C"][0], "C-K28")
        self.assertEqual(результати["C"][1], 55000.0)
        self.assertEqual(результати["C"][2], 66000.0)
        self.assertEqual(результати["C"][3],
                         "RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE")
        # Смуги справді різні — це не одне число під двома назвами.
        self.assertNotEqual(результати["A"][1:3], результати["C"][1:3])

    def test_пороги_класу_саме_книжкові(self):
        """A ≥60, B 40–<60, C <40 — дослівно з `W09`."""
        правило = next(р for р in М.матриця()["weather_rules"]
                       if р["ID"] == "W09")
        межа = правило["Числова межа / база"]
        self.assertIn("A: ≥60", межа)
        self.assertIn("B: 40–<60", межа)
        self.assertIn("C: <40", межа)
        self.assertIn("30-денне фазове вікно", межа)
        self.assertIn("експертна класифікація", правило["Обмеження"])

    def test_клас_не_домислюється_без_фази(self):
        ф = факти(базис=М.СХОЖІ)
        п = М.підібрати("Кукурудза на зерно", dict(ф, weather_class=None))
        причини = {пр for c in п["conditional_scenarios"]
                   for пр in c["unknown_dimensions"]}
        self.assertIn(М.ПР_КЛАС_НЕМА, причини)

    def test_якісна_фраза_погоди_це_застереження_не_відмова(self):
        """Інакше покриття впало б через ФОРМУЛЮВАННЯ книги (Р-7)."""
        рядок = next(р for р in М.нормові_рядки(М.РІПАК)
                     if р["rule_id"] == "V-R10")
        пог = рядок["predicates"]["weather_class"]
        self.assertEqual(пог["state"], "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT")
        ок, чому = М._клас_підходить(пог, None)
        self.assertTrue(ок)
        self.assertIsNone(чому)
        з = М.застереження_рядка(рядок, {})
        виміри = {x["dimension"] for x in з}
        self.assertIn("WEATHER", виміри)


class ЧитанняJ(unittest.TestCase):

    def setUp(self):
        self.роки = list(range(1994, 2024))
        # Половина років вологі, половина посушливі.
        сума = {р: (80.0 if р % 2 == 0 else 30.0) for р in self.роки}
        self.ряд = _ряд(self.роки, сума)

    def test_нерозміщене_вікно_називається_а_не_підставляється(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_VT_R1_30D",
                         datetime.date(2024, 4, 26))
        self.assertEqual(j["state"], ПФ.НЕ_РОЗМІЩЕНЕ)
        self.assertEqual(j["N"], 0)
        self.assertIsNone(j["agreement"])
        self.assertIn("фенологія", j["why"])
        self.assertTrue(j["what_would_place_the_window"])

    def test_роки_прочитані_і_n_над_N_ведеться(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertEqual(j["state"], "J_EVALUATED")
        self.assertEqual(j["N"], len(self.роки))
        self.assertEqual(sum(j["counts"].values()), j["N"])
        self.assertEqual(len(j["years"]), j["N"])

    def test_порожня_опора_не_стає_згодою(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertEqual(j["years_fully_evaluated"], 0)
        self.assertIsNone(j["agreement"])
        self.assertTrue(j["agreement_is_only_within_coverage"])

    def test_однаковість_присудів_не_оголошується_стійкістю(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertFalse(j["weather_reaches_the_workbook_gate"])
        self.assertIn("не входить", j["why_weather_does_not_reach_the_gate"])

    def test_жодного_p_min(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertTrue(j["no_minimum_share_threshold_was_introduced"])
        self.assertTrue(j["these_are_frequencies_of_conditional_assessments"])
        self.assertFalse(j["not_a_frequency_of_actual_rate_trials"] is False)

    def test_відсутній_архівний_прогноз_це_стан_даних(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertEqual(j["archived_forecast"], ЧЧ.БЕЗ_АРХІВНОГО_ПРОГНОЗУ)
        self.assertIn("не твердження", j["why_forecast_state"])

    def test_J_не_бачить_фактичної_погоди_сезону(self):
        """A11 · зміна лише фактичного сезону не змінює J."""
        дата = datetime.date(2024, 4, 26)
        j1 = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                          self.ряд, "MAIZE_OWNER_LOCAL_JULY", дата)
        # Той самий ряд, але сезон рішення додає ЕКСТРЕМАЛЬНИЙ рік 2024.
        сума = {р: (80.0 if р % 2 == 0 else 30.0) for р in self.роки}
        сума[2024] = 400.0
        ряд2 = _ряд(self.роки + [2024], сума)
        j2 = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                          ряд2, "MAIZE_OWNER_LOCAL_JULY", дата)
        self.assertEqual(j1["N"], j2["N"])
        self.assertEqual([y["year"] for y in j1["years"]],
                         [y["year"] for y in j2["years"]])
        self.assertEqual(j1["counts"], j2["counts"])
        self.assertTrue(j1["the_actual_season_is_excluded_by_definition"])

    def test_кандидати_періоду_СПРАВДІ_приходять(self):
        """Порожній перелік кандидатів = чутливість до періоду зникла.

        Перша редакція читала ключ `periods`, якого в кліматології
        немає, тому перелік приходив порожнім — і J мовчки втрачав усю
        чутливість до робочого періоду, лишаючись «зеленим».
        """
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        кандидати = j["working_period_candidates"]
        self.assertTrue(кандидати, "перелік кандидатів періоду порожній")
        self.assertGreaterEqual(len(кандидати), 2)
        готові = [к for к in кандидати if к["state"] == "QUANTILES_READY"]
        self.assertTrue(готові)
        for к in готові:
            self.assertIsNotNone(к["p50_mm"], к["period_id"])
            self.assertTrue(к["quantiles_are_across_years_not_across_days"])
            self.assertTrue(к["per_year_sums_were_taken_first"])
        self.assertIsNone(j["chosen_working_period"])

    def test_робочий_період_не_вирішено_і_не_підібрано(self):
        j = ЧЧ.читання_J("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         self.ряд, "MAIZE_OWNER_LOCAL_JULY",
                         datetime.date(2024, 4, 26))
        self.assertEqual(j["working_period_state"], ЧЧ.ПЕРІОД_НЕ_ВИРІШЕНО)
        self.assertTrue(
            j["no_period_was_chosen_to_justify_the_recorded_rate"])
        self.assertIn("ТЕХНІЧНІ кандидати",
                      j["why_working_period_not_resolved"])


class ЧитанняF(unittest.TestCase):

    def test_F_не_дзеркало_і_без_абсолютної_бази_немає_тонн(self):
        f = ЧЧ.читання_F("Кукурудза на зерно", [70000.0, 80000.0],
                         факти(базис=М.СХОЖІ), ҒРУНТ,
                         [{"scenario_id": "SCN-A", "weather_class": "A"},
                          {"scenario_id": "SCN-C", "weather_class": "C"}])
        self.assertTrue(f["is_not_a_sign_flip_of_the_historical_reading"])
        self.assertTrue(f["t_ha_and_uah_are_undefined_without_an_absolute_base"])
        self.assertIn("Минуле Y0", f["why_no_absolute_base"])
        self.assertTrue(f["no_hidden_averaging_of_the_four_2x2_cells"])
        self.assertEqual(len(f["rows"]), 4)

    def test_кожен_сценарій_оцінено_ЦІЛИМ_і_вони_різні(self):
        f = ЧЧ.читання_F("Кукурудза на зерно", [75000.0],
                         факти(базис=М.СХОЖІ), ҒРУНТ,
                         [{"scenario_id": "SCN-A", "weather_class": "A"},
                          {"scenario_id": "SCN-C", "weather_class": "C"}])
        за_сценарієм = {р["scenario_id"]: р["outcome"] for р in f["rows"]}
        self.assertEqual(за_сценарієм["SCN-A"], ЧЧ.ВСЕРЕДИНІ)
        self.assertEqual(за_сценарієм["SCN-C"], ЧЧ.ВИЩЕ)
        for р in f["rows"]:
            self.assertTrue(р["evaluated_freshly_on_the_whole_scenario"])

    def test_рівні_ваги_не_прогноз(self):
        f = ЧЧ.читання_F("Кукурудза на зерно", [75000.0],
                         факти(базис=М.СХОЖІ), ҒРУНТ, [])
        self.assertTrue(f["equal_weight_scenarios_are_not_a_probabilistic_forecast"])
        self.assertIn("верифікованих імовірностей", f["why_not_probabilistic"])


class ЧитанняS(unittest.TestCase):

    def test_S_не_може_змінити_J(self):
        роки = list(range(1994, 2025))
        ряд = _ряд(роки, {р: 80.0 for р in роки})
        s = ЧЧ.читання_S("Кукурудза на зерно", 75000.0, факти(), ҒРУНТ,
                         ряд, "MAIZE_OWNER_LOCAL_JULY", 2024)
        self.assertTrue(s["this_reading_cannot_change_J"])
        self.assertTrue(s["rarity_is_not_unpredictability"])
        self.assertIn("P10–P90", s["why_rarity"])
        self.assertEqual(s["season"], 2024)


class ПрисудиЗакриті(unittest.TestCase):

    def test_кожен_присуд_книги_має_клас_року(self):
        """Новий присуд не стане тихо «усередині»."""
        self.assertEqual(set(ЧЧ.ПРИСУД_У_КЛАС), set(КН.Н.ПРИСУДИ))


class ЧутливістьУмов(unittest.TestCase):
    """§10 · який механізм справді рухає присуд, без довільних ваг."""

    def setUp(self):
        self.ф = факти(базис=М.СХОЖІ)
        self.умови = dict(ҒРУНТ)

    def test_погодний_клас_РУХАЄ_присуд_і_смугу(self):
        ч = КН.чутливість_умов("Кукурудза на зерно", 75000.0, self.ф,
                               self.умови)
        мех = {м["mechanism"]: м for м in ч["mechanisms"]}
        w = мех["WEATHER_CLASS_W09"]
        self.assertEqual(w["state"], "EVALUATED")
        self.assertTrue(w["verdict_changes_with_this_mechanism"])
        self.assertTrue(w["band_changes_with_this_mechanism"])
        self.assertIn("WEATHER_CLASS_W09", ч["mechanisms_that_move_the_verdict"])
        смуги = {(в["band_from"], в["band_to"]) for в in w["variants"]}
        self.assertIn((75000.0, 92000.0), смуги)
        self.assertIn((55000.0, 66000.0), смуги)

    def test_механізм_без_підтриманих_пар_НЕ_ОЦІНЕНИЙ(self):
        ч = КН.чутливість_умов("Кукурудза на зерно", 75000.0, self.ф,
                               self.умови)
        мех = {м["mechanism"]: м for м in ч["mechanisms"]}
        self.assertEqual(мех["SOWING_WINDOW"]["state"], "NOT_EVALUATED")
        self.assertIn("НЕ ВСТАНОВЛЕНА", мех["SOWING_WINDOW"]["why"])
        self.assertTrue(
            ч["a_mechanism_the_workbook_does_not_judge_is_not_evaluated_not_zero"])

    def test_ні_ваг_ні_відсотків_ні_гривень(self):
        ч = КН.чутливість_умов("Кукурудза на зерно", 75000.0, self.ф,
                               self.умови)
        self.assertTrue(ч["no_rank_is_multiplied_by_delta_y_or_uah"])
        self.assertTrue(ч["no_rank_is_a_share_of_the_yield_gap"])
        self.assertTrue(ч["this_block_creates_no_delta_y_and_no_money"])
        self.assertTrue(ч["full_shapley_or_sobol_is_not_a_closing_gate"])
        # ПЕРЕВІРЯЄТЬСЯ ВІДСУТНІСТЬ ЧИСЛА, А НЕ ПІДРЯДКА. Перша
        # редакція шукала «share_of» у тексті відповіді й ловила ВЛАСНЕ
        # ж заперечення `no_rank_is_a_share_of_the_yield_gap`. Ключ, що
        # ЗАПЕРЕЧУЄ частку, не є часткою.
        заборонені = ("uah_per_ha", "грн", "delta_y_t_ha", "share_of",
                      "weight", "percent")
        ключі = set()
        стек = [ч]
        while стек:
            x = стек.pop()
            if isinstance(x, dict):
                ключі.update(x.keys())
                стек.extend(x.values())
            elif isinstance(x, list):
                стек.extend(x)
        for к in ключі:
            if к.startswith(("no_", "why_", "this_", "a_", "full_")):
                continue           # це ЗАПЕРЕЧЕННЯ, а не величина
            for заборонене in заборонені:
                self.assertNotIn(заборонене, к,
                                 "ключ %s виглядає як вага або гривня" % к)

    def test_нерозділюваний_механізм_лишається_ОДНИМ(self):
        """Три стани W09 — один механізм, а не три незалежні ознаки."""
        ч = КН.чутливість_умов("Кукурудза на зерно", 75000.0, self.ф,
                               self.умови)
        назви = [м["mechanism"] for м in ч["mechanisms"]]
        self.assertEqual(назви.count("WEATHER_CLASS_W09"), 1)
        мех = {м["mechanism"]: м for м in ч["mechanisms"]}
        self.assertEqual(len(мех["WEATHER_CLASS_W09"]["variants"]), 3)
        self.assertTrue(ч["inseparable_mechanisms_stay_grouped"])
        self.assertIn("не три", ч["why_grouped"])

    def test_ціла_узгоджена_альтернатива_а_не_уламок(self):
        ч = КН.чутливість_умов("Кукурудза на зерно", 75000.0, self.ф,
                               self.умови)
        for м in ч["mechanisms"]:
            if м["state"] == "EVALUATED":
                self.assertTrue(
                    м["the_whole_consistent_alternative_was_substituted"],
                    м["mechanism"])
                self.assertTrue(м["no_weight_and_no_multiplier_was_applied"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
