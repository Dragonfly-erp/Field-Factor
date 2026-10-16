# -*- coding: utf-8 -*-
"""D2 E2-E6 · ворота профілю, погодний контекст, пул аналогів, гроші.

Тільки синтетичні дані. Жодне число культурного профілю тут не
активується: там, де потрібен підписаний профіль, тест САМ створює
тимчасовий носій погодження у власній теці й прибирає його за собою.
Саме так видно, що ворота є єдиним, що стоїть між непогодженим числом і
розрахунком — і що після погодження розрахунок іде чинним сервісом, а не
новим.
"""
import json
import tempfile
import unittest
from pathlib import Path

from app.core.напрями import аналоги_сівби as АН
from app.core.напрями import гроші_сівби as ГС
from app.core.напрями import контраст_сівби as КС
from app.core.напрями import погода_сівби as ПОГ
from app.core.напрями import профіль_сівби as ПРОФ

КУЛЬТУРА = "Пшениця озима"
ВОРОТА_ЦІНИ = {"eligible": True, "price_uah_t": "8000",
               "as_of_date": "2026-09-20", "vat_status": "EX_VAT",
               "farm": "synthetic", "crop": КУЛЬТУРА}


class ПідписанийПрофіль:
    """Тимчасовий носій погодження Власника · лише на час тесту."""

    def __init__(self, культури_й_шляхи, відпечаток=None, назвати=True):
        self.тека = tempfile.TemporaryDirectory()
        self.старий = ПРОФ.ФАЙЛ_ПОГОДЖЕННЯ
        шлях = Path(self.тека.name) / "approval.json"
        запис = {
            "schema": "fieldfactor.d2.sowing-profiles.owner-approval/v1",
            "date": "2026-10-17",
            "owner_statement": "СИНТЕТИЧНИЙ тестовий носій, не рішення",
            "parameters_sha256": (відпечаток if відпечаток is not None
                                  else ПРОФ.реєстр()["sha256"]),
            "approved_pathways": ([{"crop": к, "pathway": ш}
                                   for к, ш in культури_й_шляхи]
                                  if назвати else []),
        }
        шлях.write_text(json.dumps(запис, ensure_ascii=False),
                        encoding="utf-8")
        self.шлях = шлях

    def __enter__(self):
        ПРОФ.ФАЙЛ_ПОГОДЖЕННЯ = str(self.шлях)
        ПРОФ._КЕШ.pop("погодження", None)
        ПРОФ._КЕШ.pop("погодження_ключ", None)
        return self

    def __exit__(self, *_):
        ПРОФ.ФАЙЛ_ПОГОДЖЕННЯ = self.старий
        ПРОФ._КЕШ.pop("погодження", None)
        ПРОФ._КЕШ.pop("погодження_ключ", None)
        self.тека.cleanup()
        return False


