# -*- coding: utf-8 -*-
"""Хвиля 3 · Пакет W3-E: Автотести модуля «Карти-завдання (VRA)» і вітрини Точного землеробства.

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. `vra-export.js` у живому Node ESM:
     - блокує експорт без затвердженого `plan_approval.snapshot_sha256` (захист від подвійних норм);
     - блокує експорт при `rate: null` у бодай одній зоні (закон «немає даних ≠ 0»);
     - формує валідні GeoJSON, ISO 11783-10 `TASKDATA.XML` (перевіряється парсером `defusedxml`),
       DBF-сумісний CSV (усі колонки ≤10 ASCII-символів) та маніфест із бейджем термінала.
  2. Безпеку `vra.php` (CSRF, same-origin, `FF_HIDDEN_HASHES`, append-only `POST`, без зашитих років).
  3. Вітрину `precisionAgShowcase` у `field-card-brain.js` (read-only) і `menu.js` (`onTest` vs live).
  4. Валідний синтаксис JS (`node --check`) і 0 забороненої лексики.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import unittest

from defusedxml import ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"


class TestWave3VraAndPrecisionShowcase(unittest.TestCase):
    def test_01_vra_export_gates_and_valid_isoxml_geojson_csv(self) -> None:
        vra_url = (SITE / "vra-export.js").resolve().as_uri()
        node_code = f"""
import {{ buildVraPrescription, buildGeoJson, buildIsoXmlTaskData, buildRatesCsv, buildManifest, sha256Hex }} from {json.dumps(vra_url)};

const poly1 = {{ type: 'Polygon', coordinates: [[[28.10, 49.90], [28.11, 49.90], [28.11, 49.91], [28.10, 49.91], [28.10, 49.90]]] }};
const poly2 = {{ type: 'Polygon', coordinates: [[[28.11, 49.90], [28.12, 49.90], [28.12, 49.91], [28.11, 49.91], [28.11, 49.90]]] }};

// 1) Незатверджений план -> заблоковано
const unapproved = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Поле 1', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: '', approved: false,
  zones: [{{ zone_id: 1, area_ha: 30, rate: 120, geometry: poly1 }}],
}});

// 2) Відсутня норма в одній зоні (null) -> заблоковано (чесне незнання != 0)
const nullRate = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Поле 1', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: 'abc123456789', approved: true,
  zones: [
    {{ zone_id: 1, area_ha: 30, rate: 120, geometry: poly1 }},
    {{ zone_id: 2, area_ha: 25, rate: null, geometry: poly2 }},
  ],
}});

// 3) Валідний затверджений план -> GeoJSON + ISOXML + CSV + Manifest
const okRx = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Поле 1', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: 'abc1234567890000', approved: true,
  zones: [
    {{ zone_id: 1, area_ha: 30, rate: 110, geometry: poly1 }},
    {{ zone_id: 2, area_ha: 25, rate: 140, geometry: poly2 }},
  ],
}});

const geo = buildGeoJson(okRx);
const xml = buildIsoXmlTaskData(okRx);
const csv = buildRatesCsv(okRx);
const sha = await sha256Hex(xml);
const man = buildManifest(okRx, 'isoxml', sha);

