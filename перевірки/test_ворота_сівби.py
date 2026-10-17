# -*- coding: utf-8 -*-
"""D2 E2-E6 · ворота профілю, погода, пул аналогів, контрасти, гроші.

Тільки синтетичні дані. Там, де потрібен підписаний профіль, тест САМ
створює тимчасовий носій погодження у власній теці й прибирає його за
собою. Ці тести перевіряють арифметику й ворота на штучно повному
контексті. Вони не доводять готовності виробничого наскрізного шляху:
йому ще потрібні методика, джерельна крива та підключений оцінювач.

ЗНЯТО ХИБНУ ПЕРЕВІРКУ. Попередня редакція стверджувала, що майбутня база
незалежна, якщо її ЧИСЛО не дорівнює `Yobs` або `Y4`. Це закріплювало
помилку з двох боків: однакові числа самі по собі не є залежністю, а
різні нічого не доводять. Тепер перевіряється ПОХОДЖЕННЯ, і нижче є обидва
випадки — однакове число з придатним походженням ПРОХОДИТЬ, різне без
походження НЕ проходить.
"""
import datetime
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

from app.core.напрями import аналоги_сівби as АН
from app.core.напрями import гроші_сівби as ГС
from app.core.напрями import контраст_сівби as КС
from app.core.напрями import погода_сівби as ПОГ
from app.core.напрями import проєкція_сівби as ПРО
from app.core.напрями import профіль_сівби as ПРОФ
from перевірки import d2_legacy_fixture


def setUpModule():
    global _legacy_state
    _legacy_state = d2_legacy_fixture.install()


def tearDownModule():
    d2_legacy_fixture.restore(_legacy_state)

КУЛЬТУРА = "Пшениця озима"
ПРОФІЛЬ = {"profile_id": "D2-PROFILE-WHEAT-W", "version": "v0-card-only"}
ПОХОДЖЕННЯ_БАЗИ = "OWNER_APPROVED_CONDITIONAL_MEDIAN"
ВОРОТА_ЦІНИ = {"eligible": True, "price_uah_t": "8000",
               "as_of_date": "2026-09-20", "vat_status": "EX_VAT",
               "farm": "synthetic", "crop": КУЛЬТУРА}
ПЛОЩА = {"ha": 40, "source": "журнал операцій",
         "confirmed_by": "агроном господарства", "as_of": "2025-09-20"}
КОНТЕКСТ = {"farm_id": "SYNTH", "canonical_field_id": "SYNTH_F1",
            "crop": КУЛЬТУРА, "harvest_season": 2025,
            "sowing_event_id": "SYNTH|SYNTH_F1|Пшениця озима|2025"}
БАЗА_S = {"baseline_id": "B-SYNTH-1", "origin": "LOCAL_ELIGIBLE_POOL",
          "method": "declared pool rule fixed before the effect was read",
          "chosen_before_reading_the_effect": True}
ВІДГУК = {"q_actual": 0.96, "q_alternative": 1.00,
          "support_id": "SUPPORT-SYNTH-1", "both_arms_within_support": True}


def контраст(**зміни):
    основа = {
        "crop": КУЛЬТУРА, "pathway": "S", "profile": dict(ПРОФІЛЬ),
        "model_id": "MODEL-SYNTH-1",
        "contour": {"origin": "LOCAL", "evidence_class": "CONTROLLED_SYNTHETIC_CONTRAST"},
        "context": dict(КОНТЕКСТ), "baseline": dict(БАЗА_S),
        "response": dict(ВІДГУК),
        "observed": {"yield_t_ha": 6.0, "event_role": "TERMINAL_COMPLETED"},
    }
    основа.update(зміни)
    return основа


def політика(ід, вхід="2024-09-01"):
    return {"policy_id": ід, "rule": "declared sowing rule %s" % ід,
            "inputs": [{"name": "pre-decision weather", "as_of": вхід}]}


def база_f(значення=7.0, походження=ПОХОДЖЕННЯ_БАЗИ,
           виведена=("SOURCE_SEASONS",), по_роках=None):
    return {"base_id": "BF-SYNTH-1", "origin": походження,
            "method": "median of declared source seasons",
            "value_t_ha": значення, "derived_from": list(виведена),
            "as_of": "2024-09-01",
            "per_year": по_роках or {2022: значення, 2023: значення,
                                     2021: значення}}


def сценарій(рік, q0=0.92, q1=0.96, база=7.0, п0="PI0", п1="PI1"):
    return {"scenario_id": "Y%s" % рік, "weather_year": рік,
            "policy0_id": п0, "policy1_id": п1,
            "q_policy0": q0, "q_policy1": q1,
            "delta_y_t_ha": база * (q1 - q0)}


def майбутнє(**зміни):
    сценарії = [сценарій(2022), сценарій(2023), сценарій(2021)]
    основа = {
        "crop": КУЛЬТУРА, "pathway": "F", "profile": dict(ПРОФІЛЬ),
        "model_id": "MODEL-SYNTH-1",
        "contour": {"origin": "LOCAL", "evidence_class": "CONTROLLED_SYNTHETIC_CONTRAST"},
        "context": dict(КОНТЕКСТ), "decision_date": "2024-09-20",
        "policy0": політика("PI0"), "policy1": політика("PI1"),
        "future_base": база_f(), "scenarios": сценарії,
        "weights": {с["scenario_id"]: 1 / 3 for с in сценарії},
        "observed_yield_t_ha": 6.0, "y4_reference_t_ha": 6.2,
    }
    основа.update(зміни)
    return основа


class ПідписанийПрофіль:
    """Тимчасовий носій погодження Власника · лише на час тесту."""

    def __init__(self, записи, відпечаток=None):
        self.тека = tempfile.TemporaryDirectory()
        self.старий = ПРОФ.ФАЙЛ_ПОГОДЖЕННЯ
        шлях = Path(self.тека.name) / "approval.json"
        шлях.write_text(json.dumps({
            "schema": "fieldfactor.d2.sowing-profiles.owner-approval/v1",
            "date": "2026-10-17",
            "owner_statement": "СИНТЕТИЧНИЙ тестовий носій, не рішення",
            "parameters_sha256": (відпечаток if відпечаток is not None
                                  else ПРОФ.реєстр()["sha256"]),
            "approved_pathways": записи,
        }, ensure_ascii=False), encoding="utf-8")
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


