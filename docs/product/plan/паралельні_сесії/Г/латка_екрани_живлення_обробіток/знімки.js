// Знімки екранів «Живлення» й «Обробіток» на ізольованій копії FF_О (порт 8775), 1440 завширшки, на всю довжину.
// NODE_PATH=<playwright/node_modules> node знімки.js <тека>   (знімки з назвами полів — лише в робота/)
const {chromium} = require('playwright');
const fs = require('fs');
const ТЕКА = process.argv[2];
const АДРЕСА = 'http://127.0.0.1:8775/';
const ГОСП = 'Агроінвест';
(async () => {
  fs.mkdirSync(ТЕКА, {recursive: true});
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = [];
  с.on('pageerror', е => помилки.push(String(е)));
  с.on('console', м => { if (м.type() === 'error') помилки.push(м.text()); });
  await с.goto(АДРЕСА + '#' + encodeURIComponent(ГОСП) + '/' + encodeURIComponent('планування'));
  await с.waitForSelector('.пл-атлас', {timeout: 300000});
  const знімок = async ім => { await с.waitForTimeout(900);
    await с.addStyleTag({content: 'body{height:auto!important;overflow:visible!important}main.поле-екрана{height:auto!important;overflow:visible!important;max-height:none!important}.пз-смуга{position:static!important}'});
    await с.screenshot({path: ТЕКА + '/' + ім + '.png', fullPage: true}); console.log('знімок', ім); };
  const тексти = [];
  for (const [крок, корінь, пр, номер] of [['nutrition', '#гж-корінь', 'гж', '07'], ['tillage', '#го-корінь', 'го', '13']]) {
    // Крок — пункт лівого меню (`data-пл-крок`) або кнопка атласу (`data-action="go"`).
    await с.evaluate(к => { const б = document.querySelector('[data-пл-крок="' + к + '"]') || document.querySelector('[data-action="go"][data-arg="' + к + '"]'); б && б.click(); }, крок);
    await с.waitForSelector(корінь + ' .мт-картки', {timeout: 900000});
    await с.waitForTimeout(1500);
    const назва = крок === 'nutrition' ? 'живлення' : 'обробіток';
    await знімок(номер + '_' + назва + '_група');
    тексти.push(await с.evaluate(к => document.querySelector(к).innerText, корінь));
    // Поле з рішенням (не «не оцінено»): перше, у рядку якого є грн / га.
    await с.evaluate(([к, п]) => { const р = [...document.querySelectorAll(к + ' tr[data-' + п + '="поле"]')].find(х => /грн \/ га/.test(х.innerText)); р && р.click(); }, [корінь, пр]);
    await с.waitForSelector(корінь + ' .гж-програми', {timeout: 60000});
    await с.waitForTimeout(крок === 'nutrition' ? 4000 : 500);   // розрахунок поля зі слідом — маршрут поля
    if (крок === 'nutrition') await с.click(корінь + ' tr[data-гж="слід"][data-гж-арг="N"]').catch(() => {});
    await знімок(String(Number(номер) + 1).padStart(2, '0') + '_' + назва + '_поле');
    тексти.push(await с.evaluate(к => document.querySelector(к).innerText, корінь));
    await с.click(корінь + ' .пз-заголовок [data-' + пр + '="вид"]');
    await с.waitForSelector(корінь + ' .гж-стовпець', {timeout: 60000});
    await знімок(String(Number(номер) + 2).padStart(2, '0') + '_' + назва + '_порівняння');
    тексти.push(await с.evaluate(к => document.querySelector(к).innerText, корінь));
  }
  console.log('undefined/NaN на екранах:', тексти.some(т => /undefined|NaN/.test(т)));
  console.log('помилки сторінки:', JSON.stringify(помилки));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
