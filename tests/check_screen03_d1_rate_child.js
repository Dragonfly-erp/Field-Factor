/* Behavioral guard for the SEEDING-RATE child of D1 on Screen 03.

   It executes the real frontend helpers (`apiText`, `ukrainianApiText`,
   `isApiNumber`, `d1SignedTonnes`, `d1OriginCell`, `d1RatePoleMarkup`,
   `d1RateChildMarkup`) against synthetic direction payloads shaped like
   the real `component_assessments.rate_bipolar_2x2` contract. No real
   field identity, geometry, farm row or price carrier is touched.

   The boundary it protects:
     · both poles × both evidence origins are rendered, each with its own
       signed number or a NAMED absence — never a zero standing in for an
       unknown;
     · a favourable past contrast reads as favourable and is not dressed
       as a shortfall;
     · a negative forward reading keeps its minus, its own class and its
       own wording, and is never printed as a gross gain;
     · the direction-level contrast, which rests on the GENOTYPE
       component, is shown only to say it is NOT the rate number, and its
       value never appears inside the rate matrix;
     · the screen prescribes no seeding rate. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');

/* ОДИН ЗРІЗ, І В НЬОМУ ПОВНА АКТИВНА ДЕТАЛЬ.
   Раніше тут були два вузькі зрізи, а композиція `apiDirectionDetail`
   перевірялась РЯДКОВИМ порівнянням джерела. Рядок не бачить, що поруч
   із захищеною решіткою 2×2 малюються ще `effectMarkup`,
   `scenarioMarkup` і `quantitiesMarkup` на ВСЬОМУ напрямі. Тепер зріз
   іде від словників до `screen03DecisionGraph`, тобто містить саму
   `apiDirectionDetail`, і перевіряється те, що читач бачить. */
const aBegin=source.indexOf('  const screen03Labels = {');
const aEnd=source.indexOf('  function screen03DecisionGraph() {',aBegin);
assert(aBegin>=0&&aEnd>aBegin,'the active Screen 03 direction detail must be present');

