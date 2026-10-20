# -*- coding: utf-8 -*-
"""Продуктові сторожі атрибуції P2.

Кожен тест стереже ОДНУ межу, за якою фізична атрибуція перестала б бути
правдою: приписане більше за конверт, абсолютна вода замість надлишкової,
брак доказу peer-полів як нульовий стрес, та сама claim двічі, нормалізація
вгору. Жодна з них не стилістична.
"""
import datetime as dt
import pathlib
import statistics as st
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import canonical_money_ledger as ЛЕД  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core import водний_баланс as ВБ  # noqa: E402
from app.core.причинність import атрибуція as А  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import механізми as М  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402
from app.core.причинність import зовнішнє as З  # noqa: E402
from app.core.причинність import фаза as Ф  # noqa: E402

КУЛЬТУРА = "Пшениця озима"          # Ky 1,05 · FAO 33, табл. 1 · є джерело
БЕЗ_ДЖЕРЕЛА = "Ріпак озимий"        # Ky без джерела — числа не дає
ЦІЛЬ_ПОЛЕ = "SYN-T"
PEER_ПОЛЯ = ("SYN-P1", "SYN-P2", "SYN-P3", "SYN-P4")
СЕЗОН = 2023
ПОСІВ, ЗБІР = "2022-09-20", "2023-07-20"
ТОЧКА_СУХА, ТОЧКА_ВОЛОГА, ТОЧКА_СЕРЕДНЯ = "DRY", "WET", "MID"


# ── СИНТЕТИЧНЕ ГОСПОДАРСТВО ────────────────────────────────────────────────

def _ряд(добовий_дощ, et0=4.0):
    """Добовий ряд на все вікно сезону: сталий ET0 і сталий дощ."""
    початок = dt.date.fromisoformat(ПОСІВ)
    кінець = dt.date.fromisoformat(ЗБІР)
    вихід, день = {}, початок
    while день <= кінець + dt.timedelta(days=5):
        вихід[день.isoformat()] = (et0, добовий_дощ)
        день += dt.timedelta(days=1)
    return вихід


def згорток():
    """Згорток із двома метеоточками: суха й вологa. Параметри — продуктові."""
    return ПВх.Згорток(
        ряди={ТОЧКА_СУХА: _ряд(0.2), ТОЧКА_ВОЛОГА: _ряд(6.0),
              ТОЧКА_СЕРЕДНЯ: _ряд(2.2)},
        параметри=ВБ.параметри(),
        медіана={"пісок": 30.0, "глина": 25.0, "орг_речовина": 2.0},
        джерело="SYN", sha256="SYN", межі={}, хімія={})


class Контекст:
    """Рівно стільки контексту, скільки читає водний шов P2."""

    def __init__(self, точки, культура=КУЛЬТУРА, сезон=СЕЗОН):
        self.погода = {}
        self.ознаки_полів = {}
        for поле, точка in точки.items():
            self.погода[(поле, культура, сезон)] = {
                "дата_посіву": ПОСІВ, "дата_збирання": ЗБІР,
                "метеоточка_id": точка, "джерело_вікна": "факт",
                "опади_сума_мм": 300.0, "ET0_сума_мм": 600.0,
                "T_ґрунту_на_посіві": 12.0,
                "вологість_ґрунту_середня": 0.3}
            self.ознаки_полів[поле] = {
                "пісок": 30.0, "мул": 45.0, "глина": 25.0,
                "орг_речовина": 2.0, "ЄКО": 20.0,
                "pH_KCl": 6.2, "P_Bray_норм": 30.0, "K": 200.0,
                "Mg": 200.0, "S": 20.0,
                "state_as_of_year": 2020, "state_measured_at": "2020-09-01",
                "soil_source": "laboratory"}
        self.ознаки_сезонів = {}
        self.рядки = []

    def сезони_поля(self, поле):
        return ()


def контекст(ціль_суха=True, peer_сухі=False, культура=КУЛЬТУРА,
             поля=None, точки_полів=None):
    точки = {ЦІЛЬ_ПОЛЕ: ТОЧКА_СУХА if ціль_суха else ТОЧКА_ВОЛОГА}
    for поле in (поля or PEER_ПОЛЯ):
        точки[поле] = ТОЧКА_СУХА if peer_сухі else ТОЧКА_ВОЛОГА
    точки.update(точки_полів or {})
    return Контекст(точки, культура)


def ціль(культура=КУЛЬТУРА):
    return {"field": ЦІЛЬ_ПОЛЕ, "crop": культура, "season": СЕЗОН,
            "yield_c_ha": 40.0}


def top3_центр(поля):
    """Те саме, що рахує `фронтир.центри`: медіана трьох найвищих, у т/га."""
    верхівка = sorted((float(в) for в in поля.values()), reverse=True)[:3]
    return round(st.median(верхівка) / 10.0, 4) if len(верхівка) == 3 else None


def склад(полів=4, доведений=True, поля=None, центр=None):
    """Склад peer-полів зі ЗБЕРЕЖЕНИМ центром, бо саме він доводить трійку.

    Без збереженого `top3_center_t_ha` компаратор не має проти чого звіряти
    трійку й лишається невстановленим — так і має бути.
    """
    поля = dict(поля) if поля else {
        поле: 60.0 + і for і, поле in enumerate(PEER_ПОЛЯ[:полів])}
    збережений = центр if центр is not None else top3_центр(поля)
    тожсамість = {"centers_match": bool(доведений),
                  "reproduced_peer_field_count": len(поля),
                  "stored_centers_t_ha": {"top3_center_t_ha": збережений},
                  "mismatches": {} if доведений else {"top3_center_t_ha": 1}}
    return А.Склад(поля, тожсамість, 3, "SAME_SEASON_HIGH_SIMILARITY",
                   "QUALIFIED_SAME_SEASON_EMPIRICAL")


def ворота(пускає=True):
    return А.ВоротаЕталона(
        status="REFERENCE_ESTABLISHED" if пускає else "REFERENCE_DIAGNOSTIC_ONLY",
        money_eligible=пускає, shortfall_money_ready=пускає,
        evidence_state="QUALIFIED_SAME_SEASON_EMPIRICAL")


# ── СИНТЕТИЧНИЙ ЗАПИС P1 ──────────────────────────────────────────────────

def запис_p1(недобір=1.5, еталон=6.0, частка=0.40, культура=КУЛЬТУРА,
             переносність=E.TransferabilityState.ACCEPTABLE_TRANSFER,
             придатний=True, claim="SYN::effect", експозиція="SYN::exposure",
             причина=None):
    """Рівно та форма, яку віддає `вихід.оцінка_цілі` — без зайвого."""
    водний = {
        "cause_id": "cause.water_stress", "legacy_code": "П3",
        "semantic_type": "CAUSE", "mechanism_role": М.РОЛЬ_ПРИЧИНА,
        "grain": "FIELD_CROP_YEAR",
        # Дзеркалимо payload P1: ідентичність цілі стоїть у КОЖНОМУ рядку.
        "field": ЦІЛЬ_ПОЛЕ, "crop": культура, "season": СЕЗОН,
        "effect_claim_id": claim, "exposure_claim_id": експозиція,
        "effect_state": E.EffectEvidenceClass.TRANSFERRED_EXTERNAL,
        "evidence_strength": E.EvidenceStrength.LOW,
        "transferability_state": переносність,
        "effect_estimate": None if частка is None else round(частка * еталон, 4),
        "effect_range": None, "effect_unit": "t/ha",
        "attribution_eligible": придатний,
        "not_eligible_reason": (None if придатний
                                else (причина or "STATE_NOT_PRESENT")),
        "effect_refusal_reason": None, "effect_refusal_explained": None,
        "observed_indicators": {}, "detection_thresholds": [],
        "diagnostic_signals": [], "alternative_explanations": [],
        "missing_inputs": [], "inputs_used": [], "root_claims": [],
        "indicator_origins": {}, "notes": [], "money_booked_here": False,
        "effects_normalised_to_shortfall": False,
        "is_local_measurement": False, "state_assessment": О.СТАН_ВИРАЖЕНИЙ,
        "finding_state": E.FindingState.PRESENT,
        "data_state": E.DataState.AVAILABLE, "missing_reason": None,
        "origin_type": E.OriginType.DERIVED_CALCULATION,
        "temporal_state": E.TemporalState.CURRENT_BY_RULE,
        "causal_path": ["indicator.critical_phase_precipitation",
                        "exposure.critical_phase_water_deficit",
                        "cause.water_stress"],
        "cascade_upstream": [], "cascade_downstream": [],
        "effect_scope": E.EffectScope.DIRECT,
        "semantic_type_source": "canonical_registry",
        "provenance": {
            "method_version": "cause-engine/p1/1.0.0",
            "critical_phase_seam_version": "critical-phase-seam/p1/1.0.0",
            # Провенанс дзеркалить справжній P1: без `water_method_id`
            # звірка P1↔P2 падала б на кожному тесті, і то справедливо.
            "external_effect": {"numeric_effect": частка,
                                "water_method_id": З.МЕТОД_ВОДИ,
                                "et_ratio_scope": З.ОБЛАСТЬ_ВІДНОШЕННЯ,
                                "effect_source": {
                                    "source_id":
                                        "FAO_33_DOORENBOS_KASSAM_1979"}},
        },
    }
    return {
        "schema": ПВ.СХЕМА, "canonical_field_id": ЦІЛЬ_ПОЛЕ,
        "crop": культура, "season": СЕЗОН,
        "physical_shortfall": {
            "central_t_ha": недобір, "low_t_ha": недобір,
            "high_t_ha": недобір, "actual_t_ha": еталон - недобір,
            "reference_t_ha": еталон,
            "reference_status": "REFERENCE_ESTABLISHED",
            "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
            "reference_profile_id": "SYN::profile",
            "data_snapshot_id": "SYN", "source_schema": "SYN",
            "recomputed_by_cause_engine": False},
        "cause_assessments": [водний],
        "cascade_edges": [], "unexplained": {"state": "SYN"},
        "money_present": False, "currency_present": False,
    }


