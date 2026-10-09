/* Behavioral guard for the two independent money contours, the direction's
   available instruments and the collapsed agronomic explanation.

   It executes the new frontend helpers against a SYNTHETIC direction
   payload: no real field identity, geometry or private farm row is used.
   The payload is shaped exactly as the Screen 03 API returns it. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const begin=source.indexOf('  /* ── ГРОШІ НАПРЯМУ');
const end=source.indexOf('  function actionMarkup(direction) {');
assert(begin>=0&&end>begin,'dual-money helpers must be present');

const context={
  Set, Number, String, Object, Array,
  esc:value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
  apiText:value=>{
    if(value===null||value===undefined||value==='')return '';
    if(Array.isArray(value))return value.map(context.apiText).filter(Boolean).join(' · ');
    if(typeof value==='object')return value.why||value.what||value.state||'';
    return String(value);
  },
  ukrainianApiText:value=>context.apiText(value),
  apiLabel:key=>String(key||'').replace(/_/g,' '),
  isApiNumber:value=>value!==null&&value!==undefined&&Number.isFinite(Number(value)),
  num:(value,digits=2)=>Number(value).toFixed(digits).replace('.',','),
  apiNumber:(value,digits=2,unit='т/га')=>context.isApiNumber(value)?`${context.num(value,digits)} ${unit}`:'Не встановлено',
  actionDisplayName:item=>item.display_name||item.action_id||'Інструмент не названий',
};
context.Math=Math;
vm.createContext(context);
vm.runInContext(source.slice(begin,end),context);

/* ── 1 · ІСТОРИЧНИЙ МІНУС І МАЙБУТНІЙ ПЛЮС ─────────────────────────── */
const both={
  direction_key:'water',
  monetary_headline:{
    primary:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:'-1959.95'},
    by_money_type:{
      STRICT_HISTORICAL_ATTRIBUTION:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:'-1959.95',physical_t_ha:0.261326},
      PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'3750.00',action_id:'action.adjust_rotation',horizon:'наступний сезон повернення культури',sensitivity_range_uah_per_ha:{low:'0.00',central:'3750.00',high:'4500.00'}},
    },
  },
};
const money=context.directionMoneyMarkup(both);
assert.match(money,/Історія цього поля/,'the historical contour is named for the agronomist');
assert.match(money,/Можливість наступного сезону/,'the prospective contour is named separately');
assert.match(money,/−1 ?959,95 грн\/га|−1959,95 грн\/га/,'historical money renders as a signed minus in UAH\/ha');
assert.match(money,/\+3750,00 грн\/га/,'prospective money renders as a signed plus in UAH\/ha');
assert.match(money,/не складаються/,'the screen says the two contours are not summed');
assert.ok(!/1790,05|5709,95/.test(money),'the client must never add the two contours together');

/* ── 2 · ДІАПАЗОН ПРИХОДИТЬ ГОТОВИМ, КЛІЄНТ НЕ МНОЖИТЬ ─────────────── */
assert.match(money,/Нижня межа/,'the sensitivity range is readable in money');
assert.match(money,/0,00 грн\/га/,'a sound zero lower bound stays a number');
assert.match(money,/4500,00 грн\/га/,'the upper bound comes from the backend unchanged');
assert.match(money,/не ймовірність/,'the range is declared not a probability');
assert.ok(!source.slice(begin,end).includes('price_uah_t'),'the client must not touch the crop price');
assert.ok(!/\*\s*price|price\s*\*/.test(source.slice(begin,end)),'the client must not multiply anything by a price');

/* ── 3 · ВІДСУТНЄ ЧИСЛО НЕ СТАЄ НУЛЕМ ──────────────────────────────── */
const blocked={
  direction_key:'precision',
  monetary_headline:{
    primary:{money_type:null,uah_per_ha:null},
    by_money_type:{
      HISTORICAL_DIAGNOSTIC_TRANSFERRED:{money_type:'HISTORICAL_DIAGNOSTIC_TRANSFERRED',uah_per_ha:null,why:'еталон сезону не придатний до грошової оцінки'},
      SPATIAL_COST_AVOIDANCE:{money_type:'SPATIAL_COST_AVOIDANCE',uah_per_ha:null,why_not_calculated:'потрібна доведена площа зон і авторитет вартості ресурсу'},
    },
  },
};
const none=context.directionMoneyMarkup(blocked);
assert.match(none,/Не розраховано/,'a missing amount says so');
assert.match(none,/еталон сезону не придатний/,'the named historical reason reaches the agronomist');
assert.match(none,/доведена площа зон/,'the named prospective reason reaches the agronomist');
assert.ok(!/0,00 грн\/га/.test(none),'a missing amount is never shown as zero');

