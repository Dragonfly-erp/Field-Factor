/* A browser-visible strict P2 booking needs the SAME accepted Y4/Y0.
   This runs the actual Screen03 renderer with synthetic private-free data. */
'use strict';
const fs=require('fs');
const vm=require('vm');
const assert=require('assert');
const code=fs.readFileSync('app/web/звіт-03.js','utf8');
const begin=code.indexOf('  function signedYieldMarkup() {');
const end=code.indexOf('  function evidenceMarkup(',begin);
assert(begin>=0&&end>begin,'rendered signed season function exists');

function render(attribution){
  const season={
    crop:'Пшениця озима',season:2025,
    signed_yield:{actual_yield_t_ha:3,reference_t_ha:4,
      signed_deviation_t_ha:-1,shortfall_t_ha:1,
      reference_status:'REFERENCE_DIAGNOSTIC_ONLY'},
    historical_attribution:attribution
  };
  const ctx={
    Number,String,Object,Array,Math,Set,isFinite,
    currentPayload:()=>({schema:'synthetic'}),
    selectedApiSeason:()=>season,
    state:{seasonAlignment:'aligned'},
    screen03StatusMarkup:()=>'',apiText:v=>typeof v==='string'?v:'',
    /* Зріз рендерера кличе `apiLabel`, а контекст його не давав — тому
       сторожа падала `ReferenceError` ще до першого твердження, тобто в
       CI вона нічого не перевіряла. Стаб повторює СПРАВЖНІЙ запасний
       шлях `apiLabel` (ключ без підкреслень), а не вигадує підпис:
       жодне з тверджень на підпис не спирається — «Історична фізична
       атрибуція» зашита в шаблоні рендерера. */
    apiLabel:key=>String(key||'').replace(/_/g,' '),
    apiNumber:v=>v==null?'невідомо':String(v),
    signedApiNumber:v=>v==null?'невідомо':String(v),
    isApiNumber:v=>v!==undefined&&v!==null&&Number.isFinite(Number(v)),
    mini:(label,value)=>'<span>'+label+' : '+value+'</span>',
    esc:value=>String(value??'').replace(/[&<>"']/g,
       char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
    seasonPickerMarkup:()=>'',seasonAlignmentMarkup:()=>'',
    valuationMarkup:()=>'',coverageMarkup:()=>'',
  };
  vm.createContext(ctx);
  vm.runInContext(code.slice(begin,end),ctx);
  return ctx.signedYieldMarkup();
}
const unverified=render({
  state:'P2_SOURCE_PROVISIONAL_NOT_CANONICAL',
  strict_attributed_t_ha:null,strict_unattributed_t_ha:null,
  source_p2_unverified_physical:{
      reported_attributed_t_ha:.4,reported_unattributed_t_ha:.6}});
assert.match(unverified,/лише як діагностику/);
assert.match(unverified,/Сувору історичну атрибуцію не підтверджено/);
assert.doesNotMatch(unverified,/<b>Історична фізична атрибуція<\/b>/);
assert.doesNotMatch(unverified,/P2_SOURCE_PROVISIONAL_NOT_CANONICAL/);
const accepted=render({state:'AVAILABLE',
    strict_attributed_t_ha:.4,strict_unattributed_t_ha:.6});
assert.match(accepted,/Історична фізична атрибуція/);
assert.doesNotMatch(accepted,/Сувору історичну атрибуцію не підтверджено/);
console.log('PASS: Screen03 visible P2 strict claims need accepted Y4/Y0 authority');
