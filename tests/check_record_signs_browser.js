// Браузерна перевірка трьох незалежних ознак запису довідника (контракт 25.10, Е2.2; вигляд З2). Лише читає:
//   - пошук кирилицею з великої літери знаходить запис («Дестрой»);
//   - картка запису має «Три незалежні ознаки»: походження, що перевірено, для чого придатний;
//   - загального «перевірено» немає: стан є в кожної предметної перевірки окремо;
//   - придатність — з причиною для кожного використання; пошук та історія доступні завжди.
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_record_signs_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку ознак запису не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";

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

  await с.goto(АДРЕСА + "/довідники", { waitUntil: "networkidle" });
  await с.evaluate(() => обрати_довідник("препарати"));
  await с.waitForSelector(".dir-toolbar input", { timeout: 30000 });
  await с.fill(".dir-toolbar input", "Дестрой");
  // Без пошуку на сторінці 50 записів; за пошуком — лише ті, де трапляється «дестрой».
  await с.waitForFunction(() => { const к = [...document.querySelectorAll(".dir-table .name-cell")];
    return к.length > 0 && к.length < 50 && к.some(х => х.textContent.trim() === "Дестрой"); }, null, { timeout: 30000 }).catch(() => {});
  const знайдено = await с.$$eval(".dir-table .name-cell", к => к.map(х => х.textContent.trim()));
  перевірити(знайдено.includes("Дестрой") && знайдено.length < 50, "пошук кирилицею з великої літери: «Дестрой» — " + (знайдено.join(", ") || "нічого"));
  if (!знайдено.includes("Дестрой")) { await б.close(); console.log("ознаки запису: ПРОВАЛЕНО " + (погано || 1)); process.exit(1); }

  await с.locator(".dir-table .name-cell", { hasText: /^Дестрой$/ }).first().click();
  await с.waitForSelector("#три-ознаки", { timeout: 30000 }).catch(() => {});
  const о = await с.evaluate(() => {
    const б = document.getElementById("три-ознаки");
    if (!б) return null;
    б.querySelectorAll(".ознаки-деталі").forEach(д => д.open = true);
    const заг = [...б.querySelectorAll(".ознаки-зведення th")].map(х => х.textContent.trim());
    const зв = [...б.querySelectorAll(".ознаки-зведення td")].map(х => х.textContent.trim());
    const таблиці = [...б.querySelectorAll(".ознаки-деталі table")];
    const рядки = т => т ? [...т.querySelectorAll("tbody tr")].map(р => [...р.cells].map(к => к.textContent.trim())) : [];
    return { заг, зв, перевірки: рядки(таблиці[0]), придатність: рядки(таблиці[1]),
             пігулки: [...б.querySelectorAll(".pill")].map(х => х.textContent.trim()) };
  });
  перевірити(!!о, "картка запису: блок «Три незалежні ознаки»");
  if (о) {
    перевірити(о.заг.join("|") === "Походження|Що перевірено|Для чого придатний", "зведення: " + о.заг.join(" · "));
    перевірити(/Імпорт · джерела \d/.test(о.зв[0] || ""), "походження: " + о.зв[0]);
    перевірити(/Порожній склад/.test(о.зв[1] || "") && /Концентрація в «класі»/.test(о.зв[1] || ""), "що перевірено — проблеми названі: " + о.зв[1]);
    перевірити(/пошук · історія/.test(о.зв[2] || ""), "для чого придатний: " + о.зв[2]);
    перевірити(!о.пігулки.includes("перевірено"), "загального «перевірено» немає");
    перевірити(о.перевірки.length >= 4 && о.перевірки.every(р => ["пройдено", "не пройдено", "не перевірялось", "не застосовується", "застаріло"].includes(р[1]) && р[2]),
      "кожна предметна перевірка — зі станом і підставою: " + о.перевірки.map(р => р[0] + " — " + р[1]).join("; "));
    const д = Object.fromEntries(о.придатність.map(р => [р[0], р]));
    перевірити(д["Пошук"] && д["Пошук"][1] === "так" && д["Історія"] && д["Історія"][1] === "так", "пошук та історія доступні завжди");
    перевірити(о.придатність.length === 5 && о.придатність.every(р => р[2]), "придатність — з причиною для кожного використання");
    перевірити(д["Планування · ресурс"] && д["Планування · ресурс"][1] === "ні", "у план не допущено: " + (д["Планування · ресурс"] || [])[2]);
  }
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("ознаки запису: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
