/* Сторожа ЕКСПЕРТНОГО ВІДГУКУ НОРМИ на екрані 03.

   Owner GO 2026-10-11 дозволив версійні експертні криві з низькою
   доказовістю. Дозвіл на ЧИСЛО — це не дозвіл на тишу про те, звідки
   воно: усе, що тут перевіряється, стосується видимості припущень.

   Межа, яку вона стереже:
     · підпис «умовна експертна оцінка · низька доказовість» стоїть у
       ЗАГОЛОВКУ блоку, а не дрібним шрифтом унизу;
     · показані ОБА читання — до оптимуму й у протилежний бік, — і
       друге відʼємне: без нього екран казав би «будь-яка зміна норми
       додає врожай»;
     · поруч із першим читанням прямо сказано, що воно невідʼємне ЗА
       ПОБУДОВОЮ, бо альтернатива — найкраща точка кривої;
     · діапазон названий ЕКСПЕРТНОЮ чутливістю, і слова «довірчий
       інтервал» тут нема;
     · гривня підписана ВАЛОВОЮ модельованою, не доведеною і не чистою;
     · кожне експертне припущення й кожна межа переносу доступні у
       «Чому?», разом із тим, чого якір джерела НЕ доводить;
     · кожна названа відсутність має власне людське пояснення, і жодна
       не підміняється нулем;
     · індикативна смуга підписана орієнтиром рекомендацій, а не
       доведеним оптимумом, і сама по собі не дає ні тонн, ні гривень.

   Жодного справжнього поля, контуру, рядка господарства чи носія цін. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const gBegin=source.indexOf('  const decisionGroups = [');
const gEnd=source.indexOf('\n  ];',gBegin);
const aBegin=source.indexOf('  const screen03Labels = {');
const aEnd=source.indexOf('  function screen03DecisionGraph() {',aBegin);
assert(gBegin>=0&&aBegin>=0&&aEnd>aBegin,'the active Screen 03 renderers must be present');

const state={decisionChild:'Норма висіву'};
const context={
  Set, Number, String, Object, Array, Math, isFinite, RegExp, Intl, JSON, state,
  esc:v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  num:(v,digits=0)=>Number.isFinite(Number(v))?Number(v).toLocaleString('uk-UA',{minimumFractionDigits:digits,maximumFractionDigits:digits}):'—',
};
vm.createContext(context);
vm.runInContext(source.slice(gBegin,gEnd+5),context);
vm.runInContext(source.slice(aBegin,aEnd),context);
vm.runInContext('globalThis.__expert=d1ExpertMarkup;globalThis.__child=d1RateChildMarkup;'
  +'globalThis.__detail=apiDirectionDetail;globalThis.__states=d1ExpertStates;'
  +'globalThis.__units=d1RateUnits;',context);

function напрям(expert) {
  return {direction_key:'hybrid',
    component_assessments:{rate_expert_response:expert}};
}
const ПОВНИЙ={
  state:'EXPERT_RATE_RESPONSE_ESTIMATED',
  client_label_uk:'умовна експертна оцінка · низька доказовість',
  model_id:'xm.maize.rate_response.v1', model_version:'1.8.0',
  evidence_strength:'LOW',
  uncertainty_kind:'EXPERT_SENSITIVITY_NOT_A_MEASURED_INTERVAL',
  recorded_rate:75000, recorded_rate_basis:'SOWN_SEEDS_PER_HA',
  model_rate_basis:'SOWN_SEEDS_PER_HA',
  named_feasible_alternative:86485,
  indicative_band:{low:60000,high:86485,unit:'SOWN_SEEDS_PER_HA'},
  signed_delta_y_t_ha:0.10054,
  signed_delta_y_low_t_ha:0.060329,
  signed_delta_y_high_t_ha:0.140759,
  required_change_direction:'INCREASE_TOWARD_THE_MODEL_OPTIMUM',
  opposite_direction_alternative:60000,
  opposite_direction_signed_delta_y_t_ha:-0.434129,
  expert_modelled_conditional_gross_uah_per_ha:'854.59',
  money_stream:'EXPERT_MODELLED_CONDITIONAL_GROSS',
  expert_parameters:[
    {parameter:'precipitation_threshold_mm',value:300,
     anchored_on:'the anchor separates low from normal-to-high site-years but its numeric boundaries were not readable'}],
  transfer_limits:['southern Alberta is not automatically a match to this farm'],
  source_anchors:[{doi:'10.1139/cjps-2025-0133',
    citation:'Dhillon et al. (2026)',
    what_it_establishes:'five sown rates over eight rainfed site-years',
    what_it_does_not_establish:'per-arm yields or any dispersion measure'}],
};

/* ── 1 · ПІДПИС СТОЇТЬ У ЗАГОЛОВКУ ───────────────────────────────── */
const повний=context.__expert(напрям(ПОВНИЙ));
const заголовок=повний.slice(повний.indexOf('<h4>'),повний.indexOf('</h4>'));
assert(/умовна експертна оцінка · низька доказовість/.test(заголовок),
  'the LOW expert label must stand in the heading, not in fine print below');

