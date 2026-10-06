'use strict';

/* Focused source guard: Screen 03 must keep the pre-planning boundary even
   before a browser or backend test seam exists in this repository. */
const assert = require('node:assert/strict');
const fs = require('node:fs');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const contract = fs.readFileSync(
  'docs/product/FIELDFACTOR_DECISION_CASE_CONTRACT_AMENDMENT_1_2_PREPLANNING_ECONOMICS.md',
  'utf8',
);
const validation = fs.readFileSync(
  'docs/product/FIELDFACTOR_YIELD_REFERENCE_VALIDATION_PROGRAM_V1.md',
  'utf8',
);

function contains(text, message) {
  assert.ok(screen.includes(text), message || `missing: ${text}`);
}

contains('Історичний / модельний розрив');
contains('Це не бюджет дії і не обіцянка повернення.');
contains('Валовий ефект за reference price');
contains('Поріг беззбиткової додаткової вартості');
contains('conditional_delta_y_per_ha');
contains('reference_price_source');
contains('reference_price_date');
contains('spatial_support_valid===true');
contains('state:\'identified\'');
contains("delta===null?'identified':'response_estimated'");

assert.ok(!screen.includes('профіт'), 'Screen 03 must not reuse legacy profit payload as an action value');
assert.ok(!screen.includes('Чистий ефект обраного заходу'), 'Screen 03 must not label a direction as net effect');
assert.ok(!screen.includes('Вартість заходу'), 'Screen 03 must not imply an actual farm execution cost');
assert.ok(!screen.includes('Очікуваний чистий прибуток'), 'Screen 03 must not render net profit');

assert.ok(!/ZH_\d+_\d+/.test(screen), 'Screen 03 must not ship a hard-coded farm field code');

contains('fieldListCollapsed: false');
contains('data-f03-list-toggle');
contains('state.fieldListCollapsed=!state.fieldListCollapsed;repaint();');
contains('data-f03-step="-1"');
contains('data-f03-step="1"');

assert.ok(contract.includes('net_improvement = NOT CALCULATED'));
assert.ok(contract.includes('probability_of_profitability = NOT CALCULATED'));
assert.ok(contract.includes('MUST NOT.** Шар не імпутує техніку'));
assert.ok(validation.includes('PAA · Parallel Action Assessment'));
assert.ok(!validation.includes('### V5A'), 'PAA must not be named V5A');

console.log('PASS screen03 pre-planning economics and field-list guards');
