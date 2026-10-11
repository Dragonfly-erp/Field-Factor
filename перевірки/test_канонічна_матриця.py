# -*- coding: utf-8 -*-
"""ВОРОТА КАНОНІЧНОЇ МАТРИЦІ · приймання §6.A.

Книга `FF-D1-SEED-MATRIX/1.0` — затверджений Власником ЄДИНИЙ числовий
авторитет норми висіву для кукурудзи на зерно й озимого ріпаку. Ці
тести стережуть не «чи є числа», а те, що:

  · JSON прив'язаний до КОНКРЕТНИХ байтів книги хешем;
  · жоден чинний рядок не зник і жоден порожній не вигадався;
  · порожня межа лишилась порожньою, а не стала нулем;
  · базиси не переплутані: схожі ≠ фізично посіяні ≠ рослини;
  · роль числа збереглась: точка не стала жорсткою межею;
  · усі 24 власні перевірки книги відтворюються арифметикою коду;
  · мутація ІД, базису, виключності G7/G8, подвоєння G9 або воріт
    методу ВАЛИТЬ тест. Декоративних воріт тут немає.
"""
import copy
import hashlib
import json
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import матриця as М                    # noqa: E402

КНИГА = (КОРІНЬ / "app" / "core" / "напрями" / "params"
         / "FieldFactor_D1_CANONICAL_Seeding_Matrix_V1_0.xlsx")
ОЧІКУВАНИЙ_ХЕШ = ("c5c9a13355fbbf70794a8bd3484154c68b"
                  "630c52ab0c5e6aa3501438351747f2")


class КнигаЙХеш(unittest.TestCase):
    """Інша книга — інший хеш — інша матриця."""

    def test_книга_на_місці_і_хеш_той(self):
        self.assertTrue(КНИГА.exists(), "канонічної книги немає в репозиторії")
        h = hashlib.sha256()
        with open(КНИГА, "rb") as f:
            for блок in iter(lambda: f.read(1 << 16), b""):
                h.update(блок)
        self.assertEqual(h.hexdigest(), ОЧІКУВАНИЙ_ХЕШ)

    def test_json_несе_хеш_книги(self):
        в = М.версія()
        self.assertEqual(в["source_workbook_sha256"], ОЧІКУВАНИЙ_ХЕШ)
        self.assertEqual(в["matrix_version"], "FF-D1-SEED-MATRIX/1.0")

    def test_рантайм_не_відкриває_книгу_й_не_йде_в_мережу(self):
        м = М.матриця()
        self.assertTrue(м["runtime_reads_this_json_only"])
        self.assertTrue(м["runtime_never_opens_the_workbook_or_the_network"])
        джерело = (КОРІНЬ / "app" / "core" / "напрями"
                   / "матриця.py").read_text(encoding="utf-8")
        for заборонене in ("openpyxl", "requests", "urllib", "http"):
            self.assertNotIn(заборонене, джерело,
                             "рантайм матриці не має права на %s"
                             % заборонене)


