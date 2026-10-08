# -*- coding: utf-8 -*-
"""Сторожі девʼяти напрямів екрана 03 · знак, доказ, межі.

Кожен тест стереже одну продуктову межу: знак відхилення не губиться,
сприятлива практика не стає втратою, напрям без числа все одно щось каже, і
жоден напрям не вигадує тонн.
"""
import inspect
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import evidence_runtime as E  # noqa: E402
from app.core.напрями import (ВІДПОВІДІ, ЗЕРНО_ПОЛЯ, КЛЮЧІ, НАЗВИ,
                              НАПРЯМИ_ОЦІНКИ, НЕ_ОЦІНЕНО, НЕЙТРАЛЬНО,
                              НЕВІДОМО, ОБМЕЖУЄ, ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО,
                              СПРИЯТЛИВО, СТАНИ_ОЦІНЮВАННЯ,
                              специфікація)  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import екран_03 as Е3  # noqa: E402
from app.core.напрями import оцінювачі as ОЦ  # noqa: E402

ПОЛЕ = "SYN-F01"
КУЛЬТУРА = "Пшениця озима"
СЕЗОН = 2023


# ── СИНТЕТИЧНИЙ СТЕНД ─────────────────────────────────────────────────────

class Контекст:
    """Рівно стільки контексту, скільки читають девʼять напрямів."""

    def __init__(self, ознаки=None, сезони=None, погода=None, рядки=None):
        self.поля = {ПОЛЕ: object()}
        self.ознаки_полів = {ПОЛЕ: ознаки if ознаки is not None else {
            "soil_source": "laboratory", "pH_KCl": 6.2, "P_Bray_норм": 30.0,
            "K": 200.0, "Mg": 200.0, "S": 20.0, "орг_речовина": 2.4,
            "ЄКО": 20.0, "пісок": 30.0, "мул": 45.0, "глина": 25.0,
            "USDA_texture": "loam", "схил_град": 1.2, "bulk_density": None,
            "state_as_of_year": 2026, "state_measured_at": "2026-09-02",
            "ph_method": "lab", "ph_depth": "NOT_DECLARED", "soil_zones": 3,
            "terrain_source": "derived"}}
        self.ознаки_сезонів = сезони if сезони is not None else {
            (ПОЛЕ, СЕЗОН): {
                "crop": КУЛЬТУРА,
                "predecessors": ["Соя", "Кукурудза на зерно", "Горох"],
                "same_crop_as_predecessor": False,
                "N_кг_га": 120.0, "P2O5_кг_га": 40.0, "K2O_кг_га": 30.0,
                "обробіток": ("Дискування",), "день_сівби": 263,
                "management_source": "operation journal"}}
        self.погода = погода if погода is not None else {
            (ПОЛЕ, КУЛЬТУРА, СЕЗОН): {
                "дата_посіву": "2022-09-20", "дата_збирання": "2023-07-20",
                "джерело_вікна": "факт", "метеоточка_id": "P1"}}
        self._рядки = рядки if рядки is not None else [
            {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
             "yield_c_ha": 45.0},
            {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2021,
             "yield_c_ha": 40.0}]

    def сезони_поля(self, поле):
        return [р for р in self._рядки if р["field"] == поле]

    def цілі(self, культура=None):
        return [р for р in self._рядки
                if культура is None or р["crop"] == культура]


def оцінка_p1(код, cause_id, стан, показники=None, відмова=None,
              клас="UNKNOWN_EFFECT"):
    return {"legacy_code": код, "cause_id": cause_id,
            "effect_claim_id": "SYN::%s" % код,
            "state_assessment": стан, "effect_state": клас,
            "observed_indicators": показники or {},
            "detection_thresholds": [], "causal_path": [cause_id],
            "effect_refusal_reason": відмова, "not_eligible_reason": None,
            "season": СЕЗОН, "crop": КУЛЬТУРА}


