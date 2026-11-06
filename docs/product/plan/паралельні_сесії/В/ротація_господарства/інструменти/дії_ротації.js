// Дії екрана ротації на копії FF_В112: палітра → клітинка, «Зберегти варіант», «Обрати як основу» з причиною.
const {chromium} = require('playwright');
(async () => {
  const б = await chromium.launch({executablePath: 'C:/Program Files/Google/Chrome/Application/chrome.exe'});
  const с = await б.newPage({viewport: {width: 1440, height: 900}});
  const помилки = []; с.on('pageerror', е => помилки.push(String(е)));
  await с.goto('http://127.0.0.1:8773/#' + encodeURIComponent('Агроінвест') + '/' + encodeURIComponent('планування'));
  await с.waitForSelector('.пл-атлас', {timeout: 120000});
  await с.evaluate(() => document.querySelector('.пл-атлас [data-action="go"][data-arg="rotation"]').click());
  await с.waitForSelector('.рг-сценарій', {timeout: 300000});
  const вихід = {};
  // Палітра: обрати «Гречка» й поставити в клітинку 2028 першого поля таблиці.
  const клітинка = await с.$eval('.рг-план-клітинка[data-рг-клітинка$="|2028"]', е => е.getAttribute('data-рг-клітинка'));
  вихід.клітинка_до = await с.$eval(`[data-рг-клітинка="${клітинка}"] .рг-плитка`, е => е.textContent);
  await с.click('[data-рг-чіп="Гречка"]');
  await с.click(`[data-рг-клітинка="${клітинка}"]`);
  await с.waitForFunction(к => { const е = document.querySelector(`[data-рг-клітинка="${к}"] .рг-плитка`); return е && е.textContent === 'ГЧ' && е.classList.contains('задано'); }, клітинка, {timeout: 300000});
  вихід.клітинка_після = 'ГЧ · задано консультантом';
  вихід.тег_змінено = await с.$eval('.рг-сценарій.on', е => е.textContent.includes('змінено 1'));
  await с.click('[data-рг="зберегти"]');
  await с.waitForTimeout(500);
  вихід.збережено = await с.$eval('.рг-сценарій.on', е => е.textContent.includes('збережено'));
  await с.click('.рг-низ [data-рг-основа]');
  await с.waitForSelector('#рг-основа textarea');
  await с.fill('#рг-основа textarea', 'Перевірка на ізольованій копії: без високих ризиків, гречка на одному полі 2028');
  await с.click('#рг-основа button[type="submit"]');
  await с.waitForTimeout(2500);
  вихід.основа = await с.$eval('.рг-сценарій.on', е => е.textContent.includes('основа'));
  вихід.помилки = помилки;
  console.log(JSON.stringify(вихід));
  await б.close();
})().catch(е => { console.error(е); process.exit(1); });
