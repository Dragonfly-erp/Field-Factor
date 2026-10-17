'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const pending=[];
const c={window:{addEventListener(){}},location:{search:'?господарство=SYNTH'},sessionStorage:{getItem(){return null;}},URLSearchParams,
  С:{екран:'03'},document:{getElementById(){return null;}},Ф04:{профілі:{}},
  fetch:url=>new Promise(resolve=>pending.push({url,resolve}))};
vm.createContext(c);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,loadScreen03,refreshAssessment,loadAssessmentHistory,assessmentHistoryMarkup,checkAssessmentFreshness,resetFieldContext,d1RatePairMarkup,d1RateClarificationMarkup};'),c);
const ui=c.window.Фактор03,s=ui.state;
const settle=async(i,raw)=>{pending[i].resolve({ok:true,json:async()=>raw});await new Promise(resolve=>setImmediate(resolve));};
const payload={canonical_field_id:'SYNTH_F1',source_revision:'source-a',seasons:[],assessment_revision:{state:'SAVED',recorded_at:'2026-01-01T00:00:00Z'}};
(async()=>{
  s.field='поле бази №1';ui.loadScreen03(s.field);await settle(0,{екран_03:payload});
  s.eventSelectionMode='EXPLICIT_EVENT';s.selectedEventId='logical-old-event';
  ui.checkAssessmentFreshness();await settle(1,{є:true,source_revision:'source-b'});
  assert.equal(pending.length,3,'Changed source must fetch a new assessment');
  assert.equal(s.screen03.payload,null,'Stale money must disappear while refresh is pending');
  const newer={...payload,source_revision:'source-b'};
  await settle(2,{екран_03:newer});
  assert.equal(s.selectedEventId,'logical-old-event','Explicit logical selection must survive refresh');
  const revision='a'.repeat(64);
  ui.refreshAssessment(revision);
  assert(pending[3].url.includes('екран-03-історія'));
  assert.equal(new URL(pending[3].url,'http://localhost').searchParams.get('поле'),'SYNTH_F1',
    'Archived lookup must resolve a visible mask to the canonical field');
  await settle(3,{екран_03:{...payload,assessment_revision:{...payload.assessment_revision,state:'ARCHIVED'}}});
  assert(ui.assessmentHistoryMarkup().includes('Архівна оцінка'));
  assert.equal(ui.d1RatePairMarkup({component_assessments:{rate_comparison:{}}}), '');
  assert.equal(ui.d1RateClarificationMarkup({}), '');
  await ui.checkAssessmentFreshness();assert.equal(pending.length,4,'An old assessment cannot silently become current');
  ui.refreshAssessment();assert.equal(s.screen03.payload,null);
  await settle(4,{екран_03:newer});
  assert(ui.assessmentHistoryMarkup().includes('Поточна оцінка'));
  ui.loadAssessmentHistory();ui.resetFieldContext('OTHER');
  await settle(5,{є:true,revisions:[{revision_id:revision}]});
  assert.equal(s.assessmentHistory,null,'Late history response belongs to the old field');
  assert.equal(s.assessmentRevision,null);
  console.log('PASS: source refresh, explicit selection, canonical archive, read-only mode and late-history guard');
})().catch(error=>{console.error(error);process.exitCode=1;});
