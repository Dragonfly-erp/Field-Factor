"""Product evaluator against the owner's independent synthetic guard fixtures."""
import csv
import json
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from app.core.напрями.розрахунок_сівби import Evaluator
from app.core.напрями import профіль_сівби as profiles

FIXTURES = Path(__file__).parent / 'fixtures' / 'd2_r2_3'


class ApprovedD2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = Evaluator()
        cls.weather = {}
        with (FIXTURES / 'weather.csv').open(encoding='utf-8-sig', newline='') as f:
            for row in csv.DictReader(f):
                cls.weather.setdefault(row['scenario_id'], []).append({
                    'date': row['date'],
                    'tmean': float(row['tmean_C']) if row['tmean_C'] else None,
                    'soil_measured': float(row['soil_measured_C']) if row['soil_measured_C'] else None})

    def test_all_27_independent_guard_expectations(self):
        cases = json.loads((FIXTURES / 'guard_expected.json').read_text(encoding='utf-8'))['cases']
        self.assertEqual(len(cases), 27)
        for c in cases:
            with self.subTest(case=c['case_id']):
                rows = self.weather[c['scenario_id']]
                spring = c['scenario_id'].startswith('S')
                if c['reading_mode'] == 'DECISION_AS_OF':
                    d = date.fromisoformat(c['as_of_date'])
                    result = (self.engine.spring_asof(rows, c['crop'], d) if spring
                              else self.engine.autumn_asof(rows, d))
                elif c['reading_mode'] == 'AUTUMN_STOP_ONLY':
                    result = self.engine.historical_autumn_stop(rows, c['crop'])
                else:
                    result = (self.engine.historical_spring_window(rows, c['crop']) if spring
                              else self.engine.historical_winter_window(rows, c['crop']))
                self.assertEqual(result['state'], c['expected_state'])
                if c['expected_field']:
                    self.assertEqual(str(result.get(c['expected_field'])), c['expected_value'])

    def test_future_weather_cannot_change_past_decision(self):
        for mode, ids, d in [
            ('spring', ('S03_SPRING_COLD_RETURN', 'S05_SPRING_SAME_PREFIX_WARM_FUTURE'), '2020-05-01'),
            ('autumn', ('W01_AUTUMN_TEMP_COLD_THEN_WARM', 'W05_AUTUMN_SAME_PREFIX_COLD_FUTURE'), '2020-09-22')]:
            def assess(key):
                rows = self.weather[key]
                return (self.engine.spring_asof(rows, 'MAIZE', date.fromisoformat(d))
                        if mode == 'spring' else self.engine.autumn_asof(rows, date.fromisoformat(d)))
            self.assertEqual(assess(ids[0]), assess(ids[1]))

    def test_all_64_signed_response_nodes(self):
        bundle = profiles.погоджені_числа()
        self.assertEqual(len(bundle['rules']['response_nodes']), 64)
        for crop in self.engine.P.values():
            for side in ('early', 'late'):
                for distance, expected in zip((0, 7, 14, 21), [0] + crop[side]):
                    self.assertAlmostEqual(self.engine.L(crop['id'], side, distance), expected)
                    self.assertAlmostEqual(self.engine.L(crop['id'], side, distance, 'high'), 2 * expected)
        # DEC-051 explicitly approves the held boundary; the original nodes above remain unchanged.
        self.assertEqual(self.engine.L('MAIZE', 'late', 22), self.engine.L('MAIZE', 'late', 21))
        self.engine.boundary_penalty_enabled = False
        with self.assertRaisesRegex(ValueError, 'OUT_OF_EXPERT_DOMAIN'):
            self.engine.L('MAIZE', 'late', 22)

    def test_ratio_uses_reference_not_simple_percent_of_actual(self):
        self.assertAlmostEqual(self.engine.S_relative(6, .94, 1), -.3829787234042553)
        self.assertAlmostEqual(self.engine.S_relative(6, .98, 1), -.1224489795918367)
        with self.assertRaisesRegex(ValueError, 'ZERO_OR_INVALID'):
            self.engine.S_relative(0, .94, 1)

    def test_all_half_day_response_interpolations_and_whole_profile_sensitivity(self):
        for crop,p in self.engine.P.items():
            for side in ('early','late'):
                nodes=[0]+p[side]
                for halfday in range(43):
                    distance=halfday/2
                    with self.subTest(crop=crop,side=side,distance=distance):
                        i=min(int(distance//7),2);fraction=(distance-7*i)/7
                        expected=nodes[i]*(1-fraction)+nodes[i+1]*fraction
                        self.assertAlmostEqual(self.engine.L(crop,side,distance),expected)
                        self.assertEqual(self.engine.L(crop,side,distance,'low'),0)
                        self.assertAlmostEqual(self.engine.L(crop,side,distance,'high'),2*expected)

    def test_qualified_soil_temperature_has_no_proxy_correction(self):
        for soil in ('LIGHT', 'MEDIUM', 'HEAVY', 'UNKNOWN'):
            self.assertEqual(self.engine.soil_T({'tmean': 10, 'soil_measured': 11}, soil), 11)
        self.assertEqual(self.engine.soil_T({'tmin': 8, 'tmax': 12}, 'LIGHT'), 9)
        self.assertEqual(self.engine.soil_T({'tmin': 8, 'tmax': 12}, 'HEAVY'), 7)

    def test_all_eight_crops_and_pathways_admitted_by_exact_version(self):
        for crop in profiles.CROP_IDS:
            for pathway in ('J', 'S', 'F'):
                self.assertTrue(profiles.дозвіл(crop, pathway)['allowed'])
                self.assertFalse(profiles.дозвіл(crop, pathway, {'profile_id': 'wrong', 'version': 'wrong'})['allowed'])

    def test_changed_numeric_bytes_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'changed.json'
            f.write_bytes(Path(profiles.R2_FILE).read_bytes() + b' ')
            with patch.object(profiles, 'R2_FILE', str(f)):
                self.assertEqual(profiles.дозвіл('Соя', 'S')['state'], 'BLOCKED_VERSION_MISMATCH')
                with self.assertRaisesRegex(ValueError, 'BLOCKED_VERSION_MISMATCH'):
                    Evaluator()


if __name__ == '__main__':
    unittest.main()
