"""Report the installed release, even when preserved Git metadata is older."""
import json
from pathlib import Path
import re
import subprocess


def code_commit(root):
    root = Path(root)
    marker, passport = root / 'RELEASE_COMMIT.txt', root / 'RELEASE_MANIFEST.json'
    if marker.exists() or passport.exists():
        try:
            commit = marker.read_text('utf-8-sig').strip()
            manifest = json.loads(passport.read_text('utf-8-sig'))
        except (OSError, ValueError) as error:
            raise ValueError('Неповний або пошкоджений паспорт випуску.') from error
        if not re.fullmatch(r'[0-9a-f]{40}', commit) or manifest.get('commit') != commit:
            raise ValueError('Неузгоджений паспорт випуску; версію не можна підмінити Git HEAD.')
        return commit
    if not (root / '.git').exists():
        return None
    try:
        return subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=root, check=True,
                              capture_output=True, text=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None
