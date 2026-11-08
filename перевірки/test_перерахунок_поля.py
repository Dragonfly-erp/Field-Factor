# -*- coding: utf-8 -*-
"""Перерахунок «Фактора поля» одного поля (ПР-3).

1. Та сама дорога, що й у повному прогоні: підсумки індексу атомів з рядків полів — ті самі, що давав цикл
   повного прогону.
2. Одне поле: пишуться атоми саме цього поля, його рядок індексу, кухня лише цього поля; журнал має рядок виду
   «одне поле», який НЕ робить розрахунок господарства свіжим.
3. Без оцінки поля — відмова з причиною, нічого не пишеться.
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if КОРІНЬ not in sys.path:
    sys.path.insert(0, КОРІНЬ)

from app.core.атоми import перерахунок as П  # noqa: E402
from app.core.атоми import перерахунок_поля as ПП  # noqa: E402
from app.core.атоми import залежне as ЗЛ  # noqa: E402


def _зібране(атомів, відомих):
    return {"atoms": [{"id": "a%d" % і, "value": і, "state": "KNOWN"} for і in range(атомів)],
            "interpretations": [], "denominator": {"ґрунт": {"known": відомих, "unknown": атомів - відомих},
                                                   "погода": {"known": 0, "unknown": 1 if атомів else 0}}}


class ПідсумкиІндексу(unittest.TestCase):
    def test_ті_самі_що_в_циклі_повного_прогону(self):
        зібрані = {"Б": _зібране(3, 2), "А": _зібране(0, 0), "В": _зібране(5, 0)}
        # Старий цикл повного прогону (до ПР-3), дослівно.
        старий = {"fields": {}, "denominator_by_family": {}, "fields_with_any_atom": 0}
        for ід, з_ in sorted(зібрані.items()):
            старий["fields"][ід] = {"atoms": len(з_["atoms"]), "interpretations": len(з_["interpretations"]),
                                    "denominator": з_["denominator"]}
            if з_["atoms"]:
                старий["fields_with_any_atom"] += 1
            for родина, з in з_["denominator"].items():
                р = старий["denominator_by_family"].setdefault(родина, {"fields_with_known": 0, "fields_with_unknown_only": 0,
                                                                        "atoms_known": 0, "atoms_unknown": 0})
                р["atoms_known"] += з["known"]
                р["atoms_unknown"] += з["unknown"]
                if з["known"]:
                    р["fields_with_known"] += 1
                elif з["unknown"]:
                    р["fields_with_unknown_only"] += 1
        новий = {"fields": {}, "denominator_by_family": {}, "fields_with_any_atom": 0}
        for ід, з_ in sorted(зібрані.items()):
            новий["fields"][ід] = П.рядок_індексу(з_)
        П.підсумувати_індекс(новий)
        self.assertEqual(json.dumps(новий, sort_keys=False), json.dumps(старий, sort_keys=False))


class ОднеПоле(unittest.TestCase):
    def setUp(self):
        self.корінь = tempfile.mkdtemp(prefix="ff-поле-")
        self.addCleanup(shutil.rmtree, self.корінь, True)
        self.г = "Тестове"
        тека = os.path.join(self.корінь, self.г, П.ТЕКА_АТОМІВ)
        os.makedirs(тека)
        with open(os.path.join(тека, "_індекс.json"), "w", encoding="utf-8") as ф:
            json.dump({"fields": {"П1": П.рядок_індексу(_зібране(1, 1)), "П2": П.рядок_індексу(_зібране(2, 0))},
                       "denominator_by_family": {}, "fields_with_any_atom": 0}, ф)
        self.кухня = []
        self.висновки = []
        заміни = {
            (ПП, "payload_поля"): lambda к, г, п: (п, {"canonical_field_id": п}, "знімок-1", "ARCHIVED", "rev-1"),
            (П, "картки_компаса"): lambda к, г=None: {},
            (П, "рядки_ґрунту"): lambda к, г: {},
            (П, "рядки_погоди"): lambda к, г: {},
            (П, "атоми_поля"): lambda к, г, ід, payload, картка, ґрунт, погода: (_зібране(4, 3), [{"id": "висн"}]),
        }
        from app.core.атоми import похідні as ПХ, сховище_атомів as СА, висновки_фактора as ВФ
        заміни[(ПХ, "зібрати")] = lambda тека, г: {"П1": [{"id": "пох"}], "П2": [{"id": "чуже"}]}
        заміни[(СА, "замінити_поля")] = lambda к, г, атоми, знімок=None, крім_видів=(): self.кухня.append(атоми) or {"полів": len(атоми)}
        заміни[(ВФ, "покласти")] = lambda к, г, в: self.висновки.append(в)
        for (модуль, імʼя), f in заміни.items():
            self.addCleanup(setattr, модуль, імʼя, getattr(модуль, імʼя))
            setattr(модуль, імʼя, f)

    def test_пише_лише_це_поле_і_не_робить_господарство_свіжим(self):
        П.записати(self.корінь, self.г, "повний", "тест", "знімок-1", відпечатки_={"calculation_code": "старий"})
        до = П.стан(self.корінь, self.г)
        р = ПП.перерахувати_поле(self.корінь, self.г, "П1", "Перерахувати Фактор поля · картка поля", "тест")
        self.assertTrue(р["ok"], р)
        self.assertEqual(р["атомів"], 4)
        with open(os.path.join(self.корінь, self.г, П.ТЕКА_АТОМІВ, "П1.json"), encoding="utf-8") as ф:
            self.assertEqual(len(json.load(ф)["atoms"]), 4)
        with open(os.path.join(self.корінь, self.г, П.ТЕКА_АТОМІВ, "_індекс.json"), encoding="utf-8") as ф:
            індекс = json.load(ф)
        self.assertEqual(індекс["fields"]["П1"]["atoms"], 4)
        self.assertEqual(індекс["fields"]["П2"]["atoms"], 2)
        self.assertEqual(індекс["fields_with_any_atom"], 2)
        self.assertEqual(індекс["denominator_by_family"]["ґрунт"]["atoms_known"], 3)
        # Кухня — лише це поле, атоми й похідні саме його.
        self.assertEqual(list(self.кухня[0]), ["П1"])
        self.assertEqual([а["id"] for а in self.кухня[0]["П1"]][-1], "пох")
        self.assertEqual(self.висновки, [{"П1": [{"id": "висн"}]}])
        # Свіжість господарства міряється від останнього повного — рядок «одне поле» її не змінює.
        після = П.стан(self.корінь, self.г)
        self.assertEqual(після["state"], до["state"])
        self.assertEqual(після["last"]["label"], "повний")
        записи = П._читати(self.корінь, self.г)["records"]
        self.assertEqual(записи[-1]["type"], ПП.ОДНЕ_ПОЛЕ)
        self.assertEqual(записи[-1]["details"]["field"], "П1")
        self.assertIn("seconds", записи[-1]["details"])
        self.assertIsNone(ЗЛ.останній_повний(записи)["details"].get("field"))
        рядок = ЗЛ.журнал_для_екрана(self.корінь, self.г, номери={"П1": 7})[0]
        self.assertEqual(рядок["вид"], "одне поле")
        self.assertEqual(рядок["поля"], ["№7"])
        self.assertEqual(рядок["атомів"], 4)

    def test_спільний_замок_з_повним_перерахунком(self):
        """Повний (і залежний) перерахунок та перерахунок одного поля беруть один замок господарства."""
        import threading
        тримає, відпустити = threading.Event(), threading.Event()

        def повний():
            with П.замок_господарства(self.корінь, self.г):
                тримає.set()
                відпустити.wait(10)
        потік = threading.Thread(target=повний)
        потік.start()
        тримає.wait(10)
        try:
            р = ПП.перерахувати_поле(self.корінь, self.г, "П1", "підпис")
        finally:
            відпустити.set()
            потік.join(10)
        self.assertFalse(р["ok"])
        self.assertIn("Триває інший перерахунок", р["чому"])
        self.assertFalse(os.path.exists(os.path.join(self.корінь, self.г, П.ТЕКА_АТОМІВ, "П1.json")))
        self.assertTrue(ПП.перерахувати_поле(self.корінь, self.г, "П1", "підпис")["ok"])

    def test_без_оцінки_поля_відмова_і_нічого_не_пишеться(self):
        ПП.payload_поля = lambda к, г, п: (п, None, None, "NEVER_EVALUATED", None)
        р = ПП.перерахувати_поле(self.корінь, self.г, "П9", "підпис")
        self.assertFalse(р["ok"])
        self.assertIn("спершу перерахунок усіх полів", р["чому"])
        self.assertFalse(os.path.exists(os.path.join(self.корінь, self.г, П.ТЕКА_АТОМІВ, "П9.json")))
        self.assertEqual(П._читати(self.корінь, self.г)["records"], [])


if __name__ == "__main__":
    unittest.main()
