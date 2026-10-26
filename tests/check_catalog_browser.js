// Браузерна перевірка каталогу довідників (контракт 25.10, Е2.4; вигляд З2 «Каталог»). Лише читає:
//   - рядок вкладок З2: Загальна база · Записи господарства · Разом · Карантин · Ціни · Люди · техніка · інші · Журнал;
//   - у списку короткі позначки трьох ознак; підвал «Показано … із …», «жодної обрізки набору»;
//   - «Із проблемами» звужує список до записів із карантину;
//   - пряма адреса й перезавантаження відновлюють довідник, подання, пошук і сторінку; «Назад» — подання;
//   - «Разом» — подання, не третя база; журнал бази — найновіші події з людськими назвами;
//   - картка не обрізає використання й історію до 12: «Показати всі».
// Потрібні: програма на 8756, Playwright і Chrome.
//   NODE_PATH=<playwright/node_modules> node tests/check_catalog_browser.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку каталогу не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const е = encodeURIComponent;
const ВКЛАДКИ = ["Загальна база", "Записи господарства", "Разом", "Карантин", "Ціни", "Люди · техніка · інші", "Журнал"];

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
  const рядок = async сел => (await с.evaluate(с_ => (document.querySelector(с_) || {}).innerText || "", сел)).replace(/\n/g, " · ");
  const чекати_таблицю = () => с.waitForSelector(".dir-table tbody tr", { timeout: 60000 }).catch(() => {});

  await с.goto(АДРЕСА + "/" + е("довідники") + "#" + е("препарати"), { waitUntil: "networkidle" });
  await чекати_таблицю();
  const вкладки = await с.$$eval(".дов-вкладки button", к => к.map(х => х.innerText.trim()));
  перевірити(вкладки.join("|") === ВКЛАДКИ.join("|"), "вкладки З2: " + вкладки.join(" · "));
  const стовпці = await с.$$eval(".dir-table thead th", к => к.map(х => х.innerText.replace("↕", "").trim()));
  перевірити(["Походження", "Що перевірено", "Для чого придатний", "Джерела"].every(х => стовпці.includes(х)), "у списку короткі ознаки: " + стовпці.slice(-4).join(" · "));
  const підвал = await рядок(".dir-footer");
  перевірити(/Показано 1–50 із 2 050/.test(підвал) && /жодної обрізки набору/.test(підвал), "підвал: " + підвал);
  const позначки = await с.$$eval(".dir-table tbody tr td.ознака-клітинка", к => к.map(х => х.innerText.trim()));
  перевірити(позначки.length && позначки.every(х => х && х !== "—"), "кожен рядок має позначки ознак");
  перевірити(!(await с.evaluate(() => document.body.innerText)).match(/\bundefined\b|\bnull\b|\[object/), "у тексті немає службового сміття");

  // «Із проблемами».
  await с.click(".дов-прапорець input");
  await с.waitForFunction(() => /лише з проблемами/.test(document.querySelector(".dir-bar-info")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  const з_проблемами = Number(((await рядок(".dir-bar-info")).match(/^([\d\s]+)/) || ["", "0"])[1].replace(/\s/g, ""));
  перевірити(з_проблемами > 0 && з_проблемами < 2050, "«Із проблемами» звужує список: " + з_проблемами + " із 2 050");
  перевірити(/проблеми=1/.test(decodeURIComponent(await с.evaluate(() => location.hash))), "«Із проблемами» — в адресі");
  await с.click(".дов-прапорець input");
  await с.waitForFunction(() => !/лише з проблемами/.test(document.querySelector(".dir-bar-info")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});

  // Сторінка й пошук в адресі; перезавантаження відновлює.
  await с.click('button[aria-label="Наступна сторінка"]');
  await с.waitForFunction(() => /Показано 51–100/.test(document.querySelector(".dir-footer")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  await с.reload({ waitUntil: "networkidle" }); await чекати_таблицю();
  перевірити(/Показано 51–100/.test(await рядок(".dir-footer")), "після перезавантаження та сама сторінка: " + await рядок(".dir-footer"));
  await с.goto(АДРЕСА + "/" + е("довідники") + "#" + е("препарати") + "?q=" + е("Дестрой"), { waitUntil: "networkidle" });
  await чекати_таблицю();
  const пошук = await с.inputValue(".dir-toolbar input").catch(() => "");
  перевірити(пошук === "Дестрой" && /за пошуком/.test(await рядок(".dir-footer")), "пряма адреса з пошуком: «" + пошук + "» · " + await рядок(".dir-footer"));

  // Подання: «Разом» і «Назад».
  await с.evaluate(() => змінити_кошик("разом"));
  await с.waitForFunction(() => /Разом — подання, не третя база/.test(document.querySelector(".dir-bar-info")?.innerText || ""), null, { timeout: 30000 }).catch(() => {});
  перевірити(/Разом — подання, не третя база/.test(await рядок(".dir-bar-info")), "«Разом» — подання, не третя база");
  await с.evaluate(() => змінити_кошик("загальна"));
  await с.waitForTimeout(800);
  await с.goBack();
  await с.waitForFunction(() => document.querySelector(".дов-вкладки button.є")?.innerText === "Разом", null, { timeout: 30000 }).catch(() => {});
  перевірити((await рядок(".дов-вкладки button.є")) === "Разом", "«Назад» повертає подання «Разом»");

  // Журнал бази.
  await с.evaluate(() => змінити_кошик("журнал"));
  await с.waitForSelector("#журнал-таблиця tbody tr", { timeout: 60000 }).catch(() => {});
  const журнал = await с.$$eval("#журнал-таблиця tbody tr", р => р.slice(0, 20).map(х => [...х.cells].map(к => к.innerText.trim())));
  перевірити(журнал.length > 0, "журнал: " + журнал.length + " подій на першій сторінці");
  перевірити(журнал.every(р => !/[a-zа-яіїєґ_]+-[0-9a-f]{12}/i.test(р[3] + " " + р[4])), "журнал без службових ідентифікаторів");

  // Картка: використання й історія без обрізання до 12.
  await с.goto(АДРЕСА + "/" + е("довідники") + "#" + е("діючі_речовини"), { waitUntil: "networkidle" });
  await чекати_таблицю();
  const ід = await с.evaluate(async () => {
    const в = await взяти("знання-записи", { довідник: "діючі_речовини", ліміт: 465 });
    for (const р of в.записи) {
      const к = await взяти("знання-запис", { довідник: "діючі_речовини", ід: р.ід });
      if ((к.використовується || []).length > 12) return р.ід;
    }
    return null;
  });
  if (ід) {
    await с.evaluate(ід => відкрити_запис(ід), ід);
    await с.waitForSelector(".drawer .kv-list", { timeout: 30000 }).catch(() => {});
    const кнопка = await с.$$eval(".drawer .text-link", к => к.map(х => х.innerText).find(т => /Показати всі/.test(т)) || "");
    перевірити(/Показати всі \d+ посилань/.test(кнопка), "картка: «" + кнопка + "»");
    await с.click("text=" + кнопка);
    const показано = await с.evaluate(() => document.querySelectorAll(".drawer-section:nth-of-type(5) .mini-source, .drawer .mini-source").length);
    перевірити(показано > 12, "після «Показати всі» видно більше 12: " + показано);
  } else перевірити(true, "картка: запису з понад 12 посиланнями немає — обрізання не виникає");

  перевірити(!помилки.length, "помилок сторінки немає" + (помилки.length ? ": " + помилки.join(" | ") : ""));
  await б.close();
  console.log("каталог: " + (погано ? "ПРОВАЛЕНО " + погано : "усе тримає"));
  process.exit(погано ? 1 : 0);
})();
