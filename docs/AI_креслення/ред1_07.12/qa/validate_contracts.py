#!/usr/bin/env python3
"""Offline acceptance of contract fixtures. Standard library; jsonschema is optional."""
from copy import deepcopy
from datetime import date
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))
def canonical(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
def digest(data):
    return sha256(canonical(data).encode()).hexdigest()
def check(condition, message):
    if not condition:
        raise ValueError(message)
def named(items, key):
    index = {i[key]: i for i in items}
    check(len(index) == len(items), "Duplicate " + key)
    return index

SCHEMAS = {s:read(f"contracts/{s}.schema.json") for s in ("program_result","human_view","human_action")}
# The portable checker accepts only the keywords used in the three bundled schemas.
# When jsonschema is installed the same fixtures also run through Draft202012Validator.
try:
    from jsonschema import Draft202012Validator, FormatChecker
except ImportError:
    official_validators = {}
else:
    official_validators = {}
    for name, spec in SCHEMAS.items():
        Draft202012Validator.check_schema(spec)
        official_validators[name] = Draft202012Validator(spec, format_checker=FormatChecker())

KEYWORDS = set("$schema $id title $ref $defs const enum type minLength minimum minItems uniqueItems items properties required additionalProperties oneOf pattern format".split())
def portable(value, node, spec):
    check(not (set(node) - KEYWORDS), "Unsupported schema keyword")
    if "$ref" in node:
        link=node["$ref"]
        check(link.startswith("#/$defs/"), "Only local definitions are supported")
        portable(value,spec["$defs"][link.split("/")[-1]],spec)
    if "const" in node: check(node["const"] == value, "const mismatch")
    if "enum" in node: check(value in node["enum"], "enum mismatch")
    if "type" in node:
        allowed = {"object":dict,"array":list,"string":str,"integer":int,"number":(int,float),"null":type(None)}
        check(isinstance(value,allowed[node["type"]]) and not isinstance(value,bool), "wrong JSON type")
    if isinstance(value,dict):
        check(set(node.get("required",[])) <= set(value), "missing required field")
        if node.get("additionalProperties") is False:
            check(set(value) <= set(node["properties"]), "undeclared field")
        for k,p in node.get("properties",{}).items():
            if k in value: portable(value[k],p,spec)
    if isinstance(value,list):
        check(len(value)>=node.get("minItems",0),"array too short")
        if node.get("uniqueItems"): check(len(set(map(canonical,value)))==len(value),"duplicate array value")
        if "items" in node:
            for item in value: portable(item,node["items"],spec)
    if isinstance(value,str):
        check(len(value)>=node.get("minLength",0),"empty string")
        if "pattern" in node: check(re.search(node["pattern"],value) is not None,"pattern mismatch")
        if node.get("format")=="date":
            check(re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}",value) is not None,"expected full ISO date")
            date.fromisoformat(value)
    if "minimum" in node: check(value>=node["minimum"],"below minimum")
    if "oneOf" in node:
        hits=0
        for opt in node["oneOf"]:
            try: portable(value,opt,spec)
            except ValueError: continue
            hits+=1
        check(hits==1, "expected exactly one compatible shape")

def schema(name, record):
    portable(record,SCHEMAS[name],SCHEMAS[name])
    if name in official_validators:
        err = next(official_validators[name].iter_errors(record),None)
        check(err is None, str(err))

def scope_check(farm, fields, scope):
    check(farm==scope["farm_id"] and set(fields)<=set(scope["field_ids"]),"foreign farm or field")
def dates(value, known):
    if value is None: return
    if isinstance(value,str):
        check(value<=known,"fact occurs after it was known")
    elif value["precision"]=="approximate":
        check(value["date"]<=known,"invalid estimated event date")
    elif value["precision"]=="interval":
        check(value["start"]<=value["end"]<=known,"invalid event interval")
def ensure_closed(ids, index):
    check(set(ids) <= set(index),"unresolved reference "+str(set(ids)-set(index)))
def date_or_before(row, on):
    check(row["known_at"]<=on,"record was not yet known at run time")
    dates(row["observed_on"],row["known_at"])

def price_event(b):
    area=b["scope_kind"]
    check(b["effective_until"] is None or b["effective_until"]>=b["effective_from"],"invalid correction validity interval")
    check((area=="field")==bool(b["field_ids"]),"field-scoped correction needs explicit fields")
    check((area=="purchase")==bool(b["purchase_id"]),"purchase scope/identifier mismatch")
    if b["field"] in ("price","rate"):
        for val in (b["before"],b["after"]):
            check("value" in val,"numeric local override needs typed value")
            if b["field"]=="price": check(bool(val["currency"]),"price without currency")
        check(b["before"]["unit"]==b["after"]["unit"],"normalize units or use an explicit conversion record")
        check(b["before"]["currency"]==b["after"]["currency"],"normalize currency or use an explicit conversion record")
    check(b["new_version"]==b["base_version"]+1,"correction must append one version")
def action(record, programs, events, raw):
    schema("human_action",record)
    b=record["body"]
    if b["action_type"]=="activate_shared_rule":
        check(b["to_version"]==b["from_version"]+1,"activation version mismatch")
        check(any((p["payload"].get("knowledge_candidate") or {}).get("candidate_id")==b["candidate_id"] for p in programs.values()),"unknown global candidate")
        return
    if b["action_type"] in ("select_option","save_option","decline_option","accept_plan","accept_budget"):
        target=b["target_result"]
        p=programs[target["result_id"]]
        check(all(p[k]==v for k,v in target.items()),"stale selection target")
        check(p["scope"]["farm_id"]==b["farm_id"],"foreign selection")
        if b["action_type"] in ("accept_plan","accept_budget"):
            selected = events[b["selection_event_id"]]["body"]
            check(selected["farm_id"]==b["farm_id"] and selected["action_type"]=="select_option","invalid baseline decision")
            if b["action_type"]=="accept_budget":
                check(p["moment"]=="budget" and p["payload"]["selection_event_id"]==b["selection_event_id"],"incompatible budget version")
            else:check(selected["target_result"]==target,"incompatible chosen plan")
        else:
            options=named(p["payload"]["options"],"option_id")
            check(b["option_id"] in options,"unoffered option")
            offer=options[b["option_id"]]
            if b["action_type"]=="select_option":
                check(offer["feasibility"] in ("conditional","feasible") and not offer["blocking_constraints"],"selected infeasible or unchecked option")
                check(set(offer["unknown_constraints"])<=set(b["acknowledged_unknown_ids"]),"unacknowledged uncertainty")
        check(p["created_on"]<=record["recorded_on"],"selection before recommendation")
        return
    source=raw[b["source_id"]]["source"]
    check(source["farm_id"]==b["farm_id"],"foreign correction/execution source")
    if b["action_type"]=="local_correction":
        price_event(b)
        for event_id in b["frozen_decisions"]:
            chosen=events[event_id]["body"]
            check(chosen["farm_id"]==b["farm_id"],"foreign frozen decision")
        return
    sel=events[b["selection_event_id"]]["body"]
    check(sel["farm_id"]==b["farm_id"],"foreign execution selection")
    p=programs[sel["target_result"]["result_id"]]
    o=next(o for o in p["payload"]["options"] if o["option_id"]==sel["option_id"])
    check(set(b["field_ids"])<=set(o["field_ids"]),"execution outside selected fields")
    dates(b["occurred_on"],record["recorded_on"])

def shown(m):
    if m["state"] in ("observed","calculated"):
        return str(m["value"]).replace(".",",")+" "+m["unit"]+(" · Орієнтовно, за робочою базою" if m.get("input_status")=="provisional" else "")
    if m["state"]=="fixed_assumption":
        return "Орієнтовно · зафіксовано "+str(m["value"]).replace(".",",")+" "+m["unit"]+". За умови: "+"; ".join(m["premises"])+". "+m["applicability"]
    if m["state"]=="estimate":
        return "Орієнтовно "+str(m["low"]).replace(".",",")+"–"+str(m["high"]).replace(".",",")+" "+m["unit"]+". За умови: "+"; ".join(m["premises"])+". "+m["applicability"]
    if m["state"]=="unknown":
        return "Невідомо ("+m["expected_unit"]+"). Причина: "+m["reason"]+". Потрібно: "+"; ".join(m["needed"])+"."
    return m["text"]

def pair(p,v,raw):
    schema("program_result",p); schema("human_view",v)
    head="schema_version result_id revision run_id moment form scope snapshot_id example_mode".split()
    check(all(p[k]==v[k] for k in head),"view has another identity or version")
    check(digest(p)==v["program_sha256"],"view does not match machine output")
    ss=named(p["sources"],"source_id")
    ee=named(p["read_evidence"],"evidence_id")
    cc=named(p["claims"],"claim_id")
    for k,s in ss.items():
        check(raw[k]["source"]==s,"source version or origin differs")
        if s["scope_kind"]=="farm": check(s["farm_id"]==p["scope"]["farm_id"],"foreign source in envelope")
        else: check(s["farm_id"] is None,"invalid shared source scope")
    check(digest([raw[k] for k in sorted(ss)])==p["snapshot_id"],"source snapshot differs")
    for row in ee.values():
        scope_check(row["farm_id"],row["field_ids"],p["scope"])
        ensure_closed(row["source_ids"],ss); ensure_closed(row["depends_on"],ee)
        check(row["evidence_id"] not in row["depends_on"],"self-dependency")
        date_or_before(row,p["created_on"])
        m=row["measure"]; state=m["state"]; kind=row["kind"]
        if state=="estimate":
            check(kind in ("effect_estimate","assumption") and m["low"]<=m["high"],"invalid estimate")
        if state=="fixed_assumption":
            check(kind=="assumption" and m["selection_source_id"] in row["source_ids"],"working scalar lacks explicit source or has wrong evidence type")
        if state=="observed":check(kind=="fact","observation is not a fact")
        if state=="calculated":
            check(kind=="calculation" and row["method"] is not None and row["method"]["tool_readiness"]=="verified" and row["depends_on"],"unverified calculation or missing inputs")
        if kind=="effect_estimate": check(state in ("estimate","qualitative","unknown"),"effect certainty conflict")
        if kind=="unknown": check(state=="unknown","unknown encoded as value")
    visited=set()
    def visit(k,path):
        if k in visited:return
        check(k not in path,"evidence dependency cycle")
        for child in ee[k]["depends_on"]:visit(child,path|{k})
        visited.add(k)
    for k in ee:visit(k,set())
    limited=p["payload"].get("outcome")=="limited"
    if not limited:check(bool(ee) and all(c["evidence_ids"] for c in cc.values()) and bool(p["handoffs"]),"normal outcome needs evidence and consumer")
    if limited:check(v["availability"] in ("partial","unavailable"),"limited outcome claims complete availability")
    for c in cc.values():ensure_closed(c["evidence_ids"],ee)
    for h in p["handoffs"]:
        ensure_closed(h["claim_ids"],cc); ensure_closed(h["evidence_ids"],ee)
    ids_seen=set()
    for section in v["sections"]:
        ids=section["claim_ids"]; ids_seen.update(ids); ensure_closed(ids,cc)
        check(section["paragraphs"]==[cc[i]["statement"] for i in ids],"human assertion differs from machine assertion")
        union=list(dict.fromkeys(e for i in ids for e in cc[i]["evidence_ids"]))
        check(section["evidence_ids"]==union,"human evidence links differ")
    check(ids_seen==set(cc),"view omits a material claim")
    cards=named(v["cards"],"evidence_id")
    check(set(ee)==set(cards),"view omitted or added evidence")
    for k,r in ee.items():
        c=cards[k]
        check(all(c[j]==r[j] for j in ["label","kind","source_ids","field_ids","zone","observation_season","observed_on","known_at","method"]),"evidence identity differs")
        check(c["value_text"]==shown(r["measure"]),"display hides or changes the quantity/status")
    return ee

def quantity(ee,k):return ee[k]["measure"]
def amount(q):return Decimal(str(q["value"]))
def limits(q):
    if q["state"]=="estimate":return Decimal(str(q["low"])),Decimal(str(q["high"]))
    return amount(q),amount(q)
def price_calc(d,ee):
    lines=named(d["lines"],"line_id")
    holes=set(); sums={"committed":[],"conditional":[]}; physical={}
    for k,r in lines.items():
        check(d["price_base_id"]==r["price_base_id"],"mixed price bases")
        ensure_closed(r["depends_on"],lines)
        op=r["physical_operation_id"]
        if op:
            covered=physical.setdefault(op,set())
            overlap=covered & set(r["covered_components"])
            check(not overlap,"duplicate component of the same physical operation")
            covered.update(r["covered_components"])
        ns=[r[n+"_evidence_id"] for n in ("quantity","price","amount")]
        ensure_closed(ns,ee)
        qty,price,money=[quantity(ee,i) for i in ns]
        basis=r["unit_basis"]
        for unit,q in zip(("quantity_unit","price_unit","amount_unit"),(qty,price,money)):
            check(basis[unit]==q.get("unit",q.get("expected_unit")),"incompatible price or quantity unit")
        scale=Decimal(str(basis["units_per_price_unit"]))
        check(scale>0,"invalid unit conversion")
        if qty["state"]=="unknown" or price["state"]=="unknown":
            check(money["state"]=="unknown","unknown row amount was imputed")
        if money["state"]=="unknown":holes.add(k);continue
        check("estimate" not in (qty["state"],price["state"],money["state"]),"an indicative range cannot enter the selected budget")
        provisional="fixed_assumption" in (qty["state"],price["state"]) or any(v.get("input_status")=="provisional" for v in (qty,price))
        check(money["state"]=="calculated","budget requires one computed amount per known row")
        check(money.get("input_status")==("provisional" if provisional else "recorded"),"line lacks provenance of the one working value")
        check(set(ns[:2])<=set(ee[ns[2]]["depends_on"]),"missing line operands")
        products=[a*b/scale for a in limits(qty) for b in limits(price)]
        check(limits(money)==(min(products),max(products)),"line amount differs from its operands")
        sums[r["category"]].append((limits(money),provisional))
    check(holes==set(d["unknown_line_ids"]),"unknown line inventory mismatch")
    check((d["total_status"]=="partial")==bool(holes),"budget completeness mismatch")
    for kind,values in sums.items():
        key=d["known_"+kind+"_evidence_id"]
        if not values:
            check(key is None or quantity(ee,key)["state"]=="unknown","no known rows shown as known zero")
        else:
            check(key is not None,"missing subtotal")
            q=quantity(ee,key)
            status="provisional" if any(provisional for _,provisional in values) else "recorded"
            check(q["state"]=="calculated" and q.get("input_status")==status,"budget subtotal must be one sum with declared working price status")
            bounds=tuple(sum(bounds[side] for bounds,_ in values) for side in (0,1))
            check(limits(q)==bounds,"subtotal mismatch")

def semantic(p,ee,programs,events):
    scope=p["scope"]; d=p["payload"]; moment=p["moment"]
    for target in p["parent_results"]:
        parent=programs[target["result_id"]]
        check(all(parent[k]==v for k,v in target.items()),"stale parent revision")
        check(parent["scope"]["farm_id"]==scope["farm_id"],"cross-tenant parent")
        check(parent["created_on"]<=p["created_on"],"parent was not yet known")
    if d.get("outcome")=="limited":
        ensure_closed(d["available_evidence_ids"],ee)
        check(set(d["available_evidence_ids"])==set(ee),"limited evidence inventory incomplete")
        return
    if moment=="intake":
        ensure_closed(d["available_source_ids"],named(p["sources"],"source_id"))
        ensure_closed(d["missing_evidence_ids"],ee)
        check(all(quantity(ee,k)["state"]=="unknown" for k in d["missing_evidence_ids"]),"missing inventory mislabeled")
    elif moment=="analysis":
        ensure_closed(d["field_factor_evidence_ids"]+[d["unattributed_evidence_id"]],ee)
        for f in d["factors"]:
            scope_check(scope["farm_id"],f["field_ids"],scope); ensure_closed(f["evidence_ids"],ee)
    elif moment=="planning":
        named(d["options"],"option_id"); ensure_closed(d["constraint_evidence_ids"],ee)
        for o in d["options"]:
            scope_check(scope["farm_id"],o["field_ids"],scope); ensure_closed(o["evidence_ids"],ee)
            ensure_closed(o["blocking_constraints"]+o["unknown_constraints"],ee)
            if o["blocking_constraints"]:check(o["feasibility"]=="infeasible","hard constraint ignored")
            if o["feasibility"]=="feasible":check(not o["unknown_constraints"],"unknown constraints hidden")
            if o["execution"]["kind"]=="data_collection":
                ensure_closed([o["execution"]["sample_count_evidence_id"]],ee)
    elif moment in ("budget","season"):
        event_id=d["selection_event_id"] if moment=="budget" else d["baseline_selection_event_id"]
        selected=events[event_id]; b=selected["body"]
        check(b["action_type"]=="select_option" and b["farm_id"]==scope["farm_id"] and selected["recorded_on"]<=p["created_on"],"invalid human selection")
        if moment=="season":ensure_closed(d["observation_evidence_ids"],ee)
        else:
            selected_plan=programs[b["target_result"]["result_id"]]["payload"]
            check(d["scenario_id"]==selected_plan["scenario_id"],"different scenario")
            chosen=next(o for o in selected_plan["options"] if o["option_id"]==b["option_id"])
            for r in d["lines"]:
                check(r["field_id"] in chosen["field_ids"],"budget outside selected option")
                ensure_closed([r["unit_basis"]["source_id"]],named(p["sources"],"source_id"))
            ensure_closed(d["resource_constraint_evidence_ids"],ee);price_calc(d,ee)
    else:
        ensure_closed(d["planned_evidence_ids"]+d["actual_evidence_ids"],ee)
        check(all(ee[k]["kind"]=="fact" for k in d["actual_evidence_ids"]),"review needs actual facts")
        if d["knowledge_candidate"]: ensure_closed(d["knowledge_candidate"]["evidence_ids"],ee)

def fixtures():
    raw=read("examples/synthetic_inputs.json")
    batch=[]
    for path in sorted((ROOT/"examples").glob("*.program.json")):
        p=read(path); v=read(str(path).replace(".program.json",".view.json")); batch.append((p,v))
    programs=named([p for p,v in batch],"result_id")
    events=named(read("examples/human_actions.json"),"event_id")
    check([p["moment"] for p,v in batch]==["intake","analysis","planning","budget","season","review"],"missing moment")
    for event in events.values():action(event,programs,events,raw)
    for p,v in batch: semantic(p,pair(p,v,raw),programs,events)
    return raw,batch,programs,events

def fixture_replay(raw,batch):
    # Dates and operands here are fixture assertions, not universal agronomic rules.
    ee={}
    for p,v in batch:
        ee.update(named(p["read_evidence"],"evidence_id"))
    src=lambda k:raw[k]["records"]
    expected={"EA":src("hist")["yield_A"],"EM":src("hist")["peer_median"],"EP":src("soil")["pH_KCl"],"EB":src("constraint")["amount"],"EQ":src("quote")["after"],"EN":src("scheme")["samples"],"EDEL":src("scheme")["deliveries"],"EAC":src("close")["actual_samples"],"EAT":src("close")["actual_invoice"]}
    for k,v in expected.items():check(quantity(ee,k)["value"]==v,"fixture value differs from source "+k)
    check(quantity(ee,"EF")["value"]==expected["EA"]/expected["EM"],"productivity comparison cannot be replayed")
    check(quantity(ee,"EL")["state"]=="unknown","one year cannot establish multi-year index")
    check(quantity(ee,"EE")["low"]==src("draft_price")["lower"] and quantity(ee,"EE")["high"]==src("draft_price")["upper"],"estimate source mismatch")

def exercises(raw,batch,programs,events):
    checks=[]
    def attempt(name,fn,expect):
        try:fn()
        except (ValueError,KeyError,StopIteration,TypeError,IndexError) as exc:
            if expect:raise ValueError(name+": "+str(exc)) from exc
        else:check(expect,"negative test accepted: "+name)
        checks.append(name)
    def edit_case(pos,edit,name,expect=False,rebind=True):
        p,v=deepcopy(batch[pos]);edit(p,v)
        if rebind:v["program_sha256"]=digest(p)
        attempt(name,lambda:semantic(p,pair(p,v,raw),programs,events),expect)
    def act(name,id,changes,expect):
        ev=deepcopy(events[id]);ev["body"].update(changes)
        attempt(name,lambda: action(ev,programs,events,raw),expect)
    edit_case(0,lambda p,v:p["read_evidence"][0].update(farm_id="foreign"),"foreign evidence")
    edit_case(0,lambda p,v:v["scope"].update(farm_id="foreign"),"cross-farm human view")
    edit_case(1,lambda p,v:p["read_evidence"][4]["method"].update(tool_readiness="direct_only"),"direct-only calculation")
    edit_case(1,lambda p,v:p["read_evidence"][5]["measure"].update(value=0),"unknown plus numeric zero")
    edit_case(1,lambda p,v:v["sections"][0]["paragraphs"].__setitem__(0,"Доведено причину."),"view-only assertion")
    edit_case(2,lambda p,v:p["read_evidence"][1]["measure"].pop("premises"),"estimate missing premises")
    edit_case(2,lambda p,v:v["cards"][1].update(value_text="750 грн/пробу"),"estimate displayed as fact")
    edit_case(2,lambda p,v:p["read_evidence"][1]["measure"].update(low=900),"reversed estimate")
    edit_case(3,lambda p,v:p["payload"]["lines"][0].update(price_base_id="another-base"),"mixed price bases")
    edit_case(3,lambda p,v:p["payload"].update(total_status="complete"),"unknown line hidden")
    edit_case(3,lambda p,v:p["payload"].update(selection_event_id="EC-01"),"correction cannot choose plan")
    edit_case(4,lambda p,v:p["payload"].update(plan_change="accepted"),"AI silently accepted plan")
    edit_case(5,lambda p,v:p["payload"]["knowledge_candidate"].update(status="active"),"AI activated rule")
    edit_case(0,lambda p,v:v.update(program_sha256="0"*64),"view points to a different result digest",rebind=False)
    act("farm-wide price correction","EC-01",dict(scope_kind="farm",field_ids=[],purchase_id=None),True)
    act("purchase-specific price","EC-01",dict(scope_kind="purchase",field_ids=[],purchase_id="DEMO-ORDER"),True)
    act("farm correction with fake field subset","EC-01",dict(scope_kind="farm"),False)
    act("untyped price override","EC-01",dict(after=dict(text="800")),False)
    act("price currency missing","EC-01",dict(after=dict(value=800,unit="грн/пробу",currency=None)),False)
    act("choice with unknown reason","ES-01",dict(reason=None),True)
    act("stale choice","ES-01",dict(target_result={**events["ES-01"]["body"]["target_result"],"revision":2}),False)
    for mode in [None,{"precision":"season","season":"2027"},{"precision":"approximate","date":"2027-02-10"},{"precision":"interval","start":"2027-02-06","end":"2027-02-20"}]:
        act("completed with "+str(mode),"EX-01",dict(occurred_on=mode),True)
    act("future execution","EX-01",dict(occurred_on="2027-04-03"),False)
    edit_case(0,lambda p,v:(p["read_evidence"][0].update(observed_on=None),v["cards"][0].update(observed_on=None)),"observation with unknown date",True)
    edit_case(0,lambda p,v:(p["read_evidence"][0].update(observed_on={"precision":"season","season":"2026"}),v["cards"][0].update(observed_on={"precision":"season","season":"2026"})),"observation known only to season",True)
    edit_case(0,lambda p,v:p["read_evidence"][0].update(known_at="2027-12-01"),"future evidence leak")
    active={"schema_version":"1.0.0","event_id":"simulated-owner-decision","actor_id":"demo-owner","recorded_on":"2027-07-01","body":{"action_type":"activate_shared_rule","role":"owner","rule_id":"demo-policy","candidate_id":"DEMO-K1","from_version":1,"to_version":2,"reason":"Тест дозволу за наявності окремого рішення.","review_record":"demo-review","scope":"shared"}}
    attempt("owner activation shape",lambda:action(active,programs,events,raw),True)
    active["body"]["role"]="consultant"
    attempt("consultant cannot activate shared rule",lambda:action(active,programs,events,raw),False)
    working=read("examples/limits/provisional_budget.program.json")
    work_view=read("examples/limits/provisional_budget.view.json")
    attempt("paired, sourced working-price budget",lambda:semantic(working,pair(working,work_view,raw),programs,events),True)
    selected=next(r for r in working["read_evidence"] if r["evidence_id"]=="EQ")["measure"]
    attempt("replay the consultant-selected scalar",lambda:check(selected["value"]==raw[selected["selection_source_id"]]["records"]["selected"],"selection differs from record"),True)
    # All six moments allow a truthful envelope even when every input is missing.
    limit=read("examples/limits/budget.program.json")
    limit_view=read("examples/limits/budget.view.json")
    for original,_ in batch:
        lp,lv=deepcopy(limit),deepcopy(limit_view)
        for k in ("moment","form"):lp[k]=original[k];lv[k]=original[k]
        lv["program_sha256"]=digest(lp)
        attempt("limited payload for "+lp["moment"],lambda:semantic(lp,pair(lp,lv,raw),programs,events),True)
    forbidden=deepcopy(programs)
    forbidden["DR-3"]["payload"]["options"][0]["feasibility"]="infeasible"
    attempt("infeasible option rejected",lambda:action(events["ES-01"],forbidden,events,raw),False)
    act("missing acknowledgement of unresolved constraint","ES-01",dict(acknowledged_unknown_ids=[]),False)
    base_budget=deepcopy(batch[3][0])
    rows=base_budget["payload"]["lines"]
    rows[0].update(physical_operation_id="joint-pass",covered_components=["fuel","driver"])
    rows[1].update(physical_operation_id="joint-pass",covered_components=["fuel"])
    values=named(base_budget["read_evidence"],"evidence_id")
    attempt("overlapping operation tariff and fuel",lambda:price_calc(base_budget["payload"],values),False)
    rows[1].update(covered_components=["material.A"])
    attempt("separate components in same physical operation",lambda:price_calc(base_budget["payload"],values),True)
    d=deepcopy(batch[3][0]["payload"]);d["lines"]=d["lines"][1:];d["lines"][0]["category"]="committed"
    d["known_committed_evidence_id"]="EUA"
    attempt("all currency rows unknown",lambda:price_calc(d,values),True)
    values["EUA"]["measure"]={"state":"calculated","value":0,"unit":"грн"}
    attempt("all unknown currency rows turned zero",lambda:price_calc(d,values),False)
    draft=deepcopy(batch[3][0])
    es=named(draft["read_evidence"],"evidence_id")
    price_range=dict(state="estimate",low=700,high=800,unit="грн/пробу",premises=["Попередня пропозиція"],applicability="Для порівняння варіантів.")
    es["EQ"]["measure"]=price_range
    attempt("unselected range cannot become budget price",lambda:price_calc(draft["payload"],es),False)
    es["EQ"]["measure"]=dict(state="fixed_assumption",value=750,unit="грн/пробу",premises=["Для цієї версії затверджено одну робочу ставку."],applicability="Перший виїзд на А; до отримання остаточного рахунку.",selection_source_id="draft_price")
    es["EQ"]["kind"]="assumption";es["EQ"]["source_ids"]=["draft_price"]
    for k in ("EAM","EKS"):es[k]["measure"].update(value=1500,input_status="provisional")
    attempt("fixed provisional scalar -> one marked amount and subtotal",lambda:price_calc(draft["payload"],es),True)
    attempt("fixed provisional scalar has schema and status",lambda:schema("program_result",draft),True)
    es["EAM"]["measure"].update(input_status="recorded")
    attempt("provisional inputs cannot produce unmarked totals",lambda:price_calc(draft["payload"],es),False)
    es["EAM"]["measure"].update(input_status="provisional")
    for k in ("EAM","EKS"):
        original=es[k]["measure"]
        es[k]["measure"]={**price_range,"unit":"грн","low":1400,"high":1600}
        attempt("range rejected for budget "+k,lambda:price_calc(draft["payload"],es),False)
        es[k]["measure"]=original
    # A range may accompany an explicitly unknown row; it never enters its subtotal.
    partial=deepcopy(batch[3][0])
    partial_e=named(partial["read_evidence"],"evidence_id")
    partial_e["REF-RANGE"]={"measure":price_range}
    attempt("separate indicative range does not enter an unpriced line",lambda:price_calc(partial["payload"],partial_e),True)
    return len(checks)

if __name__=="__main__":
    try:
        raw,batch,programs,events=fixtures()
        fixture_replay(raw,batch)
        count=exercises(raw,batch,programs,events)
        print(f"PASS: 3 schemas, {len(batch)} paired outputs, {len(events)} human events, source replay, {count} additional positive/negative checks.")
        print("JSON Schema engine: bundled offline profile"+(" + jsonschema Draft202012Validator" if official_validators else ""))
    except (ValueError,KeyError,StopIteration,TypeError,IndexError) as error:
        print("FAIL:",error,file=sys.stderr)
        sys.exit(1)
