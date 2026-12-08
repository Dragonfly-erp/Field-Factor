# -*- coding: utf-8 -*-
"""Тест дослідного стенду AI (етап Е5) без грошей: підставна модель замість постачальника.

Перевіряє на штучному господарстві: (1) маскування — справжні назви поля, сусіднього поля, місця й господарства
не йдуть у запит, а виклик інструмента з маскою «Поле-А» доходить до справжнього поля; сторож зупиняє витік;
(2) цикл — виклики інструментів через реєстр з «ВИК-…», «finish_research» → примусова здача, перевірка схемою;
(3) програмна перевірка походження чисел — число з виклику підтверджено, вигаданий ВИК і чуже число знайдено;
(4) рецензент — окремий виклик без міркувань аналітика; (5) ліміт $3 — дорога модель зупиняє розбір з причиною;
(6) журнал JSONL — рядок на кожен виклик моделі й інструмента.
"""
import json
import os
import pathlib
import sys
import tempfile
import unittest

КОРІНЬ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(КОРІНЬ))

from ai.інструменти import джерела as Д  # noqa: E402
from ai.стенд import моделі as М  # noqa: E402
from ai.стенд import розбір as Р  # noqa: E402
from ai.стенд.маска import Маска, ВитікІмені  # noqa: E402


def _скинути():
    for ф in (Д.реєстр, Д.поля, Д.excel):
        ф.cache_clear()


def _аналіз(вик: str, число: float, ще: dict | None = None) -> dict:
    вимір = {"value": "помірно", "claims": ["T1"]}
    return {
        "summary": "Поле кисле; вапнувати зону 1.",
        "claims": [{"id": "T1", "text": "pH KCl зони 1", "class": "fact",
                    "numbers": [{"value": число, "unit": "pH", "what": "pH KCl", "origin": {"kind": "tool_call", "ref": вик}}]},
                   {"id": "T2", "text": "вигадане", "class": "estimate", "basis": "expert_judgement",
                    "numbers": [{"value": 1.0, "unit": "т", "what": "х", "origin": {"kind": "tool_call", "ref": "ВИК-000000000000"}}]}],
        "profile": {к: вимір for к in ("properties", "productivity", "stability", "crop_suitability", "strengths", "peculiarities")},
        "factors": [{"id": "F1", "name": "кислотність", "status": "established", "mechanism": "pH → доступність P",
                     "dimensions": {к: вимір for к in ("severity", "scale", "relevance", "impact", "manageability",
                                                        "evidence", "cost", "priority")},
                     "claims": ["T1"], "competing_explanations": [], "interactions": []}],
        "management": [{"decision": "вапнування", "factors": ["F1"], "approach": "fix",
                        "options": [{"option": "вапнувати", "consequences": "дорого", "claims": ["T1"]},
                                    {"option": "нічого", "consequences": "втрати", "claims": ["T9"]}]}],
        "priorities": [{"rank": 1, "where": "зона 1", "what": "вапно", "why": "pH", "kind": "invest", "claims": ["T1"]}],
        "open_questions": [{"question": "дата відбору?", "changes_decision": "no", "how_to_get": "лабораторія"}],
        "handoffs": {к: [] for к in ("rotation", "sowing", "nutrition_liming", "protection", "tillage", "harvest")},
        "data_gaps": ["історії немає"], **(ще or {})}


class Аналітик:
    """Хід 1: паспорт поля й ґрунт (маска «Поле-А»); хід 2: finish_research; здача: число pH з відповіді ґрунту."""

    def __init__(self):
        self.запити = []

    def __call__(self, повідомлення, інструменти, схема, вибір):
        self.запити.append(json.dumps(повідомлення, ensure_ascii=False))
        виходи = [m for m in повідомлення if isinstance(m, dict) and m.get("type") == "function_call_output"]
        if isinstance(вибір, dict) and вибір.get("name") == "submit_result":
            ґрунт = next(json.loads(m["output"]) for m in виходи if '"інструмент": "І3"' in m["output"])
            pH = ґрунт["результат"]["зони"][0]["pH KCl"]
            арг = json.dumps({"analysis": _аналіз(ґрунт["ід_виклику"], pH)}, ensure_ascii=False)
            return М.Відповідь(модель="заглушка", стан="completed", виклики=[{"name": "submit_result", "arguments": арг, "call_id": "c9"}],
                               елементи=[{"type": "function_call", "name": "submit_result", "arguments": арг, "call_id": "c9"}],
                               токени={"input_tokens": 1000, "output_tokens": 500})
        if not виходи:
            в = [{"name": "field_passport", "arguments": '{"field": "Поле-А"}', "call_id": "c1"},
                 {"name": "zone_soil", "arguments": '{"field": "Поле-А"}', "call_id": "c2"}]
        else:
            в = [{"name": "finish_research", "arguments": "{}", "call_id": "c3"}]
        return М.Відповідь(модель="заглушка", стан="completed", виклики=в,
                           елементи=[dict(x, type="function_call") for x in в], токени={"input_tokens": 1000, "output_tokens": 100})


class Рецензент:
    def __init__(self):
        self.запити = []

    def __call__(self, повідомлення, інструменти, схема, вибір):
        self.запити.append(json.dumps(повідомлення, ensure_ascii=False))
        р = {"scores": [{"criterion": і, "score": 2, "why": "ок"} for і in range(1, 11)], "remarks": [],
             "missed_contradictions": [], "verdict": "придатний"}
        return М.Відповідь(модель="заглушка", стан="completed", текст=json.dumps(р), токени={"input_tokens": 10, "output_tokens": 10})


