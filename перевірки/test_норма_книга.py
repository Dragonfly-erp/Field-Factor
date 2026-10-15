# -*- coding: utf-8 -*-
"""Книга — ЄДИНИЙ авторитет норми кукурудзи й озимого ріпаку.

Головне, що стережуть ці перевірки:

· друга довідка норми не виникає. Стара бібліотека
  `global_crop_response_evidence` лишається бібліотекою ДОКАЗІВ, але
  присуду про норму цих двох культур не виносить і своєї опори
  37 065–86 485 замість 37 рядків книги не підставляє;
· точка не стає твердою межею. `range_role` книги розрізняє смугу,
  точку, сценарну точку й односторонню межу, і проти точки недобору не
  буває — повідомляється лише напрям;
· три одиниці не змішуються. Схожі насінини, посіяні насінини й
  рослини на збиранні — різні виміряні речі, перевідного правила між
  ними в даних господарства немає;
· строк сівби розрізняє сценарії `DT05` замість того, щоб їх
  усереднювати, але КЛАС без дат межею не стає;
· норма не виводиться з переліку техніки.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import матриця as М      # noqa: E402
from app.core.напрями import наука as Н        # noqa: E402
from app.core.напрями import норма_книга as НК  # noqa: E402

ҒРУНТ = {"cec": 15.45, "organic_matter": 3.45}


def факти(**інше):
    return dict({"recorded_basis": М.ПОСІЯНІ}, **інше)


class ЄдинийАвторитет(unittest.TestCase):

    def test_книга_керує_рівно_двома_культурами(self):
        self.assertEqual(НК.керована("Кукурудза на зерно"), М.КУКУРУДЗА)
        self.assertEqual(НК.керована("Ріпак озимий"), М.РІПАК)
        for чужа in ("Пшениця озима", "Соя", "Соняшник", "Горох",
                     "Жито озиме", "Гречка"):
            self.assertIsNone(НК.керована(чужа), чужа)

    def test_чужа_культура_отримує_названу_відмову_а_не_норму(self):
        п = НК.присуд("Пшениця озима", 200.0,
                      факти(recorded_basis="SOWN_KG_PER_HA"))
        self.assertEqual(п["state"], М.НЕ_КЕРОВАНА)
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertFalse(п["is_the_single_rate_authority_for_this_crop"])
        self.assertIn("14_Інші_культури", п["why_this_verdict"])

    def test_присуд_оголошує_що_стара_бібліотека_тут_не_вирішує(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(**ҒРУНТ), ҒРУНТ)
        self.assertTrue(п["the_older_expert_library_does_not_decide_rate_here"])
        self.assertIn("дві правди", п["why_single_authority"])
        self.assertEqual(п["authority"], М.версія())

    def test_опора_старої_моделі_НЕ_стає_смугою_книги(self):
        """Друга правда про те саме число — головне, чого не має бути.

        Стара експертна модель кукурудзи має власну опору
        37 065–86 485, виведену з одного якірного досліду. Якби вона
        просочилась сюди як довідка, продукт мав би дві відповіді на
        одне питання.
        """
        п = НК.присуд("Ріпак озимий", 556000.0, факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
        см = п["reference_band"]
        # Опора старої моделі ріпаку — 312 500–800 000, виведена з
        # цілей AHDB через конверт встановлення. Смуга книги інша.
        for край in (см["row_from"], см["row_to"]):
            self.assertNotIn(край, (312500, 800000, 312500.0, 800000.0))
        self.assertEqual((см["row_from"], см["row_to"]),
                         (450000.0, 550000.0))

    def test_книга_не_народжує_ні_ΔY_ні_гривні(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(**ҒРУНТ), ҒРУНТ)
        self.assertTrue(п["produces_no_delta_y"])
        self.assertTrue(п["produces_no_money"])
        ключі = " ".join(п.keys()).lower()
        for заборонене in ("uah", "грн", "delta_y", "signed_"):
            self.assertNotIn(заборонене, ключі.replace("no_delta_y", ""))


class ТочкаНеМежа(unittest.TestCase):

    def test_усі_чотири_роли_точки_недобору_не_дають(self):
        for роль in НК.РОЛІ_ТОЧКИ:
            вікно = {"crop": М.КУКУРУДЗА}
            в, край, чому, стан = НК._присуд_за_роллю(роль, 75000.0,
                                                       40000.0, 40000.0)
            self.assertEqual(в, Н.НЕ_ОЦІНЮВАНА, роль)
            self.assertEqual(стан, НК.ТОЧКА_НЕ_МЕЖА, роль)
            self.assertIsNone(край, роль)
            self.assertIn("не є твердою межею", чому)

    def test_напрям_від_точки_все_одно_повідомляється(self):
        """Присуду немає, напрям є. Це різні твердження."""
        п = НК.присуд("Ріпак озимий", 556000.0, факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertEqual(п["state"], НК.ТОЧКА_НЕ_МЕЖА)
        self.assertEqual(п["direction"], НК.ВИЩЕ)
        self.assertTrue(п["a_point_is_not_a_hard_limit"])
        self.assertIsNone(п["nearest_edge"])

    def test_смуга_присуд_ДАЄ(self):
        for норма, чекаємо in ((50000.0, Н.НИЖЧЕ_ДОВІДКИ),
                               (65000.0, Н.ПРИДАТНА),
                               (90000.0, Н.ВИЩЕ_ДОВІДКИ)):
            в, край, _, стан = НК._присуд_за_роллю(
                НК.РОЛЬ_СМУГА, норма, 60000.0, 68000.0)
            self.assertEqual(в, чекаємо, норма)
            self.assertIsNone(стан, норма)

    def test_верхня_межа_не_народжує_занадто_мало(self):
        в, _, чому, _ = НК._присуд_за_роллю(НК.РОЛЬ_ВЕРХ, 100.0, None, 350.0)
        self.assertEqual(в, Н.ПРИДАТНА)
        self.assertIn("Нижнього боку цей рядок не обмежує", чому)
        в, край, _, _ = НК._присуд_за_роллю(НК.РОЛЬ_ВЕРХ, 400.0, None, 350.0)
        self.assertEqual(в, Н.ВИЩЕ_ДОВІДКИ)
        self.assertEqual(край, 350.0)

    def test_нижня_межа_не_народжує_занадто_багато(self):
        в, _, чому, _ = НК._присуд_за_роллю(НК.РОЛЬ_НИЗ, 900.0, 350.0, None)
        self.assertEqual(в, Н.ПРИДАТНА)
        self.assertIn("Верхнього боку цей рядок не обмежує", чому)
        в, край, _, _ = НК._присуд_за_роллю(НК.РОЛЬ_НИЗ, 100.0, 350.0, None)
        self.assertEqual(в, Н.НИЖЧЕ_ДОВІДКИ)
        self.assertEqual(край, 350.0)

    def test_рядок_без_жодної_межі_присуду_не_дає(self):
        в, _, _, стан = НК._присуд_за_роллю(НК.РОЛЬ_СМУГА, 1.0, None, None)
        self.assertEqual(в, Н.НЕ_ОЦІНЮВАНА)
        self.assertEqual(стан, НК.БЕЗ_МЕЖ)

    def test_присуд_завжди_з_переліку_оголошених(self):
        for культура, норма in (("Кукурудза на зерно", 75000.0),
                                ("Ріпак озимий", 556000.0),
                                ("Пшениця озима", 200.0)):
            п = НК.присуд(культура, норма, факти(**ҒРУНТ), ҒРУНТ)
            self.assertIn(п["suitability"], Н.ПРИСУДИ, культура)


class ОдиниціНеЗмішуються(unittest.TestCase):

    def test_рослини_на_збиранні_не_кладуться_на_смугу_посіяних(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(recorded_basis=М.РОСЛИНИ_ЗБИР, **ҒРУНТ), ҒРУНТ)
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertTrue(п["no_basis_is_silently_equated_with_another"])
        self.assertIn("прирівняти стояння до посіву",
                      п["why_bases_are_not_equated"])

    def test_схожі_насінини_теж_окрема_одиниця(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(recorded_basis=М.СХОЖІ, **ҒРУНТ), ҒРУНТ)
        self.assertNotEqual(п["suitability"], Н.ПРИДАТНА)
        self.assertNotEqual(п["suitability"], Н.ВИЩЕ_ДОВІДКИ)
        self.assertNotEqual(п["suitability"], Н.НИЖЧЕ_ДОВІДКИ)

    def test_скільки_рядків_узагалі_діляться_записаним_базисом(self):
        """Справжня стеля покриття, а не бажана.

        Господарство не записує ні схожості, ні польового встановлення,
        тому рядки книги в СХОЖИХ насінинах і в РОСЛИНАХ НА ЗБИРАННІ
        порівнювати нема з чим.
        """
        к = М.підібрати("Кукурудза на зерно", факти(**ҒРУНТ))
        р = М.підібрати("Ріпак озимий", факти(**ҒРУНТ))
        self.assertEqual(к["rows_sharing_the_recorded_basis"], 14)
        self.assertEqual(р["rows_sharing_the_recorded_basis"], 17)
        self.assertEqual(к["rows_considered"], 37)
        self.assertEqual(р["rows_considered"], 43)


class СтрокСівбиРозрізняєСценарії(unittest.TestCase):
    """`DT05` розносить 350 / 650–700 / 800 тис. саме за строком."""

    def test_рядок_що_сам_каже_без_привʼязки_строку_не_обмежує(self):
        for ід in ("V-R10", "V-R04H", "V-R04L"):
            р = next(x for x in М.нормові_рядки(М.РІПАК)
                     if x["rule_id"] == ід)
            ст = р["predicates"]["sowing_window"]
            self.assertEqual(ст["state"], "ROW_DOES_NOT_CONSTRAIN_THIS_"
                                          "DIMENSION", ід)
            ок, _ = М._строк_підходить(ст, "2024-09-15")
            self.assertTrue(ок, ід)

    def test_клас_без_дат_НЕ_стає_межею_і_НЕ_підтверджується(self):
        for ід in ("V-R08", "V-R12"):
            р = next(x for x in М.нормові_рядки(М.РІПАК)
                     if x["rule_id"] == ід)
            ст = р["predicates"]["sowing_window"]
            self.assertEqual(ст["state"],
                             "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT", ід)
            self.assertTrue(ст["class_only"], ід)
            self.assertIn("не задає", ст["why"])
            # Клас без дат НЕ відхиляє рядок — він дає ЗАСТЕРЕЖЕННЯ.
            # Відхиляти означало б рубати покриття через формулювання
            # книги, а не через брак даних господарства.
            ок, чому = М._строк_підходить(ст, "2024-08-20")
            self.assertTrue(ок, ід)
            self.assertIsNone(чому, ід)
            з = М.застереження_рядка(р, {"sowing_date": "2024-08-20"})
            # ЗАСТЕРЕЖЕНЬ МОЖЕ БУТИ КІЛЬКА, І НА РІЗНИХ ВИМІРАХ. Ця
            # перевірка — про КЛАС СТРОКУ, тому й рахує застереження
            # саме цього виміру: окреме застереження про якісний опис
            # погоди її стверджень не стосується.
            з = [x for x in з if x["dimension"] == "SOWING_WINDOW"]
            self.assertEqual(len(з), 1, ід)
            self.assertEqual(з[0]["caveat"], М.ПР_СТРОК_НЕ_ВИТЯГТИ, ід)
            self.assertTrue(з[0]["this_is_not_a_match_and_not_a_mismatch"])
            # Без записаної дати застереження ПРО СТРОК не виникає:
            # порівнювати ще нема з чим. Застереження про якісний опис
            # погоди живе окремо й від дати сівби не залежить.
            без_дати = [x for x in М.застереження_рядка(р, {})
                        if x["dimension"] == "SOWING_WINDOW"]
            self.assertEqual(без_дати, [], ід)

    def test_витягнуте_вікно_працює_в_обидва_боки(self):
        ст = {"state": "EXTRACTED", "from": [8, 15], "to": [8, 25]}
        self.assertTrue(М._строк_підходить(ст, "2024-08-20")[0])
        self.assertTrue(М._строк_підходить(ст, "2024-08-15")[0])
        self.assertTrue(М._строк_підходить(ст, "2024-08-25")[0])
        self.assertEqual(М._строк_підходить(ст, "2024-08-14")[1], М.ПР_СТРОК)
        self.assertEqual(М._строк_підходить(ст, "2024-08-26")[1], М.ПР_СТРОК)

    def test_односторонні_вікна_обмежують_лише_свій_бік(self):
        верх = {"state": "EXTRACTED", "from": None, "to": [5, 5]}
        self.assertTrue(М._строк_підходить(верх, "2024-04-01")[0])
        self.assertFalse(М._строк_підходить(верх, "2024-05-06")[0])
        низ = {"state": "EXTRACTED", "from": [5, 25], "to": None}
        self.assertTrue(М._строк_підходить(низ, "2024-06-10")[0])
        self.assertFalse(М._строк_підходить(низ, "2024-05-24")[0])

    def test_без_записаної_дати_вікно_не_підтверджується(self):
        ст = {"state": "EXTRACTED", "from": [8, 15], "to": [8, 25]}
        ок, чому = М._строк_підходить(ст, None)
        self.assertFalse(ок)
        self.assertEqual(чому, М.ПР_СТРОК_НЕМА)

    def test_кілька_різних_вікон_в_одному_рядку_це_відмова(self):
        """«14.08 / 25.08 / 04.09 / 15.09» — чотири дати досліду."""
        знайдено = [р for р in М.нормові_рядки(М.РІПАК)
                    if "14.08" in (р["predicates"]["sowing_window"]["text"]
                                   or "")]
        self.assertTrue(знайдено)
        for р in знайдено:
            self.assertEqual(р["predicates"]["sowing_window"]["state"],
                             "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT")

    def test_дата_сівби_РОЗВʼЯЗУЄ_конфлікт_ріпаку(self):
        """Без цього виміру три локальні рядки конфліктували.

        V-R08 (до 350 тис., «Ранній»), V-R10 (450–550 тис., без
        прив'язки) і V-R12 (до 800 тис., «Дуже пізній край») виглядали
        однаково придатними. PR02 забороняє усереднювати їх, тому
        продукт законно віддавав КОНФЛІКТ і нічого не казав.

        Записана дата сівби його розв'язує — але НЕ тим, що зіставляє
        дату з класом: класи «Ранній» і «Дуже пізній край» дат не
        мають. Вона розв'язує тим, що робить їхню непідтверджуваність
        ПОМІТНОЮ: щойно дата є, звірити з нею клас без дат нічим, і
        такі рядки відкладаються з названою причиною.
        """
        без = М.підібрати("Ріпак озимий", факти(**ҒРУНТ))
        self.assertEqual(без["state"], М.КОНФЛІКТ)
        self.assertIsNone(без["conflict_resolution"])
        з_датою = М.підібрати("Ріпак озимий",
                              факти(sowing_date="2021-08-20", **ҒРУНТ))
        self.assertEqual(з_датою["state"], М.ПІДІБРАНО)
        self.assertEqual(з_датою["selected"]["rule_id"], "V-R10")
        self.assertTrue(з_датою["nothing_was_averaged"])
        р = з_датою["conflict_resolution"]
        self.assertEqual(р["resolver"],
                         "ONLY_ROWS_WHOSE_OWN_CONDITION_CAN_BE_VERIFIED")
        self.assertEqual({x["rule_id"] for x in р["set_aside"]},
                         {"V-R08", "V-R12"})
        self.assertTrue(р["no_row_was_preferred_for_being_larger_or_smaller"])

    def test_відкладені_рядки_лишаються_ВИДИМИМИ(self):
        """Відкласти — не викинути. Читач мусить бачити всі п'ять."""
        з_датою = М.підібрати("Ріпак озимий",
                              факти(sowing_date="2021-08-20", **ҒРУНТ))
        ід = {a["rule_id"] for a in з_датою["applicable"]}
        self.assertEqual(ід, {"V-R08", "V-R10", "V-R12",
                              "V-R04H", "V-R04L"})
        self.assertTrue(з_датою["caveats"])
        self.assertTrue(з_датою["a_caveat_is_not_a_match_and_not_a_mismatch"])

    def test_клас_без_дат_НЕ_відхиляє_рядок_сам_собою(self):
        """Інакше покриття впало б через формулювання книги.

        Усі загальні комбінаційні рядки G-C01–G-C04 мають клас строку на
        одне слово. Якби такий клас відхиляв, вони зникли б назавжди —
        не через брак даних господарства, який Власник може закрити
        записом, а через текст книги, якого він закрити не може.
        """
        for ід in ("G-C01", "G-C02", "G-C03", "G-C04"):
            р = next(x for x in М.нормові_рядки(М.КУКУРУДЗА)
                     if x["rule_id"] == ід)
            ст = р["predicates"]["sowing_window"]
            self.assertEqual(ст["state"],
                             "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT", ід)
            ок, _ = М._строк_підходить(ст, "2025-04-26")
            self.assertTrue(ок, ід)
            з = М.застереження_рядка(р, {"sowing_date": "2025-04-26"})
            # ЗАСТЕРЕЖЕНЬ МОЖЕ БУТИ КІЛЬКА, І НА РІЗНИХ ВИМІРАХ. Ця
            # перевірка — про КЛАС СТРОКУ, тому й рахує застереження
            # саме цього виміру: окреме застереження про якісний опис
            # погоди її стверджень не стосується.
            з = [x for x in з if x["dimension"] == "SOWING_WINDOW"]
            self.assertEqual(len(з), 1, ід)
            self.assertEqual(з[0]["caveat"], М.ПР_СТРОК_НЕ_ВИТЯГТИ, ід)

    def test_розвʼязання_НЕ_усереднило_сценарії(self):
        з_датою = М.підібрати("Ріпак озимий",
                              факти(sowing_date="2021-08-20", **ҒРУНТ))
        обраний = з_датою["selected"]
        # Межі обраного рядка — РІВНО межі книги, не середнє 350/800.
        self.assertEqual((обраний["rate_from"], обраний["rate_to"]),
                         (450000.0, 550000.0))
        self.assertNotIn(575000.0, (обраний["rate_from"],
                                    обраний["rate_to"]))


class ПоправкиКладутьсяНаНорму(unittest.TestCase):
    """`G7`/`G8`/`G9` правлять НОРМУ НАСІННЯ, не врожай."""

    def test_відсоток_насіння_не_є_відсотком_урожаю(self):
        п = НК.присуд("Ріпак озимий", 556000.0, факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
        см = п["reference_band"]
        self.assertTrue(см["a_percent_of_seed_rate_is_not_a_percent_of_yield"])
        self.assertIn("D26", см["why_percent_is_not_yield"])

    def test_G7_і_G8_взаємовиключні_навіть_коли_обидва_тригери(self):
        см = НК._смуга_після_поправок(
            {"rate_from": 60000.0, "rate_to": 68000.0,
             "included_mechanisms": []}, М.КУКУРУДЗА,
            {"cec": 8.0, "organic_matter": 5.0})
        self.assertEqual(см["adjustments_applied"], [])
        стани = {з["adjustment_id"]: з["state"] for з in см["adjustment_log"]}
        self.assertEqual(стани["G7"], "NOT_APPLIED")
        self.assertEqual(стани["G8"], "NOT_APPLIED")
        self.assertTrue(см["soil_resource_adjustments_are_mutually_exclusive"])

    def test_G7_зменшує_смугу_на_піску(self):
        """НА ПІСКУ — і це тепер справді перевіряється.

        Тригер книги — «Пісок / супісок; ЄКО <10», дві умови. Перша
        редакція фікстура подавала лише ЄКО 8, тобто перевіряла
        половину тригера; на суглинку з тією самою ЄКО поправка
        застосовувалась помилково.
        """
        см = НК._смуга_після_поправок(
            {"rate_from": 60000.0, "rate_to": 68000.0,
             "included_mechanisms": []}, М.КУКУРУДЗА,
            {"soil_texture_class": "SANDY LOAM",
             "cec": 8.0, "organic_matter": 2.0})
        self.assertLess(см["adjusted_from"], см["row_from"])
        self.assertLess(см["adjusted_to"], см["row_to"])

    def test_G7_НЕ_зменшує_смугу_на_суглинку(self):
        """Та сама ЄКО, інша текстура — смуга лишається книжковою."""
        см = НК._смуга_після_поправок(
            {"rate_from": 60000.0, "rate_to": 68000.0,
             "included_mechanisms": []}, М.КУКУРУДЗА,
            {"soil_texture_class": "LOAM",
             "cec": 8.0, "organic_matter": 2.0})
        self.assertEqual(см["adjusted_from"], см["row_from"])
        self.assertEqual(см["adjusted_to"], см["row_to"])
        self.assertEqual(см["adjustments_applied"], [])

    def test_словник_механізмів_книги_не_змінився(self):
        """Сторожа самої сторожі.

        Перевірка нижче спирається на токен `SOIL` із книги. Якби книга
        колись назвала механізм інакше, захист D07/Q06 тихо перестав би
        спрацьовувати, а поправка лягла б на вже ґрунтову базу. Тому
        словник перевіряється прямо.
        """
        словник = {м for код in (М.КУКУРУДЗА, М.РІПАК)
                   for р in М.нормові_рядки(код)
                   for м in (р.get("included_mechanisms") or ())}
        self.assertEqual(словник, {"DATE", "SOIL", "WEATHER",
                                   "ESTABLISHMENT", "SPACING"})

    def test_поправка_не_кладеться_на_вже_ґрунтову_базу(self):
        см = НК._смуга_після_поправок(
            {"rate_from": 60000.0, "rate_to": 68000.0,
             "included_mechanisms": ["SOIL"]}, М.КУКУРУДЗА,
            {"cec": 8.0, "organic_matter": 2.0})
        self.assertEqual(см["adjusted_from"], см["row_from"])
        self.assertTrue(см["no_adjustment_is_applied_on_an_already_"
                           "adjusted_base"])

    def test_G12_лишається_сигналом_ризику_і_норму_не_рухає(self):
        см = НК._смуга_після_поправок(
            {"rate_from": 450000.0, "rate_to": 550000.0,
             "included_mechanisms": []}, М.РІПАК,
            {"establishment_risk_defensible": None})
        стани = {з["adjustment_id"]: з["state"] for з in см["adjustment_log"]}
        self.assertEqual(стани["G12"], "RISK_SIGNAL_ONLY")
        self.assertEqual(см["adjusted_from"], см["row_from"])

    def test_G9_застосовується_один_раз_за_обґрунтованого_ризику(self):
        см = НК._смуга_після_поправок(
            {"rate_from": 450000.0, "rate_to": 550000.0,
             "included_mechanisms": []}, М.РІПАК,
            {"establishment_risk_defensible": True})
        ід = [з["adjustment_id"] for з in см["adjustments_applied"]]
        self.assertEqual(ід, ["G9"])
        self.assertGreater(см["adjusted_to"], см["row_to"])


class НічогоНеВигадано(unittest.TestCase):

    def test_норма_не_виводиться_з_переліку_техніки(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(**ҒРУНТ), ҒРУНТ)
        self.assertTrue(п["no_rate_is_inferred_from_the_equipment_list"])
        self.assertIn("не є доказом", п["why_not_from_equipment"])

    def test_без_записаного_міжряддя_рядки_з_міжряддям_відхилені(self):
        """Головний блокер покриття — і він НАЗВАНИЙ."""
        к = М.підібрати("Кукурудза на зерно", факти(**ҒРУНТ))
        self.assertIn(М.ПР_СПЕЙС_НЕМА, к["rejection_counts"])
        self.assertGreater(к["rejection_counts"][М.ПР_СПЕЙС_НЕМА], 0)

    def test_записане_міжряддя_знімає_САМЕ_свою_відмову(self):
        """Якби відмова була не через факт, вона б не знімалась фактом.

        ЧОМУ ЦЕ ВЖЕ НЕ «БІЛЬШЕ ПРИДАТНИХ РЯДКІВ». Перша редакція цієї
        перевірки рахувала довжину `applicable` і була права для свого
        часу: тоді селектор не перевіряв генетику, тому 70 см одразу
        робили `G-C02` і `G-C03` придатними. Повний селектор перевіряє
        ще й ФАО, і правильна відповідь для гібрида без прочитаного
        паспорта — УМОВНИЙ сценарій, а не придатний рядок.

        Тому перевіряється те, що й мало перевірятися: міжряддя знімає
        РІВНО свою відмову й не закриває чужих вимірів.
        """
        без = М.підібрати("Кукурудза на зерно",
                          факти(sowing_date="2025-04-26", **ҒРУНТ))
        з = М.підібрати("Кукурудза на зерно",
                        факти(sowing_date="2025-04-26", row_spacing_cm=70.0,
                              **ҒРУНТ))
        # Без факту міжряддя блокує рядки; з фактом — жодного.
        self.assertGreater(без["rejection_counts"].get(М.ПР_СПЕЙС_НЕМА, 0), 0)
        self.assertNotIn(М.ПР_СПЕЙС_НЕМА, з["rejection_counts"])
        # І рядок на 50 см тепер відхилений ПО ФАКТУ, а не через незнання.
        self.assertGreater(з["rejection_counts"].get(М.ПР_СПЕЙС, 0), 0)
        # Чужий вимір цим не закрився: ФАО лишилось невідомим.
        self.assertIn(М.ПР_ФАО_НЕМА, з["what_is_unknown_blocks_these_rows"])

    def test_без_ФАО_комбінаційні_рядки_УМОВНІ_а_не_конфлікт(self):
        """Чесна межа покриття кукурудзи, а не вдаваний присуд.

        G-C02 — «ФАО 250–300; флекс», G-C03 — «ФАО 300+». Різні смуги,
        той самий щабель. Доки селектор не перевіряв ФАО, обидва
        виглядали придатними, і це законно читалося як конфлікт `PR02`.

        Але конфлікту тут немає: рядки не суперечать один одному, їх
        просто НЕМА ЧИМ розрізнити, бо ФАО записаного гібрида не
        прочитане з первинного джерела. §4.1 вимагає саме цього:
        `UNKNOWN` не стає ні збігом, ні відмовою. Тому обидва рядки —
        УМОВНІ сценарії, смуги немає, і причина названа поіменно.
        """
        з = М.підібрати("Кукурудза на зерно",
                        факти(sowing_date="2025-04-26", row_spacing_cm=70.0,
                              **ҒРУНТ))
        self.assertNotEqual(з["state"], М.КОНФЛІКТ)
        умовні = {c["rule_id"]: c for c in з["conditional_scenarios"]}
        self.assertTrue({"G-C02", "G-C03"} <= set(умовні))
        self.assertIn(М.ПР_ФАО_НЕМА, умовні["G-C03"]["unknown_dimensions"])
        # G-C02 — ще й спеціалізація за качаном, і це окремий вимір.
        self.assertIn(М.ПР_КАЧАН_НЕМА, умовні["G-C02"]["unknown_dimensions"])
        # Жоден умовний сценарій не став присудом.
        self.assertFalse(умовні["G-C02"]["is_a_confirmed_historical_conclusion"])
        self.assertTrue(з["an_unknown_is_not_a_match_and_not_a_refusal"])
        # Середнього двох смуг немає НІДЕ.
        текст = repr(з)
        for вигадане in ("68500", "73500", "76000"):
            self.assertNotIn(вигадане, текст)

    def test_прочитане_ФАО_РОЗРІЗНЯЄ_комбінаційні_рядки(self):
        """Головне, що дає паспорт гібрида: він РОЗВʼЯЗУЄ вибір рядка.

        `ЛГ30273` має ФАО 260 з паспорта виробника, прочитаного
        офлайн. Це число не «уточнює» відповідь — воно відхиляє
        `G-C03` («ФАО 300+») як НЕ про це поле, тобто перетворює
        невідоме на закритий факт.
        """
        from app.core.напрями import генотип as Г
        i = Г.розібрати("насіння кукурудзи ЛГ30273 Форс Зеа Україна")
        self.assertEqual(i["state"], Г.ОДНА)
        x = Г.характеристики(i)
        self.assertEqual(x["fao"], 260)
        self.assertTrue(x["fao_is_usable_as_a_gate"])
        з = М.підібрати("Кукурудза на зерно", факти(
            sowing_date="2025-04-26", row_spacing_cm=70.0,
            genotype_identity=i, genotype_characteristics=x, **ҒРУНТ))
        хиба = {р["rule_id"]: р["reasons"]
                for р in з["refused_because_a_predicate_is_false"]}
        # ФАО 260 поза «300+» — це FALSE, а не невідоме.
        self.assertIn(М.ПР_ФАО, хиба.get("G-C03", []))
        умовні = {c["rule_id"] for c in з["conditional_scenarios"]}
        self.assertNotIn("G-C03", умовні)
        # А рядок для чужого названого гібрида відхилений за
        # ІДЕНТИЧНІСТЮ, не за присутністю якоїсь назви.
        self.assertIn(М.ПР_ГЕНОТИП_ІНШИЙ, хиба.get("V-K02", []))

    def test_рядок_оголошений_НЕ_межею_довідкою_не_стає(self):
        """`V-K11` — 40 тис., «крайній малоресурсний сценарій».

        За PR01 локальна оцінка Власника стоїть вище загального
        правила, тому саме вона ставала довідкою для звичайного поля з
        75 тис. — і записана норма виглядала «вищою за довідку» проти
        сценарію зовсім іншої ситуації. Книга про цей рядок прямо каже
        `APPROXIMATE_POINT_NOT_A_LIMIT`, а смуга для присуду — це межа.
        """
        без = М.підібрати("Кукурудза на зерно",
                          факти(sowing_date="2025-04-26", **ҒРУНТ))
        self.assertEqual(без["state"], М.БЕЗ_СМУГИ)
        self.assertIsNone(без["selected"])
        не_межі = без["rows_that_decline_to_be_a_limit"]
        self.assertEqual([x["rule_id"] for x in не_межі], ["V-K11"])
        self.assertEqual(не_межі[0]["range_role"], М.РОЛЬ_НЕ_МЕЖА)
        # Рядок лишається ВИДИМИМ серед придатних, а не зникає.
        self.assertIn("V-K11", {a["rule_id"] for a in без["applicable"]})

    def test_присуд_не_вигадує_межу_з_точки(self):
        п = НК.присуд("Кукурудза на зерно", 75000.0,
                      факти(sowing_date="2025-04-26", **ҒРУНТ), ҒРУНТ)
        self.assertEqual(п["state"], М.БЕЗ_СМУГИ)
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertTrue(п["no_limit_was_invented_from_a_point"])
        self.assertTrue(п["what_would_unblock_it"])

    def test_модуль_не_має_мережі_й_не_читає_книгу_напряму(self):
        текст = (КОРІНЬ / "app/core/напрями/норма_книга.py").read_text(
            encoding="utf-8")
        for заборонене in ("requests", "urllib", "openpyxl", "http",
                           "subprocess", "xlsx"):
            self.assertNotIn(заборонене, текст, заборонене)

    def test_без_записаної_норми_нічого_не_вигадується(self):
        п = НК.присуд("Кукурудза на зерно", None, факти(**ҒРУНТ), ҒРУНТ)
        self.assertEqual(п["state"], "NO_RECORDED_RATE")
        self.assertEqual(п["suitability"], Н.НЕ_ОЦІНЮВАНА)


class СправжніНормиГосподарства(unittest.TestCase):
    """Записані норми цього господарства, у їхній справжній одиниці."""

    КУКУРУДЗА = (75000.0, 77000.0, 80000.0, 74000.0)
    РІПАК = (556000.0, 557000.0, 609000.0, 612000.0, 613000.0)

    def test_кукурудза_кожна_норма_отримує_класифікацію(self):
        for норма in self.КУКУРУДЗА:
            п = НК.присуд("Кукурудза на зерно", норма,
                          факти(sowing_date="2025-04-26", **ҒРУНТ), ҒРУНТ)
            self.assertIn(п["suitability"], Н.ПРИСУДИ, норма)
            self.assertTrue(п["state"], норма)
            self.assertTrue(п.get("why_this_verdict"), норма)

    def test_ріпак_кожна_норма_отримує_класифікацію_і_напрям(self):
        for норма in self.РІПАК:
            п = НК.присуд("Ріпак озимий", норма,
                          факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
            self.assertIn(п["suitability"], Н.ПРИСУДИ, норма)
            self.assertEqual(п["rule_id"], "V-R10", норма)
            self.assertEqual(п["direction"], НК.ВИЩЕ, норма)

    def test_напрям_ріпаку_справді_вищий_за_смугу_книги(self):
        """Контроль здорового глузду на справжніх числах.

        Записані 556–613 тис. лежать вище смуги 450–550 тис., і напрям
        мусить це казати. Якби знак перевернувся, зламалось би
        порівняння, а не агрономія.
        """
        п = НК.присуд("Ріпак озимий", 556000.0,
                      факти(sowing_date="2021-08-20", **ҒРУНТ), ҒРУНТ)
        см = п["reference_band"]
        self.assertGreater(556000.0, см["adjusted_to"])
        self.assertEqual(см["adjusted_to"], 550000.0)


class ДругоїПравдиПроНормуНемає(unittest.TestCase):
    """Регресія, якої вимагає завдання прямо.

    Стара бібліотека `global_crop_response_evidence` має власні опори
    норми: кукурудза 37 065–86 485 із одного якірного досліду, ріпак
    312 500–800 000 із цілей AHDB через конверт встановлення. Для
    культур, якими керує книга, вони НЕ можуть бути довідкою норми —
    інакше поряд із 37 і 43 затвердженими рядками стояв би другий,
    ніким не затверджений інтервал.
    """

    КОНТЕКСТ = {
        "seasonal_climate": {"precipitation_mm": 420.0},
        "soil_context": {"CEC_cmol_kg": 15.45, "organic_matter": 3.45},
        "recorded_sowing_date": "2025-04-26",
    }
    ЦІНА = {"eligible": False, "state": "NO_PRICE", "crop": "x"}
    ЗНАК = {"actual_yield_t_ha": 9.2}

    def відповідь(self, культура, норма, дата=None):
        from app.core.напрями import норма_відгук as НВ
        к = dict(self.КОНТЕКСТ)
        if дата:
            к["recorded_sowing_date"] = дата
        return НВ.оцінити(культура, к,
                          {"value": норма, "unit_class": "SEEDS_PER_HA",
                           "unit_text": "%s шт/га" % норма},
                          self.ЗНАК, self.ЦІНА, 1.1)

    def test_керовані_культури_оголошують_авторитетом_книгу(self):
        for культура, норма, дата in (("Кукурудза на зерно", 75000.0, None),
                                      ("Ріпак озимий", 556000.0,
                                       "2021-08-20")):
            r = self.відповідь(культура, норма, дата)
            self.assertTrue(r["crop_is_governed_by_the_canonical_workbook"],
                            культура)
            self.assertEqual(r["rate_authority"], М.версія(), культура)
            self.assertIn("дві правди", r["why_authority"], культура)

    def test_власна_смуга_бібліотеки_більше_НЕ_читається_як_довідка(self):
        """Ключ `indicative_band` зник саме тому, що під ним її читали."""
        for культура, норма, дата in (("Кукурудза на зерно", 75000.0, None),
                                      ("Ріпак озимий", 556000.0,
                                       "2021-08-20")):
            r = self.відповідь(культура, норма, дата)
            self.assertNotIn("indicative_band", r, культура)
            self.assertTrue(
                r["expert_band_is_not_the_rate_reference_for_this_crop"],
                культура)
            self.assertIn("ОДНОГО якірного досліду",
                          r["why_expert_band_is_not_the_reference"])

    def test_смуга_бібліотеки_ЗБЕРЕЖЕНА_а_не_видалена(self):
        """Прибрати доказ — не те саме, що не давати йому вирішувати."""
        r = self.відповідь("Кукурудза на зерно", 75000.0)
        смуга = r["expert_indicative_band_kept_as_evidence_only"]
        self.assertTrue(смуга)
        self.assertIn("low", смуга)
        self.assertTrue(r["the_expert_library_remains_an_evidence_library"])

    def test_жодна_опора_бібліотеки_не_стала_книжковою_смугою(self):
        """Головна регресія: числа старої опори в довідці норми."""
        ЧУЖІ = (37065, 86485, 312500, 800000, 60000, 37065.0, 86485.0,
                312500.0, 800000.0)
        r = self.відповідь("Ріпак озимий", 556000.0, "2021-08-20")
        см = r["workbook_reference_band"]
        for поле in ("row_from", "row_to", "adjusted_from", "adjusted_to"):
            self.assertNotIn(см[поле], ЧУЖІ, поле)
        self.assertEqual((см["row_from"], см["row_to"]),
                         (450000.0, 550000.0))

    def test_присуд_головного_поля_приходить_саме_з_книги(self):
        r = self.відповідь("Ріпак озимий", 556000.0, "2021-08-20")
        self.assertEqual(r["suitability"],
                         r["workbook_rate_verdict"]["suitability"])
        self.assertEqual(r["workbook_rule_id"], "V-R10")

    def test_читання_бібліотеки_ЗБЕРЕЖЕНЕ_окремим_полем(self):
        """`D25` дозволяє кілька незалежних читань і забороняє їх суму."""
        r = self.відповідь("Кукурудза на зерно", 75000.0)
        self.assertIn(r["expert_library_suitability"], Н.ПРИСУДИ)
        self.assertTrue(
            r["expert_reading_is_a_second_reading_not_a_second_authority"])
        self.assertTrue(r["the_two_readings_are_never_added_or_averaged"])
        self.assertIn("D25", r["why_two_readings_are_kept"])

    def test_два_читання_МОЖУТЬ_розходитись_і_це_показано(self):
        """Розбіжність — не помилка, а факт, який читач має бачити.

        Книга не дає смуги для цього поля, бо міжряддя не записане й
        ФАО гібрида невідоме. Бібліотека читає «придатна» зі свого
        канадського якоря. Обидва твердження видимі, і жодне не
        підмінене іншим.
        """
        r = self.відповідь("Кукурудза на зерно", 75000.0)
        self.assertEqual(r["suitability"], Н.НЕ_ОЦІНЮВАНА)
        self.assertEqual(r["expert_library_suitability"], Н.ПРИДАТНА)
        self.assertNotEqual(r["suitability"], r["expert_library_suitability"])

    def test_чужа_культура_авторитету_книги_НЕ_отримує(self):
        from app.core.напрями import норма_відгук as НВ
        r = НВ.оцінити("Пшениця озима", self.КОНТЕКСТ,
                       {"value": 200.0, "unit_class": "KG_PER_HA",
                        "unit_text": "200 кг/га"},
                       self.ЗНАК, self.ЦІНА, 1.1)
        self.assertFalse(r["crop_is_governed_by_the_canonical_workbook"])
        self.assertEqual(r["rate_authority"], "EXPERT_RESPONSE_LIBRARY")
        self.assertIn("indicative_band", r)
        self.assertNotIn("workbook_rate_verdict", r)

    def test_базис_вирівняний_назвою_а_не_перерахунком(self):
        r = self.відповідь("Кукурудза на зерно", 75000.0)
        в = r["basis_vocabulary_alignment"]
        self.assertEqual(в["product_basis"], "SOWN_SEEDS_PER_HA")
        self.assertEqual(в["workbook_basis"], М.ПОСІЯНІ)
        self.assertTrue(в["is_a_vocabulary_alignment_not_a_unit_conversion"])
        self.assertIn("не множиться", в["why"])

    def test_стояння_НЕ_вирівнюється_в_посіяне(self):
        """Вирівнювання словника не стає переводом між речами."""
        from app.core.напрями import норма_відгук as НВ
        self.assertEqual(НВ.БАЗИС_У_КНИГУ["ESTABLISHED_PLANTS_PER_HA"],
                         М.РОСЛИНИ_ЗБИР)
        self.assertNotEqual(НВ.БАЗИС_У_КНИГУ["ESTABLISHED_PLANTS_PER_HA"],
                            М.ПОСІЯНІ)
        # Схожих насінин у відображенні немає зовсім: господарство
        # схожості не записує, тому вирівнювати нічого.
        self.assertNotIn(М.СХОЖІ, НВ.БАЗИС_У_КНИГУ.values())


if __name__ == "__main__":
    unittest.main(verbosity=2)
