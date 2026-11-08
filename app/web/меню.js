// Рамка програми — дві ліві панелі (план «стиль A», К1, 22.10.2026; погоджений
// пакет `FieldFactor-approved-style-A`, макети 05-1 і 05-state-*).
//
// Ліворуч — загальна темна панель консультанта: логотип, Господарства ·
// Довідники · Інструменти, унизу Налаштування й роль. Поруч — світла панель
// господарства: перемикач, Огляд · Поля · Дані · Аналітика · Звіти ·
// Планування, унизу стан даних і «Паспорт і довідники». Кожна панель
// згортається окремо до смуги значків; панель господарства за замовчуванням
// згорнута (рішення Власника 22.10). На рівні програми (список господарств,
// загальні довідники, налаштування, метод, джерела) панелі господарства немає.
//
// До 22.10.2026 тут було меню вгорі (Е8, 21.10). Жоден його пункт не зник:
// розділи господарства — у панелі господарства, решта — у «Інструментах».
//
// ОДНЕ ДЖЕРЕЛО ГОСПОДАРСТВА. Господарство береться з адреси (`?господарство=`
// або `/#ключ/…`), і лише за порожньої адреси — з пам'яті браузера
// (`ff.господарство`). Посилання рамки завжди несуть господарство в адресі.
// Сторінки інструментів, що працюють з полем, обраним на сервері, звіряють
// його з цим господарством (`узгодити_вибір`) і чужого поля мовчки не беруть.

const ІНСТРУМЕНТИ_ПОЛЯ = [
  { підпис: "Нормалізація врожайності", адреса: "/нормалізація",
    пояснення: "карта врожайності з монітора комбайна" },
  { підпис: "Відбір проб", адреса: "/відбір", пояснення: "зони поля і куди їхати по зразки" },
  { підпис: "Карта внесення", адреса: "/карта", пояснення: "зони з нормою у файл для монітора" },
  { підпис: "Точне землеробство", адреса: "/точне", пояснення: "лінії навігації і технологічні колії" },
];
const ІНСТРУМЕНТИ_ПРОСТОРУ = [
  ["роботи", "Роботи"], ["випуск", "Випуск"],
  ["кабінет", "Кабінет клієнта · макет"], ["майстер", "Майстер роботи · макет"],
];
// «Метод» (числа методу) — кухня: з 08.11 лише в адмінській частині (DEC-198 крок 3, DEC-199).
const ІНСТРУМЕНТИ_КОНСУЛЬТАНТА = [
  { підпис: "Джерела", адреса: "/джерела", пояснення: "література й рішення Власника, на які спирається метод" },
];
// Розділи господарства: [підпис, значок, екран простору або адреса, які адреси/екрани «свої»].
const РОЗДІЛИ_ГОСПОДАРСТВА = [
  ["Огляд", "графік", "огляд", ["огляд", "наповнення", "паспорт"]],
  ["Поля", "карта", "поля", ["поля", "поле"]],
  ["Дані", "дані", "дані", ["дані", "історія", "ґрунт", "черга", "/онбординг", "/таблиця-історії",
                           "/аналізи", "/погода", "/погода-csv"]],
  ["Аналітика", "графік", "аналітика", ["аналітика", "дослідити", "/фактор-поля", "/гроші", "/карта-ґрунту"]],
  ["Звіти", "документ", "звіти", ["звіти", "/звіт", "/аналітика-компас", "/звіти/переглянути", "/звіти/книга", "випуск"]],
  ["Планування", "календар", "планування", ["планування"]],
  // «Кабінет» господарства (DEC-088) — правила методу, тобто кухня: з 08.11 в адмінській частині (DEC-199).
];
// Сторінки рівня програми: панелі господарства на них немає.
const ГЛОБАЛЬНІ = ["/довідники", "/продукти", "/налаштування", "/джерела", "/інструменти"];

// Адмінська частина (DEC-199): окремий вхід /адмін з власним меню; у сайдбарі користувача його немає. Погоджені
// екрани з кухнею — як є, лише перегляд. Відкривається, лише коли програму запущено з ознакою `--адмін` (FF_ADMIN=1).
const _КАРТКИ_ЗНАНЬ = ["агро_механізми", "твердження", "ознаки_культур", "шкали"];
const АДМІН_ПУНКТИ = [
  ["Атоми", "графік", "довідники", ["види_атомів"]],
  ["Картки знань", "книга", "довідники", _КАРТКИ_ЗНАНЬ],
  ["Паспорти розвʼязувачів", "документ", "довідники", ["розвʼязувачі"]],
  ["На валідацію", "ключ", "довідники", ["валідація"]],
  ["Довідники кухні", "дані", "довідники", ["параметри_методик"]],
  ["Калібрування", "графік", "простір", ["калібрування"]],
  ["Кабінет", "ключ", "простір", ["правила"]],
  ["Метод", "книга", "метод", []],
];

