"""Conditional field permission, independent source controls and non-addition."""
import copy
import csv
from fractions import Fraction as Q
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from app.core.напрями import генотип_умовний as R, генотип_перенос as T
from app.core.напрями import оголошена_практика as P, наука as N, норма_контекст as C


class R13Tests(unittest.TestCase):
    def setUp(self):
        self.target = dict(field='SYNTHETIC_FIELD', crop='Ріпак озимий', season=2022)
        self.permission = dict(method_id=R.METHOD, approval='DEC-048', approved_on='2026-10-15',
            status='OWNER_APPROVED_CONDITIONAL_LOW', source_locator='SYNTHETIC_TEST_PERMISSION',
            target=self.target.copy(), approved_recorded_A_seeds_m2=55.6,
            comparator_B_seeds_m2=50, comparator_rationale='Predeclared test comparator',
            water_regime='OWNER_DECLARED_RAINFED', reported_incompatibilities=[])
        self.data = SimpleNamespace(farm='SYNTHETIC_FARM', практика={
            'provenance': {'farm_id': 'SYNTHETIC_FARM'},
            'conditional_genotype_scenarios': [self.permission]},
            практика_провенанс={'state': P.НОСІЙ_ОК})
        self.future = dict(state='OWNER_APPROVED_CONDITIONAL_MEDIAN', yield_t_ha=4,
            source_seasons=[2020, 2022], observations=2, is_a_forecast=False,
            approval='Owner direct clarification 2026-10-14')
        self.context = dict(genotype_identity=dict(state='ONE_GENOTYPE_IDENTIFIED', key='архітект'),
            genotype_characteristics=dict(genotype_id='архітект', genotype_kind='HYBRID', primary_source_read=True),
            soil_texture_class='LOAM', row_spacing_cm=12.5, water_regime=N.НЕВІДОМО if hasattr(N,'НЕВІДОМО') else None,
            owner_matrix_v2={'future_yield_baseline': self.future})
        self.expert = dict(count_input=dict(state='RECORDED_PHYSICAL_COUNT', modelled=False,
            count_basis='SOWN_PHYSICAL_SEEDS_PER_HA', values=[556000,556000,556000]))

    def evaluate(self, actual=3):
        return R.evaluate(self.target,self.data,self.context,self.expert,actual)

    def test_ten_curves_match_independent_fraction_controls_and_saved_source(self):
        bundle, digest = R.source_bundle()
        source=Path(__file__).resolve().parents[1]/'docs/product/implementation/d1-method/external-transfer-20261015/source_arms_supplied.csv'
        self.assertEqual(bundle['source_csv_sha256'],hashlib.sha256(source.read_bytes()).hexdigest())
        with source.open(encoding='utf-8-sig',newline='') as stream:
            rows=list(csv.DictReader(stream))
        result=self.evaluate();self.assertEqual(result['state'],R.COMPUTED)
        self.assertEqual(len(result['scenarios']),10)
        self.assertEqual(len(bundle['series']),18)
        for s in result['scenarios']:
            source_rows=[r for r in rows if r['genotype']==s['source_genotype'] and r['context_id']==s['context_id']]
            y={Q(r['density']):Q(r['yield_t_ha']) for r in source_rows}
            ma=y[40]+Q('0.39')*(y[80]-y[40]);mb=y[40]+Q('0.25')*(y[80]-y[40]);ratio=mb/ma
            self.assertAlmostEqual(s['A']['yield_t_ha'],float(ma),12)
            self.assertAlmostEqual(s['B']['yield_t_ha'],float(mb),12)
            self.assertAlmostEqual(s['ratio_B_over_A'],float(ratio),12)
            self.assertAlmostEqual(s['past']['signed_t_ha'],float(3*(ratio-1)),12)
            self.assertAlmostEqual(s['future']['signed_t_ha'],float(4*(ratio-1)),12)
            for k,w in [('A',.39),('B',.25)]:
                self.assertEqual([n['density'] for n in s[k]['source_nodes']],[40,80])
                self.assertEqual(s[k]['kind'],'INTERPOLATED_LOW')
                self.assertEqual(s[k]['upper_node_weight'],w)
                self.assertEqual(s[k]['source_provenance']['source_csv_sha256'],bundle['source_csv_sha256'])
        self.assertTrue(result['past']['signs_disagree'])
        self.assertFalse(T.APPROVED_PRODUCTION_DOMAINS)
        self.assertIsNone(result['signed_t_ha'])
        for flag in ('enters_field_total','enters_p2','enters_proven_historical_loss','summable_with_any_other_stream','joint_genotype_density_model_available'):
            self.assertIs(result[flag],False)
        self.assertFalse(any('source_interaction_t_ha' in s for s in result['scenarios']))

    def test_approval_does_not_follow_other_field_season_crop_or_farm(self):
        for key,value in [('field','OTHER_FIELD'),('season',2023),('crop','Соя')]:
            with self.subTest(key=key):
                target=dict(self.target,**{key:value})
                self.assertIsNone(R.evaluate(target,self.data,self.context,self.expert,3))
        self.data.farm='OTHER_FARM';self.assertIsNone(self.evaluate())
        self.data.farm='SYNTHETIC_FARM';self.data.практика_провенанс['state']=P.НОСІЙ_ВІДХИЛЕНО
        self.assertIsNone(self.evaluate())

    def test_no_permission_or_duplicate_or_revocation(self):
        self.data.практика['conditional_genotype_scenarios']=[];self.assertIsNone(self.evaluate())
        self.data.практика['conditional_genotype_scenarios']=[self.permission]*2
        self.assertEqual(self.evaluate()['reason_code'],'AMBIGUOUS_APPROVAL')
        self.data.практика['conditional_genotype_scenarios']=[self.permission]
        self.permission['status']='REVOKED'
        self.assertEqual(self.evaluate()['reason_code'],'INVALID_OR_REVOKED_APPROVAL')

    def test_incompatible_environment_closes_route_without_zero(self):
        for key,value in [('row_spacing_cm',35),('row_spacing_cm',None),('soil_texture_class','SAND'),('water_regime',N.ПОЛИВ)]:
            with self.subTest(key=key,value=value):
                before=self.context[key];self.context[key]=value;r=self.evaluate();self.context[key]=before
                self.assertEqual(r['state'],'CONDITIONAL_SCENARIO_BLOCKED')
                self.assertIsNone(r['past']['range_t_ha']);self.assertEqual(r['scenarios'],[])
        self.permission['reported_incompatibilities']=['Known establishment failure']
        self.assertEqual(self.evaluate()['reason_code'],'KNOWN_MATERIAL_INCOMPATIBILITY')

    def test_identity_mixture_restricted_alias_or_unread_passport_blocks(self):
        for key,value in [('genotype_id','амбассадор'),('primary_source_read',False),('genotype_kind','OPEN_POLLINATED'),('provenance',{'aliases_for_genotype_kind_only':True})]:
            old=self.context['genotype_characteristics'].copy()
            self.context['genotype_characteristics'][key]=value
            self.assertEqual(self.evaluate()['reason_code'],'GENOTYPE_OUTSIDE_APPROVED_CASE')
            self.context['genotype_characteristics']=old
        self.context['genotype_identity']['state']='MULTIPLE_GENOTYPES'
        self.assertEqual(self.evaluate()['reason_code'],'GENOTYPE_OUTSIDE_APPROVED_CASE')

    def test_units_support_and_record_change_do_not_silently_transfer(self):
        for patch in [dict(modelled=True),dict(count_basis='PLANTS_PER_HA'),dict(values=[]),dict(values=[556000,555000]),dict(values=[True])]:
            old=copy.deepcopy(self.expert);self.expert['count_input'].update(patch)
            self.assertEqual(self.evaluate()['reason_code'],'PHYSICAL_RECORDED_RATE_REQUIRED');self.expert=old
        for b in [19,161,None,True]:
            self.permission['comparator_B_seeds_m2']=b
            self.assertEqual(self.evaluate()['reason_code'],'OUTSIDE_COMMON_SOURCE_SUPPORT')
        self.permission['comparator_B_seeds_m2']=50
        self.expert['count_input']['values']=[550000]
        self.assertEqual(self.evaluate()['reason_code'],'APPROVED_COMPARISON_CHANGED')

    def test_missing_future_is_not_copied_from_past_and_future_change_is_isolated(self):
        first=self.evaluate();self.future['yield_t_ha']=8;second=self.evaluate()
        self.assertEqual(first['past'],second['past'])
        self.assertAlmostEqual(second['future']['scenarios'][0]['signed_t_ha'],2*first['future']['scenarios'][0]['signed_t_ha'])
        self.future['state']='NO_OWN_CROP_HISTORY';r=self.evaluate()
        self.assertEqual(r['future']['state'],'YIELD_SCALE_UNAVAILABLE');self.assertIsNone(r['future']['range_t_ha'])
        self.assertTrue(all(s['signed_t_ha'] is None for s in r['future']['scenarios']))
        r=self.evaluate(actual=None);self.assertIsNone(r['past']['range_t_ha'])

    def test_real_zero_survives_and_input_structures_are_not_mutated(self):
        before=copy.deepcopy((self.context,self.expert,self.data.практика))
        r=self.evaluate(actual=0)
        self.assertEqual(r['past']['range_t_ha'],dict(min=0,max=0))
        self.assertEqual(before,(self.context,self.expert,self.data.практика))
        self.assertFalse(r['assumptions_are_field_observations'])

    def test_existing_future_median_has_separate_origin_and_no_later_crop_borrowing(self):
        history=[dict(crop='Ріпак озимий',season=2022,yield_c_ha=38.3),
                 dict(crop='Ріпак озимий',season=2024,yield_c_ha=100),
                 dict(crop='Соя',season=2021,yield_c_ha=10)]
        data=SimpleNamespace(сезони_поля=lambda field:history)
        baseline=C.future_yield_baseline(self.target,data)
        self.assertEqual(baseline['source_seasons'],[2022]);self.assertEqual(baseline['observations'],1)
        self.assertAlmostEqual(baseline['yield_t_ha'],3.83)
        self.assertFalse(baseline['is_a_forecast']);self.assertFalse(baseline['is_y4_reference'])


if __name__=='__main__':unittest.main()
