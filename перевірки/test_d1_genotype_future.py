"""Conditional future genotype: signs, independent scale, evidence and time."""
from copy import deepcopy
import unittest

from app.core.напрями import гібрид_d1 as D
from app.core.напрями import генотип_майбутнє as F


def fixture(crop='Кукурудза на зерно', alternative=110, baseline=6):
    target = {'field':'target', 'crop':crop, 'season':2025}
    context = {'recorded_hybrid':'GEN-A', 'soil_texture_class':'sand',
        'weather_point_id':'point', 'nitrogen_kg_ha':100,
        'recorded_sowing_date':'2025-04-25', 'water_regime':'RAINFED',
        'peers':[
            {'field':field, 'season':2025, 'hybrid':genotype, 'yield_c_ha':yield_,
             'texture':'sand', 'weather_point_id':'point', 'nitrogen_kg_ha':100}
            for field,genotype,yield_ in [('own-A','GEN-A',100),('own-B','GEN-B',alternative)]],
        'owner_matrix_v2':{
            'future_context_kind':'EXPLICIT_MEDIAN_CLIMATE_SAME_RECORDED_PRACTICE_SCENARIO',
            'future_climate_is_not_an_observed_season':True,
            'future_yield_baseline':{'state':'OWNER_APPROVED_CONDITIONAL_MEDIAN',
                'yield_t_ha':baseline,'is_y4_reference':False,'is_a_forecast':False,
                'as_of_completed_season':2025,'source_seasons':[2021,2023,2025],'observations':3},
            'phase_weather':{'future':{'class':'Типовий',
                'future_climate_is_not_an_observed_season':True,
                'phase':{'uses_future_actual_weather':False,'from':[7,1],'to':[7,31]},
                'candidate_periods':[{'first_year':1991,'last_year':2024,'n':34,'median_mm':80}]}}}}
    return target, context, D.локальний_генотип(target, context)


