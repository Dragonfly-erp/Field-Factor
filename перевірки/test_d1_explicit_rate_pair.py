"""DEC-043 independent arithmetic, refusal, context and HTTP-adapter controls."""
from copy import deepcopy
from datetime import date, timedelta
import unittest
from unittest.mock import patch

from app.core.напрями import норма_пара as P, норма_контекст as C, норма_відгук as R
from app.core.напрями import погода_матриці as W, погода_фази as PW, api as API
from app.core.напрями import генотип as G, генотип_поле as GF


def fixture():
    axes = {'field_group': 'Добрий', 'weather_or_emergence_context': 'Сухий',
            'rainfed': True, 'row_spacing_cm': 70}
    matrix = {'matrix_crop': 'Кукурудза', 'past_axes': axes,
              'future_axes': dict(axes, weather_or_emergence_context='Типовий'),
              'future_yield_baseline': {'state': 'OWNER_APPROVED_CONDITIONAL_MEDIAN',
                                        'yield_t_ha': 4, 'source_seasons': [2023]}}
    return {'matrix_context': matrix, 'count_input': {'values': [77000]*3, 'modelled': False}}


REQUEST = {'baseline_kind': 'RECORDED', 'rate_b': 75000,
           'comparator_rationale': 'Declared synthetic arithmetic control, before evaluation'}


