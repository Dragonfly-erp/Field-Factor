#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,argparse
HERE=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();ap.add_argument('--report-root',type=Path);ap.add_argument('--output-dir',type=Path,default=HERE);args=ap.parse_args()
P=args.report_root or next((p for p in [HERE.parent,HERE.parent.parent,HERE.parent/'fieldfactor/report'] if (p/'a6').exists() and (p/'a7').exists()),None)
if P is None:ap.error('Pass --report-root containing a6/ and a7/.')
OUT=args.output_dir.resolve();OUT.mkdir(parents=True,exist_ok=True)
source={}
for stage in ['a6','a7']:
 source[stage]={}
 for mode in ['partial','rich','minimal']:
  name='FieldFactor_Report_'+stage.upper()+('' if mode=='partial' else '_'+mode)+'.html';b=(P/stage/name).read_bytes()
  source[stage][mode]={'name':name,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b),'html':b.decode()}
js=(HERE/'browser_fixture.js').read_text()
encoded=json.dumps(source,ensure_ascii=False).replace('<','\\u003c')
html='''<!doctype html><html lang="uk"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline' 'unsafe-eval'; style-src 'unsafe-inline'; frame-src blob:; connect-src 'none'; img-src data:; base-uri 'none'; form-action 'none'"><title>FieldFactor A7 · Offline QA fixture</title><style>*{box-sizing:border-box}body{font:14px system-ui;background:#eef2f3;color:#1c2832;margin:16px}button,select{font:inherit;padding:10px;margin:4px;border:1px solid #bdceca;border-radius:10px;background:white}#progress{white-space:pre-wrap;max-height:260px;overflow:auto;background:white;padding:12px;border-radius:12px}#output{width:100%;height:300px;font:12px monospace}iframe{display:block;border:0;box-sizing:content-box;background:white}#activewrap{max-width:100%;overflow:auto}#baseline{position:absolute;left:-20000px;top:0;visibility:hidden}#running{color:#247d67;font-weight:bold}</style></head><body><h1>FieldFactor A7 · браузерна перевірка</h1><p>Точні A6/A7 HTML у реальних iframe через Blob URL. Синтетичні DOM-події; перевірки справжньою клавіатурою та завантаженням виконуються окремо.</p><div><button id="run">Запустити 3×3</button><select id="mode"><option value="all">Усі набори</option><option>partial</option><option>rich</option><option>minimal</option></select><select id="viewport"><option value="all">Усі розміри</option><option>desktop</option><option>tablet</option><option>mobile</option></select><button id="save">Завантажити JSON</button><span id="running">Готово до запуску</span></div><pre id="progress"></pre><textarea id="output" aria-label="QA JSON output" readonly></textarea><div id="activewrap"><iframe id="active" title="A7 report under test"></iframe></div><iframe id="baseline" title="A6 baseline"></iframe><script>const SOURCE='''+encoded+';\n'+js+'</script></body></html>'
out=OUT/'A7_browser_fixture.html';out.write_text(html)
meta={'fixture_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'fixture_bytes':out.stat().st_size,'sources':{k:{m:{z:v[z] for z in ['name','sha256','bytes']} for m,v in x.items()} for k,x in source.items()}}
(OUT/'FIXTURE_SOURCE_MANIFEST.json').write_text(json.dumps(meta,indent=2))
print(json.dumps({'path':str(out),'bytes':out.stat().st_size,'sha256':meta['fixture_sha256']}))
