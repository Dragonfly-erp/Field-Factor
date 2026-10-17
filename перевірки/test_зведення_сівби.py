# -*- coding: utf-8 -*-
"""D2 · публічна проєкція, присуд `J` і зведення серверного шляху.

ЩО ТУТ ПЕРЕВІРЯЄТЬСЯ НАСАМПЕРЕД. Не те, що дозволена назва проходить, а
те, що дозволена назва з НЕДОЗВОЛЕНИМ значенням не проходить: саме на
цьому публічна проєкція й ламалася. Внутрішній рядок «Рекомендована
дата сівби: …» стояв на дозволеній адресі `J.explanation`, вкладений
словник виносив точну альтернативну дату з `baseline_in_words`, а
перевірка приватності дивилася лише на імена ключів і казала `passed`.
"""
import datetime
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(
    __file__))))

from app.core.напрями import зведення_сівби as ЗВС  # noqa: E402
from app.core.напрями.погода_сівби import (  # noqa: E402
    БЕЗ_МЕТЕОТОЧКИ as ПОГ_БЕЗ_ТОЧКИ, ТОЧКА_БЕЗ_РЯДУ as ПОГ_БЕЗ_РЯДУ)
from app.core.напрями import присуд_сівби as ПРС  # noqa: E402
from app.core.напрями import проєкція_сівби as ПРО  # noqa: E402
from app.core.напрями import профіль_сівби as ПРОФ  # noqa: E402
from перевірки import d2_legacy_fixture


def setUpModule():
    global _legacy_state
    _legacy_state = d2_legacy_fixture.install()


def tearDownModule():
    d2_legacy_fixture.restore(_legacy_state)

ДАТА_ПІДКИНУТА = "2026-04-20"


def внутрішня(**зміни):
    основа = {
        "context": {"farm_id": "FARM", "canonical_field_id": "F-01",
                    "crop": "Горох", "crop_form": "SPRING",
                    "harvest_season": 2026, "sowing_year": 2026,
                    "sowing_event_id": "EV-01",
                    "input_snapshot": "snapshot-abc",
                    "method_version": "sowing-window-view/1.1.0",
                    "assessment_id": "A-01",
                    "внутрішній_ключ": "не має виходити"},
        "date": {"factual_single_day": "2026-04-02",
                 "factual_sowing_date_is_available": True,
                 "factual_date_value_state": "RECORDED_SINGLE_DAY",
                 "date_provenance_class": "RECORDED_OPERATION_LOG"},
        "J": {"class": "OUTSIDE", "penalty_flag": "UNKNOWN",
              "blockers": ["PROFILE_PATHWAY_NOT_APPROVED"],
              "explanation": "Рекомендована дата сівби: %s" % ДАТА_ПІДКИНУТА},
        "cells": {"S_local": {
            "state": "NOT_EVALUATED", "reason": "PROFILE_PATHWAY_NOT_APPROVED",
            "blockers": ["PROFILE_PATHWAY_NOT_APPROVED", "NO_CANDIDATES"],
            "baseline_in_words": {"alternative_date": ДАТА_ПІДКИНУТА}}},
        "price": {"price_as_of": "2026-09-20", "currency": "UAH"},
        "planning_private": {"machine_signals": [1, 2, 3]},
    }
    основа.update(зміни)
    return основа


class ЗаявленийДефект(unittest.TestCase):
    """Рівно той випадок, що був відтворений на коді до виправлення."""

    def setUp(self):
        self.п = ПРО.проєкція(внутрішня())
        self.текст = json.dumps(self.п, ensure_ascii=False)

    def test_внутрішній_текст_пояснення_не_виходить(self):
        self.assertNotIn("Рекомендована", self.текст)
        self.assertNotIn(ДАТА_ПІДКИНУТА, self.текст)

    def test_пояснення_складене_а_не_скопійоване(self):
        j = self.п["J"]
        self.assertTrue(j["explanation_is_composed_from_codes_not_copied"])
        self.assertIn("поза допустимою зоною", j["explanation"])
        self.assertIn("PROFILE_PATHWAY_NOT_APPROVED", j["explanation_facts"])

    def test_вкладений_словник_бази_не_виходить(self):
        опис = self.п["cells"]["S_local"]["baseline_in_words"]
        self.assertIsInstance(опис, str)
        self.assertNotIn(ДАТА_ПІДКИНУТА, опис)

    def test_перевірка_приватності_більше_не_каже_passed(self):
        """На чистому виході — так; на підкинутому значенні — ні."""
        self.assertTrue(ПРО.перевірити_приватність(self.п)["passed"])
        брудна = dict(self.п, J=dict(self.п["J"],
                                     explanation="сійте %s" % ДАТА_ПІДКИНУТА))
        р = ПРО.перевірити_приватність(брудна)
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.ЦИФРА_В_ТЕКСТІ, р["states"])
        self.assertTrue(р["names_and_values_are_both_checked"])

    def test_фактична_дата_й_доказ_лишаються_видимими(self):
        self.assertEqual(self.п["sowing_date"]["factual_single_day"],
                         "2026-04-02")
        self.assertEqual(self.п["sowing_date"]["date_provenance_class"],
                         "RECORDED_OPERATION_LOG")
        self.assertEqual(self.п["cells"]["S_local"]["blockers"],
                         ["PROFILE_PATHWAY_NOT_APPROVED", "NO_CANDIDATES"])


