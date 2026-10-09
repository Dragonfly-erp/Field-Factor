# -*- coding: utf-8 -*-
"""Сторожі прив'язки 28 канонічних інструментів до дев'яти напрямів.

Кожен тест стереже одну межу: тожсамість не вигадується, власник рішення
рівно один, повторна поява інструмента не стає другою дією чи другою
гривнею, розміщення культури лишається за ротацією, вода й точність не
стають солверами, REGISTER_ONLY не стає готовою рекомендацією, а механізм
у пелюстці написаний мовою агронома, а не службовим кодом.
"""
import pathlib
import re
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import canonical_registry as КР  # noqa: E402
from app.core.напрями import КЛЮЧІ  # noqa: E402
from app.core.напрями import інструменти as ІН  # noqa: E402
from app.core.напрями import оцінювачі as ОЦ  # noqa: E402


class ТожсамістьНеВигадується(unittest.TestCase):

    def test_рівно_двадцять_вісім_інструментів(self):
        self.assertEqual(len(ІН.ІНСТРУМЕНТИ), 28)
        self.assertEqual(ІН.специфікація()["action_count"], 28)

    def test_сімнадцять_чинних_і_одинадцять_реєстрових(self):
        с = ІН.специфікація()
        self.assertEqual(len(с["active_action_ids"]), 17)
        self.assertEqual(len(с["register_only_action_ids"]), 11)

    def test_життєвий_цикл_читається_з_реєстру_а_не_повторюється(self):
        """Двох правд про один ID бути не може."""
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                self.assertEqual(і["lifecycle_state"],
                                 КР.get_entity(action_id).lifecycle_state)

    def test_кожен_ід_є_канонічною_дією(self):
        for action_id in ІН.ІНСТРУМЕНТИ:
            with self.subTest(action_id):
                self.assertTrue(КР.has_entity(action_id))
                self.assertEqual(КР.get_entity(action_id).semantic_type,
                                 КР.SemanticType.ACTION)

    def test_матриця_покриває_всі_канонічні_дії_реєстру(self):
        """Ні більше, ні менше: саме ті 28, що в каталозі."""
        канонічні = {е.canonical_id for е in КР.all_entities()
                     if е.semantic_type == КР.SemanticType.ACTION}
        self.assertEqual(set(ІН.ІНСТРУМЕНТИ), канонічні)

    def test_вигаданих_інструментів_немає(self):
        for вигадка in ("action.crop_affinity", "action.variable_rate",
                        "action.crop_placement", "action.vra"):
            with self.subTest(вигадка):
                self.assertNotIn(вигадка, ІН.ІНСТРУМЕНТИ)
                self.assertFalse(КР.has_entity(вигадка))
        с = ІН.специфікація()
        self.assertFalse(с["crop_affinity_is_a_canonical_action"])
        self.assertFalse(с["variable_rate_is_a_canonical_action"])
        self.assertFalse(с["new_canonical_ids_created"])
        self.assertFalse(с["second_catalogue_created"])


