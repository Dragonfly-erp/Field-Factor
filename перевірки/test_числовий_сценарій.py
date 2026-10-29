# -*- coding: utf-8 -*-
"""Поведінкові тести сценарного числа · список координатора #6114777182 §4.

Тести стоять на СПРАВЖНЬОМУ версійованому реєстрі моделей, не на
вигаданих параметрах. Приватних даних господарства тут немає зовсім:
контексти збираються руками, тому ці тести однаково працюють у CI.

Соняшниковий відʼємний сценарій із попереднього receipt більше не є
продуктовим доказом: джерело дає протилежні напрями за гібридом і
удобренням. Тест закріплює відмову від перенесення цього числа.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import контрасти as КТ          # noqa: E402
from app.core.напрями import наука as Н               # noqa: E402
from app.core.напрями import сценарне_число as СЧ     # noqa: E402

# Контекст, якого достатньо стратам цих моделей. Нічого зайвого: кожен
# ключ тут названий самими умовами страт.
ВОЛОГИЙ = {"seasonal_climate": {"precipitation_mm": 420.0}}
СУХИЙ = {"seasonal_climate": {"precipitation_mm": 180.0}}
ЗНАК = {"actual_yield_t_ha": 10.0}
# Ріпак тепер має ДІЄВУ умову, названу його ж джерелом: відносні весняні
# опади. Контекст без неї законно не дає числа, тому для ріпаку потрібен
# окремий контекст із прочитаною весною.
ВОЛОГИЙ_РІПАК = dict(ВОЛОГИЙ, rape_spring={
    "actual_relative": 0.9, "deficit_frequency": 0.2,
    "state": "RAPE_SPRING_READ"})
# Гречка тепер має ДІЄВИЙ вимір міжряддя, названий джерелом Berdin:
# 15 см проти 45 см зсувають оптимум. Оголошене Власником міжряддя
# гречки 12,5 см потрапляє у вузькорядну страту.
ВУЗЬКЕ_МІЖРЯДДЯ = dict(ВОЛОГИЙ, row_spacing_cm=12.5)
ШИРОКЕ_МІЖРЯДДЯ = dict(ВОЛОГИЙ, row_spacing_cm=45.0)
СУХИЙ_РІПАК = dict(ВОЛОГИЙ, rape_spring={
    "actual_relative": 0.10, "deficit_frequency": 0.2,
    "state": "RAPE_SPRING_READ"})

ВОРОТА = {"state": "PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED", "eligible": False,
          "hypothetical_price_scenario": {
              "price_class": "HYPOTHETICAL_PRICE_SCENARIO",
              "price_uah_t": 7000, "as_of_date": "2026-09-20",
              "is_farm_actual_money": False}}
БЕЗ_ВОРІТ = {"state": "PRICE_NOT_FOUND", "eligible": False}


class ЗнакСценарію(unittest.TestCase):
    """1–3 · додатний, невідомий за конфлікту й обґрунтований нуль."""

    def test_01_кукурудза_дає_додатний_знак(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertGreater(сц["signed_delta_y_central_t_ha"], 0)
        self.assertEqual(сц["direction"], "ALTERNATIVE_WOULD_GIVE_MORE")

    def test_02_соняшниковий_конфлікт_не_дає_знака(self):
        сц = СЧ.норма("Соняшник", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА)
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])
        self.assertIsNone(сц["scenario_money"])
        self.assertFalse(сц["applicable"])
        self.assertTrue(сц["this_is_unknown_not_zero"])
        self.assertIn("гібрид", сц["why"])

    def test_03_пшениця_дає_обчислений_нуль_а_не_порожнє(self):
        """Приклад законного нуля переїхав із гречки на ПШЕНИЦЮ.

        І це краще: нуль гречки був наслідком СИМЕТРИЧНИХ припущених
        параметрів, тобто нульовим за побудовою. Нуль пшениці — медіана
        35 СПОСТЕРЕЖЕНИХ контрастів сорт×рік у Spink 1999: джерело
        справді показує, що чотириразова зміна норми на медіані нічого
        не змінює.
        """
        сц = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertEqual(сц["signed_delta_y_central_t_ha"], 0.0)
        self.assertIsNotNone(сц["signed_delta_y_central_t_ha"])
        self.assertEqual(сц["direction"],
                         "NO_MATERIAL_DIFFERENCE_WITHIN_THE_MODEL")
        # І він НЕ накладений симетрією.
        self.assertFalse(сц["zero_is_imposed_by_the_assumed_symmetry"])

    def test_04_нуль_і_порожнє_не_одне_й_те_саме(self):
        нуль = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        порожньо = СЧ.норма("Кукурудза на зерно", СУХИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(нуль["signed_delta_y_central_t_ha"], 0.0)
        self.assertIsNone(порожньо["signed_delta_y_central_t_ha"])
        self.assertTrue(порожньо["null_is_never_zero"])


class КонтекстРухаєЧисло(unittest.TestCase):
    """6 · модель із джерела, чиє число СПРАВДІ залежить від умов."""

    def test_05_суха_страта_не_дає_числа_взагалі(self):
        сц = СЧ.норма("Кукурудза на зерно", СУХИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"],
                         "THE_STRATUM_ITSELF_REPORTS_NO_DETECTABLE_EFFECT")
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])
        self.assertTrue(сц["undetected_is_not_zero"])
        self.assertTrue(сц["this_is_a_detection_limit_not_a_proven_zero"])

    def test_06_волога_страта_дає_число(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertIsNotNone(сц["signed_delta_y_central_t_ha"])

    def test_07_та_сама_культура_дві_умови_два_різні_присуди(self):
        a = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        b = СЧ.норма("Кукурудза на зерно", СУХИЙ, ЗНАК, ВОРОТА)
        self.assertNotEqual(a["state"], b["state"])
        self.assertNotEqual(a["stratum_id"], b["stratum_id"])

    def test_08_число_масштабується_власним_урожаєм_поля(self):
        мало = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ,
                        {"actual_yield_t_ha": 5.0}, ВОРОТА)
        багато = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ,
                          {"actual_yield_t_ha": 12.0}, ВОРОТА)
        self.assertLess(мало["signed_delta_y_central_t_ha"],
                        багато["signed_delta_y_central_t_ha"])
        # Та сама ВІДНОСНА частка, різний масштаб — бо база різна.
        self.assertAlmostEqual(мало["relative_central"],
                               багато["relative_central"], places=9)

    def test_09_без_урожаю_тонн_немає_і_причина_названа(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, {}, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.БЕЗ_БАЗИ)
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])
        self.assertIsNotNone(сц["relative_central"])

    def test_10_без_умов_страта_не_підходить_за_умовчанням(self):
        сц = СЧ.норма("Кукурудза на зерно", {}, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], Н.СТРАТУ_НЕ_ВИЗНАЧЕНО)
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])


class КінціСценарію(unittest.TestCase):
    """Кінці оголошені ДЖЕРЕЛОМ, не обрані тут."""

    def test_11_кінці_це_смуга_умов_страти(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["scenario_from_rate"], 60000)
        self.assertEqual(сц["scenario_to_rate"], 86485)
        self.assertTrue(сц["endpoints_are_source_declared_not_invented"])

    def test_12_кінці_не_є_медіаною_практики_господарства(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["endpoints_are_not_the_farm_median_practice"])
        self.assertTrue(сц["endpoints_are_not_a_proven_optimum_for_this_farm"])

    def test_13_опора_не_екстраполюється(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["no_extrapolation_beyond_the_support"])


class БазисНеПереводиться(unittest.TestCase):
    """10 · незбіжні одиниці · застереження, і НУЛЬ переводів."""

    def test_14_сценарій_у_власному_базисі_моделі(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(
            сц["scenario_is_expressed_in_the_models_own_declared_basis"])
        self.assertTrue(сц["no_basis_conversion_was_performed"])

    def test_15_базис_якого_фарма_не_пише_названий_прямо(self):
        """Приклад тепер ГОРОХ, і це результат роботи.

        Пшениця перейшла на ПОСІЯНІ насінини Spink 1999, тобто на
        базис, який господарство справді пише, тому непридатним
        прикладом вона бути перестала. Горох лишається оголошеним у
        ЧИСТИХ ЖИВИХ насінинах — їх не пише ніхто тут.
        """
        сц = СЧ.норма("Горох", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["scenario_rate_unit"],
                         "GERMINABLE_SEEDS_PER_SQ_M")
        self.assertFalse(сц["farm_records_this_basis"])
        self.assertFalse(сц["is_actionable_by_this_farm_as_recorded"])
        self.assertIn("D19", сц["transfer_caveat"])

    def test_16_базис_цього_поля_сумісний_із_моделлю(self):
        запис = {"value": 75, "unit_class": Н.ТИС_НАСІНИН_ГА}
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                      запис_норми=запис)
        self.assertTrue(сц["farm_records_this_basis"])
        self.assertEqual(сц["this_fields_recorded_basis"], "SOWN_SEEDS_PER_HA")
        self.assertTrue(сц["is_actionable_by_this_farm_as_recorded"])
        self.assertNotIn("transfer_caveat", сц)

    def test_16a_запис_кг_га_не_робить_модель_насінин_застосовною(self):
        запис = {"value": 232, "unit_class": Н.КГ_ГА}
        сц = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                      запис_норми=запис)
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertEqual(сц["this_fields_recorded_basis"], "SOWN_KG_PER_HA")
        self.assertTrue(сц["farm_records_this_basis"])
        self.assertFalse(сц["farm_action_feasible"])
        self.assertFalse(сц["applicable"])
        self.assertIn("М1000", сц["transfer_caveat"])
        self.assertIn("кг/га", сц["transfer_caveat"])
        self.assertTrue(сц["no_basis_conversion_was_performed"])

    def test_16b_без_записаної_норми_немає_дії_навіть_за_базисом_господарства(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["farm_records_this_basis"])
        self.assertFalse(сц["this_fields_recorded_rate_is_present"])
        self.assertFalse(сц["farm_action_feasible"])
        self.assertFalse(сц["applicable"])
        self.assertIn("норму не записано", сц["client_applicability_uk"])

    def test_17_жодне_число_не_множилось_на_перевідний_коефіцієнт(self):
        сц = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        # Кінці мусять лишитися РІВНО тими, що оголосила модель.
        модель = Н.експертні_моделі(
            Н.група_культури("Пшениця озима"), Н.ГУСТОТА)[0]
        дов = None
        for с in (модель["expert_model"].get("strata") or ()):
            if с.get("stratum_id") == сц["stratum_id"]:
                дов = с.get("condition_reference")
        self.assertEqual(сц["scenario_from_rate"], дов["low"])
        self.assertEqual(сц["scenario_to_rate"], дов["high"])


class ГрошіСценарію(unittest.TestCase):
    """7, 11, 12 · тожсамість ціни, порожня ціна, канон лишається null."""

    def test_18_тожсамість_дy_на_ціну_тієї_самої_культури(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        гр = сц["scenario_money"]
        очікувано = round(сц["signed_delta_y_central_t_ha"] * 7000, 2)
        self.assertEqual(гр["gross_uah_ha"], очікувано)
        self.assertEqual(гр["identity"],
                         "SIGNED_DELTA_Y_T_HA x SAME_CROP_PRICE_UAH_T")

    def test_19_клас_ціни_саме_той_що_робить_це_сценарієм(self):
        гр = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК,
                      ВОРОТА)["scenario_money"]
        self.assertEqual(гр["pricing_class"], "HYPOTHETICAL_PRICE_SCENARIO")
        self.assertFalse(гр["is_farm_actual_money"])
        self.assertFalse(гр["is_canonical_envelope_money"])
        self.assertTrue(гр["may_not_be_booked_in_p2"])
        self.assertTrue(гр["canonical_uah_remains_null"])

    def test_20_без_ціни_гривня_лишається_null_а_не_нулем(self):
        гр = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК,
                      БЕЗ_ВОРІТ)["scenario_money"]
        self.assertIsNone(гр["gross_uah_ha"])
        self.assertEqual(гр["state"], "NO_SCENARIO_PRICE_FOR_THIS_CROP")
        self.assertTrue(гр["null_is_never_zero"])

    def test_21_відʼємний_дy_дає_відʼємну_гривню(self):
        гр = СЧ.гривня({"low": -0.4, "central": -0.2,
                        "high": -0.1}, ВОРОТА)
        self.assertEqual(гр["gross_uah_ha"], -1400.0)
        self.assertLess(гр["gross_uah_ha"], 0)

    def test_22_нульовий_дy_дає_нульову_гривню_а_не_null(self):
        # Нуль переїхав на пшеницю разом із прикладом законного нуля:
        # гречка тепер має справжній внутрішній оптимум і нуля не дає.
        сц = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["signed_delta_y_central_t_ha"], 0.0)
        self.assertEqual(сц["scenario_money"]["gross_uah_ha"], 0.0)
        self.assertIsNotNone(сц["scenario_money"]["gross_uah_ha"])

    def test_23_гроші_не_зʼявляються_без_фізичного_числа(self):
        гр = СЧ.гривня({}, ВОРОТА)
        self.assertIsNone(гр["gross_uah_ha"])
        self.assertEqual(гр["state"],
                         "NO_SIGNED_DELTA_Y_SO_MONEY_IS_UNDEFINED")

    def test_23a_власна_ціна_господарства_теж_дає_гривню_сценарію(self):
        # Ціна, що пройшла всі ворота (eligible), не має гіршої долі за чуже котирування (29.10.2026).
        ворота = {"eligible": True, "price_uah_t": "7000.0", "price_class": "FARM_PRICE", "as_of_date": "2026-10-01"}
        гр = СЧ.гривня({"low": 0.1, "central": 0.5, "high": 0.9}, ворота)
        self.assertEqual(гр["gross_uah_ha"], 3500.0)
        self.assertEqual(гр["pricing_class"], "FARM_PRICE")
        self.assertFalse(гр["is_canonical_envelope_money"])
        self.assertTrue(гр["canonical_uah_remains_null"])


ОБЛАСТЬ = {
    "genotype_era_trial_series": "CIMMYT_ESA_EARLY_MAIZE_2000_2018",
    "genotype_release_year": 2005,
    "alternative_genotype_release_year": 2015,
    "genotype_era_stress_environment": "managed_drought",
}


# Вісім ДЕМОНСТРАЦІЙНИХ запитів пари · по одному на культуру. Кожен
# адресує рівно названі генотипи й рівно названий контекст джерела.
ПАРИ = {
    "Кукурудза на зерно": ({"from": "Sarolta", "to": "NK Lucius",
                            "context": "row45", "at_rate": 70000}, 1.4),
    "Пшениця озима": ({"from": "AVALON", "to": "BRIGADIER",
                       "context": "1997", "at_rate": 80}, 1.5),
    "Ріпак озимий": ({"from": "Castille", "to": "Excalibur",
                      "context": "HM09", "at_rate": 20}, -0.1),
    "Соя": ({"from": "Satelia", "to": "Tertia",
             "context": "2023", "at_rate": 60}, 0.746),
    "Соняшник": ({"from": "Yarylo", "to": "Khoryv",
                  "context": "N30P30K30", "at_rate": 40000}, 0.17),
    "Жито озиме": ({"from": "KWS Serafino", "to": "KWS Tayo",
                    "context": "UKtreated"}, 0.515),
    "Горох": ({"from": "CDC Raezer", "to": "CDC Saffron",
               "context": "N0S0", "at_rate": 100}, 0.31),
    "Гречка": ({"from": "Ювілейна 100", "to": "Слобожанка",
                "context": "row15", "at_rate": 300}, -0.06),
}


class ЗамінаНазваногоГенотипуВісімКультур(unittest.TestCase):
    """Приймання Власника, пункт 1 · ВІСІМ маршрутів заміни назв.

    Era-схил «не є ефектом заміни названих гібридів» — і це правда. Цей
    маршрут саме ним і є: пара рівно названих генотипів ТОГО САМОГО
    досліду при збіжних умовах. Один рік, одне місце, та сама густота.
    """

    def test_g20_ВСІ_вісім_культур_мають_виконуваний_маршрут(self):
        for культура, (запит, _) in ПАРИ.items():
            г = СЧ.генотип(культура, {СЧ.КЛЮЧ_ПАРИ: запит})
            self.assertEqual(г["state"], СЧ.ПАРА_ОЦІНЕНО, культура)
            self.assertIsNotNone(г["signed_delta_y_central_t_ha"], культура)

    def test_g21_НЕЗАЛЕЖНА_арифметика_до_1e_9(self):
        """Очікувані числа зафіксовані тут, а не взяті з продукту."""
        for культура, (запит, очікуване) in ПАРИ.items():
            г = СЧ.генотип(культура, {СЧ.КЛЮЧ_ПАРИ: запит})
            self.assertAlmostEqual(г["signed_delta_y_central_t_ha"],
                                   очікуване, delta=1e-9, msg=культура)

    def test_g22_обидва_знаки_зʼявляються_на_справжніх_парах(self):
        знаки = set()
        for культура, (запит, _) in ПАРИ.items():
            дy = СЧ.генотип(культура, {СЧ.КЛЮЧ_ПАРИ: запит})[
                "signed_delta_y_central_t_ha"]
            знаки.add(-1 if дy < 0 else 1 if дy > 0 else 0)
        # Якби пари підбирались під знак, усі були б одного.
        self.assertEqual(знаки, {-1, 1})

    def test_g23_справжнє_поле_ЗАВЖДИ_поза_областю(self):
        for культура in ПАРИ:
            г = СЧ.генотип(культура, ВОЛОГИЙ)
            self.assertEqual(г["state"], СЧ.ПАРА_ПОЗА_ОБЛАСТЮ, культура)
            self.assertIsNone(г["signed_delta_y_central_t_ha"])
            self.assertTrue(г["refusal_is_not_a_zero_effect"])
            self.assertFalse(г["applicable"])

    def test_g24_невипробуваний_генотип_ОТРИМУЄ_відмову(self):
        г = СЧ.генотип("Кукурудза на зерно", {СЧ.КЛЮЧ_ПАРИ: {
            "from": "Sarolta", "to": "ГІБРИД-ЯКОГО-НЕ-БУЛО",
            "context": "row45", "at_rate": 70000}})
        self.assertEqual(г["state"], СЧ.ПАРА_НЕ_НАЗВАНИЙ)
        self.assertEqual(г["which"], "to")
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertIn("не випробувало", г["why"])

    def test_g25_неоголошений_контекст_ОТРИМУЄ_відмову(self):
        г = СЧ.генотип("Кукурудза на зерно", {СЧ.КЛЮЧ_ПАРИ: {
            "from": "Sarolta", "to": "NK Lucius",
            "context": "row999", "at_rate": 70000}})
        self.assertEqual(г["state"], СЧ.ПАРА_КОНТЕКСТ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])

    def test_g26_НЕЗБІЖНА_густота_ОТРИМУЄ_відмову_зі_списком(self):
        """Головна межа абсолютного роду: не змішувати ефект густоти."""
        г = СЧ.генотип("Кукурудза на зерно", {СЧ.КЛЮЧ_ПАРИ: {
            "from": "Sarolta", "to": "NK Lucius",
            "context": "row45", "at_rate": 55000}})
        self.assertEqual(г["state"], СЧ.ПАРА_НЕ_ЗБІЖНІ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertEqual(г["rates_where_both_were_tested"],
                         [50000, 70000, 90000])
        self.assertIn("перестала б бути генотипною", г["why"])

    def test_g27_відносний_рід_рахує_проти_СПІЛЬНОГО_контролю(self):
        г = СЧ.генотип("Жито озиме", {СЧ.КЛЮЧ_ПАРИ: ПАРИ["Жито озиме"][0]})
        self.assertEqual(г["pair_metric"], Н.ПАРА_ВІДНОСНА)
        self.assertEqual(г["index_from"], 96)
        self.assertEqual(г["index_to"], 101)
        self.assertEqual(г["shared_control_yield_t_ha"], 10.3)
        self.assertTrue(г["index_is_a_relative_percent_not_a_yield"])

    def test_g28_абсолютний_рід_називає_ОДНАКОВУ_густоту(self):
        г = СЧ.генотип("Соя", {СЧ.КЛЮЧ_ПАРИ: ПАРИ["Соя"][0]})
        self.assertEqual(г["pair_metric"], Н.ПАРА_АБСОЛЮТНА)
        self.assertEqual(г["both_arms_at_the_same_rate"], 60)
        self.assertTrue(г["conditions_are_matched_not_adjusted"])
        self.assertEqual(г["source_basis"], "GERMINABLE_SEEDS_PER_SQ_M")

    def test_g29_жодне_число_НЕ_є_історією_господарства(self):
        for культура, (запит, _) in ПАРИ.items():
            для = (СЧ.генотип(культура, {СЧ.КЛЮЧ_ПАРИ: запит}),
                   СЧ.генотип(культура, ВОЛОГИЙ))
            for г in для:
                self.assertTrue(г["is_a_declared_test_or_future_example"])
                self.assertTrue(
                    г["must_not_be_counted_as_farm_historical_coverage"])
                self.assertFalse(
                    г["counts_towards_numeric_diagnostic_coverage"])
                self.assertFalse(г["farm_action_feasible"])
                self.assertFalse(г["valuation_eligible"])
                self.assertTrue(
                    г["does_not_substitute_for_the_rate_component"])

    def test_g30_інтерполяція_між_плечима_заборонена(self):
        for культура, (запит, _) in ПАРИ.items():
            г = СЧ.генотип(культура, {СЧ.КЛЮЧ_ПАРИ: запит})
            self.assertFalse(
                г["interpolation_between_tested_arms_permitted"])

    def test_g31_одне_значення_НЕ_вдає_смугу(self):
        г = СЧ.генотип("Соняшник", {СЧ.КЛЮЧ_ПАРИ: ПАРИ["Соняшник"][0]})
        self.assertEqual(г["signed_delta_y_low_t_ha"],
                         г["signed_delta_y_high_t_ha"])
        self.assertTrue(г["a_single_value_is_not_a_confidence_interval"])

    def test_g32_обидва_маршрути_видимі_де_обидва_є(self):
        """Кукурудза має й парний, і епохальний. Вони не підміняють один
        одного: це два РІЗНІ генотипні питання."""
        г = СЧ.генотип("Кукурудза на зерно",
                       {СЧ.КЛЮЧ_ПАРИ: ПАРИ["Кукурудза на зерно"][0]})
        self.assertEqual(г["genotype_routes_available"],
                         [Н.ПАРНА_ВІСЬ, Н.ГЕНОТИПНА_ВІСЬ]
                         if Н.ПАРНА_ВІСЬ < Н.ГЕНОТИПНА_ВІСЬ
                         else [Н.ГЕНОТИПНА_ВІСЬ, Н.ПАРНА_ВІСЬ])
        self.assertEqual(г["genotype_axis"], Н.ПАРНА_ВІСЬ)


def _епоха(культура, контекст):
    """Епохальне читання · воно живе ПОРУЧ із парним, а не замість.

    Диспетчер віддає парний маршрут головною відповіддю, тому era-читання
    читається з `other_genotype_readings`. Де парного маршруту немає,
    епохальне стає головним і читається прямо.
    """
    г = СЧ.генотип(культура, контекст)
    for ч in (г.get("other_genotype_readings") or ()):
        if ч.get("genotype_axis") == Н.ГЕНОТИПНА_ВІСЬ:
            return ч
    return г


class ГенотипнаЕпохаВЗаявленійОбласті(unittest.TestCase):
    """Приймання §6.1 · складова ГЕНОТИП має виконуваний маршрут.

    «Генотип при невідомій історії — явно тестовий/майбутній приклад;
    не рахувати його як історичне покриття господарства… немає моделі
    компонента взагалі — компонент не завершений.»

    Тому модель існує, рахує число ВСЕРЕДИНІ своєї оголошеної області,
    відмовляє поза нею — і сама забороняє рахувати себе історією цього
    господарства.
    """

    def test_g1_справжнє_поле_ЗАВЖДИ_поза_областю(self):
        ч = _епоха("Кукурудза на зерно", ВОЛОГИЙ)
        self.assertEqual(ч["state"], СЧ.ЕПОХА_ПОЗА_ОБЛАСТЮ)
        self.assertIsNone(ч["signed_delta_y_central_t_ha"])
        self.assertIn("серії CIMMYT", ч["why"])
        # Епохальне читання прямо каже, що воно НЕ заміна назв.
        self.assertTrue(ч["is_not_a_named_hybrid_substitution_effect"])
        self.assertTrue(ч["may_not_be_summed_with_the_pair_reading"])

    def test_g2_всередині_області_число_Є(self):
        г = _епоха("Кукурудза на зерно", ОБЛАСТЬ)
        self.assertEqual(г["state"], СЧ.ЕПОХА_ОЦІНЕНО)
        self.assertEqual(г["signed_delta_y_central_t_ha"], 0.46)
        self.assertEqual(г["slope_kg_ha_per_year"], 46.0)
        self.assertEqual(г["cohort_year_span"], 10.0)

    def test_g3_НЕЗАЛЕЖНА_арифметика_до_1e_9(self):
        """Порахувано тут, окремо від production-коду."""
        for середовище, схил in (("optimum", 118), ("low_nitrogen", 63),
                                 ("managed_drought", 46),
                                 ("random_stress", 61)):
            для = dict(ОБЛАСТЬ,
                       genotype_era_stress_environment=середовище)
            свій = (2015 - 2005) * схил / 1000.0
            ч = _епоха("Кукурудза на зерно", для)
            self.assertEqual(ч["state"], СЧ.ЕПОХА_ОЦІНЕНО, середовище)
            self.assertAlmostEqual(ч["signed_delta_y_central_t_ha"], свій,
                                   delta=1e-9, msg=середовище)

    def test_g4_середовище_ДІЄВЕ_а_не_оформлення(self):
        засуха = _епоха("Кукурудза на зерно", ОБЛАСТЬ)
        оптимум = _епоха("Кукурудза на зерно", dict(
            ОБЛАСТЬ, genotype_era_stress_environment="optimum"))
        self.assertNotEqual(засуха["signed_delta_y_central_t_ha"],
                            оптимум["signed_delta_y_central_t_ha"])
        self.assertEqual(засуха["operative_dimensions"],
                         ["genotype_era_stress_environment"])
        # Та сама різниця років під засухою дає МЕНШЕ половини.
        self.assertLess(засуха["signed_delta_y_central_t_ha"],
                        оптимум["signed_delta_y_central_t_ha"] / 2)

    def test_g5_поза_опорою_років_відмова_а_не_екстраполяція(self):
        г = _епоха("Кукурудза на зерно", dict(
            ОБЛАСТЬ, alternative_genotype_release_year=2024))
        self.assertEqual(г["state"], СЧ.ЕПОХА_ПОЗА_ОПОРОЮ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertEqual(г["support"], [2000.0, 2018.0])

    def test_g6_один_рік_не_є_контрастом(self):
        г = _епоха("Кукурудза на зерно", dict(
            ОБЛАСТЬ, alternative_genotype_release_year=None))
        self.assertEqual(г["state"], СЧ.ЕПОХА_БЕЗ_КОХОРТ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])

    def test_g7_без_названого_середовища_схил_не_вибирається(self):
        г = _епоха("Кукурудза на зерно", dict(
            ОБЛАСТЬ, genotype_era_stress_environment=None))
        self.assertEqual(г["state"], СЧ.ЕПОХА_БЕЗ_СЕРЕДОВИЩА)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertEqual(г["environments_the_source_names"],
                         ["low_nitrogen", "managed_drought", "optimum",
                          "random_stress"])

    def test_g8_число_НЕ_є_історією_цього_господарства(self):
        для = (СЧ.генотип("Кукурудза на зерно", ОБЛАСТЬ),
               СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ))
        for г in для:
            self.assertTrue(г["is_a_declared_test_or_future_example"])
            self.assertTrue(
                г["must_not_be_counted_as_farm_historical_coverage"])
            self.assertFalse(г["counts_towards_numeric_diagnostic_coverage"])
            self.assertFalse(г["counts_towards_eligible_action_coverage"])
            self.assertFalse(г["farm_action_feasible"])
            self.assertFalse(г["valuation_eligible"])
            self.assertTrue(г["does_not_substitute_for_the_rate_component"])

    def test_g9_вісь_це_рік_а_не_назва_гібрида(self):
        г = _епоха("Кукурудза на зерно", ОБЛАСТЬ)
        self.assertEqual(г["genotype_axis"], "YEAR_OF_FIRST_TESTING")
        self.assertTrue(г["axis_is_not_hybrid_identity"])

    def test_g10_одне_значення_НЕ_вдає_смугу(self):
        г = _епоха("Кукурудза на зерно", ОБЛАСТЬ)
        self.assertEqual(г["signed_delta_y_low_t_ha"],
                         г["signed_delta_y_high_t_ha"])
        self.assertTrue(г["a_single_value_is_not_a_confidence_interval"])
        self.assertIn("стандартну помилку", г[
            "single_value_is_not_a_span_because_no_standard_error_is_"
            "published"])

    def test_g11_аудит_залишається_видимим(self):
        г = _епоха("Кукурудза на зерно", ОБЛАСТЬ)
        self.assertTrue(г["bounded_source_audit"]["audit_was_performed"])
        self.assertTrue(г["what_would_make_a_farm_facing_genotype_number_"
                          "possible"])


class ГенотипНеВигадується(unittest.TestCase):
    """4, 8 · модель відсутня · названо, і подвійного рахунку немає."""

    def test_24_генотип_відмовляє_з_названою_причиною(self):
        """Усі вісім культур тепер мають парний маршрут, тому стану «моделі
        немає взагалі» на жодній з них більше нема — і це результат, а не
        втрата перевірки. Межа, яку вона стерегла, лишається тією самою:
        на СПРАВЖНЬОМУ полі число не зʼявляється, а відмова названа.

        Стан `БЕЗ_ГЕНОТИПНОЇ` лишається чинним виходом для культури, якої
        в реєстрі немає зовсім, і це перевіряється прямо.
        """
        г = СЧ.генотип("Соя", ВОЛОГИЙ)
        self.assertEqual(г["state"], СЧ.ПАРА_ПОЗА_ОБЛАСТЮ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertTrue(г["refusal_is_not_a_zero_effect"])
        # Культура поза реєстром і далі отримує «моделі немає».
        немає = СЧ.генотип("Культура-якої-немає", ВОЛОГИЙ)
        self.assertEqual(немає["state"], СЧ.БЕЗ_ГЕНОТИПНОЇ)
        self.assertTrue(
            немає["a_genotype_passport_is_not_a_quantified_effect"])

    def test_25_норма_живе_навіть_коли_генотип_відмовив(self):
        г = СЧ.генотип("Соя", ВОЛОГИЙ)
        н = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertIsNotNone(н["signed_delta_y_central_t_ha"])

    def test_26_подвійного_рахунку_генотип_на_густоту_немає(self):
        # Складові НЕ дають двох чисел на один механізм: генотип не дає
        # числа зовсім, тому додати його до густоти неможливо.
        г = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        self.assertFalse(г["summable_with_any_other_stream"])

    def test_27_відмова_не_прикидається_нулем(self):
        г = СЧ.генотип("Соя", ВОЛОГИЙ)
        self.assertNotEqual(г["signed_delta_y_central_t_ha"], 0)
        self.assertTrue(г["null_is_never_zero"])


class СценарійНеПідміняєФакт(unittest.TestCase):
    """5, 9 · ні вигаданої історії, ні перевернутого знака."""

    def test_28_кожен_рядок_каже_що_він_не_факт(self):
        for виклик in (СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА),
                       СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)):
            self.assertTrue(виклик["is_a_labelled_scenario"])
            self.assertFalse(виклик["is_an_observed_record"])
            self.assertFalse(виклик["is_observed_history"])
            self.assertFalse(виклик["is_a_historical_proven_cause"])
            self.assertFalse(виклик["is_a_p2_booking"])
            self.assertFalse(виклик["reduces_p2_unattributed"])

    def test_29_сценарій_нічого_не_вдає_фактом(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        for ключ in ("impersonates_no_recorded_rate",
                     "impersonates_no_measured_lot_tsw",
                     "impersonates_no_genotype_trait",
                     "impersonates_no_actual_emergence",
                     "impersonates_no_season_fact",
                     "impersonates_no_accepted_y4"):
            self.assertTrue(сц[ключ], ключ)

    def test_30_походження_доказу_саме_сценарне(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["evidence_origin"], "SCENARIO_PARAMETER")
        self.assertEqual(сц["evidence_strength"], "LOW")

    def test_31_підпис_клієнта_прямо_заперечує_оцінку_записаної_норми(self):
        """F1 координатора #6119801938.

        Раніше підпис казав просто «умовний сценарій», і це дозволяло
        прочитати число як оцінку того, що господарство ЗАПИСАЛО. Тепер
        підпис заперечує це прямо.
        """
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        підпис = сц["client_label_uk"]
        self.assertIn("чутливість", підпис)
        self.assertIn("НЕ оцінка записаної норми", підпис)
        self.assertEqual(сц["channel"], "MODEL_RANGE_SENSITIVITY")
        for ключ in ("is_an_assessment_of_the_recorded_rate",
                     "is_a_historical_advantage_or_disadvantage_of_the_"
                     "sowing_decision",
                     "is_a_selected_achievable_improvement",
                     "is_a_calibrated_future_yield_forecast",
                     "is_a_proven_value_of_the_recorded_rate",
                     "counts_towards_numeric_diagnostic_coverage",
                     "counts_towards_eligible_action_coverage"):
            self.assertFalse(сц[ключ], ключ)

    def test_32_майбутнє_не_є_перевернутим_минулим(self):
        # Сценарій будується НАНОВО на кінцях смуги джерела, а не як
        # мінус історичного читання. Перевіряється прямо: знак залежить
        # від форми кривої, а не від знака якогось минулого числа.
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertGreater(кук["signed_delta_y_central_t_ha"], 0)
        self.assertTrue(
            кук["the_span_is_a_sensitivity_not_a_credible_interval"])
        сон = СЧ.норма("Соняшник", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIsNone(сон["signed_delta_y_central_t_ha"])

    def test_32a_сценарій_СТРУКТУРНО_не_бачить_історичного_числа(self):
        """Найсильніший доказ тут не порівняння, а підпис функції.

        Якщо шар не має ДОСТУПУ до історичного читання, він не може
        бути його дзеркалом — ні зараз, ні після випадкової правки.
        """
        import inspect
        параметри = list(inspect.signature(СЧ.норма).parameters)
        self.assertEqual(параметри, ["культура", "контекст", "знак",
                                     "ворота", "запис_норми"])
        # `знак` несе ВИМІРЯНИЙ урожай як масштаб, і більше нічого
        # історичного з нього не читається.
        джерело = inspect.getsource(СЧ.норма)
        for заборонене in ("historical", "signed_delta_y_t_ha",
                           "shortfall", "y4"):
            self.assertNotIn(заборонене, джерело.lower(), заборонене)

    def test_32c_записана_норма_НЕ_входить_в_арифметику(self):
        """Запис норми тепер передається — але лише щоб НАЗВАТИ стан.

        Якби він потрапив у число, чутливість перестала б бути
        чутливістю смуги й почала б прикидатися оцінкою записаного.
        """
        без = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА, None)
        з_нормою = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                            {"value": 75000.0})
        інша = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                        {"value": 42000.0})
        for поле in ("signed_delta_y_central_t_ha", "signed_delta_y_low_t_ha",
                     "signed_delta_y_high_t_ha", "scenario_from_rate",
                     "scenario_to_rate", "relative_central"):
            self.assertEqual(без[поле], з_нормою[поле], поле)
            self.assertEqual(без[поле], інша[поле], поле)
        # Але СТАН мусить відрізнятися — інакше читач не побачить, що
        # норми немає.
        self.assertEqual(без["recorded_rate_state"], СЧ.НОРМИ_НЕ_ЗАПИСАНО)
        self.assertEqual(з_нормою["recorded_rate_state"],
                         "RECORDED_RATE_PRESENT")

    def test_32b_масштаб_бере_лише_виміряний_урожай(self):
        import inspect
        джерело = inspect.getsource(СЧ.норма)
        self.assertIn("actual_yield_t_ha", джерело)

    def test_33_розкид_не_є_довірчим_інтервалом(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["a_sensitivity_span_is_not_a_confidence_interval"])
        низ = сц["signed_delta_y_low_t_ha"]
        верх = сц["signed_delta_y_high_t_ha"]
        self.assertLessEqual(низ, сц["signed_delta_y_central_t_ha"])
        self.assertLessEqual(сц["signed_delta_y_central_t_ha"], верх)


class СинтетикаНеПокриття(unittest.TestCase):
    """12 · оракул §12.1 не стає доказом НІ ЗА ЯКИХ умов."""

    def test_34_продуктовий_завантажувач_відмовляє_синтетиці(self):
        запис = {"model_id": "oracle", "role": "SYNTHETIC_TEST_ONLY",
                 "shape": "QUADRATIC_IN_SCALED_RATE",
                 "support": {"low": 0, "high": 1e9},
                 "parameter_set": {"a": 1}}
        прийняті, відхилені = КТ.завантажити([запис], у_продукті=True)
        self.assertEqual(прийняті, [])
        self.assertEqual(відхилені[0]["state"], КТ.СИНТЕТИКА_В_ПРОДУКТІ)
        self.assertTrue(відхилені[0]["schema_completeness_does_not_matter"])

    def test_35_у_реєстрі_сценарію_синтетики_немає(self):
        # Сценарій бере моделі з того самого версійованого реєстру, і
        # жодна з них не має права бути синтетичною.
        for культура in ("Кукурудза на зерно", "Соняшник", "Соя", "Гречка"):
            група = Н.група_культури(культура)
            for м in Н.експертні_моделі(група, Н.ГУСТОТА) or ():
                self.assertNotEqual(м.get("role"), "SYNTHETIC_TEST_ONLY")
                self.assertEqual(м.get("role"), "EXPERT_RESPONSE_MODEL")


class ПровенансВидимий(unittest.TestCase):
    """Кожне число показує, З ЧОГО воно."""

    def test_36_модель_названа_разом_із_версією(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["model_id"], "xm.maize.rate_response.v1")
        self.assertTrue(сц["model_version"])
        self.assertTrue(сц["primary_source_read"])

    def test_37_джерело_має_doi_або_назву(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        дж = сц["source"]
        self.assertTrue(дж.get("doi") or дж.get("title"))

    def test_38_прочитані_умови_видимі_у_кожній_відповіді(self):
        for контекст in (ВОЛОГИЙ, СУХИЙ, {}):
            сц = СЧ.норма("Кукурудза на зерно", контекст, ЗНАК, ВОРОТА)
            self.assertIn("conditions_read", сц)

    def test_39_експертні_параметри_видимі_там_де_число_є(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["expert_parameters"])
        види = {п.get("kind") for п in сц["expert_parameters"]}
        self.assertTrue(види)

    def test_40_версія_шару_в_кожній_відповіді(self):
        for виклик in (СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА),
                       СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ),
                       СЧ.норма("Кукурудза на зерно", СУХИЙ, ЗНАК, ВОРОТА)):
            self.assertEqual(виклик["scenario_layer_version"], СЧ.ВЕРСІЯ)


class ТриПитанняНеОдне(unittest.TestCase):
    """F2 координатора #6119801938 · суперечність застосовності закрита."""

    def test_46_застосовність_клієнта_це_здійсненність_а_не_арифметика(self):
        пш = СЧ.норма("Горох", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        # Модель порахувалась...
        self.assertTrue(пш["model_is_evaluable"])
        self.assertIsNotNone(пш["signed_delta_y_central_t_ha"])
        # ...але діяти за цим базисом господарство не може, і саме це
        # бачить клієнт у слові «застосовність».
        self.assertFalse(пш["farm_action_feasible"])
        self.assertFalse(пш["applicable"])
        self.assertIn("не застосовний до записаної практики цього поля",
                      пш["client_applicability_uk"])

    def test_47_сумісний_базис_записаної_норми_лишається_здійсненним(self):
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                       запис_норми={"value": 75,
                                     "unit_class": Н.ТИС_НАСІНИН_ГА})
        self.assertTrue(кук["farm_action_feasible"])
        self.assertTrue(кук["applicable"])
        self.assertIn("сумісний", кук["client_applicability_uk"])

    def test_48_applicable_НІКОЛИ_не_розходиться_зі_здійсненністю(self):
        # Саме це розходження й було дефектом: `applicable: True` поруч
        # із `is_actionable_by_this_farm_as_recorded: false`.
        for культура in ("Кукурудза на зерно", "Пшениця озима", "Соя",
                         "Гречка", "Жито озиме", "Горох", "Соняшник",
                         "Ріпак озимий"):
            сц = СЧ.норма(культура, ВОЛОГИЙ, ЗНАК, ВОРОТА)
            if сц["state"] != СЧ.ОЦІНЕНО:
                continue
            self.assertEqual(сц["applicable"], сц["farm_action_feasible"],
                             культура)
            self.assertEqual(сц["is_actionable_by_this_farm_as_recorded"],
                             сц["farm_action_feasible"], культура)

    def test_49_джерельна_застосовність_окремо_від_обох(self):
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        пш = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(
            кук["source_applicability"],
            "STRATUM_MATCHED_BY_ITS_OWN_DECLARED_CONDITION")
        self.assertEqual(
            пш["source_applicability"],
            "STRATUM_DECLARES_NO_CONDITION_SO_IT_ACCEPTS_EVERY_FIELD")


