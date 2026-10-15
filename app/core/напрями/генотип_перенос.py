"""DEC-044/045: external contrast arithmetic with inspectable source support.

This module does not qualify a genotype/environment for production transfer.
A successful source calculation is explicitly not a field result. Production
domains must be approved separately; no caller-supplied boolean opens them.
"""
from copy import deepcopy
from decimal import Decimal
import hashlib
import json

CONTRACT = 'D1_EXTERNAL_RELATIVE_TRANSFER_V1'
INTERPOLATION = 'D1_ADJACENT_SOURCE_YIELD_LINEAR_LOW_V1'
APPROVALS = ('DEC-044', 'DEC-045')
# Intentionally empty until a separately approved, versioned crop domain exists.
APPROVED_PRODUCTION_DOMAINS = {}
CONTEXT_KEYS = ('source_id', 'crop', 'context_id', 'density_basis',
                'row_spacing_cm', 'yield_basis', 'nutrition')


def _number(value, *, positive=False):
    if isinstance(value, bool) or not isinstance(value, (int, float, Decimal)):
        raise ValueError('MISSING_OR_INVALID_NUMBER')
    result = Decimal(str(value))
    if not result.is_finite() or result < 0 or (positive and result == 0):
        raise ValueError('NUMBER_OUTSIDE_DOMAIN')
    return result


def _fingerprint(value):
    raw = json.dumps(value, ensure_ascii=False, sort_keys=True,
                     separators=(',', ':'), allow_nan=False).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()


def mean_at(series, density):
    """Interpolate yields, never ratios; retain both adjacent source nodes."""
    n = _number(density, positive=True)
    nodes = series.get('nodes') or []
    if not nodes:
        raise ValueError('NO_SOURCE_NODES')
    for row in nodes:
        if any(k in row and row[k] != series.get(k) for k in (*CONTEXT_KEYS, 'genotype')):
            raise ValueError('MIXED_SOURCE_NODES')
    parsed = [(_number(r['density'], positive=True), _number(r['yield_t_ha']), r)
              for r in nodes]
    if any(a[0] >= b[0] for a, b in zip(parsed, parsed[1:])):
        raise ValueError('SOURCE_NODES_NOT_STRICTLY_INCREASING')
    if n < parsed[0][0] or n > parsed[-1][0]:
        raise ValueError('OUTSIDE_SOURCE_SUPPORT')
    support, weight = None, None
    for i, (x, y, row) in enumerate(parsed):
        if x == n:
            value, support = y, [row]
            break
        if x > n:
            x0, y0, row0 = parsed[i-1]
            weight = (n-x0)/(x-x0)
            value, support = y0+weight*(y-y0), [row0, row]
            break
    return {'yield_t_ha': float(value), 'density': float(n),
            'kind': 'INTERPOLATED_LOW' if weight is not None else 'SOURCE_REPORTED_MEAN',
            'method_id': INTERPOLATION if weight is not None else None,
            'upper_node_weight': float(weight) if weight is not None else None,
            'source_nodes': deepcopy(support), 'series_sha256': _fingerprint(series),
            'source_provenance': deepcopy(series.get('provenance') or {}),
            'context': {k: deepcopy(series.get(k)) for k in CONTEXT_KEYS},
            'genotype': series.get('genotype'), 'is_measured_field_yield': False}


def field_domain_status(domain_id=None):
    if domain_id not in APPROVED_PRODUCTION_DOMAINS:
        return {'state': 'NO_APPROVED_PRODUCTION_TRANSFER_DOMAIN',
                'domain_id': domain_id, 'contract_id': CONTRACT,
                'approvals': list(APPROVALS), 'signed_t_ha': None,
                'why': 'Формулу та інтерполяцію погоджено; область переносу на поле ще не погоджена.'}
    # Activation requires an implemented domain evaluator, not merely a record.
    return {'state': 'PRODUCTION_DOMAIN_EVALUATOR_NOT_IMPLEMENTED',
            'domain_id': domain_id, 'contract_id': CONTRACT,
            'approvals': list(APPROVALS), 'signed_t_ha': None}


