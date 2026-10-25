// Знімки екранів «до / після» (контракт 25.10, крок Е0.1). Лише читає програму:
//   кожен екран — знімок 1440×900, 18 екранів пакета — ще й 1920×1200;
//   перелік елементів кожного екрана (заголовки, вкладки, кнопки, меню, таблиці) — щоб після кроку
//   довести, що нічого не зникло;
//   індекс: адреса, помилки сторінки, «undefined / NaN / [object Object]», прокрутка вбік.
// Екрани: 18 пакета, 57 можливостей аудиту, усі екрани звіту, вкладки картки поля, даних, історії,
// аналітики, звітів і планування. Дублі адрес знімаються один раз.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/знімки_екранів.js <тека>
// Тека — приватна (`робота/_знімки_до/…`): на знімках дані господарства.
// Без теки це не прогін, а інструмент без завдання: повний прогін tests/*.js його пропускає.
if (!process.argv[2]) { console.log("NOT RUN: тека для знімків не задана — node tests/знімки_екранів.js <тека>"); process.exit(0); }
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — знімки не зроблено");
  process.exit(0);
}
const fs = require("fs");
const path = require("path");
const {вибрати_господарство, адреси} = require("./адреси_екранів");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ТЕКА = process.argv[2];
const е = encodeURIComponent;

const ЗВІТ = ["00", "01", "02", "03", "03-старий", "03-1", "03-1-старий", "03-2", "погода-деталі", "04", "06", "07", "08",
  "09", "10", "11", "12", "13", "14", "15"];
const ВКЛАДКИ = {
  поле: ["паспорт", "історія", "операції", "ґрунт", "погода", "шари", "результати", "справи", "план"],
  дані: ["огляд", "прийом", "якість", "історія", "розрахунки"],
  історія: ["сезони", "операції", "прийом"],
  аналітика: ["огляд", "результати", "фактор", "економіка", "дослідити"],
  звіти: ["випуск", "кандидат", "архів", "матеріали"],
  планування: ["ротація", "варіанти", "порівняння", "бюджет"]};

