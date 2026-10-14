'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const groups=source.indexOf('  const decisionGroups = [');
const groupsEnd=source.indexOf('\n  ];',groups);
const start=source.indexOf('  const screen03Labels = {');
const end=source.indexOf('  function screen03DecisionGraph() {',start);
const c={Set,Number,String,Object,Array,Math,isFinite,RegExp,Intl,JSON,
 esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x])),
 num:(v,d=0)=>Number(v).toLocaleString('uk-UA',{maximumFractionDigits:d})};
vm.createContext(c);vm.runInContext(source.slice(groups,groupsEnd+5),c);vm.runInContext(source.slice(start,end),c);
vm.runInContext('globalThis.render=d1GenoCell;globalThis.matrix=d1GenotypeMatrixMarkup;globalThis.passport=d1GenotypeChildMarkup',c);
const cell={state:'INTERNAL_FUTURE_CONDITIONAL_SCENARIO_ESTIMATED',is_conditional_scenario:true,
 signed_t_ha:.6,alternative_scenario_yield_t_ha:6.6,ratio_alternative_over_recorded:1.1,
 source_season:2024,recorded_arm_fields:1,alternative_arm_fields:1,
 source_selection_rule:'LATEST_AVAILABLE_COMPLETED_COHORT_NOT_MAXIMUM_GAIN',
 comparison_a:'GEN-A',comparison_b:'GEN-B',evidence_strength:'LOW',
 sign_meaning:'Плюс — приріст; мінус — зниження.',time_meaning:'умовний наступний сезон після сезону 2025',
 assumptions:['Переносимість різниці — припущення.'],
 future_yield_baseline:{yield_t_ha:6,source_seasons:[2021,2023,2025],observations:3},
 future_conditions:{recorded_sowing_date:'2025-04-25',weather_point_id:'test',
  climate:{class:'Типовий',candidate_periods:[{first_year:1991,last_year:2024,median_mm:80}]}},
 comparison_records:[{field:'own-A',season:2024,genotype:'GEN-A',arm:'recorded',yield_c_ha:100},
                     {field:'own-B',season:2024,genotype:'GEN-B',arm:'alternative',yield_c_ha:110}],
 money_withheld_because:'Гривні для умовного сценарію не призначаємо.'};
const render=x=>c.render(x,'INTERNAL_FARM_EVIDENCE');
for(const [code,label] of [['MANUFACTURER_PASSPORT','паспорт виробника'],['SEARCH_INDEX_SUMMARY_NOT_PRIMARY_READ','первинне джерело не прочитане']]) {
 const passport=c.passport({component_assessments:{genotype_passport:{identity:{},characteristics:{source_class:code}}}});
 assert(passport.includes(label));assert(!passport.includes(code));
}
const missingPair=render({signed_t_ha:null,state:'NO_COMPARABLE_LOCAL_CONTRAST_ARMS',
 what_would_be_needed:'at least one OTHER field with the same recorded hybrid and one with a different hybrid, same crop, same season'});
assert(missingPair.includes('Потрібне щонайменше одне інше поле'));
assert(!missingPair.includes('at least one OTHER'));
let html=render(cell);
for(const text of ['LOW — низька впевненість','0,6','6,6','за сезон 2024','2021, 2023, 2025',
                  'own-A','own-B','не обиралися за найбільшим виграшем','Гривні для умовного']) assert(html.includes(text),text);
assert(!html.includes('OWN_OBSERVATIONS_CONDITIONAL_TRANSFER'));
assert(html.includes('<details'));
assert(render({...cell,signed_t_ha:-.6}).includes('е03-geno-cell negative'));
html=render({...cell,signed_t_ha:0,alternative_scenario_yield_t_ha:6});
assert(html.includes('е03-geno-cell neutral'));
assert(!html.includes('Окремого джерельного числа немає'));
html=render({...cell,signed_t_ha:null,alternative_scenario_yield_t_ha:null,
 state:'INTERNAL_FUTURE_CONTEXT_UNAVAILABLE',why_absent:'Потрібен погодний сценарій',what_would_be_needed:'Уточнити дату'});
assert(html.includes('Потрібен погодний сценарій'));
assert(html.includes('Уточнити дату'));
assert(!html.includes('Урожай за умовної заміни:'));
assert(!html.includes('INTERNAL_FUTURE_CONTEXT_UNAVAILABLE'));
assert(html.includes('6 т/га'));
html=render({...cell,signed_t_ha:null,source_season:null,ratio_alternative_over_recorded:null,
 state:'INTERNAL_FUTURE_NO_COMPARISON',comparison_records:[]});
assert(html.includes('Придатного власного порівняння не знайдено'));
assert(!html.includes('Використано найновіший завершений сезон'));
html=render({...cell,comparison_a:'<script>bad</script>',assumptions:['<img onerror=bad>'],
 comparison_records:[{field:'<script>x</script>',genotype:'<svg>',yield_c_ha:0}]});
assert(!html.includes('<script>'));assert(!html.includes('<img '));assert(!html.includes('<svg>'));
assert(html.includes('&lt;script&gt;'));
const matrix=c.matrix({component_assessments:{genotype_bipolar_2x2:{filled_cell_count:1,
 component_mechanism:{internal_future_conditional_reading_is_implemented:true},
 past:{INTERNAL_FARM_EVIDENCE:{signed_t_ha:null}},future:{INTERNAL_FARM_EVIDENCE:cell}}}});
assert(matrix.includes('Власний умовний сценарій на майбутнє реалізований'));
assert.strictEqual((matrix.match(/Урожай за умовної заміни:/g)||[]).length,1);
html=c.passport({component_assessments:{genotype_passport:{
 state:'NO_SOURCED_CHARACTERISTICS_FOR_THIS_NAME',workbook_crop_applicable:false,
 identity:{state:'ONE_GENOTYPE_IDENTIFIED',names:['GEN-A']},characteristics:{}}}});
assert(html.includes('джерельної характеристики для цієї назви не знайдено'));
assert(!html.includes('нормою цієї культури книга не керує'));
assert(!html.includes('Рядки книги, обмежені НАЗВАНИМ генотипом'));
html=render({signed_t_ha:1,evidence_strength:'LOW',evidence_class:'LOCAL_OBSERVATIONAL_ASSOCIATION'});
assert(html.includes('власні спостереження господарства'));
assert(!html.includes('LOCAL_OBSERVATIONAL_ASSOCIATION'));
console.log('PASS: future genotype signs, absence, baseline, source year, assumptions and escaping');
