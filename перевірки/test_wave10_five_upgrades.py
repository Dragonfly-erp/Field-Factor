# -*- coding: utf-8 -*-
"""Хвиля 10 · Автотести 5 затверджених Власником покращень продукту (19.12.2026):
  1. Бейдж «Реальність даних поля» (класи А..Е) у `розбір_сезону` та `аудит_чисел_поля`.
  2. Навчання з сезону: топ-3 найбільші розбіжності + підтвердження консультантом без автозміни правил Власника.
  3. Ранжування «Що профінансувати першим при обмеженому бюджеті» (DEC-129, вапно окремо, без фальшивих чисел).
  4. Календарний світлофор вікон сівби та збирання (`календар_вікон.py`, 0 захардкоджених культур).
  5. Єдина матриця походження даних `походження_даних` (`real_farm` / `sandbox_model` / `reference`).
"""
from __future__ import annotations

import ast
import pathlib
import unittest
from typing import Any

from app.core.мозок import аудит_чисел_поля as АЧП
from app.core.мозок import бюджет_варіанти as БВар
from app.core.мозок import календар_вікон as КВ
from app.core.мозок import навчання_сезону as НС
from app.core.мозок import розбір as РЗ
from app.core.мозок import шлюз_і_черга as ШЧ
from перевірки.test_крос_солвер_сигнали import _память_поля_тест

КОРІНЬ = pathlib.Path(__file__).resolve().parents[1]


class _МініШлюз:
    def __init__(self, mems: list[Any]) -> None:
        self.mems = mems
        self.written: list[dict[str, Any]] = []

    def викликати(self, action: str, payload: dict[str, Any]) -> Any:
        if action == "bindings":
            return [{"organization_id": m.organization_id, "field_id": m.field_id, "farm": "W10"} for m in self.mems]
        if action in ("resources", "farm_resources"):
            return {"resources": [{"name": "Тестове добриво", "data_origin": "sandbox_model"}], "machines": []}
        if action == "write_run":
            self.written.append(payload)
            return {"ok": True, "run_id": len(self.written)}
        return {}


