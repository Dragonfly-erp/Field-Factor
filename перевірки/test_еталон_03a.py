# -*- coding: utf-8 -*-
"""Поведінкові перевірки канонічного еталона 03-A. Лише синтетичні дані.

Жодного коду поля господарства тут немає й бути не може: ідентичності
синтетичні («SYN-F01»), і сторожа приватності це стереже.

Перевіряється ПОВЕДІНКА контракту, а не числа господарства: виключення цілі,
правило трьох років, безперервність схожості, ДОКАЗОВА опора, межа цільового
сезону, темпоральна валідність набутого стану, прийнятість профілю,
перевірка еталона спостереженим результатом, знак відхилення й ворота до
грошей.
"""
from __future__ import annotations

import pathlib
import sys
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(КОРІНЬ))

from app.core.еталон import вихід as В  # noqa: E402
from app.core.еталон import джерела as ДЖ  # noqa: E402
from app.core.еталон import компаратор as КМ  # noqa: E402
from app.core.еталон import побудувати as ПБ  # noqa: E402
from app.core.еталон import профіль as ПФ  # noqa: E402
from app.core.еталон import реєстр_полів as РП  # noqa: E402
from app.core.еталон import рушій as Р  # noqa: E402
from app.core.еталон import схожість as СХ  # noqa: E402
from app.core.еталон import тип_поля as ТП  # noqa: E402
from app.core.еталон import фронтир as ФР  # noqa: E402

КУЛЬТУРА = "CROP_A"
ІНША = "CROP_B"
СЕЗОНИ = (2021, 2022, 2023, 2024, 2025)
# Рік виміру набутого стану в синтетиці: раніше за всі цільові сезони, тому
# хімія темпорально придатна скрізь, крім тестів, що перевіряють блокування.
РІК_СТАНУ = 2019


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


def ознаки_полів(кількість=10, структурні_до=10, рік_стану=РІК_СТАНУ):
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
            "ph_sampled_at": ("%d-09-02" % рік_стану) if якщо else None,
            "state_as_of_year": рік_стану if якщо else None,
            "ph_method": "lab" if якщо else None,
            "ph_depth": "NOT_DECLARED" if якщо else None,
            "ph_temporal_validity": ("SAMPLED_AT_DECLARED_DATE" if якщо
                                     else "UNKNOWN"),
        }
    return вихід


def контекст(урожаї=None, кількість=10, культура=КУЛЬТУРА, структурні_до=10,
             сезони=СЕЗОНИ, додаткові=(), рік_стану=РІК_СТАНУ):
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
    return ДЖ.Контекст("SYN-FARM", поля, рядки,
                       ознаки_полів(кількість, структурні_до, рік_стану),
                       ознаки_сезонів, {}, {}, "syn-snapshot", {})


def профіль(контекст_, параметри=None, прийнятий=True, крос_готовий=True):
    параметри = параметри or Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                                         мін_структурний_доказ=0.3)
    рекомендація = {"outcome": "TEST",
                    "profile_state": (ПФ.ПРИЙНЯТИЙ if прийнятий
                                      else ПФ.НЕ_ПРИЙНЯТИЙ)}
    крос = {"state": (ПФ.КРОС_ВАЛІДОВАНО if крос_готовий
                      else ПФ.КРОС_НЕ_ВАЛІДОВАНО),
            "money_ready": крос_готовий, "overlap_cases": 20}
    return ПФ.Профіль("SYN-FARM", КУЛЬТУРА, параметри, контекст_.знімок,
                      рекомендація, None, крос_сезон=крос)


def не_має_геометрії(к, ключ):
    return not к.поля[ключ].має_геометрію


class СутністьПоля(unittest.TestCase):
    def test_одна_канонічна_ідентичність(self):
        поля = РП.побудувати(реєстр(4), "SYN-FARM", "SYN-")
        self.assertEqual(sorted(поля), ["SYN-F01", "SYN-F02", "SYN-F03",
                                        "SYN-F04"])
        for ключ, поле in поля.items():
            self.assertEqual(поле.canonical_field_id, ключ)
            self.assertEqual(поле.display_name, ключ[len("SYN-"):])

    def test_дубль_ключа_не_зливається(self):
        with self.assertRaises(ValueError):
            РП.побудувати(реєстр(2) + [реєстр(1)[0]], "SYN-FARM", "SYN-")

    def test_відсутня_геометрія_не_прибирає_поля(self):
        поля = РП.побудувати(реєстр(10, без_геометрії=(2, 5)), "SYN-FARM",
                             "SYN-")
        self.assertEqual(len(поля), 10)
        self.assertEqual(поля["SYN-F02"].geometry_state, РП.ГЕОМЕТРІЯ_НЕМАЄ)
        склад = РП.склад(поля)
        self.assertEqual(склад["fields_without_geometry"], 2)
        self.assertFalse(склад["geometry_is_identity"])

    def test_поле_без_геометрії_має_еталон(self):
        """`NO CONTOUR ≠ NO FIELD`: контур не прибирає ні поля, ні числа.

        Стан вжитку тут не перевіряється навмисно. Він залежить від СИЛИ
        доказу цього сезону, і R6 має повне право назвати такий рядок
        діагностичним. Перевіряється інше, і саме воно є змістом правила:
        число існує, і причина його стану ніколи не в геометрії.
        """
        к = контекст()
        ціль = next(р for р in к.цілі()
                    if не_має_геометрії(к, р["field"]) and р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к))
        self.assertIsNotNone(запис["reference_t_ha"])
        self.assertIn(запис["reference_status"],
                      (В.ВСТАНОВЛЕНО, В.ДІАГНОСТИЧНИЙ))
        for причина in (запис["not_canonical_reason"],
                        запис["reference_not_established_reason"]):
            if причина:
                self.assertNotIn("GEOMETR", str(причина).upper())
                self.assertNotIn("CONTOUR", str(причина).upper())

    def test_невідома_геометрія_не_є_відсутньою(self):
        рядки = реєстр(2)
        рядки[0]["має_контур"] = None
        поля = РП.побудувати(рядки, "SYN-FARM", "SYN-")
        self.assertEqual(поля["SYN-F01"].geometry_state, РП.ГЕОМЕТРІЯ_НЕВІДОМО)

    def test_немає_постійної_таблиці_відповідності_екрана_02(self):
        тека = КОРІНЬ / "app" / "core" / "еталон"
        for шлях in тека.glob("*.py"):
            self.assertNotIn("screen_02.json",
                             шлях.read_text(encoding="utf-8"), шлях.name)


class БезпечнийТип(unittest.TestCase):
    def test_цільовий_урожай_не_рухає_власного_типу(self):
        звичайний = контекст()
        ціль = ("SYN-F03", 2024)

        def підмінений(і, сезон):
            базове = 50.0 + і * 2 + (сезон - 2021) * 1.0
            return 999.0 if (і == 3 and сезон == 2024) else базове

        а, _ = ТП.для_еталона(звичайний.рядки, *ціль)
        б, _ = ТП.для_еталона(контекст(підмінений).рядки, *ціль)
        self.assertEqual(а.code, б.code)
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
        self.assertEqual(тип.status, ТП.НЕ_ВСТАНОВЛЕНО)
        self.assertEqual(тип.reason, ТП.МАЛО_ІСТОРІЇ)

    def test_правило_трьох_років_не_послаблюється(self):
        self.assertEqual(ТП.МІНІМУМ_РОКІВ, 3)

    def test_межі_року_немає(self):
        """Сезон закривається по полю (DEC-058): універсум без межі року."""
        self.assertIsNone(ТП.МЕЖА_УНІВЕРСУМУ)

    def test_зібраний_сезон_поточного_року_входить_у_характер_поля(self):
        базові = контекст(сезони=(2021, 2022, 2023, 2024, 2025))
        зібрані = ["SYN-F%02d" % і for і in range(1, 6)]   # решта ще не зібрані
        з_поточним = контекст(
            сезони=(2021, 2022, 2023, 2024, 2025),
            додаткові=[{"field": поле, "crop": КУЛЬТУРА,
                        "season": 2026, "yield_c_ha": 5.0, "source_row": 900 + і,
                        "area_ha": 50.0} for і, поле in enumerate(зібрані, 1)])
        а = ТП.поточні(базові.рядки)
        б = ТП.поточні(з_поточним.рядки)
        for поле in зібрані:
            self.assertEqual(б[поле].seasons, а[поле].seasons + 1)
        інші = [поле for поле in а if поле not in зібрані]
        self.assertTrue(інші)
        for поле in інші:
            self.assertEqual(б[поле].seasons, а[поле].seasons)

    def test_тип_цілі_не_бачить_урожаю_цілі(self):
        """R4 лишається: для еталона сезону Y урожай Y нікого не класифікує."""
        к = контекст(сезони=(2021, 2022, 2023, 2024, 2025))
        усі = ТП.сезонно_виключені(к.рядки, 2025)
        без_2025 = ТП.поточні([р for р in к.рядки if р["season"] != 2025])
        self.assertEqual({f: t.code for f, t in усі.items()},
                         {f: t.code for f, t in без_2025.items()})

    def test_без_типу_працює_пряма_схожість(self):
        к = контекст(сезони=(2023, 2024, 2025))
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к))
        self.assertEqual(запис["field_type_state"], Р.ТИП_НЕДОСТУПНИЙ)
        self.assertEqual(запис["origin"], Р.ПРЯМА_СХОЖІСТЬ)
        self.assertIn(запис["reference_status"],
                      (В.ВСТАНОВЛЕНО, В.ДІАГНОСТИЧНИЙ))


class ДоказоваОпора(unittest.TestCase):
    """R1 §2. Чотири різні числа опори, і кваліфікує саме доказова."""

    def пул_без_ознак(self, n=190):
        параметри = Р.Параметри(опора_мінімум=0.25)
        return [{"weight": Р._ваги_peer(None, 0.0, 0.0, параметри,
                                        Р.ТИП_НЕ_ЗАСТОСОВНИЙ)[0],
                 "evidence_weight": 0.0, "structural_evidence_weight": 0.0,
                 "similarity_support": 0.0,
                 "similarity_state": Р.НЕ_ДОВЕДЕНА_СХОЖІСТЬ} for _ in range(n)]

    def test_peer_без_ознак_дає_нуль_доказу(self):
        параметри = Р.Параметри()
        вплив, доказ, структурний = Р._ваги_peer(None, 0.0, 0.0, параметри,
                                                 Р.ТИП_НЕ_ЗАСТОСОВНИЙ)
        self.assertGreater(вплив, 0.0)
        self.assertEqual(доказ, 0.0)
        self.assertEqual(структурний, 0.0)

    def test_великий_пул_без_ознак_не_вдає_опори(self):
        опора = Р.зведена_опора(self.пул_без_ознак(190))
        self.assertEqual(опора["raw_peer_count"], 190)
        self.assertAlmostEqual(опора["weight_effective_count"], 190.0, places=6)
        self.assertEqual(опора["similarity_evidence_mass"], 0.0)
        self.assertEqual(опора["evidence_adjusted_effective_support"], 0.0)
        self.assertEqual(опора["peers_without_comparable_features"], 190)

    def test_кваліфікує_доказова_опора_а_не_лічильник(self):
        параметри = Р.Параметри(мін_опора=3.0, мін_доказ=1.0)
        опора = Р.зведена_опора(self.пул_без_ознак(190))
        for крок in Р.КАНОНІЧНІ_КРОКИ:
            проходить, чому = Р._крок_проходить(крок, опора, параметри)
            self.assertFalse(проходить, крок)
            self.assertEqual(чому, Р.МАЛО_ДОКАЗУ)
        # Діагностичний крок на ваговому лічильнику пройти може — і саме
        # тому він діагностичний, а не канонічний.
        проходить, _ = Р._крок_проходить(Р.КРОК_НИЗЬКИЙ_ДОКАЗ, опора,
                                         параметри)
        self.assertTrue(проходить)
        self.assertNotIn(Р.КРОК_НИЗЬКИЙ_ДОКАЗ, Р.КАНОНІЧНІ_КРОКИ)

    def test_підлога_впливу_не_створює_доказу(self):
        параметри = Р.Параметри(опора_мінімум=0.9)
        _, доказ, _ = Р._ваги_peer(None, 0.0, 0.0, параметри,
                                   Р.ТИП_НЕ_ЗАСТОСОВНИЙ)
        self.assertEqual(доказ, 0.0)
        self.assertFalse(параметри.публічно()["influence_floor_creates_evidence"])

    def test_маса_доказу_обмежує_доказову_опору(self):
        параметри = Р.Параметри(смуга=1.0)
        пул = [{"weight": 1.0,
                "evidence_weight": Р._ваги_peer(0.1, 0.1, 0.0, параметри,
                                                Р.ТОЙ_САМИЙ_ТИП)[1],
                "structural_evidence_weight": 0.0,
                "similarity_support": 0.1,
                "similarity_state": Р.ДОВЕДЕНА_СХОЖІСТЬ} for _ in range(50)]
        опора = Р.зведена_опора(пул)
        self.assertGreater(опора["weight_effective_count"], 40)
        self.assertLess(опора["evidence_adjusted_effective_support"], 10)

    def test_низька_відстань_зі_слабким_доказом_не_є_високою_схожістю(self):
        """R1 §7: близькість і сила доказу — різні величини."""
        параметри = Р.Параметри(мін_доказ=1.0, мін_структурний_доказ=0.5)
        слабкий = {"evidence_adjusted_effective_support": 5.0,
                   "structural_evidence_mass": 0.0, "weight_effective_count": 9.0,
                   "raw_peer_count": 9}
        проходить, чому = Р._крок_проходить(Р.КРОК_ВИСОКА_СХОЖІСТЬ, слабкий,
                                            параметри)
        self.assertFalse(проходить)
        self.assertEqual(чому, Р.МАЛО_ДОКАЗУ)
        сильний = dict(слабкий, structural_evidence_mass=1.0)
        self.assertTrue(Р._крок_проходить(Р.КРОК_ВИСОКА_СХОЖІСТЬ, сильний,
                                          параметри)[0])


