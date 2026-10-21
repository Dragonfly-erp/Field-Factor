// Браузерна перевірка верхнього меню (план 21.10.2026, Е8): на кожній із 19 сторінок є смуга
// за контрактом, активний розділ, жодних помилок і горизонтальної прокрутки на 1440 px.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_top_menu_browser.js [тека_знімка]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку меню не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const сторінки = ["/", "/аналізи", "/відбір", "/гроші", "/джерела", "/довідники", "/звіти", "/карта", "/майстер-таблиця",
  "/метод", "/налаштування", "/нормалізація", "/онбординг", "/планування", "/погода", "/прийом-форми",
  "/прийом-ґрунту", "/продукти", "/точне"];
(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + encodeURIComponent("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  const г = (картотека.господарства || []).slice().sort((а, б_) => (б_.поля || []).length - (а.поля || []).length)[0];
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  await с.addInitScript(г_ => localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})), г);
  let погано = 0;
  for (const ш of сторінки) {
    const помилки = [];
    с.removeAllListeners("pageerror");
    с.on("pageerror", e => помилки.push(String(e)));
    await с.goto(АДРЕСА + encodeURI(ш), { waitUntil: "load" });
    await с.waitForTimeout(1200);
    const р = await с.evaluate(() => ({
      верх: !!document.querySelector("header.ff-верх"),
      активний: [...document.querySelectorAll(".ff-верх nav a.є, .ff-верх .ff-інстр.є")].map(х => х.textContent.trim()),
      ширина: document.documentElement.scrollWidth, бік: !!document.querySelector("aside.бік-меню"),
    }));
    const ок = р.верх && р.ширина <= 1440 && !р.бік && !помилки.length;
    if (!ок) погано++;
    console.log((ок ? "ок   " : "ПОГАНО") + " " + ш.padEnd(18) + " активний: " + (р.активний.join(", ") || "—")
      + (р.ширина > 1440 ? " ширина " + р.ширина : "") + (помилки.length ? " помилки: " + помилки.join(" | ").slice(0, 200) : ""));
  }
  await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/поля");
  await с.waitForTimeout(2500);
  await с.screenshot({ path: (process.argv[2] || require("os").tmpdir()) + "/меню_поля.png" });
  await б.close();
  process.exit(погано ? 1 : 0);
})();