ЕТАЛОН = {
    "actual_t_ha": 4.5, "reference_t_ha": 6.0,
    "physical_shortfall_central_t_ha": 1.5,
    "reference_status": "REFERENCE_ESTABLISHED",
    "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
    "support_confidence": "MEDIUM",
    "reference_method_version": "local-peer-frontier/1.4.0-r6",
    "reference_profile_id": "SYN::profile",
    "reference_money_eligible": True, "shortfall_money_ready": True,
}


def дані(**зміни):
    контекст = зміни.pop("контекст", None) or Контекст(
        ознаки=зміни.pop("ознаки", None), сезони=зміни.pop("сезони", None))
    p1 = зміни.pop("p1", {})
    return НД.Дані(
        контекст=контекст,
        еталон_рядки={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): dict(
            ЕТАЛОН, **зміни.pop("еталон", {}))},
        p1={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): p1},
        p2={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): зміни.pop("p2", None)},
        журнал={(ПОЛЕ, СЕЗОН): зміни.pop("журнал", {
            "гібрид": "Богдана", "норма_висіву": 4.2,
            "дата_посіву": "2022-09-20", "джерело_дати_посіву": "факт",
            "N_кг_га": 120.0, "P2O5_кг_га": 40.0, "K2O_кг_га": 30.0,
            "обробіток_1": "Дискування"})},
        журнал_колонки=зміни.pop("колонки", (
            "field_id", "рік", "культура", "гібрид", "дата_посіву",
            "норма_висіву", "обробіток_1", "N_кг_га")),
        зони_полів={ПОЛЕ: зміни.pop("зони", [])},
        реєстр={ПОЛЕ: {"field_id": ПОЛЕ, "площа_га": 50.0, "має_контур": "так",
                       "має_аналіз": "так", "має_операції": "так",
                       "масив": "A", "підрозділ": "U", "метеоточка_id": "P1"}},
        хімія={ПОЛЕ: зміни.pop("хімія", {"H_percent": 8.0, "pH_H2O": 6.5,
                                         "pH_буф": 6.6, "bulk_density": None})},
        глибокі=(ПОЛЕ,), знімок="SYN")


ЦІЛЬ = {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
        "yield_c_ha": 45.0}


# ── A · ЗНАКОВЕ ВІДХИЛЕННЯ ────────────────────────────────────────────────

