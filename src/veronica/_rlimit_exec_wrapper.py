"""Single-threaded stdlib Python exec-wrapper for safe child rlimits (P1-11).

Replaces multithreaded `subprocess.Popen(..., preexec_fn=...)` so resource limits are
applied in a freshly spawned single-threaded Python interpreter before `os.exec*`,
avoiding POSIX fork-in-threads deadlocks while remaining portable across `darwin/arm64`
and `linux/*` with zero external dependencies.

Any `setrlimit` failure aborts loudly (exit 126) instead of being silently ignored.
"""

from __future__ import annotations

import os
import sys


def _set_clamped_limit(res_id: int, desired: int) -> None:
    import resource

    cur_soft, cur_hard = resource.getrlimit(res_id)
    rlim_inf = getattr(resource, 'RLIM_INFINITY', -1)
    if cur_hard != rlim_inf and cur_hard >= 0:
        eff_hard = min(desired, cur_hard)
    else:
        eff_hard = desired
    eff_soft = min(desired, eff_hard)
    # On macOS some descriptors may have soft > eff_hard only if lowered; ensure soft <= eff_hard.
    resource.setrlimit(res_id, (eff_soft, eff_hard))


def main(argv: list[str]) -> int:
    if len(argv) < 6 or argv[4] != '--' or not argv[5:]:
        sys.stderr.write('rlimit-exec-wrapper: invalid arguments\n')
        return 126
    try:
        cpu_seconds = max(1, int(argv[1]))
        max_mem_mb = max(64, int(argv[2]))
        max_file_bytes = max(16 * 1024 * 1024, int(argv[3]))
    except ValueError as exc:
        sys.stderr.write(f'rlimit-exec-wrapper: invalid numeric limit: {exc}\n')
        return 126

    target = argv[5:]
    if os.name == 'posix':
        try:
            import resource

            _set_clamped_limit(resource.RLIMIT_CPU, cpu_seconds)
            _set_clamped_limit(resource.RLIMIT_NOFILE, 512)
            _set_clamped_limit(resource.RLIMIT_FSIZE, max_file_bytes)
            if sys.platform.startswith('linux'):
                mem_bytes = max_mem_mb * 1024 * 1024
                _set_clamped_limit(resource.RLIMIT_AS, mem_bytes)
        except Exception as exc:
            sys.stderr.write(f'rlimit-exec-wrapper: setrlimit failed: {type(exc).__name__}: {exc}\n')
            return 126

    try:
        if os.path.isabs(target[0]):
            os.execv(target[0], target)
        os.execvp(target[0], target)
    except OSError as exc:
        sys.stderr.write(f'rlimit-exec-wrapper: exec failed for {target[0]}: {exc}\n')
        return 127
    return 127


if __name__ == '__main__':
    raise SystemExit(main(sys.argv))