def source_comparison(series_a, series_b, density_a, density_b, *,
                      comparator_rationale, past_actual_yield=None,
                      future_baseline=None, past_scale_provenance=None):
    """Approved arithmetic control; does not assert transport to a field.

    Source/contexts are selected before calculation. The caller supplies two
    explicit series, never an optimizer or a best-performing source selector.
    """
    if not isinstance(comparator_rationale, str) or not comparator_rationale.strip():
        raise ValueError('COMPARATOR_RATIONALE_REQUIRED')
    if any(k not in s for s in (series_a, series_b) for k in CONTEXT_KEYS):
        raise ValueError('SOURCE_CONTEXT_INCOMPLETE')
    if any(series_a[k] != series_b[k] for k in CONTEXT_KEYS):
        raise ValueError('SOURCE_CONTEXT_MISMATCH')
    if not all(s.get('genotype') and s.get('provenance') for s in (series_a, series_b)):
        raise ValueError('SOURCE_IDENTITY_OR_PROVENANCE_MISSING')
    # Same context, four corners; no cross-year/genotype curve stitching.
    aa, bb = mean_at(series_a, density_a), mean_at(series_b, density_b)
    a, d = [Decimal(str(r['yield_t_ha'])) for r in (aa, bb)]
    ab = ba = interaction = multiplicative = None
    interaction_state = 'SOURCE_FOUR_CORNERS_AVAILABLE'
    try:
        ab, ba = mean_at(series_a, density_b), mean_at(series_b, density_a)
        b, c = [Decimal(str(r['yield_t_ha'])) for r in (ab, ba)]
        interaction = float(d-c-b+a)
        multiplicative = float(d*a/(c*b)) if c > 0 and b > 0 else None
    except ValueError as error:
        if str(error) != 'OUTSIDE_SOURCE_SUPPORT':
            raise
        interaction_state = 'FOUR_CORNERS_NOT_SUPPORTED'
    if a <= 0:
        raise ValueError('SOURCE_DENOMINATOR_NOT_POSITIVE')
    ratio = d/a
    def scaled(value, origin, provenance=None):
        if value is None:
            return {'state': 'YIELD_SCALE_MISSING', 'signed_t_ha': None,
                    'scale_origin': origin, 'scale_provenance': deepcopy(provenance)}
        try:
            y = _number(value)
        except ValueError as error:
            return {'state': str(error), 'signed_t_ha': None,
                    'scale_origin': origin, 'scale_provenance': deepcopy(provenance)}
        return {'state': 'SOURCE_CONTRACT_CONTROL_COMPUTED',
                'signed_t_ha': float(y*(ratio-1)), 'yield_scale_t_ha': float(y),
                'scale_origin': origin, 'scale_provenance': deepcopy(provenance),
                'strength': 'LOW', 'is_field_result': False, 'signed_uah_per_ha': None}
    future = future_baseline or {}
    future_ok = (future.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
                 and future.get('source_seasons'))
    past = scaled(past_actual_yield, 'ACTUAL_YIELD_CONDITIONAL_COUNTERFACTUAL_SCALE',
                  past_scale_provenance)
    future_result = scaled(future.get('yield_t_ha') if future_ok else None,
                           'SEPARATELY_APPROVED_CONDITIONAL_BASELINE_NOT_A_FORECAST', future)
    return {'contract_id': CONTRACT, 'approvals': list(APPROVALS),
            'scope': 'SOURCE_ARITHMETIC_NOT_PRODUCTION_TRANSFER',
            'comparison': {'genotype_a': series_a['genotype'], 'genotype_b': series_b['genotype'],
                'density_a': density_a, 'density_b': density_b,
                'comparator_rationale': comparator_rationale.strip()},
            'ratio_B_over_A': float(ratio), 'source_corners': {'AA': aa, 'AB': ab, 'BA': ba, 'BB': bb},
            'source_interaction_t_ha': interaction, 'source_interaction_state': interaction_state,
            'interaction_scope': 'SOURCE_DESCRIPTIVE_FOUR_CORNER_CONTRAST_NOT_FIELD_ATTRIBUTION',
            'source_multiplicative_interaction': multiplicative,
            'past': past, 'future': future_result, 'joint_result_count_per_horizon': 1,
            'separate_effects_must_not_be_added': True, 'production_transfer': field_domain_status()}
