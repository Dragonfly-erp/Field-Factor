# -*- coding: utf-8 -*-
"""Твердий фізичний обчислювач висоти снігового покриву на землі та зимового промерзання для `ПЛ-008`.

Виконує п. 7 завдання 2 Кроку 1 пакту «мозок поля» (зауваження 3 приймання):
  • працює ПЕРЕД чотиризначним рушієм умов (`рушій.py` лишається 100 % вільним від агрономії та фізики);
  • приймає добовий ряд погоди в обох форматах бази сайту:
      1) Copernicus / Open-Meteo (має явний снігопад `snowfall_cm` / `сніг_см`, дощ `дощ`, `T`, `Tmin`, `Tmax`, `Tsoil`);
      2) ERA5 / ECMWF український формат через `;` (має опади `P` у мм та `T`, `Tmin`, `Tmax`, з яких тверді опади
         виділяються за фазовим переходом температури [-0,5; +1,5] °C, 1 мм SWE ≈ 1,0 см свіжого снігу);
  • моделює хронологічне накопичення снігу, ущільнення покриву з часом, сублімацію на морозі та градусо-денне
    танення (узгоджене з правилом В-1 `вода.py`: ~2,0–2,5 мм SWE / (°C·доба) + денне радіаційне підтавання й дощ по снігу);
  • перевіряє захист вузла кущення озимих (`ПОРІГ_ЗАХИСНОГО_СНІГУ_СМ = 5,0 см` та фізичну температуру ґрунту 0–7 см
    `Tsoil > -5,0 °C`, коли вона відома) і обчислює детермінований атом `weather.winter_min_temp_snowless_c`.
"""
from __future__ import annotations

import math
from typing import Any

ПОРІГ_ЗАХИСНОГО_СНІГУ_СМ = 5.0
ПОРІГ_БЕЗПЕЧНОГО_ҐРУНТУ_C = -5.0
МІН_ЗИМОВИХ_ДІБ_ДЛЯ_ВИСНОВКУ = 75


def частка_твердих_опадів(t_mean_c: float | None, t_min_c: float | None = None) -> float:
    """Частка снігу у добових опадах за відсутності явного каналу `snowfall_cm`:
    1,0 при T ≤ -0,5 °C; 0,0 при T ≥ +1,5 °C; лінійний перехід у проміжку (-0,5; +1,5) °C."""
    t_eff = t_mean_c
    if t_eff is None and t_min_c is not None:
        t_eff = float(t_min_c) + 2.0
    if t_eff is None:
        return 0.0
    t = float(t_eff)
    if t <= -0.5:
        return 1.0
    if t >= 1.5:
        return 0.0
    return round((1.5 - t) / 2.0, 4)