class СкладМатриці(unittest.TestCase):
    """Рівно той склад, що оголосив Власник."""

    def test_двадцять_один_аркуш(self):
        м = М.матриця()
        self.assertEqual(len(м["compiled_sheets"]), 21)
        self.assertEqual(len(м["historical_only_sheets"]), 5)
        self.assertTrue(м["historical_sheets_are_not_a_rival_authority"])

    def test_кількості_рядків(self):
        м = М.матриця()
        self.assertEqual(len(м["maize_rate_rows"]), 37)
        self.assertEqual(len(м["rape_rate_rows"]), 43)
        self.assertEqual(len(м["soil_climate_cells"]), 63)
        self.assertEqual(len(м["sources"]), 81)
        self.assertEqual(len(м["owner_decisions"]), 28)
        self.assertEqual(len(м["workbook_checks"]), 24)

    def test_клітинки_без_числа_лишились_без_числа(self):
        """52 з числом, 11 без — і 11 несуть НАЗВАНУ причину."""
        к = М.матриця()["soil_climate_cells"]
        з_числом = [x for x in к if x["has_number"]]
        без = [x for x in к if not x["has_number"]]
        self.assertEqual(len(з_числом), 52)
        self.assertEqual(len(без), 11)
        for x in без:
            self.assertIsNone(x["rate_from"], x["cell_id"])
            self.assertIsNone(x["rate_to"], x["cell_id"])
            self.assertTrue(x["numeric_null_reason"], x["cell_id"])

    def test_порожня_межа_НЕ_нуль(self):
        """Перевірка книги Q23 · нуль означав би «не сіяти»."""
        self.assertTrue(М.матриця()["an_empty_bound_is_null_never_zero"])
        усі = (М.матриця()["maize_rate_rows"] + М.матриця()["rape_rate_rows"]
               + М.матриця()["soil_climate_cells"])
        for р in усі:
            for поле in ("rate_from", "rate_to"):
                if р.get(поле) is not None:
                    self.assertGreater(р[поле], 0.0,
                                       "%s.%s" % (р.get("rule_id")
                                                  or р.get("cell_id"), поле))

    def test_односторонні_межі_збереглись(self):
        """ВЕРХНЯ МЕЖА має лише верх, НИЖНЯ — лише низ."""
        рядки = М.матриця()["rape_rate_rows"]
        верхні = [р for р in рядки if р["range_role"] == "UPPER_LIMIT"]
        нижні = [р for р in рядки if р["range_role"] == "LOWER_LIMIT"]
        self.assertTrue(верхні)
        self.assertTrue(нижні)
        for р in верхні:
            self.assertIsNone(р["rate_from"], р["rule_id"])
            self.assertIsNotNone(р["rate_to"], р["rule_id"])
        for р in нижні:
            self.assertIsNotNone(р["rate_from"], р["rule_id"])
            self.assertIsNone(р["rate_to"], р["rule_id"])

    def test_жодного_дубля_ід(self):
        м = М.матриця()
        for ключ, поле in (("maize_rate_rows", "rule_id"),
                           ("rape_rate_rows", "rule_id"),
                           ("soil_climate_cells", "cell_id"),
                           ("active_adjustments", "adjustment_id")):
            іди = [з[поле] for з in м[ключ]]
            self.assertEqual(len(іди), len(set(іди)), ключ)

    def test_нуль_рядків_зі_статусом_кандидата(self):
        """Перевірка книги Q24 · чинне LOW не є «кандидатом»."""
        м = М.матриця()
        for ключ in ("maize_rate_rows", "rape_rate_rows"):
            for р in м[ключ]:
                self.assertNotIn("КАНДИДАТ",
                                 (р["rule_status_original"] or "").upper(),
                                 р["rule_id"])
                self.assertTrue(р["rule_status"].startswith("ACTIVE"),
                                р["rule_id"])

    def test_доказовість_і_статус_це_РІЗНІ_осі(self):
        """Чинне LOW-правило рахується, але дослідом не стає."""
        for ключ in ("maize_rate_rows", "rape_rate_rows"):
            for р in М.матриця()[ключ]:
                self.assertEqual(р["evidence_strength"], "LOW", р["rule_id"])
                self.assertTrue(р["rule_status"].startswith("ACTIVE"))


class БазисиНеПлутаються(unittest.TestCase):
    """Схожі ≠ фізично посіяні ≠ рослини на збиранні."""

    def test_точні_кількості_за_базисом(self):
        м = М.матриця()
        кук = [р["basis"] for р in м["maize_rate_rows"]]
        ріп = [р["basis"] for р in м["rape_rate_rows"]]
        гк = [к["basis"] for к in м["soil_climate_cells"]]
        self.assertEqual(кук.count(М.СХОЖІ), 23)
        self.assertEqual(кук.count(М.ПОСІЯНІ), 14)
        self.assertEqual(ріп.count(М.СХОЖІ), 26)
        self.assertEqual(ріп.count(М.ПОСІЯНІ), 17)
        self.assertEqual(гк.count(М.РОСЛИНИ_ЗБИР), 39)
        self.assertEqual(гк.count(М.СХОЖІ), 24)

    def test_три_базиси_це_три_різні_коди(self):
        self.assertEqual(len({М.СХОЖІ, М.ПОСІЯНІ, М.РОСЛИНИ_ЗБИР}), 3)

    def test_рядок_іншого_базису_НЕ_придатний(self):
        """Головні ворота: без записаної схожості порівняння немає."""
        схожий = next(р for р in М.матриця()["maize_rate_rows"]
                      if р["basis"] == М.СХОЖІ)
        ок, причини = М.оцінити_рядок(схожий, {
            "recorded_basis": М.ПОСІЯНІ, "cec": 10.0,
            "organic_matter": 2.0, "row_spacing_cm": 70})
        self.assertFalse(ок)
        self.assertIn(М.ПР_БАЗИС, причини)


