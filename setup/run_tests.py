"""Portable, reproducible unittest runner. Skipped tests never count as acceptance."""
from pathlib import Path
import argparse
import ast
import importlib.util
import json
import os
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PREFIX = 'FIELDFACTOR_TEST_RESULT='
DEFAULT = ['tests/test_installation_readiness.py', 'tests/test_release_passport.py',
           'tests/test_technical_review.py']


def discover():
    files = []
    for folder in ('tests', 'перевірки'):
        for file in sorted((ROOT / folder).glob('*.py')):
            tree = ast.parse(file.read_text('utf-8-sig'))
            if any(isinstance(node, ast.ClassDef) and any(
                    (isinstance(base, ast.Attribute) and base.attr == 'TestCase') or
                    (isinstance(base, ast.Name) and base.id == 'TestCase')
                    for base in node.bases) for node in ast.walk(tree)):
                files.append(file.relative_to(ROOT).as_posix())
    return files


def child(name):
    file = (ROOT / name).resolve()
    if not file.is_relative_to(ROOT) or file.suffix != '.py':
        raise ValueError('Tests must be Python files inside this release')
    spec = importlib.util.spec_from_file_location('_ff_acceptance', file)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    result = unittest.TextTestRunner(verbosity=1).run(
        unittest.defaultTestLoader.loadTestsFromModule(module))
    row = {'file': name, 'tests': result.testsRun, 'failures': len(result.failures),
           'errors': len(result.errors), 'skipped': len(result.skipped)}
    row['accepted'] = result.wasSuccessful() and not result.skipped and result.testsRun > 0
    print(PREFIX + json.dumps(row), flush=True)
    return 0 if row['accepted'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='All TestCase modules in tests/ and перевірки/')
    parser.add_argument('--list', action='store_true', help='Print the exact file list without executing it')
    parser.add_argument('--json', type=Path, help='Save a receipt outside the release package')
    parser.add_argument('--child', help=argparse.SUPPRESS)
    parser.add_argument('files', nargs='*', help='Explicit repository-relative test files')
    args = parser.parse_args()
    if args.child:
        return child(args.child)
    if args.all and args.files:
        parser.error('Choose --all or explicit files')
    names = discover() if args.all else args.files or DEFAULT
    if args.list:
        print('\n'.join(names))
        return 0
    rows = []
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1', PYTHONUTF8='1')
    for name in names:
        try:
            run = subprocess.run([sys.executable, '-X', 'utf8', '-B', str(Path(__file__).resolve()), '--child', name],
                                 cwd=ROOT, env=env, capture_output=True, text=True, encoding='utf-8', timeout=600)
            receipts = [line[len(PREFIX):] for line in run.stdout.splitlines() if line.startswith(PREFIX)]
            row = json.loads(receipts[-1]) if receipts else {'file': name, 'accepted': False, 'missing_receipt': True}
            row['exit_code'] = run.returncode
            row['accepted'] = row['accepted'] and run.returncode == 0
            if not row['accepted']:
                print(run.stdout + run.stderr, file=sys.stderr)
        except subprocess.TimeoutExpired:
            row = {'file': name, 'accepted': False, 'timeout_seconds': 600}
        rows.append(row)
        print(('PASS ' if row['accepted'] else 'FAIL ') + name + ' ' + str(row.get('tests', '?')), flush=True)
    receipt = {'scope': 'all-discovered-TestCase-modules' if args.all else 'explicit-technical-tests',
               'modules': len(rows), 'tests': sum(r.get('tests', 0) for r in rows),
               'skipped': sum(r.get('skipped', 0) for r in rows),
               'accepted': bool(rows) and all(r['accepted'] for r in rows), 'results': rows}
    if args.json:
        args.json.write_text(json.dumps(receipt, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'results'}), flush=True)
    return 0 if receipt['accepted'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
