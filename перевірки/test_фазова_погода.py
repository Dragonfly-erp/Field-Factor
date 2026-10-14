# -*- coding: utf-8 -*-
"""Передсівна фазова погода · правила `W01`–`W15`, рішення `D20`–`D24`.

Ці перевірки стережуть не «працює / не працює», а ТІ САМІ межі, які
книга ставить словами. Найважливіші з них — три:

  · профіль `A/B/C` не виходить за `W09`: тільки кукурудза, тільки
    30-денне вікно. Двомісячна сума з тими самими порогами 60 і 40 мм —
    це інше явище під тією самою назвою;
  · пропущена доба не стає сухим днем і не стає нулем опадів (`W03`);
  · квантилі беруться МІЖ РОКАМИ після суми за кожен рік, а не між
    добами (`W14`).

Мутаційні перевірки нижче псують вхід і вимагають, щоб модуль це
ПОМІТИВ. Перевірка, яка проходить і на зламаних даних, нічого не
стереже.
"""
import datetime
import os
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import погода_фази as ПФ  # noqa: E402


def ряд(записи, показник=ПФ.ОПАДИ, інші=None):
    """`{дата: значення}` → добовий ряд у формі постачальника."""
    дати = sorted(записи)
    тіло = {показник: [записи[д] for д in дати]}
    for імʼя, значення in (інші or {}).items():
        тіло[імʼя] = [значення.get(д) for д in дати]
    return {"дати": дати, "ряди": тіло}


def рівномірно(рік, місяць_від, день_від, місяць_до, день_до, мм):
    """Однакове значення на кожну добу вікна."""
    початок = datetime.date(рік, місяць_від, день_від)
    кінець = datetime.date(рік, місяць_до, день_до)
    out, д = {}, початок
    while д <= кінець:
        out[д.isoformat()] = мм
        д += datetime.timedelta(days=1)
    return out


ВІКНО_30 = {
    "window_id": "ТЕСТ_30Д",
    "crop": ПФ.КУКУРУДЗА,
    "from": (7, 2),
    "to": (7, 31),
    "length_days": 30,
    "w09_eligible": True,
    "placement": "TEST",
}


class W09НеВиходитьЗаСвоюМежу(unittest.TestCase):
    """`W09` — кукурудза і 30 діб. Інакше це інше число з тією ж назвою."""

    def test_ріпак_профілю_ABC_не_отримує(self):
        для_ріпака = dict(ВІКНО_30, crop=ПФ.РІПАК)
        р = ПФ.профіль(100.0, для_ріпака)
        self.assertIsNone(р["profile"])
        self.assertEqual(р["state"], ПФ.НЕ_ТА_КУЛЬТУРА)

    def test_двомісячне_вікно_профілю_не_отримує(self):
        # Саме тут була помилка першої реалізації: липень+серпень (62
        # доби) із порогами на 30 діб майже завжди дає `A`.
        липень = ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"]
        р = ПФ.профіль(140.8, липень)
        self.assertIsNone(р["profile"])
        self.assertEqual(р["state"], ПФ.НЕ_ТА_ДОВЖИНА)
        self.assertIn("30", р["why"])

    def test_жодне_оголошене_вікно_крім_VT_R1_не_має_прапорця_W09(self):
        придатні = [в["window_id"] for в in ПФ.ВІКНА.values()
                    if в.get("w09_eligible")]
        self.assertEqual(придатні, ["MAIZE_VT_R1_30D"])

    def test_кожне_придатне_вікно_має_рівно_30_діб(self):
        for в in ПФ.ВІКНА.values():
            if в.get("w09_eligible"):
                self.assertEqual(в["length_days"], 30, в["window_id"])

    def test_пороги_класифікують_рівно_за_книгою(self):
        self.assertEqual(ПФ.профіль(60.0, ВІКНО_30)["profile"], ПФ.ПРОФІЛЬ_A)
        self.assertEqual(ПФ.профіль(59.9, ВІКНО_30)["profile"], ПФ.ПРОФІЛЬ_B)
        self.assertEqual(ПФ.профіль(40.0, ВІКНО_30)["profile"], ПФ.ПРОФІЛЬ_B)
        self.assertEqual(ПФ.профіль(39.9, ВІКНО_30)["profile"], ПФ.ПРОФІЛЬ_C)

    def test_профіль_зізнається_що_це_експертна_класифікація(self):
        р = ПФ.профіль(80.0, ВІКНО_30)
        self.assertTrue(р["thresholds_are_expert_classification_"
                          "not_a_proven_biological_limit"])

    def test_порожній_профіль_НЕ_читається_як_розбіжність(self):
        # `False` тут означало б «періоди не збігаються», хоч не
        # збігатися нічому: профіль просто не рахувався.
        записи = {}
        for рік in range(2000, 2012):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 2.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        self.assertEqual(р["state"], "PRE_SOWING_CLIMATOLOGY_READY")
        self.assertEqual(р["profiles_across_periods"], [])
        self.assertIsNone(р["periods_agree_on_the_profile"])
        self.assertIsNotNone(р["why_no_profile_to_compare"])


