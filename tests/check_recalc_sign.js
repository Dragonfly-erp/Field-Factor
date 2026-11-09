// Перерахунок «Фактора поля»: тихий знак «оновлюється» (П.2 + І.5 ч. 4, макет «Перерахунок» 09.11; DEC-209 п. 3,
// DEC-206 п. 1) — без браузера, на функціях екранів `господарства.js` і `поле.js`.
// Перевіряється: кабінет — рядок «Розрахунок»: під час перерахунку «оновлюється» (з ходом «N з M полів», коли програма
// його дає, і смужкою), після — «оновлено сьогодні о ГГ:ХХ», змінені входи — «застарів», ще не було — «ще не було»;
// кнопки «Перерахувати Фактор поля» не гаснуть (повторне натискання не ламає); картка поля — знак поруч із назвою
// з'являється й зникає, числа лишаються, змінені підсвічуються; перелік полів — знак у рядку поля, що рахується;
// червоного «застаріло» в переліку немає; підсвітка й знак — без руху для тих, хто його вимкнув.
'use strict';
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const assert = require('node:assert/strict');

const КОРІНЬ = path.resolve(__dirname, '..');
const веб = ф => fs.readFileSync(path.join(КОРІНЬ, 'app', 'web', ф), 'utf8');
const к = {console, document: {getElementById: () => null, querySelector: () => null, querySelectorAll: () => []},
  Е: {}, setTimeout: () => 0, clearTimeout: () => 0};
к.window = к;
vm.createContext(к);
vm.runInContext(веб('господарства.js') + '\nthis.р = {розрахунок_04, _знак_оновлення_04, хід_04};', к);
const р = к.р;
assert.equal(р.розрахунок_04(null), 'ще не було');
assert.match(р.розрахунок_04({state: 'FRESH', running: true}), /class="зн-оновл"><i><\/i>оновлюється</);
assert.match(р.розрахунок_04({state: 'STALE_INPUTS_CHANGED', running: true, хід: {готово: 12, усього: 148}}), /оновлюється · 12 з 148 полів/);
assert.equal(р.розрахунок_04({state: 'STALE_INPUTS_CHANGED', running: false}), 'застарів');
const зараз = new Date();
const год = зараз.toLocaleTimeString('uk-UA', {hour: '2-digit', minute: '2-digit'});
assert.equal(р.розрахунок_04({state: 'FRESH', last: {recalculated_at: зараз.toISOString()}}), 'оновлено сьогодні о ' + год);
assert.match(р.розрахунок_04({state: 'FRESH', last: {recalculated_at: '2026-11-01T06:42:00+00:00', details: {changed_fields: 9}}}),
  /^оновлено 01\.11\.2026 о \d\d:\d\d · змінилось 9 полів$/);
assert.match(р.хід_04({хід: {готово: 12, усього: 148}}), /width:8\.1%/);
assert.match(р.хід_04({}), /невизначено/, 'без лічби — смужка без вигаданого числа');