class ЗнаковеВідхилення(unittest.TestCase):

    def test_відʼємне_нульове_й_додатне_живуть_окремо(self):
        мінус = Е3.знакове_відхилення({"actual_t_ha": 4.5,
                                       "reference_t_ha": 6.0})
        нуль = Е3.знакове_відхилення({"actual_t_ha": 6.0,
                                      "reference_t_ha": 6.0})
        плюс = Е3.знакове_відхилення({"actual_t_ha": 7.2,
                                      "reference_t_ha": 6.0})
        self.assertEqual(мінус["state"], Е3.ВІДХИЛЕННЯ_МІНУС)
        self.assertEqual(мінус["signed_deviation_t_ha"], -1.5)
        self.assertEqual(мінус["shortfall_t_ha"], 1.5)
        self.assertEqual(мінус["outperformance_t_ha"], 0.0)
        self.assertEqual(нуль["state"], Е3.ВІДХИЛЕННЯ_НУЛЬ)
        self.assertEqual(нуль["signed_deviation_t_ha"], 0.0)
        self.assertEqual(нуль["shortfall_t_ha"], 0.0)
        self.assertEqual(нуль["outperformance_t_ha"], 0.0)
        self.assertEqual(плюс["state"], Е3.ВІДХИЛЕННЯ_ПЛЮС)
        self.assertEqual(плюс["signed_deviation_t_ha"], 1.2)
        self.assertEqual(плюс["shortfall_t_ha"], 0.0)
        self.assertEqual(плюс["outperformance_t_ha"], 1.2)
        # Плюс НЕ стає відʼємною грошовою втратою.
        for з in (мінус, нуль, плюс):
            self.assertFalse(з["positive_deviation_is_a_negative_money_loss"])
            self.assertGreaterEqual(з["shortfall_t_ha"], 0)
            self.assertGreaterEqual(з["outperformance_t_ha"], 0)

    def test_відсутній_еталон_не_стає_нулем(self):
        без_еталона = Е3.знакове_відхилення({"actual_t_ha": 4.5})
        без_факту = Е3.знакове_відхилення({"reference_t_ha": 6.0})
        for з in (без_еталона, без_факту):
            self.assertEqual(з["state"], Е3.ВІДХИЛЕННЯ_НЕМАЄ)
            self.assertIsNone(з["signed_deviation_t_ha"])
            self.assertIsNone(з["shortfall_t_ha"])
            self.assertIsNone(з["outperformance_t_ha"])
            self.assertFalse(з["absent_reference_became_zero"])
            self.assertTrue(з["why_not_established"])

    def test_знак_звіряється_зі_збереженим_недобором(self):
        з = Е3.знакове_відхилення(dict(ЕТАЛОН))
        self.assertTrue(з["agrees_with_stored_shortfall"])
        розбіжність = Е3.знакове_відхилення(
            dict(ЕТАЛОН, physical_shortfall_central_t_ha=9.9))
        self.assertFalse(розбіжність["agrees_with_stored_shortfall"])

    def test_статус_і_довіра_еталона_не_губляться(self):
        з = Е3.знакове_відхилення(dict(ЕТАЛОН,
                                       reference_status="REFERENCE_DIAGNOSTIC_ONLY"))
        self.assertEqual(з["reference_status"], "REFERENCE_DIAGNOSTIC_ONLY")
        self.assertEqual(з["reference_confidence"], "MEDIUM")
        self.assertEqual(з["reference_basis"], "EMPIRICAL_LOCAL_PEER_FRONTIER")
        self.assertTrue(з["reference_method_version"])


# ── B · ПОКРИТТЯ ДЕВʼЯТИ НАПРЯМІВ ─────────────────────────────────────────

