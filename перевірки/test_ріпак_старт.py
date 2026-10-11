# -*- coding: utf-8 -*-
"""Погодний сигнал старту ріпаку · R1 §6 · і тригер `G9` з фактів.

Що стережуть ці перевірки:

· ПРОПУСК НЕ НУЛЬ. Вікно з пропущеною добою НЕ допускається до
  профілю — воно не стає вікном із меншою сумою;
· ОДИН ДОЩ — ОДНЕ СПОСТЕРЕЖЕННЯ. Перекриті ковзні вікна групуються в
  кластери, і суми перекритих вікон НЕ додаються: це була б та сама
  вода, порахована двічі. n/N агрегується за РОКАМИ;
· 12+8 мм ПРОХОДИТЬ профіль суми — і НЕ отримує ярлика «ідеальні
  сходи». Добові дані не доводять годинної інтенсивності;
· ТРИ ВІКНА ВІДНОСНО `S` НЕ ЗЛИВАЮТЬСЯ. Дощ до сівби входить у
  інформацію рішення, дощ після сівби — ні;
· СІТКА ЧУТЛИВОСТІ ПОРУЧ. 15/20/30 мм × 1/2/3 доби, і головне
  відображення позначене як КОНВЕНЦІЯ, а не як оптимум;
· ЖОДНОГО КОЕФІЦІЄНТА ВИЖИВАННЯ. Сухий проміжок — число, не вирок;
· ОБМЕЖЕННЯ ДАТ ВИДИМЕ. Широке `DT02` і вузьке `DT04` не виглядають
  однаково перевіреними, коли перевірено лише перші 10 дат;
· ВІКНА НЕ УСЕРЕДНЮЮТЬСЯ і жодне не зветься «обраним за історією» без
  rolling-origin перевірки;
· `G9` БЕРЕ ТРИГЕР ІЗ ФАКТІВ, а не з ручного прапорця, і порога, якого
  `W11` не дає, не вигадує. У читанні `J` ризик невідомий завжди.
"""
import datetime
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import матриця as М      # noqa: E402
from app.core.напрями import погода_фази as ПФ  # noqa: E402
from app.core.напрями import ріпак_старт as РС  # noqa: E402


def добові(пари):
    """`{дата: (опади, t, tmax)}` з `{(м, д): опади}` для 2000 року."""
    return {datetime.date(2000, м, д): (о, 18.0, 25.0)
            for (м, д), о in пари.items()}


class ВікнаІПропуски(unittest.TestCase):

    def test_пропуск_робить_вікно_НЕДОПУЩЕНИМ(self):
        д = добові({(8, 1): 12.0, (8, 3): 30.0})   # 8.02 відсутня
        усі, придатні, недоп = РС.вікна(
            д, datetime.date(2000, 8, 1), datetime.date(2000, 8, 3),
            20.0, 2)
        self.assertEqual(недоп, 2)
        self.assertEqual(придатні, [])
        for в in усі:
            self.assertEqual(в["state"], РС.ВІКНО_НЕДОПУЩЕНЕ)
            self.assertIsNone(в["sum_mm"])

    def test_пропуск_не_став_нулем_опадів(self):
        """Якби пропуск читався нулем, вікно просто не пройшло б поріг."""
        з_пропуском = добові({(8, 1): 25.0, (8, 3): 0.0})
        _, придатні, недоп = РС.вікна(
            з_пропуском, datetime.date(2000, 8, 1),
            datetime.date(2000, 8, 2), 20.0, 2)
        # 25 + «нуль» дало б 25 ≥ 20 і хибно придатне вікно.
        self.assertEqual(придатні, [])
        self.assertEqual(недоп, 1)

    def test_12_плюс_8_проходить_суму_без_ярлика(self):
        д = добові({(8, 10): 12.0, (8, 11): 8.0})
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(len(придатні), 1)
        self.assertEqual(придатні[0]["sum_mm"], 20.0)
        # Жодного слова про гарантовані сходи у відповіді немає.
        текст = repr(придатні[0]).lower()
        for ярлик in ("ideal", "guaranteed", "ідеальн", "гарант"):
            self.assertNotIn(ярлик, текст)

    def test_нижче_порога_не_проходить(self):
        д = добові({(8, 10): 11.0, (8, 11): 8.0})
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(придатні, [])

    def test_малий_дощ_не_відкидається_із_суми(self):
        """0,4 мм — це вода, а не нуль: без неї сума була б іншою."""
        д = добові({(8, 10): 19.8, (8, 11): 0.4})
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 11), 20.0, 2)
        self.assertEqual(len(придатні), 1)
        self.assertEqual(придатні[0]["sum_mm"], 20.2)


