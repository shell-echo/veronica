"""Pure import/environment policy shared with host-only negative tests."""
from pathlib import Path
import sys

FORBIDDEN_MODULES = {'pip', 'ensurepip', 'tkinter', '_tkinter'}
FORBIDDEN_APIS = {'subprocess.Popen', 'os.system', 'os.exec', 'os.posix_spawn',
                  'os.fork', 'ctypes.dlopen', 'ctypes.dlsym'}


def validate_environment(environ):
    if any(k.startswith(('DYLD_', 'PYTHON', 'TEMPORAL_', 'OTEL_')) or
           'PROXY' in k.upper() for k in environ):
        raise RuntimeError('ambient configuration')


def audit_guard(roots):
    expected = tuple(str(Path(p).resolve(strict=True)) for p in roots)
    def audit(event, args):
        if event in FORBIDDEN_APIS:
            raise PermissionError('excluded runtime API: ' + event)
        if event != 'import':
            return
        if tuple(sys.path) != expected:
            raise PermissionError('import search path drift')
        if args and str(args[0]).split('.')[0] in FORBIDDEN_MODULES:
            raise PermissionError('excluded import: ' + str(args[0]))
        if len(args) > 1 and args[1]:
            path = Path(args[1]).resolve()
            if not any(path == Path(r) or Path(r) in path.parents for r in expected):
                raise PermissionError('unlisted module path')
    return audit
