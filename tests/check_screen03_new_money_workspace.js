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
