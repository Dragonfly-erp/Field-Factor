#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Два полюси × два походження доказу · і ЗНАКОВА записана практика.

Що тут стережеться і чому.

**Минуле було беззнаковим.** `історичний()` на стані ЗАПИСАНЕ_КРАЩЕ
віддає `effect_t_ha = 0.0`. Для конверта Y4 це правильно — сприятливий
вибір не є втратою. Але читач бачив НУЛЬ там, де є КОРИСТЬ, і добре
рішення господарства лишалось невидимим. Тепер поруч стоїть окреме
знакове число з власною семантикою, а кандидат-втрата Y4 — незмінний.

**Майбутнє було обрізаним.** `майбутній()` рахував `max(0, delta)`, тобто
тихо стирав реальний МІНУС: сценарій, у якому інша норма дала б менше,
виглядав нульовою можливістю. Саме цей мінус господарство й мусить
бачити перед тим, як змінювати норму.

**Походження не є силою.** Внутрішній доказ не означає HIGH, зовнішній
не означає LOW. Якість дослідження й переносимість на це поле — дві
різні речі, і жодна не виводиться з походження.
"""

import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import гібрид_d1 as D1    # noqa: E402
from app.core.напрями import гроші as ГР        # noqa: E402
from app.core.напрями import наука as Н         # noqa: E402
from перевірки.test_d1_method_amendments import qualified_future_for_matrix

ЦІНА = {"eligible": True, "price_uah_t": "1000.00", "state": "VALUED"}
БЕЗ_ЦІНИ = {"eligible": False, "state": "NO_PRICE_RECORD_FOR_THIS_CROP",
            "missing_fields": ["price"], "why": "no record for this crop"}
КОНТЕКСТ = {"crop": "Кукурудза на зерно"}


def знак(факт=10.0, недобір=3.0, перевищення=None):
    return {"actual_yield_t_ha": факт, "shortfall_t_ha": недобір,
            "season": 2025, "outperformance_t_ha": перевищення,
            "reference_t_ha": None, "reference_money_eligible": True,
            "shortfall_money_ready": True, "reference_class": None}


def вибір(r, стан=None, клас=None, **кв):
    складова = {
        "subtype": Н.ГУСТОТА,
        "status": стан or D1.ОЦІНЕНО_ЧИСЛОМ,
        "ratio_alternative_over_recorded": r,
        "evidence_class": клас or D1.СВІТОВИЙ_ПЕРЕНОС,
        "strength": "LOW",
        "origin_type": "TRANSFERRED_BENCHMARK",
        "transfer_match": {}, "local_match": {},
    }
    складова.update(кв)
    return {"selected": складова}


def контраст(r, **кв):
    к = D1.контраст_практики(вибір(r, **кв), знак(**kw_знак(кв)), КОНТЕКСТ)
    return ГР.оцінити_контраст_практики(к, ЦІНА)


def kw_знак(кв):
    return {}


# ── 1 · ЗНАК МИНУЛОГО В ОБИДВА БОКИ ─────────────────────────────────────

class ЗнаковеМинуле(unittest.TestCase):

    def test_записане_гірше_дає_мінус(self):
        """Альтернатива краща (r>1) → внесок практики НЕГАТИВНИЙ."""
        к = контраст(1.2)
        self.assertEqual(к["direction"], "RECORDED_PRACTICE_WAS_WORSE")
        self.assertAlmostEqual(к["signed_t_ha"], -2.0, places=6)
        self.assertEqual(к["signed_uah_per_ha"], "-2000.00")
        self.assertEqual(к["label"], ГР.НЕСПРИЯТЛИВИЙ_КОНТРАСТ)

    def test_записане_краще_дає_плюс(self):
        """Альтернатива гірша (r<1) → внесок практики ПОЗИТИВНИЙ."""
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertEqual(к["direction"], "RECORDED_PRACTICE_WAS_BETTER")
        self.assertAlmostEqual(к["signed_t_ha"], 1.0, places=6)
        self.assertEqual(к["signed_uah_per_ha"], "1000.00")
        self.assertEqual(к["label"], ГР.СПРИЯТЛИВИЙ_КОНТРАСТ)
        self.assertEqual(к["favourable_reading"], "POSSIBLE_AVOIDED_LOSS")

    def test_інверсія_компаратора_перевертає_знак(self):
        """Та сама пара, зчитана навпаки, дає рівно протилежне число."""
        гірше = контраст(1.25)
        краще = контраст(1.0 / 1.25, стан=D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertLess(гірше["signed_t_ha"], 0)
        self.assertGreater(краще["signed_t_ha"], 0)
        self.assertNotEqual(гірше["direction"], краще["direction"])

    def test_орієнтація_знаку_оголошена_словами(self):
        """Знак не читається з кольору: він описаний текстом."""
        к = контраст(1.2)
        self.assertIn("PLUS means the RECORDED practice turned out BETTER",
                      к["sign_orientation"])
        self.assertIn("MINUS", к["sign_orientation"])

    def test_слабка_асоціація_не_називається_збереженим(self):
        """Два поля господарства — не причинний доказ «зекономленого»."""
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ,
                     клас=D1.ЛОКАЛЬНА_АСОЦІАЦІЯ)
        self.assertEqual(к["favourable_reading"], D1.СЛАБКА_АСОЦІАЦІЯ)
        self.assertFalse(к["causal_claim_made"])
        self.assertFalse(к["claim_is_causal_only_if_source_qualified"])

    def test_світовий_перенос_дозволяє_уникнену_втрату(self):
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ, клас=D1.СВІТОВИЙ_ПЕРЕНОС)
        self.assertEqual(к["favourable_reading"], "POSSIBLE_AVOIDED_LOSS")
        self.assertTrue(к["claim_is_causal_only_if_source_qualified"])
        # Навіть так ПРИЧИННОЇ претензії не робиться.
        self.assertFalse(к["causal_claim_made"])


# ── 2 · ПЛЮС НЕ ЗСУВАЄ КАНОНІЧНІ ЧИСЛА ──────────────────────────────────

class КанонічнеНеЗсувається(unittest.TestCase):

    def test_плюс_не_змінює_розриву_перевищення_і_p2(self):
        """Приклад Власника: розрив 3 000 лишається 3 000."""
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertEqual(к["y4_shortfall_t_ha"], 3.0)
        self.assertFalse(к["changes_the_y4_shortfall"])
        self.assertFalse(к["changes_the_y4_outperformance"])
        self.assertFalse(к["changes_the_attainable_reference"])
        self.assertFalse(к["is_a_p2_booking"])
        self.assertFalse(к["reduces_p2_unattributed"])
        self.assertFalse(к["adds_to_the_canonical_historical_value"])
        self.assertFalse(к["is_a_y4_outperformance"])

    def test_теоретична_база_БІЛЬША_а_не_виправлений_розрив(self):
        """+1 на розриві 3 дає 4 «за альтернативи», а не 2."""
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ)
        cb = к["counterfactual_baseline"]
        self.assertEqual(cb["canonical_shortfall_stays_t_ha"], 3.0)
        self.assertAlmostEqual(cb["shortfall_under_the_named_alternative_t_ha"],
                               4.0, places=6)
        self.assertNotAlmostEqual(
            cb["shortfall_under_the_named_alternative_t_ha"], 2.0, places=6)
        self.assertTrue(cb["is_a_labelled_theoretical_baseline"])
        self.assertFalse(cb["is_a_new_reference"])
        self.assertFalse(cb["corrects_the_canonical_shortfall"])
        self.assertTrue(cb["canonical_shortfall_was_not_adjusted_by_this_number"])

    def test_мінус_НЕ_обрізається_стелею_Y4_у_цьому_потоці(self):
        """Стеля Y4 належить кандидату-втраті, не контрасту практики.

        Контраст практики відповідає на інше питання, і його знаменник —
        зміряний урожай. Нормалізувати його під конверт Y4 означало б
        відповісти на одне питання числом з іншого.
        """
        к = контраст(1.9)          # внесок −9.0 при розриві лише 3.0
        self.assertAlmostEqual(к["signed_t_ha"], -9.0, places=6)
        self.assertFalse(к["is_bounded_by_the_y4_envelope"])
        self.assertFalse(к["is_a_y4_loss_candidate"])
        self.assertTrue(к["denominator_is_the_measured_yield_not_the_reference"])

    def test_плюс_не_підтягується_в_конверт_Y4(self):
        к = контраст(0.5, стан=D1.ЗАПИСАНЕ_КРАЩЕ)   # +5.0 при розриві 3.0
        self.assertAlmostEqual(к["signed_t_ha"], 5.0, places=6)
        self.assertFalse(к["is_bounded_by_the_y4_envelope"])
        self.assertEqual(к["y4_shortfall_t_ha"], 3.0)

    def test_четвертий_потік_оголошений_і_не_сумовний(self):
        к = контраст(1.2)
        self.assertEqual(к["stream"], "SIGNED_PRACTICE_CONTRAST")
        self.assertFalse(к["summable_with_any_other_stream"])
        self.assertFalse(к["is_a_net_budget"])
        self.assertFalse(к["is_a_return_on_investment"])
        self.assertFalse(к["includes_input_cost"])
        спец = ГР.специфікація() if hasattr(ГР, "специфікація") else None
        if спец:
            self.assertIn("SIGNED_PRACTICE_CONTRAST", спец["economic_streams"])
            self.assertFalse(спец["economic_streams_are_summable"])

    def test_без_ціни_фізичне_лишається_а_гривні_немає(self):
        к = ГР.оцінити_контраст_практики(
            D1.контраст_практики(вибір(1.2), знак(), КОНТЕКСТ), БЕЗ_ЦІНИ)
        self.assertAlmostEqual(к["signed_t_ha"], -2.0, places=6)
        self.assertIsNone(к["signed_uah_per_ha"])
        self.assertTrue(к["physical_estimate_preserved"])
        self.assertTrue(к["why"])

    def test_знак_переживає_множення_на_ціну(self):
        к = контраст(1.2)
        self.assertTrue(к["sign_survived_the_multiplication"])
        self.assertTrue(str(к["signed_uah_per_ha"]).startswith("-"))


# ── 3 · БЕЗ КОМПАРАТОРА — НІ ЗНАКУ, НІ ВИГАДАНОГО НУЛЯ ──────────────────

class ПошуковеСпостереженняНеЗаголовок(unittest.TestCase):
    """Великі привабливі суми не стають ні заголовком, ні доказом норми.

    На справжніх даних УСІ 36 знакових контрастів стоять на складовій
    ГЕНОТИПУ і на класі LOCAL_OBSERVATIONAL_ASSOCIATION. Це спостережний
    контраст полів одного господарства: ні доведена користь названого
    гібрида, ні — тим паче — ефект НОРМИ. Аналіз гібридів відкладено, і
    саме тому таке число мусить нести прямі застереження й бути
    ВІДСУТНІМ у будь-якому зведенні норми.
    """

    def test_локальна_асоціація_позначена_пошуковою(self):
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ,
                     клас=D1.ЛОКАЛЬНА_АСОЦІАЦІЯ, subtype=Н.ГЕНОТИП)
        self.assertTrue(к["is_a_low_exploratory_observation"])
        self.assertFalse(к["is_a_validated_benefit_or_loss_of_a_named_genotype"])
        self.assertFalse(к["is_a_seeding_rate_effect"])
        self.assertTrue(к["must_not_be_a_d1_headline_number"])
        self.assertTrue(к["must_be_absent_from_any_rate_summary"])
        self.assertTrue(к["no_prescription_is_implied"])
        self.assertTrue(к["genotype_analysis_is_parked"])
        self.assertIn("NOT a seeding-rate effect", к["exploratory_warning"])

    def test_світовий_перенос_не_зветься_пошуковим_але_й_не_присудом(self):
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ, клас=D1.СВІТОВИЙ_ПЕРЕНОС)
        self.assertFalse(к["is_a_low_exploratory_observation"])
        self.assertTrue(к["no_prescription_is_implied"])
        self.assertIn("not a prescription", к["exploratory_warning"])

    def test_генотипове_число_не_зветься_ефектом_норми(self):
        к = контраст(1.2, subtype=Н.ГЕНОТИП)
        self.assertFalse(к["is_a_seeding_rate_effect"])
        self.assertTrue(к["must_be_absent_from_any_rate_summary"])

    def test_нормове_число_зветься_ефектом_норми(self):
        к = контраст(1.2, subtype=Н.ГУСТОТА)
        self.assertTrue(к["is_a_seeding_rate_effect"])
        self.assertFalse(к["must_be_absent_from_any_rate_summary"])


class БезКомпаратораЧислаНемає(unittest.TestCase):

    def test_немає_обраної_складової(self):
        к = D1.контраст_практики({"selected": None}, знак(), КОНТЕКСТ)
        self.assertIsNone(к["signed_t_ha"])
        self.assertEqual(к["reason"], D1.НЕМА_КОМПАРАТОРА)
        self.assertTrue(к["unknown_was_not_replaced_by_zero"])

    def test_невиявлений_ефект_це_межа_а_не_знак(self):
        """Ні плюса, ні мінуса, ні вигаданого рівно-нуля."""
        к = D1.контраст_практики(
            вибір(None, стан=D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
                  detection_bound_t_ha=0.96,
                  equivalence=Н.ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА),
            знак(), КОНТЕКСТ)
        self.assertIsNone(к["signed_t_ha"])
        self.assertEqual(к["status"], D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(к["detection_bound_t_ha"], 0.96)
        self.assertTrue(к["undetected_is_not_zero"])
        self.assertTrue(к["unknown_was_not_replaced_by_zero"])

    def test_без_зміряного_урожаю_знаку_немає(self):
        к = D1.контраст_практики(вибір(1.2), знак(факт=None), КОНТЕКСТ)
        self.assertIsNone(к["signed_t_ha"])
        self.assertTrue(к["unknown_was_not_replaced_by_zero"])

    def test_без_відношення_знаку_немає(self):
        к = D1.контраст_практики(вибір(None), знак(), КОНТЕКСТ)
        self.assertIsNone(к["signed_t_ha"])
        self.assertEqual(к["reason"], D1.НАУКИ_НЕ_ВИЙШЛО)


# ── 4 · МАЙБУТНЄ ТЕЖ ЗНАКОВЕ ────────────────────────────────────────────

class ЗнаковеМайбутнє(unittest.TestCase):
    """Негативний сценарій зберігається, а не перефарбовується в нуль."""

    def сценарій(self, r):
        скл = вибір(r)["selected"]
        return D1.майбутній({"selected": скл}, знак(),
                            {"crop": КОНТЕКСТ["crop"],
                             "recorded_hybrid": "H", "seeding_rate_record": {},
                             "water_regime": Н.РЕЖИМ_НЕ_ЗАПИСАНИЙ,
                             "critical_phase_water_deficit": "UNKNOWN",
                             "forward_precipitation_risk": None}, (скл,))

    def test_альтернатива_гірша_лишається_мінусом(self):
        с = self.сценарій(0.8)
        self.assertAlmostEqual(с["signed_conditional_delta_y"], -2.0, places=6)
        self.assertAlmostEqual(с["possible_negative_signed_downside_t_ha"],
                               -2.0, places=6)
        self.assertEqual(с["positive_prospective_gross_opportunity_t_ha"], 0.0)
        self.assertEqual(с["scenario_direction"], "ALTERNATIVE_WOULD_GIVE_LESS")
        self.assertTrue(с["a_negative_scenario_was_not_clipped_to_zero"])

    def test_мінус_не_подається_як_зиск(self):
        с = self.сценарій(0.8)
        self.assertTrue(с["downside_must_not_be_shown_as_a_gain"])
        self.assertTrue(с["downside_is_not_a_past_loss"])
        # Валовий ПЛЮС дорівнює нулю, тобто зиску для показу немає.
        self.assertEqual(с["positive_prospective_gross_opportunity_t_ha"], 0.0)

    def test_альтернатива_краща_дає_плюс_без_спаду(self):
        с = self.сценарій(1.2)
        self.assertAlmostEqual(с["signed_conditional_delta_y"], 2.0, places=6)
        self.assertAlmostEqual(
            с["positive_prospective_gross_opportunity_t_ha"], 2.0, places=6)
        self.assertEqual(с["possible_negative_signed_downside_t_ha"], 0.0)
        self.assertEqual(с["scenario_direction"], "ALTERNATIVE_WOULD_GIVE_MORE")

    def test_доказовий_нуль_це_нуль_а_не_заблоковано(self):
        с = self.сценарій(1.0)
        self.assertEqual(с["signed_conditional_delta_y"], 0.0)
        self.assertEqual(с["scenario_direction"], "NO_MATERIAL_DIFFERENCE")

    def test_діапазон_лише_коли_джерело_його_друкує(self):
        с = self.сценарій(1.2)
        self.assertFalse(с["range_is_published_by_the_source"])
        self.assertTrue(с["a_sensitivity_interval_is_not_a_probability_or_ci"])


# ── 5 · РОЗРІДЖЕНА 2×2 ──────────────────────────────────────────────────

class ДвіНаДві(unittest.TestCase):

    def матриця(self, локальне=None, світове=None, сценарій=None):
        норма = {"subtype": Н.ГУСТОТА,
                 "local_match": локальне or {},
                 "transfer_match": світове or {}}
        практика = {"signed_t_ha": None, "signed_uah_per_ha": None,
                    "label": None, "stream": "SIGNED_PRACTICE_CONTRAST"}
        return D1.дві_на_дві(норма, знак(), КОНТЕКСТ, ЦІНА, практика,
                             сценарій or {}, internal_future=qualified_future_for_matrix(локальне))

    def test_чотири_клітини_необовязкові(self):
        м = self.матриця()
        self.assertTrue(м["four_cells_are_optional_not_required"])
        self.assertEqual(м["filled_cell_count"], 0)
        for полюс in ("past", "future"):
            for к in м[полюс].values():
                self.assertIsNone(к["signed_t_ha"])
                self.assertEqual(к["state"], D1.КЛІТИНКА_ПОРОЖНЯ)
                self.assertTrue(к["why_absent"])
                self.assertTrue(к["no_number_means_a_named_reason_never_a_zero"])

    def test_клітини_полюси_й_походження_не_сумуються(self):
        м = self.матриця()
        self.assertFalse(м["cells_are_summable"])
        self.assertFalse(м["poles_are_summable"])
        self.assertFalse(м["origins_are_summable"])
        self.assertIn("count one effect twice", м["why_not_summable"])

    def test_походження_не_є_силою(self):
        """Внутрішній LOW і зовнішній HIGH-джерело/LOW-перенос — окремо."""
        м = self.матриця(
            локальне={"evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
                      "strength": "LOW",
                      "ratio_alternative_over_recorded": 1.1},
            світове={"evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС,
                     "strength": "HIGH",
                     "ratio_alternative_over_recorded": 1.2,
                     "transferability": {"state": "LIMITED_TRANSFER"}})
        внутр = м["past"][D1.ВНУТРІШНІЙ]
        зовн = м["past"][D1.ЗОВНІШНІЙ]
        self.assertEqual(внутр["origin_type"], D1.ВНУТРІШНІЙ)
        self.assertEqual(внутр["evidence_strength"], "LOW")
        self.assertEqual(зовн["origin_type"], D1.ЗОВНІШНІЙ)
        self.assertEqual(зовн["evidence_strength"], "HIGH")
        # Переносимість — ТРЕТЯ річ, окрема від сили.
        self.assertEqual(зовн["transferability"]["state"], "LIMITED_TRANSFER")
        self.assertTrue(внутр["origin_does_not_set_the_strength"])
        self.assertTrue(м["origin_is_not_strength"])

    def test_незгода_показується_а_не_усереднюється(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.2,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            світове={"ratio_alternative_over_recorded": 0.8,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        self.assertTrue(м["origins_disagree"])
        self.assertIn("not averaged", м["disagreement_resolution"])
        self.assertFalse(м["averaged"])
        self.assertTrue(м["largest_uah_was_not_chosen"])
        self.assertTrue(м["unfavourable_evidence_was_not_hidden"])
        # ОБА числа лишаються видимими, з протилежними знаками.
        self.assertLess(м["past"][D1.ВНУТРІШНІЙ]["signed_t_ha"], 0)
        self.assertGreater(м["past"][D1.ЗОВНІШНІЙ]["signed_t_ha"], 0)

    def test_межа_джерела_не_стає_числом_клітини(self):
        м = self.матриця(світове={
            "status": D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ, "detection_bound_t_ha": 0.96,
            "ratio_alternative_over_recorded": None,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        к = м["past"][D1.ЗОВНІШНІЙ]
        self.assertIsNone(к["signed_t_ha"])
        self.assertEqual(к["why_absent"], D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertEqual(к["detection_bound_t_ha"], 0.96)
        self.assertTrue(к["undetected_is_not_zero"])

    def test_генотип_не_постачає_нормі_числа(self):
        """Тепер це вірно ЗА ПОБУДОВОЮ, а не за ворітною перевіркою.

        Раніше майбутня клітина бралась зі сценарію НАПРЯМУ, і питання
        «чия це складова» було справжнім. Тепер кожне походження рахує
        своє майбутнє з власного відношення норми, тому генотипове
        число фізично не має куди зайти.
        """
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            сценарій={"d1_component": Н.ГЕНОТИП,
                      "signed_conditional_delta_y": 1.08,
                      "evidence": {"evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ}})
        self.assertTrue(
            м["forward_is_computed_per_origin_not_from_the_direction_winner"])
        self.assertEqual(м["direction_level_scenario_owner_component"],
                         Н.ГЕНОТИП)
        self.assertTrue(
            м["the_genotype_neither_hides_nor_supplies_the_rate_number"])
        # Майбутнє норми — з ВЛАСНОГО відношення 1.1 на 10 т/га, тобто
        # +1.0, а НЕ генотипові 1.08.
        вн = м["future"][D1.ВНУТРІШНІЙ]
        self.assertAlmostEqual(вн["signed_t_ha"], 1.0, places=6)
        self.assertNotAlmostEqual(вн["signed_t_ha"], 1.08, places=6)
        self.assertTrue(
            вн["computed_from_this_origin_not_from_the_direction_winner"])

    def test_негативне_майбутнє_походження_зберігає_спад(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 0.85,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ})
        вн = м["future"][D1.ВНУТРІШНІЙ]
        self.assertAlmostEqual(вн["signed_t_ha"], -1.5, places=6)
        self.assertAlmostEqual(вн["possible_negative_signed_downside_t_ha"],
                               -1.5, places=6)
        self.assertEqual(вн["positive_prospective_gross_opportunity_t_ha"],
                         0.0)
        self.assertEqual(вн["scenario_direction"],
                         "ALTERNATIVE_WOULD_GIVE_LESS")
        self.assertFalse(вн["is_a_proven_predictive_model"])
        self.assertTrue(вн["downside_must_not_be_shown_as_a_gain"])
        # Зовнішня клітина порожня з НАЗВАНОЮ причиною свого походження.
        зовн = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNone(зовн["signed_t_ha"])
        self.assertIn("no ratio of its own", зовн["why_absent"])

    def test_ОБА_майбутні_походження_видимі_навіть_із_протилежними_знаками(self):
        """Те, чого вимагав координатор: два незалежні прочитання.

        Раніше обидві клітини підводились до ОДНОГО сценарію-переможця,
        і друге походження лишалось порожнім навіть маючи власне
        придатне відношення. Дві клітини на одному переможці — не два
        незалежно доказані прочитання.
        """
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.2,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
                      "strength": "LOW"},
            світове={"ratio_alternative_over_recorded": 0.8,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС,
                     "strength": "HIGH",
                     "transferability": {"state": "LIMITED_TRANSFER"}})
        вн, зовн = м["future"][D1.ВНУТРІШНІЙ], м["future"][D1.ЗОВНІШНІЙ]
        # ОБИДВІ несуть число, і знаки протилежні.
        self.assertAlmostEqual(вн["signed_t_ha"], 2.0, places=6)
        self.assertAlmostEqual(зовн["signed_t_ha"], -2.0, places=6)
        self.assertGreater(вн["signed_t_ha"], 0)
        self.assertLess(зовн["signed_t_ha"], 0)
        # Нічого не усереднено й не складено.
        self.assertFalse(м["averaged"])
        self.assertFalse(м["cells_are_summable"])
        self.assertEqual(м["filled_cell_count"], 4)
        # Сила й переносимість лишаються своїми в кожній клітині.
        self.assertEqual(вн["evidence_strength"], "LOW")
        self.assertEqual(зовн["evidence_strength"], "HIGH")
        self.assertEqual(зовн["transferability"]["state"], "LIMITED_TRANSFER")
        self.assertTrue(м["forward_origins_are_independently_evidenced"])

    def test_локальна_асоціація_НЕ_дає_майбутньої_гривні(self):
        """LOW спостережна асоціація не підвищується до відгуку дії."""
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.2,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            світове={"ratio_alternative_over_recorded": 1.2,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        читання = м["forward_readings"]
        лок = читання[D1.ВНУТРІШНІЙ]
        світ = читання[D1.ЗОВНІШНІЙ]
        self.assertIsNone(лок["positive_prospective_gross_uah_per_ha"])
        self.assertFalse(лок["is_a_source_qualified_response_model"])
        self.assertIn("грошова оцінка цього внутрішнього сценарію не погоджена",
                      лок["money_withheld_because"])
        self.assertTrue(лок[
            "exploratory_local_association_not_a_response_model"])
        # Джерельна модель гривню дає, бо за нею стоїть провенанс.
        self.assertIsNotNone(світ["positive_prospective_gross_uah_per_ha"])
        self.assertTrue(світ["is_a_source_qualified_response_model"])
        self.assertIsNone(світ["money_withheld_because"])

    # ── ОДНЕ РІШЕННЯ ПРО ГРОШІ НА КОЖНУ ВИХІДНУ КЛІТИНУ ─────────────
    #
    # Тест вище дивився лише у `forward_readings`, тобто у ПІДПОЛЕ, яке
    # чесно відмовляло. А вихідна клітина множила знакове число на ціну
    # безумовно, щойно ворота придатні, й несла `signed_uah_per_ha`
    # поруч із текстом «майбутню гривню з цього не рахуємо». CI був
    # зелений, бо ніхто не дивився на КІНЦЕВУ клітину.
    #
    # Нижче перевіряється саме вона.

    def test_вихідна_майбутня_клітина_не_оцінює_локальну_асоціацію(self):
        """LOW локальне майбутнє не має гривні В САМІЙ КЛІТИНІ."""
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.2,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            світове={"ratio_alternative_over_recorded": 1.2,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        лок = м["future"][D1.ВНУТРІШНІЙ]
        # Знак лишається: число не стирається, стирається лише ціна.
        self.assertIsNotNone(лок["signed_t_ha"])
        self.assertIsNone(лок["signed_uah_per_ha"])
        self.assertIsNone(лок["positive_prospective_gross_uah_per_ha"])
        self.assertTrue(лок["money_withheld_because"])
        self.assertTrue(лок["money_decision_is_taken_once_for_the_whole_cell"])
        # Жодне грошове поле клітини не несе числа, коли названо заборону.
        for ключ, значення in лок.items():
            if ключ.endswith("uah_per_ha"):
                self.assertIsNone(значення, ключ)
        # Джерельна переносна модель оцінюється, і це не послаблено.
        світ = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNotNone(світ["signed_t_ha"])
        self.assertIsNotNone(світ["signed_uah_per_ha"])
        self.assertIsNone(світ["money_withheld_because"])

    def test_вихідна_клітина_не_суперечить_власному_тексту(self):
        """Гривня й названа заборона не можуть стояти разом НІДЕ."""
        варіанти = (
            {"ratio_alternative_over_recorded": 1.2,
             "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            {"ratio_alternative_over_recorded": 0.8,
             "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            {"ratio_alternative_over_recorded": 1.2,
             "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС},
            {"ratio_alternative_over_recorded": 0.8,
             "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС},
        )
        for джерело in варіанти:
            for ворота in (ЦІНА, БЕЗ_ЦІНИ):
                норма = {"subtype": Н.ГУСТОТА,
                         "local_match": dict(джерело),
                         "transfer_match": dict(джерело)}
                м = D1.дві_на_дві(норма, знак(), КОНТЕКСТ, ворота,
                                  {"signed_t_ha": None}, {})
                for полюс in ("past", "future"):
                    for о, к in м[полюс].items():
                        with self.subTest(полюс=полюс, о=о,
                                          клас=джерело["evidence_class"],
                                          ціна=ворота["state"]):
                            self.assertIn("money_withheld_because", к)
                            if к["money_withheld_because"]:
                                self.assertIsNone(к["signed_uah_per_ha"])
                            if к["signed_uah_per_ha"] is not None:
                                self.assertIsNone(
                                    к["money_withheld_because"])
                                self.assertTrue(ворота["eligible"])

    def test_обидва_знаки_майбутнього_оцінюються_від_джерельної_моделі(self):
        """Переносна модель несе і плюс, і мінус — з тією самою ціною."""
        плюс = self.матриця(світове={
            "ratio_alternative_over_recorded": 1.2,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})["future"][D1.ЗОВНІШНІЙ]
        мінус = self.матриця(світове={
            "ratio_alternative_over_recorded": 0.8,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})["future"][D1.ЗОВНІШНІЙ]
        self.assertGreater(float(плюс["signed_t_ha"]), 0)
        self.assertLess(float(мінус["signed_t_ha"]), 0)
        self.assertGreater(float(плюс["signed_uah_per_ha"]), 0)
        self.assertLess(float(мінус["signed_uah_per_ha"]), 0)
        # Мінус НЕ подається валовим зиском.
        self.assertIsNone(мінус["positive_prospective_gross_uah_per_ha"])
        self.assertTrue(мінус["downside_must_not_be_shown_as_a_gain"])

    def test_без_ціни_майбутня_клітина_лишається_без_гривні(self):
        норма = {"subtype": Н.ГУСТОТА, "local_match": {},
                 "transfer_match": {
                     "ratio_alternative_over_recorded": 1.2,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС}}
        м = D1.дві_на_дві(норма, знак(), КОНТЕКСТ, БЕЗ_ЦІНИ,
                          {"signed_t_ha": None}, {})
        к = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNotNone(к["signed_t_ha"])
        self.assertIsNone(к["signed_uah_per_ha"])
        self.assertTrue(к["money_withheld_because"])

    def test_історична_діагностична_гривня_не_знеструмлена(self):
        """Минуле оцінюється як було: виправлення стосується майбутнього."""
        м = self.матриця(локальне={
            "ratio_alternative_over_recorded": 1.2,
            "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ})
        минуле = м["past"][D1.ВНУТРІШНІЙ]
        self.assertIsNotNone(минуле["signed_t_ha"])
        self.assertIsNotNone(минуле["signed_uah_per_ha"])
        self.assertIsNone(минуле["money_withheld_because"])
        self.assertIsNotNone(
            м["signed_practice_contrast_of_the_rate"]["signed_uah_per_ha"])

    def test_межа_джерела_не_дає_майбутнього_числа(self):
        м = self.матриця(світове={
            "status": D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ, "detection_bound_t_ha": 0.96,
            "ratio_alternative_over_recorded": None,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        читання = м["forward_readings"][D1.ЗОВНІШНІЙ]
        self.assertEqual(читання["state"], D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ)
        self.assertIsNone(читання["signed_conditional_delta_y"])
        self.assertEqual(читання["detection_bound_t_ha"], 0.96)
        self.assertTrue(читання["undetected_is_not_zero"])

    def test_ліворуч_НЕ_втрати(self):
        м = self.матриця()
        self.assertEqual(м["pole_labels_uk"][D1.МИНУЛЕ], "Минулі результати")
        self.assertEqual(м["pole_labels_uk"][D1.МАЙБУТНЄ],
                         "Майбутні можливості й ризики")
        self.assertNotEqual(м["pole_labels_uk"][D1.МИНУЛЕ], "Втрати")
        self.assertIn("avoided-loss", м["left_pole_is_not_called_losses_because"])

    def test_клітина_несе_те_що_робить_число_перевірюваним(self):
        м = self.матриця(локальне={"ratio_alternative_over_recorded": 1.1,
                                   "local_coverage": {"n": 4, "N": 5}})
        к = м["past"][D1.ВНУТРІШНІЙ]
        for ключ in ("origin_type", "pole", "evidence_class",
                     "evidence_strength", "transferability", "grain",
                     "coverage_n_of_n", "treatment_versus_control", "source",
                     "applicability", "uncertainty", "data_state",
                     "model_version", "evidence_registry_version",
                     "price_gate_state"):
            self.assertIn(ключ, к, ключ)
        self.assertEqual(к["grain"], "FIELD_CROP_SEASON")
        self.assertEqual(к["coverage_n_of_n"], {"n": 4, "N": 5})

    def test_контраст_норми_це_НЕ_контраст_напряму(self):
        """Друга підміна того самого роду, і вона теж закрита.

        Контраст практики НАПРЯМУ стоїть на складовій, яка напрям веде,
        а на справжніх даних це майже завжди генотип. Покласти його в
        матрицю НОРМИ означало б показати генотипове число як нормове.
        """
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ})
        свій = м["signed_practice_contrast_of_the_rate"]
        напрям = м["direction_level_practice_contrast"]
        self.assertTrue(свій["is_the_rate_own_number_not_the_directions"])
        self.assertTrue(напрям["is_not_the_rate_number"])
        # Норма дала відношення 1.1 на 10 т/га → власний контраст −1.0.
        self.assertAlmostEqual(свій["signed_t_ha"], -1.0, places=6)
        self.assertEqual(свій["signed_uah_per_ha"], "-1000.00")

    def test_без_свого_відношення_норма_не_позичає_число(self):
        м = self.матриця(локальне={}, світове={})
        свій = м["signed_practice_contrast_of_the_rate"]
        self.assertIsNone(свій["signed_t_ha"])
        self.assertIsNone(свій["signed_uah_per_ha"])
        self.assertIn("no ratio of its own", свій["why_absent"])

    def test_межа_норми_не_дає_їй_контрасту(self):
        м = self.матриця(світове={
            "status": D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            "ratio_alternative_over_recorded": None,
            "detection_bound_t_ha": 0.96})
        self.assertIsNone(
            м["signed_practice_contrast_of_the_rate"]["signed_t_ha"])

    def test_зведення_норми_не_містить_генотипового_числа(self):
        """Головна межа після зауваження координатора."""
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            сценарій={"d1_component": Н.ГЕНОТИП,
                      "signed_conditional_delta_y": 1.08,
                      "evidence": {"evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ}})
        зв = м["rate_summary"]
        self.assertTrue(зв["contains_no_genotype_number"])
        # Минуле норми -1.0 і майбутнє +1.0 — ОБА з власного відношення
        # норми 1.1, а не генотипові 1.08. Знаки протилежні, бо це два
        # різні питання: внесок записаної практики проти приросту від
        # переходу на альтернативу.
        self.assertAlmostEqual(зв["signed_past_t_ha"], -1.0, places=6)
        self.assertAlmostEqual(зв["signed_future_t_ha"], 1.0, places=6)
        self.assertNotAlmostEqual(зв["signed_future_t_ha"], 1.08, places=6)
        self.assertEqual(зв["signed_future_by_origin"][D1.ЗОВНІШНІЙ], None)
        # Контраст напряму стоїть поруч ЛИШЕ щоб сказати, що він не нормовий.
        нп = м["direction_level_practice_contrast"]
        self.assertTrue(нп["shown_here_only_to_say_it_is_NOT_the_rate_number"])
        self.assertTrue(нп["must_not_be_a_d1_headline_number"])

    def test_порожнє_зведення_норми_не_підмінюється_генотипом(self):
        м = self.матриця(
            сценарій={"d1_component": Н.ГЕНОТИП,
                      "signed_conditional_delta_y": 2.5,
                      "evidence": {"evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ}})
        зв = м["rate_summary"]
        self.assertIsNone(зв["signed_past_t_ha"])
        self.assertIsNone(зв["signed_future_t_ha"])
        self.assertTrue(зв["contains_no_genotype_number"])

    def test_реалізовано_саме_для_норми(self):
        м = self.матриця()
        self.assertEqual(м["implemented_for"], Н.ГУСТОТА)
        self.assertTrue(м["other_directions_unchanged"])


# ── 6 · КАНДИДАТ-ВТРАТА Y4 ЛИШИВСЯ ЯК БУВ ───────────────────────────────

class ІсторичнийКандидатНеЗмінився(unittest.TestCase):

    def test_сприятливий_вибір_і_далі_нуль_у_конверті_Y4(self):
        """Це НЕ регресія: у конверті Y4 сприятливий вибір — не втрата."""
        і = D1.історичний(вибір(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ), знак())
        self.assertEqual(і["status"], D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertEqual(і["effect_t_ha"], 0.0)
        self.assertFalse(і["favorable_practice_counted_as_loss"])
        # А КОРИСТЬ тепер видно в окремому потоці, не замість цього нуля.
        к = контраст(0.9, стан=D1.ЗАПИСАНЕ_КРАЩЕ)
        self.assertGreater(к["signed_t_ha"], 0)

    def test_мінус_у_конверті_Y4_і_далі_обмежений_стелею(self):
        і = D1.історичний(вибір(1.9), знак())
        self.assertAlmostEqual(і["effect_t_ha"], 3.0, places=6)   # стеля 3.0
        self.assertAlmostEqual(і["unbounded_effect_t_ha"], 9.0, places=6)
        self.assertTrue(і["bounded_by_the_y4_envelope"])
        # Той самий випадок у контрасті практики НЕ обрізаний.
        self.assertAlmostEqual(контраст(1.9)["signed_t_ha"], -9.0, places=6)


# ── 7 · НА СПРАВЖНЬОМУ СИНТЕТИЧНОМУ ГОСПОДАРСТВІ ────────────────────────

class НаПовномуПрогоні(unittest.TestCase):

    def прогін(self):
        import importlib.util
        шлях = КОРІНЬ / "перевірки" / "d1_гібрид_норма.py"
        spec = importlib.util.spec_from_file_location("ff_d1_суміжний", шлях)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        return м

    def test_обидва_блоки_доїжджають_до_payload_і_до_екрана(self):
        м = self.прогін()
        r = м.d1(м.ПОЛІССЯ, "PL-01")
        self.assertIn("signed_practice_contrast", r)
        self.assertIn("rate_bipolar_2x2", r)
        о = м.ОЦ.гібрид(м.ціль(м.ПОЛІССЯ, "PL-01"), м.згорток(м.ПОЛІССЯ))
        self.assertIsNotNone(о.components["rate_bipolar_2x2"])
        self.assertIsNotNone(о.components["signed_practice_contrast"])

    def test_на_реальному_виборі_генотип_не_живить_норму(self):
        м = self.прогін()
        r = м.d1(м.ПОЛІССЯ, "PL-01")
        матриця = r["rate_bipolar_2x2"]
        # Напрям веде генотип, і майбутнє норми рахується ВЛАСНИМИ
        # складовими норми, тому генотипове число сюда не заходить.
        self.assertEqual(r["direction_level_selection"]["selected"]["subtype"],
                         Н.ГЕНОТИП)
        self.assertTrue(матриця[
            "forward_is_computed_per_origin_not_from_the_direction_winner"])
        генотипове = r["components"]["gene"][
            "ratio_alternative_over_recorded"]
        self.assertIsNotNone(генотипове)
        for к in матриця["future"].values():
            self.assertTrue(к[
                "computed_from_this_origin_not_from_the_direction_winner"])

    def test_канонічні_числа_цілі_після_додавання_потоку(self):
        м = self.прогін()
        r = м.d1(м.ПОЛІССЯ, "PL-01")
        і = r["historical_diagnostic"]
        self.assertFalse(і["NOT_P2_BOOKING"] is False)
        self.assertFalse(і["is_strict_historical_attribution"])
        self.assertFalse(і["reduces_p2_unattributed"])
        self.assertFalse(і["changes_the_attainable_reference"])
        п = r["signed_practice_contrast"]
        self.assertFalse(п["adds_to_the_canonical_historical_value"])
        self.assertFalse(п["summable_with_any_other_stream"])
        # Недобір Y4 у двох блоках той самий.
        self.assertEqual(п["y4_shortfall_t_ha"], і["y4_shortfall_t_ha"])


# ── ЧОТИРИ НЕЗАЛЕЖНІ КЛІТИНИ · ОБОВʼЯЗКОВІ ТЕСТИ ВЛАСНИКА ─────────────
#
# Уточнення Власника 2026-10-11: експертна крива НИЗЬКОЇ доказовості
# живе у ЗОВНІШНЬОМУ походженні цієї самої 2×2 і НІКОЛИ не копіюється у
# внутрішнє. Кожен тест нижче — один із перелічених Власником випадків
# (а)–(ж).

ЕКСПЕРТ = {
    # Норма ПОЗА довідкою умов: минуле читання відʼємне (чого нормі не
    # вистачило), майбутнє без окремого контекстного доказу невідоме.
    "state": Н.ВИЩЕ_ДОВІДКИ,
    "suitability": Н.ВИЩЕ_ДОВІДКИ,
    "why_this_verdict": "the recorded rate lies ABOVE the condition "
                        "reference and the model holds a deficit there",
    "model_id": "xm.maize.rate_response.v1",
    "model_version": "1.8.0",
    "evidence_strength": "LOW",
    "uncertainty_kind": Н.ЕКСПЕРТНА_ЧУТЛИВІСТЬ,
    "model_rate_basis": "SOWN_SEEDS_PER_HA",
    "comparator": "THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM",
    "why_this_comparator_is_credible_here": "the band the named source "
                                            "recommends for this stratum",
    "condition_reference_low": 60000,
    "condition_reference_high": 86485,
    "condition_reference_unit": "SOWN_SEEDS_PER_HA",
    "reference_edge_compared_against": 86485.0,
    "signed_delta_y_t_ha": -0.15,
    "signed_delta_y_low_t_ha": -0.21,
    "signed_delta_y_high_t_ha": -0.09,
    "forward_opportunity_signed_delta_y_t_ha": None,
    "forward_numeric_state": "FUTURE_NUMERIC_UNKNOWN",
    "why_future_is_not_independently_validated": (
        "історична кара не є окремим відгуком наступного сезону"),
    "sensitivity_signed_delta_y_t_ha": -0.65,
    "expert_modelled_conditional_gross_uah_per_ha": None,
    "money_stream": "EXPERT_MODELLED_CONDITIONAL_GROSS",
    "expert_parameters": [{"parameter": "precipitation_threshold_mm",
                           "value": 300, "anchored_on": "expert boundary"}],
}

# Норма ВСЕРЕДИНІ довідки: присуд є, числа немає, і це НЕ нуль.
ЕКСПЕРТ_ПРИДАТНА = {
    "state": Н.ПРИДАТНА,
    "suitability": Н.ПРИДАТНА,
    "why_this_verdict": "the recorded rate lies inside the condition "
                        "reference, so the rate is not what held this "
                        "season back. No positive amount is claimed",
    "model_id": "xm.maize.rate_response.v1",
    "model_version": "1.8.0",
    "evidence_strength": "LOW",
    "uncertainty_kind": Н.ЕКСПЕРТНА_ЧУТЛИВІСТЬ,
    "model_rate_basis": "SOWN_SEEDS_PER_HA",
    "comparator": "THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM",
    "condition_reference_low": 60000,
    "condition_reference_high": 86485,
    "condition_reference_unit": "SOWN_SEEDS_PER_HA",
    "signed_delta_y_t_ha": None,
    "forward_opportunity_signed_delta_y_t_ha": None,
    "no_quantified_credit_is_defensible": True,
    "this_is_not_a_zero_effect": True,
    "a_suitable_rate_is_a_finding_not_a_missing_value": True,
    "why_no_number": "a suitable rate earns no quantified credit",
}


class ЧотириКлітиниНезалежні(unittest.TestCase):

    def матриця(self, локальне=None, світове=None, експертний=None,
                ворота=None):
        норма = {"subtype": Н.ГУСТОТА,
                 "local_match": локальне or {},
                 "transfer_match": світове or {}}
        return D1.дві_на_дві(норма, знак(), КОНТЕКСТ, ворота or ЦІНА,
                             {"signed_t_ha": None}, {},
                             експертний=експертний, internal_future=qualified_future_for_matrix(локальне))

    # ── (а) внутрішнє минуле ЧИСЛОМ і зовнішнє минуле ІНШИМ числом ──
    def test_а_обидва_минулі_походження_дають_РІЗНІ_числа(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            світове={"ratio_alternative_over_recorded": 1.3,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        внутр = м["past"][D1.ВНУТРІШНІЙ]["signed_t_ha"]
        зовн = м["past"][D1.ЗОВНІШНІЙ]["signed_t_ha"]
        self.assertIsNotNone(внутр)
        self.assertIsNotNone(зовн)
        self.assertNotEqual(внутр, зовн)
        self.assertEqual(м["past"][D1.ЗОВНІШНІЙ]["computed_from"],
                         D1.ДЖЕРЕЛО_ОПУБЛІКОВАНЕ)

    # ── (б) історичний штраф не заповнює зовнішнє майбутнє ──────────
    def test_б_експертне_минуле_не_копіюється_у_майбутнє(self):
        м = self.матриця(експертний=ЕКСПЕРТ)
        внутр = м["future"][D1.ВНУТРІШНІЙ]
        зовн = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNone(внутр["signed_t_ha"])
        self.assertTrue(внутр["why_absent"])
        self.assertEqual(м["past"][D1.ЗОВНІШНІЙ]["signed_t_ha"], -0.15)
        self.assertIsNone(зовн["signed_t_ha"])
        self.assertIsNone(зовн["computed_from"])
        self.assertIn("історична кара не є", зовн["why_absent"])

    def test_б3_окремо_підтверджений_майбутній_відгук_може_заповнити_клітину(self):
        окремий = dict(ЕКСПЕРТ,
                      forward_opportunity_signed_delta_y_t_ha=0.12,
                      forward_numeric_state="FUTURE_RESPONSE_SOURCE_QUALIFIED",
                      expert_modelled_conditional_gross_uah_per_ha="1020.00")
        м = self.матриця(експертний=окремий)
        зовн = м["future"][D1.ЗОВНІШНІЙ]
        self.assertEqual(зовн["signed_t_ha"], 0.12)
        self.assertEqual(зовн["computed_from"], D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ)
        self.assertEqual(зовн["evidence_class"], Н.ЕКСПЕРТНА_МОДЕЛЬ)

    def test_б2_експертна_крива_НІКОЛИ_не_заходить_у_внутрішнє(self):
        """Найважливіша межа уточнення Власника."""
        м = self.матриця(експертний=ЕКСПЕРТ)
        for полюс in ("past", "future"):
            клітина = м[полюс][D1.ВНУТРІШНІЙ]
            self.assertIsNone(клітина["signed_t_ha"], полюс)
            self.assertNotEqual(клітина.get("computed_from"),
                                D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ, полюс)
            self.assertNotEqual(клітина.get("evidence_class"),
                                Н.ЕКСПЕРТНА_МОДЕЛЬ, полюс)

    # ── (в) ДВА справді доказані РІЗНІ майбутні значення походжень ───
    def test_в_два_майбутні_походження_мають_власні_різні_числа(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.05,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            світове={"ratio_alternative_over_recorded": 1.25,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС})
        внутр = м["future"][D1.ВНУТРІШНІЙ]
        зовн = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNotNone(внутр["signed_t_ha"])
        self.assertIsNotNone(зовн["signed_t_ha"])
        self.assertNotEqual(внутр["signed_t_ha"], зовн["signed_t_ha"])
        # Опубліковане старше за експертне навіть коли експертне є.
        м2 = self.матриця(
            світове={"ratio_alternative_over_recorded": 1.25,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС},
            експертний=ЕКСПЕРТ)
        self.assertEqual(м2["future"][D1.ЗОВНІШНІЙ]["computed_from"],
                         D1.ДЖЕРЕЛО_ОПУБЛІКОВАНЕ)
        self.assertNotEqual(м2["future"][D1.ЗОВНІШНІЙ]["signed_t_ha"], 0.15)

    # ── (г) ПРОТИЛЕЖНІ ЗНАКИ й різна впевненість ────────────────────
    def test_г_протилежні_знаки_показуються_а_не_усереднюються(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 0.8,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
                      "strength": "LOW"},
            світове={"ratio_alternative_over_recorded": 1.3,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС,
                     "strength": "MODERATE"})
        внутр = м["past"][D1.ВНУТРІШНІЙ]
        зовн = м["past"][D1.ЗОВНІШНІЙ]
        self.assertLess(внутр["signed_t_ha"] * зовн["signed_t_ha"], 0)
        self.assertTrue(м["origins_disagree"])
        self.assertFalse(м["averaged"])
        self.assertTrue(м["largest_uah_was_not_chosen"])
        self.assertTrue(м["unfavourable_evidence_was_not_hidden"])
        # ПОХОДЖЕННЯ НЕ ВИЗНАЧАЄ СИЛУ.
        self.assertEqual(внутр["evidence_strength"], "LOW")
        self.assertEqual(зовн["evidence_strength"], "MODERATE")
        self.assertTrue(внутр["origin_does_not_set_the_strength"])

    def test_г2_внутрішнє_не_є_автоматично_сильним(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ,
                      "strength": "LOW"},
            світове={"ratio_alternative_over_recorded": 1.1,
                     "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС,
                     "strength": "HIGH"})
        self.assertEqual(м["past"][D1.ВНУТРІШНІЙ]["evidence_strength"], "LOW")
        self.assertEqual(м["past"][D1.ЗОВНІШНІЙ]["evidence_strength"], "HIGH")

    # ── (д) немає джерела І немає ціни ──────────────────────────────
    def test_д_без_майбутнього_доказу_й_ціни_порожні_тонни_і_гривня(self):
        м = self.матриця(експертний=ЕКСПЕРТ, ворота=БЕЗ_ЦІНИ)
        зовн = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNone(зовн["signed_t_ha"])
        self.assertIsNone(зовн["signed_uah_per_ha"])
        self.assertTrue(зовн["why_absent"])
        # А без жодного джерела взагалі — чотири названі відсутності.
        порожня = self.матриця()
        for полюс in ("past", "future"):
            for к in порожня[полюс].values():
                self.assertIsNone(к["signed_t_ha"])
                self.assertTrue(к["why_absent"]
                                or к.get(
                                    "why_the_expert_model_did_not_fill_this_"
                                    "cell"))

    # ── (е) ненульовий контраст ГЕНОТИПУ не входить у дитину норми ──
    def test_е_генотипове_число_не_стає_нормовим(self):
        практика = {"signed_t_ha": 2.169, "signed_uah_per_ha": "18436.50",
                    "comparator": {"component": Н.ГЕНОТИП},
                    "label": "genotype", "stream": "SIGNED_PRACTICE_CONTRAST"}
        норма = {"subtype": Н.ГУСТОТА, "local_match": {}, "transfer_match": {}}
        м = D1.дві_на_дві(норма, знак(), КОНТЕКСТ, ЦІНА, практика, {},
                          експертний=ЕКСПЕРТ)
        напряму = м["direction_level_practice_contrast"]
        self.assertEqual(напряму["rests_on_component"], Н.ГЕНОТИП)
        self.assertTrue(напряму["is_not_the_rate_number"])
        свій = м["signed_practice_contrast_of_the_rate"]
        self.assertIsNone(свій["signed_t_ha"])
        self.assertTrue(свій["is_the_rate_own_number_not_the_directions"])
        # Жодна клітина не несе генотипового числа.
        for полюс in ("past", "future"):
            for к in м[полюс].values():
                self.assertNotEqual(к["signed_t_ha"], 2.169)

    # ── (ж) нічого не сумується й не успадковується молча ───────────
    def test_ж_клітини_не_сумуються_й_не_успадковуються(self):
        м = self.матриця(
            локальне={"ratio_alternative_over_recorded": 1.1,
                      "evidence_class": D1.ЛОКАЛЬНА_АСОЦІАЦІЯ},
            експертний=ЕКСПЕРТ)
        self.assertFalse(м["cells_are_summable"])
        self.assertFalse(м["poles_are_summable"])
        self.assertFalse(м["origins_are_summable"])
        # Внутрішнє минуле має власне число, зовнішнє — власне експертне.
        внутр = м["past"][D1.ВНУТРІШНІЙ]["signed_t_ha"]
        зовн = м["past"][D1.ЗОВНІШНІЙ]["signed_t_ha"]
        self.assertIsNotNone(внутр)
        self.assertEqual(зовн, -0.15)
        self.assertNotEqual(внутр, зовн)
        # Внутрішнє майбутнє НЕ успадковує зовнішнє експертне.
        self.assertNotEqual(м["future"][D1.ВНУТРІШНІЙ].get("computed_from"),
                            D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ)

    # ── МЕЖА ВИЯВЛЕННЯ ЛИШАЄТЬСЯ ВИДИМОЮ В ТІЙ САМІЙ КЛІТИНІ ────────
    def test_межа_видима_разом_з_експертним_числом(self):
        м = self.матриця(світове={
            "status": D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            "detection_bound_t_ha": 0.96,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС,
            "equivalence": Н.ЕКВІВАЛЕНТНІСТЬ_НЕ_ДОВЕДЕНА},
            експертний=ЕКСПЕРТ)
        к = м["past"][D1.ЗОВНІШНІЙ]
        self.assertEqual(к["signed_t_ha"], -0.15)
        self.assertEqual(к["computed_from"], D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ)
        self.assertEqual(к["detection_bound_t_ha"], 0.96)
        self.assertTrue(к["source_reported_only_a_detection_bound"])
        self.assertTrue(к["undetected_is_not_zero"])
        self.assertFalse(
            к["expert_estimate_exceeds_the_source_detection_bound"])

    def test_експертна_оцінка_понад_межу_НАЗВАНА(self):
        великий = dict(ЕКСПЕРТ, signed_delta_y_t_ha=1.5)
        м = self.матриця(світове={
            "status": D1.НЕ_ВИЯВЛЕНО_ЕФЕКТУ,
            "detection_bound_t_ha": 0.96,
            "evidence_class": D1.СВІТОВИЙ_ПЕРЕНОС},
            експертний=великий)
        к = м["past"][D1.ЗОВНІШНІЙ]
        self.assertTrue(
            к["expert_estimate_exceeds_the_source_detection_bound"])

    # ── ІСТОРИЧНЕ ЕКСПЕРТНЕ ЧИТАННЯ — НЕ ДОВЕДЕНА ПРИЧИНА ───────────
    def test_історичне_експертне_це_неканонічний_контрфакт(self):
        м = self.матриця(експертний=ЕКСПЕРТ)
        к = м["past"][D1.ЗОВНІШНІЙ]
        self.assertTrue(к[
            "is_a_noncanonical_hypothetical_diagnostic_counterfactual"])
        self.assertFalse(к["is_a_proven_historical_cause"])
        self.assertFalse(к["is_accepted_y4_or_p2_money"])

    def test_вигідний_плюс_НЕ_народжується_з_вибору_краю(self):
        """Протилежність старого тесту · координатор #6108302230 §3.

        Раніше минула клітина була невідʼємною ЗА ПОБУДОВОЮ: вона
        порівнювала записану норму з власним оптимумом кривої, тому
        плюс виходив завжди. Координатор прямо заборонив народжувати
        вигідну суму автоматичним вибором свідомо гіршого краю, і цей
        тест стереже саме заборону, а не колишню властивість.
        """
        м = self.матриця(експертний=ЕКСПЕРТ)
        for полюс in ("past", "future"):
            к = м[полюс][D1.ЗОВНІШНІЙ]
            # Старої властивості не лишилось ні сліду.
            self.assertNotIn(
                "comparison_toward_the_optimum_is_non_negative_by_"
                "construction", {к: v for к, v in к.items() if v}, полюс)
        # МИНУЛЕ відʼємне: це те, чого записаній нормі не вистачило.
        минуле = м["past"][D1.ЗОВНІШНІЙ]
        self.assertLess(минуле["signed_t_ha"], 0)
        self.assertTrue(минуле[
            "no_opposite_endpoint_was_chosen_to_manufacture_a_positive"])
        self.assertTrue(
            минуле["signed_reading_is_what_the_recorded_rate_fell_short_by"])
        self.assertIn("condition reference",
                      минуле["why_this_number_is_negative"])
        # Майбутнє без окремої опори невідоме; плюс не виникає з мінуса.
        майбутнє = м["future"][D1.ЗОВНІШНІЙ]
        self.assertIsNone(майбутнє["signed_t_ha"])
        self.assertIn("історична кара не є", майбутнє["why_absent"])
        # Чутливість лишилась, але підписана як чутливість.
        self.assertLess(минуле["sensitivity_signed_t_ha"], 0)
        self.assertTrue(минуле[
            "sensitivity_is_a_labelled_reading_not_the_finding"])

    def test_придатна_норма_це_ВІДПОВІДЬ_а_не_порожнеча(self):
        """Координатор §3 · придатність і нуль не одне й те саме."""
        м = self.матриця(експертний=ЕКСПЕРТ_ПРИДАТНА)
        for полюс in ("past", "future"):
            к = м[полюс][D1.ЗОВНІШНІЙ]
            self.assertIsNone(к["signed_t_ha"], полюс)
            self.assertEqual(к["rate_suitability"], Н.ПРИДАТНА, полюс)
            self.assertTrue(к["why_this_verdict"], полюс)
            self.assertTrue(к["no_quantified_credit_is_defensible"], полюс)
            self.assertTrue(к["this_is_not_a_zero_effect"], полюс)
            self.assertTrue(
                к["a_suitable_rate_is_a_finding_not_a_missing_value"], полюс)
            # Довідка умов видна навіть там, де числа немає.
            self.assertEqual(к["condition_reference_low"], 60000, полюс)
            self.assertEqual(к["condition_reference_high"], 86485, полюс)

    def test_компаратор_оголошений_ДО_знака(self):
        """Координатор §3 · особа компаратора передує вибору знака."""
        м = self.матриця(експертний=ЕКСПЕРТ)
        for полюс in ("past", "future"):
            к = м[полюс][D1.ЗОВНІШНІЙ]
            self.assertEqual(к["comparator"],
                             "THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM",
                             полюс)
            self.assertTrue(к["why_this_comparator_is_credible_here"], полюс)
            self.assertEqual(к["condition_reference_unit"],
                             "SOWN_SEEDS_PER_HA", полюс)

    def test_відʼємний_спад_не_обрізаний_і_не_зиск(self):
        окремий = dict(ЕКСПЕРТ,
                      forward_numeric_state="FUTURE_RESPONSE_SOURCE_QUALIFIED",
                      forward_opportunity_signed_delta_y_t_ha=-0.12)
        м = self.матриця(експертний=окремий)
        к = м["future"][D1.ЗОВНІШНІЙ]
        self.assertEqual(к["signed_t_ha"], -0.12)
        self.assertTrue(к["a_negative_scenario_was_not_clipped_to_zero"])
        self.assertTrue(к["downside_must_not_be_shown_as_a_gain"])


class ОднаПравдаПроГрошіВКлітині(unittest.TestCase):
    """Одне рішення про гривню знімає ВСІ грошові ключі клітини.

    ЗНАЙДЕНО ВЛАСНОЮ ПЕРЕВІРКОЮ, не за завданням. `_гроші_клітинки`
    забирав `signed_uah_per_ha`, бо клітина не є джерельною переносною
    моделлю відгуку, — а та сама клітина далі несла
    `positive_prospective_gross_uah_per_ha`, бо це число приходило з
    читання прямо, мимо рішення. Клітина одночасно казала «майбутньої
    гривні з цього не рахуємо» і показувала гривню. Під активним UI
    читач побачив би саме число.
    """

    def ворота(self):
        return {"eligible": True, "price_uah_t": "7000", "state": "VALUED",
                "crop": "SYNTHETIC", "price_class": "MARKET_REFERENCE"}

    def клітина_без_джерельної_моделі(self, **інше):
        return D1._клітинка(
            D1.ЗОВНІШНІЙ, D1.МАЙБУТНЄ, {}, 0.28, self.ворота(),
            positive_prospective_gross_uah_per_ha="1960.00",
            positive_prospective_gross_opportunity_t_ha=0.28,
            is_a_source_qualified_response_model=None,
            money_stream="EXPERT_MODELLED_CONDITIONAL_GROSS",
            computed_from=D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ, **інше)

    def test_жоден_грошовий_ключ_не_переживає_відмову(self):
        к = self.клітина_без_джерельної_моделі()
        self.assertIsNone(к["signed_uah_per_ha"])
        self.assertIsNone(к["positive_prospective_gross_uah_per_ha"])
        self.assertIsNone(к["money_stream"])
        self.assertTrue(к["money_withheld_because"])
        self.assertTrue(
            к["one_decision_clears_every_money_key_not_just_one"])

    def test_знято_саме_перелічено_а_не_тихо(self):
        к = self.клітина_без_джерельної_моделі()
        self.assertEqual(к["money_keys_cleared_by_the_single_decision"],
                         ["money_stream",
                          "positive_prospective_gross_uah_per_ha"])
        self.assertIn("два протилежні твердження",
                      к["why_those_money_keys_were_cleared"])

    def test_ТОННИ_лишаються_бо_це_інше_твердження(self):
        """Фізична величина й її оцінка — різні речі.

        Забрати тонни разом із гривнею означало б сказати, що й
        можливості немає. Відмовлено саме в ОЦІНЦІ.
        """
        к = self.клітина_без_джерельної_моделі()
        self.assertEqual(к["positive_prospective_gross_opportunity_t_ha"],
                         0.28)
        self.assertEqual(к["signed_t_ha"], 0.28)

    def test_жодне_число_що_закінчується_на_uah_не_вціліло(self):
        """Перебір іде по ІМЕНІ, тому майбутній ключ теж не обійде."""
        к = self.клітина_без_джерельної_моделі(
            some_future_total_uah_per_ha="4242.00")
        self.assertIsNone(к["some_future_total_uah_per_ha"])
        self.assertIn("some_future_total_uah_per_ha",
                      к["money_keys_cleared_by_the_single_decision"])

    def test_із_джерельною_моделлю_гривня_лишається(self):
        """Інакше перевірка стерегла б просто «ніколи не платити»."""
        к = D1._клітинка(
            D1.ЗОВНІШНІЙ, D1.МАЙБУТНЄ, {}, 0.28, self.ворота(),
            positive_prospective_gross_uah_per_ha="1960.00",
            is_a_source_qualified_response_model=True,
            computed_from=D1.ДЖЕРЕЛО_ЕКСПЕРТНЕ)
        self.assertEqual(к["signed_uah_per_ha"], "1960.00")
        self.assertEqual(к["positive_prospective_gross_uah_per_ha"],
                         "1960.00")
        self.assertIsNone(к["money_withheld_because"])

    def test_минуле_не_зачеплене(self):
        """Історична діагностична гривня така, як була."""
        к = D1._клітинка(D1.ЗОВНІШНІЙ, D1.МИНУЛЕ, {}, -0.28, self.ворота())
        self.assertEqual(к["signed_uah_per_ha"], "-1960.00")
        self.assertIsNone(к["money_withheld_because"])


class МайбутнєЧислоНеПрогноз(unittest.TestCase):
    """Дзеркало минулого не оголошується підтвердженим прогнозом."""

    def нижче_довідки(self):
        """Поле-сезон, який СПРАВДІ дає майбутнє число.

        Тут перевіряється тільки арифметика СИНТЕТИЧНОЇ кривої. У
        виробничому реєстрі перенесення її соняшникового знака заборонене
        через протилежні напрямки в джерелі; окрема сторожа перевіряє цю
        заборону. Тест не може видавати цей приклад за реальний присуд.
        """
        from app.core.напрями import норма_відгук as НВ
        from app.core.напрями import наука as Н
        from unittest import mock
        оригінал = Н.експертні_моделі

        def синтетичні_моделі(група, тип):
            return [dict(рядок, rate_misfit_applicability_gate=None)
                    for рядок in оригінал(група, тип)]

        with mock.patch.object(Н, "експертні_моделі",
                               side_effect=синтетичні_моделі):
            r = НВ.оцінити(
                "Соняшник",
                {"seasonal_climate": {"precipitation_mm": 420.0},
                 "soil_context": {"CEC_cmol_kg": 15.0,
                                  "organic_matter": 3.0}},
                {"value": 45000.0, "unit_class": "SEEDS_PER_HA",
                 "unit_text": "45 тис. нас./га"},
                {"actual_yield_t_ha": 3.0},
                {"eligible": False, "state": "NO_PRICE", "crop": "x"}, 1.2)
        self.assertIsNotNone(r.get("forward_numeric_state"),
                             "проба мусить давати майбутнє число")
        return r

    def test_стан_майбутнього_числа_НАЗВАНИЙ(self):
        from app.core.напрями import норма_відгук as НВ
        self.assertEqual(НВ.МАЙБУТНЄ_НЕВІДОМЕ, "FUTURE_NUMERIC_UNKNOWN")

    def test_відповідь_не_видає_дзеркало_за_майбутню_оцінку(self):
        from app.core.напрями import норма_відгук as НВ
        r = self.нижче_довідки()
        self.assertEqual(r["forward_numeric_state"], НВ.МАЙБУТНЄ_НЕВІДОМЕ)
        self.assertEqual(r["forward_magnitude_origin"],
                         НВ.МАЙБУТНЄ_БЕЗ_ОКРЕМОГО_ВІДГУКУ)
        self.assertFalse(r["is_an_independently_validated_future_response"])
        self.assertFalse(r["is_a_source_qualified_response_model"])
        self.assertTrue(r["no_forecast_is_implied_by_the_forward_reading"])
        self.assertIn("історична кара не є",
                      r["why_future_is_not_independently_validated"])

    def test_історична_кара_не_стає_майбутнім_числом(self):
        from app.core.напрями import норма_відгук as НВ
        r = self.нижче_довідки()
        self.assertGreater(abs(r["signed_delta_y_t_ha"]), 0)
        self.assertIsNone(r["forward_opportunity_signed_delta_y_t_ha"])
        self.assertIsNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertFalse(r[
            "the_past_penalty_and_the_forward_opportunity_are_one_magnitude_read_twice"])
        self.assertTrue(r["they_must_never_be_summed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
