// Браузерна перевірка екранів господарства за стилем A (план «стиль A», К2).
// Лише читає й заповнює форми — нічого не записує в картотеку:
//   01 Господарства — рядків стільки, скільки господарств; вибір рядка міняє картку праворуч;
//   02 Нове господарство — порожня назва й місце дають підказки, клік по карті ставить точку;
//   04 Огляд — три показники, карта з контурами, «Потребує уваги», останні зміни;
//   03 Наповнення — шість кроків маршруту зі станом; Паспорт — форма місця;
//   на 1440 і 1920 px — без горизонтальної прокрутки й помилок.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_farms_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку господарств не виконано");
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
  const усі = картотека.господарства || [];
  const г = усі.slice().sort((а, б) => (б.поля || []).length - (а.поля || []).length)
    .find(х => (х.поля || []).some(п => Number(п.площа_га) > 0)) || усі[0];
  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
  for (const [ш, в] of [[1920, 1200], [1440, 900]]) {
    const с = await б.newPage({ viewport: { width: ш, height: в } });
    const помилки = [];
    с.on("pageerror", e => помилки.push(String(e)));
    await с.addInitScript(г_ => localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва})), г);
    const ширина = async () => с.evaluate(() => document.documentElement.scrollWidth);

    await с.goto(АДРЕСА + "/", { waitUntil: "load" });
    await с.waitForSelector("#реєстр-01 tr[data-ключ]", { timeout: 30000 });
    const рядків = await с.$$eval("#реєстр-01 tr[data-ключ]", р => р.length);
    перевірити(рядків === усі.length, `${ш}: 01 рядків ${рядків} із ${усі.length} господарств`);
    const друге = усі.slice().sort((а, б_) => String(а.назва).localeCompare(String(б_.назва), "uk"))[1];
    if (друге) {
      await с.click(`#реєстр-01 tr[data-ключ="${друге.ключ}"]`);
      await с.waitForTimeout(600);
      const заг = await с.$eval("#вибране-01 .а-назва", е => е.textContent.trim());
      перевірити(заг === (друге.назва || друге.ключ), `${ш}: 01 вибір рядка міняє картку («${заг}»)`);
    }
    перевірити(await с.$("#карта-01.leaflet-container") !== null, `${ш}: 01 карта вибраного господарства`);
    перевірити(await ширина() <= ш, `${ш}: 01 без прокрутки вбік`);
    await с.screenshot({ path: `${ТЕКА}/господарства_01_${ш}.png` });

    await с.goto(АДРЕСА + "/#/" + encodeURIComponent("нове"), { waitUntil: "load" });
    await с.waitForSelector("#форма-нове", { timeout: 15000 });
    await с.click("#нове-далі");
    перевірити((await с.textContent("#нове-помилка")).includes("Назвіть"), `${ш}: 02 порожня назва — підказка`);
    await с.fill("#нове-назва", "Перевірка форми");
    await с.click("#нове-далі");
    перевірити((await с.textContent("#нове-помилка")).includes("точку на карті"), `${ш}: 02 без місця — підказка`);
    const к = await с.$("#карта-нове");
    const р = await к.boundingBox();
    await с.mouse.click(р.x + р.width / 2, р.y + р.height / 2);
    await с.waitForTimeout(400);
    перевірити(/пн\. ш\./.test(await с.textContent("#місце-координати")), `${ш}: 02 клік по карті ставить точку`);
    // Перелік областей приходить запитом: чекати, доки він ляже (або поле вимкнеться), а не читати «читаю перелік…».
    await с.waitForFunction(() => { const е = document.getElementById("місце-область"); return е.disabled || е.options.length > 1; },
      null, { timeout: 30000 });
    if (await с.$eval("#місце-область", е => !е.disabled)) {
      const код = await с.$eval("#місце-область", е => [...е.options].find(о => о.textContent === "Житомирська область").value);
      await с.selectOption("#місце-область", код);
      await с.fill("#місце-пункт", "Бердичів");
      await с.waitForTimeout(1200);
      перевірити((await с.textContent("#місце-координати")).startsWith("Бердичів"), `${ш}: 02 область → населений пункт ставить місце`);
    } else перевірити(false, `${ш}: 02 перелік населених пунктів недоступний`);
    // Нове господарство — екран рівня програми: замість панелі господарства лише рейка вибору (З1, питання 2; Е1.2).
    перевірити(await с.$("#ff-список-господарств") !== null && !(await с.$(".ff-госп:not(.ff-рейка)")) && !!(await с.$(".ff-рейка")),
      `${ш}: 02 без панелі господарства, з рейкою вибору`);
    перевірити(await ширина() <= ш, `${ш}: 02 без прокрутки вбік`);
    await с.screenshot({ path: `${ТЕКА}/господарства_02_${ш}.png` });

    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("огляд"), { waitUntil: "load" });
    await с.waitForSelector("#увага-04 .а-кн", { timeout: 40000 });
    перевірити((await с.$$(".а-показники > div")).length === 3, `${ш}: 04 три показники`);
    await с.waitForTimeout(2500);
    перевірити((await с.$$("#карта-04 path.leaflet-interactive")).length > 0, `${ш}: 04 контури на карті`);
    перевірити(await с.$("#зміни-04 table, #зміни-04 .а-порожньо") !== null, `${ш}: 04 останні зміни`);
    перевірити(await ширина() <= ш, `${ш}: 04 без прокрутки вбік`);
    await с.screenshot({ path: `${ТЕКА}/господарства_04_${ш}.png` });

    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("наповнення"), { waitUntil: "load" });
    await с.waitForSelector("#маршрут-03 tr[data-крок]", { timeout: 40000 });
    перевірити((await с.$$("#маршрут-03 tr[data-крок]")).length === 6, `${ш}: 03 шість кроків маршруту`);
    перевірити(await с.$("#крок-03-дія") !== null, `${ш}: 03 наступний крок з дією`);
    await с.goto(АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURIComponent("паспорт"), { waitUntil: "load" });
    await с.waitForSelector("#форма-паспорт", { timeout: 15000 });
    перевірити(await с.$("#паспорт-зберегти") !== null, `${ш}: паспорт — форма місця`);
    перевірити(!помилки.length, `${ш}: без помилок сторінки ${помилки.join(" | ").slice(0, 200)}`);
    await с.close();
  }
  await б.close();
  console.log(погано ? "господарства: ПРОВАЛЕНО " + погано : "господарства: усе тримає");
  process.exit(погано ? 1 : 0);
})();
