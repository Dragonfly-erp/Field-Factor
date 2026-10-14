"""Numerical boundaries, temporal leakage and no invented genotype assignments."""
from copy import deepcopy
from datetime import date, timedelta
from types import SimpleNamespace
import json
import tempfile
import unittest
from unittest.mock import patch

from app.core.напрями import maize_maturity as M
from app.core.напрями import генотип as G
from app.core.напрями import гібрид_d1 as D
from app.core.напрями import наука as N


def weather(tx=30, tn=20):
    dates, maxima, minima, means = [], [], [], []
    d = date(1991, 1, 1)
    while d <= date(2026, 6, 30):
        dates.append(str(d))
        maxima.append(tx)
        minima.append(-3 if (d.month, d.day) >= (10, 1) else 0 if (d.month, d.day) >= (9, 1) else tn)
        means.append(10 if d.month >= 3 else 5)
        d += timedelta(days=1)
    return {'дати': dates, 'ряди': {M.TMAX: maxima, M.TMIN: minima, M.TMEAN: means}}


def assigned(group='M1', interval=(950, 1150)):
    return {'genotype_id': 'synthetic', 'maturity_assignment': {
        'genotype_id': 'synthetic', 'maturity_group_id': group,
        'assignment_status': 'OWNER_APPROVED_LOW_ASSIGNMENT', 'assignment_as_of': '2026-10-13',
        'assignment_evidence': {'path': M.parameters()['assignment']['qualified_paths'][0],
            'source': 'SYNTHETIC_TEST_ONLY', 'non_fao_basis': 'synthetic thermal passport',
            'region': 'test context', 'transfer_assumption': 'synthetic same climate',
            'source_as_of': '2026-01-01', 'clock_id': M.parameters()['thermal_clock']['id'],
            'start_event': 'SOWING_DAY_INCLUDED', 'target': 'NORMAL_R6_MAXIMUM_KERNEL_DRY_MASS',
            'thermal_requirement_C_day': list(interval)}}}


IDENTITY = {'state': G.ОДНА, 'name': 'synthetic', 'key': 'synthetic'}


