# -*- coding: utf-8 -*-
"""Сторожі зональної економіки U0 / U1 / Z.

УСІ ДАНІ В ЦЬОМУ ФАЙЛІ СИНТЕТИЧНІ. Жодне число тут не є результатом
Агроінвесту й не може бути подане як результат господарства.

Тести перевіряють ПОВЕДІНКУ РОЗРАХУНКУ, а не наявність ключів:
зміна хімії зони змінює потрібний вихід, нерелевантна зміна — ні,
зональна робота може бути вигідною, нейтральною і збитковою, ресурс
рахується як Σ(площа × норма) на НЕРІВНИХ площах, а без площі поле не
агрегується рівними частками.
"""
import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import гроші as ГР  # noqa: E402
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
# Меліорант із бюджетного довідника — теж синтетичний рядок.
МЕЛІОРАНТ = {"назва": "Дефекат", "вид": "добриво", "діюча": "CaO 42 %",
             "одиниця": "т", "ціна": 450, "дата_ціни": "2026-08-01",
             "джерело_ціни": "синтетичний стенд"}
ПАСПОРТ = {"CaO": 42.0, "MgO": None, "база": "Дефекат",
           "протокол": "синтетичний стенд"}

# ТРИ ЗОНИ З РІЗНОЮ ХІМІЄЮ Й НЕРІВНИМИ ПЛОЩАМИ.
ПЛОЩІ = {"SYN-Z01_Z1": 10.0, "SYN-Z01_Z2": 25.0, "SYN-Z01_Z3": 65.0}
КОНТУР = 100.0


def зона(ід, H, pH, буф=6.2, єко=14.0):
    """Один синтетичний зональний лабораторний рядок."""
    return {"zone_id": ід, "field_id": ПОЛЕ, "H_percent": H, "pH_KCl": pH,
            "pH_H2O": pH + 0.6, "pH_буф": буф, "ЄКО": єко,
            "USDA_texture": "loam", "Ca_percent": 60.0,
            "P_Bray": 30.0, "P_Bray_норм": 30.0, "P_method": "Bray-1",
            "K": 200.0, "Mg": 200.0, "S": 20.0, "орг_речовина": 2.4,
            "глина": 25.0, "мул": 45.0, "пісок": 30.0,
            "дата_відбору": "2026-09-02", "bulk_density": None}


# БУФЕРНИЙ pH ВАЖЛИВИЙ. Норму авторитет рахує від водню, виведеного з
# буферного pH, тому зони мусять відрізнятись і буфером, а не лише
# друкованою кислотністю: інакше стенд питав би однакові зони.
#
# Z1 дуже кисла, Z2 помірно, Z3 не потребує вапна.
ЗОНИ_РІЗНІ = [зона("SYN-Z01_Z1", 24.0, 5.1, буф=5.6),
              зона("SYN-Z01_Z2", 16.0, 5.6, буф=6.1),
              зона("SYN-Z01_Z3", 2.0, 6.4, буф=6.9)]
# Усі три однакові й НЕ кислі: диференціювати нічого.
ЗОНИ_ОДНАКОВІ = [зона("SYN-Z01_Z1", 2.0, 6.4, буф=6.9),
                 зона("SYN-Z01_Z2", 2.0, 6.4, буф=6.9),
                 зона("SYN-Z01_Z3", 2.0, 6.4, буф=6.9)]
# Усі три однаково КИСЛІ: рівномірна норма підходить усім.
ЗОНИ_ОДНАКОВО_КИСЛІ = [зона("SYN-Z01_Z1", 20.0, 5.3, буф=5.9),
                       зона("SYN-Z01_Z2", 20.0, 5.3, буф=5.9),
                       зона("SYN-Z01_Z3", 20.0, 5.3, буф=5.9)]


class Контекст:
    """Рівно стільки контексту, скільки читає зональна економіка."""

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
        farm=farm, глибокі=(ПОЛЕ,), знімок="SYN",
        площі_зон={ПОЛЕ: dict(ПЛОЩІ)} if площі is None else площі)


ЦІЛЬ = {"field": ПОЛЕ, "crop": КУЛЬТУРА, "season": СЕЗОН, "yield_c_ha": 50.0}


