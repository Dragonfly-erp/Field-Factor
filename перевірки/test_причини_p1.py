# -*- coding: utf-8 -*-
"""Поведінкові сторожі причинного рушія P1.

Кожен тест стереже ОДНУ семантичну межу. Жодна з них не є стилістичною:
усі вони — місця, де продукт міг би збрехати тихо.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import canonical_registry as R  # noqa: E402
from app.core import evidence_runtime as E  # noqa: E402
from app.core.причинність import вихід as ПВ  # noqa: E402
from app.core.причинність import входи as ПВх  # noqa: E402
from app.core.причинність import зовнішнє as З  # noqa: E402
from app.core.причинність import механізми as М  # noqa: E402
from app.core.причинність import оцінка as О  # noqa: E402
from app.core.причинність import claims as ПК  # noqa: E402
from app.core.причинність import пороги as ПР  # noqa: E402
from app.core.причинність import фаза as Ф  # noqa: E402

ПОЛЕ, КУЛЬТУРА, СЕЗОН = "SYN-F01", "Пшениця озима", 2023


def конверт(недобір=1.5, еталон=6.0, факт=4.5):
    return {"actual_t_ha": факт, "reference_central_t_ha": еталон,
            "canonical_reference_t_ha": еталон,
            "physical_shortfall_central_t_ha": недобір,
            "physical_shortfall_low_t_ha": недобір,
            "physical_shortfall_high_t_ha": недобір,
            "outperformance_t_ha": 0.0,
            "reference_status": "REFERENCE_ESTABLISHED",
            "reference_basis": "EMPIRICAL_LOCAL_PEER_FRONTIER",
            "reference_profile_id": "SYN::profile", "data_snapshot_id": "SYN",
            "source_schema": "fieldfactor.attainable-reference/v1.6-r6",
            "recomputed_here": False}


ФАЗА_ВІКНО = {
    # Вікно, яке ВИГЛЯДАЄ як справжнє: критична фаза коротша за сезон, має
    # дати, має попит і опади саме цієї фази й несе доказовість вікна.
    "critical_phase_start": "2023-05-12",
    "critical_phase_end": "2023-06-20",
    "critical_phase_days": 40,
    "season_start": "2022-09-20",
    "season_end": "2023-07-20",
    "season_days": 303,
    "equals_whole_season": False,
    "critical_phase_share_of_season": 0.132,
    "critical_phase_eta_etc": 0.62,
    "critical_phase_precipitation_mm": 40.0,
    "critical_phase_demand_mm": 160.0,
    "critical_phase_longest_dry_spell_days": 24,
    "critical_phase_dry_spell_from": "2023-05-20",
    "critical_phase_dry_spell_to": "2023-06-12",
    "whole_season_eta_etc": 0.81,
    "start_window_days": 10,
    "start_window_precipitation_mm": 18.0,
    "start_window_longest_dry_spell_days": 4,
    "critical_phase_source": {"authority_id": "water_balance_fao56",
                              "runtime": "водний_баланс.критичне_вікно_фаз"},
    "critical_phase_confidence": {"sowing_date_is_recorded_fact": True},
    "phase_evidence": Ф.ФАКТИЧНА_СІВБА,
    "weather_point": "SYN-POINT",
    "days_without_weather": 0,
}


def фаза(**зміни):
    """Копія синтетичного вікна з точковими правками."""
    вікно = dict(ФАЗА_ВІКНО)
    вікно.update(зміни)
    return вікно


ІСТОРІЯ_ОБРОБІТКУ = [
    {"season": 2019, "tillage": ["Оранка"], "crop": КУЛЬТУРА},
    {"season": 2020, "tillage": ["Дискування"], "crop": "Соя"},
    {"season": 2021, "tillage": ["Оранка"], "crop": КУЛЬТУРА},
    {"season": 2022, "tillage": ["Оранка"], "crop": КУЛЬТУРА},
    {"season": 2023, "tillage": ["Оранка"], "crop": КУЛЬТУРА},
]


def профіль(**зміни):
    """Синтетична ціль із керованими входами. Нічого зайвого не вигадує."""
    фаза_payload = зміни.pop("фаза", фаза())
    історія = зміни.pop("історія", list(ІСТОРІЯ_ОБРОБІТКУ))
    культура = зміни.pop("культура", КУЛЬТУРА)
    базові = {
        М.ВХІД_ПОГОДА_СЕЗОНУ: {"опади_сума_мм": 200.0, "ET0_сума_мм": 500.0,
                               "T_ґрунту_на_посіві": 12.0,
                               "опади_осінь_мм": 60.0,
                               "опади_весна_мм": 200.0,
                               "вологість_ґрунту_середня": 0.3,
                               "дата_посіву": "2022-09-20",
                               "дата_збирання": "2023-07-20",
                               "днів_вегетації": 300},
        # Обмінна кислотність і водний pH тут є навмисно: авторитет
        # `soil_response` веде кислий бік саме воднем, і синтетичний протокол
        # без цієї колонки перевіряв би не те, що продукт міряє.
        М.ВХІД_ЛАБОРАТОРІЯ: {"pH_KCl": 4.8, "pH_H2O": 5.4, "H_percent": 22.0,
                             "P_Bray_норм": 10.0, "K": 90.0,
                             "Mg": 40.0, "S": 6.0, "орг_речовина": 1.8,
                             "ЄКО": 20.0},
        М.ВХІД_ОПЕРАЦІЇ: {"обробіток": ("Оранка",), "P2O5_кг_га": 40.0,
                          "K2O_кг_га": 30.0, "management_source": "journal"},
        М.ВХІД_ДАТА_СІВБИ: 263,
        М.ВХІД_НОРМА_N: 150.0,
        М.ВХІД_РОТАЦІЯ: {"predecessors": [культура, культура, "Соя"],
                         "same_as_predecessor": True},
        М.ВХІД_ТЕКСТУРА: {"пісок": 30.0, "мул": 45.0, "глина": 25.0},
    }
    базові.update(зміни.pop("входи", {}))
    рік_лабораторії = зміни.pop("рік_лабораторії", 2020)
    входи = {}
    for вид, значення in базові.items():
        if значення is None:
            входи[вид] = ПВх._немає(вид, E.MissingReason.NOT_MEASURED)
            continue
        якщо_лаб = вид == М.ВХІД_ЛАБОРАТОРІЯ
        час, до = ПВх._час_лабораторії(рік_лабораторії,
                                       "%d-09-01" % рік_лабораторії, СЕЗОН)
        входи[вид] = ПВх.Вхід(
            вид, значення, E.DataState.AVAILABLE,
            temporal=(час if якщо_лаб else E.TemporalValidity(
                E.TemporalState.CURRENT_BY_RULE, observed_at=str(СЕЗОН))),
            origin=(E.OriginType.DIRECT_MEASUREMENT if якщо_лаб
                    else E.OriginType.OBSERVED_RECORD),
            detail=({"measured_before_target_season": до,
                     "measured_at": "%d-09-01" % рік_лабораторії,
                     "serves_as_context_only": not до} if якщо_лаб else {}))
    for вид in (М.ВХІД_ФАЗА, М.ВХІД_РЕЛЬЄФ, М.ВХІД_ВІДГУК_ПОЛЯ,
                М.ВХІД_PEER_ВІДГУК, М.ВХІД_ЖУРНАЛ_MOA,
                М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ):
        входи.setdefault(вид, ПВх._немає(вид, E.MissingReason.NOT_MEASURED))
    if фаза_payload is not None:
        входи[М.ВХІД_ФАЗА] = ПВх.Вхід(
            М.ВХІД_ФАЗА, фаза_payload, E.DataState.AVAILABLE,
            origin=E.OriginType.DERIVED_CALCULATION,
            temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                        observed_at=str(СЕЗОН)),
            detail={"phase_evidence": фаза_payload.get("phase_evidence")})
    if історія is not None:
        входи[М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ] = ПВх.Вхід(
            М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ, історія, E.DataState.AVAILABLE,
            origin=E.OriginType.OBSERVED_RECORD,
            temporal=E.TemporalValidity(E.TemporalState.CURRENT_BY_RULE,
                                        observed_at=str(СЕЗОН)),
            detail={"seasons_with_tillage_record": len(історія)})
    return ПВх.Профіль(ПОЛЕ, культура, СЕЗОН, зміни.pop("конверт", конверт()),
                       входи, {}, базові.get(М.ВХІД_ОПЕРАЦІЇ) or {},
                       базові.get(М.ВХІД_ПОГОДА_СЕЗОНУ) or {}, True)


def оцінку(legacy_code, **зміни):
    п = профіль(**зміни)
    за_кодом = {о.механізм.legacy_code: о for о in О.оцінити_ціль(п)}
    return за_кодом[legacy_code], п


class Каталог(unittest.TestCase):
    """Усі 19 legacy-рядків обліковані, і жоден не вдає з себе причину."""

    def test_девʼятнадцять_рядків_обліковано(self):
        c = М.crosswalk()
        self.assertEqual(c["legacy_rows_declared"], 19)
        self.assertEqual(c["legacy_rows_accounted"], 19)
        self.assertEqual(c["lost"], 0)
        self.assertFalse(c["all_nineteen_are_independent_causes"])

    def test_роль_механізму_збігається_з_канонічним_типом(self):
        self.assertTrue(М.перевірити_каталог())
        for м in М.КАТАЛОГ:
            тип = R.get_entity(м.canonical_id).semantic_type
            if м.роль == М.РОЛЬ_ПРИЧИНА:
                self.assertEqual(тип, R.SemanticType.CAUSE, м.legacy_code)
            else:
                self.assertNotEqual(тип, R.SemanticType.CAUSE, м.legacy_code)

    def test_кожен_крок_шляху_стоїть_у_реєстрі(self):
        for м in М.КАТАЛОГ:
            for крок in м.шлях:
                self.assertTrue(R.has_entity(крок), крок)

    def test_t1_і_t2_лишаються_сигналами(self):
        for код in ("Т1", "Т2"):
            м, = М.за_legacy(код)
            self.assertEqual(м.роль, М.РОЛЬ_СИГНАЛ)
            self.assertEqual(R.get_entity(м.canonical_id).semantic_type,
                             R.SemanticType.SIGNAL)

    def test_g2_не_стає_азотним_обмеженням(self):
        м, = М.за_legacy("Г2")
        self.assertNotEqual(м.canonical_id, "cause.nitrogen_limitation")
        self.assertNotIn("cause.nitrogen_limitation", м.шлях)
        self.assertEqual(м.роль, М.РОЛЬ_ПОКАЗНИК)


class СпоживанняНедобору(unittest.TestCase):
    """Фізичний недобір СПОЖИВАЄТЬСЯ, а не перераховується."""

    def test_конверт_береться_з_артефакту_без_перерахунку(self):
        артефакт = {"схема": "fieldfactor.attainable-reference/v1.6-r6",
                    "поля": {ПОЛЕ: {"seasons": [
                        {"crop": КУЛЬТУРА, "season": СЕЗОН,
                         "physical_shortfall_central_t_ha": 1.5,
                         "reference_central_t_ha": 6.0}]}}}
        конверти = ПВх.конверт_з_артефакту(артефакт)
        к = конверти[(ПОЛЕ, КУЛЬТУРА, СЕЗОН)]
        self.assertEqual(к["physical_shortfall_central_t_ha"], 1.5)
        self.assertFalse(к["recomputed_here"])

    def test_шов_не_перераховує_еталона(self):
        о, п = оцінку("Г1")
        запис = ПВ.оцінка_цілі(п, [о])
        self.assertFalse(
            запис["physical_shortfall"]["recomputed_by_cause_engine"])
        self.assertEqual(запис["physical_shortfall"]["central_t_ha"], 1.5)

    def test_відсутнє_не_стає_нулем(self):
        вхід = ПВх._немає(М.ВХІД_ЛАБОРАТОРІЯ, E.MissingReason.NOT_MEASURED)
        self.assertIsNone(вхід.value)
        self.assertFalse(вхід.є)
        self.assertEqual(вхід.data_state, E.DataState.NOT_MEASURED)
        # Невідома величина без причини не будується взагалі.
        with self.assertRaises(E.InvalidEvidenceState):
            E.NumericValue(None, None)


class МежіСемантики(unittest.TestCase):
    """Вимір ≠ стан ≠ причина ≠ ефект ≠ гроші."""

    def test_експозиція_не_є_причиною(self):
        о, _ = оцінку("П4")
        self.assertEqual(R.get_entity(о.механізм.canonical_id).semantic_type,
                         R.SemanticType.EXPOSURE)
        self.assertFalse(о.придатний_до_грошей)
        self.assertEqual(о.як_словник()["not_eligible_reason"],
                         "INDICATOR_ONLY_NEVER_OWNS_CAUSAL_EFFECT")

    def test_вимір_ph_не_є_грошима_за_кислотність(self):
        о, _ = оцінку("Г1")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(с["observed_indicators"]["indicator.ph_kcl"], 4.8)
        # Стан стоїть на тому вимірі, який авторитет калібрував.
        self.assertEqual(с["observed_indicators"]["acidity_measure_used"],
                         "exchangeable_acidity_percent_of_cec")
        # Стан виражений, але це НЕ гривня й не локальний вимір ефекту.
        self.assertFalse(с["money_booked_here"])
        self.assertFalse(с["is_local_measurement"])
        self.assertIn("does not by itself prove a historical yield loss",
                      " ".join(с["notes"]))

    def test_асоціація_не_стає_локальною_ідентифікацією(self):
        о, _ = оцінку("П3")
        с = о.як_словник()
        self.assertNotEqual(с["effect_state"],
                            E.EffectEvidenceClass.LOCAL_IDENTIFIED)
        for сигнал in с["diagnostic_signals"]:
            self.assertEqual(сигнал["origin_type"],
                             E.OriginType.LOCAL_ASSOCIATION)
            self.assertFalse(сигнал["promotes_to_local_identified"])

    def test_сигнал_атрибуції_не_отримує(self):
        for код in ("Т1", "Т2"):
            о, _ = оцінку(код)
            self.assertFalse(о.придатний_до_грошей)
            self.assertEqual(о.як_словник()["not_eligible_reason"],
                             "SIGNAL_ONLY_NEVER_OWNS_CAUSAL_EFFECT")

    def test_порушення_правила_не_є_ефектом_автоматично(self):
        о, _ = оцінку("Т3")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertIn("does not by itself establish a historical effect",
                      " ".join(с["notes"]))
        # Порушення може дати перенесений ефект, але ніколи не локальний.
        self.assertNotEqual(с["effect_state"],
                            E.EffectEvidenceClass.LOCAL_IDENTIFIED)

    def test_норма_азоту_не_перетворюється_на_причину(self):
        о, _ = оцінку("Г2")
        с = о.як_словник()
        self.assertEqual(с["cause_id"], "violation.nitrogen_rate_rule")
        self.assertNotEqual(с["cause_id"], "cause.nitrogen_limitation")
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.NOT_APPLICABLE)
        self.assertFalse(с["attribution_eligible"])


class ЧасоваПравда(unittest.TestCase):
    """Пізніший вимір не стає виміряним історичним станом."""

    def test_пізніша_проба_лишається_контекстом(self):
        о, _ = оцінку("Г1", рік_лабораторії=2026)
        с = о.як_словник()
        self.assertFalse(
            с["observed_indicators"]["measured_before_target_season"])
        self.assertIn("serves as CONTEXT for this season", " ".join(с["notes"]))
        self.assertFalse(с["attribution_eligible"])

    def test_раніша_проба_є_історичним_станом(self):
        """Рання проба лишається ІСТОРИЧНИМ станом — і це все, що вона дає.

        R1 забрав у ґрунтових механізмів число ефекту: авторитет
        `soil_response` стоїть PROVISIONAL. Тому рання проба більше не
        піднімає переносності — переносність описує ПЕРЕНЕСЕНИЙ ЕФЕКТ, а
        його тут немає. Різниця між раннім і пізнім виміром лишається
        видимою там, де їй місце: у стані, нотатках і провенансі.
        """
        рано, _ = оцінку("Г1", рік_лабораторії=2020)
        пізно, _ = оцінку("Г1", рік_лабораторії=2026)
        с_рано, с_пізно = рано.як_словник(), пізно.як_словник()
        self.assertTrue(
            с_рано["observed_indicators"]["measured_before_target_season"])
        self.assertFalse(
            с_пізно["observed_indicators"]["measured_before_target_season"])
        self.assertNotIn("serves as CONTEXT", " ".join(с_рано["notes"]))
        for с in (с_рано, с_пізно):
            self.assertIsNone(с["effect_estimate"])
            self.assertEqual(
                с["effect_refusal_reason"],
                З.ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ)


class КласиЕфекту(unittest.TestCase):
    """Локальне й перенесене лишаються видимо різними."""

    def test_перенесене_видно_як_перенесене(self):
        о, _ = оцінку("П3")
        с = о.як_словник()
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.TRANSFERRED_EXTERNAL)
        self.assertFalse(с["is_local_measurement"])
        пров = с["provenance"]["external_effect"]
        self.assertEqual(пров["effect_source"]["source_id"],
                         "FAO_33_DOORENBOS_KASSAM_1979")
        self.assertIn("Doorenbos", пров["effect_source"]["citation"])
        self.assertFalse(пров["is_local_measurement"])
        self.assertFalse(пров["owner_approved"])
        self.assertFalse(пров["placeholder_source_labels_present"])

    def test_локальної_ідентифікації_рушій_не_видає(self):
        """У P1 її взяти нізвідки: дослідів господарство не закладало."""
        for м in М.КАТАЛОГ:
            о, _ = оцінку(м.legacy_code)
            self.assertNotEqual(о.effect_class,
                                E.EffectEvidenceClass.LOCAL_IDENTIFIED,
                                м.legacy_code)

    def test_ефект_має_право_лишитись_невідомим(self):
        # Експозиція ВИРАЖЕНА (холодний ґрунт), але зовнішньої норми ефекту
        # для неї бібліотека не має. Це і є `EXPOSURE_KNOWN_EFFECT_UNKNOWN`.
        холодно = {"опади_сума_мм": 200.0, "ET0_сума_мм": 500.0,
                   "T_ґрунту_на_посіві": 5.0, "опади_осінь_мм": 60.0,
                   "опади_весна_мм": 200.0, "вологість_ґрунту_середня": 0.3,
                   "дата_посіву": "2022-09-20", "дата_збирання": "2023-07-20",
                   "днів_вегетації": 300}
        о, _ = оцінку("П1", входи={М.ВХІД_ПОГОДА_СЕЗОНУ: холодно},
                      культура="Кукурудза на зерно")
        self.assertEqual(о.стан, О.СТАН_ВИРАЖЕНИЙ)
        с = о.як_словник()
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertEqual(с["missing_reason"],
                         E.MissingReason.EXPOSURE_KNOWN_EFFECT_UNKNOWN)

    def test_перенесений_ефект_вимагає_локальної_експозиції(self):
        with self.assertRaises(E.InvalidEvidenceState):
            З.водний_ефект("Пшениця озима", 0.5, "",
                           E.TransferabilityState.ACCEPTABLE_TRANSFER)

    def test_сезонний_ky_на_фазне_відношення_не_множиться(self):
        """§2 · область Ky і область відношення мусять бути однією.

        Ky у параметрах оголошений на ВЕСЬ вегетаційний період (FAO-33,
        табл. 1; стадії не названо жодної). Множити його на відношення
        однієї фази означало б узяти не ту величину, яку калібрувало
        джерело — і саме це колись і сталось.
        """
        self.assertEqual(З.ОБЛАСТЬ_ВІДНОШЕННЯ, "WHOLE_SEASON")
        with self.assertRaises(E.InvalidEvidenceState):
            З.частка_води("Пшениця озима", 0.70, None,
                          З.ЗАБОРОНЕНА_ОБЛАСТЬ)
        спец = З.специфікація()
        self.assertEqual(спец["ky_scope"], "TOTAL_GROWING_PERIOD")
        self.assertEqual(спец["et_ratio_scope"], "WHOLE_SEASON")
        self.assertFalse(спец["seasonal_ky_applied_to_phase_only_ratio"])
        self.assertFalse(спец["critical_phase_is_the_quantitative_multiplier"])
        self.assertTrue(спец[
            "critical_phase_remains_visible_as_timing_evidence"])
        self.assertTrue(спец["same_method_for_target_and_every_reference_peer"])
        # Той самий метод і та сама версія для цілі й для peer-полів.
        ефект, запис = З.водний_ефект(
            "Пшениця озима", 0.70, "SYN::exposure",
            E.TransferabilityState.ACCEPTABLE_TRANSFER)
        частка, причина, _ky = З.частка_води("Пшениця озима", 0.70)
        self.assertIsNone(причина)
        self.assertAlmostEqual(float(ефект.central), частка, places=9)
        self.assertEqual(запис["water_method_id"], З.МЕТОД_ВОДИ)
        self.assertEqual(запис["et_ratio_scope"], "WHOLE_SEASON")


class ВідсутніВходи(unittest.TestCase):
    """Брак даних дає NOT TESTABLE, а не хибну відповідь."""

    def test_без_дати_сівби_механізм_не_перевіряється(self):
        о, _ = оцінку("П1", входи={М.ВХІД_ДАТА_СІВБИ: None})
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.НЕ_ПЕРЕВІРЯЄТЬСЯ)
        self.assertIn(М.ВХІД_ДАТА_СІВБИ, с["missing_inputs"])
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertFalse(с["attribution_eligible"])

    def test_без_норми_азоту_механізм_не_перевіряється(self):
        о, _ = оцінку("Г2", входи={М.ВХІД_НОРМА_N: None})
        self.assertEqual(о.як_словник()["state_assessment"],
                         О.НЕ_ПЕРЕВІРЯЄТЬСЯ)

    def test_без_журналу_операцій_технологія_не_перевіряється(self):
        о, _ = оцінку("Т7", входи={М.ВХІД_ОПЕРАЦІЇ: None})
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.НЕ_ПЕРЕВІРЯЄТЬСЯ)
        self.assertIn(М.ВХІД_ОПЕРАЦІЇ, с["missing_inputs"])
        # «Не перевіряється» — це не «порушення відсутнє».
        self.assertNotEqual(с["state_assessment"], О.СТАН_ВІДСУТНІЙ)

    def test_вода_не_вимагає_операцій(self):
        о, _ = оцінку("П3", входи={М.ВХІД_ОПЕРАЦІЇ: None})
        self.assertNotEqual(о.як_словник()["state_assessment"],
                            О.НЕ_ПЕРЕВІРЯЄТЬСЯ)


class Залишок(unittest.TestCase):
    """Непояснене валідне; сума ефектів недобору не дорівнює."""

    def test_причини_не_нормалізуються_до_недобору(self):
        п = профіль()
        оцінки = О.оцінити_ціль(п)
        запис = ПВ.оцінка_цілі(п, оцінки)
        self.assertFalse(запис["unexplained"]["effects_sum_to_shortfall"])
        self.assertFalse(
            запис["unexplained"]["causes_normalised_to_100_percent"])
        self.assertTrue(запис["unexplained"]["unattributed_is_valid"])
        for о in запис["cause_assessments"]:
            self.assertFalse(о["effects_normalised_to_shortfall"])
            if о["effect_range"]:
                self.assertFalse(о["effect_range"]["capped_to_shortfall"])

    def test_непояснене_може_лишитись_більшістю(self):
        п = профіль(конверт=конверт(недобір=3.0))
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertIn(запис["unexplained"]["state"],
                      (ПВ.ЗАЛИШОК_Є, ПВ.ЗАЛИШОК_НЕВІДОМИЙ))
        self.assertFalse(запис["unexplained"]["quantified_here"])

    def test_грошей_у_p1_немає(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertFalse(запис["money_present"])
        self.assertFalse(запис["currency_present"])
        текст = str(запис)
        for слово in ("UAH", "грн", "₴"):
            self.assertNotIn(слово, текст)


class Каскади(unittest.TestCase):
    """Підготовка проти подвійного рахунку — тожсамість, не згортання."""

    def test_кислотність_веде_до_фосфору(self):
        м, = М.за_legacy("Г1")
        self.assertIn("cause.phosphorus_limitation", м.каскад_до)
        p, = М.за_legacy("Г3")
        self.assertIn("cause.soil_acidity_constraint", p.каскад_від)

    def test_органіка_веде_до_води(self):
        м, = М.за_legacy("Г7")
        self.assertIn("cause.water_stress", м.каскад_до)

    def test_ребро_каскаду_не_обіцяє_незалежних_втрат(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertTrue(запис["cascade_edges"])
        for р in запис["cascade_edges"]:
            self.assertFalse(р["independent_losses"])
            self.assertFalse(р["resolved_here"])
            self.assertTrue(р["upstream_claim_id"])

    def test_тожсамість_claim_стабільна(self):
        перша, _ = оцінку("Г1")
        друга, _ = оцінку("Г1")
        self.assertEqual(перша.claim_id, друга.claim_id)
        self.assertIn(ПОЛЕ, перша.claim_id)
        self.assertIn("cause.soil_acidity_constraint", перша.claim_id)
        інша, _ = оцінку("Г3")
        self.assertNotEqual(перша.claim_id, інша.claim_id)



class КанонічніClaims(unittest.TestCase):
    """Вихід мусить бути контрактно ВАЛІДНИМ, а не лише контрактної форми."""

    def claims(self, **зміни):
        from app.core.причинність import claims as ПК
        п = профіль(**зміни)
        набір = ПК.побудувати(п, О.оцінити_ціль(п), "SYN-RUN")
        return набір, ПК.перевірити(набір), ПК

    def test_набір_проходить_валідацію_рантайму(self):
        набір, проблеми, _ = self.claims()
        self.assertTrue(набір)
        self.assertEqual(list(проблеми), [])

    def test_ланцюг_показник_стан_причина(self):
        from app.core import canonical_registry as RR
        набір, _, ПК = self.claims()
        за_ід = {c.claim_id: c for c in набір}
        ефекти = [c for c in набір
                  if RR.get_entity(c.canonical_id).semantic_type == "CAUSE"]
        self.assertTrue(ефекти)
        for c in ефекти:
            # Ефект не висить у повітрі: у нього є названий батько.
            self.assertTrue(c.input_claim_ids, c.claim_id)
            для_батька = за_ід[c.input_claim_ids[0]]
            self.assertNotEqual(
                RR.get_entity(для_батька.canonical_id).semantic_type, "CAUSE")

    def test_один_причинний_вузол_одна_первинна_оцінка(self):
        from app.core import canonical_claims as CC
        набір, _, _ = self.claims()
        придатні = {}
        for c in набір:
            if not CC.claim_permits_cause_money(c):
                continue
            ключ = (c.canonical_id, c.subject_id, c.grain, c.effect_scope)
            придатні.setdefault(ключ, []).append(c.claim_id)
        for ключ, ід in придатні.items():
            self.assertEqual(len(ід), 1, "%s → %s" % (ключ, ід))

    def test_підтверджувальний_рядок_другого_ефекту_не_дає(self):
        о, _ = оцінку("П5", фаза=фаза(
            critical_phase_longest_dry_spell_days=30))
        м, = М.за_legacy("П5")
        self.assertFalse(м.первинний)
        self.assertIsNone(о.як_словник()["effect_estimate"])
        self.assertEqual(о.як_словник()["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertIn("carried by the primary row",
                      " ".join(о.як_словник()["notes"]))

    def test_без_канонічної_експозиції_атрибуції_немає(self):
        """Ротація йде лише через порушення — ефекту в P1 вона не отримує."""
        м, = М.за_legacy("Т3")
        self.assertFalse(м.має_канонічну_експозицію)
        о, _ = оцінку("Т3")
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(с["effect_state"],
                         E.EffectEvidenceClass.UNKNOWN_EFFECT)
        self.assertFalse(с["attribution_eligible"])
        self.assertIn("routes", " ".join(с["notes"]))

    def test_порушення_не_стає_експозицією(self):
        from app.core import canonical_registry as RR
        набір, _, _ = self.claims()
        за_ід = {c.claim_id: c for c in набір}
        for c in набір:
            for ід in c.exposure_claim_ids:
                тип = RR.get_entity(за_ід[ід].canonical_id).semantic_type
                self.assertIn(тип, ("EXPOSURE", "STATE", "CONDITION"))

    def test_невідоме_число_не_має_амплітуди(self):
        набір, _, _ = self.claims()
        невідомі = [c for c in набір if not c.value.is_known]
        self.assertTrue(невідомі)
        for c in невідомі:
            self.assertIsNotNone(c.missing_reason)
            with self.assertRaises(E.UnknownValueError):
                _ = c.value.amount


class ІзоляціяLegacy(unittest.TestCase):
    """Старі модулі канонічного виходу не живлять."""

    def test_жоден_модуль_не_імпортує_legacy(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in тека.glob("*.py"):
            текст = файл.read_text(encoding="utf-8")
            for рядок in текст.splitlines():
                голий = рядок.strip()
                if голий.startswith(("import ", "from ")):
                    self.assertNotIn("причини", голий, файл.name)
                    self.assertNotIn("атрибуція_сил", голий, файл.name)

    def test_трьох_сил_без_залишку_в_каталозі_немає(self):
        спец = М.специфікація()
        self.assertNotIn("погода", str(спец))
        self.assertNotIn("технологія", str(спец))
        self.assertFalse(спец["every_mechanism_must_answer_positively"])
        self.assertFalse(спец["missing_input_becomes_zero"])

    def test_старі_вісімдесят_відсотків_не_входять(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertEqual(запис["physical_shortfall"]["reference_basis"],
                         "EMPIRICAL_LOCAL_PEER_FRONTIER")
        self.assertNotIn("0.8", str(запис["physical_shortfall"]))
        self.assertNotIn("legacy", str(запис["physical_shortfall"]).lower())

    def test_екран_02_цим_кроком_не_чіпається(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in тека.glob("*.py"):
            текст = файл.read_text(encoding="utf-8")
            self.assertNotIn("screen_02", текст, файл.name)
            self.assertNotIn("groups.когорта", текст, файл.name)


class R1ПровенансЕфекту(unittest.TestCase):
    """§13.1–2 · число без справжнього джерела не виходить із рушія."""

    def test_01_числа_без_справжнього_провенансу_не_буває(self):
        """Єдина причина з числом — водний вузол, і джерело в нього реальне."""
        self.assertEqual(sorted(З.доступні()), ["cause.water_stress"])
        для_перевірки = []
        for м in М.КАТАЛОГ:
            о, _ = оцінку(м.legacy_code)
            с = о.як_словник()
            if с["effect_estimate"] is None:
                continue
            для_перевірки.append(м.legacy_code)
            джерело = с["provenance"]["external_effect"]["effect_source"]
            self.assertEqual(джерело["source_id"],
                             "FAO_33_DOORENBOS_KASSAM_1979")
            # Цитата, рівняння, родина авторитету й стан ухвалення — усе
            # прочитане з параметрів продукту, а не вписане тут.
            self.assertIn("Doorenbos", джерело["citation"])
            self.assertIn("Ky", джерело["equation"])
            self.assertEqual(джерело["authority_id"], "water_effect_fao33_ky")
            self.assertIn(джерело["approval_state"],
                          ("MIXED", "OWNER_APPROVED", "PROVISIONAL"))
        self.assertEqual(для_перевірки, ["П3"])

    def test_02_заглушки_літератури_зникли_разом_із_придатністю(self):
        """`AGRONOMIC_LITERATURE_*` не існує — ні в коді, ні у виході."""
        # Бібліотеки вигаданих часток більше немає як структури.
        self.assertIsNone(getattr(З, "_БІБЛІОТЕКА", None))
        self.assertFalse(hasattr(З, "КАТАЛОГ_ВЕРСІЯ"))
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in sorted(тека.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            # Мітка не має права бути ЗНАЧЕННЯМ: у прозі, яка описує її
            # видалення, вона лишається навмисно.
            for шаблон in ('"AGRONOMIC_LITERATURE', "'AGRONOMIC_LITERATURE",
                           "source_id=\"AGRONOMIC"):
                self.assertNotIn(шаблон, текст, (файл.name, шаблон))
        спец = З.специфікація()
        self.assertNotIn("AGRONOMIC_LITERATURE", str(спец))
        self.assertEqual(спец["placeholder_literature_labels"], 0)
        self.assertEqual(спец["invented_effect_fractions"], 0)
        self.assertTrue(спец["every_number_traceable_to_a_named_source"])
        # І найголовніше: ґрунтові причини, які раніше жили на заглушках,
        # придатності до атрибуції більше не отримують за жодної проби.
        for код in ("Г1", "Г3", "Г4", "Г5", "Г6"):
            for рік in (2020, 2026):
                о, _ = оцінку(код, рік_лабораторії=рік)
                с = о.як_словник()
                self.assertFalse(с["attribution_eligible"], (код, рік))
                self.assertIsNone(с["effect_estimate"], (код, рік))
                # Відмова звучить там, де стан ВИРАЖЕНИЙ: відсутній стан
                # числа не просить, і вигадувати йому відмову не треба.
                if с["state_assessment"] == О.СТАН_ВИРАЖЕНИЙ:
                    self.assertEqual(с["effect_refusal_reason"],
                                     З.ВІДМОВА_АВТОРИТЕТ_ПОПЕРЕДНІЙ,
                                     (код, рік))
                    пров = с["provenance"]["external_effect"]
                    self.assertEqual(пров["effect_source"]["authority_id"],
                                     "soil_response")
                    self.assertEqual(
                        пров["effect_source"]["approval_state"],
                        "PROVISIONAL")

    def test_10_культура_без_джерела_ky_числа_не_отримує(self):
        """Ріпак і гречка: джерело параметрів каже «ДЖЕРЕЛА НЕМАЄ»."""
        for культура in ("Ріпак озимий", "Гречка"):
            ефект, запис = З.водний_ефект(
                культура, 0.5, "SYN::exposure",
                E.TransferabilityState.ACCEPTABLE_TRANSFER)
            self.assertIsNone(ефект, культура)
            self.assertEqual(запис["refusal_reason"],
                             З.ВІДМОВА_KY_БЕЗ_ДЖЕРЕЛА, культура)
            self.assertIn("ДЖЕРЕЛА НЕМАЄ", запис["ky"]["ky_source"])
        # А культура з рядком FAO-33 число отримує.
        ефект, запис = З.водний_ефект(
            "Кукурудза на зерно", 0.5, "SYN::exposure",
            E.TransferabilityState.ACCEPTABLE_TRANSFER)
        self.assertIsNotNone(ефект)
        self.assertEqual(запис["ky"]["provenance_class"], З.KY_ПРЯМО)
        self.assertFalse(запис["range_declared"])
        self.assertEqual(запис["range_absent_reason"],
                         "FAO_33_PUBLISHES_A_POINT_KY_NOT_A_BAND")


class R1КритичнаФаза(unittest.TestCase):
    """§13.3–5 · фаза — це фаза, а не сезон."""

    def test_03_сезонне_відношення_не_є_дефіцитом_критичної_фази(self):
        """Те саме поле-рік, два різні числа — рушій бере фазне."""
        о, _ = оцінку("П3", фаза=фаза(critical_phase_eta_etc=0.62,
                                      whole_season_eta_etc=0.95))
        п = о.як_словник()["observed_indicators"]
        self.assertEqual(п["indicator.crop_water_supply_ratio"], 0.62)
        self.assertEqual(п["whole_season_eta_etc"], 0.95)
        # ВИЯВЛЕННЯ — у критичній фазі; МНОЖНИК ефекту — сезонний, бо Ky
        # у параметрах оголошений на весь вегетаційний період.
        self.assertEqual(п["detection_scope"], "CRITICAL_PHASE")
        self.assertEqual(п["effect_multiplier_scope"], "WHOLE_SEASON")
        self.assertFalse(п["critical_phase_is_the_quantitative_multiplier"])
        # І навпаки: сухий сезон при вологій фазі стану не ставить.
        о2, _ = оцінку("П3", фаза=фаза(critical_phase_eta_etc=0.95,
                                       whole_season_eta_etc=0.40))
        self.assertEqual(о2.стан, О.СТАН_ВІДСУТНІЙ)
        self.assertIsNone(о2.як_словник()["effect_estimate"])
        # Сезонне відношення в коді не є джерелом стану П3 узагалі.
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "оцінка.py"
                   ).read_text(encoding="utf-8")
        self.assertNotIn("опади_сума_мм) / float(", джерело)

    def test_04_від_сівби_до_збирання_критичною_фазою_не_зветься(self):
        """Шов фази не має права віддати вікно, рівне сезону."""
        спец = Ф.специфікація()
        self.assertFalse(спец["window_is_sowing_to_harvest"])
        self.assertFalse(спец["window_has_its_own_threshold"])
        self.assertFalse(спец["second_water_engine_created"])
        self.assertIn("app/core/водний_баланс.критичне_вікно_фаз",
                      спец["runtime_consumed"])
        # Вікно, що дорівнює сезону, позначається саме так, і П3 це бачить.
        о, _ = оцінку("П3", фаза=фаза(
            critical_phase_start="2022-09-20",
            critical_phase_end="2023-07-20",
            critical_phase_days=303, equals_whole_season=True,
            critical_phase_share_of_season=1.0))
        п = о.як_словник()["observed_indicators"]
        self.assertEqual(п["critical_phase_share_of_season"], 1.0)
        # На справжньому прогоні такого вікна не буває — це стереже
        # `критичне_вікно_фаз`, бо плато Kc коротше за сезон за побудовою.
        from app.core import водний_баланс as ВБ
        for назва, к in (ВБ.параметри()["культури"] or {}).items():
            з, по = ВБ.критичне_вікно_фаз(к, 300)
            self.assertGreater(з, 0, назва)
            self.assertLess(по, 299, назва)

    def test_05_без_вікна_фази_п3_не_перевіряється(self):
        о, _ = оцінку("П3", фаза=None)
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.НЕ_ПЕРЕВІРЯЄТЬСЯ)
        self.assertIn(М.ВХІД_ФАЗА, с["missing_inputs"])
        self.assertIsNone(с["effect_estimate"])
        # «Не перевіряється» — не «посухи не було».
        self.assertNotEqual(с["state_assessment"], О.СТАН_ВІДСУТНІЙ)
        # П4 і П5 так само: вони теж стоять на фазі.
        for код in ("П4", "П5"):
            о2, _ = оцінку(код, фаза=None)
            self.assertEqual(о2.як_словник()["state_assessment"],
                             О.НЕ_ПЕРЕВІРЯЄТЬСЯ, код)

    def test_06_п5_другого_водного_ефекту_не_створює(self):
        """Той самий причинний вузол — рівно один первинний рядок."""
        п3, п5 = М.за_legacy("П3")[0], М.за_legacy("П5")[0]
        self.assertEqual(п3.canonical_id, п5.canonical_id)
        self.assertTrue(п3.первинний)
        self.assertFalse(п5.первинний)
        о, профіль_ = оцінку("П5", фаза=фаза(
            critical_phase_longest_dry_spell_days=30))
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertIsNone(с["effect_estimate"])
        self.assertEqual(с["effect_refusal_reason"],
                         "SUPPORTING_ROW_EFFECT_BELONGS_TO_PRIMARY")
        self.assertFalse(с["attribution_eligible"])
        # На одній цілі сумарно не більше одного числа на водний вузол.
        оцінки = О.оцінити_ціль(профіль_)
        з_числом = [о2 for о2 in оцінки
                    if о2.механізм.canonical_id == "cause.water_stress"
                    and о2.як_словник()["effect_estimate"] is not None]
        self.assertLessEqual(len(з_числом), 1)

    def test_п5_не_міряє_осінь_проти_весни(self):
        """Перекіс осінь/весна зник: у ярих осені в сезоні немає взагалі."""
        о, _ = оцінку("П5")
        п = о.як_словник()["observed_indicators"]
        self.assertFalse(п["autumn_versus_spring_skew_used"])
        self.assertIn("critical_phase_dry_spell_share_of_phase", п)
        self.assertNotIn("autumn_mm", п)
        self.assertNotIn("spring_mm", п)
        self.assertFalse(О.специфікація()["autumn_versus_spring_skew_used"])


class R1Ротація(unittest.TestCase):
    """§13.7–8 · Т3 і Т4 міряють різне."""

    def test_07_т3_і_т4_мають_різну_логіку_виявлення(self):
        т3, т4 = М.за_legacy("Т3")[0], М.за_legacy("Т4")[0]
        self.assertNotEqual(т3.шлях, т4.шлях)
        self.assertEqual(т3.шлях[1], "violation.consecutive_same_crop")
        self.assertEqual(т4.шлях[1], "violation.crop_return_interval")
        self.assertIsNot(О._ОЦІНЮВАЧІ[("Т3", т3.canonical_id)],
                         О._ОЦІНЮВАЧІ[("Т4", т4.canonical_id)])
        о3, _ = оцінку("Т3")
        о4, _ = оцінку("Т4")
        self.assertEqual(о3.як_словник()["observed_indicators"]["measures"],
                         "LENGTH_OF_UNBROKEN_SAME_CROP_RUN")
        self.assertEqual(о4.як_словник()["observed_indicators"]["measures"],
                         "DISTANCE_TO_PREVIOUS_APPEARANCE")
        спец = О.специфікація()["rotation_evaluators"]
        self.assertNotEqual(спец["Т3"], спец["Т4"])

    def test_08_коротке_повернення_без_монокультури_будить_лише_т4(self):
        """Соняшник через сезон: інтервал порушено, монокультури немає."""
        ротація = {"predecessors": ["Соя", КУЛЬТУРА, "Кукурудза на зерно"],
                   "same_as_predecessor": False}
        о3, _ = оцінку("Т3", входи={М.ВХІД_РОТАЦІЯ: ротація})
        о4, _ = оцінку("Т4", входи={М.ВХІД_РОТАЦІЯ: ротація})
        self.assertEqual(о3.стан, О.СТАН_ВІДСУТНІЙ)
        self.assertEqual(о4.стан, О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(
            о3.як_словник()["observed_indicators"][
                "indicator.consecutive_crop_years"], 0)
        self.assertEqual(
            о4.як_словник()["observed_indicators"][
                "indicator.crop_return_interval"], 2)
        # І зворотний бік: дві поспіль будять обидва, бо інтервал там 1.
        поспіль = {"predecessors": [КУЛЬТУРА, КУЛЬТУРА, "Соя"],
                   "same_as_predecessor": True}
        о3б, _ = оцінку("Т3", входи={М.ВХІД_РОТАЦІЯ: поспіль})
        self.assertEqual(о3б.стан, О.СТАН_ВИРАЖЕНИЙ)

    def test_т4_довший_за_горизонт_інтервал_не_вигадує(self):
        ротація = {"predecessors": ["Соя", "Кукурудза на зерно", "Горох"],
                   "same_as_predecessor": False}
        о4, _ = оцінку("Т4", входи={М.ВХІД_РОТАЦІЯ: ротація})
        self.assertEqual(о4.стан, О.СТАН_ВІДСУТНІЙ)
        ротація_дірка = {"predecessors": ["Соя", None, None],
                         "same_as_predecessor": False}
        о4б, _ = оцінку("Т4", входи={М.ВХІД_РОТАЦІЯ: ротація_дірка})
        self.assertEqual(о4б.стан, О.СТАН_НЕВІДОМИЙ)
        self.assertIn("NOT MEASURED",
                      " ".join(о4б.як_словник()["notes"]))


class R1Оранка(unittest.TestCase):
    """§13.9–10 · «частий» означає частку, а не один раз."""

    def test_09_одна_оранка_частою_оранкою_не_є(self):
        один = [{"season": 2023, "tillage": ["Оранка"], "crop": КУЛЬТУРА}]
        о, _ = оцінку("Т7", історія=один)
        с = о.як_словник()
        self.assertEqual(с["state_assessment"], О.СТАН_НЕВІДОМИЙ)
        self.assertNotEqual(с["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertIn("frequency needs a denominator", " ".join(с["notes"]))
        self.assertEqual(с["observed_indicators"][
            "seasons_with_tillage_record"], 1)
        # Канонічне порушення саме про частоту й каже.
        м, = М.за_legacy("Т7")
        self.assertEqual(м.шлях[1], "violation.frequent_inversion_tillage")

    def test_10_частота_оранки_має_багатосезонний_знаменник(self):
        м, = М.за_legacy("Т7")
        self.assertIn(М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ, м.обовʼязкові)
        self.assertEqual(М.КЛАС_ВХОДУ[М.ВХІД_ІСТОРІЯ_ОПЕРАЦІЙ],
                         М.ІСТОРІЯ_ПОЛЯ)
        рідко = [{"season": 2020, "tillage": ["Оранка"], "crop": КУЛЬТУРА},
                 {"season": 2021, "tillage": ["Дискування"], "crop": "Соя"},
                 {"season": 2022, "tillage": ["Дискування"], "crop": КУЛЬТУРА},
                 {"season": 2023, "tillage": ["Культивація"], "crop": КУЛЬТУРА}]
        о_рідко, _ = оцінку("Т7", історія=рідко)
        о_часто, _ = оцінку("Т7")
        self.assertEqual(о_рідко.стан, О.СТАН_ВІДСУТНІЙ)
        self.assertEqual(о_часто.стан, О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(о_рідко.як_словник()["observed_indicators"][
            "indicator.ploughing_share"], 0.25)
        self.assertEqual(о_часто.як_словник()["observed_indicators"][
            "indicator.ploughing_share"], 0.8)
        self.assertEqual(О.специфікація()["inversion_tillage_measures"],
                         "FREQUENCY_ACROSS_RECORDED_HISTORY")

    def test_історія_обробітку_не_заглядає_в_майбутнє(self):
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "входи.py"
                   ).read_text(encoding="utf-8")
        self.assertIn('рік > ціль["season"]', джерело)
        о, _ = оцінку("Т7")
        self.assertTrue(о.як_словник()["observed_indicators"][
            "history_up_to_target_season_only"])


class R1ПоходженняClaim(unittest.TestCase):
    """§13.11–14 · походження числа не підміняється зручнішим."""

    def test_11_похідні_показники_лишаються_derived(self):
        for ід in ("indicator.critical_phase_precipitation",
                   "indicator.consecutive_crop_years",
                   "indicator.crop_return_interval",
                   "indicator.ploughing_share"):
            self.assertEqual(О.ПОХОДЖЕННЯ_ПОКАЗНИКА[ід],
                             E.OriginType.DERIVED_CALCULATION, ід)
            self.assertEqual(ПК.походження(ід, ("SYN::parent",)),
                             E.OriginType.DERIVED_CALCULATION, ід)
        о, п = оцінку("П3")
        ланцюг = ПК.ланцюг(о, п, "SYN-RUN")
        за_ід = {c.canonical_id: c for c in ланцюг}
        c = за_ід["indicator.critical_phase_precipitation"]
        self.assertEqual(c.origin_type, E.OriginType.DERIVED_CALCULATION)
        # Похідне БЕЗ батьків родоводу не вдає: воно стає невідомим.
        self.assertTrue(c.input_claim_ids)
        self.assertEqual(
            ПК.походження("indicator.critical_phase_precipitation", ()),
            E.OriginType.UNKNOWN_ORIGIN)

    def test_12_модельовані_показники_лишаються_modelled(self):
        ід = "indicator.crop_water_supply_ratio"
        self.assertEqual(О.ПОХОДЖЕННЯ_ПОКАЗНИКА[ід],
                         E.OriginType.MODELLED_ESTIMATE)
        о, п = оцінку("П3")
        ланцюг = ПК.ланцюг(о, п, "SYN-RUN")
        за_ід = {c.canonical_id: c for c in ланцюг}
        self.assertIn(ід, за_ід)
        c = за_ід[ід]
        self.assertEqual(c.origin_type, E.OriginType.MODELLED_ESTIMATE)
        # Модельована величина НЕСЕ батьків — інакше E5-13 її не пустить.
        self.assertTrue(c.input_claim_ids)
        self.assertEqual(len(c.input_claim_ids), 2)

    def test_13_записи_журналу_лишаються_observed_record(self):
        for ід in ("indicator.nitrogen_rate", "indicator.phosphorus_balance",
                   "indicator.potassium_balance",
                   "indicator.soil_temperature_at_sowing",
                   "indicator.precipitation", "practice.crop_sequence",
                   "practice.tillage_system"):
            self.assertEqual(О.ПОХОДЖЕННЯ_ПОКАЗНИКА[ід],
                             E.OriginType.OBSERVED_RECORD, ід)
        о, п = оцінку("Г2")
        ланцюг = ПК.ланцюг(о, п, "SYN-RUN")
        за_ід = {c.canonical_id: c for c in ланцюг}
        self.assertEqual(за_ід["indicator.nitrogen_rate"].origin_type,
                         E.OriginType.OBSERVED_RECORD)

    def test_14_лабораторія_лишається_direct_measurement(self):
        for ід in ("indicator.ph_kcl", "indicator.soil_phosphorus",
                   "indicator.soil_potassium", "indicator.soil_magnesium",
                   "indicator.soil_sulfur", "indicator.organic_matter"):
            self.assertEqual(О.ПОХОДЖЕННЯ_ПОКАЗНИКА[ід],
                             E.OriginType.DIRECT_MEASUREMENT, ід)
        о, п = оцінку("Г3")
        ланцюг = ПК.ланцюг(о, п, "SYN-RUN")
        за_ід = {c.canonical_id: c for c in ланцюг}
        c = за_ід["indicator.soil_phosphorus"]
        self.assertEqual(c.origin_type, E.OriginType.DIRECT_MEASUREMENT)
        # Вимір лабораторії родоводу не отримує: він і є початком.
        self.assertFalse(c.input_claim_ids)

    def test_жоден_ланцюг_не_ставить_record_на_похідне(self):
        for м in М.КАТАЛОГ:
            о, п = оцінку(м.legacy_code)
            for c in ПК.ланцюг(о, п, "SYN-RUN"):
                оголошене = О.ПОХОДЖЕННЯ_ПОКАЗНИКА.get(c.canonical_id)
                if оголошене in О.ПОХІДНІ_ПОХОДЖЕННЯ:
                    self.assertNotEqual(c.origin_type,
                                        E.OriginType.OBSERVED_RECORD,
                                        (м.legacy_code, c.canonical_id))


class R1АвторитетПорогів(unittest.TestCase):
    """§13.15–17 · поріг без автора стану не ставить."""

    def test_15_поріг_без_авторитету_стану_не_ставить(self):
        """Калій без ємності обміну: порога немає — стан НЕВІДОМИЙ."""
        self.assertIsNone(ПР.ґрунтовий("cause.potassium_limitation",
                                       КУЛЬТУРА, None))
        без_ємності = {"pH_KCl": 4.8, "pH_H2O": 5.4, "H_percent": 22.0,
                       "P_Bray_норм": 10.0, "K": 40.0, "Mg": 30.0, "S": 6.0,
                       "орг_речовина": 1.8, "ЄКО": None}
        for код in ("Г4", "Г5"):
            о, _ = оцінку(код, входи={М.ВХІД_ЛАБОРАТОРІЯ: без_ємності})
            с = о.як_словник()
            self.assertEqual(с["state_assessment"], О.СТАН_НЕВІДОМИЙ, код)
            self.assertFalse(с["observed_indicators"]["threshold_resolved"])
            self.assertEqual(с["detection_thresholds"], [])
            self.assertIn("UNKNOWN, not sufficient", " ".join(с["notes"]))
        self.assertTrue(ПР.специфікація()[
            "missing_threshold_means_state_unknown_not_absent"])

    def test_кожен_поріг_має_автора_й_стан_ухвалення(self):
        спец = ПР.специфікація()
        записи = (спец["soil"] + спец["dry_start"]
                  + спец["implementer_authored"]
                  + [спец["water_loss_cap"]]
                  + [в for в in спец["cold_soil_by_crop"].values() if в])
        self.assertTrue(записи)
        for з in записи:
            self.assertIn(з["authored_by"] if "authored_by" in з
                          else ПР.АВТОР_ПРОДУКТ,
                          (ПР.АВТОР_ПРОДУКТ, ПР.АВТОР_ВИКОНАВЕЦЬ), з)
            self.assertEqual(з["role"], ПР.РОЛЬ, з)
            self.assertFalse(з["used_for_effect_size"], з)
            self.assertIsNotNone(з.get("approval_state"), з)
        # Словника нічийних літералів у оцінювачі більше немає.
        self.assertFalse(hasattr(О, "ПОРОГИ"))
        джерело = (КОРІНЬ / "app" / "core" / "причинність" / "оцінка.py"
                   ).read_text(encoding="utf-8")
        # Ключі шукаємо як ЗНАЧЕННЯ словника: у прозі, яка описує, чому
        # старий `p_bray_low = 80` був неправильний, назва лишається.
        for ключ in ("p_bray_low", "ph_kcl_acid", "water_supply_low",
                     "precipitation_skew", "consecutive_same_crop"):
            self.assertNotIn('"%s":' % ключ, джерело, ключ)
        self.assertNotIn("ПОРОГИ = {", джерело)

    def test_критичний_рівень_фосфору_не_вісімдесят(self):
        """Старий літерал 80 мг/кг Bray-1 був неправильний, і його немає."""
        поріг = ПР.ґрунтовий("cause.phosphorus_limitation", КУЛЬТУРА, 20.0)
        self.assertIsNotNone(поріг)
        self.assertLessEqual(поріг.value, 30.0)
        self.assertEqual(поріг.authority_id, "soil_response")
        self.assertIn("Tri-State", поріг.citation)

    def test_16_аналітична_тожсамість_ph_збережена(self):
        """Водна таблиця не читає сольового виміру."""
        лише_kcl = {"pH_KCl": 4.2, "pH_H2O": None, "H_percent": None,
                    "P_Bray_норм": 10.0, "K": 90.0, "Mg": 100.0, "S": 6.0,
                    "орг_речовина": 1.8, "ЄКО": 20.0}
        о, _ = оцінку("Г1", входи={М.ВХІД_ЛАБОРАТОРІЯ: лише_kcl})
        с = о.як_словник()
        self.assertEqual(с["observed_indicators"]["acidity_measure_used"],
                         "kcl_ph_only")
        self.assertEqual(с["state_assessment"], О.СТАН_НЕВІДОМИЙ)
        self.assertIn("Neither authority source calibrated",
                      " ".join(с["notes"]))
        # З воднем — стан стає вимірюваним, і саме тим виміром.
        о2, _ = оцінку("Г1")
        с2 = о2.як_словник()
        self.assertEqual(с2["observed_indicators"]["acidity_measure_used"],
                         "exchangeable_acidity_percent_of_cec")
        self.assertEqual(с2["observed_indicators"][
            "acid_side_threshold_percent_of_cec"], 15)

    def test_17_метод_і_одиниця_елементів_збережені(self):
        from app.core import відгук_ґрунту as ВГ
        п = ВГ.параметри()
        self.assertIn("Bray-1", п["показники"]["P"]["витяжка"])
        self.assertIn("NH", п["показники"]["K"]["витяжка"])
        for canonical_id, ключ in (
                ("cause.phosphorus_limitation", "P"),
                ("cause.potassium_limitation", "K"),
                ("cause.magnesium_limitation", "Mg"),
                ("cause.sulfur_limitation", "S")):
            поріг = ПР.ґрунтовий(canonical_id, КУЛЬТУРА, 20.0)
            self.assertIsNotNone(поріг, ключ)
            self.assertEqual(поріг.unit, "mg/kg", ключ)
            self.assertEqual(поріг.json_pointer,
                             "/показники/%s/критичний" % ключ)
        # Обмінні елементи рахують поріг ВІД ЄМНОСТІ, необмінні — ні.
        for canonical_id in ("cause.potassium_limitation",
                             "cause.magnesium_limitation"):
            а = ПР.ґрунтовий(canonical_id, КУЛЬТУРА, 10.0)
            б = ПР.ґрунтовий(canonical_id, КУЛЬТУРА, 30.0)
            self.assertNotEqual(а.value, б.value, canonical_id)
            self.assertTrue(а.per_field)
        для_колосових = ПР.ґрунтовий("cause.phosphorus_limitation",
                                     "Пшениця озима", 20.0)
        за_замовчуванням = ПР.ґрунтовий("cause.phosphorus_limitation",
                                        "Соняшник", 20.0)
        self.assertTrue(для_колосових.per_crop)
        self.assertNotEqual(для_колосових.value, за_замовчуванням.value)


class R1НепорушеніМежі(unittest.TestCase):
    """§13.18–24 · те, що R1 не мав права зламати."""

    def test_18_проба_2026_не_стає_виміром_2022(self):
        пізно, _ = оцінку("Г3", рік_лабораторії=2026)
        рано, _ = оцінку("Г3", рік_лабораторії=2020)
        с_пізно, с_рано = пізно.як_словник(), рано.як_словник()
        self.assertFalse(с_пізно["observed_indicators"][
            "measured_before_target_season"])
        self.assertTrue(с_рано["observed_indicators"][
            "measured_before_target_season"])
        self.assertIn("serves as CONTEXT for this season",
                      " ".join(с_пізно["notes"]))
        self.assertEqual(с_пізно["temporal_state"],
                         E.TemporalState.AGE_KNOWN_VALIDITY_UNASSESSED)
        self.assertEqual(с_рано["temporal_state"],
                         E.TemporalState.CURRENT_BY_RULE)
        # І R1 не перестарався в інший бік: стан усе одно ВИДНО.
        self.assertEqual(с_пізно["state_assessment"], О.СТАН_ВИРАЖЕНИЙ)
        self.assertEqual(с_пізно["observed_indicators"][
            "indicator.soil_phosphorus"], 10.0)

    def test_19_сигнали_причинного_ефекту_не_мають(self):
        for код in ("Т1", "Т2"):
            о, _ = оцінку(код)
            с = о.як_словник()
            self.assertEqual(с["mechanism_role"], М.РОЛЬ_СИГНАЛ)
            self.assertFalse(с["attribution_eligible"])
            self.assertIsNone(с["effect_estimate"])
            self.assertEqual(с["not_eligible_reason"],
                             "SIGNAL_ONLY_NEVER_OWNS_CAUSAL_EFFECT")

    def test_20_g2_азотним_обмеженням_не_стає(self):
        м, = М.за_legacy("Г2")
        self.assertEqual(м.canonical_id, "violation.nitrogen_rate_rule")
        self.assertNotIn("cause.nitrogen_limitation", м.шлях)
        о, _ = оцінку("Г2")
        с = о.як_словник()
        self.assertFalse(с["attribution_eligible"])
        self.assertIsNone(с["effect_estimate"])
        self.assertIsNone(с["observed_indicators"][
            "indicator.nitrogen_rate_reference"])

    def test_21_примусового_розподілу_на_сто_відсотків_немає(self):
        п = профіль()
        оцінки = О.оцінити_ціль(п)
        запис = ПВ.оцінка_цілі(п, оцінки)
        self.assertFalse(запис["unexplained"]["quantified_here"])
        self.assertFalse(запис["unexplained"]["effects_sum_to_shortfall"])
        self.assertFalse(запис["unexplained"][
            "causes_normalised_to_100_percent"])
        self.assertTrue(запис["unexplained"]["unattributed_is_valid"])
        сума = sum(о["effect_estimate"] for о in запис["cause_assessments"]
                   if о["effect_estimate"] is not None)
        недобір = запис["physical_shortfall"]["central_t_ha"]
        self.assertNotAlmostEqual(сума, недобір, places=6)
        for о in запис["cause_assessments"]:
            self.assertFalse(о["effects_normalised_to_shortfall"])
            if о["effect_range"]:
                self.assertFalse(о["effect_range"]["capped_to_shortfall"])

    def test_22_грошей_у_p1_немає(self):
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertFalse(запис["money_present"])
        self.assertFalse(запис["currency_present"])
        текст = str(запис)
        # Токенами, а не підрядком: «USD» сидить усередині «USDA-NRCS», і
        # груба перевірка впала б на справжній бібліографічній цитаті.
        import re
        for слово in ("грн", "UAH", "USD", "EUR", "currency_amount",
                      "money_amount"):
            self.assertIsNone(re.search(r"\b%s\b" % слово, текст), слово)
        for о in запис["cause_assessments"]:
            self.assertFalse(о["money_booked_here"])
            self.assertIn(о["effect_unit"], (None, "t/ha"))
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in sorted(тека.glob("*.py")):
            текст = файл.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\bгрн\b", текст), файл.name)
            self.assertNotIn("ціна_", текст, файл.name)
            self.assertNotIn("money_booked_here=True", текст, файл.name)

    def test_23_конверт_еталона_лишається_сумісним(self):
        """R1 не чіпав шару еталона: перелік полів конверта той самий."""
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
        артефакт = {"схема": "fieldfactor.attainable-reference/v1.6-r6",
                    "поля": {ПОЛЕ: {"seasons": [
                        {"crop": КУЛЬТУРА, "season": СЕЗОН,
                         "physical_shortfall_central_t_ha": 1.5,
                         "reference_central_t_ha": 6.0}]}}}
        конверти = ПВх.конверт_з_артефакту(артефакт)
        рядок = конверти[(ПОЛЕ, КУЛЬТУРА, СЕЗОН)]
        self.assertFalse(рядок["recomputed_here"])
        self.assertEqual(рядок["reference_central_t_ha"], 6.0)
        п = профіль()
        запис = ПВ.оцінка_цілі(п, О.оцінити_ціль(п))
        self.assertFalse(запис["physical_shortfall"][
            "recomputed_by_cause_engine"])
        # Жоден модуль причинного рушія не імпортує рушія еталона.
        тека = КОРІНЬ / "app" / "core" / "причинність"
        for файл in sorted(тека.glob("*.py")):
            for рядок_коду in файл.read_text(encoding="utf-8").splitlines():
                голий = рядок_коду.strip()
                if голий.startswith(("import ", "from ")):
                    self.assertNotIn("еталон", голий, файл.name)

    def test_24_legacy_модулі_лишаються_ізольованими(self):
        тека = КОРІНЬ / "app" / "core" / "причинність"
        файли = sorted(тека.glob("*.py"))
        self.assertGreaterEqual(len(файли), 8)
        for файл in файли:
            текст = файл.read_text(encoding="utf-8")
            for рядок in текст.splitlines():
                голий = рядок.strip()
                if голий.startswith(("import ", "from ")):
                    for заборонене in ("причини", "атрибуція_сил",
                                       "механізми_legacy"):
                        self.assertNotIn(заборонене, голий,
                                         (файл.name, голий))
            self.assertNotIn("три_сили", текст, файл.name)
            self.assertNotIn("розподілити_без_залишку", текст, файл.name)
        спец = М.специфікація()
        self.assertFalse(спец["missing_input_becomes_zero"])
        self.assertFalse(спец["every_mechanism_must_answer_positively"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
