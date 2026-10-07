'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');

const screen = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const css = fs.readFileSync('app/web/звіт-03.css', 'utf8');

for (const text of [
  'function fieldStatusStrip(f,p)',
  'data-field-data-truth="1"',
  'Дані поля',
  'Врожайність',
  'Ґрунт',
  'Операції',
  'Погода',
  'Якість даних',
  'Не перевірено',
  'Незавершений результат не зараховано до історії.',
  'Модельований контекст не показано як вимір.',
  'Відсутність запису не означає нуль операцій.',
  'Це не датчик і не мікроклімат цього поля.',
  'Перевірка конфліктів на рівні цього поля ще не передана в екран.',
]) {
  assert.ok(screen.includes(text), `missing field-data truth boundary: ${text}`);
}

assert.ok(screen.includes("const operationState=allSeason?'Є дані':(c.операційна_історія_є?'Частково':'Немає даних')"),
  'operations must preserve partial coverage instead of calling it a full journal');
assert.ok(screen.includes("const weatherLinked=Boolean(weatherSource?.є && seasons.length);"),
  'weather may not claim linked context until both weather and the field season are present');
assert.ok(screen.includes("const qualityState=conflicts.length?'Є конфлікт':'Не перевірено'"),
  'absence of a field-level conflict seam may not be rendered as a clean state');
assert.ok(css.includes('.е03-field-status-strip>summary') && css.includes('.е03-field-data-details'),
  'field truth must remain a compact expandable dossier layer');

console.log('PASS: Screen 03 selected-field data truth is factual, expandable, and neutral about unknown quality');
