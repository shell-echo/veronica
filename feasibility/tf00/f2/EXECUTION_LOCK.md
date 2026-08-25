# F2B1 PostgreSQL acquisition and build lock

This unit validates only that one exact official PostgreSQL source artifact can be acquired, safely
unpacked, built, installed into a temporary prefix, queried with three `--version` commands, and
fully cleaned on this host. It does not initialize or start PostgreSQL, bind a socket/port, create a
database, run T1/T4, admit a dependency, or emit a feasibility disposition.

## Frozen input

- URL: `https://ftp.postgresql.org/pub/source/v18.6/postgresql-18.6.tar.gz`
- Expected response URL: the same exact string; every redirect is forbidden.
- Expected size: `29598283` bytes.
- SHA-256: `983ee554ec53dbeb9b70797bef9fcf4e67e117e7e48ca1463cc80b3ff8e8ff3f`.
- Archive root: `postgresql-18.6/`.
- License and security sources remain those in `LOCKS.md`; any upstream drift stops this unit.

The downloader disables proxies and sends no Cookie or Authorization header. It accepts only HTTPS
from the exact host/path above. The archive is verified before extraction. Extraction is implemented
member-by-member and accepts only unique normalized regular files/directories under the frozen root;
links, devices, FIFOs, absolute paths, `..`, NUL, backslashes, duplicate paths and excess expanded
size fail closed.

## Build and cleanup boundary

The script owns one `TemporaryDirectory` containing download, source, build, install and logs. It
runs as the current unprivileged user with a minimal environment, at most six make jobs, and these
configure flags:

```text
--prefix=<task-local-install>
--without-readline
--without-icu
--without-zlib
```

Only `configure`, `make -j6`, `make install`, `postgres --version`, `initdb --version`, and
`psql --version` may execute. Commands use process groups and bounded timeouts so failure terminates
and reaps descendants. One global 5400-second deadline covers download through version observation;
a periodically enforced aggregate 30 GiB cap covers the task-local download, source, build, install
and logs tree. No `initdb` without `--version`, server start, database, listener, package
manager, container, registry, credential value, global install or host configuration is allowed.

The only invocation is `python3 feasibility/tf00/f2/acquire_build.py --execute --root <absolute-repository-root>`.
The root and all output-parent components must be regular directories without symlinks, and retained
output is fixed to `feasibility/tf00/f2/BUILD_OBSERVATION.json`; arbitrary output paths are rejected
before network or build side effects.

`BUILD_OBSERVATION.json` is the only retained output. It records artifact/build/version and cleanup
observations, not raw logs, environment values, a TF00 result, or a support/selection claim. F2B2
remains unauthorized pending another reviewed ProjectControl envelope.