class ПеревіркиКниги(unittest.TestCase):
    """Усі 24 Q-перевірки книги · відтворені арифметикою коду."""

    def test_Q01_Q02_G7(self):
        # ТРИГЕР `G7` — ДВІ УМОВИ: «Пісок / супісок; ЄКО <10». Перша
        # редакція цього фікстура подавала лише ЄКО, тому перевіряла
        # половину тригера — і код, який перевіряв ту саму половину,
        # виглядав правильним.
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM",
            "cec": 7.0, "organic_matter": 2.0, "weather_limiting": False})
        self.assertAlmostEqual(r["adjusted_from"], 63750, places=6)
        self.assertAlmostEqual(r["adjusted_to"], 67500, places=6)

    def test_Q01_Q02_G7_НЕ_на_суглинку(self):
        """Та сама ЄКО, інша текстура — і поправки немає.

        На справжніх даних господарства це не теоретичний випадок:
        одне поле має ЄКО 9,996 на СУГЛИНКУ й отримувало зниження
        норми на 10–15 %, якого книга для суглинку не передбачає.
        """
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM",
            "cec": 9.996, "organic_matter": 2.0, "weather_limiting": False})
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G7"]["state"], "NOT_APPLIED")
        self.assertIn("ОБИДВІ умови", журнал["G7"]["why"])

    def test_Q01_Q02_G7_без_текстури_НЕВСТАНОВЛЕНИЙ(self):
        """`UNKNOWN` не дозвіл і не відмова по суті — він названий."""
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "cec": 7.0, "organic_matter": 2.0, "weather_limiting": False})
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G7"]["state"], "NOT_APPLIED")
        self.assertIn("ТЕКСТУРИ немає", журнал["G7"]["why"])

    def test_Q03_Q04_G8(self):
        # ТРИГЕР `G8` — ТРИ умови: «Органіка >4%; сприятливий
        # ресурсний контекст; погода НЕ обмежує». Фікстур подає всі
        # три, інакше перевірялися б дві з трьох.
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM",
            "cec": 15.0, "organic_matter": 4.5, "weather_limiting": False})
        self.assertAlmostEqual(r["adjusted_from"], 78750, places=6)
        self.assertAlmostEqual(r["adjusted_to"], 82500, places=6)

    def test_Q03_Q04_G8_без_ресурсного_контексту_НЕ_працює(self):
        """Третя умова тригера, якої код не перевіряв зовсім."""
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM",
            "cec": 15.0, "organic_matter": 4.5, "weather_limiting": False})
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G8"]["state"], "NOT_APPLIED")
        self.assertIn("НЕ сприятливий", журнал["G8"]["why"])

    def test_Q05_G8_не_працює_за_обмежувальної_погоди(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM",
            "cec": 15.0, "organic_matter": 4.5, "weather_limiting": True})
        self.assertIsNone(r["adjusted_from"])
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G8"]["state"], "NOT_APPLIED")
        self.assertIn("ОБМЕЖУЄ", журнал["G8"]["why"])

    def test_Q06_готова_ґрунтова_база_не_отримує_G7_вдруге(self):
        r = М.застосувати_поправки(60000, М.КУКУРУДЗА,
                                   {"cec": 7.0, "organic_matter": 2.0},
                                   вже_враховано=["SOIL", "WEATHER"])
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G7"]["state"], "NOT_APPLIED")
        self.assertIn("SOIL", журнал["G7"]["why"])

    def test_Q07_G9(self):
        r = М.застосувати_поправки(500000, М.РІПАК,
                                   {"establishment_risk_defensible": True})
        self.assertAlmostEqual(r["adjusted_from"], 575000, places=6)
        self.assertAlmostEqual(r["adjusted_to"], 575000, places=6)

    def test_Q08_G9_не_дублює_вже_враховані_втрати(self):
        r = М.застосувати_поправки(500000, М.РІПАК,
                                   {"establishment_risk_defensible": True},
                                   вже_враховано=["SPACING", "ESTABLISHMENT"])
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G9"]["state"], "NOT_APPLIED")
        self.assertIn("ESTABLISHMENT", журнал["G9"]["why"])

    def test_Q09_Q10_Q11_маршрут_качана(self):
        self.assertEqual(М.маршрут_качана(None)["route"], "GENERIC")
        self.assertEqual(М.маршрут_качана("")["route"], "GENERIC")
        self.assertEqual(М.маршрут_качана("FLEX")["route"], "FLEX")
        self.assertEqual(М.маршрут_качана("FIXED")["route"], "FIXED")
        self.assertFalse(М.маршрут_качана(None)["documented"])
        for значення in (None, "FLEX", "FIXED"):
            self.assertTrue(
                М.маршрут_качана(значення)["no_morphotype_was_guessed"])

    def test_Q12_невідома_погода_не_дає_надбавки_G8(self):
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "LOAM",
            "cec": 15.0, "organic_matter": 4.5, "weather_limiting": None})
        self.assertTrue(r["adjusted_equals_base"])
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertIn("НЕВІДОМІ", журнал["G8"]["why"])

    def test_Q13_Q14_схожі_в_рослини(self):
        self.assertAlmostEqual(
            М.схожі_в_рослини(450000, 0.72, 0.80)["plants_per_m2_at_harvest"],
            25.92, places=6)
        self.assertAlmostEqual(
            М.схожі_в_рослини(550000, 0.72, 0.80)["plants_per_m2_at_harvest"],
            31.68, places=6)

    def test_Q15_весна_без_коефіцієнта_порожня(self):
        r = М.схожі_в_рослини(450000, 0.72, None)
        self.assertIsNotNone(r["plants_per_m2_to_winter"])
        self.assertIsNone(r["plants_per_m2_at_harvest"])
        self.assertIn("порожня", r["why"])

    def test_Q16_фізичні_без_схожості_густоти_не_дають(self):
        r = М.схожі_в_рослини(450000, None, 0.80)
        self.assertIsNone(r["plants_per_m2_to_winter"])
        self.assertIsNone(r["plants_per_m2_at_harvest"])
        self.assertTrue(
            r["a_missing_phase_factor_leaves_that_density_empty_not_zero"])

    def test_Q17_Q18_зворотний_розрахунок(self):
        self.assertAlmostEqual(М.рослини_в_схожі(35, 0.72, 0.80),
                               607638.888888889, places=4)
        self.assertAlmostEqual(М.рослини_в_схожі(45, 0.72, 0.80),
                               781250.0000000001, places=4)

    def test_Q19_Q20_коефіцієнти_з_чинного_правила(self):
        g7 = М._поправка("G7")
        g9 = М._поправка("G9")
        self.assertAlmostEqual(g7["factor_from"], -0.15, places=9)
        self.assertAlmostEqual(g9["factor_from"], 0.15, places=9)
        self.assertAlmostEqual(g9["factor_to"], 0.15, places=9)

    def test_Q21_Q22_геометрія(self):
        self.assertAlmostEqual(
            М.геометрія(634000, 12.5)["seeds_per_row_metre"], 7.925,
            places=6)
        self.assertAlmostEqual(
            М.геометрія(634000, 70)["seeds_per_row_metre"], 44.38, places=4)

    def test_Q23_порожня_межа_не_нуль(self):
        верхній = next(р for р in М.матриця()["rape_rate_rows"]
                       if р["range_role"] == "UPPER_LIMIT")
        self.assertIsNone(верхній["rate_from"])
        self.assertNotEqual(верхній["rate_from"], 0)

    def test_Q24_нуль_кандидатів(self):
        м = М.матриця()
        кандидати = [р["rule_id"] for ключ in ("maize_rate_rows",
                                               "rape_rate_rows")
                     for р in м[ключ]
                     if "КАНДИДАТ" in (р["rule_status_original"]
                                       or "").upper()]
        self.assertEqual(кандидати, [])

    def test_усі_24_перевірки_книги_мають_PASS_у_книзі(self):
        """Книга сама себе перевірила; ми звіряємось із її звітом."""
        перевірки = М.матриця()["workbook_checks"]
        self.assertEqual(len(перевірки), 24)
        for п in перевірки:
            self.assertEqual((п.get("Результат") or "").upper(), "PASS",
                             п.get("ID"))


