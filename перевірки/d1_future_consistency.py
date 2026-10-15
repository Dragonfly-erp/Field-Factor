"""Validate agreement of public D1 future consumers in an exported field set.

Usage: python -X utf8 перевірки/d1_future_consistency.py --input <private.json>
No farm data is bundled or written by this check.
"""
import argparse
import json
import math
from collections import Counter
from pathlib import Path


def check(fields):
    counts=Counter(); failures=[]
    for field in fields:
        for season in field['seasons']:
            counts['seasons']+=1
            d=next(d for d in season['directions'] if d['direction_key']=='hybrid')
            cell=d['component_assessments']['genotype_bipolar_2x2']['future']['INTERNAL_FARM_EVIDENCE']
            scenarios=[s for s in d['conditional_scenarios'] if s.get('d1_component')=='GENOTYPE']
            key=(field.get('canonical_field_id'),season['crop'],season['season'])
            if len(scenarios)!=1:
                failures.append((key,'GENOTYPE_SCENARIO_COUNT',len(scenarios)))
                continue
            scenario=scenarios[0];value=cell['signed_t_ha']
            quantity=d['quantities']['d1_future_opportunity_t_ha']
            if quantity.get('component')=='GENOTYPE':
                if quantity.get('value')!=value or quantity.get('why')!=cell.get('why_absent'):
                    failures.append((key,'SUMMARY_QUANTITY','MISMATCH'))
            counts['missing' if value is None else 'numeric']+=1
            for name in ('conditional_delta_y','signed_conditional_delta_y'):
                other=scenario.get(name)
                same=(other is None if value is None else
                      isinstance(other,(int,float)) and not isinstance(other,bool)
                      and math.isclose(value,other,rel_tol=1e-12,abs_tol=1e-12))
                if not same:failures.append((key,name,[value,other]))
            for name in ('state','method_id','source_season','future_yield_baseline',
                         'future_conditions','comparison_records','assumptions',
                         'why_absent','what_would_be_needed','money_withheld_because',
                         'strict_money_withheld_because','conditional_money_valuation',
                         'strict_money_and_conditional_money_are_separate'):
                if cell.get(name)!=scenario.get(name):failures.append((key,name,'MISMATCH'))
            if scenario.get('strength')!='LOW' or scenario.get('evidence_strength')!='LOW':
                failures.append((key,'STRENGTH','NOT_LOW'))
            if scenario.get('valuation_eligible') is not False or scenario.get('preplanning_gross_uah_per_ha') is not None:
                failures.append((key,'MONEY','NOT_PERMITTED'))
            if value is not None and value<0 and scenario.get('status')=='COMPUTED_ZERO':
                failures.append((key,'STATUS','NEGATIVE_IS_NOT_ZERO'))
    return {'passed':not failures,'counts':dict(counts),'failures':failures}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);args=p.parse_args()
    result=check(json.loads(args.input.read_text('utf8')))
    print(json.dumps(result,ensure_ascii=False,indent=2))
    raise SystemExit(0 if result['passed'] else 1)
