/* ПОВНИЙ ПРОДУКТОВИЙ ПРОХІД Screen 03 живою сторінкою, справжніми
   обробниками подій: поле → інше поле → сезон → чотири вкладки →
   складова, і звірка показаного з відповіддю API для ТОГО САМОГО
   вибраного контексту.

   ЧОМУ ЦЕЙ ФАЙЛ З'ЯВИВСЯ. Сторожа, яка звалась «активним проходом»,
   насправді створювала сторінку через `setContent`, сама задавала
   масив чотирьох вкладок, читала сезони з payload і вставляла картку
   витягнутими функціями розмітки. Переходів користувача в ній не було
   ЖОДНОГО. Вона лишилась корисною компонентною пробою під власною
   назвою (`check_screen03_component_card_probe.js`), а повний прохід —
   тут.

   ЩО ТУТ СПРАВЖНЄ, І ЩО НАЗВАНО СИНТЕТИЧНИМ. Сервер справжній,
   сторінка `звіт.html` справжня, `звіт.js` і `звіт-03.js` справжні,
   кліки йдуть у власну делегацію подій екрана, а відповідь
   `/api/екран-03-поле` — справжня, від того самого продюсера, що
   живить продукт.

   Синтетична рівно одна річ, і вона оголошена: ОБОЛОНКА списку полів.
   `/api/звіт-дані` у хмарі віддає `є: false`, бо збірка звіту потребує
   ПРИВАТНОГО виходу конвеєра (`screen_01.json`, `типи_полів.json`,
   профілі полів і решта), якого в хмарі немає й вигадувати який
   заборонено. Тому перехоплюються РІВНО два запити оболонки —
   `звіт-дані` і `звіт-профіль` — а контракт версій береться зі
   СПРАВЖНЬОЇ відповіді сервера, не вигадується. Поля в оболонці
   названі МАСКОВАНИМИ позиціями реєстру («поле бази №N»), які
   продуктовий резолвер приймає сам: справжніх кодів поля в цьому
   прогоні немає ні в запитах, ні в stdout.

   Чого цей прохід НЕ доводить: що приватна збірка звіту сходиться.
   Вона перевіряється на Windows, де конвеєр є, і там оболонка
   справжня. Це сказано прямо, а не замовчано.

   Запуск:
     FF_WALK_BASE=http://127.0.0.1:8791 FF_WALK_FARM=<ключ> \
       node tests/check_screen03_product_walk.js
*/
'use strict';
const assert = require('assert');
const fs = require('fs');

const ПЛЕЙРАЙТ = (() => {
  try { return require('playwright'); } catch (_) { return null; } })();
const ХРОМ = [process.env.FF_CHROME,
              ПЛЕЙРАЙТ && ПЛЕЙРАЙТ.chromium.executablePath(),
              '/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
              '/opt/pw-browsers/chromium/chrome-linux/chrome']
  .find(p => { try { return fs.statSync(p).isFile(); } catch (_) { return false; } });
const БАЗА = process.env.FF_WALK_BASE;
const ГОСП = process.env.FF_WALK_FARM;

if (!ПЛЕЙРАЙТ || !ХРОМ || !БАЗА || !ГОСП) {
  console.log('NOT RUN: продуктовий прохід Screen 03 · '
    + (!ПЛЕЙРАЙТ ? 'playwright відсутній'
       : !ХРОМ ? 'Chromium не знайдено'
       : !БАЗА ? 'FF_WALK_BASE не переданий (потрібен ЗАПУЩЕНИЙ сервер продукту)'
       : 'FF_WALK_FARM не переданий (ключ господарства в картотеці)'));
  console.log('Залежність названа: прохід потребує живого сервера продукту '
    + 'і картотеки господарства. Це НЕ PASS і не доказ приймання.');
  process.exit(process.env.FF_BROWSER_REQUIRED === '1' ? 1 : 0);
}

const api = шлях => `${БАЗА}/api/${encodeURIComponent(шлях)}`;
const з_господарством = (шлях, ще = {}) =>
  `${api(шлях)}?${new URLSearchParams(Object.assign({господарство: ГОСП}, ще))}`;

/* Маска, а не код. Продуктовий резолвер приймає `поле бази №N` як
   повноцінний вхід, тому справжній код поля в цьому прогоні не
   з'являється взагалі. */
const маска = н => `поле бази №${н}`;