class Кластери(unittest.TestCase):

    def test_один_дощ_не_стає_кількома_спостереженнями(self):
        # Три послідовні дні дощу дають ДВА перекриті придатні вікна.
        д = добові({(8, 10): 10.8, (8, 11): 14.6, (8, 12): 13.9})
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 12), 20.0, 2)
        self.assertEqual(len(придатні), 2)
        гр = РС.кластери(придатні)
        self.assertEqual(len(гр), 1)
        self.assertEqual(гр[0]["windows"], 2)
        self.assertTrue(гр[0]["one_rain_is_one_observation_not_several"])

    def test_суми_перекритих_вікон_НЕ_додаються(self):
        д = добові({(8, 10): 10.8, (8, 11): 14.6, (8, 12): 13.9})
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 10),
                                  datetime.date(2000, 8, 12), 20.0, 2)
        гр = РС.кластери(придатні)
        сума_вікон = sum(в["sum_mm"] for в in придатні)
        # 25,4 + 28,5 = 53,9 — це 14,6 мм, порахована двічі.
        self.assertAlmostEqual(сума_вікон, 53.9, places=6)
        self.assertEqual(гр[0]["max_single_window_sum_mm"], 28.5)
        self.assertTrue(гр[0]["overlapping_window_sums_were_not_added"])
        self.assertNotIn("53.9", repr(гр))

    def test_два_окремі_дощі_це_два_кластери(self):
        д = добові({(8, 2): 10.8, (8, 3): 14.6,
                    (8, 20): 0.0, (8, 21): 0.0,
                    (8, 29): 3.4, (8, 30): 50.9})
        for д_ in [datetime.date(2000, 8, x) for x in range(4, 29)]:
            д.setdefault(д_, (0.0, 18.0, 25.0))
        _, придатні, _ = РС.вікна(д, datetime.date(2000, 8, 1),
                                  datetime.date(2000, 8, 30), 20.0, 2)
        гр = РС.кластери(придатні)
        self.assertEqual(len(гр), 2)


class СіткаЧутливості(unittest.TestCase):

    def test_девять_сполучень_і_головне_позначене(self):
        д = добові({(8, 10): 12.0, (8, 11): 8.0})
        с = РС.сітка_чутливості(д, datetime.date(2000, 8, 10),
                                datetime.date(2000, 8, 11))
        self.assertEqual(len(с), 9)
        головні = [g for g in с if g["is_the_main_display"]]
        self.assertEqual(len(головні), 1)
        self.assertEqual(головні[0]["threshold_mm"], 20.0)
        self.assertEqual(головні[0]["duration_days"], 2)

    def test_поріг_РОЗРІЗНЯЄ_а_не_просто_лежить(self):
        """Якби сітка не впливала, усі дев'ять клітин були б однакові."""
        д = добові({(8, 10): 12.0, (8, 11): 8.0})
        с = {(g["threshold_mm"], g["duration_days"]): g["qualifying_windows"]
             for g in РС.сітка_чутливості(д, datetime.date(2000, 8, 10),
                                          datetime.date(2000, 8, 11))}
        self.assertEqual(с[(15.0, 2)], 1)
        self.assertEqual(с[(20.0, 2)], 1)
        self.assertEqual(с[(30.0, 2)], 0)
        self.assertEqual(с[(15.0, 1)], 0)


