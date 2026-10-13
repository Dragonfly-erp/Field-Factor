"""Independent demonstration of Owner-authorized inputs; no product imports.

Synthetic catalog assignments are never historical observations. Practice-band
deviation and conditional yield response are different outputs.
"""
import copy
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).parent
def read(name): return json.loads((HERE/name).read_text())
def finite(x): return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)

def normalize_rate(value, unit, crop, tsw_override=None, override_origin=None):
    out={'original_value':value,'original_unit':unit,'sown_seeds_m2':None,
         'record_role':'OWNER_DECLARED_PLAN_AS_SOWN_NOT_MEASURED_ACTUAL',
         'established_plants_m2':None,'reason':None}
    if not finite(value) or value<=0:return dict(out,reason='NO_POSITIVE_RECORDED_RATE')
    if unit=='тис. шт/га':
        return dict(out,sown_seeds_m2=value/10,range_seeds_m2=[value/10,value/10],
                    input_origin='RECORDED_DRILL_SETTING',reason='CALCULATED')
    if unit!='кг/га':return dict(out,reason='UNSUPPORTED_UNIT')
    d=read('seed_defaults.json')['defaults'].get(crop)
    if tsw_override is not None:
        if not finite(tsw_override) or tsw_override<=0:return dict(out,reason='INVALID_TSW')
        if override_origin not in ('MEASURED_SEED_LOT','MODELLED_SCENARIO'):
            return dict(out,reason='MISSING_TSW_OVERRIDE_ORIGIN')
        tsw=tsw_override;lo=hi=tsw;origin=override_origin
    elif d:
        tsw=d['central_g'];lo,hi=d['sensitivity_g'];origin='MODELLED_REPLACEABLE_TSW_LOW'
    else:return dict(out,reason='NO_TSW_DEFAULT_FOR_CROP')
    return dict(out,sown_seeds_m2=100*value/tsw,range_seeds_m2=[100*value/hi,100*value/lo],
      tsw_g=tsw,tsw_origin=origin,reason='CALCULATED',
      mass_basis='CLEAN_SEED_MASS_ASSUMPTION',range_role='SENSITIVITY_NOT_CONFIDENCE_INTERVAL')

def practice_reference(case_id, row_cm, rate_thousand_ha, genotype=None):
    case=next((c for c in read('rape_owner_policy.json')['cases'] if c['id']==case_id),None)
    if case is None:return {'status':'UNKNOWN_SCENARIO','delta_y_t_ha':None}
    if not finite(row_cm) or not case['row_cm'][0]<=row_cm<=case['row_cm'][1]:
        return {'status':'SCENARIO_ROW_MISMATCH','delta_y_t_ha':None}
    if not finite(rate_thousand_ha) or rate_thousand_ha<=0:
        return {'status':'MISSING_RATE','delta_y_t_ha':None}
    lo,hi=case['reference_rate'];n=rate_thousand_ha
    status='BELOW_REFERENCE' if n<lo else 'ABOVE_REFERENCE' if n>hi else 'WITHIN_REFERENCE'
    distance=n-lo if n<lo else n-hi if n>hi else 0.
    return {'status':status,'case_id':case_id,'reference_thousand_ha':[lo,hi],
      'distance_to_band_thousand_ha':distance,'delta_to_central_thousand_ha':n-case['central'],
      'sown_seeds_per_m_row':n/10*row_cm/100,'estimated_plants_per_m_row':None,
      'genotype_required':False,'delta_y_t_ha':None,'ledger_eligible':False,
      'evidence':'OWNER_EXPERT_PRACTICE_REFERENCE',
      'interpretation':'Band agreement is not a quantified yield effect or proof of safety.'}

def interpolate(points,x):
    if not finite(x) or not points[0][0]<=x<=points[-1][0]:return None
    for a,y in points:
        if x==a:return y
    for (a,ya),(b,yb) in zip(points,points[1:]):
        if a<x<b:return ya+(yb-ya)*(x-a)/(b-a)
    return None

