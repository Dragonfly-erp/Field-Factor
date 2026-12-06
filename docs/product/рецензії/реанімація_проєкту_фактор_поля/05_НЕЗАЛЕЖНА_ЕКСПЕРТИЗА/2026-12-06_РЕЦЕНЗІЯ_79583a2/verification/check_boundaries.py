"""Read-only independent chronology checks against exact 12b586b modules."""
from pathlib import Path
import copy
import json
import sys

ROOT=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(ROOT))
from перевірки.test_r13_калій_історичний import КалійЗаСезоном
from app.core.аналітика_поля import висновки as V

def make(sample="2025-04-01", sow="2025-10-01", crop="Пшениця озима"):
    c=КалійЗаСезоном(); c.setUp()
    c.sample_date(sample)
    c.season["2026"]["посів"]=sow
    c.season["2026"]["культура"]=crop
    for f in c.facts:
        f["revision"]=V.sha256({"твердження":f["твердження"],"джерела":f["джерела"]})
        key=f["твердження"]["код"].split(".")[1]
        c.zone["факт_"+key]=V.посилання(f)
    c.finding["revision"]=V.sha256(c.zone)
    return c

rows=[]
def check(label, seasons, admitted, sample="2025-04-01", sow="2025-10-01", crop="Пшениця озима", details=None):
    c=make(sample,sow,crop)
    c.season["сезони"]=copy.deepcopy(seasons)
    if details: c.season.update(details)
    try:
        result=c.evaluate(ціна_грн_т=5000,джерело_ціни="synthetic fixed price")
        value=result["значення_поля"]
        actual=value["історичний_контраст_відс"] is not None
        record={"case":label,"expected_admitted":admitted,"admitted":actual,"reasons":value["причини_відмови"],"t_ha":value["історичний_сценарій_т_га"],"money":value["історичний_сценарій_грн"],"revision":result["revision"],"source_subfields":result["джерела"][2]["значення"]}
        if admitted is not None:
            assert actual == admitted,(label,record)
    except Exception as e:
        if admitted is not None: raise
        record={"case":label,"error":repr(e)}
    rows.append(record)

check("prior_defect_same_year",[{"рік":2025,"урожай":5,"збирання":"2025-07-20"}],False)
check("previous_harvest_before_sample",[{"рік":2025,"урожай":5,"збирання":"2025-03-31"}],True)
check("harvest_equal_sample",[{"рік":2025,"збирання":"2025-04-01"}],False)
check("harvest_equal_sow",[{"рік":2025,"збирання":"2025-10-01"}],False)
check("year_only_boundary_ambiguous",[{"рік":2025,"урожай":5}],False)
check("no_history_is_not_no_harvest",[],False)
check("invalid_day",[{"рік":2025,"збирання":"2025-02-30"}],False)
check("date_year_conflicts_season",[{"рік":2025,"збирання":"2024-07-20"}],False)
check("two_conflicting_dates",[{"рік":2025,"збирання":"2025-03-31"}],False,details={"2025":{"збирання":"2025-03-30"}})
check("legacy_row_resolved_by_detail",[{"рік":2025,"урожай":5}],True,details={"2025":{"культура":"Ячмінь","рід":"факт","збирання":"2025-03-31"}})
check("planned_not_actual",[{"рік":2025,"рід":"план","збирання":"2025-03-31"}],False)
check("across_year_boundary",[{"рік":2025,"рід":"факт","збирання":"2025-12-31"}],False,sample="2025-12-30",sow="2026-01-02")
check("spring_soy_harvest_after_sowing_is_current_not_previous",[{"рік":2025,"збирання":"2025-10-15"},{"рік":2026,"збирання":"2026-09-20","урожай":4.65}],True,sample="2025-11-01",sow="2026-05-10",crop="Соя",details={"2026":{"культура":"Соя","посів":"2026-05-10","збирання":"2026-09-20","урожай_т_га":4.65}})
check("target_crop_not_source",[{"рік":2025,"збирання":"2025-03-31"}],False,crop="Соняшник")
check("documented_black_fallow",[{"рік":2025,"культура":"Чорний пар","рід":"факт","урожай":None,"збирання":None}],None)
check("malformed_date_list",[{"рік":2025,"збирання":["2025-07-20"]}],None)
check("malformed_date_object",[{"рік":2025,"збирання":{"date":"2025-07-20"}}],None)
output={"commit":"12b586b1bc401c3a2944d1911e10e7dc45d5d3d0","scope":"Complete unchanged candidate functions and existing synthetic fixture, no stubs; 14 expected-boundary checks plus 3 exploratory cases, not private field results.","cases":rows}
Path(__file__).with_name("boundaries_result.json").write_text(json.dumps(output,ensure_ascii=False,indent=2))
print(json.dumps([{k:v for k,v in r.items() if k not in ("source_subfields","revision")} for r in rows],ensure_ascii=False,indent=2))
