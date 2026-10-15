"""DEC-044/045 controls are source arithmetic, never evidence of farm transfer."""
from copy import deepcopy
from pathlib import Path
import csv
import hashlib
import unittest
from app.core.напрями import генотип_перенос as T

FILE = Path(__file__).resolve().parents[1] / 'docs/product/implementation/d1-method/external-transfer-20261015/source_arms_supplied.csv'
ROWS = list(csv.DictReader(FILE.open(encoding='utf-8-sig', newline='')))
SHA = hashlib.sha256(FILE.read_bytes()).hexdigest()

def series(source, context, genotype):
    rows = [r for r in ROWS if (r['source_id'], r['context_id'], r['genotype']) == (source, context, genotype)]
    if not rows:
        raise ValueError((source, context, genotype))
    row = rows[0]
    return {k: row[k] for k in ('source_id', 'context_id', 'crop', 'genotype', 'row_spacing_cm', 'yield_basis', 'nutrition')} | {
        'density_basis': row['density_unit'],
        'nodes': [{'density': float(r['density']), 'yield_t_ha': float(r['yield_t_ha']), 'input_csv_line': ROWS.index(r)+2} for r in rows],
        'provenance': {'input_csv_sha256': SHA, 'source_location': 'Roques & Berry, Table 4' if source == 'S-R01' else 'Supplied source table', 'source_id': source}}

