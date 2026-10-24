// Екран «Поля» за стилем A (план «стиль A», К3; макети 05-1, 05-2, 05-3, 05-state-*).
// Карта, реєстр і картка вибраного поля працюють разом: клік по контуру = клік по рядку.
// Режими: «Карта + реєстр» (основний), «Карта», «Реєстр» зі станом вибірки.
// «+ Поле»: намалювати контур на карті, завантажити межі з файлу (Shapefile, KML, GeoJSON…)
// або завести поле лише з назвою. Зміна контуру — нова версія, попередня лишається в архіві поля.
// Дані — `/api/поля-господарства` і `/api/контури-господарства`; немає — так і пишеться.
// Працює в робочому просторі (`простір.html`): Е, шапка(), тіло(), намалювати().
'use strict';

const П3 = {режим: 'карта-реєстр', пошук: '', вибране: null, дані: null, карта: null, малювання: null, сезон: 'останній'};
const _т3 = т => String(т === null || т === undefined ? '' : т)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const _ч1 = н => н === null || н === undefined ? '—' : Number(н).toLocaleString('uk-UA', {maximumFractionDigits: 1});
const _поля3 = н => { const д = н % 10, с = н % 100;
  return д === 1 && с !== 11 ? 'поле' : (д >= 2 && д <= 4 && (с < 12 || с > 14) ? 'поля' : 'полів'); };

function дані_полів(ключ, заново) {
  if (заново || !П3.дані || П3.дані.господарство !== ключ) {
    П3.дані = {господарство: ключ, обіцянка: fetch('/api/' + encodeURIComponent('поля-господарства') + '?господарство='
      + encodeURIComponent(ключ)).then(в => в.json()).catch(() => ({поля: [], вибірка: []}))};
  }
  return П3.дані.обіцянка;
}
function _забути_контури(ключ) { if (typeof _КОНТУРИ !== 'undefined') delete _КОНТУРИ[ключ]; }

// «Дані» поля в реєстрі: чого бракує — словами; повне — «усе є».
function _бракує3(п) {
  const б = [];
  if (!п.контур) б.push('межі');
  if (!п.сезонів) б.push('історія');
  if (!п.ґрунт) б.push('ґрунт');
  if (!п.метеоточка) б.push('погода');
  return б;
}

async function екран_поля() {
  const г = Е.обране;
  if (!г) return тіло('<div class="а-порожньо">Господарство не обране.</div>');
  const га = г.поля.reduce((с, п) => с + (Number(п.площа_га) || 0), 0);
  шапка('Поля господарства', `${г.поля.length} ${_поля3(г.поля.length)}${га ? ' · ' + Math.round(га).toLocaleString('uk-UA') + ' га з контуру' : ''} · реєстр і карта пов'язані`);
  тіло(`
    <div class="а-ряд-дій">
      <label class="а-пошук"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M17 17L23 23M19 10A9 9 0 1 0 1 10A9 9 0 1 0 19 10"/></svg>
        <input type="search" id="пошук-05" placeholder="Пошук поля, культури…" value="${_т3(П3.пошук)}" aria-label="Пошук поля, культури"></label>
      ${вкладки([['карта-реєстр', 'Карта + реєстр'], ['карта', 'Карта'], ['реєстр', 'Реєстр']], П3.режим)}
      <button type="button" class="а-кн головна" id="нове-поле-05">+ Поле</button>
    </div>
    <div class="а-поля режим-${П3.режим}">
      <div class="а-ліва">
        ${П3.режим === 'реєстр' ? '<h2 class="а-заг">Реєстр полів</h2>' : `<div class="а-карта поля" id="карта-05"></div>
          <div class="а-підпис-карти" id="карта-05-підпис"></div>`}
        ${П3.режим === 'карта' ? '' : `<h2 class="а-заг" ${П3.режим === 'реєстр' ? 'hidden' : ''}>Поля (<span id="лічба-05">${г.поля.length}</span>)</h2>
          <div class="а-сезони" id="сезони-05" role="group" aria-label="Сезон у реєстрі"></div>
          <div id="реєстр-05"><div class="а-порожньо">читаю поля…</div></div>`}
        ${П3.режим === 'реєстр' ? '<h2 class="а-заг" style="margin-top:40px">Стан вибірки</h2><div id="вибірка-05"></div>' : ''}
      </div>
      <aside class="а-права" id="права-05">
        ${П3.режим === 'реєстр' ? '<div class="а-карта поля мала" id="карта-05"></div><div class="а-підпис-карти" id="карта-05-підпис"></div>' : ''}
        <div class="а-картка" id="інспектор-05"><div class="а-порожньо">Оберіть поле на карті або в реєстрі.</div></div>
      </aside>
    </div>
    <div class="а-малювання" id="малювання-05" hidden></div>`);
  document.getElementById('пошук-05').oninput = е => { П3.пошук = е.target.value; реєстр_05(); };
  document.querySelectorAll('.а-вкладки [data-вкладка]').forEach(к => к.onclick = () => { П3.режим = к.dataset.вкладка; екран_поля(); });
  document.getElementById('нове-поле-05').onclick = () => нове_поле_05();
  П3.карта = карта_господарства(document.getElementById('карта-05'), {господарство: г.ключ, місце: г.місце, підписи: true,
    вибране: П3.вибране, на_поле: ключ => обрати_05(ключ, false),
    підпис: д => { const е = document.getElementById('карта-05-підпис');
      if (е) е.textContent = д && д.без_контуру ? `${д.без_контуру} ${_поля3(д.без_контуру)} без контуру на карті не показано — їх видно в реєстрі` : ''; }});
  const д = await дані_полів(г.ключ);
  if (Е.обране !== г || Е.екран !== 'поля') return;
  if (!П3.вибране || !д.поля.some(п => п.ключ === П3.вибране)) {
    const з_контуром = д.поля.find(п => п.контур);
    П3.вибране = (з_контуром || д.поля[0] || {}).ключ || null;
  }
  реєстр_05();
  вибірка_05(д);
  інспектор_05();
  setTimeout(() => вибрати_на_карті(П3.карта, П3.вибране, false), 1500);
}

