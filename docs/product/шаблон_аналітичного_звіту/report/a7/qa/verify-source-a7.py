#!/usr/bin/env python3
"""Independent static source/inventory verifier for FieldFactor A7.

This does not import or execute build-a7.py and does not mutate product files.
Use --output only after the final candidate has been frozen. Static coverage is
not browser execution or owner acceptance. Requires only Python's stdlib; Node
is optional and is used only for script syntax checks when present.
"""
from __future__ import annotations
import argparse
import collections
import datetime as dt
import difflib
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import base64

MODES = ('partial', 'rich', 'minimal')
BASE_HEAD = '98f23d1f06841c612ad7b9eba7ff1cbe8ea58d84'
A0_INVENTORY_BLOB = '2436860ab9ede4896b17f65798eb646d6af1dc52'
BASE_SHA256 = {
 'partial':'cfed24cc366ec309bb1d7569378c565eccc5fbc999f99805f8206b6b4c6ac789',
 'rich':'52a89481849753cb6430cc48205d23cd5557521951c026d35ece83646602eb64',
 'minimal':'768fe33b4db92f768bae0c9e3ee1fa91581dc205328b6cd7906d1f332a2f3643',
}
# Every allowed substitution is independently named and exact. No function-wide
# exemption or blanket whitespace normalization is used.
ALLOWED_REPLACEMENTS = [
 ('migrated-chapters',"const migrated=new Set(['01','02','03','04','05','06','07']);","const migrated=new Set(['01','02','03','04','05','06','07','08','09']);"),
 ('package-label','· A6</span>','· A7</span>'),
 ('package-stage',"ready?(page==='07'?","ready?(['08','09'].includes(page)?'A7 · пріоритети та стратегія на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='07'?"),
 ('unmigrated-status','в поточному пакеті A6.','в поточному пакеті A7.'),
 ('default-chapter','includes(win.location.hash)?win.location.hash.slice(1):"07";render();','includes(win.location.hash)?win.location.hash.slice(1):"08";render();'),
 ('chapter-01-stage','Розділи 03–07 оформлено в A2–A6; 08–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–09 оформлено в A2–A7; приймання звіту окреме.'),
]
# Root will supply the narrowly scoped, independently reviewed addressCrop fix.
# Add its exact old/new snippets here; do not exempt all of addressBlock.
VIEW_REPLACEMENTS: list[tuple[str,str,str]] = [('address-map-visible-fields', 'p=chosen(),selected=new Set(p?.action_ids??[]),ids=uniq(sc.a.filter(x=>selected.has(x.id)).map(x=>x.field_id));', 'p=chosen(),selected=new Set(p?.action_ids??[]),visibleFields=new Set(a.map(h=>h.field_id)),ids=uniq(sc.a.filter(x=>selected.has(x.id)&&visibleFields.has(x.field_id)).map(x=>x.field_id));'), ('address-map-crop-scope', 'panel("Адреси обраного пакета","Не карта внесення і не карта затвердженого бюджету",mapGap05(sc.rs,[],"gap_ha",ids)', 'panel("Адреси обраного пакета","Не карта внесення і не карта затвердженого бюджету",mapGap05(a,[],"gap_ha",ids)')]
CORE_REPLACEMENT_IDS = {'default-chapter','chapter-01-stage'}
EXPECTED_DYNAMIC = {
 '00':['passport','findings','result','economy','attention','directions','budget','questions'],
 '08':['lessonsBlock','fieldBlock','planeBlock','strategyBlock','opportunityBlock','questionsBlock','positives'],
 '09':['costsBlock','rotationBlock','needsBlock','strategyCompare','addressBlock','resourceBlock','expectedBlock','tasksBlock'],
}

def sha(b: bytes) -> str: return hashlib.sha256(b).hexdigest()
def blob(b: bytes) -> str: return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def section_id(code: str) -> str: return 's'+code.replace('.','')

def must_one(pattern: str, source: str, flags: int = 0) -> re.Match:
 matches=list(re.finditer(pattern,source,flags))
 if len(matches)!=1: raise ValueError(f'Expected one source anchor, found {len(matches)}: {pattern[:90]}')
 return matches[0]

def exact_replace(source: str, old: str, new: str, name: str) -> str:
 n=source.count(old)
 if n!=1: raise ValueError(f'{name}: expected exactly one source anchor, found {n}')
 return source.replace(old,new,1)

def ffcore(source: str) -> str:
 start=must_one(r'function ffReport\(D,doc,win\)\{',source).start()
 end=must_one(r'\ntry\{const bytes=',source).start()
 return source[start:end]

def payload(source: str) -> str:
 return must_one(r'<script\b[^>]*\bid="payload"[^>]*>(.*?)</script>',source,re.S)[1]