def порахувати(**кв):
    д = дані(**кв)
    зв = ЗН.зональна_економіка(д, ЦІЛЬ, паспорт=ПАСПОРТ)
    return ЗН.економіка(зв, д.ворота_ціни(КУЛЬТУРА), ціна_продукту=МЕЛІОРАНТ)


# ── A · РЕСУРС НА НЕРІВНИХ ПЛОЩАХ ───────────────────────────────────────

class РесурсНаНерівнихПлощах(unittest.TestCase):

    def setUp(self):
        self.зв = порахувати()

    def test_три_зони_оцінені(self):
        self.assertEqual(self.зв["state"], "EVALUATED")
        self.assertEqual(self.зв["measured_zones"], 3)

    def test_площі_нерівні_і_звіряються_з_контуром(self):
        с = self.зв["area_reconciliation"]
        self.assertEqual(с["zone_area_sum_ha"], 100.0)
        self.assertEqual(с["field_contour_ha"], КОНТУР)
        self.assertTrue(с["reconciles_with_the_contour"])
        self.assertEqual(len(set(ПЛОЩІ.values())), 3)

    def test_ресурс_це_сума_площа_на_норму(self):
        """Σ(площа × норма) — не середня норма × площа поля."""
        z = self.зв["scenarios"][ЗН.Z]
        вручну = sum(р["area_ha"] * (р["rate_caco3_applied_kg_ha"] or 0.0)
                     for р in z["zones"])
        self.assertAlmostEqual(z["resource_caco3_kg_field"], round(вручну, 2),
                               places=2)
        self.assertEqual(z["resource_quantity_rule"],
                         "sum(zone_area_ha * zone_rate_kg_ha)")

    def test_рівні_частини_поля_не_використовуються(self):
        self.assertFalse(self.зв["equal_area_split_used"])
        площі = [р["area_ha"] for р in self.зв["scenarios"][ЗН.Z]["zones"]]
        self.assertNotEqual(len(set(площі)), 1)

    def test_без_площі_зони_поле_не_агрегується(self):
        зв = порахувати(площі={ПОЛЕ: {"SYN-Z01_Z1": 10.0}})
        self.assertEqual(зв["state"], "NOT_CALCULATED")
        self.assertEqual(зв["blocked_reason"], ЗН.НЕМА_ПЛОЩІ)
        self.assertFalse(зв["equal_area_split_used"])

    def test_одна_зона_не_дає_диференціації(self):
        зв = порахувати(зони=[ЗОНИ_РІЗНІ[0]])
        self.assertEqual(зв["blocked_reason"], ЗН.НЕМА_ЗОН)

    def test_продукт_рахується_через_CCE_паспорта(self):
        z = self.зв["scenarios"][ЗН.Z]
        self.assertAlmostEqual(z["product_cce_percent"],
                               42.0 * 1.7848, places=2)
        self.assertGreater(z["product_t_field"], 0.0)


# ── B · ВІДГУК ЗОНИ ЙДЕ ЗА ХІМІЄЮ ЗОНИ ──────────────────────────────────

