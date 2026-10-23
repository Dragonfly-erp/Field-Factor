// Браузерна перевірка «Дані господарства» (К7), «Історична погода · CSV» (К6), «Історія полів та операцій»
// «Приймання аналізів ґрунту» (К8) і «Аналітика господарства» (К10). Лише читає:
//   п'ять вкладок (Огляд · Прийом · Якість · Історія змін · Розрахунки) відкриваються з адреси й кліком;
//   Огляд — дев'ять напрямів; «Вибрати тип даних» — способи внесення; Якість — рядок на кожне поле,
//   клік — що заважає аналізу; Розрахунки — стан і журнал (переїхали з «Налаштувань»);
//   стара адреса «Налаштування#перерахунок» веде в «Дані → Розрахунки»;
//   погода CSV — п'ять кроків, перший крок з вибором файлу (файл не надсилається);
//   на 1440 і 1920 px — без горизонтальної прокрутки й помилок сторінки.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_data_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку даних не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + encodeURIComponent("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  const г = (картотека.господарства || []).slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length)[0];
  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const готово = с => с.waitForFunction(() => { const м = document.getElementById("дані-07");
    return м && !/читаю/.test(м.innerText.slice(0, 40)); }, null, { timeout: 60000 });
  for (const [ш, в] of [[1920, 1200], [1440, 900]]) {
    const с = await б.newPage({ viewport: { width: ш, height: в } });
    const помилки = [];
    с.on("pageerror", e => помилки.push(String(e)));
    await с.addInitScript(г_ => localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})), г);
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("дані"), { waitUntil: "load" });
    await готово(с);
    перевірити(await с.$$eval("#напрями-07 tr[data-адреса]", р => р.length) === 9, `${ш}: огляд — дев'ять напрямів`);
    await с.click("#тип-07");
    перевірити(await с.$$eval("dialog.а-діалог [data-адреса]", р => р.length) >= 6, `${ш}: «Вибрати тип даних» — способи внесення`);
    await с.click("#тип-закрити");
    for (const [вкладка, селектор, що] of [["прийом", "#файл-07", "прийом — способи внесення"],
      ["якість", "#якість-07 tr[data-поле]", "якість — рядки полів"], ["історія", "h2.а-заг", "історія змін"],
      ["розрахунки", "#перерахувати-07, #дані-07 .а-порожньо", "розрахунки — перерахунок або пояснення, чому його ще немає"]]) {
      await с.click(`.а-вкладки [data-вкладка="${вкладка}"]`);
      await готово(с);
      await с.waitForSelector(селектор, { timeout: 30000 });
      перевірити(decodeURIComponent(await с.evaluate(() => location.hash)).endsWith("/дані/" + вкладка), `${ш}: ${що} · адреса з вкладкою`);
    }
    await с.click(`.а-вкладки [data-вкладка="якість"]`);
    await готово(с);
    перевірити(await с.$$eval("#якість-07 tr[data-поле]", р => р.length) === (г.поля || []).length, `${ш}: якість — рядок на кожне поле`);
    const друге = await с.$$eval("#якість-07 tr[data-поле]", р => р[1] && р[1].dataset.поле);
    if (друге) {
      await с.click(`#якість-07 tr[data-поле="${друге}"]`);
      перевірити(await с.$eval("#поле-07 .а-назва", е => е.textContent.trim().length > 0), `${ш}: якість — картка вибраного поля`);
    }
    перевірити(await с.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${ш}: без прокрутки вбік`);
    // Історія полів та операцій (К8, екран 09): три вкладки з адреси.
    for (const [вкладка, селектор] of [["сезони", "#рік-09"], ["операції", "#операції-09"], ["прийом", "#файл-09"]]) {
      await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("історія") + "/" + encodeURIComponent(вкладка), { waitUntil: "load" });
      const є = await с.waitForSelector(селектор + ", #історія-09 .а-порожньо:not(:empty)", { timeout: 60000 }).then(() => true).catch(() => false);
      перевірити(є, `${ш}: історія — ${вкладка}`);
    }
    перевірити(await с.$$eval("ol.пк-кроки li", р => р.length) === 5, `${ш}: прийом історії — п'ять кроків`);
    // Приймання аналізів ґрунту (К8, екран 10): перший крок.
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("ґрунт"), { waitUntil: "load" });
    await с.waitForSelector("#протокол-10", { timeout: 30000 });
    перевірити(await с.$$eval("ol.пк-кроки li", р => р.length) === 5, `${ш}: ґрунт — п'ять кроків, вибір протоколу й зон`);
    перевірити(await с.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${ш}: ґрунт без прокрутки вбік`);
    // Протокол одного поля — другий спосіб того самого прийому (доробка 9).
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("ґрунт") + "/" + encodeURIComponent("одне"), { waitUntil: "load" });
    const одне = await с.waitForSelector("#поле-одне-10", { timeout: 30000 }).then(() => true).catch(() => false);
    перевірити(одне && await с.$$eval("ol.пк-кроки li", р => р.length) === 5, `${ш}: ґрунт — протокол одного поля, п'ять кроків`);
    // Аналітика господарства (К10, екрани 13–15): п'ять вкладок з адреси.
    for (const [вкладка, селектор] of [["огляд", ".ан-напрям"], ["результати", "#результати-13"], ["фактор", "#фактор-14"],
      ["економіка", "#бюджети-15, #аналітика-13 .а-порожньо"], ["дослідити", ".ан-питання"]]) {
      await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("аналітика") + (вкладка === "огляд" ? "" : "/" + encodeURIComponent(вкладка)), { waitUntil: "load" });
      const є = await с.waitForSelector(селектор, { timeout: 90000 }).then(() => true).catch(() => false);
      перевірити(є, `${ш}: аналітика — ${вкладка}`);
    }
    // Звіти господарства (К11, екрани 16): чотири вкладки з адреси.
    for (const [вкладка, селектор] of [["випуск", ".зв-назва, #звіти-16 .а-порожньо"], ["кандидат", "#зібрати-16, #звіти-16 .а-порожньо"],
      ["архів", "#випуски-16, #звіти-16 .а-порожньо"], ["матеріали", "#звіти-16 table.а-таблиця, #звіти-16 .а-порожньо"]]) {
      await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("звіти") + (вкладка === "випуск" ? "" : "/" + encodeURIComponent(вкладка)), { waitUntil: "load" });
      const є = await с.waitForSelector(селектор, { timeout: 60000 }).then(() => true).catch(() => false);
      перевірити(є, `${ш}: звіти — ${вкладка}`);
    }
    // Планування сезону (К12, екран 17): чотири вкладки з адреси.
    for (const [вкладка, селектор] of [["ротація", "#ротація-17"], ["варіанти", ".пл-варіант, #зберегти-17"],
      ["порівняння", "#порівняння-17, #планування-17 .а-порожньо"], ["бюджет", "#планування-17 .а-порожньо"]]) {
      await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("планування") + (вкладка === "ротація" ? "" : "/" + encodeURIComponent(вкладка)), { waitUntil: "load" });
      const є = await с.waitForSelector(селектор, { timeout: 60000 }).then(() => true).catch(() => false);
      перевірити(є, `${ш}: планування — ${вкладка}`);
    }
    // Професійні інструменти (К12, екран 18): картки, вибір контексту, недоступне не активне.
    await с.goto(АДРЕСА + "/" + encodeURIComponent("інструменти"), { waitUntil: "load" });
    await с.waitForSelector(".ін-картка", { timeout: 15000 });
    перевірити(await с.$$eval(".ін-картка", к => к.length) === 6, `${ш}: інструменти — шість карток`);
    перевірити(await с.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${ш}: інструменти без прокрутки вбік`);
    await с.click("[data-інструмент='відбір']");
    await с.waitForSelector("#інструменти-18 tr.вибраний", { timeout: 10000 });
    перевірити(await с.$eval("#відкрити-18", к => к.disabled), `${ш}: інструмент без поля не запускається`);
    // Стара адреса перерахунку.
    await с.goto(АДРЕСА + "/" + encodeURIComponent("налаштування") + "#" + encodeURIComponent("перерахунок"), { waitUntil: "load" });
    await с.waitForFunction(() => decodeURIComponent(location.hash).includes("/дані/розрахунки"), null, { timeout: 15000 }).catch(() => {});
    перевірити(decodeURIComponent(await с.evaluate(() => location.hash)).includes("/дані/розрахунки"), `${ш}: «Налаштування#перерахунок» → Дані · Розрахунки`);
    // Погода CSV: перший крок.
    await с.goto(АДРЕСА + "/" + encodeURIComponent("погода-csv") + "?" + encodeURIComponent("господарство") + "=" + encodeURIComponent(г.ключ), { waitUntil: "load" });
    await с.waitForSelector("#файл", { timeout: 15000 });
    перевірити(await с.$$eval("#кроки li", р => р.length) === 5, `${ш}: погода CSV — п'ять кроків`);
    перевірити(await с.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${ш}: погода CSV без прокрутки вбік`);
    перевірити(помилки.length === 0, `${ш}: без помилок сторінки ${помилки.slice(0, 2).join(" | ")}`);
    await с.close();
  }
  await б.close();
  console.log(погано ? "дані: ПРОВАЛЕНО " + погано : "дані: усе тримає");
  process.exit(погано ? 1 : 0);
})();
