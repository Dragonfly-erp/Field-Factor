// R3 chapter 00. Existing materialized partial; no new agronomic methodology.
function init00(c){
const {D,doc,win,state,E,N,S,sum,avg,Q,group,area,pct,uniq,years,codes,cname,F,H,R,P,types,cols,tag,note,empty,sel,controls,panel,grid,section,insight,detail,kpi,kpis,hero,sw,table,bars,graph,rows,src,close,render,page,byLedger05,byFinding05,byAction05,kind05,qText05,inc05,pos05,b34,findBtn05,gapBtn05,agg05,nutrient34,weather34,beforeSoil34,balance05,extension67,extension89,reset05,reset34}=c;
const labels=["Паспорт звіту","Головний висновок","Результативність","Економічний масштаб","Карта уваги","Шість напрямів роботи","Підстави для бюджету","Що довивчити"];
const defaults={mode:"farm",layer:"severity",rank:"area"};
const st={...defaults};
function reset(){Object.assign(st,defaults)}
const known=v=>typeof v==="number"&&Number.isFinite(v);
const money=v=>known(v)?N(v)+" грн":"—",million=v=>known(v)?N(v/1e6,2)+" млн грн":"—",per=v=>known(v)?N(v,1)+"%":"—";
const fArea=id=>F.get(id)?.area_ha??0,ids=a=>uniq(a.map(x=>x.field_id)),uarea=a=>sum(ids(a),fArea);
function scope(){
let y=st.mode==="farm"?2026:state.year,rs=st.mode==="farm"?D.history.filter(h=>h.harvest_year===y):rows(),ss=new Set(rs.map(h=>h.id)),fs=new Set(rs.map(h=>h.field_id));
return {y,rs,hist:D.history.filter(h=>fs.has(h.field_id)&&h.harvest_year<=y&&(st.mode==="farm"||state.crop==="all"||h.crop===state.crop)),f:D.findings.filter(x=>ss.has(x.season_id)),a:D.actions.filter(x=>ss.has(byFinding05.get(x.finding_id)?.season_id)),q:D.questions.filter(x=>ss.has(x.season_id)),l:D.ledger.filter(g=>ss.has(g.season_id))};
}
const label=sc=>st.mode==="farm"?"Усе господарство · 2026":`${sc.y} · ${state.farm==="all"?"усі ферми":state.farm} · ${state.crop==="all"?"усі культури":cname(state.crop)} · ${state.field==="all"?"усі поля":state.field}`;
const obs=sc=>sc.l.filter(g=>g.source==="DEMO_observed"),mod=sc=>sc.l.filter(g=>g.source==="DEMO_modeled");
const ctl=(id,l,a,v)=>`<label class="ff67-filter">${E(l)}${sel(id,a,v)}</label>`;
const go=(p,l,anchor="",plane="")=>`<button class="btn ff00-link" data-go00="${p}" ${anchor?`data-anchor00="${anchor}"`:""} ${plane?`data-plane00="${E(plane)}"`:""}>${E(l)} →</button>`;
const fld=(id,l=id)=>`<button class="linkbtn" data-field00="${E(id)}">${E(l)}</button>`;
const op=(a,l=a.title)=>`<button class="linkbtn" data-op89="${E(a.id)}">${E(l)}</button>`;
const lead=(title,text,link)=>`<article class="ff00-lead"><h3>${title}</h3><p>${text}</p>${link}</article>`;
const metric=(l,v,d)=>`<div class="ff00-metric"><span>${l}</span><strong>${v}</strong><small>${d}</small></div>`;
const sourceNote=sc=>note(sc.y===2026?"Реєстри R2 — демонстраційні висновки та кандидати, не доведені причинні оцінки.":"Для цього року окремий реєстр висновків, дій і питань R2 не надано. Це не доказ відсутності проблем.");
function cover(sc){
const a=[["Записаний урожай",h=>known(h.harvest?.yield_t_ha)],["Сівба",h=>!!h.sowing],["Повна записана програма живлення",h=>nutrient34(h).complete],["Видимий журнал догляду",h=>["recorded","partial","confirmed_not_performed"].includes(h.care?.status)],["Видимий журнал обробітку",h=>["recorded","partial","confirmed_not_performed"].includes(h.tillage?.status)],["Ґрунтові проби до кінця року",h=>D.soil.some(s=>s.field_id===h.field_id&&s.date<=sc.y+"-12-31")],["Проби до сівби",h=>beforeSoil34(h).length>0],["Контури",h=>!!F.get(h.field_id)?.polygon_m]];
return a.map(([l,fn])=>{let v=sc.rs.filter(fn);return {label:l,n:v.length,area:area(v)}});
}
function header(sc){
const co=cover(sc),ob=co[0];
return `<div class="ff00-cover"><div><div class="eyebrow">FIELDFACTOR · АНАЛІТИЧНИЙ ЗВІТ ГОСПОДАРСТВУ</div><div class="ff00-title">ДЕМО Агропростір</div><p>Результати, причини, можливості</p><div class="ff00-meta">${E(label(sc))} · історія 2021–${sc.y} · клімат 1991–2020 · 03.12.2026</div></div><div class="ff00-cover-side">${tag("DEMO_ONLY")}<b>Головне для власника</b><span>Передсезонна управлінська нарада · не технологічна карта</span></div></div>`+
`<div class="ff00-strip">${metric("Земельний банк зрізу",N(area(sc.rs))+" га",sc.rs.length+" полів")}${metric("Культури",N(uniq(sc.rs.map(h=>h.crop).filter(Boolean)).length),"Окремі фізичні шкали")}${metric("Урожай із запису",ob.n+"/"+sc.rs.length,N(ob.area)+" га · не модель")}</div>`+
controls(ctl("ff00mode","Зріз резюме",[["farm","Усе господарство · 2026"],["slice","Поточні фільтри"]],st.mode),go("01","Детальна аналітика"))+
note(st.mode==="farm"?"Основне резюме зафіксоване на 2026 році. Фільтри деталей його не змінюють. Для вибірки оберіть «Поточні фільтри».":"Окремий підсумок вибірки: "+E(label(sc))+". Пакети всього господарства позначені окремо.");
}
function passport(sc){
let co=cover(sc);
return detail("Паспорт і джерела · "+sc.hist.length+" поле-сезонів",table(["Джерело","Поля","га","Частка площі"],co.map(x=>[E(x.label),x.n+"/"+sc.rs.length,N(x.area),per(pct(x.area,area(sc.rs)))]))+note(`Площа з контурами ${N(co.at(-1).area)} га з ${N(area(sc.rs))} га заявленої площі. Локальні DEMO метри, не реальні географічні координати.`)+src());
}
function findings(sc){
let o=agg05(obs(sc)),v=obs(sc).filter(g=>known(g.signed_diff_t_ha)),above=v.filter(g=>g.signed_diff_t_ha>0),below=v.filter(g=>g.signed_diff_t_ha<0);
let p=sc.f.filter(pos05),q=sc.q.filter(x=>x.priority==="clarify_before_expensive_change"),hi=sc.a.filter(x=>x.priority==="high_attention");
let w=sc.rs.map(h=>({h,w:weather34(h)})).filter(x=>x.w?.cls),dry=w.filter(x=>x.w.cls==="Нижня третина опадів");
let a=[];
a.push(lead("01 · Поля працюють по-різному",v.length?`У ${above.length}/${v.length} полів із порівнянним записаним урожаєм результат вищий за медіану своєї культури, у ${below.length} — нижчий. Вивчити причини різниці, а не призначати всім однакову інтенсивність.`:"Немає придатної порівнянної бази. Не робимо рейтинг поля.",go("06","Зрозуміти поля")));
a.push(lead("02 · Адаптуватися до природних умов",w.length?`У ${dry.length}/${w.length} полів (${N(area(dry.map(x=>x.h)))} га) опади модельного критичного вікна належать до нижньої третини кліматичної історії. Це експозиція, не доведений водний стрес.`:"Погодну експозицію для зрізу не визначено. Вивчити природні умови.",go("02","Сезон і погода")));
a.push(lead("03 · Розрив — не обіцяний прибуток",known(o.gap_t)?`Розрив записаного урожаю до медіани: ${million(o.gap_uah)} (${N(o.gap_t,1)} т). Умовно віднесено ${million(o.attributed_uah)}, непояснено ${million(o.unattributed_uah)}. Не розподіляти залишок без доказів.`:"Немає придатної бази розриву. Невідоме не нуль.",go("05","Розібрати економіку")));
if(sc.y===2026){
a.push(lead("04 · Зберегти сильні сторони",`${p.length} позитивних історичних записів на ${ids(p).length} полях (${N(uarea(p))} га). Визначити успішні практики і перевірити переносимість, а не змінювати все.`,go("08","Позитивний досвід","087")));
a.push(lead("05 · Усвідомлено входити у новий сезон",`${hi.length} кандидатів із підвищеною увагою і ${q.length} полів із питаннями до дорогої зміни. Це різні пріоритети. Погодити стратегію шести площин до бюджету.`,go("09","Передсезонна стратегія")));
}else a.push(lead("04 · Не переносити висновки з майбутнього","Для цього року окремий реєстр дій R2 не надано. Аналізуємо доступну історію й не трактуємо невдачу як доведену помилку.",go("04","Історія технології")));
return `<div class="ff00-leads">${a.join("")}</div>`+note("Тези спираються на джерела 01–09. Позитивний або негативний урожай сам собою не доводить якість рішення.");
}
function cropSummary(a){
let b=a.filter(h=>known(h.harvest?.yield_t_ha)),ar=area(b),total=b.length?sum(b,h=>h.area_ha*h.harvest.yield_t_ha):null;
return {n:a.length,nObs:b.length,area:area(a),obsArea:ar,total,yield:ar?total/ar:null};
}
function result(sc){
let a=sc.rs,ys=years.filter(y=>y<=sc.y),cs=codes.filter(c=>a.some(h=>h.crop===c));
let cards=cs.map(c=>{
let g=cropSummary(a.filter(h=>h.crop===c)),series=ys.map(y=>cropSummary(sc.hist.filter(h=>h.crop===c&&h.harvest_year===y)));
return `<article class="ff00-crop"><div class="ff00-crop-top"><b>${E(cname(c))}</b><small>${N(g.area)} га · ${g.n} полів</small></div><strong>${N(g.yield,2)} <small>т/га</small></strong><p>Вал із запису ${N(g.total,1)} т · ${N(g.obsArea)} га / ${g.nObs} полів</p>${graph(ys,[{name:"Записаний, зважений за га",v:series.map(x=>x.yield),c:"#527f58"}],[],null,"т/га",120,false)}<div class="ff00-meta">n: ${series.map((x,i)=>ys[i]+": "+x.nObs+"/"+x.n).join(" · ")}</div></article>`;
});
let v=obs(sc);
let g=[["Вище медіани",v.filter(x=>x.signed_diff_t_ha>0),"#71956c"],["На медіані",v.filter(x=>x.signed_diff_t_ha===0),"#c5b67f"],["Нижче медіани",v.filter(x=>x.signed_diff_t_ha<0),"#bc866b"],["Без порівнянного запису",a.filter(h=>!v.some(x=>x.season_id===h.id)),"#c4c9c1"]];
let tp=Object.entries(types).map(([k,l],i)=>{let b=a.filter(h=>(P.get(h.field_id)?.type??"unclassified")===k);return [l,area(b),`${b.length} полів · ${N(area(b))} га`,cols[i%cols.length]]});
let p1=panel("Відносний результат","Знаменник — всі поля зрізу; модель окремо",bars(g.map(([l,b,c])=>[l,area(b),b.length+" полів · "+N(area(b))+" га",c]),Math.max(1,area(a)))+table(["Статус","Поля","га","Частка площі"],g.map(([l,b])=>[l,b.length,N(area(b)),per(pct(area(b),area(a)))])));
let p2=panel("Типи поведінки","Фіксовані групи 2026 за 2021–25 · не родючість",bars(tp,Math.max(1,area(a)))+note("Для раннього року — ретроспективний зріз. Тип не визначає норму або бюджет."));
return `<div class="ff00-crops">${cards.join("")||empty("Немає культур у зрізі.")}</div>`+note("Культури не усереднюємо в одні т/га. Історичні графіки: вибрані поля, відповідна культура, записані урожаї; покриття може змінюватися.")+grid(p1,p2)+controls(go("03","Детальні порівняння"),go("06","Типи і паспорти"));
}
function economy(sc){
let o=agg05(obs(sc)),m=agg05(mod(sc)),cost=extension89.costSummary(sc.rs);
let p1=panel("Записаний урожай · розрив","Медіана культури-року, не досяжний прибуток",balance05(obs(sc),"money")+note(`${N(o.gap_t,3)} т · ${o.n} полів / ${N(o.area)} га.`)+detail("Фізичний розклад",balance05(obs(sc),"physical")));
let p2=panel("Модельний урожай · окремо","Модель не заповнює записаний урожай",balance05(mod(sc),"money")+note(`${N(m.gap_t,3)} т · ${m.n} полів / ${N(m.area)} га. Не додаємо до записаного розриву як доведені втрати.`));
let p3=panel("Відомі історичні витрати · окремо","Не повна собівартість",`<div class="ff00-key">${million(cost.total)}</div>`+note(`${cost.n}/${sc.rs.length} полів · ${N(cost.area)} га · ${N(cost.perha,1)} грн/га покриття. Повна собівартість не надана.`)+go("09","Структура витрат","091"));
let t=sc.y===2026?table(["Пакет усього господарства","Вкладення","Δ після відомих витрат"],D.scenarios.map(z=>[z.id==="BASE"?"База":z.id==="SELECTIVE"?"Вибірковий":"Ширший",money(z.cost_uah),money(z.net_change_uah)])):empty("Пакети для року не надані.");
let p4=panel("Майбутні можливості · окремо","Умовні сценарії тієї самої культури",t+note("Пакети альтернативні, не додаються. BASE — нуль зміни, не нуль витрат. Пакети всього господарства не перераховано фільтрами. Не прогноз і не повернення історичного розриву."));
return grid(p1,p2)+grid(p3,p4)+controls(go("05","Причини й економіка"),go("09","Стратегія і чутливість","097"))+note(`${sc.rs.filter(h=>!sc.l.some(g=>g.season_id===h.id)).length} полів без ledger. Невідоме ≠ нуль.`);
}
const layers=[["severity","Серйозність"],["gap","Розрив · запис"],["model","Розрив · модель"],["action","Наявність дії"],["knowledge","Рівень вивченості"]];
const cats={severity:{high:["Висока · DEMO","#b77760"],medium:["Середня · DEMO","#c5a36b"],positive:["Позитивний запис","#71956c"]},action:{high:["Підвищена увага","#b77760"],review:["Перевірити","#c5a36b"],maintain:["Збереження","#71956c"]},knowledge:{clarify_before_expensive_change:["До дорогої зміни","#b77760"],review:["Є питання","#c5a36b"]}};
function fieldInfo(sc,h){let f=sc.f.filter(x=>x.season_id===h.id),a=sc.a.filter(x=>byFinding05.get(x.finding_id)?.season_id===h.id),q=sc.q.find(x=>x.season_id===h.id),g=byLedger05.get(h.id);return {h,f,a,q,g,sev:f.some(x=>x.severity==="high")?"high":f.some(x=>x.severity==="medium")?"medium":f.some(pos05)?"positive":null}}
function attentionValue(x,k){if(k==="severity")return x.sev;if(k==="gap")return x.g?.source==="DEMO_observed"?x.g.gap_uah:null;if(k==="model")return x.g?.source==="DEMO_modeled"?x.g.gap_uah:null;if(k==="action")return x.a.some(z=>z.priority==="high_attention")?"high":x.a.some(z=>z.priority==="review")?"review":x.a.some(z=>z.priority==="maintain")?"maintain":null;return x.q?.priority??null}
const coords=D.fields.flatMap(f=>f.polygon_m??[]);
const box=coords.length?[Math.min(...coords.map(v=>v[0])),Math.max(...coords.map(v=>v[0])),Math.min(...coords.map(v=>v[1])),Math.max(...coords.map(v=>v[1]))]:[0,1,0,1];
function attention(sc){
let k=st.layer,a=sc.rs.map(h=>fieldInfo(sc,h)),v=x=>attentionValue(x,k),by=new Map(a.map(x=>[x.h.field_id,x])),num=k==="gap"||k==="model",max=Math.max(1,...a.map(v).filter(known)),cat=cats[k];
const lab=z=>z==null?"Не визначено":num?money(z):cat[z]?.[0]??"Не визначено";
const color=z=>z==null?"#c2c8be":num?z===0?"#ede9d9":`rgba(175,89,52,${.18+.82*z/max})`:cat[z]?.[1]??"#c2c8be";
let [xmin,xmax,ymin,ymax]=box,W=660,HH=370,scale=Math.min((W-36)/(xmax-xmin||1),(HH-36)/(ymax-ymin||1)),X=x=>18+(x-xmin)*scale,Y=y=>HH-18-(y-ymin)*scale;
let svg=`<svg class="chart map" viewBox="0 0 ${W} ${HH}" aria-label="Локальна карта уваги"><text x="619" y="15">Пн ↑</text>`;
for(let f of D.fields.filter(f=>f.polygon_m)){let x=by.get(f.id);svg+=`<polygon points="${f.polygon_m.map(p=>X(p[0])+","+Y(p[1])).join(" ")}" fill="${x?color(v(x)):"#e3e7df"}" stroke="#fffefa" ${x?`class="mark" data-field00="${f.id}" tabindex="0" role="button"`:""}><title>${E(f.id+" · "+(x?lab(v(x)):"Поза зрізом"))}</title></polygon>`}
svg+=`<line x1="18" x2="${18+1000*scale}" y1="${HH-8}" y2="${HH-8}" stroke="#526b57" stroke-width="2"/><text x="18" y="${HH-13}">1 км</text></svg>`;
let legend=num?sw("#ede9d9","Нуль розриву")+sw("#ae5934","Більший розрив · до "+money(max)):Object.values(cat).map(([l,c])=>sw(c,l)).join("");
let rank=x=>{let z=v(x);return z==null?-Infinity:num?z:k==="severity"?({high:3,medium:2,positive:1}[z]??0):k==="action"?({high:3,review:2,maintain:1}[z]??0):({clarify_before_expensive_change:2,review:1}[z]??0)};
let top=a.filter(x=>v(x)!=null).sort((a,b)=>rank(b)-rank(a)||b.h.area_ha-a.h.area_ha||a.h.field_id.localeCompare(b.h.field_id)),no=a.filter(x=>!F.get(x.h.field_id).polygon_m);
const r=xs=>table(["Поле","га","Шар","Підстава / питання"],xs.map(x=>{let s=x.f.slice(0,2).map(f=>findBtn05(f.id,f.title)).join("<br>");if(k==="knowledge"&&x.q)s+="<br>"+E(qText05(x.q.missing));if(num&&x.g)s+="<br>"+gapBtn05(x.h.id,"Розрив 05");return [fld(x.h.field_id),N(x.h.area_ha),E(lab(v(x))),s||"Немає запису"]}));
let p1=panel("Карта уваги",E(layers.find(x=>x[0]===k)[1])+" · "+E(label(sc)),svg+`<div class="legend">${legend}${sw("#c2c8be","Не визначено")}${sw("#e3e7df","Поза зрізом")}</div>`+note(`${a.length-no.length}/${a.length} контурів · ${N(area(no.map(x=>x.h)))} га без контурів.`)+detail("Поля без контуру",r(no)));
let p2=panel("Адреси для розгляду","Перші 8 за обраним шаром; за рівності — площа. Не рейтинг фінансування.",r(top.slice(0,8))+detail(`Усі ${top.length} визначених адрес`,r(top))+detail(`Невизначений стан: ${a.length-top.length} полів`,r(a.filter(x=>v(x)==null))));
return controls(ctl("ff00layer","Шар",layers,k))+grid(p1,p2)+controls(go("08","Пріоритети за полями","082"))+sourceNote(sc);
}
function directionSummary(sc){
let a=extension89.planes.map(p=>{let v=sc.a.filter(x=>extension89.related(x).includes(p.id)),main=v.filter(x=>extension89.planeFor(x.direction)===p.id),high=v.filter(x=>x.priority==="high_attention");return {p,v,main,high,n:ids(v).length,area:uarea(v)}});
return a.sort(st.rank==="attention"?(a,b)=>ids(b.high).length-ids(a.high).length||b.area-a.area:st.rank==="count"?(a,b)=>b.n-a.n||b.area-a.area:(a,b)=>b.area-a.area);
}
function directions(sc){
let a=directionSummary(sc),cards=a.map(x=>{
let ex=x.main.length?detail("Приклади адрес",x.main.slice(0,3).map(z=>fld(z.field_id)+" · "+op(z)).join("<br>")):"";
return `<article><div class="ff00-dir-title"><b>${E(x.p.name)}</b><span>${sc.y===2026?N(x.n)+" полів · "+N(x.area)+" га":"Реєстр не надано"}</span></div><p>${E(x.p.goal)}.</p><div class="ff00-dir-meta">${sc.y===2026?`${x.main.length} основних кандидатів · ${ids(x.high).length} полів із підвищеною увагою`:"Не оцінено в R2"}</div>${ex}${go("08","Розглянути напрям","083",x.p.id)}</article>`});
return controls(ctl("ff00rank","Показати першими",[["area","За площею адрес"],["count","За кількістю полів"],["attention","За полями з підвищеною увагою"]],st.rank))+`<div class="ff00-directions">${cards.join("")}</div>`+note("Площі напрямів перекриваються; не підсумовуємо їх. Сортування — масштаб уваги, не рейтинг економічної віддачі.");
}
function budget(sc){
let a=sc.a,b=[["Корекція / вапнування",a.filter(x=>x.financial_status==="DEMO_cost_only_no_payback"),"Визначити потребу та параметри. Без періоду окупності."],["Захист результату",a.filter(x=>x.strategy==="risk_reduction"),"Зважити ризики та застосовність."],["Умовний відгук / можливості росту",a.filter(x=>x.financial_status==="DEMO_same_crop_sensitivity_not_prediction"),"Розглядати за підтвердження застосовності."],["Можлива оптимізація проходів",a.filter(x=>x.financial_status==="DEMO_potential_operation_saving_yield_unknown"),"Економія без оціненого відгуку — не чиста вигода."],["Підтримати результат",a.filter(x=>x.strategy==="maintain"),"Зберегти і перевірити переносимість."]];
let t=table(["Мета","Адреси","Що розглянути","Вартість / статус"],b.map(([l,v,d])=>[E(l),sc.y===2026?`${ids(v).length} полів · ${N(uarea(v))} га`:"—",E(d),v.length?detail(`${v.filter(x=>known(x.cost_uah)).length}/${v.length} з відомою вартістю`,v.map(x=>fld(x.field_id)+" · "+op(x)+" · "+money(x.cost_uah)).join("<br>")):"Не надано"]));
let p1=panel("Потреби й альтернативи","Не бюджет: категорії можуть перекриватися",t);
let p2=panel("Перед бюджетом · три управлінські рішення","Власник і агроном погоджують рамку, солвери — альтернативи",`<div class="ff00-check"><b>1. Що не можна ігнорувати?</b><p>Агрономічні потреби, ризики зриву результату, прогалини.</p><b>2. Які альтернативи розглянути?</b><p>Корекція, адаптація, підтримання, рівномірна чи зональна реалізація.</p><b>3. Який ризик та ресурс прийнятні?</b><p>Гроші, час, техніка, взаємозалежність операцій і залишкова невизначеність.</p></div>`+go("09","Пакети та обмеження","096"));
let z=D.casebook?.zonal;
let p3=z&&sc.y===2026?panel("Зональність — не самоціль","Окремий кейс D036 · умовний 2027",`<div class="ff00-key">${money(z.additional_zonal_vs_uniform_uah)}</div>`+note("Умовна додана цінність диференціації Z−U, не Z−B. Не включено в інші пакети. Не доведений відгук.")+`<button class="btn" data-jump67="D036" data-year67="2026" data-target67="07">B/U/Z →</button>`):"";
return p1+p2+p3;
}
const qExplain={dated_soil:"Підстави корекції ґрунту до вибору культури і живлення.",threat_intensity:"Потреба в захисті й оцінка ефективності.",sowing:"Генетика, норма й строки; зіставлення минулих рішень.",fertilization:"Повна програма перед зміною інтенсивності.",yield:"Вал, площа, результативність та гроші.",date_precision:"Вікна операцій без вигаданої точної дати."};
function questions(sc){
let q=sc.q.filter(x=>x.priority==="clarify_before_expensive_change"),keys=uniq(q.flatMap(x=>x.missing)),rank=keys.map(k=>({k,a:q.filter(x=>x.missing.includes(k))})).sort((a,b)=>b.a.length-a.a.length||a.k.localeCompare(b.k)).slice(0,5);
let t=rank.length?table(["Що уточнити","Адреси","Яке рішення може змінитися"],rank.map(({k,a})=>[E(qText05([k])),detail(`${a.length} полів · ${N(uarea(a))} га`,a.map(x=>fld(x.field_id)).join(" · ")),E(qExplain[k]??"Уточнити джерело до рішення.")])):empty("Питань із цим статусом не надано.");
return panel("Питання перед дорогою зміною","До 5 груп за кількістю адрес, не за вигаданою вартістю знання",t+note("Поля можуть мати кілька прогалин.")+go("08","Усі відкриті питання","086"))+insight("Наступний сезон — не повторення минулого","Прийняти обґрунтовані рішення в шести площинах, перевірити сумісність, обрати прийнятний ризик і бюджет. Після сезону — факти та нові знання.");
}
function page00(){
let sc=scope(),b=[passport(sc),findings(sc),result(sc),economy(sc),attention(sc),directions(sc),budget(sc),questions(sc)],d=["Охоплення й джерела","2–5 тез для власника","Результат і різноманітність","Розрив, витрати та сценарії — окремо","Адреси за різними критеріями","Природа — умови, технологія — відповідь","Що обговорити до бюджету","Знання, що змінюють рішення"];
return header(sc)+b.map((x,i)=>section("00."+(i+1),labels[i],d[i],x)).join("")+src();
}
function jumpPage(p,anchor,plane){
if(st.mode==="farm"){state.year=2026;state.farm="all";state.crop="all";state.field="all";state.example="auto"}
reset34();reset05();extension67.reset();extension89.reset();if(plane)extension89.st.plane=plane;close();page(p);
if(anchor)doc.getElementById("s"+anchor)?.scrollIntoView({behavior:"smooth"});
}
function openField(id){let sc=scope(),h=sc.rs.find(h=>h.field_id===id);if(h)extension89.openField(id,h.harvest_year)}
doc.addEventListener("change",e=>{let k={ff00mode:"mode",ff00layer:"layer",ff00rank:"rank"}[e.target.id];if(k){st[k]=e.target.value;render()}});
doc.addEventListener("click",e=>{let b=e.target.closest?.("[data-go00],[data-field00]");if(!b)return;let d=b.dataset;if(d.go00)jumpPage(d.go00,d.anchor00,d.plane00);else if(d.field00)openField(d.field00)});
doc.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.tagName!=="BUTTON"&&e.target.dataset?.field00){e.preventDefault();openField(e.target.dataset.field00)}});
return {page00,labels,st,reset,scope,cover,cropSummary,directionSummary,attentionValue,fieldInfo,findings,economy,questions};
}
