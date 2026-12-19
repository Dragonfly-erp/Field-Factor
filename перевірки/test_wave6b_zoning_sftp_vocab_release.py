# -*- coding: utf-8 -*-
"""Хвиля 6 · W6-B/C/D: автотести звіту V4, чистки legacy-термінології, SFTP-деплою, Кошика А й SQL пісочниці."""
from __future__ import annotations

import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

CORE_ROOT = Path(__file__).resolve().parents[1]
SITE_CANDIDATES = (
    Path(r"C:\WORK D\FieldFactor_сайт_Antigravity\код"),
    Path(r"C:\WORK D\FieldFactor_сайт\код"),
)
HANDOFF_SQL = Path(
    r"C:\WORK D\FieldFactor\робота\_вхід\2026-12-15_Antigravity_планування"
    r"\35_хвиля6_пакет2_w6bcd_зонування_sftp_кошикА\sql\18_test_zoning_fields_from_campaign.sql"
)
HANDOFF_ROLLBACK = HANDOFF_SQL.with_name("18_test_zoning_fields_from_campaign_rollback.sql")


def _find_site() -> Path:
    for p in SITE_CANDIDATES:
        if p.is_dir() and (p / "zoning.php").is_file():
            return p
    raise FileNotFoundError("Не знайдено теку сайту FieldFactor.")


