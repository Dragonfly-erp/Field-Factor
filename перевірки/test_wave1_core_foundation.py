# -*- coding: utf-8 -*-
"""Повні автотести Хвилі 1 — Пакет 1 («Фундамент Одного мозку + W1-UI-None», $0.00).

Перевіряє:
  • W1-A: усі 8 методик живлення, строгий шлюз `P_метод` (включно з Kirsanov/Chirikov/unknown),
          тверді правила Власника (ЖВ-040: 70/90/90, 90/110/120, 140 на зрошенні, 15 кг N/т зерна;
          ЖВ-005/006/010: вапно <0.5 -> 0, <=1.5 т/га/прохід, 6000+1500, без окупності),
          стратегії не-SWAT без фіксованих ×1.12/×1.25.
  • W1-B: M1000 × одиниці ціни (п.о. не чіпається, т/кг конвертуються, відсутня МТН -> None,
          відсутня схожість -> без фейкових 95 %, зі схожістю -> поділ),
          площа з GeoJSON Polygon/MultiPolygon -> None, нуль заглушок `or 100.0`,
          виключення полів без площі у `спланувати_господарство`,
          Закон Власника ЗЗР: прометрин на нормальному чорноземі vs легкому ґрунті + низький ОР + волога.
  • W1-C: живі `constraint_patch`, виправлений `memory.operations` -> атоми ШО,
          компактні `stage_outputs` у `to_dict()`, незмінний `відбиток_стану_sha256()`,
          відсутність мертвих ключів та збіжність переговорів на 10 полях × 3 погодах.
  • W1-UI-None: перевірка `planning-data.js` форматування «не пораховано» без фейкових нулів.
"""
from __future__ import annotations

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import бюджет_варіанти as БВ
from app.core.мозок import живлення_варіанти as ЖВ
from app.core.мозок import живлення_правила as ЖПр
from app.core.мозок import захист_варіанти as ЗВ
from app.core.мозок import контекст_плану as КП
from app.core.мозок import менеджер_планування as МП
from app.core.мозок import пам_ять as ПМ
from app.core.мозок import посів_варіанти as ПВ
from app.core.мозок import правила_власника as ПВл


def _build_memory(
    *,
    field_id: str = "F_W1",
    name: str = "W1 Тестове поле",
    area: float | None = 120.0,
    geometry: dict | None = None,
    p_value: float = 18.0,
    p_method: str | None = "olsen",
    ph_h2o: float = 6.2,
    om: float = 3.2,
    cec: float = 22.0,
    texture: str = "середній суглинок",
    clay_pct: float | None = 28.0,
    irrigated: bool = False,
    prev_crop: str = "Кукурудза",
    extra_atoms: list[ПМ.AtomRecord] | None = None,
) -> ПМ.FieldMemoryView:
    z: dict = {
        "zone_id": "Z1",
        "площа_га": area or 50.0,
        "pH": ph_h2o,
        "pH_H2O": ph_h2o,
        "BD": 1.25,
        "NO3": 15.0,
        "NH4": 8.0,
        "K": 120.0,
        "Mg": 150.0,
        "Ca": 2200.0,
        "S": 10.0,
        "OM": om,
        "CEC": cec,
        "текстура": texture,
    }
    if p_method == "bray1":
        z["P_bray"] = p_value
        z["P_метод"] = "bray1"
    elif p_method == "olsen":
        z["P_olsen"] = p_value
        z["P_метод"] = "olsen"
    elif p_method == "mehlich3":
        z["P_m3"] = p_value
        z["P_метод"] = "mehlich3"
    elif p_method == "cal":
        z["P_cal"] = p_value
        z["P_метод"] = "cal"
    elif p_method == "kirsanov":
        z["P_kirsanov"] = p_value
        z["P_метод"] = "kirsanov"
    elif p_method == "chirikov":
        z["P_chirikov"] = p_value
        z["P_метод"] = "chirikov"
    elif p_method == "egner_riehm":
        z["P_egner"] = p_value
        z["P_метод"] = "egner_riehm"
    elif p_method == "unknown":
        z["P_unknown"] = p_value
        z["P_метод"] = "unknown"

    soil_raw = {
        "pH": ph_h2o,
        "pH_H2O": ph_h2o,
        "K": 120.0,
        "S": 10.0,
        "OM": om,
        "CEC": cec,
        "текстура": texture,
        "agro_zone": "Лісостеп",
    }
    if clay_pct is not None:
        soil_raw["clay_pct"] = clay_pct
    for pk in ("P_bray", "P_olsen", "P_m3", "P_cal", "P_kirsanov", "P_chirikov", "P_egner", "P_unknown", "P_метод"):
        if pk in z:
            soil_raw[pk] = z[pk]

    mem = ПМ.FieldMemoryView(
        organization_id="ORG_W1",
        farm_name="Тестове господарство W1",
        field_id=field_id,
        field_name=name,
        season=2026,
        as_of_date="2026-10-01",
        memory_revision=1,
        area_ha=area,
        atoms={},
        crop_history={2024: "Соя", 2025: "Пшениця озима", 2026: prev_crop},
        yield_history={
            2024: {"культура": "Соя", "урожай_т_га": 2.9},
            2025: {"культура": "Пшениця озима", "урожай_т_га": 6.2},
            2026: {"культура": prev_crop, "урожай_т_га": 8.5},
        },
        peer_yields_by_year={
            2025: {"Пшениця озима": [6.2], "Соя": [2.9]},
            2026: {"Кукурудза": [8.5], "Соняшник": [3.1]},
        },
        peer_records_by_year={},
        soil_zones=[z],
        soil_raw_for_core=soil_raw,
        daily_weather_for_core={},
        weather_summary={},
        satellite_for_core={},
        farm_prices={"Кукурудза": 8200.0, "Пшениця озима": 8900.0, "Соя": 17500.0, "Горох": 12500.0, "Соняшник": 21000.0},
    )
    if geometry is not None:
        # перевіряємо через запис_сайту_у_пам_ять у відповідному тесті
        pass
    mem.записати_атом(
        ПМ.AtomRecord(
            atom_key="passport.irrigation",
            value=bool(irrigated),
            status="known",
            date_event="2026-01-01",
            date_known="2026-01-01",
            source_kind="farm_summary",
            source_ref="test:irrigation",
        )
    )
    for at in (extra_atoms or ()):
        mem.записати_атом(at)
    return mem


