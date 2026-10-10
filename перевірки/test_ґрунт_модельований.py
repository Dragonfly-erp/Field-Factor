# -*- coding: utf-8 -*-
"""Bounded offline SoilGrids coverage and unit tests. No farm IDs or data.

python -X utf8 "перевірки/test_ґрунт_модельований.py"

A region tile sampled only at measured contour centroids discards all
non-contoured registered fields despite their valid registry centroids.
This tests actual algorithmic coverage (133 synthetic IDs, 45 contour
centroids, 88 registry centroids), not a hardcoded Source count.
"""
import importlib.util
import json
import tempfile
import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PATH = ROOT / "перевірки" / "ґрунт_модельований.py"
spec = importlib.util.spec_from_file_location("soilgrids_sample_test", PATH)
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)


class SoilModelCentroidAndUnitAcceptance(unittest.TestCase):
    def registry(self):
        return {
            "SYNTH_%03d" % i: {
                "field_id": "SYNTH_%03d" % i,
                "центроїд_lat": 50.0 + i * .001,
                "центроїд_lon": 28.0 + i * .001,
                "має_контур": "так" if i <= 45 else "ні"}
            for i in range(1, 134)
        }

    def geometry(self, reg):
        return {
            field: {
                "центроїд_lat": values["центроїд_lat"],
                "центроїд_lon": values["центроїд_lon"],
                "зон": 3}
            for i, (field, values) in enumerate(reg.items(), 1)
            if i <= 45
        }

    def test_every_registered_centroid_is_used_with_or_without_contour(self):
        reg = self.registry()
        geom = self.geometry(reg)
        points, missing, counts = S.точки_полів(reg, geom)
        self.assertEqual(len(points), 133)
        self.assertEqual(missing, [])
        self.assertEqual(counts["measured_geometry_centroid"], 45)
        self.assertEqual(counts["canonical_registry_centroid"], 88)
        self.assertEqual({x[0] for x in points}, set(reg))

    def test_measurement_geometry_preferred_but_registry_fallback_kept(self):
        reg = self.registry()
        geo = self.geometry(reg)
        geo["SYNTH_001"]["центроїд_lat"] = 50.25
        points, _, counts = S.точки_полів(reg, geo)
        values = {k: (lat, lon) for k, lat, lon in points}
        self.assertEqual(values["SYNTH_001"][0], 50.25)
        self.assertEqual(values["SYNTH_046"][0], reg["SYNTH_046"]["центроїд_lat"])
        self.assertEqual(counts["measured_geometry_centroid"], 45)
        self.assertEqual(counts["canonical_registry_centroid"], 88)

    def test_orphan_geometry_never_creates_an_extra_field(self):
        reg = self.registry()
        geo = self.geometry(reg)
        geo["SYNTH_OTHER_ORPHAN"] = {"центроїд_lat": 50.02, "центроїд_lon": 28.03}
        points, _, _ = S.точки_полів(reg, geo)
        self.assertEqual(len(points), len(reg))
        self.assertNotIn("SYNTH_OTHER_ORPHAN", [p[0] for p in points])

    def test_outside_region_or_missing_coordinates_are_named_not_invented(self):
        reg = self.registry()
        reg["SYNTH_001"]["центроїд_lat"] = None
        reg["SYNTH_002"]["центроїд_lon"] = float("nan")
        reg["SYNTH_003"]["центроїд_lon"] = 99.0
        geo = {}
        points, missing, counts = S.точки_полів(reg, geo)
        self.assertEqual(len(points), 130)
        self.assertEqual(len(missing), 3)
        self.assertEqual(sorted(x["why"] for x in missing), [
            "FIELD_CENTROID_NOT_FINITE",
            "FIELD_CENTROID_NOT_RECORDED",
            "FIELD_CENTROID_OUTSIDE_PUBLIC_REGION_TILE"])
        self.assertEqual(counts["canonical_registry_centroid"], 130)

    def test_isric_authoritative_factors_not_physical_range_guess(self):
        self.assertEqual(S.ВЛАСТИВОСТІ["phh2o"]["factor"], .1)
        self.assertEqual(S.ВЛАСТИВОСТІ["sand"]["factor"], .1)
        self.assertEqual(S.ВЛАСТИВОСТІ["clay"]["factor"], .1)
        self.assertEqual(
            S.ПОСИЛАННЯ_НА_ОДИНИЦІ,
            "https://docs.isric.org/globaldata/soilgrids/SoilGrids_faqs_01.html")
        self.assertEqual(S.ВЛАСТИВОСТІ["phh2o"]["depth"], "0-5cm")

    def test_isric_uncertainty_is_ratio_not_pm_ph_or_percent(self):
        self.assertEqual(S.нормувати_невизначеність(20), 2.0)
        self.assertEqual(S.нормувати_невизначеність(0), 0.0)
        self.assertIsNone(S.нормувати_невизначеність(None))
        self.assertIsNone(S.нормувати_невизначеність(float("nan")))
        self.assertEqual(S.НЕВИЗНАЧЕНІСТЬ_ФОРМУЛА, "(Q0.95-Q0.05)/Q0.50")

    def test_lab_cross_check_is_not_calibrated_bias_when_depth_unknown(self):
        # The farm source's field lab average has no declared sampling depth,
        # while SoilGrids is one 0–5cm 250m centroid cell. Difference is a
        # diagnostic but must never become a field correction coefficient.
        with tempfile.TemporaryDirectory() as work:
            path = (pathlib.Path(work) / "_АІК_база" / "проміжне" /
                    "soil_field.json")
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps([
                {"field_id": "SYNTH_A", "pH_H2O": 5.5}]), encoding="utf-8")
            result = S.звірити_з_лабораторією(
                work, {"SYNTH_A": {"phh2o": {"value": 6.3}}})
        self.assertEqual(result["state"], "COMPARED")
        self.assertEqual(result["fields_with_both"], 1)
        self.assertAlmostEqual(result["mean_signed_difference_ph"], .8)
        self.assertEqual(result["soilgrids_depth"], "0-5cm")
        self.assertEqual(result["laboratory_depth"],
                         "UNKNOWN_IN_NORMALIZED_INPUT")
        self.assertTrue(result["depth_and_spatial_support_are_not_equivalent"])
        self.assertFalse(result["is_an_unbiased_estimate_of_source_model_error"])
        self.assertTrue(result["must_not_calibrate_field_soil_from_this_difference"])

    def test_region_only_service_url_does_not_include_field_centroids(self):
        url = S._url("sand", "sand_0-5cm_mean")
        self.assertIn("SERVICE=WCS", url)
        self.assertIn("SUBSET=long(", url)
        self.assertIn("SUBSET=lat(", url)
        self.assertNotIn("SYNTH_001", url)
        self.assertNotIn("50.001", url)
        self.assertNotIn("28.001", url)


