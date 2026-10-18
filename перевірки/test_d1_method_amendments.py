"""DEC-040/041: meaningful controls for M02, M03, M04. Synthetic only."""
from copy import deepcopy
from decimal import Decimal
import unittest
from unittest.mock import patch
from app.core.напрями import гібрид_d1 as D, норма_майбутнє as F
from app.core.напрями import неповні_умови as P, норма_відгук as R, норма_контекст as C
from app.core.напрями import генотип_гроші as M, гроші as G
from перевірки.d1_контекст_норми import fixture as rate_context
from перевірки.test_d1_genotype_future import fixture as genotype_fixture

CROPS=['Кукурудза на зерно','Соняшник','Пшениця озима','Ріпак озимий','Жито озиме','Соя','Горох','Гречка']

def rate_fixture(ratio=1.1, baseline=6, crop='Кукурудза на зерно'):
    t,c,_=genotype_fixture(crop=crop,baseline=baseline)
    own=rate_context(recorded=64,low_yields=(10,10,10),high_yields=(10*ratio,)*3)
    c.update(own)
    c['future_target']=t
    for p in c['peers']: p['crop']=crop
    return t,c,D.майбутнє_власне_порівняння_норми(t,c)

def qualified_future_for_matrix(source, baseline=10):
    # Legacy 2x2 isolation tests now explicitly supply an admissible future
    # source and independent baseline. A bare ratio is no longer sufficient.
    ratio=(source or {}).get('ratio_alternative_over_recorded')
    if ratio is None: return None
    t,c,e=rate_fixture(ratio,baseline)
    return F.evaluate(t,c,e)

def price(crop='Кукурудза на зерно', value='1000.00'):
    return {'crop':crop,'eligible':True,'price_uah_t':value,'state':'VALUED',
            'as_of_date':'2026-10-15','vat_status':'EX_VAT','farm_id':'SYNTHETIC'}

def partial_fixture(groups=('Слабкий','Середній'),rate=70000):
    _,ctx,_=rate_fixture()
    matrix=ctx['owner_matrix_v2']
    axes={'field_group':None,'weather_or_emergence_context':'Сухий','rainfed':True,'row_spacing_cm':70}
    matrix.update(matrix_crop='Кукурудза',past_axes=axes,future_axes=deepcopy(axes),
                  field_grouping={'possible_groups':list(groups)})
    return matrix,{'values':[rate]*3,'modelled':False}