/* ── 4 · ЧАСТКОВО ЗАБЛОКОВАНА МЕЖА ЛИШАЄТЬСЯ NULL ──────────────────── */
const partial={direction_key:'rotation',monetary_headline:{primary:{},by_money_type:{
  PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'1200.00',sensitivity_range_uah_per_ha:{low:'0.00',central:'1200.00',high:null}},
}}};
const partialMarkup=context.directionMoneyMarkup(partial);
assert.match(partialMarkup,/Верхня межа<\/small><b>не розраховано/,'a blocked bound stays unavailable, not zero');

/* ── 5 · СЦЕНАРІЙ БЕЗ ДІАПАЗОНУ НЕ ОТРИМУЄ ВИГАДАНИХ МЕЖ ───────────── */
const noRange={direction_key:'liming',monetary_headline:{primary:{},by_money_type:{
  PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'900.00'},
}}};
const noRangeMarkup=context.directionMoneyMarkup(noRange);
assert.match(noRangeMarkup,/\+900,00 грн\/га/,'the central amount still renders');
assert.ok(!/Нижня межа/.test(noRangeMarkup),'absent bounds are not fabricated by the client');

/* ── 6 · ПОШУКОВА ОЦІНКА ВИГЛЯДАЄ ПОШУКОВОЮ ────────────────────────── */
const exploratory={direction_key:'rotation',monetary_headline:{primary:{},by_money_type:{
  PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'9000.00',headline_is_exploratory_only:true},
}}};
assert.match(context.directionMoneyMarkup(exploratory),/Пошукова оцінка/,'an exploratory amount is visibly exploratory');
assert.ok(!/Пошукова оцінка/.test(money),'a source-compatible amount is not labelled exploratory');

/* ── 7 · ДОСТУПНІ ІНСТРУМЕНТИ ЗА РОЛЛЮ ─────────────────────────────── */
const withInstruments={
  direction_key:'protection',
  available_instruments:[
    {action_id:'action.adjust_protection_program',display_name:'Змінити програму захисту',role:'PRIMARY_DECISION',role_label:'Тут ухвалюється рішення',mechanism:'Склад, доза й строки програми визначаються за фактичним тиском.',solver_owner_label:'Солвер захисту',runtime_readiness:'CATALOG_ACTIVE_FIELD_READINESS_UNVERIFIED'},
    {action_id:'action.scout_crop',display_name:'Обстежити посів · скаутинг',role:'PRIMARY_DECISION',role_label:'Тут ухвалюється рішення',mechanism:'Без обстеження посіву тиск невідомий.',solver_owner_label:'Солвер захисту',runtime_readiness:'NOT_CONNECTED'},
    {action_id:'action.adjust_rotation',display_name:'Змінити послідовність культур',role:'CONSTRAINT',role_label:'Обмеження для рішення',mechanism:'Послідовність культур задає, який тиск доведеться стримувати.',solver_owner_label:'Солвер ротації',runtime_readiness:'CATALOG_ACTIVE_FIELD_READINESS_UNVERIFIED'},
  ],
};
const instruments=context.instrumentsMarkup(withInstruments);
assert.match(instruments,/Можливі інструменти цього напряму/,'U3: the section says POSSIBLE, not available-and-ready');
assert.ok(!/Доступні інструменти/.test(instruments),'U3: catalog presence must not read as readiness');
assert.match(instruments,/Змінити програму захисту/,'U2: the backend display name is used');
assert.match(instruments,/Тут ухвалюється рішення/,'the role is shown in client language');
assert.match(instruments,/Обмеження для рішення/,'a constraint role is shown as such');
assert.match(instruments,/Рішення ухвалює: Солвер ротації/,'the responsible owner is named for a borrowed instrument');
assert.match(instruments,/ще не підключений до виконання/,'U3: a register-only instrument is never offered as ready');
assert.match(instruments,/Придатність саме для цього поля ще не перевірена/,'U3: catalog ACTIVE is shown as unverified for this field, not as ready');
assert.ok(!instruments.includes('runtime_readiness'),'the API field name must not reach the client');
assert.match(instruments,/не друга дія/,'the screen says a shared instrument is not a second action');
assert.ok(instruments.indexOf('Тут ухвалюється рішення')<instruments.indexOf('Обмеження для рішення'),'decisions come before constraints');