def розклад(**зміни):
    """Атрибуція одного синтетичного поле-року з керованими входами.

    `частка` за замовчуванням БЕРЕТЬСЯ З КОДУ, а не вигадується: P1 і P2
    мусять бачити те саме число. Явну частку передають лише ті тести, де
    розходження або відсутність числа і є предметом перевірки.
    """
    if "запис" not in зміни and "частка" not in зміни:
        зміни["частка"] = обчислена_частка(
            зміни.get("ціль_суха", True), зміни.get("культура", КУЛЬТУРА))
    з = зміни.pop("запис", None) or запис_p1(
        **{к: v for к, v in зміни.items()
           if к in ("недобір", "еталон", "частка", "культура",
                    "переносність", "придатний", "claim", "експозиція",
                    "причина")})
    к = зміни.pop("контекст", None) or контекст(
        ціль_суха=зміни.pop("ціль_суха", True),
        peer_сухі=зміни.pop("peer_сухі", False),
        культура=з["crop"])
    return А.атрибуція_цілі(
        з, к, зміни.pop("згорток", None) or згорток(),
        зміни.pop("склад", None) or склад(зміни.pop("полів", 4)),
        ціль(з["crop"]), зміни.pop("ворота", None) or ворота(),
        {ЦІЛЬ_ПОЛЕ: "поле бази №1"})


_КЕШ_ЧАСТКИ = {}


def обчислена_частка(ціль_суха=True, культура=КУЛЬТУРА):
    """Частка води ЦІЛІ так, як її порахує P2 — тим самим кодом.

    Інакше стенд оголошував би одне число, а рантайм бачив інше, і звірка
    `p1_p2_water_consistency` падала б на кожному тесті. Саме для цього
    вона й стоїть.
    """
    ключ = (bool(ціль_суха), культура)
    if ключ not in _КЕШ_ЧАСТКИ:
        к = Контекст({ЦІЛЬ_ПОЛЕ: ТОЧКА_СУХА if ціль_суха else ТОЧКА_ВОЛОГА},
                     культура)
        в = А.вода_поля(к, згорток(), ЦІЛЬ_ПОЛЕ, культура, СЕЗОН)
        _КЕШ_ЧАСТКИ[ключ] = в.fraction
    return _КЕШ_ЧАСТКИ[ключ]


def водний(р):
    return next(а for а in р["attributions"]
                if а["cause_id"] == "cause.water_stress")


# ── 1–2 · ЩО P2 СПОЖИВАЄ І ЧОГО НЕ ПЕРЕРАХОВУЄ ────────────────────────────

class СпоживанняБезПерерахунку(unittest.TestCase):

    def test_01_недобір_споживається_і_не_перераховується(self):
        р = розклад(недобір=1.5, еталон=6.0)
        self.assertEqual(р["physical_shortfall_t_ha"], 1.5)
        self.assertFalse(р["shortfall_recomputed_here"])
        self.assertFalse(р["reference_rebuilt_here"])
        self.assertTrue(А.специфікація()[
            "yield_gap_consumed_never_recalculated"])
        # Інше число конверта дає інший розклад — отже конверт справді вхід.
        інший = розклад(недобір=3.0, еталон=6.0)
        self.assertEqual(інший["physical_shortfall_t_ha"], 3.0)
        # Жоден модуль атрибуції не імпортує рушія еталона: склад приходить.
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "атрибуція.py"
                   ).read_text(encoding="utf-8")
        for рядок in джерело.splitlines():
            голий = рядок.strip()
            if голий.startswith(("import ", "from ")):
                self.assertNotIn("еталон", голий)

    def test_02_склад_peer_полів_споживається_а_не_вибирається(self):
        свій = склад(4)
        р = розклад(склад=свій)
        членство = р["reference_peer_membership"]
        self.assertEqual(членство["peer_field_count"], 4)
        self.assertTrue(членство["membership_replay_consistent"])
        комп = водний(р)["peer_comparator"]
        self.assertEqual(комп["qualifying_peer_pool_count"], 4)
        self.assertEqual(комп["reference_frontier_member_count"], 3)
        self.assertFalse(комп["synthetic_peer_created"])
        self.assertFalse(комп["second_peer_cohort_created"])
        self.assertFalse(комп["reference_rebuilt_by_p2"])
        # Інший склад → інший пул. P2 його не «виправляє» під себе.
        менший = розклад(склад=склад(3))
        self.assertEqual(водний(менший)["peer_comparator"][
            "qualifying_peer_pool_count"], 3)
        # Склад, тожсамість якого НЕ доведена, до бронювання не пускається.
        не_доведений = розклад(склад=А.Склад(
            {п: 60.0 for п in PEER_ПОЛЯ},
            {"centers_match": False, "mismatches": {"top3_center_t_ha": 1}}, 3))
        # Причина названа конкретно: центр не відтворюється, отже це не та
        # сукупність, на якій стоїть еталон.
        self.assertEqual(водний(не_доведений)["attribution_reason"],
                         А.ФРОНТИР_НЕ_ЗБІГСЯ)
        self.assertEqual(водний(не_доведений)["booked_physical_loss_t_ha"], 0)


# ── 3–5 · ВОДА · ДИФЕРЕНЦІАЛ, А НЕ АБСОЛЮТ ────────────────────────────────

class ВодаДиференціалом(unittest.TestCase):

    def test_03_абсолютна_водна_втрата_напряму_не_бронюється(self):
        """Ціль і peer-поля під ОДНАКОВИМ стресом → бронь нуль, хоч абсолют великий."""
        р = розклад(недобір=1.5, еталон=6.0,
                    ціль_суха=True, peer_сухі=True)
        а = водний(р)
        self.assertGreater(а["raw_absolute_effect_t_ha"], 0)
        self.assertIsNotNone(а["reference_peer_effect_t_ha"])
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(а["attribution_reason"], А.БЕЗ_НАДЛИШКУ)
        self.assertFalse(а["absolute_effect_booked_directly"])
        self.assertFalse(А.специфікація()[
            "absolute_water_effect_booked_directly"])
        self.assertEqual(р["attributed_total_t_ha"], 0)
        self.assertEqual(р["unattributed_t_ha"], 1.5)

    def test_04_водна_атрибуція_диференціальна_до_peer_полів_сезону(self):
        """Та сама ціль проти вологих і проти сухих peer-полів дає різне."""
        проти_вологих = розклад(ціль_суха=True, peer_сухі=False)
        проти_сухих = розклад(ціль_суха=True, peer_сухі=True)
        а1, а2 = водний(проти_вологих), водний(проти_сухих)
        self.assertEqual(а1["raw_absolute_effect_t_ha"],
                         а2["raw_absolute_effect_t_ha"])
        self.assertLess(а1["reference_peer_effect_t_ha"],
                        а2["reference_peer_effect_t_ha"])
        self.assertGreater(а1["raw_modelled_water_pressure_t_ha"] or 0,
                           а2["raw_modelled_water_pressure_t_ha"] or 0)
        self.assertEqual(а1["attribution_state"], А.ЗАБРОНОВАНО)
        self.assertEqual(а2["attribution_state"], А.НЕ_ЗАБРОНОВАНО)
        правило = А.специфікація()["water_attribution_rule"]
        self.assertIn("Yobs_j / (1 - f_j)", правило)
        self.assertIn("median(penalty_1..3)", правило)
        self.assertFalse(А.специфікація()[
            "peer_observed_yield_used_as_the_multiplier"])
        self.assertFalse(А.специфікація()["synthetic_peer_created"])
        self.assertFalse(А.специфікація()[
            "whole_season_precipitation_over_et0_used"])

    def test_05_брак_водного_доказу_peer_полів_не_є_нулем(self):
        """Peer-поля без вікна фази з медіани ВИПАДАЮТЬ, а не стають нулем."""
        к = контекст(ціль_суха=True, peer_сухі=True)
        # У двох peer-полів забираємо погоду сезону: доказу немає.
        for поле in PEER_ПОЛЯ[:2]:
            к.погода.pop((поле, КУЛЬТУРА, СЕЗОН))
        р = розклад(контекст=к, ціль_суха=True, peer_сухі=True)
        комп = водний(р)["peer_comparator"]
        self.assertEqual(комп["qualifying_peer_pool_count"], 4)
        self.assertEqual(комп["reference_frontier_member_count"], 3)
        # Одне з прибраних полів входить у трійку фронтира → 2 з 3.
        self.assertEqual(комп["reference_frontier_water_evidence_usable"], 2)
        self.assertEqual(комп["reference_frontier_water_evidence_missing"], 1)
        self.assertFalse(комп["missing_peer_water_evidence_treated_as_zero"])
        self.assertFalse(комп[
            "frontier_member_substituted_by_a_lower_yield_peer"])
        # Неповна трійка → компаратор діагностичний, бронь нуль.
        self.assertEqual(комп["comparator_state"], А.КОМПАРАТОР_ДІАГНОСТИКА)
        self.assertEqual(водний(р)["attribution_reason"],
                         А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)
        self.assertEqual(водний(р)["booked_physical_loss_t_ha"], 0)
        # Коли придатних немає ЖОДНОГО — перекриття лишається нерозведеним.
        порожній = контекст(ціль_суха=True)
        for поле in PEER_ПОЛЯ:
            порожній.погода.pop((поле, КУЛЬТУРА, СЕЗОН))
        р2 = розклад(контекст=порожній)
        self.assertEqual(
            водний(р2)["attribution_reason"],
            "NO_FRONTIER_MEMBER_HAS_USABLE_CRITICAL_PHASE_WATER_EVIDENCE")
        self.assertEqual(водний(р2)["overlap_state"],
                         ЛЕД.OverlapState.OVERLAP_PRESENT)
        self.assertFalse(А.специфікація()[
            "missing_peer_water_evidence_treated_as_zero"])

    def test_культура_без_джерела_ky_у_peer_медіану_не_входить(self):
        """Ріпак: Ky без джерела — ні цілі, ні peer-полям числа не дає."""
        р = розклад(культура=БЕЗ_ДЖЕРЕЛА, частка=None)
        self.assertEqual(водний(р)["attribution_reason"], А.БЕЗ_ЧИСЛА)
        self.assertEqual(водний(р)["booked_physical_loss_t_ha"], 0)


