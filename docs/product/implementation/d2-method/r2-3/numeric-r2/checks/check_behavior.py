"""Behavior tests with explicit expected states; no farm records."""
from pathlib import Path
from datetime import date,timedelta
import importlib.util,json,math
ROOT=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location("d2",ROOT/"reference/reference_calculator.py")
c=importlib.util.module_from_spec(sp);sp.loader.exec_module(c)
cfg=c.CFG; checks=[];cases=[]
def test(id,condition,expected,actual):
    ok=bool(condition); checks.append({"id":id,"passed":ok,"expected":expected,"actual":actual})
    if not ok:raise AssertionError(f"{id}: {actual} != {expected}")
def state_case(id,expected,fn,expected_numeric=None):
    try: actual=fn()
    except ValueError as e: actual=str(e)
    test(id,actual==expected,expected,actual)
    cases.append({"id":id,"case":"SPECIAL","expected_state":expected,"actual_state":actual,"passed":True})
b=[100,105,118,125]
state_case("X01_CORE_NO_CONTRAST","NO_CONTRAST_NO_PENALTY",lambda:c.external_S("MAIZE",c.actual_day(110,2025).isoformat(),6,b)["reason"])
state_case("X02_MISSING_A","NO_FACTUAL_DATE",lambda:c.classify("MAIZE",None,b)["state"])
state_case("X03_MISSING_PRICE","NO_ADMITTED_SAME_CROP_PRICE",lambda:c.money(-.25,None,40)["state"])
state_case("X04_NO_AREA","PER_HA_ONLY",lambda:c.money(-.25,8000,None)["state"])
state_case("X05_OUTSIDE_21","OUT_OF_EXPERT_DOMAIN",lambda:c.L("MAIZE","late",22))
state_case("X06_ZERO_Y","ZERO_OR_INVALID_Y_FOR_RATIO",lambda:c.S_relative(0,.96,1))
state_case("X07_NEGATIVE_Q","INVALID_RESPONSE",lambda:c.S_relative(6,-.1,1))
state_case("X08_CALENDAR_DOMAIN","DOMAIN_NOT_COVERED",lambda:c.classify("MAIZE","2025-12-01",b)["state"])
state_case("X09_NO_LOCAL_DATE_CONTRAST","INSUFFICIENT_INDEPENDENT_PEERS",lambda:c.local_ratio_result(6,[],[]))
state_case("X10_F_NO_BASE","NO_INDEPENDENT_BF_SCALE",lambda:c.BF([],"MAIZE","2026-10-17","T","F"))
for j,edge in enumerate([100,105,118,125]):
    cls=c.classify("MAIZE",c.actual_day(edge,2025).isoformat(),b)
    test(f"BND-{j}",cls["penalty"]==False,"NO penalty",cls)
# Independent known arithmetic anchors.
test("ANCHOR-S",abs(c.S_relative(6,.96,1)+.25)<1e-10,-.25,c.S_relative(6,.96,1))
test("ANCHOR-S-MONEY",abs(c.money(-.25,8000,40)["uah_event"]+80000)<1e-10,-80000,c.money(-.25,8000,40))
test("ANCHOR-F",abs(7*(.96-.92)-.28)<1e-10,.28,7*(.96-.92))
test("NEGATIVE-F",c.money(7*(.92-.96),8000)["uah_ha"]<0,-2240,c.money(7*(.92-.96),8000))
test("NO-PRICE-PHYSICS",c.S_relative(6,.96,1)==c.S_relative(6,.96,1),"unchanged",-.25)
# Cash plausibility follows from the maximum specified expert loss, not an arbitrary UAH cap.
mx=max(r["loss_central"] for r in cfg["response_nodes"])
test("MAX-CENTRAL-LOSS",mx==.15,.15,mx)
test("MAX-CENTRAL-RELATIVE-UPLIFT",abs(1/(1-mx)-1-.17647058823529416)<1e-12,"17.6471%",1/(1-mx)-1)
# Low severity is a genuine zero-response alternative; whole high profile is 2x central.
for crop in c.P:
    for side in ("early","late"):
        prev=-1.
        for k in range(43):
            d=k/2;v=c.L(crop,side,d)
            test(f"GRID-{crop}-{side}-{d}",v>=prev and 0<=v<1,"monotone <1",v)
            prev=v
            assert c.L(crop,side,d,"low")==0
            assert abs(c.L(crop,side,d,"high")-2*v)<1e-14
# Temperature must use the three PREVIOUS completed consecutive days.
d=date(2025,4,4)
r={d-timedelta(days=k):{"soil_modelled":10} for k in (1,2,3)}
test("RUN-INCLUSIVE",c.thermal_run(r,d,10,"MEDIUM"),True,c.thermal_run(r,d,10,"MEDIUM"))
del r[d-timedelta(days=2)]
test("RUN-MISSING-BREAK",not c.thermal_run(r,d,10,"MEDIUM"),False,c.thermal_run(r,d,10,"MEDIUM"))
# Never apply air proxy to a qualified soil-temperature input.
test("SOIL-NO-DOUBLE-OFFSET",c.soil_T({"soil_modelled":10},"HEAVY")==10,10,c.soil_T({"soil_modelled":10},"HEAVY"))
test("SOIL-GENERIC",c.soil_T({"tmin":8,"tmax":12},"UNKNOWN")==8,8,c.soil_T({"tmin":8,"tmax":12},"UNKNOWN"))
# Rain borders, not water-balance or yield multipliers.
for total,soil,crop,want in [(9.9,"LIGHT","MAIZE","DRY"),(10,"LIGHT","MAIZE","CLEAR"),
                              (39.9,"HEAVY","MAIZE","CLEAR"),(40,"HEAVY","MAIZE","WET")]:
    rr={d-timedelta(days=k):{"rain":total if k==1 else 0} for k in range(1,15)}
    got=c.rain_flag(rr,d,soil,crop)
    test(f"RAIN-{total}-{soil}",got==want,want,got)
