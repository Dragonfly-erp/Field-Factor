'use strict';
// Шість полиць на екрані 03: картки рендеряться з проєкції бекенду й
// нічого не рахують. Сторожа перевіряє РОЗМІТКУ в Node-VM на синтетичному
// payload: шість карток, статус, окремі грошові читання без суми,
// відсутнє число — не нуль, незастосовний слот названий, назви полів API
// не протікають у текст, дев'ять пелюсток у коді лишаються.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const vm=require('node:vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const css=fs.readFileSync('app/web/звіт-03.css','utf8');
const start=source.indexOf('  const SHELF_STATUS_LABEL=');
const end=source.indexOf('  function newWorkspace() {',start);
assert(start>=0&&end>start,'the shelf renderers exist in the money workspace');

const ctx={Number,String,Object,Array,Math,Set,isFinite,JSON,Intl,
  esc:value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
  num:(value,digits=0)=>Number(value).toLocaleString('uk-UA',{minimumFractionDigits:digits,maximumFractionDigits:digits}),
  state:{decisionGroup:'nutrition'},
  outline:()=>'<svg></svg>'};
vm.createContext(ctx);
vm.runInContext(source.slice(start,end),ctx);

const card=(shelf_key,label,status,main,keys,extra={})=>({
  shelf_key,label,status,assessment_label:'обмежує',evidence_count:3,main_direction_key:main,direction_keys:keys,
  headline:`${label}: обмежує; грошових читань з числом 1.`,
  sub_petals:keys.map(k=>({label:`підпелюстка ${k}`,direction_key:k})),
  money:{readings:[],readings_with_a_number:0,readings_absent:0,no_total_is_computed:true},
  insights:[],missing:[],instruments:[],
  explanation:[{key:'what_was_done',label:'Що зробили',applies:true,lines:['внесено N 100 кг/га']},
    {key:'peer_fields',label:'Інші поля',applies:false,lines:[],why_not:'порівняння з іншими полями є лише в нормі висіву й строку сівби'},
    {key:'by_year',label:'По роках',applies:true,lines:[{season:2025,crop:'К',assessment:'обмежує',evidence_count:2,money_readings_with_a_number:1,is_selected:true}]}],
  ...extra});
const nutrition=card('живлення','Живлення','support','nutrition',['nutrition','liming','precision'],{
  money:{readings:[
    {direction_key:'nutrition',money_type:'HISTORICAL_DIAGNOSTIC',money_type_label:'історія · діагностика',sign:'NEGATIVE',uah_per_ha:null,t_ha:1.07,state:'PHYSICAL_ONLY',why_no_number:null,condition:'оцінка внеску причини P'},
    {direction_key:'nutrition',money_type:'PROSPECTIVE_ACTION_GROSS',money_type_label:'можливість · валово',sign:'POSITIVE',uah_per_ha:22215.9,t_ha:1.06,state:'NUMBER',condition:'можлива зміна: Скоригувати фосфор · клітина F_external (умовно) за правилом (DEC-033) і вікном D2-R2-WHEAT_W-2025-08-30; метод Mehlich-3'},
    {direction_key:'liming',money_type:'HISTORICAL_DIAGNOSTIC',money_type_label:'історія · діагностика',sign:'UNKNOWN',uah_per_ha:null,t_ha:null,state:'ABSENT_WITH_REASON',why_no_number:'протокол датований після сезону'},
    {direction_key:'nutrition',money_type:'HISTORICAL_DIAGNOSTIC',money_type_label:'історія · діагностика',sign:'NEUTRAL',uah_per_ha:0,t_ha:0,state:'LEGITIMATE_ZERO',condition:'K достатньо'},
    {direction_key:'precision',money_type:null,state:'NOT_A_MONEY_OWNER',why_no_number:'точне управління — спосіб виконання тих самих дій',uah_per_ha:null,t_ha:null}],
    readings_with_a_number:2,readings_absent:1,no_total_is_computed:true},
  insights:[{sentence:'Можливість: можлива зміна: Скоригувати фосфор. Масштаб: +22 216 грн/га.',risk:'виправлення одного чинника може не дати відгуку',opportunity:'валова можливість наступного сезону'}],
  missing:[{label:'протокол, датований до сезону',what_to_do:'Заповнити запис у формі прийому даних.',kind:'OUTSIDE_APPROVED_MODEL'}],
  instruments:[{action_id:'action.correct_phosphorus',display_name:'Скоригувати фосфор',shelf_role:'DECISION',shelf_role_label:'тут ухвалюється рішення',role_label:'коригувати після перевірки',is_register_only:false,decision_owner:'живлення',why:'рівень нижче порогу'},
    {action_id:'action.calibrate_application_equipment',display_name:'Відкалібрувати техніку внесення',shelf_role:'SPATIAL_EXECUTION',shelf_role_label:'спосіб виконання',is_register_only:true,decision_owner:null}]});
