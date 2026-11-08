// Браузерна перевірка знань Constellation у «Картках знань» адмінської частини (контракт 25.10, Е3.2; вигляд Г2;
// /адмін/довідники, DEC-199; програма з ознакою --адмін). Лише читає:
//   - у групі «Знання» (кухня редакції 1, DEC-198 крок 3): Твердження 372, Ознаки культур 43, Шкали 18, Агрономічні механізми 100;
//   - «Агрономічні механізми»: один перелік із 100, підпис «10 з Constellation + 90 з реєстру FieldFactor»,
//     відбір «для рішень», картка: «Що каже … Для рішень», твердження з «Джерелами», без службових кодів;
//   - у «Твердженнях» речення не обрізане до кількох слів, а заголовок картки — саме твердження, не код.
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_knowledge_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку знань не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;
const СЛУЖБОВЕ = /\b(SRC|CLM|MECH|SV|TRT|SCL|HRM|CAL)-\w+|EXAMPLE_ONLY|\bетап\b/;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  try { await fetch(АДРЕСА + "/"); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };

  await с.goto(АДРЕСА + "/" + е("адмін") + "/" + е("довідники") + "#" + е("агро_механізми"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => document.querySelectorAll(".мех-т tbody tr").length > 0 && /Що каже/.test(document.querySelector(".мех-картка")?.innerText || ""), null, { timeout: 60000 }).catch(() => {});
  const знання = await с.evaluate(() => { const г = [...document.querySelectorAll(".dir-group-head")].find(х => /Знання/i.test(х.innerText));
    const п = г && г.parentElement; return п ? [...п.querySelectorAll(".dir-leaf")].map(х => х.innerText.replace(/\s+/g, " ").trim()) : []; });
  перевірити(["Агрономічні механізми 100", "Твердження 372", "Ознаки культур 43", "Шкали 18"].every(х => знання.includes(х)), "група «Знання»: " + знання.join(" · "));
  const рядків = await с.$$eval(".мех-т tbody tr", р => р.length);
  const підпис = await с.evaluate(() => document.querySelector(".dir-toolbar .pill.green")?.innerText || "");
  перевірити(рядків === 100 && /10 з Constellation \+ 90 з реєстру FieldFactor · 372 тверджень/.test(підпис), "один перелік: " + рядків + " · " + підпис);
  const ряди = await с.$$eval(".мех-картка .мех-ряд > b", к => к.map(х => х.innerText.trim()));
  перевірити(["Що каже", "Коли вмикається", "Що змінює", "Хто бере", "Окремо від", "Межі застосування", "Для рішень"].every(х => ряди.includes(х)), "картка Г2: " + ряди.join(" · "));
  const картка = await с.evaluate(() => document.querySelector(".мех-картка").innerText);
  перевірити(/«Джерела» →/.test(картка) && /довіра:/.test(картка), "твердження з джерелами й довірою");
  перевірити(!СЛУЖБОВЕ.test(картка), "у картці немає службових кодів");
  await с.click(".dir-toolbar button:has-text('так')");
  await с.waitForTimeout(300);
  перевірити((await с.$$eval(".мех-т tbody tr", р => р.length)) === 1 && /Нічого не знайдено/.test(await с.evaluate(() => document.querySelector(".мех-т").innerText)), "для рішень «так» — жодного: усе перенесене не валідовано");
  await с.click(".dir-toolbar button:has-text('усі')");
  // Механізм реєстру: «Показати в графі» веде до атома, що його активує.
  await с.evaluate(() => обрати_механізм(Д.механізми.find(м => м.походження === "реєстр FieldFactor" && /pH|кислот/i.test(м.назва))?.ід || Д.механізми.find(м => м.походження === "реєстр FieldFactor").ід));
  await с.waitForFunction(() => /Коли вмикається/.test(document.querySelector(".мех-картка")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  const у_граф = await с.$(".мех-дії button.btn");
  перевірити(!!у_граф, "у механізму реєстру є «Показати в графі»");
  if (у_граф) {
    await у_граф.click();
    await с.waitForFunction(() => document.querySelector(".network-header h3"), null, { timeout: 30000 }).catch(() => {});
    перевірити(/Атоми/.test(await с.evaluate(() => document.querySelector(".dir-header h1")?.innerText || "")), "«Показати в графі» відкриває «Атоми» з мережею");
  }
  await с.evaluate(() => обрати_довідник("твердження"));
  await с.waitForFunction(() => document.querySelectorAll(".dir-table tbody tr").length > 0, null, { timeout: 30000 }).catch(() => {});
  const перше = await с.evaluate(() => document.querySelector(".dir-table tbody td.name-cell")?.innerText || "");
  перевірити(перше.length > 60, "речення твердження не обрізане: " + перше.slice(0, 50) + "…");
  await с.evaluate(() => відкрити_запис(Д.сторінка.записи[0].ід));
  await с.waitForFunction(() => /Основні властивості/.test(document.querySelector(".drawer")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  const заголовок = await с.evaluate(() => document.querySelector(".drawer h2, .drawer .drawer-title, .drawer h1")?.innerText || "");
  перевірити(заголовок && !/^CLM-/.test(заголовок) && /[а-яіїєґ]/.test(заголовок), "заголовок картки — твердження: " + заголовок.slice(0, 50));
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("знання Constellation: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
