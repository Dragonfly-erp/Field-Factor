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
assert(html.includes('Попередню експертну оцінку для умов поля показано окремо'));
assert(!html.includes('Внесок записаної норми не встановлено:'));
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:e,rate_bipolar_2x2:{}},conditional_scenarios:[
  {component:'SEEDING_DENSITY',channel:'MODEL_RANGE_SENSITIVITY',conditional_delta_y:3}
]});
assert(!html.includes('Підтриманого числового ефекту для цього напряму немає.'));
assert(!html.includes('Див. умовні сценарії вище:'));
assert(html.includes('Немає строку'));
assert(!html.includes('бракує профілю, власної історії врожаю чи ціни'));
// An available baseline must never be described as missing when the rate
// is outside the approved response profile. No extrapolation is introduced.
html=render({...e,future_yield_baseline:{yield_t_ha:6.64,source_seasons:[2022,2024,2026]},
  future_assessment:{state:'OUTSIDE_APPROVED_RESPONSE_DOMAIN'}});
assert(html.includes('Відхилення за межами погодженого профілю'));
assert(html.includes('Основа майбутньої врожайності вже є'));
assert(html.includes('6,64 т/га'));
assert(!html.includes('бракує окремої основи'));
assert(html.includes('Відсутня оцінка не означає нуль'));
const forward={...e,future_conditional_delta_t_ha:{min:0,central:.1,max:.3}};
assert(render({...forward,future_yield_baseline:{observations:1,yield_t_ha:3,source_seasons:[2021]}}).includes('не друге підтвердження ефекту'));
assert(!render({...forward,future_yield_baseline:{observations:2,yield_t_ha:3,source_seasons:[2021,2023]}}).includes('лише один завершений урожай'));
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:forward}});
assert(html.includes('+0…+0,3 т/га'),'physical range remains available without a price');
assert(!html.includes('class="е03-expert-money'),'missing money must not create a monetary amount');
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:{...forward,
  future_money_valuation:{signed_uah_per_ha:'0.00'}}}});
assert(html.includes('е03-expert-money neutral'),'a calculated monetary zero is shown');
assert(html.includes('0 грн/га'));
html=render({...e,matrix_context:{matrix_crop:'Соя',thermal_sowing_window:{candidate_periods:[
 {from_year:2014,to_year:2023,window:[[4,6],[4,15]],sensitivity_threshold_c:12,sensitivity_window:[[4,16],[4,25]]}]},
 emergence_weather:{past:{dry:true},future:{dry:false}},phase_weather:{class:'Сухий',phase:{from:[7,1],to:[7,10]},actual_precipitation_mm:10,
 candidate_periods:[{first_year:2014,last_year:2023,n:10,median_mm:20}],future:{class:'Типовий'}}}});
assert(html.includes('14 днів без дощу після сівби'));
assert(html.includes('модельований наближений вхід'));
assert(html.includes('не записана дата цвітіння'));
assert(html.includes('2014–2023'));
console.log('PASS: Owner v2 numbers, modelled inputs, unknowns, future separation and escaping');

// Full genotype detail must not leak legacy rate numbers or future copies.
c.state.decisionChild='Гібрид / сорт';
html=c.detail({direction_key:'hybrid',component_assessments:{
 genotype_passport:{state:'SOURCED_CHARACTERISTICS_AVAILABLE',recorded_text:'demo',
 identity:{names:['demo'],state:'ONE_GENOTYPE_IDENTIFIED'},
 characteristics:{genotype_kind:'HYBRID',source_url:'https://example.org/passport'}},
 genotype_bipolar_2x2:{past:{INTERNAL_FARM_EVIDENCE:{signed_t_ha:.92}},future:{}}
},quantities:{d1_recorded_seeding_rate:{value:98765},d1_future_opportunity_t_ha:{value:.92}},
 conditional_scenarios:[{is_d1_scenario:true,d1_component:'GENOTYPE',conditional_delta_y:.92}]});
assert(html.includes('джерельна характеристика прочитана'));
assert(html.includes('Тип генотипу'));
assert(html.includes('Джерело паспорта'));
assert(!html.includes('98765'));
assert(!html.includes('Умовний валовий потенціал'));
assert(!html.includes('Норма висіву · порівняння з полями'));
assert(html.includes('Історичне порівняння не є прогнозом'));

// The default overview must not resurrect stale combined tonnes or refusals.
c.state.decisionChild=null;
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:e,maize_maturity:{}},
 effect_estimates:[{effect_claim_id:'effect.d1.hybrid_and_seeding_rate',diagnostic_contribution_to_yield_gap_t_ha:987.654}],
 conditional_scenarios:[{is_d1_scenario:true,conditional_delta_y:987.654}]});
assert(html.includes('Дві складові оцінюються окремо'));
assert(html.includes('LOW-перевірка стиглості'));
assert(!html.includes('987'));
assert(!html.includes('Умовний валовий потенціал'));
assert(!html.includes('Перевіреного світового дослідження'));

// A favorable legacy genotype signal cannot endorse the entire D1 petal.
vm.runInContext('globalThis.displayAssessment=decisionDisplayAssessment',c);
const conflicting={direction_key:'hybrid',assessment_direction:'FAVORABLE',
  component_assessments:{rate_expert_response:{...e,count_input:{modelled:false},
    past_assessment:{state:'OWNER_LOW_RESPONSE_ESTIMATED',loss_percent:{min:0,central:4,max:10}}},rate_bipolar_2x2:{}},
  quantities:{hybrid_response_delta_y:{value:987654,unit:'t/ha'}},
  possible_actions:[{action_id:'foreign',label:'FOREIGN_GENOTYPE_ACTION',why:'FOREIGN_GENOTYPE_ACTION'}]};