def decode_payload(source: str) -> bytes:
 data=base64.b64decode(payload(source).strip(),validate=True)
 size=int(must_one(r'unlz4\(bytes,(\d+)\)',source)[1])
 out=bytearray(); at=0
 def extension(length):
  nonlocal at
  if length==15:
   while True:
    v=data[at];at+=1;length+=v
    if v!=255:break
  return length
 while at<len(data):
  token=data[at];at+=1
  literal=extension(token>>4)
  out.extend(data[at:at+literal]);at+=literal
  if at==len(data):break
  if at+2>len(data):raise ValueError('Truncated LZ4 offset')
  offset=data[at]+256*data[at+1];at+=2
  count=extension(token&15)+4
  if not 0<offset<=len(out):raise ValueError('Invalid LZ4 offset')
  for _ in range(count):out.append(out[-offset])
 if len(out)!=size:raise ValueError(f'LZ4 size {len(out)} != {size}')
 return bytes(out)

def extract_inventory(source: str) -> dict:
 core=ffcore(source)
 literal=re.findall(r'\b(?:section|sect)\("((?:01|02|03|06|07)\.\d+)"',core)
 arrays=[]
 array_titles={}
 for ch in ('04','05'):
  # These IDs are the first field of the actual rendered tuples.
  tuples=re.findall(r'\["('+ch+r'\.\d+)",("(?:[^"\\]|\\.)*")',core)
  if not tuples:raise ValueError('Missing tuple inventory for '+ch)
  for code,title in tuples:
   arrays.append(code);array_titles[code]=json.loads(title)
 dynamic={};dynamic_ids=[];mapping=[]
 for ch,var in [('00','b'),('08','blocks'),('09','blocks')]:
  page=must_one(r'function page'+ch+r'\(\)\{(.*?)\n\}',core,re.S)[1]
  sequence=must_one(r'\b'+var+r'=\[([^\]]*)\]',page)[1]
  calls=re.findall(r'([A-Za-z_$][\w$]*)\([^)]*\)',sequence)
  residue=re.sub(r'[A-Za-z_$][\w$]*\([^)]*\)','',sequence).replace(',','').strip()
  if residue:raise ValueError(f'Unrecognized dynamic block syntax {ch}: {residue}')
  expected_render=(f'section("{ch}."+(i+1),labels[i],d[i],x)' if ch=='00' else
                   f'section("{ch}."+(i+1),'+('labels' if ch=='08' else 'blabels')+'[i],desc[i],v)')
  if expected_render not in page:raise ValueError(f'Dynamic numbering/render map changed: {ch}')
  dynamic[ch]=calls
  dynamic_ids.extend(f'{ch}.{i+1}' for i in range(len(calls)))
  if ch in ('08','09'):
   module=must_one(r'function init89\(c\)\{(.*?)\nconst extension89=',core,re.S)[1]
   labels_var='labels' if ch=='08' else 'blabels'
   labels=json.loads(must_one(r'const '+labels_var+r'=(\[[^\n]*\]);',module)[1])
   if len(labels)!=len(calls):raise ValueError('Block labels/count mismatch '+ch)
   mapping.extend({'id':f'{ch}.{i+1}','dom_id':section_id(f'{ch}.{i+1}'),'title':labels[i],'function':fn} for i,fn in enumerate(calls))
 all_ids=literal+arrays+dynamic_ids
 counts=collections.Counter(code.split('.')[0] for code in all_ids)
 dims=must_one(r'const labDims34=\{\n(.*?)\n\};\nconst labPresets34=',core,re.S)[1]
 axes=[{'id':key,'label':json.loads(label)} for key,label in re.findall(r'^(\w+):\{l:("(?:[^"\\]|\\.)*")',dims,re.M)]
 if len(re.findall(r'^\w+:',dims,re.M))!=len(axes):raise ValueError('Unrecognized laboratory axis')
 ids=sorted(all_ids,key=lambda x:tuple(map(int,x.split('.'))))
 return {'counts':dict(sorted(counts.items())),'ids':ids,'duplicate_ids':[x for x,n in collections.Counter(all_ids).items() if n>1],'axes':axes,'dynamic':dynamic,'a7_block_mapping':mapping}