function _відфільтровані(д) {
  const п_ = П3.пошук.trim().toLowerCase();
  return д.поля.filter(п => !п_ || [п.назва, п.масив, п.культура].some(х => String(х || '').toLowerCase().includes(п_)));
}

async function реєстр_05() {
  const місце = document.getElementById('реєстр-05');
  if (!місце) return;
  const д = await дані_полів(Е.обране.ключ);
  const поля = _відфільтровані(д);
  сезони_05(д);
  const лічба = document.getElementById('лічба-05');
  if (лічба) лічба.textContent = поля.length === д.поля.length ? д.поля.length : `${поля.length} із ${д.поля.length}`;
  if (!поля.length) { місце.innerHTML = '<div class="а-порожньо">' + (д.поля.length ? 'Нічого не знайдено.' : 'Полів ще немає — додайте першим «+ Поле».') + '</div>'; return; }
  місце.innerHTML = `<table class="а-таблиця щільна"><thead><tr><th>Поле</th><th>Культура</th><th class="ч">Площа, га</th>
    <th class="ч">Урожайність, т/га</th><th>Дані</th></tr></thead><tbody>` + поля.map(п => {
    const б = _бракує3(п);
    // Площа поля — лише з контуру (Власник 24.10); без контуру — так і сказано, заявлена не підставляється.
    const площа = п.площа_га !== null ? _ч1(п.площа_га) : '<small class="а-тихо-р">немає контуру</small>';
    // Сезон над таблицею: «останній» — останній запис кожного поля; рік — культура й урожай саме того року.
    const с = П3.сезон === 'останній' ? {культура: п.культура, урожай: п.урожай, рік: п.сезон}
      : ((п.урожаї || []).find(у => String(у.рік) === String(П3.сезон)) || {});
    return `<tr data-поле="${_т3(п.ключ)}" tabindex="0"${п.ключ === П3.вибране ? ' class="вибраний"' : ''}>
      <td><b>${_т3(п.назва)}</b></td><td>${_т3(с.культура || '—')}${П3.сезон === 'останній' && с.рік ? ` <small class="а-тихо-р">${с.рік}</small>` : ''}</td>
      <td class="ч">${площа}</td><td class="ч">${_ч1(с.урожай === undefined ? null : с.урожай)}</td>
      <td class="${б.length ? 'увага' : ''}">${б.length ? 'бракує: ' + б.join(', ') : 'усе є'}</td></tr>`; }).join('') + '</tbody></table>';
  місце.querySelectorAll('tr[data-поле]').forEach(р => {
    р.onclick = () => обрати_05(р.dataset.поле, true);
    р.onkeydown = е => { if (е.key === 'Enter') { Е.поле = р.dataset.поле; Е.екран = 'поле'; намалювати(); }
      else if (е.key === ' ') { е.preventDefault(); обрати_05(р.dataset.поле, true); } };
    р.ondblclick = () => { Е.поле = р.dataset.поле; Е.екран = 'поле'; намалювати(); };
  });
}

