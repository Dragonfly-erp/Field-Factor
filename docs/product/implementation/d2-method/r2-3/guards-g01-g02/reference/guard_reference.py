"""Independent, non-production executable tests for G01/G02 proposal.
Only standard Python. No repository, DB, or private farm data changes.
All guarded parameters PROPOSED, not approved. Exact numeric inheritance from
read-only D2-NUMERIC/2.0.0 JSON, not a second crop profile authority.
"""
from __future__ import annotations
import csv, json, math, sys
from datetime import date, timedelta
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
BASE=json.loads((ROOT/'reference/ORIGINAL_R2_NUMERIC_RULES_READ_ONLY.json').read_text(encoding='utf-8'))
PROFILE={p['id']:p for p in BASE['profiles']}
PROPOSAL=json.loads((ROOT/'machine/01_G01_G02_RULES.json').read_text(encoding='utf-8'))
G01=PROPOSAL['G01']['parameters']; G02=PROPOSAL['G02']['parameters']

def days(a,b):
    while a<=b:
        yield a
        a+=timedelta(days=1)

def mapped(rows):
    out={}
    for r in rows:
        d=date.fromisoformat(r['date'])
        if d in out: raise ValueError('DUPLICATE_DAY')
        out[d]=r
    return out

def finite(v):
    return isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)

def field_temp(row,soil='MEDIUM'):
    if row is None: return None
    if finite(row.get('soil_measured')):return float(row['soil_measured'])
    if finite(row.get('soil_modelled')):return float(row['soil_modelled'])
    t=row.get('tmean')
    if not finite(t):return None
    return t-BASE['soil_profiles'][soil]['air_offset_C']

def mean_temp(row):
    if row is None:return None
    t=row.get('tmean')
    if finite(t):return float(t)
    t0,t1=row.get('tmin'),row.get('tmax')
    if finite(t0) and finite(t1) and t0<=t1:return (t0+t1)/2
    return None

def crop_date(year,md):return date.fromisoformat(f'{year}-{md}')

def spring_asof(rows,crop,d,arm='accept',soil='MEDIUM'):
    """Only uses days strictly before d. Output applies to thermal gate, not J alone."""
    p=PROFILE[crop]; assert not p['winter']
    r=mapped(rows) if not isinstance(rows,dict) else rows
    thr=float(p['tacc'] if arm=='accept' else p['tcore'])
    n=int(G01['lookback_days']); need=[d-timedelta(days=i) for i in range(n,0,-1)]
    temps=[field_temp(r.get(z),soil) for z in need]
    if any(x is None for x in temps):return {'state':'G01_CRITICAL_TEMPERATURE_GAP','as_of_date':d.isoformat(),'missing_dates':[x.isoformat() for x,t in zip(need,temps) if t is None]}
    warm=[x>=thr for x in temps]
    count=sum(warm)
    if count>=G01['minimum_warm_days'] and all(warm[-G01['last_consecutive_days']:]):
        state='G01_PERSISTENT_AS_OF'
    elif all(warm[-G01['last_consecutive_days']:]):
        state='G01_SHORT_WARM_PULSE_UNCONFIRMED'
    else:
        state='G01_NOT_PERSISTENT_AS_OF'
    return {'state':state,'as_of_date':d.isoformat(),'crop':crop,'arm':arm,'threshold_C':thr,'warm_days':count,'lookback_days':n,'used_latest_day':(d-timedelta(days=1)).isoformat(),'future_days_read':0}