class ТипиЗначень(unittest.TestCase):
    """Дозволена назва з недозволеним значенням не проходить."""

    def проєкція(self, розділ, вміст):
        основа = внутрішня()
        основа[розділ] = dict(основа[розділ], **вміст)
        return ПРО.проєкція(основа)

    def test_клас_присуду_лише_із_закритого_набору(self):
        п = self.проєкція("J", {"class": "VERY_GOOD"})
        self.assertNotIn("class", п["J"])
        self.assertIn("CODE_IS_OUTSIDE_THE_CLOSED_SET",
                      п["rejected_by_the_type_check"])
        self.assertIn("не встановлено", п["J"]["explanation"])

    def test_причина_це_код_а_не_вільний_текст(self):
        п = self.проєкція("J", {"why_not_established": "профіль не погоджено"})
        self.assertNotIn("why_not_established", п["J"])
        self.assertIn("NOT_A_LIST_OF_NAMES",
                      п["rejected_by_the_type_check"])

    def test_рік_це_ціле_а_не_рядок(self):
        п = self.проєкція("context", {"harvest_season": "2026"})
        self.assertNotIn("harvest_season", п["context"])
        self.assertFalse(п["harvest_season_is_always_named"])

    def test_неіснуючий_день_не_проходить(self):
        п = self.проєкція("date", {"factual_single_day": "2026-02-31"})
        self.assertNotIn("factual_single_day", п["sowing_date"])
        self.assertIn("NOT_AN_ISO_DATE", п["rejected_by_the_type_check"])

    def test_інтервал_має_рівно_оголошені_ключі(self):
        добрий = self.проєкція("date", {"factual_interval": {
            "from": "2026-04-01", "to": "2026-04-05"}})
        self.assertEqual(добрий["sowing_date"]["factual_interval"]["to"],
                         "2026-04-05")
        поганий = self.проєкція("date", {"factual_interval": {
            "from": "2026-04-01", "середина": "2026-04-03"}})
        self.assertNotIn("factual_interval", поганий["sowing_date"])
        self.assertIn("INTERVAL_HAS_UNDECLARED_KEYS",
                      поганий["rejected_by_the_type_check"])

    def test_нескінченне_число_не_проходить(self):
        основа = внутрішня()
        основа["cells"]["S_local"]["value_t_ha"] = float("inf")
        п = ПРО.проєкція(основа)
        self.assertIsNone(п["cells"]["S_local"]["value_t_ha"])
        self.assertIn("NOT_A_FINITE_NUMBER",
                      п["cells"]["S_local"]["rejected_by_the_type_check"])
        self.assertTrue(п["cells"]["S_local"]["value_is_absent_not_zero"])

    def test_дата_всередині_ідентифікатора_не_проходить(self):
        п = self.проєкція("context", {"sowing_event_id": "EV-2026-04-20"})
        self.assertNotIn("sowing_event_id", п["context"])
        self.assertIn("A_DATE_IS_EMBEDDED_IN_THE_STRING",
                      п["rejected_by_the_type_check"])

    def test_імена_відкинутих_адрес_назовні_не_йдуть(self):
        """Інакше заборонена назва виходила б через звіт про її вилучення."""
        п = ПРО.проєкція(внутрішня(J={
            "class": "UNKNOWN", "recommended_date": ДАТА_ПІДКИНУТА}))
        текст = json.dumps(п, ensure_ascii=False)
        for імʼя in ПРО.СЛУЖБОВІ:
            with self.subTest(імʼя=імʼя):
                self.assertNotIn(імʼя, текст)