function сезони_05(д) {
  const місце = document.getElementById('сезони-05');
  if (!місце) return;
  const роки = [...new Set(д.поля.flatMap(п => (п.урожаї || []).map(у => String(у.рік))))].sort();
  місце.innerHTML = [['останній', 'Останній'], ...роки.map(р => [р, р])].map(([к, н]) =>
    `<button type="button" data-сезон="${_т3(к)}" aria-pressed="${П3.сезон === к}" class="${П3.сезон === к ? 'є' : ''}">${_т3(н)}</button>`).join('');
  місце.querySelectorAll('[data-сезон]').forEach(к => к.onclick = () => { П3.сезон = к.dataset.сезон; реєстр_05(); });
}

function вибірка_05(д) {
  const місце = document.getElementById('вибірка-05');
  if (!місце) return;
  місце.innerHTML = `<table class="а-таблиця"><thead><tr><th>Напрям</th><th>Є</th><th>Потребує дії</th></tr></thead><tbody>`
    + д.вибірка.map(р => `<tr><td><b>${_т3(р.напрям)}</b></td><td>${р.є} / ${р.усього}</td>
      <td class="${р.бракує ? 'увага' : ''}">${р.бракує ? р.бракує + ' ' + _поля3(р.бракує) : '—'}</td></tr>`).join('') + '</tbody></table>';
}

function обрати_05(ключ, з_реєстру) {
  П3.вибране = ключ;
  document.querySelectorAll('#реєстр-05 tr[data-поле]').forEach(р => р.classList.toggle('вибраний', р.dataset.поле === ключ));
  if (!з_реєстру) { const р = document.querySelector(`#реєстр-05 tr[data-поле="${CSS.escape(ключ)}"]`); if (р) р.scrollIntoView({block: 'nearest'}); }
  вибрати_на_карті(П3.карта, ключ, з_реєстру);
  інспектор_05();
}

