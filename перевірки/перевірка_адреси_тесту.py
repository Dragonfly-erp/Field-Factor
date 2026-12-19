"""Перевірка 19.12.2026: test.field-factor.com працює з ОКРЕМИМ проєктом Supabase, а не з живим.
Читає лише публічну сторінку входу (window.FF_AUTH.url). Запуск:
runtime/python.exe -X utf8 -B перевірки/перевірка_адреси_тесту.py
Код виходу 0 — тест на тестовій базі; 1 — тест дивиться на живу базу або адреса не прочитана."""
import re
import sys
import urllib.request

ЖИВИЙ = "wcgcikeeovzrjedgmrjp"
ТЕСТОВИЙ = "odgntzvjcztfsobrfyjx"
СТОРІНКИ = ["https://test.field-factor.com/cabinet/", "https://test.field-factor.com/"]


def main() -> int:
    знайдено = None
    for u in СТОРІНКИ:
        try:
            html = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "ff-check"}), timeout=30).read().decode("utf-8", "replace")
        except Exception as e:  # noqa: BLE001
            print(f"не вдалося прочитати {u}: {e}")
            continue
        m = re.search(r"FF_AUTH=\{url:\"([^\"]+)\"", html.replace("\\/", "/"))
        if m:
            знайдено = m.group(1)
            break
    if not знайдено:
        print("ПОМИЛКА: адресу бази на сторінці входу test. не знайдено")
        return 1
    if ЖИВИЙ in знайдено:
        print(f"ПОМИЛКА: test. використовує ЖИВУ базу: {знайдено}")
        return 1
    if ТЕСТОВИЙ not in знайдено:
        print(f"ПОМИЛКА: test. використовує невідомий проєкт: {знайдено}")
        return 1
    print(f"OK: test. працює з окремим тестовим проєктом ({ТЕСТОВИЙ})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
