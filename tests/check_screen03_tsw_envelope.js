'use strict';
// Component test of the actual Screen 03 renderer; not a full browser walk.
const assert = require('assert');
const fs = require('fs');
const vm = require('vm');
const source = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const begin = source.indexOf('  const screen03Labels = {');
const end = source.indexOf('  function screen03DecisionGraph() {', begin);
assert(begin >= 0 && end > begin);
const ctx = {
  state: {decisionChild: 'Норма висіву'},
  esc: v => String(v ?? '').replace(/[&<>"']/g, c =>
    ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),
  num: (v, digits=0) => Number(v).toLocaleString('uk-UA',
    {minimumFractionDigits: digits, maximumFractionDigits: digits}),
};
vm.createContext(ctx);
const gStart=source.indexOf('  const decisionGroups = [');
const gEnd=source.indexOf('\n  ];',gStart);
vm.runInContext(source.slice(gStart,gEnd+5),ctx);
vm.runInContext(source.slice(begin, end), ctx);
vm.runInContext('globalThis.render=d1TswScenarioMarkup;', ctx);
const pair = {
  alternative:'THE_LOW_EDGE_OF_THE_CONDITION_REFERENCE',
  alternative_rate:100,
  alternative_applicability:'TESTED_SUPPORT_EDGE_NOT_A_RECOMMENDATION',
  covers_the_whole_supported_interval:true,
  tsw_only_span_t_ha:[-2, 3.33333],
  conditional_span_t_ha:[-3, 5],
};
const scenario = {
  state:'MODELLED_TSW_SCENARIO_ESTIMATED',
  derived_count_unit:'SOWN_SEEDS_PER_HA',
  effects_by_alternative:[pair, {...pair,
    alternative:'THE_HIGH_EDGE_OF_THE_CONDITION_REFERENCE',
    alternative_rate:200, tsw_only_span_t_ha:[-4,0],
    conditional_span_t_ha:[-6,0]}],
  effects_by_derived_rate:[{
    derived_endpoint:'INTERIOR_CURVE_ANCHOR', derived_rate:150,
    alternative:pair.alternative, alternative_rate:100,
    signed_delta_y_t_ha:-2,
  }],
};
const html = ctx.render({modelled_tsw_scenario:scenario});
assert.equal((html.match(/class="е03-tsw-alternative"/g)||[]).length, 2);
assert(html.includes('Лише припущення М1000'));
assert(html.includes('М1000 та оголошена чутливість'));
assert(html.includes('внутрішня вершина кривої'));
assert(html.includes('Ці результати не складаються'));
assert(html.includes('не рекомендація'));
assert(!html.includes('САМЕ ПРИПУЩЕННЯ'));
assert(html.includes('class="neutral">0'));
assert(!html.includes('class="positive">0'));
const absent = ctx.render({modelled_tsw_scenario:{
  ...scenario, effects_by_derived_rate:[],
  effects_by_alternative:[{...pair, tsw_only_span_t_ha:null,
    conditional_span_t_ha:null}],
}});
assert(absent.includes('числа немає'));
assert(!absent.includes('<strong'));
const invalid = ctx.render({modelled_tsw_scenario:{
  ...scenario, effects_by_derived_rate:[],
  effects_by_alternative:[{...pair, tsw_only_span_t_ha:null,
    conditional_span_t_ha:null, covers_the_whole_supported_interval:false}],
}});
assert(invalid.includes('Повний інтервал для цієї альтернативи не оцінено'));
console.log('PASS: separate alternatives, sensitivity, interior point, neutral zero, unknown and unsupported interval');
