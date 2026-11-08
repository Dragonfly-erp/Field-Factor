// Браузерна перевірка «Калібрування» (контракт 25.10, Е3.7; вигляд Г6) — в адмінській частині
// (/адмін/простір#<господарство>/калібрування, DEC-199; програма з ознакою --адмін), лише перегляд:
// колонки Г6 і рядки знань з власними даними господарства, якщо звіт зібрано; кнопок «Зібрати», «Прийняти в
// кандидата», «Відхилити» немає. У «Даних» господарства вкладки «Калібрування» немає (DEC-198 крок 3).
//   NODE_PATH=<playwright/node_modules> node tests/check_calibration_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку калібрування не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ГОСП = process.env.FF_FARM || "Агроінвест";
const е = encodeURIComponent;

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
  await с.goto(АДРЕСА + "/#" + е(ГОСП) + "/" + е("дані"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForSelector(".а-вкладки [data-вкладка]", { timeout: 60000 }).catch(() => {});
  const вкладки = await с.$$eval(".а-вкладки [data-вкладка]", к => к.map(х => х.innerText.trim()));
  перевірити(вкладки.length > 0 && !вкладки.includes("Калібрування"), "у «Даних» господарства немає «Калібрування»: " + вкладки.join(" · "));
  await с.goto(АДРЕСА + "/" + е("адмін") + "/" + е("простір") + "#" + е(ГОСП) + "/" + е("калібрування"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => /Калібрування знань господарства/.test(document.body.innerText), null, { timeout: 60000 }).catch(() => {});
  перевірити(!(await с.$("#калібрувати-07")) && !(await с.$("#прийняти-кал-07")) && !(await с.$("#відхилити-кал-07")), "лише перегляд: кнопок немає");
  перевірити(!!(await с.$(".ff-адмін")) && !(await с.$(".ff-госп")), "меню адмінської частини, без панелей користувача");
  if (!(await с.$(".а-калібрування"))) {
    перевірити(/Звіту калібрування ще немає/.test(await с.evaluate(() => document.body.innerText)), "звіту ще немає — так і сказано");
    перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
    await б.close();
    console.log("калібрування: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає (звіту на цій копії немає)"));
    process.exit(погано ? 1 : 0);
  }
  const шапка = await с.$$eval(".а-калібрування thead th", к => к.map(х => х.innerText.trim()));
  перевірити(шапка.join("|") === "Знання|Було|Власні дані господарства|Стало|Довіра|Що зачепить", "колонки Г6: " + шапка.join(" · "));
  const рядків = await с.$$eval(".а-калібрування tbody tr", р => р.length);
  перевірити(рядків > 0, "знань перевірено: " + рядків);
  const текст = await с.evaluate(() => document.querySelector(".а-калібрування").innerText);
  перевірити(/перемішуванням/.test(текст) && !/\bundefined\b|\bnull\b|NaN|[a-z]+_[a-z_]+/.test(текст), "власні дані з перевіркою перемішуванням, без службового");
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("калібрування: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
