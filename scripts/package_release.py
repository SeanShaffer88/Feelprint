"""Package tracked source only, with version, revision and per-file hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def git(*args):
    return subprocess.check_output(['git', '-C', str(ROOT), *args], text=True).strip()

def write_archive(path, files, manifest):
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for p in files:
            info = zipfile.ZipInfo('Feelprint/'+p)
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, (ROOT/p).read_bytes())
        z.writestr('Feelprint/BUILD-INFO.json', json.dumps(manifest, indent=2, sort_keys=True))

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', default='dist')
    args = parser.parse_args()
    version = (ROOT/'VERSION').read_text().strip()
    if git('diff', 'HEAD', '--name-only'):
        raise SystemExit('Commit tracked changes before packaging.')
    files = git('ls-files').splitlines()
    if any(p.startswith(('data/', 'fixtures/', 'dist/', '.qa/node_modules/')) for p in files):
        raise SystemExit('Private/generated files must not be tracked in a release.')
    output = ROOT/args.output
    output.mkdir(parents=True, exist_ok=True)
    archive = output/f'Feelprint-{version}-windows-source.zip'
    portable = output/f'Feelprint-{version}-portable.zip'
    manifest = {'version': version, 'commit': git('rev-parse', 'HEAD'), 'platform': 'Windows', 'architecture': 'architecture-independent Python source; no bundled interpreter or native binaries', 'requirements': ['Python >=3.10', 'FFmpeg/FFprobe >=6'], 'files': {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files}}
    write_archive(archive, files, manifest)
    write_archive(portable, files, manifest)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    portable_digest = hashlib.sha256(portable.read_bytes()).hexdigest()
    (output/'SHA256SUMS.txt').write_text(f'{digest}  {archive.name}\n{portable_digest}  {portable.name}\n', encoding='ascii')
    print(json.dumps({'archive': str(archive), 'portable': str(portable), 'sha256': digest, 'portable_sha256': portable_digest, 'commit': manifest['commit'], 'version': version}))

if __name__ == '__main__':
    main()
