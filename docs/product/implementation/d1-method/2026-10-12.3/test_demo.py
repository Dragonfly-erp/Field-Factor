import copy,unittest
from demo_reference import (normalize_rate,practice_reference,rape_demo_response,
                           assign_demo,overlay_record,disease_note,read)
from reproduce_demo import demo_examples

class OwnerInputs(unittest.TestCase):
    def test_count_is_sown_not_emerged(self):
        r=normalize_rate(500,'тис. шт/га','winter_oilseed_rape')
        self.assertEqual(r['sown_seeds_m2'],50)
        self.assertIsNone(r['established_plants_m2'])
        self.assertIn('NOT_MEASURED',r['record_role'])
    def test_wheat_owner_35g_default(self):
        r=normalize_rate(200,'кг/га','winter_wheat')
        self.assertAlmostEqual(r['sown_seeds_m2'],571.4285714285714)
        self.assertEqual(r['original_value'],200)
        self.assertEqual(r['tsw_origin'],'MODELLED_REPLACEABLE_TSW_LOW')
    def test_soy_two_assumptions_not_measured(self):
        self.assertEqual(normalize_rate(200,'кг/га','soybean')['sown_seeds_m2'],100)
        r=normalize_rate(200,'кг/га','soybean',240,'MODELLED_SCENARIO')
        self.assertAlmostEqual(r['sown_seeds_m2'],83.33333333333333)
        self.assertEqual(r['tsw_origin'],'MODELLED_SCENARIO')
    def test_measured_override_replaces_default(self):
        r=normalize_rate(200,'кг/га','winter_wheat',40,'MEASURED_SEED_LOT')
        self.assertEqual(r['sown_seeds_m2'],500)
        self.assertEqual(r['range_seeds_m2'],[500,500])
    def test_missing_rate_is_not_fabricated(self):
        self.assertIsNone(normalize_rate(None,'кг/га','winter_wheat')['sown_seeds_m2'])
        self.assertIsNone(normalize_rate(200,'unknown','winter_wheat')['sown_seeds_m2'])
        self.assertEqual(normalize_rate(200,'кг/га','winter_wheat',40)['reason'],'MISSING_TSW_OVERRIDE_ORIGIN')

class PracticeAndYield(unittest.TestCase):
    def test_same_rate_changes_appraisal_by_owner_context(self):
        r=demo_examples()['same_500_thousand_rate_in_four_contexts']
        self.assertEqual([x['status'] for x in r],['ABOVE_REFERENCE','ABOVE_REFERENCE','WITHIN_REFERENCE','BELOW_REFERENCE'])
        self.assertEqual([x['distance_to_band_thousand_ha'] for x in r],[250,100,0,-300])
        self.assertTrue(all(x['delta_y_t_ha'] is None for x in r))
    def test_owner_endpoints_and_row_geometry(self):
        a=practice_reference('EARLY_70',70,250)
        b=practice_reference('LATE_NARROW',12.5,800)
        self.assertEqual(a['status'],'WITHIN_REFERENCE');self.assertEqual(b['status'],'WITHIN_REFERENCE')
        self.assertEqual(a['sown_seeds_per_m_row'],17.5);self.assertEqual(b['sown_seeds_per_m_row'],10)
        self.assertIsNone(a['estimated_plants_per_m_row'])
    def test_wrong_row_does_not_reuse_policy(self):
        self.assertEqual(practice_reference('EARLY_70',35,250)['status'],'SCENARIO_ROW_MISMATCH')
    def test_rate_has_no_genotype_dependency(self):
        a=rape_demo_response(50,genotype=None)
        b=rape_demo_response(50,genotype='demo catalog name')
        self.assertEqual(a,b);self.assertAlmostEqual(a['source_delta_t_ha'],.05)
    def test_recorded_A_changes_yield_response(self):
        self.assertAlmostEqual(rape_demo_response(30)['source_delta_t_ha'],-.21)
        self.assertAlmostEqual(rape_demo_response(60)['source_delta_t_ha'],.04)
    def test_conditional_scale_not_historical_ledger(self):
        r=rape_demo_response(50,target_yield_t_ha=4,demo_transport=True)
        self.assertAlmostEqual(r['delta_y_t_ha'],.04819277108433735)
        self.assertFalse(r['ledger_eligible']);self.assertFalse(r['independent_farm_validation'])
        self.assertLess(r['stress_range_t_ha'][0],0);self.assertGreater(r['stress_range_t_ha'][1],0)
    def test_no_silent_extrapolation_or_row_transfer(self):
        self.assertIsNone(rape_demo_response(80,target_yield_t_ha=4,demo_transport=True)['delta_y_t_ha'])
        self.assertEqual(rape_demo_response(50,row_cm=70)['status'],'SOURCE_ROW_CONTEXT_NOT_35CM')
    def test_identical_actions_cancel(self):
        r=rape_demo_response(40,target_yield_t_ha=4,demo_transport=True)
        self.assertEqual(r['delta_y_t_ha'],0);self.assertEqual(r['stress_range_t_ha'],[0,0])
    def test_holdout_is_not_external_validation(self):
        r=demo_examples()['source_holdouts']
        self.assertAlmostEqual(abs(r[0]['error']),.08)
        self.assertAlmostEqual(abs(r[1]['error']),.03)

class SyntheticCatalog(unittest.TestCase):
    def test_catalog_covers_eight_crops(self):
        rows=read('demo_catalog.json')['entries']
        self.assertEqual(len(rows),16);self.assertEqual(len({r['crop'] for r in rows}),8)
        self.assertTrue(all(r['quantitative_yield_effect_from_catalog'] is None for r in rows))
    def test_assignment_is_deterministic_and_not_history(self):
        a=assign_demo('maize','DEMO-A');self.assertEqual(a,assign_demo('maize','DEMO-A'))
        self.assertFalse(a['is_historical_fact']);self.assertFalse(a['usable_for_historical_money'])
    def test_original_is_unchanged(self):
        row={'hybrid':'unverified raw label','nested':{'value':1}};before=copy.deepcopy(row)
        result=overlay_record(row,'maize','DEMO-A')
        result['nested']['value']=2
        self.assertEqual(row,before);self.assertEqual(result['hybrid'],before['hybrid'])
    def test_disease_claim_changes_note_not_invented_tonnes(self):
        yes=disease_note('demo.winter_oilseed_rape.npz_krokant','PRESENT')
        unknown=disease_note('demo.winter_oilseed_rape.npz_triatlon','PRESENT')
        self.assertNotEqual(yes['state'],unknown['state'])
        self.assertIsNone(yes['yield_effect_t_ha']);self.assertIsNone(unknown['yield_effect_t_ha'])

if __name__=='__main__':unittest.main(verbosity=2)
