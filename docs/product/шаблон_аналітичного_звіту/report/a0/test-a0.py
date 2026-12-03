from playwright.sync_api import sync_playwright
from pathlib import Path
import json, hashlib, subprocess
root=Path(__file__).parent
url=(root/'FieldFactor_A0.html').as_uri()
results=[]
def check(label,condition):
 if not condition: raise AssertionError(label)
 results.append({'test':label,'result':'PASS'})
with sync_playwright() as p:
 browser=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--disable-dev-shm-usage'])
 for viewport in [(1440,1000),(390,844),(820,1100)]:
  tag={1440:'desktop',390:'mobile',820:'tablet'}[viewport[0]]
  context=browser.new_context(viewport={'width':viewport[0],'height':viewport[1]},accept_downloads=True,offline=True,device_scale_factor=1)
  page=context.new_page();errors=[];requests=[]
  page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url))
  page.set_content((root/'FieldFactor_A0.html').read_text(),wait_until='load');page.wait_for_selector('#gallery .card')
  for mode,n,findings in [('partial','90/100','119'),('rich','100/100','170'),('minimal','0/100','6')]:
   page.select_option('#mode',mode);page.wait_for_timeout(100)
   kpis=page.locator('.xs .kpi').all_text_contents()
   check(f'{tag}/{mode}: KPI coverage, findings',kpis[1]==n and kpis[2]==findings)
   check(f'{tag}/{mode}: 10 gallery sections',page.locator('.section-title').count()==10)
   check(f'{tag}/{mode}: no body horizontal overflow',page.evaluate('document.documentElement.scrollWidth<=window.innerWidth+1'))
   check(f'{tag}/{mode}: unknown states',(page.locator('.empty').count()>=6 if mode=='minimal' else page.locator('.empty').count()==0))
   check(f'{tag}/{mode}: grid columns',page.locator('#gallery').evaluate('(e)=>getComputedStyle(e).gridTemplateColumns.split(" ").length')=={1440:12,390:4,820:8}[viewport[0]])
  page.select_option('#mode','partial');page.select_option('#crop','MZE');check(f'{tag}: crop filter',page.locator('#scope').inner_text().find('5/24')>=0)
  page.fill('#search','D024');check(f'{tag}: empty combined filter','0/24' in page.locator('#scope').inner_text())
  page.click('#reset');check(f'{tag}: reset filters','24/24' in page.locator('#scope').inner_text())
  page.locator('[data-action="field"][data-value="005"]').click();page.locator('[data-action="passport"][data-value="005"]').first.click();check(f'{tag}: passport / missing yield',page.locator('#drawer').evaluate('(e)=>e.open') and 'D005' in page.locator('#drawer-title').inner_text() and '—' in page.locator('#drawer-body').inner_text());page.keyboard.press('Escape');check(f'{tag}: Escape closes dialog',not page.locator('#drawer').evaluate('(e)=>e.open'))
  page.locator('[data-action="field"][data-value="024"]').click();page.locator('[data-action="cell"][data-value="7"]').first.click();check(f'{tag}: linked spatial cells',page.locator('[data-action="cell"][data-value="7"][aria-pressed="true"]').count()==3)
  page.select_option('#layer','fertilizer_actual');check(f'{tag}: layer selector','DAP' in page.locator('#snapshot').text_content() and page.locator('#layer').input_value()=='fertilizer_actual')
  page.locator('[data-action="sort"][data-value="6"]').click();check(f'{tag}: sorting',page.locator('.table-scroll tbody tr').first.inner_text().startswith('D012'))
  with page.expect_download() as dl:page.locator('[data-action="csv"]').click()
  csv=Path(dl.value.path()).read_text(encoding='utf-8-sig');check(f'{tag}: CSV 24 rows and missing value',len(csv.splitlines())==25 and 'D005;40;W2;1.4;WHT;;' in csv)
  check(f'{tag}: zero runtime errors',not errors);check(f'{tag}: offline/no remote requests',all(x.startswith('file:') for x in requests))
  if tag in ('desktop','mobile'):
   page.select_option('#mode','partial');page.evaluate('window.scrollTo({top:0,behavior:"instant"})');page.wait_for_timeout(500);page.screenshot(path=str(root/f'{tag}.png'))
   page.locator('#s07').evaluate('(e)=>e.scrollIntoView({behavior:"instant",block:"start"})');page.wait_for_timeout(300);page.screenshot(path=str(root/f'{tag}-spatial.png'))
   page.select_option('#mode','minimal');page.evaluate('window.scrollTo({top:0,behavior:"instant"})');page.wait_for_timeout(500);page.screenshot(path=str(root/f'{tag}-minimal.png'))
  context.close()
 version=browser.version;browser.close()
report={'browser':'Chromium '+version,'html_sha256':hashlib.sha256((root/'FieldFactor_A0.html').read_bytes()).hexdigest(),'results':results,'scope':'A0 standalone gallery only; not full R4 browser audit.'}
(root/'browser-test.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n');print(len(results),'PASS',version)
