# -*- coding: utf-8 -*-
"""Екран поля за контрактом: клітинки грн/га, підсумок чи складові, причини, чинники (Е6).

Пілотна частина відкриває збережені оцінки полів без прогону; без приватних
даних друкує NOT RUN і пропускається.
"""
import json
import os
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import картки_поля as КП, контракт as К  # noqa: E402
from app.core.довідники import засів as З, тексти as Т  # noqa: E402

ПРИВАТНЕ = os.environ.get("FF_PRIVATE_ROOT") or os.path.join(КОРІНЬ, "робота")


def _тексти():
    with open(os.path.join(З.ТЕКА, "тексти_пояснень.json"), encoding="utf-8") as ф:
        т = Т.Тексти.__new__(Т.Тексти)
        т.шаблони = {(р["дані"]["код"], р["дані"]["місце"]): р["дані"]["шаблон"] for р in json.load(ф)["записи"]}
    return т


def _т(ід, напрям, умова, знак, грн=None, т_га=None, тип=None, довіра="C", база="", чому=None):
    return {"id": ід, "direction_key": напрям, "condition": умова, "sign": знак, "uah_per_ha": грн, "t_ha": т_га,
            "money_type": тип, "confidence": довіра, "comparison_base": база, "why_no_number": чому, "atoms": []}


def _полиця(ключ, напрями, стан="support"):
    return {"shelf_key": ключ, "label": ключ, "direction_keys": напрями, "status": стан, "insights": [1, 2]}


