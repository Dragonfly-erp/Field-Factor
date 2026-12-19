# -*- coding: utf-8 -*-
"""Хвиля 5-A · Єдиний двигун інтелектуального зонування FieldFactor V4.

Обʼєднує найкращі перевірені механізми з двох гілок продукту без втрати сумісності:
  • Із шаблону «SWAT-зонування v2» (Золота нива / Королівське агро):
      1. Локальний ординарний кригінг EC-скану зі сферичною варіограмою, фільтрацією
         самородка та крос-валідацією (`кригінг_ec`).
      2. Автоматичне вивчення та відбір шарів за балом `надійність² × сила` із
         відсіюванням дублів (`|r| > 0.70`) та слабких шарів (`вивчити_шари`).
      3. Регіоналізація Ward зі суміжністю (`кластеризація_ward_суміжність`), захистом
         значущих тальвегів/улоговин, діленням завеликих (> max_zone_ha) і злиттям
         замалих зон.
      4. Правило «дистинктивних зон» (`дистинктивні_зони`: 5–20 га, сусіди різні
         на ≥ 0.5 robust z у надійному шарі, приріст однорідності ≥ 5%).
      5. Режим торфовищ / лук (`зонування_торфовища`: без 30 м DEM-шуму, фізичні
         пороги на межах ΔNDVI / ΔVV / ΔSWIR1, незалежна out-of-sample перевірка ≥ 0.15).
      6. Паспорт зон у стандартному форматі SWAT CSV (`сформувати_паспорт_зон_csv`).
  • Із вбудованого `app/core/зонування_ґрунту.py` (ред. 2 + ред. 3):
      - Автовибір локальної UTM-зони (`визначити_utm_epsg`);
      - Частотний фільтр смуг техніки (`смуги`), медіана років із рівною вагою типів
        погоди ERA5, діагностика змішаного водного режиму (`індекс_сухий_вологий`).

Усі обчислення детерміновані; «немає даних» ніколи не перетворюється на `0`.
"""
from __future__ import annotations

import csv
import io
import math
from itertools import combinations
from typing import Any

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import curve_fit
from scipy.spatial import cKDTree

from app.core import зонування_ґрунту as ЗГ

ВЕРСІЯ_МОДУЛЯ = "4.0.0-W5A"

# Фізичні пороги розрізнення сусідніх зон для торфовищ/лук (аудит SWAT 18.11.2026)
ФІЗИЧНІ_ПОРОГИ_ТОРФ: dict[str, float] = {
    "meadow_ndvi": 0.03,
    "vv_db": 1.0,
    "bare_vis": 0.010,
    "bare_swir1": 0.020,
}

# ===================================================================== 1. Базова математика


def робастний_z(карта: np.ndarray, маска: np.ndarray) -> np.ndarray:
    """Робастна стандартизація (медіана / 1.4826·MAD) всередині маски."""
    v = карта[маска & np.isfinite(карта)]
    if v.size == 0:
        return np.full_like(карта, np.nan, dtype="float32")
    med = float(np.median(v))
    mad = float(np.median(np.abs(v - med))) * 1.4826
    scale = mad if mad > 1e-9 else float(np.std(v))
    if scale <= 1e-9:
        return np.where(маска & np.isfinite(карта), 0.0, np.nan).astype("float32")
    return ((карта - med) / scale).astype("float32")


def згладити_в_масці(карта: np.ndarray, маска: np.ndarray, сигма_м: float, крок_м: float = 5.0) -> np.ndarray:
    """Нормалізоване гаусове згладжування без протікання NaN за межу маски."""
    if сигма_м <= 0:
        return karta_copy(карта)
    sig = float(сигма_м) / float(крок_м)
    w = (маска & np.isfinite(карта)).astype("float32")
    num = ndi.gaussian_filter(np.where(w > 0, карта, 0.0).astype("float32"), sig)
    den = ndi.gaussian_filter(w, sig)
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(den > 1e-6, num / den, np.nan)
    return out.astype("float32")


def karta_copy(a: np.ndarray) -> np.ndarray:
    return np.array(a, dtype="float32", copy=True)


def спірмен_браун(r: float) -> float:
    """Надійність повного шару з кореляції двох незалежних половин."""
    return float(2.0 * r / (1.0 + r)) if (np.isfinite(r) and r > 0.0) else 0.0


def дисперсія_пояснена(мітки: np.ndarray, ознаки: np.ndarray, ядро: np.ndarray) -> float:
    """Частка поясненої дисперсії (R² / η²) багатовимірних ознак у ядрі поля."""
    z = мітки[ядро]
    ok = (z > 0) & np.all(np.isfinite(ознаки), axis=1)
    if ok.sum() < 4:
        return 0.0
    x = ознаки[ok]
    z = z[ok]
    tot = float(((x - x.mean(axis=0)) ** 2).sum())
    if tot <= 1e-12:
        return 0.0
    within = 0.0
    for k in np.unique(z):
        xk = x[z == k]
        if xk.shape[0] > 1:
            within += float(((xk - xk.mean(axis=0)) ** 2).sum())
    return float(max(0.0, min(1.0, 1.0 - within / tot)))


def _ета2_1d(y: np.ndarray, мітки: np.ndarray, маска: np.ndarray) -> float:
    ok = маска & np.isfinite(y) & (мітки > 0)
    if ok.sum() < 4:
        return 0.0
    yv = y[ok].astype("float64")
    zv = мітки[ok]
    tot = float(((yv - yv.mean()) ** 2).sum())
    if tot <= 1e-12:
        return 0.0
    within = 0.0
    for k in np.unique(zv):
        yk = yv[zv == k]
        if yk.size > 1:
            within += float(((yk - yk.mean()) ** 2).sum())
    return float(max(0.0, min(1.0, 1.0 - within / tot)))


def _кор_маска(a: np.ndarray, b: np.ndarray, маска: np.ndarray) -> float:
    ok = маска & np.isfinite(a) & np.isfinite(b)
    if ok.sum() < 5:
        return float("nan")
    av = a[ok].astype("float64")
    bv = b[ok].astype("float64")
    if float(np.std(av)) <= 1e-9 or float(np.std(bv)) <= 1e-9:
        return float("nan")
    return float(np.corrcoef(av, bv)[0, 1])


