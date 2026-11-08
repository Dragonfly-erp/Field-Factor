# -*- coding: utf-8 -*-
"""Стан сезону поля — одне місце (СЕЗ-1) і Y0 без зашитого року (СЕЗ-2).

1. Чотири стани з даних: закритий · закритий вручну · відкритий · немає даних; урожай 0 без причини — не закриття.
2. «Закритий» — рівно те правило, за яким поле досі йшло в Планування (урожай N−1 записано).
3. Ручне закриття — пакет змін даних з причиною (ревізія, хто); «інше» — лише з поясненням; сезон, закритий
   урожаєм, вручну не закривається; урожай, внесений пізніше, робить сезон закритим.
4. Y0: при поточному 2026 класи всіх років — ті самі, що в закріпленому до СЕЗ-2 коді (дослівна копія нижче);
   поточний сезон — календарний рік або явна змінна середовища.
"""
import datetime
import importlib.util
import itertools
import os
import pathlib
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core import history, стан_сезону as СС, зміни_даних as ЗД, джерела_поля as ДП  # noqa: E402
from app.core.catalog import Картотека  # noqa: E402

_spec = importlib.util.spec_from_file_location("y0_для_стану", pathlib.Path(__file__).with_name("y0_factual_data_truth.py"))
y0 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(y0)
_СТАРИЙ_СЕЗОН = None


def setUpModule():
    # Синтетичні сезони нижче записано для поточного сезону 2026 (СЕЗ-2: поточний сезон не зашитий у код).
    global _СТАРИЙ_СЕЗОН
    _СТАРИЙ_СЕЗОН = os.environ.get(y0.CURRENT_SEASON_ENV)
    os.environ[y0.CURRENT_SEASON_ENV] = "2026"


def tearDownModule():
    if _СТАРИЙ_СЕЗОН is None:
        os.environ.pop(y0.CURRENT_SEASON_ENV, None)
    else:
        os.environ[y0.CURRENT_SEASON_ENV] = _СТАРИЙ_СЕЗОН


def y0_до_сез2(row):
    """Класифікатор Y0 до СЕЗ-2 (рік 2026 зашитий) — дослівно, для рівності класів."""
    warnings = []
    field, crop = row.get(y0.FIELD), row.get(y0.CROP)
    year = row.get(y0.YEAR)
    value = y0.number(row.get(y0.YIELD))
    harvested = bool(row.get(y0.HARVEST_DATE))
    if not field or not crop or not isinstance(year, int):
        return "UNKNOWN", ["missing_or_malformed_factual_identity_or_yield"]
    if row.get("documented_failure") or row.get("documented_zero_or_failure"):
        return "DOCUMENTED_ZERO_OR_FAILURE", ["explicit_documented_failure_evidence"]
    if year == 2026 and value is None and not harvested:
        return "UNFINISHED", ["current_season_null_without_final_harvest_evidence"]
    if value is None or value < 0:
        return "UNKNOWN", ["missing_or_malformed_factual_identity_or_yield"]
    if 2021 <= year <= 2025:
        if value > 0:
            if not harvested:
                warnings.append("historical_completed_value_has_no_harvest_date")
            return "COMPLETED", warnings
        return "UNKNOWN", ["historical_zero_has_no_documented_failure_evidence"]
    if year == 2026:
        if value > 0 and harvested:
            return "COMPLETED", warnings
        if value == 0 and not harvested:
            return "UNFINISHED", ["current_season_zero_without_final_harvest_evidence"]
        if value > 0:
            return "UNKNOWN", ["positive_current_season_value_without_harvest_evidence"]
        return "UNKNOWN", ["zero_current_season_has_harvest_date_without_failure_evidence"]
    if value > 0 and harvested:
        return "COMPLETED", warnings
    return "UNKNOWN", ["season_outside_declared_completed_history"]


