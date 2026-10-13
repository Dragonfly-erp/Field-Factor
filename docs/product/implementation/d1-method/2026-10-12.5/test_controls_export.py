"""Behavior checks for the new unit boundary and private export adapter."""
import contextlib
import datetime as dt
import io
import json
import math
import pathlib
import tempfile
import unittest
from unittest import mock
from compare_controls import calculate, germinable_band_as_physical, reference
from extract_weather import select_archive, TEMPERATURE, RAIN, git_blob, pinned_read, main


class Checks(unittest.TestCase):
    def setUp(self):
        self.layer = {'точки': {
            'synthetic-A': {'дати': ['2022-01-01','2022-01-02'],
                            'ряди': {TEMPERATURE: [1,2], RAIN: [3,4]}},
            'synthetic-B': {'дати': ['2022-01-01','2022-01-02'],
                            'ряди': {TEMPERATURE: [10,20], RAIN: [30,40]}}
        }}
        self.registry = [{'метеоточка_id': 'synthetic-B'}]

    def test_exact_station_not_average(self):
        archive = select_archive(self.layer, self.registry, 1)
        self.assertEqual(archive['daily']['precipitation_sum'], [30,40])
        self.assertNotIn('synthetic-B', json.dumps(archive))

    def test_missing_assigned_station_no_other_station_fallback(self):
        with self.assertRaisesRegex(ValueError, 'POINT_MISSING'):
            select_archive(self.layer, [{'метеоточка_id': 'absent'}], 1)

    def test_short_column_rejected_before_zip(self):
        self.layer['точки']['synthetic-B']['ряди'][RAIN].pop()
        with self.assertRaisesRegex(ValueError, 'LENGTH'):
            select_archive(self.layer, self.registry, 1)

    def test_nonfinite_temperature_rejected(self):
        for bad in (math.nan, math.inf, None, True):
            self.layer['точки']['synthetic-B']['ряди'][TEMPERATURE][0] = bad
            with self.assertRaisesRegex(ValueError, 'NONFINITE'):
                select_archive(self.layer, self.registry, 1)

    def test_negative_rain_rejected(self):
        self.layer['точки']['synthetic-B']['ряди'][RAIN][0] = -1
        with self.assertRaisesRegex(ValueError, 'NEGATIVE'):
            select_archive(self.layer, self.registry, 1)

    def test_gap_duplicate_and_reversed_dates_rejected(self):
        for dates in (['2022-01-01','2022-01-03'], ['2022-01-01']*2,
                      ['2022-01-02','2022-01-01']):
            self.layer['точки']['synthetic-B']['дати'] = dates
            with self.assertRaisesRegex(ValueError, 'CONTIGUOUS'):
                select_archive(self.layer, self.registry, 1)

    def test_germination_basis_roundtrip(self):
        lo,hi = germinable_band_as_physical(450000,500000,0.9)
        self.assertEqual(lo, 500000)
        self.assertAlmostEqual(hi*0.9, 500000)
        self.assertGreater(557000*0.9, 500000)
        self.assertTrue(450000 < 557000*0.85 < 500000)

    def test_impossible_germination_rejected(self):
        for bad in (0, -0.1, 1.1, math.nan):
            with self.assertRaises(ValueError):
                germinable_band_as_physical(450000,500000,bad)

    def test_git_blob_known_vector(self):
        self.assertEqual(git_blob(b''), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391')

    def test_wrong_source_bytes_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder)/'fixture.json'
            path.write_bytes(b'[]')
            pinned_read(path, git_blob(b'[]'))
            path.write_bytes(b'[1]')
            with self.assertRaisesRegex(ValueError, 'PINNED_SOURCE_BYTES_MISMATCH'):
                pinned_read(path, git_blob(b'[]'))

    def test_export_main_has_grid_provenance_without_proxy_or_identifiers(self):
        # Synthetic daily climate tests main metadata, not real private execution.
        start,end = dt.date(1991,1,1),dt.date(2022,8,1)
        dates = [(start+dt.timedelta(days=i)).isoformat() for i in range((end-start).days+1)]
        point = {'дати': dates, 'ряди': {TEMPERATURE: [10]*len(dates), RAIN: [1]*len(dates)}}
        layer = {'точки': {'synthetic-secret-station': point}}
        registry = [{'метеоточка_id': 'synthetic-secret-station'}]*58
        output = io.StringIO()
        with mock.patch('sys.argv', ['extract_weather.py','--weather-long','synthetic-weather',
                                     '--field-registry','synthetic-registry']), \
             mock.patch('extract_weather.pinned_read', side_effect=[(layer,'test-weather-hash'),
                                                                    (registry,'test-registry-hash')]), \
             contextlib.redirect_stdout(output):
            main()
        result = json.loads(output.getvalue())
        self.assertEqual(result['origin'], 'FIELD_ASSIGNED_REANALYSIS_GRID_NOT_FIELD_OBSERVATION')
        self.assertNotIn('proxy_separation_km', result)
        self.assertNotIn('synthetic-secret-station', output.getvalue())
        self.assertNotIn('архітектор', output.getvalue())
        self.assertEqual(result['source_repo'], 'Field-Factor-Data')
        self.assertEqual(sum(1+len(v['climate_1991_2020']) for v in result['offset_variants'].values()), 93)

    def test_report_preserves_conditional_controls_and_both_signs(self):
        result = calculate()
        self.assertIsNone(result['chosen_universal_reference'])
        self.assertTrue(result['all_nonidentical_pairs_source_envelope_crosses_zero'])
        rates = [r for p in result['physical_policies'] for r in p['results']]
        self.assertTrue(any(r['past_A_minus_B_t_ha'] < 0 for r in rates))
        self.assertTrue(any(r['past_A_minus_B_t_ha'] > 0 for r in rates))
        self.assertTrue(all(not r['automatic_violation'] for r in rates))
        old650 = next(r for r in rates if r['alternative_physical_seeds_ha']==650000)
        self.assertAlmostEqual(old650['past_A_minus_B_t_ha'], 0.027682768681062526, places=12)


if __name__ == '__main__':
    unittest.main(verbosity=2)