class SoilModelCentroidProvenance(unittest.TestCase):
    """A registry centroid is not automatically a FIELD centroid.

    On the real farm the registry's own `джерело_координат` splits the 133
    coordinates into three different things: 45 measured contour
    centroids, 37 "mean over the village's contoured fields", and 51
    "OSM Nominatim, village centre" — the latter only 9 unique points for
    51 fields, one of them shared by 19. A village centre must not lend
    its soil to a particular field.

    The raster refused 47 of those by itself, because a village centre
    falls on built-up land where SoilGrids holds no soil — but FOUR values
    still came through, so four fields were taking soil from a village
    centre. Relying on an accidental nodata is not a rule; the point's
    provenance has to decide.
    """

    def реєстр(self, провенанс):
        return {
            "SYNTH_%03d" % i: {
                "field_id": "SYNTH_%03d" % i,
                "центроїд_lat": 50.0 + i * .001,
                "центроїд_lon": 28.0 + i * .001,
                "має_контур": "ні",
                "джерело_координат": провенанс}
            for i in range(1, 4)
        }

    def test_village_centre_centroid_is_refused_by_provenance(self):
        реєстр = self.реєстр("геокод масиву (OSM Nominatim, центр села)")
        точки, пропущені, джерела = S.точки_полів(реєстр, {})
        self.assertEqual(точки, [])
        self.assertEqual(len(пропущені), 3)
        self.assertTrue(all(
            п["why"] == "CENTROID_IS_A_VILLAGE_CENTRE_NOT_A_FIELD_CENTROID"
            for п in пропущені), пропущені)
        for запис in джерела["per_field"].values():
            self.assertTrue(запис["is_a_village_centre_shared_by_many_fields"])
            self.assertFalse(запис["usable_for_field_level_soil_attribution"])

    def test_village_field_mean_centroid_is_kept(self):
        """The weaker-but-defensible geocode stays: it sits in farmland."""
        реєстр = self.реєстр("геокод масиву (середнє по полях села з контуром)")
        точки, пропущені, джерела = S.точки_полів(реєстр, {})
        self.assertEqual(len(точки), 3)
        self.assertEqual(пропущені, [])
        for запис in джерела["per_field"].values():
            self.assertFalse(запис["is_a_village_centre_shared_by_many_fields"])
            self.assertTrue(запис["usable_for_field_level_soil_attribution"])

    def test_refusal_does_not_depend_on_raster_nodata(self):
        """The rule is the provenance, not whether the pixel happened empty."""
        реєстр = self.реєстр("геокод масиву (OSM Nominatim, центр села)")
        точки, _, _ = S.точки_полів(реєстр, {})
        # Точка не доходить до растра взагалі, тому «пощастило чи ні»
        # більше не вирішує нічого.
        self.assertEqual(точки, [])

    def test_measured_contour_centroid_is_never_refused(self):
        """Provenance of a measured contour is not a geocode at all."""
        реєстр = self.реєстр("контур KML")
        геометрія = {ід: {"центроїд_lat": з["центроїд_lat"],
                          "центроїд_lon": з["центроїд_lon"]}
                     for ід, з in реєстр.items()}
        точки, пропущені, джерела = S.точки_полів(реєстр, геометрія)
        self.assertEqual(len(точки), 3)
        self.assertEqual(пропущені, [])
        self.assertEqual(джерела["measured_geometry_centroid"], 3)


