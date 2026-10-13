"""Independent arithmetic anchors and failure-mode checks, not agronomic acceptance."""
import copy
import math
import unittest
import reference as r


class ReferenceChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model=r.read('model.json')
        cls.case=r.read('case_inputs.json')
        cls.weather=r.read('weather_features.json')

    def test_exact_source_endpoint_ratio(self):
        # Published Excalibur HM11: Y40=2.86, Y80=3.58.
        b=r.beta(2.86,3.58)
        self.assertAlmostEqual(2.86*math.exp(b*40),3.58,12)

    def test_independent_sign_and_scale_anchor(self):
        # Y(B)/Y(A)=1.10: past A-B=-.30 at Y0=3, future B-A=.20 at base=2.
        m=copy.deepcopy(self.model)
        for c in m['context_groups'].values():
            for g in c['genotypes']:c['genotypes'][g]={'40':3.0,'80':3.3}
        self.assertAlmostEqual(r.contrast(m,400000,800000,3,1,'PAST')['delta_t_ha'],-.3)
        self.assertAlmostEqual(r.contrast(m,400000,800000,2,1,'FUTURE')['delta_t_ha'],.2)

    def test_actual_rate_enters_arithmetic(self):
        vals=[r.contrast(self.model,s,650000,3,.1,'PAST')['delta_t_ha'] for s in [450000,557000,750000]]
        self.assertEqual(len(set(vals)),3)
        self.assertLess(vals[1],0)
        self.assertGreater(vals[2],0)

    def test_context_can_reverse_same_comparison(self):
        dry=r.contrast(self.model,557000,650000,3,.1,'FUTURE')['delta_t_ha']
        wet=r.contrast(self.model,557000,650000,3,1.56,'FUTURE')['delta_t_ha']
        self.assertGreater(dry,0)
        self.assertLess(wet,0)

    def test_identical_decisions_are_a_computed_zero(self):
        z=r.contrast(self.model,557000,557000,3,.1,'PAST')
        self.assertEqual(z['delta_t_ha'],0)
        self.assertEqual(z['source_effect_envelope_t_ha'],[0,0])

    def test_internal_null_or_zero_does_not_suppress_external(self):
        for value in [None,0.0]:
            case=copy.deepcopy(self.case)
            case['internal_past']={'value':value}
            out=r.calculate(self.model,case,self.weather)
            self.assertIsNotNone(out['cells']['PAST_EXTERNAL']['delta_t_ha'])
            self.assertIsNotNone(out['cells']['FUTURE_EXTERNAL']['default_period']['delta_t_ha_median'])

    def test_missing_weather_still_has_named_conditional_external_route(self):
        out=r.contrast(self.model,557000,650000,3,None,'PAST')
        self.assertTrue(out['response_state'].startswith('CONDITIONAL'))
        self.assertIsNotNone(out['delta_t_ha'])
        self.assertLess(out['source_effect_envelope_t_ha'][0],0)
        self.assertGreater(out['source_effect_envelope_t_ha'][1],0)

    def test_future_uses_its_own_decisions(self):
        base=r.calculate(self.model,self.case,self.weather)
        altered=copy.deepcopy(self.case)
        altered['candidate_rate']=altered['future_baseline_rate']
        changed=r.calculate(self.model,altered,self.weather)
        self.assertEqual(base['cells']['PAST_EXTERNAL'],changed['cells']['PAST_EXTERNAL'])
        self.assertEqual(changed['cells']['FUTURE_EXTERNAL']['default_period']['delta_t_ha_median'],0)

    def test_future_not_negated_historical_result(self):
        out=r.calculate(self.model,self.case,self.weather)['cells']
        self.assertNotAlmostEqual(out['FUTURE_EXTERNAL']['default_period']['delta_t_ha_median'],
                                  -out['PAST_EXTERNAL']['delta_t_ha'],6)

    def test_y4_caps_only_historical_diagnostic_candidate(self):
        self.assertEqual(r.couple_y4(-.2,3,3.05)['candidate_loss_t_ha'],3.05-3)
        self.assertEqual(r.couple_y4(.2,3,3.05)['candidate_loss_t_ha'],0)
        self.assertEqual(r.couple_y4(-.2,3,2.9)['candidate_loss_t_ha'],0)
        case=copy.deepcopy(self.case);case['accepted_Y4_t_ha']=3.02
        a=r.calculate(self.model,case,self.weather)
        b=r.calculate(self.model,self.case,self.weather)
        self.assertEqual(a['cells']['FUTURE_EXTERNAL'],b['cells']['FUTURE_EXTERNAL'])

    def test_missing_y4_and_price_preserve_physical_number(self):
        out=r.calculate(self.model,self.case,self.weather)['cells']['PAST_EXTERNAL']
        self.assertIsNotNone(out['delta_t_ha'])
        self.assertIsNone(out['Y4']['candidate_loss_t_ha'])
        self.assertIsNone(out['gross_money'])
        self.assertIsNone(r.gross(.2,None))
        self.assertEqual(r.gross(.2,1000),200)

    def test_wrong_biological_units_rejected(self):
        with self.assertRaisesRegex(ValueError,'BASIS'):
            r.contrast(self.model,557000,650000,3,1,'PAST',basis='GERMINABLE_SEEDS_PER_HA')

    def test_seventy_cm_does_not_reuse_twelve_point_five_curve(self):
        with self.assertRaisesRegex(ValueError,'SPACING'):
            r.contrast(self.model,557000,650000,3,1,'PAST',spacing=70)

    def test_rate_outside_source_segment_rejected(self):
        with self.assertRaisesRegex(ValueError,'RATE_OUTSIDE'):
            r.contrast(self.model,250000,650000,3,1,'PAST')

    def test_weather_outside_anchor_range_is_explicit(self):
        self.assertEqual(r.response(self.model,3)['state'],'BOUNDARY_HOLD')
        with self.assertRaises(ValueError):r.response(self.model,float('nan'))

    def test_climate_years_and_phase_alignment(self):
        default=self.weather['offset_variants']['30']
        rows=default['climate_1991_2020']
        self.assertEqual([x['year'] for x in rows],list(range(1991,2021)))
        self.assertGreater(len(set(x['flowering_start'][5:] for x in rows)),10)
        self.assertTrue(all(x['days_expected']==x['days_present'] for x in rows))
        self.assertAlmostEqual(sum(x['rain_index'] for x in rows)/30,1)
        self.assertEqual(default['historical_2022']['flowering_start'],'2022-04-25')
        self.assertEqual(self.weather['thermal_thresholds_GDD0'],[298.7,665.7])

    def test_thermal_weather_is_not_changed_by_anomalous_harvest(self):
        altered=copy.deepcopy(self.case)
        altered['recorded_harvest_date']='2099-12-31'
        self.assertEqual(r.calculate(self.model,altered,self.weather)['historical_weather'],
                         r.calculate(self.model,self.case,self.weather)['historical_weather'])

    def test_genotype_demo_keeps_identity_unknown(self):
        out=r.calculate(self.model,self.case,self.weather)
        self.assertIsNone(self.case['genotype_identity'])
        self.assertEqual(out['genotype_demo']['common_site_years'],7)
        self.assertIn('DEMO_ONLY',out['genotype_demo']['status'])

    def test_full_year_holdout_not_presented_as_eight_successes(self):
        v=r.source_validation(self.model)
        self.assertEqual(v['site_year_sign_agreement'],'8/8')
        self.assertEqual(v['year_group_sign_agreement'],'5/8')
        self.assertIn('not a validated',v['conclusion'])

    def test_unmodelled_soil_is_not_zero(self):
        out=r.calculate(self.model,self.case,self.weather)['context_sensitivity']
        self.assertIsNone(out['soil_or_disease_magnitude'])
        self.assertEqual(out['soil_or_disease_state'],'NOT_QUANTIFIED_NOT_ZERO')


if __name__=='__main__':
    unittest.main(verbosity=2)
