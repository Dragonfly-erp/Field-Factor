"""Independent D1 rape reference. No product imports, network, P2 or data writes.

Run: python reference.py > results.json
Private weather reproduction: python reference.py --weather-json /path/archive.json
The latter prints only masked derived features, never location or raw daily data.
"""
from __future__ import annotations
import argparse
import datetime as dt
import json
import math
import pathlib
import statistics as st

HERE = pathlib.Path(__file__).resolve().parent
VERSION = '2026-10-12.4'


def read(name):
    return json.loads((HERE/name).read_text(encoding='utf-8'))


def quantile(values, p):
    """Linear sample quantile; no population-probability claim."""
    xs = sorted(values)
    if not xs:
        return None
    u = (len(xs)-1)*p
    j = int(u)
    return xs[j] + (xs[min(j+1,len(xs)-1)]-xs[j])*(u-j)


def beta(y40, y80):
    if min(y40, y80) <= 0:
        raise ValueError('positive source yields required')
    return math.log(y80/y40)/40


def coefficients(model, genotype=None, exclude=()):
    result=[]
    for site,c in model['context_groups'].items():
        if site in exclude:
            continue
        bs=[beta(v['40'],v['80']) for g,v in c['genotypes'].items()
            if genotype is None or g==genotype]
        if bs:
            result.append({'site':site,'group':c['group'],'x':c['relative_rain'],
                           'beta':st.median(bs),'all_betas':bs})
    return result


def anchors_from_rows(rows, value='beta'):
    groups={}
    for row in rows:
        groups.setdefault(row['group'],[]).append(row)
    return sorted([{'group':g,'x':st.median(r['x'] for r in rs),
                    'value':st.median(r[value] for r in rs),'n_sites':len(rs)}
                   for g,rs in groups.items()],key=lambda a:a['x'])


def blend(anchors, x):
    if not anchors:
        raise ValueError('no supporting contexts')
    if x is None:
        raise ValueError('missing weather needs an explicit unconditional route')
    if not math.isfinite(x) or x < 0:
        raise ValueError('relative precipitation must be finite and non-negative')
    if x <= anchors[0]['x']:
        return anchors[0]['value'], ('BOUNDARY_HOLD' if x < anchors[0]['x'] else 'AT_ANCHOR')
    if x >= anchors[-1]['x']:
        return anchors[-1]['value'], ('BOUNDARY_HOLD' if x > anchors[-1]['x'] else 'AT_ANCHOR')
    for left,right in zip(anchors, anchors[1:]):
        if left['x'] <= x <= right['x']:
            w=(x-left['x'])/(right['x']-left['x'])
            return left['value']*(1-w)+right['value']*w, 'BETWEEN_SOURCE_GROUP_ANCHORS'
    raise AssertionError('unreachable')


def response(model, rain_index, genotype=None, exclude=()):
    rows=coefficients(model,genotype,exclude)
    anchors=anchors_from_rows(rows)
    if rain_index is None:
        b=st.median(row['beta'] for row in rows)
        state='CONDITIONAL_ALL_CONTEXTS_WEATHER_UNAVAILABLE'
    else:
        b,state=blend(anchors,rain_index)
    envelope=[v for row in rows for v in row['all_betas']]
    return {'beta':b,'state':state,'source_beta_envelope':[min(envelope),max(envelope)],
            'source_sites':len(rows),'anchors':anchors}


def check_domain(model, actual, alternative, spacing, basis):
    d=model['domain']
    if basis != d['rate_basis']:
        raise ValueError('PHYSICAL_SEED_BASIS_REQUIRED')
    if spacing != d['row_spacing_cm']:
        raise ValueError('ROW_SPACING_OUTSIDE_THIS_MODEL')
    if not all(math.isfinite(s) and d['rate_min']<=s<=d['rate_max'] for s in [actual,alternative]):
        raise ValueError('RATE_OUTSIDE_THIS_MODEL')


def contrast(model, actual, alternative, scale, rain_index, temporal,
             spacing=12.5, basis='SOWN_PHYSICAL_SEEDS_PER_HA', genotype=None):
    check_domain(model,actual,alternative,spacing,basis)
    if not math.isfinite(scale) or scale<=0:
        raise ValueError('POSITIVE_YIELD_SCALE_REQUIRED')
    if temporal not in ('PAST','FUTURE'):
        raise ValueError('temporal direction must be explicit')
    r=response(model,rain_index,genotype)
    ds=(alternative-actual)/10000
    sign=-1 if temporal=='PAST' else 1
    relative=math.expm1(r['beta']*ds)
    envelope=sorted(sign*scale*math.expm1(b*ds) for b in r['source_beta_envelope'])
    return {'delta_t_ha':sign*scale*relative,'delta_fraction_of_scale':sign*relative,
            'source_effect_envelope_t_ha':envelope,
            'envelope_type':'SOURCE_CONTEXT_RANGE_NOT_CONFIDENCE_INTERVAL',
            'response_state':r['state'],'beta':r['beta'],'origin':'EXTERNAL','strength':'LOW'}


