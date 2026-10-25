// Браузерна перевірка робочої черги (контракт 25.10, Е1.4; вигляд З1 — new-queue, new-case, new-week):
//   - одна причина — одна справа: у черзі немає двох рядків однієї справи;
//   - фільтри живуть в адресі й переживають оновлення сторінки;
//   - справа відкривається з черги з поверненням; чотири кроки; контекст справи;
//   - очікування без відповідального й підстави та завершення без результату не приймаються;
//   - строк із підставою ставить справу в «Мій тиждень»; результат при живій причині лишає залишок.
// Записи робить лише в тестовому господарстві «ДЕМО» (його справа повертається без строку);
// справ інших господарств перевірка не змінює. Потрібні: програма на 8756, Playwright, Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_queue_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку черги не виконано");
  process.exit(0);
}
const fs = require("fs");
const path = require("path");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ДЕМО = process.env.FF_DEMO_FARM || "ДЕМО_тестові_дані";
const е = encodeURIComponent;
const {дні_тижня} = require(path.join(__dirname, "..", "app", "web", "черга.js"));

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let демо;
  try { демо = await (await fetch(АДРЕСА + "/api/" + е("справи") + "?" + е("господарство") + "=" + е(ДЕМО))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  if (!демо.справи || !демо.справи.length) { console.log("NOT RUN: у тестовому господарстві немає справ"); process.exit(0); }
  const справа = демо.справи[0];
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const чекати = мс => с.waitForTimeout(мс);
  const хеш = () => с.evaluate(() => decodeURIComponent(location.hash));
  const дочитати = () => с.waitForFunction(() => !/читаю/i.test(document.getElementById("підсумок-черги")?.textContent || "читаю"), null, { timeout: 120000 }).catch(() => {});

  // 1. Черга: одна справа на причину.
  await с.goto(АДРЕСА + "/#/" + е("справи"), { waitUntil: "load" });
  await дочитати();
  await чекати(500);
  const рядки = await с.$$eval("#справи-черги tr[data-рядок]", р => р.map(х => х.dataset.рядок));
  перевірити(рядки.length > 0 && new Set(рядки).size === рядки.length, `черга: ${рядки.length} справ, жодного дубля`);
  перевірити(await с.$eval(".ff-загальна .ff-пункт.є span", х => х.textContent) === "Робоча черга", "активний пункт — «Робоча черга»");

  // 2. Фільтри в адресі.
  await с.selectOption("#ф-вид", "Питання господарству");
  await чекати(300);
  const види = await с.$$eval("#справи-черги tr[data-рядок] td:nth-child(2)", т => [...new Set(т.map(х => х.textContent.trim()))]);
  const вид_адреси = await с.evaluate(() => new URLSearchParams(new URLSearchParams(location.hash.split("?")[1] || "").get("filter") || "").get("вид"));
  перевірити(види.length === 1 && види[0] === "Питання господарству" && вид_адреси === "Питання господарству", "фільтр виду звужує чергу й пишеться в адресу");
  await с.reload({ waitUntil: "load" });
  await дочитати();
  перевірити(await с.$eval("#ф-вид", х => х.value) === "Питання господарству", "фільтр переживає оновлення сторінки");
  await с.selectOption("#ф-вид", "");
  await с.selectOption("#ф-г", ДЕМО);
  await чекати(300);

  // 3. Справа з черги: повернення, чотири кроки, контекст.
  await с.click(`#справи-черги tr[data-рядок="${справа.ід}"] a`);
  await чекати(1500);
  перевірити((await хеш()).startsWith("#" + ДЕМО + "/справа/" + справа.ід) && !!(await с.$("#к-повернутися")), "справа відкрилась з поверненням до черги");
  перевірити((await с.$$eval(".а-вкладки button", к => к.map(х => х.textContent.trim()))).join("|") === "1. Підстава|2. Дія|3. Перевірка|4. Результат", "чотири кроки справи");
  перевірити(/Полів/.test(await с.$eval(".а-справа aside", х => х.textContent)), "контекст справи праворуч");

  // 4. Сервер не приймає очікування без підстави й завершення без результату.
  const post = зміни => с.evaluate(async ([г, ід, з]) => (await fetch("/api/" + encodeURIComponent("справа"), {method: "POST",
    headers: {"Content-Type": "application/json"}, body: JSON.stringify({господарство: г, ід, зміни: з})})).json(), [ДЕМО, справа.ід, зміни]);
  const в1 = await post({стан: "чекаю", відповідальний: "агроном"});
  const в2 = await post({стан: "завершено"});
  перевірити(в1.гаразд === false && /підстави/.test(в1.помилка) && в2.гаразд === false && /результату/.test(в2.помилка),
    "очікування без підстави й завершення без результату відхилено з причиною");

  // 5. Строк із підставою — справа в «Мій тиждень» у свій день.
  const понеділок = дні_тижня()[0];
  const дата = понеділок.getFullYear() + "-" + String(понеділок.getMonth() + 1).padStart(2, "0") + "-" + String(понеділок.getDate()).padStart(2, "0");
  await с.click('.а-вкладки [data-вкладка="дія"]');
  await чекати(500);
  await с.click("[data-строк]");
  await с.fill('dialog.а-діалог input[name="строк"]', дата);
  await с.fill('dialog.а-діалог input[name="підстава"]', "перевірка програми");
  await с.click('dialog.а-діалог button[type="submit"]');
  await чекати(1500);
  перевірити(new RegExp(дата.split("-").reverse().join("\\.")).test(await с.$eval(".а-справа aside", х => х.textContent)), "строк записано й видно в контексті справи");
  await с.goto(АДРЕСА + "/#/" + е("тиждень"), { waitUntil: "load" });
  await с.waitForFunction(() => !/Читаю/.test(document.getElementById("дні-тижня")?.textContent || "Читаю"), null, { timeout: 120000 }).catch(() => {});
  перевірити(!!(await с.$(`#дні-тижня [data-день="${дата}"] [data-справа="${справа.ід}"]`)), "справа з'явилась у «Моєму тижні» в понеділок");

  // 6. Результат при живій причині — залишок не губиться.
  await с.goto(АДРЕСА + "/#" + е(ДЕМО) + "/" + е("справа") + "/" + е(справа.ід) + "?tab=" + е("результат"), { waitUntil: "load" });
  await чекати(1500);
  await с.click("[data-результат]");
  await с.fill('dialog.а-діалог textarea[name="результат"]', "перевірка програми: результат записано");
  await с.click('dialog.а-діалог button[type="submit"]');
  await чекати(1500);
  const після = await (await fetch(АДРЕСА + "/api/" + е("справи") + "?" + е("господарство") + "=" + е(ДЕМО))).json();
  const с_ = після.справи.find(х => х.ід === справа.ід);
  перевірити(с_ && (с_.полів ? с_.залишок === с_.полів && /залишок/.test(с_.стан_підпис) : с_.стан === "завершено"),
    "результат записано; причина жива — справа показує залишок, а не зникає: " + (с_ && с_.стан_підпис));

  // Тестове господарство повертається без строку — щоб «Мій тиждень» не ніс перевірочного запису.
  await post({строк: null});
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки[0] : ""));
  await б.close();
  console.log(погано ? `черга: ПРОВАЛЕНО ${погано}` : "черга: усе тримає");
  process.exit(погано ? 1 : 0);
})();
