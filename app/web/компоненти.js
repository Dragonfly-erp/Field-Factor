// Спільні компоненти робочої області (контракт 25.10, Е1.3; вигляд — З1 COMPONENTS).
// Показник, чип впевненості, шухляда походження, правий інспектор, діалог, журнал і шар
// «Режим перевірки». Розмітка — класи стилю A (`стиль-а.css`), кольори — токени `стиль.css`.
//
// Правила, які тут тримаються для всіх екранів:
//   - «—» не нуль: число, якого немає, показується рискою, а не 0;
//   - довіра — кольором і словом: висока — темно-зелене, низька — світло-зелене, мінус — червоне;
//   - шухляда й інспектор закриваються Esc і повертають фокус туди, звідки їх відкрили;
//   - інспектор на 1440 лягає поверх області (360 px), на 1920 — окремою колонкою (390 px);
//   - діалог тримає фокус; невдалий запис не стирає введене;
//   - службові позначки видно лише в «Режимі перевірки», вимкненому за замовчуванням.
'use strict';

const _е_к = т => String(т === null || т === undefined ? '' : т)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

// ── число й показник ───────────────────────────────────────────────────────
function число_або_риска(з, знаків = 0) {
  if (з === null || з === undefined || з === '' || Number.isNaN(Number(з))) return '—';
  return Number(з).toLocaleString('uk-UA', {maximumFractionDigits: знаків, minimumFractionDigits: знаків});
}

// Показник: одне число, одиниця, обсяг і джерело. Клік відкриває походження.
function показник_html({ід, число, знаків = 0, одиниця = '', підпис = '', обсяг = '', походження = null}) {
  const є = число !== null && число !== undefined && число !== '';
  return `<div class="а-показник${є ? '' : ' немає'}"${ід ? ` id="${_е_к(ід)}"` : ''}>
    ${походження ? `<button type="button" class="а-показник-число" data-походження="${_е_к(JSON.stringify(походження))}"
      title="Звідки число">` : '<span class="а-показник-число">'}${число_або_риска(число, знаків)}${є && одиниця ? ' <small>' + _е_к(одиниця) + '</small>' : ''}${походження ? '</button>' : '</span>'}
    ${підпис ? `<span class="а-показник-підпис">${_е_к(підпис)}</span>` : ''}${обсяг ? `<span class="а-показник-обсяг">${_е_к(обсяг)}</span>` : ''}</div>`;
}

// ── чип впевненості ───────────────────────────────────────────────────────
const ВПЕВНЕНІСТЬ = {висока: ['висока', 'Висока впевненість'], низька: ['низька', 'Низька впевненість'], мінус: ['мінус', 'Мінус']};
function чип_html(рівень, текст) {
  const [клас, слово] = ВПЕВНЕНІСТЬ[рівень] || ['', String(рівень || '')];
  return `<span class="а-чип ${клас}">${_е_к(текст || слово)}</span>`;
}

// ── шар над областю: шухляда, інспектор ────────────────────────────────────
// Один верхній шар за раз; Esc закриває; фокус повертається до того, хто відкрив.
const _ШАР = {вузол: null, джерело: null};
function закрити_шар() {
  const в = _ШАР.вузол, д = _ШАР.джерело;
  _ШАР.вузол = _ШАР.джерело = null;
  if (в) в.remove();
  document.body.classList.remove('з-інспектором');
  if (д && document.contains(д)) д.focus();
}
if (typeof document !== 'undefined') document.addEventListener('keydown', п => {
  if (п.key === 'Escape' && _ШАР.вузол && !document.querySelector('dialog[open]')) { п.preventDefault(); закрити_шар(); }
});
function _відкрити_шар(вузол, джерело) {
  закрити_шар();
  _ШАР.вузол = вузол;
  _ШАР.джерело = джерело || document.activeElement;
  document.body.appendChild(вузол);
  const ціль = вузол.querySelector('[data-закрити]') || вузол;
  ціль.focus();
}

