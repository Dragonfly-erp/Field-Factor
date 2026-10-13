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
            self.assertIsNone(stop['loss_percent'])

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
        self.assertEqual(result['future_assessment']['state'], 'OUTSIDE_APPROVED_RESPONSE_DOMAIN')

    def test_2x2_carries_independent_percent_assessments_without_copying_verdict(self):
        ctx = {'owner_matrix_v2': {'matrix_crop': 'Кукурудза',
                'past_rule_id': 'D1-M-D-VERY_WEAK', 'future_rule_id': 'D1-M-T-VERY_WEAK'}}
        sign = {'actual_yield_t_ha': 6, 'season': 2025}
        expert = R.оцінити('Кукурудза', ctx, {'value': 40, 'unit_class': N.ТИС_НАСІНИН_ГА}, sign, {})
        matrix = D.дві_на_дві({'subtype': N.ГУСТОТА}, sign, ctx, {}, {}, {}, експертний=expert)
        past, future = matrix['past'][D.ЗОВНІШНІЙ], matrix['future'][D.ЗОВНІШНІЙ]
        self.assertIsNotNone(past['owner_expert_assessment']['loss_percent'])
        self.assertIsNone(future['owner_expert_assessment']['loss_percent'])
        self.assertEqual(future['owner_expert_assessment']['state'], 'OUTSIDE_APPROVED_RESPONSE_DOMAIN')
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


if __name__ == '__main__':
    unittest.main()
