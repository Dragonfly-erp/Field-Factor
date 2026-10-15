'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const groups=source.indexOf('  const decisionGroups = [');
const groupsEnd=source.indexOf('\n  ];',groups);
const start=source.indexOf('  const screen03Labels = {');
const end=source.indexOf('  function screen03DecisionGraph() {',start);
const c={Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,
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
