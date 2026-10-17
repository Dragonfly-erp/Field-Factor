'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const groups=source.indexOf('  const decisionGroups = [');
const groupsEnd=source.indexOf('\n  ];',groups);
const start=source.indexOf('  const screen03Labels = {');
const end=source.indexOf('  function screen03DecisionGraph() {',start);
const c={Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,state:{assessmentRevision:null},
 esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])),
 num:(v,d=0)=>Number(v).toLocaleString('uk-UA',{minimumFractionDigits:d,maximumFractionDigits:d})};
vm.createContext(c);vm.runInContext(source.slice(groups,groupsEnd+5),c);vm.runInContext(source.slice(start,end),c);

vm.runInContext('globalThis.result=d1PairResultMarkup;globalThis.form=d1RatePairMarkup;globalThis.field=d1FieldGenotypeMarkup',c);
const base={comparison:{rate_a:77000,rate_b:75000,comparator_rationale:'declared <script>'},future_yield_baseline:{source_seasons:[2023]},past:{why:'LOW',rule_id:'D1-M-D-GOOD',axes:{weather_or_emergence_context:'Сухий',field_group:'Добрий'},yield_scale_t_ha:6,delta_y_t_ha:.05320435308,range_t_ha:{min:0,max:.1},has_zero_scenario:true,profiles:[{profile:'min',p_A:0,p_B:0,delta_y_t_ha:0},{profile:'central',p_A:4.576923,p_B:3.730769,delta_y_t_ha:.05320435308},{profile:'max',p_A:10,p_B:9,delta_y_t_ha:.1}]}};
let html=c.result(base);
for(const s of ['0,053204','Нуль у модельному сценарії','не доводить нульового','Не доведений збиток','&lt;script&gt;','Центральний'])assert(html.includes(s),s);
assert(!html.includes('<script>'));
html=c.result({...base,past:{...base.past,delta_y_t_ha:null,range_t_ha:null,profiles:[],A:{state:'NO_MISMATCH_DETECTED'},B:{state:'NEAR_BOUNDARY_NO_NUMERIC'}}});
assert(html.includes('ΔY не визначено'));assert(html.includes('2% допуску'));assert(!html.includes('Центральний профіль:'));
html=c.result({...base,past:{...base.past,delta_y_t_ha:0,range_t_ha:{min:0,max:0}}});assert(html.includes('0,000000 т/га'));
html=c.result({...base,past:{...base.past,delta_y_t_ha:-.01,range_t_ha:{min:-.1,max:0},signs_disagree:true}});assert(html.includes('-0,010000'));assert(html.includes('Знаки профілів розходяться'));
html=c.form({component_assessments:{rate_comparison:{recorded_rate_a:null}}});assert(html.includes('value="EXPLICIT_SCENARIO" selected'));assert(html.includes('name="comparator_rationale" required'));
html=c.field({component_assessments:{genotype_field_application:{past:{why:'Немає моделі',model_gap:'NO_MODEL'},future:{why:'Немає моделі',model_gap:'NO_MODEL'}}}});assert(html.includes('бракує погодженої моделі'));assert(html.includes('Спільна числова модель'));
const evidence={origin:'ALL_RECORDED_NAMES_SHARE_PRIMARY_TYPE',recorded_text:'A/B <img>',passports:[{display_name:'A <img>',source_url:'javascript:alert(1)',source_read_on:'2026-10-15',primary_source_read:true,what_was_actually_read:'primary <script>',provenance:{library_version:'v1',record_id:'a',record_sha256:'hash-a'}}]};
html=c.field({component_assessments:{genotype_field_application:{past:{type_rule_trace:{evidence,before_rule_ids:[],confirmed_value:'F1'}}}}});
for(const s of ['Кожна з названих складових','не стає одним генотипом','2026-10-15','hash-a','&lt;img&gt;','&lt;script&gt;','оригінальну вебсторінку він не засвідчує'])assert(html.includes(s),s);
assert(!html.includes('href="javascript:'));assert(!html.includes('<img>'));assert(!html.includes('<script>'));
evidence.origin='RECORDED_TYPE_WORDING';evidence.passports=[];
html=c.field({component_assessments:{genotype_field_application:{past:{type_rule_trace:{evidence,before_rule_ids:[]}}}}});
assert(html.includes('Тип прямо зазначений у записі операції'));assert(!html.includes('hash-a'));
console.log('PASS: explicit rate pair signs, zero vs missing, full profiles, escaped rationale and honest field model gaps');
vm.runInContext('globalThis.traits=d1DeclaredTraitsMarkup',c);
const library=JSON.parse(fs.readFileSync('app/core/напрями/params/genotype_characteristics_v1.json','utf8'));
for(const key of ['архітект','амбассадор','pt302']){
 const p=library.genotypes[key];html=c.traits(p);
 assert(html.includes('не спостереження посіву'));
 assert(html.includes('історичний скаутинг не потрібний'));
 assert(html.includes('ще не змінюють числовий відгук'));
 for(const value of p.declared_traits.values)assert(html.includes(value.value));
 assert.strictEqual(c.traits({...p,primary_source_read:false}),'');
 assert.strictEqual(c.traits({...p,provenance:{aliases_for_genotype_kind_only:true}}),'');
}
html=c.traits({primary_source_read:true,declared_traits:{values:[{label:'<img>',value:'<script>'}],source_url:'javascript:bad'}});
assert(html.includes('&lt;script&gt;'));assert(!html.includes('<script>'));assert(!html.includes('href="javascript:'));
console.log('PASS: sourced qualitative traits, no scouting requirement, honest role, restricted aliases and escaping');
vm.runInContext('globalThis.conditional=d1ConditionalGenotypeMarkup',c);
const r13={state:'APPROVED_CONDITIONAL_LOW_SCENARIOS',approval:'DEC-048',comparison:{A_seeds_m2:55.6,B_seeds_m2:50,comparator_rationale:'predeclared <script>'},
 assumptions:['Assumption <img>'],source_url:'javascript:bad',source_csv_sha256:'csv-hash',future_yield_baseline:{source_seasons:[2022],observations:1,approval:'separate future approval'},
 scenarios:Array.from({length:10},(_,i)=>({scenario_id:`s${i}`,source_genotype:'Source',context_id:`C${i}`,ratio_B_over_A:1.01,
 A:{yield_t_ha:4,source_nodes:[{density:40,yield_t_ha:3.9},{density:80,yield_t_ha:4.1}],upper_node_weight:.39,series_sha256:'curve-hash'},
 B:{yield_t_ha:4.01,source_nodes:[{density:40,yield_t_ha:3.9},{density:80,yield_t_ha:4.1}],upper_node_weight:.25}}))};