class ПриватністьЗначень(unittest.TestCase):
    """Негативні випадки на ВКЛАДЕНІ обʼєкти й текстові пояснення."""

    def setUp(self):
        self.чиста = ПРО.проєкція(внутрішня())

    def брудна(self, **зміни):
        return dict(self.чиста, **зміни)

    def test_вкладений_обʼєкт_на_текстовій_адресі(self):
        клітини = dict(self.чиста["cells"])
        клітини["F_local"] = dict(клітини["F_local"],
                                  baseline_in_words={"alternative_date":
                                                     ДАТА_ПІДКИНУТА})
        р = ПРО.перевірити_приватність(self.брудна(cells=клітини))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.СТРУКТУРА_НЕ_ТА, р["states"])
        self.assertIn("d2.cells.F_local.baseline_in_words",
                      р["malformed_values_at_declared_addresses"])

    def test_список_на_скалярній_адресі(self):
        дата = dict(self.чиста["sowing_date"],
                    factual_single_day=["2026-04-02"])
        р = ПРО.перевірити_приватність(self.брудна(sowing_date=дата))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.СТРУКТУРА_НЕ_ТА, р["states"])

    def test_дата_у_непрозорому_полі(self):
        контекст = dict(self.чиста["context"], crop="Горох, посів 20.04")
        р = ПРО.перевірити_приватність(self.брудна(context=контекст))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.ДАТА_НЕ_НА_МІСЦІ, р["states"])

    def test_версія_методу_не_читається_як_дата(self):
        """`1.1.0` не є датою, і хибної знахідки тут бути не повинно."""
        self.assertIn("method_version", self.чиста["context"])
        self.assertTrue(ПРО.перевірити_приватність(self.чиста)["passed"])

    def test_жоден_тип_не_звільнений_від_скану_на_дату(self):
        """Відпечаток і версія сканувалися НЕ завжди — і це була діра.

        `quote/2026-09-20` є природною формою відпечатка знімка ціни, і
        на звільненому типі дата виходила клієнтові з `passed=true`.
        """
        for розділ, імʼя, значення in (
                ("context", "input_snapshot", "quote/2026-09-20"),
                ("context", "method_version", "2026-04-20"),
                ("J", "window_version", "2026-04-20"),
                ("price", "price_snapshot", "quote/2026-09-20")):
            with self.subTest(адреса="%s.%s" % (розділ, імʼя)):
                основа = внутрішня()
                основа[розділ] = dict(основа.get(розділ) or {},
                                      **{імʼя: значення})
                п = ПРО.проєкція(основа)
                ключ = {"context": "context", "J": "J",
                        "price": "price"}[розділ]
                self.assertNotIn(імʼя, п[ключ])
                self.assertNotIn(значення, json.dumps(п, ensure_ascii=False))
                брудна = dict(п)
                брудна[ключ] = dict(брудна[ключ], **{імʼя: значення})
                р = ПРО.перевірити_приватність(брудна)
                self.assertFalse(р["passed"])
                self.assertIn(ПРО.ДАТА_НЕ_НА_МІСЦІ, р["states"])
        self.assertTrue(ПРО.специфікація()
                        ["no_type_is_exempt_from_the_date_scan"])

    def test_дата_іншим_розділювачем_теж_дата(self):
        for значення in ("20/04", "20-04", "20 04 2026", "20.IV.2026",
                         "2026.04.20", "2026/04/20", "квітня"):
            with self.subTest(значення=значення):
                контекст = dict(self.чиста["context"],
                                crop="Горох %s" % значення)
                р = ПРО.перевірити_приватність(
                    dict(self.чиста, context=контекст))
                self.assertFalse(р["passed"], значення)
                self.assertIn(ПРО.ДАТА_НЕ_НА_МІСЦІ, р["states"])

    def test_назва_місяця_без_цифри_у_складеному_тексті(self):
        """«Сійте у квітні» цифр не має, а строк називає."""
        j = dict(self.чиста["J"], explanation="сійте у квітні")
        р = ПРО.перевірити_приватність(dict(self.чиста, J=j))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.ЦИФРА_В_ТЕКСТІ, р["states"])

    def test_службове_імʼя_в_іншому_регістрі(self):
        j = dict(self.чиста["J"], Recommended_Date="див. план")
        р = ПРО.перевірити_приватність(dict(self.чиста, J=j))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.СЛУЖБОВЕ_ЗНАЙДЕНО, р["states"])
        self.assertTrue(р["names_are_compared_without_case"])

    def test_службове_імʼя_у_значенні(self):
        контекст = dict(self.чиста["context"],
                        assessment_id="recommended_date-A1")
        р = ПРО.перевірити_приватність(dict(self.чиста, context=контекст))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.СЛУЖБОВЕ_У_ЗНАЧЕННІ, р["states"])

    def test_службове_імʼя_у_значенні_не_проходить_і_типом(self):
        п = ПРО.проєкція(внутрішня(context={
            "harvest_season": 2026,
            "assessment_id": "recommended_date=2026-04-20"}))
        self.assertNotIn("assessment_id", п["context"])

    def test_інтервал_без_другого_краю_не_інтервал(self):
        п = ПРО.проєкція(внутрішня(date={
            "factual_interval": {"from": "2026-04-01"}}))
        self.assertNotIn("factual_interval", п["sowing_date"])
        self.assertIn("INTERVAL_HAS_UNDECLARED_KEYS",
                      п["rejected_by_the_type_check"])

    def test_інтервал_навиворіт_не_проходить(self):
        п = ПРО.проєкція(внутрішня(date={
            "factual_interval": {"from": "2026-04-05", "to": "2026-04-01"}}))
        self.assertNotIn("factual_interval", п["sowing_date"])
        self.assertIn("INTERVAL_ENDS_BEFORE_IT_STARTS",
                      п["rejected_by_the_type_check"])

    def test_дата_словами_у_складеному_тексті(self):
        j = dict(self.чиста["J"], explanation="сійте 20 квітня")
        р = ПРО.перевірити_приватність(self.брудна(J=j))
        self.assertFalse(р["passed"])
        self.assertIn(ПРО.ЦИФРА_В_ТЕКСТІ, р["states"])

    def test_дозволені_адреси_дат_перелічені_явно(self):
        спец = ПРО.специфікація()
        self.assertIn("sowing_date.factual_single_day", спец["date_addresses"])
        self.assertIn("price.price_as_of", спец["date_addresses"])
        self.assertTrue(спец["privacy_checks_names_and_values"])
        self.assertTrue(спец["composed_text_carries_no_digit_and_no_"
                             "month_name"])

    def test_складений_текст_ніколи_не_копіюється_з_входу(self):
        адреси = ПРО.специфікація()["composed_text_addresses"]
        self.assertEqual(sorted(адреси), ["baseline_in_words", "explanation", "reason_text"])
        projected = ПРО.проєкція({'cells': {'S_external': {
            'reason_text': 'Сійте 2026-04-20', 'reason': 'NO_CONTRAST_NO_PENALTY'}}})
        self.assertNotIn('2026-04-20', projected['cells']['S_external']['reason_text'])
        self.assertTrue(ПРО.перевірити_приватність(projected)['passed'])