def verify(args) -> dict:
 receipts=[]
 def check(name,ok,**evidence):
  receipts.append({'name':name,'pass':bool(ok),**evidence});return bool(ok)
 inventory_bytes=args.inventory.read_bytes();expected=json.loads(inventory_bytes)
 check('independent-A0-inventory-blob',blob(inventory_bytes)==A0_INVENTORY_BLOB,expected=A0_INVENTORY_BLOB,actual=blob(inventory_bytes))
 check('independent-A0-80-IDs',len(expected['ids'])==80 and len(set(expected['ids']))==80)
 check('independent-A0-33-axes',len(expected['axes'])==33 and len({x['id'] for x in expected['axes']})==33)
 check('independent-A0-dynamic-map',expected['dynamic']==EXPECTED_DYNAMIC)
 candidate_manifest=json.loads((args.candidate/'SOURCE_MANIFEST_A7.json').read_text())
 base_manifest=json.loads((args.base/'SOURCE_MANIFEST_A6.json').read_text())
 check('manifest-base-head',candidate_manifest['base_head']==BASE_HEAD)
 candidate_aux={name:(args.candidate/name).read_text() for name in ('planning.css','planning.js')}
 check('adapter-offline-no-network-API',not re.search(r'\b(?:fetch|XMLHttpRequest|WebSocket|sendBeacon)\s*\(',candidate_aux['planning.js']))
 mode_results={}
 for mode in MODES:
  suf='' if mode=='partial' else '_'+mode
  raw_base=(args.base/f'FieldFactor_Report_A6{suf}.html').read_bytes()
  raw_candidate=(args.candidate/f'FieldFactor_Report_A7{suf}.html').read_bytes()
  a,b=raw_base.decode('utf8'),raw_candidate.decode('utf8');prefix=mode+': '
  check(prefix+'trusted-A6-sha256',sha(raw_base)==BASE_SHA256[mode],expected=BASE_SHA256[mode],actual=sha(raw_base))
  check(prefix+'A6-manifest-hash',base_manifest['modes'][mode]['sha256']==BASE_SHA256[mode])
  m=candidate_manifest['modes'][mode]
  check(prefix+'A7-manifest-bytes-sha-blob',m['sha256']==sha(raw_candidate) and m['blob']==blob(raw_candidate) and m['bytes']==len(raw_candidate),sha256=sha(raw_candidate),blob=blob(raw_candidate),bytes=len(raw_candidate))
  check(prefix+'manifest-source-hash',m['source_sha256']==BASE_SHA256[mode])
  check(prefix+'payload-compressed-exact',payload(a)==payload(b),payload_sha256=sha(payload(b).encode()))
  da,db=decode_payload(a),decode_payload(b)
  check(prefix+'payload-decoded-exact',da==db,decoded_sha256=sha(db),decoded_bytes=len(db))
  data=json.loads(db)
  check(prefix+'payload-json-exact',json.loads(da)==data)
  # Independently reverse the full HTML representation without importing build.
  reversed_html=b
  for tag,id_,aux in [('style','ff-a7-planning-css','planning.css'),('script','ff-a7-planning-js','planning.js')]:
   match=must_one(r'<'+tag+r' id="'+id_+r'">(.*?)</'+tag+r'>',reversed_html,re.S)
   check(prefix+aux+'-inline-exact',match[1]==candidate_aux[aux])
   removal=match[0]+('\n' if tag=='script' else '')
   reversed_html=exact_replace(reversed_html,removal,'',id_)
  for name,old,new in reversed(ALLOWED_REPLACEMENTS+VIEW_REPLACEMENTS):
   reversed_html=exact_replace(reversed_html,new,old,name)
  check(prefix+'independent-reverse-exact',reversed_html.encode()==raw_base,
        diff_if_failed=[] if reversed_html.encode()==raw_base else list(difflib.unified_diff(a.splitlines(),reversed_html.splitlines(),n=2))[:30])
  ca,cb=ffcore(a),ffcore(b)
  allowed_core=[x for x in ALLOWED_REPLACEMENTS if x[0] in CORE_REPLACEMENT_IDS]+VIEW_REPLACEMENTS
  for name,old,new in allowed_core:ca=exact_replace(ca,old,new,name)
  check(prefix+'analytical-core-exact-except-named-view-changes',ca==cb,
        allowed_changes=[x[0] for x in allowed_core],normalized_core_sha256=sha(ca.encode()),actual_core_sha256=sha(cb.encode()),
        diff_if_failed=[] if ca==cb else list(difflib.unified_diff(ca.splitlines(),cb.splitlines(),n=2))[:30])
  ia,ib=extract_inventory(a),extract_inventory(b)
  check(prefix+'80-source-ID-presence',ib['ids']==expected['ids'] and not ib['duplicate_ids'],counts=ib['counts'],total=len(ib['ids']))
  check(prefix+'all-chapter-counts',ib['counts']==expected['counts'])
  check(prefix+'33-axis-IDs-and-labels',ib['axes']==expected['axes'],count=len(ib['axes']))
  check(prefix+'dynamic-functions-order',ib['dynamic']==expected['dynamic'])
  check(prefix+'15-A7-blocks-mapping',len(ib['a7_block_mapping'])==15 and ib['a7_block_mapping']==ia['a7_block_mapping'])
  check(prefix+'all-module-inventories-preserved',ia==ib)
  scripts=re.findall(r'<script\b([^>]*)>(.*?)</script>',b,re.S)
  check(prefix+'no-external-script-dependency',not any(re.search(r'\bsrc\s*=',attrs) for attrs,_ in scripts))
  syntax=[]
  if shutil.which('node'):
   for attrs,script in scripts:
    if re.search(r'\bid="payload"',attrs) or re.search(r'\btype="(?!text/javascript|application/javascript|module)',attrs):continue
    p=subprocess.run(['node','--check'],input=script,text=True,capture_output=True,timeout=20)
    syntax.append({'attributes':attrs.strip(),'exit_code':p.returncode,'error':p.stderr[:700]})
   check(prefix+'executable-script-syntax',all(x['exit_code']==0 for x in syntax),scripts=syntax)
  else:
   check(prefix+'executable-script-syntax',False,reason='Node unavailable; syntax gate not run')
  mode_results[mode]={'file':f'FieldFactor_Report_A7{suf}.html','sha256':sha(raw_candidate),'bytes':len(raw_candidate),'source_sha256':sha(raw_base),'counts':{'actions':len(data['actions']),'findings':len(data['findings']),'questions':len(data['questions']),'scenarios':len(data['scenarios'])},'inventory':ib}
 return {'status':'PASS' if all(x['pass'] for x in receipts) else 'FAIL','method':'Independent static byte, source, payload and A0 inventory verification; not browser/runtime or owner acceptance. No build script imported or run.','time_utc':dt.datetime.now(dt.timezone.utc).isoformat(),'source_base_head':BASE_HEAD,'inventory_git_blob':A0_INVENTORY_BLOB,'allowed_substitutions':[{'id':name,'old_sha256':sha(old.encode()),'new_sha256':sha(new.encode()),'old':old,'new':new} for name,old,new in ALLOWED_REPLACEMENTS+VIEW_REPLACEMENTS],'checks':receipts,'pass':sum(x['pass'] for x in receipts),'total':len(receipts),'modes':mode_results}