class РеєстрПрофілів(unittest.TestCase):
    def test_усі_вісім_культур_мають_картку(self):
        зв = ПРОФ.покриття()
        self.assertEqual(зв["crops_with_a_card"], 8)
        self.assertTrue(зв["all_eight_crops_stay_in_the_matrix"])
        self.assertEqual(зв["registry_status"], "REVIEW_ONLY")
        очікувані = {"Кукурудза на зерно", "Пшениця озима", "Ріпак озимий",
                     "Соняшник", "Соя", "Жито озиме", "Горох", "Гречка"}
        self.assertEqual({р["crop"] for р in зв["profiles"]}, очікувані)

    def test_жодного_дозволеного_шляху_без_погодження(self):
        зв = ПРОФ.покриття()
        self.assertEqual(зв["crops_with_any_allowed_pathway"], 0)
        self.assertFalse(зв["owner_approval_carrier_present"])
        for культура in ПРОФ.культури():
            for шлях in ПРОФ.ШЛЯХИ:
                with self.subTest(культура=культура, шлях=шлях):
                    д = ПРОФ.дозвіл(культура, шлях)
                    self.assertFalse(д["allowed"])
                    self.assertEqual(д["state"], ПРОФ.НЕ_ПІДПИСАНО)
                    self.assertTrue(д["what_would_open_it"])

    def test_кожна_картка_має_блокер_і_джерела(self):
        for р in ПРОФ.покриття()["profiles"]:
            with self.subTest(культура=р["crop"]):
                self.assertTrue(р["blocked_reason"])
                self.assertTrue(р["sources"])
                self.assertTrue(р["profile_id"])

    def test_реєстр_не_містить_коефіцієнтів(self):
        """Непогоджені числа в продукт не копіюються взагалі."""
        текст = json.dumps(ПРОФ.реєстр()["registry"], ensure_ascii=False)
        self.assertNotIn("EXPERT_PROPOSED\": {", текст)
        for картка in (ПРОФ.реєстр()["registry"]["profiles"]):
            self.assertNotIn("numeric_j", картка)
            self.assertNotIn("numeric_s", картка)
            self.assertNotIn("numeric_f", картка)
        self.assertTrue(ПРОФ.реєстр()["registry"]
                        ["no_numeric_coefficient_is_stored_here"])

    def test_числа_недосяжні_доки_ворота_закриті(self):
        числа, стан = ПРОФ.числа(КУЛЬТУРА, "S")
        self.assertIsNone(числа)
        self.assertFalse(стан["allowed"])

    def test_невідома_культура_й_невідомий_шлях(self):
        self.assertEqual(ПРОФ.дозвіл("Квіти", "J")["state"], ПРОФ.НЕМА_КАРТКИ)
        self.assertEqual(ПРОФ.дозвіл(КУЛЬТУРА, "X")["state"],
                         ПРОФ.НЕВІДОМИЙ_ШЛЯХ)

    def test_носій_з_чужим_відпечатком_не_відкриває(self):
        with ПідписанийПрофіль([(КУЛЬТУРА, "S")], відпечаток="0" * 64):
            # Картка все одно не підписана, тому спершу спрацює вона;
            # перевіряємо саме прив'язку на штучно підписаній картці.
            картка = ПРОФ.картка(КУЛЬТУРА)
            картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
            try:
                д = ПРОФ.дозвіл(КУЛЬТУРА, "S")
                self.assertFalse(д["allowed"])
                self.assertEqual(д["state"], ПРОФ.НОСІЙ_ІНШІ_БАЙТИ)
            finally:
                картка["s_scope"] = "NOT_APPROVED"

    def test_носій_що_не_називає_культуру_не_відкриває(self):
        with ПідписанийПрофіль([], назвати=False):
            картка = ПРОФ.картка(КУЛЬТУРА)
            картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
            try:
                д = ПРОФ.дозвіл(КУЛЬТУРА, "S")
                self.assertFalse(д["allowed"])
                self.assertEqual(д["state"], ПРОФ.НОСІЙ_НЕ_НАЗИВАЄ)
            finally:
                картка["s_scope"] = "NOT_APPROVED"

    def test_відсутній_носій_при_підписаній_картці(self):
        картка = ПРОФ.картка(КУЛЬТУРА)
        картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        try:
            д = ПРОФ.дозвіл(КУЛЬТУРА, "S")
            self.assertEqual(д["state"], ПРОФ.НЕМА_НОСІЯ)
        finally:
            картка["s_scope"] = "NOT_APPROVED"

    def test_повний_підпис_відкриває_рівно_названий_шлях(self):
        картка = ПРОФ.картка(КУЛЬТУРА)
        картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        try:
            with ПідписанийПрофіль([(КУЛЬТУРА, "S")]):
                self.assertTrue(ПРОФ.дозвіл(КУЛЬТУРА, "S")["allowed"])
                # Інший шлях і інша культура лишаються закритими.
                self.assertFalse(ПРОФ.дозвіл(КУЛЬТУРА, "F")["allowed"])
                self.assertFalse(ПРОФ.дозвіл("Гречка", "S")["allowed"])
        finally:
            картка["s_scope"] = "NOT_APPROVED"


