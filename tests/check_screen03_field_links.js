'use strict';
// Exercise the real render selection path, including stale season state.
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8').replace(/\r\n/g,'\n');
const helperStart=source.indexOf('  function resolveFieldReference(');
const helperEnd=source.indexOf('  function pilotEligible(',helperStart);
const renderStart=source.indexOf('  function render(d) {');
const renderEnd=source.indexOf('    const gate=',renderStart);
const context={URLSearchParams,state:{field:'F_A',type:'all',query:'',soil:false,operations:false},
 location:{search:''},source:null,remember(){},
 allFields(){return context.source.поля;},pilotFields(){return context.source.поля;},
 sortedFields(){return context.source.поля.filter(f=>!context.state.query||f.н.includes(context.state.query));}};
vm.createContext(context);
if(helperStart>=0)vm.runInContext(source.slice(helperStart,helperEnd),context);
vm.runInContext(source.slice(renderStart,renderEnd)+'}',context);
const data={поля:[{id:'F_A',н:'001'},{id:'F_B',н:'002'}]};
function open(ref){context.location.search=ref===null?'':'?поле='+encodeURIComponent(ref);context.render(data);return context.state.field;}
assert.equal(open('002'),'F_B','short field link must open the requested field');
context.state.screen03Season=2023;context.state.factorSeason=2023;context.state.decisionChild='rate';
assert.equal(open('F_A'),'F_A');
assert.equal(context.state.screen03Season,null);assert.equal(context.state.factorSeason,null);
assert.equal(context.state.decisionChild,null);
context.state.screen03Season=2025;open('F_A');assert.equal(context.state.screen03Season,2025,'repaint preserves selected season');
assert.equal(open('1'),null,'leading zeros are identity, not a number to coerce');
assert.equal(open('unknown'),null,'invalid link must never fall back to another field');
assert.equal(context.state.fieldRequestProblem.state,'NOT_FOUND');
assert.equal(context.state.fieldListCollapsed,false,'navigator remains available for recovery');
data.поля.push({id:'F_C',н:'002'});
assert.equal(open('002'),null,'duplicate display numbers must not choose arbitrarily');
assert.equal(context.state.fieldRequestProblem.state,'AMBIGUOUS');
assert.equal(open('F_B'),'F_B','canonical identity still resolves duplicate labels');
data.поля.push({id:'F_D',н:'F_A'});assert.equal(open('F_A'),'F_A','canonical identity takes precedence');
open('F_B');context.state.query='002';assert.equal(open('001'),'F_A','old filters cannot override a direct link');
assert.equal(context.state.query,'');
context.state.query='002';open('F_A');assert.equal(context.state.query,'002','repaint does not erase a search');
context.state.query='';
open('unknown');assert.equal(open(null),'F_A','no field parameter may choose the default');
const dossierStart=source.indexOf('  function dossier() {');
const dossierEnd=source.indexOf('    const visible=',dossierStart);
context.field=()=>null;context.esc=v=>String(v).replaceAll('<','&lt;').replaceAll('>','&gt;');
vm.runInContext(source.slice(dossierStart,dossierEnd)+'}',context);
context.state.fieldRequestProblem={state:'NOT_FOUND',reference:'<bad>'};
const html=context.dossier();assert(html.includes('id="е03-dossier"'));
assert(!html.includes('<bad>'));assert(html.includes('&lt;bad&gt;'));
console.log('PASS field links: exact identity, unique display number, unknown, ambiguity, season reset and filter recovery');
