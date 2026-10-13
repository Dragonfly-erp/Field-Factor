'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const groups=source.indexOf('  const decisionGroups = [');
const groupsEnd=source.indexOf('\n  ];',groups);
const start=source.indexOf('  const screen03Labels = {');
const end=source.indexOf('  function screen03DecisionGraph() {',start);
assert(start>=0&&end>start);
const c={Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,
  esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])),
  num:(v,d=0)=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:d})};
vm.createContext(c);vm.runInContext(source.slice(groups,groupsEnd+5),c);
vm.runInContext(source.slice(start,end),c);
vm.runInContext('globalThis.render=d1ExpertMarkup;globalThis.cell=d1OriginCell;globalThis.scenarios=scenarioMarkup;globalThis.child=d1RateChildMarkup;globalThis.detail=apiDirectionDetail',c);
c.state={decisionChild:'Норма висіву'};
const e={owner_matrix_version:'2026-10-13-v2',recorded_rate:180,recorded_rate_basis:'SOWN_KG_PER_HA',
  count_input:{modelled:true,tsw_g:[40,45,55],values:[3272727,4000000,4500000]},
  past_assessment:{state:'AMBIGUOUS_MODEL_TSW',reference_low:4400000,reference_high:5100000},
  future_assessment:{state:'MATRIX_CONTEXT_UNRESOLVED'},matrix_context:{future_missing_reason:'Немає строку'}};
const render=x=>c.render({component_assessments:{rate_expert_response:x}});
let html=render(e);
assert(html.includes('Модельний вхід'));
assert(html.includes('Єдиного відсотка втрат немає'));
assert(!html.includes('Умовний недобір:'));
html=render({...e,count_input:{modelled:false},past_assessment:{state:'OWNER_LOW_RESPONSE_ESTIMATED',
  loss_percent:{min:0,central:4,max:10}},hypothetical_past_delta_t_ha:{min:0,central:.25,max:.667}});
assert(html.includes('0–10%'));
assert(html.includes('не доведена втрата'));
assert(html.includes('Майбутні тонни не визначено'));
html=render({...e,matrix_context:{future_missing_reason:'<script>unsafe</script>'}});
assert(!html.includes('<script>'));
assert(html.includes('&lt;script&gt;'));
html=c.cell({owner_expert_assessment:{state:'NO_MISMATCH_DETECTED'}},'EXTERNAL_LIBRARY_EVIDENCE');
assert(html.includes('не доводить нульових втрат'));
assert(!html.includes('норма не була тим, що стримало'));
assert.strictEqual(c.scenarios({component_assessments:{rate_expert_response:e},conditional_scenarios:[
  {component:'SEEDING_DENSITY',channel:'MODEL_RANGE_SENSITIVITY',conditional_delta_y:3}
]}),'');
html=c.child({direction_key:'hybrid',component_assessments:{rate_expert_response:e,rate_bipolar_2x2:{}}});
assert(html.includes('Експертну LOW-оцінку за погодженою матрицею'));
assert(!html.includes('Внесок записаної норми не встановлено:'));
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:e,rate_bipolar_2x2:{}},conditional_scenarios:[
  {component:'SEEDING_DENSITY',channel:'MODEL_RANGE_SENSITIVITY',conditional_delta_y:3}
]});
assert(!html.includes('Підтриманого числового ефекту для цього напряму немає.'));
assert(!html.includes('Див. умовні сценарії вище:'));
assert(html.includes('Приріст від зміни норми та його грошову вартість окремо не встановлено.'));
console.log('PASS: Owner v2 numbers, modelled inputs, unknowns, future separation and escaping');