# ── СИНТЕТИЧНИЙ ПОГОДНИЙ РЯД ДЛЯ ПРИСУДУ ───────────────────────────────
def ряд(роки, зимовий=True):
    """Добовий ряд із відтворюваним ходом температури.

    Форма проста й навмисно детермінована: присуд перевіряється на
    поведінці меж, а не на красі клімату.
    """
    дати, середні = [], []
    for рік in роки:
        день = datetime.date(рік, 1, 1)
        кінець = datetime.date(рік, 12, 31)
        while день <= кінець:
            doy = день.timetuple().tm_yday
            # Один гладкий максимум у середині літа.
            t = 10.0 - 12.0 * __import__("math").cos(
                2 * 3.141592653589793 * (doy - 15) / 365.0)
            if зимовий:
                t += 2.0
            дати.append(день.isoformat())
            середні.append(round(t, 2))
            день += datetime.timedelta(days=1)
    return {"дати": дати, "ряди": {"temperature_2m_mean (°C)": середні}}


ЗИМОВІ_ПАРАМЕТРИ = {
    "biological_form": "WINTER", "indicator": "temperature_2m_mean (°C)",
    "aggregation": "MEDIAN",
    "candidate_days": {"from_month_day": "08-20", "to_month_day": "10-20"},
    "gdd_base": 0, "gdd_min_tolerance": 300, "gdd_core_low": 450,
    "gdd_core_high": 700, "gdd_max_tolerance": 900,
    "autumn_end_rule": {"mean_below_c": 5, "consecutive_days": 7,
                        "after_doy": 250},
}
ЯРІ_ПАРАМЕТРИ = {
    "biological_form": "SPRING", "indicator": "temperature_2m_mean (°C)",
    "aggregation": "MEDIAN",
    "candidate_days": {"from_month_day": "03-01", "to_month_day": "05-31"},
    "t_acceptable_c": 3, "t_core_c": 5, "core_days_after_t": 10,
    "late_tolerance_days": 11, "stable_days": 5,
}