/* ── 8 · НАПРЯМ БЕЗ ВЛАСНИХ РІШЕНЬ КАЖЕ ЧОМУ ───────────────────────── */
const waterInstruments={direction_key:'water',why_direction_owns_no_decision:'Водний режим не є керованою дією: дощ не можна внести.',available_instruments:[
  {action_id:'action.place_crop',display_name:'Розмістити іншу культуру на полі',role:'DIAGNOSTIC_LINK',role_label:'Діагностичний звʼязок',mechanism:'Вразливість культури до водного режиму цього поля.',solver_owner_label:'Солвер ротації',runtime_readiness:'CATALOG_ACTIVE_FIELD_READINESS_UNVERIFIED'},
]};
assert.match(context.instrumentsMarkup(waterInstruments),/дощ не можна внести/,'the agronomist is told why this direction decides nothing');

/* ── 9 · АГРОНОМІЧНЕ ПОЯСНЕННЯ ЗГОРНУТЕ Й КЛІЄНТСЬКЕ ───────────────── */
const withAgronomy={
  direction_key:'water',
  agronomy:{
    agronomic_question:'Скільки води поле мало і чим можна адаптуватись?',
    parameters_that_define_this_direction:[{name:'Опади за фазами',why_it_matters:'Важлива не річна сума, а вода в критичний період.'}],
    mechanisms_of_influence:[{name:'Дефіцит у критичну фазу',how_it_works:'Брак води у фазі наливу прямо зменшує результат.'}],
    strengths_to_look_for:['Поле з доброю водоутримувальною здатністю стабільніше в сухий рік.'],
    practice_errors_to_look_for:['Вимоглива до води культура на полі з малим запасом вологи.'],
    natural_limits_and_risks:['Погода не керована: дощ не можна внести.'],
    competing_explanations:['Ущільнення може імітувати посуху.'],
    available_decisions:['Обрати посухостійкішу генетику.'],
    interactions_with_other_directions:[{direction_key:'nutrition',what_interacts:'Вода обмежує відгук на живлення.'}],
    money_contours:{historical:'Буває суворо приписаним через ворота доказу.',prospective:'Погоду виправити не можна, тому гривня належить адаптації.',cost_avoidance:'Норма, не внесена там, де відгук обмежений водою.'},
  },
};
const agronomy=context.agronomyMarkup(withAgronomy);
assert.match(agronomy,/^<details/,'the explanation is collapsed by default and does not crowd the screen');
assert.match(agronomy,/Пояснення, докази й метод/,'the summary is the agreed compact label');
assert.match(agronomy,/Що варто зберегти/,'a working practice worth keeping is visible');
assert.match(agronomy,/Природні та погодні обмеження/,'natural limits are shown separately from execution errors');
assert.match(agronomy,/Що ще могло дати такий самий результат/,'competing explanations reach the agronomist');
assert.match(agronomy,/не доведена причина цього сезону/,'the frame is not presented as a proven cause');
assert.match(agronomy,/Відсутність виміру не означає/,'unknown is not presented as zero');

/* ── 10 · КЛІЄНТСЬКИЙ ЕКРАН НЕ Є ЗАПИСНИКОМ РОЗРОБНИКА ─────────────── */
for(const rendered of [money,none,partialMarkup,noRangeMarkup,instruments,agronomy]){
  for(const junk of ['undefined','TODO','FIXME','[object Object]','null грн','NaN']){
    assert.ok(!rendered.includes(junk),`client markup must not leak ${junk}`);
  }
}
for(const junk of ['monetary_headline','by_money_type','sensitivity_range_uah_per_ha','is_connected_to_runtime','direction_key']){
  assert.ok(!instruments.includes(junk)&&!agronomy.includes(junk),`client markup must not print the API field name ${junk}`);
}

