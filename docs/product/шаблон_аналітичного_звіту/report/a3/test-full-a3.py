#!/usr/bin/env python3
"""Browser gate on the exact A3 HTML: all chapter-04 controls and sections.
Run: python test-full-a3.py [--mode partial|rich|minimal]
The legacy analytics are compared with exact A2 DOM signatures; A1/A2
regression scripts run separately. No fabricated fixtures or network access.
"""
import importlib.util,json,hashlib,math,os,argparse,re
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright
P=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('reg',P/'test-a2-regression.py');reg=importlib.util.module_from_spec(spec);spec.loader.exec_module(reg)
M=json.loads((P/'SOURCE_MANIFEST_A3.json').read_text());E=P/'evidence';E.mkdir(exist_ok=True)
IDS=['s04'+str(i) for i in range(1,11)]
CONTROLS={'nut34','spatial34','mapKind34','mapOther34'}

def snapshot(pg):
 return pg.evaluate('''()=>[...document.querySelectorAll('#report section.section')].map(s=>({id:s.id,title:s.querySelector('h2').textContent,panels:s.querySelectorAll('.panel').length,charts:s.querySelectorAll('svg.chart').length,tables:s.querySelectorAll('table').length,details:[...s.querySelectorAll('details:not(.ff-chart-values)>summary')].map(x=>x.textContent),selects:[...s.querySelectorAll('select')].map(x=>({id:x.id,options:[...x.options].map(o=>o.value)})),actions:[...new Set([...s.querySelectorAll('*')].flatMap(x=>[...x.attributes].filter(a=>a.name.startsWith('data-')&&!a.name.startsWith('data-ff-')).map(a=>a.name)))].sort()}))''')

