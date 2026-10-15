/* Behavioral guard for the two primary D1 numbers on Screen 03.
   It executes the real frontend helpers against synthetic direction
   payloads; no real field identity, geometry or private farm row is used.

   The boundary it protects: the orientative historical shortfall and the
   conditional gross potential are rendered as TWO separate cards, in
   Ukrainian, with UAH/ha first and t/ha second; a null is rendered as a
   named unknown and never as a zero; and the screen never prescribes a
   seeding rate or a named hybrid. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
/* Зріз починається зі СЛОВНИКА ПРИЧИН: він живе вище за першого свого
   читача, бо `valuationMarkup` теж називає стани воріт українською. */
const begin=source.indexOf('  const d1Reasons={');
const end=source.indexOf('  function effectMarkup(direction) {',begin);
assert(begin>=0&&end>begin,'the D1 renderer helpers must be present');
const context={
  Set, Number, String, Object, Array, Math, isFinite,
  esc:value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
  isApiNumber:value=>value!==null&&value!==undefined&&Number.isFinite(Number(value)),
};
vm.createContext(context);
/* Дерево рішень · чиста дані-декларація. `d1RateChildren` читає дитини
   саме з нього, щоб другий список не розійшовся з деревом, тому зріз
   рендерерів без дерева вже не виконується. */
const treeBegin=source.indexOf('  const decisionGroups = [');
const treeEnd=source.indexOf('\n  ];',treeBegin);
assert(treeBegin>=0&&treeEnd>treeBegin,'the decision tree declaration must be present');
vm.runInContext(source.slice(treeBegin,treeEnd+5),context);
vm.runInContext(source.slice(begin,end),context);

const EFFECT='effect.d1.hybrid_and_seeding_rate';
function direction(effect,scenario,key='hybrid'){
  return {direction_key:key,
    effect_estimates:effect?[effect]:[],
    conditional_scenarios:scenario?[Object.assign({is_d1_scenario:true},scenario)]:[]};
}

/* 1 · ОБИДВА ЧИСЛА Є · гривня головна, тонни поруч, частка недобору видна */
const повний=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:0.3,
   orientative_diagnostic_uah_per_ha:'2160.00',
   percent_of_the_y4_shortfall_explained:0.1875,
   evidence_class:'LOCAL_OBSERVATIONAL_ASSOCIATION'},
  {d1_component:'GENOTYPE',conditional_delta_y:0.3,
   preplanning_state:'VALUED',preplanning_gross_uah_per_ha:'2160.00'}));
assert.match(повний,/Орієнтовний історичний недобір/,'the red number must be named in Ukrainian');
assert.match(повний,/Умовний валовий потенціал/,'the green number must be named in Ukrainian');
assert.match(повний,/грн\/га/,'UAH per hectare must be the prominent unit');
assert.match(повний,/т\/га/,'tonnes per hectare must remain visible as the secondary unit');
assert.match(повний,/19% від показаного недобору/u,'the observational share must be explicit');
assert.match(повний,/не доведена частка втрати від сорту чи норми висіву/u,'LOW association cannot appear as proven causal loss');
assert.doesNotMatch(повний,/Це 19% недобору цього сезону/u,'the old misleading causal-sounding claim is forbidden');
assert.match(повний,/спостережувана асоціація/,'the source must be honestly described as a local observational association');
assert.match(повний,/не складаються/,'the screen must say the two numbers are not added together');
assert.match(повний,/не повернення історичного недобору/,'the forward number must not read as a recovered loss');
assert.match(повний,/не відняті/,'the screen must state that input costs are not subtracted');
assert.doesNotMatch(повний,/ESTIMATED|GLOBAL_MATCHED_TRANSFER|LOCAL_OBSERVATIONAL_ASSOCIATION|VALUED|SEEDING_DENSITY/,'no machine state may reach the reader');

/* 1b · LOW OBSERVATION IS NOT FUTURE GROSS POTENTIAL.
   This check must use the REAL D1 scenario status, not a fictitious
   conditional model, or the client silently promotes weak evidence. */
const пошуковий=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:0.3,
   orientative_diagnostic_uah_per_ha:null,
   evidence_class:'LOCAL_OBSERVATIONAL_ASSOCIATION'},
  {d1_component:'GENOTYPE',
   status:'LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO',
   exploratory_local_association_not_a_response_model:true,
   conditional_delta_y:0.42,
   preplanning_state:'SCENARIO_NOT_VALUATION_ELIGIBLE',
   preplanning_gross_uah_per_ha:null}));