def запис(шлях="S", культура=КУЛЬТУРА, профіль=None, походження=None):
    п = профіль or ПРОФІЛЬ
    з = {"crop": культура, "pathway": шлях,
         "profile_id": п["profile_id"], "profile_version": п["version"]}
    if шлях == "F":
        з["permitted_future_base_origins"] = list(
            походження or (ПОХОДЖЕННЯ_БАЗИ,))
    return з


class підписано:
    """Контекст-менеджер: підписати картку й носій на час перевірки."""

    def __init__(self, шляхи=("S",), записи=None, профіль=None):
        self.шляхи = шляхи
        self.записи = записи if записи is not None else [
            запис(ш, профіль=профіль) for ш in шляхи]
        self.носій = ПідписанийПрофіль(self.записи)

    def __enter__(self):
        self.картка = ПРОФ.картка(КУЛЬТУРА)
        self.було = {ш: self.картка.get("%s_scope" % ш.lower())
                     for ш in self.шляхи}
        for ш in self.шляхи:
            self.картка["%s_scope" % ш.lower()] = ПРОФ.ПІДПИСАНО[ш]
        self.носій.__enter__()
        return self

    def __exit__(self, *_):
        self.носій.__exit__(None, None, None)
        for ш, було in self.було.items():
            self.картка["%s_scope" % ш.lower()] = було
        return False


class РеєстрПрофілів(unittest.TestCase):
    def test_усі_вісім_культур_мають_картку(self):
        зв = ПРОФ.покриття()
        self.assertEqual(зв["crops_with_a_card"], 8)
        self.assertTrue(зв["all_eight_crops_stay_in_the_matrix"])
        self.assertEqual(зв["registry_status"], "REVIEW_ONLY")

    def test_жодного_дозволеного_шляху_без_погодження(self):
        зв = ПРОФ.покриття()
        self.assertEqual(зв["crops_with_any_allowed_pathway"], 0)
        self.assertFalse(зв["owner_approval_carrier_present"])
        for культура in ПРОФ.культури():
            for шлях in ПРОФ.ШЛЯХИ:
                with self.subTest(культура=культура, шлях=шлях):
                    self.assertFalse(ПРОФ.дозвіл(культура, шлях)["allowed"])

    def test_кожна_картка_має_блокер_і_джерела(self):
        for р in ПРОФ.покриття()["profiles"]:
            with self.subTest(культура=р["crop"]):
                self.assertTrue(р["blocked_reason"])
                self.assertTrue(р["sources"])

    def test_реєстр_не_містить_коефіцієнтів(self):
        for картка in ПРОФ.реєстр()["registry"]["profiles"]:
            self.assertNotIn("numeric_j", картка)
            self.assertNotIn("numeric_s", картка)
            self.assertNotIn("numeric_f", картка)

    def test_числа_недосяжні_доки_ворота_закриті(self):
        числа, стан = ПРОФ.числа(КУЛЬТУРА, "S")
        self.assertIsNone(числа)
        self.assertFalse(стан["allowed"])

    def test_невідома_культура_й_невідомий_шлях(self):
        self.assertEqual(ПРОФ.дозвіл("Квіти", "J")["state"], ПРОФ.НЕМА_КАРТКИ)
        self.assertEqual(ПРОФ.дозвіл(КУЛЬТУРА, "X")["state"],
                         ПРОФ.НЕВІДОМИЙ_ШЛЯХ)

    def test_носій_з_чужим_відпечатком_не_відкриває(self):
        картка = ПРОФ.картка(КУЛЬТУРА)
        картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        try:
            with ПідписанийПрофіль([запис("S")], відпечаток="0" * 64):
                self.assertEqual(ПРОФ.дозвіл(КУЛЬТУРА, "S")["state"],
                                 ПРОФ.НОСІЙ_ІНШІ_БАЙТИ)
        finally:
            картка["s_scope"] = "NOT_APPROVED"

    def test_носій_що_не_називає_культуру_не_відкриває(self):
        картка = ПРОФ.картка(КУЛЬТУРА)
        картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        try:
            with ПідписанийПрофіль([]):
                self.assertEqual(ПРОФ.дозвіл(КУЛЬТУРА, "S")["state"],
                                 ПРОФ.НОСІЙ_НЕ_НАЗИВАЄ)
        finally:
            картка["s_scope"] = "NOT_APPROVED"

    def test_відсутній_носій_при_підписаній_картці(self):
        картка = ПРОФ.картка(КУЛЬТУРА)
        картка["s_scope"] = ПРОФ.ПІДПИСАНО["S"]
        try:
            self.assertEqual(ПРОФ.дозвіл(КУЛЬТУРА, "S")["state"],
                             ПРОФ.НЕМА_НОСІЯ)
        finally:
            картка["s_scope"] = "NOT_APPROVED"

    def test_повний_підпис_відкриває_рівно_названий_шлях(self):
        with підписано(("S",)):
            self.assertTrue(ПРОФ.дозвіл(КУЛЬТУРА, "S")["allowed"])
            self.assertFalse(ПРОФ.дозвіл(КУЛЬТУРА, "F")["allowed"])
            self.assertFalse(ПРОФ.дозвіл("Гречка", "S")["allowed"])

    def test_дозвіл_прив_язаний_до_версії_профілю(self):
        """Погодження однієї редакції не переноситься на іншу."""
        with підписано(("S",)):
            self.assertTrue(ПРОФ.дозвіл(КУЛЬТУРА, "S", ПРОФІЛЬ)["allowed"])
            чужа = dict(ПРОФІЛЬ, version="v9-not-approved")
            д = ПРОФ.дозвіл(КУЛЬТУРА, "S", чужа)
            self.assertFalse(д["allowed"])
            self.assertEqual(д["state"], ПРОФ.ПРОФІЛЬ_НЕ_ТОЙ)

    def test_носій_називає_іншу_редакцію(self):
        інший = {"profile_id": ПРОФІЛЬ["profile_id"], "version": "v9"}
        with підписано(("S",), записи=[запис("S", профіль=інший)]):
            д = ПРОФ.дозвіл(КУЛЬТУРА, "S", ПРОФІЛЬ)
            self.assertFalse(д["allowed"])
            self.assertEqual(д["state"], ПРОФ.НОСІЙ_ІНШИЙ_ПРОФІЛЬ)


