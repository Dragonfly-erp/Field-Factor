# -*- coding: utf-8 -*-
"""Проба Р22 на синтетичному прийнятому та первинному році."""
import json
from pathlib import Path
import tempfile
import unittest

from app.core.аналітика_поля.ядро import первинний_факт_р22


class ПервиннаІсторіяР22(unittest.TestCase):
    def test_культура_гібрид_рік_і_підстава_збігаються(self):
        with tempfile.TemporaryDirectory() as tmp:
            корінь = Path(tmp)
            рядок = {"культура": "Ріпак озимий", "гібрид": "Тест CL",
                     "статус": "записано", "джерело": "синтетичний облік"}
            для_запису = {"роки": {"2025": рядок}}
            for назва in ("первинний", "прийнятий"):
                шлях = корінь / назва / "господарство" / "поле" / "історія" / "загальне.json"
                шлях.parent.mkdir(parents=True)
                шлях.write_text(json.dumps(для_запису, ensure_ascii=False), encoding="utf8")
            args = (корінь / "первинний", корінь / "прийнятий", "господарство", "поле", 2026)
            producer = {"модуль": "синтетична_перевірка", "код_sha256": "0" * 64}
            факт = первинний_факт_р22(*args, "ріпак 2025 — Тест CL; умовний ризик", producer)
            self.assertEqual(факт["твердження"]["код"], "історія.Р22_гібрид_CL")
            self.assertEqual(факт["твердження"]["значення"]["рік"], 2025)
            self.assertEqual(факт["джерела"][0]["source_id"], "поле/історія/загальне.json#роки/2025")
            self.assertIsNone(первинний_факт_р22(*args, "Виміряна стійкість", producer))
            для_запису["роки"]["2025"]["гібрид"] = "Інший"
            прийнятий = корінь / "прийнятий" / "господарство" / "поле" / "історія" / "загальне.json"
            прийнятий.write_text(json.dumps(для_запису, ensure_ascii=False), encoding="utf8")
            self.assertIsNone(первинний_факт_р22(*args, "ріпак 2025 — Тест CL; умовний ризик", producer))
            прийнятий.write_text(json.dumps({"роки": []}, ensure_ascii=False), encoding="utf8")
            self.assertIsNone(первинний_факт_р22(*args, "ріпак 2025 — Тест CL; умовний ризик", producer))


if __name__ == "__main__":
    unittest.main()
