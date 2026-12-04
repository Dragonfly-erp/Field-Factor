#!/usr/bin/env python3
"""Exact A7/A8 bytes in Chromium; independent payload and regression checks."""
import argparse,base64,hashlib,json,re,sys,traceback
from pathlib import Path
from playwright.sync_api import sync_playwright
p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--only',default='all');p.add_argument('--chromium',default='/usr/bin/chromium');a=p.parse_args();O=a.out;Q=O/'qa';Q.mkdir(exist_ok=True)
R=[];shots=[]
def check(tag,name,ok,detail=''):
 R.append(dict(tag=tag,test=name,passed=bool(ok),detail=str(detail)[:450]));
 if not ok:print('FAIL',tag,name,str(detail)[:240],flush=True)
def sha(x):return hashlib.sha256(x).hexdigest()
def payload(s):return re.search(r'<script id="payload"[^>]*>(.*?)</script>',s,re.S)[1]
def decode(s):
 b=base64.b64decode(payload(s));o=bytearray();i=0
 while i<len(b):
  t=b[i];i+=1;l=t>>4;m=t&15
  if l==15:
   while True:
    v=b[i];i+=1;l+=v
    if v!=255:break
  o+=b[i:i+l];i+=l
  if i==len(b):break
  off=b[i]+256*b[i+1];i+=2
  if m==15:
   while True:
    v=b[i];i+=1;m+=v
    if v!=255:break
  for _ in range(m+4):o.append(o[-off])
 return json.loads(o)
def norm(x):return re.sub(r'\s+',' ',x).strip()
def text(pg,q):return norm(pg.locator(q).inner_text())
def num(pg,v,d=0):return norm(pg.evaluate('([v,d])=>v==null?"—":(v===0?0:v).toLocaleString("uk-UA",{minimumFractionDigits:d,maximumFractionDigits:d})',[v,d]))
def click(pg,q):pg.evaluate('(q)=>document.querySelector(q).click()',q)
def go(pg,p):click(pg,f'.rail [data-page="{p}"]')
def select(pg,q,v):pg.evaluate('([q,v])=>{const x=document.querySelector(q);x.value=v;x.dispatchEvent(new Event("change",{bubbles:true}))}',[q,v])
def reset(pg):click(pg,'[data-reset]')
def snap(pg):return pg.evaluate('''()=>{const r=document.querySelector('#report');return {text:r.innerText.replace(/\\s+/g,' ').trim(),ids:[...r.querySelectorAll('section[id]')].map(x=>x.id),controls:[...r.querySelectorAll('select,input')].map(x=>[x.id,x.value,[...(x.options||[])].map(o=>[o.value,o.textContent])]),svg:[...r.querySelectorAll('svg')].map(s=>s.outerHTML)}}''')
def shot(pg,tag,label):
 f=Q/(tag+'_'+label+'.jpg');pg.screenshot(path=str(f),type='jpeg',quality=83,animations='disabled');shots.append(dict(file=f.name,sha256=sha(f.read_bytes()),bytes=f.stat().st_size))
def metrics(pg,d,tag,rs,year):
 ids={h['id'] for h in rs};ob=[x for x in d['ledger'] if x['season_id'] in ids and x['source']=='DEMO_observed'];mo=[x for x in d['ledger'] if x['season_id'] in ids and x['source']=='DEMO_modeled'];aa=[x for x in d['actions'] if x['finding_id'] in {f['id'] for f in d['findings'] if f['season_id'] in ids}];n=sum((h.get('harvest') or {}).get('yield_t_ha') is not None for h in rs)
 expected=[num(pg,sum(h['area_ha'] for h in rs))+' га',str(n)+'/'+str(len(rs)),num(pg,sum(x['gap_uah'] for x in ob)/1e6,2)+' млн грн' if ob and all(x['gap_uah'] is not None for x in ob) else '—',num(pg,len({x['field_id'] for x in aa if x['priority']=='high_attention'})) if year==2026 else '—'];actual=pg.locator('.ff00-metric strong').all_inner_texts()
 for j,e in enumerate(expected):check(tag,'source header '+str(j+1),norm(actual[j])==e,[actual[j],e])
 for k,ls in [('Записаний',ob),('Модельний',mo)]:
  t=norm(pg.locator('#s004 .panel').filter(has_text=k+' урожай ·').first.inner_text());
  if ls and all(x['gap_uah'] is not None for x in ls):
   for z in ['gap_uah','attributed_uah','unattributed_uah']:check(tag,k+' '+z,num(pg,sum(x[z] for x in ls)/1e6,2)+' млн грн' in t,t[:150])
  else:check(tag,k+' unknown','Немає придатної бази розкладу' in t)
  if ls:check(tag,k+' tonnes',num(pg,sum(x['gap_t'] for x in ls),3)+' т' in t)
 cards=pg.locator('.ff00-crop');check(tag,'crop coverage',cards.count()==len({h['crop'] for h in rs if h.get('crop')}))
 for card in cards.all():
  c=card.locator('[data-crop00]').get_attribute('data-crop00');hs=[h for h in rs if h['crop']==c and (h.get('harvest') or {}).get('yield_t_ha') is not None];ar=sum(h['area_ha'] for h in hs);val=sum(h['area_ha']*h['harvest']['yield_t_ha'] for h in hs);t=norm(card.inner_text());check(tag,'crop weighted yield '+c,num(pg,val/ar if ar else None,2)+' т/га' in t);check(tag,'crop gross '+c,'Вал із запису '+num(pg,val if hs else None,1)+' т' in t)
 z=d.get('casebook',{}).get('zonal');check(tag,'case in scope',bool(pg.locator('#s007 [data-jump67]').count())==bool(z and z['season_id'] in ids));check(tag,'six planes',pg.locator('.ff00-directions article').count()==6);check(tag,'scenario availability',bool(pg.locator('#s004 table').filter(has_text='Пакет усього господарства').count())==bool(year==2026 and d['scenarios']))