const ЗНАЧКИ = {
  дім: "M2 10L11 2L20 10V21H3V10M8 21V13H14V21",
  книга: "M2 3C6 1 9 2 12 5C15 2 19 1 23 3V21C19 19 15 20 12 23C8 20 5 19 2 21ZM12 5V23",
  ключ: "M4 3L9 8L7 11L2 7C0 12 4 16 9 14L18 23L23 18L14 9C16 4 12 0 8 2L11 6L8 9L3 4",
  шестерня: "M9 2H15L16 6L20 8L23 8V15L19 17L17 21H9L7 17L2 15V9L6 7ZM9 12A3 3 0 1 0 15 12A3 3 0 1 0 9 12",
  графік: "M3 2V22H22M7 16L12 11L16 13L22 4",
  карта: "M2 5L8 2L15 5L21 2V20L15 23L8 20L2 23ZM8 2V20M15 5V23",
  дані: "M2 6C2 1 21 1 21 6C21 11 2 11 2 6ZM2 6V18C2 23 21 23 21 18V6M2 12C2 17 21 17 21 12",
  документ: "M4 2H15L21 8V23H4ZM15 2V8H21M8 12H17M8 17H17",
  календар: "M3 5H22V23H3ZM7 1V8M18 1V8M3 11H22",
  ліворуч: "M15 3L6 12L15 21",
  праворуч: "M9 3L18 12L9 21",
};
const _значок = (назва, клас) =>
  `<svg class="${клас || "ff-зн"}" viewBox="0 0 24 24" aria-hidden="true"><path d="${ЗНАЧКИ[назва]}"/></svg>`;