(async () => {
  /* ── 0 · ЩО САМЕ ШУКАТИ · ВИРІШУЮТЬ ДАНІ, А НЕ ЦЕЙ ФАЙЛ ─────────
     Прохід не зашиває ні поля, ні сезону: він питає продуктовий API і
     бере ПЕРШЕ поле-сезон кожного потрібного роду. Якщо такого немає,
     відповідна перевірка прямо каже, що роду в даних немає, замість
     вдавати успіх на вигаданому. */
  const зведення = await (await fetch(з_господарством('екран-03-зведення'))).json();
  /* Немає когорти — немає проходу, і це NOT RUN, а не провал: прогін без
     приватних даних господарства не має чого обходити. Відмову названо
     тим станом, який віддав сам продукт. */
  if (!зведення['є']) {
    console.log('NOT RUN: продуктовий прохід Screen 03 · сервер відповів '
      + 'без когорти: ' + String(зведення['стан'] || зведення['чому']
        || JSON.stringify(зведення).slice(0, 120)));
    console.log('Залежність названа: картотека господарства з приватними '
      + 'даними. Це НЕ PASS і не доказ приймання.');
    process.exit(process.env.FF_BROWSER_REQUIRED === '1' ? 1 : 0);
  }
  const полів = ((зведення['зведення'] || {}).coverage || {}).registry_fields
    || (зведення['зведення'] || {}).registry_fields
    || 133;
  assert(полів >= 1, 'у реєстрі мусить бути хоч одне поле');

  const шукане = {пари: null, v2: null, мтн: null, число: null};
  const культури_проходу = new Map();
  const кеш = new Map();
  const вантаж = async н => {
    if (кеш.has(н)) return кеш.get(н);
    const в = await (await fetch(з_господарством('екран-03-поле',
      {поле: маска(н)}))).json();
    кеш.set(н, в);
    return в;
  };
  for (let н = 1; н <= полів; н += 1) {
    const в = await вантаж(н);
    if (!в['є']) continue;
    for (const с of (в['екран_03'] || {}).seasons || []) {
      const d1 = (с.directions || []).find(x => x.direction_key === 'hybrid') || {};
      const ск = d1.component_assessments || {};
      if (ск.product_scope?.version === 'D1_RATE_RELEASE_DEC_049'
          && !культури_проходу.has(с.crop))
        культури_проходу.set(с.crop, {н, season: с.season, crop: с.crop});
      const r = ск.rate_expert_response || {};
      const клітини = ск.rate_bipolar_2x2 || {};
      if (!шукане.число && ['past', 'future'].some(pole =>
          Object.values(клітини[pole] || {}).some(cell => typeof cell.signed_t_ha === 'number')))
        шукане.число = {н, season: с.season, crop: с.crop, rate: r};
      if (!шукане.пари && Array.isArray(r.numeric_effects_by_named_alternative))
        шукане.пари = {н, season: с.season, crop: с.crop, rate: r};
      if (!шукане.мтн && (r.modelled_tsw_scenario || {}).assumed_tsw_g)
        шукане.мтн = {н, season: с.season, crop: с.crop, rate: r};
      /* Погоджений пакет v2 — ІНША форма відгуку норми: смуга й відсоток,
         а не крива з названими парами. Прохід мусить вести живий екран по
         тій формі, яку метод віддає СЬОГОДНІ, інакше він перевіряє
         вчорашній продукт. */
      if (!шукане.v2 && r.module_version === 'rate-expert-response/owner-v2'
          && r.suitability
          && r.suitability !== 'SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON')
        шукане.v2 = {н, season: с.season, crop: с.crop, rate: r};
    }
    if (шукане.пари && шукане.v2 && шукане.мтн && шукане.число
        && культури_проходу.size === 8) break;
  }
  /* Ціль проходу — будь-який ОЦІНЮВАНИЙ відгук норми: старі названі пари
     або розвʼязана клітинка v2. Немає ні того, ні того — це NOT RUN із
     названою залежністю, а не провал і не вдаваний успіх. */
  const форма = шукане.число ? 'числова клітина норми'
    : шукане.пари ? 'названі пари (шар кривої)'
    : шукане.v2 ? 'розвʼязана клітинка пакета v2' : null;
  шукане.пари = шукане.число || шукане.пари || шукане.v2;
  if (!шукане.пари) {
    console.log('NOT RUN: продуктовий прохід Screen 03 · у цих даних немає '
      + 'жодного оцінюваного відгуку норми — ні названих пар, ні '
      + 'розвʼязаної клітинки v2.');
    console.log('Залежність названа: поле-сезон, якому метод норми дає '
      + 'присуд. Це НЕ PASS і не доказ приймання.');
    process.exit(process.env.FF_BROWSER_REQUIRED === '1' ? 1 : 0);
  }
  console.log('0 · форма відгуку норми, якою ведеться прохід: %s', форма);
  console.log('0 · знайдено в даних: ціль — поле бази №%d, сезон %s; '
    + 'сценарій М1000 — %s; числова клітина — %s',
    шукане.пари.н, шукане.пари.season,
    шукане.мтн ? `поле бази №${шукане.мтн.н}, сезон ${шукане.мтн.season}`
      : 'у цих даних немає',
    шукане.число ? `поле бази №${шукане.число.н}, сезон ${шукане.число.season}`
      : 'у цих даних немає');

  /* ── ОБОЛОНКА · СИНТЕТИЧНА Й НАЗВАНА ТАКОЮ ──────────────────────── */
  const справжня_оболонка = await (await fetch(з_господарством('звіт-дані'))).json();
  const поля = [];
  for (let н = 1; н <= полів; н += 1)
    поля.push({id: маска(н), н: String(н), га: 100 + н, тип: 'СВ',
               масив: 'СИНТЕТИЧНА оболонка проходу', з_оцінкою: 1,
               врожайність_є: true});
  const оболонка = Object.assign({}, справжня_оболонка, {
    'є': true,
    екрани: Object.assign({}, справжня_оболонка.екрани || {}, {
      '04': {поля, вхід_03: {поля_продукту: полів,
                             поля_з_історією_врожайності: полів,
                             ядро_індексу_й_типу: полів}},
    }),
  });

  const браузер = await ПЛЕЙРАЙТ.chromium.launch(
    {executablePath: ХРОМ, args: ['--no-sandbox']});
  const стор = await браузер.newPage({viewport: {width: 1400, height: 1400}});
  const зриви = [];
  стор.on('pageerror', e => зриви.push(e.message));
  /* Запити D1 НЕ перехоплюються: вони йдуть у справжній сервер. */
  const d1_запити = [];
  стор.on('request', r => {
    const u = decodeURIComponent(r.url());
    if (u.includes('екран-03-поле')) d1_запити.push(u);
  });
  const перехоплено = [];
  await стор.route(u => {
    const ш = decodeURIComponent(u.pathname);
    return ш.endsWith('звіт-дані') || ш.endsWith('звіт-профіль');
  }, маршрут => {
    const ш = decodeURIComponent(new URL(маршрут.request().url()).pathname);
    перехоплено.push(ш.split('/').pop());
    if (ш.endsWith('звіт-дані'))
      return маршрут.fulfill({status: 200,
        contentType: 'application/json; charset=utf-8',
        body: JSON.stringify(оболонка)});
    const ід = decodeURIComponent(
      new URL(маршрут.request().url()).searchParams.get('поле') || '');
    return маршрут.fulfill({status: 200,
      contentType: 'application/json; charset=utf-8',
      body: JSON.stringify({'є': true, поле: ід,
        профіль: {покриття: {виміряно: 0, з: 0},
                  _це: 'СИНТЕТИЧНИЙ профіль оболонки проходу'}})});
  });

  /* ── 1 · СПРАВЖНЯ СТОРІНКА ЗВІТУ ────────────────────────────────── */
  await стор.goto(`${БАЗА}/web/${encodeURIComponent('звіт.html')}`
    + `?${new URLSearchParams({господарство: ГОСП})}#03`,
    {waitUntil: 'networkidle'});
  await стор.waitForTimeout(1200);
  /* Який екран активний, читаємо З САМОЇ СТОРІНКИ: `С` живе в області
     модуля й глобальною властивістю не стає, тому `window.С` тут завжди
     був би `undefined` — і перевірка вийшла б порожньою. */
  const екран = await стор.evaluate(() => ({
    key: ((document.querySelector('main.екран') || {}).className || '')
      .split(/\s+/).filter(c => c.startsWith('екран-'))
      .map(c => c.slice('екран-'.length))[0] || null,
    fields: document.querySelectorAll('[data-f03-field]').length,
    tabs: Array.from(document.querySelectorAll('[data-f03-tab]'))
      .map(x => x.getAttribute('data-f03-tab')),
  }));
  assert.strictEqual(екран.key, '03', 'сторінка мусить стояти на екрані 03');
  assert(екран.fields >= 1, 'перелік полів мусить змалюватись');
  /* Вкладки читаються З СТОРІНКИ, а не задаються цим файлом. */
  assert.deepStrictEqual(екран.tabs.slice(0, 4),
    ['nature', 'practice', 'factors', 'money'],
    'чотири робочі вкладки мусять бути на самій сторінці');
  console.log('1 · сторінка звіту відкрита, екран 03, кнопок полів: %d, '
    + 'вкладки зі сторінки: %s', екран.fields, екран.tabs.join(' → '));

  /* ── 2 · ВИБІР ПОЛЯ, ПЕРЕХІД НА ІНШЕ, ЗМІНА КОНТЕКСТУ ───────────── */
  const openEvidence = async () => {
    // The final workspace deliberately keeps methods and archives collapsed.
    // Exercise their native disclosure controls before inspecting old contracts.
    for(let i=0;i<80;i++) {
      const summaries=стор.locator('[data-screen03-new] details:not([open]) > summary:visible');
      if(!await summaries.count())break;
      await summaries.first().click();
    }
  };
  const клік = async (сел, пауза = 900) => {
    await openEvidence();
    await стор.click(сел);
    await стор.waitForTimeout(пауза);
    await openEvidence();
  };
  const заголовок = () => стор.evaluate(() =>
    (document.querySelector('.е03-field-head h2') || {}).innerText || '');
  await клік(`[data-f03-field="${маска(шукане.пари.н)}"]`, 1500);
  const перший = await заголовок();
  const інший = шукане.пари.н === 1 ? 2 : 1;
  await клік(`[data-f03-field="${маска(інший)}"]`, 1500);
  const другий = await заголовок();
  assert.notStrictEqual(перший, другий,
    'перехід на інше поле мусить змінити контекст картки');
  await клік(`[data-f03-field="${маска(шукане.пари.н)}"]`, 1500);
  assert.strictEqual(await заголовок(), перший,
    'повернення на перше поле мусить відновити його контекст');
  console.log('2 · поле → інше поле → назад: контекст змінювався і '
    + 'відновився');

  /* ── 3 · ЧОТИРИ ВКЛАДКИ · КЛІКАМИ, НЕ СПИСКОМ ───────────────────── */
  const обрана = () => стор.evaluate(() => {
    const b = document.querySelector('[data-f03-tab][aria-selected="true"]');
    return {tab: b && b.getAttribute('data-f03-tab'),
            len: ((document.querySelector('.е03-new-focus,.е03-tab-body') || {}).innerText
                  || '').length};
  });
  const тіла = {};
  for (const т of екран.tabs.slice(0, 4)) {
    await клік(`[data-f03-tab="${т}"]`, 700);
    const с = await обрана();
    assert.strictEqual(с.tab, т, `вкладка ${т} мусить стати обраною кліком`);
    assert(с.len > 0, `вкладка ${т} мусить мати непорожнє тіло`);
    тіла[т] = с.len;
  }
  assert(new Set(Object.values(тіла)).size > 1,
    'різні вкладки мусять показувати РІЗНЕ, інакше перехід нічого не змінює');
  console.log('3 · чотири вкладки проклікані, довжини тіл: %s',
    JSON.stringify(тіла));

  /* ── 4 · СЕЗОН · ПЕРЕМИКАЄТЬСЯ КНОПКОЮ ПРОДУКТУ ─────────────────── */
  await клік('[data-f03-tab="money"]', 800);
  const сезони = await стор.$$('.е03-season-picker [data-f03-event]');
  assert(сезони.length >= 1, 'виробничі події мусять бути кнопками на сторінці');
  const обраний_сезон = () => стор.evaluate(() => {
    const b = document.querySelector('.е03-season-picker [data-f03-event][aria-pressed="true"]');
    return b && b.getAttribute('data-f03-event');
  });
  const сезон_1 = await обраний_сезон();
  if (сезони.length > 1) {
    const кнопки = await стор.$$('.е03-season-picker [data-f03-event]');
    const цільова = (await Promise.all(кнопки.map(async k =>
      [k, await k.getAttribute('data-f03-event')])))
      .find(([, v]) => v !== сезон_1);
    if (цільова) {
      await цільова[0].click();
      await стор.waitForTimeout(900);
      assert.notStrictEqual(await обраний_сезон(), сезон_1,
        'клік по сезону мусить перемкнути вибраний сезон');
      console.log('4 · спільну виробничу подію перемкнено; вибір підтверджено');
    }
  } else {
    console.log('4 · у цього поля один сезон — перемикати нема що, і це '
      + 'сказано, а не видано за успіх');
  }
  /* Повертаємось на сезон із названими парами. */
  const на_сезон = async (поле_н, season, crop) => {
    await клік(`[data-f03-field="${маска(поле_н)}"]`, 1500);
    await клік('[data-f03-tab="money"]', 700);
    const payload = (await вантаж(поле_н))['екран_03'];
    const bindings = (payload.event_bindings || []).filter(b =>
      b.season_index != null
      && String(b.event.harvest_season) === String(season)
      && b.event.crop === crop);
    assert.strictEqual(bindings.length, 1,
      'поле/сезон/культура повинні мати одну однозначну привʼязку події до D1');
    const binding = bindings[0];
    const boundSeason = payload.seasons[binding.season_index];
    assert.strictEqual(String(boundSeason.season), String(season));
    assert.strictEqual(boundSeason.crop, crop);
    const кнопки = await стор.$$('.е03-season-picker [data-f03-event]');
    for (const k of кнопки)
      if (await k.getAttribute('data-f03-event') === binding.event.production_event_id) {
        await k.click();
        await стор.waitForFunction(id=>{
          const selected=document.querySelector('.е03-season-picker [data-f03-event][aria-pressed="true"]');
          return selected?.getAttribute('data-f03-event')===id
            && new URL(location.href).searchParams.get('подія')===id;
        },binding.event.production_event_id,{timeout:15000});
        assert.strictEqual(await обраний_сезон(), binding.event.production_event_id);
        assert.strictEqual(new URL(стор.url()).searchParams.get('подія'),
          binding.event.production_event_id, 'URL має зберігати саме вибрану подію');
        return true;
      }
    return false;
  };
  assert(await на_сезон(шукане.пари.н, шукане.пари.season, шукане.пари.crop),
    'сезон із названими парами мусить бути серед кнопок сезонів');

  /* DEC-049: поточна D1 відкриває норму одразу, генотип відкладений.
     Перевіряємо саме видимі клітини й дані того самого поля/сезону/культури. */
  await клік('[data-f03-group="hybrid"]', 800);
  const зріз = async () => { await openEvidence(); return стор.evaluate(() => {
    const root = document.querySelector('.е03-direction-detail');
    return {
      текст: root ? root.innerText : '',
      title: (root?.querySelector('h3') || {}).innerText || '',
      geno: document.querySelectorAll('.е03-geno-2x2').length,
      genotypeChip: document.querySelectorAll('[data-f03-child="Гібрид / сорт"]').length,
      rate: document.querySelectorAll('.е03-rate-2x2').length,
      cells: Array.from(document.querySelectorAll('.е03-rate-cell')).map(c => ({
        label: c.querySelector('span')?.innerText || '', text: c.innerText,
      })),
      poles: Array.from(document.querySelectorAll('.е03-rate-pole h5')).map(x => x.innerText),
      tsw: document.querySelectorAll('.е03-tsw').length,
      refkind: document.querySelector('.е03-expert-refkind')?.innerText || '',
      noref: document.querySelector('.е03-expert-noref')?.innerText || '',
    };
  }); };
  const норма = await зріз();
  assert.strictEqual(норма.title, 'Норма висіву');
  assert.strictEqual(норма.geno, 0, 'відкладена генотипна матриця не показується');
  assert.strictEqual(норма.genotypeChip, 0, 'генотип не повертається через старий перемикач');
  assert.strictEqual(норма.rate, 1);
  assert.strictEqual(норма.cells.length, 4, 'два горизонти й два походження лишаються видимими');
  assert.strictEqual(норма.poles.length, 2);
  assert.match(норма.poles[0], /Минул/);
  assert.match(норма.poles[1], /Майбутн/);
  assert.match(норма.текст, /Норма висіву аналізується окремо від гібриду/);
  assert.match(норма.текст, /не підсумовуються|не складаються/);
  console.log('5 · DEC-049: одразу норма, чотири клітини, генотип відкладений');

  for (const cell of норма.cells) {
    assert(cell.label, 'походження кожної клітини назване');
    assert(cell.text.length > cell.label.length + 15,
      'крім підпису має бути результат або змістовне пояснення відсутності');
  }
  assert.doesNotMatch(норма.текст, /Числа немає\s*0[,.]0/);
  console.log('6 · клітини мають походження та змістовне читання');

  const з_api = await вантаж(шукане.пари.н);
  const сезон_api = з_api.екран_03.seasons.find(с =>
    String(с.season) === String(шукане.пари.season) && с.crop === шукане.пари.crop);
  assert(сезон_api, 'точна культура й сезон проходу мають бути в API');
  const components = сезон_api.directions.find(d => d.direction_key === 'hybrid').component_assessments;
  assert.strictEqual(components.product_scope.version, 'D1_RATE_RELEASE_DEC_049');
  const matrix = components.rate_bipolar_2x2;
  assert.deepStrictEqual(норма.poles, [matrix.pole_labels_uk.PAST_HISTORICAL,
                                     matrix.pole_labels_uk.FUTURE_CONDITIONAL]);
  let звірено = 0;
  for (const [index, [pole, origin]] of [
    ['past', 'INTERNAL_FARM_EVIDENCE'], ['past', 'EXTERNAL_LIBRARY_EVIDENCE'],
    ['future', 'INTERNAL_FARM_EVIDENCE'], ['future', 'EXTERNAL_LIBRARY_EVIDENCE'],
  ].entries()) {
    const cell = matrix[pole][origin];
    const shown = норма.cells[index].text;
    if (typeof cell.signed_t_ha === 'number') {
      const value = cell.signed_t_ha;
      const expected = (value > 0 ? '+' : '') + value.toLocaleString('uk-UA',
        {minimumFractionDigits: 2, maximumFractionDigits: 2}) + ' т/га';
      assert(shown.includes(expected), `${pole}/${origin}: ${expected} має бути у СВОЇЙ клітині`);
      звірено++;
    } else {
      assert.match(shown, /не встанов|немає|не визнач|не оцін|невідом|бракує|не оголош|не підтвердж|не дає|поза|неузгодж|Норма в погодженій/i,
        `${pole}/${origin}: відсутність має пояснення, а не нуль`);
    }
  }
  console.log('7 · чотири клітини звірені з API; числових: %d', звірено);

  /* ── 8 · СМУГА · РЕКОМЕНДАЦІЯ АБО ЛИШЕ ВИПРОБУВАНІ КРАЇ ─────────── */

  const н2 = await зріз();
  const рід = (шукане.пари.rate || {}).condition_reference_kind;
  let рід_перевірено = false;
  if (рід) {
    assert(н2.refkind, 'екран мусить сказати, ЧИМ є смуга довідки');
    if (рід === 'TESTED_SUPPORT_EXTREMES_ONLY') {
      assert.match(н2.refkind, /ВИПРОБУВАЛО|випробув/,
        'лише випробувана смуга мусить бути названа саме такою');
      assert(н2.noref, 'там, де орієнтира немає, екран мусить сказати, що '
        + 'придатність НЕ оцінюється');
      assert.match(н2.noref, /не виключений|НЕ оцін/,
        'невідоме не показується ні нулем, ні придатністю');
    } else {
      assert.match(н2.refkind, /рекомендує|РЕКОМЕНДУЄ|САМО/,
        'рекомендована смуга мусить бути названа рекомендацією');
    }
    console.log('8 · рід смуги видимий на сторінці: %s', рід);
    рід_перевірено = true;
  } else {
    console.log('8 · у цього поле-сезону рід смуги не оголошений — '
      + 'перевіряти нема що, і це сказано');
  }

  /* ── 9 · СЦЕНАРІЙ ПРИПУЩЕНОЇ М1000 · ОКРЕМИЙ КАНАЛ ──────────────── */
  if (шукане.мтн) {
    assert(await на_сезон(шукане.мтн.н, шукане.мтн.season, шукане.мтн.crop),
      'сезон зі сценарієм М1000 мусить бути серед кнопок сезонів');
    await клік('[data-f03-group="hybrid"]', 700);

    const м = await зріз();
    assert.strictEqual(м.tsw, 1,
      'сценарій припущеної М1000 мусить бути видимим — саме його екран і '
      + 'не читав');
    const с = (шукане.мтн.rate.modelled_tsw_scenario || {});
    assert.match(м.текст, /ПРИПУЩЕННЯ, а не вимір партії/,
      'сценарій мусить прямо сказати, що М1000 припущена');
    assert.match(м.текст, /Записана маса лишається як записано/,
      'записана маса мусить лишитись як записана');
    assert.match(м.текст, /D18/,
      'фактичний канал мусить лишитись невідомим під D18');
    for (const г of с.assumed_tsw_g || [])
      assert(м.текст.includes(String(г)),
        `припущена М1000 ${г} г мусить бути видимою`);
    /* Одиниця похідної кількості — базис МОДЕЛІ, а не записаної маси. */
    assert.notStrictEqual(с.derived_count_unit, с.recorded_mass_unit,
      'похідна кількість і записана маса стоять у РІЗНИХ базисах');
    console.log('9 · сценарій М1000 видимий: припущення %s г, одиниця '
      + 'похідної кількості %s, записана маса в %s',
      (с.assumed_tsw_g || []).join('–'), с.derived_count_unit,
      с.recorded_mass_unit);
  } else {
    console.log('9 · у цих даних немає поле-сезону зі сценарієм М1000 — '
      + 'перевірка не виконана, і це НЕ успіх');
  }

  /* ── 10 · КОЛІР ЗНАКА · ПИТАЄМО БРАУЗЕР, А НЕ РОЗМІТКУ ──────────── */
  await клік('[data-f03-field="' + маска(шукане.пари.н) + '"]', 1500);
  await клік('[data-f03-tab="money"]', 700);
  await клік('[data-f03-group="hybrid"]', 700);

  /* ПРОБА МУСИТЬ ПОВТОРЮВАТИ САМ КАСКАД, А НЕ ЗДОГАД ПРО НЬОГО.
     Правило кольору — `.екран-03 .е03-rate-cell.positive strong`, тобто
     клас знака стоїть на КЛІТИНІ, а не на `strong`. Перша редакція цієї
     проби чіпляла `<strong class="positive">` у вже наявну клітину й
     через це читала однаковий тон для плюса й мінуса — хиба проби, не
     продукту. Тому тут створюється ціла клітина свого класу, і саме
     всередині справжньої решітки. */
  const тони = await стор.evaluate(() => {
    const сітка = document.querySelector('.е03-rate-grid');
    if (!сітка) return null;
    const зроби = клас => {
      const к = document.createElement('div');
      к.className = 'е03-rate-cell ' + клас;
      const з = document.createElement('strong');
      з.textContent = '0';
      к.appendChild(з);
      сітка.appendChild(к);
      const колір = getComputedStyle(з).color;
      к.remove();
      return колір;
    };
    return {host: сітка.className, negative: зроби('negative'),
            positive: зроби('positive'), neutral: зроби('neutral')};
  });
  assert(тони, 'проба тонів мусить стояти всередині справжньої решітки');
  assert.match(String(тони.host), /е03-rate-grid/,
    'інакше каскад до проби не доходить і перевірка стає порожньою');
  assert.notStrictEqual(тони.negative, тони.positive,
    'мінус і плюс мусять мати різні ОБЧИСЛЕНІ тони');
  console.log('10 · тони знака різні: %s', JSON.stringify(тони));

  /* Scope regression must be exercised through navigation for every crop,
     not inferred from one render or from API metadata alone. */
  const потрібні_культури = ['Кукурудза на зерно', 'Ріпак озимий', 'Соя',
    'Соняшник', 'Гречка', 'Пшениця озима', 'Жито озиме', 'Горох'];
  for (const crop of потрібні_культури) {
    const c = культури_проходу.get(crop);
    if (!c) {
      assert.notStrictEqual(process.env.FF_WALK_REQUIRE_EIGHT_CROPS, '1',
        `обов'язкова культура відсутня: ${crop}`);
      console.log('NOT CHECKED crop: %s — відсутня у переданих даних', crop);
      continue;
    }
    assert(await на_сезон(c.н, c.season, c.crop));
    await клік('[data-f03-group="hybrid"]', 300);
    const selected = стор.locator('.е03-season-picker [data-f03-event][aria-pressed="true"]');
    const selectedText = await selected.first().innerText();
    assert(selectedText.includes(String(c.season)), 'вибрана подія повинна показувати свій сезон');
    assert(selectedText.includes(c.crop), 'вибрана подія повинна показувати свою культуру');
    const shown = await зріз();
    assert.strictEqual(shown.title, 'Норма висіву', crop);
    assert.strictEqual(shown.genotypeChip, 0, crop);
    assert.strictEqual(shown.geno, 0, crop);
    assert.strictEqual(shown.cells.length, 4, crop);
    console.log('PASS navigated crop: %s; season %s', crop, c.season);
  }

  // Saved assessment route is real, including canonical resolution from the
  // masked navigator. Archive mode must not offer edits or current scenarios.
  const beforeArchive = await зріз();
  await клік('[data-f03-history="1"]', 100);
  await стор.locator('[data-f03-revision]').first().waitFor();
  await стор.locator('[data-f03-revision]').first().click();
  await стор.waitForFunction(()=>document.querySelector('[data-assessment-history]')?.textContent.includes('Архівна оцінка')&&document.querySelectorAll('.е03-rate-cell').length>=4);
  const archived = await зріз();
  assert.deepStrictEqual(archived.cells, beforeArchive.cells, 'Archived money must match the saved assessment');
  assert.strictEqual(await стор.locator('[data-d1-rate-fact],[data-d1-pair-form]').count(), 0,
    'Saved assessments cannot edit current facts or run a scenario against current data');
  await клік('[data-f03-refresh="1"]', 100);
  await стор.waitForFunction(()=>document.querySelector('[data-assessment-history]')?.textContent.includes('Поточна оцінка')&&document.querySelectorAll('.е03-rate-cell').length>=4);
  assert.deepStrictEqual((await зріз()).cells, beforeArchive.cells);
  console.log('PASS saved assessment: real archive API, frozen money, read-only forms, return to current');

  if(process.env.FF_WALK_MUTABLE_FIXTURE_ROOT){
    // Only the runner-created public temporary fixture may be changed. This
    // branch cannot mutate a real farm when the same walk is used privately.
    const path=require('path');
    const root=fs.realpathSync(process.env.FF_WALK_MUTABLE_FIXTURE_ROOT);
    assert(path.basename(root).startsWith('fieldfactor-public-d1-'));
    assert.equal(ГОСП,'SYNTHETIC-D1-CI');
    const c=культури_проходу.get('Горох');
    const original=(await вантаж(c.н)).екран_03;
    const fieldId=original.canonical_field_id;
    assert(fieldId.startsWith('SYNTHETIC-'));
    const appendHarvest=year=>{
      for(const name of ['yields_all','agronomy']){
        const file=path.join(root,'_АІК_база','проміжне',name+'.json');
        assert(fs.realpathSync(file).startsWith(root+path.sep));
        const rows=JSON.parse(fs.readFileSync(file,'utf8'));
        assert(rows.every(row=>String(row.field_id).startsWith('SYNTHETIC-')));
        const previous=rows.find(row=>row.field_id===fieldId&&row.рік===2024);
        assert(previous);assert(!rows.some(row=>row.field_id===fieldId&&row.рік===year));
        const next={...previous,рік:year};
        if(name==='yields_all')next.дата_збирання=year+'-10-15';
        else next.дата_посіву=year+'-04-25';
        rows.push(next);fs.writeFileSync(file,JSON.stringify(rows));
      }
    };
    // Відкриття поля не рахує мовчки (план робочого фактора, B7): після зміни
    // джерела людина натискає «Прийняти й перерахувати». Прохід робить те саме
    // явним запитом зі сторінки (той самий origin) і чекає кінця перерахунку.
    const recalcExplicitly=async()=>{
      const started=await стор.evaluate(async farm=>(await fetch('/api/перерахувати',{method:'POST',
        headers:{'Content-Type':'application/json'},
        body:JSON.stringify({господарство:farm,підпис:'прохід CI: джерело змінилось',хто:'CI'})})).json(),ГОСП);
      assert(started.started,'explicit recalculation must start: '+JSON.stringify(started));
      for(let i=0;i<240;i+=1){
        const s=await (await fetch(з_господарством('перерахунок-стан'))).json();
        if(!s.running){assert(s.last_run_result&&s.last_run_result.ok,'recalculation must succeed: '+JSON.stringify(s.last_run_result));return;}
        await new Promise(r=>setTimeout(r,1000));
      }
      throw new Error('recalculation did not finish in 240 s');
    };
    const refreshByFocus=async()=>{
      await recalcExplicitly();
      // Сторінка й сама раз на 60 с звіряє маркер джерел: за час перерахунку
      // вона могла вже оновитись. Тоді фокус нічого не запитує, і свіжа оцінка
      // береться тим самим API, з якого її взяла сторінка.
      const response=стор.waitForResponse(r=>decodeURIComponent(r.url()).includes('/api/екран-03-поле?'),{timeout:15000})
        .then(r=>r.json()).catch(()=>null);
      await стор.evaluate(()=>window.dispatchEvent(new Event('focus')));
      const raw=(await response)||await (await fetch(з_господарством('екран-03-поле',{поле:маска(c.н)}))).json();
      assert(raw.є);
      // Перерахунок пише нові файли еталона, і живий звіт перезавантажує
      // сторінку (дані справді змінились) — вкладка тоді перша. Напрями — на
      // «Гроші й рішення»; поле й подія зберігаються в адресі сторінки.
      if(!(await стор.locator('[data-f03-group="sowing"]').isVisible())){
        await стор.locator('[data-f03-tab="money"]').waitFor();
        await клік('[data-f03-tab="money"]',100);
      }
      await стор.locator('[data-f03-group="sowing"]').waitFor();
      await клік('[data-f03-group="sowing"]',100);
      return raw.екран_03;
    };
    appendHarvest(2025);
    const explicit=await refreshByFocus();
    assert.notEqual(explicit.data_snapshot_id,original.data_snapshot_id);
    assert((await стор.locator('.е03-d2-context').innerText()).includes(String(c.season)),
      'Source refresh must preserve the explicit older event');
    assert(explicit.historical_portrait.terminal_event_count>original.historical_portrait.terminal_event_count);
    await клік('[data-f03-current]',100);
    assert((await стор.locator('.е03-d2-context').innerText()).includes('2025'));
    appendHarvest(2026);
    const automatic=await refreshByFocus();
    assert((await стор.locator('.е03-d2-context').innerText()).includes('2026'),
      'AUTO must move to the newly completed harvest after an actual source change');
    assert.equal(automatic.historical_portrait.terminal_event_count,original.historical_portrait.terminal_event_count+2,
      'Archive revisions must not inflate event counts');
    const old=await (await fetch(з_господарством('екран-03-історія',{
      поле:fieldId,ревізія:original.assessment_revision.revision_id}))).json();
    assert.equal(old.is_current_evaluation,false);
    assert.deepStrictEqual(old.екран_03.seasons,original.seasons);
    assert.equal(old.екран_03.historical_portrait.terminal_event_count,original.historical_portrait.terminal_event_count);
    console.log('PASS live source update: real file changes, EXPLICIT preserved, AUTO advanced, portrait recounted, old assessment unchanged');
    const reviewDir=path.join(root,ГОСП,'_АІК_звіт','перегляди');
    fs.mkdirSync(reviewDir,{recursive:true});assert(fs.realpathSync(reviewDir).startsWith(root+path.sep));
    fs.writeFileSync(path.join(reviewDir,'строки_сівби.json'),JSON.stringify({
      schema:'fieldfactor.sowing-review-history/v1',farm_id:ГОСП,records:[{
        review_id:'PRIVATE_REVIEW',farm_id:ГОСП,canonical_field_id:fieldId,
        stage:'OBSERVED_CANDIDATE',event_ids:[automatic.shared_selection.context.production_event_id],
        sources:[{source_id:'synthetic-primary-journal',sha256:'a'.repeat(64)}],
        candidate_windows:['2026-04-20','2026-04-30'],private_notes:'PRIVATE_WINDOW_REVIEW_NOTES'
      }]}));
    const reviewed=await refreshByFocus();
    assert.deepStrictEqual(reviewed.seasons,automatic.seasons,'Review history must not change any seasonal calculation');
    assert.deepStrictEqual(reviewed.d2_current,automatic.d2_current,'Review record cannot activate a profile');
    assert.equal(reviewed.historical_portrait.review_history.records.length,1);
    assert.equal(reviewed.historical_portrait.terminal_event_count,automatic.historical_portrait.terminal_event_count);
    assert(!/PRIVATE_REVIEW|PRIVATE_WINDOW_REVIEW_NOTES|candidate_windows/.test(JSON.stringify(reviewed)));
    await клік('[data-f03-view="HISTORICAL_PORTRAIT"]',100);
    const reviewPanel=стор.locator('[data-sowing-review-history]');await reviewPanel.waitFor();
    if(await reviewPanel.getAttribute('open')===null)await reviewPanel.locator('summary').click();
    assert((await reviewPanel.innerText()).includes('Спостереження для розгляду'));
    assert((await reviewPanel.innerText()).includes('Джерел: 1'));
    await reviewPanel.locator('[data-f03-event]').click();
    await openEvidence();
    assert((await стор.locator('.е03-d2-context').innerText()).includes('2026'));
    const beforeReview=await (await fetch(з_господарством('екран-03-історія',{
      поле:fieldId,ревізія:automatic.assessment_revision.revision_id}))).json();
    assert.equal(beforeReview.екран_03.historical_portrait.review_history.state,'NO_EVIDENCE');
    console.log('PASS review history: real carrier, current/archive isolation, unchanged calculations, private window hidden, event navigation');

  }

  /* ── 11 · ЩО САМЕ БУЛО ПЕРЕХОПЛЕНО, А ЩО — СПРАВЖНЄ ────────────── */
  assert(d1_запити.length >= 1,
    'сторінка мусила СПРАВДІ сходити в продуктовий API за D1');
  const перехоплені = Array.from(new Set(перехоплено)).sort();
  assert.deepStrictEqual(перехоплені, ['звіт-дані', 'звіт-профіль'],
    'перехоплено мусить бути РІВНО дві оболонкові дороги, не більше: '
    + JSON.stringify(перехоплені));
  assert(!d1_запити.some(u => /поле=(?!поле\+бази|поле%20бази)/.test(
    u.replace(/ /g, '+'))),
    'у запитах мусять стояти МАСКИ, а не справжні коди полів');
  assert.strictEqual(зриви.length, 0,
    'жодної помилки сторінки: ' + зриви.join(' | '));
  await браузер.close();

  /* Повідомлення перелічує ЛИШЕ те, що цей прогін справді виконав.
     Кроки 8 і 9 умовні: коли в даних немає роду смуги або сценарію
     М1000, вони друкують це словом, і сюди їх записувати не можна. */
  console.log('\nPASS: продуктовий прохід Screen 03 живою сторінкою — '
    + 'поле → інше поле → сезон/культура → чотири вкладки → норма DEC-049, '
    + '2×2 норми видима й звірена з API того самого контексту, '
    + 'тони знака обчислені браузером.%s%s',
    рід_перевірено ? ' Рід смуги перевірено.' : ' Рід смуги в цих даних не оголошений — НЕ перевірявся.',
    шукане.мтн ? ' Сценарій М1000 перевірено.' : ' Сценарію М1000 в цих даних немає — НЕ перевірявся.');
  console.log('МЕЖА ЦЬОГО ПРОХОДУ, названа прямо: синтетичними були лише '
    + 'оболонка списку полів і профіль поля (`звіт-дані`, `звіт-профіль`), '
    + 'бо приватного виходу конвеєра звіту в хмарі немає. Усе про D1 — '
    + 'справжнє: сервер, сторінка, обробники, відповідь API. Приватна '
    + 'збірка звіту перевіряється на Windows.');
})().catch(помилка => {
  console.error(String(помилка && помилка.stack || помилка));
  process.exit(1);
});