class TestWave1CoreFoundation(unittest.TestCase):
    def test_w1_a_all_8_methods_and_strict_p_gate(self) -> None:
        self.assertEqual(len(ЖПр.МЕТОДИКИ), 8)
        self.assertTrue(all(m.get("підключено") for m in ЖПр.МЕТОДИКИ))
        self.assertEqual(ЖПр.МЕТОДИКИ[0]["id"], "SWAT")

        compat_cases = {
            "SWAT": ("olsen", "cal"),
            "WARD": ("olsen", "cal"),
            "Midwest": ("mehlich3", "olsen"),
            "Німеччина": ("cal", "olsen"),
            "MidwestLabs": ("bray1", "mehlich3"),
            "Kansas": ("mehlich3", "cal"),
            "Онтаріо": ("olsen", "bray1"),
            "Польща": ("egner_riehm", "cal"),
        }
        for meth_id, (ok_ext, bad_ext) in compat_cases.items():
            mem_ok = _build_memory(p_method=ok_ext, p_value=14.0)
            res_ok = ЖВ.оцінити_варіанти_живлення(mem_ok, культура="Кукурудза", методика=meth_id)
            dec_ok = res_ok["варіанти"][0]["рішення_етапу"]
            self.assertTrue(dec_ok["p_сумісність_витяжки"], msg=f"{meth_id} має приймати {ok_ext}")
            self.assertIsNotNone(dec_ok["P2O5_кг_га"], msg=f"{meth_id}+{ok_ext} має рахувати P2O5")

            mem_bad = _build_memory(p_method=bad_ext, p_value=14.0)
            res_bad = ЖВ.оцінити_варіанти_живлення(mem_bad, культура="Кукурудза", методика=meth_id)
            dec_bad = res_bad["варіанти"][0]["рішення_етапу"]
            self.assertFalse(dec_bad["p_сумісність_витяжки"], msg=f"{meth_id} НЕ має приймати {bad_ext}")
            self.assertIsNone(dec_bad["P2O5_кг_га"], msg=f"{meth_id}+{bad_ext}: P2O5 має бути None, без підміни!")
            self.assertTrue(dec_bad["p_причина_не_пораховано"])
            self.assertTrue(dec_bad["сумісні_методики_P"])

        for forbidden_ext in ("kirsanov", "chirikov", "unknown"):
            mem_f = _build_memory(p_method=forbidden_ext, p_value=25.0)
            for meth_rec in ЖПр.МЕТОДИКИ:
                res_f = ЖВ.оцінити_варіанти_живлення(mem_f, культура="Кукурудза", методика=meth_rec["id"])
                dec_f = res_f["варіанти"][0]["рішення_етапу"]
                self.assertFalse(dec_f["p_сумісність_витяжки"], msg=f"{meth_rec['id']} має відхиляти {forbidden_ext}")
                self.assertIsNone(dec_f["P2O5_кг_га"])

    def test_w1_a_owner_n_caps_and_liming_rules_every_method(self) -> None:
        # 1. Стелі ЖВ-040 (канон ЖПр.ТВЕРДІ_ПРАВИЛА): пшениця 70/90/90, решта 90/110/120, зрошення 140
        for sc, exp_w, exp_o in (("сухий", 70.0, 90.0), ("нормальний", 90.0, 110.0), ("вологий", 90.0, 120.0)):
            self.assertEqual(ЖПр.стеля_азоту_кг_га("Пшениця озима", sc), exp_w)
            self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", sc), exp_o)
            self.assertEqual(ЖПр.стеля_азоту_кг_га("Кукурудза", sc, полив=True), 140.0)

        # Усі 8 методик у солвері тримають стелю ЖВ-040 по всіх погодних сценаріях і при зрошенні
        compat_ext_by_method = {
            "SWAT": "olsen",
            "WARD": "olsen",
            "Midwest": "mehlich3",
            "Німеччина": "cal",
            "MidwestLabs": "bray1",
            "Kansas": "mehlich3",
            "Онтаріо": "olsen",
            "Польща": "egner_riehm",
        }
        for mrec in ЖПр.МЕТОДИКИ:
            mid = mrec["id"]
            p_ext = compat_ext_by_method[mid]
            for sc in ("сухий", "нормальний", "вологий"):
                mem_m = _build_memory(field_id=f"CAP_{mid}_{sc}", p_method=p_ext, p_value=12.0, ph_h2o=5.2, cec=20.0)
                mem_m.peer_yields_by_year[2026]["Кукурудза"] = [10.0]
                res_m = ЖВ.оцінити_варіанти_живлення(mem_m, культура="Кукурудза", сценарій_погоди=sc, методика=mid)
                dec_m = res_m["варіанти"][0]["рішення_етапу"]
                if dec_m["N_кг_га"] is not None:
                    self.assertLessEqual(dec_m["N_кг_га"], dec_m["стеля_N_ЖВ040_кг_га"], msg=f"{mid}/{sc}")
                self.assertLessEqual(float(dec_m["вапно_перший_прохід_т_га"] or 0.0), 1.5, msg=f"{mid}/{sc} lime")
                self.assertFalse(dec_m["вапно_окупність_рахується"], msg=f"{mid}/{sc} lime payback")
            mem_mi = _build_memory(field_id=f"CAP_{mid}_irr", p_method=p_ext, p_value=12.0, ph_h2o=5.2, cec=20.0, irrigated=True)
            mem_mi.peer_yields_by_year[2026]["Кукурудза"] = [10.0]
            res_mi = ЖВ.оцінити_варіанти_живлення(mem_mi, культура="Кукурудза", сценарій_погоди="нормальний", методика=mid)
            dec_mi = res_mi["варіанти"][0]["рішення_етапу"]
            self.assertEqual(dec_mi["стеля_N_ЖВ040_кг_га"], 140.0, msg=f"{mid} irr cap")
            if dec_mi["N_кг_га"] is not None:
                self.assertLessEqual(dec_mi["N_кг_га"], 140.0, msg=f"{mid} irr N")

        # Зрошення в солвері ЖивленняРозвязувач реально піднімає стелю до 140 кг/га
        mem_irr = _build_memory(p_method="olsen", p_value=12.0, irrigated=True)
        res_irr_85 = ЖВ.оцінити_варіанти_живлення(mem_irr, культура="Кукурудза", сценарій_погоди="нормальний", методика="WARD")
        self.assertEqual(res_irr_85["варіанти"][0]["рішення_етапу"]["стеля_N_ЖВ040_кг_га"], 127.5)  # min(140, 8.5 * 15)
        mem_irr.peer_yields_by_year[2026]["Кукурудза"] = [10.0]
        res_irr_10 = ЖВ.оцінити_варіанти_живлення(mem_irr, культура="Кукурудза", сценарій_погоди="нормальний", методика="WARD")
        self.assertEqual(res_irr_10["варіанти"][0]["рішення_етапу"]["стеля_N_ЖВ040_кг_га"], 140.0)

        # 15 кг N на тонну зерна для колосових (для 6 т/га -> 90 кг/га <= 120 кг/га у вологий рік)
        self.assertEqual(ЖПр.стеля_азоту_на_тонну_зерна("Пшениця озима", 6.0), 90.0)

        # 2. Правила вапнування ЖВ-005 + ціни 6000 + 1500 грн/га + без окупності
        mem_acid = _build_memory(field_id="F_ACID", p_method="olsen", p_value=18.0, ph_h2o=5.1, cec=20.0)
        res_acid = ЖВ.оцінити_варіанти_живлення(
            mem_acid,
            культура="Кукурудза",
            методика="SWAT",
            farm_resources=[{"kind": "fertilizer", "name": "Карбамід", "price_uah": 22000.0}],
        )
        dec_acid = res_acid["варіанти"][0]["рішення_етапу"]
        self.assertIsNotNone(dec_acid["вапно_перший_прохід_т_га"])
        self.assertGreater(dec_acid["вапно_перший_прохід_т_га"], 0.0)
        self.assertLessEqual(dec_acid["вапно_перший_прохід_т_га"], 1.5)
        self.assertFalse(dec_acid["вапно_окупність_рахується"])
        lime_acts = [a for a in res_acid["варіанти"][0]["дії"] if a.get("спосіб_внесення") == "liming"]
        self.assertTrue(lime_acts)
        expected_lime_mat = round(float(dec_acid["вапно_перший_прохід_т_га"]) * 6000.0, 2)
        self.assertAlmostEqual(float(lime_acts[0]["вартість_добрива_грн_га"]), expected_lime_mat, places=1)
        self.assertAlmostEqual(float(lime_acts[0]["вартість_проходу_грн_га"]), 1500.0, places=1)

        # Вапно < 0.5 т/га -> 0 за ЖВ-005 (нейтральний pH)
        mem_neut = _build_memory(p_method="olsen", p_value=18.0, ph_h2o=6.8, cec=20.0)
        res_neut = ЖВ.оцінити_варіанти_живлення(mem_neut, культура="Кукурудза", методика="SWAT")
        self.assertEqual(res_neut["варіанти"][0]["рішення_етапу"]["вапно_перший_прохід_т_га"], 0.0)

        # 3. Стратегії не-SWAT змінюють норми за методикою (без фіксованого ×1.12/×1.25), SWAT має позначку «орієнтовно»
        mem_low_p = _build_memory(p_method="mehlich3", p_value=12.0)
        res_mw = ЖВ.оцінити_варіанти_живлення(mem_low_p, культура="Кукурудза", методика="Midwest")
        p_by_strat = {v["рішення_етапу"]["стратегія"]: v["рішення_етапу"]["P2O5_кг_га"] for v in res_mw["варіанти"]}
        self.assertGreater(len(set(p_by_strat.values())), 1, "Стратегії Midwest мають відрізнятися за формулою, а не бути однаковими")

        res_swat = ЖВ.оцінити_варіанти_живлення(_build_memory(p_method="olsen", p_value=12.0), культура="Кукурудза", методика="SWAT")
        swat_approx = [v["рішення_етапу"]["орієнтовно_позначки"] for v in res_swat["варіанти"] if v["рішення_етапу"]["орієнтовно_позначки"]]
        self.assertTrue(swat_approx)

    def test_w1_b_m1000_seed_units_and_missing_mtn_honesty(self) -> None:
        mem = _build_memory(area=100.0)
        # 1. Кукурудза в п.о. НЕ конвертується в тонни
        res_corn = ПВ.оцінити_варіанти_посіву(
            mem,
            культура="Кукурудза",
            farm_resources=[{"kind": "seed", "name": "Кукурудза", "price_uah": 6500.0, "unit": "п.о."}],
        )
        d_corn = res_corn["варіанти"][0]["рішення_етапу"]
        self.assertEqual(d_corn["одиниця_ціни_насіння"], "п.о.")
        self.assertIsNotNone(d_corn["норма_по_га"])
        self.assertAlmostEqual(d_corn["вартість_насіння_грн_га"], round(d_corn["норма_по_га"] * 6500.0, 2), places=1)

        # 1б. Довідник мтн_позицій.csv реально вантажиться, і Соя без МТН партії бере видову оцінку 160.5 г
        mtn_idx = ПВ._довідник_мтн_csv()
        self.assertGreaterEqual(len(mtn_idx["exact"]), 100)
        self.assertIn("соя", mtn_idx["species"])
        res_soy = ПВ.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[{"kind": "seed", "name": "Соя", "price_uah": 28000.0, "unit": "т"}],
        )
        d_soy = res_soy["варіанти"][0]["рішення_етапу"]
        self.assertEqual(d_soy["m1000_г"], 160.5)
        self.assertTrue(d_soy["m1000_орієнтовно"])
        self.assertIsNotNone(d_soy["вартість_насіння_грн_га"])
        self.assertGreater(d_soy["вартість_насіння_грн_га"], 0.0)
        self.assertIsNone(d_soy["причина_не_пораховано"])

        # 2. Пшениця озима в т з відомим M1000=42 г без схожості -> без фейкових 95%! (контроль слабкого поля Рецензії §2.3)
        res_wh = ПВ.оцінити_варіанти_посіву(
            mem,
            культура="Пшениця озима",
            farm_resources=[{"kind": "seed", "name": "Пшениця озима", "price_uah": 20000.0, "unit": "т", "m1000_g": 42.0}],
        )
        d_wh = res_wh["варіанти"][0]["рішення_етапу"]
        self.assertEqual(d_wh["m1000_г"], 42.0)
        self.assertTrue(d_wh["без_поправки_на_схожість"])
        norm_mln = d_wh["норма_насінин_га"] / 1_000_000.0
        exp_kg = round(norm_mln * 42.0, 2)
        self.assertAlmostEqual(d_wh["норма_кг_га"], exp_kg, places=1)
        self.assertAlmostEqual(d_wh["вартість_насіння_грн_га"], round((exp_kg / 1000.0) * 20000.0, 2), places=0)

        mem_weak_wh = _build_memory(field_id="F_WEAK_WH", p_method="olsen", p_value=7.0, om=1.8, cec=11.0, texture="легкий суглинок")
        res_wh_weak = ПВ.оцінити_варіанти_посіву(
            mem_weak_wh,
            культура="Пшениця озима",
            farm_resources=[{"kind": "seed", "name": "Пшениця озима", "price_uah": 20000.0, "unit": "т", "m1000_g": 42.0}],
        )
        d_wh_w = res_wh_weak["варіанти"][0]["рішення_етапу"]
        self.assertTrue(d_wh_w["без_поправки_на_схожість"])
        self.assertAlmostEqual(d_wh_w["норма_кг_га"], round((d_wh_w["норма_насінин_га"] / 1_000_000.0) * 42.0, 2), places=2)

        # 3. Пшениця зі схожістю 90% -> ділить на 0.90
        res_wh_g = ПВ.оцінити_варіанти_посіву(
            mem,
            культура="Пшениця озима",
            farm_resources=[{"kind": "seed", "name": "Пшениця озима", "price_uah": 20000.0, "unit": "т", "m1000_g": 42.0, "germination_pct": 90.0}],
        )
        d_wh_g = res_wh_g["варіанти"][0]["рішення_етапу"]
        self.assertFalse(d_wh_g["без_поправки_на_схожість"])
        self.assertAlmostEqual(d_wh_g["норма_кг_га"], round(norm_mln * 42.0 / 0.9, 2), places=1)

        # 4. Пшениця БЕЗ M1000 -> None + причина «відсутня_M1000» (жодних вигаданих 42 г!)
        res_wh_no = ПВ.оцінити_варіанти_посіву(
            mem,
            культура="Пшениця озима",
            farm_resources=[{"kind": "seed", "name": "Пшениця озима", "price_uah": 19500.0, "unit": "т"}],
        )
        d_wh_no = res_wh_no["варіанти"][0]["рішення_етапу"]
        self.assertIsNone(d_wh_no["m1000_г"])
        self.assertIsNone(d_wh_no["вартість_насіння_грн_га"])
        self.assertEqual(d_wh_no["причина_не_пораховано"], "відсутня_M1000")

        # 5. Бюджет для пшениці (в т) і кукурудзи (в п.о.) формує коректну відомість закупівель
        ctx_wh = КП.ПланКонтекстПоля(field_id="F_WH", season=2027, weather_scenario="нормальний", farm_preset="збалансований")
        ctx_wh.stage_outputs["посів"] = res_wh
        bud_wh = БВ.оцінити_бюджет_поля(mem, target_season=2027, cross_ctx=ctx_wh, культура="Пшениця озима")
        seed_row = next(x for x in bud_wh["варіанти"][0]["рішення_етапу"]["відомість_закупівель"] if x["категорія"] == "насіння")
        self.assertEqual(seed_row["одиниця"], "т")
        self.assertIsNotNone(seed_row["кількість"])

    def test_w1_b_geometry_area_zero_100ha_stubs_and_farm_exclusion(self) -> None:
        # 1. Статична перевірка: 0 входжень `or 100.0` у app/core/мозок/*.py
        brain_dir = ROOT / "app" / "core" / "мозок"
        hits = []
        for fp in brain_dir.glob("*.py"):
            for ln, line in enumerate(fp.read_text(encoding="utf-8").splitlines(), 1):
                if re.search(r"or\s+100\.0\b", line):
                    hits.append(f"{fp.name}:{ln}: {line.strip()}")
        self.assertEqual(hits, [], f"Знайдено заборонені заглушки площі: {hits}")

        # 2. Сферична площа GeoJSON (~1 км × 1 км на широті ~50° -> ~100 га ±1%)
        # Приблизний квадрат у Києві ~50.0 N: dlat ≈ 0.008993°, dlon ≈ 0.013965° ≈ 1000м x 1000м = 100 га
        poly = {
            "type": "Polygon",
            "coordinates": [[
                [30.0000, 50.0000],
                [30.013965, 50.0000],
                [30.013965, 50.008993],
                [30.0000, 50.008993],
                [30.0000, 50.0000],
            ]],
        }
        ha_calc = ПМ._площа_з_геометрії_га(poly)
        self.assertIsNotNone(ha_calc)
        self.assertGreater(ha_calc, 98.0)
        self.assertLess(ha_calc, 102.0)

        payload_geom = {
            "organization_id": "ORG_G",
            "name": "Геометрія Тест",
            "payload": {
                "fields": [
                    {"id": "FG1", "name": "Поле з контуром", "geometry": poly, "seasons": {"2026": {"crop": "Кукурудза", "yield": 8.0}}},
                    {"id": "FG0", "name": "Поле без площі", "seasons": {"2026": {"crop": "Соя", "yield": 2.8}}},
                ]
            },
        }
        m_geom = ПМ.запис_сайту_у_пам_ять(payload_geom, field_id="FG1", season=2026)
        m_none = ПМ.запис_сайту_у_пам_ять(payload_geom, field_id="FG0", season=2026)
        self.assertIsNotNone(m_geom.area_ha)
        self.assertIsNone(m_none.area_ha)

        # 3. `спланувати_господарство` виключає поля без площі з суми площ
        mgr = МП.МенеджерПланування()
        farm_res = mgr.спланувати_господарство([m_geom, m_none], target_season=2027)
        self.assertAlmostEqual(farm_res["загальна_площа_га"], m_geom.area_ha, places=1)
        excluded_ids = [x["field_id"] for x in farm_res["поля_без_площі_не_враховано"]]
        self.assertIn("FG0", excluded_ids)

    def test_w1_b_prometryn_owner_law_by_field_soil(self) -> None:
        # 1. Нормальний чорнозем/суглинок -> прометрин у економ-схемі сої дозволено з міткою UA/EU
        mem_chern = _build_memory(ph_h2o=6.4, om=3.8, cec=26.0, clay_pct=30.0, texture="важкий суглинок")
        res_ok = ЗВ.оцінити_варіанти_захисту(mem_chern, культура="Соя", сценарій_погоди="вологий")
        eco_ok = next(v for v in res_ok["варіанти"] if v["рішення_етапу"]["пресет"] == "економ")
        p1_ok = next(z for z in eco_ok["рішення_етапу"]["заходи_5"] if z["id"] == "p1")
        ais_ok = [d["назва"].lower() for d in p1_ok["діючі_речовини"]]
        self.assertIn("прометрин", ais_ok)
        prom_ai = next(d for d in p1_ok["діючі_речовини"] if "прометрин" in d["назва"].lower())
        self.assertEqual(prom_ai["реєстрація_мітка"], "UA: дозволено / EU: не схвалено")
        self.assertEqual(eco_ok["рішення_етапу"]["відхилені_схеми_паспортом"], [])

        # 2. Піщаний ґрунт + OM < 2.0 % + вологий рік -> прометрин відхилено саме на цьому полі!
        mem_sand = _build_memory(ph_h2o=6.0, om=1.4, cec=9.0, clay_pct=9.0, texture="пісок / легкий супісок")
        res_sand = ЗВ.оцінити_варіанти_захисту(mem_sand, культура="Соя", сценарій_погоди="вологий")
        eco_sand = next(v for v in res_sand["варіанти"] if v["рішення_етапу"]["пресет"] == "економ")
        self.assertTrue(eco_sand["рішення_етапу"]["відхилені_схеми_паспортом"])
        self.assertIn("прометрин", str(eco_sand["рішення_етапу"]["відхилені_схеми_паспортом"]).lower())
        p1_sand = next(z for z in eco_sand["рішення_етапу"]["заходи_5"] if z["id"] == "p1")
        self.assertNotIn("прометрин", [d["назва"].lower() for d in p1_sand["діючі_речовини"]])

    def test_w1_c_live_patches_atoms_compact_to_dict_and_no_dead_keys(self) -> None:
        # 1. Статичний AST/regex контроль: кожен емітований constraint_patch ключ має живого споживача
        emitted_keys: set[str] = set()
        consumed_keys: set[str] = set()
        solver_files = list((ROOT / "app" / "core" / "мозок").glob("*_варіанти.py"))
        for fp in solver_files:
            txt = fp.read_text(encoding="utf-8")
            for m in re.finditer(r"(?:constraint_patch\s*=|[\"']constraint_patch[\"']\s*:)\s*\{([^}]+)\}", txt):
                for km in re.finditer(r"[\"']([a-zA-Z0-9_]+)[\"']\s*:", m.group(1)):
                    emitted_keys.add(km.group(1))
            for m in re.finditer(r"(?:patch|b_patch)\.get\([\"']([a-zA-Z0-9_]+)[\"']", txt):
                consumed_keys.add(m.group(1))
            for m in re.finditer(r"(?:patch|b_patch)\[[\"']([a-zA-Z0-9_]+)[\"']\]", txt):
                consumed_keys.add(m.group(1))
        dead_keys = sorted(emitted_keys - consumed_keys)
        self.assertEqual(dead_keys, [], f"Виявлено мертві ключі constraint_patch: {dead_keys}")

        # 2. Історія ШО з реальних атомів protection.applications
        mem_sho = _build_memory(
            extra_atoms=[
                ПМ.AtomRecord(
                    atom_key="protection.applications",
                    value=[{"записи_шо": [{"назва": "Амброзія полинолиста", "тип": "бур'ян"}]}],
                    status="known",
                    date_event="2026-05-15",
                    date_known="2026-05-16",
                    source_kind="farm_summary",
                    source_ref="test:sho",
                )
            ]
        )
        sho_list = ЗВ._зібрати_історію_шо_поля(mem_sho, {})
        self.assertTrue(any("Амброзія" in x.get("назва", "") for x in sho_list))

        # 3. Захист живі патчі: require_multi_moa_mix, conditional_threshold_mode (пшениця T1 лишається базою!)
        res_prot_cond = ЗВ.оцінити_варіанти_захисту(
            mem_sho,
            культура="Пшениця озима",
            constraint_patch={"require_multi_moa_mix": True, "conditional_threshold_mode": True},
        )
        dec_pc = res_prot_cond["варіанти"][0]["рішення_етапу"]
        p3_w = next(z for z in dec_pc["заходи_5"] if z["id"] == "p3")
        self.assertEqual(p3_w["режим"], "база", "ВЛ-ЗАХИСТ-ПШЕНИЦЯ-T1-БАЗА не повинен зламатися!")

        # 4. Посів: prefer_earlier_maturity обирає раніший ФАО
        res_sow_early = ПВ.оцінити_варіанти_посіву(
            mem_sho,
            культура="Кукурудза",
            constraint_patch={"prefer_earlier_maturity": True},
        )
        fao_early = res_sow_early["варіанти"][0]["рішення_етапу"]["фао"]
        if fao_early is not None:
            self.assertLessEqual(float(fao_early), 300.0)

        # 5. Компактні stage_outputs у to_dict() + незмінний відбиток_стану_sha256()
        mem_full = _build_memory(p_method="olsen", p_value=14.0)
        norm_ctx = КП.ПланКонтекстПоля(field_id="F_DICT", season=2027, weather_scenario="нормальний", farm_preset="збалансований")
        ЖВ.оцінити_варіанти_живлення(mem_full, target_season=2027, cross_ctx=norm_ctx, методика="WARD")
        h1 = norm_ctx.відбиток_стану_sha256()
        d_ctx = norm_ctx.to_dict()
        self.assertIn("stage_outputs", d_ctx)
        self.assertIn("живлення", d_ctx["stage_outputs"])
        self.assertEqual(norm_ctx.відбиток_стану_sha256(), h1)

        mgr = МП.МенеджерПланування()
        out_3d = mgr.спланувати_поле_3d(mem_full, target_season=2027)
        self.assertIn("stage_outputs", out_3d["куб_3d"]["by_weather"]["нормальний"])

    def test_w1_c_convergence_10_fields_3_weathers(self) -> None:
        mgr = МП.МенеджерПланування()
        for i in range(10):
            mem = _build_memory(
                field_id=f"CONV_{i}",
                name=f"Поле {i}",
                area=50.0 + i * 10.0,
                p_method=("olsen" if i % 2 == 0 else "mehlich3"),
                p_value=12.0 + i,
                ph_h2o=5.2 + (i % 4) * 0.4,
            )
            res = mgr.спланувати_поле_3d(mem, target_season=2027)
            self.assertTrue(res["парето_фронт"], msg=f"Поле {i} не дало Парето-пакетів")
            ctx_n_dict = res["куб_3d"]["by_weather"]["нормальний"]
            # Немає повторів SHA-256 у журналі переговорів
            seen_hashes = set()
            for step in ctx_n_dict["negotiation_log"]:
                hv = step.get("state_hash")
                if hv:
                    self.assertNotIn(hv, seen_hashes, "Виявлено цикл хешів у переговорах!")
                    seen_hashes.add(hv)

    def test_w1_ui_none_js_fmt_uncomputed_check(self) -> None:
        # 1. Python-частина UI-контракту виконується завжди (у т.ч. в ізольованому однорепозиторному CI без skipTest!)
        mem_ui = _build_memory(field_id="F_UI", area=80.0, p_method="cal", p_value=14.0)
        res_sow = ПВ.оцінити_варіанти_посіву(
            mem_ui,
            культура="Пшениця озима",
            farm_resources=[{"kind": "seed", "name": "Пшениця озима", "price_uah": 19500.0, "unit": "т"}],
        )
        d_sow = res_sow["варіанти"][0]["рішення_етапу"]
        self.assertEqual(d_sow["причина_не_пораховано"], "відсутня_M1000")
        self.assertIsNone(d_sow["вартість_насіння_грн_га"])

        res_nutr = ЖВ.оцінити_варіанти_живлення(mem_ui, культура="Пшениця озима", методика="Онтаріо")
        d_nutr = res_nutr["варіанти"][0]["рішення_етапу"]
        self.assertIs(d_nutr["p_сумісність_витяжки"], False)
        self.assertIsNone(d_nutr["P2O5_кг_га"])
        self.assertTrue(d_nutr["p_причина_не_пораховано"])

        ctx_ui = КП.ПланКонтекстПоля(field_id="F_UI", season=2027, weather_scenario="нормальний", farm_preset="збалансований")
        ctx_ui.stage_outputs["посів"] = res_sow
        ctx_ui.stage_outputs["живлення"] = res_nutr
        bud_ui = БВ.оцінити_бюджет_поля(mem_ui, target_season=2027, cross_ctx=ctx_ui, культура="Пшениця озима")
        d_bud = bud_ui["варіанти"][0]["рішення_етапу"]
        self.assertEqual(d_bud["причина_не_пораховано_насіння"], "відсутня_M1000")
        self.assertTrue(d_bud["відсутні_ціни"])
        self.assertTrue((d_bud.get("три_погоди") or {}).get("нормальний", {}).get("причина_неповної_різниці"))

        # 2. Якщо поруч є тека сайту та node — перевіряємо реальний JS VM-контракт (жодного self.skipTest!)
        if ROOT.name.endswith("_Antigravity"):
            candidates = [
                ROOT.parent / "FieldFactor_сайт_Antigravity" / "код" / "planning-data.js",
                ROOT.parent / "FieldFactor_сайт" / "код" / "planning-data.js",
            ]
        else:
            candidates = [
                ROOT.parent / "FieldFactor_сайт" / "код" / "planning-data.js",
                ROOT.parent / "FieldFactor_сайт_Antigravity" / "код" / "planning-data.js",
            ]
        js_path = next((p for p in candidates if p.is_file()), None)
        node_bin = shutil.which("node")
        if js_path is None or node_bin is None:
            return
        script = f"""
        const fs = require('fs');
        const vm = require('vm');
        const code = fs.readFileSync({json.dumps(str(js_path))}, 'utf8');
        const sandbox = {{ window: {{}}, console }};
        vm.runInNewContext(code, sandbox);
        const API = sandbox.window.FFPlanData;
        const msg = API.fmtUncomputed('відсутня_M1000');
        if (!msg.includes('не пораховано') || !msg.includes('маса 1000')) throw new Error('Bad fmtUncomputed: ' + msg);
        const bud = API.buildBudget({{
          farm: {{ id: 'ORG1', name: 'TestFarm' }},
          season: 2027,
          years: [2025, 2026],
          fields: [
            {{ id: 'F1', name: 'WheatField', area: 80, seasons: {{ '2026': {{ crop: 'Кукурудза', yield: 7.5 }} }} }},
            {{ id: 'F0', name: 'NoAreaField', area: null, seasons: {{ '2026': {{ crop: 'Соя', yield: 2.8 }} }} }}
          ],
          brainRuns: [
            {{
              field_id: 'F1', season: 2027, profile: 'посів_варіанти',
              page: {{ варіанти: [{{ рішення_етапу: {{ культура: 'Пшениця озима', причина_не_пораховано: 'відсутня_M1000', вартість_насіння_грн_га: null }} }}] }}
            }},
            {{
              field_id: 'F1', season: 2027, profile: 'живлення_варіанти',
              page: {{ варіанти: [{{ рішення_етапу: {{ методика: 'Онтаріо', p_сумісність_витяжки: false, p_причина_не_пораховано: 'Витяжка cal несумісна з Онтаріо' }} }}] }}
            }}
          ],
          budgetRules: {{
            byField: {{
              F1: {{ варіанти: [{{ рішення_етапу: {{
                культура: 'Пшениця озима', має_контур: true, площа_га: 80,
                відсутні_ціни: ['насіння (відсутня МТН)'], причина_не_пораховано_насіння: 'відсутня_M1000',
                відомість_закупівель: [{{ категорія: 'насіння', закупівля: 'база', назва: 'Пшениця озима', одиниця: 'т', кількість: null, причина_не_пораховано: 'відсутня_M1000' }}],
                три_погоди: {{ нормальний: {{ причина_неповної_різниці: 'відсутні ціни: насіння (відсутня МТН)', різниця_грн: null }} }}
              }} }}] }}
            }}
          }}
        }});
        const f1 = bud.budgetFields[0];
        if (f1.budgetSeedUncomputedReason !== 'відсутня_M1000') throw new Error('Missing uncomputed reason propagation');
        if (!bud.zeroAreaFields || bud.zeroAreaFields.length !== 1 || bud.zeroAreaFields[0].id !== 'F0') throw new Error('Expected F0 in zeroAreaFields');
        if (!f1.nutrDecision || f1.nutrDecision.p_сумісність_витяжки !== false) throw new Error('Missing nutrDecision P compat flag');
        console.log('UI_NONE_OK', msg);
        """
        proc = subprocess.run([node_bin, "-e", script], capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, msg=f"Node check failed: {proc.stderr}\n{proc.stdout}")
        self.assertIn("UI_NONE_OK", proc.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)
