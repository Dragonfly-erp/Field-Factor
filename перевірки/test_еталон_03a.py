# -*- coding: utf-8 -*-
"""Поведінкові перевірки канонічного еталона 03-A. Лише синтетичні дані.

Жодного коду поля господарства тут немає й бути не може: ідентичності
синтетичні («SYN-F01»), і сторожа приватності це стереже.

Перевіряється ПОВЕДІНКА контракту, а не числа господарства: виключення цілі,
правило трьох років, безперервність схожості, знак відхилення, життєвий цикл
профілю й те, чого пошук параметрів НЕ оптимізує.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(КОРІНЬ))

from app.core.еталон import вихід as В  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import побудувати as ПБ  # noqa: E402
from app.core.еталон import профіль as ПФ  # noqa: E402
from app.core.еталон import реєстр_полів as РП  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.еталон import схожість as СХ  # noqa: E402
from app.core.еталон import тип_поля as ТП  # noqa: E402

КУЛЬТУРА = "CROP_A"
ІНША = "CROP_B"
СЕЗОНИ = (2021, 2022, 2023, 2024, 2025)


def реєстр(кількість=10, без_геометрії=(2,)):
    рядки = []
    for і in range(1, кількість + 1):
        рядки.append({
            "field_id": "SYN-F%02d" % і,
            "площа_га": 50.0 + і,
            "масив": "MASSIF-%d" % (і % 3),
            "підрозділ": "UNIT-1",
            "має_контур": "ні" if і in без_геометрії else "так",
            "має_аналіз": "так" if і <= 6 else "ні",
            "має_операції": "так" if і <= 6 else "ні",
            "центроїд_lat": None, "центроїд_lon": None,
            "метеоточка_id": "WX-1",
        })
    return рядки


def ознаки_полів(кількість=10, структурні_до=6):
    вихід = {}
    for і in range(1, кількість + 1):
        ключ = "SYN-F%02d" % і
        якщо = і <= структурні_до
        вихід[ключ] = {
            "пісок": 40.0 + і if якщо else None,
            "мул": 35.0 if якщо else None,
            "глина": 25.0 - і * 0.5 if якщо else None,
            "ЄКО": 10.0 + і if якщо else None,
            "pH_KCl": 5.5 + і * 0.1 if якщо else None,
            "P_Bray_норм": 30.0 + і * 5 if якщо else None,
            "K": 100.0 + і * 10 if якщо else None,
            "Mg": 80.0 + і if якщо else None,
            "S": 5.0 + і * 0.2 if якщо else None,
            "схил_град": 1.0 + і * 0.2 if якщо else None,
            "експозиція_град": (і * 37) % 360 if якщо else None,
            "twi_сер": 8.0 + і * 0.1 if якщо else None,
            "положення_переважне": СХ.ПОЛОЖЕННЯ[2] if якщо else None,
            "ph_sampled_at": "2026-09-02" if якщо else None,
            "ph_method": "lab" if якщо else None,
            "ph_depth": "NOT_DECLARED" if якщо else None,
            "ph_temporal_validity": "SAMPLED_AT_DECLARED_DATE" if якщо else "UNKNOWN",
        }
    return вихід


def контекст(урожаї=None, кількість=10, культура=КУЛЬТУРА, структурні_до=6,
             сезони=СЕЗОНИ, додаткові=()):
    """Синтетичне господарство: `кількість` полів × `сезони`, одна культура."""
    поля = РП.побудувати(реєстр(кількість), "SYN-FARM", "SYN-")
    рядки = []
    для_рядка = 0
    for і in range(1, кількість + 1):
        ключ = "SYN-F%02d" % і
        for сезон in сезони:
            для_рядка += 1
            значення = (урожаї(і, сезон) if callable(урожаї)
                        else 50.0 + і * 2 + (сезон - 2021) * 1.0)
            if значення is None:
                continue
            рядки.append({"field": ключ, "crop": культура, "season": сезон,
                          "yield_c_ha": значення, "source_row": для_рядка,
                          "area_ha": поля[ключ].area_ha})
    рядки.extend(додаткові)
    ознаки_сезонів = {}
    for р in рядки:
        ознаки_сезонів[(р["field"], р["season"])] = {
            "crop": р["crop"],
            "predecessors": [культура, культура, культура],
            "same_crop_as_predecessor": True,
            "N_кг_га": 120.0, "P2O5_кг_га": 40.0, "K2O_кг_га": 40.0,
            "S_кг_га": 5.0, "норма_висіву": 80.0, "день_сівби": 110,
            "обробіток": ("Дискування",), "management_source": "synthetic",
        }
    return ДЖ.Контекст("SYN-FARM", поля, рядки, ознаки_полів(кількість,
                                                             структурні_до),
                       ознаки_сезонів, {}, {}, "syn-snapshot", {})


def профіль(контекст_, параметри=None):
    параметри = параметри or Р.Параметри(мін_опора=2.0)
    return ПФ.Профіль("SYN-FARM", КУЛЬТУРА, параметри, контекст_.знімок,
                      {"outcome": "TEST"}, None)


class СутністьПоля(unittest.TestCase):
    def test_одна_канонічна_ідентичність(self):
        поля = РП.побудувати(реєстр(4), "SYN-FARM", "SYN-")
        self.assertEqual(sorted(поля), ["SYN-F01", "SYN-F02", "SYN-F03",
                                        "SYN-F04"])
        for ключ, поле in поля.items():
            self.assertEqual(поле.canonical_field_id, ключ)
            # Коротка форма — звуження того самого ключа, не другий ключ.
            self.assertEqual(РП.побудувати(реєстр(4), "SYN-FARM", "SYN-")[
                ключ].display_name, ключ[len("SYN-"):])

    def test_дубль_ключа_не_зливається(self):
        рядки = реєстр(2) + [реєстр(1)[0]]
        with self.assertRaises(ValueError):
            РП.побудувати(рядки, "SYN-FARM", "SYN-")

    def test_відсутня_геометрія_не_прибирає_поля(self):
        поля = РП.побудувати(реєстр(10, без_геометрії=(2, 5)), "SYN-FARM",
                             "SYN-")
        self.assertEqual(len(поля), 10)
        self.assertFalse(поля["SYN-F02"].має_геометрію)
        self.assertEqual(поля["SYN-F02"].geometry_state, РП.ГЕОМЕТРІЯ_НЕМАЄ)
        склад = РП.склад(поля)
        self.assertEqual(склад["product_field_count"], 10)
        self.assertEqual(склад["fields_without_geometry"], 2)
        self.assertFalse(склад["geometry_is_identity"])

    def test_поле_без_геометрії_має_еталон(self):
        к = контекст()
        ціль = next(р for р in к.цілі()
                    if не_має_геометрії(к, р["field"]) and р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к))
        self.assertEqual(запис["reference_status"], В.ВСТАНОВЛЕНО)

    def test_невідома_геометрія_не_є_відсутньою(self):
        рядки = реєстр(2)
        рядки[0]["має_контур"] = None
        поля = РП.побудувати(рядки, "SYN-FARM", "SYN-")
        self.assertEqual(поля["SYN-F01"].geometry_state, РП.ГЕОМЕТРІЯ_НЕВІДОМО)

    def test_немає_постійної_таблиці_відповідності_екрана_02(self):
        """Рушій не читає payload екрана 02 і не тримає alias-таблиці."""
        тека = КОРІНЬ / "app" / "core" / "еталон"
        for шлях in тека.glob("*.py"):
            текст = шлях.read_text(encoding="utf-8")
            self.assertNotIn("screen_02.json", текст, шлях.name)


def не_має_геометрії(к, ключ):
    return not к.поля[ключ].має_геометрію


class БезпечнийТип(unittest.TestCase):
    def test_цільовий_урожай_не_рухає_власного_типу(self):
        звичайний = контекст()
        ціль = ("SYN-F03", 2024)

        def підмінений(і, сезон):
            базове = 50.0 + і * 2 + (сезон - 2021) * 1.0
            return 999.0 if (і == 3 and сезон == 2024) else базове

        зіпсований = контекст(підмінений)
        а, _ = ТП.для_еталона(звичайний.рядки, *ціль)
        б, _ = ТП.для_еталона(зіпсований.рядки, *ціль)
        self.assertEqual(а.code, б.code)
        self.assertEqual(а.status, б.status)
        self.assertEqual(а.excluded_observation["rule"],
                         "TYPE(F, Y) MUST NOT use yield(F, Y)")

    def test_три_роки_встановлюють_тип(self):
        к = контекст(сезони=(2021, 2022, 2023, 2024))
        тип, _ = ТП.для_еталона(к.рядки, "SYN-F03", 2024)
        self.assertEqual(тип.seasons, 3)
        self.assertEqual(тип.status, ТП.ВСТАНОВЛЕНО)

    def test_менше_трьох_років_дає_не_встановлено(self):
        к = контекст(сезони=(2022, 2023, 2024))
        тип, _ = ТП.для_еталона(к.рядки, "SYN-F03", 2024)
        self.assertEqual(тип.seasons, 2)
        self.assertEqual(тип.status, ТП.НЕ_ВСТАНОВЛЕНО)
        self.assertEqual(тип.reason, ТП.МАЛО_ІСТОРІЇ)

    def test_правило_трьох_років_не_послаблюється(self):
        self.assertEqual(ТП.МІНІМУМ_РОКІВ, 3)

    def test_тип_не_вимагає_операцій_і_лабораторії(self):
        к = контекст(структурні_до=0)
        тип, _ = ТП.для_еталона(к.рядки, "SYN-F08", 2024)
        self.assertEqual(тип.status, ТП.ВСТАНОВЛЕНО)
        self.assertFalse(тип.inputs["requires_operations_history"])
        self.assertFalse(тип.inputs["requires_soil_lab"])

    def test_без_типу_працює_пряма_схожість(self):
        к = контекст(сезони=(2023, 2024, 2025))
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к))
        self.assertEqual(запис["field_type_state"], Р.ТИП_НЕДОСТУПНИЙ)
        self.assertEqual(запис["origin"], Р.ПРЯМА_СХОЖІСТЬ)
        self.assertEqual(запис["reference_status"], В.ВСТАНОВЛЕНО)
        self.assertIn(запис["support_confidence"], Р.ДОВІРА
                      if hasattr(Р, "ДОВІРА") else
                      ("HIGH", "MEDIUM", "LOW", "VERY_LOW"))

    def test_порожні_групи_не_добиваються(self):
        к = контекст()
        склад = ТП.склад(ТП.поточні(к.рядки))
        self.assertEqual(склад["matrix"], "СВ · ВН · НН · СН")
        self.assertLessEqual(склад["filled_groups"], 4)


class Еталон(unittest.TestCase):
    def setUp(self):
        self.к = контекст()
        self.кеш = Р.Кеш()
        self.профіль = профіль(self.к)

    def test_цільове_поле_виключене_з_власних_peer(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        базовий = В.запис(self.к, Р.Кеш(), ціль, self.профіль)
        for п in Р.оцінити(self.к, Р.Кеш(), ціль,
                           self.профіль.параметри)["pool"]:
            self.assertNotEqual(п["row"]["field"], ціль["field"])
        self.assertTrue(базовий["target_field_excluded_from_own_peers"])

    def test_власні_інші_сезони_не_рухають_еталона(self):
        ціль = {"field": "SYN-F05", "crop": КУЛЬТУРА, "season": 2024,
                "yield_c_ha": 60.0, "source_row": 1, "area_ha": 55.0}
        базовий = Р.оцінити(self.к, Р.Кеш(), ціль, self.профіль.параметри)
        розширений = контекст(додаткові=[
            {"field": "SYN-F05", "crop": КУЛЬТУРА, "season": 2024,
             "yield_c_ha": 5000.0, "source_row": 999, "area_ha": 55.0}])
        поруч = Р.оцінити(розширений, Р.Кеш(), ціль, self.профіль.параметри)
        self.assertAlmostEqual(базовий["peer_frontier_c_ha"],
                               поруч["peer_frontier_c_ha"], places=6)

    def test_інші_поля_того_самого_сезону_дозволені(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        результат = Р.оцінити(self.к, self.кеш, ціль, self.профіль.параметри)
        сезони = {п["row"]["season"] for п in результат["pool"]}
        self.assertIn(2024, сезони)

    def test_та_сама_культура_обовʼязкова(self):
        чужі = [{"field": "SYN-F0%d" % і, "crop": ІНША, "season": 2024,
                 "yield_c_ha": 5000.0, "source_row": 900 + і, "area_ha": 50.0}
                for і in range(1, 5)]
        к = контекст(додаткові=чужі)
        ціль = next(р for р in к.цілі(КУЛЬТУРА)
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        результат = Р.оцінити(к, Р.Кеш(), ціль, self.профіль.параметри)
        self.assertTrue(all(п["row"]["crop"] == КУЛЬТУРА
                            for п in результат["pool"]))

    def test_той_самий_тип_має_преференцію(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        тип_цілі, типи, _ = Р.типи_для_цілі(self.к, self.кеш, ціль)
        if not тип_цілі:
            self.skipTest("на синтетиці тип не встановився")
        перший = Р._спроба(self.к, self.кеш, ціль, self.профіль.параметри,
                           типи, тип_цілі, Р.КРОК_ВИСОКА_СХОЖІСТЬ)
        self.assertTrue(all(п["type_relation"] == Р.ТОЙ_САМИЙ_ТИП
                            for п in перший))

    def test_інший_тип_лишається_оштрафованим_fallback(self):
        параметри = self.профіль.параметри
        свій = Р._вага_peer(0.1, 1.0, параметри, Р.ТОЙ_САМИЙ_ТИП)
        чужий = Р._вага_peer(0.1, 1.0, параметри, Р.ІНШИЙ_ТИП)
        self.assertLess(чужий, свій)
        self.assertEqual(Р.ГЛИБИНА[Р.КРОК_ІНШИЙ_ТИП], 4)

    def test_схожість_безперервна_а_не_match_no_match(self):
        ваги = СХ.НАБОРИ_ВАГ["structural_dominant_A"]
        близько, _ = СХ.відстань_шарів(
            self.к.ознаки_полів["SYN-F01"], self.к.ознаки_полів["SYN-F02"],
            self.к.ознаки_сезонів[("SYN-F01", 2024)],
            self.к.ознаки_сезонів[("SYN-F02", 2024)], self.к.шкали)
        далеко, _ = СХ.відстань_шарів(
            self.к.ознаки_полів["SYN-F01"], self.к.ознаки_полів["SYN-F06"],
            self.к.ознаки_сезонів[("SYN-F01", 2024)],
            self.к.ознаки_сезонів[("SYN-F06", 2024)], self.к.шкали)
        d1 = СХ.звести(близько, ваги)[0]
        d2 = СХ.звести(далеко, ваги)[0]
        self.assertNotIn(d1, (0.0, 1.0))
        self.assertLess(d1, d2)
        self.assertTrue(СХ.специфікація()["match_no_match_only"] is False)

    def test_структура_переважає_менеджмент_і_набутий(self):
        for назва, ваги in СХ.НАБОРИ_ВАГ.items():
            СХ.перевірити_ваги(ваги)
            self.assertGreater(ваги[СХ.СТРУКТУРА], ваги[СХ.МЕНЕДЖМЕНТ], назва)
            self.assertLess(ваги[СХ.НАБУТИЙ], ваги[СХ.СТРУКТУРА], назва)

    def test_порушення_ієрархії_падає(self):
        with self.assertRaises(ValueError):
            СХ.перевірити_ваги({СХ.СТРУКТУРА: 0.05, СХ.ПОВІЛЬНИЙ_СТАН: 0.1,
                                СХ.РОТАЦІЯ: 0.1, СХ.НАБУТИЙ: 0.1,
                                СХ.МЕНЕДЖМЕНТ: 0.65})

    def test_експозиція_циркулярна(self):
        self.assertAlmostEqual(СХ._циркулярна(1.0, 359.0), 2.0 / 180.0)
        self.assertAlmostEqual(СХ._циркулярна(0.0, 180.0), 1.0)

    def test_гранулометрія_як_склад(self):
        a = {"пісок": 40, "мул": 35, "глина": 25}
        self.assertEqual(СХ._відстань_складу(a, dict(a)), 0.0)
        self.assertIsNone(СХ._відстань_складу(a, {"пісок": 40, "мул": None,
                                                  "глина": 25}))

    def test_відсутня_ознака_знижує_опору_а_не_ідентичність(self):
        к = контекст(структурні_до=4)
        ціль = next(р for р in к.цілі()
                    if р["field"] == "SYN-F09" and р["season"] == 2024)
        результат = Р.оцінити(к, Р.Кеш(), ціль, self.профіль.параметри)
        self.assertTrue(результат["established"])
        з_ознаками = next(р for р in к.цілі()
                          if р["field"] == "SYN-F02" and р["season"] == 2024)
        сильніший = Р.оцінити(к, Р.Кеш(), з_ознаками, self.профіль.параметри)
        self.assertLess(результат["mean_similarity_support"],
                        сильніший["mean_similarity_support"])

    def test_сирий_максимум_не_є_канонічним_estimator(self):
        self.assertNotIn("raw_maximum", Р.ESTIMATOR_И)
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        запис = В.запис(self.к, Р.Кеш(), ціль, self.профіль)
        self.assertFalse(запис["raw_maximum_estimator"])
        пари = [(10.0, 1.0), (20.0, 1.0), (30.0, 1.0), (40.0, 1.0)]
        значення, на_максимумі = Р._зважений_квантиль(пари, 0.80)
        self.assertLess(значення, 40.0)
        self.assertFalse(на_максимумі)

    def test_універсальні_80_відсотків_не_застосовуються(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        запис = В.запис(self.к, Р.Кеш(), ціль, self.профіль)
        self.assertFalse(запис["legacy_80_percent_applied"])
        self.assertFalse(запис["universal_fixed_quantile"])

    def test_рівень_верху_не_зашитий_універсально(self):
        рівні = dict(ПФ.СІТКА)["рівень_верху"]
        self.assertGreater(len(set(рівні)), 1)
        self.assertNotIn(0.9, (ПФ.ДЕФОЛТ["рівень_верху"],))

    def test_еталон_може_бути_не_встановлений(self):
        к = контекст(кількість=2, сезони=(2021, 2022, 2023, 2024, 2025))
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        результат = Р.оцінити(к, Р.Кеш(), ціль,
                              Р.Параметри(мін_опора=5.0))
        self.assertFalse(результат["established"])
        self.assertEqual(результат["fallback_step"], Р.НЕ_ВСТАНОВЛЕНО)
        self.assertIn(результат["reason"], (Р.МАЛО_ОПОРИ, Р.НЕМАЄ_PEER))

    def test_відмова_не_стає_нулем(self):
        к = контекст(кількість=2)
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к, Р.Параметри(мін_опора=5.0)))
        self.assertEqual(запис["reference_status"], В.НЕ_ВСТАНОВЛЕНО)
        self.assertIsNone(запис["reference_t_ha"])
        self.assertIsNone(запис["signed_deviation_t_ha"])
        self.assertIsNone(запис["shortfall_t_ha"])

    def test_провенанс_називає_шари(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F02" and р["season"] == 2024)
        запис = В.запис(self.к, Р.Кеш(), ціль, self.профіль)
        провенанс = запис["similarity_provenance"]
        self.assertGreater(провенанс["peers"], 0)
        self.assertIn(СХ.СТРУКТУРА, провенанс["layers_used"])
        self.assertIsNotNone(провенанс["distance_range"])

    def test_вплив_набутого_не_є_доказом_причини(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F02" and р["season"] == 2024)
        запис = В.запис(self.к, Р.Кеш(), ціль, self.профіль)
        self.assertFalse(запис["p_k_mg_s_influence"]["is_causal_evidence"])


class ВласнаІсторія(unittest.TestCase):
    def ціль(self, к, поле="SYN-F05", сезон=2025):
        return next(р for р in к.цілі()
                    if р["field"] == поле and р["season"] == сезон)

    def test_цільовий_результат_не_входить_у_стягування(self):
        к = контекст()
        ціль = self.ціль(к)
        кеш = Р.Кеш()
        базове = Р.власні_відношення(к, кеш, ціль)
        self.assertTrue(all(сезон < ціль["season"] for сезон, _ in базове))

    def test_власна_історія_може_тягнути_вгору_і_вниз(self):
        к = контекст()
        ціль = self.ціль(к)
        параметри = Р.Параметри(власна_сила=1.0, мін_опора=2.0)
        вгору = Р.власна_історія([(2023, 1.4), (2024, 1.4)], ціль, параметри)
        вниз = Р.власна_історія([(2023, 0.6), (2024, 0.6)], ціль, параметри)
        self.assertEqual(вгору["direction"], "UP")
        self.assertEqual(вниз["direction"], "DOWN")
        self.assertGreater(вгору["adjustment_factor"], 1.0)
        self.assertLess(вниз["adjustment_factor"], 1.0)

    def test_власна_історія_не_стає_постійною_стелею(self):
        к = контекст()
        ціль = self.ціль(к)
        параметри = Р.Параметри(власна_сила=1.0, власна_межа=1.25,
                                мін_опора=2.0)
        крайнє = Р.власна_історія([(2022, 0.01), (2023, 0.01), (2024, 0.01)],
                                  ціль, параметри)
        self.assertGreaterEqual(крайнє["adjustment_factor"], 1.0 / 1.25)
        self.assertFalse(крайнє["permanent_ceiling"])

    def test_нульова_сила_власної_історії_допустима(self):
        к = контекст()
        ціль = self.ціль(к)
        нуль = Р.власна_історія([(2023, 2.0)], ціль,
                                Р.Параметри(власна_сила=0.0))
        self.assertEqual(нуль["adjustment_factor"], 1.0)
        self.assertIn(0.0, dict(ПФ.СІТКА)["власна_сила"])

    def test_згасання_віддає_перевагу_свіжим_сезонам(self):
        к = контекст()
        ціль = self.ціль(к)
        параметри = Р.Параметри(власна_сила=1.0, власне_згасання=0.5)
        свіже = Р.власна_історія([(2024, 1.3), (2021, 0.7)], ціль, параметри)
        старе = Р.власна_історія([(2021, 1.3), (2024, 0.7)], ціль, параметри)
        self.assertGreater(свіже["adjustment_factor"],
                           старе["adjustment_factor"])


class Профіль(unittest.TestCase):
    def test_зерно_господарство_культура(self):
        к = контекст()
        п = профіль(к)
        ідентичність = п.ідентичність()
        self.assertEqual(ідентичність["farm_id"], "SYN-FARM")
        self.assertEqual(ідентичність["crop"], КУЛЬТУРА)
        self.assertEqual(п.як_словник()["calibration_grain"], "FARM × CROP")
        self.assertFalse(п.як_словник()["field_by_field_tuning_supported"])

    def test_початковий_статус_не_називає_себе_каліброваним(self):
        п = профіль(контекст())
        self.assertEqual(п.status, ПФ.ПОЧАТКОВИЙ)
        self.assertFalse(п.калібрований)
        self.assertFalse(п.як_словник()["may_call_itself_calibrated"])

    def test_ідентичність_повна(self):
        п = профіль(контекст())
        для = п.ідентичність()
        for ключ in ("farm_id", "crop", "reference_profile_id",
                     "reference_profile_version", "reference_method_version",
                     "parameter_set_id", "parameter_set_version",
                     "data_snapshot_id", "calculated_at", "status"):
            self.assertIn(ключ, для)
            self.assertIsNotNone(для[ключ])

    def test_той_самий_знімок_і_профіль_дають_те_саме_число(self):
        к = контекст()
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        п = профіль(к)
        перший = В.запис(к, Р.Кеш(), ціль, п)
        другий = В.запис(к, Р.Кеш(), ціль, п)
        self.assertEqual(перший["reference_t_ha"], другий["reference_t_ha"])
        self.assertEqual(перший["parameter_set_id"], другий["parameter_set_id"])

    def test_зміна_профілю_не_перезаписує_історію_мовчки(self):
        старі = [{"reference_profile_version": 1, "reference_t_ha": 8.0}]
        нові = [{"reference_profile_version": 2, "reference_t_ha": 8.6}]
        with self.assertRaises(ValueError):
            ПФ.застосувати_версію(старі, нові)
        результат = ПФ.застосувати_версію(старі, нові, ПФ.ПЕРЕРАХУНОК)
        self.assertEqual(результат["operation"], ПФ.ПЕРЕРАХУНОК)
        self.assertEqual(результат["superseded"], старі)
        self.assertEqual(результат["previous_versions"], [1])

    def test_сітка_кандидатів_детермінована(self):
        перший = [п.ключ() for п in ПФ.кандидати()]
        другий = [п.ключ() for п in ПФ.кандидати()]
        self.assertEqual(перший, другий)
        self.assertEqual(len(перший), len(set(перший)))

    def test_пошук_не_оптимізує_розриву(self):
        """Ранжувальні ключі оголошені, і величини розриву серед них немає."""
        заборонено = ("gap", "shortfall", "loss", "reserve", "money",
                      "deviation", "reference_level", "client")
        for ключ in ПФ.РАНГОВІ_КЛЮЧІ:
            for слово in заборонено:
                self.assertNotIn(слово, ключ)
        self.assertEqual(set(ПФ.ПОРЯДОК_ДОБОРУ), set(ПФ.РАНГОВІ_КЛЮЧІ))
        self.assertTrue(all(к in ПФ.НАПРЯМОК for к in ПФ.РАНГОВІ_КЛЮЧІ))

    def test_роздування_еталона_не_покращує_рангу(self):
        """Якщо помножити всі врожаї (отже й еталони) — ранг не змінюється."""
        к = контекст()
        великий = контекст(lambda і, сезон: 10 * (50.0 + і * 2 +
                                                  (сезон - 2021) * 1.0))
        набори = [Р.Параметри(рівень_верху=0.80, мін_опора=2.0),
                  Р.Параметри(рівень_верху=0.85, мін_опора=2.0)]
        кеш_а, кеш_б = Р.Кеш(), Р.Кеш()
        цілі_а, цілі_б = к.цілі(), великий.цілі()
        типи_а = ПБ.типи_цілей(к, кеш_а, цілі_а)
        типи_б = ПБ.типи_цілей(великий, кеш_б, цілі_б)
        а = ПФ.вибрати(к, кеш_а, цілі_а, типи_а, набори)[0].ключ()
        б = ПФ.вибрати(великий, кеш_б, цілі_б, типи_б, набори)[0].ключ()
        self.assertEqual(а, б)

    def test_недостатнє_калібрування_не_вигадується(self):
        к = контекст(кількість=2)
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        параметри, оцінка, звіт = ПФ.вибрати(
            к, кеш, цілі, типи, [Р.Параметри(мін_опора=10.0)])
        self.assertEqual(звіт["outcome"], ПФ.НЕ_РЕКОМЕНДОВАНО)
        self.assertIsNone(оцінка)
        self.assertEqual(параметри.як_словник()["рівень_верху"],
                         ПФ.ДЕФОЛТ["рівень_верху"])


class ЗнаковийВихід(unittest.TestCase):
    def test_приклад_недобору(self):
        числа = В.знакові(74.0, 86.5)
        self.assertEqual(числа["actual_t_ha"], 7.4)
        self.assertEqual(числа["reference_t_ha"], 8.65)
        self.assertEqual(числа["signed_deviation_t_ha"], -1.25)
        self.assertEqual(числа["shortfall_t_ha"], 1.25)
        self.assertEqual(числа["outperformance_t_ha"], 0.0)

    def test_приклад_перевищення(self):
        числа = В.знакові(93.0, 89.0)
        self.assertEqual(числа["signed_deviation_t_ha"], 0.4)
        self.assertEqual(числа["shortfall_t_ha"], 0.0)
        self.assertEqual(числа["outperformance_t_ha"], 0.4)

    def test_знак_не_обрізається(self):
        for факт, еталон in ((50.0, 90.0), (90.0, 50.0), (70.0, 70.0)):
            числа = В.знакові(факт, еталон)
            self.assertAlmostEqual(числа["signed_deviation_t_ha"],
                                   факт / 10.0 - еталон / 10.0, places=6)
            self.assertGreaterEqual(числа["shortfall_t_ha"], 0.0)
            self.assertGreaterEqual(числа["outperformance_t_ha"], 0.0)

    def test_перевищення_не_є_відʼємним_недобором(self):
        числа = В.знакові(120.0, 100.0)
        self.assertEqual(числа["shortfall_t_ha"], 0.0)
        self.assertGreater(числа["outperformance_t_ha"], 0.0)


class БагаторічнийШар(unittest.TestCase):
    def записи(self, знаки):
        return [{"canonical_field_id": "SYN-F01", "season": 2021 + і,
                 "crop": КУЛЬТУРА, "reference_status": В.ВСТАНОВЛЕНО,
                 "signed_deviation_t_ha": знак} for і, знак in enumerate(знаки)]

    def test_синтетичного_багаторічного_резерву_немає(self):
        вихід = В.багаторічне(self.записи([-1.0, -0.5, -0.8]))["SYN-F01"]
        self.assertIsNone(вихід["synthetic_multi_year_reserve_t_ha"])
        self.assertEqual(вихід["state"], "DESCRIPTIVE_ONLY")
        self.assertFalse(вихід["replaces_season_level_truth"])

    def test_частоти_й_напрям(self):
        вихід = В.багаторічне(self.записи([-1.0, 0.5, -0.8, -0.2]))["SYN-F01"]
        self.assertEqual(вихід["shortfall_frequency"], 0.75)
        self.assertEqual(вихід["outperformance_frequency"], 0.25)
        self.assertEqual(вихід["direction"], "PREDOMINANTLY_SHORTFALL")
        self.assertFalse(вихід["persistent_shortfall"])


class ШовКарти(unittest.TestCase):
    def setUp(self):
        self.к = контекст()
        self.п = профіль(self.к)
        self.записи = [В.запис(self.к, Р.Кеш(), ціль, self.п)
                       for ціль in self.к.цілі()[:12]]

    def test_метрики_повні(self):
        шов = В.шов_карти(self.записи)
        self.assertEqual(len(шов), len(self.записи) * len(В.МЕТРИКИ))
        for запис in шов:
            for ключ in ("farm_id", "canonical_field_id", "crop", "season",
                         "metric_id", "value", "unit", "sign", "status",
                         "origin", "support", "reference_profile_id",
                         "reference_profile_version",
                         "reference_method_version", "data_snapshot_id",
                         "calculated_at"):
                self.assertIn(ключ, запис)
            self.assertEqual(запис["unit"], В.ОДИНИЦЯ)
            self.assertFalse(запис["zero_substituted_for_unknown"])

    def test_payload_03_має_все_для_результату_і_практики(self):
        багаторічні = В.багаторічне(self.записи)
        payload = В.payload_03(self.записи, багаторічні, self.к.поля)
        поле = payload["SYN-F01"]
        self.assertEqual(поле["canonical_field_id"], "SYN-F01")
        сезон = поле["seasons"][0]
        for ключ in ("season", "crop", "actual_t_ha", "reference_t_ha",
                     "signed_deviation_t_ha", "shortfall_t_ha",
                     "outperformance_t_ha", "reference_status",
                     "support_confidence", "reference_profile_id",
                     "reference_profile_version", "reference_method_version",
                     "profile_status"):
            self.assertIn(ключ, сезон)

    def test_смуга_не_називається_довірчим_інтервалом(self):
        для = [з for з in self.записи if з.get("reference_stability_band")]
        self.assertTrue(для)
        for з in для:
            смуга = з["reference_stability_band"]
            self.assertEqual(смуга["name"], "REFERENCE_STABILITY_BAND")
            self.assertFalse(смуга["is_statistical_confidence_interval"])

    def test_челенджери_не_усереднюються_в_канон(self):
        for з in self.записи:
            for ч in з["challengers"]:
                self.assertFalse(ч["canonical"])
            self.assertFalse(з["challenger_disagreement"]
                             ["averaged_into_canonical"])

    def test_щонайменше_два_челенджери(self):
        self.assertGreaterEqual(len(Р.ЧЕЛЕНДЖЕРИ), 2)
        роли = {ч(self.к, self.к.цілі()[0], self.п.параметри)["role"]
                for ч in Р.ЧЕЛЕНДЖЕРИ}
        self.assertGreaterEqual(len(роли), 2)

    def test_розбіжність_знижує_довіру(self):
        базовий = {"established": True, "fallback_depth": 1,
                   "effective_peer_support": 10.0,
                   "mean_similarity_support": 0.9, "target_field_type": "СВ"}
        параметри = Р.Параметри(мін_опора=3.0)
        згода = Р.довіра(базовий, параметри,
                         {"max_relative_disagreement": 0.02})
        незгода = Р.довіра(базовий, параметри,
                           {"max_relative_disagreement": 0.9})
        self.assertEqual(згода, "HIGH")
        self.assertNotEqual(незгода, "HIGH")


if __name__ == "__main__":
    unittest.main(verbosity=2)