class ДевʼятьНапрямів(unittest.TestCase):

    def test_усі_девʼять_ключів_існують_і_в_тому_порядку(self):
        self.assertEqual(list(КЛЮЧІ), [
            "hybrid", "sowing", "nutrition", "rotation", "protection",
            "tillage", "liming", "water", "precision"])
        self.assertEqual(len(ОЦ.ОЦІНЮВАЧІ), 9)
        for ключ in КЛЮЧІ:
            self.assertIn(ключ, ОЦ.ОЦІНЮВАЧІ, ключ)
            self.assertTrue(НАЗВИ.get(ключ), ключ)
        self.assertEqual(специфікація()["direction_keys"], list(КЛЮЧІ))

    def test_кожен_оцінювач_своя_функція_не_клон(self):
        функції = [ОЦ.ОЦІНЮВАЧІ[к] for к in КЛЮЧІ]
        self.assertEqual(len(set(id(ф) for ф in функції)), 9)
        входи = ОЦ.специфікація_оцінювачів()["inputs_by_direction"]
        # Входи напрямів РІЗНІ: однакові списки означали б клон.
        набори = [tuple(входи[к]) for к in КЛЮЧІ]
        self.assertEqual(len(set(набори)), 9)

    def test_кожен_напрям_повертає_заповнений_результат(self):
        д = дані(p1={
            "П1": оцінка_p1("П1", "cause.cold_emergence_delay", "STATE_ABSENT"),
            "П2": оцінка_p1("П2", "cause.seedbed_moisture_limitation",
                            "STATE_ABSENT"),
            "Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                            "STATE_ABSENT"),
            "Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                            "STATE_PRESENT", відмова="AUTHORITY_PROVISIONAL"),
            "Т3": оцінка_p1("Т3", "cause.rotation_biological_pressure",
                            "STATE_ABSENT"),
            "Т4": оцінка_p1("Т4", "cause.rotation_biological_pressure",
                            "STATE_ABSENT"),
            "Т7": оцінка_p1("Т7",
                            "cause.inversion_tillage_structure_degradation",
                            "STATE_ABSENT")})
        оцінки = ОЦ.оцінити_ціль(ЦІЛЬ, д)
        self.assertEqual(len(оцінки), 9)
        for о in оцінки:
            с = о.як_словник()
            self.assertIn(с["evaluation_state"], СТАНИ_ОЦІНЮВАННЯ, о.key)
            self.assertIn(с["assessment_direction"], НАПРЯМИ_ОЦІНКИ, о.key)
            self.assertIn(с["conditional_response"], ВІДПОВІДІ, о.key)
            # Спостереження ЗАВЖДИ: напрям мусить сказати, що він побачив.
            self.assertTrue(с["observations"], о.key)
            # Жодне «не порахували» без причини.
            if с["evaluation_state"] == НЕ_ОЦІНЕНО:
                self.assertTrue(с["missing_inputs"] or
                                с["missing_model_reasons"], о.key)
            # Кандидати дій є в кожного напряму.
            self.assertTrue(с["possible_actions"], о.key)
            for дія in с["possible_actions"]:
                self.assertTrue(дія["action_id"].startswith("action."), о.key)
                self.assertFalse(дія["is_a_confirmed_recommendation"], о.key)
            self.assertFalse(с["money_present"], о.key)

    def test_якісна_знахідка_не_зникає_без_числа(self):
        д = дані(p1={"Т3": оцінка_p1(
            "Т3", "cause.rotation_biological_pressure", "STATE_PRESENT",
            {"indicator.consecutive_crop_years": 2},
            відмова="LOCKED_CROSSWALK_HAS_NO_CANONICAL_EXPOSURE")})
        о = ОЦ.ротація(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["assessment_direction"], ОБМЕЖУЄ)
        self.assertTrue(о["negative_evidence"])
        self.assertFalse(о["effect_estimates"])
        self.assertTrue(о["missing_model_reasons"])
        self.assertTrue(о["possible_actions"])
        self.assertIn(о["evaluation_state"], (ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО))


# ── C · СПРИЯТЛИВІ ПРАКТИКИ ───────────────────────────────────────────────

