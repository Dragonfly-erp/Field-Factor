# -*- coding: utf-8 -*-
"""Хвиля 7 · Пакет W7-B4 (пошта 002): тести захисту ціни насіння від препаратів
(СідОн Соя ≠ Соя), спільного `_pipe_norm_ctx` для єдиної культури на всіх кроках S1..S7
та заборони `0 грн/га` у таблиці `три_погоди` звіту Власника.
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.мозок import звіт_поля_власника as ЗВ  # noqa: E402
from app.core.мозок import пам_ять as ПМ  # noqa: E402
from app.core.мозок import посів_варіанти as ПС  # noqa: E402
from app.core.мозок import шлюз_і_черга as ШЧ  # noqa: E402


def _make_memory(prev_crop: str = "Кукурудза", *, seed_area: float = 38.5) -> ПМ.FieldMemoryView:
    ring = [[[30.0, 50.0], [30.01, 50.0], [30.01, 50.01], [30.0, 50.01], [30.0, 50.0]]]
    zones = [
        {"назва": "Зона 1", "площа_га": seed_area / 2, "pH_H2O": 6.4, "OM": 2.4, "CEC": 14.0, "P_bray": 20.0, "P_метод": "bray1", "K": 140.0, "S": 10.0},
        {"назва": "Зона 2", "площа_га": seed_area / 2, "pH_H2O": 6.2, "OM": 2.1, "CEC": 13.0, "P_bray": 18.0, "P_метод": "bray1", "K": 120.0, "S": 9.0},
    ]
    raw = {
        "organization": {"id": "org_w7b4", "name": "Тест W7-B4"},
        "field": {
            "id": "fld_10301",
            "name": "10301",
            "area_ha": seed_area,
            "geometry": {"type": "Polygon", "coordinates": ring},
            "soil": {"zones": zones, "pH_H2O": 6.3, "OM": 2.25},
            "seasons": {
                "2023": {"crop": "Пшениця озима", "yield": 6.2},
                "2024": {"crop": "Кукурудза", "yield": 9.1},
                "2025": {"crop": prev_crop, "yield": 8.8},
            },
        },
    }
    mem = ПМ.експорт_шлюзу_у_пам_ять(raw, season=2025)
    mem.area_ha = seed_area
    mem.soil_zones = list(zones)
    mem.peer_yields_by_year = {2024: {"Кукурудза": [9.1]}, 2025: {prev_crop: [8.8]}}
    return mem


class _DummyGateway:
    def __init__(self) -> None:
        self.written: dict[str, dict] = {}

    def викликати(self, action: str, payload: dict) -> dict:
        if action == "reference":
            return {"records": []}
        if action == "owner_rules":
            return {"rules": []}
        if action == "write_run":
            self.written[str(payload.get("profile"))] = payload
            return {"ok": True, "id": len(self.written)}
        return {}


class TestWave7B4SeedMatchAndPipeCtxCrop(unittest.TestCase):
    def test_01_seed_price_ignores_pesticide_sidon_soya(self) -> None:
        mem = _make_memory(prev_crop="Кукурудза")
        # Карта з препаратом СідОн Соя (797.53 грн/кг) і реальним насінням АСУКА (36000 грн/т)
        res = ПС.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[
                {"name": "СідОн Соя", "kind": "pesticide", "price_uah": 797.53, "unit": "кг"},
                {"name": "АСУКА", "kind": "seed", "price_uah": 36000.0, "unit": "т", "m1000_g": 170.0},
            ],
        )
        v0 = res["варіанти"][0]
        d0 = v0["рішення_етапу"]
        self.assertEqual(d0["ціна_т_грн"], 36000.0)
        self.assertIsNotNone(d0["вартість_насіння_грн_га"])
        self.assertEqual(v0["гроші"]["без_ціни"], [])

        # Якщо є ЛИШЕ препарат (без жодного насіння) — ціна насіння має бути None!
        res_only_pest = ПС.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[
                {"name": "СідОн Соя", "kind": "pesticide", "price_uah": 797.53, "unit": "кг"},
                {"name": "Протруйник Соя Плюс", "kind": "протруйник", "price_uah": 120.0, "unit": "л"},
            ],
        )
        vp = res_only_pest["варіанти"][0]
        dp = vp["рішення_етапу"]
        self.assertIsNone(dp["ціна_т_грн"])
        self.assertIsNone(dp["вартість_насіння_грн_га"])
        self.assertIsNone(vp["гроші"]["базова_грн_га"])
        self.assertTrue(vp["гроші"]["без_ціни"])

        # Перевірка, що навіть при kind="seed" нечіткий збіг не ловить чужий сорт зі словом-частиною
        res_sub = ПС.оцінити_варіанти_посіву(
            mem,
            культура="Соя",
            farm_resources=[
                {"name": "СояКорм", "kind": "seed", "price_uah": 55000.0, "unit": "т", "m1000_g": 170.0},
            ],
        )
        self.assertIsNone(res_sub["варіанти"][0]["рішення_етапу"]["ціна_т_грн"])

    def test_02_single_pipe_ctx_same_crop_across_all_steps(self) -> None:
        mem = _make_memory(prev_crop="Кукурудза")
        gw = _DummyGateway()
        handler = ШЧ.ОбробникЧергиМозку(gw, default_season=2025)
        handler._ресурси_для_живлення = lambda org_id: {"farm_resources": []}  # type: ignore[method-assign]

        from app.core.мозок import менеджер_планування as МПл  # noqa: PLC0415

        orig_run = МПл.МенеджерПланування.прогнати_сценарій_поля
        call_count = {"n": 0}

        def _counting_run(self_mgr, *a, **kw):
            call_count["n"] += 1
            return orig_run(self_mgr, *a, **kw)

        job_cache: dict = {}
        with mock.patch.object(МПл.МенеджерПланування, "прогнати_сценарій_поля", _counting_run):
            for prof in (
                "розбір_сезону",
                "ротація_варіанти",
                "посів_варіанти",
                "живлення_варіанти",
                "захист_варіанти",
                "обробіток_варіанти",
                "збирання_варіанти",
                "бюджет_варіанти",
            ):
                handler._записати_профіль(mem, prof, job_cache=job_cache)

        self.assertEqual(call_count["n"], 1, msg="Спільний _pipe_norm_ctx має рахуватися РІВНО один раз на поле")

        def _crop_of(prof_name: str) -> str | None:
            pg = (gw.written.get(prof_name) or {}).get("page") or {}
            vs = pg.get("варіанти") or []
            if not vs:
                return None
            dec = vs[0].get("рішення_етапу") or {}
            return dec.get("культура_сезону") or dec.get("культура")

        crop_bud = _crop_of("бюджет_варіанти")
        self.assertTrue(crop_bud, msg="Бюджет має повернути культуру плану")
        for prof in ("ротація_варіанти", "посів_варіанти", "живлення_варіанти", "захист_варіанти", "обробіток_варіанти", "збирання_варіанти"):
            self.assertEqual(
                _crop_of(prof),
                crop_bud,
                msg=f"Крок {prof} ({_crop_of(prof)!r}) розійшовся з бюджетом ({crop_bud!r})",
            )

    def test_03_owner_report_weather_table_no_zero_cost(self) -> None:
        profs = {
            "розбір_сезону": {"поле": {"season": 2026}, "сила_поля": {"мірило_сезону": {"центр_т_га": 5.2}}},
            "бюджет_варіанти": {
                "варіанти": [{
                    "рішення_етапу": {
                        "культура": "Кукурудза",
                        "відсутні_ціни": ["добрива"],
                        "три_погоди": {
                            "сухий": {"виручка_грн_га": 61725, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                            "нормальний": {"виручка_грн_га": 73500, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                            "вологий": {"виручка_грн_га": 78675, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                        },
                    },
                }],
            },
        }
        rep = ЗВ.побудувати_звіт_поля_власника("Воронів 1", profs, господарство="Королівське агро")
        for wr in rep["план_і_бюджет"]["три_погоди"]:
            self.assertEqual(wr["витрати"], "немає даних", msg=f"{wr['сценарій']}: {wr['витрати']}")
            self.assertEqual(wr["різниця_га"], "немає даних")

    def test_04_build_owner_field_report_counts_db_weather_and_catches_zero_cost(self) -> None:
        bundle = [
            {
                "назва_поля": "Поле з погодою з БД",
                "господарство": "Дитятки",
                "архетип": "мінеральне",
                "площа_га": 40.0,
                "має_аналіз_ґрунту": True,
                "профілі": {
                    "розбір_сезону": {
                        "поле": {"season": 2026, "crop": "Соя"},
                        "сила_поля": {"факт_т_га": 3.1, "мірило_сезону": {"центр_т_га": 2.9, "вилка_т_га": [2.2, 3.5]}},
                    },
                    "бюджет_варіанти": {
                        "варіанти": [{
                            "рішення_етапу": {
                                "культура": "Соя",
                                "відсутні_ціни": ["захист"],
                                "три_погоди": {
                                    "сухий": {"виручка_грн_га": 40000, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                                    "нормальний": {"виручка_грн_га": 48000, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                                    "вологий": {"виручка_грн_га": 52000, "витрати_усього_грн_га": 0, "різниця_грн_га": None},
                                },
                            },
                        }],
                    },
                },
            }
        ]
        with tempfile.TemporaryDirectory() as td:
            bp = Path(td) / "b.json"
            hp = Path(td) / "r.html"
            bp.write_text(json.dumps(bundle, ensure_ascii=False), encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, "-X", "utf8", "-B", str(ROOT / "scripts" / "build_owner_field_report.py"), "--bundle", str(bp), "--out-html", str(hp)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, msg=proc.stdout + proc.stderr)
            meta = json.loads(proc.stdout.strip().splitlines()[-1])
            self.assertTrue(meta["ok"])
            self.assertEqual(meta["weather_attached"], 1)
            self.assertEqual(meta["zero_costs"], [])


if __name__ == "__main__":
    unittest.main()
