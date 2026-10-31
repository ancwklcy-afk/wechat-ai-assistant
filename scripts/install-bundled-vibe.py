"""Verify and install the repository's exact SparkFlow engine snapshot."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def verify():
    folder = ROOT / 'vendor/sparkflow-vibe'
    manifest = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
    source = folder / 'source'
    digest = hashlib.sha256()
    # Preserve the frozen manifest's order (Windows Path ordering differs from
    # case-sensitive POSIX sorting); the existing runtime uses this fingerprint.
    for name, expected in manifest['files'].items():
        path = source / name
        if not path.resolve().is_relative_to(source.resolve()):
            raise ValueError('Invalid engine snapshot path')
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError('Engine checksum mismatch: ' + name)
        digest.update((name + '\0' + actual + '\n').encode())
    if digest.hexdigest() != manifest['fingerprint']:
        raise ValueError('Engine fingerprint mismatch')
    return source, manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    source, manifest = verify()
    print(f"Verified {len(manifest['files'])} source files, {len(manifest['tools'])} tools, {len(manifest['skills'])} skills")
    if args.check:
        return
    marker = ROOT / '.runtime/vibe-sparkflow.json'
    if marker.exists():
        previous = json.loads(marker.read_text(encoding='utf-8-sig'))
        if previous.get('fingerprint') == manifest['fingerprint'] and Path(previous['python']).is_file():
            print('The same engine is already installed; existing runtime preserved.')
            return
        raise SystemExit('A different runtime exists. Preserve it before explicitly replacing the engine.')
    runtime = ROOT / '.runtime/vibe-sparkflow'
    runtime.mkdir(parents=True, exist_ok=True)
    python = runtime / 'venv/Scripts/python.exe'
    subprocess.run(['uv', 'venv', '--python', manifest['python'], str(runtime / 'venv')], check=True)
    subprocess.run(['uv', 'pip', 'install', '--python', str(python), '--require-hashes',
                    '-r', str(source / 'requirements-lock.txt')], check=True)
    preferences = runtime / 'preferences'
    preferences.mkdir(exist_ok=True)
    local = {**manifest, 'source': str(source.resolve()), 'python': str(python.resolve()),
             'preferences': str(preferences.resolve())}
    marker.write_text(json.dumps(local, ensure_ascii=False, indent=2), encoding='utf-8')
    print('Bundled SparkFlow engine installed. Configure provider keys in the panel.')


if __name__ == '__main__':
    main()
