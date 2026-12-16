# -*- coding: utf-8 -*-
"""Перевірки фізики снігового покриву (`сніг.py` → `ПЛ-008`), обох форматів CSV погоди,
DPAPI-ключа пристрою та наскрізного вибіркового перерахунку черги `brain_job` через шлюз `brain-worker`."""
from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import json
import os
import pathlib
import secrets
import tempfile
import unittest
from typing import Any

from app.core.мозок import пам_ять as ПМ
from app.core.мозок import правила_власника as ПВ
from app.core.мозок import розбір as РЗ
from app.core.мозок import рушій as Р
from app.core.мозок import сніг as СН
from app.core.мозок import схема_механізму as СМ
from app.core.мозок import шлюз_і_черга as ШЧ

_ШЛЯХ_ЗНІМКА_ТИПОВИЙ = pathlib.Path(
    os.environ.get("FF_BRAIN_DB_SNAPSHOT", r"C:\WORK D\FieldFactor_Antigravity_дані\знімок_бази")
)


class _BLOB(ctypes.Structure):
    _fields_ = [("cbData", wt.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]


def _dpapi_encrypt_for_test(raw: bytes) -> bytes:
    crypt32 = ctypes.windll.crypt32
    kernel32 = ctypes.windll.kernel32
    buf = ctypes.create_string_buffer(raw, len(raw))
    src = _BLOB(len(raw), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char)))
    dst = _BLOB()
    if not crypt32.CryptProtectData(ctypes.byref(src), None, None, None, None, 0x1, ctypes.byref(dst)):
        raise OSError("CryptProtectData failed in test")
    try:
        return ctypes.string_at(dst.pbData, dst.cbData)
    finally:
        if dst.pbData:
            kernel32.LocalFree(dst.pbData)


