# -*- coding: utf-8 -*-
"""Сторожі агрономічної рамки дев'яти напрямів.

Кожен тест стереже одну межу: усі дев'ять напрямів опрацьовані однаково
глибоко, жоден не є головним прикладом, рамка не несе власних чисел і не
стає доведеною причиною, невиміряна перевірка не стає нулем, природне
обмеження не стає помилкою агронома, збереження робочої практики лишається
варіантом, а текст написаний мовою агронома, а не розробника.
"""
import pathlib
import re
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import КЛЮЧІ  # noqa: E402
from app.core.напрями import агрономія as АГ  # noqa: E402
from app.core.напрями import інструменти as ІН  # noqa: E402

# Мінімальна глибина КОЖНОГО напряму. Числа тут — не агрономія, а межа
# рівноправності: вони стережуть, щоб жоден напрям не став декоративним.
МІН = {"parameters_that_define_this_direction": 5,
       "mechanisms_of_influence": 3,
       "strengths_to_look_for": 2,
       "practice_errors_to_look_for": 3,
       "natural_limits_and_risks": 2,
       "competing_explanations": 3,
       "available_decisions": 3,
       "interactions_with_other_directions": 3}


class ВсіДевʼятьОднаковоГлибокі(unittest.TestCase):

    def test_рамка_є_для_кожного_з_девʼяти(self):
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertIsNotNone(АГ.рамка(к))

    def test_рамки_для_вигаданого_напряму_немає(self):
        self.assertIsNone(АГ.рамка("вигадка"))
        self.assertIsNone(АГ.покриття({"direction_key": "вигадка"}))

    def test_кожен_напрям_проходить_мінімальну_глибину(self):
        for к in КЛЮЧІ:
            р = АГ.рамка(к)
            for поле, мінімум in МІН.items():
                with self.subTest("%s/%s" % (к, поле)):
                    self.assertGreaterEqual(
                        len(р[поле]), мінімум,
                        "напрям %s недостатньо опрацьований у %s" % (к, поле))

    def test_кожен_напрям_має_власне_питання(self):
        питання = {}
        for к in КЛЮЧІ:
            п = АГ.рамка(к)["agronomic_question"]
            with self.subTest(к):
                self.assertTrue(п.strip().endswith("?"))
                self.assertNotIn(п, питання, "питання напрямів повторюються")
            питання[п] = к

    def test_жоден_напрям_не_головний(self):
        с = АГ.специфікація()
        self.assertTrue(с["no_direction_is_the_main_example"])
        self.assertTrue(с["every_direction_is_framed_to_the_same_depth"])

    def test_відповідність_культури_полю_лише_параметр_ротації(self):
        """Crop Affinity — ОДИН підпункт ротації, не центр системи."""
        назви = [п["name"] for п in АГ.рамка("rotation")[
            "parameters_that_define_this_direction"]]
        self.assertIn("Відповідність культури полю", назви)
        self.assertTrue(АГ.специфікація()[
            "crop_affinity_is_one_parameter_of_rotation"])
        # І його немає як окремого напряму чи інструмента.
        self.assertNotIn("crop_affinity", КЛЮЧІ)
        self.assertNotIn("action.crop_affinity", ІН.ІНСТРУМЕНТИ)

    def test_кількість_взаємодій_симетрична_за_змістом(self):
        """Названий сусід мусить існувати серед дев'яти ключів."""
        for к in КЛЮЧІ:
            for в in АГ.рамка(к)["interactions_with_other_directions"]:
                with self.subTest("%s→%s" % (к, в["direction_key"])):
                    self.assertIn(в["direction_key"], КЛЮЧІ)
                    self.assertNotEqual(в["direction_key"], к)


