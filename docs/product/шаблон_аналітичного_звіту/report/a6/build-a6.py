#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,re
P=Path(__file__).resolve().parent
A=P.parent/'a5'
if not A.exists(): A=Path('/mnt/data/a5_in/report/a5')
M=json.loads((A/'SOURCE_MANIFEST_A5.json').read_text())
css=(P/'zonal.css').read_text();js=(P/'zonal.js').read_text()
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
manifest={'status':'DEMO_ONLY','base_head':'4669fb9a80d0758dc8b3416023e6ed7ea6d1e24b','modes':{}}
for mode,m in M['modes'].items():
 suf='' if mode=='partial' else '_'+mode
 b=(A/('FieldFactor_Report_A5'+suf+'.html')).read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256'];s=b.decode()
 changes=[("const migrated=new Set(['01','02','03','04','05','06']);","const migrated=new Set(['01','02','03','04','05','06','07']);"),('· A5</span>','· A6</span>'),("ready?(page==='06'?","ready?(page==='07'?'A6 · зональне управління на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='06'?"),('в поточному пакеті A5.','в поточному пакеті A6.'),('includes(win.location.hash)?win.location.hash.slice(1):"06";render();','includes(win.location.hash)?win.location.hash.slice(1):"07";render();'),('Розділи 03–06 оформлено в A2–A5; 07–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.','Розділи 03–07 оформлено в A2–A6; 08–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.'),('data-cell67="${i}" stroke="${st.cell===i?', "data-cell67=\"${i}\" data-zonal-value=\"${known(v)?v:''}\" stroke=\"${st.cell===i?"),('</head>','<style id="ff-a6-zonal-css">'+css+'</style></head>'),('</script>\n<script>\nfunction unlz4','</script>\n<script id="ff-a6-zonal-js">'+js+'</script>\n<script>\nfunction unlz4')]
 for x,y in changes:s=replace(s,x,y)
 rev=s
 for x,y in reversed(changes):rev=replace(rev,y,x)
 assert rev.encode()==b
 out=s.encode();name='FieldFactor_Report_A6'+suf+'.html';(P/name).write_bytes(out)
 payload=lambda t:re.search(r'<script[^>]*id="payload"[^>]*>(.*?)</script>',t,re.S)[1]
 assert payload(s)==payload(b.decode())
 manifest['modes'][mode]={'source_sha256':m['sha256'],'sha256':hashlib.sha256(out).hexdigest(),'blob':hashlib.sha1(b'blob '+str(len(out)).encode()+b'\0'+out).hexdigest(),'bytes':len(out),'reverse_exact':True,'payload_identical':True}
 print(mode,manifest['modes'][mode])
(P/'SOURCE_MANIFEST_A6.json').write_text(json.dumps(manifest,indent=2)+'\n')
