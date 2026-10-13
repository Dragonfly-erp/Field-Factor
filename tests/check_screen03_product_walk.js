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
const ХРОМ = ['/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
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
  process.exit(0);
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
    process.exit(0);
  }
  const полів = ((зведення['зведення'] || {}).coverage || {}).registry_fields
    || (зведення['зведення'] || {}).registry_fields
    || 133;
  assert(полів >= 1, 'у реєстрі мусить бути хоч одне поле');

  const шукане = {пари: null, v2: null, мтн: null, порожнє: null};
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
      const r = ск.rate_expert_response || {};
      const г = ск.genotype_bipolar_2x2 || null;
      if (!шукане.пари && Array.isArray(r.numeric_effects_by_named_alternative))
        шукане.пари = {н, season: с.season, rate: r, geno: г};
      if (!шукане.мтн && (r.modelled_tsw_scenario || {}).assumed_tsw_g)
        шукане.мтн = {н, season: с.season, rate: r, geno: г};
      if (!шукане.порожнє && г && г.filled_cell_count === 0)
        шукане.порожнє = {н, season: с.season, rate: r, geno: г};
      /* Погоджений пакет v2 — ІНША форма відгуку норми: смуга й відсоток,
         а не крива з названими парами. Прохід мусить вести живий екран по
         тій формі, яку метод віддає СЬОГОДНІ, інакше він перевіряє
         вчорашній продукт. */
      if (!шукане.v2 && r.module_version === 'rate-expert-response/owner-v2'
          && r.suitability
          && r.suitability !== 'SUITABILITY_IS_NOT_ASSESSABLE_FOR_THIS_FIELD_SEASON')
        шукане.v2 = {н, season: с.season, rate: r, geno: г};
    }
    if (шукане.пари && шукане.v2 && шукане.мтн && шукане.порожнє) break;
  }
  /* Ціль проходу — будь-який ОЦІНЮВАНИЙ відгук норми: старі названі пари
     або розвʼязана клітинка v2. Немає ні того, ні того — це NOT RUN із
     названою залежністю, а не провал і не вдаваний успіх. */
  const форма = шукане.пари ? 'названі пари (шар кривої)'
    : шукане.v2 ? 'розвʼязана клітинка пакета v2' : null;
  шукане.пари = шукане.пари || шукане.v2;
  if (!шукане.пари) {
    console.log('NOT RUN: продуктовий прохід Screen 03 · у цих даних немає '
      + 'жодного оцінюваного відгуку норми — ні названих пар, ні '
      + 'розвʼязаної клітинки v2.');
    console.log('Залежність названа: поле-сезон, якому метод норми дає '
      + 'присуд. Це НЕ PASS і не доказ приймання.');
    process.exit(0);
  }
  console.log('0 · форма відгуку норми, якою ведеться прохід: %s', форма);
  console.log('0 · знайдено в даних: ціль — поле бази №%d, сезон %s; '
    + 'сценарій М1000 — %s; коректно порожня 2×2 — %s',
    шукане.пари.н, шукане.пари.season,
    шукане.мтн ? `поле бази №${шукане.мтн.н}, сезон ${шукане.мтн.season}`
      : 'у цих даних немає',
    шукане.порожнє ? `поле бази №${шукане.порожнє.н}, сезон ${шукане.порожнє.season}`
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
  const клік = async (сел, пауза = 900) => {
    await стор.click(сел);
    await стор.waitForTimeout(пауза);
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
            len: ((document.querySelector('.е03-tab-body') || {}).innerText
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
  const сезони = await стор.$$('[data-f03-api-season]');
  assert(сезони.length >= 1, 'сезони мусять бути кнопками на сторінці');
  const обраний_сезон = () => стор.evaluate(() => {
    const b = document.querySelector('[data-f03-api-season][aria-pressed="true"]');
    return b && b.getAttribute('data-f03-api-season');
  });
  const сезон_1 = await обраний_сезон();
  if (сезони.length > 1) {
    const інш = (await стор.$$('[data-f03-api-season]')).find(async () => true);
    void інш;
    const кнопки = await стор.$$('[data-f03-api-season]');
    const цільова = (await Promise.all(кнопки.map(async k =>
      [k, await k.getAttribute('data-f03-api-season')])))
      .find(([, v]) => v !== сезон_1);
    if (цільова) {
      await цільова[0].click();
      await стор.waitForTimeout(900);
      assert.notStrictEqual(await обраний_сезон(), сезон_1,
        'клік по сезону мусить перемкнути вибраний сезон');
      console.log('4 · сезон перемкнено: %s → %s', сезон_1,
        await обраний_сезон());
    }
  } else {
    console.log('4 · у цього поля один сезон — перемикати нема що, і це '
      + 'сказано, а не видано за успіх');
  }
  /* Повертаємось на сезон із названими парами. */
  const на_сезон = async (поле_н, season) => {
    await клік(`[data-f03-field="${маска(поле_н)}"]`, 1500);
    await клік('[data-f03-tab="money"]', 700);
    const кнопки = await стор.$$('[data-f03-api-season]');
    for (const k of кнопки)
      if (await k.getAttribute('data-f03-api-season') === String(season)) {
        await k.click();
        await стор.waitForTimeout(900);
        return true;
      }
    return false;
  };
  assert(await на_сезон(шукане.пари.н, шукане.пари.season),
    'сезон із названими парами мусить бути серед кнопок сезонів');

  /* ── 5 · СКЛАДОВА · ДВІ ДИТИНИ D1 ЧЕРЕЗ СВОЇ ЧІПИ ───────────────── */
  await клік('[data-f03-group="hybrid"]', 800);
  const чіпи = await стор.evaluate(() =>
    Array.from(document.querySelectorAll('[data-f03-child]'))
      .map(x => x.getAttribute('data-f03-child')));
  assert(чіпи.includes('Норма висіву') && чіпи.includes('Гібрид / сорт'),
    'D1 мусить дати обидві дитини рішення: ' + JSON.stringify(чіпи));

  const зріз = () => стор.evaluate(() => {
    const текст = (document.querySelector('.е03-tab-body') || {}).innerText || '';
    const клітини = Array.from(document.querySelectorAll('.е03-geno-cell'))
      .map(c => ({span: (c.querySelector('span') || {}).innerText || '',
                  strong: (c.querySelector('strong') || {}).innerText || '',
                  em: (c.querySelector('em') || {}).innerText || '',
                  smalls: Array.from(c.querySelectorAll('small'))
                    .map(s => s.innerText)}));
    return {
      geno: document.querySelectorAll('.е03-geno-2x2').length,
      genoCells: клітини.length, клітини,
      rate: document.querySelectorAll('.е03-rate-2x2').length,
      tsw: document.querySelectorAll('.е03-tsw').length,
      refkind: (document.querySelector('.е03-expert-refkind') || {}).innerText || '',
      noref: (document.querySelector('.е03-expert-noref') || {}).innerText || '',
      текст,
    };
  });

  await клік('[data-f03-child="Норма висіву"]', 900);
  const норма = await зріз();
  assert.strictEqual(норма.geno, 0,
    'під дитиною НОРМИ генотипної 2×2 бути не повинно');
  assert(норма.rate >= 1, 'під дитиною НОРМИ мусить стояти її власна 2×2');
  await клік('[data-f03-child="Гібрид / сорт"]', 900);
  const ген = await зріз();
  assert.strictEqual(ген.rate, 0,
    'під дитиною ГЕНОТИПУ 2×2 норми бути не повинно');
  assert.strictEqual(ген.geno, 1,
    'під дитиною ГЕНОТИПУ мусить стояти його власна 2×2 — саме це й було '
    + 'не підключено до екрана');
  assert.strictEqual(ген.genoCells, 4,
    'чотири клітини мусять бути видимі, навіть порожні');
  console.log('5 · складові перемикаються: норма → власна 2×2 (%d), '
    + 'генотип → власна 2×2 з %d клітинами', норма.rate, ген.genoCells);

  /* ── 6 · ЩО ВИДНО В КЛІТИНАХ · ЧИСЛО АБО НАЗВАНА ПРИЧИНА ───────── */
  for (const к of ген.клітини) {
    assert(к.span, 'клітина мусить називати своє походження');
    assert(к.strong || к.em,
      'клітина мусить показати або число, або названу відсутність');
    assert(к.smalls.length >= 1,
      'клітина мусить нести хоч один пояснювальний рядок: '
      + JSON.stringify(к));
    if (!к.strong)
      assert(к.smalls.join(' ').trim().length > 10,
        'порожня клітина мусить нести ПРИЧИНУ, а не тире: '
        + JSON.stringify(к));
  }
  /* Час, пара, базис, метод — те, без чого знак нічого не означає. */
  const усі_рядки = ген.клітини.map(к => к.smalls.join(' ')).join(' ');
  for (const [імʼя, взір] of [['час', /час:/], ['метод', /метод:/]])
    assert.match(усі_рядки, взір, `${імʼя} мусить бути видимим у клітинах`);
  /* Пропуск НЕ показується нулем. */
  assert.doesNotMatch(ген.текст, /Числа немає\s*0[,.]0/,
    'названа відсутність не показується нулем');
  /* Заповненість картки прямо відокремлена від готовності складової. */
  assert.match(ген.текст, /Заповненість картки НЕ є завершеністю складової/,
    'екран мусить сказати, що заповнена картка не є завершеною складовою');
  console.log('6 · кожна з %d клітин несе походження, число або названу '
    + 'причину, час і метод', ген.клітини.length);

  /* ── 7 · ЗВІРКА ПОКАЗАНОГО З API ДЛЯ ТОГО САМОГО КОНТЕКСТУ ──────── */
  const з_api = await вантаж(шукане.пари.н);
  const сезон_api = (з_api['екран_03'].seasons || [])
    .find(с => String(с.season) === String(шукане.пари.season));
  assert(сезон_api, 'сезон проходу мусить бути в відповіді API');
  const g = ((сезон_api.directions || [])
    .find(x => x.direction_key === 'hybrid') || {})
    .component_assessments.genotype_bipolar_2x2;
  assert(g, 'API мусить віддати генотипну 2×2 для цього контексту');
  const пари_полюсів = [['past', 'INTERNAL_FARM_EVIDENCE'],
                        ['past', 'EXTERNAL_LIBRARY_EVIDENCE'],
                        ['future', 'INTERNAL_FARM_EVIDENCE'],
                        ['future', 'EXTERNAL_LIBRARY_EVIDENCE']];
  let звірено = 0;
  for (const [полюс, пох] of пари_полюсів) {
    const к = (g[полюс] || {})[пох] || {};
    if (к.signed_t_ha === null || к.signed_t_ha === undefined) continue;
    /* Формат рахується ТУТ, незалежно від продукту: дві десяткові,
       українська кома, плюс лише для додатних — рівно те, що читач
       мусить побачити. Якби продукт округлював інакше, ця перевірка
       впала б, і це її робота. */
    const n = Number(к.signed_t_ha);
    const очікуване = (n > 0 ? '+' : '')
      + n.toLocaleString('uk-UA',
          {minimumFractionDigits: 2, maximumFractionDigits: 2})
      + ' т/га';
    assert(ген.текст.includes(очікуване),
      `число клітини ${полюс}/${пох} з API (${очікуване}) мусить бути `
      + 'видимим на сторінці');
    звірено += 1;
  }
  /* Полюси в API не діляться причиною — і на сторінці теж. */
  assert.notStrictEqual(g.past.INTERNAL_FARM_EVIDENCE.state,
    g.future.INTERNAL_FARM_EVIDENCE.state,
    'полюси генотипу мусять мати РІЗНІ стани');
  assert.strictEqual(g.filled_cell_count,
    пари_полюсів.filter(([п, о]) =>
      ((g[п] || {})[о] || {}).signed_t_ha !== null
      && ((g[п] || {})[о] || {}).signed_t_ha !== undefined).length,
    'лічильник заповнених клітин мусить сходитись із самими клітинами');
  console.log('7 · звірено з API: клітин із числом на сторінці — %d, '
    + 'лічильник API — %d', звірено, g.filled_cell_count);

  /* ── 8 · СМУГА · РЕКОМЕНДАЦІЯ АБО ЛИШЕ ВИПРОБУВАНІ КРАЇ ─────────── */
  await клік('[data-f03-child="Норма висіву"]', 900);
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
    assert(await на_сезон(шукане.мтн.н, шукане.мтн.season),
      'сезон зі сценарієм М1000 мусить бути серед кнопок сезонів');
    await клік('[data-f03-group="hybrid"]', 700);
    await клік('[data-f03-child="Норма висіву"]', 900);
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
  await клік('[data-f03-child="Гібрид / сорт"]', 900);
  /* ПРОБА МУСИТЬ ПОВТОРЮВАТИ САМ КАСКАД, А НЕ ЗДОГАД ПРО НЬОГО.
     Правило кольору — `.екран-03 .е03-geno-cell.positive strong`, тобто
     клас знака стоїть на КЛІТИНІ, а не на `strong`. Перша редакція цієї
     проби чіпляла `<strong class="positive">` у вже наявну клітину й
     через це читала однаковий тон для плюса й мінуса — хиба проби, не
     продукту. Тому тут створюється ціла клітина свого класу, і саме
     всередині справжньої решітки. */
  const тони = await стор.evaluate(() => {
    const сітка = document.querySelector('.е03-geno-grid');
    if (!сітка) return null;
    const зроби = клас => {
      const к = document.createElement('div');
      к.className = 'е03-geno-cell ' + клас;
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
  assert.match(String(тони.host), /е03-geno-grid/,
    'інакше каскад до проби не доходить і перевірка стає порожньою');
  assert.notStrictEqual(тони.negative, тони.positive,
    'мінус і плюс мусять мати різні ОБЧИСЛЕНІ тони');
  console.log('10 · тони знака різні: %s', JSON.stringify(тони));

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
    + 'поле → інше поле → сезон → чотири вкладки → обидві складові, '
    + 'генотипна 2×2 видима й звірена з API того самого контексту, '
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
