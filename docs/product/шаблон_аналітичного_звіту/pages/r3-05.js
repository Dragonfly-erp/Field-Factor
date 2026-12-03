
const ledger05=D.ledger??[],byLedger05=new Map(ledger05.map(x=>[x.season_id,x])),byFinding05=new Map(find34.map(x=>[x.id,x])),byAction05=new Map(act34.map(x=>[x.id,x])),byFindingAction05=new Map(act34.map(x=>[x.finding_id,x]));
const M05={
DEMO_tillage:["Обробіток і рельєф","Технологія × ґрунт","Адаптація / перевірка проходів","Чи відповідають проходи та глибина стану ґрунту і схилу?","Ущільнення, рештки, волога, ціль операції та інші практики.","Профіль ґрунту, рештки, волога, карта проходів, контрольне порівняння.","tillage|texture"],
DEMO_rotation:["Повтор культури","Ротація × біологія","Адаптація розміщення","Чи збігся повтор з конкретним ресурсним або фітосанітарним обмеженням?","Повтор не доводить шкоди; немає незалежної оцінки загроз і післядії.","Історія загроз, діючі речовини, зіставні поля.","previous|texture"],
DEMO_acidity:["Кислотність","Ґрунт × культура × живлення","Перевірка потреби вапнування","Чи обмежує реакція ґрунту конкретну культуру?","Метод, глибина, актуальність і репрезентативність проби, буферність та інші елементи.","Актуальні проби, потреба культури, матеріал і параметри корекції. Без строку окупності.","pH|crop"],
DEMO_protection:["Захист і загрози","Ротація × загрози × захист","Перевірка відповідності","Чи відповідає програма фактичному спектру, фазам та інтенсивності загроз?","Більше обробок може бути наслідком більшої загрози; умовні групи не визначають резистентність.","Діючі речовини, популяція, фази, контроль ефективності.","care|threat"],
DEMO_harvest:["Збиральне вікно","Погода × виконання","Зниження ризику","Чи обмежили дата, стиглість та погода збирання?","Вологість, фактична стиглість та втрати комбайна невідомі.","Дані вологості, стиглості, продуктивності техніки та вимір втрат.","harvest|weather"],
DEMO_sowing_date:["Посівне вікно","Сівба × генетика × погода","Адаптація строку","Чи дозволив строк сформувати посів і пройти чутливі фази?","Фактична погода після сівби не була відома наперед; фази модельні.","Сходи, фактичні фази, прогноз на дату рішення, стан ґрунту.","date|weather"],
DEMO_K:["Калій: стан і живлення","Ґрунт × живлення × вода","Перевірка корекції","Чи відповідає відома програма ґрунтовому стану й потребам культури?","Метод DEMO, кислотність, вода, корені та неповна історія внесень.","Метод аналізу, повна програма, ціль і контроль відгуку.","Krate|K"],
DEMO_water_seed:["Водний контекст і густота","Погода × ґрунт × сівба","Адаптація норми / генетики","Чи змінює поєднання погоди, ґрунту та генетики відгук на густоту?","Опади не вимір води у ґрунті; висів не стояння; крива відгуку відсутня.","Стояння, фази, волога, генетика та порівняння норм.","rate|weather"],
positive:["Історична відносна перевага","Позитивна історія","Збереження / перевірка переносимості","Які умови і практики супроводжували сильний результат?","Індекс не встановлює причину чи оптимальність технології.","Зіставні поля, історія практик, перевірка переносимості.","genotype|texture"]
};
const mkey05=f=>f.mechanism??"positive",meta05=f=>M05[mkey05(f)]??[f.title,"Інше","Перевірка",f.title,"Не встановлено","Уточнити докази.","crop|zone"];
const inc05=f=>f.kind==="DEMO_scripted_attribution"&&f.economics?.included_in_demo_total===true;
const pos05=f=>f.kind==="positive_history";
const kind05=f=>inc05(f)?"Умовна атрибуція R2":pos05(f)?"Позитивна історія":"Гіпотеза / стан";
const SEV05={high:"Висока · DEMO",medium:"Середня · DEMO",positive:"Позитивна історія"};
const SRC05={DEMO_observed:"Записаний урожай · DEMO",DEMO_modeled:"Модельний урожай · DEMO"};
const FIN05={DEMO_cost_only_no_payback:"Вартість, без періоду окупності",DEMO_same_crop_sensitivity_not_prediction:"Умовний сценарій тієї самої культури",DEMO_potential_operation_saving_yield_unknown:"Можлива економія; ефект урожаю невідомий",not_evaluated:"Економіку не оцінено"};
const Q05={sowing:"Сівба",yield:"Врожайність",dated_soil:"Датована проба ґрунту",fertilization:"Повна програма живлення",threat_intensity:"Інтенсивність загроз",date_precision:"Точність дати",culture:"Культура"};
const STR05={correction:"Корекція",adaptation:"Адаптація",risk_reduction:"Зниження ризику",maintain:"Збереження переваги"};
const noProof05="R2 не містить незалежно підтверджених причинних ефектів. Задані частки — перевірка представлення, не результат SkyCore.";
function reset05(){Object.assign(state,{source05:"DEMO_observed",map05:"gap_ha",rank05:"gap_uah",filter05:"all",mech05:"all",severity05:"all",sort05:"amount",direction05:"all",interaction05:"water",action05:"all",unit05:"money"})}
reset05();
const money05=v=>v==null?"—":N(v)+" грн",million05=v=>v==null?"—":N(v/1e6,2)+" млн грн",qText05=x=>(x??[]).map(k=>Q05[k]??k).join(", ");
const gapBtn05=(id,label=id)=>`<button class="linkbtn" data-gap05="${E(id)}">${E(label)}</button>`;
const findBtn05=(id,label=id)=>`<button class="linkbtn" data-finding05="${E(id)}">${E(label)}</button>`;
const actionBtn05=(id,label=id)=>`<button class="linkbtn" data-action05="${E(id)}">${E(label)}</button>`;
const bt05=(l,attr)=>`<button class="btn" ${attr}>${E(l)}</button>`;
function scope05(rs=rows()){let ids=new Set(rs.map(h=>h.id));return {rs,l:ledger05.filter(g=>ids.has(g.season_id)),f:find34.filter(f=>ids.has(f.season_id)),q:questions34.filter(q=>ids.has(q.season_id)),a:act34.filter(a=>ids.has(byFinding05.get(a.finding_id)?.season_id))}}
function agg05(a){
let out={n:a.length,area:sum(a,x=>x.area_ha),below:a.filter(x=>x.gap_t>0).length,belowArea:sum(a.filter(x=>x.gap_t>0),x=>x.area_ha),above:a.filter(x=>x.signed_diff_t_ha>0).length,refT:sum(a,x=>x.reference_t_ha*x.area_ha),priced:a.filter(x=>x.price_uah_t!=null).length};
for(let k of ["gap_t","attributed_t","unattributed_t","gap_uah","attributed_uah","unattributed_uah"])out[k]=a.length&&a.every(x=>x[k]!=null)?sum(a,x=>x[k]):null;
return out
}
const chosen05=sc=>sc.l.filter(x=>x.source===state.source05);
function measure05(g,k){if(!g)return null;if(k==="gap_ha")return g.gap_t_ha;if(k==="uah_ha")return g.gap_uah==null?null:g.gap_uah/g.area_ha;if(k==="signed")return g.signed_diff_t_ha;if(k==="unknown")return g.unattributed_uah;if(k==="area")return g.area_ha;return g[k]??null}
function freq05(g){let a=ledger05.filter(x=>x.field_id===g.field_id&&x.year<g.year&&x.source==="DEMO_observed");return {n:a.length,below:a.filter(x=>x.gap_t>0).length}}
function mapGap05(rs,ls,metric,addresses=null){
let vals=ls.map(g=>measure05(g,metric)).filter(v=>v!=null),max=Math.max(1e-9,...vals.map(Math.abs)),ids=new Set(rs.map(h=>h.field_id)),by=new Map(ls.map(g=>[g.field_id,g])),marks=addresses?new Set(addresses):null;
let W=650,H=365,k=Math.min((W-36)/(xmax-xmin),(H-36)/(ymax-ymin)),X=x=>16+(x-xmin)*k,Y=y=>H-17-(y-ymin)*k;
let s=`<svg class="chart map" viewBox="0 0 ${W} ${H}" role="img" aria-label="Схема полів DEMO"><text x="610" y="18">Пн ↑</text>`;
for(let f of D.fields.filter(f=>f.polygon_m)){let inScope=ids.has(f.id),g=by.get(f.id),v=measure05(g,metric),a=v==null?0:Math.min(1,Math.abs(v)/max),col=marks?(marks.has(f.id)?"#b88b55":"#e5e9df"):v==null?"#bdc5bb":metric==="signed"&&v>0?`rgba(58,127,78,${.2+.8*a})`:v===0?"#eee8d9":`rgba(171,71,47,${.18+.82*a})`;if(!inScope)col="#e5e9df";let pts=f.polygon_m.map(p=>X(p[0])+","+Y(p[1])).join(" ");s+=`<polygon points="${pts}" fill="${col}" stroke="#fffefa" opacity="${inScope?1:.4}" ${inScope?`class="mark" data-gap05="${f.id}-${state.year}" tabindex="0" role="button"`:""}><title>${E(f.id+" · "+(marks?marks.has(f.id)?"є знахідка":"не виділено":N(v,2)))}</title></polygon>`}
s+=`<line x1="18" x2="${18+1000*k}" y1="${H-8}" y2="${H-8}" stroke="#526b57" stroke-width="2"/><text x="18" y="${H-13}">1 000 м</text></svg>`;
let legend=marks?sw("#b88b55","Адреса знахідки")+sw("#e5e9df","Не виділено; не «в нормі»"):sw("#bdc5bb","Немає вибраного джерела")+sw("#eee8d9","Нуль")+sw("#ad492f","Розрив")+(metric==="signed"?sw("#3a7f4e","Вище медіани"):"");
let miss=rs.filter(h=>!F.get(h.field_id).polygon_m);
return s+`<div class="legend">${legend}</div>`+note(`${rs.length-miss.length}/${rs.length} контурів · локальна синтетична геометрія. ${marks?"Карта адрес, не площа підтвердженого пошкодження.":"Максимум модуля шкали "+N(max,2)+". Натисніть поле."}`)+(miss.length?detail("Без контурів",miss.map(h=>gapBtn05(h.id)).join(" · ")):"")
}
function balance05(a,unit="money"){
let x=agg05(a),g=unit==="money"?x.gap_uah:x.gap_t,t=unit==="money"?x.attributed_uah:x.attributed_t,u=unit==="money"?x.unattributed_uah:x.unattributed_t;
if(g==null||t==null||u==null)return empty("Немає придатної бази розкладу.");
let share=g?100*t/g:0,fmt=unit==="money"?million05:v=>N(v,2)+" т";
return `<div class="balance05"><small>Розрив до медіани</small><strong>${fmt(g)}</strong><div class="balance-track05"><i style="width:${share}%;background:#b78a50"></i><i style="width:${g?100-share:0}%;background:#9ea99d"></i></div><div class="balance-labels05"><div>${sw("#b78a50","Умовно віднесено R2")}<b>${fmt(t)}</b><small>${g?N(share,1)+"%":"—"}</small></div><div>${sw("#9ea99d","Непояснений залишок")}<b>${fmt(u)}</b><small>${g?N(100-share,1)+"%":"—"}</small></div></div></div>`+note(g===0?"Немає додатного розриву до цього орієнтира, не доказ відсутності проблем.":"Складові належать саме цьому ledger; не встановлена причинність.")
}
function block1_05(sc){
let a=chosen05(sc),x=agg05(a),missing=sc.rs.filter(h=>!sc.l.some(g=>g.season_id===h.id)),b=[];
let cards=Object.entries(SRC05).map(([k,l])=>{let z=agg05(sc.l.filter(g=>g.source===k));return panel(l,k==="DEMO_observed"?"Видимий журнал":"Модель лише за відсутності запису",kpis(kpi("Розрив",million05(z.gap_uah),N(z.gap_t,2)+" т"),kpi("Покриття",z.n+"/"+sc.rs.length,N(z.area)+" га"))+bt05("Дослідити це джерело",`data-source05="${k}"`))});
b.push(grid(...cards));
let stats=table(["Культура","Нижче / з базою","га з базою","Розрив т","т/га з базою","% референтного валу","грн","грн/га з базою"],group(a,g=>g.crop).map(([c,ls])=>{let z=agg05(ls);return [cname(c),z.below+"/"+z.n,N(z.area),N(z.gap_t,2),N(z.area?z.gap_t/z.area:null,3),N(z.refT?100*z.gap_t/z.refT:null,1)+"%",N(z.gap_uah),N(z.area&&z.gap_uah!=null?z.gap_uah/z.area:null)]}));
b.push(panel(SRC05[state.source05],"Еталон — медіана культури-року всього partial (n≥3)",controls(ctrl34("source05","Джерело для 05.1–05.3 та 05.8",Object.entries(SRC05),state.source05))+kpis(kpi("Нижче",x.below+"/"+x.n,N(x.belowArea)+" га"),kpi("Грошовий розрив",million05(x.gap_uah),N(x.gap_t,2)+" т"),kpi("Площа з базою",N(x.area)+" га","знаменник"),kpi("Без ledger",missing.length+"",N(area(missing))+" га"))+stats+note("Різні культури не усереднюємо у т/га; фізичні тонни є сумою валу. % — до референтного валу культури на площі з базою. Ціни DEMO, не прибуток.")));
let hist=histScope34(),ids=new Set(hist.map(h=>h.id)),ls=ledger05.filter(g=>ids.has(g.season_id)&&g.source===state.source05),yrs=years.filter(y=>y<=state.year),ys=yrs.map(y=>agg05(ls.filter(g=>g.year===y)));
let map=panel("Карта розриву","Поля з вибраним джерелом",controls(ctrl34("map05","Шар",[["gap_ha","т/га"],["uah_ha","грн/га"],["gap_uah","грн/поле"],["signed","Знакове відхилення, т/га"]],state.map05))+mapGap05(sc.rs,a,state.map05));
let tr=graph(yrs.map(String),[],[{name:"Розрив, млн грн",v:ys.map(v=>v.gap_uah==null?null:v.gap_uah/1e6),c:"#b48357"}],null,"млн грн",210,true);
let t=table(["Рік","n","га","т","грн"],ys.map((z,i)=>[yrs[i],z.n,N(z.area),N(z.gap_t,2),N(z.gap_uah)]));
b.push(grid(map,panel("Історія розриву","Той самий тип джерела; номінальні ціни кожного року",tr+t+note("Ціни, культури, площі та покриття змінюються. Не порівняння прибутку."))));
let ownRows=sc.rs.filter(seen34).map(h=>({h,o:own(h)})).filter(x=>x.o.v!=null);
b.push(detail("Власний історичний рівень — окрема база",table(["Поле","Культура","n попер.","Власна медіана","Факт т/га","Δ т/га"],ownRows.map(({h,o})=>[gapBtn05(h.id),cname(h.crop),o.n,N(o.v,2),N(h.harvest.yield_t_ha,2),S(h.harvest.yield_t_ha-o.v,2)]))+note("Тільки попередні записи тієї самої культури на цьому полі. Не другий ledger і не додаткові гроші.")));
return b.join("")
}
function block2_05(sc){
let a=chosen05(sc),rank=state.rank05,val=g=>rank==="history"?freq05(g).below:measure05(g,rank),ls=a.filter(g=>g.gap_t>0).sort((x,y)=>(val(y)??-Infinity)-(val(x)??-Infinity)),p=a.filter(g=>g.signed_diff_t_ha>0).sort((x,y)=>y.signed_diff_t_ha-x.signed_diff_t_ha),top=ls.slice(0,10);
let unit={gap_uah:"грн",uah_ha:"грн/га",gap_ha:"т/га",gap_t:"т",area:"га",history:"років"}[rank];
let chart=bars(top.map(g=>[gapBtn05(g.season_id,g.field_id),val(g),N(val(g),rank==="gap_ha"?3:0)+" "+unit,"#b38556"]));
let pos=table(["Поле","Культура","Δ т/га","га"],p.slice(0,8).map(g=>[gapBtn05(g.season_id),cname(g.crop),S(g.signed_diff_t_ha,3),N(g.area_ha)]));
let tbl=table(["Поле","Культура","га","Y","Медіана","Розрив т/га","т","грн/га","грн","Раніше нижче/n"],ls.map(g=>{let h=freq05(g);return [gapBtn05(g.season_id),cname(g.crop),N(g.area_ha),N(g.yield_t_ha,2),N(g.reference_t_ha,2),N(g.gap_t_ha,3),N(g.gap_t,2),N(measure05(g,"uah_ha")),N(g.gap_uah),h.below+"/"+h.n]}));
let ctl=controls(ctrl34("rank05","Сортування",[["gap_uah","грн/поле"],["uah_ha","грн/га"],["gap_ha","т/га"],["gap_t","тонни"],["area","площа"],["history","історія нижче медіани"]],rank));
let cards=grid(panel("10 перших полів",unit,chart+note("Сума топ-10 за вибраним критерієм: "+million05(top.length?sum(top,g=>g.gap_uah):null))),panel("Вище орієнтира","Перевагу не віднімаємо від розриву",kpis(kpi("Вище",p.length+"",N(sum(p,g=>g.area_ha))+" га"))+pos+detail("Усі вище орієнтира",table(["Поле","Культура","Δ т/га"],p.map(g=>[gapBtn05(g.season_id),cname(g.crop),S(g.signed_diff_t_ha,3)])))));
return panel("Поля з розривом",SRC05[state.source05]+" · "+state.year,ctl+cards+tbl+bt05("CSV розриву",'data-export05="ledger"')+note("Історія — попередні роки лише з записаним урожаєм і медіаною. Рейтинг грошей не пріоритет агрономічної дії."))
}
function block3_05(sc){
let a=chosen05(sc),ids=new Set(a.map(g=>g.season_id)),f=sc.f.filter(x=>inc05(x)&&ids.has(x.season_id)),x=agg05(a),gr=group(f,mkey05).map(([k,ls])=>({k,n:ls.length,ar:sum(ls,z=>byLedger05.get(z.season_id).area_ha),t:sum(ls,z=>z.economics.t),m:sum(ls,z=>z.economics.uah)})).sort((a,b)=>b.m-a.m);
let ctl=controls(ctrl34("unit05","Одиниця",[["money","грн"],["mass","тонни"]],state.unit05));
let t=table(["Механізм","n","га оцінено","т","грн","грн/га оцінено"],gr.map(g=>[bt05(M05[g.k][0],`data-mech05="${g.k}"`),g.n,N(g.ar),N(g.t,3),N(g.m),N(g.ar?g.m/g.ar:null)]));
let chart=gr.length?bars(gr.map(g=>[E(M05[g.k][0]),g.m,N(g.m/1e6,2)+" млн","#b78a50"]),x.gap_uah)+t:empty("Немає включених оцінок у вибраному зрізі.");
let dtbl=table(["Поле","Механізм","Центр т","Діапазон т","Центр грн","Діапазон грн","Пул"],f.map(z=>{let g=byLedger05.get(z.season_id),e=z.economics,r=e.range_t;return [gapBtn05(z.season_id),findBtn05(z.id,meta05(z)[0]),N(e.t,3),r?r.map(v=>N(v,3)).join("–"):"—",N(e.uah),r&&g.price_uah_t!=null?r.map(v=>N(v*g.price_uah_t)).join("–"):"—",E(z.overlap_id)]}));
let p1=panel("Розклад розриву",SRC05[state.source05],ctl+balance05(a,state.unit05)+insight("Межа доказу",state.year===2026?noProof05:"За цей рік R2 не формував finding. Нуль включених оцінок — відсутність демонстраційної атрибуції, не нуль причин.",true));
let p2=panel("Включені механізми","Максимум одна оцінка на спільний пул",chart+note("Смуги відносно всього розриву, не нормалізовані до 100% поясненого."));
return grid(p1,p2)+panel("Включені оцінки та їхні діапазони","Діапазони конкретних оцінок R2, не довірчі інтервали",dtbl+note("Межі грн = межі тонн × та сама ціна. Діапазони не додаються до центру і не сумуються на рівні господарства."))
}
function filterF05(sc){return sc.f.filter(f=>(state.filter05==="all"||state.filter05==="included"&&inc05(f)||state.filter05==="hyp"&&!inc05(f)&&!pos05(f)||state.filter05==="positive"&&pos05(f))&&(state.mech05==="all"||mkey05(f)===state.mech05)&&(state.severity05==="all"||f.severity===state.severity05)&&(state.direction05==="all"||f.directions?.includes(state.direction05)))}
function block4_05(sc){
let a=filterF05(sc),groups=group(a,mkey05).map(([k,ls])=>{let ids=uniq(ls.map(f=>f.season_id)),ar=area(ids.map(id=>H.get(id))),inc=ls.filter(inc05),ia=area(uniq(inc.map(f=>f.season_id)).map(id=>H.get(id))),m=inc.length?sum(inc,f=>f.economics.uah):null;return {k,ls,ids,ar,inc,ia,m,per:ia&&m!=null?m/ia:null,high:ls.filter(f=>f.severity==="high").length,mid:ls.filter(f=>f.severity==="medium").length,pos:ls.filter(pos05).length}});
let key={amount:x=>x.m??-Infinity,per:x=>x.per??-Infinity,area:x=>x.ar,count:x=>x.ids.length,severity:x=>x.high,evidence:x=>x.inc.length}[state.sort05];groups.sort((a,b)=>key(b)-key(a));
let ctl=controls(ctrl34("filter05","Статус",[["all","Усі"],["included","Умовно віднесені"],["hyp","Гіпотези / стани"],["positive","Позитивна історія"]],state.filter05),ctrl34("mech05","Механізм",[["all","Усі"],...Object.entries(M05).map(([k,m])=>[k,m[0]])],state.mech05),ctrl34("severity05","Серйозність",[["all","Усі"],...Object.entries(SEV05)],state.severity05),ctrl34("direction05","Напрям",[["all","Усі"],...Object.entries(dir34)],state.direction05),ctrl34("sort05","Ранжувати",[["amount","грн включено"],["per","грн/га включено"],["area","площа прояву"],["count","поля"],["severity","n високих"],["evidence","n умовних оцінок"]],state.sort05));
let t=table(["Механізм","Контекст","Полів","га прояву","Вис./сер./поз.","n включено","га включено","грн включено","грн/га включено","Напрям дії"],groups.map(g=>{let m=meta05(g.ls[0]);return [bt05(m[0],`data-mech05="${g.k}"`),E(m[1]),g.ids.length,N(g.ar),`${g.high}/${g.mid}/${g.pos}`,g.inc.length,N(g.ia),N(g.m),N(g.per),E(m[2])]}));
let dt=table(["Поле","Знахідка","Статус","Серйозність","Підстава","Умовно т","Умовно грн","Кандидат"],a.map(f=>[gapBtn05(f.season_id),findBtn05(f.id,f.title),kind05(f),SEV05[f.severity]??"—",E(pos05(f)?"Історичні індекси":inc05(f)?"Задана DEMO частка + джерела":"Видимі записи / гіпотеза"),N(f.economics?.t,3),N(f.economics?.uah),E(byFindingAction05.get(f.id)?.title??"Уточнити")]));
let k=kpis(kpi("Знахідки",a.length+"","у поточному фільтрі"),kpi("Унікальні поля",uniq(a.map(f=>f.season_id)).length+"","без повторів"),kpi("Умовні частки",a.filter(inc05).length+"","не причинний доказ"),kpi("Позитивні",a.filter(pos05).length+"","без вигаданої прибавки"));
return panel("Реєстр механізмів","Незалежний від джерела урожаю: знання є навіть без ledger",ctl+k+t+note("Площі різних механізмів можуть перекриватися. Серйозність — мітка R2. Кількість заданих оцінок не є рівнем доказовості; шкалу впевненості не вигадуємо."))+panel("Адресні знахідки","Натисніть для розбору семи кроків",dt)
}