class FutureRate(unittest.TestCase):
    def test_all_crops_and_source_provenance(self):
        for crop in CROPS:
            t,c,e=rate_fixture(crop=crop)
            r=F.evaluate(t,c,e)
            self.assertEqual(r['state'],F.ESTIMATED,(crop,e))
            self.assertEqual(r['signed_t_ha'],.6)
            self.assertEqual(len(r['comparison_records']),6)
            self.assertEqual(r['evidence_strength'],'LOW')
            self.assertIsNone(r['signed_uah_per_ha'])

    def test_past_actual_does_not_move_future_but_independent_baseline_does(self):
        t,c,e=rate_fixture()
        for actual in (3,6,300):
            r=D.майбутнє_походження(e,{'actual_yield_t_ha':actual},c,price())
            self.assertEqual(r['signed_conditional_delta_y'],.6)
        c['owner_matrix_v2']['future_yield_baseline']['yield_t_ha']=9
        self.assertEqual(F.evaluate(t,c,e)['signed_t_ha'],.9)

    def test_sign_zero_absence_and_generic_matrix_agree(self):
        for ratio,expected in [(1.1,.6),(.9,-.6),(1,0),(0,-6)]:
            t,c,e=rate_fixture(ratio)
            f=F.evaluate(t,c,e)
            matrix=D.дві_на_дві({'local_match':{},'transfer_match':{}},{'actual_yield_t_ha':99},c,price(),{}, {},internal_future=f)
            self.assertEqual(matrix['future'][D.ВНУТРІШНІЙ]['signed_t_ha'],expected)
            self.assertEqual(F.as_scenario(f,t)['conditional_delta_y'],expected)
            self.assertEqual(F.as_scenario(f,t)['action_id'],'action.adjust_seeding_rate')
            self.assertIsNone(matrix['future'][D.ВНУТРІШНІЙ]['signed_uah_per_ha'])
            self.assertIsNone(matrix['past'][D.ВНУТРІШНІЙ]['signed_t_ha'])
        t,c,e=rate_fixture();c['owner_matrix_v2'].pop('future_yield_baseline')
        self.assertIsNone(F.evaluate(t,c,e)['signed_t_ha'])

    def test_no_future_leakage_foreign_crop_duplicate_or_target_in_source(self):
        for key,value in [('field','target'),('season',2026),('crop','FOREIGN')]:
            t,c,e=rate_fixture();e['comparison_records'][0][key]=value
            self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_RATE_FUTURE_EVIDENCE_INVALID')
        t,c,e=rate_fixture();e['comparison_records'].append(e['comparison_records'][0])
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_RATE_FUTURE_EVIDENCE_INVALID')
        t,c,e=rate_fixture();c['owner_matrix_v2']['future_yield_baseline']['source_seasons'].append(2026)
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_RATE_FUTURE_BASELINE_UNAVAILABLE')
        t,c,e=rate_fixture();c['owner_matrix_v2']['phase_weather']['future']['candidate_periods'][0]['last_year']=2025
        self.assertEqual(F.evaluate(t,c,e)['state'],'INTERNAL_RATE_FUTURE_CONTEXT_UNAVAILABLE')

    def test_latest_valid_cohort_is_not_largest_gain(self):
        t,c,e=rate_fixture(.9)
        c['peers'] += [dict(p,season=2024,yield_c_ha=200 if p['rate_raw'].startswith(('78','82','86')) else 100) for p in c['peers']]
        self.assertEqual(F.evaluate(t,c,D.майбутнє_власне_порівняння_норми(t,c))['signed_t_ha'],-.6)
        c['peers']=[p for p in c['peers'] if p['season']==2024]
        c['peers'] += [dict(c['peers'][0],field='target',yield_c_ha=99999),dict(c['peers'][0],season=2026,yield_c_ha=99999)]
        r=F.evaluate(t,c,D.майбутнє_власне_порівняння_норми(t,c))
        self.assertEqual(r['source_season'],2024)
        self.assertEqual(r['signed_t_ha'],6)

    def test_past_target_weather_not_future_weather_and_source_overlap_still_required(self):
        t,c,e=rate_fixture();c['seasonal_climate']['precipitation_mm']=99999
        self.assertEqual(F.evaluate(t,c,D.майбутнє_власне_порівняння_норми(t,c))['signed_t_ha'],.6)
        for p in c['peers'][3:]:p['seasonal_climate']['precipitation_mm']=100
        self.assertIsNone(F.evaluate(t,c,D.майбутнє_власне_порівняння_норми(t,c))['signed_t_ha'])

    def test_invalid_numbers_baseline_and_input_immutability(self):
        for bad in (None,False,True,-1,float('nan'),float('inf')):
            t,c,e=rate_fixture(baseline=bad)
            self.assertIsNone(F.evaluate(t,c,e)['signed_t_ha'])
        t,c,e=rate_fixture();before=deepcopy((t,c,e));F.evaluate(t,c,e)
        self.assertEqual((t,c,e),before)