class FutureGenotype(unittest.TestCase):
    def test_existing_own_comparison_works_for_all_eight_crops(self):
        for crop in ['Кукурудза на зерно','Соняшник','Пшениця озима','Ріпак озимий',
                     'Жито озиме','Соя','Горох','Гречка']:
            with self.subTest(crop=crop):
                t,c,e=fixture(crop)
                result=F.evaluate(t,c,e)
                self.assertEqual(result['state'],F.ESTIMATED)
                self.assertEqual(result['signed_t_ha'],.6)
                self.assertEqual(result['alternative_scenario_yield_t_ha'],6.6)
                self.assertEqual(result['evidence_strength'],'LOW')
                self.assertFalse(result['is_validated_forecast'])
                self.assertIsNone(result['signed_uah_per_ha'])
                self.assertEqual(len(result['comparison_records']),2)

    def test_future_uses_separate_baseline_and_opposite_intervention_sign(self):
        t,c,e=fixture()
        f=F.evaluate(t,c,e)
        def matrix(actual):
            return D._генотипна_матриця({},e,контекст=c,
                знак={'actual_yield_t_ha':actual},internal_future=f)
        m=matrix(10)
        self.assertEqual(m['past']['INTERNAL_FARM_EVIDENCE']['signed_t_ha'],-1)
        self.assertEqual(m['future']['INTERNAL_FARM_EVIDENCE']['signed_t_ha'],.6)
        self.assertEqual(matrix(30)['future'],m['future'])
        c['owner_matrix_v2']['future_yield_baseline']['yield_t_ha']=8
        self.assertEqual(F.evaluate(t,c,e)['signed_t_ha'],.8)
        self.assertIsNone(m['future']['EXTERNAL_LIBRARY_EVIDENCE']['signed_t_ha'])

    def test_positive_negative_equal_and_zero_alternative(self):
        for alternative,expected in [(110,.6),(90,-.6),(100,0),(0,-6)]:
            with self.subTest(alternative=alternative):
                t,c,e=fixture(alternative=alternative)
                r=F.evaluate(t,c,e)
                self.assertEqual(r['state'],F.ESTIMATED)
                self.assertEqual(r['signed_t_ha'],expected)
        t,c,e=fixture(baseline=0)
        self.assertEqual(F.evaluate(t,c,e)['signed_t_ha'],0)

    def test_missing_is_not_zero_and_invalid_values_are_rejected(self):
        for baseline in [None,False,True,float('nan'),float('inf'),-1]:
            t,c,e=fixture(baseline=baseline)
            r=F.evaluate(t,c,e)
            self.assertEqual(r['state'],'INTERNAL_FUTURE_BASELINE_UNAVAILABLE')
            self.assertIsNone(r['signed_t_ha'])
        for ratio in [None,False,True,float('nan'),float('inf'),-1]:
            t,c,e=fixture();e['ratio_alternative_over_recorded']=ratio
            self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_EVIDENCE_INVALID')

    def test_no_arms_and_mixed_target_remain_typed_absences(self):
        for mutate in [lambda c:c.update(peers=[]),
                       lambda c:c.update(recorded_hybrid='GEN-A/GEN-B')]:
            t,c,e=fixture();mutate(c)
            r=F.evaluate(t,c,D.локальний_генотип(t,c))
            self.assertEqual(r['state'],'INTERNAL_FUTURE_NO_COMPARISON')
            self.assertIsNone(r['signed_t_ha'])
            self.assertTrue(r['what_would_be_needed'])

    def test_foreign_crop_target_field_or_future_rows_are_not_evidence(self):
        for key,value in [('crop','Гречка'),('field','target'),('season',2026)]:
            t,c,e=fixture();e['comparison_records'][0][key]=value
            self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_EVIDENCE_INVALID')
        t,c,e=fixture();e.pop('comparison_records')
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_EVIDENCE_INVALID')

    def test_newer_peer_records_never_enter_selected_completed_season(self):
        t,c,e=fixture()
        c['peers'].append(dict(c['peers'][1],season=2026,yield_c_ha=9999))
        later=D.локальний_генотип(t,c)
        self.assertEqual(later['comparison_records'],e['comparison_records'])
        self.assertEqual(F.evaluate(t,c,later)['signed_t_ha'],.6)

    def test_baseline_and_climate_cannot_use_future_information(self):
        t,c,e=fixture()
        c['owner_matrix_v2']['future_yield_baseline']['source_seasons'].append(2026)
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_BASELINE_UNAVAILABLE')
        for key,value in [('class',None),('future_climate_is_not_an_observed_season',False),
                          ('candidate_periods',[{'last_year':2025}])]:
            t,c,e=fixture();c['owner_matrix_v2']['phase_weather']['future'][key]=value
            self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_CONTEXT_UNAVAILABLE')
        t,c,e=fixture();c['owner_matrix_v2']['phase_weather']['future']['phase']['uses_future_actual_weather']=True
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_FUTURE_CONTEXT_UNAVAILABLE')

    def test_no_price_y4_external_effect_or_rate_profile_is_needed_or_used(self):
        t,c,e=fixture();expected=F.evaluate(t,c,e)
        c.update(price=999999,shortfall_t_ha=999999,external_genotype_effect=999999)
        c['owner_matrix_v2'].update(future_rule_id=None,future_missing_reason='Rate context absent')
        self.assertEqual(F.evaluate(t,c,e),expected)

    def test_future_can_use_earlier_cohort_while_current_past_has_no_comparison(self):
        t,c,e=fixture()
        for p in c['peers']: p['season']=2024
        c['peers'].append(dict(c['peers'][0],field='target',yield_c_ha=99999))
        c['peers'].extend([dict(p,season=2026,yield_c_ha=99999) for p in c['peers'][:2]])
        self.assertEqual(D.локальний_генотип(t,c)['status'],'NOT_ESTIMATED')
        chosen=D.майбутнє_власне_порівняння(t,c)
        r=F.evaluate(t,c,chosen)
        self.assertEqual(r['state'],F.ESTIMATED)
        self.assertEqual(r['source_season'],2024)
        self.assertEqual(r['signed_t_ha'],.6)
        self.assertTrue(all(p['field']!='target' and p['season']==2024 for p in r['comparison_records']))

    def test_latest_eligible_cohort_wins_even_when_older_one_has_larger_gain(self):
        t,c,e=fixture(alternative=90)
        c['peers'].extend([dict(p,season=2024,yield_c_ha=150 if p['hybrid']=='GEN-B' else 100)
                           for p in c['peers'][:2]])
        chosen=D.майбутнє_власне_порівняння(t,c)
        self.assertEqual(chosen['source_season'],2025)
        self.assertEqual(F.evaluate(t,c,chosen)['signed_t_ha'],-.6)

    def test_two_arms_in_different_years_do_not_become_one_comparison(self):
        t,c,e=fixture();c['peers'][0]['season']=2024;c['peers'][1]['season']=2023
        self.assertEqual(F.evaluate(t,c,D.майбутнє_власне_порівняння(t,c))['state'],
                         'INTERNAL_FUTURE_NO_COMPARISON')

    def test_zero_recorded_arm_names_division_problem_not_missing_fields(self):
        t,c,e=fixture();c['peers'][0]['yield_c_ha']=0
        r=F.evaluate(t,c,D.майбутнє_власне_порівняння(t,c))
        self.assertIsNone(r['signed_t_ha'])
        self.assertIn('ділення',r['why_absent'])
        self.assertNotIn('Щонайменше',r['what_would_be_needed'])

    def test_inputs_are_not_mutated_and_moderate_does_not_become_forecast(self):
        t,c,e=fixture();e['strength']='MODERATE'
        original=deepcopy((t,c,e));r=F.evaluate(t,c,e)
        self.assertEqual((t,c,e),original)
        self.assertEqual(r['evidence_strength'],'LOW')
        self.assertTrue(r['never_added_to_rate_or_y4_or_p2'])


if __name__=='__main__':
    unittest.main()