def couple_y4(past_delta, y0, accepted_y4):
    """A diagnostic candidate, never a causal claim or ledger mutation."""
    if accepted_y4 is None:
        return {'candidate_loss_t_ha':None,'share_of_gap':None,
                'state':'ACCEPTED_Y4_UNAVAILABLE','mutates_P2':False}
    gap=max(0.0,accepted_y4-y0)
    candidate=min(gap,max(0.0,-past_delta))
    return {'gap_t_ha':gap,'candidate_loss_t_ha':candidate,
            'share_of_gap':candidate/gap if gap else None,
            'state':'CONDITIONAL_DIAGNOSTIC_ONLY','mutates_P2':False}


def gross(delta, price):
    return None if price is None else delta*price


def weather_features(archive):
    """Reproduce M1 heat timing and a declared pre-flowering extension.

    No calendar months are silently substituted for moving phase windows.
    Every rainfall sum uses complete days from the same weather year.
    """
    daily=archive['daily']
    dates=[dt.date.fromisoformat(d) for d in daily['time']]
    if len(dates)!=len(set(dates)):
        raise ValueError('duplicate weather date')
    data=dict(zip(dates,zip(daily['temperature_2m_mean'],daily['precipitation_sum'])))
    years=list(range(1991,2021))
    heat={}
    for year in years+[2022]:
        acc=0.0
        sequence={}
        day=dt.date(year,1,1)
        while day<=dt.date(year,8,1):
            if day not in data or data[day][0] is None:
                raise ValueError('incomplete heat series')
            acc+=max(0,data[day][0])
            sequence[day]=acc
            day+=dt.timedelta(days=1)
        heat[year]=sequence
    anchors=[(4,22),(5,20)]
    thresholds=[round(st.mean(heat[y][dt.date(y,m,d)] for y in years),1) for m,d in anchors]
    out={}
    for offset in (15,30,45):
        rows=[]
        for year,sequence in heat.items():
            flowering=[next(d for d,v in sequence.items() if v>=t) for t in thresholds]
            start=flowering[0]-dt.timedelta(days=offset)
            end=flowering[1]
            days=[start+dt.timedelta(days=i) for i in range((end-start).days+1)]
            if any(d not in data or data[d][1] is None for d in days):
                raise ValueError('incomplete rain window')
            values=[data[d][1] for d in days]
            if any(not math.isfinite(v) or v<0 for v in values):
                raise ValueError('invalid rainfall')
            rows.append({'year':year,'flowering_start':flowering[0].isoformat(),
                'flowering_end':end.isoformat(),'window_start':start.isoformat(),
                'window_end':end.isoformat(),'days_expected':len(days),'days_present':len(days),
                'precipitation_mm':sum(values)})
        normal=st.mean(x['precipitation_mm'] for x in rows if x['year'] in years)
        for row in rows:
            row['rain_index']=row['precipitation_mm']/normal
        out[str(offset)]={'normal_precipitation_mm':normal,'historical_2022':rows[-1],
                         'climate_1991_2020':rows[:-1]}
    return {'version':VERSION,'origin':'REGIONAL_REANALYSIS_PROXY_NOT_FIELD_OBSERVATION',
            'proxy_separation_km':20.45,'source_commit':'1ae368170a05d2666dfb494a1a79135a093e7c3e',
            'source_repo':'Field-Factor-Report','source_path':'docs/БРИФ_06_07/архітектор_архів_1991-2026.json',
            'raw_daily_file_not_republished':True,'thermal_thresholds_GDD0':thresholds,
            'normal_years':years,'default_offset_days':30,'offset_variants':out}


def genotype_log_ratio(model, rate, rain_index):
    """Source-pair demonstration, conditional on named synthetic identities."""
    check_domain(model,rate,rate,12.5,'SOWN_PHYSICAL_SEEDS_PER_HA')
    base,alt='Castille','Excalibur'
    rows=[]
    for site,c in model['context_groups'].items():
        if not all(g in c['genotypes'] for g in (base,alt)):
            continue
        v={}
        for g in (base,alt):
            p=c['genotypes'][g]
            v[g]=math.log(p['40'])+beta(p['40'],p['80'])*(rate/10000-40)
        rows.append({'site':site,'group':c['group'],'x':c['relative_rain'],'ratio':v[alt]-v[base]})
    central,state=blend(anchors_from_rows(rows,'ratio'),rain_index)
    return {'log_ratio':central,'state':state,'n_common_site_years':len(rows),
            'source_log_ratio_envelope':[min(r['ratio'] for r in rows),max(r['ratio'] for r in rows)]}