def historical_spring_anchor(rows,crop,arm='accept',soil='MEDIUM'):
    """Uses complete historical weather for calibration/outcome ONLY."""
    r=mapped(rows) if not isinstance(rows,dict) else rows
    p=PROFILE[crop]; assert not p['winter']
    yr=min(r).year
    start,end=crop_date(yr,p['calendar_start']),crop_date(yr,p['calendar_end'])
    for d in days(start-timedelta(days=G01['lookback_days']),end+timedelta(days=G01['relapse_horizon_days'])):
        if field_temp(r.get(d),soil) is None:
            return {'state':'G01_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE','missing_date':d.isoformat(),'crop':crop,'arm':arm}
    threshold=p['tacc'] if arm=='accept' else p['tcore']
    candidates=[]
    for d in days(start,end):
        prev=spring_asof(r,crop,d,arm,soil)
        if prev['state']!='G01_PERSISTENT_AS_OF':continue
        # Retro analysis only: future weather can invalidate AN ANCHOR IN THE HISTORIC CLIMATE SERIES.
        # Never reuse this retrospectively discovered rejection as a judgement
        # that a farmer should have known the relapse on decision date d.
        cold=[]
        for z in days(d,d+timedelta(days=G01['relapse_horizon_days']-1)):
            x=field_temp(r.get(z),soil)
            cold.append(x <= threshold-G01['relapse_margin_C'])
        hard_run=0; relapsed=False
        for c in cold:
            hard_run=hard_run+1 if c else 0
            if hard_run>=G01['relapse_consecutive_days']:
                relapsed=True;break
        if relapsed:
            candidates.append(d.isoformat())
            continue
        return {'state':'G01_HISTORICAL_ANCHOR_QUALIFIED','anchor':d.isoformat(),'rejected_candidates':candidates,'crop':crop,'arm':arm,'retro_used_future_to_test_anchor':True}
    return {'state':'G01_NO_PERSISTENT_SPRING_ONSET','crop':crop,'arm':arm,'rejected_candidates':candidates}

def historical_spring_window(rows,crop,soil='MEDIUM'):
    p=PROFILE[crop]; assert not p['winter']
    a=historical_spring_anchor(rows,crop,'accept',soil)
    c=historical_spring_anchor(rows,crop,'core',soil)
    if a['state']!='G01_HISTORICAL_ANCHOR_QUALIFIED' or c['state']!='G01_HISTORICAL_ANCHOR_QUALIFIED':
        return {'state':'G01_NO_COMPLETE_WINDOW','a_state':a,'c_state':c}
    aa,cc=date.fromisoformat(a['anchor']),date.fromisoformat(c['anchor'])
    ce=cc+timedelta(days=p['span']-1)
    b=ce+timedelta(days=p['tail'])
    if not aa<=cc<=ce<=b: return {'state':'G01_BAD_WINDOW_ORDER'}
    if aa==crop_date(aa.year,p['calendar_start']) or b>=crop_date(aa.year,p['calendar_end']):
        return {'state':'G01_WINDOW_CENSORED_BY_DOMAIN'}
    return {'state':'WINDOW_OK','crop':crop,'a':aa.isoformat(),'c':cc.isoformat(),'core_end':ce.isoformat(),'b':b.isoformat(),'reject_a':a['rejected_candidates'],'reject_c':c['rejected_candidates']}

def autumn_asof(rows,d):
    """Only observed days < d. Neither terminality nor future GDD is claimed."""
    r=mapped(rows) if not isinstance(rows,dict) else rows
    yr=d.year
    for z in days(date(yr,9,7),d-timedelta(days=1)):
        if mean_temp(r.get(z)) is None:
            return {'state':'G02_CRITICAL_TEMPERATURE_GAP_AS_OF','missing_date':z.isoformat(),'as_of_date':d.isoformat()}
    first=date(yr,9,7); finish=d-timedelta(days=G02['cold_consecutive_days'])
    if finish>=first:
        for z in days(first,finish):
            if all(mean_temp(r[z+timedelta(days=k)]) < G02['cold_threshold_C'] for k in range(G02['cold_consecutive_days'])):
                return {'state':'G02_COLD_RUN_OBSERVED_TERMINALITY_UNKNOWN_AS_OF','first_candidate':z.isoformat(),'as_of_date':d.isoformat(),'future_days_read':0}
    return {'state':'G02_NO_COLD_RUN_AS_OF','as_of_date':d.isoformat(),'future_days_read':0}

