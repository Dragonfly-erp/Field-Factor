// Браузерна перевірка вкладки «Дані → Калібрування» (контракт 25.10, Е3.7; вигляд Г6). Збирає звіт
// калібрування, якщо його ще немає (звіт лише пишеться поруч — показане не змінюється), і читає:
// колонки Г6, рядки знань з власними даними господарства, кнопки «Прийняти в кандидата» й «Відхилити».
// Рішень не натискає.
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
  await с.goto(АДРЕСА + "/#" + е(ГОСП) + "/" + е("дані") + "/" + е("калібрування"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForFunction(() => /Калібрування знань господарства/.test(document.body.innerText), null, { timeout: 60000 }).catch(() => {});
  if (!(await с.$(".а-калібрування"))) {
    await с.click("#калібрувати-07");
    await с.waitForSelector(".а-калібрування", { timeout: 120000 }).catch(() => {});
  }
  const шапка = await с.$$eval(".а-калібрування thead th", к => к.map(х => х.innerText.trim()));
  перевірити(шапка.join("|") === "Знання|Було|Власні дані господарства|Стало|Довіра|Що зачепить", "колонки Г6: " + шапка.join(" · "));
  const рядків = await с.$$eval(".а-калібрування tbody tr", р => р.length);
  перевірити(рядків > 0, "знань перевірено: " + рядків);
  const текст = await с.evaluate(() => document.querySelector(".а-калібрування").innerText);
  перевірити(/перемішуванням/.test(текст) && !/\bundefined\b|\bnull\b|NaN|[a-z]+_[a-z_]+/.test(текст), "власні дані з перевіркою перемішуванням, без службового");
  перевірити(!!(await с.$("#прийняти-кал-07")) && !!(await с.$("#відхилити-кал-07")), "«Прийняти в кандидата» й «Відхилити»");
  перевірити(/Показаний звіт не змінюється/.test(await с.evaluate(() => document.body.innerText)), "показане не змінюється — сказано прямо");
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("калібрування: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
