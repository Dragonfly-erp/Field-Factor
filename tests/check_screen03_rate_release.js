'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const gs=source.indexOf('  const decisionGroups = ['),ge=source.indexOf('\n  ];',gs);
const start=source.indexOf('  const screen03Labels = {'),end=source.indexOf('  function screen03DecisionGraph() {',start);
const state={decisionChild:'Гібрид / сорт'};
const c={state,Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,
  esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])),
  num:(v,d=0)=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:d})};
vm.createContext(c);vm.runInContext(source.slice(gs,ge+5)+'\n'+source.slice(start,end),c);
vm.runInContext('globalThis.render=apiDirectionDetail;globalThis.money=d1PetalMoneyMarkup;globalThis.label=d1DirectionLabel',c);
const direction={direction_key:'hybrid',component_assessments:{product_scope:{version:'D1_RATE_RELEASE_DEC_049'},
  rate_expert_response:{owner_matrix_version:'v2'},rate_bipolar_2x2:{past:{},future:{}},
  rate_comparison:{recorded_rate_a:77000},
  rate_clarification:{state:'DOCUMENTED_RATE_CLARIFICATION',revision:'r1',source_operation_sha256:'hash',original_value:'77 мішків',allowed_units:['насінин/га'],record:{value:77000,unit:'насінин/га',revision:'r1',source_locator:'<script>source</script>',author:'Tester',recorded_at:'2026-10-15',action:'save'}},
  genotype_bipolar_2x2:{conditional_money_policy:'preserved',past:{INTERNAL_FARM_EVIDENCE:{conditional_money_valuation:{signed_uah_per_ha:999999}}}}}};
const html=c.render(direction);
assert(html.includes('<h3>Норма висіву</h3>'));
assert(html.includes('data-d1-rate-fact'));
assert(html.includes('data-d1-pair-form'));
assert(!html.includes('data-f03-child="Гібрид / сорт"'));
assert(!html.includes('999999'));
assert(!html.includes('<script>source</script>'));
assert(html.includes('&lt;script&gt;source&lt;/script&gt;'));
assert(!c.money(direction).includes('Генотип'));
assert.equal(c.label({label:'legacy'},direction),'Норма висіву');
assert.equal(c.label({label:'Живлення'},{direction_key:'nutrition'}),'Живлення');
state.decisionChild=null;assert(c.render(direction).includes('data-d1-pair-form'));
console.log('PASS: DEC-049 opens rate directly, preserves separate horizons, hides deferred numbers and escapes correction provenance');
