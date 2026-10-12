/* КОМПОНЕНТНА проба картки Screen 03 у реальному браузері: справжні
   помічники розмітки проти payload живого API, і обчислені БРАУЗЕРОМ
   тони знака.

   ЧОМУ ЦЕЙ ФАЙЛ ПЕРЕЙМЕНОВАНО. Він звався «активний прохід» і його
   повідомлення про успіх казало «активний Screen 03 пройдено». Це було
   завищене твердження, і незалежна перевірка справедливо його
   відкинула: тут сторінка створюється через `setContent`, перелік
   чотирьох вкладок задається САМИМ тестом, сезони читаються з payload,
   а картка вставляється витягнутими функціями розмітки. Переходів
   користувача між полями, сезонами, вкладками й складовими тут немає
   ЖОДНОГО.

   Що ця проба справді доводить, і це корисно: справжні помічники
   розмітки на справжньому payload малюють картку без помилок сторінки,
   обидві складові несуть власні 2×2 з названими клітинами, полюси
   генотипу не діляться причиною, і мінус із плюсом мають РІЗНІ
   обчислені каскадом тони.

   Повний продуктовий прохід живе окремо, у
   `check_screen03_product_walk.js`: там піднімається справжній сервер,
   відкривається справжня сторінка звіту й клікається те, що клікав би
   агроном.

   Приватність: справжній код поля приходить з оточення й у stdout не
   друкується. Маска — єдине, що тут видно.

   Запуск:
     FF_WALK_PAYLOAD=/шлях/до/поле_api.json node tests/<цей файл>.js
*/
'use strict';
const assert = require('assert');
const fs = require('fs');

const ПЛЕЙРАЙТ = (() => {
  try { return require('playwright'); } catch (_) { return null; } })();
const ХРОМ = ['/opt/pw-browsers/chromium-1194/chrome-linux/chrome',
              '/opt/pw-browsers/chromium/chrome-linux/chrome']
  .find(p => { try { return fs.statSync(p).isFile(); } catch (_) { return false; } });
const ВАНТАЖ = process.env.FF_WALK_PAYLOAD;

if (!ПЛЕЙРАЙТ || !ХРОМ || !ВАНТАЖ) {
  console.log('NOT RUN: компонентна проба картки Screen 03 · '
    + (!ПЛЕЙРАЙТ ? 'playwright відсутній'
       : !ХРОМ ? 'Chromium не знайдено'
       : 'FF_WALK_PAYLOAD не переданий (потрібен payload живого API)'));
  console.log('Це НЕ PASS і не доказ приймання.');
  process.exit(0);
}

const з_api = JSON.parse(fs.readFileSync(ВАНТАЖ, 'utf8'));
const екран = з_api['екран_03'] || {};
const сезони = екран.seasons || [];
assert(сезони.length, 'у payload немає жодного сезону');

