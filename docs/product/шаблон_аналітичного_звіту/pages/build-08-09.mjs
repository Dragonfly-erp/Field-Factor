// Rebuild only the integrated copy 08–09. Run node build-08-09.mjs in pages/.
import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
const input=name=>readFileSync(fileURLToPath(new URL(name,import.meta.url)),'utf8');
function build89(old,source,CSS){
let html=old;
function rep(a,b){if(!html.includes(a))throw Error("Missing integration anchor: "+a.slice(0,140));html=html.replace(a,()=>b)}
rep("</style></head>",CSS+"</style></head>");
rep('<button id="p7" data-page="07"><b>07</b> · Зональне управління</button>','<button id="p7" data-page="07"><b>07</b> · Зональне управління</button><button id="p8" data-page="08"><b>08</b> · Пріоритети та можливості</button><button id="p9" data-page="09"><b>09</b> · Стратегія бюджету та планування</button>');
rep('<button class="btn" data-page="07">07 · Зональність</button>','<button class="btn" data-page="07">07 · Зональність</button><button class="btn" data-page="08">08 · Пріоритети</button><button class="btn" data-page="09">09 · Стратегія</button>');
rep("Еталонний макет · R3 / 06–07","Еталонний макет · R3 / 08–09");
rep("R3 · 01–04 погоджені · 05 підготовлено · 06–07 на погодження","R3 · 01–04, 06–07 погоджені · 05 підготовлено · 08–09 на погодження");
const ctx="D,doc,win,state,E,N,S,sum,avg,group,area,pct,uniq,years,codes,cname,F,H,R,P,types,cols,tag,note,empty,sel,controls,panel,grid,section,insight,detail,kpi,kpis,hero,sw,table,bars,graph,rows,src,showDrawer,close,render,page,byLedger05,byFinding05,byAction05,kind05,qText05,dir34,STR05,FIN05,meta05,inc05,pos05,b34,findBtn05,actionBtn05,gapBtn05,agg05,cost34,nutrient34,weather34,dateClass34,ops,mapGap05,fmtDate,beforeSoil34,exposure";
rep('const nav={"01":',source+`\nconst extension89=init89({${ctx}});\nconst page08=extension89.page08,page09=extension89.page09;\nconst nav={"01":`);
rep('"07":extension67.zlabels};','"07":extension67.zlabels,"08":extension89.labels,"09":extension89.blabels};');
rep('$("p7").className=state.page==="07"?"active":"";', '$("p7").className=state.page==="07"?"active":"";$("p8").className=state.page==="08"?"active":"";$("p9").className=state.page==="09"?"active":"";');
rep('"06":page06,"07":page07})[state.page]()','"06":page06,"07":page07,"08":page08,"09":page09})[state.page]()');
rep('"07":"Зональне управління"})[state.page]','"07":"Зональне управління","08":"Пріоритети та можливості","09":"Стратегія бюджету та планування"})[state.page]');
rep('reset34();reset05();extension67.reset();render()', 'reset34();reset05();extension67.reset();extension89.reset();render()');
rep('["#01","#02","#03","#04","#05","#06","#07"].includes(win.location.hash)?win.location.hash.slice(1):"06"', '["#01","#02","#03","#04","#05","#06","#07","#08","#09"].includes(win.location.hash)?win.location.hash.slice(1):"08"');
rep('return {extension67,page06,page07,state,render,', 'return {extension89,page08,page09,extension67,page06,page07,state,render,');
let a=html.indexOf("function actionDrawer05(id)"),b=html.indexOf("function page05()",a);if(a<0||b<0)throw Error("action drawer anchor");
let segment=html.slice(a,b);
const tail='showDrawer(body.join(""))';if(!segment.includes(tail))throw Error("action drawer tail");
segment=segment.replace(tail,()=>`showDrawer(body.join("")+controls(\`<button class="btn primary" data-op89="\${E(a.id)}">Картка можливості 08 →</button>\`,\`<button class="btn" data-field89="\${E(h.field_id)}" data-year89="\${h.harvest_year}">Управління полем →</button>\`))`);
html=html.slice(0,a)+segment+html.slice(b);
return html;
}
const CSS="\n/* 08–09 · continuation of the approved report */\n.ff89-cardhead{display:flex;justify-content:space-between;align-items:center;gap:16px;flex-wrap:wrap;background:#e8eee2;border:1px solid #d0dfc9;border-radius:10px;padding:18px 20px;margin:10px 0 14px}.ff89-cardhead h2{font-size:23px;line-height:1.22;margin:8px 0 4px}.ff89-cardhead p{margin:4px 0;color:var(--muted)}.ff89-cardhead>div:last-child{display:flex;gap:8px;flex-wrap:wrap}.ff89-brief{background:#f7f8f3;border:1px solid var(--line);border-radius:9px;padding:12px 14px}.ff89-brief strong{font-size:13px}.ff89-brief p{font-size:12px;color:var(--muted);margin:5px 0}.ff67-filter select{min-width:100px}.ff67-filter input[type=number]{width:155px}.section:has(.ff89-cardhead) .kpi{overflow-wrap:anywhere}@media(max-width:700px){.ff89-cardhead{padding:14px}.ff89-cardhead h2{font-size:20px}.ff67-filter input[type=number]{width:100%}}@media print{.ff89-cardhead,.ff89-brief{break-inside:avoid;print-color-adjust:exact;-webkit-print-color-adjust:exact}}\n";
writeFileSync(fileURLToPath(new URL('08-09.html',import.meta.url)),build89(input('06-07.html'),input('r3-08-09.js'),CSS),'utf8');
