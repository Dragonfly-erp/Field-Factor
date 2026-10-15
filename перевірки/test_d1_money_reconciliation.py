
"""Independent arithmetic and source-resolution regression tests; synthetic data."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from app.core.напрями import гроші as M, норма_відгук as R, дані as D, гібрид_d1 as G
from app.core.еталон import джерела as S

class MoneyRepair(unittest.TestCase):
    def gate(self):
        return dict(eligible=True, price_uah_t='21000', as_of_date='2026-09-20',
                    vat_status='EX_VAT', farm='synthetic', crop='Ріпак озимий')

    def assess(self, fact=3.85, baseline=2.4, gap=.02):
        p,_=R.пакет_v2()
        cell=next(c for c in p['matrix_cells'] if c['rule_id']=='D1-R-F1-EARLY-70')
        context={'owner_matrix_v2':{'past_rule_id':cell['rule_id'], 'future_rule_id':cell['rule_id'],
                 'matrix_crop':'Ріпак озимий','future_yield_baseline':{
                    'state':'OWNER_APPROVED_CONDITIONAL_MEDIAN','yield_t_ha':baseline,
                    'source_seasons':[2021,2023]}}}
        # Physical seed record uses the existing parser's unit class.
        from app.core.напрями import наука as N
        record={'value':cell['physical_sown_seeds_max_ha']*1.17/1000,
                'unit_class':'THOUSAND_SEEDS_PER_HA'}
        sign={'actual_yield_t_ha':fact,'shortfall_t_ha':gap,
              'reference_class':'ACCEPTED_Y4_SNAPSHOT','reference_money_eligible':True}
        return R.оцінити_матрицю_v2('Ріпак озимий',context,record,sign,self.gate())

    def test_both_signs_zero_missing_and_rounding(self):
        for value, expected in [(0,'0.00'),(.001,'0.01'),(-.001,'-0.01')]:
            m=M.умовна_вартість(value,value,value,dict(eligible=True,price_uah_t='5'),stream='TEST')
            self.assertEqual(m['signed_uah_per_ha'],expected)
        for value in (None,True,float('nan'),float('inf')):
            self.assertIsNone(M.умовна_вартість(value,None,None,self.gate(),stream='TEST')['signed_uah_per_ha'])
        self.assertIsNone(M.умовна_вартість(1,0,2,dict(eligible=False,state='NO_PRICE'),stream='TEST')['signed_uah_per_ha'])
        self.assertIsNone(M.умовна_вартість(1,2,0,self.gate(),stream='TEST')['signed_uah_per_ha'])

    def test_past_and_future_have_independent_bases_and_signs(self):
        a=self.assess()
        b=self.assess(fact=8)
        self.assertEqual(a['future_conditional_delta_t_ha'],b['future_conditional_delta_t_ha'])
        self.assertNotEqual(a['hypothetical_past_delta_t_ha'],b['hypothetical_past_delta_t_ha'])
        changed=self.assess(baseline=4.8)
        self.assertAlmostEqual(changed['future_conditional_delta_t_ha']['central'],
                               2*a['future_conditional_delta_t_ha']['central'])
        self.assertLess(float(a['past_money_valuation']['signed_uah_per_ha']),0)
        self.assertGreater(float(a['future_money_valuation']['signed_uah_per_ha']),0)
        p=a['future_assessment']['loss_percent']['central']
        self.assertAlmostEqual(a['future_conditional_delta_t_ha']['central'],2.4*p/(100-p))
        self.assertLessEqual(a['yield_gap_relation']['possible_contribution_t_ha']['max'],.02)
        self.assertEqual(a['future_conditional_delta_t_ha'],self.assess(gap=999)['future_conditional_delta_t_ha'])


    def test_owner_v2_temporal_cells_are_not_summable_even_when_values_match(self):
        def matrix(fact=3.85, baseline=3.85):
            return G.дві_на_дві({}, {'actual_yield_t_ha':fact}, {},
                                self.gate(), {}, {}, self.assess(fact=fact, baseline=baseline))

        a=matrix()
        b=matrix(fact=8)
        missing=matrix(baseline=None)
        for result in (a,b,missing):
            self.assertFalse(result['poles_are_summable'])
            for pole in ('past','future'):
                cell=result[pole][G.ЗОВНІШНІЙ]
                self.assertTrue(cell['they_must_never_be_summed'])
                self.assertTrue(cell['no_pole_was_copied_into_another'])
                self.assertTrue(cell['identical_values_are_allowed_if_independently_derived'])
        past=a['past'][G.ЗОВНІШНІЙ]
        future=a['future'][G.ЗОВНІШНІЙ]
        self.assertLess(past['signed_t_ha'],0)
        self.assertAlmostEqual(-past['signed_t_ha'],future['signed_t_ha'])
        self.assertEqual(future['signed_t_ha'],b['future'][G.ЗОВНІШНІЙ]['signed_t_ha'])
        self.assertNotEqual(past['signed_t_ha'],b['past'][G.ЗОВНІШНІЙ]['signed_t_ha'])
        self.assertIsNone(missing['future'][G.ЗОВНІШНІЙ]['signed_t_ha'])

    def test_baseline_excludes_other_crop_other_field_and_later_seasons(self):
        from app.core.напрями import норма_контекст as C
        rows=[dict(crop='C',season=2021,yield_c_ha=40),dict(crop='C',season=2023,yield_c_ha=80),
              dict(crop='C',season=2026,yield_c_ha=999),dict(crop='OTHER',season=2022,yield_c_ha=900)]
        data=SimpleNamespace(сезони_поля=lambda f: rows if f=='F' else [])
        a=C.future_yield_baseline(dict(field='F',crop='C',season=2023),data)
        self.assertEqual(a['yield_t_ha'],6)
        self.assertEqual(a['source_seasons'],[2021,2023])
        self.assertIsNone(C.future_yield_baseline(dict(field='X',crop='C',season=2023),data)['yield_t_ha'])

    def test_no_baseline_is_not_a_zero_and_does_not_block_past(self):
        a=self.assess(baseline=None)
        self.assertIsNone(a['future_conditional_delta_t_ha'])
        self.assertIsNone(a['future_money_valuation']['signed_uah_per_ha'])
        self.assertIsNotNone(a['past_money_valuation']['signed_uah_per_ha'])

    def test_independent_acceptance_rejects_copied_future_and_changed_price_product(self):
        import copy
        from перевірки.d1_owner_v2_acceptance import validate
        a=self.assess()
        self.assertEqual(validate(a,3.85),[])
        b=copy.deepcopy(a)
        b['future_conditional_delta_t_ha']=b['hypothetical_past_delta_t_ha']
        self.assertIn('independent future tonnes',validate(b,3.85))
        b=copy.deepcopy(a)
        b['future_money_valuation']['signed_uah_per_ha']='1.00'
        self.assertIn('future independent money signed_uah_per_ha',validate(b,3.85))


class CropResolution(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        b=self.root/'_АІК_база'/'проміжне';b.mkdir(parents=True)
        self.history=[{'field_id':'TEST_FIELD','рік':2025,'культура':'Соя',
                       'врожайність_ц_га':24,'дата_збирання':'2025-09-26'}]
        self.operation=[{'field_id':'TEST_FIELD','рік':2025,'культура':'Ріпак озимий',
                         'дата_посіву':'2024-08-02','норма_висіву':600}]
        for name, data in [('fields_all.json',[{'field_id':'TEST_FIELD','площа_га':10}]),
                           ('yields_all.json',self.history),('agronomy.json',self.operation),
                           ('weather_season_all.json',[dict(self.history[0],test_weather=999)])]:
            (b/name).write_text(json.dumps(data,ensure_ascii=False),'utf8')
        self.resolved={'поле':'TEST_FIELD','рік_збирання':2025,'культура_з_історії':'Соя',
            'культура_з_операцій':'Ріпак озимий','розвʼязана_культура':'ріпак_озимий',
            'статус_розвʼязання':'SOURCE_CONFLICT_RESOLVED',
            'впевненість_розвʼязання':'RESOLVED_HIGH_CONFIDENCE','підстави':['existing evidence'],
            'дата_сівби_заявлена':'2024-08-02','дата_збирання_заявлена':'2025-09-26',
            'дата_збирання_вжита':'2025-08-13','природа_дати_збирання':'INFERRED_DATE',
            'урожай_т_га':2.4}
        (self.root/'_F5').mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def read(self, records=None):
        if records is not None:
            (self.root/'_F5'/'звірка.json').write_text(json.dumps(records,ensure_ascii=False),'utf8')
        return S.прочитати(self.root,'SYNTHETIC',y0=SimpleNamespace(factual_status=lambda r:('COMPLETED',None)))

    def test_existing_resolution_preserves_raw_and_invalidates_old_weather_and_snapshot(self):
        old=self.read()
        new=self.read([self.resolved])
        self.assertEqual(new.рядки[0]['crop'],'Ріпак озимий')
        self.assertEqual(new.сирі_рядки[1]['культура'],'Соя')
        self.assertEqual(new.сирі_рядки[1]['дата_збирання'],'2025-09-26')
        self.assertEqual(new.погода,{})
        self.assertNotEqual(old.знімок,new.знімок)
        self.assertEqual(new.ознаки_сезонів[('TEST_FIELD',2025)]['норма_висіву'],600)
        self.assertIsNone(old.ознаки_сезонів[('TEST_FIELD',2025)]['норма_висіву'])
        self.assertEqual(json.loads((self.root/'_АІК_база/проміжне/yields_all.json').read_text('utf8')),self.history)
        d=D.Дані(old,журнал={('TEST_FIELD',2025):self.operation[0]})
        self.assertNotIn('норма_висіву',d.операція('TEST_FIELD',2025))

    def test_stale_duplicate_and_other_field_resolution_are_rejected(self):
        for records in ([dict(self.resolved, урожай_т_га=9)], [self.resolved,self.resolved],
                        [dict(self.resolved, поле='OTHER_FIELD')]):
            self.assertEqual(self.read(records).рядки[0]['crop'],'Соя')

if __name__=='__main__':
    unittest.main()
