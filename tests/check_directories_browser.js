// Браузерна перевірка розділу «Довідники» (план 21.10.2026, Е10) за погодженим контрактом:
// дерево з лічильниками, таблиця, картка запису з джерелами й історією, форма за схемою,
// імпорт до кроку «перегляд змін» (без запису), «Атоми» з мережею зв'язків, вкладки подань (З2).
// Нічого не записує. Потрібні: програма на 8756 (FF_URL), Playwright (NODE_PATH), Chrome (FF_CHROME).
//   NODE_PATH=<playwright/node_modules> node tests/check_directories_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку довідників не виконано");
  process.exit(0);
}
const fs = require("fs"), os = require("os"), path = require("path");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const тека = process.argv[2];

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  try { await fetch(АДРЕСА + "/"); } catch (_) { console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0); }
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  const помилки = [], проблеми = [];
  с.on("pageerror", e => помилки.push(String(e)));
  const знімок = async ім => { if (тека) await с.screenshot({ path: path.join(тека, "довідники_" + ім + ".png") }); };
  const текст_чистий = async (де) => {
    const т = await с.evaluate(() => document.body.innerText);
    const погане = т.match(/\bundefined\b|\bnull\b|\bNaN\b|\[object/);
    if (погане) проблеми.push(де + ": у тексті «" + погане[0] + "»");
  };
  await с.goto(АДРЕСА + "/" + encodeURIComponent("довідники") + "#" + encodeURIComponent("препарати"));
  await с.waitForSelector(".dir-table tbody tr", { timeout: 60000 });
  const дерево = await с.evaluate(() => [...document.querySelectorAll(".dir-leaf")].map(х => х.innerText));
  if (дерево.length < 20) проблеми.push("у дереві лише " + дерево.length + " довідників");
  if (!(await с.evaluate(() => document.querySelectorAll(".dir-table tbody tr").length))) проблеми.push("таблиця порожня");
  if (await с.evaluate(() => document.documentElement.scrollWidth) > 1440) проблеми.push("горизонтальна прокрутка сторінки");
  await текст_чистий("таблиця"); await знімок("таблиця");

  await с.click(".dir-table tbody tr td.name-cell");
  await с.waitForSelector(".drawer .kv-list", { timeout: 30000 });
  const картка = await с.evaluate(() => document.querySelector(".drawer").innerText);
  for (const розділ of ["Основні властивості", "Джерела", "Де використовується", "Історія змін"]) {
    if (!картка.includes(розділ)) проблеми.push("у картці запису немає «" + розділ + "»");
  }
  if (/препарати-|діючі_речовини-|культури-[0-9a-f]/.test(картка)) проблеми.push("у картці ідентифікатор замість назви");
  await текст_чистий("картка"); await знімок("картка");

  await с.click(".drawer .btn.primary");
  await с.waitForSelector("#форма-запису", { timeout: 30000 });
  const полів = await с.evaluate(() => document.querySelectorAll("#форма-запису .form-row").length);
  if (полів < 4) проблеми.push("у формі лише " + полів + " полів");
  await знімок("форма");
  await с.keyboard.press("Escape");

  // Імпорт до перегляду змін — без підтвердження, нічого не пишеться.
  await с.evaluate(() => обрати_довідник("одиниці"));
  await с.waitForSelector(".dir-table tbody tr", { timeout: 30000 });
  const csv = path.join(os.tmpdir(), "ff_одиниці_перевірка.csv");
  fs.writeFileSync(csv, "\ufeffОдиниця;Розмірність\nперевірочна одиниця;маса\n", "utf8");
  await с.evaluate(() => відкрити_імпорт());
  await с.setInputFiles(".import-modal input[type=file]", csv);
  await с.waitForSelector(".import-modal .import-table", { timeout: 30000 });
  await знімок("імпорт_зіставлення");
  await с.evaluate(() => переглянути_імпорт());
  await с.waitForTimeout(1500);
  const перегляд = await с.evaluate(() => document.querySelector(".import-modal")?.innerText || "");
  if (!/Що зміниться|без джерела|Помилки/.test(перегляд)) проблеми.push("імпорт не дійшов до перегляду змін");
  await знімок("імпорт_перегляд");
  await с.evaluate(() => { Д.імпорт = null; render(); });

  await с.evaluate(() => обрати_довідник("види_атомів"));
  await с.waitForSelector(".atoms-network .node.root", { timeout: 30000 });
  const вузлів = await с.evaluate(() => document.querySelectorAll(".atoms-network .node").length);
  if (вузлів < 3) проблеми.push("мережа атома: лише " + вузлів + " вузлів");
  await текст_чистий("атоми"); await знімок("атоми");

  await с.evaluate(() => змінити_кошик("разом"));
  await с.waitForTimeout(800);
  if (!(await с.evaluate(() => document.querySelector(".дов-вкладки button.є")?.innerText === "Разом"))) проблеми.push("вкладка «Разом» не перемкнулась");

  await б.close();
  проблеми.push(...помилки.map(е => "помилка сторінки: " + е));
  console.log(проблеми.length ? "ПОГАНО\n" + проблеми.join("\n") : "ок: дерево, таблиця, картка, форма, імпорт до перегляду, атоми з мережею, кошики");
  process.exit(проблеми.length ? 1 : 0);
})();