# ── 6–8 · ПЕРЕТИН І ПОДВІЙНИЙ РАХУНОК ─────────────────────────────────────

class ПеретинІДубль(unittest.TestCase):

    def test_06_п5_другої_водної_броні_не_створює(self):
        з = запис_p1(частка=обчислена_частка(True))
        підтримка = dict(з["cause_assessments"][0])
        підтримка.update({"legacy_code": "П5",
                          "effect_claim_id": "SYN::effect::П5",
                          "attribution_eligible": False,
                          "not_eligible_reason":
                              "SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY",
                          "effect_estimate": None})
        з["cause_assessments"] = [з["cause_assessments"][0], підтримка]
        р = розклад(запис=з)
        водні = [а for а in р["attributions"]
                 if а["cause_id"] == "cause.water_stress"]
        self.assertEqual(len(водні), 2)
        забронь = [а for а in водні if а["booked_physical_loss_t_ha"] > 0]
        self.assertEqual(len(забронь), 1)
        п5 = next(а for а in водні if а["legacy_code"] == "П5")
        self.assertEqual(п5["attribution_reason"], А.ПІДТРИМУВАЛЬНИЙ)
        self.assertEqual(п5["booked_physical_loss_t_ha"], 0)
        м5, = М.за_legacy("П5")
        self.assertFalse(м5.первинний)

    def test_07_та_сама_claim_ефекту_двічі_не_бронюється(self):
        з = запис_p1(частка=обчислена_частка(True))
        дубль = dict(з["cause_assessments"][0])
        з["cause_assessments"] = [з["cause_assessments"][0], дубль]
        р = розклад(запис=з)
        забронь = [а for а in р["attributions"]
                   if а["attribution_state"] == А.ЗАБРОНОВАНО]
        self.assertEqual(len(забронь), 1)
        відсіяний = next(а for а in р["attributions"]
                         if а["attribution_reason"] == А.ДУБЛЬ_CLAIM)
        self.assertEqual(відсіяний["booked_physical_loss_t_ha"], 0)
        self.assertEqual(відсіяний["overlap_state"],
                         ЛЕД.OverlapState.OVERLAP_PRESENT)
        self.assertFalse(А.специфікація()[
            "duplicate_effect_claim_can_book_twice"])

    def test_08_нерозведений_каскад_двічі_не_рахується(self):
        """Інша числова причина без оцінки перетину бронювати не може."""
        з = запис_p1(частка=обчислена_частка(True))
        інша = dict(з["cause_assessments"][0])
        інша.update({"cause_id": "cause.soil_acidity_constraint",
                     "legacy_code": "Г1",
                     "effect_claim_id": "SYN::effect::Г1",
                     "effect_estimate": 0.9,
                     "causal_path": ["indicator.ph_kcl", "state.soil_acidity",
                                     "cause.soil_acidity_constraint"]})
        з["cause_assessments"] = [з["cause_assessments"][0], інша]
        р = розклад(запис=з)
        г1 = next(а for а in р["attributions"] if а["legacy_code"] == "Г1")
        self.assertEqual(г1["attribution_reason"], А.ПЕРЕТИН_НЕ_РОЗВЕДЕНИЙ)
        self.assertEqual(г1["overlap_state"], ЛЕД.OverlapState.UNRESOLVED)
        self.assertEqual(г1["booked_physical_loss_t_ha"], 0)
        self.assertTrue(А.специфікація()[
            "unresolved_overlap_stays_unattributed"])
        # І тожсамість усе одно тримається.
        self.assertTrue(р["identity_check"]["holds"])


# ── 9–11 · ЗАКОН КОНВЕРТА ─────────────────────────────────────────────────

class ЗаконКонверта(unittest.TestCase):

    def test_09_сума_приписаного_не_перевищує_недобору(self):
        # Диференціал умисно більший за конверт: 0,9 × 6,0 = 5,4 проти 0,5.
        р = розклад(недобір=0.5, еталон=6.0, ціль_суха=True)
        а = водний(р)
        self.assertGreater(а["raw_attribution_t_ha"], 0.5)
        self.assertLessEqual(а["booked_physical_loss_t_ha"], 0.5 + А.ДОПУСК_Т_ГА)
        self.assertLessEqual(р["attributed_total_t_ha"],
                             р["physical_shortfall_t_ha"] + А.ДОПУСК_Т_ГА)
        self.assertTrue(р["capped_by_envelope"])
        self.assertTrue(а["capped_by_envelope"])

    def test_10_неприписане_невідʼємне(self):
        for недобір, частка in ((0.0, 0.4), (0.5, 0.95), (1.5, 0.4),
                                (5.0, 0.1), (1.5, None)):
            р = розклад(недобір=недобір, частка=частка)
            self.assertGreaterEqual(р["unattributed_t_ha"], -А.ДОПУСК_Т_ГА,
                                    (недобір, частка))
            self.assertGreaterEqual(р["attributed_total_t_ha"], 0,
                                    (недобір, частка))

    def test_11_приписане_плюс_неприписане_дорівнює_недобору(self):
        for недобір in (0.0, 0.01, 0.5, 1.5, 7.19):
            for частка in (None, 0.05, 0.4, 0.95):
                р = розклад(недобір=недобір, частка=частка)
                т = р["identity_check"]
                self.assertTrue(т["holds"], (недобір, частка, т))
                self.assertAlmostEqual(
                    р["attributed_total_t_ha"] + р["unattributed_t_ha"],
                    р["physical_shortfall_t_ha"], places=9)


# ── 12–14 · НОРМАЛІЗАЦІЇ ВГОРУ НЕ ІСНУЄ ───────────────────────────────────

class ЛишеВниз(unittest.TestCase):

    def test_12_сира_оцінка_причини_не_збільшується(self):
        # Недобір ВЕЛИКИЙ, диференціал малий: бронь лишається малою.
        р = розклад(недобір=5.0, еталон=6.0, ціль_суха=True)
        а = водний(р)
        self.assertLessEqual(а["booked_physical_loss_t_ha"],
                             а["raw_attribution_t_ha"] + А.ДОПУСК_Т_ГА)
        self.assertLess(а["booked_physical_loss_t_ha"], 5.0)
        self.assertEqual(а["cap_factor"], 1.0)
        self.assertFalse(а["capped_by_envelope"])
        # Бронь дорівнює СИРІЙ претензії — її не підняли до недобору.
        self.assertAlmostEqual(а["booked_physical_loss_t_ha"],
                               а["raw_attribution_t_ha"], places=9)
        self.assertLess(а["booked_physical_loss_t_ha"],
                        р["physical_shortfall_t_ha"])
        self.assertGreater(р["unattributed_t_ha"], 0)

    def test_13_коефіцієнт_обрізання_не_більший_за_одиницю(self):
        р = розклад(недобір=0.5, еталон=6.0)
        self.assertIsNotNone(р["envelope_cap_factor"])
        self.assertGreater(р["envelope_cap_factor"], 0)
        self.assertLess(р["envelope_cap_factor"], 1.0)
        # Там, де обрізати нема чого, коефіцієнта обрізання немає.
        малий = розклад(недобір=5.0, еталон=6.0)
        self.assertIsNone(малий["envelope_cap_factor"])
        self.assertFalse(малий["capped_by_envelope"])

    def test_14_нормалізації_вгору_не_існує(self):
        """Недобір 7 т/га й крихітний диференціал не роздувають причину."""
        р = розклад(недобір=7.19, еталон=10.35, ціль_суха=True)
        а = водний(р)
        self.assertLess(а["booked_physical_loss_t_ha"], 7.19)
        self.assertEqual(а["booked_physical_loss_t_ha"],
                         а["raw_attribution_t_ha"])
        self.assertFalse(р["upward_normalisation_applied"])
        self.assertFalse(А.специфікація()["upward_normalisation_exists"])
        self.assertTrue(А.специфікація()["downward_reconciliation_only"])
        self.assertEqual(р["causes_invented_to_close_arithmetic"], 0)


# ── 15–16 · ПОРОЖНІЙ КОНВЕРТ І ПЕРЕВИЩЕННЯ ────────────────────────────────

