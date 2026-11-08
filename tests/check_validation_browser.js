// Браузерна перевірка розділу «На валідацію» (контракт 25.10, Е3.8; вигляд Г7) — в адмінській частині
// (/адмін/довідники → Знання, DEC-199; програма з ознакою --адмін). Лише перегляд: пакети з питанням,
// запропонованим числом, межами, джерелами з довірою й посиланнями; рішення — на вирішеному; кнопок
// «Так / Ні / Інше число» немає (кухня змінюється випуском редакції методу); без службових кодів.
//   NODE_PATH=<playwright/node_modules> node tests/check_validation_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку валідації не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ГОСП = process.env.FF_FARM || "Агроінвест";
const е = encodeURIComponent;
const СЛУЖБОВЕ = /\bundefined\b|\bnull\b|[a-z]+_[a-z_]+|\bетап\b|DEC-\d|ротація_/;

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
  await с.goto(АДРЕСА + "/" + е("адмін") + "/" + е("довідники") + "?господарство=" + е(ГОСП) + "#" + е("валідація"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => /Питання/.test(document.querySelector(".мех-картка")?.innerText || ""), null, { timeout: 60000 }).catch(() => {});
  const знання = await с.evaluate(() => { const г = [...document.querySelectorAll(".dir-group-head")].find(х => /Знання/i.test(х.innerText));
    const п = г && г.parentElement; return п ? [...п.querySelectorAll(".dir-leaf")].map(х => х.innerText.replace(/\s+/g, " ").trim()) : []; });
  перевірити(знання.some(х => /^На валідацію \d+$/.test(х)), "у групі «Знання» — «На валідацію»");
  const пакетів = await с.$$eval(".мех-ліва .мех-т tbody tr", р => р.length);
  перевірити(пакетів >= 4, "пакетів: " + пакетів);
  const ряди = await с.$$eval(".мех-картка .мех-ряд > b", к => к.map(х => х.innerText.trim()));
  перевірити(["Питання", "Перевірка", "Придатність зараз", "Пропоноване число", "Межі застосування", "Хто бере"].every(х => ряди.includes(х)), "картка Г7: " + ряди.join(" · "));
  const джерел = await с.$$eval(".мех-картка .пасп-бере tbody tr", р => р.length);
  перевірити(джерел >= 3, "джерел у пакеті: " + джерел);
  // Лише перегляд (DEC-199): кнопок «Так / Ні / Інше число» немає ні на новому, ні на вирішеному пакеті;
  // вирішений — рішення Власника й погоджене число.
  const вирішено = ряди.includes("Рішення Власника");
  if (вирішено) перевірити(ряди.includes("Погоджене число"), "вирішений пакет: рішення й погоджене число");
  перевірити(!(await с.$(".пакет-рішення")), "лише перегляд: кнопок рішення немає");
  const дії = await с.evaluate(() => document.querySelector(".dir-header-actions")?.innerText || "");
  перевірити(!/Додати|Імпорт/.test(дії), "лише перегляд: без «Додати» й «Імпорт»");
  const текст = await с.evaluate(() => document.querySelector(".мех-картка").innerText + document.querySelector(".мех-ліва").innerText);
  перевірити(!СЛУЖБОВЕ.test(текст), "без службових кодів" + ((текст.match(СЛУЖБОВЕ) || [""])[0] ? " — «" + текст.match(СЛУЖБОВЕ)[0] + "»" : ""));
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("пакети валідації: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
