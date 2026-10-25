// Браузерна перевірка спільних компонентів (контракт 25.10, Е1.3; вигляд — З1 COMPONENTS). Лише читає:
//   - показник: «—» не нуль; клік відкриває шухляду походження; Esc закриває й повертає фокус до числа;
//   - чипи впевненості: колір і слово;
//   - правий інспектор: 1440 — 360 px поверх області (ширина області не змінюється), 1920 — 390 px колонкою;
//   - діалог: фокус лишається всередині, невдалий запис не стирає введене, Esc і повернення фокуса;
//   - «Режим перевірки»: вимкнений за замовчуванням, службові позначки видно лише з ним;
//   - закріплений заголовок таблиці; у робочому просторі — перемикач у рядку контексту.
// Стенд — /web/компоненти.html (у меню програми його немає). Потрібні: програма на 8756, Playwright, Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_components_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку компонентів не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ТЕКА = process.argv[2] || "";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  try { await fetch(АДРЕСА + "/web/" + е("компоненти.html")); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const активний = () => с.evaluate(() => document.activeElement && (document.activeElement.id || document.activeElement.className || document.activeElement.tagName));
  const стенд = АДРЕСА + "/web/" + е("компоненти.html");
  await с.goto(стенд, { waitUntil: "load" });
  await с.evaluate(() => localStorage.removeItem("ff.режим-перевірки"));
  await с.reload({ waitUntil: "load" });
  await с.waitForTimeout(500);
  if (ТЕКА) await с.screenshot({ path: ТЕКА + "/компоненти_1440.png", fullPage: true });

  // Показник і походження.
  перевірити(await с.$eval("#т-немає .а-показник-число", х => х.textContent.trim()) === "—", "показник без числа — «—», не нуль");
  await с.click("#т-показник button");
  await с.waitForTimeout(200);
  const шухляда = await с.evaluate(() => { const ш = document.querySelector(".а-шухляда"); if (!ш) return null;
    return {ширина: ш.getBoundingClientRect().width, рядків: ш.querySelectorAll("dt").length, фокус_всередині: ш.contains(document.activeElement)}; });
  перевірити(шухляда && шухляда.рядків === 7 && шухляда.ширина <= 640 && шухляда.фокус_всередині, "шухляда походження: 7 рядків, до 640 px, фокус усередині");
  if (ТЕКА) await с.screenshot({ path: ТЕКА + "/компоненти_походження_1440.png" });
  await с.keyboard.press("Escape");
  await с.waitForTimeout(150);
  перевірити(!(await с.$(".а-шухляда")) && (await с.evaluate(() => document.activeElement.classList.contains("а-показник-число"))), "Esc закриває шухляду й повертає фокус до числа");

  // Чипи впевненості — колір і слово.
  const чипи = await с.$$eval("#т-чипи .а-чип", ч => ч.map(х => [х.textContent.trim(), getComputedStyle(х).backgroundColor]));
  перевірити(чипи.length === 3 && чипи[0][0] === "Висока впевненість" && чипи[0][1] === "rgb(63, 122, 40)" && чипи[2][0] === "Мінус",
    "чипи: висока — темно-зелена, низька, мінус — словом і кольором");

  // Інспектор на 1440 — поверх області.
  const ширина_до = await с.$eval(".поле-екрана", х => х.getBoundingClientRect().width);
  await с.click("#т-інспектор");
  await с.waitForTimeout(200);
  const і1440 = await с.evaluate(() => { const і = document.querySelector(".а-інспектор");
    return і && {ширина: і.getBoundingClientRect().width, позиція: getComputedStyle(і).position, область: document.querySelector(".поле-екрана").getBoundingClientRect().width}; });
  перевірити(і1440 && Math.round(і1440.ширина) === 360 && і1440.позиція === "fixed" && Math.round(і1440.область) === Math.round(ширина_до),
    "інспектор 1440: 360 px поверх області, ширина області та сама");
  if (ТЕКА) await с.screenshot({ path: ТЕКА + "/компоненти_інспектор_1440.png" });
  await с.keyboard.press("Escape");
  await с.waitForTimeout(150);
  перевірити(!(await с.$(".а-інспектор")) && (await активний()) === "т-інспектор", "Esc закриває інспектор і повертає фокус до кнопки");

  // Інспектор на 1920 — окремою колонкою.
  await с.setViewportSize({ width: 1920, height: 1200 });
  await с.waitForTimeout(300);
  const до1920 = await с.$eval(".поле-екрана", х => х.getBoundingClientRect().width);
  await с.click("#т-інспектор");
  await с.waitForTimeout(250);
  const і1920 = await с.evaluate(() => ({ширина: document.querySelector(".а-інспектор").getBoundingClientRect().width,
    область: document.querySelector(".поле-екрана").getBoundingClientRect().width}));
  перевірити(Math.round(і1920.ширина) === 390 && Math.round(до1920 - і1920.область) === 390, "інспектор 1920: 390 px колонкою, область вужча на 390");
  if (ТЕКА) await с.screenshot({ path: ТЕКА + "/компоненти_інспектор_1920.png" });
  await с.keyboard.press("Escape");
  await с.setViewportSize({ width: 1440, height: 900 });
  await с.waitForTimeout(200);

  // Діалог: фокус усередині, невдалий запис не стирає введене, Esc і повернення фокуса.
  await с.click("#т-діалог");
  await с.waitForTimeout(200);
  await с.fill('dialog.а-діалог input[name="підстава"]', "акт зважування");
  let всередині = true;
  for (let і = 0; і < 6; і++) { await с.keyboard.press("Tab"); всередині = всередині && await с.evaluate(() => !!document.activeElement.closest("dialog.а-діалог")); }
  перевірити(всередині, "діалог: Tab лишається всередині");
  await с.click('dialog.а-діалог button[type="submit"]');
  await с.waitForTimeout(250);
  const після_збою = await с.evaluate(() => { const д = document.querySelector("dialog.а-діалог");
    return д && {відкритий: д.open, значення: д.querySelector("input").value, помилка: !д.querySelector(".а-помилка").hidden}; });
  перевірити(після_збою && після_збою.відкритий && після_збою.значення === "акт зважування" && після_збою.помилка, "невдалий запис: діалог відкритий, введене лишилось, причина видна");
  if (ТЕКА) await с.screenshot({ path: ТЕКА + "/компоненти_діалог_1440.png" });
  await с.keyboard.press("Escape");
  await с.waitForTimeout(200);
  перевірити(!(await с.$("dialog.а-діалог")) && (await активний()) === "т-діалог", "Esc закриває діалог і повертає фокус до виклику");

  // Режим перевірки.
  перевірити(await с.$eval("#т-службове", х => getComputedStyle(х).display) === "none", "службова позначка схована за замовчуванням");
  await с.click("[data-режим-перевірки]");
  перевірити(await с.$eval("#т-службове", х => getComputedStyle(х).display) !== "none"
    && await с.$eval("[data-режим-перевірки]", х => х.getAttribute("aria-pressed")) === "true", "«Режим перевірки» показує службові позначки");
  await с.reload({ waitUntil: "load" });
  await с.waitForTimeout(300);
  перевірити(await с.$eval("#т-службове", х => getComputedStyle(х).display) !== "none", "вибір режиму зберігається між оновленнями");
  await с.click("[data-режим-перевірки]");

  // Закріплений заголовок таблиці.
  const заголовок = await с.evaluate(() => { const к = document.querySelector("#т-таблиця").closest(".а-прокрутка"); к.scrollTop = 120;
    return new Promise(р => requestAnimationFrame(() => р(Math.abs(document.querySelector("#т-таблиця thead th").getBoundingClientRect().top - к.getBoundingClientRect().top)))); });
  перевірити(заголовок < 3, "заголовок таблиці закріплений у прокрутці");

  // Фокус видно на кнопці.
  await с.focus("#т-діалог");
  await с.keyboard.press("Shift+Tab");
  await с.keyboard.press("Tab");
  перевірити(await с.evaluate(() => { const с_ = getComputedStyle(document.activeElement); return с_.outlineStyle !== "none" || с_.boxShadow !== "none"; }), "фокус клавіатури видно");

  // Робочий простір: перемикач у рядку контексту.
  await с.goto(АДРЕСА + "/#" + е("Агроінвест") + "/" + е("поля"), { waitUntil: "load" });
  await с.waitForTimeout(2500);
  const рядок = await с.evaluate(() => ({кнопка: !!document.querySelector("#контекст [data-режим-перевірки]"),
    службове: getComputedStyle(document.querySelector("#контекст .лише-перевірка")).display}));
  перевірити(рядок.кнопка && рядок.службове === "none", "рядок контексту: «Режим перевірки» є, службове сховане");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки[0] : ""));
  await б.close();
  console.log(погано ? `компоненти: ПРОВАЛЕНО ${погано}` : "компоненти: усе тримає");
  process.exit(погано ? 1 : 0);
})();
