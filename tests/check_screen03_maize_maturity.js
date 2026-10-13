'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const start=source.indexOf('  function d1MaizeMaturityMarkup(');
const end=source.indexOf('  function d1GenoCell(',start);
assert(start>=0&&end>start);
const c={isApiNumber:x=>typeof x==='number'&&Number.isFinite(x),
  esc:v=>String(v??'').replace(/[&<>"']/g,x=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[x]))};
vm.createContext(c);vm.runInContext(source.slice(start,end)+';globalThis.render=d1MaizeMaturityMarkup;',c);
const unknown={state:'INSUFFICIENT',reason_code:'MATURITY_GROUP_NOT_QUALIFIED',loss_percent:null,
  weather_knowledge_cutoff:'2026-10-13',climate:{scenarios:[]}};
let html=c.render(unknown);
assert(html.includes('Штраф не призначено'));
assert(html.includes('не доводить нульового впливу'));
assert(!html.includes('3–5%'));
html=c.render({...unknown,state:'MISMATCH_LOW',loss_percent:{min:3,max:5,central:null}});
assert(html.includes('3–5%'));assert(html.includes('Центральне значення не визначене'));
assert(html.includes('Тонни й гривні цим методом не визначені'));
html=c.render({...unknown,state:'FIT',reason_code:null});
assert(!html.includes('0%'));assert(!html.includes('3–5%'));
html=c.render({...unknown,qualification:{assignment:{assignment_evidence:{source:'<script>bad</script>'}}}});
assert(!html.includes('<script>'));assert(html.includes('&lt;script&gt;'));
const row={from_year:2006,to_year:2025,sowing_md:'05-05',frost_threshold_c:-2.2,n:20,n_expected:20,
  median:1300,quantiles:{'0.1':1100,'0.9':1500},f_L:.8,f_U:.2};
html=c.render({...unknown,state:'BORDERLINE',scenarios:Array(12).fill(row),
  historical_interpretation:'CURRENT_CLIMATE_CONDITIONAL_FUTURE_NOT_FORECAST'});
assert(html.includes('сценарії (12)'));assert(html.includes('2006–2025'));
assert(html.includes('80% / 20%'));assert(html.includes('не прогноз погоди'));
assert(source.includes('d1MaizeMaturityMarkup(cell.maturity_assessment)'));
console.log('PASS: maize LOW unknowns, conditional interval, provenance, 12 scenarios and escaped sources');
