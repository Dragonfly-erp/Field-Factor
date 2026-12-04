#!/usr/bin/env python3
"""Full A2 browser gate, exact A1 and A2 HTML; no fixture or DOM stub.
python test-full-a2.py --a1 ../a1 [--mode partial|rich|minimal]
Dependencies: Python Playwright, Pillow, lz4, Chromium.
"""
import argparse,base64,csv,hashlib,json,math,os,re
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
import lz4.block
P=Path(__file__).resolve().parent
M=json.loads((P/'SOURCE_MANIFEST_A2.json').read_text())
AXES='crop genotype fao rate date window spacing depth previous rotation type texture pH P K Mg S OM CEC Nrate Prate Krate care threat tillage tillpasses irrigated harvest zone rain weather year farm'.split()
MODES=['describe','compare','context','cause']
VIEWS={'desktop':(1440,1000),'tablet':(820,1100),'mobile':(390,844)}
COUNTS={'00':8,'01':7,'02':7,'03':8,'04':10,'05':9,'06':8,'07':8,'08':7,'09':8}
E=P/'evidence';E.mkdir(exist_ok=True)
def blob(f):
 b=f.read_bytes();return hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
def name(stage,mode):return 'FieldFactor_Report_'+stage+('' if mode=='partial' else '_'+mode)+'.html'
def payload(f):
 s=f.read_text();b=base64.b64decode(re.search(r'<script id="payload"[^>]*>(.*?)</script>',s,re.S)[1]);n=int(re.search(r'unlz4\(bytes,(\d+)\)',s)[1]);return json.loads(lz4.block.decompress(b,uncompressed_size=n))
def scope(pg):
 m=re.search(r'(\d+) полів / ([\d\s,.]+) га',pg.locator('#context').inner_text());return (int(m[1]),float(re.sub(r'\s','',m[2]).replace(',','.'))) if m else (-1,-1)
def signature(pg):
 # Compare all original analytic text, table cells, chart geometry/labels and action data.
 # Remove only presentation additions from detached clone, never from live DOM.
 return pg.evaluate('''()=>{const r=document.querySelector('#report').cloneNode(true);for(const x of r.querySelectorAll('.ff-chart-hint,.ff-chart-values'))x.remove();const txt=s=>(s||'').replace(/\\s+/g,' ').trim();return {text:txt(r.textContent),sections:[...r.querySelectorAll('section[id]')].map(x=>x.id),tables:[...r.querySelectorAll('table')].map(t=>[...t.rows].map(row=>[...row.cells].map(c=>txt(c.textContent)))),charts:[...r.querySelectorAll('svg.chart')].map(s=>({view:s.getAttribute('viewBox'),data:[...s.querySelectorAll('circle,rect,polygon,line,path,text,title,polyline')].map(x=>[x.tagName,...['x','y','x1','x2','y1','y2','cx','cy','r','width','height','points','d','fill','stroke'].map(a=>x.getAttribute(a)),txt(x.textContent)])})),actions:[...r.querySelectorAll('*')].flatMap(x=>{let a=[...x.attributes].filter(a=>a.name.startsWith('data-')&&!a.name.startsWith('data-ff-'));return a.length?[[x.tagName,...a.map(a=>[a.name,a.value])]]:[]}),selects:[...r.querySelectorAll('select')].map(s=>[s.id,[...s.options].map(o=>[o.value,txt(o.textContent),o.defaultSelected])])}}''')
def go(pg,ch,view):
 if view=='mobile':pg.locator('.ff-mobile-page').select_option(ch)
 else:pg.locator(f'.rail button[data-page="{ch}"]').click()
 pg.wait_for_selector(f'#report[data-ff-page="{ch}"]')
def sel(pg,id,v):pg.locator('#'+id).select_option(str(v))
def mode_button(pg,m):pg.locator(f'#s036 [data-mode34="{m}"]').click()
def reset(pg):pg.locator('[data-reset="1"]').click()
def save(pg,path):
 pg.evaluate("window.scrollTo({top:0,left:0,behavior:'instant'})");pg.wait_for_function('scrollY===0');pg.screenshot(path=str(path),full_page=True,animations='disabled',timeout=60000)
def screenshot(pg,selector,path):
 pg.locator(selector).evaluate('(e)=>e.scrollIntoView({block:"start",behavior:"instant"})');pg.screenshot(path=str(path),animations='disabled')
