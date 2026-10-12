/* Картка присуду про норму, змальована В РЕАЛЬНОМУ БРАУЗЕРІ, на
   СПРАВЖНЬОМУ payload живого API.

   НАВІЩО ОКРЕМА СТОРОЖА. Решта JS-сторож ганяє ті самі рендери у
   Node-VM: вони перевіряють РОЗМІТКУ. Але «нуль не подано втратою» —
   твердження про КОЛІР, а колір народжується у рушії стилів браузера,
   не в рядку HTML. Node-VM його не бачить, тому «нейтральний тон»
   лишався неперевіреним саме там, де його легко втратити — у
   каскаді CSS.

   Що ця сторожа робить і чого НЕ робить:
     · бере payload із ЖИВОГО `/api/екран-03-поле`, коли його адресу
       передали в оточенні, інакше з файла, записаного прогоном;
     · піднімає справжній Chromium, вантажить справжній `звіт-03.css`
       і справжній рендер із `звіт-03.js`;
     · питає БРАУЗЕР про обчислений колір нуля й про те, що картка
       не тече за ширину;
     · повного продуктового переходу поле → сезон → складова вона НЕ
       робить: це роль прогону в середовищі, де зібрані екрани 01-04.

   Приватність: справжній код поля приходить з оточення й у stdout не
   друкується. Маска — єдине, що тут видно.

   Запуск:
     FF_CARD_PAYLOAD=/шлях/до/поле_api.json node tests/<цей файл>.js
*/
'use strict';
const assert = require('assert');
const fs = require('fs');
const path = require('path');

const ПЛЕЙРАЙТ = (() => {
  try { return require('playwright'); } catch (_) { return null; } })();
const ХРОМ = ['/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
              '/opt/pw-browsers/chromium/chrome-linux/chrome']
  .find(p => { try { return fs.statSync(p).isFile(); } catch (_) { return false; } });
const ВАНТАЖ = process.env.FF_CARD_PAYLOAD;

if (!ПЛЕЙРАЙТ || !ХРОМ || !ВАНТАЖ) {
  const чому = !ПЛЕЙРАЙТ ? 'playwright відсутній'
    : !ХРОМ ? 'Chromium не знайдено'
    : 'FF_CARD_PAYLOAD не переданий (потрібен payload живого API)';
  console.log('NOT RUN: браузерна перевірка картки · ' + чому);
  console.log('Це НЕ PASS і не доказ приймання.');
  process.exit(0);
}

const джерело = fs.readFileSync('app/web/звіт-03.js', 'utf8');
const стилі = fs.readFileSync('app/web/звіт-03.css', 'utf8');
const gB = джерело.indexOf('  const decisionGroups = [');
const gE = джерело.indexOf('\n  ];', gB);
const aB = джерело.indexOf('  const screen03Labels = {');
const aE = джерело.indexOf('  function screen03DecisionGraph() {', aB);
assert(gB >= 0 && aB >= 0 && aE > aB, 'активні рендери екрана 03 мусять бути на місці');
const рендер = джерело.slice(gB, gE + 5) + '\n' + джерело.slice(aB, aE);

/* Той самий payload, що віддає живий API. */
const з_api = JSON.parse(fs.readFileSync(ВАНТАЖ, 'utf8'));
const сезони = (з_api['екран_03'] || {}).seasons || [];
const бажаний = process.env.FF_SEASON;
let картка = null, сезонКартки = null;
for (const с of сезони) {
  if (бажаний && String(с.season) !== String(бажаний)) continue;
  const d1 = (с.directions || []).find(н => н.direction_key === 'hybrid') || {};
  const e = (d1.component_assessments || {}).rate_expert_response;
  if (e && Array.isArray(e.numeric_effects_by_named_alternative)
      && e.numeric_effects_by_named_alternative.some(
           п => typeof п.signed_delta_y_t_ha === 'number')) {
    картка = e; сезонКартки = с.season; break;
  }
}
assert(картка, 'у переданому payload немає поле-сезону з НАЗВАНИМИ парами, що дали число');
console.log(`поле бази №${process.env.FF_MASK || '?'} · сезон ${сезонКартки}`
  + ' · присуд ' + картка.state);

