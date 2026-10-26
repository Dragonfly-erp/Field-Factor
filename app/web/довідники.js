'use strict';
/* Розділ «Довідники» (план 21.10.2026, Е10) — погоджений візуальний контракт v0.1:
   дерево груп із лічильниками, таблиця з пошуком і сторінками, картка запису
   (джерела, де використовується, історія), додавання й редагування за схемою,
   імпорт Excel/CSV із переглядом змін, вибір записів, перемикач кошиків і
   «Атоми» з мережею зв'язків. Дані — /api/знання-* та /api/атоми-*. */

const Д = {кошик: 'загальна', господарство: null, групи: [], схеми: {}, обраний: 'препарати', сторінка: null,
           пошук: '', зсув: 0, ліміт: 50, сортування: 1, вибрані: new Set(), приховані: new Set(), шухляда: null,
           імпорт: null, фільтр_дерева: '', згорнуті: new Set(), атоми: null, атом: 'урожай_фактичний',
           атом_адреса: 'усі', атом_напрям: 'усі', мережа: null, тост: null};
const root = document.getElementById('root');
const АДРЕСИ = ['усі', 'поле · ядро', "поле · пам'ять", 'погода', 'довідник', 'технологія', 'гроші'];
const НАПРЯМИ = ['усі', 'ротація', 'гібрид і норма', 'сівба', 'живлення', 'захист', 'обробіток', 'погода', 'ґрунт', 'урожайність', 'рельєф'];