def симулювати_висоту_снігу_по_добах(
    добові: dict[str, dict[str, Any]],
    *,
    записувати_в_ряд: bool = True,
) -> dict[str, float]:
    """Обчислює висоту снігу на землі (`см`) для кожної доби `YYYY-MM-DD` у хронологічному порядку.

    Якщо в добовому записі вже є прямий станційний вимір висоти покриву `snow_depth_measured_cm`
    (або `SD`), бере його за опору; інакше інтегрує добовий баланс снігового покриву.
    """
    if not добові:
        return {}

    висота_за_датою: dict[str, float] = {}
    h_pack = 0.0
    prev_year_month = ""

    for dt_s in sorted(добові.keys()):
        if len(dt_s) < 10:
            continue
        # Скидаємо будь-який залишок у серпні між холодними сезонами
        ym = dt_s[5:7]
        if ym in ("07", "08") and prev_year_month != ym:
            h_pack = 0.0
        prev_year_month = ym

        row = добові[dt_s]
        if not isinstance(row, dict):
            continue

        # Якщо подано прямий вимір висоти снігу на землі (не добовий снігопад!)
        measured = row.get("snow_depth_measured_cm", row.get("SD"))
        if measured is not None:
            h_pack = round(max(0.0, float(measured)), 2)
            висота_за_датою[dt_s] = h_pack
            if записувати_в_ряд:
                row["snow_cm"] = h_pack
            continue

        t_mean = float(row["T"]) if row.get("T") is not None else None
        t_min = float(row["Tmin"]) if row.get("Tmin") is not None else None
        t_max = float(row["Tmax"]) if row.get("Tmax") is not None else None
        if t_mean is None and t_min is not None and t_max is not None:
            t_mean = (t_min + t_max) / 2.0

        prec_mm = float(row["P"]) if row.get("P") is not None else 0.0
        rain_raw = row.get("дощ", row.get("rain_mm"))
        rain_mm = float(rain_raw) if rain_raw is not None else None

        sf_raw = row.get("snowfall_cm", row.get("сніг_см", row.get("_snowfall_cm")))
        if sf_raw is not None:
            fresh_snow_cm = max(0.0, float(sf_raw))
            if rain_mm is None:
                # Оцінка рідкого дощу для дощового танення при додатній температурі
                rain_mm = max(0.0, prec_mm - fresh_snow_cm * 0.8) if (t_mean or 0.0) > 0.5 else 0.0
        else:
            if rain_mm is not None:
                swe_snow_mm = max(0.0, prec_mm - max(0.0, rain_mm))
            else:
                f_solid = частка_твердих_опадів(t_mean, t_min)
                swe_snow_mm = max(0.0, prec_mm) * f_solid
                rain_mm = max(0.0, prec_mm - swe_snow_mm)
            # Свіжий сніг (~100 кг/м³): 1 мм водного еквівалента ≈ 1,0 см свіжого покриву
            fresh_snow_cm = swe_snow_mm * 1.0

        # 1. Природне осідання / ущільнення попереднього снігу та сублімація на морозі
        if h_pack > 0.0:
            # Більш пухкий високий покрив осідає трохи швидше до усталеної щільності ~240 кг/м³
            settle = 0.985 if h_pack <= 25.0 else 0.978
            h_pack = h_pack * settle
            if (t_mean is None or t_mean <= 0.0):
                h_pack = max(0.0, h_pack - 0.04)

        # 2. Танення: градусо-денне за середньодобовою T > 0 °C + денне підтавання при Tmax > 2 °C + дощ по снігу
        melt_cm = 0.0
        if t_mean is not None and t_mean > 0.0:
            melt_cm += 0.85 * t_mean
            if rain_mm and rain_mm > 0.5:
                melt_cm += 0.045 * rain_mm * t_mean
        elif t_max is not None and t_max > 2.0 and (t_mean is None or t_mean > -3.0):
            melt_cm += 0.18 * (t_max - 2.0)

        h_pack = round(max(0.0, h_pack + fresh_snow_cm - melt_cm), 2)
        if not math.isfinite(h_pack):
            h_pack = 0.0

        висота_за_датою[dt_s] = h_pack
        if записувати_в_ряд:
            row["snow_cm"] = h_pack

    return висота_за_датою


