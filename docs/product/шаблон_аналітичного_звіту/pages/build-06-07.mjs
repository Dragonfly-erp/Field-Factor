// Rebuild the integrated copy. No external packages. Run node build-06-07.mjs in pages/.
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
const input = name => readFileSync(fileURLToPath(new URL(name, import.meta.url)), "utf8");
function build67(old,source,CSS){
let html=old;
function rep(a,b){if(!html.includes(a))throw Error("anchor missing "+a.slice(0,120));html=html.replace(a,()=>b)}
rep("</style></head>",CSS+"</style></head>");
rep('<button id="p5" data-page="05"><b>05</b> · Причини, обмеження та втрати</button>','<button id="p5" data-page="05"><b>05</b> · Причини, обмеження та втрати</button><button id="p6" data-page="06"><b>06</b> · Фактор поля</button><button id="p7" data-page="07"><b>07</b> · Зональне управління</button>');
rep('<button class="btn" data-page="05">05 · Причини та втрати</button>','<button class="btn" data-page="05">05 · Причини та втрати</button><button class="btn" data-page="06">06 · Фактор поля</button><button class="btn" data-page="07">07 · Зональність</button>');
rep("Еталонний макет · R3 / 05","Еталонний макет · R3 / 06–07");
rep("R3 · 01–04 погоджені · 05 на погодження","R3 · 01–04 погоджені · 05 підготовлено · 06–07 на погодження");
const ctx=`D,doc,win,state,E,N,S,sum,avg,group,area,pct,uniq,years,codes,cname,F,H,R,P,tex,types,cols,tag,note,empty,sel,controls,panel,grid,section,insight,detail,kpi,kpis,hero,sw,table,bars,graph,rows,latest,sv,fmtDate,own,beforeSoil34,soil34,nutrient34,cost34,weather34,exposure,dateClass34,opTable,satPlot,src,showDrawer,close,render,page,byLedger05,kind05,qText05,dir34,mapNames34,status34,b34,findBtn05,actionBtn05,gapBtn05,agg05`;
rep('const nav={"01":',source+`\nconst extension67=init67({${ctx}});\nconst page06=extension67.page06,page07=extension67.page07;\nconst nav={"01":`);
rep('"Непояснене","Майбутні можливості"]};','"Непояснене","Майбутні можливості"],"06":extension67.labels,"07":extension67.zlabels};');
rep('$("p5").className=state.page==="05"?"active":"";','$("p5").className=state.page==="05"?"active":"";$("p6").className=state.page==="06"?"active":"";$("p7").className=state.page==="07"?"active":"";');
rep('"04":page04,"05":page05})[state.page]()','"04":page04,"05":page05,"06":page06,"07":page07})[state.page]()');
rep('"05":"Причини, обмеження та втрати"})[state.page]','"05":"Причини, обмеження та втрати","06":"Фактор поля","07":"Зональне управління"})[state.page]');
rep('reset34();reset05();render()','reset34();reset05();extension67.reset();render()');
rep('["#01","#02","#03","#04","#05"].includes(win.location.hash)?win.location.hash.slice(1):"05"','["#01","#02","#03","#04","#05","#06","#07"].includes(win.location.hash)?win.location.hash.slice(1):"06"');
rep('return {state,render,page01,page02,page03,page04,','return {extension67,page06,page07,state,render,page01,page02,page03,page04,');
const link=(id,y)=>'`<div class="controls"><button class="btn" data-jump67="${'+id+'}" data-year67="${'+y+'}" data-target67="06">Повний паспорт 06 →</button><button class="btn" data-jump67="${'+id+'}" data-year67="${'+y+'}" data-target67="07">Зональність 07 →</button></div>`';
function replaceInFunction(start,end,oldTail,newTail){let a=html.indexOf(start),b=html.indexOf(end,a+start.length);if(a<0||b<0)throw Error(start+" or end missing");let s=html.slice(a,b);if(!s.includes(oldTail))throw Error("tail "+start);html=html.slice(0,a)+s.replace(oldTail,()=>newTail)+html.slice(b)}
replaceInFunction("function fieldDrawer(id)","function ","showDrawer(b)",`showDrawer(b+${link("id","state.year")})`);
replaceInFunction("function seasonDrawer34(id)","function ","showDrawer(body)",`showDrawer(body+${link("h.field_id","h.harvest_year")})`);
replaceInFunction("function gapDrawer05(id)","function fact05",'showDrawer(body.join(""))',`showDrawer(body.join("")+${link("h.field_id","h.harvest_year")})`);
return html;
}
const CSS="\n.ff67-type{display:inline-flex;gap:5px;align-items:center;white-space:nowrap;font-size:11px}.ff67-type i{width:9px;height:9px;border-radius:50%;display:inline-block}.ff67-filter{display:flex;flex-direction:column;gap:3px;font-size:10px;letter-spacing:.25px;color:var(--muted);font-weight:700}.ff67-filter input{padding:7px 9px;background:#f7f8f3;border:1px solid #ccd7c8;border-radius:6px;color:var(--ink);font:12px system-ui;min-height:34px;max-width:100%}.ff67-profilehead{display:flex;justify-content:space-between;gap:15px;align-items:center;background:#e9f0e4;border:1px solid #d0dec8;padding:18px;border-radius:10px;margin-bottom:13px}.ff67-profilehead h2{margin:6px 0 1px;font-size:24px;letter-spacing:-.4px}.ff67-profilehead p{margin:4px 0}.ff67-linked{background:#e4efdf;padding:3px 6px;border-radius:4px;color:#3e6948}.ff67-unknown{color:#7b867d;background:#edf0eb;padding:3px 6px;border-radius:4px}.ff67-zmap{max-width:425px;margin:auto}.ff67-type+input{vertical-align:middle}.panel input[type=checkbox]{accent-color:#527b56;cursor:pointer;margin-left:5px}.panel:has(.ff67-zmap){overflow:hidden}@media(max-width:700px){.ff67-profilehead{display:block}.ff67-profilehead>div+div{margin-top:10px}.ff67-filter{flex:1;min-width:120px}}@media print{.ff67-profilehead,.ff67-zmap{break-inside:avoid;print-color-adjust:exact;-webkit-print-color-adjust:exact}}\n";
writeFileSync(fileURLToPath(new URL("06-07.html", import.meta.url)), build67(input("05.html"),input("r3-06-07.js"),CSS),"utf8");