const кабінет = веб('господарства.js');
assert.ok(!/id="перерахувати-фп-04" \$\{пер\.running \? 'disabled'/.test(кабінет), 'кнопка кабінету не гасне під час перерахунку');
assert.ok(!/кн_фп\.disabled = true/.test(кабінет));
assert.match(кабінет, /стежити_перерахунок_04\(г, Object\.assign/);

// Стеження за перерахунком: одна невдала відповідь не зупиняє опитування (повтор із паузою); закінчився перерахунок або
// людина пішла з огляду — стеження спиняється.
(async () => {
  const таймери = [], відповіді = [null, {running: true, хід: {готово: 3, усього: 9}}, {state: 'FRESH', running: false}];
  const рядок = {innerHTML: ''}, смуга = {hidden: true, innerHTML: ''};
  const г = {ключ: 'Г'};
  const к3 = {console, Е: {обране: г, екран: 'огляд'}, clearTimeout: () => 0, setTimeout: (ф, мс) => { таймери.push([ф, мс]); return таймери.length; },
    document: {getElementById: ід => (ід === 'розрахунок-04' ? {} : ід === 'хід-04' ? смуга : null), querySelector: с => (с === '#розрахунок-04 b' ? рядок : null), querySelectorAll: () => []},
    fetch: () => { const в = відповіді.shift(); return в === null ? Promise.reject(new Error('обрив')) : Promise.resolve({json: () => Promise.resolve(в)}); }};
  к3.window = к3;
  vm.createContext(к3);
  vm.runInContext(веб('господарства.js') + '\nthis.с = стежити_перерахунок_04;', к3);
  к3.с(г, {running: true});
  const крок = async () => { const [ф] = таймери.shift(); await ф(); };
  await крок();                       // обрив
  assert.equal(таймери.length, 1, 'після невдалої відповіді — повтор');
  assert.ok(таймери[0][1] > 3000, 'повтор із паузою');
  await крок();                       // ще рахується
  assert.match(рядок.innerHTML, /оновлюється · 3 з 9/);
  assert.equal(таймери.length, 1);
  await крок();                       // закінчилось
  assert.equal(таймери.length, 0, 'перерахунок закінчився — стеження спинено');
  assert.ok(смуга.hidden);
  к3.с(г, {running: true});
  к3.Е.екран = 'поля';
  await крок();
  assert.equal(таймери.length, 0, 'людина пішла з огляду — стеження спинено');
})().catch(п => { console.error(п); process.exit(1); });

// Картка поля: знак поруч із назвою з'являється й зникає; кнопка не вимикається.
const заголовок = {вміст: 'Поле 1', дитина: null,
  querySelector: () => заголовок.дитина, insertAdjacentHTML: (_, h) => { заголовок.вміст += h; заголовок.дитина = {remove: () => { заголовок.дитина = null; заголовок.вміст = 'Поле 1'; }}; }};
const к2 = {console, CSS: {escape: х => х}, document: {getElementById: ід => ід === 'заголовок' ? заголовок : null, querySelectorAll: () => []},
  Е: {}, setTimeout: () => 0, MutationObserver: undefined};
к2.window = к2;
vm.createContext(к2);
vm.runInContext(веб('поле.js') + '\nthis.п = {_знак_оновлення06, ОНОВЛЮЮТЬСЯ_ПОЛЯ, _числа06};', к2);
к2.п._знак_оновлення06(true);
assert.match(заголовок.вміст, /Поле 1 <span class="зн-оновл" role="status"><i><\/i>оновлюється<\/span>/);
к2.п._знак_оновлення06(true);
assert.equal((заголовок.вміст.match(/зн-оновл/g) || []).length, 1, 'один знак');
к2.п._знак_оновлення06(false);
assert.equal(заголовок.вміст, 'Поле 1');
const поле = веб('поле.js');
const обробник = поле.slice(поле.indexOf("if (кн_фп) кн_фп.onclick"), поле.indexOf("тіло(`<div id=\"зведення-06\">"));
assert.ok(!/кн_фп\.disabled = true/.test(обробник), 'кнопка картки поля не гасне');
assert.ok(!/сповістити_05\(в\.є \?/.test(обробник), 'після успіху — без спливного повідомлення, лише нові значення');
assert.match(обробник, /_підсвітити_нове06\(було\)/);
// Перелік полів: знак у рядку поля, що рахується; без «застаріло».
const перелік = веб('поля.js');
assert.match(перелік, /ОНОВЛЮЮТЬСЯ_ПОЛЯ\.has\(Е\.обране\.ключ \+ '\|' \+ п\.ключ\) \? ' <span class="зн-оновл"><i><\/i>оновлюється<\/span>'/);
assert.ok(!/застаріло/.test(перелік));
// Стиль: знак і підсвітка — без руху, якщо його вимкнено в системі.
const стиль = веб('перерахунок-знак.css');
assert.match(стиль, /prefers-reduced-motion:reduce/);
assert.match(веб('простір.html'), /\/web\/перерахунок-знак\.css/);
console.log('PASS перерахунок: тихий знак «оновлюється» в кабінеті, картці й переліку; кнопки не гаснуть; після — коли оновлено');