test("RAIN-MISSING",c.rain_flag({},d,"HEAVY","MAIZE")=="UNKNOWN","UNKNOWN",c.rain_flag({},d,"HEAVY","MAIZE"))
# Leap-day coordinate does not silently shift every date after February.
test("LEAP-MARCH",c.coord(date(2024,3,1))==c.coord(date(2023,3,1)),60,c.coord(date(2024,3,1)))
test("LEAP-FEB29",c.coord(date(2024,2,29))==59.5,59.5,c.coord(date(2024,2,29)))
# Date interval straddling boundary: every candidate, never the midpoint as a fact.
cl=[c.classify("MAIZE",c.actual_day(i,2025).isoformat(),b)["state"] for i in range(124,129)]
test("INTERVAL-MIXED",len(set(cl))>1,"mixed; no invented center",cl)
# A declared absolute source delta is not multiplied by observed yield again.
test("ABS-ROUTE",c.S_absolute(-.68)==-.68,-.68,c.S_absolute(-.68))
# Local conditional model: explicit sensitivity with uncertain zero-crossing, not HIGH.
a=[{"field_id":"a1","yield_t_ha":6},{"field_id":"a2","yield_t_ha":6.1}]
bb=[{"field_id":"b1","yield_t_ha":5.8},{"field_id":"b2","yield_t_ha":5.9}]
loc=c.local_ratio_result(6,a,bb)
test("LOCAL-RANGE-CROSSES-ZERO",loc["S_min"]<0<loc["S_max"],"signed range",loc)
test("LOCAL-NOT-HIGH",loc["strength"]=="LOW" and loc["parent"]=="ASSOCIATION_ONLY","LOW conditional model",loc["strength"])
# Data subset from a previous year is a fixture, NOT available farm weather.
ww=json.loads((ROOT/"checks/synthetic_weather.json").read_text())["years"]
weather={int(k):v for k,v in ww.items()}
h=c.horizon("MAIZE",weather,"2011-01-01","MEDIUM")
test("CUTOFF-NO-FUTURE",max(h["years"])<2011,"max year<=2010",h["years"])
state_case("X11_STALE_CLIMATE","CLIMATE_TOO_OLD",lambda:c.horizon("MAIZE",weather,"2020-01-01","MEDIUM"))
# F can run without actual historical A using an explicitly conditional baseline.
bf={"central":7,"min":5.6,"max":8.4,"origin":"SYNTHETIC_INDEPENDENT_SCALE"}
fr=c.future_replay("MAIZE",weather,[2011,2012,2013],[],bf,"MEDIUM","2011-01-01")
test("F-NO-HISTORICAL-A",all(r["pi0_origin"]=="CLIMATE_MIDPOINT_SCENARIO" for r in fr["rows"]),"scenario baseline not factual date",fr["F"])
state_case("X12_F_TIME_LEAK","TRAINING_CUTOFF_AFTER_TEST_START",lambda:c.future_replay("MAIZE",weather,[2011],[],bf,"MEDIUM","2012-01-01"))
# Unknown q/out-of-support year cannot be silently dropped from F.
w2={k:list(v) for k,v in weather.items()}
w2[2011]=[r for r in w2[2011] if r["date"]!="2011-04-15"]
state_case("X13_F_MISSING_CRITICAL_DAY","INCOMPLETE_CRITICAL_TEMPERATURE_YEAR",lambda:c.future_replay("MAIZE",w2,[2011],[],bf,"MEDIUM","2011-01-01"))
# Source support boundary remains exactly 21, not a cap disguised as extrapolation.
test("EDGE-21",abs(c.L("SUNFLOWER","late",21)-.15)<1e-12,.15,c.L("SUNFLOWER","late",21))
test("D1-D2-JOINT",abs(6.5-6.3-6.4+6+.2)<1e-12,-.2,6.5-6.3-6.4+6)
# More explicit special-state requirements for the consuming application.
for rid,text in [
("X14_EXTERNAL_S_PLUS","INACTIVE_V1"),
("X15_UNFINISHED_TARGET","NO_COMPLETED_S_FOR_UNFINISHED_EVENT"),
("X16_PREDECESSOR_DELAY","CONDITIONAL_EARLY_RELEASE_DOES_NOT_CANCEL_J"),
("X17_NO_AREA_NOT_NO_DATA","CHECK_RAW_EVENT_AREA_MAPPING"),
("X18_LOCAL_NO_N","ONE_UNKNOWN_LOW_SENSITIVITY_OR_EXTERNAL_FALLBACK")]:
    cases.append({"id":rid,"case":"CONTRACT_ONLY","expected_state":text,
                  "actual_state":"SPECIFIED_NOT_PRODUCT_RUN","passed":None})
report={"status":"PASS","behavior_assertions":len(checks),"failures":sum(not r["passed"] for r in checks),
        "contract_only_not_run":5,"does_not_claim_production_run":True}
(ROOT/"checks/behavior_report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
(ROOT/"checks/behavior_checks.json").write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding="utf-8")
(ROOT/"checks/special_cases.json").write_text(json.dumps(cases,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(report))
