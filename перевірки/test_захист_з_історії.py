# -*- coding: utf-8 -*-
"""Захист: історія полів → події, навантаження д.р., резистентність (B8).

Синтетичне господарство: імпорт подій у історію дає ті самі файли до байта;
препарати з форми історії розпізнаються за довідником продуктів; норма з
форми — висока впевненість; без норми — з довідника з позначкою; невідомий
препарат — подія з прапорцем без класу; номери подій продовжують імпорт.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core import history, база_з_історії as Б, захист_з_історії as ЗХ, зміни_даних as З  # noqa: E402

ПРОДУКТИ = [
    {"product_id": "P001", "канонічна_назва": "Гербіцид А", "усі_написання_в_даних": "Гербіцид А; Герб А",
     "клас": "гербіцид", "moa_code": "HRAC 2", "moa_group": "ALS", "ризик_резистентності": "високий",
     "норма_прийнята": 0.5, "норма_min_л_га": 0.4, "норма_max_л_га": 0.6, "культура_норми": "Пшениця",
     "діюча_речовина_1": "речовина-1", "концентрація_1": 100.0, "одиниця_1": "г/л",
     "діюча_речовина_2": None, "концентрація_2": None, "одиниця_2": None,
     "діюча_речовина_3": None, "концентрація_3": None, "одиниця_3": None},
    {"product_id": "P002", "канонічна_назва": "Прилипач", "усі_написання_в_даних": "Прилипач",
     "клас": "адʼювант", "moa_code": None, "moa_group": None, "ризик_резистентності": None,
     "норма_прийнята": None, "норма_min_л_га": None, "норма_max_л_га": None, "культура_норми": None,
     "діюча_речовина_1": None, "концентрація_1": None, "одиниця_1": None,
     "діюча_речовина_2": None, "концентрація_2": None, "одиниця_2": None,
     "діюча_речовина_3": None, "концентрація_3": None, "одиниця_3": None},
]


def подія(н, поле, рік, слот, препарат, норма, джерело="з таблиці"):
    return {"event_id": "E%04d" % н, "field_id": поле, "рік": рік, "культура": "Пшениця озима", "слот": слот,
            "оригінальний_рядок": препарат, "написання_в_даних": препарат, "product_id": "P001",
            "препарат": препарат, "клас": "гербіцид", "moa_code": "HRAC 2", "норма_л_кг_га": норма,
            "джерело_норми": джерело, "норма_min": None, "норма_max": None, "одиниця_норми": "л/га",
            "впевненість": "висока", "прапорець": None}


ПОДІЇ = [подія(1, "F_1", 2022, 1, "Гербіцид А", 0.5), подія(2, "F_1", 2023, 1, "Гербіцид А", 0.4),
         подія(3, "F_1", 2024, 1, "Гербіцид А", 0.6, "внутрішня база")]


def записати_crlf(шлях, дані):
    os.makedirs(os.path.dirname(шлях), exist_ok=True)
    with open(шлях, "wb") as ф:
        ф.write(json.dumps(дані, ensure_ascii=False, indent=1).replace("\n", "\r\n").encode("utf-8"))


class ЗахистЗІсторії(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_захист_")
        self.г = "Тестове"
        for поле in ("F_1", "F_2"):
            os.makedirs(os.path.join(self.к, self.г, поле))
        self.база = os.path.join(self.к, self.г, "_АІК_база", "проміжне")
        записати_crlf(os.path.join(self.база, "fields_all.json"), [{"field_id": "F_1"}, {"field_id": "F_2"}])
        for ім in ("yields_all.json", "agronomy.json", "ґрунт.json"):
            записати_crlf(os.path.join(self.база, ім), [])
        # Справжня база завжди несе індекс урожайності, похідний від урожаю.
        from app.core import індекс_урожаю as ІУ
        for ім, дані in zip(("index.json", "index_field.json", "аномалії_індексу.json"),
                            ІУ.побудувати([], [{"field_id": "F_1"}, {"field_id": "F_2"}])):
            записати_crlf(os.path.join(self.база, ім), дані)
        записати_crlf(os.path.join(self.база, "products.json"), ПРОДУКТИ)
        записати_crlf(os.path.join(self.база, "protection_events.json"), ПОДІЇ)
        r, rf = ЗХ.резистентність(ПОДІЇ, ПРОДУКТИ)
        записати_crlf(os.path.join(self.база, "ai_load.json"), ЗХ.ai_load(ПОДІЇ, ПРОДУКТИ))
        записати_crlf(os.path.join(self.база, "resistance.json"), r)
        записати_crlf(os.path.join(self.база, "resistance_field.json"), rf)

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def _імпорт(self):
        З.прийняти(os.path.join(self.к, self.г), ЗХ.імпорт_пакет(self.к, self.г, ПОДІЇ), "тест")

    def _зібрати(self):
        ціль = tempfile.mkdtemp(dir=self.к)
        Б.зібрати(self.к, self.г, ціль)
        with open(os.path.join(ціль, "protection_events.json"), encoding="utf-8") as ф:
            return ціль, json.load(ф)

    def test_без_імпорту_захист_не_будується(self):
        self.assertFalse(ЗХ.є_дані(self.к, self.г))
        self.assertNotIn("protection_events.json", Б.побудовані(self.к, self.г))

    def test_імпорт_дає_ті_самі_файли_до_байта(self):
        self._імпорт()
        self.assertTrue(ЗХ.є_дані(self.к, self.г))
        тимчасова = tempfile.mkdtemp(dir=self.к)
        в = Б.нульова_різниця(self.к, self.г, тимчасова)
        self.assertTrue(в["усе_однаково"], в["різні"])
        self.assertEqual(в["рядків"]["protection_events.json"], 3)

    def test_форма_розпізнає_препарат_і_норму(self):
        self._імпорт()
        тека = os.path.join(self.к, self.г, "F_2")
        history.записати(тека, "загальне", "2025", {"культура": "Пшениця озима"})
        history.записати(тека, "захист", "2025", {"препарати": [
            {"сире": "Герб А, Прилипач", "норма": 450, "одиниця": "мл/га", "дата": "2025-04-20"},
            {"сире": "Невідомий 50"}]})
        _, події = self._зібрати()
        нові = [е for е in події if е["field_id"] == "F_2"]
        self.assertEqual([е["event_id"] for е in нові], ["E0004", "E0005", "E0006"])
        а, прилипач, невідомий = нові
        self.assertEqual((а["препарат"], а["норма_л_кг_га"], а["джерело_норми"]),
                         ("Гербіцид А", 0.45, ЗХ.ДЖЕРЕЛО_ФОРМИ))
        self.assertEqual(прилипач["клас"], "адʼювант")
        self.assertIsNone(невідомий["product_id"])
        self.assertIn("немає в довіднику", невідомий["прапорець"])

    def test_без_норми_у_формі_норма_з_довідника_з_позначкою(self):
        self._імпорт()
        тека = os.path.join(self.к, self.г, "F_2")
        history.записати(тека, "захист", "2025", {"препарати": [{"сире": "Гербіцид А", "норма": None}]})
        _, події = self._зібрати()
        е = [е for е in події if е["field_id"] == "F_2"][0]
        self.assertEqual(е["норма_л_кг_га"], 0.5)
        self.assertEqual(е["впевненість"], "середня")
        self.assertIn("довідника", е["прапорець"])

    def test_навантаження_з_норми_форми(self):
        self._імпорт()
        тека = os.path.join(self.к, self.г, "F_2")
        history.записати(тека, "захист", "2025", {"препарати": [{"сире": "Гербіцид А", "норма": 1, "одиниця": "л/га"}]})
        ціль, _ = self._зібрати()
        with open(os.path.join(ціль, "ai_load.json"), encoding="utf-8") as ф:
            ai = [р for р in json.load(ф) if р["field_id"] == "F_2"]
        self.assertEqual(ai[0]["г_д_р_на_га"], 100.0)
        self.assertEqual(ai[0]["частка_реконструйована"], 1.0)

    def test_розбиття_комірки(self):
        self.assertEqual(ЗХ.розбити("Рекс Ду, Дербі 175 к.с."), ["Рекс Ду", "Дербі 175 к.с"])


if __name__ == "__main__":
    unittest.main()
