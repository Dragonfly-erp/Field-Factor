#!/usr/bin/env python3
"""A2 deterministic presentation-only upgrade from immutable accepted A1 artifacts.
Usage: python build-a2.py [--a1 PATH] [--shared PATH]
Shared sources live in report/a0. Accepted A1 rebuild is pinned to ad9b8ef.
"""
from pathlib import Path
import argparse,hashlib,re,json
HERE=Path(__file__).resolve().parent
EXPECTED={'partial':'b937bff890ef7ffaf6d38fb2a6eabe2036f89d3a','rich':'c03dc4952b2aca900085af4b53cb02582bde091e','minimal':'ea55e22eda23ba15add54004ed4af9c9bb2959c7'}
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def one(s,a,b):
 if s.count(a)!=1:raise ValueError('Missing or ambiguous anchor: '+a[:120])
 return s.replace(a,b,1)
def element(s,tag,ident):
 m=re.search(r'(<'+tag+r' id="'+re.escape(ident)+r'">)(.*?)(</'+tag+r'>)',s,re.S)
 if not m:raise ValueError(ident)
 return m

def adapt(s,css,js):
 for tag,ident,value in [('style','ff-a0-report-adapter',css),('script','ff-a0-report-adapter-js',js)]:
  m=element(s,tag,ident);s=s[:m.start(2)]+value+s[m.end(2):]
 s=one(s,'includes(win.location.hash)?win.location.hash.slice(1):"01";render();','includes(win.location.hash)?win.location.hash.slice(1):"03";render();')
 s=one(s,'Розділи 03–09 доступні у базовому R4; їхнє оформлення ще не фіналізовано в A1.','Розділ 03 оформлено в A2; 04–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--a1',type=Path,default=HERE.parent/'a1');p.add_argument('--shared',type=Path,default=HERE.parent/'a0');p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 css=(a.shared/'report-adapter.css').read_text();js=(a.shared/'report-adapter.js').read_text();a.out.mkdir(exist_ok=True,parents=True);records={}
 for mode,expected in EXPECTED.items():
  suffix='' if mode=='partial' else '_'+mode;src=a.a1/('FieldFactor_Report_A1'+suffix+'.html');b=src.read_bytes();assert blob(b)==expected,(src,blob(b));s=b.decode();out=adapt(s,css,js);ob=out.encode();dest=a.out/('FieldFactor_Report_A2'+suffix+'.html');dest.write_bytes(ob)
  # Reverse the two allowed literal changes and shared embedded assets to prove exact equality.
  reverse=out
  for tag,ident in [('style','ff-a0-report-adapter'),('script','ff-a0-report-adapter-js')]:
   m=element(reverse,tag,ident);reverse=reverse[:m.start(2)]+element(s,tag,ident)[2]+reverse[m.end(2):]
  reverse=one(reverse,'includes(win.location.hash)?win.location.hash.slice(1):"03";render();','includes(win.location.hash)?win.location.hash.slice(1):"01";render();')
  reverse=one(reverse,'Розділ 03 оформлено в A2; 04–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–09 доступні у базовому R4; їхнє оформлення ще не фіналізовано в A1.')
  assert reverse==s
  data=lambda h:re.search(r'<script id="payload"[^>]*>(.*?)</script>',h,re.S)[1]
  assert data(s)==data(out)
  records[mode]={'source_blob':expected,'a2_blob':blob(ob),'sha256':hashlib.sha256(ob).hexdigest(),'bytes':len(ob),'reverse_exact':True,'payload_identical':True}
 (a.out/'SOURCE_MANIFEST_A2.json').write_text(json.dumps({'status':'DEMO_ONLY','accepted_a1_commit':'ad9b8efbd8f8c8b3c3186d7365115045383623f4','modes':records,'method':'Exact reverse transform; only common embedded adapter, default chapter, and one obsolete status caption changed.'},ensure_ascii=False,indent=2)+'\n');print(json.dumps(records,indent=2))
if __name__=='__main__':main()
