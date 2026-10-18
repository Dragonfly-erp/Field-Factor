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
                              СПРИЯТЛИВО, СТАНИ_ОЦІНЮВАННЯ, СТАНИ_ЧИСЛА,
                              ЧИСЛО_НЕ_ПОРАХОВАНЕ, ЧИСЛО_НУЛЬ,
                              ЧИСЛО_ПОРАХОВАНЕ, ЧИСЛО_УМОВНЕ_LOW,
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
        захист=зміни.pop("захист", None),
        зони_полів={ПОЛЕ: зміни.pop("зони", [])},
        реєстр={ПОЛЕ: {"field_id": ПОЛЕ, "площа_га": 50.0, "має_контур": "так",
                       "має_аналіз": "так", "має_операції": "так",
                       "масив": "A", "підрозділ": "U", "метеоточка_id": "P1"}},
        хімія={ПОЛЕ: зміни.pop("хімія", {"H_percent": 8.0, "pH_H2O": 6.5,
                                         "pH_буф": 6.6, "bulk_density": None})},
        глибокі=(ПОЛЕ,), знімок="SYN",
        # ПРИЙНЯТИЙ ЗНІМОК ОГОЛОШУЄТЬСЯ ЯВНО.
        #
        # Більшість перевірок цього файла стверджує суворе бронювання P2
        # або канонічне історичне число, а це тепер вимагає ПОЗИТИВНО
        # звіреного прийнятого знімка. Фікстура оголошує той самий
        # відпечаток, що й прогін, тобто звірка проходить. Перевірка, якій
        # потрібен саме НЕзвірений стан, передає `прийнятий_знімок=None`.
        прийнятий_знімок=зміни.pop("прийнятий_знімок", "SYN"))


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

    def test_сприятливий_стан_сходів_не_стає_втратою(self):
        д = дані(p1={
            "П1": оцінка_p1("П1", "cause.cold_emergence_delay",
                            "STATE_ABSENT"),
            "П2": оцінка_p1("П2", "cause.seedbed_moisture_limitation",
                            "STATE_ABSENT")})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        # Сприятливий стан сходів ЗБЕРІГАЄТЬСЯ як доказ…
        self.assertTrue(о["positive_evidence"])
        self.assertEqual(о["component_assessments"]["establishment_conditions"],
                         СПРИЯТЛИВО)
        # …але «лишити як є» не пропонується: оптимальність не встановлена.
        self.assertEqual(о["conditional_response"],
                         "CANDIDATE_ACTION_WITHOUT_QUANTIFIED_RESPONSE")
        self.assertFalse(о["negative_evidence"])
        self.assertFalse(о["effect_estimates"])
        self.assertFalse(о["favorable_practice_counted_as_loss"])
        self.assertFalse(о["strict_historical_attributions"])

    def test_дві_ненайдені_проблеми_не_роблять_сівбу_сприятливою(self):
        """РЕГРЕСІЯ. Раніше 115 із 120 сівб були FAVORABLE лише тому, що P1
        не знайшов холодного старту й сухого ложа — на МЕДІАННІЙ даті."""
        д = дані(p1={
            "П1": оцінка_p1("П1", "cause.cold_emergence_delay",
                            "STATE_ABSENT"),
            "П2": оцінка_p1("П2", "cause.seedbed_moisture_limitation",
                            "STATE_ABSENT")})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        self.assertNotEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        к = о["component_assessments"]
        self.assertEqual(к["sowing_practice_optimality"], "NOT_ESTABLISHED")
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("NO_ESTABLISHED_AGRONOMIC_WINDOW_FOR_THIS_CROP", причини)
        self.assertIn("agronomic_sowing_window_for_this_crop",
                      о["missing_inputs"])
        self.assertTrue(any("NOT evidence that the sowing decision" in str(н)
                            for н in о["unknown_evidence"]))

    def test_медіанна_дата_сівби_не_подається_як_факт(self):
        д = дані(журнал={"гібрид": "Богдана", "норма_висіву": 4.2,
                         "дата_посіву": "2022-09-20",
                         "джерело_дати_посіву": "медіана культури"})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        к = о["component_assessments"]
        self.assertFalse(к["sowing_date_is_a_recorded_fact"])
        self.assertEqual(о["evaluation_state"], ОЦІНЕНО_ЧАСТКОВО)
        self.assertIn("recorded_sowing_date_for_this_field_season",
                      о["missing_inputs"])

    def test_контраст_урожаю_не_робить_розміщення_вироком(self):
        """РЕГРЕСІЯ. Раніше ±5% від медіани інших сезонів цього ж поля
        виставляли напряму FAVORABLE або LIMITING."""
        рядки = [{"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
                  "yield_c_ha": 70.0},
                 {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2021,
                  "yield_c_ha": 40.0},
                 {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2022,
                  "yield_c_ha": 42.0}]
        д = дані(контекст=Контекст(рядки=рядки))
        о = ОЦ.гібрид(ЦІЛЬ, д).як_словник()
        self.assertNotEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertNotEqual(о["assessment_direction"], ОБМЕЖУЄ)
        к = о["component_assessments"]
        self.assertEqual(к["observed_performance_contrast"],
                         "ABOVE_OWN_FIELD_MEDIAN")
        self.assertEqual(к["crop_placement_suitability"], "NOT_ESTABLISHED")
        сигнал = next(н for н in о["neutral_evidence"] if "contrast" in н)
        self.assertFalse(сигнал["is_causal_identification"])
        self.assertIn("season weather", сигнал["confounded_by"])
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("OBSERVED_CONTRAST_IS_NOT_A_CAUSAL_IDENTIFICATION",
                      причини)

    def test_слабкий_контраст_теж_не_вирок(self):
        рядки = [{"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
                  "yield_c_ha": 20.0},
                 {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2021,
                  "yield_c_ha": 40.0}]
        д = дані(контекст=Контекст(рядки=рядки))
        о = ОЦ.гібрид(ЦІЛЬ, д).як_словник()
        self.assertNotEqual(о["assessment_direction"], ОБМЕЖУЄ)
        self.assertEqual(о["component_assessments"][
            "observed_performance_contrast"], "BELOW_OWN_FIELD_MEDIAN")
        self.assertFalse(о["negative_evidence"])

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
        # This fixture must change the factual Y0 source AND the embedded
        # Y4 actual together; otherwise the test creates the very
        # stale-Y4 conflict that production now rejects correctly.
        позитивна_ціль = dict(ЦІЛЬ, yield_c_ha=72.0)
        контекст = Контекст(рядки=[
            dict(позитивна_ціль),
            {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": 2021,
             "yield_c_ha": 40.0}])
        д = дані(контекст=контекст,
                 еталон={"actual_t_ha": 7.2, "reference_t_ha": 6.0,
                         "physical_shortfall_central_t_ha": 0.0})
        с = Е3.сезон_поля(позитивна_ціль, д)
        self.assertFalse(с["signed_yield"]["y0_y4_factual_conflict"])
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
        # СУВОРА БРОНЬ має рівно одного власника.
        забронь = [н for н in с["directions"]
                   if н["strict_historical_attributions"]]
        self.assertEqual([н["direction_key"] for н in забронь], ["water"])
        # Діагностичні числа дозволені іншим напрямам — але жодне з них НЕ
        # є суворо атрибутованим і НЕ придатне до грошей.
        for н in с["directions"]:
            for е in н["effect_estimates"]:
                if н["direction_key"] == "water":
                    continue
                self.assertFalse(е.get("is_strictly_attributed"), н["direction_key"])
                self.assertFalse(е.get("is_money_eligible"), н["direction_key"])
                self.assertEqual(е.get("result_status"), "DIAGNOSTIC_ONLY",
                                 н["direction_key"])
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
        self.assertFalse(о["strict_historical_attributions"])
        for е in о["effect_estimates"]:
            self.assertFalse(е["is_strictly_attributed"])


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

    def test_неоднорідність_не_стає_встановленою_втратою(self):
        """РЕГРЕСІЯ. Раніше відносний розкид ≥30% давав LIMITING на 95 із
        120 поле-сезонів — тобто оголошував втрату там, де виміряно лише
        різницю між пробами ґрунту."""
        д = дані(зони=self.ЗОНИ)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertNotEqual(о["assessment_direction"], ОБМЕЖУЄ)
        self.assertEqual(о["assessment_direction"], НЕЙТРАЛЬНО)
        self.assertFalse(о["negative_evidence"])
        знахідка = next(н for н in о["neutral_evidence"]
                        if н.get("requires_decision_assessment"))
        self.assertFalse(знахідка["is_an_established_yield_loss"])
        к = о["component_assessments"]
        self.assertEqual(к["measured_soil_heterogeneity"], "MATERIAL")
        self.assertEqual(к["yield_influence_of_uniform_management"],
                         "NOT_ESTABLISHED")
        self.assertEqual(к["benefit_of_variable_rate_management"],
                         "NOT_ESTABLISHED")
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("NO_MEASURED_ZONAL_YIELD_RESPONSE", причини)
        self.assertIn("zonal_management_contrast", о["missing_inputs"])

    def test_тожсамість_зон_перевіряється(self):
        дублі = list(self.ЗОНИ) + [dict(self.ЗОНИ[0])]
        о = ОЦ.точність(ЦІЛЬ, дані(зони=дублі)).як_словник()
        простір = next(с for с in о["observations"]
                       if "unique_zone_ids" in с)
        self.assertEqual(простір["unique_zone_ids"], 3)
        self.assertEqual(простір["duplicate_zone_id_rows"], 1)
        self.assertEqual(простір["spatial_support_class"],
                         "MEASURED_ZONAL_SAMPLING")
        # Та сама польова проба не є незалежним сезонним доказом.
        self.assertFalse(простір["independent_per_season_evidence"])
        self.assertTrue(простір["field_level_observation_repeated_across_seasons"])

    def test_одна_проба_неоднорідності_не_показує(self):
        д = дані(зони=[self.ЗОНИ[0]])
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        self.assertIn("zonal_soil_sampling", о["missing_inputs"])
        self.assertEqual(о["component_assessments"]["spatial_support_class"],
                         "SINGLE_COMPOSITE_SAMPLE")

    def test_рівні_зони_це_сприятливий_результат(self):
        рівні = [dict(з, pH_KCl=6.2, P_Bray_норм=30.0, K=200.0, Mg=200.0,
                      S=18.0, H_percent=7.0) for з in self.ЗОНИ]
        д = дані(зони=рівні)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["assessment_direction"], СПРИЯТЛИВО)
        self.assertEqual(о["conditional_response"], "MAINTAIN_CURRENT_PRACTICE")
        self.assertTrue(any("not automatically beneficial" in str(п)
                            for п in о["positive_evidence"]))