class TestСнігІВимерзанняПЛ008(unittest.TestCase):
    """Модульні перевірки фізичного калькулятора висоти снігового покриву `сніг.py` для `ПЛ-008`."""

    def test_сильний_мороз_під_товстим_снігом_не_дає_вимерзання(self) -> None:
        """Коли перед морозом -27 °C накопичилось >= 20 см снігу й Tsoil = -1.1 °C за повну зиму,
        безсніжний мінімум дорівнює 0.0 °C, і `ПЛ-008` дає `ні` (а на короткому уривку зими — `не відомо`)."""
        import datetime as _dt

        # Короткий 5-денний уривок без сильного морозу не має права спростовувати ПЛ-008 -> None
        короткі = {
            f"2025-12-0{d}": {"T": -1.0, "Tmin": -3.0, "Tmax": 1.0, "P": 0.0, "сніг_см": 0.0}
            for d in range(1, 6)
        }
        self.assertIsNone(СН.обчислити_сніговий_покрив_і_промерзання(короткі, рік_сезону=2026)["winter_min_temp_snowless_c"])

        # Повний зимовий ряд 01.12.2025 .. 15.03.2026 зі сніговим укриттям перед морозом -27.1 °C
        добові: dict[str, dict[str, Any]] = {}
        cur = _dt.date(2025, 12, 1)
        end = _dt.date(2026, 3, 15)
        while cur <= end:
            ds = cur.isoformat()
            добові[ds] = {"T": -3.0, "Tmin": -6.0, "Tmax": -0.5, "P": 1.0, "сніг_см": 0.8, "Tsoil": -0.5}
            cur += _dt.timedelta(days=1)

        for day in range(10, 25):
            добові[f"2026-01-{day:02d}"] = {
                "T": -5.0,
                "Tmin": -8.0,
                "Tmax": -2.0,
                "P": 3.0,
                "сніг_см": 2.1,
                "Tsoil": -0.8,
            }
        # Початок лютого: ясна морозна ніч без свіжого снігопаду (0.0 см за добу), але лежить старий сніг!
        добові["2026-02-02"] = {
            "T": -22.0,
            "Tmin": -27.1,
            "Tmax": -16.5,
            "P": 0.0,
            "сніг_см": 0.0,
            "Tsoil": -1.1,
        }
        добові["2026-02-03"] = {
            "T": -21.0,
            "Tmin": -26.7,
            "Tmax": -15.0,
            "P": 0.0,
            "сніг_см": 0.0,
            "Tsoil": -1.2,
        }

        рез = СН.обчислити_сніговий_покрив_і_промерзання(добові, рік_сезону=2026)
        self.assertEqual(рез["min_winter_air_temp_c"], -27.1)
        self.assertGreaterEqual(рез["snow_cm_on_min_temp"], 20.0)
        self.assertEqual(рез["bare_frost_days_le_15c"], 0)
        self.assertEqual(рез["winter_min_temp_snowless_c"], 0.0)

        небо = СМ.завантажити_небо_типове()
        mech = небо.mechanisms_by_id["ПЛ-008"]
        ev = Р.evaluate_mechanism(
            mech,
            {
                "season.crop": Р.AtomValue.wrap("Пшениця озима"),
                "weather.winter_min_temp_snowless_c": Р.AtomValue.wrap(рез["winter_min_temp_snowless_c"]),
            },
            {},
            небо.таблиці_для_рушія(),
            profile="розбір_сезону",
        )
        self.assertEqual(ev["state"], Р.FALSE)

    def test_голий_мороз_без_снігу_спрацьовує_ПЛ008(self) -> None:
        """Сухий лютневий антициклон -19.5 °C без попереднього снігу дає `ПЛ-008` = `так`."""
        добові = {
            "2026-01-28": {"T": 2.0, "Tmin": -0.5, "Tmax": 4.5, "P": 0.0, "сніг_см": 0.0},
            "2026-01-29": {"T": -8.0, "Tmin": -12.0, "Tmax": -4.0, "P": 0.0, "сніг_см": 0.0},
            "2026-01-30": {"T": -15.0, "Tmin": -19.5, "Tmax": -10.0, "P": 0.0, "сніг_см": 0.0, "Tsoil": -9.4},
        }
        рез = СН.обчислити_сніговий_покрив_і_промерзання(добові, рік_сезону=2026)
        self.assertEqual(рез["snow_cm_on_min_temp"], 0.0)
        self.assertEqual(рез["winter_min_temp_snowless_c"], -19.5)
        self.assertEqual(рез["bare_frost_days_le_15c"], 1)

        небо = СМ.завантажити_небо_типове()
        mech = небо.mechanisms_by_id["ПЛ-008"]
        ev = Р.evaluate_mechanism(
            mech,
            {
                "season.crop": Р.AtomValue.wrap("Пшениця озима"),
                "weather.winter_min_temp_snowless_c": Р.AtomValue.wrap(рез["winter_min_temp_snowless_c"]),
            },
            {},
            небо.таблиці_для_рушія(),
            profile="розбір_сезону",
        )
        self.assertEqual(ev["state"], Р.TRUE)

    def test_відлига_розтоплює_сніг_перед_поверненням_морозу(self) -> None:
        """Тривала січнева відлига +7 °C з дощем зводить сніг < 5 см, і наступний удар -18.2 °C фіксується як безсніжний."""
        добові: dict[str, dict[str, Any]] = {
            "2026-01-05": {"T": -6.0, "Tmin": -9.0, "Tmax": -3.0, "P": 12.0},  # ~12 см снігу з опадів P за T < -1 °C
        }
        for d in range(6, 13):
            добові[f"2026-01-{d:02d}"] = {"T": 6.5, "Tmin": 3.0, "Tmax": 9.5, "P": 4.0}
        добові["2026-01-15"] = {"T": -13.0, "Tmin": -18.2, "Tmax": -8.0, "P": 0.0}

        рез = СН.обчислити_сніговий_покрив_і_промерзання(добові, рік_сезону=2026)
        self.assertLess(рез["snow_cm_on_min_temp"], 5.0)
        self.assertEqual(рез["winter_min_temp_snowless_c"], -18.2)

    def test_два_формати_csv_погоди_дають_повний_ряд_із_ET0(self) -> None:
        """І `;`-розділений український CSV (без колонок вітру/ET0), і `,`-розділений CSV Open-Meteo дають `T, P, ET0`."""
        ua_csv = (
            "Дата;Температура середня °C;Мінімум °C;Максимум °C;Опади мм;Радіація МДж/м²\n"
            "2026-06-15;21.4;14.2;28.0;5.2;23.5\n"
        )
        om_csv = (
            "latitude,longitude,elevation,utc_offset_seconds,timezone,timezone_abbreviation\n"
            "49.9,27.5,262.0,10800,Europe/Kyiv,GMT+3\n\n"
            "time,temperature_2m_max (°C),temperature_2m_min (°C),temperature_2m_mean (°C),"
            "precipitation_sum (mm),rain_sum (mm),snowfall_sum (cm),shortwave_radiation_sum (MJ/m²),"
            "et0_fao_evapotranspiration (mm),wind_speed_10m_max (km/h),relative_humidity_2m_mean (%),"
            "dew_point_2m_mean (°C),soil_moisture_0_to_7cm_mean (m³/m³),soil_temperature_0_to_7cm_mean (°C),"
            "vapour_pressure_deficit_max (kPa)\n"
            "2026-02-02,-18.0,-27.1,-22.4,0.0,0.0,0.0,7.2,0.28,14.0,82,-24.8,0.281,-1.1,0.09\n"
        )
        r_ua, ref_ua, meta_ua = ПМ._нормалізувати_добову_погоду(
            [{"zone_id": "Z_UA", "csv": ua_csv}],
            weather_zones=[{"zone_id": "Z_UA", "lat": 50.5, "lon": 33.75, "source": {"neighbour_point": True}}],
        )
        self.assertIn("2026-06-15", r_ua)
        self.assertGreater(r_ua["2026-06-15"]["ET0"], 2.0)
        self.assertTrue(meta_ua["neighbour_point"])
        self.assertIn("сусідньої точки", meta_ua["помітка_сусідньої_точки"])
        self.assertIn("сусідня точка", ref_ua)

        r_om, _, _ = ПМ._нормалізувати_добову_погоду([{"zone_id": "Z_OM", "csv": om_csv}])
        self.assertEqual(r_om["2026-02-02"]["Tmin"], -27.1)
        self.assertEqual(r_om["2026-02-02"]["Tsoil"], -1.1)
        self.assertEqual(r_om["2026-02-02"]["ET0"], 0.28)


