// Браузерна перевірка сторінки «Погода» (DEC-059; доробка після плану «стиль A»). Лише читає:
//   господарство на погодних зонах — таблиця зон «Погодна зона N» без координат,
//   клацання по кількості полів розгортає поля зони назвами з картотеки;
//   на 1440 px — без прокрутки вбік і без помилок сторінки.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_weather_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку погоди не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  // Господарство, у якого вже є погодні зони.
  let г = null;
  for (const х of картотека.господарства || []) {
    const д = await (await fetch(АДРЕСА + "/api/" + е("погода-стан") + "?" + е("господарство") + "=" + е(х.ключ))).json().catch(() => ({}));
    if (д.вид === "зони" && (д.зони || []).length) { г = х; break; }
  }
  if (!г) { console.log("NOT RUN: немає господарства з погодними зонами"); process.exit(0); }
  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х)));
  await с.goto(АДРЕСА + "/" + е("погода") + "?" + е("господарство") + "=" + е(г.ключ), { waitUntil: "load" });
  await с.waitForSelector("table.точки tbody tr", { timeout: 60000 });
  const зони = await с.$$eval("table.точки tbody tr td:first-child", к => к.map(х => х.textContent.trim()));
  перевірити(зони.length > 0 && зони.every(т => /^Погодна зона \d+/.test(т)), `зони: ${зони.length}, назви «Погодна зона N»`);
  const текст = await с.evaluate(() => document.body.innerText);
  перевірити(!/\b\d{2}\.\d{3,}\s*,\s*\d{2}\.\d{3,}\b/.test(текст) && !/ПЗ_\d/.test(текст), "без координат і службових ідентифікаторів зон");
  const підсумок = await с.$("details.поля-зони summary");
  if (підсумок) {
    await підсумок.click();
    const поля = await с.$eval("details.поля-зони[open] div", д => д.innerText.split("\n").filter(Boolean).length);
    перевірити(поля > 0, `поля зони розгортаються: ${поля}`);
  } else перевірити(false, "поля зони розгортаються");
  перевірити(await с.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), "без прокрутки вбік");
  перевірити(!помилки.length, "без помилок сторінки " + (помилки[0] || ""));
  await б.close();
  console.log(погано ? `погода: ПРОВАЛЕНО ${погано}` : "погода: усе тримає");
  process.exit(погано ? 1 : 0);
})();
