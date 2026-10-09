# -*- coding: utf-8 -*-
"""Сторожі зональної агрономії U0 / U1 / Z · ВАЛОВИЙ ПЛЮС, без вартості.

УСІ ДАНІ В ЦЬОМУ ФАЙЛІ СИНТЕТИЧНІ. Жодне число тут не є результатом
Агроінвесту й не може бути подане як результат господарства.

Тести перевіряють ПОВЕДІНКУ РОЗРАХУНКУ, а не наявність ключів: зміна
хімії зони змінює потрібний вихід, нерелевантна зміна — ні, невідоме НЕ
стає нулем, площа мусить бути додатною й унікальною, два різні алгоритми
авторитету вапнування не змішуються, проба пізніша за сезон позначається
ретроспективним припущенням, і — головне — ОДНАКОВИЙ ΔY дає НУЛЬ
додаткової валової виручки, навіть коли матеріалу витрачено менше.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import liming as ВАП  # noqa: E402
from app.core.напрями import дані as НД  # noqa: E402
from app.core.напрями import зони as ЗН  # noqa: E402
from app.core.напрями import фінанси as ФН  # noqa: E402

ПОЛЕ = "SYN-Z01"
КУЛЬТУРА = "Пшениця озима"
СЕЗОН = 2023

# Ціна продукції ТОГО Ж господарства з повним провенансом.
ЦІНА = {
    "crop": КУЛЬТУРА, "price_uah_t": 7500.0, "as_of_date": "2026-09-20",
    "source": "ціни господарства (синтетичний стенд)",
    "vat_status": "ex VAT (working presentation)",
    "delivery_basis": "EXW господарство",
    "price_class": "FARM_APPROVED_REFERENCE",
    "snapshot_version": "quote/2026-09-20",
    "farm_ownership": "ESTABLISHED", "farm": "SYN",
    "source_kind": "farm_price_authority",
}

# ТРИ ЗОНИ З НЕРІВНИМИ ПЛОЩАМИ.
ПЛОЩІ = {"SYN-Z01_Z1": 10.0, "SYN-Z01_Z2": 25.0, "SYN-Z01_Z3": 65.0}
КОНТУР = 100.0
ДЖЕРЕЛО_ПЛОЩ = {"path": "синтетичний стенд", "exists": True, "rows": 3,
                 "fingerprint": "syn0000000000000", "kind": "synthetic"}


def зона(ід, H, pH, буф=6.2, єко=14.0, відбір="2022-09-02"):
    """Один синтетичний зональний лабораторний рядок."""
    return {"zone_id": ід, "field_id": ПОЛЕ, "H_percent": H, "pH_KCl": pH,
            "pH_H2O": pH + 0.6, "pH_буф": буф, "ЄКО": єко,
            "USDA_texture": "loam", "Ca_percent": 60.0,
            "P_Bray": 30.0, "P_Bray_норм": 30.0, "P_method": "Bray-1",
            "K": 200.0, "Mg": 200.0, "S": 20.0, "орг_речовина": 2.4,
            "глина": 25.0, "мул": 45.0, "пісок": 30.0,
            "дата_відбору": відбір, "bulk_density": None}


# БУФЕРНИЙ pH ВАЖЛИВИЙ: норму авторитет рахує від водню, виведеного з
# буферного pH, тому зони мусять відрізнятись і буфером.
ЗОНИ_РІЗНІ = [зона("SYN-Z01_Z1", 24.0, 5.1, буф=5.6),
              зона("SYN-Z01_Z2", 16.0, 5.6, буф=6.1),
              зона("SYN-Z01_Z3", 2.0, 6.4, буф=6.9)]
ЗОНИ_ОДНАКОВІ = [зона("SYN-Z01_Z1", 2.0, 6.4, буф=6.9),
                 зона("SYN-Z01_Z2", 2.0, 6.4, буф=6.9),
                 зона("SYN-Z01_Z3", 2.0, 6.4, буф=6.9)]
ЗОНИ_ОДНАКОВО_КИСЛІ = [зона("SYN-Z01_Z1", 20.0, 5.3, буф=5.9),
                       зона("SYN-Z01_Z2", 20.0, 5.3, буф=5.9),
                       зона("SYN-Z01_Z3", 20.0, 5.3, буф=5.9)]


class Контекст:
    """Рівно стільки контексту, скільки читає зональна агрономія."""

    def __init__(self, польова, врожай=5.0):
        self.поля = {ПОЛЕ: object()}
        self.ознаки_полів = {ПОЛЕ: польова}
        self.ознаки_сезонів = {(ПОЛЕ, СЕЗОН): {
            "crop": КУЛЬТУРА, "predecessors": ["Соя"],
            "management_source": "operation journal"}}
        self.погода = {(ПОЛЕ, КУЛЬТУРА, СЕЗОН): {"метеоточка_id": "SX"}}
        self._рядки = [{"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН,
                        "yield_c_ha": врожай * 10.0}]
        self.знімок = "SYN"

    def сезони_поля(self, поле):
        return [р for р in self._рядки if р["field"] == поле]

    def цілі(self, культура=None):
        return [р for р in self._рядки
                if культура is None or р["crop"] == культура]


def дані(зони=None, площі=None, польова=None, врожай=5.0, ціна=ЦІНА,
         контур=КОНТУР, farm="SYN"):
    зони = ЗОНИ_РІЗНІ if зони is None else зони
    польова = польова if польова is not None else зона("composite", 6.0, 6.1,
                                                       буф=6.45)
    карта = ({ПОЛЕ: dict(ПЛОЩІ, _source=dict(ДЖЕРЕЛО_ПЛОЩ), _conflicts=[])}
             if площі is None else площі)
    return НД.Дані(
        контекст=Контекст(польова, врожай=врожай),
        еталон_рядки={(ПОЛЕ, КУЛЬТУРА, СЕЗОН): {
            "actual_t_ha": врожай, "reference_t_ha": врожай + 1.0,
            "reference_status": "REFERENCE_ESTABLISHED",
            "reference_money_eligible": True,
            "shortfall_money_ready": True}},
        зони_полів={ПОЛЕ: list(зони)},
        реєстр={ПОЛЕ: {"field_id": ПОЛЕ, "площа_га": контур,
                       "має_контур": "так", "має_аналіз": "так",
                       "має_операції": "так", "масив": "A",
                       "підрозділ": "U", "метеоточка_id": "SX"}},
        ціни={КУЛЬТУРА: ціна} if ціна else {},
        farm=farm, глибокі=(ПОЛЕ,), знімок="SYN", площі_зон=карта)


ЦІЛЬ = {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН, "yield_c_ha": 50.0}


def порахувати(**кв):
    д = дані(**кв)
    зв = ЗН.зональна_економіка(д, ЦІЛЬ)
    return ЗН.валовий_потенціал(зв, д.ворота_ціни(КУЛЬТУРА))


# ── A · ЖОДНОЇ ВАРТОСТІ НА ЦЬОМУ ЕТАПІ · DEC-038 ────────────────────────

class ЖодноїВартості(unittest.TestCase):

    def test_контракт_оголошує_відсутність_вартості(self):
        с = ЗН.специфікація()
        self.assertTrue(с["money_is_gross_crop_revenue_only"])
        self.assertFalse(с["contains_any_cost"])
        self.assertFalse(с["contains_net_or_roi_or_break_even"])
        self.assertTrue(с["material_saving_is_shown_in_kilograms_only"])

    def test_у_виході_немає_порахованої_вартості(self):
        """Шукаємо ПОРАХОВАНІ вартісні ключі, а не прапорці-заперечення.

        `contains_net_or_roi_or_break_even: false` — це оголошення, що
        вартості немає, і воно МУСИТЬ лишатись у виході.
        """
        import json

        зв = порахувати()
        текст = json.dumps(зв, ensure_ascii=False, default=str)
        for слово in ("resource_cost", "gross_minus_resource", "net_uah",
                      "payback", "break_even_variable_rate",
                      "resource_price", "ціна_продукту"):
            self.assertNotIn(слово, текст, "у виході лишилось «%s»" % слово)
        # Прапорці-заперечення на місці.
        self.assertFalse(зв["contains_any_cost"])
        self.assertFalse(зв["contains_net_or_roi_or_break_even"])

    def test_модуль_не_читає_бюджетного_довідника(self):
        """Жодного `money.довідники` і жодної ціни матеріалу в коді."""
        текст = (КОРІНЬ / "app" / "core" / "напрями" / "зони.py").read_text(
            encoding="utf-8")
        for слово in ("довідники(", "import money", "money as",
                      "ціна_продукту", "break_even_", "resource_cost"):
            self.assertNotIn(слово, текст,
                             "модуль досі згадує «%s»" % слово)

    def test_гроші_рахує_чинний_авторитет_а_не_цей_модуль(self):
        с = ЗН.специфікація()
        self.assertEqual(с["gross_is_computed_by"],
                         "app/core/напрями/гроші.оцінити_сценарій")
        self.assertFalse(с["second_money_calculator_created"])

    def test_контраст_підписаний_валовим_а_не_чистим(self):
        к = порахувати()["contrasts"]["Z-U1"]
        self.assertEqual(к["money_type"], "PROSPECTIVE_ACTION_GROSS")
        self.assertEqual(к["label"], "CONDITIONAL_FUTURE_GROSS")
        self.assertFalse(к["is_net"])
        self.assertFalse(к["includes_input_cost"])
        self.assertFalse(к["includes_application_or_equipment_cost"])

    def test_придатність_не_твердить_чистої_вигоди(self):
        п = порахувати()["precision_suitability"]
        self.assertFalse(п["is_a_claim_of_net_profitability"])
        self.assertEqual(п["net_profitability"], "NOT_ASSESSED")

    def test_довідкова_специфікація_не_закупка_і_не_ціна(self):
        с = ЗН.ДОВІДКОВА_СПЕЦИФІКАЦІЯ
        self.assertEqual(с["kind"], "ASSUMED_PHYSICAL_MODEL_INPUT")
        self.assertFalse(с["is_a_farm_purchase"])
        self.assertFalse(с["is_a_price"])
        self.assertFalse(с["carries_a_cost"])
        self.assertTrue(с["provenance"])


# ── B · ОДНАКОВИЙ ΔY → НУЛЬ ВИРУЧКИ, МАТЕРІАЛ ВИДНО ОКРЕМО ─────────────

class ОднаковийВідгукНульВиручки(unittest.TestCase):
    """Вимога Власника й координатора: якщо U1 і Z дають той самий ΔY,
    додаткова валова УРОЖАЙНА виручка `Z−U1` дорівнює НУЛЮ, навіть коли
    Z витрачає менше матеріалу. Економія матеріалу лишається видимою
    окремо й у кілограмах.
    """

    # Дві зони не потребують вапна зовсім, третя потребує стільки, що
    # рівномірна норма її повністю закриває. Відгук виходить однаковий, а
    # матеріалу Z витрачає менше: рівномірна норма ллє і на ті зони,
    # яким вапно не потрібне.
    ЗОНИ = [зона("SYN-Z01_Z1", 2.0, 6.5, буф=6.95),
            зона("SYN-Z01_Z2", 2.0, 6.5, буф=6.95),
            зона("SYN-Z01_Z3", 18.0, 5.5, буф=6.0)]
    КОМПОЗИТ = зона("composite", 12.0, 5.8, буф=6.0)

    def setUp(self):
        self.зв = порахувати(зони=self.ЗОНИ, польова=self.КОМПОЗИТ)
        self.к = self.зв["contrasts"]["Z-U1"]

    def test_відгук_справді_однаковий(self):
        u1 = self.зв["scenarios"][ЗН.U1]["delta_y_t_ha_area_weighted"]
        z = self.зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]
        self.assertEqual(u1["central"], z["central"])
        for м in ЗН.МІТКИ:
            self.assertEqual(self.к["delta_y_t_ha"][м], 0.0)

    def test_додаткова_валова_виручка_рівно_нуль(self):
        for м in ЗН.МІТКИ:
            self.assertEqual(self.к["gross_uah_per_ha"][м], "0.00")
            self.assertEqual(self.к["gross_state"][м], "COMPUTED_ZERO")

    def test_нуль_це_нуль_а_не_невідомо(self):
        for м in ЗН.МІТКИ:
            self.assertNotEqual(self.к["gross_state"][м], "DELTA_Y_UNKNOWN")
        self.assertTrue(ЗН.специфікація()[
            "equal_delta_y_gives_zero_incremental_gross"])

    def test_економія_матеріалу_лишається_видимою(self):
        м = self.к["material_difference"]
        self.assertLess(м["caco3_kg_field"], 0.0)
        self.assertLess(м["product_kg_field"], 0.0)
        self.assertTrue(self.зв["precision_suitability"][
            "differentiation_saves_material"])

    def test_економія_матеріалу_не_в_гривнях(self):
        м = self.к["material_difference"]
        self.assertIsNone(м["uah_per_ha"])
        self.assertEqual(м["uah_state"],
                         "NOT_ASSESSED_NO_MATERIAL_PRICE_IN_SCOPE")
        self.assertFalse(м["is_a_gross_crop_revenue"])
        self.assertFalse(м["is_a_saving_in_money"])

    def test_поле_не_назване_вигідним_через_матеріал(self):
        додає = self.зв["precision_suitability"]["differentiation_adds_gross"]
        self.assertFalse(додає["central"])

    def test_просторовий_запис_несе_кілограми_без_гривні(self):
        сп = ФН._просторове({"direction_key": "precision",
                             "quantities": {"zonal_agronomy": self.зв}})
        self.assertIsNone(сп["uah_per_ha"])
        self.assertEqual(сп["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertLess(сп["material_difference_caco3_kg_field"], 0.0)
        self.assertTrue(сп["material_saving"])
        self.assertEqual(сп["net_profitability"], "NOT_ASSESSED")


# ── C · КАНОНІЧНА ДІЯ · НОВОГО `action.*` НЕ ЗʼЯВИЛОСЬ ─────────────────

# 28 канонічних ідентифікаторів чинного реєстру інструментів (PR #64,
# `app/core/напрями/інструменти.py`). Якщо модуль доступний у складеній
# гілці — беремо його; інакше звіряємось із цим переліком.
КАНОНІЧНІ_28 = {
    "action.adjust_nitrogen_rate", "action.adjust_protection_program",
    "action.adjust_rotation", "action.adjust_seed_placement",
    "action.adjust_seeding_rate", "action.adjust_sowing_date",
    "action.adjust_tillage_system", "action.assess_establishment",
    "action.assess_soil_structure", "action.avoid_carryover_conflict",
    "action.calibrate_application_equipment", "action.correct_magnesium",
    "action.correct_phosphorus", "action.correct_potassium",
    "action.correct_sulfur", "action.evaluate_protection_efficacy",
    "action.evaluate_reseeding", "action.liming",
    "action.manage_field_traffic", "action.place_crop",
    "action.relieve_verified_compaction", "action.remediate_surface_crust",
    "action.residue_management", "action.rotate_moa", "action.scout_crop",
    "action.select_hybrid", "action.soil_sampling",
    "action.test_pest_resistance",
}


def _дії_зі_значення(значення):
    """Усі `action.*` у довільній вкладеній структурі реєстру."""
    знайдені = set()
    if isinstance(значення, str):
        if значення.startswith("action."):
            знайдені.add(значення)
    elif isinstance(значення, dict):
        for к, в in значення.items():
            знайдені |= _дії_зі_значення(к)
            знайдені |= _дії_зі_значення(в)
    elif isinstance(значення, (list, tuple, set, frozenset)):
        for в in значення:
            знайдені |= _дії_зі_значення(в)
    return знайдені


def канонічні_дії():
    """Реєстр дій із чинного модуля, якщо він є у складеній гілці."""
    try:
        from app.core.напрями import інструменти as ІН
    except ImportError:
        return set(КАНОНІЧНІ_28), "vendored list mirroring PR #64"
    знайдені = set()
    for імʼя in dir(ІН):
        if імʼя.startswith("__"):
            continue
        знайдені |= _дії_зі_значення(getattr(ІН,імʼя))
    return (знайдені or set(КАНОНІЧНІ_28)), "live інструменти module"


class КанонічнаДія(unittest.TestCase):

    def test_перелік_має_рівно_двадцять_вісім(self):
        self.assertEqual(len(КАНОНІЧНІ_28), 28)

    def test_дії_модуля_канонічні(self):
        реєстр, звідки = канонічні_дії()
        for ід in (ЗН.ДІЯ, ЗН.ДІЯ_ОБЛАДНАННЯ):
            self.assertIn(ід, реєстр,
                          "%s немає в канонічному реєстрі (%s)" % (ід, звідки))

    def test_нового_action_apply_variable_rate_немає(self):
        import json

        self.assertNotIn("action.apply_variable_rate", КАНОНІЧНІ_28)
        текст = json.dumps(порахувати(), ensure_ascii=False, default=str)
        self.assertNotIn("action.apply_variable_rate", текст)
        self.assertFalse(ЗН.специфікація()["new_canonical_action_created"])

    def test_вапнування_це_дія_а_зональність_це_режим(self):
        self.assertEqual(ЗН.ДІЯ, "action.liming")
        с = ЗН.специфікація()
        self.assertEqual(с["execution_modes"][ЗН.Z], ЗН.РЕЖИМ_ЗОНАЛЬНО)
        self.assertEqual(с["execution_modes"][ЗН.U1], ЗН.РЕЖИМ_РІВНОМІРНО)

    def test_контраст_несе_канонічну_дію_й_режими(self):
        к = порахувати()["contrasts"]["Z-U1"]
        self.assertEqual(к["canonical_action"], "action.liming")
        self.assertEqual(к["execution_mode_compared"],
                         [ЗН.РЕЖИМ_РІВНОМІРНО, ЗН.РЕЖИМ_ЗОНАЛЬНО])


# ── D · НЕВІДОМЕ НЕ СТАЄ НУЛЕМ ──────────────────────────────────────────

class НевідомеНеНуль(unittest.TestCase):

    def test_явний_нуль_і_невизначена_потреба_це_різні_стани(self):
        self.assertIn(ЗН.ВІДГУК_НУЛЬ, ЗН.СТАНИ_З_ЧИСЛОМ)
        self.assertNotIn(ЗН.ПОТРЕБА_НЕ_ВИЗНАЧЕНА, ЗН.СТАНИ_З_ЧИСЛОМ)
        self.assertFalse(ЗН.специфікація()["unknown_becomes_zero"])

    def test_зона_без_потреби_дає_законний_нуль(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"]
        третя = [р for р in z if р["zone_id"] == "SYN-Z01_Z3"][0]
        self.assertEqual(третя["response_state"], ЗН.ВІДГУК_НУЛЬ)
        self.assertEqual(третя["delta_y_t_ha"]["central"], 0.0)
        self.assertEqual(третя["rate_caco3_applied_kg_ha"], 0.0)

    def test_зона_без_кислотності_дає_відсутнє_а_не_нуль(self):
        безH = [dict(з, H_percent=None) for з in ЗОНИ_РІЗНІ]
        z = порахувати(зони=безH)["scenarios"][ЗН.Z]["zones"]
        self.assertEqual(z[0]["response_state"], ЗН.БЕЗ_КИСЛОТНОСТІ)
        self.assertIsNone(z[0]["delta_y_t_ha"]["central"])

    def test_одна_невідома_зона_не_дає_поля(self):
        """Часткове покриття НЕ стає сумою поля через неявний нуль."""
        частково = [ЗОНИ_РІЗНІ[0], ЗОНИ_РІЗНІ[1],
                    dict(ЗОНИ_РІЗНІ[2], H_percent=None)]
        зв = порахувати(зони=частково)
        z = зв["scenarios"][ЗН.Z]
        self.assertIsNone(z["delta_y_t_ha_area_weighted"]["central"])
        покр = z["delta_y_coverage"]
        self.assertFalse(покр["all_zones_quantified"])
        self.assertEqual(покр["field_total_withheld_reason"],
                         ЗН.ЧАСТКОВЕ_ПОКРИТТЯ)
        self.assertLess(покр["area_with_a_number_ha"], покр["area_total_ha"])
        self.assertFalse(зв["all_zones_quantified"])

    def test_часткове_покриття_не_дає_готової_гривні(self):
        частково = [ЗОНИ_РІЗНІ[0], ЗОНИ_РІЗНІ[1],
                    dict(ЗОНИ_РІЗНІ[2], H_percent=None)]
        к = порахувати(зони=частково)["contrasts"]["Z-U1"]
        for м in ЗН.МІТКИ:
            self.assertIsNone(к["delta_y_t_ha"][м])
            self.assertEqual(к["gross_state"][м], "DELTA_Y_UNKNOWN")

    def test_невизначений_інтервал_норми_не_є_дозою(self):
        шлях = ЗН.шлях_норми({"статус": ВАП.НОРМА_НЕ_ВИЗНАЧЕНА})
        self.assertEqual(шлях["path"], ЗН.ШЛЯХ_НЕВІДОМИЙ)
        self.assertEqual(шлях["confidence"], "NOT_A_CONFIDENT_DOSE")
        відг = ЗН.відгук_зони(ЗОНИ_РІЗНІ[0], КУЛЬТУРА, 100.0, 100.0, 0.8,
                              шлях=шлях)
        self.assertEqual(відг["state"], ЗН.ПОТРЕБА_НЕ_ВИЗНАЧЕНА)
        self.assertIsNone(відг["recovered"])

    def test_невідома_норма_це_окремий_стан(self):
        шлях = ЗН.шлях_норми(ЗН.потреба_зони(ЗОНИ_РІЗНІ[0], КУЛЬТУРА))
        відг = ЗН.відгук_зони(ЗОНИ_РІЗНІ[0], КУЛЬТУРА, None, 1000.0, 0.8,
                              шлях=шлях)
        self.assertEqual(відг["state"], ЗН.НОРМА_НЕВІДОМА)
        self.assertIsNone(відг["recovered"])

    def test_EVALUATED_не_означає_що_всі_зони_пораховані(self):
        self.assertFalse(ЗН.специфікація()[
            "evaluated_means_every_zone_quantified"])
        частково = [ЗОНИ_РІЗНІ[0], dict(ЗОНИ_РІЗНІ[1], H_percent=None),
                    ЗОНИ_РІЗНІ[2]]
        зв = порахувати(зони=частково)
        self.assertEqual(зв["state"], "EVALUATED")
        self.assertFalse(зв["all_zones_quantified"])


# ── E · ПЛОЩІ · ДОДАТНІ, СКІНЧЕННІ, БЕЗ КОНФЛІКТІВ ────────────────────

class ПлощіЗон(unittest.TestCase):

    def _карта(self, площі, конфлікти=None):
        return {ПОЛЕ: dict(площі, _source=dict(ДЖЕРЕЛО_ПЛОЩ),
                           _conflicts=конфлікти or [])}

    def test_нерівні_площі_й_звірка_з_контуром(self):
        с = порахувати()["area_coverage"]
        self.assertEqual(с["zone_area_sum_ha"], 100.0)
        self.assertTrue(с["reconciles_with_the_contour"])
        self.assertTrue(с["zones_were_not_rescaled"])
        self.assertTrue(с["missing_hectares_were_not_invented"])
        self.assertEqual(len(set(ПЛОЩІ.values())), 3)

    def test_ресурс_це_сума_площа_на_норму(self):
        z = порахувати()["scenarios"][ЗН.Z]
        вручну = sum(р["area_ha"] * (р["rate_caco3_applied_kg_ha"] or 0.0)
                     for р in z["zones"])
        self.assertAlmostEqual(z["resource_caco3_kg_field"],
                               round(вручну, 2), places=2)

    def test_нуль_і_мінус_не_є_площею(self):
        for погано in (0.0, -5.0):
            зв = порахувати(площі=self._карта(
                {"SYN-Z01_Z1": погано, "SYN-Z01_Z2": 25.0,
                 "SYN-Z01_Z3": 65.0}))
            біда = зв["area_coverage"]["problems"]
            self.assertEqual(біда.get("SYN-Z01_Z1"), ЗН.ПЛОЩА_НЕПРИДАТНА)
            self.assertFalse(зв["area_is_complete_and_reconciled"])

    def test_нескінченність_і_nan_не_є_площею(self):
        for погано in (float("inf"), float("nan")):
            зв = порахувати(площі=self._карта(
                {"SYN-Z01_Z1": погано, "SYN-Z01_Z2": 25.0,
                 "SYN-Z01_Z3": 65.0}))
            self.assertEqual(зв["area_coverage"]["problems"].get(
                "SYN-Z01_Z1"), ЗН.ПЛОЩА_НЕПРИДАТНА)

    def test_конфлікт_площі_зони_не_перезаписується_тихо(self):
        зв = порахувати(площі=self._карта(
            dict(ПЛОЩІ), конфлікти=[{"zone_id": "SYN-Z01_Z2", "seen": 25.0,
                                     "also": 30.0}]))
        self.assertEqual(зв["area_coverage"]["problems"].get("SYN-Z01_Z2"),
                         ЗН.ПЛОЩА_КОНФЛІКТ)
        self.assertFalse(зв["area_is_complete_and_reconciled"])

    def test_читач_площ_не_перезаписує_розбіжність(self):
        """Два рядки з різною площею на один `zone_id` → конфлікт."""
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            шлях = pathlib.Path(тека, *НД.ШЛЯХ_ПЛОЩ_ЗОН)
            шлях.parent.mkdir(parents=True, exist_ok=True)
            шлях.write_text(json.dumps([
                {"field_id": ПОЛЕ, "zone_id": "Z1", "площа_зони_га": 10.0},
                {"field_id": ПОЛЕ, "zone_id": "Z1", "площа_зони_га": 12.0},
                {"field_id": ПОЛЕ, "zone_id": "Z2", "площа_зони_га": 20.0},
            ], ensure_ascii=False), encoding="utf-8")
            карта = НД.зональні_площі(тека)
        self.assertEqual(карта[ПОЛЕ]["Z1"], 10.0)
        self.assertEqual(len(карта[ПОЛЕ]["_conflicts"]), 1)
        self.assertEqual(карта[ПОЛЕ]["_conflicts"][0]["also"], 12.0)

    def test_джерело_площ_підписане_відпечатком(self):
        import json
        import tempfile

        with tempfile.TemporaryDirectory() as тека:
            шлях = pathlib.Path(тека, *НД.ШЛЯХ_ПЛОЩ_ЗОН)
            шлях.parent.mkdir(parents=True, exist_ok=True)
            шлях.write_text(json.dumps(
                [{"field_id": ПОЛЕ, "zone_id": "Z1", "площа_зони_га": 10.0}],
                ensure_ascii=False), encoding="utf-8")
            джерело = НД.зональні_площі(тека)[ПОЛЕ]["_source"]
        self.assertTrue(джерело["fingerprint"])
        self.assertTrue(джерело["is_a_new_snapshot_dependency"])
        self.assertTrue(джерело["path"])

    def test_незвірена_площа_не_проходить_як_повна(self):
        зв = порахувати(контур=400.0)
        с = зв["area_coverage"]
        self.assertFalse(с["reconciles_with_the_contour"])
        self.assertFalse(зв["area_is_complete_and_reconciled"])

    def test_незвірена_площа_дає_гектар_ПОКРИТТЯ_а_не_поля(self):
        """Зони покрили частину поля — значить число на ПОКРИТИЙ гектар."""
        зв = порахувати(контур=400.0)
        z = зв["scenarios"][ЗН.Z]
        self.assertEqual(z["per_hectare_basis"], "COVERED_ZONE_AREA_ONLY")
        self.assertFalse(z["represents_the_whole_field"])
        self.assertEqual(z["per_hectare_denominator_ha"], 100.0)
        self.assertEqual(z["field_contour_ha"], 400.0)
        self.assertIn("do NOT reconcile", z["per_hectare_basis_why"])
        к = зв["contrasts"]["Z-U1"]
        self.assertEqual(к["per_hectare_basis"], "COVERED_ZONE_AREA_ONLY")
        self.assertFalse(к["represents_the_whole_field"])

    def test_звірена_площа_дає_гектар_поля(self):
        z = порахувати()["scenarios"][ЗН.Z]
        self.assertEqual(z["per_hectare_basis"], "FULL_FIELD_RECONCILED")
        self.assertTrue(z["represents_the_whole_field"])
        self.assertTrue(порахувати()["contrasts"]["Z-U1"][
            "represents_the_whole_field"])

    def test_без_жодної_площі_поле_не_агрегується(self):
        зв = порахувати(площі={ПОЛЕ: {"_source": dict(ДЖЕРЕЛО_ПЛОЩ),
                                      "_conflicts": []}})
        self.assertEqual(зв["state"], "NOT_CALCULATED")
        self.assertEqual(зв["blocked_reason"], ЗН.НЕМА_ПЛОЩІ)
        self.assertFalse(зв["equal_area_split_used"])

    def test_одна_зона_не_дає_диференціації(self):
        зв = порахувати(зони=[ЗОНИ_РІЗНІ[0]])
        self.assertEqual(зв["blocked_reason"], ЗН.НЕМА_ЗОН)


# ── F · ДВА АЛГОРИТМИ АВТОРИТЕТУ НЕ ЗМІШУЮТЬСЯ · M1 ────────────────────

class ДваШляхиНорми(unittest.TestCase):

    def test_буферний_шлях_розпізнається(self):
        шлях = ЗН.шлях_норми(ЗН.потреба_зони(ЗОНИ_РІЗНІ[0], КУЛЬТУРА))
        self.assertEqual(шлях["path"], ЗН.ШЛЯХ_БУФЕР)
        self.assertEqual(шлях["efficiency"], ЗН.ЕФЕКТИВНІСТЬ_БУФЕР)

    def test_водний_шлях_має_нуль_у_нижній_межі(self):
        """Без надлишку водню в рахунку нуль — допустимий результат."""
        слабкий = зона("SYN-Z01_Z1", 20.0, 5.2, буф=7.1)
        шлях = ЗН.шлях_норми(ЗН.потреба_зони(слабкий, КУЛЬТУРА))
        self.assertEqual(шлях["path"], ЗН.ШЛЯХ_ВОДНИЙ)
        self.assertEqual(шлях["efficiency"]["low"], 0.0)
        self.assertIn("ZERO_POSSIBLE", шлях["confidence"])

    def test_шлях_змінює_числову_невизначеність(self):
        """Зміна шляху норми МУСИТЬ змінювати діапазон, не лише мітку."""
        буф, вод = ЗН.ЕФЕКТИВНІСТЬ_БУФЕР, ЗН.ЕФЕКТИВНІСТЬ_ВОДНИЙ
        self.assertNotEqual(буф, вод)
        self.assertLess(вод["low"], буф["low"])
        self.assertLess(вод["central"], буф["central"])

    def test_водний_шлях_дає_менший_відгук_за_той_самий_внесок(self):
        """Та сама зона, та сама норма — слабший шлях дає менше."""
        з = зона("SYN-Z01_Z1", 20.0, 5.2, буф=5.8)
        п = ЗН.потреба_зони(з, КУЛЬТУРА)
        буферний = ЗН.шлях_норми(п)
        водний = dict(буферний, path=ЗН.ШЛЯХ_ВОДНИЙ,
                      efficiency=dict(ЗН.ЕФЕКТИВНІСТЬ_ВОДНИЙ))
        норма = п["норма_CaCO3_кг_га"]
        а = ЗН.відгук_зони(з, КУЛЬТУРА, норма, норма,
                           буферний["efficiency"]["central"], шлях=буферний)
        б = ЗН.відгук_зони(з, КУЛЬТУРА, норма, норма,
                           водний["efficiency"]["central"], шлях=водний)
        self.assertGreater(а["recovered"], б["recovered"])

    def test_прапорці_авторитету_не_губляться(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"]
        for р in z:
            self.assertIn("authority_flags", р)
            self.assertIsNotNone(р["requirement_path"])

    def test_дві_шкали_кислотності_не_рівняються(self):
        е = ЗН.ЕВРИСТИКА
        self.assertIn("never equated", е["two_scales_of_one_acidity"])
        self.assertTrue(е["why_defensible_on_the_buffer_path"])
        self.assertTrue(е["why_weaker_on_the_water_path"])

    def test_евристика_це_наша_модель(self):
        е = ЗН.ЕВРИСТИКА
        self.assertEqual(е["kind"], "ORIGINAL_EXPLORATORY_HEURISTIC")
        self.assertFalse(е["is_a_published_function"])
        self.assertFalse(е["is_a_measured_response"])
        self.assertTrue(е["verification_task"])


# ── G · ЧАСОВА ЧИННІСТЬ · M2 ────────────────────────────────────────────

class ЧасоваЧинність(unittest.TestCase):

    def test_проба_пізніша_за_сезон_це_ретроспективне_припущення(self):
        пізні = [dict(з, дата_відбору="2026-09-02") for з in ЗОНИ_РІЗНІ]
        ч = порахувати(зони=пізні)["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ПІСЛЯ_СЕЗОНУ)
        self.assertFalse(ч["measured_in_the_baseline_season"])
        self.assertFalse(ч["is_strict_historical_p2"])
        self.assertEqual(ч["uncertainty"], "HIGH")

    def test_проба_до_сезону_не_позначається_ретроспективною(self):
        ранні = [dict(з, дата_відбору="2022-09-02") for з in ЗОНИ_РІЗНІ]
        ч = порахувати(зони=ранні)["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ДО_СЕЗОНУ)
        self.assertTrue(ч["measured_in_the_baseline_season"])
        self.assertEqual(ч["uncertainty"], "AS_SAMPLED")

    def test_зміна_дати_проби_змінює_статус_а_не_лише_текст(self):
        рано = порахувати(зони=[dict(з, дата_відбору="2021-05-01")
                                for з in ЗОНИ_РІЗНІ])["temporal_validity"]
        пізно = порахувати(зони=[dict(з, дата_відбору="2026-05-01")
                                 for з in ЗОНИ_РІЗНІ])["temporal_validity"]
        self.assertNotEqual(рано["state"], пізно["state"])
        self.assertNotEqual(рано["uncertainty"], пізно["uncertainty"])

    def test_без_дати_проби_стан_невідомий(self):
        ч = порахувати(зони=[dict(з, дата_відбору=None)
                             for з in ЗОНИ_РІЗНІ])["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_НЕВІДОМИЙ)


# ── H · ГОРИЗОНТ І КАНДИДАТ U1 · M3 ────────────────────────────────────

class ГоризонтІКандидат(unittest.TestCase):

    def test_горизонт_оголошений_і_не_прогноз_наступного_сезону(self):
        г = порахувати()["horizon"]
        self.assertIn("effective neutralisation", г["declared_horizon"])
        self.assertFalse(г["is_a_next_season_forecast"])
        self.assertTrue(г["assumed_application_mode"])

    def test_контраст_несе_горизонт(self):
        self.assertTrue(порахувати()["contrasts"]["Z-U1"]["horizon"])

    def test_U1_це_кандидат_із_композиту_а_не_оптимум(self):
        к = порахувати()["uniform_candidate"]
        self.assertFalse(к["is_the_optimal_uniform_rate"])
        self.assertIn("composite-derived candidate", к["caveat"])
        self.assertIn("not a universal verdict", к["caveat"])

    def test_U1_рівномірна_отже_однакова_на_всіх_зонах(self):
        z = порахувати()["scenarios"][ЗН.U1]["zones"]
        self.assertEqual(len({р["rate_product_kg_ha"] for р in z}), 1)


# ── I · ТРИ КОНТРАСТИ · ТЕЛЕСКОПІЧНІ ───────────────────────────────────

class ТриКонтрасти(unittest.TestCase):

    def test_контрасти_телескопічні_за_фізикою(self):
        к = порахувати()["contrasts"]
        for м in ЗН.МІТКИ:
            а = к["U1-U0"]["delta_y_t_ha"][м]
            б = к["Z-U1"]["delta_y_t_ha"][м]
            в = к["Z-U0"]["delta_y_t_ha"][м]
            if None in (а, б, в):
                continue
            self.assertAlmostEqual(а + б, в, places=6)

    def test_контрасти_не_незалежні_вигоди(self):
        к = порахувати()["contrasts"]
        for м in ("U1-U0", "Z-U1", "Z-U0"):
            self.assertFalse(к[м]["is_an_independent_benefit"])
            self.assertTrue(к[м]["telescoping_with_the_other_contrasts"])

    def test_однаково_кислі_зони_не_дають_додаткового_відгуку(self):
        зв = порахувати(зони=ЗОНИ_ОДНАКОВО_КИСЛІ,
                        польова=зона("composite", 20.0, 5.3, буф=5.9))
        for м in ЗН.МІТКИ:
            self.assertAlmostEqual(
                зв["contrasts"]["Z-U1"]["delta_y_t_ha"][м], 0.0, places=6)

    def test_некислі_зони_не_дають_ні_ресурсу_ні_відгуку(self):
        зв = порахувати(зони=ЗОНИ_ОДНАКОВІ,
                        польова=зона("composite", 2.0, 6.4, буф=6.9))
        self.assertEqual(зв["scenarios"][ЗН.Z]["resource_caco3_kg_field"],
                         0.0)
        self.assertAlmostEqual(
            зв["contrasts"]["Z-U0"]["delta_y_t_ha"]["central"], 0.0, places=6)

    def test_відгук_може_бути_відʼємним(self):
        """Рівномірна норма може дати БІЛЬШЕ, ніж зональна: тоді Z−U1 < 0."""
        зони = [зона("SYN-Z01_Z1", 24.0, 5.1, буф=5.6),
                зона("SYN-Z01_Z2", 24.0, 5.1, буф=5.6),
                зона("SYN-Z01_Z3", 24.0, 5.1, буф=5.6)]
        зв = порахувати(зони=зони,
                        польова=зона("composite", 30.0, 4.7, буф=5.0))
        к = зв["contrasts"]["Z-U1"]["delta_y_t_ha"]["central"]
        self.assertIsNotNone(к)
        self.assertLessEqual(к, 0.0)

    def test_зональність_не_вигідна_за_визначенням(self):
        с = ЗН.специфікація()
        self.assertFalse(с["zonal_management_is_profitable_by_definition"])
        self.assertTrue(с["all_three_contrasts_may_be_negative"])


# ── J · ВІДГУК ЙДЕ ЗА ХІМІЄЮ ЗОНИ ──────────────────────────────────────

class ВідгукЗаХімієюЗони(unittest.TestCase):

    def test_кисліша_зона_має_більшу_потребу(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"]
        за = {р["zone_id"]: р for р in z}
        self.assertGreater(за["SYN-Z01_Z1"]["zone_requirement_caco3_kg_ha"],
                           за["SYN-Z01_Z2"]["zone_requirement_caco3_kg_ha"])
        self.assertEqual(за["SYN-Z01_Z3"]["zone_requirement_caco3_kg_ha"],
                         0.0)

    def test_релевантна_зміна_хімії_змінює_ресурс_і_відгук(self):
        базово = порахувати()["scenarios"][ЗН.Z]
        кисліше = [ЗОНИ_РІЗНІ[0], ЗОНИ_РІЗНІ[1],
                   зона("SYN-Z01_Z3", 12.0, 5.8, буф=6.4)]
        інакше = порахувати(зони=кисліше)["scenarios"][ЗН.Z]
        self.assertGreater(інакше["resource_caco3_kg_field"],
                           базово["resource_caco3_kg_field"])
        self.assertGreater(
            інакше["delta_y_t_ha_area_weighted"]["central"],
            базово["delta_y_t_ha_area_weighted"]["central"])

    def test_нерелевантна_зміна_не_створює_ефекту(self):
        інші = [dict(з, Zn=99.0, P_Bray=55.0) for з in ЗОНИ_РІЗНІ]
        a = порахувати()["scenarios"][ЗН.Z]
        b = порахувати(зони=інші)["scenarios"][ЗН.Z]
        self.assertEqual(a["resource_caco3_kg_field"],
                         b["resource_caco3_kg_field"])
        self.assertEqual(a["delta_y_t_ha_area_weighted"],
                         b["delta_y_t_ha_area_weighted"])

    def test_надлишок_понад_потребу_врожаю_не_додає(self):
        з = ЗОНИ_РІЗНІ[0]
        п = ЗН.потреба_зони(з, КУЛЬТУРА)
        шлях = ЗН.шлях_норми(п)
        потр = п["норма_CaCO3_кг_га"]
        рівно = ЗН.відгук_зони(з, КУЛЬТУРА, потр, потр, 1.0, шлях=шлях)
        удвічі = ЗН.відгук_зони(з, КУЛЬТУРА, потр * 2, потр, 1.0, шлях=шлях)
        self.assertEqual(рівно["recovered"], удвічі["recovered"])
        self.assertFalse(ЗН.ЕВРИСТИКА["excess_above_requirement_adds_yield"])

    def test_чутливість_має_три_межі(self):
        дy = порахувати()["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]
        self.assertEqual(sorted(дy), ["central", "high", "low"])
        self.assertLess(дy["low"], дy["high"])


# ── K · ПЕРЕТИН І ТОЖСАМІСТЬ · M4 ──────────────────────────────────────

class ПеретинІТожсамість(unittest.TestCase):

    def test_тожсамість_це_ключ_механізму_а_не_екземпляра(self):
        зв = порахувати()
        self.assertEqual(зв["effect_identity"], "effect.acidity_correction")
        п = зв["overlap"]
        self.assertTrue(п["effect_identity_is_a_shared_mechanism_key"])
        self.assertFalse(п["effect_identity_is_an_instance_id"])
        self.assertFalse(п["precision_books_it_again"])

    def test_зерно_запису_стабільне_й_складене(self):
        зв = порахувати()
        self.assertIn(ПОЛЕ, зв["case_grain"])
        self.assertIn(КУЛЬТУРА, зв["case_grain"])
        self.assertIn(str(СЕЗОН), зв["case_grain"])
        self.assertIn("action.liming", зв["case_grain"])
        self.assertEqual(зв["case_grain"], порахувати()["case_grain"])

    def test_зерно_зони_відрізняє_зону_і_сценарій(self):
        зв = порахувати()
        z = зв["scenarios"][ЗН.Z]["zones"]
        u1 = зв["scenarios"][ЗН.U1]["zones"]
        self.assertNotEqual(z[0]["case_grain"], z[1]["case_grain"])
        self.assertNotEqual(z[0]["case_grain"], u1[0]["case_grain"])

    def test_те_саме_поле_у_двох_господарствах_не_змішується(self):
        а = порахувати(farm="SYN-A")
        б = порахувати(farm="SYN-B")
        self.assertEqual(а["canonical_field_id"], б["canonical_field_id"])
        self.assertNotEqual(а["farm"], б["farm"])
        self.assertNotEqual(а["case_grain"], б["case_grain"])

    def test_провенанс_по_метриці_а_не_на_весь_напрям(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"][0]
        self.assertIn("MODELLED", z["origin"])
        self.assertTrue(z["delta_y_is_modelled_not_measured"])
        self.assertTrue(
            z["baseline_yield_is_the_field_yield_not_a_zone_yield"])

    def test_зональний_врожай_не_виміряний(self):
        зв = порахувати()
        self.assertFalse(зв["zonal_yield_was_measured"])
        self.assertTrue(зв["zonal_yield_is_modelled"])

    def test_культура_сезон_знімок_і_версія_їдуть_із_числом(self):
        зв = порахувати()
        self.assertEqual(зв["crop"], КУЛЬТУРА)
        self.assertEqual(зв["season"], СЕЗОН)
        self.assertEqual(зв["data_snapshot_id"], "SYN")
        self.assertEqual(зв["version"], ЗН.ВЕРСІЯ)

    def test_без_ціни_культури_фізика_лишається(self):
        зв = порахувати(ціна=None)
        self.assertIsNotNone(
            зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]["central"])
        к = зв["contrasts"]["Z-U1"]
        self.assertIsNotNone(к["delta_y_t_ha"]["central"])
        self.assertNotEqual(к["gross_state"]["central"], "VALUED")

    def test_U0_це_оголошена_база_а_не_практика(self):
        зв = порахувати()
        self.assertFalse(зв["u0_is_a_documented_practice"])
        self.assertTrue(зв["u0_is_an_explicit_scenario_baseline"])
        self.assertIn("no liming column", зв["u0_basis"])

    def test_просторове_лише_для_точного_управління(self):
        self.assertIsNone(ФН._просторове({"direction_key": "liming"}))

    def test_без_зональної_агрономії_просторове_каже_чому(self):
        сп = ФН._просторове({"direction_key": "precision", "quantities": {}})
        self.assertEqual(сп["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertTrue(сп["why_not_calculated"])
        self.assertIsNone(сп["uah_per_ha"])


# ── J · P0-A · ОДНА ЗОНА — ОДИН МЕТОД ВІДГУКУ В УСІХ СЦЕНАРІЯХ ──────────
#
# Дефект, який ці сторожі ловлять: U1 брав шлях норми КОМПОЗИТНОЇ проби
# разом із її таблицею ефективності, тому та сама зона при ТІЙ САМІЙ
# внесеній нормі CaCO₃ давала в U1 і в Z різний модельний врожай. Контраст
# `Z−U1` тоді частково мірив підміну моделі, а не зональне виконання.

# Зона на ВОДНОМУ шляху зі стелею бенда ЄКО: вона дає ЧИСЛО, але за
# слабшою таблицею ефективності (0,0 / 0,5 / 0,9), не за буферною.
ЗОНА_ВОДНА = зона("SYN-Z01_Z1", 20.0, 4.8, буф=7.2)
# Композит — на БУФЕРНОМУ шляху (0,6 / 0,8 / 1,0).
КОМПОЗИТ_БУФЕРНИЙ = зона("composite", 6.0, 6.1, буф=6.45)
ЗОНИ_ЗМІШАНІ_ШЛЯХИ = [ЗОНА_ВОДНА,
                      зона("SYN-Z01_Z2", 16.0, 5.6, буф=6.1),
                      зона("SYN-Z01_Z3", 24.0, 5.1, буф=5.6)]


def ГР_оцінити(сцен, д):
    """Оцінка сценарію ЧИННИМ ціновим авторитетом, без другого рахунку."""
    from app.core.напрями import гроші as ГР
    return ГР.оцінити_сценарій(сцен, д.ворота_ціни(КУЛЬТУРА))


def напрям_точності(**кв):
    """Напрям точного управління з ЖИВОГО зонального рушія."""
    from app.core.напрями import оцінювачі as ОЦ
    д = дані(**кв)
    о = ОЦ.точність(ЦІЛЬ, д)
    return {
        "direction_key": "precision", "crop": КУЛЬТУРА, "season": СЕЗОН,
        "conditional_scenarios": [ГР_оцінити(с, д) for с in о.scenarios],
        "quantities": {"zonal_agronomy": о.quantities["zonal_agronomy"]},
        "effect_estimates": [],
    }, д


class МетодВідгукуНеПідміняється(unittest.TestCase):

    def зведення(self):
        return порахувати(зони=ЗОНИ_ЗМІШАНІ_ШЛЯХИ,
                          польова=КОМПОЗИТ_БУФЕРНИЙ)

    def test_стенд_справді_має_два_різні_шляхи(self):
        """Без цього решта класу перевіряла б порожнє місце."""
        зона_шлях = ЗН.шлях_норми(ЗН.потреба_зони(ЗОНА_ВОДНА, КУЛЬТУРА))
        комп_шлях = ЗН.шлях_норми(
            ЗН.потреба_зони(КОМПОЗИТ_БУФЕРНИЙ, КУЛЬТУРА))
        self.assertEqual(зона_шлях["path"], ЗН.ШЛЯХ_ВОДНИЙ)
        self.assertEqual(комп_шлях["path"], ЗН.ШЛЯХ_БУФЕР)
        self.assertNotEqual(зона_шлях["efficiency"], комп_шлях["efficiency"])

    def test_та_сама_доза_дає_той_самий_відгук_у_U1_і_Z(self):
        """ГОЛОВНА сторожа P0-A · однакова норма → однаковий ΔY по межах."""
        зв = self.зведення()
        u1 = {р["zone_id"]: р for р in зв["scenarios"][ЗН.U1]["zones"]}
        z = {р["zone_id"]: р for р in зв["scenarios"][ЗН.Z]["zones"]}
        однакових = 0
        for ід, рz in z.items():
            рu = u1[ід]
            if (рu["rate_caco3_applied_kg_ha"]
                    != рz["rate_caco3_applied_kg_ha"]):
                continue
            однакових += 1
            self.assertEqual(
                рu["delta_y_t_ha"], рz["delta_y_t_ha"],
                "зона %s: та сама внесена норма, різний модельний ΔY" % ід)
        self.assertGreater(однакових, 0,
                           "стенд не дав жодної зони з однаковою нормою")

    def test_шлях_відгуку_зони_однаковий_в_усіх_сценаріях(self):
        зв = self.зведення()
        за_сценарієм = {}
        for вид in ЗН.СЦЕНАРІЇ:
            за_сценарієм[вид] = {р["zone_id"]: р["response_method_path"]
                                 for р in зв["scenarios"][вид]["zones"]}
        self.assertEqual(за_сценарієм[ЗН.U0], за_сценарієм[ЗН.Z])
        self.assertEqual(за_сценарієм[ЗН.U1], за_сценарієм[ЗН.Z])

    def test_водна_зона_не_отримує_буферної_ефективності_в_U1(self):
        """Поведінка, а не мітка: буферна таблиця дала б БІЛЬШИЙ відгук."""
        зв = self.зведення()
        ід = ЗОНА_ВОДНА["zone_id"]
        рu = next(р for р in зв["scenarios"][ЗН.U1]["zones"]
                  if р["zone_id"] == ід)
        рz = next(р for р in зв["scenarios"][ЗН.Z]["zones"]
                  if р["zone_id"] == ід)
        self.assertEqual(рu["requirement_path"], ЗН.ШЛЯХ_ВОДНИЙ)
        self.assertEqual(рz["requirement_path"], ЗН.ШЛЯХ_ВОДНИЙ)
        self.assertIsNotNone(рz["delta_y_t_ha"]["central"])
        # Якби в U1 підставилась буферна ефективність 0,8 замість водної
        # 0,5, центральний ΔY цієї зони був би більшим.
        self.assertEqual(рu["delta_y_t_ha"]["central"],
                         рz["delta_y_t_ha"]["central"])

    def test_композит_дає_рівно_норму_і_оголошує_це(self):
        зв = self.зведення()
        к = зв["uniform_candidate"]
        self.assertTrue(к["composite_supplies_the_rate_only"])
        self.assertTrue(к["composite_does_not_supply_the_response_method"])
        self.assertTrue(к["zone_response_method_is_always_the_zone_own"])
        for вид in ЗН.СЦЕНАРІЇ:
            for р in зв["scenarios"][вид]["zones"]:
                self.assertFalse(
                    р["response_method_borrowed_from_the_composite"])
                self.assertTrue(
                    р["response_method_is_the_zone_own_in_every_scenario"])

    def test_джерело_норми_назване_по_сценарію(self):
        зв = self.зведення()
        очікуване = {ЗН.U0: "DECLARED_BASELINE_ZERO",
                     ЗН.U1: "FIELD_COMPOSITE_UNIFORM_RATE",
                     ЗН.Z: "ZONE_OWN_PRACTICAL_RATE"}
        for вид, мітка in очікуване.items():
            for р in зв["scenarios"][вид]["zones"]:
                self.assertEqual(р["rate_source"], мітка)

    def test_контракт_оголошує_заборону_підміни(self):
        с = ЗН.специфікація()
        self.assertTrue(
            с["zone_response_method_is_the_zone_own_in_every_scenario"])
        self.assertTrue(с["composite_supplies_the_u1_rate_only"])


# ── K · P0-B · «ВАПНА НЕ ТРЕБА» ≠ «ВІДГУК НЕ ВИВОДИТЬСЯ» ────────────────
#
# Дефект, який ці сторожі ловлять: при ДОДАТНІЙ потребі від авторитету
# зона зі стелею бенда вище за її водень поверталась як «вапнувати не
# треба». Поле читало відсутність моделі як відсутність потреби.

# Водний шлях, потреба 4000 кг CaCO₃/га, друкований водень НИЖЧИЙ за
# стелю бенда: вапнувати ТРЕБА, а надлишку водню для містика немає.
ЗОНА_ВАПНО_БЕЗ_НАДЛИШКУ = зона("SYN-Z01_Z1", 6.0, 5.0, буф=7.1)
# Водний шлях, потреба НУЛЬ: законне «вапнувати не треба».
ЗОНА_БЕЗ_ПОТРЕБИ = зона("SYN-Z01_Z2", 3.0, 6.5, буф=7.3)


class НульПотребиПротиНулюМоделі(unittest.TestCase):

    def відгук(self, з):
        п = ЗН.потреба_зони(з, КУЛЬТУРА)
        шл = ЗН.шлях_норми(п)
        пр = ЗН.практична(п.get("норма_CaCO3_кг_га"), з["ЄКО"])
        return п, шл, ЗН.відгук_зони(
            з, КУЛЬТУРА, пр["caco3_applied_kg_ha"],
            п.get("норма_CaCO3_кг_га"),
            (шл.get("efficiency") or {}).get("central", 0.0), шлях=шл)

    def test_додатна_потреба_без_надлишку_не_стає_нулем(self):
        """ГОЛОВНА сторожа P0-B."""
        п, шл, в = self.відгук(ЗОНА_ВАПНО_БЕЗ_НАДЛИШКУ)
        self.assertEqual(шл["path"], ЗН.ШЛЯХ_ВОДНИЙ)
        self.assertGreater(п["норма_CaCO3_кг_га"], 0.0)
        self.assertEqual(в["state"], ЗН.ВАПНО_БЕЗ_НАДЛИШКУ)
        self.assertNotEqual(в["state"], ЗН.ВІДГУК_НУЛЬ)
        self.assertIsNone(в["recovered"])
        self.assertIn("NOT the same as no lime being required", в["why"])

    def test_нульова_потреба_авторитету_це_законний_нуль(self):
        п, _, в = self.відгук(ЗОНА_БЕЗ_ПОТРЕБИ)
        self.assertEqual(п["норма_CaCO3_кг_га"], 0.0)
        self.assertEqual(в["state"], ЗН.ВІДГУК_НУЛЬ)
        self.assertEqual(в["recovered"], 0.0)

    def test_без_стелі_бенда_відгук_не_виводиться_і_не_нуль(self):
        """Стеля `None` означає «немає на чому стояти», не «не треба»."""
        з = ЗОНА_ВАПНО_БЕЗ_НАДЛИШКУ
        п = ЗН.потреба_зони(з, КУЛЬТУРА)
        шл = dict(ЗН.шлях_норми(п), cec_band_ceiling_h_percent=None)
        в = ЗН.відгук_зони(з, КУЛЬТУРА, 1000.0, п["норма_CaCO3_кг_га"],
                           0.5, шлях=шл)
        self.assertEqual(в["state"], ЗН.ВАПНО_БЕЗ_МОДЕЛІ)
        self.assertIsNone(в["recovered"])
        self.assertIn("DOES require liming", в["why"])

    def test_стан_без_числа_не_зважується_площею(self):
        зв = порахувати(зони=[ЗОНА_ВАПНО_БЕЗ_НАДЛИШКУ, ЗОНА_БЕЗ_ПОТРЕБИ,
                              зона("SYN-Z01_Z3", 24.0, 5.1, буф=5.6)])
        покр = зв["scenarios"][ЗН.Z]["delta_y_coverage"]
        self.assertFalse(покр["all_zones_quantified"])
        self.assertEqual(покр["field_total_withheld_reason"],
                         ЗН.ЧАСТКОВЕ_ПОКРИТТЯ)
        self.assertIn(ЗН.ВАПНО_БЕЗ_НАДЛИШКУ, покр["zones_without_a_number"])
        self.assertGreaterEqual(
            покр["liming_is_indicated_but_unmodelled_zones"], 1)
        self.assertTrue(
            покр["a_zone_without_a_number_is_not_a_zone_without_a_need"])
        # Поле НЕ отримує суми, бо частина зон без числа.
        self.assertIsNone(
            зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]["central"])

    def test_контракт_розрізняє_два_нулі(self):
        с = ЗН.специфікація()
        self.assertTrue(
            с["explicit_no_lime_requires_a_non_positive_authority_"
              "requirement"])
        self.assertTrue(
            с["a_missing_cec_band_ceiling_is_not_no_lime_required"])
        self.assertIn(ЗН.ВАПНО_БЕЗ_МОДЕЛІ,
                      с["states_where_liming_is_indicated_without_a_number"])
        self.assertNotIn(ЗН.ВАПНО_БЕЗ_МОДЕЛІ, с["states_that_carry_a_number"])


# ── L · P0-C · ЗА ЯКИЙ ГЕКТАР ЦЯ ГРИВНЯ ────────────────────────────────

class ОбсягГрошовогоЗаголовка(unittest.TestCase):

    def test_звірена_площа_дає_обсяг_поля(self):
        н, д = напрям_точності()
        з = ФН.заголовок(н, ворота=д.ворота_ціни(КУЛЬТУРА))
        self.assertEqual(з["primary_scope"], ФН.ОБСЯГ_ПОЛЕ)
        self.assertTrue(з["primary_represents_the_whole_field"])
        self.assertTrue(
            з["primary_may_be_multiplied_by_the_declared_field_area"])

    def test_часткове_покриття_дає_обсяг_ПОКРИТОГО_гектара(self):
        """ГОЛОВНА сторожа P0-C · 31 % поля не стає гривнею на все поле."""
        н, д = напрям_точності(контур=КОНТУР * 3.0)
        з = ФН.заголовок(н, ворота=д.ворота_ціни(КУЛЬТУРА))
        self.assertEqual(з["primary_scope"], ФН.ОБСЯГ_ПОКРИТЕ)
        self.assertFalse(з["primary_represents_the_whole_field"])
        self.assertFalse(
            з["primary_may_be_multiplied_by_the_declared_field_area"])
        self.assertAlmostEqual(з["primary_per_hectare_denominator_ha"],
                               sum(ПЛОЩІ.values()), places=4)
        self.assertTrue(з["primary"]["uah_per_ha_is_per_covered_hectare"])
        self.assertIn("COVERED hectare", з["primary"]["scope_why"])

    def test_частка_покриття_окремо_від_допуску_звірки(self):
        п = порахувати(контур=КОНТУР * 3.0)["area_coverage"]
        self.assertAlmostEqual(п["coverage_fraction_of_declared_area"],
                               round(sum(ПЛОЩІ.values()) / (КОНТУР * 3.0), 4))
        self.assertEqual(п["tolerance"], ЗН.ДОПУСК_ЗВІРКИ)
        self.assertTrue(п["tolerance_is_not_the_coverage_fraction"])
        self.assertNotEqual(п["coverage_fraction_of_declared_area"],
                            п["tolerance"])

    def test_ресурс_при_частковому_покритті_це_покриті_зони(self):
        м = porahuvaty_material()
        self.assertEqual(м["quantity_scope"], "COVERED_ZONES_ONLY")
        self.assertAlmostEqual(м["covered_zone_area_ha"],
                               sum(ПЛОЩІ.values()), places=4)

    def test_необʼявлений_обсяг_не_читається_як_усе_поле(self):
        обс = ФН._обсяг({"preplanning_gross_uah_per_ha": "100.00"})
        self.assertEqual(обс["headline_scope"], ФН.ОБСЯГ_НЕ_ОГОЛОШЕНО)
        self.assertIsNone(обс["represents_the_whole_field"])
        self.assertFalse(обс["may_be_multiplied_by_the_declared_field_area"])

    def test_заявлена_площа_не_видається_за_обмір(self):
        п = порахувати()["area_coverage"]
        self.assertFalse(п["declared_field_area_is_a_measured_contour"])
        self.assertEqual(п["declared_field_area_source"],
                         "FARM_FIELD_CARD_DECLARED_AREA")
        self.assertEqual(п["declared_field_area_ha"], п["field_contour_ha"])


def porahuvaty_material():
    return porahuvaty_contrast()["material_difference"]


def porahuvaty_contrast():
    return порахувати(контур=КОНТУР * 3.0)["contrasts"]["Z-U1"]


# ── M · P1-1 · ДІАПАЗОН У ГРИВНІ ДОХОДИТЬ ДО ЗАГОЛОВКА ─────────────────

class ДіапазонДоходитьДоГривні(unittest.TestCase):

    def test_сценарій_несе_канонічний_interval_t_ha(self):
        from app.core.напрями import оцінювачі as ОЦ
        о = ОЦ.точність(ЦІЛЬ, дані())
        сцен = next(с for с in о.scenarios if с["action_id"] == ЗН.ДІЯ)
        інт = (сцен.get("uncertainty") or {}).get("interval_t_ha")
        self.assertIsInstance(інт, dict)
        self.assertEqual(sorted(інт), ["central", "high", "low"])
        self.assertEqual(інт, сцен["uncertainty"]["delta_y_t_ha_by_bound"])

    def test_заголовок_несе_межі_в_гривні(self):
        н, д = напрям_точності()
        п = ФН.заголовок(н, ворота=д.ворота_ціни(КУЛЬТУРА))["primary"]
        self.assertIsNotNone(п["sensitivity_range_t_ha"])
        self.assertEqual(sorted(п["sensitivity_range_t_ha"]),
                         ["central", "high", "low"])
        self.assertIsNotNone(п["sensitivity_range_uah_per_ha"])

    def test_відʼємна_нижня_межа_лишається_в_тоннах(self):
        """Знак не губиться: у гривні межа `null` із причиною, у тоннах є."""
        import decimal

        from app.core.напрями import гроші as ГР
        межі, причини = ГР._діапазон_сценарію(
            {"interval_t_ha": {"low": -0.2, "central": 0.1, "high": 0.4}},
            decimal.Decimal("7500.00"))
        self.assertIsNone(межі["low"])
        self.assertIn("negative", причини["low"])
        self.assertIsNotNone(межі["central"])


# ── N · P1-2 · ЧАСОВА ЧИННІСТЬ ПО ЗОНАХ · ЗМІШАНЕ НЕ ЗГОРТАЄТЬСЯ ───────

class ЧасоваЧинністьПоЗонах(unittest.TestCase):

    def test_змішане_покриття_не_стає_найкращим_випадком(self):
        """ГОЛОВНА сторожа P1-2."""
        змішані = [
            зона("SYN-Z01_Z1", 24.0, 5.1, буф=5.6, відбір="2021-04-01"),
            зона("SYN-Z01_Z2", 16.0, 5.6, буф=6.1, відбір="2026-09-02"),
            зона("SYN-Z01_Z3", 2.0, 6.4, буф=6.9, відбір=None)]
        ч = порахувати(зони=змішані)["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ЗМІШАНИЙ)
        self.assertTrue(ч["temporal_coverage_is_mixed"])
        self.assertFalse(ч["measured_in_the_baseline_season"])
        self.assertTrue(ч["soil_state_is_modelled_for_this_season"])
        self.assertEqual(ч["zones_later_than_the_season"], ["SYN-Z01_Z2"])
        self.assertEqual(ч["zones_without_a_sample_date"], ["SYN-Z01_Z3"])
        self.assertEqual(len(ч["per_zone"]), 3)

    def test_той_самий_рік_не_є_виміром_того_сезону(self):
        той = [dict(з, дата_відбору="%d-09-02" % СЕЗОН) for з in ЗОНИ_РІЗНІ]
        ч = порахувати(зони=той)["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ТОЙ_САМИЙ_РІК)
        self.assertFalse(ч["measured_in_the_baseline_season"])
        self.assertTrue(ч["soil_state_is_modelled_for_this_season"])
        self.assertIn("does not establish", ч["why"])

    def test_проба_пізніша_оголошує_припущення_стійкості(self):
        пізні = [dict(з, дата_відбору="2026-09-02") for з in ЗОНИ_РІЗНІ]
        ч = порахувати(зони=пізні)["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ПІСЛЯ_СЕЗОНУ)
        self.assertEqual(ч["assumed_persistence_scenario"],
                         ЗН.ПРИПУЩЕННЯ_СТІЙКОСТІ)
        self.assertFalse(ч["assumed_persistence_is_a_measurement"])
        self.assertEqual(ч["extra_historical_samples_created"], 0)
        self.assertTrue(
            ч["sample_rows_were_not_cloned_into_dated_observations"])

    def test_проба_до_сезону_лишається_виміром(self):
        ч = порахувати()["temporal_validity"]
        self.assertEqual(ч["state"], ЗН.ЧАС_ДО_СЕЗОНУ)
        self.assertTrue(ч["measured_in_the_baseline_season"])
        self.assertFalse(ч["soil_state_is_modelled_for_this_season"])
        self.assertIsNone(ч["assumed_persistence_scenario"])

    def test_модельний_стан_доходить_до_заголовка(self):
        пізні = [dict(з, дата_відбору="2026-09-02") for з in ЗОНИ_РІЗНІ]
        н, д = напрям_точності(зони=пізні)
        п = ФН.заголовок(н, ворота=д.ворота_ціни(КУЛЬТУРА))["primary"]
        self.assertTrue(п["soil_state_is_modelled_for_this_season"])
        self.assertEqual(п["soil_state_temporal_state"], ЗН.ЧАС_ПІСЛЯ_СЕЗОНУ)
        self.assertEqual(п["assumed_persistence_scenario"],
                         ЗН.ПРИПУЩЕННЯ_СТІЙКОСТІ)

    def test_жодна_часова_оцінка_не_є_суворою_історією(self):
        for зони_ in (ЗОНИ_РІЗНІ,
                      [dict(з, дата_відбору="2026-09-02")
                       for з in ЗОНИ_РІЗНІ]):
            ч = порахувати(зони=зони_)["temporal_validity"]
            self.assertFalse(ч["is_strict_historical_p2"])


# ── O · P1-3 · НЕЙТРАЛІЗУЮЧА ЗДАТНІСТЬ — ПРИПУЩЕННЯ, НЕ ПАСПОРТ ────────

class ЧутливістьДоСпецифікації(unittest.TestCase):

    def test_специфікація_оголошена_пошуковою(self):
        с = ЗН.ДОВІДКОВА_СПЕЦИФІКАЦІЯ
        self.assertTrue(с["is_exploratory"])
        self.assertFalse(с["is_a_measured_material_passport"])
        self.assertFalse(с["calibrated_on_this_farm"])
        self.assertTrue(с["response_is_sensitive_to_this_value"])
        self.assertFalse(с["is_a_price"])
        self.assertFalse(с["carries_a_cost"])

    def test_інша_CCE_змінює_норму_і_відгук(self):
        """Чутливість ПЕРЕВІРЕНА, а не оголошена."""
        слабка = dict(ЗН.ДОВІДКОВА_СПЕЦИФІКАЦІЯ, CaO=21.0)
        д = дані()
        б = ЗН.зональна_економіка(д, ЦІЛЬ)["scenarios"][ЗН.Z]
        і = ЗН.зональна_економіка(д, ЦІЛЬ, спец=слабка)["scenarios"][ЗН.Z]
        self.assertNotEqual(б["resource_caco3_kg_field"],
                            і["resource_caco3_kg_field"])
        self.assertNotEqual(б["delta_y_t_ha_area_weighted"]["central"],
                            і["delta_y_t_ha_area_weighted"]["central"])
        # Слабший меліорант закриває МЕНШУ частку потреби.
        self.assertLess(і["resource_caco3_kg_field"],
                        б["resource_caco3_kg_field"])

    def test_специфікація_не_приносить_ціни(self):
        зв = порахувати()
        for вид in ЗН.СЦЕНАРІЇ:
            self.assertTrue(зв["scenarios"][вид][
                "product_mass_uses_a_declared_specification_not_a_purchase"])


# ── P · ПРАВИЛО ВЛАСНИКА · ОДНА ПОТОЧНА ПОДІЯ ВНЕСЕННЯ ─────────────────

class ОднаПодіяВнесення(unittest.TestCase):

    def test_друга_подія_тут_не_планується(self):
        о = порахувати()["single_application_event"]
        self.assertTrue(о["single_current_application_event"])
        self.assertTrue(о["multiple_spreader_passes_are_one_event"])
        self.assertFalse(о["second_event_is_scheduled_here"])
        self.assertFalse(о["annual_repeat_application_is_planned"])
        self.assertTrue(о["revisit_requires_a_new_soil_analysis"])

    def test_закрита_частка_це_чутливість_а_не_план_років(self):
        зв = порахувати()
        о = зв["single_application_event"]
        self.assertTrue(
            о["applied_share_of_requirement_is_a_response_sensitivity"])
        self.assertFalse(
            о["applied_share_of_requirement_is_a_multi_year_plan"])
        # Частка справді менша за одиницю хоч на одній зоні стенда.
        частки = [р["closed_share_of_requirement"]
                  for р in зв["scenarios"][ЗН.Z]["zones"]]
        self.assertTrue(any(ч is not None and ч < 1.0 for ч in частки))

    def test_параметри_методу_не_калібровані_на_цьому_господарстві(self):
        м = порахувати()["method_parameter_scope"]
        self.assertFalse(м["calibrated_on_this_farm"])
        self.assertFalse(м["is_a_universal_fieldfactor_default"])
        self.assertFalse(м["copied_into_this_farm_as_universal_truth"])
        self.assertTrue(м["owner_method_choice_needed_before_execution"])
        self.assertIn("стеля_практичної_норми", м["farm_scoped_sections"])
        self.assertIn("стеля_водню_за_бендом", м["farm_scoped_sections"])
        for розділ in ("стеля_практичної_норми", "стеля_водню_за_бендом"):
            self.assertEqual(м["sections"][розділ]["scope"], "FARM")
            self.assertTrue(м["sections"][розділ]["джерело"])


# ── Q · ПРОСТОРОВА ОПОРА ПРОБИ · ЗОНА, А НЕ СЛІД ПРОБОВІДБІРНИКА ───────

class ПростороваОпора(unittest.TestCase):

    def test_опора_зони_оголошена_і_без_рівних_часток(self):
        о = порахувати()["spatial_support"]
        self.assertEqual(о["sample_support_grain"],
                         "MANAGEMENT_ZONE_COMPOSITE")
        self.assertTrue(о["one_composite_sample_per_zone"])
        self.assertEqual(о["zone_polygon_meaning"], "MANAGEMENT_ZONE_EXTENT")
        self.assertFalse(о["zone_polygons_are_sample_collection_footprints"])
        self.assertFalse(о["spatial_interpolation_used"])
        self.assertFalse(о["equal_share_split_used"])
        self.assertTrue(о["sample_count_is_not_the_zone_count"])

    def test_опора_несе_докази_своєї_класифікації(self):
        о = порахувати()["spatial_support"][
            "evidence_for_this_classification"]
        self.assertAlmostEqual(о["zone_area_sum_ha"], sum(ПЛОЩІ.values()),
                               places=4)
        self.assertEqual(о["declared_field_area_ha"], КОНТУР)
        self.assertAlmostEqual(о["coverage_fraction_of_declared_area"],
                               round(sum(ПЛОЩІ.values()) / КОНТУР, 4))


# ── R · Y4 · ВИХІДНА БАЗА ΔY НЕ Є ЕТАЛОНОМ І НЕ ДОДАЄТЬСЯ ДО НЕДОБОРУ ──

class БазаПротиЕталона(unittest.TestCase):

    def test_база_дельти_це_фактичний_урожай_а_не_еталон(self):
        б = порахувати()["yield_baseline"]
        self.assertEqual(б["delta_y_baseline_t_ha"], 5.0)
        self.assertEqual(б["delta_y_baseline_is"],
                         "FIELD_ACTUAL_YIELD_OF_THE_BASELINE_SEASON")
        self.assertFalse(б["delta_y_baseline_is_the_y4_reference"])
        self.assertEqual(б["y4_reference_t_ha"], 6.0)

    def test_другого_рушія_еталона_не_зʼявилось(self):
        б = порахувати()["yield_baseline"]
        self.assertFalse(б["second_yield_gap_created"])
        self.assertFalse(б["second_reference_authority_created"])
        self.assertTrue(б["action_upside_is_not_the_historical_shortfall"])
        self.assertTrue(
            б["action_upside_must_not_be_added_to_the_shortfall"])

    def test_U0_не_є_спостереженою_практикою(self):
        зв = порахувати()
        self.assertFalse(зв["u0_is_observed_field_practice"])
        self.assertIn("UNRECORDED", зв["u0_why_not_observed"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