class PartialContext(unittest.TestCase):
    def test_every_known_matrix_row_keeps_canonical_selection_and_numbers(self):
        crops=set()
        for row in R.пакет_v2()[0]['matrix_cells']:
            crops.add(row['crop'])
            axes=dict(row,row_spacing_cm=row['row_spacing_min_cm'],rainfed=True,
                      adequate_emergence_moisture=True,favourable_phase_rain=True,maturity_resource_sufficient=True)
            matrix={'past_axes':axes}
            cases,domains,total,error=P.variants(row['crop'],matrix,'past')
            self.assertEqual(total,1,row['rule_id'])
            self.assertFalse(domains)
            self.assertEqual(cases[0]['rule_id'],C.select_cell(row['crop'],axes)[0])
        self.assertEqual(len(crops),8)

    def test_full_range_no_midpoint_all_sources_and_two_temporal_scales(self):
        m,n=partial_fixture();before=deepcopy(m)
        past=P.evaluate('Кукурудза',m,'past',n,10,price())
        future=P.evaluate('Кукурудза',m,'future',n,10,price())
        self.assertEqual(past['state'],'CONTEXT_COMMON_RANGE')
        self.assertEqual(past['variant_count'],2)
        self.assertTrue(past['all_admissible_variants_evaluated'])
        self.assertIsNone(past['central_estimate'])
        lo,hi=past['loss_percent_range'].values()
        self.assertAlmostEqual(past['signed_t_ha_range']['min'],-10*hi/(100-hi))
        self.assertAlmostEqual(future['signed_t_ha_range']['max'],6*hi/(100-hi))
        valuation=past['conditional_money_valuation']
        self.assertIsNone(valuation['signed_uah_per_ha'])
        self.assertLess(Decimal(valuation['signed_low_uah_per_ha']),0)
        self.assertEqual(m,before)

    def test_disagreement_has_no_common_number_and_refinement_narrows(self):
        m,n=partial_fixture(rate=57000)
        r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'CONTEXT_SCENARIOS_DISAGREE')
        self.assertIsNone(r['signed_t_ha_range'])
        m['past_axes']['field_group']='Слабкий'
        refined=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(refined['variant_count'],1)
        self.assertEqual(refined['state'],'CONTEXT_COMMON_DIRECTION_ONLY')
        self.assertIsNone(refined['loss_percent_range'])

    def test_unsupported_variant_is_never_dropped(self):
        m,n=partial_fixture(rate=85000)
        real=R._інтервал_v2
        calls=[]
        def one_unsupported(rule,count):
            calls.append(rule)
            return real(rule,count) if len(calls)==1 else {'state':'NO_RESPONSE_PROFILE','loss_percent':None}
        with patch.object(R,'_інтервал_v2',side_effect=one_unsupported):
            r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'CONTEXT_SCENARIOS_INCOMPLETE')
        self.assertEqual(len(r['scenarios']),2)
        self.assertIsNone(r['loss_percent_range'])
        self.assertIsNone(r['signed_t_ha_range'])

    def test_capped_partial_context_retains_all_scenarios_without_inventing_centre(self):
        m,n=partial_fixture(rate=85000)
        r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'CONTEXT_COMMON_RANGE')
        self.assertEqual(len(r['scenarios']),2)
        self.assertIsNone(r['central_estimate'])
        self.assertTrue(any(x['assessment'].get('response_extension') for x in r['scenarios']))

    def test_unknown_type_retains_unsupported_population_rape(self):
        rows=R.пакет_v2()[0]['matrix_cells']
        pop=next(r for r in rows if r['crop']=='Ріпак озимий' and r['physical_sown_seeds_min_ha'] is None)
        axes=dict(pop,genotype_subtype=None)
        m={'past_axes':axes}
        r=P.evaluate('Ріпак озимий',m,'past',{'values':[600000]*3,'modelled':False},3,price('Ріпак озимий'))
        self.assertEqual(r['variant_count'],2)
        self.assertEqual(r['state'],'CONTEXT_SCENARIOS_INCOMPLETE')
        self.assertTrue(any(x['rule_id'] is None for x in r['scenarios']))

    def test_unknown_continuous_spacing_and_rainfed_are_not_invented(self):
        m,n=partial_fixture();m['past_axes']['rainfed']=None
        r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'CONTEXT_SCENARIOS_INCOMPLETE')
        self.assertTrue(all(x['axes']['rainfed'] is None for x in r['scenarios']))
        self.assertIn('водний режим',r['clarifications'])
        row=next(x for x in R.пакет_v2()[0]['matrix_cells'] if x['crop']=='Горох')
        cases,_,_,_=P.variants('Горох',{'past_axes':dict(row,row_spacing_cm=None)},'past')
        self.assertIsNone(cases[0]['rule_id'])

    def test_computation_budget_and_missing_baseline_are_explicit(self):
        m,n=partial_fixture()
        with patch.object(P,'MAX_VARIANTS',1):
            r=P.evaluate('Кукурудза',m,'past',n,10,price())
        self.assertEqual(r['state'],'VARIANT_BUDGET_EXCEEDED')
        self.assertEqual(r['evaluated_count'],0)
        m['future_yield_baseline']['source_seasons']=[2026]
        r=P.evaluate('Кукурудза',m,'future',n,10,price())
        self.assertIsNotNone(r['loss_percent_range'])
        self.assertIsNone(r['signed_t_ha_range'])

    def test_weather_disagreement_and_unknown_candidate_are_preserved(self):
        m,n=partial_fixture();m['future_axes']['weather_or_emergence_context']=None
        m['phase_weather']['future']['candidate_periods']=[{'class':'Сухий'},{'class':'Вологий'}]
        cases,domains,count,_=P.variants('Кукурудза',m,'future')
        self.assertEqual(count,4)
        self.assertEqual(set(domains['weather_or_emergence_context']),{'Сухий','Вологий'})
        m['phase_weather']['future']['candidate_periods'].append({'class':None})
        self.assertEqual(P.variants('Кукурудза',m,'future')[2],6)

    def test_known_moisture_facts_are_not_overwritten_by_unknown_label(self):
        row=next(x for x in R.пакет_v2()[0]['matrix_cells'] if x['crop']=='Соя' and x['sowing_stage']=='Пізній')
        axes=dict(row,weather_or_emergence_context=None,dry_start=True,adequate_emergence_moisture=False,row_spacing_cm=25)
        cases,domains,total,_=P.variants('Соя',{'past_axes':axes},'past')
        self.assertTrue(cases)
        self.assertTrue(all(x['axes']['dry_start'] is True and x['axes']['adequate_emergence_moisture'] is False for x in cases))
        self.assertEqual(domains['weather_or_emergence_context'],['Сухий старт'])

    def test_same_crop_price_only_for_partial_ranges(self):
        m,n=partial_fixture()
        r=P.evaluate('Кукурудза',m,'past',n,10,price('Горох'))
        self.assertIsNotNone(r['signed_t_ha_range'])
        self.assertIsNone(r['conditional_money_valuation']['signed_low_uah_per_ha'])

