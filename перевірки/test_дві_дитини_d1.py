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
        self.assertEqual(п["state"], "CROP_IS_NOT_GOVERNED_BY_THE_WORKBOOK")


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
    def _матриця(сценарне=None, локальне=None):
        from app.core.напрями import гібрид_d1 as D1
        return D1._генотипна_матриця(сценарне, локальне, None, None)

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
        # Майбутнє прямо каже, що минуле не є прогнозом.
        self.assertEqual(майб["state"], "NOT_RUN_FOR_THIS_HORIZON")
        self.assertTrue(майб["the_future_is_not_the_past_with_a_new_label"])
        self.assertTrue(майб["this_pole_needs_its_own_basis_not_the_past_one"])
        # І не приховує, що минулий контраст існує.
        self.assertTrue(майб["internal_past_contrast_exists"])

    def test_зовнішнє_походження_не_копіюється_у_внутрішнє(self):
        сц = {"genotype": {
            "state": "GENOTYPE_ERA_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN",
            "signed_delta_y_central_t_ha": 0.46,
            "is_a_declared_test_or_future_example": True}}
        м = self._матриця(сц, локальне=self.БЕЗ_ПЛЕЧЕЙ)
        зовні = м["past"]["EXTERNAL_LIBRARY_EVIDENCE"]
        всередині = м["past"]["INTERNAL_FARM_EVIDENCE"]
        self.assertEqual(зовні["signed_t_ha"], 0.46)
        self.assertIsNone(всередині["signed_t_ha"])
        self.assertTrue(всередині["no_external_result_was_copied_into_this_"
                                  "cell"])
        self.assertTrue(м["no_origin_was_copied_into_another"])
        self.assertTrue(
            зовні["must_not_be_counted_as_farm_historical_coverage"])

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

    def test_повнота_складової_рахується_а_не_оголошується(self):
        порожня = self._матриця()
        з_числом = self._матриця({"genotype": {
            "state": "GENOTYPE_ERA_DELTA_ESTIMATED_INSIDE_THE_DECLARED_DOMAIN",
            "signed_delta_y_central_t_ha": 0.46}})
        self.assertFalse(порожня["this_component_is_numerically_complete"])
        self.assertTrue(з_числом["this_component_is_numerically_complete"])
        self.assertEqual(з_числом["filled_cell_count"], 2)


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
