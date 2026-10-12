"""Independent comparator sensitivity; no production writes or optimal-rate search."""
import hashlib
import importlib.util
import json
import pathlib
import statistics

HERE = pathlib.Path(__file__).resolve().parent
PREVIOUS = HERE.parent / '2026-10-12.4'
PINNED = {
    'reference.py': '929ccf08fb4f7f0fabdf4a11a5634fd35d31f9bc372265b0d23a3f380fdf154c',
    'model.json': 'ac00ee41999cb0bbf1ee4b76353c0c90018e8c9c8f450b15cca82340919c05f0',
    'case_inputs.json': '0e5599833b121e82b11b0806040fee7dc582778abac2908ac26442d41961e289',
    'weather_features.json': '2ebe88ccca0fc89267aed4d757307195d0ecc901d69632fdc80ec14bf8cad89c',
}


def reference():
    for name, expected in PINNED.items():
        if hashlib.sha256((PREVIOUS/name).read_bytes()).hexdigest() != expected:
            raise ValueError('REFERENCE_SNAPSHOT_MISMATCH: '+name)
    spec = importlib.util.spec_from_file_location('rape_reference_4', PREVIOUS/'reference.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def germinable_band_as_physical(lower, upper, germination):
    if not 0 < germination <= 1:
        raise ValueError('GERMINATION_FRACTION_OUT_OF_RANGE')
    return [lower/germination, upper/germination]


def calculate(weather=None):
    ref = reference()
    model = ref.read('model.json')
    case = ref.read('case_inputs.json')
    weather = weather or ref.read('weather_features.json')
    w = weather['offset_variants']['30']

    def pair(rate):
        past = ref.contrast(model, case['actual_rate'], rate, case['actual_yield_t_ha'],
                            w['historical_2022']['rain_index'], 'PAST')
        future = [ref.contrast(model, case['future_baseline_rate'], rate,
                    case['future_baseline_yield_t_ha'], r['rain_index'], 'FUTURE')
                  for r in w['climate_1991_2020']]
        return {
            'alternative_physical_seeds_ha': rate,
            'past_A_minus_B_t_ha': past['delta_t_ha'],
            'past_source_envelope_t_ha': past['source_effect_envelope_t_ha'],
            'future_B_minus_A_median_t_ha': statistics.median(r['delta_t_ha'] for r in future),
            'future_source_envelope_t_ha': future[0]['source_effect_envelope_t_ha'],
            'historical_gap_share': None,
            'automatic_violation': False,
        }

    # Named endpoints declared before calculation, never selected by effect sign.
    policy_cases = [
        ('V-R10', [450000, 550000], 'GENERAL_APPROXIMATE_ORIENTIR_NOT_FULL_FIELD_MATCH'),
        ('OWNER_2026_10_12_LATER_NARROW', [450000, 600000], 'DATE_CLASS_CONDITIONAL'),
        ('V-R11', [650000, 700000], 'DATE_AND_ESTABLISHMENT_CONDITIONAL'),
    ]
    policies = [{'policy': name, 'applicability': state,
                 'results': [pair(rate) for rate in rates]}
                for name, rates, state in policy_cases]
    germination_cases = []
    for g in (0.85, 0.90, 0.95):
        bounds = germinable_band_as_physical(450000, 500000, g)
        actual_germinable = case['actual_rate']*g
        germination_cases.append({
            'policy': 'C-P02', 'germination_fraction': g,
            'germination_origin': 'EXPLICIT_SENSITIVITY_ASSUMPTION_NOT_MEASUREMENT_OR_DEFAULT',
            'requires': ['F1_SCENARIO', 'OPTIMAL_ESTABLISHMENT_MOISTURE_SCENARIO',
                         'SOIL_CONTEXT_REPRESENTATIVE_OF_TARGET_SCENARIO'],
            'actual_equivalent_germinable_seeds_ha': actual_germinable,
            'inside_germinable_band_in_this_scenario': 450000 <= actual_germinable <= 500000,
            'physical_comparators': [pair(rate) for rate in bounds],
        })
    return {
        'version': '2026-10-12.5', 'case_id': case['case_id'],
        'purpose': 'CONTROL_APPLICABILITY_AND_SENSITIVITY_NOT_OPTIMIZATION',
        'method_inputs_sha256': PINNED, 'weather_origin': weather['origin'],
        'Y0_t_ha': case['actual_yield_t_ha'],
        'future_scale_t_ha': case['future_baseline_yield_t_ha'],
        'physical_policies': policies, 'germinable_policy_scenarios': germination_cases,
        'germination_interval_putting_557k_in_450k_500k_band': [450000/557000, 500000/557000],
        'all_nonidentical_pairs_source_envelope_crosses_zero': all(
            pair(rate)['past_source_envelope_t_ha'][0] < 0 < pair(rate)['past_source_envelope_t_ha'][1]
            for rate in (450000, 550000, 600000, 650000, 700000)),
        'chosen_universal_reference': None,
        'conclusion': 'NO_ROBUST_DIRECTION_OR_HISTORICAL_VIOLATION_ESTABLISHED',
        'Y4': 'ORIGINAL_ACCEPTED_CARRIER_UNAVAILABLE; EXTERNAL_CONTRAST_REMAINS',
        'not_additive_across_policies': True,
        'model_validation': 'LOW_CONDITIONAL; WHOLE_YEAR_HELD_OUT_SIGN_5_OF_8',
    }


if __name__ == '__main__':
    print(json.dumps(calculate(), ensure_ascii=False, indent=2))