class ЯкіВиміриРухаютьОцінку(unittest.TestCase):
    """F3 · сім із восьми страт предиката не мають, і це сказано."""

    def test_50_безумовні_криві_не_стають_польовими(self):
        без_предиката = []
        for культура in ("Пшениця озима", "Соя",
                         "Жито озиме", "Горох"):
            сц = СЧ.норма(культура, ВОЛОГИЙ, ЗНАК, ВОРОТА)
            self.assertEqual(сц["operative_dimensions"], [], культура)
            self.assertTrue(
                сц["the_same_relative_curve_applies_to_every_field_of_this_crop"],
                культура)
            self.assertEqual(сц["what_differs_between_fields_of_this_crop"],
                             "лише виміряний урожай як множник", культура)
            без_предиката.append(культура)
        self.assertEqual(len(без_предиката), 4)
        self.assertEqual(
            СЧ.норма("Соняшник", ВОЛОГИЙ, ЗНАК, ВОРОТА)["state"],
            СЧ.КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА)

    def test_51a_ріпак_має_дієву_умову_названу_його_джерелом(self):
        """Головний результат цієї фази для ріпаку.

        Його страта більше не приймає будь-яке поле: вона підбирається
        ВІДНОСНИМИ ВЕСНЯНИМИ ОПАДАМИ, за якими саме Roques & Berry 2016
        розділяють свої вісім майданчик-років.
        """
        сц = СЧ.норма("Ріпак озимий", ВОЛОГИЙ_РІПАК, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertEqual(сц["operative_dimensions"],
                         ["rape_spring_relative_rain"])
        self.assertFalse(
            сц["the_same_relative_curve_applies_to_every_field_of_this_crop"])

    def test_51b_та_сама_норма_дає_ПРОТИЛЕЖНІ_знаки_за_весною(self):
        """Той самий рядок, той самий Y0 — і протилежний знак.

        Це і є те, чого бракувало: умова, яка справді рухає відповідь, а
        не текст поруч із незмінною цифрою.
        """
        волого = СЧ.норма("Ріпак озимий", ВОЛОГИЙ_РІПАК, ЗНАК, ВОРОТА)
        сухо = СЧ.норма("Ріпак озимий", СУХИЙ_РІПАК, ЗНАК, ВОРОТА)
        self.assertEqual(волого["state"], СЧ.ОЦІНЕНО)
        self.assertEqual(сухо["state"], СЧ.ОЦІНЕНО)
        self.assertNotEqual(волого["stratum_id"], сухо["stratum_id"])
        # Крайні ВИПРОБУВАНІ плечі в обох стратах ті самі (10 і 160
        # насінин/м²), тому смуга однакова. Різниться ФОРМА між ними —
        # і саме через неї знак протилежний. Це і є дієва умова.
        self.assertEqual(
            (волого["scenario_from_rate"], волого["scenario_to_rate"]),
            (сухо["scenario_from_rate"], сухо["scenario_to_rate"]))
        self.assertLess(волого["signed_delta_y_central_t_ha"], 0.0)
        self.assertGreater(сухо["signed_delta_y_central_t_ha"], 0.0)
        self.assertEqual(волого["direction"], "ALTERNATIVE_WOULD_GIVE_LESS")
        self.assertEqual(сухо["direction"], "ALTERNATIVE_WOULD_GIVE_MORE")

    def test_51_кукурудза_теж_має_дієву_умову(self):
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(кук["operative_dimensions"],
                         ["growing_season_precipitation_mm"])
        self.assertFalse(
            кук["the_same_relative_curve_applies_to_every_field_of_this_crop"])

    def test_52_прочитані_але_недієві_виміри_перелічені(self):
        для = СЧ.норма("Горох", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIn("growing_season_precipitation_mm",
                      для["read_but_not_operative_dimensions"])

    def test_53_інший_урожай_сам_не_робить_відгук_польовим(self):
        for культура in ("Пшениця озима", "Соя"):
            сц = СЧ.норма(культура, ВОЛОГИЙ, ЗНАК, ВОРОТА)
            self.assertTrue(
                сц["a_different_y0_alone_does_not_make_this_field_specific"],
                культура)


class ГлибинаДжерелаВидима(unittest.TestCase):
    """Прочитане джерело й переказ НЕ зрівнюються — і це видно у відповіді."""

    def test_43_прочитана_таблиця_не_знімає_конфлікт_переносу(self):
        # 15.10: прочитано методи й усі 16 середніх Table 2.
        # Повніше джерело не дозволяє перенос на будь-який гібрид.
        сц = СЧ.норма("Соняшник", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(сц["state"], СЧ.КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА)
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])
        self.assertIn("primary_source_read", сц)
        self.assertIs(сц["primary_source_read"], True)

    def test_44_прочитане_джерело_позначене_прочитаним(self):
        """Рівень прочитання може бути РЯДКОМ, і це точніше за `True`.

        «Прочитано» і «прочитано що саме» — різні твердження. Ріпак
        тепер несе `ABSTRACT_FULL_PLUS_TRANSCRIBED_TABLE_4`, тобто
        більше інформації, ніж голе `True`. Забороненим лишається
        протилежне: `False` або відсутність там, де джерело заявлене
        прочитаним.
        """
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIs(сц["primary_source_read"], True)
        пшениця = СЧ.норма("Пшениця озима", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIn("TABLE_1", пшениця["primary_source_read"])
        ріпак = СЧ.норма("Ріпак озимий", ВОЛОГИЙ_РІПАК, ЗНАК, ВОРОТА)
        рівень = ріпак["primary_source_read"]
        self.assertNotIn(рівень, (False, None))
        self.assertIn("TABLE_4", рівень)

    def test_45_глибина_джерела_не_підмінює_силу_доказу(self):
        # Обидві групи лишаються LOW: прочитане джерело НЕ підвищує
        # оголошену силу експертної моделі.
        for культура in ("Кукурудза на зерно", "Соняшник"):
            сц = СЧ.норма(культура, ВОЛОГИЙ, ЗНАК, ВОРОТА)
            self.assertEqual(сц["evidence_strength"], "LOW", культура)


class ДевятьПеревірокКоординатора(unittest.TestCase):
    """P4 · пункти 2 і 4 списку #6119801938, яких ще не було."""

    # ── П.2 · поле БЕЗ записаної норми ────────────────────────────────
    def test_68_без_норми_чутливість_є_а_атрибуції_практики_немає(self):
        сц = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА, None)
        # Чутливість може бути...
        self.assertEqual(сц["state"], СЧ.ОЦІНЕНО)
        self.assertIsNotNone(сц["signed_delta_y_central_t_ha"])
        # ...але записаної практики тут немає, і приписати їй нічого.
        self.assertEqual(сц["recorded_rate_state"], СЧ.НОРМИ_НЕ_ЗАПИСАНО)
        self.assertFalse(сц["is_an_assessment_of_the_recorded_rate"])
        self.assertFalse(сц["is_a_proven_value_of_the_recorded_rate"])
        self.assertFalse(сц["counts_towards_numeric_diagnostic_coverage"])
        self.assertFalse(сц["is_a_p2_booking"])
        self.assertFalse(сц["reduces_p2_unattributed"])

    def test_69_наявність_норми_не_перетворює_чутливість_в_атрибуцію(self):
        з_нормою = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА,
                            {"value": 75000.0})
        self.assertEqual(з_нормою["recorded_rate_state"],
                         "RECORDED_RATE_PRESENT")
        # Навіть із записаною нормою цей КАНАЛ оцінкою не стає.
        self.assertFalse(з_нормою["is_an_assessment_of_the_recorded_rate"])
        self.assertFalse(
            з_нормою["counts_towards_eligible_action_coverage"])

    # ── П.4 · ті самі норма й Y0, різні ҐРУНТ і ФАЗА ──────────────────
    def test_70_для_семи_культур_ґрунт_оцінки_НЕ_рухає_і_це_сказано(self):
        """Головне тут — не те, що число однакове, а те, що це ВИДНО.

        Підміняти відсутню чутливість вигаданою не можна, але й
        промовчати про неї не можна: читач мусить бачити, що ґрунт
        прочитано й що він на число не впливає.
        """
        бідний = {"seasonal_climate": {"precipitation_mm": 420.0},
                  "soil_context": {"CEC_cmol_kg": 6.0,
                                   "organic_matter": 1.1, "pH": 5.2}}
        багатий = {"seasonal_climate": {"precipitation_mm": 420.0},
                   "soil_context": {"CEC_cmol_kg": 28.0,
                                    "organic_matter": 4.6, "pH": 6.8}}
        for культура in ("Пшениця озима", "Соя"):
            a = СЧ.норма(культура, бідний, ЗНАК, ВОРОТА)
            b = СЧ.норма(культура, багатий, ЗНАК, ВОРОТА)
            self.assertEqual(a["signed_delta_y_central_t_ha"],
                             b["signed_delta_y_central_t_ha"], культура)
            # І саме це мусить бути оголошено, а не замовчано.
            self.assertEqual(a["operative_dimensions"], [], культура)
            self.assertIn("cation_exchange_capacity",
                          a["read_but_not_operative_dimensions"], культура)
            self.assertTrue(
                a["a_different_y0_alone_does_not_make_this_field_specific"],
                культура)
        сон = СЧ.норма("Соняшник", бідний, ЗНАК, ВОРОТА)
        self.assertEqual(сон["state"], СЧ.КОНФЛІКТ_НАПРЯМУ_ДЖЕРЕЛА)
        self.assertIsNone(сон["signed_delta_y_central_t_ha"])

    def test_71_для_кукурудзи_погода_оцінку_таки_рухає(self):
        a = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        b = СЧ.норма("Кукурудза на зерно", СУХИЙ, ЗНАК, ВОРОТА)
        self.assertEqual(a["state"], СЧ.ОЦІНЕНО)
        self.assertNotEqual(b["state"], СЧ.ОЦІНЕНО)
        self.assertIn("growing_season_precipitation_mm",
                      a["operative_dimensions"])

    def test_72_ґрунт_не_рухає_навіть_кукурудзу_і_це_теж_сказано(self):
        # Чесність в обидва боки: у кукурудзи дієва умова — ОПАДИ, а не
        # ґрунт, тому ЄКО й там лишається лише прочитаним.
        бідний = {"seasonal_climate": {"precipitation_mm": 420.0},
                  "soil_context": {"CEC_cmol_kg": 6.0}}
        багатий = {"seasonal_climate": {"precipitation_mm": 420.0},
                   "soil_context": {"CEC_cmol_kg": 28.0}}
        a = СЧ.норма("Кукурудза на зерно", бідний, ЗНАК, ВОРОТА)
        b = СЧ.норма("Кукурудза на зерно", багатий, ЗНАК, ВОРОТА)
        self.assertEqual(a["signed_delta_y_central_t_ha"],
                         b["signed_delta_y_central_t_ha"])
        self.assertNotIn("cation_exchange_capacity", a["operative_dimensions"])
        self.assertIn("cation_exchange_capacity",
                      a["read_but_not_operative_dimensions"])


