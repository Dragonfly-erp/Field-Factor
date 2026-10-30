'use strict';

// Behavioural check of the Screen 03 factual soil block.
//
// The producer side is covered by перевірки/test_screen03_soil_facts.py.
// Here the real `soilFactsMarkup` is lifted out of the screen module and
// executed against synthetic payloads, so the three honest states and the
// phosphorus provenance are proven to reach the markup — not merely to
// appear as strings somewhere in the file.

const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const css = fs.readFileSync('app/web/звіт-03.css', 'utf8');
const data = fs.readFileSync('app/core/звіт_дані.py', 'utf8');

// ── source-truth boundaries the producer must not lose ────────────────────
for (const text of [
  'def _ґрунт_факти_поля(атлас_поле):',
  'def _фосфор_провенанс(виміряні):',
  '"ґрунт_факти": _ґрунт_факти_поля(атлас_поле)',
  '"ЛАБОРАТОРНИЙ_ВИМІР"',
  '(("P", "P_Bray"), "Фосфор P (Bray)", "мг/кг")',
  '"назва": "Фосфор P (Olsen)"',
  'виміряні = [з for з in зони if з.get("виміряно")]',
  'хімія = з.get("хімія") or {}',
]) assert.ok(data.includes(text), `missing factual soil producer boundary: ${text}`);

// A derived map representation may never stand in for a laboratory measurement
// or for raw atlas chemistry.
assert.ok(!data.includes('з.get("виміряно") or з.get("значення")'),
  'a measured zone may not be inferred from the derived map representation');
assert.ok(!data.includes('з.get("хімія") or з.get("значення")'),
  'raw laboratory chemistry may not fall back to the derived map representation');

for (const text of [
  'function soilFactsMarkup(p)',
  'data-screen03-soil-facts="measured"',
  'data-screen03-soil-facts="measured-no-indicators"',
  'data-screen03-soil-facts="missing"',
  'Лабораторні виміри за зонами',
  'Модельовані або непередані дані не показуємо як вимір.',
]) assert.ok(screen.includes(text), `missing factual soil UI boundary: ${text}`);

assert.ok(css.includes('.е03-soil-facts'), 'factual soil block needs its own style');

// ── lift the real function and run it ─────────────────────────────────────
const start = screen.indexOf('  function soilFactsMarkup(p) {');
assert.ok(start >= 0, 'soilFactsMarkup must stay a named function');
const end = screen.indexOf('\n  function combined(', start);
assert.ok(end > start, 'soilFactsMarkup must stay above combined()');
const body = screen.slice(start, end);

const sandbox = {
  esc: v => String(v == null ? '' : v).replace(/[&<>"']/g, c =>
    ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c])),
  num: (v, digits = 0) => Number.isFinite(Number(v))
    ? Number(v).toLocaleString('uk-UA', { minimumFractionDigits: digits, maximumFractionDigits: digits })
    : '—',
  tag: (label, cls = '') => `<span class="е03-tag ${cls}">${label}</span>`,
};
vm.createContext(sandbox);
vm.runInContext(`${body}\nglobalThis.render = p => soilFactsMarkup(p);`, sandbox);
const render = soil => sandbox.render({ 'ґрунт_факти': soil });

const state = html => (html.match(/data-screen03-soil-facts="([^"]+)"/) || [])[1];

// A · no measured source at all → honest "protocol not provided"
{
  const html = render({
    'стан': 'ВИМІР_НЕ_ПЕРЕДАНО', 'є_лабораторні': false, 'є_показники': false,
    'зон_усього': 2, 'зон_з_вимірами': 0, 'показники': [], 'фосфор': null,
    'обмеження': 'Лабораторний протокол для цього поля не передано у поточний зріз.',
  });
  assert.equal(state(html), 'missing');
  assert.ok(html.includes('Лабораторний протокол не передано'));
}

// B · measured zones with chemistry → factual range reaches the markup
{
  const html = render({
    'стан': 'ВИМІР_І_ПОКАЗНИКИ', 'є_лабораторні': true, 'є_показники': true,
    'зон_усього': 3, 'зон_з_вимірами': 2,
    'показники': [{ 'ключ': 'P', 'назва': 'Фосфор P', 'одиниця': 'мг/кг', 'мін': 40, 'макс': 60, 'зон': 2, 'стан': 'ЛАБОРАТОРНИЙ_ВИМІР' }],
    'текстури': ['LOAM'], 'дати_відбору': ['2026-08-12'], 'протоколи': ['PROTO-1'],
    'фосфор': null, 'обмеження': 'Зональні лабораторні виміри: діапазон не є середнім по полю.',
  });
  assert.equal(state(html), 'measured');
  assert.ok(html.includes('40,00–60,00 мг/кг'), 'the measured range must be rendered');
  assert.ok(html.includes('2 з 3 зон'), 'measured-zone denominator must stay visible');
}

