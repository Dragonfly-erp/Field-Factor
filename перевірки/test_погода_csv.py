# -*- coding: utf-8 -*-
"""Історична погода з власного CSV (план «стиль A», К6, екран 08).

Синтетика: розпізнавання шаблону Open-Meteo і чужого файлу (крапка з комою,
десяткова кома, українські назви), перевірки (пропуск, дубль, невідома
одиниця, недобовий крок), прийняття з прив'язкою полів, повторний той самий
файл без дублікатів, вибір станції для сезону і «невідомо» замість нуля.
"""
import datetime
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ_ПРОДУКТУ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ_ПРОДУКТУ)

from app.core import copernicus as CP, погода_csv as ПС, погода_прийом as ПП  # noqa: E402

ЧУЖИЙ = ("Дата;Т сер (°C);Т мін (°C);Т макс (°C);Опади (мм)\n"
         "01.01.2025;-2,4;-5,1;1,2;0,0\n"
         "02.01.2025;-1,7;-4,0;2,1;2,4\n"
         "03.01.2025;;-3,5;2,8;0,0\n"
         "04.01.2025;0,8;-2,2;3,4;1,6\n"
         "05.01.2025;1,4;-1,1;4,7;0,0\n"
         "05.01.2025;1,5;-1,0;4,8;0,0\n").encode("utf-8")


def зіставлення_чужого():
    р = ПС.розпізнати(ЧУЖИЙ, "погода.csv")
    return р, {к: в for к, в in р["зіставлення"].items()}


class Розпізнавання(unittest.TestCase):
    def test_колонки_шаблону_в_порядку_зон(self):
        self.assertEqual([в[0] for в in ПС.ПОКАЗНИКИ.values()], list(CP.КОЛОНКИ[1:]))

    def test_чужий_файл(self):
        р, з = зіставлення_чужого()
        self.assertEqual(р["рядків"], 6)
        self.assertEqual(з["date"]["колонка"], "Дата")
        self.assertEqual((з["tmean"]["колонка"], з["tmean"]["одиниця"]), ("Т сер (°C)", "°C"))
        self.assertEqual(з["precip"]["одиниця"], "мм")

    def test_шаблон_open_meteo(self):
        рядки = [["2024-06-01"] + ["20.0"] * 14, ["2024-06-02"] + ["21.0"] * 14]
        тека = tempfile.mkdtemp()
        try:
            CP.записати_csv(os.path.join(тека, "ф.csv"), 49.5, 30.5, 180, рядки)
            with open(os.path.join(тека, "ф.csv"), "rb") as ф:
                байти = ф.read()
        finally:
            shutil.rmtree(тека)
        р = ПС.розпізнати(байти, "ф.csv")
        self.assertTrue(р["шаблон_open_meteo"])
        self.assertEqual(set(р["зіставлення"]), {"date"} | set(ПС.ПОКАЗНИКИ))
        п = ПС.перевірити(байти, р["зіставлення"])
        self.assertEqual((п["діб"], п["бракує"]), (2, []))


class Перевірка(unittest.TestCase):
    def test_пропуск_дубль_і_покриття(self):
        _, з = зіставлення_чужого()
        п = ПС.перевірити(ЧУЖИЙ, з)
        self.assertEqual(п["діб"], 5)
        self.assertEqual(п["доби"]["2025-01-03"]["tmean"], None, "пропуск не дорівнює нулю")
        self.assertEqual(п["стани"]["2025-01-03"], "Пропуск")
        self.assertEqual(п["стани"]["2025-01-05"], "Дубль")
        self.assertEqual(п["доби"]["2025-01-05"]["tmean"], 1.4, "лишається перший рядок дати")
        self.assertEqual(п["якість"]["повторні_дати"], 1)
        self.assertEqual(п["доби"]["2025-01-01"]["tmean"], -2.4, "десяткова кома")
        self.assertIn("Сонячна радіація", [б["показник"] for б in п["бракує"]])
        self.assertEqual(п["стоп"], [])

    def test_часовий_пояс_у_зіставленні(self):
        """Сторінка шле пояс поруч із колонками — він не показник."""
        _, з = зіставлення_чужого()
        self.assertEqual(ПС.перевірити(ЧУЖИЙ, dict(з, _пояс="Europe/Kyiv"))["діб"], 5)

    def test_невідома_одиниця_і_перетворення(self):
        _, з = зіставлення_чужого()
        з["precip"] = dict(з["precip"], одиниця="бочки")
        self.assertTrue(ПС.перевірити(ЧУЖИЙ, з)["стоп"])
        з["precip"] = dict(з["precip"], одиниця="см")
        self.assertEqual(ПС.перевірити(ЧУЖИЙ, з)["доби"]["2025-01-02"]["precip"], 24.0)

    def test_недобовий_крок(self):
        байти = ("date,tmean\n" + "".join("2025-01-01 %02d:00,%d\n" % (г, г) for г in range(24))).encode()
        п = ПС.перевірити(байти, {"date": {"колонка": "date"}, "tmean": {"колонка": "tmean", "одиниця": "°C"}})
        self.assertTrue(any("не добовий" in с["що"] for с in п["стоп"]))