class ВідгукЗаХімієюЗони(unittest.TestCase):

    def test_кисліша_зона_має_більшу_потребу(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"]
        за_ід = {р["zone_id"]: р for р in z}
        self.assertGreater(за_ід["SYN-Z01_Z1"]["zone_requirement_caco3_kg_ha"],
                           за_ід["SYN-Z01_Z2"]["zone_requirement_caco3_kg_ha"])
        self.assertEqual(за_ід["SYN-Z01_Z3"]["zone_requirement_caco3_kg_ha"],
                         0.0)

    def test_зміна_хімії_зони_змінює_ресурс(self):
        """РЕЛЕВАНТНА зміна НИЖЧЕ СТЕЛІ: третя зона стає кислою."""
        базово = порахувати()["scenarios"][ЗН.Z]
        кисліше = [ЗОНИ_РІЗНІ[0], ЗОНИ_РІЗНІ[1],
                   зона("SYN-Z01_Z3", 12.0, 5.8, буф=6.4)]
        інакше = порахувати(зони=кисліше)["scenarios"][ЗН.Z]
        self.assertGreater(інакше["resource_caco3_kg_field"],
                           базово["resource_caco3_kg_field"])
        self.assertGreater(
            інакше["delta_y_t_ha_area_weighted"]["central"],
            базово["delta_y_t_ha_area_weighted"]["central"])

    def test_понад_стелю_падає_закрита_частка_потреби(self):
        """Вище стелі норма вже не росте — росте НЕЗАКРИТА потреба.

        Це і є чесна поведінка: авторитет обрізає норму ємністю, тому
        кисліша зона закриває МЕНШУ частку своєї потреби тим самим
        внесенням, і корекція лишається частковою.
        """
        def частка(зони):
            z = порахувати(зони=зони)["scenarios"][ЗН.Z]["zones"]
            за = {р["zone_id"]: р for р in z}
            return за["SYN-Z01_Z1"]["closed_share_of_requirement"]

        звичайна = частка(ЗОНИ_РІЗНІ)
        кисліша = частка([зона("SYN-Z01_Z1", 30.0, 4.8, буф=5.2),
                          ЗОНИ_РІЗНІ[1], ЗОНИ_РІЗНІ[2]])
        self.assertIsNotNone(звичайна)
        self.assertLess(кисліша, звичайна)

    def test_нерелевантна_зміна_не_створює_ефекту(self):
        """Цинк кривої кислотності не цікавить — число мусить стояти."""
        інші = []
        for з in ЗОНИ_РІЗНІ:
            к = dict(з)
            к["Zn"] = 99.0
            к["дата_відбору"] = "2026-09-03"
            інші.append(к)
        a = порахувати()["scenarios"][ЗН.Z]
        b = порахувати(зони=інші)["scenarios"][ЗН.Z]
        self.assertEqual(a["resource_caco3_kg_field"],
                         b["resource_caco3_kg_field"])
        self.assertEqual(a["delta_y_t_ha_area_weighted"],
                         b["delta_y_t_ha_area_weighted"])

    def test_зона_без_потреби_дає_законний_нуль_а_не_відсутнє(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"]
        третя = [р for р in z if р["zone_id"] == "SYN-Z01_Z3"][0]
        self.assertEqual(третя["rate_caco3_applied_kg_ha"], 0.0)
        self.assertEqual(третя["loss_fraction_recovered"]["central"], 0.0)
        self.assertEqual(третя["delta_y_t_ha"]["central"], 0.0)
        self.assertIn("needs no corrective liming", третя["why_no_response"])

    def test_без_кислотності_відгук_відсутній_а_не_нуль(self):
        безH = []
        for з in ЗОНИ_РІЗНІ:
            к = dict(з)
            к["H_percent"] = None
            безH.append(к)
        z = порахувати(зони=безH)["scenarios"][ЗН.Z]["zones"]
        self.assertIsNone(z[0]["loss_fraction_recovered"]["central"])
        self.assertIsNone(z[0]["delta_y_t_ha"]["central"])
        self.assertIn("no exchangeable acidity", z[0]["why_no_response"])

    def test_відгук_зони_позначений_модельним(self):
        z = порахувати()["scenarios"][ЗН.Z]
        self.assertTrue(z["delta_y_is_modelled_not_measured"])
        self.assertFalse(порахувати()["zonal_yield_was_measured"])
        self.assertTrue(z["zones"][0][
            "baseline_yield_is_the_field_yield_not_a_zone_yield"])


# ── C · ТРИ КОНТРАСТИ Й ВЕРДИКТ ─────────────────────────────────────────

class ТриКонтрасти(unittest.TestCase):

    def test_контрасти_телескопічні_а_не_незалежні(self):
        к = порахувати()["contrasts"]
        self.assertAlmostEqual(к["U1-U0"]["central"] + к["Z-U1"]["central"],
                               к["Z-U0"]["central"], places=2)
        for м in ("U1-U0", "Z-U1", "Z-U0"):
            self.assertFalse(к[м]["is_an_independent_benefit"])
            self.assertTrue(к[м]["telescoping_with_the_other_contrasts"])

    def test_поріг_окупності_це_саме_Z_мінус_U1(self):
        зв = порахувати()
        поріг = зв["differentiation_verdict"][
            "break_even_variable_rate_surcharge_uah_ha"]
        self.assertEqual(поріг["central"], зв["contrasts"]["Z-U1"]["central"])

    def test_різна_хімія_робить_диференціацію_вигідною(self):
        зв = порахувати()
        self.assertTrue(зв["differentiation_verdict"][
            "differentiation_is_worthwhile"]["central"])
        self.assertGreater(зв["contrasts"]["Z-U1"]["central"], 0.0)

    def test_однаково_кислі_зони_роблять_диференціацію_зайвою(self):
        """Рівномірна норма підходить усім — Z−U1 не додає."""
        зв = порахувати(зони=ЗОНИ_ОДНАКОВО_КИСЛІ,
                        польова=зона("composite", 20.0, 5.3, буф=5.9))
        self.assertAlmostEqual(зв["contrasts"]["Z-U1"]["central"], 0.0,
                               places=2)
        self.assertFalse(зв["differentiation_verdict"][
            "differentiation_is_worthwhile"]["central"])

    def test_некислі_зони_не_дають_ні_ресурсу_ні_вигоди(self):
        зв = порахувати(зони=ЗОНИ_ОДНАКОВІ,
                        польова=зона("composite", 2.0, 6.4, буф=6.9))
        self.assertEqual(зв["scenarios"][ЗН.Z]["resource_caco3_kg_field"], 0.0)
        self.assertAlmostEqual(зв["contrasts"]["Z-U0"]["central"], 0.0,
                               places=2)

    def test_диференціація_може_бути_збитковою(self):
        """Композит каже «вапна не треба», а одна велика зона кисла.

        Тоді Z вносить багато там, де рівномірна норма не вносила б
        нічого. З дорогим меліорантом відгук цього не окупає, і Z−U1
        стає ВІДʼЄМНИМ: зональна робота тут збиткова.
        """
        зони = [зона("SYN-Z01_Z1", 2.0, 6.4, буф=6.9),
                зона("SYN-Z01_Z2", 2.0, 6.4, буф=6.9),
                зона("SYN-Z01_Z3", 24.0, 5.1, буф=5.6)]
        д = дані(зони=зони, польова=зона("composite", 3.0, 6.4, буф=6.9))
        зв = ЗН.зональна_економіка(д, ЦІЛЬ, паспорт=ПАСПОРТ)
        дорого = dict(МЕЛІОРАНТ, ціна=40000)
        зв = ЗН.економіка(зв, д.ворота_ціни(КУЛЬТУРА), ціна_продукту=дорого)
        # Рівномірна норма тут нульова, зональна — ні.
        self.assertEqual(зв["scenarios"][ЗН.U1]["resource_caco3_kg_field"],
                         0.0)
        self.assertGreater(зв["scenarios"][ЗН.Z]["resource_caco3_kg_field"],
                           0.0)
        self.assertLess(зв["contrasts"]["Z-U1"]["central"], 0.0)
        self.assertFalse(зв["differentiation_verdict"][
            "differentiation_is_worthwhile"]["central"])

    def test_контрасти_можуть_бути_відʼємними_і_на_стенді(self):
        """U1−U0 відʼємний: краще рівномірне рішення тут коштує більше,
        ніж повертає за цією ціною меліоранта."""
        зв = порахувати()
        self.assertLess(зв["contrasts"]["U1-U0"]["central"], 0.0)
        self.assertGreater(зв["contrasts"]["Z-U1"]["central"], 0.0)
        self.assertLess(зв["contrasts"]["Z-U0"]["central"], 0.0)

    def test_зональність_не_вигідна_за_визначенням(self):
        с = ЗН.специфікація()
        self.assertFalse(с["zonal_management_is_profitable_by_definition"])
        self.assertTrue(с["all_three_contrasts_may_be_negative"])


# ── D · ГРОШІ · GROSS, NET І ПОРІГ ──────────────────────────────────────

class ГрошіЗональні(unittest.TestCase):

    def test_ціна_тієї_ж_культури_і_того_ж_господарства(self):
        зв = порахувати()
        г = зв["money"][ЗН.Z]
        self.assertEqual(г["crop_response_value_state"], "VALUED")
        дy = зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]["central"]
        self.assertAlmostEqual(г["crop_response_value_uah_ha"]["central"],
                               round(дy * 7500.0, 2), places=2)

    def test_без_ціни_культури_фізика_лишається(self):
        зв = порахувати(ціна=None)
        self.assertEqual(зв["money"][ЗН.Z]["crop_response_value_state"],
                         ЗН.НЕМА_ЦІНИ_КУЛЬТУРИ)
        self.assertIsNotNone(
            зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]["central"])

    def test_net_порожній_бо_надбавки_за_vra_немає(self):
        г = порахувати()["money"][ЗН.Z]
        self.assertIsNone(г["net_uah_ha"])
        self.assertEqual(г["net_state"], ЗН.НЕМА_ВАРТОСТІ_VRA)
        self.assertIsNone(г["variable_rate_operation_cost_uah_ha"])
        self.assertTrue(г["net_why"])

    def test_без_ціни_меліоранта_ресурс_не_вигадується(self):
        д = дані()
        зв = ЗН.економіка(ЗН.зональна_економіка(д, ЦІЛЬ, паспорт=ПАСПОРТ),
                          д.ворота_ціни(КУЛЬТУРА), ціна_продукту=None)
        г = зв["money"][ЗН.Z]
        self.assertIsNone(г["resource_cost_uah_ha"])
        self.assertEqual(г["resource_cost_state"], ЗН.НЕМА_ЦІНИ_ПРОДУКТУ)

    def test_провенанс_ціни_меліоранта_їде_з_числом(self):
        г = порахувати()["money"][ЗН.Z]
        self.assertEqual(г["resource_price_date"], "2026-08-01")
        self.assertFalse(г["resource_price_is_an_invoice"])

    def test_гроші_валові_а_не_чисті(self):
        self.assertTrue(порахувати()["money_is_gross_not_net"])