assert.strictEqual(c.displayAssessment(conflicting).label,'Оберіть складову');
assert.strictEqual(c.displayAssessment(conflicting).state,'UNKNOWN');
assert.strictEqual(c.displayAssessment({direction_key:'soil',assessment_direction:'FAVORABLE'}).label,'Підтримує результат');
for(const selected of ['Норма висіву','Гібрид / сорт']){
  c.state.decisionChild=selected;
  html=c.detail(conflicting);
  assert(!html.includes('987'));
  assert(!html.includes('FOREIGN_GENOTYPE_ACTION'));
  assert(!html.includes('е03-observation-facts'));
  if(selected==='Гібрид / сорт')assert(html.includes('Майбутнє поліпшення й економіка'));
  else assert(!html.includes('class="е03-opportunity"'),'rate does not duplicate the generic future narrative');
  if(selected==='Норма висіву')assert(html.includes('0–10%'));
}
console.log('PASS: D1 parent does not endorse both components; component cards exclude unrelated legacy facts/actions');

// Monetary signs, zero, absent prices and untrusted labels in the real renderer.
vm.runInContext('globalThis.money=d1ConditionalMoneyMarkup',c);
const valuation={signed_uah_per_ha:'-2077.33',signed_low_uah_per_ha:'-7366.04',
 signed_high_uah_per_ha:'0.00',price_provenance:{price_uah_t:'21000',as_of_date:'2026-09-20',vat_status:'EX_VAT'}};
html=c.money(valuation);assert(html.includes('negative'));assert(html.includes('LOW'));assert(html.includes('2026-09-20'));assert(html.includes('Діапазон'));
html=c.money({...valuation,signed_uah_per_ha:'2077.33',signed_low_uah_per_ha:'0',signed_high_uah_per_ha:'7366.04'});
assert(html.includes('positive'));assert(html.includes('+2'));
assert(c.money({...valuation,signed_uah_per_ha:'0'}).includes('neutral'));
html=c.money({...valuation,money_withheld_because:'<script>missing</script>'});
assert(!html.includes('2077'));assert(!html.includes('<script>'));
html=c.cell({owner_expert_assessment:{loss_percent:{min:0,central:2,max:8}},owner_money_valuation:valuation},'EXTERNAL_LIBRARY_EVIDENCE');
assert(html.includes('грн/га'));assert(html.includes('LOW'));
console.log('PASS: signed LOW valuation, uncertainty, prices and withholding are visible');

// An owner-fixed mass stays a named LOW assumption, never a seed-lot fact.
html=render({...e,count_input:{modelled:true,tsw_g:[40,40,40],values:[5000000,5000000,5000000],
  owner_tsw_assumption:{declared_on:'2026-10-14'}}});
assert(html.includes('М1000 40 г'));
assert(!html.includes('М1000 40–40'));
assert(html.includes('робоче припущення до наступного уточнення'));
assert(html.includes('Це не вимір партії'));
html=render({...e,count_input:{modelled:true,tsw_g:[40,40,40],values:[5000000,5000000,5000000],
  owner_tsw_assumption:{declared_on:'<script>unsafe</script>'}}});
assert(!html.includes('<script>'));
console.log('PASS: owner-fixed TSW shown separately with scope, LOW and safe labels');

// Resource money is independent of absent yield percentages and stays in rate.
vm.runInContext('globalThis.seedResource=d1SeedResourceMarkup',c);
const seedResource={state:'RESOURCE_LOSS_ESTIMATED',label:'Втрати через надлишкове використання посівного матеріалу',
 recorded_rate:292,recorded_basis:'SOWN_KG_PER_HA',upper_bound_seeds_ha:1200000,
 excess_seeds_ha:{min:517647,central:517647,max:517647},excess_kg_ha:{min:88,central:88,max:88},
 loss_uah_ha:{min:'2288.00',central:'2288.00',max:'2288.00'},
 count_input:{modelled:true,tsw_g:[170,170,170]},price:{pack_basis:'KG_OF_SEED',uah_per_kg:26,
 price_class:'DATED_OWNER_AUTHORIZED_SEED_MARKET_REFERENCE',as_of:'2026-10-14',source:'owner source',vat:'UNKNOWN'}};
html=render({...e,seed_resource_loss:seedResource});
assert(html.includes('Втратили · Втрати через надлишкове'));
assert(html.includes('2 288')||html.includes('2 288'));
assert(html.includes('88 кг/га'));
assert(html.includes('не фактична сума історичної закупівлі'));
assert(html.includes('статус ПДВ не підтверджений'));
assert(html.includes('не додаються до недобору врожаю'));
assert(!html.includes('Умовний недобір:'));
html=c.seedResource({...seedResource,why_absent:'<script>basis missing</script>',loss_uah_ha:null});
assert(!html.includes('<script>'));assert(html.includes('Вартість не розраховано'));assert(html.includes('Це не нуль'));
html=c.seedResource({...seedResource,state:'NO_EXCESS',loss_uah_ha:{min:'0',central:'0',max:'0'}});
assert(html.includes('Перевитрата насіння — 0 грн/га'));
c.state.decisionChild='Гібрид / сорт';
html=c.detail({direction_key:'hybrid',component_assessments:{rate_expert_response:{...e,seed_resource_loss:seedResource}}});
assert(!html.includes('надлишкове використання'));
console.log('PASS: seed resource money independent from yield effect, zero/unknown, scope and escaped provenance');
