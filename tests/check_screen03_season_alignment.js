'use strict';
const assert=require('assert'),fs=require('fs'),vm=require('vm');
const source=fs.readFileSync('app/web/звіт-03.js','utf8');
const c={window:{addEventListener(){}},location:{search:''},sessionStorage:{getItem(){return null;}},URLSearchParams,
  Ф04:{профілі:{demo:{сезони:[{рік:2024,культура:'Соя'},{рік:2022,культура:'Пшениця'}]}}}};
vm.createContext(c);
vm.runInContext(source.replace('return {render,afterRender,refreshProfile};',
  'return {state,analysisSeasons,synchronizeFromFactorSeason,selectedApiSeason,seasonPickerMarkup,seasonAlignmentMarkup};'),c);
const ui=c.window.Фактор03,s=ui.state;
s.field='demo';s.screen03={fieldId:'demo',status:'ready',payload:{seasons:[
  {season:2026,crop:'Пшениця'}, {season:2024,crop:'Кукурудза'}, {season:2024,crop:'Соя'}]}};
const history=JSON.stringify(c.Ф04.профілі.demo.сезони);
assert.strictEqual(ui.selectedApiSeason().season,2026);
assert.strictEqual(s.factorSeason,2026);assert.strictEqual(s.factorCrop,'Пшениця');
assert.strictEqual(s.seasonAlignment,'api_only');
assert(ui.seasonAlignmentMarkup().includes('Окремий сезон аналізу'));
assert.strictEqual(ui.analysisSeasons().length,4);
assert.strictEqual(JSON.stringify(c.Ф04.профілі.demo.сезони),history,'navigation must not rewrite completed history');
ui.synchronizeFromFactorSeason(2024,'Соя');
assert.strictEqual(ui.selectedApiSeason().crop,'Соя');assert.strictEqual(s.seasonAlignment,'aligned');
ui.synchronizeFromFactorSeason(2024,'Кукурудза');
assert.strictEqual(ui.selectedApiSeason().crop,'Кукурудза');assert.strictEqual(s.factorCrop,'Кукурудза');
ui.synchronizeFromFactorSeason(2022,'Пшениця');
assert.strictEqual(ui.selectedApiSeason(),null,'missing API year must not fall back to another result');
assert.strictEqual(s.factorSeason,2022);assert.strictEqual(s.seasonAlignment,'factor_only');
assert(ui.seasonAlignmentMarkup().includes('Оцінка сезону недоступна'));
s.screen03Season=2026;s.screen03Crop='Соя';
assert.strictEqual(ui.selectedApiSeason(),null,'matching year with a different crop is not a match');
const picker=ui.seasonPickerMarkup({seasons:[{season:2026,crop:'<script>x</script>'}]},null);
assert(!picker.includes('<script>'));assert(picker.includes('data-f03-api-crop="&lt;script&gt;'));
assert(source.includes('synchronizeFromFactorSeason(e.target.dataset.f03Season,e.target.dataset.f03Crop)') ||
  /synchronizeFromFactorSeason\([^;]*f03Crop/.test(source),'factor button must pass crop identity');
console.log('PASS: year + crop selection, additional API seasons, unchanged history, missing result and safe labels');