# ── E · ПЕРЕТИН · ОДИН ЕФЕКТ, НЕ ДВОЄ ГРОШЕЙ ────────────────────────────

class ПеретинОдногоЕфекту(unittest.TestCase):

    def test_тожсамість_ефекту_спільна_з_вапнуванням(self):
        зв = порахувати()
        self.assertEqual(зв["effect_identity"], "effect.acidity_correction")
        self.assertIn("liming", зв["overlap"]["shared_with_directions"])
        self.assertFalse(зв["overlap"]["precision_books_it_again"])

    def test_точність_додає_спосіб_виконання_а_не_новий_ефект(self):
        зв = порахувати()
        self.assertIn("EXECUTION MODE", зв["overlap"]["what_precision_adds"])

    def test_просторові_гроші_це_ресурс_а_не_врожай(self):
        зв = порахувати()
        напрям = {"direction_key": "precision",
                  "quantities": {"zonal_economics": зв}}
        сп = ФН._просторове(напрям)
        self.assertFalse(сп["is_a_yield_effect"])
        self.assertFalse(сп["double_counts_yield_upside"])
        self.assertTrue(
            сп["crop_response_belongs_to_the_liming_effect_identity"])
        self.assertEqual(сп["effect_identity"], "effect.acidity_correction")

    def test_просторові_гроші_це_різниця_вартості_ресурсу(self):
        зв = порахувати()
        сп = ФН._просторове({"direction_key": "precision",
                             "quantities": {"zonal_economics": зв}})
        u1 = зв["money"][ЗН.U1]["resource_cost_uah_ha"]
        z = зв["money"][ЗН.Z]["resource_cost_uah_ha"]
        self.assertEqual(сп["state"], ФН.ОЦІНЕНО)
        self.assertAlmostEqual(float(сп["uah_per_ha"]), round(u1 - z, 2),
                               places=2)

    def test_без_зональної_економіки_просторове_каже_чому(self):
        сп = ФН._просторове({"direction_key": "precision", "quantities": {}})
        self.assertEqual(сп["state"], ФН.НЕ_ПОРАХОВАНО)
        self.assertTrue(сп["why_not_calculated"])

    def test_просторове_лише_для_точного_управління(self):
        self.assertIsNone(ФН._просторове({"direction_key": "liming"}))