class ВікноVTR1НеПідставляється(unittest.TestCase):
    """`W07` забороняє вигадану дату, і модуль її не вигадує."""

    def test_вікно_оголошене_нерозміщеним(self):
        в = ПФ.ВІКНА["MAIZE_VT_R1_30D"]
        self.assertEqual(в["placement"], ПФ.НЕ_РОЗМІЩЕНЕ)
        self.assertIsNone(в["from"])
        self.assertIsNone(в["to"])

    def test_кліматологія_відмовляє_і_називає_причину(self):
        р = ПФ.передсівна_кліматологія(
            ряд(рівномірно(2000, 7, 1, 7, 31, 2.0)),
            "MAIZE_VT_R1_30D", datetime.date(2026, 3, 1))
        self.assertEqual(р["state"], ПФ.НЕ_РОЗМІЩЕНЕ)
        self.assertIn("фенологія", р["why"])
        self.assertIn("GDD", р["why"])
        self.assertTrue(р["what_would_place_it"])

    def test_відмова_не_підмінена_нулем_опадів(self):
        р = ПФ.фазовий_рік(ряд(рівномірно(2000, 7, 1, 7, 31, 2.0)),
                            ПФ.ВІКНА["MAIZE_VT_R1_30D"], 2000)
        self.assertIsNone(р["precipitation_mm"])
        self.assertFalse(р["is_complete"])


class ПропускНеНуль(unittest.TestCase):
    """`W03`/`D20` · пропущена доба не сухий день і не нуль."""

    def test_пропуск_обриває_бездощовий_проміжок(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 0.0)
        записи["2000-07-15"] = None
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        # Без цього правила вийшло б 30 діб підряд; із ним — два
        # відрізки по 13 і 16 довкола пропуску, і найдовший 16, а не 30.
        self.assertEqual(р["longest_dry_gap_days"], 16)
        self.assertEqual(р["days_missing"], 1)

    def test_рік_із_пропуском_неповний_і_у_квантилі_не_йде(self):
        записи = {}
        for рік in range(2000, 2010):
            записи.update(рівномірно(рік, 7, 2, 7, 31, 2.0))
        записи["2005-07-15"] = None
        р = ПФ.передсівна_кліматологія(ряд(записи), "ТЕСТ_30Д",
                                        datetime.date(2026, 3, 1))
        # Вікно не оголошене в книзі — модуль відмовляє, а не вгадує.
        self.assertEqual(р["state"], "UNKNOWN_PHASE_WINDOW")

    def test_неповний_рік_позначається_прямо(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 1.0)
        записи["2000-07-15"] = None
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        self.assertFalse(р["is_complete"])
        self.assertEqual(р["days_present"], 29)
        self.assertEqual(р["days_expected"], 30)
        self.assertTrue(р["a_missing_day_is_not_a_dry_day"])

    def test_сума_не_домальовує_пропущену_добу(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 1.0)
        записи["2000-07-15"] = None
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        self.assertEqual(р["precipitation_mm"], 29.0)


