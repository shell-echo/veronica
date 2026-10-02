"""Isolated interpreter entry: fixed import roots and explicit dangerous-API denials."""
import json
import os
from pathlib import Path
import runpy
import sys

# Controller supplies one fixed config path in a private, read-only code root.
config = json.loads(Path(sys.argv[1]).read_text())
if sys.version_info[:3] != (3, 12, 14) or not sys.flags.isolated or not sys.flags.no_site:
    raise RuntimeError('target interpreter drift')
roots = [str(Path(x).resolve(strict=True)) for x in config['import_roots']]
sys.path[:] = roots
from import_boundary import audit_guard, validate_environment
validate_environment(os.environ)
sys.addaudithook(audit_guard(roots))

sys.argv = [str(Path(config['code']) / 'target.py'), *sys.argv[2:]]
runpy.run_path(sys.argv[0], run_name='__main__')
