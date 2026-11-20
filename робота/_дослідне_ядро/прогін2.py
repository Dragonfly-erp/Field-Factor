"""Другий пакет польових КВ (поки без графа): факти, вибір, кандидати.

Команда: runtime/python.exe "робота/_дослідне_ядро/прогін2.py"
Виходи: виходи/другий_пакет.{md,json}. Код виходу 0 — усі очікування збіглися.
"""
import json
import sys
import traceback
from pathlib import Path

КОРІНЬ = Path(__file__).resolve().parent
sys.path.insert(0, str(КОРІНЬ))

from yadro.kv_pershi import Журнал  # noqa: E402
from yadro import kv_fakty, kv_vybir, kv_kandydaty  # noqa: E402

from yadro import kv_hraf  # noqa: E402  — обов'язковий модуль: його відсутність має валити прогін
ГРАФ = kv_hraf.ЦЕЙ


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ж = Журнал()
    збої_коду = []
    for модуль in (kv_fakty.ЦЕЙ, kv_vybir.ЦЕЙ, kv_kandydaty.ЦЕЙ, ГРАФ):
        for кв in модуль:
            try:
                кв(ж)
            except Exception:  # збій коду КВ — окремий видимий результат, не мовчки
                збої_коду.append((кв.__name__, traceback.format_exc(limit=3)))
    р = ж.рядки
    провал = [x for x in р if not x["ок"]]
    перевірки = [x for x in р if x.get("тип") != "оголошення"]
    вих = КОРІНЬ / "виходи"
    вих.mkdir(exist_ok=True)
    md = ["# Другий пакет польових КВ · фактичний прогін", "",
          f"Перевірок: {len(перевірки)}; збіглося: {len(перевірки) - len(провал)}; відхилень: {len(провал)}; "
          f"оголошень (не перевірки): {len(р) - len(перевірки)}; збоїв коду: {len(збої_коду)}.", ""]
    for н, т in збої_коду:
        md += [f"**Збій коду {н}:**", "```", т, "```"]
    md += ["| КВ | перевірка | очікували | отримали | відхилення | одиниця | ок | причина |",
           "|---|---|---|---|---|---|---|---|"]
    for x in р:
        md.append(f"| {x['кв']} | {x['що']} | {x['очік']} | {x['отрим']} | {x['відх']} | {x['одиниця']} | "
                  f"{'так' if x['ок'] else 'НІ'} | {x['причина']} |")
    (вих / "другий_пакет.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (вих / "другий_пакет.json").write_text(json.dumps(р, ensure_ascii=False, indent=1), encoding="utf-8")
    # покриття 47 польових КВ: усі 53 мінус господарські 15,24,26,28,29,33
    ф_перший = вих / "перший_пакет.json"
    перший = json.loads(ф_перший.read_text(encoding="utf-8")) if ф_перший.exists() else []
    # КВ вважається виконаним, лише якщо має ≥1 справжню перевірку (не оголошення) і жодного відхилення
    за_кв: dict = {}
    for x in р + перший:
        if x["кв"].startswith("КВ-") and x.get("тип") != "оголошення":
            за_кв.setdefault(x["кв"], []).append(x["ок"])
    викон = {к for к, v in за_кв.items() if v and all(v)}
    потрібні = {f"КВ-{i:02d}" for i in range(1, 54)} - {f"КВ-{i:02d}" for i in (15, 24, 26, 28, 29, 33)}
    нема = sorted(потрібні - викон)
    md += ["", f"Покриття 47 польових КВ (за журналами двох пакетів): виконано {len(потрібні & викон)} із {len(потрібні)}; "
               f"бракує: {нема or 'немає'}."]
    (вих / "другий_пакет.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("\n".join(l for l in md if "| так |" not in l))
    return 1 if (провал or збої_коду or нема or not ф_перший.exists()) else 0


if __name__ == "__main__":
    sys.exit(main())
