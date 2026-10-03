"""Explicit, digest-bound, one-shot Collector/reference experiment."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[2]
ROOT = BASE.parents[1]
sys.path.insert(0, str(BASE / 't2_t3_bounded_runtime'))
import control
import terminal
import boundary
import fixtures
import transport

SEED = 96
FAMILIES = ('otel-collector', 'in-memory-telemetry-reference')
BINARY_SHA = '7059be2b54596bcb0432b217804e9f8ca3716c9053fd7607244ec39b08813fbe'


def candidate_digest():
    h = hashlib.sha256()
    for path in sorted([*HERE.rglob('*.py'), HERE / 'INPUTS.json']):
        h.update(path.relative_to(HERE).as_posix().encode() + b'\0' + path.read_bytes() + b'\0')
    return h.hexdigest()


def preflight():
    if sys.version_info[:3] != (3, 9, 6):
        raise ValueError('host Python drift')
    for name, sha in json.loads((HERE / 'INPUTS.json').read_text()).items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != sha:
            raise ValueError('input drift: ' + name)
    result = json.loads((HERE.parent / 'attempts/binary-only/ACQUIRE_RESULT.json').read_text())
    if not result['qualified'] or result['errors'] or result['executed_target']:
        raise ValueError('static admission not qualified')
    acquired = Path(result['owned_root'])
    if acquired.parent != BASE or acquired.is_symlink() or not acquired.name.startswith('.tf00-remaining-otel-'):
        raise ValueError('artifact ownership')
    binary = acquired / 'otelcol-otlp'
    metadata = binary.lstat()
    if not stat.S_ISREG(metadata.st_mode) or stat.S_IMODE(metadata.st_mode) != 0o400:
        raise ValueError('not an inert regular binary')
    if metadata.st_size != 32942834 or hashlib.sha256(binary.read_bytes()).hexdigest() != BINARY_SHA:
        raise ValueError('binary drift')
    p = subprocess.run([sys.executable, '-B', str(BASE / 't2_t3_bounded_runtime/run.py')],
                       capture_output=True, timeout=30)
    if p.returncode:
        raise ValueError('accepted r24 consumption failed')
    spec = importlib.util.spec_from_file_location('t7_f1', BASE / 'runner.py')
    f1 = importlib.util.module_from_spec(spec); sys.modules[spec.name] = f1; spec.loader.exec_module(f1)
    return binary, f1


class TerminalTimeout(BaseException):
    pass


def terminal_timeout(signum, frame):
    raise TerminalTimeout('terminal budget exhausted; inspect owned residue and pending records')


def reduce_result(record, f1):
    if record['errors'] or not record['cleanup'] or len(record['runs']) != 6:
        return 'unknown'
    candidates = []
    for family in FAMILIES:
        values = [r for r in record['runs'] if r['family'] == family]
        prefix = 't7-' + ('collector' if family == FAMILIES[0] else 'reference')
        if [r['index'] for r in values] != [0, 1, 2] or [r['run_id'] for r in values] != [prefix + '-' + str(i) for i in range(3)]:
            return 'unknown'
        runs = []
        for value in values:
            if value['outcome'] != 'pass' or [o['fixture'] for o in value['observations']] != list(fixtures.GROUPS):
                return 'unknown'
            runs.append(f1.RunRecord('T7', family, prefix + '-v1', value['run_id'], value['index'], SEED,
                f1.RunOutcome.PASS, None, boundary.digest(value['observations']), tuple(value['schedule']),
                f1.ResourceEnvelope(2, 4, 1, 4, 0, 0,
                    tuple(f1.ListenerEndpoint('127.0.0.1', p) for p in record['ports']), 6)))
        candidates.append(f1.CandidateRecord('T7', family, prefix + '-v1', tuple(runs)))
    return f1.derive_hypothesis('T7', candidates, True, True, False, None, False).value


def scan_bytes(data):
    if any(s.encode() in data for s in fixtures.SENTINELS):
        raise RuntimeError('synthetic secret reached export/log/scratch')


def cleanup(record, root, ps, owned):
    failures = []
    for item in reversed(owned):
        try:
            item.close()
        except TerminalTimeout:
            raise
        except BaseException as exc:
            failures.append(str(exc))
    if ps:
        try:
            ps.close()
            record['resources'] = ps.stats
            record['children_reaped'] = len(ps.children)
            for logs in ps.logs.values():
                for data in logs:
                    scan_bytes(data)
            record['log_bytes'] = sum(len(x) for logs in ps.logs.values() for x in logs)
        except TerminalTimeout:
            raise
        except BaseException as exc:
            failures.append(str(exc))
    for item in owned:
        if item.capture:
            scan_bytes(boundary.canonical(item.capture.records))
            if item.capture.errors:
                failures.append('capture: ' + str(item.capture.errors))
    if root:
        for path in root.rglob('*'):
            if path.is_file() and not path.is_symlink() and path.name != 'otelcol-otlp':
                scan_bytes(path.read_bytes())
        if not failures:
            shutil.rmtree(root)
    if failures:
        raise RuntimeError('cleanup unproven: ' + str(failures))
    record['cleanup'] = root is None or not root.exists()


def finish(record, root, ps, owned, f1):
    signal.signal(signal.SIGALRM, terminal_timeout)
    signal.setitimer(signal.ITIMER_REAL, 30)
    try:
        cleanup(record, root, ps, owned)
    except TerminalTimeout:
        raise
    except BaseException as exc:
        record['errors'].append('cleanup: ' + type(exc).__name__ + ': ' + str(exc))
    terminal.exclusive_json(HERE / 'OBSERVATION.json', record)
    record['proposed_T7'] = 'unknown'
    try:
        record['proposed_T7'] = reduce_result(record, f1)
    except TerminalTimeout:
        raise
    except BaseException as exc:
        record['errors'].append('reduction: ' + type(exc).__name__ + ': ' + str(exc))
    terminal.exclusive_json(HERE / 'RESULT.json', record)
    return 0 if record['proposed_T7'] == 'pass' else 2


def execute(reviewed):
    source, f1 = preflight()
    if reviewed != candidate_digest():
        raise ValueError('reviewed digest mismatch')
    if shutil.disk_usage(BASE).free < 1 << 30:
        raise RuntimeError('at least 1 GiB free required before START')
    terminal.exclusive_json(HERE / 'START.json', {'candidate_digest': reviewed})
    record = {'candidate_digest': reviewed, 'runs': [], 'errors': [], 'cleanup': False, 'ports': []}
    root = None; ps = None; owned = []
    with terminal.Signals() as sig:
        sig.previous[signal.SIGHUP] = signal.signal(signal.SIGHUP, sig.interrupted)
        try:
            signal.setitimer(signal.ITIMER_REAL, 360)
            root = Path(tempfile.mkdtemp(prefix='.tf00-remaining-t7-', dir=BASE)).resolve()
            record['scratch'] = str(root)
            binary = root / 'otelcol-otlp'; shutil.copyfile(source, binary)
            if hashlib.sha256(binary.read_bytes()).hexdigest() != BINARY_SHA:
                raise ValueError('copy integrity')
            binary.chmod(0o500)
            ps = control.Processes(root, seconds=360)
            for family in FAMILIES:
                for index in range(3):
                    run_id = 't7-' + ('collector' if family == FAMILIES[0] else 'reference') + '-' + str(index)
                    schedule = list(f1.make_fault_schedule(SEED, index, 1))
                    item = {'family': family, 'index': index, 'run_id': run_id, 'schedule': schedule, 'outcome': 'unknown'}
                    record['runs'].append(item)
                    if family == FAMILIES[0]:
                        exporter = transport.Collector(ps, root / run_id, binary, run_id, owned)
                        record['ports'].append(exporter.port)
                        if index == 0:
                            record['sandbox_checks'] = transport.sandbox_checks(ps, root, exporter.port)
                        try:
                            item['observations'] = fixtures.matrix(exporter, run_id, schedule)
                            item['http_statuses'] = exporter.statuses
                            item['capture_bytes'] = exporter.capture.total
                            item['physical_exit'] = exporter.child.returncode
                        finally:
                            exporter.close()
                    else:
                        exporter = boundary.MemoryExporter()
                        item['observations'] = fixtures.matrix(exporter, run_id, schedule)
                    item['outcome'] = 'pass'
                    ps.tick()
            if ps.stats['peak_children'] > 4:
                raise RuntimeError('child cap')
        except BaseException as exc:
            record['errors'].append(type(exc).__name__ + ': ' + str(exc))
        finally:
            sig.finalizing()
        return finish(record, root, ps, owned, f1)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--reviewed-digest')
    args = parser.parse_args()
    if args.execute:
        raise SystemExit(execute(args.reviewed_digest))
    preflight()
    print(json.dumps({'candidate_digest': candidate_digest(), 'executed_target': False}))
