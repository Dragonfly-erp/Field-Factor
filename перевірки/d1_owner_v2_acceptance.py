"""Independent acceptance of v2 payloads, using the immutable owner table.

No production arithmetic is called. No requirement to invent a number or
to claim that an expert interval is a located agronomic yield optimum.
"""
import hashlib
import json
import math
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def source():
    folder = Path(__file__).resolve().parents[1]/'app/core/напрями/params'
    raw = (folder/'d1_owner_expert_v2.json').read_bytes()
    package = json.loads(raw.decode('utf-8-sig'))
    return ({r['rule_id']: r for r in package['matrix_cells']},
            {r['response_id']: r for r in package['response_proposals']},
            hashlib.sha256(raw).hexdigest())


def close(a, b):
    return (isinstance(a, (int, float)) and not isinstance(a, bool)
            and math.isfinite(a) and math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-7))


def point(rule, count):
    cells, profiles, _ = source()
    cell = cells.get(rule)
    if not cell or cell['physical_sown_seeds_min_ha'] is None:
        return 'NO_MATRIX', None, None, None
    lo, hi = cell['physical_sown_seeds_min_ha'], cell['physical_sown_seeds_max_ha']
    if lo <= count <= hi:
        return 'NO_MISMATCH_DETECTED', 'INSIDE', None, None
    side = 'LOW' if count < lo else 'HIGH'
    deviation = (lo-count)/lo if side == 'LOW' else (count-hi)/hi
    if deviation <= .02+1e-12:
        return 'NEAR_BOUNDARY_NO_NUMERIC', side, None, deviation
    p = profiles.get(rule+'|'+side)
    if not p or p['knot1_fraction_outside_boundary'] is None:
        return 'NO_RESPONSE_PROFILE', side, None, deviation
    x, stop = p['knot1_fraction_outside_boundary'], p['knot2_fraction_stop']
    if deviation > stop+1e-12:
        # Independent DEC-050 oracle: hold the three last approved knots.
        return ('OWNER_LOW_RESPONSE_ESTIMATED', side,
                {key:p['knot2_'+key+'_effect_percent'] for key in ('min','central','max')}, deviation)
    result = {}
    for label in ('min', 'central', 'max'):
        anchors = [(.02, 0), (x, p['knot1_'+label+'_effect_percent']),
                   (stop, p['knot2_'+label+'_effect_percent'])]
        left, right = anchors[:2] if deviation <= x+1e-12 else anchors[1:]
        weight = (min(deviation, right[0])-left[0])/(right[0]-left[0])
        result[label] = left[1]*(1-weight)+right[1]*weight
    return 'OWNER_LOW_RESPONSE_ESTIMATED', side, result, deviation


