'use strict';
/* Екран «Фактор поля» (план 21.10.2026, Е9).

   Розмітка й класи — з погодженого візуального контракту v0.1
   (`docs/product/implementation/visual/fieldfactor_combined_contract_v0_1.html`):
   ті самі функції малювання (картки, погода по роках, складові, причини,
   шухляда доказів), але дані живі — `/api/фактор-поля`. Нічого не
   вигадується: немає числа — «немає даних» і що принести, ніколи не нуль.

   29.10.2026 (DEC-086, ЗВ-11): той самий екран живе вкладкою «Фактор поля» в картці поля
   (`ФП.вбудувати`); окрема сторінка `/фактор-поля` лишається для старих посилань. Усе — в
   області `ФП`, щоб назви не змішувались зі скриптами робочого простору; стилі сторінки у
   вкладці обмежено класом `.фп`. Заголовки — прості, без гасел; порожній напрям — коротка картка. */

const ФП = (() => {
const С = {поле: null, господарство: null, дані: null, сезон: null, картка: null, шухляда: null,
           погода: {режим: 'rain', база: 10, рік: null}, помилка: null, поля: [], вбудовано: false,
           атлас: {елемент: 'P', зона: null, культура: null}};
let root = document.getElementById('root');

function h(s) { return String(s ?? '').replace(/[&<>"']/g, v => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[v])); }
function fmt(n) {
  return n === null || n === undefined ? '—'
    : (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('uk-UA').replace(/ /g, ' ');
}
function chip(t, tone) { return `<span class="pill ${tone}">${h(t)}</span>`; }
function sectionTitle(title, right = '') {
  return `<div class="section-heading"><div><h2>${h(title)}</h2></div>${right}</div>`;
}
function дата_людська(iso) {
  if (!iso) return '—';
  const м = ['січня', 'лютого', 'березня', 'квітня', 'травня', 'червня', 'липня', 'серпня', 'вересня', 'жовтня', 'листопада', 'грудня'];
  const [р, мі, д] = String(iso).slice(0, 10).split('-').map(Number);
  return `${д} ${м[мі - 1]} ${р}`;
}

/* ── дані ─────────────────────────────────────────────────────────────── */
function з_адреси() {
  const п = new URLSearchParams(location.search);
  С.поле = п.get('поле') || null;
  С.сезон = п.get('сезон') || null;
  const г = typeof обране_господарство === 'function' ? обране_господарство() : null;
  С.господарство = п.get('господарство') || (г && г.ключ) || null;
  if (!С.поле) {
    try { С.поле = localStorage.getItem('ff.фактор-поля.' + (С.господарство || '')) || null; } catch (_) { /* приватне вікно */ }
  }
}
function в_адресу() {
  if (С.вбудовано) return;
  const п = new URLSearchParams();
  // Господарство лишається в адресі (К1): рамка бере його звідти.
  if (С.господарство) п.set('господарство', С.господарство);
  if (С.поле) п.set('поле', С.поле);
  if (С.сезон) п.set('сезон', С.сезон);
  history.replaceState(null, '', location.pathname + (п.toString() ? '?' + п : ''));
  try { if (С.поле) localStorage.setItem('ff.фактор-поля.' + (С.господарство || ''), С.поле); } catch (_) { /* приватне вікно */ }
}
async function поля_господарства() {
  try {
    const к = await (await fetch('/api/' + encodeURIComponent('картотека'))).json();
    const г = (к.господарства || []).find(х => х.ключ === С.господарство) || (к.господарства || [])[0];
    С.картотека = к.господарства || [];
    if (г) { С.господарство = г.ключ; С.поля = (г.поля || []).slice().sort((а, б) => String(а.назва || а.ключ).localeCompare(String(б.назва || б.ключ), 'uk')); }
  } catch (_) { С.поля = []; }
}
async function завантажити() {
  з_адреси();
  root.innerHTML = '<main class="frame"><div class="info-band">' + (С.поле ? 'Відкриваю поле…' : 'Читаю картотеку…') + '</div></main>';
  if (!С.поле) { await поля_господарства(); render(); return; }
  try {
    const в = await fetch('/api/' + encodeURIComponent('фактор-поля') + '?поле=' + encodeURIComponent(С.поле)
      + (С.господарство ? '&господарство=' + encodeURIComponent(С.господарство) : ''));
    С.дані = await в.json();
  } catch (е) { С.дані = {є: false, чому: 'програма не відповіла'}; }
  // Господарство поля — з відповіді: посилання може прийти без обраного господарства.
  if (С.дані && С.дані.господарство) С.господарство = С.дані.господарство;
  await поля_господарства();
  const обране = typeof обране_господарство === 'function' ? обране_господарство() : null;
  if (С.господарство && (!обране || обране.ключ !== С.господарство)) {
    const з = (С.картотека || []).find(х => х.ключ === С.господарство);
    try { localStorage.setItem('ff.господарство', JSON.stringify({ключ: С.господарство, назва: (з && з.назва) || С.господарство})); } catch (_) { /* приватне вікно */ }
    в_адресу();
    if (typeof намалювати_меню === 'function') намалювати_меню();
  }
  підготувати_сезон();
  в_адресу();
  render();
}
// Сезон, який відкривається першим: останній, де в грошах оцінено найбільше напрямів (так само, як у
// прийнятому звіті), а не просто останній зібраний — інакше гроші гібрида, норми й строків сівби, вже
// пораховані за попередній сезон, не видно (слово Власника 29.10).
function сезон_з_грошима() {
  const к = С.дані.екран.cards_by_season, ключі = С.дані.сезони.map(с => с.ключ);
  const скільки = ключ => (к[ключ] || []).filter(с => с.money.some(н => н !== null)).length;
  return ключі.reduce((кращий, ключ) => скільки(ключ) >= скільки(кращий) ? ключ : кращий, ключі[0]) || С.дані.обраний_сезон;
}
function гроші_сезону(ключ) { return ((С.дані.екран.cards_by_season[ключ]) || []).filter(с => с.money.some(н => н !== null)).length; }
function підготувати_сезон() {
  if (!С.дані || !С.дані.є) return;
  // Оцінюється останній сезон, за який є урожай (слово Власника 29.10.2026); сервер називає його сам.
  if (!С.сезон || !С.дані.екран.cards_by_season[С.сезон]) С.сезон = С.дані.обраний_сезон || сезон_з_грошима();
  const wy = (С.дані.екран.context || {}).weather_and_yield || {};
  const роки = (wy.роки || []).map(р => р.рік);
  С.погода.рік = роки.includes(+String(С.сезон).split('|')[0]) ? +String(С.сезон).split('|')[0] : роки[роки.length - 1];
}
/* Вкладка «Фактор поля» картки поля: той самий екран у контейнері вкладки. Дані — один запит,
   відповідь віддається й картці (портрет бере з неї урожай по роках). */
async function вбудувати(контейнер, господарство, поле, готові) {
  root = контейнер;
  root.classList.add('фп', 'фп-вкладка');
  обмежити_стилі();
  Object.assign(С, {поле, господарство, вбудовано: true, сезон: null, картка: null, шухляда: null});
  С.дані = готові || null;
  if (!С.дані) {
    root.innerHTML = '<div class="info-band">Читаю оцінки поля…</div>';
    С.дані = await дані_поля(господарство, поле);
  }
  if (root !== контейнер || С.поле !== поле) return;
  підготувати_сезон();
  render();
}
async function дані_поля(господарство, поле) {
  try {
    const в = await fetch('/api/' + encodeURIComponent('фактор-поля') + '?поле=' + encodeURIComponent(поле)
      + '&господарство=' + encodeURIComponent(господарство));
    return await в.json();
  } catch (е) { return {є: false, чому: 'програма не відповіла'}; }
}
/* Стилі окремої сторінки (контракт 21.10) у робочому просторі діють лише всередині `.фп`:
   кожен селектор отримує префікс, `:root`/`html`/`body` стають самою областю. */
let _стилі_є = false;
async function обмежити_стилі() {
  if (_стилі_є || document.getElementById('стилі-фп')) return;
  _стилі_є = true;
  const css = await fetch('/web/' + encodeURIComponent('фактор-поля.css')).then(в => в.text()).catch(() => '');
  const ст = document.createElement('style');
  ст.id = 'стилі-фп';
  ст.textContent = обмежити_css(css.replace(/\/\*[\s\S]*?\*\//g, ''), '.фп');
  document.head.prepend(ст);
}
function обмежити_css(css, обл) {
  let вихід = '', і = 0;
  while (і < css.length) {
    const від = css.indexOf('{', і);
    if (від < 0) break;
    const сел = css.slice(і, від).trim();
    if (сел.startsWith('@')) {
      let глиб = 1, к = від + 1;
      while (к < css.length && глиб) { if (css[к] === '{') глиб++; else if (css[к] === '}') глиб--; к++; }
      вихід += сел + '{' + обмежити_css(css.slice(від + 1, к - 1), обл) + '}';
      і = к;
      continue;
    }
    const до = css.indexOf('}', від);
    const тіло = css.slice(від + 1, до);
    const нові = сел.split(',').map(с => с.trim()).filter(Boolean).map(с =>
      /^(:root|html|body)$/.test(с) ? обл : с === '*' ? обл + ' *' : обл + ' ' + с);
    вихід += [...new Set(нові)].join(',') + '{' + тіло + '}';
    і = до + 1;
  }
  return вихід;
}

/* ── вибір поля ───────────────────────────────────────────────────────── */
function вибір_поля_екран(чому) {
  const опції = С.поля.map(п => `<option value="${h(п.ключ)}" ${п.ключ === С.поле ? 'selected' : ''}>${h(п.назва || п.ключ)}</option>`).join('');
  return `<main class="frame"><div class="field-hero"><div><div class="crumbs">Господарства <span>›</span> Поля <span>›</span> Фактор поля</div><h1 class="title-xl">Фактор поля</h1></div></div>
  <div class="empty-view" style="background:white;border:1px solid var(--border);border-radius:13px"><div class="empty-icon">▤</div>
  <h3>${h(чому || 'Оберіть поле')}</h3><p>Шість напрямів економіки поля, погода й урожай по роках, пояснення і причини — для одного поля.</p>
  <div style="display:flex;gap:8px;justify-content:center;margin-top:10px"><select class="btn" id="вибір-поля" style="min-width:240px">${опції || '<option>полів немає</option>'}</select>
  <button class="btn primary" onclick="ФП.обрати_поле(document.getElementById('вибір-поля').value)">Відкрити поле</button></div></div></main>`;
}
function обрати_поле(ключ) { if (!ключ) return; С.поле = ключ; С.сезон = null; С.картка = null; в_адресу(); завантажити(); }
function обрати_сезон(ключ) {
  С.сезон = ключ; С.картка = null;
  const рік = +String(ключ).split('|')[0];
  const роки = ((С.дані.екран.context || {}).weather_and_yield || {}).роки || [];
  if (роки.some(р => р.рік === рік)) С.погода.рік = рік;
  в_адресу(); render();
}

/* ── шапка поля ───────────────────────────────────────────────────────── */
function hero() {
  const к = С.дані.екран.context || {}, ш = к.header || {};
  const [рік, культура] = String(С.сезон).split('|');
  if (С.вбудовано) {
    const сезони = С.дані.сезони.map(с => { const н = гроші_сезону(с.ключ);
      return `<button class="фп-сезон ${с.ключ === С.сезон ? 'є' : ''}" onclick="ФП.обрати_сезон('${h(с.ключ)}')"><b>${h(с.сезон)}</b><span>${h(с.культура)}</span><i>${н ? 'у грошах: ' + н + ' ' + (н === 1 ? 'напрям' : 'напрями') : 'без грошей'}</i></button>`; }).join('');
    // Наповнення поля — у шапці картки поля, над вкладками; тут лише сезони.
    return `<div class="фп-сезони">${сезони}</div><div class="фп-тихо" style="margin-top:6px">Дані станом на ${h(дата_людська(ш.data_as_of))}</div>`;
  }
  const назва = (С.поля.find(п => п.ключ === С.дані.поле) || {}).назва || С.дані.поле;
  const сезони = С.дані.сезони.map(с => `<option value="${h(с.ключ)}" ${с.ключ === С.сезон ? 'selected' : ''}>${h(с.сезон)} · ${h(с.культура)}</option>`).join('');
  const поля = С.поля.map(п => `<option value="${h(п.ключ)}" ${п.ключ === С.дані.поле ? 'selected' : ''}>${h(п.назва || п.ключ)}</option>`).join('');
  const площа = ш.area_ha ? `${String(ш.area_ha).replace('.', ',')} га` : 'площа невідома';
  return `<div class="field-hero"><div><div class="crumbs">Господарства <span>›</span> Поля <span>›</span> Фактор поля</div>
  <h1 class="title-xl">Поле ${h(назва)} <span style="font:700 16px Inter,'Segoe UI',sans-serif;color:#66785C">/ ${h(площа)}</span></h1>
  <div class="hero-info"><span class="hero-item"><span class="ico-box">♧</span> ${h(культура)} · ${h(рік)}</span><span class="hero-divider"></span>
  <span class="hero-item">${ш.field_type ? chip(ш.field_type, /нестаб/i.test(ш.field_type) ? 'yellow' : 'green') : chip('тип поля не встановлено', 'gray')}</span><span class="hero-divider"></span>
  <span class="hero-item"><span style="color:#71846A">Сезон:</span> <select class="btn small" onchange="ФП.обрати_сезон(this.value)">${сезони}</select></span>
  ${поля ? `<span class="hero-divider"></span><span class="hero-item"><span style="color:#71846A">Поле:</span> <select class="btn small" onchange="ФП.обрати_поле(this.value)">${поля}</select></span>` : ''}</div>
  <div class="фп-наповнення">${значки_джерел(С.дані.екран.sources)}</div></div>
  <div class="hero-right"><span class="hero-meta">ДАНІ СТАНОМ НА</span><span class="hero-year">${h(дата_людська(ш.data_as_of))}</span>
  <a class="btn small" href="/#${encodeURIComponent(С.господарство || '')}/поле/${encodeURIComponent(С.дані.поле)}/${encodeURIComponent('фактор')}">Картка поля ↗</a></div></div>`;
}

function смуга_свіжості() {
  if (С.дані.свіжість !== 'STALE_NOT_RECALCULATED_IN_THIS_SESSION') return '';
  return `<div class="info-band" style="background:#FFF2C9;border-color:#E9D39A"><strong>Оцінка збережена раніше.</strong> Після неї змінились дані або метод — числа можуть відрізнятися від свіжого розрахунку. <a class="text-link" href="/#${encodeURIComponent(С.господарство || '')}/огляд">Перерахувати в огляді господарства →</a></div>`;
}

/* ── Наповнення поля значками (DEC-088): з яких джерел програма рахує; немає джерела — червоний значок. ── */
const ЗНАЧКИ_ДЖ = {
  межі: 'M4 7L12 3L20 7L19 17L10 21L4 16Z',
  урожай: 'M12 22V8M12 8C9 8 7 6 7 3C10 3 12 5 12 8C12 5 14 3 17 3C17 6 15 8 12 8M12 14C9 14 7 12 7 9M12 14C15 14 17 12 17 9M12 19C9 19 7 17 7 14M12 19C15 19 17 17 17 14',
  ґрунт: 'M3 7H21M3 12H21M3 17H21M7 7L9 12M15 12L13 17',
  погода: 'M7 18H17A4 4 0 0 0 17 10A6 6 0 0 0 6 11A3.5 3.5 0 0 0 7 18Z',
  журнал: 'M6 3H18V21H6A2 2 0 0 1 4 19V5A2 2 0 0 1 6 3ZM8 8H15M8 12H15M8 16H12',
};
function значок_дж(д, розмір = 18) {
  const підказка = д.назва + (д.є ? (д.скільки ? ' · ' + д.скільки : '') : ' · немає');
  return `<span class="фп-дж ${д.є ? 'є' : 'немає'}" title="${h(підказка)}" aria-label="${h(підказка)}"><svg viewBox="0 0 24 24" width="${розмір}" height="${розмір}" aria-hidden="true"><path d="${ЗНАЧКИ_ДЖ[д.ключ] || ''}"/>${д.є ? '' : '<path class="риска" d="M3 21L21 3"/>'}</svg>${д.скільки ? `<small>${h(д.скільки)}</small>` : ''}</span>`;
}
function значки_джерел(список, підписи = true) {
  return `<span class="фп-джерела">${(список || []).map(д => значок_дж(підписи ? д : Object.assign({}, д, {скільки: null}))).join('')}</span>`;
}

/* ── 01 · шість карток ───────────────────────────────────────────────── */
function картки() { return С.дані.екран.cards_by_season[С.сезон] || []; }
function обрати_картку(ключ) {
  С.картка = ключ; render();
  const ціль = document.querySelector('#пояснення');
  if (ціль) ціль.scrollIntoView({block: 'start', behavior: 'instant'});
}
function картка_html(card) {
  const is = card.key === С.картка;
  // Клітинки (DEC-098): плюс — скільки можна взяти, мінус — що втратили; «зробили добре» — під таблицею.
  const клітинки = card.money.map((n, i) => `<div class="money-box ${n === null ? 'unknown' : ['', 'lowpos', 'neg', 'lowneg'][i]}"><span class="m-label">${['Можна взяти · висока<br>впевненість', 'Можна взяти · низька<br>впевненість', 'Втратили · висока<br>впевненість', 'Втратили · низька<br>впевненість'][i]}</span><span class="m-number">${fmt(n)}</span></div>`).join('');
  let результат;
  if (card.mode === 'total') {
    результат = `<div class="result-big"><span class="caps-label">Підсумок</span><span class="result-val ${card.total < 0 ? 'minus' : ''}">${fmt(card.total)}</span></div><div class="result-note">грн/га · ${h(card.money_basis || '')} · складові без перетину</div>`;
  } else if (card.mode === 'contours') {
    // Живлення (DEC-091, DEC-092): що втратили, що зробили добре, скільки можна взяти — відсотки з дослідів
    // (низька впевненість) і з власних полів господарства (висока).
    // Усі шість карток (DEC-098, DEC-099): втратили й можна взяти; окремо під рискою — похвала й погода.
    const рядок = (підпис, n, мінус) => `<div class="result-big" style="margin-top:4px"><span class="caps-label">${підпис}</span><span class="result-val ${мінус ? 'minus' : ''}">${fmt(n)}</span></div>`;
    const к_ = card.contours || {};
    const окремо = (к_.добре ? рядок('Зробили добре', к_.добре, false) : '') + (к_.погода ? рядок('Погода забрала', к_.погода, true) : '');
    результат = рядок('Втратили в сезоні', к_.втрачено, (к_.втрачено || 0) < 0)
      + рядок('Можна взяти', к_.можна_взяти, false)
      + (окремо ? `<div style="border-top:1px dashed var(--border);margin-top:6px;padding-top:2px">${окремо}</div>` : '')
      + `<div class="result-note">грн/га · ${card.key === 'живлення' ? 'висока впевненість — власне поле й поля господарства, низька — схожі зони й аналоги господарства, без них досліди' : h(card.money_basis || '')}</div>`;
  } else if (card.mode === 'unknown') {
    результат = `<div class="result-note">${chip('Немає даних', 'gray')} <span style="font-size:9px">· що принести ↗</span></div>`;
  } else {
    результат = `<div class="caps-label">Окремі складові · не додавати</div>` + card.parts.map(p => `<div class="result-big" style="margin-top:5px"><span style="font-size:10px;color:#71816B">${h(p.label)}</span><strong style="font-size:12px;white-space:nowrap;color:${p.uah_per_ha < 0 ? 'var(--red)' : 'var(--green)'}">${fmt(p.uah_per_ha)}</strong></div>`).join('');
  }
  const чинники = card.drivers.map(d => `<div class="driver"><span title="${h(d.label)}">${h(d.label)}</span><strong ${d.value ? '' : 'style="color:#8E9B85;font-weight:600"'}>${h(d.value || d.unknown_text)}</strong></div>`).join('');
  return `<button class="factor-card ${is ? 'selected' : ''}" onclick="ФП.обрати_картку('${h(card.key)}')" aria-pressed="${is}"><div class="factor-top"><span class="factor-name">${h(card.name)}</span>${card.source ? значок_дж(card.source, 17) : ''}</div><div style="margin-top:-5px">${chip(card.state, card.tone)}</div><div><div class="money-head"><span>Економічний вплив</span><span>грн/га</span></div><div class="money-matrix">${клітинки}</div></div><div class="factor-result">${результат}</div><div class="driver-head">З чого складається</div><div class="drivers">${чинники}</div><div class="factor-foot"><span>Інсайтів: ${card.insights}</span><span class="open">${is ? 'Обрано ✓' : 'Розгорнути →'}</span></div></button>`;
}

/* ── 02 · загальне по полю ───────────────────────────────────────────── */
const НАЗВИ_М = ['кві', 'тра', 'чер', 'лип', 'сер', 'вер'];
function wКлюч() { return С.погода.режим === 'rain' ? 'опади' : С.погода.режим === 'rad' ? 'радіація' : 'тепло_' + С.погода.база; }
function wFmt(v) { return v === null || v === undefined ? '—' : Math.round(v).toLocaleString('uk-UA').replace(/ /g, ' '); }
function setW(m, b) { С.погода.режим = m; if (b !== undefined) С.погода.база = b; render(); }
function setWY(y) { С.погода.рік = y; render(); }
function weatherYield(wy) {
  if (!wy || wy.стан !== 'OK') {
    return `<div class="context-card wy"><h3>Погода й урожай по роках</h3><div class="cap">${h((wy && wy.чому) || 'погодного ряду для поля немає')}</div></div>`;
  }
  const ключ = wКлюч(), Y = wy.роки, tot = Y.map(р => (р[ключ] || {}).сезон), med = (wy.медіани[ключ] || {}).сезон;
  const числа = tot.filter(v => v !== null && v !== undefined).concat(med || []);
  const mx = Math.max(...числа, 1) * 1.12, W = 1300, L = 64, R = 24, step = (W - L - R) / Math.max(Y.length, 1), bw = Math.min(46, step * .5);
  const unit = С.погода.режим === 'rain' ? 'мм за квітень–вересень' : С.погода.режим === 'rad' ? 'МДж/м² за квітень–вересень' : 'сума активних температур вище ' + С.погода.база + ' °C';
  const рікС = С.погода.рік;
  const top = Y.map((р, i) => {
    const x = L + i * step + step / 2, v = tot[i], hgt = v ? v / mx * 120 : 0, sel = р.рік === рікС;
    return `<g style="cursor:pointer" onclick="ФП.setWY(${р.рік})"><rect x="${x - bw / 2}" y="${140 - hgt}" width="${bw}" height="${hgt}" rx="4" fill="${sel ? '#8A6B2C' : '#C9D6B4'}" ${р.погода_повна ? '' : 'opacity=".55"'}/><text x="${x}" y="${134 - hgt}" text-anchor="middle" font-size="10" fill="#34492E" font-weight="${sel ? 800 : 600}">${wFmt(v)}${р.погода_повна ? '' : '*'}</text></g>`;
  }).join('');
  const medY = 140 - (med || 0) / mx * 120;
  const bot = Y.map((р, i) => {
    const x = L + i * step + step / 2, v = р.урожай_відносний, sel = р.рік === рікС;
    const підпис = `<text x="${x}" y="138" text-anchor="middle" font-size="11" fill="${sel ? '#8A6B2C' : '#6E7B66'}" font-weight="${sel ? 800 : 600}">${р.рік}</text><text x="${x}" y="152" text-anchor="middle" font-size="9.5" fill="#8E9A80">${h(String(р.культура || '—').toLowerCase())}</text>`;
    if (v === null || v === undefined) {
      return `<g style="cursor:pointer" onclick="ФП.setWY(${р.рік})"><text x="${x}" y="64" text-anchor="middle" font-size="9.5" fill="#8E9B85">${h(р.стан_урожаю)}</text>${підпис}</g>`;
    }
    const hgt = Math.min(Math.abs(v - 100) * 2.4, 44), up = v >= 100;
    return `<g style="cursor:pointer" onclick="ФП.setWY(${р.рік})"><rect x="${x - bw / 2}" y="${up ? 60 - hgt : 60}" width="${bw}" height="${Math.max(hgt, 1)}" rx="3" fill="${up ? (sel ? '#3F7A28' : '#9CBF8B') : (sel ? '#B4502C' : '#E3B3A0')}"/><text x="${x}" y="${up ? 54 - hgt : 74 + hgt}" text-anchor="middle" font-size="10" font-weight="${sel ? 800 : 600}" fill="${up ? '#3F7A28' : '#B4502C'}">${v} %</text>${підпис}</g>`;
  }).join('');
  const рік = Y.find(р => р.рік === рікС) || Y[Y.length - 1];
  const ms = (рік[ключ] || {}).по_місяцях || [], mm = (wy.медіани[ключ] || {}).по_місяцях || [];
  const mmax = Math.max(...ms.filter(v => v !== null), ...mm.filter(v => v !== null), 1) * 1.15, MW = 1300, mstep = (MW - L - R) / 6;
  const months = НАЗВИ_М.map((m, i) => {
    const x = L + i * mstep + mstep / 2, a = (ms[i] || 0) / mmax * 86, b = (mm[i] || 0) / mmax * 86;
    const d = ms[i] === null || ms[i] === undefined ? null : ms[i] - mm[i];
    return `<rect x="${x - 34}" y="${100 - a}" width="30" height="${a}" rx="3" fill="#8A6B2C"/><rect x="${x + 4}" y="${100 - b}" width="30" height="${b}" rx="3" fill="#C9D6B4"/><text x="${x - 19}" y="${94 - a}" text-anchor="middle" font-size="10" fill="#34492E" font-weight="700">${wFmt(ms[i])}</text><text x="${x}" y="116" text-anchor="middle" font-size="11" fill="#6E7B66">${m}</text><text x="${x}" y="130" text-anchor="middle" font-size="10" font-weight="800" fill="${d < 0 ? '#B4502C' : '#3F7A28'}">${d === null ? '' : (d > 0 ? '+' : d < 0 ? '−' : '') + wFmt(Math.abs(d))}</text>`;
  }).join('');
  const btn = (m, t) => `<button class="btn small ${С.погода.режим === m ? 'primary' : ''}" onclick="ФП.setW('${m}')">${t}</button>`;
  const неповні = Y.some(р => !р.погода_повна) ? ' · * — рік ще не завершився' : '';
  const урожай_року = рік.урожай_відносний === null || рік.урожай_відносний === undefined ? рік.стан_урожаю : рік.урожай_відносний + ' %';
  return `<div class="context-card wy"><div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap"><div><h3>Погода й урожай по роках</h3><div class="cap">Угорі погода сезону, під нею урожай поля проти господарства · натисніть рік</div></div><div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">${btn('rain', 'Опади')}${btn('heat', 'Тепло')}<select class="btn small" style="padding:5px 8px" onchange="ФП.setW('heat',+this.value)">${wy.бази_тепла.map(б => `<option value="${б}" ${С.погода.база === б ? 'selected' : ''}>база ${б} °C</option>`).join('')}</select>${btn('rad', 'Сонячна радіація')}</div></div>
<div class="wy-label">Погода сезону, ${unit} <span style="color:#8A6B2C">· пунктир — медіана ${h(wy.медіана_за_роки)}: ${wFmt(med)}</span>${неповні}</div>
<svg viewBox="0 0 ${W} 146" class="wy-svg" style="height:146px"><path d="M${L} 140H${W - R}" stroke="#D7E2CA"/><path d="M${L} ${medY}H${W - R}" stroke="#8A6B2C" stroke-dasharray="5 4"/>${top}</svg>
<div class="wy-label">Урожайність поля відносно господарства, % <span style="color:#7E8B75">· 100 = середнє господарства того року й культури</span></div>
<svg viewBox="0 0 ${W} 158" class="wy-svg" style="height:158px"><path d="M${L} 60H${W - R}" stroke="#8A6B2C" stroke-dasharray="5 4"/><text x="${L - 8}" y="64" text-anchor="end" font-size="10" fill="#8A6B2C">100</text>${bot}</svg>
<div class="wy-month"><div class="wy-label" style="margin:0 0 2px">${рік.рік} помісячно проти медіани · <span style="color:#8A6B2C">■ ${рік.рік}</span> <span style="color:#9CB487">■ медіана</span> · урожай поля ${h(урожай_року)} · ${h(String(рік.культура || '—').toLowerCase())}</div><svg viewBox="0 0 ${MW} 136" class="wy-svg" style="height:136px"><path d="M${L} 100H${MW - R}" stroke="#D7E2CA"/>${months}</svg></div>
<div class="cap" style="margin-top:6px">Погодна зона поля · добовий ряд ${h(wy.джерело)}; медіана за ${wy.років_у_медіані} років із повним вікном ${h(wy.вікно || 'квітень–вересень')} (${h(wy.медіана_за_роки || '')})</div></div>`;
}
function рядки_контексту(рядки) {
  return рядки.map(р => `<div class="soil-cell"><small>${h(р.label)}</small><span class="val" ${р.value ? '' : 'style="color:#8E9B85;font-size:13px"'}>${h(р.value || р.unknown_text)}</span>${р.zones_range ? `<small style="display:block">по зонах ${h(р.zones_range)}</small>` : ''}</div>`).join('');
}
function contextCards() {
  const к = С.дані.екран.context || {}, wy = к.weather_and_yield || {}, ш = к.header || {};
  const роки = (wy.роки || []);
  const rot = роки.map(р => `<div class="rot-cell"><span>${р.рік}</span><b>${h(р.культура || '—')}</b><i style="background:${р.урожай_відносний === null || р.урожай_відносний === undefined ? '#E2E6DD' : р.урожай_відносний >= 100 ? '#9CBF8B' : '#E3B3A0'}"></i></div>`).join('');
  const СЛУЖБОВІ = ['Відбір зразків', 'Протокол аналізу', 'Виміряних зон'];
  const ґрунт = (к.ґрунт || []).filter(р => !СЛУЖБОВІ.includes(р.label));
  const відбір = (к.ґрунт || []).find(р => р.label === 'Протокол аналізу' || р.label === 'Відбір зразків'), зон = (к.ґрунт || []).find(р => р.label === 'Виміряних зон');
  const стаб = к.стабільність || [], мінл = стаб.find(р => р.label === 'Мінливість урожаю');
  const вище = роки.filter(р => р.урожай_відносний !== null && р.урожай_відносний !== undefined);
  const нижче = вище.filter(р => р.урожай_відносний < 100).length;
  return `<div class="context-wide">${weatherYield(wy)}</div><div class="context-grid3">
<div class="context-card"><h3>Ґрунт</h3><div class="cap">Аналізи господарства${зон && зон.value ? ' · ' + h(зон.value) : ''}${відбір && відбір.value ? ' · протокол від ' + h(відбір.value) : ''}</div><div class="soil-grid">${рядки_контексту(ґрунт)}</div></div>
<div class="context-card"><h3>Тип поля й стабільність</h3><div class="cap">Усі зібрані сезони поля · ${вище.length} ${вище.length === 1 ? 'рік' : 'років'}</div><div style="margin-top:15px">${ш.field_type ? chip(ш.field_type, /нестаб/i.test(ш.field_type) ? 'yellow' : 'green') : chip('тип поля не встановлено', 'gray')}</div>
<div class="stability-main"><strong>${h((мінл && мінл.value) || '—')}</strong><span>мінливість урожаю</span></div>
${стаб.filter(р => р !== мінл).map(р => `<div class="stability-rows"><span>${h(р.label)}</span><strong ${р.value ? '' : 'style="color:#8E9B85"'}>${h(р.value || р.unknown_text)}</strong></div>`).join('')}
<div class="stability-rows"><span>Років нижче господарства</span><strong>${нижче} з ${вище.length}</strong></div></div>
<div class="context-card"><h3>Культури по роках</h3><div class="cap">Колір — урожай вище / нижче господарства</div><div class="rot-grid">${rot}</div></div></div>`;
}

/* ── 03 · пояснення обраного напряму ─────────────────────────────────── */
function число(т) {
  const м = String(т ?? '').replace(/ |\s/g, '').replace(',', '.').match(/[-−]?\d+(\.\d+)?/);
  return м ? parseFloat(м[0].replace('−', '-')) : NaN;
}
function chartBars(p, n, підписи = ['Поле', 'База']) {
  const nums = [число(p.fact), число(p.base)];
  const max = Math.max(...nums.filter(Number.isFinite), 1);
  const ht = v => !Number.isFinite(v) ? 0 : Math.max(16, Math.min(78, v / max * 73));
  return `<div class="bar-compare"><div class="bar-pair"><div class="bar-col current ${n === 'minus' ? 'negative' : ''}" style="height:${ht(nums[0])}px"><span class="bar-num">${h(p.fact)}</span></div></div><div class="bar-pair"><div class="bar-col" style="height:${ht(nums[1])}px"><span class="bar-num">${h(p.base)}</span></div></div></div><div class="bar-lab"><span>${підписи[0]}</span><span>${підписи[1]}</span></div>`;
}
function день(дм) { const [д, м] = String(дм).split('.').map(Number); return (м - 1) * 30.5 + д; }
function chartScale(p, n) {
  let поле, від, до;
  if (/–/.test(p.base)) {
    const [а, б] = p.base.split('–');
    поле = день(p.fact); від = день(а); до = день(б);
  } else {
    поле = число(p.fact); від = 0; до = число(p.base);
  }
  const мін = Math.min(поле, від) - (до - від) * .25, макс = Math.max(поле, до) + (до - від) * .25, x = v => 10 + (v - мін) / (макс - мін || 1) * 380;
  const колір = n === 'minus' ? '#B4502C' : '#3F7A28';
  const смуга = /–/.test(p.base) ? `<rect x="${x(від)}" y="48" width="${x(до) - x(від)}" height="16" rx="8" fill="#9CBF8B" opacity=".55"/><text x="${(x(від) + x(до)) / 2}" y="30" font-size="10" text-anchor="middle" fill="#34492E" font-weight="800">вікно · ${h(p.base)}</text>`
    : `<path d="M${x(до)} 36V76" stroke="#22331A" stroke-width="2"/><text x="${x(до)}" y="30" font-size="10" text-anchor="middle" fill="#34492E" font-weight="800">межа · ${h(p.base)}</text>`;
  return `<svg viewBox="0 0 400 112" class="chart-svg" style="height:112px" preserveAspectRatio="none"><rect x="10" y="48" width="380" height="16" rx="8" fill="#EDF0E7"/>${смуга}<circle cx="${x(поле)}" cy="56" r="6" fill="${колір}"/><text x="${x(поле)}" y="92" font-size="10" text-anchor="middle" fill="${колір}" font-weight="800">поле · ${h(p.fact)}</text></svg>`;
}
// Зони відбору смугами за площею: колір — стан елемента в зоні (DEC-082: висновок по зоні, поле — сума зон).
const КОЛІР_ЗОНИ = {'обмежує': '#C46A4E', 'незначна втрата': '#E3B98F', 'достатньо': '#8FB37A', 'не виміряно': '#D9DED4'};
function chartZones(p) {
  const всього = p.zones.reduce((с, з) => с + (Number(з.га) || 0), 0) || 1;
  const смуги = p.zones.map(з => `<div class="фп-зона" title="Зона ${h(з.зона)} · ${h(String(з.га).replace('.', ','))} га · ${h(з.показ || 'не виміряно')} · ${h(з.стан)}"><i style="width:${Math.max(2, 100 * (Number(з.га) || 0) / всього)}%;background:${КОЛІР_ЗОНИ[з.стан] || '#D9DED4'}"></i><span>${p.zones.length > 1 ? 'Зона ' + h(з.зона) + ' · ' : ''}${h(з.показ || 'не виміряно')}</span></div>`).join('');
  return `<div class="фп-зони">${смуги}</div><div class="small-cap" style="margin-top:6px">${h(p.fact)}</div>`;
}
function chartValue(p) {
  return `<div style="height:112px;display:grid;place-items:center;text-align:center"><div><div style="font:800 26px Georgia,serif;color:#22331A">${h(p.fact)}</div><div class="small-cap">факт поля цього сезону</div></div></div>`;
}
function effectPanel(p, i) {
  const unknown = p.uah_per_ha === null && p.fact === null;
  const low = p.confidence === 'низька';
  const n = p.uah_per_ha < 0 || p.sign === 'NEGATIVE' ? 'minus' : (p.uah_per_ha === null ? 'none' : 'plus');
  const chart = p.zones && p.zones.length ? chartZones(p)
    : p.fact === null
    ? (p.bring ? `<div style="height:112px;display:grid;place-items:center"><button class="text-link" onclick="ФП.відкрити_шухляду(${i})">${h(p.bring_label || 'Що принести')} ↗</button></div>` : '')
    : p.chart === 'scale' ? chartScale(p, n)
    : p.chart === 'bars' ? chartBars(p, n, p.kind === 'сценарій_зміни' ? ['Після зміни', 'Основа'] : undefined) : chartValue(p);
  const тонни = p.t_ha !== null && p.t_ha !== undefined && p.money_type;
  const гроші = p.uah_per_ha !== null
    ? `<div class="effect-money ${n}">${fmt(p.uah_per_ha)} <span style="font-size:12px;font-weight:650">грн/га</span></div>`
    : тонни ? `<div class="effect-money ${p.t_ha < 0 ? 'minus' : p.t_ha > 0 ? 'plus' : 'none'}">${(p.t_ha > 0 ? '+' : p.t_ha < 0 ? '−' : '') + Math.abs(p.t_ha).toFixed(2).replace('.', ',')} <span style="font-size:12px;font-weight:650">т/га · у гривнях не оцінено</span></div>`
    : p.money_empty ? `<div class="effect-money none" style="font-size:14px;line-height:1.35">${h(p.money_empty)}</div>`
    : p.money_type ? `<div class="effect-money none">немає даних</div>`
    : `<div class="effect-money none" style="font-size:15px">гроші не оцінюються</div>`;
  const стан = {POSITIVE: ['сприятливо', 'green'], NEGATIVE: ['обмежує', 'red'], NEUTRAL: ['без помітного ефекту', 'gray']}[p.sign] || ['не встановлено', 'gray'];
  const впевн = p.uah_per_ha !== null ? chip(p.confidence + ' впевненість', p.confidence === 'висока' ? 'green' : 'yellow')
    : p.money_note ? chip('обмеження для інших напрямів', 'gray') : chip(стан[0], стан[1]);
  return `<div class="effect-panel ${low ? 'lowc' : ''}"><div class="effect-left"><div class="effect-no">СКЛАДОВА ${String(i + 1).padStart(2, '0')}</div><h3>${h(p.title)}</h3>${гроші}${впевн}${p.money_type_label ? `<div class="small-cap" style="margin-top:6px">${h(p.money_type_label)}</div>` : ''}</div><div class="effect-chart"><div class="chart-title">${h(p.title)}</div><div class="small-cap">${p.kind === 'сценарій_зміни' ? 'Урожай після зміни / основа, т/га' : p.base ? 'Факт / база порівняння' : 'Факт поля'}</div>${chart}</div><div class="effect-why"><div class="why-label">Що це означає</div><div class="why-stat">${p.fact === null ? '—' : h(p.fact) + (p.base ? ' <span style="color:#889781">проти</span> ' + h(p.base) : '')}</div><div class="effect-explain">${h(p.reason || p.meaning || '')}${p.money_note ? '<br><span style="color:#889781">' + h(p.money_note) + '</span>' : ''}</div><div class="evidence-row"><span>Основа: ${h(p.basis)}</span><button class="text-link" onclick="ФП.відкрити_шухляду(${i})">${unknown && p.bring ? h(p.bring_label || 'Що принести') + ' ↗' : 'Докази ↗'}</button></div></div></div>`;
}

/* ── 04 · розбір причин ──────────────────────────────────────────────── */
function reasonBox(arr, bad) {
  const чинників = arr.length === 1 ? 'чинник' : arr.length >= 2 && arr.length <= 4 ? 'чинники' : 'чинників';
  return `<div class="reason-box"><div class="reason-top ${bad ? 'bad' : ''}"><h3><span style="color:${bad ? 'var(--red)' : 'var(--green)'}">${bad ? '▼' : '▲'}</span>${bad ? 'Ризики та втрати' : 'Переваги'}</h3>${chip(`${arr.length} ${чинників}`, bad ? 'red' : 'green')}</div>${arr.length ? arr.map(r => {
    const nd = r.no_data, без = r.uah_per_ha === null;
    return `<div class="reason-row"><div class="reason-title">${h(r.title)}</div><div class="reason-value ${bad ? 'minus' : ''}" ${без ? 'style="color:#8E9B85;font-size:11px"' : ''}>${nd ? 'немає даних' : без ? 'гроші не оцінено' : fmt(r.uah_per_ha)}<div style="font-size:9px;color:#7F8B76;font-weight:500">${без ? '' : 'грн/га'}</div></div><div class="reason-source">${h(r.basis)}</div><div class="reason-link">${nd ? '<span class="small-cap">що принести</span>' : ''}</div></div>`;
  }).join('') : '<div class="reason-row"><div class="reason-title" style="color:#8E9B85">Підтверджених чинників немає</div></div>'}</div>`;
}

/* ── шухляда доказів ─────────────────────────────────────────────────── */
function відкрити_шухляду(i) { С.шухляда = i; render(); }
function закрити_шухляду(подія) { if (!подія || подія.target.classList.contains('overlay')) { С.шухляда = null; render(); } }
function шухляда_html(card) {
  if (С.шухляда === 'впевненість') return впевненість_html();
  if (С.шухляда === null || !card) return '';
  const p = card.panels[С.шухляда];
  if (!p) return '';
  const д = p.evidence || {};
  const атоми = (д.atoms || []).map(а => `<div class="mini-source">◫ ${h(а.name)} · <b>${h(а.value ?? 'невідомо')}</b> <span class="pill ${а.confidence === 'A' || а.confidence === 'B' ? 'green' : 'yellow'}">${h(а.origin || '')}</span></div>`).join('');
  return `<div class="overlay" onclick="ФП.закрити_шухляду(event)"><aside class="drawer"><div class="drawer-head"><div><span class="section-kicker">Пояснення та докази</span><h2>${h(p.title)}</h2></div><button class="icon-btn" onclick="ФП.закрити_шухляду()">×</button></div><div class="drawer-body">
  <div class="drawer-section"><h3>Про цей показник</h3><div style="font-size:13px;line-height:1.7;color:#53684B">${h(p.meaning || '')}${p.reason ? '<br>' + h(p.reason) : ''}</div></div>
  ${чому_так_html(p)}
  ${p.bring ? `<div class="drawer-section"><h3>${h(p.bring_label || 'Що принести')}</h3><div style="font-size:13px;line-height:1.7;color:#53684B">${h(p.bring)}</div></div>` : ''}
  <div class="drawer-section"><h3>З чого складено</h3>${атоми || '<div class="muted">атомів із значенням для цієї оцінки немає</div>'}${д.comparison_base ? `<div class="mini-source">◧ База порівняння: ${h(д.comparison_base)}</div>` : ''}${p.money_type_label ? `<div class="mini-source">◧ Вид грошей: ${h(p.money_type_label)}${д.money_type_meaning ? ' — ' + h(д.money_type_meaning) : ''}</div>` : ''}</div>
  <div class="drawer-alert">Гроші напрямів між собою не складаються; «немає даних» не дорівнює нулю.</div></div>
  <div class="drawer-footer"><button class="btn primary" onclick="ФП.закрити_шухляду()">Зрозуміло</button></div></aside></div>`;
}

/* «Як визначено впевненість?» (контракт 21.10, Е4.1): звідки висока й низька впевненість у плитках і складових. */
function впевненість_html() {
  const ряд = (н, т) => `<div class="mini-source"><b>${h(н)}</b> — ${h(т)}</div>`;
  return `<div class="overlay" onclick="ФП.закрити_шухляду(event)"><aside class="drawer"><div class="drawer-head"><div><span class="section-kicker">Як читати картки</span><h2>Як визначено впевненість</h2></div><button class="icon-btn" onclick="ФП.закрити_шухляду()">×</button></div><div class="drawer-body">
  <div class="drawer-section"><h3>Звідки береться</h3><div style="font-size:13px;line-height:1.7;color:#53684B">Впевненість кожної складової — від сили доказу напряму на цьому полі: скільки сезонів і полів господарства підтримують оцінку, чи є виміри на самому полі, чи лише модель або перенесене з літератури.</div></div>
  <div class="drawer-section"><h3>Висока й низька</h3>${ряд('Висока', 'сильний або середній доказ: виміряно чи записано на цьому полі й підтверджено сезонами господарства — насичена плитка')}${ряд('Низька', 'слабкий доказ: модель, реаналіз, перенесене з літератури чи припущення за браком запису — світла плитка')}${ряд('Немає даних', 'оцінки немає, і це не нуль: у складовій видно, що принести, щоб вона з’явилась')}</div>
  <div class="drawer-section"><h3>Плитки 2×2</h3><div style="font-size:13px;line-height:1.7;color:#53684B">Рядки — «можна взяти» (плюс) і «втратили» (мінус), колонки — висока й низька впевненість. «Можна взяти» — та сама оцінка, що «втратили», з іншого боку, не сума. «Зробили добре» й «погода забрала» — окремо під клітинками. Гроші різних карток між собою не складаються.</div></div>
  <div class="drawer-alert">Впевненість — не рекомендація: вона каже, наскільки оцінці можна вірити, а не що робити.</div></div>
  <div class="drawer-footer"><button class="btn primary" onclick="ФП.закрити_шухляду()">Зрозуміло</button></div></aside></div>`;
}

/* «Чому так» (вигляд Г5, Е3.6): факти поля → знання, що ввімкнулись → висновок і хто його бере;
   «Чого бракує найбільше» — записи, що відкрили б найбільше оцінок поля. Без чорної скриньки. */
function чому_так_html(p) {
  const ч = p.why;
  if (!ч) return '';
  const факти = (ч.facts || []).map(ф => `<span class="чт-мітка">факт поля</span> ${h(ф.name)} · <b>${h(ф.value ?? 'невідомо')}</b>`).join('<br>');
  const знання = (ч.knowledge || []).map(з => `<span class="чт-мітка знання">механізм</span> ${h(з.name)} <span class="pill ${з.for_decisions === 'так' ? 'green' : 'gray'}">для рішень · ${h(з.for_decisions)}</span> <span class="muted">— бо ${h(з.because)}</span>`).join('<br>')
    + (ч.knowledge_more ? `<br><span class="muted">ще ${ч.knowledge_more} — у розділі «Агрономічні механізми»</span>` : '');
  const в = ч.conclusion || {};
  const крок = (н, назва, тіло) => `<div class="чт-крок"><span class="чт-номер">${н}</span><div class="чт-тіло"><b>${назва}</b><div>${тіло}</div></div></div>`;
  const бракує = ((С.дані.екран || {}).missing_most || []).map(м => `<li><b>${h(м.what)}</b> — відкриє ${м.opens} ${м.opens === 1 ? 'оцінку' : м.opens < 5 ? 'оцінки' : 'оцінок'} у ${м.seasons} ${м.seasons === 1 ? 'сезоні' : 'сезонах'}: ${h((м.cards || []).join(', '))}</li>`).join('');
  return `<div class="drawer-section"><h3>Чому так</h3>
    ${крок(1, 'Факти поля', факти || '<span class="muted">атомів із значенням для цієї оцінки немає</span>')}
    ${крок(2, 'Знання, що ввімкнулись', знання || '<span class="muted">механізмів, які активують ці атоми, у знаннях ще немає</span>')}
    ${крок(3, 'Висновок', `${h(в.text || '')}${в.owner ? `<br><span class="muted">власник висновку: ${h(в.owner)}${(в.taken_by || []).length ? ' · бере: ' + h(в.taken_by.join(', ')) : ''}</span>` : ''}`)}</div>
  ${бракує ? `<div class="drawer-section"><h3>Чого бракує найбільше</h3><ul class="чт-бракує">${бракує}</ul></div>` : ''}`;
}

/* ── збірка екрана ───────────────────────────────────────────────────── */
/* Сторінка поля для звіту (ЗВ-91, слово Власника 29.10): той самий «Фактор поля», але готовою розміткою для друку —
   кілька полів підряд, без шухляд. Стан екрана тимчасово береться на це поле й повертається назад. */
function статично(дані, господарство, поле) {
  const було = Object.assign({}, С, {погода: Object.assign({}, С.погода)});
  Object.assign(С, {дані, господарство, поле, вбудовано: true, сезон: null, картка: null, шухляда: null});
  let html;
  try {
    if (!дані || !дані.є) html = немає_оцінки_html();
    // Без оцінок напрямів друк показує те саме, що вкладка: «Живлення» з аналізу ґрунту (DEC-087 п. 5, DEC-089).
    else if (!(дані.сезони || []).length) html = `${атлас_html() || '<div class="фп-немає"><h2>Оцінок напрямів ще немає</h2><p>Історії врожаїв на полі немає.</p></div>'}${sectionTitle('Загальне по полю')}${contextCards()}`;
    else {
      підготувати_сезон();
      const [рік, культура] = String(С.сезон).split('|');
      const cards = картки();
      С.картка = (cards.find(к => к.money.some(н => н !== null)) || cards[0] || {}).key;
      html = `<div class="фп-рядок">Сезон оцінки: <b>${h(рік)} · ${h(String(культура || '').toLowerCase())}</b></div>
${sectionTitle('Шість напрямів', '<span class="pill bronze">Гроші напрямів не складаються</span>')}
<div class="factor-grid">${cards.map(картка_html).join('')}</div>
${sectionTitle('Загальне по полю')}${contextCards()}`;
    }
  } finally {
    Object.assign(С, було);
  }
  return `<div class="frame">${html}</div>`;
}
/* ── Атлас «Живлення» (погоджений макет 29.10, DEC-087): зони справжніми межами, стан елемента по зоні,
   картка зони з робочим проміжком, гроші двома контурами, орієнтири дій. Порожнє — «не розраховано». ── */
const ЕЛЕМЕНТИ_А = [['pH', 'Кислотність'], ['P', 'Фосфор'], ['K', 'Калій'], ['Mg', 'Магній'], ['S', 'Сірка']];
const СТАН_КОЛІР = {'обмежує': '#C98B67', 'незначна втрата': '#E6CDA4', 'достатньо': '#9DBE8C', 'не виміряно': '#E3E6DE', 'не розраховано': '#E3E6DE'};
const відс_ч = в => String(в).replace('.', ',');
// Дуже обмежує (дуже низький рівень, дуже кисле — DEC-091) — темніше за «обмежує». Відсотки — у кабінеті господарства.
const колір_зони = р => (р && р.дуже ? '#9E5636' : СТАН_КОЛІР[(р || {}).стан] || '#E3E6DE');
const стан_зони = р => (р && р.клас ? р.клас + ' · −' + String(р.відсоток).replace('.', ',') + ' % за дослідами' : (р || {}).стан || 'не розраховано');
const КОМПАС_ТОН = {'планувати': 'bronze', 'перевірити': 'yellow', 'спостерігати': 'green', 'даних недостатньо': 'gray'};
const грн_а = в => (в > 0 ? '+' : в < 0 ? '−' : '') + Math.abs(Math.round(в)).toLocaleString('uk-UA').replace(/ /g, ' ');
function атлас_дані() {
  const а = (С.дані.екран || {}).nutrition_atlas;
  if (!а) return null;
  if (Object.keys(а.сезони || {}).length) {
    // Поле без оцінок напрямів (господарство без звіту): сезон аналізу — останній з урожаєм.
    const с = а.сезони[С.сезон] || а.сезони[Object.keys(а.сезони).sort().pop()];
    return с ? {а, сезон: с, без_історії: false} : null;
  }
  const культури = а.без_історії || [];
  if (!культури.length) return null;
  const с = культури.find(х => х.культура === С.атлас.культура) || культури[0];
  return {а, сезон: с, без_історії: true, культури};
}
function _карта_зон(а, е) {
  const г = а.геометрія, м = а.межі;
  if (!г || !м) return '<div class="атлас-без-карти">не розраховано</div>';
  const [[мш, мд], [бш, бд]] = м, к = Math.cos((мш + бш) / 2 * Math.PI / 180);
  const W = 640, Hh = Math.max(220, Math.min(460, W * (бш - мш) / Math.max((бд - мд) * к, 1e-9)));
  const сх = (бд - мд) * к || 1, сш = бш - мш || 1, мас = Math.min((W - 20) / сх, (Hh - 20) / сш);
  const x = lon => 10 + (lon - мд) * к * мас + ((W - 20) - сх * мас) / 2, y = lat => 10 + (бш - lat) * мас + ((Hh - 20) - сш * мас) / 2;
  const кільця = геом => (геом.type === 'Polygon' ? [геом.coordinates] : геом.type === 'MultiPolygon' ? геом.coordinates : [])
    .map(п => п.map(к_ => 'M' + к_.map(т => x(т[0]).toFixed(1) + ' ' + y(т[1]).toFixed(1)).join('L') + 'Z').join('')).join('');
  const стани = Object.fromEntries((е.зони || []).map(р => [String(р.зона), р]));
  const фігури = г.features.map(ф => {
    const з = String(ф.properties.зона), р = стани[з] || {}, вибр = С.атлас.зона === з;
    const [цш, цд] = ф.properties.центр || [0, 0];
    return `<g class="атлас-зона" onclick="ФП.атлас_зона('${h(з)}')"><path d="${кільця(ф.geometry)}" fill="${колір_зони(р)}" stroke="${вибр ? '#183a2f' : '#fff'}" stroke-width="${вибр ? 3 : 1.5}"/>
      <text x="${x(цд)}" y="${y(цш) - 3}" text-anchor="middle" font-size="13" font-weight="700" fill="#22331A">${h(з)}</text>
      <text x="${x(цд)}" y="${y(цш) + 12}" text-anchor="middle" font-size="10" fill="#33452E">${h((р.показ || '').split(' · ').slice(0, 2).join(' · '))}</text></g>`;
  }).join('');
  return `<svg viewBox="0 0 ${W} ${Hh}" class="атлас-карта" role="img" aria-label="Зони відбору поля">${фігури}</svg>`;
}
function _картка_зони(д, е) {
  const з = (д.а.зони || []).find(х => х.зона === С.атлас.зона) || (д.а.зони || [])[0];
  if (!з) return '';
  const рядки = ЕЛЕМЕНТИ_А.map(([к, н]) => {
    const р = ((д.сезон.елементи[к] || {}).зони || []).find(х => String(х.зона) === з.зона) || {};
    return `<div class="атлас-показник ${к === С.атлас.елемент ? 'є' : ''}"><small>${н}</small><b>${h(з.показ[к] || 'не розраховано')}</b><i style="background:${колір_зони(р)}"></i><span>${h(стан_зони(р))}${((д.сезон.елементи[к] || {}).добре || {}).добре ? ' · перекрито внесенням' : ''}</span></div>`;
  }).join('');
  const р = ((е.зони || []).find(х => String(х.зона) === з.зона) || {}).реостат;
  const реостат = р && р.до ? (() => {
    const макс = Math.max(р.зараз, р.до) * 1.3, п = v => Math.min(100, 100 * v / макс);
    return `<div class="атлас-реостат"><div class="атлас-реостат-верх"><b>Робочий проміжок · ${h(е.назва)}</b><span>${h(String(р.зараз).replace('.', ','))} → ${h(String(р.до).replace('.', ','))} ${h(р.одиниця)}</span></div>
      <div class="атлас-шкала"><i style="left:${п(р.зараз)}%" class="зараз"></i><i style="left:${п(р.до)}%" class="до"></i></div>
      <div class="атлас-реостат-низ"><span>зараз</span><span>достатній рівень</span></div></div>`;
  })() : '';
  return `<div class="атлас-картка-зони"><h3>${д.а.зони.length > 1 ? 'Зона ' + h(з.зона) : 'Поле'} <small>${h(String(з.га).replace('.', ','))} га</small></h3>${рядки}${реостат}</div>`;
}
function _контур(назва, клітинки, підписи) {
  const п = підписи || ['Можна взяти · висока впевненість', 'Можна взяти · низька впевненість', 'Втратили · висока впевненість', 'Втратили · низька впевненість'];
  const к = і => `<div class="money-box ${клітинки[і] ? ['', 'lowpos', 'neg', 'lowneg'][і] : 'unknown'}"><span class="m-label">${п[і]}</span>${клітинки[і] || '<span class="атлас-порожньо">не розраховано</span>'}</div>`;
  return `<div class="атлас-контур"><h3>${назва}</h3><div class="money-matrix">${клітинки.map((_, і) => к(і)).join('')}</div></div>`;
}
// Аналіз ґрунту, пізніший за сезон (DEC-104 п. 3): для того сезону оцінка — гіпотеза з датою аналізу, не виміряний стан.
function гіпотеза_аналізу(дата, рік) {
  if (!дата || !рік || +String(дата).slice(0, 4) <= +рік) return '';
  return `<div class="фп-гіпотеза">Аналіз ґрунту від ${h(String(дата).slice(0, 10).split('-').reverse().join('.'))} — пізніше за сезон ${h(рік)}: для цього сезону оцінка «Живлення» — гіпотеза, а не виміряний стан ґрунту на час урожаю.</div>`;
}
function атлас_html() {
  const д = атлас_дані();
  if (!д) return '';
  const е = д.сезон.елементи[С.атлас.елемент] || д.сезон.елементи.P || Object.values(д.сезон.елементи)[0];
  if (!С.атлас.зона || !(д.а.зони || []).some(з => з.зона === С.атлас.зона)) С.атлас.зона = ((е.зони || []).find(р => р.стан === 'обмежує') || (д.а.зони || [])[0] || {}).зона;
  const можл = д.сезон.можливість || {}, сезону = д.сезон.гроші_сезону || {};
  const плитки = ЕЛЕМЕНТИ_А.map(([к, н]) => {
    const е_ = д.сезон.елементи[к] || {}, м = (можл[к] || {}).грн_га;
    return `<button class="атлас-плитка ${к === С.атлас.елемент ? 'є' : ''}" onclick="ФП.атлас_елемент('${к}')"><small>${н}</small><b>${h(е_.підсумок || 'не розраховано')}</b>
      <span>${(д.сезон.добре || {})[к] ? 'зробили добре ' + грн_а(д.сезон.добре[к]) + ' грн/га' : м ? 'можна взяти ' + грн_а(м) + ' грн/га' : е_.впевненість === 'висока' && !е_.відсоток ? 'власні поля: втрати немає' : е_.відсоток > 0 ? '−' + відс_ч(е_.відсоток) + ' % урожаю' : е_.відсоток === 0 && е_.га_виміряно ? 'нічого не забирає' : е_.га_виміряно === 0 && !(е_.зони || []).some(р => р.стан === 'не розраховано') ? 'не виміряно' : 'не розраховано'}</span>${chip(е_.компас || 'даних недостатньо', КОМПАС_ТОН[е_.компас] || 'gray')}</button>`;
  }).join('');
  // Рядки клітинки — елементи своєї впевненості: висока — з власних полів господарства, низька — з дослідів (DEC-091).
  const впевн = к => (д.сезон.елементи[к] || {}).впевненість;
  const рядки_грн = (об, знак, рівень, підпис = '') => { const е_ = ЕЛЕМЕНТИ_А.filter(([к]) => об[к] && (знак > 0 ? об[к] > 0 : об[к] < 0) && впевн(к) === рівень);
    const сума = е_.reduce((с, [к]) => с + об[к], 0);
    return е_.length ? е_.map(([к, н]) => `<div class="атлас-рядок-грн"><span>${н}${підпис}</span><b>${грн_а(об[к])}</b></div>`).join('')
      + (е_.length > 1 ? `<div class="атлас-рядок-грн разом"><span>Разом</span><b>${грн_а(сума)}</b></div>` : '') : null; };
  const сезон_об = Object.fromEntries(Object.entries(сезону));
  // «Зробили добре» (DEC-091, DEC-092): елемент обмежує, а його вносили; повний плюс — поле не нижче полів без обмеження.
  const добре_об = д.сезон.добре || {};
  // Клітинку оцінено, а грошей у ній немає — нуль, не «не розраховано».
  const нуль = група => ((д.сезон.оцінено || {})[група] ? '<div class="атлас-рядок-грн"><span>нічого</span><b>0</b></div>' : null);
  const можл_об = Object.fromEntries(Object.entries(можл).map(([к, в]) => [к, в.грн_га]));
  const таблиця = `<table class="атлас-таблиця"><thead><tr><th>Зона</th><th>га</th>${ЕЛЕМЕНТИ_А.map(([, н]) => `<th>${н}</th>`).join('')}</tr></thead><tbody>
    ${(д.а.зони || []).map(з => `<tr class="${з.зона === С.атлас.зона ? 'є' : ''}" onclick="ФП.атлас_зона('${h(з.зона)}')"><td>${h(з.зона)}</td><td>${h(String(з.га).replace('.', ','))}</td>
      ${ЕЛЕМЕНТИ_А.map(([к]) => { const р = ((д.сезон.елементи[к] || {}).зони || []).find(х => String(х.зона) === з.зона) || {};
        return `<td><i style="background:${колір_зони(р)}"></i>${h((з.показ[к] || '—').split(' · ').slice(0, 2).join(' · '))}</td>`; }).join('')}</tr>`).join('')}</tbody></table>`;
  const культури = д.без_історії ? `<div class="фп-сезони">${д.культури.map(к => к.культура ? `<button class="фп-сезон ${к.культура === д.сезон.культура ? 'є' : ''}" onclick="ФП.атлас_культура('${h(к.культура)}')"><b>${h(к.культура)}</b><span>${h(String(к.врожай_ц_га).replace('.', ','))} ц/га · типовий урожай</span></button>` : '<span class="фп-тихо">Урожаїв господарства ще немає: відсотки по елементах, гроші — коли з\'являться урожаї й ціни.</span>').join('')}</div>` : '';
  const компас = ЕЛЕМЕНТИ_А.map(([к, н]) => { const е_ = д.сезон.елементи[к] || {};
    return `<div class="атлас-компас ${КОМПАС_ТОН[е_.компас] || 'gray'}"><small>${h((е_.компас || 'даних недостатньо').toUpperCase())}</small><b>${н}</b><span>${h(е_.підсумок || 'не розраховано')}</span></div>`; }).join('');
  return `<section class="атлас" id="пояснення">
    ${sectionTitle('Живлення · ' + (д.без_історії ? 'поле без історії врожаїв' : д.сезон.рік + ' · ' + String(д.сезон.культура).toLowerCase()), `<span class="section-note">${h(д.а.основа)}</span>`)}
    ${культури}
    ${гіпотеза_аналізу(д.а.дата, д.без_історії ? null : д.сезон.рік)}
    <div class="атлас-плитки">${плитки}</div>
    <div class="атлас-два"><div class="атлас-блок"><div class="атлас-блок-верх"><h3>Зони · ${h(е.назва)}</h3><span>${h(е.підсумок)}</span></div>${_карта_зон(д.а, е)}
      <div class="атлас-легенда"><span><i style="background:#9E5636"></i>дуже обмежує</span><span><i style="background:${СТАН_КОЛІР['обмежує']}"></i>обмежує</span><span><i style="background:${СТАН_КОЛІР['незначна втрата']}"></i>незначна втрата</span><span><i style="background:${СТАН_КОЛІР['достатньо']}"></i>достатньо</span></div></div>
      ${_картка_зони(д, е)}</div>
    <div class="атлас-блок">${таблиця}</div>
    ${вегетація_html(д.сезон.вегетація)}
    ${схожі_html(д.сезон.схожі)}
    <div class="атлас-контури">${_контур(д.без_історії ? 'Скільки можна взяти' : 'Втратили в сезоні · можна взяти', [рядки_грн(можл_об, 1, 'висока') || нуль('втрата_в'), рядки_грн(можл_об, 1, 'низька') || нуль('втрата_н'), д.без_історії ? null : рядки_грн(сезон_об, -1, 'висока') || нуль('втрата_в'), д.без_історії ? null : рядки_грн(сезон_об, -1, 'низька') || нуль('втрата_н')])}
      ${д.без_історії ? '' : _контур('Зробили добре', [рядки_грн(добре_об, 1, 'висока') || нуль('плюс_в'), рядки_грн(добре_об, 1, 'низька') || нуль('плюс_н')], ['Висока впевненість', 'Низька впевненість'])}</div>
    <div class="фп-тихо">${(д.а.зони || []).length > 1 ? 'Зони поля різні: кожна оцінюється окремо, поле — сума зон за площею. ' : ''}Гроші — ${h(д.а.правило || '')}. Висока впевненість — з власного поля й полів господарства; низька — зі схожих зон і аналогів господарства, без них — з дослідів; числа й джерела — у кабінеті господарства.</div>
    ${sectionTitle('Орієнтири')}<div class="атлас-компаси">${компас}</div></section>`;
}
// Зони власного поля за супутником (DEC-095): урожай розкладено по зонах за вегетацією в пік культури.
const НАЗВИ_ЕЛ = Object.fromEntries(ЕЛЕМЕНТИ_А.map(([к, н]) => [к, н.toLowerCase()]));
function вегетація_html(в) {
  if (!в || !(в.зони || []).length) return '';
  const дата = (в.дати || []).length ? в.дати.length + ' знімки за сезон · ' + (в.фази || []).join(', ') : String(в.дата || '').split('-').reverse().join('.');
  const рядки = в.зони.map(з => `<tr><td>${h(з.зона)}</td><td>${h(String(з.ndre).replace('.', ','))}</td>
    <td>${з.зона === в.найкраща_зона ? 'найкраща зона' : h(String(Math.round((з.проти_найкращої || 0) * 100))) + ' %'}</td>
    <td>${з.недобір_відс ? '−' + h(String(з.недобір_відс).replace('.', ',')) + ' %' : '—'}</td>
    <td>${з.причина ? h(з.причина) : h((з.через || []).map(к => НАЗВИ_ЕЛ[к] || к).join(', ') || '—')}</td></tr>`).join('');
  return `<div class="атлас-блок"><div class="атлас-блок-верх"><h3>Зони поля за супутником · ${h(дата)}</h3><span>Sentinel-2 · середній NDRE за сезон · ${в.без_числа ? h(в.без_числа) + ' — власного числа немає' : 'висока впевненість'}</span></div>
    <table class="атлас-таблиця"><thead><tr><th>Зона</th><th>NDRE за сезон</th><th>Проти найкращої</th><th>Недобір</th><th>Чим зона гірша</th></tr></thead><tbody>${рядки}</tbody></table>
    <div class="фп-тихо">Урожай поля розкладено по зонах за вегетацією за весь сезон — слабкий старт і раннє дозрівання враховано; недобір стабільно слабшої зони ділиться між елементами, якими вона гірша за найкращу, пропорційно відсоткам дослідів.${(в.без_низин || []).length ? ' Зони в низині (' + h(в.без_низин.join(', ')) + ') не враховано: там слабкість може бути від води.' : ''}</div></div>`;
}
// Поле проти схожих зон господарства (DEC-097): та сама культура й рік, схожа крива сезону, елементи там не обмежують.
function схожі_html(с) {
  if (!с) return '';
  const ч = х => h(String(х).replace('.', ','));
  const висновок = с.причина ? h(с.причина) + ' — числа немає'
    : с.втрата_відс ? 'стабільно слабше — недобір −' + ч(с.втрата_відс) + ' % ділиться між елементами пропорційно відсоткам дослідів'
    : 'не слабше за схожі — втрати не видно';
  return `<div class="атлас-блок"><div class="атлас-блок-верх"><h3>Поле проти схожих зон господарства</h3><span>низька впевненість · ${висновок}</span></div>
    <table class="атлас-таблиця"><thead><tr><th>Схожих зон</th><th>З полів</th><th>Поле проти схожих</th><th>Що обмежує поле</th></tr></thead>
    <tbody><tr><td>${h(с.зон)}</td><td>${h(с.полів)}</td><td>${с.недобір_відс > 0 ? '−' + ч(с.недобір_відс) : '+' + ч(-с.недобір_відс)} %</td><td>${h((с.через || []).map(к => НАЗВИ_ЕЛ[к] || к).join(', '))}</td></tr></tbody></table>
    <div class="фп-тихо">Схожі — зони інших полів тієї самої культури й року з такою самою формою кривої сезону (однаково стартували, набирали й дозрівали), де ці елементи виміряні й не обмежують. Число — лише коли поле слабше чи не слабше за схожі в більшості сезонів.</div></div>`;
}
/* ── Деталь «Ротація» (погоджений макет 31.10, DEC-104): смуга років із культурами й урожаєм, оцінка сезону,
   урожай проти звичного на полі й медіани господарства, гроші сезону, порушення по роках, правило й джерела.
   Оцінка минулих сезонів — без рекомендацій; гроші різних років і пелюсток не складаються. ── */
const рт_ч = (в, з = 2) => в === null || в === undefined ? '—' : Number(в).toFixed(з).replace('.', ',');
function рт_сезон(ключ) {
  const к = (С.дані.екран.cards_by_season[ключ] || []).find(х => х.key === 'ротація');
  const панелі = (к || {}).panels || [];
  const втрати = панелі.filter(п => п.uah_per_ha < 0);
  const ризики = панелі.filter(п => п.title !== 'Ротація без порушень' && (п.uah_per_ha === null || п.uah_per_ha === undefined));
  const відс = п => ((String(п.fact || '').match(/−([\d,]+) %/) || [])[1]);
  if (втрати.length) return {к, клас: 'втрата', мітка: '−' + (відс(втрати[0]) || '') + ' % · оцінка', головна: втрати[0], втрати, ризики};
  if (ризики.length) return {к, клас: 'ризик', мітка: 'Ризик без числа', головна: ризики[0], втрати, ризики};
  if (панелі.some(п => п.uah_per_ha === 0)) return {к, клас: 'чисто', мітка: 'Без виявлених втрат', головна: панелі[0], втрати, ризики};
  return {к, клас: 'немає', мітка: панелі.length ? 'Немає попередника' : 'Немає оцінки', головна: панелі[0], втрати, ризики};
}
// Текст під заголовком — без повтору назви ситуації: «Соя 2-й рік поспіль · −7,3 % урожаю» → «−7,3 % урожаю».
function рт_решта(п) {
  const ф = String((п || {}).fact || ''), т = String((п || {}).title || '');
  return ф.startsWith(т) ? ф.slice(т.length).replace(/^ · /, '') : ф;
}
function рт_смуги(значення) {
  const макс = Math.max(...значення.map(в => в.v || 0)) || 1;
  return значення.map(в => `<div class="рт-смуга ${в.к}"><i style="width:${в.v ? Math.max(4, в.v / макс * 100) : 0}%"></i></div>`).join('');
}
function ротація_html() {
  const д = С.дані.екран.rotation_detail;
  if (!д || !(д.сезони || []).length) return '';
  const вибраний = д.сезони.find(с => с.ключ === С.сезон) || д.сезони[д.сезони.length - 1];
  const ст = рт_сезон(вибраний.ключ);
  const смуга = д.сезони.map(с => { const с_ = рт_сезон(с.ключ);
    return `<button class="рт-рік ${с.ключ === вибраний.ключ ? 'є' : ''}" onclick="ФП.ротація_сезон('${h(с.ключ)}')"><span class="рт-рік-верх"><b>${с.рік}</b><i class="рт-крапка ${с_.клас}"></i></span>
      <span class="рт-культура">${h(с.культура)}</span><span class="рт-урожай">${с.урожай_т_га ? `<b>${рт_ч(с.урожай_т_га)}</b> т/га` : 'Не зібрано'}</span>
      <span class="рт-мітка ${с_.клас}">${с.урожай_т_га || с_.клас !== 'немає' ? h(с_.мітка) : 'Урожаю ще немає'}</span></button>`; }).join('');
  const м = (ст.к || {}).money || [null, null, null, null];
  const втрачено = ст.втрати.reduce((с, п) => с + п.uah_per_ha, 0);
  const головна = ст.головна || {};
  const верх = `<div class="рт-два"><div class="рт-висновок"><small>${вибраний.рік} · ${h(вибраний.культура.toUpperCase())} · ${{втрата: 'виявлено вплив', ризик: 'ризик без числа', чисто: 'порушень не виявлено', немає: 'немає оцінки'}[ст.клас]}</small>
      <h3>${h(головна.title || 'Ротацію не оцінено')}</h3><p>${h(рт_решта(головна) || 'Попереднього року в історії поля немає.')}${ст.втрати.length ? '. Оцінка впливу ротації на урожай сезону, а не вся різниця врожайності.' : ''}</p>
      <div class="рт-мітки">${головна.confidence ? `<span class="рт-чип ${головна.confidence === 'висока' ? 'висока' : ''}">${h(головна.confidence)} впевненість</span>` : ''}${головна.basis ? `<span class="рт-чип">${h(String(головна.basis).split(' · ')[0])}</span>` : ''}</div></div>
    <div class="рт-сума ${ст.втрати.length ? '' : 'тихо'}"><small>Втратили в сезоні · оцінка ротації</small><b>${ст.втрати.length ? fmt(втрачено) : 'не розраховано'}${ст.втрати.length ? ' <span>грн/га</span>' : ''}</b>
      <p>${ст.втрати.length ? 'Частка втрати, пов\'язана з порушенням ротації; не вся різниця врожайності.' : ст.клас === 'ризик' ? 'Ризик є, відсотка втрати в джерелах немає.' : ст.клас === 'чисто' ? 'Повтору, короткої перерви й поганого попередника немає.' : ''}</p></div></div>`;
  const ряди = д.сезони.map(с => `<div class="рт-ряд ${с.ключ === вибраний.ключ ? 'є' : ''}"><span><b>${с.рік}</b><small>${h(с.культура)}</small></span>
    ${с.урожай_т_га ? `<div class="рт-смуги">${рт_смуги([{к: 'факт', v: с.урожай_т_га}, {к: 'звичний', v: с.звичний_т_га}, {к: 'господарство', v: с.медіана_господарства_т_га}])}</div><em>${рт_ч(с.урожай_т_га)} т/га</em>`
      : '<div class="рт-смуги рт-тихо">урожай не внесено</div><em>—</em>'}</div>`).join('');
  const орієнтири = вибраний.урожай_т_га ? [['Фактичний урожай', 'факт', вибраний.урожай_т_га], ['Звично для цієї культури на полі · інші сезони', 'звичний', вибраний.звичний_т_га], ['Медіана господарства того року', 'господарство', вибраний.медіана_господарства_т_га]]
    .map(([н, к, в]) => `<div class="рт-орієнтир"><span>${н}</span><b>${рт_ч(в)} т/га</b><div class="рт-смуга ${к}"><i style="width:${в ? Math.max(4, в / Math.max(вибраний.урожай_т_га, вибраний.звичний_т_га || 0, вибраний.медіана_господарства_т_га || 0) * 100) : 0}%"></i></div></div>`).join('') : '<p class="рт-тихо">Урожаю цього сезону ще немає — оцінки немає.</p>';
  const кл = (н, і, клас) => `<div class="рт-клітинка ${м[і] === null ? 'порожньо' : клас}"><small>${н}</small><b>${м[і] === null ? 'не розраховано' : fmt(м[і])}</b>${м[і] === null ? '' : '<span>грн/га</span>'}</div>`;
  const порушення = д.сезони.map(с => ({с, ст: рт_сезон(с.ключ)})).filter(х => х.ст.втрати.length || х.ст.ризики.length)
    .map(({с, ст: с_}) => [...с_.втрати, ...с_.ризики].map(п => `<div class="рт-порушення"><span>${с.рік}</span><div><b>${h(п.title)}</b><small>${п.uah_per_ha < 0 ? h(String(п.fact).split(' · ').slice(1).join(' · ')) + ' · ' + h(п.confidence || '') + ' впевненість' : 'ризик без числової оцінки'}</small></div><em class="${п.uah_per_ha < 0 ? 'втрата' : 'ризик'}">${п.uah_per_ha < 0 ? fmt(п.uah_per_ha) + ' грн/га' : 'без суми'}</em></div>`).join('')).join('');
  const чинники = ((ст.к || {}).drivers || []).map(ч => `<div class="рт-чинник"><span>${h(ч.label)}</span><b>${h(ч.value || ч.unknown_text || '—')}</b></div>`).join('');
  const підстави = [...ст.втрати, ...ст.ризики].map(п => `<li><b>${h(п.title)}</b> — ${h(п.basis || '')}</li>`).join('') || '<li>Порушень ротації в цьому сезоні не виявлено.</li>';
  const джерела = (д.джерела || []).map(дж => `<li><b>${h(дж.що)}</b> — ${h(дж.звідки)}${дж.посилання ? ` · <a href="${h(дж.посилання)}" target="_blank" rel="noopener">джерело</a>` : ''}</li>`).join('');
  return `<section class="рт" id="пояснення">
    ${sectionTitle('Ротація та вибір культури', `<span class="section-note">Оцінка минулих сезонів · межа ${String(д.межа_відс).replace('.', ',')} % на сезон</span>`)}
    <div class="рт-смуга-років">${смуга}</div>
    <div class="рт-легенда"><span><i class="рт-крапка втрата"></i>оцінена втрата</span><span><i class="рт-крапка ризик"></i>ризик без числа</span><span><i class="рт-крапка чисто"></i>не виявлено порушень</span><span><i class="рт-крапка немає"></i>немає оцінки</span></div>
    ${верх}
    <div class="рт-два"><div class="рт-блок"><h3>Урожай кожного сезону</h3><p class="рт-тихо">Факт, звичний рівень цієї культури на полі й медіана господарства того року</p>${ряди}
      <div class="рт-легенда"><span><i class="рт-лінія факт"></i>урожай сезону</span><span><i class="рт-лінія звичний"></i>звичний на цьому полі</span><span><i class="рт-лінія господарство"></i>медіана господарства</span></div>
      <p class="рт-примітка">Кожен рядок має свою шкалу: тонни різних культур між собою не порівнюються.</p></div>
      <div class="рт-блок"><h3>Сезон ${вибраний.рік} у трьох орієнтирах</h3><p class="рт-тихо">Порівняння врожайності, а не доказ причини відхилення</p>${орієнтири}
      <p class="рт-примітка">Різниця між урожаєм і звичним рівнем не прирівнюється до втрати від ротації.</p></div></div>
    <div class="рт-два"><div class="рт-блок"><h3>Гроші ротації · ${вибраний.рік}</h3><p class="рт-тихо">Оцінки сезону, грн/га; не підсумок усіх пелюсток</p>
      <div class="рт-клітинки">${кл('Втратили · висока впевненість', 2, 'втрата')}${кл('Втратили · низька впевненість', 3, 'втрата')}${кл('Можна взяти · висока впевненість', 0, 'можна')}${кл('Можна взяти · низька впевненість', 1, 'можна')}</div>
      <p class="рт-примітка">«Можна взяти» — та сама оцінка з іншого боку, не окремий ефект. Невідоме не дорівнює нулю.</p></div>
      <div class="рт-блок"><h3>Що в сезоні</h3><p class="рт-тихо">Факти з історії поля</p>${чинники}</div></div>
    ${порушення ? `<div class="рт-блок"><h3>Порушення по роках</h3><p class="рт-тихо">Суми — за кожен сезон окремо; роки між собою не складаються</p>${порушення}</div>` : ''}
    <div class="рт-блок рт-джерела"><h3>Правило і джерела</h3>
      <details><summary>Чому цей сезон отримав такий висновок</summary><ul>${підстави}</ul></details>
      <details><summary>Як встановлюються впевненість і межа ${String(д.межа_відс).replace('.', ',')} %</summary><p>${h(д.правило || '')}</p></details>
      <details><summary>Публікації та зовнішні посилання</summary><ul>${джерела}</ul></details></div>
  </section>`;
}
function ротація_сезон(ключ) { обрати_сезон(ключ); С.картка = 'ротація'; render(); }

/* ── Деталі «Сівби», «Гібрида і норми», «Захисту», «Обробітку» (погоджений макет 31.10, DEC-105): та сама рамка, що
   «Ротація» — смуга сезонів, висновок сезону з грошима, зміст пелюстки, клітинки й факти, основа й джерела.
   Поле без журналу — одне «не розраховано» і що принести. ── */
const ДЕТАЛІ = {
  сівба: {назва: 'Сівба та строки', підзаг: 'Де строк сівби відхилився від сприятливого вікна і що було з водою'},
  гібрид: {назва: 'Гібрид / сорт і норма висіву', підзаг: 'Вибір гібрида й норми проти результату поля'},
  захист: {назва: 'Захист', підзаг: 'Які механізми дії повторювались і що можна оцінити в грошах'},
  обробіток: {назва: 'Обробіток і трафік', підзаг: 'Операції обробітку по сезонах і ризики для поля'},
};
function пд_картка(ключ, пелюстка) { return (С.дані.екран.cards_by_season[ключ] || []).find(х => х.key === пелюстка); }
function пд_стан(к) {
  if (!к || к.state === 'немає даних' && !(к.money || []).some(в => в !== null)) return {клас: 'немає', мітка: 'Немає оцінки'};
  const м = к.money || [];
  if (м.some(в => в !== null && в < 0)) return {клас: 'втрата', мітка: 'Є модельна оцінка'};
  if ((к.panels || []).some(п => п.kind === 'ризик' && п.title && !/немає|дотримано/.test(п.title))) return {клас: 'ризик', мітка: 'Ризик без числа'};
  if (м.some(в => в === 0)) return {клас: 'чисто', мітка: 'Оцінка 0 грн/га'};
  if ((к.panels || []).length) return {клас: 'чисто', мітка: 'Без виявлених ризиків'};
  return {клас: 'немає', мітка: 'Немає оцінки'};
}
const пд_чинник = (к, назва) => ((к && к.drivers) || []).find(ч => ч.label === назва) || {};
function пд_сівба(к, ключ) {
  const вікно = (к.panels || []).find(п => п.kind === 'd2_вікно') || {};
  const м = String(вікно.reason || вікно.fact || '').match(/(\d\d)\.(\d\d)–(\d\d)\.(\d\d)/);
  const дата = String(пд_чинник(к, 'Дата сівби').value || '').match(/(\d\d)\.(\d\d)/);
  let шкала = '<p class="рт-тихо">Дати сівби чи вікна немає — шкалу не побудовано.</p>';
  if (м && дата) {
    const д = (дд, мм) => (+мм - 1) * 30.4 + +дд, в0 = д(м[1], м[2]), в1 = д(м[3], м[4]), дс = д(дата[1], дата[2]);
    const мін = Math.min(в0, дс) - 15, макс = Math.max(в1, дс) + 15, x = в => (в - мін) / (макс - мін) * 100;
    шкала = `<div class="пд-шкала"><i class="пд-вікно" style="left:${x(в0)}%;width:${x(в1) - x(в0)}%"></i><i class="пд-дата" style="left:${x(дс)}%"></i></div>
      <div class="рт-легенда"><span><i class="рт-крапка втрата"></i>сівба ${дата[0]}</span><span><i class="рт-лінія звичний" style="background:#9ED0C0"></i>вікно ${м[1]}.${м[2]}–${м[3]}.${м[4]}</span></div>
      <p class="рт-примітка">${h(вікно.reason || '')} Шкала — календарні дні, не урожай.</p>`;
  }
  const мод = (С.дані.екран.season_model || {})[ключ], кр = (мод || {}).критична || {};
  const модель = (к.panels || []).find(п => п.kind === 'модель_строку');
  const вода = (к.panels || []).find(п => п.kind === 'вода_дефіцит_критична');
  return `<div class="рт-два"><div class="рт-блок"><h3>Дата сівби та сприятливе вікно</h3><p class="рт-тихо">Де на календарі сезону стоїть фактична дата</p>${шкала}</div>
    <div class="рт-блок"><h3>Вода в критичну фазу</h3><p class="рт-тихо">Модель води сезону · незалежно від оцінки строку</p>
      ${кр.eta_etc ? `<div class="пд-велике">${String(Math.round(кр.eta_etc * 1000) / 10).replace('.', ',')} %</div><div class="рт-смуга факт" style="height:9px"><i style="width:${Math.min(100, кр.eta_etc * 100)}%"></i></div>` : ''}
      ${вода ? `<p class="рт-примітка">${h(вода.reason || вода.fact || '')}</p>` : ''}
      ${модель ? `<p class="рт-примітка">${h(модель.fact || модель.reason || '')}</p>` : ''}
      <p class="рт-тихо">Повна модель строку — у вкладці «Сезон поля».</p></div></div>`;
}
function пд_гібрид(к, ключ) {
  const с = ((С.дані.екран.rotation_detail || {}).сезони || []).find(х => х.ключ === ключ) || {};
  const макс = Math.max(с.урожай_т_га || 0, с.звичний_т_га || 0, с.медіана_господарства_т_га || 0) || 1;
  const ряд = (н, кл, в) => `<div class="рт-орієнтир"><span>${н}</span><b>${рт_ч(в)} т/га</b><div class="рт-смуга ${кл}"><i style="width:${в ? Math.max(4, в / макс * 100) : 0}%"></i></div></div>`;
  const власні = (к.panels || []).filter(п => п.kind === 'гібрид_власні_поля');
  return `<div class="рт-два"><div class="рт-блок"><h3>Урожай сезону у трьох орієнтирах</h3><p class="рт-тихо">Рівень результату, а не доказ причини</p>
      ${с.урожай_т_га ? ряд('Фактичний урожай', 'факт', с.урожай_т_га) + ряд('Звично для культури на полі · інші сезони', 'звичний', с.звичний_т_га) + ряд('Медіана господарства того року', 'господарство', с.медіана_господарства_т_га) : '<p class="рт-тихо">Урожаю сезону немає.</p>'}</div>
    <div class="рт-блок"><h3>Гібрид проти інших гібридів того року</h3><p class="рт-тихо">Власні поля господарства · низька впевненість</p>
      ${власні.length ? власні.map(п => `<p class="рт-примітка">${h(п.reason || п.fact || '')}</p>`).join('') : `<p class="рт-тихо">Порівняння з іншими гібридами того року немає — ${h(к.hybrid_compare_absent || 'замало полів (потрібно від двох)')}.</p>`}</div></div>`;
}
function пд_захист(к, ключ) {
  const сезони = Object.keys(С.дані.екран.cards_by_season).sort();
  const стовпці = сезони.map(с => ({с, н: +(пд_чинник(пд_картка(с, 'захист'), 'Обробок за сезон').value) || 0}));
  const макс = Math.max(1, ...стовпці.map(х => х.н));
  const ризики = (к.panels || []).filter(п => п.kind === 'ризик' && п.uah_per_ha === null);
  const гроші = (к.panels || []).filter(п => п.uah_per_ha);
  return `<div class="рт-два"><div class="рт-блок"><h3>Програма захисту за сезонами</h3><p class="рт-тихо">Кількість проходів обприскувача, не препаратів</p>
      <div class="пд-стовпці">${стовпці.map(х => `<div class="${х.с === ключ ? 'є' : ''}"><b>${х.н || '—'}</b><i style="height:${х.н / макс * 100}%"></i><span>${х.с.split('|')[0]}</span></div>`).join('')}</div>
      ${гроші.map(п => `<p class="рт-примітка">${h(п.fact || '')} — модель за зовнішнім дослідом, не виміряна втрата на полі.</p>`).join('')}</div>
    <div class="рт-блок"><h3>Ризики стійкості сезону</h3><p class="рт-тихо">Механізми дії · без грошової ціни ризику</p>
      ${ризики.length ? ризики.map(п => `<div class="рт-порушення пд-ризик"><div><b>${h(п.title)}</b><small>${h(п.basis || '')}</small></div><em class="ризик">${h(String(п.fact || '').split('ризик ').pop())}</em></div>`).join('') : '<p class="рт-тихо">Ризиків стійкості в сезоні не виявлено.</p>'}
      <p class="рт-примітка">Обстежень хвороб і бур'янів немає — врятований урожай не рахується.</p></div></div>`;
}
function пд_обробіток(к) {
  const сезони = Object.keys(С.дані.екран.cards_by_season).sort();
  const ряди = сезони.map(с => { const к_ = пд_картка(с, 'обробіток'); return `<div class="рт-порушення"><span>${с.split('|')[0]}</span><div><b>${h(пд_чинник(к_, 'Операції обробітку').value || 'немає запису')}</b><small>${h(с.split('|')[1])}</small></div><em class="${пд_стан(к_).клас === 'ризик' ? 'ризик' : ''}">${h(пд_стан(к_).мітка)}</em></div>`; }).join('');
  const ризики = (к.panels || []).filter(п => п.kind === 'ризик');
  return `<div class="рт-два"><div class="рт-блок"><h3>Операції обробітку по сезонах</h3><p class="рт-тихо">Записи журналу операцій</p>${ряди}</div>
    <div class="рт-блок"><h3>Ризики сезону</h3><p class="рт-тихо">Рівнем ризику · гроші — лише з власних порівнянь господарства (поки замало)</p>
      ${ризики.map(п => `<p class="рт-примітка"><b>${h(п.title)}</b><br>${h(п.basis || '')}</p>`).join('')}
      <p class="рт-тихо">Слідів техніки по ділянках і гранулометрії для порогу щільності в даних немає — карти ущільнення не будуємо.</p></div></div>`;
}
function деталь_html(пелюстка) {
  const о = ДЕТАЛІ[пелюстка], сезони = Object.keys(С.дані.екран.cards_by_season).sort();
  const ключ = сезони.includes(С.сезон) ? С.сезон : сезони[сезони.length - 1];
  const к = пд_картка(ключ, пелюстка);
  if (!к) return '';
  const урожаї = Object.fromEntries(((С.дані.екран.rotation_detail || {}).сезони || []).map(с => [с.ключ, с]));
  const смуга = сезони.map(с => { const с_ = пд_стан(пд_картка(с, пелюстка)), [р, кул] = с.split('|');
    return `<button class="рт-рік ${с === ключ ? 'є' : ''}" onclick="ФП.деталь_сезон('${h(с)}','${пелюстка}')"><span class="рт-рік-верх"><b>${р}</b><i class="рт-крапка ${с_.клас}"></i></span>
      <span class="рт-культура">${h(кул)}</span><span class="рт-урожай">${(урожаї[с] || {}).урожай_т_га ? `<b>${рт_ч(урожаї[с].урожай_т_га)}</b> т/га` : 'Не зібрано'}</span><span class="рт-мітка ${с_.клас}">${h(с_.мітка)}</span></button>`; }).join('');
  const без_журналу = к.state === 'немає даних' && !(к.money || []).some(в => в !== null);
  if (без_журналу) {
    const бракує = (к.bring || []).map(б => б.label || б).join('; ');
    return `<section class="рт" id="пояснення">${sectionTitle(о.назва, `<span class="section-note">${о.підзаг}</span>`)}<div class="рт-смуга-років">${смуга}</div>
      <div class="рт-блок"><h3>Не розраховано</h3><p class="рт-тихо">${пелюстка === 'обробіток' || пелюстка === 'захист' ? 'Записів захисту й обробітку в журналі операцій цього сезону немає.' : 'Гібрида, норми й дати сівби в журналі операцій цього сезону немає.'} Що принести: журнал операцій поля${бракує ? ' — ' + h(бракує) : ''}.</p></div></section>`;
  }
  const м = к.money || [null, null, null, null], втрачено = (м[2] || 0) + (м[3] || 0), є_гроші = м[2] !== null || м[3] !== null;
  const головна = (к.panels || []).filter(п => п.uah_per_ha).sort((а, б) => а.uah_per_ha - б.uah_per_ha)[0]
    || (к.panels || []).find(п => п.kind === 'ризик') || (к.panels || [])[0] || {};
  const кл = (н, і, клас) => `<div class="рт-клітинка ${м[і] === null ? 'порожньо' : клас}"><small>${н}</small><b>${м[і] === null ? 'не розраховано' : fmt(м[і])}</b>${м[і] === null ? '' : '<span>грн/га</span>'}</div>`;
  const зміст = {сівба: пд_сівба, гібрид: пд_гібрид, захист: пд_захист, обробіток: пд_обробіток}[пелюстка](к, ключ);
  const чинники = (к.drivers || []).map(ч => `<div class="рт-чинник"><span>${h(ч.label)}</span><b>${h(ч.value || ч.unknown_text || '—')}</b></div>`).join('');
  const правило = (С.дані.екран.petal_rules || {})[пелюстка];
  const підстави = (к.panels || []).map(п => `<li><b>${h(п.title)}</b> — ${h(п.basis || 'основу не названо')}${п.confidence ? ' · ' + h(п.confidence) + ' впевненість' : ''}</li>`).join('');
  return `<section class="рт" id="пояснення">
    ${sectionTitle(о.назва, `<span class="section-note">${о.підзаг} · оцінка минулих сезонів</span>`)}
    <div class="рт-смуга-років">${смуга}</div>
    <div class="рт-легенда"><span><i class="рт-крапка втрата"></i>є модельна оцінка</span><span><i class="рт-крапка ризик"></i>ризик без числа</span><span><i class="рт-крапка чисто"></i>оцінка 0</span><span><i class="рт-крапка немає"></i>немає оцінки</span></div>
    <div class="рт-два"><div class="рт-висновок"><small>${ключ.replace('|', ' · ').toUpperCase()} · аналіз сезону</small><h3>${h(головна.title || о.назва)}</h3><p>${h(головна.reason || головна.fact || '')}</p>
      <div class="рт-мітки">${головна.confidence ? `<span class="рт-чип ${головна.confidence === 'висока' ? 'висока' : ''}">${h(головна.confidence)} впевненість</span>` : ''}${головна.basis ? `<span class="рт-чип">${h(String(головна.basis).split(' · ')[0])}</span>` : ''}</div></div>
      <div class="рт-сума ${є_гроші && втрачено ? '' : 'тихо'}"><small>Оцінка минулого сезону</small><b>${є_гроші ? (втрачено ? fmt(втрачено) + ' <span>грн/га</span>' : '0 <span>грн/га</span>') : 'не розраховано'}</b>
        <p>${є_гроші && втрачено ? 'Модельна оцінка; «можна взяти» — той самий ефект з іншого боку, не сума.' : пелюстка === 'обробіток' ? 'Грошей поки немає: власних порівнянь з оранкою і без замало.' : ''}</p></div></div>
    ${зміст}
    <div class="рт-два"><div class="рт-блок"><h3>Гроші · ${ключ.split('|')[0]}</h3><p class="рт-тихо">Оцінки сезону, грн/га; не підсумок усіх пелюсток</p>
      <div class="рт-клітинки">${кл('Втратили · висока впевненість', 2, 'втрата')}${кл('Втратили · низька впевненість', 3, 'втрата')}${кл('Можна взяти · висока впевненість', 0, 'можна')}${кл('Можна взяти · низька впевненість', 1, 'можна')}</div></div>
      <div class="рт-блок"><h3>Що в сезоні</h3><p class="рт-тихо">Факти з журналу й історії поля</p>${чинники}</div></div>
    <div class="рт-блок рт-джерела"><h3>Основа оцінки і джерела</h3>
      <details><summary>Чому цей сезон отримав такий висновок</summary><ul>${підстави || '<li>Складових оцінки в сезоні немає.</li>'}</ul></details>
      ${правило && правило.правило ? `<details><summary>Правило господарства</summary><p>${h(правило.правило)}</p></details>
      <details><summary>Публікації та зовнішні посилання</summary><ul>${(правило.джерела || []).map(дж => `<li><b>${h(дж.що)}</b> — ${h(дж.звідки)}${дж.посилання ? ` · <a href="${h(дж.посилання)}" target="_blank" rel="noopener">джерело</a>` : ''}</li>`).join('')}</ul></details>` : ''}</div>
  </section>`;
}
function деталь_сезон(ключ, пелюстка) { обрати_сезон(ключ); С.картка = пелюстка; render(); }
function атлас_елемент(к) { С.атлас.елемент = к; render(); }
function атлас_зона(з) { С.атлас.зона = з; render(); }
function атлас_культура(к) { С.атлас.культура = к; render(); }
function немає_оцінки_html() {
  const чому = С.дані && (С.дані.чому || С.дані.стан);
  return `<div class="фп-немає"><h2>Оцінок напрямів для поля ще немає</h2><p>${h(чому ? 'Причина: ' + чому + '.' : '')} Оцінки напрямів рахуються з історії поля: культури й урожаю за сезонами, а з журналом операцій — і з робіт.</p><p class="фп-тихо">Що вже виміряно на полі — у вкладках «Ґрунт», «Погода» і «Шари».</p></div>`;
}
function render() {
  if (С.вбудовано && (!С.дані || !С.дані.є)) { root.innerHTML = немає_оцінки_html(); return; }
  if (!С.поле || !С.дані) { root.innerHTML = вибір_поля_екран(); return; }
  if (!С.дані.є) { root.innerHTML = вибір_поля_екран('Поле ще не розраховано або його немає: ' + (С.дані.чому || С.дані.стан || '')); return; }
  if (!(С.дані.сезони || []).length) {
    // Оцінок напрямів немає (поле без історії, господарство без звіту): лише «Живлення» з аналізу ґрунту.
    const атлас = атлас_html();
    root.innerHTML = `<main class="frame" id="factor-screen">${С.вбудовано ? '' : hero()}${атлас || '<div class="фп-немає"><h2>Оцінок напрямів ще немає</h2><p>Історії врожаїв на полі немає.</p></div>'}
${sectionTitle('Загальне по полю')}${contextCards()}</main>`;
    return;
  }
  const cards = картки();
  if (!С.картка || !cards.some(к => к.key === С.картка)) С.картка = (cards.find(к => к.mode !== 'unknown') || cards[0] || {}).key;
  const fac = cards.find(к => к.key === С.картка) || cards[0];
  const панелі = fac && fac.panels.length
    ? `<div class="detail-panels">${fac.panels.map((p, i) => effectPanel(p, i)).join('')}</div>`
    : `<div class="empty-view" style="background:white;border:1px solid var(--border);border-radius:13px"><h3>Оцінки немає: ${h(fac ? fac.name : '')}</h3><p>Для цього напряму в сезоні немає ні числа, ні запису, з якого його можна прочитати.</p></div>`;
  const причини = fac && (fac.positives.length || fac.negatives.length)
    ? `<div class="reason-columns">${reasonBox(fac.positives, false)}${reasonBox(fac.negatives, true)}</div>`
    : `<div class="empty-view" style="border:1px solid var(--border);border-radius:12px;background:white"><h3>Переваг і ризиків не встановлено</h3><p>Немає підтверджених даних, щоб їх розділити.</p></div>`;
  root.innerHTML = `<main class="frame" id="factor-screen">${hero()}${смуга_свіжості()}
${sectionTitle('Шість напрямів', '<span class="pill bronze">Гроші напрямів не складаються</span>')}
<div class="factor-grid">${cards.map(картка_html).join('')}</div>
<div class="info-band"><strong>Як читати:</strong> <span>рядки — «можна взяти» (плюс) і «втратили» (мінус), колонки — висока / низька впевненість; світла клітинка — низька впевненість. «Можна взяти» — та сама оцінка, що «втратили», з іншого боку, не сума. <b>«Немає даних» не дорівнює 0.</b> «Зробили добре» й «погода забрала» — окремо під клітинками. Значок на картці — джерело пелюстки; червоний — джерела немає.</span></div>
${sectionTitle('Загальне по полю', '<span class="section-note">Не змінюється при виборі напряму</span>')}
${contextCards()}
${fac && fac.key === 'живлення' && атлас_дані() ? атлас_html() : fac && fac.key === 'ротація' && ротація_html() ? ротація_html() : fac && ДЕТАЛІ[fac.key] && деталь_html(fac.key) ? деталь_html(fac.key) : `<div id="пояснення"></div>${sectionTitle('Пояснення: ' + (fac ? fac.name : ''), `<span class="section-note">${fac ? fac.panels.length : 0} складових</span>`)}
${панелі}`}
${sectionTitle('Переваги · Ризики та втрати', '<span class="section-note">Лише результат цього сезону</span> <button class="btn small" onclick="ФП.відкрити_шухляду(\'впевненість\')">Як визначено впевненість?</button>')}
${причини}
<div class="fine-print">Тексти пояснень складено за шаблонами довідника «Тексти пояснень» без штучного інтелекту. Гроші — валова оцінка в гривнях на гектар, не чистий прибуток; оцінки напрямів між собою не складаються.</div></main>${шухляда_html(fac)}`;
}

document.addEventListener('keydown', п => { if (п.key === 'Escape' && С.шухляда !== null && root && root.isConnected) закрити_шухляду(); });
// Окрема сторінка має #root; у робочому просторі екран малює вкладка картки поля.
document.addEventListener('DOMContentLoaded', () => { if (document.getElementById('root')) завантажити(); });
// `картки` і `стан` — для браузерних перевірок (tests/check_field_factor_browser.js, check_why_browser.js).
return {вбудувати, дані_поля, статично, стилі: обмежити_стилі, значки_джерел, атлас_елемент, атлас_зона, атлас_культура, ротація_сезон, деталь_сезон, гіпотеза_аналізу, обрати_поле, обрати_сезон, обрати_картку, setW, setWY, відкрити_шухляду, закрити_шухляду,
        картки, стан: () => С};
})();
