"""Explicit local install/recovery command; never called automatically by the UI."""
from pathlib import Path
import argparse
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.core.release_package import install, recover

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--target', type=Path, required=True)
    parser.add_argument('--backup', type=Path, required=True)
    parser.add_argument('--package', type=Path)
    parser.add_argument('--expected-commit')
    parser.add_argument('--recover', action='store_true')
    args = parser.parse_args()
    try:
        if args.recover:
            result = recover(args.target, args.backup)
        else:
            if not args.package or not args.expected_commit:
                parser.error('--package and --expected-commit are required for installation')
            result = install(args.package, args.target, args.backup, args.expected_commit,
                             progress=lambda message: print(message, flush=True))
    except (ValueError, RuntimeError, OSError) as error:
        raise SystemExit(str(error)) from None
    print(result['state'])
