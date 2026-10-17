"""R2 local design acceptance: selection cannot use outcomes or duplicate fields."""
import copy
import unittest
from datetime import date
from app.core.напрями.розрахунок_сівби import Evaluator
from app.core.напрями import локальна_сівба as local
from app.core.напрями import зведення_сівби as assembly
from app.core.напрями import проєкція_сівби as projection


class LocalNumericTests(unittest.TestCase):
    def setUp(self):
        self.e = Evaluator()
        self.control = {'field_id': 'synthetic-target', 'crop': 'Соя', 'season': 2026,
            'weather_point': 'synthetic-point', 'predecessor': 'Пшениця озима',
            'unit': 'тис. насінин/га', 'rate': 500., 'genotype': 'synthetic-variety',
            'N': 40., 'S': 10., 'P': 20., 'K': 20., 'tillage': ('Дискування',),
            'irrigation': False, 'soil': {'USDA_texture': 'loam', 'пісок': 40.,
                'глина': 20., 'ph_method': 'KCl', 'ph_depth': '0-20', 'pH_KCl': 6.}}

    def test_known_difference_and_missing_fact_are_distinct(self):
        peer = dict(self.control, predecessor='Кукурудза на зерно')
        with self.assertRaisesRegex(ValueError, 'LOCAL_CONTEXT_MISMATCH'):
            local.compatible(self.control, peer, self.e.K)
        peer['predecessor'] = None
        with self.assertRaisesRegex(ValueError, 'LOCAL_REQUIRED_CONTEXT_UNKNOWN'):
            local.compatible(self.control, peer, self.e.K)

    def test_one_critical_unknown_is_declared_two_are_rejected(self):
        peer = dict(self.control, genotype=None)
        self.assertEqual(local.compatible(self.control, peer, self.e.K), {'GENOTYPE'})
        peer['N'] = None
        with self.assertRaisesRegex(ValueError, 'LOCAL_CRITICAL_UNKNOWNS'):
            local.compatible(self.control, peer, self.e.K)

    def test_local_tolerances_include_boundary_not_outside(self):
        peer = dict(self.control, rate=550., N=60.)
        self.assertEqual(local.compatible(self.control, peer, self.e.K), set())
        peer['rate'] = 550.001
        with self.assertRaisesRegex(ValueError, 'LOCAL_CONTEXT_MISMATCH'):
            local.compatible(self.control, peer, self.e.K)

    def test_matching_farm_and_year_does_not_override_weather_mismatch(self):
        with self.assertRaisesRegex(ValueError, 'LOCAL_CONTEXT_MISMATCH'):
            local.compatible(self.control, dict(self.control, weather_point='another'), self.e.K)

    def peers(self):
        return [{'field_id': str(i), 'date': d, 'critical_unknowns': set()} for i,d in enumerate(
            ('2026-05-18','2026-05-19','2026-05-08','2026-05-09','2026-05-02','2026-05-03'))]

    def test_reference_selection_ignores_yields_and_keeps_same_day_peers(self):
        bounds = [self.e.coord(date.fromisoformat('2026-'+d)) for d in ('05-01','05-03','05-08','05-10')]
        peers = self.peers()
        before = local.select_groups(self.e, 'SOY', '2026-05-18', bounds, peers)
        for i,p in enumerate(peers):
            p['yield_t_ha'] = 1000-i*200
        after = local.select_groups(self.e, 'SOY', '2026-05-18', bounds, peers)
        self.assertEqual([p['field_id'] for p in before['B']], [p['field_id'] for p in after['B']])
        self.assertIn('0', [p['field_id'] for p in after['A']])
        self.assertTrue(after['selected_without_outcomes'])

    def test_duplicate_field_is_not_independent_sample(self):
        a = [{'field_id':'a','yield_t_ha':5}, {'field_id':'a','yield_t_ha':5}]
        b = [{'field_id':'b','yield_t_ha':6}, {'field_id':'c','yield_t_ha':6}]
        with self.assertRaisesRegex(ValueError, 'NONINDEPENDENT_PEERS'):
            self.e.local_ratio_result(5,a,b)

    def test_local_ratio_negative_and_positive_and_explicit_uncertainty(self):
        a = [{'field_id':str(i),'yield_t_ha':5} for i in range(2)]
        b = [{'field_id':str(i),'yield_t_ha':6} for i in range(2,4)]
        r = self.e.local_ratio_result(5,a,b)
        self.assertAlmostEqual(r['S'], -1)
        self.assertLess(r['S_min'], r['S'])
        self.assertGreater(r['S_max'], r['S'])
        rp = self.e.local_ratio_result(5,b,a)
        self.assertGreater(rp['S'], 0)
        wide = self.e.local_ratio_result(5,a,b,1)
        self.assertLess(wide['S_min'], r['S_min'])
        self.assertEqual(wide['S'], r['S'])

    def test_zero_target_does_not_become_zero_money(self):
        a = [{'field_id':str(i),'yield_t_ha':5} for i in range(2)]
        b = [{'field_id':str(i),'yield_t_ha':6} for i in range(2,4)]
        with self.assertRaisesRegex(ValueError, 'ZERO_OR_INVALID'):
            self.e.local_ratio_result(0,a,b)

    def test_absent_price_preserves_physics_and_no_fake_area_sum(self):
        cell = assembly._valued_cell('Соя', 'S', (-.2,-.4,0.), {}, 'MATCHED_LOCAL_DATE_GROUPS')
        self.assertEqual(cell['value_t_ha'], -.2)
        self.assertIsNone(cell['value_uah_per_ha'])
        self.assertIsNone(cell['value_uah_for_event'])
        self.assertEqual(cell['units'], 'T_HA')
        self.assertEqual(cell['area_state'], 'NO_CURRENT_EVENT_AREA')
        projected = projection.проєкція({'cells': {'S_local': cell}})
        self.assertTrue(projection.перевірити_приватність(projected)['passed'])
        self.assertNotIn('не встановлено', projected['cells']['S_local']['baseline_in_words'])

    def test_peer_calendar_baseline_requires_context_match(self):
        history = [{'crop':'SOY','completed':True,'sowing_year':y,'sowing_date':str(y)+'-05-01',
            'available_at':str(y)+'-10-01','field_id':str(i),'context_compatible':False}
            for y in (2023,2024) for i in range(5)]
        _, origin = self.e.baseline_date('SOY',2026,history,[110,120,130,140])
        self.assertEqual(origin,'CLIMATE_MIDPOINT_SCENARIO')
        for r in history:
            r['context_compatible'] = True
        _, origin = self.e.baseline_date('SOY',2026,history,[110,120,130,140])
        self.assertEqual(origin,'PEER_MEDIAN')


if __name__ == '__main__':
    unittest.main()