class Картка(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.тексти = _тексти()

    def _картка(self, полиця, тлумачення, журнал=True):
        # Запис журналу сезону: гібрид і норма, дата сівби — без нього гібрид і сівба грошей не мають (DEC-088).
        кухня = [{"вид": вид, "стан": "KNOWN", "назва": вид, "сезон": 2025, "значення": з, "одиниця": None,
                  "культура": "Кукурудза на зерно"}
                 for вид, з in (("сівба_гібрид", "ДКС 3972"), ("сівба_норма", 72000), ("сівба_дата", "2025-04-25"))] if журнал else []
        return КП.картка(полиця, тлумачення, {}, self.тексти, кухня, 2025, "Кукурудза на зерно")

    def test_без_запису_журналу_гібрид_і_сівба_без_грошей(self):
        тл = [_т("1", "hybrid", "можлива зміна: Змінити норму висіву", "NEGATIVE", -1290, -0.06, К.ПРОСПЕКТИВНА_ВАЛОВА)]
        к = self._картка(_полиця("гібрид", ["hybrid"], "partial"), тл, журнал=False)
        self.assertEqual(к["money"], [None, None, None, None], "сценарій без гібрида й норми — не цифра пелюстки")
        self.assertEqual((к["mode"], к["state"]), ("unknown", "немає даних"))
        с = self._картка(_полиця("сівба", ["sowing"]), [
            _т("1", "sowing", "строк сівби · клітина F_local", "NEGATIVE", -495, -0.07, К.ПРОСПЕКТИВНА_ВАЛОВА)], журнал=False)
        self.assertEqual(с["money"], [None, None, None, None], "без дати сівби — без грошей сівби")
        з = self._картка(_полиця("гібрид", ["hybrid"]), тл)
        self.assertEqual(з["money"], [None, None, None, None],
                         "сценарій моделі — окремим рядком, не в клітинках, і з журналом (Р-27, питання 16)")
        self.assertTrue(any(п["kind"] == "сценарій_зміни" for п in з["panels"]), "рядок сценарію лишається")

    def test_історичні_гроші_мають_перевагу_над_можливістю(self):
        к = self._картка(_полиця("сівба", ["sowing"]), [
            _т("1", "sowing", "строк сівби · клітина S_local", "NEGATIVE", -490, -0.07, К.ІСТОРИЧНА_ДІАГНОСТИКА,
               база="власні поля"),
            _т("2", "sowing", "строк сівби · клітина F_local", "POSITIVE", 300, 0.04, К.ПРОСПЕКТИВНА_ВАЛОВА)])
        # DEC-098: мінус — що втратили в сезоні, плюс — скільки можна взяти (оцінка наступного сезону).
        self.assertEqual(к["money"], [None, 300, None, -490])
        self.assertEqual(к["money_basis"], "історія сезону · можливість наступного сезону")
        self.assertEqual((к["mode"], к["total"]), ("contours", None))
        self.assertEqual((к["contours"]["втрачено"], к["contours"]["можна_взяти"]), (-490, 300))
        self.assertEqual(len(к["parts"]), 2)

    def test_перекриття_рахується_один_раз(self):
        к = self._картка(_полиця("гібрид", ["hybrid"]), [
            _т("1", "hybrid", "норма висіву · читання майбутнє за власні поля господарства", "POSITIVE", 1334, 0.19,
               К.ПРОСПЕКТИВНА_ВАЛОВА, база="власні поля господарства"),
            _т("2", "hybrid", "можлива зміна: Змінити норму висіву", "POSITIVE", 900, 0.1, К.ПРОСПЕКТИВНА_ВАЛОВА)])
        self.assertEqual(к["money"], [None, 1334, None, None], "сценарій моделі в клітинки не йде")
        self.assertEqual(к["mode"], "contours")

    def test_сценарії_взаємодіють_і_не_складаються(self):
        # Вапнування змінює доступність фосфору: прибавки сценаріїв перекриваються (розрахунок,
        # why_scenarios_must_not_be_summed) — клітинка показує найбільшу окрему, не суму.
        к = self._картка(_полиця("живлення", ["nutrition", "liming"]), [
            _т("1", "nutrition", "можлива зміна: Скоригувати калій", "POSITIVE", 5581, 0.4, К.ПРОСПЕКТИВНА_ВАЛОВА),
            _т("2", "nutrition", "можлива зміна: Скоригувати фосфор", "POSITIVE", 4785, 0.3, К.ПРОСПЕКТИВНА_ВАЛОВА),
            _т("3", "liming", "можлива зміна: Провести вапнування", "POSITIVE", 11656, 0.8, К.ПРОСПЕКТИВНА_ВАЛОВА)])
        # Сценарії моделі — окремими рядками (Р-27, питання 16): у клітинки не йдуть і не складаються.
        self.assertEqual(к["money"], [None, None, None, None])
        self.assertEqual(к["mode"], "unknown")
        self.assertIsNone(к["total"])
        self.assertEqual(к["positives"], [])                 # можливість наступного сезону — не причина сезону

    def test_історичні_різних_напрямів_складаються(self):
        к = self._картка(_полиця("живлення", ["nutrition", "liming"]), [
            _т("1", "nutrition", "оцінка внеску причини «soil nutrient supply»", "NEGATIVE", -700, -0.1,
               К.ІСТОРИЧНА_ДІАГНОСТИКА),
            _т("2", "liming", "оцінка внеску причини «soil acidity constraint»", "NEGATIVE", -300, -0.04,
               К.ІСТОРИЧНА_ДІАГНОСТИКА)])
        self.assertTrue(к["cells_are_sums"])
        self.assertEqual(к["money"], [None, 1000, None, -1000], "можна взяти — стільки, скільки втратили")
        self.assertEqual((к["mode"], к["total"]), ("contours", None))
        self.assertEqual(к["contours"], {"втрачено": -1000, "можна_взяти": 1000, "добре": None, "погода": None})

    def test_без_чисел_немає_даних_і_що_принести(self):
        к = self._картка(_полиця("гібрид", ["hybrid"], "partial"), [
            _т("1", "hybrid", "вплив записаної норми висіву на врожай цього поле-сезону", "UNKNOWN",
               чому="SEEDING_RATE_NOT_RECORDED")])
        self.assertEqual(к["mode"], "unknown")
        self.assertEqual(к["money"], [None, None, None, None])
        рядок = к["negatives"][0]
        self.assertTrue(рядок["no_data"])
        self.assertIn("норму висіву", рядок["basis"])

    def test_вода_не_має_власних_грошей_і_живе_в_сівбі(self):
        тл = [_т("1", "water", "сувора бронь причини «water stress»", "NEGATIVE", -800, -0.1,
                 К.СУВОРА_ІСТОРИЧНА, довіра="B"),
              _т("2", "precision", "суттєва виміряна неоднорідність між зонами ґрунту", "NEUTRAL")]
        сівба = self._картка(_полиця("сівба", ["sowing", "water"]), тл)
        self.assertEqual(сівба["money"], [None, None, None, None], "вода — не мінус господарству")
        self.assertEqual(сівба["contours"]["погода"], -800, "«погода забрала» — окремо під таблицею (DEC-099 п. 3)")
        обробіток = self._картка(_полиця("обробіток", ["tillage", "water"]), тл)
        self.assertEqual(обробіток["panels"], [])
        захист = self._картка(_полиця("захист", ["protection", "precision"]), тл)
        self.assertEqual(захист["panels"], [])

    def test_чинники_людською_мовою(self):
        кухня = [{"вид": "похідний_інтервал_повернення", "стан": "KNOWN", "назва": "x", "значення": 2.0,
                  "одиниця": "років", "сезон": 2025, "культура": "Кукурудза на зерно"},
                 {"вид": "сівба_норма", "стан": "KNOWN", "назва": "записана норма висіву", "значення": 72000,
                  "одиниця": "SOWN_SEEDS_PER_HA", "сезон": 2025, "культура": "Кукурудза на зерно"}]
        ротація = КП.картка(_полиця("ротація", ["rotation"]), [], {}, self.тексти, кухня, 2025, "Кукурудза на зерно")
        self.assertEqual(ротація["drivers"][1]["value"], "2 роки")
        гібрид = КП.картка(_полиця("гібрид", ["hybrid"]), [], {}, self.тексти, кухня, 2025, "Кукурудза на зерно")
        self.assertEqual(гібрид["drivers"][1]["value"], "72 000 шт/га")
        self.assertIsNone(гібрид["drivers"][0]["value"])
        self.assertEqual(гібрид["drivers"][0]["unknown_text"], "невідомо")


class КонтекстПоля(unittest.TestCase):
    def test_ґрунт_поля_перед_зоною_і_розмах_зон(self):
        def р(значення, зона=None, походження="MEASURED_HERE", довіра="B"):
            return {"вид": "ґрунт_ph_kcl", "стан": "KNOWN", "значення": значення, "зона": зона, "одиниця": None,
                    "походження": походження, "довіра": довіра, "сезон": None, "спостережень": None}
        кухня = [р(6.5, "1"), р(7.2, "2"), р(6.9, довіра="C")]
        ґрунт = КП.контекст(кухня)["ґрунт"]
        self.assertEqual(ґрунт[0]["value"], "6,9")           # значення поля, не однієї зони
        self.assertEqual(ґрунт[0]["zones_range"], "6,5–7,2")
        self.assertEqual(ґрунт[1]["unknown_text"], "невідомо")


class Пілот(unittest.TestCase):
    def test_тексти_й_гроші_на_полях_пілота(self):
        тека = os.path.join(ПРИВАТНЕ, "Агроінвест", "_атоми")
        if not os.path.isdir(тека):
            print("\nNOT RUN: приватних атомів немає — пілотну частину не перевірено")
            self.skipTest("NOT RUN: немає приватних даних")
        if not os.path.isdir(os.path.join(ПРИВАТНЕ, "_screen03_history")):
            print("\nNOT RUN: немає архіву збережених оцінок старої програми (_screen03_history) — пілотну частину не перевірено")
            self.skipTest("NOT RUN: немає архіву збережених оцінок")
        from app.core.напрями import api as A
        поля = sorted(ф[:-5] for ф in os.listdir(тека) if not ф.startswith("_"))[::25]
        перевірено = 0
        for поле in поля:
            р = A.поле(ПРИВАТНЕ, поле, дозволити_прогін=False)
            if not р.get("є"):
                continue
            екран = р["екран_03"]["atoms_projection"]["field_screen"]
            self.assertIn("cards_by_season", екран, екран)
            for ключ, картки in екран["cards_by_season"].items():
                self.assertEqual(len(картки), 6)
                for к in картки:
                    тексти = [к["name"]] + [п["title"] for п in к["panels"]] + [п["meaning"] or "" for п in к["panels"]]
                    тексти += [р_["title"] for р_ in к["positives"] + к["negatives"]]
                    тексти += [р_["basis"] for р_ in к["negatives"] if р_["no_data"]]
                    for т in тексти:
                        if т:
                            self.assertEqual(Т.проблеми_тексту(т), [], (поле, ключ, т))
                    # DEC-098: втратили з високою впевненістю — є й «можна взяти» тієї самої впевненості.
                    if к["mode"] == "contours" and к["money"][2] is not None:
                        self.assertIsNotNone(к["money"][0], (поле, ключ, к["key"]))
                    if к["mode"] == "unknown":
                        self.assertEqual(к["money"], [None, None, None, None])
                перевірено += 1
        self.assertGreater(перевірено, 0)


if __name__ == "__main__":
    unittest.main()