async function інспектор_05(вкладка) {
  const місце = document.getElementById('інспектор-05');
  if (!місце) return;
  const д = await дані_полів(Е.обране.ключ);
  const п = д.поля.find(х => х.ключ === П3.вибране);
  if (!п) { місце.innerHTML = '<div class="а-порожньо">Оберіть поле на карті або в реєстрі.</div>'; return; }
  const к = (Е.обране.поля || []).find(х => х.ключ === п.ключ) || {};
  // Історія поля (Р7): урожай, рік і культура під кожним стовпчиком — без наведення мишкою.
  const роки = п.урожаї.filter(у => у.урожай !== null).slice(-8);
  const макс = Math.max(1, ...роки.map(у => у.урожай));
  const стовпці = роки.length ? `<p class="а-тихо" style="margin:14px 0 0">Урожай поля за роками, т/га · під стовпчиком — культура того року</p>
    <div class="а-стовпці з-культурою" role="img" aria-label="Урожайність поля за роками з культурами: ${роки.map(у => у.рік + ' ' + (у.культура || 'культура невідома') + ' ' + _ч1(у.урожай)).join('; ')}">${роки.map((у, і) =>
    `<div><b>${_ч1(у.урожай)}</b><i style="height:${Math.round(86 * у.урожай / макс)}px"${і === роки.length - 1 ? ' class="є"' : ''}></i><span>${у.рік}</span><em>${_т3(у.культура || '—')}</em></div>`).join('')}</div>` : '';
  const вк = вкладка || 'загальне';
  місце.innerHTML = `<div class="а-інспектор-шапка"><h2 class="а-назва">${_т3(п.назва)}</h2></div>
    ${вкладки([['загальне', 'Загальна інформація'], ['шари', 'Шари']], вк)}
    ${вк === 'загальне' ? `
      <h3 class="а-заг3">${_т3(п.культура || 'Культури ще немає')}</h3>
      <p class="а-тихо">${п.сезон ? 'Урожайність · ' + п.сезон : 'Історії сезонів ще немає'}</p>
      <div class="а-велике">${п.урожай !== null ? _ч1(п.урожай) + '<span> т/га</span>' : '—'}</div>
      ${стовпці}
      <ul class="а-пункти">
        <li><span>Площа</span><b>${п.площа_га !== null ? _ч1(п.площа_га) + ' га з контуру' : (п.площа_заявлена_га !== null ? _ч1(п.площа_заявлена_га) + ' га заявлена' : 'немає')}</b></li>
        <li class="${п.сезонів ? '' : 'увага'}"><span>Історія</span><b>${п.сезонів ? п.сезонів + ' сезонів' : 'немає'}</b></li>
        <li class="${п.ґрунт ? '' : 'увага'}"><span>Ґрунт</span><b>${п.ґрунт ? 'є протокол' + (п.рік_ґрунту ? ' · ' + п.рік_ґрунту : '') : 'немає протоколу'}</b></li>
        <li class="${п.метеоточка ? '' : 'увага'}"><span>Погода</span><b>${п.метеоточка ? (/^ПЗ_/.test(п.метеоточка) ? _т3(String(п.метеоточка || '').replace(/^ПЗ_0*(\d+)$/, 'Погодна зона $1')) : 'метеоточка ' + _т3(п.метеоточка)) : 'немає погоди'}</b></li>
      </ul>` : `
      <ul class="а-пункти">
        <li><span>Контур</span><b>${п.контур ? 'є' + (к.crs ? ' · EPSG:' + _т3(к.crs) : '') : 'немає'}</b></li>
        <li><span>Шарів</span><b>${к.шарів || 0}</b></li>
        <li><span>Роки шарів</span><b>${_т3((к.роки || []).join(', ') || '—')}</b></li>
        <li><span>Проб ґрунту</span><b>${к.проб || 0}</b></li>
      </ul>
      <p class="а-тихо" style="margin-top:14px">Карта шарів поля поки живе в робочому місці поля; у єдиній картці поля вона стане вкладкою «Шари».</p>
      <a class="а-посилання" href="/робоче?господарство=${encodeURIComponent(Е.обране.ключ)}&поле=${encodeURIComponent(п.ключ)}">Відкрити карту й шари поля →</a>`}
    <div class="а-дії-інспектора">
      <button type="button" class="а-кн" id="контур-05">${п.контур ? 'Змінити контур на карті' : 'Намалювати контур'}</button>
      <button type="button" class="а-кн головна широка" id="картка-05">Відкрити картку поля →</button>
    </div>`;
  місце.querySelectorAll('.а-вкладки [data-вкладка]').forEach(в => в.onclick = () => інспектор_05(в.dataset.вкладка));
  document.getElementById('картка-05').onclick = () => { Е.поле = п.ключ; Е.екран = 'поле'; намалювати(); };
  document.getElementById('контур-05').onclick = () => почати_малювання(п.ключ, п.назва, !!п.контур);
}

/* ── малювання контуру ─────────────────────────────────────────────────── */
function почати_малювання(ключ, назва, заміна) {
  if (!П3.карта) { П3.режим = 'карта'; екран_поля().then(() => почати_малювання(ключ, назва, заміна)); return; }
  const смуга = document.getElementById('малювання-05');
  смуга.hidden = false;
  смуга.innerHTML = `<b>${заміна ? 'Новий контур' : 'Контур'} поля «${_т3(назва)}»</b>
    <span id="малювання-підказка">Клацайте по карті вершини поля; подвійний клік або «Завершити» замкне контур.</span>
    <button type="button" class="а-кн" id="мал-назад">Прибрати останню точку</button>
    <button type="button" class="а-кн" id="мал-скасувати">Скасувати</button>
    <button type="button" class="а-кн головна" id="мал-завершити" disabled>Завершити</button>`;
  document.getElementById('карта-05').scrollIntoView({block: 'center'});
  const готово = async геометрія => {
    смуга.innerHTML = '<span>Зберігаю контур…</span>';
    const в = await fetch('/api/' + encodeURIComponent('контур-намальований'), {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({господарство: Е.обране.ключ, поле: ключ, геометрія})}).then(р => р.json()).catch(() => ({помилка: 'програма не відповіла'}));
    if (в.помилка || !в.гаразд) { смуга.innerHTML = `<span class="а-помилка">${_т3(в.помилка || 'Контур не збережено')}</span>
      <button type="button" class="а-кн" onclick="this.parentElement.hidden=true">Закрити</button>`; return; }
    смуга.hidden = true;
    await оновити_картотеку_05(ключ);
    сповістити_05(`Контур збережено: ${_ч1(в.площа_га)} га${заміна ? ' · попередній контур лишився в архіві поля' : ''}${в.попередження ? ' · ' + в.попередження : ''}.`);
  };
  П3.малювання = малювати_контур(П3.карта, готово, н => {
    const к = document.getElementById('мал-завершити');
    if (н < 0) { смуга.hidden = true; return; }
    if (к) к.disabled = н < 3;
    const пд = document.getElementById('малювання-підказка');
    if (пд) пд.textContent = н ? `Вершин: ${н}${н < 3 ? ' — потрібно щонайменше 3' : ''}` : 'Клацайте по карті вершини поля.';
  });
  document.getElementById('мал-назад').onclick = () => П3.малювання.назад();
  document.getElementById('мал-скасувати').onclick = () => П3.малювання.скасувати();
  document.getElementById('мал-завершити').onclick = () => П3.малювання.завершити();
}

