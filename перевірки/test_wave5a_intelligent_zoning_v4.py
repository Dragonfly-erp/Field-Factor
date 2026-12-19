# -*- coding: utf-8 -*-
"""Хвиля 5 · Пакет W5-A: Автотести єдиного інтелектуального зонування V4 (`зонування_інтелект.py`).

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. Локальний ординарний кригінг EC-скану зі сферичною варіограмою та крос-валідацією (`кригінг_ec`),
     плюс чесна відмова при нестачі точок або нульовій дисперсії.
  2. Вивчення шарів (`вивчити_шари`): `бал = надійність² × сила`, відсіювання дублів (`|r| > 0.7`),
     слабких шарів та підтримка відʼємного стійкого знаку (вимокаюче блюдце).
  3. Регіоналізація Ward зі суміжністю (`кластеризація_ward_суміжність`): просторова звʼязність зон,
     ділення завеликих (> max_zone_ha) і злиття замалих зон, нумерація 1 = найкраща.
  4. Режим «дистинктивні зони» (`дистинктивні_зони`): контрастне поле -> 2 зони, однорідне -> 1 зона.
  5. Режим «торфовище» (`зонування_торфовища`): без 30 м DEM, фізичні пороги на межах (ΔVV / ΔNDVI),
     незалежна out-of-sample перевірка (≥ 0.15) та чесний фолбек при слабкому сигналі.
  6. Єдиний оркестратор `авто_зонування_v4` (через `зонування_ґрунту.зонувати_інтелектуально`),
     авто-UTM, контраст сухий/вологий і канонічний паспорт зон SWAT CSV (порожнє != 0).
"""
from __future__ import annotations

import csv
import io
import pathlib
import re
import sys
import unittest

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core import зонування_ґрунту as ЗГ
from app.core import зонування_інтелект as ЗІ


