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
    """Приймання · 2×2 мусить існувати для ОБОХ складових.

    Матриця була ЛИШЕ в норми, тому дитина «Гібрид / сорт» показувала
    ТИШУ там, де мусила показати ПРИЧИНУ. Жодного числа генотипна
    матриця не народжує: вона народжує чотири клітини, у кожної власна
    названа причина порожнечі.
    """

    @staticmethod
    def _матриця(сценарне=None):
        from app.core.напрями import гібрид_d1 as D1
        return D1._генотипна_матриця(сценарне)

    def test_чотири_клітини_є_і_всі_порожні(self):
        м = self._матриця()
        self.assertEqual(м["poles"], ["past", "future"])
        self.assertEqual(м["origins"], ["INTERNAL_FARM_EVIDENCE",
                                        "EXTERNAL_LIBRARY_EVIDENCE"])
        self.assertEqual(м["filled_cell_count"], 0)
        for полюс in ("past", "future"):
            for пох in м["origins"]:
                к = м[полюс][пох]
                self.assertIsNone(к["signed_t_ha"])
                self.assertIsNone(к["signed_uah_per_ha"])
                self.assertEqual(к["state"], "NO_NUMBER_IN_THIS_CELL")

    def test_КОЖНА_порожня_клітина_несе_НАЗВАНУ_причину(self):
        м = self._матриця()
        self.assertTrue(м["every_empty_cell_carries_a_named_reason"])
        for полюс in ("past", "future"):
            for пох in м["origins"]:
                к = м[полюс][пох]
                self.assertTrue(к["why_absent"], (полюс, пох))
                self.assertTrue(к["empty_is_not_zero"])

    def test_внутрішнє_походження_дає_найменшу_потрібну_дію(self):
        м = self._матриця()
        к = м["past"]["INTERNAL_FARM_EVIDENCE"]
        self.assertIn("парного контрасту", к["why_absent"])
        self.assertIn("два різні генотипи",
                      к["smallest_action_that_would_fill_it"])

    def test_зовнішнє_походження_несе_стан_самої_моделі(self):
        сц = {"genotype": {
            "state": "GENOTYPE_ERA_SLOPE_DOMAIN_EXCLUDES_THIS_FIELD",
            "why": "область моделі це поле виключає"}}
        м = self._матриця(сц)
        к = м["future"]["EXTERNAL_LIBRARY_EVIDENCE"]
        self.assertTrue(к["the_models_own_domain_excludes_this_field"])
        self.assertEqual(к["model_state"],
                         "GENOTYPE_ERA_SLOPE_DOMAIN_EXCLUDES_THIS_FIELD")
        self.assertIn("виключає", к["why_absent"])

    def test_клітини_НЕ_складаються_і_складова_НЕ_повна(self):
        м = self._матриця()
        self.assertFalse(м["cells_are_summable"])
        self.assertIn("двічі", м["why_not_summable"])
        self.assertTrue(м["this_component_is_not_numerically_complete"])
        self.assertTrue(
            м["the_rate_neither_hides_nor_supplies_the_genotype_number"])
        self.assertTrue(м["a_genotype_passport_is_not_a_quantified_effect"])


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
