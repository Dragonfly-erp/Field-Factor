#!/usr/bin/env python3
"""Standalone strict checks of owner's approved numerical overlay.
Does not mutate any files, repo, input data, or historical evidence.
"""
from __future__ import annotations
import sys,json,hashlib,csv,collections
from pathlib import Path
from decimal import Decimal,getcontext
getcontext().prec=50
ROOT=Path(__file__).resolve().parents[1]
checks=[]

def require(id, truth, observation=''):
    checks.append({'id':id,'pass':bool(truth),'observation':str(observation)[:200]})
    if not truth:
        raise AssertionError(f'{id}: {observation}')

def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def hash_file(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()

def main():
    o=load('machine/OWNER_NUMERIC_APPROVAL.json')
    b=load('machine/APPROVED_BINDINGS_AND_PRECEDENCE.json')
    src=load('machine/SOURCE_BYTE_IDENTITIES.json')
    rr=src['r2_numeric_rules']; gg=src['g01_g02_rules']
    r=load(rr['path']);g=load(gg['path'])
    require('01_owner_approved',o['decision_status']=='OWNER_APPROVED_EXPERT_LOW')
    require('02_five_decisions',o['decision_ids']==['OC-01','OC-02','OC-03','G01','G02'])
    require('03_all_five_approved',all(x['decision']=='APPROVED' for x in o['decisions']))
    require('04_not_cryptographic_signature',o['approval_kind']=='EXPLICIT_OWNER_CHAT_APPROVAL_NOT_CRYPTOGRAPHIC_SIGNATURE')
    require('05_owner_explicitly_bans_auto_merge','Не дозволяю автоматичний merge або deploy' in o['owner_approval_text_verbatim'])
    require('06_source_r2_sha',hash_file(rr['path'])=='3c0811fb1f99b2fe8623b0bde8126e9aaa29ac11997c2e73334fccbeecdef2a6')
    require('07_source_G01_sha',hash_file(gg['path'])==gg['sha256'])
    require('08_R2_version',r['version']=='D2-NUMERIC/2.0.0')
    require('09_no_original_silent_mutation',r['owner_numeric_signature'] is None and r['production_activation'] is False)
    require('10_original_guard_source_left_review',g['status']=='EXPERT_NUMERIC_PROPOSAL_NOT_OWNER_APPROVED')
    require('11_overlay_source_version',b['effective_binding_version']==o['effective_binding_version'])
    require('12_8_crops',len(r['profiles'])==8)
    require('13_64_nodes',len(r['response_nodes'])==64)
    crop_ids={p['id'] for p in r['profiles']}
    require('14_8_unique_crop_ids',len(crop_ids)==8)
    c=collections.Counter(n['crop'] for n in r['response_nodes'])
    require('15_exactly_8_nodes_per_crop',set(c)==crop_ids and set(c.values())=={8})
    require('16_no_new_response_nodes_in_overlay',not any('response_nodes' in c for c in (o,b)))
    require('17_no_merge_authorization',not o['semantics']['github_merge_authorized'])
    require('18_no_deploy_authorization',not o['semantics']['deploy_authorized'])
    require('19_no_install_authorization',not o['semantics']['installation_authorized'])
    require('20_no_implicit_production_switch',not o['semantics']['prod_runtime_switch_automatically_authorized'])
    require('21_no_price_authority',not o['semantics']['new_independent_monetary_engine_authorized'])
    dec={d['id']:d for d in o['decisions']}
    require('22_OC01_source',dec['OC-01']['source_sha256']==rr['sha256'])
    require('23_OC01_complete_crops',set(dec['OC-01']['crop_ids'])==crop_ids)
    require('24_OC01_nodes',dec['OC-01']['response_node_count']==64)
    for k,v in dec['OC-02']['exact_preexisting_settings'].items():
        require('BF_'+k,r['settings'][k]==v)
    require('25_OC02_exact_field_min',r['settings']['bf_field_min_years']==2)
    require('26_OC02_exact_peer_fields',r['settings']['bf_peer_min_fields']==3)
    for key,expected in [('LIGHT',1.0),('MEDIUM',2.0),('HEAVY',3.0),('UNKNOWN',2.0)]:
        require('OC03_'+key,r['soil_profiles'][key]['air_offset_C']==expected and dec['OC-03']['offsets_C'][key]==expected)
    p=dec['G01']['parameters'];pg=g['G01']['parameters']
    require('27_G01_params_match_source',p==pg)
    require('28_G01_numeric_tuple',(p['lookback_days'],p['minimum_warm_days'],p['last_consecutive_days'],p['relapse_consecutive_days'],p['relapse_margin_C'],p['relapse_horizon_days'])==(9,6,3,4,2.0,10))
    require('29_G01_scope',set(dec['G01']['crop_ids'])==set(g['G01']['applicable_crops']))
    q=dec['G02']['parameters'];qg=g['G02']['parameters']
    require('30_G02_params_match_source',q==qg)
    require('31_G02_numeric_tuple',(q['cold_consecutive_days'],q['cold_threshold_C'],q['search_start'],q['recovery_consecutive_days'],q['recovery_threshold_C'],q['minimum_tail_days_to_verify'])==(7,5.0,'09-07',5,7.0,14))
    require('32_G02_end',q['search_latest_start']=='12-25')
    require('33_G02_scope',set(dec['G02']['crop_ids'])==set(g['G02']['applicable_crops']))
    require('34_all_crops_covered',set(dec['G01']['crop_ids']+dec['G02']['crop_ids'])==crop_ids)
    # Derived index is just a witness; the signed sources remain authoritative.
    with (ROOT/'machine/CROP_PROFILE_APPROVAL_INDEX.csv').open(encoding='utf-8-sig',newline='') as f:
        ix=list(csv.DictReader(f))
    require('35_index_8_entries',len(ix)==8)
    require('36_index_shas',all(a['numeric_source_sha256']==rr['sha256'] and a['guard_source_sha256']==gg['sha256'] and a['approval']=='APPROVED_EXPERT_LOW' for a in ix))
    require('37_index_64_total',sum(int(a['response_nodes']) for a in ix)==64)
    D=Decimal
    S=D('6')*(D('1')-D('1')/D('0.94'))
    require('38_S_WHEAT_t_ha',abs(S-D('-0.3829787234042553191489361702'))<D('1e-27'))
    require('39_S_WHEAT_uah_ha',abs(S*D('8000')-D('-3063.829787234042553191489362'))<D('1e-24'))
    S2=D('6')*(D('1')-D('1')/D('0.98'))
    require('40_S_MAIZE_uah_ha',abs(S2*D('8000')-D('-979.5918367346938775510204082'))<D('1e-24'))
    require('41_F_independent',D('7')*D('0.04')*D('8000')==D('2240'))
    require('42_F_low',D('5.6')*D('0.04')*D('8000')==D('1792'))
    require('43_F_high',D('8.4')*D('0.04')*D('8000')==D('2688'))
    # proxy Tmean=(8+12)/2, qualified soil temp overrides it.
    for label,k,T in [('LIGHT',D('1'),D('9')),('MEDIUM',D('2'),D('8')),('HEAVY',D('3'),D('7')),('UNKNOWN',D('2'),D('8'))]:
        require('44_temp_'+label,(D('8')+D('12'))/2-k==T)
    require('45_measured_priority',dec['OC-03']['priority'][0]=='QUALIFIED_MEASURED_SEEDZONE_SOIL_T')
    require('46_reason_on_missing',b['states_when_gates_fail'].startswith('J=UNKNOWN'))
    result={'status':'PASS','checks':len(checks),'passed':sum(c['pass'] for c in checks),'failures':[],'fieldfactor_runtime_run':False,'synthetic_reference_only':True}
    print(json.dumps(result,ensure_ascii=False))
    return 0

if __name__=='__main__':
    try:sys.exit(main())
    except Exception as e:
        print(json.dumps({'status':'FAIL','checks_done':len(checks),'error':str(e)},ensure_ascii=False));sys.exit(1)
