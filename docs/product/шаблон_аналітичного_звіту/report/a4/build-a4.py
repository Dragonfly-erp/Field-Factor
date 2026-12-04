#!/usr/bin/env python3
"""A4 deterministic presentation-only upgrade from immutable accepted A3 artifacts.
Usage: python build-a4.py [--a3 PATH] [--shared PATH]
Shared sources are snapshotted in shared/. Accepted A3 rebuild is pinned to ca9bfd9b.
"""
from pathlib import Path
import argparse,hashlib,re,json
HERE=Path(__file__).resolve().parent
EXPECTED={'partial':'76d41a967ff8021e5b92efefcaaae36c6ef16c9a','rich':'a2edb33251e6686bf72f481c00bc9fd2c8188215','minimal':'8a7b206ed2e071d6ecd69daaffe0a8437afb14e7'}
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
 s=one(s,'includes(win.location.hash)?win.location.hash.slice(1):"04";render();','includes(win.location.hash)?win.location.hash.slice(1):"05";render();')
 s=one(s,'Розділи 03–04 оформлено в A2–A3; 05–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–05 оформлено в A2–A4; 06–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
 s=one(s,'05 доступний у базовому R4; окреме приймання Власником не зафіксовано.','05 оформлено в A4; очікує окремого приймання Власником.')
 return s

def main():
 p=argparse.ArgumentParser();p.add_argument('--a3',type=Path,default=HERE.parent/'a3');p.add_argument('--shared',type=Path,default=HERE/'shared');p.add_argument('--out',type=Path,default=HERE);a=p.parse_args()
 css=(a.shared/'report-adapter.css').read_text();js=(a.shared/'report-adapter.js').read_text();a.out.mkdir(exist_ok=True,parents=True);records={}
 for mode,expected in EXPECTED.items():
  suffix='' if mode=='partial' else '_'+mode;src=a.a3/('FieldFactor_Report_A3'+suffix+'.html');b=src.read_bytes();assert blob(b)==expected,(src,blob(b));s=b.decode();out=adapt(s,css,js);ob=out.encode();dest=a.out/('FieldFactor_Report_A4'+suffix+'.html');dest.write_bytes(ob)
  reverse=out
  for tag,ident in [('style','ff-a0-report-adapter'),('script','ff-a0-report-adapter-js')]:
   m=element(reverse,tag,ident);reverse=reverse[:m.start(2)]+element(s,tag,ident)[2]+reverse[m.end(2):]
  reverse=one(reverse,'includes(win.location.hash)?win.location.hash.slice(1):"05";render();','includes(win.location.hash)?win.location.hash.slice(1):"04";render();')
  reverse=one(reverse,'Розділи 03–05 оформлено в A2–A4; 06–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–04 оформлено в A2–A3; 05–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
  reverse=one(reverse,'05 оформлено в A4; очікує окремого приймання Власником.','05 доступний у базовому R4; окреме приймання Власником не зафіксовано.')
  assert reverse==s
  data=lambda h:re.search(r'<script id="payload"[^>]*>(.*?)</script>',h,re.S)[1]
  assert data(s)==data(out)
  records[mode]={'source_blob':expected,'a4_blob':blob(ob),'sha256':hashlib.sha256(ob).hexdigest(),'bytes':len(ob),'reverse_exact':True,'payload_identical':True}
 (a.out/'SOURCE_MANIFEST_A4.json').write_text(json.dumps({'status':'DEMO_ONLY','accepted_a3_commit':'ca9bfd9bdd902de21ae1f267ad1d1dc2a8ac7f86','modes':records,'method':'Exact reverse transform; only common embedded adapter, default chapter, and two obsolete presentation status captions changed (01.7, 04.10).'},ensure_ascii=False,indent=2)+'\n');print(json.dumps(records,indent=2))
if __name__=='__main__':main()
