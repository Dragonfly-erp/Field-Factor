'use strict';

/* Focused source guard: Screen 03 has no DOM-test seam in this repository.
   It protects the approved structure and economics boundary; browser review
   remains a separate mandatory check. */
const assert = require('node:assert/strict');
const fs = require('node:fs');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const css = fs.readFileSync('app/web/звіт-03.css', 'utf8');
const reportScreen = fs.readFileSync('app/web/звіт.js', 'utf8');
const contract = fs.readFileSync(
  'docs/product/FIELDFACTOR_DECISION_CASE_CONTRACT_AMENDMENT_1_2_PREPLANNING_ECONOMICS.md',
  'utf8',
);
const validation = fs.readFileSync(
  'docs/product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md',
  'utf8',
);
const producer = fs.readFileSync('app/core/звіт_дані.py', 'utf8');

function contains(text, message) {
  assert.ok(screen.includes(text), message || `missing: ${text}`);
}

contains('Історичний / модельний розрив');
contains('Це не бюджет дії і не обіцянка повернення.');
contains('Валовий ефект за reference price');
contains('Поріг беззбиткової додаткової вартості');
contains('conditional_delta_y_per_ha');
contains('price_uah_t');
contains('raw.crop');
contains('raw.as_of_date');
contains('raw.source');
contains('raw.VAT_status');
contains('raw.price_basis');
contains('spatial_support_valid===true');
contains('FIELD_COMPOSITE');
contains('ZONE_SAMPLED');
contains('GRID_OR_POINT_SAMPLED');
contains('Той самий сценарний валовий ефект як межа додаткової вартості');
contains('state:\'identified\'');
contains("delta===null?'identified':'response_estimated'");
assert.ok(!screen.includes('reference_price_source'), 'obsolete price provenance key must not calculate gross effect');
assert.ok(!screen.includes('reference_price_date'), 'obsolete price date key must not calculate gross effect');

assert.ok(!screen.includes('профіт'), 'Screen 03 must not reuse legacy profit payload as an action value');
assert.ok(!screen.includes('Чистий ефект обраного заходу'), 'Screen 03 must not label a direction as net effect');
assert.ok(!screen.includes('Вартість заходу'), 'Screen 03 must not imply an actual farm execution cost');
assert.ok(!screen.includes('Очікуваний чистий прибуток'), 'Screen 03 must not render net profit');
assert.ok(!screen.includes('raw.eligible_area) && raw.spatial_support_valid===true\n      ?'),
  'a boolean spatial-support flag alone must not authorize a field gross effect');
assert.ok(!reportScreen.includes('(дс.частка_досяжного || 0.8)'),
  'legacy yield-gap UI must not inject a 0.8 fallback in place of the authoritative parameter');

assert.ok(!/ZH_\d+_\d+/.test(screen), 'Screen 03 must not ship a hard-coded farm field code');

/* PR #51 replaced the `false` literal with a preference that survives the
   session. The guard follows the real initialisation: a false default, the
   stored preference read through sessionStorage, and the state seeded from it. */
contains('let fieldListInitiallyCollapsed = false;');
contains("sessionStorage.getItem(fieldListStorageKey) === '1'");
contains('fieldListCollapsed: fieldListInitiallyCollapsed');
contains('data-f03-list-toggle');
contains('data-f03-step="-1"');
contains('data-f03-step="1"');
contains('е03-body ${state.fieldListCollapsed?\'is-field-list-collapsed\':\'\'}');
contains('е03-matrix-panel ${state.fieldListCollapsed?\'is-collapsed\':\'\'}');

const topTabs = [...screen.matchAll(/data-f03-tab="([^"]+)"[^>]*>[\s\S]*?&nbsp;([^<]+)/g)]
  .map((match) => ({ key: match[1], label: match[2].trim() }));
assert.deepEqual(
  topTabs,
  [
    { key: 'nature', label: 'Природа й стан' },
    { key: 'practice', label: 'Результат і практика' },
    { key: 'factors', label: 'Фактори в деталях' },
    { key: 'money', label: 'Гроші й рішення' },
  ],
  'Screen 03 must keep exactly four approved peer tabs in order',
);
assert.ok(screen.includes("state.tab==='nature'?combined") &&
  screen.includes("state.tab==='practice'?`${signedYieldMarkup()}${combined") &&
  screen.includes("state.tab==='factors'?`${signedYieldMarkup()}") &&
  screen.includes(': groupedMoney(f,p)'),
  'each approved tab must retain a distinct working body');
