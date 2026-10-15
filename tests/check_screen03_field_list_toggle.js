'use strict';

/* Regression: the field list is optional on the DESKTOP field workbench.
   Both the hide and restore controls must be available, and the document
   must give the recovered width back to the active field dossier. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

const source = fs.readFileSync('app/web/звіт-03.js', 'utf8').replace(/\r\n/g, '\n');
const css = fs.readFileSync('app/web/звіт-03.css', 'utf8');

const helperStart = source.indexOf('  function fieldListToggleMarkup(placement) {');
const helperEnd = source.indexOf('\n  function matrix() {', helperStart);
assert.ok(helperStart >= 0 && helperEnd > helperStart, 'toggle markup helper exists');
const context = {state: {fieldListCollapsed: false}};
vm.createContext(context);
vm.runInContext(source.slice(helperStart, helperEnd), context);

const visible = context.fieldListToggleMarkup('field');
assert.match(visible, /data-f03-list-toggle="1"/);
assert.match(visible, /aria-controls="е03-field-list"/);
assert.match(visible, /aria-expanded="true"/);
assert.match(visible, /Сховати поля/);

const matrixStart = source.indexOf('  function matrix() {');
const matrixEnd = source.indexOf('\n  function farmAxis(', matrixStart);
const dossierStart = source.indexOf('  function dossier() {');
const dossierEnd = source.indexOf('\n  function passportMarkup(', dossierStart);
assert.ok(matrixStart >= 0 && matrixEnd > matrixStart);
assert.ok(dossierStart >= 0 && dossierEnd > dossierStart);
const matrix = source.slice(matrixStart, matrixEnd);
const dossier = source.slice(dossierStart, dossierEnd);
assert.match(matrix, /id="е03-field-list"/, 'real field navigator has a control target');
assert.match(matrix, /fieldListToggleMarkup\('list'\)/);
assert.match(dossier, /fieldListToggleMarkup\('field'\)/,
  'restoring the fields is possible outside the hidden navigator');

const toggleMatch = source.match(/else if\(b\.dataset\.f03ListToggle\)\{([\s\S]*?)\n      \}\n      else if\(b\.dataset\.f03Next\)/);
assert.ok(toggleMatch, 'delegated toggle handler exists');
const store = new Map();
const storage = {
  getItem: key => store.get(key) ?? null,
  setItem: (key, value) => { store.set(key, value); }
};
let paints = 0;
const eventHandler = new Function('state', 'sessionStorage', 'fieldListStorageKey', 'repaint', toggleMatch[1]);
eventHandler(context.state, storage, 'fieldfactor-screen03-fields-collapsed', () => { paints++; });
assert.equal(context.state.fieldListCollapsed, true);
assert.equal(store.get('fieldfactor-screen03-fields-collapsed'), '1');
assert.equal(paints, 1);
const hidden = context.fieldListToggleMarkup('field');
assert.match(hidden, /aria-expanded="false"/);
assert.match(hidden, /Показати поля/);

eventHandler(context.state, storage, 'fieldfactor-screen03-fields-collapsed', () => { paints++; });
assert.equal(context.state.fieldListCollapsed, false);
assert.equal(store.get('fieldfactor-screen03-fields-collapsed'), '0');
assert.equal(paints, 2);

assert.match(source, /fieldListInitiallyCollapsed = sessionStorage\.getItem\(fieldListStorageKey\) === '1'/,
  'reload restores the previous navigator preference');

assert.match(css, /\.е03-body\.is-field-list-collapsed\{grid-template-columns:minmax\(0,1fr\)\}/,
  'field dossier expands to the recovered width');
assert.match(css, /\.е03-body\.is-field-list-collapsed \.е03-matrix-panel\{display:none\}/,
  'field list is genuinely hidden, not just visually dimmed');
assert.match(css, /\.екран-03 \.е03-field-list-toggle\{/,
  'show/hide control is styled as a visible desktop button');

console.log('PASS Screen 03 field list can hide and restore, keeps a visible toggle and returns width to the dossier');