class ПогоднийКонтекст(unittest.TestCase):
    def ряд(self, роки=(2020, 2021, 2022, 2023, 2024), пропуск=None):
        дати, значення = [], []
        for рік in роки:
            довжина = ПОГ._довжина_року(рік)
            for день in range(довжина):
                import datetime
                дата = datetime.date(рік, 1, 1) + datetime.timedelta(день)
                дати.append(дата.isoformat())
                значення.append(None if (пропуск == рік and день == 5)
                                else 10.0)
        return {"дати": дати,
                "ряди": {"temperature_2m_mean (°C)": значення}}

    def test_повні_й_неповні_роки(self):
        п = ПОГ.покриття_ряду(self.ряд(пропуск=2022))
        self.assertEqual(п["complete_years"], [2020, 2021, 2023, 2024])
        self.assertEqual(п["years"][2022]["gaps_by_indicator"]
                         ["temperature_2m_mean (°C)"], 1)
        self.assertFalse(п["years"][2022]["complete"])
        self.assertTrue(п["a_gap_is_never_read_as_a_zero"])

    def test_відсічка_знань_вилучає_рік_рішення(self):
        пр = ПОГ.придатні_роки(self.ряд(), "2024-09-20")
        self.assertEqual(пр["years"], [2020, 2021, 2022, 2023])
        self.assertEqual(пр["years_excluded_by_the_cutoff"], [2024])
        self.assertTrue(пр["the_season_of_the_decision_is_excluded_by_"
                           "definition"])

    def test_без_дати_рішення_відсічка_неможлива(self):
        self.assertEqual(ПОГ.придатні_роки(self.ряд(), None)["state"],
                         ПОГ.БЕЗ_ДАТИ_РІШЕННЯ)

    def test_горизонти_це_перелік_а_не_вибір(self):
        г = ПОГ.горизонти([2016, 2017, 2018, 2019, 2020, 2021])
        self.assertEqual([к["length"] for к in г["candidate_horizons"]],
                         [3, 4, 5, 6])
        self.assertEqual(г["candidate_horizons"][0]["years"],
                         [2019, 2020, 2021])
        self.assertTrue(г["these_are_candidates_not_a_choice"])
        self.assertTrue(г["whole_years_only_no_synthetic_median_year"])
        self.assertTrue(г["a_horizon_is_never_chosen_by_the_largest_money"])

    def test_замало_років_для_мінімального_горизонту(self):
        self.assertEqual(ПОГ.горизонти([2023, 2024])["candidate_horizons"], [])

    def test_залежні_висновки_названо_відсутніми(self):
        к = ПОГ.контекст(self.ряд(), "2024-09-20", культура=КУЛЬТУРА)
        self.assertEqual(к["biological_season"]["state"],
                         ПОГ.СЕЗОН_БЕЗ_ПРОФІЛЮ)
        self.assertEqual(к["working_horizon"]["state"],
                         ПОГ.ВИБІР_БЕЗ_КРИТЕРІЮ)
        self.assertEqual(к["j_verdict"]["state"], ПОГ.J_БЕЗ_ПРОФІЛЮ)
        self.assertEqual(к["feature_distributions"]["state"],
                         ПОГ.СЕЗОН_БЕЗ_ПРОФІЛЮ)
        self.assertEqual(к["numeric_eligibility"], "NOT_EVALUATED")
        self.assertTrue(к["this_module_has_no_agronomic_threshold"])

    def test_немає_ряду(self):
        self.assertEqual(ПОГ.покриття_ряду({})["state"], ПОГ.БЕЗ_РЯДУ)


