// Підготовка доказу карти рішень на ізольованій копії FF_В2 (порт 8773): у Плануванні копії — комплект Б, крок
// «Сорт, норма й сівба», культура групи (аргумент, типово «Пшениця озима»), «Обрати як основу» з причиною. Пише лише
// стан плану копії (`стан_<рік>.json` у теці копії). Справжнього плану не відкриває.
// NODE_PATH=<playwright/node_modules> node прийняти_сівбу_на_копії.js [культура]
const {chromium} = require('playwright');
const КУЛЬТУРА = process.argv[2] || 'Пшениця озима';
(async () => {
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = [];
  с.on('pageerror', е => помилки.push(String(е)));
  await с.goto('http://127.0.0.1:8773/#' + encodeURIComponent('Агроінвест') + '/' + encodeURIComponent('планування'));
  await с.waitForSelector('.пл-атлас', {timeout: 300000});
  await с.evaluate(() => { const к = document.querySelector('[data-action="scenario"][data-arg="1"]'); if (к) к.click(); });
  await с.waitForTimeout(800);
  await с.evaluate(() => { const к = document.querySelector('[data-action="go"][data-arg="seed"]'); if (к) к.click(); });
  await с.waitForSelector('#вс-корінь .мт-картки', {timeout: 900000});
  await с.selectOption('[data-мт-фільтр="культура"]', КУЛЬТУРА);
  await с.waitForSelector('#вс-корінь #вс-форма', {timeout: 300000});
  await с.waitForTimeout(1500);
  const сц = await с.evaluate(() => { const к = document.querySelector('[data-action="scenario"].dark-button'); return к ? к.getAttribute('data-arg') : null; });
  await с.fill('#вс-форма input[name="причина"]', 'доказ карти рішень на копії');
  await с.click('#вс-форма button[type="submit"]');
  await с.waitForTimeout(3000);
  const повідомлення = await с.evaluate(() => (document.querySelector('.гж-повідомлення') || {}).innerText || null);
  console.log('комплект (scenario):', сц, '· повідомлення:', повідомлення, '· помилки:', JSON.stringify(помилки));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