# ── ЗАХИСТ · ШАР ІСНУЄ І ЧИТАЄТЬСЯ ────────────────────────────────────────

ПОДІЇ = [
    {"field_id": ПОЛЕ, "рік": СЕЗОН, "культура": КУЛЬТУРА, "слот": 1,
     "препарат": "Рекс Дуо", "клас": "фунгіцид", "moa_code": "FRAC 3 + 1",
     "норма_л_кг_га": 0.5, "впевненість": "середня",
     "прапорець": "норму взято не для культури рядка"},
    {"field_id": ПОЛЕ, "рік": СЕЗОН, "культура": КУЛЬТУРА, "слот": 2,
     "препарат": "Пріма", "клас": "гербіцид", "moa_code": "HRAC O",
     "норма_л_кг_га": 0.6, "впевненість": "висока", "прапорець": None},
]
ДІЮЧІ = [
    {"field_id": ПОЛЕ, "рік": СЕЗОН, "діюча_речовина": "епоксіконазол",
     "клас": "фунгіцид", "moa_code": "FRAC 3 + 1", "г_д_р_на_га": 93.5,
     "кількість_обробок": 1, "частка_реконструйована": 1.0},
]


def шар(стан="у межах норми", події=None, резист=True):
    рядки = [{"field_id": ПОЛЕ, "moa_code": "FRAC 3 + 1",
              "moa_group": "DMI — тріазоли", "років_поспіль": 3,
              "років_усього_з_6": 4, "частка_років": 0.667,
              "ризик_резистентності": "високий", "стан": стан}]
    return {"події": {(ПОЛЕ, СЕЗОН): (ПОДІЇ if події is None else події)},
            "діючі": {(ПОЛЕ, СЕЗОН): ДІЮЧІ},
            "moa": {(ПОЛЕ, СЕЗОН): []},
            "резистентність": {ПОЛЕ: рядки} if резист else {},
            "джерела": ("protection_events.json", "ai_load.json",
                        "resistance_field.json")}


class ШарЗахисту(unittest.TestCase):
    """РЕГРЕСІЯ. Раніше напрям оголошував шар захисту відсутнім, хоча в базі
    лежать окремі таблиці подій, діючих речовин і резистентності."""

    def test_записані_обробки_читаються_а_не_оголошуються_відсутніми(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар())).як_словник()
        self.assertIn(о["evaluation_state"], (ОЦІНЕНО, ОЦІНЕНО_ЧАСТКОВО))
        self.assertNotEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertNotIn("OPERATION_JOURNAL_LAYER_ABSENT_IN_SNAPSHOT", причини)
        подія = next(с for с in о["observations"]
                     if "application_events" in с)
        self.assertEqual(подія["application_events"], 2)
        self.assertEqual(подія["pesticide_events"], 2)
        self.assertIn("FRAC 3 + 1", подія["distinct_modes_of_action"])
        self.assertIn("protection_events.json", подія["sources"])

    def test_присуд_поля_за_роки_не_стає_присудом_сезону(self):
        """РЕГРЕСІЯ. Вирок `resistance_field.json` дивиться на поле через усі
        записані роки, в тому числі ПІЗНІШІ за цей сезон, і виставляв сезону
        FAVORABLE / LIMITING."""
        for стан, перспектива in (("у межах норми", "WITHIN_NORM"),
                                  ("критично", "CRITICAL"),
                                  ("сигнал", "SIGNAL")):
            о = ОЦ.захист(ЦІЛЬ, дані(захист=шар(стан))).як_словник()
            к = о["component_assessments"]
            # Перспектива поля зберігається…
            self.assertEqual(к["field_management_outlook"], перспектива, стан)
            self.assertEqual(к["field_management_outlook_scope"],
                             "FIELD_ACROSS_ALL_RECORDED_YEARS", стан)
            # …але присудом цього сезону вона не стає.
            self.assertFalse(к["field_outlook_established_for_this_season"],
                             стан)
            self.assertEqual(к["season_specific_protection_effect"],
                             "NOT_ESTABLISHED", стан)
            self.assertEqual(о["assessment_direction"], НЕЙТРАЛЬНО, стан)
            self.assertTrue(к["assessment_direction_describes_this_season"])
            self.assertFalse(о["negative_evidence"], стан)
            self.assertFalse(о["positive_evidence"], стан)
            self.assertFalse(о["effect_estimates"], стан)

    def test_перспектива_поля_несе_свій_часовий_масштаб(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар("критично"))).як_словник()
        перспектива = next(н for н in о["neutral_evidence"]
                           if "outlook" in н)
        self.assertEqual(перспектива["time_scope"],
                         "FIELD_ACROSS_ALL_RECORDED_YEARS")
        self.assertFalse(перспектива["established_for_this_season"])
        self.assertTrue(перспектива["may_use_later_years_than_this_season"])
        self.assertFalse(перспектива["is_an_established_yield_loss"])

    def test_сезонна_оцінка_стоїть_на_записах_цього_сезону(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар())).як_словник()
        сезонне = next(н for н in о["neutral_evidence"]
                       if "pesticide_applications" in н)
        self.assertEqual(сезонне["pesticide_applications"], 2)
        self.assertFalse(сезонне["established_season_specific_effect"])

    def test_вирок_резистентності_не_перераховується_тут(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар("критично"))).як_словник()
        вирок = next(с for с in о["observations"] if "verdict_source" in с)
        self.assertEqual(вирок["verdict_source"],
                         "resistance_field.json · existing pipeline")
        self.assertFalse(вирок["recomputed_here"])
        self.assertEqual(вирок["scope"], "FIELD_ACROSS_RECORDED_YEARS")
        self.assertFalse(вирок["independent_per_season_evidence"])

    def test_реконструйована_норма_не_подається_як_виміряна_доза(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар())).як_словник()
        навантаження = next(с for с in о["observations"]
                            if "active_ingredient_rows" in с)
        self.assertFalse(навантаження["rate_is_a_measured_applied_dose"])
        self.assertEqual(навантаження["rows_with_a_reconstructed_rate"], 1)
        причини = [р["reason"] for р in о["missing_model_reasons"]]
        self.assertIn("APPLICATION_RATE_RECONSTRUCTED_FROM_A_CATALOGUE",
                      причини)
        self.assertFalse(о["component_assessments"]["applied_rate_is_measured"])

    def test_жодної_вигаданої_ефективності_захисту(self):
        for стан in ("у межах норми", "сигнал", "критично"):
            о = ОЦ.захист(ЦІЛЬ, дані(захист=шар(стан))).як_словник()
            self.assertEqual(о["component_assessments"]["protection_efficacy"],
                             "NOT_ESTABLISHED")
            # Ефективність присутня як ЗАБЛОКОВАНА величина з причиною —
            # не як вигадане число.
            еф = о["quantities"]["efficacy_percent"]
            self.assertIsNone(еф["value"])
            self.assertEqual(еф["status"], "BLOCKED_WITH_REASON")
            self.assertEqual(еф["obstruction"], "MISSING_PRIMARY_MEASUREMENT")
            self.assertFalse(о["effect_estimates"])
            self.assertNotIn("control_percent", str(о))

    def test_сезон_без_обробок_каже_точну_причину(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар(події=[]))).як_словник()
        self.assertEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        self.assertTrue(о["missing_inputs"])
        self.assertTrue(о["missing_model_reasons"])
        # Відсутність запису НЕ є доказом відсутності тиску.
        self.assertTrue(any("NOT evidence that" in str(н)
                            for н in о["unknown_evidence"]))
        self.assertTrue(о["possible_actions"])

    def test_записані_обробки_не_доказ_контрольованого_тиску(self):
        о = ОЦ.захист(ЦІЛЬ, дані(захист=шар())).як_словник()
        self.assertEqual(о["component_assessments"][
            "pressure_actually_observed"], "NOT_RECORDED")
        self.assertTrue(any("NOT evidence that pressure was controlled"
                            in str(н) for н in о["unknown_evidence"]))
        self.assertIn("scouting_observations", о["missing_inputs"])


# ── ПОКРИТТЯ ЗАХИСТОМ · ІЗ ДАНИХ, НЕ З КОНСТАНТИ ─────────────────────────

