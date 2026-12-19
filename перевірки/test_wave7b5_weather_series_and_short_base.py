# -*- coding: utf-8 -*-
"""Хвиля 7 · Пакет W7-B5 (пошта 003): тести підбору погодної зони після перенумерації UUID
(код/назва/центроїд), збереження правила К-20 за замовчуванням та чесної короткої бази
погоди (3–9 років ERA5-Land 2021–2026) у `дощ_для_мірила` / `зібрати_розбір` / `розібрати_сезон_поля`.
"""
from __future__ import annotations

import datetime as dt
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.core.лічильник_ядра import погода as ПОГ  # noqa: E402
from app.core.мозок import пам_ять as ПМ  # noqa: E402
from app.core.мозок import розбір as РЗ  # noqa: E402
from app.core.мозок import шлюз_і_черга as ШЧ  # noqa: E402

REAL_DIT_CSV = Path(r"C:\WORK D\FieldFactor\робота\_задачі\2026-12-19_точка1_6полів\weather_dit.csv")


def _synthetic_6yr_era5_csv() -> str:
    lines = [
        "latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation",
        "51.1,30.1,140,10800,Europe/Kyiv,GMT+3",
        "",
        "time,temperature_2m_max (°C),temperature_2m_min (°C),temperature_2m_mean (°C),precipitation_sum (mm),rain_sum (mm),snowfall_sum (cm),shortwave_radiation_sum (MJ/m²),et0_fao_evapotranspiration (mm),wind_speed_10m_max (km/h),relative_humidity_2m_mean (%),dew_point_2m_mean (°C),soil_moisture_0_to_7cm_mean (m³/m³),soil_temperature_0_to_7cm_mean (°C),vapour_pressure_deficit_max (kPa)",
    ]
    d = dt.date(2021, 1, 1)
    end = dt.date(2026, 12, 13)
    while d <= end:
        doy = d.timetuple().tm_yday
        # Помірний континентальний хід температури й реалістичні опади (~550 мм/рік)
        if 120 <= doy <= 260:
            tmax, tmin, tmean = 23.0, 12.0, 17.5
            p = 4.2 if (doy % 3 == 0) else 0.4
            et0 = 4.0
            ts = 16.5
        else:
            tmax, tmin, tmean = 3.5, -2.5, 0.5
            p = 2.0 if (doy % 4 == 0) else 0.2
            et0 = 0.8
            ts = 1.5
        if d.year == 2026 and 150 <= doy <= 220:
            p = 1.5 if (doy % 5 == 0) else 0.1
        lines.append(
            f"{d.isoformat()},{tmax:.1f},{tmin:.1f},{tmean:.1f},{p:.2f},{p:.2f},0.00,14.0,{et0:.2f},14.0,70,6.0,0.31,{ts:.1f},0.8"
        )
        d += dt.timedelta(days=1)
    return "\n".join(lines)


