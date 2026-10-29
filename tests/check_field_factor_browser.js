// Браузерна перевірка екрана «Фактор поля» (план 21.10.2026, Е9) за погодженим контрактом:
// шість карток по чотири клітинки грн/га, загальне по полю з погодою по роках, пояснення,
// розбір причин, шухляда доказів; жодних «undefined», «null», «NaN» чи службових ключів у тексті,
// жодної горизонтальної прокрутки на 1440 px.
// Потрібні: запущена програма на 8756 (або FF_URL), Playwright (NODE_PATH) і Chrome (FF_CHROME).
// Без них — NOT RUN. Поле — перше розраховане поле найбільшого господарства, не записане тут.
//   NODE_PATH=<playwright/node_modules> node tests/check_field_factor_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку екрана поля не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const api = д => АДРЕСА + "/api/" + encodeURIComponent(д);

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(api("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  // Перше розраховане поле: господарства від більшого до меншого, по кілька полів у кожному.
  let поле = null;
  const господарства = (картотека.господарства || []).slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length);
  for (const г of господарства) {
    for (const п of (г.поля || []).slice(0, 40)) {
      const д = await (await fetch(api("фактор-поля") + "?поле=" + encodeURIComponent(п.ключ)
        + "&господарство=" + encodeURIComponent(г.ключ))).json();
      if (д.є && (д.сезони || []).length) { поле = п.ключ; break; }
    }
    if (поле) break;
  }
  if (!поле) { console.log("NOT RUN: у господарства немає розрахованого поля"); process.exit(0); }
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", e => помилки.push(String(e)));
  await с.goto(АДРЕСА + "/" + encodeURIComponent("фактор-поля") + "?" + encodeURIComponent("поле") + "=" + encodeURIComponent(поле));
  await с.waitForSelector(".factor-grid", { timeout: 90000 });
  const проблеми = [];
  for (const картка of await с.evaluate(() => ФП.картки().map(к => к.key))) {
    await с.evaluate(к => ФП.обрати_картку(к), картка);
    const р = await с.evaluate(() => ({
      карток: document.querySelectorAll(".factor-card").length,
      клітинок: document.querySelectorAll(".factor-card .money-box").length,
      з_грошима: ФП.картки().filter(к => к.money.some(н => н !== null)).length,
      погода: !!document.querySelector(".context-card.wy"),
      розділів: document.querySelectorAll(".section-heading").length,
      ширина: document.documentElement.scrollWidth,
      текст: document.body.innerText,
      панелей: document.querySelectorAll(".effect-panel").length,
    }));
    if (р.карток !== 6) проблеми.push(картка + ": карток " + р.карток);
    if (р.клітинок !== 4 * р.з_грошима) проблеми.push(картка + ": клітинок " + р.клітинок + " замість " + 4 * р.з_грошима);
    if (!р.погода) проблеми.push(картка + ": немає погоди по роках");
    if (р.розділів !== 4) проблеми.push(картка + ": розділів " + р.розділів);
    if (р.ширина > 1440) проблеми.push(картка + ": горизонтальна прокрутка " + р.ширина);
    const погане = р.текст.match(/\bundefined\b|\bnull\b|\bNaN\b|\[object|[a-z]+_[a-z_]+/);
    if (погане) проблеми.push(картка + ": службове в тексті «" + погане[0] + "»");
    if (р.панелей) {
      await с.evaluate(() => ФП.відкрити_шухляду(0));
      if (!await с.$(".drawer")) проблеми.push(картка + ": шухляда доказів не відкрилась");
      await с.evaluate(() => ФП.закрити_шухляду());
    }
  }
  // «Як визначено впевненість?» у «Розборі причин» (контракт 21.10, Е4.1).
  const кнопка = await с.$("button:has-text('Як визначено впевненість?')");
  if (!кнопка) проблеми.push("немає кнопки «Як визначено впевненість?»");
  else {
    await кнопка.click();
    const заголовок = await с.evaluate(() => document.querySelector(".drawer h2")?.innerText || "");
    if (!/Як визначено впевненість/.test(заголовок)) проблеми.push("шухляда впевненості не відкрилась");
    await с.evaluate(() => ФП.закрити_шухляду());
  }
  if (process.argv[2]) await с.screenshot({ path: process.argv[2] + "/фактор_поля.png", fullPage: true });
  await б.close();
  проблеми.push(...помилки.map(е => "помилка сторінки: " + е));
  console.log(проблеми.length ? "ПОГАНО\n" + проблеми.join("\n") : "ок: шість карток, контекст, пояснення, причини й докази на всіх напрямах");
  process.exit(проблеми.length ? 1 : 0);
})();