class ВсіДощіРахуються(unittest.TestCase):
    """`W02`/`D20` · усі події, і окремо ≥15 мм."""

    def test_дощ_менший_за_5_мм_не_відкидається(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 0.0)
        записи["2000-07-05"] = 1.2
        записи["2000-07-06"] = 4.9
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        self.assertEqual(р["rain_events_total"], 2)
        self.assertEqual(р["rain_events_ge_15mm"], 0)
        self.assertTrue(р["all_events_counted_including_below_5mm"])

    def test_події_15_мм_рахуються_окремо(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 0.0)
        записи["2000-07-05"] = 15.0
        записи["2000-07-06"] = 14.9
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        self.assertEqual(р["rain_events_total"], 2)
        self.assertEqual(р["rain_events_ge_15mm"], 1)

    def test_коефіцієнт_ефективної_води_не_застосовано(self):
        записи = рівномірно(2000, 7, 2, 7, 31, 2.0)
        р = ПФ.фазовий_рік(ряд(записи), ВІКНО_30, 2000)
        self.assertEqual(р["precipitation_mm"], 60.0)
        self.assertTrue(р["no_effective_water_coefficient_was_applied"])


class ТепловіБазиНеЗмішуються(unittest.TestCase):
    """`W04`/`W05`/`D22` · 6 °C кукурудза, 0 °C озимі, і не GDD."""

    def test_бази_рівно_за_книгою(self):
        self.assertEqual(ПФ.БАЗА[ПФ.КУКУРУДЗА], 6.0)
        self.assertEqual(ПФ.БАЗА[ПФ.РІПАК], 0.0)

    def test_кукурудза_рахує_від_6(self):
        температури = {д: 10.0 for д in рівномірно(2000, 7, 2, 7, 31, 0.0)}
        р = ПФ.фазовий_рік(
            ряд(рівномірно(2000, 7, 2, 7, 31, 0.0),
                інші={ПФ.T_СЕРЕДНЯ: температури}), ВІКНО_30, 2000)
        self.assertEqual(р["heat_base_c"], 6.0)
        self.assertEqual(р["heat_sum_above_base"], 30 * 4.0)

    def test_ріпак_рахує_від_0_а_не_від_6(self):
        вікно = dict(ВІКНО_30, crop=ПФ.РІПАК, w09_eligible=False)
        температури = {д: 10.0 for д in рівномірно(2000, 7, 2, 7, 31, 0.0)}
        р = ПФ.фазовий_рік(
            ряд(рівномірно(2000, 7, 2, 7, 31, 0.0),
                інші={ПФ.T_СЕРЕДНЯ: температури}), вікно, 2000)
        self.assertEqual(р["heat_base_c"], 0.0)
        self.assertEqual(р["heat_sum_above_base"], 30 * 10.0)

    def test_відʼємний_внесок_не_зменшує_суму(self):
        температури = {д: 1.0 for д in рівномірно(2000, 7, 2, 7, 31, 0.0)}
        р = ПФ.фазовий_рік(
            ряд(рівномірно(2000, 7, 2, 7, 31, 0.0),
                інші={ПФ.T_СЕРЕДНЯ: температури}), ВІКНО_30, 2000)
        self.assertEqual(р["heat_sum_above_base"], 0.0)

    def test_сума_не_називається_фенологічною_моделлю(self):
        р = ПФ.фазовий_рік(ряд(рівномірно(2000, 7, 2, 7, 31, 0.0)),
                            ВІКНО_30, 2000)
        self.assertTrue(р["heat_base_is_not_a_phenological_gdd_model"])
        self.assertIn("GDD", р["why_heat_base"])


