"""Independent synthetic regression reproduction on unchanged c07420e modules."""
from pathlib import Path
import copy, hashlib, json, sys
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path.cwd()
sys.path.insert(0,str(ROOT))
from перевірки.test_r13_калій_історичний import КалійЗаСезоном
from app.core.аналітика_поля import висновки as V

def sample(case, day):
    case.sample_date(day)
    for fact in case.facts:
        fact["revision"]=V.sha256({"твердження":fact["твердження"],"джерела":fact["джерела"]})
        key=fact["твердження"]["код"].split(".",1)[1]
        case.zone["факт_"+key]=V.посилання(fact)
    case.finding["revision"]=V.sha256(case.zone)

def run(case,label):
    result=case.evaluate(ціна_грн_т=5000,джерело_ціни="synthetic fixed price")
    value=result["значення_поля"]
    return {"case":label,"sample":case.zone["дата_відбору"],"sowing":case.season["2026"]["посів"],
        "intervening_seasons":case.season.get("сезони",[]),"refusal_reasons":value["причини_відмови"],
        "percent":value["історичний_контраст_відс"],"effect_t_ha":value["історичний_сценарій_т_га"],
        "money":value["історичний_сценарій_грн"]}

case=КалійЗаСезоном();case.setUp();sample(case,"2025-04-01")
rows=[run(case,"no_known_intervening_harvest")]
case.season["сезони"]=[{"рік":2025,"урожай":5,"збирання":"2025-07-20"}]
case.season["2025"]={"культура":"Ячмінь","урожай_т_га":5,"збирання":"2025-07-20"}
rows.append(run(case,"intervening_harvest_same_calendar_year_as_sample_and_sowing"))
case.season["сезони"]=[{"рік":2024,"урожай":5,"збирання":"2024-07-20"}]
sample(case,"2023-04-01")
rows.append(run(case,"intervening_harvest_separate_calendar_year"))
assert rows[1]["refusal_reasons"]==[]
assert abs(rows[1]["effect_t_ha"]-0.35)<1e-12
assert abs(rows[1]["money"]-17500)<1e-8
assert rows[2]["percent"] is None and rows[2]["refusal_reasons"]
output={"source_commit":"c07420e4467fd2f3f14e16106ad0be7dc5f16c4c",
 "scope":"Exact complete modules and existing synthetic test helper; no AST extraction, stubs, or source changes; not a real-field result.",
 "finding":"Same-year intervening harvest is missed by sample.year < harvest_year < sow.year; scenario incorrectly retained.",
 "cases":rows}
Path(__file__).resolve().with_suffix(".json").write_text(json.dumps(output,ensure_ascii=False,indent=2))
print(json.dumps(output,ensure_ascii=False,indent=2))