class TestWave6BZoningSftpVocabRelease(unittest.TestCase):
    def test_01_zoning_report_v4_payload_html_pdf_png(self) -> None:
        sys.path.insert(0, str(CORE_ROOT / "app" / "core"))
        import зонування_звіт_v4 as ZV  # type: ignore[import-not-found]

        labels = np.zeros((40, 40), dtype="int32")
        labels[2:38, 2:20] = 1
        labels[2:38, 20:38] = 2
        slope = np.where(labels == 1, 1.2, np.where(labels == 2, 4.8, np.nan)).astype("float32")
        twi = np.where(labels == 1, 8.1, np.where(labels == 2, 5.4, np.nan)).astype("float32")
        res = {
            "режим": "auto_v4",
            "версія": "4.0",
            "utm_epsg": 32635,
            "обраний": {
                "мітки": labels,
                "k": 2,
                "площі_га": [16.2, 16.2],
                "метод": "ward",
                "однорідність": 0.78,
                "перевірка_r2": 0.44,
                "перевірка_статус": "незалежна перевірка OK",
            },
            "вивчення_шарів": {
                "ваги": {"slope": 0.6, "twi": 0.4},
                "таблиця": [
                    {"шар": "slope", "надійність": 0.9, "сила_r2": 0.5, "бал": 0.405, "статус": "взято"},
                    {"шар": "twi", "надійність": 0.85, "сила_r2": 0.35, "бал": 0.253, "статус": "взято"},
                ],
            },
        }
        payload = ZV.зібрати_payload_звіту_v4(
            res,
            "Тест-поле W6-B",
            {"slope": slope, "twi": twi},
            дата="2026-12-19",
            господарство="Пісочниця",
            включити_pdf=True,
        )
        self.assertIn("Зони і шари", payload["report_html"])
        self.assertIsNone(re.search(r"прибут|скаут", payload["report_html"], re.IGNORECASE))
        png_bytes = base64.b64decode(payload["zone_png_b64"])
        self.assertTrue(png_bytes.startswith(b"\x89PNG"))
        self.assertTrue(payload["has_report_pdf"])
        self.assertEqual(payload["report_pdf_pages"], 1)
        pdf_bytes = base64.b64decode(payload["report_pdf_b64"])
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

    def test_02_zoning_php_js_report_and_swat_wiring(self) -> None:
        site = _find_site()
        php_txt = (site / "zoning.php").read_text(encoding="utf-8")
        js_txt = (site / "zoning.js").read_text(encoding="utf-8")
        for needle in (
            "function zoning_report_html(",
            "case 'report_html':",
            "case 'report_pdf':",
            "case 'swat_csv':",
            "unset($result->kml,$result->sampling,$result->report_html,$result->report_pdf_b64);",
            "$result->has_report_pdf=!empty($result->report_pdf_b64);",
            "inline",
            "ff_is_hidden_field_id",
        ):
            self.assertIn(needle, php_txt, f"Відсутнє {needle!r} у zoning.php")
        for needle in (
            "Паспорт зон (SWAT CSV)",
            "Звіт «Зони і шари» (HTML/PDF)",
            "format:'report_html'",
            "format:'report_pdf'",
            "has_report_pdf",
        ):
            self.assertIn(needle, js_txt, f"Відсутнє {needle!r} у zoning.js")
        self.assertIsNone(re.search(r"прибут|скаут", php_txt, re.IGNORECASE))
        self.assertIsNone(re.search(r"прибут|скаут", js_txt, re.IGNORECASE))

    def test_03_legacy_vocab_cleaned_outside_brain(self) -> None:
        clean_full = (
            "app/core/контракт_розвязувача.py",
            "app/core/потреби_захисту.py",
            "app/core/бюджет_сервер.py",
            "app/core/документ_клієнта.py",
        )
        for rel in clean_full:
            txt = (CORE_ROOT / rel).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"скаут", txt, re.IGNORECASE), f"Залишилось старе слово у {rel}")

        # У системи_захисту.py дозволено ЛИШЕ внутрішній ключ схеми атомів `"захист_скаутинг"`
        sz_txt = (CORE_ROOT / "app/core/системи_захисту.py").read_text(encoding="utf-8")
        sz_hits = [
            (i, line.strip())
            for i, line in enumerate(sz_txt.splitlines(), 1)
            if re.search(r"скаут", line, re.IGNORECASE)
        ]
        self.assertEqual(len(sz_hits), 1, f"Очікувався лише ключ захист_скаутинг, знайдено: {sz_hits}")
        self.assertIn('"захист_скаутинг"', sz_hits[0][1])

        # У legacy_canonical_adapter.py notes очищено; legacy_term лишається для сумісності
        lca_txt = (CORE_ROOT / "app/core/legacy_canonical_adapter.py").read_text(encoding="utf-8")
        self.assertIn('notes="залежність — обстеження поля; сказати її явно"', lca_txt)
        self.assertIn('legacy_term="не оцінюється: немає скаутингу"', lca_txt)

    def test_04_deploy_test_sftp_cred_file_and_redaction(self) -> None:
        sys.path.insert(0, str(CORE_ROOT / "scripts"))
        import deploy_test_sftp as D  # type: ignore[import-not-found]

        fake_secret = "SUPER_SECRET_TEST_PW_999"
        with tempfile.TemporaryDirectory(prefix="ff_sftp_test_") as td:
            tdir = Path(td)
            cred_fp = tdir / "FieldFactor_Test_SFTP.txt"
            cred_fp.write_text(
                "# Тестовий файл\n"
                "HOST=wvh6.mirohost.net\n"
                "PORT=22\n"
                "USER=ff_test_deploy\n"
                f"PASSWORD={fake_secret}\n"
                "CHROOT=test.field-factor.com\n",
                encoding="utf-8",
            )
            sample = tdir / "zoning.php"
            sample.write_text("<?php echo 'ok';\n", encoding="utf-8")

            cred = D.read_cred_file(cred_fp)
            self.assertIsNotNone(cred)
            self.assertEqual(cred["username"], "ff_test_deploy")
            self.assertEqual(cred["port"], 22)
            self.assertEqual(D.validate_credentials(cred), [])

            meta = D.sanitize_cred_meta(cred)
            self.assertTrue(meta["has_password"])
            self.assertNotIn(fake_secret, json.dumps(meta, ensure_ascii=False))

            # Chroot дозволяє /cabinet лише для ff_test_deploy
            self.assertEqual(D.validate_remote_root("/cabinet", chroot_test_user=True, username="ff_test_deploy"), [])
            self.assertTrue(D.validate_remote_root("/cabinet", chroot_test_user=True, username="other_user"))
            self.assertTrue(D.validate_remote_root("/field-factor.com/cabinet", chroot_test_user=True, username="ff_test_deploy"))
            self.assertTrue(D.validate_remote_root("/cabinet/../field-factor.com", chroot_test_user=True, username="ff_test_deploy"))
            self.assertTrue(D.validate_rel_path("./private/intake-server.php", allow_intake_server=False))

            # CLI dry-run з --cred-file не витікає пароль
            proc = subprocess.run(
                [
                    sys.executable, "-X", "utf8", "-B",
                    str(CORE_ROOT / "scripts" / "deploy_test_sftp.py"),
                    "--local-root", str(tdir),
                    "--remote-root", "/cabinet",
                    "--cred-file", str(cred_fp),
                    "--files", "zoning.php",
                    "--no-syntax-check",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            self.assertNotIn(fake_secret, proc.stdout)
            self.assertNotIn(fake_secret, proc.stderr)

    def test_05_build_cabinet_basket_a_files(self) -> None:
        site = _find_site()
        builder = site / "build_cabinet.cjs"
        sources = site.parent / "джерела"
        if not sources.is_dir():
            btxt = builder.read_text(encoding="utf-8")
            for fn in ("dir-pest.php", "dir-substance.php", "fields.php", "layers.php", "office.php", "weather.php", "private/dir-screens.php"):
                self.assertIn(fn, btxt)
            return
        with tempfile.TemporaryDirectory(prefix="ff_cab_w6b_") as td:
            env = dict(os.environ, FF_OUT=td)
            proc = subprocess.run(["node", str(builder)], cwd=str(site), env=env, capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            cab = Path(td) / "cabinet"
            for rel in (
                "dir-pest.php",
                "dir-substance.php",
                "private/dir-screens.php",
                "fields.php",
                "layers.php",
                "office.php",
                "weather.php",
                "zoning.php",
                "zoning.js",
            ):
                self.assertTrue((cab / rel).is_file(), f"Не скопійовано у збірку Кошика А: {rel}")

    def test_06_seed_sql_guards_sandbox_only(self) -> None:
        self.assertTrue(HANDOFF_SQL.is_file(), f"Відсутній SQL: {HANDOFF_SQL}")
        self.assertTrue(HANDOFF_ROLLBACK.is_file(), f"Відсутній rollback SQL: {HANDOFF_ROLLBACK}")
        sql = HANDOFF_SQL.read_text(encoding="utf-8")
        rb = HANDOFF_ROLLBACK.read_text(encoding="utf-8")
        self.assertIn("Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]", sql)
        self.assertIn("raise exception", sql.lower())
        self.assertIn("on conflict", sql.lower())
        self.assertIn("between 1900 and 2100", sql.lower())
        self.assertIn("length(c.field_id) between 1 and 120", sql.lower())
        self.assertIn("^[a-f0-9]{64}$", sql)
        self.assertIn("Агроінвест [ТЕСТ-ПІСОЧНИЦЯ 2027]", rb)
        self.assertIn("4.0-test-seed", rb)
        self.assertIsNone(re.search(r"wcgcikeeovzrjedgmrjp", sql, re.IGNORECASE))
        self.assertIsNone(re.search(r"прибут|скаут", sql, re.IGNORECASE))

    def test_07_brain_data_json_no_scouting_and_k2o_cap_source(self) -> None:
        import warnings

        data_dir = CORE_ROOT / "app" / "core" / "мозок" / "дані"
        for jf in sorted(data_dir.glob("*.json")):
            txt = jf.read_text(encoding="utf-8")
            parsed = json.loads(txt)
            self.assertIsInstance(parsed, (dict, list))
            hits = re.findall(r"скаутинг|скауту", txt, flags=re.IGNORECASE)
            self.assertEqual(hits, [], f"Знайдено заборонене слово у {jf.name}: {hits[:5]}")

        # Діагностика стелі K₂O книги SWAT (живлення_книги.json → crops._CAPK)
        sys.path.insert(0, str(CORE_ROOT / "app" / "core" / "мозок"))
        import живлення_лп as ЖЛ  # type: ignore[import-not-found]

        zones = [
            {"зона": "1", "площа_га": 20.0},
            {"зона": "2", "площа_га": 20.0},
        ]
        res = ЖЛ.порахувати_зональні_норми_vra(
            soil_zones=zones,
            tech_compat={"vra_можливе": True},
            catalog=[
                {
                    "rec_id": "test-kcl",
                    "назва": "Калій хлористий",
                    "форма": "гранули",
                    "n_pct": 0.0,
                    "p2o5_pct": 0.0,
                    "k2o_pct": 60.0,
                    "s_pct": 0.0,
                    "mgo_pct": 0.0,
                    "is_liquid": False,
                },
            ],
            res_map={"калій хлористий": {"price_uah": 20000.0, "unit": "т"}},
            op_rates={},
            спосіб_внесення="broadcast",
            стеля_n=110.0,
            uniform_basket_cost_ha=3000.0,
            crop_name="Кукурудза",
            zone_needs_override=[
                {"N": 0.0, "P2O5": 0.0, "K2O": 90.0},
                {"N": 0.0, "P2O5": 0.0, "K2O": 60.0},
            ],
        )
        cap = res["обмеження_стелі"]
        self.assertEqual(cap["K2O_стеля_книги_кг_га"], 90.0)
        self.assertEqual(cap["K2O_стеля_джерело"], "живлення_книги.json → crops._CAPK")
        self.assertIn("Зона 1", cap["зони_K2O_від_90"])
        self.assertIn("crops._CAPK", cap["примітка"] or "")

        # Відсутність RuntimeWarning: Mean of empty slice при даунсемплінгу Ward з порожніми краями
        from app.core import зонування_інтелект as ЗІ  # type: ignore[import-not-found]

        h, w = 80, 80
        mask = np.zeros((h, w), dtype=bool)
        mask[1:61, 1:61] = True  # лишає повністю порожні крайові блоки
        yy, xx = np.mgrid[0:h, 0:w].astype("float32")
        feats = {"s1": yy, "s2": xx}
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always", RuntimeWarning)
            ЗІ.кластеризація_ward_суміжність(
                feats,
                ["s1", "s2"],
                {"s1": 0.5, "s2": 0.5},
                mask,
                mask,
                2,
                крок_м=5.0,
                max_ward_cells=1000,
            )
        mean_warns = [w_item for w_item in caught if "Mean of empty slice" in str(w_item.message)]
        self.assertEqual(mean_warns, [], f"Залишився RuntimeWarning: {mean_warns}")

    def test_08_planning_php_per_step_profiles_and_no_duplication(self) -> None:
        site = _find_site()
        php_txt = (site / "planning.php").read_text(encoding="utf-8")
        for needle in (
            "$stepProfilesMap = [",
            "$stepProfiles = $stepProfilesMap[$step] ?? $stepProfilesMap['overview'];",
            "&profile=in.('.implode(',', array_map('rawurlencode', $stepProfiles))",
            "ob_start('ob_gzhandler')",
            "if ($prof === 'живлення')",
            "if ($prof === 'захист_варіанти')",
            "if ($prof === 'бюджет_варіанти')",
            "if ($prof === 'пайплайн_технології')",
            "$slimPipe['selected_package']",
            "foreach ($sowRawRuns as $r)",
        ):
            self.assertIn(needle, php_txt, f"Відсутнє {needle!r} у planning.php")
        # Старий безумовний повний прохід по $brainRuns для *Rules має бути прибрано
        self.assertNotIn("elseif ($prof === 'захист_варіанти') $protRules", php_txt)


if __name__ == "__main__":
    unittest.main()