class TestКлючПристроюDPAPI(unittest.TestCase):
    """Перевірка розшифрування тимчасового тестового ключа пристрою через Windows DPAPI (без доступу до `%USERPROFILE%\\.fieldfactor`)."""

    @unittest.skipUnless(os.name == "nt", "DPAPI доступний лише у Windows")
    def test_dpapi_читає_тимчасовий_тестовий_ключ_і_відкидає_сміття(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            p = pathlib.Path(tmpdir) / "test_device.key"
            sec = secrets.token_hex(32)
            p.write_bytes(_dpapi_encrypt_for_test(sec.encode("utf-8")))
            прочитаний = ШЧ.прочитати_секрет_пристрою(p)
            self.assertEqual(прочитаний, sec.lower())
            self.assertEqual(len(ШЧ.відбиток_ключа_пристрою(p)), 64)

            p_bad = pathlib.Path(tmpdir) / "bad_format.key"
            p_bad.write_bytes(_dpapi_encrypt_for_test(b"not-a-64-hex-secret"))
            with self.assertRaises(ШЧ.ПомилкаШлюзуМозку):
                ШЧ.прочитати_секрет_пристрою(p_bad)


class TestШлюзІВибірковаЧергаНаЗнімкуБази(unittest.TestCase):
    """Наскрізна перевірка живого сценарію Власника на підставному шлюзі поверх вивантаження бази сайту."""

    def setUp(self) -> None:
        if not _ШЛЯХ_ЗНІМКА_ТИПОВИЙ.exists():
            self.skipTest(f"Зовнішній знімок бази відсутній: {_ШЛЯХ_ЗНІМКА_ТИПОВИЙ}")
        self.gw = ШЧ.ПідставнийШлюзЗіЗнімка(_ШЛЯХ_ЗНІМКА_ТИПОВИЙ)
        self.worker = ШЧ.ОбробникЧергиМозку(self.gw, default_season=2026)

    def test_перше_наповнення_і_живий_сценарій_трьох_змін_без_зайвих_перерахунків(self) -> None:
        # 0. Команда «перерахувати всі прив'язані поля»
        init_res = self.worker.перерахувати_всі_прив_язані(season=2026)
        bindings = self.gw.викликати("bindings", {})
        self.assertEqual(len(bindings), 3)
        self.assertEqual(init_res["записано_прогонів"], 12)
        sha_0 = init_res["snapshot_sha256"]
        self.assertEqual(len(sha_0), 64)

        # Розпізнаємо 3 прив'язані поля за їхніми об'єктивними ознаками зі сторінки (без згадування назв господарств у коді)
        field_soil_herb = None
        field_missing_hybrid = None
        field_neighbour_control = None

        for b in bindings:
            latest = self.gw.отримати_brain_field_latest(b["organization_id"], b["field_id"], season=2026)
            self.assertIn("розбір_сезону", latest)
            self.assertIn("ротація", latest)
            page = latest["розбір_сезону"]["page"]
            wx_src = page["поле"]["погода_джерело"]
            # Перевіряємо інваріант сірих осей радарів (жодного нуля там, де немає даних!)
            for rad_key in ("стан_поля", "увага_управління", "причини_втрат"):
                self.assertIn(rad_key, page["два_радари"])
                for axis in page["два_радари"][rad_key]["осі"]:
                    if axis["сіра_вісь"]:
                        self.assertIsNone(axis["бал"])
                        self.assertEqual(axis["стан"], "немає даних")
                    else:
                        self.assertGreater(axis["бал"], 0)
            self.assertTrue(len(page["особливості_поля"]) >= 1)
            self.assertEqual(len(page["деталізація_планування"]), 6)
            self.assertIn("відсоток", page["повнота_даних"])

            # Коло 1, п.1–3: «кожна гривня один раз» — керовані причини складаються в розрив без залишку, погода окремо
            pv = page["два_радари"]["причини_втрат"]
            if pv["розрив_грн_га"] is not None:
                керовані = [ax for ax in pv["осі"] if ax["код"] != "втрата_погода"]
                self.assertAlmostEqual(sum(float(ax["грн_га"] or 0.0) for ax in керовані), float(pv["розрив_грн_га"]), places=0)
                self.assertAlmostEqual(float(pv["сума_керованих_причин_грн_га"]), float(page["сила_поля"]["розрив_до_мірила"]["грн_га"]), places=0)
            # Коло 1, п.6: на екрані немає внутрішніх кодів і ключів довідників
            import re as _re
            показ = [ax["пояснення"] for r in page["два_радари"].values() if isinstance(r, dict) for ax in r.get("осі") or []]
            показ += [q["питання"] for q in page["три_питання"]] + [f["текст"] for f in page["особливості_поля"]]
            показ += [a["назва"] for a in page["три_дії"]] + [a["опис"] or "" for a in page["три_дії"]]
            for s in показ:
                self.assertIsNone(_re.search(r"ref:|\([A-ZА-ЯІЇЄҐ]{1,3}-?\d{1,3}\)|soil_campaign|\b[А-ЯІЇЄҐ]{2}-\d{3}\b", s or ""), s)

            if wx_src.get("neighbour_point") is True:
                field_neighbour_control = (b, page)
            elif page["живлення_книги_і_вапно"].get("є_аналіз") is True:
                field_soil_herb = (b, page)
            elif page["поле"].get("variety") and page["поле"].get("fao") is None:
                field_missing_hybrid = (b, page)

        self.assertIsNotNone(field_soil_herb)
        self.assertIsNotNone(field_missing_hybrid)
        self.assertIsNotNone(field_neighbour_control)
        assert field_soil_herb and field_missing_hybrid and field_neighbour_control

        # Перевірка 1: поле із сусідньою точкою погоди чесно показує позначку й «немає в базі: …», а не вигаданий врожай
        b_ctrl, page_ctrl = field_neighbour_control
        self.assertIn("сусідньої точки", page_ctrl["поле"]["погода_джерело"]["помітка_сусідньої_точки"])
        self.assertIsNone(page_ctrl["сила_поля"]["факт_т_га"])
        self.assertTrue(any("немає в базі: контуру та площі" in s for s in page_ctrl["немає_в_базі"]))
        self.assertTrue(any("немає в базі: врожайності поля за сезон 2026" in s for s in page_ctrl["немає_в_базі"]))

        # Перевірка 2: на озимому полі з протоколом ґрунту сніг захистив посів від -27 °C (`ПЛ-008` -> `ні`), а ворота 2027 допустимі
        b_soil, page_soil = field_soil_herb
        self.assertIn("ПЛ-008", page_soil["механізми_неба"]["спростовані_ні"])
        self.assertIn("ЖВ-001", page_soil["механізми_неба"]["активні_так"])
        rot_soil_0 = self.gw.отримати_brain_field_latest(b_soil["organization_id"], b_soil["field_id"], season=2026)["ротація"]
        self.assertEqual(rot_soil_0["page"]["культури"]["Ріпак озимий"]["ворота"], "допустимо")

        # --- Крок А живого сценарію: додаємо гібрид, використаний на полі кукурудзи ---
        b_hyb, page_hyb_0 = field_missing_hybrid
        hyb_name = str(page_hyb_0["поле"]["variety"])
        self.assertTrue(any(hyb_name in s for s in page_hyb_0["немає_в_базі"]))
        self.gw.сайт_додати_гібрид(назва=hyb_name, культура="Кукурудза", фао=280, технологія="класична")
        jobs_hyb = self.worker.обробити_чергу()
        self.assertEqual(len(jobs_hyb), 1)
        self.assertEqual(jobs_hyb[0]["recalculated_fields"], [(b_hyb["organization_id"], b_hyb["field_id"])])
        self.assertEqual(len(jobs_hyb[0]["untouched_fields"]), 2)
        sha_1 = jobs_hyb[0]["snapshot_sha256"]
        self.assertNotEqual(sha_1, sha_0)

        page_hyb_1 = self.gw.отримати_brain_field_latest(b_hyb["organization_id"], b_hyb["field_id"], season=2026)["розбір_сезону"]["page"]
        self.assertEqual(page_hyb_1["поле"]["fao"], 280)
        self.assertEqual(page_hyb_1["поле"]["herbicide_tech"], "classic")
        self.assertFalse(any(hyb_name in s for s in page_hyb_1["немає_в_базі"]))
        self.assertIn("НП-07", page_hyb_1["механізми_неба"]["спростовані_ні"])

        # --- Крок Б живого сценарію: додаємо/уточнюємо гербіцид із тривалою післядією на озимому полі ---
        exp_soil = self.gw.викликати("export_field", {"organization_id": b_soil["organization_id"], "field_id": b_soil["field_id"]})
        used_herb_name = None
        for op in ((exp_soil["field"]["seasons"].get("2026") or {}).get("operations") or []):
            for mat in op.get("materials") or []:
                if isinstance(mat, dict) and str(mat.get("purpose") or "").lower() == "гербіцид":
                    used_herb_name = str(mat.get("name"))
                    break
            if used_herb_name:
                break
        self.assertIsNotNone(used_herb_name)
        assert used_herb_name

        self.gw.сайт_додати_препарат(
            назва=used_herb_name,
            діюча_речовина_en="chlorsulfuron-site-check",
            діюча_речовина_ua="хлорсульфурон-перевірка",
            концентрація_г_л=750.0,
            група_дії_hrac="2",
            група_післядії="ЗХ-001",
            післядія_місяців={"Ріпак озимий": 18, "Соняшник": 18, "Пшениця озима": 0},
        )
        # Усі 6 вставок у `reference_records` злилися в ОДНЕ завдання `brain_job`
        waiting = [j for j in self.gw.brain_jobs if j["status"] == "чекає"]
        self.assertEqual(len(waiting), 1)
        self.assertIsNone(waiting[0]["organization_id"])

        jobs_prod = self.worker.обробити_чергу()
        self.assertEqual(len(jobs_prod), 1)
        self.assertEqual(jobs_prod[0]["recalculated_fields"], [(b_soil["organization_id"], b_soil["field_id"])])
        self.assertEqual(len(jobs_prod[0]["untouched_fields"]), 2)
        rot_soil_1 = self.gw.отримати_brain_field_latest(b_soil["organization_id"], b_soil["field_id"], season=2026)["ротація"]
        self.assertEqual(rot_soil_1["page"]["культури"]["Ріпак озимий"]["ворота"], "заборонено")
        self.assertEqual(rot_soil_1["page"]["культури"]["Соняшник"]["ворота"], "заборонено")
        self.assertEqual(rot_soil_1["page"]["культури"]["Пшениця озима"]["ворота"], "допустимо")

        # --- Крок В живого сценарію: змінюємо правило Власника («було → стало») ---
        cost_before = page_soil["три_дії"][0]["вартість_заходу_грн_га"]
        upd_rule = self.gw.сайт_оновити_правило_власника(
            "ВЛ-ВАПНО-МАКС-ПРОХІД",
            0.7,
            said_on="2026-12-15",
            source="Власник на тестовому сайті",
        )
        self.assertTrue(upd_rule["changed"])
        self.assertEqual(upd_rule["history"]["value_before"], 1.5)
        self.assertEqual(upd_rule["history"]["value_after"], 0.7)

        jobs_rule = self.worker.обробити_чергу()
        self.assertEqual(len(jobs_rule), 1)
        self.assertEqual(jobs_rule[0]["recalculated_fields"], [(b_soil["organization_id"], b_soil["field_id"])])
        self.assertEqual(len(jobs_rule[0]["recalculated_runs"]), 1)
        page_soil_2 = self.gw.отримати_brain_field_latest(b_soil["organization_id"], b_soil["field_id"], season=2026)["розбір_сезону"]["page"]
        self.assertLess(page_soil_2["три_дії"][0]["вартість_заходу_грн_га"], cost_before)

        # Тотожність розкладу керованого розриву за кроками планування (без залишку)
        pv2 = page_soil_2["два_радари"]["причини_втрат"]
        by_step = pv2["за_кроками_грн_га"]
        self.assertEqual(set(by_step.keys()), {"ротація", "посів", "живлення", "захист", "обробіток", "не_зясовано"})
        self.assertAlmostEqual(
            sum(float(v or 0.0) for v in by_step.values()),
            float(pv2["розрив_грн_га"]),
            places=0,
        )

        # Контрольне поле залишилось ПОВНІСТЮ недоторканим протягом усіх трьох змін (лише 4 початкові прогони)
        ctrl_runs = [r for r in self.gw.brain_runs if r["field_id"] == b_ctrl["field_id"]]
        self.assertEqual(len(ctrl_runs), 4)

    def test_невідкрите_поле_в_черзі_та_додаткова_тека_господарства(self) -> None:
        # Завдання для поля, не відкритого обробнику, закривається з людською проблемою «поле не відкрите обробнику»
        bindings = self.gw.викликати("bindings", {})
        org_id = bindings[0]["organization_id"]
        self.gw.brain_jobs.append({
            "id": 9001,
            "organization_id": org_id,
            "field_id": "00000000-0000-0000-0000-000000000999",
            "season": 2026,
            "reason": "вручну",
            "status": "чекає",
        })
        with self.assertRaises(ШЧ.ПомилкаШлюзуМозку):
            self.worker.обробити_одне_завдання()
        self.assertEqual(self.worker.журнал_виконання[-1]["problem"], "поле не відкрите обробнику")

        extra_dir = _ШЛЯХ_ЗНІМКА_ТИПОВИЙ / "Альянс_усі_поля"
        if extra_dir.exists():
            gw_full = ШЧ.ПідставнийШлюзЗіЗнімка(
                _ШЛЯХ_ЗНІМКА_ТИПОВИЙ,
                додаткові_теки_господарств=[extra_dir],
            )
            self.assertGreaterEqual(len(gw_full.викликати("bindings", {})), 250)

        # Фільтр --організація у перерахувати_всі_прив_язані рахує лише вказане господарство
        only_one = self.worker.перерахувати_всі_прив_язані(season=2026, profiles=("розбір_сезону",), organization_id=org_id)
        self.assertEqual(only_one["прив_язаних_полів"], 1)
        self.assertEqual(only_one["записано_прогонів"], 1)

    def test_профіль_посів_на_знімку_та_тотожність_з_книгою_сівби(self) -> None:
        from app.core import сівба_плану as СП

        bindings = self.gw.викликати("bindings", {})
        b0 = bindings[0]
        self.worker.перерахувати_всі_прив_язані(
            season=2026,
            profiles=("посів",),
            organization_id=b0["organization_id"],
        )
        latest = self.gw.отримати_brain_field_latest(b0["organization_id"], b0["field_id"], season=2026)
        self.assertIn("посів", latest)
        sow = latest["посів"]
        crops = sow["page"]["культури"]
        expected = ("Кукурудза", "Пшениця озима", "Соняшник", "Соя", "Ріпак озимий", "Горох")
        self.assertEqual(tuple(crops.keys()), expected)

        for cname in expected:
            entry = crops[cname]
            self.assertIn(entry["why_id"], sow["why"])
            self.assertTrue(sow["why"][entry["why_id"]]["тверді_правила_й_джерела"])

        # Тотожність з D1 / книгою сівби / посівною одиницею
        self.assertEqual(crops["Кукурудза"]["норма_висіву"]["мін"], 55000.0)
        self.assertEqual(crops["Кукурудза"]["норма_висіву"]["макс"], 70000.0)
        self.assertEqual(crops["Кукурудза"]["посівна_одиниця"]["насінин"], 80000)
        self.assertEqual(crops["Кукурудза"]["вікно_сівби"]["від"], "2027-04-25")
        self.assertEqual(crops["Кукурудза"]["вікно_сівби"]["до"], "2027-05-05")

        sm_w = СП.смуга_d1("Пшениця озима", групи=СП.група_поля("Пшениця озима", None)["групи"])
        self.assertEqual(crops["Пшениця озима"]["норма_висіву"]["мін"], float(sm_w["насінин_га"][0]))
        self.assertEqual(crops["Пшениця озима"]["норма_висіву"]["макс"], float(sm_w["насінин_га"][1]))
        self.assertEqual(crops["Пшениця озима"]["вікно_сівби"]["від"], "2026-08-01")
        self.assertEqual(crops["Пшениця озима"]["вікно_сівби"]["до"], "2026-11-30")

        nk_sun = СП.норма_книги("Соняшник", СП.книга_сівби("Соняшник", зона="Лісостеп"))
        self.assertEqual(crops["Соняшник"]["норма_висіву"]["мін"], float(nk_sun["насінин_га"][0]))
        self.assertEqual(crops["Соняшник"]["норма_висіву"]["макс"], float(nk_sun["насінин_га"][1]))
        self.assertEqual(crops["Соняшник"]["посівна_одиниця"]["насінин"], 150000)
        self.assertEqual(crops["Соняшник"]["вікно_сівби"]["від"], "2027-04-18")
        self.assertEqual(crops["Соняшник"]["вікно_сівби"]["до"], "2027-05-06")

        nk_soy = СП.норма_книги("Соя", СП.книга_сівби("Соя", зона="Лісостеп"))
        self.assertEqual(crops["Соя"]["норма_висіву"]["мін"], float(nk_soy["насінин_га"][0]))
        self.assertEqual(crops["Соя"]["норма_висіву"]["макс"], float(nk_soy["насінин_га"][1]))
        self.assertEqual(crops["Соя"]["вікно_сівби"]["від"], "2027-04-21")
        self.assertEqual(crops["Соя"]["вікно_сівби"]["до"], "2027-05-10")

        self.assertEqual(crops["Ріпак озимий"]["норма_висіву"]["мін"], 250000.0)
        self.assertEqual(crops["Ріпак озимий"]["норма_висіву"]["макс"], 800000.0)
        self.assertEqual(crops["Ріпак озимий"]["вікно_сівби"]["від"], "2026-07-15")
        self.assertEqual(crops["Ріпак озимий"]["вікно_сівби"]["до"], "2026-10-31")

        self.assertEqual(crops["Горох"]["норма_висіву"]["мін"], 1000000.0)
        self.assertEqual(crops["Горох"]["норма_висіву"]["макс"], 1400000.0)
        self.assertEqual(crops["Горох"]["вікно_сівби"]["від"], "2027-02-15")
        self.assertEqual(crops["Горох"]["вікно_сівби"]["до"], "2027-05-31")

    def test_профіль_живлення_на_знімку_та_правила(self) -> None:
        from app.core.мозок import живлення_правила as ЖПр

        bindings = self.gw.викликати("bindings", {})
        b0 = bindings[0]
        self.worker.перерахувати_всі_прив_язані(
            season=2026,
            profiles=("живлення",),
            organization_id=b0["organization_id"],
        )
        latest = self.gw.отримати_brain_field_latest(b0["organization_id"], b0["field_id"], season=2026)
        self.assertIn("живлення", latest)
        nutr = latest["живлення"]
        page = nutr["page"]
        self.assertEqual(page["методика_типова"], "SWAT")
        self.assertEqual([m["id"] for m in page["методики"]], ["SWAT", "WARD", "Midwest", "Німеччина", "MidwestLabs", "Kansas", "Онтаріо", "Польща"])
        self.assertTrue(all(m["підключено"] for m in page["методики"]))
        self.assertIn("ЖВ-040", page["тверді_правила"])
        self.assertIn("ЖВ-005", page["тверді_правила"])
        self.assertEqual(page["ефективність_способів"]["broadcast"]["коеф_по_елементах"]["N"], 1.0)
        self.assertEqual(page["ефективність_способів"]["sow_1fert"]["коеф_по_елементах"]["N"], 1.4)
        self.assertIsNone(page["ефективність_способів"]["sow_1fert"]["коеф_по_елементах"]["P2O5"])
        self.assertIn("Кукурудза", page["культури"])
        self.assertIn("Пшениця озима", page["культури"])

        # Перевірка WARD на полі зі знімка, що має аналіз ґрунту (b_soil)
        b_soil = next(b for b in bindings if b.get("field_id") != b0.get("field_id"))
        self.worker.перерахувати_всі_прив_язані(
            season=2026,
            profiles=("живлення",),
            organization_id=b_soil["organization_id"],
        )
        soil_page = self.gw.отримати_brain_field_latest(b_soil["organization_id"], b_soil["field_id"], season=2026)["живлення"]["page"]
        if soil_page["ґрунт"]["аналіз_є"]:
            ward_corn = soil_page["культури"]["Кукурудза"]["методики"]["WARD"]
            self.assertEqual(set(ward_corn.keys()), {"Достатність", "Підтримання", "Наростання"})
            self.assertIsNotNone(ward_corn["Достатність"]["N"]["норма"])

        # Поле без аналізу ґрунту — чесне «невідомо» без вигаданих чисел
        import copy
        mem_empty = copy.deepcopy(self.worker._побудувати_пам_ять(b0["organization_id"], b0["field_id"], 2026))
        mem_empty.soil_zones = []
        mem_empty.soil_raw_for_core = None
        res_empty = ЖПр.оцінити_правила_живлення(mem_empty, target_season=2027)
        self.assertFalse(res_empty["page"]["ґрунт"]["аналіз_є"])
        self.assertEqual(res_empty["page"]["культури"]["Кукурудза"]["стан"], "невідомо")

    def test_еталон_три_вади_без_розриву_мірило_кислотність(self) -> None:
        import copy
        from app.core.мозок import розбір as РЗ
        from app.core.мозок import ротація_ворота as РВ

        bindings = self.gw.викликати("bindings", {})
        b0 = bindings[0]
        mem = copy.deepcopy(self.worker._побудувати_пам_ять(b0["organization_id"], b0["field_id"], 2026))
        # 1) Розриву немає (факт урожайності відсутній) -> грошей причин і за_кроками_грн_га немає
        mem_nogap = copy.deepcopy(mem)
        mem_nogap.atoms.pop("season.yield_t_ha", None)
        mem_nogap.yield_history.pop(2026, None)
        res_nogap = РЗ.розібрати_сезон_поля(mem_nogap, sky=self.worker.небо, реєстр_правил=self.worker.правила)
        pv = res_nogap["page"]["два_радари"]["причини_втрат"]
        self.assertIsNone(pv["розрив_грн_га"])
        self.assertTrue(all(v is None for v in pv["за_кроками_грн_га"].values()))
        for ax in pv["осі"]:
            if ax["код"] != "втрата_погода":
                self.assertIsNone(ax["грн_га"], f"{ax['код']} не має містити грн при відсутності розриву")

        # 2) Мірило звичайного року в ротації заповнюється з того самого шляху погоди, що й у розборі;
        #    кислотність у сівозміні градуюється за %, а не «критичний» від самого факту ЖВ-001
        b_soil = next(b for b in bindings if b.get("field_id") != b0.get("field_id"))
        mem_s = copy.deepcopy(self.worker._побудувати_пам_ять(b_soil["organization_id"], b_soil["field_id"], 2026))
        rot_res = РВ.оцінити_ворота_сівозміни(mem_s, sky=self.worker.небо, target_season=2027)
        k_entry = rot_res["page"]["культури"].get("Кукурудза")
        self.assertIsNotNone(k_entry)
        if mem_s.daily_weather_for_core:
            self.assertIsNotNone(k_entry["мірило_звичайного_року_т_га"])
        gr_entry = rot_res["page"]["культури"].get("Гречка")
        if gr_entry:
            for sit in gr_entry["сівозміна_живого_модуля"]["ситуації"]:
                if sit.get("код") == "кислотність" and (sit.get("відсоток") or 0) <= 10.0:
                    self.assertNotEqual(sit["рівень"], "критичний")


if __name__ == "__main__":
    unittest.main()