class ПорожнійКонверт(unittest.TestCase):

    def test_15_нульовий_недобір_нічого_не_бронює(self):
        р = розклад(недобір=0.0, еталон=6.0, ціль_суха=True)
        self.assertEqual(р["attributed_total_t_ha"], 0)
        self.assertEqual(р["unattributed_t_ha"], 0)
        self.assertEqual(р["envelope_state"], "ZERO_ENVELOPE")
        а = водний(р)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        # Тиск є, недобору немає: рядок зветься ТИСКОМ БЕЗ НЕДОБОРУ, а
        # внесок у недобір дорівнює нулю.
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0)
        self.assertEqual(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertEqual(а["attribution_reason"], А.ТИСК_БЕЗ_НЕДОБОРУ)
        self.assertEqual(а["money_exclusion_reason"], А.ПОРОЖНІЙ_КОНВЕРТ)
        self.assertTrue(А.специфікація()["zero_envelope_books_nothing"])

    def test_16_перевищення_не_стає_відʼємною_втратою(self):
        р = розклад(недобір=0.0, еталон=6.0, ціль_суха=True)
        self.assertGreaterEqual(р["attributed_total_t_ha"], 0)
        self.assertGreaterEqual(р["unattributed_t_ha"], 0)
        self.assertEqual(р["attributed_total_t_ha"], 0)
        self.assertFalse(А.специфікація()[
            "outperformance_becomes_negative_loss"])
        for а in р["attributions"]:
            self.assertGreaterEqual(а["booked_physical_loss_t_ha"], 0)


# ── 17–19 · ЩО НЕ СТАЄ ПРИЧИНОЮ НІКОЛИ ────────────────────────────────────

class МежіПричинності(unittest.TestCase):

    def _з_механізмом(self, legacy_code, cause_id, роль, оцінка=1.0,
                      придатний=False, причина="STATE_NOT_PRESENT"):
        з = запис_p1()
        рядок = dict(з["cause_assessments"][0])
        рядок.update({"legacy_code": legacy_code, "cause_id": cause_id,
                      "mechanism_role": роль, "effect_estimate": оцінка,
                      "effect_claim_id": "SYN::%s" % legacy_code,
                      "attribution_eligible": придатний,
                      "not_eligible_reason": None if придатний else причина})
        з["cause_assessments"] = [рядок]
        return розклад(запис=з)

    def test_17_сигнали_t1_t2_не_приписують(self):
        for код, ід in (("Т1", "signal.crop_field_mismatch"),
                        ("Т2", "signal.crop_massif_underperformance")):
            р = self._з_механізмом(код, ід, М.РОЛЬ_СИГНАЛ, оцінка=2.0,
                                   придатний=True)
            а = р["attributions"][0]
            self.assertEqual(а["attribution_reason"], А.НЕ_ПРИЧИНА, код)
            self.assertEqual(а["booked_physical_loss_t_ha"], 0, код)
            self.assertEqual(р["attributed_total_t_ha"], 0, код)

    def test_18_g2_азотною_втратою_не_стає(self):
        р = self._з_механізмом("Г2", "violation.nitrogen_rate_rule",
                               М.РОЛЬ_ПОКАЗНИК, оцінка=1.2, придатний=True)
        а = р["attributions"][0]
        self.assertEqual(а["attribution_reason"], А.НЕ_ПРИЧИНА)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertNotIn("cause.nitrogen_limitation", str(р))
        м, = М.за_legacy("Г2")
        self.assertNotIn("cause.nitrogen_limitation", м.шлях)

    def test_19_невідоме_числове_значення_лишається_неприписаним(self):
        р = розклад(частка=None)
        а = водний(р)
        self.assertIsNone(а["raw_absolute_effect_t_ha"])
        self.assertEqual(а["attribution_reason"], А.БЕЗ_ЧИСЛА)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(р["unattributed_t_ha"], р["physical_shortfall_t_ha"])

    def test_діагностичний_еталон_нічого_не_бронює(self):
        """Екран 03 сказав «не для грошей» — P2 цих воріт не відкриває."""
        р = розклад(ціль_суха=True, ворота=ворота(пускає=False))
        а = водний(р)
        self.assertGreater(а["differential_effect_t_ha"], 0)
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        self.assertEqual(а["attribution_reason"], А.ЕТАЛОН_НЕ_ГОТОВИЙ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(р["attributed_total_t_ha"], 0)
        self.assertFalse(р["reference_gate"]["permits_physical_booking"])
        self.assertFalse(р["reference_gate"]["gate_weakened_by_p2"])
        self.assertTrue(А.специфікація()["diagnostic_reference_books_nothing"])


# ── 20–22 · ГРОШІ, LEGACY, СТАРІ ПРАВИЛА ──────────────────────────────────

class ЧистотаВиходу(unittest.TestCase):

    def test_20_гривень_і_валюти_у_виході_p2_немає(self):
        import re
        р = розклад()
        текст = str(р)
        self.assertFalse(р["money_present"])
        self.assertFalse(р["currency_present"])
        for слово in ("грн", "UAH", "EUR", "currency_amount", "money_amount",
                      "price", "ціна"):
            self.assertIsNone(re.search(r"\b%s\b" % слово, текст), слово)
        for а in р["attributions"]:
            self.assertIn(а.get("booked_physical_loss_t_ha"), (0, 0.0)
                          if а["attribution_state"] != А.ЗАБРОНОВАНО
                          else (а["booked_physical_loss_t_ha"],))
            self.assertFalse(а["provenance"]["money_booked_here"])
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "атрибуція.py"
                   ).read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bгрн\b", джерело))
        self.assertNotIn("ціна_", джерело)
        self.assertFalse(А.специфікація()["money_present"])

    def test_21_legacy_атрибуція_сил_лишається_ізольованою(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in sorted(тека.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            for рядок in текст.splitlines():
                голий = рядок.strip()
                if голий.startswith(("import ", "from ")):
                    for заборонене in ("атрибуція_сил", "причини",
                                       "механізми_legacy"):
                        self.assertNotIn(заборонене, голий,
                                         (файл.name, голий))
            self.assertNotIn("розподілити_без_залишку", текст, файл.name)
            self.assertNotIn("три_сили", текст, файл.name)

    def test_22_старий_компаратор_вісімдесяти_відсотків_відсутній(self):
        р = розклад()
        self.assertEqual(р["reference_basis"], "EMPIRICAL_LOCAL_PEER_FRONTIER")
        текст = str(р)
        self.assertNotIn("0.8_of_potential", текст)
        self.assertNotIn("exploitable_80", текст)
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "атрибуція.py"
                   ).read_text(encoding="utf-8")
        self.assertNotIn("досяжна_частка_потенціалу", джерело)
        self.assertNotIn("0.8 *", джерело)


# ── 23–24 · СУСІДНІ НАБОРИ ЛИШАЮТЬСЯ ЗЕЛЕНИМИ ────────────────────────────

class СусідніНабори(unittest.TestCase):
    """Тести P1 і еталона запускаються своїми файлами; тут — межа контракту.

    Повний прогін обох наборів у цьому файлі подвоїв би час без нового
    доказу. Натомість стережеться те, що P2 могла б зламати в них МОВЧКИ:
    контракт конверта й незмінність специфікацій, які P2 споживає.
    """

    def test_23_контракт_конверта_причинного_рушія_не_змінився(self):
        self.assertEqual(ПВх.ПОЛЯ_КОНВЕРТА, (
            "actual_t_ha", "reference_central_t_ha",
            "canonical_reference_t_ha",
            "physical_shortfall_central_t_ha",
            "physical_shortfall_low_t_ha", "physical_shortfall_high_t_ha",
            "outperformance_t_ha", "reference_status", "reference_basis",
            "local_empirical_evidence_state", "empirical_frontier_state",
            "comparability_class", "qualifying_peer_fields",
            "reference_method_version", "reference_profile_id",
            "reference_profile_version", "data_snapshot_id"))
        спец = О.специфікація()
        self.assertTrue(спец["water_detected_inside_critical_phase"])
        self.assertEqual(спец["water_effect_multiplier_scope"],
                         "WHOLE_SEASON")
        self.assertEqual(sorted(спец["causes_with_a_numeric_effect_path"]),
                         ["cause.water_stress"])
        self.assertEqual(
            sorted(А.специфікація()["causes_with_a_numeric_attribution_path"]),
            ["cause.water_stress"])

    def test_24_p2_не_чіпає_рушія_еталона_й_екрана_02(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in sorted(тека.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            self.assertNotIn("screen_02", текст, файл.name)
            self.assertNotIn("app.core.еталон", текст.replace(
                "app/core/еталон", ""), файл.name)
        # Шар еталона лишається на місці й незмінним для P2: вона його
        # ЧИТАЄ прогоном, а не імпортує методом.
        # Рушій живе в ядрі (B2); на старому місці — перехід.
        прогін = (КОРІНЬ / "app" / "core" / "рушій" / "атрибуція_p2.py").read_text(
            encoding="utf-8")
        self.assertIn("from app.core.еталон import рушій", прогін)
        self.assertIn("пул_локального_робочого_сезону", прогін)
        self.assertNotIn("побудувати(", прогін)


class ФронтирЕталона(unittest.TestCase):
    """§8 · компаратор води — це ТРИ поля еталона, а не весь придатний пул."""

    # Пул із шести полів: трійка фронтира ВОЛОГА, решта СУХА. Якби медіана
    # бралась по всьому пулу, вона стала б високою й з'їла б диференціал.
    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0,
           "SYN-D": 80.0, "SYN-E": 75.0, "SYN-F": 70.0}
    ТРІЙКА = ("SYN-A", "SYN-B", "SYN-C")
    РЕШТА = ("SYN-D", "SYN-E", "SYN-F")

    def _стенд(self, трійка_суха=False, решта_суха=True, без_доказу=(),
               центр=None):  # частка береться з коду
        точки = {}
        for поле in self.ТРІЙКА:
            точки[поле] = ТОЧКА_СУХА if трійка_суха else ТОЧКА_ВОЛОГА
        for поле in self.РЕШТА:
            точки[поле] = ТОЧКА_СУХА if решта_суха else ТОЧКА_ВОЛОГА
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів=точки)
        # Забираємо погоду сезону названим полям: водного доказу немає.
        for поле in без_доказу:
            к.погода.pop((поле, КУЛЬТУРА, СЕЗОН), None)
        с = склад(поля=self.ПУЛ, центр=центр)
        return розклад(контекст=к, склад=с, недобір=1.5, еталон=6.0)

    def test_01_фронтир_це_три_найврожайніші_поля_пулу(self):
        с = склад(поля=self.ПУЛ)
        фронтир = с.фронтир()
        self.assertEqual([поле for поле, _ in фронтир], list(self.ТРІЙКА))
        self.assertEqual([в for _, в in фронтир], [95.0, 92.0, 90.0])
        self.assertEqual(len(с.поля), 6)
        # І саме їхня медіана дає збережений `top3_center`.
        self.assertEqual(top3_центр(self.ПУЛ), 9.2)
        self.assertEqual(с.тожсамість["stored_centers_t_ha"][
            "top3_center_t_ha"], 9.2)

    def test_02_члени_компаратора_це_саме_ті_три_поля(self):
        р = self._стенд()
        комп = водний(р)["peer_comparator"]
        self.assertEqual(комп["reference_frontier_member_count"], 3)
        self.assertEqual(комп["reference_frontier_members"],
                         list(self.ТРІЙКА))
        self.assertEqual(комп["reference_frontier_yields_c_ha"],
                         [95.0, 92.0, 90.0])
        self.assertEqual(комп["qualifying_peer_pool_count"], 6)
        self.assertEqual(комп["aggregation_rule"], А.ПРАВИЛО_ФРОНТИРА)
        # Реплей центру доводить, що це та сукупність, на якій стоїть еталон.
        self.assertTrue(комп["top3_center_replay"]["replays"])
        self.assertEqual(комп["top3_center_replay"][
            "reproduced_top3_center_t_ha"], 9.2)
        self.assertFalse(А.специфікація()["qualifying_pool_median_used"])

    def test_03_поля_поза_трійкою_на_частку_не_впливають(self):
        """Та сама трійка, протилежна решта пулу → та сама peer-частка."""
        решта_суха = self._стенд(решта_суха=True)
        решта_вологa = self._стенд(решта_суха=False)
        а1, а2 = водний(решта_суха), водний(решта_вологa)
        self.assertEqual(
            а1["peer_comparator"]["reference_frontier_water_effect_fractions"],
            а2["peer_comparator"]["reference_frontier_water_effect_fractions"])
        self.assertEqual(а1["peer_comparator"]["diagnostic_water_effect_t_ha"],
                         а2["peer_comparator"]["diagnostic_water_effect_t_ha"])
        self.assertEqual(а1["raw_modelled_water_pressure_t_ha"],
                         а2["raw_modelled_water_pressure_t_ha"])
        self.assertEqual(а1["booked_physical_loss_t_ha"],
                         а2["booked_physical_loss_t_ha"])
        # А зміна САМОЇ трійки число рухає — отже вона справді його задає.
        трійка_суха = self._стенд(трійка_суха=True)
        self.assertNotEqual(
            водний(трійка_суха)["peer_comparator"][
                "reference_frontier_water_effect_fractions"],
            а1["peer_comparator"][
                "reference_frontier_water_effect_fractions"])

    def test_04_четверте_поле_не_підміняє_третього(self):
        """У члена трійки немає доказу → peer №4 на його місце НЕ стає."""
        р = self._стенд(без_доказу=("SYN-C",))
        комп = водний(р)["peer_comparator"]
        self.assertEqual(комп["reference_frontier_member_count"], 3)
        self.assertEqual(комп["reference_frontier_members"],
                         list(self.ТРІЙКА))
        self.assertNotIn("SYN-D", комп["reference_frontier_members"])
        self.assertEqual(комп["reference_frontier_water_evidence_usable"], 2)
        self.assertEqual(комп["reference_frontier_water_evidence_missing"], 1)
        self.assertFalse(комп["frontier_member_substituted_by_a_lower_yield_peer"])
        self.assertFalse(А.специфікація()[
            "frontier_member_substitution_allowed"])
        # Частка рахується по двох, що є, і НЕ доповнюється четвертим полем.
        self.assertEqual(len(комп["reference_frontier_water_effect_fractions"]),
                         2)

    def test_05_три_з_трьох_дають_якісний_компаратор(self):
        р = self._стенд()
        комп = водний(р)["peer_comparator"]
        self.assertEqual(комп["reference_frontier_water_evidence_usable"], 3)
        self.assertTrue(комп["reference_frontier_water_evidence_complete"])
        self.assertEqual(комп["comparator_state"], А.КОМПАРАТОР_ЯКІСНИЙ)
        self.assertEqual(водний(р)["attribution_state"], А.ЗАБРОНОВАНО)
        self.assertGreater(водний(р)["booked_physical_loss_t_ha"], 0)

    def test_06_два_з_трьох_канонічної_атрибуції_не_дають(self):
        р = self._стенд(без_доказу=("SYN-C",))
        а = водний(р)
        комп = а["peer_comparator"]
        self.assertEqual(комп["comparator_state"], А.КОМПАРАТОР_ДІАГНОСТИКА)
        self.assertFalse(комп["reference_frontier_water_evidence_complete"])
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        self.assertEqual(а["attribution_reason"], А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)
        self.assertEqual(а["money_exclusion_reason"],
                         А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(р["attributed_total_t_ha"], 0)
        # Диференціал лишається ВИДИМИМ — зникає лише бронь.
        self.assertIsNotNone(а["differential_effect_t_ha"])
        # Один з трьох — так само нічого не бронює.
        один = self._стенд(без_доказу=("SYN-B", "SYN-C"))
        self.assertEqual(водний(один)["attribution_reason"],
                         А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)
        self.assertEqual(водний(один)["booked_physical_loss_t_ha"], 0)
        # Нуль з трьох — перекриття лишається нерозведеним.
        жодного = self._стенд(без_доказу=self.ТРІЙКА)
        self.assertEqual(
            водний(жодного)["attribution_reason"],
            "NO_FRONTIER_MEMBER_HAS_USABLE_CRITICAL_PHASE_WATER_EVIDENCE")
        self.assertEqual(водний(жодного)["peer_comparator"][
            "comparator_state"], А.КОМПАРАТОР_НЕМАЄ)

    def test_07_брак_доказу_трійки_нулем_стресу_не_стає(self):
        """Член трійки без доказу ВИПАДАЄ з медіани, а не входить у неї нулем.

        Трійка свідомо різна: суха, середня й вологa. Тоді медіана не
        симетрична, і підміна відсутнього члена нулем дала б ІНШЕ число —
        саме цю різницю тест і міряє.
        """
        точки = {"SYN-A": ТОЧКА_СУХА, "SYN-B": ТОЧКА_СЕРЕДНЯ,
                 "SYN-C": ТОЧКА_ВОЛОГА}
        к_повний = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                            точки_полів=точки)
        с = склад(поля=self.ПУЛ)
        повний = розклад(контекст=к_повний, склад=с)
        частки = водний(повний)["peer_comparator"][
            "reference_frontier_water_effect_fractions"]
        self.assertEqual(len(частки), 3)
        self.assertEqual(len(set(частки)), 3, частки)
        штрафи = [к["excess_water_penalty_t_ha"] for к in
                  водний(повний)["peer_comparator"][
                      "per_peer_counterfactuals"]]
        self.assertEqual(len(штрафи), 3)
        self.assertAlmostEqual(водний(повний)["peer_comparator"][
            "diagnostic_water_effect_t_ha"], st.median(штрафи), places=6)

        # Прибираємо САМОГО СУХОГО члена трійки.
        к_без = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                         точки_полів=точки)
        к_без.погода.pop(("SYN-A", КУЛЬТУРА, СЕЗОН))
        без_одного = розклад(контекст=к_без, склад=с)
        комп = водний(без_одного)["peer_comparator"]
        лишились = комп["reference_frontier_water_effect_fractions"]
        self.assertEqual(len(лишились), 2)
        штрафи = [к["excess_water_penalty_t_ha"] for к in
                  комп["per_peer_counterfactuals"]]
        self.assertEqual(len(штрафи), 2)
        # Центр — медіана ТИХ, ЩО Є.
        self.assertAlmostEqual(комп["diagnostic_water_effect_t_ha"],
                               st.median(штрафи), places=5)
        # А якби відсутній член увійшов НУЛЕМ, число було б іншим.
        якби_нулем = st.median(sorted(штрафи + [0.0]))
        self.assertNotAlmostEqual(комп["diagnostic_water_effect_t_ha"],
                                  якби_нулем, places=6)
        self.assertFalse(комп["missing_peer_water_evidence_treated_as_zero"])
        # І неповна трійка нічого не бронює.
        self.assertEqual(водний(без_одного)["booked_physical_loss_t_ha"], 0)
        self.assertEqual(водний(без_одного)["attribution_reason"],
                         А.ФРОНТИР_ДОКАЗ_НЕПОВНИЙ)

    def test_08_абсолютна_вода_досі_не_бронюється_напряму(self):
        """Трійка під тим самим стресом, що ціль → бронь нуль при великому абсолюті."""
        р = self._стенд(трійка_суха=True)
        а = водний(р)
        self.assertGreater(а["raw_absolute_effect_t_ha"], 0)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(а["attribution_reason"], А.БЕЗ_НАДЛИШКУ)
        self.assertFalse(а["absolute_effect_booked_directly"])

    def test_09_діагностичний_еталон_досі_бронює_нуль(self):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ТРІЙКА})
        р = розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                    ворота=ворота(пускає=False))
        а = водний(р)
        self.assertGreater(а["differential_effect_t_ha"], 0)
        self.assertEqual(а["attribution_reason"], А.ЕТАЛОН_НЕ_ГОТОВИЙ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertFalse(р["reference_gate"]["gate_weakened_by_p2"])

    def test_10_тожсамість_і_межа_конверта_тримаються_на_фронтирі(self):
        for стенд in ({}, {"трійка_суха": True}, {"без_доказу": ("SYN-C",)},
                      {"без_доказу": self.ТРІЙКА}):
            р = self._стенд(**стенд)
            т = р["identity_check"]
            self.assertTrue(т["holds"], стенд)
            self.assertLessEqual(р["attributed_total_t_ha"],
                                 р["physical_shortfall_t_ha"] + А.ДОПУСК_Т_ГА,
                                 стенд)
            self.assertGreaterEqual(р["unattributed_t_ha"], -А.ДОПУСК_Т_ГА,
                                    стенд)

    def test_11_центр_що_не_відтворюється_компаратора_не_дає(self):
        """Збережений центр не збігся з медіаною трійки — порівнювати нема з чим."""
        р = self._стенд(центр=99.9)
        комп = водний(р)["peer_comparator"]
        self.assertFalse(комп["top3_center_replay"]["replays"])
        self.assertEqual(комп["comparator_state"], А.КОМПАРАТОР_НЕМАЄ)
        self.assertEqual(комп["not_established_reason"], А.ФРОНТИР_НЕ_ЗБІГСЯ)
        self.assertEqual(водний(р)["attribution_reason"],
                         А.ФРОНТИР_НЕ_ЗБІГСЯ)
        self.assertEqual(водний(р)["booked_physical_loss_t_ha"], 0)

    def test_12_п5_і_на_фронтирі_другої_броні_не_створює(self):
        з = запис_p1(частка=обчислена_частка(True))
        підтримка = dict(з["cause_assessments"][0])
        підтримка.update({"legacy_code": "П5",
                          "effect_claim_id": "SYN::effect::П5",
                          "attribution_eligible": False,
                          "not_eligible_reason":
                              "SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY",
                          "effect_estimate": None})
        з["cause_assessments"] = [з["cause_assessments"][0], підтримка]
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ТРІЙКА})
        р = розклад(запис=з, контекст=к, склад=склад(поля=self.ПУЛ))
        водні = [а for а in р["attributions"]
                 if а["cause_id"] == "cause.water_stress"]
        забронь = [а for а in водні if а["booked_physical_loss_t_ha"] > 0]
        self.assertEqual(len(водні), 2)
        self.assertEqual(len(забронь), 1)

    def test_13_реплей_не_зветься_доведеною_тожсамістю(self):
        """§5 · назва чесна: однакові центри тожсамості ІД не доводять."""
        р = self._стенд()
        членство = р["reference_peer_membership"]
        self.assertIn("membership_replay_consistent", членство)
        self.assertNotIn("membership_proven_identical", членство)
        self.assertTrue(членство["membership_replay_consistent"])
        self.assertTrue(членство[
            "qualifying_pool_is_not_the_reference_frontier"])
        self.assertIn("replay", А.специфікація()["membership_replay_check"])
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "атрибуція.py"
                   ).read_text(encoding="utf-8")
        self.assertNotIn("membership_proven_identical", джерело)


