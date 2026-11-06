// Знімки екрана «Ротація господарства» за DEC-148 (В-2) на ізольованій копії FF_П1 (порт 8779), 1440 × 900.
// Лише читання: усі POST до програми перехоплюються й не доходять до сервера (стан плану копії не записується);
// сторінці відповідаємо «гаразд», щоб не було смуги «Не збережено».
// NODE_PATH=<playwright/node_modules> node знімки_в2.js <тека>
const {chromium} = require('playwright');
const fs = require('fs');
const ТЕКА = process.argv[2];
const АДРЕСА = 'http://127.0.0.1:8779/';
const ГОСП = 'Агроінвест';
(async () => {
  fs.mkdirSync(ТЕКА, {recursive: true});
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = [], заблоковано = [];
  с.on('pageerror', е => помилки.push(String(е)));
  с.on('console', м => { if (м.type() === 'error') помилки.push(м.text()); });
  await с.route('**/*', r => { if (r.request().method() !== 'GET') { заблоковано.push(r.request().url()); return r.fulfill({status: 200, contentType: 'application/json', body: JSON.stringify({гаразд: true})}); } return r.continue(); });
  await с.goto(АДРЕСА + '#' + encodeURIComponent(ГОСП) + '/' + encodeURIComponent('планування'));
  await с.waitForSelector('.пл-атлас', {timeout: 180000});
  await с.evaluate(() => { const б = [...document.querySelectorAll('.пл-атлас [data-action="go"][data-arg="rotation"]')][0]; б && б.click(); });
  await с.waitForSelector('.рг-сценарій', {timeout: 900000});
  await с.waitForFunction(() => !document.querySelector('.рг-якорі span') || !/збираються|перераховую/.test(document.querySelector('.рг-якорі span').textContent), null, {timeout: 900000}).catch(() => {});
  await с.waitForTimeout(1500);
  const стиль = 'body{height:auto!important;overflow:visible!important}main.поле-екрана{height:auto!important;overflow:visible!important;max-height:none!important}';
  const знімок = async (ім, повний) => {
    await с.waitForTimeout(800);
    if (повний) await с.addStyleTag({content: стиль});
    await с.screenshot({path: ТЕКА + '/' + ім + '.png', fullPage: !!повний});
    console.log('знімок', ім);
  };
  const до = async сел => { await с.evaluate(с_ => { const е = document.querySelector(с_); е && е.scrollIntoView({block: 'start'}); }, сел); await с.waitForTimeout(500); };
  const чекати = async () => { await с.waitForTimeout(700); await с.waitForFunction(() => !/перераховую/.test((document.querySelector('.рг-якорі span') || {}).textContent || ''), null, {timeout: 600000}).catch(() => {}); await с.waitForTimeout(800); };
  const стан = () => с.evaluate(() => ({
    варіанти: [...document.querySelectorAll('.рг-сценарій .рг-сц-назва')].map(х => х.textContent.trim()),
    кнопка: (document.querySelector('.рг-генерувати') || {}).className || null,
    вимкнено: !!(document.querySelector('.рг-генерувати') || {}).disabled,
    підказка: (document.querySelector('.рг-генерувати') || {}).title || null,
    кму: /КМУ/.test(document.querySelector('#рг-корінь').innerText)}));
  const журнал = [];
  await до('#рг-корінь');
  await знімок('01_вгорі_варіанти_й_кнопка');
  журнал.push(['відкрито', await стан()]);
  await до('#рг-оцінка');
  await знімок('02_оцінка_варіантів');
  await до('#рг-корінь');
  // Зберегти третій варіант і згенерувати наступний — новий іде в перший незбережений слот.
  for (let крок = 0; крок < 6; крок++) {
    const с0 = await стан();
    if (с0.вимкнено) break;
    await с.click('.рг-панель [data-рг="зберегти"]');
    await с.click('.рг-панель [data-рг="генерувати"]');
    await чекати();
    журнал.push(['згенеровано', await стан()]);
    await до('#рг-корінь');
    await знімок('03_згенеровано_' + (крок + 1));
  }
  await до('#рг-корінь');
  await знімок('04_нових_немає');
  await с.click('.рг-шапка [data-рг="порівняти"]');
  await с.waitForSelector('.рг-пор');
  await до('#рг-корінь');
  await знімок('05_порівняння');
  await знімок('05_порівняння_повністю', true);
  console.log('журнал:', JSON.stringify(журнал, null, 1));
  console.log('заблоковано POST:', заблоковано.length);
  console.log('помилки сторінки:', JSON.stringify(помилки));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