def run(b,mode,device,d,old,new,vp):
 tag=mode+'_'+device;pg=b.new_page(viewport=vp,device_scale_factor=1);base=b.new_page(viewport=vp,device_scale_factor=1);errs=[];net=[];pg.on('pageerror',lambda e:errs.append(str(e)));pg.on('request',lambda r:net.append(r.url) if r.url.startswith(('http:','https:')) else None);pg.set_content(new);base.set_content(old)
 try:
  check(tag,'default 00',pg.locator('#report').get_attribute('data-ff-page')=='00');check(tag,'8 IDs',snap(pg)['ids']==['s00'+str(i) for i in range(1,9)]);check(tag,'theme',pg.locator('#report').get_attribute('data-ff-a1') is not None);check(tag,'scope mode',pg.locator('[data-a8-mode=farm]').get_attribute('aria-pressed')=='true');check(tag,'selector hidden',not pg.locator('#ff00mode').is_visible());check(tag,'2–5 theses',2<=pg.locator('.ff00-lead').count()<=5)
  metrics(pg,d,tag+' fixed',[h for h in d['history'] if h['harvest_year']==2026],2026);shot(pg,tag,'top')
  for i in range(1,9):
   click(pg,f'[data-a8-section=s00{i}]');check(tag,'section jump '+str(i),pg.evaluate('document.activeElement.closest("section")?.id')=='s00'+str(i))
   if device=='desktop' and i in [2,4,5,6,7,8]:shot(pg,tag,'section'+str(i))
  fixed=snap(pg)['text'];select(pg,'#year','2025');select(pg,'#crop','MZE');check(tag,'fixed scope invariant',snap(pg)['text']==fixed);pg.locator('[data-a8-mode=slice]').click();check(tag,'native scope focus',pg.evaluate('document.activeElement.dataset.a8Mode')=='slice');metrics(pg,d,tag+' slice',[h for h in d['history'] if h['harvest_year']==2025 and h.get('crop')=='MZE'],2025)
  click(pg,'#s004 [data-source00=DEMO_modeled]');check(tag,'slice model drilldown',pg.locator('#source05').input_value()=='DEMO_modeled' and pg.locator('#year').input_value()=='2025' and pg.locator('#crop').input_value()=='MZE');go(pg,'00');check(tag,'return retains slice',pg.locator('[data-a8-mode=slice]').get_attribute('aria-pressed')=='true');reset(pg)
  links=pg.locator('#report [data-go00]').evaluate_all('(a)=>a.map(x=>({...x.dataset}))');unique={json.dumps(x,sort_keys=True):x for x in links}.values()
  for z in unique:
   go(pg,'00');reset(pg);q=f'[data-go00="{z["go00"]}"]'+''.join(f'[data-{k}="{z[k]}"]' for k in ['anchor00','plane00','source00','crop00'] if k in z);click(pg,q);check(tag,'link '+q,pg.locator('#report').get_attribute('data-ff-page')==z['go00'] and pg.evaluate('document.activeElement.closest("section")?.id')=='s'+z['anchor00']);
   for k,ctl in [('plane00','#ff89plane'),('source00','#source05'),('crop00','#crop')]:
    if k in z:check(tag,'link context '+k+'='+z[k],pg.locator(ctl).input_value()==z[k])
  go(pg,'00');reset(pg);nc=sum(bool(f.get('polygon_m')) for f in d['fields'])
  for lay in ['severity','gap','model','action','knowledge']:
   select(pg,'#ff00layer',lay);check(tag,'map '+lay,pg.locator('#ff00layer').input_value()==lay and pg.locator('#s005 svg [data-field00]').count()==nc)
   if not d['ledger'] and lay in ['gap','model']:check(tag,'no invented monetary scale '+lay,'Немає грошових оцінок' in text(pg,'#s005'))
  for rank in ['area','count','attention']:
   select(pg,'#ff00rank',rank);check(tag,'direction sort '+rank,pg.locator('#ff00rank').input_value()==rank and pg.locator('.ff00-directions article').count()==6)
  no=next((f for f in d['fields'] if not f.get('polygon_m')),None)
  if no:
   click(pg,'[data-a8-mode=slice]');select(pg,'#field',no['id']);check(tag,'no contour table fallback',pg.locator('#s005 svg.map').count()==0 and 'немає контурів' in text(pg,'#s005') and pg.locator(f'#s005 [data-field00="{no["id"]}"]').count()>0);check(tag,'no unrelated D036',not pg.locator('#s007 [data-jump67]').count() or no['id']=='D036');reset(pg)
  mark=pg.locator('#s005 svg [data-field00]').first
  if mark.count():
   mark.focus();fid=mark.get_attribute('data-field00');pg.keyboard.press('Enter');check(tag,'native map opens field',pg.locator('#drawer.open').count()==1 and fid in text(pg,'#drawer h2'));pg.keyboard.press('Tab');check(tag,'native Tab to close',pg.evaluate('document.activeElement.hasAttribute("data-close")'));pg.keyboard.press('Shift+Tab');check(tag,'native reverse trap',pg.evaluate('document.querySelector("#drawer").contains(document.activeElement)&&!document.activeElement.hasAttribute("data-close")'));pg.keyboard.press('Tab');check(tag,'native forward wrap',pg.evaluate('document.activeElement.hasAttribute("data-close")'));pg.keyboard.press('Escape');check(tag,'Escape returns origin',pg.locator('#drawer.open').count()==0 and pg.evaluate('document.activeElement.dataset.field00')==fid)
  ids=set('s00'+str(i) for i in range(1,9));counts={'01':7,'02':7,'03':8,'04':10,'05':9,'06':8,'07':8,'08':7,'09':8}
  for scope in ['farm2026','maize2025']:
   for ch,n in counts.items():
    for x in [pg,base]:
     go(x,ch);reset(x)
     if scope=='maize2025':select(x,'#year','2025');select(x,'#crop','MZE')
    m=snap(pg);o=snap(base);ids.update(m['ids']);check(tag,'regression '+scope+' '+ch+' IDs',m['ids']==o['ids'] and len(m['ids'])==n)
    for k in ['text','controls','svg']:check(tag,'regression '+scope+' '+ch+' '+k,m[k]==o[k])
    if ch=='03':check(tag,'33 axes '+scope,pg.locator('#axis34 option').count()==33 and pg.locator('#context34 option').count()==34)
  check(tag,'80 IDs total',len(ids)==80,len(ids));go(pg,'00');reset(pg);check(tag,'document width',pg.evaluate('document.documentElement.scrollWidth<=innerWidth+1'));check(tag,'JS errors',not errs,errs);check(tag,'external network',not net,net)
 except Exception:check(tag,'configuration completed',False,traceback.format_exc())
 finally:pg.close();base.close();print('DONE',tag,sum(x['passed'] for x in R if x['tag'].startswith(tag)),sum(x['tag'].startswith(tag) for x in R),flush=True)
