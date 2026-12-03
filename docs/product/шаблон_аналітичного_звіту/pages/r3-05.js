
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



const I05={
water:["Вода × ґрунт × густота",["DEMO_water_seed"],["Погодні експозиції","Ґрунтовий контекст","Генетика / висів","Реакція / перевірка"],"Опади не вимір вологості; висів не стояння. Відгук на норму залежить від поєднання умов.","rate|weather"],
nutrition:["Живлення × pH × культура",["DEMO_K","DEMO_acidity"],["Проба / метод / дата","Стан ґрунту","Програма / культура","Можлива корекція"],"Стан, внесення і засвоєння розділені; не додаємо втрати за pH і K без спільної моделі.","Krate|K"],
rotation:["Ротація × загрози × захист",["DEMO_rotation","DEMO_protection"],["Історія культур","Записані загрози","Засоби / проходи","Контроль результату"],"Повтор, загроза і захист можуть бути частинами одного ланцюга, не трьома незалежними втратами.","care|threat"],
sowing:["Сівба × генетика × фази",["DEMO_sowing_date","DEMO_water_seed","DEMO_harvest"],["Дата / точність","Генетика / фази","Погодні вікна","Результат"],"Оцінка рішення на дату сівби відрізняється від ретроспективи погоди і результату.","date|weather"],
tillage:["Ґрунт × рельєф × обробіток",["DEMO_tillage"],["Текстура / схил","Видимі проходи","Фізичний стан","Перевірка"],"Проходи на схилі не доводять ерозії або ущільнення.","tillage|texture"]
};
function block5_05(sc){
let it=I05[state.interaction05],fs=sc.f.filter(f=>it[1].includes(mkey05(f))),pools=group(sc.f.filter(f=>f.overlap_id),f=>f.overlap_id),multi=pools.filter(([k,a])=>a.length>1);
let keys=Object.keys(M05).filter(k=>k!=="positive"&&sc.f.some(f=>mkey05(f)===k)),sets=new Map(keys.map(k=>[k,new Set(sc.f.filter(f=>mkey05(f)===k).map(f=>f.season_id))]));
let ctl=controls(ctrl34("interaction05","Контекст",Object.entries(I05).map(([k,v])=>[k,v[0]]),state.interaction05));
let chain=`<div class="chain05">${it[2].map((l,i)=>`<div><small>${i+1}</small><b>${E(l)}</b></div>${i<it[2].length-1?"<span>→</span>":""}`).join("")}</div>`;
let related=table(["Поле","Механізм","Статус"],fs.map(f=>[gapBtn05(f.season_id),findBtn05(f.id,meta05(f)[0]),kind05(f)]));
let mx=table(["Спільні адреси",...keys.map(k=>M05[k][0])],keys.map(k=>[M05[k][0],...keys.map(j=>{let n=[...sets.get(k)].filter(x=>sets.get(j).has(x)).length;return n?`<span class="cell34" style="background:rgba(177,133,74,${Math.min(.65,.1+n*.028)})">${n}</span>`:"—"})]));
let pool=table(["Поле","Пояснення-кандидати","Включено R2","Умовні грн","Залишок грн"],multi.map(([k,a])=>{let g=byLedger05.get(a[0].season_id),f=a.find(inc05);return [gapBtn05(a[0].season_id),a.map(x=>findBtn05(x.id,meta05(x)[0])).join(" · "),f?meta05(f)[0]:"Немає оцінки",N(f?.economics?.uah),N(g?.unattributed_uah)]}));
let addresses=uniq(fs.map(f=>f.field_id)),h=sc.rs.filter(h=>addresses.includes(h.field_id));
let a=panel("Причинний контекст", "Пояснювальна схема для перевірки, не встановлений каузальний ланцюг",ctl+chain+insight(it[0],it[3]));
let b=grid(panel("Карта адрес",`${addresses.length} полів · ${N(area(h))} га (не площа пошкодження)`,mapGap05(sc.rs,[],"gap_ha",addresses)),panel("Знахідки у контексті","R2 · адреси не означають доведений механізм",related+bt05("Дослідити у лабораторії 03",`data-lab05="${it[4]}"`)));
return a+b+panel("Матриця перетину механізмів","Кількість спільних поле-сезонів; не вага взаємодії",mx+note("Діагональ — кількість адрес одного механізму. Перетин адрес не доводить взаємодію."))+panel("Спільні пули пояснень",`${multi.length} пулів із ≥2 знахідками`,pool+note("Включаємо максимум одну задану частку на пул. Не складаємо альтернативні оцінки, не роздаємо залишок."))
}
function block6_05(sc){
let a=sc.rs.map(h=>({h,c:cost34(h)})),known=a.filter(x=>x.c.total!=null),total=known.length?sum(known,x=>x.c.total*x.h.area_ha):null;
let part=["seed","fert","care","operations"].map(k=>{let b=a.filter(x=>x.c.known[k]);return [{seed:"Насіння",fert:"Добрива",care:"Догляд",operations:"Роботи"}[k],b.length,N(area(b.map(x=>x.h))),b.length?N(sum(b,x=>x.c.parts[k]*x.h.area_ha)):"—"]});
let pot=sc.a.filter(x=>x.financial_status==="DEMO_potential_operation_saving_yield_unknown");
let rec=pot.map(x=>{let f=byFinding05.get(x.finding_id),h=H.get(f.season_id),p=prices34.get(h.harvest_year),mach=D.machines.disc;return [gapBtn05(h.id),h.tillage?.status==="unknown"?"—":h.tillage?.operations?.length??"—",N(mach?.[0],1),N(p?.diesel_uah_l,1),N(mach?.[1]),actionBtn05(x.id,N(x.savings_uah)),"Невідомо"]});
let p1=panel("Вартість відомих ресурсів","За журналом і синтетичними цінами; не повна собівартість",kpis(kpi("Відома частина",million05(total),known.length+" полів з числом"),kpi("Доведений надлишок","—","не оцінений незалежно"))+table(["Компонент","n","га","грн"],part)+note("Вся вартість матеріалів або робіт не є надлишковою витратою."));
let p2=panel("Кандидати на економію","Умовна вартість одного проходу",kpis(kpi("Адреси",pot.length+"","кандидати R2"),kpi("Доведені втрати ресурсів","—","ефект невідомий"))+insight("Не скорочувати лише через число","Факт повторних проходів не доводить, що один із них зайвий. Перевіряємо мету операції, стан ґрунту та наслідок для культури.",true));
let tab=table(["Поле","Записані проходи","Дизель, л/га","Ціна, грн/л","Оплата, грн/га","Умовна економія, грн","Ефект урожаю"],rec);
return grid(p1,p2)+panel("Окремий реєстр ресурсних сигналів","Умовне дискування · довідник R2; не включено в історичний розрив",tab+note("Умовна економія = (дизель × ціна + оплата) × площа. Немає підтвердження, що саме цей прохід був зайвий. Не сумуємо всі альтернативи як доведений збиток.")+bt05("Перейти до обробітку 04",'data-tech05="tillage"'))
}
function block7_05(sc){
let a=sc.f.filter(f=>["DEMO_acidity","DEMO_K"].includes(mkey05(f)));
let t=table(["Поле","Кандидат","Проба / дата","pH або K, мг/кг","K₂O внесено, кг/га","Дія","Умовні витрати, грн","Статус"],a.map(f=>{let h=H.get(f.season_id),n=nutrient34(h),ac=byFindingAction05.get(f.id),s=f.source_refs.map(id=>D.soil.find(x=>x.id===id)).find(Boolean),v=mkey05(f)==="DEMO_K"?s?.K?.value:s?.pH?.value;return [gapBtn05(h.id),findBtn05(f.id,meta05(f)[0]),s?E(s.id+" · "+s.date):"—",N(v,2),N(n.known?.K2O,1)+(n.known&&!n.complete?" частк.":""),ac?actionBtn05(ac.id,ac.title):"—",N(ac?.cost_uah),E(FIN05[ac?.financial_status]??"Не оцінено")]}));
let k=kpis(kpi("Кислотність",a.filter(f=>mkey05(f)==="DEMO_acidity").length+"","знахідок R2"),kpi("Калій",a.filter(f=>mkey05(f)==="DEMO_K").length+"","знахідок R2"),kpi("Доведена потреба","—","не надана у R2"),kpi("Остаточна норма","—","не призначаємо"));
return panel("Виправні обмеження","Кандидати на оцінку, не доведений дефіцит ресурсів",k+t+note("Показуємо пробу саме з джерельного finding. Стан ґрунту ≠ норма внесення ≠ засвоєння. Перевірити метод, дату, культуру, повноту програми і незалежний відгук.")+insight("Вапнування — окремий агрономічний захід","Необхідність визначається агрономічно; показуємо вартість і бюджет. Період окупності не застосовується.",true))
}
function block8_05(sc){
let a=chosen05(sc),g=agg05(a),b=a.filter(x=>x.unattributed_t>0).sort((x,y)=>(y.unattributed_uah??-1)-(x.unattributed_uah??-1)),q=sc.q,missing=sc.rs.filter(h=>!sc.l.some(g=>g.season_id===h.id));
let top=bars(b.slice(0,10).map(x=>[gapBtn05(x.season_id,x.field_id),x.unattributed_uah,N(x.unattributed_uah/1000)+" тис. грн","#9ba59a"]));
let tab=table(["Поле","Культура","га","Розрив, грн","Умовно включено","Залишок, грн","Питання"],b.map(x=>{let z=q.find(z=>z.season_id===x.season_id);return [gapBtn05(x.season_id),cname(x.crop),N(x.area_ha),N(x.gap_uah),N(x.attributed_uah),N(x.unattributed_uah),E(z?qText05(z.missing):"Немає Q-запису")]}));
let c=group(q.flatMap(x=>x.missing.map(k=>({x,k}))),x=>x.k).map(([k,v])=>[Q05[k]??k,uniq(v.map(x=>x.x.season_id)).length]).sort((a,b)=>b[1]-a[1]);
let qs=table(["Поле","Чого бракує","Пріоритет","Джерело"],q.map(x=>[gapBtn05(x.season_id),E(qText05(x.missing)),x.priority==="clarify_before_expensive_change"?"До дорогого втручання":"Переглянути",E(x.source_refs.join(", "))]));
let p1=panel("Непояснений залишок",SRC05[state.source05],kpis(kpi("Залишок",million05(g.unattributed_uah),N(g.unattributed_t,2)+" т"),kpi("Частка",g.gap_uah>0?N(100*g.unattributed_uah/g.gap_uah,1)+"%":"—","від вибраного розриву"))+mapGap05(sc.rs,a,"unknown"));
let p2=panel("Масштаб невідомих причин","Топ-10 за залишком, не пріоритет витрати",top+note("Розмір залишку — не обіцянка повернути гроші. Пріоритет довивчення визначає цінність знання для конкретного рішення."));
let p3=panel("Покриття відкритими питаннями","Кількість унікальних адрес з відповідним пропуском",bars(c.map(([k,n])=>[E(k),n,n+" полів","#9da989"]),sc.rs.length)+note("Одна адреса може мати кілька пропусків, їх не додаємо."));
let p4=panel("Без бази розриву","Не нуль і не відсутність проблеми",kpis(kpi("Без ledger",missing.length+"",N(area(missing))+" га"))+table(["Поле","Культура","Стан"],missing.map(h=>[gapBtn05(h.id),cname(h.crop),seen34(h)?"Немає придатної медіани":"Немає придатного урожайного джерела"])));
return grid(p1,p2)+panel("Поля з непоясненим розривом","Ті самі джерела й знаменники",tab)+grid(p3,p4)+panel("Реєстр Q","Питання довивчення окремо від грошей",qs+note("Для 2021–25 R2 не сформував Q. Порожній реєстр не означає, що даних достатньо."))
}
function block9_05(sc){
let a=sc.a.filter(x=>state.action05==="all"||x.strategy===state.action05);
let ctl=controls(ctrl34("action05","Стратегія",[["all","Усі"],...Object.entries(STR05)],state.action05));
let t=table(["Поле","Кандидат","Стратегія","Напрям","га","Δ т/га","Δ виручка, грн","Вкладення","Економія","Δ після витрат","Статус"],a.map(x=>{let f=byFinding05.get(x.finding_id);return [gapBtn05(f.season_id),actionBtn05(x.id,x.title),STR05[x.strategy]??x.strategy,dir34[x.direction]??x.direction,N(x.area_ha),x.delta_yield_t_ha==null?"—":S(x.delta_yield_t_ha,2),N(x.delta_revenue_uah),N(x.cost_uah),N(x.savings_uah),x.net_change_uah==null?"—":S(x.net_change_uah,0),E(FIN05[x.financial_status]??"Позитивна історія; ефект невідомий")]}));
let packages=state.year===2026?D.scenarios??[]:[],ids=new Set(sc.a.map(a=>a.id)),cards=[];
for(let x of packages){
let title=x.id==="BASE"?"База":x.id==="SELECTIVE"?"Вибірковий":"Ширший";
let k=kpis(kpi("Маржинальний контраст",x.net_change_uah==null?"—":S(x.net_change_uah/1000,1)+" тис. грн","не фактичний прибуток"));
let v=table(["Показник","грн"],[["Зміна виручки",N(x.revenue_uah)],["Економія",N(x.savings_uah)],["Вкладення",N(x.cost_uah)],["Δ після відомих витрат",N(x.net_change_uah)]]);
let l=detail("Дії пакета",x.action_ids.length?x.action_ids.map(id=>actionBtn05(id,byAction05.get(id)?.field_id+" · "+(byAction05.get(id)?.title??id))).join("<br>"):"Без змін");
cards.push(panel(title,"Усе господарство · R2 · ціни 2026",k+v+note(`${x.field_ids.length} полів; ${x.action_ids.filter(id=>ids.has(id)).length} дій у поточному зрізі. Пакет не перераховано фільтром.`)+l));
}
let p1=panel("Кандидати дій","Інший часовий контур; не повернення минулого недобору",ctl+t+note("Кожен рядок — окрема альтернатива. Невідомі компоненти не нулі; не сумуємо всі кандидатні дії. Вапнування — лише агрономічна потреба та вартість."));
let p2=panel("Порівняння пакетів R2","Одна альтернатива на поле в межах пакета; пакети не додаємо",cards.length?grid(...cards):empty("Сценарії R2 сформовано тільки на базі 2026."));
return p1+p2+insight("Майбутня економіка не є історичною діагностикою","Зміни урожаю в пакетах задані для сценарію тієї самої культури, не прогноз SkyCore. Остаточні рішення, сумісність ефектів, пріоритети та бюджет — у 08–09.",true)
}
function gapDrawer05(id){
let h=H.get(id);if(!h)return;
let g=byLedger05.get(id),f=F.get(h.field_id),fs=find34.filter(x=>x.season_id===id),q=questions34.find(x=>x.season_id===id),past=own(h);
let body=[tag("DEMO · Діагностика поля-сезону"),`<h2>${E(id)} · ${cname(h.crop)}</h2><p>${E(f.farm)} · ${f.zone} · ${N(h.area_ha)} га</p>`];
if(g){let k=kpis(kpi("Врожай",N(g.yield_t_ha,3)+" т/га",SRC05[g.source]),kpi("Медіана",N(g.reference_t_ha,3)+" т/га","n="+g.n),kpi("Розрив",N(g.gap_t,3)+" т",money05(g.gap_uah)),kpi("Ціна",money05(g.price_uah_t),"грн/т DEMO"));body.push(panel("Розрив і база",E(g.id),k+balance05([g])+note("Знакове відхилення "+S(g.signed_diff_t_ha,3)+" т/га. Власна медіана попередніх років тієї самої культури "+N(past.v,2)+" (n="+past.n+") — окремо.")))}
else body.push(empty("Немає придатної бази розриву — число невідоме."));
let hist=ledger05.filter(x=>x.field_id===h.field_id&&x.year<=h.harvest_year);
body.push(panel("Історія", "Джерела окремо",table(["Рік","Культура","Джерело","Δ т/га","Розрив, грн"],hist.map(x=>[x.year,cname(x.crop),SRC05[x.source],S(x.signed_diff_t_ha,3),N(x.gap_uah)]))));
body.push(panel("Пов’язані знахідки","Адреси гіпотез та спостережень",table(["Знахідка","Статус","Умовні грн"],fs.map(f=>[findBtn05(f.id,f.title),kind05(f),N(f.economics?.uah)]))));
if(q)body.push(panel("Відкриті питання","Q",E(qText05(q.missing))));
body.push(controls(bt05("Первинний паспорт",`data-season34="${id}"`),bt05("Технологія поля",`data-open-tech34="${id}"`)));
showDrawer(body.join(""))
}
function fact05(ref,h){
let s=D.soil.find(x=>x.id===ref);if(s)return ["Проба",E(ref),E(`${s.date}, ${s.zone_id??"поле"}, ${s.depth_cm?.join("–")??"—"} см; pH ${N(s.pH?.value,2)} (${s.pH?.method??"—"}); K ${N(s.K?.value,1)} ${s.K?.unit??""} (${s.K?.method??"—"}); P ${N(s.P?.value,1)}`)];
let x=H.get(ref);if(x)return ["Поле-сезон",E(ref),E(`${cname(x.crop)} · урожай ${N(x.harvest?.yield_t_ha,2)} т/га · індекс ${N(index34(x),3)}`)];
let f=F.get(ref);if(f)return ["Поле",E(ref),E(`${tex[f.texture]??"невідомо"}; схил ${N(f.slope_pct,1)}%; ${f.zone}; ${N(f.area_ha)} га`)];
let o=ops(h).find(x=>x.id===ref);if(o)return ["Операція",E(ref),E(`${kindText34[o.kind]??o.kind}; ${fmtDate(o.date)}; ${o.machine??"—"}; ${o.seeds_ha!=null?N(o.seeds_ha)+" насінин/га; ":""}${(o.materials??[]).map(m=>`${products34[m.product]?.name??m.product} ${N(m.quantity,2)} ${m.unit}`).join("; ")}`)];
if(ref.startsWith("WEATHER-")){let [_,z,y]=ref.split("-"),v=stats(z,dt(+y,6),dt(+y,8,31));return ["Погода",E(ref),E(`${z}, 01.06–31.08: ${N(v.rain,1)} мм, ${N(v.temp,1)} °C; не вимір ґрунтової води.`)]}
return ["Джерело",E(ref),"Доступний лише ID."]
}
function findingDrawer05(id){
let f=byFinding05.get(id);if(!f)return;
let h=H.get(f.season_id),g=byLedger05.get(f.season_id),a=byFindingAction05.get(id),m=meta05(f),e=f.economics??{},x=exposure(h,"critical"),p=F.get(h.field_id),n=nutrient34(h),other=find34.filter(z=>z.season_id===f.season_id&&z.id!==f.id&&!pos05(z)),r=e.range_t;
let body=[tag("DEMO · Розбір механізму"),`<h2>${E(f.title)}</h2><p>${gapBtn05(h.id)} · ${cname(h.crop)} · ${N(h.area_ha)} га · ${kind05(f)}</p>`];
body.push(panel("1 · Спостереження","Джерела саме цього finding",table(["Тип","ID","Факт"],(f.source_refs??[]).map(ref=>fact05(ref,h)))+note("Проба може бути недоступною на дату рішення; не підміняємо знання на той момент ретроспективою.")));
let ct=table(["Контекст","Факт"],[["Текстура / схил",E(tex[p.texture]??"невідомо")+" / "+N(p.slope_pct,1)+"%"],["Культура / попередник",cname(h.crop)+" / "+cname(h.previous_crop)],["Генетика / висів",E(h.sowing?.genotype??"—")+" / "+N(h.sowing?.seeds_ha)],["Сівба",E(fmtDate(h.sowing?.date))],["Критичне вікно",N(x?.rain,1)+" мм · "+N(x?.dry)+" діб сухої серії, модельне"],["K₂O",N(n.known?.K2O,1)+" кг/га · "+(n.complete?"повна записана":n.known?"часткова":"невідомо")],["Урожай із запису",N(h.harvest?.yield_t_ha,2)+" т/га"]]);
body.push(panel("2 · Механізм і контекст",E(m[1]),insight(E(m[0]),E(m[3]))+ct));
body.push(panel("3 · Докази та альтернативи",kind05(f),`<p>${E(f.evidence??"Історичні спостереження R2")}</p><p>${E(m[4])}</p><p>Альтернативи R2: ${E(f.alternatives?.join(", ")??"не встановлено")}</p>`+insight("Межа доказу",noProof05,true)));
let physical=inc05(f)?kpis(kpi("Умовний центр",N(e.t,3)+" т",N(e.t/h.area_ha,3)+" т/га"),kpi("Діапазон",r?r.map(v=>N(v,3)).join("–")+" т":"—","задано R2"),kpi("Умовна сума",money05(e.uah),N(e.uah/h.area_ha)+" грн/га"),kpi("Ціна",money05(g?.price_uah_t),"грн/т"))+note("Діапазон грн: "+(r&&g?.price_uah_t!=null?r.map(v=>N(v*g.price_uah_t)).join("–")+" грн":"—")):empty(pos05(f)?"Історична перевага не монетизована як доведена прибавка.":"Причинний ефект не оцінено; невідомо ≠ нуль.");
body.push(panel("4 · Фізичний і грошовий наслідок","Лише збережена оцінка R2",physical));
let pool=note(`Ledger: ${E(g?.id??"—")} · пул: ${E(f.overlap_id??"не задано")} · включено: ${inc05(f)?"так, умовно":"ні"}.`);
if(g)pool+=balance05([g]);
pool+=table(["Інші кандидати","Статус"],other.map(z=>[findBtn05(z.id,z.title),kind05(z)]));
body.push(panel("5 · Спільний пул","Включена частка не є сумою всіх пояснень",pool));
body.push(panel("6 · На що можемо вплинути","Напрям уваги, не готовий рецепт",`<p>${E(m[2])} · ${E(f.directions.map(k=>dir34[k]??k).join(", "))}</p>`+(a?actionBtn05(a.id,a.title):note("Кандидат не сформовано"))));
body.push(panel("7 · Що перевірити","Контрольні точки",`<p>${E(m[5])}</p>`+controls(bt05("Дослідити в 03",`data-lab05="${m[6]}"`),bt05("Операції 04",`data-open-tech34="${h.id}"`))));
showDrawer(body.join(""))
}
function actionDrawer05(id){
let a=byAction05.get(id);if(!a)return;let f=byFinding05.get(a.finding_id),h=H.get(f.season_id),p=prices34.get(h.harvest_year);
let param=a.parameter_demo?Object.entries(a.parameter_demo).map(([k,v])=>({rate_t_ha:"Умовна норма матеріалу, т/га",increment_kg_ha:"Умовний додаток матеріалу, кг/га",change_seeds_ha:"Умовна зміна насінин/га"}[k]??k)+": "+N(v,2)).join("; "):"Не визначено";
let body=[tag("DEMO · Кандидат майбутньої дії"),`<h2>${E(a.title)}</h2><p>${gapBtn05(h.id)} · ${cname(h.crop)} · ${N(a.area_ha)} га</p>`];
body.push(panel("Підстава",STR05[a.strategy]??a.strategy,findBtn05(f.id,f.title)+`<p>${E(a.condition??"Перевірити переносимість")}</p>`+note("Параметри: "+E(param)+" · сценарні, не призначення.")));
let t=table(["Показник","Число"],[["Δ урожаю, т/га",a.delta_yield_t_ha==null?"—":S(a.delta_yield_t_ha,2)],["Ціна культури, грн/т",N(p?.crop_uah_t?.[h.crop])],["Δ виручки",money05(a.delta_revenue_uah)],["Вкладення",money05(a.cost_uah)],["Можлива економія",money05(a.savings_uah)],["Δ після відомих витрат",a.net_change_uah==null?"—":S(a.net_change_uah,0)+" грн"]]);
let msg=a.financial_status==="DEMO_cost_only_no_payback"?insight("Вапнування","Агрономічна потреба й бюджет; період окупності не застосовується.",true):insight("Межа","Ефект сценарний, не прогноз; невідомі складові не нулі. Не додаємо перекривні кандидати.",true);
body.push(panel("Окрема економіка майбутньої дії",E(FIN05[a.financial_status]??"Ефект не оцінено"),t+msg));
showDrawer(body.join(""))
}
function page05(){
let sc=scope05(),ob=agg05(sc.l.filter(g=>g.source==="DEMO_observed")),mo=agg05(sc.l.filter(g=>g.source==="DEMO_modeled"));
let a=[hero("05 · Причинно-економічна діагностика","Причини, обмеження та втрати","Від розриву до пояснення, від пояснення до адресних можливостей. Діагностика минулого та оцінка майбутніх змін не є одним числом.","<strong>Розрив ≠ доведена втрата.</strong><p>Умовні DEMO частки показують форму звіту, не результати SkyCore.</p>")];
a.push(kpis(kpi("Спостережений розрив",million05(ob.gap_uah),`${ob.n} полів · ${N(ob.area)} га`),kpi("Умовно віднесено R2",million05(ob.attributed_uah),`${ob.gap_uah>0?N(100*ob.attributed_uah/ob.gap_uah,1)+"%":"—"} спостереженого розриву`),kpi("Непояснений залишок",million05(ob.unattributed_uah),`${ob.gap_uah>0?N(100*ob.unattributed_uah/ob.gap_uah,1)+"%":"—"} спостереженого розриву`),kpi("Модельний розрив · окремо",million05(mo.gap_uah),`${mo.n} полів · ${N(mo.area)} га`)));
a.push(insight("Головне для власника",`${sc.f.filter(f=>!pos05(f)).length} діагностичних знахідок і ${sc.f.filter(pos05).length} позитивних історичних спостережень. Масштаб розриву, серйозність, доказовість, поширеність та можливість дії — різні характеристики.`));
a.push(controls(bt05("Механізми ↓",'data-scroll="054"'),bt05("Відкриті питання ↓",'data-scroll="058"'),bt05("Майбутні можливості ↓",'data-scroll="059"')));
let blocks=[["05.1","Розмір розриву","Орієнтир, фізична величина, гроші, джерело",block1_05],["05.2","Розрив по полях","Ранжування за різними критеріями",block2_05],["05.3","Що пояснено","Сумісний розклад і непояснений залишок",block3_05],["05.4","Причини й обмеження","Реєстр механізмів, підстав та адрес",block4_05],["05.5","Взаємодії","Контексти, перетини, спільні пули",block5_05],["05.6","Ресурсні втрати та надлишок","Відомі витрати, умовна економія, доказ",block6_05],["05.7","Недостатні вкладення","Кандидати корекції та межі",block7_05],["05.8","Пояснене / непояснене","Залишок, покриття, питання",block8_05],["05.9","Майбутні можливості","Окремі сценарії дій",block9_05]];
for(let [id,l,d,fn] of blocks)a.push(section(id,l,d,fn(sc)));
a.push(detail("Методика та статус чисел",note("Єдине джерело історичного розриву та розкладу — ledger partial-results.json. Підсумовуємо рядки того самого джерела. Медіана культури-року; власний рівень окремо. Модель не вимір. Невідоме не нуль. Умовна атрибуція сценарна, максимум одна частка на overlap pool. Діапазони конкретних оцінок не сумуються. Відомі витрати, можливі економія та майбутній ефект не є історичною втратою. Не розраховуємо нові причинні коефіцієнти. Повної собівартості, доведених причинних втрат та затверджених норм немає."))+src());
return a.join("")
}
function export05(){let a=chosen05(scope05()),cols0=["season_id","crop","year","source","area_ha","reference","n","reference_t_ha","yield_t_ha","signed_diff_t_ha","gap_t_ha","gap_t","price_uah_t","gap_uah","attributed_t","attributed_uah","unattributed_t","unattributed_uah"],out=[cols0.concat("status"),...a.map(g=>cols0.map(k=>g[k]??"").concat("DEMO_ONLY"))],u=win.URL.createObjectURL(new Blob(["\ufeff"+out.map(x=>x.join(";")).join("\r\n")],{type:"text/csv;charset=utf-8"})),l=doc.createElement("a");l.href=u;l.download="FieldFactor_DEMO_05_"+state.year+"_"+state.source05+".csv";l.click();win.URL.revokeObjectURL(u)}
doc.addEventListener("change",e=>{let k=e.target.id;if(!["source05","map05","rank05","filter05","mech05","severity05","sort05","direction05","interaction05","action05","unit05"].includes(k))return;state[k]=e.target.value;render()});
doc.addEventListener("click",e=>{let b=e.target.closest?.("[data-gap05],[data-finding05],[data-action05],[data-source05],[data-mech05],[data-lab05],[data-tech05],[data-export05]");if(!b)return;let d=b.dataset;if(d.gap05)gapDrawer05(d.gap05);else if(d.finding05)findingDrawer05(d.finding05);else if(d.action05)actionDrawer05(d.action05);else if(d.source05){state.source05=d.source05;render();$("s051")?.scrollIntoView({behavior:"smooth"})}else if(d.mech05){state.mech05=d.mech05;state.filter05="all";render();$("s054")?.scrollIntoView({behavior:"smooth"})}else if(d.lab05){close();preset34(d.lab05,true)}else if(d.tech05){close();page("04");$("s047")?.scrollIntoView({behavior:"smooth"})}else if(d.export05)export05()});
doc.addEventListener("keydown",e=>{if((e.key==="Enter"||e.key===" ")&&e.target.tagName!=="BUTTON"&&e.target.dataset?.gap05){e.preventDefault();gapDrawer05(e.target.dataset.gap05)}});

