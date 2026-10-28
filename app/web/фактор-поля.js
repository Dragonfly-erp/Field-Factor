'use strict';
/* Екран «Фактор поля» (план 21.10.2026, Е9).

   Розмітка й класи — з погодженого візуального контракту v0.1
   (`docs/product/implementation/visual/fieldfactor_combined_contract_v0_1.html`):
   ті самі функції малювання (картки, погода по роках, складові, причини,
   шухляда доказів), але дані живі — `/api/фактор-поля`. Нічого не
   вигадується: немає числа — «немає даних» і що принести, ніколи не нуль. */

const С = {поле: null, господарство: null, дані: null, сезон: null, картка: null, шухляда: null,
           погода: {режим: 'rain', база: 10, рік: null}, помилка: null, поля: []};
const root = document.getElementById('root');

function h(s) { return String(s ?? '').replace(/[&<>"']/g, v => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[v])); }
function fmt(n) {
  return n === null || n === undefined ? '—'
    : (n > 0 ? '+' : n < 0 ? '−' : '') + Math.abs(Math.round(n)).toLocaleString('uk-UA').replace(/ /g, ' ');
}
function chip(t, tone) { return `<span class="pill ${tone}">${h(t)}</span>`; }
function sectionTitle(num, title, desc, right = '') {
  return `<div class="section-heading"><div><div class="line-note"><span class="section-index">${h(num)}</span><span class="section-kicker">${h(desc)}</span></div><h2 style="margin-top:11px">${h(title)}</h2></div>${right}</div>`;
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
  if (С.дані && С.дані.є) {
    if (!С.сезон || !С.дані.екран.cards_by_season[С.сезон]) С.сезон = С.дані.обраний_сезон;
    const wy = (С.дані.екран.context || {}).weather_and_yield || {};
    const роки = (wy.роки || []).map(р => р.рік);
    С.погода.рік = роки.includes(+String(С.сезон).split('|')[0]) ? +String(С.сезон).split('|')[0] : роки[роки.length - 1];
  }
  в_адресу();
  render();
}

/* ── вибір поля ───────────────────────────────────────────────────────── */
function вибір_поля_екран(чому) {
  const опції = С.поля.map(п => `<option value="${h(п.ключ)}" ${п.ключ === С.поле ? 'selected' : ''}>${h(п.назва || п.ключ)}</option>`).join('');
  return `<main class="frame"><div class="field-hero"><div><div class="crumbs">Господарства <span>›</span> Поля <span>›</span> Фактор поля</div><h1 class="title-xl">Фактор поля</h1></div></div>
  <div class="empty-view" style="background:white;border:1px solid var(--border);border-radius:13px"><div class="empty-icon">▤</div>
  <h3>${h(чому || 'Оберіть поле')}</h3><p>Шість напрямів економіки поля, погода й урожай по роках, пояснення і причини — для одного поля.</p>
  <div style="display:flex;gap:8px;justify-content:center;margin-top:10px"><select class="btn" id="вибір-поля" style="min-width:240px">${опції || '<option>полів немає</option>'}</select>
  <button class="btn primary" onclick="обрати_поле(document.getElementById('вибір-поля').value)">Відкрити поле</button></div></div></main>`;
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
  const назва = (С.поля.find(п => п.ключ === С.дані.поле) || {}).назва || С.дані.поле;
  const сезони = С.дані.сезони.map(с => `<option value="${h(с.ключ)}" ${с.ключ === С.сезон ? 'selected' : ''}>${h(с.сезон)} · ${h(с.культура)}</option>`).join('');
  const поля = С.поля.map(п => `<option value="${h(п.ключ)}" ${п.ключ === С.дані.поле ? 'selected' : ''}>${h(п.назва || п.ключ)}</option>`).join('');
  const площа = ш.area_ha ? `${String(ш.area_ha).replace('.', ',')} га` : 'площа невідома';
  return `<div class="field-hero"><div><div class="crumbs">Господарства <span>›</span> Поля <span>›</span> Фактор поля</div>
  <h1 class="title-xl">Поле ${h(назва)} <span style="font:700 16px Inter,'Segoe UI',sans-serif;color:#66785C">/ ${h(площа)}</span></h1>
  <div class="hero-info"><span class="hero-item"><span class="ico-box">♧</span> ${h(культура)} · ${h(рік)}</span><span class="hero-divider"></span>
  <span class="hero-item">${ш.field_type ? chip(ш.field_type, /нестаб/i.test(ш.field_type) ? 'yellow' : 'green') : chip('тип поля не встановлено', 'gray')}</span><span class="hero-divider"></span>
  <span class="hero-item"><span style="color:#71846A">Сезон:</span> <select class="btn small" onchange="обрати_сезон(this.value)">${сезони}</select></span>
  ${поля ? `<span class="hero-divider"></span><span class="hero-item"><span style="color:#71846A">Поле:</span> <select class="btn small" onchange="обрати_поле(this.value)">${поля}</select></span>` : ''}</div></div>
  <div class="hero-right"><span class="hero-meta">ДАНІ СТАНОМ НА</span><span class="hero-year">${h(дата_людська(ш.data_as_of))}</span>
  <a class="btn small" href="/#${encodeURIComponent(С.господарство || '')}/поле/${encodeURIComponent(С.дані.поле)}">Паспорт поля ↗</a></div></div>`;
}

function смуга_свіжості() {
  if (С.дані.свіжість !== 'STALE_NOT_RECALCULATED_IN_THIS_SESSION') return '';
  return `<div class="info-band" style="background:#FFF2C9;border-color:#E9D39A"><strong>Оцінка збережена раніше.</strong> Після неї змінились дані або метод — числа можуть відрізнятися від свіжого розрахунку. <a class="text-link" href="/#${encodeURIComponent(С.господарство || '')}/огляд">Перерахувати в огляді господарства →</a></div>`;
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
  const клітинки = card.money.map((n, i) => `<div class="money-box ${n === null ? 'unknown' : ['', 'lowpos', 'neg', 'lowneg'][i]}"><span class="m-label">${['Плюс · висока<br>впевненість', 'Плюс · низька<br>впевненість', 'Мінус · висока<br>впевненість', 'Мінус · низька<br>впевненість'][i]}</span><span class="m-number">${fmt(n)}</span></div>`).join('');
  let результат;
  if (card.mode === 'total') {
    результат = `<div class="result-big"><span class="caps-label">Підсумок</span><span class="result-val ${card.total < 0 ? 'minus' : ''}">${fmt(card.total)}</span></div><div class="result-note">грн/га · ${h(card.money_basis || '')} · складові без перетину</div>`;
  } else if (card.mode === 'unknown') {
    результат = `<div class="result-note">${chip('Немає даних', 'gray')} <span style="font-size:9px">· що принести ↗</span></div>`;
  } else {
    результат = `<div class="caps-label">Окремі складові · не додавати</div>` + card.parts.map(p => `<div class="result-big" style="margin-top:5px"><span style="font-size:10px;color:#71816B">${h(p.label)}</span><strong style="font-size:12px;white-space:nowrap;color:${p.uah_per_ha < 0 ? 'var(--red)' : 'var(--green)'}">${fmt(p.uah_per_ha)}</strong></div>`).join('');
  }
  const чинники = card.drivers.map(d => `<div class="driver"><span title="${h(d.label)}">${h(d.label)}</span><strong ${d.value ? '' : 'style="color:#8E9B85;font-weight:600"'}>${h(d.value || d.unknown_text)}</strong></div>`).join('');
  return `<button class="factor-card ${is ? 'selected' : ''}" onclick="обрати_картку('${h(card.key)}')" aria-pressed="${is}"><div class="factor-top"><span class="factor-name">${h(card.name)}</span></div><div style="margin-top:-5px">${chip(card.state, card.tone)}</div><div><div class="money-head"><span>Економічний вплив</span><span>грн/га</span></div><div class="money-matrix">${клітинки}</div></div><div class="factor-result">${результат}</div><div class="driver-head">З чого складається</div><div class="drivers">${чинники}</div><div class="factor-foot"><span>Інсайтів: ${card.insights}</span><span class="open">${is ? 'Обрано ✓' : 'Розгорнути →'}</span></div></button>`;
}

/* ── 02 · загальне по полю ───────────────────────────────────────────── */
const НАЗВИ_М = ['кві', 'тра', 'чер', 'лип', 'сер', 'вер'];
function wКлюч() { return С.погода.режим === 'rain' ? 'опади' : С.погода.режим === 'rad' ? 'радіація' : 'тепло_' + С.погода.база; }
function wFmt(v) { return v === null || v === undefined ? '—' : Math.round(v).toLocaleString('uk-UA').replace(/ /g, ' '); }
function setW(m, b) { С.погода.режим = m; if (b !== undefined) С.погода.база = b; render(); }
function setWY(y) { С.погода.рік = y; render(); }
function weatherYield(wy) {
  if (!wy || wy.стан !== 'OK') {
    return `<div class="context-card wy"><h3>Погода і врожайність поля по роках</h3><div class="cap">${h((wy && wy.чому) || 'погодного ряду для поля немає')}</div></div>`;
  }
  const ключ = wКлюч(), Y = wy.роки, tot = Y.map(р => (р[ключ] || {}).сезон), med = (wy.медіани[ключ] || {}).сезон;
  const числа = tot.filter(v => v !== null && v !== undefined).concat(med || []);
  const mx = Math.max(...числа, 1) * 1.12, W = 1300, L = 64, R = 24, step = (W - L - R) / Math.max(Y.length, 1), bw = Math.min(46, step * .5);
  const unit = С.погода.режим === 'rain' ? 'мм за квітень–вересень' : С.погода.режим === 'rad' ? 'МДж/м² за квітень–вересень' : 'сума активних температур вище ' + С.погода.база + ' °C';
  const рікС = С.погода.рік;
  const top = Y.map((р, i) => {
    const x = L + i * step + step / 2, v = tot[i], hgt = v ? v / mx * 120 : 0, sel = р.рік === рікС;
    return `<g style="cursor:pointer" onclick="setWY(${р.рік})"><rect x="${x - bw / 2}" y="${140 - hgt}" width="${bw}" height="${hgt}" rx="4" fill="${sel ? '#8A6B2C' : '#C9D6B4'}" ${р.погода_повна ? '' : 'opacity=".55"'}/><text x="${x}" y="${134 - hgt}" text-anchor="middle" font-size="10" fill="#34492E" font-weight="${sel ? 800 : 600}">${wFmt(v)}${р.погода_повна ? '' : '*'}</text></g>`;
  }).join('');
  const medY = 140 - (med || 0) / mx * 120;
  const bot = Y.map((р, i) => {
    const x = L + i * step + step / 2, v = р.урожай_відносний, sel = р.рік === рікС;
    const підпис = `<text x="${x}" y="138" text-anchor="middle" font-size="11" fill="${sel ? '#8A6B2C' : '#6E7B66'}" font-weight="${sel ? 800 : 600}">${р.рік}</text><text x="${x}" y="152" text-anchor="middle" font-size="9.5" fill="#8E9A80">${h(String(р.культура || '—').toLowerCase())}</text>`;
    if (v === null || v === undefined) {
      return `<g style="cursor:pointer" onclick="setWY(${р.рік})"><text x="${x}" y="64" text-anchor="middle" font-size="9.5" fill="#8E9B85">${h(р.стан_урожаю)}</text>${підпис}</g>`;
    }
    const hgt = Math.min(Math.abs(v - 100) * 2.4, 44), up = v >= 100;
    return `<g style="cursor:pointer" onclick="setWY(${р.рік})"><rect x="${x - bw / 2}" y="${up ? 60 - hgt : 60}" width="${bw}" height="${Math.max(hgt, 1)}" rx="3" fill="${up ? (sel ? '#3F7A28' : '#9CBF8B') : (sel ? '#B4502C' : '#E3B3A0')}"/><text x="${x}" y="${up ? 54 - hgt : 74 + hgt}" text-anchor="middle" font-size="10" font-weight="${sel ? 800 : 600}" fill="${up ? '#3F7A28' : '#B4502C'}">${v} %</text>${підпис}</g>`;
  }).join('');
  const рік = Y.find(р => р.рік === рікС) || Y[Y.length - 1];
  const ms = (рік[ключ] || {}).по_місяцях || [], mm = (wy.медіани[ключ] || {}).по_місяцях || [];
  const mmax = Math.max(...ms.filter(v => v !== null), ...mm.filter(v => v !== null), 1) * 1.15, MW = 1300, mstep = (MW - L - R) / 6;
  const months = НАЗВИ_М.map((m, i) => {
    const x = L + i * mstep + mstep / 2, a = (ms[i] || 0) / mmax * 86, b = (mm[i] || 0) / mmax * 86;
    const d = ms[i] === null || ms[i] === undefined ? null : ms[i] - mm[i];
    return `<rect x="${x - 34}" y="${100 - a}" width="30" height="${a}" rx="3" fill="#8A6B2C"/><rect x="${x + 4}" y="${100 - b}" width="30" height="${b}" rx="3" fill="#C9D6B4"/><text x="${x - 19}" y="${94 - a}" text-anchor="middle" font-size="10" fill="#34492E" font-weight="700">${wFmt(ms[i])}</text><text x="${x}" y="116" text-anchor="middle" font-size="11" fill="#6E7B66">${m}</text><text x="${x}" y="130" text-anchor="middle" font-size="10" font-weight="800" fill="${d < 0 ? '#B4502C' : '#3F7A28'}">${d === null ? '' : (d > 0 ? '+' : d < 0 ? '−' : '') + wFmt(Math.abs(d))}</text>`;
  }).join('');
  const btn = (m, t) => `<button class="btn small ${С.погода.режим === m ? 'primary' : ''}" onclick="setW('${m}')">${t}</button>`;
  const неповні = Y.some(р => !р.погода_повна) ? ' · * — рік ще не завершився' : '';
  const урожай_року = рік.урожай_відносний === null || рік.урожай_відносний === undefined ? рік.стан_урожаю : рік.урожай_відносний + ' %';
  return `<div class="context-card wy"><div style="display:flex;justify-content:space-between;align-items:flex-start;gap:12px;flex-wrap:wrap"><div><h3>Погода і врожайність поля по роках</h3><div class="cap">Одна шкала років: угорі погода сезону, під нею урожай цього поля проти господарства · клікніть рік</div></div><div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">${btn('rain', 'Опади')}${btn('heat', 'Тепло')}<select class="btn small" style="padding:5px 8px" onchange="setW('heat',+this.value)">${wy.бази_тепла.map(б => `<option value="${б}" ${С.погода.база === б ? 'selected' : ''}>база ${б} °C</option>`).join('')}</select>${btn('rad', 'Сонячна радіація')}</div></div>
<div class="wy-label">Погода сезону, ${unit} <span style="color:#8A6B2C">· пунктир — медіана ${h(wy.медіана_за_роки)}: ${wFmt(med)}</span>${неповні}</div>
<svg viewBox="0 0 ${W} 146" class="wy-svg" style="height:146px"><path d="M${L} 140H${W - R}" stroke="#D7E2CA"/><path d="M${L} ${medY}H${W - R}" stroke="#8A6B2C" stroke-dasharray="5 4"/>${top}</svg>
<div class="wy-label">Урожайність поля відносно господарства, % <span style="color:#7E8B75">· 100 = середнє господарства того року й культури</span></div>
<svg viewBox="0 0 ${W} 158" class="wy-svg" style="height:158px"><path d="M${L} 60H${W - R}" stroke="#8A6B2C" stroke-dasharray="5 4"/><text x="${L - 8}" y="64" text-anchor="end" font-size="10" fill="#8A6B2C">100</text>${bot}</svg>
<div class="wy-month"><div class="wy-label" style="margin:0 0 2px">${рік.рік} помісячно проти медіани · <span style="color:#8A6B2C">■ ${рік.рік}</span> <span style="color:#9CB487">■ медіана</span> · урожай поля ${h(урожай_року)} · ${h(String(рік.культура || '—').toLowerCase())}</div><svg viewBox="0 0 ${MW} 136" class="wy-svg" style="height:136px"><path d="M${L} 100H${MW - R}" stroke="#D7E2CA"/>${months}</svg></div>
<div class="cap" style="margin-top:6px">Метеоточка поля · добовий ряд ${h(wy.джерело)}; медіана за ${wy.років_у_медіані} років із повним вікном ${h(wy.вікно || 'квітень–вересень')} (${h(wy.медіана_за_роки || '')})</div></div>`;
}
function рядки_контексту(рядки) {
  return рядки.map(р => `<div class="soil-cell"><small>${h(р.label)}</small><span class="val" ${р.value ? '' : 'style="color:#8E9B85;font-size:13px"'}>${h(р.value || р.unknown_text)}</span>${р.zones_range ? `<small style="display:block">по зонах ${h(р.zones_range)}</small>` : ''}</div>`).join('');
}
function contextCards() {
  const к = С.дані.екран.context || {}, wy = к.weather_and_yield || {}, ш = к.header || {};
  const роки = (wy.роки || []);
  const rot = роки.map(р => `<div class="rot-cell"><span>${р.рік}</span><b>${h(р.культура || '—')}</b><i style="background:${р.урожай_відносний === null || р.урожай_відносний === undefined ? '#E2E6DD' : р.урожай_відносний >= 100 ? '#9CBF8B' : '#E3B3A0'}"></i></div>`).join('');
  const ґрунт = (к.ґрунт || []).filter(р => !['Відбір зразків', 'Виміряних зон'].includes(р.label));
  const відбір = (к.ґрунт || []).find(р => р.label === 'Відбір зразків'), зон = (к.ґрунт || []).find(р => р.label === 'Виміряних зон');
  const стаб = к.стабільність || [], мінл = стаб.find(р => р.label === 'Мінливість урожаю');
  const вище = роки.filter(р => р.урожай_відносний !== null && р.урожай_відносний !== undefined);
  const нижче = вище.filter(р => р.урожай_відносний < 100).length;
  return `<div class="context-wide">${weatherYield(wy)}</div><div class="context-grid3">
<div class="context-card"><h3>Ґрунт поля</h3><div class="cap">Аналізи господарства${зон && зон.value ? ' · ' + h(зон.value) : ''}${відбір && відбір.value ? ' · протокол від ' + h(відбір.value) : ' · дату протоколу не записано'}</div><div class="soil-grid">${рядки_контексту(ґрунт)}</div></div>
<div class="context-card"><h3>Тип поля та стабільність</h3><div class="cap">Усі зібрані сезони поля · ${вище.length} ${вище.length === 1 ? 'рік' : 'років'}</div><div style="margin-top:15px">${ш.field_type ? chip(ш.field_type, /нестаб/i.test(ш.field_type) ? 'yellow' : 'green') : chip('тип поля не встановлено', 'gray')}</div>
<div class="stability-main"><strong>${h((мінл && мінл.value) || '—')}</strong><span>мінливість урожаю</span></div>
${стаб.filter(р => р !== мінл).map(р => `<div class="stability-rows"><span>${h(р.label)}</span><strong ${р.value ? '' : 'style="color:#8E9B85"'}>${h(р.value || р.unknown_text)}</strong></div>`).join('')}
<div class="stability-rows"><span>Років нижче господарства</span><strong>${нижче} з ${вище.length}</strong></div></div>
<div class="context-card"><h3>Культури на полі по роках</h3><div class="cap">Колір — урожай вище / нижче господарства</div><div class="rot-grid">${rot}</div></div></div>`;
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
function chartValue(p) {
  return `<div style="height:112px;display:grid;place-items:center;text-align:center"><div><div style="font:800 26px Georgia,serif;color:#22331A">${h(p.fact)}</div><div class="small-cap">факт поля цього сезону</div></div></div>`;
}
function effectPanel(p, i) {
  const unknown = p.uah_per_ha === null && p.fact === null;
  const low = p.confidence === 'низька';
  const n = p.uah_per_ha < 0 || p.sign === 'NEGATIVE' ? 'minus' : (p.uah_per_ha === null ? 'none' : 'plus');
  const chart = p.fact === null
    ? `<div style="height:112px;display:grid;place-items:center;color:#8E9B85;font-size:11px;text-align:center">Графік з'явиться, коли будуть дані${p.bring ? `<br><button class="text-link" style="margin-top:6px" onclick="відкрити_шухляду(${i})">${h(p.bring_label || 'Що принести')} ↗</button>` : ''}</div>`
    : p.chart === 'scale' ? chartScale(p, n)
    : p.chart === 'bars' ? chartBars(p, n, p.kind === 'сценарій_зміни' ? ['Після зміни', 'Основа'] : undefined) : chartValue(p);
  const тонни = p.t_ha !== null && p.t_ha !== undefined && p.money_type;
  const гроші = p.uah_per_ha !== null
    ? `<div class="effect-money ${n}">${fmt(p.uah_per_ha)} <span style="font-size:12px;font-weight:650">грн/га</span></div>`
    : тонни ? `<div class="effect-money ${p.t_ha < 0 ? 'minus' : p.t_ha > 0 ? 'plus' : 'none'}">${(p.t_ha > 0 ? '+' : p.t_ha < 0 ? '−' : '') + Math.abs(p.t_ha).toFixed(2).replace('.', ',')} <span style="font-size:12px;font-weight:650">т/га · у гривнях не оцінено</span></div>`
    : p.money_type ? `<div class="effect-money none">немає даних</div>`
    : `<div class="effect-money none" style="font-size:15px">гроші не оцінюються</div>`;
  const стан = {POSITIVE: ['сприятливо', 'green'], NEGATIVE: ['обмежує', 'red'], NEUTRAL: ['без помітного ефекту', 'gray']}[p.sign] || ['не встановлено', 'gray'];
  const впевн = p.uah_per_ha !== null ? chip(p.confidence + ' впевненість', p.confidence === 'висока' ? 'green' : 'yellow')
    : p.money_note ? chip('обмеження для інших напрямів', 'gray') : chip(стан[0], стан[1]);
  return `<div class="effect-panel ${low ? 'lowc' : ''}"><div class="effect-left"><div class="effect-no">СКЛАДОВА ${String(i + 1).padStart(2, '0')}</div><h3>${h(p.title)}</h3>${гроші}${впевн}${p.money_type_label ? `<div class="small-cap" style="margin-top:6px">${h(p.money_type_label)}</div>` : ''}</div><div class="effect-chart"><div class="chart-title">${h(p.title)}</div><div class="small-cap">${p.kind === 'сценарій_зміни' ? 'Урожай після зміни / основа, т/га' : p.base ? 'Факт / база порівняння' : 'Факт поля'}</div>${chart}</div><div class="effect-why"><div class="why-label">Що це означає</div><div class="why-stat">${p.fact === null ? '—' : h(p.fact) + (p.base ? ' <span style="color:#889781">проти</span> ' + h(p.base) : '')}</div><div class="effect-explain">${h(p.reason || p.meaning || '')}${p.money_note ? '<br><span style="color:#889781">' + h(p.money_note) + '</span>' : ''}</div><div class="evidence-row"><span>Основа: ${h(p.basis)}</span><button class="text-link" onclick="відкрити_шухляду(${i})">${unknown && p.bring ? h(p.bring_label || 'Що принести') + ' ↗' : 'Докази ↗'}</button></div></div></div>`;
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
  return `<div class="overlay" onclick="закрити_шухляду(event)"><aside class="drawer"><div class="drawer-head"><div><span class="section-kicker">Пояснення та докази</span><h2>${h(p.title)}</h2></div><button class="icon-btn" onclick="закрити_шухляду()">×</button></div><div class="drawer-body">
  <div class="drawer-section"><h3>Про цей показник</h3><div style="font-size:13px;line-height:1.7;color:#53684B">${h(p.meaning || '')}${p.reason ? '<br>' + h(p.reason) : ''}</div></div>
  ${чому_так_html(p)}
  ${p.bring ? `<div class="drawer-section"><h3>${h(p.bring_label || 'Що принести')}</h3><div style="font-size:13px;line-height:1.7;color:#53684B">${h(p.bring)}</div></div>` : ''}
  <div class="drawer-section"><h3>З чого складено</h3>${атоми || '<div class="muted">атомів із значенням для цієї оцінки немає</div>'}${д.comparison_base ? `<div class="mini-source">◧ База порівняння: ${h(д.comparison_base)}</div>` : ''}${p.money_type_label ? `<div class="mini-source">◧ Вид грошей: ${h(p.money_type_label)}${д.money_type_meaning ? ' — ' + h(д.money_type_meaning) : ''}</div>` : ''}</div>
  <div class="drawer-alert">Гроші напрямів між собою не складаються; «немає даних» не дорівнює нулю.</div></div>
  <div class="drawer-footer"><button class="btn primary" onclick="закрити_шухляду()">Зрозуміло</button></div></aside></div>`;
}

/* «Як визначено впевненість?» (контракт 21.10, Е4.1): звідки висока й низька впевненість у плитках і складових. */
function впевненість_html() {
  const ряд = (н, т) => `<div class="mini-source"><b>${h(н)}</b> — ${h(т)}</div>`;
  return `<div class="overlay" onclick="закрити_шухляду(event)"><aside class="drawer"><div class="drawer-head"><div><span class="section-kicker">Як читати картки</span><h2>Як визначено впевненість</h2></div><button class="icon-btn" onclick="закрити_шухляду()">×</button></div><div class="drawer-body">
  <div class="drawer-section"><h3>Звідки береться</h3><div style="font-size:13px;line-height:1.7;color:#53684B">Впевненість кожної складової — від сили доказу напряму на цьому полі: скільки сезонів і полів господарства підтримують оцінку, чи є виміри на самому полі, чи лише модель або перенесене з літератури.</div></div>
  <div class="drawer-section"><h3>Висока й низька</h3>${ряд('Висока', 'сильний або середній доказ: виміряно чи записано на цьому полі й підтверджено сезонами господарства — суцільна плитка')}${ряд('Низька', 'слабкий доказ: модель, реаналіз, перенесене з літератури чи припущення за браком запису — штрихована плитка')}${ряд('Немає даних', 'оцінки немає, і це не нуль: у складовій видно, що принести, щоб вона з’явилась')}</div>
  <div class="drawer-section"><h3>Плитки 2×2</h3><div style="font-size:13px;line-height:1.7;color:#53684B">Рядки — плюс і мінус, колонки — висока й низька впевненість. Клітинка бере один вид грошей картки: історію сезону, коли вона є, інакше — можливість наступного. Гроші різних карток між собою не складаються.</div></div>
  <div class="drawer-alert">Впевненість — не рекомендація: вона каже, наскільки оцінці можна вірити, а не що робити.</div></div>
  <div class="drawer-footer"><button class="btn primary" onclick="закрити_шухляду()">Зрозуміло</button></div></aside></div>`;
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
function render() {
  if (!С.поле || !С.дані) { root.innerHTML = вибір_поля_екран(); return; }
  if (!С.дані.є) { root.innerHTML = вибір_поля_екран('Поле ще не розраховано або його немає: ' + (С.дані.чому || С.дані.стан || '')); return; }
  const cards = картки();
  if (!С.картка || !cards.some(к => к.key === С.картка)) С.картка = (cards.find(к => к.mode !== 'unknown') || cards[0] || {}).key;
  const fac = cards.find(к => к.key === С.картка) || cards[0];
  const панелі = fac && fac.panels.length
    ? `<div class="detail-panels">${fac.panels.map((p, i) => effectPanel(p, i)).join('')}</div>`
    : `<div class="empty-view" style="background:white;border:1px solid var(--border);border-radius:13px"><div class="empty-icon">▤</div><h3>Поки немає оцінки: ${h(fac ? fac.name : '')}</h3><p>Для цього напряму в сезоні немає ні числа, ні запису, з якого його можна прочитати. Жодне порожнє значення не замінюємо нулем.</p></div>`;
  const причини = fac && (fac.positives.length || fac.negatives.length)
    ? `<div class="reason-columns">${reasonBox(fac.positives, false)}${reasonBox(fac.negatives, true)}</div>`
    : `<div class="empty-view" style="border:1px solid var(--border);border-radius:12px;background:white"><h3>Причини поки не встановлені</h3><p>Немає підтверджених даних, щоб розділити переваги та ризики.</p></div>`;
  root.innerHTML = `<main class="frame" id="factor-screen">${hero()}${смуга_свіжості()}
${sectionTitle('01', 'Шість напрямів економіки', 'Гроші · грн/га', '<span class="pill bronze">Оцінки напрямів не підсумовуються</span>')}
<div class="factor-grid">${cards.map(картка_html).join('')}</div>
<div class="info-band"><strong>Як читати:</strong> <span>рядки — плюс / мінус; колонки — висока / низька впевненість. Світлі штриховані комірки — низька впевненість. <b>«Немає даних» не дорівнює 0.</b> Клітинка бере один вид грошей картки — історію сезону, а коли її немає, можливість наступного. Складаються лише історичні оцінки різних напрямів; можливі зміни взаємодіють, тому в клітинці — найбільша окрема оцінка.</span></div>
${sectionTitle('02', 'Загальне по полю', 'Єдиний контекст для всіх напрямів', '<span class="section-note">Показники не змінюються при виборі картки</span>')}
${contextCards()}
<div id="пояснення"></div>${sectionTitle('03', 'Пояснення: ' + (fac ? fac.name : ''), 'Від грошей до фактів', `<span class="section-note">${fac ? fac.panels.length : 0} складових · активний напрям</span>`)}
${панелі}
${sectionTitle('04', 'Розбір причин', 'Що підтримує результат і що його погіршує', '<span class="section-note">Лише про результат цього сезону; можливості наступного — у складових</span> <button class="btn small" onclick="відкрити_шухляду(\'впевненість\')">Як визначено впевненість?</button>')}
${причини}
<div class="fine-print">Тексти пояснень складено за шаблонами довідника «Тексти пояснень» без штучного інтелекту. Гроші — валова оцінка в гривнях на гектар, не чистий прибуток; оцінки напрямів між собою не складаються.</div></main>${шухляда_html(fac)}`;
}

document.addEventListener('keydown', п => { if (п.key === 'Escape' && С.шухляда !== null) закрити_шухляду(); });
document.addEventListener('DOMContentLoaded', завантажити);
