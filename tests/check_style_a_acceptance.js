// Приймання перебудови «стиль A» (план «стиль A», К13). Лише читає:
//   57 можливостей з аудиту пакета — кожна ВІДКРИВАЄТЬСЯ на своєму новому місці без помилок сторінки
//   (це перевірка відкриття, не бізнес-сценаріїв: запис, ізоляцію господарств, переходи з контекстом
//   перевіряє tests/check_audit_23_10_browser.js — аудит реалізації 23.10, A16 / ревізія К6–К13, R13);
//   NOT RUN з FF_BROWSER_REQUIRED=1 — провал, а не пропуск;
//   старі адреси й закладки ведуть на нові екрани з тим самим господарством;
//   посилання всередині PDF звіту відкриваються;
//   18 екранів на 1440 і 1920 px — без прокрутки вбік, без «undefined / NaN / [object Object]» на екрані;
//   клавіатура: фокус видно, у кнопок і посилань є назви.
// Знімки 1920 px для звірки з PNG пакета — у теку з FF_SHOTS (якщо задано).
// Потрібні: запущена програма на 8756, Playwright і Chrome. Запуск:
//   NODE_PATH=<playwright/node_modules> node tests/check_style_a_acceptance.js
let chromium;
try { ({ chromium } = require("playwright")); } catch (_) {
  console.log("NOT RUN: Playwright не знайдено (NODE_PATH) — браузерне приймання не виконано");
  process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
}
const fs = require("fs");
const {вибрати_господарство, адреси} = require("./адреси_екранів");
const CHROME = process.env.FF_CHROME || "C:/Program Files/Google/Chrome/Application/chrome.exe";
const АДРЕСА = process.env.FF_URL || "http://127.0.0.1:8756";
const ЗНІМКИ = process.env.FF_SHOTS || "";
const е = encodeURIComponent;

