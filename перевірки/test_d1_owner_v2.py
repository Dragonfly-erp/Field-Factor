"""Independent workbook anchors and evidence boundaries of Owner v2."""
import math
import unittest
from app.core.напрями import норма_відгук as R
from app.core.напрями import наука as N
from app.core.напрями import норма_контекст as C
from app.core.напрями import гібрид_d1 as D
from app.core.напрями import оголошена_практика as O


class OwnerV2(unittest.TestCase):
    def test_declared_rainfed_keeps_false_and_does_not_override_irrigation(self):
        declaration = {'crops': {'Соняшник': {'irrigation_present': False}}, 'provenance': {}}
        got = O.розвʼязати('irrigation_present', 'Соняшник', 2024, оголошення=declaration)
        self.assertIs(got['value'], False)
        self.assertEqual(got['origin'], O.ОГОЛОШЕНО)
        got = O.розвʼязати('irrigation_present', 'Соняшник', 2024, записане=True, оголошення=declaration)
        self.assertIs(got['value'], True)
        self.assertIs(got['declaration_present_but_overridden']['declared_value'], False)
        self.assertIsNone(O.розвʼязати('irrigation_present', 'Соя', 2024, оголошення=declaration)['value'])

    def test_pea_owner_spacing_amendment_is_bounded_and_does_not_change_numbers(self):
        p, _ = R.пакет_v2()
        row = next(r for r in p['matrix_cells'] if r['crop'] == 'Горох')
        axes = dict(row, row_spacing_cm=12.5)
        self.assertEqual(C.select_cell('Горох', axes)[0], row['rule_id'])
        self.assertIsNone(C.select_cell('Горох', dict(axes, row_spacing_cm=12))[0])
        self.assertEqual(row['row_spacing_min_cm'], 15)

    def test_chemistry_exception_and_unknown_are_not_zero(self):
        for crop in ('Кукурудза', 'Соняшник'):
            self.assertEqual(C.field_group(10, -3, 'ВН', crop)['group'], 'Середній')
        for crop in ('Пшениця озима', 'Соя', 'Гречка'):
            self.assertEqual(C.field_group(10, -3, 'ВН', crop)['group'], 'Слабкий')
        self.assertIsNone(C.field_group(10, None, 'ВН', 'Пшениця озима')['group'])
        self.assertEqual(C.field_group(30, None, 'СВ', 'Пшениця озима')['group'], 'Добрий')
        self.assertIsNone(C.field_group(None, 0, 'ВН', 'Кукурудза')['group'])

    def test_every_matrix_cell_is_reachable_with_its_declared_axes(self):
        p, _ = R.пакет_v2()
        for row in p['matrix_cells']:
            axes = dict(row, row_spacing_cm=row['row_spacing_min_cm'], rainfed=True,
                        adequate_emergence_moisture=True, favourable_phase_rain=True,
                        maturity_resource_sufficient=True)
            result, reason = C.select_cell(row['crop'], axes)
            with self.subTest(row=row['rule_id']):
                if row['physical_sown_seeds_min_ha'] is None:
                    self.assertIsNone(result)
                else:
                    self.assertEqual(result, row['rule_id'], reason)

    def test_late_soy_upper_requires_all_three_owner_conditions(self):
        axes = {'sowing_stage': 'Пізній', 'row_spacing_cm': 25,
                'weather_or_emergence_context': 'Добра стартова волога'}
        self.assertIsNone(C.select_cell('Соя', axes)[0])
        keys = ('adequate_emergence_moisture', 'favourable_phase_rain',
                'maturity_resource_sufficient')
        complete = dict(axes, **{k: True for k in keys})
        self.assertEqual(C.select_cell('Соя', complete)[0], 'D1-SY-LATE-W')
        for key in keys:
            for missing in (None, False):
                with self.subTest(key=key, value=missing):
                    result = C.select_cell('Соя', dict(complete, **{key: missing}))[0]
                    self.assertEqual(result, None if key == keys[0] else 'D1-SY-LATE-T')
        self.assertEqual(C.select_cell('Соя', dict(axes,
            weather_or_emergence_context='Сухий старт'))[0], 'D1-SY-LATE-D')

    def test_owner_dates_not_relabelled_local_weather(self):
        self.assertEqual(C.sowing_stage('Ріпак озимий', '2022-09-06'), 'Дуже пізній')
        self.assertEqual(C.sowing_stage('Пшениця озима', '2022-09-05'), 'Оптимальний')
        self.assertEqual(C.sowing_stage('Пшениця озима', '2022-09-16'), 'Пізній')
        self.assertIsNone(C.sowing_stage('Соя', '2022-05-06'))

    def test_all_21_independent_workbook_anchors(self):
        p, approval = R.пакет_v2()
        self.assertEqual(approval['status'], 'OWNER_APPROVED_LOW')
        for c in p['check_cases']:
            with self.subTest(case=c['case_id']):
                got = R.профіль_v2(c['rule_id'], c['recorded_sown_seeds_ha'])
                for actual, expected in [('min', 'low'), ('central', 'central'), ('max', 'high')]:
                    self.assertAlmostEqual(got['loss_percent'][actual], c['proposed_loss_'+expected+'_percent'], places=7)

    def test_all_numeric_profiles_both_boundaries_and_stop(self):
        p, _ = R.пакет_v2()
        profiles = [r for r in p['response_proposals'] if r['knot1_fraction_outside_boundary'] is not None]
        self.assertEqual(len(profiles), 194)
        for r in profiles:
            b = r['physical_sown_seeds_min_ha'] if r['direction'] == 'LOW' else r['physical_sown_seeds_max_ha']
            sign = -1 if r['direction'] == 'LOW' else 1
            for k in (1, 2):
                d = r['knot1_fraction_outside_boundary'] if k == 1 else r['knot2_fraction_stop']
                got = R.профіль_v2(r['rule_id'], b*(1+sign*d))
                for label in ('min', 'central', 'max'):
                    self.assertAlmostEqual(got['loss_percent'][label], r[f'knot{k}_{label}_effect_percent'], places=7)
            near = R.профіль_v2(r['rule_id'], b*(1+sign*.02))
            self.assertEqual(near['state'], 'NEAR_BOUNDARY_NO_NUMERIC')
            self.assertIsNone(near['loss_percent'])
            stop = R.профіль_v2(r['rule_id'], b*(1+sign*(r['knot2_fraction_stop']+.001)))
            self.assertEqual(stop['loss_percent'], {key:r['knot2_'+key+'_effect_percent'] for key in ('min','central','max')})
            self.assertEqual(stop['response_extension']['rule'], 'HOLD_LAST_APPROVED_KNOT')
            self.assertEqual(stop['response_extension']['evidence_strength'], 'LOW')
            legacy = R.профіль_v2(r['rule_id'], b*(1+sign*(r['knot2_fraction_stop']+.001)), allow_penalty_extension=False)
            self.assertIsNone(legacy['loss_percent'])
            self.assertEqual(legacy['state'], 'OUTSIDE_APPROVED_RESPONSE_DOMAIN')

    def test_unknown_inside_and_zero_are_not_numeric_zero_loss(self):
        for n in (None, 0, -1, math.nan, math.inf, True, 50000):
            got = R.профіль_v2('D1-M-D-VERY_WEAK', n)
            self.assertIsNone(got['loss_percent'])

    def test_unreadable_unit_and_invalid_value_are_not_missing_rate(self):
        count = R._кількість_v2('Кукурудза',{'value':70,'unit_class':'UNKNOWN'})
        self.assertEqual(count['state'],'NOT_A_PHYSICAL_SEEDING_UNIT')
        self.assertEqual(count['recorded_value'],70)
        self.assertIsNone(count['values'])
        for value in ('not-a-number', True, float('nan'), float('inf'), -1):
            got = R._кількість_v2('Кукурудза',{'value':value,'unit_class':N.ТИС_НАСІНИН_ГА})
            self.assertEqual(got['state'],'INVALID_RECORDED_RATE')
        self.assertEqual(R._кількість_v2('Кукурудза',None)['state'],'NO_RECORDED_RATE')

    def test_modelled_tsw_crossing_is_not_a_central_penalty(self):
        count = R._кількість_v2('Пшениця озима', {'value': 180, 'unit_class': N.КГ_ГА})
        self.assertAlmostEqual(count['values'][0], 180e6/55)
        self.assertAlmostEqual(count['values'][2], 180e6/40)
        result = R._інтервал_v2('D1-W-LATE-MEDIUM', count)
        self.assertEqual(result['state'], 'AMBIGUOUS_MODEL_TSW')
        self.assertIsNone(result['loss_percent'])

    def test_conditional_tonnes_have_correct_denominator_and_no_future_copy(self):
        ctx = {'owner_matrix_v2': {'matrix_crop': 'Кукурудза',
                'past_rule_id': 'D1-M-D-VERY_WEAK', 'future_rule_id': 'D1-M-T-VERY_WEAK'}}
        result = R.оцінити('Кукурудза', ctx, {'value': 40, 'unit_class': N.ТИС_НАСІНИН_ГА},
                          {'actual_yield_t_ha': 6}, {})
        self.assertAlmostEqual(result['hypothetical_past_delta_t_ha']['central'], 6/99)
        self.assertLess(result['signed_delta_y_t_ha'], 0)
        self.assertIsNone(result['forward_opportunity_signed_delta_y_t_ha'])
        self.assertFalse(result['is_a_p2_booking'])
        self.assertFalse(result['summable_with_any_other_stream'])
        self.assertEqual(result['future_assessment']['state'], 'OWNER_LOW_RESPONSE_ESTIMATED')
        self.assertEqual(result['future_assessment']['response_extension']['decision'], 'DEC-050')

    def test_2x2_carries_independent_percent_assessments_without_copying_verdict(self):
        ctx = {'owner_matrix_v2': {'matrix_crop': 'Кукурудза',
                'past_rule_id': 'D1-M-D-VERY_WEAK', 'future_rule_id': 'D1-M-T-VERY_WEAK'}}
        sign = {'actual_yield_t_ha': 6, 'season': 2025}
        expert = R.оцінити('Кукурудза', ctx, {'value': 40, 'unit_class': N.ТИС_НАСІНИН_ГА}, sign, {})
        matrix = D.дві_на_дві({'subtype': N.ГУСТОТА}, sign, ctx, {}, {}, {}, експертний=expert)
        past, future = matrix['past'][D.ЗОВНІШНІЙ], matrix['future'][D.ЗОВНІШНІЙ]
        self.assertIsNotNone(past['owner_expert_assessment']['loss_percent'])
        self.assertIsNotNone(future['owner_expert_assessment']['loss_percent'])
        self.assertEqual(future['owner_expert_assessment']['response_extension']['decision'], 'DEC-050')
        # A supported penalty does not invent a missing independent future baseline.
        self.assertIsNone(future['signed_t_ha'])
        self.assertIsNone(future['rate_suitability'])
        self.assertNotIn('owner_expert_assessment', matrix['past'][D.ВНУТРІШНІЙ])
        self.assertFalse(matrix['cells_are_summable'])


    def test_independent_acceptance_rejects_numeric_and_semantic_mutations(self):
        import copy
        from перевірки.d1_owner_v2_acceptance import validate
        ctx = {'owner_matrix_v2': {'matrix_crop': 'Кукурудза',
               'past_rule_id': 'D1-M-D-VERY_WEAK', 'future_rule_id': 'D1-M-T-VERY_WEAK'}}
        response = R.оцінити('Кукурудза', ctx,
            {'value': 40, 'unit_class': N.ТИС_НАСІНИН_ГА}, {'actual_yield_t_ha': 6}, {})
        self.assertEqual(validate(response,6), [])
        for path, value in ((('past_assessment','loss_percent','central'), 0),
                            (('hypothetical_past_delta_t_ha','central'), .06),
                            (('forward_opportunity_signed_delta_y_t_ha',), .4),
                            (('evidence_strength',), 'HIGH'),
                            (('why_this_verdict',), None)):
            bad=copy.deepcopy(response);target=bad
            for key in path[:-1]: target=target[key]
            target[path[-1]]=value
            self.assertTrue(validate(bad,6), path)
        missing=R.оцінити('Кукурудза',ctx,None,{'actual_yield_t_ha':6},{})
        self.assertEqual(validate(missing,6), [])
        self.assertIn('не записано',missing['why_this_verdict'])



    def test_farm_fixed_tsw_counts_keep_low_and_do_not_change_other_crops(self):
        declaration = {'modelled_seed_weights': {
            crop: {'value_g': mass, 'status': 'OWNER_APPROVED_LOW',
                   'applies_until': 'OWNER_REPLACES_OR_REVOKES',
                   'source_locator': 'Owner test decision', 'declared_on': '2026-10-14'}
            for crop, mass in [('Пшениця озима', 40), ('Соя', 220),
                               ('Жито озиме', 45), ('Горох', 170)]}}
        for crop, kg, expected in [('Пшениця озима', 200, 5000000),
                                   ('Соя', 110, 500000), ('Жито озиме', 180, 4000000),
                                   ('Горох', 170, 1000000)]:
            with self.subTest(crop=crop):
                assumption = O.модельна_м1000(crop, declaration)
                result = R._кількість_v2(crop, {'value': kg, 'unit_class': N.КГ_ГА}, assumption)
                self.assertEqual(result['values'], [expected]*3)
                self.assertTrue(result['modelled'])
                self.assertFalse(result['owner_tsw_assumption']['is_a_measurement'])
                self.assertFalse(assumption['counts_towards_factual_coverage'])
                self.assertEqual(assumption['evidence_strength'], 'LOW')
        self.assertIsNone(O.модельна_м1000('Гречка', declaration))
        self.assertEqual(R._кількість_v2('Гречка', {'value': 90, 'unit_class': N.КГ_ГА})['tsw_g'], [25,30,35])
        wheat=O.модельна_м1000('Пшениця озима', declaration)
        self.assertEqual(R._кількість_v2('Соя', {'value': 110, 'unit_class': N.КГ_ГА}, wheat)['tsw_g'], [140,200,240])
        actual=R._кількість_v2('Пшениця озима', {'value': 4000, 'unit_class': N.ТИС_НАСІНИН_ГА}, wheat)
        self.assertFalse(actual['modelled'])
        self.assertEqual(actual['values'], [4000000]*3)

    def test_fixed_tsw_enters_both_low_horizons_not_historical_fact(self):
        assumption={'crop':'Пшениця озима','value_g':40,
                    'origin':'OWNER_APPROVED_FARM_TSW_ASSUMPTION',
                    'source_locator':'test owner scenario'}
        ctx={'owner_tsw_assumption':assumption, 'owner_matrix_v2': {
            'matrix_crop':'Пшениця озима','past_rule_id':'D1-W-LATE-MEDIUM',
            'future_rule_id':'D1-W-LATE-MEDIUM',
            'future_yield_baseline':{'state':'OWNER_APPROVED_CONDITIONAL_MEDIAN','yield_t_ha':8}}}
        result=R.оцінити('Пшениця озима',ctx,{'value':150,'unit_class':N.КГ_ГА},
                         {'actual_yield_t_ha':6},{})
        self.assertEqual(result['count_input']['values'], [3750000]*3)
        self.assertEqual(result['state'],'OWNER_LOW_RESPONSE_ESTIMATED')
        p=result['past_assessment']['loss_percent']['central']
        self.assertAlmostEqual(result['hypothetical_past_delta_t_ha']['central'],6*p/(100-p))
        self.assertAlmostEqual(result['future_conditional_delta_t_ha']['central'],8*p/(100-p))
        self.assertIsNone(result['signed_delta_y_t_ha'])
        self.assertFalse(result['is_a_p2_booking'])
        self.assertEqual(result['evidence_strength'],'LOW')
        self.assertFalse(result['summable_with_any_other_stream'])
        from перевірки.d1_owner_v2_acceptance import validate
        self.assertEqual(validate(result,6), [])
        matrix=D.дві_на_дві({'subtype':N.ГУСТОТА},{'actual_yield_t_ha':6,'season':2025},ctx,{}, {},{},експертний=result)
        # DEC-098 п. 4 (30.10.2026, замість D18): норма в кг/га через модельну М1000 дає число майбутнього з
        # низькою впевненістю й позначкою; минулий полюс тонн і далі не має — історичного факту з припущення немає.
        past=matrix['past'][D.ЗОВНІШНІЙ]
        self.assertIsNone(past['signed_t_ha'])
        self.assertIn('модельної М1000',past['why_absent'])
        future=matrix['future'][D.ЗОВНІШНІЙ]
        self.assertAlmostEqual(future['signed_t_ha'],8*p/(100-p))
        self.assertEqual(future['evidence_strength'],'LOW')
        self.assertTrue(future['count_is_modelled_m1000'])
        for pole in ('past','future'):
            cell=matrix[pole][D.ЗОВНІШНІЙ]
            self.assertTrue(cell['owner_count_is_modelled'])
            self.assertTrue(cell['they_must_never_be_summed'])

    def test_tsw_invalid_or_unapproved_assumption_is_not_used(self):
        entry={'value_g':40,'status':'OWNER_APPROVED_LOW',
               'applies_until':'OWNER_REPLACES_OR_REVOKES',
               'source_locator':'test','declared_on':'2026-10-14'}
        for bad in [dict(entry,value_g=v) for v in (0,-1,True,float('nan'),float('inf'),'40')] + [
                dict(entry,status='PROPOSED'),dict(entry,source_locator=''),dict(entry,applies_until='REVOKED')]:
            self.assertIsNone(O.модельна_м1000('Пшениця озима',{'modelled_seed_weights':{'Пшениця озима':bad}}))


    def test_boundary_penalty_is_constant_on_both_sides_and_not_linear_extrapolation(self):
        package, _ = R.пакет_v2()
        for profile in package['response_proposals']:
            if profile['knot1_fraction_outside_boundary'] is None:
                continue
            lower = profile['direction'] == 'LOW'
            boundary = profile['physical_sown_seeds_min_ha' if lower else 'physical_sown_seeds_max_ha']
            last = profile['knot2_fraction_stop']
            for deviation in (last+.01, .5, .9):
                if deviation <= last:
                    continue
                got = R.профіль_v2(profile['rule_id'], boundary*(1-deviation if lower else 1+deviation))
                self.assertEqual(got['loss_percent'], {key:profile['knot2_'+key+'_effect_percent'] for key in ('min','central','max')})
                self.assertFalse(got['response_extension']['is_empirically_validated_extension'])
                self.assertAlmostEqual(got['deviation_fraction'], deviation)

    def test_original_domain_unchanged_at_dense_points(self):
        package, _ = R.пакет_v2()
        for p in package['response_proposals']:
            if p['knot1_fraction_outside_boundary'] is None:
                continue
            boundary = p['physical_sown_seeds_min_ha' if p['direction']=='LOW' else 'physical_sown_seeds_max_ha']
            for fraction in range(21):
                rate = boundary*(1+(-1 if p['direction']=='LOW' else 1)*p['knot2_fraction_stop']*fraction/20)
                self.assertEqual(R.профіль_v2(p['rule_id'], rate), R.профіль_v2(p['rule_id'], rate, allow_penalty_extension=False))

    def test_capped_penalties_keep_independent_yield_scales_and_provenance(self):
        from copy import deepcopy
        from перевірки.d1_owner_v2_acceptance import validate
        ctx={'owner_matrix_v2': {'matrix_crop':'Кукурудза','past_rule_id':'D1-M-D-GOOD',
            'future_rule_id':'D1-M-D-GOOD',
            'future_yield_baseline':{'state':'OWNER_APPROVED_CONDITIONAL_MEDIAN','yield_t_ha':8}}}
        r=R.оцінити('Кукурудза',ctx,{'value':100,'unit_class':N.ТИС_НАСІНИН_ГА},{'actual_yield_t_ha':6},{})
        self.assertEqual(validate(r,6),[])
        p=r['past_assessment']['loss_percent']['central']
        self.assertAlmostEqual(r['hypothetical_past_delta_t_ha']['central'],6*p/(100-p))
        self.assertAlmostEqual(r['future_conditional_delta_t_ha']['central'],8*p/(100-p))
        self.assertNotEqual(r['hypothetical_past_delta_t_ha']['central'],r['future_conditional_delta_t_ha']['central'])
        self.assertIsNone(r['future_money_valuation']['signed_uah_per_ha'])
        self.assertFalse(r['is_a_p2_booking'])
        self.assertFalse(r['summable_with_any_other_stream'])
        for key in ('past_assessment','future_assessment'):
            bad=deepcopy(r);del bad[key]['response_extension']
            self.assertTrue(validate(bad,6))

    def test_partial_tsw_tail_does_not_claim_that_central_percent_is_capped(self):
        r=R._інтервал_v2('D1-M-D-GOOD',{'values':[74000,76000,79000],'modelled':True})
        edge=R.профіль_v2('D1-M-D-GOOD',78000)
        self.assertEqual(r['response_extension']['capped_count_scenarios'],[False,False,True])
        self.assertFalse(r['response_extension']['central_is_capped'])
        self.assertLess(r['loss_percent']['central'],edge['loss_percent']['central'])
        self.assertEqual(r['loss_percent']['max'],edge['loss_percent']['max'])

    def test_boundary_penalty_requires_exact_original_package_approval(self):
        from unittest.mock import patch
        R.доповнення_штрафу_v1.cache_clear()
        try:
            with patch.object(R,'пакет_v2',return_value=({}, {'approved_package_sha256':'wrong'})):
                with self.assertRaisesRegex(ValueError,'LOW_BOUNDARY_PENALTY_APPROVAL_MISMATCH'):
                    R.доповнення_штрафу_v1()
        finally:
            R.доповнення_штрафу_v1.cache_clear()

if __name__ == '__main__':
    unittest.main()
