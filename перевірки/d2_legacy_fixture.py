"""Explicit pre-approval registry fixture for the original gate protocol tests.

R2.3 admission is exercised separately against the installed signed sources.
These tests still need a genuinely unsigned registry to verify rejection.
"""
from pathlib import Path
import tempfile
from app.core.напрями import профіль_сівби as profiles


def install():
    temp = tempfile.TemporaryDirectory()
    old = profiles.ФАЙЛ_РЕЄСТРУ
    path = Path(temp.name) / 'unsigned_registry.json'
    path.write_bytes(Path(old).read_bytes())
    profiles.ФАЙЛ_РЕЄСТРУ = str(path)
    profiles._КЕШ.clear()
    return temp, old


def restore(state):
    temp, old = state
    profiles.ФАЙЛ_РЕЄСТРУ = old
    profiles._КЕШ.clear()
    temp.cleanup()