def validate(e, actual_yield):
    errors = []
    def check(ok, name):
        if not ok:
            errors.append(name)
    check(e.get('approval_status') == 'OWNER_APPROVED_LOW', 'approval')
    check(e.get('approval_package_sha256') == source()[2], 'package digest')
    check(e.get('evidence_strength') == 'LOW', 'LOW label')
    check(bool(e.get('why_this_verdict')), 'verdict explanation')
    for name in ('is_a_historical_proven_cause', 'is_a_p2_booking',
                 'is_canonical_envelope_money', 'is_a_seeder_prescription',
                 'summable_with_any_other_stream'):
        check(e.get(name) is False, name)
    # Owner clarification 14.10: future has its own conditional median.
    # Test the independent formula, not a blanket prohibition on any number.
    check(e.get('expert_modelled_conditional_gross_uah_per_ha') is None, 'no unsupported money')
    c = e.get('count_input') or {}
    counts = c.get('values')
    if counts is not None:
        if len(counts) != 3 or not all(close(n, n) and n > 0 for n in counts):
            return errors+['physical count interval']
        check(counts == sorted(counts), 'ordered physical interval')
        check(c.get('count_basis') == 'SOWN_PHYSICAL_SEEDS_PER_HA', 'physical basis')
        if c.get('recorded_basis') == 'SOWN_KG_PER_HA':
            tsw = c.get('tsw_g') or []
            check(len(tsw) == 3 and bool(c.get('tsw_source')), 'TSW provenance')
            if len(tsw) == 3:
                check(all(close(n, c['recorded_value']*1e6/t) for n,t in zip(counts,reversed(tsw))), 'mass conversion')
            check(c.get('germination_is_not_used') is True, 'no viability multiplier')
            check(e.get('rate_used_by_the_model_is_derived_not_recorded') is True, 'derived count declared')
        if c.get('modelled'):
            check(c.get('state') == 'MODELLED_TSW', 'modelled input visible')
            check(e.get('signed_delta_y_t_ha') is None, 'modelled input not a historical fact')
    context = e.get('matrix_context') or {}
    expected_past = None
    expected_future = None
    for pole in ('past', 'future'):
        assessment = e.get(pole+'_assessment') or {}
        extension = assessment.get('response_extension')
        if extension:
            check(extension.get('rule') == 'HOLD_LAST_APPROVED_KNOT', pole+' extension rule')
            check(extension.get('decision') == 'DEC-050', pole+' extension decision')
            check(extension.get('approved_package_sha256') == source()[2], pole+' extension digest')
            check(extension.get('evidence_strength') == 'LOW', pole+' extension LOW')
            check(extension.get('is_empirically_validated_extension') is False, pole+' extension assumption')
        rule = context.get(pole+'_rule_id')
        wanted = None
        if counts is None:
            state = c.get('state')
        elif not rule:
            state = 'MATRIX_CONTEXT_UNRESOLVED'
        else:
            points = [point(rule, n) for n in counts]
            profiles = source()[1]
            capped = any(p[2] is not None and p[3] > profiles[rule+'|'+p[1]]['knot2_fraction_stop']+1e-12 for p in points)
            if capped and assessment.get('loss_percent') is not None:
                check(bool(extension), pole+' extension provenance required')
            state, _, wanted, _ = points[1]
            if len({p[1] for p in points}) > 1:
                state, wanted = 'AMBIGUOUS_MODEL_TSW', None
            elif c.get('modelled'):
                if len({p[0] for p in points}) > 1:
                    state, wanted = 'MODEL_TSW_NOT_FULLY_SUPPORTED', None
                elif all(p[2] is not None for p in points):
                    # v2 §15: midpoint deviation, not p at midpoint TSW.
                    mean_deviation = (points[0][3]+points[2][3])/2
                    cell = source()[0][rule]
                    n = (cell['physical_sown_seeds_min_ha']*(1-mean_deviation)
                         if points[1][1] == 'LOW' else
                         cell['physical_sown_seeds_max_ha']*(1+mean_deviation))
                    wanted = {'min': min(p[2]['min'] for p in points),
                              'central': point(rule,n)[2]['central'],
                              'max': max(p[2]['max'] for p in points)}
        check(assessment.get('state') == state, pole+' state')
        got = assessment.get('loss_percent')
        check(got is None if wanted is None else isinstance(got,dict) and
              all(close(got.get(k),v) for k,v in wanted.items()), pole+' independent percent')
        if pole == 'past':
            expected_past = wanted
            check(e.get('state') == state, 'top-level state')
        else:
            expected_future = wanted
    tonnes = e.get('hypothetical_past_delta_t_ha')
    if expected_past is not None and actual_yield is not None and actual_yield > 0:
        expected_t = {k: actual_yield*v/(100-v) for k,v in expected_past.items()}
        check(isinstance(tonnes,dict) and all(close(tonnes.get(k),v) for k,v in expected_t.items()), 'tonnes denominator')
        if not c.get('modelled'):
            check(close(e.get('signed_delta_y_t_ha'), -expected_t['central']), 'past sign')
    else:
        check(tonnes is None and e.get('signed_delta_y_t_ha') is None, 'unknown is not zero')
    baseline = e.get('future_yield_baseline') or {}
    fy = baseline.get('yield_t_ha')
    ft = e.get('future_conditional_delta_t_ha')
    if (expected_future is not None and baseline.get('state') == 'OWNER_APPROVED_CONDITIONAL_MEDIAN'
            and close(fy, fy) and fy >= 0):
        expected = {k: fy*v/(100-v) for k,v in expected_future.items()}
        check(isinstance(ft, dict) and all(close(ft.get(k),v) for k,v in expected.items()), 'independent future tonnes')
        check(close(e.get('forward_opportunity_signed_delta_y_t_ha'), expected['central']), 'no mirrored future tonnes')
        check(e.get('future_uses_its_own_percent_and_baseline') is True, 'independent future provenance')
    else:
        check(ft is None and e.get('forward_opportunity_signed_delta_y_t_ha') is None, 'future unknown is not zero')
    from decimal import Decimal, ROUND_HALF_UP
    for pole, amount in [('past', tonnes), ('future', ft)]:
        m = e.get(pole+'_money_valuation') or {}
        price = m.get('price_provenance') or {}
        if amount and price.get('eligible') is True:
            values = ([-amount['central'], -amount['max'], -amount['min']] if pole == 'past'
                      else [amount['central'], amount['min'], amount['max']])
            for value, key in zip(values, ['signed_uah_per_ha', 'signed_low_uah_per_ha', 'signed_high_uah_per_ha']):
                target = (Decimal(str(value))*Decimal(str(price['price_uah_t']))).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
                check(m.get(key) is not None and Decimal(str(m[key])) == target, pole+' independent money '+key)
            check(m.get('evidence_strength') == 'LOW' and m.get('summable_with_any_other_stream') is False, pole+' money class')
        else:
            check(m.get('signed_uah_per_ha') is None, pole+' no unsupported money')
    return errors