class ExplicitRatePair(unittest.TestCase):
    def test_independent_control_numbers_and_paired_profiles(self):
        for rule, expected in [('D1-M-D-GOOD', .05320435308003457),
                               ('D1-M-T-GOOD', .0194608620423824)]:
            r = P.contrast(rule, 77000, 75000, 6)
            self.assertAlmostEqual(r['delta_y_t_ha'], expected, places=10)
            self.assertEqual([x['profile'] for x in r['profiles']], ['min','central','max'])
            self.assertEqual(r['profiles'][0]['delta_y_t_ha'], 0)
            self.assertTrue(r['has_zero_scenario'])
            self.assertGreater(r['delta_y_t_ha'], 0)  # zero bound is not a zero result

    def test_band_tolerance_and_outside_support_are_absence_not_zero(self):
        for value, state in [(62000,'NO_MISMATCH_DETECTED'), (65000,'NO_MISMATCH_DETECTED'),
                             (66300,'NEAR_BOUNDARY_NO_NUMERIC'), (58800,'NEAR_BOUNDARY_NO_NUMERIC'),
                             (78001,'OUTSIDE_APPROVED_RESPONSE_DOMAIN')]:
            for a,b,endpoint in [(value,75000,'A'),(77000,value,'B')]:
                r=P.contrast('D1-M-D-GOOD',a,b,6)
                self.assertIsNone(r['delta_y_t_ha'])
                self.assertIn({'endpoint':endpoint,'state':state,'why':P.WORDS[state]},r['missing'])
                self.assertEqual(r['profiles'], [])
        self.assertEqual(P.contrast('D1-M-D-GOOD',62000,63000,6)['state'],'NO_NUMERIC_PAIR')

    def test_negative_true_zero_and_invalid_numbers(self):
        self.assertLess(P.contrast('D1-M-D-GOOD',75000,77000,6)['delta_y_t_ha'],0)
        self.assertEqual(P.contrast('D1-M-D-GOOD',77000,77000,6)['delta_y_t_ha'],0)
        self.assertEqual(P.contrast('D1-M-D-GOOD',77000,75000,0)['delta_y_t_ha'],0)
        for bad in (None,True,-1,float('nan'),float('inf')):
            self.assertIsNone(P.contrast('D1-M-D-GOOD',77000,75000,bad)['delta_y_t_ha'])
            self.assertIsNone(P.contrast('D1-M-D-GOOD',bad,75000,6)['delta_y_t_ha'])

    def test_crossing_profiles_keep_disagreement_and_order(self):
        def response(rule,rate,**kwargs):
            return {'state':'OWNER_LOW_RESPONSE_ESTIMATED', 'loss_percent':
                    {'min':1,'central':2,'max':5} if rate==1 else {'min':0,'central':3,'max':4}}
        with patch.object(R,'профіль_v2',side_effect=response):
            r=P.contrast('synthetic',1,2,6)
        self.assertTrue(r['signs_disagree'])
        self.assertLess(r['delta_y_t_ha'],0)
        self.assertGreater(r['profiles'][0]['delta_y_t_ha'],0)
        self.assertGreater(r['profiles'][2]['delta_y_t_ha'],0)

    def test_two_horizons_and_input_immutability(self):
        e=fixture();before=deepcopy(e);r=P.build(e,6,REQUEST)
        self.assertEqual(e,before)
        self.assertEqual(r['comparison']['rate_a'],77000)
        self.assertAlmostEqual(r['past']['delta_y_t_ha'],.05320435308003457)
        self.assertAlmostEqual(r['future']['delta_y_t_ha'],.0194608620423824*4/6)
        self.assertEqual(P.build(e,99,REQUEST)['future'],r['future'])
        e['matrix_context']['future_yield_baseline']['yield_t_ha']=8
        x=P.build(e,6,REQUEST)
        self.assertEqual(x['past'],r['past'])
        self.assertAlmostEqual(x['future']['delta_y_t_ha'],2*r['future']['delta_y_t_ha'])
        e['matrix_context']['future_yield_baseline']={}
        self.assertIsNone(P.build(e,6,REQUEST)['future']['delta_y_t_ha'])

    def test_declared_comparator_and_no_hidden_selection(self):
        e=fixture()
        self.assertEqual(P.build(e,6)['state'],'COMPARATOR_REQUIRED')
        self.assertEqual(P.build(e,6,dict(REQUEST,comparator_rationale=' '))['state'],'INVALID_COMPARISON_REQUEST')
        e['count_input']['values']=[70000,77000,80000]
        self.assertEqual(P.build(e,6,REQUEST)['state'],'INVALID_COMPARISON_REQUEST')
        r=P.build(e,6,dict(REQUEST,baseline_kind='EXPLICIT_SCENARIO',rate_a=77000))
        self.assertEqual(r['state'],'PAIR_EVALUATED')
        self.assertFalse(r['comparator_selected_by_system'])

    def test_fixed_pair_weather_sensitivity_and_unavailable_domain(self):
        r=P.build(fixture(),6,REQUEST)
        typical=next(s for s in r['past']['weather_scenarios'] if s['axes']['weather_or_emergence_context']=='Типовий')
        self.assertAlmostEqual(typical['sensitivity']['rows'][1]['D_k'], .0194608620423824-.05320435308003457)
        self.assertEqual(typical['sensitivity']['median_abs_D_k'],abs(typical['sensitivity']['rows'][1]['D_k']))
        wet=next(s for s in r['past']['weather_scenarios'] if s['axes']['weather_or_emergence_context']=='Вологий')
        self.assertIsNone(wet['delta_y_t_ha'])
        self.assertEqual(wet['sensitivity']['state'],'NOT_EVALUATED')
        self.assertIsNone(wet['sensitivity']['median_abs_D_k'])

    def test_same_total_rain_different_timing_changes_rule_and_response_not_future(self):
        # Synthetic complete 30-year phase history; same seasonal total in the
        # assessed year, but different placement relative to the critical phase.
        dates=[];rain=[]
        for y in range(1995,2026):
            for month,day,value in [(6,1,0),(7,1,10),(7,2,10)]:
                dates.append(date(y,month,day).isoformat());rain.append(value)
        row={'дати':dates,'ряди':{PW.ОПАДИ:rain}}
        window={'from':(7,1),'to':(7,2),'length_days':2,'crop':PW.КУКУРУДЗА}
        normal=W.rainfall(row,window,2025)
        future=W.rainfall(row,window,2025,future=True)
        changed=deepcopy(row);changed['ряди'][PW.ОПАДИ][-3:]=[20,0,0]
        dry=W.rainfall(changed,window,2025)
        self.assertEqual(sum(row['ряди'][PW.ОПАДИ][-3:]),sum(changed['ряди'][PW.ОПАДИ][-3:]))
        self.assertEqual(normal['class'],'Типовий');self.assertEqual(dry['class'],'Сухий')
        self.assertEqual(future,W.rainfall(changed,window,2025,future=True))
        e=fixture();e['matrix_context']['past_axes']['weather_or_emergence_context']=normal['class']
        a=P.build(e,6,REQUEST)
        e['matrix_context']['past_axes']['weather_or_emergence_context']=dry['class']
        b=P.build(e,6,REQUEST)
        self.assertNotEqual(a['past']['rule_id'],b['past']['rule_id'])
        self.assertNotEqual(a['past']['delta_y_t_ha'],b['past']['delta_y_t_ha'])
        self.assertEqual(a['future'],b['future'])

    def test_roles_follow_actual_matrix_axes_not_available_context(self):
        e=fixture();e['matrix_context']['matrix_crop']='Ріпак озимий'
        for h in ('past','future'):
            e['matrix_context'][h+'_axes'].update(genotype_subtype='F1',sowing_stage='Оптимальний',row_spacing_cm=35)
        r=P.build(e,6,REQUEST)
        self.assertEqual(r['past']['soil_role'],'FIELD_GROUP_NOT_USED_BY_THIS_RATE_MATRIX')
        self.assertEqual(r['past']['factor_roles']['weather_or_emergence_context'],'NOT_A_SELECTION_AXIS')
        self.assertEqual(r['past']['factor_roles']['genotype_subtype'],'SELECTS_PROFILE')
        self.assertEqual(P.build(fixture(),6,REQUEST)['past']['factor_roles']['genotype_subtype'],'DESCRIPTIVE_CROP_TYPE_NOT_GENOTYPE_RESPONSE')

    def test_coherent_soil_score_changes_applicability_without_new_coefficients(self):
        e=fixture()
        for cec,expected in [(30,'Добрий'),(10,'Середній')]:
            e['matrix_context']['past_axes']['field_group']=C.field_group(cec,0,'ВН','Кукурудза')['group']
            self.assertEqual(e['matrix_context']['past_axes']['field_group'],expected)
            r=P.build(e,6,REQUEST)
            if cec==30:
                self.assertIsNotNone(r['past']['delta_y_t_ha']);first=r
            else:
                self.assertIsNone(r['past']['delta_y_t_ha'])
                self.assertNotEqual(r['past']['rule_id'],first['past']['rule_id'])


