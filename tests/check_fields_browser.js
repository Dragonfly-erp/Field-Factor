// Браузерна перевірка екрана «Поля» за стилем A (план «стиль A», К3). Лише читає:
//   три режими (Карта + реєстр · Карта · Реєстр зі станом вибірки);
//   клік по рядку реєстру = вибране поле в картці праворуч і на карті;
//   клік по контуру на карті = виділений рядок реєстру;
//   картка поля: культура, урожай, площа, історія, ґрунт, погода; вкладка «Шари»;
//   на 1440 і 1920 px — без горизонтальної прокрутки й помилок сторінки.
// Запис (нове поле, малювання, імпорт) — окрема `check_fields_write_browser.js`, лише на тестовій копії.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_fields_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку полів не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ТЕКА = process.argv[2] || require("os").tmpdir();

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + encodeURIComponent("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  const г = (картотека.господарства || []).slice().sort((а, б) =>
    (б.поля || []).filter(п => Number(п.площа_га) > 0).length - (а.поля || []).filter(п => Number(п.площа_га) > 0).length)[0];
  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  for (const [ш, в] of [[1920, 1200], [1440, 900]]) {
    const с = await б.newPage({ viewport: { width: ш, height: в } });
    const помилки = [];
    с.on("pageerror", e => помилки.push(String(e)));
    await с.addInitScript(г_ => localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})), г);
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("поля"), { waitUntil: "load" });
    await с.waitForSelector("#реєстр-05 tr[data-поле]", { timeout: 40000 });
    await с.waitForFunction(() => document.querySelectorAll("#карта-05 path.leaflet-interactive").length > 0, null, { timeout: 30000 });
    const рядків = await с.$$eval("#реєстр-05 tr[data-поле]", р => р.length);
    перевірити(рядків === (г.поля || []).length, `${ш}: реєстр — ${рядків} із ${(г.поля || []).length} полів`);
    // рядок → картка
    const другий = await с.$$eval("#реєстр-05 tr[data-поле]", р => р[1].dataset.поле);
    await с.click(`#реєстр-05 tr[data-поле="${другий}"]`);
    await с.waitForTimeout(800);
    const назва_рядка = await с.$eval(`#реєстр-05 tr[data-поле="${другий}"] td b`, е => е.textContent.trim());
    перевірити((await с.$eval("#інспектор-05 .а-назва", е => е.textContent.trim())) === назва_рядка, `${ш}: рядок реєстру → картка поля`);
    перевірити((await с.$$("#інспектор-05 .а-пункти li")).length === 4, `${ш}: картка — площа, історія, ґрунт, погода`);
    // контур → рядок
    const шлях = (await с.$$("#карта-05 path.leaflet-interactive"))[0];
    await шлях.click({ force: true });
    await с.waitForTimeout(800);
    const виділений = await с.$$eval("#реєстр-05 tr.вибраний", р => р.map(х => х.dataset.поле));
    const в_картці = await с.$eval("#інспектор-05 .а-назва", е => е.textContent.trim());
    перевірити(виділений.length === 1 && в_картці.length > 0, `${ш}: клік по контуру → виділений рядок (${в_картці})`);
    await с.click('#інспектор-05 [data-вкладка="шари"]');
    перевірити(await с.$("#інспектор-05 .а-посилання") !== null, `${ш}: вкладка «Шари» картки`);
    перевірити(await с.evaluate(() => document.documentElement.scrollWidth) <= ш, `${ш}: карта + реєстр без прокрутки вбік`);
    await с.screenshot({ path: `${ТЕКА}/поля_карта-реєстр_${ш}.png` });
    for (const режим of ["карта", "реєстр"]) {
      await с.click(`.а-вкладки [data-вкладка="${режим}"]`);
      await с.waitForTimeout(2500);
      if (режим === "реєстр") перевірити((await с.$$("#вибірка-05 tbody tr")).length === 5, `${ш}: реєстр — стан вибірки з п'яти джерел (з журналом)`);
      else перевірити(!(await с.$("#реєстр-05")) && !!(await с.$("#карта-05.leaflet-container")), `${ш}: режим «Карта» — велика карта без реєстру`);
      перевірити(await с.evaluate(() => document.documentElement.scrollWidth) <= ш, `${ш}: ${режим} без прокрутки вбік`);
      await с.screenshot({ path: `${ТЕКА}/поля_${режим}_${ш}.png` });
    }
    перевірити(!помилки.length, `${ш}: без помилок сторінки ${помилки.join(" | ").slice(0, 200)}`);
    await с.close();
  }
  await б.close();
  console.log(погано ? "поля: ПРОВАЛЕНО " + погано : "поля: усе тримає");
  process.exit(погано ? 1 : 0);
})();
