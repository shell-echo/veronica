# TF00 F3B1 runtime acquisition lock

This file mirrors the accepted F3B1 Repository ProjectControl envelope. It is a non-authoritative
experiment lock, not an Application dependency lock, Blueprint, Contract, Gate, Evidence bundle,
technology selection, compatibility promise, or maturity claim. It cannot add a transport host,
redirect, artifact, process, resource allowance, or execution beyond that envelope.

## Bound inputs

- Blueprint revision: `veronica-blueprint-kernel-v1-revision-0024`
- Blueprint Digest: `sha256:b42b15fbba5f3e8a8e61406b98ebe845b055bd46ad692d480d6093c9ac4e7607`
- Acceptance authority: `veronica-repository-owner`
- AcceptanceRecord identity: `acc91327-c65a-45dd-a99b-c8e9f7ce74d0`
- AcceptanceRecord Digest: `sha256:c54b6270919c9a066090a1d55e402890234fb3a6a6c08fe2b34a6b40f9f95332`
- F3A artifact lock Digest:
  `sha256:8734b4e48faff57e414becc98ea6e5ab52eef0d134383c5fea935eb3f2bb8e3c`
- F1 T2/T3 families: exactly `temporal-server` and `python-state-machine-reference`; only
  `temporal-server` may satisfy the mature-candidate pass condition.

## Transport

The seven initial requests are byte-for-byte the HTTPS URLs in `artifacts.lock.json`. Each uses
`GET`, port 443, no userinfo or fragment, and only the fixed user agent
`veronica-tf00-f3b1/1` plus `Accept: application/octet-stream`. Inherited proxies, netrc, cookies,
authorization, credentials, custom trust stores, and environment-selected endpoints are forbidden.

The five `files.pythonhosted.org` wheel requests must return 200 without a redirect. The two
`github.com` requests permit exactly one 302 and then one final 200:

- Temporal CLI final host `release-assets.githubusercontent.com`, exact path
  `/github-production-release-asset/559700601/6e8fa200-6b71-4e27-a1f3-970099d0bebb`.
- CPython final host `release-assets.githubusercontent.com`, exact path
  `/github-production-release-asset/162334160/c2675dbc-3ec0-418f-83f2-cb32f38f5a2a`.

The final target uses HTTPS port 443 without userinfo or fragment. Its signed query is opaque,
never logged or persisted, and supplies no authority. No second redirect is allowed. A response
header block is at most 64 KiB. Every body has the exact locked size and SHA-256 before use; the
seven locked sizes sum to exactly `80194803` bytes. Partial, extra, encoded, HTML, reordered,
duplicated, or unlisted content fails closed.

## Environment and time

Acquisition requires macOS arm64 and a non-root effective user. Sensitive environment variables
are checked by name only. Inherited proxy, Python path/home, pip index/config, netrc selection,
credential or cookie configuration fails before acquisition scratch or network access. Child
processes receive a minimal task-local environment and do not read user/system site packages,
pip configuration, Home, global caches, keychain, or credential values.

- Whole F3B1 wall deadline: 1200 seconds.
- Connect/read idle timeout: 30 seconds.
- One artifact: 300 seconds.
- One archive inspect/extract: 180 seconds.
- Offline pip installation: 300 seconds.
- One version probe: 60 seconds.

An absolute `SIGALRM` watchdog spans DNS, connect, TLS, response-header parsing, archive opening,
member iteration, decompression, and extraction. The 30-second idle timeout is also shrunk to the
remaining absolute deadline, so repeated short operations cannot extend a phase.

## Archive and scratch

The single acquisition scratch root is at most 2 GiB and is removed on success, failure, timeout,
or signal. An archive rejects absolute paths, parent traversal, NUL, duplicate normalized paths,
case-fold collisions, devices, FIFO, sockets, link escape, cycles, and undeclared link targets.

- At most 20000 members per archive.
- At most 512 MiB for one regular file.
- At most 768 MiB expanded regular bytes per archive.
- At most 1 GiB combined expanded regular bytes across both archives.
- At most 8 symlink hops; the ultimate target is a declared in-root regular file or directory.
- A hardlink directly targets a declared in-root regular file.

Inspection finishes before extraction. Directories and regular files are created without following
links; validated links are created last. Wheels remain verified files and are installed only into
the task-local runtime using a generated hash requirements file with `--no-index`, `--no-deps`,
`--require-hashes`, and `--only-binary=:all:`.

## Processes and permitted execution

Only one child runs at a time, with at most 12 child invocations total and at most 8 processes in a
child process group. Each child has at most 256 open files, 300 CPU seconds, a 1 GiB file-size cap,
and a 4 GiB RSS ceiling. Timeout, signal, or limit breach terminates and reaps the whole
process group before cleanup. Reviewed pre-acquisition verification runs in-process without tests or
child invocations during real acquisition, and the seven permitted acquisition commands are counted
from zero. The five artifact/runtime commands are forbidden from creating descendants and run under
the macOS network-deny sandbox, so they cannot create TCP, UDP, or Unix-domain listeners or other
network endpoints. The two exact system `lsof` snapshots may fork only inside their monitored process
group and remain subject to the 8-process, RSS, deadline, and whole-group cleanup caps.

The only artifact execution is the verified CLI version command and task-local Python version,
distribution import/version, and offline `pip check` probes. Read-only `lsof` snapshots run before
and after those commands and must be byte-identical after normalization. Expected versions are CLI
`1.8.2`, embedded Server `1.31.2`, Python `3.14.7`, and Temporal Python SDK `1.31.0`. F3B1 does not start a
Temporal service or worker, create SQLite, bind a socket/listener/port, run a workflow or T2/T3, or
emit a RunOutcome, CandidateDisposition, or HypothesisDisposition.

## Observation and cleanup

`RUNTIME_OBSERVATION.json` contains only normalized bindings, host facts, computed artifact
size/Digest, transport/extraction/install/version observations, command boundaries, exit codes,
cleanup facts, exact process-group emptiness, unchanged listener snapshots, and deviations. It never
contains artifact bytes, signed queries, absolute temporary paths, environment values, secrets,
selection, or maturity claims. It is exclusively and atomically created only after every probe and
cleanup check passes. A failed or partial run leaves no observation, and an existing observation is
never overwritten.

F3B1 stops after version inspection. A new independently reviewed three-path ProjectControl unit is
required before any loopback Temporal service setup or later experiment work.
