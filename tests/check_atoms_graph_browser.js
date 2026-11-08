// Браузерна перевірка загального графа в «Атомах» (контракт 25.10, Е3.1; вигляд Г1) — в адмінській частині
// (/адмін/довідники, DEC-199; програма з ознакою --адмін), лише перегляд. Лише читає:
//   - у дереві група «Знання»: Атоми, Агрономічні механізми, Розв'язувачі;
//   - «Атоми»: «Карта всесвіту» з «висновками», відбір за видимістю й «для рішень», колонки «Атом»,
//     «Породжує → бере», «У господарстві»; pH сольовий — «Протокол ґрунту → Фактор поля · Ротація · Живлення»;
//   - мережа атома показує механізми, які він активує; механізм відкривається своїм записом;
//   - у «Розв'язувачах» (реєстр паспортів) — 9 розв'язувачів без службових позначок.
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_atoms_graph_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку графа не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;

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

  await с.goto(АДРЕСА + "/" + е("адмін") + "/" + е("довідники") + "#" + е("види_атомів"), { waitUntil: "networkidle", timeout: 180000 });
  await с.waitForSelector(".atoms-layout tbody tr", { timeout: 60000 }).catch(() => {});
  const знання = await с.evaluate(() => { const г = [...document.querySelectorAll(".dir-group-head")].find(х => /Знання/i.test(х.innerText));
    const п = г && г.parentElement; return п ? [...п.querySelectorAll(".dir-leaf span:first-child")].map(х => х.innerText.trim()) : []; });
  перевірити(["Атоми", "Агрономічні механізми", "Розв'язувачі"].every(х => знання.includes(х)), "група «Знання»: " + знання.join(" · "));
  const карта = await с.$$eval(".dir-toolbar button", к => к.map(х => х.innerText.trim()));
  перевірити(["висновки", "спільні", "унікальні", "на валідації"].every(х => карта.includes(х)), "відбір: висновки, видимість, для рішень");
  const стовпці = await с.$$eval(".atoms-layout thead th", к => к.map(х => х.innerText.trim()));
  перевірити(стовпці.slice(1, 4).join("|") === "Атом|Породжує → бере|У господарстві", "колонки Г1: " + стовпці.slice(1, 4).join(" · "));
  await с.evaluate(() => обрати_атом("ґрунт_ph_kcl"));
  await с.waitForFunction(() => document.querySelector(".network-header h3")?.innerText.includes("pH сольовий"), null, { timeout: 30000 }).catch(() => {});
  const ланцюг = await с.evaluate(() => { const р = [...document.querySelectorAll(".atoms-layout tbody tr")].find(х => /pH сольовий/.test(х.innerText));
    return р ? р.querySelector(".атом-ланцюг").innerText.replace(/\s+/g, " ").trim() : ""; });
  перевірити(ланцюг === "Протокол ґрунту → Фактор поля · Ротація · Живлення", "pH сольовий: " + ланцюг);
  const механізми = await с.$$eval(".network .node.mechanism", к => к.map(х => х.innerText.trim()));
  перевірити(механізми.length > 0, "мережа pH: механізми — " + механізми.slice(0, 3).join(", "));
  if (механізми.length) {
    await с.click(".network .node.mechanism");
    await с.waitForFunction(() => /Агрономічні механізми/.test(document.querySelector(".dir-header h1")?.innerText || "") && /Основні властивості/.test(document.querySelector(".drawer")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
    const картка = await с.evaluate(() => document.querySelector(".drawer")?.innerText || "");
    перевірити(/без чисел/.test(картка), "механізм відкривається своїм записом, сили — без чисел");
    await с.keyboard.press("Escape");
  }
  // «Розв'язувачі» — реєстр паспортів (Е3.3, вигляд Г3).
  await с.evaluate(() => обрати_довідник("розвʼязувачі"));
  await с.waitForFunction(() => document.querySelectorAll(".мех-ліва .мех-т tbody tr").length === 9, null, { timeout: 30000 }).catch(() => {});
  const розв = await с.evaluate(() => document.querySelector(".мех-ліва .мех-т")?.innerText || "");
  перевірити((await с.$$eval(".мех-ліва .мех-т tbody tr", р => р.length)) === 9 && !/етап|\bD1\b|\bD2\b/.test(розв), "розв'язувачі: 9, без службових позначок");
  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("граф атомів: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
