"""Build a complete local candidate from a clean checkout, without private data."""
from pathlib import Path
import argparse
import json
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stamp_release import git, sha, stamp, LOCAL_ONLY


def build(source, target, runtime):
    source, target, runtime = map(lambda p: Path(p).resolve(), (source, target, runtime))
    if target.exists() or target.is_relative_to(source) or target.is_relative_to(runtime):
        raise ValueError('Use a new target outside source and runtime')
    if git(source, 'status', '--porcelain', '--untracked-files=all'):
        raise ValueError('Source checkout must be clean')
    if not (runtime / 'python.exe').is_file():
        raise ValueError('A tested portable Windows runtime is required')
    names = [name for name in git(source, 'ls-files', '-z').split('\0')
             if name and Path(name).parts[0] not in LOCAL_ONLY]
    for name in names:
        original, destination = source / name, target / name
        if original.is_symlink() or not original.is_file():
            raise ValueError('Only ordinary tracked files may enter a release: ' + name)
        if Path(name).parts[0] in ('робота', 'runtime', '.git', '.claude', '.codex', 'налаштування.json'):
            raise ValueError('Private/local state must not be tracked: ' + name)
    target.mkdir(parents=True)
    for name in names:
        original, destination = source / name, target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(original, destination)
    shutil.copytree(runtime, target / 'runtime')
    paths=[p for p in (target / 'runtime').rglob('*') if p.is_file()]
    with ThreadPoolExecutor(max_workers=8) as pool:
        runtime_hashes=dict(zip([p.relative_to(target).as_posix() for p in paths],pool.map(sha,paths)))
    (target / 'RUNTIME_MANIFEST.json').write_text(json.dumps(runtime_hashes,indent=2),encoding='utf-8')
    result = stamp(source, target)
    print('PASS complete package:', result['commit'], len(result['files_sha256']), 'tracked files')
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--target',type=Path,required=True)
    parser.add_argument('--runtime',type=Path,required=True)
    args=parser.parse_args()
    build(args.source,args.target,args.runtime)