/* ── 2 · ОБА ЧИТАННЯ, І ДРУГЕ ВІДʼЄМНЕ ───────────────────────────── */
assert(/\+0,10 т\/га/.test(повний),'the toward-the-optimum reading is shown');
assert(/-0,43 т\/га|−0,43 т\/га/.test(повний),
  'the opposite-direction reading is shown AND is negative');
assert(/ПРОТИЛЕЖНИЙ бік/.test(повний),
  'the opposite direction is named as such, not merged into one number');
assert(/окреме твердження/.test(повний),
  'and it is declared a separate statement');

/* ── 3 · НЕВІДʼЄМНІСТЬ ЗА ПОБУДОВОЮ СКАЗАНА ПРЯМО ────────────────── */
assert(/невідʼємне ЗА ПОБУДОВОЮ/.test(повний),
  'the construction property of the first reading must be stated plainly');
assert(/Властивість порівняння, не висновок/.test(повний),
  'and distinguished from a finding about the recorded rate');
assert(/модель радить ПЕРЕВІРИТИ збільшення норми/.test(повний),
  'the direction to investigate is named in words');
assert(!/рекоменд(ую|ована норма)|встановити норму|виставити/.test(повний),
  'but nothing is prescribed');

/* ── 4 · ДІАПАЗОН — ЧУТЛИВІСТЬ, А НЕ ДОВІРЧИЙ ІНТЕРВАЛ ───────────── */
assert(/чутливість \+0,06 т\/га … \+0,14 т\/га/.test(повний),
  'the sensitivity span is shown as a span');
assert(/ЕКСПЕРТНА чутливість, а не довірчий інтервал/.test(повний),
  'and is explicitly not a confidence interval');
assert(!/довірчий інтервал [^н]/.test(повний.replace('ЕКСПЕРТНА чутливість, а не довірчий інтервал','')),
  'the words confidence interval appear nowhere else');

/* ── 5 · ГРИВНЯ ПІДПИСАНА ВАЛОВОЮ МОДЕЛЬОВАНОЮ ──────────────────── */
assert(/\+855 грн\/га|\+854 грн\/га/.test(повний.replace(/ /g,' ')),
  'the conditional gross is shown');
assert(/умовна ВАЛОВА оцінка за моделлю/.test(повний),
  'and labelled a modelled gross');
assert(/не доведені гроші й не чистий результат/.test(повний),
  'and separated from proven money and from a net result');
assert(!/ROI|рентабельн|окупн/i.test(повний),'no return on investment anywhere');

/* ── 6 · ПРИПУЩЕННЯ Й МЕЖІ ДОСТУПНІ ─────────────────────────────── */
const чому=повний.slice(повний.indexOf('е03-expert-why'));
assert(/precipitation_threshold_mm/.test(чому)
  &&/numeric boundaries were not readable/.test(чому),
  'every expert parameter and its anchor must be available');
assert(/Межі переносу/.test(чому)&&/not automatically a match/.test(чому),
  'transfer limits must be available');
assert(/НЕ доводить/.test(чому)&&/per-arm yields or any dispersion/.test(чому),
  'and what the source anchor does NOT establish');

/* ── 7 · ІНДИКАТИВНА СМУГА — ОРІЄНТИР, НЕ ОПТИМУМ ───────────────── */
assert(/Індикативна агрономічна смуга/.test(повний)
  &&/60 тис\. посіяних насінин\/га/.test(повний.replace(/ /g,' ')),
  'the indicative band is shown with its unit');
assert(/не доведений оптимум цього господарства/.test(повний)
  &&/не дає ні тонн, ні гривень/.test(повний),
  'and is separated from a proven optimum and from any number of its own');

/* ── 8 · КОЖНА НАЗВАНА ВІДСУТНІСТЬ МАЄ ЛЮДСЬКЕ ПОЯСНЕННЯ ────────── */
const блокери=['NO_EXPERT_MODEL_FOR_THIS_CROP_GROUP',
  'NO_RECORDED_SEEDING_RATE_FOR_THIS_FIELD_SEASON',
  'NO_MEASURED_YIELD_TO_SCALE_THE_RELATIVE_RESPONSE',
  'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  'RATE_IS_OUTSIDE_THE_MODEL_SUPPORT',
  'RATE_UNIT_DOES_NOT_MATCH_THE_MODEL_BASIS',
  'NO_STRATUM_CONDITION_MATCHES_THIS_FIELD_SEASON',
  'THE_STRATUM_ITSELF_REPORTS_NO_DETECTABLE_EFFECT'];
