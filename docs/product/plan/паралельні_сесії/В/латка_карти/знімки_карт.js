// Знімки «Карти проблем» і «Карти рішень» на ізольованій копії FF_В2 (порт 8773), 1440 завширшки, на всю довжину.
// NODE_PATH=<playwright/node_modules> node знімки_карт.js <тека> [лише_перший]   (знімки з назвами полів — лише в робота/)
// Поля обираються за станом (перший рядок таблиці — найгірший стан; останній — «не оцінено»), без кодів полів.
const {chromium} = require('playwright');
const fs = require('fs');
const ТЕКА = process.argv[2];
const ЛИШЕ_ПЕРШИЙ = process.argv[3] === '1';
const АДРЕСА = 'http://127.0.0.1:8773/';
const ГОСП = 'Агроінвест';
(async () => {
  fs.mkdirSync(ТЕКА, {recursive: true});
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = [];
  с.on('pageerror', е => помилки.push(String(е)));
  с.on('console', м => { if (м.type() === 'error') помилки.push(м.text()); });
  await с.goto(АДРЕСА + '#' + encodeURIComponent(ГОСП) + '/' + encodeURIComponent('аналітика') + '/' + encodeURIComponent('карти'));
  await с.waitForSelector('.кп .кп-карта', {timeout: 900000});
  const тиснути = async (дія, арг) => { await с.evaluate(([д, а]) => { const к = [...document.querySelectorAll('.кп [data-кп]')].find(х => х.getAttribute('data-кп') === д && (а == null || х.getAttribute('data-кп-арг') === а)); if (!к) throw new Error('немає ' + д + ' ' + а); к.dispatchEvent(new MouseEvent('click', {bubbles: true})); }, [дія, арг]); await с.waitForTimeout(400); };
  const рядок = async (котрий) => { await с.evaluate(к => { const рр = [...document.querySelectorAll('.кп-таблиця tr[data-кп="поле"]')].filter(х => х.getAttribute('data-кп') === 'поле'); const р = к === 'останній' ? рр[рр.length - 1] : рр[к || 0]; р.dispatchEvent(new MouseEvent('click', {bubbles: true})); }, котрий); await с.waitForTimeout(400); };
  // Межі зон приходять окремим запитом картки поля: чекаємо полотно зон, «меж немає» або «аналізу немає».
  const зони = () => с.waitForFunction(() => document.querySelector('.кп-зони-карта') || /Меж зон у протоколі немає|Аналізу ґрунту немає/.test((document.querySelector('.кп-зони') || {}).innerText || ''), null, {timeout: 180000});
  const знімок = async ім => { await с.waitForTimeout(1200);
    await с.addStyleTag({content: 'body{height:auto!important;overflow:visible!important}main.поле-екрана{height:auto!important;overflow:visible!important;max-height:none!important}'});
    await с.screenshot({path: ТЕКА + '/' + ім + '.png', fullPage: true}); console.log('знімок', ім); };
  await знімок('01_проблеми_усі_напрями_поля_плану');
  if (!ЛИШЕ_ПЕРШИЙ) {
    await тиснути('напрям', 'живлення'); await рядок(0);
    await зони();
    await знімок('02_проблеми_живлення_поле_зони');
    await рядок('останній'); await знімок('03_проблеми_живлення_не_оцінено');
    await тиснути('напрям', 'ротація'); await рядок(0); await знімок('04_проблеми_ротація_поле');
    await тиснути('напрям', 'захист'); await знімок('05_проблеми_захист');
    await тиснути('напрям', 'усі'); await тиснути('обсяг', 'усі'); await рядок('останній'); await знімок('06_проблеми_усі_поля_без_контуру');
    await тиснути('обсяг', 'план'); await тиснути('подання', 'супутник'); await с.waitForTimeout(4000); await знімок('07_проблеми_супутник');
    await тиснути('подання', 'схема');
    await тиснути('вид', 'рішення'); await тиснути('комплект', '1');
    await с.waitForSelector('.кп .кп-карта', {timeout: 300000});
    await знімок('08_рішення_комплект_Б_усі_напрями');
    await тиснути('напрям', 'живлення');
    await с.evaluate(() => { const р = [...document.querySelectorAll('.кп-таблиця tr[data-кп="поле"]')].find(х => !/не в комплекті/.test(х.innerText)); if (р) р.dispatchEvent(new MouseEvent('click', {bubbles: true})); });
    await зони();
    await знімок('09_рішення_комплект_Б_живлення_поле');
    await тиснути('напрям', 'сівба');
    await с.evaluate(() => { const р = [...document.querySelectorAll('.кп-таблиця tr[data-кп="поле"]')].find(х => !/не в комплекті/.test(х.innerText)); if (р) р.dispatchEvent(new MouseEvent('click', {bubbles: true})); });
    await знімок('10_рішення_комплект_Б_сівба_поле');
    await тиснути('комплект', '0'); await с.waitForSelector('.кп .кп-карта', {timeout: 300000}); await знімок('11_рішення_комплект_А');
  }
  const текст = await с.evaluate(() => document.querySelector('.кп').innerText);
  console.log('undefined/NaN на екрані:', /undefined|NaN|\[object/.test(текст));
  console.log('помилки сторінки:', JSON.stringify(помилки));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