(async () => {
  if (!fs.existsSync(CHROME)) { console.log("NOT RUN: немає Chrome (" + CHROME + ")"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0); }
  let картотека;
  try { картотека = await (await fetch(АДРЕСА + "/api/" + е("картотека"))).json(); } catch (_) {
    console.log("NOT RUN: програма на " + АДРЕСА + " не відповідає"); process.exit(process.env.FF_BROWSER_REQUIRED === "1" ? 1 : 0);
  }
  const г = await вибрати_господарство(АДРЕСА, картотека);
  const {гп, пр, ЕКРАНИ, МОЖЛИВОСТІ} = адреси(г);

  // Старі адреси й закладки → де мають опинитися (перевірка за адресою після переходів).
  const СТАРІ = [
    ["/планування з господарством", гп("/" + е("планування")), а => а.includes("/планування")],
    ["/звіти з господарством", гп("/" + е("звіти")), а => а.includes("/звіти") && а.startsWith("/#")],
    ["Налаштування#перерахунок", "/" + е("налаштування") + "#" + е("перерахунок"), а => а.includes("/дані/розрахунки")],
    ["Налаштування#звіт-збірка", "/" + е("налаштування") + "#" + е("звіт-збірка"), а => а.includes("/звіти/кандидат")],
    ["#…/дослідити", пр("дослідити"), а => а.includes("/аналітика/дослідити") || а.includes("/дослідити")],
    ["/аналітика-компас", гп("/" + е("аналітика-компас")), а => а.includes("/аналітика-компас")],
    ["/аналітика/звіт", гп("/" + е("аналітика") + "/" + е("звіт")), а => а.includes("/звіт")],
    ["/дослідити/ґрунт", гп("/" + е("дослідити") + "/" + е("ґрунт")), а => а.includes("ґрунт")],
    ["/простір", "/" + е("простір"), а => а.includes("/простір")]];

  const б = await chromium.launch({ executablePath: CHROME });
  let погано = 0;
  const перевірити = (умова, що) => { console.log((умова ? "ок    " : "ПОГАНО ") + що); if (!умова) погано++; };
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
    const в = await с.goto(АДРЕСА + адреса, { waitUntil: "load", timeout: 90000 });
    await с.waitForFunction(() => !/читаю|завантажую|Читаю дані/i.test((document.body.innerText || "").slice(0, 3000)), null, { timeout: 90000 }).catch(() => {});
    await с.waitForTimeout(1200);
    return в;
  };
  const вади = с => с.evaluate(() => {
    const т = document.body.innerText || "";
    return ["undefined", "NaN", "[object Object]"].filter(с_ => new RegExp("(^|[^A-Za-zА-Яа-я_])" + с_.replace(/[[\]]/g, "\\$&") + "($|[^A-Za-zА-Яа-я_])").test(т));
  });

  // 1. 18 екранів на 1920 і 1440. FF_ONLY=keys — лише клавіатура (повторний прогін).
  const ЛИШЕ = process.env.FF_ONLY || "";
  for (const [ш, в] of ЛИШЕ ? [] : [[1920, 1200], [1440, 900]]) {
    const с = await сторінка(ш, в);
    for (const [ід, адреса] of ЕКРАНИ) {
      await відкрити(с, адреса);
      if (ЗНІМКИ && ш === 1920) await с.screenshot({ path: ЗНІМКИ + "/" + ід + ".png" });
      const вбік = await с.evaluate(() => document.documentElement.scrollWidth > innerWidth + 1);
      const в_ = await вади(с);
      перевірити(!вбік && !в_.length && !с.помилки.length, `${ш}: екран ${ід}${вбік ? " — прокрутка вбік" : ""}${в_.length ? " — на екрані " + в_.join(", ") : ""}${с.помилки.length ? " — " + с.помилки[0] : ""}`);
    }
    await с.close();
  }

  // 2. 57 можливостей.
  const с = await сторінка(1440, 900);
  for (const [н, назва, адреса] of ЛИШЕ ? [] : МОЖЛИВОСТІ) {
    if (!адреса) continue;
    const в = await відкрити(с, адреса);
    const тіло = (await с.evaluate(() => (document.body.innerText || "").trim().length));
    перевірити(в && в.status() < 400 && тіло > 40 && !с.помилки.length, `можливість ${н}: ${назва}${с.помилки.length ? " — " + с.помилки[0] : ""}`);
  }
  // 41: PDF віддається, а посилання всередині PDF відкриваються.
  if (!ЛИШЕ) {
  const pdf = await fetch(АДРЕСА + гп("/" + е("звіти") + "/pdf"));
  const байти = Buffer.from(await pdf.arrayBuffer());
  перевірити(pdf.ok && байти.slice(0, 5).toString() === "%PDF-", "можливість 41: PDF");
  const посилання = [...new Set([...байти.toString("latin1").matchAll(/\/URI\s*\(([^)]*)\)/g)].map(м => м[1]))];
  const внутрішні = посилання.filter(п => п.startsWith("/") || п.startsWith(АДРЕСА));
  for (const п of внутрішні) {
    const в = await fetch(п.startsWith("/") ? АДРЕСА + п : п).catch(() => null);
    перевірити(в && в.ok, "посилання в PDF: " + decodeURIComponent(п).slice(0, 80));
  }
  console.log(`      у PDF посилань: ${посилання.length}, з них на програму: ${внутрішні.length}`);

  }
  // 3. Старі адреси.
  for (const [назва, адреса, умова] of ЛИШЕ ? [] : СТАРІ) {
    await відкрити(с, адреса);
    await с.waitForTimeout(800);
    const тепер = decodeURIComponent(new URL(с.url()).pathname + new URL(с.url()).hash);
    перевірити(умова(тепер) && !с.помилки.length, `стара адреса ${назва} → ${тепер.slice(0, 70)}`);
  }

  // 4. Клавіатура: фокус видно, у кнопок і посилань є назви.
  for (const [ід, адреса] of ЕКРАНИ) {
    await відкрити(с, адреса);
    const без_назви = await с.evaluate(() => [...document.querySelectorAll("button, a[href], [role=tab], select, input:not([type=hidden])")]
      .filter(х => х.offsetParent !== null)
      .filter(х => {
        const н = (х.getAttribute("aria-label") || х.getAttribute("title") || х.innerText || х.value || х.getAttribute("placeholder") || "").trim()
          || [...х.querySelectorAll("img[alt]")].map(і => і.alt).join("").trim()
          || (х.id && document.querySelector(`label[for="${CSS.escape(х.id)}"]`) ? "мітка" : "") || (х.closest("label") ? "мітка" : "");
        return !н;
      }).map(х => х.outerHTML.slice(0, 90)));
    let без_фокуса = 0, пройдено = 0;
    await с.evaluate(() => { if (document.activeElement) document.activeElement.blur(); }).catch(() => {});
    for (let і = 0; і < 12; і++) {
      await с.keyboard.press("Tab");
      const видно = await с.evaluate(() => {
        const а = document.activeElement;
        if (!а || а === document.body) return null;
        const ст = getComputedStyle(а);
        return (ст.outlineStyle !== "none" && parseFloat(ст.outlineWidth) > 0) || ст.boxShadow !== "none" || а.matches(":focus-visible") && ст.outlineStyle !== "none";
      }).catch(() => null);
      if (видно === null) continue;
      пройдено++;
      if (!видно) без_фокуса++;
    }
    перевірити(!без_назви.length && !без_фокуса, `клавіатура ${ід}: ${пройдено} кроків Tab${без_фокуса ? `, без видимого фокуса ${без_фокуса}` : ""}${без_назви.length ? `, без назви ${без_назви.length}: ${без_назви[0]}` : ""}`);
  }
  await б.close();
  console.log(погано ? `приймання: ПРОВАЛЕНО ${погано}` : "приймання: усе тримає");
  process.exit(погано ? 1 : 0);
})();