class TestWave5AIntelligentZoningV4(unittest.TestCase):
    def test_01_ec_ordinary_kriging_spherical_variogram_and_honest_failure(self) -> None:
        # 1. Реалістичний EC-скан (400 точок на полі 400×400 м: ліва половина ~18 mS/m, права ~36 mS/m)
        rng = np.random.default_rng(42)
        xs = rng.uniform(0.0, 400.0, 400)
        ys = rng.uniform(0.0, 400.0, 400)
        ec_true = 18.0 + 18.0 * (1.0 / (1.0 + np.exp(-(xs - 200.0) / 35.0)))
        ec_meas = ec_true + rng.normal(0.0, 0.8, size=400)

        gx, gy = np.meshgrid(np.arange(5.0, 400.0, 10.0), np.arange(395.0, 0.0, -10.0))
        mask = np.ones(gx.shape, dtype=bool)
        res = ЗІ.кригінг_ec(np.c_[xs, ys], ec_meas, gx, gy, mask, n_neighbors=24)
        self.assertTrue(res["ok"], msg=f"Кригінг мав пройти: {res}")
        self.assertGreater(res["qc"]["кригінг_CV_r"], 0.85)
        k_map = res["карта"]
        self.assertLess(float(np.nanmean(k_map[:, :15])), 22.0)
        self.assertGreater(float(np.nanmean(k_map[:, 25:])), 32.0)

        # 2. Чесна відмова при нестачі точок і при нульовій дисперсії
        r_few = ЗІ.кригінг_ec(np.c_[xs[:5], ys[:5]], ec_meas[:5], gx, gy, mask)
        self.assertFalse(r_few["ok"])
        self.assertEqual(r_few["причина"], "замало_точок_ec")

        r_const = ЗІ.кригінг_ec(np.c_[xs[:50], ys[:50]], np.full(50, 20.0), gx, gy, mask)
        self.assertFalse(r_const["ok"])
        self.assertEqual(r_const["причина"], "нульова_дисперсія_ec")

    def test_02_layer_study_scores_dedupes_and_handles_negative_sign(self) -> None:
        rng = np.random.default_rng(7)
        mask = np.ones((30, 30), dtype=bool)
        gx = np.tile(np.linspace(-2.0, 2.0, 30, dtype="float32"), (30, 1))
        gy = np.tile(np.linspace(-2.0, 2.0, 30, dtype="float32")[:, None], (1, 30))
        veg = (gx - 0.85 * gy + 0.1 * rng.standard_normal((30, 30))).astype("float32")
        ec = (gx + 0.15 * rng.standard_normal((30, 30))).astype("float32")
        ec_dup = (ec * 1.1 + 0.05 * rng.standard_normal((30, 30))).astype("float32")  # дубль EC (|r| > 0.9)
        dep_neg = (gy + 0.15 * rng.standard_normal((30, 30))).astype("float32")       # ортогональний до EC, відʼємна кореляція з вег
        noise = rng.standard_normal((30, 30)).astype("float32")

        st = ЗІ.вивчити_шари(
            {"EC": ec, "EC_DUP": ec_dup, "RELIEF_NEG": dep_neg, "NOISE": noise},
            mask,
            референс_вегетація=veg,
            сезони_вегетації=[veg, veg + 0.1],
            надійність_шарів={"EC": 0.92, "EC_DUP": 0.90, "RELIEF_NEG": 0.85, "NOISE": 0.80},
        )
        self.assertIn("EC", st["обрані"])
        self.assertNotIn("EC_DUP", st["обрані"])
        self.assertIn("RELIEF_NEG", st["обрані"])
        self.assertEqual(st["знаки"]["RELIEF_NEG"], -1)
        self.assertNotIn("NOISE", st["обрані"])
        self.assertAlmostEqual(sum(st["ваги"].values()), 1.0, places=3)

    def test_03_ward_connectivity_contiguity_and_oversized_splitting(self) -> None:
        # Поле 60×60 клітин по 10 м = 36 га; при max_zone_ha=15 га кожна зона має бути <= ~15 га і суцільна
        mask = np.ones((60, 60), dtype=bool)
        core = np.zeros_like(mask)
        core[2:-2, 2:-2] = True
        yy, xx = np.mgrid[0:60, 0:60]
        soil = (xx / 60.0 + 0.3 * (yy / 60.0)).astype("float32")
        veg = (1.0 - xx / 60.0).astype("float32")  # ліва частина краща -> зона 1

        res = ЗІ.кластеризація_ward_суміжність(
            {"SOIL": soil}, ["SOIL"], {"SOIL": 1.0}, mask, core, k=2,
            крок_м=10.0, мін_зона_га=4.0, макс_зона_га=15.0, референс_вегетація=veg,
        )
        self.assertGreaterEqual(res["k"], 3, msg="Поле 36 га при ліміті 15 га має поділитися на ≥3 зони")
        self.assertEqual(res["частин"], res["k"], msg="Ward зі суміжністю має давати по 1 суцільній частині на зону")
        self.assertLessEqual(max(res["площі_га"]), 16.5)
        # Зона 1 має вищу середню вегетацію, ніж остання зона
        z = res["мітки"]
        self.assertGreater(float(veg[z == 1].mean()), float(veg[z == res["k"]].mean()))

    def test_04_distinct_zones_contrasting_vs_uniform_field(self) -> None:
        rng = np.random.default_rng(11)
        # 1. Контрастне поле 40×60 (24 га): чіткі 2 половини
        mask = np.ones((40, 60), dtype=bool)
        core = np.zeros_like(mask); core[2:-2, 2:-2] = True
        soil = np.zeros((40, 60), dtype="float32")
        soil[:, :30] = -1.5; soil[:, 30:] = 1.5
        soil += 0.1 * rng.standard_normal((40, 60)).astype("float32")
        res_2 = ЗІ.дистинктивні_зони(
            {"SOIL": soil}, ["SOIL"], {"SOIL": 1.0}, mask, core,
            надійність_шарів={"SOIL": 0.90}, крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_2["обраний"]["k"], 2)

        # 2. Однорідне поле 30×40 (12 га, <= 20 га): чистий слабкий шум -> чесно 1 зона (нуль вигаданих меж)
        mask_u = np.ones((30, 40), dtype=bool)
        core_u = np.zeros_like(mask_u); core_u[2:-2, 2:-2] = True
        flat = np.full((30, 40), 10.0, dtype="float32") + 0.001 * rng.standard_normal((30, 40)).astype("float32")
        res_1 = ЗІ.дистинктивні_зони(
            {"SOIL": flat}, ["SOIL"], {"SOIL": 1.0}, mask_u, core_u,
            надійність_шарів={"SOIL": 0.90}, крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_1["обраний"]["k"], 1)

    def test_05_peat_mode_physical_thresholds_and_out_of_sample_gate(self) -> None:
        rng = np.random.default_rng(19)
        mask = np.ones((40, 60), dtype=bool)  # 24 га
        core = np.zeros_like(mask); core[2:-2, 2:-2] = True
        wet = np.zeros((40, 60), dtype="float32")
        wet[:, :30] = -11.5; wet[:, 30:] = -8.5  # різниця 3 дБ (>= 1 дБ порогу!)
        wet += 0.2 * rng.standard_normal((40, 60)).astype("float32")
        val_veg = np.where(wet < -10.0, 0.75, 0.45).astype("float32") + 0.03 * rng.standard_normal((40, 60)).astype("float32")

        res_ok = ЗІ.зонування_торфовища(
            {"WET": wet, "SLOPE": np.zeros_like(wet)}, mask, core,
            надійність_шарів={"WET": 0.88, "SLOPE": 0.99},  # SLOPE ігнорується на торфовищі!
            сирі_шари={"vv_spring_db": wet},
            незалежна_перевірка=val_veg,
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_ok["обраний"]["k"], 2)
        self.assertEqual(res_ok["обраний"]["шари_варіанта"], ["WET"])
        self.assertGreater(res_ok["обраний"]["перевірка_r2"], 0.50)

        # Коли незалежна перевірка не підтверджує (випадковий шум, R² < 0.15) -> представницький фолбек
        noise_veg = rng.standard_normal((40, 60)).astype("float32")
        res_fb = ЗІ.зонування_торфовища(
            {"WET": wet}, mask, core,
            надійність_шарів={"WET": 0.88},
            сирі_шари={"vv_spring_db": wet},
            незалежна_перевірка=noise_veg,
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertEqual(res_fb["обраний"]["метод"], "торфовище_представницький_фолбек")
        self.assertEqual(res_fb["обраний"]["перевірка_статус"], "незалежна_перевірка_слабка")

    def test_05b_peat_mode_without_independent_validation_honest_status(self) -> None:
        rng = np.random.default_rng(23)
        mask = np.ones((40, 60), dtype=bool)  # 24 га
        core = np.zeros_like(mask); core[2:-2, 2:-2] = True
        wet_strong = np.zeros((40, 60), dtype="float32")
        wet_strong[:, :30] = -11.5; wet_strong[:, 30:] = -8.5  # ΔVV = 3 дБ >= 1.0 дБ
        wet_strong += 0.2 * rng.standard_normal((40, 60)).astype("float32")

        # 1. Контрастне поле, усі межі проходять фізичні пороги, але незалежної перевірки немає
        res_phys = ЗІ.зонування_торфовища(
            {"WET": wet_strong}, mask, core,
            надійність_шарів={"WET": 0.88},
            сирі_шари={"vv_spring_db": wet_strong},
            незалежна_перевірка=None,
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertIsNone(res_phys["обраний"]["перевірка_r2"])
        self.assertEqual(res_phys["обраний"]["перевірка_статус"], "фізичні_пороги_без_незалежної_перевірки")
        self.assertIn("що_зібрати", res_phys["обраний"])

        # 2. Без сирих шарів і без незалежної перевірки -> межі не доведено -> чесний фолбек ≤ 20 га
        res_no_raw = ЗІ.зонування_торфовища(
            {"WET": wet_strong}, mask, core,
            надійність_шарів={"WET": 0.88},
            сирі_шари=None,
            незалежна_перевірка=None,
            крок_м=10.0, мін_зона_га=5.0, макс_зона_га=20.0,
        )
        self.assertIsNone(res_no_raw["обраний"]["перевірка_r2"])
        self.assertEqual(res_no_raw["обраний"]["метод"], "торфовище_представницький_фолбек")
        self.assertEqual(res_no_raw["обраний"]["перевірка_статус"], "без_незалежної_перевірки")
        self.assertLessEqual(max(res_no_raw["обраний"]["площі_га"]), 21.5)

    def test_06_orchestrator_swat_passport_csv_and_clean_vocab(self) -> None:
        mask = np.ones((40, 50), dtype=bool)  # 20 га
        core = np.zeros_like(mask); core[2:-2, 2:-2] = True
        soil = np.zeros((40, 50), dtype="float32"); soil[:, :25] = -1.2; soil[:, 25:] = 1.2
        dry = np.where(soil < 0, 0.8, 0.2).astype("float32")
        wet = np.where(soil < 0, 0.7, 0.3).astype("float32")

        res = ЗГ.зонувати_інтелектуально(
            шари={"SOIL": soil},
            маска=mask,
            ядро=core,
            референс_вегетація=(dry + wet) / 2.0,
            надійність_шарів={"SOIL": 0.90},
            роки_вегетації={"2020": dry, "2021": wet},
            типи_років={"2020": "сухий", "2021": "вологий"},
            крок_м=10.0,
            lon_center=28.4,  # Поділля -> UTM 32635
            lat_center=49.2,
        )
        self.assertEqual(res["utm_epsg"], 32635)
        self.assertEqual(res["режим"], "дистинктивні")
        self.assertEqual(res["обраний"]["k"], 2)
        self.assertTrue(res["контраст_сухий_вологий"]["доступно"])

        csv_txt = ЗІ.сформувати_паспорт_зон_csv(
            field_name="Ковбаски",
            мітки=res["обраний"]["мітки"],
            маска=mask,
            крок_м=10.0,
            ndvi_z=(dry + wet) / 2.0,
            ec_dsm=None,  # без EC -> має бути порожній рядок, НЕ 0!
            method="auto_v4",
            date_str="2026-12-19",
        )
        rows = list(csv.DictReader(io.StringIO(csv_txt)))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["ec_dsm"], "")
        self.assertAlmostEqual(float(rows[0]["area_ha"]) + float(rows[1]["area_ha"]), 20.0, places=1)

        # Заборонена лексика = 0
        src_txt = (ROOT / "app" / "core" / "зонування_інтелект.py").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"прибут|скаут", src_txt, re.IGNORECASE))


if __name__ == "__main__":
    unittest.main()
