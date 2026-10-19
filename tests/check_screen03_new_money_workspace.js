'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const css=fs.readFileSync('app/web/звіт-03.css','utf8');
const start=source.indexOf('  const hasMoneyValue=');
const end=source.indexOf('  function d1PetalMoneyMarkup(',start);
assert(start>=0&&end>start,'the separate money readings exist');
const ctx={Number,String,Object,Array,Math,Set,isFinite,JSON,Intl,
  esc:value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
  num:(value,digits=0)=>Number(value).toLocaleString('uk-UA',{maximumFractionDigits:digits}),
  isApiNumber:value=>value!==null&&value!==undefined&&Number.isFinite(Number(value)),
  d1RateRelease:direction=>direction?.component_assessments?.product_scope?.version==='D1_RATE_RELEASE_DEC_049',
  selectedD2DirectionProjection:direction=>direction?.component_assessments?.d2_client_projection,
  d1CellReason:value=>String(value||''),apiText:value=>String(value||'')};
vm.createContext(ctx);
vm.runInContext(source.slice(source.indexOf('  function d1SignedTonnes('),source.indexOf('  function d1ConditionalMoneyMarkup(')),ctx);
vm.runInContext(source.slice(start,end),ctx);

const d1={direction_key:'hybrid',component_assessments:{product_scope:{version:'D1_RATE_RELEASE_DEC_049'},
  rate_bipolar_2x2:{past:{INTERNAL_FARM_EVIDENCE:{signed_uah_per_ha:null,why_absent:'Немає порівняння'},
    EXTERNAL_LIBRARY_EVIDENCE:{signed_uah_per_ha:'-2280.19',evidence_strength:'LOW'}},
  future:{INTERNAL_FARM_EVIDENCE:{signed_uah_per_ha:0,evidence_strength:'HIGH'},
    EXTERNAL_LIBRARY_EVIDENCE:{signed_uah_per_ha:'2280.19',evidence_strength:'LOW'}}}}};
