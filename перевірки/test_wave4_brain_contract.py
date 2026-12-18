# -*- coding: utf-8 -*-
"""Хвиля 4 · Пакет W4-A: Автотести контракту семантики DTO, єдиної безпеки PHP та блокування нульових VRA.

Перевіряє 100% офлайн ($0.00, 0 skipped):
  1. Єдине джерело FF_HIDDEN_HASHES: хеші прихованих полів живуть ЛИШЕ в intake-server.php
     (0 дублікатів у planning.php, field-card.php, tracks.php, vra.php).
  2. Жорстка перевірка field_id господарства на POST у tracks.php і vra.php (ff_farm_visible_field_ids).
  3. Блокування експорту VRA при всіх нульових нормах ([0, 0] -> blocked) і дозвіл при
     частково-нульових зональних картах ([0, 45] -> allowed) — на клієнті (vra-export.js) і сервері (vra.php).
  4. Спільний модуль cabinet-common.js у живому Node ESM (numOrNull, safeText, esc, fmtNum, canonField, DATA_TRUST_LEVELS).
  5. Валідний синтаксис і 0 забороненої лексики у всіх файлах W4-A.
"""
from __future__ import annotations

import json
import pathlib
import re
import subprocess
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SITE = ROOT.parent / "FieldFactor_сайт_Antigravity" / "код"
if not SITE.is_dir():
    SITE = ROOT.parent / "FieldFactor_сайт" / "код"


class TestWave4BrainContractAndSecurity(unittest.TestCase):
    def test_01_single_source_of_truth_for_hidden_fields_and_field_ownership(self) -> None:
        intake = (SITE / "intake-server.php").read_text(encoding="utf-8")
        self.assertIn("FF_HIDDEN_HASHES", intake)
        self.assertIn("function ff_is_hidden_field_id(", intake)
        self.assertIn("function ff_is_hidden_field(", intake)
        self.assertIn("function ff_farm_visible_field_ids(", intake)
        self.assertIn("function ff_same_origin_json(int $maxBytes=16384)", intake)

        # Жодного дублювання сирого хешу прихованих полів у 4 кабінетних PHP-файлах
        hash_marker = "14c397191145fd1af58b08bfd177f8a34167b0e1db49db5e332fc80b570c6125"
        for fn in ("planning.php", "field-card.php", "tracks.php", "vra.php"):
            txt = (SITE / fn).read_text(encoding="utf-8")
            self.assertNotIn(hash_marker, txt, msg=f"Знайдено дублікат FF_HIDDEN_HASHES у {fn} — має братися з intake-server.php")

        # POST у tracks.php та vra.php перевіряють приналежність field_id господарству
        for fn in ("tracks.php", "vra.php"):
            txt = (SITE / fn).read_text(encoding="utf-8")
            self.assertIn("ff_farm_visible_field_ids(", txt, msg=f"{fn} має перевіряти приналежність field_id господарству")
            self.assertIn("ff_is_hidden_field_id(", txt, msg=f"{fn} має перевіряти прихований field_id")

    def test_02_vra_blocks_all_zero_rates_but_allows_partial_zero(self) -> None:
        vra_url = (SITE / "vra-export.js").resolve().as_uri()
        node_code = f"""
import {{ buildVraPrescription }} from {json.dumps(vra_url)};
const poly1 = {{ type: 'Polygon', coordinates: [[[28.10, 49.90], [28.11, 49.90], [28.11, 49.91], [28.10, 49.91], [28.10, 49.90]]] }};
const poly2 = {{ type: 'Polygon', coordinates: [[[28.11, 49.90], [28.12, 49.90], [28.12, 49.91], [28.11, 49.91], [28.11, 49.90]]] }};

const allZero = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Карпівці', season: 2027, step: 'живлення', product: 'Азот (N)', unit: 'кг/га',
  snapshotSha256: 'abc1234567890', approved: true,
  zones: [
    {{ zone_id: 1, area_ha: 30, rate: 0, geometry: poly1 }},
    {{ zone_id: 2, area_ha: 25, rate: 0, geometry: poly2 }},
  ],
}});

const partialZero = buildVraPrescription({{
  fieldId: 'f1', fieldName: 'Карпівці', season: 2027, step: 'живлення', product: 'Фосфор (P2O5)', unit: 'кг/га',
  snapshotSha256: 'abc1234567890', approved: true,
  zones: [
    {{ zone_id: 1, area_ha: 30, rate: 0, geometry: poly1 }},
    {{ zone_id: 2, area_ha: 25, rate: 45, geometry: poly2 }},
  ],
}});

console.log(JSON.stringify({{ allZero, partialZero }}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", node_code], capture_output=True, text=True, encoding="utf-8", check=True)
        res = json.loads(proc.stdout)
        self.assertFalse(res["allZero"]["ok"], msg="Карта з усіма нульовими нормами має бути заблокована")
        self.assertTrue(any("0" in e for e in res["allZero"]["errors"]))
        self.assertTrue(res["partialZero"]["ok"], msg="Зональна карта з 0 в одній зоні та 45 в іншій має бути дозволена")

        # Серверний захист у vra.php також не приймає повністю нульові норми
        vra_php = (SITE / "vra.php").read_text(encoding="utf-8")
        self.assertIn("$hasPositiveRate", vra_php)

    def test_03_cabinet_common_dto_helpers_and_trust_levels(self) -> None:
        common_url = (SITE / "cabinet-common.js").resolve().as_uri()
        node_code = f"""
