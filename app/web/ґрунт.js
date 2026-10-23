// Екран «Приймання аналізів ґрунту» за стилем A (план «стиль A», К8; макети 10-1, 10-2).
// Лабораторний протокол (xlsx / csv) і, за потреби, зони відбору (zip з KML чи Shapefile, gpkg,
// geojson): файл → розпізнавання → перевірка (зразки, прив'язка полів, подання «таблиця / карта»)
// → майбутні зміни → підтвердження. Методи не підміняються: pH за KCl і H₂O зберігаються окремо.
// Той самий прийом, що й раніше (`/api/ґрунт-завантажити`, `/api/ґрунт-закласти`), — новий вигляд.
// Працює в робочому просторі (`простір.html`): Е, шапка(), тіло(), вкладки(), намалювати().
'use strict';

const П10 = {г: null, крок: 0, д: null, звірка: {}, вибране: null, подання: 'таблиця', рішення: {}, карта: null, результат: null};
const _т10 = т => String(т === null || т === undefined ? '' : т)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const _ч10 = (в, з = 1) => в === null || в === undefined || в === '' ? '—' : Number(в).toLocaleString('uk-UA', {maximumFractionDigits: з});
const _д10 = д => { const т = String(д || ''); return /^\d{4}-\d\d-\d\d/.test(т) ? т.slice(0, 10).split('-').reverse().join('.') : т || '—'; };
const _мн10 = (н, ф) => { const о = Math.abs(н) % 100, д = о % 10;
  return н + ' ' + (о > 10 && о < 20 ? ф[2] : д === 1 ? ф[0] : д >= 2 && д <= 4 ? ф[1] : ф[2]); };
const КРОКИ10 = ['Файл', 'Розпізнавання', 'Перевірка', 'Майбутні зміни', 'Підтвердження'];

async function екран_ґрунт() {
  const г = Е.обране;
  if (!г) return тіло('<div class="а-порожньо">Господарство не обране.</div>');
  if (П10.г !== г.ключ) Object.assign(П10, {г: г.ключ, крок: 0, д: null, звірка: {}, вибране: null, рішення: {}, результат: null});
  шапка('Приймання аналізів ґрунту', 'Лабораторний протокол · зразки, методи й прив\'язки');
  тіло(`<ol class="а-кроки пк-кроки">${КРОКИ10.map((н, і) => `<li class="${і < П10.крок ? 'готово' : і === П10.крок ? 'є' : ''}"><span><b>${і + 1}</b></span>${н}</li>`).join('')}</ol>
    <div id="ґрунт-10"></div>`);
  const м = document.getElementById('ґрунт-10');
  ({0: файл10, 1: перевірка10, 2: перевірка10, 3: зміни10, 4: готово10}[П10.крок] || файл10)(м, г);
}

/* ── 1 · Файл ── */
function файл10(м, г) {
  м.innerHTML = `<div class="а-дві"><div class="а-ліва а-форма"><h2 class="а-заг">Протокол лабораторії</h2>
      <p class="а-під">Таблиця зразків (xlsx або csv): лабораторний номер, поле, зона й показники. Одиниці й методи — з самого протоколу.</p>
      <label class="а-поле-форми">Протокол<input type="file" id="протокол-10" accept=".xlsx,.xlsm,.csv,.txt"></label>
      <label class="а-поле-форми">Зони відбору (не обов'язково)<input type="file" id="зони-10" accept=".zip,.kml,.gpkg,.geojson"></label>
      <div class="пк-пара" style="display:grid;grid-template-columns:1fr 1fr;gap:12px">
        <label class="а-поле-форми">Номер протоколу<input id="номер-10" placeholder="якщо немає у файлі"></label>
        <label class="а-поле-форми">Дата відбору<input id="дата-10" type="date"></label></div>
      <p class="а-помилка" id="помилка-10" role="alert"></p>
      <div class="а-ряд-кнопок"><button type="button" class="а-кн головна" id="далі-10" style="min-width:240px">Розпізнати</button></div></div>
    <aside class="а-картка а-права"><h2 class="а-назва">Що перевіряється</h2>
      <ul class="а-пункти"><li>Зразок прив'язаний до поля й зони</li><li>Метод кожного показника</li><li>Дата відбору</li><li>Зона без зразка й зразок без зони</li><li>Площа зон проти контуру поля</li></ul>
      <div class="а-примітка"><b>Методи не підміняються</b>pH за KCl і за H₂O зберігаються окремо; фосфор Olsen зводиться до шкали Bray відкрито.</div></aside></div>`;
  document.getElementById('далі-10').onclick = async () => {
    const п = document.getElementById('протокол-10').files[0], з = document.getElementById('зони-10').files[0];
    if (!п && !з) { document.getElementById('помилка-10').textContent = 'Оберіть протокол лабораторії'; return; }
    const форма = new FormData();
    форма.append('господарство', г.ключ);
    форма.append('номер', document.getElementById('номер-10').value);
    форма.append('дата', document.getElementById('дата-10').value);
    if (п) форма.append('протокол', п, п.name);
    if (з) форма.append('зони', з, з.name);
    document.getElementById('помилка-10').textContent = 'читаю протокол…';
    const д = await fetch('/api/' + encodeURIComponent('ґрунт-завантажити'), {method: 'POST', body: форма}).then(в => в.json()).catch(() => ({помилка: 'не прочиталось'}));
    if (д.помилка || д.гаразд === false) { document.getElementById('помилка-10').textContent = д.помилка || д.чому || 'не прочиталось'; return; }
    Object.assign(П10, {д, крок: 2, звірка: {}, вибране: null, рішення: {}, номер: document.getElementById('номер-10').value,
      дата: document.getElementById('дата-10').value});
    намалювати();
  };
}

