import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const source = fs.readFileSync(path.join(root, 'app', 'web', 'звіт-03.js'), 'utf8');
const fixture = JSON.parse(fs.readFileSync(path.join(root, 'docs', 'validation', 'screen03', 'SCREEN03_API_EXAMPLE.json'), 'utf8'));
const start = source.indexOf('  const technicalClientValue = text =>');
const end = source.indexOf('  const apiText = value =>', start);
assert.ok(start >= 0 && end > start, 'client-language helpers must remain available');
const helpers = new Function(`${source.slice(start, end)}; return { clientString, technicalClientValue };`)();

function renderedEvidence(direction) {
  return ['positive_evidence', 'negative_evidence', 'neutral_evidence', 'unknown_evidence']
    .flatMap(key => direction[key] || [])
    .map(item => helpers.clientString(item.what || item.why_it_matters || item.why || item.caveat || ''))
    .filter(Boolean)
    .join(' ');
}

const season = fixture.seasons[0];
const expected = {
  hybrid: 'гібрид', sowing: 'сівби', nutrition: 'живлення', rotation: 'послідовність',
  protection: 'захисту', tillage: 'оброб', liming: 'кислотності', water: 'водного стресу', precision: 'неоднорідність',
};
for (const direction of season.directions) {
  const rendered = renderedEvidence(direction);
  assert.ok(rendered, `${direction.direction_key}: evidence must not disappear`);
  assert.match(rendered, new RegExp(expected[direction.direction_key], 'iu'), `${direction.direction_key}: meaningful Ukrainian evidence must render`);
  assert.doesNotMatch(rendered, /Без деталізації|EMPIRICAL_LOCAL_PEER_FRONTIER|NOT_COMPUTED_VALUE_ABSENT/, `${direction.direction_key}: no fallback or machine state`);
}

assert.equal(helpers.clientString('COMPUTED_LEGITIMATE_ZERO'), '', 'machine state is not client evidence');
assert.match(helpers.clientString('frequent inversion tillage across recorded history'), /обробіток/u);
assert.match(helpers.clientString('the rotation rule was checked and holds: a documented compliant rotation is a useful favorable result'), /сівозміни/u);
assert.match(helpers.clientString('differentiating without a measured zonal response may move cost without moving yield'), /витрати/u);
const waterStress = helpers.clientString('excess water penalty over the reference frontier peers');
assert.match(waterStress, /негативний вплив водного стресу/u);
assert.match(waterStress, /полями-аналогами/u);
assert.doesNotMatch(waterStress, /надлишок води|перезволоження/iu);
assert.equal(
  helpers.clientString('source vocabulary not yet in the Ukrainian client map'),
  'Пояснення джерела: source vocabulary not yet in the Ukrainian client map',
  'unknown source evidence must remain visible rather than becoming an empty explanation',
);
console.log('PASS: Screen 03 client-language behavior');