// Шухляда походження (до 640 px): запис, метод, дата, одиниці, джерело, впевненість, обмеження.
const ПОЛЯ_ПОХОДЖЕННЯ = [['запис', 'Запис'], ['метод', 'Метод'], ['дата', 'Дата'], ['одиниці', 'Одиниці'],
  ['джерело', 'Джерело'], ['впевненість', 'Впевненість'], ['обмеження', 'Обмеження']];
function відкрити_походження(п, джерело) {
  const в = document.createElement('div');
  в.className = 'а-шухляда-тло';
  в.innerHTML = `<aside class="а-шухляда" role="dialog" aria-modal="true" aria-label="Походження числа">
    <div class="а-шар-шапка"><h2>${_е_к(п.назва || 'Звідки число')}</h2>
      <button type="button" class="а-кн" data-закрити aria-label="Закрити походження">Закрити</button></div>
    <dl class="а-походження">${ПОЛЯ_ПОХОДЖЕННЯ.map(([к, н]) => `<dt>${н}</dt><dd>${п[к] === undefined || п[к] === null || п[к] === '' ? '—' : _е_к(п[к])}</dd>`).join('')}</dl>
    ${п.службове ? `<p class="лише-перевірка">${_е_к(п.службове)}</p>` : ''}</aside>`;
  в.onclick = е => { if (е.target === в || е.target.closest('[data-закрити]')) закрити_шар(); };
  _відкрити_шар(в, джерело);
}
// Будь-який показник із походженням відкриває шухляду — без окремого обробника на кожному екрані.
if (typeof document !== 'undefined') document.addEventListener('click', е => {
  const к = е.target.closest('[data-походження]');
  if (!к) return;
  try { відкрити_походження(JSON.parse(к.dataset.походження), к); } catch (_) { /* зіпсоване походження — не відкриваємо */ }
});

// Правий інспектор: стислий паспорт рядка, підстава, наступна дія. Без повного звіту й другого реєстру.
function відкрити_інспектор({заголовок, вміст}, джерело) {
  const в = document.createElement('aside');
  в.className = 'а-інспектор';
  в.setAttribute('role', 'complementary');
  в.setAttribute('aria-label', заголовок || 'Інспектор');
  в.tabIndex = -1;
  в.innerHTML = `<div class="а-шар-шапка"><h2>${_е_к(заголовок || '')}</h2>
    <button type="button" class="а-кн" data-закрити aria-label="Закрити інспектор">Закрити</button></div>
    <div class="а-інспектор-тіло">${вміст || ''}</div>`;
  в.querySelector('[data-закрити]').onclick = закрити_шар;
  _відкрити_шар(в, джерело);
  document.body.classList.add('з-інспектором');  // після _відкрити_шар: той спершу закриває попередній шар
  return в;
}

// ── діалог ─────────────────────────────────────────────────────────────────
// Нативний модальний <dialog>: фокус лишається всередині, Esc закриває, фокус повертається до виклику.
// дія(форма) повертає {гаразд, помилка}; за помилки діалог лишається відкритим з усім введеним.
function відкрити_діалог({заголовок, вміст, кнопка = 'Зберегти', дія}) {
  const джерело = document.activeElement;
  const д = document.createElement('dialog');
  д.className = 'а-діалог';
  д.innerHTML = `<form method="dialog" class="а-форма"><h2>${_е_к(заголовок || '')}</h2>${вміст || ''}
    <p class="а-помилка" role="alert" hidden></p>
    <div class="а-ряд-кнопок"><button type="submit" class="а-кн головна">${_е_к(кнопка)}</button>
      <button type="button" class="а-кн" data-скасувати>Скасувати</button></div></form>`;
  const закрити = () => { д.close(); };
  д.addEventListener('close', () => { д.remove(); if (джерело && document.contains(джерело)) джерело.focus(); });
  д.querySelector('[data-скасувати]').onclick = закрити;
  // Tab і Shift+Tab ходять по колу всередині діалогу: фокус не тікає ні під діалог, ні в рядок браузера.
  д.addEventListener('keydown', п => {
    if (п.key !== 'Tab') return;
    const ціль = [...д.querySelectorAll('button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])')]
      .filter(х => !х.disabled && х.offsetParent !== null);
    if (!ціль.length) return;
    const перший = ціль[0], останній = ціль[ціль.length - 1];
    if (п.shiftKey && document.activeElement === перший) { п.preventDefault(); останній.focus(); }
    else if (!п.shiftKey && document.activeElement === останній) { п.preventDefault(); перший.focus(); }
  });
  д.querySelector('form').onsubmit = async е => {
    е.preventDefault();
    const помилка = д.querySelector('.а-помилка');
    помилка.hidden = true;
    const в = дія ? await Promise.resolve(дія(е.target)).catch(х => ({гаразд: false, помилка: String(х && х.message || х)})) : {гаразд: true};
    if (в && в.гаразд === false) { помилка.textContent = в.помилка || 'Не вдалося зберегти — введене лишилось.'; помилка.hidden = false; return; }
    закрити();
  };
  document.body.appendChild(д);
  д.showModal();
  return д;
}

