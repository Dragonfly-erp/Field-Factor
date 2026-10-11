# -*- coding: utf-8 -*-
"""Сторожі ЕКСПЕРТНОЇ моделі відгуку норми висіву.

Owner GO 2026-10-11 дозволив числа від експертної кривої. Кожен тест
тут стереже одну межу цього дозволу: роль окрема, припущення видимі,
одиниці не переводяться, опора не продовжується, нуль розрахований
відрізняється від невідомого, обидва боки існують, і ні P2, ні
канонічні гроші, ні припис сівалці з цього шару не виходять.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import наука as Н            # noqa: E402
from app.core.напрями import норма_відгук as НВ    # noqa: E402

ЦІНА = {"eligible": True, "price_uah_t": "8500.00", "state": "VALUED"}
БЕЗ_ЦІНИ = {"eligible": False, "state": "NO_PRICE_RECORD_FOR_THIS_CROP"}
ВОЛОГО = {"seasonal_climate": {"precipitation_mm": 440.0},
          "soil_context": {"CEC_cmol_kg": 14.6, "organic_matter": 2.9}}
СУХО = {"seasonal_climate": {"precipitation_mm": 180.0}, "soil_context": {}}
БЕЗ_ОПАДІВ = {"seasonal_climate": {}, "soil_context": {}}
ЗНАК = {"actual_yield_t_ha": 8.4}
ВІСІМ = ("maize", "sunflower", "winter_oilseed_rape", "winter_wheat",
         "soybean", "winter_rye", "field_pea", "buckwheat")


def норма(значення, клас="THOUSAND_SEEDS_PER_HA"):
    return {"value": значення, "unit_class": клас, "unit_text": "тис/га"}


def оцінка(культура, значення, клас="THOUSAND_SEEDS_PER_HA",
           контекст=None, знак=None, ворота=None, y4=1.71):
    return НВ.оцінити(культура, контекст or ВОЛОГО, норма(значення, клас),
                      знак or ЗНАК, ворота or ЦІНА, y4)


class РольОкрема(unittest.TestCase):

    def test_реєстр_чистий(self):
        self.assertEqual(Н.перевірити(), [])

    def test_усі_вісім_культур_мають_модель(self):
        for група in ВІСІМ:
            with self.subTest(група=група):
                self.assertTrue(Н.експертні_моделі(група, Н.ГУСТОТА), група)

    def test_експертна_модель_не_є_виконуваним_записом(self):
        """Найважливіша межа: вона не проходить воротами виміру."""
        for група in ВІСІМ:
            для = Н.експертні_моделі(група)[0]
            self.assertEqual(для["role"], Н.ЕКСПЕРТНА_МОДЕЛЬ)
            self.assertNotEqual(для["role"], Н.ВИКОНУВАНИЙ)
            self.assertEqual(для["evidence_strength"], "LOW")
            ефект = для.get("effect") or {}
            self.assertIsNone(ефект.get("ratio_treatment_over_control"))

    def test_підбір_виконуваних_записів_її_не_бачить(self):
        """Підбір за контекстом не має права взяти експертну криву."""
        for група in ВІСІМ:
            for з in Н.експертні_моделі(група):
                self.assertNotEqual(з.get("role"), Н.ВИКОНУВАНИЙ)

    def test_кожне_припущення_має_якір(self):
        for група in ВІСІМ:
            м = Н.експертні_моделі(група)[0]["expert_model"]
            for страта in м["strata"]:
                if страта.get("state"):
                    self.assertTrue(страта.get("why"))
                    continue
                self.assertTrue(страта["expert_parameters"])
                for п in страта["expert_parameters"]:
                    self.assertTrue(п["parameter"])
                    self.assertTrue(п["anchored_on"])

    def test_кожен_якір_каже_чого_він_НЕ_доводить(self):
        for група in ВІСІМ:
            for я in Н.експертні_моделі(група)[0]["source_anchors"]:
                self.assertTrue(я.get("doi") or я.get("url"))
                self.assertTrue(я["what_it_establishes"])
                self.assertTrue(я["what_it_does_not_establish"])

    def test_чутливість_не_довірчий_інтервал(self):
        for група in ВІСІМ:
            ч = Н.експертні_моделі(група)[0]["expert_model"]["sensitivity"]
            self.assertEqual(ч["uncertainty_kind"], Н.ЕКСПЕРТНА_ЧУТЛИВІСТЬ)
            self.assertTrue(ч["multipliers_are_expert_assumptions"])
            self.assertLessEqual(ч["low"], ч["central"])
            self.assertLessEqual(ч["central"], ч["high"])

    def test_пʼять_заборон_оголошені_в_кожній_моделі(self):
        for група in ВІСІМ:
            заб = set(Н.експертні_моделі(група)[0]["may_never_produce"])
            for обовʼязкова in ("HISTORICAL_PROVEN_CAUSE", "P2_BOOKING",
                                "CANONICAL_HISTORICAL_MONEY",
                                "A_SEEDER_PRESCRIPTION",
                                "RETURN_ON_INVESTMENT"):
                self.assertIn(обовʼязкова, заб)

    def test_смуга_відокремлена_від_відгуку(self):
        for група in ВІСІМ:
            м = Н.експертні_моделі(група)[0]["expert_model"]
            self.assertTrue(м["band_is_a_recommendation_anchor_not_a_response"])
            смуга = м["indicative_band"]
            self.assertTrue(смуга["is_a_recommendation_anchor"])
            self.assertFalse(смуга["is_not_a_proven_optimum_for_this_farm"]
                             is not True)
            self.assertTrue(смуга["produces_no_yield_and_no_money_on_its_own"])


class ФормаКривої(unittest.TestCase):

    СТРАТА = {"optimum_rate": 80000, "deficit_below_optimum": 0.2,
              "deficit_above_optimum": 0.1, "support_low": 40000,
              "support_high": 100000}

    def test_оптимум_це_одиниця(self):
        self.assertAlmostEqual(
            Н.відносний_урожай(self.СТРАТА, 80000), 1.0, places=9)

    def test_обидва_боки_падають(self):
        нижче = Н.відносний_урожай(self.СТРАТА, 40000)
        вище = Н.відносний_урожай(self.СТРАТА, 100000)
        self.assertLess(нижче, 1.0)
        self.assertLess(вище, 1.0)
        # Боки НЕЗАЛЕЖНІ: тут нижній дефіцит удвічі більший.
        self.assertLess(нижче, вище)

    def test_плато_це_нульовий_дефіцит(self):
        плато = dict(self.СТРАТА, deficit_above_optimum=0.0)
        self.assertAlmostEqual(
            Н.відносний_урожай(плато, 100000), 1.0, places=9)

    def test_за_опорою_крива_не_продовжується(self):
        """Поза опорою значення ПРИТИСКАЄТЬСЯ до краю, а не екстраполюється."""
        край = Н.відносний_урожай(self.СТРАТА, 100000)
        далеко = Н.відносний_урожай(self.СТРАТА, 500000)
        self.assertAlmostEqual(край, далеко, places=9)


class ОдиниціНеПереводяться(unittest.TestCase):

    def test_маса_не_стає_насінинами(self):
        for культура in ("Пшениця озима", "Соя", "Горох", "Жито озиме"):
            r = оцінка(культура, 220.0, "KG_PER_HA")
            self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ)
            self.assertIsNone(r.get("signed_delta_y_t_ha"))
            self.assertIn("Thousand-seed weight", r["why"])
            self.assertTrue(r["what_would_unblock_it"])

    def test_тисячі_насінин_це_ті_самі_насінини(self):
        """Масштаб 1000 законний: він не міняє виміряної РЕЧІ."""
        основа, число = НВ._основа(норма(75.0))
        self.assertEqual(основа, "SOWN_SEEDS_PER_HA")
        self.assertEqual(число, 75000.0)

    def test_рослини_не_стають_посіяним(self):
        основа, _ = НВ._основа(норма(60.0, "ESTABLISHED_PLANTS_PER_HA"))
        self.assertEqual(основа, "ESTABLISHED_PLANTS_PER_HA")
        r = оцінка("Кукурудза на зерно", 60.0, "ESTABLISHED_PLANTS_PER_HA")
        self.assertEqual(r["state"], Н.ОДИНИЦЯ_НЕ_ТА)

    def test_поза_опорою_числа_немає(self):
        r = оцінка("Соняшник", 73.7)
        self.assertEqual(r["state"], Н.ПОЗА_ОПОРОЮ_МОДЕЛІ)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))


class ОбидваБокиНаСправжніхМежах(unittest.TestCase):

    def test_недосів_і_пересів_дають_різні_напрями_зміни(self):
        нижче = оцінка("Соняшник", 50.9)
        вище = оцінка("Соняшник", 68.0)
        self.assertEqual(нижче["required_change_direction"],
                         "INCREASE_TOWARD_THE_MODEL_OPTIMUM")
        self.assertEqual(вище["required_change_direction"],
                         "DECREASE_TOWARD_THE_MODEL_OPTIMUM")

    def test_перше_читання_невідʼємне_і_це_сказано(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertGreaterEqual(r["signed_delta_y_t_ha"], 0.0)
        self.assertTrue(r[
            "comparison_toward_the_optimum_is_non_negative_by_construction"])
        self.assertIn("property of the COMPARISON",
                      r["why_that_comparison_cannot_be_negative"])

    def test_друге_читання_відʼємне(self):
        """Без нього екран казав би «будь-яка зміна норми додає врожай»."""
        for культура, значення in (("Кукурудза на зерно", 75.0),
                                   ("Соняшник", 50.9),
                                   ("Соняшник", 68.0),
                                   ("Ріпак озимий", 399.0),
                                   ("Ріпак озимий", 639.0)):
            with self.subTest(культура=культура, норма=значення):
                r = оцінка(культура, значення)
                спад = r["opposite_direction_signed_delta_y_t_ha"]
                self.assertIsNotNone(спад)
                self.assertLess(спад, 0.0)
                self.assertTrue(r["opposite_direction_is_a_separate_statement"])

    def test_знак_переживає_масштабування_на_урожай(self):
        r = оцінка("Соняшник", 68.0)
        self.assertEqual(r["baseline_yield_t_ha"], 8.4)
        self.assertTrue(r["baseline_is_the_measured_y0_not_an_assumption"])
        self.assertAlmostEqual(r["signed_delta_y_t_ha"],
                               8.4 * r["relative_central"], places=5)


class НульРозрахованийНеНевідомий(unittest.TestCase):

    def test_норма_на_оптимумі_дає_РОЗРАХОВАНИЙ_нуль(self):
        r = оцінка("Соняшник", 55.0)
        self.assertEqual(r["state"], НВ.НОРМА_НА_ОПТИМУМІ)
        self.assertEqual(r["signed_delta_y_t_ha"], 0.0)
        self.assertTrue(r["recorded_rate_is_at_the_model_optimum"])
        self.assertTrue(r["a_model_supported_zero_is_not_an_unknown"])

    def test_суха_страта_дає_МЕЖУ_а_не_нуль(self):
        r = оцінка("Кукурудза на зерно", 75.0, контекст=СУХО)
        self.assertEqual(r["state"], Н.СТРАТА_БЕЗ_ЕФЕКТУ)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        self.assertTrue(r["undetected_is_not_zero"])
        self.assertTrue(r["no_optimum_is_invented_for_a_no_effect_stratum"])

    def test_без_опадів_страта_не_підходить_за_замовчуванням(self):
        r = оцінка("Кукурудза на зерно", 75.0, контекст=БЕЗ_ОПАДІВ)
        self.assertEqual(r["state"], Н.СТРАТУ_НЕ_ВИЗНАЧЕНО)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))

    def test_без_врожаю_відносне_є_а_тонн_немає(self):
        r = оцінка("Кукурудза на зерно", 75.0,
                   знак={"actual_yield_t_ha": None})
        self.assertEqual(r["state"], НВ.БЕЗ_ВРОЖАЮ)
        self.assertIsNotNone(r["relative_central"])
        self.assertIsNone(r.get("signed_delta_y_t_ha"))

    def test_без_норми_історія_не_вигадується(self):
        r = НВ.оцінити("Гречка", ВОЛОГО, норма(None, None), ЗНАК, ЦІНА, None)
        self.assertEqual(r["state"], НВ.БЕЗ_НОРМИ)
        self.assertTrue(r["no_historical_rate_is_invented"])


class РізніУмовиРізнийВідгук(unittest.TestCase):

    def test_опади_змінюють_відповідь_де_модель_це_підтримує(self):
        волого = оцінка("Кукурудза на зерно", 75.0, контекст=ВОЛОГО)
        сухо = оцінка("Кукурудза на зерно", 75.0, контекст=СУХО)
        self.assertEqual(волого["state"], НВ.ОЦІНЕНО)
        self.assertEqual(сухо["state"], Н.СТРАТА_БЕЗ_ЕФЕКТУ)
        self.assertNotEqual(волого["stratum_id"], сухо["stratum_id"])

    def test_ЄКО_й_органіка_прочитані_але_не_множник(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        умови = r["conditions_read"]
        self.assertEqual(умови["cation_exchange_capacity"], 14.6)
        self.assertEqual(умови["organic_matter_percent"], 2.9)
        self.assertTrue(умови[
            "no_stratum_in_this_library_uses_exchange_capacity_as_a_slope"])

    def test_відсутня_ЄКО_не_стає_нулем_і_не_викидає_поле(self):
        r = оцінка("Кукурудза на зерно", 75.0, контекст={
            "seasonal_climate": {"precipitation_mm": 440.0},
            "soil_context": {}})
        self.assertEqual(r["state"], НВ.ОЦІНЕНО)
        self.assertIsNone(r["conditions_read"]["cation_exchange_capacity"])


class ГрошіТипізованіОкремо(unittest.TestCase):

    def test_умовна_валова_гривня_підписана_модельованою(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(r["money_stream"], "EXPERT_MODELLED_CONDITIONAL_GROSS")
        self.assertTrue(r["money_is_modelled_not_proven"])
        self.assertIsNotNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertFalse(r["is_canonical_envelope_money"])
        self.assertFalse(r["is_a_p2_booking"])
        self.assertFalse(r["is_a_return_on_investment"])
        self.assertFalse(r["summable_with_any_other_stream"])

    def test_без_ціни_тонни_лишаються_гривня_ні(self):
        r = оцінка("Кукурудза на зерно", 75.0, ворота=БЕЗ_ЦІНИ)
        self.assertIsNotNone(r["signed_delta_y_t_ha"])
        self.assertIsNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertTrue(r["money_withheld_because"])

    def test_відʼємне_не_оцінюється_як_зиск(self):
        """Спад лишається спадом і не стає валовою гривнею."""
        r = оцінка("Соняшник", 68.0)
        self.assertLess(r["opposite_direction_signed_delta_y_t_ha"], 0)
        self.assertTrue(r["downside_must_not_be_shown_as_a_gain"])
        self.assertTrue(r["a_negative_response_was_not_clipped_to_zero"])

    def test_нічого_не_обіцяє_як_доведену_причину(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertFalse(r["is_a_historical_proven_cause"])
        self.assertFalse(r["is_a_seeder_prescription"])
        self.assertTrue(r["is_an_expert_model_not_a_measurement"])
        self.assertTrue(r["alternative_is_the_model_optimum_not_a_prescription"])

    def test_межа_Y4_видна_коли_є(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(r["y4_shortfall_t_ha"], 1.71)
        self.assertLessEqual(r["bounded_by_the_y4_shortfall_when_available"],
                             1.71)

    def test_підпис_клієнта_один_для_всього_шару(self):
        for культура, значення in (("Кукурудза на зерно", 75.0),
                                   ("Соняшник", 55.0),
                                   ("Пшениця озима", 220.0)):
            клас = "KG_PER_HA" if культура == "Пшениця озима" else \
                "THOUSAND_SEEDS_PER_HA"
            r = оцінка(культура, значення, клас)
            self.assertEqual(r["client_label_uk"], НВ.ПІДПИС)


class ДовідкаВЗаписанійОдиниці(unittest.TestCase):
    """GO §C · названа відмова І довідка в тій самій одиниці поруч.

    Межа цього класу вся в одному: довідка мусить бути ВИДНОЮ й мусить
    бути НЕЗДАТНОЮ дати число. Рекомендація, яка тихо обростає кривою,
    перестає бути рекомендацією.
    """

    def test_роль_окрема_і_реєстр_придатний(self):
        self.assertIn(Н.ДОВІДКОВА_СМУГА, Н.РОЛІ)
        self.assertNotEqual(Н.ДОВІДКОВА_СМУГА, Н.ЕКСПЕРТНА_МОДЕЛЬ)
        self.assertEqual(Н.перевірити(), [])

    def test_смуга_повертається_лише_у_СВОЇЙ_одиниці(self):
        self.assertTrue(Н.довідкові_смуги("winter_wheat", "SOWN_KG_PER_HA"))
        # Та сама культура в іншій одиниці — НІЧОГО. Перевідного правила
        # немає, і «схожа» одиниця тут саме те, з чого народилось би ТКВ.
        for чужа in ("SOWN_SEEDS_PER_HA", "ESTABLISHED_PLANTS_PER_SQ_M",
                     "PURE_LIVE_SEEDS_PER_SQ_M"):
            self.assertEqual(
                Н.довідкові_смуги("winter_wheat", чужа), [], чужа)

    def test_маса_без_ТКВ_несе_і_відмову_і_довідку(self):
        r = оцінка("Пшениця озима", 220.0, "KG_PER_HA")
        self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        self.assertTrue(r["a_conditional_band_in_the_recorded_unit_is_shown"])
        д = r["rate_reference_in_the_recorded_unit"]
        self.assertEqual(д["state"],
                         "RATE_REFERENCE_IN_THE_RECORDED_UNIT_SHOWN")
        self.assertEqual(д["band_unit"], "SOWN_KG_PER_HA")
        self.assertEqual((д["band_low"], д["band_high"]), (140, 200))

    def test_довідка_НЕ_дає_ні_тонн_ні_гривень_ні_оптимуму(self):
        д = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA", 220.0)
        for ключ in ("produces_no_yield_response", "produces_no_money",
                     "is_not_a_proven_optimum", "is_not_a_response_model",
                     "is_not_a_seeder_prescription",
                     "unit_is_never_converted"):
            self.assertTrue(д[ключ], ключ)
        # І жодного числового відгуку в самому блоці довідки.
        for заборонене in ("signed_delta_y_t_ha", "relative_central",
                           "optimum_rate", "sensitivity_multipliers",
                           "expert_modelled_conditional_gross_uah_per_ha"):
            self.assertNotIn(заборонене, д, заборонене)

    def test_місце_записаного_числа_це_не_присуд(self):
        нижче = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA", 120.0)
        всередині = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA", 180.0)
        вище = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA", 270.0)
        self.assertEqual(нижче["where_the_recorded_rate_sits"],
                         "RECORDED_RATE_IS_BELOW_THE_ADVISORY_BAND")
        self.assertEqual(всередині["where_the_recorded_rate_sits"],
                         "RECORDED_RATE_IS_INSIDE_THE_ADVISORY_BAND")
        self.assertEqual(вище["where_the_recorded_rate_sits"],
                         "RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND")
        for д in (нижче, всередині, вище):
            self.assertTrue(д["sitting_outside_the_band_is_not_a_proven_loss"])
            self.assertTrue(д["sitting_inside_the_band_is_not_a_proven_gain"])

    def test_без_записаного_числа_місця_немає_і_це_не_нуль(self):
        д = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA")
        self.assertIsNone(д["where_the_recorded_rate_sits"])

    def test_де_довідки_немає_стоїть_НАЗВАНА_відсутність(self):
        # Соя, горох і жито записані масою, але довідкової смуги в масі
        # для них не оголошено: сучасні рекомендації для цих культур
        # публікуються в НАСІНИНАХ. Смуга тут не вигадується.
        for група in ("soybean", "field_pea", "winter_rye"):
            д = НВ.довідка(група, "SOWN_KG_PER_HA", 200.0)
            self.assertEqual(д["state"], Н.БЕЗ_ДОВІДКИ, група)
            self.assertTrue(д["why"], група)
            self.assertNotIn("band_low", д, група)
            self.assertTrue(д["produces_no_money"], група)

    def test_відмова_не_скасована_довідкою(self):
        """Довідка стоїть ПОРУЧ, а не замість названої відмови."""
        r = оцінка("Пшениця озима", 220.0, "KG_PER_HA")
        self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ)
        self.assertIn("thousand-seed weight", " ".join(
            r["what_would_unblock_it"]))
        self.assertIsNone(r.get("expert_modelled_conditional_gross_uah_per_ha"))
        self.assertFalse(r["is_a_p2_booking"])
        self.assertFalse(r["is_canonical_envelope_money"])

    def test_жоден_запис_довідки_не_несе_машинерії_відгуку(self):
        """Ворота ролі суворі у ЗВОРОТНИЙ бік — і це перевіряється."""
        дані = Н.реєстр()
        смуги = [з for з in дані["records"]
                 if з["role"] == Н.ДОВІДКОВА_СМУГА]
        self.assertTrue(смуги)
        for з in смуги:
            self.assertIsNone(з.get("expert_model"), з["evidence_id"])
            self.assertIsNone((з.get("effect") or {}).get(
                "ratio_treatment_over_control"), з["evidence_id"])
            self.assertEqual(з["evidence_strength"], "LOW")
            self.assertIn("A_SIGNED_CONDITIONAL_DELTA_Y_IN_T_PER_HA",
                          з["may_never_produce"], з["evidence_id"])
            for я in з["source_anchors"]:
                self.assertTrue(я["what_it_establishes"])
                self.assertTrue(я["what_it_does_not_establish"])

    def test_ворота_валять_довідку_що_прикидається_моделлю(self):
        """Зламана фікстура мусить ВПАСТИ, інакше ворота декоративні."""
        дані = Н.реєстр()
        зразок = next(з for з in дані["records"]
                      if з["role"] == Н.ДОВІДКОВА_СМУГА)
        for ламати in ("produces_no_yield_response", "produces_no_money",
                       "is_not_a_proven_optimum", "unit_is_never_converted"):
            зламаний = dict(зразок)
            зламаний["reference_band"] = {
                к: v for к, v in зразок["reference_band"].items()
                if к != ламати}
            self.assertTrue(
                Н._перевірити_довідкову_смугу("зламаний", зламаний), ламати)
        # Довідка з експертною моделлю всередині — теж провал.
        зламаний = dict(зразок, expert_model={"shape": "parabola"})
        проблеми = Н._перевірити_довідкову_смугу("зламаний", зламаний)
        self.assertIn("RATE_REFERENCE_MUST_NOT_CARRY_AN_EXPERT_MODEL",
                      [п["problem"] for п in проблеми])
        # І смуга навиворіт.
        зламаний = dict(зразок)
        зламаний["reference_band"] = dict(зразок["reference_band"],
                                          low=300, high=100)
        self.assertIn("RATE_REFERENCE_BAND_IS_NOT_ASCENDING",
                      [п["problem"] for п in
                       Н._перевірити_довідкову_смугу("зламаний", зламаний)])


if __name__ == "__main__":
    unittest.main(verbosity=2)