class GenotypeMoney(unittest.TestCase):
    def test_both_horizons_signs_zero_and_strict_ledgers_stay_empty(self):
        for crop in CROPS:
            for value in (-.6,0,.6):
                matrix={pole:{D.ВНУТРІШНІЙ:{'signed_t_ha':value,'signed_uah_per_ha':None}} for pole in ('past','future')}
                before=deepcopy(matrix)
                r=M.attach(matrix,price(crop),crop)
                for pole in ('past','future'):
                    cell=r[pole][D.ВНУТРІШНІЙ]
                    m=cell['conditional_money_valuation']
                    self.assertEqual(Decimal(m['signed_uah_per_ha']),Decimal(str(value))*1000)
                    self.assertEqual(m['label_uk'],'Умовна вартість різниці врожаю')
                    for flag in ('is_a_p2_booking','is_canonical_envelope_money','is_net_profit','summable_with_any_other_stream','additive_with_rate'):
                        self.assertFalse(m[flag])
                    self.assertIsNone(cell['signed_uah_per_ha'])
                self.assertEqual(matrix,before)

    def test_absence_bad_price_other_crop_and_demonstration_cannot_get_money(self):
        for value,gate in [(None,price()),(.6,price('Горох'))]+[(.6,price(value=v)) for v in (None,True,-1,0,'nan','inf')]:
            cell=M.attach({'past':{D.ВНУТРІШНІЙ:{'signed_t_ha':value}}},gate,'Кукурудза на зерно')['past'][D.ВНУТРІШНІЙ]
            self.assertIsNone(cell['conditional_money_valuation']['signed_uah_per_ha'])
            self.assertTrue(cell['conditional_money_valuation']['money_withheld_because'])
        for origin in (D.ВНУТРІШНІЙ,D.ЗОВНІШНІЙ):
            r=M.attach({'future':{origin:{'signed_t_ha':1,'is_a_declared_test_or_future_example':True}}},price(),'Кукурудза на зерно')
            self.assertIsNone(r['future'][origin]['conditional_money_valuation']['signed_uah_per_ha'])

    def test_separate_coverage_counts_channels_and_real_zero_once(self):
        from app.core.напрями import екран_03 as E
        direction={'component_assessments':{
            'genotype_bipolar_2x2':{'past':{D.ВНУТРІШНІЙ:{'conditional_money_valuation':{'signed_uah_per_ha':'0.00'}}}},
            'rate_expert_response':{'past_money_valuation':{'signed_uah_per_ha':'10'},
                'context_scenarios':{'future':{'conditional_money_valuation':{
                    'signed_uah_per_ha':None,'signed_low_uah_per_ha':'0','signed_high_uah_per_ha':'100'}}}}}}
        result=E._покриття_чисел([direction])
        self.assertEqual(result['d1_low_past_money'],1)
        self.assertEqual(result['d1_genotype_past_money'],1)
        self.assertEqual(result['d1_context_future_money'],1)
        self.assertEqual(result['conditional_scenarios_valued'],0)

    def test_ranges_exact_cents_and_range_only_has_no_invented_center(self):
        m=G.умовна_вартість(-.123456,-.2,-.1,price(value='999.99'),stream=M.STREAM)
        self.assertEqual(m['signed_uah_per_ha'],'-123.45')
        self.assertEqual(m['signed_low_uah_per_ha'],'-200.00')
        self.assertEqual(m['signed_high_uah_per_ha'],'-100.00')
        m=G.умовна_вартість(None,-.2,0,price(),stream='RANGE',allow_range_only=True)
        self.assertIsNone(m['signed_uah_per_ha'])
        self.assertEqual(m['signed_high_uah_per_ha'],'0.00')
        self.assertIsNotNone(G.умовна_вартість(None,-.2,0,price(),stream='RANGE')['money_withheld_because'])
        self.assertIsNotNone(G.умовна_вартість(None,1,-1,price(),stream='RANGE',allow_range_only=True)['money_withheld_because'])

if __name__=='__main__':unittest.main()
