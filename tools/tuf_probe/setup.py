#!/usr/bin/env python3
"""Restore this repository-only probe with the existing reviewed bootstrap."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parent
PARENT = ROOT.parent / 'contract'


def require(value, message):
    if not value:
        raise ValueError(message)


def checked_file(path, item):
    require(path.is_file() and not path.is_symlink(), 'artifact must be a regular file')
    require(path.stat().st_size == item['size'], 'artifact size drift')
    require(hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], 'artifact hash drift')
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--inspect-only', action='store_true')
    args = parser.parse_args()
    data = json.loads((ROOT / 'requirements.lock').read_text())
    require(platform.system() == 'Darwin' and platform.machine() == 'arm64', 'only reviewed Darwin arm64')
    require(hashlib.sha256((PARENT / 'requirements.lock').read_bytes()).hexdigest() == data['reused_lock_sha256'], 'parent lock drift')
    require(hashlib.sha256((PARENT / 'setup.py').read_bytes()).hexdigest() == data['reused_setup_sha256'], 'bootstrap drift')
    parent = json.loads((PARENT / 'requirements.lock').read_text())
    spec = importlib.util.spec_from_file_location('reviewed_contract_setup', PARENT / 'setup.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    artifacts = ROOT / 'artifacts'
    artifacts.mkdir(exist_ok=True)
    require(not artifacts.is_symlink(), 'artifact root symlink')
    helper.ARTIFACTS = artifacts
    runtime = checked_file(PARENT / 'artifacts' / parent['runtime']['filename'], parent['runtime'])
    installer_item = next(w for w in parent['wheels'] if w['name'] == 'installer')
    installer = helper.inspect_wheel(checked_file(PARENT / 'artifacts' / installer_item['filename'], installer_item), installer_item)
    wheels = [helper.inspect_wheel(helper.acquire(w), w) for w in data['wheels']]
    checked_file(ROOT / data['bootstrap']['filename'], data['bootstrap'])
    notices = checked_file(ROOT / data['associated_notices']['filename'], data['associated_notices'])
    if args.inspect_only:
        print(json.dumps({'stage': 'static-inspection-only', 'wheels': len(wheels), 'new_library_imports': 0}))
        return
    venv = ROOT / '.venv'
    require(not venv.exists() and not venv.is_symlink(), 'existing probe environment; preserve it')
    require(not (artifacts / 'runtime').exists(), 'existing restored runtime; preserve it')
    interpreter = helper.inspect_runtime(runtime)
    with tempfile.TemporaryDirectory(prefix='setup-', dir=artifacts) as temp:
        env = helper.child_environment(temp)
        subprocess.run([str(interpreter), '-I', '-B', '-m', 'venv', '--without-pip', str(venv)], env=env, check=True, timeout=40)
        python = venv / 'bin/python'
        subprocess.run(helper.installer_command(python, installer, wheels), env=env, check=True, timeout=40)
        code = "import importlib.metadata as m,json,sys;print(json.dumps({'python':sys.version.split()[0],'packages':{d.metadata['Name']:d.version for d in m.distributions()}}))"
        observed = json.loads(subprocess.run([str(python), '-I', '-B', '-c', code], env=env, capture_output=True, text=True, check=True, timeout=15).stdout)
    require(observed['python'] == parent['runtime']['version'], 'runtime version drift')
    require({helper.normal(k): v for k, v in observed['packages'].items()} == {helper.normal(w['name']): w['version'] for w in data['wheels']}, 'installed closure drift')
    (venv / notices.name).write_bytes(notices.read_bytes())
    print(json.dumps({'stage': 'restored-six-package-probe', **observed}))


if __name__ == '__main__':
    main()