# ── F · ЕВРИСТИКА ОГОЛОШЕНА, А НЕ ПРИХОВАНА ─────────────────────────────

class ЕвристикаОголошена(unittest.TestCase):

    def test_це_наша_модель_а_не_опублікована(self):
        е = ЗН.ЕВРИСТИКА
        self.assertEqual(е["kind"], "ORIGINAL_EXPLORATORY_HEURISTIC")
        self.assertFalse(е["is_a_published_function"])
        self.assertFalse(е["is_a_measured_response"])
        self.assertTrue(е["why_defensible"])
        self.assertTrue(е["verification_task"])

    def test_формула_видна_й_читає_ту_саму_колонку(self):
        е = ЗН.ЕВРИСТИКА
        self.assertIn("achieved_H", е["formula"])
        self.assertIn("H%", е["response_variable"])

    def test_чутливість_це_три_коефіцієнти_ефективності(self):
        еф = ЗН.ЕФЕКТИВНІСТЬ
        self.assertEqual(sorted(еф), ["central", "high", "low"])
        self.assertLess(еф["low"], еф["high"])
        зв = порахувати()
        дy = зв["scenarios"][ЗН.Z]["delta_y_t_ha_area_weighted"]
        self.assertLess(дy["low"], дy["high"])

    def test_надлишок_понад_потребу_врожаю_не_додає(self):
        """Внести більше за потребу — не більший відгук."""
        з = ЗОНИ_РІЗНІ[0]
        потр = ЗН.потреба_зони(з, КУЛЬТУРА)["норма_CaCO3_кг_га"]
        стеля = ЗН.потреба_зони(з, КУЛЬТУРА)["стеля_H"]
        рівно, _, _ = ЗН.відгук_зони(з, КУЛЬТУРА, потр, потр, 1.0,
                                     стеля_H=стеля)
        удвічі, _, _ = ЗН.відгук_зони(з, КУЛЬТУРА, потр * 2, потр, 1.0,
                                      стеля_H=стеля)
        self.assertEqual(рівно, удвічі)
        self.assertFalse(ЗН.ЕВРИСТИКА["excess_above_requirement_adds_yield"])

    def test_друга_крива_не_зʼявилась(self):
        с = ЗН.специфікація()
        self.assertFalse(с["second_response_curve_created"])
        self.assertFalse(с["second_price_source_created"])


