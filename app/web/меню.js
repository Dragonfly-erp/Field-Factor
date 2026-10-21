// Верхнє меню — одне на всю програму (план 21.10.2026, Е8; погоджений
// візуальний контракт `docs/product/implementation/visual/`, варіант А).
//
// Смуга вгорі: марка → перемикач господарства → розділи господарства
// (Огляд · Поля · Фактор поля · Прийом даних · Звіт · Планування) → Довідники
// консультанта окремо → праворуч «Інструменти» і роль. До 21.10.2026 тут
// був бічний сайдбар (зауваження Власника №4 від 20.10); жоден його пункт
// не зник: інструменти, джерела, метод, налаштування й решта робочого
// простору — у списку «Інструменти».
//
// Обране господарство памʼятає робочий простір (`ff.господарство` у
// localStorage); перемикач тут само його змінює. Немає запису — розділи
// господарства ведуть на вибір господарства.

const ЕТАПИ_МЕНЮ = [
  { номер: 1, підпис: "Прийом", адреса: "/",
    пояснення: "картотека, контури й межі, шари поля, форма історії господарства",
    функції: [{ підпис: "Картотека", адреса: "/" },
              { підпис: "Онбординг", адреса: "/онбординг" },
              { підпис: "Форма історії", адреса: "/прийом-форми" },
              { підпис: "Майстер-таблиця", адреса: "/майстер-таблиця" },
              { підпис: "Таблиця історії", адреса: "/таблиця-історії" },
              { підпис: "Погода", адреса: "/погода" }] },
  { номер: 2, підпис: "Врожайність", адреса: "/нормалізація",
    пояснення: "карта врожайності з монітора комбайна",
    функції: [{ підпис: "Нормалізація", адреса: "/нормалізація" }] },
  { номер: 3, підпис: "Зони", адреса: "/відбір",
    пояснення: "поле ділиться на зони, далі — куди їхати по зразки",
    функції: [{ підпис: "Відбір проб", адреса: "/відбір" }] },
  { номер: 4, підпис: "Аналізи ґрунту", адреса: "/прийом-ґрунту",
    пояснення: "протокол лабораторії і зони для відбору → поля й зони картотеки",
    функції: [{ підпис: "За полями й зонами", адреса: "/прийом-ґрунту" },
              { підпис: "Протокол одного поля (CSV)", адреса: "/аналізи" },
              { підпис: "Продукти", адреса: "/продукти" }] },
  { номер: 5, підпис: "Норми", адреса: "/карта",
    пояснення: "зони з нормою у файл для монітора",
    функції: [{ підпис: "Карта внесення", адреса: "/карта" }] },
  { номер: 6, підпис: "Гроші", адреса: "/гроші",
    пояснення: "довідники цін, витрати господарства, бюджет поля",
    функції: [{ підпис: "Бюджет поля", адреса: "/гроші" }] },
  { номер: 7, підпис: "Видача", адреса: "/звіти",
    пояснення: "документи по виконаних роботах",
    функції: [{ підпис: "Звіти", адреса: "/звіти" }] },
  { номер: 11, підпис: "Точне землеробство", адреса: "/точне",
    пояснення: "лінії навігації і технологічні колії",
    функції: [{ підпис: "Лінії навігації", адреса: "/точне" }] },
];

const ПОЗА_ПАЙПЛАЙНОМ = [
  { адреса: "/довідники", підпис: "Довідники",
    пояснення: "одне місце, де заводиться все: люди, техніка, продукти, "
               + "загрози, операції, досліди" },
  { адреса: "/джерела", підпис: "Джерела",
    пояснення: "література й рішення Власника, на які спирається метод" },
  { адреса: "/метод", підпис: "Метод",
    пояснення: "числа, якими рахуємо, і звірка з майстернею" },
  { адреса: "/налаштування", підпис: "Налаштування",
    пояснення: "усе, що програма памʼятає між запусками" },
];

