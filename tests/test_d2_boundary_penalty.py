import unittest,math
from datetime import date
from unittest.mock import patch
from app.core.напрями.розрахунок_сівби import Evaluator
from app.core.напрями import профіль_сівби as profiles, проєкція_сівби as projection

class D2BoundaryPenalty(unittest.TestCase):
    def test_public_projection_keeps_extension_without_hidden_dates(self):
        block={'cells':{'S_external':{'state':'COMPUTED_CONDITIONAL_LOW','value_t_ha':-.7,'value_uah_per_ha':-5000,'response_extension_rule':'D2_LOW_BOUNDARY_PENALTY_V1'}}}
        public=projection.проєкція(block)
        self.assertTrue(projection.перевірити_приватність(public)['passed'])
        self.assertEqual(public['cells']['S_external']['response_extension_rule'],'D2_LOW_BOUNDARY_PENALTY_V1')
        self.assertIn('штраф обмежено',public['cells']['S_external']['reason_text'])
        absent=projection.проєкція({'cells':{'S_external':{
            'state':'NOT_EVALUATED','reason':'NO_DAILY_SERIES_FOR_THIS_POINT',
            'calendar_ceiling_rule':'D2_SOY_CALENDAR_CEILING_V1'}}})
        text=absent['cells']['S_external']['reason_text']
        self.assertIn('пізнім незалежно від погоди',text)
        self.assertNotIn('Числовий сценарій застосовує',text)

    def test_original_interpolation_and_all_severities_unchanged(self):
        e=Evaluator()
        for crop,p in e.P.items():
            for side in ('early','late'):
                nodes=[0]+p[side]
                for d in (0,.5,3.5,7,10.5,14,17.5,20.5,21):
                    i=min(int(d//7),2);expected=nodes[i]+(nodes[i+1]-nodes[i])*(d-i*7)/7
                    for severity,factor in [('low',0),('central',1),('high',2)]:
                        self.assertAlmostEqual(e.L(crop,side,d,severity),expected*factor)
        self.assertEqual(e.boundary_penalty_calls,0)

    def test_hold_boundary_not_linear_extrapolation(self):
        e=Evaluator()
        for crop in e.P:
            for side in ('early','late'):
                for severity in ('low','central','high'):
                    for d in (21.01,22,50,100):
                        self.assertEqual(e.L(crop,side,d,severity),e.L(crop,side,21,severity))
        for d in (-1,None,float('nan'),float('inf')):
            with self.assertRaisesRegex(ValueError,'OUT_OF_EXPERT_DOMAIN'):e.L('WHEAT_W','late',d)
        with self.assertRaisesRegex(ValueError,'DOMAIN_NOT_COVERED'):e.q('WHEAT_W','2025-12-20',[240,250,260,270])

    def test_unapproved_or_changed_package_cannot_use_extension(self):
        bundle=profiles.погоджені_числа();bundle=dict(bundle,rules_sha256='changed')
        with patch.object(profiles,'погоджені_числа',return_value=bundle):e=Evaluator()
        self.assertFalse(e.boundary_penalty_enabled)
        with self.assertRaisesRegex(ValueError,'OUT_OF_EXPERT_DOMAIN'):e.L('WHEAT_W','late',22)
        self.assertEqual(e.L('WHEAT_W','late',21),.1)

    def test_approved_wheat_examples_use_ratio_not_percent_of_actual(self):
        e=Evaluator();q=1-e.L('WHEAT_W','late',23)
        self.assertAlmostEqual(e.S_relative(6.44,q,1)*7500,-5366.6666667,places=5)
        self.assertAlmostEqual(e.S_relative(3.58,q,1)*7500,-2983.3333333,places=5)

    def test_soy_calendar_limit_overrides_a_warm_weather_window(self):
        e=Evaluator()
        bounds=[e.coord(date(2025,5,d)) for d in (1,4,12,22)]
        self.assertEqual(e.classify('SOY','2025-05-10',bounds,calendar_rule=True)['state'],'CORE')
        late=e.classify('SOY','2025-05-11',bounds,calendar_rule=True)
        self.assertEqual((late['state'],late['distance_days']),('LATE',1))
        self.assertLess(e.q('SOY','2025-05-11',bounds,calendar_rule=True),1)
        self.assertEqual(e.q('SOY','2025-05-11',bounds,'low',calendar_rule=True),1)
        self.assertEqual(e.admitted_boundary('SOY','late',bounds,2025),'2025-05-10')
        self.assertEqual(e.assessed_bounds('SOY',bounds,2025)[-1],date(2025,5,10))
        self.assertEqual(e.P['SOY']['calendar_end'],'06-30')

    def test_no_comparator_is_invented_when_soy_weather_starts_after_limit(self):
        e=Evaluator()
        bounds=[e.coord(date(2025,5,d)) for d in (12,15,19,25)]
        self.assertEqual(e.classify('SOY','2025-05-13',bounds,calendar_rule=True)['state'],'LATE')
        self.assertIsNone(e.assessed_bounds('SOY',bounds,2025))
        with self.assertRaisesRegex(ValueError,'NO_ADMITTED_SOY_DATE_BEFORE_CALENDAR_CEILING'):
            e.admitted_boundary('SOY','late',bounds,2025)

    def test_july_soy_keeps_negative_judgement_without_extending_numeric_domain(self):
        e=Evaluator()
        bounds=[e.coord(date(2025,5,d)) for d in (1,4,8,20)]
        result=e.classify('SOY','2025-07-02',bounds,calendar_rule=True)
        self.assertEqual((result['state'],result['penalty']),( 'LATE', True))
        self.assertFalse(result['numeric_domain_covered'])
        with self.assertRaisesRegex(ValueError,'DOMAIN_NOT_COVERED'):
            e.q('SOY','2025-07-02',bounds,calendar_rule=True)
        self.assertEqual(e.classify('SOY','2025-07-02',bounds)['state'],'DOMAIN_NOT_COVERED')

    def test_changed_source_cannot_silently_drop_soy_limit(self):
        bundle=profiles.погоджені_числа();bundle=dict(bundle,rules_sha256='changed')
        with patch.object(profiles,'погоджені_числа',return_value=bundle):e=Evaluator()
        self.assertFalse(e.soy_calendar_ceiling_enabled)
        with self.assertRaisesRegex(ValueError,'SOY_CALENDAR_CEILING_NOT_BOUND'):
            e.classify('SOY','2025-05-11',[120,125,130,135],calendar_rule=True)

    def test_future_policy_keeps_late_baseline_but_never_selects_late_new_date(self):
        e=Evaluator();rows=[{'date':'2025-04-20'}]
        bounds=[e.coord(date(2025,5,d)) for d in (1,6,8,20)]
        with patch.object(e,'thermal_run',return_value=True), \
             patch.object(e,'rain_flag',return_value='CLEAR'), \
             patch.object(e,'baseline_date',return_value=(date(2025,5,15),'FIELD_MEDIAN')):
            result=e.policies('SOY',rows,bounds,[],calendar_rule=True)
        self.assertEqual(result['pi0_date'],'2025-05-15')
        self.assertLessEqual(result['pi1_date'],'2025-05-10')
        late_bounds=[e.coord(date(2025,5,d)) for d in (1,18,20,30)]
        # DEC-054: сприятливого дня до межі вікна немає — політика сіє в останній
        # день вікна (10.05) з позначеним холодним ризиком, а не відкидається.
        with patch.object(e,'thermal_run',return_value=True), \
             patch.object(e,'rain_flag',return_value='CLEAR'), \
             patch.object(e,'baseline_date',return_value=(date(2025,5,15),'FIELD_MEDIAN')):
            late=e.policies('SOY',rows,late_bounds,[],calendar_rule=True)
        self.assertEqual(late['pi1_date'],'2025-05-10')
        self.assertTrue(late['soy_cold_risk_policy_day'])

    def test_policy_never_before_resource_availability(self):
        # Аудит 22.10 (F08): жодна політика не обирає день раніше доступності ресурсу.
        e=Evaluator();rows=[{'date':'2025-04-20'}]
        late_bounds=[e.coord(date(2025,5,d)) for d in (1,18,20,30)]
        with patch.object(e,'thermal_run',return_value=True), \
             patch.object(e,'rain_flag',return_value='CLEAR'), \
             patch.object(e,'baseline_date',return_value=(date(2025,5,15),'FIELD_MEDIAN')):
            with self.assertRaisesRegex(ValueError,'POLICY_NO_FEASIBLE_DAY_BEFORE_SOY_CEILING'):
                e.policies('SOY',rows,late_bounds,[],available_from='2025-05-20',calendar_rule=True)
            inside=e.policies('SOY',rows,late_bounds,[],available_from='2025-05-05',calendar_rule=True)
        self.assertGreaterEqual(inside['pi1_date'],'2025-05-05')

if __name__=='__main__':unittest.main()
