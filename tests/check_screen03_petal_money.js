'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const groups=source.indexOf('  const decisionGroups = [');
const endGroups=source.indexOf('\n  ];',groups);
const start=source.indexOf('  const screen03Labels = {');
const end=source.indexOf('  function screen03DecisionGraph() {',start);
const c={Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,
 esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])),
 num:(v,d=0)=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:d})};
vm.createContext(c);vm.runInContext(source.slice(groups,endGroups+5),c);vm.runInContext(source.slice(start,end),c);
vm.runInContext('globalThis.render=d1PetalMoneyMarkup',c);
const money=value=>({signed_uah_per_ha:value,money_withheld_because:null});
const e={owner_matrix_version:'v2',past_assessment:{state:'OWNER_LOW_RESPONSE_ESTIMATED'},
 future_assessment:{state:'OWNER_LOW_RESPONSE_ESTIMATED'},future_yield_baseline:{yield_t_ha:6},
 past_money_valuation:money('-215.17'),future_money_valuation:money('225.66')};
const render=x=>c.render({direction_key:'hybrid',component_assessments:{rate_expert_response:x,
 genotype_bipolar_2x2:{past:{signed_uah_per_ha:999999}},seed_resource_loss:{loss_uah_ha:888888}}});
let html=render(e);
for(const text of ['Завершені сезони:','Наступний сезон:','Норма висіву','-215,17','+225,66','Докладний розбір — праворуч'])assert(html.includes(text),text);
assert(!/\bLOW\b/.test(html)&&!html.includes('Модельна М1000'),'the petal must not expose internal model language');
assert(!html.includes('999999')&&!html.includes('888888'));
html=render({...e,seed_resource_loss:{loss_uah_ha:{min:1185,central:1185,max:1185}}});
assert(html.includes('Можлива перевитрата: <b>1 185 грн/га</b>'));
for(const value of [null,undefined,'','   ',false,true,NaN,Infinity]) {
 const absent=render({...e,past_money_valuation:money(value)});
 assert(absent.includes('Завершені сезони: <b>оцінки немає</b>'));
}
assert(render({...e,past_money_valuation:money('-0.17')}).includes('-0,17 грн/га'));
html=render({...e,past_money_valuation:money('0.00'),future_money_valuation:money(null)});
assert(html.includes('0 грн/га'));assert(!html.includes('-0 грн')&&!html.includes('+0 грн'));
assert(html.includes('Наступний сезон: <b>оцінки немає</b>'));
html=render({...e,past_money_valuation:{...money('-50'),money_withheld_because:'Ціна не перевірена'},
 future_money_valuation:money(null),future_assessment:{state:'NO_RECORDED_RATE'}});
assert(!html.includes('-50'));assert(html.includes('Грошову оцінку не розраховано'));
html=render({...e,past_money_valuation:{...money('-10'),money_withheld_because:'<script>bad</script>'}});
assert(!html.includes('<script>'));
assert.strictEqual(c.render({direction_key:'nutrition',component_assessments:{rate_expert_response:e}}),'');
const graph=source.slice(end,source.indexOf('  function groupedMoney(',end));
assert(graph.includes('factCountLabel(facts)'),'evidence count must be explained to the user');
console.log('PASS: D1 petal shows product-facing period labels, signed money, zero and missing values without internal model language');