assert.match(пошуковий,/Пошуковий орієнтир · не прогноз/,
  'a weak observational ratio must NOT be labeled gross future potential');
assert.match(пошуковий,/спостережувана різниця між групами полів/,
  'the client must identify the actual evidence origin');
assert.match(пошуковий,/0,42 т\/га/,
  'the exploratory numeric pattern remains visible, not erased');
assert.doesNotMatch(пошуковий,/Умовний валовий потенціал/,
  'LOW evidence cannot masquerade as an accepted response model');
assert.doesNotMatch(пошуковий,/грн\/га<\/strong>/,
  'no future UAH on an unvalidated response model');
const підтверджений=context.d1Markup(direction(null,
  {d1_component:'GENOTYPE',status:'MODELLED_TRANSFERRED',
   conditional_delta_y:0.5,preplanning_state:'VALUED',
   preplanning_gross_uah_per_ha:'3600.00'}));
assert.match(підтверджений,/Умовний валовий потенціал/,
  'a source-qualified response model keeps the prospective label');

/* 2 · ЧИСЛА НЕМА · показується НАЗВАНЕ невідоме, а не нуль */
const порожній=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'NOT_ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:null,
   orientative_diagnostic_uah_per_ha:null,
   why_not:'NO_COMPARABLE_LOCAL_CONTRAST_ARMS'},
  {d1_component:null,conditional_delta_y:null,
   preplanning_state:'NO_CONDITIONAL_DELTA_Y',blocked_reason:'NO_APPLICABLE_VERIFIED_WORLD_EVIDENCE'}));
assert.match(порожній,/Не встановлено/,'an absent number must read as not established');
assert.doesNotMatch(порожній,/>0 грн\/га</,'an unknown must never be rendered as zero money');
assert.match(порожній,/немає порівнянних полів|Перевіреного світового дослідження/,'the reason must be named in Ukrainian');
assert.doesNotMatch(порожній,/NO_COMPARABLE_LOCAL_CONTRAST_ARMS|NO_APPLICABLE_VERIFIED_WORLD_EVIDENCE/,'no machine reason code may reach the reader');

/* 3 · ЗАКОННИЙ НУЛЬ · це результат, і він НЕ видається за невідоме */
const нуль=context.d1Markup(direction(
  {effect_claim_id:EFFECT,
   status:'RECORDED_CHOICE_OUTPERFORMED_THE_COMPARED_ALTERNATIVE',
   diagnostic_contribution_to_yield_gap_t_ha:0.0,
   orientative_diagnostic_uah_per_ha:'0.00',
   evidence_class:'LOCAL_SEASON_CONTROLLED_PAIRED_CONTRAST'},
  {d1_component:'GENOTYPE',conditional_delta_y:0.0,
   preplanning_state:'VALUED',preplanning_gross_uah_per_ha:'0.00'}));
assert.match(нуль,/0 грн\/га/,'a legitimate zero must be rendered as zero, not hidden');
assert.doesNotMatch(нуль,/Не встановлено/,'a computed zero must not be reported as unknown');
assert.match(нуль,/кращим за порівняну альтернативу/,'a favorable recorded choice must be readable as a result');
assert.match(нуль,/той самий сезон/,'the local season-controlled basis must be readable');

/* Real-data regression: a worse alternative has a signed downside even when
   the separate positive-opportunity field is a computed zero. The screen
   must not turn that negative comparison into a prominent 0 UAH gain. */
const спад=context.d1Markup(direction(null,
  {d1_component:'GENOTYPE',status:'COMPUTED_ZERO',
   exploratory_local_association_not_a_response_model:true,
   conditional_delta_y:0,preplanning_gross_uah_per_ha:'0.00',
   signed_conditional_delta_y:-0.347445,
   possible_negative_signed_downside_t_ha:-0.347445}));
assert.match(спад,/Ризик зниження за порівняною альтернативою/,
  'a negative comparison must be named a risk, not a gain');
assert.match(спад,/<div class="risk">/,
  'a negative comparison must not keep the green gain card');