class ПулАналогів(unittest.TestCase):
    """Пул стоїть на `подія_сівби`, тому фікстури ті самі, що в E1."""

    def дані(self, рядки, журнал):
        import importlib.util
        шлях = Path(__file__).with_name("test_подія_сівби.py")
        spec = importlib.util.spec_from_file_location("_e1", шлях)
        модуль = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(модуль)
        self._e1 = модуль
        поля = sorted({р["field_id"] for р in рядки})
        return модуль._дані(рядки, журнал, поля=tuple(поля))

    def рядок(self, поле, рік, культура=КУЛЬТУРА, урожай=60.0,
              збирання=None):
        return {"field_id": поле, "рік": рік, "культура": культура,
                "врожайність_ц_га": урожай,
                "дата_збирання": збирання or ("%d-07-20" % рік)}

    def журнал(self, поле, рік, дата, культура=КУЛЬТУРА):
        return {"field_id": поле, "рік": рік, "культура": культура,
                "дата_посіву": дата, "дата_посіву_у_джерелі": дата,
                "джерело_дати_посіву": "з таблиці",
                "впевненість_дати_посіву": "висока"}

    def test_пул_реєструється_без_урожаю_і_без_цілі(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025),
                 self.рядок("C", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10"),
                  self.журнал("C", 2025, "2024-10-05")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["state"], АН.ЗАРЕЄСТРОВАНО)
        self.assertTrue(п["pool_was_registered_without_reading_any_yield"])
        поля = {к["canonical_field_id"] for к in п["candidates"]}
        self.assertEqual(поля, {"B", "C"})
        for к in п["candidates"]:
            self.assertNotIn("recorded_yield_c_ha", к)
            self.assertTrue(к["yield_is_deliberately_absent_from_this_record"])
        self.assertIn(АН.САМА_ЦІЛЬ, [в["why"] for в in п["excluded"]])

    def test_та_сама_дата_нічого_не_перевіряє(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-20")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["candidates"], [])
        self.assertEqual(п["state"], АН.БЕЗ_КАНДИДАТІВ)
        self.assertIn(АН.ТА_САМА_ДАТА, [в["why"] for в in п["excluded"]])

    def test_інша_культура_й_подія_без_дати_виключені(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025, культура="Соя"),
                 self.рядок("C", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        причини = {в["why"] for в in п["excluded"]}
        self.assertIn(АН.ІНША_КУЛЬТУРА, причини)
        self.assertIn(АН.БЕЗ_ДАТИ, причини)
        self.assertEqual(п["candidates"], [])

    def test_те_саме_поле_іншого_сезону_придатне_але_позначене(self):
        рядки = [self.рядок("A", 2025), self.рядок("A", 2024)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("A", 2024, "2023-09-25")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(len(п["candidates"]), 1)
        self.assertTrue(п["candidates"][0]["is_the_same_field_as_the_target"])
        self.assertEqual(п["balance"]["candidates_on_the_target_field_itself"],
                         1)
        self.assertEqual(п["balance"]["independent_fields"], 0)

    def test_обидва_плеча_і_стійкість(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025),
                 self.рядок("C", 2024)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10"),
                  self.журнал("C", 2024, "2023-10-05")]
        б = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))["balance"]
        # B — того самого сезону й раніший; C — іншого сезону, тому плече
        # для нього НЕ встановлюється: абсолютна дата іншого року зробила
        # б його «ранішим» незалежно від його місця у власному сезоні.
        self.assertEqual(б["same_harvest_season_candidates"], 1)
        self.assertEqual(б["earlier_arm_within_the_same_season"], 1)
        self.assertEqual(б["later_arm_within_the_same_season"], 0)
        self.assertEqual(б["other_season_candidates"], 1)
        self.assertEqual(б["arm_not_established_for_other_seasons"], 1)
        self.assertFalse(б["both_arms_present"])
        self.assertTrue(б["survives_leaving_one_field_out"])
        self.assertTrue(б["both_arms_present_is_not_admissibility"])

    def test_обидва_плеча_в_межах_одного_сезону(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025),
                 self.рядок("C", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10"),
                  self.журнал("C", 2025, "2024-10-05")]
        б = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))["balance"]
        self.assertEqual(б["earlier_arm_within_the_same_season"], 1)
        self.assertEqual(б["later_arm_within_the_same_season"], 1)
        self.assertTrue(б["both_arms_present"])

    def test_доказовість_не_піднімається_і_гроші_заблоковані(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["evidence_class"], АН.АСОЦІАЦІЯ)
        self.assertTrue(п["evidence_class_cannot_be_raised_here"])
        self.assertTrue(п["money_is_blocked_because"])
        self.assertFalse(п["s_local_pathway_gate"]["allowed"])
        self.assertTrue(п["no_composite_similarity_distance_was_computed"])

    def test_ціль_без_дати_не_дає_пулу(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("B", 2025, "2024-09-10")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["state"], АН.БЕЗ_ДАТИ_ЦІЛІ)
        self.assertEqual(п["candidates"], [])


