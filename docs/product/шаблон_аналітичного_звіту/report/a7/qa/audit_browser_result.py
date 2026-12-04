#!/usr/bin/env python3
"""Verify a downloaded final browser fixture receipt against current source bytes."""
from pathlib import Path
import json,hashlib,argparse
here=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('receipt',type=Path);ap.add_argument('--report-root',type=Path);args=ap.parse_args()
root=args.report_root or next((p for p in [here.parent,here.parent.parent,here.parent/'fieldfactor/report'] if (p/'a6').exists() and (p/'a7').exists()),None)
if root is None:ap.error('Pass --report-root containing a6/ and a7/.')
p=args.receipt;d=json.loads(p.read_text())
assert d.get('status')=='PASS',d.get('status')
expected={m+'_'+v for m in ['partial','rich','minimal'] for v in ['desktop','tablet','mobile']}
assert {r['tag'] for r in d['results']}==expected
assert len(d['results'])==9
required={'08.IDs','09.IDs','08.actions_source','08.findings_source','08.six_planes','09.six_task_planes','09.crop_map_scope','lab.DOM33','all80_DOM_IDs','no_runtime_errors','no_external_resource_entries','CSV.2026.source_ids','CSV.2026.values_nulls','CSV.2025.source_ids','08.drawer_reverse_trap_last_endpoint','08.drawer_forward_trap_first_endpoint'}
for r in d['results']:
 assert all(c['pass'] for c in r['checks']),r['tag']
 assert required<={c['name'] for c in r['checks']},r['tag']
 assert r['passed']==r['total']==len(r['checks'])
for stage in ['a6','a7']:
 for mode in ['partial','rich','minimal']:
  name='FieldFactor_Report_'+stage.upper()+('' if mode=='partial' else '_'+mode)+'.html';s=root/stage/name;b=s.read_bytes();record=d['sources'][stage+'/'+mode]
  assert record['sha256']==hashlib.sha256(b).hexdigest(),name
  assert record['bytes']==len(b),name
summary={'receipt_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'browser':d['browser'],'configurations':len(d['results']),'passed':sum(r['passed'] for r in d['results']),'checks':sum(r['total'] for r in d['results']),'receipt_matches_current_sources':True,'method':d['method'],'completed_at':d.get('finished_at')}
print(json.dumps(summary,ensure_ascii=False,indent=2))