class ПовнотаПогоди(unittest.TestCase):
    def ряд(self, роки=(2022, 2023, 2024), пропуск=None, дублі=0,
            невалідні=0, показник="temperature_2m_mean (°C)", порожні=False):
        дати, значення = [], []
        for рік in роки:
            for день in range(ПОГ._довжина_року(рік)):
                дата = datetime.date(рік, 1, 1) + datetime.timedelta(день)
                дати.append(дата.isoformat())
                значення.append(None if (пропуск == рік and день == 5)
                                else 10.0)
        дати.extend([дати[0]] * дублі)
        значення.extend([10.0] * дублі)
        дати.extend(["%d-02-30" % роки[0]] * невалідні)
        значення.extend([10.0] * невалідні)
        ряди = {} if порожні else {показник: значення}
        return {"дати": дати, "ряди": ряди}, (показник,)

    def test_дублі_не_роблять_рік_повним(self):
        ряд = {"дати": ["2023-01-01"] * 365,
               "ряди": {"t": [1.0] * 365}}
        п = ПОГ.покриття_ряду(ряд, потрібні_показники=("t",))
        self.assertEqual(п["complete_years"], [])
        self.assertEqual(п["duplicate_dates_ignored"], 364)

    def test_невалідні_дати_не_зараховуються(self):
        ряд, потрібні = self.ряд(роки=(2023,), невалідні=3)
        п = ПОГ.покриття_ряду(ряд, потрібні_показники=потрібні)
        self.assertEqual(п["invalid_dates_ignored"], 3)
        self.assertEqual(п["complete_years"], [2023])

    def test_порожній_набір_показників_не_є_готовністю(self):
        ряд, _ = self.ряд(роки=(2023,), порожні=True)
        п = ПОГ.покриття_ряду(ряд)
        self.assertEqual(п["calendar_complete_years"], [2023])
        self.assertEqual(п["complete_years"], [])
        self.assertFalse(п["required_indicators_declared"])
        self.assertTrue(п["an_empty_indicator_set_is_not_readiness"])

    def test_відсутній_потрібний_показник(self):
        ряд, _ = self.ряд(роки=(2023,), порожні=True)
        п = ПОГ.покриття_ряду(ряд, потрібні_показники=("t",))
        self.assertEqual(п["required_indicators_absent_from_the_series"],
                         ["t"])
        self.assertEqual(п["complete_years"], [])

    def test_непридатне_значення_не_є_присутнім(self):
        ряд, потрібні = self.ряд(роки=(2023,))
        ряд["ряди"][потрібні[0]][10] = "немає"
        п = ПОГ.покриття_ряду(ряд, потрібні_показники=потрібні)
        self.assertEqual(п["years"][2023]["unusable_values_by_indicator"]
                         [потрібні[0]], 1)
        self.assertTrue(п["years"][2023]["calendar_complete"])
        self.assertFalse(п["years"][2023]["required_indicators_complete"])
        self.assertEqual(п["complete_years"], [])

    def test_пропуск_не_читається_нулем(self):
        ряд, потрібні = self.ряд(пропуск=2023)
        п = ПОГ.покриття_ряду(ряд, потрібні_показники=потрібні)
        self.assertEqual(п["complete_years"], [2022, 2024])
        self.assertTrue(п["a_gap_is_never_read_as_a_zero"])

    def test_відсічка_знань_вилучає_рік_рішення(self):
        ряд, потрібні = self.ряд()
        пр = ПОГ.придатні_роки(ряд, "2024-09-20", потрібні)
        self.assertEqual(пр["years"], [2022, 2023])
        self.assertEqual(пр["years_excluded_by_the_cutoff"], [2024])

    def test_без_дати_рішення_відсічка_неможлива(self):
        ряд, потрібні = self.ряд()
        self.assertEqual(ПОГ.придатні_роки(ряд, None, потрібні)["state"],
                         ПОГ.БЕЗ_ДАТИ_РІШЕННЯ)

    def test_горизонти_це_перелік_а_не_вибір(self):
        г = ПОГ.горизонти([2016, 2017, 2018, 2019, 2020, 2021])
        self.assertEqual([к["length"] for к in г["candidate_horizons"]],
                         [3, 4, 5, 6])
        self.assertTrue(г["whole_years_only_no_synthetic_median_year"])
        self.assertTrue(г["a_horizon_is_never_chosen_by_the_largest_money"])

    def test_залежні_висновки_названо_відсутніми(self):
        ряд, потрібні = self.ряд()
        к = ПОГ.контекст(ряд, "2024-09-20", культура=КУЛЬТУРА,
                         потрібні_показники=потрібні)
        self.assertEqual(к["biological_season"]["state"],
                         ПОГ.СЕЗОН_БЕЗ_ПРОФІЛЮ)
        self.assertEqual(к["working_horizon"]["state"],
                         ПОГ.ВИБІР_БЕЗ_КРИТЕРІЮ)
        self.assertEqual(к["j_verdict"]["state"], ПОГ.J_БЕЗ_ПРОФІЛЮ)
        self.assertEqual(к["numeric_eligibility"], "NOT_EVALUATED")

    def test_немає_ряду(self):
        self.assertEqual(ПОГ.покриття_ряду({})["state"], ПОГ.БЕЗ_РЯДУ)

    def test_ряд_поля_через_оголошену_метеоточку(self):
        ряд, _ = self.ряд()
        ряди = {"WX-1": ряд}
        з = ПОГ.ряд_поля({"метеоточка_id": "WX-1",
                          "відстань_до_метеоточки_км": 5.1}, ряди, "P1")
        self.assertEqual(з["state"], "READ")
        self.assertIs(з["series"], ряд)
        self.assertEqual(з["distance_km"], 5.1)
        self.assertTrue(з["the_nearest_point_is_never_guessed"])

    def test_поле_без_метеоточки_не_бере_чужу(self):
        ряд, _ = self.ряд()
        з = ПОГ.ряд_поля({}, {"WX-1": ряд}, "P1")
        self.assertEqual(з["state"], ПОГ.БЕЗ_МЕТЕОТОЧКИ)
        self.assertIsNone(з["series"])

    def test_оголошена_точка_без_ряду(self):
        з = ПОГ.ряд_поля({"метеоточка_id": "WX-9"}, {}, "P1")
        self.assertEqual(з["state"], ПОГ.ТОЧКА_БЕЗ_РЯДУ)
        self.assertIsNone(з["series"])


