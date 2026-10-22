# -*- coding: utf-8 -*-
"""Погода з Copernicus ERA5-Land (план «стиль A», К5; рішення Власника 22.10.2026).

Джерело — набір «ERA5-Land hourly time-series» Copernicus Climate Data Store
(`reanalysis-era5-land-timeseries`, ліцензія CC BY 4.0, DOI 10.24381/ee82e357):
погодинний ряд для точки, сітка 0,1°, з 1950 року до сьогодні. Комерційне
використання дозволене. Це реаналіз, а не вимір на полі.

Що тут:
- ключ доступу — у стандартному файлі Copernicus `~/.cdsapirc` у теці
  користувача, НЕ в налаштуваннях програми й не в Git; назад ключ не
  віддається, лише «є / немає»;
- запит ряду для точки (Copernicus API, черга завдань → файл);
- перетворення погодинного ряду в добовий у ТОМУ САМОМУ вигляді, що й ряди
  Open-Meteo, з якими працює програма: ті самі 14 показників, одиниці,
  округлення й шапка CSV; доба — за київським часом;
- ET₀ — за FAO-56 (Penman–Monteith, добова форма, рівняння 6): у ERA5-Land
  готового ET₀ немає.

Перерахунки одиниць: K → °C; м опадів → мм; сніг — вода в мм × 0,7 = см
снігу (як у Open-Meteo); Дж/м² → МДж/м²; вітер — модуль із u, v, м/с → км/год.
"""

import datetime
import io
import json
import math
import os
import time
import urllib.error
import urllib.request
import zipfile
import zoneinfo

АДРЕСА = "https://cds.climate.copernicus.eu/api"
НАБІР = "reanalysis-era5-land-timeseries"
ЗМІННІ = ("2m_temperature", "2m_dewpoint_temperature", "10m_u_component_of_wind", "10m_v_component_of_wind",
          "total_precipitation", "snowfall", "surface_solar_radiation_downwards", "surface_pressure",
          "soil_temperature_level_1", "volumetric_soil_water_level_1")
ПОЯС = zoneinfo.ZoneInfo("Europe/Kyiv")
КОЛОНКИ = ("time", "temperature_2m_max (°C)", "temperature_2m_min (°C)", "temperature_2m_mean (°C)",
           "precipitation_sum (mm)", "rain_sum (mm)", "snowfall_sum (cm)", "shortwave_radiation_sum (MJ/m²)",
           "et0_fao_evapotranspiration (mm)", "wind_speed_10m_max (km/h)", "relative_humidity_2m_mean (%)",
           "dew_point_2m_mean (°C)", "soil_moisture_0_to_7cm_mean (m³/m³)", "soil_temperature_0_to_7cm_mean (°C)",
           "vapour_pressure_deficit_max (kPa)")
ДЖЕРЕЛО = {"назва": "Copernicus Climate Data Store · ERA5-Land hourly time-series", "ліцензія": "CC BY 4.0",
           "посилання": "https://cds.climate.copernicus.eu/datasets/reanalysis-era5-land-timeseries",
           "doi": "10.24381/ee82e357", "природа": "реаналіз, не вимір на полі"}


class ЗбійCopernicus(RuntimeError):
    """Помилка доступу чи даних Copernicus — словами для людини."""


# ── ключ доступу ────────────────────────────────────────────────────────────
def _файл_ключа():
    return os.path.join(os.path.expanduser("~"), ".cdsapirc")


def _ключ():
    try:
        with io.open(_файл_ключа(), encoding="utf-8") as ф:
            for рядок in ф:
                if рядок.strip().startswith("key:"):
                    return рядок.split(":", 1)[1].strip() or None
    except OSError:
        return None
    return None


def стан_ключа():
    return {"є": bool(_ключ()), "де": "файл Copernicus .cdsapirc у теці користувача"}


def записати_ключ(ключ):
    ключ = str(ключ or "").strip()
    if not ключ or any(с.isspace() for с in ключ) or len(ключ) > 200:
        raise ЗбійCopernicus("Ключ має бути одним рядком без пробілів — як на сторінці профілю Copernicus")
    if "://" in ключ or ключ.startswith("www."):
        raise ЗбійCopernicus("Це адреса сторінки, а не ключ. Ключ — у профілі Copernicus, розділ «API key»: "
                             "кнопка з двома квадратиками праворуч від крапок")
    шлях = _файл_ключа()
    with io.open(шлях + ".новий", "w", encoding="utf-8") as ф:
        ф.write("url: %s\nkey: %s\n" % (АДРЕСА, ключ))
    os.replace(шлях + ".новий", шлях)
    return стан_ключа()


