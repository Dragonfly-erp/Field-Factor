# -*- coding: utf-8 -*-
"""Хвиля 2 · Пакет W2-C (`S2 Посів`): Розумний підбір сортів/гібридів.

Використовує реальні локальні набори даних у `пакети_даних/сорти_2026/`:
  • `придатні_зоні_*.csv` — офіційна придатність до зон (`Степ / Лісостеп / Полісся`),
    групи стиглості, ознаки стійкості (`вовчок`, `несправжня борошниста роса`), МТН;
  • `coboru_міст_до_реєстру.csv` + `coboru_кукурудза.csv` — незалежні досліди COBORU
    (завжди зі збереженням чесного `статус_мосту`: кандидат за назвою, не доказ генотипу);
  • `книга_сівби_нових_культур.csv` — регіональні підказки щодо вікон сівби.

Додає дві детерміновані агрокліматичні моделі:
  1. Кукурудза: `ФАО × GDD (10/30 °C, Р-1) × ризик досушування Дюваля (1,16 %) × спека/VPD цвітіння`
     (при ≥5 діб `Tmax ≥ 32 °C` або `VPD > 2,5 кПа` у цвітінні — зсув ФАО у раніший бік).
  2. Соя: `фотоперіод / група стиглості × широта поля (lat)` (`000/00` на півночі, `0/I` на півдні).

Принципи: чесне незнання (`None`, якщо немає координат, погоди або `RH`), нуль вигаданих
рейтингів і пріоритет наявних у `farm_resource` позицій господарства.
"""
from __future__ import annotations

import csv
import datetime as _дт
import functools
import math
import pathlib
import re
from typing import Any

from app.core.мозок import небо_ротації as НР
from app.core.мозок import пам_ять as ПМ

ВЕРСІЯ_МОДУЛЯ = "посів_підбір/1.0-w2c"

_ТЕКА_СОРТІВ = pathlib.Path(__file__).resolve().parents[3] / "пакети_даних" / "сорти_2026"

_ФАЙЛ_ЗОНИ_ЗА_КУЛЬТУРОЮ: tuple[tuple[tuple[str, ...], str, str], ...] = (
    (("кукурудз",), "придатні_зоні_кукурудза.csv", "кукурудза"),
    (("соя", "сої", "соєв"), "придатні_зоні_соя.csv", "соя"),
    (("пшениц",), "придатні_зоні_пшениця_озима.csv", "пшениця озима"),
    (("ріпак",), "придатні_зоні_ріпак_озимий.csv", "ріпак озимий"),
    (("соняш",), "придатні_зоні_соняшник.csv", "соняшник"),
    (("горох",), "придатні_зоні_горох.csv", "горох"),
    (("жит",), "придатні_зоні_жито_озиме.csv", "жито озиме"),
    (("гречк",), "придатні_зоні_гречка.csv", "гречка"),
)

_ДІАПАЗОН_ФАО_ЗА_ЗОНОЮ: dict[str, tuple[int, int]] = {
    "Полісся": (200, 270),
    "Лісостеп": (250, 330),
    "Степ": (280, 360),
}


def _норм_назва(val: Any) -> str:
    s = str(val or "").strip().lower()
    s = s.replace("'", "").replace("’", "").replace("`", "").replace("«", "").replace("»", "").replace('"', "")
    return " ".join(s.split())


def _fnum(val: Any) -> float | None:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        fv = float(val)
        return fv if math.isfinite(fv) else None
    if isinstance(val, str):
        s = val.strip().replace(",", ".")
        if not s:
            return None
        try:
            fv = float(s)
            return fv if math.isfinite(fv) else None
        except ValueError:
            return None
    return None


def _ключ_культури_csv(культура: str | None) -> tuple[str | None, str | None]:
    low = str(культура or "").strip().lower()
    for маркери, файл, канон in _ФАЙЛ_ЗОНИ_ЗА_КУЛЬТУРОЮ:
        if any(m in low for m in маркери):
            return файл, канон
    return None, None


