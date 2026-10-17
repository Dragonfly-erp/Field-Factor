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
vm.runInContext(source.slice(source.indexOf('  function d1SignedMoney('),source.indexOf('  function d1ConditionalMoneyMarkup(')),ctx);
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

assert.match(source,/function newWorkspace\(\) \{\s*if\(state\.tab!=='money'\)return '';/);
assert.match(source,/state\.tab==='money'\?`\$\{newWorkspace\(\)\}/);
assert.match(source,/Старий екран/);
assert.match(css,/\.е03-new-main\.is-field-list-collapsed\{grid-template-columns:48px minmax\(0,1fr\)/);
console.log('PASS: new money workspace keeps four independent D1/D2 readings, zero vs absence, old screen and full-width collapse');