def execute(mode):
 rec=M['modes'][mode];a3=P/reg.name('A3',mode);a2=P.parent/'a2'/reg.name('A2',mode)
 assert reg.blob(a3)==rec['a3_blob'] and reg.blob(a2)==rec['source_blob']
 D=reg.payload(a3);assert D==reg.payload(a2)
 history={h['id']:h for h in D['history']};checks=[];inventory={};year=2026;rs=[h for h in history.values() if h['harvest_year']==year]
 with sync_playwright() as w:
  b=w.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);ver=b.version
  for view,(width,height) in reg.VIEWS.items():
   c=b.new_context(viewport={'width':width,'height':height},offline=True,reduced_motion='reduce',accept_downloads=True);pg=c.new_page();pg.set_default_timeout(60000);errs=[];req=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:req.append(r.url));key=f'{mode}/{view}/'
   def ck(ok,label,detail=None):
    checks.append({'label':key+label,'pass':bool(ok),**({'detail':detail} if detail is not None else {})});
    if not ok:print('FAIL',key+label,detail,flush=True)
   def layout(label):
    x=pg.evaluate('''()=>({doc:document.documentElement.scrollWidth<=innerWidth+1,sections:[...document.querySelectorAll('#report section.section')].filter(s=>s.scrollWidth>s.clientWidth+2).map(s=>s.id)})''');ck(x['doc'] and not x['sections'],label+' local overflow only',x if not x['doc'] or x['sections'] else None)
   def go(ch):reg.go(pg,ch,view)
   def select(id,v):reg.sel(pg,id,v)
   def reset():reg.reset(pg)
   def open_season(mark,label,keyboard=False):
    sid=mark.get_attribute('data-season34') or mark.get_attribute('data-field')+'-2026'
    if keyboard:mark.focus();pg.keyboard.press('Enter')
    else:mark.click()
    ck(pg.locator('#drawer').get_attribute('aria-hidden')=='false' and sid in pg.locator('#drawer h2').inner_text(),label+' exact passport '+sid)
    ck('Сівба та попередник' in pg.locator('#drawer').inner_text() and 'Журнал операцій' in pg.locator('#drawer').inner_text(),label+' full evidence')
    pg.keyboard.press('Tab');ck(pg.evaluate("document.querySelector('#drawer').contains(document.activeElement)"),label+' focus contained');pg.keyboard.press('Escape');ck(pg.locator('#drawer').get_attribute('aria-hidden')=='true',label+' Escape closes');ck(mark.evaluate('(e)=>document.activeElement===e'),label+' restore focus')
   try:
    pg.set_content(a3.read_text(),wait_until='domcontentloaded',timeout=60000);pg.wait_for_selector('#s041');ck(pg.locator('#report').get_attribute('data-ff-page')=='04','default chapter 04');ck(pg.locator('#report').get_attribute('data-ff-a1') is not None,'approved style');ck(reg.scope(pg)==(100,5000),'whole farm');ck(pg.locator('#report section.section').evaluate_all('(a)=>a.map(s=>s.id)')==IDS,'all 10 exact IDs');ck(pg.locator('#report .grid').first.evaluate('(g)=>getComputedStyle(g).gridTemplateColumns.split(" ").length')=={'desktop':12,'tablet':8,'mobile':4}[view],'12/8/4 grid');layout('default')
    kpis=pg.locator('#report > .kpis .kpi b').all_inner_texts();ck(kpis[0]=='100' and kpis[1]==f"{sum(bool(h.get('sowing')) for h in rs)}/100" and kpis[3]==f"{sum((h.get('care') or {}).get('status')=='recorded' for h in rs)}/100",'sowing and care coverage match payload',kpis)
    inventory[view]=snapshot(pg);ck(set(x['id'] for x in inventory[view])==set(IDS),'inventory all sections');ck(set(x['id'] for s in inventory[view] for x in s['selects'])==CONTROLS,'all 4 local selects inventoried')
    # Full-page images with every section separately inspectable.
    reg.save(pg,E/f'{mode}_{view}_04_full.png');pg.screenshot(path=str(E/f'{mode}_{view}_04_first.png'),animations='disabled')
    for sec in pg.locator('#report section.section').all():
     sid=sec.get_attribute('id');ck(sec.is_visible() and bool(sec.inner_text().strip()),sid+' visible content');ck(sec.evaluate('(e)=>e.scrollWidth<=e.clientWidth+2'),sid+' no section overflow')
     if view in ('desktop','mobile'):
      reg.screenshot(pg,'#'+sid,E/f'{mode}_{view}_{sid}.png')
     # Exercise every original disclosure and the accessible chart-value disclosures.
     for sm in sec.locator('details > summary').all():
      if not sm.is_visible():continue
      sm.click();ck(sm.evaluate('(e)=>e.parentElement.open'),sid+' disclosure '+sm.inner_text()[:100]);sm.click()
     # Each direction with actual season addresses opens the same original passport.
     mark=sec.locator('[data-season34]:visible').first
     if mark.count():open_season(mark,sid+' address',keyboard=True)
    if pg.locator('#s041 svg [data-field]').count():open_season(pg.locator('#s041 svg [data-field]').first,'rotation map',keyboard=True)
    if pg.locator('#s045 svg [data-season34]').count():open_season(pg.locator('#s045 svg [data-season34]').first,'K scatter',keyboard=True)
    ck('Висів ≠ сходи ≠ стояння' in pg.locator('#s043').inner_text(),'seeding semantic guard');ck('Не оцінюємо період окупності' in pg.locator('#s045').inner_text() or 'Не означає відсутність потреби' in pg.locator('#s045').inner_text(),'liming guard');ck('відсутність запису не відсутність загрози' in pg.locator('#s046').inner_text(),'protection unknown guard');ck('No-till за відсутнім журналом не визначаємо' in pg.locator('#s047').inner_text(),'tillage unknown guard');ck('Не оцінюємо втрати збирання без вимірів' in pg.locator('#s048').inner_text(),'harvest guard');ck('не собівартість' in pg.locator('#s049').inner_text(),'cost boundary');ck('Покриття не score' in pg.locator('#s0410').inner_text(),'coverage not quality score')
    # All filters, including 2021 history and a crop/field/empty-cohort path.
    select('year','2021');ck('2021' in pg.locator('#context').inner_text(),'year 2021');layout('2021');select('year','2026');select('crop','MZE');ck(reg.scope(pg)[0]==sum(h['crop']=='MZE' for h in rs),'crop exact');layout('crop');select('crop','all');farm=pg.locator('#farm option').nth(1).get_attribute('value');select('farm',farm);ck(0<reg.scope(pg)[0]<100,'farm exact subset');field=pg.locator('#field option').nth(1).get_attribute('value');select('field',field);ck(reg.scope(pg)[0]==1,'field exact subset');layout('field');reset();ck(reg.scope(pg)==(100,5000),'reset')
    if view=='mobile':pg.locator('#ff-mobile-section').select_option('s045');ck(pg.locator('#s045 h2').evaluate('(e)=>document.activeElement===e'),'mobile subsection focus')
    # Every nutrient option and every map source in both independent selectors.
    for v in pg.locator('#nut34 option').evaluate_all('(a)=>a.map(o=>o.value)'):
     select('nut34',v);ck(pg.locator('#nut34').input_value()==v,'nutrient '+v);ck(pg.locator('#nut34').evaluate('(e)=>document.activeElement===e'),'nutrient '+v+' focus restored');layout('nutrient '+v)
    reg.screenshot(pg,'#s045',E/f'{mode}_{view}_nutrition.png')
    select('spatial34','D024-2026');ck(pg.locator('#spatial34').input_value()=='D024-2026','exact spatial record');
    for id in ('mapKind34','mapOther34'):
     for v in pg.locator('#'+id+' option').evaluate_all('(a)=>a.map(o=>o.value)'):
      select(id,v);ck(pg.locator('#'+id).input_value()==v,id+' '+v);layout(id+' '+v)
    select('mapKind34','sowing_plan');select('mapOther34','sowing_actual');ck(pg.locator('#mapKind34').input_value()=='sowing_plan' and pg.locator('#mapOther34').input_value()=='sowing_actual','independent plan/actual');reg.screenshot(pg,'#s049 .controls:has(#spatial34)',E/f'{mode}_{view}_maps.png')
    # Test every cross-chapter research entry, preserves selected field/year.
    reset();links=pg.locator('#report [data-go-lab34]').evaluate_all('(a)=>a.map(x=>x.dataset.goLab34)');ck(len(links)==9,'all nine lab links')
    for link in links:
     pg.locator(f'#report [data-go-lab34="{link}"]').click();pg.wait_for_selector('#s036');a,z=link.split('|');ck(pg.locator('#axis34').input_value()==a and pg.locator('#context34').input_value()==z and pg.locator('[data-mode34="context"]').get_attribute('aria-pressed')=='true','laboratory '+link);go('04')
    # Full passport navigation: one real record → chapter 04 and 02, 06, 07.
    reset();go('04');mark=pg.locator('#s041 [data-season34]:visible').first
    if mark.count():
     sid=mark.get_attribute('data-season34');mark.click();pg.locator('#drawer [data-open-tech34]').click();pg.wait_for_selector('#s041');ck(reg.scope(pg)[0]==1 and pg.locator('#field').input_value()==history[sid]['field_id'],'passport → exact field technology');reset()
    # Source parity in every view at default and at one historical year / crop.
    base=c.new_page();base.set_content(a2.read_text(),wait_until='domcontentloaded',timeout=60000);reg.go(base,'04',view);reset()
    for y,crop in [('2026','all'),('2021','all'),('2026','MZE')]:
     select('year',y);reg.sel(base,'year',y);select('crop',crop);reg.sel(base,'crop',crop)
     aa=reg.signature(pg);zz=reg.signature(base);zz['text']=zz['text'].replace('05 ще не створено.','05 доступний у базовому R4; окреме приймання Власником не зафіксовано.');ck(aa==zz,f'{y}/{crop} complete DOM semantic parity A2',[k for k in aa if aa[k]!=zz[k]] or None)
    base.close();reset();go('05');ck(pg.locator('#report').get_attribute('data-ff-a1') is None,'next chapter remains unmigrated');go('04');ck(pg.locator('#report').get_attribute('data-ff-a1') is not None,'return A3');layout('return')
   except Exception as e:ck(False,'runtime exception',str(e))
   ck(not errs,'no page errors',errs or None);ck(not req,'offline no requests',req or None);c.close();print(mode,view,sum(x['pass'] for x in checks),len(checks),flush=True)
  b.close()
 out={'status':'PASS' if all(x['pass'] for x in checks) else 'FAIL','mode':mode,'chromium':ver,'git_blob':rec['a3_blob'],'sha256':rec['sha256'],'checks':len(checks),'pass':sum(x['pass'] for x in checks),'results':checks,'inventory':inventory};(P/f'QA_A3_{mode}.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n');return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=list(M['modes']));a=p.parse_args();rs=[execute(m) for m in ([a.mode] if a.mode else M['modes'])];raise SystemExit(int(any(x['status']!='PASS' for x in rs)))
