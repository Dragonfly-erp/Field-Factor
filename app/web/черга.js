// Робоча черга й «Мій тиждень» консультанта (контракт 25.10, етап 1; вигляд З1: new-queue, new-week).
// Обидва — екрани рівня програми: усі господарства, одна причина — одна справа з переліком полів.
// Справи збираються з причин у даних господарств (Е1.4); поки їх немає — так і сказано.
// Працює в робочому просторі (`простір.html`): Е, шапка(), тіло(), намалювати().
'use strict';

const _т_ч = т => String(т === null || т === undefined ? '' : т)
  .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

function екран_справи() {
  шапка('Робоча черга', 'Одна причина → одна справа → перелік полів → результат',
    '<button type="button" class="а-кн" id="до-тижня">Мій тиждень</button>');
  тіло(`<div class="а-прокрутка"><table class="а-таблиця щільна" id="справи-черги"><thead><tr><th>Причина та підстава</th><th>Вид</th>
    <th>Господарство</th><th class="ч">Обсяг</th><th>Стан</th><th>Строк</th></tr></thead>
    <tbody><tr><td colspan="6"><div class="а-порожньо">Справ ще немає.</div></td></tr></tbody></table></div>`);
  document.getElementById('до-тижня').onclick = () => { Е.екран = 'тиждень'; намалювати(); };
}

// Тиждень — п'ять робочих днів; у вихідні показується наступний тиждень.
function дні_тижня(сьогодні = new Date()) {
  const д = new Date(сьогодні.getFullYear(), сьогодні.getMonth(), сьогодні.getDate());
  const день = д.getDay();  // 0 — неділя
  д.setDate(д.getDate() + (день === 0 ? 1 : день === 6 ? 2 : 1 - день));
  return [0, 1, 2, 3, 4].map(і => new Date(д.getFullYear(), д.getMonth(), д.getDate() + і));
}

function екран_тиждень() {
  const дні = дні_тижня();
  const НАЗВИ = ['Пн', 'Вт', 'Ср', 'Чт', 'Пт'];
  const дм = д => String(д.getDate()).padStart(2, '0') + '.' + String(д.getMonth() + 1).padStart(2, '0');
  const перший = дні[0], останній = дні[4];
  const дата = (д, рік) => д.toLocaleDateString('uk-UA', рік ? {day: 'numeric', month: 'long', year: 'numeric'} : {day: 'numeric', month: 'long'})
    .replace(/\s*р\.$/, '');
  const період = перший.getMonth() === останній.getMonth()
    ? `${перший.getDate()}–${дата(останній, true)}` : `${дата(перший)} – ${дата(останній, true)}`;
  шапка('Мій тиждень · ' + період, 'Справи зі строком на ці дні — з робочої черги');
  тіло(`<div class="а-тиждень">${дні.map((д, і) => `<section class="а-картка"><h3>${НАЗВИ[і]} · ${дм(д)}</h3>
      <div class="а-тихо">Справ зі строком на цей день немає.</div></section>`).join('')}</div>
    <h2 class="а-заг">Залежності та завершення</h2>
    <table class="а-таблиця щільна"><thead><tr><th>Справа</th><th>Перш ніж почати</th><th>Завершення</th><th>Повернення</th></tr></thead>
      <tbody><tr><td colspan="4"><div class="а-порожньо">Справ на цей тиждень немає.</div></td></tr></tbody></table>
    <div class="а-ряд-кнопок"><button type="button" class="а-кн головна" id="до-черги">Робоча черга</button></div>`);
  document.getElementById('до-черги').onclick = () => { Е.екран = 'справи'; намалювати(); };
}

if (typeof module !== 'undefined') module.exports = {дні_тижня};
