from pathlib import Path
from playwright.sync_api import sync_playwright
import json,hashlib
p=Path(__file__).parent
content=(p/'A1_browser_layout_fixture.html').read_text();checks=[]
def check(test, label, **kwargs): checks.append(dict(label=label,pass_=bool(test),**kwargs))
with sync_playwright() as w:
 b=w.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 ver=b.version
 for name,vp in [('desktop',{'width':1440,'height':1000}),('tablet',{'width':820,'height':1100}),('mobile',{'width':390,'height':844})]:
  c=b.new_context(viewport=vp,offline=True);pg=c.new_page();errs=[];requests=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:requests.append(r.url));pg.set_content(content);pg.wait_for_timeout(200)
  for ch in ['01','02']:
   if name=='mobile':pg.locator('.ff-mobile-page').select_option(ch)
   else:pg.locator(f'.rail [data-page="{ch}"]').click()
   pg.evaluate('window.scrollTo(0,0)');pg.wait_for_timeout(100)
   check(pg.locator('#report').get_attribute('data-ff-page')==ch,f'{name}/{ch} chapter switch')
   check(pg.locator('#report').get_attribute('data-ff-a1') is not None,f'{name}/{ch} adapter enabled')
   check(pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),f'{name}/{ch} no body overflow')
   check(pg.locator('#report .grid').first.evaluate('(n)=>getComputedStyle(n).gridTemplateColumns.split(" ").length')=={'desktop':12,'tablet':8,'mobile':4}[name],f'{name}/{ch} grid columns')
   check(pg.locator('.ff-chart-values').first.count()==1,f'{name}/{ch} source chart values available')
   pg.locator('.ff-chart-values summary').first.click();check(pg.locator('.ff-chart-values').first.evaluate('(n)=>n.open'),f'{name}/{ch} real disclosure opens');pg.locator('.ff-chart-values summary').first.click()
   check(pg.locator('#report svg.chart').first.get_attribute('aria-label') is not None,f'{name}/{ch} chart label')
   if name in ['desktop','mobile']:
    pg.evaluate('window.scrollTo(0,0)');pg.wait_for_timeout(250);pg.screenshot(path=str(p/f'fixture_{name}_{ch}.png'))
   if ch=='01':
    mark=pg.locator('polygon[data-field]').first;mark.scroll_into_view_if_needed();mark.focus();pg.keyboard.press('Enter');check(pg.locator('#drawer').get_attribute('aria-hidden')=='false',f'{name} keyboard opens drawer');check(pg.locator('#drawer').get_attribute('aria-modal')=='true',f'{name} modal label');pg.keyboard.press('Tab');check(pg.evaluate('document.getElementById("drawer").contains(document.activeElement)'),f'{name} modal focus');pg.keyboard.press('Escape');check(pg.locator('#drawer').get_attribute('aria-hidden')=='true',f'{name} Escape closes drawer');check(mark.evaluate('(n)=>document.activeElement===n'),f'{name} focus restored')
    if name=='mobile':pg.locator('#ff-mobile-section').select_option('s011');check(pg.locator('#s011 h2').evaluate('(n)=>document.activeElement===n'),f'{name} section jump focus')
  check(not errs,f'{name} no JS errors',errors=errs);check(not requests,f'{name} no external requests',requests=requests);c.close()
 b.close()
res={'scope':'Real Chromium on exact source-generated single-chart excerpts and test-only map/table/drawer, minimal baseline structural CSS. NOT full integrated R4 runtime. No new agronomic data.','chromium':ver,'checks':len(checks),'pass':sum(c['pass_'] for c in checks),'fixture_sha256':hashlib.sha256(content.encode()).hexdigest(),'results':checks}
(p/'fixture-browser-test.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print(json.dumps({k:v for k,v in res.items() if k!='results'},ensure_ascii=False));print('FAILS:',[x for x in checks if not x['pass_']])