assert.match(спад,/−?[-−]0,35 т\/га/,
  'the measured negative contrast must survive in the main card');
assert.doesNotMatch(спад,/0 грн\/га<\/strong>/,
  'the clipped positive zero must not replace a negative comparison');

/* 4 · ПЕРЕВИЩЕННЯ ЕТАЛОНА · немає чого пояснювати, і це сказано прямо */
const перевищення=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'NO_Y4_SHORTFALL_TO_EXPLAIN',
   diagnostic_contribution_to_yield_gap_t_ha:0.0,
   orientative_diagnostic_uah_per_ha:'0.00'},
  {d1_component:'SEEDING_DENSITY',conditional_delta_y:0.42,
   preplanning_state:'VALUED',preplanning_gross_uah_per_ha:'3024.00'}));
assert.match(перевищення,/перевищило досяжний рівень/,'outperformance must be stated, not shown as a loss');
assert.match(перевищення,/3\s*024\s*грн\/га/u,'the forward scenario survives an absent historical shortfall');

/* 5 · БЕЗ ЦІНИ · фізика лишається, гривня — ні */
const безЦіни=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:0.3,
   orientative_diagnostic_uah_per_ha:null,
   valuation_state:'NO_PRICE_RECORD_FOR_THIS_CROP'},
  {d1_component:'GENOTYPE',conditional_delta_y:0.3,
   preplanning_state:'NO_PRICE_RECORD_FOR_THIS_CROP',preplanning_gross_uah_per_ha:null}));
assert.match(безЦіни,/0,30 т\/га/,'the physical estimate must survive a missing price');
assert.match(безЦіни,/Ціни цієї культури/,'the missing price must be named');
assert.doesNotMatch(безЦіни,/грн\/га<\/strong>/,'no UAH figure may appear without a price');

/* 5b · Y4 DIAGNOSTIC-ONLY · physical stays, red UAH stays absent */
const слабкийЕталон=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:0.3,
   orientative_diagnostic_uah_per_ha:null,
   valuation_state:'REFERENCE_NOT_MONEY_ELIGIBLE'},
  {d1_component:'GENOTYPE',conditional_delta_y:0.3,
   preplanning_state:'VALUED',preplanning_gross_uah_per_ha:'2160.00'}));
assert.match(слабкийЕталон,/0,30 т\/га/,'physical contrast remains visible');
assert.match(слабкийЕталон,/не має достатньої доказової опори/,'Y4 red-money gate must be explained in Ukrainian');
assert.doesNotMatch(слабкийЕталон.split('<div class="gain">')[0],/грн\/га<\/strong>/,'red-money card must not display unapproved money');
assert.doesNotMatch(слабкийЕталон,/REFERENCE_NOT_MONEY_ELIGIBLE/,'API state stays internal');
const непідтвердженийY4=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'RECORDED_CHOICE_OUTPERFORMED_THE_COMPARED_ALTERNATIVE',
   diagnostic_contribution_to_yield_gap_t_ha:0,
   orientative_diagnostic_uah_per_ha:null,
   valuation_state:'ACCEPTED_Y4_NOT_VERIFIED'},null));
assert.match(непідтвердженийY4,/Прийнятий знімок еталона Y4.*не підтверджено/u);
assert.doesNotMatch(непідтвердженийY4,/Причину відсутньої гривні не названо/u);

/* 5а · РЕАЛЬНИЙ СТАН ГОСПОДАРСТВА · ціна у спільній базі без належності.
   РЕГРЕСІЯ, знайдена на справжніх даних: фізичне число показувалось, а
   причина відсутньої гривні — НІ. Контракт вимагає названого `null`. */
const власністьЦіни=context.d1Markup(direction(
  {effect_claim_id:EFFECT,status:'ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:0.815,
   orientative_diagnostic_uah_per_ha:null,
   percent_of_the_y4_shortfall_explained:0.53268,
   valuation_state:'PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED',
   evidence_class:'LOCAL_OBSERVATIONAL_ASSOCIATION'},
  {d1_component:'GENOTYPE',conditional_delta_y:0.815,
   preplanning_state:'PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED',
   preplanning_gross_uah_per_ha:null}));
