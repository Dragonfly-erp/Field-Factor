'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const c={window:{addEventListener(){}},location:{search:''},sessionStorage:{getItem(){return null;}},URLSearchParams,
  Ф04:{профілі:{demo:{сезони:[]}}}};
vm.createContext(c);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,selectedApiSeason,selectedEventBinding,selectedD2,d2Money,d2SowingMarkup,d2PetalMoneyMarkup,decisionDisplayAssessment,historicalPortraitMarkup};'),c);
const ui=c.window.Фактор03,s=ui.state;
const event=(id,year)=>({production_event_id:id,harvest_season:year,crop:'Соя'});
const cell={value_t_ha:-.1,value_uah_per_ha:-800,low:-1600,high:0,units:'UAH_PER_HA',evidence_strength:'LOW',
  reason_text:'',baseline_in_words:'умовне порівняння',range_complete:true};
const direction=year=>({direction_key:'sowing',component_assessments:{d2_client_projection:{context:{crop:'Соя',harvest_season:year},
  J:{class:'OUTSIDE'},cells:{S_external:cell,F_external:{...cell,value_t_ha:.2,value_uah_per_ha:1600}},sowing_date:{factual_single_day:year+'-05-01'}}}});
const seasons=[{season:2024,crop:'Соя',directions:[direction(2024)]},{season:2026,crop:'Соя',directions:[direction(2026)]}];
const payload={seasons,shared_selection:{context:{production_event_id:'new'},events:[event('old',2024),event('new',2026)]},
  event_bindings:[{event:event('old',2024),season_index:0},{event:event('new',2026),season_index:1}]};
s.field='demo';s.screen03={fieldId:'demo',status:'ready',payload};
assert.equal(ui.selectedApiSeason().season,2026,'default follows canonical latest, not array order');
assert.equal(ui.selectedD2().projection.context.harvest_season,2026);
s.eventSelectionMode='EXPLICIT_EVENT';s.selectedEventId='old';
assert.equal(ui.selectedApiSeason().season,2024);
assert.equal(ui.selectedD2().projection.context.harvest_season,2024,'D2 must follow the same explicit event as D1/Y4');
s.petalViewMode='HISTORICAL_PORTRAIT';assert.equal(s.selectedEventId,'old');
s.petalViewMode='SEASON';assert.equal(ui.selectedApiSeason().season,2024);
s.selectedEventId='deleted';assert.equal(ui.selectedApiSeason(),null);assert.equal(ui.selectedD2().selection_state,'INVALID_SELECTED_EVENT');
assert.equal(s.factorSeason,'','invalid event clears the older factor season');
s.eventSelectionMode='AUTO_LATEST_TERMINAL';payload.shared_selection.context.production_event_id='old';
assert.equal(ui.selectedApiSeason().season,2024,'AUTO is reevaluated on a new payload');
payload.shared_selection.context.production_event_id='new';
payload.event_bindings[1].season_index=null;payload.event_bindings[1].d2_projection=direction(2026).component_assessments.d2_client_projection;
assert.equal(ui.selectedApiSeason(),null,'missing Y4/season view cannot fall back');
assert.equal(ui.selectedD2().projection.context.harvest_season,2026);
const savedProjection=payload.event_bindings[1].d2_projection;delete payload.event_bindings[1].d2_projection;
assert.equal(ui.selectedD2().selection_state,'UNSUPPORTED_EVENT_VIEW');
assert.equal(ui.selectedD2().projection.context.harvest_season,2026);
payload.event_bindings[1].d2_projection=savedProjection;
for(const v of [null,undefined,'',false,NaN,Infinity])assert.equal(ui.d2Money(v),null);
assert(ui.d2Money(-.1).includes('<10'));assert(ui.d2Money(0).includes('0 грн/га'));
const html=ui.d2SowingMarkup(ui.selectedD2());
assert.equal((html.match(/data-d2-cell=/g)||[]).length,4);
assert(html.includes('800 грн/га')&&html.includes('LOW')&&html.includes('Діапазон сценаріїв'));
assert(!html.includes('т/га т/га'));
assert(ui.d2PetalMoneyMarkup(direction(2026)).includes('800 грн/га'));
assert.equal(ui.decisionDisplayAssessment(direction(2026)).state,'LIMITING');
console.log('PASS: shared event, invalid selection, current snapshot, independent monetary readings and honest small values');