class КонтрфактПоPeer(unittest.TestCase):
    """§3 · штраф рахується проти ВЛАСНОЇ бази кожного peer-поля."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0, "SYN-D": 60.0}

    def _стенд(self, точки):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ), точки_полів=точки)
        return розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                       недобір=5.0, еталон=9.2)

    def test_штраф_рахується_від_бази_без_водного_стресу(self):
        """`Yx = Yobs / (1 − f)`, а не від спостереженого врожаю."""
        точки = {"SYN-A": ТОЧКА_СУХА, "SYN-B": ТОЧКА_СЕРЕДНЯ,
                 "SYN-C": ТОЧКА_ВОЛОГА, "SYN-D": ТОЧКА_ВОЛОГА}
        р = self._стенд(точки)
        f_target = обчислена_частка(True)
        комп = водний(р)["peer_comparator"]
        контрфакти = комп["per_peer_counterfactuals"]
        self.assertEqual(len(контрфакти), 3)
        for к in контрфакти:
            f = к["peer_water_loss_fraction"]
            спостережене = к["observed_yield_t_ha"]
            база = к["implied_no_water_baseline_t_ha"]
            # База НЕ дорівнює спостереженому там, де peer сам мав стрес.
            self.assertAlmostEqual(база, спостережене / (1.0 - f), places=6)
            if f > 0:
                self.assertGreater(база, спостережене)
            self.assertAlmostEqual(
                к["excess_water_penalty_t_ha"],
                max(0.0, f_target - f) * база, places=5)
        # Робастний центр — МЕДІАНА трьох штрафів, не середнє й не синтетика.
        штрафи = sorted(к["excess_water_penalty_t_ha"] for к in контрфакти)
        self.assertAlmostEqual(комп["diagnostic_water_effect_t_ha"],
                               штрафи[1], places=5)
        self.assertFalse(комп["synthetic_peer_created"])

    def test_синтетичного_peer_із_двох_полів_не_виникає(self):
        """Медіана врожаю одного поля з медіаною частки іншого не змішується."""
        точки = {"SYN-A": ТОЧКА_СУХА, "SYN-B": ТОЧКА_ВОЛОГА,
                 "SYN-C": ТОЧКА_СЕРЕДНЯ, "SYN-D": ТОЧКА_ВОЛОГА}
        р = self._стенд(точки)
        комп = водний(р)["peer_comparator"]
        контрфакти = комп["per_peer_counterfactuals"]
        # Кожен штраф належить КОНКРЕТНОМУ полю з його власним урожаєм.
        поля = [к["masked_field"] for к in контрфакти]
        self.assertEqual(len(set(поля)), 3)
        врожаї = {к["masked_field"]: к["observed_yield_t_ha"]
                  for к in контрфакти}
        for поле, урожай in врожаї.items():
            self.assertAlmostEqual(урожай, self.ПУЛ[поле] / 10.0, places=6)
        # Жодна база не порахована з чужого врожаю.
        for к in контрфакти:
            self.assertAlmostEqual(
                к["implied_no_water_baseline_t_ha"],
                врожаї[к["masked_field"]] / (1 - к["peer_water_loss_fraction"]),
                places=6)

    def test_частка_поза_нулем_і_одиницею_падає(self):
        with self.assertRaises(E.InvalidEvidenceState):
            А._баланс(1.0, 90.0)
        with self.assertRaises(E.InvalidEvidenceState):
            А._баланс(-0.1, 90.0)
        self.assertIsNone(А._баланс(None, 90.0))
        self.assertIsNone(А._баланс(0.2, None))


class НічияРангуТри(unittest.TestCase):
    """§4 · нічия на відсічці рангу 3 канонічного бронювання не дає мовчки."""

    # Третє й четверте поля мають РІВНИЙ урожай: хто з них у трійці —
    # вирішує алфавіт, а не доказ.
    ПУЛ_НІЧИЯ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0, "SYN-D": 90.0}
    ПУЛ_БЕЗ_НІЧИЄЇ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0,
                      "SYN-D": 80.0}

    def _стенд(self, пул, точки):
        к = контекст(ціль_суха=True, поля=tuple(пул), точки_полів=точки)
        return розклад(контекст=к, склад=склад(поля=пул),
                       недобір=5.0, еталон=9.2)

    def test_нічия_виявляється_і_оголошується(self):
        точки = {п: ТОЧКА_ВОЛОГА for п in self.ПУЛ_НІЧИЯ}
        р = self._стенд(self.ПУЛ_НІЧИЯ, точки)
        н = водний(р)["peer_comparator"]["top3_cutoff_tie_audit"]
        self.assertTrue(н["tie_at_cutoff"])
        self.assertEqual(sorted(н["tied_fields"]), ["SYN-C", "SYN-D"])
        self.assertEqual(н["slots_to_fill"], 1)
        self.assertEqual(н["valid_top3_sets"], 2)
        # А без нічиєї — сказано прямо, що її немає.
        без = self._стенд(self.ПУЛ_БЕЗ_НІЧИЄЇ, {п: ТОЧКА_ВОЛОГА
                                                for п in self.ПУЛ_БЕЗ_НІЧИЄЇ})
        н2 = водний(без)["peer_comparator"]["top3_cutoff_tie_audit"]
        self.assertFalse(н2["tie_at_cutoff"])
        self.assertEqual(н2["valid_top3_sets"], 1)
        self.assertTrue(н2["sensitivity"]["stable_within_tolerance"])

    def test_нестабільна_нічия_канонічного_бронювання_не_дає(self):
        """Два допустимі склади трійки дають різні числа → бронь нуль."""
        # Щоб нічия РУХАЛА медіану, спірне поле мусить ставати
        # СЕРЕДНІМ значенням, а не крайнім: медіана на те й робастна, що
        # крайніх не чує. Тому два верхні поля беруться протилежними —
        # одне вологе, одне сухе, — і тоді третє вирішує центр.
        точки = {"SYN-A": ТОЧКА_ВОЛОГА, "SYN-B": ТОЧКА_СУХА,
                 "SYN-C": ТОЧКА_ВОЛОГА, "SYN-D": ТОЧКА_СЕРЕДНЯ}
        р = self._стенд(self.ПУЛ_НІЧИЯ, точки)
        а = водний(р)
        ч = а["peer_comparator"]["top3_cutoff_tie_audit"]["sensitivity"]
        self.assertTrue(ч["tie_at_cutoff"])
        self.assertEqual(ч["sets_evaluated"], 2)
        self.assertGreater(ч["effect_t_ha_spread"], ч["tolerance_t_ha"])
        self.assertFalse(ч["stable_within_tolerance"])
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        self.assertEqual(а["attribution_reason"], А.НІЧИЯ_НЕ_РОЗВЕДЕНА)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        # Діагностичне число лишається видимим.
        self.assertGreater(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)

    def test_стабільна_нічия_бронювання_не_блокує(self):
        """Обидва допустимі склади дають те саме → нічия нічого не псує."""
        точки = {п: ТОЧКА_ВОЛОГА for п in self.ПУЛ_НІЧИЯ}
        р = self._стенд(self.ПУЛ_НІЧИЯ, точки)
        а = водний(р)
        ч = а["peer_comparator"]["top3_cutoff_tie_audit"]["sensitivity"]
        self.assertTrue(ч["stable_within_tolerance"])
        self.assertLessEqual(ч["effect_t_ha_spread"], ч["tolerance_t_ha"])
        self.assertEqual(а["attribution_state"], А.ЗАБРОНОВАНО)
        self.assertGreater(а["booked_physical_loss_t_ha"], 0)


class ЯкістьВодногоДоказу(unittest.TestCase):
    """§5 · «число є» не означає «доказ сильний»."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}

    def _стенд(self, культура=КУЛЬТУРА, ґрунт_полів=None):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ПУЛ},
                     культура=культура)
        for поле in (ґрунт_полів or ()):
            # Прибираємо гранулометрію: межі вологи підуть із медіани когорти.
            for к2 in ("пісок", "глина", "орг_речовина"):
                к.ознаки_полів[поле][к2] = None
        return розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                       недобір=5.0, еталон=9.2, культура=культура)

    def test_сильний_доказ_бронює(self):
        р = self._стенд()
        я = водний(р)["peer_comparator"]["water_evidence_quality"]
        self.assertEqual(я["target_water_model_quality_state"],
                         "FIELD_SPECIFIC_STRONG")
        self.assertEqual(set(я["frontier_quality_states"]),
                         {"FIELD_SPECIFIC_STRONG"})
        self.assertTrue(я["canonical_quality_gate_passed"])
        self.assertEqual(водний(р)["attribution_state"], А.ЗАБРОНОВАНО)

    def test_медіанний_ґрунт_peer_поля_канонічним_не_робить(self):
        р = self._стенд(ґрунт_полів=("SYN-B",))
        а = водний(р)
        я = а["peer_comparator"]["water_evidence_quality"]
        self.assertIn("MEDIAN_SOIL_FALLBACK", я["frontier_quality_states"])
        self.assertFalse(я["frontier_all_field_specific_strong"])
        self.assertFalse(я["canonical_quality_gate_passed"])
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        self.assertEqual(а["attribution_reason"], А.ЯКІСТЬ_НЕ_ПУСКАЄ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        # Але діагностичне число лишається — слабка модель корисна.
        self.assertGreater(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertTrue(я["weak_evidence_may_stay_diagnostic"])

    def test_ky_за_аналогією_канонічним_не_робить(self):
        """Жито: Ky взято з озимої пшениці — джерело каже це дослівно."""
        р = self._стенд(культура="Жито озиме")
        а = водний(р)
        цільова = а["peer_comparator"]["target_water"]
        self.assertEqual(цільова["ky_provenance_class"],
                         З.KY_АНАЛОГІЯ)
        self.assertIn(А.ЯКІСТЬ_KY_АНАЛОГІЯ,
                      цільова["water_model_quality_flags"])
        self.assertEqual(цільова["water_model_quality_state"],
                         А.ЯКІСТЬ_KY_АНАЛОГІЯ)
        self.assertFalse(а["peer_comparator"]["water_evidence_quality"][
            "canonical_quality_gate_passed"])
        self.assertEqual(а["attribution_reason"], А.ЯКІСТЬ_НЕ_ПУСКАЄ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)

    def test_брак_доказу_не_стає_нулем_стресу(self):
        я = Ф.якість({"critical_phase_confidence": {
            "sowing_date_is_recorded_fact": False,
            "soil_water_limits_from_cohort_median": True,
            "days_without_weather": 2}})
        self.assertTrue(я["imputed_evidence_is_not_zero_stress"])
        self.assertFalse(я["field_specific_strong"])
        self.assertIn("MEDIAN_SOWING_DATE", я["water_model_quality_flags"])
        self.assertIn("MEDIAN_SOIL_FALLBACK", я["water_model_quality_flags"])
        self.assertIn("MISSING_WEATHER_DAYS", я["water_model_quality_flags"])


class ДіагностикаНеГроші(unittest.TestCase):
    """§6 · фізичний діагноз існує окремо від права на гроші."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}

    def _стенд(self, пускає=True):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ПУЛ})
        return розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                       недобір=5.0, еталон=9.2, ворота=ворота(пускає))

    def test_діагностичний_еталон_не_означає_відсутності_фізики(self):
        діагностичний = self._стенд(пускає=False)
        а = водний(діагностичний)
        self.assertGreater(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(а["money_exclusion_reason"], А.ЕТАЛОН_НЕ_ГОТОВИЙ)
        self.assertEqual(а["diagnostic_state"], А.ШАР_ДІАГНОСТИЧНИЙ)
        self.assertFalse(діагностичний[
            "reference_not_money_ready_means_no_physical_effect"])
        self.assertTrue(діагностичний["diagnostic_physical_effects"])
        self.assertGreater(
            діагностичний["diagnostic_contribution_to_yield_gap_t_ha"], 0)

    def test_діагностика_суворого_неприписаного_не_зменшує(self):
        діагностичний = self._стенд(пускає=False)
        self.assertEqual(діагностичний["attributed_total_t_ha"], 0)
        self.assertEqual(діагностичний["unattributed_t_ha"],
                         діагностичний["physical_shortfall_t_ha"])
        self.assertGreater(
            діагностичний["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertFalse(діагностичний["diagnostic_reduces_strict_unattributed"])
        # Тожсамість тримається рівно на СУВОРОМУ шарі.
        т = діагностичний["identity_check"]
        self.assertTrue(т["holds"])
        self.assertAlmostEqual(
            діагностичний["attributed_total_t_ha"]
            + діагностичний["unattributed_t_ha"],
            діагностичний["physical_shortfall_t_ha"], places=9)

    def test_діагностика_грошима_автоматично_не_стає(self):
        for а in водний(self._стенд(пускає=False)), водний(self._стенд()):
            self.assertFalse(а["diagnostic_becomes_money_automatically"])
            self.assertFalse(а["diagnostic_reduces_strict_unattributed"])
        self.assertFalse(А.специфікація()[
            "reference_not_money_ready_means_no_physical_effect"])

    def test_знання_поля_не_обрізається_бронюванням(self):
        """§7 · драбина знання показує все, що P1 знає, а не лише броні."""
        р = self._стенд(пускає=False)
        знання = р["cause_knowledge"]
        self.assertTrue(знання["rows"])
        self.assertFalse(знання["second_cause_ontology_created"])
        self.assertIn(А.ЗНАННЯ_ДІАГНОСТИКА, знання["by_knowledge_level"])
        for рядок in знання["rows"]:
            self.assertFalse(рядок[
                "quantified_tonnage_invented_for_a_qualitative_state"])
        поля = А.зведення_полів([р], {ЦІЛЬ_ПОЛЕ: "поле бази №1"})
        одне = поля["поле бази №1"]
        self.assertTrue(одне["knowledge_levels"])
        self.assertTrue(одне[
            "strict_booking_does_not_erase_agronomic_explanation"])
        self.assertEqual(одне["total_tonnes_state"],
                         "UNKNOWN_NO_AUTHORITATIVE_AREA")
        self.assertIsNone(одне["total_tonnes"])
        # §9 · сума підписана сумою поле-сезонів, не одним сезоном.
        історія = одне["physical_shortfall_history"]
        self.assertTrue(історія["sum_is_not_a_single_season_quantity"])
        self.assertIn("mean_t_ha", історія)
        self.assertIn("median_t_ha", історія)


class ТискБезНедобору(unittest.TestCase):
    """FIX 1 · модельний тиск без локального недобору ПОЯСНЕНИМ не є."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}

    def _стенд(self, недобір):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ПУЛ})
        return розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                       недобір=недобір, еталон=9.2)

    def test_нульовий_недобір_внеску_не_дає_а_тиск_лишається(self):
        р = self._стенд(0.0)
        а = водний(р)
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0)
        self.assertEqual(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertEqual(а["pressure_state"], А.ШАР_ТИСК)
        self.assertIsNone(а["diagnostic_state"])
        self.assertFalse(а["raw_pressure_is_explained_shortfall"])
        self.assertEqual(р["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertGreater(р["raw_modelled_pressure_total_t_ha"], 0)
        self.assertFalse(р["raw_pressure_is_explained_shortfall"])

    def test_внесок_обмежений_недобором(self):
        """Тиск більший за недобір → внесок дорівнює недобору, не тиску."""
        малий = self._стенд(0.2)
        а = водний(малий)
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0.2)
        self.assertAlmostEqual(
            а["diagnostic_contribution_to_yield_gap_t_ha"], 0.2, places=9)
        self.assertTrue(а["diagnostic_contribution_bounded_by_yield_gap"])
        self.assertEqual(малий["diagnostic_contribution_to_yield_gap_t_ha"],
                         малий["physical_shortfall_t_ha"])
        self.assertEqual(малий["diagnostic_unresolved_remainder_t_ha"], 0)
        # А при великому недоборі внесок дорівнює самому тиску.
        великий = self._стенд(9.0)
        б = водний(великий)
        self.assertAlmostEqual(
            б["diagnostic_contribution_to_yield_gap_t_ha"],
            б["raw_modelled_water_pressure_t_ha"], places=9)
        self.assertGreater(великий["diagnostic_unresolved_remainder_t_ha"], 0)

    def test_внесок_ніде_не_перевищує_недобору(self):
        for недобір in (0.0, 0.05, 0.2, 1.5, 9.0):
            р = self._стенд(недобір)
            self.assertLessEqual(
                р["diagnostic_contribution_to_yield_gap_t_ha"],
                р["physical_shortfall_t_ha"] + А.ДОПУСК_Т_ГА, недобір)
            # І суворий інваріант не зачепило.
            self.assertTrue(р["identity_check"]["holds"], недобір)


class ПорядокВоріт(unittest.TestCase):
    """FIX 2 · грошові ворота стоять ПІСЛЯ діагностики, а не перед нею."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}

    def _стенд(self, **зміни):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ПУЛ})
        зміни.setdefault("недобір", 5.0)
        зміни.setdefault("еталон", 9.2)
        return розклад(контекст=к, склад=склад(поля=self.ПУЛ), **зміни)

    def test_обмежена_переносність_діагностику_більше_не_вбиває(self):
        """Саме ці 30 рядків когорти друга редакція відкидала до розрахунку."""
        обмежений = self._стенд(
            переносність=E.TransferabilityState.LIMITED_TRANSFER,
            придатний=False,
            причина="TRANSFERABILITY_LIMITED_TRANSFER_NOT_MONEY_ELIGIBLE")
        а = водний(обмежений)
        # Діагностика ПОРАХОВАНА.
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0)
        self.assertGreater(а["diagnostic_contribution_to_yield_gap_t_ha"], 0)
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        # Але суворої броні немає, і причина названа саме переносністю.
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertEqual(а["money_exclusion_reason"],
                         А.ПЕРЕНОСНІСТЬ_НЕ_ПУСКАЄ)
        self.assertTrue((а["provenance"] or {})[
            "p1_reason_is_a_money_gate_only"])

    def test_причинні_межі_діагностику_досі_зупиняють(self):
        """Стану немає — немає чого тлумачити, і діагностики теж немає."""
        без_стану = self._стенд(придатний=False)
        а = водний(без_стану)
        self.assertEqual(а["attribution_reason"], "STATE_NOT_PRESENT")
        self.assertIsNone(а["raw_modelled_water_pressure_t_ha"])
        self.assertIsNone(а["diagnostic_contribution_to_yield_gap_t_ha"])
        self.assertFalse((а["provenance"] or {})[
            "p1_reason_is_a_money_gate_only"])

    def test_родовід_і_зерно_обходу_не_отримують(self):
        без_експозиції = self._стенд(
            переносність=E.TransferabilityState.LIMITED_TRANSFER,
            придатний=False, експозиція="",
            причина="TRANSFERABILITY_LIMITED_TRANSFER_NOT_MONEY_ELIGIBLE")
        self.assertEqual(водний(без_експозиції)["attribution_reason"],
                         А.РОДОВІД_НЕ_СХОДИТЬСЯ)
        self.assertIsNone(водний(без_експозиції)[
            "raw_modelled_water_pressure_t_ha"])

    def test_обмежена_переносність_суворою_бронею_не_стає(self):
        забронь = self._стенд()
        обмежений = self._стенд(
            переносність=E.TransferabilityState.LIMITED_TRANSFER,
            придатний=False,
            причина="TRANSFERABILITY_LIMITED_TRANSFER_NOT_MONEY_ELIGIBLE")
        self.assertEqual(водний(забронь)["attribution_state"], А.ЗАБРОНОВАНО)
        self.assertGreater(водний(забронь)["booked_physical_loss_t_ha"], 0)
        self.assertEqual(водний(обмежений)["booked_physical_loss_t_ha"], 0)
        self.assertEqual(обмежений["attributed_total_t_ha"], 0)
        self.assertEqual(обмежений["unattributed_t_ha"],
                         обмежений["physical_shortfall_t_ha"])


class СправжніІнваріанти(unittest.TestCase):
    """FIX 4 · звірка перерахунком і повнота нічиєї, а не прапорці."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}
    ПУЛ_НІЧИЯ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0, "SYN-D": 90.0}

    def _стенд(self, пул=None, точки=None, **зміни):
        пул = пул or self.ПУЛ
        к = контекст(ціль_суха=True, поля=tuple(пул),
                     точки_полів=точки or {п: ТОЧКА_ВОЛОГА for п in пул})
        зміни.setdefault("недобір", 5.0)
        зміни.setdefault("еталон", 9.2)
        return розклад(контекст=к, склад=склад(поля=пул), **зміни)

    def test_частка_p1_звіряється_перерахунком_p2(self):
        р = self._стенд()
        зг = (водний(р)["provenance"] or {})["p1_p2_water_consistency"]
        self.assertTrue(зг["checked_by_recomputation_not_by_flag"])
        self.assertEqual(зг["p1_water_method_id"], зг["p2_water_method_id"])
        self.assertTrue(зг["method_ids_identical"])
        self.assertTrue(зг["fractions_agree"])
        self.assertAlmostEqual(зг["p1_target_water_fraction"],
                               зг["p2_reconstructed_target_water_fraction"],
                               places=9)
        self.assertEqual(водний(р)["attribution_state"], А.ЗАБРОНОВАНО)

    def test_розбіжність_частки_суворого_бронювання_не_дає(self):
        """НЕГАТИВНИЙ контроль: P1 прислав іншу частку, ніж бачить P2."""
        # Ціль суха, а P1 заявляє частку вологого поля: числа розійдуться.
        р = self._стенд(частка=round(обчислена_частка(True) / 2.0, 6))
        а = водний(р)
        зг = (а["provenance"] or {})["p1_p2_water_consistency"]
        self.assertFalse(зг["fractions_agree"])
        self.assertGreater(зг["absolute_difference"], зг["tolerance"])
        self.assertEqual(а["attribution_state"], А.ДІАГНОСТИЧНО)
        self.assertEqual(а["attribution_reason"], А.МЕТОД_РОЗІЙШОВСЯ)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        # Діагностика лишається видимою.
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0)

    def test_нічия_без_повного_доказу_стабільною_не_зветься(self):
        """НЕГАТИВНИЙ контроль: допустимий склад без доказу не зникає."""
        # SYN-D у нічиєй, але в нього немає погоди сезону: один із двох
        # допустимих складів оцінити неможливо.
        точки = {п: ТОЧКА_ВОЛОГА for п in self.ПУЛ_НІЧИЯ}
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ_НІЧИЯ),
                     точки_полів=точки)
        к.погода.pop(("SYN-D", КУЛЬТУРА, СЕЗОН))
        р = розклад(контекст=к, склад=склад(поля=self.ПУЛ_НІЧИЯ),
                    недобір=5.0, еталон=9.2)
        а = водний(р)
        ч = а["peer_comparator"]["top3_cutoff_tie_audit"]["sensitivity"]
        self.assertTrue(ч["tie_at_cutoff"])
        self.assertEqual(ч["admissible_sets"], 2)
        self.assertEqual(ч["sets_without_sufficient_evidence"], 1)
        self.assertFalse(ч["all_admissible_sets_evaluated"])
        self.assertFalse(ч["stable_within_tolerance"])
        self.assertEqual(а["attribution_reason"], А.НІЧИЯ_НЕПОВНА)
        self.assertEqual(а["booked_physical_loss_t_ha"], 0)
        self.assertGreater(а["raw_modelled_water_pressure_t_ha"], 0)

    def test_без_нічиєї_повнота_оголошується_прямо(self):
        р = self._стенд()
        ч = водний(р)["peer_comparator"]["top3_cutoff_tie_audit"]["sensitivity"]
        self.assertFalse(ч["tie_at_cutoff"])
        self.assertEqual(ч["admissible_sets"], 1)
        self.assertEqual(ч["sets_without_sufficient_evidence"], 0)
        self.assertTrue(ч["all_admissible_sets_evaluated"])


