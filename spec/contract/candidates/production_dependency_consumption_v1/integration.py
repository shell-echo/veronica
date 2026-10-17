"""Load the unchanged CT71 graph with its original module identities.

Only import-time launcher/pin aliases are scoped. CT71's lazy shared import
continues to resolve its own exact module; no owner predicate is replaced.
"""
import importlib
import sys
from contextlib import contextmanager
from pathlib import Path
import run as launcher
import pins

ROOT = Path(__file__).resolve().parent
UPSTREAM = ROOT.parent / 'formal_activation_graph_v1'
original_run = launcher.load_checked('_ct72_ct71_launcher', UPSTREAM/'run.py',
    pins.UPSTREAM['formal_activation_graph_v1/run.py'])
original_pins = launcher.load_checked('_ct72_ct71_pins', UPSTREAM/'pins.py',
    pins.UPSTREAM['formal_activation_graph_v1/pins.py'])


@contextmanager
def original_imports():
    previous = {name:sys.modules.get(name) for name in ('run','pins')}
    before = list(sys.path)
    sys.modules['run'] = original_run
    sys.modules['pins'] = original_pins
    sys.path.extend([str(UPSTREAM),str(UPSTREAM/'tests')])
    try:
        yield
    finally:
        sys.path[:] = before
        for name, module in previous.items():
            if module is None:sys.modules.pop(name,None)
            else:sys.modules[name]=module


def checked_module(name, directory):
    module=importlib.import_module(name)
    path=directory/(name+'.py')
    if Path(module.__file__)!=path:
        raise RuntimeError('CT72 upstream module alias conflict: '+name)
    relative=str(path.relative_to(ROOT.parent))
    launcher.checked(path,pins.UPSTREAM[relative])
    return module


with original_imports():
    u=checked_module('graph',UPSTREAM)
    for name in ('shared','bounds','dependency','admission','lifecycle'):
        checked_module(name,UPSTREAM)
if u.launcher is not original_run or u.pins is not original_pins:
    raise RuntimeError('CT72 CT71 runtime namespace drift')


def load_fixture():
    with original_imports():
        result=checked_module('fixture',UPSTREAM/'tests')
        checked_module('upstream',UPSTREAM/'tests')
        checked_module('lifecycle_fixture',UPSTREAM/'tests')
    if result.v is not u:
        raise RuntimeError('CT72 fixture owner identity drift')
    return result