class MaizeMaturity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.hot = weather()
        cls.cold = weather(15, 5)

    def test_frozen_approval_and_separate_go(self):
        self.assertFalse(M.parameters()['runtime_activation_allowed'])
        self.assertEqual(M.parameters()['status'], 'OWNER_APPROVED_LOW_METHOD_NOT_DEPLOYED')
        self.assertEqual(M.thermal(35, 20), 15)
        self.assertEqual(M.thermal(20, 5), 5)
        self.assertEqual(M.thermal(5, 0), 0)
        for tx, tn in [(None, 5), (True, 5), (40, 31), (0, 5), (float('nan'), 2)]:
            self.assertIsNone(M.thermal(tx, tn))

    def test_twelve_scenarios_seventh_day_leap_and_end_exclusion(self):
        c = M.climate(self.hot, '2026-10-13')
        self.assertEqual(c['state'], 'CLIMATE_READY')
        self.assertEqual(len(c['scenarios']), 12)
        first = c['scenarios'][0]
        self.assertEqual((first['from_year'], first['to_year'], first['n']), (2006, 2025, 20))
        self.assertEqual(first['sowing_md'], '03-07')
        a = next(a for a in first['annual'] if a['year'] == 2024)
        self.assertEqual(a['transition_start'], '2024-03-01')
        self.assertEqual(a['transition_confirmation'], '2024-03-07')
        self.assertEqual(a['resource_C_day'], (date(2024,9,1)-date(2024,3,7)).days*15)
        self.assertEqual(c['partial_years_excluded'], [2026])
        self.assertEqual(M.decide(c, 'M5')['state'], 'FIT')

    def test_no_current_or_future_temperature_leak_into_2021(self):
        a = M.climate(self.hot, '2021-04-15')
        b = deepcopy(self.hot)
        for i,d in enumerate(b['дати']):
            if d >= '2021-01-01':
                b['ряди'][M.TMAX][i] = None
                b['ряди'][M.TMIN][i] = 50
                b['ряди'][M.TMEAN][i] = -999
        self.assertEqual(a, M.climate(b, '2021-04-15'))
        self.assertEqual(a['scenarios'][0]['to_year'], 2020)
        self.assertEqual(a['scenarios'][0]['from_year'], 2001)

    def test_missing_year_frost_and_temperature_do_not_become_zero(self):
        for mode in ('missing', 'frost', 'hot_min'):
            row = deepcopy(self.hot)
            for i,d in enumerate(row['дати']):
                if d.startswith('2020'):
                    if mode == 'missing' and d == '2020-07-01':row['ряди'][M.TMAX][i] = None
                    if mode == 'frost':row['ряди'][M.TMIN][i] = 10
                    if mode == 'hot_min' and d == '2020-07-01':
                        row['ряди'][M.TMAX][i],row['ряди'][M.TMIN][i] = 40,31
            c=M.climate(row,'2026-10-13')
            self.assertEqual(c['state'],'INSUFFICIENT',mode)
            self.assertEqual(M.decide(c,'M1')['state'],'INSUFFICIENT')
            a=next(a for a in c['scenarios'][0]['annual'] if a['year']==2020)
            self.assertIsNone(a['resource_C_day'])
            self.assertEqual(c['scenarios'][0]['n'],19)

    def test_duplicate_gap_arrays_and_reversed_temperatures(self):
        for mode in ('duplicate','gap','length','reverse'):
            row=deepcopy(self.hot)
            if mode=='duplicate':row['дати'][1]=row['дати'][0]
            if mode=='gap':row['дати'][1]='1991-01-04'
            if mode=='length':row['ряди'][M.TMIN].pop()
            if mode=='reverse':row['ряди'][M.TMAX][0]=-99
            self.assertEqual(M.climate(row,'2026-10-13')['state'],'INSUFFICIENT',mode)

    def test_documented_window_priority_and_no_unknown_fallback(self):
        w={'known_as_of':'2020-01-01','source':'synthetic local record',
           'scenario_month_days':{'early':'05-01','middle':'05-06','late':'05-10'}}
        c=M.climate(self.hot,'2026-10-13',w)
        self.assertEqual(c['window_source'],'DOCUMENTED_LOCAL_OPTIMUM')
        self.assertEqual(c['scenarios'][0]['sowing_md'],'05-01')
        self.assertEqual(M.climate(self.hot,'2019-04-01',w)['state'],'INSUFFICIENT')
        w['source']=None
        self.assertEqual(M.climate(self.hot,'2026-10-13',w)['reason_code'],'LOCAL_OPTIMAL_WINDOW_UNQUALIFIED_AT_CUTOFF')

    def test_no_fao_or_manufacturer_adjective_assignment(self):
        for passport in ({}, {'fao':260,'maturity_group':'середньоранній'},
                         G.характеристики(G.розібрати('ЛГ30273'))):
            q=M.qualify(IDENTITY,passport,'2026-10-13')
            self.assertEqual(q['state'],'INSUFFICIENT')
            self.assertIsNone(q['group_id'])
        for raw in (None,'ЛГ30273/ЛГ30215'):
            self.assertEqual(M.qualify(G.розібрати(raw),assigned(),'2026-10-13')['reason_code'],
                             'GENOTYPE_IDENTITY_UNKNOWN_OR_MIXED')
        expected={'лг30215':'M2','лг30273':'M3','p8723':'M3','p9074':'M4','p9610':'M4'}
        actual={k:r['maturity_assignment']['maturity_group_id']
                for k,r in G.бібліотека()['genotypes'].items() if r.get('maturity_assignment')}
        self.assertEqual(actual,expected)

    def test_owner_assignments_qualify_only_from_approval_date(self):
        for name,group in {'ЛГ30215':'M2','ЛГ30273':'M3','P8723':'M3','P9074':'M4','P9610':'M4'}.items():
            identity=G.розібрати(name);passport=G.характеристики(identity)
            assignment=passport['maturity_assignment']
            self.assertEqual(assignment['genotype_id'],passport['genotype_id'])
            self.assertEqual(assignment['assignment_as_of'],'2026-10-14')
            self.assertEqual(assignment['assignment_status'],'OWNER_APPROVED_LOW_ASSIGNMENT')
            self.assertEqual(assignment['assignment_evidence']['path'],
                             'DOCUMENTED_AGRONOMIST_LOW_ASSIGNMENT_WITH_SPECIFIC_NON_FAO_EVIDENCE')
            for cutoff in ('2026-10-14','2026-11-01'):
                q=M.qualify(identity,passport,cutoff)
                self.assertEqual((q['state'],q['group_id'],q['confidence']),('QUALIFIED_LOW',group,'LOW'))
            self.assertEqual(M.qualify(identity,passport,'2026-10-13')['reason_code'],
                             'ASSIGNMENT_NOT_AVAILABLE_AT_ASSESSMENT_DATE')
            for state,row,internal in [('FIT',self.hot,False),('MISMATCH_LOW',self.cold,False),
                                       ('MISMATCH_LOW',self.cold,True)]:
                result=M.assessment(row,identity,passport,'2026-10-14','2026-10-14',internal)
                self.assertEqual(result['state'],state)
                self.assertEqual(result['loss_percent'],
                                 {'min':3,'max':5,'central':None} if state=='MISMATCH_LOW' and not internal else None)
                self.assertIsNone(result['signed_t_ha']);self.assertIsNone(result['signed_uah_per_ha'])

    def test_owner_assignment_missing_evidence_never_qualifies(self):
        identity=G.розібрати('P9074');passport=G.характеристики(identity)
        for field in ('source','source_as_of','non_fao_basis','region','transfer_assumption',
                      'normal_r6_anchor','phenological_rationale','selection_rationale'):
            bad=deepcopy(passport);bad['maturity_assignment']['assignment_evidence'].pop(field)
            self.assertEqual(M.qualify(identity,bad,'2026-10-14')['state'],'INSUFFICIENT',field)
        for field,value in [('genotype_id','p9074e'),('assignment_status','PROPOSED'),
                            ('maturity_group_id','M6'),('assignment_as_of','2026-10-15')]:
            bad=deepcopy(passport);bad['maturity_assignment'][field]=value
            self.assertEqual(M.qualify(identity,bad,'2026-10-14')['state'],'INSUFFICIENT',field)

    def test_owner_assignment_keeps_lmg_alias_and_rejects_e_and_mixtures(self):
        identity=G.розібрати('P9074 LMG')
        self.assertEqual(M.qualify(identity,G.характеристики(identity),'2026-10-14')['group_id'],'M4')
        for name in (None,'P9074E','P9074/P9610','ЛГ30215/ЛГ30273','невідомий'):
            identity=G.розібрати(name)
            self.assertEqual(M.qualify(identity,G.характеристики(identity),'2026-10-14')['state'],'INSUFFICIENT',name)

    def test_qualification_identity_source_clock_stage_and_cutoff(self):
        self.assertEqual(M.qualify(IDENTITY,assigned(),'2026-10-13')['state'],'QUALIFIED_LOW')
        for key,value in [('clock_id','GDD10_M1_NO_CAP'),('source',None),('start_event','EMERGENCE'),
                          ('target','HARVEST'),('source_as_of','2027-01-01')]:
            a=assigned();a['maturity_assignment']['assignment_evidence'][key]=value
            self.assertEqual(M.qualify(IDENTITY,a,'2026-10-13')['state'],'INSUFFICIENT',key)
        a=assigned();a['maturity_assignment']['genotype_id']='wrong'
        self.assertEqual(M.qualify(IDENTITY,a,'2026-10-13')['state'],'INSUFFICIENT')
        self.assertEqual(M.qualify(IDENTITY,assigned(),'2025-01-01')['state'],'INSUFFICIENT')

    def test_overlap_requires_explicit_selection_and_outside_is_unknown(self):
        a=assigned('M1',(1100,1150))
        self.assertEqual(M.qualify(IDENTITY,a,'2026-10-13')['reason_code'],'GROUP_ASSIGNMENT_AMBIGUOUS')
        a['maturity_assignment']['assignment_evidence']['selection_rationale']='Synthetic choice with specific comparison'
        self.assertEqual(M.qualify(IDENTITY,a,'2026-10-13')['state'],'QUALIFIED_LOW')
        self.assertEqual(M.qualify(IDENTITY,assigned('M1',(900,1100)),'2026-10-13')['reason_code'],'OUTSIDE_GROUP_LIBRARY')

    def test_conditional_percent_only_no_central_tonnes_or_money(self):
        a=M.assessment(self.cold,IDENTITY,assigned(),'2026-10-13','2026-10-13')
        self.assertEqual(a['state'],'MISMATCH_LOW')
        self.assertEqual(a['loss_percent'],{'min':3,'max':5,'central':None})
        self.assertIsNone(a['signed_t_ha']);self.assertIsNone(a['signed_uah_per_ha'])
        self.assertIsNone(M.assessment(self.cold,IDENTITY,assigned(),'2026-10-13','2026-10-13',True)['loss_percent'])
        self.assertIsNone(M.assessment(self.hot,IDENTITY,assigned(),'2026-10-13','2026-10-13')['loss_percent'])
        self.assertIsNone(M.assessment(self.cold,IDENTITY,{},'2026-10-13','2026-10-13')['loss_percent'])

    def test_exact_count_thresholds_and_no_descriptive_veto(self):
        c=M.climate(self.hot,'2026-10-13',descriptive=True)
        self.assertEqual(len(c['descriptive_scenarios']),18)
        for s in c['scenarios']:
            n=s['n']
            for i,a in enumerate(s['annual']):a['resource_C_day']=1150 if i < n*.8 else 900
            s['median']=1150
        self.assertEqual(M.decide(c,'M1')['state'],'FIT')
        c['scenarios'][0]['annual'][0]['resource_C_day']=900
        self.assertEqual(M.decide(c,'M1')['state'],'BORDERLINE')
        for s in c['scenarios']:
            for i,a in enumerate(s['annual']):a['resource_C_day']=950 if i < s['n']*.2 else 900
            s['median']=900
        self.assertEqual(M.decide(c,'M1')['state'],'MISMATCH_LOW')

    def test_actual_loader_and_for_field_keep_four_independent_cells(self):
        from app.core.еталон import джерела as S
        with tempfile.TemporaryDirectory() as folder:
            f=M.Path(folder)/'test'/S.ДОБОВИЙ;f.parent.mkdir(parents=True)
            f.write_text(json.dumps({'точки':{'p':self.hot}}),encoding='utf-8')
            rows,provenance=S._прочитати_добовий(folder,'test')
        self.assertIn(M.TMIN,rows['p']['ряди'])
        data=SimpleNamespace(контекст=SimpleNamespace(добовий=rows,добовий_провенанс=provenance),реєстр={'test':{}})
        ctx={'crop_group':N.група_культури('Кукурудза на зерно'),'weather_point_id':'p','genotype_identity':IDENTITY,
             'genotype_characteristics':{},'recorded_sowing_date':'2021-05-01'}
        m=M.for_field({'season':2021,'field':'test'},data,ctx,as_of='2026-10-13')
        self.assertNotEqual(m['past']['weather_knowledge_cutoff'],m['future']['weather_knowledge_cutoff'])
        matrix=D._генотипна_матриця({},контекст=ctx,maturity=m)
        for pole in ('past','future'):
            self.assertNotIn('maturity_assessment',matrix[pole]['INTERNAL_FARM_EVIDENCE'])
            self.assertIsNone(matrix[pole]['EXTERNAL_LIBRARY_EVIDENCE']['maturity_assessment']['loss_percent'])
        ctx['weather_point_id']=None
        self.assertEqual(M.for_field({'season':2021,'field':'test'},data,ctx,as_of='2026-10-13')['past']['reason_code'], 'FIELD_WEATHER_POINT_UNMAPPED')
        ctx['crop_group']='WINTER_WHEAT'
        self.assertIsNone(M.for_field({'season':2021,'field':'test'},data,ctx))

    def test_each_horizon_has_its_own_internal_comparison_gate(self):
        data=SimpleNamespace(контекст=SimpleNamespace(добовий={'p':self.cold},добовий_провенанс={}),
                             реєстр={'test':{}})
        ctx={'crop_group':'maize','weather_point_id':'p','genotype_identity':IDENTITY,
             'genotype_characteristics':assigned(),'recorded_sowing_date':'2021-05-01'}
        for past,future in [(False,False),(True,False),(False,True),(True,True)]:
            with self.subTest(past=past,future=future):
                m=M.for_field({'season':2021,'field':'test'},data,ctx,
                    internal_past_eligible=past,internal_future_eligible=future,as_of='2026-10-13')
                for pole,eligible in [('past',past),('future',future)]:
                    self.assertEqual(m[pole]['internal_comparison_eligible'],eligible)
                    self.assertEqual(m[pole]['loss_percent'],None if eligible else {'min':3,'max':5,'central':None})


if __name__ == '__main__':
    unittest.main()