/* ── 11 · ВІДСУТНІЙ БЕКЕНДНИЙ ВАНТАЖ НЕ МАЛЮЄ ПОРОЖНІХ СЕКЦІЙ ──────── */
assert.strictEqual(context.directionMoneyMarkup({direction_key:'hybrid'}),'','no money payload, no money section');
assert.strictEqual(context.instrumentsMarkup({direction_key:'hybrid'}),'','no instrument payload, no instrument section');
assert.strictEqual(context.agronomyMarkup({direction_key:'hybrid'}),'','no agronomy payload, no explanation section');
assert.strictEqual(context.directionMoneyMarkup(null),'','a missing direction renders nothing');

/* ── 12 · ПЕЛЮСТКОВА ГЕОМЕТРІЯ Й КОМПОЗИЦІЯ НЕ ЗМІНЕНІ ─────────────── */
assert.ok(source.includes('rings=[45,90,135,180]'),'the nine-petal geometry is untouched');
assert.ok(source.includes('data-f03-action'),'the petal action navigation is untouched');
assert.ok(source.includes('${directionMoneyMarkup(direction)}${twoTierMoneyMarkup(direction)}${observationFactsMarkup(direction)}'),'the accepted evidence matrix follows existing two money columns and precedes field facts');
assert.ok(/\$\{actionMarkup\(direction\)\}\$\{instrumentsMarkup\(direction\)\}/.test(source),'instruments follow the existing actions block');
assert.ok(/\$\{agronomyMarkup\(direction\)\}<details class="е03-provenance"/.test(source),'the explanation sits beside the existing provenance details');
/* Два графи — легасі `decisionGraph` і API-backed `screen03DecisionGraph`
   — мають однакові координати. Обидва лишаються незмінними. */
assert.strictEqual((source.match(/cx=380,cy=325,r=217,leafX=758/g)||[]).length,2,'both graphs keep the approved coordinates');
assert.ok(source.includes("i*2*Math.PI/decisionGroups.length"),'the nine petal angles are unchanged');

const css=fs.readFileSync('app/web/звіт-03.css','utf8');
for(const selector of ['.е03-direction-money','.е03-money-pair','.е03-money-range','.е03-instruments','.е03-instrument-group','.е03-agronomy','.е03-petal-money','.е03-petal-legend']){
  assert.ok(css.includes(selector),`missing style for ${selector}`);
}

/* ── 13 · U1 · DEC-033 НАЗВИ Й ГРУПУВАННЯ В САМІЙ ДІАГРАМІ ────────────
   Перевіряється РОЗМІТКА ДІАГРАМИ, а не лише помічники деталі. */
