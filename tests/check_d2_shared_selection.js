'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const c={window:{addEventListener(){}},location:{search:''},sessionStorage:{getItem(){return null;}},URLSearchParams,
  Ф04:{профілі:{demo:{сезони:[]}}}};
vm.createContext(c);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,loadScreen03,selectedApiSeason,selectedEventBinding,selectedD2,d2Money,d2SowingMarkup,d2PetalMoneyMarkup,decisionDisplayAssessment,historicalPortraitMarkup};'),c);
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
assert(html.includes('800 грн/га')&&html.includes('Діапазон сценаріїв'));
assert(!/\bLOW\b/.test(html),'D2 must not expose its internal evidence code');
assert(!html.includes('т/га т/га'));
assert(ui.d2PetalMoneyMarkup(direction(2026)).includes('800 грн/га'));
assert.equal(ui.decisionDisplayAssessment(direction(2026)).state,'LIMITING');
// C11: a new snapshot may revise facts, but must keep a valid explicit event.
const originalPayload=payload;
const revised=JSON.parse(JSON.stringify(payload));
revised.data_snapshot_id='synthetic-revision-b';
revised.seasons[0].directions[0].component_assessments.d2_client_projection.cells.S_external.value_uah_per_ha=-1200;
s.screen03.payload=revised;s.eventSelectionMode='EXPLICIT_EVENT';s.selectedEventId='old';
assert.equal(ui.selectedApiSeason().season,2024);
assert.equal(ui.selectedD2().projection.cells.S_external.value_uah_per_ha,-1200);
assert.equal(originalPayload.seasons[0].directions[0].component_assessments.d2_client_projection.cells.S_external.value_uah_per_ha,-800,
  'revalidation must not mutate a previous snapshot');
// V06/C01: even a malformed binding must not paint another event's money.
revised.event_bindings[0].season_index=1;
assert.equal(ui.selectedApiSeason(),null,'a binding to another season is not the selected event');
assert.equal(ui.selectedD2().selection_state,'INVALID_SELECTED_EVENT');
revised.event_bindings[0].season_index=0;
const projection=revised.seasons[0].directions[0].component_assessments.d2_client_projection;
projection.context.harvest_season=2026;
assert.equal(ui.selectedD2().selection_state,'UNSUPPORTED_EVENT_VIEW','D2 projection must match the selected event');
assert(!ui.d2PetalMoneyMarkup(revised.seasons[0].directions[0]).includes('грн/га'),
  'mismatched projection must not leave old money on the petal');
assert.equal(ui.decisionDisplayAssessment(revised.seasons[0].directions[0]).state,'UNKNOWN');
projection.context.harvest_season=2024;
assert(ui.d2PetalMoneyMarkup(revised.seasons[0].directions[0]).includes('200 грн/га'));
projection.context.sowing_event_id='foreign-event';
assert.equal(ui.selectedD2().selection_state,'UNSUPPORTED_EVENT_VIEW');
delete projection.context.sowing_event_id;
revised.event_bindings[0].event.input_snapshot_id='stale-snapshot';
revised.shared_selection.events[0].input_snapshot_id='stale-snapshot';
assert.equal(ui.selectedApiSeason(),null,'an internally coherent but stale event binding cannot represent a new snapshot');
delete revised.event_bindings[0].event.input_snapshot_id;
delete revised.shared_selection.events[0].input_snapshot_id;
revised.event_bindings.push(revised.event_bindings[0]);
assert.equal(ui.selectedApiSeason(),null,'duplicate event bindings are ambiguous');
revised.event_bindings.pop();
s.screen03.payload=originalPayload;
const navigation=JSON.parse(fs.readFileSync('tests/fixtures/d2_r2_3_visual_contract.json','utf8')).navigation_examples;
for(const example of navigation.cases){
  const p=navigation.payloads[example.payload];
  s.field=p.canonical_field_id;s.screen03={fieldId:s.field,status:'ready',payload:p,requestId:0};
  s.eventSelectionMode=example.mode;s.selectedEventId=example.event_id||null;
  const selected=ui.selectedD2();
  if(example.expected_state)assert.equal(selected.selection_state,example.expected_state,example.id);
  else {
    assert.equal(selected.projection.context.harvest_season,example.expected_year,example.id);
    if('expected_date' in example)assert.equal(selected.projection.sowing_date.factual_single_day||null,example.expected_date,example.id);
  }
  if(example.expected_portrait_events){
    s.petalViewMode='HISTORICAL_PORTRAIT';
    assert.equal(p.historical_portrait.terminal_event_count,example.expected_portrait_events);
    assert(ui.historicalPortraitMarkup(p).includes('Історичний портрет'));
    s.petalViewMode='SEASON';assert.equal(ui.selectedD2().projection.context.harvest_season,example.expected_year);
  }
}
assert(ui.d2Money(navigation.value_semantics.zero.value_uah_per_ha).includes('0 грн/га'));
assert.equal(ui.d2Money(navigation.value_semantics.missing.value_uah_per_ha),null);
(async()=>{
  // C09: exercise the real asynchronous loader; resolve A after B, then an
  // older request for the same field after its newer generation.
  c.С={екран:'not-03'};
  const pending=[];
  c.fetch=url=>new Promise(resolve=>pending.push({url,resolve}));
  const settle=async(index,payload)=>{
    pending[index].resolve({ok:true,json:async()=>({екран_03:payload})});
    await new Promise(resolve=>setImmediate(resolve));
  };
  const payloadA=JSON.parse(JSON.stringify(originalPayload));
  const payloadB=JSON.parse(JSON.stringify(originalPayload));
  payloadA.data_snapshot_id='synthetic-a';payloadB.data_snapshot_id='synthetic-b';
  s.eventSelectionMode='AUTO_LATEST_TERMINAL';s.selectedEventId=null;
  s.field='SYNTHETIC-ASYNC-A';s.screen03={fieldId:null,status:'idle',requestId:0};
  ui.loadScreen03(s.field);
  s.field='SYNTHETIC-ASYNC-B';ui.loadScreen03(s.field);
  await settle(1,payloadB);
  assert.strictEqual(s.screen03.payload,payloadB);
  await settle(0,payloadA);
  assert.strictEqual(s.screen03.payload,payloadB,'late field A must not overwrite field B');
  s.field='SYNTHETIC-ASYNC-C';ui.loadScreen03(s.field);
  s.screen03={fieldId:null,status:'idle',payload:null,requestId:s.screen03.requestId+1};
  ui.loadScreen03(s.field);
  await settle(3,payloadB);await settle(2,payloadA);
  assert.strictEqual(s.screen03.payload,payloadB,'older request generation must not replace a newer snapshot');
  console.log('PASS: shared event, invalid selection, revised snapshot, context mismatch, async request guards and independent monetary readings');
})().catch(error=>{console.error(error);process.exitCode=1;});
