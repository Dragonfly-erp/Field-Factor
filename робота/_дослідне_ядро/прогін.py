"""Відтворюваний запуск дослідного ядра (перший пакет: КВ-01, 04, 06, 30, 32).

Команда (з кореня проєкту):
    python "робота/_дослідне_ядро/прогін.py"
Виходи: робота/_дослідне_ядро/виходи/перший_пакет.{md,json}. Код виходу 0 — усі очікування збіглися.
Лише стандартна бібліотека. Нічого поза цією текою не читає й не пише.
"""
import hashlib
import json
import sys
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent
sys.path.insert(0, str(КОРІНЬ))

from yadro.kv_pershi import ПЕРШІ, Журнал, ЗАПИСИ  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ж = Журнал()
    for кв in ПЕРШІ:
        кв(ж)
    вих = КОРІНЬ / "виходи"
    вих.mkdir(exist_ok=True)
    р = ж.рядки
    провал = [x for x in р if not x["ок"]]
    md = ["# Перший пакет дослідного ядра · фактичний прогін", "",
          f"Перевірок: {len(р)}; збіглося: {len(р) - len(провал)}; відхилень: {len(провал)}.", "",
          "| КВ | перевірка | очікували | отримали | відхилення | одиниця | ок | причина |",
          "|---|---|---|---|---|---|---|---|"]
    for x in р:
        md.append(f"| {x['кв']} | {x['що']} | {x['очік']} | {x['отрим']} | {x['відх']} | {x['одиниця']} | "
                  f"{'так' if x['ок'] else 'НІ'} | {x['причина']} |")
    (вих / "перший_пакет.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (вих / "перший_пакет.json").write_text(json.dumps(р, ensure_ascii=False, indent=1), encoding="utf-8")
    for ім, зап in ЗАПИСИ.items():
        (вих / f"кв32_{ім}.json").write_text(json.dumps(зап, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\n".join(md))
    return 1 if провал else 0


if __name__ == "__main__":
    sys.exit(main())