def обчислити_сніговий_покрив_і_промерзання(
    добові: dict[str, dict[str, Any]],
    *,
    рік_сезону: int,
    поріг_захисного_снігу_см: float = ПОРІГ_ЗАХИСНОГО_СНІГУ_СМ,
) -> dict[str, Any]:
    """Повертає фізичний підсумок перезимівлі сезону `рік_сезону` (вікно `01.12.(рік-1) .. 15.03.рік`).

    Вихідні поля:
      • `winter_min_temp_snowless_c`: мінімальна `Tmin` у дні без захисного снігу (`< 5 см`, і `Tsoil <= -5 °C`,
        якщо температура ґрунту відома). Якщо зимовий ряд повний (`>= 75` діб) і жодного оголеного морозного дня
        не було — повертає `0.0` (тоді `ПЛ-008` детерміновано дає `FALSE / ні`). Якщо зимового ряду немає — `None`.
      • `min_winter_air_temp_c`, `min_winter_air_temp_date`, `snow_cm_on_min_temp`, `tsoil_c_on_min_temp`
      • `max_winter_snow_cm`, `bare_frost_days_le_15c`, `winter_days_count`, `source_mode`.
    """
    if not добові:
        return {
            "winter_min_temp_snowless_c": None,
            "min_winter_air_temp_c": None,
            "min_winter_air_temp_date": None,
            "snow_cm_on_min_temp": None,
            "tsoil_c_on_min_temp": None,
            "max_winter_snow_cm": None,
            "bare_frost_days_le_15c": 0,
            "winter_days_count": 0,
            "source_mode": "відсутній_ряд",
        }

    w_from = f"{рік_сезону - 1}-12-01"
    w_to = f"{рік_сезону}-03-15"

    є_явний_снігопад = any(
        w_from <= dt_s <= w_to
        and isinstance(r, dict)
        and any(r.get(k) is not None for k in ("snowfall_cm", "сніг_см", "_snowfall_cm"))
        for dt_s, r in добові.items()
    )
    є_прямий_вимір = any(
        w_from <= dt_s <= w_to
        and isinstance(r, dict)
        and any(r.get(k) is not None for k in ("snow_depth_measured_cm", "SD"))
        for dt_s, r in добові.items()
    )
    є_попередній_snow_cm = any(
        w_from <= dt_s <= w_to
        and isinstance(r, dict)
        and r.get("snow_cm") is not None
        for dt_s, r in добові.items()
    ) and not є_явний_снігопад and not any(
        isinstance(r, dict) and r.get("P") is not None for r in добові.values()
    )

    if not є_попередній_snow_cm:
        симулювати_висоту_снігу_по_добах(добові, записувати_в_ряд=True)

    source_mode = (
        "прямий_вимір_висоти_снігу"
        if є_прямий_вимір
        else ("фізична_модель_зі_снігопаду_і_температури" if є_явний_снігопад else "фізична_модель_із_зимових_опадів_і_температури")
    )

    winter_days = 0
    max_snow = 0.0
    min_air_t: float | None = None
    min_air_dt: str | None = None
    snow_on_min: float | None = None
    tsoil_on_min: float | None = None

    exposed_tmins: list[float] = []
    bare_severe_days = 0

    for dt_s in sorted(k for k in добові.keys() if w_from <= k <= w_to):
        row = добові.get(dt_s)
        if not isinstance(row, dict) or row.get("Tmin") is None:
            continue
        winter_days += 1
        tmin = float(row["Tmin"])
        snow_cm = float(row.get("snow_cm") or 0.0)
        tsoil_raw = row.get("Tsoil", row.get("Tґ"))
        tsoil = float(tsoil_raw) if tsoil_raw is not None else None

        if snow_cm > max_snow:
            max_snow = snow_cm

        if min_air_t is None or tmin < min_air_t:
            min_air_t = round(tmin, 1)
            min_air_dt = dt_s
            snow_on_min = round(snow_cm, 2)
            tsoil_on_min = round(tsoil, 1) if tsoil is not None else None

        # Поле оголене для вимерзання вузла кущення, якщо снігу < 5 см І ґрунт не утеплений вище -5 °C
        if snow_cm < поріг_захисного_снігу_см and (tsoil is None or tsoil <= ПОРІГ_БЕЗПЕЧНОГО_ҐРУНТУ_C):
            exposed_tmins.append(tmin)
            if tmin <= -15.0:
                bare_severe_days += 1

    if exposed_tmins and min(exposed_tmins) < -15.0:
        # Підтверджений голий удар морозу нижче -15 °C вже відбувся (навіть посеред зими до 15 березня)
        min_snowless = round(min(exposed_tmins), 1)
    elif winter_days < МІН_ЗИМОВИХ_ДІБ_ДЛЯ_ВИСНОВКУ:
        # Короткий уривок м'якої зими не має права спростовувати вимерзання — лишаємо None (`не відомо`)
        min_snowless = None
    elif exposed_tmins:
        min_snowless = round(min(exposed_tmins), 1)
    else:
        min_snowless = 0.0

    return {
        "winter_min_temp_snowless_c": min_snowless,
        "min_winter_air_temp_c": min_air_t,
        "min_winter_air_temp_date": min_air_dt,
        "snow_cm_on_min_temp": snow_on_min,
        "tsoil_c_on_min_temp": tsoil_on_min,
        "max_winter_snow_cm": round(max_snow, 2) if winter_days > 0 else None,
        "bare_frost_days_le_15c": bare_severe_days,
        "winter_days_count": winter_days,
        "source_mode": source_mode,
    }
