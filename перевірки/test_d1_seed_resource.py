"""Independent seed resource arithmetic and non-interference boundaries."""
import copy
import unittest
from app.core.напрями import норма_відгук as R
from app.core.напрями import наука as N


def context(rule, crop, mass=None, area=10):
    c = {'owner_matrix_v2': {'past_rule_id': rule}, 'farm_id': 'TEST_FARM',
         'field_id': 'TEST_FIELD', 'season': 2025,
         'resource_area': {'value': area, 'source': 'CANONICAL_FIELD_REGISTRY'}}
    if mass:
        c['owner_tsw_assumption'] = {'crop': crop, 'value_g': mass,
            'origin': 'OWNER_APPROVED_FARM_TSW_ASSUMPTION', 'source_locator': 'test owner assumption'}
    return c


def calculate(rule, crop, seeds, mass=None, area=10, extra=None, recorded=None):
    c = context(rule, crop, mass, area)
    if extra:
        c.update(extra)
    count = {'recorded_value': seeds, 'recorded_basis': 'SOWN_SEEDS_PER_HA',
             'values': [seeds]*3, 'modelled': False}
    if recorded:
        count = R._кількість_v2(crop, recorded, c.get('owner_tsw_assumption'))
    return R.ресурсна_втрата_v2(crop, c, count, recorded)