@functools.lru_cache(maxsize=16)
def _завантажити_придатні_зоні(файл: str) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    шлях = _ТЕКА_СОРТІВ / файл
    rows: list[dict[str, Any]] = []
    idx: dict[str, dict[str, Any]] = {}
    if not шлях.is_file():
        return rows, idx
    try:
        with шлях.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                nm = str(r.get("назва") or "").strip()
                if not nm:
                    continue
                nm_en = str(r.get("назва_мовою_заявника") or "").strip()
                rec = {
                    "назва": nm,
                    "назва_англ": nm_en,
                    "гібрид": str(r.get("гібрид") or "").strip().lower() == "так",
                    "зони": {
                        "Степ": str(r.get("Степ") or "").strip().lower() == "так",
                        "Лісостеп": str(r.get("Лісостеп") or "").strip().lower() == "так",
                        "Полісся": str(r.get("Полісся") or "").strip().lower() == "так",
                    },
                    "група_стиглості_код": str(r.get("група_стиглості_код") or "").strip(),
                    "група_стиглості": str(r.get("група_стиглості") or "").strip(),
                    "число_в_дужках": str(r.get("група_стиглості_число_в_дужках") or "").strip(),
                    "опис_стійкість_вовчок": str(r.get("опис_стійкість_вовчок") or "").strip(),
                    "опис_стійкість_нбр": str(r.get("опис_стійкість_несправжня_борошниста_роса") or "").strip(),
                    "опис_мтн": str(r.get("опис_маса_1000_насінин") or "").strip(),
                    "рік_реєстрації": str(r.get("рік_реєстрації") or "").strip(),
                    "статус_сорту": str(r.get("статус_сорту") or "").strip(),
                    "заявник": str(r.get("заявник") or "").strip(),
                    "номер_свідоцтва": str(r.get("номер_свідоцтва") or "").strip(),
                    "джерело": str(r.get("джерело") or файл),
                }
                rows.append(rec)
                nk = _норм_назва(nm)
                if nk:
                    idx.setdefault(nk, rec)
                if nm_en:
                    idx.setdefault(_норм_назва(nm_en), rec)
    except OSError:
        return [], {}
    return rows, idx


