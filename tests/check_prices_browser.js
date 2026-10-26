// Браузерна перевірка сторінки цін (контракт 25.10, Е2.5; вигляд З2 PRICES). Лише читає й показує
// «було → стане» — нічого не приймає:
//   - чотири носії окремо: Довідник · Старі «Гроші» · Власні ціни · Продукція, у кожного своя лічба;
//   - картка «Походження / прийняти»: без підтвердженого ПДВ і призначення не пускає; «було → стане» нічого не пише;
//   - ціни продукції — лише походження й перехід на сторінку «Гроші»;
//   - «Зафіксовані основи» — активні орієнтири продукції; пряма адреса відновлює вигляд.
// Потрібні: програма на 8756, Playwright і Chrome; господарство з цінами (перше в картотеці, що має власні ціни).
//   NODE_PATH=<playwright/node_modules> node tests/check_prices_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку цін не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;
const api = async (дія, п) => (await fetch(АДРЕСА + "/api/" + е(дія) + "?" + new URLSearchParams(п))).json();

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let картотека;
  try { картотека = await api("картотека", {}); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  let г = null;
  for (const х of картотека.господарства || []) {
    const д = await api("ціни-схема", { носій: "власні", господарство: х.ключ });
    if ((д.рядки || []).length && (д.лічби || {}).продукція) { г = х.ключ; break; }
  }
  if (!г) { console.log("NOT RUN: немає господарства з власними цінами й цінами продукції"); process.exit(0); }
  const власні_до = JSON.stringify((await api("ціни-схема", { носій: "власні", господарство: г })).рядки);

  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [];
  с.on("pageerror", х => помилки.push(String(х).slice(0, 160)));
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };

  await с.goto(АДРЕСА + "/" + е("довідники") + "?господарство=" + е(г) + "#" + е("ціни"), { waitUntil: "networkidle" });
  await с.waitForSelector("#ціни-таблиця tbody tr", { timeout: 60000 }).catch(() => {});
  перевірити((await с.evaluate(() => document.querySelector(".дов-вкладки button.є")?.innerText)) === "Ціни", "вкладка «Ціни» обрана");
  const носії = await с.$$eval(".ціни-носії button", к => к.map(х => х.innerText.trim()));
  перевірити(носії.length === 4 && /^Довідник · \d/.test(носії[0]) && /^Старі «Гроші» · \d/.test(носії[1]) && носії[2] === "Власні ціни" && /^Продукція · \d+ записів$/.test(носії[3]),
    "чотири носії окремо: " + носії.join(" · "));
  const стовпці = await с.$$eval("#ціни-таблиця thead th", к => к.map(х => х.innerText.trim()));
  перевірити(стовпці.join("|") === "Товар|Ціна|Одиниця|Дата|Валюта|ПДВ джерела|Базис|Призначення / клас|Дія", "стовпці З2: " + стовпці.join(" · "));
  перевірити(!(await с.evaluate(() => document.body.innerText)).match(/\bundefined\b|\bnull\b|NaN|\[object/), "без службового сміття");

  // Картка: перевірки до запису і «було → стане» без запису.
  await с.click("#ціни-таблиця tbody tr:first-child td:last-child .text-link");
  await с.waitForSelector("#форма-ціни", { timeout: 30000 }).catch(() => {});
  await с.selectOption('#форма-ціни [name="пдв"]', "");
  await с.click("text=Було → стане");
  await с.waitForFunction(() => (document.getElementById("помилки-ціни") || {}).innerText, null, { timeout: 15000 }).catch(() => {});
  const помилка = await с.evaluate(() => (document.getElementById("помилки-ціни") || {}).innerText || "");
  перевірити(/ПДВ/.test(помилка) && /призначення/.test(помилка), "без ПДВ і призначення не пускає");
  await с.selectOption('#форма-ціни [name="пдв"]', "без ПДВ");
  await с.selectOption('#форма-ціни [name="призначення"]', "план");
  await с.click("text=Було → стане");
  await с.waitForFunction(() => /Стане/.test((document.getElementById("перегляд-ціни") || {}).innerText || ""), null, { timeout: 15000 }).catch(() => {});
  перевірити(/Стане \(своє\)/.test(await с.evaluate(() => (document.getElementById("перегляд-ціни") || {}).innerText || "")), "«було → стане» показано");
  const власні_після = JSON.stringify((await api("ціни-схема", { носій: "власні", господарство: г })).рядки);
  перевірити(власні_до === власні_після, "«було → стане» нічого не записало у власні ціни");
  await с.keyboard.press("Escape");

  // Власні ціни й продукція.
  await с.click(".ціни-носії button:nth-child(3)");
  await с.waitForFunction(() => /Власні ціни господарства/.test(document.querySelector(".кар-примітка")?.innerText || "")
    && document.querySelector("#ціни-таблиця tbody tr td .text-link"), null, { timeout: 15000 }).catch(() => {});
  перевірити((await с.$$eval("#ціни-таблиця tbody tr", р => р.length)) > 0, "власні ціни господарства на місці");
  await с.click(".ціни-носії button:nth-child(4)");
  await с.waitForFunction(() => /Погоджений орієнтир|Ринковий орієнтир|Доведений продаж/.test(document.querySelector("#ціни-таблиця")?.innerText || ""), null, { timeout: 15000 }).catch(() => {});
  const класи = await с.$$eval("#ціни-таблиця tbody tr td:nth-child(8)", к => к.map(х => х.innerText.trim()));
  перевірити(класи.length && класи.every(х => !/[A-Z_]{6,}/.test(х)), "класи продукції людською мовою, без службових кодів");
  await с.click("#ціни-таблиця tbody tr:first-child td:last-child .text-link");
  await с.waitForSelector(".drawer", { timeout: 15000 }).catch(() => {});
  перевірити(/До цін продукції/.test(await с.evaluate(() => document.querySelector(".drawer")?.innerText || "")) && !(await с.$("#форма-ціни")),
    "ціна продукції — лише походження й перехід на «Гроші»");
  await с.keyboard.press("Escape");

  // Зафіксовані основи й адреса.
  await с.click("text=Зафіксовані основи");
  await с.waitForSelector("#основи-таблиця tbody tr", { timeout: 30000 }).catch(() => {});
  перевірити((await с.$$eval("#основи-таблиця tbody tr", р => р.length)) > 0, "зафіксовані основи: активні орієнтири продукції");
  await с.reload({ waitUntil: "networkidle" });
  await с.waitForSelector("#основи-таблиця", { timeout: 30000 }).catch(() => {});
  перевірити(!!(await с.$("#основи-таблиця")), "пряма адреса відновлює «Зафіксовані основи»");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("ціни: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
