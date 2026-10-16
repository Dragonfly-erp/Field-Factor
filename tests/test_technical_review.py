"""Regression checks for the independent Windows release review."""
from pathlib import Path
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from app.core import installation as I, release_identity as V, release_package as R
from tests.test_installation_readiness import package, snapshot, write

ROOT = Path(__file__).resolve().parents[1]


class ReviewRegressions(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_bom_settings_keep_the_configured_port_in_app_and_installer(self):
        from app import main
        with socket.socket() as s:
            s.bind(('127.0.0.1', 0)); s.listen()
            settings = {'порт': s.getsockname()[1], 'відкривати_браузер': False}
            (self.root / 'налаштування.json').write_text(json.dumps(settings), 'utf-8-sig')
            self.assertEqual(I.read_settings(self.root), settings)
            with self.assertRaisesRegex(RuntimeError, 'Stop the running'):
                R._require_stopped(self.root)
            with patch.dict(os.environ, PORT=''):
                with patch.object(I, 'running_identity', return_value={}):
                    with self.assertRaisesRegex(RuntimeError, str(s.getsockname()[1])):
                        main.запустити(str(self.root))

    def test_broken_settings_never_silently_become_defaults(self):
        from app import main
        for text in ['{broken', '[]']:
            write(self.root, 'налаштування.json', text)
            with self.assertRaisesRegex(ValueError, 'налаштування'):
                R._require_stopped(self.root)
            with self.assertRaisesRegex(ValueError, 'налаштування'):
                main.запустити(str(self.root))

    def test_public_identity_hides_paths_but_rejects_another_installation(self):
        a = I.identity(self.root, {}, 8761)
        b = I.public_identity(a)
        self.assertNotIn('installation_root', b)
        self.assertNotIn('data_root', b)
        self.assertNotIn(str(self.root), json.dumps(b))
        self.assertTrue(I.same_installation(a, b))
        self.assertFalse(I.same_installation(I.identity(self.root / 'other', {}), b))
        self.assertFalse(I.same_installation(I.identity(self.root, {'тека_результатів': 'other'}), b))

    def test_release_markers_override_preserved_git_metadata(self):
        write(self.root, '.git/HEAD', 'old git metadata')
        for name, text in [('RELEASE_COMMIT.txt', 'b' * 40), ('RELEASE_MANIFEST.json', json.dumps({'commit': 'b' * 40}))]:
            write(self.root, name, text)
        with patch.object(V.subprocess, 'run', side_effect=AssertionError('must use release passport')):
            self.assertEqual(V.code_commit(self.root), 'b' * 40)
        (self.root / '.git/HEAD').unlink()
        (self.root / '.git').rmdir()
        self.assertEqual(V.code_commit(self.root), 'b' * 40)

    def test_broken_release_identity_never_falls_back_to_git(self):
        write(self.root, 'RELEASE_COMMIT.txt', 'b' * 40)
        with self.assertRaises(ValueError): V.code_commit(self.root)
        write(self.root, 'RELEASE_MANIFEST.json', json.dumps({'commit': 'a' * 40}))
        with self.assertRaises(ValueError): V.code_commit(self.root)

    def test_unmanifested_test_file_rejected_before_target_writes(self):
        new, target = self.root / 'new', self.root / 'target'
        package(new, 'b' * 40); package(target, 'a' * 40)
        write(new, 'tests/stray.py', 'untrusted test code')
        before = snapshot(target)
        with self.assertRaisesRegex(ValueError, 'Unmanifested'):
            R.install(new, target, self.root / 'backup', 'b' * 40)
        self.assertEqual(snapshot(target), before)
        self.assertFalse((self.root / 'backup').exists())

    def test_privacy_guard_outside_git_cannot_return_empty_success(self):
        checkout = self.root / 'checkout'
        folder = checkout / 'перевірки'; folder.mkdir(parents=True)
        guard = folder / 'дані_в_git.py'
        shutil.copy2(ROOT / 'перевірки/дані_в_git.py', guard)
        env = dict(os.environ, FF_PRIVATE_ROOT=str(self.root / 'absent'), GIT_CEILING_DIRECTORIES=str(self.root))
        result = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(guard), '--усе'], env=env,
                                cwd=checkout, capture_output=True, text=True, encoding='utf-8')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Git-перевірка не виконана', result.stderr)
        self.assertNotIn('не знайдено.', result.stdout)

    def test_startup_error_is_readable_without_traceback(self):
        shutil.copy2(ROOT / 'start.py', self.root / 'start.py')
        write(self.root, 'app/__init__.py', '')
        write(self.root, 'app/main.py', "def запустити(base):\n    raise RuntimeError('Порт зайнятий')\n")
        result = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(self.root / 'start.py')],
                                capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(result.returncode, 1)
        self.assertIn('Порт зайнятий', result.stderr)
        self.assertNotIn('Traceback', result.stderr)

    if os.name == 'nt':
        def test_runtime_builder_refuses_a_stamped_release_before_network_or_writes(self):
            setup = self.root / 'setup'; setup.mkdir()
            script = setup / 'build_runtime.ps1'
            shutil.copy2(ROOT / 'setup/build_runtime.ps1', script)
            write(self.root, 'RELEASE_COMMIT.txt', 'b' * 40)
            write(self.root, 'runtime/python.exe', 'must survive')
            before = snapshot(self.root)
            powershell = str(Path(os.environ['SystemRoot']) / 'System32/WindowsPowerShell/v1.0/powershell.exe')
            result = subprocess.run([powershell, '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File', str(script)],
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(snapshot(self.root), before)


if __name__ == '__main__':
    unittest.main()