@functools.lru_cache(maxsize=1)
def _завантажити_coboru_кукурудза() -> dict[str, dict[str, Any]]:
    """Об'єднує `coboru_міст_до_реєстру.csv` (у реєстрі UA = так) із `coboru_кукурудза.csv`."""
    bridge_path = _ТЕКА_СОРТІВ / "coboru_міст_до_реєстру.csv"
    data_path = _ТЕКА_СОРТІВ / "coboru_кукурудза.csv"
    if not bridge_path.is_file() or not data_path.is_file():
        return {}
    by_coboru: dict[str, dict[str, Any]] = {}
    try:
        with data_path.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                gn = _норм_назва(r.get("гібрид_COBORU"))
                if not gn:
                    continue
                bucket = by_coboru.setdefault(gn, {"yield_ratios": [], "yield_vals": [], "years": set(), "pdfs": set()})
                yr = str(r.get("рік") or "").strip()
                if yr:
                    bucket["years"].add(yr)
                pdf = str(r.get("джерело_pdf") or "").strip()
                if pdf:
                    bucket["pdfs"].add(pdf)
                if str(r.get("ознака") or "").strip().upper() == "PLON_ZIARNA":
                    val = _fnum(r.get("значення"))
                    ref = _fnum(r.get("еталон"))
                    if val is not None:
                        bucket["yield_vals"].append(val)
                        if ref is not None and ref > 0:
                            bucket["yield_ratios"].append(100.0 * val / ref)

        out: dict[str, dict[str, Any]] = {}
        with bridge_path.open("r", encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                if str(r.get("у_реєстрі_України") or "").strip().lower() != "так":
                    continue
                g_co = str(r.get("гібрид_COBORU") or "").strip()
                n_ua = str(r.get("назва_реєстру") or "").strip()
                gn = _норм_назва(g_co)
                stat = by_coboru.get(gn) or {"yield_ratios": [], "yield_vals": [], "years": set(), "pdfs": set()}
                rel_pct = round(sum(stat["yield_ratios"]) / len(stat["yield_ratios"]), 1) if stat["yield_ratios"] else None
                mean_dt_ha = round(sum(stat["yield_vals"]) / len(stat["yield_vals"]), 1) if stat["yield_vals"] else None
                rec = {
                    "гібрид_COBORU": g_co,
                    "назва_реєстру": n_ua,
                    "спостережень": int(_fnum(r.get("спостережень_COBORU")) or 0),
                    "відносний_урожай_до_еталону_відс": rel_pct,
                    "середній_урожай_ц_га": mean_dt_ha,
                    "роки": sorted(stat["years"]),
                    "джерело_pdf": sorted(stat["pdfs"])[:2],
                    "статус_мосту": str(r.get("статус_мосту") or "кандидат за точною назвою (не доказ генотипу)"),
                }
                if n_ua:
                    out[_норм_назва(n_ua)] = rec
                if gn:
                    out.setdefault(gn, rec)
        return out
    except OSError:
        return {}


@functools.lru_cache(maxsize=1)
def _завантажити_книгу_сівби() -> list[dict[str, Any]]:
    шлях = _ТЕКА_СОРТІВ / "книга_сівби_нових_культур.csv"
    if not шлях.is_file():
        return []
    try:
        with шлях.open("r", encoding="utf-8-sig", newline="") as f:
            return [dict(r) for r in csv.DictReader(f)]
    except OSError:
        return []


def _нормалізувати_агрозону(val: Any) -> str | None:
    low = str(val or "").strip().lower()
    if not low:
        return None
    if "поліс" in low or "poliss" in low:
        return "Полісся"
    if "лісостеп" in low or "lisostep" in low or "forest-steppe" in low:
        return "Лісостеп"
    if "степ" in low or "steppe" in low:
        return "Степ"
    return None


def визначити_координати_і_агрозону(memory: ПМ.FieldMemoryView) -> dict[str, Any]:
    """Визначає широту/довготу та агрозону поля без вигадування при відсутніх даних."""
    lat: float | None = None
    lon: float | None = None
    coord_src: str | None = None

    wm = memory.weather_meta if isinstance(memory.weather_meta, dict) else {}
    if _fnum(wm.get("lat")) is not None:
        lat = _fnum(wm.get("lat"))
        lon = _fnum(wm.get("lon"))
        coord_src = "weather_meta"
    else:
        for lk in ("field.lat", "geo.lat", "lat"):
            at = memory.atoms.get(lk)
            if at is not None and _fnum(at.value) is not None:
                lat = _fnum(at.value)
                coord_src = f"atom:{lk}"
                break
        for lk in ("field.lon", "geo.lon", "lon"):
            at = memory.atoms.get(lk)
            if at is not None and _fnum(at.value) is not None:
                lon = _fnum(at.value)
                break

    агрозона: str | None = None
    zone_src = "невідомо"
    for zk in ("agrozone", "field.agrozone", "region.zone", "zone.agrozone"):
        at = memory.atoms.get(zk)
        if at is not None:
            parsed = _нормалізувати_агрозону(at.value)
            if parsed:
                агрозона = parsed
                zone_src = f"явна_агрозона_поля:{zk}"
                break

    if агрозона is None and lat is not None:
        if lat >= 50.25:
            агрозона = "Полісся"
        elif lat >= 47.8:
            агрозона = "Лісостеп"
        else:
            агрозона = "Степ"
        zone_src = "широта_weather_meta" if coord_src == "weather_meta" else f"широта:{coord_src}"

    return {
        "lat": round(lat, 4) if lat is not None else None,
        "lon": round(lon, 4) if lon is not None else None,
        "джерело_координат": coord_src,
        "агрозона": агрозона,
        "джерело_зони": zone_src,
    }


def _квантиль(vals: list[float], q: float) -> float | None:
    if not vals:
        return None
    s = sorted(vals)
    if len(s) == 1:
        return round(s[0], 2)
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return round(s[lo], 2)
    return round(s[lo] + (s[hi] - s[lo]) * (pos - lo), 2)


def _vpd_tetens_kpa(tmax_c: float, rh_pct: float) -> float:
    es = 0.6108 * math.exp((17.27 * tmax_c) / (tmax_c + 237.3))
    return max(0.0, es * max(0.0, 1.0 - max(0.0, min(100.0, rh_pct)) / 100.0))


_КЛІМАТ_СІВБИ_КЕШ: dict[tuple[Any, ...], dict[str, Any]] = {}


def _ключ_клімату_сівби(memory: ПМ.FieldMemoryView) -> tuple[Any, ...]:
    dw = memory.daily_weather_for_core if isinstance(memory.daily_weather_for_core, dict) else {}
    n_dw = len(dw)
    if n_dw > 0:
        keys_iter = list(dw.keys())
        sample_keys = tuple(keys_iter[:3] + keys_iter[-3:]) if n_dw > 6 else tuple(keys_iter)
        sample_sig = tuple(
            (
                str(k),
                (dw[k].get("Tmax"), dw[k].get("Tmin"), dw[k].get("T"), dw[k].get("RH"))
                if isinstance(dw[k], dict)
                else None,
            )
            for k in sample_keys
        )
    else:
        sample_sig = ()
    atoms = getattr(memory, "atoms", None) or {}
    ag = atoms.get("weather.gdd10_sum")
    ah = atoms.get("weather.flowering_days_ge_32c")
    av = atoms.get("weather.vpd_flowering_kpa")
    return (
        str(getattr(memory, "field_id", "")),
        n_dw,
        sample_sig,
        ag.value if ag is not None else None,
        ah.value if ah is not None else None,
        av.value if av is not None else None,
    )


def порахувати_клімат_сівби(memory: ПМ.FieldMemoryView) -> dict[str, Any]:
    """Рахує реальні GDD 10/30 °C (Р-1), дні спеки `Tmax ≥ 32 °C` та VPD у цвітінні."""
    cache_k = _ключ_клімату_сівби(memory)
    hit = _КЛІМАТ_СІВБИ_КЕШ.get(cache_k)
    if hit is not None:
        return dict(hit)
    dw = memory.daily_weather_for_core if isinstance(memory.daily_weather_for_core, dict) else {}
    by_year: dict[int, list[tuple[_дт.date, dict[str, Any]]]] = {}
    for d_str, row in dw.items():
        if not isinstance(row, dict):
            continue
        try:
            dt = _дт.date.fromisoformat(str(d_str)[:10])
        except ValueError:
            continue
        by_year.setdefault(dt.year, []).append((dt, row))

    years = sorted(by_year.keys())[-10:]
    gdd_years: list[float] = []
    heat_days_years: list[float] = []
    max_t_years: list[float] = []
    vpd_p80_years: list[float] = []
    vpd_days_years: list[float] = []
    has_rh = False

    for yr in years:
        entries = by_year[yr]
        # Повний сезон квітень–вересень: вимагаємо ≥130 діб у вікні Apr 20 – Sep 30
        season_gdd = 0.0
        season_days = 0
        fl_heat = 0
        fl_days = 0
        fl_max_t: list[float] = []
        fl_vpds: list[float] = []
        fl_vpd_hi = 0
        for dt, row in entries:
            tmax = _fnum(row.get("Tmax"))
            tmin = _fnum(row.get("Tmin"))
            if tmax is None or tmin is None:
                tv = _fnum(row.get("T"))
                if tv is not None:
                    tmax = tmin = tv
            if tmax is None or tmin is None:
                continue
            if (_дт.date(yr, 4, 15) <= dt <= _дт.date(yr, 10, 15)):
                t_hi = min(30.0, tmax)
                t_lo = max(10.0, tmin)
                season_gdd += max(0.0, (t_hi + t_lo) / 2.0 - 10.0)
                season_days += 1
            if (_дт.date(yr, 7, 10) <= dt <= _дт.date(yr, 8, 10)):
                fl_days += 1
                fl_max_t.append(tmax)
                if tmax >= 32.0:
                    fl_heat += 1
                rh = _fnum(row.get("RH"))
                if rh is not None:
                    has_rh = True
                    vpd = _vpd_tetens_kpa(tmax, rh)
                    fl_vpds.append(vpd)
                    if vpd > 2.5:
                        fl_vpd_hi += 1
        if season_days >= 130:
            gdd_years.append(round(season_gdd, 1))
        if fl_days >= 20:
            heat_days_years.append(float(fl_heat))
            if fl_max_t:
                max_t_years.append(max(fl_max_t))
            if fl_vpds:
                q80 = _квантиль(fl_vpds, 0.80)
                if q80 is not None:
                    vpd_p80_years.append(q80)
                vpd_days_years.append(float(fl_vpd_hi))

    # Атоми прямого перекриття (для сценаріїв / перевірок без повного денного ряду)
    gdd_med = _квантиль(gdd_years, 0.50)
    gdd_p20 = _квантиль(gdd_years, 0.20)
    gdd_p80 = _квантиль(gdd_years, 0.80)
    heat_med = _квантиль(heat_days_years, 0.50)
    heat_p80 = _квантиль(heat_days_years, 0.80)
    max_t_med = _квантиль(max_t_years, 0.50)
    vpd_p80 = _квантиль(vpd_p80_years, 0.80)
    vpd_days_med = _квантиль(vpd_days_years, 0.50)
    vpd_status = "пораховано_з_RH" if (has_rh and vpd_p80 is not None) else "немає_даних_RH"
    src = "daily_weather_for_core" if (gdd_years or heat_days_years) else "немає_даних_погоди"

    atom_gdd = memory.atoms.get("weather.gdd10_sum")
    gdd_spread_status = "квантилі_з_денного_ряду" if len(gdd_years) >= 3 else ("лише_медіана_без_ряду" if gdd_years else "немає_даних")
    if atom_gdd is not None and _fnum(atom_gdd.value) is not None:
        gdd_med = _fnum(atom_gdd.value)
        gdd_p20 = None
        gdd_p80 = None
        gdd_spread_status = "лише_медіана_атома_без_ряду"
        src = "atom:weather.gdd10_sum"
    atom_heat = memory.atoms.get("weather.flowering_days_ge_32c")
    if atom_heat is not None and _fnum(atom_heat.value) is not None:
        heat_med = _fnum(atom_heat.value)
        heat_p80 = heat_med
        src = f"{src}+atom:flowering_days_ge_32c" if src != "немає_даних_погоди" else "atom:weather.flowering_days_ge_32c"
    atom_vpd = memory.atoms.get("weather.vpd_flowering_kpa")
    if atom_vpd is not None and _fnum(atom_vpd.value) is not None:
        vpd_p80 = _fnum(atom_vpd.value)
        vpd_status = "atom:weather.vpd_flowering_kpa"

    res = {
        "статус": "ok" if (gdd_med is not None or heat_med is not None or vpd_p80 is not None) else "немає_даних_погоди",
        "джерело": src,
        "років_у_ряду": len(gdd_years),
        "gdd10_median": gdd_med,
        "gdd10_p20": gdd_p20,
        "gdd10_p80": gdd_p80,
        "gdd_статус_розкиду": gdd_spread_status,
        "flowering_days_ge_32c_median": heat_med,
        "flowering_days_ge_32c_p80": heat_p80,
        "max_t_flowering_median": max_t_med,
        "vpd_flowering_p80_kpa": vpd_p80,
        "vpd_days_gt_2_5_median": vpd_days_med,
        "vpd_статус": vpd_status,
    }
    if len(_КЛІМАТ_СІВБИ_КЕШ) >= 256:
        _КЛІМАТ_СІВБИ_КЕШ.clear()
    _КЛІМАТ_СІВБИ_КЕШ[cache_k] = res
    return dict(res)


def _gdd_для_фао(fao: float) -> float:
    return 1000.0 + 2.5 * (float(fao) - 200.0)


def оцінити_ризик_досушування_дуваль(fao: float | None, gdd_safe: float | None) -> dict[str, Any]:
    """Оцінка дефіциту GDD і ризику зайвої збиральної вологи (множник Дюваля 1,16 %)."""
    if fao is None or gdd_safe is None:
        return {"дефіцит_gdd": None, "надлишок_вологи_оцінка_відс": None, "високий_ризик_досушування": False}
    req = _gdd_для_фао(fao)
    deficit = max(0.0, req - float(gdd_safe))
    if deficit <= 0.0:
        return {"дефіцит_gdd": 0.0, "надлишок_вологи_оцінка_відс": 0.0, "високий_ризик_досушування": False}
    extra_moist = round(min(12.0, (deficit / 35.0) * 1.16), 2)
    return {
        "дефіцит_gdd": round(deficit, 1),
        "надлишок_вологи_оцінка_відс": extra_moist,
        "високий_ризик_досушування": extra_moist >= 1.8,
        "примітка": "Модельний індикатор ризику досушування за фактором Дюваля 1,16 % (не прогноз урожаю)",
    }


def розрахувати_модель_фао_кукурудзи(
    клімат: dict[str, Any],
    агрозона: str | None,
    *,
    сценарій_погоди: str = "нормальний",
    prefer_earlier: bool = False,
) -> dict[str, Any]:
    """Модель `ФАО × GDD (10/30 °C) × Дюваль (1,16 %) × спека/VPD цвітіння`."""
    gdd_p20 = _fnum(клімат.get("gdd10_p20"))
    gdd_med = _fnum(клімат.get("gdd10_median"))
    if gdd_p20 is not None and gdd_med is not None:
        gdd_safe = round(0.5 * gdd_p20 + 0.5 * gdd_med, 1)
        src = "gdd10_p20_med_50_50"
    elif gdd_p20 is not None:
        gdd_safe = gdd_p20
        src = "gdd10_p20"
    elif gdd_med is not None:
        gdd_safe = round(gdd_med * 0.96, 1)
        src = "gdd10_median×0.96"
    else:
        gdd_safe = None
        src = None
    gdd_cool = gdd_p20 if gdd_p20 is not None else gdd_safe
    heat_d = _fnum(клімат.get("flowering_days_ge_32c_p80"))
    if heat_d is None:
        heat_d = _fnum(клімат.get("flowering_days_ge_32c_median"))
    vpd_kpa = _fnum(клімат.get("vpd_flowering_p80_kpa"))

    if gdd_safe is not None:
        fao_max_base = max(180, min(420, int(round(200.0 + (gdd_safe - 1000.0) / 2.5))))
        fao_min_base = max(170, fao_max_base - 80)
    elif агрозона in _ДІАПАЗОН_ФАО_ЗА_ЗОНОЮ:
        fao_min_base, fao_max_base = _ДІАПАЗОН_ФАО_ЗА_ЗОНОЮ[агрозона]
        src = f"база_агрозони:{агрозона}"
    else:
        return {
            "статус": "немає_даних_погоди_і_зони",
            "джерело_діапазону": None,
            "рекомендований_фао_мін": None,
            "рекомендований_фао_макс": None,
            "gdd_безпечний": None,
            "ризик_спеки_цвітіння": False,
            "зсув_фао_через_спеку": 0,
            "рекомендація_зсув_сівби_днів": 0,
            "ризик_досушування_дуваль_380": None,
            "vpd_статус": клімат.get("vpd_статус"),
        }

    heat_stress = (
        (heat_d is not None and heat_d >= 5.0)
        or (vpd_kpa is not None and vpd_kpa > 2.5)
        or (str(сценарій_погоди).lower() == "сухий")
    )
    shift_fao = 0
    shift_sow_days = 0
    if heat_stress:
        shift_fao = -40 if ((heat_d is not None and heat_d >= 8.0) or (vpd_kpa is not None and vpd_kpa > 2.8)) else -30
        shift_sow_days = -5
    if prefer_earlier:
        shift_fao = min(shift_fao, -30)
        shift_sow_days = min(shift_sow_days, -3)

    rec_max = max(180, fao_max_base + shift_fao)
    rec_min = max(170, min(rec_max - 40, fao_min_base + shift_fao))
    return {
        "статус": "пораховано",
        "джерело_діапазону": src,
        "gdd_безпечний": round(gdd_safe, 1) if gdd_safe is not None else None,
        "gdd_p20_прохолодний": round(gdd_cool, 1) if gdd_cool is not None else None,
        "базовий_фао_мін": fao_min_base,
        "базовий_фао_макс": fao_max_base,
        "рекомендований_фао_мін": rec_min,
        "рекомендований_фао_макс": rec_max,
        "flowering_days_ge_32c": heat_d,
        "vpd_flowering_p80_kpa": vpd_kpa,
        "vpd_статус": клімат.get("vpd_статус"),
        "ризик_спеки_цвітіння": bool(heat_stress),
        "зсув_фао_через_спеку": shift_fao,
        "рекомендація_зсув_сівби_днів": shift_sow_days,
        "ризик_досушування_дуваль_380": оцінити_ризик_досушування_дуваль(380.0, gdd_cool),
    }


def розрахувати_модель_фотоперіоду_сої(
    lat: float | None,
    клімат: dict[str, Any],
    *,
    сценарій_погоди: str = "нормальний",
    prefer_earlier: bool = False,
) -> dict[str, Any]:
    """Модель `фотоперіод / група стиглості сої × широта поля (lat)`."""
    if lat is None:
        return {
            "статус": "немає_координат",
            "широта_lat": None,
            "допустимі_групи": None,
            "ризиковані_групи": None,
            "пояснення": "Широта поля відсутня — групу стиглості сої за фотоперіодом не припущено.",
        }
    if lat >= 50.0:
        groups = ["000", "00"]
        risky = ["0", "I", "II"]
        label = "Північ / Полісся (довгий літній день, короткий безморозний період)"
    elif lat >= 48.0:
        groups = ["00", "0"]
        risky = ["I", "II"]
        label = "Центр / Лісостеп"
    else:
        groups = ["00", "0"] if (str(сценарій_погоди).lower() == "сухий" or prefer_earlier) else ["0", "I"]
        risky = ["II"]
        label = "Південь / Степ (коротший літній фотоперіод, більше тепла)"

    gdd_p20 = _fnum(клімат.get("gdd10_p20"))
    if prefer_earlier and "00" not in groups and lat >= 47.0:
        groups = ["00"] + groups[:1]
    return {
        "статус": "пораховано",
        "широта_lat": round(lat, 4),
        "пояс": label,
        "допустимі_групи": groups,
        "ризиковані_групи": risky,
        "gdd10_p20": gdd_p20,
        "пояснення": f"Для {lat:.2f}° пн. ш. рекомендовані групи стиглості: {', '.join(groups)}.",
    }


def _витягти_фао(item: dict[str, Any], csv_rec: dict[str, Any] | None) -> float | None:
    fv = _fnum(item.get("фао"))
    if fv is not None and 100 <= fv <= 600:
        return fv
    if csv_rec:
        raw_num = str(csv_rec.get("число_в_дужках") or "").strip()
        m = re.search(r"\b([1-5]\d{2})\b", raw_num)
        if m:
            return float(m.group(1))
        m2 = re.search(r"(?:фао|fao)\s*[:=]?\s*([1-5]\d{2})", str(csv_rec.get("група_стиглості") or "").lower())
        if m2:
            return float(m2.group(1))
    return None


def _група_стиглості_сої(item: dict[str, Any], csv_rec: dict[str, Any] | None) -> str | None:
    blob = " ".join([
        str(item.get("стиглість") or ""),
        str((csv_rec or {}).get("група_стиглості") or ""),
        str((csv_rec or {}).get("група_стиглості_код") or ""),
        str((csv_rec or {}).get("число_в_дужках") or ""),
    ]).lower()
    if "000" in blob or "ультраран" in blob or "надран" in blob:
        return "000"
    if "00" in blob or "дуже ран" in blob or "ранньостигл" in blob or re.search(r"\bран\.", blob):
        return "00"
    if "середньоран" in blob or "сер.-ран" in blob or re.search(r"\b0\b", blob):
        return "0"
    if "середньостиг" in blob or "сер." in blob or "пізн" in blob or re.search(r"\bi\b", blob):
        return "I"
    return None


def _ознаки_стійкості_реальні(item: dict[str, Any], csv_rec: dict[str, Any] | None) -> dict[str, str]:
    merged: dict[str, str] = {}
    for k, v in (item.get("ознаки_стійкості") or {}).items():
        if k and v:
            merged[str(k)] = str(v)
    if csv_rec:
        if csv_rec.get("опис_стійкість_вовчок"):
            merged.setdefault("опис_стійкість_вовчок", csv_rec["опис_стійкість_вовчок"])
        if csv_rec.get("опис_стійкість_нбр"):
            merged.setdefault("опис_стійкість_несправжня_борошниста_роса", csv_rec["опис_стійкість_нбр"])
    # Фільтруємо записи, де прямо вказано «— відсутня» (щоб не давати хибний бонус за стійкість!)
    positive: dict[str, str] = {}
    for k, v in merged.items():
        vl = v.lower()
        if "відсутн" in vl and not any(w in vl for w in ("стійк", "толер", "висока", "раса", "a-g", "а-ж")):
            continue
        if "відсутня" in vl or "немає" in vl:
            continue
        positive[k] = v
    return positive


def підібрати_розумні_сорти(
    культура: str | None,
    memory: ПМ.FieldMemoryView,
    *,
    запит_ознаки: str | None = None,
    історія_шо: list[dict[str, Any]] | None = None,
    сценарій_погоди: str = "нормальний",
    prefer_earlier: bool = False,
    farm_seed_names: tuple[str, ...] | list[str] = (),
    force_rec_id: str | None = None,
    топ_n: int = 5,
) -> dict[str, Any]:
    """Багатокритеріальний підбір сортів/гібридів із чесними балами й джерелами."""
    geo = визначити_координати_і_агрозону(memory)
    агрозона = geo["агрозона"]
    lat = geo["lat"]
    клімат = порахувати_клімат_сівби(memory)
    is_corn = "кукурудз" in str(культура or "").lower()
    is_soy = any(w in str(культура or "").lower() for w in ("соя", "сої", "соєв"))

    fao_model = розрахувати_модель_фао_кукурудзи(клімат, агрозона, сценарій_погоди=сценарій_погоди, prefer_earlier=prefer_earlier) if is_corn else None
    soy_model = розрахувати_модель_фотоперіоду_сої(lat, клімат, сценарій_погоди=сценарій_погоди, prefer_earlier=prefer_earlier) if is_soy else None

    if not культура:
        return {
            "статус": "немає_кандидатів",
            "агрозона": агрозона,
            "широта_lat": lat,
            "клімат_сівби": клімат,
            "модель_фао_спека_vpd": fao_model,
            "модель_фотоперіоду_сої": soy_model,
            "підказки_книги_сівби": [],
            "топ_кандидати": [],
            "обраний": None,
        }

    небо = НР.завантажити_небо()
    за_культ = небо.get("cultivars_by_crop") or {}
    base_list: list[dict[str, Any]] = []
    for k_crop, items in за_культ.items():
        if НР._збіг_культури(культура, k_crop):
            base_list.extend(items)

    csv_file, crop_canon = _ключ_культури_csv(культура)
    csv_rows, csv_idx = _завантажити_придатні_зоні(csv_file) if csv_file else ([], {})
    coboru_idx = _завантажити_coboru_кукурудза() if is_corn else {}

    # Додаємо перевірені позиції з реєстру `придатні_зоні_*.csv`, якщо в `сорти.json` мало кандидатів
    seen_names = {_норм_назва(x.get("назва")) for x in base_list if x.get("назва")}
    if len(base_list) < 5 and csv_rows:
        for cr in csv_rows[:40]:
            nk = _норм_назва(cr["назва"])
            if nk and nk not in seen_names:
                seen_names.add(nk)
                base_list.append({
                    "rec_id": f"reg-{cr['номер_свідоцтва'] or nk[:16]}",
                    "назва": cr["назва"],
                    "гібрид": cr["гібрид"],
                    "зона": "+".join(z for z, ok in cr["зони"].items() if ok) or None,
                    "стиглість": cr["група_стиглості"] or None,
                    "фао": _витягти_фао({}, cr),
                    "ознаки_стійкості": {},
                    "власник": cr["заявник"],
                    "source_ref": cr["джерело"],
                })

    if not base_list:
        return {
            "статус": "немає_кандидатів",
            "агрозона": агрозона,
            "широта_lat": lat,
            "клімат_сівби": клімат,
            "модель_фао_спека_vpd": fao_model,
            "модель_фотоперіоду_сої": soy_model,
            "підказки_книги_сівби": [],
            "топ_кандидати": [],
            "обраний": None,
        }

    # Терміни шуканих ознак стійкості (від сигналу + історії ШО поля)
    q_terms: list[str] = []
    if запит_ознаки:
        q_terms.extend(t.strip().lower() for t in str(запит_ознаки).replace(",", " ").split() if len(t.strip()) >= 3)
    for sh in (історія_шо or []):
        nm_s = str(sh.get("назва") or "").lower()
        for kw in ("вовчок", "orobanche", "борошнист", "фузар", "склеротин", "фомоз", "виляг", "посух", "ірж", "септор"):
            if kw in nm_s and kw not in q_terms:
                q_terms.append(kw)
    q_terms = [t for t in q_terms if t not in ("стійкість", "стійкий", "хвороб", "гербіцид")]

    farm_norm = {_норм_назва(x) for x in (farm_seed_names or ()) if _норм_назва(x)}
    gdd_duval = (fao_model.get("gdd_p20_прохолодний") or fao_model.get("gdd_безпечний")) if fao_model else None

    scored: list[tuple[tuple[int, int, str], dict[str, Any]]] = []
    for item in base_list:
        nm_raw = str(item.get("назва") or "").strip()
        nk = _норм_назва(nm_raw)
        csv_rec = csv_idx.get(nk)
        co_rec = coboru_idx.get(nk) if coboru_idx else None

        # 1) Агрозона (+25 / -30 / 0)
        zone_pts = 0
        zone_ok: bool | None = None
        if агрозона:
            if csv_rec is not None:
                zone_ok = bool(csv_rec["зони"].get(агрозона))
                zone_pts = 25 if zone_ok else -30
            elif item.get("зона"):
                zone_ok = агрозона.lower() in str(item.get("зона")).lower()
                zone_pts = 25 if zone_ok else -30

        # 2) Стиглість / ФАО / фотоперіод (+25 макс)
        mat_pts = 0
        fao_val = _витягти_фао(item, csv_rec)
        soy_grp = _група_стиглості_сої(item, csv_rec) if is_soy else None
        drying_risk = None
        if is_corn and fao_model and fao_model.get("рекомендований_фао_мін") is not None:
            rmin = float(fao_model["рекомендований_фао_мін"])
            rmax = float(fao_model["рекомендований_фао_макс"])
            if fao_val is not None:
                drying_risk = оцінити_ризик_досушування_дуваль(fao_val, gdd_duval)
                if rmin <= fao_val <= rmax:
                    mat_pts = 25
                elif fao_val < rmin:
                    mat_pts = 15 if (prefer_earlier or fao_model.get("ризик_спеки_цвітіння")) else 10
                else:
                    over = fao_val - rmax
                    mat_pts = max(-20, int(round(12 - over * 0.45)))
            else:
                mat_pts = 0
        elif is_soy and soy_model and soy_model.get("допустимі_групи"):
            if soy_grp in soy_model["допустимі_групи"]:
                mat_pts = 25
            elif soy_grp in (soy_model.get("ризиковані_групи") or []):
                mat_pts = -20
            elif soy_grp is not None:
                mat_pts = 8
        elif prefer_earlier:
            st_txt = str(item.get("стиглість") or (csv_rec or {}).get("група_стиглості") or "").lower()
            if "ультра" in st_txt or "дуже ран" in st_txt:
                mat_pts = 20
            elif "ран" in st_txt:
                mat_pts = 15

        # 3) Генетична стійкість проти запиту / ШО поля (+25 макс)
        pos_traits = _ознаки_стійкості_реальні(item, csv_rec)
        traits_blob = " ".join(f"{k}:{v}" for k, v in pos_traits.items()).lower()
        res_pts = 0
        if q_terms and traits_blob:
            hits = sum(1 for qt in q_terms if qt in traits_blob)
            if hits > 0:
                res_pts = min(25, 12 + 8 * hits)
        elif pos_traits:
            res_pts = 6

        # 4) COBORU докази (+10 макс, лише точний міст із чесним `статус_мосту`)
        co_pts = 0
        if co_rec is not None:
            rel_y = co_rec.get("відносний_урожай_до_еталону_відс")
            co_pts = 10 if (isinstance(rel_y, (int, float)) and rel_y >= 100.0) else 6

        # 5) Наявність / ціна у `farm_resources` господарства (+15)
        farm_hit = bool(nk and nk in farm_norm)
        farm_pts = 15 if farm_hit else 0

        total_score = max(0, min(100, zone_pts + mat_pts + res_pts + co_pts + farm_pts + 20))
        is_forced = 1 if (force_rec_id and item.get("rec_id") == force_rec_id) else 0

        enriched = {
            **item,
            "фао": int(round(fao_val)) if fao_val is not None else item.get("фао"),
            "група_стиглості_сої": soy_grp,
            "ознаки_стійкості": pos_traits,
            "придатний_зоні": zone_ok,
            "агрозона_перевірена": агрозона,
            "джерело_зони": csv_rec["джерело"] if csv_rec else item.get("source_ref"),
            "ризик_досушування_дуваль": drying_risk,
            "coboru_докази": co_rec,
            "є_в_ресурсах_господарства": farm_hit,
            "бал_підбору": total_score,
            "розшифровка_балу": {
                "агрозона": zone_pts,
                "стиглість_фао_фотоперіод": mat_pts,
                "стійкість_до_шо": res_pts,
                "coboru": co_pts,
                "ресурси_господарства": farm_pts,
            },
        }
        scored.append(((is_forced, total_score, nm_raw), enriched))

    scored.sort(key=lambda t: (-t[0][0], -t[0][1], t[0][2]))
    top = [t[1] for t in scored[: max(1, int(топ_n))]]

    # Регіональні підказки з `книга_сівби_нових_культур.csv`
    hints: list[dict[str, Any]] = []
    if crop_canon:
        for row in _завантажити_книгу_сівби():
            if crop_canon.split()[0] not in str(row.get("культура") or "").lower():
                continue
            r_zone = str(row.get("зона") or "").strip()
            if агрозона and r_zone and агрозона.lower() not in r_zone.lower():
                continue
            hints.append({
                "параметр": row.get("параметр"),
                "зона": r_zone or None,
                "від": row.get("від") or None,
                "до": row.get("до") or None,
                "як_написано": row.get("як_написано") or None,
                "джерело": row.get("джерело") or None,
            })
            if len(hints) >= 3:
                break

    return {
        "статус": "підібрано",
        "агрозона": агрозона,
        "широта_lat": lat,
        "джерело_зони": geo["джерело_зони"],
        "клімат_сівби": клімат,
        "модель_фао_спека_vpd": fao_model,
        "модель_фотоперіоду_сої": soy_model,
        "підказки_книги_сівби": hints,
        "топ_кандидати": top,
        "обраний": top[0] if top else None,
    }
