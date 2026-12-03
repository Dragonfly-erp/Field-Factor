# FieldFactor R4 · Еталонний аналітичний звіт

**DEMO_ONLY · проміжна редакція R4, не прийнята.**

- FieldFactor_Report.html — partial за замовчуванням.
- FieldFactor_Report_rich.html / FieldFactor_Report_minimal.html — окремі матеріалізовані режими зі спільного збирача.
- SOURCE_MANIFEST.json — Git blob SHA точних джерел і трьох виходів.
- PRINT_DATA.json — зафіксований друкований зріз partial / 2026 / усе господарство.
- FieldFactor_Report_print.html — самостійна друкована композиція 00–09; не скриншоти вкладок.
- build-report.mjs / build-print.mjs — збирачі; render-pdf.py — відтворення PDF.
- R4_QA.md — реальні результати і блокери.

У checkout цієї гілки з повною текою demo/ і pages/:
```sh
cd 'docs/product/шаблон_аналітичного_звіту/report'
node build-report.mjs
node build-print.mjs
python render-pdf.py
```
Node 22; Python + Playwright і Chromium (за замовчуванням /usr/bin/chromium, змінити через CHROMIUM_PATH). Результат FieldFactor_Report_R4.pdf. Друкований зріз прив'язаний до blob 5b7ce4adbf91a638387227c12a5780b6f736c813; якщо змінюється вхід, потрібно відтворити та звірити PRINT_DATA.json, а не вважати його новим живим зрізом. HTML не потребують мережевих ресурсів за задумом; реальний offline-аудит інтерактивних файлів ще BLOCKED. Не merge/deploy, R5 після приймання.