class ОдинВласникРішення(unittest.TestCase):

    def test_кожен_інструмент_має_рівно_один_напрям_рішення(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                свої = [к for к, р in і["directions"].items()
                        if р["role"] == ІН.РОЛЬ_РІШЕННЯ]
                self.assertEqual(свої, [і["decision_direction"]])

    def test_власник_рішення_із_переліку_солверів(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                self.assertIn(і["solver_owner"], ІН.СОЛВЕРИ)

    def test_збірка_валить_два_власники_рішення(self):
        """ПЕРЕВІРКА НА СИНТЕТИЧНОМУ ВХОДІ, не на чинній матриці."""
        підробка = (("action.place_crop", ІН.С_РОТАЦІЯ, (
            ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "перший власник"),
            ІН._р("hybrid", ІН.РОЛЬ_РІШЕННЯ, "другий власник"))),)
        with self.assertRaises(ValueError) as кейс:
            ІН.зібрати(підробка)
        self.assertIn("РІВНО одне", str(кейс.exception))

    def test_збірка_валить_ДУБЛЬ_ІНСТРУМЕНТА(self):
        """A1 · РЕГРЕСІЯ. Друге визначення тихо затирало перше."""
        підробка = (
            ("action.place_crop", ІН.С_РОТАЦІЯ, (
                ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "перше визначення"),)),
            ("action.place_crop", ІН.С_ГІБРИД, (
                ІН._р("hybrid", ІН.РОЛЬ_РІШЕННЯ, "друге визначення"),)),
        )
        with self.assertRaises(ValueError) as кейс:
            ІН.зібрати(підробка)
        повідомлення = str(кейс.exception)
        self.assertIn("дубль інструмента", повідомлення)
        self.assertIn("action.place_crop", повідомлення)
        # Повідомлення називає ПЕРШОГО власника, щоб було видно, що саме
        # затерлося б.
        self.assertIn(ІН.С_РОТАЦІЯ, повідомлення)

    def test_дубль_із_тим_самим_власником_теж_валить(self):
        підробка = (("action.liming", ІН.С_МЕЛІОРАЦІЯ, (
                        ІН._р("liming", ІН.РОЛЬ_РІШЕННЯ, "раз"),)),
                    ("action.liming", ІН.С_МЕЛІОРАЦІЯ, (
                        ІН._р("liming", ІН.РОЛЬ_РІШЕННЯ, "два"),)))
        with self.assertRaises(ValueError):
            ІН.зібрати(підробка)

    def test_чинна_матриця_дублів_не_має(self):
        ід = [action_id for action_id, _, _ in ІН._МАТРИЦЯ]
        self.assertEqual(len(ід), len(set(ід)))
        self.assertTrue(ІН.специфікація()["duplicate_action_id_is_rejected"])
        self.assertFalse(
            ІН.специфікація()["duplicate_action_id_silently_overwrites"])

    def test_збірка_валить_інструмент_без_власника(self):
        підробка = (("action.place_crop", ІН.С_РОТАЦІЯ, (
            ІН._р("water", ІН.РОЛЬ_ДІАГНОЗ, "лише погляд"),)),)
        with self.assertRaises(ValueError):
            ІН.зібрати(підробка)

    def test_збірка_валить_невідомий_ід(self):
        підробка = (("action.crop_affinity", ІН.С_РОТАЦІЯ, (
            ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "вигадка"),)),)
        with self.assertRaises(КР.UnknownCanonicalId):
            ІН.зібрати(підробка)

    def test_збірка_валить_невідомий_напрям_роль_і_солвер(self):
        for підробка in (
            (("action.place_crop", ІН.С_РОТАЦІЯ, (
                ІН._р("вигадка", ІН.РОЛЬ_РІШЕННЯ, "х"),)),),
            (("action.place_crop", ІН.С_РОТАЦІЯ, (
                ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "х"),
                ІН._р("water", "ВИГАДАНА_РОЛЬ", "х"))),),
            (("action.place_crop", "ВИГАДАНИЙ_СОЛВЕР", (
                ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "х"),)),),
            (("action.place_crop", ІН.С_РОТАЦІЯ, (
                ІН._р("rotation", ІН.РОЛЬ_РІШЕННЯ, "х"),
                ІН._р("rotation", ІН.РОЛЬ_ДІАГНОЗ, "дубль"))),),
        ):
            with self.subTest(підробка[0][1]):
                with self.assertRaises(ValueError):
                    ІН.зібрати(підробка)