function _тут() {
  return decodeURIComponent(location.pathname).replace(/\/$/, "") || "/";
}
function _адмінська() { return _тут().startsWith("/адмін"); }
// Сегменти шляху в хеші простору; параметри контексту після «?» сюди не входять (Е1.1).
// Кожен сегмент розкодовується окремо: зіпсована послідовність «%» не обвалює меню.
function _сегменти_хеша() {
  const шлях = location.hash.replace(/^#/, "").split("?")[0];
  return шлях.split("/").map(с => { try { return decodeURIComponent(с); } catch (_) { return с; } });
}
function _екран_простору() {
  if (_тут() !== "/" && _тут() !== "/простір") return null;
  const ч = _сегменти_хеша();
  return ч.length > 1 ? ч[1] : (ч[0] ? "огляд" : "господарства");
}
function _пам_ять() {
  try {
    const з = JSON.parse(localStorage.getItem("ff.господарство") || "null");
    return з && з.ключ ? з : null;
  } catch (_) { return null; }
}
function _запамʼятати(г) {
  try { localStorage.setItem("ff.господарство", JSON.stringify(г)); } catch (_) { /* приватне вікно */ }
}
// Господарство з адреси має першість; пам'ять — лише для порожньої адреси.
function обране_господарство() {
  let ключ = new URLSearchParams(location.search).get("господарство");
  if (!ключ && (_тут() === "/" || _тут() === "/простір" || _тут() === "/адмін/простір") && location.hash.length > 1) {
    ключ = _сегменти_хеша()[0] || null;
  }
  const памʼять = _пам_ять();
  if (!ключ) return памʼять;
  const г = {ключ, назва: памʼять && памʼять.ключ === ключ && памʼять.назва ? памʼять.назва : ключ};
  if (!памʼять || памʼять.ключ !== ключ) _запамʼятати(г);
  return г;
}
// Перехід між розділами несе контекст роботи — сезони й поле (Е1.1); вкладка, фільтр і прокрутка
// належать екрану й лишаються на ньому.
function адреса_простору(екран) {
  const г = обране_господарство();
  if (!г) return "/";
  const контекст = (_тут() === "/" || _тут() === "/простір") ? new URLSearchParams(location.hash.split("?")[1] || "") : null;
  const п = контекст ? ["history", "plan", "field"].filter(к => контекст.get(к))
    .map(к => к + "=" + encodeURIComponent(контекст.get(к))).join("&") : "";
  return "/#" + encodeURIComponent(г.ключ) + "/" + екран + (п ? "?" + п : "");
}
function _з_господарством(адреса) {
  const г = обране_господарство();
  if (!г) return адреса;
  return адреса + (адреса.includes("?") ? "&" : "?") + "господарство=" + encodeURIComponent(г.ключ);
}
// Поле, обране на сервері (`/api/стан`), звіряється з господарством рамки.
// Чуже поле не береться мовчки: сторінка показує вибір поля цього господарства.
function узгодити_вибір(вибір) {
  const г = обране_господарство();
  const в = вибір || {};
  if (!г || !в.господарство || в.господарство === г.ключ) return Object.assign({розбіжність: false}, в);
  return {господарство: г.ключ, поле: null, розбіжність: true, було: в.господарство};
}
const _ек = т => String(т === null || т === undefined ? "" : т)
  .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");

const _ШИР = {загальна: 196, господарства: 240, згорнута: 64};
// Обидві панелі за замовчуванням розгорнуті, з підписами (слово Власника 29.10.2026: вузька смуга самих значків
// незрозуміла). Ключ пам'яті нової редакції — давнє «згорнуто» не тримає панель вузькою.
const _КЛЮЧ_ПАНЕЛІ = котра => "ff.панель.2." + котра;
function _згорнута(котра) {
  try {
    const з = localStorage.getItem(_КЛЮЧ_ПАНЕЛІ(котра));
    if (з !== null) return з === "1";
  } catch (_) { /* приватне вікно */ }
  return false;
}
function _згорнути(котра, так) {
  try { localStorage.setItem(_КЛЮЧ_ПАНЕЛІ(котра), так ? "1" : "0"); } catch (_) { /* приватне вікно */ }
}

// Кольори й розміри — з погоджених макетів стилю A (05-1, 05-state-*).
const _СТИЛЬ_ПАНЕЛЕЙ = `
:root{--ff-ліва:0px}
body.з-панелями{padding-left:var(--ff-ліва);box-sizing:border-box}
body.з-панелями>header.шапка,body.з-панелями>aside.бік,body.з-панелями #меню{display:none!important}
.ff-панелі{position:fixed;left:0;top:0;bottom:0;z-index:60;display:flex;font-family:'Segoe UI',Arial,sans-serif}
.ff-панель{position:relative;display:flex;flex-direction:column;height:100%;box-sizing:border-box;overflow:hidden}
.ff-загальна{width:196px;background:#18302b;color:#d0ded8}
.ff-госп{width:240px;background:#eef3f2;border-right:1px solid #dce4e7;color:#172d35}
.ff-панель.згорнута{width:64px}
.ff-зн{width:22px;height:22px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.ff-згорт{position:absolute;top:7px;right:2px;width:21px;height:30px;border:0;border-radius:3px;padding:0;
 display:grid;place-items:center;cursor:pointer;z-index:2}
.ff-загальна .ff-згорт{background:#223f38;color:#fff}
.ff-госп .ff-згорт{background:#e3ece9;color:#172d35}
.ff-згорт .ff-зн{width:16px;height:16px;stroke-width:2.2}
.ff-панель.згорнута .ff-згорт{right:auto;left:43px}
.ff-марка{display:flex;flex-direction:column;align-items:center;text-decoration:none;padding:26px 0 0;height:184px;box-sizing:border-box;flex:none}
.ff-марка img{width:68px;height:68px}
.ff-марка b{font-size:26px;font-weight:650;color:#fff;margin-top:2px;letter-spacing:-.2px}
.ff-марка small{font-size:12px;color:#b8c8c1;letter-spacing:.02em;margin-top:6px}
.ff-загальна.згорнута .ff-марка{padding:22px 0 0;height:84px}
.ff-загальна.згорнута .ff-марка img{width:34px;height:34px}
.ff-загальна.згорнута .ff-марка b,.ff-загальна.згорнута .ff-марка small{display:none}
.ff-пункт{display:flex;align-items:center;gap:12px;text-decoration:none;cursor:pointer;border:0;background:none;
 font:inherit;text-align:left;width:100%;box-sizing:border-box}
.ff-загальна .ff-пункт{height:53px;margin-bottom:9px;padding:0 0 0 16px;font-size:15px;color:#d0ded8;
 border-left:4px solid transparent}
.ff-загальна .ff-пункт .ff-зн{color:#bfd1cb}
.ff-загальна .ff-пункт:hover{background:#1f3a33}
.ff-загальна .ff-пункт.є{background:#223f38;border-left-color:#75c6b5;color:#fff;font-weight:650}
.ff-загальна .ff-пункт.є .ff-зн{color:#fff}
.ff-загальна.згорнута .ff-пункт{padding-left:17px}
.ff-панель.згорнута .ff-пункт span{display:none}
.ff-низ{margin-top:auto;flex:none}
.ff-загальна .ff-низ{padding-bottom:29px}.ff-загальна .ff-низ .ff-пункт{margin-bottom:0}
.ff-загальна .ff-риска{height:1px;background:#456056;margin:12px 18px 14px}
.ff-роль{display:flex;align-items:center;gap:9px;padding:0 15px}
.ff-аватар{display:inline-grid;place-items:center;width:32px;height:32px;border-radius:50%;background:#688078;color:#fff;
 font-weight:650;font-size:16px;flex:none}
.ff-роль b{display:block;font-size:15px;font-weight:400;color:#fff}
.ff-роль small{display:block;font-size:12px;color:#a7bdb4}
.ff-панель.згорнута .ff-роль>span:last-child{display:none}
.ff-шапка-госп{padding:22px 20px 0;height:117px;box-sizing:border-box;flex:none}
.ff-перемкнути{border:0;background:none;padding:0;text-align:left;cursor:pointer;font:inherit;color:inherit;width:100%}
.ff-перемкнути b{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;font-size:22px;font-weight:650;
 line-height:1.2;color:#172d35;overflow:hidden;padding-right:14px}
.ff-перемкнути small{display:block;font-size:14px;color:#687c83;margin-top:6px}
.ff-перемкнути:hover b{text-decoration:underline;text-decoration-color:#9fb4ad}
.ff-госп.згорнута .ff-шапка-госп{padding:0;height:87px}
.ff-госп.згорнута .ff-перемкнути{display:none}
a.ff-перемкнути{display:block;text-decoration:none}
.ff-госп .ff-пункт{height:51px;margin:0 8px 11px;width:auto;padding:0 12px;border-radius:5px;font-size:17px;color:#172d35}
.ff-госп .ff-пункт .ff-зн{color:#687c83}
.ff-госп .ff-пункт:hover{background:#e3ece9}
.ff-госп .ff-пункт.є{background:#cfe9e5;color:#087f7b;font-weight:650}
.ff-госп .ff-пункт.є .ff-зн{color:#087f7b}
.ff-госп.згорнута .ff-пункт{padding:0;height:48px;justify-content:center;margin:0 8px 14px}
.ff-госп .ff-низ{padding:0 20px 18px}
.ff-госп .ff-низ .ff-риска{height:1px;background:#dce4e7;margin:0 0 22px}
.ff-госп .ff-стан small{display:block;font-size:14px;color:#687c83}
.ff-смуга{height:5px;border-radius:2px;background:#d8e1de;margin:12px 0 10px;overflow:hidden}
.ff-смуга i{display:block;height:100%;background:#087f7b;border-radius:2px}
.ff-госп .ff-стан span{display:block;font-size:13px;color:#687c83}
.ff-госп .ff-до{display:inline-block;margin-top:18px;font-size:14px;font-weight:600;color:#087f7b;text-decoration:none}
.ff-госп .ff-до:hover{text-decoration:underline}
.ff-госп.згорнута .ff-низ{display:none}
/* Планування (DEC-138…140): кроки — у цій самій панелі, розділи господарства стискаються, панель гортається. */
.ff-госп.ff-план{overflow-y:auto}
.ff-госп.ff-план .ff-шапка-госп{height:96px}
.ff-госп.ff-план .ff-пункт{height:36px;margin:0 8px 3px;font-size:14px}
.ff-госп.ff-план .ff-низ{display:none}
.ff-кроки{margin:4px 8px 16px 8px;padding:6px 0 0;border-top:1px solid #dce4e7}
.ff-кроки-назва{font-size:10px;font-weight:700;letter-spacing:1.5px;text-transform:uppercase;color:#879aa3;margin:14px 10px 6px}
.ff-крок{display:flex;align-items:center;gap:10px;padding:9px 10px;margin:1px 0;font-size:13px;color:#172d35;
 text-decoration:none;border-radius:8px}
.ff-крок:hover{background:#e3ece9}
.ff-крок.є{background:#fff;box-shadow:0 3px 12px #244a5610;color:#007e87;font-weight:650}
.ff-крок i{width:19px;height:19px;border-radius:5px;display:grid;place-items:center;background:#dce8ec;color:#758c96;
 font-size:10px;font-style:normal;flex:none}
.ff-крок.є i{background:#bceae2;color:#087c7b}
.ff-госп.згорнута .ff-кроки{display:none}
.ff-список{position:fixed;z-index:70;background:#fff;border:1px solid #dce4e7;border-radius:6px;
 box-shadow:0 12px 28px rgba(23,45,53,.14);padding:8px;min-width:280px;max-height:80vh;overflow:auto;
 font:14px 'Segoe UI',Arial,sans-serif;color:#172d35}
.ff-список[hidden]{display:none}
.ff-список .ff-гр{padding:9px 10px 4px;font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.08em;color:#687c83}
.ff-список a,.ff-список button{display:block;width:100%;text-align:left;padding:7px 10px;border:0;background:none;
 border-radius:4px;color:#172d35;font:14px 'Segoe UI',Arial,sans-serif;text-decoration:none;cursor:pointer;box-sizing:border-box}
.ff-список a:hover,.ff-список button:hover{background:#eef3f2}
.ff-список a.є,.ff-список button.є{background:#dff3f1;color:#087f7b;font-weight:650}
.ff-список small{display:block;color:#687c83;font-size:12px}
.ff-список input{width:100%;box-sizing:border-box;border:1px solid #dce4e7;border-radius:5px;padding:8px 10px;
 margin-bottom:6px;font:14px 'Segoe UI',Arial,sans-serif}
.ff-панелі :focus-visible,.ff-список :focus-visible{outline:2px solid #75c6b5;outline-offset:-2px}
.ff-повернення{position:sticky;top:0;z-index:55;display:flex;align-items:center;gap:14px;background:#eef3f2;
 border-bottom:1px solid #dce4e7;padding:7px 24px;min-height:38px;box-sizing:border-box;font:12.5px 'Segoe UI',Arial,sans-serif;color:#172d35}
.ff-повернення button{border:1px solid #dce4e7;background:#fff;color:#172d35;border-radius:5px;padding:5px 12px;
 font:600 12.5px 'Segoe UI',Arial,sans-serif;cursor:pointer}
.ff-повернення button:hover{border-color:#087f7b}
.ff-розбіжність{margin:0 0 12px;padding:10px 12px;border:1px solid #f0d9a8;background:#fff1d9;color:#7a4f0e;
 border-radius:5px;font-size:13.5px}
`;

function _свій(свої, тут, екран) {
  return свої.some(с => с.startsWith("/") ? (с === тут || (с === "/звіт" && тут === "/аналітика/звіт"))
                                          : с === екран);
}
// Кроки Планування в панелі господарства (стиль «Планування з нуля», DEC-138…140). Перелік і поточний крок дає
// екран Планування (window.ПЛ_КРОК); до його запуску — типовий перелік і крок з адреси.
const КРОКИ_ПЛАНУВАННЯ = [["—", "План сезону"], ["rotation", "Ротація", "1"], ["seed", "Сорт, норма й сівба", "2"],
  ["nutrition", "Живлення", "3"], ["protection", "Захист", "4"], ["tillage", "Обробіток", "5"], ["basket", "Комплекти", "6"],
  ["budget", "Бюджет комплекту", "7"], ["approval", "Затвердження", "8"], ["—", "Поруч"], ["home", "Огляд плану"],
  ["groups", "Групи полів"], ["tech", "Техкарта"]];
function _кроки_планування() {
  const к = window.ПЛ_КРОК;
  const з_адреси = location.hash.replace(/^#/, "").split("?")[0].split("/")[2];
  const поточний = (к && document.querySelector(".пз") && к.маршрут) || (з_адреси ? decodeURIComponent(з_адреси) : "home");
  const база = адреса_простору("планування").split("?")[0];
  return `<div class="ff-кроки" aria-label="Кроки планування">` + ((к && к.кроки) || КРОКИ_ПЛАНУВАННЯ).map(([м, назва, мітка]) =>
    м === "—" ? `<div class="ff-кроки-назва">${_ек(назва)}</div>`
      : `<a class="ff-крок${м === поточний ? " є" : ""}" href="${_ек(база + (м === "home" ? "" : "/" + м))}" data-пл-крок="${_ек(м)}"`
        + `${м === поточний ? ' aria-current="step"' : ""}>${/^\d$/.test(мітка || "") ? `<i>${мітка}</i>` : ""}<span>${_ек(назва)}</span></a>`).join("")
    + `</div>`;
}
function _куди(розділ) {
  return розділ.startsWith("/") ? _з_господарством(розділ) : адреса_простору(розділ);
}
function _інструментів_тут(тут, екран) {
  return тут === "/інструменти" || ІНСТРУМЕНТИ_ПОЛЯ.some(і => і.адреса === тут) || ІНСТРУМЕНТИ_КОНСУЛЬТАНТА.some(і => і.адреса === тут)
    || ІНСТРУМЕНТИ_ПРОСТОРУ.some(([к]) => к === екран);
}

let _слухачі = false;
let _господарства = null;

function _картотека() {
  if (_господарства) return Promise.resolve(_господарства);
  return fetch("/api/картотека").then(в => в.json()).then(д => {
    _господарства = (д.господарства || []).slice()
      .sort((а, б) => String(а.назва || а.ключ).localeCompare(String(б.назва || б.ключ), "uk"));
    return _господарства;
  });
}

function намалювати_меню() {
  if (_адмінська()) return намалювати_адмін_меню();
  const тут = _тут();
  const екран = _екран_простору();
  if (!document.getElementById("стиль-панелей")) {
    const с = document.createElement("style");
    с.id = "стиль-панелей";
    с.textContent = _СТИЛЬ_ПАНЕЛЕЙ;
    document.head.appendChild(с);
  }
  const г = обране_господарство();
  const глобальна = ГЛОБАЛЬНІ.includes(тут) || ["господарства", "нове", "справи", "тиждень"].includes(екран);
  // Обране господарство (з адреси, з переліку господарств чи з пам'яті) — панель його розділів видно скрізь:
  // обрали господарство в переліку й натиснули «Звіти» — це звіти саме його, без повторного вибору.
  const з_госп = !!г;
  const згорнута_заг = _згорнута("загальна");
  const згорнута_госп = _згорнута("господарства");

  let панелі = document.querySelector(".ff-панелі");
  if (!панелі) {
    панелі = document.createElement("div");
    панелі.className = "ff-панелі";
    document.body.prepend(панелі);
  }
  const довідники = тут === "/довідники" || тут === "/продукти";
  // Сторінки господарства належать розділу «Господарства» (макет 05-1): він підсвічений,
  // якщо сторінка не належить Довідникам, Інструментам чи Налаштуванням.
  const господарства = екран === "господарства" || екран === "нове" || (тут === "/" && !location.hash)
    || (з_госп && !глобальна && !довідники && !_інструментів_тут(тут, екран) && екран !== "справи" && екран !== "тиждень");
  const пункт_заг = (куди, значок, підпис, є) =>
    `<a class="ff-пункт${є ? " є" : ""}" href="${_ек(куди)}"${є ? ' aria-current="page"' : ""} title="${_ек(підпис)}">`
    + `${_значок(значок)}<span>${_ек(підпис)}</span></a>`;
  let h = `<nav class="ff-панель ff-загальна${згорнута_заг ? " згорнута" : ""}" aria-label="Програма">`
    + `<button class="ff-згорт" type="button" data-згорт="загальна" aria-expanded="${!згорнута_заг}"`
    + ` title="${згорнута_заг ? "Розгорнути" : "Згорнути"} панель" aria-label="${згорнута_заг ? "Розгорнути" : "Згорнути"} загальну панель">`
    + `${_значок(згорнута_заг ? "праворуч" : "ліворуч")}</button>`
    + `<a class="ff-марка" href="/" title="FieldFactor"><img src="/web/знак.png" alt="FieldFactor"><b>FieldFactor</b>`
    + `<small>КОНСУЛЬТАНТ</small></a>`
    + пункт_заг("/", "дім", "Господарства", господарства)
    + пункт_заг("/довідники", "книга", "Довідники", довідники)
    + пункт_заг("/інструменти", "ключ", "Інструменти", _інструментів_тут(тут, екран))
    + пункт_заг("/#/" + encodeURIComponent("справи"), "дані", "Робоча черга", екран === "справи")
    + пункт_заг("/#/" + encodeURIComponent("тиждень"), "календар", "Мій тиждень", екран === "тиждень")
    + `<div class="ff-низ">${пункт_заг("/налаштування", "шестерня", "Налаштування", тут === "/налаштування")}`
    + `<div class="ff-риска"></div><div class="ff-роль" title="Консультант · робочий простір">`
    + `<span class="ff-аватар">К</span><span><b>Консультант</b><small>Робочий простір</small></span></div></div></nav>`;
  if (з_госп) {
    const пункти = РОЗДІЛИ_ГОСПОДАРСТВА.map(([підпис, значок, розділ, свої]) => {
      const є = _свій(свої, тут, екран);
      return `<a class="ff-пункт${є ? " є" : ""}" href="${_ек(_куди(розділ))}"${є ? ' aria-current="page"' : ""}`
        + ` title="${_ек(підпис)}">${_значок(значок)}<span>${_ек(підпис)}</span></a>`
        + (є && розділ === "планування" && !згорнута_госп ? _кроки_планування() : "");
    }).join("");
    const планування = екран === "планування" && !згорнута_госп;
    h += `<nav class="ff-панель ff-госп${згорнута_госп ? " згорнута" : ""}${планування ? " ff-план" : ""}" aria-label="Господарство ${_ек(г.назва || г.ключ)}">`
      + `<button class="ff-згорт" type="button" data-згорт="господарства" aria-expanded="${!згорнута_госп}"`
      + ` title="${згорнута_госп ? "Розгорнути" : "Згорнути"} панель господарства"`
      + ` aria-label="${згорнута_госп ? "Розгорнути" : "Згорнути"} панель господарства">`
      + `${_значок(згорнута_госп ? "праворуч" : "ліворуч")}</button>`
      + `<div class="ff-шапка-госп"><a class="ff-перемкнути" id="ff-господарство" href="${_ек(адреса_простору("огляд"))}"`
      + ` title="Огляд господарства"><b>${_ек(г.назва || г.ключ)}</b><small id="ff-госп-розмір">&nbsp;</small></a></div>`
      + пункти
      + `<div class="ff-низ"><div class="ff-риска"></div><div class="ff-стан" id="ff-стан-даних"></div>`
      + `<a class="ff-до" href="${_ек(_з_господарством("/довідники-господарства"))}">Паспорт і довідники →</a></div></nav>`;
  }
  else {
    // На екранах рівня програми панель господарства — компактна рейка вибору (З1, питання 2): розділи видно,
    // але клієнт не підставляється — значок відкриває вибір господарства, а вже потім розділ.
    // Господарство ще не обране: панель розділів з підписами (не вузька смуга значків); розділ спершу просить обрати господарство.
    h += `<nav class="ff-панель ff-госп ff-рейка" aria-label="Вибір господарства">`
      + `<button class="ff-згорт" type="button" data-розділ="огляд" title="Обрати господарство" aria-label="Обрати господарство">`
      + `${_значок("праворуч")}</button><div class="ff-шапка-госп"><span class="ff-перемкнути"><b>Господарство не обране</b>`
      + `<small>оберіть його в переліку</small></span></div>`
      + РОЗДІЛИ_ГОСПОДАРСТВА.map(([підпис, значок, розділ]) => `<button type="button" class="ff-пункт" data-розділ="${_ек(розділ)}"`
        + ` title="${_ек(підпис)} — оберіть господарство" aria-label="${_ек(підпис)}: оберіть господарство">${_значок(значок)}<span>${_ек(підпис)}</span></button>`).join("")
      + `</nav>`;
  }
  h += `<div class="ff-список" id="ff-список-господарств" hidden></div>`;
  панелі.innerHTML = h;
  const ширина = (згорнута_заг ? _ШИР.згорнута : _ШИР.загальна) + (з_госп ? (згорнута_госп ? _ШИР.згорнута : _ШИР.господарства) : _ШИР.господарства);
  document.documentElement.style.setProperty("--ff-ліва", ширина + "px");
  document.body.classList.add("з-панелями");
  const старе = document.getElementById("меню");
  if (старе) старе.innerHTML = "";

  панелі.querySelectorAll("[data-згорт]").forEach(к => {
    к.onclick = () => { _згорнути(к.dataset.згорт, !_згорнута(к.dataset.згорт)); намалювати_меню(); };
  });
  const відкрити = (кнопка, список, наповнити) => {
    const к = document.getElementById(кнопка);
    if (!к) return;
    к.onclick = подія => {
      подія.stopPropagation();
      const с = document.getElementById(список);
      const було = !с.hidden;
      document.querySelectorAll(".ff-список").forEach(х => { х.hidden = true; });
      if (!було) {
        const р = к.getBoundingClientRect();
        с.style.left = (р.right + 6) + "px";
        с.style.top = Math.max(8, Math.min(р.top, window.innerHeight - 420)) + "px";
        с.hidden = false;
        if (наповнити) наповнити(с);
      }
    };
  };
  панелі.querySelectorAll(".ff-рейка [data-розділ]").forEach(к => {
    к.id = "ff-рейка-" + к.dataset.розділ + (к.classList.contains("ff-згорт") ? "-верх" : "");
    відкрити(к.id, "ff-список-господарств", місце => _список_господарств(місце, к.dataset.розділ));
  });
  if (з_госп) _стан_господарства(г);
  if (!_слухачі) {
    // Рамка перемальовується при зміні екрана простору; слухачі — один раз.
    _слухачі = true;
    const закрити = () => document.querySelectorAll(".ff-список").forEach(х => { х.hidden = true; });
    document.addEventListener("click", подія => { if (!подія.target.closest(".ff-список")) закрити(); });
    document.addEventListener("keydown", подія => { if (подія.key === "Escape") закрити(); });
    window.addEventListener("hashchange", () => намалювати_меню());
    // Крок Планування змінюється без зміни екрана: панель кроків перемальовується за подією екрана.
    document.addEventListener("пл:крок", () => намалювати_меню());
    document.addEventListener("click", подія => {
      const к = подія.target.closest("[data-пл-крок]");
      if (!к || !window.ПЛ_КРОК || !document.querySelector(".пз")) return;
      подія.preventDefault();
      window.ПЛ_КРОК.перейти(к.getAttribute("data-пл-крок"));
    });
  }
  намалювати_функції_меню();
  намалювати_повернення();
}

// Меню адмінської частини: одна темна панель того самого стилю A, власні пункти, вибір господарства для «Калібрування»
// й «Кабінету» і вихід у програму. Сайдбару користувача тут немає.
function _адмін_адреса(вид, ключ, г) {
  if (вид === "довідники") return "/адмін/довідники#" + encodeURIComponent(ключ);
  if (вид === "простір") return "/адмін/простір#" + (г ? encodeURIComponent(г.ключ) : "") + "/" + encodeURIComponent(ключ);
  return "/адмін/метод";
}
function _адмін_поточний() {
  const тут = _тут(), хеш = _сегменти_хеша();
  if (тут === "/адмін/метод") return "Метод";
  if (тут === "/адмін/простір") return (АДМІН_ПУНКТИ.find(([, , вид, ключі]) => вид === "простір" && ключі.includes(хеш[1] || "правила")) || [])[0];
  const ключ = хеш[0] || "";
  const п = АДМІН_ПУНКТИ.find(([, , вид, ключі]) => вид === "довідники" && ключі.includes(ключ));
  return п ? п[0] : "Довідники кухні";
}
let _адмін_слухачі = false;
function намалювати_адмін_меню() {
  if (!document.getElementById("стиль-панелей")) {
    const с = document.createElement("style");
    с.id = "стиль-панелей";
    с.textContent = _СТИЛЬ_ПАНЕЛЕЙ;
    document.head.appendChild(с);
  }
  const г = обране_господарство();
  const згорнута = _згорнута("адмін");
  const поточний = _адмін_поточний();
  let панелі = document.querySelector(".ff-панелі");
  if (!панелі) {
    панелі = document.createElement("div");
    панелі.className = "ff-панелі";
    document.body.prepend(панелі);
  }
  const пункт = (куди, значок, підпис, є) =>
    `<a class="ff-пункт${є ? " є" : ""}" href="${_ек(куди)}"${є ? ' aria-current="page"' : ""} title="${_ек(підпис)}">`
    + `${_значок(значок)}<span>${_ек(підпис)}</span></a>`;
  панелі.innerHTML = `<nav class="ff-панель ff-загальна ff-адмін${згорнута ? " згорнута" : ""}" aria-label="Адмінська частина">`
    + `<button class="ff-згорт" type="button" data-згорт="адмін" aria-expanded="${!згорнута}"`
    + ` title="${згорнута ? "Розгорнути" : "Згорнути"} панель" aria-label="${згорнута ? "Розгорнути" : "Згорнути"} панель адмінської частини">`
    + `${_значок(згорнута ? "праворуч" : "ліворуч")}</button>`
    + `<a class="ff-марка" href="/адмін" title="Адмінська частина"><img src="/web/знак.png" alt="FieldFactor"><b>FieldFactor</b>`
    + `<small>АДМІНСЬКА ЧАСТИНА</small></a>`
    + АДМІН_ПУНКТИ.map(([підпис, значок, вид, ключі]) => пункт(_адмін_адреса(вид, ключі[0], г), значок, підпис, підпис === поточний)).join("")
    + `<div class="ff-низ"><div class="ff-риска"></div>`
    + `<button class="ff-пункт" type="button" id="ff-адмін-господарство" title="Господарство для калібрування й кабінету">`
    + `${_значок("дім")}<span>${_ек(г ? (г.назва || г.ключ) : "Обрати господарство")}</span></button>`
    + пункт("/", "ліворуч", "До програми", false) + `</div></nav>`
    + `<div class="ff-список" id="ff-список-адмін" hidden></div>`;
  document.documentElement.style.setProperty("--ff-ліва", (згорнута ? _ШИР.згорнута : _ШИР.загальна) + "px");
  document.body.classList.add("з-панелями");
  const старе = document.getElementById("меню");
  if (старе) старе.innerHTML = "";
  панелі.querySelector("[data-згорт]").onclick = () => { _згорнути("адмін", !згорнута); намалювати_адмін_меню(); };
  const кнопка = document.getElementById("ff-адмін-господарство");
  кнопка.onclick = подія => {
    подія.stopPropagation();
    const с = document.getElementById("ff-список-адмін");
    if (!с.hidden) { с.hidden = true; return; }
    const р = кнопка.getBoundingClientRect();
    с.style.left = (р.right + 6) + "px";
    с.style.top = Math.max(8, Math.min(р.top, window.innerHeight - 420)) + "px";
    с.hidden = false;
    с.innerHTML = '<small style="padding:7px 10px">читаю картотеку…</small>';
    _картотека().then(усі => {
      с.innerHTML = усі.map(х => `<button type="button" data-ключ="${_ек(х.ключ)}" data-назва="${_ек(х.назва || х.ключ)}"`
        + `${г && х.ключ === г.ключ ? ' class="є"' : ""}>${_ек(х.назва || х.ключ)}<small>${(х.поля || []).length} полів</small></button>`).join("")
        || '<small style="padding:7px 10px">господарств немає</small>';
      с.querySelectorAll("button[data-ключ]").forEach(б => {
        б.onclick = () => {
          _запамʼятати({ключ: б.dataset.ключ, назва: б.dataset.назва});
          if (_тут() === "/адмін/простір") location.hash = "#" + encodeURIComponent(б.dataset.ключ) + "/" + encodeURIComponent(_сегменти_хеша()[1] || "правила");
          else location.reload();
        };
      });
    }).catch(() => { с.innerHTML = '<small style="padding:7px 10px">картотека не прочиталась</small>'; });
  };
  if (!_адмін_слухачі) {
    _адмін_слухачі = true;
    document.addEventListener("click", подія => {
      if (!подія.target.closest(".ff-список")) document.querySelectorAll(".ff-список").forEach(х => { х.hidden = true; });
    });
    window.addEventListener("hashchange", () => намалювати_адмін_меню());
  }
}

// Повернення з окремих сторінок (контракт 25.10, Е1.6): сторінка, відкрита зі справи чи картки поля,
// несе `returnTo` і показує той самий «← Повернутися», що й рядок контексту простору (З1).
// Повертає лише всередину програми: хеш простору або шлях цього ж сервера.
function _внутрішнє_повернення(м) {
  const с = String(м || "").trim();
  if (!с || с.length > 600 || /[\\\u0000-\u001f]/.test(с) || /^[a-z][a-z0-9+.-]*:/i.test(с) || с.startsWith("//")) return null;
  return с.startsWith("#") || с.startsWith("/") ? с : null;
}
function намалювати_повернення() {
  const тут = _тут();
  if (тут === "/" || тут === "/простір" || document.getElementById("ff-повернення")) return;
  const куди = _внутрішнє_повернення(new URLSearchParams(location.search).get("returnTo"));
  if (!куди) return;
  const г = обране_господарство();
  const смуга = document.createElement("div");
  смуга.className = "ff-повернення";
  смуга.id = "ff-повернення";
  смуга.setAttribute("role", "group");
  смуга.setAttribute("aria-label", "Повернення");
  смуга.innerHTML = (г ? `<span>Господарство <b>${_ек(г.назва || г.ключ)}</b></span>` : "")
    + `<button type="button">← Повернутися</button>`;
  смуга.querySelector("button").onclick = () => { location.href = куди.startsWith("#") ? "/" + куди : куди; };
  const панелі = document.querySelector(".ff-панелі");
  document.body.insertBefore(смуга, панелі ? панелі.nextSibling : document.body.firstChild);
}

function _поля_слово(н) {
  const д = н % 10, с = н % 100;
  if (д === 1 && с !== 11) return "поле";
  if (д >= 2 && д <= 4 && (с < 12 || с > 14)) return "поля";
  return "полів";
}
// Розмір господарства й стан даних — з картотеки, а не намальовані.
function _стан_господарства(г) {
  _картотека().then(усі => {
    const з = усі.find(х => х.ключ === г.ключ);
    if (!з) return;
    if (з.назва && з.назва !== г.назва) {
      _запамʼятати({ключ: з.ключ, назва: з.назва});
      const b = document.querySelector("#ff-господарство b");
      if (b) b.textContent = з.назва;
    }
    const поля = з.поля || [];
    // Загальна площа (Р2): заявлена в переліку полів; де заявленої немає — з контуру. Як в огляді.
    const га = поля.reduce((с, п) => с + (Number(п.площа_поля_га) || 0), 0);
    const з_контуром = поля.filter(п => Number(п.площа_га) > 0).length;
    const ч = н => Math.round(н).toLocaleString("uk-UA");
    const розмір = document.getElementById("ff-госп-розмір");
    if (розмір) розмір.textContent = ч(га) + " га · " + поля.length + " " + _поля_слово(поля.length);
    const стан = document.getElementById("ff-стан-даних");
    if (стан) {
      const частка = поля.length ? Math.round(100 * з_контуром / поля.length) : 0;
      стан.innerHTML = `<small>Дані господарства</small><div class="ff-смуга" role="img" aria-label="${з_контуром} із ${поля.length} полів з контуром">`
        + `<i style="width:${частка}%"></i></div><span>${з_контуром} із ${поля.length} ${поля.length % 10 === 1 && поля.length % 100 !== 11 ? "поля" : "полів"} з контуром</span>`;
    }
  }).catch(() => { /* картотека не прочиталась — панель лишається без лічби */ });
}

// Перемикач господарства: список із картотеки з пошуком; вибір веде в огляд
// обраного господарства.
function _список_господарств(місце, розділ = "огляд") {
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
        _запамʼятати({ключ: к.dataset.ключ, назва: к.dataset.назва});
        location.href = "/#" + encodeURIComponent(к.dataset.ключ) + "/" + розділ;
      };
    });
  };
  місце.innerHTML = '<input type="search" placeholder="Знайти господарство…" aria-label="Пошук господарства">'
    + '<div class="ff-рядки"><small style="padding:7px 10px">читаю картотеку…</small></div>';
  const поле = місце.querySelector("input");
  поле.oninput = () => малювати(поле.value);
  поле.focus();
  _картотека().then(() => малювати(поле.value)).catch(() => {
    місце.querySelector(".ff-рядки").innerHTML = '<small style="padding:7px 10px">картотека не прочиталась</small>';
  });
}

