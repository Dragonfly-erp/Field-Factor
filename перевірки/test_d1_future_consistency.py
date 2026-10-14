"""The card and public scenarios must expose the same approved future reading."""
from copy import deepcopy
import unittest
from unittest.mock import patch

from app.core.напрями import генотип_майбутнє as F, гібрид_d1 as D, гроші as M
from app.core.напрями import екран_03 as E, кількісно as Q
from перевірки.test_d1_genotype_future import fixture
from перевірки.d1_гібрид_норма import ПОЛІССЯ, згорток, ціль


class FutureConsistency(unittest.TestCase):
    def reading(self, alternative=110, baseline=6):
        t,c,e=fixture(alternative=alternative,baseline=baseline)
        return t,c,F.evaluate(t,c,e)

    def test_signs_zero_independent_baseline_and_no_money(self):
        for alternative,expected in [(110,.6),(90,-.6),(100,0),(0,-6)]:
            with self.subTest(alternative=alternative):
                t,c,r=self.reading(alternative)
                original=deepcopy(r)
                s=F.as_scenario(r,t)
                valued=M.оцінити_сценарій(s,{'eligible':True,'price_uah_t':'12345'})
                self.assertEqual(s['conditional_delta_y'],expected)
                self.assertEqual(s['signed_conditional_delta_y'],expected)
                self.assertEqual(s['baseline']['baseline_yield_t_ha'],6)
                self.assertEqual(s['status'],Q.ПОРАХОВАНО_НУЛЬ if expected==0 else Q.ЛОКАЛЬНИЙ_СЦЕНАРІЙ)
                self.assertEqual(s['strength'],'LOW')
                self.assertIsNone(valued['preplanning_gross_uah_per_ha'])
                self.assertEqual(valued['why'],r['money_withheld_because'])
                self.assertEqual(s['assumptions'],r['assumptions'])
                self.assertEqual(r,original)

    def test_all_absences_keep_the_same_reason_and_never_make_zero(self):
        for state in ('INTERNAL_FUTURE_NO_COMPARISON','INTERNAL_FUTURE_EVIDENCE_INVALID',
                      'INTERNAL_FUTURE_BASELINE_UNAVAILABLE','INTERNAL_FUTURE_CONTEXT_UNAVAILABLE'):
            t,c,r=self.reading()
            r.update(state=state,signed_t_ha=None,why_absent='Причина відсутності',
                     what_would_be_needed='Потрібні входи')
            s=F.as_scenario(r,t)
            self.assertEqual(s['blocked_reason'],state)
            self.assertEqual(s['why_absent'],r['why_absent'])
            self.assertEqual(s['what_would_be_needed'],r['what_would_be_needed'])
            self.assertIsNone(s['conditional_delta_y'])
            self.assertIsNone(s['positive_prospective_gross_opportunity_t_ha'])
            self.assertEqual(s['status'],Q.ЗАБЛОКОВАНО)

    def test_earlier_completed_cohort_keeps_provenance(self):
        t,c,e=fixture()
        for p in c['peers']:p['season']=2024
        r=F.evaluate(t,c,D.майбутнє_власне_порівняння(t,c))
        s=F.as_scenario(r,t)
        self.assertEqual(s['source_season'],2024)
        self.assertEqual(s['conditional_delta_y'],.6)
        self.assertEqual(s['comparison_records'],r['comparison_records'])
        self.assertEqual(s['future_conditions'],r['future_conditions'])

    def test_climate_frequency_context_survives_without_scaling_the_effect(self):
        t,c,r=self.reading()
        climate={'period':[1991,2020],'dry_frequency':.2}
        s=F.as_scenario(r,t,climatic_risk=climate)
        self.assertEqual(s['climatic_risk'],climate)
        self.assertIsNot(s['climatic_risk'],climate)
        self.assertTrue(s['climatic_risk_is_a_past_frequency_not_a_forecast'])
        self.assertEqual(s['conditional_delta_y'],r['signed_t_ha'])

    def test_public_api_uses_the_card_result_even_if_old_selection_has_no_pair(self):
        # The arithmetic is exercised above and in test_d1_genotype_future.
        # Here inject that result at its boundary to exercise both API consumers.
        for one_hybrid in (False,True):
            for alternative in (90,100,110):
                with self.subTest(one_hybrid=one_hybrid,alternative=alternative):
                    t,c,r=self.reading(alternative)
                    with patch.object(F,'evaluate',return_value=r):
                        season=E.сезон_поля(ціль(ПОЛІССЯ,'PL-01'),
                            згорток(ПОЛІССЯ,один_гібрид=one_hybrid))
                    d=next(x for x in season['directions'] if x['direction_key']=='hybrid')
                    cell=d['component_assessments']['genotype_bipolar_2x2']['future']['INTERNAL_FARM_EVIDENCE']
                    scenarios=[s for s in d['conditional_scenarios'] if s.get('d1_component')=='GENOTYPE']
                    self.assertEqual(len(scenarios),1)
                    s=scenarios[0]
                    self.assertEqual(s['conditional_delta_y'],cell['signed_t_ha'])
                    self.assertEqual(s['future_yield_baseline'],cell['future_yield_baseline'])
                    self.assertEqual(s['source_season'],cell['source_season'])
                    self.assertIsNone(s['preplanning_gross_uah_per_ha'])
                    quantity=d['quantities']['d1_future_opportunity_t_ha']
                    if quantity['component']=='GENOTYPE':
                        self.assertEqual(quantity['value'],cell['signed_t_ha'])
                        self.assertEqual(quantity['evidence_strength'],'LOW')
                        self.assertTrue(quantity['is_conditional_scenario'])


if __name__=='__main__':unittest.main()