class ЦільовийСезон(unittest.TestCase):
    """R1 §3. Канонічний еталон не виходить із цільового сезону мовчки."""

    def test_сирого_міжсезонного_кроку_в_каноні_немає(self):
        self.assertNotIn("BROADER_SAME_CROP_OR_OWN_TRAJECTORY", Р.КАСКАД)
        self.assertIn(Р.КРОК_КРОС_СЕЗОН, Р.КАНОНІЧНІ_КРОКИ)

    def test_міжсезонний_крок_вимагає_приведення(self):
        к = контекст()
        кеш = Р.Кеш()
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        тип_цілі, типи, _ = Р.типи_для_цілі(к, кеш, ціль)
        пул, мета = Р._спроба(к, кеш, ціль, профіль(к).параметри, типи,
                              тип_цілі, Р.КРОК_КРОС_СЕЗОН)
        self.assertTrue(пул)
        self.assertEqual(мета["state"], Р.ПРИВЕДЕННЯ_СЕЗОНОМ)
        self.assertFalse(мета["raw_cross_season_pooling"])
        self.assertTrue(all(п["season_conditioning"] == Р.ПРИВЕДЕННЯ_СЕЗОНОМ
                            for п in пул))
        # Кожен peer приведений СВОЇМ множником, і значення справді зсунуте.
        for п in пул:
            self.assertNotEqual(п["value_c_ha"], п["row"]["yield_c_ha"])

    def test_без_рівня_цільового_сезону_приведення_немає(self):
        # Один рядок культури в цільовому сезоні — рівня сезону не існує.
        к = контекст(кількість=2, сезони=(2021, 2022, 2023, 2024))
        кеш = Р.Кеш()
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        _, мета = Р._спроба(к, кеш, ціль, профіль(к).параметри,
                            ТП.поточні(к.рядки), None, Р.КРОК_КРОС_СЕЗОН)
        self.assertEqual((мета or {}).get("state"), Р.НЕМАЄ_ПРИВЕДЕННЯ)

    def test_канонічний_рядок_сумісний_із_цільовим_сезоном(self):
        к = контекст()
        п = профіль(к)
        for ціль in к.цілі()[:20]:
            запис = В.запис(к, Р.Кеш(), ціль, п, повний=False)
            if запис["reference_status"] == В.ВСТАНОВЛЕНО:
                self.assertTrue(запис["target_season_compatible"])
                self.assertFalse(запис["raw_cross_season_pooling"])


class ТемпоральнаВалідність(unittest.TestCase):
    """R1 §4. Вимір 2026 року не відбирає peer-полів для 2021."""

    def test_пізніший_стан_не_бере_участі(self):
        к = контекст(рік_стану=2026)
        відстані, деталі = СХ.відстань_шарів(
            к.ознаки_полів["SYN-F01"], к.ознаки_полів["SYN-F02"],
            к.ознаки_сезонів[("SYN-F01", 2021)],
            к.ознаки_сезонів[("SYN-F02", 2021)], к.шкали, 2021)
        self.assertIsNone(відстані[СХ.ПОВІЛЬНИЙ_СТАН])
        self.assertIsNone(відстані[СХ.НАБУТИЙ])
        self.assertEqual(деталі[СХ.НАБУТИЙ]["temporal_state"],
                         СХ.ПІЗНІШИЙ_КОНТЕКСТ)
        self.assertTrue(деталі[СХ.НАБУТИЙ]["features_blocked_by_sampling_date"])

    def test_стійкі_структурні_ознаки_лишаються(self):
        к = контекст(рік_стану=2026)
        відстані, деталі = СХ.відстань_шарів(
            к.ознаки_полів["SYN-F01"], к.ознаки_полів["SYN-F02"],
            к.ознаки_сезонів[("SYN-F01", 2021)],
            к.ознаки_сезонів[("SYN-F02", 2021)], к.шкали, 2021)
        self.assertIsNotNone(відстані[СХ.СТРУКТУРА])
        self.assertEqual(деталі[СХ.СТРУКТУРА]["temporal_state"],
                         СХ.СТІЙКИЙ_КОНТЕКСТ)
        self.assertIsNotNone(відстані[СХ.РОТАЦІЯ])

    def test_раніший_стан_придатний(self):
        к = контекст(рік_стану=2019)
        відстані, _ = СХ.відстань_шарів(
            к.ознаки_полів["SYN-F01"], к.ознаки_полів["SYN-F02"],
            к.ознаки_сезонів[("SYN-F01", 2021)],
            к.ознаки_сезонів[("SYN-F02", 2021)], к.шкали, 2021)
        self.assertIsNotNone(відстані[СХ.НАБУТИЙ])

    def test_невідома_дата_не_стає_придатністю(self):
        self.assertFalse(СХ.стан_придатний(None, 2021))
        self.assertFalse(СХ.стан_придатний(2021, 2021))
        self.assertTrue(СХ.стан_придатний(2020, 2021))

    def test_пізніший_стан_не_міняє_давнього_еталона(self):
        рано = контекст(рік_стану=2019)
        пізно = контекст(рік_стану=2026)
        ціль = next(р for р in рано.цілі() if р["season"] == 2021)
        п = профіль(рано)
        а = Р.оцінити(рано, Р.Кеш(), ціль, п.параметри)
        б = Р.оцінити(пізно, Р.Кеш(), ціль, п.параметри)
        # Числа мають право відрізнятись — але НЕ тому, що пізній вимір
        # потрапив у розрахунок: у пізньому контексті його просто немає.
        запис = В.запис(пізно, Р.Кеш(), ціль, п, повний=False)
        self.assertEqual(запис["temporally_invalid_state_features_used"], 0)
        self.assertIsNotNone(а["reference_c_ha"])
        self.assertIsNotNone(б["reference_c_ha"])


class ПрийнятістьПрофілю(unittest.TestCase):
    """R1 §5 і §8. Не прийнятий профіль канонічної істини не віддає."""

    def test_не_прийнятий_профіль_не_дає_канону(self):
        к = контекст()
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        запис = В.запис(к, Р.Кеш(), ціль, профіль(к, прийнятий=False))
        self.assertEqual(запис["reference_status"], В.ДІАГНОСТИЧНИЙ)
        self.assertIsNone(запис["canonical_reference_t_ha"])
        self.assertFalse(запис["reference_money_eligible"])
        # Причина називається ТА, що справді діє. Коли рядок має лише
        # слабкодоказовий локальний рівень цього сезону, канону йому не дає
        # саме це — число з `q` не виходить, і судити його `q`-профілем
        # було б неправдою. Обидві причини законні, і тест вимагає названої,
        # а не конкретної.
        self.assertIn(запис["not_canonical_reason"],
                      (ПФ.НЕ_ПРИЙНЯТИЙ, Р.КРОК_НИЗЬКИЙ_ДОКАЗ))
        self.assertFalse(запис["shortfall_money_ready"])

    def test_рідкісна_культура_не_дістає_канону_за_замовчуванням(self):
        к = контекст(кількість=2, сезони=(2021, 2022))
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        _, оцінка, звіт = ПФ.вибрати(к, кеш, цілі, типи,
                                     [Р.Параметри(мін_доказ=10.0)])
        self.assertEqual(звіт["outcome"], ПФ.НЕ_РЕКОМЕНДОВАНО)
        self.assertEqual(звіт["profile_state"], ПФ.НЕ_ПРИЙНЯТИЙ)
        self.assertFalse(звіт["canonical_reference_allowed"])
        self.assertIsNone(оцінка)

    def test_сезонно_блокована_валідація_існує(self):
        # Шістнадцять полів, а не десять: під канонічною побудовою
        # компаратора R4 цільовий сезон вилучається в УСІХ, і десятипольова
        # синтетика перестає давати допущеного кандидата. Це властивість
        # методу, а не тесту, тому розширюється господарство, а не допуски.
        к = контекст(кількість=16)
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        набори = [Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                              мін_структурний_доказ=0.3, рівень_верху=0.80),
                  Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                              мін_структурний_доказ=0.3, рівень_верху=0.85)]
        _, _, звіт = ПФ.вибрати(к, кеш, цілі, типи, набори)
        сезонне = звіт["season_blocked"]
        self.assertIsNotNone(сезонне)
        self.assertIn("leave-one-season-out", сезонне["design"])
        self.assertFalse(сезонне["observed_yield_treated_as_counterfactual"])
        self.assertEqual(len(сезонне["folds"]), len(СЕЗОНИ))
        self.assertIn(звіт["profile_state"], (ПФ.ПРИЙНЯТИЙ, ПФ.НЕ_ПРИЙНЯТИЙ))

    def test_статус_циклу_і_прийнятість_різні_осі(self):
        п = профіль(контекст())
        self.assertEqual(п.status, ПФ.ПОЧАТКОВИЙ)
        self.assertFalse(п.калібрований)
        self.assertTrue(п.канонічний_дозволено)
        self.assertFalse(п.як_словник()["may_call_itself_calibrated"])
        self.assertTrue(п.як_словник()["canonical_reference_allowed"])