class РамкаНеПричинаЙНеЧисло(unittest.TestCase):

    def test_рамка_не_несе_власних_порогів(self):
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertFalse(АГ.рамка(к)[
                    "framework_contains_its_own_thresholds_or_coefficients"])

    def test_числові_авторитети_названі_а_не_продубльовані(self):
        а = АГ.специфікація()["numeric_authorities"]
        self.assertIn("parameter_authority", а["parameters"])
        self.assertIn("norms", а["norms"])
        self.assertIn("гроші", а["price"])
        self.assertIn("P1 / P2", а["causes"])

    def test_у_рамці_немає_чисел_із_одиницями(self):
        """Жодного порога, коефіцієнта чи норми в клієнтському тексті."""
        підозрілі = re.compile(
            r"\d+(?:[.,]\d+)?\s*(?:%|кг|т/га|грн|мм|°C|МПа|см)")
        for к in КЛЮЧІ:
            for текст in _усі_тексти(АГ.рамка(к)):
                with self.subTest("%s: %s" % (к, текст[:40])):
                    self.assertIsNone(підозрілі.search(текст),
                                      "число з одиницею в рамці: %r" % текст)

    def test_рамка_не_є_доведеною_причиною(self):
        с = АГ.специфікація()
        self.assertFalse(с["framework_is_a_proven_cause"])
        self.assertFalse(с["unmeasured_is_zero"])
        self.assertFalse(с["money_present"])
        self.assertFalse(с["nine_directions_sum_to_the_physical_shortfall"])
        self.assertFalse(с["interaction_effects_are_additive"])

    def test_інструменти_не_перелічені_вдруге(self):
        """Двох переліків важелів бути не може."""
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertIn("інструменти.py", АГ.рамка(к)[
                    "instruments_source"])


class ПриродаНеПомилкаАгронома(unittest.TestCase):

    def test_природне_обмеження_не_помилка(self):
        self.assertFalse(АГ.специфікація()[
            "natural_limit_is_an_agronomist_mistake"])
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertFalse(АГ.рамка(к)[
                    "natural_limit_is_an_agronomist_mistake"])

    def test_вода_прямо_каже_що_погода_некерована(self):
        ризики = " ".join(АГ.рамка("water")["natural_limits_and_risks"])
        self.assertIn("дощ не можна внести", ризики)

    def test_збереження_робочої_практики_є_варіантом(self):
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertTrue(АГ.рамка(к)[
                    "maintaining_a_working_practice_is_an_option"])

    def test_кожен_напрям_має_що_зберігати(self):
        """Позитивна особливість поля — теж інсайт."""
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertTrue(АГ.рамка(к)["strengths_to_look_for"])


class ДваГрошовіКонтуриОкремо(unittest.TestCase):

    def test_кожен_напрям_каже_які_гроші_в_ньому_можливі(self):
        for к in КЛЮЧІ:
            г = АГ.рамка(к)["money_contours"]
            with self.subTest(к):
                self.assertTrue(г["historical"])
                self.assertTrue(г["prospective"])

    def test_історія_й_можливість_не_одні_гроші(self):
        for к in КЛЮЧІ:
            with self.subTest(к):
                self.assertFalse(АГ.рамка(к)[
                    "historical_and_prospective_are_the_same_money"])

    def test_точність_не_має_історичної_гривні_за_побудовою(self):
        г = АГ.рамка("precision")["money_contours"]
        self.assertIn("за побудовою", г["historical"])
        self.assertIn("УНИКНЕНА ВАРТІСТЬ", г["prospective"])

    def test_вода_не_обіцяє_виправити_погоду(self):
        г = АГ.рамка("water")["money_contours"]
        self.assertIn("Погоду виправити не можна", г["prospective"])
        self.assertIn("АДАПТАЦІЇ", г["prospective"])

    def test_перевитрата_живлення_інші_гроші(self):
        г = АГ.рамка("nutrition")["money_contours"]
        self.assertIn("ПЕРЕВИТРАТА", г["cost_avoidance"])
        self.assertIn("не складають", г["cost_avoidance"])

    def test_сівба_після_вікна_не_історичний_вирок(self):
        г = АГ.рамка("sowing")["money_contours"]
        self.assertIn("НЕ є історичним", г["historical"])