class ПулАналогів(unittest.TestCase):
    def дані(self, рядки, журнал):
        шлях = Path(__file__).with_name("test_подія_сівби.py")
        spec = importlib.util.spec_from_file_location("_e1", шлях)
        модуль = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(модуль)
        поля = sorted({р["field_id"] for р in рядки})
        return модуль._дані(рядки, журнал, поля=tuple(поля))

    def рядок(self, поле, рік, культура=КУЛЬТУРА, урожай=60.0):
        return {"field_id": поле, "рік": рік, "культура": культура,
                "врожайність_ц_га": урожай,
                "дата_збирання": "%d-07-20" % рік}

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
        self.assertEqual({к["canonical_field_id"] for к in п["candidates"]},
                         {"B", "C"})
        for к in п["candidates"]:
            self.assertNotIn("recorded_yield_c_ha", к)
        self.assertIn(АН.САМА_ЦІЛЬ, [в["why"] for в in п["excluded"]])

    def test_та_сама_дата_нічого_не_перевіряє(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-20")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["candidates"], [])
        self.assertIn(АН.ТА_САМА_ДАТА, [в["why"] for в in п["excluded"]])

    def test_інша_культура_й_подія_без_дати_виключені(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025, культура="Соя"),
                 self.рядок("C", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        причини = {в["why"] for в in п["excluded"]}
        self.assertIn(АН.ІНША_КУЛЬТУРА, причини)
        self.assertIn(АН.БЕЗ_ДАТИ, причини)

    def test_те_саме_поле_іншого_сезону_придатне_але_позначене(self):
        рядки = [self.рядок("A", 2025), self.рядок("A", 2024)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("A", 2024, "2023-09-25")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertTrue(п["candidates"][0]["is_the_same_field_as_the_target"])
        self.assertEqual(п["balance"]["independent_fields"], 0)

    def test_плече_лише_в_межах_того_самого_сезону(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025),
                 self.рядок("C", 2024)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10"),
                  self.журнал("C", 2024, "2023-10-05")]
        б = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))["balance"]
        self.assertEqual(б["earlier_arm_within_the_same_season"], 1)
        self.assertEqual(б["later_arm_within_the_same_season"], 0)
        self.assertEqual(б["arm_not_established_for_other_seasons"], 1)
        self.assertFalse(б["both_arms_present"])

    def test_обидва_плеча_в_межах_одного_сезону(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025),
                 self.рядок("C", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10"),
                  self.журнал("C", 2025, "2024-10-05")]
        б = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))["balance"]
        self.assertTrue(б["both_arms_present"])
        self.assertTrue(б["both_arms_present_is_not_admissibility"])

    def test_доказовість_не_піднімається_і_гроші_заблоковані(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("A", 2025, "2024-09-20"),
                  self.журнал("B", 2025, "2024-09-10")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["evidence_class"], АН.АСОЦІАЦІЯ)
        self.assertFalse(п["s_local_pathway_gate"]["allowed"])
        self.assertTrue(п["no_composite_similarity_distance_was_computed"])

    def test_ціль_без_дати_не_дає_пулу(self):
        рядки = [self.рядок("A", 2025), self.рядок("B", 2025)]
        журнал = [self.журнал("B", 2025, "2024-09-10")]
        п = АН.пул("A", КУЛЬТУРА, 2025, self.дані(рядки, журнал))
        self.assertEqual(п["state"], АН.БЕЗ_ДАТИ_ЦІЛІ)