# ── G · МЕЖІ · БАЗА, ІСТОРІЯ, ГОСПОДАРСТВА ──────────────────────────────

class МежіЗональноїЕкономіки(unittest.TestCase):

    def test_U0_це_оголошена_база_а_не_задокументована_практика(self):
        зв = порахувати()
        self.assertFalse(зв["u0_is_a_documented_practice"])
        self.assertTrue(зв["u0_is_an_explicit_scenario_baseline"])
        self.assertIn("no liming column", зв["u0_basis"])

    def test_U1_це_той_самий_авторитет_на_польовій_пробі(self):
        зв = порахувати()
        self.assertIn("field-level laboratory sample",
                      зв["uniform_improved_basis"])
        self.assertIsNotNone(зв["uniform_improved_rate_caco3_kg_ha"])

    def test_U1_рівномірна_отже_однакова_на_всіх_зонах(self):
        z = порахувати()["scenarios"][ЗН.U1]["zones"]
        self.assertEqual(len({р["rate_caco3_applied_kg_ha"] for р in z}), 1)

    def test_те_саме_поле_у_двох_господарствах_не_змішується(self):
        а = порахувати(farm="SYN-A")
        б = порахувати(farm="SYN-B")
        self.assertEqual(а["farm"], "SYN-A")
        self.assertEqual(б["farm"], "SYN-B")
        self.assertEqual(а["canonical_field_id"], б["canonical_field_id"])
        self.assertNotEqual(а["farm"], б["farm"])

    def test_культура_сезон_і_знімок_їдуть_із_числом(self):
        зв = порахувати()
        self.assertEqual(зв["crop"], КУЛЬТУРА)
        self.assertEqual(зв["season"], СЕЗОН)
        self.assertEqual(зв["data_snapshot_id"], "SYN")
        self.assertEqual(зв["version"], ЗН.ВЕРСІЯ)

    def test_зональний_врожай_не_виміряний(self):
        зв = порахувати()
        self.assertFalse(зв["zonal_yield_was_measured"])
        self.assertTrue(зв["zonal_yield_is_modelled"])

    def test_дата_відбору_зони_зберігається(self):
        z = порахувати()["scenarios"][ЗН.Z]["zones"][0]
        self.assertEqual(z["sampled_at"], "2026-09-02")
        self.assertEqual(z["p_method"], "Bray-1")

    def test_базовий_врожай_це_врожай_поля(self):
        зв = порахувати(врожай=4.2)
        self.assertEqual(зв["baseline_yield_t_ha"], 4.2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