class ВідносноСівби(unittest.TestCase):

    def setUp(self):
        self.д = добові({(8, 16): 0.0, (8, 17): 0.0, (8, 18): 11.0,
                         (8, 19): 12.0, (8, 20): 0.1,
                         (8, 21): 0.0, (8, 22): 25.0, (8, 23): 0.0})
        for x in range(24, 31):
            self.д[datetime.date(2000, 8, x)] = (0.0, 18.0, 25.0)

    def test_три_вікна_окремі_і_після_сівби_не_в_I0(self):
        r = РС.відносно_сівби(self.д, datetime.date(2000, 8, 20))
        self.assertEqual(r["state"], "SPLIT_READ")
        self.assertTrue(r["the_three_windows_are_not_merged"])
        self.assertTrue(r["before_sowing"]["enters_the_decision_information_I0"])
        self.assertFalse(r["after_sowing"]["enters_the_decision_information_I0"])
        self.assertIn("ще не існував", r["after_sowing"]["why"])

    def test_дощ_до_сівби_знайдено(self):
        r = РС.відносно_сівби(self.д, datetime.date(2000, 8, 20))
        # 18–19.08 дають 23 мм ≥ 20 за дві доби, і це ДО сівби.
        self.assertTrue(r["before_sowing"]["rain_window_ended_here"])
        self.assertEqual(r["before_sowing"]["qualifying_windows"], 1)

    def test_дощ_дня_сівби_не_оголошено_відомим_заздалегідь(self):
        r = РС.відносно_сівби(self.д, datetime.date(2000, 8, 20))
        д = r["on_the_sowing_day"]
        self.assertEqual(д["precipitation_mm"], 0.1)
        self.assertTrue(д["timing_relative_to_the_operation_is_unknown"])
        self.assertTrue(д["not_declared_known_in_advance"])


class СухоІТепло(unittest.TestCase):

    def test_жодного_коефіцієнта_виживання(self):
        д = {datetime.date(2000, 8, x): (0.0, 18.0, 25.0)
             for x in range(1, 20)}
        r = РС.сухий_і_тепло(д, datetime.date(2000, 8, 1),
                             datetime.date(2000, 8, 19))
        self.assertEqual(r["longest_dry_gap_days"], 19)
        self.assertEqual(r["survival_coefficient"], РС.БЕЗ_КОЕФІЦІЄНТА)
        self.assertTrue(
            r["no_numeric_emergence_or_overwintering_probability"])
        self.assertIn("не вирок", r["why_no_probability"])

    def test_база_нуль_і_GDD5_не_переноситься(self):
        д = {datetime.date(2000, 8, 1): (0.0, 10.0, 20.0)}
        r = РС.сухий_і_тепло(д, datetime.date(2000, 8, 1),
                             datetime.date(2000, 8, 1))
        self.assertEqual(r["heat_base_c"], 0.0)
        self.assertEqual(r["heat_sum_base_0_c"], 10.0)
        self.assertIn("GDD5", r["why_base_zero"])

    def test_пропуск_обриває_проміжок_а_не_продовжує(self):
        д = {datetime.date(2000, 8, 1): (0.0, 18.0, 25.0),
             datetime.date(2000, 8, 3): (0.0, 18.0, 25.0)}
        r = РС.сухий_і_тепло(д, datetime.date(2000, 8, 1),
                             datetime.date(2000, 8, 3))
        # Два сухі дні з пропуском між ними — це НЕ проміжок на три дні.
        self.assertEqual(r["longest_dry_gap_days"], 1)
        self.assertEqual(r["days_missing"], 1)
        self.assertTrue(r["a_missing_day_is_not_a_dry_day"])


