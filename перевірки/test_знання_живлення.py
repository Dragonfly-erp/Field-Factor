"""Перевірки читача finding/v1 у штатній книзі живлення на копіях."""
import copy
import datetime as dt
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core import знання_живлення as З, картка_поля as К
from app.core.catalog import Картотека


class ЗональнийКалій(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.field = self.root / "Ферма" / "Поле"
        self.soil = self.field / "історія" / "ґрунт.json"
        self.soil.parent.mkdir(parents=True)
        (self.field / "поле.json").write_text('{"площа_га":20}', "utf8")
        self.rows = {
            "a": {"протокол": "старий", "дата_відбору": "2026-01-01", "джерело_протоколу": "звіт 02.01.2026",
                  "zone_id": "Поле_Z1", "sample_id": "A", "_зона": {"площа_га": 20}, "K": 70, "ЄКО": 15,
                  "_джерело": {"показники": {"K": {"метод": "NH4Ac", "одиниця": "мг/кг"},
                                               "ЄКО": {"одиниця": "мг-екв/100 г"}}}}}
        self.таблиця = self.root / З.ТАБЛИЦЯ
        self.таблиця.parent.mkdir(parents=True)
        self.таблиця.write_text(json.dumps({"approved": "fixture", "бенди": [
            {"бенд": "test", "ЄКО_від": 0, "K": {"дуже_низький_до": 20, "низький_до": 90}}]}), "utf8")
        p = patch.object(З, "SHA_ТАБЛИЦІ", hashlib.sha256(self.таблиця.read_bytes()).hexdigest())
        p.start()
        self.addCleanup(p.stop)
        self.write_soil()

    def write_soil(self):
        self.soil.write_text(json.dumps({"роки": {"2026": self.rows}}, ensure_ascii=False), "utf8")

    def read(self, day="2026-12-03", send=True):
        date = dt.date.fromisoformat(day)
        protocols = К.протоколи_ґрунту(Картотека(str(self.root)), "Ферма", "Поле", дата_рішення=date)
        if not protocols:
            return [], З.без_протоколу(date, "протокол ще не доступний")
        protocol = protocols[0]
        return З.для_книги(self.root, "Ферма", "Поле", 2027, protocol, protocol["зони"], day, send)

    def test_відтворення_ревізії_та_відключення(self):
        before = self.soil.read_bytes()
        on_z, on = self.read()
        off_z, off = self.read(send=False)
        self.assertEqual(before, self.soil.read_bytes())
        self.assertEqual(on["набір"], off["набір"])
        self.assertEqual(on["паспорт"], off["паспорт"])
        self.assertNotIn("висновок", off_z[0])
        self.assertIn(on_z[0]["висновок"]["revision"], on["паспорт"]["посилання"])
        file = self.root / on["набір"]["файл"]
        self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(), on["набір"]["sha256"])
        file.write_text("{}", "utf8")
        with self.assertRaisesRegex(ValueError, "SHA-256"):
            self.read()

    def test_вибір_попереднього_доступного_протоколу_без_таблиці(self):
        self.rows["b"] = dict(self.rows["a"], протокол="новий", дата_відбору="2026-02-01",
                               джерело_протоколу="звіт 20.02.2026", sample_id="B", K=140)
        self.write_soil()
        z, state = self.read("2026-02-10")
        self.assertEqual((z[0]["sample_id"], z[0]["значення"]["K"]), ("A", 70))
        self.таблиця.unlink()
        z, state = self.read("2026-02-10")
        self.assertEqual((state["стан"], z[0]["sample_id"]), ("не підключено", "A"))
        self.assertFalse(self.read("2025-12-31")[0])

    def test_непридатна_одиниця_не_стає_класом(self):
        self.rows["a"]["_джерело"]["показники"]["K"]["одиниця"] = "г/кг"
        self.write_soil()
        zones, state = self.read()
        self.assertNotIn("паспорт", state)
        self.assertNotIn("K", zones[0]["значення"])
        self.assertFalse(state["передано"])

    def test_optional_Zn_without_method_does_not_change_K_or_book_numbers(self):
        from app.core.живлення_поля_книги import живлення_поля
        дані = {"ключ": "Поле", "площа_га": 20, "площа_з": "контур",
                "сезони": [{"культура": "Пшениця озима", "урожай_т_га": 5}]}
        self.rows["a"]["Zn"] = 0.8
        self.rows["a"]["_джерело"]["показники"]["Zn"] = {"метод": None, "одиниця": "мг/кг"}
        self.write_soil()
        before_zones, before_state = self.read()
        before_book = живлення_поля(str(self.root), "Ферма", 2027, "Поле", "Пшениця озима",
                                   дані, добрива_=[], дата_рішення="2026-12-03")
        self.assertNotIn("Zn", before_zones[0]["висновок"].get("факти_елементів", {}))
        self.rows["a"]["_джерело"]["показники"]["Zn"]["метод"] = "DTPA"
        self.write_soil()
        after_zones, after_state = self.read()
        after_book = живлення_поля(str(self.root), "Ферма", 2027, "Поле", "Пшениця озима",
                                  дані, добрива_=[], дата_рішення="2026-12-03")
        self.assertEqual(before_zones[0]["значення"]["K"], after_zones[0]["значення"]["K"])
        self.assertEqual(before_state["паспорт"]["посилання"], after_state["паспорт"]["посилання"])
        self.assertIn("Zn", after_zones[0]["висновок"].get("факти_елементів", {}))
        self.assertEqual([z["д.р."] for z in before_book["зони"]],
                         [z["д.р."] for z in after_book["зони"]])

    def test_без_методу_за_межами_пілота(self):
        self.rows["a"]["_джерело"]["показники"]["K"]["метод"] = ""
        self.write_soil()
        zones, state = self.read()
        self.assertIsNone(zones[0]["значення"]["K"])
        self.assertIsNone(state["паспорт"]["зони"][0]["клас"])

    def test_підтверджена_сфера_пілота_лише_для_свого_господарства_та_дати(self):
        self.rows["a"]["_джерело"]["показники"]["K"]["метод"] = ""
        self.write_soil()
        source = self.field.parent / "локальний_контекст_аналітики.json"
        context = {"схема": "fieldfactor.local-analysis-context/v1", "господарство": "Стороння ферма",
                   "DEC-231": {"підтверджено": True, "відомо_від": "2026-04-11", "джерело": "DEMO-DEC"}}
        source.write_text(json.dumps(context), "utf8")
        self.assertIsNone(self.read()[1]["паспорт"]["зони"][0]["клас"])
        context["господарство"] = self.field.parent.name
        source.write_text(json.dumps(context), "utf8")
        self.assertIsNone(self.read("2026-04-10")[1]["паспорт"]["зони"][0]["клас"])
        zone, state = self.read("2026-04-11")
        self.assertEqual(zone[0]["значення"]["K"], self.rows["a"]["K"])
        self.assertIsNotNone(state["паспорт"]["зони"][0]["клас"])
        self.assertEqual(state["паспорт"]["зони"][0]["K_метод"], "NH4Ac")
        from app.core.живлення_зон import зони_поля
        source.unlink()
        raw, _ = зони_поля(Картотека(str(self.root)), self.field.parent.name, self.field.name, дата_рішення=dt.date(2026, 7, 9))
        self.assertIsNone(raw[0]["значення"].get("K"))
        self.assertIsNone(self.read("2026-07-09")[1]["паспорт"]["зони"][0]["клас"])

    def test_різні_ревізії_вимірів_і_незмінні_первинні_ід(self):
        _, a = self.read()
        self.rows["a"]["K"] = 140
        self.write_soil()
        _, b = self.read()
        aid, arev = a["паспорт"]["посилання"].split("@")
        bid, brev = b["паспорт"]["посилання"].split("@")
        self.assertEqual(aid, bid)
        self.assertNotEqual(arev, brev)

    def test_дата_отримання_є_залежністю_ревізії(self):
        _, a = self.read()
        a_ref = a["паспорт"]["зони"][0]["факт_K"]
        self.rows["a"]["джерело_протоколу"] = "звіт 03.01.2026"
        self.write_soil()
        _, b = self.read()
        _, c = self.read()
        b_ref = b["паспорт"]["зони"][0]["факт_K"]
        self.assertEqual(a_ref.split("@")[0], b_ref.split("@")[0])
        self.assertNotEqual(a_ref, b_ref)
        self.assertNotEqual(a["паспорт"]["посилання"], b["паспорт"]["посилання"])
        self.assertEqual(b["набір"], c["набір"])

    def test_солвер_пише_окремий_слід_за_двох_режимів(self):
        from app.core.живлення_поля_книги import живлення_поля
        дані = {"ключ": "Поле", "площа_га": 20, "площа_з": "контур",
                "сезони": [{"культура": "Пшениця озима", "урожай_т_га": 5}]}
        стани = []
        for подати in (True, False, True):
            результат = живлення_поля(str(self.root), "Ферма", 2027, "Поле", "Пшениця озима", дані,
                                     добрива_=[], дата_рішення="2026-12-03", передати_знання=подати)
            стани.append(результат["знання_живлення"])
        on, off, повтор = стани
        self.assertEqual(on["набір"], off["набір"])
        self.assertEqual(on["слід"]["файл_Р3"], повтор["слід"]["файл_Р3"])
        self.assertNotEqual(on["слід"]["файл_Р3"]["файл"], off["слід"]["файл_Р3"]["файл"])
        for стан, статус in ((on, "застосовано"), (off, "не_підключено")):
            адреса = стан["слід"]["файл_Р3"]
            байти = (self.root / адреса["файл"]).read_bytes()
            self.assertEqual(hashlib.sha256(байти).hexdigest(), адреса["sha256"])
            слід = json.loads(байти)
            self.assertEqual(слід["схема"], "fieldfactor.trace/v1")
            row, = слід["рядки"]
            self.assertEqual(row["status"], статус)
            self.assertEqual(row["finding_id"] + "@" + row["revision"], стан["паспорт"]["посилання"])
            self.assertEqual(row["effect_after"], row["effect_before"])
        self.assertEqual(hashlib.sha256((self.root / on["набір"]["файл"]).read_bytes()).hexdigest(), on["набір"]["sha256"])

    def test_доступна_рання_ціна_не_ховається_пізнішою(self):
        from app.core import живлення_плану as П
        рання = {"назва": "продукт", "ід_продукту": "K", "вид": "добриво", "одиниця": "кг", "ціна": 20,
                 "дата": "2026-06-04", "прийнято": "2026-06-05", "пріоритет": False}
        пізня = dict(рання, ціна=19, дата="2026-07-03", прийнято="2026-07-19T09:42:11", пріоритет=True)
        з = [{"ід": "K", "звʼязок_паспорт_добрива": "паспорт добрива F26"}]
        with patch("app.core.продукти_постачальника.продукти", return_value=з):
            ціни = П.ціни_для_паспортів({"матеріали": [пізня, рання]}, [], дата_F26="2026-07-14")
            self.assertEqual([x["ціна_грн_кг"] for x in ціни["F26"]], [20])
            self.assertEqual(П.ціни_для_паспортів({"матеріали": [пізня]}, [], дата_F26="2026-07-14"), {})

    def test_кінець_дня_та_прийом_ціни(self):
        п = {"ід": "F26", "ціна_грн_кг": 18.73, "ціна": {"дата": "2026-07-03", "прийнято": "2026-07-19T09:42:11"}}
        self.assertIsNone(З.ціна_F26_на_дату([п], "2026-07-14")[0]["ціна_грн_кг"])
        self.assertEqual(З.ціна_F26_на_дату([п], "2026-07-19")[0]["ціна_грн_кг"], 18.73)
        del п["ціна"]["прийнято"]
        self.assertIsNone(З.ціна_F26_на_дату([п], "2026-12-03")[0]["ціна_грн_кг"])

    def test_тарифи_не_підміняють_невідому_ціну(self):
        p = [{"ід": "F26", "ціна": {"дата": "2026-12-04"}, "ціна_грн_кг": 18.73},
             {"ід": "F13", "ціна": {"дата": "2026-12-04"}, "ціна_грн_кг": 1}]
        before = copy.deepcopy(p)
        filtered = З.ціна_F26_на_дату(p, "2026-12-03")
        self.assertIsNone(filtered[0]["ціна_грн_кг"])
        self.assertEqual(filtered[1], p[1])
        self.assertEqual(p, before)


if __name__ == "__main__":
    unittest.main()
