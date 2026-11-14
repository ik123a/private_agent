"""Record/verify source bytes for a local checkpoint; never reads user state."""
import argparse
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUFFIXES = {'.py', '.js', '.mjs', '.cjs', '.json', '.css', '.html'}
EXCLUDED = {'node_modules', '__pycache__', 'dist'}


def sources():
    paths = []
    for folder in ('backend', 'frontend', 'tests', 'scripts'):
        for directory, names, files in os.walk(ROOT / folder):
            names[:] = [name for name in names if name not in EXCLUDED]
            paths.extend(Path(directory) / name for name in files if Path(name).suffix in SUFFIXES)
    paths += [ROOT / name for name in ('pytest.ini', 'requirements.txt', 'requirements-dev.txt',
                                     'build.py', 'PrivateAgent.spec', 'Start_Agent.bat', '.gitignore')]
    return {p.relative_to(ROOT).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(paths)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', type=Path)
    parser.add_argument('--record', action='store_true')
    args = parser.parse_args()
    current = sources()
    if args.record:
        args.snapshot.write_text(json.dumps({'captured_at': datetime.now(timezone.utc).isoformat(),
                                            'files': current}, indent=2), encoding='utf-8')
        print(f'Recorded {len(current)} source hashes.')
    else:
        expected = json.loads(args.snapshot.read_text(encoding='utf-8'))['files']
        changed = [p for p, digest in expected.items() if current.get(p) != digest]
        print(json.dumps({'checked': len(expected), 'changed_or_missing': changed,
                          'additional_files': sorted(set(current) - set(expected))}))
        if changed:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