const hybridVisual={kind:'d1_grid',rows:[
  {label:'Норма висіву',cells:[{pole:'минуле',state:'NUMBER',t_ha:-0.12,uah_per_ha:null,sign:'NEGATIVE'},{pole:'майбутнє',state:'NO_NUMBER',why_no_number:'модель поза опорою'}]},
  {label:'Гібрид / сорт',cells:[{pole:'минуле',state:'NO_READING'},{pole:'майбутнє',state:'NUMBER',uah_per_ha:446,t_ha:0.06,sign:'POSITIVE'}]}]};
const sowingVisual={kind:'d2_window',window:['2025-04-20','2025-04-20','2025-05-01','2025-05-10'],factual:'2025-04-28',
  class:'ACCEPTABLE',soy_weather_favourable_from:'2025-04-22',soy_cold_risk:false};
const rotationVisual={kind:'rotation_seq',crop:'Горох',predecessors:['Кукурудза на зерно','Ріпак озимий'],consecutive_years:0};
const protectionVisual={kind:'protection_events',events:9,by_class:{'гербіцид':5,'фунгіцид':2},modes_of_action:['HRAC 2','FRAC 3']};
const tillageVisual={kind:'tillage_ops',operations:['Оранка','Культивація'],seasons_with_record:6};
nutrition.visual={kind:'nutrient_bars',applied:[{element:'N',kg_ha:47},{element:'P2O5',kg_ha:9},{element:'S',kg_ha:null}],
  measured:[{key:'pH_KCl',label:'pH KCl',value:6.92},{key:'P_Bray',label:'P, мг/кг',value:83.3}],measured_zones:3,
  zones:[{zone:'F_Z1',sampled:'2026-08-12',ph:5.4,p:28,k:null}]};
const cards=[card('ротація','Ротація та вибір культури','unknown','rotation',['rotation'],{visual:rotationVisual}),
  card('гібрид','Гібрид / сорт і норма висіву','support','hybrid',['hybrid'],{visual:hybridVisual}),
  card('сівба','Сівба та строки','partial','sowing',['sowing','water'],{visual:sowingVisual}),nutrition,
  card('захист','Захист','support','protection',['protection','precision'],{visual:protectionVisual}),
  card('обробіток','Обробіток і трафік','support','tillage',['tillage','water'],{visual:tillageVisual})];
const payload={data_snapshot_id:'еталон-тест',assessment_revision:{recorded_at:'2026-10-20T09:01:33+00:00'},
  atoms_projection:{state:'PROJECTED',atom_count:854,interpretation_count:282,shelves_by_season:{'2025|К':cards},
    recalculation:{state:'STALE_INPUTS_CHANGED',last:{label:'закриття сезону 2026',recalculated_at:'2026-10-20T10:00:00+00:00'},changed_since_last:['prices']}}};
const season={season:2025,crop:'К'};