class АудитГенотипуПроведено(unittest.TestCase):
    """P2 координатора #6119801938 · відмова мусить мати ДЖЕРЕЛО."""

    def test_62_відмова_несе_проведений_аудит(self):
        г = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)
        а = г["bounded_source_audit"]
        self.assertTrue(а["audit_was_performed"])
        self.assertTrue(а["no_private_identifier_was_sent_to_any_open_search"])
        self.assertTrue(а["the_genotype_child_is_not_numerically_complete"])

    def test_63_аудит_називає_що_література_таки_встановлює(self):
        а = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)["bounded_source_audit"]
        текст = " ".join(а["what_the_literature_does_establish"])
        # Генотип важить багато — це мусить бути сказано, а не змовчано.
        self.assertIn("40,4", текст)
        self.assertIn("0,1299", текст)

    def test_64_аудит_називає_чому_числа_все_одно_немає(self):
        а = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)["bounded_source_audit"]
        self.assertGreaterEqual(len(а["why_that_is_not_enough_for_a_number"]),
                                3)
        текст = " ".join(а["why_that_is_not_enough_for_a_number"])
        self.assertIn("перевернути висновок", текст)

    def test_65_названо_НАЙМЕНШЕ_рішення_власника(self):
        а = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)["bounded_source_audit"]
        рішення = а["smallest_owner_decision_that_would_unlock_a_number"]
        # Воно мусить бути дією самого господарства, без сторонніх джерел.
        self.assertIn("два різні генотипи", рішення)
        self.assertIn("стороннього джерела", рішення)

    def test_66_джерело_аудиту_справді_лежить_у_реєстрі(self):
        import json
        import pathlib as _p
        а = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)["bounded_source_audit"]
        шлях = (_p.Path(__file__).resolve().parents[1] / "app" / "core"
                / "напрями" / "params"
                / "global_crop_response_evidence_v1.json")
        дані = json.loads(шлях.read_text(encoding="utf-8"))
        знайдено = [з for з in дані["records"]
                    if з.get("evidence_id") == а["primary_evidence_id"]]
        self.assertEqual(len(знайдено), 1)
        з = знайдено[0]
        # Воно CONTEXT_ONLY — і НЕ має права стати виконуваним.
        self.assertEqual(з["role"], "CONTEXT_ONLY")
        self.assertEqual(з["effect"]["fao_index_vs_grain_yield_r"], 0.1299)
        self.assertFalse(з["effect"]["is_a_transferable_number"])
        self.assertEqual(з["verified"]["primary_source_read"], "ABSTRACT_ONLY")
        self.assertEqual(з["source"]["doi"], "10.31210/spi2024.27.04.11")

    def test_67_контекстний_запис_НЕ_стає_виконуваним(self):
        """Найтонша пастка: випадково відчинити число записом CONTEXT_ONLY.

        Виконувана генотипна модель тепер Є — рівно одна, і вона сама
        оголошує область, якої це господарство не має. Усі інші
        генотипні записи лишаються CONTEXT_ONLY, і завантажувач продукту
        їх не бере.
        """
        група = Н.група_культури("Кукурудза на зерно")
        усі = [з for з in (Н.реєстр().get("records") or ())
               if з.get("subtype") == "GENOTYPE"
               and з.get("crop_group") == група]
        self.assertGreater(len(усі), 1)
        виконувані = sorted(з.get("evidence_id") for з in усі
                            if з.get("role") == "EXPERT_RESPONSE_MODEL")
        # ДВА виконуваних маршрути, і це два РІЗНІ генотипні питання:
        # заміна названих гібридів і тренд селекційної програми.
        self.assertEqual(виконувані, ["xm.maize.genotype_era.v1",
                                      "xm.maize.genotype_pair.v1"])
        for з in усі:
            if з.get("evidence_id") in виконувані:
                continue
            self.assertEqual(з.get("role"), "CONTEXT_ONLY",
                             з.get("evidence_id"))
            self.assertIsNone(з.get("expert_model"))
        # І на СПРАВЖНЬОМУ контексті поля число не зʼявляється.
        г = СЧ.генотип("Кукурудза на зерно", ВОЛОГИЙ)
        # Головна відповідь — парний маршрут, і він теж поза областю.
        self.assertEqual(г["state"], СЧ.ПАРА_ПОЗА_ОБЛАСТЮ)
        self.assertIsNone(г["signed_delta_y_central_t_ha"])
        # Епохальне читання поруч, і воно теж не дало числа.
        self.assertEqual(_епоха("Кукурудза на зерно", ВОЛОГИЙ)["state"],
                         СЧ.ЕПОХА_ПОЗА_ОБЛАСТЮ)


