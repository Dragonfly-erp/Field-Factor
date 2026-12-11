# -*- coding: utf-8 -*-
"""Підключення Anthropic до стенду: переклад історії й відповіді без мережі й без грошей (виклик підміняється)."""
import io
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from ai.стенд import моделі as М


class _Відп(io.BytesIO):
    def __enter__(self): return self
    def __exit__(self, *a): return False


class ТестAnthropic(unittest.TestCase):
    def test_історія_в_формат_anthropic(self):
        блоки = [{"type": "thinking", "thinking": "", "signature": "s"},
                 {"type": "tool_use", "id": "t1", "name": "a", "input": {}}, {"type": "tool_use", "id": "t2", "name": "b", "input": {}}]
        сист, м = М._в_anthropic([
            {"role": "system", "content": "правила"}, {"role": "user", "content": "завдання"},
            {"role": "assistant", "content": блоки},
            {"type": "function_call_output", "call_id": "t1", "output": "1"},
            {"type": "function_call_output", "call_id": "t2", "output": "2"}])
        self.assertEqual(сист, "правила")
        self.assertEqual([x["role"] for x in м], ["user", "assistant", "user"])
        self.assertEqual(м[1]["content"], блоки)                      # блоки міркування — без змін
        self.assertEqual([b["tool_use_id"] for b in м[2]["content"]], ["t1", "t2"])   # обидва результати в одному ході

    def test_виклик_і_відповідь(self):
        ввід = {}
        def підміна(req, timeout=0):
            ввід["тіло"] = json.loads(req.data)
            ввід["заг"] = {к.lower(): в for к, в in req.header_items()}
            return _Відп(json.dumps({"model": "claude-opus-5-5", "stop_reason": "tool_use",
                                     "content": [{"type": "tool_use", "id": "x", "name": "t", "input": {"a": 1}}],
                                     "usage": {"input_tokens": 1000, "output_tokens": 100}}).encode())
        інстр = [{"type": "function", "name": "t", "description": "д", "strict": False,
                  "parameters": {"type": "object", "properties": {}}}]
        with mock.patch.object(М, "ключ", return_value="ТЕСТОВИЙ"), mock.patch.object(М.urllib.request, "urlopen", підміна):
            в = М._anthropic("claude-opus-5-5", [{"role": "system", "content": "с"}, {"role": "user", "content": "в"}],
                             інстр, None, {"type": "function", "name": "t"}, 2000, "low")
        т = ввід["тіло"]
        self.assertNotIn("tool_choice", т)                            # примусовий вибір Opus 5.5 відхиляє
        self.assertNotIn("thinking", т)
        self.assertEqual(т["output_config"]["effort"], "low")
        self.assertEqual(т["tools"][0]["input_schema"], {"type": "object", "properties": {}})
        self.assertEqual(ввід["заг"]["x-api-key"], "ТЕСТОВИЙ")
        self.assertEqual(в.виклики, [{"name": "t", "arguments": '{"a": 1}', "call_id": "x"}])
        self.assertEqual(в.стан, "completed")
        self.assertAlmostEqual(М.вартість("claude-opus-5-5", в.токени), 0.006, places=4)   # 1000×4 + 100×20 за мільйон

    def test_відмова_постачальника_не_падає(self):
        err = М.urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b'{"error":"bad key"}'))
        with mock.patch.object(М, "ключ", return_value="к"), mock.patch.object(М.urllib.request, "urlopen", side_effect=err):
            в = М._anthropic("claude-opus-5-5", [{"role": "user", "content": "в"}], None, None, None, 100, "low")
        self.assertEqual(в.стан, "помилка")
        self.assertIn("401", в.причина)


if __name__ == "__main__":
    unittest.main()
