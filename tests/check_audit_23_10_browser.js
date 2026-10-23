// Сценарії аудитів 23.10.2026 у браузері (етап 4: переходи й надійність). Лише читає:
//   A06 — вкладка й сезон картки поля лишаються після оновлення сторінки й «Назад»;
//   R12 — стара адреса протоколу ґрунту відкриває форму з тим самим полем;
//   A01 — карта ґрунтів іншого господарства не показує полів господарства звіту;
//   A07 — карта заповнює контейнер у чотирьох станах лівих панелей;
//   A13 — вікно «Що приймаємо?» проходиться клавіатурою, фокус повертається.
// Результат кожного сценарію — PASSED або FAILED; NOT RUN — лише коли немає браузера чи програми,
// і з FF_BROWSER_REQUIRED=1 це провал (пропуск не рахується прийманням).
// Запуск: NODE_PATH=<playwright/node_modules> node tests/check_audit_23_10_browser.js
const ОБОВ = process.env.FF_BROWSER_REQUIRED === "1";
const не_запущено = (чому) => { console.log("NOT RUN: " + чому); process.exit(ОБОВ ? 1 : 0); };
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) { не_запущено("Playwright не знайдено (NODE_PATH)"); }
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) не_запущено("немає Chrome (" + CHROME + ")");
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json(); } catch (_) { не_запущено("програма на " + АДРЕСА + " не відповідає"); }
  const усі = (картотека.господарства || []).slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length);
  let г = null, інше = null;
  for (const х of усі) {
    const з = await (await fetch(АДРЕСА + "/api/" + е("звіти-господарства") + "?" + е("господарство") + "=" + е(х.ключ))).json().catch(() => ({}));
    if (з.є && !г) г = х; else if (!з.є && !інше && (х.поля || []).length) інше = х;
  }
  if (!г) не_запущено("немає господарства з показаним звітом");
  const поле = (г.поля || []).map(п => п.ключ).sort()[0];
  const браузер = await chromium.launch({ executablePath: CHROME });
  const стор = await браузер.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  стор.on("pageerror", п => помилки.push(String(п)));
  const підсумок = [];
  const сценарій = async (назва, тіло) => {
    try { await тіло(); підсумок.push(["PASSED", назва]); }
    catch (п) { підсумок.push(["FAILED", назва + " — " + (п && п.message || п)]); }
  };
  const чекати = мс => new Promise(р => setTimeout(р, мс));
  const так = (умова, що) => { if (!умова) throw new Error(що); };

  await сценарій("A06 · вкладка й сезон картки поля після оновлення й «Назад»", async () => {
    await стор.goto(АДРЕСА + "/#" + е(г.ключ) + "/" + е("поле") + "/" + е(поле), { waitUntil: "networkidle" });
    await стор.click('.а-вкладки [data-вкладка="результати"]');
    await чекати(600);
    так(decodeURIComponent(await стор.evaluate(() => location.hash)).includes("/результати"), "адреса не несе вкладку");
    await стор.reload({ waitUntil: "networkidle" });
    await чекати(600);
    const вкладка = await стор.evaluate(() => (document.querySelector('.а-вкладки [aria-selected="true"], .а-вкладки .є') || {}).dataset?.вкладка);
    так(вкладка === "результати", "після оновлення відкрилась інша вкладка: " + вкладка);
    await стор.goto(АДРЕСА + "/#" + е(г.ключ) + "/" + е("поля"), { waitUntil: "networkidle" });
    await стор.goBack({ waitUntil: "networkidle" });
    await чекати(600);
    так(decodeURIComponent(await стор.evaluate(() => location.hash)).includes("/результати"), "«Назад» загубив вкладку");
  });

  await сценарій("R12 · стара адреса протоколу ґрунту несе поле", async () => {
    await стор.goto(АДРЕСА + "/" + е("аналізи") + "?" + е("господарство") + "=" + е(г.ключ) + "&" + е("поле") + "=" + е(поле), { waitUntil: "networkidle" });
    await стор.waitForSelector("#поле-одне-10", { timeout: 15000 });
    так(await стор.$eval("#поле-одне-10", в => в.value) === поле, "поле не вибране");
    await стор.goto(АДРЕСА + "/" + е("аналізи") + "?" + е("господарство") + "=" + е(г.ключ) + "&" + е("поле") + "=" + е("немає-такого"), { waitUntil: "networkidle" });
    await стор.waitForSelector("#поле-одне-10", { timeout: 15000 });
    так(await стор.$eval("#поле-одне-10", в => в.value) === "", "чуже поле обрано навмання");
    так((await стор.$eval("#помилка-10", в => в.textContent)).includes("немає"), "немає пояснення про відсутнє поле");
  });

  if (інше) await сценарій("A01 · карта ґрунтів іншого господарства без полів господарства звіту", async () => {
    const д = await (await fetch(АДРЕСА + "/api/" + е("карта-ґрунту") + "?" + е("господарство") + "=" + е(інше.ключ))).json();
    так(!д.є && !(д.поля || []).length && (д.господарство || {}).ключ === інше.ключ, "API віддав чужий атлас");
    await стор.goto(АДРЕСА + "/" + е("карта-ґрунту") + "?" + е("господарство") + "=" + е(інше.ключ), { waitUntil: "networkidle" });
    так((await стор.textContent("#карта")).includes("ще немає"), "сторінка не сказала, що карти ще немає");
  });

  await сценарій("A07 · карта заповнює контейнер у чотирьох станах панелей", async () => {
    await стор.goto(АДРЕСА + "/#" + е(г.ключ) + "/" + е("огляд"), { waitUntil: "networkidle" });
    await стор.waitForSelector("#карта-04 .leaflet-tile-loaded", { timeout: 20000 });
    // Порожня смуга — частина контейнера праворуч, яку не накривають завантажені плитки.
    const смуга = () => стор.evaluate(() => {
      const к = document.getElementById("карта-04"), к_ = к.getBoundingClientRect();
      const праві = [...к.querySelectorAll(".leaflet-tile-loaded")].map(т => т.getBoundingClientRect().right);
      return праві.length ? Math.max(0, Math.round(к_.right - Math.max(...праві))) : 999;
    });
    const згорнути = async (яку) => { await стор.click('button.ff-згорт[data-згорт="' + яку + '"]'); await чекати(900); };
    const стани = [];
    стани.push(["обидві розгорнуті", await смуга()]);
    const панелі = await стор.$$eval("button.ff-згорт", кн => кн.map(к => к.dataset.згорт));
    for (const яку of панелі) { await згорнути(яку); стани.push(["згорнуто: " + яку, await смуга()]); }
    if (панелі.length) { await згорнути(панелі[0]); стани.push(["розгорнуто: " + панелі[0], await смуга()]); }
    for (const п of панелі.slice(1)) await згорнути(п);
    const погані = стани.filter(([, с]) => с > 4);
    так(стани.length >= 3, "немає кнопок згортання панелей");
    так(!погані.length, "порожня смуга: " + погані.map(([н, с]) => н + " " + с + " px").join(", "));
  });

  await сценарій("A13 · вибір типу даних клавіатурою", async () => {
    await стор.goto(АДРЕСА + "/#" + е(г.ключ) + "/" + е("дані"), { waitUntil: "networkidle" });
    await стор.waitForSelector("#тип-07", { timeout: 15000 });
    await стор.focus("#тип-07");
    await стор.keyboard.press("Enter");
    await стор.waitForSelector("dialog[open] .а-спосіб-кн");
    так(await стор.evaluate(() => document.activeElement.classList.contains("а-спосіб-кн")), "фокус не у вікні");
    await стор.keyboard.press("Tab");
    так(await стор.evaluate(() => document.activeElement.classList.contains("а-спосіб-кн")), "Tab не переходить між варіантами");
    await стор.keyboard.press("Escape");
    await чекати(200);
    так(await стор.evaluate(() => !document.querySelector("dialog[open]") && document.activeElement.id === "тип-07"),
        "Escape не закрив вікно або фокус не повернувся");
  });

  await браузер.close();
  for (const [стан, назва] of підсумок) console.log(стан + "  " + назва);
  if (помилки.length) console.log("помилки сторінок: " + помилки.slice(0, 3).join(" | "));
  const впало = підсумок.filter(([с]) => с === "FAILED").length + (помилки.length ? 1 : 0);
  console.log("сценарії аудитів 23.10: " + (впало ? "ПРОВАЛЕНО " + впало : "усе тримає (" + підсумок.length + ")"));
  process.exit(впало ? 1 : 0);
})();