async function _заново10(г, дод) {
  const д = await fetch('/api/' + encodeURIComponent('ґрунт-закласти'), {method: 'POST', headers: {'Content-Type': 'application/json'},
    body: JSON.stringify(Object.assign({господарство: г.ключ, збережено: П10.д.збережено, номер: П10.номер, дата: П10.дата,
      звірка: П10.звірка, хто: 'консультант'}, дод))}).then(в => в.json()).catch(() => ({помилка: 'не вдалося'}));
  return д;
}

function _зразки10() {
  const д = П10.д, вих = [];
  (д.поля || []).forEach(п => {
    if (!(п.зразки || []).length) вих.push({поле: п.поле, у_картотеці: п.у_картотеці, лаб: null, зона: null, без_зразка: true});
    (п.зразки || []).forEach(з => вих.push(Object.assign({поле: п.поле, у_картотеці: п.у_картотеці}, з)));
  });
  return вих;
}
function _стан10(з) {
  if (!з.у_картотеці) return ['Немає поля', 'увага'];
  if (з.без_зразка) return ['Зона без зразка', 'увага'];
  if (з.pH_KCl == null && з.pH_H2O != null) return ['Інший метод', ''];
  return ['Зв\'язано', ''];
}

/* ── 2–3 · Розпізнавання й перевірка (10-1 таблиця, 10-2 карта) ── */
function перевірка10(м, г) {
  const д = П10.д, пр = д.протокол || {}, зразки = _зразки10();
  const без_поля = [...new Set((д.поля || []).filter(п => !п.у_картотеці).map(п => п.поле))];
  const колонки = д.колонки_протоколу || [];
  const методи_pH = ['pH_KCl', 'pH_H2O'].filter(к => колонки.includes(к)).map(к => к === 'pH_KCl' ? 'KCl' : 'H₂O');
  const заголовок = `<h2 class="а-заг">Протокол ${_т10(пр.номер || П10.номер || 'без номера')}</h2>
    <p class="а-під">${_т10(_д10(пр.дата || П10.дата))} · ${_мн10(д.зразків, ['зразок', 'зразки', 'зразків'])} · ${_т10(((д.збережено || {}).протокол || {}).файл || '')}${д.зон ? ' · зон відбору: ' + д.зон : ''}</p>`;
  const таблиця = `<table class="а-таблиця а-велика" id="зразки-10"><thead><tr><th>Зразок</th><th>Поле / зона</th><th>pH</th><th>Метод</th><th>Глибина</th><th>Стан</th></tr></thead><tbody>
    ${зразки.map((з, і) => { const [стан, клас] = _стан10(з);
      return `<tr tabindex="0" data-і="${і}" class="${з.поле === П10.вибране ? 'вибраний' : ''}"><td><b>${_т10(з.лаб || '—')}</b></td>
        <td>${з.у_картотеці ? _т10(з.поле) + (з.зона ? ' / зона ' + _т10(з.зона) : '') : '—'}</td>
        <td>${_ч10(з.pH_KCl != null ? з.pH_KCl : з.pH_H2O)}</td><td>${з.pH_KCl != null ? 'KCl' : з.pH_H2O != null ? 'H₂O' : '—'}</td>
        <td>${з.глибина_см ? _т10(з.глибина_см) + ' см' : '—'}</td><td class="${клас}">${стан}</td></tr>`; }).join('')}</tbody></table>`;
  м.innerHTML = `<div class="а-ряд-дій" style="margin-bottom:14px">${вкладки([['таблиця', 'Таблиця зразків'], ['карта', 'Карта зон і зразків']], П10.подання)}</div>
    ${П10.подання === 'карта' ? `<div class="а-дві"><div class="а-ліва"><div class="а-карта поля" id="карта-10"></div></div>
      <aside class="а-картка а-права"><h2 class="а-назва">Зони й зразки</h2><p class="а-під">Карта й протокол пов'язані через поле й зону</p>
        <div class="а-прокрутка" style="max-height:440px"><table class="а-таблиця" id="зразки-10"><thead><tr><th>Зразок</th><th>Поле / зона</th><th>Стан</th></tr></thead><tbody>
        ${зразки.map((з, і) => { const [стан, клас] = _стан10(з); return `<tr tabindex="0" data-і="${і}"><td><b>${_т10(з.лаб || '—')}</b></td>
          <td>${з.у_картотеці ? _т10(з.поле) + (з.зона ? ' / зона ' + _т10(з.зона) : '') : '—'}</td><td class="${клас}">${стан}</td></tr>`; }).join('')}</tbody></table></div>
        ${без_поля.length ? `<div class="а-примітка"><b>${без_поля.length} поле(я) з протоколу потребують прив'язки</b>Вкажіть поле в таблиці зразків до прийняття результатів.</div>` : ''}</aside></div>`
    : `<div class="а-дві"><div class="а-ліва">${заголовок}<div class="а-прокрутка" style="max-height:520px;margin-top:0">${таблиця}</div>
      <h2 class="а-заг" style="margin-top:40px">Походження вимірювань</h2>
      <table class="а-таблиця а-велика"><thead><tr><th>Протокол</th><th>Лабораторія</th><th>Одиниці</th><th>Підстава</th></tr></thead><tbody>
        <tr class="тихий"><td><b>${_т10(пр.номер || П10.номер || '—')}</b></td><td>${_т10(пр.лабораторія || '—')}</td><td>За кожним показником</td><td>Оригінальний файл</td></tr>
        ${методи_pH.map(м_ => `<tr class="тихий"><td><b>pH · ${м_}</b></td><td>З протоколу</td><td>pH</td><td>Без перетворення</td></tr>`).join('')}
        ${колонки.includes('P_Olsen') ? '<tr class="тихий"><td><b>Фосфор · Olsen</b></td><td>З протоколу</td><td>мг/кг</td><td>Зведено до шкали Bray × 1,4</td></tr>' : ''}
        ${колонки.includes('P_Bray') ? '<tr class="тихий"><td><b>Фосфор · Bray</b></td><td>З протоколу</td><td>мг/кг</td><td>Без перетворення</td></tr>' : ''}</tbody></table></div>
      <aside class="а-картка а-права" id="прив-10"></aside></div>`}
    <div class="а-кнопки" style="margin-top:24px"><button type="button" class="а-кн" id="назад-10">Інший файл</button>
      <button type="button" class="а-кн головна" id="далі-10" ${без_поля.length ? 'disabled title="Спершу прив\'яжіть поля"' : ''}>Переглянути майбутні зміни →</button></div>`;
  document.querySelectorAll('.а-вкладки [data-вкладка]').forEach(к => к.onclick = () => { П10.подання = к.dataset.вкладка; перевірка10(м, г); });
  document.getElementById('назад-10').onclick = () => { П10.крок = 0; намалювати(); };
  document.getElementById('далі-10').onclick = () => { П10.крок = 3; намалювати(); };
  const панель = поле => {
    П10.вибране = поле;
    м.querySelectorAll('#зразки-10 tr').forEach(р => р.classList.toggle('вибраний', (зразки[Number(р.dataset.і)] || {}).поле === поле));
    const а = document.getElementById('прив-10');
    if (!а) return;
    const п = (д.поля || []).find(х => х.поле === поле);
    if (п && !п.у_картотеці) {
      а.innerHTML = `<h2 class="а-назва">Прив'язка «${_т10(поле)}»</h2><p class="а-під">Поле з протоколу не знайдено в картотеці</p>
        <div class="а-форма"><label>Поле<select id="поле-10"><option value="">Оберіть поле</option>${(г.поля || []).slice().sort((а_, б_) => String(а_.назва).localeCompare(String(б_.назва), 'uk')).map(х =>
          `<option value="${_т10(х.ключ)}">${_т10(х.назва || х.ключ)}</option>`).join('')}</select></label>
          <label>Дата відбору<input value="${_т10(_д10(пр.дата || П10.дата))}" disabled></label>
          <label>Метод pH<input value="${_т10(методи_pH.join(' і ') || '—')} · з протоколу" disabled></label></div>
        <div class="а-примітка"><b>Методи не підміняються</b>KCl та H₂O зберігаються окремо.</div>
        <button type="button" class="а-кн головна широка" id="прив'язати-10" style="margin-top:22px">Прив'язати й перевірити ще раз</button>`;
      document.getElementById('прив\'язати-10').onclick = async () => {
        const ключ = document.getElementById('поле-10').value;
        if (!ключ) return;
        П10.звірка[поле] = ключ;
        const н = await _заново10(г, {лише_показати: true});
        if (!н.помилка) { П10.д = Object.assign({}, П10.д, н, {збережено: П10.д.збережено}); П10.вибране = ключ; }
        перевірка10(м, г);
      };
    } else {
      const к = (д.поля || []).filter(х => х.у_картотеці).length;
      а.innerHTML = `<h2 class="а-назва">Перевірка протоколу</h2><p class="а-під">${к} полів прив'язано${без_поля.length ? ' · ' + без_поля.length + ' потребують прив\'язки' : ''}</p>
        <ul class="а-пункти">${(д.конфлікти || []).slice(0, 8).map(х => `<li class="увага"><span>${_т10(х.поле || '')}</span><b>${_т10(х.що || '')}</b></li>`).join('')}
          ${(д.попередження || []).slice(0, 6).map(х => `<li class="увага"><span>${_т10(х.поле || '')}</span><b>${_т10(х.що || '')}</b></li>`).join('')}
          ${!(д.конфлікти || []).length && !(д.попередження || []).length ? '<li><span>Розбіжностей не знайдено</span></li>' : ''}</ul>
        <div class="а-примітка"><b>Методи не підміняються</b>KCl та H₂O зберігаються окремо.</div>`;
    }
  };
  м.querySelectorAll('#зразки-10 tr[data-і]').forEach(р => { const з = зразки[Number(р.dataset.і)];
    р.onclick = () => панель(з.поле); р.onkeydown = е => { if (е.key === 'Enter') панель(з.поле); }; });
  панель(П10.вибране || без_поля[0] || null);
  if (П10.подання === 'карта') {
    const стан = карта_господарства(document.getElementById('карта-10'), {господарство: г.ключ});
    if (стан) {
      const точки = зразки.filter(з => з.широта != null && з.довгота != null);
      // Контури зон із файлу зон (кожна зона — один раз), під точками зразків.
      const бачені = new Set();
      точки.forEach(з => { const к = з.поле + '/' + з.зона;
        if (з.контур && !бачені.has(к)) { бачені.add(к);
          L.geoJSON(з.контур, {style: {color: '#ffd166', weight: 1.5, fillColor: '#ffd166', fillOpacity: .12}, interactive: false}).addTo(стан.карта); } });
      точки.forEach(з => L.circleMarker([з.широта, з.довгота], {radius: 6, color: '#fff', weight: 2, fillColor: '#087f7b', fillOpacity: 1})
        .bindTooltip(_т10((з.лаб || '') + ' · ' + з.поле + (з.зона ? ' / зона ' + з.зона : '')), {permanent: точки.length <= 30, direction: 'right', className: 'карта-мітка'})
        .addTo(стан.карта));
      if (точки.length) стан.карта.fitBounds(L.latLngBounds(точки.map(з => [з.широта, з.довгота])).pad(0.3));
    }
  }
}

