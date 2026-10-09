/* Behavioral guard for the quantitative API renderer.
   It executes the frontend markup helpers against the masked validation
   payload; no real field identity, geometry or private farm row is used. */
'use strict';
const assert=require('assert');
const fs=require('fs');
const vm=require('vm');

const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const begin=source.indexOf('  function quantityValue');
const end=source.indexOf('  function valuationMarkup');
assert(begin>=0&&end>begin,'quantitative renderer helpers must be present');
const context={
  Set, Number, String, Object, Array,
  esc:value=>String(value??'').replace(/[&<>"']/g,char=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char])),
  apiText:value=>{
    if(value===null||value===undefined||value==='')return '';
    if(Array.isArray(value))return value.map(context.apiText).filter(Boolean).join(' · ');
    if(typeof value==='object')return value.why||value.what||value.state||Object.entries(value).filter(([,v])=>['string','number','boolean'].includes(typeof v)).map(([k,v])=>`${k}: ${v}`).join(' · ');
    return String(value);
  },
  apiLabel:key=>String(key||'').replace(/_/g,' '),
  isApiNumber:value=>value!==null&&value!==undefined&&Number.isFinite(Number(value)),
  /* `clientUnit` оголошено ВИЩЕ за зріз, який виконує цей харнес, а
     PR #60 став кликати його зсередини зрізу. Передаємо ту саму
     функцію, що й у клієнті, а не власну підміну. */
  clientUnit:value=>String(value||'')
    .replaceAll('t/ha','т/га').replaceAll('c/ha','ц/га').replaceAll('kg/ha','кг/га'),
  num:(value,digits=2)=>Number(value).toFixed(digits).replace('.',','),
  actionDisplayName:scenario=>scenario.action_id||'Інструмент не названий',
};
vm.createContext(context);
vm.runInContext(source.slice(begin,end),context);

const sample=require('../docs/validation/screen03/SCREEN03_API_EXAMPLE.json');
const directions=sample.seasons[0].directions;
const byKey=key=>directions.find(direction=>direction.direction_key===key);

const nutrition=context.quantitiesMarkup(byKey('nutrition'));
assert.match(nutrition,/Показники живлення/,'nested nutrition indicators render as a named group');
assert.strictEqual((nutrition.match(/P measured/g)||[]).length,0,'raw nested value aliases do not duplicate the indicator card');
assert.match(nutrition,/Сірка/,'sulfur measurement remains visible');
assert.match(nutrition,/не розраховано/,'a blocked sulfur diagnostic value remains unavailable, not zero');
assert.match(nutrition,/Метод несумісний/,'method-incompatible sulfur is visibly a hypothesis');

const scenario=context.scenarioMarkup(byKey('nutrition'));
assert.match(scenario,/Умовна дослідницька гіпотеза — ще не застосовна/,'blocked scenario is not presented as an actionable gain');
assert.doesNotMatch(scenario,/Валова умовна можливість/,'unvalued scenario does not fabricate UAH');

const liming=context.quantitiesMarkup(byKey('liming'));
assert.match(liming,/Теоретична потреба у вапнуванні/,'nested liming requirement is rendered');
assert.match(liming,/0,00/,'computed CaCO3 zero is shown as a legitimate value');

const protection=context.quantitiesMarkup(byKey('protection'));
assert.match(protection,/Операції захисту за класами/,'protection event classes are readable facts');

const precision=context.quantitiesMarkup(byKey('precision'));
assert.match(precision,/Зональна різниця за показниками/,'precision zone spread is rendered as a structured summary');

console.log('PASS Screen 03 quantitative renderer handles nested quantities, blocked scenarios and legitimate zeros');
