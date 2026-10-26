# -*- coding: utf-8 -*-
"""Сторожа: реєстр механізмів є і ВИМКНЕНИЙ (план робочого фактора, F4).

90 механізмів серпневого реєстру по 16 сигналах — tracked даними без
власних чисел; `enabled = False`; жоден модуль розрахунку (атоми,
тлумачення, полиці, гроші, напрями) реєстр не імпортує; контракт атома
оголошує глибину механізмів вимкненою. Вмикання — лише окремим GO.
"""
import json
import os
import re
import sys
import unittest

КОРІНЬ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, КОРІНЬ)

from app.core.атоми import механізми_реєстр as МР, контракт as К  # noqa: E402


class РеєстрМеханізмів(unittest.TestCase):
    def setUp(self):
        self.р = МР.прочитати()

    def test_90_механізмів_16_сигналів_як_у_джерелі(self):
        self.assertEqual(self.р["mechanisms"], 90)
        self.assertEqual(self.р["signals"], 16)
        ід = [з["mechanism_id"] for з in self.р["records"]]
        self.assertEqual(len(ід), len(set(ід)), "ідентифікатор механізму унікальний")
        with open(os.path.join(КОРІНЬ, МР.ДЖЕРЕЛО), encoding="utf-8") as ф:
            текст = ф.read()
        оголошено = {м.group(1): int(м.group(2)) for м in
                     re.finditer(r"^\| №\d+ \| `([A-Z0-9_]+)` \| (\d+) \|", текст, flags=re.M)}
        за_сигналом = {}
        for з in self.р["records"]:
            за_сигналом[з["signal_key"]] = за_сигналом.get(з["signal_key"], 0) + 1
        self.assertEqual(за_сигналом, оголошено, "лічба механізмів збігається з таблицею сигналів джерела")

    def test_знімок_відтворюється_з_джерела(self):
        self.assertEqual(МР.побудувати(КОРІНЬ), self.р)

    def test_вимкнено(self):
        self.assertFalse(МР.УВІМКНЕНО)
        self.assertFalse(self.р["enabled"])
        self.assertFalse(МР.стан()["enabled"])
        self.assertFalse(К.специфікація().get("mechanism_depth_is_enabled"))

    def test_жоден_модуль_розрахунку_не_читає_реєстр(self):
        власний = os.path.abspath(МР.__file__)
        # Кошик графа (Е3.1) читає реєстр лише щоб завести механізми вузлами без сил — контракт етапу 3,
        # §11, погоджений Власником 25.10. Розрахунки, полиці, гроші й збирач реєстру не читають.
        вузли = os.path.abspath(os.path.join(КОРІНЬ, "app", "core", "атоми", "кошик.py"))
        чіпають = []
        for корінь, _, файли in os.walk(os.path.join(КОРІНЬ, "app")):
            for ім in файли:
                шлях = os.path.join(корінь, ім)
                if not ім.endswith(".py") or os.path.abspath(шлях) in (власний, вузли):
                    continue
                with open(шлях, encoding="utf-8") as ф:
                    if "механізми_реєстр" in ф.read():
                        чіпають.append(os.path.relpath(шлях, КОРІНЬ))
        self.assertEqual(чіпають, [], "реєстр вимкнений — його ніхто не імпортує")

    def test_вузли_графа_без_сил(self):
        """Механізми як вузли загального графа (Е3.1): назва, сигнал, роль — і жодного числа сили. Механізми
        Constellation (Е3.2) — у тому самому переліку, теж без сил; їхні описи цитують дослідження."""
        from app.core.атоми import кошик as К
        механізми, _ = К.засів_знань()
        реєстр = [з for з in механізми["записи"] if з["дані"]["походження"] == "реєстр FieldFactor"]
        self.assertEqual((len(реєстр), механізми["записів"]), (90, 100))
        for з in механізми["записи"]:
            д = з["дані"]
            self.assertEqual((д["сили"], д["для_рішень"]), (К.СИЛИ, "ні"), д["код"])
        for з in реєстр:
            for значення in з["дані"].values():
                if isinstance(значення, str):
                    self.assertNotRegex(значення, r"\d+[.,]\d+", "%s несе число" % з["дані"]["код"])

    def test_без_власних_чисел(self):
        for з in self.р["records"]:
            for ключ in ("role", "force_mapping"):
                self.assertNotRegex(з[ключ], r"\d+[.,]\d+", "%s несе число" % з["mechanism_id"])


if __name__ == "__main__":
    unittest.main()
