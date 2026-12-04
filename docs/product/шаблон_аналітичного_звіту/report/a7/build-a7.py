#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,re
P=Path(__file__).resolve().parent
A=P.parent/'a6'
M=json.loads((A/'SOURCE_MANIFEST_A6.json').read_text())
css=(P/'planning.css').read_text();js=(P/'planning.js').read_text()
def replace(s,a,b):
 assert s.count(a)==1,a
 return s.replace(a,b,1)
manifest={'status':'DEMO_ONLY','base_head':'98f23d1f06841c612ad7b9eba7ff1cbe8ea58d84','modes':{}}
for mode,m in M['modes'].items():
 suf='' if mode=='partial' else '_'+mode
 b=(A/('FieldFactor_Report_A6'+suf+'.html')).read_bytes();assert hashlib.sha256(b).hexdigest()==m['sha256'];s=b.decode()
 changes=[("const migrated=new Set(['01','02','03','04','05','06','07']);", "const migrated=new Set(['01','02','03','04','05','06','07','08','09']);"), ('· A6</span>', '· A7</span>'), ("ready?(page==='07'?", "ready?(['08','09'].includes(page)?'A7 · пріоритети та стратегія на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='07'?"), ('в поточному пакеті A6.', 'в поточному пакеті A7.'), ('includes(win.location.hash)?win.location.hash.slice(1):"07";render();', 'includes(win.location.hash)?win.location.hash.slice(1):"08";render();'), ('Розділи 03–07 оформлено в A2–A6; 08–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.', 'Розділи 03–09 оформлено в A2–A7; приймання звіту окреме.')]+[('</head>','<style id="ff-a7-planning-css">'+css+'</style></head>'),('</script>\n<script>\nfunction unlz4','</script>\n<script id="ff-a7-planning-js">'+js+'</script>\n<script>\nfunction unlz4')]
 # A7: the local crop filter must address the same records in map and table.
 changes += [('p=chosen(),selected=new Set(p?.action_ids??[]),ids=uniq(sc.a.filter(x=>selected.has(x.id)).map(x=>x.field_id));', 'p=chosen(),selected=new Set(p?.action_ids??[]),visibleFields=new Set(a.map(h=>h.field_id)),ids=uniq(sc.a.filter(x=>selected.has(x.id)&&visibleFields.has(x.field_id)).map(x=>x.field_id));'), ('panel("Адреси обраного пакета","Не карта внесення і не карта затвердженого бюджету",mapGap05(sc.rs,[],"gap_ha",ids)', 'panel("Адреси обраного пакета","Не карта внесення і не карта затвердженого бюджету",mapGap05(a,[],"gap_ha",ids)')]
 for x,y in changes:s=replace(s,x,y)
 rev=s
 for x,y in reversed(changes):rev=replace(rev,y,x)
 assert rev.encode()==b
 out=s.encode();name='FieldFactor_Report_A7'+suf+'.html';(P/name).write_bytes(out)
 payload=lambda t:re.search(r'<script[^>]*id="payload"[^>]*>(.*?)</script>',t,re.S)[1]
 assert payload(s)==payload(b.decode())
 manifest['modes'][mode]={'source_sha256':m['sha256'],'sha256':hashlib.sha256(out).hexdigest(),'blob':hashlib.sha1(b'blob '+str(len(out)).encode()+b'\0'+out).hexdigest(),'bytes':len(out),'reverse_exact':True,'payload_identical':True}
 print(mode,manifest['modes'][mode])
(P/'SOURCE_MANIFEST_A7.json').write_text(json.dumps(manifest,indent=2)+'\n')