class ВісімПеревірокПокриття(unittest.TestCase):

    ПОРОЖНІЙ = {"direction_key": "liming"}

    def _перевірка(self, вантаж, імʼя):
        return next(c for c in АГ.покриття(вантаж)["checks"]
                    if c["check"] == імʼя)

    def test_вісім_перевірок_у_оголошеному_порядку(self):
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertEqual([c["check"] for c in п["checks"]],
                         list(АГ.ПЕРЕВІРКИ))
        self.assertEqual(п["checks_total"], 8)

    def test_порожній_вантаж_нічого_не_вимірює(self):
        """РЕГРЕСІЯ. Раніше статичні ребра FF-A давали `ANSWERED`."""
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertEqual(п["answered_from_this_field"], 0)
        self.assertEqual(п["framed_but_not_measured_here"], 8)
        self.assertEqual(п["not_established"], 0)
        self.assertFalse(п["an_unmeasured_check_is_zero"])
        self.assertTrue(п["direction_has_agronomic_content_without_local_data"])

    def test_жодна_перевірка_не_лишається_без_відповіді(self):
        for к in КЛЮЧІ:
            п = АГ.покриття({"direction_key": к})
            for c in п["checks"]:
                with self.subTest("%s/%s" % (к, c["check"])):
                    self.assertNotEqual(c["state"], АГ.ВІДПОВІДЬ_НЕМА)
                    self.assertTrue(c["state_label"])

    def test_рамкова_перевірка_не_доведена_причина(self):
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertFalse(п["a_framed_check_is_a_proven_cause"])
        self.assertFalse(п["a_transferred_check_was_measured_here"])

    def test_порожній_список_не_є_відповіддю(self):
        c = self._перевірка({"direction_key": "tillage",
                             "positive_evidence": []}, АГ.П_СИЛЬНІ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)


class ПоходженняВирішуєРівень(unittest.TestCase):
    """РЕГРЕСІЯ. Непорожній рядок зараховувався як «виміряно тут»."""

    def _з_походженням(self, походження):
        return {"direction_key": "nutrition",
                "negative_evidence": ["норма азоту без аналізу"],
                "evidence_origin": походження}

    def test_запис_і_вимір_це_виміряно_тут(self):
        for походження in ("DIRECT_MEASUREMENT", "OBSERVED_RECORD"):
            with self.subTest(походження):
                c = next(c for c in АГ.покриття(
                    self._з_походженням(походження))["checks"]
                    if c["check"] == АГ.П_ПОМИЛКИ)
                self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)

    def test_похідне_обчислення_не_вимір(self):
        c = next(c for c in АГ.покриття(
            self._з_походженням("DERIVED_CALCULATION"))["checks"]
            if c["check"] == АГ.П_ПОМИЛКИ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_ПОХІДНА)

    def test_перенесене_не_виміряно_тут(self):
        for походження in ("MODELLED_ESTIMATE", "TRANSFERRED_BENCHMARK",
                           "EXTERNAL_RESEARCH", "NORMATIVE_RULE",
                           "EXPERT_RULE", "LOCAL_ASSOCIATION"):
            with self.subTest(походження):
                c = next(c for c in АГ.покриття(
                    self._з_походженням(походження))["checks"]
                    if c["check"] == АГ.П_ПОМИЛКИ)
                self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_ПЕРЕНЕСЕНА)

    def test_невідоме_походження_лишає_рамку(self):
        """Невідоме походження НЕ підвищує перевірку до виміру."""
        for походження in (None, "", "UNKNOWN_ORIGIN", "вигадка"):
            with self.subTest(repr(походження)):
                c = next(c for c in АГ.покриття(
                    self._з_походженням(походження))["checks"]
                    if c["check"] == АГ.П_ПОМИЛКИ)
                self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)

    def test_словник_походжень_не_дублюється(self):
        с = АГ.специфікація()
        self.assertEqual(с["evidence_origin_vocabulary"],
                         "app/core/evidence_runtime.py")
        self.assertFalse(с["evidence_origin_is_restated_here"])
        self.assertFalse(
            с["a_nonempty_evidence_string_counts_as_measured_here"])

    def test_походження_їде_в_перевірку_доказу(self):
        c = next(c for c in АГ.покриття({
            "direction_key": "water", "evidence_strength": "LOW",
            "evidence_origin": "TRANSFERRED_BENCHMARK"})["checks"]
            if c["check"] == АГ.П_ДОКАЗ)
        self.assertEqual(c["evidence_origin"], "TRANSFERRED_BENCHMARK")
        self.assertEqual(c["evidence_origin_classifies_as"],
                         АГ.ВІДПОВІДЬ_ПЕРЕНЕСЕНА)