function h(s) { return String(s ?? '').replace(/[&<>"']/g, v => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[v])); }
function chip(t, tone) { return `<span class="pill ${tone}">${h(t)}</span>`; }
function множина(n, одна, дві, п_ять) {
  const к = Math.abs(n) % 100, о = к % 10;
  return о === 1 && к !== 11 ? одна : о >= 2 && о <= 4 && (к < 12 || к > 14) ? дві : п_ять;
}
function число(n) { return Number(n || 0).toLocaleString('uk-UA').replace(/\u00a0/g, ' '); }
function toast(t) {
  document.querySelector('.toast')?.remove();
  const el = document.createElement('div'); el.className = 'toast'; el.textContent = t; document.body.appendChild(el);
  setTimeout(() => el.remove(), 3600);
}
const api = (дія, п = {}) => '/api/' + encodeURIComponent(дія) + '?' + new URLSearchParams(Object.entries(п).filter(([, v]) => v !== null && v !== undefined && v !== ''));
async function взяти(дія, п) { return (await fetch(api(дія, п))).json(); }
async function надіслати(дія, тіло) {
  return (await fetch('/api/' + encodeURIComponent(дія), {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(тіло)})).json();
}
function кошик_запиту(ключ) {
  const сх = Д.схеми[ключ] || {};
  return сх.кошик === 'кухня' ? {кошик: 'кухня', господарство: Д.господарство} : {};
}

/* ── дані ─────────────────────────────────────────────────────────────── */
async function завантажити_дерево() {
  const г = typeof обране_господарство === 'function' ? обране_господарство() : null;
  Д.господарство = г && г.ключ;
  Д.господарство_назва = (г && г.назва) || Д.господарство;
  const в = await взяти('знання-схеми', {господарство: Д.господарство});
  Д.групи = в.групи || []; Д.схеми = в.довідники || {};
}
async function завантажити_сторінку() {
  if (Д.обраний === 'види_атомів') { await завантажити_атоми(); return; }
  if (Д.схеми[Д.обраний]?.кошик === 'кухня' && !Д.господарство) { Д.сторінка = {записи: [], усього: 0, назви: {}, без_господарства: true}; return; }
  Д.сторінка = await взяти('знання-записи', {довідник: Д.обраний, пошук: Д.пошук, ліміт: Д.ліміт, зсув: Д.зсув, ...кошик_запиту(Д.обраний)});
}
async function завантажити_атоми() {
  if (!Д.атоми) {
    Д.атоми = ((await взяти('атоми-довідник', {господарство: Д.господарство})).види || [])
      .sort((а, б) => (АДРЕСИ.indexOf(а.адреса) - АДРЕСИ.indexOf(б.адреса)) || String(а.назва).localeCompare(String(б.назва), 'uk'));
  }
  Д.мережа = await взяти('атоми-мережа', {вид: Д.атом});
}
async function обрати_довідник(ключ) {
  Д.обраний = ключ; Д.пошук = ''; Д.зсув = 0; Д.вибрані.clear(); Д.приховані.clear(); Д.шухляда = null;
  history.replaceState(null, '', location.pathname + '#' + encodeURIComponent(ключ));
  render(true); await завантажити_сторінку(); render(); window.scrollTo(0, 0);
}

/* ── дерево ───────────────────────────────────────────────────────────── */
function видимий(д) {
  if (Д.кошик === 'разом') return true;
  return (д.кошик === 'кухня') === (Д.кошик === 'господарство');
}
function дерево() {
  const ф = Д.фільтр_дерева.toLowerCase();
  let html = Д.групи.map(г => {
    const пункти = г.довідники.filter(видимий).filter(д => (г.назва + ' ' + д.назва).toLowerCase().includes(ф));
    if (!пункти.length) return '';
    const згорнута = Д.згорнуті.has(г.назва);
    return `<div><button class="dir-group-head" onclick="згорнути('${h(г.назва)}')">${h(г.назва)} <span>${згорнута ? '▸' : '▾'}</span></button>${згорнута ? '' : пункти.map(д => `<button class="dir-leaf ${Д.обраний === д.ключ ? 'active' : ''}" onclick="обрати_довідник('${h(д.ключ)}')"><span>${h(д.назва)}</span><span class="dir-count">${д.кошик === 'кухня' && !Д.господарство ? '—' : число(д.записів)}</span></button>`).join('')}</div>`;
  }).join('');
  if (Д.кошик !== 'загальна' && 'робочі записи господарства'.includes(ф)) {
    html += `<div><div class="dir-group-head" style="cursor:default">Робочі записи господарства</div><a class="dir-leaf" href="/довідники-господарства" title="Люди, техніка, продукти, загрози, операції, досліди"><span>Люди, техніка, операції, досліди</span><span class="dir-count">↗</span></a></div>`;
  }
  return html || '<div class="muted" style="padding:12px">Нічого не знайдено</div>';
}
function згорнути(г) { Д.згорнуті.has(г) ? Д.згорнуті.delete(г) : Д.згорнуті.add(г); render(); }
function фільтр_дерева(т) { Д.фільтр_дерева = т; const д = document.querySelector('.dir-tree'); if (д) д.innerHTML = дерево(); }
function кошики() {
  const к = (в, т) => `<button class="seg ${Д.кошик === в ? 'on' : ''}" onclick="змінити_кошик('${в}')">${h(т)}</button>`;
  return `<div class="segs">${к('загальна', 'Загальна база')}${к('господарство', Д.господарство || 'Господарство')}${к('разом', 'Разом')}${к('карантин', 'Карантин')}</div>`;
}
async function змінити_кошик(в) {
  if (в === 'карантин') return відкрити_карантин();
  if (Д.кошик === 'карантин') { К.розбір = null; history.pushState(null, '', location.pathname + '#' + encodeURIComponent(Д.обраний)); }
  Д.кошик = в;
  const перший = Д.групи.flatMap(г => г.довідники).find(д => видимий(д) && д.ключ === Д.обраний) ||
                Д.групи.flatMap(г => г.довідники).find(видимий);
  if (перший && перший.ключ !== Д.обраний) await обрати_довідник(перший.ключ); else render();
}
function назва_довідника(ключ) { return (Д.схеми[ключ] || {}).назва || ключ; }

/* ── значення клітинок ───────────────────────────────────────────────── */
function показ(поле, з, назви) {
  if (з === null || з === undefined || з === '') return '';
  if (поле.тип === 'так_ні' || typeof з === 'boolean') return з ? 'так' : 'ні';
  if (поле.тип === 'посилання') return назви[з] || з;
  if (поле.тип === 'посилання_список' && Array.isArray(з)) return з.map(х => назви[х] || х).join(', ');
  if (поле.тип === 'склад' && Array.isArray(з)) return з.map(х => (назви[х.речовина] || х.назва || х.речовина) + (х.концентрація ? ' ' + х.концентрація : '')).join(' + ');
  if (Array.isArray(з)) return з.join(', ');
  if (typeof з === 'object') return Object.entries(з).map(([к, v]) => к + ': ' + v).join('; ');
  if (typeof з === 'number') return з.toLocaleString('uk-UA').replace(/\u00a0/g, ' ');
  return String(з);
}
function поля_схеми(ключ) { return (Д.схеми[ключ] || {}).поля || []; }
function колонки(ключ) {
  const сх = Д.схеми[ключ] || {}, поля = поля_схеми(ключ);
  const ключі = (сх.колонки && сх.колонки.length ? сх.колонки : поля.slice(0, 5).map(п => п.ключ));
  return ключі.map(к => поля.find(п => п.ключ === к)).filter(Boolean);
}

/* ── таблиця ─────────────────────────────────────────────────────────── */
let _затримка = null;
function пошук(т) {
  Д.пошук = т; Д.зсув = 0;
  clearTimeout(_затримка);
  _затримка = setTimeout(async () => {
    await завантажити_сторінку(); render();
    const п = document.querySelector('.dir-toolbar input'); if (п) { п.focus(); п.setSelectionRange(т.length, т.length); }
  }, 300);
}
function таблиця() {
  const с = Д.сторінка || {записи: [], усього: 0, назви: {}};
  if (с.без_господарства) return `<div class="empty-view"><div class="empty-icon">▤</div><h3>Оберіть господарство</h3><p>Це довідник кухні господарства: власні ціни, норми, препарати й сорти. Оберіть господарство у верхньому меню.</p></div>`;
  const кол = колонки(Д.обраний);
  const рядки = (с.записи || []).slice().sort((а, б) => Д.сортування * String(показ(кол[0], а.дані[кол[0].ключ], с.назви)).localeCompare(String(показ(кол[0], б.дані[кол[0].ключ], с.назви)), 'uk'));
  const до = Math.min(Д.зсув + Д.ліміт, с.усього || 0);
  const панель = `<div class="dir-toolbar"><div class="search-wrap"><input placeholder="Пошук у записах…" value="${h(Д.пошук)}" oninput="пошук(this.value)"/></div><div class="relative"><button class="btn" onclick="показати('колонки-вибір')">▥ Колонки <span style="color:#A1AEA0">▾</span></button><div id="колонки-вибір" style="display:none" class="choice-list">${кол.map(к => `<button onclick="сховати_колонку('${h(к.ключ)}')">${Д.приховані.has(к.ключ) ? '☐' : '☑'} ${h(к.назва)}</button>`).join('')}</div></div><button class="btn" onclick="Д.сортування*=-1;render()">↕ Сортувати</button><span class="sep"></span><span class="muted" style="font-size:11px">Клацніть запис, щоб відкрити картку</span></div>`;
  const вибір = Д.вибрані.size ? `<div class="selbar">Вибрано ${Д.вибрані.size} ${множина(Д.вибрані.size, 'запис', 'записи', 'записів')} <button onclick="експорт(true)">Експортувати вибране</button><button onclick="Д.шухляда={вид:'видалити'};render()">Видалити</button><button class="right" onclick="Д.вибрані.clear();render()">Зняти вибір</button></div>` : '';
  const інфо = `<div class="dir-bar-info"><span class="pill soft">${рядки.length} записів на екрані з ${число(с.усього)}</span><span>•</span><span>Закріплено шапку й назву запису</span><span>•</span><span>Джерела — окремі посилання, не індикатори статусу</span></div>`;
  const видимі = кол.filter(к => !Д.приховані.has(к.ключ));
  const тіло = рядки.length ? `<div class="dir-table-wrap"><table class="dir-table"><thead><tr><th><input class="tbl-check" type="checkbox" aria-label="Обрати всі" ${рядки.length && рядки.every(р => Д.вибрані.has(р.ід)) ? 'checked' : ''} onchange="обрати_всі(this.checked)"/></th>${видимі.map((к, і) => `<th onclick="Д.сортування*=-1;render()" ${і === 0 ? 'style="min-width:180px"' : ''}>${h(к.назва)} ↕</th>`).join('')}<th class="num">Джерела</th></tr></thead><tbody>${рядки.map(р => `<tr><td><input type="checkbox" class="tbl-check" ${Д.вибрані.has(р.ід) ? 'checked' : ''} onclick="event.stopPropagation();обрати_рядок('${h(р.ід)}',this.checked)"/></td>${видимі.map((к, і) => { const т = показ(к, р.дані[к.ключ], с.назви); return `<td class="${і === 0 ? 'name-cell' : ''} ${к.тип === 'число' || к.тип === 'ціле' ? 'num' : ''}" onclick="відкрити_запис('${h(р.ід)}')" title="${h(т)}">${h(т.length > 90 ? т.slice(0, 88) + '…' : т)}</td>`; }).join('')}<td class="source-cell num" onclick="відкрити_запис('${h(р.ід)}','джерела')">↗ ${р.джерел} дж.</td></tr>`).join('')}</tbody></table></div>`
    : `<div class="empty-view"><div class="empty-icon">▤</div><h3>${Д.пошук ? 'Не знайдено записів' : 'Довідник поки порожній'}</h3><p>${Д.пошук ? 'Спробуйте інший запит.' : 'Структуру довідника визначено. Додайте запис вручну або імпортуйте файл — кожен запис зберігається з джерелом.'}</p><button class="btn primary" onclick="${Д.пошук ? "пошук('')" : 'відкрити_форму()'}">${Д.пошук ? 'Очистити пошук' : '＋ Додати запис'}</button></div>`;
  const сторінок = Math.max(1, Math.ceil((с.усього || 0) / Д.ліміт)), поточна = Math.floor(Д.зсув / Д.ліміт) + 1;
  const підвал = `<div class="dir-footer"><span>Показано ${с.усього ? число(Д.зсув + 1) + '–' + число(до) : 0} з ${число(с.усього)}${Д.пошук ? ' · за пошуком' : ''}</span><div class="pagination"><button class="pagebtn" ${поточна <= 1 ? 'disabled' : ''} onclick="гортати(-1)">‹</button><button class="pagebtn active">${поточна}</button><span class="muted" style="padding:0 6px">з ${сторінок}</span><button class="pagebtn" ${поточна >= сторінок ? 'disabled' : ''} onclick="гортати(1)">›</button></div><span>На сторінці: ${Д.ліміт}</span></div>`;
  return панель + вибір + інфо + тіло + підвал;
}
function показати(ід) { const е = document.getElementById(ід); if (е) е.style.display = е.style.display === 'none' ? 'block' : 'none'; }
function сховати_колонку(к) { Д.приховані.has(к) ? Д.приховані.delete(к) : Д.приховані.add(к); render(); показати('колонки-вибір'); }
function обрати_рядок(ід, так) { так ? Д.вибрані.add(ід) : Д.вибрані.delete(ід); render(); }
function обрати_всі(так) { (Д.сторінка.записи || []).forEach(р => так ? Д.вибрані.add(р.ід) : Д.вибрані.delete(р.ід)); render(); }
async function гортати(к) { Д.зсув = Math.max(0, Д.зсув + к * Д.ліміт); await завантажити_сторінку(); render(); window.scrollTo(0, 0); }

/* ── картка запису ───────────────────────────────────────────────────── */
async function відкрити_запис(ід, розділ) {
  Д.шухляда = {вид: 'запис', ід, розділ, дані: null}; render();
  Д.шухляда.дані = await взяти('знання-запис', {довідник: Д.обраний, ід, ...кошик_запиту(Д.обраний)});
  render();
}
async function перейти_до(довідник, ід) {
  if (!Д.схеми[довідник]) return;
  await обрати_довідник(довідник);
  if (ід) відкрити_запис(ід);
}
function шухляда_запису() {
  const в = Д.шухляда.дані;
  if (!в) return `<div class="overlay"><aside class="drawer"><div class="drawer-body"><div class="muted">Відкриваю запис…</div></div></aside></div>`;
  if (!в.є) return `<div class="overlay" onclick="закрити(event)"><aside class="drawer"><div class="drawer-body">Запису немає.</div></aside></div>`;
  const р = в.запис, назви = в.назви || {}, поля = поля_схеми(Д.обраний);
  const назва = показ(поля[0] || {}, р.дані.назва || р.дані.код || р.дані[поля[0]?.ключ], назви) || р.ід;
  const властивості = поля.filter(п => р.дані[п.ключ] !== undefined && р.дані[п.ключ] !== null && р.дані[п.ключ] !== '').map(п => {
    let т;
    if (п.тип === 'посилання') т = `<button class="chip-link" onclick="перейти_до('${h(п.на)}','${h(р.дані[п.ключ])}')">${h(показ(п, р.дані[п.ключ], назви))} ↗</button>`;
    else if (п.тип === 'посилання_список') т = (р.дані[п.ключ] || []).map(х => `<button class="chip-link" onclick="перейти_до('${h(п.на)}','${h(х)}')">${h(назви[х] || х)} ↗</button>`).join(' ');
    else т = h(показ(п, р.дані[п.ключ], назви));
    return `<dt>${h(п.назва)}</dt><dd>${т}</dd>`;
  }).join('');
  const джерела = (р.джерела || []).map(д => `<div class="mini-source"><div><b>${h(д.назва)}</b><small>${h(д.коли || '')}</small></div><span><button class="text-link" onclick="перейти_до('джерела','${h(д.джерело)}')">↗</button>${(р.джерела || []).length > 1 ? ` <button class="text-link" style="color:var(--red)" onclick="прибрати_джерело('${h(р.ід)}','${h(д.джерело)}')">прибрати</button>` : ''}</span></div>`).join('') || '<div class="drawer-alert">Запис без джерела — так не має бути.</div>';
  const використання = (в.використовується || []).slice(0, 12).map(у => `<div class="mini-source"><b>${h(назва_довідника(у.довідник))}</b><button class="text-link" onclick="перейти_до('${h(у.довідник)}','${h(у.ід)}')">відкрити ↗</button></div>`).join('') || '<div class="muted">Не використовується в інших довідниках.</div>';
  const історія = (в.історія || []).slice(-12).reverse().map(і => `<div class="change-item"><b>${h(і.дія)}${і.поле ? ' · ' + h(і.поле) : ''}</b>${і.поле ? `<br><small>${h(і.було ?? '—')} → ${h(і.стало ?? '—')}</small>` : ''}<br><small>${h(String(і.коли || '').slice(0, 16).replace('T', ' '))} · ${h(і.хто)}${і.звідки ? ' · ' + h(і.звідки) : ''}</small></div>`).join('');
  return `<div class="overlay" onclick="закрити(event)"><aside class="drawer"><div class="drawer-head"><div><div class="section-kicker">${h(назва_довідника(Д.обраний))} · версія ${h(р.версія || 1)}</div><h2>${h(назва)}</h2>${р.архів ? chip('в архіві', 'gray') : ''}</div><button class="icon-btn" aria-label="Закрити" onclick="Д.шухляда=null;render()">×</button></div>
  <div class="drawer-body"><div style="display:flex;gap:7px;align-items:center;flex-wrap:wrap">${(в.карантин || []).length ? `<button class="btn small" onclick="відкрити_розбір('${h(Д.обраний)}','${h(р.ід)}','${h(в.карантин[0].ключ)}')">Розібрати запис</button>` : ''}<button class="btn small" onclick="відкрити_форму('${h(р.ід)}')">✎ Редагувати</button><button class="btn small" onclick="відкрити_форму('${h(р.ід)}',true)">⧉ Дублювати</button><button class="btn small warn" onclick="Д.вибрані=new Set(['${h(р.ід)}']);Д.шухляда={вид:'видалити'};render()">Видалити</button></div>
  ${ознаки_html(в.ознаки)}
  <div class="drawer-section"><h3>Основні властивості</h3><dl class="kv-list">${властивості}</dl></div>
  <div class="drawer-section" ${Д.шухляда.розділ === 'джерела' ? 'style="background:#FBF7EA"' : ''}><h3>Джерела <span class="count">${(р.джерела || []).length}</span></h3>${джерела}</div>
  <div class="drawer-section"><h3>Де використовується</h3>${використання}</div>
  <div class="drawer-section"><h3>Історія змін <span class="count">редакцій ${(в.редакції || []).length || 1}</span></h3>${історія || '<div class="muted">змін не записано</div>'}</div></div>
  <div class="drawer-footer"><button class="btn" onclick="Д.шухляда=null;render()">Закрити</button><button class="btn primary" onclick="відкрити_форму('${h(р.ід)}')">Редагувати запис</button></div></aside></div>`;
}
/* Три незалежні ознаки запису (контракт 25.10, Е2.2; вигляд З2 «Три незалежні ознаки»): походження,
   предметні перевірки, придатність — окремо. Загального «перевірено» немає. */
const ТОН_ПЕРЕВІРКИ = {'пройдено': 'green', 'не пройдено': 'red', 'не перевірялось': 'gray', 'не застосовується': 'gray', 'застаріло': 'yellow'};
const ТОН_ДОПУСКУ = {'так': 'green', 'частково': 'yellow', 'ні': 'red', 'не застосовується': 'gray'};
function ознаки_html(о) {
  if (!о) return '';
  const п = о.походження, дата = т => String(т || '').slice(0, 16).replace('T', ' ');
  const дд = т => String(т || '').slice(0, 10).split('-').reverse().join('.');
  const перевірки = о.перевірки.map(х => `<tr><td><b>${h(х.назва)}</b>${х.обсяг ? `<br><small>обсяг: ${h(х.обсяг)}</small>` : ''}</td><td>${chip(х.стан, ТОН_ПЕРЕВІРКИ[х.стан] || 'gray')}</td><td>${h(х.підстава || '—')}${х.автор !== 'програма' ? `<br><small class="muted">${h(х.автор)}${х.коли ? ' · ' + h(дата(х.коли)) : ''}${х.версія_запису ? ' · версія запису ' + h(х.версія_запису) : ''}</small>` : ''}</td></tr>`).join('');
  const допуск = о.придатність.map(х => `<tr><td><b>${h(х.назва)}</b></td><td>${chip(х.допуск, ТОН_ДОПУСКУ[х.допуск] || 'gray')}</td><td>${h(х.чому)}</td></tr>`).join('');
  const звідки = `<dl class="ознаки-список"><dt>Як надійшов</dt><dd>${h(п.вид)}${п.хто ? ' · ' + h(п.хто) : ''}${п.коли ? ' · ' + h(дата(п.коли)) : ''}</dd>
    <dt>Джерела</dt><dd>${п.джерела.length ? п.джерела.map(h).join('<br>') : '—'}</dd>
    ${п.реєстри.length ? `<dt>Реєстр серед джерел</dt><dd>${п.реєстри.map(h).join('<br>')}<br><small class="muted">Назва реєстру — ознака джерела, а не перевірка чинності реєстрації.</small></dd>` : ''}</dl>`;
  return `<div class="drawer-section" id="три-ознаки"><h3>Три незалежні ознаки</h3>
    <table class="import-table ознаки-зведення"><thead><tr><th>Походження</th><th>Що перевірено</th><th>Для чого придатний</th></tr></thead>
    <tbody><tr><td>${h(п.коротко)}</td><td>${h(о.коротко.перевірено)}</td><td>${h(о.коротко.придатний)}</td></tr></tbody></table>
    <p class="muted" style="margin:8px 0 6px">Наявність джерела не є перевіркою його чинності. Придатність визначається для конкретної культури, дати, одиниць і обраної ціни.</p>
    <details class="ознаки-деталі"><summary>Що перевірено · ${о.перевірки.length}</summary><table class="import-table"><thead><tr><th>Перевірка</th><th>Стан</th><th>Підстава</th></tr></thead><tbody>${перевірки}</tbody></table><p class="muted ознаки-підпис">Програма перевіряє за правилами від ${h(дд(о.версія_правил))}. Ручна перевірка належить версії запису: нова версія робить її застарілою.</p></details>
    <details class="ознаки-деталі"><summary>Для чого придатний</summary><table class="import-table"><thead><tr><th>Використання</th><th>Допуск</th><th>Чому</th></tr></thead><tbody>${допуск}</tbody></table></details>
    <details class="ознаки-деталі"><summary>Походження</summary>${звідки}</details></div>`;
}
async function прибрати_джерело(ід, джерело) {
  // Останнє джерело прибрати не можна: запис без джерела не існує (кнопка з'являється лише коли їх кілька).
  const в = await надіслати('знання-джерело-прибрати', {довідник: Д.обраний, ід, джерело, ...кошик_запиту(Д.обраний)});
  if (!в.ok) { toast((в.помилки || ['не вдалося']).join('; ')); return; }
  toast('Джерело прибрано — зміну записано в історію запису.');
  await відкрити_запис(ід); await завантажити_сторінку(); render();
}
function закрити(подія) { if (подія.target.classList.contains('overlay') || подія.target.classList.contains('modal-layer')) { Д.шухляда = null; Д.імпорт = null; render(); } }

/* ── форма запису ────────────────────────────────────────────────────── */
/* Випадні списки (Н2): виробник препарату, заявник і власник сорту — з того, що вже є в загальній
   базі; можна обрати або вписати нового. Нове з господарства потрапляє в загальний довідник,
   якщо стоїть галочка, і перевіряється на дублі. */
const ВИПАДНІ = {препарати: ['виробник'], сорти: ['заявник', 'власник']};
const З_ГАЛОЧКОЮ = ['препарати', 'сорти', 'культури'];
const _значення = {};
async function підвантажити_значення(довідник) {
  for (const поле of ВИПАДНІ[довідник] || []) {
    const ключ = довідник + '/' + поле;
    if (!_значення[ключ]) _значення[ключ] = (await взяти('знання-значення', {довідник, поле})).значення || [];
  }
}
async function відкрити_форму(ід, дублювати) {
  Д.шухляда = {вид: 'форма', ід: дублювати ? null : ід, дані: {}, джерела: [], помилки: [], дублювати,
               в_загальний: true, схожі: [], дублі: [], попри_схожі: false};
  await підвантажити_значення(Д.обраний);
  if (ід) {
    const в = await взяти('знання-запис', {довідник: Д.обраний, ід, ...кошик_запиту(Д.обраний)});
    if (в.є) { Д.шухляда.дані = JSON.parse(JSON.stringify(в.запис.дані)); Д.шухляда.назви = в.назви || {};
      if (дублювати) Д.шухляда.джерела = (в.запис.джерела || []).map(д => ({ід: д.джерело, назва: д.назва})); }
  }
  render();
}
function поле_форми(п, з, назви) {
  const ім = `name="${h(п.ключ)}"`, обов = п.обов_язкове ? 'required' : '';
  let вхід;
  if (п.тип === 'перелік') вхід = `<select ${ім} ${обов}><option value="">—</option>${(п.варіанти || []).map(в => `<option ${з === в ? 'selected' : ''}>${h(в)}</option>`).join('')}</select>`;
  else if (п.тип === 'так_ні') вхід = `<select ${ім} ${обов}><option value="">—</option><option value="так" ${з === true ? 'selected' : ''}>так</option><option value="ні" ${з === false ? 'selected' : ''}>ні</option></select>`;
  else if (п.тип === 'число' || п.тип === 'ціле') вхід = `<input ${ім} ${обов} inputmode="decimal" value="${h(з ?? '')}"/>`;
  else if (п.тип === 'дата') вхід = `<input type="date" ${ім} ${обов} value="${h(з ?? '')}"/>`;
  else if (п.тип === 'посилання') вхід = `<input ${ім} ${обов} list="варіанти-${h(п.ключ)}" data-на="${h(п.на)}" value="${h(з ? (назви[з] || з) : '')}" oninput="підказати(this)" placeholder="почніть писати — оберіть зі списку"/><datalist id="варіанти-${h(п.ключ)}"></datalist><input type="hidden" name="${h(п.ключ)}__ід" value="${h(з || '')}"/>`;
  else if (['посилання_список', 'склад', 'json'].includes(п.тип)) вхід = `<textarea ${ім} ${обов} placeholder="список через кому або JSON">${h(з === undefined ? '' : typeof з === 'string' ? з : JSON.stringify(з))}</textarea>`;
  else if ((ВИПАДНІ[Д.обраний] || []).includes(п.ключ)) вхід = `<input ${ім} ${обов} list="значення-${h(п.ключ)}" value="${h(з ?? '')}" placeholder="оберіть зі списку або впишіть"/><datalist id="значення-${h(п.ключ)}">${(_значення[Д.обраний + '/' + п.ключ] || []).map(в => `<option value="${h(в)}"></option>`).join('')}</datalist>`;
  else вхід = `<input ${ім} ${обов} value="${h(з ?? '')}"/>`;
  return `<div class="form-row"><label>${h(п.назва)} ${п.обов_язкове ? '<b>*</b>' : ''}</label>${вхід}</div>`;
}
const _варіанти = {};
async function підказати(вхід) {
  const на = вхід.dataset.на, т = вхід.value;
  const в = await взяти('знання-варіанти', {довідник: на, пошук: т, ліміт: 30});
  _варіанти[вхід.name] = в.варіанти || [];
  const список = document.getElementById('варіанти-' + вхід.name);
  if (список) список.innerHTML = _варіанти[вхід.name].map(х => `<option value="${h(х.назва)}"></option>`).join('');
  const точний = _варіанти[вхід.name].find(х => х.назва === т);
  const схов = вхід.form.querySelector(`[name="${вхід.name}__ід"]`);
  if (схов) схов.value = точний ? точний.ід : '';
}
async function підказати_джерело(вхід) {
  const в = await взяти('знання-варіанти', {довідник: 'джерела', пошук: вхід.value, ліміт: 30});
  _варіанти.__джерела = в.варіанти || [];
  document.getElementById('варіанти-джерел').innerHTML = _варіанти.__джерела.map(х => `<option value="${h(х.назва)}"></option>`).join('');
  const точний = _варіанти.__джерела.find(х => х.назва === вхід.value);
  if (точний && !Д.шухляда.джерела.some(д => д.ід === точний.ід)) { Д.шухляда.джерела.push(точний); зберегти_чернетку(); render(); }
}
function зберегти_чернетку() {
  const ф = document.getElementById('форма-запису'); if (!ф) return;
  поля_схеми(Д.обраний).forEach(п => {
    const е = ф.elements[п.ключ]; if (!е) return;
    Д.шухляда.дані[п.ключ] = значення_поля(п, е, ф);
  });
}
function значення_поля(п, е, ф) {
  const т = (е.value || '').trim();
  if (!т) return undefined;
  if (п.тип === 'число') return Number(т.replace(',', '.').replace(/\s/g, ''));
  if (п.тип === 'ціле') return parseInt(т.replace(/\s/g, ''), 10);
  if (п.тип === 'так_ні') return т === 'так';
  if (п.тип === 'посилання') return (ф.elements[п.ключ + '__ід'] || {}).value || т;
  if (['посилання_список', 'склад', 'json'].includes(п.тип)) { try { return JSON.parse(т); } catch (_) { return т.split(',').map(х => х.trim()).filter(Boolean); } }
  return т;
}
function шухляда_форми() {
  const ш = Д.шухляда, поля = поля_схеми(Д.обраний), назви = ш.назви || {};
  const нове = !ш.ід;
  return `<div class="overlay" onclick="закрити(event)"><aside class="drawer large"><div class="drawer-head"><div><div class="section-kicker">${h(назва_довідника(Д.обраний))} · ${нове ? 'новий запис' : 'редагування'}</div><h2>${нове ? 'Додати запис' : 'Редагувати запис'}</h2><div class="muted" style="font-size:11px">Обов’язкові поля позначені *. Порожнє поле наявного значення не стирає.</div></div><button class="icon-btn" onclick="Д.шухляда=null;render()">×</button></div>
  <div class="drawer-body"><form class="field-form" id="форма-запису" onsubmit="event.preventDefault();зберегти_запис()">${поля.map(п => поле_форми(п, ш.дані[п.ключ], назви)).join('')}
  <div class="drawer-section" style="padding-top:8px"><h3>Джерела ${нове && Д.обраний !== 'джерела' ? '<b style="color:var(--red)">*</b>' : ''}</h3>${ш.джерела.map((д, і) => `<div class="form-source"><span><b>${h(д.назва)}</b></span><button class="text-link" type="button" onclick="зберегти_чернетку();Д.шухляда.джерела.splice(${і},1);render()">Прибрати</button></div>`).join('')}
  <div class="form-row" style="margin-top:8px"><label>Додати джерело з довідника «Джерела»</label><input list="варіанти-джерел" placeholder="почніть писати назву джерела" oninput="підказати_джерело(this)"/><datalist id="варіанти-джерел"></datalist></div>
  <div class="form-note">Немає потрібного джерела — спершу додайте його в довідник «Джерела» (з посиланням).</div></div>
  ${нове && Д.господарство && З_ГАЛОЧКОЮ.includes(Д.обраний) ? `<div class="form-row"><label><input type="checkbox" id="в-загальний" ${ш.в_загальний ? 'checked' : ''} onchange="Д.шухляда.в_загальний=this.checked"/> Додати в загальний довідник</label><div class="form-note">Знята галочка — запис бачить лише ${h(Д.господарство_назва)}.</div></div>` : ''}
  <div class="form-note">Збереження записує автора, час, історію змін і список джерел.</div><div class="form-errors" id="помилки-форми">${ш.помилки.map(п => '<div>' + h(п) + '</div>').join('')}
  ${ш.дублі.map(д => `<div>Уже є: <button class="text-link" type="button" onclick="Д.шухляда=null;відкрити_запис('${h(д.ід)}')">${h(д.назва)}${д.виробник ? ' · ' + h(д.виробник) : ''}${д.культура ? ' · ' + h(д.культура) : ''}</button></div>`).join('')}
  ${ш.схожі.length ? `<div>Можливо, це він? ${ш.схожі.map(д => `<button class="text-link" type="button" onclick="Д.шухляда=null;відкрити_запис('${h(д.ід)}')">${h(д.назва)}${д.виробник ? ' · ' + h(д.виробник) : ''}</button>`).join(' · ')}</div><button class="btn" type="button" onclick="Д.шухляда.попри_схожі=true;document.getElementById('форма-запису').requestSubmit()">Ні, це новий запис — зберегти</button>` : ''}</div></form></div>
  <div class="drawer-footer"><button class="btn" onclick="Д.шухляда=null;render()">Скасувати</button><button class="btn primary" onclick="document.getElementById('форма-запису').requestSubmit()">${нове ? 'Створити запис' : 'Зберегти зміни'}</button></div></aside></div>`;
}
async function зберегти_запис() {
  зберегти_чернетку();
  const ш = Д.шухляда, дані = {};
  Object.entries(ш.дані).forEach(([к, v]) => { if (v !== undefined && v !== '' && !(typeof v === 'number' && isNaN(v))) дані[к] = v; });
  const з_господарства = !ш.ід && Д.господарство && З_ГАЛОЧКОЮ.includes(Д.обраний)
    ? {господарство: Д.господарство, господарство_назва: Д.господарство_назва, в_загальний: ш.в_загальний} : {};
  const в = await надіслати('знання-зберегти', {довідник: Д.обраний, ід: ш.ід || undefined, дані, джерела: ш.джерела.map(д => д.ід),
    попри_схожі: ш.попри_схожі || undefined, ...з_господарства, ...кошик_запиту(Д.обраний)});
  if (!в.ok) { ш.помилки = в.помилки || [в.помилка || 'не збереглося']; ш.схожі = в.схожі || []; ш.дублі = в.дублі || []; render(); return; }
  Д.шухляда = null; toast(ш.ід ? 'Зміни збережено — стару версію записано в історію.' : 'Запис створено.');
  await завантажити_дерево(); await завантажити_сторінку(); render(); відкрити_запис(в.ід);
}
function шухляда_видалення() {
  return `<div class="overlay" onclick="закрити(event)"><aside class="drawer"><div class="drawer-head"><div><span class="section-kicker">Підтвердження</span><h2>Видалити ${Д.вибрані.size === 1 ? 'запис' : 'записи'}?</h2></div><button class="icon-btn" onclick="Д.шухляда=null;render()">×</button></div><div class="drawer-body"><div class="drawer-alert">⚠ Обрано ${Д.вибрані.size}. Запис, на який посилаються інші довідники, не зникає — він переходить в архів з позначкою в історії.</div><p class="muted">Невикористаний запис видаляється, але його історія лишається.</p></div><div class="drawer-footer"><button class="btn" onclick="Д.шухляда=null;render()">Скасувати</button><button class="btn warn" onclick="видалити_вибрані()">Підтвердити</button></div></aside></div>`;
}
async function видалити_вибрані() {
  let архів = 0, видалено = 0;
  for (const ід of Д.вибрані) {
    const в = await надіслати('знання-видалити', {довідник: Д.обраний, ід, ...кошик_запиту(Д.обраний)});
    if (в.дія === 'архівовано') архів++; else видалено++;
  }
  Д.вибрані.clear(); Д.шухляда = null;
  toast(`Видалено: ${видалено}; в архів (використовуються): ${архів}.`);
  await завантажити_дерево(); await завантажити_сторінку(); render();
}

/* ── експорт ─────────────────────────────────────────────────────────── */
async function експорт(лише_вибрані) {
  const с = await взяти('знання-записи', {довідник: Д.обраний, пошук: Д.пошук, ліміт: 100000, ...кошик_запиту(Д.обраний)});
  const поля = поля_схеми(Д.обраний);
  const рядки = (с.записи || []).filter(р => !лише_вибрані || Д.вибрані.has(р.ід));
  const csv = '\ufeff' + [поля.map(п => п.назва).concat(['Джерел']), ...рядки.map(р => поля.map(п => показ(п, р.дані[п.ключ], с.назви || {})).concat([р.джерел]))]
    .map(р => р.map(v => '"' + String(v ?? '').replace(/"/g, '""') + '"').join(';')).join('\r\n');
  const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob([csv], {type: 'text/csv;charset=utf-8'}));
  a.download = 'FieldFactor_' + назва_довідника(Д.обраний).replace(/\s+/g, '_') + '.csv'; a.click(); URL.revokeObjectURL(a.href);
  toast(`Експортовано ${рядки.length} записів у CSV.`);
}

/* ── імпорт ──────────────────────────────────────────────────────────── */
function відкрити_імпорт() { Д.імпорт = {крок: 1, файл: null, аркуш: 0, зіставлення: {}, джерела: [], пакет: null, підсумок: null, пропустити: true}; render(); }
async function файл_імпорту(вхід) {
  const ф = вхід.files[0]; if (!ф) return;
  const тіло = new FormData(); тіло.append('файл', ф);
  const в = await (await fetch('/api/' + encodeURIComponent('знання-імпорт-файл'), {method: 'POST', body: тіло})).json();
  if (!в.аркуші) { toast(в.помилка || 'Файл не прочитався'); return; }
  Д.імпорт.файл = в; Д.імпорт.крок = 2; Д.імпорт.аркуш = 0; автозіставлення(); render();
}
function автозіставлення() {
  const а = Д.імпорт.файл.аркуші[Д.імпорт.аркуш], н = т => String(т).toLowerCase().replace(/[^а-яіїєґa-z0-9]/g, '');
  Д.імпорт.зіставлення = {};
  поля_схеми(Д.обраний).forEach(п => {
    const к = а.колонки.find(к => н(к) === н(п.назва) || н(к) === н(п.ключ));
    if (к) Д.імпорт.зіставлення[к] = п.ключ;
  });
}
function рядки_для_перегляду() { return Д.імпорт.файл.аркуші[Д.імпорт.аркуш].рядки; }
async function переглянути_імпорт() {
  const в = await надіслати('знання-імпорт-перегляд', {довідник: Д.обраний, рядки: рядки_для_перегляду(), зіставлення: Д.імпорт.зіставлення, джерела: Д.імпорт.джерела.map(д => д.ід), ...кошик_запиту(Д.обраний)});
  if (!в.ok) { toast((в.помилки || [в.помилка]).join('; ')); return; }
  Д.імпорт.пакет = в.пакет; Д.імпорт.підсумок = в.підсумок; Д.імпорт.крок = 3; render();
}
async function прийняти_імпорт() {
  const в = await надіслати('знання-імпорт-прийняти', {довідник: Д.обраний, рядки: рядки_для_перегляду(), зіставлення: Д.імпорт.зіставлення, джерела: Д.імпорт.джерела.map(д => д.ід), файл: Д.імпорт.файл.файл, хеш: Д.імпорт.файл.хеш, пропустити_помилки: Д.імпорт.пропустити, ...кошик_запиту(Д.обраний)});
  if (!в.ok) { toast((в.помилки || [в.помилка]).join('; ')); return; }
  Д.імпорт = null; toast(`Імпортовано: нових ${в.підсумок.нових}, змінено ${в.підсумок.змінено}, без змін ${в.підсумок.без_змін}, помилок пропущено ${в.підсумок.помилок}.`);
  await завантажити_дерево(); await завантажити_сторінку(); render();
}
async function джерело_імпорту(вхід) {
  const в = await взяти('знання-варіанти', {довідник: 'джерела', пошук: вхід.value, ліміт: 30});
  document.getElementById('імпорт-джерела').innerHTML = (в.варіанти || []).map(х => `<option value="${h(х.назва)}"></option>`).join('');
  const точний = (в.варіанти || []).find(х => х.назва === вхід.value);
  if (точний && !Д.імпорт.джерела.some(д => д.ід === точний.ід)) { Д.імпорт.джерела.push(точний); render(); }
}
function модаль_імпорту() {
  const і = Д.імпорт; if (!і) return '';
  const крок = (н, т) => `<div class="step ${і.крок > н ? 'done' : і.крок === н ? 'current' : ''}"><span>${і.крок > н ? '✓' : н}</span> ${н}. ${т}</div>`;
  let тіло = '', дії = '';
  if (і.крок === 1) {
    тіло = `<div class="empty-view"><div class="empty-icon">⇧</div><h3>Оберіть файл Excel або CSV</h3><p>Перший рядок — назви колонок. Програма покаже, що зміниться, і нічого не запише до підтвердження.</p><input type="file" accept=".xlsx,.xls,.csv,.txt" onchange="файл_імпорту(this)"/></div>`;
  } else if (і.крок === 2) {
    const а = і.файл.аркуші[і.аркуш], поля = поля_схеми(Д.обраний);
    тіло = `<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:13px"><div><b style="font-size:12px">${h(і.файл.файл)}</b><div class="muted" style="font-size:10px;margin-top:4px">${і.файл.аркуші.length > 1 ? `<select class="btn small" onchange="Д.імпорт.аркуш=+this.value;автозіставлення();render()">${і.файл.аркуші.map((а_, н) => `<option value="${н}" ${н === і.аркуш ? 'selected' : ''}>${h(а_.назва)}</option>`).join('')}</select> · ` : ''}${а.рядків} рядків</div></div>${chip('Зіставлення колонок', 'bronze')}</div>
    <table class="import-table"><thead><tr><th>Колонка файла</th><th>Приклад</th><th>Поле довідника</th></tr></thead><tbody>${а.колонки.map(к => `<tr><td><b>${h(к)}</b></td><td class="muted">${h(String((а.рядки[0] || {})[к] ?? '').slice(0, 40))}</td><td><select class="btn small" onchange="if(this.value)Д.імпорт.зіставлення['${h(к)}']=this.value;else delete Д.імпорт.зіставлення['${h(к)}']"><option value="">— не імпортувати</option>${поля.map(п => `<option value="${h(п.ключ)}" ${і.зіставлення[к] === п.ключ ? 'selected' : ''}>${h(п.назва)}${п.обов_язкове ? ' *' : ''}</option>`).join('')}</select></td></tr>`).join('')}</tbody></table>
    <div class="drawer-section"><h3>Джерело для всіх рядків файла ${Д.обраний !== 'джерела' ? '<b style="color:var(--red)">*</b>' : ''}</h3>${і.джерела.map((д, н) => `<div class="form-source"><span><b>${h(д.назва)}</b></span><button class="text-link" type="button" onclick="Д.імпорт.джерела.splice(${н},1);render()">Прибрати</button></div>`).join('')}<input class="btn" style="width:100%;text-align:left" list="імпорт-джерела" placeholder="почніть писати назву джерела" oninput="джерело_імпорту(this)"/><datalist id="імпорт-джерела"></datalist></div>`;
    дії = `<button class="btn primary" onclick="переглянути_імпорт()">Переглянути зміни →</button>`;
  } else {
    const п = і.пакет, с = і.підсумок, всі = п.нові.length + п.змінені.length + п.без_змін.length + п.помилки.length;
    const рядки = [...п.нові.map(р => ['Новий', р, 'Буде створено']), ...п.змінені.map(р => ['Змінено', р, Object.entries(р.зміни).map(([к, [б, с_]]) => `${к}: ${б ?? '—'} → ${с_}`).join('; ')]), ...п.без_змін.map(р => ['Без змін', р, 'Значення збігаються']), ...п.помилки.map(р => ['Помилка', р, р.чому])].sort((а, б) => а[1].рядок - б[1].рядок).slice(0, 200);
    const назва_рядка = д => д.назва || д.код || Object.values(д)[0] || '—';
    тіло = `<div class="import-summary"><div class="summary-stat"><span class="cap">Усього рядків</span><strong>${всі}</strong><span class="muted">із файлу</span></div><div class="summary-stat new"><span class="cap">Нові записи</span><strong>${с.нових}</strong><span class="muted">буде створено</span></div><div class="summary-stat update"><span class="cap">Змінені записи</span><strong>${с.змінено}</strong><span class="muted">буде оновлено</span></div><div class="summary-stat fail"><span class="cap">Помилки</span><strong>${с.помилок}</strong><span class="muted">не буде імпортовано</span></div></div>
    <div class="info-band" style="margin:0 0 12px"><strong>Що зміниться:</strong> ${с.нових} ${множина(с.нових, 'новий', 'нових', 'нових')} · ${с.змінено} ${множина(с.змінено, 'оновлення', 'оновлення', 'оновлень')} · ${с.без_змін} без змін · ${с.помилок} ${множина(с.помилок, 'помилка', 'помилки', 'помилок')}. Кожне оновлення збереже стару версію, автора та джерела.</div>
    <div style="border:1px solid #E0E8D9;border-radius:10px;overflow:auto;max-height:340px"><table class="import-table"><thead><tr><th>Рядок</th><th>Дія</th><th>Запис</th><th>Що зміниться</th></tr></thead><tbody>${рядки.map(([дія, р, що]) => `<tr><td>${р.рядок}</td><td>${chip(дія, дія === 'Новий' ? 'green' : дія === 'Змінено' ? 'yellow' : дія === 'Помилка' ? 'red' : 'gray')}</td><td><b>${h(назва_рядка(р.дані))}</b></td><td>${h(що)}</td></tr>`).join('')}</tbody></table></div>
    ${с.помилок ? `<div class="modal-switch"><input type="checkbox" class="tbl-check" ${і.пропустити ? 'checked' : ''} id="пропустити" onchange="Д.імпорт.пропустити=this.checked"/><label for="пропустити">Пропустити ${с.помилок} ${множина(с.помилок, 'рядок', 'рядки', 'рядків')} з помилками; імпортувати лише коректні записи</label></div>` : ''}`;
    дії = `<button class="btn" onclick="Д.імпорт.крок=2;render()">← До зіставлення</button><button class="btn bronze" onclick="прийняти_імпорт()" ${с.нових + с.змінено ? '' : 'disabled'}>Підтвердити ${с.нових + с.змінено} ${множина(с.нових + с.змінено, 'запис', 'записи', 'записів')} →</button>`;
  }
  return `<div class="modal-layer" onclick="закрити(event)"><div class="import-modal"><div class="modal-head"><div><div class="section-kicker">Імпорт · ${h(назва_довідника(Д.обраний))} · Excel / CSV</div><h2>${і.крок < 3 ? 'Імпорт файла' : 'Перевірка змін перед імпортом'}</h2></div><button class="icon-btn" onclick="Д.імпорт=null;render()">×</button></div><div class="modal-steps">${крок(1, 'Файл')}${крок(2, 'Відповідність колонок')}${крок(3, 'Попередній перегляд')}${крок(4, 'Підтвердження')}</div><div class="modal-body">${тіло}</div><div class="import-footer"><div class="left">Жодних змін ще не внесено. Порожня клітинка не стирає значення; запис без джерела не створюється.</div><div style="display:flex;gap:8px"><button class="btn" onclick="Д.імпорт=null;render()">Скасувати</button>${дії}</div></div></div></div>`;
}

/* ── атоми ───────────────────────────────────────────────────────────── */
async function обрати_атом(код) { Д.атом = код; Д.мережа = await взяти('атоми-мережа', {вид: код}); render(); }
function атоми_вид() {
  const усі = Д.атоми || [];
  const ф = Д.пошук.toLowerCase();
  const рядки = усі.filter(а => (Д.атом_адреса === 'усі' || а.адреса === Д.атом_адреса) && (Д.атом_напрям === 'усі' || а.напрям === Д.атом_напрям)
    && [а.назва, а.що_вимірює, а.звідки, а.картка].join(' ').toLowerCase().includes(ф));
  const обр = усі.find(а => а.код === Д.атом) || усі[0] || {};
  const зв = а => `${а.звязки?.впливає || 0} · ${а.звязки?.залежить || 0} · ${а.звязки?.суперечить || 0}`;
  const покр = обр.покриття ? ` · у господарстві: ${число(обр.покриття.відомих)} відомих значень на ${число(обр.покриття.полів)} полях` : '';
  return `<div class="dir-toolbar"><div class="search-wrap"><input placeholder="Пошук атома…" value="${h(Д.пошук)}" oninput="Д.пошук=this.value;render();const п=document.querySelector('.dir-toolbar input');п.focus();п.setSelectionRange(п.value.length,п.value.length)"/></div>${chip(рядки.length + ' з ' + усі.length + ' атомів', 'green')}<span class="sep"></span><span class="caps-label">Карта всесвіту</span>${АДРЕСИ.map(у => `<button class="btn small ${Д.атом_адреса === у ? 'primary' : ''}" onclick="Д.атом_адреса='${у.replace("'", "\\'")}';render()">${h(у)}</button>`).join('')}</div>
  <div class="dir-toolbar" style="background:#fff"><span class="caps-label">Напрям</span>${НАПРЯМИ.map(д => `<button class="btn small ${Д.атом_напрям === д ? 'primary' : ''}" onclick="Д.атом_напрям='${д}';render()">${h(д)}</button>`).join('')}</div>
  <div class="atoms-layout"><div class="atoms-list"><div class="dir-table-wrap"><table class="dir-table" style="min-width:980px"><thead><tr><th></th><th>Назва атома</th><th>Карта всесвіту</th><th>Напрям</th><th>Вид</th><th>Що вимірює</th><th>Одиниця</th><th>Звідки береться</th><th>Яку картку живить</th><th class="num">Впливає · залежить · суперечить</th></tr></thead><tbody>${рядки.map(а => `<tr style="${а.код === Д.атом ? 'background:#EDF4E7' : ''}" onclick="обрати_атом('${h(а.код)}')"><td><input type="radio" ${а.код === Д.атом ? 'checked' : ''}/></td><td class="name-cell" style="white-space:normal;min-width:210px">${h(а.назва)}</td><td>${h(а.адреса)}</td><td>${chip(а.напрям, 'bronze')}</td><td>${h(а.вид)}</td><td>${h(а.що_вимірює || '')}</td><td>${h(а.одиниця || '')}</td><td>${h(а.звідки || '')}</td><td>${h(а.картка || '')}</td><td class="num">${зв(а)}</td></tr>`).join('')}</tbody></table></div></div>
  <div class="atoms-network"><div class="network-header"><h3>Мережа зв’язків · ${h(обр.назва || '')}</h3>${chip(обр.адреса || '', 'bronze')}</div>${граф()}<div class="legend"><span><i></i>впливає</span><span><i class="depend"></i>залежить</span><span><i class="conflict"></i>суперечить / ризик</span></div>
  <div class="atom-info"><div><b>${h(обр.назва || '')}</b><span> · ${h(обр.що_вимірює || '')}${обр.одиниця ? ' · ' + h(обр.одиниця) : ''} · ${h(обр.вид || '')}${h(покр)}</span></div><button class="text-link" onclick="відкрити_запис('${h(обр.ід || '')}')">Відкрити атом ↗</button></div></div></div>
  <div class="dir-footer"><span>Атоми — основа системи: картки, інсайти й рішення читають їх і записують нові</span><span>Знеособлені атоми господарств поповнюють загальну базу</span></div>`;
}
function граф() {
  const м = Д.мережа;
  if (!м || !м.відомий) return '<div class="network"><div class="muted" style="padding:20px">Мережа не прочиталась</div></div>';
  // Не більше восьми сусідів, щоб мережа читалась: спершу ті, що впливають на атом, далі залежності.
  const вага = в => { const р = м.ребра.find(р_ => р_.від === в.вид || р_.до === в.вид) || {};
    return (р.до === м.вид && р.тип === 'впливає' ? 0 : р.тип === 'суперечить' ? 1 : р.тип === 'залежить' ? 2 : 3); };
  const всі_сусіди = м.вузли.filter(в => !в.центр).sort((а, б) => вага(а) - вага(б));
  const сусіди = всі_сусіди.slice(0, 8), ще = всі_сусіди.length - сусіди.length;
  if (!сусіди.length) return `<div class="network"><button class="node root" style="left:50%;top:50%">${h((м.вузли[0] || {}).назва)}</button><div class="muted" style="position:absolute;left:0;right:0;bottom:12px;text-align:center;font-size:11px">Зв’язків цього атома в довіднику «Зв’язки атомів» ще немає</div></div>`;
  const кольори = {впливає: '#6E9A61', залежить: '#BEA464', суперечить: '#C8795F'}, маркер = {впливає: 'ag', залежить: 'ab', суперечить: 'ar'};
  const n = сусіди.length, cx = 310, cy = 226, W = 620, H = 435;
  const позиції = сусіди.map((_, і) => { const кут = -Math.PI / 2 + 2 * Math.PI * і / n; return [50 + 36 * Math.cos(кут), 52 + 36 * Math.sin(кут)]; });
  const шляхи = сусіди.map((в, і) => {
    const р = м.ребра.find(р_ => (р_.від === в.вид && р_.до === м.вид) || (р_.до === в.вид && р_.від === м.вид)) || {};
    const [x, y] = позиції[і], X = x / 100 * W, Y = y / 100 * H, вхід = р.до === м.вид;
    const [x1, y1, x2, y2] = вхід ? [X, Y, cx, cy] : [cx, cy, X, Y];
    const qx = (x1 + x2) / 2 + (і % 2 ? 14 : -10), qy = (y1 + y2) / 2 + (і % 3 === 0 ? -12 : 12);
    return `<path d="M${x1} ${y1} Q${qx} ${qy} ${x2} ${y2}" fill="none" stroke="${кольори[р.тип] || '#6E9A61'}" stroke-width="2.2" ${р.тип === 'суперечить' ? 'stroke-dasharray="6 4"' : ''} marker-end="url(#${маркер[р.тип] || 'ag'})"><title>${h(р.пояснення || '')}</title></path>`;
  }).join('');
  const вузли = сусіди.map((в, і) => {
    const р = м.ребра.find(р_ => р_.від === в.вид || р_.до === в.вид) || {};
    return `<button class="node ${р.тип === 'залежить' ? 'bronze' : р.тип === 'суперечить' ? 'red' : ''}" style="left:${позиції[і][0]}%;top:${позиції[і][1]}%" title="${h(р.пояснення || '')}" onclick="обрати_атом('${h(в.вид)}')">${h(в.назва)}</button>`;
  }).join('');
  const центр = м.вузли.find(в => в.центр) || {};
  return `<div class="network" role="group" aria-label="Схема зв’язків вибраного атома"><svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none"><defs><marker id="ag" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="#6E9A61"/></marker><marker id="ab" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="#BEA464"/></marker><marker id="ar" markerWidth="6" markerHeight="6" refX="5" refY="3" orient="auto"><path d="M0 0 L6 3 L0 6" fill="#C8795F"/></marker></defs>${шляхи}</svg>${вузли}<button class="node root" style="left:50%;top:52%">${h(центр.назва)}</button>${ще > 0 ? `<div class="muted" style="position:absolute;right:12px;bottom:10px;font-size:11px">ще ${ще} зв’язк. — у картці атома</div>` : ''}</div>`;
}

/* ── збірка ──────────────────────────────────────────────────────────── */
function render(завантаження) {
  const група = (Д.групи.find(г => г.довідники.some(д => д.ключ === Д.обраний)) || {}).назва || '';
  const атоми = Д.обраний === 'види_атомів';
  const карантин = Д.кошик === 'карантин';
  const вміст = завантаження ? `<div class="info-band">${карантин ? 'Читаю карантин…' : 'Читаю довідник…'}</div>` : атоми ? атоми_вид() : карантин ? '' : таблиця();
  const шухляда = !Д.шухляда ? '' : Д.шухляда.вид === 'запис' ? шухляда_запису() : Д.шухляда.вид === 'форма' ? шухляда_форми() : Д.шухляда.вид === 'видалити' ? шухляда_видалення() : Д.шухляда.вид === 'текст' ? шухляда_тексту() : '';
  // Стиль A (К9, макети 11–12): загальна база — «Довідники консультанта», кошик господарства —
  // «Довідники господарства»; «Разом» — спільний перегляд із походженням, а не третя база.
  const господарства_вид = Д.кошик === 'господарство';
  const заголовок = господарства_вид ? 'Довідники господарства' : 'Довідники консультанта';
  const підзаголовок = господарства_вид ? 'Власні записи клієнта та відповідності загальній базі'
    : Д.кошик === 'разом' ? 'Загальна база й записи господарства разом — з походженням кожного запису' : 'Загальна база знань та ресурсів';
  root.innerHTML = `<main class="frame" id="directories-screen"><div class="section-heading" style="margin:0 0 18px"><div><div class="crumbs">${господарства_вид && Д.господарство ? 'Господарства <span>›</span> ' + h(Д.господарство) + ' <span>›</span> Довідники' : 'Робочий простір консультанта'}</div><h1 class="title-xl">${заголовок}</h1><div class="section-note">${підзаголовок}</div></div>${кошики()}</div>
  ${карантин ? `<div class="кар-оболонка">${завантаження ? вміст : К.розбір ? розбір_вид() : карантин_вид()}</div>` : `<div class="directory-shell"><aside class="directory-nav"><div class="nav-heading"><strong>Категорії</strong><div class="search-wrap"><input placeholder="Знайти довідник…" value="${h(Д.фільтр_дерева)}" oninput="фільтр_дерева(this.value)"/></div></div><div class="dir-tree">${дерево()}</div></aside>
  <section class="dir-workspace"><div class="dir-header"><div><div class="crumbs">${h(група)} <span>›</span> ${h(назва_довідника(Д.обраний))}</div><h1>${h(назва_довідника(Д.обраний))}</h1></div><div class="dir-header-actions">${атоми ? '' : `<button class="btn primary" onclick="відкрити_форму()">＋ Додати</button><button class="btn" onclick="відкрити_імпорт()">⇧ Імпорт</button><button class="btn" onclick="експорт(false)">⇩ Експорт</button>`}</div></div>${вміст}</section></div>`}
  <div class="fine-print"><b style="display:block;color:var(--txt);font-size:16px;margin-bottom:4px">${господарства_вид ? 'Господарська база має власного власника' : 'Дві бази збережено'}</b>${господарства_вид ? 'Зміна власного запису не переписує загальну базу та історичні операції.' : '«Разом» — спільний перегляд із походженням, а не третя база. Кожен запис має джерело, історію й сталий ідентифікатор; дані господарства в загальну базу не потрапляють.'}</div></main>${шухляда}${модаль_імпорту()}`;
}

/* Адреса карантину й розбору: пряма адреса, Назад і Вперед відновлюють групу чи розбір. */
async function маршрут_карантину() {
  const ч = location.hash.replace(/^#/, '').split('/').map(х => { try { return decodeURIComponent(х); } catch (_) { return ''; } });
  if (ч[0] === 'карантин') { await відкрити_карантин(ч[1] || К.група, true); return true; }
  if (ч[0] === 'розбір' && ч[1] && ч[2] && Д.схеми[ч[1]]) { Д.обраний = ч[1]; await відкрити_розбір(ч[1], ч[2], ч[3] || null, true); return true; }
  return false;
}
window.addEventListener('popstate', async () => {
  if (await маршрут_карантину()) return;
  if (Д.кошик === 'карантин') { К.розбір = null; Д.кошик = 'загальна'; }
  const з = decodeURIComponent(location.hash.replace(/^#/, ''));
  if (з && Д.схеми[з] && з !== Д.обраний) { await обрати_довідник(з); return; }
  render();
});
document.addEventListener('keydown', п => { if (п.key === 'Escape' && (Д.шухляда || Д.імпорт)) { Д.шухляда = null; Д.імпорт = null; render(); } });
document.addEventListener('DOMContentLoaded', async () => {
  render(true);
  await завантажити_дерево();
  const кошик = new URLSearchParams(location.search).get('кошик');
  if (['загальна', 'господарство', 'разом'].includes(кошик)) Д.кошик = кошик;
  const з_адреси = decodeURIComponent(location.hash.replace(/^#/, ''));
  if (з_адреси && Д.схеми[з_адреси]) Д.обраний = з_адреси;
  if (await маршрут_карантину()) return;
  // Кошик з адреси: обраний довідник мусить бути видимим у ньому (інакше — перший видимий).
  const усі = Д.групи.flatMap(г => г.довідники);
  if (!усі.some(д => д.ключ === Д.обраний && видимий(д))) Д.обраний = (усі.find(видимий) || {}).ключ || Д.обраний;
  await завантажити_сторінку(); render();
});

/* ── карантин (контракт 25.10, Е2.3; вигляд З2 «Карантин · розбір за причиною») ──────────────────
   Групи за причиною з повним обсягом; запис лишається в каталозі, пошуку й історії — блокується лише
   названий канал. Розбір: підстава → «було → стане» без запису → нова версія з автором і підставою. */
const К = {огляд: null, група: 'службова', дані: null, пошук: '', розбір: null, рядок: null};
const ПОЛЕ_ГРУПИ = {службова: 'механізми', порожній_склад: 'склад', клас: 'клас', 'нерозвʼязані': 'склад',
                    одиниця_норми: 'одиниця', npk: 'n_відс', пдв: 'пдв'};
function адреса_карантину() {
  return '#' + (К.розбір ? ['розбір', К.розбір.довідник, К.розбір.ід, К.розбір.група || ''] : ['карантин', К.група]).map(encodeURIComponent).join('/');
}
async function відкрити_карантин(група, без_запису) {
  Д.кошик = 'карантин'; Д.шухляда = null; К.розбір = null;
  if (група && група !== К.група) { К.група = група; К.пошук = ''; }
  if (!без_запису) history.pushState(null, '', location.pathname + адреса_карантину());
  render(true);
  const [о] = await Promise.all([взяти('знання-карантин'), завантажити_групу()]);
  К.огляд = о.групи || [];
  render(); відновити_рядок();
}
async function завантажити_групу() { К.дані = await взяти('знання-карантин-група', {група: К.група, пошук: К.пошук}); }
async function обрати_групу(ключ) {
  К.група = ключ; К.пошук = ''; К.рядок = null; К.дані = null;
  history.replaceState(null, '', location.pathname + адреса_карантину());
  render(); await завантажити_групу(); render();
}
let _затримка_групи = null;
function пошук_групи(т) {
  К.пошук = т; clearTimeout(_затримка_групи);
  _затримка_групи = setTimeout(async () => {
    await завантажити_групу(); render();
    const п = document.getElementById('пошук-групи'); if (п) { п.focus(); п.setSelectionRange(т.length, т.length); }
  }, 300);
}
function відновити_рядок() {
  if (!К.рядок) return;
  const р = document.querySelector(`#карантин-таблиця tr[data-рядок="${CSS.escape(К.рядок)}"]`);
  if (р) { р.scrollIntoView({block: 'center'}); р.classList.add('кар-рядок-обраний'); }
}
function карантин_вид() {
  if (!К.огляд) return '<div class="info-band">Читаю карантин…</div>';
  const картки = К.огляд.map(г => `<button class="кар-картка ${г.ключ === К.група ? 'active' : ''}" onclick="обрати_групу('${h(г.ключ)}')"><strong>${число(г.лічба)}</strong><span>${h(г.назва)}</span><small>${h(г.одиниця)}${г.чекають_перевірки ? ' · ' + число(г.чекають_перевірки) + ' чекають перевірки' : ''}${г.розглянуто ? ' · розглянуто ' + число(г.розглянуто) : ''}</small></button>`).join('');
  const г = К.дані, пари = г && г.одиниця === 'пар';
  const рядки = !г ? '' : пари
    ? г.рядки.map((р, н) => `<tr data-рядок="${h(р.пара.map(х => х.ід).join('|'))}"><td class="num">${н + 1}</td>${р.пара.map(х => `<td><button class="text-link" onclick="К.рядок='${h(р.пара.map(х => х.ід).join('|'))}';відкрити_запис_з_карантину('${h(г.довідник)}','${h(х.ід)}')">${h(х.назва)}</button>${х.друге ? `<br><small class="muted">${h(х.друге)}</small>` : ''}</td>`).join('')}<td>${р.рішення ? chip(р.рішення === 'різні' ? 'розглянуто: різні записи' : 'потрібне уточнення', р.рішення === 'різні' ? 'gray' : 'yellow') : 'кандидат'}</td><td><button class="btn small" onclick="порівняти_пару('${h(г.довідник)}','${h(р.пара[0].ід)}','${h(р.пара[1].ід)}')">Порівняти</button></td></tr>`).join('')
    : г.рядки.map(р => `<tr data-рядок="${h(р.ід)}"><td><button class="text-link" onclick="К.рядок='${h(р.ід)}';відкрити_запис_з_карантину('${h(г.довідник)}','${h(р.ід)}')">${h(р.назва)}</button></td><td>${h(р.друге || '—')}</td><td>${h(г.назва)}${р.розбір ? `<br><small class="muted">виправлено ${h(String(р.розбір.коли || '').slice(0, 10))} — чекає повторної перевірки версії ${h(р.розбір.версія)}</small>` : ''}</td><td><button class="btn small" onclick="відкрити_розбір('${h(г.довідник)}','${h(р.ід)}','${h(г.ключ)}')">Розібрати</button></td></tr>`).join('');
  const таблиця_ = !г ? '<div class="info-band">Читаю групу…</div>' : `<div class="dir-table-wrap кар-таблиця"><table class="dir-table" id="карантин-таблиця"><thead><tr>${пари ? '<th class="num">Пара</th><th>Перший запис</th><th>Другий запис</th><th>Стан</th><th>Дія</th>' : '<th>Запис</th><th>Виробник / культура</th><th>Проблема</th><th>Дія</th>'}</tr></thead><tbody>${рядки || `<tr><td colspan="5" class="muted">${К.пошук ? 'За цим пошуком у групі нічого немає.' : 'Група порожня.'}</td></tr>`}</tbody></table></div>
    <p class="muted кар-підсумок">${число(г.рядки.length)} ${пари ? множина(г.рядки.length, 'пара', 'пари', 'пар') : множина(г.рядки.length, 'запис', 'записи', 'записів')}${К.пошук ? ' за пошуком' : ''} · увесь обсяг доступний прокруткою.</p>`;
  return `<section class="кар"><div class="кар-заг"><h2>Карантин · розбір за причиною</h2><div class="section-note">Запис видимий у каталозі та історії; блокуються лише залежні дії</div></div>
    <div class="кар-картки">${картки}</div>
    <div class="кар-примітка">Групи перетинаються. Пари майже-дублів не є кількістю записів. Суми груп не показуємо як кількість унікальних проблемних записів.</div>
    <div class="кар-панель"><h3>${h(г ? г.назва : '')}</h3><div class="search-wrap"><input id="пошук-групи" placeholder="Пошук у групі…" value="${h(К.пошук)}" oninput="пошук_групи(this.value)"/></div><button class="btn small" onclick="правило_блокування()">Правило блокування</button><span class="sep"></span><button class="btn small" onclick="механічні_перегляд()">Механічні виправлення · перегляд</button></div>
    <p class="кар-правило">${h(г ? г.правило : '')}${г && г.пропозиція ? ' <span class="muted">' + h(г.пропозиція) + '</span>' : ''}</p>
    ${таблиця_}</section>`;
}
async function відкрити_запис_з_карантину(довідник, ід) {
  if (Д.обраний !== довідник) Д.обраний = довідник;
  await відкрити_запис(ід);
}
function правило_блокування() {
  Д.шухляда = {вид: 'текст', заголовок: 'Допуск залежить від контексту', html: '<p>Пошук та історія доступні. Аналітика потребує саме тих полів, які використовує метод. Для планування потрібні перевірені склад / ідентичність, одиниці, застосовна реєстрація й власна ціна з датою. Бюджет додає сумісність одиниць, ПДВ, курс і контур.</p><p>Невідоме не дорівнює «дозволено». Походження не надає допуску.</p>'};
  render();
}
function шухляда_тексту() {
  const ш = Д.шухляда;
  return `<div class="overlay" onclick="закрити(event)"><aside class="drawer ${ш.широка ? 'large' : ''}" role="dialog" aria-label="${h(ш.заголовок)}"><div class="drawer-head"><div><div class="section-kicker">${h(ш.розділ || 'Карантин')}</div><h2>${h(ш.заголовок)}</h2></div><button class="icon-btn" aria-label="Закрити" onclick="Д.шухляда=null;render()">×</button></div><div class="drawer-body">${ш.html}</div>${ш.підвал ? `<div class="drawer-footer">${ш.підвал}</div>` : ''}</aside></div>`;
}

/* Пара майже-дублів: «Схожість — не тотожність». Автоматичного злиття немає; рішення — з підставою. */
async function порівняти_пару(довідник, а, б) {
  К.рядок = [а, б].join('|');
  Д.шухляда = {вид: 'текст', широка: true, заголовок: 'Схожість — не тотожність', html: '<div class="muted">Читаю записи…</div>'}; render();
  const [ра, рб] = await Promise.all([взяти('знання-запис', {довідник, ід: а}), взяти('знання-запис', {довідник, ід: б})]);
  const поля = поля_схеми(довідник), назви = {...(ра.назви || {}), ...(рб.назви || {})};
  const порядок = к => { const і = поля.findIndex(х => х.ключ === к); return і < 0 ? 999 : і; };
  const ключі = [...new Set([...Object.keys(ра.запис.дані), ...Object.keys(рб.запис.дані)])].sort((х, у) => порядок(х) - порядок(у));
  const рядки = ключі.map(к => { const п = поля.find(х => х.ключ === к) || {ключ: к, назва: к};
    const ва = показ(п, ра.запис.дані[к], назви), вб = показ(п, рб.запис.дані[к], назви);
    return `<tr class="${ва === вб ? '' : 'кар-різне'}"><td><b>${h(п.назва)}</b></td><td>${h(ва || '—')}</td><td>${h(вб || '—')}</td></tr>`; }).join('');
  Д.шухляда = {вид: 'текст', широка: true, заголовок: 'Схожість — не тотожність', пара: {довідник, а, б},
    html: `<table class="import-table кар-пара"><thead><tr><th>Поле</th><th>${h(ра.запис.дані.назва || а)}</th><th>${h(рб.запис.дані.назва || б)}</th></tr></thead><tbody>${рядки}</tbody></table>
      <div class="form-row" style="margin-top:14px"><label>Підстава рішення</label><input id="підстава-пари" placeholder="Документ або конкретні відмінності"/></div><div class="form-errors" id="помилка-пари"></div>
      <p class="muted">Автоматичного злиття немає. Старі посилання збережені.</p>`,
    підвал: `<button class="btn" onclick="рішення_пари('уточнення')">Потрібне уточнення</button><button class="btn primary" onclick="рішення_пари('різні')">Різні записи</button>`};
  render();
}
async function рішення_пари(рішення) {
  const п = Д.шухляда.пара, підстава = (document.getElementById('підстава-пари') || {}).value || '';
  if (!підстава.trim()) { document.getElementById('помилка-пари').textContent = 'Потрібна підстава: документ або конкретні відмінності.'; document.getElementById('підстава-пари').focus(); return; }
  const в = await надіслати('знання-карантин-пара', {довідник: п.довідник, а: п.а, б: п.б, група: К.група, рішення, підстава});
  if (!в.ok) { document.getElementById('помилка-пари').textContent = (в.помилки || ['не вдалося']).join('; '); return; }
  Д.шухляда = null; toast('Рішення щодо пари записано в журнал. Записи не злито.');
  await відкрити_карантин(К.група, true);
}

/* Розбір запису: 1. Підстава → 2. Порівняння → 3. Результат (вигляд З2 resolve-1…3). */
async function відкрити_розбір(довідник, ід, група, без_запису) {
  Д.кошик = 'карантин'; Д.шухляда = null; К.рядок = ід;
  К.розбір = {довідник, ід, група, крок: 1, запис: null, проблеми: [], помилки: [], перегляд: null, результат: null,
             форма: {рішення: 'людина', поле: ПОЛЕ_ГРУПИ[група] || '', стане: '', підстава: '', пояснення: ''}};
  if (!без_запису) history.pushState(null, '', location.pathname + адреса_карантину());
  render();
  const [з, п] = await Promise.all([взяти('знання-запис', {довідник, ід}), взяти('знання-карантин-запис', {довідник, ід})]);
  if (!К.розбір || К.розбір.ід !== ід) return;
  К.розбір.запис = з; К.розбір.проблеми = п.проблеми || [];
  if (!К.розбір.форма.поле) К.розбір.форма.поле = (поля_схеми(довідник)[0] || {}).ключ || '';
  render();
}
function форма_розбору() {
  const ф = К.розбір.форма, ч = н => (document.querySelector(`#форма-розбору [name="${н}"]`) || {}).value;
  ['рішення', 'поле', 'стане', 'підстава', 'пояснення'].forEach(к => { const в = ч(к); if (в !== undefined) ф[к] = в; });
  return ф;
}
async function до_порівняння() {
  const ф = форма_розбору(), р = К.розбір;
  const в = await надіслати('знання-розбір', {довідник: р.довідник, ід: р.ід, група: р.група, ...ф, лише_показати: true});
  if (!в.ok) { р.помилки = в.помилки || ['не вдалося']; render(); return; }
  р.помилки = []; р.перегляд = в; р.крок = 2; render(); window.scrollTo(0, 0);
}
async function зафіксувати_розбір() {
  const р = К.розбір, ф = р.форма;
  const в = await надіслати('знання-розбір', {довідник: р.довідник, ід: р.ід, група: р.група, ...ф});
  if (!в.ok) { р.помилки = в.помилки || ['не вдалося']; р.крок = 1; render(); return; }
  р.результат = в; р.крок = 3; К.огляд = null; render(); window.scrollTo(0, 0);
}
function повернутись_на_місце() {
  const група = К.розбір ? К.розбір.група || К.група : К.група;
  К.розбір = null; відкрити_карантин(група);
}
async function журнал_розбору() {
  const р = К.розбір; Д.обраний = р.довідник;
  await відкрити_запис(р.ід);
  document.querySelector('.drawer-body')?.scrollTo(0, 1e6);
}
function значення_розбору(з) {
  if (з === null || з === undefined || з === '') return '—';
  return typeof з === 'object' ? JSON.stringify(з) : String(з);
}
function розбір_вид() {
  const р = К.розбір, з = р.запис;
  const назва = з && з.є ? (з.запис.дані.назва || з.запис.дані.товар || р.ід) : '…';
  const кроки = ['1. Підстава', '2. Порівняння', '3. Результат'].map((т, і) => `<span class="${р.крок === і + 1 ? 'on' : ''}">${т}</span>`).join('');
  const заголовок = `<div class="розбір-заг"><h2>Розбір · ${h(назва)}</h2><div class="section-note">Сирий запис → джерело → проблема → використання → було / стане → нова версія</div><button class="btn small" onclick="журнал_розбору()">До запису</button></div><div class="розбір-кроки">${кроки}</div>`;
  if (!з) return `<section class="кар">${заголовок}<div class="info-band">Читаю запис…</div></section>`;
  if (!з.є) return `<section class="кар">${заголовок}<div class="info-band">Запису немає.</div></section>`;
  if (р.крок === 3) {
    const в = р.результат;
    const текст = в.рішення === 'уточнення' ? 'Запис не змінено. Позначку «потрібне уточнення джерела» записано в історію запису.'
      : `Оригінал версії ${в.версія_до} збережено. Створено версію ${в.версія_після}. Карантин лишається до повторних предметних перевірок.`;
    return `<section class="кар">${заголовок}<div class="розбір-картка"><h3>Результат зафіксовано</h3><p>${h(текст)}</p><div class="розбір-дії"><button class="btn primary" onclick="повернутись_на_місце()">Повернутись на місце</button><button class="btn" onclick="журнал_розбору()">Журнал</button></div></div></section>`;
  }
  if (р.крок === 2) {
    const п = р.перегляд;
    const таблиця_ = п.зміни.length ? `<table class="import-table"><thead><tr><th>Поле</th><th>Було</th><th>Стане</th></tr></thead><tbody>${п.зміни.map(х => `<tr><td><b>${h(х.назва)}</b></td><td>${h(значення_розбору(х.було))}</td><td>${h(значення_розбору(х.стане))}</td></tr>`).join('')}</tbody></table>`
      : '<p>Запис не зміниться: буде лише позначка «потрібне уточнення джерела» з поясненням.</p>';
    return `<section class="кар">${заголовок}<div class="розбір-картка"><h3>Було → стане · без запису в програму</h3>${таблиця_}
      <p>Рішення: ${h(п.рішення_назва)}${п.підстава ? ' · підстава: ' + h(п.підстава) : ''}${п.пояснення ? '<br><span class="muted">' + h(п.пояснення) + '</span>' : ''}</p>
      <div class="drawer-alert">Нова версія не змінить старих знімків. Залежні допуски залишаються на повторну перевірку. Перенесення складу чи одиниць не робимо механічно.</div>
      <div class="розбір-дії"><button class="btn primary" onclick="зафіксувати_розбір()">Зафіксувати</button><button class="btn" onclick="К.розбір.крок=1;render()">Назад до уточнення</button></div></div></section>`;
  }
  const ф = р.форма, поля = поля_схеми(р.довідник);
  const сире = JSON.stringify(з.запис.дані, null, 2);
  const проблеми = р.проблеми.length ? р.проблеми.map(х => `<p><b>${h(х.назва)}</b><br>${h(х.правило)}${х.чекає_перевірки ? '<br><small class="muted">виправлено — чекає повторної перевірки</small>' : ''}</p>`).join('') : '<p class="muted">Зараз запис не в карантині.</p>';
  const джерела = (з.запис.джерела || []).map(д => `<div class="mini-source"><b>${h(д.назва)}</b></div>`).join('') || '<div class="muted">Джерел немає.</div>';
  return `<section class="кар">${заголовок}<div class="розбір-сітка"><div class="розбір-картка" id="форма-розбору"><h3>Було · оригінал збережеться</h3><pre class="розбір-сире">${h(сире)}</pre>
    <div class="form-cols"><div class="form-row"><label>Яке поле</label><select name="поле">${поля.map(п => `<option value="${h(п.ключ)}" ${п.ключ === ф.поле ? 'selected' : ''}>${h(п.назва)}</option>`).join('')}</select></div>
    <div class="form-row"><label>Рішення</label><select name="рішення">${[['людина', 'Виправлення людиною'], ['пробіли', 'Лише пробіли по краях'], ['уточнення', 'Потрібне уточнення джерела']].map(([к, т]) => `<option value="${к}" ${к === ф.рішення ? 'selected' : ''}>${т}</option>`).join('')}</select></div></div>
    <div class="form-row"><label>Стане</label><textarea name="стане" placeholder="Нове значення; склад або список — JSON">${h(ф.стане)}</textarea></div>
    <div class="form-row"><label>Підстава / документ</label><input name="підстава" value="${h(ф.підстава)}" placeholder="Посилання на джерело, його дату та фрагмент"/></div>
    <div class="form-row"><label>Пояснення</label><textarea name="пояснення" placeholder="Що саме перевірено; чого ще не знаємо">${h(ф.пояснення)}</textarea></div>
    ${р.помилки.length ? `<div class="form-errors">${р.помилки.map(h).join('<br>')}</div>` : ''}
    <div class="розбір-дії"><button class="btn primary" onclick="до_порівняння()">Далі: було → стане</button><button class="btn" onclick="повернутись_на_місце()">До групи</button></div></div>
    <aside><div class="розбір-картка"><h3>Проблема й залежності</h3>${проблеми}<p class="muted">Обсяг використання — у картці. Карантин не знімається однією кнопкою «перевірено».</p></div>
    <div class="розбір-картка"><h3>Джерела</h3>${джерела}</div></aside></div></section>`;
}

/* Механічні виправлення групою — лише пробіли по краях і повторні пробіли, після перегляду «було → стане». */
async function механічні_перегляд() {
  Д.шухляда = {вид: 'текст', широка: true, розділ: 'Механічні виправлення', заголовок: 'Пробіли по краях і повторні пробіли', html: '<div class="muted">Шукаю…</div>'}; render();
  const в = await взяти('знання-механічні');
  const зміни = в.зміни || [], записів = new Set(зміни.map(х => х.довідник + '|' + х.ід)).size;
  const видно = т => h(т).replace(/^ +| +$/g, м => '␣'.repeat(м.length)).replace(/  +/g, м => '␣'.repeat(м.length)).replace(/\n/g, '↵');
  Д.шухляда = {вид: 'текст', широка: true, розділ: 'Механічні виправлення', заголовок: 'Пробіли по краях і повторні пробіли',
    html: зміни.length ? `<p>Знайдено ${число(зміни.length)} ${множина(зміни.length, 'значення', 'значення', 'значень')} у ${число(записів)} ${множина(записів, 'записі', 'записах', 'записах')}. Зміст не змінюється; кожен запис отримає нову версію з правилом як підставою, стара лишається редакцією.</p>
      <div style="max-height:56vh;overflow:auto;border:1px solid var(--border);border-radius:8px"><table class="import-table"><thead><tr><th>Довідник</th><th>Запис</th><th>Поле</th><th>Було</th><th>Стане</th></tr></thead><tbody>${зміни.map(х => `<tr><td>${h(назва_довідника(х.довідник))}</td><td>${h(х.запис)}</td><td>${h(х.назва_поля)}</td><td class="кар-було">${видно(х.було)}</td><td>${h(х.стане)}</td></tr>`).join('')}</tbody></table></div>
      <p class="muted">␣ — пробіл, ↵ — перенос рядка. Склад, речовини, одиниці, ПДВ механічно не змінюються.</p>`
      : '<p>Зайвих пробілів у текстах бази немає — механічно змінювати нічого.</p>',
    підвал: зміни.length ? `<button class="btn" onclick="Д.шухляда=null;render()">Скасувати</button><button class="btn primary" onclick="застосувати_механічні()">Застосувати до ${число(записів)} ${множина(записів, 'запису', 'записів', 'записів')}</button>` : '',
    зміни};
  render();
}
async function застосувати_механічні() {
  const вибрані = [...new Map(Д.шухляда.зміни.map(х => [х.довідник + '|' + х.ід, {довідник: х.довідник, ід: х.ід}])).values()];
  const в = await надіслати('знання-механічні-застосувати', {вибрані});
  Д.шухляда = null;
  toast(в.ok ? `Механічно виправлено записів: ${в.записів}. Старі версії лишились редакціями.` : (в.помилки || ['не вдалося']).join('; '));
  if (Д.кошик === 'карантин') await відкрити_карантин(К.група, true); else render();
}