def main():
 p=argparse.ArgumentParser(description=__doc__)
 p.add_argument('--base',type=Path,help='Immutable A6 directory; defaults to candidate sibling a6.')
 p.add_argument('--candidate',type=Path,help='A7 directory; auto-detected from this script or current directory.')
 p.add_argument('--inventory',type=Path,help='A0 BLOCK_INVENTORY_A0.json; committed path or a copy beside this script.')
 p.add_argument('--output',type=Path,help='Write final JSON receipt only after final candidate freeze.')
 args=p.parse_args()
 # Portable both in report/a7/qa and in a standalone QA archive. Explicit flags
 # always win. No workspace-specific absolute path is embedded here.
 here=Path(__file__).resolve().parent
 cwd=Path.cwd().resolve()
 roots=list(dict.fromkeys([here,here.parent,here.parent.parent,cwd]))
 if args.candidate is None:
  candidates=[]
  for root in roots:
   candidates.extend([root,root/'report/a7',root/'fieldfactor/report/a7',root/'docs/product/шаблон_аналітичного_звіту/report/a7'])
  args.candidate=next((d for d in candidates if (d/'FieldFactor_Report_A7.html').is_file()),here.parent if here.name=='qa' else cwd)
 if args.base is None:args.base=args.candidate.parent/'a6'
 if args.inventory is None:
  inventories=[args.candidate.parent/'a0/BLOCK_INVENTORY_A0.json',here/'BLOCK_INVENTORY_A0.json',args.candidate/'qa/BLOCK_INVENTORY_A0.json']
  for root in roots:
   inventories.extend([root/'BLOCK_INVENTORY_A0.json',root/'report/a0/BLOCK_INVENTORY_A0.json',root/'repo_context/report/a0/BLOCK_INVENTORY_A0.json'])
  args.inventory=next((f for f in inventories if f.is_file()),here/'BLOCK_INVENTORY_A0.json')
 try:result=verify(args)
 except Exception as e:
  result={'status':'ERROR','error':type(e).__name__+': '+str(e)}
 if args.output:
  args.output.parent.mkdir(parents=True,exist_ok=True)
  args.output.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps({k:result.get(k) for k in ('status','pass','total','error')},ensure_ascii=False))
 for c in result.get('checks',[]):
  if not c['pass']:print(json.dumps(c,ensure_ascii=False))
 return 0 if result['status']=='PASS' else 1
if __name__=='__main__':sys.exit(main())
