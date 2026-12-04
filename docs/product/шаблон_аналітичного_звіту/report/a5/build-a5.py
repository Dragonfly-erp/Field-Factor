#!/usr/bin/env python3
"""Rebuild A5 from exact A4 HTML and snapshotted shared adapters; no data edits."""
import hashlib,json,re
from pathlib import Path
P=Path(__file__).resolve().parent
M=json.loads((P/'SOURCE_MANIFEST_A5.json').read_text())
def blob(b):return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
css=(P/'shared/report-adapter.css').read_text();js=(P/'shared/report-adapter.js').read_text()
for mode,m in M['modes'].items():
 suffix='' if mode=='partial' else '_'+mode
 b=(P.parent/'a4'/('FieldFactor_Report_A4'+suffix+'.html')).read_bytes();assert blob(b)==m['source_blob'];s=b.decode()
 for tag,id,new in [('style','ff-a0-report-adapter',css),('script','ff-a0-report-adapter-js',js)]:
  pattern=r'(<'+tag+r' id="'+id+r'">)(.*?)(</'+tag+r'>)';assert len(re.findall(pattern,s,re.S))==1;s=re.sub(pattern,lambda x:x[1]+new+x[3],s,flags=re.S)
 s=replace(s,'includes(win.location.hash)?win.location.hash.slice(1):"05";render();','includes(win.location.hash)?win.location.hash.slice(1):"06";render();')
 s=replace(s,'Розділи 03–05 оформлено в A2–A4; 06–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–06 оформлено в A2–A5; 07–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.')
 out=s.encode();assert blob(out)==m['a5_blob'] and hashlib.sha256(out).hexdigest()==m['sha256'];(P/('FieldFactor_Report_A5'+suffix+'.html')).write_bytes(out);print(mode,'PASS',m['a5_blob'])
