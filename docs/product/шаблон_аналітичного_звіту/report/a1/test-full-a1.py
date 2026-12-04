"""Full R4.3 A1 browser gate. Requires all three materialized A1 HTML files.
Run against the exact Git blobs listed below. Do not substitute fixture files.
Run: python test-full-a1.py (Python Playwright, Pillow, Chromium executable).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
import math
import csv,json,hashlib,os,re
p=Path(__file__).parent
files={m:p/('FieldFactor_Report_A1'+('' if m=='partial' else '_'+m)+'.html') for m in ('partial','rich','minimal')}
# Exact artifact identity before any browser checks. After a confirmed adapter
# fix and deterministic rebuild, update these hashes together with the evidence.
expected={
 'partial':'b937bff890ef7ffaf6d38fb2a6eabe2036f89d3a',
 'rich':'c03dc4952b2aca900085af4b53cb02582bde091e',
 'minimal':'ea55e22eda23ba15add54004ed4af9c9bb2959c7',
}
def git_blob(f):
 data=f.read_bytes()
 return hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
identity={m:git_blob(f) if f.is_file() else None for m,f in files.items()}
if identity!=expected:
 receipt={'status':'BLOCKED','scope':'Full A1 browser gate preflight','expected_blob':expected,'actual_blob':identity,'checks':0,'pass':0,'reason':'Missing or non-identical full HTML files; no browser test executed'}
 (p/'full-browser-test.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
 print(receipt['reason'])
 raise SystemExit(2)
evidence=p/'full-browser-evidence'
evidence.mkdir(exist_ok=True)
expected_yield={'partial':90,'rich':100,'minimal':0}
def scope_count(pg):
 m=re.search(r'(\d+) полів / ([\d\s,.]+) га',pg.locator('#context').inner_text())
 return (int(m.group(1)),float(m.group(2).replace(' ','').replace('\xa0','').replace('\u202f','').replace(',','.'))) if m else (-1,-1)
def capture_csv(pg,filename):
 with pg.expect_download() as d:
  pg.locator('#report [data-export="1"]').first.click()
 path=evidence/filename
 d.value.save_as(str(path))
 with path.open(encoding='utf-8-sig',newline='') as f:
  rows=list(csv.DictReader(f,delimiter=';'))
 return rows
checks=[]
def check(ok,label):
 checks.append({'label':label,'pass':bool(ok)})
 if not ok:print('FAIL',label)
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=os.environ.get('CHROMIUM','/usr/bin/chromium'),headless=True,args=['--no-sandbox']);ver=b.version
 for mode,f in files.items():
  for view,vp in [('desktop',{'width':1440,'height':1000}),('tablet',{'width':820,'height':1100}),('mobile',{'width':390,'height':844})]:
   key=f'{mode}/{view}';c=b.new_context(viewport=vp,offline=True,accept_downloads=True);pg=c.new_page();errs=[];req=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:req.append(r.url))
   try:
    pg.set_content(f.read_text(),wait_until='domcontentloaded',timeout=60000);pg.wait_for_selector('#report[data-ff-a1] .section',timeout=60000)
    def go(ch):
     if view=='mobile':pg.locator('.ff-mobile-page').select_option(ch)
     else:pg.locator(f'.rail button[data-page="{ch}"]').click()
     pg.wait_for_selector(f'#report[data-ff-page="{ch}"]')
    for ch in ['01','02']:
     go(ch);check(pg.locator('#report section.section').count()==7,key+'/'+ch+' seven blocks');check(pg.locator('#report section.section').evaluate_all('(x)=>x.map(n=>n.id)')==['s'+ch+str(i) for i in range(1,8)],key+'/'+ch+' exact IDs');check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),key+'/'+ch+' no overflow');check(pg.locator('#report .grid').first.evaluate('(n)=>getComputedStyle(n).gridTemplateColumns.split(" ").length')=={'desktop':12,'tablet':8,'mobile':4}[view],key+'/'+ch+' grid');pg.evaluate("window.scrollTo({top:0,left:0,behavior:'instant'})");pg.wait_for_function('window.scrollY===0');pg.screenshot(path=str(evidence/f'{mode}_{view}_{ch}_first.png'),animations='disabled')
     full=evidence/f'{mode}_{view}_{ch}_full.png'
     pg.screenshot(path=str(full),full_page=True,animations='disabled',timeout=60000)
     chapter_image=Image.open(full)
     check(scope_count(pg)==(100,5000),key+'/'+ch+' all fields / ha')
     for section in pg.locator('#report section.section').all():
      sid=section.get_attribute('id')
      check(section.is_visible() and bool(section.inner_text().strip()),key+'/'+sid+' visible content')
      check(section.evaluate('(e)=>e.scrollWidth<=e.clientWidth+2'),key+'/'+sid+' section overflow')
      rect=section.evaluate('(e)=>{const r=e.getBoundingClientRect();return [r.left+scrollX,r.top+scrollY,r.right+scrollX,r.bottom+scrollY]}')
      chapter_image.crop((math.floor(rect[0]),math.floor(rect[1]),math.ceil(rect[2]),math.ceil(rect[3]))).save(evidence/f'{mode}_{view}_{sid}.png')
     chapter_image.close()
     pg.locator('#year').select_option('2021');check('2021' in pg.locator('#context').inner_text(),key+'/'+ch+' year filter');pg.locator('#year').select_option('2026');pg.locator('#crop').select_option('MZE');check('Кукурудза' in pg.locator('#context').inner_text(),key+'/'+ch+' crop filter');check(0<scope_count(pg)[0]<100,key+'/'+ch+' crop changes cohort')
     pg.locator('#crop').select_option('all')
     farm=pg.locator('#farm option').nth(1).get_attribute('value')
     pg.locator('#farm').select_option(farm)
     check(0<scope_count(pg)[0]<100,key+'/'+ch+' farm changes cohort')
     field=pg.locator('#field option').nth(1).get_attribute('value')
     pg.locator('#field').select_option(field)
     check(scope_count(pg)[0]==1 and scope_count(pg)[1]>0,key+'/'+ch+' field changes cohort')
     pg.locator('[data-reset="1"]').click()
     check(scope_count(pg)==(100,5000),key+'/'+ch+' reset restores full cohort')
     if ch=='01':
      pg.locator('#layer').select_option('slope');check(pg.locator('#layer').input_value()=='slope',key+' layer change');pg.locator('#soilMetric').select_option('K');check(pg.locator('#soilMetric').input_value()=='K',key+' soil filter');mark=pg.locator('#report polygon[data-field]').first;mark.focus();pg.keyboard.press('Enter');check(pg.locator('#drawer').get_attribute('aria-hidden')=='false',key+' field drawer')
      check(mark.get_attribute('data-field') in pg.locator('#drawer h2').inner_text(),key+' drawer exact field')
      pg.keyboard.press('Tab');check(pg.evaluate("document.querySelector('#drawer').contains(document.activeElement)"),key+' drawer keyboard focus')
      pg.keyboard.press('Escape');check(pg.locator('#drawer').get_attribute('aria-hidden')=='true',key+' drawer closes')
      check(mark.evaluate('(e)=>document.activeElement===e'),key+' focus returns to map trigger')
     else:
      pg.locator('#map2').select_option('rain');check(pg.locator('#map2').input_value()=='rain',key+' exposure layer');pg.locator('#dry').select_option('10');check(pg.locator('#dry').input_value()=='10',key+' exposure threshold');pg.locator('#example').select_option('D024');check(pg.locator('#example').input_value()=='D024',key+' field example');
      csvrows=capture_csv(pg,f'{mode}_{view}_all.csv')
      check(len(csvrows)==100 and len({r['field_id'] for r in csvrows})==100,key+' CSV all unique fields')
      check(sum(float(r['area_ha']) for r in csvrows)==5000,key+' CSV exact area')
      check(sum(r['yield_t_ha']!='' for r in csvrows)==expected_yield[mode],key+' CSV yield coverage')
      check(all(r['harvest_year']=='2026' and r['status']=='DEMO_ONLY' for r in csvrows),key+' CSV year and provenance')
      pg.locator('#field').select_option('D024')
      one=capture_csv(pg,f'{mode}_{view}_D024.csv')
      check(len(one)==1 and one[0]==next(r for r in csvrows if r['field_id']=='D024'),key+' CSV exact filtered field')
      go('03');go('02')
      check(pg.locator('#field').input_value()=='D024' and scope_count(pg)[0]==1,key+' navigation preserves field context')
      pg.locator('[data-reset="1"]').click()
      expo=pg.locator('#report [data-expo]').first
      if expo.count():
       expo.click()
       check(pg.locator('#drawer').get_attribute('aria-hidden')=='false' and bool(pg.locator('#drawer').inner_text().strip()),key+' exposure detail')
       pg.keyboard.press('Escape')
    go('03');check(pg.locator('#report').get_attribute('data-ff-a1') is None,key+' future chapter not marked migrated');go('02');check(pg.locator('#report').get_attribute('data-ff-a1') is not None,key+' return to A1')
   except Exception as e:checks.append({'label':key+' runtime','pass':False,'error':str(e)})
   check(not errs,key+' no page errors');check(not req,key+' offline no requests');c.close()
 b.close()
res={'status':'PASS' if all(x['pass'] for x in checks) else 'FAIL','git_blob':identity,'scope':'Full materialized A1 HTMLs in real Chromium, offline set_content','chromium':ver,'files':{m:hashlib.sha256(f.read_bytes()).hexdigest() for m,f in files.items()},'checks':len(checks),'pass':sum(x['pass'] for x in checks),'results':checks};(p/'full-browser-test.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['pass'],res['checks']);raise SystemExit(0 if res['pass']==res['checks'] else 1)