assert.match(css, /\.е03-body\{grid-template-columns:minmax\(270px,24%\) minmax\(0,1fr\);/,
  'expanded Screen 03 must keep the field navigator as the left peer region');
assert.ok(css.includes('.е03-body.is-field-list-collapsed{grid-template-columns:minmax(0,1fr)}') &&
  css.includes('.е03-body.is-field-list-collapsed .е03-matrix-panel{display:none}'),
  'collapse must release navigator width to the dossier instead of removing working tabs');
/* The handler is read with balanced braces. A `[^}]+` match stops at the first
   `}` — since PR #51 that is the try-block brace, which silently shrank the
   preservation check below to the first two lines of the handler. */
function handlerBody(marker) {
  const at = screen.indexOf(marker);
  assert.ok(at >= 0, `missing handler: ${marker}`);
  const start = screen.indexOf('{', at);
  assert.ok(start >= 0, `handler has no body: ${marker}`);
  let depth = 0;
  for (let i = start; i < screen.length; i += 1) {
    if (screen[i] === '{') depth += 1;
    else if (screen[i] === '}') {
      depth -= 1;
      if (depth === 0) return screen.slice(start + 1, i);
    }
  }
  assert.fail(`unbalanced handler: ${marker}`);
  return '';
}
const collapseHandler = handlerBody('else if(b.dataset.f03ListToggle)');
assert.ok(/state\.fieldListCollapsed\s*=\s*!state\.fieldListCollapsed;/.test(collapseHandler),
  'collapse must flip the field-list state');
assert.ok(/sessionStorage\.setItem\(fieldListStorageKey,\s*state\.fieldListCollapsed \? '1' : '0'\)/.test(collapseHandler),
  'collapse must persist the Owner preference for the session');
assert.ok(/\brepaint\(\);/.test(collapseHandler),
  'collapse must repaint the workspace so the dossier takes the released width');
assert.ok(!/state\.(field|type|query|tab|factorTab|factorSeason)\s*=/.test(collapseHandler),
  'collapse must preserve selected field, filter/search, top tab and active substate');

assert.ok(contract.includes('net_improvement = NOT CALCULATED'));
assert.ok(contract.includes('probability_of_profitability = NOT CALCULATED'));
assert.ok(contract.includes('MUST NOT.** Шар не імпутує техніку'));
assert.ok(contract.includes('лише до\n> `PREPLANNING_GROSS`'), 'Amendment 1.2 must be PREPLANNING_GROSS-only');
assert.ok(contract.includes('не послаблює `FINAL_NET_ECONOMICS`'), 'Amendment 1.2 must leave FINAL_NET intact');
assert.ok(contract.includes('ціну кукурудзи для іншої'), 'same-crop reference-price rule must be explicit');
assert.ok(validation.includes('PAA · Parallel Action Assessment'));
assert.ok(validation.includes('### Y0') && validation.includes('### Y5'), 'yield stages must use Y0…Y5');
assert.ok(!validation.includes('### V0') && !validation.includes('### V5A'), 'PAA must not be a V-stage');

for (const key of ['врожайність_є', 'ґрунт', 'операційна_історія_є',
  'операційні_блоки_всі_сезони', 'сезонів', 'сезонів_із_блоками']) {
  assert.ok(producer.includes(`"${key}"`), `backend must emit ${key}`);
}
for (const key of ['поля_продукту', 'поля_з_історією_врожайності',
  'ядро_індексу_й_типу', 'поглиблений_профіль']) {
  assert.ok(producer.includes(`"${key}"`), `backend must emit population identity ${key}`);
  assert.ok(screen.includes(`gate.${key}`), `frontend must consume population identity ${key}`);
}

/* The compact D2 context must preserve the accepted D2 semantics: a missing
   cell is not zero, its human explanation is visible, and money/physical
   estimates are formatted by their dedicated helpers without duplicate units. */
contains('apiText(item.reason_text)||apiText(item.baseline_in_words)');
contains("[money,physical].filter(Boolean).join(' · ')");
contains("missingReasons.length?'Чому частина оцінок недоступна':'Підстава для оцінок'");
assert.ok(!screen.includes("${apiNumber(item.value_t_ha)} т/га"),
  'compact D2 must not append a second t/ha unit');
const detailStart=screen.indexOf('  function apiDirectionDetail(direction) {');
const detailEnd=screen.indexOf('  function ',detailStart+12);
const detail=screen.slice(detailStart,detailEnd);
assert.ok(detail.includes("if(direction?.direction_key==='sowing')return d2SowingMarkup(selectedD2());"),
  'D2 must return its selected-event view before reaching the generic direction narrative');

console.log('PASS screen03 pre-planning economics and field-list guards');
