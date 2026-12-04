# -*- coding: utf-8 -*-
"""Синтетична перевірка меж контекстної карти Р13, блок 4."""

import unittest
import sys
import ast
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.аналітика_поля.контекст_чинників import (
    КАРТА,
    НАПРЯМИ,
    ПОЛЯ_ЗОНАЛЬНОГО_GATE,
    контекст_чинників,
)


class КонтекстЧинниківTest(unittest.TestCase):
 def test_карта_охоплює_лише_чинні_31_коди(self):
    tree = ast.parse((Path(__file__).resolve().parents[1] / "app/core/аналітика_поля/фактори.py").read_text(encoding="utf-8"))
    каталог = next(ast.literal_eval(node.value) for node in tree.body
                   if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "ЧИННИКИ" for t in node.targets))
    assert set(КАРТА) == {рядок[0] for рядок in каталог}
    assert len(КАРТА) == 31
    assert not контекст_чинників(["неіснуючий_чинник"])


 def test_контекст_не_є_доказом_дії_або_ефекту(self):
    rows = контекст_чинників(["K_внес", "ґ_забезпеченість_K", "ґ_pH_KCl", "гербіцидів"])
    assert {r["напрям"] for r in rows if r["factor_id"] == "K_внес"} == {"живлення"}
    assert not any(r["напрям"] == "ротація" for r in rows if r["factor_id"] == "гербіцидів")
    assert {r["напрям"] for r in rows if r["factor_id"] == "ґ_pH_KCl"} == {
        "вапнування", "культура_й_гібрид", "живлення"
    }
    assert all(r["напрям"] in НАПРЯМИ and r["роль"] in ("контекст", "умова") for r in rows)
    assert all(r["джерела"] and r["умова"] and r["майбутній_ефект"] is None for r in rows)


 def test_точне_управління_тільки_після_повного_просторового_gate(self):
    code = "ґ_забезпеченість_K"
    gate = {name: True for name in ПОЛЯ_ЗОНАЛЬНОГО_GATE}
    без = контекст_чинників([code], просторові_докази={code: {**gate, "покриття": False}})
    assert not any(r["напрям"] == "точне_управління" for r in без)
    із = контекст_чинників([code], просторові_докази={code: gate})
    precision = [r for r in із if r["напрям"] == "точне_управління"]
    assert len(precision) == 1 and precision[0]["роль"] == "умова"
    assert not any(r["напрям"] == "точне_управління" for r in контекст_чинників(["N"], просторові_докази={"N": gate}))


 def test_вода_тільки_контекст_і_стабільний_порядок(self):
    codes = ["р_зволоження", "волога_крит_мм_відхилення", "норма", "норма", "невідомо"]
    first = контекст_чинників(codes)
    assert first == контекст_чинників(codes)
    water = [r for r in first if r["напрям"] == "водний_режим"]
    assert {r["factor_id"] for r in water} == {"р_зволоження", "волога_крит_мм_відхилення"}
    assert all(r["роль"] == "контекст" and r["майбутній_ефект"] is None for r in water)
    assert sum(r["factor_id"] == "норма" for r in first) == 1
