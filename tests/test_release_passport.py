"""Behavioral checks: stale, dirty and extra build files cannot get a passport."""
import importlib.util
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('stamp_release', Path(__file__).parents[1] / 'setup/stamp_release.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ReleasePassportTest(unittest.TestCase):
    def test_verified_identity_and_rejections(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source, target = root / 'repo', root / 'build'
            (source / 'app').mkdir(parents=True)
            (source / 'start.py').write_text('print(1)', encoding='utf-8')
            (source / 'app/rules.json').write_text('{"value": 1}', encoding='utf-8')
            def run(*args):
                subprocess.run(['git', '-C', str(source), *args], check=True, capture_output=True)
            run('init'); run('add', '.')
            run('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-m', 'fixture')
            shutil.copytree(source, target, ignore=shutil.ignore_patterns('.git'))
            first = module.stamp(source, target)
            self.assertEqual(first['commit'], (target / 'RELEASE_COMMIT.txt').read_text().strip())
            (target / 'app/rules.json').write_text('{"value": 2}', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'does not match'):
                module.stamp(source, target)
            shutil.copyfile(source / 'app/rules.json', target / 'app/rules.json')
            (target / 'app/extra.py').write_text('unexpected', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'Unexpected'):
                module.stamp(source, target)
            (target / 'app/extra.py').unlink()
            (source / 'start.py').write_text('print(2)', encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'not clean'):
                module.stamp(source, target)


if __name__ == '__main__':
    unittest.main()
