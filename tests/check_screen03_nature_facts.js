'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const data = fs.readFileSync('app/core/звіт_дані.py', 'utf8');

for (const text of [
  'function soilFactsMarkup(p)',
  'data-screen03-soil-facts="measured"',
  'data-screen03-soil-facts="missing"',
  'Лабораторні виміри за зонами',
  'Модельовані або непередані дані не показуємо як вимір.',
]) assert.ok(screen.includes(text), `missing factual soil UI boundary: ${text}`);

for (const text of [
  'def _ґрунт_факти_поля(атлас_поле):',
  '"ґрунт_факти": _ґрунт_факти_поля(атлас_поле)',
  '"ЛАБОРАТОРНИЙ_ВИМІР"',
  '(("P", "P_Bray"), "Фосфор P", "мг/кг")',
  'з.get("хімія") or з.get("значення") or {}',
]) assert.ok(data.includes(text), `missing factual soil producer boundary: ${text}`);

console.log('PASS: Screen 03 exposes existing zonal laboratory facts without manufacturing a field-average measurement');