class PrivateFarmSoilCarrier(unittest.TestCase):
    """The same public SoilGrids tile MUST NOT mix private farms.

    Synthetic farm names/coordinates only. Production source IDs never
    enter tracked tests; this verifies exact farm and raw-registry version.
    """

    @staticmethod
    def load_runner():
        path = ROOT / "перевірки" / "напрями_екрана_03.py"
        spec = importlib.util.spec_from_file_location("s03_soil_private_gate", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    @staticmethod
    def write_registry(root):
        path = (pathlib.Path(root) / "_АІК_база" / "проміжне" /
                "fields_all.json")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps([
            {"field_id": "TEST_SHARED_ID", "площа_га": 15},
            {"field_id": "TEST_OTHER_ID", "площа_га": 22}],
            ensure_ascii=False), encoding="utf-8")
        import hashlib
        return hashlib.sha256(path.read_bytes()).hexdigest()

    @staticmethod
    def write_layer(root, farm, declared_farm, digest, *, legacy=False,
                    add_orphan=False):
        path = pathlib.Path(root) / (
            "_АІК_звіт/ґрунт" if legacy else farm + "/_АІК_звіт/ґрунт"
        ) / "ґрунт_модельований.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        rows = {"TEST_SHARED_ID": {"phh2o": {
            "value": 5.4, "unit": "pH (H2O)"}}}
        if add_orphan:
            rows["TEST_OUTSIDE_REGISTRY"] = {"phh2o": {"value": 7.9}}
        path.write_text(json.dumps({
            "provenance": {"farm_id": declared_farm,
                           "field_registry_sha256": digest,
                           "source_product": "SoilGrids250m v2.0"},
            "fields": rows}), encoding="utf-8")
        return path

    def test_valid_farm_scoped_soil_is_loaded_and_orphan_excluded(self):
        with tempfile.TemporaryDirectory() as td:
            dig = self.write_registry(td)
            self.write_layer(td, "TEST_FARM_A", "TEST_FARM_A", dig,
                             add_orphan=True)
            get = self.load_runner().прочитати_ґрунт_лише_свого_господарства
            values, check = get(td, "TEST_FARM_A")
            self.assertEqual(check["state"], "SOIL_CARRIER_EXACT_PROVENANCE_VERIFIED")
            self.assertEqual(check["modelled_field_records"], 1)
            self.assertEqual(check["unregistered_records_excluded"], 1)
            self.assertEqual(values["TEST_SHARED_ID"]["phh2o"]["value"], 5.4)
            self.assertNotIn("TEST_OUTSIDE_REGISTRY", values)

    def test_another_farm_cannot_inherit_the_same_field_code(self):
        with tempfile.TemporaryDirectory() as td:
            dig = self.write_registry(td)
            self.write_layer(td, "TEST_FARM_B", "TEST_FARM_A", dig)
            values, gate = self.load_runner().прочитати_ґрунт_лише_свого_господарства(
                td, "TEST_FARM_B")
            self.assertEqual(values, {})
            self.assertEqual(gate["state"], "SOIL_CARRIER_REJECTED_UNVERIFIED_PROVENANCE")
            self.assertIn("SOIL_CARRIER_DIFFERENT_OR_UNDECLARED_FARM",
                          gate["rejected_reason_codes"])

    def test_changed_registry_disables_stale_soil_pixel(self):
        with tempfile.TemporaryDirectory() as td:
            self.write_registry(td)
            self.write_layer(td, "TEST_FARM_A", "TEST_FARM_A", "0" * 64)
            values, gate = self.load_runner().прочитати_ґрунт_лише_свого_господарства(
                td, "TEST_FARM_A")
            self.assertEqual(values, {})
            self.assertIn("SOIL_CARRIER_DIFFERENT_OR_UNDECLARED_REGISTRY",
                          gate["rejected_reason_codes"])

    def test_legacy_shared_root_requires_explicit_farm_and_registry_proof(self):
        with tempfile.TemporaryDirectory() as td:
            dig = self.write_registry(td)
            self.write_layer(td, "TEST_FARM_A", "TEST_FARM_A", dig,
                             legacy=True)
            get = self.load_runner().прочитати_ґрунт_лише_свого_господарства
            own, verified = get(td, "TEST_FARM_A")
            self.assertEqual(verified["origin"], "LEGACY_SHARED")
            self.assertEqual(len(own), 1)
            stranger, refused = get(td, "TEST_FARM_B")
            self.assertEqual(stranger, {})
            self.assertIn("SOIL_CARRIER_DIFFERENT_OR_UNDECLARED_FARM",
                          refused["rejected_reason_codes"])

    def test_invalid_farm_path_cannot_read_arbitrary_private_soil(self):
        with tempfile.TemporaryDirectory() as td:
            self.write_registry(td)
            get = self.load_runner().прочитати_ґрунт_лише_свого_господарства
            for bad in ("", "../TEST_FARM_A", "TEST\\FARM", "_internal"):
                with self.subTest(farm=bad):
                    values, gate = get(td, bad)
                    self.assertEqual(values, {})
                    self.assertEqual(gate["state"], "SOIL_CARRIER_INVALID_FARM")


if __name__ == "__main__":
    unittest.main(verbosity=2)
