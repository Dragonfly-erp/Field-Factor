# -*- coding: utf-8 -*-
"""Д.6 · один маскований номер поля на всю програму (ЯК-14, ПП-09).

Правило `CLAUDE.md`: маскований номер = позиція поля в `fields_all.json`, від 1. Тут доводиться, що:

* функція одна (`app/core/маска_поля.py`) і всі колишні носії другого правила («позиція у
  відсортованому переліку кодів») читають її — екран 03, API за маскою, причини P1/P2, грошовий пакет
  еталона, модель поля, номери бази;
* посилання API «поле бази №N» веде на те саме поле, що «поле №N бази» в документах;
* перебудова реєстру з картотеки не зсуває номерів: нові поля — лише в кінець;
* з приватним коренем (`FF_PRIVATE_ROOT`) — сім еталонів плану на базі пілота ведуть через усі
  шляхи на ті самі поля. Без приватних даних ця частина — skip, не PASS.

Реєстри тут вигадані й навмисно НЕ відсортовані: на відсортованому реєстрі два правила збігаються, і
регресія сховалася б.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import sys
import tempfile
import types
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]
if str(КОРІНЬ) not in sys.path:
    sys.path.insert(0, str(КОРІНЬ))

from app.core import маска_поля as МП  # noqa: E402

# Не відсортовано: за кодами порядок був би A, B, C, D.
РЕЄСТР = [{"field_id": "Ф-C"}, {"field_id": "Ф-A"}, {"field_id": "Ф-D"}, {"field_id": "Ф-B"}]
ЕТАЛОНИ = (63, 125, 56, 68, 70, 47, 82)


def _модуль(імʼя, відносний):
    spec = importlib.util.spec_from_file_location(імʼя, КОРІНЬ / відносний)
    м = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(м)
    return м


def _контекст(рядки):
    from app.core.еталон import реєстр_полів as ЕРП
    return types.SimpleNamespace(поля=ЕРП.побудувати(рядки, "господарство-тест"))


class ОднаФункція(unittest.TestCase):

    def test_позиція_у_файлі_від_одиниці(self):
        self.assertEqual(МП.номери(РЕЄСТР), {"Ф-C": 1, "Ф-A": 2, "Ф-D": 3, "Ф-B": 4})

    def test_упорядкований_перелік_кодів_дає_те_саме(self):
        self.assertEqual(МП.номери([р["field_id"] for р in РЕЄСТР]), МП.номери(РЕЄСТР))
        self.assertEqual(МП.номери(_контекст(РЕЄСТР).поля), МП.номери(РЕЄСТР))

    def test_рядок_без_коду_займає_позицію_але_номера_не_має(self):
        н = МП.номери([{"field_id": "Ф-C"}, {"field_id": ""}, 7, {"field_id": "Ф-A"}])
        self.assertEqual(н, {"Ф-C": 1, "Ф-A": 4})

    def test_два_рядки_на_один_код_не_зливаються(self):
        with self.assertRaises(МП.ПомилкаРеєстру):
            МП.номери([{"field_id": "Ф-A"}, {"field_id": "Ф-A"}])

    def test_обернене(self):
        self.assertEqual(МП.поля_за_номером(РЕЄСТР)[2], "Ф-A")

    def test_підписи(self):
        self.assertEqual(МП.підпис(63), "поле №63 бази")
        self.assertEqual(МП.підпис(63, МП.ПІДПИС_МАСКИ), "поле бази №63")
        self.assertEqual(МП.підписи(РЕЄСТР)["Ф-A"], "поле бази №2")
        for погане in (0, -1, True, "3", 2.0):
            with self.assertRaises(ValueError):
                МП.підпис(погане)


class СтійкістьДоНовихПолів(unittest.TestCase):
    """ПП-09: номер закріплюється за полем при першій появі; нові — в кінець."""

    def test_перший_збір_як_є(self):
        нові = [{"field_id": к} for к in ("Ф-A", "Ф-B")]
        self.assertEqual(МП.закріпити_порядок(нові, None), нові)

    def test_нове_поле_в_кінець_старі_номери_ті_самі(self):
        попередні = [{"field_id": к} for к in ("Ф-B", "Ф-D")]
        # картотека віддає за ключем: нове «Ф-A» стало б першим і зсунуло всіх
        нові = [{"field_id": к, "площа_га": 1} for к in ("Ф-A", "Ф-B", "Ф-D")]
        вийшло = МП.закріпити_порядок(нові, попередні)
        self.assertEqual([р["field_id"] for р in вийшло], ["Ф-B", "Ф-D", "Ф-A"])
        self.assertEqual(МП.зсунуті_номери(попередні, вийшло), {})
        # рядок — свіжий (оновлені атрибути), позиція — стара
        self.assertEqual(вийшло[0]["площа_га"], 1)

    def test_поле_що_випало_назване(self):
        попередні = [{"field_id": к} for к in ("Ф-B", "Ф-X", "Ф-D")]
        нові = [{"field_id": к} for к in ("Ф-B", "Ф-D")]
        вийшло = МП.закріпити_порядок(нові, попередні)
        self.assertEqual(МП.зсунуті_номери(попередні, вийшло), {"Ф-X": (2, None), "Ф-D": (3, 2)})

    def test_реєстр_картотеки_зберігає_попередній_порядок(self):
        from app.core import реєстр_полів as РП
        старе = РП._рядки_картотеки
        try:
            РП._рядки_картотеки = lambda *а, **к: [{"field_id": к} for к in ("Ф-A", "Ф-B", "Ф-C")]
            вийшло = РП.рядки(None, "г", None, попередні=[{"field_id": "Ф-C"}, {"field_id": "Ф-B"}])
        finally:
            РП._рядки_картотеки = старе
        self.assertEqual([р["field_id"] for р in вийшло], ["Ф-C", "Ф-B", "Ф-A"])


class УсіНосіїЧитаютьОдинНомер(unittest.TestCase):
    """Колишнє друге правило (відсортовані коди) не живе ніде."""

    @classmethod
    def setUpClass(cls):
        cls.контекст = _контекст(РЕЄСТР)
        cls.очікувано = МП.номери(РЕЄСТР)
        cls.тека = tempfile.mkdtemp(prefix="ff_маска_")
        база = os.path.join(cls.тека, "_АІК_база", "проміжне")
        os.makedirs(база)
        with open(os.path.join(база, "fields_all.json"), "w", encoding="utf-8") as ф:
            json.dump(РЕЄСТР, ф, ensure_ascii=False)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.тека, ignore_errors=True)

    def test_екран_03_і_маска_api(self):
        н03 = _модуль("ff_т_н03", "app/core/рушій/напрями_екрана_03.py")
        маски = н03.маски(self.контекст)
        self.assertEqual(маски, {к: "поле бази №%d" % н for к, н in self.очікувано.items()})
        from app.core.напрями import api
        вантаж = {"by_private_id": {к: {} for к in маски}, "by_mask": {в: к for к, в in маски.items()},
                  "farm": "господарство-тест"}
        for код, номер in self.очікувано.items():
            знайдено, спосіб = api.розвʼязати(вантаж, "поле бази №%d" % номер)
            self.assertEqual((знайдено, спосіб), (код, "MASKED_REGISTRY_POSITION"))

    def test_причини_p1_і_p2(self):
        p2 = _модуль("ff_т_p2", "app/core/рушій/атрибуція_p2.py")
        p1 = _модуль("ff_т_p1", "перевірки/причини_p1.py")
        self.assertEqual(p2.маскована_нумерація(self.контекст), self.очікувано)
        self.assertEqual(p1.маскована_нумерація(self.контекст), self.очікувано)

    def test_еталон_03a(self):
        е = _модуль("ff_т_е03a", "app/core/рушій/еталон_03a.py")
        self.assertEqual(е.номери_приватно(self.контекст), self.очікувано)
        self.assertEqual(е.маскована_нумерація(self.тека), self.очікувано)

    def test_номери_бази_і_модель_поля(self):
        from app.core.напрями import дані as НД
        from app.core import модель_поля
        self.assertEqual(НД.номери_бази(self.тека), self.очікувано)
        self.assertEqual(МП.номери_бази(self.тека), self.очікувано)
        self.assertEqual(модель_поля.ключі_полів(self.тека), {н: к for к, н in self.очікувано.items()})

    def test_немає_реєстру_немає_номерів(self):
        порожня = tempfile.mkdtemp(prefix="ff_маска_порожня_")
        try:
            self.assertEqual(МП.номери_бази(порожня), {})
        finally:
            shutil.rmtree(порожня, ignore_errors=True)


@unittest.skipUnless(os.environ.get("FF_PRIVATE_ROOT"), "немає FF_PRIVATE_ROOT — приватна звірка NOT RUN")
class СімЕталонівНаПілоті(unittest.TestCase):
    """№63, 125, 56, 68, 70, 47, 82 — через усі шляхи на те саме поле бази пілота."""

    def test_еталони_ведуть_на_ті_самі_поля(self):
        приватний = pathlib.Path(os.environ["FF_PRIVATE_ROOT"])
        # Бази з реєстром: власні бази господарств і спільна; назв господарств у Git немає.
        корені = [ш.parents[2] for ш in sorted(приватний.glob("*/_АІК_база/проміжне/fields_all.json"))]
        корені += [приватний] if (приватний / МП.РЕЄСТР).is_file() else []
        корені = [к for к in корені if len(МП.прочитати_реєстр(str(к))) >= max(ЕТАЛОНИ)]
        if not корені:
            self.skipTest("немає реєстру пілота — NOT RUN")
        for корінь in корені:
            with self.subTest(база=корені.index(корінь) + 1):
                self._звірити(str(корінь))

    def _звірити(self, корінь):
        рядки = МП.прочитати_реєстр(корінь)
        номери = МП.номери_бази(корінь)
        за_номером = МП.поля_за_номером(рядки)
        контекст = _контекст(рядки)
        н03 = _модуль("ff_т_н03_пілот", "app/core/рушій/напрями_екрана_03.py")
        маски = н03.маски(контекст)
        from app.core.напрями import дані as НД
        from app.core import модель_поля
        ключі = модель_поля.ключі_полів(корінь)
        for н in ЕТАЛОНИ:
            код = за_номером[н]
            self.assertEqual(номери[код], н)
            self.assertEqual(маски[код], "поле бази №%d" % н)
            self.assertEqual(ключі[н], код)
            self.assertEqual(НД.номери_бази(корінь)[код], н)


if __name__ == "__main__":
    unittest.main()