for(const стан of блокери) {
  assert(/[А-ЯІЇЄҐа-яіїєґ]/.test(context.__states[стан]||''),
    `the state ${стан} must have a Ukrainian explanation`);
  const html=context.__expert(напрям({state:стан,recorded_rate:null,
    recorded_rate_basis:'SOWN_KG_PER_HA'}));
  assert(html.includes(context.esc(context.__states[стан])),
    `and it must be rendered for ${стан}`);
  assert(!/т\/га<\/strong>/.test(html),
    `no tonnage may be rendered for the blocked state ${стан}`);
  assert(!/грн\/га/.test(html),
    `and no money for ${стан}`);
}
/* Маса без ТКВ каже САМЕ це, а не «немає даних». */
const маса=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:220,recorded_rate_basis:'SOWN_KG_PER_HA'}));
assert(/маси тисячі насінин/.test(маса)&&/не вигадується/.test(маса),
  'the mass blocker must name thousand-seed weight and refuse to invent');
assert(/220 кг\/га/.test(маса),
  'and the recorded mass stays visible in its own unit');

/* ── 9 · РОЗРАХОВАНИЙ НУЛЬ — НЕ НЕВІДОМЕ ────────────────────────── */
const нуль=context.__expert(напрям(Object.assign({},ПОВНИЙ,{
  state:'RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM',
  signed_delta_y_t_ha:0,signed_delta_y_low_t_ha:0,signed_delta_y_high_t_ha:0,
  required_change_direction:'NONE_THE_RECORDED_RATE_IS_AT_THE_MODEL_OPTIMUM',
  opposite_direction_signed_delta_y_t_ha:-0.21,
  expert_modelled_conditional_gross_uah_per_ha:null,
  money_withheld_because:'немає додатного умовного приросту для оцінювання'})));
assert(/нуль тут РОЗРАХОВАНИЙ, а не невідомий/.test(нуль),
  'a model-supported zero must say so, never read as unknown');
assert(/записана норма вже на оптимумі моделі/.test(нуль),
  'and the direction says no change is indicated');
assert(/-0,21 т\/га|−0,21 т\/га/.test(нуль),
  'the downside of moving away from it is still shown');

/* ── 10 · БЛОК ЖИВЕ В ДИТИНІ НОРМИ АКТИВНОЇ ДЕТАЛІ ──────────────── */
state.decisionChild='Норма висіву';
const деталь=context.__detail({direction_key:'hybrid',quantities:{},
  component_assessments:{rate_expert_response:ПОВНИЙ}});
state.decisionChild=null;
const без=context.__detail({direction_key:'hybrid',quantities:{},
  component_assessments:{rate_expert_response:ПОВНИЙ}});
assert(/е03-expert/.test(деталь),
  'the expert block must render inside the active rate-child detail');
assert(!/е03-expert/.test(без),
  'and only there: it is the rate child’s own answer');

/* ── 11 · ОДИНИЦІ НАЗВАНІ СЛОВАМИ ───────────────────────────────── */
const py=fs.readFileSync('app/core/напрями/наука.py','utf8');
const початок=py.indexOf('ОСНОВИ_ЕКСПЕРТНОЇ_МОДЕЛІ = (');
assert(початок>=0,'the engine must declare the expert rate bases');
const блок=py.slice(початок,py.indexOf('\n)',початок));
const оголошені=[...блок.matchAll(/"([A-Z_]+)"/g)].map(m=>m[1]);
assert(оголошені.length>=6,'the engine must declare the expert rate bases');
for(const основа of оголошені)
  assert(/[А-ЯІЇЄҐа-яіїєґ²]/.test(context.__units[основа]||''),
    `the rate basis ${основа} must have a Ukrainian name in the client`);
for(const ключ of Object.keys(context.__units))
  assert(оголошені.includes(ключ),
    `the client names a rate basis the engine never declares: ${ключ}`);

/* ── 13 · ДОВІДКА В ЗАПИСАНІЙ ОДИНИЦІ · GO §C ────────────────────
   Там, де числа бути не може, поле-сезон не лишається в тиші: поруч із
   названою відмовою стоїть агрономічна довідка В ТІЙ САМІЙ одиниці.
   Вона мусить бути видимою і мусить бути НЕЗДАТНОЮ дати число. */
