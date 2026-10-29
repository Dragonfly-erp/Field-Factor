// Браузерна перевірка «Чому так» і «Чого бракує найбільше» у шухляді доказів «Фактора поля»
// (контракт 25.10, Е3.6; вигляд Г5 у межах шухляди). Приймання: на пілоті для трьох полів пояснення
// читаються людиною — три кроки (факти поля → знання → висновок), без службових кодів. Лише читає.
//   NODE_PATH=<playwright/node_modules> node tests/check_why_browser.js [тека-знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку «Чому так» не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const api = д => АДРЕСА + "/api/" + encodeURIComponent(д);
const СЛУЖБОВЕ = /\bundefined\b|\bnull\b|\bNaN\b|\[object|[a-z]+_[a-z_]+|\bетап\b|DEC-\d/;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let картотека;
  try { картотека = await (await fetch(api("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const поля = [];
  const господарства = (картотека.господарства || []).slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length);
  for (const г of господарства) {
    for (const п of (г.поля || []).slice(0, 40)) {
      const д = await (await fetch(api("фактор-поля") + "?поле=" + encodeURIComponent(п.ключ) + "&господарство=" + encodeURIComponent(г.ключ))).json();
      if (д.є && (д.сезони || []).length) поля.push([г.ключ, п.ключ]);
      if (поля.length === 3) break;
    }
    if (поля.length === 3) break;
  }
  if (поля.length < 3) { console.log("NOT RUN: розрахованих полів менше трьох"); process.exit(0); }
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", е => помилки.push(String(е).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  for (const [г, поле] of поля) {
    await с.goto(АДРЕСА + "/" + encodeURIComponent("фактор-поля") + "?поле=" + encodeURIComponent(поле) + "&господарство=" + encodeURIComponent(г));
    await с.waitForSelector(".factor-grid", { timeout: 90000 });
    // Перша картка зі складовими, де є факти поля.
    const картка = await с.evaluate(() => (ФП.картки().find(к => (к.panels || []).some(п => (п.why?.facts || []).length)) || {}).key);
    if (картка) await с.evaluate(к => ФП.обрати_картку(к), картка);
    const номер = await с.evaluate(() => { const к = ФП.картки().find(к_ => к_.key === ФП.стан().картка); return (к.panels || []).findIndex(п => (п.why?.facts || []).length); });
    await с.evaluate(і => ФП.відкрити_шухляду(Math.max(0, і)), номер);
    await с.waitForSelector(".drawer", { timeout: 15000 });
    const т = await с.evaluate(() => document.querySelector(".drawer").innerText);
    const кроків = await с.$$eval(".drawer .чт-крок", к => к.length);
    перевірити(кроків === 3 && /Факти поля/.test(т) && /Знання, що ввімкнулись/.test(т) && /Висновок/.test(т) && /власник висновку: Фактор поля/.test(т),
      "поле " + поле + ": «Чому так» — три кроки, власник висновку");
    перевірити(!СЛУЖБОВЕ.test(т), "поле " + поле + ": пояснення без службових кодів" + ((т.match(СЛУЖБОВЕ) || [""])[0] ? " — «" + т.match(СЛУЖБОВЕ)[0] + "»" : ""));
    if (process.argv[2]) await с.screenshot({ path: process.argv[2] + "/чому_так_" + поля.findIndex(п => п[1] === поле) + ".png" });
    await с.evaluate(() => ФП.закрити_шухляду());
  }
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("«Чому так»: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