// Ряд функцій під шапкою сторінки (#функції) — для сторінок, що його мають.
const ФУНКЦІЇ_СТОРІНОК = [
  [{підпис: "Прийом історії", адреса: "/прийом-форми"},
   {підпис: "Таблиця історії", адреса: "/таблиця-історії"}, {підпис: "Погода", адреса: "/погода"},
   {підпис: "Погода · CSV", адреса: "/погода-csv"}],
  [{підпис: "За полями й зонами", адреса: "/прийом-ґрунту"}, {підпис: "Протокол одного поля (CSV)", адреса: "/аналізи"}],
];
function намалювати_функції_меню() {
  const місце = document.querySelector("#функції");
  if (!місце) return;
  const тут = _тут();
  const ряд = ФУНКЦІЇ_СТОРІНОК.find(р => р.some(ф => ф.адреса === тут));
  місце.innerHTML = "";
  if (!ряд) return;
  ряд.forEach(ф => {
    const а = document.createElement("a");
    а.className = "функція" + (ф.адреса === тут ? " тут" : "");
    а.href = _з_господарством(ф.адреса);
    а.textContent = ф.підпис;
    місце.appendChild(а);
  });
}

// Повідомлення про поле іншого господарства, обране раніше на сервері.
function повідомити_розбіжність(місце, узгоджене) {
  if (!місце || !узгоджене || !узгоджене.розбіжність) return;
  const б = document.createElement("div");
  б.className = "ff-розбіжність";
  б.textContent = "Раніше тут було обрано поле господарства «" + узгоджене.було
    + "». Оберіть поле господарства «" + ((обране_господарство() || {}).назва || узгоджене.господарство) + "».";
  місце.prepend(б);
}

// Вибір поля прямо на сторінці інструмента (нормалізація, відбір, карта,
// аналізи). Господарство — з рамки; вибір іде тим самим `/api/обрати`, що й
// з картки поля, і сторінка перечитується.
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
    if (сг.value !== (обране_господарство() || {}).ключ) {
      const п = new URLSearchParams(location.search);
      п.set("господарство", сг.value);
      location.search = п.toString();
      return;
    }
    location.reload();
  };
  return блок;
}

document.addEventListener("DOMContentLoaded", () => намалювати_меню());
