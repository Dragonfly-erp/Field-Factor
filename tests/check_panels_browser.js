// Браузерна перевірка рамки програми — двох лівих панелей (план «стиль A», К1, 22.10.2026).
// Замінює перевірку меню вгорі (Е8, 21.10). На кожній сторінці:
//   - є загальна панель з пунктами Господарства · Довідники · Інструменти · Робоча черга · Мій тиждень
//     і «Налаштування» внизу (контракт 25.10, Е1.2);
//   - панель господарства є на сторінках господарства; на сторінках рівня програми замість неї —
//     компактна рейка вибору господарства (З1, питання 2): значок розділу відкриває вибір господарства;
//   - порядок розділів господарства — Огляд · Поля · Дані · Аналітика · Звіти · Планування · Кабінет (DEC-088);
//   - активний пункт той, що належить сторінці; меню вгорі немає; жодних помилок;
//   - немає горизонтальної прокрутки на 1440 px.
// Далі — єдине господарство: меню й вміст «Планування» належать одному господарству,
// згортання панелей зберігається, а знімки 1440 і 1920 лягають у теку знімків.
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_panels_browser.js [тека_знімків]
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерну перевірку панелей не виконано");
  process.exit(0);
}
const fs = require("fs");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ТЕКА = process.argv[2] || require("os").tmpdir();
const РОЗДІЛИ = ["Огляд", "Поля", "Дані", "Аналітика", "Звіти", "Планування", "Кабінет"];
// [сторінка, чи є панель господарства, очікуваний активний пункт]
const СТОРІНКИ = [
  ["/", false, "Господарства"], ["/довідники", false, "Довідники"], ["/налаштування", false, "Налаштування"],
  ["/метод", false, "Інструменти"], ["/джерела", false, "Інструменти"], ["/продукти", false, "Довідники"],
  ["/інструменти", false, "Інструменти"], ["/#/справи", false, "Робоча черга"], ["/#/тиждень", false, "Мій тиждень"],
  ["#огляд", true, "Огляд"], ["#поля", true, "Поля"], ["#дані", true, "Дані"], ["#аналітика", true, "Аналітика"],
  ["/таблиця-історії", true, "Дані"],
  ["/погода", true, "Дані"], ["/онбординг", true, "Дані"], ["/аналізи", true, "Дані"],
  ["/фактор-поля", true, "Аналітика"], ["/гроші", true, "Аналітика"], ["#звіти", true, "Звіти"],
  ["#планування", true, "Планування"], ["/довідники-господарства", true, null],
  ["/нормалізація", true, "Інструменти"], ["/відбір", true, "Інструменти"], ["/карта", true, "Інструменти"],
  ["/точне", true, "Інструменти"],
];

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + encodeURIComponent("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(0);
  }
  const усі = (картотека.господарства || []).slice().sort((а, б_) => (б_.поля || []).length - (а.поля || []).length);
  const г = усі[0];
  const інше = усі.find(х => х.ключ !== г.ключ && (х.поля || []).length);
  const б = await chromium.launch({ executablePath: CHROME });
  const с = await б.newPage({ viewport: { width: 1440, height: 900 } });
  await с.addInitScript(г_ => {
    if (!sessionStorage.getItem("ff.тест.ініт")) {
      sessionStorage.setItem("ff.тест.ініт", "1");
      localStorage.setItem("ff.господарство", JSON.stringify({ключ: г_.ключ, назва: г_.назва}));
      localStorage.removeItem("ff.панель.2.загальна");
      localStorage.removeItem("ff.панель.2.господарства");
    }
  }, г);
  let погано = 0;
  const адреса = ш => ш.startsWith("#") ? АДРЕСА + "/#" + encodeURIComponent(г.ключ) + "/" + encodeURI(ш.slice(1))
    : АДРЕСА + encodeURI(ш);
  for (const [ш, з_госп, активний] of СТОРІНКИ) {
    const помилки = [];
    с.removeAllListeners("pageerror");
    с.on("pageerror", e => помилки.push(String(e)));
    await с.goto(адреса(ш), { waitUntil: "load" });
    await с.waitForTimeout(1200);
    const р = await с.evaluate(() => ({
      загальна: [...document.querySelectorAll(".ff-загальна .ff-пункт span")].map(х => х.textContent.trim()),
      госп: !!document.querySelector(".ff-госп:not(.ff-рейка)"),
      рейка: !!document.querySelector(".ff-рейка.згорнута"),
      розділи: [...document.querySelectorAll(".ff-госп:not(.ff-рейка) .ff-пункт span")].map(х => х.textContent.trim()),
      активні: [...document.querySelectorAll(".ff-панелі .ff-пункт.є span")].map(х => х.textContent.trim()),
      верх: !!document.querySelector("header.ff-верх"),
      ширина: document.documentElement.scrollWidth,
      згорнута_госп: !!document.querySelector(".ff-госп.згорнута"),
    }));
    const вади = [];
    if (р.загальна.join("|") !== "Господарства|Довідники|Інструменти|Робоча черга|Мій тиждень|Налаштування") вади.push("загальна: " + р.загальна.join(","));
    // Слово Власника 29.10.2026: обране господарство — панель його розділів скрізь, розгорнута, з підписами.
    if (!р.госп) вади.push("немає панелі обраного господарства");
    if (р.рейка) вади.push("вузька рейка замість панелі обраного господарства");
    if (р.розділи.join("|") !== РОЗДІЛИ.join("|")) вади.push("розділи: " + р.розділи.join(","));
    if (р.згорнута_госп) вади.push("панель господарства згорнута за замовчуванням");
    if (активний && !р.активні.includes(активний)) вади.push("активний не «" + активний + "»: " + (р.активні.join(",") || "—"));
    const очікувані = активний ? 1 + (з_госп && РОЗДІЛИ.includes(активний) ? 1 : 0) : (з_госп ? 1 : 0);
    if (р.активні.length !== очікувані) вади.push("активних пунктів " + р.активні.length + ", треба " + очікувані);
    if (з_госп && РОЗДІЛИ.includes(активний) && !р.активні.includes("Господарства")) вади.push("не підсвічено «Господарства»");
    if (р.верх) вади.push("лишилось меню вгорі");
    if (р.ширина > 1440) вади.push("ширина " + р.ширина);
    if (помилки.length) вади.push("помилки: " + помилки.join(" | ").slice(0, 200));
    if (вади.length) погано++;
    console.log((вади.length ? "ПОГАНО" : "ок   ") + " " + ш.padEnd(24) + " активний: " + (р.активні.join(", ") || "—")
      + (вади.length ? " · " + вади.join(" · ") : ""));
  }

  // Одне господарство: «Планування» інших господарств не підміняє.
  if (інше) {
    await с.goto(АДРЕСА + "/планування?господарство=" + encodeURIComponent(інше.ключ), { waitUntil: "load" });
    await с.waitForFunction(() => typeof Е !== "undefined" && Е.обране, null, { timeout: 30000 }).catch(() => {});
    const р = await с.evaluate(() => ({
      панель: (document.querySelector("#ff-господарство b") || {}).textContent || null,
      // «Планування» з К12 — екран робочого простору: стара адреса веде туди з тим самим господарством.
      вміст: typeof Е !== "undefined" && Е.обране ? Е.обране.ключ : (typeof стан !== "undefined" ? стан.господарство : null),
      памʼять: JSON.parse(localStorage.getItem("ff.господарство") || "{}").ключ,
    }));
    const ок = р.вміст === інше.ключ && р.памʼять === інше.ключ && (р.панель === (інше.назва || інше.ключ));
    if (!ок) погано++;
    console.log((ок ? "ок   " : "ПОГАНО") + " одне господарство: панель «" + р.панель + "», вміст «" + р.вміст
      + "», пам'ять «" + р.памʼять + "»");
    await с.goto(адреса("#огляд"), { waitUntil: "load" });
    await с.waitForTimeout(800);
  }

  // Обране в переліку господарство: панель розділів веде в нього без повторного вибору.
  await с.goto(АДРЕСА + "/", { waitUntil: "load" });
  await с.waitForTimeout(1500);
  await с.click(`tr[data-ключ="${г.ключ}"]`);
  await с.waitForTimeout(800);
  await с.click('.ff-госп .ff-пункт[href$="/поля"]');
  await с.waitForTimeout(1500);
  const після_переліку = await с.evaluate(() => decodeURIComponent(location.hash));
  const перелік_ок = після_переліку.startsWith("#" + г.ключ + "/поля");
  if (!перелік_ок) погано++;
  console.log((перелік_ок ? "ок   " : "ПОГАНО") + " перелік → «Поля» обраного господарства → " + після_переліку.slice(0, 50));

  // Обидві панелі за замовчуванням розгорнуті; згортання зберігається між сторінками.
  const відкриті = await с.evaluate(() => getComputedStyle(document.documentElement).getPropertyValue("--ff-ліва").trim());
  if (відкриті !== "436px") { погано++; console.log("ПОГАНО панелі не розгорнуті за замовчуванням: " + відкриті); }
  await с.screenshot({ path: ТЕКА + "/панелі_поля_відкриті_1440.png" });
  await с.click('[data-згорт="господарства"]');
  await с.waitForTimeout(300);
  await с.goto(адреса("#огляд"), { waitUntil: "load" });
  await с.waitForTimeout(1500);
  const згорнута = await с.evaluate(() => !!document.querySelector(".ff-госп.згорнута")
    && getComputedStyle(document.documentElement).getPropertyValue("--ff-ліва").trim());
  if (згорнута !== "260px") { погано++; console.log("ПОГАНО згортання не зберіглось: " + згорнута); }
  else console.log("ок    панелі розгорнуті за замовчуванням (436 px); згортання зберігається (260 px)");
  await с.click('[data-згорт="господарства"]');
  await с.waitForTimeout(300);
  await с.screenshot({ path: ТЕКА + "/панелі_поля_1440.png" });
  await с.setViewportSize({ width: 1920, height: 1200 });
  await с.waitForTimeout(500);
  await с.screenshot({ path: ТЕКА + "/панелі_поля_1920.png" });
  await с.click('[data-згорт="загальна"]');
  await с.waitForTimeout(300);
  await с.click('[data-згорт="господарства"]');
  await с.waitForTimeout(300);
  await с.screenshot({ path: ТЕКА + "/панелі_згорнуті_1920.png" });
  await с.evaluate(() => { localStorage.removeItem("ff.панель.2.загальна"); localStorage.removeItem("ff.панель.2.господарства"); });
  await б.close();
  console.log(погано ? "панелі: ПРОВАЛЕНО " + погано : "панелі: усе тримає");
  process.exit(погано ? 1 : 0);
})();