const html=ctx.shelfCardsMarkup(payload,season,{контур:[]});
assert.equal((html.match(/<article class="е03-shelf-card/g)||[]).length,6,'six shelf cards, one per shelf');
assert.ok(html.indexOf('Ротація та вибір культури')<html.indexOf('Гібрид / сорт')&&html.indexOf('Живлення')<html.indexOf('Захист'),'shelf order follows the backend');
assert.match(html,/є підтверджені читання/);assert.match(html,/частково встановлено/);assert.match(html,/не встановлено/);
assert.match(html,/\+22 216 грн\/га/,'a prospective amount renders signed in UAH/ha');
assert.match(html,/−1,07 т\/га/,'a physical-only reading survives without money');
assert.match(html,/не розраховано/,'an absent reading says so');
assert.match(html,/протокол датований після сезону/,'the named reason reaches the agronomist');
assert.match(html,/0,00 грн\/га/,'a legitimate zero is shown as a number');
assert.equal((html.match(/0,00 грн\/га/g)||[]).length,1,'zero appears only for the legitimate zero, never for an absent reading');
assert.match(html,/не додаються ні в рядок, ні в підсумок/,'the screen says shelf money is never summed');
assert.ok(!/Разом|Загальна оцінка поля|Рекомендована культура/.test(html),'no field total and no recommended crop');
assert.match(html,/точне управління — спосіб виконання/,'a non-owner key explains why it has no money');
assert.match(html,/не застосовується: порівняння з іншими полями/,'an inapplicable slot is named, not drawn');
assert.match(html,/2 із 3 слотів/,'the explanation summary counts applicable slots');
assert.match(html,/Це НЕ гривні/,'the evidence counter is explained');
assert.match(html,/ще не підключений до виконання/,'a register-only instrument is never offered as ready');
assert.match(html,/придатність саме для цього поля ще не перевірена/,'an active instrument is not shown as ready');
assert.match(html,/не припис/,'instruments are declared not a prescription');
assert.match(html,/входи змінились — потрібен перерахунок: prices/,'the stale flag names what changed');
assert.match(html,/Розраховано станом на 2026-10-20 10:00/,'the calculation version is visible');
assert.match(html,/Заповнити запис у формі прийому даних/,'what to fill reaches the card');
for(const leaked of ['money_type','uah_per_ha','NOT_A_MONEY_OWNER','PHYSICAL_ONLY','ABSENT_WITH_REASON','is_an_executable_prescription','HISTORICAL_DIAGNOSTIC','direction_keys'])
  assert.ok(!html.includes(leaked),`client markup must not print the API field name ${leaked}`);
// Візуальний стандарт §2.3: службові коди не доходять до екрана, звичайні назви методів лишаються.
for(const code of ['F_external','DEC-033','D2-R2-WHEAT_W'])assert.ok(!html.includes(code),`service code ${code} must not reach the screen`);
assert.match(html,/Mehlich-3/,'a method name with a dash is not mistaken for a code');
assert.equal((html.match(/<b>\+22\s216 грн\/га<\/b>/g)||[]).length,1,'each reading is shown exactly once on the card');
assert.equal((html.match(/data-f03-shelf="/g)||[]).length,6+cards.reduce((n,c)=>n+c.sub_petals.length,0),'every sub-petal and every card opens the direction detail');
assert.ok(!html.includes('data-f03-group'),'shelf cards never pretend to be the nine petal buttons');
assert.match(html,/aria-pressed="true"/,'the active direction is marked on its sub-petal');

// C5 · свій вид полиці: 2×2 D1 і вікно D2 з датою сівби.
assert.match(html,/class="е03-vis-grid"/,'D1 shelf draws its 2×2 grid');
assert.match(html,/−0,12 т\/га/,'a D1 cell shows its signed reading');
assert.match(html,/е03-vis-none" title="модель поза опорою">—/,'an absent D1 cell is a named dash, not zero');
assert.match(html,/class="е03-vis-window"/,'D2 shelf draws the sowing window');
assert.match(html,/посів 28\.04/,'the factual sowing date is marked on the window');
assert.match(html,/тепло ґрунту сприятливе з 22\.04/,'soy weather favourability is shown');
assert.ok(!/холодний ризик/.test(html),'no cold-risk chip without cold risk');
const hold=ctx.shelfCardsMarkup({atoms_projection:{state:'PROJECTION_FAILED',why:'тест'}},season,null);
assert.match(hold,/не спроєктовано: тест/,'a failed projection is reported, not faked');
assert.equal((hold.match(/е03-shelf-card/g)||[]).length,0,'no cards without a projection');

assert.ok(source.includes("data-f03-group"),'the nine petal buttons stay in the source');
assert.ok(source.includes('<details class="е03-nine-scheme">'),'the nine-direction scheme stays reachable, collapsed');
assert.ok(source.includes('${shelves}${graph}'),'cards come before the scheme in the money workspace');
assert.ok(source.includes('b.dataset.f03Shelf'),'a card click selects the direction like a petal does');
for(const selector of ['.е03-shelf-grid','.е03-shelf-card.support','.е03-shelf-card.partial','.е03-shelf-card.unknown','.е03-shelf-reading.absent b','.е03-shelf-version.stale_inputs_changed em','.е03-nine-scheme'])
  assert.ok(css.includes(selector),`missing style for ${selector}`);
// F2 · свій вид ротації, живлення, захисту й обробітку.
assert.match(html,/class="е03-vis-seq"/,'rotation shelf draws the crop sequence');
assert.match(html,/Ріпак озимий<\/span><i>→<\/i><span>Кукурудза на зерно<\/span><i>→<\/i><span class="now">Горох/,'oldest predecessor first, current crop last');
assert.match(html,/47 кг\/га/,'applied nitrogen is shown in kg/ha');
assert.match(html,/<span>S<\/span><div><\/div><b>—<\/b>/,'an unrecorded nutrient is a dash, never a zero bar');
assert.match(html,/зон 3/,'soil chips name the zones');
assert.match(html,/зони · протокол від 2026-08-12/,'zonal soil carries its lab protocol date, not a season');
assert.match(html,/<th>Z1<\/th><td>5,4<\/td><td>28<\/td><td>—<\/td>/,'a zone row shows pH, P and a dash for unmeasured K');
assert.match(html,/<b>9<\/b><span>обробок у сезоні/,'protection shows the number of applications');
assert.match(html,/е03-vis-moa">HRAC 2/,'modes of action are listed');
assert.match(html,/записи обробітку: 6 сезонів/,'tillage shows the recorded operations');
// «Фактори в деталях»: смужки праворуч і рядки ліворуч — той самий ранг
// проти оцінок полів (`оцінка`); `бал` давав 10/10 замість 0,8 (20.10.2026).
for(const call of source.match(/farmAxis\([^)]*\)/g)||[])
  assert.ok(!/\.бал/.test(call),`farmAxis ranks against field scores, not бал: ${call}`);
assert.ok(source.includes('е03-crop-seq'),'crop history renders as chips, not one run-on line');
console.log('check_screen03_shelves_render: OK');
