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

    def test_вісім_перевірок_у_оголошеному_порядку(self):
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertEqual([c["check"] for c in п["checks"]],
                         list(АГ.ПЕРЕВІРКИ))
        self.assertEqual(п["checks_total"], 8)

    def test_порожній_вантаж_дає_рамку_а_не_нуль(self):
        """Немає даних — є агрономія. Це НЕ нульовий напрям."""
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertEqual(п["answered_from_this_field"], 1)  # інструменти
        self.assertEqual(п["not_established"], 0)
        self.assertFalse(п["an_unmeasured_check_is_zero"])
        self.assertTrue(п["direction_has_agronomic_content_without_local_data"])

    def test_жодна_перевірка_не_лишається_без_відповіді(self):
        """Ні для одного з дев'яти напрямів, навіть без даних."""
        for к in КЛЮЧІ:
            п = АГ.покриття({"direction_key": к})
            for c in п["checks"]:
                with self.subTest("%s/%s" % (к, c["check"])):
                    self.assertNotEqual(c["state"], АГ.ВІДПОВІДЬ_НЕМА)

    def test_рамкова_перевірка_не_доведена_причина(self):
        п = АГ.покриття(self.ПОРОЖНІЙ)
        self.assertFalse(п["a_framed_check_is_a_proven_cause"])

    def test_виміряне_на_полі_відрізняється_від_рамкового(self):
        п = АГ.покриття({"direction_key": "nutrition",
                         "negative_evidence": ["норма азоту без аналізу"]})
        помилки = next(c for c in п["checks"]
                       if c["check"] == АГ.П_ПОМИЛКИ)
        self.assertEqual(помилки["state"], АГ.ВІДПОВІДЬ_Є)
        self.assertEqual(помилки["from_this_field"],
                         ["норма азоту без аналізу"])
        self.assertTrue(помилки["from_the_framework"])
        сильні = next(c for c in п["checks"] if c["check"] == АГ.П_СИЛЬНІ)
        self.assertEqual(сильні["state"], АГ.ВІДПОВІДЬ_РАМКА)

    def test_порожній_список_не_є_відповіддю(self):
        """`[]` і «є запис» — різні речі."""
        п = АГ.покриття({"direction_key": "tillage",
                         "positive_evidence": []})
        сильні = next(c for c in п["checks"] if c["check"] == АГ.П_СИЛЬНІ)
        self.assertEqual(сильні["state"], АГ.ВІДПОВІДЬ_РАМКА)

    def test_історична_гривня_зарахована_лише_історичною(self):
        історія = {"direction_key": "water", "monetary_headline": {"primary": {
            "is_historical": True, "is_prospective": False,
            "uah_per_ha": "-1959.95"}}}
        п = АГ.покриття(історія)
        c = next(c for c in п["checks"] if c["check"] == АГ.П_ІСТОРІЯ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)
        self.assertEqual(c["uah_per_ha"], "-1959.95")

    def test_майбутня_гривня_не_зараховується_історичною(self):
        """Проспективна сума НЕ закриває історичну перевірку."""
        майбутнє = {"direction_key": "rotation", "monetary_headline": {
            "primary": {"is_historical": False, "is_prospective": True,
                        "uah_per_ha": "3750.00",
                        "why": "історичного числа немає"}}}
        п = АГ.покриття(майбутнє)
        історія = next(c for c in п["checks"] if c["check"] == АГ.П_ІСТОРІЯ)
        можливість = next(c for c in п["checks"] if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual(історія["state"], АГ.ВІДПОВІДЬ_РАМКА)
        self.assertIsNone(історія["uah_per_ha"])
        self.assertEqual(історія["why_not_here"], "історичного числа немає")
        self.assertEqual(можливість["state"], АГ.ВІДПОВІДЬ_Є)

    def test_сценарій_без_заголовка_закриває_перевірку_можливості(self):
        п = АГ.покриття({"direction_key": "sowing", "conditional_scenarios": [
            {"preplanning_gross_uah_per_ha": "1200.00"}]})
        c = next(c for c in п["checks"] if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)

    def test_сценарій_без_гривні_не_закриває_можливості(self):
        п = АГ.покриття({"direction_key": "sowing", "conditional_scenarios": [
            {"preplanning_gross_uah_per_ha": None}]})
        c = next(c for c in п["checks"] if c["check"] == АГ.П_МАЙБУТНЄ)
        self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_РАМКА)

    def test_інструменти_є_завжди_бо_не_залежать_від_даних(self):
        for к in КЛЮЧІ:
            п = АГ.покриття({"direction_key": к})
            c = next(c for c in п["checks"] if c["check"] == АГ.П_ІНСТРУМЕНТИ)
            with self.subTest(к):
                self.assertEqual(c["state"], АГ.ВІДПОВІДЬ_Є)
                self.assertGreaterEqual(c["instruments_visible"], 5)

    def test_вода_й_точність_не_мають_власних_рішень_у_покритті(self):
        for к in ("water", "precision"):
            п = АГ.покриття({"direction_key": к})
            c = next(c for c in п["checks"] if c["check"] == АГ.П_ІНСТРУМЕНТИ)
            with self.subTest(к):
                self.assertEqual(c["decided_here"], [])

    def test_невизначеність_завжди_названа(self):
        for к in КЛЮЧІ:
            п = АГ.покриття({"direction_key": к})
            c = next(c for c in п["checks"] if c["check"] == АГ.П_ДОКАЗ)
            with self.subTest(к):
                self.assertTrue(c["uncertainty_named"])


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