class Прийняття(unittest.TestCase):
    def setUp(self):
        self.к = tempfile.mkdtemp(prefix="ff_станція_")
        os.makedirs(os.path.join(self.к, "Г"))

    def tearDown(self):
        shutil.rmtree(self.к, ignore_errors=True)

    def test_прийняти_й_повторно_без_дублів(self):
        _, з = зіставлення_чужого()
        в = ПС.прийняти(self.к, "Г", ЧУЖИЙ, "погода.csv", з, "Станція на садибі", ["П1", "П2"])
        self.assertEqual((в["станція"], в["нових"], в["змінених"]), ("ВС_01", 5, 0))
        тека = ПС.тека(self.к, "Г")
        self.assertTrue(os.path.isfile(os.path.join(тека, "ВС_01.csv")))
        self.assertEqual(len(os.listdir(os.path.join(тека, "_джерела"))), 1)
        колонки, добове, _ = ПП.добовий_ряд(тека)
        self.assertEqual(колонки, list(CP.КОЛОНКИ))
        self.assertIsNone(добове["ВС_01"]["2025-01-03"][2], "пропуск лишився порожнім")
        с = ПС.станції(self.к, "Г")[0]
        self.assertEqual((с["назва"], с["з"], с["по"], с["поля"]), ("Станція на садибі", "2025-01-01", "2025-01-05", ["П1", "П2"]))
        # Той самий файл удруге: нових діб немає, станція та сама, оригінал один.
        п = ПС.перевірити(ЧУЖИЙ, з)
        self.assertEqual(ПС.майбутні_зміни(self.к, "Г", п, "ВС_01")["нових"], 0)
        в2 = ПС.прийняти(self.к, "Г", ЧУЖИЙ, "погода.csv", з, None, ["П1"], станція_ід="ВС_01")
        self.assertEqual((в2["нових"], в2["змінених"], в2["без_змін"], в2["діб"]), (0, 0, 5, 5))
        self.assertEqual(len(os.listdir(os.path.join(тека, "_джерела"))), 1)
        self.assertEqual(len(ПС.станції(self.к, "Г")), 1)

    def test_точка_сезону(self):
        станції = [{"ід": "ВС_01", "поля": ["П1"], "з": "2024-03-01", "по": "2024-10-31"}]
        self.assertEqual(ПС.точка_сезону(станції, "П1", datetime.date(2024, 4, 20), datetime.date(2024, 9, 1)), "ВС_01")
        self.assertIsNone(ПС.точка_сезону(станції, "П1", datetime.date(2023, 4, 20), datetime.date(2023, 9, 1)),
                          "сезон поза періодом станції — погодна зона")
        self.assertIsNone(ПС.точка_сезону(станції, "П2", datetime.date(2024, 4, 20), datetime.date(2024, 9, 1)))


class СезонЗіСтанції(unittest.TestCase):
    """Поле бере станцію на її період; показника, якого в станції немає, — «невідомо», а не 0."""

    def test_станція_в_розрахунку_сезону(self):
        к = tempfile.mkdtemp(prefix="ff_станція_сезон_")
        try:
            тека = ПС.тека(к, "Г")
            os.makedirs(тека)
            д0 = datetime.date(2024, 4, 1)
            зона = [[(д0 + datetime.timedelta(days=і)).isoformat()] + ["20.0", "10.0", "15.0", "2.0", "2.0", "0.0", "20.0",
                    "4.0", "10.0", "70", "8.0", "0.3", "14.0", "1.0"] for і in range(200)]
            CP.записати_csv(os.path.join(тека, "ПЗ_01.csv"), 49.5, 30.5, 180, зона)
            with open(os.path.join(тека, "метеоточки.json"), "w", encoding="utf-8") as ф:
                json.dump({"точки": [{"ід": "ПЗ_01", "поля": ["П1"]}]}, ф)
            станція = "дата,т_сер,опади\n" + "".join("%s,16,3\n" % (д0 + datetime.timedelta(days=і)).isoformat()
                                                     for і in range(200))
            р = ПС.розпізнати(станція.encode(), "с.csv")
            з = {"date": {"колонка": "дата"}, "tmean": {"колонка": "т_сер", "одиниця": "°C"},
                 "precip": {"колонка": "опади", "одиниця": "мм"}}
            self.assertTrue(р["колонки"])
            ПС.прийняти(к, "Г", станція.encode(), "с.csv", з, "Своя", ["П1"])
            параметри = os.path.join(к, "params")
            os.makedirs(параметри)
            with open(os.path.join(параметри, "культури_погода.json"), "w", encoding="utf-8") as ф:
                json.dump({"культури": [{"назва": "Соя", "gdd_база_C": 10}]}, ф)
            база = {"fields_all": [{"field_id": "П1", "метеоточка_id": "ПЗ_01"}],
                    "agronomy": [{"field_id": "П1", "рік": 2024, "культура": "Соя", "дата_посіву": "2024-05-01"}],
                    "yields_all": [{"field_id": "П1", "рік": 2024, "культура": "Соя", "дата_збирання": "2024-09-01"}]}
            сезон = ПП.обчислити(тека, база, КОРІНЬ_ПРОДУКТУ, параметри)["weather_season"][0]
            self.assertEqual(сезон["метеоточка_id"], "ВС_01")
            self.assertEqual(сезон["опади_сума_мм"], 3.0 * сезон["діб_у_вікні"])
            self.assertIsNone(сезон["ET0_сума_мм"], "ET₀ у станції немає — невідомо, не 0")
            self.assertIsNone(сезон["дефіцит_вологи_мм"])
            self.assertIsNone(сезон["радіація_сума_МДж"])
        finally:
            shutil.rmtree(к, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