class КаталогНеПольовийФакт(unittest.TestCase):
    """РЕГРЕСІЯ. Наявність ребра FF-A давала `ANSWERED` на порожньому полі."""

    def test_каталог_без_виведеної_дії_лишається_рамкою(self):
        for к in КЛЮЧІ:
            c = next(c for c in АГ.покриття({"direction_key": к})["checks"]
                     if c["check"] == АГ.П_ІНСТРУМЕНТИ)
            with self.subTest(к):
                self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)
                self.assertGreaterEqual(c["instruments_in_the_catalogue"], 5)
                self.assertFalse(c["catalogue_presence_is_field_applicability"])
                self.assertIn("proves nothing about THIS",
                              c["why_catalogue_is_not_enough"])

    def test_виведена_дія_без_джерельного_відгуку_ще_не_вимір(self):
        c = next(c for c in АГ.покриття({
            "direction_key": "protection",
            "possible_actions": [{"action_id": "action.rotate_moa"}]
            })["checks"] if c["check"] == АГ.П_ІНСТРУМЕНТИ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)
        self.assertEqual(c["surfaced_by_this_field"], ["action.rotate_moa"])
        self.assertFalse(c["a_sourced_response_exists_here"])

    def test_виведена_дія_з_джерельним_відгуком_це_вимір(self):
        c = next(c for c in АГ.покриття({
            "direction_key": "protection",
            "possible_actions": [{"action_id": "action.rotate_moa"}],
            "conditional_response": "CONDITIONAL_RESPONSE_SUPPORTED",
            })["checks"] if c["check"] == АГ.П_ІНСТРУМЕНТИ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)
        self.assertTrue(c["a_sourced_response_exists_here"])

    def test_сценарій_із_джерелом_теж_рахується(self):
        c = next(c for c in АГ.покриття({
            "direction_key": "rotation",
            "possible_actions": [{"action_id": "action.adjust_rotation"}],
            "conditional_scenarios": [{"response_model": "response.rotation"}],
            })["checks"] if c["check"] == АГ.П_ІНСТРУМЕНТИ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)

    def test_специфікація_забороняє_каталожну_застосовність(self):
        self.assertFalse(АГ.специфікація()[
            "catalogue_presence_counts_as_field_applicability"])


