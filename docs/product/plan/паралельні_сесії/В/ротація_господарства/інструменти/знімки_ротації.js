// Знімки екрана «Ротація господарства» на копії FF_В112 (порт 8773), 1440 завширшки, на всю довжину сторінки.
// NODE_PATH=<playwright/node_modules> node знімки_ротації.js <тека>
const {chromium} = require('playwright');
const fs = require('fs');
const ТЕКА = process.argv[2];
const АДРЕСА = 'http://127.0.0.1:8773/';
const ГОСП = 'Агроінвест';
(async () => {
  fs.mkdirSync(ТЕКА, {recursive: true});
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = [];
  с.on('pageerror', е => помилки.push(String(е)));
  с.on('console', м => { if (м.type() === 'error') помилки.push(м.text()); });
  await с.goto(АДРЕСА + '#' + encodeURIComponent(ГОСП) + '/' + encodeURIComponent('планування'));
  await с.waitForSelector('.пл-атлас', {timeout: 120000});
  await с.evaluate(() => { const б = [...document.querySelectorAll('.пл-атлас [data-action="go"][data-arg="rotation"]')][0]; б && б.click(); });
  await с.waitForSelector('.рг-сценарій', {timeout: 600000});
  await с.waitForFunction(() => !document.querySelector('.рг-якорі span') || !/збираються/.test(document.querySelector('.рг-якорі span').textContent), null, {timeout: 600000}).catch(() => {});
  await с.waitForTimeout(1500);
  const знімок = async ім => { await с.waitForTimeout(800);
    await с.addStyleTag({content: 'body{height:auto!important;overflow:visible!important}main.поле-екрана{height:auto!important;overflow:visible!important;max-height:none!important}'});
    await с.screenshot({path: ТЕКА + '/' + ім + '.png', fullPage: true}); console.log('знімок', ім); };
  const клік = async сел => { await с.click(сел); };
  await знімок('01_програма_Матриця_весь_екран');
  // Рік 2028 — як макет.
  await клік('.рг-панель [data-рг-рік="2028"]');
  await знімок('01б_програма_Матриця_2028');
  await клік('.рг-панель [data-рг-рік="2027"]');
  // Карточка поля — найбільше поле таблиці.
  await клік('.рг-таблиця .рг-назва');
  await с.waitForSelector('.рг-альтернативи', {timeout: 300000});
  await знімок('02_програма_Матриця_картка_поля');
  await клік('[data-рг="до-господарства"]');
  await с.waitForSelector('.рг-сценарій');
  await клік('.рг-шапка [data-рг="порівняти"]');
  await с.waitForSelector('.рг-пор');
  await знімок('03_програма_Матриця_порівняння');
  await клік('[data-рг="до-господарства"]');
  await с.waitForSelector('.рг-сценарій');
  await клік('[data-рг-подання="дошка"]');
  await знімок('04_програма_Дошка_весь_екран');
  await клік('[data-рг-подання="панорама"]');
  await знімок('07_програма_Панорама_весь_екран');
  await клік('[data-рг-подання="матриця"]');
  // Фільтр: кукурудза 2027 — група для захисту кукурудзи.
  await с.selectOption('[data-рг-фільтр="культура"]', 'Кукурудза на зерно');
  await знімок('10_програма_Матриця_фільтр_кукурудза');
  console.log('помилки сторінки:', JSON.stringify(помилки));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
