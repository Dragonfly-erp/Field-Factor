"""D2 R2 reference calculator: standard-library oracle, NOT a patch to FieldFactor.
Numbers are expert scenarios; all weather/test fixtures are separate from farm facts.
"""
from __future__ import annotations
import calendar, json, math, statistics
from pathlib import Path
from datetime import date, timedelta

ROOT=Path(__file__).resolve().parents[1]
CFG=json.loads((ROOT/"machine/d2_numeric_rules_r2.json").read_text(encoding="utf-8"))
P={p["id"]:p for p in CFG["profiles"]}
K=CFG["settings"]
SOIL=CFG["soil_profiles"]

def finite(x):
    return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
def coord(d):
    if d.month==2 and d.day==29: return 59.5
    return (date(2001,d.month,d.day)-date(2001,1,1)).days+1
def actual_day(x,year):
    z=date(2001,1,1)+timedelta(days=int(x)-1)
    return date(year,z.month,z.day)
def quantile(a,p):
    z=sorted(a)
    if not z: raise ValueError("EMPTY_SAMPLE")
    v=(len(z)-1)*p; i=int(v); j=min(i+1,len(z)-1)
    return z[i]+(z[j]-z[i])*(v-i)
def mean_T(row):
    if finite(row.get("tmean")): return row["tmean"]
    lo,hi=row.get("tmin"),row.get("tmax")
    if not finite(lo) or not finite(hi) or lo>hi: raise ValueError("MISSING_OR_INVALID_TEMPERATURE")
    return (lo+hi)/2
def soil_T(row,soil="UNKNOWN",shift=0):
    # Explicit qualified measurement/model input wins. It is not corrected again.
    for key in ("soil_measured","soil_modelled"):
        if finite(row.get(key)): return row[key]+shift
    return mean_T(row)-SOIL[soil]["air_offset_C"]+shift
def rows_by_date(rows):
    out={}
    for r in rows:
        d=date.fromisoformat(r["date"])
        if d in out: raise ValueError("DUPLICATE_WEATHER_DAY")
        out[d]=r
    return out
def dayrange(a,b):
    while a<=b:
        yield a
        a+=timedelta(days=1)
def thermal_run(rmap,d,threshold,soil,shift=0):
    for n in (3,2,1):
        r=rmap.get(d-timedelta(days=n))
        if r is None: return False
        try:
            if soil_T(r,soil,shift)<threshold: return False
        except ValueError: return False
    return True

def year_window(crop,rows,soil="UNKNOWN",temp_shift=0,gdd_shift=0):
    p=P[crop]; r=rows_by_date(rows); year=min(r).year
    start=date.fromisoformat(f"{year}-{p['calendar_start']}")
    end=date.fromisoformat(f"{year}-{p['calendar_end']}")
    required_start=start if p["winter"] else start-timedelta(days=3)
    required_end=date(year,12,31) if p["winter"] else end
    for d in dayrange(required_start,required_end):
        if d not in r: raise ValueError("INCOMPLETE_CRITICAL_TEMPERATURE_YEAR")
        mean_T(r[d])
    if not p["winter"]:
        aa=next((d for d in dayrange(start,end) if thermal_run(r,d,p["tacc"],soil,temp_shift)),None)
        cc=next((d for d in dayrange(start,end) if thermal_run(r,d,p["tcore"],soil,temp_shift)),None)
        if aa is None or cc is None: raise ValueError("NO_THERMAL_CROSSING")
        ce=cc+timedelta(days=p["span"]-1); ee=ce+timedelta(days=p["tail"])
        if aa==start or ee>=end: raise ValueError("WINDOW_CENSORED_BY_DOMAIN")
        dates=[aa,cc,ce,ee]; stop=None
    else:
        stop=None
        for d in dayrange(date(year,9,7),date(year,12,25)):
            rr=[r.get(d+timedelta(days=i)) for i in range(7)]
            if all(x is not None and mean_T(x)<5 for x in rr):
                stop=d; break
        if stop is None: raise ValueError("NO_AUTUMN_STOP")
        g=0.; rem={}
        for d in reversed(list(dayrange(start,date(year,12,31)))):
            if d<stop: g+=max(mean_T(r[d])-p["base"],0.)
            rem[d]=g if d<stop else 0.
        acc=[d for d in dayrange(start,end)
             if p["gmin"]+gdd_shift<=rem[d]<=p["gmax"]+gdd_shift]
        core=[d for d in dayrange(start,end)
              if p["gcorelo"]+gdd_shift<=rem[d]<=p["gcorehi"]+gdd_shift]
        if not acc or not core: raise ValueError("NO_THERMAL_WINDOW")
        if acc[0]==start or acc[-1]==end: raise ValueError("WINDOW_CENSORED_BY_DOMAIN")
        dates=[acc[0],core[0],core[-1],acc[-1]]
    return {"year":year,"bounds":[coord(d) for d in dates],
            "dates":[d.isoformat() for d in dates],"soil_scenario":soil,
            "temp_shift_C":temp_shift,"gdd_shift":gdd_shift,
            "autumn_stop":None if stop is None else stop.isoformat(),
            "origin":"MODELLED_EXPERT_WINDOW"}