class РікІВікна(unittest.TestCase):

    def _ряд(self, роки, серпневий_дощ):
        дати, опади, t, tmax = [], [], [], []
        for рік in роки:
            д = datetime.date(рік, 1, 1)
            while д.year == рік:
                дати.append(д.isoformat())
                опади.append(серпневий_дощ if (д.month == 8 and
                                               15 <= д.day <= 16) else 0.0)
                t.append(18.0)
                tmax.append(25.0)
                д += datetime.timedelta(days=1)
        return {"дати": дати, "ряди": {ПФ.ОПАДИ: опади, ПФ.T_СЕРЕДНЯ: t,
                                       ПФ.T_МАКС: tmax}}

    def test_обмеження_десяти_дат_ВИДИМЕ(self):
        ряд = self._ряд([2000], 0.0)
        д = РС._ряд_у_словник(ряд)
        широке = РС.рік_можливості(д, 2000,
                                   ПФ.ВІКНА["RAPE_SOWING_DT02_ALLOWABLE"])
        вузьке = РС.рік_можливості(д, 2000,
                                   ПФ.ВІКНА["RAPE_SOWING_DT04_LOCAL"])
        # `DT02` допустиме 5.08–1.10 — 58 діб; `DT04` локальне
        # 15–25.08 — 11 діб. Обидва довші за 10, тому обидва обрізані;
        # головне, щоб ЦЕ було видно й щоб широке вікно не виглядало
        # перевіреним так само повно, як вузьке.
        self.assertEqual(вузьке["window_days_total"], 11)
        self.assertEqual(широке["window_days_total"], 58)
        self.assertTrue(широке["dates_tested_were_capped"])
        self.assertTrue(вузьке["dates_tested_were_capped"])
        self.assertIn("перевірено лише їх початок", широке["why_capped"])
        self.assertEqual(широке["sowing_dates_tested"], РС.ДАТ_СІВБИ_МАКС)
        self.assertEqual(вузьке["sowing_dates_tested"], РС.ДАТ_СІВБИ_МАКС)
        # Частка перевіреного вікна РІЗНА, і саме це робить обмеження
        # небезпечним, якщо його не показати.
        self.assertLess(
            широке["sowing_dates_tested"] / широке["window_days_total"],
            вузьке["sowing_dates_tested"] / вузьке["window_days_total"])
        self.assertTrue(
            широке["this_is_one_record_per_year_not_per_overlapping_window"])

    def test_агрегат_за_РОКАМИ(self):
        ряд = self._ряд([2000, 2001, 2002], 15.0)   # 30 мм за дві доби
        с = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL",
                      [2000, 2001, 2002])
        self.assertEqual(с["state"], "SIGNAL_READ")
        self.assertEqual(с["N_years"], 3)
        self.assertEqual(с["n_years_with_a_weather_opportunity"], 3)
        self.assertTrue(
            с["aggregation_is_over_years_not_over_overlapping_windows"])

    def test_сухі_роки_не_дають_можливості(self):
        ряд = self._ряд([2000, 2001], 0.0)
        с = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL", [2000, 2001])
        self.assertEqual(с["n_years_with_a_weather_opportunity"], 0)

    def test_вікно_не_ріпакове_відхилено(self):
        ряд = self._ряд([2000], 15.0)
        с = РС.сигнал(ряд, ПФ.РІПАК, "MAIZE_OWNER_LOCAL_JULY", [2000])
        self.assertEqual(с["state"], "WINDOW_IS_NOT_A_RAPE_SOWING_WINDOW")

    def test_сигнал_сам_не_активує_G9(self):
        ряд = self._ряд([2000], 15.0)
        с = РС.сигнал(ряд, ПФ.РІПАК, "RAPE_SOWING_DT04_LOCAL", [2000])
        self.assertTrue(с["this_signal_alone_does_not_activate_G9"])
        self.assertIn("ПРИДАТНОГО правила", с["why_not_G9"])
        self.assertTrue(с["main_display_is_a_processing_convention"])
        self.assertTrue(с["daily_totals_do_not_prove_hourly_intensity"])
        self.assertTrue(с["creates_no_delta_y_and_no_money"])

    def test_вікна_не_усереднюються_і_не_обрані_історією(self):
        ряд = self._ряд([2000, 2001], 15.0)
        р = РС.рейтинг_вікон(ряд, [2000, 2001],
                             ("RAPE_SOWING_DT04_LOCAL",
                              "RAPE_SOWING_DT02_ALLOWABLE"))
        self.assertTrue(р["a_broad_allowable_and_a_narrow_advisory_window_"
                          "are_not_averaged"])
        self.assertTrue(р["no_arbitrary_score_sum_was_formed"])
        self.assertTrue(р["weather_support_and_autumn_development_are_"
                          "ranked_separately"])
        self.assertTrue(р["several_unbeaten_windows_remain_alternatives"])
        self.assertEqual(р["out_of_year_validation_state"],
                         "NOT_PERFORMED_SO_NO_WINDOW_IS_CALLED_CHOSEN_BY_"
                         "HISTORY")
        # Жодного «загального балу» в рядках немає.
        for w in р["windows"]:
            self.assertNotIn("score", repr(w).lower())


