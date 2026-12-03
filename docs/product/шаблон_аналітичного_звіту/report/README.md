# FieldFactor R4 · Еталонний аналітичний звіт

**DEMO_ONLY · R4 не прийнято. Десятисторінковий PDF відхилено Власником за змістом.**

Повний HTML 00–09 — головний еталон для подальшого приймання. Не використовувати скорочену друковану композицію як готовий звіт або основу передачі Codex.

- FieldFactor_Report.html — partial за замовчуванням.
- FieldFactor_Report_rich.html / FieldFactor_Report_minimal.html — окремі матеріалізовані режими зі спільного збирача.
- SOURCE_MANIFEST.json — Git blob SHA точних джерел і трьох виходів.
- build-report.mjs — спільний збирач трьох HTML.
- PRINT_DATA.json, FieldFactor_Report_print.html, build-print.mjs, render-pdf.py — збережені для історії відхиленого прототипу. Не використовувати для фінального друку.
- R4_QA.md — реальні результати і блокери.

У checkout цієї гілки з повною текою demo/ і pages/:
```sh
cd 'docs/product/шаблон_аналітичного_звіту/report'
node build-report.mjs
```
Node 22. Спочатку завершити реальний аудит повного інтерактивного HTML (desktop/mobile, фільтри, карти, переходи, CSV, offline). Після цього сформувати нове змістовне друковане представлення за Blueprint §15, а не відтворювати відхилений PDF. HTML не потребують мережевих ресурсів за задумом; реальний offline-аудит інтерактивних файлів ще BLOCKED. Не merge/deploy, R5 після приймання.
