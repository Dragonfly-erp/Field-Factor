/* Shared A0 presentation adapter. Operates only on rendered DOM. All analytical
   text, original chart titles, values, IDs and event attributes remain intact. */
(function(global){
'use strict';
const chapters=['Головне для власника','Умови виробництва','Особливості сезону','Аналітика врожайності','Аналіз технологій','Причини, обмеження та втрати','Фактор поля','Зональне управління','Пріоритети та можливості','Стратегія бюджету та планування'];
const migrated=new Set(['01','02']);
const code=i=>String(i).padStart(2,'0');
const el=(doc,name,cls,text)=>{const n=doc.createElement(name);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n};
const focusables='button:not([disabled]),select:not([disabled]),input:not([disabled]),a[href],summary,[tabindex="0"]';
let installed=false,returnFocus=null,lastPage=null;
function init(doc){
 if(installed)return;installed=true;
 const shell=doc.querySelector('.shell'),rail=doc.querySelector('.rail');
 if(!shell||!rail)return;
 const skip=el(doc,'a','ff-skip','Перейти до аналітики');skip.href='#report';doc.body.prepend(skip);
 const head=el(doc,'header','ff-head');const brand=el(doc,'div','ff-brand');
 brand.innerHTML='<span class="ff-brandmark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16v14H4zM4 15l5-5 4 3 7-7M10 19v-5m5 5v-8"/></svg></span><span>FieldFactor</span>';
 const meta=el(doc,'div','ff-head-meta');meta.innerHTML='<span class="ff-head-demo">DEMO_ONLY</span><span>Еталонний звіт · <strong>R4.3</strong> · A1</span>';
 const mobile=el(doc,'select','ff-mobile-page');mobile.setAttribute('aria-label','Розділ аналітичного звіту');
 chapters.forEach((t,i)=>{const o=el(doc,'option','',`${code(i)} · ${t}`);o.value=code(i);mobile.append(o)});
 mobile.addEventListener('change',()=>doc.querySelector(`.rail button[data-page="${mobile.value}"]`)?.click());
 head.append(brand,meta,mobile);doc.body.insertBefore(head,shell);
 rail.firstElementChild?.classList.add('ff-hide-legacy-brand');rail.setAttribute('aria-label','Зміст звіту');
 const jump=el(doc,'select','ff-mobile-section');jump.id='ff-mobile-section';jump.setAttribute('aria-label','Підрозділ поточної глави');
 jump.addEventListener('change',()=>{if(!jump.value)return;const target=doc.getElementById(jump.value);target?.scrollIntoView({behavior:global.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});target?.querySelector('h2')?.focus({preventScroll:true})});
 doc.getElementById('context')?.after(jump);
 const r=doc.getElementById('report');r?.setAttribute('tabindex','-1');
 doc.addEventListener('pointerdown',e=>{const target=e.target.closest?.('[data-field],[data-expo],[data-season34],[data-op89],[data-field89],[data-gap05],[data-finding05],[data-action05]');if(target)returnFocus=target},true);
 doc.addEventListener('keydown',e=>{
  if(e.key==='Enter'||e.key===' '){const target=e.target.closest?.('[data-field],[data-expo]');if(target&&target.closest('.shell'))returnFocus=target;}
  const drawer=doc.getElementById('drawer');if(e.key!=='Tab'||!drawer?.classList.contains('open'))return;
  const fs=[...drawer.querySelectorAll(focusables)].filter(x=>x.getClientRects().length>0);if(!fs.length){e.preventDefault();drawer.focus();return}
  if(e.shiftKey&&(doc.activeElement===fs[0]||doc.activeElement===drawer)){e.preventDefault();fs.at(-1).focus()}else if(!e.shiftKey&&(doc.activeElement===fs.at(-1)||!drawer.contains(doc.activeElement))){e.preventDefault();fs[0].focus()}
 });
}
function layout(root){
 for(const grid of root.querySelectorAll('.grid')){
  const cards=[...grid.children].filter(x=>x.classList.contains('panel'));if(!cards.length)continue;
  const map=cards.length===2?cards.findIndex(c=>!!c.querySelector(':scope > svg.map, :scope > .ff-chart-scroll svg.map')):-1;
  const ndvi=cards.length===2&&grid.closest('#s024');
  cards.forEach((c,i)=>{const hasChart=!!c.querySelector('svg.chart'),hasTable=!!c.querySelector('.tablewrap'),hasMap=!!c.querySelector('svg.map');
   let size=cards.length>=3?(hasChart?'S':'AUTO-S'):cards.length===2?(hasChart?'M':'AUTO-M'):'AUTO';
   if(map>=0){size=i===map?'L':'AUTO-S'}else if(ndvi){size=i===0?'AUTO-L':'AUTO-S'}else if(grid.closest('#s012')&&cards.length===2&&i===1&&c.querySelector('table th:nth-child(10)'))size='AUTO-L';
   if(grid.closest('#s012')&&cards.length===2&&cards[1].querySelector('table th:nth-child(10)')&&i===0)size='AUTO-S';
   if(hasMap&&cards.length===1)size='XL';c.dataset.ffSize=size;
  });
 }
 for(const p of root.querySelectorAll('.section>.panel'))if(!p.dataset.ffSize)p.dataset.ffSize=p.querySelector('svg.chart')?'XL':'AUTO';
}
function enhance(root,doc){
 layout(root);
 for(const h of root.querySelectorAll('.sec-head h2'))h.setAttribute('tabindex','-1');
 for(const wrap of root.querySelectorAll('.tablewrap')){
  if(wrap.dataset.ffEnhanced)continue;wrap.dataset.ffEnhanced='1';wrap.tabIndex=0;wrap.setAttribute('role','region');
  const title=wrap.closest('.panel')?.querySelector('h3')?.textContent??wrap.closest('details')?.querySelector('summary')?.textContent??'Детальна таблиця';wrap.setAttribute('aria-label',title+' · прокручувана таблиця');
  const table=wrap.querySelector('table');table?.querySelectorAll('thead th').forEach(th=>th.scope='col');
 }
 for(const svg of root.querySelectorAll('svg.chart')){
  if(svg.dataset.ffEnhanced)continue;svg.dataset.ffEnhanced='1';
  const panel=svg.closest('.panel'),title=panel?.querySelector('h3')?.textContent??'Графік або карта';
  const old=svg.getAttribute('aria-label');svg.setAttribute('role',svg.querySelector('[data-field]')?'group':'img');svg.setAttribute('aria-label',title+(old?' · '+old:''));
  for(const mark of svg.querySelectorAll('[data-field]')){mark.setAttribute('role','button');mark.setAttribute('tabindex','0');const tip=mark.querySelector('title')?.textContent;if(tip)mark.setAttribute('aria-label',tip)}
  const vb=(svg.getAttribute('viewBox')??'').split(/\s+/).map(Number);const wide=vb[2]||650;
  const scroll=el(doc,'div','ff-chart-scroll');scroll.setAttribute('role','region');scroll.setAttribute('aria-label',title+' · прокручувана візуалізація');scroll.tabIndex=0;scroll.style.setProperty('--ff-chart-min',`${wide>=800?700:svg.classList.contains('map')?510:460}px`);
  const hint=el(doc,'p','ff-chart-hint','На вузькому екрані прокрутіть графік або карту горизонтально, щоб прочитати підписи.');
  svg.before(scroll);scroll.append(svg);scroll.after(hint);
  const tips=[...svg.querySelectorAll('title')].map(t=>t.textContent).filter(Boolean);
  if(tips.length>0){const d=el(doc,'details','ff-chart-values');const sm=el(doc,'summary','','Значення та підказки візуалізації · '+tips.length);const body=el(doc,'div');const ul=el(doc,'ul');for(const tip of tips)ul.append(el(doc,'li','',tip));body.append(ul);d.append(sm,body);let at=hint;const next=hint.nextElementSibling;if(next?.classList.contains('legend'))at=next;at.after(d)}
 }
 /* Color conveys frequency only; the original numerical label is always visible. */
 for(const section of root.querySelectorAll('#s012,#s013,#s023'))for(const td of section.querySelectorAll('td')){
  if(td.querySelector('button,.heatcell,.ff-heat')||td.children.length)continue;const t=td.textContent.trim();const match=t.match(/^(\d+(?:[,.]\d+)?)%$/);if(!match)continue;
  const v=Number(match[1].replace(',','.'));if(!Number.isFinite(v)||v<0||v>100)continue;
  const mark=el(doc,'span','ff-heat',t);mark.style.background=`rgba(36,125,103,${.04+.28*v/100})`;td.replaceChildren(mark);
 }
}
function render(doc,page){
 init(doc);const report=doc.getElementById('report');if(!report)return;
 const ready=migrated.has(page);report.toggleAttribute('data-ff-a1',ready);report.dataset.ffPage=page;
 const m=doc.querySelector('.ff-mobile-page');if(m)m.value=page;
 for(const b of doc.querySelectorAll('.rail button[data-page]'))b.setAttribute('aria-current',b.dataset.page===page?'page':'false');
 const jump=doc.getElementById('ff-mobile-section');if(jump){jump.replaceChildren();const p=el(doc,'option','','Підрозділи цієї глави');p.value='';jump.append(p);for(const sec of report.querySelectorAll('section[id]')){const o=el(doc,'option','',sec.querySelector('h2')?.textContent?.trim()??sec.id);o.value=sec.id;jump.append(o)}jump.style.display='';}
 const stateNote=doc.querySelector('.ff-stage-note')??el(doc,'span','ff-stage-note');stateNote.textContent=ready?'A1 · оформлення 01–02 на погодженій основі A0; синтетичні DEMO_ONLY дані.':'Базова глава R4 · оформлення ще не фіналізоване в поточному пакеті A1.';doc.getElementById('context')?.append(stateNote);
 if(ready)enhance(report,doc);
 lastPage=page;
}
function drawer(doc){const d=doc.getElementById('drawer');if(!d)return;d.setAttribute('aria-modal','true');d.setAttribute('aria-hidden','false');d.toggleAttribute('data-ff-a1',migrated.has(lastPage));if(migrated.has(lastPage))enhance(d,doc);}
function close(doc){const d=doc.getElementById('drawer');if(d)d.setAttribute('aria-hidden','true');if(returnFocus?.isConnected&&returnFocus.getClientRects().length){returnFocus.focus({preventScroll:true});}returnFocus=null;}
global.FFReportA0={render,drawer,close};
})(window);