// Перелік того, що видно на екрані. Порядок і тексти — як на екрані, без повторів.
function перелік() {
  // Вміст карти (контури полів як кнопки) домальовується з підкладкою й не є елементом екрана — не рахуємо.
  const видно = х => !!(х.offsetWidth || х.offsetHeight || х.getClientRects().length) && getComputedStyle(х).visibility !== "hidden"
    && !х.closest(".leaflet-container");
  const т = х => (х.innerText || х.value || х.getAttribute("aria-label") || х.getAttribute("title") || "").replace(/\s+/g, " ").trim().slice(0, 120);
  const набір = (вибір, межа = 400) => [...new Set([...document.querySelectorAll(вибір)].filter(видно).map(т).filter(Boolean))].slice(0, межа);
  return {
    заголовок: document.title,
    заголовки: набір("h1, h2, h3, h4"),
    вкладки: набір("[role=tab], .а-вкладки button, .вкладки button, .вкладки a"),
    меню: набір("nav a, nav button"),
    кнопки: набір("button, [role=button], input[type=button], input[type=submit]"),
    посилання: набір("main a[href], .поле-екрана a[href]", 200),
    таблиці: [...document.querySelectorAll("table")].filter(видно).map(таб => ({
      стовпці: [...таб.querySelectorAll("thead th, tr:first-child th")].map(т),
      рядків: таб.querySelectorAll("tbody tr").length || таб.querySelectorAll("tr").length})),
    полів_вводу: [...document.querySelectorAll("input:not([type=hidden]), select, textarea")].filter(видно).length,
    графіків: document.querySelectorAll("svg, canvas").length,
    символів: (document.body.innerText || "").length};
}

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  const г = await вибрати_господарство(АДРЕСА, картотека);
  const {Г, П, гп, пр, ЕКРАНИ, МОЖЛИВОСТІ} = адреси(г);

  // Ідентифікатор → (назва, адреса). Перша поява адреси дає знімок, решта — посилання на нього.
  const перелік_екранів = [];
  for (const [ід, адреса] of ЕКРАНИ) перелік_екранів.push(["пакет-" + ід, "Екран пакета " + ід, адреса, true]);
  for (const [н, назва, адреса] of МОЖЛИВОСТІ) if (адреса) перелік_екранів.push(["можливість-" + String(н).padStart(2, "0"), назва, адреса, false]);
  // Екрани рівня програми без господарства (Е1.2): робоча черга й тиждень.
  for (const [к, н] of [["справи", "Робоча черга"], ["тиждень", "Мій тиждень"]]) перелік_екранів.push(["програма-" + к, н, "/#/" + е(к), false]);
  for (const к of ЗВІТ) перелік_екранів.push(["звіт-" + к, "Звіт · екран " + к, гп("/" + е("звіт")) + "#" + е(к), false, к]);
  for (const [розділ, вкладки] of Object.entries(ВКЛАДКИ)) for (const в of вкладки) {
    const адреса = розділ === "поле" ? "/#" + Г + "/" + е("поле") + "/" + П + "/" + е(в) : пр(розділ, в);
    перелік_екранів.push([розділ + "-" + в, розділ + " · " + в, адреса, false]);
  }

  for (const т of ["1440", "1920", "переліки"]) fs.mkdirSync(path.join(ТЕКА, т), {recursive: true});
  const б = await chromium.launch({ executablePath: CHROME });
  const сторінка = async (ш, в) => {
    const с = await б.newPage({ viewport: { width: ш, height: в } });
    с.помилки = [];
    с.on("pageerror", х => с.помилки.push(String(х).slice(0, 160)));
    await с.addInitScript(г_ => { try { localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})); } catch (_) {} },
      {ключ: г.ключ, назва: г.назва});
    return с;
  };
  const відкрити = async (с, адреса) => {
    с.помилки.length = 0;
    await с.goto("about:blank");
    // Програма на 8756 буває зайнята перерахунком і на мить не приймає з'єднання — три спроби.
    for (let спроба = 1; ; спроба++) {
      try { await с.goto(АДРЕСА + адреса, { waitUntil: "load", timeout: 90000 }); break; } catch (х) {
        if (спроба >= 3) throw х;
        await с.waitForTimeout(5000);
      }
    }
    // Заставки програми: «Читаю…», «Завантажую…», а звіт — «Збираю дані звіту».
    await с.waitForFunction(() => !/читаю|завантажую|збираю дані/i.test((document.body.innerText || "").slice(0, 3000)), null, { timeout: 120000 }).catch(() => {});
    // Карти й ряди дочитуються після «load»: чекаємо тиші в мережі (не довше 20 с), інакше перелік ловить півекрана.
    await с.waitForLoadState("networkidle", { timeout: 20000 }).catch(() => {});
    await с.waitForTimeout(1200);
  };
  const вади = с => с.evaluate(() => {
    const т = document.body.innerText || "";
    return ["undefined", "NaN", "[object Object]"].filter(с_ => new RegExp("(^|[^A-Za-zА-Яа-я_])" + с_.replace(/[[\]]/g, "\\$&") + "($|[^A-Za-zА-Яа-я_])").test(т));
  });

  const індекс = [], знято = new Map();
  const с = await сторінка(1440, 900);
  for (const [ід, назва, адреса, ключовий, екран_звіту] of перелік_екранів) {
    if (знято.has(адреса)) { індекс.push({ід, назва, адреса: decodeURIComponent(адреса), як: знято.get(адреса)}); continue; }
    знято.set(адреса, ід);
    await відкрити(с, адреса);
    // Екрани звіту з кирилицею в ключі («погода-деталі», «03-старий») адреса не відкриває: звіт порівнює
    // закодований хеш. Такий екран вмикаємо так само, як його вмикає меню звіту.
    const не_за_адресою = екран_звіту ? await с.evaluate(к => {
      if (typeof С === "undefined" || С.екран === к || !МАЛЯРІ[к]) return false;
      С.екран = к; малювати(); return true;
    }, екран_звіту) : false;
    if (не_за_адресою) await с.waitForTimeout(1500);
    await с.screenshot({ path: path.join(ТЕКА, "1440", ід + ".png") });
    const елементи = await с.evaluate(перелік);
    fs.writeFileSync(path.join(ТЕКА, "переліки", ід + ".json"), JSON.stringify(елементи, null, 1));
    const запис = {ід, назва, адреса: decodeURIComponent(адреса), кінцева: decodeURIComponent(new URL(с.url()).pathname + new URL(с.url()).hash),
      помилки: [...с.помилки], вади: await вади(с), вбік: await с.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1), ключовий,
      не_за_адресою};
    індекс.push(запис);
    console.log((запис.помилки.length || запис.вади.length ? "увага " : "ок    ") + ід + (запис.помилки.length ? " — " + запис.помилки[0] : "") + (запис.вади.length ? " — " + запис.вади.join(", ") : ""));
  }
  await с.close();
  const с2 = await сторінка(1920, 1200);
  for (const з of індекс.filter(з => з.ключовий)) {
    await відкрити(с2, перелік_екранів.find(х => х[0] === з.ід)[2]);
    await с2.screenshot({ path: path.join(ТЕКА, "1920", з.ід + ".png") });
  }
  await б.close();

  fs.writeFileSync(path.join(ТЕКА, "індекс.json"), JSON.stringify({знято: new Date().toISOString(), господарство: г.ключ, екрани: індекс}, null, 1));
  const рядки = індекс.map(з => `| ${з.ід} | ${з.назва} | ${з.як ? "= " + з.як : (з.помилки.length || з.вади.length ? "увага" : "ок")}${з.не_за_адресою ? " · адреса не відкриває" : ""} |`);
  fs.writeFileSync(path.join(ТЕКА, "ІНДЕКС.md"), `# Знімки екранів · ${new Date().toISOString().slice(0, 10)}\n\n| Знімок | Екран | Стан |\n|---|---|---|\n${рядки.join("\n")}\n`);
  const власних = індекс.filter(з => !з.як).length, з_увагою = індекс.filter(з => !з.як && (з.помилки.length || з.вади.length)).length;
  console.log(`знято екранів: ${власних} (адрес у переліку ${індекс.length}), 1920 — ${індекс.filter(з => з.ключовий).length}; з увагою: ${з_увагою}`);
})();