class ТригерG9(unittest.TestCase):

    def _ряд(self, опади_після):
        """Серпень 2000 із заданими опадами у вікні сходів 20–30.08."""
        дати, значення = [], []
        д = datetime.date(2000, 8, 1)
        while д <= datetime.date(2000, 9, 10):
            дати.append(д.isoformat())
            значення.append(опади_після.get(д.day if д.month == 8 else -1,
                                            0.0))
            д += datetime.timedelta(days=1)
        return {"дати": дати,
                "ряди": {ПФ.ОПАДИ: значення,
                         ПФ.T_СЕРЕДНЯ: [18.0] * len(дати),
                         ПФ.T_МАКС: [25.0] * len(дати)}}

    def test_рівно_нуль_опадів_дає_ОБҒРУНТОВАНИЙ_ризик(self):
        r, ж = РС.ризик_встановлення(self._ряд({}), "2000-08-20")
        self.assertTrue(r)
        self.assertEqual(ж["state"], РС.РИЗИК_ОБҒРУНТОВАНИЙ)
        self.assertEqual(ж["precipitation_mm"], 0.0)
        self.assertTrue(ж["window_fully_read"])
        self.assertIn("відсутність самого показника", ж["why"])
        self.assertTrue(ж["no_threshold_was_invented"])

    def test_придатне_вікно_ЗНІМАЄ_ризик(self):
        r, ж = РС.ризик_встановлення(
            self._ряд({22: 12.0, 23: 10.0}), "2000-08-20")
        self.assertFalse(r)
        self.assertEqual(ж["state"], РС.РИЗИК_ЗНЯТО)

    def test_дощ_без_порога_лишає_ризик_НЕВСТАНОВЛЕНИМ(self):
        """9 мм — не «мало»: числа, за яким мало, `W11` не дає."""
        r, ж = РС.ризик_встановлення(self._ряд({22: 9.0}), "2000-08-20")
        self.assertIsNone(r)
        self.assertEqual(ж["state"], РС.РИЗИК_НЕ_ВСТАНОВЛЕНО)
        self.assertIn("W11 не дає", ж["why"])

    def test_у_читанні_J_ризик_невідомий_завжди(self):
        r, ж = РС.ризик_встановлення(
            self._ряд({}), "2000-08-20",
            читання="J_DECISION_QUALITY_AT_THE_SOWING_DATE")
        self.assertIsNone(r)
        self.assertEqual(ж["state"], РС.РИЗИК_НЕ_В_J)
        self.assertIn("ще не існував", ж["why"])

    def test_тригер_доходить_до_поправки_G9(self):
        """Наскрізна поведінка, а не ручний bool у тесті (A05)."""
        r, _ = РС.ризик_встановлення(self._ряд({}), "2000-08-20")
        поправка = М.застосувати_поправки(
            500000.0, М.РІПАК, {"establishment_risk_defensible": r})
        self.assertAlmostEqual(поправка["adjusted_from"], 575000.0, places=6)
        стани = {з["adjustment_id"]: з["state"]
                 for з in поправка["log"]}
        self.assertEqual(стани["G9"], "APPLIED")

    def test_невідомий_ризик_НЕ_дає_поправки(self):
        r, _ = РС.ризик_встановлення(self._ряд({22: 9.0}), "2000-08-20")
        self.assertIsNone(r)
        поправка = М.застосувати_поправки(
            500000.0, М.РІПАК, {"establishment_risk_defensible": r})
        self.assertTrue(поправка["adjusted_equals_base"])
        стани = {з["adjustment_id"]: з["state"] for з in поправка["log"]}
        self.assertEqual(стани["G9"], "NOT_APPLIED")

    def test_пропуск_у_вікні_сходів_не_дає_нуля(self):
        ряд = self._ряд({})
        # Прибираємо одну добу з ряду → вікно вже не прочитане повністю.
        і = ряд["дати"].index("2000-08-25")
        ряд["ряди"][ПФ.ОПАДИ][і] = None
        r, ж = РС.ризик_встановлення(ряд, "2000-08-20")
        self.assertIsNone(r)
        self.assertEqual(ж["state"], РС.РИЗИК_НЕ_ВСТАНОВЛЕНО)
        self.assertFalse(ж["window_fully_read"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