class МутаціїВаляться(unittest.TestCase):
    """Ворота не декоративні: зламане мусить ПАДАТИ."""

    def test_мутація_ІД_правила_валить_підбір(self):
        рядок = copy.deepcopy(next(
            р for р in М.матриця()["maize_rate_rows"]
            if р["basis"] == М.ПОСІЯНІ))
        рядок["rule_id"] = "ПІДМІНЕНИЙ"
        опис = М._обраний_опис(рядок)
        self.assertNotEqual(опис["rule_id"],
                            next(р["rule_id"] for р
                                 in М.матриця()["maize_rate_rows"]
                                 if р["basis"] == М.ПОСІЯНІ))

    @staticmethod
    def _факти_під_рядок(рядок):
        """Факти, за яких цей рядок СПРАВДІ придатний.

        Інакше мутація порівнювала б False із False — перша редакція
        цього тесту саме так і робила й нічого не стерегла.
        """
        п = рядок["predicates"]
        сп = п["row_spacing"]
        міжряддя = None
        if сп.get("values_cm"):
            міжряддя = сп["values_cm"][0]
        elif сп.get("range_cm"):
            міжряддя = сп["range_cm"][0]
        єко = (п["cec_min"] if п["cec_min"] is not None
               else (п["cec_max"] - 1 if п["cec_max"] is not None else 10.0))
        ом = (п["om_min"] if п["om_min"] is not None
              else (п["om_max"] - 0.1 if п["om_max"] is not None else 2.0))
        # СТРОК СІВБИ · дата всередині вікна рядка, коли вікно є.
        ст = п["sowing_window"]
        дата = None
        if ст.get("state") == "EXTRACTED":
            край = ст.get("from") or ст.get("to")
            дата = "2024-%02d-%02d" % (край[0], край[1])
        return {"recorded_basis": рядок["basis"], "cec": єко,
                "organic_matter": ом, "row_spacing_cm": міжряддя,
                "documented_genotype": None, "sowing_date": дата}

    def test_мутація_базису_робить_рядок_непридатним(self):
        рядок = copy.deepcopy(next(
            р for р in М.матриця()["maize_rate_rows"]
            if р["basis"] == М.ПОСІЯНІ
            and р["predicates"]["sowing_window"]["state"]
                != "NOT_EXTRACTABLE_FROM_THE_ROW_TEXT"
            and р["predicates"]["cec_state"] != "NOT_EXTRACTABLE_FROM_THE_"
                                                "ROW_TEXT"
            and р["predicates"]["row_spacing"]["state"] != "NOT_EXTRACTABLE_"
                                                           "FROM_THE_ROW_TEXT"
            and not (р["ear_type_model"] or "").startswith(
                "NAMED_GENOTYPE_ONLY")))
        факти = self._факти_під_рядок(рядок)
        ок_до, причини_до = М.оцінити_рядок(рядок, факти)
        self.assertTrue(ок_до,
                        "рядок мусить бути придатним ДО мутації, інакше "
                        "тест нічого не стереже: %s" % причини_до)
        рядок["basis"] = М.СХОЖІ
        ок_після, причини = М.оцінити_рядок(рядок, факти)
        self.assertFalse(ок_після)
        self.assertIn(М.ПР_БАЗИС, причини)

    def test_виключність_G7_G8_не_обходиться(self):
        """Обидва тригери разом НЕ дають двох поправок."""
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "cec": 7.0, "organic_matter": 4.5, "weather_limiting": False})
        self.assertLessEqual(len(r["applied"]), 1)
        self.assertTrue(r["soil_resource_adjustments_are_mutually_exclusive"])
        # За суперечливих тригерів одного механізму не беремо жодного.
        self.assertEqual(r["applied"], [])

    def test_G9_не_застосовується_двічі(self):
        r = М.застосувати_поправки(500000, М.РІПАК,
                                   {"establishment_risk_defensible": True})
        іди = [з["adjustment_id"] for з in r["applied"]]
        self.assertEqual(іди.count("G9"), 1)
        self.assertAlmostEqual(r["adjusted_to"], 575000, places=6)
        # Подвоєння дало б 661 250 — цього числа не існує.
        self.assertNotAlmostEqual(r["adjusted_to"], 500000 * 1.15 * 1.15,
                                  places=0)

    def test_G12_нормі_нічого_не_робить(self):
        r = М.застосувати_поправки(500000, М.РІПАК,
                                   {"establishment_risk_defensible": False})
        журнал = {з["adjustment_id"]: з for з in r["log"]}
        self.assertEqual(журнал["G12"]["state"], "RISK_SIGNAL_ONLY")
        self.assertEqual(r["applied"], [])

    def test_відсоток_норми_НЕ_відсоток_урожаю(self):
        # Фікстур мусить СПРАЦЮВАТИ поправкою, інакше перевірка
        # «у блоці немає інших чисел» виконується тривіально — просто
        # тому, що скоригованих меж немає взагалі.
        r = М.застосувати_поправки(75000, М.КУКУРУДЗА, {
            "soil_texture_class": "SANDY LOAM",
            "cec": 7.0, "organic_matter": 2.0, "weather_limiting": False})
        self.assertTrue(r["applied"], "фікстур не спрацював поправкою")
        self.assertTrue(r["a_percent_of_seed_rate_is_not_a_percent_of_yield"])
        self.assertTrue(r["this_block_creates_no_delta_y_and_no_money"])
        # Перевіряється відсутність ЧИСЛА врожаю чи грошей, а не підрядок:
        # перша редакція ловила власне ж заперечення
        # `this_block_creates_no_delta_y_and_no_money` і падала на ньому.
        числові_ключі = {к for к, v in r.items()
                         if isinstance(v, (int, float))
                         and not isinstance(v, bool)}
        self.assertEqual(числові_ключі,
                         {"base_rate", "adjusted_from", "adjusted_to"},
                         "у блоці поправок не має бути жодного іншого числа")
        for к in r:
            for заборонене in ("delta", "uah", "грн", "yield_t", "money_"):
                self.assertFalse(
                    к.startswith(заборонене),
                    "ключ %s виглядає як врожай або гроші" % к)