class ВоротаКонтрасту(unittest.TestCase):
    """Саме ті проби, що показали слабкі місця чинних помічників."""

    def test_нульовий_і_відємний_урожай(self):
        for y in (0.0, -3.0):
            with self.subTest(y=y):
                в = КС.ворота_відносного(y, 0.96, 1.0)
                self.assertFalse(в["passed"])
                self.assertEqual(в["state"], КС.УРОЖАЙ_НЕ_ДОДАТНИЙ)

    def test_нечисла_не_проходять(self):
        for y in (None, True, float("nan"), float("inf"), "шість"):
            with self.subTest(y=y):
                self.assertEqual(КС.ворота_відносного(y, 0.96, 1.0)["state"],
                                 КС.НЕ_ЧИСЛО)

    def test_нульова_реакція_не_стає_знаменником(self):
        self.assertEqual(КС.ворота_відносного(6.0, 0.0, 1.0)["state"],
                         КС.ВІДГУК_НЕ_ДОДАТНИЙ)

    def test_загибель_не_стає_знаменником(self):
        в = КС.ворота_відносного(6.0, 0.96, 1.0,
                                 роль_події="TERMINAL_DOCUMENTED_FAILURE")
        self.assertEqual(в["state"], КС.ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК)

    def test_неповний_ансамбль_і_ненормовані_ваги(self):
        неповний = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                    {"scenario_id": "b", "delta_y_t_ha": None}]
        self.assertEqual(КС.ворота_сценаріїв(неповний, {"a": .5, "b": .5})
                         ["state"], КС.НЕПОВНИЙ_АНСАМБЛЬ)
        повний = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                  {"scenario_id": "b", "delta_y_t_ha": 0.4}]
        в = КС.ворота_сценаріїв(повний, {"a": 1, "b": 1})
        self.assertEqual(в["state"], КС.ВАГИ_НЕ_ОДИНИЦЯ)
        self.assertEqual(в["weights_sum"], 2.0)
        self.assertTrue(в["no_silent_renormalisation"])

    def test_дублікат_ід_і_ваги_не_покривають(self):
        дубль = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                 {"scenario_id": "a", "delta_y_t_ha": 0.2}]
        self.assertEqual(КС.ворота_сценаріїв(дубль, {"a": 1.0})["state"],
                         КС.НЕУНІКАЛЬНІ_ID)
        один = [{"scenario_id": "a", "delta_y_t_ha": 0.4}]
        self.assertEqual(КС.ворота_сценаріїв(один, {"a": .5, "b": .5})
                         ["state"], КС.ВАГИ_НЕ_ПОКРИВАЮТЬ)

    def test_майбутня_база_не_дорівнює_факту_чи_еталону(self):
        self.assertEqual(КС.ворота_майбутньої_бази(6.0, y_обс=6.0)["state"],
                         КС.БАЗА_НЕ_НЕЗАЛЕЖНА)
        self.assertEqual(КС.ворота_майбутньої_бази(6.2, y4=6.2)["state"],
                         КС.БАЗА_НЕ_НЕЗАЛЕЖНА)
        self.assertTrue(КС.ворота_майбутньої_бази(7.0, y_обс=6.0, y4=6.2)
                        ["passed"])

    def test_витік_майбутньої_інформації(self):
        пізній = {"policy_id": "p1",
                  "inputs": [{"name": "rain", "as_of": "2024-10-05"}]}
        self.assertEqual(КС.ворота_політики(пізній, "2024-09-20")["state"],
                         КС.ВИТІК_МАЙБУТНЬОГО)
        без_дати = {"policy_id": "p1",
                    "inputs": [{"name": "rain", "as_of": "невідомо"}]}
        self.assertEqual(КС.ворота_політики(без_дати, "2024-09-20")["state"],
                         КС.ВИТІК_МАЙБУТНЬОГО)
        ранній = {"policy_id": "p1",
                  "inputs": [{"name": "rain", "as_of": "2024-09-01"}]}
        self.assertTrue(КС.ворота_політики(ранній, "2024-09-20")["passed"])

    def test_профіль_стоїть_перед_математикою(self):
        р = КС.умовний_контраст(КУЛЬТУРА, 6.0, 0.96, 1.0)
        self.assertEqual(р["state"], КС.ПРОФІЛЬ_ЗАКРИТИЙ)
        self.assertIsNone(р["delta_y_t_ha"])
        ф = КС.умовне_майбутнє(КУЛЬТУРА, {}, {}, "2024-09-20", b_f=7.0)
        self.assertEqual(ф["state"], КС.ПРОФІЛЬ_ЗАКРИТИЙ)
        self.assertTrue(ф["f_is_never_minus_s"])
        self.assertTrue(ф["the_historical_contrast_is_not_an_input_here"])