class ГрошіЧитаютьсяЗаТипом(unittest.TestCase):
    """РЕГРЕСІЯ. Покриття читало лише `primary` і плутало контури."""

    def _вантаж(self, **типи):
        return {"direction_key": "water",
                "monetary_headline": {
                    "primary": {"money_type": next(iter(типи), None)},
                    "by_money_type": типи}}

    def test_суворий_історичний_це_вимір(self):
        c = next(c for c in АГ.покриття(self._вантаж(
            STRICT_HISTORICAL_ATTRIBUTION={
                "money_type": "STRICT_HISTORICAL_ATTRIBUTION",
                "uah_per_ha": "-1959.95"}))["checks"]
            if c["check"] == АГ.П_ІСТОРІЯ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)
        self.assertEqual(c["strict_uah_per_ha"], "-1959.95")

    def test_перенесена_діагностика_не_бронь(self):
        c = next(c for c in АГ.покриття(self._вантаж(
            HISTORICAL_DIAGNOSTIC_TRANSFERRED={
                "money_type": "HISTORICAL_DIAGNOSTIC_TRANSFERRED",
                "uah_per_ha": "-800.00"}))["checks"]
            if c["check"] == АГ.П_ІСТОРІЯ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_ПЕРЕНЕСЕНА)
        self.assertEqual(c["transferred_diagnostic_uah_per_ha"], "-800.00")
        self.assertIsNone(c["strict_uah_per_ha"])
        self.assertFalse(c["transferred_diagnostic_is_a_booked_cause"])

    def test_проспективна_сума_не_закриває_історію(self):
        """`primary` міг бути проспективним — історія читала його."""
        вантаж = {"direction_key": "rotation", "monetary_headline": {
            "primary": {"money_type": "PROSPECTIVE_ACTION_GROSS",
                        "uah_per_ha": "3750.00", "is_prospective": True},
            "by_money_type": {"PROSPECTIVE_ACTION_GROSS": {
                "money_type": "PROSPECTIVE_ACTION_GROSS",
                "uah_per_ha": "3750.00"}}}}
        п = АГ.покриття(вантаж)
        історія = next(c for c in п["checks"] if c["check"] == АГ.П_ІСТОРІЯ)
        майбутнє = next(c for c in п["checks"] if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual(історія["state"], АГ.ВІДПОВІДЬ_РАМКА)
        self.assertIsNone(історія["strict_uah_per_ha"])
        self.assertEqual(майбутнє["state"], АГ.ВІДПОВІДЬ_ПЕРЕНЕСЕНА)

    def test_історичний_заголовок_не_ховає_проспективної_суми(self):
        """І навпаки: `primary` історичний, а проспективна сума є."""
        вантаж = self._вантаж(
            STRICT_HISTORICAL_ATTRIBUTION={
                "money_type": "STRICT_HISTORICAL_ATTRIBUTION",
                "uah_per_ha": "-1959.95"},
            PROSPECTIVE_ACTION_GROSS={
                "money_type": "PROSPECTIVE_ACTION_GROSS",
                "uah_per_ha": "3750.00"})
        п = АГ.покриття(вантаж)
        майбутнє = next(c for c in п["checks"] if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual(майбутнє["state"], АГ.ВІДПОВІДЬ_ПЕРЕНЕСЕНА)
        self.assertEqual(майбутнє["typed_records"][0]["uah_per_ha"],
                         "3750.00")

    def test_просторова_економія_читається_окремо(self):
        c = next(c for c in АГ.покриття(self._вантаж(
            SPATIAL_COST_AVOIDANCE={"money_type": "SPATIAL_COST_AVOIDANCE",
                                    "uah_per_ha": "420.00"}))["checks"]
            if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual([з["money_type"] for з in c["typed_records"]],
                         ["SPATIAL_COST_AVOIDANCE"])

    def test_типи_не_сумуються(self):
        п = АГ.покриття(self._вантаж(
            STRICT_HISTORICAL_ATTRIBUTION={
                "money_type": "STRICT_HISTORICAL_ATTRIBUTION",
                "uah_per_ha": "-1000.00"},
            HISTORICAL_DIAGNOSTIC_TRANSFERRED={
                "money_type": "HISTORICAL_DIAGNOSTIC_TRANSFERRED",
                "uah_per_ha": "-500.00"}))
        історія = next(c for c in п["checks"] if c["check"] == АГ.П_ІСТОРІЯ)
        self.assertTrue(історія["records_are_not_summed"])
        self.assertEqual(len(історія["typed_records"]), 2)
        self.assertNotIn("-1500", str(історія))
        self.assertFalse(АГ.специфікація()["money_records_are_summed"])

    def test_заблокована_сума_несе_причину(self):
        c = next(c for c in АГ.покриття(self._вантаж(
            STRICT_HISTORICAL_ATTRIBUTION={
                "money_type": "STRICT_HISTORICAL_ATTRIBUTION",
                "uah_per_ha": None,
                "why": "еталон сезону не придатний"}))["checks"]
            if c["check"] == АГ.П_ІСТОРІЯ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)
        self.assertEqual(c["why_not_here"], "еталон сезону не придатний")

    def test_покриття_більше_не_читає_лише_primary(self):
        с = АГ.специфікація()
        self.assertTrue(с["coverage_reads_typed_money_records"])
        self.assertFalse(с["coverage_reads_only_the_primary_headline"])


class ЦеЩеНеFFB(unittest.TestCase):
    """Рамка плюс покриття не є польовим Decision Case — і каже це."""

    def test_покриття_прямо_каже_що_це_не_case(self):
        п = АГ.покриття({"direction_key": "water"})
        self.assertFalse(п["is_a_field_specific_decision_case"])
        self.assertFalse(п["ff_b_decision_case_implemented"])
        self.assertGreaterEqual(len(п["what_ff_b_still_requires"]), 5)

    def test_специфікація_не_оголошує_ff_b_виконаним(self):
        с = АГ.специфікація()
        self.assertFalse(с["ff_b_decision_case_implemented"])
        self.assertFalse(с["framework_plus_coverage_equals_ff_b"])
        self.assertFalse(с["is_a_field_specific_decision_case"])

    def test_названо_саме_чого_бракує(self):
        бракує = " ".join(АГ.покриття({"direction_key": "water"})[
            "what_ff_b_still_requires"])
        self.assertIn("Case identity", бракує)
        self.assertIn("persisted findings", бракує)


class МовоюАгронома(unittest.TestCase):
    """Клієнтський екран — не записник розробника."""

    СМІТТЯ = ("action.", "cause.", "direction_key", "TODO", "FIXME", "null",
              "None", "payload", "API", "lifecycle", "def ", "self.")

    def test_жодного_службового_сміття(self):
        for к in КЛЮЧІ:
            for текст in _усі_тексти(АГ.рамка(к)):
                for сміття in self.СМІТТЯ:
                    with self.subTest("%s/%s" % (к, сміття)):
                        self.assertNotIn(сміття, текст)

    def test_текст_українською_без_латинських_термінів(self):
        for к in КЛЮЧІ:
            for текст in _усі_тексти(АГ.рамка(к)):
                with self.subTest("%s: %s" % (к, текст[:40])):
                    self.assertRegex(текст, r"[а-яіїєґА-ЯІЇЄҐ]")
                    без_ph = текст.replace("pH", "")
                    self.assertIsNone(re.search(r"[A-Za-z]{3,}", без_ph),
                                      "латинський термін: %r" % текст)

    def test_назви_перевірок_українською(self):
        for ім in АГ.ПЕРЕВІРКИ:
            with self.subTest(ім):
                self.assertRegex(АГ.ПЕРЕВІРКА_НАЗВА[ім], r"[а-яіїєґА-ЯІЇЄҐ]")

    def test_кожен_параметр_каже_чому_він_важливий(self):
        for к in КЛЮЧІ:
            for п in АГ.рамка(к)["parameters_that_define_this_direction"]:
                with self.subTest("%s/%s" % (к, п["name"])):
                    self.assertTrue(п["why_it_matters"].strip())
                    self.assertTrue(п["why_it_matters"].rstrip().endswith("."))

    def test_кожен_механізм_каже_як_він_діє(self):
        for к in КЛЮЧІ:
            for м in АГ.рамка(к)["mechanisms_of_influence"]:
                with self.subTest("%s/%s" % (к, м["name"])):
                    self.assertTrue(м["how_it_works"].strip())


class РамкаНеНазиваєКультур(unittest.TestCase):
    """РЕГРЕСІЯ, ЯКУ СТЕРЕЖЕ ЦЕЙ КЛАС.

    Рамка їде в payload КОЖНОГО поля КОЖНОГО господарства. Назва
    конкретної культури в ній читається сторожею ізоляції як перетік
    даних одного господарства в інше — і читається правильно. Перша
    редакція рамки називала дві культури в помилках ротації і валила
    `test_кількісно_екран_03.ДваГосподарства.test_дані_не_перетікають`.
    """

    # Назви, які справді трапляються в журналах господарств.
    КУЛЬТУРИ = ("Пшениця", "пшениц", "Жито", "жито", "Кукурудза",
                "кукурудз", "Соняшник", "соняшник", "Ріпак", "ріпак",
                "Соя", "Горох", "горох", "Ячмінь", "ячмін", "Овес",
                "Буряк", "буряк", "Люцерна", "люцерн")

    def test_у_рамці_немає_назв_культур(self):
        for к in КЛЮЧІ:
            for текст in _усі_тексти(АГ.рамка(к)):
                for назва in self.КУЛЬТУРИ:
                    with self.subTest("%s/%s" % (к, назва)):
                        self.assertNotIn(
                            назва, текст,
                            "назва культури в рамці читатиметься як перетік "
                            "даних між господарствами: %r" % текст)

    def test_у_грошових_контурах_немає_назв_культур(self):
        for к in КЛЮЧІ:
            for текст in АГ.ГРОШІ[к].values():
                for назва in self.КУЛЬТУРИ:
                    with self.subTest("%s/%s" % (к, назва)):
                        self.assertNotIn(назва, текст)

    def test_категорії_замість_назв_лишились(self):
        """Зміст не втрачено: мова йде про категорію культур."""
        помилки = " ".join(АГ.рамка("rotation")["practice_errors_to_look_for"])
        self.assertIn("чутливістю до власних хвороб", помилки)

def _усі_тексти(вузол):
    """Усі клієнтські рядки рамки · крім службових шляхів і назв модулів."""
    пропустити = {"instruments_source", "numeric_authorities",
                  "direction_key"}
    вихід = []

    def обійти(в, ключ=None):
        if ключ in пропустити:
            return
        if isinstance(в, str):
            вихід.append(в)
        elif isinstance(в, dict):
            for к, з in в.items():
                обійти(з, к)
        elif isinstance(в, (list, tuple)):
            for з in в:
                обійти(з, ключ)

    обійти(вузол)
    return вихід


if __name__ == "__main__":
    unittest.main(verbosity=2)