manifest=json.loads((O/'SOURCE_MANIFEST_A8.json').read_text());sizes={'desktop':{'width':1440,'height':1000},'tablet':{'width':900,'height':1024},'mobile':{'width':390,'height':844}}
with sync_playwright() as w:
 b=w.chromium.launch(executable_path=a.chromium,args=['--no-sandbox','--disable-dev-shm-usage']);version=b.version
 for mode in ['partial','rich','minimal']:
  tail='' if mode=='partial' else '_'+mode;old=(a.base/('FieldFactor_Report_A7'+tail+'.html')).read_text();new=(O/('FieldFactor_Report_A8'+tail+'.html')).read_text();d=decode(old);tag=mode+'_static';m=manifest['modes'][mode]
  check(tag,'input SHA',sha(old.encode())==m['source_sha256']);check(tag,'output SHA',sha(new.encode())==m['sha256']);check(tag,'payload compressed',payload(old)==payload(new));check(tag,'payload decoded',d==decode(new));check(tag,'core before 00 unchanged',old[old.index('function unlz4('):old.index('function init00(c){')]==new[new.index('function unlz4('):new.index('function init00(c){')]);check(tag,'core after 00 unchanged except default',old[old.index('const extension00=init00'):].replace('win.location.hash.slice(1):"08";render();','win.location.hash.slice(1):"00";render();')==new[new.index('const extension00=init00'):]);
  for device,vp in sizes.items():
   if a.only in ['all',mode,mode+'_'+device]:run(b,mode,device,d,old,new,vp)
 b.close()
res=dict(stage='A8',status='PASS_WITH_SCOPE' if all(x['passed'] for x in R) else 'FAIL',chromium=version,method='Exact HTML via set_content; file:// and HTTP navigation blocked by admin. DOM events + native scope and keyboard; independent payload.',passed=sum(x['passed'] for x in R),total=len(R),records=R,screenshots=shots);(Q/'QA_A8.json').write_text(json.dumps(res,ensure_ascii=False,indent=2));print('TOTAL',res['passed'],res['total']);sys.exit(0 if res['status']=='PASS_WITH_SCOPE' else 1)