class ПісляПогодженняПрофілю(unittest.TestCase):
    """Що станеться, КОЛИ Власник підпише шлях · на синтетичному носії.

    Жодне число продукту цим не активується: носій тимчасовий, а картка
    повертається у `NOT_APPROVED` одразу після перевірки. Сенс тесту —
    показати, що після погодження розрахунок іде ЧИННОЮ математикою й
    чинним грошовим сервісом, а не новим.
    """

    def setUp(self):
        self.картка = ПРОФ.картка(КУЛЬТУРА)
        self.картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        self.носій = ПідписанийПрофіль([(КУЛЬТУРА, "S")])
        self.носій.__enter__()

    def tearDown(self):
        self.носій.__exit__(None, None, None)
        self.картка["s_scope"] = "NOT_APPROVED"

    def test_вектор_документа_03_відтворюється_чинною_математикою(self):
        """`Yobs=6, qA=0,96, qB=1` → `−0,25 т/га`."""
        р = КС.умовний_контраст(КУЛЬТУРА, 6.0, 0.96, 1.0)
        self.assertTrue(р["profile_gate"]["allowed"])
        self.assertAlmostEqual(р["delta_y_t_ha"], -0.25, places=9)
        self.assertAlmostEqual(р["counterfactual_yield_t_ha"], 6.25, places=9)
        self.assertTrue(р["sign_is_actual_minus_reference"])

    def test_гроші_йдуть_чинним_сервісом_зі_знаком(self):
        """`−0,25 × 8000 = −2000 грн/га`; на 40 га — `−80 000 грн`."""
        г = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ,
                       площа_події_га=40)
        self.assertEqual(г["state"], ГС.ОЦІНЕНО)
        self.assertEqual(г["signed_uah_per_ha"], "-2000.00")
        self.assertEqual(г["signed_uah_for_the_event"], -80000.0)
        self.assertTrue(г["sign_survived_the_multiplication"])
        self.assertEqual(г["reuses"],
                         "app/core/напрями/гроші.оцінити_контраст_практики")

    def test_інваріанти_грошей_тримаються(self):
        г = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ, площа_події_га=40)
        self.assertFalse(г["is_a_canonical_ledger_booking"])
        self.assertFalse(г["is_capped_to_the_y4_gap"])
        self.assertFalse(г["summable_with_d1"])
        self.assertFalse(г["summable_between_s_and_f"])
        self.assertFalse(г["summable_between_local_and_external"])
        self.assertFalse(г["is_net_profit_or_margin_or_roi"])
        self.assertTrue(г["is_a_conditional_gross_revenue_difference"])

    def test_зміна_ціни_не_змінює_фізики(self):
        дешевше = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ)
        дорожче = ГС.оцінити(КУЛЬТУРА, "S", -0.25,
                             dict(ВОРОТА_ЦІНИ, price_uah_t="9000"))
        self.assertEqual(дешевше["delta_y_t_ha"], дорожче["delta_y_t_ha"])
        self.assertEqual(дешевше["signed_uah_per_ha"], "-2000.00")
        self.assertEqual(дорожче["signed_uah_per_ha"], "-2250.00")

    def test_без_ціни_фізика_лишається(self):
        г = ГС.оцінити(КУЛЬТУРА, "S", -0.25,
                       {"eligible": False, "state": "NO_PRICE"})
        self.assertIsNone(г["signed_uah_per_ha"])
        self.assertEqual(г["delta_y_t_ha"], -0.25)
        self.assertTrue(г["the_physical_quantity_is_unchanged_by_the_price"])

    def test_без_площі_події_суми_по_полю_немає(self):
        г = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ)
        self.assertIsNone(г["signed_uah_for_the_event"])
        self.assertEqual(г["event_sum_state"], ГС.ПЛОЩА_НЕ_ЗАПИСАНА)

    def test_без_фізики_грошей_немає_і_нуля_теж(self):
        г = ГС.оцінити(КУЛЬТУРА, "S", None, ВОРОТА_ЦІНИ)
        self.assertEqual(г["state"], ГС.БЕЗ_ФІЗИКИ)
        self.assertIsNone(г["signed_uah_per_ha"])
        self.assertTrue(г["unknown_was_not_replaced_by_zero"])

    def test_підписаний_s_не_відкриває_f(self):
        self.assertFalse(ГС.оцінити(КУЛЬТУРА, "F", -0.25, ВОРОТА_ЦІНИ)
                         ["profile_gate"]["allowed"])


class Специфікації(unittest.TestCase):
    def test_кожен_модуль_називає_свої_межі(self):
        for модуль in (ПРОФ, ПОГ, АН, КС, ГС):
            with self.subTest(модуль=модуль.__name__):
                спец = модуль.специфікація()
                self.assertTrue(спец["module_version"])
        self.assertTrue(ПРОФ.специфікація()["refusal_is_the_default"])
        self.assertTrue(КС.специфікація()
                        ["profile_gate_runs_before_any_arithmetic"])
        self.assertTrue(ГС.специфікація()["role"].startswith("адаптер"))


if __name__ == "__main__":
    unittest.main()