class ПрисудJ(unittest.TestCase):
    """Класифікатор, який відмовляє на браку ОГОЛОШЕНОГО параметра."""

    def test_відсутній_параметр_називається_на_імʼя(self):
        неповні = dict(ЗИМОВІ_ПАРАМЕТРИ)
        неповні.pop("gdd_core_low")
        м = ПРС.межі(неповні, ряд([2020]), [2020], статус="EXPERT_PROPOSED")
        self.assertEqual(м["state"], ПРС.БЕЗ_ПАРАМЕТРА)
        self.assertIn("gdd_core_low", м["missing_parameters"])

    def test_правило_кінця_осені_теж_параметр(self):
        неповні = dict(ЗИМОВІ_ПАРАМЕТРИ,
                       autumn_end_rule={"mean_below_c": 5})
        м = ПРС.межі(неповні, ряд([2020]), [2020], статус="EXPERT_PROPOSED")
        self.assertEqual(м["state"], ПРС.БЕЗ_ПАРАМЕТРА)
        self.assertIn("autumn_end_rule.consecutive_days",
                      м["missing_parameters"])

    def test_невідомий_агрегат_не_підміняється_медіаною(self):
        м = ПРС.межі(dict(ЗИМОВІ_ПАРАМЕТРИ, aggregation="СЕРЕДНЄ"),
                     ряд([2020]), [2020], статус="EXPERT_PROPOSED")
        self.assertEqual(м["state"], ПРС.БЕЗ_ПАРАМЕТРА)
        self.assertIn("aggregation", м["missing_parameters"])

    def test_зимові_межі_встановлюються_й_несуть_рік_кожного_року(self):
        м = ПРС.межі(ЗИМОВІ_ПАРАМЕТРИ, ряд([2018, 2019, 2020]),
                     [2018, 2019, 2020], рік_цілі=2020,
                     статус="EXPERT_PROPOSED")
        self.assertEqual(м["state"], ПРС.МЕЖІ_ВСТАНОВЛЕНО)
        self.assertEqual([р["year"] for р in м["per_year"]],
                         [2018, 2019, 2020])
        self.assertTrue(м["core_from"] and м["core_to"])
        self.assertTrue(м["every_year_keeps_its_own_value_no_typical_"
                          "year_is_stitched"])

    def test_клас_фактичного_дня_читається_із_зони_дня(self):
        м = ПРС.межі(ЗИМОВІ_ПАРАМЕТРИ, ряд([2018, 2019, 2020]),
                     [2018, 2019, 2020], рік_цілі=2020,
                     статус="EXPERT_PROPOSED")
        ядро = ПРС.клас(м["core_from"], м)
        self.assertEqual(ядро["class"], ПРС.ЯДРО)
        поза = ПРС.клас("2020-07-01", м)
        self.assertEqual(поза["class"], ПРС.НЕВІДОМО)
        self.assertTrue(ядро["is_not_a_production_verdict"])

    def test_ярі_межі_стоять_на_стабільному_перетині(self):
        м = ПРС.межі(ЯРІ_ПАРАМЕТРИ, ряд([2019, 2020], зимовий=False),
                     [2019, 2020], рік_цілі=2020, статус="EXPERT_PROPOSED")
        self.assertEqual(м["state"], ПРС.МЕЖІ_ВСТАНОВЛЕНО)
        self.assertLessEqual(м["acceptable_from"], м["core_from"])
        self.assertLessEqual(м["core_to"], м["acceptable_to"])
        self.assertEqual(м["core_days_count"],
                         ЯРІ_ПАРАМЕТРИ["core_days_after_t"] + 1)

    def test_параметр_не_того_типу_це_названа_відмова(self):
        """`10.0` замість `10` раніше тихо ставало нулем."""
        for імʼя, значення in (("core_days_after_t", 10.0),
                               ("core_days_after_t", "10"),
                               ("late_tolerance_days", True),
                               ("stable_days", 5.0),
                               ("stable_days", 0),
                               ("t_core_c", "5"),
                               ("t_core_c", float("nan"))):
            with self.subTest(параметр=імʼя, значення=значення):
                параметри = dict(ЯРІ_ПАРАМЕТРИ, **{імʼя: значення})
                self.assertIn(імʼя, ПРС.брак_параметрів(параметри))
                м = ПРС.межі(параметри, ряд([2020], зимовий=False), [2020],
                             статус="EXPERT_PROPOSED")
                self.assertEqual(м["state"], ПРС.БЕЗ_ПАРАМЕТРА)
                self.assertIn(імʼя, м["missing_parameters"])

    def test_зимовий_параметр_рядком_не_валить_прогін(self):
        for імʼя, значення in (("gdd_core_low", "450"),
                               ("gdd_base", None),
                               ("autumn_end_rule", {"mean_below_c": 5}),
                               ("aggregation", "середнє")):
            with self.subTest(параметр=імʼя):
                параметри = dict(ЗИМОВІ_ПАРАМЕТРИ)
                if значення is None:
                    параметри.pop(імʼя)
                else:
                    параметри[імʼя] = значення
                м = ПРС.межі(параметри, ряд([2020]), [2020],
                             статус="EXPERT_PROPOSED")
                self.assertEqual(м["state"], ПРС.БЕЗ_ПАРАМЕТРА)
                self.assertTrue(м["missing_parameters"])

    def test_статус_approved_у_будь_якому_регістрі_відхиляється(self):
        for статус in ("APPROVED", "approved", " Approved "):
            with self.subTest(статус=статус):
                р = ПРС.присуд("Пшениця озима", "2020-09-20", ряд([2019]),
                               [2019], параметри=ЗИМОВІ_ПАРАМЕТРИ,
                               статус=статус)
                self.assertEqual(р["state"],
                                 "RESEARCH_STATUS_IS_NOT_DECLARED")

    def test_без_дати_клас_невідомий_а_не_поза(self):
        м = ПРС.межі(ЗИМОВІ_ПАРАМЕТРИ, ряд([2020]), [2020],
                     статус="EXPERT_PROPOSED")
        к = ПРС.клас(None, м)
        self.assertEqual(к["class"], ПРС.НЕВІДОМО)
        self.assertEqual(к["why"], ПРС.БЕЗ_ДАТИ)

    def test_виробничий_присуд_стоїть_на_закритих_воротах(self):
        р = ПРС.присуд("Пшениця озима", "2025-09-20", ряд([2024]), [2024])
        self.assertEqual(р["state"], ПРС.ВОРОТА_ЗАКРИТІ)
        self.assertEqual(р["class"], ПРС.НЕВІДОМО)
        self.assertFalse(р["profile_gate"]["allowed"])

    def test_прямі_параметри_не_можуть_назватися_APPROVED(self):
        р = ПРС.присуд("Пшениця озима", "2025-09-20", ряд([2024]), [2024],
                       параметри=ЗИМОВІ_ПАРАМЕТРИ, статус="APPROVED")
        self.assertEqual(р["state"], "RESEARCH_STATUS_IS_NOT_DECLARED")
        self.assertTrue(р["is_not_a_production_verdict"])

    def test_дослідницький_результат_несе_свій_статус(self):
        р = ПРС.присуд("Пшениця озима", "2020-09-20", ряд([2018, 2019]),
                       [2018, 2019], параметри=ЗИМОВІ_ПАРАМЕТРИ,
                       статус="EXPERT_PROPOSED")
        self.assertEqual(р["status"], "EXPERT_PROPOSED")
        self.assertTrue(р["is_not_a_production_verdict"])
        self.assertTrue(ПРС.специфікація()["research_results_activate_"
                                           "nothing"])