def med_bounds(windows,rounded=False):
    vals=[statistics.median(w["bounds"][j] for w in windows) for j in range(4)]
    if rounded: vals=[math.ceil(vals[0]),math.ceil(vals[1]),math.floor(vals[2]),math.floor(vals[3])]
    if not vals[0]<=vals[1]<=vals[2]<=vals[3]: raise ValueError("NON_ORDERED_WINDOW")
    return vals

def horizon(crop,weather,cutoff,soil="UNKNOWN",temp_shift=0,gdd_shift=0):
    year=date.fromisoformat(cutoff).year
    # A source year must have completed before the decision cut-off.
    years=sorted(y for y in weather if y<year)
    if not years: raise ValueError("NO_PRIOR_WEATHER")
    newest=years[-1]
    if year-newest>K["max_climate_age_years"]: raise ValueError("CLIMATE_TOO_OLD")
    ws={}; rejected={}
    for y in years:
        try: ws[y]=year_window(crop,weather[y],soil,temp_shift,gdd_shift)
        except ValueError as e: rejected[y]=str(e)
    # Do not silently jump over an incomplete recent year or a gap.
    candidates=[]
    if not all(y in ws for y in range(newest-2,newest+1)):
        raise ValueError("NO_THREE_CONSECUTIVE_COMPLETE_YEARS")
    h3=med_bounds([ws[y] for y in range(newest-2,newest+1)])
    for n in K["horizon_candidates"]:
        yy=list(range(newest-n+1,newest+1))
        if not all(y in ws for y in yy): continue
        full=[ws[y] for y in yy]; h=med_bounds(full)
        noise=max(abs(h[j]-med_bounds([ws[y] for y in yy if y!=drop])[j])
                  for drop in yy for j in range(4))
        drift=max(abs(h[j]-h3[j]) for j in range(4))
        candidates.append({"n":n,"years":yy,"bounds_raw":h,
                           "noise":noise,"drift":drift,
                           "passes":noise<=2 and drift<=3})
    passing=[c for c in candidates if c["passes"]]
    if passing: chosen=max(passing,key=lambda c:c["n"]);state="RECENT_CONTEXT_LOW"
    else:
        chosen=next((c for c in candidates if c["n"]==5),next(c for c in candidates if c["n"]==3))
        state="UNSTABLE_LOW"
    return {"state":state,"n":chosen["n"],"years":chosen["years"],
            "bounds":med_bounds([ws[y] for y in chosen["years"]],True),
            "candidates":candidates,"weather_age_years":year-newest,
            "knowledge_cutoff":cutoff,"rejected_years":rejected,
            "soil_scenario":soil,"temp_shift_C":temp_shift,"gdd_shift":gdd_shift}

def classify(crop,A,bounds):
    if A is None:return {"state":"NO_FACTUAL_DATE","penalty":None}
    d=date.fromisoformat(A); p=P[crop]
    if not p["calendar_start"]<=d.strftime("%m-%d")<=p["calendar_end"]:
        return {"state":"DOMAIN_NOT_COVERED","penalty":None}
    a,c,ce,b=[actual_day(v,d.year) for v in bounds]
    if d<a:return {"state":"EARLY","penalty":True,"side":"early","distance_days":(a-d).days}
    if d>b:return {"state":"LATE","penalty":True,"side":"late","distance_days":(d-b).days}
    return {"state":"CORE" if c<=d<=ce else "ACCEPTABLE","penalty":False,
            "side":"inside","distance_days":0}

