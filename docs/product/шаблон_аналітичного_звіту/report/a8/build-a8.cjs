/* A8: exact presentation-only transformation of the three A7 HTML sources. */
function transform(html){
 const replace=(a,b)=>{if(html.split(a).length!==2)throw Error('Expected one occurrence: '+a.slice(0,100));html=html.replace(a,()=>b)};
 replace("const migrated=new Set(['01','02','03','04','05','06','07','08','09']);","const migrated=new Set(['00','01','02','03','04','05','06','07','08','09']);");
 replace(' · A7</span>',' · A8</span>');
 replace("ready?(['08','09'].includes(page)?", "ready?(page==='00'?'A8 · резюме власника на погодженій основі A0; синтетичні DEMO_ONLY дані.':['08','09'].includes(page)?");
 replace('win.location.hash.slice(1):"08";render();','win.location.hash.slice(1):"00";render();');
 // All changes below are confined to init00, not the calculation functions.
 const start=html.indexOf('function init00(c){'),end=html.indexOf('\nconst extension00=init00',start);if(start<0||end<0)throw Error('init00');let s=html.slice(start,end);
 const r=(a,b)=>{if(s.split(a).length!==2)throw Error('00: '+a.slice(0,100));s=s.replace(a,()=>b)};
 r('const go=(p,l,anchor="",plane="")=>','const go=(p,l,anchor="",plane="",source="",crop="")=>');
 r('${plane?`data-plane00="${E(plane)}"`:""}>','${plane?`data-plane00="${E(plane)}"`:""} ${source?`data-source00="${E(source)}"`:""} ${crop?`data-crop00="${E(crop)}"`:""}>');
 r('go("01","Детальна аналітика")','go("01","Умови виробництва","011")');
 r('const co=cover(sc),ob=co[0];','const co=cover(sc),ob=co[0],o=agg05(obs(sc)),hi=sc.a.filter(x=>x.priority==="high_attention"),q=sc.q.filter(x=>x.priority==="clarify_before_expensive_change");');
 r('${metric("Земельний банк зрізу",N(area(sc.rs))+" га",sc.rs.length+" полів")}${metric("Культури",N(uniq(sc.rs.map(h=>h.crop).filter(Boolean)).length),"Окремі фізичні шкали")}${metric("Урожай із запису",ob.n+"/"+sc.rs.length,N(ob.area)+" га · не модель")}','${metric("Земельний банк зрізу",N(area(sc.rs))+" га",sc.rs.length+" полів · "+uniq(sc.rs.map(h=>h.crop).filter(Boolean)).length+" культур відомо")}${metric("Урожай із запису",ob.n+"/"+sc.rs.length,N(ob.area)+" га · не модель")}${metric("Розрив записаного урожаю",million(o.gap_uah),known(o.gap_t)?N(o.gap_t,1)+" т · "+o.n+" полів із базою":"Немає придатної бази")}${metric("Поля з кандидатами підвищеної уваги",sc.y===2026?N(ids(hi).length):"—",sc.y===2026?ids(q).length+" полів із питаннями до дорогої зміни":"Реєстр року не надано")}');

 r('Площа з контурами ${N(co.at(-1).area)} га з ${N(area(sc.rs))} га заявленої площі. Локальні DEMO метри, не реальні географічні координати.','Заявлена площа полів, для яких є контури: ${N(co.at(-1).area)} га з ${N(area(sc.rs))} га. Це покриття, не незалежно виміряна контурна площа. Локальна синтетична геометрія; фактичної контурної площі не надано.');
 r('go("06","Зрозуміти поля")','go("06","Зрозуміти поля","061")');
 r('go("02","Сезон і погода")','go("02","Сезон і погода","023")');
 r('go("05","Розібрати економіку")','go("05","Розібрати економіку","051","","DEMO_observed")');
 r('`${p.length} позитивних історичних записів на ${ids(p).length} полях (${N(uarea(p))} га). Визначити успішні практики і перевірити переносимість, а не змінювати все.`','p.length?`${p.length} позитивних історичних записів на ${ids(p).length} полях (${N(uarea(p))} га). Приклад: ${fld(p[0].field_id)} · ${findBtn05(p[0].id,p[0].title)}. Перевірити переносимість успішної практики.`:"Позитивних записів у реєстрі цього зрізу не надано. Це не доказ відсутності успішних практик."');
 r('`${hi.length} кандидатів із підвищеною увагою і ${q.length} полів із питаннями до дорогої зміни. Це різні пріоритети. Погодити стратегію шести площин до бюджету.`','`${hi.length} кандидатів із підвищеною увагою на ${ids(hi).length} полях; ${ids(q).length} полів із питаннями до дорогої зміни. ${hi.length?"Наприклад: "+fld(hi[0].field_id)+" · "+op(hi[0])+". ":""}Це різні пріоритети, не затверджені призначення.`');
 r('go("09","Передсезонна стратегія")','go("09","Передсезонна стратегія","093")');
 r('go("04","Історія технології")','go("04","Історія технології","041")');
 r('n: ${series.map((x,i)=>ys[i]+": "+x.nObs+"/"+x.n).join(" · ")}</div></article>','n: ${series.map((x,i)=>ys[i]+": "+x.nObs+"/"+x.n).join(" · ")}</div><div class="ff00-meta">${g.yield==null?"Результат сезону невідомий":`Історичний діапазон записів: ${N(Math.min(...series.map(x=>x.yield).filter(known)),2)}–${N(Math.max(...series.map(x=>x.yield).filter(known)),2)} т/га · ${series.filter(x=>known(x.yield)).length} років`}</div>${go("03","Порівняти культуру","032","","",c)}</article>');
 r('Культури не усереднюємо в одні т/га.','Культура невідома: ${a.filter(h=>!h.crop).length} полів; вони залишаються у знаменнику. Культури не усереднюємо в одні т/га.');
 // The note is a string argument, so use interpolation explicitly.
 r('note("Культура невідома: ${a.filter(h=>!h.crop).length} полів; вони залишаються у знаменнику. Культури не усереднюємо в одні т/га. Історичні графіки: вибрані поля, відповідна культура, записані урожаї; покриття може змінюватися.")','note(`Культура невідома: ${a.filter(h=>!h.crop).length} полів; вони залишаються у знаменнику. Культури не усереднюємо в одні т/га. Історичні графіки: вибрані поля, відповідна культура, записані урожаї; покриття може змінюватися.`)');
 r('go("03","Детальні порівняння"),go("06","Типи і паспорти")','go("02","Рік на тлі історії","021"),go("03","Детальні порівняння","032"),go("06","Типи і паспорти","062")');
 r('detail("Фізичний розклад",balance05(obs(sc),"physical"))','detail("Фізичний розклад",balance05(obs(sc),"physical"))+note(`${o.priced}/${o.n} записів із ціною; ${o.n&&o.priced<o.n?"Грошова оцінка неповна: не заповнюємо відсутні ціни нулем.":"Гривні — демонстраційний еквівалент, не прибуток."}`)+go("05","Джерело записаного розриву","051","","DEMO_observed")');
 r('Не додаємо до записаного розриву як доведені втрати.`));','Не додаємо до записаного розриву як доведені втрати.`)+detail("Фізичний розклад моделі",balance05(mod(sc),"physical"))+go("05","Джерело модельного розриву","051","","DEMO_modeled"));');
 r('let t=sc.y===2026?table(','let t=sc.y===2026&&D.scenarios.length?table(');
 r('Пакети для року не надані.','Пакети для цього року або набору не надані; це не нуль майбутніх витрат.');
 r('go("05","Причини й економіка")','go("05","Причини й економіка","053")');
 r('max=Math.max(1,...a.map(v).filter(known))','max=Math.max(0,...a.map(v).filter(known))');
 r('let legend=num?sw("#ede9d9","Нуль розриву")+sw("#ae5934","Більший розрив · до "+money(max)):','let legend=num?(a.some(x=>known(v(x)))?sw("#ede9d9","Нуль розриву")+(max>0?sw("#ae5934","Більший розрив · до "+money(max)):""):sw("#c2c8be","Немає грошових оцінок")):');
 r('svg+`<div class="legend">${legend}', '(a.length>no.length?svg:empty("Для полів цього зрізу немає контурів. Використовуйте адресну таблицю."))+`<div class="legend">${legend}');
 r('let ex=x.main.length?detail("Приклади адрес",x.main.slice(0,3).map(z=>fld(z.field_id)+" · "+op(z)).join("<br>")):"";','let ex=x.v.length?detail("Адреси, підстави й інструменти",(x.main.length?x.main:x.v).slice(0,3).map(z=>fld(z.field_id)+" · "+op(z)+" · "+E(byFinding05.get(z.finding_id)?.title??"Підстава не надана")+" · "+E(z.condition??"Потрібно перевірити")).join("<br>")):"";');
 r('let p3=z&&sc.y===2026?','let p3=z&&sc.rs.some(h=>h.id===z.season_id)?');
 r('`<button class="btn" data-jump67="D036" data-year67="2026" data-target67="07">B/U/Z →</button>`','`<button class="btn" data-jump67="${E(z.field_id)}" data-year67="${sc.y}" data-target67="07">${E(z.field_id)} · B/U/Z →</button>`');
 r('go("09","Пакети та обмеження","096")','go("09","Пакети та обмеження","096")+go("08","Довивчення до витрат","086")');
 r('let p1=panel("Потреби й альтернативи","Не бюджет: категорії можуть перекриватися",t);','let qq=sc.q.filter(x=>x.priority==="clarify_before_expensive_change");let p1=panel("Потреби й альтернативи","Не бюджет: категорії можуть перекриватися",t+note(sc.y===2026?`Довивчення до дорогої зміни: ${ids(qq).length} полів · ${N(uarea(qq))} га; кошторис збору даних не надано.`:"Реєстр запитів для року не надано.")+go("08","Відкрити адреси довивчення","086"));');

 r('const qExplain={dated_soil:', 'const qExplain={culture:"Вибір культури, попередника й бази порівняння.",dated_soil:');
 r('function jumpPage(p,anchor,plane){','function jumpPage(p,anchor,plane,source,crop){');
 r('if(plane)extension89.st.plane=plane;close();page(p);','if(plane)extension89.st.plane=plane;if(source)state.source05=source;if(crop&&state.crop!==crop){state.crop=crop;state.field="all";state.example="auto"}close();page(p);');
 r('if(anchor)doc.getElementById("s"+anchor)?.scrollIntoView({behavior:"smooth"});','if(anchor){let target=doc.getElementById("s"+anchor);target?.scrollIntoView({behavior:"instant"});target?.querySelector("h2")?.focus({preventScroll:true})}');
 r('jumpPage(d.go00,d.anchor00,d.plane00)','jumpPage(d.go00,d.anchor00,d.plane00,d.source00,d.crop00)');
 // An explicit record for the selected scope, without altering source data.
 r('function page00(){','function page00(){'); // checked structural sentinel
 html=html.slice(0,start)+s+html.slice(end);
 const css=`
/* A8 · 00 on the A0 tokens; all selectors scoped to the owner chapter. */
#report[data-ff-page="00"] .ff00-cover{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:25px 28px;color:var(--text);box-shadow:var(--shadow)}
#report[data-ff-page="00"] .ff00-title{font-size:clamp(28px,3.1vw,44px);color:var(--text);margin:8px 0}
#report[data-ff-page="00"] .ff00-cover p{font-size:17px;color:var(--muted);margin:7px 0 12px}
#report[data-ff-page="00"] .ff00-cover-side{border-color:var(--line);color:var(--accent)}
#report[data-ff-page="00"] .ff00-meta,#report[data-ff-page="00"] .ff00-cover .eyebrow{color:var(--muted)}
#report[data-ff-page="00"] .ff00-strip{grid-template-columns:repeat(4,minmax(0,1fr));gap:var(--gap);border:0;background:none;overflow:visible;margin:14px 0}
#report[data-ff-page="00"] .ff00-metric,#report[data-ff-page="00"] .ff00-lead,#report[data-ff-page="00"] .ff00-crop,#report[data-ff-page="00"] .ff00-directions article{border:1px solid var(--line);border-radius:var(--r);background:var(--surface);box-shadow:var(--shadow);padding:17px 19px;min-width:0}
#report[data-ff-page="00"] .ff00-metric strong,#report[data-ff-page="00"] .ff00-key{color:var(--accent)}
#report[data-ff-page="00"] .ff00-metric strong{font-size:clamp(20px,2.15vw,29px)}
#report[data-ff-page="00"] .ff67-filter[hidden]{display:none!important}
#report[data-ff-page="00"] .ff-a8-scope{flex:1 1 500px}
#report[data-ff-page="00"] .ff00-cover{padding:19px 24px}
#report[data-ff-page="00"] .ff00-strip+.controls{align-items:center;margin:3px 0 4px}
#report[data-ff-page="00"] .ff00-strip+.controls+.note{display:none}
#report[data-ff-page="00"] .ff-a8-nav{margin-top:7px}
#report[data-ff-page="00"] .ff00-lead h3,#report[data-ff-page="00"] .ff00-dir-title b,#report[data-ff-page="00"] .ff00-crop-top b{color:var(--text)}
#report[data-ff-page="00"] .ff00-lead:last-child:nth-child(odd){grid-column:auto}
#report[data-ff-page="00"] .ff00-leads{grid-template-columns:repeat(2,minmax(0,1fr));gap:var(--gap)}
#report[data-ff-page="00"] .ff00-lead .btn{margin-top:auto;color:var(--accent);background:var(--surface2)}
#report[data-ff-page="00"] .ff00-link{font-size:12px}
#report[data-ff-page="00"] .ff00-crop .ff-chart-scroll{--ff-chart-min:220px!important}
#report[data-ff-page="00"] .ff00-crop .ff-chart-hint{display:none}
#report[data-ff-page="00"] .ff00-crop>strong{font-variant-numeric:tabular-nums;color:var(--accent)}
#report[data-ff-page="00"] .ff00-crops,#report[data-ff-page="00"] .ff00-directions{gap:var(--gap);grid-template-columns:repeat(3,minmax(0,1fr))}
#report[data-ff-page="00"] .ff-a8-nav{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:7px;margin:14px 0 22px}
#report[data-ff-page="00"] .ff-a8-nav button{display:flex;align-items:center;gap:8px;text-align:left;min-width:0;font-size:12px;padding:9px 10px;border:1px solid var(--line);background:var(--surface);color:var(--text);border-radius:var(--r2)}
#report[data-ff-page="00"] .ff-a8-nav b{font-size:11px;color:var(--accent);flex:none}
#report[data-ff-page="00"] .ff-a8-nav button[aria-current="location"]{border-color:var(--accent);background:var(--active)}
#report[data-ff-page="00"] .ff-a8-scope{display:flex;gap:8px;flex-wrap:wrap;margin:12px 0;align-items:center}
#report[data-ff-page="00"] .ff-a8-scope .btn[aria-pressed="true"]{background:var(--accent);color:white;border-color:var(--accent)}
#report[data-ff-page="00"] .ff-a8-scope-note{color:var(--muted);font-size:12px;flex-basis:100%}
#report[data-ff-page="00"] .ff-a8-cover-details[open]{padding-bottom:12px}
@media(max-width:1050px){#report[data-ff-page="00"] .ff00-strip{grid-template-columns:repeat(2,minmax(0,1fr))}#report[data-ff-page="00"] .ff00-crops,#report[data-ff-page="00"] .ff00-directions{grid-template-columns:repeat(2,minmax(0,1fr))}#report[data-ff-page="00"] .ff-a8-nav{grid-template-columns:repeat(2,minmax(0,1fr))}}
@media(max-width:620px){#report[data-ff-page="00"] .ff00-cover{padding:19px}#report[data-ff-page="00"] .ff00-strip,#report[data-ff-page="00"] .ff00-crops,#report[data-ff-page="00"] .ff00-directions,#report[data-ff-page="00"] .ff00-leads{grid-template-columns:1fr}#report[data-ff-page="00"] .ff00-metric{padding:12px 16px}#report[data-ff-page="00"] .ff-a8-nav button{font-size:11px}#report[data-ff-page="00"] .ff-a8-scope .btn{flex:1 1 145px}}
`;
 const js=`
/* A8 owner presentation adapter; the canonical report render remains the source. */
(()=>{const base=window.FFReportA0,old={render:base.render,drawer:base.drawer,close:base.close};let active=false,origin=null,restore=null,observer=null;
const el=(d,t,c,txt)=>{const n=d.createElement(t);if(c)n.className=c;if(txt)n.textContent=txt;return n};
const opening='[data-field00],[data-op89],[data-gap05],[data-finding05],[data-action05],[data-season34],[data-field89]';
function sectionGo(d,s){s.scrollIntoView({block:'start',behavior:'instant'});s.querySelector('h2')?.focus({preventScroll:true})}
function enhance(d){const root=d.getElementById('report'),sections=[...root.querySelectorAll('section[id]')];if(sections.length!==8)return;
 const nav=el(d,'nav','ff-a8-nav');nav.setAttribute('aria-label','Вісім блоків резюме');sections.forEach((s,i)=>{const b=el(d,'button');b.type='button';b.dataset.a8Section=s.id;b.append(el(d,'b','', '00.'+(i+1)),el(d,'span','',s.querySelector('h2').textContent.replace(/^00\\.\\d+\\s*/,'')));b.addEventListener('click',()=>sectionGo(d,s));nav.append(b)});sections[0].before(nav);
 observer?.disconnect();observer=new IntersectionObserver(entries=>{const current=entries.filter(x=>x.isIntersecting).at(-1);if(current)for(const b of nav.querySelectorAll('button'))if(b.dataset.a8Section===current.target.id)b.setAttribute('aria-current','location');else b.removeAttribute('aria-current')},{rootMargin:'-25% 0px -60% 0px'});sections.forEach(s=>observer.observe(s));
 const mode=root.querySelector('#ff00mode'),scope=el(d,'div','ff-a8-scope');scope.setAttribute('role','group');scope.setAttribute('aria-label','Режим резюме');for(const o of mode.options){const b=el(d,'button','btn',o.value==='farm'?'Усе господарство · 2026':'Поточна вибірка');b.type='button';b.dataset.a8Mode=o.value;b.setAttribute('aria-pressed',String(mode.value===o.value));b.addEventListener('click',()=>{restore='mode:'+o.value;mode.value=o.value;mode.dispatchEvent(new Event('change',{bubbles:true}))});scope.append(b)}scope.append(el(d,'div','ff-a8-scope-note',mode.value==='farm'?'Фіксований зріз. Верхні фільтри змінюють деталі, а не цей підсумок. Переходи відкривають докази за 2026 рік.':'Резюме синхронізоване з роком, фермою, культурою й полем. Пакети господарства не перераховуються.'));mode.closest('label').before(scope);mode.closest('label').hidden=true;
 for(const x of root.querySelectorAll('svg [data-field00]')){x.setAttribute('aria-label',x.querySelector('title')?.textContent||x.dataset.field00);x.closest('svg').setAttribute('role','group')}
 for(const f of d.querySelectorAll('#filters .filter')){const q=f.querySelector('select'),l=f.querySelector('label');if(q&&l)l.htmlFor=q.id}
 for(const x of root.querySelectorAll('.ff67-filter')){const q=x.querySelector('select');if(q)q.setAttribute('aria-label',[...x.childNodes].filter(n=>n.nodeType===3).map(n=>n.textContent).join('').trim())}
 for(const x of root.querySelectorAll('#s004 .grid>.panel'))x.dataset.ffSize='AUTO-M';for(const x of root.querySelectorAll('#s005 .grid>.panel'))x.dataset.ffSize='AUTO-M';for(const x of root.querySelectorAll('#s003 .grid>.panel'))x.dataset.ffSize='AUTO-M';
 if(restore){const q=restore.startsWith('mode:')?root.querySelector('[data-a8-mode="'+restore.slice(5)+'"]'):d.getElementById(restore);q?.focus({preventScroll:true});restore=null}
}
function capture(e){if(!active)return;if(e.type==='keydown'&&!['Enter',' '].includes(e.key))return;const b=e.target.closest?.(opening);if(b?.closest('#report'))origin=b;}
function visible(n,drawer){if(!n.getClientRects().length)return false;for(let p=n.parentElement;p&&p!==drawer;p=p.parentElement)if(p.tagName==='DETAILS'&&!p.open&&!p.querySelector(':scope > summary')?.contains(n))return false;return true}
document.addEventListener('keydown',e=>{if(!active||e.key!=='Tab')return;const d=document.getElementById('drawer');if(!d.classList.contains('open'))return;const a=[...d.querySelectorAll('button:not([disabled]),select:not([disabled]),input:not([disabled]),a[href],summary,[tabindex="0"]')].filter(n=>visible(n,d));const f=a[0],l=a.at(-1),x=document.activeElement;const t=!a.length?d:e.shiftKey&&(x===f||x===d)?l:!e.shiftKey&&(x===l||!d.contains(x))?f:null;if(t){e.preventDefault();e.stopImmediatePropagation();t.focus()}},true);
document.addEventListener('click',capture,true);document.addEventListener('keydown',capture,true);document.addEventListener('change',e=>{if(active&&e.target.id&&e.target.id!=='ff00mode')restore=e.target.id},true);
base.render=(d,p)=>{old.render(d,p);active=p==='00';if(active)enhance(d);else{observer?.disconnect();restore=null;origin=null}};
base.drawer=d=>{old.drawer(d);if(active){const x=d.getElementById('drawer');for(const q of x.querySelectorAll('svg [data-gap05],svg [data-field00]')){q.setAttribute('tabindex','0');q.setAttribute('role','button');q.setAttribute('aria-label',q.querySelector('title')?.textContent||'Відкрити доказ')}}};
base.close=d=>{old.close(d);if(active&&origin?.isConnected&&origin.getClientRects().length)origin.focus({preventScroll:true});origin=null};
})();
`;
 replace('</head>','<style id="ff-a8-owner-css">'+css+'</style></head>');
 const marker='\nfunction unlz4(';if(html.split(marker).length!==2)throw Error('Main script marker');html=html.replace(marker,()=>js+marker); // same script immediately before core execution
 return html;
}
if(typeof module!=='undefined')module.exports={transform};
if(typeof require!=='undefined'&&require.main===module){const fs=require('fs'),path=require('path'),crypto=require('crypto');const [base,out]=process.argv.slice(2);if(!base||!out)throw Error('Usage: node build-a8.cjs A7-directory output-directory');fs.mkdirSync(out,{recursive:true});const manifest={stage:'A8',status:'DEMO_ONLY',modes:{}};for(const mode of ['partial','rich','minimal']){const tail=mode==='partial'?'':'_'+mode,n='FieldFactor_Report_A7'+tail+'.html',name=n.replace('A7','A8'),src=fs.readFileSync(path.join(base,n),'utf8'),html=transform(src),sha=x=>crypto.createHash('sha256').update(x).digest('hex');fs.writeFileSync(path.join(out,name),html);manifest.modes[mode]={name,source_sha256:sha(src),sha256:sha(html),blob:crypto.createHash('sha1').update('blob '+Buffer.byteLength(html)+'\0').update(html).digest('hex'),bytes:Buffer.byteLength(html)};}fs.writeFileSync(path.join(out,'SOURCE_MANIFEST_A8.json'),JSON.stringify(manifest,null,2)+'\n');}