class РозміщенняКультуриЗаРотацією(unittest.TestCase):
    """DEC-033 · Rotation Solver — ЄДИНИЙ власник розміщення культури."""

    def test_розміщення_культури_належить_ротації(self):
        і = ІН.ІНСТРУМЕНТИ["action.place_crop"]
        self.assertEqual(і["decision_direction"], "rotation")
        self.assertEqual(і["solver_owner"], ІН.С_РОТАЦІЯ)

    def test_гібрид_бачить_розміщення_лише_як_обмеження(self):
        ребро = ІН.ІНСТРУМЕНТИ["action.place_crop"]["directions"]["hybrid"]
        self.assertEqual(ребро["role"], ІН.РОЛЬ_ОБМЕЖЕННЯ)

    def test_вибір_гібрида_належить_напряму_гібрида(self):
        і = ІН.ІНСТРУМЕНТИ["action.select_hybrid"]
        self.assertEqual(і["decision_direction"], "hybrid")
        self.assertEqual(і["solver_owner"], ІН.С_ГІБРИД)

    def test_ротація_бачить_гібрид_лише_як_обмеження(self):
        """Культура — вхід для гібрида, а не його частина."""
        ребро = ІН.ІНСТРУМЕНТИ["action.select_hybrid"]["directions"]["rotation"]
        self.assertEqual(ребро["role"], ІН.РОЛЬ_ОБМЕЖЕННЯ)

    def test_пересів_іншою_культурою_обмежений_ротацією(self):
        ребро = ІН.ІНСТРУМЕНТИ["action.evaluate_reseeding"]["directions"][
            "rotation"]
        self.assertEqual(ребро["role"], ІН.РОЛЬ_ОБМЕЖЕННЯ)

    def test_специфікація_називає_обох_власників(self):
        с = ІН.специфікація()
        self.assertEqual(с["crop_placement_owner"], ІН.С_РОТАЦІЯ)
        self.assertEqual(с["hybrid_choice_owner"], ІН.С_ГІБРИД)


class ВодаЙТочністьНеСолвери(unittest.TestCase):
    """Це НАМІР Власника (DEC-033), а не прогалина матриці."""

    def test_вода_не_ухвалює_рішень_і_каже_чому(self):
        п = ІН.покриття()["water"]
        self.assertFalse(п["owns_a_decision"])
        self.assertIn("дощ не можна внести", п["why_no_own_decision"])

    def test_точність_не_ухвалює_рішень_і_каже_чому(self):
        п = ІН.покриття()["precision"]
        self.assertFalse(п["owns_a_decision"])
        self.assertIn("спосіб виконання", п["why_no_own_decision"])

    def test_роль_точності_завжди_просторова(self):
        for р in ІН.інструменти_напряму("precision"):
            with self.subTest(р["action_id"]):
                self.assertEqual(р["role"], ІН.РОЛЬ_ПРОСТІР)

    def test_вода_лише_діагноз_або_обмеження(self):
        for р in ІН.інструменти_напряму("water"):
            with self.subTest(р["action_id"]):
                self.assertIn(р["role"], (ІН.РОЛЬ_ДІАГНОЗ, ІН.РОЛЬ_ОБМЕЖЕННЯ))

    def test_солверів_води_й_точності_не_створено(self):
        с = ІН.специфікація()
        self.assertFalse(с["water_solver_exists"])
        self.assertFalse(с["precision_solver_exists"])
        self.assertFalse(с["matrix_implements_a_solver"])

    def test_напрям_із_власними_рішеннями_не_має_виправдання(self):
        for к in ("hybrid", "sowing", "nutrition", "rotation", "protection",
                  "tillage", "liming"):
            with self.subTest(к):
                self.assertIsNone(ІН.напрям_без_власного_рішення(к))


class ЖодногоФаворитаСередНапрямів(unittest.TestCase):
    """Кожна з дев'яти пелюсток має живі важелі, а не порожнє місце."""

    def test_усі_девʼять_ключів_присутні(self):
        self.assertEqual(list(ІН.специфікація()["direction_keys"]),
                         list(КЛЮЧІ))

    def test_кожен_напрям_бачить_хоч_один_інструмент(self):
        for к, п in ІН.покриття().items():
            with self.subTest(к):
                self.assertGreater(п["instruments_visible"], 0)

    def test_кожен_напрям_бачить_щонайменше_пʼять_інструментів(self):
        """Щоб жоден напрям не лишився декоративним."""
        for к, п in ІН.покриття().items():
            with self.subTest(к):
                self.assertGreaterEqual(п["instruments_visible"], 5)

    def test_сума_ребер_збігається_з_розкладом_за_роллю(self):
        for к, п in ІН.покриття().items():
            with self.subTest(к):
                self.assertEqual(sum(п["by_role"].values()),
                                 п["instruments_visible"])