class ExternalTransferContract(unittest.TestCase):
    def setUp(self):
        self.a = series('S-R01', 'RM12', 'Castille')
        self.b = series('S-R01', 'RM12', 'Excalibur')
        self.future = {'state': 'OWNER_APPROVED_CONDITIONAL_MEDIAN', 'yield_t_ha': 4,
                       'source_seasons': ['SYNTHETIC_CONTROL'], 'is_measured_at_rate_a': False}

    def compare(self, x=40, y=80, **kw):
        return T.source_comparison(self.a, self.b, x, y,
            comparator_rationale='Owner-approved RM12 control; chosen before evaluation',
            past_actual_yield=kw.pop('past_actual_yield', 3),
            past_scale_provenance={'kind': 'SYNTHETIC_CONTROL_NOT_FARM_OBSERVATION'},
            future_baseline=kw.pop('future_baseline', self.future), **kw)

    def test_rm12_exact_signed_control(self):
        r = self.compare()
        self.assertAlmostEqual(r['ratio_B_over_A'], 3.62/3.75, 12)
        self.assertAlmostEqual(r['past']['signed_t_ha'], -.104, 12)
        self.assertAlmostEqual(r['future']['signed_t_ha'], -.138666666666667, 12)
        self.assertAlmostEqual(r['source_interaction_t_ha'], -.92, 12)
        self.assertEqual(r['joint_result_count_per_horizon'], 1)
        self.assertTrue(r['separate_effects_must_not_be_added'])
        self.assertFalse(r['past']['is_field_result'])
        self.assertIsNone(r['past']['signed_uah_per_ha'])

    def test_interpolate_yields_before_ratio(self):
        self.assertEqual(T.mean_at(self.a, 60)['yield_t_ha'], 3.85)
        self.assertEqual(T.mean_at(self.b, 60)['yield_t_ha'], 3.98)
        r = self.compare(40, 60)
        self.assertAlmostEqual(r['past']['signed_t_ha'], .184, 12)
        self.assertEqual(r['source_corners']['BB']['kind'], 'INTERPOLATED_LOW')
        r = self.compare(60, 60)
        self.assertAlmostEqual(r['ratio_B_over_A'], 3.98/3.85, 12)
        self.assertNotAlmostEqual(r['ratio_B_over_A'], (4.34/3.75+3.62/3.95)/2, 8)

    def test_provenance_keeps_exact_nodes_and_does_not_mutate(self):
        before = deepcopy(self.b)
        r = T.mean_at(self.b, 60)
        self.assertEqual([x['density'] for x in r['source_nodes']], [40, 80])
        self.assertEqual(r['upper_node_weight'], .5)
        self.assertEqual(r['source_provenance']['input_csv_sha256'], SHA)
        self.assertEqual(len(r['series_sha256']), 64)
        self.assertEqual(self.b, before)
        r['source_nodes'][0]['yield_t_ha'] = 999
        self.assertEqual(self.b, before)

    def test_no_extrapolation(self):
        for density in (9.99, 160.01):
            with self.subTest(density=density), self.assertRaisesRegex(ValueError, 'OUTSIDE_SOURCE_SUPPORT'):
                T.mean_at(self.a, density)

    def test_same_context_required(self):
        for key in T.CONTEXT_KEYS:
            other = deepcopy(self.b); other[key] = 'DIFFERENT'
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, 'SOURCE_CONTEXT_MISMATCH'):
                T.source_comparison(self.a, other, 40, 80, comparator_rationale='control')

    def test_no_stitching_or_duplicate_source_nodes(self):
        for change, reason in [('context', 'MIXED_SOURCE_NODES'), ('duplicate', 'STRICTLY_INCREASING')]:
            other = deepcopy(self.b)
            if change == 'context': other['nodes'][0]['context_id'] = 'RM11'
            else: other['nodes'][1]['density'] = other['nodes'][0]['density']
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, reason):
                T.mean_at(other, 60)

    def test_minus_true_zero_and_missing_are_distinct(self):
        self.b = deepcopy(self.a)
        zero = self.compare(40, 40)
        self.assertEqual(zero['past']['signed_t_ha'], 0)
        self.assertEqual(zero['source_interaction_t_ha'], 0)
        missing = self.compare(past_actual_yield=None, future_baseline={})
        self.assertIsNone(missing['past']['signed_t_ha'])
        self.assertIsNone(missing['future']['signed_t_ha'])
        self.assertEqual(self.compare(past_actual_yield=0)['past']['signed_t_ha'], 0)

    def test_two_arm_contrast_does_not_fabricate_interaction(self):
        self.a['nodes'] = [n for n in self.a['nodes'] if n['density'] == 40]
        self.b['nodes'] = [n for n in self.b['nodes'] if n['density'] == 80]
        r = self.compare()
        self.assertAlmostEqual(r['past']['signed_t_ha'], -.104, 12)
        self.assertIsNone(r['source_interaction_t_ha'])
        self.assertEqual(r['source_interaction_state'], 'FOUR_CORNERS_NOT_SUPPORTED')

    def test_numeric_domain_and_positive_denominator(self):
        for value in (True, float('nan'), float('inf'), -1, '40'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                T.mean_at(self.a, value)
        self.a['nodes'][2]['yield_t_ha'] = 0
        with self.assertRaisesRegex(ValueError, 'SOURCE_DENOMINATOR_NOT_POSITIVE'):
            self.compare()

    def test_unapproved_future_scale_and_invalid_actual_do_not_compute(self):
        for future in ({'yield_t_ha': 4}, {'state': 'OWNER_APPROVED_CONDITIONAL_MEDIAN', 'yield_t_ha': 4}):
            self.assertIsNone(self.compare(future_baseline=future)['future']['signed_t_ha'])
        self.assertIsNone(self.compare(past_actual_yield=True)['past']['signed_t_ha'])

    def test_comparator_cannot_be_implicit(self):
        with self.assertRaisesRegex(ValueError, 'COMPARATOR_RATIONALE_REQUIRED'):
            T.source_comparison(self.a, self.b, 40, 80, comparator_rationale='')

    def test_contract_and_interpolation_do_not_approve_any_crop_domain(self):
        self.assertEqual(T.APPROVED_PRODUCTION_DOMAINS, {})
        for domain in (None, True, 'S-R01', 'APPROVED_BY_CALLER'):
            self.assertEqual(T.field_domain_status(domain)['state'], 'NO_APPROVED_PRODUCTION_TRANSFER_DOMAIN')
        self.assertEqual(self.compare()['scope'], 'SOURCE_ARITHMETIC_NOT_PRODUCTION_TRANSFER')

if __name__ == '__main__': unittest.main()
