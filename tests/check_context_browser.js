// Браузерна перевірка адреси й контексту (контракт 25.10, Е1.1). Лише читає програму:
//   - рядок контексту: господарство, історія, план, поле, фільтр;
//   - оновлення сторінки і скопійована адреса відкривають той самий екран, сезон, фільтр, поле й рядок;
//   - «Назад» і «Вперед» ходять між екранами; перехід між розділами несе сезони й поле;
//   - прокрутка реєстру відновлюється за ключем рядка;
//   - зіпсована адреса й невідомий параметр не обвалюють екран; «Повернутися» — лише всередину програми;
//   - рік плану — з контексту; екран звіту з кириличною назвою відкривається за посиланням.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_context_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку контексту не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const усі = (картотека.господарства || []).slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length);
  const г = усі[0], інше = усі.find(х => х.ключ !== г.ключ && (х.поля || []).length);
  const Г = е(г.ключ);
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  const чекати = мс => с.waitForTimeout(мс);
  const відкрити = async адреса => {
    await с.goto("about:blank");
    await с.goto(АДРЕСА + адреса, { waitUntil: "load", timeout: 90000 });
    await с.waitForFunction(() => !/читаю|завантажую/i.test((document.body.innerText || "").slice(0, 3000)), null, { timeout: 90000 }).catch(() => {});
    await чекати(1200);
  };
  const хеш = () => с.evaluate(() => decodeURIComponent(location.hash));
  const стан_реєстру = () => с.evaluate(() => ({
    пошук: (document.getElementById("пошук-05") || {}).value,
    сезон: (document.querySelector("#сезони-05 .є") || {}).textContent,
    вибране: (document.querySelector("#реєстр-05 tr.вибраний") || {dataset: {}}).dataset.поле,
    історія: (document.getElementById("к-історія") || {}).value,
    поле: (document.getElementById("к-поле") || {}).textContent || null}));

  // 1. Реєстр: фільтр, сезон, вибране поле — в адресі; оновлення сторінки — те саме.
  await відкрити("/#" + Г + "/" + е("поля"));
  // Усередині господарства — його назва без випадаючого списку (слово Власника 29.10.2026).
  перевірити(await с.$("#контекст .а-контекст-госп") && !(await с.$("#к-господарство")) && await с.$("#к-історія") && await с.$("#к-план"),
    "рядок контексту: назва господарства (без списку), історія, план");
  const роки = await с.$$eval("#к-історія option", о => о.map(х => х.value).filter(Boolean));
  const рік = роки[роки.length - 2] || роки[0];
  await с.fill("#пошук-05", "а");
  await с.click(`#сезони-05 [data-сезон="${рік}"]`);
  await чекати(500);
  const ключ = await с.$eval("#реєстр-05 tr[data-поле]:nth-child(3)", р => р.dataset.поле);
  await с.click(`#реєстр-05 tr[data-поле="${ключ}"]`);
  await чекати(400);
  const до = await стан_реєстру();
  перевірити((await хеш()).includes("filter=а") && (await хеш()).includes("history=" + рік) && (await хеш()).includes("field=" + ключ),
    "адреса несе фільтр, сезон і поле: " + (await хеш()).slice(0, 90));
  await с.reload({ waitUntil: "load" });
  await чекати(2500);
  const після = await стан_реєстру();
  перевірити(JSON.stringify(до) === JSON.stringify(після), "оновлення сторінки — той самий фільтр, сезон, вибране поле, рядок контексту");

  // 2. Скопійована адреса в новій вкладці — те саме.
  const копія = с.url();
  const с2 = await б.newPage({ viewport: { width: 1440, height: 900 } });
  await с2.goto(копія, { waitUntil: "load" });
  await с2.waitForTimeout(2500);
  const у_копії = await с2.evaluate(() => ({пошук: (document.getElementById("пошук-05") || {}).value,
    історія: (document.getElementById("к-історія") || {}).value}));
  перевірити(у_копії.пошук === до.пошук && у_копії.історія === до.історія, "скопійована адреса — той самий контекст");
  await с2.close();

  // 3. Прокрутка реєстру — за ключем рядка.
  await с.fill("#пошук-05", "");
  await чекати(500);
  const область = await с.evaluateHandle(() => { let к = document.querySelector("#реєстр-05 tr[data-поле]").parentElement;
    while (к && !(к.scrollHeight > к.clientHeight + 1 && /(auto|scroll)/.test(getComputedStyle(к).overflowY))) к = к.parentElement; return к; });
  await область.evaluate(к => { к.scrollTop = 0; к.scrollTop = 900; });
  await чекати(900);
  const якір = await с.evaluate(() => new URLSearchParams(location.hash.split("?")[1] || "").get("row"));
  перевірити(!!якір, "прокрутка записала якір-рядок: " + якір);
  await с.reload({ waitUntil: "load" });
  await чекати(3500);
  const видно = await с.evaluate(к => { const р = document.querySelector(`[data-поле="${CSS.escape(к)}"]`); if (!р) return null;
    let о = р.parentElement; while (о && !(о.scrollHeight > о.clientHeight + 1 && /(auto|scroll)/.test(getComputedStyle(о).overflowY))) о = о.parentElement;
    const в = р.getBoundingClientRect(), з = о.getBoundingClientRect(); return в.top >= з.top - 2 && в.bottom <= з.bottom + 2 && о.scrollTop > 0; }, якір);
  перевірити(видно === true, "після оновлення рядок-якір знову на місці");

  // 4. Перехід між розділами несе сезони й поле; «Назад» і «Вперед».
  await с.click('nav a[href*="/аналітика"]');
  await чекати(1500);
  const в_аналітиці = await хеш();
  перевірити(в_аналітиці.includes("/аналітика") && в_аналітиці.includes("history=" + рік), "перехід у «Аналітику» несе сезон: " + в_аналітиці.slice(0, 80));
  await с.goBack();
  await чекати(2000);
  перевірити((await хеш()).includes("/поля"), "«Назад» — знову реєстр полів");
  await с.goForward();
  await чекати(2000);
  перевірити((await хеш()).includes("/аналітика"), "«Вперед» — знову аналітика");

  // 5. Зіпсована адреса й невідомий параметр — екран живий; «Повернутися» — лише всередину.
  помилки.length = 0;
  await відкрити("/#" + Г + "/" + е("поля") + "?filter=%E0%A4%A&utm_source=x&returnTo=" + е("https://зло.приклад/"));
  перевірити(!помилки.length && await с.$("#реєстр-05") && !(await с.$("#к-повернутися")), "зіпсована «%», невідомий параметр і зовнішнє повернення не обвалюють і не діють");
  // Що з адреси не застосовано — пояснено, а не підмінено мовчки (З1).
  await відкрити("/#" + Г + "/" + е("поля") + "?field=" + е("чуже-поле") + "&history=1999&row=" + е("немає-такого-рядка"));
  await чекати(9500);
  const увага = await с.$eval(".а-контекст-увага", х => х.textContent).catch(() => "");
  перевірити(/не належить/.test(увага) && /1999/.test(увага) && /не знайдено/.test(увага) && !(await хеш()).includes("history="),
    "чуже поле, неіснуючий сезон і зниклий рядок — пояснено: " + увага.slice(0, 120));
  await відкрити("/#" + Г + "/" + е("поля") + "?returnTo=" + е("#" + г.ключ + "/огляд"));
  перевірити(!!(await с.$("#к-повернутися")), "внутрішнє повернення — кнопка «← Повернутися»");
  await с.click("#к-повернутися");
  await чекати(1500);
  перевірити((await хеш()).includes("/огляд"), "«Повернутися» веде на внутрішній маршрут");

  // 6. Рік плану — з контексту, переживає оновлення; зміна господарства — новий екран без чужих даних.
  await відкрити("/#" + Г + "/" + е("планування"));
  const план0 = await с.$eval("#к-план", с_ => с_.value);
  перевірити(роки.length && Number(план0) === Number(роки[роки.length - 1]) + 1, `план за замовчуванням — наступний за останнім сезоном (${план0})`);
  await с.selectOption("#к-план", String(Number(план0) + 1));
  await чекати(2000);
  await с.reload({ waitUntil: "load" });
  await чекати(2500);
  перевірити(await с.$eval("#рік-17", с_ => с_.value).catch(() => null) === String(Number(план0) + 1)
    && (await хеш()).includes("plan=" + (Number(план0) + 1)), "рік плану в адресі й на екрані після оновлення");
  if (інше) {
    помилки.length = 0;
    // Інше господарство обирається в переліку «Господарства»; панель розділів веде вже в нього.
    await відкрити("/");
    await с.click(`tr[data-ключ="${інше.ключ}"]`);
    await чекати(1500);
    await с.click('.ff-госп .ff-пункт[href$="/огляд"]');
    await чекати(3000);
    const тепер = await хеш();
    перевірити(тепер.startsWith("#" + інше.ключ + "/") && !тепер.includes("plan=") && !помилки.length, "зміна господарства через перелік: " + тепер.slice(0, 60));
  }

  // 7. Звіт: екран із кириличною назвою — за посиланням.
  await відкрити("/" + е("звіт") + "?" + е("господарство") + "=" + Г + "#" + е("погода-деталі"));
  перевірити(await с.evaluate(() => typeof С === "object" && С.екран) === "погода-деталі", "звіт: «Погода в деталях» відкривається за посиланням");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки[0] : ""));
  await б.close();
  console.log(погано ? `контекст: ПРОВАЛЕНО ${погано}` : "контекст: усе тримає");
  process.exit(погано ? 1 : 0);
})();
