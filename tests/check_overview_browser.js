// Браузерна перевірка портфеля й огляду господарства (контракт 25.10, Е1.5; вигляд З1). Лише читає:
//   - портфель: стадія роботи — від об'єктів (звіт, кандидат, прийняті дані), без відсотків заповненості;
//     стан даних лишився; справи кожного господарства; «Що горить»; «Вся черга» веде в робочу чергу;
//   - огляд: три площі, склад загальної площі (не суперечність), «Потребує уваги» на місці,
//     справи господарства, стадії «Дані → аналіз → звіт → план», сезон; «Черга господарства».
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_overview_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку огляду не виконано");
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
  const з_звітом = ((звіти && звіти.господарства) || []).find(г => (г.звіти || []).length);
  const г = з_звітом ? з_звітом.ключ : null;
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };

  // Портфель.
  await с.goto(АДРЕСА + "/", { waitUntil: "load" });
  // Стадія, стан даних і справи дочитуються по господарствах — чекаємо, доки жодна клітинка не «…».
  // Порожня таблиця (ще не намальована) теж «без …» — тому чекаємо й на самі рядки.
  await с.waitForFunction(() => { const к = [...document.querySelectorAll("#реєстр-01 tbody tr td")];
    return к.length > 0 && к.every(т => т.textContent.trim() !== "…"); }, null, { timeout: 180000 }).catch(() => {});
  await с.waitForTimeout(800);
  const стовпці = await с.$$eval("#реєстр-01 thead th", т => т.map(х => х.textContent.trim()));
  перевірити(["Стадія роботи", "Стан даних", "Справи"].every(х => стовпці.includes(х)), "портфель: стадія роботи, стан даних, справи — " + стовпці.join(" · "));
  const стадії = await с.$$eval("#реєстр-01 tbody tr td:nth-child(5)", т => т.map(х => х.textContent.trim()));
  const не_так = стадії.filter(х => /%/.test(х) || х === "…");
  перевірити(стадії.length && !не_так.length, "стадії без відсотків заповненості" + (не_так.length ? ": " + не_так.join(" | ") : ""));
  if (г) {
    // Кандидат звіту читається окремо, вже після стадії: чекаємо й на нього.
    await с.waitForFunction(к => /кандидат/.test((document.querySelector(`#реєстр-01 tr[data-ключ="${к}"] td:nth-child(5)`) || {}).textContent || ""),
      г, { timeout: 120000 }).catch(() => {});
    const стадія = await с.$eval(`#реєстр-01 tr[data-ключ="${г}"] td:nth-child(5)`, х => х.textContent.trim());
    перевірити(/^Є показаний звіт · кандидат/.test(стадія), "господарство зі звітом: " + стадія);
  }
  перевірити(/Відкритих справ: \d+/.test(await с.$eval("#горить-01", х => х.textContent)), "«Що горить»: відкриті справи пораховано");
  await с.click("#черга-01");
  await с.waitForTimeout(800);
  перевірити((await с.evaluate(() => decodeURIComponent(location.hash))).startsWith("#/справи"), "«Вся черга» веде в робочу чергу");

  // Огляд.
  if (г) {
    await с.goto(АДРЕСА + "/#" + е(г) + "/" + е("огляд"), { waitUntil: "load" });
    await с.waitForFunction(() => !/рахую|Читаю/.test((document.getElementById("стадії-04") || {}).textContent || "рахую")
      && !/Читаю/.test((document.getElementById("справи-04") || {}).textContent || "Читаю"), null, { timeout: 120000 }).catch(() => {});
    const огляд = await с.evaluate(() => ({
      площі: document.querySelectorAll("#огляд-площі > div").length,
      склад: (document.getElementById("склад-площі") || {}).textContent || "",
      увага: /Потребує уваги/.test((document.getElementById("увага-04") || {}).textContent || ""),
      справ: document.querySelectorAll("#таблиця-справ-04 tbody tr").length,
      стадій: document.querySelectorAll("#стадії-04 li").length,
      сезон: (document.querySelector("#сезон-04 h2") || {}).textContent || ""}));
    перевірити(огляд.площі === 3, "огляд: три площі");
    перевірити(!огляд.склад || (/ = .* заявлених/.test(огляд.склад) && /не суперечність/.test(огляд.склад)), "склад загальної площі пояснено: " + огляд.склад.replace(/\s+/g, " ").slice(0, 90));
    перевірити(огляд.увага, "блок «Потребує уваги» на місці");
    перевірити(огляд.справ > 0 && огляд.справ <= 6, `справи господарства: ${огляд.справ}`);
    перевірити(огляд.стадій === 6, "стадії «Дані → аналіз → звіт → план»: 6 пунктів");
    перевірити(/^Сезон/.test(огляд.сезон), "картка сезону: " + огляд.сезон);
    await с.click("#черга-04");
    await с.waitForTimeout(1200);
    const ф = await с.evaluate(() => new URLSearchParams(new URLSearchParams(location.hash.split("?")[1] || "").get("filter") || "").get("г"));
    перевірити(ф === г && await с.$eval("#ф-г", х => х.value) === г, "«Черга господарства» — черга з фільтром цього господарства");
    await с.goBack();
    await с.waitForTimeout(1200);
    перевірити((await с.evaluate(() => decodeURIComponent(location.hash))).includes("/огляд"), "«Назад» повертає в огляд");
  }
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки[0] : ""));
  await б.close();
  console.log(погано ? `огляд: ПРОВАЛЕНО ${погано}` : "огляд: усе тримає");
  process.exit(погано ? 1 : 0);
})();