assert.match(власністьЦіни,/0,82 т\/га/u,'the physical estimate must stay visible');
assert.match(власністьЦіни,/53% від показаного недобору/u,'53% is only an observed magnitude ratio, not a causal share');
assert.match(власністьЦіни,/Гривня недоступна/u,'an absent UAH must say so');
assert.match(власністьЦіни,/не оголошує, якому господарству належить/u,'the real price-gate reason must be named in Ukrainian');
assert.match(власністьЦіни,/кабінеті цін/u,'the reader must learn where it is fixed');
assert.doesNotMatch(власністьЦіни,/PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED/,'no machine state may reach the reader');
assert.doesNotMatch(власністьЦіни,/Причину відсутньої гривні не названо/u,'this state must have a Ukrainian string, not the fallback');
/* І жодне речення не повторюється двічі. */
{
  const текст=власністьЦіни.replace(/<[^>]+>/g,' ').replace(/\s+/g,' ').trim();
  const речення=текст.split('.').map(s=>s.trim()).filter(s=>s.length>24);
  assert.strictEqual(new Set(речення).size,речення.length,'a reason sentence must not be repeated to the reader');
}
/* Кожен стан воріт, який бекенд УМІЄ видати, має український рядок —
   перевіряється поведінково, через сам рендер, а не через внутрішній
   хелпер: читачеві важить те, що він побачить. */
for(const стан of ['PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED','PRICE_VALUE_INVALID',
  'PRICE_PROVENANCE_INCOMPLETE','NO_PRICE_RECORD_FOR_THIS_CROP',
  'REFERENCE_NOT_MONEY_ELIGIBLE','NO_ELIGIBLE_PHYSICAL_SHORTFALL',
  'OUTPERFORMANCE_IS_NOT_VALUED_AS_LOSS','MISSING_SCENARIO_HORIZON',
  'SCENARIO_NOT_VALUATION_ELIGIBLE','NO_CONDITIONAL_DELTA_Y',
  'NO_INDEPENDENTLY_JUSTIFIED_YIELD_BASELINE_FOR_THE_SCENARIO',
  'RATE_RESPONSE_INSUFFICIENT_MATCHED_PEER_ARMS']){
  const рендер=context.d1Markup(direction(
    {effect_claim_id:EFFECT,status:'ESTIMATED',
     diagnostic_contribution_to_yield_gap_t_ha:0.5,
     orientative_diagnostic_uah_per_ha:null,valuation_state:стан},
    {d1_component:'GENOTYPE',conditional_delta_y:0.5,
     preplanning_state:стан,preplanning_gross_uah_per_ha:null}));
  assert.doesNotMatch(рендер,/Причину відсутньої гривні не названо/u,
    `${стан}: every gate state the backend can emit needs a Ukrainian string`);
  assert.doesNotMatch(рендер,new RegExp(стан),
    `${стан}: no machine state may reach the reader`);
}

/* 6 · ЦЕЙ БЛОК НАЛЕЖИТЬ ОДНОМУ НАПРЯМОВІ · решта вісьмох його не малює */
for(const key of ['sowing','rotation','nutrition','water','protection','tillage','liming','precision'])
  assert.strictEqual(context.d1Markup(direction({effect_claim_id:EFFECT,status:'ESTIMATED'},null,key)),'',
    `${key}: the D1 block belongs to the hybrid direction only`);
assert.strictEqual(context.d1Markup(direction(null,null)),'','without a D1 payload the block stays absent');

