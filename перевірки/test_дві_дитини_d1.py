# -*- coding: utf-8 -*-
"""Дві дитини D1, паспорт генотипу й ОДИН спільний контекст · P4, A18.

Що стережуть ці перевірки:

· ПАСПОРТ ГЕНОТИПУ Є РОЗРАХУНКОМ, А НЕ ЗАГОЛОВКОМ. Ідентичність
  відокремлена від рядка накладної; джерельна характеристика входить у
  ворота лише коли первинне джерело прочитане; відсутній паспорт НЕ
  робить гібрид помилковим;
· ПАСПОРТ НЕ ВИНОСИТЬ ПРИСУДУ ПРО НОРМУ. Двох довідок на одне число не
  виникає: норму судить книга у своїй дитині;
· A18 · ОДНА АДРЕСА КОНТЕКСТУ. «Сівба» бачить ТОЙ САМИЙ ключ, що й D1;
  адаптер ПОСИЛАЄТЬСЯ, а не копіює й не перераховує — і саме тому знак
  урожаю цілі не рахується двічі;
· ДРУГОЇ ГРИВНІ НЕМА. Адаптер не бронює гривню норми вдруге й не
  оголошує пелюстку «Сівба» прийнятою;
· СИГНАЛ НЕСЕ ГОТОВНІСТЬ ПЛАНУВАННЯ: `NOT_YET_SELECTED` і
  `NOT_EXECUTABLE_PRESCRIPTION` стоять у кожному кандидаті дії.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import генотип as ГТ        # noqa: E402
from app.core.напрями import оцінювачі as О       # noqa: E402
from app.core.напрями import часові_читання as ЧЧ  # noqa: E402

ЦІЛЬ = {"field": "F-001", "crop": "Кукурудза на зерно", "season": 2024}


class ПаспортГенотипу(unittest.TestCase):

    def test_ідентичність_відокремлена_від_рядка_накладної(self):
        п = О._паспорт_генотипу(
            ЦІЛЬ, "насіння кукурудзи ЛГ30273 Форс Зеа Україна", "LOAM")
        self.assertEqual(п["recorded_text"],
                         "насіння кукурудзи ЛГ30273 Форс Зеа Україна")
        self.assertEqual(п["identity"]["name"], "ЛГ30273")
        self.assertEqual(п["identity"]["state"], ГТ.ОДНА)

    def test_прочитане_джерело_дає_ворота(self):
        п = О._паспорт_генотипу(
            ЦІЛЬ, "насіння кукурудзи ЛГ30273 Форс Зеа Україна", "LOAM")
        self.assertEqual(п["state"], "SOURCED_CHARACTERISTICS_AVAILABLE")
        self.assertEqual(п["characteristics"]["fao"], 260)
        self.assertTrue(п["characteristics"]["fao_is_usable_as_a_gate"])

    def test_непрочитане_джерело_воротами_не_стає(self):
        п = О._паспорт_генотипу(ЦІЛЬ, "P9074 LMG", "LOAM")
        self.assertEqual(п["state"],
                         "CHARACTERISTIC_EXISTS_BUT_ITS_SOURCE_WAS_NOT_READ")
        self.assertEqual(п["characteristics"]["fao"], 330)
        self.assertFalse(п["characteristics"]["fao_is_usable_as_a_gate"])

    def test_чужий_названий_гібрид_закрито_ІДЕНТИЧНІСТЮ(self):
        п = О._паспорт_генотипу(
            ЦІЛЬ, "насіння кукурудзи ЛГ30273 Форс Зеа Україна", "LOAM")
        закриті = {р["rule_id"] for р in п["rows_closed_by_identity"]}
        self.assertIn("V-K02", закриті)
        self.assertGreaterEqual(len(закриті), 10)
        self.assertFalse(п["rows_whose_identity_is_unverified"])

    def test_неоднозначний_запис_не_дає_сумісності(self):
        ц = dict(ЦІЛЬ, crop="Ріпак озимий")
        п = О._паспорт_генотипу(ц, "Архітект/Шерпа", "LOAM")
        self.assertEqual(
            п["state"],
            "AMBIGUOUS_RECORD_SO_COMPATIBILITY_IS_NOT_ESTABLISHED")
        self.assertTrue(п["rows_whose_identity_is_unverified"])
        # Перетин із книгою НАЗВАНИЙ, але збігом не став.
        перетин = [р for р in п["rows_whose_identity_is_unverified"]
                   if р.get("one_of_the_recorded_names_does_match")]
        self.assertTrue(перетин)

    def test_близька_назва_закриває_а_не_відчиняє(self):
        """`PT 302` господарства не стає `PT305` книги."""
        ц = dict(ЦІЛЬ, crop="Ріпак озимий")
        п = О._паспорт_генотипу(ц, "PT 302", "LOAM")
        self.assertFalse(п["rows_opened"])
        закриті = {р["rule_id"] for р in п["rows_closed_by_identity"]}
        self.assertTrue(закриті)
        self.assertTrue(п["no_fuzzy_match_to_a_different_genotype"])

    def test_без_генотипу_стан_названий(self):
        п = О._паспорт_генотипу(ЦІЛЬ, None, "LOAM")
        self.assertEqual(п["state"], "NO_GENOTYPE_RECORDED")
        self.assertTrue(
            п["a_missing_passport_does_not_make_the_genotype_wrong"])

    def test_паспорт_НЕ_виносить_присуду_про_норму(self):
        п = О._паспорт_генотипу(ЦІЛЬ, "P9074 LMG", "LOAM")
        self.assertTrue(п["this_passport_produces_no_rate_verdict"])
        self.assertTrue(п["produces_no_delta_y"])
        self.assertTrue(п["produces_no_money"])
        self.assertIn("другої довідки норми", п["why_no_rate_verdict"])

    def test_стиглість_і_качан_не_вгадані(self):
        п = О._паспорт_генотипу(
            ЦІЛЬ, "насіння кукурудзи ЛГ30273 Форс Зеа Україна", "LOAM")
        self.assertTrue(п["maturity_was_not_guessed_from_the_name"])
        self.assertTrue(п["ear_type_was_not_inferred_from_fao"])
        self.assertIsNone(п["characteristics"]["ear_type"])

    def test_культура_поза_книгою_названа(self):
        ц = dict(ЦІЛЬ, crop="Соняшник")
        п = О._паспорт_генотипу(ц, "щось", "LOAM")
        self.assertEqual(п["state"], "NO_SOURCED_CHARACTERISTICS_FOR_THIS_NAME")
        self.assertFalse(п["workbook_crop_applicable"])
        self.assertEqual(п["rows_opened"], [])

    def test_паспорт_поза_книгою_норми_не_прихований(self):
        from unittest.mock import patch
        ц = dict(ЦІЛЬ, crop="Соняшник")
        self.assertEqual(О._паспорт_генотипу(ц, None, "LOAM")["state"], "NO_GENOTYPE_RECORDED")
        with patch.object(О.ГТ, 'характеристики', return_value={
                'primary_source_read': True, 'genotype_kind': 'HYBRID'}):
            п = О._паспорт_генотипу(ц, "Синтетичний-генотип", "LOAM")
        self.assertEqual(п["state"], "SOURCED_CHARACTERISTICS_AVAILABLE")
        self.assertFalse(п["workbook_crop_applicable"])
        self.assertTrue(п["produces_no_delta_y"])


class _Дані:
    """Найтонший носій, потрібний адаптеру: журнал, farm і знімок."""

    farm = "ТестГосподарство"
    знімок = "snap-1"

    def __init__(self, дата=None):
        self._дата = дата

    def операція(self, поле, рік):
        return {"дата_посіву": self._дата} if self._дата else {}


class АдаптерСівби(unittest.TestCase):

    def test_той_самий_ключ_контексту_що_і_в_D1(self):
        дані = _Дані("2024-04-26")
        адреса = О.адреса_контексту(ЦІЛЬ, дані)
        адаптер = О.адаптер_сівби(ЦІЛЬ, дані)
        self.assertEqual(адаптер["shared_context_key"],
                         ЧЧ.ключ_кешу(адреса))
        self.assertTrue(адаптер["same_context_id_as_d1"])

    def test_адаптер_ПОСИЛАЄТСЯ_а_не_копіює(self):
        """Копія розійшлася б з оригіналом, а друге обчислення — зі знаком."""
        адаптер = О.адаптер_сівби(ЦІЛЬ, _Дані("2024-04-26"))
        self.assertTrue(адаптер["the_adapter_links_and_does_not_recompute"])
        self.assertTrue(адаптер["computes_nothing_of_its_own"])
        self.assertTrue(адаптер["is_read_only"])
        self.assertIn("ДВІЧІ", адаптер["why_it_does_not_recompute"])
        # Склад контексту НЕ лежить тут копією.
        for ключ in ("pre_sowing_phase_climate", "rape_start_signal",
                     "sourced_sowing_windows"):
            self.assertNotIn(ключ, адаптер)
            self.assertIn(
                ключ, адаптер["read_these_from_the_d1_direction_by_the_same_key"])

    def test_другої_гривні_немає(self):
        адаптер = О.адаптер_сівби(ЦІЛЬ, _Дані("2024-04-26"))
        self.assertTrue(адаптер["creates_no_money"])
        self.assertTrue(адаптер["creates_no_delta_y"])
        self.assertTrue(адаптер["does_not_book_the_rate_money_a_second_time"])
        self.assertTrue(адаптер["effect_id_is_shared_not_duplicated"])

    def test_пелюстка_сівби_НЕ_оголошена_прийнятою(self):
        адаптер = О.адаптер_сівби(ЦІЛЬ, _Дані("2024-04-26"))
        self.assertTrue(адаптер["the_sowing_petal_is_not_declared_accepted"])
        self.assertTrue(адаптер["does_not_open_the_depth_or_uniformity_module"])
        self.assertIn("наступна пелюстка", адаптер["why_not_accepted"])

    def test_озимі_тримають_рік_сівби_окремо(self):
        """Ріпак, засіяний у серпні 2023-го, збирають у 2024-му."""
        ц = {"field": "F-001", "crop": "Ріпак озимий", "season": 2024}
        адреса = О.адреса_контексту(ц, _Дані("2023-08-20"))
        self.assertEqual(адреса["harvest_season"], 2024)
        self.assertEqual(адреса["sowing_year"], 2023)
        self.assertTrue(
            адреса["winter_crops_keep_sowing_and_harvest_years_apart"])

    def test_без_дати_сівби_подія_не_вигадується(self):
        адреса = О.адреса_контексту(ЦІЛЬ, _Дані(None))
        self.assertIsNone(адреса["sowing_event_id"])
        self.assertIsNone(адреса["sowing_year"])


class ДваПолюсиДваПоходженняДляОБОХСкладових(unittest.TestCase):
    """Приймання Власника, пункт 2 · клітини виводяться з ДОСТУПНОСТІ.

    ЩО БУЛО НЕ ТАК. Попередня редакція зашивала `None` в усі чотири
    клітини, копіювала однакову причину в минуле й майбутнє, і
    оголошувала «господарство не сіяло двох генотипів однієї культури в
    одному сезоні» НЕЗМІННИМ фактом. На справжніх даних це виявилось
    хибним ДВІЧІ: таких контрастів у господарства 36, і вони давно
    рахуються.

    Тому тут перевіряється рівно те, що нічого не зашито: та сама
    матриця на РІЗНИХ входах дає різні клітини.
    """

    @staticmethod
    def _матриця(сценарне=None, локальне=None, знак=None):
        from app.core.напрями import гібрид_d1 as D1
        return D1._генотипна_матриця(сценарне, локальне, None, None, знак)

    # Локальний контраст, який СПРАВДІ порахувався · форма як у продукті.
    ПОРАХОВАНИЙ = {
        "status": "ESTIMATED",
        "evidence_class": "LOCAL_OBSERVATIONAL_ASSOCIATION",
        "strength": "LOW",
        "ratio_alternative_over_recorded": 1.00959,
        "recorded_arm_mean_c_ha": 130.35,
        "alternative_arm_mean_c_ha": 131.6,
        "recorded_arm_fields": 2,
        "alternative_arm_fields": 1,
        "alternative_hybrids_pooled": ["ІНШИЙ-1"],
        "alternative_arm_is_pooled_not_cherry_picked": True,
    }
    БЕЗ_ПЛЕЧЕЙ = {
        "status": "NOT_ESTIMATED",
        "why": "NO_COMPARABLE_LOCAL_CONTRAST_ARMS",
        "peers_with_the_same_hybrid": 0,
        "peers_with_another_hybrid": 3,
        "what_would_be_needed": "at least one OTHER field with the same "
                                "recorded hybrid and one with a different "
                                "hybrid, same crop, same season",
    }

    def test_порахований_контраст_НАПОЛНЮЄ_внутрішню_клітину(self):
        """Головне: наявність контрасту більше не заперечується."""
        к = self._матриця(локальне=self.ПОРАХОВАНИЙ)[
            "past"]["INTERNAL_FARM_EVIDENCE"]
        self.assertEqual(к["state"], "INTERNAL_OBSERVED_CONTRAST_ESTIMATED")
        self.assertEqual(к["ratio_alternative_over_recorded"], 1.00959)
        self.assertEqual(к["recorded_arm_fields"], 2)
        self.assertEqual(к["alternative_arm_fields"], 1)
        self.assertEqual(к["evidence_class"],
                         "LOCAL_OBSERVATIONAL_ASSOCIATION")
        self.assertTrue(к["is_observational_not_causal"])
        self.assertTrue(к["randomisation_was_not_performed"])
        self.assertTrue(к["is_not_presented_as_causal_proof"])

    def test_та_сама_матриця_на_ІНШИХ_входах_дає_інші_клітини(self):
        """Це і є перевірка «іншого господарства» в найдешевшій формі."""
        з_контрастом = self._матриця(локальне=self.ПОРАХОВАНИЙ)
        без_плечей = self._матриця(локальне=self.БЕЗ_ПЛЕЧЕЙ)
        порожня = self._матриця()
        стани = {м["past"]["INTERNAL_FARM_EVIDENCE"]["state"]
                 for м in (з_контрастом, без_плечей, порожня)}
        self.assertEqual(len(стани), 3, стани)
        # І жоден із трьох не стверджує незмінного факту про господарство.
        for м in (з_контрастом, без_плечей, порожня):
            self.assertTrue(м["availability_is_derived_from_evidence_not_"
                              "hardcoded"])
            self.assertTrue(
                м["nothing_here_asserts_a_permanent_fact_about_any_farm"])

    def test_без_плечей_клітина_несе_ЛІЧИЛЬНИКИ_і_потрібну_дію(self):
        к = self._матриця(локальне=self.БЕЗ_ПЛЕЧЕЙ)[
            "past"]["INTERNAL_FARM_EVIDENCE"]
        self.assertEqual(к["state"], "NOT_ESTIMATED")
        self.assertEqual(к["recorded_arm_fields"], 0)
        self.assertEqual(к["alternative_arm_fields"], 3)
        self.assertIn("same recorded hybrid", к["what_would_be_needed"])
        self.assertTrue(к["derived_from_actual_peer_availability_not_a_"
                          "hardcoded_claim"])

    def test_полюси_НЕ_діляться_причиною(self):
        """Копія причини в минуле й майбутнє була окремим дефектом."""
        м = self._матриця(локальне=self.ПОРАХОВАНИЙ)
        мин = м["past"]["INTERNAL_FARM_EVIDENCE"]
        майб = м["future"]["INTERNAL_FARM_EVIDENCE"]
        self.assertNotEqual(мин["state"], майб["state"])
        self.assertNotEqual(мин.get("why_absent"), майб.get("why_absent"))
        self.assertTrue(м["poles_do_not_share_a_reason"])
        # No target/context/source provenance was supplied. A past number
        # alone still cannot create an approved conditional future number.
        self.assertEqual(майб["state"], "INTERNAL_FUTURE_EVIDENCE_INVALID")
        self.assertTrue(майб["the_future_is_not_the_past_with_a_new_label"])
        self.assertTrue(майб["this_pole_needs_its_own_basis_not_the_past_one"])
        # І не приховує, що минулий контраст існує.
        self.assertTrue(майб["internal_past_contrast_exists"])

    # ── СИНТЕТИЧНІ ЧИТАННЯ · ФОРМА ЯК У СЦЕНАРНОГО ШАРУ ─────────────
    #
    # Два РІЗНІ читання з РІЗНИМИ числами. Саме на них перевіряється
    # головне: жодне з них не стоїть у двох полюсах водночас.
    ЕПОХА = {
        "state": "GENOTYPE_ERA_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN",
        "genotype_axis": "YEAR_OF_FIRST_TESTING",
        "signed_delta_y_central_t_ha": 0.46,
        "recorded_cohort_year": 2000.0,
        "alternative_cohort_year": 2010.0,
        "slope_kg_ha_per_year": 46.0,
        "genotype_era_stress_environment": "MANAGED_DROUGHT",
        "arithmetic": "ΔY = (2010 - 2000) × 46 кг/га/рік ÷ 1000",
        "is_a_declared_test_or_future_example": True,
    }
    ПАРА = {
        "state": "GENOTYPE_PAIR_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN",
        "genotype_axis": "NAMED_GENOTYPE_SUBSTITUTION",
        "pair_metric": "ABSOLUTE_YIELD_AT_MATCHED_CONDITIONS",
        "signed_delta_y_central_t_ha": 1.4,
        "requested_from": "Sarolta", "requested_to": "NK Lucius",
        "requested_context": "row45",
        "source_basis": "THOUSAND_SEEDS_PER_HA",
        "arm_from_outcome": 11.2, "arm_to_outcome": 12.6,
        "both_arms_at_the_same_rate": 70.0,
        "arithmetic": "ΔY = 12.6 − 11.2 = 1.400000000 т/га при 70.0",
        "is_a_declared_test_or_future_example": True,
    }

    def test_зовнішнє_походження_не_копіюється_у_внутрішнє(self):
        м = self._матриця({"genotype": dict(self.ЕПОХА)},
                          локальне=self.БЕЗ_ПЛЕЧЕЙ)
        # Епохальне читання — МАЙБУТНЄ: воно про вибір кохорти, не про
        # вимір того, що вже посіяно.
        зовні = м["future"]["EXTERNAL_LIBRARY_EVIDENCE"]
        всередині = м["future"]["INTERNAL_FARM_EVIDENCE"]
        self.assertEqual(зовні["signed_t_ha"], 0.46)
        self.assertIsNone(всередині["signed_t_ha"])
        self.assertTrue(всередині["no_external_result_was_copied_into_this_"
                                  "cell"])
        self.assertTrue(м["no_origin_was_copied_into_another"])
        self.assertTrue(
            зовні["must_not_be_counted_as_farm_historical_coverage"])

    def test_ОДНЕ_читання_не_заповнює_ДВА_полюси(self):
        """Головне виправлення: горизонт — не етикетка на тому ж числі.

        ЩО БУЛО НЕ ТАК. `_зовнішнє(полюс)` брало одне
        `signed_delta_y_central_t_ha` і віддавало його і в минуле, і в
        майбутнє, змінюючи лише `horizon`. Дві клітини показували одне
        читання як два.
        """
        лише_епоха = self._матриця({"genotype": dict(self.ЕПОХА)})
        self.assertEqual(
            лише_епоха["future"]["EXTERNAL_LIBRARY_EVIDENCE"]["signed_t_ha"],
            0.46)
        self.assertIsNone(
            лише_епоха["past"]["EXTERNAL_LIBRARY_EVIDENCE"]["signed_t_ha"])
        # І минулий полюс НЕ позичає чужу вісь, а називає свою причину.
        мин = лише_епоха["past"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertEqual(мин["state"],
                         "NO_PAIRED_SUBSTITUTION_READING_FOR_THIS_CROP_GROUP")
        self.assertTrue(мин["the_other_axis_was_not_borrowed_for_this_pole"])

        лише_пара = self._матриця({"genotype": dict(self.ПАРА)})
        self.assertEqual(
            лише_пара["past"]["EXTERNAL_LIBRARY_EVIDENCE"]["signed_t_ha"], 1.4)
        майб = лише_пара["future"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertIsNone(майб["signed_t_ha"])
        self.assertEqual(майб["state"],
                         "NO_FORWARD_GENOTYPE_READING_FOR_THIS_CROP_GROUP")
        self.assertTrue(майб["the_past_reading_was_not_relabelled_as_a_"
                             "forecast"])
        self.assertEqual(лише_епоха["filled_cell_count"], 1)
        self.assertEqual(лише_пара["filled_cell_count"], 1)

    def test_два_читання_дають_ДВА_різні_числа_в_різних_полюсах(self):
        сц = dict(self.ПАРА, other_genotype_readings=[
            dict(self.ЕПОХА, reading="GENOTYPE_ERA_TREND")],
            readings_are_independent_not_additive=True)
        м = self._матриця({"genotype": сц})
        мин = м["past"]["EXTERNAL_LIBRARY_EVIDENCE"]
        майб = м["future"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertEqual(мин["signed_t_ha"], 1.4)
        self.assertEqual(майб["signed_t_ha"], 0.46)
        # Кожна клітина називає СВОЮ пару, СВІЙ базис, СВІЙ контекст,
        # СВІЙ метод і СВІЙ час — і вони різні.
        self.assertEqual(мин["comparison_a"], "Sarolta")
        self.assertEqual(майб["comparison_a"], 2000.0)
        self.assertNotEqual(мин["comparison_basis"], майб["comparison_basis"])
        self.assertNotEqual(мин["comparison_context"],
                            майб["comparison_context"])
        self.assertNotEqual(мин["method"], майб["method"])
        self.assertNotEqual(мин["time_meaning"], майб["time_meaning"])
        self.assertNotEqual(мин["genotype_axis"], майб["genotype_axis"])
        self.assertTrue(м["each_cell_states_its_own_time_pair_basis_context_"
                          "and_method"])
        for к in (мин, майб):
            self.assertTrue(к["no_number_was_copied_from_the_other_pole"])
            self.assertTrue(к["the_other_pole_was_not_consulted_for_this_"
                              "cell"])
        # Демонстрація не стає історією господарства.
        self.assertTrue(мин["is_a_demonstration_not_this_farms_history"])

    def test_відсутній_один_результат_при_НАЯВНОМУ_іншому(self):
        """Відмова одного горизонту не гасить інший і не копіює причину."""
        відмова = {
            "state": "GENOTYPE_ERA_NEEDS_A_NAMED_STRESS_ENVIRONMENT",
            "genotype_axis": "YEAR_OF_FIRST_TESTING",
            "signed_delta_y_central_t_ha": None,
            "environments_the_source_names": ["MANAGED_DROUGHT", "OPTIMUM"],
            "why": "без названого середовища схил не вибирається",
        }
        м = self._матриця({"genotype": dict(
            self.ПАРА, other_genotype_readings=[
                dict(відмова, reading="GENOTYPE_ERA_TREND")])})
        мин = м["past"]["EXTERNAL_LIBRARY_EVIDENCE"]
        майб = м["future"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertEqual(мин["signed_t_ha"], 1.4)
        self.assertIsNone(майб["signed_t_ha"])
        self.assertEqual(майб["state"],
                         "GENOTYPE_ERA_NEEDS_A_NAMED_STRESS_ENVIRONMENT")
        self.assertIn("середовища", майб["why_absent"])
        self.assertEqual(майб["environments_the_source_names"],
                         ["MANAGED_DROUGHT", "OPTIMUM"])
        self.assertTrue(майб["refusal_is_not_a_zero_effect"])
        self.assertIsNone(мин["why_absent"])

    def test_суперечливі_знаки_стоять_ПОРУЧ_без_усереднення(self):
        сц = dict(self.ПАРА, signed_delta_y_central_t_ha=-0.1,
                  other_genotype_readings=[
                      dict(self.ЕПОХА, reading="GENOTYPE_ERA_TREND")])
        м = self._матриця({"genotype": сц})
        self.assertEqual(м["past"]["EXTERNAL_LIBRARY_EVIDENCE"][
            "signed_t_ha"], -0.1)
        self.assertEqual(м["future"]["EXTERNAL_LIBRARY_EVIDENCE"][
            "signed_t_ha"], 0.46)
        self.assertFalse(м["cells_are_summable"])
        self.assertEqual(м["filled_cell_count"], 2)

    def test_справжній_нуль_НЕ_стає_порожньою_клітиною(self):
        """Нуль — результат розрахунку, порожнеча — його відсутність."""
        м = self._матриця({"genotype": dict(
            self.ПАРА, signed_delta_y_central_t_ha=0.0)})
        к = м["past"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertEqual(к["signed_t_ha"], 0.0)
        self.assertEqual(к["state"],
                         "EXTERNAL_PAIRED_SUBSTITUTION_MEASURED_BY_THE_SOURCE")
        self.assertIsNone(к["why_absent"])
        self.assertEqual(м["filled_cell_count"], 1)

    def test_внутрішній_контраст_масштабується_СПІЛЬНОЮ_функцією(self):
        """Відношення стає тоннами наявним перерахунком, не новим."""
        м = self._матриця(локальне=self.ПОРАХОВАНИЙ,
                          знак={"actual_yield_t_ha": 13.0})
        к = м["past"]["INTERNAL_FARM_EVIDENCE"]
        # ΔY = 13,0 × (1,00959 − 1) = 0,12467; знак минулого полюса —
        # внесок ЗАПИСАНОГО генотипу, тому мінус.
        self.assertEqual(к["signed_t_ha"], -0.12467)
        self.assertEqual(к["base_measured_yield_t_ha"], 13.0)
        self.assertTrue(к["rescale_is_the_shared_one_not_a_second_engine"])
        self.assertEqual(к["evidence_strength"], "LOW")
        self.assertTrue(к["is_observational_not_causal"])
        # LOW-асоціація числом є, але гривнею — ні, і причина названа.
        self.assertIsNone(к["signed_uah_per_ha"])
        self.assertIn("спостережне", к["money_withheld_because"])
        # Без виміряного врожаю тонн немає, і це НЕ нуль.
        без = self._матриця(локальне=self.ПОРАХОВАНИЙ)[
            "past"]["INTERNAL_FARM_EVIDENCE"]
        self.assertIsNone(без["signed_t_ha"])
        self.assertIn("виміряного", без["why_absent"])
        # Майбутнє так і не стає прогнозом із цього спостереження.
        майб = м["future"]["INTERNAL_FARM_EVIDENCE"]
        self.assertIsNone(майб["signed_t_ha"])
        self.assertTrue(майб["observational_contrast_was_not_turned_into_a_"
                             "forecast"])

    def test_порожні_клітини_НЕ_нулі_й_не_заповнені_силою(self):
        м = self._матриця()
        self.assertEqual(м["filled_cell_count"], 0)
        self.assertTrue(м["no_cell_was_force_filled"])
        self.assertTrue(м["empty_cells_are_never_zeros"])
        self.assertFalse(м["cells_are_summable"])
        for полюс in ("past", "future"):
            for пох in м["origins"]:
                к = м[полюс][пох]
                self.assertIsNone(к["signed_t_ha"])
                self.assertTrue(к["why_absent"], (полюс, пох))
                self.assertTrue(к["empty_is_not_zero"])

    def test_заповненість_картки_НЕ_є_готовністю_складової(self):
        """Власник, виправлення 1: це дві різні характеристики.

        ЩО БУЛО НЕ ТАК. Матриця оголошувала
        `this_component_is_numerically_complete: filled_cell_count > 0`.
        Одне демонстраційне число робило складову «завершеною», а чотири
        законні порожнечі на полі поза всіма областями — «незавершеною»,
        хоч механізм в обох випадках той самий.
        """
        порожня = self._матриця()
        з_числом = self._матриця({"genotype": dict(self.ЕПОХА)})
        for м in (порожня, з_числом):
            self.assertNotIn("this_component_is_numerically_complete", м)
            мех = м["component_mechanism"]
            self.assertTrue(мех["a_filled_card_is_not_a_complete_component"])
            self.assertTrue(
                мех["an_empty_card_is_not_a_missing_implementation"])
            self.assertTrue(мех["card_fill_and_mechanism_readiness_are_"
                                "different_things"])
        # Реалізованість маршруту читається з самого читання, не з числа.
        self.assertFalse(порожня["component_mechanism"][
            "forward_era_reading_is_implemented"])
        self.assertTrue(з_числом["component_mechanism"][
            "forward_era_reading_is_implemented"])
        self.assertFalse(з_числом["component_mechanism"][
            "paired_substitution_reading_is_implemented"])


class ГотовністьПланування(unittest.TestCase):

    def test_кожен_кандидат_дії_несе_обидва_стани(self):
        д = О._дія("action.select_hybrid", "CANDIDATE", "чому")
        self.assertEqual(д["planning_readiness"], [О.НЕ_ОБРАНО, О.НЕ_ПРИПИС])
        self.assertFalse(д["is_selected_by_any_planner"])
        self.assertFalse(д["is_an_executable_prescription"])
        self.assertFalse(д["is_a_confirmed_recommendation"])
        self.assertTrue(д["consumer_must_not_treat_this_as_a_decision"])

    def test_стани_саме_ті_що_вимагає_контракт(self):
        self.assertEqual(О.НЕ_ОБРАНО, "NOT_YET_SELECTED")
        self.assertEqual(О.НЕ_ПРИПИС, "NOT_EXECUTABLE_PRESCRIPTION")

    def test_адреса_контексту_входить_у_сигнал(self):
        адреса = О.адреса_контексту(ЦІЛЬ, _Дані("2024-04-26"))
        д = О._дія("action.adjust_seeding_rate", "CANDIDATE", "чому",
                   адреса=адреса)
        self.assertEqual(д["shared_context"], адреса)
        self.assertTrue(д["both_d1_children_read_this_same_context"])

    def test_без_адреси_сигнал_цього_не_стверджує(self):
        д = О._дія("action.select_hybrid", "CANDIDATE", "чому")
        self.assertIsNone(д["shared_context"])
        self.assertFalse(д["both_d1_children_read_this_same_context"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