const readings=ctx.moneyQuadReadings(d1);
assert.equal(readings.length,4);
assert.deepEqual(Array.from(readings,x=>x.value),[null,'-2280.19',0,'2280.19']);
const html=ctx.moneyQuadMarkup(d1);
assert.match(html,/money-absent/);
assert.match(html,/money-loss money-low/);
assert.match(html,/money-zero money-high/);
assert.match(html,/money-gain money-low/);
assert.match(html,/-2\s?280,19/);
assert.match(html,/\+2\s?280,19/);
assert.match(html,/0<i>грн\/га<\/i>/,'zero is shown as an assessed zero');
assert.equal((html.match(/class="е03-money-quad-cell/g)||[]).length,4);

const d2={direction_key:'sowing',component_assessments:{d2_client_projection:{cells:{
  S_local:{value_uah_per_ha:null,reason_text:'Відомі умови не відповідають порівнянню'},
  S_external:{value_uah_per_ha:-508.36,evidence_strength:'LOW',low:-2756.25,high:0},
  F_local:{value_uah_per_ha:null,reason_text:'Немає власної оцінки'},
  F_external:{value_uah_per_ha:1803.19,evidence_strength:'LOW',low:0,high:5831.33}}}}};
const d2Html=ctx.moneyQuadMarkup(d2);
assert.equal((d2Html.match(/class="е03-money-quad-cell/g)||[]).length,4);
for(const value of ['-508,36','+1 803,19','-2 756,25','+5 831,33'])assert(d2Html.includes(value),value);
assert.match(d2Html,/Немає власної оцінки/);
assert(!d2Html.includes('NaN'));
assert.match(d2Html,/Минулий сезон · порівняння полів/);
assert(!d2Html.includes('власні дані'),'user-facing labels do not expose source plumbing');

const physicalOnly={direction_key:'sowing',component_assessments:{d2_client_projection:{cells:{
  S_local:{value_uah_per_ha:null,value_t_ha:-0.12,reason_text:'Ціни для події немає'}}}}};
const physicalHtml=ctx.moneyQuadMarkup(physicalOnly);
assert.match(physicalHtml,/-0,12<i>т\/га<\/i>/,'physical result survives when money is unavailable');
assert.match(physicalHtml,/Ціни для події немає/);
const compact=ctx.supportedMoneyMarkup(d2);
assert.equal((compact.match(/<section class="е03-money-quad-cell/g)||[]).length,4);
assert.equal((compact.match(/is-missing/g)||[]).length,2,'missing readings remain small but visible');
assert.equal((compact.match(/<details/g)||[]).length,0,'four short readings do not require opening a disclosure');
assert(compact.includes('експертна модель'));
assert(compact.includes('Немає власної оцінки'));
const zeroCompact=ctx.supportedMoneyMarkup(d1);
assert.match(zeroCompact,/money-zero money-high/);
assert.match(zeroCompact.replace(/<[^>]+>/g,''),/0 грн\/га/);
assert.match(ctx.supportedMoneyMarkup(physicalOnly).replace(/<[^>]+>/g,''),/-0,12 т\/га/);

ctx.state={decisionGroup:'hybrid'};
ctx.selectedEventBinding=payload=>payload.event_bindings[0];
ctx.d1RateNumber=(value,unit)=>`${value} ${unit}`;
const timelineStart=source.indexOf('  function newPetalEventTimeline(');
const timelineEnd=source.indexOf('  function newMoneyAnalysisBody(',timelineStart);
assert(timelineStart>=0&&timelineEnd>timelineStart);
vm.runInContext(source.slice(timelineStart,timelineEnd),ctx);
const event=(year,index)=>({season_index:index,event:{production_event_id:`event-${year}`,harvest_season:year}});
const timelinePayload={event_bindings:[event(2026,0),event(2021,1)],seasons:[
  {season:2026,crop:'Пшениця озима',directions:[{direction_key:'hybrid',component_assessments:{
    rate_expert_response:{recorded_rate:269,recorded_rate_basis:'кг/га'},rate_bipolar_2x2:{}}}]},
  {season:2021,crop:'Ріпак озимий',directions:[{
    direction_key:'hybrid',component_assessments:{
      rate_expert_response:{recorded_rate:585000,recorded_rate_basis:'насінин/га'},
      rate_bipolar_2x2:{
        past:{EXTERNAL_LIBRARY_EVIDENCE:{signed_uah_per_ha:-2077.33}},
        future:{EXTERNAL_LIBRARY_EVIDENCE:{signed_uah_per_ha:2077.33}},
      },
    },
  }]},
]};
for(const season of timelinePayload.seasons)season.directions[0].component_assessments.product_scope={version:'D1_RATE_RELEASE_DEC_049'};
const timeline=ctx.newPetalEventTimeline(timelinePayload);
assert.match(timeline,/2021 · Ріпак озимий/);
assert.match(timeline,/2 із 4 грошових оцінок/);
assert.match(timeline,/Обрана подія/);
assert(!timeline.includes('Є числова оцінка за'),'do not promote older years because they have money');
assert.match(timeline,/data-f03-event="event-2021"/);
assert(!timeline.includes('−2077.33'),'timeline counts independent assessments rather than combining them');

assert.match(source,/function newWorkspace\(\) \{\s*if\(state\.tab!=='money'\)return '';/);
assert.match(source,/основне:state\.tab==='money'\?newWorkspace\(\):/);
assert(!source.includes('<span>Старий екран</span>'));
assert.match(source,/function legacyGroupedMoney/,'legacy code remains recoverable');
assert.match(css,/\.е03-new-main\.is-field-list-collapsed\{grid-template-columns:48px minmax\(0,1fr\)/);
console.log('PASS: one visible money workspace, retained legacy source, independent readings, zero vs absence and full-width collapse');

// Confidence is attached to each available estimate, including a real zero.
assert.equal((compact.match(/class="е03-money-confidence"/g)||[]).length,2);
assert.equal((zeroCompact.match(/class="е03-money-confidence"/g)||[]).length,3);
assert.match(zeroCompact,/money-zero money-high[\s\S]*?Впевненість: висока[\s\S]*?0 <span class="е03-money-unit">грн\/га/);
const before=JSON.stringify(d2);
ctx.supportedMoneyMarkup(d2);
assert.equal(JSON.stringify(d2),before,'presentation does not change estimates or their evidence');

const capped=JSON.parse(JSON.stringify(d1));
for(const pole of ['past','future'])capped.component_assessments.rate_bipolar_2x2[pole].EXTERNAL_LIBRARY_EVIDENCE.owner_expert_assessment={loss_percent:{central:2},response_extension:{rule:'HOLD_LAST_APPROVED_KNOT'}};
const cappedHtml=ctx.supportedMoneyMarkup(capped);
assert.match(cappedHtml,/Модельний штраф за відхилення норми/);
assert.match(cappedHtml,/Можливе зменшення модельного штрафу/);
assert.match(cappedHtml,/Експертне припущення; не виміряна втрата/);
assert.equal((cappedHtml.match(/class="е03-penalty-label"/g)||[]).length,2);
assert(!ctx.supportedMoneyMarkup(d2).includes('Модельний штраф за відхилення норми'));

const massScenario=JSON.parse(JSON.stringify(capped));
massScenario.component_assessments.rate_expert_response={count_input:{tsw_g:[40,40,40]},future_yield_baseline:{observations:1}};
for(const pole of ['past','future']){
 const cell=massScenario.component_assessments.rate_bipolar_2x2[pole].EXTERNAL_LIBRARY_EVIDENCE;
 cell.owner_count_is_modelled=true;
 cell.owner_money_valuation={signed_uah_per_ha:cell.signed_uah_per_ha,money_stream:'EXPERT_MODELLED_CONDITIONAL_GROSS',modelled_input:true,money_is_modelled_not_proven:true,evidence_strength:'LOW'};
 cell.signed_uah_per_ha=null;cell.signed_t_ha=null;
}
const massBefore=JSON.stringify(massScenario),massHtml=ctx.supportedMoneyMarkup(massScenario);
assert.match(massHtml,/-2\s?280,19/);
assert.match(massHtml,/М1000 — припущення 40 г/);
assert.match(massHtml,/один завершений сезон/);
assert.match(ctx.moneyQuadMarkup(massScenario),/М1000 — припущення/);
assert.equal(JSON.stringify(massScenario),massBefore,'conditional money never overwrites factual channels');
for(const patch of [{money_withheld_because:'Ціну не підтверджено'},{money_stream:'UNAPPROVED'},{evidence_strength:'HIGH'},{modelled_input:false}]){
 const blocked=JSON.parse(massBefore);
 Object.assign(blocked.component_assessments.rate_bipolar_2x2.past.EXTERNAL_LIBRARY_EVIDENCE.owner_money_valuation,patch);
 assert.equal(ctx.moneyQuadReadings(blocked)[1].value,null,'a qualified model scenario is required');
}

// DEC-041: complete range-only estimates survive the right-hand summary.
const rangeCase=JSON.parse(massBefore);
const rangeContext={state:'CONTEXT_COMMON_RANGE',all_admissible_variants_evaluated:true,
 all_variants_numerically_supported:true,evidence_strength:'LOW',
 conditional_money_valuation:{money_stream:'D1_CONTEXT_RANGE_CONDITIONAL_GROSS',
 money_is_modelled_not_proven:true,evidence_strength:'LOW',signed_uah_per_ha:null,
 signed_low_uah_per_ha:'-1200',signed_high_uah_per_ha:'0'}};
const rangeCell=rangeCase.component_assessments.rate_bipolar_2x2.past.EXTERNAL_LIBRARY_EVIDENCE;
rangeCell.owner_money_valuation.signed_uah_per_ha=null;
rangeCell.context_scenarios=rangeContext;
const untouched=JSON.stringify(rangeCase);
const rangeRead=ctx.moneyQuadReadings(rangeCase)[1];
assert.equal(rangeRead.value,null,'no invented centre');assert.equal(rangeRead.rangeOnly,true);
for(const render of [ctx.supportedMoneyMarkup,ctx.moneyQuadMarkup]){
 const h=render(rangeCase);
 assert.match(h,/-1\s?200 … 0/);assert.match(h,/money-loss money-low/);
 assert.match(h,/М1000 — припущення/);
}
assert.equal(JSON.stringify(rangeCase),untouched);
for(const patch of [{state:'CONTEXT_SCENARIOS_DISAGREE'}, {all_admissible_variants_evaluated:false},
 {all_variants_numerically_supported:false},{evidence_strength:'HIGH'}]){
 const x=JSON.parse(untouched);Object.assign(x.component_assessments.rate_bipolar_2x2.past.EXTERNAL_LIBRARY_EVIDENCE.context_scenarios,patch);
 assert.equal(ctx.moneyQuadReadings(x)[1].rangeOnly,false);
}
for(const patch of [{money_withheld_because:'Немає ціни'}, {signed_high_uah_per_ha:null},
 {signed_high_uah_per_ha:-1500},{money_stream:'UNAPPROVED'}]){
 const x=JSON.parse(untouched);Object.assign(x.component_assessments.rate_bipolar_2x2.past.EXTERNAL_LIBRARY_EVIDENCE.context_scenarios.conditional_money_valuation,patch);
 assert.equal(ctx.moneyQuadReadings(x)[1].rangeOnly,false);
}
console.log('PASS: admitted complete LOW ranges shown without averaging, input mutation or bypassing money gates');

// A no-penalty status never becomes a zero causal effect in the payload.
for(const state of ['NO_MISMATCH_DETECTED','NEAR_BOUNDARY_NO_NUMERIC']){
 const x=JSON.parse(massBefore),e=x.component_assessments.rate_expert_response;
 e.recorded_rate=4000000;
 const c=x.component_assessments.rate_bipolar_2x2.past.EXTERNAL_LIBRARY_EVIDENCE;
 c.owner_money_valuation.signed_uah_per_ha=null;c.owner_expert_assessment={rule_id:'APPROVED',state};
 const original=JSON.stringify(x),row=ctx.moneyQuadReadings(x)[1];
 assert.equal(row.value,null);assert.equal(row.noPenalty,true);
 assert.match(ctx.supportedMoneyMarkup(x),/Норма висіву в допустимих межах/);
 assert.equal(JSON.stringify(x),original);
 e.recorded_rate=null;assert.equal(ctx.moneyQuadReadings(x)[1].noPenalty,false);
}
const normalD2={direction_key:'sowing',component_assessments:{d2_client_projection:{
 J:{class:'CORE',penalty_flag:'NO',blockers:[]},cells:{S_external:{
 value_uah_per_ha:null,value_t_ha:null,approval_state:'OWNER_APPROVED_EXPERT_LOW',
 reason:'NO_CONTRAST_NO_PENALTY',blockers:['NO_CONTRAST_NO_PENALTY']}}}}};
const normalOriginal=JSON.stringify(normalD2);
assert.equal(ctx.moneyQuadReadings(normalD2)[1].noPenalty,true);
assert.equal(ctx.moneyQuadReadings(normalD2)[3].noPenalty,false,'past is not future');
assert.match(ctx.supportedMoneyMarkup(normalD2),/Строк сівби в допустимих межах/);
assert.equal(JSON.stringify(normalD2),normalOriginal);
for(const patch of [{class:'UNKNOWN'},{penalty_flag:'YES'},{blockers:['MISSING_WEATHER']}]){
 const x=JSON.parse(normalOriginal);Object.assign(x.component_assessments.d2_client_projection.J,patch);
 assert.equal(ctx.moneyQuadReadings(x)[1].noPenalty,false);
}
console.log('PASS: normal-practice status separated from absent yield effects, source payload and future scenario unchanged');

const intervalD2=JSON.parse(normalOriginal),ic=intervalD2.component_assessments.d2_client_projection.cells.S_external;
Object.assign(ic,{state:'COMPUTED_INTERVAL_RANGE',reason:'INTERVAL_RANGE_ONLY',units:'UAH_PER_HA',range_complete:true,low:-300,high:-100,evidence_strength:'LOW'});
assert.equal(ctx.moneyQuadReadings(intervalD2)[1].rangeOnly,true);
assert.match(ctx.supportedMoneyMarkup(intervalD2),/-300 … -100/);
ic.units='T_HA';assert.equal(ctx.moneyQuadReadings(intervalD2)[1].rangeOnly,false,'tonnes cannot be shown as hryvnias');
ic.units='UAH_PER_HA';ic.range_complete=false;assert.equal(ctx.moneyQuadReadings(intervalD2)[1].rangeOnly,false);

const calendar={sowing_date:{factual_single_day:'2025-09-23'},J:{class:'CORE',
 assessed_window_basis:'PRIOR_WEATHER_SELECTED_HORIZON',assessed_acceptable_from:'2025-09-10',
 assessed_core_from:'2025-09-20',assessed_core_to:'2025-09-25',assessed_acceptable_to:'2025-10-01'}};
const calendarHTML=ctx.sowingWindowMarkup({factual_date:'2025-09-23'},calendar);
assert.match(calendarHTML,/20.09–25.09/);assert.match(calendarHTML,/10.09–01.10/);
assert.match(calendarHTML,/Фактична дата в допустимому діапазоні/);
assert(!calendarHTML.includes('не показуємо'));
assert.match(ctx.sowingWindowMarkup({},{}),/відхилення в днях не показуємо/);
const invalidWindow=JSON.parse(JSON.stringify(calendar));invalidWindow.J.assessed_core_from='2026-09-20';
assert.equal(ctx.assessedSowingWindow(invalidWindow),null);
const soyWindow={context:{crop:'Соя'},sowing_date:{factual_single_day:'2025-05-11'},J:{
  class:'OUTSIDE',calendar_ceiling_rule:'D2_SOY_CALENDAR_CEILING_V1',
  assessed_window_basis:'PRIOR_WEATHER_AND_SOY_CALENDAR_CEILING',
  assessed_acceptable_from:'2025-04-25',assessed_core_from:'2025-05-03',
  assessed_core_to:'2025-05-10',assessed_acceptable_to:'2025-05-10'}};
const soyHTML=ctx.sowingWindowMarkup({factual_date:'2025-05-11'},soyWindow);
assert.match(soyHTML,/допустимий діапазон обмежено 10.05/);
assert.match(soyHTML,/1 дн. після завершення/);
assert(!soyHTML.includes('Фактична дата в допустимому діапазоні'));
const unboundSoy=JSON.parse(JSON.stringify(soyWindow));unboundSoy.J.calendar_ceiling_rule='UNBOUND';
assert.equal(ctx.assessedSowingWindow(unboundSoy),null);
const coldSoy=JSON.parse(JSON.stringify(soyWindow));delete coldSoy.J.assessed_window_basis;
for(const key of ['assessed_acceptable_from','assessed_core_from','assessed_core_to','assessed_acceptable_to'])delete coldSoy.J[key];
assert.match(ctx.sowingWindowMarkup({factual_date:'2025-05-11'},coldSoy),/Повного погодного вікна до цієї межі/);
