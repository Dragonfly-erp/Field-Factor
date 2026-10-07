#!/usr/bin/env node
'use strict';

/* Behaviour guard for the one soil-map implementation.
   It evaluates the real browser producer with a minimal DOM shell: no private
   field IDs, contours, or laboratory rows are loaded from the repository. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');

const sourcePath = path.join(__dirname, '..', 'app', 'web', 'карта-ґрунту.js');
const source = fs.readFileSync(sourcePath, 'utf8') + `
globalThis.__soilMapGuard = {
  setState: (data, layer) => { К.дані = data; К.показник = layer; К.масив = ''; К.пошук = ''; },
  summary: () => зведення_шару(),
  setSearch: value => { К.пошук = value; },
  layerHeaderMarkup: () => { малювати_шапку_шару(); return document.getElementById('шапка-шару').innerHTML; },
  layerSummaryMarkup: () => { зведення_в_панель(); return document.getElementById('панель-зони').innerHTML; },
  openDossier: field => досьє_поля_03(field),
};`;

const location = {search: '', pathname: '/карта-ґрунту', href: ''};
const elements = new Map([
  ['панель-зони', {innerHTML: ''}],
  ['шапка-шару', {innerHTML: ''}],
]);
const context = vm.createContext({
  console, URLSearchParams, location,
  document: {
    addEventListener() {},
    getElementById: id => elements.get(id) || null,
    querySelectorAll: () => [],
    body: {classList: {add() {}, remove() {}}},
    documentElement: {classList: {add() {}, remove() {}}},
  },
  window: {addEventListener() {}},
});
context.window.parent = context.window;
vm.runInContext(source, context, {filename: sourcePath});

const data = {
  охоплення: {полів: 3},
  показники: [{код: 'P_Bray', назва: 'Фосфор P', одиниця: 'мг/кг', знаків: 1}],
  поля: [
    {id: 'A', контур_є: true, зони: [{значення: {P_Bray: {зн: 10}}, P_метод: 'Bray'}]},
    {id: 'B', контур_є: true, зони: [{значення: {P_Bray: {зн: 20}}, P_метод: 'Olsen→Bray', олсен: true}]},
    {id: 'C', контур_є: true, зони: [{значення: {P_Bray: null}}]},
  ],
};

context.__soilMapGuard.setState(data, 'P_Bray');
const summary = context.__soilMapGuard.summary();
assert.equal(summary.усього, 3, 'all visible zones stay in the denominator');
assert.equal(summary.виміряно, 2, 'missing result is not turned into a measurement');
assert.equal(summary.полів_з_виміром, 2, 'field coverage derives from the active layer');
assert.equal(summary.мін, 10);
assert.equal(summary.макс, 20);
assert.deepEqual({...summary.p_методи}, {Bray: 1, 'Olsen→Bray': 1});
assert.equal(summary.p_переведено, 1, 'converted Olsen remains provenance, not a second layer');
const layerSummary = context.__soilMapGuard.layerSummaryMarkup();
assert.match(layerSummary, /2\s*\/\s*3/, 'selected-layer summary keeps the field denominator');
assert.match(layerSummary, /Olsen→Bray: 1 зон/, 'selected-layer summary keeps P conversion provenance');
assert.match(layerSummary, /не другий вимір/, 'raw and converted P cannot read as independent measurements');

context.__soilMapGuard.setSearch('A');
const filteredHeader = context.__soilMapGuard.layerHeaderMarkup();
assert.match(filteredHeader, /1\s*<\/b> із\s*\n?\s*<b class="ч">1/,
  'a filtered map must use the filtered field denominator');
assert.match(filteredHeader, /полів у вибірці/, 'filtered coverage must name its grain');

data.поля[2].контур_є = false;
context.__soilMapGuard.setSearch('C');
const noGeometryHeader = context.__soilMapGuard.layerHeaderMarkup();
assert.match(noGeometryHeader, /0\s*<\/b> із\s*\n?\s*<b class="ч">1/,
  'a selected product field without geometry remains in the coverage denominator');

context.__soilMapGuard.openDossier('field-opaque');
assert.equal(location.href, '/звіт?екран=03&поле=field-opaque',
  'map selection reuses the Screen 03 dossier URL seam');

// Screen 03 owns canonical producer ids, while the map uses the field number
// shown to the consultant.  Exercise the real resolver with only synthetic
// values so a map click opens that same field's dossier.
const screen03 = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const resolverStart = screen03.indexOf('  const resolveProductFieldId =');
const resolverEnd = screen03.indexOf('\n  //', resolverStart + 3);
assert.ok(resolverStart >= 0 && resolverEnd > resolverStart,
  'Screen 03 must keep a named map-to-dossier field resolver');
const resolverSandbox = {};
vm.createContext(resolverSandbox);
vm.runInContext(`${screen03.slice(resolverStart, resolverEnd)}\n` +
  'globalThis.resolve = resolveProductFieldId;', resolverSandbox);
assert.equal(resolverSandbox.resolve([
  {id: 'canonical-A', н: 'visible-A'},
], 'visible-A'), 'canonical-A',
  'a map field number must resolve to the existing Screen 03 producer id');

console.log('soil map analysis guard: PASS');