class КвантиліМіжРоками(unittest.TestCase):
    """`W14` · сума за кожен рік, і лише ПОТІМ медіана по роках."""

    def test_медіана_це_не_сума_добових_медіан(self):
        # ДИСКРИМІНУЮЧИЙ ВХІД. Кожен рік — 30 сухих діб і одна доба зі
        # 100 мм. Правильний спосіб (`W14`): сума за рік = 100, медіана
        # по роках = 100. Заборонений спосіб (медіана доби × довжина
        # вікна) дав би 0 × 31 = 0, бо медіанна доба тут суха. Якщо цей
        # тест упаде на 0, значить агрегація перевернулася.
        записи = {}
        for рік in range(2000, 2008):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 0.0))
            записи["%d-07-10" % рік] = 100.0
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        повний = [п for п in р["candidate_working_periods"]
                  if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"][0]
        self.assertEqual(повний["n"], 8)
        self.assertEqual(повний["p50_mm"], 100.0)
        self.assertNotEqual(повний["p50_mm"], 0.0)
        self.assertTrue(повний["quantiles_are_across_years_not_across_days"])
        self.assertTrue(повний["per_year_sums_were_taken_first"])

    def test_рік_поза_рядом_не_роздуває_N(self):
        # `N` у `n/N` мусить бути числом років, які ряд МІГ покрити.
        # Інакше 35 повних років звучали б як 35 із 50.
        записи = {}
        for рік in range(2000, 2010):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        self.assertEqual(р["years_considered"], 10)
        self.assertEqual(р["years_complete"], 10)

    def test_тонка_вибірка_не_називає_розподіл(self):
        записи = {}
        for рік in range(2000, 2003):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        тонкі = [п for п in р["candidate_working_periods"]
                 if п.get("state") == "SAMPLE_TOO_THIN"]
        self.assertTrue(тонкі)
        for п in тонкі:
            self.assertNotIn("p50_mm", п)

    def test_жоден_робочий_період_не_канонічний(self):
        записи = {}
        for рік in range(2000, 2015):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        self.assertIsNone(р["chosen_working_period"])
        self.assertTrue(р["no_period_is_proven_canonical"])
        self.assertIn("D23", р["why_no_period_is_chosen"])
        self.assertTrue(р["no_cycle_is_asserted"])

    def test_покриття_n_над_N_зберігається(self):
        записи = {}
        for рік in range(2000, 2010):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        записи["2005-07-15"] = None
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        self.assertEqual(р["years_considered"], 10)
        self.assertEqual(р["years_complete"], 9)
        self.assertTrue(р["only_complete_years_enter_the_quantiles"])


class ЧасРішенняШанується(unittest.TestCase):
    """`D24` · до сівби — лише те, що було відоме до сівби."""

    def test_незакрите_до_рішення_вікно_не_входить(self):
        записи = {}
        for рік in range(2000, 2027):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 15))
        роки = [x["year"] for x in р["years"]]
        self.assertNotIn(2026, роки)
        self.assertIn(2025, роки)
        self.assertTrue(р["the_actual_season_is_excluded_by_definition"])

    def test_вікно_що_закривається_у_день_рішення_не_входить(self):
        записи = {}
        for рік in range(2000, 2011):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2010, 7, 31))
        self.assertNotIn(2010, [x["year"] for x in р["years"]])

    def test_без_дати_рішення_модуль_відмовляє(self):
        р = ПФ.передсівна_кліматологія(
            ряд(рівномірно(2000, 7, 1, 7, 31, 1.0)),
            "MAIZE_OWNER_LOCAL_JULY", None)
        self.assertEqual(р["state"], "NO_DECISION_DATE")

    def test_фактичний_сезон_не_переписує_передсівний_ризик(self):
        р = ПФ.фактичний_сезон(ряд(рівномірно(2025, 7, 1, 7, 31, 1.0)),
                                "MAIZE_OWNER_LOCAL_JULY", 2025)
        self.assertTrue(р["must_not_rewrite_the_pre_sowing_risk"])
        self.assertTrue(р["is_the_weather_of_the_outcome_not_of_the_decision"])
        self.assertTrue(р["no_retrospective_penalty_is_produced_here"])
        self.assertIn("W15", р["why"])


