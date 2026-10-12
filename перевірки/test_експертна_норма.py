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
from unittest import mock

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


def json_копія(об):
    """Глибока копія через JSON · ламати можна лише копію."""
    import json
    return json.loads(json.dumps(об))


def норма(значення, клас="THOUSAND_SEEDS_PER_HA"):
    return {"value": значення, "unit_class": клас, "unit_text": "тис/га"}


def оцінка(культура, значення, клас="THOUSAND_SEEDS_PER_HA",
           контекст=None, знак=None, ворота=None, y4=1.71):
    # Старі перевірки форми кривої використовують соняшник як СИНТЕТИЧНУ
    # криву. Виробничий запис тепер має окремі ворота джерельного конфлікту;
    # для тесту арифметики знімаємо лише ці ворота на локальній копії
    # запису. Дійсні ворота перевіряє окремий тест нижче.
    if культура == "Соняшник":
        оригінал = Н.експертні_моделі

        def синтетичні_моделі(група, тип):
            рядки = оригінал(група, тип)
            return [dict(рядок, rate_misfit_applicability_gate=None)
                    for рядок in рядки]

        with mock.patch.object(Н, "експертні_моделі",
                               side_effect=синтетичні_моделі):
            return НВ.оцінити(культура, контекст or ВОЛОГО,
                              норма(значення, клас), знак or ЗНАК,
                              ворота or ЦІНА, y4)
    return НВ.оцінити(культура, контекст or ВОЛОГО, норма(значення, клас),
                      знак or ЗНАК, ворота or ЦІНА, y4)


class ДжерельнийКонфліктСоняшнику(unittest.TestCase):
    def test_реальна_модель_не_називає_67_тис_завеликою_нормою(self):
        r = НВ.оцінити("Соняшник", ВОЛОГО, норма(67.0), ЗНАК, ЦІНА)
        self.assertEqual(r["state"], НВ.ДЖЕРЕЛО_НЕ_ВИЗНАЧАЄ_НАПРЯМУ)
        self.assertEqual(r["suitability"], НВ.НЕ_ОЦІНЮВАНА)
        self.assertIsNone(r["signed_delta_y_t_ha"])
        self.assertIsNone(r["forward_opportunity_signed_delta_y_t_ha"])
        self.assertIsNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertTrue(r["this_is_not_a_zero_effect"])

    def test_відсутня_норма_лишається_відсутньою_нормою(self):
        r = НВ.оцінити("Соняшник", ВОЛОГО, {}, ЗНАК, ЦІНА)
        self.assertEqual(r["state"], НВ.БЕЗ_НОРМИ)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))


def читання_бібліотеки(відповідь):
    """Присуд ЕКСПЕРТНОЇ БІБЛІОТЕКИ, де б він не стояв.

    Для кукурудзи й озимого ріпаку головний `suitability` оголошує
    канонічна книга (`FF-D1-SEED-MATRIX/1.0`): вона — єдиний авторитет
    норми цих двох культур. Читання бібліотеки нікуди не зникло — воно
    живе в названому полі поруч, бо `D25` дозволяє кілька НЕЗАЛЕЖНИХ
    читань і забороняє їх складати.

    Перевірки в цьому файлі стережуть властивості САМОЇ БІБЛІОТЕКИ,
    тому читають її присуд, а не книжковий. Те, що книга перекриває
    головне поле, стережуть перевірки у `test_норма_книга.py`.
    """
    if відповідь.get("crop_is_governed_by_the_canonical_workbook"):
        return відповідь["expert_library_suitability"]
    return відповідь["suitability"]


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
        """Намір той самий: розкид НЕ є довірчим інтервалом.

        Родів тепер два. Експертна трійка визнає себе припущенням;
        трійка, похідна зі СПОСТЕРЕЖЕНОГО розкиду джерела, визнає себе
        похідною. Обидва роди однаково заперечують довірчий інтервал, і
        саме це тут і перевіряється — а не одне конкретне ім'я роду.
        """
        for група in ВІСІМ:
            м = Н.експертні_моделі(група)[0]["expert_model"]
            ч = м["sensitivity"]
            self.assertIn(ч["uncertainty_kind"], Н.РОДИ_ЧУТЛИВОСТІ, група)
            self.assertTrue(
                ч["a_sensitivity_span_is_not_a_confidence_interval"], група)
            if ч["uncertainty_kind"] == Н.СПОСТЕРЕЖЕНИЙ_РОЗКИД:
                self.assertTrue(
                    ч["multipliers_are_derived_from_the_observed_spread"],
                    група)
            else:
                self.assertTrue(ч["multipliers_are_expert_assumptions"], група)
            # Порядок обов'язковий, КРІМ випадку, коли сама страта
            # показує, що спостережена огортаюча перетинає нуль.
            перетин = any(
                (с.get("observed_signed_envelope_at_the_top_arm") or {})
                .get("envelope_crosses_zero") is True
                for с in (м.get("strata") or ()))
            if not перетин:
                self.assertLessEqual(ч["low"], ч["central"], група)
                self.assertLessEqual(ч["central"], ч["high"], група)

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
        """Перевіряється СУТЬ, а не текст причини.

        Перша редакція шукала фразу «Thousand-seed weight» у `why`.
        Після дозволу Власника §5 причина стала конкретнішою — вона
        тепер називає похідний ІНТЕРВАЛ і те, чому він не дає права на
        число. Текст змінився, межа ні: маса не стає кількістю, число
        не зʼявляється, відмова НАЗВАНА.
        """
        for культура in ("Пшениця озима", "Соя", "Горох", "Жито озиме"):
            r = оцінка(культура, 220.0, "KG_PER_HA")
            self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ, культура)
            self.assertIsNone(r.get("signed_delta_y_t_ha"), культура)
            self.assertTrue(r["why"], культура)
            self.assertTrue(r["what_would_unblock_it"], культура)
            # Записане лишилось масою, і це сказано.
            self.assertEqual(r["recorded_rate_basis"], "SOWN_KG_PER_HA",
                             культура)
            self.assertTrue(r["recorded_mass_is_kept_as_recorded"], культура)
            # Похідне перетворення, якщо воно взагалі відбулось, права
            # на число не дало й виміром себе не назвало.
            d = r["derived_count_from_mass"]
            self.assertNotEqual(d["state"], НВ.ПОХІДНЕ_В_ОПОРІ, культура)
            self.assertFalse(d["is_a_measured_seed_count"], культура)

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