# ── запит ряду ──────────────────────────────────────────────────────────────
def _запит(метод, шлях, тіло=None, ключ=None):
    з = urllib.request.Request(АДРЕСА + шлях if шлях.startswith("/") else шлях, method=метод,
                               data=json.dumps(тіло).encode("utf-8") if тіло is not None else None,
                               headers={"PRIVATE-TOKEN": ключ or "", "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(з, timeout=120) as в:
            return в.read()
    except urllib.error.HTTPError as п:
        текст = п.read().decode("utf-8", "replace")[:400]
        if п.code == 401:
            raise ЗбійCopernicus("Copernicus не прийняв ключ — перевірте ключ у профілі Copernicus") from None
        if п.code == 403 or "licen" in текст.lower():
            raise ЗбійCopernicus("Ліцензію набору ERA5-Land time-series не прийнято на сайті Copernicus") from None
        raise ЗбійCopernicus("Copernicus відповів %s: %s" % (п.code, текст)) from None
    except urllib.error.URLError as п:
        raise ЗбійCopernicus("Немає зв'язку з Copernicus: %s" % п.reason) from None


def завантажити_ряд(широта, довгота, з_дати, по_дату, змінні=ЗМІННІ, чекати_с=1800):
    """→ байти погодинного CSV для точки. Завдання стає в чергу Copernicus; чекаємо до `чекати_с`."""
    ключ = _ключ()
    if not ключ:
        raise ЗбійCopernicus("Немає ключа Copernicus — внесіть його в «Налаштуваннях», розділ «Погода»")
    тіло = {"inputs": {"variable": list(змінні), "location": {"longitude": round(довгота, 4), "latitude": round(широта, 4)},
                       "date": ["%s/%s" % (з_дати, по_дату)], "data_format": "csv"}}
    завдання = json.loads(_запит("POST", "/retrieve/v1/processes/%s/execution" % НАБІР, тіло, ключ))
    ід = завдання.get("jobID") or завдання.get("id")
    кінець = time.time() + чекати_с
    пауза = 2
    while True:
        стан = json.loads(_запит("GET", "/retrieve/v1/jobs/%s" % ід, ключ=ключ))
        с = стан.get("status")
        if с == "successful":
            break
        if с in ("failed", "dismissed", "rejected"):
            raise ЗбійCopernicus("Завдання Copernicus не виконано: %s" % json.dumps(стан, ensure_ascii=False)[:300])
        if time.time() > кінець:
            raise ЗбійCopernicus("Copernicus ще не видав ряд за %d хв — спробуйте пізніше" % (чекати_с // 60))
        time.sleep(пауза)
        пауза = min(пауза * 2, 30)
    результат = json.loads(_запит("GET", "/retrieve/v1/jobs/%s/results" % ід, ключ=ключ))
    адреса = ((результат.get("asset") or {}).get("value") or {}).get("href")
    if not адреса:
        raise ЗбійCopernicus("Copernicus не дав посилання на файл")
    with urllib.request.urlopen(адреса, timeout=600) as в:
        return в.read()  # ZIP: окремий CSV на групу змінних (температура, вітер, тиск і опади…)


# ── погодинне → добове ──────────────────────────────────────────────────────
def _насичення_кпа(t):
    return 0.6108 * math.exp(17.27 * t / (t + 237.3))


def висота_з_тиску(p_кпа):
    """Висота над морем з атмосферного тиску (обернене FAO-56 рівняння 7)."""
    return 293 / 0.0065 * (1 - (p_кпа / 101.3) ** (1 / 5.26))


def et0_fao56(tmax, tmin, rh_mean, u2, rs_mj, широта, висота_м, день_року, tdew=None, p_кпа=None):
    """ET₀, мм/добу — FAO-56, рівняння 6 (добова форма Penman–Monteith).

    Тиск — виміряний (тиск поверхні з ряду), а без нього — з висоти (рівняння 7).
    Фактичний тиск пари — з точки роси (рівняння 14), а без неї — із середньої
    вологості (рівняння 19). Чиста радіація — рівняння 38–40, Rso — рівняння 37.
    """
    t = (tmax + tmin) / 2
    p = p_кпа if p_кпа is not None else 101.3 * ((293 - 0.0065 * висота_м) / 293) ** 5.26
    γ = 0.000665 * p
    es = (_насичення_кпа(tmax) + _насичення_кпа(tmin)) / 2
    ea = _насичення_кпа(tdew) if tdew is not None else rh_mean / 100 * es
    Δ = 4098 * _насичення_кпа(t) / (t + 237.3) ** 2
    φ = math.radians(широта)
    dr = 1 + 0.033 * math.cos(2 * math.pi * день_року / 365)
    δ = 0.409 * math.sin(2 * math.pi * день_року / 365 - 1.39)
    ωs = math.acos(max(-1.0, min(1.0, -math.tan(φ) * math.tan(δ))))
    ra = 24 * 60 / math.pi * 0.0820 * dr * (ωs * math.sin(φ) * math.sin(δ) + math.cos(φ) * math.cos(δ) * math.sin(ωs))
    rso = (0.75 + 2e-5 * висота_м) * ra
    rns = (1 - 0.23) * rs_mj
    σ = 4.903e-9
    rnl = σ * ((tmax + 273.16) ** 4 + (tmin + 273.16) ** 4) / 2 * (0.34 - 0.14 * math.sqrt(max(ea, 0))) \
        * (1.35 * min(rs_mj / rso, 1.0) - 0.35) if rso > 0 else 0.0
    rn = rns - rnl
    et0 = (0.408 * Δ * rn + γ * 900 / (t + 273) * u2 * (es - ea)) / (Δ + γ * (1 + 0.34 * u2))
    return max(et0, 0.0)


def _число(т):
    try:
        return float(т)
    except (TypeError, ValueError):
        return None


def читати_погодинний(байти):
    """Відповідь Copernicus → [(час UTC, {змінна: значення})] за зростанням часу.

    Copernicus віддає ZIP з окремим CSV на групу змінних (`valid_time,d2m,t2m,…`);
    файли зводяться за часом. Один CSV (без архіву) теж читається.
    Назви колонок — короткі ERA5 (t2m, d2m, u10, …).
    """
    if байти[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(байти)) as з:
            частини = [з.read(і) for і in sorted(з.namelist()) if і.lower().endswith(".csv")]
        if not частини:
            raise ЗбійCopernicus("в архіві Copernicus немає CSV")
    else:
        частини = [байти]
    за_часом = {}
    for частина in частини:
        текст = частина.decode("utf-8-sig", "replace").replace("\r\n", "\n")
        рядки = [р for р in текст.split("\n") if р.strip()]
        шапка = [к.strip() for к in рядки[0].split(",")]
        час_к = next(і for і, к in enumerate(шапка) if к.lower() in ("valid_time", "time", "date"))
        for р in рядки[1:]:
            ч = р.split(",")
            if len(ч) < len(шапка):
                continue
            мітка = ч[час_к].strip().replace("T", " ")[:19]
            час = datetime.datetime.fromisoformat(мітка).replace(tzinfo=datetime.timezone.utc)
            за_часом.setdefault(час, {}).update(
                {шапка[і]: _число(ч[і]) for і in range(len(шапка)) if і != час_к and шапка[і] not in ("latitude", "longitude")})
    return sorted(за_часом.items())


_НАЗВИ = {"t2m": ("t2m", "2m_temperature"), "d2m": ("d2m", "2m_dewpoint_temperature"), "u10": ("u10",),
          "v10": ("v10",), "tp": ("tp", "total_precipitation"), "sf": ("sf", "snowfall"),
          "ssrd": ("ssrd", "surface_solar_radiation_downwards"), "sp": ("sp", "surface_pressure"),
          "stl1": ("stl1", "soil_temperature_level_1"), "swvl1": ("swvl1", "volumetric_soil_water_layer_1")}


def _взяти(значення, ключ):
    for н in _НАЗВИ[ключ]:
        if н in значення:
            return значення[н]
    return None


def _погодинні_накопичення(ряд, ключ):
    """ERA5-Land накопичує опади, сніг і радіацію від 00 UTC: година 01 — перша, 00 — підсумок доби.
    → {час: значення за годину}. Якщо ряд уже погодинний (не зростає протягом доби), лишається як є."""
    значення = [(ч, _взяти(з, ключ)) for ч, з in ряд]
    зростає = sum(1 for (ч1, а), (ч2, б) in zip(значення, значення[1:])
                  if а is not None and б is not None and ч2.hour not in (0, 1) and б >= а - 1e-12)
    усіх = sum(1 for (ч1, а), (ч2, б) in zip(значення, значення[1:]) if а is not None and б is not None and ч2.hour not in (0, 1))
    накопичено = усіх and зростає / усіх > 0.98
    вихід, попереднє = {}, None
    for ч, в in значення:
        if в is None:
            вихід[ч] = None
        elif not накопичено or ч.hour == 1:
            вихід[ч] = max(в, 0.0)
        else:
            вихід[ч] = max(в - (попереднє or 0.0), 0.0)
        попереднє = в
    return вихід


def добовий_ряд(ряд, широта):
    """[(час UTC, {змінна: …})] → [рядок CSV у вигляді Open-Meteo] по київських добах (лише повні доби)."""
    опади = _погодинні_накопичення(ряд, "tp")
    сніг = _погодинні_накопичення(ряд, "sf")
    радіація = _погодинні_накопичення(ряд, "ssrd")
    доби = {}
    for ч, з in ряд:
        # Значення ERA5 на мітці години — за годину, що ЗАКІНЧИЛАСЬ: доба — за часом середини години.
        місцевий = (ч - datetime.timedelta(minutes=30)).astimezone(ПОЯС)
        доби.setdefault(місцевий.date(), []).append((ч, з))
    вихід = []
    for день in sorted(доби):
        години = доби[день]
        if len(години) < 23:
            continue  # неповна доба (початок, кінець ряду) не пишеться
        t = [_взяти(з, "t2m") - 273.15 for _, з in години if _взяти(з, "t2m") is not None]
        td = [_взяти(з, "d2m") - 273.15 for _, з in години if _взяти(з, "d2m") is not None]
        вітер = [math.hypot(_взяти(з, "u10"), _взяти(з, "v10")) for _, з in години
                 if _взяти(з, "u10") is not None and _взяти(з, "v10") is not None]
        if len(t) < 23 or len(td) < 23 or len(вітер) < 23:
            continue
        rh = [min(100.0, 100 * _насичення_кпа(д) / _насичення_кпа(т_)) for т_, д in zip(t, td)]
        vpd = [max(_насичення_кпа(т_) - _насичення_кпа(д), 0.0) for т_, д in zip(t, td)]
        оп = sum(опади.get(ч) or 0.0 for ч, _ in години) * 1000
        сн_вода = sum(сніг.get(ч) or 0.0 for ч, _ in години) * 1000
        rs = sum(радіація.get(ч) or 0.0 for ч, _ in години) / 1e6
        stl = [_взяти(з, "stl1") - 273.15 for _, з in години if _взяти(з, "stl1") is not None]
        sw = [_взяти(з, "swvl1") for _, з in години if _взяти(з, "swvl1") is not None]
        тиск = [_взяти(з, "sp") / 1000 for _, з in години if _взяти(з, "sp") is not None]
        p_кпа = sum(тиск) / len(тиск) if тиск else None
        висота_м = висота_з_тиску(p_кпа) if p_кпа else 0.0
        u2 = (sum(вітер) / len(вітер)) * 4.87 / math.log(67.8 * 10 - 5.42)  # FAO-56 рівняння 47: вітер з 10 м на 2 м
        et0 = et0_fao56(max(t), min(t), sum(rh) / len(rh), u2, rs, широта, висота_м, день.timetuple().tm_yday,
                        tdew=sum(td) / len(td), p_кпа=p_кпа)
        вихід.append([день.isoformat(), "%.1f" % max(t), "%.1f" % min(t), "%.1f" % (sum(t) / len(t)),
                      "%.2f" % оп, "%.2f" % max(оп - сн_вода, 0.0), "%.2f" % (сн_вода * 0.7), "%.2f" % rs, "%.2f" % et0,
                      "%.1f" % (max(вітер) * 3.6), "%.0f" % (sum(rh) / len(rh)), "%.1f" % (sum(td) / len(td)),
                      "%.3f" % (sum(sw) / len(sw)) if sw else "", "%.1f" % (sum(stl) / len(stl)) if stl else "",
                      "%.2f" % max(vpd)])
    return вихід


def записати_csv(шлях, широта_клітинки, довгота_клітинки, висота_м, рядки):
    """CSV у вигляді Open-Meteo: три рядки шапки, далі колонки КОЛОНКИ — той самий читач програми."""
    with io.open(шлях + ".новий", "w", encoding="utf-8", newline="") as ф:
        ф.write("latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation\n")
        ф.write("%s,%s,%s,10800,Europe/Kyiv,GMT+3\n\n" % (широта_клітинки, довгота_клітинки, висота_м))
        ф.write(",".join(КОЛОНКИ) + "\n")
        for р in рядки:
            ф.write(",".join(р) + "\n")
    os.replace(шлях + ".новий", шлях)