class ПовторнаПоявеНеДругаДія(unittest.TestCase):
    """Один інструмент у кількох пелюстках — один важіль, не два."""

    def test_кожне_ребро_оголошує_що_не_є_другою_дією(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            for к, р in і["directions"].items():
                with self.subTest("%s/%s" % (action_id, к)):
                    self.assertFalse(р["is_a_second_action"])
                    self.assertFalse(р["creates_additional_expected_effect"])
                    self.assertFalse(р["creates_additional_money"])

    def test_спільний_інструмент_несе_групу_перекриття(self):
        """Де інструмент видно в кількох напрямах, перекриття назване."""
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            if len(і["directions"]) < 2:
                continue
            для_інших = [р for к, р in і["directions"].items()
                         if к != і["decision_direction"]]
            with self.subTest(action_id):
                self.assertTrue(всі := all(р["overlap_group"]
                                           for р in для_інших), всі)

    def test_зворотна_навігація_симетрична(self):
        """ACTION → напрями і напрям → ACTION мусять збігатися."""
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            for к in і["directions"]:
                with self.subTest("%s/%s" % (action_id, к)):
                    self.assertIn(action_id,
                                  [р["action_id"]
                                   for р in ІН.інструменти_напряму(к)])

    def test_специфікація_забороняє_множення(self):
        с = ІН.специфікація()
        self.assertTrue(с["one_action_has_exactly_one_decision_owner"])
        self.assertTrue(с["an_action_may_be_visible_in_several_directions"])
        self.assertFalse(с["repeated_visibility_creates_a_second_action"])
        self.assertFalse(с["repeated_visibility_creates_additional_money"])
        self.assertFalse(с["money_present"])


class РеєстровийНеГотовий(unittest.TestCase):
    """REGISTER_ONLY не є доступною рекомендацією ні за яких умов."""

    def test_жоден_інструмент_не_подається_готовим(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                self.assertFalse(і["may_be_offered_as_ready"])

    def test_реєстровий_не_підключений_до_рантайму(self):
        for action_id in ІН.специфікація()["register_only_action_ids"]:
            with self.subTest(action_id):
                і = ІН.ІНСТРУМЕНТИ[action_id]
                self.assertEqual(і["runtime_readiness"],
                                 ІН.ГОТОВНІСТЬ_НЕ_ПІДКЛЮЧЕНО)
                self.assertIn("NOT connected", і["readiness_why"])

    def test_чинний_у_каталозі_НЕ_означає_готовий_для_поля(self):
        """A2 · РЕГРЕСІЯ. Раніше ACTIVE давав `is_connected_to_runtime`."""
        for action_id in ІН.специфікація()["active_action_ids"]:
            with self.subTest(action_id):
                і = ІН.ІНСТРУМЕНТИ[action_id]
                self.assertTrue(і["catalog_identity_is_approved"])
                self.assertEqual(і["runtime_readiness"],
                                 ІН.ГОТОВНІСТЬ_НЕ_ПЕРЕВІРЕНО)
                self.assertFalse(і["readiness_is_verified_for_this_field"])
                self.assertIn("proves nothing about THIS", і["readiness_why"])

    def test_знятого_прапорця_готовності_більше_немає(self):
        """Щоб жоден споживач не прочитав стару «готовність» мовчки."""
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                self.assertNotIn("is_connected_to_runtime", і)
        for р in ІН.інструменти_напряму("protection"):
            self.assertNotIn("is_connected_to_runtime", р)

    def test_жоден_інструмент_не_є_виконуваною_рекомендацією(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            with self.subTest(action_id):
                self.assertFalse(і["is_an_executable_recommendation"])

    def test_матриця_не_є_авторитетом_готовності(self):
        с = ІН.специфікація()
        self.assertFalse(с["catalog_active_means_runtime_ready"])
        self.assertFalse(с["catalog_active_means_applicable_to_a_field"])
        self.assertFalse(с["readiness_is_verified_by_this_matrix"])
        self.assertFalse(с["any_instrument_may_be_offered_as_ready"])
        self.assertIn("NOT the canonical catalogue", с["readiness_authority"])
        self.assertEqual(sorted(с["readiness_states"]),
                         sorted(ІН.ГОТОВНОСТІ))

    def test_одинадцять_реєстрових_саме_ті(self):
        self.assertEqual(
            set(ІН.специфікація()["register_only_action_ids"]),
            {"action.scout_crop", "action.evaluate_protection_efficacy",
             "action.test_pest_resistance",
             "action.calibrate_application_equipment",
             "action.assess_soil_structure", "action.manage_field_traffic",
             "action.relieve_verified_compaction",
             "action.remediate_surface_crust",
             "action.adjust_seed_placement", "action.assess_establishment",
             "action.evaluate_reseeding"})


class МеханізмМовоюАгронома(unittest.TestCase):
    """Клієнтський екран — не записник розробника.

    Механізм ребра їде прямо в пелюстку, тому він мусить бути нормальною
    українською агрономічною мовою: без службових кодів, назв полів API,
    англійських ідентифікаторів і нотаток для наступної сесії.
    """

    СМІТТЯ = ("action.", "direction_key", "TODO", "FIXME", "null", "None",
              "payload", "API", "lifecycle", "REGISTER_ONLY", "_id")

    def test_механізм_українською(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            for к, р in і["directions"].items():
                with self.subTest("%s/%s" % (action_id, к)):
                    м = р["mechanism"]
                    self.assertTrue(м and м.strip())
                    self.assertRegex(м, r"[а-яіїєґА-ЯІЇЄҐ]")
                    self.assertTrue(м.rstrip().endswith("."),
                                    "механізм мусить бути реченням: %r" % м)

    def test_у_механізмі_немає_службового_сміття(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            for к, р in і["directions"].items():
                for сміття in self.СМІТТЯ:
                    with self.subTest("%s/%s/%s" % (action_id, к, сміття)):
                        self.assertNotIn(сміття, р["mechanism"])

    def test_механізм_не_латиницею(self):
        for action_id, і in ІН.ІНСТРУМЕНТИ.items():
            for к, р in і["directions"].items():
                with self.subTest("%s/%s" % (action_id, к)):
                    # pH — єдина допустима латиниця в агрономічному тексті.
                    без_ph = р["mechanism"].replace("pH", "")
                    self.assertIsNone(re.search(r"[A-Za-z]{3,}", без_ph),
                                      "латинський термін у клієнтському "
                                      "тексті: %r" % р["mechanism"])

    def test_усі_28_мають_людську_назву(self):
        """U2 · екран не має права показати службовий код."""
        назви = ІН.специфікація()["action_display_names"]
        self.assertEqual(len(назви), 28)
        for action_id, назва in назви.items():
            with self.subTest(action_id):
                self.assertTrue(назва.strip())
                self.assertRegex(назва, r"[а-яіїєґА-ЯІЇЄҐ]")
                self.assertNotIn("action.", назва)
                self.assertNotIn("_", назва)

    def test_назви_не_повторюються(self):
        назви = list(ІН.специфікація()["action_display_names"].values())
        self.assertEqual(len(назви), len(set(назви)))

    def test_збірка_валить_інструмент_без_назви(self):
        збережена = dict(ІН.НАЗВА_ІНСТРУМЕНТА)
        try:
            ІН.НАЗВА_ІНСТРУМЕНТА.pop("action.liming")
            підробка = (("action.liming", ІН.С_МЕЛІОРАЦІЯ, (
                ІН._р("liming", ІН.РОЛЬ_РІШЕННЯ, "без назви"),)),)
            with self.assertRaises(ValueError) as кейс:
                ІН.зібрати(підробка)
            self.assertIn("без людської назви", str(кейс.exception))
        finally:
            ІН.НАЗВА_ІНСТРУМЕНТА.clear()
            ІН.НАЗВА_ІНСТРУМЕНТА.update(збережена)

    def test_назва_їде_в_перелік_напряму(self):
        for р in ІН.інструменти_напряму("nutrition"):
            with self.subTest(р["action_id"]):
                self.assertTrue(р["display_name"].strip())

    def test_клієнт_не_тримає_власного_переліку_назв(self):
        self.assertFalse(
            ІН.специфікація()["client_keeps_its_own_action_name_list"])
        self.assertTrue(ІН.специфікація()["every_action_has_a_display_name"])

    def test_роль_має_клієнтську_назву(self):
        for роль in ІН.РОЛІ:
            with self.subTest(роль):
                self.assertRegex(ІН.РОЛЬ_НАЗВА[роль], r"[а-яіїєґА-ЯІЇЄҐ]")

    def test_солвер_має_клієнтську_назву(self):
        for с in ІН.СОЛВЕРИ:
            with self.subTest(с):
                self.assertRegex(ІН.СОЛВЕР_НАЗВА[с], r"[а-яіїєґА-ЯІЇЄҐ]")


class ПривʼязкаВПейлоуді(unittest.TestCase):
    """Прив'язка мусить дійти до екрана, а не лишитись у модулі."""

    def test_дія_несе_роль_власника_і_механізм(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.place_crop"}, "water")
        self.assertEqual(д["solver_owner"], ІН.С_РОТАЦІЯ)
        self.assertEqual(д["decision_direction"], "rotation")
        self.assertEqual(д["role_in_this_direction"], ІН.РОЛЬ_ДІАГНОЗ)
        self.assertRegex(д["mechanism_in_this_direction"], r"[а-яіїєґ]")
        self.assertFalse(д["creates_additional_money"])

    def test_дія_у_пейлоуді_несе_людську_назву(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.place_crop"}, "water")
        self.assertEqual(д["display_name"], "Розмістити іншу культуру на полі")

    def test_дія_каже_де_її_ще_видно(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.place_crop"}, "water")
        self.assertNotIn("water", д["also_visible_in_directions"])
        self.assertIn("rotation", д["also_visible_in_directions"])

    def test_реєстрова_дія_у_пейлоуді_не_виконувана(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.scout_crop"}, "protection")
        self.assertEqual(д["lifecycle_state"], "REGISTER_ONLY")
        self.assertEqual(д["runtime_readiness"], ІН.ГОТОВНІСТЬ_НЕ_ПІДКЛЮЧЕНО)
        self.assertFalse(д["is_an_executable_recommendation"])

    def test_чинна_дія_у_пейлоуді_не_позначена_готовою(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.liming"}, "liming")
        self.assertEqual(д["lifecycle_state"], "ACTIVE")
        self.assertEqual(д["runtime_readiness"], ІН.ГОТОВНІСТЬ_НЕ_ПЕРЕВІРЕНО)
        self.assertFalse(д["readiness_is_verified_for_this_field"])
        self.assertNotIn("is_runtime_connected", д)

    def test_дія_без_напряму_все_одно_несе_власника(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.liming"})
        self.assertEqual(д["solver_owner"], ІН.С_МЕЛІОРАЦІЯ)
        self.assertNotIn("role_in_this_direction", д)

    def test_невідома_дія_не_ламає_пейлоуд(self):
        д = ОЦ.життєвий_цикл({"action_id": "action.вигадка"}, "water")
        self.assertIsNone(д["lifecycle_state"])
        self.assertNotIn("solver_owner", д)


if __name__ == "__main__":
    unittest.main(verbosity=2)
