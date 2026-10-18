'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const c={window:{addEventListener(){}},location:{search:''},sessionStorage:{getItem(){return null;}},URLSearchParams,
  Ф04:{профілі:{}},С:{дані:{екрани:{'погода-деталі':{культури:[{назва:'Пшениця озима',ризики:[
    {рік:2025,опади_мм:123.4,дефіцит_мм:null,діб_спеки:0,поріг_спеки_C:30},
    {рік:2026,опади_мм:null,дефіцит_мм:null,діб_спеки:null,поріг_спеки_C:30}]}]}}}}};
vm.createContext(c);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,факториДетально};'),c);
const ui=c.window.Фактор03,s=ui.state;
s.field='demo';s.factorSeason=2025;s.factorCrop='Пшениця озима';
const p={сезони:[{рік:2025,культура:'Пшениця озима'},{рік:2026,культура:'Пшениця озима'}]};
const render=()=>ui.факториДетально({н:'demo'},p);
let html=render();
assert(html.includes('123,4 мм'),'read the actual report API shape');
assert(html.includes('Немає даних'),'null deficit remains unavailable');
assert(!html.includes('Водний дисбаланс</span><strong>0'),'null is not zero');
assert(html.includes('діб спеки')||html.includes('Діб спеки'));
assert(!html.includes('<circle'),'missing deficit has no zero dot');
s.factorSeason=2026;
html=render();
assert(!html.includes('Опади у критичне вікно</span><strong>0'));
assert(!html.includes('Виділено 2026'),'absent reference metrics cannot be highlighted');
const phase={phase:{from:[5,2],to:[6,24],confidence:'LOW'},actual_precipitation_mm:150.3,
  class:null,why:'Клас не стійкий між наявними періодами або історії замало'};
s.screen03={fieldId:'demo',status:'ready',payload:{seasons:[
  {season:2026,crop:'Пшениця озима',directions:[{direction_key:'hybrid',component_assessments:{rate_expert_response:{matrix_context:{phase_weather:phase}}}}]}]}};
html=render();
assert(html.includes('150,3 мм'),'available field phase reaches the weather card');
assert(html.includes('2.5–24.6'));
assert(html.includes('Модельований погодний ряд для поля'));
assert(html.includes('це не вимір дати цвітіння чи мікроклімату'));
assert(html.includes('Клас не стійкий'));
assert(!html.includes('150,3 мм</strong></div><div><span>Водний дисбаланс'),'different sources must stay distinct');
s.factorCrop='Соя';html=render();assert(!html.includes('150,3 мм'),'never borrow same-year other-crop phase');
s.factorCrop='Пшениця озима';s.factorSeason=2024;html=render();assert(!html.includes('150,3 мм'),'never borrow another year');
s.factorSeason=2026;phase.actual_precipitation_mm=0;html=render();assert(html.includes('0,0 мм'),'real zero is retained');
phase.why='<script>x</script>';html=render();assert(!html.includes('<script>'));assert(html.includes('&lt;script&gt;'));
console.log('PASS: report route, exact field/crop/year phase, missing values, real zero and safe labels');
