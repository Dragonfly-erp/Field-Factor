// Браузерна перевірка ЗАПИСУ на екрані «Поля» (план «стиль A», К3): нове поле, намальоване
// на карті; зміна контуру з версією; збіг назви; імпорт меж з файлу з передпоказом.
// ЗАПИСУЄ В КАРТОТЕКУ, тому НІКОЛИ не запускається на робочій програмі: лише на окремій
// тестовій копії, явно названій змінною FF_TEST_URL (і FF_TEST_FARM — тестове господарство).
// Без FF_TEST_URL — NOT RUN. Файл меж для імпорту будується тут же (два квадрати GeoJSON).
// Запуск: FF_TEST_URL=http://127.0.0.1:8758 FF_TEST_FARM=ДЕМО_тестові_дані NODE_PATH=… node tests/check_fields_write_browser.js
let chromium;
try { ({ chromium } = require('playwright')); } catch (_) { console.log('NOT RUN: Playwright не знайдено'); process.exit(0); }
const fs = require('fs'), os = require('os'), path = require('path');
const base = process.env.FF_TEST_URL, farm = process.env.FF_TEST_FARM || 'ДЕМО_тестові_дані';
if (!base) { console.log('NOT RUN: FF_TEST_URL не задано — перевірка запису йде лише на тестовій копії програми'); process.exit(0); }
// Робоча програма — порт 8756 (або порт з FF_URL): на ній перевірка запису не йде ніколи.
// Порт береться розбором адреси, а не шаблоном тексту.
const _порт = u => { try { const а = new URL(u); return а.port || (а.protocol === 'https:' ? '443' : '80'); } catch (_) { return null; } };
const _робочі = new Set(['8756', _порт(process.env.FF_URL || 'http://127.0.0.1:8756')]);
if (!_порт(base) || _робочі.has(_порт(base))) {
  console.log('ВІДМОВА: ' + base + ' — робоча програма або незрозуміла адреса; перевірка запису лише на тестовій копії');
  process.exit(1);
}
const out = process.argv[2] || os.tmpdir();
// Назви з міткою часу: перевірку можна повторювати на тій самій тестовій копії.
const мітка = String(Date.now()).slice(-6), НАЗВА = 'Тест намальоване ' + мітка;
(async () => {
  const b = await chromium.launch({ executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe' });
  const p = await b.newPage({ viewport: { width: 1600, height: 1000 } });
  const errs = []; p.on('pageerror', e => errs.push(String(e)));
  let bad = 0; const ok = (c, t) => { console.log((c ? 'ок     ' : 'ПОГАНО ') + t); if (!c) bad++; };
  const кар = await (await fetch(base + '/api/' + encodeURIComponent('контури-господарства') + '?господарство=' + encodeURIComponent(farm))).json();
  const [x0, y0] = кар.межі || [31.2, 49.35];
  const кв = (x, y, d, н) => ({type: 'Feature', properties: {name: н}, geometry: {type: 'Polygon', coordinates: [[[x, y], [x + d, y], [x + d, y + d], [x, y + d], [x, y]]]}});
  const geo = path.join(os.tmpdir(), 'ff_межі_перевірки.geojson');
  fs.writeFileSync(geo, JSON.stringify({type: 'FeatureCollection', features: [кв(x0 + 0.02, y0 + 0.02, 0.005, 'Імпорт А ' + мітка), кв(x0 + 0.03, y0 + 0.02, 0.004, 'Імпорт Б ' + мітка)]}));
  await p.addInitScript(f => localStorage.setItem('ff.господарство', JSON.stringify({ключ: f, назва: f})), farm);
  await p.goto(base + '/#' + encodeURIComponent(farm) + '/' + encodeURIComponent('поля'), { waitUntil: 'load' });
  await p.waitForSelector('#реєстр-05 tr[data-поле]', { timeout: 30000 });
  const рядків0 = await p.$$eval('#реєстр-05 tr[data-поле]', р => р.length);
  // нове поле — малювання
  await p.click('#нове-поле-05');
  await p.fill('#нове-поле-назва', НАЗВА);
  await p.click('#нове-поле-далі');
  await p.waitForSelector('#малювання-05:not([hidden]) #мал-завершити', { timeout: 15000 });
  const к = await (await p.$('#карта-05')).boundingBox();
  const cx = к.x + к.width / 2, cy = к.y + к.height / 2;
  for (const [dx, dy] of [[-120, -80], [100, -90], [130, 70], [-90, 100]]) { await p.mouse.click(cx + dx, cy + dy); await p.waitForTimeout(150); }
  ok(!(await p.$eval('#мал-завершити', е => е.disabled)), 'після 4 вершин «Завершити» доступне');
  await p.click('#мал-завершити');
  await p.waitForSelector('.а-сповіщення', { timeout: 20000 });
  const сп = await p.textContent('.а-сповіщення');
  ok(/Контур збережено: [\d,]+ га/.test(сп), 'контур збережено · ' + сп);
  await p.waitForTimeout(1500);
  const рядки = await p.$$eval('#реєстр-05 tr[data-поле]', р => р.map(х => х.textContent));
  ok(рядки.length === рядків0 + 1, `поле додалось у реєстр (${рядків0} → ${рядки.length})`);
  ok(рядки.some(т => т.includes(НАЗВА) && !т.includes('межі')), 'нове поле має межі');
  // зміна контуру → версія
  await p.click('#контур-05');
  await p.waitForSelector('#мал-завершити');
  for (const [dx, dy] of [[-60, -40], [60, -40], [0, 60]]) { await p.mouse.click(cx + dx, cy + dy); await p.waitForTimeout(150); }
  await p.click('#мал-завершити');
  await p.waitForFunction(() => [...document.querySelectorAll('.а-сповіщення')].some(е => е.textContent.includes('архіві')), null, { timeout: 20000 });
  ok(true, 'зміна контуру — попередній в архіві поля');
  // повтор назви
  await p.click('#нове-поле-05');
  await p.click('input[value="назва"]');
  await p.fill('#нове-поле-назва', НАЗВА.toUpperCase());
  await p.click('#нове-поле-далі');
  ok((await p.textContent('#нове-поле-помилка')).includes('вже є'), 'збіг назви поля — підказка');
  await p.click('#нове-поле-скасувати');
  // імпорт меж із файлу
  await p.click('#нове-поле-05');
  await p.click('input[value="файл"]');
  await p.setInputFiles('#нове-поле-файли', geo);
  await p.click('#нове-поле-далі');
  await p.waitForSelector('#імпорт-закласти', { timeout: 30000 });
  const у_передпоказі = await p.$$eval('dialog.а-діалог tbody tr', р => р.length);
  ok(у_передпоказі === 2, 'передпоказ імпорту: ' + у_передпоказі + ' поля');
  await p.screenshot({ path: out + '/k3_імпорт_передпоказ.png' });
  await p.click('#імпорт-закласти');
  await p.waitForFunction(() => [...document.querySelectorAll('.а-сповіщення')].some(е => е.textContent.includes('Закладено')), null, { timeout: 30000 });
  await p.waitForTimeout(1500);
  ok((await p.$$eval('#реєстр-05 tr[data-поле]', р => р.length)) === рядків0 + 3, 'імпорт додав 2 поля');
  await p.screenshot({ path: out + '/k3_після_імпорту.png' });
  ok(!errs.length, 'без помилок сторінки ' + errs.join(' | ').slice(0, 200));
  await b.close();
  console.log(bad ? 'поля, запис: ПРОВАЛЕНО ' + bad : 'поля, запис: усе тримає');
  process.exit(bad ? 1 : 0);
})();
