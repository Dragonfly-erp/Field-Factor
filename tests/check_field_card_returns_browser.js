// Браузерна перевірка картки поля, повернень і щільності реєстру (контракт 25.10, Е1.6; вигляд З1 — c05, c06).
// Лише читає:
//   - реєстр полів: усі поля господарства; на 1440×900 у «Карта + реєстр» видно щонайменше 9 повних рядків;
//   - картка поля: п'ять вкладок (DEC-080); старі адреси «Справи», «План», «Операції», «Результати» ведуть
//     на вкладку, куди переїхав їхній зміст; кнопка «Перейти до планування»;
//   - окрема сторінка, відкрита з `returnTo`, має «← Повернутися» лише всередину програми;
//   - старі адреси картки (поле/ключ/вкладка/рік) відкривають ту саму вкладку й сезон.
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_field_card_returns_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку картки поля не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let звіти;
  try { звіти = await (await fetch(АДРЕСА + "/api/" + е("звіти"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const к = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json();
  const з_звітом = ((звіти && звіти.господарства) || []).find(х => (х.звіти || []).length);
  const г = (к.господарства || []).find(х => з_звітом && х.ключ === з_звітом.ключ) || (к.господарства || []).sort((а, б) => б.поля.length - а.поля.length)[0];
  const справи = (await (await fetch(АДРЕСА + "/api/" + е("справи") + "?" + е("господарство") + "=" + е(г.ключ))).json()).справи || [];
  const справа = справи.find(с => (с.поля || []).length && с.стан !== "завершено");
  const поле = справа ? справа.поля[0] : г.поля[0].ключ;
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const чекати = мс => с.waitForTimeout(мс);
  const хеш = () => с.evaluate(() => decodeURIComponent(location.hash));
  const Г = е(г.ключ);

  // Реєстр: усі поля й щільність.
  await с.goto(АДРЕСА + "/#" + Г + "/" + е("поля"), { waitUntil: "load" });
  await с.waitForFunction(() => document.querySelectorAll("#реєстр-05 tbody tr").length > 0, null, { timeout: 60000 }).catch(() => {});
  await чекати(800);
  const реєстр = await с.evaluate(() => {
    const рядки = [...document.querySelectorAll("#реєстр-05 tbody tr")];
    return {усього: рядки.length, видно: рядки.filter(р => { const п = р.getBoundingClientRect(); return п.top >= 0 && п.bottom <= innerHeight; }).length};
  });
  перевірити(реєстр.усього === г.поля.length, `реєстр: усі ${г.поля.length} полів`);
  перевірити(реєстр.видно >= 9, `1440×900, «Карта + реєстр»: видно ${реєстр.видно} повних рядків (треба ≥ 9)`);

  // Картка поля: п'ять вкладок за макетом 28.10 (DEC-080); «Справи» й «План» — поза карткою, на Планування — кнопка.
  await с.goto(АДРЕСА + "/#" + Г + "/" + е("поле") + "/" + е(поле), { waitUntil: "load" });
  await чекати(2000);
  const вкладки = await с.$$eval(".а-вкладки button", к => к.map(х => х.textContent.trim()));
  перевірити(вкладки.join("|") === "Паспорт|Історія|Ґрунт|Погода|Шари", "картка поля: " + вкладки.join(" · "));
  перевірити(!!(await с.$('a[href*="' + е("планування") + '"]')), "картка поля: кнопка «Перейти до планування»");
  // Старі адреси прибраних вкладок ведуть туди, куди переїхав зміст.
  for (const [стара, нова] of [["справи", "Паспорт"], ["план", "Паспорт"], ["операції", "Історія"], ["результати", "Історія"]]) {
    await с.goto(АДРЕСА + "/#" + Г + "/" + е("поле") + "/" + е(поле) + "/" + е(стара), { waitUntil: "load" });
    await с.waitForSelector(".а-вкладки button.є", { timeout: 20000 }).catch(() => null);
    перевірити(await с.$eval(".а-вкладки button.є", х => х.textContent.trim()).catch(() => "") === нова, `стара адреса «${стара}» відкриває «${нова}»`);
  }

  // Окрема сторінка з поверненням: лише всередину програми.
  const назад = "#" + г.ключ + "/" + "поле" + "/" + поле;
  await с.goto(АДРЕСА + "/" + е("погода") + "?" + е("господарство") + "=" + Г + "&returnTo=" + е(назад), { waitUntil: "load" });
  await чекати(1500);
  перевірити(!!(await с.$("#ff-повернення button")), "окрема сторінка з поверненням: «← Повернутися»");
  await с.click("#ff-повернення button");
  await чекати(2500);
  перевірити((await хеш()).startsWith("#" + г.ключ + "/поле/" + поле), "повернення з окремої сторінки — у картку поля");
  await с.goto(АДРЕСА + "/" + е("погода") + "?" + е("господарство") + "=" + Г + "&returnTo=" + е("https://зло.приклад/"), { waitUntil: "load" });
  await чекати(1000);
  перевірити(!(await с.$("#ff-повернення")), "зовнішнє повернення не показується");

  // Стара адреса картки: поле/ключ/вкладка/рік.
  await с.goto(АДРЕСА + "/#" + Г + "/" + е("поле") + "/" + е(поле) + "/" + е("історія") + "/2025", { waitUntil: "load" });
  await с.waitForSelector(".а-вкладки button.є", { timeout: 20000 }).catch(() => null);
  перевірити(await с.$eval(".а-вкладки button.є", х => х.textContent.trim()).catch(() => "") === "Історія" && (await хеш()).includes("/2025"), "стара адреса картки: та сама вкладка й сезон");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки[0] : ""));
  await б.close();
  console.log(погано ? `картка поля: ПРОВАЛЕНО ${погано}` : "картка поля: усе тримає");
  process.exit(погано ? 1 : 0);
})();
