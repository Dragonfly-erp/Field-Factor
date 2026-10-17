"""Reproducible independent specification checks against manual expected vectors.
Do not confuse these synthetic tests with product deployment verification.
"""
from __future__ import annotations
import json,sys,hashlib,os
from decimal import Decimal
from datetime import date
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'reference'))
import guard_reference as g
EXPECT=json.loads((ROOT/'machine/03_EXPECTED_BEHAVIOR.json').read_text())['cases']
DAYS=g.load_csv(ROOT/'machine/02_SYNTHETIC_DAILY_WEATHER.csv')
errors=[];results=[]
for c in EXPECT:
    cid,s,crop,mode=c['case_id'],c['scenario_id'],c['crop'],c['reading_mode']
    if mode=='DECISION_AS_OF':
        val=g.spring_asof(DAYS[s],crop,date.fromisoformat(c['as_of_date'])) if s.startswith('S') else g.autumn_asof(DAYS[s],date.fromisoformat(c['as_of_date']))
    elif mode=='AUTUMN_STOP_ONLY':val=g.historical_autumn_stop(DAYS[s],crop)
    elif s.startswith('S'):val=g.historical_spring_window(DAYS[s],crop)
    else:val=g.historical_winter_window(DAYS[s],crop)
    actual=val.get(c['expected_field']) if c['expected_field'] else ''
    status=val['state']==c['expected_state']
    value=(str(actual)==c['expected_value']) if c['expected_field'] else True
    if not (status and value):errors.append({'case':cid,'expected':(c['expected_state'],c['expected_value']),'actual':val})
    results.append({'id':cid,'passed':status and value,'state':val['state'],'observed':actual})
# Compare the as-of behavior of paired trajectories with IDENTICAL prefixes but different futures.
live_w=[g.autumn_asof(DAYS[x],date.fromisoformat('2020-09-22')) for x in ('W01_AUTUMN_TEMP_COLD_THEN_WARM','W05_AUTUMN_SAME_PREFIX_COLD_FUTURE')]
live_s=[g.spring_asof(DAYS[x],'MAIZE',date.fromisoformat('2020-05-01')) for x in ('S03_SPRING_COLD_RETURN','S05_SPRING_SAME_PREFIX_WARM_FUTURE')]
for cid,pair in [('NO_LOOKAHEAD_W',live_w),('NO_LOOKAHEAD_S',live_s)]:
    ok=pair[0]==pair[1]
    results.append({'id':cid,'passed':ok})
    if not ok:errors.append({'case':cid,'reason':'Future changed past as-of state','pair':pair})
# An independent Decimal check of the R2 algebra; q belongs to response curve, not guard tuning.
num=[('NUM_S_MAIZE',Decimal(6),Decimal('.98'),Decimal(8000),Decimal('-0.12244897959183673469')),('NUM_S_WHEAT',Decimal(5),Decimal('.97'),Decimal(8000),Decimal('-0.15463917525773195876'))]
for cid,y,qa,price,expect in num:
   value=y*(1-Decimal(1)/qa)
   ok=abs(value-expect)<Decimal('1e-17')
   results.append({'id':cid,'passed':ok,'signed_t_ha':str(value),'signed_uah_ha':str(value*price)})
   if not ok:errors.append({'case':cid,'reason':'R2 algebra failed'})
f=Decimal(7)*(Decimal(1)-Decimal('.96'))
results.append({'id':'NUM_F_INDEPENDENT_BF','passed':f==Decimal('.28'),'gross_uah_ha':str(f*8000)})
if f!=Decimal('.28'):errors.append({'case':'NUM_F_INDEPENDENT_BF'})
# original R2 baseline is an exact byte-for-byte read-only reference.
path=ROOT/'reference/ORIGINAL_R2_NUMERIC_RULES_READ_ONLY.json'
sha=hashlib.sha256(path.read_bytes()).hexdigest();exp=g.PROPOSAL['r2_numeric_registry']['sha256']
results.append({'id':'R2_REGISTRY_IMMUTABLE','passed':sha==exp,'sha256':sha})
if sha!=exp:errors.append({'case':'R2_REGISTRY_IMMUTABLE'})
report={'status':'PASS' if not errors else 'FAIL','expected_behavior_cases':len(EXPECT),'total_assertions':len(results),'failed':len(errors),'failures':errors,'results':results,'no_product_code_executed':True,'farm_data_used':False,'numeric_signature_granted':False}
if os.environ.get('D2_GUARD_REPORT_OUT'):
    Path(os.environ['D2_GUARD_REPORT_OUT']).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:report[k] for k in ('status','expected_behavior_cases','total_assertions','failed')},ensure_ascii=False))
if errors:print(json.dumps(errors,ensure_ascii=False,indent=2)[:5000]);sys.exit(1)