async function оновити_картотеку_05(вибрати) {
  const д = await fetch('/api/картотека').then(р => р.json());
  Е.господарства = (д.господарства || []).map(г => ({...г, поля: г.поля || []}));
  Е.обране = Е.господарства.find(г => г.ключ === Е.обране.ключ) || Е.обране;
  _забути_контури(Е.обране.ключ);
  if (typeof забути_стан === 'function') забути_стан(Е.обране.ключ);
  дані_полів(Е.обране.ключ, true);
  if (вибрати) П3.вибране = вибрати;
  await екран_поля();
}

function сповістити_05(текст) {
  document.querySelectorAll('.а-сповіщення').forEach(х => х.remove());  // одне сповіщення за раз
  const е = document.createElement('div');
  е.className = 'а-сповіщення';
  е.setAttribute('role', 'status');
  е.textContent = текст;
  document.body.appendChild(е);
  setTimeout(() => е.remove(), 6000);
}

/* ── нове поле ─────────────────────────────────────────────────────────── */
function нове_поле_05() {
  const д = document.createElement('dialog');
  д.className = 'а-діалог';
  д.innerHTML = `<form method="dialog" id="форма-поле">
    <h2 class="а-заг">Нове поле</h2><p class="а-під">Господарство «${_т3(Е.обране.назва)}»</p>
    <fieldset class="а-спосіб"><legend>Як завести</legend>
      <label><input type="radio" name="спосіб" value="малювати" checked><span><b>Намалювати контур на карті</b><small>поле одне; межа з супутникового знімка</small></span></label>
      <label><input type="radio" name="спосіб" value="файл"><span><b>Завантажити межі з файлу</b><small>Shapefile, KML/KMZ, GeoJSON, GeoPackage — багато полів одразу</small></span></label>
      <label><input type="radio" name="спосіб" value="назва"><span><b>Лише назва, без контуру</b><small>контур можна додати пізніше</small></span></label>
    </fieldset>
    <label class="а-поле-форми" id="поле-назва">Назва поля<input id="нове-поле-назва" autocomplete="off"></label>
    <label class="а-поле-форми" id="поле-файл" hidden>Файли меж<input type="file" id="нове-поле-файли" multiple
      accept=".kml,.kmz,.zip,.shp,.dbf,.shx,.prj,.cpg,.geojson,.json,.gpkg"></label>
    <p class="а-помилка" id="нове-поле-помилка" role="alert"></p>
    <div class="а-кнопки"><button type="button" class="а-кн" value="cancel" id="нове-поле-скасувати">Скасувати</button>
      <button type="submit" class="а-кн головна" id="нове-поле-далі">Далі</button></div></form>`;
  document.body.appendChild(д);
  д.showModal();
  const спосіб = () => д.querySelector('input[name="спосіб"]:checked').value;
  д.querySelectorAll('input[name="спосіб"]').forEach(р => р.onchange = () => {
    д.querySelector('#поле-назва').hidden = спосіб() === 'файл';
    д.querySelector('#поле-файл').hidden = спосіб() !== 'файл';
  });
  д.querySelector('#нове-поле-скасувати').onclick = () => { д.close(); д.remove(); };
  д.querySelector('#форма-поле').onsubmit = async е => {
    е.preventDefault();
    const помилка = д.querySelector('#нове-поле-помилка');
    if (спосіб() === 'файл') {
      const файли = д.querySelector('#нове-поле-файли').files;
      if (!файли.length) { помилка.textContent = 'Оберіть файл меж.'; return; }
      помилка.textContent = 'Читаю межі…';
      const ф = new FormData();
      ф.append('господарство', Е.обране.ключ);
      for (const ф_ of файли) ф.append('файл', ф_);
      const в = await fetch('/api/' + encodeURIComponent('імпорт-полів'), {method: 'POST', body: ф}).then(р => р.json()).catch(() => ({}));
      if (!в.гаразд) { помилка.textContent = в.повідомлення || в.помилка || 'Межі не прочитались.'; return; }
      д.close(); д.remove();
      передпоказ_імпорту_05(в);
      return;
    }
    const назва = д.querySelector('#нове-поле-назва').value.trim();
    if (!назва) { помилка.textContent = 'Назвіть поле.'; return; }
    if ((Е.обране.поля || []).some(п => String(п.назва).toLowerCase() === назва.toLowerCase())) {
      помилка.textContent = 'Поле з такою назвою вже є в господарстві.'; return; }
    const в = await fetch('/api/' + encodeURIComponent('нове-поле'), {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({господарство: Е.обране.ключ, назва})}).then(р => р.json()).catch(() => ({}));
    if (!в.гаразд) { помилка.textContent = в.помилка || 'Поле не заведено.'; return; }
    const малювати = спосіб() === 'малювати';
    д.close(); д.remove();
    if (малювати && П3.режим === 'реєстр') П3.режим = 'карта-реєстр';
    await оновити_картотеку_05(в.ключ);
    if (малювати) почати_малювання(в.ключ, назва, false);
    else сповістити_05(`Поле «${назва}» заведено без контуру.`);
  };
}