const ДОВІДКА={
  state:'RATE_REFERENCE_IN_THE_RECORDED_UNIT_SHOWN',
  reference_id:'ref.winter_wheat.rate_kg_per_ha.v1',
  evidence_strength:'LOW',
  band_low:140,band_high:200,band_unit:'SOWN_KG_PER_HA',
  anchored_on:'Teagasc recommends 140 to 200 kg/ha of seed for winter wheat',
  why_the_band_is_this_wide:'the same target population spans 140-200 kg/ha on thousand-grain weight alone',
  establishment_the_recommendation_assumes:'70 per cent in the worked example',
  sowing_window_the_recommendation_assumes:'end of September to early November',
  where_the_recorded_rate_sits:'RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND',
  sitting_outside_the_band_is_not_a_proven_loss:true,
  sitting_inside_the_band_is_not_a_proven_gain:true,
  produces_no_yield_response:true,produces_no_money:true,
  is_not_a_proven_optimum:true,is_not_a_response_model:true,
  source_anchors:[{citation:'Teagasc, Sowing and varieties, winter cereals',
    what_it_establishes:'that a national advisory service recommends 140-200 kg/ha',
    what_it_does_not_establish:'any yield response to seed rate whatsoever'}],
  transfer_limits:['this is an advisory recommendation, not an experiment'],
};
const зДовідкою=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:220,recorded_rate_basis:'SOWN_KG_PER_HA',
  rate_reference_in_the_recorded_unit:ДОВІДКА}));
/* Відмова НЕ зникла: довідка стоїть поруч, а не замість неї. */
assert(/маси тисячі насінин/.test(зДовідкою)&&/не вигадується/.test(зДовідкою),
  'the named refusal must survive beside the reference');
/* Смуга видна, і саме в кілограмах. */
assert(/140 кг\/га\s*–\s*200 кг\/га/.test(зДовідкою.replace(/<\/?b>/g,'')),
  'the advisory band must be shown in the unit the farm actually records');
assert(/ВИЩЕ довідкової смуги/.test(зДовідкою),
  'and where the recorded number sits relative to it must be said in words');
/* Жодної тонни й жодної гривні з довідки. */
assert(!/т\/га/.test(зДовідкою.slice(зДовідкою.indexOf('е03-rate-ref'))),
  'the reference block must never print tonnes');
assert(!/грн/.test(зДовідкою.slice(зДовідкою.indexOf('е03-rate-ref'))),
  'the reference block must never print money');
/* І прямо сказано, що це не присуд практиці. */
assert(/не доведена втрата/.test(зДовідкою)&&/не доведений виграш/.test(зДовідкою),
  'sitting outside or inside the band must be declared not a proven loss or gain');
assert(/не є оптимумом/.test(зДовідкою)&&/не є приписом сівалці/.test(зДовідкою),
  'and the reference must deny being an optimum or a prescription');
/* Провенанс доступний, разом із тим, чого джерело НЕ доводить. */
assert(/Звідки довідка\?/.test(зДовідкою),'the provenance must be reachable');
assert(/НЕ доводить: any yield response/.test(зДовідкою),
  'and the anchor must state what it does not establish');

/* Там, де довідки немає, стоїть НАЗВАНА відсутність, а не порожнє місце. */
const безДовідки=context.__expert(напрям({
  state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
  recorded_rate:200,recorded_rate_basis:'SOWN_KG_PER_HA',
  rate_reference_in_the_recorded_unit:{
    state:'NO_RATE_REFERENCE_EXISTS_FOR_THIS_CROP_IN_THE_RECORDED_UNIT',
    why:'no advisory sowing-rate reference is declared for this crop group in the unit this farm records',
    produces_no_yield_response:true,produces_no_money:true}}));
assert(/е03-rate-ref-absent/.test(безДовідки),
  'a missing reference must render its own named absence');
assert(!/140|200 кг/.test(безДовідки.slice(безДовідки.indexOf('е03-rate-ref-absent'))),
  'and must never borrow another crop\'s band');

/* ── 12 · КОЖЕН КЛАС РОЗМІТКИ МАЄ СТИЛЬ ─────────────────────────── */
const css=fs.readFileSync('app/web/звіт-03.css','utf8');
const класи=new Set();
for(const розмітка of [повний,нуль,маса,зДовідкою,безДовідки])
  for(const m of розмітка.matchAll(/class="([^"]+)"/g))
    for(const к of m[1].split(/\s+/))if(к.startsWith('е03-'))класи.add(к);
assert(класи.size>=5,'the expert block must emit its own named classes');
for(const к of класи)
  assert(css.includes(`.${к}`),`the stylesheet must style .${к}`);

console.log('PASS: Screen 03 expert rate response shows both directions, '
  +'declares every assumption, and never dresses a modelled number as proven');