def historical_autumn_stop(rows,crop):
    p=PROFILE[crop]; assert p['winter']
    r=mapped(rows) if not isinstance(rows,dict) else rows
    yr=min(r).year
    for d in days(crop_date(yr,p['calendar_start']),date(yr,12,31)):
        if mean_temp(r.get(d)) is None:
            return {'state':'G02_YEAR_CRITICAL_TEMPERATURE_INCOMPLETE','missing_date':d.isoformat(),'crop':crop}
    rejected=[]; late=[]; n=int(G02['cold_consecutive_days'])
    for d in days(date(yr,9,7),date(yr,12,31)-timedelta(days=n-1)):
        if not all(mean_temp(r[d+timedelta(days=i)])<G02['cold_threshold_C'] for i in range(n)):continue
        after=d+timedelta(days=n)
        recovered=None
        for z in days(after,date(yr,12,31)-timedelta(days=G02['recovery_consecutive_days']-1)):
            if all(mean_temp(r[z+timedelta(days=i)])>=G02['recovery_threshold_C'] for i in range(G02['recovery_consecutive_days'])):
                recovered=z;break
        if recovered:
            rejected.append({'cold_start':d.isoformat(),'recovery_start':recovered.isoformat()})
            continue
        future_days=(date(yr,12,31)-after).days+1
        if future_days<G02['minimum_tail_days_to_verify']:
            late.append(d.isoformat());continue
        return {'state':'G02_TERMINAL_STOP_QUALIFIED','stop':d.isoformat(),'crop':crop,'rejected_temporary':rejected,'late_unverified':late,'retrospective_only':True}
    return {'state':'G02_TERMINAL_STOP_UNCERTAIN' if late else 'G02_NO_TERMINAL_AUTUMN_STOP','crop':crop,'rejected_temporary':rejected,'late_unverified':late}

def historical_winter_window(rows,crop):
    p=PROFILE[crop];assert p['winter']
    r=mapped(rows) if not isinstance(rows,dict) else rows
    st=historical_autumn_stop(r,crop)
    if st['state']!='G02_TERMINAL_STOP_QUALIFIED':return {'state':st['state'],'stop_info':st}
    stop=date.fromisoformat(st['stop']); y=stop.year
    fromd=crop_date(y,p['calendar_start']); tod=crop_date(y,p['calendar_end'])
    accu=[];cores=[]
    for d in days(fromd,tod):
        rem=sum(max(mean_temp(r[z])-p['base'],0.0) for z in days(d,stop-timedelta(days=1))) if d<stop else 0.
        if p['gmin']<=rem<=p['gmax']:accu.append(d)
        if p['gcorelo']<=rem<=p['gcorehi']:cores.append(d)
    if not accu or not cores:return {'state':'G02_NO_THERMAL_WINDOW','stop_info':st}
    if accu[0]==fromd or accu[-1]==tod:return {'state':'G02_WINDOW_CENSORED_BY_DOMAIN','stop_info':st}
    return {'state':'WINDOW_OK','crop':crop,'a':accu[0].isoformat(),'c':cores[0].isoformat(),'core_end':cores[-1].isoformat(),'b':accu[-1].isoformat(),'stop':st['stop'],'rejected_temporary':st['rejected_temporary']}

def load_csv(path):
    rows={}
    with Path(path).open(encoding='utf-8-sig',newline='') as f:
        for x in csv.DictReader(f):
            if x['tmean_C']!='':v=float(x['tmean_C'])
            else:v=None
            rows.setdefault(x['scenario_id'],[]).append({'date':x['date'],'tmean':v,'soil_measured':float(x['soil_measured_C']) if x['soil_measured_C']!='' else None})
    return rows

if __name__=='__main__':
    if len(sys.argv)!=3:
        print('usage: python reference/guard_reference.py SCENARIO SPRING_CROP|WINTER_CROP; fixtures at machine/02_SYNTHETIC_DAILY_WEATHER.csv')
        sys.exit(2)
    dataset=load_csv(ROOT/'machine/02_SYNTHETIC_DAILY_WEATHER.csv')[sys.argv[1]]
    crop=sys.argv[2]
    print(json.dumps(historical_winter_window(dataset,crop) if PROFILE[crop]['winter'] else historical_spring_window(dataset,crop),indent=2,ensure_ascii=False))