import {{ numOrNull, safeText, esc, fmtNum, canonField, DATA_TRUST_LEVELS, trustBadgeHtml }} from {json.dumps(common_url)};
console.log(JSON.stringify({{
  nNull: numOrNull(null),
  nEmpty: numOrNull(''),
  nBool: numOrNull(true),
  nObj: numOrNull({{ a: 1 }}),
  nZero: numOrNull(0),
  nStr: numOrNull('42.5'),
  sObj: safeText({{ насінин: 80000 }}, 'п.о./га'),
  sOk: safeText('  тис./га  ', 'п.о./га'),
  escaped: esc('<script>"&'),
  fmtEmpty: fmtNum(null),
  c1: canonField({{ id: 'f1', name: 'Карпівці', area: '105.4' }}),
  c2: canonField({{ fieldId: 'f2', areaHa: 50 }}),
  c3: canonField({{ field_id: 'f3', площа_га: null }}),
  trustKeys: Object.keys(DATA_TRUST_LEVELS),
  aiBadge: trustBadgeHtml('ai_unverified'),
}}));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", node_code], capture_output=True, text=True, encoding="utf-8", check=True)
        r = json.loads(proc.stdout)
        self.assertIsNone(r["nNull"])
        self.assertIsNone(r["nEmpty"])
        self.assertIsNone(r["nBool"])
        self.assertIsNone(r["nObj"])
        self.assertEqual(r["nZero"], 0)
        self.assertEqual(r["nStr"], 42.5)
        self.assertEqual(r["sObj"], "п.о./га")
        self.assertEqual(r["sOk"], "тис./га")
        self.assertEqual(r["escaped"], "&lt;script&gt;&quot;&amp;")
        self.assertEqual(r["fmtEmpty"], "немає даних")
        self.assertEqual(r["c1"], {"field_id": "f1", "name": "Карпівці", "area_ha": 105.4})
        self.assertEqual(r["c2"], {"field_id": "f2", "name": "f2", "area_ha": 50})
        self.assertEqual(r["c3"], {"field_id": "f3", "name": "f3", "area_ha": None})
        self.assertEqual(r["trustKeys"], ["fact", "core", "indicative", "ai_unverified"])
        self.assertIn("Оцінка ШІ, не перевірено", r["aiBadge"])

    def test_04_build_cabinet_includes_common_and_resources_and_clean_vocab(self) -> None:
        bc = (SITE / "build_cabinet.cjs").read_text(encoding="utf-8")
        self.assertIn("'cabinet-common.js'", bc)
        self.assertIn("'resources.php'", bc)
        for fn in ("cabinet-common.js", "vra-export.js", "build_cabinet.cjs"):
            res = subprocess.run(["node", "--check", str(SITE / fn)], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(res.returncode, 0, msg=f"node --check {fn}: {res.stderr}")
        for fn in ("cabinet-common.js", "intake-server.php", "vra-export.js", "vra.php", "tracks.php", "planning.php", "field-card.php"):
            txt = (SITE / fn).read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"прибут|скаут", txt, re.IGNORECASE), msg=f"Заборонена лексика в {fn}")

    def test_05_core_vra_without_zonal_needs_never_invents_zeros_and_tracks_bridge(self) -> None:
        import sys
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        from app.core.мозок import живлення_лп as ЖЛп

        zones = [{"назва": "Зона 1", "площа_га": 31.6}, {"назва": "Зона 2", "площа_га": 27.8}]
        # 1. Без зональних потреб -> None (НЕ 0!) та статус "не_пораховано"
        r_missing = ЖЛп.порахувати_зональні_норми_vra(
            soil_zones=zones,
            tech_compat={"vra_можливе": True},
            catalog=[],
            res_map={},
            op_rates=[],
            спосіб_внесення="broadcast",
            стеля_n=120.0,
            uniform_basket_cost_ha=5000.0,
            zone_needs_override=None,
        )
        self.assertFalse(r_missing["vra_доступно"])
        self.assertEqual(r_missing["статус"], "не_пораховано")
        self.assertEqual(r_missing["причина"], "немає_зональних_потреб")
        for zr in r_missing["зони"]:
            self.assertIsNone(zr["N_кг_га"])
            self.assertIsNone(zr["P2O5_кг_га"])
            self.assertIsNone(zr["K2O_кг_га"])

        # 2. Усі зональні потреби = 0 -> vra_доступно=False, статус "не_пораховано"
        r_zero = ЖЛп.порахувати_зональні_норми_vra(
            soil_zones=zones,
            tech_compat={"vra_можливе": True},
            catalog=[],
            res_map={},
            op_rates=[],
            спосіб_внесення="broadcast",
            стеля_n=120.0,
            uniform_basket_cost_ha=5000.0,
            zone_needs_override=[{"N": 0, "P2O5": 0, "K2O": 0}, {"N": 0, "P2O5": 0, "K2O": 0}],
        )
        self.assertFalse(r_zero["vra_доступно"])
        self.assertEqual(r_zero["статус"], "не_пораховано")
        self.assertEqual(r_zero["причина"], "нульові_зональні_норми")

        # 3. Двосторонній міст Tracks iframe <-> tracks.php
        bt = (SITE / "build_tracks_cabinet.cjs").read_text(encoding="utf-8")
        tr = (SITE / "tracks.php").read_text(encoding="utf-8")
        for tok in ("ff-tracks-request-state", "ff-tracks-restore-state", "ff-tracks-state", "ff-tracks-restored"):
            self.assertIn(tok, bt, msg=f"build_tracks_cabinet.cjs не містить {tok}")
            self.assertIn(tok, tr, msg=f"tracks.php не містить {tok}")


if __name__ == "__main__":
    unittest.main()