/* 6а · ТРИ ЕКОНОМІЧНІ ПОТОКИ · орієнтовний масштаб стоїть ПОРУЧ, а не
   замість канонічного числа, і ніде не вдає доведеної втрати. */
{
  const vmBegin=source.indexOf('  function valuationMarkup(season) {');
  const vmEnd=source.indexOf('  function coverageMarkup(payload,season) {',vmBegin);
  assert.ok(vmBegin>=0&&vmEnd>vmBegin,'the season valuation renderer must remain available');
  const vm={...context,
    quantityValue:v=>(v===null||v===undefined||v==='')?'—':String(v).replace('.',','),
    apiText:v=>{
      if(v===null||v===undefined||v==='')return '';
      if(typeof v==='object')return v.why||v.what||'';
      return String(v);
    }};
    require('node:vm').createContext(vm);
  /* Дерево рішень першим: `d1RateChildren` читає дитини з нього. */
  require('node:vm').runInContext(source.slice(treeBegin,treeEnd+5),vm);
  /* Далі словник причин і його хелпери, бо `valuationMarkup` називає
     стани воріт українською тим самим словником, що й картки D1. */
  require('node:vm').runInContext(source.slice(begin,end),vm);
  require('node:vm').runInContext(source.slice(vmBegin,vmEnd),vm);
  /* Канонічна гривня закрита попереднім відтворенням, фізичний розрив є. */
  const обидва=vm.valuationMarkup({
    historical_valuation:{state:'REFERENCE_IS_A_PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT',
      gross_shortfall_value_uah_per_ha:null,
      what_this_is:'gross value of the physical yield shortfall at the same-crop reference price',
      why:null},
    indicative_gap_valuation:{valuation_state:'VALUED',
      indicative_gap_uah_per_ha:'11016.00',physical_gap_t_ha:1.53,
      is_canonical_historical_value:false}});
  assert.match(обидва,/Орієнтовна вартість можливого недобору/u,'the third stream must be named in Ukrainian');
  assert.match(обидва,/11016,00 грн\/га|11016\.00 грн\/га/u,'the indicative amount must render');
  assert.match(обидва,/не доведена історична втрата/u,'it must say it is not a proven loss');
  assert.match(обидва,/не складається/u,'it must say it is never summed with the canonical value');
  assert.match(обидва,/1,53 т\/га|1\.53 т\/га/u,'the physical gap behind it must stay visible');
  assert.match(обидва,/Історична валова оцінка/u,'the canonical block must still be present');
  /* ЦІНА НА КАРТЦІ: ринкова гривня без датованого провенансу
     виглядала як доведений факт продажу. Показати джерело й припущення
     без сирих машинних кодів, а небезпечний URL не зробити посиланням. */
  const джерелоРинку=vm.valuationMarkup({
    historical_valuation:{state:'ACCEPTED_Y4_NOT_VERIFIED',
      gross_shortfall_value_uah_per_ha:null},
    indicative_gap_valuation:{
      valuation_state:'VALUED',indicative_gap_uah_per_ha:'11016.00',
      physical_gap_t_ha:1.53,
      price_gate:{
        price_uah_t:'7200', source:'UkrAgroConsult',
        source_url:'https://ukragroconsult.com/grain-prices/',
        as_of_date:'2026-10-05',delivery_basis:'EXW',
        vat_status:'ex VAT (working presentation)',
        source_vat_treatment:'SOURCE_DOES_NOT_STATE_VAT',
        ex_vat_assumption:'ASSUMED_EX_VAT_BECAUSE_SOURCE_IS_SILENT',
        price_class:'MARKET_REFERENCE',snapshot_version:'market/2026-10-05',
        is_an_actual_farm_sale:false}}});
  for(const обовязкове of [
    'Робоча ціна: 7200 грн/т',
    'ринкове котирування (не продаж господарства)',
    'UkrAgroConsult','2026-10-05','EXW',
    'ПДВ у джерелі не зазначено',
    'робоча ціна без ПДВ — припущення',
    'market/2026-10-05','низька',
    'https://ukragroconsult.com/grain-prices/'])
    assert.ok(джерелоРинку.includes(обовязкове),
      'indicative UAH must show source evidence: '+обовязкове);
  assert.doesNotMatch(джерелоРинку,/SOURCE_DOES_NOT_STATE_VAT|ASSUMED_EX_VAT_BECAUSE_SOURCE_IS_SILENT/);

  const xss=vm.valuationMarkup({
    historical_valuation:{state:'REFERENCE_NOT_MONEY_ELIGIBLE'},
    indicative_gap_valuation:{valuation_state:'VALUED',indicative_gap_uah_per_ha:'120.00',
      price_gate:{price_uah_t:'100',source:'Bad<script>',source_url:'javascript:alert(1)',
        as_of_date:'2026-10-10',delivery_basis:'EXW',
        price_class:'MARKET_REFERENCE'}}});
  assert.match(xss,/Bad&amp;lt;script&amp;gt;|Bad&lt;script&gt;/,'provider text is escaped');
  assert.doesNotMatch(xss,/href="javascript:/,'unsafe quote URL must never become a link');
  assert.match(xss,/Джерельне трактування ПДВ не передано/u,
    'unknown VAT is not silently treated as verified ex-VAT');

  /* І коли орієнтовного числа немає, причина названа, а не змовчана. */
  const безЧисла=vm.valuationMarkup({
    historical_valuation:{state:'REFERENCE_NOT_MONEY_ELIGIBLE',gross_shortfall_value_uah_per_ha:null},
    indicative_gap_valuation:{valuation_state:'PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED',
      indicative_gap_uah_per_ha:null,physical_gap_t_ha:1.53}});
  assert.match(безЧисла,/Не розраховано/u,'an absent indicative amount reads as not calculated');
  assert.match(безЧисла,/не оголошує, якому господарству належить/u,'its reason must be named');
  assert.doesNotMatch(безЧисла,/PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED/,'no machine state reaches the reader');
  /* Stored Y4 envelope contradiction: never display an unexplained
     machine status where the Owner sees no historical money. */
  const суперечливий=vm.valuationMarkup({
    historical_valuation:{
      state:'Y4_STORED_SHORTFALL_CONFLICT',
      gross_shortfall_value_uah_per_ha:null,
      why:'the stored Y4 physical shortfall conflicts with the recomputed amount'},
  });
  assert.match(суперечливий,/Збережений недобір Y4 відрізняється/u);
  assert.match(суперечливий,/Історичну гривню заблоковано/u);
  assert.doesNotMatch(суперечливий,/Y4_STORED_SHORTFALL_CONFLICT/u);

  /* Без потоку блок просто відсутній — порожнього заголовка не буває. */
  const лишеКанон=vm.valuationMarkup({historical_valuation:{state:'VALUED',gross_shortfall_value_uah_per_ha:'11520.00'}});
  assert.doesNotMatch(лишеКанон,/Орієнтовна вартість можливого недобору/u,'without the stream the block stays absent');
}

/* 7 · ЖОДНОГО ПРИЗНАЧЕННЯ НОРМИ ЧИ ГІБРИДА */
const екран=fs.readFileSync('app/web/звіт-03.js','utf8');
for(const заборонене of ['Рекомендована норма','Оптимальна норма висіву','Рекомендований гібрид','насінин/га рекомендовано'])
  assert.ok(!екран.includes(заборонене),`Screen 03 must not prescribe: ${заборонене}`);
assert.match(повний,/не призначає/,'the screen must say it prescribes neither a rate nor a hybrid');

/* 8 · D1 PEER RATE PATTERN: descriptive comparisons never invent money */
const mkPeer=(observedDirection,comparableUnitCount=3)=>({
  target_actual_yield_t_ha:6.4,
  recorded_rate_normalized:81000,
  recorded_rate_unit:'SOWN_SEEDS_PER_HA',
  peer_group_median_yield_t_ha:6.7,
  signed_deviation_vs_peer_group_t_ha:-0.3,
  peer_group_used_count:3,
  same_rate_unit_peer_count:comparableUnitCount,
  observed_rate_direction_to_investigate:observedDirection,
  observed_better_rate_cohort_median:76000,
});
function withPeer(pattern){
  const d=direction(
    {effect_claim_id:EFFECT,status:'NOT_ESTIMATED',
     diagnostic_contribution_to_yield_gap_t_ha:null,
     orientative_diagnostic_uah_per_ha:null},
    {d1_component:null,conditional_delta_y:null,
     preplanning_state:'NO_CONDITIONAL_DELTA_Y'});
  d.component_assessments={rate:{peer_yield_comparison:pattern}};
  return context.d1Markup(d);
}
const tooHigh=withPeer(mkPeer('INVESTIGATE_DECREASE'));
assert.match(tooHigh,/Потрібно перевірити можливість зменшення норми/);
assert.match(tooHigh,/81 тис. насінин\/га/);
assert.match(tooHigh,/6,40 т\/га/);
assert.match(tooHigh,/−?0,30|\-0,30/);
assert.match(tooHigh,/не доведена втрата урожаю/);
assert.doesNotMatch(tooHigh,/7\s*418,88/,'invalid pooled science money must not reach UI');
const tooLow=withPeer(mkPeer('INVESTIGATE_INCREASE'));
assert.match(tooLow,/Потрібно перевірити можливість збільшення норми/);
const both=withPeer(mkPeer('BOTH_RATE_SIDES_OUTPERFORM_FIELD_NO_SINGLE_DIRECTION'));
assert.match(both,/Однозначного напряму немає/);
const noMatch=withPeer(mkPeer('NO_RATE_DIRECTION_ESTABLISHED',0));
assert.match(noMatch,/підтвердженого порівняння норм немає/);
assert.doesNotMatch(noMatch,/>0 грн\/га</,'observational rate pattern must not create fake loss');

/* 8 · OWNER: field yield vs peers at SAME observed rate, numeric and short. */
const група=direction(
  {effect_claim_id:EFFECT,status:'NOT_ESTIMATED',
   diagnostic_contribution_to_yield_gap_t_ha:null,
   orientative_diagnostic_uah_per_ha:null},
  {d1_component:null,conditional_delta_y:null,
   preplanning_state:'NO_CONDITIONAL_DELTA_Y'});
група.component_assessments={rate:{peer_yield_comparison:{
  target_actual_yield_t_ha:12.58,
  recorded_rate_normalized:75000,
  recorded_rate_unit:'SOWN_SEEDS_PER_HA',
  same_recorded_rate_peer_count:2,
  same_recorded_rate_peer_median_yield_t_ha:13.035,
  peer_group_used_count:3,
  peer_group_median_yield_t_ha:12.9,
  same_rate_unit_peer_count:3,
  observed_rate_direction_to_investigate:'INVESTIGATE_INCREASE',
  observed_better_rate_cohort_median:77000,
}}};
const peerHtml=context.d1Markup(група);
assert.match(peerHtml,/Записана норма: 75 тис. насінин\/га/);
assert.match(peerHtml,/Врожайність цього поля 12,58 т\/га/);
assert.match(peerHtml,/за такої самої норми 13,04 т\/га/);
assert.match(peerHtml,/різниця -0,46 т\/га/);
assert.match(peerHtml,/Потрібно перевірити можливість збільшення норми/);
assert.match(peerHtml,/не готове призначення/);
assert.doesNotMatch(peerHtml,/rate_response_direction|observed_better_rate_cohort_median|LOCAL_ASSOCIATION/);
assert.doesNotMatch(peerHtml,/13,04 грн\/га/,'peer yield difference is not historical money');

/* 9 · No observed yield/peers: do not invent a zero or mandate a rate. */
група.component_assessments.rate.peer_yield_comparison={
  target_actual_yield_t_ha:null,
  recorded_rate_normalized:null,
  recorded_rate_unit:null,
  peer_group_median_yield_t_ha:null,
  peer_group_used_count:0,
  same_rate_unit_peer_count:0,
  observed_rate_direction_to_investigate:'NO_RATE_DIRECTION_ESTABLISHED',
};
const missingPeerHtml=context.d1Markup(група);
assert.match(missingPeerHtml,/Фактичної завершеної врожайності для порівняння немає/);
assert.match(missingPeerHtml,/Напрям корекції норми не встановлено/);
assert.doesNotMatch(missingPeerHtml,/0 т\/га/, 'missing crop result must not be zero');

/* 10 · Кожен новий стан воріт МУСИТЬ мати українське імʼя.

   Це не косметика. Раніше `PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED` не мав
   рядка — і клієнт показував тонни, МОВЧКИ проглочуючи причину, чому
   гривні немає. Той самий клас дефекту повторився б із кожним новим
   станом, тому перелік перевіряється прямо у словнику підписів. */
for(const стан of ['ACCEPTED_Y4_NOT_VERIFIED',
                   'LOCAL_ASSOCIATION_EXPLORATORY_SCENARIO',
                   'REFERENCE_IS_A_PROVISIONAL_REPLAY_NOT_THE_ACCEPTED_SNAPSHOT',
                   'PRICE_FARM_OWNERSHIP_NOT_ESTABLISHED']){
  /* Ключ мусить вести САМЕ до українського рядка: наявності ключа
     недостатньо, бо латинкою підписаний стан для агронома — та сама
     проглочена причина. */
  const підпис=new RegExp(стан+":\\s*'[^']*[А-ЯІЇЄҐа-яіїєґ]");
  assert(підпис.test(source),
    'стан воріт без українського підпису: '+стан);
}

console.log('PASS: Screen 03 renders the two D1 numbers, names every unknown and prescribes nothing');
