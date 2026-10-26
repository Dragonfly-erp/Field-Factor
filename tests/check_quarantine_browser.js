// Браузерна перевірка карантину довідників (контракт 25.10, Е2.3; вигляд З2 «Карантин · розбір за причиною»).
// Лише читає й показує «було → стане» — нічого не фіксує в базі:
//   - карантин має картки груп із лічбами; групи З2 на місці; примітка про перетин груп;
//   - група відкривається повним списком; пошук у групі звужує список;
//   - розбір запису має пряму адресу; крок «було → стане» нічого не записує (версія та сама);
//   - «Назад» повертає в ту саму групу; пара майже-дублів порівнюється без злиття;
//   - механічні виправлення — лише перегляд пробілів до «Застосувати».
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_quarantine_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку карантину не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;
const ГРУПИ_З2 = ["Службова фраза", "Порожній склад", "Концентрація в «класі»", "Нерозв'язані посилання складу",
  "Майже-дублі · Препарати", "Точний дубль за правилом назва + виробник", "Майже-дублі · Сорти й гібриди",
  "Реєстрація без одиниці норми", "N, P₂O₅, K₂O усі невідомі", "ПДВ не названо джерелом"];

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

  await с.goto(АДРЕСА + "/" + е("довідники") + "#" + е("карантин"), { waitUntil: "networkidle" });
  await с.waitForSelector("#карантин-таблиця tbody tr", { timeout: 60000 }).catch(() => {});
  const картки = await с.$$eval(".кар-картка", к => к.map(х => ({ число: х.querySelector("strong").textContent.trim(), назва: х.querySelector("span").textContent.trim() })));
  перевірити(ГРУПИ_З2.every(н => картки.some(к => к.назва === н)), "групи З2 на місці: " + картки.map(к => к.назва + " " + к.число).join(" · "));
  перевірити(картки.every(к => /^\d[\d\s]*$/.test(к.число)), "у кожної групи — лічба");
  const примітка = await с.textContent(".кар-примітка").catch(() => "");
  перевірити(/Групи перетинаються/.test(примітка), "примітка: групи перетинаються, суми не складаються");
  const вкладка = await с.$$eval(".дов-вкладки button.є", х => х.map(у => у.textContent.trim()));
  перевірити(вкладка.includes("Карантин"), "вкладка «Карантин» обрана");

  // Група: повний список і пошук.
  await с.click(".кар-картка:nth-child(2)");
  await с.waitForFunction(() => /Порожній склад/.test((document.querySelector(".кар-панель h3") || {}).textContent || "")
    && document.querySelectorAll("#карантин-таблиця tbody tr").length > 50, null, { timeout: 30000 }).catch(() => {});
  const усього = await с.$$eval("#карантин-таблиця tbody tr", р => р.length);
  const лічба = Number((картки.find(к => к.назва === "Порожній склад") || {}).число.replace(/\s/g, ""));
  перевірити(усього === лічба, "група «Порожній склад» — увесь обсяг у списку: " + усього + " з " + лічба);
  await с.fill("#пошук-групи", "Дестрой");
  await с.waitForFunction(() => document.querySelectorAll("#карантин-таблиця tbody tr").length < 10, null, { timeout: 30000 }).catch(() => {});
  const знайдено = await с.$$eval("#карантин-таблиця tbody tr td:first-child", к => к.map(х => х.textContent.trim()));
  перевірити(знайдено.length > 0 && знайдено.every(х => /дестрой/i.test(х)), "пошук у групі: " + знайдено.join(", "));

  // Розбір: адреса, «було → стане» без запису, «Назад».
  await с.click("#карантин-таблиця tbody tr:first-child .btn");
  await с.waitForSelector("#форма-розбору", { timeout: 30000 }).catch(() => {});
  const адреса = decodeURIComponent(await с.evaluate(() => location.hash));
  перевірити(/^#розбір\/препарати\/[^/]+\/порожній_склад$/.test(адреса), "розбір має пряму адресу: " + адреса);
  const ід = адреса.split("/")[2];
  const версія_до = (await (await fetch(АДРЕСА + "/api/" + е("знання-запис") + "?" + new URLSearchParams({ довідник: "препарати", ід }))).json()).запис.версія;
  перевірити(await с.isVisible("text=Було · оригінал збережеться"), "крок 1: «Було · оригінал збережеться»");
  await с.fill('#форма-розбору [name="стане"]', '[{"речовина": "імідаклоприд", "концентрація": "250 г/л"}]');
  await с.click("text=Далі: було → стане");
  await с.waitForSelector("text=Було → стане · без запису в програму", { timeout: 15000 }).catch(() => {});
  const без_підстави = await с.textContent(".form-errors").catch(() => "");
  перевірити(/підстава/.test(без_підстави || ""), "без підстави далі не пускає: " + (без_підстави || "—").trim());
  await с.fill('#форма-розбору [name="підстава"]', "перевірка вигляду");
  await с.click("text=Далі: було → стане");
  await с.waitForSelector("text=Було → стане · без запису в програму", { timeout: 15000 }).catch(() => {});
  const крок2 = await с.evaluate(() => document.querySelector(".кар").innerText);
  перевірити(/Склад/.test(крок2) && /Нова версія не змінить старих знімків/.test(крок2), "крок 2: було → стане й попередження");
  const версія_після = (await (await fetch(АДРЕСА + "/api/" + е("знання-запис") + "?" + new URLSearchParams({ довідник: "препарати", ід }))).json()).запис.версія;
  перевірити(версія_до === версія_після, "«було → стане» нічого не записало: версія " + версія_після);
  await с.goBack();
  await с.waitForFunction(() => /карантин/.test(decodeURIComponent(location.hash)) && document.querySelector("#карантин-таблиця"), null, { timeout: 15000 }).catch(() => {});
  перевірити(/Порожній склад/.test(await с.textContent(".кар-панель h3").catch(() => "")), "«Назад» повертає в ту саму групу");

  // Пара майже-дублів.
  await с.click(".кар-картка:nth-child(5)");
  await с.waitForFunction(() => /Пара/.test((document.querySelector("#карантин-таблиця thead") || {}).textContent || ""), null, { timeout: 30000 }).catch(() => {});
  await с.click("#карантин-таблиця tbody tr:first-child .btn");
  await с.waitForSelector(".кар-пара", { timeout: 30000 }).catch(() => {});
  const пара = await с.evaluate(() => (document.querySelector(".drawer") || {}).innerText || "");
  перевірити(/Схожість — не тотожність/.test(пара) && /Автоматичного злиття немає/.test(пара) && /Різні записи/.test(пара), "пара: порівняння без злиття");
  await с.keyboard.press("Escape");

  // Механічні виправлення — лише перегляд.
  await с.click("text=Механічні виправлення · перегляд");
  await с.waitForFunction(() => /Знайдено|немає/.test((document.querySelector(".drawer-body") || {}).textContent || ""), null, { timeout: 60000 }).catch(() => {});
  const мех = await с.evaluate(() => (document.querySelector(".drawer-body") || {}).innerText || "");
  перевірити(/Зміст не змінюється|механічно змінювати нічого/.test(мех), "механічні: перегляд «було → стане» до застосування");
  await с.keyboard.press("Escape");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("карантин: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