console.log(JSON.stringify({{ unapproved, nullRate, ok: okRx.ok, geo, xml, csv, sha, man }}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", node_code], capture_output=True, text=True, encoding="utf-8", check=True)
        res = json.loads(proc.stdout)

        self.assertFalse(res["unapproved"]["ok"])
        self.assertTrue(any("plan_approval" in e for e in res["unapproved"]["errors"]))
        self.assertFalse(res["nullRate"]["ok"])
        self.assertTrue(any("незнання" in e for e in res["nullRate"]["errors"]))
        self.assertTrue(res["ok"])

        # Перевірка GeoJSON
        geo_obj = json.loads(res["geo"])
        self.assertEqual(geo_obj["type"], "FeatureCollection")
        self.assertEqual(len(geo_obj["features"]), 2)
        self.assertEqual(geo_obj["features"][0]["properties"]["RATE"], 110)

        # Перевірка ISOXML TASKDATA.XML через реальний XML-парсер defusedxml
        root = ET.fromstring(res["xml"])
        self.assertEqual(root.tag, "ISO11783_TaskData")
        self.assertEqual(root.attrib.get("VersionMajor"), "4")
        tzns = root.findall(".//TZN")
        self.assertEqual(len(tzns), 2)
        pdvs = root.findall(".//PDV")
        self.assertEqual([p.attrib.get("B") for p in pdvs], ["11000", "14000"])

        # Перевірка DBF-сумісних заголовків CSV (<=10 ASCII символів)
        header_cols = res["csv"].lstrip("\ufeff").splitlines()[0].split(";")
        for col in header_cols:
            self.assertLessEqual(len(col), 10, msg=f"Колонка CSV довша за 10 символів DBF: {col}")
            self.assertRegex(col, r"^[A-Z0-9_]+$")

        # Маніфест містить client_sha256_informational=true та застереження термінала
        man = json.loads(res["man"])
        self.assertTrue(man["client_sha256_informational"])
        self.assertIn("термінал", man["disclaimer"].lower())
        self.assertEqual(len(res["sha"]), 64)

    def test_02_vra_php_security_and_field_card_precision_showcase(self) -> None:
        vra_php = (SITE / "vra.php").read_text(encoding="utf-8")
        self.assertIn("ff_require()", vra_php)
        self.assertIn("ff_csrf()", vra_php)
        self.assertIn("ff_same_origin_json(", vra_php)
        self.assertIn("ff_is_hidden_field", vra_php)
        self.assertIn("ff_farm_visible_field_ids", vra_php)
        self.assertIn("/rest/v1/field_vra_export", vra_php)
        self.assertNotRegex(vra_php, r"ff_request\s*\(\s*['\"](PATCH|DELETE)['\"].*field_vra_export")
        self.assertIsNone(re.search(r"прибут|скаут", vra_php, re.IGNORECASE))

        # Вітрина Точного землеробства в field-card-brain.js
        brain_url = (SITE / "field-card-brain.js").resolve().as_uri()
        node_code = f"""
import {{ precisionAgShowcase }} from {json.dumps(brain_url)};
globalThis.location = {{ hostname: 'test.field-factor.com' }};
const htmlFull = precisionAgShowcase(
  {{ farmId: 'org1', field: {{ id: 'f1' }} }},
  {{
    full: true,
    tracksPlans: [{{ title: 'Колія 30 м', updated_at: '2026-12-18T12:00:00Z' }}],
    vraExports: [{{ step: 'живлення', format: 'isoxml', created_at: '2026-12-18T13:00:00Z' }}],
  }}
);
const htmlEmpty = precisionAgShowcase({{ farmId: 'org1', field: {{ id: 'f1' }} }}, {{ full: true, tracksPlans: [], vraExports: [] }});
console.log(JSON.stringify({{ htmlFull, htmlEmpty }}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", node_code], capture_output=True, text=True, encoding="utf-8", check=True)
        out = json.loads(proc.stdout)
        self.assertIn("Колія 30 м", out["htmlFull"])
        self.assertIn("ISOXML", out["htmlFull"])
        self.assertIn("tracks.php", out["htmlFull"])
        self.assertIn("vra.php", out["htmlFull"])
        self.assertIn("ще не створено", out["htmlEmpty"])
        self.assertIn("ще не видавались", out["htmlEmpty"])

    def test_03_menu_wires_vra_only_on_test_and_js_syntax(self) -> None:
        for fn in ("vra-export.js", "menu.js", "field-card-brain.js"):
            p = SITE / fn
            res = subprocess.run(["node", "--check", str(p)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, msg=f"node --check {fn}: {res.stderr}")
            self.assertIsNone(re.search(r"прибут|скаут", p.read_text(encoding="utf-8"), re.IGNORECASE))

        menu_src = (SITE / "menu.js").read_text(encoding="utf-8")
        proc = subprocess.run(
            ["node", "-e", menu_src + "\nconst t=globalThis.FFMenu.sections({farm:'o',full:true,admin:true,test:true}).filter(Boolean);const l=globalThis.FFMenu.sections({farm:'o',full:true,admin:true,test:false}).filter(Boolean);console.log(JSON.stringify({t:JSON.stringify(t).includes('vra.php'),l:JSON.stringify(l).includes('vra.php')}));"],
            capture_output=True, text=True, encoding="utf-8", check=True,
        )
        flags = json.loads(proc.stdout)
        self.assertTrue(flags["t"])
        self.assertFalse(flags["l"])

    def test_04_db_alignment_tracks_resources_and_seeding_unit_regression(self) -> None:
        # 1. tracks.php: field_tracks_plan + farm_machine (swath_m ?? width_m) + ліміти міграції 15
        tracks_php = (SITE / "tracks.php").read_text(encoding="utf-8")
        for needle in (
            "ff_require()",
            "ff_csrf()",
            "ff_same_origin_json(",
            "ff_is_hidden_field",
            "ff_farm_visible_field_ids",
            "/rest/v1/field_tracks_plan",
            "/rest/v1/farm_machine",
            "2097152",
            "262144",
            "effective_swath_m",
            "swath_m",
            "width_m",
        ):
            self.assertIn(needle, tracks_php, msg=f"tracks.php не містить: {needle}")
        self.assertIsNone(re.search(r"прибут|скаут", tracks_php, re.IGNORECASE))

        # 2. resources.php: геометрія farm_machine (міграція 16) + CHECK-обмеження + CSRF
        res_php = (SITE / "resources.php").read_text(encoding="utf-8")
        for needle in (
            "ff_csrf()",
            "ff_same_origin_json()",
            "update_machine_geometry",
            "swath_m",
            "gauge_m",
            "tire_mm",
            "section_count",
            "row_count",
            "row_spacing_cm",
            "control_mode",
            "vra_compatible",
            "section_control",
        ):
            self.assertIn(needle, res_php, msg=f"resources.php не містить: {needle}")
        self.assertIsNone(re.search(r"прибут|скаут", res_php, re.IGNORECASE))

        # 3. vra.php: сезон 2024..2040, ліміт 1 МБ zone_rates, обробка 23514 plan_approval
        vra_php = (SITE / "vra.php").read_text(encoding="utf-8")
        self.assertIn("2024", vra_php)
        self.assertIn("1048576", vra_php)
        self.assertIn("23514", vra_php)

        # 4. Регресія одиниці норми сівби (посівна_одиниця як dict не стає рядком-обʼєктом)
        import sys
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from app.core.мозок.виконання_сезону import витягти_планові_завдання
        tasks = витягти_планові_завдання(
            organization_id="org1",
            field_id="f1",
            season=2027,
            результати_етапів={
                "посів": {
                    "варіанти": [
                        {
                            "рішення_етапу": {
                                "культура": "Кукурудза",
                                "норма_по_га": 1.0,
                                "посівна_одиниця": {"насінин": 80000},
                            }
                        }
                    ]
                }
            },
        )
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["одиниця"], "п.о./га")


if __name__ == "__main__":
    unittest.main()
