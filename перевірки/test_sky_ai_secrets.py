"""Windows credential round trip uses a synthetic temporary pilot target."""

import os
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch
from uuid import uuid4

from app.core.sky_core_ai.secrets import (
    SecretUnavailable, delete_api_key, get_api_key, has_api_key, main, set_api_key,
)


@unittest.skipUnless(os.name == "nt", "Windows Credential Manager only")
class PilotCredentialTests(unittest.TestCase):
    def test_synthetic_round_trip_and_cleanup(self):
        target = "FieldFactor/SKY_CORE_AI/test/" + uuid4().hex
        self.addCleanup(delete_api_key, target=target)
        self.assertFalse(has_api_key(target=target))
        with self.assertRaises(SecretUnavailable):
            get_api_key(target=target)
        value = "synthetic-key-for-credential-test"
        set_api_key(value, target=target)
        self.assertTrue(has_api_key(target=target))
        self.assertEqual(get_api_key(target=target), value)
        self.assertTrue(delete_api_key(target=target))
        self.assertFalse(has_api_key(target=target))

    def test_rejects_outside_namespace_and_whitespace(self):
        with self.assertRaises(ValueError):
            get_api_key(target="OtherApp/example")
        with self.assertRaises(ValueError):
            set_api_key(" synthetic ", target="FieldFactor/SKY_CORE_AI/test/example")

    def test_hidden_prompt_does_not_echo_key(self):
        fake = "synthetic-secret-never-print"
        output = StringIO()
        with patch("app.core.sky_core_ai.secrets.getpass.getpass", side_effect=[fake, fake]), \
             patch("app.core.sky_core_ai.secrets.set_api_key") as store, \
             patch("app.core.sky_core_ai.secrets.sys.stdin.isatty", return_value=True), \
             redirect_stdout(output):
            self.assertEqual(main(["set"]), 0)
        store.assert_called_once_with(fake)
        self.assertNotIn(fake, output.getvalue())

    def test_rejects_noninteractive_key_entry(self):
        with patch("app.core.sky_core_ai.secrets.sys.stdin.isatty", return_value=False), \
             patch("app.core.sky_core_ai.secrets.getpass.getpass") as prompt:
            with self.assertRaises(RuntimeError):
                main(["set"])
        prompt.assert_not_called()


if __name__ == "__main__":
    unittest.main()
