/* A7 presentation: existing results and controls; no analytical model. */
(function () {
'use strict';
const base = window.FFReportA0;
const original = {render: base.render, drawer: base.drawer, close: base.close};
const searches = new Map();
let restore = null, drawerOrigin = null, lastPage = null, observer = null;
const labels = {
 '08': ['Карта уроків','Поля','Шість площин','Стратегії','Картка можливості','Довивчення','Позитивний досвід'],
 '09': ['Поточні витрати','Розміщення культур','Потреби у вкладеннях','Порівняння стратегій','Адресний бюджет','Обмежені ресурси','Результат і ризик','Наступний сезон']
};
const context = {
 '08': [['Проблема','Серйозність, поширеність і докази — підстави для уваги.','s081'],['Дія','Потреба, керованість, витрати та умови конкретного втручання.','s085'],['Знання','Що уточнити до дорогого рішення та яку практику зберегти.','s086']],
 '09': [['Історія','Відомі прямі витрати та їхнє покриття по культурах і полях.','s091'],['Альтернативи','Задані пакети та їхні відмінності за ресурсами й адресами.','s094'],['Ризик','Чутливість наявних оцінок та умови наступного рішення.','s097']]
};
const el = (d,tag,cls,text) => {const n=d.createElement(tag);if(cls)n.className=cls;if(text!=null)n.textContent=text;return n};
function go(d,id){const s=d.getElementById(id);s?.scrollIntoView({block:'start',behavior:'instant'});s?.querySelector('h2')?.focus({preventScroll:true})}
function navigation(d,root,chapter,sections){
 const nav=el(d,'nav','ff-a7-nav');nav.dataset.chapter=chapter;nav.setAttribute('aria-label','Блоки глави '+chapter);
 labels[chapter].forEach((label,i)=>{const b=el(d,'button');b.type='button';b.dataset.a7Section=sections[i].id;b.append(el(d,'b','',chapter+'.'+(i+1)),el(d,'span','',label));b.addEventListener('click',()=>go(d,sections[i].id));nav.append(b)});
 const strip=el(d,'div','ff-a7-context');context[chapter].forEach(([heading,text,id])=>{const b=el(d,'button');b.type='button';b.append(el(d,'strong','',heading),el(d,'span','',text));b.addEventListener('click',()=>go(d,id));strip.append(b)});sections[0].before(strip,nav);
 observer?.disconnect();if(window.IntersectionObserver){observer=new IntersectionObserver(entries=>{const current=entries.filter(x=>x.isIntersecting).at(-1);if(!current)return;nav.querySelectorAll('button').forEach(b=>{if(b.dataset.a7Section===current.target.id)b.setAttribute('aria-current','location');else b.removeAttribute('aria-current')})},{rootMargin:'-20% 0px -65% 0px'});sections.forEach(s=>observer.observe(s))}
}
function tableTools(d,root,chapter){
 for(const section of root.querySelectorAll('section[id]')){
  const wraps=[...section.querySelectorAll('.tablewrap')].filter(w=>!w.parentElement.closest('.tablewrap'));
  wraps.forEach((wrap,index)=>{
   const table=wrap.querySelector(':scope > table');if(!table)return;
   // Direct rows only; nested evidence remains attached to its parent record.
   const rows=[...table.tBodies].flatMap(body=>[...body.rows]);
   const title=wrap.closest('.panel')?.querySelector(':scope > h3')?.textContent||section.id;
   const key=chapter+'|'+section.id+'|'+index+'|'+title;if(rows.length<8&&!searches.has(key))return;
   const tools=el(d,'div','ff-a7-tabletools'),input=el(d,'input'),count=el(d,'span'),clear=el(d,'button','btn','Скинути пошук'),none=el(d,'p','ff-a7-empty','За цим пошуком рядків немає.');
   input.type='search';input.placeholder='Знайти в цій таблиці';input.value=searches.get(key)||'';input.setAttribute('aria-label','Пошук у таблиці '+title);
   wrap.id='a7-table-'+section.id+'-'+index;input.setAttribute('aria-controls',wrap.id);count.setAttribute('aria-live','polite');clear.type='button';clear.setAttribute('aria-label','Скинути пошук у таблиці '+title);
   const apply=()=>{const query=input.value.trim().toLocaleLowerCase('uk');if(input.value)searches.set(key,input.value);else searches.delete(key);let visible=0;rows.forEach(row=>{const match=row.textContent.toLocaleLowerCase('uk').includes(query);row.classList.toggle('ff-a7-hidden',!match);if(match)visible++});count.textContent=query?`Видимі рядки: ${visible}/${rows.length} · підсумки не змінено`:`Рядків: ${rows.length} · пошук лише в цій таблиці`;clear.hidden=!input.value;none.hidden=visible>0};
   input.addEventListener('input',apply);clear.addEventListener('click',()=>{input.value='';apply();input.focus()});tools.append(input,clear,count);wrap.before(tools);wrap.after(none);apply();
  });
 }
}
function planeTools(d,root){
 const select=root.querySelector('#ff89plane'),section=d.getElementById('s083');if(!select||!section)return;
 const tools=el(d,'div','ff-a7-tools');tools.setAttribute('role','group');tools.setAttribute('aria-label','Шість площин технології');
 const options=[...select.options].filter(o=>o.value!=='all'),panels=[...section.children].filter(n=>n.classList.contains('panel'));
 panels.forEach((panel,i)=>{panel.dataset.a7PlanePanel=options[i]?.value||'';panel.classList.toggle('ff-a7-plane-hidden',select.value!=='all'&&panel.dataset.a7PlanePanel!==select.value)});
 for(const option of select.options){const b=el(d,'button','btn',option.value==='all'?'Усі шість площин':option.textContent);b.type='button';b.dataset.a7Plane=option.value;b.setAttribute('aria-pressed',String(select.value===option.value));b.addEventListener('click',()=>{restore={type:'plane',value:option.value};select.value=option.value;select.dispatchEvent(new Event('change',{bubbles:true}));d.getElementById('s083')?.scrollIntoView({block:'start',behavior:'instant'});d.querySelector('[data-a7-plane="'+option.value+'"]')?.focus({preventScroll:true})});tools.append(b)}
 const note=el(d,'p','ff-a7-scope','Площина звужує реєстри дій у 08.1–08.5 та позитивного досвіду. Реєстр питань 08.6 має окремі фільтри. Зональність — режим реалізації.');section.querySelector('.sec-head')?.after(tools,note);
}
function accessibleControls(d,root){
 for(const label of root.querySelectorAll('.ff67-filter')){const input=label.querySelector('select,input'),name=[...label.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim();if(input&&name)input.setAttribute('aria-label',name)}
 for(const field of d.querySelectorAll('#filters .filter')){const input=field.querySelector('select'),label=field.querySelector('label');if(input&&label)label.htmlFor=input.id}
 for(const mark of root.querySelectorAll('svg [data-gap05]')){mark.setAttribute('role','button');mark.setAttribute('tabindex','0');mark.setAttribute('aria-label',mark.querySelector('title')?.textContent||mark.dataset.gap05);mark.closest('svg')?.setAttribute('role','group')}
}
function composition(root){
 // Translate display labels only; source values and CSV remain unchanged.
 const modeNames={uniform_or_trial_review:'Рівномірно або дослідно · потребує перевірки',uniform_or_zonal_review:'Рівномірно або зонально · потребує перевірки'};
 const walker=root.ownerDocument.createTreeWalker(root,NodeFilter.SHOW_TEXT);let textNode;
 while((textNode=walker.nextNode()))for(const [code,label] of Object.entries(modeNames))if(textNode.nodeValue.includes(code)){textNode.parentElement?.setAttribute('data-a7-source-mode',code);textNode.nodeValue=textNode.nodeValue.replaceAll(code,label)}
 for(const grid of root.querySelectorAll('.grid')){const cards=[...grid.children].filter(n=>n.classList.contains('panel'));if(cards.length===2&&!cards.some(c=>c.querySelector('svg.map')))cards.forEach(c=>c.dataset.ffSize='AUTO-M');else if(cards.length===3)cards.forEach(c=>c.dataset.ffSize='AUTO-S')}
 for(const panel of root.querySelectorAll('.panel')){const title=panel.querySelector(':scope > h3')?.textContent||'';if(title.startsWith('Минуле ·'))panel.dataset.a7Domain='history';if(title.startsWith('Майбутнє ·'))panel.dataset.a7Domain='future'}
 for(const b of root.querySelectorAll('[data-package89]')){const selected=b.classList.contains('primary');b.setAttribute('aria-pressed',String(selected));b.textContent=selected?'Обраний для порівняння':'Розглянути пакет';b.closest('.panel')?.classList.toggle('ff-a7-scenario',selected)}
 const selected=root.querySelector('#ff89selected')?.value;if(selected)for(const b of root.querySelectorAll('[data-op89]'))if(b.dataset.op89===selected)b.closest('tr')?.classList.add('ff-a7-current-row');
}
function enhance(d,chapter){
 const root=d.getElementById('report'),sections=[...root.querySelectorAll('section[id]')];if(!sections.length)return;
 navigation(d,root,chapter,sections);accessibleControls(d,root);composition(root);tableTools(d,root,chapter);if(chapter==='08')planeTools(d,root);
 if(restore){const target=restore.type==='plane'?root.querySelector('[data-a7-plane="'+restore.value+'"]'):d.getElementById(restore.value);target?.focus({preventScroll:true});restore=null}
}
const opening='[data-op89],[data-field89],[data-gap05],[data-finding05],[data-action05],[data-season34]';
function trapDrawerTab(e){
 if(e.key!=='Tab'||!labels[lastPage])return;
 const drawer=document.getElementById('drawer');if(!drawer?.classList.contains('open'))return;
 // Closed details can retain layout rectangles; their descendants cannot receive focus.
 const visible=node=>{if(!node.getClientRects().length)return false;for(let parent=node.parentElement;parent&&parent!==drawer;parent=parent.parentElement)if(parent.tagName==='DETAILS'&&!parent.open&&!parent.querySelector(':scope > summary')?.contains(node))return false;return true};
 const items=[...drawer.querySelectorAll('button:not([disabled]),select:not([disabled]),input:not([disabled]),a[href],summary,[tabindex="0"]')].filter(visible);
 const first=items[0],last=items.at(-1),active=document.activeElement;
 let target=null;if(!items.length)target=drawer;else if(e.shiftKey&&(active===first||active===drawer))target=last;else if(!e.shiftKey&&(active===last||!drawer.contains(active)))target=first;
 if(target){e.preventDefault();e.stopImmediatePropagation();target.focus()}
}
function capture(e){
 if(!labels[lastPage]||(e.type==='keydown'&&!['Enter',' '].includes(e.key)))return;
 const trigger=e.target.closest?.(opening);if(trigger?.closest('#report'))drawerOrigin={element:trigger,chapter:lastPage};
 const button=e.target.closest?.('[data-search89],[data-budget89],[data-package89],[data-reset]');
 if(button?.hasAttribute('data-reset')){searches.clear();restore={type:'id',value:'year'}}
 else if(button?.hasAttribute('data-search89')||e.target.id==='ff89search')restore={type:'id',value:'ff89search'};
 else if(button?.hasAttribute('data-budget89')||e.target.id==='ff89budget')restore={type:'id',value:'ff89budget'};
 else if(button?.hasAttribute('data-package89'))restore={type:'id',value:'ff89scenario'};
}
 document.addEventListener('keydown',trapDrawerTab,true);
 document.addEventListener('click',capture,true);document.addEventListener('keydown',capture,true);
 document.addEventListener('change',e=>{if(labels[lastPage]&&e.target.id&&e.target.closest('#report,#filters')&&restore?.type!=='plane')restore={type:'id',value:e.target.id}},true);
 base.render=function(d,chapter){original.render(d,chapter);lastPage=chapter;if(labels[chapter])enhance(d,chapter);else{restore=null;drawerOrigin=null;observer?.disconnect()}};
 base.drawer=function(d){original.drawer(d);if(labels[lastPage]){const root=d.getElementById('drawer');accessibleControls(d,root);composition(root)}};
 base.close=function(d){original.close(d);if(drawerOrigin?.chapter===lastPage&&drawerOrigin.element.isConnected&&drawerOrigin.element.getClientRects().length)drawerOrigin.element.focus({preventScroll:true});drawerOrigin=null};
})();