/* ── 4 · Майбутні зміни ── */
function зміни10(м, г) {
  const пк = П10.д.пакет || {}, рішення = П10.рішення;
  const змістовні = (пк.рядки || []).filter(р => р.стан !== 'без_змін');
  const конфлікти = змістовні.filter(р => р.стан === 'конфлікт');
  м.innerHTML = `<div class="а-дві"><div class="а-ліва"><h2 class="а-заг">Що зміниться після прийому</h2>
      <p class="а-під">${змістовні.length} записів аналізу${конфлікти.length ? ' · ' + конфлікти.length + ' вже є з іншими значеннями' : ''}${пк.повтор_файла ? ' · цей протокол уже приймали' : ''}</p>
      ${змістовні.length ? `<div class="а-прокрутка" style="max-height:560px;margin-top:0"><table class="а-таблиця"><thead><tr><th>Поле</th><th>Рік</th><th>Запис</th><th>Стан</th><th></th></tr></thead><tbody>
      ${змістовні.slice(0, 400).map(р => `<tr class="тихий"><td><b>${_т10(р.поле)}</b></td><td>${_т10(р.рік)}</td><td>${_т10(р.ключ)}</td>
        <td class="${р.стан === 'конфлікт' ? 'увага' : ''}">${{нове: 'Новий аналіз', змінюється: 'Уточнення', конфлікт: 'Вже є інший', прибирається: 'Прибирається'}[р.стан] || р.стан}</td>
        <td>${р.стан === 'конфлікт' ? `<label style="display:flex;gap:8px;align-items:center"><input type="checkbox" data-взяти="${р.ід}" ${рішення[р.ід] ? 'checked' : ''}> взяти з протоколу</label>` : ''}</td></tr>`).join('')}</tbody></table></div>`
        : '<div class="а-порожньо">Усе з протоколу вже є в історії полів — змін немає.</div>'}</div>
    <aside class="а-картка а-права"><h2 class="а-назва">Підсумок пакета</h2><p class="а-під">Протокол ${_т10((П10.д.протокол || {}).номер || П10.номер || '')}</p>
      <div class="а-велике" style="color:var(--текст)">${змістовні.length}</div><p class="а-під">записів аналізу</p>
      <ul class="а-пункти"><li><span>Нові</span><b>${змістовні.filter(х => х.стан === 'нове').length}</b></li>
        <li class="${конфлікти.length ? 'увага' : ''}"><span>Вже є з іншими значеннями</span><b>${конфлікти.length}</b></li></ul>
      <div class="а-примітка"><b>Протоколи різних дат не перетираються</b>Кожен аналіз — окремий запис історії поля за роком відбору.</div>
      <p class="а-помилка" id="помилка-10" role="alert"></p>
      <button type="button" class="а-кн головна широка" id="підтвердити-10" style="margin-top:18px" ${змістовні.length ? '' : 'disabled'}>Підтвердити прийом</button>
      <button type="button" class="а-кн широка" id="назад-10" style="margin-top:10px">Назад до перевірки</button></aside></div>`;
  м.querySelectorAll('[data-взяти]').forEach(в => в.onchange = () => { рішення[в.dataset.взяти] = в.checked; });
  document.getElementById('назад-10').onclick = () => { П10.крок = 2; намалювати(); };
  document.getElementById('підтвердити-10').onclick = async () => {
    document.getElementById('підтвердити-10').disabled = true;
    const в = await _заново10(г, {прийняти_конфлікти: Object.keys(рішення).filter(к => рішення[к]).map(Number)});
    if (в.помилка || в.гаразд === false) { document.getElementById('помилка-10').textContent = в.помилка || в.чому || 'не записано';
      document.getElementById('підтвердити-10').disabled = false; return; }
    if (typeof забути_стан === 'function') забути_стан(г.ключ);
    П10.результат = в; П10.крок = 4; намалювати();
  };
}

/* ── 5 · Підтвердження ── */
function готово10(м, г) {
  const р = (П10.результат || {}).ревізія;
  м.innerHTML = `<div class="а-дві"><div class="а-ліва"><h2 class="а-заг">${р ? 'Аналізи прийнято' : 'Змін не було'}</h2>
      <p class="а-під">${р ? `Ревізія даних № ${_т10(р.номер)} · записано: ${_т10((р.зміни || []).length)}` : 'Історія полів не змінилась.'}</p>
      <div class="а-примітка"><b>Що треба перерахувати</b>Ґрунт полів, оцінки полів, еталон і звіт оновляться після перерахунку з підписом.</div>
      <div class="а-ряд-кнопок"><a class="а-кн головна" href="#${encodeURIComponent(г.ключ)}/дані/розрахунки">Перерахувати →</a>
        <button type="button" class="а-кн" id="ще-10">Прийняти ще протокол</button></div></div></div>`;
  document.getElementById('ще-10').onclick = () => { Object.assign(П10, {крок: 0, д: null, результат: null}); намалювати(); };
}
