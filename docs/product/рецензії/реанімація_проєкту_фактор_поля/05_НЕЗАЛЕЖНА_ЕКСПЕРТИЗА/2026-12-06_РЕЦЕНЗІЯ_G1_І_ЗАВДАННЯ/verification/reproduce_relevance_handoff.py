from pathlib import Path
import sys
ROOT=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else Path.cwd()
sys.path.insert(0,str(ROOT))
from copy import deepcopy
import json
from app.core.аналітика_поля import релевантність as R, знання_для_солверів as K, вхід_солверів as B

def factor(phase):
    return {"factor_id":"water_mechanism","finding_id":"finding-water","revision":phase,"механізм":"synthetic water pathway","стани_рішень":{d:{"стан":"релевантно","роль":"адаптація","чутливість":"зміна фази","доказовість":"умовна модель","масштаб":"зона","чому":"synthetic mechanism contrast","джерело":"synthetic@v1","пріоритет_перевірки":{"фаза":phase}} for d in ("водний_режим","сівба")}}
a=R.побудувати_матрицю([factor("дозрівання")],[],[{"finding_id":"old-action","правило":"Р3","площина":"Живлення","тип":"дія","місце":2}])
b=R.побудувати_матрицю([factor("цвітіння")],[],[{"finding_id":"old-action","правило":"Р3","площина":"Живлення","тип":"дія","місце":2}])
def ranking(m):
    return [(x["напрям_рішення"],x["пріоритет"]["місце"]) for x in m["можливості"]]
assert ranking(a)==ranking(b)
assert all(x["пріоритет"]["місце"] is None for x in b["можливості"] if x["factor_id"]=="water_mechanism")
ka=K.зібрати(a); kb=K.зібрати(b)
assert ka["записи"][0]["revision"]!=kb["записи"][0]["revision"]
ra={"поля":{"synthetic":{"інсайти":[],"канонічні_знання":ka}}}
rb={"поля":{"synthetic":{"інсайти":[],"канонічні_знання":kb}}}
assert B.сценарії_поля(ra,"synthetic")==B.сценарії_поля(rb,"synthetic")==[]
insight={"ключ":"synthetic-R22","ід":"old-insight","правило":"Р22","стан":"спрацювало","напрям_солвера":"захист","інсайт":"synthetic","сезон":2026,"finding_id":"canonical-r22","revision":"v1"}
rc={"поля":{"synthetic":{"інсайти":[insight],"канонічні_знання":ka}}}
sc=B.сценарії_поля(rc,"synthetic")
assert len(sc)==1
assert "finding_id" not in sc[0]["інсайт"] and "revision" not in sc[0]["інсайт"]
print(json.dumps({"phase_changes_but_same_direction_order":ranking(a),"canonical_knowledge_revision_changes":True,"protection_bridge_reads_new_water_package":False,"existing_R22_scenario_produced":True,"R22_scenario_reference":sc[0]["інсайт"],"scope":"synthetic pure transformations, not a real-field solver run"},ensure_ascii=False,indent=2))

