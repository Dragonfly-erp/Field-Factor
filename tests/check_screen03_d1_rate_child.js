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

/* Зріз А · справжні словники й текстові помічники: ярлики полюсів і
   причини відсутності мусять проходити через той самий `apiText`, яким
   користується решта екрана, інакше тест перевіряв би свою заглушку. */
const aBegin=source.indexOf('  const screen03Labels = {');
const aEnd=source.indexOf('  const clientUnit = value =>',aBegin);
/* Зріз Б · самі рендерери D1 разом з дитиною «Норма висіву». */
const bBegin=source.indexOf('  const d1Reasons={');
const bEnd=source.indexOf('  function effectMarkup(direction) {',bBegin);
assert(aBegin>=0&&aEnd>aBegin,'the shared Screen 03 text helpers must be present');
assert(bBegin>=0&&bEnd>bBegin,'the D1 renderer helpers must be present');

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
vm.runInContext(source.slice(bBegin,bEnd),context);
/* `const`-помічники живуть у лексичній області контексту й самі
   властивостями глобального обʼєкта не стають: щоб тест читав САМ
   `apiText`, а не свою заглушку, він експортується зсередини. */
vm.runInContext('globalThis.__apiText=apiText;globalThis.__d1CellReason=d1CellReason;'
  +'globalThis.__d1CellReasons=d1CellReasons;',context);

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
function direction(m) {
  return {direction_key:'hybrid',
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
assert(/\+2,17 т\/га/.test(чуже),'the direction-level contrast is shown as itself');
assert(/добір гібриду \/ сорту/.test(чуже)&&/не є<\/b> результатом норми висіву/.test(чуже),
  'the direction-level contrast must be labelled as NOT the rate number and name its component');
assert(!/GENOTYPE/.test(чуже)&&!/не названій/.test(чуже),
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
assert.strictEqual((чіпи.match(/<button type="button" data-f03-child=/g)||[]).length,3,
  'all three children must be reachable buttons');
assert(!/disabled|aria-disabled|hidden|tabindex="-1"/.test(чіпи),
  'the child chips must not be disabled or removed from the tab order');

/* ── 8 · ІНША ДИТИНА НЕ ПОКАЗУЄ МАТРИЦЮ НОРМИ ────────────────────── */
state.decisionChild='Підбір гібриду / сорту';
const інша=context.d1RateChildMarkup(direction(повна));
assert(!/е03-rate-2x2/.test(інша)&&!/0,84/.test(інша),
  'the rate matrix and its numbers appear only under the rate child');
assert(/е03-rate-hint/.test(інша),'the other child says its own calculation is not open yet');

/* ── 9 · БЕЗ МАТРИЦІ — НАЗВАНА ВІДСУТНІСТЬ, БЕЗ ВИГАДАНИХ ЧИСЕЛ ──── */
state.decisionChild='Норма висіву';
const без=context.d1RateChildMarkup(direction(null));
assert(/розрахунку немає/.test(без)&&!/т\/га/.test(без)&&!/грн\/га/.test(без),
  'with no matrix the child states the absence and invents no number');

/* ── 10 · СПРАВЖНІ ДАНІ ЦЬОГО ГОСПОДАРСТВА: НУЛЬ ЗАПОВНЕНИХ КЛІТИН ─ */
const порожня=context.d1RateChildMarkup(direction(matrix({})));
assert.strictEqual((порожня.match(/Не встановлено/g)||[]).length,4,
  'when no origin produced a number, all four cells say so by name');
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

/* ── 13 · ДИТИНА ВМОНТОВАНА В АКТИВНИЙ ШЛЯХ, А НЕ В LEGACY ───────── */
const деталь=source.slice(source.indexOf('е03-direction-detail'));
assert(/\$\{d1RateChildMarkup\(direction\)\}/.test(деталь),
  'the rate child must be wired into the active direction detail');
assert(/state\.decisionChild==='Норма висіву'&&direction\.direction_key==='hybrid'\?'':d1Markup\(direction\)/
  .test(деталь),
  'under the rate child the single-number D1 block must be suppressed, not shown beside it');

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
for(const знак of ['positive','negative','unknown'])
  assert(new RegExp(`\\.е03-rate-cell\\.${знак}`).test(css),
    `a ${знак} cell must be visually distinct, not merely class-tagged`);

console.log('PASS: Screen 03 seeding-rate child renders both poles × both origins, '
  +'keeps every sign, names every absence, and never lets a genotype number stand in for the rate');
