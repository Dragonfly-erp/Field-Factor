// Браузерна перевірка єдиної картки поля за стилем A (план «стиль A», К4). Лише читає:
//   шість вкладок (Портрет · Історія · Ґрунт · Погода · Шари · Фактор поля, DEC-086) з даними;
//   редактор історії доходить до «було → стане», але НЕ підтверджує (нічого не записує);
//   журнал змін відкривається; кількість ревізій до й після перевірки однакова;
//   «Шари» відкривають знімки за датами — це може поставити у фон завантаження знімків поточного й минулого року
//   (зовнішні дані поля, не записи історії); картка «Рельєф» під картою відкриває дерево шарів;
//   адреса з вкладкою відкриває цю вкладку; на 1440 і 1920 px — без прокрутки вбік і помилок.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_field_card_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку картки поля не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ТЕКА = process.argv[2] || require("os").tmpdir();
const api = (дія, п) => fetch(АДРЕСА + "/api/" + encodeURIComponent(дія) + "?" + Object.entries(п)
  .map(([к, в]) => encodeURIComponent(к) + "=" + encodeURIComponent(в)).join("&")).then(в => в.json());

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + encodeURIComponent("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  let г = null, поле = null;
  for (const х of картотека.господарства || []) {
    const д = await api("поля-господарства", {господарство: х.ключ});
    const п = (д.поля || []).find(у => у.ґрунт && у.контур && у.сезонів);
    if (п) { г = х; поле = п; break; }
  }
  if (!поле) { console.log("NOT RUN: немає поля з контуром, історією й ґрунтом"); process.exit(0); }
  const ревізій_до = ((await api("зміни-журнал", {господарство: г.ключ})).ревізії || []).length;
  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  for (const [ш, в] of [[1920, 1200], [1440, 900]]) {
    const с = await б.newPage({ viewport: { width: ш, height: в } });
    const помилки = [];
    с.on("pageerror", e => помилки.push(String(e)));
    await с.addInitScript(г_ => localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})), г);
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/поле/" + encodeURIComponent(поле.ключ), { waitUntil: "load" });
    await с.waitForSelector("#вкладка-06 .а-пункти", { timeout: 30000 });
    const очікування = {
      // Шість вкладок (DEC-086): «Портрет» — колишній паспорт у вигляді атласу; «Фактор поля» — екран 21.10.
      портрет: ["#плитки-06 > div", "портрет: висновок, головні числа, паспорт"],
      історія: ["#сезони-кп-06 .кп-сезон, #сезони-кп-06 .а-порожньо", "сезони з роботами"],
      ґрунт: ["#зони-06 table, #зони-06 .а-під", "аналізи ґрунту й картограма"],
      погода: ["#погода-графік-06 svg, #погода-графік-06 .а-порожньо", "погода сезонів проти медіани"],
      // «Шари» відкриваються знімками за датами (DEC-081); решта груп — картками під картою.
      шари: ["#д06-дати .д06-роки button, #д06-дати .а-під", "знімки за датами"],
      фактор: ["#фп-06 .factor-grid, #фп-06 .фп-немає", "фактор поля усередині картки"],
    };
    for (const [вк, [селектор, що]] of Object.entries(очікування)) {
      await с.click(`.а-вкладки [data-вкладка="${вк}"]`);
      const є = await с.waitForSelector(селектор, { timeout: 30000 }).then(() => true).catch(() => false);
      перевірити(є, `${ш}: ${вк} — ${що}`);
      перевірити(await с.evaluate(() => document.documentElement.scrollWidth) <= ш, `${ш}: ${вк} без прокрутки вбік`);
      await с.screenshot({ path: `${ТЕКА}/картка_${вк}_${ш}.png` });
    }
    await с.click('.а-вкладки [data-вкладка="шари"]');
    await с.waitForSelector('[data-група="Рельєф"]', { timeout: 20000 });
    await с.click('[data-група="Рельєф"]');
    перевірити(await с.waitForSelector("#дерево-06 .ш06-група", { timeout: 30000 }).then(() => true).catch(() => false),
      `${ш}: шари — картка групи «Рельєф» відкриває дерево шарів`);
    await с.click('[data-група="дати"]');
    перевірити(await с.waitForSelector("#д06-дати .д06-роки button, #д06-дати .а-під", { timeout: 30000 }).then(() => true).catch(() => false),
      `${ш}: шари — назад до знімків за датами`);
    // редактор: до «було → стане», без підтвердження
    await с.click('.а-вкладки [data-вкладка="історія"]');
    await с.waitForSelector('[data-змінити-сезон]', { timeout: 20000 });
    await с.click('[data-змінити-сезон]');
    await с.waitForSelector('#рік-06 [data-змінити="загальне"]', { timeout: 20000 });
    await с.click('#рік-06 [data-змінити="загальне"]');
    await с.fill('#рік-06 [data-ред-ключ="гібрид"]', "перевірка — не записується");
    await с.click("#рік-06 [data-ред-показати]");
    const зміна = await с.waitForFunction(() => [...document.querySelectorAll("#рік-06 table tbody tr")].some(р => р.textContent.includes("перевірка — не записується")),
      null, { timeout: 15000 }).then(() => true).catch(() => false);
    перевірити(зміна, `${ш}: редактор історії показує «було → стане»`);
    перевірити(!!(await с.$("#рік-06 [data-ред-підтвердити]")), `${ш}: є «Підтвердити зміни» (не натискається)`);
    await с.click("#рік-06 [data-ред-закрити]");
    await с.click("#журнал-06");
    перевірити(await с.waitForSelector("dialog.а-діалог #журнал-тіло table, dialog.а-діалог #журнал-тіло .а-порожньо", { timeout: 15000 })
      .then(() => true).catch(() => false), `${ш}: журнал змін даних`);
    await с.click("#журнал-закрити");
    // адреса з вкладкою
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/поле/" + encodeURIComponent(поле.ключ) + "/" + encodeURIComponent("ґрунт"), { waitUntil: "load" });
    await с.waitForSelector("#зони-06", { timeout: 30000 });
    перевірити(await с.$eval('.а-вкладки [data-вкладка="ґрунт"]', е => е.classList.contains("є")), `${ш}: адреса з вкладкою відкриває «Ґрунт»`);
    перевірити(!помилки.length, `${ш}: без помилок сторінки ${помилки.join(" | ").slice(0, 200)}`);
    await с.close();
  }
  await б.close();
  const ревізій_після = ((await api("зміни-журнал", {господарство: г.ключ})).ревізії || []).length;
  перевірити(ревізій_після === ревізій_до, `ревізій до й після однаково (${ревізій_до}) — перевірка нічого не записала`);
  console.log(погано ? "картка поля: ПРОВАЛЕНО " + погано : "картка поля: усе тримає");
  process.exit(погано ? 1 : 0);
})();