def source_validation(model):
    """Predict held-out whole sites/years; report failure as data, not PASS."""
    rows=coefficients(model)
    records=[]
    for row in rows:
        pred=response(model,row['x'],exclude=[row['site']])['beta']
        records.append({'held_out':row['site'],'observed_beta':row['beta'],'predicted_beta':pred,
                        'contrast_error_at_3t_ha_557_to_650':3*(math.expm1(pred*9.3)-math.expm1(row['beta']*9.3)),
                        'same_sign':pred*row['beta']>0})
    year_records=[]
    for year in ('09','10','11','12'):
        excluded=[row['site'] for row in rows if row['site'].endswith(year)]
        if not excluded:
            continue
        for row in rows:
            if row['site'] not in excluded:
                continue
            pred=response(model,row['x'],exclude=excluded)['beta']
            year_records.append({'held_out':row['site'],'excluded_year_group':year,
                'observed_beta':row['beta'],'predicted_beta':pred,
                'contrast_error_at_3t_ha_557_to_650':3*(math.expm1(pred*9.3)-math.expm1(row['beta']*9.3)),
                'same_sign':pred*row['beta']>0})
    challenge=model['external_challenge']
    predicted60=math.sqrt(challenge['yield_t_ha'][0]*challenge['yield_t_ha'][2])
    return {'leave_one_site_year_out':records,'leave_entire_source_year_out':year_records,
      'site_year_sign_agreement':f"{sum(r['same_sign'] for r in records)}/{len(records)}",
      'year_group_sign_agreement':f"{sum(r['same_sign'] for r in year_records)}/{len(year_records)}",
      'year_group_MAE_t_ha':st.mean(abs(r['contrast_error_at_3t_ha_557_to_650']) for r in year_records),
      'external_interpolation_challenge':{'source_doi':challenge['doi'],
         'predicted60_t_ha':predicted60,'reported60_t_ha':challenge['yield_t_ha'][1],
         'absolute_error_t_ha':abs(predicted60-challenge['yield_t_ha'][1]),
         'is_field_transport_validation':False},
      'conclusion':'EXPERT_SCENARIO_ONLY; sparse/confounded context bridge is not a validated weather predictor. Group withholding is the stronger check; arithmetic PASS cannot upgrade this.'}