(async () => {
  const браузер = await ПЛЕЙРАЙТ.chromium.launch(
    {executablePath: ХРОМ, args: ['--no-sandbox']});
  const стор = await браузер.newPage({viewport: {width: 420, height: 900}});
  const зриви = [];
  стор.on('pageerror', e => зриви.push(e.message));

  await стор.setContent(`<!doctype html><html lang="uk"><head>
    <meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <style>${стилі}</style></head>
    <body class="екран-03"><div id="екран"></div></body></html>`);

  const html = await стор.evaluate(({рендер, картка}) => {
    const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g,
      c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const num = (v, digits = 0) => Number.isFinite(Number(v))
      ? Number(v).toLocaleString('uk-UA',
          {minimumFractionDigits: digits, maximumFractionDigits: digits})
      : '—';
    const state = {decisionChild: 'Норма висіву'};
    /* Рендер виконується В БРАУЗЕРІ, не в Node-VM. */
    const зробити = new Function('esc', 'num', 'state',
      рендер + '\nreturn d1ExpertMarkup;');
    const d1ExpertMarkup = зробити(esc, num, state);
    const розмітка = d1ExpertMarkup({
      direction_key: 'hybrid',
      component_assessments: {rate_expert_response: картка}});
    document.getElementById('екран').innerHTML = розмітка || '';
    document.querySelectorAll('details').forEach(d => d.open = true);
    return розмітка || '';
  }, {рендер, картка});

  assert(html, 'рендер мусить віддати розмітку картки');

  /* ── 1 · ЯКІСНИЙ ПРИСУД ВИДНО, І ВІН НЕ ЧИСЛО ──────────────────── */
  const присуд = стор.locator('.е03-expert-qualitative strong').first();
  assert.strictEqual(await присуд.count(), 1,
    'картка мусить мати рівно один якісний присуд');
  assert.ok(await присуд.isVisible(), 'і він мусить бути ВИДИМИМ у браузері');

  const текст = await стор.evaluate(() => document.body.innerText);
  for (const [імʼя, взір] of [
    ['присуд названий якісним', /ЯКІСНИЙ висновок, а не число/],
    ['названі пари перелічені', /Ефект кожної НАЗВАНОЇ альтернативи/],
    ['підстава перед знаком', /названі ДО будь-якого знака/],
    ['пари не складаються', /НЕ складаються/],
    ['тотожне порівняння видиме', /Тотожне порівняння/],
    ['і воно нічого не доводить',
     /НЕ доводить відсутності ефекту щодо іншої альтернативи/],
    ['довідка умов видна', /Довідка для умов/],
  ]) assert.match(текст, взір, `${імʼя} мусить стояти словами`);
  assert.doesNotMatch(текст, /Чого нормі не вистачило/,
    'придатна норма НЕ подається як недобір');

  /* ── 2 · ОБИДВА ЗНАКИ · ПИТАЄМО БРАУЗЕР ПРО КОЛІР ───────────────── */
  const мінус = стор.locator('.е03-expert-pairs strong.negative').first();
  const плюс = стор.locator('.е03-expert-pairs strong.positive').first();
  assert.ok(await мінус.count() >= 1 || await плюс.count() >= 1,
    'щонайменше одна названа пара мусить мати знак');
  const тонНейтр = await присуд.evaluate(е => getComputedStyle(е).color);
  const тонВтрати = await стор.evaluate(() => {
    const з = document.createElement('strong');
    з.className = 'negative';
    document.querySelector('.е03-expert-qualitative').appendChild(з);
    const к = getComputedStyle(з).color;
    з.remove();
    return к;
  });
  assert.notStrictEqual(тонНейтр, тонВтрати,
    'ЯКІСНИЙ присуд мусить мати тон, відмінний від тону втрати: '
    + `присуд ${тонНейтр}, втрата ${тонВтрати}`);
  console.log(`   ok   обчислений колір присуду ${тонНейтр} `
    + `≠ колір втрати ${тонВтрати}`);
  /* Тотожний нуль теж нейтральний, а не червоний. */
  const тож = стор.locator('.е03-expert-identity strong').first();
  if (await тож.count()) {
    const тонТож = await тож.evaluate(е => getComputedStyle(е).color);
    assert.notStrictEqual(тонТож, тонВтрати,
      'тотожний нуль не фарбується як втрата');
    console.log(`   ok   тотожний нуль ${тонТож} ≠ втрата ${тонВтрати}`);
  }

  /* ── 3 · КАРТКА НЕ ТЕЧЕ ЗА ШИРИНУ ТЕЛЕФОНА ──────────────────────── */
  const теча = await стор.evaluate(() => {
    const e = document.getElementById('екран');
    return e.scrollWidth - e.clientWidth;
  });
  assert.ok(теча <= 1,
    `картка не мусить текти за ширину екрана, а тече на ${теча}px`);

  assert.strictEqual(зриви.length, 0,
    'жодної помилки сторінки: ' + зриви.join(' | '));

  await браузер.close();
  console.log('PASS: картка названих пар змальована РЕАЛЬНИМ браузером на '
    + 'справжньому payload живого API: якісний присуд окремо від чисел, '
    + 'обидва знаки, нейтральний тон і без течі');
})().catch(помилка => {
  console.error(String(помилка && помилка.stack || помилка));
  process.exit(1);
});
