"""Approved synthetic weather -> current product evaluator -> price -> projection."""
import copy
import json
import statistics
import unittest
from datetime import date, timedelta
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app.core.напрями.розрахунок_сівби import Evaluator, FrozenWeatherYear
from app.core.напрями import локальна_сівба as local
from app.core.напрями import профіль_сівби as profiles, зведення_сівби as assembly
from app.core.напрями import проєкція_сівби as projection


class NumericPipelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine=Evaluator()
        source=json.loads((Path(__file__).parent/'fixtures/d2_r2_3/synthetic_weather.json').read_text(encoding='utf-8'))
        assert source['synthetic'] and source['not_AgroInvest']
        cls.weather={int(k):v for k,v in source['years'].items()}

    def block(self,crop):
        return {'context':{'farm_id':'SYNTH','canonical_field_id':'SYNTH_TARGET','crop':crop,
            'harvest_season':2017,'sowing_event_id':'SYNTH_EVENT'},'J':{},
            'cells':{k:{'blockers':[]} for k in projection.КЛІТИНКИ}}

    def price(self,crop):
        return {'eligible':True,'price_uah_t':'8000','farm':'SYNTH','crop':crop,
                'as_of_date':'2017-01-01','vat_status':'EX_VAT'}

    def test_soy_calendar_judgement_survives_missing_weather(self):
        data=SimpleNamespace(реєстр={'target':{}},добові_ряди={},знімок='synthetic',d2_cache={})
        target={'field':'target','crop':'Соя','season':2025}
        for day,expected in (('2025-05-10',('UNKNOWN','UNKNOWN')),
                             ('2025-05-11',('OUTSIDE','YES'))):
            with self.subTest(day=day):
                block=self.block('Соя');block['chain']={}
                event={'target_event':{'d2_event_role':'TERMINAL_COMPLETED'},
                       'factual_single_day':day}
                with patch.object(assembly.ПОГ,'ряд_поля',return_value={'series':None}), \
                     patch.object(assembly.ПОГ,'числові_роки',return_value={}):
                    assembly._підключити_числа(block,target,data,event,daily={})
                self.assertEqual((block['J']['class'],block['J']['penalty_flag']),expected)
                self.assertEqual(block['cells']['S_external']['state'],'NOT_EVALUATED')
                self.assertTrue(projection.перевірити_приватність(projection.проєкція(block))['passed'])

    def test_all_eight_crops_both_sides_reach_money_with_ratio_sign(self):
        for crop,id_ in profiles.CROP_IDS.items():
            h=self.engine.horizon(id_,self.weather,'2017-01-01','MEDIUM')
            for side,index,offset in (('early',0,-7),('late',3,7)):
                with self.subTest(crop=id_,side=side):
                    day=(self.engine.actual_day(h['bounds'][index],2017)+timedelta(days=offset)).isoformat()
                    cls=self.engine.classify(id_,day,h['bounds'],calendar_rule=True)
                    block=self.block(crop)
                    assembly._external_s(block,crop,id_,self.engine,self.weather,'MEDIUM',day,h,cls,
                        {'recorded_yield_c_ha':60.,'d2_event_role':'TERMINAL_COMPLETED'},self.price(crop))
                    cell=block['cells']['S_external']
                    reference=self.engine.admitted_boundary(id_,side,h['bounds'],2017)
                    qa=self.engine.q(id_,day,h['bounds'],calendar_rule=True)
                    qb=self.engine.q(id_,reference,h['bounds'],calendar_rule=True)
                    expected=self.engine.S_relative(6,qa,qb)
                    self.assertAlmostEqual(cell['value_t_ha'],expected)
                    self.assertAlmostEqual(cell['value_uah_per_ha'],round(expected*8000,2))
                    self.assertLess(cell['value_uah_per_ha'],0)
                    public=projection.проєкція(block)
                    self.assertTrue(projection.перевірити_приватність(public)['passed'])
                    self.assertNotIn('candidate_windows',json.dumps(public))

    def history(self,crop):
        return [{'crop':crop,'completed':True,'event_id':'hist'+str(y),'field_id':'target',
            'harvest_year':y,'sowing_year':y,'yield_t_ha':float(y-2000),
            'available_at':str(y)+'-12-31','target_field':True,'sowing_date':None}
            for y in range(2001,2017)]

    def test_all_eight_future_scenarios_use_complete_years_and_independent_base(self):
        for id_ in profiles.CROP_IDS.values():
            with self.subTest(crop=id_):
                hist=self.history(id_)
                bf=self.engine.BF(hist,id_,'2017-01-01','target_event','target')
                h=self.engine.horizon(id_,self.weather,'2017-01-01','MEDIUM')
                result=self.engine.future_replay(id_,self.weather,h['years'],hist,bf,'MEDIUM',
                    train_cutoff='2017-01-01',mode='CURRENT_POLICY_SCENARIO')
                self.assertEqual([r['year'] for r in result['rows']],h['years'])
                expected=bf['central']*statistics.mean(r['profiles']['central']['q1']-r['profiles']['central']['q0'] for r in result['rows'])
                self.assertAlmostEqual(result['F'],expected)
                self.assertAlmostEqual(sum(result['weights']),1)
                self.assertLessEqual(result['F_min'],result['F'])
                self.assertGreaterEqual(result['F_max'],result['F'])
                self.assertFalse(result['is_independent_policy_validation'])
                self.assertFalse(result['is_forecast'])

    def test_rolling_validation_rebuilds_each_years_scale_before_test(self):
        hist=self.history('MAIZE')
        result=self.engine.future_replay('MAIZE',self.weather,[2014,2015,2016],hist,None,'MEDIUM',
            mode='ROLLING_VALIDATION',field_id='target',exclude_event='target_event')
        self.assertTrue(result['is_independent_policy_validation'])
        for row in result['rows']:
            self.assertTrue(all(y<row['year'] for y in row['training_years']))
            ids=set(row['BF']['event_ids'])
            self.assertTrue(all(h['available_at']<str(row['year'])+'-01-01' for h in hist if h['event_id'] in ids))
        self.assertNotEqual(result['rows'][0]['BF']['central'],result['rows'][-1]['BF']['central'])

    def test_broken_scenario_is_not_dropped_and_weights_not_renormalized(self):
        bad=copy.deepcopy(self.weather);bad[2015]=[]
        hist=self.history('MAIZE');bf=self.engine.BF(hist,'MAIZE','2017-01-01','target_event','target')
        with self.assertRaises(ValueError):
            self.engine.future_replay('MAIZE',bad,[2014,2015,2016],hist,bf,'MEDIUM',
                train_cutoff='2017-01-01',mode='CURRENT_POLICY_SCENARIO')

    def test_target_and_future_records_cannot_supply_bf(self):
        rows=[{'crop':'SOY','completed':True,'event_id':'excluded','field_id':'target',
            'harvest_year':2016,'yield_t_ha':1000.,'available_at':'2016-12-31'},
            {'crop':'SOY','completed':True,'event_id':'later','field_id':'target',
            'harvest_year':2017,'yield_t_ha':1000.,'available_at':'2017-12-31'}]
        with self.assertRaisesRegex(ValueError,'NO_INDEPENDENT_BF_SCALE'):
            self.engine.BF(rows,'SOY','2017-01-01','excluded','target')

    def test_missing_price_and_other_crop_do_not_erase_physics(self):
        for gate in ({},self.price('Горох')):
            c=assembly._valued_cell('Соя','S',(-.1,-.2,0),gate,'MATCHED_LOCAL_DATE_GROUPS')
            self.assertEqual(c['value_t_ha'],-.1)
            self.assertIsNone(c['value_uah_per_ha'])

    def test_confirmed_area_only_scales_money_not_physics(self):
        values=(-.1,-.2,0.)
        base=assembly._valued_cell('Соя','S',values,self.price('Соя'),'MATCHED_LOCAL_DATE_GROUPS')
        area={'ha':40,'source':'synthetic event record','confirmed_by':'synthetic owner','as_of':'2017-01-01'}
        valued=assembly._valued_cell('Соя','S',values,self.price('Соя'),'MATCHED_LOCAL_DATE_GROUPS',area)
        self.assertEqual(base['value_t_ha'],valued['value_t_ha'])
        self.assertEqual(base['value_uah_per_ha'],valued['value_uah_per_ha'])
        self.assertIsNone(base['value_uah_for_event'])
        self.assertEqual(valued['value_uah_for_event'],-32000.)

    def test_all_24_original_arithmetic_vectors_through_product_functions(self):
        # G01/G02 replace old climatic anchors. Fixed A/B/outcome bounds here
        # deliberately test the unchanged response/scale/money arithmetic.
        vectors=json.loads((Path(__file__).parent/'fixtures/d2_r2_3/numeric_vectors.json').read_text('utf8'))
        self.assertEqual(len(vectors),24)
        for v in vectors:
            with self.subTest(vector=v['id']):
                expected=v['output']; crop=next(k for k,x in profiles.CROP_IDS.items() if x==v['crop'])
                if v['case'].startswith('S_'):
                    values=[]
                    for row in expected['detail']:
                        qa=self.engine.q(v['crop'],v['A'],v['bounds'],row['severity'])
                        qb=self.engine.q(v['crop'],v['B'],v['bounds'],row['severity'])
                        self.assertAlmostEqual(qa,row['qA']);self.assertAlmostEqual(qb,row['qB'])
                        value=self.engine.S_relative(v['Yobs'],qa,qb)
                        self.assertAlmostEqual(value,row['S']);values.append(value)
                    result=(values[1],min(values),max(values)); pathway='S'
                else:
                    bf=self.engine.BF(v['yield_history'],v['crop'],v['cutoff'],
                        v['excluded_target_event_id'],v['yield_history'][0]['field_id'])
                    for key in ('central','min','max'):self.assertAlmostEqual(bf[key],v['BF'][key])
                    rows=[]
                    for source in expected['rows']:
                        values={}
                        for severity, wanted in source['profiles'].items():
                            q0=self.engine.q(v['crop'],source['pi0_date'],source['outcome_bounds'],severity)
                            q1=self.engine.q(v['crop'],source['pi1_date'],source['outcome_bounds'],severity)
                            self.assertAlmostEqual(q0,wanted['q0']);self.assertAlmostEqual(q1,wanted['q1'])
                            values[severity]={'q0':q0,'q1':q1,'delta_q':q1-q0}
                        rows.append({'profiles':values,'BF':bf})
                    f=self.engine.aggregate_future(rows,bf,'CURRENT_POLICY_SCENARIO')
                    result=(f['F'],f['F_min'],f['F_max']);pathway='F'
                for actual,key in zip(result,(pathway,pathway+'_min',pathway+'_max')):
                    self.assertAlmostEqual(actual,expected[key])
                gate=dict(self.price(crop),price_uah_t=str(v['P']))
                area={'ha':v['area_ha'],'source':'synthetic vector','confirmed_by':'fixture','as_of':'2011-01-01'}
                money=assembly._valued_cell(crop,pathway,result,gate,'SYNTHETIC_REFERENCE',area)
                self.assertAlmostEqual(money['value_uah_per_ha'],round(expected['uah_ha_central'],2))
                self.assertAlmostEqual(money['value_uah_for_event'],round(expected['uah_event_central'],2))
                self.assertAlmostEqual(money['low'],round(expected['uah_ha_min'],2))
                self.assertAlmostEqual(money['high'],round(expected['uah_ha_max'],2))

    def test_weather_cache_tracks_contents_and_does_not_share_mutable_outputs(self):
        rows=copy.deepcopy(self.weather[2016]); frozen=FrozenWeatherYear(rows)
        identity=self.engine.weather_identity(rows)
        self.assertEqual(identity,self.engine.weather_identity(frozen))
        rows[0]['tmean']=123
        self.assertNotEqual(identity,self.engine.weather_identity(rows))
        self.assertEqual(identity,self.engine.weather_identity(frozen))
        with self.assertRaises(TypeError):frozen[0]['tmean']=123
        first=self.engine.year_window('MAIZE',frozen,'MEDIUM')
        expected=copy.deepcopy(first);first['bounds'][0]=-1000
        self.assertEqual(self.engine.year_window('MAIZE',frozen,'MEDIUM'),expected)
        h=self.engine.horizon('MAIZE',self.weather,'2017-01-01','MEDIUM')
        h['bounds'][0]=-1000
        self.assertGreater(self.engine.horizon('MAIZE',self.weather,'2017-01-01','MEDIUM')['bounds'][0],0)

    def test_named_absence_clears_every_previous_amount_and_range(self):
        block=self.block('Соя');block['cells']['S_external']=assembly._valued_cell(
            'Соя','S',(-.1,-.2,0),self.price('Соя'),'SYNTHETIC_REFERENCE')
        assembly._numeric_absence(block,'S_external','NO_FACTUAL_DATE')
        for key in ('value_t_ha','value_uah_per_ha','value_uah_for_event',
                    'low','central','high','physical_low_t_ha','physical_high_t_ha'):
            self.assertIsNone(block['cells']['S_external'][key])

    def test_unfinished_target_cannot_open_local_or_external_numeric_paths(self):
        block=self.block('Соя')
        assembly._підключити_числа(block,{'crop':'Соя','field':'SYNTH','season':2017},None,
            {'target_event':{'d2_event_role':'UNFINISHED','recorded_yield_c_ha':60},
             'factual_single_day':'2017-05-01'})
        self.assertEqual(block['J']['class'],'UNKNOWN')
        for cell in block['cells'].values():
            self.assertEqual(cell['reason'],'NO_ADMITTED_TERMINAL_EVENT')
            self.assertIsNone(cell['value_t_ha'])

    def test_E09_full_reseeding_without_documented_link_blocks_only_dependent_numbers(self):
        from перевірки import test_подія_сівби as fixture
        from app.core.напрями import подія_сівби as events
        crop = 'Соя'
        harvest = fixture._рядок(рік=2017, культура=crop, збирання='2017-10-01')
        class AssessmentDate(date):
            @classmethod
            def today(cls):
                return cls(2017, 12, 31)
        # Synthetic full reseeding: first sowing failed, second produced the
        # final harvest. The source schema has no documented parent/harvest
        # link or operation area, so row order cannot establish that chain.
        journals = [fixture._журнал(рік=2017, культура=crop, дата='2017-05-01'),
                    fixture._журнал(рік=2017, культура=crop, дата='2017-06-01')]
        results = []
        for ordered in (journals, list(reversed(journals))):
            data = fixture._дані([harvest], ordered)
            event = events.для_цілі(fixture.ПОЛЕ, crop, 2017, data)
            actual = event['target_event']
            self.assertEqual(actual['date_link']['link_state'], 'AMBIGUOUS_DUPLICATE_JOURNAL_KEY')
            self.assertIsNone(event['factual_single_day'])
            self.assertIsNone(actual['sowing_year'])
            self.assertEqual(actual['area']['registry_contour_ha'], 40)
            self.assertIsNone(actual['area']['event_area_ha'])
            block = self.block(crop)
            block['chain'] = {}
            block['context']['sowing_event_id'] = event['address']['sowing_event_id']
            # Only independent historical inputs are supplied. F's actual
            # numeric evaluator and the money service remain unmocked.
            with patch.object(assembly, 'date', AssessmentDate), \
                 patch.object(assembly.ПОГ, 'ряд_поля', return_value={'series': []}), \
                 patch.object(assembly.ПОГ, 'числові_роки', return_value=self.weather), \
                 patch.object(assembly, '_history_rows', return_value=[dict(r, field_id=fixture.ПОЛЕ) for r in self.history('SOY')]), \
                 patch.object(type(data), 'ворота_ціни', return_value=self.price(crop)), \
                 patch.object(local, 'candidates', side_effect=ValueError('INSUFFICIENT_INDEPENDENT_PEERS')):
                assembly._підключити_числа(block, {'field':fixture.ПОЛЕ,'crop':crop,'season':2017}, data, event)
            self.assertEqual(block['J']['class'], 'UNKNOWN')
            for key in ('S_local', 'S_external'):
                self.assertEqual(block['cells'][key]['reason'], 'BLOCKED_LINK')
                self.assertIsNone(block['cells'][key]['value_t_ha'])
                self.assertIsNone(block['cells'][key]['value_uah_per_ha'])
            self.assertEqual(block['cells']['F_local']['reason'], 'INSUFFICIENT_INDEPENDENT_PEERS')
            future = block['cells']['F_external']
            # DEC-054/057 (20.10.2026): soybean F is searched inside the
            # owner's technological window 20.04–10.05, so a feasible policy
            # day exists and F carries a number. F is about the future
            # policy, never about the ambiguous reseeding link — which still
            # blocks only the dependent historical cells above.
            self.assertIsNone(future['reason'])
            self.assertIsNotNone(future['value_t_ha'])
            results.append(block['cells'])
        self.assertEqual(results[0], results[1], 'Journal order cannot invent chronology or money')

    def test_bf_peer_match_requires_known_same_station_and_prior_soil(self):
        features={'a':{'state_as_of_year':2010,'USDA_texture':'Loam'},
                  'b':{'state_as_of_year':2010,'USDA_texture':'Loam'}}
        data=SimpleNamespace(реєстр={'a':{'метеоточка_id':'S'},'b':{'метеоточка_id':'S'}},ознаки=lambda f:features[f])
        self.assertTrue(local.scale_context_matches(data,'a','b',2016,'2017-01-01'))
        features['b']['state_as_of_year']=2018
        self.assertFalse(local.scale_context_matches(data,'a','b',2016,'2017-01-01'))
        features['b']['state_as_of_year']=2010;features['b']['USDA_texture']=None
        self.assertFalse(local.scale_context_matches(data,'a','b',2016,'2017-01-01'))

    def test_interval_checks_every_day_without_inventing_a_central_value(self):
        # Isolate the interval adapter; the daily evaluator is covered above.
        block=self.block('Соя');seen=[]
        event={'factual_interval':{'from':'2017-05-01','to':'2017-05-03'},'target_event':{}}
        def external(current,*args):
            day=args[5];seen.append(day)
            v=-float(day[-2:])/10
            current['cells']['S_external']=assembly._valued_cell('Соя','S',(v,2*v,0),self.price('Соя'),'SYNTHETIC_REFERENCE')
        with patch.object(self.engine,'horizon',return_value={'bounds':[100,110,120,130]}), \
             patch.object(self.engine,'classify',return_value={'state':'EARLY','penalty':True}), \
             patch.object(assembly,'_external_s',side_effect=external), \
             patch.object(local,'candidates',side_effect=ValueError('INSUFFICIENT_INDEPENDENT_PEERS')):
            assembly._interval_s(block,'Соя','SOY',self.engine,{},'MEDIUM',{},None,event,self.price('Соя'))
        self.assertEqual(seen,['2017-05-01','2017-05-02','2017-05-03'])
        cell=block['cells']['S_external']
        self.assertIsNone(cell['central']);self.assertIsNone(cell['value_t_ha'])
        self.assertAlmostEqual(cell['physical_low_t_ha'],-.6)
        self.assertEqual(cell['high'],0)
        self.assertEqual(block['J']['class'],'OUTSIDE')

    def test_local_future_curve_requires_two_seasons_and_remains_independent(self):
        peers=[];yields={}
        for year in (2014,2015):
            h=self.engine.horizon('MAIZE',self.weather,str(year)+'-01-01','MEDIUM')
            for label,offset,y in [('ACCEPTABLE',0,6.),('EARLY',-7,5.4)]:
                day=(self.engine.actual_day(h['bounds'][0],year)+timedelta(days=offset)).isoformat()
                for i in range(2):
                    fid=label+str(i);eid=fid+str(year)
                    peers.append({'field_id':fid,'event_id':eid,'crop':'Кукурудза','season':year,
                                  'date':day,'critical_unknowns':set()})
                    yields[eid]=y*10
        def context(field,crop,year,data):
            eid=field+str(year)
            return {'address':{'sowing_event_id':eid},'target_event':{'recorded_yield_c_ha':yields[eid]}}
        with patch.object(local.events,'для_цілі',side_effect=context):
            curve=local.local_curve(self.engine,'MAIZE',self.weather,'MEDIUM',peers,None)
            self.assertEqual(curve['ACCEPTABLE']['central'],1)
            self.assertAlmostEqual(curve['EARLY_1']['central'],.9)
            self.assertEqual(curve['EARLY_1']['seasons'],2)
            with self.assertRaisesRegex(ValueError,'LOCAL_DATE_CLASS_UNSUPPORTED'):
                local.local_curve(self.engine,'MAIZE',self.weather,'MEDIUM',peers[:4],None)

    def test_local_future_uses_its_own_curve_and_reaches_money(self):
        h=self.engine.horizon('MAIZE',self.weather,'2017-01-01','MEDIUM')
        hist=self.history('MAIZE')
        baseline=self.engine.actual_day(h['bounds'][3]+7,2017).strftime('%m-%d')
        for r in hist:r['sowing_date']=str(r['sowing_year'])+'-'+baseline
        bf=self.engine.BF(hist,'MAIZE','2017-01-01','target_event','target')
        labels=['CORE','ACCEPTABLE']+[s+'_'+str(i) for s in ('EARLY','LATE') for i in (1,2,3)]
        curve={label:{'central':1.,'min':1.,'max':1.,'seasons':2} for label in labels}
        flat=local.future(self.engine,'MAIZE',self.weather,h,hist,bf,curve,'2017-01-01','MEDIUM')
        self.assertEqual(flat,(0.,0.,0.))
        for label in labels:
            if label.startswith('LATE'):curve[label]={'central':.8,'min':.7,'max':.9,'seasons':2}
        result=local.future(self.engine,'MAIZE',self.weather,h,hist,bf,curve,'2017-01-01','MEDIUM')
        self.assertGreater(result[0],0)
        cell=assembly._valued_cell('Кукурудза на зерно','F',result,self.price('Кукурудза на зерно'),'LOCAL_DATE_RESPONSE_POLICY_SCENARIO')
        self.assertGreater(cell['value_uah_per_ha'],0)
        del curve['LATE_1']
        with self.assertRaisesRegex(ValueError,'LOCAL_DATE_CLASS_UNSUPPORTED'):
            local.future(self.engine,'MAIZE',self.weather,h,hist,bf,curve,'2017-01-01','MEDIUM')


if __name__ == '__main__':
    unittest.main()