function передпоказ_імпорту_05(в) {
  const д = document.createElement('dialog');
  д.className = 'а-діалог широкий';
  const ділянки = в.ділянки || [];
  д.innerHTML = `<h2 class="а-заг">Що буде закладено</h2>
    <p class="а-під">Знайдено ${ділянки.length} ${_поля3(ділянки.length)} на ${_ч1(в.площа_га)} га${(в.ферми || []).length ? ' · ферм: ' + в.ферми.length : ''}.
      Назва — з колонки «${_т3((в.вгадано || {}).назва || '—')}», ферма — з «${_т3((в.вгадано || {}).ферма || '—')}».
      Поля, що вже мають контур, не перезаписуються.</p>
    ${(в.попередження || []).length ? `<div class="а-примітка"><b>Увага</b>${в.попередження.map(_т3).join('<br>')}</div>` : ''}
    <div class="а-прокрутка"><table class="а-таблиця"><thead><tr><th>Поле</th><th>Ферма</th><th class="ч">Площа, га</th><th>Шматків</th></tr></thead><tbody>
      ${ділянки.map(о => `<tr><td>${_т3(о.назва)}</td><td>${_т3(о.ферма || '—')}</td><td class="ч">${_ч1(о.площа_га)}</td><td>${о.шматків || 1}</td></tr>`).join('')}
    </tbody></table></div>
    <p class="а-помилка" id="імпорт-помилка" role="alert"></p>
    <div class="а-кнопки"><button type="button" class="а-кн" id="імпорт-скасувати">Скасувати</button>
      <button type="button" class="а-кн головна" id="імпорт-закласти">Закласти ${ділянки.length} ${_поля3(ділянки.length)}</button></div>`;
  document.body.appendChild(д);
  д.showModal();
  д.querySelector('#імпорт-скасувати').onclick = () => { д.close(); д.remove(); };
  д.querySelector('#імпорт-закласти').onclick = async () => {
    const к = д.querySelector('#імпорт-закласти');
    к.disabled = true;
    const н = await fetch('/api/' + encodeURIComponent('імпорт-закласти'), {method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({господарство: Е.обране.ключ, колонка_назви: (в.вгадано || {}).назва || '', колонка_ферми: (в.вгадано || {}).ферма || ''})})
      .then(р => р.json()).catch(() => ({}));
    if (н.помилка) { д.querySelector('#імпорт-помилка').textContent = н.помилка; к.disabled = false; return; }
    д.close(); д.remove();
    await оновити_картотеку_05();
    const пропущено = (н.пропущено || []).length;
    сповістити_05(`Закладено ${н.полів || 0} ${_поля3(н.полів || 0)} · ${_ч1(н.площа_га)} га${пропущено ? ' · пропущено ' + пропущено + ' (контур уже був)' : ''}`
      + ((н.збої || []).length ? ' · збої: ' + н.збої.length : ''));
  };
}