class СприятливіПрактики(unittest.TestCase):

    def test_сприятлива_сівба_не_стає_втратою(self):
        д = дані(p1={
            "П1": оцінка_p1("П1", "cause.cold_emergence_delay",
                            "STATE_ABSENT"),
            "П2": оцінка_p1("П2", "cause.seedbed_moisture_limitation",
                            "STATE_ABSENT")})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertTrue(о["positive_evidence"])
        self.assertFalse(о["negative_evidence"])
        self.assertFalse(о["effect_estimates"])
        self.assertFalse(о["favorable_practice_counted_as_loss"])
        self.assertEqual(о["conditional_response"], "MAINTAIN_CURRENT_PRACTICE")
        # Жодного додатного t/ha за добру практику.
        self.assertFalse(о["strict_historical_attributions"])

    def test_сприятлива_ротація_це_результат_а_не_порожня_картка(self):
        д = дані(p1={
            "Т3": оцінка_p1("Т3", "cause.rotation_biological_pressure",
                            "STATE_ABSENT"),
            "Т4": оцінка_p1("Т4", "cause.rotation_biological_pressure",
                            "STATE_ABSENT")})
        о = ОЦ.ротація(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertTrue(any("favorable result" in str(п)
                            for п in о["positive_evidence"]))
        self.assertEqual(о["conditional_response"], "MAINTAIN_CURRENT_PRACTICE")

    def test_позитивне_відхилення_не_вимагає_позитивної_причинності(self):
        д = дані(еталон={"actual_t_ha": 7.2, "reference_t_ha": 6.0,
                         "physical_shortfall_central_t_ha": 0.0})
        с = Е3.сезон_поля(ЦІЛЬ, д)
        self.assertEqual(с["signed_yield"]["state"], Е3.ВІДХИЛЕННЯ_ПЛЮС)
        self.assertEqual(с["signed_yield"]["outperformance_t_ha"], 1.2)
        # Жоден напрям не приписує собі додатного ефекту.
        for н in с["directions"]:
            for е in н["effect_estimates"]:
                self.assertNotIn("positive_contribution_t_ha", е)
            self.assertFalse(н["numeric_effect_invented_for_a_qualitative_state"])


# ── D · ІСТОРИЧНА АТРИБУЦІЯ ЗБЕРЕЖЕНА ─────────────────────────────────────

class ІсторичнаАтрибуція(unittest.TestCase):

    def test_суворий_і_діагностичний_шари_не_змішуються(self):
        p2 = {"physical_shortfall_t_ha": 1.5, "attributed_total_t_ha": 0.3,
              "unattributed_t_ha": 1.2,
              "raw_modelled_pressure_total_t_ha": 2.0,
              "diagnostic_contribution_to_yield_gap_t_ha": 1.5,
              "identity_check": {"holds": True},
              "attribution_method_version": "cause-attribution/p2/3.0.0",
              "attributions": [{
                  "cause_id": "cause.water_stress", "legacy_code": "П3",
                  "raw_modelled_water_pressure_t_ha": 2.0,
                  "diagnostic_contribution_to_yield_gap_t_ha": 1.5,
                  "booked_physical_loss_t_ha": 0.3,
                  "effect_claim_id": "SYN::water",
                  "transferability_state": "ACCEPTABLE_TRANSFER",
                  "provenance": {"water_method_id": "fao33/seasonal"},
                  "peer_comparator": {"comparator_state": "QUALIFIED"}}]}
        д = дані(p2=p2, p1={"П3": оцінка_p1(
            "П3", "cause.water_stress", "STATE_PRESENT",
            {"critical_phase_start": "2023-05-12",
             "indicator.crop_water_supply_ratio": 0.6,
             "whole_season_eta_etc": 0.7})})
        с = Е3.сезон_поля(ЦІЛЬ, д)
        а = с["historical_attribution"]
        self.assertEqual(а["strict_attributed_t_ha"], 0.3)
        self.assertEqual(а["strict_unattributed_t_ha"], 1.2)
        self.assertEqual(а["raw_modelled_pressure_total_t_ha"], 2.0)
        self.assertTrue(а["strict_plus_unattributed_equals_shortfall"])
        self.assertFalse(а["diagnostic_reduces_strict_unattributed"])
        вода = next(н for н in с["directions"]
                    if н["direction_key"] == "water")
        self.assertTrue(вода["strict_historical_attributions"])
        self.assertTrue(вода["effect_estimates"])
        self.assertFalse(вода["effect_estimates"][0][
            "raw_pressure_is_explained_shortfall"])

    def test_вода_єдиний_власник_числа(self):
        p2 = {"physical_shortfall_t_ha": 1.5, "attributed_total_t_ha": 0.3,
              "unattributed_t_ha": 1.2, "identity_check": {"holds": True},
              "attributions": [{
                  "cause_id": "cause.water_stress", "legacy_code": "П3",
                  "raw_modelled_water_pressure_t_ha": 2.0,
                  "diagnostic_contribution_to_yield_gap_t_ha": 1.5,
                  "booked_physical_loss_t_ha": 0.3,
                  "effect_claim_id": "SYN::water", "provenance": {},
                  "peer_comparator": {}}]}
        д = дані(p2=p2, p1={"П3": оцінка_p1("П3", "cause.water_stress",
                                            "STATE_PRESENT")})
        с = Е3.сезон_поля(ЦІЛЬ, д)
        з_числом = [н for н in с["directions"] if н["effect_estimates"]]
        self.assertEqual([н["direction_key"] for н in з_числом], ["water"])
        забронь = [н for н in с["directions"]
                   if н["strict_historical_attributions"]]
        self.assertEqual([н["direction_key"] for н in забронь], ["water"])
        self.assertEqual(ОЦ.специфікація_оцінювачів()[
            "water_effect_single_owner"], "water")
        self.assertFalse(с["nine_effects_sum_to_the_shortfall"])


# ── E · ДІЇ ТА ПОДВІЙНИЙ ОБЛІК ────────────────────────────────────────────

class ДіїБезПодвійногоОбліку(unittest.TestCase):

    def test_дії_канонічні_й_не_підтверджені_рекомендації(self):
        from app.core import canonical_registry as R

        д = дані(p1={"Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                                     "STATE_PRESENT")})
        усі = []
        for о in ОЦ.оцінити_ціль(ЦІЛЬ, д):
            усі.extend(о.як_словник()["possible_actions"])
        self.assertTrue(усі)
        for дія in усі:
            self.assertTrue(R.has_entity(дія["action_id"]), дія["action_id"])
            self.assertEqual(R.get_entity(дія["action_id"]).semantic_type,
                             R.SemanticType.ACTION, дія["action_id"])
            self.assertFalse(дія["is_a_confirmed_recommendation"])
            self.assertTrue(дія["why"])

    def test_та_сама_дія_в_двох_напрямах_числа_не_дублює(self):
        p2 = {"physical_shortfall_t_ha": 1.5, "attributed_total_t_ha": 0.3,
              "unattributed_t_ha": 1.2, "identity_check": {"holds": True},
              "attributions": [{
                  "cause_id": "cause.water_stress", "legacy_code": "П3",
                  "raw_modelled_water_pressure_t_ha": 2.0,
                  "diagnostic_contribution_to_yield_gap_t_ha": 1.5,
                  "booked_physical_loss_t_ha": 0.3,
                  "effect_claim_id": "SYN::water", "provenance": {},
                  "peer_comparator": {}}]}
        д = дані(p2=p2, p1={
            "П3": оцінка_p1("П3", "cause.water_stress", "STATE_PRESENT"),
            "Т7": оцінка_p1("Т7",
                            "cause.inversion_tillage_structure_degradation",
                            "STATE_PRESENT")})
        с = Е3.сезон_поля(ЦІЛЬ, д)
        обробіток = next(н for н in с["directions"]
                         if н["direction_key"] == "tillage")
        # Обробіток пропонує ту саму дію, що й вода, але числа не отримує.
        ід = [д2["action_id"] for д2 in обробіток["possible_actions"]]
        self.assertIn("action.adjust_tillage_system", ід)
        self.assertFalse(обробіток["effect_estimates"])
        self.assertFalse(обробіток["strict_historical_attributions"])


# ── F · ЧАСОВИЙ ДОКАЗ ─────────────────────────────────────────────────────

class ЧасовийДоказ(unittest.TestCase):

    def test_проба_2026_не_стає_станом_2023(self):
        д = дані(p1={"Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                                     "STATE_PRESENT")})
        о = ОЦ.живлення(ЦІЛЬ, д).як_словник()
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("MEASUREMENT_LATER_THAN_THE_TARGET_SEASON", причини)
        self.assertEqual(о["temporal_validity"],
                         E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED)
        вимір = next(с for с in о["observations"]
                     if с.get("protocol_date"))
        self.assertFalse(вимір["measured_before_target_season"])

    def test_проба_раніша_за_сезон_стає_історичним_доказом(self):
        ознаки = dict(Контекст().ознаки_полів[ПОЛЕ],
                      state_as_of_year=2020, state_measured_at="2020-09-01")
        д = дані(ознаки=ознаки,
                 p1={"Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                                     "STATE_PRESENT")})
        о = ОЦ.живлення(ЦІЛЬ, д).як_словник()
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertNotIn("MEASUREMENT_LATER_THAN_THE_TARGET_SEASON", причини)
        self.assertEqual(о["temporal_validity"], E.TemporalState.CURRENT_BY_RULE)

    def test_вапнування_2026_не_оголошує_стан_2023(self):
        д = дані(p1={"Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        о = ОЦ.вапнування(ЦІЛЬ, д).як_словник()
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("MEASUREMENT_LATER_THAN_THE_TARGET_SEASON", причини)
        self.assertFalse(о["effect_estimates"])


# ── G · ПРОСТОРОВИЙ ДОКАЗ ─────────────────────────────────────────────────

class ПросторовийДоказ(unittest.TestCase):

    ЗОНИ = [
        {"field_id": ПОЛЕ, "zone_id": "z1", "pH_KCl": 5.1, "P_Bray_норм": 8.0,
         "K": 90.0, "Mg": 110.0, "S": 6.0, "H_percent": 22.0},
        {"field_id": ПОЛЕ, "zone_id": "z2", "pH_KCl": 6.4, "P_Bray_норм": 30.0,
         "K": 210.0, "Mg": 240.0, "S": 18.0, "H_percent": 6.0},
        {"field_id": ПОЛЕ, "zone_id": "z3", "pH_KCl": 6.1, "P_Bray_норм": 24.0,
         "K": 180.0, "Mg": 200.0, "S": 15.0, "H_percent": 8.0}]

    def test_виміряні_зони_відділені_від_модельованих(self):
        д = дані(зони=self.ЗОНИ)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        простір = next(с for с in о["observations"]
                       if "measured_soil_zones" in с)
        self.assertEqual(простір["measured_soil_zones"], 3)
        self.assertIsNone(простір["modelled_zones"])
        self.assertIsNone(простір["measured_zonal_yield"])
        розкид = next(с for с in о["observations"] if "by_indicator" in с)
        self.assertFalse(розкид["modelled_not_measured"])
        self.assertEqual(розкид["origin_type"], E.OriginType.DIRECT_MEASUREMENT)
        self.assertEqual(о["assessment_scope"], ЗЕРНО_ПОЛЯ)

    def test_зональний_ефект_не_розмазується_на_поле(self):
        д = дані(зони=self.ЗОНИ)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertFalse(о["effect_estimates"])
        self.assertIn("measured_zonal_yield", о["missing_inputs"])
        self.assertTrue(any("not transferred to every zone" in str(о[к])
                            for к in ("response_applicability",)))

    def test_одна_проба_неоднорідності_не_показує(self):
        д = дані(зони=[self.ЗОНИ[0]])
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        self.assertIn("zonal_soil_sampling", о["missing_inputs"])

    def test_рівні_зони_це_сприятливий_результат(self):
        рівні = [dict(з, pH_KCl=6.2, P_Bray_норм=30.0, K=200.0, Mg=200.0,
                      S=18.0, H_percent=7.0) for з in self.ЗОНИ]
        д = дані(зони=рівні)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertEqual(о["conditional_response"], "MAINTAIN_CURRENT_PRACTICE")
        self.assertTrue(any("not automatically beneficial" in str(п)
                            for п in о["positive_evidence"]))


# ── ЗАХИСТ · ВІДСУТНІЙ ШАР НАЗВАНИЙ, А НЕ ЗАМОВЧАНИЙ ─────────────────────

class ВідсутнійЗахист(unittest.TestCase):

    def test_немає_журналу_захисту_означає_невідомо_з_причиною(self):
        о = ОЦ.захист(ЦІЛЬ, дані()).як_словник()
        self.assertEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        self.assertTrue(о["missing_inputs"])
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("OPERATION_JOURNAL_LAYER_ABSENT_IN_SNAPSHOT", причини)
        self.assertFalse(о["effect_estimates"])
        # Відсутність скаутингу НЕ є доказом відсутності хвороб.
        self.assertTrue(any("NOT evidence that" in str(н)
                            for н in о["unknown_evidence"]))
        # Інструменти все одно названі.
        self.assertTrue(о["possible_actions"])

    def test_жодної_вигаданої_ефективності_захисту(self):
        о = ОЦ.захист(ЦІЛЬ, дані()).як_словник()
        текст = str(о)
        for слово in ("efficacy_percent", "control_percent", "95%"):
            self.assertNotIn(слово, текст)


# ── МЕЖІ ПРОДУКТУ ─────────────────────────────────────────────────────────

class МежіПродукту(unittest.TestCase):

    def test_жодного_грошового_числа_у_виході(self):
        import re

        д = дані()
        payload = Е3.поле(ПОЛЕ, д, "поле бази №1")
        текст = str(payload)
        self.assertFalse(payload["money_present"])
        for слово in ("грн", "UAH", "EUR", "currency", "ціна"):
            self.assertIsNone(re.search(r"\b%s\b" % слово, текст), слово)

    def test_друга_онтологія_причин_не_створена(self):
        с = специфікація()
        self.assertFalse(с["second_cause_ontology_created"])
        self.assertFalse(с["second_reference_formula_created"])
        self.assertFalse(с["second_water_engine_created"])
        self.assertFalse(с["nine_effects_sum_to_the_physical_shortfall"])
        self.assertTrue(с["one_historical_loss_has_one_money_owner"])

    def test_фронтенд_не_чіпався(self):
        import subprocess

        вивід = subprocess.run(
            ["git", "diff", "--name-only",
             "f9fbae2866dedb0998f2fcd3aa5976335ac10284", "HEAD"],
            capture_output=True, text=True, cwd=str(КОРІНЬ)).stdout
        for рядок in вивід.splitlines():
            self.assertFalse(рядок.startswith("app/web/"),
                             "фронтенд змінено: %s" % рядок)

    def test_маска_поля_в_payload_замінює_код(self):
        д = дані()
        payload = Е3.поле(ПОЛЕ, д, "поле бази №1")
        self.assertEqual(payload["canonical_field_id"], "поле бази №1")
        self.assertTrue(payload["field_identity"]["masked"])
        for с in payload["seasons"]:
            self.assertEqual(с["canonical_field_id"], "поле бази №1")
            for н in с["directions"]:
                self.assertEqual(н["canonical_field_id"], "поле бази №1")


# ── ПРОГІН · ЖОДНОГО ТИХОГО ЗНИЖЕННЯ ЯКОСТІ ───────────────────────────────

class ПрогінБезТихогоЗниження(unittest.TestCase):
    """Прогін мусить падати там, де інакше показав би занижену воду."""

    def прогін(self):
        import importlib.util

        шлях = КОРІНЬ / "перевірки" / "напрями_екрана_03.py"
        spec = importlib.util.spec_from_file_location("ff_s03_run", шлях)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        return м

    def test_неіснуючий_рельєф_валить_а_не_зникає(self):
        м = self.прогін()
        with self.assertRaises(FileNotFoundError) as з:
            м.рельєф(КОРІНЬ, "FARM", str(КОРІНЬ / "немає-такого.json"))
        self.assertIn("--terrain", str(з.exception))

    def test_рельєф_той_самий_шлях_що_в_api(self):
        м = self.прогін()
        from app.core.напрями import api

        # Прогін і сервер мусять брати ОДИН файл: інакше це два знімки даних
        # і профілі компаратора знайдуться лише для одного з них.
        корінь, farm = str(КОРІНЬ / "nowhere"), "FARM"
        self.assertEqual(м.рельєф(корінь, farm), api._рельєф(корінь, farm))

    def test_відсутні_профілі_компаратора_валять_прогін(self):
        м = self.прогін()
        джерело = inspect.getsource(м.зібрати)
        # Тихого `if шлях_профілів.exists()` тут бути не може.
        self.assertIn("raise FileNotFoundError", джерело)
        self.assertIn("профілів компаратора", джерело)
        self.assertNotIn("if шлях_профілів.exists():", джерело)


if __name__ == "__main__":
    unittest.main(verbosity=2)