const groupsBlock=source.slice(source.indexOf('const decisionGroups = ['),source.indexOf('// These are existing MODEL PLANES'));
const groupOf=key=>{
  const line=groupsBlock.split('\n').find(row=>row.includes(`{key:'${key}'`));
  assert.ok(line,`decision group ${key} must exist`);
  return line;
};
assert.match(groupOf('hybrid'),/label:'Сорт і гібрид'/,'U1: hybrid is renamed per DEC-033');
assert.match(groupOf('rotation'),/label:'Ротація і вибір культури'/,'U1: rotation is renamed per DEC-033');
assert.ok(!/label:'Культура і гібрид'/.test(groupsBlock),'U1: the old hybrid label is gone');
assert.ok(!groupOf('hybrid').includes('Відповідність культури полю'),'U1: crop suitability no longer sits under hybrid');
assert.ok(groupOf('rotation').includes('Відповідність культури полю'),'U1: crop suitability sits under rotation, where placement is decided');
const keyOrder=[...groupsBlock.matchAll(/\{key:'([a-z]+)'/g)].map(m=>m[1]);
assert.deepStrictEqual(keyOrder,['hybrid','sowing','nutrition','rotation','protection','tillage','liming','water','precision'],'the nine-node order is unchanged');

/* ── 14 · U2 · УСІ 28 КАНОНІЧНИХ ІНСТРУМЕНТІВ МАЮТЬ ЛЮДСЬКУ НАЗВУ ───── */
/* Цей PR свідомо НЕ залежить від backend-гілки, тому таблиця назв може
   бути відсутня у цьому checkout. Коли вона є — перевіряємо всі 28;
   коли немає — кажемо це вголос, а не вдаємо виконану перевірку. */
const matrixPath='app/core/напрями/інструменти.py';
if(fs.existsSync(matrixPath)){
  const matrixSource=fs.readFileSync(matrixPath,'utf8');
  const namesBlock=matrixSource.slice(matrixSource.indexOf('НАЗВА_ІНСТРУМЕНТА = {'));
  const canonicalIds=[...namesBlock.slice(0,namesBlock.indexOf('\n}')).matchAll(/"(action\.[a-z_]+)":/g)].map(m=>m[1]);
  assert.strictEqual(canonicalIds.length,28,`the backend must name all 28 instruments, found ${canonicalIds.length}`);
  assert.strictEqual(new Set(canonicalIds).size,28,'no duplicate action id in the backend name table');
  for(const id of canonicalIds){
    const rendered=context.actionDisplayName({action_id:id,display_name:'Назва з бекенду'});
    assert.strictEqual(rendered,'Назва з бекенду',`U2: ${id} must render the backend display name`);
    assert.notStrictEqual(rendered,'Інструмент не названий',`U2: ${id} must never render as unnamed`);
  }
  console.log('   28/28 instrument names verified against the backend matrix');
}else{
  console.log('   NOT RUN: the backend instrument matrix is not in this checkout (PR #64); the 28/28 name check runs once both branches are together');
}
/* Незалежно від бекенда: будь-яка передана назва мусить дійти до екрана,
   а «Інструмент не названий» лишається тільки для порожнього вантажу. */
assert.strictEqual(context.actionDisplayName({action_id:'action.anything',display_name:'Будь-яка назва'}),'Будь-яка назва','a supplied backend name always wins');
assert.strictEqual(context.actionDisplayName({}),'Інструмент не названий','an empty payload still says so honestly');
assert.ok(source.includes('actionDisplayNamesLegacyFallback'),'the client list is explicitly a legacy fallback');
assert.ok(/apiText\(action\?\.display_name\)\s*\n?\s*\|\|\s*actionDisplayNamesLegacyFallback/.test(source),'U2: the backend name takes precedence over the client fallback');

/* ── 15 · 1C · ОБИДВА КОНТУРИ ВИДНО БІЛЯ КОЖНОЇ ПЕЛЮСТКИ ────────────── */
const petalHeadline={by_money_type:{
  STRICT_HISTORICAL_ATTRIBUTION:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:'-1959.95'},
  PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'3750.00'},
}};
const petal=context.petalMoneyMarkup({monetary_headline:petalHeadline});
assert.match(petal,/class="past"/,'the historical contour has its own chip');
assert.match(petal,/class="future"/,'the prospective contour has its own chip');
assert.match(petal,/−1 960/,'the historical preview is compact and signed');
assert.match(petal,/\+3 750/,'the prospective preview is compact and signed');
assert.match(petal,/title="Історія цього поля: −1959,95 грн\/га/,'the full amount and unit stay available in the tooltip');
assert.ok(!/4 ?[0-9]{3} ?грн/.test(petal.replace(/title="[^"]*"/g,'')),'the two contours are never added together');

const blockedPetal=context.petalMoneyMarkup({monetary_headline:{by_money_type:{
  STRICT_HISTORICAL_ATTRIBUTION:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:null,why:'еталон сезону не придатний до грошової оцінки'},
}}});
assert.match(blockedPetal,/class="past none"/,'a missing amount gets the neutral chip');
assert.match(blockedPetal,/>—</,'a missing amount shows a dash, never a zero');
assert.match(blockedPetal,/еталон сезону не придатний/,'the named reason stays reachable from the petal');
assert.ok(!/0,00/.test(blockedPetal),'1C: a missing petal amount is never rendered as 0,00');

const zeroPetal=context.petalMoneyMarkup({monetary_headline:{by_money_type:{
  STRICT_HISTORICAL_ATTRIBUTION:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:'0.00'},
}}});
assert.match(zeroPetal,/>0</,'a genuine computed zero survives as a number');
assert.strictEqual(context.petalMoneyMarkup({direction_key:'hybrid'}),'','no money payload, no petal preview');

/* 1C · прев'ю справді вставлене в кнопку пелюстки, а +N лишився лічильником */
assert.ok(source.includes('${petalMoneyMarkup(item)}</small></span><em title="Кількість записів доказу в цьому напрямі. Це НЕ гривні.">+${facts}</em>'),'the dual preview sits inside the petal button and +N remains an evidence counter');
/* Чіпи стоять у ТОМУ Ж рядку, що й оцінка, щоб висота кнопки пелюстки
   не зросла проти затвердженої композиції. */
assert.ok(source.includes('class="е03-petal-line"'),'the preview shares the assessment line so the petal button does not grow taller');
assert.ok(/petalMoneyMarkup[\s\S]{0,400}<span class="е03-petal-money">/.test(source),'the preview is an inline span, not a new block row');
assert.ok(source.includes('е03-petal-legend'),'a legend explains the two chips and the evidence counter');
assert.ok(source.includes('petalMoneyAria(item)'),'the petal aria-label carries both amounts for screen readers');

/* ── 16 · U6 · ПОРОЖНЄ, ПРОБІЛЬНЕ Й БУЛЕВЕ НЕ СТАЮТЬ НУЛЕМ ─────────── */
for(const bad of [null,undefined,'','   ','\t',false,true,'NaN','Infinity','-Infinity',{},[]]){
  assert.strictEqual(context.moneyText(bad,{signed:true}),null,`U6: ${JSON.stringify(bad)} must not become a number`);
  assert.strictEqual(context.moneyShort(bad),null,`U6: ${JSON.stringify(bad)} must not become a compact number`);
}
for(const good of [0,'0','0.00','-1959.95',1959.95]){
  assert.notStrictEqual(context.moneyText(good,{signed:true}),null,`U6: ${JSON.stringify(good)} is a real amount and must survive`);
}
assert.strictEqual(context.moneyText(0,{signed:true}),'0,00 грн/га','a genuine zero renders as zero');
const blankMoney=context.directionMoneyMarkup({monetary_headline:{primary:{},by_money_type:{
  STRICT_HISTORICAL_ATTRIBUTION:{money_type:'STRICT_HISTORICAL_ATTRIBUTION',uah_per_ha:'   ',why:'сума не передана'},
}}});
assert.match(blankMoney,/Не розраховано/,'a whitespace amount is not calculated');
assert.ok(!/0,00/.test(blankMoney),'U6: a whitespace amount never renders as 0,00');

/* ── 17 · U4 · ЗАБЛОКОВАНА МЕЖА НЕСЕ НАЗВАНУ ПРИЧИНУ ───────────────── */
const withReason=context.directionMoneyMarkup({monetary_headline:{primary:{},by_money_type:{
  PROSPECTIVE_ACTION_GROSS:{money_type:'PROSPECTIVE_ACTION_GROSS',uah_per_ha:'1200.00',
    sensitivity_range_uah_per_ha:{low:'0.00',central:'1200.00',high:null},
    sensitivity_range_uah_blocked_bounds:{high:'верхня межа моделі відʼємна, тому валова вартість не вказується'}},
}}});
assert.match(withReason,/верхня межа моделі відʼємна/,'U4: the backend reason for a blocked bound is shown');
assert.match(withReason,/class="blocked"/,'U4: a blocked bound is visually distinct');
assert.ok(!/sensitivity_range_uah_blocked_bounds/.test(withReason),'the API field name must not reach the client');

/* ── 18 · 2B · МОДЕЛЬНА ОЦІНКА ВИДНА Й ЧЕСНО ПІДПИСАНА ─────────────── */
const transferred=context.directionMoneyMarkup({monetary_headline:{primary:{},by_money_type:{
  HISTORICAL_DIAGNOSTIC_TRANSFERRED:{money_type:'HISTORICAL_DIAGNOSTIC_TRANSFERRED',uah_per_ha:'-800.00'},
}}});
assert.match(transferred,/−800,00 грн\/га/,'2B: a defensible transferred diagnostic stays visible');
assert.match(transferred,/не доведена бронь/,'2B: it is labelled as a transferred diagnostic, never as a booked cause');
assert.ok(!/Строго приписано/.test(transferred),'2B: a transferred diagnostic is not shown as strict attribution');


/* ── FF-B · TWO EVIDENCE TIERS × HISTORICAL / OPPORTUNITY ──────────── */
const twoTiers={direction_key:'water',two_tier_money:{
  historical:{
    supported_local:{state:'NOT_ESTABLISHED',why:'локальних причинних доказів недостатньо'},
    transferred_or_exploratory:{state:'VALUED',gross_uah_per_ha:'-2100.00',
      physical_t_ha:'0.35',evidence_strength:'LOW',origin_type:'TRANSFERRED_BENCHMARK',
      effect_evidence_class:'TRANSFERRED_EXTERNAL',source:'науковий контраст'}
  },
  opportunity:{
    supported_local:{state:'NOT_ESTABLISHED',why:'дію локально не перевіряли'},
    transferred_or_exploratory:{state:'VALUED',gross_uah_per_ha:'2900.00',
      physical_t_ha:'0.43',evidence_strength:'LOW',candidate_count:2,
      source:'дослідження умовного відгуку',
      sensitivity_t_ha:{low:'0',central:'0.43',high:'0.61'},
      sensitivity_uah_per_ha:{low:'0.00',central:'2900.00',high:'4100.00'}}
  }
}};
const evidence=context.twoTierMoneyMarkup(twoTiers);
assert.strictEqual((evidence.match(/class="е03-tier-cell/g)||[]).length,4,
  'FF-B: each of the two epistemic levels is visible for both signs');
assert.match(evidence,/−2 ?100,00 грн\/га|−2100,00 грн\/га/,
  'FF-B: modelled historical impact is shown with its sign');
assert.match(evidence,/\+2 ?900,00 грн\/га|\+2900,00 грн\/га/,
  'FF-B: gross indicative opportunity is separate');
assert.match(evidence,/локальних причинних доказів недостатньо/,
  'FF-B: unavailable locally supported evidence retains the reason');
assert.match(evidence,/Низька/,'FF-B: source-modelled evidence is not promoted to HIGH');
assert.match(evidence,/Чутливість моделі/,'FF-B: the approved backend sensitivity has a visible label');
assert.match(evidence,/4 ?100,00 грн\/га|4100,00 грн\/га/,'FF-B: the source high bound reaches the client unchanged');
assert.match(evidence,/Не підсумовуються/,'FF-B: alternatives never add');
assert.ok(!evidence.includes('net profit')&&!evidence.includes('ROI'),
  'FF-B: no technology budget is invented');
assert.strictEqual(context.twoTierMoneyMarkup({direction_key:'water'}),'',
  'FF-B: a missing backend matrix creates no fake rendered estimates');

const gaps=context.yieldGapComparisonMarkup({
  canonical_y4:{shortfall_t_ha:'2.0',gross_shortfall_uah_per_ha:'15000.00'},
  factor_challenger:{physical_t_ha:'1.6',gross_uah_per_ha:'12000.00',
    comparison_is_a_complete_independent_second_yield_gap:false,
    sensitivity_t_ha:{low:'0.8',central:'1.6',high:'2.4'}},
  reconciliation:{y4_minus_factor_orientation_t_ha:'0.4'}
});
assert.match(gaps,/2,000 т\/га/,'FF-B: original Y4 amount is visible');
assert.match(gaps,/−15 ?000,00 грн\/га|−15000,00 грн\/га/,'FF-B: Y4 shortfall is visibly a loss, not future gain');
assert.match(gaps,/1,600 т\/га/,'FF-B: separate factor estimate is visible');
assert.match(gaps,/0,400 т\/га/,'FF-B: a signed discrepancy is not hidden');
assert.match(gaps,/НЕ завершений другий Yield Gap/,
  'FF-B: the partial challenger is never misrepresented as the final gap');
assert.match(gaps,/закон мінімуму Лібіха/,
  'FF-B: lower model sensitivity is Liebig, not guaranteed zero');
assert.match(gaps,/мультиплікативне поєднання/,
  'FF-B: upper sensitivity is multiplicative, NOT unoverlapped addition');
assert.match(gaps,/0,800 т\/га/,
  'FF-B: lower candidate amount preserved');
assert.match(gaps,/2,400 т\/га/,
  'FF-B: upper candidate amount preserved');
assert.ok(!gaps.includes('Чутливість: нульовий ефект'),
  'FF-B: obsolete zero-loss label not shown for positive Liebig bound');
assert.ok(!gaps.includes('сценарій без перетинів '),
  'FF-B: obsolete no-overlap label not substituted for multiplicative bound');

assert.ok(!gaps.includes('статистична ймовірність 95%'),'FF-B: no invented probability from heuristic bounds');
assert.ok(source.includes(String.fromCharCode(36)+'{yieldGapComparisonMarkup(season.yield_gap_two_views)}'+String.fromCharCode(36)+'{apiDirectionDetail(selected)}'),
  'FF-B: two-gap section is in selected detail without modifying the petal graph');

/* ── FF-B · MUST NOT CALL DIFFERENT COUNTERFACTUALS ONE RAINFED GAP ── */
const unlimited=context.yieldGapComparisonMarkup({
  canonical_y4:{shortfall_t_ha:'1.71',gross_shortfall_uah_per_ha:'11970.00'},
  factor_challenger:{physical_t_ha:'4.931',gross_uah_per_ha:'34517.96',
    comparison_is_a_complete_independent_second_yield_gap:false,
    counterfactuals_by_group:{
      'cause.water_stress':'WATER_UNLIMITED_POTENTIAL_YIELD',
      soil_chemistry:'AUTHORITY_SUFFICIENT_INDICATOR_LEVEL'
    },
    addressable_only:{physical_t_ha:'1.244'}},
  reconciliation:{y4_minus_factor_orientation_t_ha:'-3.221'}
});
assert.match(unlimited,/Різні контрфакти/,
  'FF-B: the client must explicitly differentiate a rainfed reference and a water-unlimited potential');
assert.match(unlimited,/БЕЗ водного стресу/,
  'FF-B: the modelled ceiling explicitly declares its unlimited-water assumption');
assert.match(unlimited,/за фактичної погоди/,
  'FF-B: canonical Y4 retains the actual season weather');
assert.match(unlimited,/Орієнтовний керований компонент/,
  'FF-B: management-related component is visible but not asserted as a guaranteed response');
assert.match(unlimited,/Числова відстань між РІЗНИМИ еталонами/,
  'FF-B: numerical delta is descriptive across distinct estimands, not a reconciled missing yield');
assert.match(unlimited,/НЕ похибка Y4/,
  'FF-B: reference difference is not automatically an error or an unearned management opportunity');
assert.ok(!unlimited.includes('Розбіжність Y4 − факторна оцінка:'),
  'FF-B: do not display different estimands as a direct Y4 validation discrepancy');

const noGap=context.yieldGapComparisonMarkup({
  canonical_y4:{},factor_challenger:{why:'NO_FACTOR_EFFECT_MODEL'},
  reconciliation:{state:'NOT_COMPARABLE'}
});
assert.match(noGap,/Не розраховано/,'FF-B: absent gap is not fabricated');
assert.ok(!noGap.includes('0,000 т/га'),'FF-B: missing gap is not zero');
for(const selector of ['.е03-two-tiers','.е03-tier-grid','.е03-tier-cell','.е03-two-gaps','.е03-gaps-grid','.е03-tier-range']){
  assert.ok(css.includes(selector),'FF-B stylesheet must include '+selector);
}

console.log('PASS: U1-U6 and DEC-035 1C/2B render for the agronomist without client arithmetic');
console.log('PASS: FF-B 2×2 and partial Y4/factor comparison rendering, 0/unknown and immutable nine-petal layout');