class ВхідніВорота(unittest.TestCase):
    def test_нульовий_і_відємний_урожай(self):
        for y in (0.0, -3.0):
            with self.subTest(y=y):
                self.assertEqual(
                    КС.ворота_відносного(y, 0.96, 1.0, опора=ВІДГУК)["state"],
                    КС.УРОЖАЙ_НЕ_ДОДАТНИЙ)

    def test_нечисла_не_проходять(self):
        for y in (None, True, float("nan"), float("inf"), "шість"):
            with self.subTest(y=y):
                self.assertEqual(
                    КС.ворота_відносного(y, 0.96, 1.0, опора=ВІДГУК)["state"],
                    КС.НЕ_ЧИСЛО)

    def test_нульова_реакція_не_стає_знаменником(self):
        self.assertEqual(
            КС.ворота_відносного(6.0, 0.0, 1.0, опора=ВІДГУК)["state"],
            КС.ВІДГУК_НЕ_ДОДАТНИЙ)

    def test_загибель_не_стає_знаменником(self):
        self.assertEqual(
            КС.ворота_відносного(6.0, 0.96, 1.0,
                                 роль_події="TERMINAL_DOCUMENTED_FAILURE",
                                 опора=ВІДГУК)["state"],
            КС.ЗАГИБЕЛЬ_НЕ_ЗНАМЕННИК)

    def test_без_оголошеної_опори_числа_не_проходять(self):
        self.assertEqual(КС.ворота_відносного(6.0, 0.96, 1.0)["state"],
                         КС.ПОЗА_ОПОРОЮ)
        поза = dict(ВІДГУК, both_arms_within_support=False)
        self.assertEqual(
            КС.ворота_відносного(6.0, 0.96, 1.0, опора=поза)["state"],
            КС.ПОЗА_ОПОРОЮ)

    def test_ансамбль_повнота_ід_і_ваги(self):
        повний = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                  {"scenario_id": "b", "delta_y_t_ha": 0.4}]
        неповний = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                    {"scenario_id": "b", "delta_y_t_ha": None}]
        self.assertEqual(КС.ворота_сценаріїв(неповний, {"a": .5, "b": .5})
                         ["state"], КС.НЕПОВНИЙ_АНСАМБЛЬ)
        self.assertEqual(КС.ворота_сценаріїв(повний, {"a": 1, "b": 1})
                         ["state"], КС.ВАГИ_НЕ_ОДИНИЦЯ)
        self.assertEqual(КС.ворота_сценаріїв(повний, {"a": -0.5, "b": 1.5})
                         ["state"], КС.ВАГА_ВІДЄМНА)
        self.assertEqual(КС.ворота_сценаріїв(
            [{"scenario_id": "", "delta_y_t_ha": 0.4}], {"": 1.0})["state"],
            КС.ПОРОЖНІЙ_ID)
        self.assertEqual(КС.ворота_сценаріїв(
            [{"scenario_id": None, "delta_y_t_ha": 0.4}], {None: 1.0})
            ["state"], КС.ПОРОЖНІЙ_ID)
        дубль = [{"scenario_id": "a", "delta_y_t_ha": 0.4},
                 {"scenario_id": "a", "delta_y_t_ha": 0.2}]
        self.assertEqual(КС.ворота_сценаріїв(дубль, {"a": 1.0})["state"],
                         КС.НЕУНІКАЛЬНІ_ID)
        self.assertEqual(КС.ворота_сценаріїв(
            [{"scenario_id": "a", "delta_y_t_ha": 0.4}], {"a": .5, "b": .5})
            ["state"], КС.ВАГИ_НЕ_ПОКРИВАЮТЬ)
        self.assertTrue(КС.ворота_сценаріїв(повний, {"a": .5, "b": .5})
                        ["passed"])
        # Порожній ансамбль має власний стан, а не хибне «сума не одиниця».
        self.assertEqual(КС.ворота_сценаріїв([], {})["state"],
                         КС.ПОРОЖНІЙ_АНСАМБЛЬ)
        # Числовий рядок лишається допустимим входом: так само чинний
        # грошовий сервіс приймає ціну рядком.
        self.assertTrue(КС.ворота_сценаріїв(
            [{"scenario_id": "a", "delta_y_t_ha": 0.4}], {"a": "1.0"})
            ["passed"])

    def test_значення_з_пробілів_у_контексті_є_відсутнім(self):
        з_пробілом = dict(КОНТЕКСТ, farm_id="   ")
        self.assertEqual(КС.ворота_контексту(з_пробілом)["state"],
                         КС.КОНТЕКСТ_НЕПОВНИЙ)
        self.assertIn("farm_id", КС.ворота_контексту(з_пробілом)["missing"])

    def test_незалежність_бази_за_походженням_не_за_числом(self):
        """Знята хибна перевірка: нерівність чисел нічого не доводила."""
        # Однакове число з придатним походженням ПРОХОДИТЬ, і збіг
        # лишається видимим спостереженням.
        р = КС.ворота_майбутньої_бази(база_f(значення=6.0),
                                      (ПОХОДЖЕННЯ_БАЗИ,), y_обс=6.0)
        self.assertTrue(р["passed"])
        self.assertEqual(р["value_coincides_with"], {"observed_yield": 6.0})
        self.assertTrue(р["equal_values_are_not_a_dependency"])
        # Інше число БЕЗ походження не проходить.
        без = КС.ворота_майбутньої_бази({"value_t_ha": 6.06},
                                        (ПОХОДЖЕННЯ_БАЗИ,), y_обс=6.0)
        self.assertFalse(без["passed"])
        self.assertEqual(без["state"], КС.БАЗА_БЕЗ_ПОХОДЖЕННЯ)
        self.assertTrue(без["different_values_are_not_a_proof_of_"
                            "independence"])

    def test_заборонене_виведення_бази(self):
        for джерело in ("OBSERVED_YIELD_OF_THIS_EVENT", "Y4_REFERENCE",
                        "THE_HISTORICAL_CONTRAST_ITSELF"):
            with self.subTest(джерело=джерело):
                р = КС.ворота_майбутньої_бази(
                    база_f(виведена=(джерело,)), (ПОХОДЖЕННЯ_БАЗИ,))
                self.assertEqual(р["state"],
                                 КС.БАЗА_ЗАБОРОНЕНЕ_ВИВЕДЕННЯ)

    def test_походження_бази_мусить_бути_дозволене(self):
        self.assertEqual(КС.ворота_майбутньої_бази(база_f(), ())["state"],
                         КС.БАЗА_ПОХОДЖЕННЯ_НЕ_ДОЗВОЛЕНЕ)
        self.assertEqual(КС.ворота_майбутньої_бази(база_f(), ("ІНШЕ",))
                         ["state"], КС.БАЗА_ПОХОДЖЕННЯ_НЕ_ДОЗВОЛЕНЕ)

    def test_готовність_політики_окремо_від_часу(self):
        self.assertEqual(КС.готовність_політики({})["state"],
                         КС.ПОЛІТИКА_НЕ_ОГОЛОШЕНА)
        self.assertEqual(КС.готовність_політики({"policy_id": "p"})["state"],
                         КС.ПОЛІТИКА_БЕЗ_ПРАВИЛА)
        self.assertEqual(КС.готовність_політики(
            {"policy_id": "p", "rule": "r"})["state"],
            КС.ПОЛІТИКА_БЕЗ_ВХОДІВ)
        готова = КС.готовність_політики(політика("p"))
        self.assertTrue(готова["passed"])
        self.assertTrue(готова["temporal_availability_is_checked_separately"])

    def test_витік_майбутньої_інформації(self):
        self.assertEqual(КС.ворота_політики(політика("p", "2024-10-05"),
                                            "2024-09-20")["state"],
                         КС.ВИТІК_МАЙБУТНЬОГО)
        self.assertEqual(КС.ворота_політики(політика("p", "невідомо"),
                                            "2024-09-20")["state"],
                         КС.ВИТІК_МАЙБУТНЬОГО)
        self.assertTrue(КС.ворота_політики(політика("p"), "2024-09-20")
                        ["passed"])

    def test_контекст_контур_і_база_s(self):
        self.assertEqual(ворота_стан(КС.ворота_контексту({})),
                         КС.КОНТЕКСТ_НЕПОВНИЙ)
        неповний = dict(КОНТЕКСТ)
        неповний.pop("sowing_event_id")
        self.assertEqual(ворота_стан(КС.ворота_контексту(неповний)),
                         КС.КОНТЕКСТ_НЕПОВНИЙ)
        self.assertEqual(ворота_стан(КС.ворота_контуру({})),
                         КС.КОНТУР_НЕ_ОГОЛОШЕНИЙ)
        self.assertEqual(ворота_стан(КС.ворота_контуру(
            {"origin": "СВОЄ", "evidence_class": "X"})),
            КС.КОНТУР_НЕ_ОГОЛОШЕНИЙ)
        self.assertEqual(ворота_стан(КС.ворота_бази_s({})),
                         КС.БАЗА_S_НЕ_ОГОЛОШЕНА)
        після = dict(БАЗА_S, chosen_before_reading_the_effect=False)
        self.assertEqual(ворота_стан(КС.ворота_бази_s(після)),
                         КС.БАЗА_S_ПІСЛЯ_ЗНАКА)


