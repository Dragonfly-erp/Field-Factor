#!/usr/bin/env python3
"""A3 deterministic presentation-only upgrade from immutable accepted A2 artifacts.
Usage: python build-a3.py [--a2 PATH] [--shared PATH]
Shared sources live in report/a0. Accepted A2 rebuild is pinned to 333b715e.
"""
from pathlib import Path
import argparse,hashlib,re,json
HERE=Path(__file__).resolve().parent
EXPECTED={'partial':'7c3faa6f26e43107a4996e0968a5e5d13e91a736','rich':'b877aaf7345189a79c943409d967c9678cee5d17','minimal':'0d531b8613a9e5881ce88d2ddc4c72185f503453'}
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
 s=one(s,'includes(win.location.hash)?win.location.hash.slice(1):"03";render();','includes(win.location.hash)?win.location.hash.slice(1):"04";render();')
 s=one(s,'Розділ 03 оформлено в A2; 04–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–04 оформлено в A2–A3; 05–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
 s=one(s,'05 ще не створено.','05 доступний у базовому R4; окреме приймання Власником не зафіксовано.')
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--a2',type=Path,default=HERE.parent/'a2');p.add_argument('--shared',type=Path,default=HERE.parent/'a0');p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 css=(a.shared/'report-adapter.css').read_text();js=(a.shared/'report-adapter.js').read_text();a.out.mkdir(exist_ok=True,parents=True);records={}
 for mode,expected in EXPECTED.items():
  suffix='' if mode=='partial' else '_'+mode;src=a.a2/('FieldFactor_Report_A2'+suffix+'.html');b=src.read_bytes();assert blob(b)==expected,(src,blob(b));s=b.decode();out=adapt(s,css,js);ob=out.encode();dest=a.out/('FieldFactor_Report_A3'+suffix+'.html');dest.write_bytes(ob)
  # Reverse the two allowed literal changes and shared embedded assets to prove exact equality.
  reverse=out
  for tag,ident in [('style','ff-a0-report-adapter'),('script','ff-a0-report-adapter-js')]:
   m=element(reverse,tag,ident);reverse=reverse[:m.start(2)]+element(s,tag,ident)[2]+reverse[m.end(2):]
  reverse=one(reverse,'includes(win.location.hash)?win.location.hash.slice(1):"04";render();','includes(win.location.hash)?win.location.hash.slice(1):"03";render();')
  reverse=one(reverse,'Розділи 03–04 оформлено в A2–A3; 05–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділ 03 оформлено в A2; 04–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
  reverse=one(reverse,'05 доступний у базовому R4; окреме приймання Власником не зафіксовано.','05 ще не створено.')
  assert reverse==s
  data=lambda h:re.search(r'<script id="payload"[^>]*>(.*?)</script>',h,re.S)[1]
  assert data(s)==data(out)
  records[mode]={'source_blob':expected,'a3_blob':blob(ob),'sha256':hashlib.sha256(ob).hexdigest(),'bytes':len(ob),'reverse_exact':True,'payload_identical':True}
 (a.out/'SOURCE_MANIFEST_A3.json').write_text(json.dumps({'status':'DEMO_ONLY','accepted_a2_commit':'333b715e3269eba1817c921ee5a33af12d1b970b','modes':records,'method':'Exact reverse transform; only common embedded adapter, default chapter, and two obsolete presentation status captions changed (01.7, 04.10).'},ensure_ascii=False,indent=2)+'\n');print(json.dumps(records,indent=2))
if __name__=='__main__':main()
