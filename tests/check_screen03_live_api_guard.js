'use strict';

/* The report has no isolated DOM harness. This focused guard protects the
   frontend/API boundary: calculations stay in the reviewed Screen 03 API. */
const assert = require('node:assert/strict');
const fs = require('node:fs');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');

for (const required of [
  "revision?'екран-03-історія':'екран-03-поле'",
  "if(revision)query.set('ревізія',revision)",
  'screen03Cache',
  'state.screen03.requestId!==requestId || state.field!==fieldId',
  'signed_deviation_t_ha',
  'shortfall_t_ha',
  'outperformance_t_ha',
  'reference_status',
  'reference_confidence',
  'effect_estimates',
  'strict_historical_attributions',
  'booked_physical_loss_t_ha',
  'possible_actions',
  /* PR #60 переписав це речення клієнтською мовою: слеші замінено на
     «, ... або». Охороняється той самий зміст — відсутність моделі,
     ціни або застосовності НЕ стає нулем. */
  'Не розраховано — відсутня підтримана модель відгуку дії, ціна або застосовність.',
  'FIELD_NOT_IN_COHORT',
  'quantitiesMarkup',
  'conditional_scenarios',
  'historical_valuation',
  'quantitative_coverage',
  'price_authority',
  'priceCabinetHoldMarkup',
  'observationFactsMarkup',
  'actionDisplayNames',
  'synchronizeFromApiSeason',
  'synchronizeFromFactorSeason',
  'signedApiNumber',
  "state.screen03.fieldId===fieldId && state.screen03.status==='loading'",
  'rings=[45,90,135,180]',
  'data-f03-action',
]) {
  assert.ok(screen.includes(required), `missing Screen 03 API integration guard: ${required}`);
}

assert.ok(!/ZH_\d+_\d+/.test(screen), 'frontend must not hard-code a farm field identity');
assert.ok(!screen.includes('price_uah_t *'), 'frontend must not invent action economics from field history');
assert.ok(!screen.includes('const responseSupported=false'), 'frontend must use each API scenario and price gate, not a global false gate');
/* PR #60 підняв це речення на початок підпису, тому перша літера стала
   великою. Охороняється сам ЗМІСТ, а не регістр: сторожа більше не падає
   від зміни пунктуації чи регістру клієнтського тексту. */
assert.ok(screen.includes('внесок і строга історична атрибуція не змішуються'),
  'water and other diagnostic quantities must remain distinct from strict attribution');

console.log('PASS Screen 03 frontend consumes the canonical API without local money calculations');