const r13rows=r13.scenarios.map((s,i)=>({scenario_id:s.scenario_id,signed_t_ha:i===0?0:i===1?null:i===2?-.122919:.095108,yield_scale_t_ha:3.83}));
r13.past={scenarios:r13rows,range_t_ha:{min:-.122919,max:.095108},signs_disagree:true};
r13.future={scenarios:r13rows,range_t_ha:{min:-.122919,max:.095108},signs_disagree:true};
html=c.conditional(r13,'past');
for(const s of ['55,6','50,0','-0,122919','+0,095108','0,000000 т/га','не визначено','не гарантовані межі','не включені','вага верхнього вузла 0,3900','csv-hash','curve-hash','&lt;script&gt;','&lt;img&gt;'])assert(html.includes(s),s);
assert.strictEqual((html.match(/<tr><td>/g)||[]).length,10);
assert(!html.includes('<script>'));assert(!html.includes('href="javascript:'));
html=c.conditional(r13,'future');assert(html.includes('Окрема погоджена медіана'));assert(html.includes('записів: 1'));assert(html.includes('не прогноз'));
html=c.conditional({...r13,state:'CONDITIONAL_SCENARIO_BLOCKED',why:'Changed soil'},'past');assert(html.includes('Changed soil'));assert(!html.includes('<table>'));
html=c.conditional({...r13,future:{scenarios:r13rows.map(r=>({...r,signed_t_ha:null,yield_scale_t_ha:null})),range_t_ha:null}},'future');assert(html.includes('немає придатної окремої бази'));
html=c.field({component_assessments:{genotype_field_application:{past:{},future:{},approved_conditional_scenario:r13}}});assert.strictEqual((html.match(/<tr><td>/g)||[]).length,20);
console.log('PASS: R1.3 two horizons, all ten rows each, signed/zero/missing, separate origins, support/provenance and blocked case');