class ЧасовийҒрунт(unittest.TestCase):
    """FIX 3 · одна проба 2026 року не стає виміром кожного сезону."""

    def _оцінка(self, сезон_проби, сезон_цілі, cause_id="cause.phosphorus_limitation"):
        return А.клас_ґрунтового_часу({
            "cause_id": cause_id, "season": сезон_цілі,
            "observed_indicators": {"measured_at": "%d-09-02" % сезон_проби}})

    def test_проба_пізніша_за_сезон_це_гіпотеза(self):
        к = self._оцінка(2026, 2022)
        self.assertEqual(к["soil_evidence_temporal_class"],
                         А.ҒРУНТ_РЕТРОСПЕКТИВНА_ГІПОТЕЗА)
        self.assertEqual(к["years_after_the_season"], 4)
        self.assertFalse(к["measured_historical_evidence_invented"])
        self.assertIn("retrospective hypothesis", к["explanation"])

    def test_проба_того_самого_року_це_поточний_стан(self):
        к = self._оцінка(2026, 2026)
        self.assertEqual(к["soil_evidence_temporal_class"],
                         А.ҒРУНТ_ПОТОЧНИЙ_СТАН)
        self.assertEqual(к["years_after_the_season"], 0)

    def test_проба_раніша_за_сезон_це_історичний_доказ(self):
        к = self._оцінка(2020, 2022)
        self.assertEqual(к["soil_evidence_temporal_class"],
                         А.ҒРУНТ_СЕЗОННО_ЧИННИЙ)

    def test_стійкі_властивості_переносяться_назад(self):
        к = self._оцінка(2026, 2022)
        с = к["persistent_properties_of_the_same_protocol"]
        self.assertEqual(с["class"], А.ҒРУНТ_СТІЙКА_СТРУКТУРА)
        self.assertIn("texture_sand_silt_clay", с["properties"])
        self.assertIn("cation_exchange_capacity", с["properties"])
        self.assertTrue(с["used_by"])

    def test_вода_класифікації_ґрунту_не_отримує(self):
        self.assertIsNone(self._оцінка(2026, 2022, "cause.water_stress"))

    def test_клас_видно_у_зведенні_поля(self):
        з = запис_p1(частка=обчислена_частка(True))
        # Хімічний рядок із пробою 2026 року на сезоні 2023.
        хімія = dict(з["cause_assessments"][0])
        хімія.update({"cause_id": "cause.soil_acidity_constraint",
                      "legacy_code": "Г1", "effect_estimate": None,
                      "effect_claim_id": "SYN::Г1",
                      "attribution_eligible": False,
                      "not_eligible_reason":
                          "AUTHORITY_PROVISIONAL_EFFECT_SIZE_NOT_PERMITTED",
                      "observed_indicators": {"measured_at": "2026-09-02"}})
        з["cause_assessments"] = [з["cause_assessments"][0], хімія]
        р = розклад(запис=з)
        поля = А.зведення_полів([р], {ЦІЛЬ_ПОЛЕ: "поле бази №1"})
        класи = поля["поле бази №1"]["soil_evidence_temporal_classes"]
        self.assertEqual(класи.get(А.ҒРУНТ_РЕТРОСПЕКТИВНА_ГІПОТЕЗА), 1)