// C · measured protocol present, no supported indicator → NOT "protocol missing"
{
  const html = render({
    'стан': 'ВИМІР_БЕЗ_ПОКАЗНИКІВ', 'є_лабораторні': true, 'є_показники': false,
    'зон_усього': 1, 'зон_з_вимірами': 1, 'показники': [],
    'текстури': [], 'дати_відбору': ['2026-08-12'], 'протоколи': ['PROTO-1'],
    'фосфор': null,
    'обмеження': 'Зональний лабораторний протокол є, але підтримувані показники для цього зрізу не передані / не прочитані. Це не означає відсутності протоколу й не означає нуля.',
  });
  assert.equal(state(html), 'measured-no-indicators');
  assert.ok(html.includes('Зональний лабораторний протокол є'),
    'a real measured protocol must stay visible');
  assert.ok(!html.includes('Лабораторний протокол не передано'),
    'MISSING INDICATOR must not be rendered as NO PROTOCOL');
}

// D · phosphorus: each method on its own laboratory scale (DEC-083, Owner 29.10.2026) — Bray and Olsen are two
// separate rows, never harmonised into one number by a multiplier.
{
  const html = render({
    'стан': 'ВИМІР_І_ПОКАЗНИКИ', 'є_лабораторні': true, 'є_показники': true,
    'зон_усього': 2, 'зон_з_вимірами': 2,
    'показники': [
      { 'ключ': 'P', 'назва': 'Фосфор P (Bray)', 'одиниця': 'мг/кг', 'мін': 50, 'макс': 50, 'зон': 1, 'стан': 'ЛАБОРАТОРНИЙ_ВИМІР' },
      { 'ключ': 'P_Olsen', 'назва': 'Фосфор P (Olsen)', 'одиниця': 'мг/кг', 'мін': 14.4, 'макс': 14.4, 'зон': 1, 'стан': 'ЛАБОРАТОРНИЙ_ВИМІР' },
    ],
    'текстури': [], 'дати_відбору': [], 'протоколи': [],
    'фосфор': {
      'методи': ['Bray', 'Olsen'], 'зон_переведено': 1, 'зон_з_вимірами': 2,
      'примітка': 'Фосфор 1 з 2 виміряних зон — за Olsen: рівень за шкалою Olsen лабораторії, кожен метод — своєю шкалою; числа Olsen і Bray між собою не порівнюються й не зводяться множником (слово Власника 29.10.2026).',
    },
    'обмеження': 'Зональні лабораторні виміри: діапазон не є середнім по полю.',
  });
  assert.ok(html.includes('Деталі вимірювання'), 'provenance lives in the details block');
  assert.ok(html.includes('Метод фосфору'), 'the phosphorus method must be shown');
  assert.ok(html.includes('Фосфор P (Bray)') && html.includes('Фосфор P (Olsen)'),
    'Bray and Olsen phosphorus are two separate rows, each on its own scale');
  assert.ok(html.includes('за шкалою Olsen'), 'the Olsen zones must be named as Olsen-scale zones');
  assert.ok(html.includes('не зводяться множником'), 'no multiplier between Olsen and Bray');
  assert.ok(!html.includes('Olsen→Bray') && !html.includes('переведено'),
    'phosphorus may not be presented as harmonised Olsen→Bray');
}

// D' · no recorded method → nothing invented
{
  const html = render({
    'стан': 'ВИМІР_І_ПОКАЗНИКИ', 'є_лабораторні': true, 'є_показники': true,
    'зон_усього': 1, 'зон_з_вимірами': 1,
    'показники': [{ 'ключ': 'K', 'назва': 'Калій K', 'одиниця': 'мг/кг', 'мін': 120, 'макс': 120, 'зон': 1, 'стан': 'ЛАБОРАТОРНИЙ_ВИМІР' }],
    'текстури': [], 'дати_відбору': [], 'протоколи': [], 'фосфор': null,
    'обмеження': 'Зональні лабораторні виміри: діапазон не є середнім по полю.',
  });
  assert.ok(html.includes('<b>Метод фосфору:</b> не передано'),
    'an absent phosphorus method must stay absent, not be invented');
  assert.ok(html.includes('120,00 мг/кг') && !html.includes('120,00–120,00'),
    'a single measured zone must not be rendered as a fake range');
}

console.log('PASS: Screen 03 soil facts come from measured zones and raw chemistry only, keep protocol-vs-indicator states apart, and preserve phosphorus method provenance');