class Y0БезЗашитогоРоку(unittest.TestCase):
    def test_класи_ті_самі_при_поточному_2026(self):
        for рік, урожай, дата, провал in itertools.product(
                range(2018, 2030), (None, 0, 31.5, -1, ""), (None, "2025-09-01"), (False, True)):
            р = {"field_id": "П", "культура": "К", "рік": рік, "врожайність_ц_га": урожай, "дата_збирання": дата,
                 **({"documented_failure": True} if провал else {})}
            self.assertEqual(y0.factual_status(р, current=2026), y0_до_сез2(р), р)
        self.assertEqual(y0.factual_status({"field_id": None, "культура": "К", "рік": 2026}, current=2026),
                         y0_до_сез2({"field_id": None, "культура": "К", "рік": 2026}))

    def test_поточний_сезон_календарний_або_явний(self):
        старе = os.environ.pop(y0.CURRENT_SEASON_ENV, None)
        self.addCleanup(lambda: os.environ.__setitem__(y0.CURRENT_SEASON_ENV, старе) if старе is not None
                        else os.environ.pop(y0.CURRENT_SEASON_ENV, None))
        self.assertEqual(y0.current_season(datetime.datetime(2027, 3, 1)), 2027)
        os.environ[y0.CURRENT_SEASON_ENV] = "2026"
        self.assertEqual(y0.current_season(datetime.datetime(2027, 3, 1)), 2026)

    def test_у_2027_відкритим_стає_2027(self):
        порожній = {"field_id": "П", "культура": "К", "врожайність_ц_га": None, "дата_збирання": None}
        self.assertEqual(y0.factual_status(dict(порожній, рік=2027), current=2027)[0], "UNFINISHED")
        self.assertEqual(y0.factual_status(dict(порожній, рік=2026, врожайність_ц_га=30), current=2027)[0], "COMPLETED")