class Стенд(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._тек = tempfile.TemporaryDirectory()
        т = pathlib.Path(cls._тек.name)
        (т / "_ai_стенд").mkdir()
        (т / "г1").mkdir()
        рядок = lambda поле, з, pH: {"1|№ поля": поле, "2|Crop": "soy", "4|Yield plan": 2.4, "5|Sample": з, "6|Площа, га": 10.0,
                                    "13|pH KCl": pH, "39|Rec N": 30}
        (т / "г1" / "excel_значення.json").write_text(json.dumps(
            [рядок("Заріччя7", 1, 4.37), рядок("Заріччя7", 2, 5.1), рядок("Гайове3", 1, 6.0)]), "utf-8")
        (т / "_ai_стенд" / "господарства.json").write_text(json.dumps({"господарства": {
            "Зоря_Півдня": {"тип": "excel_swat", "тека": "г1"}}}), "utf-8")
        (т / "_ai_стенд" / "стенд_поля.json").write_text(json.dumps({"поля": {
            "А": {"господарство": "Зоря_Півдня", "поле": "Заріччя7"}}}), "utf-8")
        cls._старе = {к: os.environ.get(к) for к in ("FF_PRIVATE_ROOT", "FF_AI_СТЕНД", "FF_AI_АНАЛІТИК", "FF_AI_РЕЦЕНЗЕНТ")}
        os.environ["FF_PRIVATE_ROOT"] = str(т)
        for к in ("FF_AI_СТЕНД", "FF_AI_АНАЛІТИК", "FF_AI_РЕЦЕНЗЕНТ"):
            os.environ.pop(к, None)
        _скинути()
        cls.т = т

    @classmethod
    def tearDownClass(cls):
        for к, в in cls._старе.items():
            if в is None:
                os.environ.pop(к, None)
            else:
                os.environ[к] = в
        М._ЗАГЛУШКИ.clear()
        _скинути()
        cls._тек.cleanup()

    def setUp(self):
        self.а, self.р = Аналітик(), Рецензент()
        М.поставити_заглушку("аналітик", self.а)
        М.поставити_заглушку("рецензент", self.р)

    def test_маска_і_сторож(self):
        м = Маска("Зоря_Півдня", "Заріччя7", люди=["Петро Іванченко"])
        т = м.сховати("Поле Заріччя7 біля Гайове3, господарство Зоря Півдня, агроном Петро Іванченко; 105 кг")
        for ім in ("Заріччя", "Гайове", "Зоря", "Петро"):
            self.assertNotIn(ім, т)
        self.assertIn("Поле-А", т)
        self.assertIn("105 кг", т)
        self.assertEqual(м.відкрити('{"field": "Поле-А"}'), '{"field": "Заріччя7"}')
        with self.assertRaises(ВитікІмені):
            м.перевірити("звіт по Заріччя7")

    def test_розбір_заглушкою(self):
        д = Р.запустити("4А")
        усі_запити = "\n".join(self.а.запити + self.р.запити)
        for ім in ("Заріччя", "Гайове", "Зоря"):
            self.assertNotIn(ім, усі_запити)
        self.assertEqual(д["meta"]["limits"]["tool_calls"]["used"], 2)
        self.assertFalse(д["meta"]["stopped"]["stopped"], д["meta"]["stopped"])
        п = д["checks"]["походження"]
        self.assertEqual(п["підтверджено"], 1)
        self.assertEqual(len(п["вик_не_з_розбору"]), 1)
        self.assertIn("T9", " ".join(д["checks"]["посилання"]))
        self.assertEqual(д["checks"]["схема"], "пройдено")
        self.assertEqual(д["scores"]["reviewer_total"], 20)
        # рецензент не бачить міркувань аналітика й доручення аналітика
        self.assertNotIn("Ти — внутрішній дослідник", self.р.запити[0])
        self.assertNotIn("encrypted", self.р.запити[0])
        тека = self.т / "_задачі" / "2026-12-07_AI_карта" / "Е5_розбори" / "4А"
        self.assertIn("Заріччя7", (тека / "результат.json").read_text("utf-8"))
        self.assertNotIn("Заріччя7", (тека / "результат_масковано.json").read_text("utf-8"))
        self.assertTrue((тека / "звіт.md").exists())
        журнал = (self.т / "_ai_стенд" / "журнал" / (д["meta"]["run_id"] + ".jsonl")).read_text("utf-8").splitlines()
        види = [json.loads(р)["вид"] for р in журнал if '"вид"' in р]
        self.assertEqual(види.count("інструмент"), 2)
        self.assertEqual(види.count("модель"), 4)   # 2 ходи + здача + рецензія

    def test_ліміт_долара(self):
        старе = М.ЦІНИ["заглушка"]
        М.ЦІНИ["заглушка"] = (8.0, 40.0)
        try:
            старе_вих = Р.ВИХІД_ЗДАЧІ
            Р.ВИХІД_ЗДАЧІ = 80000    # стеля здачі 3,2 $ > $3 — розбір зупиняється з причиною, без виклику здачі
            д = Р.запустити("4А", без_рецензента=True)
        finally:
            М.ЦІНИ["заглушка"] = старе
            Р.ВИХІД_ЗДАЧІ = старе_вих
        self.assertTrue(д["meta"]["stopped"]["stopped"])
        self.assertIn("ліміт", д["meta"]["stopped"]["reason"])
        self.assertLessEqual(д["meta"]["limits"]["usd"]["used"], 3.0)


if __name__ == "__main__":
    unittest.main()