class SeedResource(unittest.TestCase):
    def test_nine_independent_examples_corrected_owner_masses(self):
        cases = [
            ('D1-M-T-MEDIUM','Кукурудза',78300,80000,None,'1346.63','1518.75'),
            ('D1-SU-W-MEDIUM','Соняшник',73700,73700,None,'895.07','895.07'),
            ('D1-SU-T-MEDIUM','Соняшник',73700,73700,None,'960.40','960.40'),
            ('D1-R-F1-EARLY-12P5','Ріпак озимий',634000,634000,None,'848.67','848.67'),
            ('D1-W-LATE-MEDIUM','Пшениця озима',6400000,6980000,40,'780.00','1128.00'),
            ('D1-W-LATE-GOOD','Пшениця озима',6300000,6630000,40,'1080.00','1278.00'),
            ('D1-SY-OPT-T','Соя',882000,909000,220,'3421.44','3635.28'),
            ('D1-SY-LATE-T','Соя',705000,886000,220,'1227.60','2661.12'),
            ('D1-P-TIMELY-N','Горох',292*1e6/170,292*1e6/170,170,'2288.00','2288.00'),
        ]
        for rule,crop,lo,hi,mass,low,high in cases:
            for seeds,expected in ((lo,low),(hi,high)):
                with self.subTest(rule=rule,seeds=seeds):
                    got=calculate(rule,crop,seeds,mass)
                    self.assertEqual(got['loss_uah_ha']['central'],expected)
                    self.assertEqual(got['confidence'],'LOW')
                    self.assertFalse(got['uses_yield_loss_percent'])
                    self.assertFalse(got['changes_y4'])
                    self.assertFalse(got['is_p2_booking'])
                    self.assertFalse(got['is_future_gain'])
                    self.assertFalse(got['summable_with_any_other_stream'])

    def test_beyond_yield_curve_can_have_resource_money(self):
        record={'value':292,'unit_class':N.КГ_ГА}
        c=context('D1-P-TIMELY-N','Горох',170)
        got=R.оцінити_матрицю_v2('Горох',c,record,{'actual_yield_t_ha':4},{})
        self.assertEqual(got['past_assessment']['response_extension']['decision'],'DEC-050')
        self.assertIsNotNone(got['hypothetical_past_delta_t_ha'])
        from unittest.mock import patch
        profile=R.профіль_v2
        with patch.object(R,'профіль_v2',side_effect=lambda rule,rate:profile(rule,rate,allow_penalty_extension=False)):
            original=R.оцінити_матрицю_v2('Горох',c,record,{'actual_yield_t_ha':4},{})
        self.assertIsNone(original['hypothetical_past_delta_t_ha'])
        self.assertEqual(got['seed_resource_loss'],original['seed_resource_loss'])
        self.assertEqual(got['seed_resource_loss']['loss_uah_ha']['central'],'2288.00')
        self.assertEqual(got['seed_resource_loss']['excess_kg_ha']['central'],88)
        self.assertEqual(record,{'value':292,'unit_class':N.КГ_ГА})

    def test_first_excess_seed_and_two_percent_yield_tolerance(self):
        for count in (65001,66300):
            self.assertIsNone(R.профіль_v2('D1-M-T-MEDIUM',count)['loss_percent'])
            got=calculate('D1-M-T-MEDIUM','Кукурудза',count)
            self.assertGreater(float(got['loss_uah_ha']['central']),0)

    def test_known_in_range_and_below_upper_are_resource_zero(self):
        for count in (50000,60000,65000):
            got=calculate('D1-M-T-MEDIUM','Кукурудза',count)
            self.assertEqual(got['state'],'NO_EXCESS')
            self.assertEqual(got['loss_uah_ha']['central'],'0.00')

    def test_missing_or_invalid_never_zero(self):
        for rule,crop,n in ((None,'Кукурудза',80000),('D1-M-T-MEDIUM','Соя',80000),
                            ('D1-M-T-MEDIUM','Кукурудза',None),
                            ('D1-M-T-MEDIUM','Кукурудза',float('nan')),
                            ('D1-M-T-MEDIUM','Кукурудза',True)):
            got=calculate(rule,crop,n)
            self.assertIsNone(got['loss_uah_ha'])
            self.assertTrue(got['why_absent'])

    def test_missing_mass_preserves_physical_excess(self):
        got=calculate('D1-W-LATE-MEDIUM','Пшениця озима',6400000)
        self.assertEqual(got['excess_seeds_ha']['central'],1300000)
        self.assertIsNone(got['loss_uah_ha'])

    def test_owner_mass_keeps_original_kg_and_visible_low(self):
        # Same parser and provenance contract as existing measured-input tests.
        record={'value':256,'unit_class':N.КГ_ГА}
        got=calculate('D1-W-LATE-MEDIUM','Пшениця озима',None,40,recorded=record)
        self.assertEqual(got['excess_kg_ha']['central'],52)
        self.assertEqual(got['loss_uah_ha']['central'],'780.00')
        self.assertTrue(got['count_input']['modelled'])

    def test_mass_interval_keeps_correlated_counts(self):
        record={'value':256,'unit_class':N.КГ_ГА}
        c=context('D1-W-LATE-MEDIUM','Пшениця озима')
        count=R._кількість_v2('Пшениця озима',record)
        got=R.ресурсна_втрата_v2('Пшениця озима',c,count,record)
        self.assertEqual(got['excess_kg_ha'],{'min':0.0,'central':26.5,'max':52.0})
        self.assertEqual(got['loss_uah_ha'],{'min':'0.00','central':'397.50','max':'780.00'})

    def test_field_area_and_round_only_after_multiplication(self):
        got=calculate('D1-M-T-MEDIUM','Кукурудза',78300,area=3)
        self.assertEqual(got['loss_uah_field']['central'],'4039.88')
        for area in (None,0,-1,True,float('nan')):
            got=calculate('D1-M-T-MEDIUM','Кукурудза',78300,area=area)
            self.assertIsNotNone(got['loss_uah_ha'])
            self.assertIsNone(got['loss_uah_field'])

    def test_price_scope_precedence_and_ambiguity(self):
        p={'id':'MAIZE_F1','farm_id':'TEST_FARM','applies_to_seasons':[2025],
           'price_class':'FARM_SCOPED_SEED_PRICE','status':'OWNER_APPROVED',
           'as_of':'2025-01-01','source':'test carrier','vat':'EX_VAT','version':'v1',
           'currency':'UAH','pack_basis':'PHYSICAL_SOWN_SEEDS_PER_PACK',
           'pack_count':80000,'pack_uah':8000}
        c=context('D1-M-T-MEDIUM','Кукурудза')
        c['seed_price_records']=[p]
        self.assertEqual(R._ціна_насіння('MAIZE_F1',c,{})[0]['pack_uah'],8000)
        c['seed_price_records']=[dict(p,farm_id='OTHER_FARM')]
        self.assertEqual(R._ціна_насіння('MAIZE_F1',c,{})[0]['pack_uah'],8100)
        invoice=dict(p,price_class='VERIFIED_SAME_LOT_INVOICE',lot_id='LOT',verified=True,pack_uah=7000)
        c['seed_price_records']=[p,invoice]
        self.assertEqual(R._ціна_насіння('MAIZE_F1',c,{'seed_lot_id':'LOT'})[0]['pack_uah'],7000)
        self.assertEqual(R._ціна_насіння('MAIZE_F1',c,{'seed_lot_id':'OTHER'})[0]['pack_uah'],8000)
        c['seed_price_records']=[p,dict(p,pack_uah=9999)]
        self.assertIsNone(R._ціна_насіння('MAIZE_F1',c,{})[0])

    def test_germinable_price_is_not_physical_price(self):
        # Use a physically valid maize case with an explicit scoped price
        # in germinable units: unit safety is independent of crop labeling.
        p=dict(R.ціни_насіння_v1()['prices'][0],farm_id='TEST_FARM',
               applies_to_seasons='ALL_RECORDED_SEASONS',price_class='FARM_SCOPED_SEED_PRICE',
               status='OWNER_APPROVED',pack_basis='GERMINABLE_SEEDS_PER_PACK')
        got=calculate('D1-M-T-MEDIUM','Кукурудза',80000,extra={'seed_price_records':[p]})
        self.assertEqual(got['excess_seeds_ha']['central'],15000)
        self.assertIsNone(got['loss_uah_ha'])
        self.assertIn('схожі',got['why_absent'])

    def test_source_price_registry_not_mutated(self):
        before=copy.deepcopy(R.ціни_насіння_v1())
        calculate('D1-M-T-MEDIUM','Кукурудза',80000)
        self.assertEqual(before,R.ціни_насіння_v1())


if __name__=='__main__':
    unittest.main()
