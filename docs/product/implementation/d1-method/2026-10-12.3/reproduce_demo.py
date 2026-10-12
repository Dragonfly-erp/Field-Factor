"""Reproduce synthetic examples; optionally create a private farm demo overlay.

python reproduce_demo.py
python reproduce_demo.py PRIVATE_INPUT_DIR PRIVATE_OUTPUT_PATH
Never point PRIVATE_OUTPUT_PATH into tracked documentation.
"""
import hashlib,json,sys
from collections import Counter
from pathlib import Path
from demo_reference import (normalize_rate,practice_reference,rape_demo_response,
                            overlay_record,read,interpolate)

CROPS={'Кукурудза на зерно':'maize','Пшениця озима':'winter_wheat','Ріпак озимий':'winter_oilseed_rape',
       'Соя':'soybean','Соняшник':'sunflower','Жито озиме':'winter_rye','Горох':'pea','Гречка':'buckwheat'}
def demo_examples():
    cases=[('EARLY_70',70),('LATER_35',35),('LATER_NARROW',25),('LATE_NARROW',12.5)]
    points=read('rape_group_source.json')['points'];errors=[]
    for i in [1,2]:
        x,y=points[i];pred=interpolate(points[:i]+points[i+1:],x)
        errors.append({'held_rate':x,'observed':y,'predicted':pred,'error':pred-y})
    return {'version':'2026-10-12.3','examples_are_synthetic':True,
      'same_500_thousand_rate_in_four_contexts':[practice_reference(c,w,500) for c,w in cases],
      'wheat_200kg_tsw35':normalize_rate(200,'кг/га','winter_wheat'),
      'soy_200kg_tsw200':normalize_rate(200,'кг/га','soybean'),
      'soy_200kg_tsw240':normalize_rate(200,'кг/га','soybean',tsw_override=240,override_origin='MODELLED_SCENARIO'),
      'rape_500_vs400_source':rape_demo_response(50),
      'rape_500_vs400_synthetic_yield4':rape_demo_response(50,target_yield_t_ha=4,demo_transport=True),
      'source_holdouts':errors,'product_tests':'NOT_RUN','D1_READY':False}

def private_replay(folder,output):
    folder=Path(folder);output=Path(output).resolve()
    if 'docs' in output.parts:raise ValueError('Private overlay cannot be written under docs')
    raw={n:(folder/n).read_bytes() for n in ['agronomy.json','yields_all.json']}
    digest={n:hashlib.sha256(b).hexdigest() for n,b in raw.items()}
    ops=json.loads(raw['agronomy.json']);ys=json.loads(raw['yields_all.json'])
    def key(r):return (r['field_id'],r['рік'],r['культура'])
    assert len(ops)==len({key(r) for r in ops}) and len(ys)==len({key(r) for r in ys})
    lookup={key(r):r for r in ops};out=[];counts=Counter();bycrop=Counter()
    for y in ys:
        if not isinstance(y.get('врожайність_ц_га'),(int,float)) or y['врожайність_ц_га']<=0:continue
        crop=CROPS[y['культура']];record=overlay_record(y,crop,json.dumps(key(y),ensure_ascii=False))
        counts['synthetic_genotype_assignments']+=int(record['demo_overlay'] is not None);bycrop[crop]+=1
        op=lookup.get(key(y))
        if op:
            counts['matching_operation_records']+=1
            record['normalized_recorded_rate']=normalize_rate(op.get('норма_висіву'),op.get('одиниця'),crop)
            norm=record['normalized_recorded_rate']
            if norm['sown_seeds_m2'] is not None:counts['normalized_recorded_rates']+=1
            if norm.get('tsw_origin')=='MODELLED_REPLACEABLE_TSW_LOW':counts['modelled_tsw_used']+=1
            if crop=='winter_oilseed_rape' and norm['sown_seeds_m2'] is not None:
                counts['rape_recorded_numeric_rates']+=1
                r=rape_demo_response(norm['sown_seeds_m2'],target_yield_t_ha=y['врожайність_ц_га']/10,demo_transport=True)
                record['rape_hypothetical_35cm_comparison']=r
                counts['rape_conditional_numeric_demo' if r['delta_y_t_ha'] is not None else 'rape_outside_source_span']+=1
        out.append(record)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({'purpose':'PRIVATE_DEMO_OVERLAY_NOT_HISTORY','rows':out},ensure_ascii=False,indent=2)+'\n')
    assert all(hashlib.sha256((folder/n).read_bytes()).hexdigest()==d for n,d in digest.items())
    return {'version':'2026-10-12.3','source_data_commit':'114d19b8951a2a95d63bfdfe33d64002a035f601',
      'grain':'field x year x crop with positive recorded yield','counts':counts,'by_crop':bycrop,
      'source_files_unchanged':True,'raw_private_rows_published':False,
      'synthetic_assignments_are_real_history':False,'numeric_demo_is_product_coverage':False,
      'rape_context_note':'35cm and source-relative transport are hypothetical, not reconstructed farm facts; comparator400k fixed before replay.',
      'not_run':['product producer','API','UI','historical ledger','Y4 recalculation']}

if __name__=='__main__':
    result=demo_examples() if len(sys.argv)==1 else private_replay(sys.argv[1],sys.argv[2])
    print(json.dumps(result,ensure_ascii=False,indent=2))
