"""Full R4.3 A1 browser gate. Requires all three materialized A1 HTML files.
This gate was NOT RUN in the chat environment (private file transfer blocked).
Run: python test-full-a1.py (Python Playwright, Chromium executable).
"""
from pathlib import Path
from playwright.sync_api import sync_playwright
import json,hashlib,os
p=Path(__file__).parent
files={m:p/('FieldFactor_Report_A1'+('' if m=='partial' else '_'+m)+'.html') for m in ('partial','rich','minimal')}
assert all(f.exists() for f in files.values()),'Exact full A1 HTMLs required'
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
     go(ch);check(pg.locator('#report section.section').count()==7,key+'/'+ch+' seven blocks');check(pg.locator('#report section.section').evaluate_all('(x)=>x.map(n=>n.id)')==['s'+ch+str(i) for i in range(1,8)],key+'/'+ch+' exact IDs');check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),key+'/'+ch+' no overflow');check(pg.locator('#report .grid').first.evaluate('(n)=>getComputedStyle(n).gridTemplateColumns.split(" ").length')=={'desktop':12,'tablet':8,'mobile':4}[view],key+'/'+ch+' grid');pg.evaluate('window.scrollTo(0,0)');pg.screenshot(path=str(p/f'{mode}_{view}_{ch}.png'))
     pg.locator('#year').select_option('2021');check('2021' in pg.locator('#context').inner_text(),key+'/'+ch+' year filter');pg.locator('#year').select_option('2026');pg.locator('#crop').select_option('MZE');check('Кукурудза' in pg.locator('#context').inner_text(),key+'/'+ch+' crop filter');pg.locator('#crop').select_option('all')
     if ch=='01':
      pg.locator('#layer').select_option('slope');check(pg.locator('#layer').input_value()=='slope',key+' layer change');pg.locator('#soilMetric').select_option('K');check(pg.locator('#soilMetric').input_value()=='K',key+' soil filter');mark=pg.locator('#report polygon[data-field]').first;mark.focus();pg.keyboard.press('Enter');check(pg.locator('#drawer').get_attribute('aria-hidden')=='false',key+' field drawer');pg.keyboard.press('Escape');check(pg.locator('#drawer').get_attribute('aria-hidden')=='true',key+' drawer closes')
     else:
      pg.locator('#map2').select_option('rain');check(pg.locator('#map2').input_value()=='rain',key+' exposure layer');pg.locator('#dry').select_option('10');check(pg.locator('#dry').input_value()=='10',key+' exposure threshold');pg.locator('#example').select_option('D024');check(pg.locator('#example').input_value()=='D024',key+' field example');
      with pg.expect_download() as d:pg.locator('[data-export="1"]').first.click()
      check(d.value.suggested_filename.endswith('.csv'),key+' CSV downloaded')
    go('03');check(pg.locator('#report').get_attribute('data-ff-a1') is None,key+' future chapter not marked migrated');go('02');check(pg.locator('#report').get_attribute('data-ff-a1') is not None,key+' return to A1')
   except Exception as e:checks.append({'label':key+' runtime','pass':False,'error':str(e)})
   check(not errs,key+' no page errors');check(not req,key+' offline no requests');c.close()
 b.close()
res={'scope':'Full materialized A1 HTMLs in real Chromium, offline set_content','chromium':ver,'files':{m:hashlib.sha256(f.read_bytes()).hexdigest() for m,f in files.items()},'checks':len(checks),'pass':sum(x['pass'] for x in checks),'results':checks};(p/'full-browser-test.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(res['pass'],res['checks']);raise SystemExit(0 if res['pass']==res['checks'] else 1)
