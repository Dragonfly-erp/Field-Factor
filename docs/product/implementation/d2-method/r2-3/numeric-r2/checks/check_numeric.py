"""Independent Decimal check: no import of reference_calculator, no recycled PASS flags."""
from decimal import Decimal, getcontext
from datetime import date,timedelta
from pathlib import Path
import json, statistics, sys
getcontext().prec=40
ROOT=Path(__file__).resolve().parents[1]
cfg=json.loads((ROOT/"machine/d2_numeric_rules_r2.json").read_text(encoding="utf-8"))
vec=json.loads((ROOT/"checks/test_vectors.json").read_text(encoding="utf-8"))
P={x["id"]:x for x in cfg["profiles"]}
D=lambda x:Decimal(str(x))
def q_from_distance(crop,side,d,mult=1):
    if not 0<=d<=21:raise ValueError("OUT_OF_EXPERT_DOMAIN")
    if side=="inside":return D(1)
    knots=[D(0)]+[D(x) for x in P[crop][side]]
    i=min(d//7,2)
    loss=knots[i]+(knots[i+1]-knots[i])*D(d-7*i)/D(7)
    return D(1)-loss*D(mult)
def response_at(crop,iso,bounds,mult):
    d=date.fromisoformat(iso);year=d.year
    aa=date(2001,1,1)+timedelta(days=int(bounds[0])-1)
    bb=date(2001,1,1)+timedelta(days=int(bounds[3])-1)
    a=date(year,aa.month,aa.day);b=date(year,bb.month,bb.day)
    if d<a:return q_from_distance(crop,"early",(a-d).days,mult)
    if d>b:return q_from_distance(crop,"late",(d-b).days,mult)
    return D(1)
checks=[]; expected=[]
def check(name,got,want,tol=D("1e-8")):
    ok=abs(D(got)-D(want))<=tol
    checks.append({"id":name,"passed":ok,"actual":float(got),"expected":float(want)})
    if not ok:raise AssertionError(name)
for v in vec:
    cid=v["crop"];out=v["output"]
    if v["case"]!="F":
        yy=D(v["Yobs"])
        effects=[]
        for lab,m in [("low",0),("central",1),("high",2)]:
            qa=response_at(cid,v["A"],v["bounds"],m)
            qb=response_at(cid,v["B"],v["bounds"],m)
            val=yy-yy*qb/qa
            detail=next(x for x in out["detail"] if x["severity"]==lab)
            check(v["id"]+"-"+lab+"-qA",detail["qA"],qa)
            check(v["id"]+"-"+lab+"-qB",detail["qB"],qb)
            check(v["id"]+"-"+lab+"-effect",detail["S"],val)
            effects.append(val)
        mid=effects[1];lo=min(effects);hi=max(effects)
    else:
        # Independently recover the field-history scale from timestamped records.
        ys=[r for r in v["yield_history"] if r["event_id"]!=v["excluded_target_event_id"]
            and r["crop"]==cid and r["available_at"]<v["cutoff"] and r["completed"]]
        annual=[statistics.median(D(r["yield_t_ha"]) for r in ys if r["harvest_year"]==y)
                for y in sorted(set(r["harvest_year"] for r in ys))]
        bf=statistics.median(annual)
        check(v["id"]+"-independent_BF",v["BF"]["central"],bf)
        diffs={}
        for lab,m in [("low",0),("central",1),("high",2)]:
            vv=[]
            for r in out["rows"]:
                q0=response_at(cid,r["pi0_date"],r["outcome_bounds"],m)
                q1=response_at(cid,r["pi1_date"],r["outcome_bounds"],m)
                check(v["id"]+f"-{r['year']}-{lab}-q0",r["profiles"][lab]["q0"],q0)
                check(v["id"]+f"-{r['year']}-{lab}-q1",r["profiles"][lab]["q1"],q1)
                vv.append(q1-q0)
                assert max(r["training_years"])<r["year"]
            diffs[lab]=sum(vv,D(0))/D(len(vv))
        mid=bf*diffs["central"]
        envelope=[b*dd for b in [D(v["BF"]["min"]),bf,D(v["BF"]["max"])] for dd in diffs.values()]
        lo=min(envelope);hi=max(envelope)
    typ="F" if v["case"]=="F" else "S"
    check(v["id"]+"-central",out[typ],mid)
    check(v["id"]+"-min",out[typ+"_min"],lo)
    check(v["id"]+"-max",out[typ+"_max"],hi)
    for tag,val in [("min",lo),("central",mid),("max",hi)]:
        check(v["id"]+"-"+tag+"-uah_ha",out["uah_ha_"+tag],val*D(v["P"]))
        check(v["id"]+"-"+tag+"-uah_event",out["uah_event_"+tag],val*D(v["P"])*D(v["area_ha"]))
    expected.append({"id":v["id"],"delta_y":str(mid),"min":str(lo),"max":str(hi),
                     "uah_ha":str(mid*D(v["P"]))})
report={"status":"PASS","method":"Independent Decimal interpolation, denominator, F scale, money and range",
        "vectors":len(vec),"numeric_assertions":len(checks),"failures":sum(not x["passed"] for x in checks),
        "not_verified":["actual farm producer","real 1991–2024 weather files","production activation","UI"]}
(ROOT/"checks/independent_expected.json").write_text(json.dumps(expected,indent=2),encoding="utf-8")
(ROOT/"checks/independent_numeric_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
(ROOT/"checks/independent_numeric_checks.json").write_text(json.dumps(checks,indent=2),encoding="utf-8")
print(json.dumps(report))
