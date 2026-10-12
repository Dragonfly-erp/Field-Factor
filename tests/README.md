# Node-перевірки фронтенду

`tests/*.js` запускаються локальним Node.js без npm-пакетів:

```bash
node tests/check_screen03_preplanning_guard.js
```

Це source/structure guard для Screen 03; він не замінює browser verification.
Перевірено з Node.js `24.18.0`; runtime має підтримувати `node:assert/strict`
і ES2022 (`Array.at`).

## Браузерна перевірка картки D1

`check_screen03_card_in_a_real_browser.js` — єдина сторожа тут, яка
піднімає СПРАВЖНІЙ Chromium. Решта ганяє ті самі рендери в Node-VM і
перевіряє розмітку; «нуль не подано втратою» — твердження про КОЛІР, а
колір народжується в рушії стилів, не в рядку HTML.

Їй потрібні `playwright`, Chromium і payload ЖИВОГО API:

```bash
FF_CARD_PAYLOAD=/шлях/до/поле_api.json FF_SEASON=2025 FF_MASK=58 \
  node tests/check_screen03_card_in_a_real_browser.js
```

Без чогось із трьох вона повідомляє `NOT RUN` з кодом 0. Це **не PASS**
і не доказ приймання. Повного продуктового переходу поле → сезон →
складова вона не робить: для нього потрібне середовище зі зібраними
екранами 01-04.