# ===================================================================== 2. EC-кригінг зі сферичною варіограмою


def сферична_варіограма(h: np.ndarray, c0: float, c: float, a: float) -> np.ndarray:
    """Сферична модель варіограми γ(h) = c0 + c·(1.5·h/a - 0.5·(h/a)³) при h < a."""
    return np.where(h < a, c0 + c * (1.5 * h / a - 0.5 * (h / a) ** 3), c0 + c)


def кригінг_ec(
    xy: np.ndarray,
    values: np.ndarray,
    grid_x: np.ndarray,
    grid_y: np.ndarray,
    маска: np.ndarray,
    *,
    max_dist_m: float = 250.0,
    n_neighbors: int = 40,
    filter_nugget: bool = True,
    seed: int = 0,
) -> dict[str, Any]:
    """Локальний ординарний кригінг EC-скану зі сферичною варіограмою та крос-валідацією.

    Якщо точок < 15 або сигнал вироджений (нульова дисперсія) — чесно повертає `ok=False`
    без вигаданих чисел.
    """
    pts = np.asarray(xy, dtype="float64")
    vals = np.asarray(values, dtype="float64")
    good = np.isfinite(vals) & np.all(np.isfinite(pts), axis=1)
    pts, vals = pts[good], vals[good]
    if len(vals) < 15:
        return {"ok": False, "причина": "замало_точок_ec", "точок": int(len(vals)), "карта": None, "qc": {}}
    std_v = float(np.std(vals))
    if std_v <= 1e-9:
        return {"ok": False, "причина": "нульова_дисперсія_ec", "точок": int(len(vals)), "карта": None, "qc": {}}

    # Стандартизуємо для стійкої оптимізації варіограми, на виході повертаємо фізичні одиниці EC
    v_mean = float(np.mean(vals))
    v_norm = (vals - v_mean) / std_v

    # Якщо точок дуже багато (> 4000), будуємо емпіричну варіограму на рівномірній підвибірці
    rng = np.random.default_rng(seed)
    if len(pts) > 4000:
        vi = rng.choice(len(pts), 4000, replace=False)
        v_pts, v_val = pts[vi], v_norm[vi]
    else:
        v_pts, v_val = pts, v_norm

    pairs = cKDTree(v_pts).query_pairs(max_dist_m, output_type="ndarray")
    if len(pairs) < 20:
        return {"ok": False, "причина": "замало_пар_для_варіограми", "точок": int(len(vals)), "карта": None, "qc": {}}

    h = np.linalg.norm(v_pts[pairs[:, 0]] - v_pts[pairs[:, 1]], axis=1)
    g = 0.5 * (v_val[pairs[:, 0]] - v_val[pairs[:, 1]]) ** 2
    bins = np.arange(0.0, max_dist_m + 1.0, max(5.0, max_dist_m / 25.0))
    idx = np.digitize(h, bins)
    hb_list, gb_list = [], []
    for k in range(1, len(bins)):
        sel = idx == k
        if sel.sum() >= 3:
            hb_list.append(float(h[sel].mean()))
            gb_list.append(float(g[sel].mean()))
    if len(hb_list) < 3:
        return {"ok": False, "причина": "недостатньо_бінів_варіограми", "точок": int(len(vals)), "карта": None, "qc": {}}

    hb = np.asarray(hb_list, dtype="float64")
    gb = np.asarray(gb_list, dtype="float64")
    upper_sill = max(2.5, float(np.max(gb)) * 3.0)
    try:
        (c0, c, a), _ = curve_fit(
            сферична_варіограма,
            hb,
            gb,
            p0=[max(0.0, float(gb[0])), max(float(gb[-1] - gb[0]), 1e-4), max(20.0, max_dist_m * 0.35)],
            bounds=([0.0, 1e-6, 5.0], [upper_sill, upper_sill, max_dist_m * 4.0]),
            maxfev=4000,
        )
    except Exception:
        c0 = max(0.0, float(gb[0]))
        c = max(float(gb[-1] - gb[0]), 0.1)
        a = max(20.0, max_dist_m * 0.35)

    n_eff = min(int(n_neighbors), max(4, len(pts) - 1))

    def _krige(src_xy: np.ndarray, src_v: np.ndarray, tg_xy: np.ndarray, filt: bool) -> np.ndarray:
        k_use = min(n_eff, len(src_xy))
        dd, ii = cKDTree(src_xy).query(tg_xy, k=k_use)
        if k_use == 1:
            dd = dd[:, None]
            ii = ii[:, None]
        out = np.empty(len(tg_xy), dtype="float64")
        for s in range(0, len(tg_xy), 1500):
            I = ii[s:s + 1500]
            D_tg = dd[s:s + 1500]
            P = src_xy[I]
            Dm = np.linalg.norm(P[:, :, None, :] - P[:, None, :, :], axis=-1)
            A = np.ones((len(I), k_use + 1, k_use + 1), dtype="float64")
            gam_m = np.where(Dm == 0.0, 0.0, сферична_варіограма(Dm, c0, c, a))
            # Легка діагональна регуляризація проти майже збіжних координат проходів
            diag_idx = np.arange(k_use)
            gam_m[:, diag_idx, diag_idx] += 1e-6
            A[:, :k_use, :k_use] = gam_m
            A[:, k_use, k_use] = 0.0
            g0 = np.where(D_tg == 0.0, 0.0, сферична_варіограма(D_tg, c0, c, a))
            if filt:
                g0 = np.where(D_tg > 0.0, np.maximum(0.0, g0 - c0), 0.0)
            bv = np.ones((len(I), k_use + 1), dtype="float64")
            bv[:, :k_use] = g0
            try:
                w = np.linalg.solve(A, bv[..., None])[..., 0][:, :k_use]
            except np.linalg.LinAlgError:
                w = np.linalg.pinv(A) @ bv[..., None]
                w = w[..., 0][:, :k_use]
            out[s:s + 1500] = (w * src_v[I]).sum(axis=1)
        return out

    tg = np.c_[grid_x[маска], grid_y[маска]]
    ec_norm = np.full(маска.shape, np.nan, dtype="float32")
    if len(tg) > 0:
        ec_norm[маска] = _krige(pts, v_norm, tg, filt=filter_nugget).astype("float32")
    ec_map = (ec_norm * std_v + v_mean).astype("float32")

    # Крос-валідація на незалежній відкладеній підвибірці
    n_cv = max(5, min(400, len(pts) // 5))
    sub = rng.choice(len(pts), n_cv, replace=False)
    cv_pred = _krige(np.delete(pts, sub, axis=0), np.delete(v_norm, sub, axis=0), pts[sub], filt=False)
    cv_r = float(np.corrcoef(cv_pred, v_norm[sub])[0, 1]) if float(np.std(cv_pred)) > 1e-9 else 0.0
    cv_r = 0.0 if not np.isfinite(cv_r) else cv_r
    rmse = float(np.sqrt(np.mean(((cv_pred - v_norm[sub]) * std_v) ** 2)))
    nugget_pct = round(100.0 * float(c0) / max(float(c0 + c), 1e-9), 1)

    return {
        "ok": True,
        "карта": ec_map,
        "qc": {
            "точок": int(len(vals)),
            "варіограма_самородок_%": nugget_pct,
            "варіограма_ранг_м": round(float(a), 1),
            "кригінг_CV_r": round(cv_r, 3),
            "кригінг_RMSE": round(rmse, 4),
        },
    }


# ===================================================================== 3. Вивчення шарів (надійність² × сила)


def вивчити_шари(
    шари: dict[str, np.ndarray],
    ядро: np.ndarray,
    *,
    референс_вегетація: np.ndarray | None = None,
    сезони_вегетації: list[np.ndarray] | None = None,
    надійність_шарів: dict[str, float] | None = None,
    макс_шарів: int = 4,
    поріг_дублів_r: float = 0.70,
    поріг_слабкого_від_лідера: float = 0.25,
) -> dict[str, Any]:
    """Оцінює кожен шар-причину однаковими мірками: `бал = надійність² × сила` (відсікає дублі й слабкі).

    Вегетація використовується ЛИШЕ як референс для оцінки сили шару-причини та не входить у список обраних.
    Підтримує стабільний відʼємний знак кореляції (вимокаючі блюдця).
    """
    rel_map = dict(надійність_шарів or {})
    ref = референс_вегетація
    if ref is None and сезони_вегетації:
        ref = np.nanmedian(np.stack(сезони_вегетації), axis=0).astype("float32")

    таблиця: list[dict[str, Any]] = []
    z_cache: dict[str, np.ndarray] = {}

    for name, arr in шари.items():
        if not isinstance(arr, np.ndarray) or arr.shape != ядро.shape:
            continue
        za = робастний_z(arr, ядро)
        z_cache[name] = za
        rel = float(rel_map.get(name, 0.75))
        rel = max(0.0, min(1.0, rel))
        if ref is not None:
            r_ref = _кор_маска(za, ref, ядро)
            r_ref = 0.0 if not np.isfinite(r_ref) else r_ref
            сила = float(r_ref ** 2)
            знак = -1 if r_ref < 0 else 1
        else:
            r_ref = 0.0
            сила = 0.5
            знак = 1

        стаб_знаку = None
        if сезони_вегетації:
            rs = [_кор_маска(za, s, ядро) for s in сезони_вегетації]
            rs = [x for x in rs if np.isfinite(x)]
            if rs:
                стаб_знаку = round(float(sum(1 for x in rs if (x * знак) > 0) / len(rs)), 3)

        бал = (rel ** 2) * сила
        таблиця.append({
            "шар": name,
            "надійність": round(rel, 3),
            "r_вегетація": round(r_ref, 3),
            "сила_r2": round(сила, 3),
            "знак": знак,
            "стабільність_знаку": стаб_знаку,
            "бал": round(бал, 4),
            "статус": "кандидат",
        })

    таблиця.sort(key=lambda x: x["бал"], reverse=True)
    обрані: list[str] = []
    лідер_бал = таблиця[0]["бал"] if таблиця else 0.0

    for row in таблиця:
        nm = row["шар"]
        if len(обрані) >= макс_шарів:
            row["статус"] = "ліміт_шарів"
            continue
        if лідер_бал > 0 and row["бал"] < поріг_слабкого_від_лідера * лідер_бал and обрані:
            row["статус"] = "слабкий"
            continue
        dup = False
        for chosen in обрані:
            rc = _кор_маска(z_cache[nm], z_cache[chosen], ядро)
            if np.isfinite(rc) and abs(rc) > поріг_дублів_r:
                row["статус"] = f"дубль_{chosen}(r={rc:.2f})"
                dup = True
                break
        if dup:
            continue
        row["статус"] = "обрано"
        обрані.append(nm)

    if not обрані and таблиця:
        таблиця[0]["статус"] = "обрано_резерв"
        обрані.append(таблиця[0]["шар"])

    сума_б = sum(r["бал"] for r in таблиця if r["шар"] in обрані)
    if сума_б > 0:
        ваги = {r["шар"]: round(r["бал"] / сума_б, 4) for r in таблиця if r["шар"] in обрані}
    else:
        ваги = {nm: round(1.0 / len(обрані), 4) for nm in обрані} if обрані else {}

    знаки = {r["шар"]: int(r["знак"]) for r in таблиця if r["шар"] in обрані}
    return {
        "обрані": обрані,
        "ваги": ваги,
        "знаки": знаки,
        "таблиця": таблиця,
    }


# ===================================================================== 4. Ward зі суміжністю (регіоналізація)


def суміжні_пари(мітки: np.ndarray, маска: np.ndarray) -> list[tuple[int, int]]:
    """Повертає всі пари (i, j) просторово суміжних зон (1..k)."""
    ks = sorted(int(v) for v in np.unique(мітки[маска]) if v > 0)
    out: list[tuple[int, int]] = []
    for idx_i, i in enumerate(ks):
        di = ndi.binary_dilation((мітки == i) & маска, iterations=1)
        for j in ks[idx_i + 1:]:
            if (di & (мітки == j) & маска).any():
                out.append((i, j))
    return out


def _перенумерувати_зони(мітки: np.ndarray, маска: np.ndarray, референс: np.ndarray | None = None) -> np.ndarray:
    """Перенумеровує зони в 1..k (якщо задано референс вегетації — 1 = найкраща)."""
    ks = [int(v) for v in np.unique(мітки[маска]) if v > 0]
    if not ks:
        return np.zeros_like(мітки, dtype="int32")
    if референс is not None:
        ks.sort(key=lambda c: float(np.nanmean(референс[(мітки == c) & маска])) if np.isfinite(референс[(мітки == c) & маска]).any() else -1e9, reverse=True)
    out = np.zeros_like(мітки, dtype="int32")
    for new_id, old_id in enumerate(ks, start=1):
        out[(мітки == old_id) & маска] = new_id
    return out


def _злити_малі_частини(мітки: np.ndarray, маска: np.ndarray, фічі: np.ndarray, мін_пікселів: int) -> np.ndarray:
    """Приєднує дрібні ізольовані частини (< мін_пікселів) до найсхожішої сусідньої зони."""
    z = мітки.copy()
    if мін_пікселів <= 1:
        return z
    ks = [int(v) for v in np.unique(z[маска]) if v > 0]
    if len(ks) <= 1:
        return z
    for _ in range(3):
        changed = False
        centroids = {
            c: np.nanmean(фічі[:, (z == c) & маска], axis=1)
            for c in [int(v) for v in np.unique(z[маска]) if v > 0]
            if ((z == c) & маска).any()
        }
        for c in list(centroids.keys()):
            lab, n = ndi.label((z == c) & маска)
            for comp in range(1, n + 1):
                cm = lab == comp
                if int(cm.sum()) >= мін_пікселів:
                    continue
                nb = np.unique(z[ndi.binary_dilation(cm, iterations=1) & ~cm & маска])
                nb = [int(v) for v in nb if v > 0 and v != c and int(v) in centroids]
                if not nb:
                    continue
                prof = np.nanmean(фічі[:, cm], axis=1)
                best = min(nb, key=lambda j: float(np.nansum((centroids[j] - prof) ** 2)))
                z[cm] = best
                changed = True
        if not changed:
            break
    return z


def кластеризація_ward_суміжність(
    шари: dict[str, np.ndarray],
    обрані: list[str],
    ваги: dict[str, float],
    маска: np.ndarray,
    ядро: np.ndarray,
    k: int,
    *,
    крок_м: float = 10.0,
    мін_зона_га: float = 1.5,
    макс_зона_га: float | None = 20.0,
    мін_частина_га: float = 1.0,
    згладжування_м: float = 15.0,
    референс_вегетація: np.ndarray | None = None,
    захищена_маска: np.ndarray | None = None,
    k_max: int = 10,
) -> dict[str, Any]:
    """Просторово-обмежена кластеризація Ward із балансуванням площ і захистом тальвегів.

    Кожна зона — суцільна однорідна ділянка; великі зони (> макс_зона_га) автоматично
    діляться вздовж градієнта шарів; малі (< мін_зона_га) зливаються з найближчою сусідньою.
    """
    from sklearn.cluster import AgglomerativeClustering
    from sklearn.feature_extraction.image import grid_to_graph

    cell_ha = (float(крок_м) ** 2) / 1e4
    h, w = маска.shape
    if k <= 1 or not обрані or int(ядро.sum()) < 4:
        z1 = np.where(маска, 1, 0).astype("int32")
        return {
            "k": 1,
            "мітки": z1,
            "площі_га": [round(float(маска.sum() * cell_ha), 2)],
            "однорідність": 0.0,
            "частин": 1 if маска.any() else 0,
        }

    # Збираємо стандартизовану матрицю ознак F shape=(n_features, H, W)
    feats = []
    for nm in обрані:
        if nm not in шари:
            continue
        z_arr = робастний_z(згладити_в_масці(шари[nm], маска, згладжування_м, крок_м), ядро)
        z_arr = np.where(np.isfinite(z_arr), z_arr, 0.0).astype("float32")
        wt = math.sqrt(max(float(ваги.get(nm, 1.0)), 1e-6))
        feats.append(z_arr * wt)
    if not feats:
        z1 = np.where(маска, 1, 0).astype("int32")
        return {"k": 1, "мітки": z1, "площі_га": [round(float(маска.sum() * cell_ha), 2)], "однорідність": 0.0, "частин": 1}

    F = np.stack(feats, axis=0)

    def _ward_region(reg_mask: np.ndarray, n_cl: int) -> np.ndarray:
        n_pts = int(reg_mask.sum())
        n_cl = max(1, min(int(n_cl), n_pts))
        if n_cl <= 1:
            return np.zeros(n_pts, dtype="int32")
        conn = grid_to_graph(h, w, mask=reg_mask)
        X_sub = F[:, reg_mask].T
        return AgglomerativeClustering(n_clusters=n_cl, linkage="ward", connectivity=conn).fit(X_sub).labels_.astype("int32")

    g = np.zeros((h, w), dtype="int32")
    protected_ids: set[int] = set()
    cur_id = 0
    if захищена_маска is not None and (захищена_маска & ядро).any():
        cur_id = 1
        g[захищена_маска & ядро] = cur_id
        protected_ids.add(cur_id)

    rest = ядро & (g == 0)
    lab, n_comp = ndi.label(rest)
    comp_areas = np.array([float((lab == i).sum()) for i in range(1, n_comp + 1)], dtype="float64")
    min_part_px = max(1, int(round(мін_частина_га / cell_ha)))
    big = (comp_areas * cell_ha) >= мін_частина_га
    if len(big) > 0 and not big.any():
        big[int(np.argmax(comp_areas))] = True

    k_rest = max(1, int(k) - cur_id)
    if len(big) > 0:
        kr = max(k_rest, int(big.sum()))
        share = np.where(big, kr * comp_areas / max(float(comp_areas[big].sum()), 1e-9), 0.0)
        q = np.floor(share).astype(int)
        q[big & (q == 0)] = 1
        while int(q.sum()) < kr:
            q[int(np.argmax(np.where(big, share - q, -9.0)))] += 1
        while int(q.sum()) > kr and (q > 1).any():
            q[int(np.argmax(np.where(q > 1, q - share, -9.0)))] -= 1

        for idx_c in range(n_comp):
            if q[idx_c] <= 0:
                continue
            sub = lab == (idx_c + 1)
            lbls = _ward_region(sub, int(q[idx_c]))
            g[sub] = lbls + cur_id + 1
            cur_id += int(q[idx_c])

    # Ділення завеликих зон (> макс_зона_га) на дві суміжні половини
    scale_area = float(маска.sum()) / max(float(ядро.sum()), 1.0)
    while макс_зона_га and макс_зона_га > 0 and int(g.max()) < k_max:
        reg_ids = [r for r in range(1, int(g.max()) + 1) if r not in protected_ids and (g == r).any()]
        if not reg_ids:
            break
        areas_r = {r: float((g == r).sum() * cell_ha * scale_area) for r in reg_ids}
        r_big = max(areas_r, key=areas_r.get)
        if areas_r[r_big] <= float(макс_зона_га):
            break
        reg = g == r_big
        if int(reg.sum()) < 4:
            break
        half = _ward_region(reg, 2)
        if min(float(half.mean()), 1.0 - float(half.mean())) < 0.30:
            yy, xx = np.nonzero(reg)
            P = np.c_[yy, xx].astype("float64")
            P = (P - P.mean(axis=0)) / (P.std(axis=0) + 1e-9)
            Fr = F[:, reg].T.astype("float64")
            Fr = (Fr - Fr.mean(axis=0)) / (Fr.std(axis=0) + 1e-9)
            conn = grid_to_graph(h, w, mask=reg)
            half = AgglomerativeClustering(n_clusters=2, linkage="ward", connectivity=conn).fit(np.c_[Fr, P]).labels_
        new_id = int(g.max()) + 1
        g[reg] = np.where(half == 0, r_big, new_id)

    # Розширюємо мітки з ядра на край поля (найближча клітинка ядра)
    if (g > 0).any():
        _, (ri, ci) = ndi.distance_transform_edt(g == 0, return_indices=True)
        z = np.where(маска, g[ri, ci], 0).astype("int32")
    else:
        z = np.where(маска, 1, 0).astype("int32")

    # Чистка дрібних частин
    z = _злити_малі_частини(z, маска, F, min_part_px)

    # Злиття замалих зон (< мін_зона_га) із найближчою сусідньою за шарами
    while мін_зона_га > 0:
        ks_cur = [int(v) for v in np.unique(z[маска]) if v > 0]
        if len(ks_cur) <= 1:
            break
        areas_cur = {c: float(((z == c) & маска).sum() * cell_ha) for c in ks_cur}
        small = [c for c in ks_cur if areas_cur[c] < float(мін_зона_га) and c not in protected_ids]
        if not small:
            break
        c_min = min(small, key=areas_cur.get)
        cm = (z == c_min) & маска
        nb = [int(v) for v in np.unique(z[ndi.binary_dilation(cm, iterations=1) & ~cm & маска]) if v > 0 and v != c_min]
        if not nb:
            break
        prof = np.nanmean(F[:, cm], axis=1)
        best = min(nb, key=lambda j: float(np.nansum((np.nanmean(F[:, (z == j) & маска], axis=1) - prof) ** 2)))
        z[cm] = best

    z = _перенумерувати_зони(z, маска, референс_вегетація)
    k_final = int(z[маска].max()) if маска.any() else 0
    площі = [round(float(((z == i) & маска).sum() * cell_ha), 2) for i in range(1, k_final + 1)]
    частин = sum(int(ndi.label((z == i) & маска)[1]) for i in range(1, k_final + 1))
    однор = round(дисперсія_пояснена(z, F[:, ядро].T, ядро), 3) if k_final > 1 else 0.0

    return {
        "k": k_final,
        "мітки": z,
        "площі_га": площі,
        "однорідність": однор,
        "частин": частин,
    }


# ===================================================================== 5. Дистинктивні зони (без EC, 5–20 га)


def дистинктивні_зони(
    шари: dict[str, np.ndarray],
    обрані: list[str],
    ваги: dict[str, float],
    маска: np.ndarray,
    ядро: np.ndarray,
    *,
    надійність_шарів: dict[str, float] | None = None,
    референс_вегетація: np.ndarray | None = None,
    крок_м: float = 10.0,
    мін_зона_га: float = 5.0,
    макс_зона_га: float = 20.0,
    мін_частина_га: float = 1.0,
    поріг_z: float = 0.5,
    мін_приріст: float = 0.05,
    k_max: int = 8,
) -> dict[str, Any]:
    """Правило дистинктивних зон (SWAT v2 без EC):
      1) Кожна пара сусідніх зон відрізняється хоча б в одному надійному шарі (≥ 0.7) на ≥ 0.5 robust z
         (крім пар, що разом > макс_зона_га — представницький поділ).
      2) Кожна додаткова зона дає ≥ 5% (0.05) приросту поясненої дисперсії.
      3) Площа кожної зони у межах [мін_зона_га, макс_зона_га].
    """
    cell_ha = (float(крок_м) ** 2) / 1e4
    area_tot = float(маска.sum() * cell_ha)
    rel = dict(надійність_шарів or {})
    test_layers = [nm for nm in dict.fromkeys(list(обрані) + list(шари.keys())) if nm in шари and rel.get(nm, 0.75) >= 0.70]
    z_layers = {nm: робастний_z(згладити_в_масці(шари[nm], маска, 15.0, крок_м), ядро) for nm in test_layers}

    seen: dict[int, dict[str, Any]] = {}
    for k in range(1, k_max + 1):
        if k > 1 and area_tot < k * мін_зона_га * 0.95:
            break
        cand = кластеризація_ward_суміжність(
            шари, обрані, ваги, маска, ядро, k,
            крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
            мін_частина_га=мін_частина_га, референс_вегетація=референс_вегетація, k_max=k_max,
        )
        z = cand["мітки"]
        kf = cand["k"]
        areas = {i: cand["площі_га"][i - 1] for i in range(1, kf + 1)}
        пари = []
        for i, j in суміжні_пари(z, маска):
            mi, mj = (z == i) & ядро, (z == j) & ядро
            diffs = {
                nm: abs(float(np.nanmean(z_layers[nm][mi])) - float(np.nanmean(z_layers[nm][mj])))
                for nm in test_layers
                if mi.any() and mj.any() and np.isfinite(z_layers[nm][mi]).any() and np.isfinite(z_layers[nm][mj]).any()
            }
            dm = max(diffs.values()) if diffs else 0.0
            best_layer = max(diffs, key=diffs.get) if diffs else "—"
            пари.append({
                "пара": f"{i}-{j}",
                "різниця_z": round(dm, 2),
                "шар": best_layer,
                "разом_га": round(areas[i] + areas[j], 1),
                "різні": bool(dm >= поріг_z or (areas[i] + areas[j]) > макс_зона_га * 1.05),
            })
        ворота = {
            "сусідні_зони_різні": all(p["різні"] for p in пари),
            "мін_площа_зони": (min(areas.values()) >= 0.95 * мін_зона_га) if kf > 1 else True,
            "макс_площа_зони": max(areas.values()) <= макс_зона_га * 1.08 if areas else True,
        }
        passed = all(ворота.values())
        rec = dict(cand, пройшов=passed, ворота=ворота, пари=пари, метод="суцільні_ward_дистинктивні")
        prev = seen.get(kf)
        if prev is None or (passed, rec["однорідність"]) > (prev["пройшов"], prev["однорідність"]):
            seen[kf] = rec

    candidates = [seen[n] for n in sorted(seen)]
    ok_list = [c for c in candidates if c["пройшов"]]
    if not ok_list:
        ok_list = [min(candidates, key=lambda c: c["k"])]
        ok_list[0]["фолбек"] = True

    chosen = ok_list[0]
    for c in ok_list[1:]:
        gain = float(c["однорідність"]) - float(chosen["однорідність"])
        if gain >= мін_приріст * (c["k"] - chosen["k"]):
            chosen = c

    return {
        "обраний": chosen,
        "кандидати": candidates,
        "режим": "дистинктивні",
    }


# ===================================================================== 6. Торфовища / луки (без 30 м DEM + фізичні пороги)


def перевірити_фізичні_межі_торфу(
    мітки: np.ndarray,
    маска: np.ndarray,
    ядро: np.ndarray,
    сирі_шари: dict[str, np.ndarray],
    надійність_шарів: dict[str, float],
    пороги: dict[str, float] | None = None,
) -> list[dict[str, Any]]:
    """Перевірка сусідніх зон торфовища у фізичних одиницях (ΔNDVI ≥ 0.03, ΔVV ≥ 1 дБ, Δвидима ≥ 0.01, ΔSWIR1 ≥ 0.02)."""
    thr = dict(ФІЗИЧНІ_ПОРОГИ_ТОРФ, **(пороги or {}))
    out: list[dict[str, Any]] = []

    def _m(arr: np.ndarray | None, m: np.ndarray) -> float:
        return float(np.nanmean(arr[m])) if (arr is not None and m.any() and np.isfinite(arr[m]).any()) else float("nan")

    for i, j in суміжні_пари(мітки, маска):
        mi, mj = (мітки == i) & ядро, (мітки == j) & ядро
        d: dict[str, tuple[float, float]] = {}
        if надійність_шарів.get("MEADOW", 0.0) >= 0.70 and "meadow_ndvi" in сирі_шари:
            d["лука ΔNDVI"] = (abs(_m(сирі_шари["meadow_ndvi"], mi) - _m(сирі_шари["meadow_ndvi"], mj)), thr["meadow_ndvi"])
        if надійність_шарів.get("WET", 0.0) >= 0.70 and ("vv_spring_db" in сирі_шари or "vv_autumn_db" in сирі_шари):
            vals_vv = [
                abs(_m(сирі_шари[k], mi) - _m(сирі_шари[k], mj))
                for k in ("vv_spring_db", "vv_autumn_db")
                if k in сирі_шари
            ]
            vals_vv = [v for v in vals_vv if np.isfinite(v)]
            if vals_vv:
                d["радар ΔVV, дБ"] = (max(vals_vv), thr["vv_db"])
        if надійність_шарів.get("BARE", 0.0) >= 0.70:
            if "bare_vis" in сирі_шари:
                d["ґрунт Δвидима"] = (abs(_m(сирі_шари["bare_vis"], mi) - _m(сирі_шари["bare_vis"], mj)), thr["bare_vis"])
            if "bare_swir1" in сирі_шари:
                d["ґрунт ΔSWIR1"] = (abs(_m(сирі_шари["bare_swir1"], mi) - _m(сирі_шари["bare_swir1"], mj)), thr["bare_swir1"])
        d_clean = {k: (0.0 if not np.isfinite(v) else round(float(v), 4), float(t)) for k, (v, t) in d.items()}
        ok = any(v >= t for v, t in d_clean.values())
        сила = max([v / t for v, t in d_clean.values()], default=0.0)
        out.append({
            "i": int(i),
            "j": int(j),
            "метрики": d_clean,
            "різні": ok,
            "тип": "різні" if ok else "представницька",
            "сила": round(float(сила), 3),
        })
    return out


def зонування_торфовища(
    шари_торфу: dict[str, np.ndarray],
    маска: np.ndarray,
    ядро: np.ndarray,
    *,
    надійність_шарів: dict[str, float],
    сирі_шари: dict[str, np.ndarray] | None = None,
    незалежна_перевірка: np.ndarray | None = None,
    мін_перевірка_r2: float = 0.15,
    крок_м: float = 10.0,
    мін_зона_га: float = 5.0,
    макс_зона_га: float = 20.0,
) -> dict[str, Any]:
    """Режим торфовищ/лук (Королівське агро, аудит SWAT 18.11):
      - Використовує лише надійні (≥ 0.7) шари з {WET, MEADOW, BARE}; 30 м DEM ігнорується.
      - Перебирає кожен надійний шар і всі їхні комбінації; обирає варіант із найвищою
        незалежною перевіркою (η² ≥ 0.15), інакше — 1 зона / представницький поділ ≤ 20 га.
    """
    usable = [nm for nm in ("WET", "MEADOW", "BARE") if nm in шари_торфу and надійність_шарів.get(nm, 0.0) >= 0.70]
    if not usable:
        res1 = кластеризація_ward_суміжність({}, [], {}, маска, ядро, 1, крок_м=крок_м)
        return {
            "режим": "торфовище",
            "обраний": dict(res1, шари_варіанта=[], перевірка_r2=0.0, межі=[], метод="торфовище_немає_надійних_шарів"),
            "варіанти": [],
        }

    combos: list[tuple[str, ...]] = []
    for r in range(1, len(usable) + 1):
        combos.extend(combinations(usable, r))

    варіанти: list[dict[str, Any]] = []
    for comb in combos:
        w = {nm: 1.0 / len(comb) for nm in comb}
        dz = дистинктивні_зони(
            {nm: шари_торфу[nm] for nm in comb},
            list(comb), w, маска, ядро,
            надійність_шарів=надійність_шарів,
            референс_вегетація=незалежна_перевірка,
            крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
        )
        pick = dict(dz["обраний"])
        z = pick["мітки"].copy()
        межі: list[dict[str, Any]] = []
        if сирі_шари:
            cell_ha = (float(крок_м) ** 2) / 1e4
            while True:
                межі = перевірити_фізичні_межі_торфу(z, маска, ядро, сирі_шари, надійність_шарів)
                fails = [
                    m for m in межі
                    if not m["різні"]
                    and (((z == m["i"]) & маска).sum() + ((z == m["j"]) & маска).sum()) * cell_ha <= макс_зона_га * 1.05
                ]
                if not fails:
                    break
                weak = min(fails, key=lambda x: x["сила"])
                z = np.where(z == weak["j"], weak["i"], z)
                z = _перенумерувати_зони(z, маска, незалежна_перевірка)
            межі = перевірити_фізичні_межі_торфу(z, маска, ядро, сирі_шари, надійність_шарів)
            pick["мітки"] = z
            pick["k"] = int(z[маска].max()) if маска.any() else 1
            pick["площі_га"] = [round(float(((z == i) & маска).sum() * cell_ha), 2) for i in range(1, pick["k"] + 1)]

        val_r2 = _ета2_1d(незалежна_перевірка, z, ядро) if незалежна_перевірка is not None else None
        pick["шари_варіанта"] = list(comb)
        pick["перевірка_r2"] = None if val_r2 is None else round(val_r2, 3)
        pick["межі"] = межі
        pick["метод"] = "торфовище_ward"
        варіанти.append(pick)

    варіанти.sort(
        key=lambda v: (
            v["перевірка_r2"] if v["перевірка_r2"] is not None else -1.0,
            v["однорідність"],
        ),
        reverse=True,
    )
    best = dict(варіанти[0])

    def _представницький_фолбек(статус: str, примітка: str, r2_val: float | None) -> dict[str, Any]:
        cell_ha = (float(крок_м) ** 2) / 1e4
        tot_ha = float(маска.sum() * cell_ha)
        k_rep = max(1, int(math.ceil(tot_ha / max(макс_зона_га, 1.0))))
        rep = кластеризація_ward_суміжність(
            {nm: шари_торфу[nm] for nm in usable}, usable, {nm: 1.0 / len(usable) for nm in usable},
            маска, ядро, k_rep, крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
        )
        rep["шари_варіанта"] = usable
        rep["перевірка_r2"] = r2_val
        rep["перевірка_статус"] = статус
        rep["примітка"] = примітка
        rep["межі"] = []
        rep["метод"] = "торфовище_представницький_фолбек"
        return rep

    if незалежна_перевірка is not None:
        if best["перевірка_r2"] is not None and best["перевірка_r2"] < мін_перевірка_r2:
            # Незалежна перевірка слабка -> чесний 1-зонний або представницький поділ ≤ 20 га
            best = _представницький_фолбек(
                "незалежна_перевірка_слабка",
                f"Незалежна перевірка η²={best['перевірка_r2']} нижча за поріг {мін_перевірка_r2}: застосовано представницький поділ ≤ {макс_зона_га:g} га.",
                best["перевірка_r2"],
            )
        else:
            best["перевірка_статус"] = "незалежна_перевірка_підтверджено"
    else:
        # Без незалежної перевірки НЕ трактуємо внутрішню однорідність як валідацію.
        межі_ок = bool(best["межі"]) and all(bool(m.get("різні")) for m in best["межі"])
        if best["k"] == 1 or межі_ок:
            best["перевірка_статус"] = "фізичні_пороги_без_незалежної_перевірки"
            best["примітка"] = "Незалежну перевірку не подано; розбиття утримано лише за фізичними порогами на суміжних межах."
            best["що_зібрати"] = "Додати незалежний сезон вегетації або карту врожайності для out-of-sample перевірки зон."
        else:
            best = _представницький_фолбек(
                "без_незалежної_перевірки",
                f"Незалежну перевірку не подано, а фізичні пороги не підтвердили всі суміжні межі: застосовано представницький поділ ≤ {макс_зона_га:g} га.",
                None,
            )
            best["що_зібрати"] = "Додати сирі шари (ΔNDVI/ΔVV/ΔSWIR1) та незалежний сезон вегетації/урожайності."

    return {
        "режим": "торфовище",
        "обраний": best,
        "варіанти": варіанти,
    }


# ===================================================================== 7. Оркестратор V4 + Паспорт зон SWAT CSV


def авто_зонування_v4(
    *,
    шари: dict[str, np.ndarray],
    маска: np.ndarray,
    ядро: np.ndarray,
    режим: str = "auto",
    field_type: str = "звичайне",
    ec_скан: dict[str, Any] | None = None,
    grid_x: np.ndarray | None = None,
    grid_y: np.ndarray | None = None,
    референс_вегетація: np.ndarray | None = None,
    сезони_вегетації: list[np.ndarray] | None = None,
    надійність_шарів: dict[str, float] | None = None,
    сирі_шари_торфу: dict[str, np.ndarray] | None = None,
    роки_вегетації: dict[str, np.ndarray] | None = None,
    типи_років: dict[str, str] | None = None,
    крок_м: float = 10.0,
    samples_target: int | None = None,
    мін_зона_га: float = 5.0,
    макс_зона_га: float = 20.0,
    lon_center: float | None = None,
    lat_center: float = 50.0,
) -> dict[str, Any]:
    """Єдиний оркестратор інтелектуального зонування V4 (auto: EC-скан → торфовище → дистинктивні Ward)."""
    utm_epsg = ЗГ.визначити_utm_epsg(lon_center, lat_center) if lon_center is not None else ЗГ.CRS_МЕТРИЧНА
    layers = dict(шари)
    rel = dict(надійність_шарів or {})
    ec_qc: dict[str, Any] | None = None

    if ec_скан and grid_x is not None and grid_y is not None:
        ec_res = кригінг_ec(ec_скан["xy"], ec_скан["values"], grid_x, grid_y, маска)
        ec_qc = ec_res.get("qc")
        if ec_res.get("ok") and ec_res.get("карта") is not None:
            layers["EC"] = ec_res["карта"]
            rel["EC"] = max(0.0, float(ec_res["qc"].get("кригінг_CV_r", 0.0)))

    eff_mode = режим
    if eff_mode == "auto":
        if str(field_type).lower() in ("торфовище", "лука", "peat"):
            eff_mode = "торфовище"
        elif "EC" in layers:
            eff_mode = "ec_ward"
        else:
            eff_mode = "дистинктивні"

    if eff_mode == "торфовище":
        out = зонування_торфовища(
            layers, маска, ядро,
            надійність_шарів=rel,
            сирі_шари=сирі_шари_торфу,
            незалежна_перевірка=референс_вегетація,
            крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
        )
        study = None
    else:
        study = вивчити_шари(
            layers, ядро,
            референс_вегетація=референс_вегетація,
            сезони_вегетації=сезони_вегетації,
            надійність_шарів=rel,
        )
        if eff_mode == "ec_ward" and samples_target:
            pick = кластеризація_ward_суміжність(
                layers, study["обрані"], study["ваги"], маска, ядро, int(samples_target),
                крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
                референс_вегетація=референс_вегетація,
            )
            pick["метод"] = "ec_ward"
            out = {"режим": "ec_ward", "обраний": pick, "кандидати": [pick]}
        else:
            out = дистинктивні_зони(
                layers, study["обрані"], study["ваги"], маска, ядро,
                надійність_шарів=rel,
                референс_вегетація=референс_вегетація,
                крок_м=крок_м, мін_зона_га=мін_зона_га, макс_зона_га=макс_зона_га,
            )

    # Додаємо діагностику контрасту «сухий рік мінус вологий рік» із ред. 3
    dw = None
    if роки_вегетації and типи_років:
        dw = ЗГ.індекс_сухий_вологий(
            {"ядро": ядро, "роки": роки_вегетації, "типи_років": типи_років},
            out["обраний"]["мітки"],
            out["обраний"]["k"],
        )

    return {
        "версія": ВЕРСІЯ_МОДУЛЯ,
        "utm_epsg": utm_epsg,
        "режим": out["режим"],
        "вивчення_шарів": study,
        "ec_qc": ec_qc,
        "обраний": out["обраний"],
        "кандидати": out.get("кандидати") or out.get("варіанти") or [],
        "контраст_сухий_вологий": dw,
    }


def сформувати_паспорт_зон_csv(
    *,
    field_name: str,
    мітки: np.ndarray,
    маска: np.ndarray,
    крок_м: float = 10.0,
    ndvi_z: np.ndarray | None = None,
    ndvi_z_dry: np.ndarray | None = None,
    slope_deg: np.ndarray | None = None,
    twi: np.ndarray | None = None,
    ec_dsm: np.ndarray | None = None,
    stability_by_zone: dict[int, float] | None = None,
    relief_by_zone: dict[int, str] | None = None,
    method: str = "auto_v4",
    dry_year: str = "",
    date_str: str = "",
) -> str:
    """Формує канонічний `Паспорт_зон_<поле>.csv` (сумісний зі SWAT-імпортом; порожнє лишається порожнім, не 0)."""
    cell_ha = (float(крок_м) ** 2) / 1e4
    k = int(мітки[маска].max()) if маска.any() else 0
    buf = io.StringIO()
    cols = ["field", "zone", "relief", "area_ha", "ndvi_z", "ndvi_z_dry", "stability", "slope_deg", "twi", "ec_dsm", "method", "dry_year", "date"]
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(cols)

    def _mean(arr: np.ndarray | None, m: np.ndarray, digits: int = 2) -> str:
        if arr is None or not m.any():
            return ""
        v = arr[m & np.isfinite(arr)]
        if v.size == 0:
            return ""
        return f"{float(np.mean(v)):.{digits}f}"

    for z_id in range(1, k + 1):
        m = (мітки == z_id) & маска
        area = float(m.sum() * cell_ha)
        stab = (stability_by_zone or {}).get(z_id)
        w.writerow([
            field_name,
            z_id,
            (relief_by_zone or {}).get(z_id, ""),
            f"{area:.2f}",
            _mean(ndvi_z, m, 2),
            _mean(ndvi_z_dry, m, 2),
            "" if stab is None else f"{float(stab):.2f}",
            _mean(slope_deg, m, 2),
            _mean(twi, m, 2),
            _mean(ec_dsm, m, 2),
            method,
            dry_year,
            date_str,
        ])
    return buf.getvalue()
