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
if any(k.startswith(('DYLD_', 'PYTHON', 'TEMPORAL_', 'OTEL_')) or 'PROXY' in k.upper() for k in os.environ):
    raise RuntimeError('ambient configuration')
roots = [str(Path(x).resolve(strict=True)) for x in config['import_roots']]
sys.path[:] = roots


def audit(event, args):
    if event in ('subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn', 'os.fork',
                 'ctypes.dlopen', 'ctypes.dlsym'):
        raise PermissionError('excluded runtime API: ' + event)
    if event == 'import' and args and str(args[0]).split('.')[0] in ('pip', 'tkinter'):
        raise PermissionError('excluded import: ' + str(args[0]))


sys.addaudithook(audit)
sys.argv = [str(Path(config['code']) / 'target.py'), *sys.argv[2:]]
runpy.run_path(sys.argv[0], run_name='__main__')