# ── СТЕНД НОСІЯ ФАКТІВ ДЛЯ ЗВЕДЕННЯ ────────────────────────────────────
class Стенд:
    """Мінімальний носій фактів · рівно ті звернення, що робить зведення."""

    def __init__(self, поля=(), реєстр=None, добові=None):
        self.farm = "FARM"
        self.реєстр = реєстр or {}
        self.добові_ряди = добові or {}
        self._поля = list(поля)
        self.контекст = None
        self.прийнятий_знімок = None
        self.приймання_провенанс = {}
        self.знімок = None
        self.журнал = {}
        self.журнал_колонки = ()
        self.журнал_сирі = []

    def поля(self):
        return list(self._поля)

    def номери_рядків_урожайності(self):
        return []

    def сирий_рядок_урожайності(self, номер):
        return None

    def статус_рядка_урожайності(self, номер):
        return None

    def операція(self, поле, рік):
        return {}

    def операції_сирі(self, поле, рік):
        return []

    def дублікати_журналу(self):
        return {"state": "NO_RAW_ROWS"}

    def ворота_ціни(self, культура):
        return {"state": "NO_PRICE", "eligible": False, "crop": культура}


class ЗведенняШляху(unittest.TestCase):
    """Послідовність доходить до проєкції й називає кожне блокування."""

    def зведене(self, **стенд):
        ц = {"field": "F-01", "crop": "Пшениця озима", "season": 2026}
        return ЗВС.зведення(ц, Стенд(**стенд))

    def test_ланки_лежать_усередині_проєкції_а_не_поруч(self):
        з = self.зведене()
        self.assertEqual(sorted(з), ["internal_block_is_not_published",
                                     "module_version",
                                     "nothing_travels_beside_the_projection",
                                     "privacy", "projection"])
        self.assertTrue(з["nothing_travels_beside_the_projection"])
        ланки = з["projection"]["chain"]
        self.assertEqual(з["projection"]["chain_order"],
                         list(ПРО.ПОРЯДОК_ЛАНОК))
        for крок in ПРО.ПОРЯДОК_ЛАНОК:
            with self.subTest(крок=крок):
                self.assertIn(крок, ланки)

    def test_готовність_проходить_той_самий_перелік(self):
        з = self.зведене()
        готовність = з["projection"]["readiness"]
        self.assertIn(готовність["j_class"], ПРО.ЗАКРИТІ["j_class"])
        self.assertEqual(sorted(готовність["cells_blocked"]),
                         sorted(ПРО.КЛІТИНКИ))

    def test_клас_присуду_поза_закритим_набором_не_проходить_і_в_готовності(
            self):
        п = ПРО.проєкція({"readiness": {"j_class": "VERY_GOOD"}})
        self.assertNotIn("j_class", п["readiness"])
        self.assertIn("CODE_IS_OUTSIDE_THE_CLOSED_SET",
                      п["rejected_by_the_type_check"])

    def test_проєкція_побудована_і_приватність_перевірена(self):
        з = self.зведене()
        self.assertEqual(з["projection"]["projection"],
                         ПРО.ПРОЄКЦІЮ_ЗРОБЛЕНО)
        self.assertTrue(з["privacy"]["passed"])
        self.assertTrue(з["internal_block_is_not_published"])

    def test_цінові_ворота_чужої_культури_називаються_й_ціна_не_виходить(
            self):
        """Блокування існувало, рахувалося й викидалося."""
        class ЧужаЦіна(Стенд):
            def ворота_ціни(self, культура):
                return {"state": "READ", "eligible": True, "crop": "Соя",
                        "as_of_date": "2026-09-20",
                        "price_class": "DECLARED", "source": "прайс"}

        ц = {"field": "F-01", "crop": "Пшениця озима", "season": 2026}
        з = ЗВС.зведення(ц, ЧужаЦіна())
        self.assertIn(ЗВС.ЦІНА_ЧУЖОЇ,
                      з["projection"]["readiness"]["named_blockers"])
        self.assertEqual(з["projection"]["price"], {})
        self.assertTrue(з["privacy"]["passed"])

    def test_брак_параметрів_профілю_доходить_до_клієнта(self):
        """«Профіль не погоджено» і «немає gdd_core_low» — різні речі."""
        словник = ПРО.специфікація()["composed_text_vocabulary"]["reason"]
        self.assertIn(ЗВС.БЕЗ_ПАРАМЕТРІВ, словник)
        for код in (ПРС.ФОРМА_НЕВІДОМА, ПРС.БЕЗ_ПОКАЗНИКА, ПРС.БЕЗ_РОКІВ,
                    ПРС.БЕЗ_ОСІННЬОГО_КІНЦЯ, ПРС.БЕЗ_ПЕРЕТИНУ):
            with self.subTest(код=код):
                self.assertIn(код, словник)
        п = ПРО.проєкція({"J": {
            "class": "UNKNOWN", "boundaries_state": ПРС.БЕЗ_ПАРАМЕТРА,
            "missing_profile_parameters": ["gdd_core_low", "aggregation"],
            "blockers": [ПРС.БЕЗ_ПАРАМЕТРА]}})
        self.assertEqual(п["J"]["missing_profile_parameters"],
                         ["gdd_core_low", "aggregation"])
        self.assertIn("не оголошено потрібних параметрів",
                      п["J"]["explanation"])

    def test_жодна_клітина_не_відкрита_без_профілю(self):
        з = self.зведене()["projection"]["readiness"]
        self.assertEqual(з["cells_open"], [])
        self.assertEqual(sorted(з["cells_blocked"]), sorted(ПРО.КЛІТИНКИ))

    def test_блокування_названі_а_не_згорнуті_в_одне(self):
        з = self.зведене()
        названі = з["projection"]["readiness"]["named_blockers"]
        self.assertIn(ЗВС.НЕ_ПОГОДЖЕНО, названі)
        self.assertIn(ЗВС.БЕЗ_ДАТИ, названі)
        self.assertIn(ПОГ_БЕЗ_ТОЧКИ, названі)
        self.assertIn(ЗВС.ЦІНА_ЗАКРИТА, названі)
        self.assertIn(ЗВС.ГОРИЗОНТ, названі)

    def test_кожен_код_блокування_має_фразу_в_словнику_проєкції(self):
        """Інакше публічне пояснення мовчало б саме там, де має говорити."""
        словник = ПРО.специфікація()["composed_text_vocabulary"]["reason"]
        для_перевірки = [
            ЗВС.НЕ_ПОГОДЖЕНО, ЗВС.БЕЗ_ДАТИ, ЗВС.ІНТЕРВАЛ, ЗВС.ПОХОДЖЕННЯ,
            ЗВС.ПОГОДА_НЕПОВНА, ЗВС.ГОРИЗОНТ, ЗВС.БЕЗ_КАНДИДАТІВ,
            ЗВС.ОДНОБІЧНИЙ, ЗВС.ЗОВНІШНІЙ_ПЛЮС, ЗВС.ЦІНА_ЗАКРИТА,
            ЗВС.БЕЗ_БАЗИ_F, ЗВС.БЕЗ_КРИВОЇ, ПОГ_БЕЗ_ТОЧКИ,
            ПОГ_БЕЗ_РЯДУ, ЗВС.ЦІНА_ЧУЖОЇ, ЗВС.БЕЗ_ПАРАМЕТРІВ]
        for код in для_перевірки:
            with self.subTest(код=код):
                self.assertIn(код, словник)

    def test_відсутня_метеоточка_відрізняється_від_відсутнього_ряду(self):
        без_точки = self.зведене()["projection"]["readiness"]
        self.assertIn(ПОГ_БЕЗ_ТОЧКИ, без_точки["named_blockers"])
        з_точкою = (self.зередене_з_точкою()["projection"]["readiness"])
        self.assertIn(ПОГ_БЕЗ_РЯДУ, з_точкою["named_blockers"])
        self.assertNotIn(ПОГ_БЕЗ_ТОЧКИ, з_точкою["named_blockers"])

    def зередене_з_точкою(self):
        ц = {"field": "F-01", "crop": "Пшениця озима", "season": 2026}
        стенд = Стенд(реєстр={"F-01": {"метеоточка_id": "WX-01"}})
        return ЗВС.зведення(ц, стенд)

    def test_оголошені_показники_названі_явно(self):
        спец = ЗВС.специфікація()
        self.assertEqual(len(спец["declared_required_indicators"]), 3)
        self.assertEqual(spec_chain(спец), list(ПРО.ПОРЯДОК_ЛАНОК))
        self.assertTrue(спец["blocker_codes_have_a_phrase_in_the_projection_"
                             "vocabulary"])

    def test_усі_вісім_культур_лишаються_в_реєстрі(self):
        покриття = ПРОФ.покриття()
        self.assertTrue(покриття["all_eight_crops_stay_in_the_matrix"])
        self.assertEqual(покриття["crops_with_any_allowed_pathway"], 0)



def spec_chain(спец):
    """Порядок ланок зі специфікації зведення · для читабельності тесту."""
    return list(спец["chain"])


if __name__ == "__main__":
    unittest.main()