def rape_demo_response(a_seeds_m2, b_seeds_m2=40, *, row_cm=35, genotype=None,
                       target_yield_t_ha=None, demo_transport=False):
    """Genotype is deliberately not a dependency of this marginal source model."""
    model=read('rape_group_source.json')
    base={'purpose':'DEMONSTRATION_NOT_HISTORICAL_ATTRIBUTION','model_id':model['id'],
          'genotype_required':False,'delta_y_t_ha':None,'ledger_eligible':False,
          'source_yield_basis':'13_PERCENT_MOISTURE',
          'not_estimated':model['not_estimated']}
    if row_cm!=model['row_cm']:return dict(base,status='SOURCE_ROW_CONTEXT_NOT_35CM')
    ya=interpolate(model['points'],a_seeds_m2);yb=interpolate(model['points'],b_seeds_m2)
    if ya is None or yb is None:return dict(base,status='OUTSIDE_30_60_SOURCE_SPAN_NO_EXTRAPOLATION')
    out=dict(base,status='SOURCE_GROUP_COMPARISON',A=a_seeds_m2,B=b_seeds_m2,
             source_delta_t_ha=ya-yb,source_response_A=ya,source_response_B=yb)
    if target_yield_t_ha is None:return out
    if not demo_transport:return dict(out,status='DEMO_TRANSPORT_ASSUMPTION_NOT_SUPPLIED')
    if not finite(target_yield_t_ha) or target_yield_t_ha<=0:
        return dict(out,status='INVALID_TARGET_YIELD')
    delta=target_yield_t_ha*(1-yb/ya)
    # The largest interior-point holdout error is only a stress magnitude,
    # not an estimated prediction distribution. Identical actions cancel exactly.
    e=.08
    stress=[0.,0.] if a_seeds_m2==b_seeds_m2 else [
        target_yield_t_ha*(1-(yb+e)/(ya-e)),
        target_yield_t_ha*(1-(yb-e)/(ya+e))]
    return dict(out,status='LOW_CONDITIONAL_DEMO_ESTIMATE',delta_y_t_ha=delta,
      result_basis='TARGET_RECORDED_YIELD_BASIS',stress_range_t_ha=stress,
      stress_range_role='ARITHMETIC_SENSITIVITY_NOT_PREDICTION_INTERVAL',
      assumptions=['35cm row scenario','relative response transferred from source cohort',
                   'no date, disease, soil or phase-weather interaction estimated'],
      independent_farm_validation=False)

def assign_demo(crop, stable_key):
    candidates=sorted((r for r in read('demo_catalog.json')['entries'] if r['crop']==crop),key=lambda r:r['id'])
    if not candidates:return None
    i=int(hashlib.sha256(stable_key.encode()).hexdigest(),16)%len(candidates)
    return {'catalog_id':candidates[i]['id'],'assignment_origin':'SYNTHETIC_OWNER_AUTHORIZED',
            'is_historical_fact':False,'usable_for_historical_money':False}

def overlay_record(record,crop,stable_key):
    result=copy.deepcopy(record)
    result['demo_overlay']=assign_demo(crop,stable_key)
    result['recorded_genotype_trust']='UNVERIFIED_AFTER_OWNER_CLARIFICATION'
    return result

def disease_note(catalog_id, clubroot_context):
    entry=next(r for r in read('demo_catalog.json')['entries'] if r['id']==catalog_id)
    claim=entry['traits'].get('clubroot_reported')
    if clubroot_context!='PRESENT':state='DISEASE_CONTEXT_NOT_ESTABLISHED'
    elif claim:state='CATALOG_RESISTANCE_CLAIM_REQUIRES_LOCAL_REVIEW'
    else:state='RESISTANCE_NOT_REPORTED_IN_THIS_CATALOG_ENTRY'
    return {'state':state,'source_claim':claim,'yield_effect_t_ha':None,
      'note':'No catalog claim is not proof of susceptibility; resistance is not immunity.'}
