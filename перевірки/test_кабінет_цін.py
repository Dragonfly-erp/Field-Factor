# -*- coding: utf-8 -*-
"""Кабінет консультанта · ціни господарства ДО першого звіту.

ЩО СТЕРЕЖЕТЬСЯ. Щойно заведене господарство мусить мати право внести свої
ціни відразу: ознака «компас» у паспорті означає «аналітичний звіт
зібрано», і для розрахункових запитів екрана 03 вона потрібна, а для
довідника цін — ні. Дві різні готовності не мають права бути однією.

Усе на синтетичних фікстурах у тимчасовій теці: приватного знімка ці
перевірки не потребують.
"""
import json
import pathlib
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core.напрями import api as API  # noqa: E402
from app.core.напрями import гроші as ГР  # noqa: E402
from app.core.напрями import ціни as Ц  # noqa: E402

КУЛЬТУРА = "Пшениця озима"
НОВЕ = "НОВЕ-ГОСП"
СУСІД = "СУСІД-ГОСП"


class Кабінет(unittest.TestCase):

    def setUp(self):
        self.корінь = pathlib.Path(tempfile.mkdtemp(prefix="ff_кабінет_"))
        # ДВА господарства з паспортами й БЕЗ ознаки «компас».
        for farm, назва in ((НОВЕ, "Нове господарство"),
                            (СУСІД, "Сусіднє господарство")):
            тека = self.корінь / farm
            тека.mkdir(parents=True)
            (тека / "господарство.json").write_text(
                json.dumps({"назва": назва, "заведено": "2026-10-09"},
                           ensure_ascii=False), encoding="utf-8")
        # Тека без паспорта — господарством не є.
        (self.корінь / "БЕЗ-ПАСПОРТА").mkdir()
        # Службова тека — поза переліком за побудовою.
        (self.корінь / "_службова").mkdir()
        API.скинути_кеш()

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)
        API.скинути_кеш()

    def ціна(self, farm=НОВЕ, грн=7200, дата="2026-10-09", **зміни):
        запит = {"господарство": farm, "культура": КУЛЬТУРА,
                 "ціна_грн_т": грн, "дата": дата,
                 "джерело": "контракт нового господарства",
                 "базис": "EXW господарство", "пдв": Ц.БЕЗ_ПДВ,
                 "клас": Ц.ОРІЄНТИР_ГОСПОДАРСТВА, "активна": True}
        запит.update(зміни)
        return запит

    # ── тожсамість ────────────────────────────────────────────────────────
    def test_господарство_без_компаса_існує_для_кабінету(self):
        г = API.господарство_картотеки(str(self.корінь), НОВЕ)
        self.assertIsNotNone(г)
        self.assertEqual(г["ключ"], НОВЕ)
        self.assertEqual(г["назва"], "Нове господарство")
        self.assertFalse(г["має_звіт"])

    def test_розрахунковий_шлях_усе_ще_вимагає_звіту(self):
        """РЕГРЕСІЯ наопак: екран 03 без звіту й далі не рахує."""
        self.assertIsNone(API._господарство(str(self.корінь), НОВЕ))

    def test_тека_без_паспорта_не_господарство(self):
        self.assertIsNone(API.господарство_картотеки(str(self.корінь),
                                                     "БЕЗ-ПАСПОРТА"))

    def test_службова_тека_не_господарство(self):
        self.assertIsNone(API.господарство_картотеки(str(self.корінь),
                                                     "_службова"))

    def test_вигадане_господарство_відхиляється(self):
        for ключ in ("НЕМА-ТАКОГО", "", None, "   "):
            self.assertIsNone(
                API.господарство_картотеки(str(self.корінь), ключ), ключ)

    def test_вихід_із_картотеки_неможливий(self):
        for ключ in ("..", "../Агроінвест", "НОВЕ-ГОСП/..", "/etc",
                     "C:\\\\WORK", "НОВЕ-ГОСП\\\\..", "./НОВЕ-ГОСП"):
            self.assertIsNone(
                API.господарство_картотеки(str(self.корінь), ключ), ключ)

    # ── GET ───────────────────────────────────────────────────────────────
    def test_get_цін_працює_без_звіту_і_спершу_порожній(self):
        відповідь = API.ціни(str(self.корінь), НОВЕ)
        self.assertTrue(відповідь["є"])
        self.assertEqual(відповідь["стан"], "READ")
        self.assertEqual(відповідь["ціни"], [])
        self.assertEqual(відповідь["активні"], {})
        self.assertEqual(відповідь["ревізій"], 0)
        self.assertFalse(відповідь["має_звіт"])
        self.assertTrue(відповідь["ціни_не_потребують_звіту"])
        self.assertTrue(відповідь["контракт"])

    def test_get_невідомого_господарства_відмовляє(self):
        відповідь = API.ціни(str(self.корінь), "НЕМА-ТАКОГО")
        self.assertFalse(відповідь["є"])
        self.assertEqual(відповідь["стан"], "NO_SUCH_FARM")
        self.assertIn("картотеці немає", відповідь["чому"])

    # ── POST ──────────────────────────────────────────────────────────────
    def test_post_ціни_без_звіту_проходить(self):
        о = API.записати_ціну(str(self.корінь), self.ціна(), НОВЕ)
        self.assertTrue(о["гаразд"], о)
        self.assertEqual(о["стан"], "WRITTEN")
        self.assertEqual(о["господарство"], НОВЕ)
        self.assertFalse(о["має_звіт"])
        self.assertEqual(о["ревізія"], 1)

    def test_get_повертає_збережену_активну_ціну_й_ревізію(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        відповідь = API.ціни(str(self.корінь), НОВЕ)
        self.assertEqual(len(відповідь["ціни"]), 1)
        рядок = відповідь["ціни"][0]
        self.assertEqual(рядок["price_uah_t"], 7200)
        self.assertEqual(рядок["crop"], КУЛЬТУРА)
        self.assertEqual(рядок["farm"], НОВЕ)
        self.assertEqual(рядок["price_class"], Ц.ОРІЄНТИР_ГОСПОДАРСТВА)
        self.assertFalse(рядок["is_an_actual_farm_sale"])
        self.assertEqual(відповідь["активні"][КУЛЬТУРА]["state"], "ACTIVE")
        self.assertEqual(відповідь["ревізій"], 1)
        self.assertTrue(відповідь["історія"])
        self.assertTrue(відповідь["історія"][-1]["price_changes"])

    def test_перевірка_показує_було_стане_й_нічого_не_пише(self):
        # Ціни в тому самому порядку, що й інші форми прийому: перевірка → «було → стане» → запис.
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        о = API.записати_ціну(str(self.корінь), self.ціна(грн=8300, лише_показати=True), НОВЕ)
        self.assertTrue(о["гаразд"], о)
        self.assertEqual(о["стан"], "PREVIEW")
        self.assertEqual(о["було"]["price_uah_t"], 7200)
        self.assertEqual(о["стане"]["price_uah_t"], 8300)
        відповідь = API.ціни(str(self.корінь), НОВЕ)
        self.assertEqual(відповідь["ревізій"], 1, "перевірка не пише ревізії")
        self.assertEqual([р["price_uah_t"] for р in відповідь["ціни"]], [7200])
        неповна = API.записати_ціну(str(self.корінь), self.ціна(джерело="", лише_показати=True), НОВЕ)
        self.assertFalse(неповна["гаразд"])
        self.assertIn("джерело", неповна["бракує"])

    def test_правка_зберігає_історію_значень(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        API.записати_ціну(str(self.корінь), self.ціна(грн=8300), НОВЕ)
        відповідь = API.ціни(str(self.корінь), НОВЕ)
        зміни = відповідь["зміни_цін"]
        переоцінка = [з for з in зміни if з["change"] == "REPRICED"]
        self.assertTrue(переоцінка)
        self.assertEqual(переоцінка[-1]["old"]["price_uah_t"], 7200)
        self.assertEqual(переоцінка[-1]["new"]["price_uah_t"], 8300)

    def test_відмова_до_запису_працює_й_тут(self):
        о = API.записати_ціну(str(self.корінь),
                              self.ціна(грн=-5, дата="2026-02-31"), НОВЕ)
        self.assertFalse(о["гаразд"])
        self.assertEqual(о["стан"], "INVALID_PRICE_RECORD")
        self.assertTrue(о["нічого_не_записано"])
        self.assertEqual(API.ціни(str(self.корінь), НОВЕ)["ціни"], [])

    # ── ізоляція двох господарств ─────────────────────────────────────────
    def test_сусід_не_читає_чужої_ціни(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        сусідні = API.ціни(str(self.корінь), СУСІД)
        self.assertTrue(сусідні["є"])
        self.assertEqual(сусідні["ціни"], [])
        self.assertEqual(сусідні["активні"], {})

    def test_сусід_не_перезаписує_чужої_ціни(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        API.записати_ціну(str(self.корінь),
                          self.ціна(farm=СУСІД, грн=9900), СУСІД)
        своє = API.ціни(str(self.корінь), НОВЕ)["ціни"]
        чуже = API.ціни(str(self.корінь), СУСІД)["ціни"]
        self.assertEqual(своє[0]["price_uah_t"], 7200)
        self.assertEqual(чуже[0]["price_uah_t"], 9900)
        self.assertEqual(своє[0]["farm"], НОВЕ)
        self.assertEqual(чуже[0]["farm"], СУСІД)

    def test_запит_на_чуже_господарство_не_пише_в_своє(self):
        """Ключ у тілі не має права перебити ключ запиту."""
        о = API.записати_ціну(str(self.корінь),
                              self.ціна(farm=СУСІД, грн=1234), НОВЕ)
        self.assertTrue(о["гаразд"])
        self.assertEqual(о["господарство"], НОВЕ)
        self.assertEqual(API.ціни(str(self.корінь), СУСІД)["ціни"], [])
        self.assertEqual(
            API.ціни(str(self.корінь), НОВЕ)["ціни"][0]["farm"], НОВЕ)

    def test_носій_лежить_у_теці_свого_господарства(self):
        API.записати_ціну(str(self.корінь), self.ціна(), НОВЕ)
        ш = pathlib.Path(Ц.шлях(self.корінь, НОВЕ))
        self.assertTrue(ш.exists())
        self.assertEqual(ш.parent.name, НОВЕ)
        self.assertFalse(pathlib.Path(Ц.шлях(self.корінь, СУСІД)).exists())

    def test_ціна_нового_господарства_проходить_ворота(self):
        API.записати_ціну(str(self.корінь), self.ціна(грн=7200), НОВЕ)
        таблиця, провенанс = ГР.прочитати_ціни(str(self.корінь), НОВЕ)
        self.assertEqual(провенанс["source_kind"], "farm_price_authority")
        self.assertTrue(провенанс["farm_ownership_established"])
        ворота = ГР.ворота_ціни(таблиця[КУЛЬТУРА], КУЛЬТУРА)
        self.assertTrue(ворота["eligible"])
        self.assertEqual(ворота["farm"], НОВЕ)

    def test_правка_скидає_кеш_лише_свого_господарства(self):
        with API._ЗАМОК:
            API._КЕШ[(str(self.корінь), НОВЕ, "f1")] = {"farm": НОВЕ}
            API._КЕШ[(str(self.корінь), СУСІД, "f2")] = {"farm": СУСІД}
        о = API.записати_ціну(str(self.корінь), self.ціна(грн=7300), НОВЕ)
        self.assertEqual(о["кеш_скинуто"]["scope"], "FARM")
        self.assertEqual(о["кеш_скинуто"]["entries_dropped"], 1)
        with API._ЗАМОК:
            self.assertEqual([к[1] for к in API._КЕШ], [СУСІД])

    # ── екран 03 без звіту ────────────────────────────────────────────────
    def test_екран_03_каже_що_не_готовий(self):
        стан, вантаж = API.когорта(str(self.корінь), НОВЕ)
        self.assertIsNone(вантаж)
        self.assertEqual(стан, "NO_REPORT_FOR_THIS_FARM")
        поле = API.поле(str(self.корінь), "будь-яке", НОВЕ)
        self.assertFalse(поле["є"])
        self.assertEqual(поле["стан"], "NO_REPORT_FOR_THIS_FARM")
        зведення = API.зведення(str(self.корінь), НОВЕ)
        self.assertFalse(зведення["є"])
        self.assertEqual(зведення["стан"], "NO_REPORT_FOR_THIS_FARM")

    def test_ціни_працюють_попри_ненадійність_екрана(self):
        """Головне: одна готовність не блокує іншої."""
        self.assertEqual(API.когорта(str(self.корінь), НОВЕ)[0],
                         "NO_REPORT_FOR_THIS_FARM")
        о = API.записати_ціну(str(self.корінь), self.ціна(), НОВЕ)
        self.assertTrue(о["гаразд"])
        self.assertEqual(len(API.ціни(str(self.корінь), НОВЕ)["ціни"]), 1)


# ── ТОЖСАМІСТЬ ГОСПОДАРСТВА НЕ ЗАЛЕЖИТЬ ВІД ОС ────────────────────────────

class ТожсамістьПозаОС(unittest.TestCase):
    """Кабінет мусить відкриватись не лише на Windows.

    ЧОМУ ЦЕЙ КЛАС ІСНУЄ. У перевірці ключа стояло
    `(os.path.altsep or "") in ключ`. На POSIX `os.path.altsep` дорівнює
    None, тому вираз зводився до `"" in ключ` — правдивого для КОЖНОГО
    рядка. Отже `господарство_картотеки` повертала None завжди, і GET та
    PUT `/api/ціни-господарства` відповідали `NO_SUCH_FARM` на будь-яке
    господарство на всьому, що не Windows. Дефект був невидимий саме там,
    де продукт перевіряли: на Windows `altsep` дорівнює "/".

    Тому цей клас НЕ залежить від поточної ОС: він підміняє обидва
    роздільники й вимагає, щоб тожсамість трималась в обох світах, а
    ключ-шлях і далі відхилявся.
    """

    def setUp(self):
        self.тека = tempfile.mkdtemp()
        self.корінь = pathlib.Path(self.тека)
        (self.корінь / НОВЕ).mkdir()
        (self.корінь / НОВЕ / "господарство.json").write_text(
            json.dumps({"ключ": НОВЕ, "назва": "Нове"}, ensure_ascii=False),
            encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.тека, ignore_errors=True)

    ПОСІКС = ("/", None)          # altsep=None — тут і був дефект
    ВІНДОВС = ("\\", "/")

    def test_posix_без_altsep_не_відкидає_імені(self):
        self.assertTrue(API.ключ_це_імʼя(НОВЕ, *self.ПОСІКС),
                        "на POSIX altsep=None не має відкидати ключ-імʼя")

    def test_windows_із_altsep_не_відкидає_імені(self):
        self.assertTrue(API.ключ_це_імʼя(НОВЕ, *self.ВІНДОВС))

    def test_ключ_шляхом_відхиляється_в_обох_світах(self):
        """Правило не ослаблене: шлях ключем не стає в жодному світі."""
        for світ in (self.ПОСІКС, self.ВІНДОВС):
            for поганий in ("а/б", "а\\б", ".таємне", "_службове", "", "  "):
                self.assertFalse(
                    API.ключ_це_імʼя(поганий, *світ),
                    "ключ %r пройшов при sep=%r" % (поганий, світ[0]))

    def test_резольвер_і_далі_відхиляє_вихід_із_картотеки(self):
        """`..` і шляхи не доходять до господарства жодним шляхом."""
        for поганий in ("..", "../чуже", "а/б", ".таємне", "_службове"):
            self.assertIsNone(
                API.господарство_картотеки(str(self.корінь), поганий),
                поганий)

    def test_кабінет_відкривається_на_цій_ос(self):
        """Поведінково, без підміни: тут і зараз кабінет мусить працювати."""
        відповідь = API.ціни(str(self.корінь), НОВЕ)
        self.assertTrue(відповідь["є"], відповідь)
        self.assertEqual(відповідь["стан"], "READ")
        self.assertEqual(відповідь["господарство"], НОВЕ)


if __name__ == "__main__":
    unittest.main(verbosity=2)
