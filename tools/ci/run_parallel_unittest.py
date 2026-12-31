#!/usr/bin/env python3
"""Zero-dependency parallel unittest runner for CI and local verification.

Runs requested unittest modules in isolated Python subprocesses (each with its
own `TMPDIR`), keeping output readable, surfacing slowest modules, and failing
closed if any module exits non-zero.

Bytecode hygiene:
- When `PYTHONPYCACHEPREFIX` is set to a directory strictly outside the working
  tree (e.g. `${RUNNER_TEMP}/pycache` in CI), subprocesses reuse out-of-tree
  `.pyc` files for ~2.5x faster import startup with zero repo `__pycache__`
  pollution.
- Otherwise, subprocesses run with `-B` and `PYTHONDONTWRITEBYTECODE=1`.

Use `--serial` for heavy multi-process suites (e.g. 5-process SIGKILL/burst
topologies) that spawn many child HTTP servers and should hold full VM CPU
without competing against peer workers.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


def _has_external_pycache_prefix(env: dict[str, str]) -> bool:
    raw = env.get('PYTHONPYCACHEPREFIX', '').strip()
    if not raw:
        return False
    try:
        prefix = Path(raw).resolve()
        cwd = Path.cwd().resolve()
        return prefix != cwd and cwd not in prefix.parents
    except OSError:
        return False


def _run_module(module: str, timeout_seconds: int) -> tuple[str, int, float, str]:
    started = time.monotonic()
    with tempfile.TemporaryDirectory(prefix='veronica-ut-') as tmpdir:
        env = dict(os.environ)
        env['TMPDIR'] = tmpdir
        env['TEMP'] = tmpdir
        env['TMP'] = tmpdir
        use_external_cache = _has_external_pycache_prefix(env)
        if use_external_cache:
            env.pop('PYTHONDONTWRITEBYTECODE', None)
            cmd = [sys.executable, '-m', 'unittest', module]
        else:
            env['PYTHONDONTWRITEBYTECODE'] = '1'
            cmd = [sys.executable, '-B', '-m', 'unittest', module]
        try:
            proc = subprocess.run(
                cmd,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout_seconds,
                check=False,
            )
            elapsed = time.monotonic() - started
            return module, proc.returncode, elapsed, proc.stdout
        except subprocess.TimeoutExpired as exc:
            elapsed = time.monotonic() - started
            partial = exc.stdout if isinstance(exc.stdout, str) else (
                exc.stdout.decode('utf-8', errors='replace') if exc.stdout else ''
            )
            return module, 124, elapsed, f'{partial}\n[TIMEOUT after {timeout_seconds}s: {module}]\n'


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description='Run unittest modules in parallel isolated subprocesses.')
    parser.add_argument(
        '-j', '--jobs',
        type=int,
        default=max(1, min(2, os.cpu_count() or 2)),
        help='Maximum parallel worker processes (default: min(2, cpu_count))',
    )
    parser.add_argument(
        '--timeout',
        type=int,
        default=420,
        help='Per-module timeout in seconds (default: 420)',
    )
    parser.add_argument(
        '--serial',
        action='append',
        default=[],
        metavar='MODULE',
        help='Module to run exclusively (1 worker) to avoid multi-process CPU contention (repeatable)',
    )
    parser.add_argument('modules', nargs='*', help='Dotted unittest module names to run in parallel')
    args = parser.parse_args(argv)

    jobs = max(1, args.jobs)
    serial_modules = list(dict.fromkeys(args.serial))
    serial_set = set(serial_modules)
    parallel_modules = [m for m in dict.fromkeys(args.modules) if m not in serial_set]
    total_modules = len(serial_modules) + len(parallel_modules)
    if total_modules == 0:
        parser.error('at least one module must be provided via positional arguments or --serial')

    wall_start = time.monotonic()
    results: list[tuple[str, int, float, str]] = []
    failures: list[tuple[str, int, float, str]] = []

    if parallel_modules:
        print(f'Running {len(parallel_modules)} unittest module(s) with jobs={jobs} ...', flush=True)
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            future_map = {pool.submit(_run_module, mod, args.timeout): mod for mod in parallel_modules}
            for fut in as_completed(future_map):
                mod, rc, elapsed, output = fut.result()
                results.append((mod, rc, elapsed, output))
                status = 'OK' if rc == 0 else f'FAIL(rc={rc})'
                print(f'  [{status:11s}] {elapsed:6.2f}s  {mod}', flush=True)
                if rc != 0:
                    failures.append((mod, rc, elapsed, output))

    if serial_modules:
        print(f'Running {len(serial_modules)} exclusive multi-process module(s) serially ...', flush=True)
        for mod in serial_modules:
            mod, rc, elapsed, output = _run_module(mod, args.timeout)
            results.append((mod, rc, elapsed, output))
            status = 'OK' if rc == 0 else f'FAIL(rc={rc})'
            print(f'  [{status:11s}] {elapsed:6.2f}s  {mod} (serial)', flush=True)
            if rc != 0:
                failures.append((mod, rc, elapsed, output))

    wall_elapsed = time.monotonic() - wall_start
    cpu_sum = sum(r[2] for r in results)
    slowest = sorted(results, key=lambda r: r[2], reverse=True)[:8]
    print(f'\nWall time: {wall_elapsed:.2f}s (cumulative module time: {cpu_sum:.2f}s, speedup: {cpu_sum / max(wall_elapsed, 0.01):.2f}x)')
    print('Slowest modules:')
    for mod, rc, elapsed, _ in slowest:
        print(f'  {elapsed:6.2f}s  {mod}' + ('' if rc == 0 else f'  [FAIL rc={rc}]'))

    if failures:
        print(f'\n=== {len(failures)} FAILED MODULE(S) ===', file=sys.stderr)
        for mod, rc, elapsed, output in sorted(failures, key=lambda r: r[0]):
            print(f'\n--- {mod} (rc={rc}, {elapsed:.2f}s) ---\n{output}', file=sys.stderr)
        return 1

    print(f'\nALL {len(results)} MODULES PASSED.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