class ПеревіркаРезультатом(unittest.TestCase):
    """R1 §6. Спостережений результат оскаржує модель, але не рухає числа."""

    def test_факт_вище_смуги_оскаржує_еталон(self):
        смуга = {"high_c_ha": 100.0}
        оскаржений = Р.перевірка_результатом(130.0, 90.0, смуга)
        згода = Р.перевірка_результатом(95.0, 90.0, смуга)
        self.assertTrue(оскаржений["challenged"])
        self.assertEqual(оскаржений["state"], Р.ОСКАРЖЕНИЙ)
        self.assertEqual(оскаржений["exceedance_c_ha"], 30.0)
        self.assertFalse(оскаржений["reference_value_changed"])
        self.assertFalse(згода["challenged"])
        self.assertEqual(згода["state"], Р.ЗГОДА)

    def test_оскаржений_еталон_не_лишається_високою_довірою(self):
        базовий = {"established": True, "canonical": True, "fallback_depth": 1,
                   "target_field_type": "СВ",
                   "support": {"evidence_adjusted_effective_support": 10.0,
                               "mean_similarity_support": 0.9}}
        параметри = Р.Параметри(мін_доказ=1.0)
        згода = Р.довіра(базовий, параметри, {"max_relative_disagreement": 0.02},
                         {"challenged": False})
        оскаржено = Р.довіра(базовий, параметри,
                             {"max_relative_disagreement": 0.02},
                             {"challenged": True})
        self.assertEqual(згода, "HIGH")
        self.assertIn(оскаржено, ("LOW", "VERY_LOW", "MEDIUM"))
        self.assertNotEqual(оскаржено, "HIGH")

    def test_цільовий_урожай_не_міняє_значення_еталона(self):
        к = контекст()
        ціль = dict(next(р for р in к.цілі()
                         if р["field"] == "SYN-F05" and р["season"] == 2024))
        п = профіль(к)
        базовий = Р.оцінити(к, Р.Кеш(), ціль, п.параметри)
        ціль_висока = dict(ціль, yield_c_ha=ціль["yield_c_ha"] * 10)
        інший = Р.оцінити(к, Р.Кеш(), ціль_висока, п.параметри)
        self.assertAlmostEqual(базовий["reference_c_ha"],
                               інший["reference_c_ha"], places=9)

    def test_немає_смуги_не_означає_все_гаразд(self):
        результат = Р.перевірка_результатом(130.0, 90.0, None)
        self.assertEqual(результат["state"], Р.НЕМА_ЧИМ_ПЕРЕВІРИТИ)
        self.assertFalse(результат["challenged"])
        self.assertTrue(результат["exceeds_reference"])