class РоліФазиІСезону(unittest.TestCase):
    """FIX 5 · сезонне число не зветься виміряною втратою критичної фази."""

    ПУЛ = {"SYN-A": 95.0, "SYN-B": 92.0, "SYN-C": 90.0}

    def test_дві_ролі_названі_окремо(self):
        к = контекст(ціль_суха=True, поля=tuple(self.ПУЛ),
                     точки_полів={п: ТОЧКА_ВОЛОГА for п in self.ПУЛ})
        р = розклад(контекст=к, склад=склад(поля=self.ПУЛ),
                    недобір=5.0, еталон=9.2)
        пров = водний(р)["provenance"] or {}
        self.assertEqual(пров["quantitative_role"],
                         "WHOLE_SEASON_WATER_EFFECT_SIZE")
        self.assertEqual(пров["detection_role"],
                         "CRITICAL_PHASE_EXPOSURE_AND_TIMING")
        self.assertFalse(пров["is_an_identified_critical_phase_loss"])
        ф = пров["critical_phase_versus_season"]
        self.assertEqual(ф["detection_scope"], "CRITICAL_PHASE")
        self.assertEqual(ф["effect_scope"], "WHOLE_SEASON")
        self.assertFalse(ф["is_an_identified_critical_phase_loss"])
        self.assertTrue(ф["quantitative_number_names_the_season_not_the_phase"])
        self.assertIn("phase_detected_but_season_shows_no_loss", ф)
        self.assertIn("season_shows_loss_but_phase_not_detected", ф)
        self.assertFalse(А.специфікація().get(
            "water_effect_is_an_identified_critical_phase_loss", False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
