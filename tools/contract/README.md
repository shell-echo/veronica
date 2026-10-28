# Local CT01 validation tools

This is a repository-local tool environment for the unissued identity/reference
candidate. It is not an Application dependency lock, runtime or platform Gate.
Exact admission and security limits are in
[TOOLCHAIN_ADMISSION.md](../../plans/contract_foundation/TOOLCHAIN_ADMISSION.md).
`requirements.lock` is a JSON acquisition table for setup.py, not pip requirements.
It repeats that record's exact runtime/wheel table; drift between them is an error.

## Restore on the admitted platform

Only Darwin arm64 is admitted: CPython 3.13.16, traditional GIL, standalone 20261001.
A different CPU/OS requires a reviewed artifact selection, not automatic fallback.
Use the existing host Python 3.9+ solely as the standard-library bootstrap:

```sh
env -i PATH=/usr/bin:/bin LC_ALL=C /usr/bin/python3 -I -B tools/contract/setup.py
```

The host bootstrap also uses a cleared environment and isolated Python: this avoids
loader/Python environment injection and script-directory module shadowing. The host
/usr/bin/python3 must already provide Python 3.9+; no host install is performed.

Run from the repository root with no existing tools/contract/.venv or
artifacts/runtime. The script does not overwrite a previous installation. It may
reuse already downloaded artifacts only after exact size/SHA verification. It
accepts the fixed local credential-free proxy on 127.0.0.1:7890 when present, otherwise
direct HTTPS; arbitrary environment proxies and credentials are not inherited for
acquisition. Source/version/hash changes require updating the admission first. Exact-runtime child
processes receive only PATH, LC_ALL, LANG and a private owned TMPDIR, never inherited
DYLD/LD/PYTHON/launcher/proxy/credential variables.

The script enforces transport limits, statically checks archives and all wheel
RECORD hash/size entries before importing any artifact code, extracts a new runtime,
creates a --without-pip venv and installs eight wheels with isolated runpy loading
only the verified installer wheel, using
--validate-record all --no-compile-bytecode. It performs no resolver, source builds
or system installation. Wheel metadata differences from PyPI JSON are retained as
exact observed strings, not resolved through arbitrary range/marker parsing.

The runtime distribution and wheels keep their license/notice files. Bundled Python
pip/setuptools do not enter the venv. Download files, extracted runtime and venv stay
ignored. Do not commit them or treat Git as a runtime-transfer mechanism.

## Offline validation

```sh
tools/contract/.venv/bin/python -B spec/contract/candidates/identity_v1/validate.py --self-test
tools/contract/.venv/bin/python -B -m unittest discover -s spec/contract/candidates/identity_v1/tests -p 'test_*.py'
```

No network is used by these commands. The tests use only source fixtures and synthetic
archives, not installed artifact downloads. Tests create and remove exclusively owned
children of plans/contract_foundation/.checks/. No service or platform identity is
created. Read the candidate README for the accepted upstream trust tuple and limits.

## Recovery and risk

A failed setup preserves verified artifacts and does not import a failed wheel.
Partial downloads created by that attempt are deleted on errors, KeyboardInterrupt
and handled SIGTERM; signal handlers are restored. SIGKILL or power loss cannot run
cleanup: a remaining .part stops setup for manual inspection, never automatic reuse. A failed
extraction/install may retain the exclusively owned artifacts/runtime or .venv for
inspection; remove those exact owned paths before rebuilding, preserving the lock
and unrelated work. Never merge into or overwrite an existing venv. Do not use a
partially installed environment; success requires the exact eight-package closure
and installed RECORD path containment checks.

The initial observed setup is Python 3.13.16, OpenSSL 3.5.9, SQLite 3.53.1 and
Expat 2.8.5. Every downloaded byte count/SHA and wheel RECORD matched. This is not
independent binary attestation or a reproducible build. cbor2's potentially unfixed
recursion risk is mitigated only by the candidate's flat-profile guards; direct
nested CBOR use remains outside admission. Upgrades require re-review and vectors.