def L(crop,side,d,severity="central"):
    if not finite(d) or d<0 or d>21: raise ValueError("OUT_OF_EXPERT_DOMAIN")
    if side=="inside":return 0.
    nodes=[0.]+P[crop][side]; i=min(int(d//7),2)
    x0=7*i; val=nodes[i]+(nodes[i+1]-nodes[i])*(d-x0)/7
    return val*{"low":0.,"central":1.,"high":2.}[severity]
def q(crop,A,bounds,severity="central"):
    c=classify(crop,A,bounds)
    if c["state"] in ("NO_FACTUAL_DATE","DOMAIN_NOT_COVERED"): raise ValueError(c["state"])
    return 1-L(crop,c["side"],c["distance_days"],severity)
def S_relative(y,qa,qb):
    if not finite(y) or y<=0:raise ValueError("ZERO_OR_INVALID_Y_FOR_RATIO")
    if not finite(qa) or qa<=0 or not finite(qb) or qb<0:raise ValueError("INVALID_RESPONSE")
    return y*(1-qb/qa)
def S_absolute(a_minus_b):
    if not finite(a_minus_b):raise ValueError("INVALID_ABSOLUTE_CONTRAST")
    return a_minus_b
def money(dy,price,area=None):
    if dy is None:return {"uah_ha":None,"uah_event":None,"state":"NO_PHYSICAL_EFFECT"}
    if not finite(price) or price<=0:return {"uah_ha":None,"uah_event":None,"state":"NO_ADMITTED_SAME_CROP_PRICE"}
    ph=dy*price
    return {"uah_ha":ph,"uah_event":ph*area if finite(area) and area>0 else None,
            "state":"COMPUTED_GROSS" if finite(area) and area>0 else "PER_HA_ONLY"}
def external_S(crop,A,y,bounds,price=8000,area=None):
    cls=classify(crop,A,bounds)
    if cls["state"] not in ("EARLY","LATE"):
        return dict(cls,S=None,reason="NO_CONTRAST_NO_PENALTY" if cls.get("penalty")==False else cls["state"])
    b=actual_day(bounds[0] if cls["side"]=="early" else bounds[3],date.fromisoformat(A).year).isoformat()
    vals=[]; detail=[]
    for sev in ("low","central","high"):
        qa=q(crop,A,bounds,sev);qb=q(crop,b,bounds,sev);v=S_relative(y,qa,qb)
        vals.append(v);detail.append({"severity":sev,"qA":qa,"qB":qb,"S":v})
    return dict(cls,A=A,B=b,profile=P[crop]["profile_id"],S=vals[1],
                S_min=min(vals),S_max=max(vals),detail=detail,
                money=money(vals[1],price,area),source="EXPERT_CLIMATE_CONDITIONAL",
                price=price,area=area)

def rain_flag(rmap,d,soil,crop):
    n=SOIL[soil]["rain_days"]
    vals=[rmap.get(d-timedelta(days=k),{}).get("rain") for k in range(1,n+1)]
    if not all(finite(x) and x>=0 for x in vals):return "UNKNOWN"
    total=sum(vals)
    if total<10 and (soil=="LIGHT" or crop=="RAPE_W"):return "DRY"
    if total>=40 and soil in ("MEDIUM","HEAVY"):return "WET"
    return "CLEAR"

def baseline_date(crop,year,history,bounds):
    valid=[r for r in history if r["crop"]==crop and r.get("completed",False)
           and r["sowing_year"]<year and r["sowing_year"]>=year-6
           and r.get("sowing_date") and r.get("available_at","9999")<f"{year}-01-01"]
    field=[r for r in valid if r.get("target_field",False)]
    def med_annual(v):
        yy=sorted(set(r["sowing_year"] for r in v))
        return statistics.median(statistics.median(coord(date.fromisoformat(r["sowing_date"]))
                   for r in v if r["sowing_year"]==y) for y in yy)
    if len(set(r["sowing_year"] for r in field))>=3:
        dd=med_annual(field);origin="FIELD_MEDIAN"
    elif len(set(r["field_id"] for r in valid))>=5 and len(set(r["sowing_year"] for r in valid))>=2:
        dd=med_annual(valid);origin="PEER_MEDIAN"
    elif field:
        latest=max(field,key=lambda r:r["sowing_date"]);dd=coord(date.fromisoformat(latest["sowing_date"]))
        origin="REPEAT_LAST_SCENARIO"
    else:dd=(bounds[1]+bounds[2])/2;origin="CLIMATE_MIDPOINT_SCENARIO"
    return actual_day(math.floor(dd+0.5),year),origin

def policies(crop,rows,training_bounds,history,soil="UNKNOWN",available_from=None,baseline_override=None,temp_shift=0):
    p=P[crop]; r=rows_by_date(rows);year=min(r).year
    if baseline_override is None:
        d0,origin=baseline_date(crop,year,history,training_bounds)
    else:
        md,origin=baseline_override
        d0=date.fromisoformat(f"{year}-{md}")
    available=date.fromisoformat(available_from) if available_from else date(year,1,1)
    d0=max(d0,available)
    start=max(actual_day(math.ceil((training_bounds[1]+training_bounds[2])/2)-3,year),available)
    end=date.fromisoformat(f"{year}-{p['calendar_end']}")
    thermal_start=None; chosen=None; flags=[]
    for d in dayrange(start,end):
        if p["winter"]:
            ok=actual_day(training_bounds[1],year)<=d<=actual_day(training_bounds[2],year)
            fallback_ok=actual_day(training_bounds[0],year)<=d<=actual_day(training_bounds[3],year)
        else:
            ok=thermal_run(r,d,p["tcore"],soil,temp_shift)
            fallback_ok=thermal_run(r,d,p["tacc"],soil,temp_shift)
        # Fallback is prospective, triggered at the predeclared core end.
        # It may never go back to a day already passed.
        planned_core_end=actual_day(training_bounds[2],year)
        if thermal_start is None and (ok or (d>=planned_core_end and fallback_ok)):
            thermal_start=d
        if thermal_start is not None:
            rf=rain_flag(r,d,soil,crop);flags.append([d.isoformat(),rf])
            if fallback_ok and (rf in ("CLEAR","UNKNOWN") or (d-thermal_start).days>=3):
                chosen=d; break
    if chosen is None:raise ValueError("POLICY_NO_FEASIBLE_DAY")
    if d0>end:raise ValueError("BASELINE_NO_FEASIBLE_DAY")
    return {"pi0_date":d0.isoformat(),"pi1_date":chosen.isoformat(),"pi0_origin":origin,
            "availability_assumed":available_from is None,"rain_trace":flags,
            "decision_reads_end_at_previous_day":True}

def BF(rows,crop,cutoff,exclude_event,field_id):
    cy=date.fromisoformat(cutoff).year
    v=[r for r in rows if r["crop"]==crop and r.get("completed")
       and r["event_id"]!=exclude_event and cy-10<=r["harvest_year"]<=cy
       and r.get("available_at","9999")<cutoff and finite(r.get("yield_t_ha")) and r["yield_t_ha"]>=0]
    field=[r for r in v if r["field_id"]==field_id]
    if len(set(r["harvest_year"] for r in field))>=2:
        v=field;origin="FIELD_HISTORY_SCALE";margin=.20
    else:
        peer=[r for r in v if r.get("context_compatible",False)]
        def enough(z):
            return len(z)>=6 and len(set(r["field_id"] for r in z))>=3 and len(set(r["harvest_year"] for r in z))>=2
        if enough(peer):v=peer;origin="MATCHED_FARM_CROP_SCALE";margin=.25
        elif enough(v):origin="GENERIC_FARM_CROP_SCALE";margin=.30
        else:raise ValueError("NO_INDEPENDENT_BF_SCALE")
    annual=[statistics.median(r["yield_t_ha"] for r in v if r["harvest_year"]==yy)
            for yy in sorted(set(r["harvest_year"] for r in v))]
    m=statistics.median(annual)
    if m<=0:raise ValueError("NONPOSITIVE_BF_SCALE")
    return {"central":m,"min":min(quantile(annual,.25),(1-margin)*m),
            "max":max(quantile(annual,.75),(1+margin)*m),"origin":origin,
            "event_ids":[r["event_id"] for r in v],"target_excluded":exclude_event not in [r["event_id"] for r in v],
            "is_forecast":False,"is_q1_scale_proxy":True}

def future_replay(crop,weather,eval_years,history,bf,soil="UNKNOWN",train_cutoff=None,mode="ROLLING_VALIDATION",temp_shift=0,gdd_shift=0):
    # train_cutoff=None: rolling held-out. An explicit prior-to-all-tests cutoff freezes an honest heldout design.
    rows=[]
    for year in eval_years:
        cutoff=train_cutoff or f"{year}-01-01"
        if mode not in ("ROLLING_VALIDATION","CURRENT_POLICY_SCENARIO"):raise ValueError("INVALID_F_MODE")
        if mode=="ROLLING_VALIDATION" and date.fromisoformat(cutoff).year>year:
            raise ValueError("TRAINING_CUTOFF_AFTER_TEST_START")
        hh=horizon(crop,weather,cutoff,soil,temp_shift,gdd_shift)
        # history may not use a date learned after the frozen cutoff
        hist=[r for r in history if r.get("available_at","9999")<cutoff]
        override=None
        if mode=="CURRENT_POLICY_SCENARIO":
            current_year=date.fromisoformat(cutoff).year+1
            bd,bo=baseline_date(crop,current_year,hist,hh["bounds"])
            override=(bd.strftime("%m-%d"),bo)
        po=policies(crop,weather[year],hh["bounds"],hist,soil,baseline_override=override,temp_shift=temp_shift)
        actual=year_window(crop,weather[year],soil,temp_shift,gdd_shift)
        vals={}
        for sev in ("low","central","high"):
            q0=q(crop,po["pi0_date"],actual["bounds"],sev)
            q1=q(crop,po["pi1_date"],actual["bounds"],sev)
            vals[sev]={"q0":q0,"q1":q1,"delta_q":q1-q0}
        rows.append({"year":year,"training_years":hh["years"],"training_bounds":hh["bounds"],
                     "outcome_bounds":actual["bounds"],**po,"profiles":vals})
    if not rows:raise ValueError("NO_SCENARIOS")
    dq={sev:statistics.mean(r["profiles"][sev]["delta_q"] for r in rows) for sev in ("low","central","high")}
    allv=[dq[sev]*bf[b] for sev in dq for b in ("min","central","max")]
    return {"F":bf["central"]*dq["central"],"F_min":min(allv),"F_max":max(allv),
            "delta_q":dq,"rows":rows,"weights":[1/len(rows)]*len(rows),
            "BF":bf,"state":"EXPERT_SCENARIO","mode":mode,
            "is_independent_policy_validation":mode=="ROLLING_VALIDATION",
            "is_forecast":False,"all_years_included":True}

def local_ratio_result(yobs,armA,armB,critical_unknown_count=0):
    if critical_unknown_count>1:raise ValueError("LOCAL_CRITICAL_UNKNOWNS")
    if len(armA)<2 or len(armB)<2:raise ValueError("INSUFFICIENT_INDEPENDENT_PEERS")
    ids=[r["field_id"] for r in armA+armB]
    if len(set(ids))!=len(ids):raise ValueError("NONINDEPENDENT_PEERS")
    def ratio(a,b):
        ma=statistics.median(x["yield_t_ha"] for x in a);mb=statistics.median(x["yield_t_ha"] for x in b)
        if ma<=0 or mb<=0:raise ValueError("INVALID_ARM_YIELD")
        return mb/ma
    R=ratio(armA,armB)
    rr=[ratio([r for r in armA if r["field_id"]!=fid],[r for r in armB if r["field_id"]!=fid]) for fid in ids]
    if max(rr)-min(rr)>.15:raise ValueError("LOCAL_LOO_UNSTABLE")
    if not 2/3<=R<=1.5:raise ValueError("LOCAL_MODEL_MISMATCH")
    u=.15 if critical_unknown_count else .05
    lo=min(rr+[R])*(1-u);hi=max(rr+[R])*(1+u)
    return {"R":R,"S":yobs*(1-R),"S_min":yobs*(1-hi),"S_max":yobs*(1-lo),
            "origin":"CONDITIONAL_LOCAL_MODEL","parent":"ASSOCIATION_ONLY","strength":"LOW",
            "residual_margin":u,"loo_ratios":rr}