def ворота_стан(результат):
    return результат["state"]


class ЧисловийШляхS(unittest.TestCase):
    """Числовий шлях ЦІЛКОМ · на синтетичному підписаному профілі."""

    def test_профіль_стоїть_перед_математикою(self):
        р = КС.умовний_контраст(контраст())
        self.assertEqual(р["state"], КС.ПРОФІЛЬ_ЗАКРИТИЙ)
        self.assertIsNone(р["delta_y_t_ha"])

    def test_вектор_документа_03_через_чинну_математику(self):
        with підписано(("S",)):
            р = КС.умовний_контраст(контраст())
            self.assertTrue(р["profile_gate"]["allowed"])
            self.assertAlmostEqual(р["delta_y_t_ha"], -0.25, places=9)
            self.assertAlmostEqual(р["counterfactual_yield_t_ha"], 6.25,
                                   places=9)
            self.assertTrue(р["sign_is_actual_minus_reference"])
            self.assertEqual(р["pathway_eligibility"], "PROFILE_APPROVED")

    def test_результат_прив_язаний_до_редакції_профілю(self):
        with підписано(("S",)):
            чужий = КС.умовний_контраст(
                контраст(profile=dict(ПРОФІЛЬ, version="v9")))
            self.assertEqual(чужий["state"], КС.ПРОФІЛЬ_ЗАКРИТИЙ)
            self.assertEqual(чужий["profile_gate"]["state"],
                             ПРОФ.ПРОФІЛЬ_НЕ_ТОЙ)

    def test_дозволу_культури_недостатньо_без_прив_язок(self):
        """Погоджений S не робить допущеними довільні q без прив'язок."""
        with підписано(("S",)):
            for поле, стан in (
                ("context", КС.КОНТЕКСТ_НЕПОВНИЙ),
                ("contour", КС.КОНТУР_НЕ_ОГОЛОШЕНИЙ),
                ("baseline", КС.БАЗА_S_НЕ_ОГОЛОШЕНА),
            ):
                with self.subTest(поле=поле):
                    р = КС.умовний_контраст(контраст(**{поле: {}}))
                    self.assertEqual(р["state"], стан)
                    self.assertIsNone(р["delta_y_t_ha"])
            без_опори = КС.умовний_контраст(
                контраст(response={"q_actual": 0.96, "q_alternative": 1.0}))
            self.assertEqual(без_опори["state"], КС.ПОЗА_ОПОРОЮ)
            self.assertIsNone(без_опори["delta_y_t_ha"])

    def test_база_мусить_бути_зафіксована_до_знака(self):
        with підписано(("S",)):
            після = dict(БАЗА_S, chosen_before_reading_the_effect=False)
            р = КС.умовний_контраст(контраст(baseline=після))
            self.assertEqual(р["state"], КС.БАЗА_S_ПІСЛЯ_ЗНАКА)

    def test_зовнішній_історичний_плюс_не_публікується(self):
        """I3 · премія за потрапляння у вікно не дарується."""
        with підписано(("S",)):
            зовнішній = {"origin": "EXTERNAL",
                         "evidence_class": "TRANSFERRED"}
            плюс = контраст(
                contour=dict(зовнішній),
                response=dict(ВІДГУК, q_actual=1.0, q_alternative=0.96))
            р = КС.умовний_контраст(плюс)
            self.assertEqual(р["state"], КС.ЗОВНІШНІЙ_ПЛЮС)
            self.assertIsNone(р["delta_y_t_ha"])
            # Зовнішній МІНУС тим самим контуром проходить.
            мінус = контраст(contour=dict(зовнішній))
            self.assertAlmostEqual(КС.умовний_контраст(мінус)["delta_y_t_ha"],
                                   -0.25, places=9)

    def test_локальний_плюс_за_придатною_базою_проходить(self):
        with підписано(("S",)):
            р = КС.умовний_контраст(контраст(
                response=dict(ВІДГУК, q_actual=1.0, q_alternative=0.96)))
            self.assertAlmostEqual(р["delta_y_t_ha"], 0.24, places=9)

    def test_шлях_не_той(self):
        self.assertEqual(КС.умовний_контраст(контраст(pathway="F"))["state"],
                         КС.НЕ_ГРОШОВИЙ_ШЛЯХ)


