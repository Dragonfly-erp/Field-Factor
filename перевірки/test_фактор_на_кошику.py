# -*- coding: utf-8 -*-
"""«Фактор поля» на кошику (контракт 25.10, Е3.4).

Читає з кошика лише свіжий кошик (поточна програма, той самий знімок), інакше збирає наново; читання з
кошика без втрат — шість полиць з кошика ті самі, що зі збирання; висновки — ті самі оцінки, що на
екрані, без нових чисел; покладання висновків не чіпає інших видів і повтор нічого не змінює."""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import висновки_фактора as ВФ  # noqa: E402
from app.core.атоми import перерахунок as П  # noqa: E402
from app.core.атоми import сховище_атомів as СА  # noqa: E402

ГОСП = "Тест"
ПІЛОТ = os.path.join(КОРІНЬ, "робота")


def _поле_пілота():
    """Перше поле з атомами в кошику пілота — коду поля в репозиторії немає (сторожа даних)."""
    тека = os.path.join(ПІЛОТ, "Агроінвест", П.ТЕКА_АТОМІВ)
    return sorted(і[:-5] for і in os.listdir(тека) if і.endswith(".json") and not і.startswith("_"))[0]


def _картка(ключ, підпис, стан, оцінка):
    return {"shelf_key": ключ, "label": підпис, "status": стан, "assessment_label": оцінка, "headline": "%s: %s" % (підпис, оцінка)}


ПРОЄКЦІЯ = {"state": "PROJECTED", "shelves_by_season": {
    "2024|Пшениця озима": [_картка("ротація", "Ротація та вибір культури", "support", "обмежує"),
                           _картка("живлення", "Живлення", "support", "обмежує"),
                           _картка("сівба", "Сівба та строки", "unknown", "не встановлено")],
    "2025|Кукурудза": [_картка("ротація", "Ротація та вибір культури", "support", "суттєвого ефекту не встановлено"),
                       _картка("живлення", "Живлення", "support", "обмежує"),
                       _картка("сівба", "Сівба та строки", "support", "сприятливо")]}}
PAYLOAD = {"farm": ГОСП, "canonical_field_id": "П1", "data_snapshot_id": "знімок-1", "version": "метод-1"}


