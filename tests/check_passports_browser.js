// Браузерна перевірка паспортів розв'язувачів і перерахунку лише залежного (контракт 25.10, Е3.3;
// вигляди Г3, Г4). Лише читає — нічого не перераховує:
//   - адмінська частина (/адмін/довідники, DEC-199) → «Розв'язувачі»: 9 розв'язувачів, «4 працюють», відбір за станом, картка паспорта з
//     розділами Г3 і таблицею «Бере з кошика» з повнотою на полях господарства, без службових позначок;
//   - «Дані → Розрахунки»: «Що застаріло зараз», кнопка «Перерахувати лише залежне», журнал із видом
//     рядка, «Що застаріло», «Що перераховано», «Атомів»; рядок розгортається.
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_passports_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку паспортів не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ГОСП = process.env.FF_FARM || "Агроінвест";
const е = encodeURIComponent;
const СЛУЖБОВЕ = /\bетап\b|\bD1\b|\bD2\b|Е\d\.\d|DEC-\d|screen03|Claude|[A-Z]{3,}_[A-Z_]+/;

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

  await с.goto(АДРЕСА + "/" + е("адмін") + "/" + е("довідники") + "?господарство=" + е(ГОСП) + "#" + е("розвʼязувачі"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => /Питання/.test(document.querySelector(".мех-картка")?.innerText || ""), null, { timeout: 60000 }).catch(() => {});
  const рядків = await с.$$eval(".мех-ліва .мех-т tbody tr", р => р.length);
  const підпис = await с.evaluate(() => document.querySelector(".dir-toolbar .pill.green")?.innerText || "");
  перевірити(рядків >= 9 && /9 розв'язувачів · 4 працюють/.test(підпис), "реєстр: " + рядків + " рядків · " + підпис);
  const ряди = await с.$$eval(".мех-картка .мех-ряд > b", к => к.map(х => х.innerText.trim()));
  перевірити(["Питання", "Коли бракує", "Вмикає механізми", "Зважує", "Віддає іншим · спільні", "Лишає собі · унікальні", "Питає інших",
    "Власник причин", "Перераховується, коли", "Пояснення", "Калібрування", "Перевірки"].every(х => ряди.includes(х)), "розділи паспорта Г3");
  const бере = await с.$$eval(".пасп-бере tbody tr", р => р.map(х => х.innerText.replace(/\s+/g, " ").trim()));
  перевірити(бере.length > 0 && бере.every(х => /\d+ з \d+$/.test(х)), "бере з кошика з повнотою: " + бере.slice(0, 2).join(" | "));
  const картка = await с.evaluate(() => document.querySelector(".мех-картка").innerText);
  перевірити(!СЛУЖБОВЕ.test(картка) && !СЛУЖБОВЕ.test(await с.evaluate(() => document.querySelector(".мех-ліва .мех-т").innerText)), "без службових позначок");
  await с.click(".dir-toolbar button:has-text('будуються')");
  await с.waitForTimeout(300);
  const будуються = await с.$$eval(".мех-ліва .мех-т tbody tr", р => р.map(х => х.innerText.split("\n")[0]));
  перевірити(будуються.length === 2 && будуються.includes("Ротація"), "відбір «будуються»: " + будуються.join(", "));
  await с.click(".dir-toolbar button:has-text('усі')");
  await с.evaluate(() => обрати_паспорт(Д.паспорти.find(р => р.назва === "Ротація").ід));
  await с.waitForFunction(() => /Паспорт · Ротація/.test(document.querySelector(".мех-картка")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  const ротація = await с.evaluate(() => document.querySelector(".мех-картка").innerText);
  перевірити(/Азот після бобових → Живлення/.test(ротація) && /Фактор поля — /.test(ротація), "Ротація: віддає й питає — з графа висновків");

  await с.goto(АДРЕСА + "/#" + е(ГОСП) + "/" + е("дані") + "/" + е("розрахунки"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => /Перерахунок і версія/.test(document.body.innerText) && document.querySelector(".а-застаріло"), null, { timeout: 120000 }).catch(() => {});
  const блок = await с.evaluate(() => document.querySelector(".а-застаріло")?.innerText || "");
  перевірити(/Лише залежне/.test(блок), "«Що застаріло зараз» з рядком «Лише залежне»");
  перевірити(!!(await с.$("#залежне-07")) && !!(await с.$("#перерахувати-07")), "кнопки «Перерахувати лише залежне» і «Повний перерахунок»");
  const шапка = await с.$$eval(".а-журнал-г4 thead th", к => к.map(х => х.innerText.trim()));
  перевірити(шапка.join("|") === "Коли|Вид|Подія|Що застаріло|Що перераховано|Атомів", "журнал Г4: " + шапка.join(" · "));
  const журнал = await с.evaluate(() => document.querySelector(".а-журнал-г4")?.innerText || "");
  перевірити(!/Claude|DEC-\d|\(Е\d/.test(журнал), "у журналі на екрані немає службових позначок");
  await с.click(".а-журнал-г4 tr[data-рядок='0']");
  перевірити(await с.evaluate(() => !document.querySelector(".а-журнал-г4 tr[data-деталі='0']").hidden), "рядок журналу розгортається");
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("паспорти й перерахунок: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