class СтанСезону(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-сезон-")
        self.addCleanup(shutil.rmtree, self.корінь, True)
        self.г = "Тестове"
        self.к = Картотека(self.корінь)
        os.makedirs(os.path.join(self.корінь, self.г))
        записи = {
            "А": {"2025": {"культура": "Пшениця", "урожай_т_га": 6.1}, "2026": {"культура": "Ріпак", "урожай_т_га": 3.2, "збирання": "2026-07-18"}},
            "Б": {"2025": {"культура": "Соняшник", "урожай_т_га": 3.0}, "2026": {"культура": "Кукурудза"}},
            "В": {"2024": {"культура": "Ячмінь", "урожай_т_га": 5.0}},
            "Г": {"2025": {"культура": "Соя", "урожай_т_га": 2.5}, "2026": {"культура": "Пшениця", "рід": "план"}},
            "Д": {"2026": {"культура": "Горох", "урожай_т_га": 0}},
            "Е": {"2025": {"культура": "Ячмінь", "урожай_т_га": 5.5}, "2026": {"культура": "Соя", "урожай_т_га": 2.9}},
        }
        for поле, роки in записи.items():
            тека = os.path.join(self.корінь, self.г, поле)
            os.makedirs(тека)
            for рік, з in роки.items():
                history.записати(тека, "загальне", рік, з, джерело="тест")
        self.теки = {п: self.к.тека_поля(self.г, п) for п in записи}

    def стан(self, поле, сезон=2026):
        return СС.стан(self.теки[поле], сезон)["стан"]

    def test_чотири_стани(self):
        self.assertEqual(self.стан("А"), СС.ЗАКРИТИЙ)
        self.assertEqual(СС.стан(self.теки["А"], 2026)["урожай_т_га"], 3.2)
        self.assertEqual(self.стан("Б"), СС.ВІДКРИТИЙ)
        self.assertEqual(self.стан("В"), СС.НЕМАЄ_ДАНИХ)
        self.assertEqual(СС.стан(self.теки["В"], 2026)["останній_відомий_сезон"], 2024)
        self.assertEqual(self.стан("Г"), СС.ВІДКРИТИЙ)
        self.assertEqual(СС.стан(self.теки["Г"], 2026)["джерело_культури"], "план")
        self.assertEqual(self.стан("Д"), СС.ВІДКРИТИЙ, "урожай 0 без причини — не закриття")

    def test_закритий_рівно_як_допуск_у_планування(self):
        """Де урожай записано з датою збирання (як у всіх 45 полів пілота з урожаєм 2026), «закритий» — рівно старий
        допуск Планування; урожай поточного сезону без дати збирання — ще не закриття (одне правило з Y0)."""
        for поле, тека in self.теки.items():
            for сезон in (2024, 2025, 2026, 2027):
                if (поле, сезон) == ("Е", 2026):
                    continue
                врожаї, _ = ДП.з_історії(тека)
                допуск = any(str(р) == str(сезон) for (р, _c) in врожаї)
                self.assertEqual(СС.стан(тека, сезон)["стан"] == СС.ЗАКРИТИЙ, допуск, (поле, сезон))

    def test_урожай_без_дати_збирання_як_у_y0(self):
        с = СС.стан(self.теки["Е"], 2026)
        self.assertEqual((с["стан"], с["урожай_т_га"], с["урожай_без_дати_збирання"]), (СС.ВІДКРИТИЙ, 2.9, True))
        # Сезон завершеної історії — урожаю достатньо (Y0 COMPLETED з попередженням).
        self.assertEqual(СС.стан(self.теки["Е"], 2025)["стан"], СС.ЗАКРИТИЙ)
        os.environ[y0.CURRENT_SEASON_ENV] = "2027"
        try:
            self.assertEqual(СС.стан(self.теки["Е"], 2026)["стан"], СС.ЗАКРИТИЙ)
        finally:
            os.environ[y0.CURRENT_SEASON_ENV] = "2026"

    def test_лічба_господарства(self):
        с = СС.стан_господарства(self.к, self.г, 2026)
        self.assertEqual(с["лічба"], {СС.ЗАКРИТИЙ: 1, СС.ЗАКРИТИЙ_ВРУЧНУ: 0, СС.ВІДКРИТИЙ: 4, СС.НЕМАЄ_ДАНИХ: 1})
        self.assertEqual(sorted(с["чекають_закриття"]), ["Б", "Г", "Д", "Е"])
        self.assertEqual(с["не_заведено"], ["В"])

    def test_ручне_закриття_пакетом_змін(self):
        with self.assertRaises(СС.НеможливоЗакрити):
            СС.закрити_вручну(self.к, self.г, ["Б"], 2026, "інше")
        with self.assertRaises(СС.НеможливоЗакрити):
            СС.закрити_вручну(self.к, self.г, ["А"], 2026, "не_обліковано")
        with self.assertRaises(СС.НеможливоЗакрити):
            СС.закрити_вручну(self.к, self.г, ["Б"], 2026, "вигадана")
        ревізія = СС.закрити_вручну(self.к, self.г, ["Б", "В"], 2026, "разом_з_іншим", хто="агроном")
        self.assertEqual(ревізія["хто"], "агроном")
        self.assertEqual({з["поле"] for з in ревізія["зміни"]}, {"Б", "В"})
        с = СС.стан(self.теки["Б"], 2026)
        self.assertEqual((с["стан"], с["причина"], с["причина_назва"]),
                         (СС.ЗАКРИТИЙ_ВРУЧНУ, "разом_з_іншим", "зібрано разом з іншим полем"))
        self.assertEqual(self.стан("В"), СС.ЗАКРИТИЙ_ВРУЧНУ)
        # Те саме закриття вдруге нічого не змінює.
        self.assertIsNone(СС.закрити_вручну(self.к, self.г, ["Б"], 2026, "разом_з_іншим"))
        # Урожай, внесений пізніше, — сезон закритий; ручне закриття лишається в історії.
        пакет = ЗД.скласти(self.г, [ЗД.пропозиція("Б", self.теки["Б"], "загальне", 2026, {"урожай_т_га": 9.4, "збирання": "2026-08-01"})])
        ЗД.прийняти(os.path.join(self.корінь, self.г), пакет, хто="агроном")
        self.assertEqual(self.стан("Б"), СС.ЗАКРИТИЙ)
        self.assertEqual(history.блок(self.теки["Б"], "загальне")["роки"]["2026"][СС.КЛЮЧ_ПРИЧИНИ], "разом_з_іншим")
        # Скасування ручного закриття — новою ревізією: поле «В» знову без даних про сезон.
        ЗД.скасувати(os.path.join(self.корінь, self.г), ревізія["номер"], хто="агроном", причина="помилка")
        self.assertEqual(self.стан("В"), СС.НЕМАЄ_ДАНИХ)

    def test_запит_апі(self):
        в = СС.запит(self.к, {"господарство": self.г, "сезон": "2026"})
        self.assertTrue(в["є"])
        self.assertEqual(в["полів"], 6)
        for поганий in ("двадцять", "2026x", "99999"):
            self.assertTrue(СС.запит(self.к, {"господарство": self.г, "сезон": поганий}).get(СС.НЕДІЙСНИЙ_ЗАПИТ))
            self.assertTrue(СС.закрити_запит(self.к, {"господарство": self.г, "поле": "Б", "сезон": поганий,
                                                       "причина": "пар"}).get(СС.НЕДІЙСНИЙ_ЗАПИТ))
        в = СС.запит(self.к, {"господарство": self.г, "поле": "А", "сезон": "2026"})
        self.assertEqual(в["стан"], СС.ЗАКРИТИЙ)
        self.assertFalse(СС.запит(self.к, {"господарство": "_чуже"})["є"])
        в = СС.закрити_запит(self.к, {"господарство": self.г, "поле": "Д", "сезон": 2026, "причина": "загибель",
                                      "хто": "агроном"})
        self.assertTrue(в["є"], в)
        self.assertEqual(в["стан"][0]["стан"], СС.ЗАКРИТИЙ_ВРУЧНУ)
        self.assertFalse(СС.закрити_запит(self.к, {"господарство": self.г, "поле": "Б", "сезон": 2026,
                                                   "причина": "інше"})["є"])


if __name__ == "__main__":
    unittest.main()