class TestХвиля10ПятьПокращень(unittest.TestCase):
    def test_1_реальність_даних_у_розборі_поля(self) -> None:
        mem = _память_поля_тест(field_id="w10-real-1")
        res = РЗ.розібрати_сезон_поля(mem)
        page = res["page"]
        rd = page["сила_поля"].get("реальність_даних")
        self.assertIsInstance(rd, dict)
        self.assertIn("класи", rd)
        self.assertIn("частка_А_відс", rd)
        self.assertIn(rd["рівень"], ("висока", "середня", "низька"))
        self.assertIn("Дані господарства (А)", rd["підпис"])
        self.assertIn("походження_даних", page)
        self.assertEqual(page["походження_даних"]["матриця_версія"], "data_origin/1.0")

    def test_2_навчання_топ3_розбіжності_і_підтвердження_консультанта(self) -> None:
        plan = {
            "ротація_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"культура_сезону": "Кукурудза"}}]}},
            "посів_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"дата_сівби": "2026-04-20"}}]}},
            "живлення_варіанти": {"page": {"варіанти": [{"рішення_етапу": {"N_кг_га": 120.0}}]}},
            "бюджет_варіанти": {
                "page": {
                    "варіанти": [{
                        "рішення_етапу": {
                            "три_погоди": {
                                "нормальний": {
                                    "урожай_т_га": 8.0,
                                    "ціна_грн_т": 7500.0,
                                    "витрати_усього_грн_га": 25000.0,
                                    "різниця_грн_га": 35000.0,
                                }
                            }
                        }
                    }]
                }
            },
            "розбір_сезону": {"page": {"сила_поля": {"мірило_сезону": {"центр_т_га": 8.0, "вилка_т_га": [7.2, 8.8]}}}},
        }
        exec_s = {
            "бюджет": {"факт_на_дату_грн_га": 30000.0},
            "накопичення_пам_яті_t1": {
                "actual_crop": "Кукурудза",
                "actual_sowing_date": "2026-05-02",
                "applied_nutrients_kg_ha": {"N": 100.0},
            },
        }
        rev = НС.звірити_прогноз_і_факт_сезону(
            plan, exec_s, actual_yield_t_ha=6.0, actual_price_uah_t=6500.0, actual_weather_type="нормальний"
        )
        top3 = rev.get("найбільші_відхилення_3")
        self.assertIsInstance(top3, list)
        self.assertEqual(len(top3), 3)
        self.assertGreaterEqual(top3[0]["вага_відхилення"], top3[1]["вага_відхилення"])
        self.assertGreaterEqual(top3[1]["вага_відхилення"], top3[2]["вага_відхилення"])

        prop = rev["пропозиції_калібрування"][0]
        confirmed = НС.підтвердити_пропозицію_калібрування(
            prop, consultant_name="Олена Агроном", decision="підтверджено", note="перевірено по накладних", decided_at="2026-12-19"
        )
        self.assertEqual(confirmed["статус_підтвердження"], "підтверджено")
        self.assertEqual(confirmed["консультант"], "Олена Агроном")
        self.assertFalse(confirmed["автозміна_правил_власника"])
        with self.assertRaises(ValueError):
            НС.підтвердити_пропозицію_калібрування(prop, consultant_name="   ")
        with self.assertRaises(ValueError):
            НС.підтвердити_пропозицію_калібрування(prop, consultant_name="Іван", decision="видалити_все")

    def test_3_ранжування_витрат_при_обмеженому_бюджеті(self) -> None:
        fake_b_ok = {
            "поле": "f-1",
            "варіанти": [{
                "рішення_етапу": {
                    "культура": "Кукурудза",
                    "площа_га": 100.0,
                    "поза_сумою_господарства": False,
                    "статті_матеріалів_грн_га": {"насіння": 5000.0, "добрива": 10000.0, "захист_база": 3000.0, "вапно": 4000.0},
                    "інтелектуальна_віддача_плану": {
                        "по_етапах": [
                            {"етап": "захист", "знято_грн_га": 9000.0},   # 3.0x (300k cost)
                            {"етап": "живлення", "знято_грн_га": 15000.0}, # 1.5x (1M cost)
                            {"етап": "посів", "знято_грн_га": 2500.0},     # 0.5x (500k cost)
                        ]
                    },
                    "три_погоди": {w: {"витрати_усього_грн": 1800000.0, "різниця_грн": 1000000.0, "виручка_грн": 2800000.0} for w in ("сухий", "нормальний", "вологий")},
                }
            }],
        }
        fake_b_nocontour = {
            "поле": "f-nocontour",
            "варіанти": [{"рішення_етапу": {"культура": "Соя", "площа_га": 50.0, "поза_сумою_господарства": True}}],
        }
        fake_b_noprice = {
            "поле": "f-noprice",
            "варіанти": [{
                "рішення_етапу": {
                    "культура": "Соя",
                    "площа_га": 40.0,
                    "поза_сумою_господарства": False,
                    "статті_матеріалів_грн_га": {"насіння": None, "добрива": None, "захист_база": None},
                    "інтелектуальна_віддача_плану": {"по_етапах": []},
                    "три_погоди": {w: {"витрати_усього_грн": None, "різниця_грн": None, "виручка_грн": 0.0} for w in ("сухий", "нормальний", "вологий")},
                }
            }],
        }
        rk = БВар.ранжувати_витрати_при_обмеженому_бюджеті([fake_b_ok, fake_b_nocontour, fake_b_noprice], ліміт_грн=1_000_000.0)
        self.assertEqual(rk["позиції"][0]["етап"], "захист")
        self.assertEqual(rk["позиції"][0]["віддача_на_1_грн"], 3.0)
        self.assertTrue(rk["позиції"][0]["увійде_в_ліміт"])
        self.assertEqual(rk["позиції"][1]["етап"], "живлення")
        self.assertFalse(rk["позиції"][1]["увійде_в_ліміт"])
        self.assertEqual(rk["позиції"][2]["етап"], "посів")
        self.assertTrue(rk["позиції"][2]["увійде_в_ліміт"])
        self.assertEqual(rk["залишок_ліміту_грн"], 200_000.0)
        self.assertEqual(len(rk["меліорація_вапно_окремо"]), 1)
        self.assertTrue(rk["меліорація_вапно_окремо"][0]["окупність_не_рахується"])
        self.assertEqual(len(rk["поля_без_контуру"]), 1)
        self.assertTrue(any(r["статус"] == "не_оцінено_без_цін" for r in rk["позиції"]))

        agg = БВар.звести_бюджет_господарства([fake_b_ok, fake_b_nocontour])
        self.assertIn("пріоритет_витрат_при_обмеженому_бюджеті", agg)

    def test_4_календарний_світлофор_вікон_і_нуль_хардкоду_культур(self) -> None:
        # AST-перевірка: у календар_вікон.py немає захардкоджених культур
        src = (КОРІНЬ / "app/core/мозок/календар_вікон.py").read_text(encoding="utf-8")
        tree = ast.parse(src)
        body = tree.body[1:] if tree.body and isinstance(tree.body[0], ast.Expr) else tree.body
        for node in ast.walk(ast.Module(body=body, type_ignores=[])):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                low = node.value.lower()
                for bad in ("кукурудз", "пшениц", "ріпак", "соняшн", "горох", "ячмін"):
                    self.assertNotIn(bad, low, f"Захардкоджена культура {bad!r} у календар_вікон.py")

        l_red = КВ.оцінити_світлофор_вікон_поля(
            "f1", "Поле Червоне", as_of_date="2026-12-19",
            sow_page={"варіанти": [{"рішення_етапу": {"дата_сівби": "2026-10-01", "культура": "Озима"}}]},
        )
        l_yel = КВ.оцінити_світлофор_вікон_поля(
            "f2", "Поле Жовте", as_of_date="2026-12-19",
            sow_page={"варіанти": [{"рішення_етапу": {"дата_сівби": "2026-12-29", "культура": "Тест"}}]},
        )
        l_grn = КВ.оцінити_світлофор_вікон_поля(
            "f3", "Поле Зелене", as_of_date="2026-12-19",
            sow_page={"варіанти": [{"рішення_етапу": {"дата_сівби": "2027-04-20", "культура": "Яра"}}]},
        )
        l_gry = КВ.оцінити_світлофор_вікон_поля("f4", "Поле Сіре", as_of_date="2026-12-19")
        self.assertEqual(l_red["загальний_колір"], "червоний")
        self.assertEqual(l_yel["загальний_колір"], "жовтий")
        self.assertEqual(l_grn["загальний_колір"], "зелений")
        self.assertEqual(l_gry["загальний_колір"], "сірий")

        farm_l = КВ.звести_світлофор_господарства([l_grn, l_red, l_gry, l_yel], as_of_date="2026-12-19")
        self.assertEqual(farm_l["лічильники"], {"червоний": 1, "жовтий": 1, "зелений": 1, "сірий": 1})
        self.assertEqual([x["field_id"] for x in farm_l["термінові_поля"]], ["f1", "f2"])

    def test_5_походження_даних_і_шлюз_проставляє_світлофор_і_походження(self) -> None:
        mem = _память_поля_тест(field_id="w10-origin-1")
        mem.organization_id = "org-w10"
        mem.as_of_date = "2026-12-19"
        po_demo = АЧП.підсумувати_походження_даних(mem, extra_records=[{"note": "[ТЕСТ-ДЕМО] приклад"}])
        self.assertTrue(po_demo["є_демо_або_модельні"])
        self.assertEqual(po_demo["основне"], "sandbox_model")

        gw = _МініШлюз([mem])
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2026)  # type: ignore[arg-type]
        handler._побудувати_пам_ять = lambda *a, **kw: mem  # type: ignore[method-assign]
        handler.перерахувати_всі_прив_язані(season=2026, profiles=("посів_варіанти",), with_ai=False)
        self.assertEqual(len(gw.written), 1)
        pg = gw.written[0]["page"]
        self.assertIn("походження_даних", pg)
        self.assertTrue(pg["походження_даних"]["є_демо_або_модельні"])
        self.assertIn("світлофор_вікон", pg)
        self.assertIn(pg["світлофор_вікон"]["загальний_колір"], ("червоний", "жовтий", "зелений", "сірий"))


if __name__ == "__main__":
    unittest.main()