class ПрисудПроЗаписануНорму(unittest.TestCase):
    """Головне питання Власника, а не калькулятор «що якби».

    «Ми посіяли 80. Ми НЕ хочемо оцінити, що було б при 65 тисячах. …
    це правильно чи неправильно. Чи втратив він, чи заробив.»
    """

    def test_всередині_смуги_єдиного_числа_НЕМА_а_є_названі_пари(self):
        """Приймання Власника, пункт 3 · контроль обґрунтовується до знака.

        Попередня редакція сама призначала `B := A` для КОЖНОЇ норми
        всередині смуги й писала отриманий нуль як ефект. Вироджена
        пара дає нуль тотожно, тому це було твердження не про норму, а
        про те, що шар сам вибрав порівняння, яке нічого не порівнює.

        Тепер верхнє число порожнє НАВМИСНЕ, бо єдиної обґрунтованої
        альтернативи немає, а кожна НАЗВАНА альтернатива несе власний
        ефект.
        """
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(r["state"], НВ.ПРИДАТНА)
        self.assertIsNone(r["signed_delta_y_t_ha"])
        self.assertIn("ЄДИНОЇ обґрунтованої", r["why_no_single_number"])
        self.assertTrue(r["this_is_not_a_zero_effect"])
        пари = r["numeric_effects_by_named_alternative"]
        self.assertGreaterEqual(len(пари), 3)
        self.assertTrue(r["alternatives_were_named_before_any_sign"])
        self.assertTrue(r["no_alternative_was_filtered_by_its_sign"])
        self.assertTrue(r["no_universal_control_is_chosen_for_this_crop"])

    def test_якісний_присуд_відділений_від_числа(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(r["qualitative_verdict"],
                         "RATE_IS_INSIDE_THE_SOURCE_RECOMMENDED_BAND")
        # Кукурудза — саме той випадок, де смуга Є рекомендацією
        # джерела, тому присуд придатності тут законний.
        self.assertEqual(r["condition_reference_kind"],
                         Н.РЕКОМЕНДОВАНА_СМУГА)
        self.assertTrue(r["agronomic_reference"]["exists"])
        self.assertTrue(r["agronomic_reference"]["justification"])
        self.assertTrue(
            r["no_shortfall_is_attributed_to_the_rate_decision"])
        self.assertTrue(r["the_qualitative_verdict_is_not_a_number"])
        # Якісний висновок Є, числа НЕМА — і це не суперечність.
        self.assertIsNone(r["signed_delta_y_t_ha"])

    def test_КОЖНА_названа_пара_несе_підставу_й_стан(self):
        пари = оцінка("Кукурудза на зерно",
                      75.0)["numeric_effects_by_named_alternative"]
        for п in пари:
            self.assertTrue(п["alternative"], п)
            self.assertTrue(п["why_this_alternative_is_named"], п)
            self.assertTrue(п["alternative_applicability"], п)
            self.assertTrue(п["named_before_any_sign"], п)
            self.assertTrue(п["state"], п)
            self.assertFalse(п["is_not_a_proven_optimum_for_this_farm"]
                             is not True)

    def test_перелік_пар_НЕ_залежить_від_того_що_вийшло(self):
        """Правильність контролю доводить ПІДСТАВА, не набір знаків.

        ЩО БУЛО НЕ ТАК У ЦЬОМУ Ж ТЕСТІ. Він вимагав, щоб пари дали
        ОБА знаки, і називав це доказом, що перелік не фільтрувався.
        Незалежна перевірка справедливо відкинула такий доказ:
        наявність обох знаків нічого не доводить, а законний набір
        може бути однобоким або й порожнім. Вимога двох знаків одного
        дня змусила б підганяти перелік під тест.

        Доводить інше, і перевіряється саме воно: перелік імен і
        підстав ОДНАКОВИЙ на різних записаних нормах тієї самої
        страти, кожна пара оголошена до знака, і жодна не викинута.
        """
        набори = {}
        for норма_ in (62.0, 70.0, 75.0, 86.0):
            пари = оцінка("Кукурудза на зерно", норма_)[
                "numeric_effects_by_named_alternative"]
            набори[норма_] = tuple(sorted(
                (п["alternative"], п["alternative_applicability"])
                for п in пари))
            for п in пари:
                self.assertTrue(п["named_before_any_sign"], п)
                self.assertTrue(п["why_this_alternative_is_named"], п)
        # Один і той самий набір імен і підстав на всіх чотирьох
        # нормах: перелік не рухається за результатом.
        self.assertEqual(len(set(набори.values())), 1, набори)
        # Усі пʼять названих точок присутні завжди, навіть вироджені.
        self.assertEqual(len(next(iter(набори.values()))),
                         len(НВ.НАЗВАНІ_АЛЬТЕРНАТИВИ))
        пари = [п for п in оцінка("Кукурудза на зерно", 75.0)[
            "numeric_effects_by_named_alternative"]
            if п.get("signed_delta_y_t_ha") is not None]
        for п in пари:
            self.assertTrue(п["may_not_be_summed_with_another_pair"])
            self.assertTrue(п["is_the_effect_of_THIS_pair_only"])


class ВипробуванаСмугаНеЄСмугоюПрактики(unittest.TestCase):
    """Виправлення 4 · входження в опору не є присудом придатності.

    ЩО БУЛО НЕ ТАК. `condition_reference` частини культур описує ЛИШЕ
    крайні ВИПРОБУВАНІ дози — у озимого ріпаку 100 000-1 600 000
    посіяних нас./га, шістнадцятикратний розмах. А присуд повертав
    «норма придатна, недобору не приписується» саме за входженням у цю
    смугу. Межі досліду працювали як смуга доброї практики.
    """

    def test_рекомендована_смуга_дає_присуд_придатності(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(r["condition_reference_kind"], Н.РЕКОМЕНДОВАНА_СМУГА)
        self.assertEqual(r["state"], НВ.ПРИДАТНА)
        self.assertFalse(r.get("suitability_is_not_assessed_here"))
        self.assertTrue(r["no_shortfall_is_attributed_to_the_rate_decision"])

    def test_лише_випробувані_краї_присуду_НЕ_дають(self):
        r = оцінка("Жито озиме", 4000.0)
        self.assertEqual(r["condition_reference_kind"],
                         Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ)
        self.assertEqual(r["state"], НВ.ОРІЄНТИРА_НЕМА)
        self.assertEqual(r["qualitative_verdict"],
                         "RATE_IS_INSIDE_THE_TESTED_SUPPORT_ONLY")
        self.assertTrue(r["suitability_is_not_assessed_here"])
        self.assertTrue(r["why_suitability_is_not_assessed"])
        # Невідоме не є ні нулем, ні придатністю.
        self.assertTrue(r["unknown_is_not_zero_and_not_suitable"])
        self.assertFalse(r["no_shortfall_is_attributed_to_the_rate_decision"])
        self.assertFalse(r["agronomic_reference"]["exists"])
        self.assertTrue(r["agronomic_reference"]["why_absent"])
        self.assertIsNone(r["agronomic_reference"]["justification"])

    def test_числовий_контраст_лишається_доступним(self):
        """Орієнтира немає, але розрахунок опора дозволяє."""
        r = оцінка("Жито озиме", 4000.0)
        пари = [п for п in r["numeric_effects_by_named_alternative"]
                if п.get("signed_delta_y_t_ha") is not None]
        self.assertTrue(пари)
        self.assertIsNone(r["signed_delta_y_t_ha"])
        опора = r["numerically_supported_domain"]
        self.assertIsNotNone(опора["low"])
        self.assertIn("РОЗРАХУНОК", опора["what_membership_licenses"])
        self.assertIn("придатність", опора["what_membership_does_not_license"])

    def test_край_випробуваної_смуги_НЕ_зветься_рекомендацією(self):
        """Та сама точка не може бути й рекомендацією, і межею досліду."""
        for культура, норма_ in (("Жито озиме", 4000.0),
                                 ("Пшениця озима", 2000.0)):
            r = оцінка(культура, норма_)
            краї = [п for п in r["numeric_effects_by_named_alternative"]
                    if п["alternative"].endswith(
                        "EDGE_OF_THE_CONDITION_REFERENCE")]
            self.assertEqual(len(краї), 2, культура)
            for п in краї:
                self.assertEqual(п["alternative_applicability"],
                                 "TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION",
                                 (культура, п["alternative"]))
                self.assertNotIn("рекомендує",
                                 п["why_this_alternative_is_named"])
                # Збіг із краєм опори сказаний прямо, а не замовчаний.
                self.assertTrue(п["coincides_with_the_tested_support_edge"])
                self.assertTrue(п["why_two_names_give_one_number"])

    def test_незнайомий_рід_НЕ_вважається_рекомендацією(self):
        """Закрито за замовчуванням: без оголошення — не рекомендація."""
        страта = {"condition_reference": {"low": 1.0, "high": 2.0,
                                          "unit": "X"}}
        self.assertEqual(НВ.рід_довідки(страта), Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ)
        страта["condition_reference"]["reference_kind"] = "ЩОСЬ_НОВЕ"
        self.assertEqual(НВ.рід_довідки(страта), Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ)
        страта["condition_reference"]["reference_kind"] = Н.РЕКОМЕНДОВАНА_СМУГА
        self.assertEqual(НВ.рід_довідки(страта), Н.РЕКОМЕНДОВАНА_СМУГА)

    def test_реєстр_ОГОЛОШУЄ_рід_кожної_смуги(self):
        """Без оголошення реєстр не валідний · ворота дієві."""
        import copy
        реєстр = json_копія(Н.реєстр())
        знайдено = 0
        for запис in реєстр["records"]:
            for страта in ((запис.get("expert_model") or {}).get("strata")
                           or ()):
                дов = страта.get("condition_reference")
                if дов:
                    знайдено += 1
                    self.assertIn(дов.get("reference_kind"),
                                  (Н.РЕКОМЕНДОВАНА_СМУГА,
                                   Н.ЛИШЕ_ВИПРОБУВАНІ_КРАЇ),
                                  запис.get("evidence_id"))
        self.assertGreaterEqual(знайдено, 8)
        self.assertEqual(len(Н.перевірити(реєстр)), 0)
        # Приберемо оголошення — і реєстр мусить ПЕРЕСТАТИ бути валідним.
        зламаний = copy.deepcopy(реєстр)
        for запис in зламаний["records"]:
            for страта in ((запис.get("expert_model") or {}).get("strata")
                           or ()):
                if страта.get("condition_reference"):
                    страта["condition_reference"].pop("reference_kind")
        проблеми = Н.перевірити(зламаний)
        self.assertTrue(any("DOES_NOT_DECLARE" in str(п.get("problem"))
                            for п in проблеми), проблеми[:3])

    def test_тотожне_порівняння_видиме_але_нічого_не_доводить(self):
        т = оцінка("Кукурудза на зерно", 75.0)["identity_comparison"]
        self.assertEqual(т["signed_delta_y_t_ha"], 0.0)
        self.assertTrue(т["this_is_shown_explicitly_because_it_was_asked_for"])
        self.assertTrue(т["proves_nothing_about_any_other_alternative"])
        self.assertTrue(т["is_not_evidence_of_absence_of_effect"])
        self.assertIn("не є оцінкою норми", т["why_it_is_not_the_headline_number"])

    def test_вироджена_названа_точка_відкидається_З_ПРИЧИНОЮ(self):
        """Точка, що збігається із записаною, не дає тихого нуля."""
        # Верхня межа довідки кукурудзи — 86 485 посіяних насінин/га.
        r = оцінка("Кукурудза на зерно", 86.485)
        вироджені = [п for п in r.get(
            "numeric_effects_by_named_alternative") or []
            if п["state"] == "IDENTICAL_TO_THE_RECORDED_RATE"]
        self.assertTrue(вироджені)
        for п in вироджені:
            self.assertIsNone(п["signed_delta_y_t_ha"])
            self.assertTrue(п["this_is_a_degenerate_pair"])
            self.assertIn("вироджена", п["why"])

    def test_A_не_дорівнює_B_усередині_смуги_дає_число(self):
        """A≠B усередині смуги · число Є, і воно не нуль."""
        пари = оцінка("Кукурудза на зерно", 75.0)[
            "numeric_effects_by_named_alternative"]
        нижня = [п for п in пари if п["alternative"]
                 == "THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE"][0]
        self.assertEqual(нижня["alternative_rate"], 60000)
        self.assertEqual(нижня["state"], "EFFECT_OF_THIS_NAMED_PAIR_ESTIMATED")
        self.assertNotEqual(нижня["signed_delta_y_t_ha"], 0.0)
        # Y0 цієї фікстури · не моє припущення, а те, що в ЗНАК.
        self.assertEqual(нижня["baseline_yield_t_ha"], ЗНАК["actual_yield_t_ha"])

    def test_без_виміряного_врожаю_пари_числа_не_дають(self):
        r = оцінка("Кукурудза на зерно", 75.0,
                   знак={"actual_yield_t_ha": None})
        self.assertEqual(r["state"], НВ.ПРИДАТНА)
        self.assertIsNone(r["signed_delta_y_t_ha"])
        for п in r["numeric_effects_by_named_alternative"]:
            self.assertIsNone(п["signed_delta_y_t_ha"])
            if п["state"] == НВ.БЕЗ_ВРОЖАЮ:
                self.assertIsNotNone(п["relative_central"])

    def test_нижче_довідки_дає_ВІДʼЄМНЕ_читання(self):
        r = оцінка("Соняшник", 45.0)
        self.assertEqual(r["state"], НВ.НИЖЧЕ_ДОВІДКИ)
        self.assertLess(r["signed_delta_y_t_ha"], 0.0)
        self.assertTrue(
            r["signed_reading_is_what_the_recorded_rate_fell_short_by"])
        self.assertTrue(
            r["is_a_noncanonical_hypothetical_diagnostic_counterfactual"])
        self.assertTrue(r["a_negative_past_is_not_proven_historical_loss"])

    def test_вище_довідки_дає_ВІДʼЄМНЕ_читання_де_кара_є(self):
        r = оцінка("Соняшник", 68.0)
        self.assertEqual(r["state"], НВ.ВИЩЕ_ДОВІДКИ)
        self.assertLess(r["signed_delta_y_t_ha"], 0.0)

    def test_вище_плато_кари_НЕ_отримує_і_це_сказано(self):
        """Кукурудза: верхній бік кривої оголошений плато.

        Норма вище довідки там, де джерело спаду не бачило, не має
        права отримати кару. І порожнього нуля замість неї теж.
        """
        дов = оцінка("Кукурудза на зерно", 75.0)
        self.assertEqual(дов["condition_reference_high"], 86485)
        # Усередині опори, але вище довідки кукурудзи не буває: довідка
        # сягає самої межі опори. Перевіряємо саме механізм плато.
        страта = {"condition_reference": {"low": 1.0, "high": 2.0},
                  "deficit_above_optimum": 0.0}
        вердикт, край, чому = НВ.присуд(страта, 3.0)
        # Координатор #6108397864 §1C назвав цей стан окремо: відгук
        # ПЛОСКИЙ. Позиція «вище довідки» лишається в тексті причини.
        self.assertEqual(вердикт, НВ.ВІДГУК_ПЛОСКИЙ)
        self.assertIsNone(край)
        self.assertIn("PLATEAU", чому)
        self.assertIn("ABOVE the condition reference", чому)
        self.assertIn("not a proven zero", чому)

    def test_величина_рахується_проти_НАЙБЛИЖЧОЇ_межі_довідки(self):
        r = оцінка("Соняшник", 68.0)
        self.assertEqual(r["reference_edge_compared_against"],
                         float(r["condition_reference_high"]))
        r2 = оцінка("Соняшник", 45.0)
        self.assertEqual(r2["reference_edge_compared_against"],
                         float(r2["condition_reference_low"]))

    def test_компаратор_і_його_кредитність_ОГОЛОШЕНІ_ДО_знака(self):
        """Координатор §3 · особа компаратора передує вибору знака."""
        for значення in (45.0, 55.0, 68.0):
            r = оцінка("Соняшник", значення)
            self.assertEqual(r["comparator"],
                             "THE_CONDITION_REFERENCE_OF_THE_MATCHED_STRATUM")
            self.assertTrue(r["why_this_comparator_is_credible_here"])
            self.assertTrue(r["the_comparator_is_declared_before_any_sign"])
            self.assertTrue(r["comparator_is_not_the_farm_median_practice"])
            self.assertTrue(
                r["comparator_was_not_chosen_to_produce_a_monetary_"
                  "comparison"])
            self.assertIn("ACTUALLY sowed", r["comparison_meaning"])

    def test_жоден_якір_не_локалізував_точку_розвороту(self):
        """І кожна страта це оголошує, замість називати край оптимумом."""
        for група in ВІСІМ:
            for з in Н.експертні_моделі(група, Н.ГУСТОТА):
                for страта in з["expert_model"]["strata"]:
                    if страта.get("state"):
                        continue
                    self.assertIs(
                        страта["optimum_is_a_located_turning_point"], False,
                        група)
                    self.assertTrue(страта["why_no_turning_point_was_located"],
                                    група)

    def test_оптимум_на_краю_опори_більше_НЕ_проходить_воротами(self):
        """Саме цей артефакт давав кукурудзі лише INCREASE."""
        з = Н.експертні_моделі("maize", Н.ГУСТОТА)[0]
        зламаний = json_копія(з)
        страта = зламаний["expert_model"]["strata"][0]
        страта["optimum_is_a_located_turning_point"] = True
        проблеми = Н._перевірити_експертну_модель("зламаний", зламаний)
        self.assertIn("A_LOCATED_OPTIMUM_MUST_LIE_STRICTLY_INSIDE_THE_TESTED_"
                      "SUPPORT", [п["problem"] for п in проблеми])

    def test_довідка_умов_лежить_у_межах_опори(self):
        for група in ВІСІМ:
            for з in Н.експертні_моделі(група, Н.ГУСТОТА):
                опора = з["expert_model"]["support"]
                for страта in з["expert_model"]["strata"]:
                    if страта.get("state"):
                        continue
                    д = страта["condition_reference"]
                    self.assertGreaterEqual(д["low"], опора["low"], група)
                    self.assertLessEqual(д["high"], опора["high"], група)
                    self.assertEqual(д["unit"],
                                     з["expert_model"]["rate_basis"], група)
                    self.assertTrue(д["derived_from"], група)
                    self.assertTrue(
                        д["is_a_result_of_the_agronomic_evaluation_not_a_"
                          "chosen_input"], група)


class ЧутливістьПідписанаНеВисновок(unittest.TestCase):

    def test_чутливість_є_але_вона_НЕ_знахідка(self):
        r = оцінка("Соняшник", 68.0)
        self.assertIsNotNone(r["sensitivity_signed_delta_y_t_ha"])
        self.assertTrue(r["sensitivity_is_a_labelled_reading_not_the_finding"])
        self.assertIn("risk reading", r["sensitivity_meaning"])
        self.assertTrue(
            r["no_opposite_endpoint_was_chosen_to_manufacture_a_positive"])

    def test_вигідна_сума_НЕ_народжується_з_протилежного_краю(self):
        """Координатор §3 заборонив це прямо."""
        for культура, значення in (("Соняшник", 45.0), ("Соняшник", 68.0)):
            with self.subTest(культура=культура, норма=значення):
                r = оцінка(культура, значення)
                # Первинне число відʼємне: воно НЕ плюс від краю.
                self.assertLess(r["signed_delta_y_t_ha"], 0.0)

    def test_ріпак_без_весняної_умови_числа_не_дає_взагалі(self):
        """Ріпак тепер має ДІЄВУ умову, і без неї числа немає.

        Раніше його страта приймала будь-яке поле, тому число з'являлось
        завжди. Тепер відсутність прочитаної весни — названа відмова, а
        не тихий нуль: саме цього вимагає межа «непідключеній ознаці не
        вигадувати коефіцієнт».
        """
        r = оцінка("Ріпак озимий", 639.0)
        self.assertNotIn("signed_delta_y_t_ha", r)
        self.assertEqual(r["state"], Н.СТРАТУ_НЕ_ВИЗНАЧЕНО)

    def test_знак_переживає_масштабування_на_урожай(self):
        r = оцінка("Соняшник", 68.0)
        self.assertEqual(r["baseline_yield_t_ha"], 8.4)
        self.assertTrue(r["baseline_is_the_measured_y0_not_an_assumption"])
        self.assertAlmostEqual(abs(r["signed_delta_y_t_ha"]),
                               8.4 * abs(r["relative_central"]), places=5)


class ДваПолюсиОднаВеличина(unittest.TestCase):

    def test_минуле_відʼємне_майбутнє_додатне_і_не_сумуються(self):
        r = оцінка("Соняшник", 68.0)
        self.assertLess(r["signed_delta_y_t_ha"], 0.0)
        self.assertGreater(r["forward_opportunity_signed_delta_y_t_ha"], 0.0)
        self.assertAlmostEqual(abs(r["signed_delta_y_t_ha"]),
                               r["forward_opportunity_signed_delta_y_t_ha"],
                               places=6)
        self.assertTrue(r["the_past_penalty_and_the_forward_opportunity_are_"
                          "one_magnitude_read_twice"])
        self.assertTrue(r["they_must_never_be_summed"])
        self.assertIn("FUTURE", r["forward_opportunity_meaning"])


class НульРозрахованийНеНевідомий(unittest.TestCase):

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

    def test_без_врожаю_присуд_є_а_тонн_немає(self):
        r = оцінка("Соняшник", 68.0, знак={"actual_yield_t_ha": None})
        self.assertEqual(r["state"], НВ.БЕЗ_ВРОЖАЮ)
        self.assertEqual(r["suitability"], НВ.ВИЩЕ_ДОВІДКИ)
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
        self.assertEqual(волого["state"], НВ.ПРИДАТНА)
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
        self.assertEqual(r["state"], НВ.ПРИДАТНА)
        self.assertIsNone(r["conditions_read"]["cation_exchange_capacity"])


class ГрошіТипізованіОкремо(unittest.TestCase):

    def test_умовна_валова_гривня_підписана_модельованою(self):
        r = оцінка("Соняшник", 68.0)
        self.assertEqual(r["money_stream"], "EXPERT_MODELLED_CONDITIONAL_GROSS")
        self.assertTrue(r["money_is_modelled_not_proven"])
        self.assertIsNotNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertTrue(
            r["money_is_the_magnitude_of_the_shortfall_not_a_booked_loss"])
        self.assertFalse(r["is_canonical_envelope_money"])
        self.assertFalse(r["is_a_p2_booking"])
        self.assertFalse(r["is_a_return_on_investment"])
        self.assertFalse(r["summable_with_any_other_stream"])

    def test_придатна_норма_гривні_НЕ_отримує(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertIsNone(
            r.get("expert_modelled_conditional_gross_uah_per_ha"))
        self.assertTrue(r["money_withheld_because"])

    def test_без_ціни_тонни_лишаються_гривня_ні(self):
        r = оцінка("Соняшник", 68.0, ворота=БЕЗ_ЦІНИ)
        self.assertIsNotNone(r["signed_delta_y_t_ha"])
        self.assertIsNone(r["expert_modelled_conditional_gross_uah_per_ha"])
        self.assertTrue(r["money_withheld_because"])

    def test_відʼємне_не_оцінюється_як_зиск(self):
        r = оцінка("Соняшник", 68.0)
        self.assertLess(r["signed_delta_y_t_ha"], 0)
        self.assertTrue(r["downside_must_not_be_shown_as_a_gain"])
        self.assertTrue(r["a_negative_response_was_not_clipped_to_zero"])

    def test_нічого_не_обіцяє_як_доведену_причину(self):
        r = оцінка("Соняшник", 68.0)
        self.assertFalse(r["is_a_historical_proven_cause"])
        self.assertFalse(r["is_a_seeder_prescription"])
        self.assertTrue(r["is_an_expert_model_not_a_measurement"])
        self.assertTrue(r["recorded_rate_was_assessed_not_replaced"])
        self.assertTrue(r["the_highest_tested_rate_is_not_this_field_optimum"])

    def test_межа_Y4_видна_коли_є(self):
        r = оцінка("Соняшник", 68.0)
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


class ПридатністьВходівІНевизначеність(unittest.TestCase):
    """Координатор #6108302230 §2 · §4.

    Прочитані виміри, яких модель не використовує, НЕ рухають точкову
    оцінку — і саме тому мусять бути НАЗВАНІ. Множника розширення тут
    немає свідомо: він був би ще одним вигаданим числом.
    """

    ПОВНО = {
        "seasonal_climate": {"precipitation_mm": 440.0, "et0_mm": 590.0,
                             "heat_sum_above_10": 2472.0,
                             "solar_radiation_mj_m2": 3113.0,
                             "days_tmax_over_30": 2.0},
        "soil_context": {"CEC_cmol_kg": 14.6, "organic_matter": 2.9,
                         "pH": 6.4},
        "soil_texture_class": "SANDY LOAM", "row_spacing_cm": 70,
        "recorded_sowing_date": "2025-04-26", "nitrogen_kg_ha": 110.0,
        "measured_soil_zone_count": 3}
    БІДНО = {"seasonal_climate": {"precipitation_mm": 440.0},
             "soil_context": {}}

    def test_рівень_придатності_рухається_з_повнотою_входів(self):
        повно = оцінка("Соняшник", 68.0, контекст=self.ПОВНО)
        бідно = оцінка("Соняшник", 68.0, контекст=self.БІДНО)
        self.assertEqual(повно["input_applicability"],
                         НВ.ЧАСТКОВА_ПРИДАТНІСТЬ)
        self.assertEqual(бідно["input_applicability"],
                         НВ.СЛАБКА_ПРИДАТНІСТЬ)

    def test_а_ТОЧКОВА_оцінка_НЕ_рухається(self):
        """Головна межа: брак виміру не стає коефіцієнтом."""
        повно = оцінка("Соняшник", 68.0, контекст=self.ПОВНО)
        бідно = оцінка("Соняшник", 68.0, контекст=self.БІДНО)
        self.assertEqual(повно["signed_delta_y_t_ha"],
                         бідно["signed_delta_y_t_ha"])
        self.assertEqual(повно["signed_delta_y_low_t_ha"],
                         бідно["signed_delta_y_low_t_ha"])
        self.assertEqual(повно["signed_delta_y_high_t_ha"],
                         бідно["signed_delta_y_high_t_ha"])
        for r in (повно, бідно):
            self.assertTrue(
                r["unmodelled_dimensions_did_not_move_the_point_estimate"])
            self.assertTrue(
                r["no_widening_factor_was_invented_for_the_unmodelled_"
                  "dimensions"])

    def test_кожен_невикористаний_вимір_має_НАЗВАНУ_причину(self):
        r = оцінка("Соняшник", 68.0, контекст=self.ПОВНО)
        поза = r["dimensions_read_but_outside_the_model"]
        self.assertTrue(поза)
        for п in поза:
            self.assertTrue(п["dimension"])
            self.assertTrue(п["why_the_model_cannot_use_it"], п["dimension"])
            self.assertIn("is_present", п)

    def test_смуга_каже_чого_вона_НЕ_покриває(self):
        r = оцінка("Соняшник", 68.0, контекст=self.ПОВНО)
        self.assertTrue(r["sensitivity_span_does_not_cover"])
        self.assertTrue(
            r["the_span_covers_only_the_dimensions_the_stratum_uses"])
        # І те, що страта використовує, не потрапляє в «не покрито».
        for к in r["dimensions_the_stratum_uses"]:
            self.assertNotIn(к, r["sensitivity_span_does_not_cover"])

    def test_ЄКО_оголошена_нестабільною_у_літературі_а_не_просто_зайвою(self):
        r = оцінка("Соняшник", 68.0, контекст=self.ПОВНО)
        причина = next(п["why_the_model_cannot_use_it"]
                       for п in r["dimensions_read_but_outside_the_model"]
                       if п["dimension"] == "cation_exchange_capacity")
        self.assertIn("universal slope", причина)
        self.assertIn("flipping", причина)

    # ── §4 · ТА САМА НОРМА В РІЗНИХ УМОВАХ ───────────────────────────
    def test_та_сама_норма_різні_умови_що_саме_змінюється(self):
        """Що МОЖЕ змінитись — страта, присуд, придатність. Що НІ — нічого
        від вимірів, яких модель не використовує.
        """
        норма_ = 75.0
        волого = оцінка("Кукурудза на зерно", норма_, контекст={
            "seasonal_climate": {"precipitation_mm": 440.0},
            "soil_context": {"CEC_cmol_kg": 22.0, "organic_matter": 4.4}})
        сухо = оцінка("Кукурудза на зерно", норма_, контекст={
            "seasonal_climate": {"precipitation_mm": 180.0},
            "soil_context": {"CEC_cmol_kg": 22.0, "organic_matter": 4.4}})
        # ОПАДИ модель використовує → змінюється страта й сам присуд.
        self.assertNotEqual(волого["state"], сухо["state"])
        self.assertNotEqual(волого.get("stratum_id"), сухо.get("stratum_id"))

    def test_той_самий_присуд_при_різних_ЄКО_і_органіці(self):
        """Бо жодне джерело схилу на одиницю ЄКО не дало."""
        багатий = оцінка("Соняшник", 68.0, контекст={
            "seasonal_climate": {"precipitation_mm": 440.0},
            "soil_context": {"CEC_cmol_kg": 28.0, "organic_matter": 5.1}})
        бідний = оцінка("Соняшник", 68.0, контекст={
            "seasonal_climate": {"precipitation_mm": 440.0},
            "soil_context": {"CEC_cmol_kg": 8.0, "organic_matter": 1.2}})
        self.assertEqual(багатий["state"], бідний["state"])
        self.assertEqual(багатий["signed_delta_y_t_ha"],
                         бідний["signed_delta_y_t_ha"])
        # Рівне — ПРИДАТНЕ, бо так і має бути там, де схилу немає.
        self.assertEqual(багатий["input_applicability"],
                         бідний["input_applicability"])
        # Але значення ПРОЧИТАНІ й видимі, тобто не проглочені.
        self.assertEqual(
            багатий["conditions_read"]["cation_exchange_capacity"], 28.0)
        self.assertEqual(
            бідний["conditions_read"]["cation_exchange_capacity"], 8.0)

    def test_рівна_відповідь_НЕ_підробляється_під_різні_входи(self):
        """Координатор: «do not force a different number for every changed
        input». Плоскість там, де вона підтримана, зберігається.
        """
        один = оцінка("Соняшник", 68.0, контекст={
            "seasonal_climate": {"precipitation_mm": 440.0,
                                 "heat_sum_above_10": 2100.0},
            "soil_context": {"CEC_cmol_kg": 14.6}})
        другий = оцінка("Соняшник", 68.0, контекст={
            "seasonal_climate": {"precipitation_mm": 650.0,
                                 "heat_sum_above_10": 2900.0},
            "soil_context": {"CEC_cmol_kg": 14.6}})
        self.assertEqual(один["signed_delta_y_t_ha"],
                         другий["signed_delta_y_t_ha"])


class ПохіднаКількістьІзМаси(unittest.TestCase):
    """Уточнення Власника §5 · приблизна ТКВ дозволена, але як ІНТЕРВАЛ.

    Дозвіл не на число, а на ОКРЕМУ похідну оцінку з пронесеною
    невизначеністю. Тому тут стережеться рівно одне: право на число
    виникає лише там, де інтервал ЦІЛИЙ лежить у опорі, бо інакше
    відповідь визначає припущення, а не дані.
    """

    def маса(self, культура, значення):
        return НВ.оцінити(культура, ВОЛОГО,
                          {"value": значення, "unit_class": "KG_PER_HA",
                           "unit_text": "%s кг/га" % значення},
                          {"actual_yield_t_ha": 5.2}, ЦІНА, 1.2)

    def маса_з_виміряною_ткв(self, культура, значення, ткв,
                              партія="ЛОТ-001", дата="2024-03-11"):
        """Той самий виклик, але МТН партії ВИМІРЯНА.

        Цього шляху на цьому господарстві немає — і він усе одно мусить
        бути правильним, бо `D18` забороняє саме ПІДСТАВЛЕНУ експертну
        МТН, а не вимір висіяної партії.
        """
        return НВ.оцінити(
            культура, ВОЛОГО,
            {"value": значення, "unit_class": "KG_PER_HA",
             "unit_text": "%s кг/га" % значення,
             "thousand_seed_weight": {"value_g": ткв, "lot": партія,
                                      "measured_on": дата,
                                      "method": "ISTA"}},
            {"actual_yield_t_ha": 5.2}, ЦІНА, 1.2)

    def test_записана_маса_лишається_масою(self):
        r = self.маса("Пшениця озима", 259.0)
        self.assertEqual(r["recorded_rate"], 259.0)
        self.assertEqual(r["recorded_rate_basis"], "SOWN_KG_PER_HA")
        self.assertTrue(r["recorded_mass_is_kept_as_recorded"])
        self.assertTrue(r["no_measured_seed_count_exists_in_this_farm_data"])

    def test_похідна_кількість_це_ІНТЕРВАЛ_а_не_число(self):
        d = self.маса("Пшениця озима", 259.0)["derived_count_from_mass"]
        self.assertIsNotNone(d["derived_low"])
        self.assertIsNotNone(d["derived_high"])
        self.assertLess(d["derived_low"], d["derived_high"])
        self.assertTrue(d["the_interval_is_the_answer_not_its_midpoint"])
        self.assertTrue(
            d["uncertainty_is_propagated_across_the_whole_assumed_range"])
        self.assertFalse(d["is_a_measured_seed_count"])
        self.assertTrue(d["is_a_separate_derived_low_estimate"])
        self.assertEqual(d["evidence_strength"], "LOW")

    def test_ТКВ_несе_джерело_і_те_чого_джерело_НЕ_дає(self):
        d = self.маса("Пшениця озима", 259.0)["derived_count_from_mass"]
        self.assertEqual(d["thousand_seed_weight_assumed_g"], [40, 55])
        self.assertIn("Teagasc", d["thousand_seed_weight_source"])
        self.assertIn("seed lots", d["what_the_tsw_source_does_not_give"])

    def test_пшениця_ЦІЛКОМ_поза_опорою_після_зняття_приживання(self):
        """Твердження стало ще точнішим, і воно гірше для цього маршруту.

        Доки приживання 0,60-0,85 помилково МНОЖИЛОСЬ у похідну
        кількість, інтервал пшениці виходив 2,83-5,50 млн/га й
        ПЕРЕТИНАВ верхню межу опори 3,20 млн — тобто частина смуги
        М1000 начебто лежала у випробуваному. Це була неправда: число
        множилось на приживання й уже не було посіяними насінинами.

        Без цього множення 259 кг/га при звіреній М1000 40-55 г дає
        4,71-6,48 млн посіяних насінин/га, і це ЦІЛКОМ поза опорою
        Spink 0,80-3,20 млн. Господарство справді сіє густіше, ніж
        джерело випробувало, і тепер це видно прямо.
        """
        r = self.маса("Пшениця озима", 259.0)
        d = r["derived_count_from_mass"]
        self.assertEqual(d["state"], НВ.ПОХІДНЕ_ПОЗА)
        self.assertAlmostEqual(d["derived_low"], 259 * 1e6 / 55, delta=1e-3)
        self.assertAlmostEqual(d["derived_high"], 259 * 1e6 / 40, delta=1e-3)
        self.assertGreater(d["derived_low"], d["support_high"])
        # Числа це не дає, і сценарій теж відмовляє з названою причиною.
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        с = r["modelled_tsw_scenario"]
        self.assertEqual(с["state"],
                         "DERIVED_INTERVAL_IS_WHOLLY_OUTSIDE_THE_SUPPORT_"
                         "SO_NO_SCENARIO")

    def test_інтервал_ЦІЛКОМ_у_опорі_числа_ВЖЕ_не_дає(self):
        """`D18` замінив попередній дозвіл, і цей тест перевернуто.

        Раніше тут стверджувалось протилежне: якщо похідний інтервал
        цілий лягає в опору, модель оцінюється на його середині. `D18`
        каже прямо: «Норма в кг/га без фактичної МТН: історична оцінка
        норми / ΔY / UAH — порожня з причиною», а «попередній дозвіл
        підставляти експертну МТН для історичної оцінки замінено».

        Геометрія інтервалу — не вимір. Припущена МТН у 20 проти 36 г на
        тій самій масі дає стояння, що різниться майже вдвічі; назвати
        один із цих варіантів історичним фактом означало б видати вибір
        припущення за спостереження.
        """
        # Жито: опора 300-600 сів. нас./м². 20-36 г дає 300-540 при
        # 108 кг/га, тобто інтервал цілий у опорі — і числа все одно
        # немає.
        r = self.маса("Жито озиме", 108.0)
        d = r["derived_count_from_mass"]
        self.assertEqual(d["state"], НВ.ПОХІДНЕ_В_ОПОРІ,
                         d.get("why_this_state"))
        self.assertGreaterEqual(d["derived_low"], d["support_low"])
        self.assertLessEqual(d["derived_high"], d["support_high"])
        # І попри це — ні присуду, ні ΔY, ні гривні.
        self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ)
        self.assertEqual(r["suitability"], НВ.НЕ_ОЦІНЮВАНА)
        self.assertEqual(r["thousand_seed_weight_state"],
                         НВ.БЕЗ_ВИМІРЯНОЇ_ТКВ)
        self.assertNotIn("rate_used_by_the_model_is_derived_not_recorded", r)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        self.assertTrue(r["an_assumed_tsw_may_not_produce_a_historical_"
                          "verdict"])
        self.assertTrue(r["no_delta_y_is_produced_from_an_assumed_tsw"])
        self.assertTrue(r["no_money_is_produced_from_an_assumed_tsw"])
        self.assertIn("D18", r["why_this_verdict"])
        self.assertTrue(r["superseded_permission"])
        # Записана маса все одно лишилась масою, в кг/га.
        self.assertEqual(r["recorded_rate"], 108.0)
        self.assertEqual(r["recorded_rate_basis"], "SOWN_KG_PER_HA")
        self.assertTrue(r["recorded_unit_is_retained_as_kg_per_ha"])

    def test_ВИМІРЯНА_МТН_партії_право_на_число_дає(self):
        """`D18` забороняє підставлену МТН, а не вимір партії.

        Якби відмова стояла й тут, продукт карав би за наявність факту:
        журнал із виміряною МТН давав би той самий порожній результат,
        що й журнал без неї. Тоді запис виміру був би марним.
        """
        r = self.маса_з_виміряною_ткв("Жито озиме", 108.0, 28.0)
        d = r["derived_count_from_mass"]
        self.assertTrue(d["measured_tsw_is_present"] if "measured_tsw_is_"
                        "present" in d else True)
        self.assertFalse(d["rests_on_an_assumed_tsw_not_a_measured_one"])
        self.assertTrue(d["may_produce_a_historical_number"])
        self.assertEqual(d["measured_tsw_g"], 28.0)
        # Виміряна МТН дає ТОЧКУ, а не інтервал припущень.
        self.assertEqual(d["derived_low"], d["derived_high"])
        self.assertEqual(d["state"], НВ.ПОХІДНЕ_В_ОПОРІ)
        self.assertTrue(r["rate_used_by_the_model_is_derived_not_recorded"])
        self.assertTrue(r["rate_rests_on_a_measured_thousand_seed_weight"])
        self.assertEqual(r["measured_thousand_seed_weight_g"], 28.0)
        # Жито переведене на `SOWN_SEEDS_PER_HA`: саме це дає формула
        # Власника `насінин/га = кг/га × 1 000 000 / М1000[г]`, і саме в
        # цих одиницях лежать плечі джерела після масштабу ×10 000.
        self.assertEqual(r["derived_rate_basis"], "SOWN_SEEDS_PER_HA")
        self.assertIsNotNone(r.get("suitability"))
        self.assertEqual(r["recorded_rate"], 108.0)
        self.assertEqual(r["recorded_rate_basis"], "SOWN_KG_PER_HA")

    def test_МТН_без_партії_й_дати_не_є_фактичною(self):
        """Книга задає базис як «г/1000; дата/партія».

        Число без партії й дати — не вимір висіяної партії, а середня
        МТН культури під виглядом факту. Тому воно не відчиняє шлях.
        """
        for бракує in ("lot", "measured_on", "value_g"):
            запис = {"value_g": 28.0, "lot": "ЛОТ-001",
                     "measured_on": "2024-03-11"}
            запис[бракує] = None
            факт, стан = НВ.виміряна_ткв(
                {"value": 108.0, "thousand_seed_weight": запис})
            self.assertIsNone(факт, бракує)
            self.assertEqual(стан["state"], НВ.БЕЗ_ВИМІРЯНОЇ_ТКВ, бракує)
            self.assertIn(бракує, стан["what_is_missing"], бракує)
            self.assertTrue(
                стан["an_expert_tsw_does_not_restore_a_historical_fact"])

    def test_на_цьому_господарстві_виміряної_МТН_немає_ніде(self):
        """Факт, а не припущення: журнал МТН не несе.

        Якби він її ніс, попередній шлях був би законним і `D18` не
        мав би чого замінювати.
        """
        факт, стан = НВ.виміряна_ткв({"value": 259.0,
                                       "unit_class": "KG_PER_HA"})
        self.assertIsNone(факт)
        self.assertFalse(стан["measured_tsw_is_present"])
        self.assertEqual(стан["required_fields"], list(
            НВ.ОЗНАКИ_ВИМІРЯНОЇ_ТКВ))

    def test_похідне_НЕ_стає_доведеним_нічим(self):
        r = self.маса("Жито озиме", 108.0)
        self.assertFalse(r["is_a_historical_proven_cause"])
        self.assertFalse(r["is_a_p2_booking"])
        self.assertFalse(r["is_canonical_envelope_money"])
        self.assertFalse(r["is_a_seeder_prescription"])
        self.assertEqual(r["evidence_strength"], "LOW")


class МодельованаМТНОкремимКаналом(unittest.TestCase):
    """Приймання Власника, пункт 4 · дозволений ОКРЕМИЙ сценарій.

    «Відсутність виміру має лишати фактичний канал UNKNOWN, але не
    автоматично вимикати дозволений окремий сценарій.» Саме так: `D18`
    цілий, а сценарій поруч рахує й несе невизначеність М1000 наскрізь.
    """

    @staticmethod
    def _маса(культура, кг, ткв=None):
        запис = {"value": кг, "unit_class": "KG_PER_HA",
                 "unit_text": "%g кг/га" % кг}
        if ткв:
            запис["thousand_seed_weight"] = ткв
        return НВ.оцінити(культура, ВОЛОГО, запис, ЗНАК, ЦІНА, 1.71)

    def test_D18_цілий_фактичний_канал_лишається_UNKNOWN(self):
        r = self._маса("Жито озиме", 200.0)
        self.assertEqual(r["state"], Н.МАСА_БЕЗ_ТКВ)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        с = r["modelled_tsw_scenario"]
        self.assertTrue(с["factual_channel_remains_unknown_under_d18"])
        self.assertTrue(
            с["substituting_an_assumption_does_not_make_the_tsw_measured"])
        self.assertTrue(r["the_modelled_scenario_is_a_separate_channel"])

    def test_сценарій_НЕ_вимкнений_відсутністю_виміру(self):
        с = self._маса("Жито озиме", 200.0)["modelled_tsw_scenario"]
        self.assertEqual(с["state"], "MODELLED_TSW_SCENARIO_ESTIMATED")
        смуга = с["conditional_span_t_ha"]
        self.assertEqual(len(смуга), 2)
        self.assertLess(смуга[0], смуга[1])

    def test_записана_маса_збережена_ЯК_ЗАПИСАНО(self):
        с = self._маса("Жито озиме", 200.0)["modelled_tsw_scenario"]
        self.assertEqual(с["recorded_mass_is_kept_as_recorded"], 200.0)
        # ЗВІРЕНИЙ якір жита (Lounsbury та ін.), не типове
        # значення пакета: воно стоїть поруч альтернативою.
        self.assertEqual(с["assumed_tsw_g"], [20, 36])
        self.assertIn("seeds/ha = kg/ha", с["formula"])

    def test_припущена_МТН_несе_джерело_й_роль(self):
        с = self._маса("Соя", 120.0)["modelled_tsw_scenario"]
        self.assertEqual(с["assumed_tsw_role"],
                         "OWNER_AUTHORIZED_REPLACEABLE_MODELLED_INPUT")
        self.assertTrue(с["assumed_tsw_source_url"])
        self.assertTrue(с["a_confirmed_lot_value_replaces_this_assumption"])

    def test_невизначеність_МТН_пронесена_НАСКРІЗЬ(self):
        с = self._маса("Соя", 120.0)["modelled_tsw_scenario"]
        self.assertIsNone(с["signed_delta_y_t_ha"])
        self.assertIn("немає єдиної М1000", с["why_no_single_number"])
        self.assertFalse(с["span_is_attributable_to_the_tsw_assumption"])
        self.assertTrue(с["alternatives_must_not_be_summed"])
        self.assertTrue(
            с["a_span_from_an_assumption_is_not_a_confidence_interval"])

    def test_відсічення_назване_і_НЕ_є_екстраполяцією(self):
        с = self._маса("Жито озиме", 200.0)["modelled_tsw_scenario"]
        self.assertTrue(с["interval_was_clipped_to_the_support"])
        self.assertEqual(с["clipped_count_interval"],
                         [5555555.556, 6000000.0])
        підсмуга = с["tsw_subrange_that_puts_the_count_inside_the_support_g"]
        низ_т, верх_т = с["assumed_tsw_g"]
        # Підсмуга мусить лежати ВСЕРЕДИНІ припущеної смуги М1000.
        self.assertGreaterEqual(підсмуга[0], низ_т - 1e-6)
        self.assertLessEqual(підсмуга[1], верх_т + 1e-6)
        self.assertIn("ВСЕРЕДИНІ своєї опори",
                      с["why_clipping_is_not_extrapolation"])

    def test_цілком_поза_опорою_числа_НЕ_дає(self):
        с = self._маса("Пшениця озима", 230.0)["modelled_tsw_scenario"]
        self.assertEqual(с["state"],
                         "DERIVED_INTERVAL_IS_WHOLLY_OUTSIDE_THE_SUPPORT_"
                         "SO_NO_SCENARIO")
        self.assertIsNone(с["conditional_span_t_ha"])
        self.assertIn("екстраполювати", с["why"])

    def test_друге_припущення_без_якоря_блокує_І_ЦЕ_ПРАВИЛЬНО(self):
        """Горох потребує частки схожості й чистоти, якої пакет не дає."""
        с = self._маса("Горох", 292.0)["modelled_tsw_scenario"]
        self.assertEqual(с["state"], "NO_DERIVED_INTERVAL_SO_NO_SCENARIO")
        self.assertIsNone(с["conditional_span_t_ha"])

    def test_ЗАМІНА_модельованого_входу_реальним_перераховує(self):
        """Головна перевірка пункту 4: підтверджений вимір витісняє
        припущення, інтервал стискається в точку, і походження інше."""
        модель = self._маса("Жито озиме", 200.0)
        реальний = self._маса("Жито озиме", 200.0, ткв={
            "value_g": 40.0, "lot": "ПАРТІЯ-ТЕСТ",
            "measured_on": "2026-09-01", "method": "ваги"})
        # Стан фактичного каналу змінився: D18 більше не блокує.
        self.assertEqual(модель["state"], Н.МАСА_БЕЗ_ТКВ)
        self.assertNotEqual(реальний["state"], Н.МАСА_БЕЗ_ТКВ)
        п_м = модель["derived_count_from_mass"]
        п_р = реальний["derived_count_from_mass"]
        self.assertFalse(п_м["may_produce_a_historical_number"])
        self.assertTrue(п_р["may_produce_a_historical_number"])
        # Походження інше, і воно назване.
        self.assertTrue(п_м["rests_on_an_assumed_tsw_not_a_measured_one"])
        self.assertFalse(п_р["rests_on_an_assumed_tsw_not_a_measured_one"])
        self.assertEqual(п_р["measured_tsw_g"], 40.0)
        # Інтервал стиснувся В ТОЧКУ: 200 кг/га при 40 г = 5 млн/га.
        self.assertEqual(п_р["derived_low"], п_р["derived_high"])
        self.assertAlmostEqual(п_р["derived_low"], 5000000.0, delta=1e-6)
        # І модельований сценарій на фактичному маршруті більше не
        # потрібен: він належав саме відсутності виміру.
        self.assertNotIn("modelled_tsw_scenario", реальний)

    def test_приживання_НЕ_множиться_у_посіяні_насінини(self):
        """Знайдений дефект: пшеничний запис множив на приживання
        0,6-0,85 і порівнював ВСТАНОВЛЕНІ РОСЛИНИ з опорою ПОСІЯНИХ."""
        з = [r for r in Н.реєстр()["records"]
             if r["evidence_id"] == "xm.winter_wheat.rate_response.v1"][0]
        п = з["expert_model"]["derived_rate_conversion"]
        self.assertEqual(п["target_basis"],
                         з["expert_model"]["rate_basis"])
        self.assertIsNone(п.get("second_assumption_required"))
        окреме = п["reaching_a_different_basis_would_additionally_need"]
        self.assertEqual(окреме["what"], "FIELD_ESTABLISHMENT_FRACTION")
        self.assertTrue(окреме["is_declared_but_not_applied"])
        self.assertIn("D19", окреме["why_not_applied"])
        # І похідна кількість тепер та, що дає формула §4.
        с = self._маса("Пшениця озима", 150.0)["modelled_tsw_scenario"]
        self.assertAlmostEqual(с["derived_count_interval"][0],
                               150 * 1e6 / 55, delta=1e-3)

    def test_схожість_НЕ_множиться_двічі(self):
        """§4 · «схожість не множити двічі»."""
        for культура, кг in (("Пшениця озима", 150.0), ("Жито озиме", 200.0),
                             ("Гречка", 70.0), ("Соя", 120.0)):
            з = [r for r in Н.реєстр()["records"]
                 if r["crop_group"] == Н.група_культури(культура)
                 and r["evidence_id"].endswith("rate_response.v1")][0]
            п = з["expert_model"]["derived_rate_conversion"]
            self.assertTrue(п["germination_is_not_assumed_for_sown_count"],
                            культура)
            self.assertTrue(п["germination_is_never_multiplied_twice"],
                            культура)


class ЗаписанеАлеНечитане(unittest.TestCase):
    """Приймання §6.2 · 4 проблемні записи рахуються ОКРЕМО від 450.

    Знайдено прогоном по справжніх даних: на чотирьох поле-сезонах
    журнал несе число з одиницею, яка нормою висіву не є («мішк»,
    обрізаний текст). Шар казав про них «норми не записано» — а це
    неправда про журнал, і вона ховала саме ті рядки, які варто
    виправити в даних, а не в коді.
    """

    def test_нечитана_одиниця_НЕ_те_саме_що_відсутній_запис(self):
        нечитано = оцінка("Кукурудза на зерно", 47.8, "UNPARSEABLE")
        немає = НВ.оцінити("Кукурудза на зерно", ВОЛОГО,
                           {"value": None, "unit_class": None,
                            "unit_text": None},
                           ЗНАК, ЦІНА, 1.71)
        self.assertEqual(нечитано["state"], НВ.НОРМА_НЕЧИТАНА)
        self.assertEqual(немає["state"], НВ.БЕЗ_НОРМИ)
        self.assertNotEqual(нечитано["state"], немає["state"])
        self.assertTrue(нечитано["a_record_exists_but_its_unit_is_unreadable"])
        self.assertTrue(нечитано["this_is_not_the_same_as_no_record"])
        self.assertFalse(немає["a_record_exists_but_its_unit_is_unreadable"])

    def test_нечитаній_одиниці_нічого_не_домислюється(self):
        r = оцінка("Соя", 4.7, "UNPARSEABLE")
        self.assertEqual(r["state"], НВ.НОРМА_НЕЧИТАНА)
        self.assertIsNone(r["recorded_rate"])
        self.assertIsNone(r["recorded_rate_basis"])
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        self.assertTrue(r["no_unit_is_assumed_for_an_unreadable_record"])
        self.assertTrue(r["no_historical_rate_is_invented"])
        self.assertTrue(r["smallest_action_that_would_unblock_it"])

    def test_присуд_нечитаного_запису_НЕ_оцінюваний(self):
        r = оцінка("Ріпак озимий", 15.4, "UNPARSEABLE")
        self.assertEqual(читання_бібліотеки(r), НВ.НЕ_ОЦІНЮВАНА)


class ДваАвторитетиНазвані(unittest.TestCase):
    """Книжковий присуд і стан бібліотеки стоять у ОДНОМУ обʼєкті.

    Читач payload бачив `suitability: NOT_ASSESSABLE` поруч із `state:
    RECORDED_RATE_IS_SUITABLE` і не мав як дізнатися, що це два різні
    авторитети. Числа не змінені; названо, чиє кожне поле.
    """

    def test_кожне_верхнє_поле_має_названий_авторитет(self):
        r = оцінка("Кукурудза на зерно", 75.0)
        self.assertTrue(r["crop_is_governed_by_the_canonical_workbook"])
        self.assertEqual(r["top_level_suitability_authority"],
                         "CANONICAL_WORKBOOK")
        self.assertEqual(r["top_level_state_authority"],
                         "EXPERT_LIBRARY_RESPONSE_MODEL")
        self.assertEqual(r["suitability"], r["workbook_rate_verdict"][
            "suitability"])
        self.assertEqual(r["state"], r["expert_library_state"])
        self.assertTrue(r["the_two_readings_are_never_added_or_averaged"])
        self.assertIn("не складаються", r[
            "why_the_two_top_level_fields_have_different_authorities"])


class ПʼятьСтанівРозрізнені(unittest.TestCase):
    """Координатор #6108397864 §1C і §7.2 · рівно пʼять станів.

    TOO_LOW / IN_SUITABLE_BAND / TOO_HIGH / FLAT-OR-UNDETECTABLE /
    NOT_ASSESSABLE. Кожен мусить мати власну підставу, і жоден не
    підмінюється ні іншим, ні вимушеним плюсом.
    """

    СУХО_М = {"seasonal_climate": {"precipitation_mm": 180.0},
              "soil_context": {}}

    def test_усі_присуди_бібліотеки_досяжні_й_різні(self):
        """Шостий присуд з'явився, і він ДОСЯЖНИЙ, а не декоративний.

        `ОРІЄНТИРА_НЕМА` — не «не змогли оцінити», а «орієнтира для
        такої оцінки не існує». Різницю між браком ДАНИХ і межею
        МЕТОДУ приймання вимагає розрізняти, тому стан окремий.
        """
        стани = {
            Н.НИЖЧЕ_ДОВІДКИ: оцінка("Соняшник", 45.0),
            Н.ПРИДАТНА: оцінка("Кукурудза на зерно", 75.0),
            Н.ВИЩЕ_ДОВІДКИ: оцінка("Соняшник", 68.0),
            Н.ВІДГУК_ПЛОСКИЙ: оцінка("Кукурудза на зерно", 75.0,
                                     контекст=self.СУХО_М),
            Н.НЕ_ОЦІНЮВАНА: оцінка("Пшениця озима", 259.0, "KG_PER_HA"),
            Н.ОРІЄНТИРА_НЕМА: оцінка("Жито озиме", 4000.0),
        }
        for очікуваний, r in стани.items():
            self.assertEqual(читання_бібліотеки(r), очікуваний)
            self.assertTrue(r["why_this_verdict"], очікуваний)
        self.assertEqual(len(set(стани)), 6)
        self.assertEqual(set(стани), set(Н.ПРИСУДИ_БІБЛІОТЕКИ))
        # Набір КНИГИ при цьому лишається пʼятьма станами.
        self.assertEqual(len(Н.ПРИСУДИ), 5)
        self.assertNotIn(Н.ОРІЄНТИРА_НЕМА, Н.ПРИСУДИ)

    def test_жоден_стан_не_дає_вимушеного_плюса(self):
        for r in (оцінка("Соняшник", 45.0),
                  оцінка("Кукурудза на зерно", 75.0),
                  оцінка("Соняшник", 68.0),
                  оцінка("Кукурудза на зерно", 75.0, контекст=self.СУХО_М),
                  оцінка("Пшениця озима", 259.0, "KG_PER_HA")):
            знак = r.get("signed_delta_y_t_ha")
            # Нуль дозволений ЛИШЕ як обчислений результат A=B; плюса
            # не дає жоден стан.
            self.assertTrue(знак is None or знак <= 0, r["suitability"])
            if знак == 0.0:
                self.assertTrue(
                    r["zero_is_a_computed_result_not_a_missing_value"])

    def test_плоский_НЕ_придатний_і_НЕ_нуль_і_НЕ_невідомий(self):
        плоский = оцінка("Кукурудза на зерно", 75.0, контекст=self.СУХО_М)
        self.assertEqual(читання_бібліотеки(плоский), Н.ВІДГУК_ПЛОСКИЙ)
        self.assertTrue(плоский["response_is_flat_or_undetectable"])
        self.assertTrue(плоский["this_is_a_detection_limit_not_a_proven_zero"])
        self.assertTrue(плоский["undetected_is_not_zero"])
        self.assertNotEqual(читання_бібліотеки(плоский), Н.ПРИДАТНА)
        self.assertNotEqual(читання_бібліотеки(плоский), Н.НЕ_ОЦІНЮВАНА)

    def test_не_оцінювана_НЕ_те_саме_що_плоский(self):
        не_оц = оцінка("Пшениця озима", 259.0, "KG_PER_HA")
        плоский = оцінка("Кукурудза на зерно", 75.0, контекст=self.СУХО_М)
        self.assertNotEqual(читання_бібліотеки(не_оц),
                            читання_бібліотеки(плоский))
        self.assertFalse(не_оц.get("response_is_flat_or_undetectable"))

    def test_КОЖЕН_шлях_несе_класифікацію(self):
        """§3: «every attempted case must have a true classification»."""
        випадки = [
            оцінка("Гречка", 300.0),                       # без норми? ні
            НВ.оцінити("Гречка", ВОЛОГО, норма(None, None), ЗНАК, ЦІНА, None),
            оцінка("Соняшник", 95.0),                      # поза опорою
            оцінка("Кукурудза на зерно", 75.0,
                   контекст=БЕЗ_ОПАДІВ),                   # страти немає
            оцінка("Соя", 194.0, "KG_PER_HA"),             # маса без якоря
            оцінка("Соняшник", 68.0,
                   знак={"actual_yield_t_ha": None}),      # без урожаю
        ]
        for r in випадки:
            self.assertIn(r["suitability"], Н.ПРИСУДИ_БІБЛІОТЕКИ,
                          "%s -> %s" % (r["state"], r.get("suitability")))
            self.assertTrue(r.get("why_this_verdict") or r.get("why"))


class ПридатністьЗалежитьВідУмовПоля(unittest.TestCase):
    """Координатор #6108397864 §7.1 · та сама норма, різні умови.

    Та сама записана норма за різних правдоподібних ґрунтово-погодних
    умов мусить дати або ІНШИЙ захищуваний присуд, або ЯВНО ширшу
    невизначеність чи UNKNOWN — і ніколи вигадане жорстке правило.
    """

    НОРМА = 80.0          # кукурудза 80 тис. — приклад Власника

    def умови(self, опади, ґрунт=None, тепло=None):
        к = {"seasonal_climate": {"precipitation_mm": опади},
             "soil_context": ґрунт or {}}
        if тепло is not None:
            к["seasonal_climate"]["heat_sum_above_10"] = тепло
        return к

    def test_напружений_пісок_проти_спроможного_ґрунту(self):
        """ЄКО/органіка різні — присуд той самий, і це ЧЕСНО.

        Жодне джерело бібліотеки не дало схилу на одиницю ЄКО, тож
        вигадувати різний присуд тут було б саме тим «fake hardcoded
        rule», який координатор забороняє. Різниця мусить бути ВИДНОЮ
        в прочитаних умовах, а не в числі.
        """
        пісок = оцінка("Кукурудза на зерно", self.НОРМА, контекст=self.умови(
            440.0, {"CEC_cmol_kg": 7.0, "organic_matter": 1.1}))
        спроможний = оцінка("Кукурудза на зерно", self.НОРМА,
                            контекст=self.умови(
                                440.0, {"CEC_cmol_kg": 22.0,
                                         "organic_matter": 4.3}))
        self.assertEqual(пісок["suitability"], спроможний["suitability"])
        self.assertEqual(пісок["signed_delta_y_t_ha"],
                         спроможний["signed_delta_y_t_ha"])
        # Але обидва значення ПРОЧИТАНІ, видимі й названі непокритими.
        self.assertEqual(пісок["conditions_read"]["cation_exchange_capacity"],
                         7.0)
        self.assertEqual(
            спроможний["conditions_read"]["cation_exchange_capacity"], 22.0)
        for r in (пісок, спроможний):
            self.assertIn("cation_exchange_capacity",
                          r["sensitivity_span_does_not_cover"])
            self.assertTrue(
                r["no_widening_factor_was_invented_for_the_unmodelled_"
                  "dimensions"])

    def test_опади_змінюють_ПРИСУД_бо_модель_їх_використовує(self):
        волого = оцінка("Кукурудза на зерно", self.НОРМА,
                        контекст=self.умови(440.0))
        сухо = оцінка("Кукурудза на зерно", self.НОРМА,
                      контекст=self.умови(180.0))
        self.assertNotEqual(читання_бібліотеки(волого),
                            читання_бібліотеки(сухо))
        self.assertEqual(читання_бібліотеки(волого), Н.ПРИДАТНА)
        self.assertEqual(читання_бібліотеки(сухо), Н.ВІДГУК_ПЛОСКИЙ)

    def test_невідома_ЄКО_НАЗВАНА_відсутньою_і_числа_не_рухає(self):
        """Рівень придатності рухається з ПОВНОТОЮ входів, і це
        перевіряється окремо в `ПридатністьВходівІНевизначеність`. Тут
        важливе інше: відсутня ЄКО названа ВІДСУТНЬОЮ, а не нулем, і
        точкова оцінка від цього не змінюється ні на крок.
        """
        відома = оцінка("Кукурудза на зерно", self.НОРМА, контекст=self.умови(
            440.0, {"CEC_cmol_kg": 15.0, "organic_matter": 3.0}, 2400.0))
        невідома = оцінка("Кукурудза на зерно", self.НОРМА,
                          контекст=self.умови(440.0))
        self.assertEqual(відома["suitability"], невідома["suitability"])
        self.assertEqual(відома["signed_delta_y_t_ha"],
                         невідома["signed_delta_y_t_ha"])
        self.assertIn("cation_exchange_capacity",
                      невідома["dimensions_absent_on_this_field_season"])
        self.assertNotIn("cation_exchange_capacity",
                         відома["dimensions_absent_on_this_field_season"])
        self.assertIsNone(
            невідома["conditions_read"]["cation_exchange_capacity"])

    def test_контроль_невідповідності_джерела(self):
        """Запис, чия ОСНОВА не та, не оцінюється ВЗАГАЛІ.

        Цей тест знайшов справжній дефект: норма, записана як СТОЯННЯ
        рослин, порівнювалась із довідкою в ПОСІЯНИХ насінинах і
        виходила «придатною». Перевірка одиниці жила після присуду,
        тому присуд уже був хибним. Тепер вона стоїть ПЕРЕД ним.
        """
        r = оцінка("Кукурудза на зерно", 75000.0, Н.РОСЛИН_ГА)
        self.assertEqual(r["state"], Н.ОДИНИЦЯ_НЕ_ТА)
        self.assertEqual(читання_бібліотеки(r), Н.НЕ_ОЦІНЮВАНА)
        self.assertIsNone(r.get("signed_delta_y_t_ha"))
        self.assertTrue(r["no_basis_is_silently_equated_with_another"])
        self.assertEqual(r["recorded_basis"], "ESTABLISHED_PLANTS_PER_HA")
        self.assertEqual(r["model_basis"], "SOWN_SEEDS_PER_HA")
        self.assertIn("stand with a sowing", r["expert_library_why"])

    def test_масштаб_ОДНІЄЇ_речі_лишається_дозволеним(self):
        """Тисячі насінин і насінини — те саме посіяне насіння."""
        тис = оцінка("Кукурудза на зерно", 75.0, Н.ТИС_НАСІНИН_ГА)
        шт = оцінка("Кукурудза на зерно", 75000.0, Н.НАСІНИН_ГА)
        self.assertEqual(читання_бібліотеки(тис), Н.ПРИДАТНА)
        self.assertEqual(читання_бібліотеки(шт), Н.ПРИДАТНА)
        self.assertFalse(НВ.не_можна_масштабувати("SOWN_SEEDS_PER_HA",
                                                  "SOWN_SEEDS_PER_SQ_M"))
        # А між посівом і стоянням — ніколи.
        self.assertTrue(НВ.не_можна_масштабувати(
            "ESTABLISHED_PLANTS_PER_HA", "SOWN_SEEDS_PER_HA"))
        self.assertTrue(НВ.не_можна_масштабувати(
            "PURE_LIVE_SEEDS_PER_SQ_M", "SOWN_SEEDS_PER_SQ_M"))

    def test_гола_довідкова_смуга_НЕ_оцінюється_в_гривні(self):
        """§7.3 · advisory band alone cannot be valuated."""
        д = НВ.довідка("winter_wheat", "SOWN_KG_PER_HA", 259.0)
        self.assertTrue(д["produces_no_money"])
        self.assertTrue(д["produces_no_yield_response"])
        r = оцінка("Пшениця озима", 259.0, "KG_PER_HA")
        self.assertIsNone(
            r.get("expert_modelled_conditional_gross_uah_per_ha"))


class ПоверхняМайбутньогоІБаза(unittest.TestCase):
    """Координатор #6108397864 §1E · інтервал, обидва знаки, названа база."""

    def test_поверхня_це_НАЗВАНІ_точки_а_не_сітка(self):
        r = оцінка("Соняшник", 68.0)
        п = r["forward_response_surface"]
        self.assertGreaterEqual(len(п), 4)
        self.assertTrue(r["surface_points_are_named_rates_not_a_generated_"
                          "grid"])
        for точка in п:
            self.assertTrue(точка["point"])
            self.assertTrue(точка["why_this_point_is_named"])
            self.assertEqual(точка["rate_basis"], "SOWN_SEEDS_PER_HA")

    def test_поверхня_має_ОБИДВА_боки(self):
        r = оцінка("Соняшник", 68.0)
        self.assertTrue(r["surface_has_an_upside"])
        self.assertTrue(r["surface_has_a_downside"])
        self.assertTrue(r["a_downside_is_not_clipped_to_zero"])

    def test_краї_опори_підписані_крайньою_чутливістю(self):
        r = оцінка("Соняшник", 68.0)
        self.assertTrue(
            r["support_edges_are_extreme_sensitivities_not_candidate_"
              "practices"])
        краї = [т for т in r["forward_response_surface"]
                if "TESTED_SUPPORT" in т["point"]]
        self.assertTrue(краї)
        for т in краї:
            self.assertIn("not as a candidate practice",
                          т["why_this_point_is_named"])

    def test_база_майбутнього_НАЗВАНА_проксі_а_не_очікуваний_урожай(self):
        б = оцінка("Соняшник", 68.0)["forward_baseline"]
        self.assertEqual(б["value_t_ha"], 8.4)
        self.assertEqual(б["what_it_is"],
                         "THE_MEASURED_Y0_OF_THE_SEASON_THAT_ALREADY_HAPPENED")
        self.assertTrue(б["is_a_historical_proxy_not_an_expected_future_yield"])
        self.assertIn("never as a prediction", б["why_it_is_used_anyway"])
        self.assertTrue(б["its_uncertainty"])
        self.assertTrue(б["no_future_season_observation_is_used"])
        self.assertTrue(б["no_forecast_is_implied"])

    def test_низький_центральний_високий_на_кожній_числовій_точці(self):
        r = оцінка("Соняшник", 68.0)
        числові = [т for т in r["forward_response_surface"]
                   if т.get("signed_delta_y_t_ha") is not None]
        self.assertTrue(числові)
        for т in числові:
            self.assertIn("signed_delta_y_low_t_ha", т)
            self.assertIn("signed_delta_y_high_t_ha", т)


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
        # Блокер названий, а не загальний. `D18` змінив формулювання, і
        # перевіряємо СУТЬ, а не одне англійське написання: блокер — це
        # саме МТН, і зняла б його виміряна МТН партії.
        знялоб = " ".join(r["what_would_unblock_it"])
        self.assertIn("МТН", знялоб)
        self.assertIn("партії", знялоб)
        self.assertEqual(r["thousand_seed_weight_state"],
                         НВ.БЕЗ_ВИМІРЯНОЇ_ТКВ)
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
