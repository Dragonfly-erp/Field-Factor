# Node-перевірки фронтенду

`tests/*.js` запускаються локальним Node.js без npm-пакетів:

```bash
node tests/check_screen03_preplanning_guard.js
```

Це source/structure guard для Screen 03; він не замінює browser verification.
Перевірено з Node.js `24.18.0`; runtime має підтримувати `node:assert/strict`
і ES2022 (`Array.at`).