def execute(mode,a1dir):
 a1=a1dir/name('A1',mode);a2=P/name('A2',mode);checks=[]
 def ck(ok,label,detail=None):
  q={'label':label,'pass':bool(ok)}
  if detail is not None:q['detail']=detail
  checks.append(q)
  if not ok:print('FAIL',mode,label,detail,flush=True)
 rec=M['modes'][mode];assert blob(a1)==rec['source_blob'] and blob(a2)==rec['a2_blob'];D=payload(a2);assert D==payload(a1)
 history={h['id']:h for h in D['history']};refs={r['id']:r for r in D['relative']};rs=[h for h in D['history'] if h['harvest_year']==2026];known=sum((h.get('harvest') or {}).get('yield_t_ha') is not None for h in rs)
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);ver=b.version
  for view,(width,height) in VIEWS.items():
   k=mode+'/'+view+'/';c=b.new_context(viewport={'width':width,'height':height},offline=True,accept_downloads=True,reduced_motion='reduce');pg=c.new_page();errs=[];req=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:req.append(r.url));pg.set_default_timeout(60000)
   def check(ok,label,d=None):ck(ok,k+label,d)
   def layout(label):
    r=pg.evaluate('''()=>({doc:document.documentElement.scrollWidth<=innerWidth+1,sections:[...document.querySelectorAll('#report section.section')].filter(s=>s.scrollWidth>s.clientWidth+2).map(s=>s.id)})''');check(r['doc'] and not r['sections'],label+' local overflow only',r if not r['doc'] or r['sections'] else None)
   try:
    pg.set_content(a2.read_text(),wait_until='domcontentloaded',timeout=60000);pg.wait_for_selector('#s036');check(pg.locator('#report').get_attribute('data-ff-page')=='03','initial chapter 03');check(pg.locator('#report').get_attribute('data-ff-a1') is not None,'migrated style');check(scope(pg)==(100,5000),'whole farm denominator');check(pg.locator('#report section.section').evaluate_all('(a)=>a.map(s=>s.id)')==['s03'+str(i) for i in range(1,9)],'8 exact section IDs');layout('default');check(pg.locator('#report .grid').first.evaluate('(g)=>getComputedStyle(g).gridTemplateColumns.split(" ").length')=={'desktop':12,'tablet':8,'mobile':4}[view],'12/8/4 grid');check(pg.locator('#report > .kpis .kpi').nth(1).locator('b').inner_text()==f'{known}/100','yield coverage matches payload')
    check(pg.locator('#axis34 option').evaluate_all('(a)=>a.map(x=>x.value)')==AXES,'33 primary axes exact');check(pg.locator('#context34 option').evaluate_all('(a)=>a.map(x=>x.value)')==['none']+AXES,'34 context choices exact');check(pg.locator('#axis34 optgroup').count()==7,'axis family grouping');check(pg.locator('[data-mode34]').evaluate_all('(a)=>a.map(x=>x.dataset.mode34)')==MODES,'four modes exact');check(pg.locator('#s036 [data-preset34]').count()==11,'11 presets');check(pg.locator('#s036 [data-mode34="compare"]').get_attribute('aria-pressed')=='true','selected mode accessibility');check(pg.locator('#metric34 option').evaluate_all('(a)=>a.map(x=>x.value)')==['index'],'mixed crops force index')
    for s in pg.locator('#report section.section').all():check(s.is_visible() and bool(s.inner_text().strip()),s.get_attribute('id')+' nonempty visible')
    pg.screenshot(path=str(E/f'{mode}_{view}_03_first.png'),animations='disabled');full=E/f'{mode}_{view}_03_full.png';save(pg,full)
    with Image.open(full) as im:
     for s in pg.locator('#report section.section').all():
      rect=s.evaluate('(e)=>{let r=e.getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.right+scrollX,r.bottom+scrollY]}');im.crop((math.floor(rect[0]),math.floor(rect[1]),math.ceil(rect[2]),math.ceil(rect[3]))).save(E/f'{mode}_{view}_{s.get_attribute("id")}.png')
    screenshot(pg,'#s036',E/f'{mode}_{view}_laboratory.png');screenshot(pg,'#s037',E/f'{mode}_{view}_spatial.png')
    if view=='desktop':
     base=c.new_page();base.set_content(a1.read_text(),wait_until='domcontentloaded',timeout=60000)
     for y in ('2026','2021'):
      for ch in COUNTS:
       go(pg,ch,view);go(base,ch,view);sel(pg,'year',y);sel(base,'year',y)
       ids=pg.locator('#report section.section').evaluate_all('(a)=>a.map(s=>s.id)');check(len(ids)==COUNTS[ch] and len(set(ids))==COUNTS[ch],f'{y}/{ch} section count')
       if ch in ('01','02','03'):
        a=signature(pg);z=signature(base);z['text']=z['text'].replace('Розділи 03–09 доступні у базовому R4; їхнє оформлення ще не фіналізовано в A1.','Розділ 03 оформлено в A2; 04–09 доступні у базовому R4, їхнє оформлення ще не фіналізовано.');check(a==z,f'{y}/{ch} semantic parity against A1',[key for key in a if a[key]!=z[key]] or None)
     base.close();go(pg,'03',view);reset(pg)
    sel(pg,'crop','MZE');check(scope(pg)[0]==sum(h['crop']=='MZE' for h in rs),'crop selection exact count');check(pg.locator('#metric34 option').evaluate_all('(a)=>a.map(x=>x.value)')==['index','yield'],'single crop physical metric');sel(pg,'metric34','yield');check(pg.locator('#metric34').input_value()=='yield','physical metric selected');sel(pg,'metric34','index')
    for axis in (AXES if view=='desktop' else ['genotype','rate','pH','rain','previous']):
     sel(pg,'axis34',axis);check(pg.locator('#axis34').input_value()==axis and pg.locator('#s036 .kpis').first.locator('.kpi').count()==4,'axis '+axis+' rendered');layout('axis '+axis)
    if view=='desktop':
     sel(pg,'axis34','crop')
     for axis in ['none']+AXES:
      sel(pg,'context34',axis);check(pg.locator('#context34').input_value()==axis and pg.locator('#s036 .kpis').first.locator('.kpi').count()==4,'context '+axis+' rendered')
    reset(pg);sel(pg,'axis34','crop');sel(pg,'context34','zone')
    for m in MODES:
     mode_button(pg,m);check(pg.locator(f'[data-mode34="{m}"]').get_attribute('aria-pressed')=='true','mode '+m);layout('mode '+m)
     if m=='cause':check('Причинний режим належить розділу 05' in pg.locator('#s036').inner_text() and pg.locator('#s036 [data-page="05"]').count()==1,'cause guarded and link 05')
    mode_button(pg,'context')
    for pre in (pg.locator('#s036 [data-preset34]').evaluate_all('(a)=>a.map(x=>x.dataset.preset34)') if view=='desktop' else ['genotype|texture','rate|weather','Nrate|K']):
     pg.locator(f'#s036 [data-preset34="{pre}"]').click();a,z=pre.split('|');check(pg.locator('#axis34').input_value()==a and pg.locator('#context34').input_value()==z and pg.locator('[data-mode34="context"]').get_attribute('aria-pressed')=='true','preset '+pre)
    reset(pg);sel(pg,'axis34','crop');sel(pg,'context34','none');sel(pg,'period34','all');check('600' in pg.locator('#s036 .kpis').first.locator('.kpi').first.inner_text(),'600 field-seasons historical period');check(pg.locator('#spatial34 option').count()==601,'historical spatial choices');sel(pg,'year','2021');check('100' in pg.locator('#s036 .kpis').first.locator('.kpi').first.inner_text(),'period through 2021');sel(pg,'year','2026');sel(pg,'period34','year');sel(pg,'min34','5');check(pg.locator('#min34').input_value()=='5','min n filter');sel(pg,'min34','1')
    if known:
     check(pg.locator('#cohortA34 option').count()>=2,'two cohorts available');opts=pg.locator('#cohortA34 option').evaluate_all('(a)=>a.map(o=>o.value)');sel(pg,'cohortA34',opts[-1]);sel(pg,'cohortB34',opts[0]);check(pg.locator('#cohortA34').input_value()==opts[-1] and pg.locator('#cohortB34').input_value()==opts[0],'A/B selections persist');check('Δ B − A' in pg.locator('#s036').inner_text(),'contrast labeled')
     details=pg.locator('#s036 details').filter(has=pg.locator('[data-csv34="lab"]'));details.locator('summary').click()
     with pg.expect_download() as d:pg.locator('#s036 [data-csv34="lab"]').click()
     csvp=E/f'{mode}_{view}_laboratory.csv';d.value.save_as(str(csvp));rows=list(csv.DictReader(csvp.open(encoding='utf-8-sig',newline=''),delimiter=';'))
     expected={h['id'] for h in rs if h.get('harvest') and h['harvest'].get('yield_t_ha') is not None and refs.get(h['id'],{}).get('ratio') is not None and h.get('crop') is not None};check(set(r['id'] for r in rows)==expected and len(rows)==len(expected),'CSV exact eligible season IDs',{'actual':len(rows),'expected':len(expected)});check(all(r['status']=='DEMO_ONLY' and r['axis']=='crop' and r['context']=='none' and r['crop']==history[r['id']]['crop'] and int(r['year'])==history[r['id']]['harvest_year'] and float(r['area_ha'])==history[r['id']]['area_ha'] and float(r['yield_t_ha'])==history[r['id']]['harvest']['yield_t_ha'] and abs(float(r['relative_index'])-refs[r['id']]['ratio'])<1e-12 for r in rows),'CSV exact values and provenance')
     mark=pg.locator('#s036 svg [data-season34]').first;sid=mark.get_attribute('data-season34');mark.focus();pg.keyboard.press('Enter');check(pg.locator('#drawer').get_attribute('aria-hidden')=='false' and sid in pg.locator('#drawer h2').inner_text(),'keyboard chart point exact record');pg.keyboard.press('Tab');check(pg.evaluate("document.querySelector('#drawer').contains(document.activeElement)"),'drawer focus trap');pg.keyboard.press('Escape');check(mark.evaluate('(e)=>document.activeElement===e') and pg.locator('#drawer').get_attribute('aria-hidden')=='true','drawer closes and focus returns')
    else:check('Немає спільно відомої врожайності' in pg.locator('#s036').inner_text() and pg.locator('#s036 [data-csv34]').count()==0,'minimal does not fabricate cohorts or CSV')
    reset(pg);m=pg.locator('#s033 .matrix-btn[data-season34]').first;sid=m.get_attribute('data-season34');m.click();check(sid in pg.locator('#drawer h2').inner_text(),'matrix opens historical season '+sid);pg.locator('#drawer [data-open-season34]').click();check(pg.locator('#report').get_attribute('data-ff-page')=='02' and pg.locator('#year').input_value()==str(history[sid]['harvest_year']) and pg.locator('#field').input_value()==history[sid]['field_id'],'historical drilldown carries year and field');go(pg,'03',view);check(pg.locator('#field').input_value()==history[sid]['field_id'],'return preserves field selection');reset(pg)
    sel(pg,'spatial34','D024-2026');kinds=pg.locator('#mapKind34 option').evaluate_all('(a)=>a.map(o=>o.value)');check(len(kinds)==6 and pg.locator('#mapOther34 option').evaluate_all('(a)=>a.map(o=>o.value)')==kinds,'six distinct spatial source kinds');maprows={m['kind']:m for m in D['maps'] if m['season_id']=='D024-2026'}
    for kind in kinds:
     sel(pg,'mapKind34',kind);panel=pg.locator('#s037 .grid > .panel').first
     check((maprows[kind]['id'] in panel.inner_text() and panel.locator('svg title').count()==16) if kind in maprows else ('Немає карти обраного джерела' in panel.inner_text() and panel.locator('svg').count()==0),'spatial source exact '+kind)
    sel(pg,'mapKind34','sowing_plan');sel(pg,'mapOther34','sowing_actual');layout('spatial pair');check(pg.locator('#mapOther34').input_value()=='sowing_actual','map B independently selectable')
    if 'sowing_plan' in maprows and 'sowing_actual' in maprows and maprows['sowing_plan']['op_id']==maprows['sowing_actual']['op_id']:check('План / виконання · той самий op_id' in pg.locator('#s037').inner_text(),'same-operation map comparison')
    pg.locator('#s037 [data-season34="D024-2026"]').first.click();check('D024-2026' in pg.locator('#drawer h2').inner_text(),'spatial passport');pg.keyboard.press('Escape')
    reset(pg);go(pg,'04',view);check(pg.locator('#report').get_attribute('data-ff-a1') is None,'04 not marked migrated');go(pg,'03',view);check(pg.locator('#report').get_attribute('data-ff-a1') is not None,'return A2 style')
    for ch in ['01','02']:
     go(pg,ch,view);check(pg.locator('#report').get_attribute('data-ff-a1') is not None and pg.locator('#report section.section').count()==7,'accepted '+ch+' remains migrated');layout('accepted '+ch)
    go(pg,'03',view);reset(pg);check(scope(pg)==(100,5000),'reset restores scope')
   except Exception as e:check(False,'runtime exception',str(e))
   check(not errs,'no page errors',errs or None);check(not req,'offline no requests',req or None);c.close();print(mode,view,'done',sum(x['pass'] for x in checks),len(checks),flush=True)
  b.close()
 out={'status':'PASS' if all(x['pass'] for x in checks) else 'FAIL','mode':mode,'chromium':ver,'scope':'Full exact A2 HTML, offline Chromium; exact A1 semantic comparison on desktop','git_blob':rec['a2_blob'],'sha256':rec['sha256'],'checks':len(checks),'pass':sum(x['pass'] for x in checks),'results':checks};(P/f'QA_A2_{mode}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=list(M['modes']));p.add_argument('--a1',type=Path,default=P.parent/'a1');a=p.parse_args();rs=[execute(m,a.a1) for m in ([a.mode] if a.mode else M['modes'])];raise SystemExit(int(any(x['status']!='PASS' for x in rs)))
