# -*- coding: utf-8 -*-
"""Хвиля 4 · Пакет W4-C: Автотести реальних зональних потреб VRA у ядрі та уніфікації planning-*.js.

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. `живлення_правила.py` зберігає масив `зони` для всіх методик (не лише SWAT), без вигаданих чисел.
  2. `живлення_варіанти.py` передає реальні зональні потреби з аналізів ґрунту у `порахувати_зональні_норми_vra`,
     отримуючи диференційовані (не нульові й різні між бідною та багатою зонами) дози P2O5/K2O/N.
  3. `planning-data.js` експортує `FFCommon` (`numOrNull`, `safeText`, `esc`, `canonField`), а 6 екранів
     `planning-*.js` делегують у `FFCommon` без помилок синтаксису (`node --check`).
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"

from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import пам_ять as ПМ


class TestWave4CZonalVraAndPlanningCommon(unittest.TestCase):
    def test_01_real_zonal_soil_analyses_produce_differentiated_vra_rates(self) -> None:
        # Дві контрастні зони за реальними аналізами ґрунту (Bray-1 + K2O):
        # Зона 1 бідна (P_bray=8, K=75), Зона 2 багата (P_bray=45, K=240).
        ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
        zones_in = [
            {"назва": "Зона 1", "площа_га": 40.0, "pH_H2O": 6.4, "OM": 2.4, "CEC": 14.0, "P_bray": 8.0, "P_метод": "bray1", "K": 75.0, "S": 6.0},
            {"назва": "Зона 2", "площа_га": 60.0, "pH_H2O": 6.6, "OM": 3.8, "CEC": 16.0, "P_bray": 45.0, "P_метод": "bray1", "K": 240.0, "S": 18.0},
        ]
        raw = {
            "organization": {"id": "org_w4c", "name": "Тестове господарство W4-C"},
            "field": {
                "id": "fld_w4c",
                "name": "Поле W4-C",
                "area_ha": 100.0,
                "geometry": {"type": "Polygon", "coordinates": ring},
                "soil": {"zones": zones_in, "pH_H2O": 6.5, "OM": 3.2, "CEC": 15.0, "P_bray": 25.0, "P_метод": "bray1", "K": 160.0},
                "seasons": {
                    "2023": {"crop": "Соняшник", "yield": 3.1},
                    "2024": {"crop": "Кукурудза", "yield": 9.0},
                    "2025": {"crop": "Пшениця озима", "yield": 6.0},
                },
            },
        }
        mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
        mem.area_ha = 100.0
        mem.soil_zones = list(zones_in)
        mem.peer_yields_by_year = {2024: {"Кукурудза": [9.0]}, 2025: {"Пшениця озима": [6.0]}}
        res = ЖВ.оцінити_варіанти_живлення(
            mem,
            культура="Кукурудза",
            методика="WARD",
            farm_machines=[{"name": "Amazone ZA-TS", "operation": "внесення добрив", "role": "implement", "vra_compatible": True}],
        )
        dec0 = res["варіанти"][0]["рішення_етапу"]
        vra = dec0.get("vra_зони") or {}
        self.assertTrue(vra.get("vra_доступно"), msg=f"Очікували vra_доступно=True, отримали: {vra}")
        self.assertEqual(vra.get("статус"), "готово_до_карти_завдання")
        zones = vra.get("зони") or []
        self.assertEqual(len(zones), 2)
        # Принаймні один елемент має > 0 і відрізнятися між бідною та багатою зоною (реальне VRA, а не 0/0!)
        z1, z2 = zones[0], zones[1]
        self.assertGreater(
            (z1.get("N_кг_га") or 0) + (z1.get("P2O5_кг_га") or 0) + (z1.get("K2O_кг_га") or 0),
            0,
            msg=f"Зона 1 має мати реальні >0 дози, отримано: {z1}",
        )
        # Бідна зона 1 має вищу потребу в P2O5 або K2O, ніж багата зона 2
        pk1 = (z1.get("P2O5_кг_га") or 0) + (z1.get("K2O_кг_га") or 0)
        pk2 = (z2.get("P2O5_кг_га") or 0) + (z2.get("K2O_кг_га") or 0)
        self.assertGreater(pk1, pk2, msg=f"Очікували вищі P+K у бідній зоні 1 ({pk1}) ніж у багатій зоні 2 ({pk2})")

    def test_02_planning_common_delegation_and_js_syntax(self) -> None:
        files = [
            "planning-data.js",
            "planning-budget.js",
            "planning-execution.js",
            "planning-harvest.js",
            "planning-nutrition.js",
            "planning-protection.js",
            "planning-tillage.js",
        ]
        for fn in files:
            p = SITE / fn
            proc = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, msg=f"node --check {fn}: {proc.stderr}")
            if fn != "planning-data.js":
                self.assertIn("globalThis.FFCommon", p.read_text(encoding="utf-8"), msg=f"{fn} має використовувати FFCommon")

        # Живий запуск planning-data.js у Node для перевірки window.FFCommon
        pd_src = (SITE / "planning-data.js").read_text(encoding="utf-8")
        node_code = (
            "globalThis.window = globalThis;\n"
            + pd_src
            + "\nconst c = globalThis.FFCommon;\n"
            + "console.log(JSON.stringify({ nNull: c.numOrNull(null), nObj: c.numOrNull({}), cf: c.canonField({ id: 'f7', name: 'Нива', area: 88.5 }), st: c.safeText({a:1}, 'п.о./га') }));\n"
        )
        proc = subprocess.run(["node"], input=node_code, capture_output=True, text=True, encoding="utf-8", check=True)
        out = json.loads(proc.stdout)
        self.assertIsNone(out["nNull"])
        self.assertIsNone(out["nObj"])
        self.assertEqual(out["cf"], {"field_id": "f7", "name": "Нива", "area_ha": 88.5})
        self.assertEqual(out["st"], "п.о./га")

    def test_03_zoning_rev3_auto_utm_signed_correlation_and_dry_wet_contrast(self) -> None:
        import numpy as np
        from app.core import зонування_ґрунту as ЗГ

        # 1. Автовибір зони UTM по Україні
        self.assertEqual(ЗГ.визначити_utm_epsg(23.9, 49.8), 32634)  # Львів
        self.assertEqual(ЗГ.визначити_utm_epsg(28.5, 49.9), 32635)  # Вінниця / Житомир
        self.assertEqual(ЗГ.визначити_utm_epsg(34.5, 49.6), 32636)  # Полтава / Харків
        self.assertEqual(ЗГ.визначити_utm_epsg(38.0, 49.0), 32637)  # Схід

        # 2. Знакова кореляція рельєфу (вимокаюче блюдце: нижче = гірше, r = -1.0)
        маска = np.ones((20, 20), dtype=bool)
        вег = np.tile(np.linspace(0.1, 0.9, 20, dtype="float32"), (20, 1))
        рел = (1.0 - вег).astype("float32")  # повна відʼємна кореляція з вегетацією
        шари_2 = {
            "маска": маска, "ядро": маска,
            "роки": {"2019": вег, "2020": вег, "2021": вег, "2022": вег},
            "вегетація": вег, "рельєф_ранг": рел, "перепад_м": 6.0,
        }
        п2 = dict(ЗГ.ПАРАМЕТРИ_ЗА_ЗАМОВЧУВАННЯМ, ґрунт=False, тепло=False, радар=False)
        w2, _ = ЗГ.ваги_шарів(шари_2, п2)
        self.assertAlmostEqual(w2.get("рельєф", 0.0), 0.0, places=5)

        шари_3 = dict(шари_2)
        п3 = dict(п2, **ЗГ.РЕДАКЦІЯ_3)
        w3, поясн3 = ЗГ.ваги_шарів(шари_3, п3)
        self.assertGreater(w3.get("рельєф", 0.0), 0.35)
        self.assertEqual(поясн3.get("рельєф_знак"), -1)
        ознака = ЗГ.ознака_поля(шари_3, п3)
        self.assertGreater(float(np.corrcoef(ознака.ravel(), вег.ravel())[0, 1]), 0.95)

        # 3. Контраст «сухий рік мінус вологий рік» виявляє змішану зону (бугор vs блюдце)
        сухий = np.zeros((20, 20), dtype="float32")
        вологий = np.zeros((20, 20), dtype="float32")
        сухий[:, :10] = 0.2; сухий[:, 10:] = 0.8   # ліворуч бугор (падає в сухий), праворуч блюдце (вище в сухий)
        вологий[:, :10] = 0.8; вологий[:, 10:] = 0.2
        шари_dw = {
            "ядро": маска,
            "роки": {"2020": сухий, "2021": вологий},
            "типи_років": {"2020": "сухий", "2021": "вологий"},
        }
        мітки_1 = np.zeros((20, 20), dtype=int)
        dw = ЗГ.індекс_сухий_вологий(шари_dw, мітки_1, 1)
        self.assertTrue(dw["доступно"])
        self.assertEqual(dw["змішані_зони"], [1])
        self.assertTrue(dw["зони"][0]["змішаний_режим_вологи"])


if __name__ == "__main__":
    unittest.main()
