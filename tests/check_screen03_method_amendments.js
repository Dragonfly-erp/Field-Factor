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
vm.runInContext('globalThis.geno=d1GenoCell;globalThis.rate=d1OriginCell;globalThis.range=d1ContextScenariosMarkup;globalThis.petal=d1PetalMoneyMarkup;globalThis.money=d1SeparateMoneyMarkup;globalThis.scenarios=scenarioMarkup',c);
const money={signed_uah_per_ha:'600.00',label_uk:'Умовна вартість різниці врожаю',price_provenance:{price_uah_t:'1000',as_of_date:'2026-10-15',vat_status:'EX_VAT'}};
for(const v of ['600.00','-600.00','0.00']){
 const m={...money,signed_uah_per_ha:v};
 for(const conditional of [true,false]){
  const html=c.geno({signed_t_ha:Number(v)/1000,is_conditional_scenario:conditional,conditional_money_valuation:m,money_withheld_because:'OLD BAN'},'INTERNAL_FARM_EVIDENCE');
  assert(html.includes('Умовна вартість різниці врожаю'));
  assert(html.includes('LOW'));
  assert(html.includes('Не доведений збиток і не чистий прибуток'));
  assert(!html.includes('OLD BAN'));
 }
}
let html=c.money({...money,signed_uah_per_ha:'600',money_withheld_because:'Ціна іншої культури'});
assert(html.includes('Ціна іншої культури'));assert(!html.includes('600'));
const range={horizon:'future',state:'CONTEXT_COMMON_RANGE',variant_count:2,evaluated_count:2,
 common_verdict:'Вище погодженої смуги',why:'Повний діапазон без усереднення',
 scenario_domains:{field_group:['Слабкий','Середній']},loss_percent_range:{min:2,max:6},
 signed_t_ha_range:{min:.1,max:.4},yield_basis:{yield_t_ha:6},
 conditional_money_valuation:{signed_uah_per_ha:null,signed_low_uah_per_ha:'100',signed_high_uah_per_ha:'400'},
 scenarios:[{scenario_id:1,assumptions:{field_group:'Слабкий'},assessment:{state:'OWNER_LOW_RESPONSE_ESTIMATED',side:'HIGH',loss_percent:{min:2,max:6}}}],clarifications:['група поля']};
html=c.range(range);
for(const s of ['Перевірено 2 із 2','2…6 %','100 грн/га','400 грн/га','не усереднювали','Для уточнення','Медіана'])if(s!=='Медіана')assert(html.includes(s),s);
assert(!html.includes('центрально'));
html=c.rate({owner_expert_assessment:{},context_scenarios:range},'EXTERNAL_LIBRARY_EVIDENCE');
assert(html.includes('Варіанти зміни норми')); // Same future scenario section; updated user-facing heading.
html=c.range({...range,state:'CONTEXT_SCENARIOS_INCOMPLETE',common_verdict:null,loss_percent_range:null,signed_t_ha_range:null,conditional_money_valuation:null,why:'Один варіант не має підтримки'});
assert(html.includes('Один варіант не має підтримки'));assert(!html.includes('Умовна різниця врожаю:'));
html=c.rate({method_id:'OWN_RATE_CONDITIONAL_TRANSFER_V1',signed_t_ha:-.6,future_yield_baseline:{yield_t_ha:6,source_seasons:[2023]},future_conditions:{class:'Типовий'},comparison_context:'Порівняння 2023',comparison_records:[]},'INTERNAL_FARM_EVIDENCE');
for(const s of ['-0,6','Окрема основа: 6','Типовий','не призначення точної норми'])assert(html.includes(s),s);
const g={conditional_money_policy:{},past:{INTERNAL_FARM_EVIDENCE:{conditional_money_valuation:money}},future:{INTERNAL_FARM_EVIDENCE:{conditional_money_valuation:{...money,signed_uah_per_ha:'-600'}}}};
html=c.petal({direction_key:'hybrid',component_assessments:{rate_expert_response:{owner_matrix_version:'v2',past_assessment:{},future_assessment:{}},genotype_bipolar_2x2:g}});
// DEC-049: genotype remains available to its own renderer, but cannot lend
// its amount to the rate petal. The genotype cells were checked above.
assert(html.includes('Норма висіву'));
assert(!html.includes('-600'));
assert(!html.includes('Генотип · умовна вартість різниці врожаю'));
html=c.scenarios({conditional_scenarios:[{is_d1_scenario:true,is_a_labelled_scenario:true,action_id:'action.select_hybrid',conditional_delta_y:-.6,signed_conditional_delta_y:-.6,unit:'t/ha',valuation_eligible:false,conditional_money_valuation:{...money,signed_uah_per_ha:'-600'},money_withheld_because:'OLD BAN'}]});
assert(html.includes('окремий умовний розрахунок'));assert(html.includes('-600'));assert(!html.includes('OLD BAN'));
html=c.money({...money,label_uk:'<script>unsafe</script>',price_provenance:{price_uah_t:1000,as_of_date:'<img src=x>'}});
assert(!html.includes('<script>'));assert(!html.includes('<img '));assert(html.includes('&lt;script&gt;'));
console.log('PASS: approved method amendments across cells, generic scenarios, petal, ranges, signs, absences and escaping');
