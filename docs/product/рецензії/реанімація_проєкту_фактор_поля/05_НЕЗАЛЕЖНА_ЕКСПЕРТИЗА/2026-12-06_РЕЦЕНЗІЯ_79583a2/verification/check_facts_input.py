"""Trace prior-season JSON harvest through normal facts producer to public K evaluator."""
from pathlib import Path
import json, os, sys, subprocess, tempfile
repo=Path(sys.argv[1]).resolve();sys.path.insert(0,str(repo))
from перевірки.test_r13_калій_історичний import КалійЗаСезоном
from app.core.аналітика_поля import висновки as V
out=[]
for raw_harvest, previous_crop in [('2025-07-20','Ячмінь'),(['2025-07-20'],'Ячмінь'),({'date':'2025-07-20'},'Ячмінь'),(None,'Чорний пар')]:
    c=КалійЗаСезоном();c.setUp();c.sample_date('2025-04-01')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);field=root/'fixture'/'field';journal=field/'історія';journal.mkdir(parents=True)
        (field/'поле.json').write_text(json.dumps({'назва':'field','площа_га':10}),encoding='utf8')
        history={'роки':{'2025':{'культура':previous_crop,'збирання':raw_harvest,'рід':'факт'},'2026':c.season['2026']}}
        (journal/'загальне.json').write_text(json.dumps(history),encoding='utf8')
        (journal/'живлення.json').write_text(json.dumps({'роки':c.season['живлення']}),encoding='utf8')
        params=root/'params.json';params.write_text(json.dumps({'господарство':'fixture','рік':2026,'знімок':str(root),'культури':[previous_crop,'Пшениця озима']}),encoding='utf8')
        result=root/'out'; env=dict(os.environ,FF_CORE_APP=str(repo),FF_CORE_PARAMS=str(params),FF_CORE_OUT=str(result))
        proc=subprocess.run([sys.executable,'-B','-X','utf8',str(repo/'app/core/аналітика_поля/факти.py'),'--усі'],env=env,capture_output=True)
        r={'raw_harvest':raw_harvest,'previous_crop':previous_crop,'facts_stage_exit':proc.returncode}
        if proc.returncode:
            r['stderr']=proc.stderr.decode('utf8')
        else:
            f=result/'дані'/'факти_field.json';c.season=json.loads(f.read_text(encoding='utf8'));c.source['файл_sha256']=V.sha_файла(f)
            r['canonical_season_row']=next(x for x in c.season['сезони'] if x['рік']=='2025')
            try:
                e=c.evaluate()['значення_поля'];r['K_scenario']=e['історичний_контраст_відс'];r['refusal_reasons']=e['причини_відмови']
            except Exception as e:r['K_exception']=repr(e)
        out.append(r)
output={'commit':'79583a2bd1e936babc1a4402554a686b9c374b68','scope':'Normal facts producer from primary synthetic history JSON then public K evaluator with existing canonical-soil fixture; not full private kernel launch.','cases':out}
Path(__file__).with_name('facts_stage_malformed_dates.json').write_text(json.dumps(output,ensure_ascii=False,indent=2))
print(json.dumps(output,ensure_ascii=False,indent=2))
