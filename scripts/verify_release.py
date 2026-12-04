"""Verify archive inventory/hashes and run its CLI and local web entry point."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import urllib.request
import zipfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('archive', type=Path)
    parser.add_argument('--project', type=Path, required=True)
    args = parser.parse_args()
    with zipfile.ZipFile(args.archive) as z:
        names = z.namelist()
        if len(names) != len(set(names)) or any(not n.startswith('Feelprint/') or '..' in Path(n).parts for n in names):
            raise SystemExit('Invalid archive paths or duplicate files')
        manifest = json.loads(z.read('Feelprint/BUILD-INFO.json'))
        assert set(names) == {'Feelprint/'+p for p in manifest['files']} | {'Feelprint/BUILD-INFO.json'}
        assert manifest['version'] == z.read('Feelprint/VERSION').decode().strip()
        for p, digest in manifest['files'].items():
            assert hashlib.sha256(z.read('Feelprint/'+p)).hexdigest() == digest, p
        for required in ['Feelprint.cmd','FeelprintCLI.cmd','RunPython.cmd','feelprint.py','app.js','index.html','style.css','README.md','LICENSE']:
            assert required in manifest['files'], required
        assert not any(n.startswith(('Feelprint/data/', 'Feelprint/fixtures/', 'Feelprint/.qa/node_modules/')) for n in names)
        with tempfile.TemporaryDirectory(prefix='Feelprint-release-', dir=args.archive.resolve().parent) as temp:
            z.extractall(temp)
            app = Path(temp)/'Feelprint'
            env = dict(os.environ, FEELPRINT_PYTHON=sys.executable)
            command = ['cmd.exe', '/d', '/c', 'call', str(app/'FeelprintCLI.cmd'), 'compare', str(args.project.resolve())]
            p = subprocess.run(command, cwd=app, env=env, capture_output=True, text=True)
            if p.returncode:
                raise RuntimeError(p.stdout + p.stderr)
            result = json.loads(p.stdout)
            assert result['ok'] and result['result']['schema'] == 'feelprint-report-v1'
            server = subprocess.Popen([sys.executable, str(app/'feelprint.py'), 'serve', '--no-browser', '--port', '0'], cwd=app, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            try:
                line = server.stdout.readline().strip()
                assert line.startswith('Feelprint ready: '), line
                url = line.split('ready: ',1)[1]
                for suffix in ['', '/app.js', '/style.css']:
                    with urllib.request.urlopen(url+suffix, timeout=10) as response:
                        assert response.status == 200
                        assert response.read()
            finally:
                server.terminate()
                server.communicate(timeout=10)
    print(json.dumps({'ok': True, 'version': manifest['version'], 'commit': manifest['commit'], 'sha256': hashlib.sha256(args.archive.read_bytes()).hexdigest(), 'checks': ['archive inventory', 'per-file hashes', 'version', 'no private footage or caches', 'extracted Windows CLI', 'extracted local web server']}))

if __name__ == '__main__':
    main()