class ВитягПредикатів(unittest.TestCase):
    """Витяг консервативний, версіонований і звірений з оригіналом."""

    def test_витягнуті_межі_збігаються_з_текстом(self):
        знайдено = 0
        for ключ in ("maize_rate_rows", "rape_rate_rows"):
            for р in М.матриця()[ключ]:
                п = р["predicates"]
                if п["cec_state"] != "EXTRACTED":
                    continue
                знайдено += 1
                текст = р["soil_cec_om_text"] or ""
                self.assertIn("ЄКО", текст, р["rule_id"])
                # Хоч одна з меж мусить бути числом.
                self.assertTrue(п["cec_min"] is not None
                                or п["cec_max"] is not None, р["rule_id"])
        self.assertGreaterEqual(знайдено, 20)

    def test_невитягнуте_НІКОЛИ_не_вважається_збігом(self):
        рядок = next(р for р in М.матриця()["maize_rate_rows"]
                     if р["predicates"]["cec_state"] == "NOT_EXTRACTABLE_"
                     "FROM_THE_ROW_TEXT")
        ок, причини = М.оцінити_рядок(рядок, {
            "recorded_basis": рядок["basis"], "cec": 7.0,
            "organic_matter": 2.0, "row_spacing_cm": 70})
        self.assertFalse(ок)
        self.assertIn(М.ПР_ЄКО_НЕ_ВИТЯГТИ, причини)

    def test_предикат_оголошує_свою_консервативність(self):
        for ключ in ("maize_rate_rows", "rape_rate_rows"):
            for р in М.матриця()[ключ]:
                п = р["predicates"]
                self.assertTrue(п["extraction_is_conservative_and_versioned"])
                self.assertTrue(
                    п["an_unextractable_dimension_never_counts_as_a_match"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