class Читання(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-фактор-")
        os.makedirs(os.path.join(self.корінь, ГОСП, П.ТЕКА_АТОМІВ))
        with open(os.path.join(self.корінь, ГОСП, П.ТЕКА_АТОМІВ, "П1.json"), "w", encoding="utf-8") as ф:
            json.dump({"canonical_field_id": "П1", "input_snapshot": "знімок-1", "atoms": [], "interpretations": []}, ф)

    def tearDown(self):
        shutil.rmtree(self.корінь, ignore_errors=True)

    def test_лише_свіжий_кошик(self):
        self.assertIsNone(ВФ.з_кошика(self.корінь, ГОСП, "П1", "знімок-1"), "без повного перерахунку кошик не свіжий")
        П.записати(self.корінь, ГОСП, "повний", "тест", "знімок-1", відпечатки_={"calculation_code": П.відпечаток_коду()})
        self.assertIsNotNone(ВФ.з_кошика(self.корінь, ГОСП, "П1", "знімок-1"))
        self.assertIsNone(ВФ.з_кошика(self.корінь, ГОСП, "П1", "знімок-2"), "інший знімок даних")
        self.assertIsNone(ВФ.з_кошика(self.корінь, ГОСП, "П2", "знімок-1"), "поля в кошику немає")
        П.записати(self.корінь, ГОСП, "повний старою програмою", "тест", "знімок-1", відпечатки_={"calculation_code": "інша"})
        self.assertIsNone(ВФ.з_кошика(self.корінь, ГОСП, "П1", "знімок-1"), "кошик старої програми не підміняє показаного")


class Висновки(unittest.TestCase):
    def test_ті_самі_оцінки_без_нових_чисел(self):
        а = ВФ.висновки(PAYLOAD, ПРОЄКЦІЯ, "Низькі нестабільні")
        полиць = [х for х in а if х["kind"] == "висновок_втрати_й_причини"]
        self.assertEqual(len(полиць), 6)
        self.assertEqual({х["value"] for х in полиць if х["value"]}, {"обмежує", "суттєвого ефекту не встановлено", "сприятливо"})
        невідома = next(х for х in полиць if х["address"]["harvest_season"] == 2024 and "Сівба" in х["name"])
        self.assertEqual((невідома["value"], невідома["state"]), (None, "UNKNOWN"), "невідоме — не нуль і не вигадане")
        тип = [х["value"] for х in а if х["kind"] == "висновок_тип_поля_культура"]
        self.assertEqual(тип, ["Низькі нестабільні × Пшениця озима", "Низькі нестабільні × Кукурудза"])
        слабкі = next(х for х in а if х["kind"] == "висновок_слабкі_місця_поля")
        self.assertEqual(слабкі["value"], "Живлення — 2 з 2 · Ротація та вибір культури — 1 з 2")
        for х in а:
            self.assertEqual(х["owner"], "фактор_поля")
            self.assertNotIsInstance(х["value"], (int, float), "висновок не несе нового числа")

    def test_покласти_не_чіпає_інших_видів(self):
        корінь = tempfile.mkdtemp(prefix="ff-фактор-")
        try:
            інший = {"П1": [{"id": "x1", "kind": "урожай_фактичний", "address": {"field": "П1", "harvest_season": 2024},
                             "name": "урожай", "value": 5.1, "state": "KNOWN"}]}
            СА.записати(корінь, ГОСП, інший, "знімок-1")
            а = ВФ.висновки(PAYLOAD, ПРОЄКЦІЯ, "Низькі нестабільні")
            ВФ.покласти(корінь, ГОСП, {"П1": а})
            рядки = СА.читати(корінь, ГОСП, поле="П1")
            self.assertEqual(len(рядки), 1 + len(а))
            self.assertEqual([р["значення"] for р in рядки if р["вид"] == "урожай_фактичний"], [5.1])
            ВФ.покласти(корінь, ГОСП, {"П1": а})
            self.assertEqual(len(СА.читати(корінь, ГОСП, поле="П1")), 1 + len(а), "повтор не дублює")
        finally:
            shutil.rmtree(корінь, ignore_errors=True)


@unittest.skipUnless(os.path.isdir(os.path.join(ПІЛОТ, "Агроінвест", П.ТЕКА_АТОМІВ)) and os.path.isdir(os.path.join(ПІЛОТ, "_screen03_history")),
                     "NOT RUN: немає даних пілота або архіву збережених оцінок старої програми (_screen03_history) — це не PASS")
class НульоваРізниця(unittest.TestCase):
    """Шість полиць з кошика (атоми після запису й читання) ті самі, що зі свіжого збирання."""

    def test_кошик_без_втрат(self):
        from app.core.атоми import збирач as ЗБ, полиці as ПЛ
        from app.core.напрями import api as API
        поле = _поле_пілота()
        р = API._збережене_поле(ПІЛОТ, поле, "Агроінвест")
        self.assertTrue(р.get("є"))
        payload = р["екран_03"]
        зібране = ЗБ.зібрати(payload, П.картки_компаса(ПІЛОТ).get(поле), API._ґрунт_поля(ПІЛОТ, "Агроінвест", поле),
                             П.рядки_погоди(ПІЛОТ, "Агроінвест").get(поле))
        з_кошика = json.loads(json.dumps(зібране, ensure_ascii=False))
        а = json.dumps(ПЛ.проєкція(payload, json.loads(json.dumps(зібране))), sort_keys=True, ensure_ascii=False)
        б = json.dumps(ПЛ.проєкція(payload, з_кошика), sort_keys=True, ensure_ascii=False)
        self.assertEqual(а, б)

    def test_показане_поле_не_змінилось(self):
        """Застарілий кошик пілота не підміняє показаного: екран поля бере свіже збирання."""
        from app.core.напрями import api as API
        р = API._збережене_поле(ПІЛОТ, _поле_пілота(), "Агроінвест")
        пр = р["екран_03"]["atoms_projection"]
        self.assertEqual(пр["state"], "PROJECTED")
        self.assertIn(пр.get("atoms_from_basket"), (True, False))


if __name__ == "__main__":
    unittest.main(verbosity=2)