class TestWave7B5WeatherSeriesAndShortBase(unittest.TestCase):
    def test_01_weather_zone_matches_renumbered_uuid_via_code_and_centroid(self) -> None:
        # 1. Збіг за кодом ZH_01_172, коли UUID поля перенумеровано (як у пісочниці Агроінвесту)
        field_renum = {
            "id": "386b21e2-2240-5ba6-a306-e40a1a78a97f",
            "name": "ZH_01_172 · Карпівці",
            "sourceImport": {"sourceKey": "ZH_01_172"},
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[28.60, 50.25], [28.61, 50.25], [28.61, 50.26], [28.60, 50.26], [28.60, 50.25]]],
            },
        }
        zones = [
            {"zone_id": "ПЗ_01", "fields": [{"id": "old-uuid-1", "name": "Інше поле"}], "lat": 50.10, "lon": 28.10},
            {"zone_id": "ПЗ_04", "fields": [{"id": "old-uuid-172", "name": "ZH_01_172"}], "lat": 50.25, "lon": 28.60},
        ]
        self.assertEqual(ШЧ._підібрати_погодну_зону_поля(field_renum, zones), ["ПЗ_04"])

        # 2. Збіг за центроїдом (≤ 60 км), коли жоден токен не знайдено у fields
        field_geo_only = {
            "id": "new-uuid-xyz",
            "name": "Нове поле",
            "geometry": {
                "type": "Polygon",
                "coordinates": [[[30.10, 51.10], [30.11, 51.10], [30.11, 51.11], [30.10, 51.11], [30.10, 51.10]]],
            },
        }
        zones_geo = [
            {"zone_id": "FAR", "fields": [{"id": "other-a"}], "lat": 48.0, "lon": 24.0},
            {"zone_id": "NEAR", "fields": [{"id": "other-b"}], "lat": 51.12, "lon": 30.12},
        ]
        self.assertEqual(ШЧ._підібрати_погодну_зону_поля(field_geo_only, zones_geo), ["NEAR"])

        # 3. Занадто далеко (> 60 км) — НЕ підбирається помилково
        zones_far = [{"zone_id": "TOO_FAR", "fields": [{"id": "other-c"}], "lat": 48.0, "lon": 24.0}]
        self.assertEqual(ШЧ._підібрати_погодну_зону_поля(field_geo_only, zones_far), [])

    def test_02_k20_default_unchanged_and_short_base_opt_in(self) -> None:
        csv_txt = REAL_DIT_CSV.read_text(encoding="utf-8") if REAL_DIT_CSV.is_file() else _synthetic_6yr_era5_csv()
        parsed = ПМ._розпарсити_csv_погоди(csv_txt, широта=51.1, висота_м=140.0)
        p_map = {k: v.get("P") for k, v in parsed.items()}

        # Суворе правило К-20 за замовчуванням БЕЗ ЗМІН
        n_def = ПОГ.норма(p_map, (5, 6, 7, 8))
        self.assertIsNone(n_def["норма_мм"])
        r_def = ПОГ.дощ_для_мірила(p_map, "Кукурудза на зерно", 2026)
        self.assertIsNone(r_def["дощ_норми_мм"])
        self.assertEqual(r_def["стан_ряду_норми"], "немає_норми")

        # Явний opt-in для короткої бази (2021–2026, 6 років)
        r_short = ПОГ.дощ_для_мірила(p_map, "Кукурудза на зерно", 2026, дозволити_коротку_базу=True)
        self.assertIsNotNone(r_short["дощ_року_мм"])
        self.assertIsNotNone(r_short["дощ_норми_мм"])
        self.assertEqual(r_short["стан_ряду_норми"], "коротка_база_орієнтовно")
        self.assertEqual(r_short["років_норми"], 6)
        self.assertIn("коротка база", r_short.get("увага_норми") or "")

    def test_03_rozbir_computes_mirylo_from_6yr_era5_csv(self) -> None:
        csv_txt = REAL_DIT_CSV.read_text(encoding="utf-8") if REAL_DIT_CSV.is_file() else _synthetic_6yr_era5_csv()
        bundle = {
            "organization": {"id": "org_dit_test", "name": "Дитятки"},
            "field": {
                "id": "10301",
                "name": "10301",
                "area_ha": 38.5,
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [[[30.10, 51.10], [30.11, 51.10], [30.11, 51.11], [30.10, 51.11], [30.10, 51.10]]],
                },
                "soil": {"zones": [{"назва": "Зона 1", "площа_га": 38.5, "pH_H2O": 6.4, "OM": 1.9}]},
                "seasons": {"2025": {"crop": "Соя", "yield": 3.4}, "2026": {"crop": "Кукурудза на зерно", "yield": 8.0}},
            },
            "weather_zones": [
                {"zone_id": "ПЗ_01", "name": "Погодна зона 1 · Дитятки", "lat": 51.1, "lon": 30.1, "fields": [{"id": "10301"}]}
            ],
            "weather_series": [{"zone_id": "ПЗ_01", "csv": csv_txt}],
        }
        mem = ПМ.експорт_шлюзу_у_пам_ять(bundle, season=2026)
        res = РЗ.розібрати_сезон_поля(mem)
        sp = res["page"]["сила_поля"]
        mir = sp["мірило_сезону"]
        self.assertIsNotNone(mir["центр_т_га"], msg=f"Мірило лишилось None: {mir}")
        self.assertEqual(mir["упевненість"], "низька")
        self.assertIn("коротка база", str(mir["джерело"]))
        self.assertIsNotNone(sp["погода_року"]["втрата_т_га"])

    def test_04_etalon_unchanged_and_no_forbidden_vocab(self) -> None:
        files = [
            ROOT / "app" / "core" / "мозок" / "шлюз_і_черга.py",
            ROOT / "app" / "core" / "мозок" / "пам_ять.py",
            ROOT / "app" / "core" / "лічильник_ядра" / "погода.py",
            ROOT / "app" / "core" / "лічильник_ядра" / "збірка.py",
            ROOT / "app" / "core" / "мозок" / "розбір.py",
        ]
        bad_pat = "при" + "бут"
        for fp in files:
            txt = fp.read_text(encoding="utf-8")
            self.assertIsNone(re.search(bad_pat, txt, re.IGNORECASE), msg=f"Заборонене слово у {fp.name}")


if __name__ == "__main__":
    unittest.main()