// Розділи господарства у смузі (контракт): [підпис, куди веде, які адреси/екрани «свої»].
const РОЗДІЛИ_ВЕРХУ = [
  ["Огляд", () => адреса_простору("огляд"), ["огляд"]],
  ["Поля", () => адреса_простору("поля"), ["поля", "поле"]],
  ["Фактор поля", () => "/фактор-поля", ["/фактор-поля"]],
  ["Прийом даних", () => адреса_простору("дані"), ["дані", "/прийом-форми", "/онбординг", "/майстер-таблиця", "/таблиця-історії",
                                                     "/прийом-ґрунту", "/аналізи", "/погода"]],
  ["Звіт", () => "/звіти", ["/звіти", "/звіт", "/аналітика-компас", "/звіти/переглянути"]],
  ["Планування", () => "/планування", ["/планування"]],
];
// Решта робочого простору — у списку «Інструменти», щоб нічого не загубилось.
const ПУНКТИ_ПРОСТОРУ = [
  ["роботи", "Роботи"], ["черга", "Чого бракує"], ["аналітика", "Аналітика"], ["випуск", "Випуск"],
  ["кабінет", "Кабінет клієнта · макет"], ["майстер", "Майстер роботи · макет"],
];

function _тут() {
  return decodeURIComponent(location.pathname).replace(/\/$/, "") || "/";
}