def calculate(model, case, weather):
    def con(x, temporal, scale=None, rate=None, genotype=None):
        baseline=case['actual_rate'] if temporal=='PAST' else case['future_baseline_rate']
        alternative=case['reference_rate'] if temporal=='PAST' else case['candidate_rate']
        if rate is not None:
            alternative=rate
        if scale is None:
            scale=case['actual_yield_t_ha'] if temporal=='PAST' else case['future_baseline_yield_t_ha']
        return contrast(model,baseline,alternative,scale,
            x,temporal,case['row_spacing_cm'],case['rate_basis'],genotype)
    variants=weather['offset_variants']
    default=variants['30']
    historical=con(default['historical_2022']['rain_index'],'PAST')
    historical['candidate_vs_actual_t_ha']=-historical['delta_t_ha']
    historical['loss_candidate_before_Y4_t_ha']=max(0,-historical['delta_t_ha'])
    historical['loss_candidate_envelope_before_Y4_t_ha']=sorted(
        max(0,-d) for d in historical['source_effect_envelope_t_ha'])
    historical['Y4']=couple_y4(historical['delta_t_ha'],case['actual_yield_t_ha'],case['accepted_Y4_t_ha'])
    historical['gross_money']=gross(historical['delta_t_ha'],case['price'])
    all_future=[]
    for row in default['climate_1991_2020']:
        c=con(row['rain_index'],'FUTURE')
        all_future.append({'year':row['year'],'rain_index':row['rain_index'],**c})
    periods=[]
    for a,b in [(1991,2020),(2006,2020),(2011,2020)]:
        subset=[r for r in all_future if a<=r['year']<=b]
        values=[r['delta_t_ha'] for r in subset]
        periods.append({'from':a,'to':b,'n':len(values),'delta_t_ha_median':st.median(values),
            'p10':quantile(values,.1),'p90':quantile(values,.9),'min':min(values),'max':max(values),
            'positive_count':sum(v>0 for v in values),
            'boundary_hold_count':sum(r['response_state']=='BOUNDARY_HOLD' for r in subset),
            'interpretation':'Equal-year scenario summaries, not forecast probabilities or a selected canonical working period.'})
    timing=[]
    for offset,v in variants.items():
        p=con(v['historical_2022']['rain_index'],'PAST')
        fs=[con(r['rain_index'],'FUTURE')['delta_t_ha'] for r in v['climate_1991_2020']]
        timing.append({'pre_flowering_days':int(offset),'historical_rain_index':v['historical_2022']['rain_index'],
                       'past_delta_t_ha':p['delta_t_ha'],'future_median_delta_t_ha':st.median(fs)})
    low,high=historical['source_effect_envelope_t_ha']
    gs=[]
    for r in default['climate_1991_2020']:
        g=genotype_log_ratio(model,case['actual_rate'],r['rain_index'])
        gs.append(case['future_baseline_yield_t_ha']*math.expm1(g['log_ratio']))
    return {'version':VERSION,'case_id':case['case_id'],
      'decision_pair':{'actual_or_baseline_rate':case['actual_rate'],'reference_or_candidate_rate':case['reference_rate'],
                      'past':{'actual':case['actual_rate'],'reference':case['reference_rate']},
                      'future':{'baseline':case['future_baseline_rate'],'candidate':case['candidate_rate']},
                      'basis':case['rate_basis'],'not_an_optimum_or_hard_minimum':True},
      'suitability_at_decision_J':{
          'state':'NO_DEMONSTRATED_HARD_RULE_VIOLATION',
          'date_rule':'DT04: recorded 20 August is within the local optimal 15-25 August window.',
          'row_rule':'Owner-declared 12.5 cm; applicable historical scope.',
          'rate_rule':'V-R11 is an approximate local reference, not a lower bound. Missing emergence conditions prevent asserting its full applicability.',
          'C_P02':'Soil and date are consistent, but the row requires F1, germinable seed basis and optimal moisture. These are not known; physical 557000 cannot be compared directly to 450000-500000 germinable.',
          'actual_2022_weather_used_to_judge_sowing_decision':False},
      'cells':{'PAST_INTERNAL':case['internal_past'], 'PAST_EXTERNAL':historical,
        'FUTURE_INTERNAL':case['internal_future'],
        'FUTURE_EXTERNAL':{'state':'CONDITIONAL_LOW_MODEL_WITH_REGIONAL_WEATHER_PROXY',
          'baseline_t_ha':case['future_baseline_yield_t_ha'],'default_period':periods[0],
          'alternative_periods':periods[1:],
          'source_effect_envelope_t_ha':con(None,'FUTURE')['source_effect_envelope_t_ha'],
          'envelope_type':'SOURCE_CONTEXT_RANGE_NOT_PREDICTION_INTERVAL',
          'baseline_scale_sensitivity':[
             {'baseline_t_ha':base,'future_median_delta_t_ha':st.median(
                 con(r['rain_index'],'FUTURE',scale=base)['delta_t_ha']
                 for r in default['climate_1991_2020'])}
             for base in sorted(set(x['yield_t_ha'] for x in case['field_rape_yield_history']))],
          'gross_money':None}},
      'historical_weather':default['historical_2022'],
      'historical_interpretation':'No stable signed verdict: source envelope crosses zero.' if low<0<high else 'Signed conditional estimate; transfer still LOW.',
      'future_year_scenarios':all_future,'timing_sensitivity':timing,
      'external_missing_weather_route':con(None,'PAST'),
      'genotype_demo':{'status':'MODEL_DEMO_ONLY_NOT_HISTORICAL_FARM_IDENTITY',
        'baseline':'Castille','candidate':'Excalibur','rate':case['actual_rate'],
        'common_site_years':7,'future_median_delta_t_ha':st.median(gs),
        'climate_scenario_min_max_t_ha':[min(gs),max(gs)],
        'cannot_be_added_to_unknown_genotype_rate_result':True},
      'context_sensitivity':{'fixed_decisions_weather_scenario_span_t_ha':periods[0]['max']-periods[0]['min'],
          'classification':'Sensitivity of this LOW model to joint context indexed by weather; not an isolated causal weather loss.',
          'soil_or_disease_magnitude':None,'soil_or_disease_state':'NOT_QUANTIFIED_NOT_ZERO',
          'forced_ranking_or_percent_partition':False},
      'source_validation':source_validation(model),
      'acceptance':{'reference_calculation':'EXECUTED','source_transport':'LOW_EXPERT_ONLY',
        'exact_field_weather_replay':'NOT_RUN_LARGE_FILE_ACCESS_LIMIT',
        'accepted_Y4_binding_real_carrier':'NOT_RUN','product_API_UI':'NOT_RUN',
        'D1_READY':False,'production_code_changed':False}}


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--weather-json')
    args=parser.parse_args()
    if args.weather_json:
        out=weather_features(json.loads(pathlib.Path(args.weather_json).read_text()))
    else:
        out=calculate(read('model.json'),read('case_inputs.json'),read('weather_features.json'))
    print(json.dumps(out,ensure_ascii=False,indent=2,allow_nan=False))
