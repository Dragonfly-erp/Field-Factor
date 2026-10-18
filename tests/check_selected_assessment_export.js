'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const context={window:{addEventListener(){}},location:{search:''},sessionStorage:{getItem(){return null;}},URLSearchParams};
vm.createContext(context);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,selectedAssessmentExport};'),context);
const ui=context.window.Фактор03,s=ui.state;
const fixture=JSON.parse(fs.readFileSync('tests/fixtures/d2_r2_3_visual_contract.json','utf8')).navigation_examples;
for(const example of fixture.cases){
  const payload=JSON.parse(JSON.stringify(fixture.payloads[example.payload]));
  s.field=payload.canonical_field_id;s.screen03={fieldId:s.field,status:'ready',payload};
  s.eventSelectionMode=example.mode;s.selectedEventId=example.event_id||null;s.assessmentRevision=null;
  const exported=ui.selectedAssessmentExport();
  if(example.expected_state){assert.equal(exported,null,example.id);continue;}
  assert(exported,example.id);assert.equal(exported.selected_event.harvest_season,example.expected_year);
  assert.equal(exported.d2_projection.context.harvest_season,example.expected_year);
  assert.equal(exported.schema,'fieldfactor.selected-assessment-export/v2');
  // Експорт мусить нести походження обраної оцінки, і саме її, а не
  // версію застосунку, який вивантажує. Для записів без провенансу —
  // явна відсутність замість вигаданого SHA.
  assert.ok(exported.provenance,'export must carry provenance');
  assert.ok('code_commit' in exported.provenance);
  assert.equal(exported.provenance_is_of_the_run_that_produced_the_assessment,true);
  assert.equal(exported.season_assessment?.season||example.expected_year,example.expected_year);
  assert(!('seasons' in exported));assert(!('historical_portrait' in exported));
  const saved=JSON.stringify(exported);payload.event_bindings.length=0;
  assert.equal(JSON.stringify(exported),saved,'Downloaded snapshot must be detached from later changes');
  assert.equal(ui.selectedAssessmentExport(),null,'Invalid context cannot export another event');
}
const payload=JSON.parse(JSON.stringify(Object.values(fixture.payloads)[0]));
s.field=payload.canonical_field_id;s.screen03={fieldId:s.field,status:'ready',payload};
s.eventSelectionMode='AUTO_LATEST_TERMINAL';s.selectedEventId=null;
const id=payload.shared_selection.context.production_event_id;
const binding=payload.event_bindings.find(b=>b.event.production_event_id===id);
const projection=binding.season_index==null?binding.d2_projection:
  payload.seasons[binding.season_index].directions.find(d=>d.direction_key==='sowing').component_assessments.d2_client_projection;
projection.cells.S_external.value_uah_per_ha=0;projection.cells.F_external.value_uah_per_ha=null;
let exported=ui.selectedAssessmentExport();
assert.strictEqual(exported.d2_projection.cells.S_external.value_uah_per_ha,0);
assert.strictEqual(exported.d2_projection.cells.F_external.value_uah_per_ha,null);
s.assessmentRevision='a'.repeat(64);assert.equal(ui.selectedAssessmentExport(),null,'Archive revision must match');
payload.assessment_revision={revision_id:s.assessmentRevision,state:'ARCHIVED',recorded_at:'2026-01-01T00:00:00Z'};
exported=ui.selectedAssessmentExport();assert.equal(exported.assessment_mode,'ARCHIVED');
assert.equal(exported.assessment_revision.revision_id,s.assessmentRevision);
projection.context.harvest_season=1900;assert.equal(ui.selectedAssessmentExport(),null,'Foreign D2 context blocks export');
s.screen03.status='loading';assert.equal(ui.selectedAssessmentExport(),null,'Loading must not export stale amounts');
console.log('PASS: selected-event export, current/archived revisions, immutable snapshot, zero/null and invalid-context guards');