class ЧисловийШляхF(unittest.TestCase):
    def test_профіль_стоїть_перед_математикою(self):
        р = КС.умовне_майбутнє(майбутнє())
        self.assertEqual(р["state"], КС.ПРОФІЛЬ_ЗАКРИТИЙ)
        self.assertTrue(р["f_is_never_minus_s"])

    def test_повний_шлях_на_підписаному_профілі(self):
        with підписано(("F",)):
            р = КС.умовне_майбутнє(майбутнє())
            self.assertTrue(р["profile_gate"]["allowed"])
            # 7,0 × (0,96 − 0,92) = 0,28 на кожен рік, ваги по 1/3.
            self.assertAlmostEqual(р["delta_y_t_ha"], 0.28, places=9)
            self.assertTrue(р["a_negative_f_stays_negative"])

    def test_порожні_політики_не_проходять(self):
        with підписано(("F",)):
            for поле, стан in (("policy0", КС.ПОЛІТИКА_НЕ_ОГОЛОШЕНА),
                               ("policy1", КС.ПОЛІТИКА_НЕ_ОГОЛОШЕНА)):
                with self.subTest(поле=поле):
                    р = КС.умовне_майбутнє(майбутнє(**{поле: {}}))
                    self.assertEqual(р["state"], стан)

    def test_політика_сама_з_собою_не_є_контрастом(self):
        with підписано(("F",)):
            р = КС.умовне_майбутнє(майбутнє(policy1=політика("PI0")))
            self.assertEqual(р["state"], КС.ПОЛІТИКИ_ОДНАКОВІ)

    def test_витік_закриває_f(self):
        with підписано(("F",)):
            р = КС.умовне_майбутнє(
                майбутнє(policy1=політика("PI1", "2024-10-05")))
            self.assertEqual(р["state"], КС.ВИТІК_МАЙБУТНЬОГО)

    def test_сценарії_прив_язані_до_названих_політик(self):
        with підписано(("F",)):
            ансамбль = майбутнє()["scenarios"]
            чужі = [dict(с, policy1_id="ІНША") for с in ансамбль]
            р = КС.умовне_майбутнє(майбутнє(scenarios=чужі))
            self.assertEqual(р["state"], КС.СЦЕНАРІЙ_НЕ_ВІД_ПОЛІТИК)

    def test_результат_сценарію_мусить_походити_від_бази(self):
        with підписано(("F",)):
            підроблені = [dict(с, delta_y_t_ha=1.5)
                          for с in майбутнє()["scenarios"]]
            р = КС.умовне_майбутнє(майбутнє(scenarios=підроблені))
            self.assertEqual(р["state"], КС.СЦЕНАРІЙ_НЕ_ЗБІГАЄТЬСЯ)
            self.assertIn("recomputed", р["binding_gate"])

    def test_база_без_року_сценарію(self):
        with підписано(("F",)):
            # База оголосила значення по роках, але 2023 і 2024 у ній
            # немає: загальне значення пропущеного року не заміняє.
            б = база_f()
            б["per_year"] = {2022: 7.0}
            р = КС.умовне_майбутнє(майбутнє(future_base=б))
            self.assertEqual(р["state"], КС.БАЗА_БЕЗ_РОКУ)
            self.assertTrue(р["binding_gate"]
                            ["base_declares_per_year_values"])

    def test_погодний_рік_двічі(self):
        with підписано(("F",)):
            двічі = [сценарій(2022), dict(сценарій(2022),
                                          scenario_id="Y2022b")]
            р = КС.умовне_майбутнє(майбутнє(
                scenarios=двічі,
                weights={"Y2022": 0.5, "Y2022b": 0.5}))
            self.assertEqual(р["state"], КС.РОКИ_НЕ_УНІКАЛЬНІ)

    def test_відємний_f_лишається_відємним(self):
        with підписано(("F",)):
            гірше = [сценарій(р, q0=0.96, q1=0.92) for р in (2022, 2023, 2021)]
            р = КС.умовне_майбутнє(майбутнє(
                scenarios=гірше,
                weights={с["scenario_id"]: 1 / 3 for с in гірше}))
            self.assertAlmostEqual(р["delta_y_t_ha"], -0.28, places=9)


class ГрошовийАдаптер(unittest.TestCase):
    def test_тільки_s_і_f(self):
        for шлях in ("J", "X", None):
            with self.subTest(шлях=шлях):
                р = ГС.оцінити(КУЛЬТУРА, шлях, -0.25, ВОРОТА_ЦІНИ)
                self.assertEqual(р["state"], ГС.НЕ_ГРОШОВИЙ_ШЛЯХ)

    def test_ціна_мусить_бути_тієї_самої_культури(self):
        р = ГС.оцінити(КУЛЬТУРА, "S", -0.25, dict(ВОРОТА_ЦІНИ, crop="Соя"))
        self.assertEqual(р["state"], ГС.ЦІНА_ІНШОЇ_КУЛЬТУРИ)

    def test_профіль_стоїть_перед_грошима(self):
        р = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ)
        self.assertEqual(р["state"], ГС.ПРОФІЛЬ_ЗАКРИТИЙ)
        self.assertTrue(р["the_physical_quantity_is_not_invented_either"])

    def test_площа_події_мусить_бути_простежуваною(self):
        self.assertEqual(ГС.площа_події(40)["state"],
                         ГС.ПЛОЩА_БЕЗ_ПРОВЕНАНСУ)
        self.assertEqual(ГС.площа_події({"ha": 40})["state"],
                         ГС.ПЛОЩА_БЕЗ_ПРОВЕНАНСУ)
        self.assertEqual(ГС.площа_події({"ha": 0, "source": "x",
                                         "confirmed_by": "y",
                                         "as_of": "z"})["state"],
                         ГС.ПЛОЩА_НЕ_ЗАПИСАНА)
        self.assertTrue(ГС.площа_події(ПЛОЩА)["passed"])
        self.assertTrue(ГС.площа_події(ПЛОЩА)
                        ["a_positive_number_alone_is_not_a_confirmed_event_"
                         "area"])

    def test_гроші_після_погодження(self):
        with підписано(("S",)):
            г = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ,
                           площа_події_га=ПЛОЩА, профіль=ПРОФІЛЬ)
            self.assertEqual(г["state"], ГС.ОЦІНЕНО)
            self.assertEqual(г["signed_uah_per_ha"], "-2000.00")
            self.assertEqual(г["signed_uah_for_the_event"], -80000.0)
            self.assertEqual(г["event_area_provenance"]["source"],
                             "журнал операцій")

    def test_без_провенансу_площі_суми_по_полю_немає(self):
        with підписано(("S",)):
            г = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ,
                           площа_події_га=40, профіль=ПРОФІЛЬ)
            self.assertEqual(г["signed_uah_per_ha"], "-2000.00")
            self.assertIsNone(г["signed_uah_for_the_event"])
            self.assertEqual(г["event_sum_state"], ГС.ПЛОЩА_БЕЗ_ПРОВЕНАНСУ)

    def test_інваріанти_й_ціна_не_змінює_фізики(self):
        with підписано(("S",)):
            дешевше = ГС.оцінити(КУЛЬТУРА, "S", -0.25, ВОРОТА_ЦІНИ,
                                 профіль=ПРОФІЛЬ)
            дорожче = ГС.оцінити(КУЛЬТУРА, "S", -0.25,
                                 dict(ВОРОТА_ЦІНИ, price_uah_t="9000"),
                                 профіль=ПРОФІЛЬ)
            self.assertEqual(дешевше["delta_y_t_ha"], дорожче["delta_y_t_ha"])
            self.assertEqual(дорожче["signed_uah_per_ha"], "-2250.00")
            for ключ in ("is_a_canonical_ledger_booking",
                         "is_capped_to_the_y4_gap", "summable_with_d1",
                         "summable_between_s_and_f",
                         "summable_between_local_and_external",
                         "is_net_profit_or_margin_or_roi"):
                self.assertFalse(дешевше[ключ], ключ)

    def test_без_фізики_грошей_немає_і_нуля_теж(self):
        with підписано(("S",)):
            г = ГС.оцінити(КУЛЬТУРА, "S", None, ВОРОТА_ЦІНИ, профіль=ПРОФІЛЬ)
            self.assertEqual(г["state"], ГС.БЕЗ_ФІЗИКИ)
            self.assertTrue(г["unknown_was_not_replaced_by_zero"])