const state={decisionChild:null};
const context={
  Set, Number, String, Object, Array, Math, isFinite, RegExp, Intl, state,
  esc:v=>String(v==null?'':v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  num:(v,digits=0)=>Number.isFinite(Number(v))?Number(v).toLocaleString('uk-UA',{minimumFractionDigits:digits,maximumFractionDigits:digits}):'—',
};
/* Дерево рішень · чиста дані-декларація. Воно потрібне в контексті, бо
   дитини беруться з нього, а не з другого списку в рендерері. */
const gBegin=source.indexOf('  const decisionGroups = [');
const gEnd=source.indexOf('\n  ];',gBegin);
assert(gBegin>=0&&gEnd>gBegin,'the decision tree declaration must be present');
vm.createContext(context);
vm.runInContext(source.slice(gBegin,gEnd+5),context);
vm.runInContext(source.slice(aBegin,aEnd),context);
/* `const`-помічники живуть у лексичній області контексту й самі
   властивостями глобального обʼєкта не стають: щоб тест читав САМ
   `apiText`, а не свою заглушку, він експортується зсередини. */
vm.runInContext('globalThis.__apiText=apiText;globalThis.__d1CellReason=d1CellReason;'
  +'globalThis.__d1CellReasons=d1CellReasons;'
  +'globalThis.__detail=apiDirectionDetail;'
  +'globalThis.__d1Expert=d1ExpertMarkup;'
  +'globalThis.__d1OriginCell=d1OriginCell;'
  +'globalThis.__scoped=d1RateScopedDirection;',context);
assert(typeof context.__detail==='function',
  'the full active direction detail must be callable, not merely greppable');

/* Якщо опорне дослідження має протилежні оптимуми за гібридом і
   удобренням, жодна числова крива не стає присудом цьому полю. */
const джерельнийКонфлікт=context.__d1Expert({component_assessments:{
  rate_expert_response:{state:'SOURCE_DOES_NOT_ESTABLISH_RATE_MISFIT_FOR_THIS_CONTEXT',
    recorded_rate:67000,recorded_rate_basis:'SOWN_SEEDS_PER_HA',
    condition_reference_low:50000,condition_reference_high:60000,
    condition_reference_unit:'SOWN_SEEDS_PER_HA',
    suitability:'SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON',
    why_this_verdict:'Опорний дослід показав різні напрями для різних гібридів.',
    rate_misfit_applicability_gate:{status:'SOURCE_DIRECTION_CONFLICT'}}}});
assert(джерельнийКонфлікт.includes('Чи була норма завеликою або замалою — не встановлено'));
assert(джерельнийКонфлікт.includes('Опорний дослід показав різні напрями'));
assert(!джерельнийКонфлікт.includes('50 тис.'),
  'a disputed recommendation must not appear as this field\'s accepted band');
assert(!джерельнийКонфлікт.includes('0,15 т/га'),
  'the disputed source must not produce a field effect');
const порожняКлітина=context.__d1OriginCell({
  signed_t_ha:null,rate_suitability:'SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON',
  expert_model_state:'SOURCE_DOES_NOT_ESTABLISH_RATE_MISFIT_FOR_THIS_CONTEXT'},
  'EXTERNAL_LIBRARY_EVIDENCE');
assert(порожняКлітина.includes('різні напрями ефекту'));
assert(!порожняКлітина.includes('0,00 т/га'));

/* Ключі словника причин мусять дослівно збігатися з тим, що віддає
   `гібрид_d1.py`. Розійдуться — читач побачить англійське речення або
   «причина не названа» замість чесної межі, і саме це тут ловиться.
   Сусідні рядкові літерали Python склеюються перед порівнянням. */
const py=fs.readFileSync('app/core/напрями/гібрид_d1.py','utf8');
const pyJoined=py.replace(/"\s*\n\s*"/g,'');
const [,pyStatus]=py.match(/НЕ_ВИЯВЛЕНО_ЕФЕКТУ = "([A-Z_]+)"/)||[];
assert(pyStatus,'the detection-bound status constant must be readable from the engine');
assert(Object.prototype.hasOwnProperty.call(context.__d1CellReasons,pyStatus),
  `the client must carry a Ukrainian reason for the engine status ${pyStatus}`);
for(const key of Object.keys(context.__d1CellReasons)) {
  if(/^[A-Z_]+$/.test(key))continue;
  assert(pyJoined.includes(key),
    `the client translates a reason the engine never emits: «${key}»`);
}
for(const key of Object.keys(context.__d1CellReasons))
  assert(/[А-ЯІЇЄҐа-яіїєґ]/.test(context.__d1CellReasons[key]),
    `the reason for ${key} must be written in Ukrainian for the reader`);

const ВНУТР='INTERNAL_FARM_EVIDENCE';
const ЗОВН='EXTERNAL_LIBRARY_EVIDENCE';
const ЯРЛИКИ={PAST_HISTORICAL:'Минулі результати',
               FUTURE_CONDITIONAL:'Майбутні можливості й ризики'};

function cell(extra) {
  return Object.assign({
    origin_type:ВНУТР, pole:'PAST_HISTORICAL',
    signed_t_ha:null, signed_uah_per_ha:null, why_absent:null,
    evidence_class:null, evidence_strength:null, source:null,
    no_number_means_a_named_reason_never_a_zero:true,
  },extra);
}
function matrix(extra) {
  return Object.assign({
    subtype:'ГУСТОТА',
    poles:['PAST_HISTORICAL','FUTURE_CONDITIONAL'],
    origins:[ВНУТР,ЗОВН],
    pole_labels_uk:ЯРЛИКИ,
    cells_are_summable:false, averaged:false,
    origins_disagree:false, disagreement_resolution:null,
    past:{[ВНУТР]:cell({}),[ЗОВН]:cell({origin_type:ЗОВН})},
    future:{[ВНУТР]:cell({pole:'FUTURE_CONDITIONAL'}),
            [ЗОВН]:cell({origin_type:ЗОВН,pole:'FUTURE_CONDITIONAL'})},
    signed_practice_contrast_of_the_rate:{signed_t_ha:null,signed_uah_per_ha:null,
      why_absent:'the seeding-rate component produced no ratio of its own on this field-season',
      is_the_rate_own_number_not_the_directions:true},
    direction_level_practice_contrast:{signed_t_ha:null,signed_uah_per_ha:null,
      rests_on_component:null,is_not_the_rate_number:true,
      shown_here_only_to_say_it_is_NOT_the_rate_number:true},
  },extra);
}
/* ПАСПОРТ ГЕНОТИПУ · фікстур із РЕАЛЬНИМИ формами, які віддає продукт:
   розпізнана назва окремо від рядка накладної, прочитане ФАО, і рядки
   книги, закриті саме ІДЕНТИЧНІСТЮ. */
const ПАСПОРТ={
  layer_version:'genotype-identity/1.0.0',
  recorded_text:'насіння кукурудзи ЛГ30273 Форс Зеа Україна',
  identity:{state:'ONE_GENOTYPE_IDENTIFIED',names:['ЛГ30273'],
            name:'ЛГ30273',key:'лг30273'},
  characteristics:{state:'SOURCED_AND_PRIMARY_READ',fao:260,
    fao_is_usable_as_a_gate:true,maturity_group:'середньоранній',
    source_class:'MANUFACTURER_PASSPORT',ear_type:null,
    primary_source_read:true},
  state:'SOURCED_CHARACTERISTICS_AVAILABLE',
  rows_opened:[],
  rows_closed_by_identity:[{rule_id:'V-K02',row_names:['LAURO'],
                            match_state:'ROW_IS_FOR_A_DIFFERENT_NAMED_GENOTYPE'}],
  rows_whose_identity_is_unverified:[],
  this_passport_produces_no_rate_verdict:true,
  produces_no_money:true,
};
function direction(m) {
  return {direction_key:'hybrid',
    components:{genotype_passport:ПАСПОРТ},
    component_assessments:m?{rate_bipolar_2x2:m}:{}};
}
const ПЛЮС_ЧИСЛА=/\+\s*\d/;
/* Клітина починається своїм `<div class="е03-rate-cell …">`, і підпис
   походження лежить УСЕРЕДИНІ неї, після класу. Тому зріз «від підпису»
   відрізав би саме той клас, який тут і перевіряється: ріжемо по межах
   самої клітини. */
function блок(markup,від,до) {
  const a=markup.indexOf(від);
  assert(a>=0,`the markup must contain «${від}»`);
  const b=до?markup.indexOf(до,a):-1;
  return b>a?markup.slice(a,b):markup.slice(a);
}
function клітини(markup) {
  return markup.split('<div class="е03-rate-cell').slice(1)
    .map(part=>`<div class="е03-rate-cell${part}`);
}
function клітина(markup,підпис) {
  const знайдені=клітини(markup).filter(c=>c.includes(`<span>${підпис}</span>`));
  assert.strictEqual(знайдені.length,1,
    `exactly one «${підпис}» cell must be present in this pole`);
  return знайдені[0];
}

/* ── 1 · ЧОТИРИ КЛІТИНИ: ДВА ПОЛЮСИ × ДВА ПОХОДЖЕННЯ ──────────────── */
state.decisionChild='Норма висіву';
const повна=matrix({
  past:{
    [ВНУТР]:cell({signed_t_ha:0.84,signed_uah_per_ha:'7140.00',
      evidence_class:'LOCAL_OBSERVATIONAL_ASSOCIATION',evidence_strength:'LOW',
      comparator_is_the_farms_own_peer_fields:true}),
    [ЗОВН]:cell({origin_type:ЗОВН,
      why_absent:pyStatus,
      detection_bound_t_ha:0.55,undetected_is_not_zero:true}),
  },
  future:{
    [ВНУТР]:cell({pole:'FUTURE_CONDITIONAL',signed_t_ha:-1.9,
      possible_negative_signed_downside_t_ha:-1.9,
      money_withheld_because:'відʼємний сценарій не оцінюється у гривні як зиск',
      downside_must_not_be_shown_as_a_gain:true,
      a_negative_scenario_was_not_clipped_to_zero:true}),
    [ЗОВН]:cell({origin_type:ЗОВН,pole:'FUTURE_CONDITIONAL',signed_t_ha:0.4,
      signed_uah_per_ha:'3400.00',evidence_class:'GLOBAL_MATCHED_TRANSFER',
      source:{doi:'10.1007/s11119-016-9464-7'}}),
  },
});
const html=context.d1RateChildMarkup(direction(повна));
assert.strictEqual((html.match(/е03-rate-pole/g)||[]).length,2,
  'both poles must be rendered as their own blocks');
assert.strictEqual((html.match(/е03-rate-cell/g)||[]).length,4,
  'both origins must be rendered inside each pole: four cells, never a merged one');
assert((html.match(/Дані господарства/g)||[]).length===2
  &&(html.match(/Світова бібліотека/g)||[]).length===2,
  'each pole must name both evidence origins');
assert(html.includes(ЯРЛИКИ.PAST_HISTORICAL)&&html.includes(ЯРЛИКИ.FUTURE_CONDITIONAL),
  'the Ukrainian pole labels declared by the API must be the ones rendered');

/* ── 2 · СПРИЯТЛИВЕ МИНУЛЕ ЧИТАЄТЬСЯ ЯК СПРИЯТЛИВЕ ───────────────── */
const минуле=блок(html,ЯРЛИКИ.PAST_HISTORICAL,ЯРЛИКИ.FUTURE_CONDITIONAL);
assert(/\+0,84 т\/га/.test(минуле),'a favourable past contrast keeps its plus sign');
assert(/<strong class="positive">\+0,84 т\/га<\/strong>/.test(минуле),
  'the favourable past contrast is the cell’s own primary number');
assert(/е03-rate-cell positive/.test(клітина(минуле,'Дані господарства')),
  'a favourable past contrast must carry the positive class, not a loss class');
assert(!/[Нн]едобір|втрат/.test(минуле),
  'a favourable past contrast must not be dressed as a shortfall or a loss');
assert(/\+7 ?140 грн\/га/.test(минуле.replace(/ /g,' ')),
  'the favourable past contrast carries its signed UAH beside the tonnes');

/* ── 3 · МЕЖА ВИЯВЛЕННЯ — НАЗВАНА ПРИЧИНА, А НЕ НУЛЬ ─────────────── */
const зовнішнє_минуле=клітина(минуле,'Світова бібліотека');
assert(/Не встановлено/.test(зовнішнє_минуле),
  'an empty cell says “not established”');
assert(!/0,00 т\/га/.test(зовнішнє_минуле)&&!/0 грн\/га/.test(зовнішнє_минуле),
  'an undetected effect must never be rendered as a zero');
assert.strictEqual(context.__apiText(pyStatus),'',
  'the generic text helper filters this machine status, which is exactly why a '
  +'dedicated Ukrainian reason is required');
assert(зовнішнє_минуле.includes(context.esc(context.__d1CellReason(pyStatus))),
  'the named reason for the absence must be rendered, not a blank');
assert(/МЕЖА/.test(зовнішнє_минуле)&&!/причина не названа/.test(зовнішнє_минуле),
  'an undetected effect must be named as a detection bound, never as an unnamed reason');

/* ── 4 · ВІДʼЄМНЕ МАЙБУТНЄ НЕ СТАЄ ЗИСКОМ ────────────────────────── */
const майбутнє=блок(html,ЯРЛИКИ.FUTURE_CONDITIONAL);
const відʼємна=клітина(майбутнє,'Дані господарства');
/* ГОЛОВНЕ ЧИСЛО КЛІТИНИ, А НЕ БУДЬ-ЯКИЙ МІНУС У ТЕКСТІ. Підпис про
   можливий спад несе той самий мінус, тому перевірка «десь є −1,90»
   пропустила б обрізання головного числа до нуля: читається саме
   `<strong>`. */
const головне=cell=>{
  const m=cell.match(/<strong class="([a-z]+)">([^<]*)<\/strong>/);
  return m?{клас:m[1],текст:m[2]}:null;
};
const число_відʼємної=головне(відʼємна);
assert(число_відʼємної,'a cell with a number must render it as its own primary value');
assert(/^-1,90 т\/га$|^−1,90 т\/га$/.test(число_відʼємної.текст),
  'a negative forward reading keeps its minus and its magnitude as the cell’s own number');
assert.strictEqual(число_відʼємної.клас,'negative',
  'the primary number of a negative forward reading is classed negative');
assert(!ПЛЮС_ЧИСЛА.test(відʼємна),
  'a negative forward reading must never be printed with a plus in front of a number');
assert(!/<b>[^<]*грн\/га<\/b>/.test(відʼємна),
  'a negative forward reading carries no gross UAH');
assert(/е03-rate-cell negative/.test(відʼємна),
  'a negative forward reading carries the negative class');
assert(/е03-rate-downside/.test(відʼємна)&&/це ризик, не зиск/.test(відʼємна),
  'the downside must be labelled a risk, not an opportunity');
assert(/гривні як зиск/.test(відʼємна),
  'the reason money is withheld from a negative scenario must be shown');
const зовнішнє_майбутнє=клітина(майбутнє,'Світова бібліотека');
assert(/\+0,40 т\/га/.test(зовнішнє_майбутнє)
  &&/\+3 ?400 грн\/га/.test(зовнішнє_майбутнє.replace(/ /g,' ')),
  'the other origin computes its own forward reading independently');
assert(/DOI 10\.1007\/s11119-016-9464-7/.test(зовнішнє_майбутнє),
  'a library forward reading shows its DOI');

/* ── 4б · ГРОШІ Й НАЗВАНА ЗАБОРОНА НЕ СТОЯТЬ РАЗОМ ───────────────── */
const суперечність=context.d1OriginCell({
  signed_t_ha:1.5,signed_uah_per_ha:'12750.00',
  money_withheld_because:'локальна асоціація не є перевіреним відгуком дії',
},ВНУТР);
assert(/\+1,50 т\/га/.test(суперечність),'the physical number is still shown');
assert(!/грн\/га/.test(суперечність),
  'a cell that names why money is withheld must not also print money');
assert(/не є перевіреним відгуком дії/.test(суперечність),
  'the reason must be shown in place of the money');

/* ── 4г · КЛІТИНА КАЖЕ, ЧИМ ЇЇ ПОРАХОВАНО ────────────────────────── */
const експертна=context.d1OriginCell({
  signed_t_ha:-0.15,signed_uah_per_ha:'-1275.00',
  computed_from:'OWNER_AUTHORISED_LOW_EXPERT_MODEL',
  evidence_class:'EXPERT_RESPONSE_MODEL',evidence_strength:'LOW',
  signed_low_t_ha:-0.21,signed_high_t_ha:-0.09,
  rate_suitability:'RECORDED_RATE_IS_ABOVE_THE_CONDITION_REFERENCE',
  condition_reference_low:60000,condition_reference_high:86485,
  condition_reference_unit:'SOWN_SEEDS_PER_HA',
  no_opposite_endpoint_was_chosen_to_manufacture_a_positive:true,
  sensitivity_signed_t_ha:-0.65,
  sensitivity_is_a_labelled_reading_not_the_finding:true,
  they_must_never_be_summed:true,
  detection_bound_t_ha:0.96,source_reported_only_a_detection_bound:true,
  expert_estimate_exceeds_the_source_detection_bound:false,
},ЗОВН);
assert(/експертна модель відгуку · не вимір/.test(експертна),
  'an expert-filled cell must name its class, never borrow a published one');
assert(/порахована: експертна крива, низька доказовість/.test(експертна),
  'and say plainly what computed it');
assert(/чутливість -0,21 т\/га … -0,09 т\/га/.test(експертна)
  &&/експертна, не довірчий інтервал/.test(експертна),
  'the sensitivity span belongs in the cell, labelled as a sensitivity');
/* КООРДИНАТОР #6108302230 §3 · знак приходить із ПРИСУДУ, не з вибору
   протилежного краю, і це сказано в самій клітині. */
assert(/знак узято з присуду про записану норму, а не з вибору протилежного краю/.test(експертна),
  'the cell must say the sign came from the verdict, not from picking an endpoint');
assert(!/невідʼємне за побудовою/.test(експертна),
  'the old non-negative-by-construction line must be gone from the cell');
assert(/помічена чутливість: -0,65 т\/га|помічена чутливість: −0,65 т\/га/.test(експертна)
  &&/риск-читання, не знахідка/.test(експертна),
  'the opposite reading stays but is labelled a sensitivity, not a finding');
assert(/довідка умов 60 тис\. посіяних насінин\/га – 86,5 тис\. посіяних насінин\/га/
  .test(експертна.replace(/\u00a0/g,' ')),
  'and the condition reference the verdict was measured against is in the cell');
assert(/одна величина, прочитана двічі; вони не додаються/.test(експертна),
  'and the two poles are declared non-summable inside the cell');
assert(/дало лише МЕЖУ/.test(експертна),
  'a bound-only published source must stay visible inside the cell');
assert(!/ПЕРЕВИЩУЄ/.test(експертна),
  'and the exceed warning appears only when it is true');
const понад=context.d1OriginCell({
  signed_t_ha:1.5,computed_from:'OWNER_AUTHORISED_LOW_EXPERT_MODEL',
  detection_bound_t_ha:0.96,source_reported_only_a_detection_bound:true,
  expert_estimate_exceeds_the_source_detection_bound:true},ЗОВН);
assert(/ПЕРЕВИЩУЄ/.test(понад),
  'an expert estimate above the published bound must be named, not hidden');
const опублікована=context.d1OriginCell({
  signed_t_ha:0.4,computed_from:'PUBLISHED_TRANSFERABLE_CONTRAST',
  evidence_class:'GLOBAL_MATCHED_TRANSFER',evidence_strength:'MODERATE'},ЗОВН);
assert(/порахована: опублікований контраст/.test(опублікована)
  &&!/експертна крива/.test(опублікована),
  'a published cell says so and is not confused with the expert curve');

/* ── 4в · КЛАС І СИЛА ДОКАЗУ НАЗВАНІ СЛОВАМИ, А НЕ КОДОМ ─────────── */
vm.runInContext('globalThis.__classes=d1Classes;globalThis.__strengths=d1Strengths;',context);
const слабке=клітина(минуле,'Дані господарства');
assert(/спостережувана асоціація на власних полях/.test(слабке),
  'the evidence class must be named in Ukrainian');
assert(/не доведено/.test(слабке),
  'a LOW observational number must warn in words that it is not proven');
assert(!/LOCAL_OBSERVATIONAL_ASSOCIATION|\bLOW\b/.test(слабке),
  'neither the class nor the strength may reach the reader as a machine code');
/* Словник сили звіряється з оголошеним у рушії. */
const рушій=fs.readFileSync('app/core/evidence_runtime.py','utf8');
const початок=рушій.indexOf('class EvidenceStrength:');
assert(початок>=0,'the engine strength class must be present');
const словник=рушій.slice(початок,
  рушій.indexOf('ДОЗВОЛЕНІ_СИЛИ_ДОКАЗУ',початок));
const сили=[...словник.matchAll(/^    [A-Z]+ = "([A-Z]+)"/gm)].map(m=>m[1]);
assert(сили.length>=4,'the engine strength vocabulary must be readable');
for(const с of сили)
  assert(/[А-ЯІЇЄҐа-яіїєґ]/.test(context.__strengths[с]||''),
    `the engine strength ${с} must have a Ukrainian name in the client`);
for(const к of Object.keys(context.__strengths))
  assert(сили.includes(к),`the client names a strength the engine never declares: ${к}`);

/* ── 5 · ГЕН — НЕ НОРМА ──────────────────────────────────────────── */
state.decisionChild='Норма висіву';
const ген=matrix({
  direction_level_practice_contrast:{
    signed_t_ha:2.169,signed_uah_per_ha:'18436.50',
    rests_on_component:'GENOTYPE',is_not_the_rate_number:true,
    is_a_low_exploratory_observation:true,
    shown_here_only_to_say_it_is_NOT_the_rate_number:true},
});
const зГеном=context.d1RateChildMarkup(direction(ген));
const решітка=блок(зГеном,'е03-rate-grid','е03-rate-note');
assert(!/2,17|2,169/.test(решітка),
  'a genotype number must never appear inside the rate 2×2 grid');
const чуже=блок(зГеном,'е03-rate-foreign');
/* ЧУЖЕ ЧИСЛО НЕ ПОКАЗУЄТЬСЯ НАВІТЬ ПІДПИСАНИМ ЧУЖИМ. Підпис «це не
   норма» не рятує: у поданні власника читач однаково бачить число. */
assert(!/2,17|2,169|18 ?436|18436/.test(зГеном.replace(/\u00a0/g,' ')),
  'a foreign component number must not appear anywhere in the rate child, not even labelled foreign');
assert(/добір гібриду \/ сорту/.test(чуже)&&/оцінюється у своїй дитині рішення/.test(чуже),
  'the foreign component is named in words, with where its number lives');
assert(/не є результатом норми висіву/.test(чуже),
  'and it is stated plainly that it is not the rate result');
assert(!/GENOTYPE/.test(чуже)&&!/«інша»/.test(чуже),
  'the component must be named in Ukrainian, not left as a machine identifier or unnamed');
vm.runInContext('globalThis.__d1Components=d1Components;',context);
/* Назви складових оголошені в `наука.py`; клієнт не вигадує своїх і не
   лишає жодної з оголошених без українського імені. */
const наука=fs.readFileSync('app/core/напрями/наука.py','utf8');
const оголошені=[...наука.matchAll(/^(?:ГЕНОТИП|ГУСТОТА) = "([A-Z_]+)"/gm)].map(m=>m[1]);
assert.strictEqual(оголошені.length,2,
  'both D1 component constants must be readable from the engine');
for(const key of Object.keys(context.__d1Components))
  assert(оголошені.includes(key),
    `the client names a D1 component the engine never declares: ${key}`);
for(const key of оголошені)
  assert(/[А-ЯІЇЄҐа-яіїєґ]/.test(context.__d1Components[key]||''),
    `the engine component ${key} must have a Ukrainian name in the client`);
assert(/Внесок записаної норми не встановлено/.test(зГеном),
  'with no rate number of its own the rate line states the absence instead of borrowing one');
assert(зГеном.indexOf('е03-rate-foreign')>зГеном.indexOf('е03-rate-grid'),
  'the foreign number is shown after the rate matrix, never in place of it');

/* ── 6 · ВЛАСНЕ ЧИСЛО НОРМИ ПОДАЄТЬСЯ ЯК ВЛАСНЕ ──────────────────── */
const своє=context.d1RateChildMarkup(direction(matrix({
  signed_practice_contrast_of_the_rate:{signed_t_ha:-0.62,signed_uah_per_ha:'-5270.00',
    why_absent:null,is_the_rate_own_number_not_the_directions:true},
})));
assert(/Внесок записаної норми проти названої альтернативи/.test(своє),
  'the rate practice contrast is named as the recorded rate versus a named alternative');
assert(/-0,62 т\/га|−0,62 т\/га/.test(своє),'its sign is preserved');
const практика=блок(своє,'е03-rate-practice','е03-rate-grid');
assert(!ПЛЮС_ЧИСЛА.test(практика),
  'an unfavourable recorded rate must not be rendered with a plus');

/* ── 7 · ДИТЯЧІ ЧІПИ Є В АКТИВНОМУ ШЛЯХУ ─────────────────────────── */
vm.runInContext('globalThis.__children=d1RateChildren;'
  +"globalThis.__tree=decisionGroups.find(g=>g.key==='hybrid').children;",context);
/* Дитини НЕ дублюються списком у рендерері: вони беруться з дерева. */
assert.deepStrictEqual(context.__children,context.__tree,
  'the rate child chips must come from the decision tree, not from a second list');
assert(context.__tree.includes('Норма висіву'),
  'the decision tree must still declare the seeding-rate child');
for(const дитина of context.__tree)
  assert(html.includes(`data-f03-child="${context.esc(дитина)}"`),
    `the active path must offer the «${дитина}» child chip`);
assert(/data-f03-child="Норма висіву" aria-pressed="true"/.test(html),
  'the selected child must be marked pressed');
/* Чіпи мають бути ДОСЯЖНІ, а не просто присутні в розмітці: доданий
   `hidden` або `disabled` зробив би дитину недоступною, лишивши всі
   перевірки вище зеленими. */
assert(/<div class="е03-rate-children">/.test(html),
  'the child chips must be rendered visible, with no hidden or inert container');
const чіпи=html.slice(html.indexOf('е03-rate-children'),html.indexOf('</div>'));
/* ДИТИН ДВІ, І ЦЕ ПРЯМЕ УТОЧНЕННЯ ВЛАСНИКА. Третій пункт
   «Взаємодія генотипу й густоти» не видалений: його зміст перенесений
   УСЕРЕДИНУ деталей обох дитин. Перевірка на це — нижче. */
assert.strictEqual((чіпи.match(/<button type="button" data-f03-child=/g)||[]).length,2,
  'both children must be reachable buttons');
/* Масив приходить із VM-realm, тому `deepStrictEqual` порівняв би ще й
   прототипи й падав би на однакових рядках. Порівнюємо ЗМІСТ. */
assert.strictEqual(JSON.stringify(Array.from(context.__tree)),
  JSON.stringify(['Гібрид / сорт','Норма висіву']),
  'D1 declares exactly the two children the Owner named');
assert(!/disabled|aria-disabled|hidden|tabindex="-1"/.test(чіпи),
  'the child chips must not be disabled or removed from the tab order');

/* ── 8 · ДИТИНА ГЕНОТИПУ МАЄ ВЛАСНИЙ РОЗРАХУНОК І НЕ ПОКАЗУЄ НОРМИ ─
   Раніше тут перевірялося, що друга дитина каже «розрахунок ще не
   відкритий». Тепер він ВІДКРИТИЙ: дитина «Гібрид / сорт» показує
   паспорт генотипу. Тому перевіряється дві речі водночас — що вона
   має свій зміст і що числа НОРМИ в неї не протікають. */
state.decisionChild='Гібрид / сорт';
const інша=context.d1RateChildMarkup(direction(повна));
assert(!/е03-rate-2x2/.test(інша)&&!/0,84/.test(інша),
  'the rate matrix and its numbers appear only under the rate child');
assert(!/е03-rate-hint/.test(інша),
  'the genotype child must no longer say its calculation is unopened');
assert(/Гібрид \/ сорт · що записано/.test(інша),
  'the genotype child must show its own passport');
assert(/Розпізнана назва/.test(інша)&&/ФАО \/ стиглість/.test(інша),
  'the passport must name the parsed identity and the maturity');
assert(/точна рівність назв/.test(інша),
  'the passport must state that matching is exact, with no transliteration');
assert(!/грн\/га/.test(інша),
  'no money may appear in the genotype child');

/* ── 8а · ВЗАЄМОДІЯ ПЕРЕНЕСЕНА, А НЕ ВИДАЛЕНА ──────────────────────
   Пункт був третьою дитиною; Власник звів дитин до двох. Зміст мусить
   жити у деталях ОБОХ дитин, а не зникнути. */
assert(/е03-interaction/.test(інша)&&/Взаємодія генотипу й густоти/.test(інша),
  'the interaction content must live inside the genotype child detail');
state.decisionChild='Норма висіву';
const зНормою=context.d1RateChildMarkup(direction(повна));
assert(/е03-interaction/.test(зНормою)&&/Взаємодія генотипу й густоти/.test(зНормою),
  'the interaction content must live inside the rate child detail too');
assert(/Y11−Y10−Y01\+Y00/.test(зНормою),
  'the interaction identity must be shown, not summarised away');
assert(/не складаються|не підсумовуються/.test(зНормою),
  'the interaction must say the separate benefits are not summed');

/* ── 9 · БЕЗ МАТРИЦІ — НАЗВАНА ВІДСУТНІСТЬ, БЕЗ ВИГАДАНИХ ЧИСЕЛ ──── */
state.decisionChild='Норма висіву';
const без=context.d1RateChildMarkup(direction(null));
assert(/Опублікованого контрасту норми/.test(без)
  &&!/т\/га/.test(без)&&!/грн\/га/.test(без),
  'with no published contrast the child states that and invents no number');

/* ── 10 · СПРАВЖНІ ДАНІ ЦЬОГО ГОСПОДАРСТВА: НУЛЬ ЗАПОВНЕНИХ КЛІТИН ─ */
const порожня=context.d1RateChildMarkup(direction(matrix({})));
assert((порожня.match(/Не встановлено/g)||[]).length>=4,
  'when no origin produced a number, all four source cells say so; the client summary may repeat the state');
assert(!/\d+,\d+ т\/га/.test(порожня)&&!/\d+ грн\/га/.test(порожня),
  'an empty matrix must render no numbers at all, least of all zeros');

/* ── 11 · ЕКРАН НЕ ПРИЗНАЧАЄ НОРМУ ───────────────────────────────── */
for(const [назва,розмітка] of [['повна',html],['з геном',зГеном],['порожня',порожня]]) {
  assert(!/насінин|нас\.\/га|тис\. ?нас/.test(розмітка),
    `the rate child must prescribe no seeding rate (${назва})`);
  assert(!/рекоменд/i.test(розмітка),
    `the rate child must issue no recommendation (${назва})`);
}

/* ── 12 · НЕЗГОДА ПОХОДЖЕНЬ ПОКАЗУЄТЬСЯ, А НЕ УСЕРЕДНЮЄТЬСЯ ──────── */
const незгода=context.d1RateChildMarkup(direction(matrix({
  origins_disagree:true,
  past:{[ВНУТР]:cell({signed_t_ha:0.5}),
        [ЗОВН]:cell({origin_type:ЗОВН,signed_t_ha:-0.3})},
})));
assert(/не згодні між собою/.test(незгода)&&/без усереднення/.test(незгода),
  'disagreeing origins are both shown and the absence of averaging is stated');
assert(/\+0,50 т\/га/.test(незгода)&&/-0,30 т\/га|−0,30 т\/га/.test(незгода),
  'both disagreeing readings keep their own signs');
assert(!/0,10 т\/га|0,20 т\/га/.test(незгода),
  'no average or difference of the two origins may be rendered');

/* ── 13 · ПОВНА АКТИВНА ДЕТАЛЬ · ВОРОЖИЙ ВИПАДОК ──────────────────
   Матриця норми ПОРОЖНЯ, а рівень напряму належить ГЕНОТИПУ: велике
   додатне історичне порівняння і ВІДʼЄМНИЙ майбутній сценарій, у якого
   обрізаний `conditional_delta_y` дорівнює нулю. Саме так виглядають
   справжні дані цього господарства. Вибрана деталь НОРМИ не має права
   подати це як результат норми, не має права показати хибний нуль у
   блоці зиску чи ризику, і мусить лишити записану норму видимою. */
const РЕКОРД={direction_key:'hybrid',direction_label:'Гібрид / сорт і норма висіву',
  /* КОНФЛІКТУЮЧИЙ ЗАГАЛЬНИЙ ПРИСУД: напрям оголошений СПРИЯТЛИВИМ, і
     веде його генотип. У поданні норми цей присуд не має права стояти
     як присуд норми. */
  assessment_direction:'FAVORABLE',evaluation_state:'RESPONSE_ESTIMATED',
  assessment_scope:'оцінка охоплює весь напрям',
  conditional_response:'RESPONSE_SUPPORTED',
  response_applicability:'перенесена модель відгуку застосовна до цього поля',
  production_risk:'ризик напряму описаний джерелом',
  positive_evidence:[
    {component:'GENOTYPE',what:'записаний гібрид перевищив порівняну альтернативу',
     ratio_alternative_over_recorded:0.82},
    {component:'SEEDING_DENSITY',what:'норму висіву записано з оголошеною одиницею'}],
  negative_evidence:[
    {component:'GENOTYPE',what:'орієнтовний діагностичний внесок генотипу',
     effect_t_ha:2.169,orientative_diagnostic_uah_per_ha:'18436.50'}],
  neutral_evidence:[
    {what:'спостережуваний контраст культури проти власної медіани поля',
     relative:1.19,is_causal_identification:false}],
  unknown_evidence:[
    {component:'SEEDING_DENSITY',what:'вплив норми висіву на цей поле-сезон',
     why:'no comparable local contrast for this field-season'}],
  component_assessments:{
    rate_bipolar_2x2:matrix({}),
    /* GO §C · ВІДМОВА ПО МАСІ З ДОВІДКОЮ В ТІЙ САМІЙ ОДИНИЦІ. Вона
       мусить дійти до ПОВНОЇ активної деталі, а не лишитись у тесті
       ізольованого блоку. */
    rate_expert_response:{
      state:'RATE_IS_A_MASS_AND_NO_THOUSAND_SEED_WEIGHT_IS_RECORDED',
      client_label_uk:'умовна експертна оцінка · низька доказовість',
      recorded_rate:273.6,recorded_rate_basis:'SOWN_KG_PER_HA',
      rate_reference_in_the_recorded_unit:{
        state:'RATE_REFERENCE_IN_THE_RECORDED_UNIT_SHOWN',
        band_low:140,band_high:200,band_unit:'SOWN_KG_PER_HA',
        anchored_on:'Teagasc recommends 140 to 200 kg/ha of seed for winter wheat',
        where_the_recorded_rate_sits:'RECORDED_RATE_IS_ABOVE_THE_ADVISORY_BAND',
        sitting_outside_the_band_is_not_a_proven_loss:true,
        sitting_inside_the_band_is_not_a_proven_gain:true,
        produces_no_yield_response:true,produces_no_money:true,
        is_not_a_proven_optimum:true,is_not_a_response_model:true,
        source_anchors:[{citation:'Teagasc, Sowing and varieties, winter cereals',
          what_it_establishes:'that a national advisory service recommends 140-200 kg/ha',
          what_it_does_not_establish:'any yield response to seed rate whatsoever'}],
        transfer_limits:['this is an advisory recommendation, not an experiment']}},
    rate:{peer_yield_comparison:{
      recorded_rate_normalized:65000,recorded_rate_unit:'SOWN_SEEDS_PER_HA',
      target_actual_yield_t_ha:8.4,peer_group_median_yield_t_ha:9.1,
      peer_group_used_count:7,same_recorded_rate_peer_count:0,
      observed_rate_direction_to_investigate:'NO_RATE_DIRECTION_ESTABLISHED'}}},
  effect_estimates:[{
    effect_claim_id:'effect.d1.hybrid_and_seeding_rate',component:'GENOTYPE',
    diagnostic_contribution_to_yield_gap_t_ha:2.169,
    orientative_diagnostic_uah_per_ha:'18436.50',status:'ESTIMATED'},
   /* Канонічний рядок НЕ з D1: він мусить пережити звуження. */
   {effect_claim_id:'effect.p2.booked_physical_loss',
    booked_physical_loss_t_ha:0.73,status:'BOOKED'}],
  strict_historical_attributions:[{strict_booked_t_ha:0.42}],
  conditional_scenarios:[
    {is_d1_scenario:true,d1_component:'GENOTYPE',
     conditional_delta_y:0,signed_conditional_delta_y:-2.0,
     action_id:'action.select_hybrid',unit:'t/ha',
     applicability:'перенесена модель',method_compatible:true,applicable:true,
     valuation_eligible:false},
    /* ВЛАСНИЙ СЦЕНАРІЙ НОРМИ З ПРОТИЛЕЖНИМ ЗНАКОМ: він мусить
       ПЕРЕЖИТИ звуження, інакше дитина норми ховає власну відповідь. */
    {is_d1_scenario:true,d1_component:'SEEDING_DENSITY',
     conditional_delta_y:0.37,signed_conditional_delta_y:0.37,
     action_id:'action.adjust_seeding_rate',unit:'t/ha',
     applicability:'умовна експертна оцінка',method_compatible:true,
     applicable:true,valuation_eligible:false}],
  quantities:{
    d1_selected_component:{value:'GENOTYPE',unit:'component',status:'COMPUTED'},
    d1_gene_ratio:{value:1.26,unit:'ratio',status:'COMPUTED'},
    d1_rate_ratio:{status:'BLOCKED',why:'no applicable contrast for this component'},
    d1_historical_diagnostic_t_ha:{value:2.169,unit:'t/ha',status:'COMPUTED'},
    d1_future_opportunity_t_ha:{value:0,unit:'t/ha',status:'COMPUTED'},
    d1_recorded_seeding_rate:{value:65000,unit:'SOWN_SEEDS_PER_HA',status:'COMPUTED'}}};

state.decisionChild='Норма висіву';
const повнаДеталь=context.__detail(РЕКОРД);
state.decisionChild=null;
const безДитини=context.__detail(РЕКОРД);

/* Дитина справді вмонтована в активну деталь. */
assert(/е03-rate-children/.test(повнаДеталь)&&/е03-rate-2x2/.test(повнаДеталь),
  'the rate child must render inside the active direction detail');
/* Одночислий блок D1 під цією дитиною не показується. */
assert(!/е03-decision-money/.test(повнаДеталь),
  'the single-number D1 block must be suppressed under the rate child');
assert(/е03-decision-money/.test(безДитини),
  'and it must still render when the rate child is not selected');

/* ГОЛОВНЕ: генотипові числа НЕ стоять у загальних секціях деталі норми. */
assert(!/2,17|18 ?436|18436/.test(повнаДеталь.replace(/\u00a0/g,' ')),
  'a genotype-owned D1 number must not appear anywhere in the selected rate detail');
assert(/2,17/.test(безДитини),
  'the same number must still be shown where it belongs — outside the rate child');
/* Канонічний рядок Y4/P2 лишається під своїм підписом. */
assert(/0,42/.test(повнаДеталь),
  'a canonical strict attribution must stay visible under its own label');
assert(/0,73/.test(повнаДеталь),
  'a canonical non-D1 effect row must survive the owner scoping');
/* Хибний нуль обрізаного сценарію не показується як «ризику немає». */
/* Саме НУЛЬ, а не будь-яке число, що починається з нуля: «ΔY 0,37» —
   законна власна відповідь норми, «ΔY 0» — обрізаний генотипів мінус. */
assert(!/ΔY 0(?![,.\d])/.test(повнаДеталь)&&!/ΔY 0,00/.test(повнаДеталь),
  'a clipped zero must not be rendered as a true no-risk finding in the rate detail');
/* Секція сценаріїв лишається — але ЛИШЕ з власним сценарієм норми.
   Генотипів сценарій зі своїм обрізаним нулем сюди не входить. */
assert(/Умовні сценарії наступного сезону/.test(повнаДеталь),
  'the rate’s own scenario keeps its section');
assert(/0,37/.test(повнаДеталь),'and its own signed number survives');
assert(!/Розміщення культури|action\.select_hybrid|Добір гібриду/.test(
  блок(повнаДеталь,'Умовні сценарії наступного сезону','е03-actions')),
  'a genotype-owned scenario must not appear in the rate detail');
const сценарії=блок(повнаДеталь,'Умовні сценарії наступного сезону','е03-actions');
assert.strictEqual((сценарії.match(/<article/g)||[]).length,1,
  'exactly one scenario article inside the rate detail: the rate’s own');
assert(/Умовні сценарії наступного сезону/.test(безДитини),
  'the scenario section itself is not deleted for other views');
assert.strictEqual((блок(безДитини,'Умовні сценарії наступного сезону',
  'е03-actions').match(/<article/g)||[]).length,2,
  'both scenarios are shown where no child narrows the view');
/* Секція економіки не посилається на сценарії, яких тут немає. */
/* Коли власний сценарій норми Є, вказівник «див. сценарії вище»
   правдивий. Коли власного немає — він брехав би, і тоді деталь мусить
   вказувати на решітку 2×2. Перевіряються ОБА випадки. */
assert(/Див\. умовні сценарії вище/.test(повнаДеталь),
  'with its own scenario shown, the pointer to it is truthful');
const безСвого=JSON.parse(JSON.stringify(РЕКОРД));
безСвого.conditional_scenarios=безСвого.conditional_scenarios.filter(
  s=>s.d1_component!=='SEEDING_DENSITY');
state.decisionChild='Норма висіву';
const лишеЧуже=context.__detail(безСвого);
state.decisionChild=null;
assert(!/Див\. умовні сценарії вище/.test(лишеЧуже),
  'with no own scenario the economics section must not point at hidden ones');
assert(/решітці 2×2 вище/.test(лишеЧуже),
  'it must point at the rate 2×2 instead');
assert(!/Умовні сценарії наступного сезону/.test(лишеЧуже),
  'and the scenario section itself disappears when only foreign scenarios exist');
/* Застосовність і ризик рівня напряму не читаються як нормові. */
assert(!/перенесена модель відгуку застосовна|ризик напряму описаний/.test(повнаДеталь),
  'direction-level applicability and risk belong to the winning component, not to the rate');
/* Що поїхало до своєї дитини — НАЗВАНО. */
assert(/е03-rate-scope/.test(повнаДеталь)&&/добір гібриду \/ сорту/.test(повнаДеталь),
  'what was moved out must be named, never silently dropped');

/* ── ПРИСУД РІВНЯ НАПРЯМУ НЕ СТАЄ ПРИСУДОМ НОРМИ ─────────────────── */
const голова=блок(повнаДеталь,'е03-detail-head','е03-rate-children');
assert(/норма висіву/.test(голова),
  'the heading must say the view is narrowed to the rate');
/* Саме ПРИСУД, а не слово «Сприятливі» в заголовку секції свідчень. */
assert(!/FAVORABLE/.test(повнаДеталь)&&!/Оцінка: <b>Сприятливо/.test(повнаДеталь)
  &&!/>Сприятливо</.test(повнаДеталь),
  'the direction-wide favourable verdict must not appear under the rate child');
assert(!/оцінка охоплює весь напрям/.test(повнаДеталь),
  'the direction-wide assessment scope must not be presented as the rate’s');
assert(/Орієнтовна оцінка/.test(голова),
  'the rate view declares its own evidence level instead');
assert(/Оцінка: <b>Сприятливо/.test(безДитини),
  'the direction verdict is untouched where no child narrows the view');

/* ── ЧУЖІ Й БЕЗВЛАСНІ СВІДЧЕННЯ НЕ ПРИПИСУЮТЬСЯ НОРМІ ───────────── */
assert(!/записаний гібрид перевищив/.test(повнаДеталь),
  'genotype-owned evidence must not appear under the rate child');
assert(!/проти власної медіани поля/.test(повнаДеталь),
  'direction-level evidence with no declared owner must not appear either');
assert(/норму висіву записано з оголошеною одиницею/.test(повнаДеталь),
  'rate-owned evidence must stay');
assert(/е03-rate-evidence-scope/.test(повнаДеталь)
  &&/інших складових/.test(повнаДеталь)
  &&/без оголошеного власника/.test(повнаДеталь),
  'what was withheld must be counted and named, never silently dropped');
assert(/записаний гібрид перевищив/.test(безДитини)
  &&/проти власної медіани поля/.test(безДитини),
  'both are untouched in the direction’s own view');

/* КОНТЕКСТ ЗАПИСАНОЇ НОРМИ ВИДНО. */
assert(/65 тис\. насінин\/га/.test(повнаДеталь.replace(/\u00a0/g,' ')),
  'the recorded seeding rate with its unit must stay visible in the rate child');
assert(!/Записана норма: не встановлено/.test(повнаДеталь),
  'the recorded rate must be read from the key the engine actually sends');
assert(/полів у порівнянні: 7|Порівнюваний урожай/.test(повнаДеталь),
  'the honest matched-peer context must stay visible in the rate child');
assert(!/рекоменд|оптимальн/i.test(повнаДеталь),
  'the context must prescribe nothing');
/* Порожня матриця все одно каже чотири названі відсутності. */
assert.strictEqual((повнаДеталь.match(/Не встановлено<\/em>/g)||[]).length,4,
  'all four cells still state their named absence inside the full detail');

/* ── 13б · КОЛИ ВЛАСНИК — САМА НОРМА, НІЧОГО НЕ ХОВАЄТЬСЯ ────────── */
const норм=JSON.parse(JSON.stringify(РЕКОРД));
норм.effect_estimates[0].component='SEEDING_DENSITY';
норм.effect_estimates[0].diagnostic_contribution_to_yield_gap_t_ha=0.55;
норм.conditional_scenarios[0].d1_component='SEEDING_DENSITY';
норм.quantities.d1_selected_component.value='SEEDING_DENSITY';
delete норм.quantities.d1_gene_ratio;
state.decisionChild='Норма висіву';
const своєЧисло=context.__detail(норм);
state.decisionChild=null;
assert(/0,55/.test(своєЧисло),
  'the rate’s OWN D1 number must not be hidden by the owner scoping');
/* Рядок про ПЕРЕНЕСЕНІ ЧИСЛА відсутній, бо нічого не переносилось.
   Рядок про свідчення інших складових — окремий клас, і він тут
   законний: генотипові свідчення в цій фікстурі все одно є. */
assert(!/е03-rate-scope"/.test(своєЧисло),
  'with no numbers moved out there is no moved-out note');
assert(/е03-rate-evidence-scope/.test(своєЧисло),
  'the evidence-scope note stays, since foreign evidence still exists');
assert(/Умовні сценарії наступного сезону/.test(своєЧисло),
  'a rate-owned scenario stays in the rate detail');

/* ── 14 · ГЕОМЕТРІЯ ДЕВʼЯТИ ПЕЛЮСТОК НЕ ЗМІНЕНА ─────────────────── */
assert(!/е03-rate/.test(source.slice(0,source.indexOf('  const d1Reasons={'))),
  'the rate child introduces no markup above the D1 renderers, where the petal geometry lives');

/* ── 15 · КОЖЕН КЛАС РОЗМІТКИ МАЄ СТИЛЬ ──────────────────────────
   Без цього 2×2 зійшло б у нерозрізнений текст, а мінус утратив би свій
   колір і лишився просто меншим числом. */
const css=fs.readFileSync('app/web/звіт-03.css','utf8');
const класи=new Set();
for(const розмітка of [html,зГеном,своє,інша,порожня,незгода])
  for(const m of розмітка.matchAll(/class="([^"]+)"/g))
    for(const к of m[1].split(/\s+/))
      if(к.startsWith('е03-'))класи.add(к);
assert(класи.size>=8,'the rate child must emit its own named classes');
for(const к of класи)
  assert(css.includes(`.${к}`),`the stylesheet must style .${к}`);
/* Два класи, що зʼявляються лише в повній деталі, перевіряються окремо:
   контекст записаної норми і межа видимості дитини. */
for(const к of ['е03-rate-pattern','е03-rate-scope']) {
  assert(повнаДеталь.includes(к),`the full detail must render .${к}`);
  assert(css.includes(`.${к}`),`the stylesheet must style .${к}`);
}
for(const знак of ['positive','negative','unknown'])
  assert(new RegExp(`\\.е03-rate-cell\\.${знак}`).test(css),
    `a ${знак} cell must be visually distinct, not merely class-tagged`);

/* ── 16 · ВИБІР В ІНТЕРФЕЙСІ НЕ ЧІПАЄ САМ PAYLOAD ─────────────────
   Координатор просив доказ, що майбутній споживач читає один і той самий
   сигнал незалежно від того, яку дитину відкрив оператор. Тобто відбір
   видимості — це КОПІЯ для показу, а не редагування доказу. Знімок
   робиться до рендера, і після обох рендерів payload мусить бути
   побітово тим самим. */
const знімок=JSON.stringify(РЕКОРД);
state.decisionChild='Норма висіву';
context.__detail(РЕКОРД);
state.decisionChild='Гібрид / сорт';
context.__detail(РЕКОРД);
state.decisionChild=null;
context.__detail(РЕКОРД);
assert(JSON.stringify(РЕКОРД)===знімок,
  'opening a decision child must not mutate the direction payload a future consumer reads');
/* І звужений вид мусить бути іншим обʼєктом, а не тим самим напрямом:
   інакше наступний читач отримав би вже обрізані масиви. */
const звуж=context.__scoped
  ? context.__scoped(РЕКОРД)
  : null;
if(звуж){
  assert(звуж!==РЕКОРД,'the scoped view must be a copy, not the payload itself');
  assert(звуж.effect_estimates!==РЕКОРД.effect_estimates
    &&звуж.quantities!==РЕКОРД.quantities,
    'the scoped view must not share the arrays and maps it filters');
  assert(JSON.stringify(РЕКОРД)===знімок,
    'and building the scoped view must leave the payload untouched');
}

/* ── 17 · ДОВІДКА ДОХОДИТЬ ДО ПОВНОЇ АКТИВНОЇ ДЕТАЛІ ─────────────
   GO §D вимагає перевіряти «entire real active detail», а не лише
   ізольований блок. Довідка мусить бути видна саме там, і саме там не
   має права дати ні тонн, ні гривень. */
assert(/е03-rate-ref/.test(повнаДеталь),
  'the advisory band must reach the full active detail, not only the isolated block');
const довідковий=повнаДеталь.slice(повнаДеталь.indexOf('е03-rate-ref'));
assert(/140 кг\/га/.test(довідковий.replace(/\u00a0/g,' '))
  &&/200 кг\/га/.test(довідковий.replace(/\u00a0/g,' ')),
  'in the unit the farm records');
assert(/ВИЩЕ довідкової смуги/.test(довідковий),
  'and with where the recorded number sits said in words');
assert(/не доведена втрата/.test(довідковий),
  'and declared not a verdict on the practice');
/* І головне: довідка НЕ стала числом відгуку в повній деталі. */
const довідковийБлок=довідковий.slice(0,довідковий.indexOf('</div>'));
assert(!/т\/га/.test(довідковийБлок)&&!/грн/.test(довідковийБлок),
  'the reference must print neither tonnes nor money inside the full detail');

/* ── 18 · ПРИДАТНА НОРМА В КЛІТИНІ — ВІДПОВІДЬ, А НЕ «НЕ ВСТАНОВЛЕНО»
   Координатор #6108302230 §3. Клітина без числа через ПРИДАТНІСТЬ
   мусить казати саме це. «Не встановлено» там читалось би так, ніби
   про норму нічого не з'ясовано, — а з'ясовано, що вона не була
   причиною. */
const придатнаКл=context.d1OriginCell({
  signed_t_ha:null,
  rate_suitability:'RECORDED_RATE_IS_SUITABLE_FOR_THESE_CONDITIONS',
  why_this_verdict:'the recorded rate lies inside the condition reference',
  condition_reference_low:60000,condition_reference_high:86485,
  condition_reference_unit:'SOWN_SEEDS_PER_HA',
  no_quantified_credit_is_defensible:true,
  this_is_not_a_zero_effect:true,
  a_suitable_rate_is_a_finding_not_a_missing_value:true,
},ЗОВН);
assert(/норма підходить цим умовам/.test(придатнаКл),
  'a suitable rate must be stated in the cell itself');
assert(!/Не встановлено/.test(придатнаКл),
  'and must NOT read as an unestablished value');
assert(/НЕ те саме, що нульовий вплив/.test(придатнаКл),
  'and must be distinguished from a zero effect inside the cell');
assert(/довідка умов 60 тис/.test(придатнаКл.replace(/\u00a0/g,' ')),
  'and the reference it was judged against stays visible');
assert(!/т\/га/.test(придатнаКл)&&!/грн/.test(придатнаКл),
  'and no number is printed for a suitable rate');
/* А справжня відсутність доказу й далі читається як відсутність. */
const порожняВнутр=context.d1OriginCell({
  signed_t_ha:null,why_absent:'SEEDING_RATE_NOT_RECORDED'},ВНУТР);
assert(/Не встановлено/.test(порожняВнутр),
  'a genuinely absent cell still reads as absent, with its named reason');

console.log('PASS: Screen 03 seeding-rate child renders both poles × both origins, '
  +'keeps every sign, names every absence, and never lets a genotype number stand in for the rate');

/* ── 14 · АГРОНОМІЧНА ЧИСЛОВА ТАБЛИЦЯ КНИГИ · Owner GO §5 ─────────────
   Таблиця малюється ЛИШЕ для культур, якими керує канонічна книга, і
   лише всередині чинної дитини «Норма висіву». Тут перевіряється, що
   вона показує числа з їхнім базисом, правилом і джерелом — і при цьому
   нічого не призначає. */
function книжковийНапрям(extra) {
  const e=Object.assign({
    crop_is_governed_by_the_canonical_workbook:true,
    rate_authority:{matrix_version:'FF-D1-SEED-MATRIX/1.0'},
    recorded_rate:556000,
    recorded_rate_basis:'SOWN_SEEDS_PER_HA',
    recorded_rate_unit_text:'556 тис. шт/га',
    workbook_state:'ROW_GIVES_A_POINT_NOT_A_BAND_SO_NO_DEFICIT_IS_ASSERTED',
    workbook_rule_id:'V-R10',
    workbook_direction:'RECORDED_RATE_IS_ABOVE_THE_ROW_VALUE',
    workbook_range_role:'APPROXIMATE_POINT',
    workbook_reference_band:{row_from:450000,row_to:550000,
      adjusted_from:450000,adjusted_to:550000,adjustments_applied:[]},
    basis_vocabulary_alignment:{product_basis:'SOWN_SEEDS_PER_HA',
      workbook_basis:'SOWN_PHYSICAL_SEEDS_PER_HA',
      is_a_vocabulary_alignment_not_a_unit_conversion:true},
    conditions_read:{recorded_sowing_date:'2021-08-20',row_spacing_cm:null,
      cation_exchange_capacity:15.45,organic_matter_percent:3.45,
      soil_texture_class:'LOAM'},
    workbook_rate_verdict:{
      rule_id:'V-R10',row_basis:'SOWN_PHYSICAL_SEEDS_PER_HA',
      range_role:'APPROXIMATE_POINT',rule_status:'ACTIVE_LOCAL_ESTIMATE',
      evidence_strength:'LOW',source_ids:['L063'],
      a_point_is_not_a_hard_limit:true,
      why_this_verdict:'рядок книги дає ТОЧКУ, а не смугу',
      sourced_sowing_windows:[
        {rule_id:'DT04',window_text:'15–25 серпня',
         verdict:'RECORDED_DATE_IS_INSIDE_THIS_WINDOW'},
        {rule_id:'DT02',window_text:'5 серпня–1 жовтня',
         verdict:'RECORDED_DATE_IS_INSIDE_THIS_WINDOW'}],
      matrix_selection:{rows_considered:43,rows_sharing_the_recorded_basis:17,
        applicable:[{rule_id:'V-R10',range_role:'APPROXIMATE_POINT'}],
        conflicting_rows:null,
        conflict_resolution:{set_aside:[{rule_id:'V-R08'},{rule_id:'V-R12'}]},
        rows_that_decline_to_be_a_limit:[]},
    },
  },extra.expert||{});
  return {direction_key:'hybrid',
    component_assessments:Object.assign({
      rate_bipolar_2x2:matrix({}),
      rate_expert_response:e,
      pre_sowing_phase_climate:extra.climate===undefined?{
        state:'PRE_SOWING_WINDOWS_READ',decision_date:'2021-08-20',
        windows:[{window:{window_id:'RAPE_SOWING_DT04_LOCAL'},
          state:'PRE_SOWING_CLIMATOLOGY_READY',
          years_complete:30,years_considered:30,
          periods_agree_on_the_profile:null,
          candidate_working_periods:[{period_id:'FULL_SERIES_BEFORE_THE_DECISION',
            state:'QUANTILES_READY',n:30,p10_mm:2,p50_mm:12,p90_mm:32,
            w09:{profile:null,state:'W09_IS_MAIZE_ONLY'}}]}],
      }:extra.climate,
    },extra.components||{})};
}
state.decisionChild='Норма висіву';
const кн=context.__scoped
  ?context.__detail(context.__scoped(книжковийНапрям({})))
  :context.__detail(книжковийНапрям({}));

/* 14а · ЧИСЛО СТОЇТЬ ПРИ КАНОНІЧНОМУ БАЗИСІ КНИГИ, А НЕ САМО. */
assert(/450\s?000/.test(кн.replace(/ /g,' ')),
  'the workbook effective interval must be shown');
assert(/SOWN_PHYSICAL_SEEDS_PER_HA/.test(кн),
  'the interval must carry the canonical workbook basis, never a bare number');
assert(/V-R10/.test(кн),'the applicable workbook rule ID must be named');
assert(/L063/.test(кн),'the source of the selected row must be named');
assert(/ACTIVE_LOCAL_ESTIMATE/.test(кн),'the rule status must be visible');
assert(/LOW/.test(кн),'the evidence strength must be visible');
assert(/FF-D1-SEED-MATRIX\/1\.0/.test(кн),
  'the authority of the numbers must be named');

/* 14б · ТОЧКА НЕ ВИДАЄТЬСЯ ЗА МЕЖУ. */
assert(/не тверда межа|НЕ є межею/.test(кн),
  'a point role must say in words that it is not a hard limit');
assert(/недобору не оголошено/.test(кн),
  'a point must not produce a deficit statement');
assert(/вище/.test(кн),'the direction of the recorded rate must still be stated');

/* 14в · ТАБЛИЦЯ НІЧОГО НЕ ПРИЗНАЧАЄ Й НЕ ДАЄ ГРОШЕЙ. */
assert(/не припис сівалці/.test(кн),
  'the table must state it prescribes nothing');
assert(/не є відсотком урожаю/.test(кн),
  'the table must separate a seed-rate percent from a yield percent');
assert(!/рекоменд/i.test(кн),'the table must issue no recommendation');
/* Розмовна одиниця перевіряється САМЕ В ТАБЛИЦІ: повна деталь напряму
   законно містить «Записана норма: 65 тис. насінин/га» в іншому місці,
   і зріз по всій деталі ловив би чужий рядок замість свого. */
const таблиця=блок(кн,'<section class="е03-wb">','</section>');
assert(!/насінин|нас\.\/га|тис\. ?нас/.test(таблиця),
  'the table must not fall back to the colloquial prescription unit');
assert(!/грн|UAH|₴/.test(таблиця.replace(/е03-/g,'')),
  'the agronomic table itself must carry no money');

/* 14г · ПЕРЕДСІВНИЙ ШАР НАЗВАНИЙ І НЕ ЗЛИТИЙ ІЗ ФАКТИЧНОЮ ПОГОДОЮ. */
assert(/p10\/p50\/p90/.test(кн),'the pre-sowing phase quantiles must be shown');
assert(/n=30/.test(кн),'the coverage n of the quantiles must be shown');
assert(/робочий період не обрано/.test(кн),
  'the table must say no working period was chosen (D23)');
assert(/W15|D24/.test(кн),
  'the table must separate decision-time climate from the actual season');
assert(/профіль A\/B\/C для цього вікна не рахувався/.test(кн),
  'an uncomputed A/B/C profile must be named, not shown as a disagreement');

/* 14д · ВІДКЛАДЕНІ Й КОНФЛІКТНІ РЯДКИ ВИДНО, А НЕ УСЕРЕДНЕНО. */
assert(/V-R08/.test(кн)&&/V-R12/.test(кн),
  'rows set aside as unverifiable must stay visible');
assert(/звірити нічим/.test(кн),
  'the reason a row was set aside must be named');
const конфл=context.__detail(книжковийНапрям({expert:{
  workbook_state:'APPLICABLE_ROWS_CONFLICT_AND_NO_TIE_BREAKER_IS_JUSTIFIED',
  workbook_rule_id:null,workbook_reference_band:{},
  workbook_rate_verdict:{conflicting_rows:[{rule_id:'G-C02'},{rule_id:'G-C03'}],
    matrix_selection:{rows_considered:37,rows_sharing_the_recorded_basis:14,
      applicable:[],conflicting_rows:[{rule_id:'G-C02'},{rule_id:'G-C03'}],
      conflict_resolution:null,rows_that_decline_to_be_a_limit:[]}}}}));
assert(/G-C02/.test(конфл)&&/G-C03/.test(конфл),
  'a conflict must show both conflicting rule IDs');
assert(/не усереднено/.test(конфл),
  'a conflict must say it was not averaged');

/* 14е · ЧУЖА КУЛЬТУРА ТАБЛИЦІ КНИГИ НЕ ОТРИМУЄ ЗОВСІМ. */
const чужа=context.__detail(книжковийНапрям({
  expert:{crop_is_governed_by_the_canonical_workbook:false}}));
assert(!/FF-D1-SEED-MATRIX/.test(чужа),
  'a crop the workbook does not govern must not get the workbook table');

/* 14ж · ВІДСУТНІЙ ПЕРЕДСІВНИЙ ШАР — НАЗВАНА ВІДСУТНІСТЬ, НЕ НУЛЬ. */
const безКлімату=context.__detail(книжковийНапрям({climate:{
  state:'NO_DAILY_SERIES_FOR_THIS_WEATHER_POINT',
  why:'добового ряду цієї метеоточки немає'}}));
assert(/не встановлено/.test(безКлімату),
  'a missing pre-sowing layer must be a named absence');
assert(!/\b0 мм\b/.test(безКлімату),
  'a missing pre-sowing layer must never render as zero millimetres');
state.decisionChild=null;
console.log('ok · agronomic numeric table of the canonical workbook');