// ── журнал ─────────────────────────────────────────────────────────────────
// Об'єкт, обсяг, редакція, автор, час, підстава, результат. Первинний факт, перерахунок і прийняття
// звіту — різні види подій, вони не змішуються в одному рядку.
function журнал_html(події, {порожньо = 'Подій ще немає.'} = {}) {
  if (!події || !події.length) return `<div class="а-порожньо">${_е_к(порожньо)}</div>`;
  return `<table class="а-таблиця щільна а-журнал"><thead><tr><th>Коли</th><th>Вид</th><th>Об'єкт</th><th>Обсяг</th>
    <th>Редакція</th><th>Хто</th><th>Підстава</th><th>Результат</th></tr></thead><tbody>${події.map(п => `<tr tabindex="0">
    <td>${_е_к(п.час || '—')}</td><td>${_е_к(п.вид || '—')}</td><td>${_е_к(п.обʼєкт || '—')}</td><td>${_е_к(п.обсяг || '—')}</td>
    <td>${_е_к(п.редакція || '—')}</td><td>${_е_к(п.автор || '—')}</td><td>${_е_к(п.підстава || '—')}</td><td>${_е_к(п.результат || '—')}</td></tr>`).join('')}
    </tbody></table>`;
}

// ── шар «Режим перевірки» ──────────────────────────────────────────────────
// Службові позначки (перевірено / припущення / ключі екранів і записів) мають клас `лише-перевірка`
// і видні лише з увімкненим шаром. Вибір — особиста зручність перегляду, тому живе в пам'яті браузера.
function режим_перевірки() {
  try { return localStorage.getItem('ff.режим-перевірки') === '1'; } catch (_) { return false; }
}
function застосувати_режим_перевірки(так = режим_перевірки()) {
  document.body.classList.toggle('режим-перевірки', !!так);
  document.querySelectorAll('[data-режим-перевірки]').forEach(к => к.setAttribute('aria-pressed', так ? 'true' : 'false'));
}
function перемкнути_режим_перевірки() {
  const так = !режим_перевірки();
  try { localStorage.setItem('ff.режим-перевірки', так ? '1' : '0'); } catch (_) { /* приватне вікно */ }
  застосувати_режим_перевірки(так);
}
if (typeof document !== 'undefined') document.addEventListener('click', е => { if (е.target.closest('[data-режим-перевірки]')) перемкнути_режим_перевірки(); });

// ── закріплений заголовок таблиці ─────────────────────────────────────────
// У власній прокрутці таблиці заголовок стоїть під її верхом; у прокрутці області — під рядком контексту.
function закріпити_заголовки(корінь) {
  if (typeof document === 'undefined') return;
  (корінь || document).querySelectorAll('table.а-таблиця').forEach(т => {
    let к = т.parentElement;
    while (к && к !== document.body && !/(auto|scroll)/.test(getComputedStyle(к).overflowY)) к = к.parentElement;
    const над = к && к.classList && к.classList.contains('поле-екрана')
      ? ((к.querySelector(':scope > .а-контекст') || {}).offsetHeight || 0) : 0;
    т.querySelectorAll('thead th').forEach(th => { th.style.position = 'sticky'; th.style.top = над + 'px'; th.style.zIndex = '2'; });
  });
}

if (typeof module !== 'undefined') module.exports = {число_або_риска, показник_html, чип_html, журнал_html};