class МісяцьНеФаза(unittest.TestCase):
    """`D23`/`W08` · календарний місяць не замінює фазу."""

    def test_місцеві_вікна_оголошені_не_фазами(self):
        for ід in ("MAIZE_OWNER_LOCAL_JULY", "MAIZE_OWNER_LOCAL_AUGUST"):
            в = ПФ.ВІКНА[ід]
            self.assertTrue(в["a_calendar_month_is_not_a_phase"], ід)
            self.assertIn("D23", в["why"])

    def test_передумова_W08_оголошена_непідтвердженою(self):
        for ід in ("MAIZE_OWNER_LOCAL_JULY", "MAIZE_OWNER_LOCAL_AUGUST"):
            в = ПФ.ВІКНА[ід]
            self.assertFalse(в["precondition_verified_from_data"], ід)
            self.assertTrue(в["why_not_verified"], ід)

    def test_смуга_Власника_40_50_і_оголошена_місцевою(self):
        self.assertEqual(ПФ.МІСЦЕВА_СМУГА_ММ, (40.0, 50.0))
        р = ПФ.фазовий_рік(ряд(рівномірно(2000, 7, 1, 7, 31, 1.5)),
                            ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        self.assertEqual(р["owner_local_band_mm"], [40.0, 50.0])
        self.assertTrue(р["within_owner_local_band"])
        self.assertTrue(
            р["this_band_is_local_context_not_a_universal_criterion"])

    def test_вище_смуги_не_оголошується_придатністю(self):
        р = ПФ.фазовий_рік(ряд(рівномірно(2000, 7, 1, 7, 31, 5.0)),
                            ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        self.assertFalse(р["within_owner_local_band"])

    def test_події_20_мм_подані_як_орієнтир_а_не_вимога(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 0.0)
        записи["2000-07-05"] = 21.0
        записи["2000-07-20"] = 22.0
        р = ПФ.фазовий_рік(ряд(записи), ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"],
                            2000)
        self.assertEqual(р["events_ge_20mm"], 2)
        self.assertEqual(р["owner_local_reference_events"], 2)


class РіпакНеОтримуєЧужого(unittest.TestCase):
    """Правила кукурудзи не переносяться на ріпак."""

    def test_вікна_ріпака_це_джерельні_вікна_сівби(self):
        """СІВБОВІ вікна ріпаку — джерельні сівбові. Намір збережений.

        Вікон іншого РОДУ ця умова не стосується: весняне фазове вікно
        не є сівбовим і не має права вдавати ним. Тому фільтр іде за
        оголошеним родом розміщення, а не за культурою.
        """
        сівбові = [в for в in ПФ.вікна_культури(ПФ.РІПАК)
                   if not в.get("window_is_a_spring_phase_window_"
                                "not_a_sowing_window")]
        self.assertTrue(сівбові)
        for в in сівбові:
            self.assertEqual(в["placement"], "SOURCED_SOWING_WINDOW")
            self.assertTrue(в["window_is_the_sourced_sowing_window_"
                              "not_a_modelled_emergence_lag"])

    def test_весняне_вікно_ріпаку_не_вдає_сівбового(self):
        весна = [в for в in ПФ.вікна_культури(ПФ.РІПАК)
                 if в.get("window_is_a_spring_phase_window_not_a_"
                          "sowing_window")]
        self.assertEqual(len(весна), 1)
        в = весна[0]
        self.assertEqual(в["placement"], "SOURCED_SPRING_PHASE_WINDOW")
        self.assertNotEqual(в["placement"], "SOURCED_SOWING_WINDOW")
        self.assertFalse(в.get("w09_eligible"))
        # Межі взяті з джерела, не вигадані тут.
        self.assertEqual(в["source_doi"], "10.1017/S0021859614001373")
        self.assertTrue(в["is_the_sources_own_window_not_a_local_invention"])
        self.assertEqual((в["from"], в["to"]), ((3, 1), (4, 30)))

    def test_жодне_вікно_ріпака_не_придатне_до_W09(self):
        for в in ПФ.вікна_культури(ПФ.РІПАК):
            self.assertFalse(в.get("w09_eligible"), в["window_id"])

    def test_ріпак_не_отримує_теплових_днів_кукурудзи(self):
        # `W10` оголошене для кукурудзи. Для ріпака цього поля немає
        # взагалі, а не стоїть нуль.
        в = ПФ.ВІКНА["RAPE_SOWING_DT04_LOCAL"]
        записи = рівномірно(2000, 8, 15, 8, 25, 1.0)
        tmax = {д: 35.0 for д in записи}
        р = ПФ.фазовий_рік(ряд(записи, інші={ПФ.T_МАКС: tmax}), в, 2000)
        self.assertNotIn("days_tmax_ge_32", р)

    def test_кукурудза_отримує_теплові_дні_без_автоматичної_стелі(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 1.0)
        tmax = {д: 35.0 for д in записи}
        р = ПФ.фазовий_рік(ряд(записи, інші={ПФ.T_МАКС: tmax}),
                            ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        self.assertEqual(р["days_tmax_ge_32"], 31)
        self.assertTrue(р["not_an_automatic_65k_ceiling"])
        self.assertIn("G10", р["why_no_ceiling"])

    def test_пізній_край_DT02_не_оптимум(self):
        в = ПФ.ВІКНА["RAPE_SOWING_DT02_ALLOWABLE"]
        self.assertTrue(в["the_late_edge_is_not_an_optimum"])
        self.assertEqual(в["to"], (10, 1))


class ЗабороненіМоделіНеЧитаються(unittest.TestCase):
    """`D21` · ET0, запас води, покриття, рештки й обробіток — поза межею."""

    def test_білий_список_показників_закритий(self):
        self.assertEqual(ПФ.ДОЗВОЛЕНІ_ПОКАЗНИКИ,
                         (ПФ.ОПАДИ, ПФ.T_СЕРЕДНЯ, ПФ.T_МАКС, ПФ.РАДІАЦІЯ))
        for з in ПФ.ЗАБОРОНЕНІ_ПОКАЗНИКИ:
            self.assertNotIn(з, ПФ.ДОЗВОЛЕНІ_ПОКАЗНИКИ)

    def test_заборонені_стовпці_у_вході_не_впливають_на_результат(self):
        записи = рівномірно(2000, 7, 1, 7, 31, 1.0)
        чисто = ПФ.фазовий_рік(ряд(записи),
                                ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        із_забороненим = ряд(записи)
        for з in ПФ.ЗАБОРОНЕНІ_ПОКАЗНИКИ:
            із_забороненим["ряди"][з] = [99.0] * len(записи)
        брудно = ПФ.фазовий_рік(із_забороненим,
                                 ПФ.ВІКНА["MAIZE_OWNER_LOCAL_JULY"], 2000)
        self.assertEqual(чисто, брудно)

    def test_модуль_не_згадує_заборонені_показники_як_вхід(self):
        текст = (КОРІНЬ / "app/core/напрями/погода_фази.py").read_text(
            encoding="utf-8")
        # Назви присутні лише у списку ЗАБОРОНЕНІ_ПОКАЗНИКИ — тобто як
        # пряма відмова, а не як читання.
        for з in ПФ.ЗАБОРОНЕНІ_ПОКАЗНИКИ:
            self.assertEqual(текст.count(з), 1, з)

    def test_модуль_не_має_мережі_й_не_парсить_книгу(self):
        текст = (КОРІНЬ / "app/core/напрями/погода_фази.py").read_text(
            encoding="utf-8")
        for заборонене in ("requests", "urllib", "http", "socket",
                           "openpyxl", "subprocess"):
            self.assertNotIn(заборонене, текст, заборонене)

    def test_блок_не_народжує_ні_ΔY_ні_гривні(self):
        записи = {}
        for рік in range(2000, 2012):
            записи.update(рівномірно(рік, 7, 1, 7, 31, 1.0))
        р = ПФ.передсівна_кліматологія(ряд(записи),
                                        "MAIZE_OWNER_LOCAL_JULY",
                                        datetime.date(2026, 3, 1))
        self.assertTrue(р["this_block_creates_no_delta_y_and_no_money"])
        self.assertIn("D26", р["why_no_money"])
        # Ключі-ВІДМОВИ не рахуються за згадку: вони саме й кажуть, що
        # числа немає. Шукаємо решту.
        відмови = {"this_block_creates_no_delta_y_and_no_money",
                   "why_no_money"}
        ключі = " ".join(k for k in р if k not in відмови).lower()
        for заборонене in ("uah", "signed_", "delta_y", "ціна", "грн",
                           "yield_effect", "Δy"):
            self.assertNotIn(заборонене.lower(), ключі, заборонене)
        # І жодне числове значення верхнього рівня не з'являється як
        # готовий грошовий чи врожайний результат.
        for ключ, значення in р.items():
            if isinstance(значення, (int, float)) \
                    and not isinstance(значення, bool):
                self.assertIn(ключ, ("years_considered", "years_complete"),
                              ключ)


class ДжерелоДобовогоРяду(unittest.TestCase):
    """Завантажувач тримає ту саму межу, що й метод."""

    def test_ряд_не_стає_роллю_відпечатка_еталона(self):
        from app.core.еталон import джерела as ДЖ
        self.assertNotIn(ДЖ.ДОБОВИЙ_РОЛЬ, ДЖ.ДЖЕРЕЛА)
        _, п = ДЖ._прочитати_добовий("/не/існує", "НЕМА")
        self.assertFalse(п["is_in_the_data_snapshot_fingerprint"])
        self.assertFalse(п["is_an_input_to_the_yield_reference"])
        self.assertEqual(п["state"], "ABSENT")

    def test_відсутній_ряд_це_ABSENT_а_не_нуль_діб_як_факт(self):
        from app.core.еталон import джерела as ДЖ
        ряд_, п = ДЖ._прочитати_добовий("/не/існує", "НЕМА")
        self.assertEqual(ряд_, {})
        self.assertIsNone(п["sha256"])

    def test_білий_список_завантажувача_збігається_з_методом(self):
        from app.core.еталон import джерела as ДЖ
        from app.core.напрями import maize_maturity as МС
        from app.core.напрями import погода_матриці as ПМ
        # Owner GO adds Tmin for the isolated maize clock and rain for
        # the 14-day soy/pea start rule. Neither expands the unchanged
        # phase-rainfall method or the yield reference.
        self.assertEqual(set(ДЖ.ДОБОВІ_ПОКАЗНИКИ),
                         set(ПФ.ДОЗВОЛЕНІ_ПОКАЗНИКИ) | {МС.TMIN, ПМ.RAIN})
        self.assertNotIn(МС.TMIN, ПФ.ДОЗВОЛЕНІ_ПОКАЗНИКИ)
        self.assertNotIn(ПМ.RAIN, ПФ.ДОЗВОЛЕНІ_ПОКАЗНИКИ)
        self.assertEqual(set(ДЖ.ДОБОВІ_ЗАБОРОНЕНІ),
                         set(ПФ.ЗАБОРОНЕНІ_ПОКАЗНИКИ))

    def test_заборонені_стовпці_не_доходять_до_памʼяті(self):
        from app.core.еталон import джерела as ДЖ
        ряд_, п = ДЖ._прочитати_добовий(os.environ.get("FF_PRIVATE_ROOT", "робота"), "_АІК_база")
        if п["state"] != "READ":
            self.skipTest("приватного добового ряду немає — NOT RUN")
        for точка, тіло in ряд_.items():
            for з in ДЖ.ДОБОВІ_ЗАБОРОНЕНІ:
                self.assertNotIn(з, тіло["ряди"], "%s · %s" % (точка, з))

    def test_природа_ряду_названа_прямо(self):
        from app.core.еталон import джерела as ДЖ
        _, п = ДЖ._прочитати_добовий(os.environ.get("FF_PRIVATE_ROOT", "робота"), "_АІК_база")
        if п["state"] != "READ":
            self.skipTest("приватного добового ряду немає — NOT RUN")
        # Реаналіз на комірці сітки — не вимір на полі, і це сказано.
        self.assertIn("REANALYSIS", (п["nature"] or "").upper())


class НаСправжніхДаних(unittest.TestCase):
    """Те, що можна перевірити лише на приватному ряді господарства."""

    @classmethod
    def setUpClass(cls):
        from app.core.еталон import джерела as ДЖ
        cls.ряд, cls.пров = ДЖ._прочитати_добовий(os.environ.get("FF_PRIVATE_ROOT", "робота"), "_АІК_база")
        if cls.пров["state"] != "READ":
            raise unittest.SkipTest("приватного добового ряду немає — NOT RUN")
        cls.точка = cls.ряд[sorted(cls.ряд)[0]]

    def test_кожне_розміщене_вікно_дає_повні_роки(self):
        for в in ПФ.ВІКНА.values():
            if в.get("placement") == ПФ.НЕ_РОЗМІЩЕНЕ:
                continue
            р = ПФ.передсівна_кліматологія(self.точка, в["window_id"],
                                            datetime.date(2026, 3, 15))
            self.assertEqual(р["state"], "PRE_SOWING_CLIMATOLOGY_READY",
                             в["window_id"])
            self.assertGreaterEqual(р["years_complete"], 30, в["window_id"])

    def test_липень_вологіший_за_серпень_на_цьому_ряді(self):
        # Контроль здорового глузду: якщо цей знак перевернеться,
        # зламалося рознесення вікон, а не клімат.
        def p50(ід):
            р = ПФ.передсівна_кліматологія(self.точка, ід,
                                            datetime.date(2026, 3, 15))
            return [п for п in р["candidate_working_periods"]
                    if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"
                    ][0]["p50_mm"]
        self.assertGreater(p50("MAIZE_OWNER_LOCAL_JULY"),
                           p50("MAIZE_OWNER_LOCAL_AUGUST"))

    def test_вужче_вікно_ріпака_не_може_зібрати_більше_води(self):
        def p50(ід):
            р = ПФ.передсівна_кліматологія(self.точка, ід,
                                            datetime.date(2026, 3, 15))
            return [п for п in р["candidate_working_periods"]
                    if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"
                    ][0]["p50_mm"]
        self.assertLessEqual(p50("RAPE_SOWING_DT04_LOCAL"),
                             p50("RAPE_SOWING_DT03_ADVISORY"))
        self.assertLessEqual(p50("RAPE_SOWING_DT03_ADVISORY"),
                             p50("RAPE_SOWING_DT02_ALLOWABLE"))

    def test_вікно_сівби_ріпака_несе_справжній_ризик_сходів(self):
        # Це не «гарне число», а причина, через яку W11 узагалі існує:
        # у десятиденному джерельному вікні DT04 нижній дециль опадів
        # на цьому ряді близький до нуля.
        р = ПФ.передсівна_кліматологія(self.точка, "RAPE_SOWING_DT04_LOCAL",
                                        datetime.date(2026, 3, 15))
        повний = [п for п in р["candidate_working_periods"]
                  if п["period_id"] == "FULL_SERIES_BEFORE_THE_DECISION"][0]
        self.assertLess(повний["p10_mm"], 5.0)
        self.assertIsNotNone(повний["median_longest_dry_gap_days"])

    def test_жоден_рік_ряду_не_має_пропущених_діб_у_вікнах(self):
        for в in ПФ.ВІКНА.values():
            if в.get("placement") == ПФ.НЕ_РОЗМІЩЕНЕ:
                continue
            р = ПФ.передсівна_кліматологія(self.точка, в["window_id"],
                                            datetime.date(2026, 3, 15))
            self.assertEqual(р["years_considered"], р["years_complete"],
                             в["window_id"])

    def test_усі_сім_метеоточок_читаються_однаково(self):
        for імʼя, точка in sorted(self.ряд.items()):
            р = ПФ.передсівна_кліматологія(точка, "MAIZE_OWNER_LOCAL_JULY",
                                            datetime.date(2026, 3, 15))
            self.assertEqual(р["state"], "PRE_SOWING_CLIMATOLOGY_READY", імʼя)
            self.assertEqual(р["years_complete"], 35, імʼя)


if __name__ == "__main__":
    unittest.main(verbosity=2)