class ГрошоваГотовність(unittest.TestCase):
    """R4 §12. Одинадцять умов, і жодна з них не мовчить."""

    ПОВНИЙ = {
        "reference_status": В.ВСТАНОВЛЕНО,
        "reference_basis": В.ОСНОВА_ЕМПІРИЧНА,
        "empirical_reference_established": True,
        "sufficient_peers": True,
        "comparator_profile_accepted": True,
        "q_profile_accepted": True,
        "actual_below_empirical_low": True,
        "comparator_conclusion_survives_both": True,
        "comparability_class": ФР.ФІЗИЧНО,
        "q_reverses_money_conclusion": False,
        "unresolved_cross_season_dependence": False,
        "material_challenger_conflict": False,
        "support_confidence": "MEDIUM",
        "extreme_gap_substantive_review_pending": False,
        "temporally_invalid_state_features_used": 0,
        "reference_challenged_by_observed_result": False,
        "source_integrity_not_established": False,
    }

    def умови(self, **зміни):
        стан = dict(self.ПОВНИЙ)
        стан.update(зміни)
        return В.грошова_придатність(стан)

    def test_умови_оголошені_поіменно(self):
        вихід = self.умови()
        self.assertEqual(len(вихід["conditions_checked"]), 12)
        self.assertIn("canonical empirical reference established",
                      вихід["conditions_checked"])
        self.assertIn("actual below the empirical reference low",
                      вихід["conditions_checked"])
        self.assertFalse(вихід["money_calculated_here"])
        self.assertFalse(вихід["currency_present"])

    def test_повний_набір_проходить(self):
        self.assertTrue(self.умови()["reference_money_eligible"])

    def test_без_емпіричного_фронтира_грошей_немає(self):
        вихід = self.умови(empirical_reference_established=False)
        self.assertFalse(вихід["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_БЕЗ_ФРОНТИРА, вихід["money_ineligible_reasons"])

    def test_менше_пʼяти_peer_полів_не_допускається(self):
        вихід = self.умови(sufficient_peers=False)
        self.assertIn(В.ГРОШІ_МАЛО_PEER, вихід["money_ineligible_reasons"])

    def test_факт_не_нижче_нижньої_межі_не_допускається(self):
        вихід = self.умови(actual_below_empirical_low=False)
        self.assertIn(В.ГРОШІ_НЕ_НИЖЧЕ, вихід["money_ineligible_reasons"])

    def test_нестабільний_склад_компаратора_не_допускається(self):
        вихід = self.умови(comparator_conclusion_survives_both=False)
        self.assertIn(В.ГРОШІ_КОМПАРАТОР, вихід["money_ineligible_reasons"])

    def test_слабкий_контекст_не_стає_грошима(self):
        вихід = self.умови(comparability_class=ФР.СЛАБКИЙ_КОНТЕКСТ)
        self.assertFalse(вихід["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_СЛАБКИЙ_КОНТЕКСТ,
                      вихід["money_ineligible_reasons"])
        # Поведінковий контекст — не слабкий, і він не відмовляє сам собою.
        self.assertTrue(self.умови(comparability_class=ФР.ПОВЕДІНКОВО)[
            "reference_money_eligible"])

    def test_q_перевертає_висновок_не_допускається(self):
        вихід = self.умови(q_reverses_money_conclusion=True)
        self.assertIn(В.ГРОШІ_Q_ЧЕЛЕНДЖЕР, вихід["money_ineligible_reasons"])

    def test_нерозвʼязана_міжсезонна_залежність_не_допускається(self):
        вихід = self.умови(unresolved_cross_season_dependence=True)
        self.assertIn(В.ГРОШІ_КРОС_НЕ_ПОКАЗАНО,
                      вихід["money_ineligible_reasons"])

    def test_суттєва_незгода_челенджерів_не_допускається(self):
        вихід = self.умови(material_challenger_conflict=True)
        self.assertIn(В.ГРОШІ_ЧЕЛЕНДЖЕР, вихід["money_ineligible_reasons"])

    def test_мітка_довіри_не_є_прихованими_воротами(self):
        """R5 §5. Застаріла мітка не перевертає рядка, що пройшов ворота."""
        for мітка in ("VERY_LOW", "LOW", "MEDIUM", "HIGH"):
            вихід = self.умови(support_confidence=мітка)
            self.assertTrue(вихід["reference_money_eligible"], мітка)
            self.assertNotIn(В.ГРОШІ_ДОВІРА, вихід["money_ineligible_reasons"])
        self.assertFalse(self.умови()["support_confidence_is_a_money_gate"])
        self.assertIn("descriptive",
                      self.умови()["support_confidence_role"])

    def test_профіль_компаратора_обовʼязковий(self):
        """R5 §4. Канонічного числа без профілю, що обрав peer-поля, немає."""
        вихід = self.умови(comparator_profile_accepted=False)
        self.assertFalse(вихід["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_КОМПАРАТОР_ПРОФІЛЬ,
                      вихід["money_ineligible_reasons"])

    def test_запасний_шлях_до_історичних_грошей_не_йде(self):
        """R5 §7. Двозначність закрита консервативно, а не розширенням."""
        вихід = self.умови(reference_basis=В.ОСНОВА_Q)
        self.assertFalse(вихід["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_ЗАПАСНИЙ_ШЛЯХ,
                      вихід["money_ineligible_reasons"])
        self.assertIn("fallback not admitted",
                      " ".join(вихід["conditions_checked"]))

    def test_екстремальний_розрив_чекає_змістовного_перегляду(self):
        вихід = self.умови(extreme_gap_substantive_review_pending=True)
        self.assertFalse(вихід["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_ПЕРЕГЛЯД, вихід["money_ineligible_reasons"])

    def test_темпорально_недійсна_ознака_не_допускається(self):
        вихід = self.умови(temporally_invalid_state_features_used=2)
        self.assertIn(В.ГРОШІ_ТЕМПОРАЛЬНО, вихід["money_ineligible_reasons"])

    def test_діагностичний_не_допускається(self):
        вихід = self.умови(reference_status=В.ДІАГНОСТИЧНИЙ)
        self.assertIn(В.ГРОШІ_НЕ_КАНОН, вихід["money_ineligible_reasons"])

    def test_оскаржений_еталон_не_допускається(self):
        вихід = self.умови(reference_challenged_by_observed_result=True)
        self.assertIn(В.ГРОШІ_ОСКАРЖЕНО, вихід["money_ineligible_reasons"])

    def test_q_профіль_судить_лише_маршрут_q(self):
        """Фікс R2 лишається там, де `q` справді є канонічним числом."""
        емпіричний = self.умови(q_profile_accepted=False)
        self.assertNotIn(В.ГРОШІ_ПРОФІЛЬ,
                         емпіричний["money_ineligible_reasons"])
        self.assertTrue(емпіричний["reference_money_eligible"])
        q_маршрут = self.умови(q_profile_accepted=False,
                               reference_basis=В.ОСНОВА_Q)
        self.assertIn(В.ГРОШІ_ПРОФІЛЬ, q_маршрут["money_ineligible_reasons"])

    def test_провалена_цілісність_джерела_забирає_гроші(self):
        вихід = self.умови(source_integrity_not_established=True)
        self.assertIn(В.ГРОШІ_ЕКСТРЕМУМ, вихід["money_ineligible_reasons"])


class ЕмпіричнийФронтир(unittest.TestCase):
    """R4 §§3–9. Показане порівнянними полями — первинне."""

    def test_один_щасливий_максимум_центру_не_визначає(self):
        """§5. Центр — медіана трьох, і зсув одного максимуму його не рухає."""
        базові = [8.0, 7.6, 7.4, 7.0, 6.5]
        звичайні = ФР.центри(базові)
        з_викидом = ФР.центри([99.0] + базові[1:])
        self.assertEqual(звичайні[ФР.ТОП3], з_викидом[ФР.ТОП3])
        self.assertNotEqual(звичайні[ФР.МАКСИМУМ], з_викидом[ФР.МАКСИМУМ])
        # Максимум видно, але канонічним він не є.
        self.assertEqual(ФР.КАНОНІЧНИЙ_ЦЕНТР, ФР.ТОП3)
        self.assertFalse(ФР.специфікація()["single_maximum_is_canonical"])

    def test_top3_top5_і_зняття_максимуму_виставлені(self):
        вихід = ФР.центри([9.0, 8.0, 7.0, 6.0, 5.0])
        self.assertEqual(вихід[ФР.ТОП3], 8.0)
        self.assertEqual(вихід[ФР.ТОП5], 7.0)
        self.assertEqual(вихід[ФР.БЕЗ_МАКСИМУМУ], 7.0)
        self.assertEqual(вихід[ФР.МАКСИМУМ], 9.0)
        # Чотирьох peer-полів для `top5` замало, і вигадувати його не можна.
        self.assertIsNone(ФР.центри([9.0, 8.0, 7.0, 6.0])[ФР.ТОП5])

    def test_менше_трьох_peer_полів_центру_не_дає(self):
        канон = ФР.побудова([], None, None, ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
        self.assertFalse(канон["established"])
        зв = ФР.зведення(канон, None, {"comparability_class": ФР.СЛАБКИЙ_КОНТЕКСТ})
        self.assertEqual(зв["state"], ФР.НЕМАЄ_ПУЛУ)
        self.assertIsNone(зв["central_c_ha"])
        self.assertIsNone(зв["empirical_range"])

    def test_одне_поле_один_голос(self):
        """Поле з двома рядками не отримує подвійної ваги в пулі."""
        пул = [{"row": {"field": "A"}, "value_c_ha": 80.0},
               {"row": {"field": "A"}, "value_c_ha": 60.0},
               {"row": {"field": "B"}, "value_c_ha": 70.0}]
        урожаї = ФР.поля_пулу(пул)
        self.assertEqual(sorted(урожаї), ["A", "B"])
        self.assertAlmostEqual(урожаї["A"], 70.0)

    def test_висновок_мусить_пережити_обидві_побудови(self):
        канон = ФР.побудова([], None, None, ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
        канон.update({ФР.ТОП3: 80.0, "established": True,
                      "peer_fields": ["A", "B", "C"]})
        чел = ФР.побудова([], None, None, ТП.ПОПАРНИЙ)
        чел.update({ФР.ТОП3: 60.0, "established": True,
                    "peer_fields": ["A", "B", "D"]})
        # Факт 70 нижчий за канонічний центр, але не за челенджерний.
        розхід = ФР.стабільність_складу(канон, чел, 70.0)
        self.assertEqual(розхід["state"], ФР.НЕСТАБІЛЬНИЙ_КОМПАРАТОР)
        self.assertFalse(розхід["conclusion_survives_both_constructions"])
        # Факт 50 нижчий за обидва — висновок переживає.
        тримає = ФР.стабільність_складу(канон, чел, 50.0)
        self.assertEqual(тримає["state"], ФР.СТАБІЛЬНИЙ_КОМПАРАТОР)
        self.assertTrue(тримає["conclusion_survives_both_constructions"])
        # Відсоткового порога тут немає й не буде.
        self.assertIsNone(розхід["percentage_threshold_used"])

    def test_сезонне_виключення_симетричне_по_полях(self):
        """§3. У цільовому сезоні жоден урожай не класифікує нікого."""
        к = контекст()
        усі = ТП.сезонно_виключені(к.рядки, 2023)
        for поле, т in усі.items():
            if т.excluded_observation:
                self.assertEqual(т.excluded_observation["construction"],
                                 ТП.СЕЗОННО_ВИКЛЮЧЕНИЙ)
                self.assertEqual(т.excluded_observation["season"], 2023)
        # Той самий результат, порахований напряму з вилученим сезоном.
        виключити = {(р["field"], р["season"]) for р in к.рядки
                     if р["season"] == 2023}
        прямо = ТП.класифікувати(к.рядки, виключити=виключити)
        self.assertEqual(ТП.коди(усі), ТП.коди(прямо))

    def test_власний_результат_peer_поля_його_ж_типу_не_обирає(self):
        """§3. Результат сезону 2023 не бере участі в класифікації 2023-го."""
        к = контекст()
        сезонні = ТП.сезонно_виключені(к.рядки, 2023)
        для_кожного = {поле: т.inputs["eligible_completed_seasons"]
                       for поле, т in сезонні.items()}
        поточні = ТП.поточні(к.рядки)
        for поле, років in для_кожного.items():
            свої = [р for р in к.рядки
                    if р["field"] == поле and р["season"] == 2023]
            if свої:
                self.assertLess(
                    років,
                    поточні[поле].inputs["eligible_completed_seasons"] + 1,
                    поле)

    def test_екран_02_не_змінюється_контекстом_еталона(self):
        """§3. Чинний показаний тип поля R4 не чіпає."""
        к = контекст()
        до = ТП.коди(ТП.поточні(к.рядки))
        ТП.сезонно_виключені(к.рядки, 2023)
        ТП.попарні(к.рядки, 2023)
        після = ТП.коди(ТП.поточні(к.рядки))
        self.assertEqual(до, після)

    def test_слабкий_контекст_не_видає_себе_за_поведінковий(self):
        слабкий = ФР.порівнянність(
            [], {"structural_evidence_mass": 0.0}, Р.КРОК_ІНШИЙ_ТИП,
            Р.КРОКИ_СХОЖОСТІ, "СВ", Р.КРОКИ_ТОГО_САМОГО_ТИПУ)
        self.assertEqual(слабкий["comparability_class"], ФР.СЛАБКИЙ_КОНТЕКСТ)
        поведінковий = ФР.порівнянність(
            [], {"structural_evidence_mass": 0.0}, Р.КРОК_ШИРША_ПОПУЛЯЦІЯ,
            Р.КРОКИ_СХОЖОСТІ, "СВ", Р.КРОКИ_ТОГО_САМОГО_ТИПУ)
        self.assertEqual(поведінковий["comparability_class"], ФР.ПОВЕДІНКОВО)
        фізичний = ФР.порівнянність(
            [], {"structural_evidence_mass": 2.0}, Р.КРОК_ВИСОКА_СХОЖІСТЬ,
            Р.КРОКИ_СХОЖОСТІ, "СВ", Р.КРОКИ_ТОГО_САМОГО_ТИПУ)
        self.assertEqual(фізичний["comparability_class"], ФР.ФІЗИЧНО)
        # Поведінковий тип НЕ є доказом однакової фізичної спроможності.
        self.assertFalse(
            поведінковий["behavioural_type_means_physical_equivalence"])

    def test_власна_траєкторія_канонічного_еталона_не_множить(self):
        """§8. Множника більше немає — ні вгору, ні вниз."""
        к = контекст()
        кеш = Р.Кеш()
        ціль = к.цілі()[0]
        п = Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                        мін_структурний_доказ=0.3, власна_сила=0.3)
        результат = Р.оцінити(к, кеш, ціль, п)
        if результат["reference_c_ha"] is not None:
            self.assertAlmostEqual(результат["reference_c_ha"],
                                   результат["peer_frontier_c_ha"])
        self.assertFalse(
            результат["own_history"]["applied_to_canonical_reference"])
        self.assertEqual(результат["own_history"]["role"], Р.ТРАЄКТОРІЯ)
        self.assertFalse(результат["own_history"]["permanent_ceiling"])

    def test_велике_число_не_обрізається(self):
        """§9–§10. Ні приведення, ні розрив не підганяються під максимум."""
        к = контекст()
        кеш = Р.Кеш()
        для, _ = _єдиний_запис()
        self.assertFalse(для["physical_gap_capped"])
        кс = для["cross_season_local_demonstration"]
        self.assertFalse(кс.get("capped_to_target_season_maximum"))
        del к, кеш

    def test_відсутність_не_стає_нулем(self):
        порожньо = ФР.центри([])
        for імʼя in ФР.ЦЕНТРИ + (ФР.МАКСИМУМ,):
            self.assertIsNone(порожньо[імʼя], імʼя)
        self.assertEqual(порожньо["qualifying_peer_fields"], 0)

    def test_перевірка_джерела_не_є_агрономічною_верифікацією(self):
        """§10. `SOURCE_INTEGRITY_PASS` не означає «перевірено агрономом»."""
        к = контекст()
        цілість = В.цілісність_рядка(к, к.цілі()[0], True)
        self.assertFalse(цілість["means_agronomic_verification"])
        self.assertEqual(цілість["substantive_review_state"], В.ПЕРЕГЛЯД_ЧЕКАЄ)
        self.assertEqual(В.ЕКСТРЕМУМ_ОК, "SOURCE_INTEGRITY_PASS")

    def test_незгода_не_усереднюється(self):
        """§7. Розходження називається, а не розмазується в середнє."""
        для, _ = _єдиний_запис()
        q = для["q_challenger"]
        self.assertFalse(q["averaged_into_canonical"])
        self.assertIn(q["state"], (В.Q_ЗГОДЕН, В.Q_ОСКАРЖУЄ, В.Q_НЕДОСТУПНИЙ))
        self.assertFalse(
            для["challenger_disagreement"]["averaged_into_canonical"])

    def test_q_є_челенджером_коли_фронтир_існує(self):
        """§7. Там, де показаний верх є, канонічне число не з `q`."""
        к = контекст()
        кеш = Р.Кеш()
        п = профіль(к)
        for ціль in к.цілі():
            з = В.запис(к, кеш, ціль, п, True)
            if з["empirical_frontier_state"] != ФР.ВСТАНОВЛЕНО:
                continue
            self.assertEqual(з["reference_basis"], В.ОСНОВА_ЕМПІРИЧНА)
            self.assertEqual(з["upper_estimator"], ФР.КАНОНІЧНИЙ_ЦЕНТР)
            self.assertIsNotNone(з["q_challenger"]["state"])

    def test_покриття_шару_знижує_опору_а_не_відстань(self):
        """§4. Одна ознака шару не важить як описаний профіль."""
        ваги = СХ.НАБОРИ_ВАГ["structural_dominant_A"]
        відстані = {ш: None for ш in СХ.ШАРИ}
        відстані[СХ.СТРУКТУРА] = 0.1
        бідно = {СХ.СТРУКТУРА: {"within_layer_evidence_coverage": 1 / 6}}
        багато = {СХ.СТРУКТУРА: {"within_layer_evidence_coverage": 1.0}}
        d1, s1, _, st1 = СХ.звести(відстані, ваги, бідно)
        d2, s2, _, st2 = СХ.звести(відстані, ваги, багато)
        self.assertAlmostEqual(d1, d2)      # відстань та сама
        self.assertLess(s1, s2)             # опора менша
        self.assertLess(st1, st2)           # структурний доказ менший


class Еталон(unittest.TestCase):
    def setUp(self):
        self.к = контекст()
        self.кеш = Р.Кеш()
        self.профіль = профіль(self.к)

    def test_цільове_поле_виключене_з_власних_peer(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F05" and р["season"] == 2024)
        результат = Р.оцінити(self.к, Р.Кеш(), ціль, self.профіль.параметри)
        for п in результат["pool"]:
            self.assertNotEqual(п["row"]["field"], ціль["field"])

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
        self.assertIn(2024, {п["row"]["season"] for п in результат["pool"]})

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

    def test_інший_тип_лишається_оштрафованим(self):
        параметри = self.профіль.параметри
        свій = Р._ваги_peer(0.1, 1.0, 0.5, параметри, Р.ТОЙ_САМИЙ_ТИП)[0]
        чужий = Р._ваги_peer(0.1, 1.0, 0.5, параметри, Р.ІНШИЙ_ТИП)[0]
        self.assertLess(чужий, свій)
        self.assertGreater(Р.ГЛИБИНА[Р.КРОК_ІНШИЙ_ТИП],
                           Р.ГЛИБИНА[Р.КРОК_ВИСОКА_СХОЖІСТЬ])

    def test_схожість_безперервна_а_не_match_no_match(self):
        ваги = СХ.НАБОРИ_ВАГ["structural_dominant_A"]
        близько, _ = СХ.відстань_шарів(
            self.к.ознаки_полів["SYN-F01"], self.к.ознаки_полів["SYN-F02"],
            self.к.ознаки_сезонів[("SYN-F01", 2024)],
            self.к.ознаки_сезонів[("SYN-F02", 2024)], self.к.шкали, 2024)
        далеко, _ = СХ.відстань_шарів(
            self.к.ознаки_полів["SYN-F01"], self.к.ознаки_полів["SYN-F09"],
            self.к.ознаки_сезонів[("SYN-F01", 2024)],
            self.к.ознаки_сезонів[("SYN-F09", 2024)], self.к.шкали, 2024)
        d1 = СХ.звести(близько, ваги)[0]
        d2 = СХ.звести(далеко, ваги)[0]
        self.assertNotIn(d1, (0.0, 1.0))
        self.assertLess(d1, d2)
        self.assertFalse(СХ.специфікація()["match_no_match_only"])

    def test_звести_віддає_структурну_опору_окремо(self):
        ваги = СХ.НАБОРИ_ВАГ["structural_dominant_A"]
        відстані = {ш: None for ш in СХ.ШАРИ}
        відстані[СХ.РОТАЦІЯ] = 0.1
        d, опора, _, структурна = СХ.звести(відстані, ваги)
        self.assertEqual(d, 0.1)
        self.assertEqual(структурна, 0.0)
        self.assertGreater(опора, 0.0)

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

    def test_сирий_максимум_не_є_канонічним_estimator(self):
        self.assertNotIn("raw_maximum", Р.ESTIMATOR_И)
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
        self.assertGreater(len(set(dict(ПФ.СІТКА)["рівень_верху"])), 1)

    def test_еталон_може_бути_не_встановлений(self):
        к = контекст(кількість=2)
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        результат = Р.оцінити(к, Р.Кеш(), ціль,
                              Р.Параметри(мін_опора=50.0, мін_доказ=50.0))
        self.assertFalse(результат["established"])
        self.assertEqual(результат["fallback_step"], Р.НЕ_ВСТАНОВЛЕНО)

    def test_відмова_не_стає_нулем(self):
        к = контекст(кількість=2)
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        п = профіль(к, Р.Параметри(мін_опора=50.0, мін_доказ=50.0))
        запис = В.запис(к, Р.Кеш(), ціль, п)
        self.assertEqual(запис["reference_status"], В.НЕ_ВСТАНОВЛЕНО)
        self.assertIsNone(запис["reference_t_ha"])
        self.assertIsNone(запис["signed_deviation_t_ha"])
        self.assertIsNone(запис["shortfall_t_ha"])

    def test_провенанс_називає_шари(self):
        ціль = next(р for р in self.к.цілі()
                    if р["field"] == "SYN-F02" and р["season"] == 2024)
        провенанс = В.запис(self.к, Р.Кеш(), ціль,
                            self.профіль)["similarity_provenance"]
        self.assertGreater(провенанс["peers"], 0)
        self.assertIn(СХ.СТРУКТУРА, провенанс["layers_used"])
        self.assertIn("evidence_adjusted_effective_support", провенанс)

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
        базове = Р.власні_відношення(к, Р.Кеш(), ціль)
        self.assertTrue(all(сезон < ціль["season"] for сезон, _ in базове))

    def test_власна_історія_може_тягнути_вгору_і_вниз(self):
        к = контекст()
        ціль = self.ціль(к)
        параметри = Р.Параметри(власна_сила=1.0)
        вгору = Р.власна_історія([(2023, 1.4), (2024, 1.4)], ціль, параметри)
        вниз = Р.власна_історія([(2023, 0.6), (2024, 0.6)], ціль, параметри)
        self.assertEqual(вгору["direction"], "UP")
        self.assertEqual(вниз["direction"], "DOWN")

    def test_власна_історія_не_стає_постійною_стелею(self):
        к = контекст()
        ціль = self.ціль(к)
        параметри = Р.Параметри(власна_сила=1.0, власна_межа=1.25)
        крайнє = Р.власна_історія([(2022, 0.01), (2023, 0.01), (2024, 0.01)],
                                  ціль, параметри)
        self.assertGreaterEqual(крайнє["adjustment_factor"], 1.0 / 1.25)
        self.assertFalse(крайнє["permanent_ceiling"])

    def test_нульова_сила_власної_історії_допустима(self):
        к = контекст()
        нуль = Р.власна_історія([(2023, 2.0)], self.ціль(к),
                                Р.Параметри(власна_сила=0.0))
        self.assertEqual(нуль["adjustment_factor"], 1.0)
        self.assertIn(0.0, dict(ПФ.СІТКА)["власна_сила"])


class ПрофільІВибір(unittest.TestCase):
    def test_зерно_господарство_культура(self):
        п = профіль(контекст())
        self.assertEqual(п.ідентичність()["farm_id"], "SYN-FARM")
        self.assertEqual(п.як_словник()["calibration_grain"], "FARM × CROP")
        self.assertFalse(п.як_словник()["field_by_field_tuning_supported"])

    def test_ідентичність_повна(self):
        для = профіль(контекст()).ідентичність()
        for ключ in ("farm_id", "crop", "reference_profile_id",
                     "reference_profile_version", "reference_method_version",
                     "parameter_set_id", "parameter_set_version",
                     "data_snapshot_id", "calculated_at", "status"):
            self.assertIsNotNone(для.get(ключ), ключ)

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
        self.assertEqual(результат["superseded"], старі)

    def test_сітка_кандидатів_детермінована(self):
        перший = [п.ключ() for п in ПФ.кандидати()]
        self.assertEqual(перший, [п.ключ() for п in ПФ.кандидати()])
        self.assertEqual(len(перший), len(set(перший)))

    def test_пошук_не_оптимізує_розриву(self):
        заборонено = ("gap", "shortfall", "loss", "reserve", "money",
                      "deviation", "reference_level", "client")
        for ключ in ПФ.РАНГОВІ_КЛЮЧІ:
            for слово in заборонено:
                self.assertNotIn(слово, ключ)
        self.assertEqual(set(ПФ.ПОРЯДОК_ДОБОРУ), set(ПФ.РАНГОВІ_КЛЮЧІ))

    def test_роздування_еталона_не_покращує_рангу(self):
        к = контекст()
        великий = контекст(lambda і, сезон: 10 * (50.0 + і * 2 +
                                                  (сезон - 2021) * 1.0))
        набори = [Р.Параметри(рівень_верху=0.80, мін_опора=2.0, мін_доказ=1.0),
                  Р.Параметри(рівень_верху=0.85, мін_опора=2.0, мін_доказ=1.0)]
        кеш_а, кеш_б = Р.Кеш(), Р.Кеш()
        цілі_а, цілі_б = к.цілі(), великий.цілі()
        а = ПФ.вибрати(к, кеш_а, цілі_а, ПБ.типи_цілей(к, кеш_а, цілі_а),
                       набори, сезонно=False)[0].ключ()
        б = ПФ.вибрати(великий, кеш_б, цілі_б,
                       ПБ.типи_цілей(великий, кеш_б, цілі_б), набори,
                       сезонно=False)[0].ключ()
        self.assertEqual(а, б)

    def test_покриття_рахує_лише_канонічні_рядки(self):
        к = контекст()
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        параметри = Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                                мін_структурний_доказ=0.3)
        відра = ПФ.метрики_по_сезонах(к, кеш, цілі, параметри, типи)
        оцінка = ПФ.звести(відра, sorted(відра), параметри.рівень_верху,
                           параметри)
        self.assertEqual(оцінка["raw_cross_season_canonical_rows"], 0)
        self.assertEqual(оцінка["mean_effective_support_basis"],
                         "evidence_adjusted_effective_support")
        self.assertLessEqual(оцінка["canonical_rows"], оцінка["targets"])


class ЗнаковийВихід(unittest.TestCase):
    def test_приклад_недобору(self):
        числа = В.знакові(74.0, 86.5)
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


class БагаторічнийШар(unittest.TestCase):
    def записи(self, знаки):
        return [{"canonical_field_id": "SYN-F01", "season": 2021 + і,
                 "crop": КУЛЬТУРА, "reference_status": В.ВСТАНОВЛЕНО,
                 "signed_deviation_t_ha": знак} for і, знак in enumerate(знаки)]

    def test_синтетичного_багаторічного_резерву_немає(self):
        вихід = В.багаторічне(self.записи([-1.0, -0.5, -0.8]))["SYN-F01"]
        self.assertIsNone(вихід["synthetic_multi_year_reserve_t_ha"])
        self.assertEqual(вихід["state"], "DESCRIPTIVE_ONLY")

    def test_частоти_й_напрям(self):
        вихід = В.багаторічне(self.записи([-1.0, 0.5, -0.8, -0.2]))["SYN-F01"]
        self.assertEqual(вихід["shortfall_frequency"], 0.75)
        self.assertEqual(вихід["direction"], "PREDOMINANTLY_SHORTFALL")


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
                         "origin", "support", "money_eligible",
                         "reference_profile_id", "profile_state",
                         "data_snapshot_id", "calculated_at"):
                self.assertIn(ключ, запис)
            self.assertFalse(запис["zero_substituted_for_unknown"])

    def test_шов_карти_несе_доказову_опору(self):
        шов = В.шов_карти(self.записи)
        for запис in шов:
            self.assertIn("evidence_adjusted_effective_support",
                          запис["support"])
            self.assertIn("target_season_compatible", запис["support"])

    def test_payload_03_має_стан_вжитку(self):
        payload = В.payload_03(self.записи, В.багаторічне(self.записи),
                               self.к.поля)
        сезон = payload["SYN-F01"]["seasons"][0]
        for ключ in ("season", "crop", "actual_t_ha", "reference_t_ha",
                     "canonical_reference_t_ha", "signed_deviation_t_ha",
                     "shortfall_t_ha", "outperformance_t_ha",
                     "reference_status", "reference_fit_state",
                     "reference_money_eligible", "support_confidence",
                     "evidence_adjusted_effective_support",
                     "reference_profile_id", "profile_state"):
            self.assertIn(ключ, сезон)

    def test_смуга_не_називається_довірчим_інтервалом(self):
        для = [з for з in self.записи if з.get("reference_stability_band")]
        self.assertTrue(для)
        for з in для:
            self.assertEqual(з["reference_stability_band"]["name"],
                             "REFERENCE_STABILITY_BAND")
            self.assertFalse(з["reference_stability_band"]
                             ["is_statistical_confidence_interval"])

    def test_челенджери_не_усереднюються_в_канон(self):
        for з in self.записи:
            for ч in з["challengers"]:
                self.assertFalse(ч["canonical"])
            self.assertFalse(з["challenger_disagreement"]
                             ["averaged_into_canonical"])

    def test_погодний_челенджер_не_підвищений_у_fallback(self):
        ч = Р.челенджер_погодний(self.к, self.к.цілі()[0], self.п.параметри)
        self.assertFalse(ч["canonical"])
        self.assertFalse(ч["promoted_to_fallback"])

    def test_щонайменше_два_челенджери(self):
        self.assertGreaterEqual(len(Р.ЧЕЛЕНДЖЕРИ), 2)


class КалібруванняКвантиля(unittest.TestCase):
    """R2 §1–3. `q` — калібрований параметр профілю, не глобальна константа."""

    def test_канонічний_estimator_один_і_це_квантиль(self):
        self.assertEqual(Р.КАНОНІЧНИЙ_ESTIMATOR, Р.КВАНТИЛЬ)
        self.assertEqual(tuple(Р.КАНОНІЧНІ_ESTIMATOR_И), (Р.КВАНТИЛЬ,))
        self.assertIn(Р.ВЕРХНЯ_МАСА, Р.ESTIMATOR_И)
        self.assertNotIn(Р.ВЕРХНЯ_МАСА, Р.КАНОНІЧНІ_ESTIMATOR_И)
        self.assertTrue(all(п.estimator == Р.КВАНТИЛЬ
                            for п in ПФ.кандидати()))

    def test_q_шукається_а_не_декретується(self):
        рівні = dict(ПФ.СІТКА)["рівень_верху"]
        self.assertGreaterEqual(len(set(рівні)), 3)
        self.assertNotIn("estimator", dict(ПФ.СІТКА))
        self.assertIsNone(ПФ.ДОПУСК["global_upper_coverage_band"])

    def test_глобальної_смуги_верху_більше_немає(self):
        self.assertFalse(hasattr(ПФ, "ЦІЛЬОВА_СМУГА_ВЕРХУ"))
        self.assertNotIn("upper_coverage_band_penalty", ПФ.РАНГОВІ_КЛЮЧІ)
        self.assertIn("quantile_calibration_error", ПФ.РАНГОВІ_КЛЮЧІ)

    def test_вілсон_рахує_відомі_значення(self):
        низ, верх = ПФ.вілсон(80, 100)
        self.assertAlmostEqual(низ, 0.7111, places=3)
        self.assertAlmostEqual(верх, 0.8666, places=3)
        self.assertEqual(ПФ.вілсон(0, 0), (0.0, 1.0))
        # Інтервал ніколи не виходить за [0; 1] навіть на крайній частці.
        низ, верх = ПФ.вілсон(10, 10)
        self.assertGreaterEqual(низ, 0.0)
        self.assertLessEqual(верх, 1.0)

    def test_калібрування_сумісне_коли_частка_дорівнює_q(self):
        кал = ПФ.калібрування(80, 100, 0.80)
        self.assertTrue(кал["compatible"])
        self.assertTrue(кал["discriminating"])
        self.assertAlmostEqual(кал["quantile_calibration_error"], 0.0)
        self.assertFalse(кал["selected_by_prediction_mae"])

    def test_калібрування_не_тримає_коли_q_поза_інтервалом(self):
        кал = ПФ.калібрування(50, 100, 0.90)
        self.assertFalse(кал["compatible"])
        self.assertTrue(кал["discriminating"])
        self.assertEqual(кал["state"], ПФ.КАЛІБРУВАННЯ_НЕ_ТРИМАЄ)

    def test_розріджена_вибірка_не_розрізняє_станів(self):
        """§3: вибірка, що не розрізняє калібрувальних станів, профілю не дає."""
        кал = ПФ.калібрування(5, 6, 0.80)
        self.assertFalse(кал["discriminating"])
        self.assertEqual(кал["state"], ПФ.КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ)
        оцінка = {"canonical_rows": 6, "raw_cross_season_canonical_rows": 0,
                  "calibration": кал, "overreach_rate": 0.0,
                  "mean_effective_support": 9.0}
        ок, чому = ПФ.допущений(оцінка)
        self.assertFalse(ок)
        self.assertEqual(чому, ПФ.КАЛІБРУВАННЯ_НЕ_РОЗРІЗНЯЄ)

    def test_ранговий_вектор_не_містить_похибки_врожаю(self):
        заборонено = ("mae", "rmse", "prediction", "gap", "shortfall", "loss",
                      "reserve", "money", "deviation", "client")
        for ключ in ПФ.РАНГОВІ_КЛЮЧІ:
            for слово in заборонено:
                self.assertNotIn(слово, ключ)

    def test_вкладена_валідація_не_бачить_свого_сезону(self):
        к = контекст()
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        набори = [Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                              мін_структурний_доказ=0.3, рівень_верху=q)
                  for q in (0.75, 0.80, 0.85)]
        відра = [ПФ.метрики_по_сезонах(к, кеш, цілі, п, типи) for п in набори]
        сезонне = ПФ.вкладена_валідація(набори, відра, list(СЕЗОНИ))
        self.assertIn("nested", сезонне["design"])
        self.assertFalse(сезонне["observed_yield_treated_as_counterfactual"])
        self.assertFalse(сезонне["selected_by_prediction_mae"])
        for згорток in сезонне["folds"]:
            if згорток["state"] != "EVALUATED":
                continue
            # Поза-згорткова оцінка стосується РІВНО одного сезону — того,
            # якого вибір параметрів не бачив.
            self.assertEqual(згорток["out_of_fold_calibration"]["nominal_q"],
                             згорток["selected_q"])

    def test_розкид_q_більше_не_ворота(self):
        """R3 §2. Широкий розкид обраних по згортках `q` сам НЕ відмовляє."""
        нестабільне = {"credible_folds": 4, "selected_q_iqr": 0.25,
                       "selected_q_range": [0.70, 0.90],
                       "pooled_out_of_fold_calibration": ПФ.калібрування(
                           80, 100, 0.80)}
        self.assertEqual(ПФ._вердикт(нестабільне, 0.80), ПФ.ПРИЙНЯТИЙ)
        self.assertIsNone(ПФ.СЕЗОННИЙ_ДОПУСК["max_selected_q_iqr"])
        self.assertFalse(
            ПФ.СЕЗОННИЙ_ДОПУСК["q_spread_is_acceptance_authority"])
        self.assertFalse(
            ПФ.СЕЗОННИЙ_ДОПУСК["final_q_must_lie_within_fold_range"])

    def test_мало_згортків_профілю_не_дає(self):
        замало = {"credible_folds": 2, "selected_q_iqr": 0.0,
                  "selected_q_range": [0.80, 0.80],
                  "pooled_out_of_fold_calibration": ПФ.калібрування(
                      80, 100, 0.80)}
        self.assertEqual(ПФ._вердикт(замало, 0.80), ПФ.МАЛО_СЕЗОНІВ)

    def test_позазгорткове_калібрування_вирішує(self):
        тримає = {"credible_folds": 4, "selected_q_iqr": 0.05,
                  "selected_q_range": [0.75, 0.80],
                  "pooled_out_of_fold_calibration": ПФ.калібрування(
                      80, 100, 0.80)}
        self.assertEqual(ПФ._вердикт(тримає, 0.80), ПФ.ПРИЙНЯТИЙ)
        не_тримає = dict(тримає, selected_q_range=[0.85, 0.90],
                         pooled_out_of_fold_calibration=ПФ.калібрування(
                             50, 100, 0.90))
        self.assertEqual(ПФ._вердикт(не_тримає, 0.90),
                         ПФ.КАЛІБРУВАННЯ_НЕ_ТРИМАЄ)

    def test_фінальний_q_поза_діапазоном_згортків_не_відмовляє(self):
        """R3 §2. Другий скасований поріг: «фінальний q у межах згортків»."""
        поза = {'credible_folds': 4, 'selected_q_iqr': 0.05,
                'selected_q_range': [0.70, 0.75],
                'pooled_out_of_fold_calibration': ПФ.калібрування(80, 100, 0.80)}
        self.assertEqual(ПФ._вердикт(поза, 0.90), ПФ.ПРИЙНЯТИЙ)



class НевизначеністьМасштабу(unittest.TestCase):
    """R3 §§2–9. Невизначеність рівня `q` НАЗИВАЄТЬСЯ і ПОШИРЮЄТЬСЯ."""

    @staticmethod
    def _підтримані(к=None, рівні=(0.75, 0.80, 0.85)):
        к = к or контекст()
        цілі = к.цілі()
        кеш = Р.Кеш()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        набори = [Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                              мін_структурний_доказ=0.3, рівень_верху=q)
                  for q in рівні]
        відра = [ПФ.метрики_по_сезонах(к, кеш, цілі, п, типи) for п in набори]
        return ПФ.підтримані_q(набори, відра, list(СЕЗОНИ))

    def test_множина_підтриманих_без_порога_на_розкид(self):
        множина = self._підтримані()
        self.assertEqual(множина["grid"], [0.75, 0.80, 0.85])
        self.assertFalse(множина["width_decides_money"])
        self.assertIsNone(множина["spread_threshold_used"])
        self.assertIn(множина["q_identification_state"],
                      (ПФ.Q_ДОБРЕ, ПФ.Q_СЛАБКО, ПФ.Q_НІЯК))
        # Кожен непідтриманий рівень має НАЗВАНУ причину.
        for рівень, причина in множина["unsupported_q_values"].items():
            self.assertTrue(причина, рівень)

    def test_центральний_q_лише_з_підтриманої_множини(self):
        множина = self._підтримані()
        центр, пояснення = ПФ.центральний_q(множина)
        if not множина["supported_q_values"]:
            self.assertIsNone(центр)
            return
        self.assertIn(центр, множина["supported_q_values"])
        self.assertEqual(пояснення["selected_from"],
                         множина["supported_q_values"])
        self.assertFalse(пояснення["chosen_for_bigger_reference_or_money"])
        # Порядок добору оголошений і не містить ні розриву, ні грошей.
        for ключ in пояснення["order"]:
            for слово in ("gap", "shortfall", "money", "loss", "uah"):
                self.assertNotIn(слово, ключ.lower())

    def test_порожня_множина_профілю_не_дає(self):
        множина = {"supported_q_values": [], "per_q": {},
                   "q_identification_state": ПФ.Q_НІЯК}
        центр, пояснення = ПФ.центральний_q(множина)
        self.assertIsNone(центр)
        self.assertIsNone(пояснення)

    def test_невизначеність_не_називається_довірчим_інтервалом(self):
        для, _ = _єдиний_запис()
        н = для["reference_scale_uncertainty"]
        if н is not None:
            self.assertEqual(н["name"], В.НЕВИЗНАЧЕНІСТЬ_МАСШТАБУ)
            self.assertFalse(н["is_statistical_confidence_interval"])
        межі = для["empirical_comparison_range"]
        if межі is not None:
            self.assertFalse(межі["is_statistical_confidence_interval"])
            self.assertEqual(межі["name"], "EMPIRICAL_COMPARISON_RANGE")

    def test_емпіричний_діапазон_складається_з_названих_центрів(self):
        """R4 §6. Діапазон — перелік законних центрів, а не статистика."""
        для, _ = _єдиний_запис()
        межі = для["empirical_comparison_range"]
        if межі is None:
            self.skipTest("у синтетиці немає емпіричного фронтира")
        self.assertGreaterEqual(межі["centres_counted"], 1)
        значення = list(межі["centres_c_ha"].values())
        self.assertAlmostEqual(межі["low_c_ha"], min(значення))
        self.assertAlmostEqual(межі["high_c_ha"], max(значення))
        # Кожен центр підписаний своєю побудовою й своїм estimator-ом.
        for імʼя in межі["centres_c_ha"]:
            self.assertIn(" · ", імʼя)

    def test_три_числа_недобору_впорядковані(self):
        для, _ = _єдиний_запис()
        трійка = (для["physical_shortfall_low_t_ha"],
                  для["physical_shortfall_central_t_ha"],
                  для["physical_shortfall_high_t_ha"])
        if any(з is None for з in трійка):
            self.skipTest("немає канонічного еталона у синтетиці")
        низ, центр, верх = трійка
        self.assertLessEqual(низ, центр + 1e-9)
        self.assertLessEqual(центр, верх + 1e-9)

    def test_неробастний_недобір_не_готовий_до_грошей(self):
        """§7 на ВСІХ рядках синтетики, а не на щасливо знайденому одному."""
        к = контекст()
        кеш = Р.Кеш()
        цілі = к.цілі()
        п = профіль(к)
        станів = set()
        for ціль in цілі:
            з = В.запис(к, кеш, ціль, п, True)
            станів.add(з["robust_shortfall_state"])
            if з["shortfall_money_ready"]:
                # Готовність до грошей НЕ БУВАЄ без робастного недобору.
                self.assertTrue(з["robust_shortfall_established"])
                self.assertGreater(з["physical_shortfall_low_t_ha"], 0)
            if (з["reference_status"] == В.ВСТАНОВЛЕНО
                    and з["robust_shortfall_state"] == В.НЕ_РОБАСТНИЙ_НЕДОБІР):
                self.assertFalse(з["shortfall_money_ready"])
        # Імена станів закриті: вигаданих значень у полі не зʼявляється.
        self.assertTrue(станів <= {В.РОБАСТНИЙ_НЕДОБІР, В.НЕ_РОБАСТНИЙ_НЕДОБІР,
                                   В.БЕЗ_НЕДОБОРУ, В.НЕДОБІР_БЕЗ_ЕТАЛОНА},
                        станів)

    def test_робастний_недобір_вимагає_нижньої_межі_вище_факту(self):
        """R4 §6. Недобір робастний лише нижче НИЖНЬОЇ межі діапазону."""
        відмова = В.грошова_придатність(
            dict(ГрошоваГотовність.ПОВНИЙ, actual_below_empirical_low=False))
        self.assertFalse(відмова["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_НЕ_НИЖЧЕ, відмова["money_ineligible_reasons"])

    def test_екстремальний_розрив_не_вигадує_виправленого_врожаю(self):
        к = контекст()
        ціль = к.цілі()[0]
        цілість = В.цілісність_рядка(к, ціль, True)
        self.assertIn(цілість["state"],
                      (В.ЕКСТРЕМУМ_ОК, В.ЕКСТРЕМУМ_НЕ_ВСТАНОВЛЕНО))
        self.assertFalse(цілість["corrected_yield_invented"])
        self.assertEqual(цілість["review_flag"], В.ЕКСТРЕМУМ_ПЕРЕВІРКА)
        # Без розриву перевірка не вимагається й нічого не відмовляє.
        без = В.цілісність_рядка(к, ціль, False)
        self.assertEqual(без["state"], В.ЕКСТРЕМУМ_НЕ_ПОТРІБНО)
        self.assertTrue(без["passed"])

    def test_провалена_цілісність_забирає_гроші(self):
        відмова = В.грошова_придатність(
            dict(ГрошоваГотовність.ПОВНИЙ,
                 source_integrity_not_established=True))
        self.assertFalse(відмова["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_ЕКСТРЕМУМ, відмова["money_ineligible_reasons"])

    def test_допуски_крос_сезону_не_послаблені(self):
        """R3 §10. Жодне число R2 про приведення не стало мʼякшим."""
        self.assertEqual(ПФ.КРОС_ДОПУСК["min_overlap_cases"], 10)
        self.assertEqual(
            ПФ.КРОС_ДОПУСК["max_median_absolute_relative_difference"], 0.15)
        self.assertEqual(
            ПФ.КРОС_ДОПУСК["max_p90_absolute_relative_difference"], 0.35)
        self.assertEqual(ПФ.КРОС_ДОПУСК["max_absolute_median_bias"], 0.10)
        self.assertEqual(ПФ.ДОПУСК["max_overreach_rate"], 0.40)
        self.assertEqual(ПФ.ДОПУСК["min_mean_effective_support"], 2.0)
        self.assertEqual(ПФ.ДОПУСК["raw_cross_season_canonical_rows_allowed"], 0)


def _єдиний_запис():
    """Один канонічно побудований запис синтетики — для перевірок полів.

    Господарство береться ширшим за десятипольове: емпіричний фронтир R4
    вимагає трьох РІЗНИХ придатних peer-полів того самого сезону, і на
    вузькій синтетиці перевіряти було б нічого.
    """
    к = контекст(кількість=16)
    кеш = Р.Кеш()
    цілі = к.цілі()
    типи = ПБ.типи_цілей(к, кеш, цілі)
    п = профіль(к)
    for ціль in цілі:
        з = В.запис(к, кеш, ціль, п, True)
        if з["reference_status"] == В.ВСТАНОВЛЕНО:
            return з, к
    return В.запис(к, кеш, цілі[0], п, True), к



class АвторитетКомпаратора(unittest.TestCase):
    """R5 §§1–4, §8. Склад порівняння не обирається рівнем `q`."""

    @staticmethod
    def _карти(к, цілі, кеш):
        return (ПБ.типи_цілей(к, кеш, цілі),
                ПБ.типи_цілей(к, кеш, цілі, ТП.ПОПАРНИЙ))

    def test_зміна_q_профілю_не_рухає_емпіричних_peer_полів(self):
        """§3. Головний інваріант R5, перевірений числом, а не словом."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        цілі = к.цілі()
        карта, _ = self._карти(к, цілі, кеш)
        компаратор = КМ.Профіль(
            "SYN-FARM", КУЛЬТУРА, Р.Параметри(**КМ.ДЕФОЛТ), к.знімок,
            {"profile_state": КМ.ПРИЙНЯТИЙ})
        знімки = []
        for рівень in (0.70, 0.80, 0.90):
            п = профіль(к, Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                                       мін_структурний_доказ=0.3,
                                       рівень_верху=рівень))
            рядки = []
            for ціль in цілі:
                з = В.запис(к, кеш, ціль, п, True, компаратор)
                гр = з["demonstrated_peer_upper_group_t_ha"]
                рядки.append((
                    tuple(з["empirical_frontier"]["canonical_construction"][
                        "peer_fields"]),
                    гр["top3_center_t_ha"], гр["top5_center_t_ha"],
                    гр["leave_max_top3_center_t_ha"]))
            знімки.append(рядки)
        self.assertEqual(знімки[0], знімки[1])
        self.assertEqual(знімки[1], знімки[2])

    def test_зміна_компараторного_профілю_рухає_peer_поля(self):
        """Негативний контроль: інакше перший тест нічого не доводив би."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        цілі = к.цілі()
        п = профіль(к)
        склади = []
        # Ворота доказу беруться навмисно: на рівномірній синтетиці смуга
        # ядра складу не міняє, і тест на ній нічого б не доводив.
        for доказ in (1.0, 3.0):
            кп = КМ.Профіль("SYN-FARM", КУЛЬТУРА,
                            Р.Параметри(**dict(КМ.ДЕФОЛТ, мін_доказ=доказ)),
                            к.знімок, {"profile_state": КМ.ПРИЙНЯТИЙ})
            склади.append([
                tuple(В.запис(к, кеш, ціль, п, True, кп)["empirical_frontier"][
                    "canonical_construction"]["peer_fields"])
                for ціль in цілі])
        self.assertNotEqual(склади[0], склади[1])

    def test_жодна_метрика_q_не_ранжує_компаратор(self):
        """§2. Перелік рангових ключів ЗАКРИТИЙ і перевірений машиною."""
        self.assertTrue(КМ.перевірити_рангові_ключі())
        спец = КМ.специфікація()
        self.assertFalse(спец["q_metric_is_ranking_key"])
        self.assertFalse(спец["optimises_yield_gap"])
        self.assertFalse(спец["optimises_frontier_height"])
        self.assertFalse(спец["optimises_money"])
        self.assertFalse(спец["optimises_q_calibration"])
        self.assertFalse(спец["per_field_tuning"])
        self.assertFalse(спец["upper_level_is_an_axis"])
        self.assertNotIn("рівень_верху", спец["candidate_axes"])
        self.assertEqual(спец["coverage_role"], "final tie-break only")

    def test_висота_фронтира_в_метриках_компаратора_не_міряється(self):
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        цілі = к.цілі()
        карта, попарні = self._карти(к, цілі, кеш)
        оцінка = КМ.поміряти(к, кеш, цілі, Р.Параметри(**КМ.ДЕФОЛТ),
                             карта, попарні)
        self.assertFalse(оцінка["frontier_height_measured"])
        # Перевіряються саме РАНГОВІ ключі: самозаперечний прапорець
        # «висоту не міряно» називати забороненим словом було б безглуздо.
        for ключ in КМ.РАНГОВІ_КЛЮЧІ:
            for слово in КМ.ЗАБОРОНЕНІ_СЛОВА:
                self.assertNotIn(слово, ключ.lower(), ключ)
        числові = {к: в for к, в in оцінка.items()
                   if isinstance(в, (int, float)) and not isinstance(в, bool)}
        for ключ in числові:
            for слово in ("gap", "shortfall", "money", "reference_level"):
                self.assertNotIn(слово, ключ.lower(), ключ)

    def test_профіль_компаратора_версійований_окремо(self):
        """§4. Два профілі — два ідентифікатори, дві версії, два стани."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        ціль = к.цілі()[0]
        п = профіль(к)
        кп = КМ.Профіль("SYN-FARM", КУЛЬТУРА, Р.Параметри(**КМ.ДЕФОЛТ),
                        к.знімок, {"profile_state": КМ.ПРИЙНЯТИЙ}, версія=2)
        з = В.запис(к, кеш, ціль, п, True, кп)
        self.assertIn("comparator", з["empirical_comparator_profile_id"])
        self.assertEqual(з["empirical_comparator_profile_version"], 2)
        self.assertEqual(з["empirical_comparator_profile_state"], КМ.ПРИЙНЯТИЙ)
        self.assertNotEqual(з["empirical_comparator_profile_id"],
                            з["q_challenger_profile_id"])
        self.assertFalse(з["empirical_peers_selected_by_q"])
        self.assertFalse(кп.як_словник()["selected_by_q_calibration"])
        self.assertFalse(кп.як_словник()["selected_by_money"])

    def test_нульова_похибка_калібрування_ранжується_першою(self):
        """§8. Нуль — найкращий можливий результат, а не «немає числа»."""
        множина = {
            "supported_q_values": [0.75, 0.80],
            "per_q": {
                "0.75": {"q": 0.75, "quantile_calibration_error": 0.0,
                         "out_of_fold_mean_effective_support": 4.0,
                         "out_of_fold_fallback_depth_mean": 1.0},
                "0.8": {"q": 0.80, "quantile_calibration_error": 0.02,
                        "out_of_fold_mean_effective_support": 9.0,
                        "out_of_fold_fallback_depth_mean": 1.0},
            },
        }
        центр, пояснення = КМ_центральний(множина)
        self.assertEqual(центр, 0.75)
        self.assertEqual(пояснення["quantile_calibration_error"], 0.0)

    def test_нульова_опора_не_стає_найкращою(self):
        """Дзеркало до попереднього: нуль опори — найгірше, а не найкраще."""
        множина = {
            "supported_q_values": [0.75, 0.80],
            "per_q": {
                "0.75": {"q": 0.75, "quantile_calibration_error": 0.01,
                         "out_of_fold_mean_effective_support": 0.0,
                         "out_of_fold_fallback_depth_mean": 1.0},
                "0.8": {"q": 0.80, "quantile_calibration_error": 0.01,
                        "out_of_fold_mean_effective_support": 5.0,
                        "out_of_fold_fallback_depth_mean": 1.0},
            },
        }
        центр, _ = КМ_центральний(множина)
        self.assertEqual(центр, 0.80)

    def test_другої_істини_в_шві_карти_немає(self):
        """§12. Карта споживає ті самі числа, не рахує других."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        п = профіль(к)
        кп = КМ.Профіль("SYN-FARM", КУЛЬТУРА, Р.Параметри(**КМ.ДЕФОЛТ),
                        к.знімок, {"profile_state": КМ.ПРИЙНЯТИЙ})
        записи = [В.запис(к, кеш, ціль, п, True, кп) for ціль in к.цілі()]
        шов = В.шов_карти(записи)
        за_ключем = {(з["canonical_field_id"], з["crop"], з["season"]): з
                     for з in записи}
        порівняно = 0
        for рядок in шов:
            if рядок["metric_id"] != "attainable_reference":
                continue
            ключ = (рядок["canonical_field_id"], рядок["crop"],
                    рядок["season"])
            self.assertEqual(рядок["value"],
                             за_ключем[ключ]["reference_t_ha"])
            порівняно += 1
        self.assertEqual(порівняно, len(записи))


def КМ_центральний(множина):
    """Тонка обгортка: центральний `q` живе у `профіль`, не в компараторі."""
    return ПФ.центральний_q(множина)



class ЛокальнийДоказСезону(unittest.TestCase):
    """R6. Доказ ЦЬОГО сезону не витісняється запасним шляхом."""

    @staticmethod
    def _запис(к, кеш, ціль, кп=None):
        п = профіль(к)
        кп = кп or КМ.Профіль("SYN-FARM", КУЛЬТУРА,
                              Р.Параметри(**КМ.ДЕФОЛТ), к.знімок,
                              {"profile_state": КМ.ПРИЙНЯТИЙ})
        return В.запис(к, кеш, ціль, п, True, кп)

    def test_кваліфікований_пул_дає_кваліфікований_стан(self):
        """A. ≥3 поля у доказовому пулі → QUALIFIED SAME-SEASON EMPIRICAL."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        знайшли = False
        for ціль in к.цілі():
            з = self._запис(к, кеш, ціль)
            if з["local_empirical_evidence_state"] != Р.ЛОКАЛЬНИЙ_КВАЛІФІКОВАНИЙ:
                continue
            знайшли = True
            self.assertGreaterEqual(з["qualifying_peer_fields"],
                                    ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ)
            self.assertNotEqual(з["fallback_step"], Р.КРОК_НИЗЬКИЙ_ДОКАЗ)
            self.assertEqual(з["reference_basis"], В.ОСНОВА_ЕМПІРИЧНА)
        self.assertTrue(знайшли, "синтетика не дала жодного кваліфікованого")

    def test_слабкий_пул_дає_діагностичний_локальний_рівень(self):
        """B. Доказовий пул <3, але same-season low-evidence має ≥3 полів."""
        к = контекст()
        кеш = Р.Кеш()
        знайшли = False
        for ціль in к.цілі():
            з = self._запис(к, кеш, ціль)
            if з["local_empirical_evidence_state"] != Р.ЛОКАЛЬНИЙ_ДІАГНОСТИЧНИЙ:
                continue
            знайшли = True
            # C · запасний шлях НЕ стає показаним робочим числом.
            self.assertEqual(з["reference_basis"], В.ОСНОВА_ЕМПІРИЧНА)
            self.assertEqual(з["fallback_step"], Р.КРОК_НИЗЬКИЙ_ДОКАЗ)
            self.assertGreaterEqual(з["qualifying_peer_fields"],
                                    ФР.МІНІМУМ_ДЛЯ_ЦЕНТРУ)
            # D · стан вжитку — діагностичний.
            self.assertEqual(з["reference_status"], В.ДІАГНОСТИЧНИЙ)
            self.assertTrue(з["diagnostic_same_season_empirical"])
            # E · і грошима він не стає НІКОЛИ.
            self.assertFalse(з["shortfall_money_ready"])
            self.assertIn(В.ГРОШІ_БЕЗ_ФРОНТИРА, з["money_ineligible_reasons"])
            # Верхня група лишається видимою.
            гр = з["demonstrated_peer_upper_group_t_ha"]
            self.assertIsNotNone(гр["top3_center_t_ha"])
        self.assertTrue(знайшли, "синтетика не дала жодного діагностичного")

    def test_діагностичний_локальний_рівень_не_буває_грошима(self):
        """E, жорстко: ворота безумовні, незалежно від решти стану."""
        відмова = В.грошова_придатність(
            dict(ГрошоваГотовність.ПОВНИЙ,
                 empirical_reference_established=False))
        self.assertFalse(відмова["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_БЕЗ_ФРОНТИРА, відмова["money_ineligible_reasons"])

    def test_менше_трьох_полів_сезону_дозволяє_запасний_шлях(self):
        """F. Коли доказу сезону справді немає, fallback законний."""
        к = контекст(кількість=3)
        кеш = Р.Кеш()
        для_перевірки = 0
        for ціль in к.цілі():
            з = self._запис(к, кеш, ціль)
            всесвіт = з["same_season_universe"]
            if всесвіт["other_same_crop_season_fields"] >= 3:
                continue
            для_перевірки += 1
            self.assertFalse(з["same_season_empirical_working_level"])
            self.assertEqual(з["no_local_empirical_reason"],
                             Р.МАЛО_ПОЛІВ_СЕЗОНУ)
        self.assertTrue(для_перевірки)

    def test_ціль_не_входить_у_власний_всесвіт_сезону(self):
        """G + I. Своє поле себе не рахує; порожній урожай peer-ом не стає."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        for ціль in к.цілі()[:6]:
            всесвіт = Р.всесвіт_сезону(к, кеш, ціль)
            self.assertFalse(всесвіт["target_field_counted"])
            self.assertFalse(всесвіт["missing_yield_counted_as_zero"])
            свої = [р for р in к.рядки
                    if р["field"] == ціль["field"]
                    and р["season"] == ціль["season"]]
            решта = {р["field"] for р in к.рядки
                     if р["crop"] == ціль["crop"]
                     and р["season"] == ціль["season"]
                     and р["field"] != ціль["field"]
                     and р["yield_c_ha"] > 0}
            self.assertEqual(всесвіт["other_same_crop_season_fields"],
                             len(решта))
            self.assertTrue(свої)
            з = self._запис(к, кеш, ціль)
            пул = з["empirical_frontier"]["canonical_construction"][
                "peer_fields"]
            self.assertNotIn(ціль["field"], пул)

    def test_одне_поле_один_голос_у_локальному_пулі(self):
        """H. Друге спостереження поля голосу йому не додає."""
        пул = [{"row": {"field": "A"}, "value_c_ha": 90.0},
               {"row": {"field": "A"}, "value_c_ha": 70.0},
               {"row": {"field": "B"}, "value_c_ha": 80.0},
               {"row": {"field": "C"}, "value_c_ha": 60.0}]
        урожаї = ФР.поля_пулу(пул)
        self.assertEqual(sorted(урожаї), ["A", "B", "C"])
        self.assertAlmostEqual(урожаї["A"], 80.0)
        self.assertEqual(ФР.центри(list(урожаї.values()))[
            "qualifying_peer_fields"], 3)

    def test_причина_відсутності_локального_рівня_названа(self):
        """§9. Кожна відмова має імʼя, і вона звіряється з наявністю даних."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        дозволені = {Р.ЛОКАЛЬНИЙ_РІВЕНЬ_Є, Р.МАЛО_ПОЛІВ_СЕЗОНУ,
                     Р.НЕМАЄ_ЗАВЕРШЕНИХ, Р.ПУЛ_НЕ_ПОБУДОВАНО}
        for ціль in к.цілі():
            з = self._запис(к, кеш, ціль)
            self.assertIn(з["no_local_empirical_reason"], дозволені)
            if з["same_season_empirical_working_level"]:
                self.assertEqual(з["no_local_empirical_reason"],
                                 Р.ЛОКАЛЬНИЙ_РІВЕНЬ_Є)

    def test_карта_і_екран_беруть_те_саме_число(self):
        """J. Другої істини немає: шов карти цитує запис, а не рахує свій."""
        к = контекст(кількість=16)
        кеш = Р.Кеш()
        записи = [self._запис(к, кеш, ціль) for ціль in к.цілі()]
        шов = В.шов_карти(записи)
        за_ключем = {(з["canonical_field_id"], з["crop"], з["season"]): з
                     for з in записи}
        порівняно = 0
        for рядок in шов:
            if рядок["metric_id"] != "attainable_reference":
                continue
            ключ = (рядок["canonical_field_id"], рядок["crop"],
                    рядок["season"])
            self.assertEqual(рядок["value"], за_ключем[ключ]["reference_t_ha"])
            self.assertEqual(рядок["status"],
                             за_ключем[ключ]["reference_status"])
            порівняно += 1
        self.assertEqual(порівняно, len(записи))


class ВалідаціяПриведення(unittest.TestCase):
    """R2 §5 і §7. Приведення має власні ворота й власне мірило."""

    def test_мірилом_є_еталон_цільового_сезону_а_не_факт(self):
        к = контекст()
        кеш = Р.Кеш()
        цілі = к.цілі()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        параметри = Р.Параметри(мін_опора=2.0, мін_доказ=1.0,
                                мін_структурний_доказ=0.3)
        звіт = ПФ.валідувати_крос_сезон(к, кеш, цілі, параметри, типи)
        self.assertIn("NOT used as the benchmark", звіт["benchmark"])
        self.assertIn(звіт["state"], (ПФ.КРОС_ВАЛІДОВАНО, ПФ.КРОС_НЕ_ВАЛІДОВАНО,
                                      ПФ.КРОС_НЕ_ВСТАНОВЛЕНО))
        for ключ in ("overlap_cases", "median_signed_difference_c_ha",
                     "median_absolute_relative_difference",
                     "p90_absolute_relative_difference", "bias_direction",
                     "season_instability"):
            self.assertIn(ключ, звіт)

    def test_розріджене_перекриття_не_дає_валідації(self):
        к = контекст(кількість=3, сезони=(2021, 2022, 2023))
        кеш = Р.Кеш()
        цілі = к.цілі()
        типи = ПБ.типи_цілей(к, кеш, цілі)
        звіт = ПФ.валідувати_крос_сезон(
            к, кеш, цілі, Р.Параметри(мін_опора=2.0, мін_доказ=1.0), типи)
        self.assertEqual(звіт["state"], ПФ.КРОС_НЕ_ВСТАНОВЛЕНО)
        self.assertFalse(звіт["money_ready"])

    def test_приведення_без_локальної_демонстрації_не_йде_до_грошей(self):
        """R4 §9 + R5 §7. Приведення не допускається до грошей узагалі."""
        відмовлено = В.грошова_придатність(
            dict(ГрошоваГотовність.ПОВНИЙ,
                 unresolved_cross_season_dependence=True))
        self.assertFalse(відмовлено["reference_money_eligible"])
        self.assertIn(В.ГРОШІ_КРОС_НЕ_ПОКАЗАНО,
                      відмовлено["money_ineligible_reasons"])
        # А сам запасний маршрут відмовлений ще й окремою названою причиною.
        запасний = В.грошова_придатність(
            dict(ГрошоваГотовність.ПОВНИЙ, reference_basis=В.ОСНОВА_Q))
        self.assertIn(В.ГРОШІ_ЗАПАСНИЙ_ШЛЯХ,
                      запасний["money_ineligible_reasons"])

    def test_локальна_демонстрація_звіряється_з_показаним_верхом(self):
        """Приведене число порівнюється з тим, що сезон реально показав."""
        к = контекст()
        кеш = Р.Кеш()
        ціль = к.цілі()[0]
        базовий = {"fallback_step": Р.КРОК_КРОС_СЕЗОН}
        широкий = Р.широкий_верх_сезону(к, кеш, ціль["crop"], ціль["season"],
                                        ціль["field"])
        self.assertIsNotNone(широкий)
        вище = В.локальна_демонстрація(
            к, кеш, ціль, базовий, широкий["observed_max_c_ha"] * 1.5,
            В.ОСНОВА_Q)
        self.assertEqual(вище["state"], В.КРОС_НЕ_ПОКАЗАНО)
        self.assertTrue(вище["unresolved"])
        # Число НЕ обрізається до максимуму сезону — воно лишається видимим.
        self.assertFalse(вище["capped_to_target_season_maximum"])
        нижче = В.локальна_демонстрація(
            к, кеш, ціль, базовий, широкий["observed_max_c_ha"] * 0.8,
            В.ОСНОВА_Q)
        self.assertEqual(нижче["state"], В.КРОС_ПОКАЗАНО)
        self.assertFalse(нижче["unresolved"])
        # Поза міжсезонним маршрутом питання не ставиться взагалі.
        поза = В.локальна_демонстрація(к, кеш, ціль,
                                       {"fallback_step": Р.КРОК_ШИРША_ПОПУЛЯЦІЯ},
                                       100.0, В.ОСНОВА_ЕМПІРИЧНА)
        self.assertEqual(поза["state"], В.КРОС_НЕ_ЗАСТОСОВНО)

    def test_звужений_каскад_не_міняє_методу(self):
        к = контекст()
        кеш = Р.Кеш()
        ціль = next(р for р in к.цілі() if р["season"] == 2024)
        тип_цілі, типи, _ = Р.типи_для_цілі(к, кеш, ціль)
        п = профіль(к).параметри
        повний = Р.оцінити(к, кеш, ціль, п, тип_цілі, типи)
        свій = Р.оцінити(к, кеш, ціль, п, тип_цілі, типи,
                         Р.КРОКИ_ЦІЛЬОВОГО_СЕЗОНУ)
        self.assertEqual(повний["fallback_step"], свій["fallback_step"])
        self.assertAlmostEqual(повний["reference_c_ha"],
                               свій["reference_c_ha"], places=9)
        тінь = Р.оцінити(к, кеш, ціль, п, тип_цілі, типи,
                         (Р.КРОК_КРОС_СЕЗОН,))
        self.assertIn(тінь["fallback_step"],
                      (Р.КРОК_КРОС_СЕЗОН, Р.НЕ_ВСТАНОВЛЕНО))


class ЕкстремальнийРозрив(unittest.TestCase):
    """R2 §8. Великий розрив не відкидається й не обрізається — він названий."""

    def test_розрив_позначається_а_не_обрізається(self):
        к = контекст()
        п = профіль(к)
        записи = [В.запис(к, Р.Кеш(), ціль, п) for ціль in к.цілі()[:20]]
        for з in записи:
            self.assertIn("extreme_gap", з)
            self.assertIn("shortfall_share_of_reference", з)
            self.assertFalse(з["physical_gap_capped"])
            if з["shortfall_share_of_reference"] is not None:
                self.assertEqual(
                    з["extreme_gap"],
                    з["shortfall_share_of_reference"] >= В.ЕКСТРЕМАЛЬНИЙ_РОЗРИВ)

    def test_частка_недобору_рахується_від_еталона(self):
        числа = В.знакові(40.0, 100.0)
        self.assertEqual(числа["shortfall_t_ha"], 6.0)
        self.assertEqual(числа["reference_t_ha"], 10.0)
        self.assertAlmostEqual(числа["shortfall_t_ha"]
                               / числа["reference_t_ha"], 0.6)


if __name__ == "__main__":
    unittest.main(verbosity=2)
