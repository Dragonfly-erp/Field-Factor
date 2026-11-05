import copy
import unittest
from app.core.напрями import проєкція_сівби as P

class AssessedWindowTests(unittest.TestCase):
    def sample(self):
        return {'date':{'factual_single_day':'2025-09-23'},'J':{
            'class':'CORE','boundaries_state':'BOUNDARIES_ESTABLISHED',
            'assessed_window_basis':'PRIOR_WEATHER_SELECTED_HORIZON',
            'assessed_acceptable_from':'2025-09-10','assessed_core_from':'2025-09-20',
            'assessed_core_to':'2025-09-25','assessed_acceptable_to':'2025-10-01'},
            'cells':{'S_external':{'value_uah_per_ha':None}}}

    def test_complete_retrospective_window_and_money_preserved(self):
        sample=self.sample(); before=copy.deepcopy(sample)
        out=P.проєкція(sample)
        self.assertEqual(out['J']['assessed_core_from'],'2025-09-20')
        self.assertIsNone(out['cells']['S_external']['value_uah_per_ha'])
        self.assertTrue(P.перевірити_приватність(out)['passed'])
        self.assertEqual(sample,before)

    def test_invalid_windows_are_withheld(self):
        for patch in ({'assessed_core_from':None},{'assessed_core_from':'2026-09-20'},
                      {'assessed_core_to':'2025-09-01'},{'class':'OUTSIDE'},
                      {'assessed_window_basis':'FUTURE_POLICY'},
                      {'assessed_acceptable_from':'2025-02-31'}):
            with self.subTest(patch=patch):
                sample=self.sample();sample['J'].update(patch)
                self.assertNotIn('assessed_core_from',P.проєкція(sample)['J'])

    def test_missing_recorded_date_never_creates_calendar_recommendation(self):
        sample=self.sample();sample['date']={}
        self.assertNotIn('assessed_core_from',P.проєкція(sample)['J'])

    def test_soy_calendar_limited_window_requires_the_bound_carrier(self):
        sample=self.sample()
        sample['context']={'crop':'Соя'}
        sample['date']['factual_single_day']='2025-05-11'
        sample['J'].update({
            'class':'OUTSIDE','calendar_ceiling_rule':'D2_SOY_CALENDAR_CEILING_V1',
            'assessed_window_basis':'PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING',
            'assessed_acceptable_from':'2025-04-24','assessed_core_from':'2025-05-03',
            'assessed_core_to':'2025-05-10','assessed_acceptable_to':'2025-05-10'})
        out=P.проєкція(sample)
        self.assertEqual(out['J']['assessed_acceptable_to'],'2025-05-10')
        self.assertTrue(P.перевірити_приватність(out)['passed'])
        sample['J']['calendar_ceiling_rule']='WRONG_RULE'
        self.assertNotIn('assessed_acceptable_to',P.проєкція(sample)['J'])

    def test_permission_does_not_open_planning_dates_or_free_text(self):
        sample=self.sample();sample['J']['recommended_date']='2025-09-23'
        out=P.проєкція(sample)
        self.assertNotIn('recommended_date',out['J'])
        out['cells']['F_external']['extra_date']='2025-09-20'
        self.assertFalse(P.перевірити_приватність(out)['passed'])


if __name__ == "__main__":
    unittest.main()
