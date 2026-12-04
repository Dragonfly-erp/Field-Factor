/* Shared A0 presentation adapter. Operates only on rendered DOM. All analytical
   text, original chart titles, values, IDs and event attributes remain intact. */
(function(global){
'use strict';
const chapters=['Головне для власника','Умови виробництва','Особливості сезону','Аналітика врожайності','Аналіз технологій','Причини, обмеження та втрати','Фактор поля','Зональне управління','Пріоритети та можливості','Стратегія бюджету та планування'];
const migrated=new Set(['01','02','03','04','05','06']);
const code=i=>String(i).padStart(2,'0');
const el=(doc,name,cls,text)=>{const n=doc.createElement(name);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n};
const focusables='button:not([disabled]),select:not([disabled]),input:not([disabled]),a[href],summary,[tabindex="0"]';
let installed=false,returnFocus=null,lastPage=null,restoreControl=null,restoreCompare=null,focusPassport=false;
function init(doc){
 if(installed)return;installed=true;
 const shell=doc.querySelector('.shell'),rail=doc.querySelector('.rail');
 if(!shell||!rail)return;
 const skip=el(doc,'a','ff-skip','Перейти до аналітики');skip.href='#report';doc.body.prepend(skip);
 const head=el(doc,'header','ff-head');const brand=el(doc,'div','ff-brand');
 brand.innerHTML='<span class="ff-brandmark" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M4 5h16v14H4zM4 15l5-5 4 3 7-7M10 19v-5m5 5v-8"/></svg></span><span>FieldFactor</span>';
 const meta=el(doc,'div','ff-head-meta');meta.innerHTML='<span class="ff-head-demo">DEMO_ONLY</span><span>Еталонний звіт · <strong>R4.3</strong> · A5</span>';
 const mobile=el(doc,'select','ff-mobile-page');mobile.setAttribute('aria-label','Розділ аналітичного звіту');
 chapters.forEach((t,i)=>{const o=el(doc,'option','',`${code(i)} · ${t}`);o.value=code(i);mobile.append(o)});
 mobile.addEventListener('change',()=>doc.querySelector(`.rail button[data-page="${mobile.value}"]`)?.click());
 head.append(brand,meta,mobile);doc.body.insertBefore(head,shell);
 rail.firstElementChild?.classList.add('ff-hide-legacy-brand');rail.setAttribute('aria-label','Зміст звіту');
 const jump=el(doc,'select','ff-mobile-section');jump.id='ff-mobile-section';jump.setAttribute('aria-label','Підрозділ поточної глави');
 jump.addEventListener('change',()=>{if(!jump.value)return;const target=doc.getElementById(jump.value);target?.scrollIntoView({behavior:global.matchMedia('(prefers-reduced-motion: reduce)').matches?'auto':'smooth'});target?.querySelector('h2')?.focus({preventScroll:true})});
 doc.getElementById('context')?.after(jump);
 const r=doc.getElementById('report');r?.setAttribute('tabindex','-1');
 doc.addEventListener('change',e=>{if(['03','04','05','06'].includes(lastPage)&&e.target.closest?.('#report')&&e.target.id)restoreControl=e.target.id},true);
 doc.addEventListener('change',e=>{if(lastPage==='06'&&e.target.dataset?.compare67)restoreCompare=e.target.dataset.compare67},true);
 doc.addEventListener('click',e=>{if(lastPage==='06'&&e.target.closest?.('[data-search67]'))restoreControl='ffSearch'},true);
 doc.addEventListener('pointerdown',e=>{const target=e.target.closest?.('[data-field],[data-expo],[data-season34],[data-op89],[data-field89],[data-gap05],[data-finding05],[data-action05]');if(target)returnFocus=target},true);
 doc.addEventListener('keydown',e=>{if(lastPage==='06'&&(e.key==='Enter'||e.key===' ')){if(e.target.closest?.('[data-pick67]'))focusPassport=true;if(e.key==='Enter'&&e.target.id==='ffSearch')restoreControl='ffSearch'}},true);
 doc.addEventListener('keydown',e=>{
  if(e.key==='Enter'||e.key===' '){const target=e.target.closest?.(['03','04','05','06'].includes(lastPage)?'[data-field],[data-expo],[data-season34],[data-gap05],[data-finding05],[data-action05]':'[data-field],[data-expo]');if(target&&target.closest('.shell'))returnFocus=target;}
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
  const old=svg.getAttribute('aria-label'),marks=['03','04','05','06'].includes(root.dataset.ffPage)?'[data-field],[data-season34],[data-gap05]':'[data-field]';svg.setAttribute('role',svg.querySelector(marks)?'group':'img');svg.setAttribute('aria-label',title+(old?' · '+old:''));
  for(const mark of svg.querySelectorAll(marks)){mark.setAttribute('role','button');mark.setAttribute('tabindex','0');const tip=mark.querySelector('title')?.textContent;if(tip)mark.setAttribute('aria-label',tip)}
  const vb=(svg.getAttribute('viewBox')??'').split(/\s+/).map(Number);const wide=vb[2]||650;
  const scroll=el(doc,'div','ff-chart-scroll');scroll.setAttribute('role','region');scroll.setAttribute('aria-label',title+' · прокручувана візуалізація');scroll.tabIndex=0;scroll.style.setProperty('--ff-chart-min',`${['03','04','05','06'].includes(root.dataset.ffPage)?(wide<=350?Math.min(wide,320):wide>=800?wide:Math.max(510,Math.round(wide*.9))):wide>=800?700:svg.classList.contains('map')?510:460}px`);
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
/* Research controls use the same tokens and panel/table/graph primitives.
   This layer changes grouping and accessibility, never values or event payloads. */
function enhanceResearch(root,doc){
 const sections=root.querySelectorAll('section[id^="s03"]');
 for(const section of sections){
  for(const panel of section.querySelectorAll('.panel')){
   if(panel.querySelector(':scope > .lab-switch'))panel.classList.add('ff-research-workspace');
   if(panel.querySelector(':scope > .grid')&&!panel.querySelector(':scope > svg.chart'))panel.classList.add('ff-group-panel');
  }
 }
 for(const row of root.querySelectorAll('.lab-switch')){
  row.setAttribute('role','group');row.setAttribute('aria-label','Режим аналізу');
  for(const b of row.querySelectorAll('[data-mode34]'))b.setAttribute('aria-pressed',String(b.classList.contains('primary')));
 }
 for(const row of root.querySelectorAll('.preset34')){
  row.setAttribute('role','group');row.setAttribute('aria-label','Готові аналітичні сюжети');
  const axis=root.querySelector('#axis34')?.value,ctx=root.querySelector('#context34')?.value;
  for(const b of row.querySelectorAll('[data-preset34]'))b.setAttribute('aria-pressed',String(b.dataset.preset34===axis+'|'+ctx));
 }
 const families=[['Результат і генетика',['crop','genotype','fao']],['Сівба',['rate','date','window','spacing','depth']],['Ротація та поле',['previous','rotation','type','texture']],['Ґрунт до сівби',['pH','P','K','Mg','S','OM','CEC']],['Живлення',['Nrate','Prate','Krate']],['Захист та обробіток',['care','threat','tillage','tillpasses','irrigated','harvest']],['Середовище і час',['zone','rain','weather','year','farm']]];
 for(const id of ['axis34','context34']){
  const select=root.querySelector('#'+id);if(!select||select.querySelector('optgroup'))continue;
  const value=select.value,options=new Map([...select.options].map(o=>[o.value,o]));
  for(const [label,keys] of families){const group=el(doc,'optgroup');group.label=label;for(const key of keys){const o=options.get(key);if(o)group.append(o)}if(group.children.length)select.append(group)}
  select.value=value;
 }
 for(const label of root.querySelectorAll('.lab-control')){const input=label.querySelector('select'),name=label.querySelector('span')?.textContent;if(input&&name)input.setAttribute('aria-label',name)}
 for(const mark of root.querySelectorAll('[data-season34]')){
  const tip=mark.querySelector('title')?.textContent;
  if(mark.tagName.toLowerCase()!=='button'){mark.setAttribute('role','button');mark.setAttribute('tabindex','0');}
  if(tip)mark.setAttribute('aria-label',tip);else if(mark.classList.contains('matrix-btn'))mark.setAttribute('aria-label',mark.dataset.season34+' · '+mark.textContent.trim());
 }
 for(const svg of root.querySelectorAll('svg.chart')){
  const w=Number(svg.getAttribute('viewBox')?.split(/\s+/)[2]);if(w>0&&w<=350)svg.closest('.ff-chart-scroll')?.classList.add('ff-compact-chart');
 }
 for(const grid of root.querySelectorAll('#s037 .grid'))for(const card of grid.querySelectorAll(':scope > .panel'))card.dataset.ffSize='AUTO-M';
}
/* A3 — preserve technology tables, timelines and action payloads. */
function enhanceTechnology(root,doc){
 for(const label of root.querySelectorAll('.lab-control')){const input=label.querySelector('select'),name=label.querySelector('span')?.textContent;if(input&&name)input.setAttribute('aria-label',name)}
 for(const mark of root.querySelectorAll('[data-season34]')){
  if(mark.tagName.toLowerCase()!=='button'){mark.setAttribute('role','button');mark.setAttribute('tabindex','0')}
  const tip=mark.querySelector('title')?.textContent;if(tip)mark.setAttribute('aria-label',tip);else if(mark.classList.contains('matrix-btn'))mark.setAttribute('aria-label',mark.dataset.season34+' · '+mark.textContent.trim());
 }
 for(const svg of root.querySelectorAll('svg.chart')){const w=Number(svg.getAttribute('viewBox')?.split(/\s+/)[2]);if(w>0&&w<=350)svg.closest('.ff-chart-scroll')?.classList.add('ff-compact-chart')}
 for(const grid of root.querySelectorAll('.grid')){
  const cards=[...grid.children].filter(c=>c.classList.contains('panel'));
  if(cards.length===2&&!cards.some(c=>c.querySelector('svg.map'))&&cards.some(c=>c.querySelector('table th:nth-child(6)'))){cards.forEach(c=>c.dataset.ffSize='AUTO')}
 }
 for(const grid of root.querySelectorAll('#s049 .grid'))for(const card of grid.querySelectorAll(':scope > .panel'))if(card.querySelector('.ff-compact-chart'))card.dataset.ffSize='AUTO-M';
}
/* A4: presentation of existing ledger and finding registry, no new values. */
function enhanceDiagnosis(root,doc){
 for(const label of root.querySelectorAll('.lab-control')){const input=label.querySelector('select'),name=label.querySelector('span')?.textContent;if(input&&name)input.setAttribute('aria-label',name)}
 for(const svg of root.querySelectorAll('svg.chart')){const w=Number(svg.getAttribute('viewBox')?.split(/\s+/)[2]);if(w>0&&w<=350)svg.closest('.ff-chart-scroll')?.classList.add('ff-compact-chart')}
 for(const grid of root.querySelectorAll('.grid')){const cards=[...grid.children].filter(c=>c.classList.contains('panel'));if(cards.length===2&&!cards.some(c=>c.querySelector('svg.map'))&&cards.some(c=>c.querySelector('table th:nth-child(6)')))cards.forEach(c=>c.dataset.ffSize='AUTO');}
 for(const mark of root.querySelectorAll('svg [data-gap05]')){mark.setAttribute('tabindex','0');mark.setAttribute('role','button');mark.setAttribute('aria-label',mark.querySelector('title')?.textContent??mark.dataset.gap05)}
 for(const btn of root.querySelectorAll('[data-source05]'))btn.setAttribute('aria-pressed',String(btn.dataset.source05===root.querySelector('#source05')?.value));
 for(const panel of root.querySelectorAll('.panel'))if(panel.querySelector(':scope > .balance05'))panel.classList.add('ff-ledger-panel');
}
/* A5 · native controls, map/scatter selection, distinct radar panels. */
function enhanceFieldFactor(root,doc){
 for(const label of root.querySelectorAll('.ff67-filter')){const input=label.querySelector('select,input');if(input){const name=[...label.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim();if(name)input.setAttribute('aria-label',name)}}
 for(const svg of root.querySelectorAll('svg.chart')){const w=Number(svg.getAttribute('viewBox')?.split(/\s+/)[2]);if(w>0&&w<=350)svg.closest('.ff-chart-scroll')?.classList.add('ff-compact-chart');for(const mark of svg.querySelectorAll('[data-pick67]')){mark.setAttribute('role','button');mark.setAttribute('tabindex','0');mark.setAttribute('aria-label',mark.querySelector('title')?.textContent??mark.dataset.pick67);svg.setAttribute('role','group')}}
 for(const mark of root.querySelectorAll('[data-season34]')){if(mark.tagName.toLowerCase()!=='button'){mark.setAttribute('role','button');mark.setAttribute('tabindex','0')}const tip=mark.querySelector('title')?.textContent;if(tip)mark.setAttribute('aria-label',tip)}
 for(const p of root.querySelectorAll('#s067 .panel')){const h=p.querySelector(':scope > h3')?.textContent;if(h==='Стан поля')p.classList.add('ff-radar-state');if(h==='Увага управління')p.classList.add('ff-radar-attention')}
 for(const grid of root.querySelectorAll('#s067 .grid'))for(const p of grid.querySelectorAll(':scope > .panel'))p.dataset.ffSize='AUTO-M';
 for(const grid of root.querySelectorAll('#s061 .grid'))for(const p of grid.querySelectorAll(':scope > .panel'))if(p.querySelector('svg.map'))p.dataset.ffSize='L';else p.dataset.ffSize='AUTO-S';
}
function render(doc,page){
 init(doc);const report=doc.getElementById('report');if(!report)return;
 const ready=migrated.has(page);report.toggleAttribute('data-ff-a1',ready);report.dataset.ffPage=page;
 const m=doc.querySelector('.ff-mobile-page');if(m)m.value=page;
 for(const b of doc.querySelectorAll('.rail button[data-page]'))b.setAttribute('aria-current',b.dataset.page===page?'page':'false');
 const jump=doc.getElementById('ff-mobile-section');if(jump){jump.replaceChildren();const p=el(doc,'option','','Підрозділи цієї глави');p.value='';jump.append(p);for(const sec of report.querySelectorAll('section[id]')){const o=el(doc,'option','',sec.querySelector('h2')?.textContent?.trim()??sec.id);o.value=sec.id;jump.append(o)}jump.style.display='';}
 const stateNote=doc.querySelector('.ff-stage-note')??el(doc,'span','ff-stage-note');stateNote.textContent=ready?(page==='06'?'A5 · фактор поля на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='05'?'A4 · причинно-економічна діагностика на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='04'?'A3 · аналіз технологій на погодженій основі A0; синтетичні DEMO_ONLY дані.':page==='03'?'A2 · аналітика врожайності на погодженій основі A0; синтетичні DEMO_ONLY дані.':'A1 · оформлення 01–02 на погодженій основі A0; синтетичні DEMO_ONLY дані.'):'Базова глава R4 · оформлення ще не фіналізоване в поточному пакеті A5.';doc.getElementById('context')?.append(stateNote);
 if(ready)enhance(report,doc);
 if(page==='03')enhanceResearch(report,doc);if(page==='04')enhanceTechnology(report,doc);if(page==='05')enhanceDiagnosis(report,doc);if(page==='06')enhanceFieldFactor(report,doc);if(['03','04','05','06'].includes(page)){if(restoreControl){doc.getElementById(restoreControl)?.focus({preventScroll:true});restoreControl=null;}}else restoreControl=null;
 if(page==='06'){if(restoreCompare){report.querySelector('[data-compare67="'+restoreCompare+'"]')?.focus({preventScroll:true});restoreCompare=null;}if(focusPassport){report.querySelector('#s067 h2')?.focus({preventScroll:true});focusPassport=false;}}else{restoreCompare=null;focusPassport=false;}
 lastPage=page;
}
function drawer(doc){const d=doc.getElementById('drawer');if(!d)return;d.setAttribute('aria-modal','true');d.setAttribute('aria-hidden','false');d.toggleAttribute('data-ff-a1',migrated.has(lastPage));d.dataset.ffPage=lastPage??'';if(migrated.has(lastPage))enhance(d,doc);if(lastPage==='03')enhanceResearch(d,doc);if(lastPage==='04')enhanceTechnology(d,doc);if(lastPage==='05')enhanceDiagnosis(d,doc);if(lastPage==='06')enhanceFieldFactor(d,doc);}
function close(doc){const d=doc.getElementById('drawer');if(d)d.setAttribute('aria-hidden','true');if(returnFocus?.isConnected&&returnFocus.getClientRects().length){returnFocus.focus({preventScroll:true});}returnFocus=null;}
global.FFReportA0={render,drawer,close};
})(window);
