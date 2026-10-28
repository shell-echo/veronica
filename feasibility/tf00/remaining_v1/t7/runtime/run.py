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
import time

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
    for path in sorted([*HERE.rglob('*.py'), HERE / 'INPUTS.json', HERE / 'SPEC.md']):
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
    verify_acquisition(acquired)
    binary = acquired / 'otelcol-otlp'
    p = subprocess.run([sys.executable, '-B', str(BASE / 't2_t3_bounded_runtime/run.py')],
                       capture_output=True, timeout=30)
    if p.returncode:
        raise ValueError('accepted r24 consumption failed')
    spec = importlib.util.spec_from_file_location('t7_f1', BASE / 'runner.py')
    f1 = importlib.util.module_from_spec(spec); sys.modules[spec.name] = f1; spec.loader.exec_module(f1)
    return binary, f1


def verify_acquisition(acquired):
    result = json.loads((HERE.parent / 'attempts/binary-only/ACQUIRE_RESULT.json').read_text())
    if str(acquired) != result['owned_root'] or acquired.parent != BASE or acquired.is_symlink():
        raise ValueError('acquisition root ownership drift')
    expected = {x['name']: (x['sha256'], x['bytes']) for x in result['members']}
    expected['otelcol-otlp_0.162.0_darwin_arm64.tar.gz'] = (result['archive_sha256'], result['archive_bytes'])
    expected['LICENSE'] = (result['retained_license_sha256'], 11357)
    if set(p.name for p in acquired.iterdir()) != set(expected):
        raise ValueError('unexpected acquisition root contents')
    for name, (sha, size) in expected.items():
        p = acquired / name; s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or stat.S_IMODE(s.st_mode) != 0o400 or s.st_size != size:
            raise ValueError('inert artifact type/mode/size drift')
        if hashlib.sha256(p.read_bytes()).hexdigest() != sha:
            raise ValueError('inert artifact digest drift')


class TerminalTimeout(BaseException):
    pass


def terminal_timeout(signum, frame):
    raise TerminalTimeout('terminal budget exhausted; inspect owned residue and pending records')


def reduce_result(record, f1):
    if record['errors'] or not record['cleanup'] or len(record['runs']) != 6:
        return 'unknown'
    collector = [r for r in record['runs'] if r['family'] == FAMILIES[0]]
    if len(collector) != 3 or [r.get('port') for r in collector] != record['ports']:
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
            port = value.get('port')
            if family == FAMILIES[0]:
                if type(port) is not int or not 1024 < port <= 65535:
                    return 'unknown'
                endpoints = (f1.ListenerEndpoint('127.0.0.1', port),)
            else:
                if port is not None:
                    return 'unknown'
                endpoints = ()
            runs.append(f1.RunRecord('T7', family, prefix + '-v1', value['run_id'], value['index'], SEED,
                f1.RunOutcome.PASS, None, boundary.digest(value['observations']), tuple(value['schedule']),
                f1.ResourceEnvelope(6 if family == FAMILIES[0] else 1, 4, 1, 4, 0, 0, endpoints, 7)))
        candidates.append(f1.CandidateRecord('T7', family, prefix + '-v1', tuple(runs)))
    return f1.derive_hypothesis('T7', candidates, True, True, False, None, False).value


def scan_bytes(data):
    if any(s.encode() in data for s in fixtures.SENTINELS):
        raise RuntimeError('synthetic secret reached export/log/scratch')


def drain_outputs(ps):
    """After reap, drain every registered child pipe to EOF before cap/secret claims."""
    if any(child.poll() is None for child in ps.children):
        raise RuntimeError('cannot drain with live children')
    while ps.selector.get_map():
        ps.tick()  # existing per-stream/aggregate caps apply to every remaining byte


def cleanup(record, root, ps, owned, acquired=None):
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
            for child in reversed(ps.children):
                ps.stop(child)
            ps.deadline = time.monotonic() + 30  # outer terminal alarm remains authoritative
            drain_outputs(ps)
            record['output_eof'] = True
            record['resources'] = ps.stats
            record['children_reaped'] = len(ps.children)
            for logs in ps.logs.values():
                for data in logs:
                    scan_bytes(data)
            record['log_bytes'] = sum(len(x) for logs in ps.logs.values() for x in logs)
            record['log_digests'] = [{'pid': pid, 'role': ps.roles[pid],
                'stdout': hashlib.sha256(logs[0]).hexdigest(), 'stdout_bytes': len(logs[0]),
                'stderr': hashlib.sha256(logs[1]).hexdigest(), 'stderr_bytes': len(logs[1])}
                for pid, logs in ps.logs.items()]
        except TerminalTimeout:
            raise
        except BaseException as exc:
            failures.append(str(exc))
        ps.close()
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
    if acquired:
        verify_acquisition(acquired)
        shutil.rmtree(acquired)
        record['acquisition_cleanup'] = not acquired.exists()
    if failures:
        raise RuntimeError('cleanup unproven: ' + str(failures))
    record['cleanup'] = (root is None or not root.exists()) and (acquired is None or not acquired.exists())


def finish(record, root, ps, owned, f1, acquired=None):
    signal.signal(signal.SIGALRM, terminal_timeout)
    signal.setitimer(signal.ITIMER_REAL, 30)
    try:
        cleanup(record, root, ps, owned, acquired)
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
    record['acquisition_root'] = str(source.parent)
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
                    item = {'family': family, 'index': index, 'run_id': run_id, 'schedule': schedule,
                            'outcome': 'unknown', 'port': None, 'started_monotonic': time.monotonic()}
                    record['runs'].append(item)
                    if family == FAMILIES[0]:
                        exporter = transport.Collector(ps, root / run_id, binary, owned)
                        item['port'] = exporter.port
                        item['capture_nonce_digest'] = exporter.nonce_digest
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
                    item['completed_monotonic'] = time.monotonic()
                    ps.tick()
            if ps.stats['peak_children'] > 4:
                raise RuntimeError('child cap')
        except BaseException as exc:
            record['errors'].append(type(exc).__name__ + ': ' + str(exc))
        finally:
            sig.finalizing()
        return finish(record, root, ps, owned, f1, source.parent)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--execute', action='store_true'); parser.add_argument('--reviewed-digest')
    args = parser.parse_args()
    if args.execute:
        raise SystemExit(execute(args.reviewed_digest))
    preflight()
    print(json.dumps({'candidate_digest': candidate_digest(), 'executed_target': False}))
