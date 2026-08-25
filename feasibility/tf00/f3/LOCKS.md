# F3A Temporal and isolated Python preflight locks

> Official primary metadata checked 2026-08-25. These are research/reproducibility locks, not
> dependency admission, selection, compatibility support, or permission to download or execute.

## Mature candidate path

Temporal CLI `v1.8.2` is the official Darwin arm64 development-server artifact. The exact tagged
[`go.mod`](https://raw.githubusercontent.com/temporalio/cli/v1.8.2/go.mod) binds
`go.temporal.io/server v1.31.2`; the CLI release artifact therefore provides the F1 family
`temporal-server` for later validation without building Go source. Official documentation describes
`temporal server start-dev` as a local development service and warns that it skips security checks
and is not for production. The later unit must bind only an allocated loopback address, use
`--headless`, a task-local SQLite file, explicit ports, disabled UI news, and no public service.

Temporal Server `v1.31.2` addresses CVE-2026-5724 (MEDIUM). Its replication-streaming authorization
change and production schema/upgrade constraints are outside this single-node dev-server experiment,
but remain upgrade/adoption risks. Any newer release or applicable advisory stops acquisition until
the lock and review are superseded.

The worker/client path uses the current official Temporal Python SDK `1.31.0`. It requires Python
`>=3.10`; the observed host Python 3.9.6 is intentionally not mutated. An exact
`python-build-standalone` CPython `3.14.7+20260814` artifact is locked solely as a task-local runtime.
It is MPL-2.0 tooling plus CPython and bundled component licenses; F3B1 must verify the artifact's
included license inventory before execution and must delete the runtime with its temporary root.

## Exact artifact closure

The complete seven-artifact set, filenames, official URLs, reported sizes and SHA-256 values are in
`artifacts.lock.json`. It contains:

1. Temporal CLI 1.8.2 Darwin arm64, embedding Server 1.31.2 (MIT).
2. CPython 3.14.7+20260814 Darwin arm64 install-only stripped runtime (MPL-2.0 build tooling plus
   bundled component licenses).
3. Temporal Python SDK 1.31.0 arm64 ABI3 wheel (MIT).
4. nexus-rpc 1.4.0 (MIT).
5. protobuf 7.36.0 (BSD-3-Clause).
6. types-protobuf 7.35.1.20260825 (Apache-2.0).
7. typing-extensions 4.16.0 (PSF-2.0).

For Python 3.14, the SDK's conditional `python-dateutil` dependency does not apply. Optional extras
are forbidden. The later installer must acquire exactly these wheels, verify every hash before use,
and install offline with dependency resolution disabled; missing, extra or remotely resolved packages
are failure. PyPI metadata, release metadata, dependency requirements, ABI or hashes drifting from
this closure stop the unit.

## Supply-chain and exit boundary

- Only the exact HTTPS URLs in the JSON lock may be read in F3B1. Homebrew, a registry, `latest`, Git
  clone, source build, global install and cache reuse are forbidden.
- Archives and wheels must be regular files, match exact size and SHA-256, and pass path traversal,
  symlink, hardlink, device and duplicate-member rejection before task-local extraction.
- Binary and SDK-reported versions must match the lock. CLI source binding to Server 1.31.2 must be
  rechecked immediately before acquisition.
- The dev server is a test-only candidate, never a production deployment. SQLite/private workflow
  history and all Temporal IDs stay behind the normalized harness boundary.
- Success, error, timeout and interruption paths must terminate the owned process group, prove the
  listener and SQLite file are gone, remove the Python/runtime/wheel/server roots, and retain no
  credential, cache, package or service state.

No F3A command downloaded, unpacked, installed or executed any locked artifact.