class НульНакладенийМоделлю(unittest.TestCase):
    """F4 · нуль гречки — за побудовою, а не виявлений."""

    def test_54_накладений_нуль_гречки_ЗНИК_і_це_результат(self):
        """Дефект F4 закритий заміною, а не позначкою.

        Раніше гречка мала симетричні припущені параметри довкола
        середини двох плечей, через що контраст виходив нульовим ЗА
        ПОБУДОВОЮ. Тепер її крива йде через п'ять справжніх плечей
        Berdin з українського Лісостепу, і внутрішній оптимум у неї
        СПОСТЕРЕЖЕНИЙ.
        """
        гр = СЧ.норма("Гречка", ВУЗЬКЕ_МІЖРЯДДЯ, ЗНАК, ВОРОТА)
        self.assertEqual(гр["state"], СЧ.ОЦІНЕНО)
        self.assertNotEqual(гр["signed_delta_y_central_t_ha"], 0.0)
        self.assertFalse(гр["zero_is_imposed_by_the_assumed_symmetry"])
        # Машинерія позначки лишається дієвою на випадок повернення
        # накладеного нуля деінде.
        self.assertIn("zero_is_imposed_by_the_assumed_symmetry", гр)

    def test_54b_гречка_має_дієвий_вимір_міжряддя(self):
        вузько = СЧ.норма("Гречка", ВУЗЬКЕ_МІЖРЯДДЯ, ЗНАК, ВОРОТА)
        широко = СЧ.норма("Гречка", ШИРОКЕ_МІЖРЯДДЯ, ЗНАК, ВОРОТА)
        self.assertEqual(вузько["operative_dimensions"], ["row_spacing_cm"])
        self.assertNotEqual(вузько["stratum_id"], широко["stratum_id"])
        self.assertFalse(
            вузько["the_same_relative_curve_applies_to_every_field_of_"
                   "this_crop"])

    def test_55_ненульове_число_накладеним_нулем_не_зветься(self):
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertNotEqual(кук["signed_delta_y_central_t_ha"], 0.0)
        self.assertFalse(кук["zero_is_imposed_by_the_assumed_symmetry"])

    def test_56_кукурудза_не_вся_на_припущеннях(self):
        # Її дефіцит має клас SOURCE_ANCHORED_SPAN, тому прапорець
        # «усе — припущення» мусить бути хибним. Інакше він нічого не
        # розрізняв би.
        кук = СЧ.норма("Кукурудза на зерно", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertFalse(кук["shape_parameters_are_all_expert_assumptions"])
        види = {п.get("kind") for п in кук["expert_parameters"]}
        self.assertIn("SOURCE_ANCHORED_SPAN_EXPERT_DISTRIBUTION", види)


class ЦитатиЗвіренізCrossref(unittest.TestCase):
    """F4 · цитати мусять збігатися з опублікованими."""

    @staticmethod
    def _запис(ід):
        import json
        import pathlib as _p
        шлях = (_p.Path(__file__).resolve().parents[1] / "app" / "core"
                / "напрями" / "params"
                / "global_crop_response_evidence_v1.json")
        дані = json.loads(шлях.read_text(encoding="utf-8"))
        for з in дані["records"]:
            if з.get("evidence_id") == ід:
                return з
        raise AssertionError("немає запису " + ід)

    def test_57_гречка_стоїть_на_українському_досліді(self):
        """Джерело гречки замінене на дослід ТІЄЇ САМОЇ агрозони.

        Virili 2024 (Італія) лишався б переносом через континент; Berdin
        — північно-східний Лісостеп України, чорнозем, два сорти, п'ять
        норм, два міжряддя, середні за чотири роки. Для цього
        господарства це ближче на порядок.
        """
        дж = self._запис("xm.buckwheat.rate_response.v1")["source"]
        self.assertIn("Бердін", дж["authors"])
        self.assertIn("Лісостеп", дж["design"])
        self.assertIn("чорнозем", дж["design"])
        self.assertIsNone(дж["doi"])
        self.assertIn("DOI", дж["doi_absent_because"])

    def test_58_суперечливі_знаки_джерел_гороху_ВИДИМІ(self):
        """Приймання §5 · суперечність не згладжена й не усереднена.

        Mills 2024 показує ЗРОСТАННЯ на всіх чотирьох сортах; заголовок
        Carr 2024 каже, що норму можна знизити без втрати. Узяті плеча
        Mills, бо саме вони транскрибовані числами, а розбіжність стоїть
        видимою разом із тим, що її закрило б.
        """
        м = self._запис("xm.field_pea.rate_response.v1")["expert_model"]
        с = м["contradictory_source_signs_are_visible"]
        self.assertTrue(с["they_disagree"])
        self.assertIn("Mills", с["this_model"])
        self.assertIn("Carr", с["the_other_source"])
        self.assertIn("НЕ згладжена", с["how_it_is_handled"])
        self.assertTrue(с["what_would_resolve_it"])

    def test_59_соняшник_має_справжню_назву_про_гібриди(self):
        дж = self._запис("xm.sunflower.rate_response.v1")["source"]
        self.assertIn("гібридів соняшнику", дж["title"])
        self.assertNotIn("nitrogen", дж["title"].lower())

    def test_60_жито_не_прикидається_підтвердженою_цитатою(self):
        """Намір збережений: непідтверджене не вдає підтвердженого.

        Автори тепер є — з атрибуції методичного пакета. Але Crossref
        цю публікацію не розвʼязує, DOI немає зовсім, і обидва факти
        мусять стояти в записі поряд із авторами, інакше цитата
        виглядала б перевіреною.
        """
        дж = self._запис("xm.winter_rye.rate_response.v1")["source"]
        self.assertIsNone(дж["doi"])
        self.assertIn("не має", дж["doi_absent_because"])
        self.assertIn("dergipark", дж["identifier"])
        cr = дж["crossref_verified"]
        self.assertEqual(cr["state"], "NOT_RESOLVABLE_FROM_THIS_ENVIRONMENT")
        self.assertIn("НЕ підтверджені", cr["authors_come_from"])

    def test_61_кукурудза_має_виправлений_ініціал(self):
        дж = self._запис("xm.maize.rate_response.v1")["source"]
        self.assertIn("Dhillon G.", дж["authors"])
        self.assertNotIn("Dhillon J.", дж["authors"])


class КультураБезМоделі(unittest.TestCase):
    """Невідома культура · названа відмова, не виняток."""

    def test_41_невідома_культура_не_падає_а_відмовляє(self):
        сц = СЧ.норма("Амарант", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertIn(сц["state"], (СЧ.БЕЗ_МОДЕЛІ, Н.СТРАТУ_НЕ_ВИЗНАЧЕНО))
        self.assertIsNone(сц["signed_delta_y_central_t_ha"])
        self.assertTrue(сц["why"])

    def test_42_відмова_теж_підписана_сценарієм(self):
        сц = СЧ.норма("Амарант", ВОЛОГИЙ, ЗНАК, ВОРОТА)
        self.assertTrue(сц["is_a_labelled_scenario"])
        self.assertFalse(сц["is_a_p2_booking"])




class НезалежнаАрифметикаРіпаку(unittest.TestCase):
    """Приймання §6 · приклад рахується НЕЗАЛЕЖНО від продукту.

    Нижче відтворюється відносний відгук ріпаку просто з плечей, які
    лежать у реєстрі, без жодного звернення до `наука.відносний_урожай`
    чи `експертний_відгук`. Якщо продуктовий шлях розійдеться з цією
    арифметикою далі ніж на 1e-9, це означає, що одне з двох зламалось.
    """

    ДОПУСК = 1e-9

    @staticmethod
    def _страти():
        import json
        import pathlib as _p
        шлях = (_p.Path(__file__).resolve().parents[1] / "app" / "core"
                / "напрями" / "params"
                / "global_crop_response_evidence_v1.json")
        дані = json.loads(шлях.read_text(encoding="utf-8"))
        for з in дані["records"]:
            if з.get("evidence_id") == "xm.winter_oilseed_rape.rate_response.v1":
                return {с["stratum_id"]: с
                        for с in з["expert_model"]["strata"]}
        raise AssertionError("немає запису ріпаку")

    @staticmethod
    def _незалежно(точки, норма):
        """Кусково-лінійно по плечах · власна реалізація цього тесту."""
        пари = sorted((float(r), float(v)) for r, v in точки)
        if норма <= пари[0][0]:
            return пари[0][1]
        if норма >= пари[-1][0]:
            return пари[-1][1]
        for (x1, y1), (x2, y2) in zip(пари, пари[1:]):
            if x1 <= норма <= x2:
                return y1 + (y2 - y1) * (норма - x1) / (x2 - x1)
        raise AssertionError("норма поза плечами")

    def test_78_крива_продукту_збігається_з_незалежною(self):
        страти = self._страти()
        for сід, с in страти.items():
            точки = с["response_points"]
            for норма in (100000, 250000, 400000, 639000, 800000,
                          1200000, 1600000):
                своє = self._незалежно(точки, норма)
                продукт = Н.відносний_урожай(
                    dict(с, support_low=100000, support_high=1600000), норма)
                self.assertAlmostEqual(своє, продукт, delta=self.ДОПУСК,
                                       msg="%s @ %d" % (сід, норма))

    def test_79_крива_проходить_РІВНО_через_плечі_джерела(self):
        for сід, с in self._страти().items():
            for норма, відносне in с["response_points"]:
                продукт = Н.відносний_урожай(
                    dict(с, support_low=100000, support_high=1600000), норма)
                self.assertAlmostEqual(float(відносне), продукт,
                                       delta=self.ДОПУСК,
                                       msg="%s @ %s" % (сід, норма))

    # Продукт САМ округляє відносні величини до шести знаків
    # (`round(центральний, 6)`), тому допуск цього порівняння задає його
    # власне оголошене округлення, а не бажання зійтися. Для самої
    # кривої, яка не округляється, лишається 1e-9 у тестах 78 і 79.
    ДОПУСК_ВІДНОСНОГО = 1e-6

    def test_80_знаковий_відгук_збігається_з_незалежним(self):
        """`ΔY/Y = f(альт)/f(записана) − 1` · перерахунок з нуля.

        Виміряне розходження на шести випадках: від 5,6e-17 до 5,0e-7,
        тобто рівно межа округлення продукту. Логічної розбіжності
        немає, і саме це тут закріплено.
        """
        гр = Н.група_культури("Ріпак озимий")
        запис = Н.експертні_моделі(гр, Н.ГУСТОТА)[0]
        страти = self._страти()
        випадки = [
            ({"rape_spring_relative_rain": 0.10}, "spring_rain_deficit"),
            ({"rape_spring_relative_rain": 0.90}, "spring_rain_adequate"),
        ]
        for умови, сід in випадки:
            с = страти[сід]
            for записана, альтернатива in ((639000, 400000),
                                           (400000, 800000),
                                           (1200000, 400000)):
                в = Н.експертний_відгук(запис, умови, записана,
                                        альтернатива, "SOWN_SEEDS_PER_HA")
                self.assertEqual(в["state"], "EXPERT_RESPONSE_ESTIMATED")
                self.assertEqual(в["stratum_id"], сід)
                своє = (self._незалежно(с["response_points"], альтернатива)
                        / self._незалежно(с["response_points"], записана)
                        - 1.0)
                self.assertAlmostEqual(своє, в["relative"],
                                       delta=self.ДОПУСК_ВІДНОСНОГО,
                                       msg="%s %d→%d" % (сід, записана,
                                                         альтернатива))

    def test_81_опора_не_екстраполюється_назовні(self):
        гр = Н.група_культури("Ріпак озимий")
        запис = Н.експертні_моделі(гр, Н.ГУСТОТА)[0]
        умови = {"rape_spring_relative_rain": 0.10}
        for поза in (50000, 2000000):
            в = Н.експертний_відгук(запис, умови, поза, 400000,
                                    "SOWN_SEEDS_PER_HA")
            self.assertEqual(в["state"], Н.ПОЗА_ОПОРОЮ_МОДЕЛІ, поза)
            self.assertIsNone(в["relative"])

    def test_82_параметри_похідні_з_плечей_а_не_вписані(self):
        """Кожне плече мусить мати свій спостережений розкид.

        Це й відрізняє похідний параметр від вписаного: за ним стоїть
        названа кількість плечей джерела.
        """
        for сід, с in self._страти().items():
            розкид = {р["rate_seeds_per_ha"]: р
                      for р in с["observed_spread_by_arm"]}
            self.assertEqual(sorted(розкид),
                             sorted(р for р, _ in с["response_points"]), сід)
            for норма, відносне in с["response_points"]:
                р = розкид[норма]
                self.assertGreaterEqual(р["arms"], 3, "%s @ %s" % (сід, норма))
                self.assertAlmostEqual(float(р["median"]), float(відносне),
                                       delta=self.ДОПУСК)
                self.assertLessEqual(р["observed_min"], р["median"])
                self.assertLessEqual(р["median"], р["observed_max"])


if __name__ == "__main__":
    unittest.main(verbosity=1)