class ПокриттяЗахистом(unittest.TestCase):
    """РЕГРЕСІЯ. `protection_layer` стояв константою False, тому приклад
    містив 53 записані обробки й водночас казав, що шару захисту немає."""

    def test_поле_з_обробками_має_покриття(self):
        д = дані(захист=шар())
        п = Е3.покриття_поля(ПОЛЕ, д)
        self.assertTrue(п["protection_layer"])
        self.assertTrue(п["protection_source_available_for_the_farm"])
        self.assertTrue(п["protection_records_for_this_field"])
        self.assertEqual(п["protection_applications_recorded"], 2)
        self.assertEqual(п["seasons_with_a_protection_application"], 1)
        self.assertIn("protection_events.json", п["protection_sources"])
        # Записана обробка — не доказ, що тиск контрольований.
        self.assertFalse(п["scouting_records"])
        self.assertFalse(п["measured_protection_efficacy"])
        self.assertFalse(
            п["recorded_application_proves_pressure_was_controlled"])

    def test_поле_без_обробок_не_має_покриття(self):
        д = дані(захист=шар(події=[]))
        п = Е3.покриття_поля(ПОЛЕ, д)
        self.assertFalse(п["protection_layer"])
        self.assertFalse(п["protection_records_for_this_field"])
        self.assertEqual(п["protection_applications_recorded"], 0)
        self.assertEqual(п["seasons_with_a_protection_application"], 0)
        # Джерело в господарстві все одно є — це інша відповідь.
        self.assertTrue(п["protection_source_available_for_the_farm"])

    def test_покриття_не_константа(self):
        import inspect

        джерело = inspect.getsource(Е3.покриття_захисту)
        self.assertIn("дані.захист_сезону", джерело)
        self.assertIn("дані.джерела_захисту", джерело)


# ── ІСТОРІЯ НЕ Є МАЙБУТНІМ ВИГРАШЕМ ──────────────────────────────────────

class ІсторіяНеМайбутнє(unittest.TestCase):
    """РЕГРЕСІЯ. Позитивна сувора бронь води вмикала
    CONDITIONAL_RESPONSE_SUPPORTED, тобто історична втрата подавалась як
    підтверджена майбутня відповідь."""

    P2 = {"physical_shortfall_t_ha": 1.55, "attributed_total_t_ha": 0.261326,
          "unattributed_t_ha": 1.288674, "identity_check": {"holds": True},
          "attributions": [{
              "cause_id": "cause.water_stress", "legacy_code": "П3",
              "raw_modelled_water_pressure_t_ha": 0.9,
              "diagnostic_contribution_to_yield_gap_t_ha": 0.5,
              "booked_physical_loss_t_ha": 0.261326,
              "effect_claim_id": "SYN::water", "provenance": {},
              "peer_comparator": {}}]}

    def test_заброньована_втрата_не_дає_підтвердженої_відповіді(self):
        д = дані(p2=self.P2, p1={"П3": оцінка_p1(
            "П3", "cause.water_stress", "STATE_PRESENT")})
        о = ОЦ.вода(ЦІЛЬ, д).як_словник()
        self.assertNotEqual(о["conditional_response"],
                            "CONDITIONAL_RESPONSE_SUPPORTED")
        self.assertEqual(о["conditional_response"],
                         "CANDIDATE_ACTION_WITHOUT_QUANTIFIED_RESPONSE")
        к = о["component_assessments"]
        self.assertEqual(к["historical_water_loss_booked_t_ha"], 0.261326)
        self.assertFalse(к["historical_attribution_implies_a_future_gain"])
        self.assertEqual(к["future_conditional_response"], "NOT_ESTABLISHED")
        self.assertFalse(к["water_deficit_itself_is_controllable"])

    def test_історичне_число_не_змінилось(self):
        д = дані(p2=self.P2, p1={"П3": оцінка_p1(
            "П3", "cause.water_stress", "STATE_PRESENT")})
        о = ОЦ.вода(ЦІЛЬ, д).як_словник()
        # Саме число лишається тим самим: ремонт стосується лише ТЛУМАЧЕННЯ.
        self.assertEqual(о["strict_historical_attributions"][0][
            "booked_physical_loss_t_ha"], 0.261326)
        self.assertEqual(о["effect_estimates"][0][
            "raw_modelled_water_pressure_t_ha"], 0.9)
        self.assertEqual(о["numeric_effect_state"], "COMPUTED_NONZERO")

    def test_причина_відсутньої_майбутньої_моделі_названа(self):
        д = дані(p2=self.P2, p1={"П3": оцінка_p1(
            "П3", "cause.water_stress", "STATE_PRESENT")})
        о = ОЦ.вода(ЦІЛЬ, д).як_словник()
        self.assertTrue(any("conditional response function"
                            in str(р.get("what_is_missing"))
                            for р in о["missing_model_reasons"]))

    def test_жоден_напрям_не_підтверджує_відповіді_без_моделі(self):
        д = дані(p2=self.P2, захист=шар(),
                 p1={"П3": оцінка_p1("П3", "cause.water_stress",
                                     "STATE_PRESENT")})
        for о in ОЦ.оцінити_ціль(ЦІЛЬ, д):
            с = о.як_словник()
            self.assertNotEqual(с["conditional_response"],
                                "CONDITIONAL_RESPONSE_SUPPORTED", о.key)


# ── ҒРУНТ ПОЛЯ ПРОТИ ВПЛИВУ НА СЕЗОН ────────────────────────────────────