function _екран_простору() {
  if (_тут() !== "/" && _тут() !== "/простір") return null;
  const ч = decodeURIComponent(location.hash.replace(/^#/, "")).split("/");
  return ч.length > 1 ? ч[1] : (ч[0] ? "огляд" : "господарства");
}

function обране_господарство() {
  try {
    const з = JSON.parse(localStorage.getItem("ff.господарство") || "null");
    return з && з.ключ ? з : null;
  } catch (_) { return null; }
}

function адреса_простору(екран) {
  const г = обране_господарство();
  return г ? "/#" + encodeURIComponent(г.ключ) + "/" + екран : "/";
}

const _ек = т => String(т === null || т === undefined ? "" : т)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

// Кольори й розміри — з погодженого контракту (`fieldfactor_combined_contract_v0_1.html`, .appbar).
const _СТИЛЬ_ВЕРХУ = `
body.з-верхом>header.шапка{display:none}
body.з-верхом.простір-верх{flex-direction:column}
body.з-верхом.простір-верх>aside.бік{display:none}
.ff-верх{height:66px;position:sticky;top:0;z-index:60;flex:none;background:rgba(251,252,246,.97);
 border-bottom:1px solid #D7E0C6;display:flex;align-items:center;padding:0 28px;gap:24px;
 backdrop-filter:blur(8px);font-family:Inter,'Segoe UI',Arial,sans-serif;color:#22331A;font-size:13px}
.ff-верх .ff-марка{font-family:Georgia,serif;font-size:25px;font-weight:800;letter-spacing:-1px;white-space:nowrap;
 display:flex;align-items:center;gap:11px;color:#22331A;text-decoration:none}
.ff-верх .ff-знак{display:inline-grid;place-items:center;background:#294C23;color:#fff;width:29px;height:29px;
 border-radius:9px;font:22px Georgia,serif;transform:rotate(-4deg)}
.ff-верх .ff-господарство{margin-left:22px;border:1px solid #D7E0C6;background:#fff;border-radius:10px;
 padding:5px 30px 5px 12px;display:flex;flex-direction:column;align-items:flex-start;gap:1px;min-width:170px;
 position:relative;text-align:left;cursor:pointer;font:inherit}
.ff-верх .ff-господарство small{font-size:9px;font-weight:800;text-transform:uppercase;letter-spacing:1px;color:#7E8B75}
.ff-верх .ff-господарство b{font-size:12.5px;color:#2E5D23}
.ff-верх .ff-господарство i{position:absolute;right:10px;top:13px;font-style:normal;color:#8A9A80}
.ff-верх nav{display:flex;gap:5px;height:100%;align-items:center;margin-left:14px}
.ff-верх nav a{padding:12px 14px;border-radius:9px;color:#5D6B54;font-size:13px;font-weight:650;text-decoration:none;
 white-space:nowrap}
.ff-верх nav a:hover{background:#EEF2E4}
.ff-верх nav a.є{background:#E7EDD9;color:#2E5D23}
.ff-верх .ff-риска{height:20px;width:1px;background:#D7E0C6;margin:0 6px}
.ff-верх .ff-право{margin-left:auto;display:flex;gap:16px;align-items:center;color:#65765D;position:relative}
.ff-верх .ff-інстр{border:0;background:transparent;color:#5D6B54;font-family:inherit;font-size:13px;font-weight:650;padding:10px 12px;white-space:nowrap;
 border-radius:9px;cursor:pointer}
.ff-верх .ff-інстр:hover,.ff-верх .ff-інстр.є{background:#EEF2E4}
.ff-верх .ff-роль{font-size:12px}
.ff-верх .ff-аватар{display:inline-grid;place-items:center;width:33px;height:33px;border-radius:50%;
 background:#DDE6D4;border:1px solid #CFD8C7;color:#386333;font-weight:750}
.ff-список{position:absolute;top:58px;z-index:70;background:#fff;border:1px solid #D7E0C6;border-radius:12px;
 box-shadow:0 12px 28px rgba(38,65,21,.12);padding:8px;min-width:260px;max-height:70vh;overflow:auto}
.ff-список[hidden]{display:none}
.ff-список .ff-гр{padding:9px 10px 4px;font-size:10px;font-weight:800;text-transform:uppercase;letter-spacing:1px;
 color:#7E8B75}
.ff-список a,.ff-список button{display:block;width:100%;text-align:left;padding:7px 10px;border:0;background:none;
 border-radius:8px;color:#22331A;font:13px Inter,'Segoe UI',Arial,sans-serif;text-decoration:none;cursor:pointer}
.ff-список a:hover,.ff-список button:hover{background:#F4F7EC}
.ff-список a.є,.ff-список button.є{background:#E7EDD9;color:#2E5D23;font-weight:650}
.ff-список small{display:block;color:#82907C;font-size:11px}
.ff-список input{width:100%;box-sizing:border-box;border:1px solid #D7E0C6;border-radius:8px;padding:7px 9px;
 margin-bottom:6px;font:13px Inter,'Segoe UI',Arial,sans-serif}
@media (max-width:1100px){.ff-верх nav a{padding:10px 9px}.ff-верх .ff-господарство{margin-left:6px;min-width:140px}}
@media (max-width:760px){.ff-верх{padding:0 12px;height:auto;flex-wrap:wrap;gap:8px}.ff-верх nav{flex-wrap:wrap;margin-left:0}
 .ff-верх .ff-роль,.ff-верх .ff-аватар{display:none}}
`;

function _свій(свої, тут, екран) {
  return свої.some(с => с.startsWith("/") ? (с === тут || (с === "/звіт" && тут === "/аналітика/звіт"))
                                          : с === екран);
}

let _слухачі = false;

function намалювати_меню() {
  const тут = _тут();
  const екран = _екран_простору();
  if (!document.getElementById("стиль-верху")) {
    const с = document.createElement("style");
    с.id = "стиль-верху";
    с.textContent = _СТИЛЬ_ВЕРХУ;
    document.head.appendChild(с);
  }
  const г = обране_господарство();
  let розділи = "";
  const довідники = тут === "/довідники" || тут === "/довідники-господарства";
  let розділ_тут = довідники;
  РОЗДІЛИ_ВЕРХУ.forEach(([підпис, куди, свої]) => {
    const є = _свій(свої, тут, екран);
    розділ_тут = розділ_тут || є;
    розділи += `<a href="${_ек(куди())}"${є ? ' class="є" aria-current="page"' : ""}>${підпис}</a>`;
  });
  // «Інструменти» підсвічуються, лише коли сторінка не належить жодному розділу смуги.
  const інструментів_тут = !розділ_тут && ЕТАПИ_МЕНЮ.some(е => е.адреса !== "/" && _належить(е, тут))
    || !розділ_тут && ПОЗА_ПАЙПЛАЙНОМ.some(п => п.адреса === тут && п.адреса !== "/довідники")
    || !розділ_тут && ПУНКТИ_ПРОСТОРУ.some(([к]) => к === екран);

  let верх = document.querySelector("header.ff-верх");
  if (!верх) {
    верх = document.createElement("header");
    верх.className = "ff-верх";
    document.body.prepend(верх);
  }
  верх.innerHTML =
    `<a class="ff-марка" href="/"><span class="ff-знак">❧</span>FieldFactor</a>`
    + `<button class="ff-господарство" type="button" id="ff-господарство" aria-haspopup="true">`
    + `<small>Господарство</small><b>${_ек(г ? (г.назва || г.ключ) : "обрати")}</b><i>▾</i></button>`
    + `<nav aria-label="Розділи господарства">${розділи}<span class="ff-риска"></span>`
    + `<a href="/довідники"${довідники ? ' class="є" aria-current="page"' : ""}>Довідники</a></nav>`
    + `<div class="ff-право"><button class="ff-інстр${інструментів_тут ? " є" : ""}" type="button" id="ff-інстр"`
    + ` aria-haspopup="true">Інструменти ▾</button><span class="ff-риска"></span>`
    + `<span class="ff-роль">Консультант</span><span class="ff-аватар">К</span>`
    + `<div class="ff-список" id="ff-список-інстр" hidden style="right:0">${_список_інструментів(тут, екран)}</div></div>`
    + `<div class="ff-список" id="ff-список-господарств" hidden style="left:200px"></div>`;
  document.body.classList.add("з-верхом");
  if (тут === "/" || тут === "/простір") document.body.classList.add("простір-верх");
  const старе = document.getElementById("меню");
  if (старе) старе.innerHTML = "";
  const відкрити = (кнопка, список, наповнити) => {
    document.getElementById(кнопка).onclick = подія => {
      подія.stopPropagation();
      const с = document.getElementById(список);
      const було = !с.hidden;
      document.querySelectorAll(".ff-список").forEach(х => { х.hidden = true; });
      if (!було) { с.hidden = false; if (наповнити) наповнити(с); }
    };
  };
  відкрити("ff-інстр", "ff-список-інстр");
  відкрити("ff-господарство", "ff-список-господарств", _список_господарств);
  if (!_слухачі) {
    // Меню перемальовується при зміні екрана простору; слухачі — один раз.
    _слухачі = true;
    const закрити = () => document.querySelectorAll(".ff-список").forEach(х => { х.hidden = true; });
    document.addEventListener("click", подія => { if (!подія.target.closest(".ff-список")) закрити(); });
    document.addEventListener("keydown", подія => { if (подія.key === "Escape") закрити(); });
    window.addEventListener("hashchange", () => намалювати_меню());
  }
  намалювати_функції_меню();
}

function _список_інструментів(тут, екран) {
  const пункт = (адреса, підпис, є, пояснення) =>
    `<a href="${_ек(адреса)}"${є ? ' class="є"' : ""}>${_ек(підпис)}${пояснення ? `<small>${_ек(пояснення)}</small>` : ""}</a>`;
  let h = '<div class="ff-гр">Робочий простір</div>';
  h += пункт("/", "Господарства", екран === "господарства");
  ПУНКТИ_ПРОСТОРУ.forEach(([к, п]) => { h += пункт(адреса_простору(к), п, екран === к); });
  h += '<div class="ff-гр">Інструменти</div>';
  ЕТАПИ_МЕНЮ.filter(е => е.адреса !== "/").forEach(е => { h += пункт(е.адреса, е.підпис, _належить(е, тут), е.пояснення); });
  h += '<div class="ff-гр">Консультант</div>';
  ПОЗА_ПАЙПЛАЙНОМ.filter(п => п.адреса !== "/довідники")
    .forEach(п => { h += пункт(п.адреса, п.підпис, п.адреса === тут, п.пояснення); });
  return h;
}

// Перемикач господарства: список із картотеки з пошуком; вибір веде в
// робочий простір обраного господарства.
let _господарства = null;
function _список_господарств(місце) {
  const малювати = фільтр => {
    const обране = обране_господарство() || {};
    const рядки = (_господарства || [])
      .filter(г => !фільтр || String(г.назва || г.ключ).toLowerCase().includes(фільтр.toLowerCase()))
      .map(г => `<button type="button" data-ключ="${_ек(г.ключ)}" data-назва="${_ек(г.назва || г.ключ)}"`
        + `${г.ключ === обране.ключ ? ' class="є"' : ""}>${_ек(г.назва || г.ключ)}`
        + `<small>${(г.поля || []).length} полів</small></button>`).join("");
    місце.querySelector(".ff-рядки").innerHTML = рядки || '<small style="padding:7px 10px">нічого не знайдено</small>';
    місце.querySelectorAll("button[data-ключ]").forEach(к => {
      к.onclick = () => {
        try {
          localStorage.setItem("ff.господарство", JSON.stringify({ключ: к.dataset.ключ, назва: к.dataset.назва}));
        } catch (_) { /* приватне вікно — перехід усе одно відбудеться */ }
        location.href = "/#" + encodeURIComponent(к.dataset.ключ) + "/огляд";
      };
    });
  };
  місце.innerHTML = '<input type="search" placeholder="Знайти господарство…" aria-label="Пошук господарства">'
    + '<div class="ff-рядки"><small style="padding:7px 10px">читаю картотеку…</small></div>';
  const поле = місце.querySelector("input");
  поле.oninput = () => малювати(поле.value);
  поле.focus();
  if (_господарства) { малювати(""); return; }
  fetch("/api/картотека").then(в => в.json()).then(д => {
    _господарства = (д.господарства || []).slice()
      .sort((а, б) => String(а.назва || а.ключ).localeCompare(String(б.назва || б.ключ), "uk"));
    малювати(поле.value);
  }).catch(() => {
    місце.querySelector(".ff-рядки").innerHTML = '<small style="padding:7px 10px">картотека не прочиталась</small>';
  });
}

// Пункт «свій», якщо поточна сторінка — це він сам або будь-яка з його функцій.
function _належить(етап, тут) {
  if (етап.адреса === тут) return true;
  return (етап.функції || []).some(ф => ф.адреса === тут && ф.адреса !== "/");
}

// Ряд функцій під шапкою — лише якщо в етапу їх більше однієї. Одна функція
// повторювала б пункт сайдбара.
function намалювати_функції_меню() {
  const місце = document.querySelector("#функції");
  if (!місце) return;
  const тут = _тут();
  const етап = ЕТАПИ_МЕНЮ.find(е => _належить(е, тут));
  місце.innerHTML = "";
  if (!етап || (етап.функції || []).length < 2) return;
  let вже = false;
  етап.функції.forEach(ф => {
    const а = document.createElement("a");
    const своя = !вже && ф.адреса === тут;
    if (своя) вже = true;
    а.className = "функція" + (своя ? " тут" : "");
    а.href = ф.адреса;
    а.textContent = ф.підпис;
    місце.appendChild(а);
  });
}

// Вибір поля прямо на сторінці інструмента (нормалізація, відбір, карта,
// аналізи). До 20.10.2026 ці сторінки без обраного поля були глухим кутом:
// «оберіть поле в картотеці». Тепер — господарство й поле тут же; вибір
// іде тим самим `/api/обрати`, що й з картотеки, і сторінка перечитується.
function вибір_поля() {
  const блок = document.createElement("div");
  блок.className = "вибір-поля";
  блок.innerHTML = '<label>Господарство <select data-вибір="господарство"></select></label>'
    + '<label>Поле <select data-вибір="поле"><option value="">—</option></select></label>'
    + '<button type="button" class="головна" data-вибір="так" disabled>Працювати з цим полем</button>';
  const сг = блок.querySelector('[data-вибір="господарство"]');
  const сп = блок.querySelector('[data-вибір="поле"]');
  const кн = блок.querySelector('[data-вибір="так"]');
  const ек = т => String(т === null || т === undefined ? "" : т).replace(/&/g, "&amp;").replace(/</g, "&lt;");
  let господарства = [];
  const поля = () => {
    const г = господарства.find(х => х.ключ === сг.value) || {};
    сп.innerHTML = '<option value="">—</option>' + (г.поля || []).slice()
      .sort((а, б) => String(а.назва).localeCompare(String(б.назва), "uk"))
      .map(п => `<option value="${ек(п.ключ)}">${ек(п.назва || п.ключ)}</option>`).join("");
    кн.disabled = true;
  };
  fetch("/api/картотека").then(в => в.json()).then(д => {
    господарства = д.господарства || [];
    сг.innerHTML = господарства.map(г => `<option value="${ек(г.ключ)}">${ек(г.назва || г.ключ)}</option>`).join("");
    const обране = обране_господарство();
    if (обране) сг.value = обране.ключ;
    поля();
  }).catch(() => { сг.innerHTML = '<option value="">картотека не прочиталась</option>'; });
  сг.onchange = поля;
  сп.onchange = () => { кн.disabled = !сп.value; };
  кн.onclick = async () => {
    кн.disabled = true;
    await fetch("/api/обрати", {method: "POST", headers: {"Content-Type": "application/json"},
      body: JSON.stringify({господарство: сг.value, поле: сп.value})});
    location.reload();
  };
  return блок;
}

document.addEventListener("DOMContentLoaded", () => намалювати_меню());