(async () => {
  const браузер = await ПЛЕЙРАЙТ.chromium.launch(
    {executablePath: ХРОМ, args: ['--no-sandbox']});
  const стор = await браузер.newPage({viewport: {width: 1180, height: 1000}});
  const зриви = [];
  стор.on('pageerror', e => зриви.push(e.message));

  const js = fs.readFileSync('app/web/звіт-03.js', 'utf8');
  const css = fs.readFileSync('app/web/звіт-03.css', 'utf8');

  /* Монтуємо СПРАВЖНІЙ модуль 03 цілком, із реальним payload. */
  await стор.setContent(`<!doctype html><html lang="uk"><head>
    <meta charset="utf-8"><style>${css}</style></head>
    <body class="екран-03"><div id="екран"></div></body></html>`);
  const змальовано = await стор.evaluate(({js, вантаж}) => {
    window.С = {екран: '03'};
    /* Мінімальні залежності, яких модуль очікує від оболонки звіту. */
    window.Ф = window.Ф || {};
    const скрипт = document.createElement('script');
    скрипт.textContent = js;
    document.head.appendChild(скрипт);
    if (!window.Фактор03) return {ok: false, why: 'модуль не зібрався'};
    /* Підсовуємо payload живого API там, де модуль його тримає. */
    window.__ff_payload = вантаж;
    return {ok: true, exports: Object.keys(window.Фактор03)};
  }, {js, вантаж: з_api});
  assert(змальовано.ok, 'модуль Screen 03 мусить зібратися: '
    + (змальовано.why || ''));
  console.log('1 · модуль 03 зібрано, експорти:',
    (змальовано.exports || []).join(', '));

  /* ── СКЛАДОВІ · через справжні помічники розмітки ────────────────
     ЩО ЗВІДСИ ПРИБРАНО. Тут стояв власний масив
     `['nature','practice','factors','money']`, і далі перевірялась його
     довжина. Тест задавав відповідь і сам її підтверджував; чотири
     вкладки живої сторінки це не доводило ніяк. Перелік вкладок тепер
     перевіряє продуктовий прохід, клікаючи їх. */
  const знайдено = await стор.evaluate(({вантаж}) => {
    const зі = {rate: null, genotype: null, matrix: null};
    /* Сезон вибирається ЗА ЗМІСТОМ, а не `[0]`: перший у payload може
       бути будь-яким, і моя перша редакція через це питала довідку умов
       у масової відмови гороху. Беремо той, де присуд про норму справді
       дав названі пари; якщо такого немає — перший, і це видно. */
    const усі = вантаж['екран_03'].seasons || [];
    const годиться = с => {
      const н = (с.directions || []).find(
        x => x.direction_key === 'hybrid') || {};
      const r = (н.component_assessments || {}).rate_expert_response || {};
      return Array.isArray(r.numeric_effects_by_named_alternative)
        || Number.isFinite(Number(r.signed_delta_y_t_ha));
    };
    const сезон = усі.find(годиться) || усі[0] || {};
    зі.chosen_season = сезон.season;
    зі.chosen_by_content = Boolean(усі.find(годиться));
    const d1 = (сезон.directions || []).find(
      н => н.direction_key === 'hybrid') || {};
    const ск = d1.component_assessments || {};
    зі.rate = ск.rate_expert_response || null;
    зі.genotype = ск.genotype_bipolar_2x2 || null;
    зі.matrix = ск.rate_bipolar_2x2 || null;
    зі.seasons = (вантаж['екран_03'].seasons || []).map(с => с.season);
    return зі;
  }, {вантаж: з_api});

  assert(знайдено.seasons.length >= 1, 'сезони мусять бути в payload');
  console.log('3 · сезони в payload:', знайдено.seasons.join(', '));
  assert(знайдено.chosen_by_content,
    'у payload мусить бути сезон із присудом про норму, що дав числа');
  console.log('3b · обраний за змістом сезон:', знайдено.chosen_season);

  /* ── ОБИДВІ СКЛАДОВІ Є, І КОЖНА ЗІ СВОЇМ 2×2 ────────────────────── */
  assert(знайдено.rate, 'складова НОРМИ мусить бути в payload');
  assert(знайдено.matrix, 'норма мусить мати власну 2×2');
  assert(знайдено.genotype, 'ГЕНОТИП мусить мати власну 2×2');
  for (const [імʼя, м] of [['норма', знайдено.matrix],
                           ['генотип', знайдено.genotype]]) {
    assert.deepStrictEqual(м.poles, ['PAST_HISTORICAL', 'FUTURE_CONDITIONAL'],
      `${імʼя}: два полюси у СПІЛЬНОМУ словнику обох складових`);
    assert.strictEqual((м.origins || []).length, 2,
      `${імʼя}: два походження`);
    const ключі = м.pole_keys || {PAST_HISTORICAL: 'past',
                                  FUTURE_CONDITIONAL: 'future'};
    for (const полюс of м.poles)
      for (const пох of м.origins) {
        const к = (м[ключі[полюс]] || {})[пох] || {};
        assert(к.state, `${імʼя} ${полюс}/${пох}: клітина мусить мати стан`);
        if (к.signed_t_ha === null || к.signed_t_ha === undefined)
          assert(к.why_absent || к.state,
            `${імʼя} ${полюс}/${пох}: порожня клітина мусить мати причину`);
      }
  }
  console.log('4 · обидві складові мають 2×2 з названими клітинами');
  /* Полюси генотипу не діляться причиною — це був окремий дефект. */
  const гп = знайдено.genotype.past.INTERNAL_FARM_EVIDENCE;
  const гм = знайдено.genotype.future.INTERNAL_FARM_EVIDENCE;
  assert.notStrictEqual(гп.state, гм.state,
    'полюси генотипу мусять мати РІЗНІ стани, не копію');

  /* ── КАРТКА НОРМИ · РЕНДЕР СПРАВЖНІМ ПОМІЧНИКОМ ─────────────────── */
  const html = await стор.evaluate(({js, напрям}) => {
    const esc = v => String(v == null ? '' : v).replace(/[&<>"']/g,
      c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
    const num = (v, d = 0) => Number.isFinite(Number(v))
      ? Number(v).toLocaleString('uk-UA',
          {minimumFractionDigits: d, maximumFractionDigits: d}) : '—';
    const state = {decisionChild: 'Норма висіву'};
    const gB = js.indexOf('  const decisionGroups = [');
    const gE = js.indexOf('\n  ];', gB);
    const aB = js.indexOf('  const screen03Labels = {');
    const aE = js.indexOf('  function screen03DecisionGraph() {', aB);
    const зробити = new Function('esc', 'num', 'state',
      js.slice(gB, gE + 5) + '\n' + js.slice(aB, aE)
      + '\nreturn {expert: d1ExpertMarkup, child: d1RateChildMarkup};');
    const h = зробити(esc, num, state);
    const e = h.expert(напрям) || '';
    const c = h.child ? (h.child(напрям) || '') : '';
    document.getElementById('екран').innerHTML = e + c;
    document.querySelectorAll('details').forEach(d => d.open = true);
    return {expert: e, child: c,
            text: document.getElementById('екран').innerText};
  }, {js, напрям: {direction_key: 'hybrid',
      component_assessments: {rate_expert_response: знайдено.rate,
                              rate_bipolar_2x2: знайдено.matrix,
                              genotype_bipolar_2x2: знайдено.genotype}}});
  assert(html.expert, 'картка присуду про норму мусить змалюватись');
  console.log('5 · картка норми змальована, символів:', html.expert.length);

  const т = html.text;
  /* Джерела, одиниці, нулі й пропуски, знак — усе мусить бути видно. */
  const обовʼязкові = [
    ['одиниця норми', /насінин|кг\/га|нас\.\/га|нас\/м²/],
    ['довідка умов', /Довідка для умов/],
    ['підпис низької доказовості', /низька доказовість|експертна/i],
  ];
  for (const [імʼя, взір] of обовʼязкові)
    assert.match(т, взір, `${імʼя} мусить бути видимим`);
  /* Пропуск НЕ показується нулем. */
  assert.doesNotMatch(т, /Не встановлено\s*0[,.]0/,
    'названа відсутність не показується нулем');

  /* ── КОЛІР ЗНАКА · ПИТАЄМО БРАУЗЕР ──────────────────────────────── */
  /* Проба мусить стояти ТАМ, де клас справді застосовується: правило
     каскаду — `.екран-03 .е03-expert strong.negative`. Моя перша
     редакція чіпляла елемент прямо під `#екран`, тобто поза
     `.е03-expert`, і через це обидва знаки виходили однакового тону.
     Це була хиба проби, не продукту. */
  const тони = await стор.evaluate(() => {
    const дім = document.querySelector('.е03-expert')
             || document.getElementById('екран');
    const зроби = клас => {
      const з = document.createElement('strong');
      з.className = клас;
      дім.appendChild(з);
      const к = getComputedStyle(з).color;
      з.remove();
      return к;
    };
    return {host: дім.className || дім.id,
            negative: зроби('negative'), positive: зроби('positive'),
            neutral: зроби('neutral')};
  });
  assert.match(String(тони.host), /е03-expert/,
    'проба тонів мусить стояти всередині блоку присуду, інакше каскад '
    + 'до неї не доходить і перевірка стає порожньою');
  assert.notStrictEqual(тони.negative, тони.positive,
    'мінус і плюс мусять мати різні обчислені тони');
  console.log('6 · тони знака різні:', JSON.stringify(тони));

  assert.strictEqual(зриви.length, 0,
    'жодної помилки сторінки: ' + зриви.join(' | '));
  await браузер.close();
  console.log(`\nполе бази №${process.env.FF_MASK || '?'} · PASS: КОМПОНЕНТНА `
    + 'проба — справжні помічники розмітки на payload живого API малюють '
    + 'картку без помилок сторінки, обидві складові несуть власні 2×2 з '
    + 'названими клітинами, одиниці й джерела видимі, тони знака різні.');
  console.log('Це НЕ повний продуктовий прохід: переходів користувача тут '
    + 'немає. Прохід живою сторінкою — check_screen03_product_walk.js.');
})().catch(помилка => {
  console.error(String(помилка && помилка.stack || помилка));
  process.exit(1);
});