class СерверннаПроєкція(unittest.TestCase):
    """E7 · серверна частина: перелік дозволеного й приватність."""

    def внутрішня(self, **зміни):
        основа = {
            "context": dict(КОНТЕКСТ, crop_form="WINTER", sowing_year=2024,
                            input_snapshot="еталон-synthetic",
                            method_version="v", assessment_id="a",
                            внутрішній_ключ="не має виходити"),
            "date": {"factual_single_day": "2024-09-20",
                     "factual_sowing_date_is_available": True,
                     "date_provenance_class": "RECORDED_IN_SOURCE_TABLE",
                     "exact_comparator_dates": ["2024-09-01"]},
            # `why_not_established` ТЕПЕР список кодів, не вільний
            # текст: вільний рядок на цій адресі саме й виносив
            # внутрішнє формулювання клієнтові.
            "J": {"class": "UNKNOWN", "penalty_flag": "UNKNOWN",
                  "why_not_established": ["PROFILE_PATHWAY_NOT_APPROVED"],
                  "candidate_windows": [[1, 2]]},
            "cells": {"S_local": {"state": "NOT_EVALUATED",
                                  "reason": "PROFILE_NOT_APPROVED"}},
            "price": {"price_as_of": "2026-09-20", "currency": "UAH"},
            "planning_private": {"machine_signals": [1, 2, 3]},
        }
        основа.update(зміни)
        return основа

    def test_перелік_дозволеного_не_пускає_нічого_зайвого(self):
        п = ПРО.проєкція(self.внутрішня())
        текст = json.dumps(п, ensure_ascii=False)
        for імʼя in ПРО.СЛУЖБОВІ:
            with self.subTest(імʼя=імʼя):
                self.assertNotIn(імʼя, текст)
        self.assertNotIn("внутрішній_ключ", текст)
        self.assertTrue(п["allowlist_is_declared_not_derived"])

    def test_чотири_клітини_окремі_й_не_сумуються(self):
        п = ПРО.проєкція(self.внутрішня())
        self.assertEqual(sorted(п["cells"]), sorted(ПРО.КЛІТИНКИ))
        self.assertTrue(п["cells_are_never_summed"])
        self.assertTrue(п["the_four_cells_are_separate_readings_not_four_"
                          "incomes"])

    def test_порожня_клітина_це_названа_відсутність_а_не_нуль(self):
        п = ПРО.проєкція(self.внутрішня())
        for імʼя, клітина in п["cells"].items():
            with self.subTest(клітина=імʼя):
                self.assertTrue(клітина["value_is_absent_not_zero"])
                self.assertTrue(клітина["state"])

    def test_урожайний_сезон_названий(self):
        self.assertTrue(ПРО.проєкція(self.внутрішня())
                        ["harvest_season_is_always_named"])
        без = ПРО.проєкція(self.внутрішня(context={}))
        self.assertFalse(без["harvest_season_is_always_named"])

    def test_приватність_ловить_підкинуте_службове_поле(self):
        п = ПРО.проєкція(self.внутрішня())
        self.assertTrue(ПРО.перевірити_приватність(п)["passed"])
        брудна = dict(п, J=dict(п["J"], optimal_window=[1, 2]))
        пр = ПРО.перевірити_приватність(брудна)
        self.assertFalse(пр["passed"])
        self.assertEqual(пр["server_only_fields_found"],
                         ["d2.J.optimal_window"])
        self.assertTrue(пр["hiding_a_field_with_css_is_not_a_privacy_"
                           "measure"])

    def test_вільний_текст_на_дозволеній_адресі_не_проходить(self):
        """Дозволене імʼя не дозволяє довільного значення."""
        п = ПРО.проєкція(self.внутрішня(J={
            "class": "UNKNOWN", "why_not_established": "профіль не погоджено",
            "explanation": "Рекомендована дата сівби: 2026-04-20"}))
        self.assertNotIn("why_not_established", п["J"])
        self.assertNotIn("2026-04-20", json.dumps(п, ensure_ascii=False))
        self.assertTrue(п["J"]["explanation_is_composed_from_codes_not_"
                               "copied"])

    def test_приватність_дивиться_лише_на_піддерево_d2(self):
        """Джерельні вікна D1 випущені до D2 і не є знахідкою тут."""
        пр = ПРО.перевірити_приватність(ПРО.проєкція(self.внутрішня()))
        self.assertTrue(пр["scope_is_the_d2_subtree_not_the_whole_screen_"
                           "payload"])
        self.assertEqual(пр["scope"], "d2")


class Специфікації(unittest.TestCase):
    def test_кожен_модуль_називає_свої_межі(self):
        for модуль in (ПРОФ, ПОГ, АН, КС, ГС, ПРО):
            with self.subTest(модуль=модуль.__name__):
                self.assertTrue(модуль.специфікація()["module_version"])
        self.assertTrue(КС.специфікація()
                        ["independence_is_judged_by_provenance_not_by_value"])
        self.assertTrue(ГС.специфікація()["role"].startswith("адаптер"))


if __name__ == "__main__":
    unittest.main()