class ҒрунтПоляПротиСезону(unittest.TestCase):
    """2026 рік лишається виміряним станом поля й не стає доведеним впливом
    на 2022-й."""

    def оцінки(self, рік, дата, сезон=СЕЗОН):
        ознаки = dict(Контекст().ознаки_полів[ПОЛЕ],
                      state_as_of_year=рік, state_measured_at=дата)
        д = дані(ознаки=ознаки,
                 p1={"Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                                     "STATE_PRESENT"),
                     "Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        ціль = dict(ЦІЛЬ, season=сезон)
        return (ОЦ.живлення(ціль, д).як_словник(),
                ОЦ.вапнування(ціль, д).як_словник())

    def test_виміряний_стан_поля_зберігається(self):
        for о in self.оцінки(2026, "2026-09-02"):
            к = о["component_assessments"]
            self.assertEqual(к["current_measured_field_state"], ОБМЕЖУЄ)
            self.assertEqual(о["assessment_direction"], ОБМЕЖУЄ)
            self.assertEqual(к["assessment_direction_describes"],
                             "THE_MEASURED_FIELD_STATE")
            self.assertFalse(к["assessment_direction_describes_this_season"])
            self.assertEqual(о["assessment_scope"], ЗЕРНО_ПОЛЯ)

    def test_вплив_на_цей_сезон_не_встановлений(self):
        for о in self.оцінки(2026, "2026-09-02"):
            к = о["component_assessments"]
            self.assertEqual(к["historical_season_effect_assessment"],
                             "NOT_ESTABLISHED")
            self.assertFalse(
                к["establishes_a_historical_state_of_this_season"])
            self.assertTrue(any("do NOT establish a proven" in str(н)
                                or "does NOT establish a proven" in str(н)
                                for н in о["unknown_evidence"]))

    def test_ретроспективна_гіпотеза_зберігається_з_датою(self):
        for о in self.оцінки(2026, "2026-09-02"):
            г = о["component_assessments"]["retrospective_hypothesis"]
            self.assertEqual(г["hypothesis"], ОБМЕЖУЄ)
            self.assertEqual(г["protocol_date"], "2026-09-02")
            self.assertEqual(г["target_season"], СЕЗОН)
            self.assertIn("did not change", г["requires_assuming"])
            self.assertEqual(г["uncertainty"], "unquantified")

    def test_виміряні_числа_не_викинуті(self):
        о, _ = self.оцінки(2026, "2026-09-02")
        вимір = next(с for с in о["observations"] if "measured" in с)
        self.assertIsNotNone(вимір["measured"]["pH_KCl"])
        self.assertIsNotNone(вимір["measured"]["P_Bray"])
        self.assertIsNotNone(вимір["measured"]["K"])
        self.assertIsNotNone(вимір["measured"]["Mg"])
        self.assertIsNotNone(вимір["measured"]["S"])

    def test_проба_перед_сезоном_дає_сезонний_присуд(self):
        for о in self.оцінки(2020, "2020-09-01"):
            к = о["component_assessments"]
            self.assertEqual(к["historical_season_effect_assessment"], ОБМЕЖУЄ)
            self.assertTrue(к["establishes_a_historical_state_of_this_season"])
            self.assertIsNone(к["retrospective_hypothesis"])

    def test_сходи_на_виведеній_даті_не_присуд_сезону(self):
        д = дані(журнал={"гібрид": "Богдана", "норма_висіву": 4.2,
                         "дата_посіву": "2022-09-20",
                         "джерело_дати_посіву": "медіана культури"},
                 p1={"П1": оцінка_p1("П1", "cause.cold_emergence_delay",
                                     "STATE_PRESENT")})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        к = о["component_assessments"]
        self.assertEqual(к["establishment_conditions_evaluated_at"],
                         "INFERRED_SOWING_DATE")
        self.assertEqual(к["season_specific_establishment_effect"],
                         "NOT_ESTABLISHED")
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        # Знахідка лишається видимою.
        self.assertTrue(о["negative_evidence"])
        self.assertTrue(any("INFERRED sowing date" in str(н)
                            for н in о["unknown_evidence"]))

    def test_сходи_на_записаній_даті_дають_присуд(self):
        д = дані(журнал={"гібрид": "Богдана", "норма_висіву": 4.2,
                         "дата_посіву": "2022-09-20",
                         "джерело_дати_посіву": "факт"},
                 p1={"П1": оцінка_p1("П1", "cause.cold_emergence_delay",
                                     "STATE_PRESENT")})
        о = ОЦ.сівба(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["component_assessments"][
            "establishment_conditions_evaluated_at"],
            "DOCUMENTED_SOWING_DATE")
        self.assertEqual(о["assessment_direction"], ОБМЕЖУЄ)


# ── ВАПНО · ЧИННА ВІДПОВІДЬ МОДЕЛІ НЕ Є КАНДИДАТОМ ───────────────────────

class ВапноЗаСтатусом(unittest.TestCase):

    def test_без_вапнування_не_дає_кандидата_попри_сигнал_p1(self):
        """РЕГРЕСІЯ. Кандидат вапнування пропонувався, щойно модель дала
        будь-яку чинну відповідь — навіть «без вапнування»."""
        # pH KCl високий: модель скаже «без вапнування». P1 при цьому
        # підіймає сигнал кислотності (синтетично, як у стенді).
        # Буфер не голосує (його немає), водний pH вище цілі класу ґрунту:
        # чинна модель відповідає «без вапнування».
        д = дані(ознаки=dict(Контекст().ознаки_полів[ПОЛЕ], pH_KCl=7.1),
                 хімія={"H_percent": 2.0, "pH_H2O": 7.0, "pH_буф": None,
                        "bulk_density": None},
                 p1={"Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        self.assertTrue(з["liming_is_not_required"])
        self.assertFalse(з["liming_is_required"])
        о = ОЦ.вапнування(ЦІЛЬ, д).як_словник()
        дії = [д2["action_id"] for д2 in о["possible_actions"]]
        self.assertNotIn("action.liming", дії)
        self.assertEqual(о["conditional_response"],
                         "NO_SUPPORTED_ACTION_IDENTIFIED")
        self.assertFalse(о["component_assessments"][
            "existing_liming_model_requires_liming"])
        self.assertTrue(any("existing liming model" in str(р)
                            for р in о["missing_model_reasons"]))

    def test_вапнування_потрібне_дає_кандидата(self):
        д = дані(ознаки=dict(Контекст().ознаки_полів[ПОЛЕ], pH_KCl=4.8),
                 p1={"Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        if з["liming_is_required"]:
            о = ОЦ.вапнування(ЦІЛЬ, д).як_словник()
            self.assertIn("action.liming",
                          [д2["action_id"] for д2 in о["possible_actions"]])

    def test_чинна_відповідь_не_дорівнює_кандидату(self):
        д = дані()
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        self.assertTrue(з["valid_decision_is_not_a_liming_candidate"])


# ── ЗОНИ · ДУБЛЬ НЕ Є ДРУГОЮ ПРОБОЮ ──────────────────────────────────────

class ДубліЗон(unittest.TestCase):

    ОДНА = {"field_id": ПОЛЕ, "zone_id": "z1", "pH_KCl": 5.1,
            "P_Bray_норм": 8.0, "K": 90.0, "Mg": 110.0, "S": 6.0,
            "H_percent": 22.0}

    def test_дубль_не_робить_багатозональної_оцінки(self):
        """РЕГРЕСІЯ. Дублі виявлялися, але розрахунки й допуск усе одно
        брали початковий список, тому один відбір давав «оцінений»
        багатозональний присуд."""
        д = дані(зони=[dict(self.ОДНА), dict(self.ОДНА), dict(self.ОДНА)])
        self.assertEqual(len(д.унікальні_зони(ПОЛЕ)), 1)
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertEqual(о["evaluation_state"], НЕ_ОЦІНЕНО)
        self.assertEqual(о["assessment_direction"], НЕВІДОМО)
        self.assertEqual(о["component_assessments"]["spatial_support_class"],
                         "SINGLE_COMPOSITE_SAMPLE")
        self.assertIn("zonal_soil_sampling", о["missing_inputs"])

    def test_розкид_не_рахується_з_дублів(self):
        три = [dict(self.ОДНА), dict(self.ОДНА, zone_id="z2", pH_KCl=6.4,
                                     P_Bray_норм=30.0, K=210.0, Mg=240.0,
                                     S=18.0, H_percent=6.0)]
        д = дані(зони=три + [dict(три[0])])
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        простір = next(с for с in о["observations"] if "unique_zone_ids" in с)
        self.assertEqual(простір["measured_soil_zones"], 2)
        self.assertEqual(простір["zonal_rows_read"], 3)
        self.assertEqual(простір["duplicate_zone_id_rows"], 1)
        self.assertFalse(простір["duplicates_counted_as_independent_zones"])
        розкид = next(с for с in о["observations"] if "by_indicator" in с)
        for показник in розкид["by_indicator"].values():
            self.assertEqual(показник["zones"], 2)

    def test_суперечність_дублів_зберігається_а_не_вибирається(self):
        д = дані(зони=[dict(self.ОДНА),
                       dict(self.ОДНА, pH_KCl=6.9),
                       dict(self.ОДНА, zone_id="z2", pH_KCl=6.4,
                            P_Bray_норм=30.0, K=210.0, Mg=240.0, S=18.0,
                            H_percent=6.0)])
        конфлікти = д.зональні_конфлікти(ПОЛЕ)
        self.assertTrue(конфлікти)
        к = конфлікти[0]
        self.assertEqual(к["zone_id"], "z1")
        self.assertEqual(к["indicator"], "pH_KCl")
        self.assertEqual(к["values"], [5.1, 6.9])
        self.assertIn("CONFLICT_PRESERVED", к["resolution"])
        # Жодне зі значень не стало «вибраним».
        зона = next(з for з in д.унікальні_зони(ПОЛЕ)
                    if з["zone_id"] == "z1")
        self.assertIsNone(зона["pH_KCl"])
        о = ОЦ.точність(ЦІЛЬ, д).як_словник()
        self.assertTrue(any("disagree" in str(н) for н in о["unknown_evidence"]))

    def test_покриття_рахує_унікальні_зони(self):
        д = дані(зони=[dict(self.ОДНА), dict(self.ОДНА)])
        п = Е3.покриття_поля(ПОЛЕ, д)
        self.assertEqual(п["measured_soil_zones"], 1)
        self.assertEqual(п["zonal_rows_read"], 2)


# ── ЗАЯВИ ПРО ПРИВАТНІСТЬ ПРАВДИВІ ───────────────────────────────────────

class ЗаявиПроПриватність(unittest.TestCase):
    """РЕГРЕСІЯ. Зведення казало «без сирих урожаїв», а приклад ніс фактичні
    врожаї поля по сезонах."""

    def прогін(self):
        import importlib.util

        шлях = КОРІНЬ / "перевірки" / "напрями_екрана_03.py"
        spec = importlib.util.spec_from_file_location("ff_s03_priv", шлях)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        return м

    def test_заява_прикладу_визнає_врожаї(self):
        м = self.прогін()
        з = м.ПРИВАТНІСТЬ_ПРИКЛАДУ
        self.assertIn("yield", з["contains"])
        self.assertIn("masked", з["field_identity"])
        self.assertTrue(з["minimised"])

    def test_заява_зведення_не_обіцяє_зайвого(self):
        м = self.прогін()
        з = м.ПРИВАТНІСТЬ_ЗВЕДЕННЯ
        # Зведення справді не несе полезначень — і каже рівно це.
        self.assertIn("no per-field values", з["contains"])
        self.assertIn("per-field yields", з["does_not_contain"])

    def test_приклад_звужений_до_одного_сезону(self):
        м = self.прогін()
        звужений = м.звузити_приклад(
            {"seasons": [{"season": 1}, {"season": 2}, {"season": 3}]})
        self.assertEqual(звужений["seasons_in_this_artifact"], 1)
        self.assertEqual(звужений["seasons_available_from_the_api"], 3)
        self.assertTrue(звужений["artifact_is_minimised"])

    def test_tracked_файли_проходять_сторожу(self):
        """РЕГРЕСІЯ. Сторожа приватності викликалась ЖОРСТКО ЗАКОДОВАНИМ
        `runtime/python.exe` сусідньої теки. На Windows це працювало, а в
        будь-якому іншому середовищі — CI, хмарна сесія, Linux — тест падав
        `FileNotFoundError`, тобто сама перевірка приватності tracked-файлів
        там НЕ виконувалась ніколи. Ворота приватності не мають права
        залежати від однієї операційної системи, тому викликається той самий
        інтерпретатор, яким запущено цей прогін.
        """
        import subprocess

        тека = КОРІНЬ / "docs" / "validation" / "screen03"
        файли = sorted(тека.glob("*.json"))
        self.assertTrue(файли, "немає tracked-артефактів для перевірки")
        for файл in файли:
            вихід = subprocess.run(
                [sys.executable, "-X", "utf8",
                 str(КОРІНЬ / "перевірки" / "дані_в_git.py"),
                 "--файл", str(файл.relative_to(КОРІНЬ))],
                capture_output=True, text=True, cwd=str(КОРІНЬ))
            self.assertEqual(вихід.returncode, 0,
                             "%s: %s%s" % (файл.name, вихід.stdout,
                                           вихід.stderr))


# ── ЧИСЛО · `null` НІКОЛИ НЕ РАХУЄТЬСЯ ЗА ПОРАХОВАНЕ ──────────────────────

class СтанЧисла(unittest.TestCase):
    """РЕГРЕСІЯ. Лічильник покриття рахував непорожній список ефектів, тому
    120 поле-сезонів «із числом» включали рядки, де величина була null."""

    def test_null_не_є_пораховане_число(self):
        с = ОЦ.стан_числа({"raw_modelled_water_pressure_t_ha": None,
                           "unit": "t/ha"})
        self.assertEqual(с["numeric_state"], "NOT_COMPUTED_VALUE_ABSENT")
        self.assertEqual(с["numeric_values_known"], 0)
        self.assertFalse(с["null_counted_as_zero"])
        # І не перетворюється на нуль.
        self.assertIsNone(с["raw_modelled_water_pressure_t_ha"])

    def test_законний_нуль_це_окремий_стан(self):
        с = ОЦ.стан_числа({"raw_modelled_water_pressure_t_ha": 0.0})
        self.assertEqual(с["numeric_state"], "COMPUTED_LEGITIMATE_ZERO")
        self.assertEqual(с["numeric_values_known"], 1)

    def test_справжнє_число_це_третій_стан(self):
        с = ОЦ.стан_числа({"raw_modelled_water_pressure_t_ha": 0.31,
                           "diagnostic_contribution_to_yield_gap_t_ha": None})
        self.assertEqual(с["numeric_state"], "COMPUTED_NONZERO")
        self.assertEqual(с["numeric_values_known"], 1)
        self.assertEqual(с["numeric_keys_present"],
                         ["diagnostic_contribution_to_yield_gap_t_ha",
                          "raw_modelled_water_pressure_t_ha"])

    def test_одиниця_виміру_не_є_числом(self):
        с = ОЦ.стан_числа({"unit": "t/ha", "comparator_state": "QUALIFIED"})
        self.assertEqual(с["numeric_state"], "NOT_COMPUTED_VALUE_ABSENT")
        self.assertEqual(с["unit"], "t/ha")

    def test_напрям_без_числа_каже_це_прямо(self):
        о = ОЦ.ротація(ЦІЛЬ, дані()).як_словник()
        self.assertEqual(о["numeric_effect_state"], "NOT_COMPUTED_VALUE_ABSENT")
        self.assertFalse(о["has_a_computed_numeric_effect"])

    def test_вода_з_нулем_не_звітує_пораховане_число(self):
        p2 = {"physical_shortfall_t_ha": 0.0, "attributed_total_t_ha": 0.0,
              "unattributed_t_ha": 0.0, "identity_check": {"holds": True},
              "attributions": [{
                  "cause_id": "cause.water_stress", "legacy_code": "П3",
                  "raw_modelled_water_pressure_t_ha": None,
                  "diagnostic_contribution_to_yield_gap_t_ha": None,
                  "booked_physical_loss_t_ha": None,
                  "effect_claim_id": "SYN::water", "provenance": {},
                  "peer_comparator": {}}]}
        д = дані(p2=p2, p1={"П3": оцінка_p1("П3", "cause.water_stress",
                                            "STATE_ABSENT")})
        о = ОЦ.вода(ЦІЛЬ, д).як_словник()
        self.assertTrue(о["effect_estimates"])
        self.assertEqual(о["numeric_effect_state"],
                         "NOT_COMPUTED_VALUE_ABSENT")
        self.assertFalse(о["has_a_computed_numeric_effect"])


# ── ЖИТТЄВИЙ ЦИКЛ ДІЙ · REGISTER_ONLY не є рекомендацією ─────────────────

class ЖиттєвийЦиклДій(unittest.TestCase):

    def test_цикл_виставлений_на_кожній_дії(self):
        д = дані(захист=шар())
        усі = []
        for о in ОЦ.оцінити_ціль(ЦІЛЬ, д):
            усі.extend(о.як_словник()["possible_actions"])
        self.assertTrue(усі)
        for дія in усі:
            self.assertIn(дія["lifecycle_state"], ("ACTIVE", "REGISTER_ONLY"),
                          дія["action_id"])
            self.assertFalse(дія["is_an_executable_recommendation"])
            self.assertEqual(дія["is_runtime_connected"],
                             дія["lifecycle_state"] == "ACTIVE")

    def test_register_only_позначена_й_пояснена(self):
        д = дані(захист=шар())
        реєстрові = [д2 for о in ОЦ.оцінити_ціль(ЦІЛЬ, д)
                     for д2 in о.як_словник()["possible_actions"]
                     if д2["lifecycle_state"] == "REGISTER_ONLY"]
        self.assertTrue(реєстрові)
        for дія in реєстрові:
            self.assertIn("NOT connected to the product runtime",
                          дія["register_only_note"])
            self.assertFalse(дія["is_runtime_connected"])

    def test_active_дія_не_позначена_реєстровою(self):
        д = дані(захист=шар())
        чинні = [д2 for о in ОЦ.оцінити_ціль(ЦІЛЬ, д)
                 for д2 in о.як_словник()["possible_actions"]
                 if д2["lifecycle_state"] == "ACTIVE"]
        self.assertTrue(чинні)
        for дія in чинні:
            self.assertIsNone(дія["register_only_note"])


# ── МЕЖІ ПРОДУКТУ ─────────────────────────────────────────────────────────

class МежіПродукту(unittest.TestCase):

    def test_гроші_це_вартість_недобору_а_не_прибуток(self):
        """Гроші в payload ЄСТЬ (директива Власника §5) — але рівно одні:
        валова вартість фізичного недобору за ціною тієї ж культури."""
        д = дані()
        payload = Е3.поле(ПОЛЕ, д)
        self.assertTrue(payload["money_present"])
        self.assertTrue(
            payload["money_is_gross_shortfall_value_not_net_profit"])
        к = payload["valuation_contract"]
        self.assertFalse(к["gross_shortfall_is_lost_net_profit"])
        self.assertFalse(к["outperformance_valued_as_negative_loss"])
        self.assertFalse(к["fallback_crop_price_used"])
        self.assertFalse(к["web_price_fetch_performed"])
        self.assertFalse(к["zero_substituted_for_an_unknown_price"])
        self.assertFalse(к["diagnostic_reference_becomes_canonical_money"])
        # Чистий прибуток, ROI і бюджет згадуються ЛИШЕ як заперечення:
        # жодне поле з такою назвою не несе числа.
        def ключі(о, шлях=()):
            if isinstance(о, dict):
                for к, в in о.items():
                    yield шлях + (str(к),), в
                    for п in ключі(в, шлях + (str(к),)):
                        yield п
            elif isinstance(о, list):
                for е in о:
                    for п in ключі(е, шлях):
                        yield п

        for шлях, значення in ключі(payload):
            імʼя = шлях[-1].lower()
            if any(с in імʼя for с in ("net_profit", "roi", "payback",
                                       "budget")):
                # Прапорець-заперечення (bool) дозволений; ЧИСЛА — ні.
                self.assertFalse(
                    isinstance(значення, (int, float))
                    and not isinstance(значення, bool), шлях)
        г = payload["seasons"][0]["historical_valuation"]
        self.assertIn("lost net profit", г["what_this_is_not"])

    def test_без_ціни_гривні_не_зʼявляється(self):
        д = дані()
        payload = Е3.поле(ПОЛЕ, д)
        for с in payload["seasons"]:
            г = с["historical_valuation"]
            if г["state"] != "VALUED":
                self.assertIsNone(г["gross_shortfall_value_uah_per_ha"])
                self.assertTrue(г.get("why"))
            self.assertIn("physical_shortfall_t_ha", г)

    def test_друга_онтологія_причин_не_створена(self):
        с = специфікація()
        self.assertFalse(с["second_cause_ontology_created"])
        self.assertFalse(с["second_reference_formula_created"])
        self.assertFalse(с["second_water_engine_created"])
        self.assertFalse(с["nine_effects_sum_to_the_physical_shortfall"])
        self.assertTrue(с["one_historical_loss_has_one_money_owner"])

    def test_фронтенд_і_бекенд_несуть_той_самий_контракт_напрямів(self):
        """РЕГРЕСІЯ. Тут стояла процесна сторожа: вона порівнювала HEAD із
        головою PR #47 і падала на будь-якому файлі `app/web/`. Поки PR #49
        був у роботі, фронтенд торкати справді заборонялось. Після злиття
        #50 і #51 та заборона почала валити законну роботу й маскувати
        справжній провал у решті тестів цього файлу.

        Межа, яку та сторожа прикривала, лишається і перевіряється прямо:
        бекенд **дзеркалить** контракт напрямів фронтенду, а не вигадує
        свій — ті самі ключі, той самий порядок, ті самі назви.
        """
        import re

        js = (КОРІНЬ / "app" / "web" / "звіт-03.js").read_text(encoding="utf-8")
        self.assertIn("const decisionGroups = [", js,
                      "фронтенд більше не оголошує контракт напрямів")
        каталог = js.split("const decisionGroups = [", 1)[1]
        блок = каталог.split("];", 1)[0]
        пари = re.findall(r"\{key:'([a-z_]+)',label:'([^']+)'", блок)
        self.assertEqual([к for к, _ in пари], list(КЛЮЧІ),
                         "ключі напрямів фронтенду й бекенда розійшлися")
        for к, назва in пари:
            self.assertEqual(НАЗВИ[к], назва,
                             "назва напряму %s розійшлася з фронтендом" % к)

    def test_живий_payload_несе_справжню_тожсамість(self):
        """РЕГРЕСІЯ. Прогін будував payload із маскою, і живий API віддавав
        господарству «поле бази №58» замість його власного поля."""
        д = дані()
        payload = Е3.поле(ПОЛЕ, д)
        self.assertEqual(payload["canonical_field_id"], ПОЛЕ)
        self.assertFalse(payload["field_identity"]["masked"])
        self.assertEqual(payload["field_identity"]["canonical_field_id"], ПОЛЕ)
        # Поле і його сезонні розрахунки не відриваються одне від одного.
        for с in payload["seasons"]:
            self.assertEqual(с["canonical_field_id"], ПОЛЕ)
            for н in с["directions"]:
                self.assertEqual(н["canonical_field_id"], ПОЛЕ)

    def test_збирач_payload_не_вміє_маскувати(self):
        import inspect

        # Маскування живе в одному місці; у збирачі його немає взагалі.
        for функція in (Е3.поле, Е3.сезон_поля, НД.Дані.тожсамість):
            параметри = inspect.signature(функція).parameters
            self.assertNotIn("маска", параметри, функція.__name__)


class МежаМаскування(unittest.TestCase):
    """Маска застосовується рівно на межі tracked-артефакту — і нічого, крім
    географії та кодів полів, не чіпає."""

    def прогін(self):
        import importlib.util

        шлях = КОРІНЬ / "перевірки" / "напрями_екрана_03.py"
        spec = importlib.util.spec_from_file_location("ff_s03_mask", шлях)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        return м

    def test_одиниця_виміру_переживає_маскування(self):
        """РЕГРЕСІЯ. Маскування по ІМЕНІ ключа `unit` перетворювало
        `"unit": "t/ha"` водного ефекту на текст про підрозділ."""
        м = self.прогін()
        payload = {
            "canonical_field_id": ПОЛЕ,
            "field_identity": {"block": "Село", "unit": "Бригада №1"},
            "seasons": [{"directions": [{
                "direction_key": "water",
                "effect_estimates": [{"raw_modelled_water_pressure_t_ha": 0.31,
                                      "unit": "t/ha"}],
                "observations": [{"unit": "mm"}, {"unit": "pH units"}]}]}],
        }
        безпечний = м.замаскувати_глибоко(payload, {ПОЛЕ: "поле бази №1"})
        напрям = безпечний["seasons"][0]["directions"][0]
        self.assertEqual(напрям["effect_estimates"][0]["unit"], "t/ha")
        self.assertEqual(напрям["observations"][0]["unit"], "mm")
        self.assertEqual(напрям["observations"][1]["unit"], "pH units")
        # А географія на шляху тожсамості — прибрана.
        self.assertNotEqual(безпечний["field_identity"]["unit"], "Бригада №1")
        self.assertNotEqual(безпечний["field_identity"]["block"], "Село")
        self.assertEqual(безпечний["canonical_field_id"], "поле бази №1")

    def test_код_поля_зникає_з_усіх_ідентифікаторів(self):
        м = self.прогін()
        payload = {"effect_claim_id": "%s::Пшениця::2026::cause.water" % ПОЛЕ,
                   "reference_profile_id": "FARM::%s::hash" % ПОЛЕ,
                   "nested": [{"id": ПОЛЕ}]}
        безпечний = м.замаскувати_глибоко(payload, {ПОЛЕ: "поле бази №1"})
        текст = str(безпечний)
        self.assertNotIn(ПОЛЕ, текст)
        self.assertIn("поле бази №1", безпечний["effect_claim_id"])

    def test_tracked_артефакт_сам_каже_що_він_маскований(self):
        м = self.прогін()
        позначений = м.позначити_маскованим(
            {"field_identity": {"masked": False}})
        self.assertTrue(позначений["field_identity"]["masked"])
        self.assertTrue(позначений["identity_is_masked_for_git"])
        self.assertIn("live API", позначений["field_identity"]["masking_scope"])


# ── FIX 1 · КОД, НОМЕР І МАСКА ВЕДУТЬ ДО ОДНОГО ПОЛЯ ─────────────────────

class РозвʼязанняПоля(unittest.TestCase):

    ВАНТАЖ = {
        "farm": "FARM",
        "by_private_id": {ПОЛЕ: {"canonical_field_id": ПОЛЕ}},
        "by_mask": {"поле бази №1": ПОЛЕ},
        "masks": {ПОЛЕ: "поле бази №1"},
        "summary": {"deep_profile_fields": 1},
        "snapshot": "SYN",
    }

    def test_канонічний_код(self):
        from app.core.напрями import api

        код, спосіб = api.розвʼязати(self.ВАНТАЖ, ПОЛЕ)
        self.assertEqual(код, ПОЛЕ)
        self.assertEqual(спосіб, "CANONICAL_FIELD_ID")

    def test_маскована_позиція_веде_до_того_самого_поля(self):
        from app.core.напрями import api

        код, спосіб = api.розвʼязати(self.ВАНТАЖ, "поле бази №1")
        self.assertEqual(код, ПОЛЕ)
        self.assertEqual(спосіб, "MASKED_REGISTRY_POSITION")

    def test_невідоме_не_вгадується(self):
        from app.core.напрями import api

        код, спосіб = api.розвʼязати(self.ВАНТАЖ, "НЕ-ІСНУЄ")
        self.assertIsNone(код)
        self.assertEqual(спосіб, "NOT_RESOLVED")
        код, спосіб = api.розвʼязати(self.ВАНТАЖ, "")
        self.assertIsNone(код)
        self.assertEqual(спосіб, "EMPTY_REQUEST")

    def test_індекс_не_спирається_на_порядок_списку(self):
        """РЕГРЕСІЯ. Індекс будувався як zip(sorted(поля), payload-и): будь-яка
        зміна порядку відірвала б поле від його ж розрахунків."""
        import inspect

        from app.core.напрями import api

        джерело = inspect.getsource(api.когорта)
        self.assertNotIn("zip(", джерело)
        self.assertIn('п["canonical_field_id"]', джерело)


# ── FIX 4 · ЧОТИРИ ВІДПОВІДІ ПРО ТУ САМУ ПРОБУ ───────────────────────────

class ЧасовийКласҒрунту(unittest.TestCase):
    """Проба 2026 не стає станом 2022 — але й не зникає з продукту."""

    def класи(self, рік_проби, дата, сезон=СЕЗОН):
        ознаки = dict(Контекст().ознаки_полів[ПОЛЕ],
                      state_as_of_year=рік_проби, state_measured_at=дата)
        д = дані(ознаки=ознаки,
                 p1={"Г3": оцінка_p1("Г3", "cause.phosphorus_limitation",
                                     "STATE_PRESENT"),
                     "Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        ціль = dict(ЦІЛЬ, season=сезон)
        return (ОЦ.живлення(ціль, д).як_словник(),
                ОЦ.вапнування(ціль, д).як_словник())

    def test_проба_після_сезону_це_ретроспективна_гіпотеза(self):
        for о in self.класи(2026, "2026-09-02"):
            к = о["component_assessments"]
            self.assertEqual(
                к["soil_evidence_temporal_class"],
                "RETROSPECTIVE_HYPOTHESIS_REQUIRES_TEMPORAL_ASSUMPTION")
            self.assertFalse(
                к["establishes_a_historical_state_of_this_season"])
            # Знахідка НЕ стирається: стан виміряний і лишається видимим.
            self.assertTrue(о["negative_evidence"])

    def test_проба_в_рік_сезону_це_поточний_стан(self):
        for о in self.класи(2023, "2023-05-02"):
            к = о["component_assessments"]
            self.assertEqual(к["soil_evidence_temporal_class"],
                             "MEASURED_CURRENT_SOIL_STATE")
            self.assertFalse(
                к["establishes_a_historical_state_of_this_season"])

    def test_проба_перед_сезоном_це_сезонно_чинний_доказ(self):
        for о in self.класи(2020, "2020-09-01"):
            к = о["component_assessments"]
            self.assertEqual(к["soil_evidence_temporal_class"],
                             "SEASON_VALID_HISTORICAL_EVIDENCE")
            self.assertTrue(к["establishes_a_historical_state_of_this_season"])

    def test_кількісний_історичний_ефект_тут_не_зʼявляється(self):
        for о in self.класи(2020, "2020-09-01"):
            self.assertEqual(о["component_assessments"][
                "quantified_historical_effect"], "NOT_ESTABLISHED")
            # Діагностика може бути; СУВОРОЇ броні тут не буває ніколи.
            self.assertFalse(о["strict_historical_attributions"])
            for е in о["effect_estimates"]:
                self.assertEqual(е["result_status"], "DIAGNOSTIC_ONLY")
                self.assertFalse(е["is_money_eligible"])

    def test_класифікатор_не_дублюється_в_цьому_модулі(self):
        часовий = ОЦ.ґрунтовий_час(
            оцінка_p1("Г3", "cause.phosphorus_limitation", "STATE_PRESENT",
                      {"measured_at": "2026-09-02"}), 2023)
        self.assertEqual(часовий["classifier"],
                         "app/core/причинність/атрибуція.py")
        self.assertFalse(часовий["second_definition_created"])

    def test_та_сама_проба_не_є_незалежним_сезонним_доказом(self):
        о, _ = self.класи(2026, "2026-09-02")
        проба = next(с for с in о["observations"]
                     if "soil_evidence_temporal" in с)
        self.assertTrue(проба["field_level_observation_repeated_across_seasons"])
        self.assertFalse(проба["independent_per_season_evidence"])


# ── FIX 4 · ЗАСТОСОВНІСТЬ ВАПНУВАННЯ ВИРІШУЄ ЧИННА МОДЕЛЬ ────────────────

class ЗастосовністьВапнування(unittest.TestCase):
    """РЕГРЕСІЯ. Прапорець застосовності стояв на наявності ЄКО, хоча чинна
    модель має власні умови й повертає «тримати»."""

    def test_модель_питається_і_її_статус_віддається(self):
        д = дані()
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        self.assertIn("liming_model_status", з)
        self.assertEqual(з["liming_model_source"],
                         "app/core/liming.py · потреба()")
        self.assertTrue(з["cec_presence_is_not_applicability"])
        self.assertTrue(з["rate_is_not_computed_here"])
        self.assertFalse(з["second_liming_calculator_created"])

    def test_ємність_без_водного_ph_не_робить_модель_застосовною(self):
        # Буфер поза межею застосовності і без водного pH: чинна модель
        # відмовляється називати норму й повертає «тримати».
        д = дані(ознаки=dict(Контекст().ознаки_полів[ПОЛЕ], pH_KCl=4.9,
                             ЄКО=20.0),
                 хімія={"H_percent": None, "pH_H2O": None, "pH_буф": 7.4,
                        "bulk_density": None})
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        self.assertEqual(з["liming_model_status"], з["liming_model_hold_status"])
        self.assertFalse(з["liming_model_applicable"])
        self.assertIsNotNone(з["cec"])
        self.assertIn("the existing liming model returns", з["note"])

    def test_hold_не_дає_кандидата_вапнування_і_каже_чому(self):
        д = дані(ознаки=dict(Контекст().ознаки_полів[ПОЛЕ], pH_KCl=4.9,
                             ЄКО=20.0),
                 хімія={"H_percent": None, "pH_H2O": None, "pH_буф": 7.4,
                        "bulk_density": None},
                 p1={"Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        о = ОЦ.вапнування(ЦІЛЬ, д).як_словник()
        дії = [д2["action_id"] for д2 in о["possible_actions"]]
        self.assertNotIn("action.liming", дії)
        self.assertEqual(о["component_assessments"][
            "existing_liming_model_status"], "тримати")
        self.assertFalse(о["component_assessments"][
            "existing_liming_model_decides"])
        self.assertTrue(any("liming model" in str(р.get("what_is_missing"))
                            for р in о["missing_model_reasons"]))

    def test_коли_модель_вирішує_кандидат_зʼявляється(self):
        д = дані(p1={"Г1": оцінка_p1("Г1", "cause.soil_acidity_constraint",
                                     "STATE_PRESENT")})
        о = ОЦ.вапнування(ЦІЛЬ, д).як_словник()
        з = д.застосовність_вапнування(ПОЛЕ, КУЛЬТУРА)
        if з["liming_model_applicable"]:
            дії = [д2["action_id"] for д2 in о["possible_actions"]]
            self.assertIn("action.liming", дії)
        # Норма вапна тут не рахується: вона приходить із чинної моделі.
        self.assertFalse(о["quantities"]["rate_is_computed_here"])
        self.assertIn("app/core/liming.py",
                      о["quantities"]["rate_authority"])
        self.assertFalse(о["strict_historical_attributions"])


# ── ПРОГІН · ЖОДНОГО ТИХОГО ЗНИЖЕННЯ ЯКОСТІ ───────────────────────────────

class ПрогінБезТихогоЗниження(unittest.TestCase):
    """Прогін не має права ТИХО занизити воду — ні нулем, ні зникненням.

    ЩО ЗМІНИЛОСЬ І ЧОМУ ЦЕЙ КЛАС ЛИШИВСЯ. Раніше відсутність профілів
    компаратора валила весь прогін `FileNotFoundError` — і це справді
    не давало показати «води немає» там, де вона є. Але та сама аварія
    забирала з екрана ВСІ 133 поля господарства, хоч поле не винне в
    тому, чого немає в допоміжному носії.

    Тому вимога тут не ослаблена, а переставлена з аварії на НАЗВАНИЙ
    стан: залежна метрика мусить вийти `NOT_ESTABLISHED`, відсутність
    носія — бути прямо оголошеною не доказом благополуччя, а поля й
    факт Y0 — вистояти. Тихий нуль і досі заборонений.
    """

    def прогін(self):
        import importlib.util

        шлях = КОРІНЬ / "перевірки" / "напрями_екрана_03.py"
        spec = importlib.util.spec_from_file_location("ff_s03_run", шлях)
        м = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(м)
        return м

    def test_y4_carrier_must_match_both_snapshot_and_farm(self):
        """Presence on disk is not proof of the Y4 carrier's origin."""
        м = self.прогін()
        добрий = {"data_snapshot_id": "snapshot-A", "farm_id": "FARM-A",
                  "поля": {"TEST_F": {"seasons": []}}}
        результат = м.сумісність_носія_еталона(добрий, "snapshot-A", "FARM-A")
        self.assertTrue(результат["compatible"])
        self.assertTrue(результат["snapshot_matches"])
        self.assertTrue(результат["farm_matches"])
        # Compatible source is still NOT independently accepted Y4.
        self.assertNotIn("ACCEPTED_Y4_SNAPSHOT", str(результат))
        інший_знімок = м.сумісність_носія_еталона(
            добрий, "snapshot-B", "FARM-A")
        self.assertFalse(інший_знімок["compatible"])
        self.assertFalse(інший_знімок["snapshot_matches"])
        інше_господарство = м.сумісність_носія_еталона(
            добрий, "snapshot-A", "FARM-B")
        self.assertFalse(інше_господарство["compatible"])
        self.assertFalse(інше_господарство["farm_matches"])

    def test_y4_missing_or_malformed_provenance_never_fills_gap(self):
        м = self.прогін()
        for дані_носія in ({}, {"data_snapshot_id": "SNAP"},
                            {"farm_id": "FARM"}, None,
                            {"data_snapshot_id": None, "farm_id": "FARM"}):
            with self.subTest(носій=str(дані_носія)):
                стан = м.сумісність_носія_еталона(
                    дані_носія, "SNAP", "FARM")
                self.assertFalse(стан["compatible"])
                self.assertEqual(стан["state"],
                                 "REFERENCE_ARTIFACT_INCOMPATIBLE_WITH_RUN")
                self.assertTrue(стан["absence_is_not_zero_yield_or_gap"])

    def test_runner_names_incompatible_y4_as_degradation_not_field_exclusion(self):
        м = self.прогін()
        джерело = inspect.getsource(м.зібрати)
        self.assertIn("incompatible_carriers", джерело)
        self.assertIn("сумісність_носія_еталона", джерело)
        self.assertIn("артефакт, еталон_рядки, конверти = None, {}, {}",
                      джерело)
        self.assertIn("P2_strict_attribution", джерело)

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

    def test_відсутні_профілі_компаратора_названі_а_не_проглочені(self):
        """Носія немає → метрика НЕ ВСТАНОВЛЕНА й названа. Не нуль."""
        м = self.прогін()
        джерело = inspect.getsource(м.зібрати)
        # Беззвучної гілки тут бути не може: якщо носія немає, прогін
        # ЗОБОВʼЯЗАНИЙ записати це у деградацію.
        self.assertIn("_немає(\"y4_comparator_profiles\"", джерело)
        self.assertIn("water_comparator_qualification", джерело)
        self.assertIn("NOT_ESTABLISHED instead of zero", джерело)
        self.assertIn("absence_is_not_a_negative_proof", джерело)

    def test_деградація_не_вміє_бути_порожньою_обіцянкою(self):
        """Запис деградації мусить нести і носія, і залежні метрики."""
        м = self.прогін()
        джерело = inspect.getsource(м.зібрати)
        for ключ in ("absent_carriers", "metrics_not_established",
                     "why_it_matters"):
            self.assertIn(ключ, джерело)
        # Артефакт еталона так само не зникає мовчки.
        self.assertIn("screen_03_merged_reference_artifact", джерело)
        self.assertIn("REFERENCE_NOT_ESTABLISHED", джерело)

    ШАР = {"phh2o": {"value": 6.4, "unit": "pH (H2O)"},
           "_provenance": {"source_product": "SoilGrids250m v2.0 (ISRIC)",
                           "lab_comparison": {"state": "COMPARED"}}}

    def test_причина_відсутності_не_стоїть_при_наявних_значеннях(self):
        """Твердження «перенесеного шару НЕМА» було неправдиве на 59 полях.

        Рядок стверджував відсутність щоразу, коли поле не має
        лабораторії — отже й там, де перенесений шар САМЕ є.
        """
        к = Е3._ґрунтовий_контекст(
            {"soil_source": None}, {"метеоточка_id": "WX-1",
                                    "має_контур": "так"}, [], self.ШАР)
        self.assertEqual(к["soil_context_class"], "MODELLED_OR_TRANSFERRED")
        self.assertIsNotNone(к["modelled_soil_values"])
        self.assertIsNone(к["why_not_modelled_or_transferred"])
        self.assertIsNone(к["modelled_soil_why_absent"])

    def test_контур_є_без_растра_але_це_не_центр_села(self):
        """A valid contour with absent raster values is not missing location."""
        к = Е3._ґрунтовий_контекст(
            {}, {"має_контур": "так", "метеоточка_id": "WX-1",
                 "джерело_координат": "контур KML"}, [], None)
        self.assertEqual(к["soil_context_class"], "NOT_ESTABLISHED")
        self.assertTrue(к["spatial_context_available_for_future_transfer"])
        self.assertEqual(к["spatial_point_provenance_class"],
                         "MEASURED_FIELD_CONTOUR")
        self.assertIn("measured field contour", к["why_not_modelled_or_transferred"])
        self.assertNotIn("village-centre geocode", к["why_not_modelled_or_transferred"])

    def test_відоме_середнє_контурів_села_це_слабка_опора_не_вимір(self):
        """Farmland-mean coordinates can be sampled, but are NOT a field centroid."""
        к = Е3._ґрунтовий_контекст(
            {}, {"має_контур": "ні", "метеоточка_id": "WX-1",
                 "джерело_координат":
                     "геокод масиву (середнє по полях села з контуром)",
                 "центроїд_lat": 50.0, "центроїд_lon": 28.0}, [], None)
        self.assertEqual(к["soil_context_class"], "NOT_ESTABLISHED")
        self.assertEqual(к["spatial_point_provenance_class"],
                         "VILLAGE_CONTOURED_FIELDS_MEAN_WEAK")
        self.assertTrue(к["spatial_context_available_for_future_transfer"])
        self.assertIn("weak farmland-position proxy",
                      к["why_not_modelled_or_transferred"])
        self.assertFalse(к["measured_here"])

    def test_центр_села_не_є_ґрунтовою_опорою(self):
        к = Е3._ґрунтовий_контекст(
            {}, {"має_контур": "ні", "метеоточка_id": "WX-1",
                 "джерело_координат": "геокод масиву (OSM Nominatim, центр села)",
                 "центроїд_lat": 50.0, "центроїд_lon": 28.0}, [], None)
        self.assertFalse(к["spatial_context_available_for_future_transfer"])
        self.assertEqual(к["spatial_point_provenance_class"],
                         "VILLAGE_CENTRE_UNUSABLE")
        self.assertIn("village-centre geocode", к["why_not_modelled_or_transferred"])
        self.assertIsNone(к["modelled_soil_values"])

    def test_причина_відсутності_стоїть_там_де_значень_немає(self):
        к = Е3._ґрунтовий_контекст(
            {"soil_source": None}, {"метеоточка_id": "WX-1",
                                    "має_контур": "ні"}, [], None)
        self.assertEqual(к["soil_context_class"], "NOT_ESTABLISHED")
        self.assertIsNotNone(к["why_not_modelled_or_transferred"])

    def test_метеоточка_не_є_готовністю_до_переносу(self):
        """Метеоточка є у всіх 133 полів — вона не точка відбору ґрунту.

        Прапор готовності стояв на `bool(метеоточка_id)`, тому поле з
        лише сільським геокодом звітувало готовність, якої немає.
        """
        лише_метео = Е3._ґрунтовий_контекст(
            {}, {"метеоточка_id": "WX-1", "має_контур": "ні"}, [], None)
        self.assertTrue(лише_метео["weather_point_present"])
        self.assertFalse(
            лише_метео["spatial_context_available_for_future_transfer"])
        self.assertTrue(лише_метео["weather_point_is_not_a_soil_sampling_point"])
        self.assertFalse(
            лише_метео["weather_point_presence_was_read_as_transfer_readiness"])

    def test_контур_або_наявні_значення_дають_готовність(self):
        з_контуром = Е3._ґрунтовий_контекст(
            {}, {"метеоточка_id": "WX-1", "має_контур": "так"}, [], None)
        self.assertTrue(
            з_контуром["spatial_context_available_for_future_transfer"])
        зі_значеннями = Е3._ґрунтовий_контекст(
            {}, {"метеоточка_id": "WX-1", "має_контур": "ні"}, [], self.ШАР)
        self.assertTrue(
            зі_значеннями["spatial_context_available_for_future_transfer"])

    def test_звірка_з_лабораторією_не_зветься_зсувом_моделі(self):
        """Різниця точкового растра й лабораторії — не зсув моделі.

        Я назвав цю різницю систематичним зсувом. Порівнюються НЕрівні
        опори: одна комірка 0–5 см у точці проти лабораторного агрегату
        поля невідомої глибини. Запис звірки мусить сам нести цю
        нерівність — і в стані `COMPARED`, і в `NOT_RUN`.
        """
        import importlib.util
        import tempfile

        шлях = КОРІНЬ / "перевірки" / "ґрунт_модельований.py"
        spec = importlib.util.spec_from_file_location("ff_s03_soil", шлях)
        ҒМ = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ҒМ)
        with tempfile.TemporaryDirectory() as тека:
            порожня = ҒМ.звірити_з_лабораторією(тека, {})
        self.assertEqual(порожня["state"], "NOT_RUN")
        self.assertTrue(порожня["depth_and_spatial_support_are_not_equivalent"])
        self.assertFalse(
            порожня["is_an_unbiased_estimate_of_source_model_error"])
        self.assertTrue(
            порожня["must_not_calibrate_field_soil_from_this_difference"])
        self.assertEqual(порожня["laboratory_depth"],
                         "UNKNOWN_IN_NORMALIZED_INPUT")
        к = Е3._ґрунтовий_контекст(
            {}, {"має_контур": "так"}, [], self.ШАР)
        self.assertEqual(к["modelled_soil_validation"]["state"], "COMPARED")
        self.assertFalse(к["modelled_soil_is_fit_for_agronomic_decisions"])
        без_шару = Е3._ґрунтовий_контекст({}, {"має_контур": "так"}, [], None)
        self.assertIsNone(без_шару["modelled_soil_validation"])

    def test_метеоточка_не_оголошує_перенесеного_ґрунту(self):
        """Просторова опора — передумова переносу, а не сам перенос.

        Цей тест раніше стверджував готовність до переносу на полі, яке
        має лише метеоточку. Це була та сама неправда, що й у продукті:
        розташування метеостанції не є точкою відбору ґрунту.
        """
        к = Е3._ґрунтовий_контекст(
            {"soil_source": None}, {"метеоточка_id": "WX-1",
                                    "має_контур": "ні"}, [])
        self.assertEqual(к["soil_context_class"], "NOT_ESTABLISHED")
        self.assertFalse(к["spatial_context_available_for_future_transfer"])
        self.assertTrue(к["spatial_basis_is_not_a_modelled_soil_layer"])
        self.assertFalse(к["weather_point_presence_was_read_as_modelled_soil"])
        self.assertIsNone(к["modelled_soil_values"])
        self.assertIsNotNone(к["why_not_modelled_or_transferred"])

    def test_контур_ні_це_відсутній_контур(self):
        """`bool("ні")` правдивий — і саме тому тут стоїть r_bool."""
        немає = Е3._ґрунтовий_контекст(
            {}, {"метеоточка_id": "WX-1", "має_контур": "ні"}, [])
        є = Е3._ґрунтовий_контекст(
            {}, {"метеоточка_id": "WX-1", "має_контур": "так"}, [])
        self.assertFalse(немає["field_contour_present"])
        self.assertTrue(є["field_contour_present"])
        self.assertFalse(немає["field_contour_invented"])

    def test_лабораторія_лишається_виміряною_тут(self):
        """Правдивий клас не загублений разом із неправдивим."""
        к = Е3._ґрунтовий_контекст(
            {"soil_source": "laboratory"}, {"метеоточка_id": "WX-1"}, [])
        self.assertEqual(к["soil_context_class"], "MEASURED_HERE")
        self.assertTrue(к["measured_here"])
        self.assertIsNone(к["modelled_soil_why_absent"])

    def test_лабораторія_старша_за_модель_і_модель_не_стає_виміром(self):
        """Четвертий випадок межі: лабораторія Є і шар теж Є.

        Клас мусить лишитись `MEASURED_HERE` — лабораторний профіль
        старший за будь-який перенесений растр. І жодне модельоване число
        не має права поїхати як виміряне тут: шар лишається видимим
        окремо, із власною непридатністю для польових рішень.
        """
        к = Е3._ґрунтовий_контекст(
            {"soil_source": "laboratory"},
            {"метеоточка_id": "WX-1", "має_контур": "так"}, [], self.ШАР)
        self.assertEqual(к["soil_context_class"], "MEASURED_HERE")
        self.assertTrue(к["measured_here"])
        self.assertTrue(к["laboratory_profile_present"])
        # Шар не зник і не підмінив лабораторію.
        self.assertIsNotNone(к["modelled_soil_values"])
        self.assertEqual(к["modelled_soil_source"], "SoilGrids250m v2.0 (ISRIC)")
        self.assertFalse(к["modelled_values_are_presented_as_measured"])
        self.assertFalse(к["modelled_soil_is_fit_for_agronomic_decisions"])
        # Причин відсутності тут немає: є і вимір, і перенесені числа.
        self.assertIsNone(к["modelled_soil_why_absent"])
        self.assertIsNone(к["why_not_modelled_or_transferred"])


class СтаниНалежатьКонтракту(unittest.TestCase):
    """Кожен стан, який продукт ВІДДАЄ, мусить бути ОГОЛОШЕНИЙ.

    `CONDITIONAL_MODEL_LOW` жив у D2 на 555 рядках із 569, а
    `contract.numeric_states` оголошував лише три стани. Споживач, що
    валідує проти контракту, відкинув би всі числові рядки D2 як
    невідомий стан, і жодна перевірка цього не ловила.
    """

    def test_контракт_оголошує_саме_ті_стани_що_існують(self):
        оголошені = set(специфікація()["numeric_states"])
        self.assertEqual(оголошені, set(СТАНИ_ЧИСЛА),
                         "контракт і константи розійшлися")

    def test_умовне_читання_оголошене_окремо(self):
        self.assertIn(ЧИСЛО_УМОВНЕ_LOW, специфікація()["numeric_states"])
        # І воно НЕ є ані порахованим ефектом, ані відсутністю числа.
        for інший in (ЧИСЛО_ПОРАХОВАНЕ, ЧИСЛО_НЕ_ПОРАХОВАНЕ, ЧИСЛО_НУЛЬ):
            self.assertNotEqual(ЧИСЛО_УМОВНЕ_LOW, інший)

    def test_стан_який_віддає_D2_оголошений(self):
        """Саме той рядок, який продукт кладе в payload D2."""
        джерело = (КОРІНЬ / "app" / "core" / "напрями"
                   / "клієнт_сівби.py").read_text(encoding="utf-8")
        self.assertIn("numeric_effect_state=Н.ЧИСЛО_УМОВНЕ_LOW", джерело,
                      "D2 мусить брати стан з оголошеної константи, не з рядка")


if __name__ == "__main__":
    unittest.main(verbosity=2)
