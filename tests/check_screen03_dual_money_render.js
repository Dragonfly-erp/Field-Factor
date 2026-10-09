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
  actionDisplayName:item=>item.action_id||item.solver_owner_label||'Інструмент не названий',
};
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
    {action_id:'action.adjust_protection_program',role:'PRIMARY_DECISION',role_label:'Тут ухвалюється рішення',mechanism:'Склад, доза й строки програми визначаються за фактичним тиском.',solver_owner_label:'Солвер захисту',is_connected_to_runtime:true},
    {action_id:'action.scout_crop',role:'PRIMARY_DECISION',role_label:'Тут ухвалюється рішення',mechanism:'Без обстеження посіву тиск невідомий.',solver_owner_label:'Солвер захисту',is_connected_to_runtime:false},
    {action_id:'action.adjust_rotation',role:'CONSTRAINT',role_label:'Обмеження для рішення',mechanism:'Послідовність культур задає, який тиск доведеться стримувати.',solver_owner_label:'Солвер ротації',is_connected_to_runtime:true},
  ],
};
const instruments=context.instrumentsMarkup(withInstruments);
assert.match(instruments,/Доступні інструменти цього напряму/,'the instruments section is named');
assert.match(instruments,/Тут ухвалюється рішення/,'the role is shown in client language');
assert.match(instruments,/Обмеження для рішення/,'a constraint role is shown as such');
assert.match(instruments,/Рішення ухвалює: Солвер ротації/,'the responsible owner is named for a borrowed instrument');
assert.match(instruments,/ще не підключений до виконання/,'a register-only instrument is never offered as ready');
assert.match(instruments,/не друга дія/,'the screen says a shared instrument is not a second action');
assert.ok(instruments.indexOf('Тут ухвалюється рішення')<instruments.indexOf('Обмеження для рішення'),'decisions come before constraints');

/* ── 8 · НАПРЯМ БЕЗ ВЛАСНИХ РІШЕНЬ КАЖЕ ЧОМУ ───────────────────────── */
const waterInstruments={direction_key:'water',why_direction_owns_no_decision:'Водний режим не є керованою дією: дощ не можна внести.',available_instruments:[
  {action_id:'action.place_crop',role:'DIAGNOSTIC_LINK',role_label:'Діагностичний звʼязок',mechanism:'Вразливість культури до водного режиму цього поля.',solver_owner_label:'Солвер ротації',is_connected_to_runtime:true},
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
assert.ok(/\$\{directionMoneyMarkup\(direction\)\}\$\{observationFactsMarkup\(direction\)\}/.test(source),'money is inserted inside the existing direction detail, above the facts');
assert.ok(/\$\{actionMarkup\(direction\)\}\$\{instrumentsMarkup\(direction\)\}/.test(source),'instruments follow the existing actions block');
assert.ok(/\$\{agronomyMarkup\(direction\)\}<details class="е03-provenance"/.test(source),'the explanation sits beside the existing provenance details');

const css=fs.readFileSync('app/web/звіт-03.css','utf8');
for(const selector of ['.е03-direction-money','.е03-money-pair','.е03-money-range','.е03-instruments','.е03-instrument-group','.е03-agronomy']){
  assert.ok(css.includes(selector),`missing style for ${selector}`);
}
assert.ok(!/\.е03-petal|rings/.test(css.slice(css.indexOf('.е03-direction-money'))),'the new styles do not touch the petal diagram');

console.log('PASS: dual money, instruments and agronomy render for the agronomist without client arithmetic');