class GenotypeField(unittest.TestCase):
    def test_new_passports_exact_crop_and_no_fuzzy_match(self):
        for name in ('PT302','Паркурс','Конрад КЛ','Шерпа'):
            p=G.характеристики(G.розібрати(name),'Ріпак озимий')
            self.assertTrue(p['primary_source_read']);self.assertEqual(p['genotype_kind'],'HYBRID')
            self.assertEqual(G.характеристики(G.розібрати(name),'Соя')['state'],'PASSPORT_CROP_MISMATCH')
        self.assertIsNone(G.характеристики(G.розібрати('PT303'),'Ріпак озимий')['genotype_kind'])
        self.assertEqual(G.розібрати('Архітект/Шерпа')['state'],G.БАГАТО)

    def test_all_eight_crops_both_horizons_distinguish_model_from_fact(self):
        for crop in ('Кукурудза','Ріпак озимий','Жито озиме','Пшениця озима','Соя','Горох','Гречка','Соняшник'):
            r=GF.build(crop,{}, {},{})
            for h in ('past','future'):
                self.assertFalse(r[h]['joint_genotype_density_model_available'])
                self.assertIsNone(r[h]['signed_t_ha'])
                self.assertIn('NO_GENOTYPE_RECORDED',r[h]['fact_gaps'])
                self.assertTrue(r[h]['model_gap'])
                self.assertEqual(r[h]['horizon'],h)

    def test_type_changes_allowed_rules_not_independent_yield(self):
        axes={'genotype_subtype':'F1','field_group':'Добрий','sowing_stage':'Оптимальний','row_spacing_cm':35}
        matrix={'past_axes':axes,'future_axes':deepcopy(axes),'genotype_type_constraint':{'kind':'HYBRID'}}
        context={'owner_matrix_v2':matrix,'genotype_identity':G.розібрати('PT302')}
        before=deepcopy(context);r=GF.build('Ріпак озимий',context,{},{});self.assertEqual(context,before)
        for h in ('past','future'):
            trace=r[h]['type_rule_trace']
            self.assertEqual(trace['before_variant_count'],2)
            self.assertIsNotNone(trace['after_rule_id'])
            self.assertIn(None,trace['before_rule_ids'])
            self.assertEqual(trace['effect_owner'],'SEEDING_DENSITY')


class ApiPair(unittest.TestCase):
    def payload(self):
        e=fixture()
        return {'є':True,'поле':'SYNTHETIC_FIELD','знімок':'SYNTHETIC_SNAPSHOT','екран_03':{'seasons':[
            {'season':2025,'crop':'Кукурудза на зерно','directions':[{'direction_key':'hybrid','component_assessments':{
                'rate_expert_response':e,'rate_comparison':P.build(e,6)}}]}]}}

    def request(self):
        return {'господарство':'SYNTHETIC_FARM','поле':'SYNTHETIC_FIELD','сезон':2025,
                'культура':'Кукурудза на зерно','comparison':dict(REQUEST)}

    def test_adapter_exactly_matches_producer_no_client_context_or_mutation(self):
        payload=self.payload();before=deepcopy(payload)
        with patch.object(API,'поле',return_value=payload) as get:
            r=API.порівняння_норми('synthetic-root',self.request())
            get.assert_called_once_with('synthetic-root','SYNTHETIC_FIELD','SYNTHETIC_FARM')
        self.assertEqual(r['comparison'],P.build(fixture(),6,REQUEST));self.assertEqual(payload,before)
        req=self.request();req['comparison']['context']={'weather':'fabricated'}
        with patch.object(API,'поле',return_value=payload):
            self.assertFalse(API.порівняння_норми('synthetic-root',req)['є'])

    def test_scope_stale_snapshot_and_wrong_season_refused(self):
        for change in ({'сезон':2024},{'культура':'Соя'},{'знімок':'old'},{'сезон':True}):
            with patch.object(API,'поле',return_value=self.payload()):
                self.assertFalse(API.порівняння_норми('synthetic-root',dict(self.request(),**change))['є'])
        with patch.object(API,'поле',return_value={'є':False,'стан':'FIELD_NOT_IN_COHORT'}):
            self.assertFalse(API.порівняння_норми('synthetic-root',self.request())['є'])
        req=self.request();req.pop('господарство')
        with patch.object(API,'поле') as get:
            self.assertFalse(API.порівняння_норми('synthetic-root',req)['є']);get.assert_not_called()


if __name__ == '__main__':
    unittest.main()
