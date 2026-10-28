# TF00 T2/T3 toolchain and artifact acquisition

## Status and authorization

`blocked`

`CurrentTF00T2T3ToolchainArtifactAcquisition={tf00-t2-t3-toolchain-artifact-acquisition, blocked, acquisition-technical-candidate-review-failed-route-closed, this-plan-plus-six-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-runtime-candidate-correction-candidate-reviewed-v1; StaticCandidateManifestSHA256=sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586; CorrectionLocksSHA256=sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd; OwnerAuthorization=consumed; OfficialSourceResearchAuthorization=consumed; PlanReviewState=passed; InitialPlanReviewCounts=1/7/1; PlanCorrectionState=completed; CorrectedPlanReviewCounts=0/0/0; PythonSelection=cpython-3.14.7-source-build; ArtifactAcquisitionAuthorization=granted-not-consumed-candidate-review-failed; InstallAuthorization=granted-not-consumed-candidate-review-failed; AcquisitionTechnicalCandidateWriteAuthorization=consumed; AcquisitionTechnicalCandidateState=rejected-preserved; AcquisitionTechnicalCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v1; AcquisitionTechnicalCandidateFiles=3; AcquisitionTechnicalCandidateManifestSHA256=sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8; CandidateValidationState=passed; CandidateValidationSummary=offline-verifier-plus-static-19-plus-v1-8-plus-v2-15-plus-git-diff-check; InitialAcquisitionTechnicalCandidateReviewState=failed; InitialAcquisitionTechnicalCandidateReviewCounts=1/3/0; InitialAcquisitionTechnicalCandidateFindings=process-signal-cleanup-plus-final-verifier-recomputation-plus-homebrew-linkage-and-macho-scope-plus-cli-release-license-provenance; AcquisitionTechnicalCandidateCorrectionAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; ReviewableDiffState=preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-acquisition-technical-candidate-correction-plan; NoRetry=true; NoFallback=true; NoRuntime=true; NoAutomaticCorrection=true; NoAutomaticStepExpansion=true`

The owner authorized the next toolchain/artifact acquisition gate. That
authorization covers the official-source research, exact downloads, task-local
CPython build, isolated CLI/SDK installation, and acquisition verification
defined here. It becomes executable only after this plan and a separately
written static acquisition technical candidate each pass independent review
with `0 blocker / 0 major / 0 minor`. It does not authorize fixture
execution, a Temporal server, workers, workflows, listeners, runtime network,
credential access, result publication, or a T2/T3 disposition.

## Scope

1. Select one task-local interpreter satisfying the SDK requirement and lock
   its official source, version, digest, license, build inputs, output path and
   verification contract.
2. Acquire the exact reviewed Temporal CLI archive and checksum file, the
   exact reviewed `temporalio` wheel, and its complete Python 3.14 runtime
   dependency closure from official release hosts.
3. Build and install only below a newly owned acquisition root, with no writes
   to the host Python, user or global site-packages, shell profiles, Homebrew,
   system frameworks, or the repository outside the allowed acquisition
   record namespace.
4. Create the exact three-file static acquisition candidate, validate it
   offline, and obtain independent candidate review=`0/0/0` before executing
   any download, extraction, build, install or cleanup code.
5. Produce a machine-readable acquisition lock and result, verify every
   digest/version/import/path/license/advisory projection, and prove that no
   partial download, temporary install, listener, server, worker, database or
   owned child process remains.

## Non-goals

- Do not modify either runtime candidate, the accepted static candidate,
  Blueprint, Contract, F1/r24 inputs, or historical runtime assets. Their
  offline verifiers and tests may be run; their fixture/runtime entry points
  may not.
- Do not start Temporal, connect an SDK client, bind a port, create a runtime
  database, run T2/T3 fixtures, read credentials, or publish results.
- Do not resolve packages dynamically, select extras, install from source
  distributions, use a package-manager fallback, or substitute a newer
  artifact when an exact artifact is unavailable.
- Do not write into `/Library`, `/usr`, `/opt/homebrew`, `~/.local`, a mise
  installation, a user site-packages directory, or a host interpreter.
- Do not create a Commit, Gate/Evidence, BP04, BP05, Application or Module
  maturity claim.

## Accepted authority inputs

The acquisition consumes only these immutable repository inputs:

- static manifest
  `feasibility/tf00/t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json` at
  `sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586`;
- corrected preexecution locks
  `feasibility/tf00/t2_t3_runtime_v2/LOCKS.json` at
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`;
- the accepted static candidate's exact CLI `1.9.1`, embedded Server `1.32.0`,
  SDK `temporalio==1.33.0`, platform `darwin-arm64`, and Python `>=3.10`
  requirements.

Official pages and package indexes are acquisition provenance. They may confirm
availability, metadata and security observations, but cannot change the
accepted versions, topology, fixtures, authority fields, run IDs, or T2/T3
decision rules.

## Interpreter selection

The selected interpreter is CPython `3.14.7`, built from the official XZ
source release into the acquisition root. The exact source lock is:

- file: `Python-3.14.7.tar.xz`;
- URL: `https://www.python.org/ftp/python/3.14.7/Python-3.14.7.tar.xz`;
- bytes: `24053924`;
- SHA-256:
  `sha256:3b48dac8fb59f62eaa67ac83c1eb12bda1b7a08406dd286e252c11a66be27f81`;
- release page: `https://www.python.org/downloads/release/python-3147/`;
- license: `PSF-2.0`, with the tag-specific license at
  `https://raw.githubusercontent.com/python/cpython/v3.14.7/LICENSE` and
  `sha256:b0e25a78cffb43f4d92de8b61ccfa1f1f98ecbc22330b54b5251e7b6ba010231`.

CPython `3.14.7` is selected because it is the current stable official release,
the SDK metadata explicitly classifies Python 3.14 as supported, and both
selected native wheels use the CPython stable ABI tag `cp310-abi3`, which is
valid for compatible CPython 3.10 and later installers. The task-local build
must still prove the two exact wheel tags occur in its supported tag set before
installation.

The compared alternatives are closed as follows:

- the official macOS installer writes to a system framework and violates the
  task-local path boundary;
- the existing mise Python `3.10.21` is outside the acquisition root, its
  install action is not reconstructable from this gate, and Python 3.10 is in
  its final security-support period;
- a mise/pyenv resolver can introduce conditional fallback downloads that are
  not part of this exact source set;
- third-party portable Python builds fail the official-source constraint.

The upstream CPython `configure`/`make` build is therefore the smallest mature
path that preserves the exact official source and task-local prefix. This plan
does not create a custom interpreter or Python distribution.

## Host build-input lock

The build may consume the following pre-existing host inputs read-only. It
must stop before download if any exact observation drifts:

- macOS `26.6.2`, build `25G83`, `arm64`;
- Apple clang `21.0.0` at
  `/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/clang`;
- macOS SDK `27.0` under the Xcode SDK path returned by `xcrun`;
- GNU Make `3.81` at `/usr/bin/make`;
- bsdtar `3.5.3` at `/usr/bin/tar`;
- Homebrew `openssl@3` `3.6.1` at
  `/opt/homebrew/Cellar/openssl@3/3.6.1`;
- Homebrew `readline` `8.3.3` at
  `/opt/homebrew/Cellar/readline/8.3.3`.

Homebrew is an observed build-input provider only. The action must not run
`brew install`, `brew upgrade`, or any package-manager mutation. CPython must
be configured with the resolved OpenSSL and readline paths and an exact prefix
below the acquisition root. The technical candidate must encode this exact
clean build environment, substituting only the already-owned root:

- `env -i` with `PATH=/usr/bin:/bin:/usr/sbin:/sbin:/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin`;
- `HOME=$ROOT/home`, `TMPDIR=$ROOT/tmp`, `LANG=C`, `LC_ALL=C`,
  `PYTHONNOUSERSITE=1`, and an empty `PYTHONPATH`;
- `SDKROOT=/Applications/Xcode.app/Contents/Developer/Platforms/MacOSX.platform/Developer/SDKs/MacOSX.sdk`;
- exact `CC` and `CXX` paths under the locked Xcode toolchain, plus
  `/usr/bin/ar`, `/usr/bin/ranlib`, and `/usr/bin/strip`;
- `CONFIG_SITE=/dev/null`, `PKG_CONFIG=/usr/bin/false`, empty
  `PKG_CONFIG_PATH`/`PKG_CONFIG_LIBDIR`, and no inherited compiler flags;
- `CPPFLAGS` containing only the exact OpenSSL and readline include paths,
  `LDFLAGS` containing only their exact library paths, and
  `MACOSX_DEPLOYMENT_TARGET=11.0`.

The configure argv is closed:
`./configure --prefix=$ROOT/python-3.14.7 --with-openssl=/opt/homebrew/Cellar/openssl@3/3.6.1 --with-openssl-rpath=auto --with-ensurepip=install --with-readline=readline --disable-test-modules`,
followed only by `/usr/bin/make -j2` and `/usr/bin/make install`. After build,
the verifier must inventory every native extension and run `/usr/bin/otool -L`
on every Mach-O file. Runtime linkage is limited to `/usr/lib`,
`/System/Library`, the task-local prefix, and the two exact Homebrew kegs above;
any other Homebrew or external path fails. `_ssl`, `_hashlib`, `readline`,
`_sqlite3`, and `zlib` must import, the complete extension-module inventory is
recorded, and any required module or linkage drift fails closed.

## Exact artifact set

The following set is closed. Every byte size and SHA-256 must match before an
archive is extracted or a wheel is installed.

| Role | Exact artifact | Bytes | SHA-256 |
| --- | --- | ---: | --- |
| Python source | `Python-3.14.7.tar.xz` | 24053924 | `3b48dac8fb59f62eaa67ac83c1eb12bda1b7a08406dd286e252c11a66be27f81` |
| Temporal CLI checksums | `checksums.txt` | 836 | `cc22cb0df0a9bab358500dce212616e8622b0649df68317d9858867d7dc69bd2` |
| Temporal CLI | `temporal_cli_1.9.1_darwin_arm64.tar.gz` | 43195714 | `41e0425378fcb4fb5766340b97435e20fe47bbff2d7bf644ec2d51f7662b7c56` |
| Temporal SDK | `temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl` | 13572589 | `a46970c35acf77dfe142ee2aa3504462a3ff7aa12abdada57e7e8e2488930cbc` |
| SDK dependency | `nexus_rpc-1.4.0-py3-none-any.whl` | 29645 | `14c953d3519113f8ccec533a9efdb6b10c28afef75d11cdd6d422640c40b3a49` |
| SDK dependency | `protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl` | 456039 | `cbc70b17ee27e28894c7fee8bb04be1abead49e936bc70eb60052531eee2079e` |
| SDK dependency | `types_protobuf-7.35.1.20260906-py3-none-any.whl` | 86419 | `5155e48569e0dabff303fdf578db96cd31ea9a4a63b18018a4ceac6b0ae17462` |
| SDK dependency | `typing_extensions-4.16.0-py3-none-any.whl` | 45571 | `481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8` |

The Python source contains one additional closed toolchain member that is not
downloaded separately: `Lib/ensurepip/_bundled/pip-26.2.1-py3-none-any.whl`,
bytes `1816632`, SHA-256
`sha256:71138adf1f4ca900cdb7d289c21b7494329f2332b6d85f0e1c42108c0384ed3e`.
The source archive digest transitively locks this member; extraction must
recompute its size and digest before `ensurepip` is allowed to run.

The exact release URLs are:

- `https://github.com/temporalio/cli/releases/download/v1.9.1/checksums.txt`;
- `https://github.com/temporalio/cli/releases/download/v1.9.1/temporal_cli_1.9.1_darwin_arm64.tar.gz`;
- `https://files.pythonhosted.org/packages/dd/89/91e8ed945b6e35f948e4cb01335bd8db0aa973f94d5ed86ead3c0f1fa6c2/temporalio-1.33.0-cp310-abi3-macosx_11_0_arm64.whl`;
- `https://files.pythonhosted.org/packages/11/52/6327a5f4fda01207205038a106a99848a41c83e933cd23ea2cab3d2ebc6c/nexus_rpc-1.4.0-py3-none-any.whl`;
- `https://files.pythonhosted.org/packages/32/72/98342feb672507c8f3a69e34b4fa8961f608edba5c1a48a6f47156d92cb5/protobuf-7.36.2-cp310-abi3-macosx_10_9_universal2.whl`;
- `https://files.pythonhosted.org/packages/44/4e/f63e826c68f77ef875506d72f225918800346545ee99847bc28f3394f18d/types_protobuf-7.35.1.20260906-py3-none-any.whl`;
- `https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl`.

The Python 3.14 dependency closure is exact: `temporalio==1.33.0` requires
`nexus-rpc==1.4.0`, `protobuf>=3.20,<8`, `types-protobuf>=3.20,<8`, and
`typing-extensions>=4.2,<5`; `nexus-rpc==1.4.0` additionally requires
`typing-extensions>=4.12.2`. The `python-dateutil` dependency is excluded by its
`python_full_version < "3.11"` marker, and no extras are selected. Any new,
missing, changed, or dynamically resolved dependency stops the action.

## License, provenance and security boundary

Expected package licenses are: CPython `PSF-2.0`, Temporal CLI `MIT`,
`temporalio` `MIT`, `nexus-rpc` `MIT`, `protobuf` `BSD-3-Clause`,
`types-protobuf` `Apache-2.0`, `typing-extensions` `PSF-2.0`, and bundled pip
`26.2.1` `MIT`. Protobuf's PyPI text `3-Clause BSD License` is the accepted
metadata spelling of `BSD-3-Clause`; no other mismatch is normalized. The
action must record the release/PyPI metadata projection, the installed
distribution metadata, every packaged license file present, and their digests.
A missing or conflicting expected license is a stop condition.

The embedded pip wheel has no external runtime dependencies but vendors code.
Its complete `*.dist-info/licenses/` tree, `pip/_vendor/vendor.txt`, and every
vendored license named by the PyPI `license_files` projection must be present
and hashed. The expected PyPI projection is version `26.2.1`, Python `>=3.10`,
license `MIT`, 22 listed license files, and no `Requires-Dist`. The acquisition
must use only this source-embedded wheel; it must not download or upgrade pip.

Official-source research on `2026-09-21` reconfirmed the Python release page,
the signed Temporal CLI GitHub release, the exact PyPI files and dependency
metadata, and `abi3` stable-ABI semantics. The public GitHub repository
security-advisory endpoints for `temporalio/temporal`, `temporalio/cli`, and
`temporalio/sdk-python` each returned an empty array. Exact-version OSV queries
for the five SDK packages and bundled pip each returned zero advisories. These are scoped
public observations, not complete vulnerability clearance. The acquisition
must repeat them and preserve raw response digests before installation; any
positive advisory, query failure, source ambiguity, yanked artifact, or
metadata conflict stops the action for review.

## Ownership and paths

Before plan acceptance, this plan plus six ProjectControl readers are the only
allowed repository writes:

- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md`;
- `plans/TF00_T2_T3_RUNTIME_CANDIDATE_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_FIXTURE_BOUNDED_RUNTIME_SUCCESSOR.md`;
- `plans/TF00_T2_T3_COMBINED_DURABLE_RUNTIME_ROUTE.md`;
- `plans/README.md`;
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`;
- `STATUS.md`.

After plan acceptance, the acquisition technical-candidate writer may create
only these three preexecution repository files:

- `feasibility/tf00/t2_t3_toolchain_acquisition_v1/LOCKS.json`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v1/acquire_toolchain.py`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v1/verify_acquisition.py`.

Those three files must be validated offline and independently reviewed at an
exact subject digest with `0/0/0`. Until that review passes, the acquisition
root and `ACQUISITION_RECORD.json` must remain absent and no candidate code may
perform network, extraction, compilation, installation or cleanup. Only after
candidate acceptance may the single authorized action create the fourth final
file:

- `feasibility/tf00/t2_t3_toolchain_acquisition_v1/ACQUISITION_RECORD.json`.

During final record publication, exactly one same-directory ephemeral path
matching `.ACQUISITION_RECORD.json.tmp.<pid>` is allowed. It is created with
`O_CREAT|O_EXCL`, written and `fsync`ed, then published with an atomic hard-link
that fails if the final target already exists; the temporary link is then
removed and the directory is `fsync`ed. Replacement of an existing final
record is forbidden, and final verification must prove the temporary absent.

The sole external write root is
`/tmp/veronica-tf00-t2-t3-acquisition-v1/`. It must be absent at preflight. The
writer must claim it with one exclusive `mkdir` that fails on `EEXIST`, then
create `.owner.json` with `O_CREAT|O_EXCL` as the first and only child write,
binding the acquisition ID and plan token. The marker is written and `fsync`ed
before any other child is created. If marker publication fails while the
newly-created directory is otherwise empty, remove that empty directory; any
other state is preserved for inspection. A pre-existing root is foreign state
and must not be deleted or reused. Final subpaths are `artifacts/`, `source/`,
`build/`, `python-3.14.7/`, `temporal-cli-1.9.1/`, `sdk-site/`, `home/`,
`tmp/`, and bounded `logs/`; download temporaries use `.partial` suffixes and
are atomically renamed only after size and digest verification.

## Network and resource envelope

All requests use HTTPS, reject userinfo, IP-literal hosts, non-default ports and
scheme downgrade, and record every hop. Python and PyPI artifact URLs allow
zero redirects and must finish on their initial hosts `www.python.org` and
`files.pythonhosted.org`. Each Temporal release URL allows exactly one `302`,
`307`, or `308` from `github.com` to
`release-assets.githubusercontent.com`; no other initial, intermediate or final
host is allowed. Metadata and advisory reads are limited to `www.python.org`,
`pypi.org`, `api.github.com`, `api.osv.dev`, `raw.githubusercontent.com`, and
`packaging.python.org`; they cannot supply install bytes.

The eight external artifacts have an exact aggregate body size of `81440737`
bytes. Every stream has a 15-second connect timeout, a 30-second no-progress
timeout, its exact per-artifact byte cap, and a 10-minute total transfer
deadline. Metadata/advisory responses have a separate aggregate 10 MiB cap and
1 MiB per-response cap. Content-Length mismatch fails before body use, and a
stream is aborted on byte `expected_size + 1`.

The entire action has a 75-minute monotonic deadline: at most 10 minutes for
preflight/research, 10 for transfer, 45 for build/install, 5 for verification,
and 5 for cleanup. The owned root is capped at 4 GiB, aggregate owned-process
RSS at 4 GiB, build parallelism at two jobs, and owned concurrent descendants
at eight. Each stdout and stderr log is capped at 16 MiB and aggregate logs at
64 MiB. Every subprocess belongs to one new owned process group; timeout,
resource breach or failure sends `TERM`, waits at most five seconds, sends
`KILL`, reaps all descendants, then enters cleanup. The technical candidate
must implement and its review must verify these caps before acquisition.

## Acquisition and installation contract

The action is one fail-closed acquisition with no fallback:

1. Require accepted plan and technical-candidate review=`0/0/0`, then recheck
   all immutable input digests, host observations, official metadata, licenses,
   advisory endpoints, root absence and resource budget before claiming the
   root with the exclusive directory/marker protocol.
2. Download only the eight locked external artifacts to `.partial` files under
   the exact HTTPS host/redirect and transfer envelope above. Verify byte size
   and SHA-256, verify that `checksums.txt` contains the exact CLI checksum,
   then atomically rename.
3. Inspect both archives before extraction. Reject absolute paths, `..`
   traversal, devices, FIFOs, sockets and hard links. The CLI archive rejects
   every symbolic link and must yield exactly one regular executable named
   `temporal`; record every other regular member. The CPython archive allows
   only these four exact relative symbolic links below top-level
   `Python-3.14.7/`, with no link-chain or root escape:

   - `Misc/mypy/_colorize.py -> ../../Lib/_colorize.py`;
   - `Misc/mypy/_pyrepl -> ../../Lib/_pyrepl`;
   - `Misc/mypy/token.py -> ../../Lib/token.py`;
   - `Misc/mypy/tomllib -> ../../Lib/tomllib`.

   Their provenance is CPython tag `v3.14.7`, commit
   `823f0323ee6ec1402088b73bce1a38473cac36dc`, tree
   `d046931f9fab3cb94b7179809be4961977819a8b`. Any other link or a mismatched
   target fails. The action records a canonical full member inventory digest,
   and extracts only after the complete inventory and paths pass.
4. Recompute the embedded pip wheel lock, then build CPython from the verified
   source with the exact clean environment/configure argv above, `umask 077`,
   two build jobs and no package-manager call. The prefix
   must resolve below the owned root. Verify
   `sys.version_info[:3] == (3, 14, 7)`,
   `platform.machine() == "arm64"`, `ssl.OPENSSL_VERSION == "OpenSSL 3.6.1 27 Jan 2026"`,
   user-site disabled, and no path outside the prefix in the installed
   interpreter's writable package locations.
5. Confirm bundled pip `26.2.1` and the two native wheel tags in the built
   interpreter's supported tag set. Install all five exact SDK wheels into
   `sdk-site/` using `python -m pip --isolated install --no-index --no-deps
   --no-compile --disable-pip-version-check --target <exact-sdk-site>` with
   `PIP_CONFIG_FILE=/dev/null`; do not run a resolver or contact an index.
   Validate distribution names, versions,
   requirements and licenses from installed metadata, run `pip check` against
   only the isolated target, and import the SDK plus runtime dependencies with
   user site and ambient `PYTHONPATH` disabled.
6. Verify the CLI reports version `1.9.1` without starting a server. Record
   executable and installed-tree digests, supported tags, import paths,
   metadata, license digests, tool outputs and process identities.
7. Write `ACQUISITION_RECORD.json` atomically only after all checks and cleanup
   finish. Prove no `.partial` file, temporary install path, listener, database,
   server, worker or owned child process remains. Preserve the successful final
   toolchain root for the later runtime gate; it remains non-authoritative and
   must not be executed as a runtime until separately authorized.

After all downloads are verified, build and install commands must be offline.
`PIP_NO_INDEX=1`, `PIP_DISABLE_PIP_VERSION_CHECK=1`,
`PIP_CONFIG_FILE=/dev/null`, the exact clean environment, explicit local
artifact paths, and candidate-defined blockers for `curl`, `wget` and package
manager commands are mandatory. Any attempted fallback download or
package-manager mutation fails the action.

## Failure and cleanup contract

An expected validation failure records a fail-closed acquisition result and
leaves T2/T3 `unknown`. If the root was created by this action, cleanup removes
only the owned root after terminating owned child processes, then proves the
root, partial files and processes absent. A foreign pre-existing root is never
removed. If cleanup or ownership cannot be proved, stop with the root preserved
for inspection and do not retry automatically.

No alternative URL, version, wheel, source distribution, interpreter,
dependency, package manager or retry is permitted. A new attempt after a
failed acquisition requires an explicit successor plan and owner authorization.

## Validation and review

Plan acceptance requires:

- `git diff --check`, UTF-8/LF/final-LF and exact-path checks;
- unchanged static, v1 and v2 candidate digests and absence of the external
  acquisition root and technical acquisition namespace;
- exact artifact/dependency/license/source/host/path/cleanup and authorization
  review by a reviewer who did not write this plan;
- review result exactly `0 blocker / 0 major / 0 minor`.

After plan acceptance, the exact three-file static technical candidate must
pass JSON duplicate-key, source compilation, UTF-8/LF/final-LF, symlink,
allowlist, AST/source-boundary, negative mutation, no-side-effect and
`git diff --check` validation. A reviewer who did not write it must reproduce
the lock, timeout/resource, redirect, extraction, process-group, ownership,
publication, cleanup and authorization checks and return exactly `0/0/0`.
Only that candidate review unlocks the one acquisition action.

The later acquisition result must pass the offline verifier, exact final
four-file namespace
inventory, all digest/version/path/license/import/metadata checks, CLI version
check, network-source ledger, partial/temp/process/listener/database absence
proof, upstream offline verifier/tests without invoking either runtime runner,
and `git diff --check`. It then requires
an independent exact acquisition-result review. Passing acquisition proves only
that the task-local toolchain is available; it does not prove Temporal runtime
behavior or T2/T3.

## Stop conditions

Stop on any input or host drift, source redirect outside the allowed hosts,
missing/yanked artifact, byte-size or digest mismatch, unexpected dependency or
extra, wheel-tag incompatibility, license conflict, positive or unavailable
advisory result, unsafe archive member, package-manager fallback, path escape,
write outside the allowlist, foreign root, disk/resource failure, unowned
process, cleanup gap, runtime/listener/database/credential activity, or review
result other than `0/0/0`.

## Initial review and correction

The initial exact plan review returned `1 blocker / 7 major / 1 minor`. It
found execution was allowed before review of the not-yet-written acquisition
code; bundled pip was outside the closure; ambient build inputs, redirects,
ownership/publication atomicity, resource bounds and CPython symlinks were not
closed; `STATUS.md` had a stale correction detail; and the offline regression
allowance conflicted with a broad non-goal. This corrected revision adds a
mandatory three-file technical-candidate review, locks bundled pip and the
complete build environment, defines exact redirects/resources/symlinks and
atomic ownership/publication, repairs the status chain, and limits predecessor
execution to offline verifiers/tests. No acquisition or installation occurred.
The corrected exact plan and all six readers then passed independent review
with `0 blocker / 0 major / 0 minor`. The plan was accepted and the exact
three-file acquisition technical candidate was subsequently created and
validated offline.

## Initial acquisition technical-candidate review

The exact three-file candidate at
`feasibility/tf00/t2_t3_toolchain_acquisition_v1/` passed its offline verifier,
the accepted static candidate's verifier and 19 tests, the preserved v1
verifier and 8 tests, the accepted v2 verifier and 15 tests, and
`git diff --check`. Its exact subject manifest is
`sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8`.

Independent review returned `1 blocker / 3 major / 0 minor`. The Blocker is
that signal and process-group cleanup can leave descendants running while
deleting the owned root and publishing `cleanup_complete=true`. The three
Majors are incomplete final-record recomputation; Homebrew `opt` linkage drift
plus incomplete Mach-O scope; and missing repeated Temporal CLI release,
signing and license provenance. The candidate is `rejected-preserved`, was not
executed, and cannot be corrected in place. No artifact was downloaded,
extracted, built or installed; the acquisition root and final record remain
absent.

## Rollback

Before acquisition, rollback is limited to this plan and its six reader
updates. A rejected acquisition technical candidate is preserved, never
executed or corrected in place; a replacement requires a distinct successor.
After a failed acquisition, remove only an owned scratch root when ownership
and process shutdown are proved; preserve an ambiguous root for inspection.
The rejected v1 candidate, accepted v2 candidate, static inputs and unrelated
user work remain untouched. No Git history is rewritten and no Commit is
authorized.

## Deviation

The old successor plan left the interpreter unspecified. This plan selects
CPython `3.14.7` rather than the locally present Python `3.10.21` because the
new interpreter must be task-local with reconstructable official provenance,
and because 3.10 is close to end of security support. The dependency closure
adds four exact PyPI wheels required by `temporalio==1.33.0`; they are
installation inputs only and do not change the accepted Temporal candidate.

## Remaining risk

No acquisition artifact has been persisted, extracted, built or installed;
official-source research consumed only bounded read-only metadata and source
projections. The rejected technical candidate also leaves process cleanup,
final-result recomputation, exact linkage scope and CLI provenance unresolved.
A corrected source build could still fail on the locked macOS toolchain,
public advisory feeds are not complete
vulnerability clearance, and a successful SDK import does not prove server or
fixture behavior. Runtime cleanup, T2/T3 evidence and dispositions remain
unproved and unauthorized.

## Next action

The distinct [T2/T3 acquisition candidate correction](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION.md)
plan passed independent exact review=`0/0/0`. The rejected v1 candidate and
this predecessor route remain immutable and closed; the correction plan is
accepted as a plan-only input. The owner subsequently authorized and consumed
the distinct v2 three-file candidate write; its current state is:

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrection={tf00-t2-t3-toolchain-artifact-acquisition-correction, blocked, candidate-review-failed-route-closed, this-plan-plus-seven-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v1; PredecessorCandidateManifestSHA256=sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8; PredecessorReviewCounts=1/3/0; OwnerAuthorization=consumed; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/2/1; InitialPlanReviewSubjectSHA256=sha256:b578d1ddd607d636eee679d34337efbfd972fb745ad76e5cb7ea8dfedcc020bd; InitialPlanReviewFindings=process-identity-signal-publication-plus-metadata-claim-order-plus-inherited-contract-binding-plus-v1-hash-wording; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/2/1; CorrectedPlanReviewSubjectSHA256=sha256:3a323cd040746099d2b3fd5b938d5d59194cbd16ee35d748dad9cbbbc03fe206; CorrectedPlanReviewFindings=host-sigwait-and-separated-supervisor-kill-plus-incomplete-inherited-overrides-plus-static-dynamic-final-verification-plus-status-link; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=1/0/1; SecondCorrectedPlanReviewSubjectSHA256=sha256:98ccf89af24e663adfe213fe2a713b97ab5a42137622961d45729737fa1da98e; SecondCorrectedPlanReviewFindings=sigchld-zombie-pin-and-unresponsive-supervisor-plus-nine-item-wording; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=1/1/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:6823efa99e7988a3c9af19b99e90fb8fba01a8a1470c7d86810be4b2d23448c8; ThirdCorrectedPlanReviewFindings=active-command-parent-death-orphan-plus-process-observer-recursion; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=passed; FourthCorrectedPlanReviewCounts=0/0/0; FourthCorrectedPlanSHA256=sha256:58ba6a66b41e47305defd9362a5cfa0bfc0ca80038d4dfc121ee676cb191155d; FourthCorrectedPlanReviewSubjectSHA256=sha256:fdc4693e86b7bca262458b5fbbd24a50dd8a2f0903c6e1d1696b8cdaa876f2f5; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-with-reviewer-nonrepeat-fault-observation; CandidateValidationSummary=offline-verifier-20-static-17-process-fault-19-mutation-plus-compile-plus-static-19-plus-v1-8-plus-v2-15-plus-direct-gates-plus-predecessor-projection-preservation-plus-git-diff-check-plus-reviewer-first-descendant-fault-nonzero-then-four-full-and-twenty-focused-passes; CorrectionCandidateLocksSHA256=sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51; CorrectionCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; CandidateReviewSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewFindings=internal-entrypoint-execution-bypass-plus-exact-dependency-and-installed-requirements-plus-all-architecture-macho-plus-complete-resource-deadline-and-cap-enforcement; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v2; CorrectionCandidateFiles=3; ArtifactAcquisitionAuthorization=not-granted-by-correction-plan; InstallAuthorization=not-granted-by-correction-plan; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; PredecessorState=rejected-preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-acquisition-candidate-correction-successor-plan; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`

The owner has now authorized the distinct [T2/T3 acquisition candidate
correction successor R2](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION_R2.md)
as plan-only work.

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrectionR2={tf00-t2-t3-toolchain-artifact-acquisition-correction-r2, blocked, eighth-corrected-plan-review-failed-route-closed, this-plan-plus-eight-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1; OwnerAuthorization=consumed; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v2; PredecessorCandidateState=rejected-preserved; PredecessorCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; PredecessorReviewCounts=1/3/0; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/4/0; InitialPlanReviewSubjectSHA256=sha256:af495c2be6ee886431b456ecbe822624100ed7121737763e1e81d750455fa2b0; InitialPlanReviewFindings=supervisor-preidentity-death-plus-total-cleanup-deadline-plus-target-signal-mask-plus-metadata-transfer-order-plus-record-verifier-order-plus-unlocked-lipo-architecture-set; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/2/1; CorrectedPlanReviewSubjectSHA256=sha256:6b77242206433d35edd30358cb2e3ce7f2617d897aaa8a36e53d9f2e38ea8f67; CorrectedPlanReviewFindings=continuous-rss-and-root-cap-monitoring-plus-durable-postclaim-closeout-plus-scm-rights-fd-closure; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=2/1/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:e23aea547f505e5f27bd82da5a1dfe8fbba077b40a0b549829356876304e3e7c; SecondCorrectedPlanReviewFindings=postclaim-verifier-child-allowlist-plus-direct-parent-wait-closeout-plus-retained-raw-sample-stream; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=2/2/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:d95d71e88c904cb6d428113151b125b2a296f8f060fc4ce31541ded00233ae37; ThirdCorrectedPlanReviewFindings=launcher-lifetime-signal-boundary-plus-closeout-writer-terminal-evidence-plus-monitor-coverage-through-closeout-plus-raw-closeout-cap-separation; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=failed; FourthCorrectedPlanReviewCounts=2/1/0; FourthCorrectedPlanReviewSubjectSHA256=sha256:5225589e6973bac1bcaf57ed649c0f6da09225e600626eb4124d0f9700d03230; FourthCorrectedPlanReviewFindings=worker-supervisor-hard-stop-order-plus-postworker-launcher-death-orphans-plus-undefined-direct-caller-receipt-evidence; FifthPlanCorrectionState=completed; FifthCorrectedPlanReviewState=failed; FifthCorrectedPlanReviewCounts=2/1/0; FifthCorrectedPlanReviewSubjectSHA256=sha256:a66ca7b16b5bb67f90eed4898122004366dffea6de3cb47f47c5f4374a6fca4f; FifthCorrectedPlanReviewFindings=nonparent-reap-and-worker-kill-plus-controller-deadline-enforcer-plus-receipt-terminal-self-reference; SixthPlanCorrectionState=completed; SixthCorrectedPlanReviewState=failed; SixthCorrectedPlanReviewCounts=2/1/0; SixthCorrectedPlanReviewSubjectSHA256=sha256:456221564a3d6052fa3a8654b2b46bddcdf3c13ec07f2b50a63fc6933d45227c; SixthCorrectedPlanReviewFindings=pre-supervisor-controller-deadline-gap-plus-unowned-controller-pgid-plus-early-worker-kill-order; SeventhPlanCorrectionState=completed; SeventhCorrectedPlanReviewState=failed; SeventhCorrectedPlanReviewCounts=2/1/0; SeventhCorrectedPlanReviewSubjectSHA256=sha256:9d5ce1a7edecb4b78fbe82d05a74afeb5ca87d6662de7f0915a1fcf3b4e2b2c8; SeventhCorrectedPlanReviewFindings=stuck-controller-launcher-zombie-schedule-plus-early-terminal-supervisor-nine-descendant-peak-plus-terminal-supervisor-unowned-gate-fd; EighthPlanCorrectionState=completed; EighthCorrectedPlanReviewState=failed; EighthCorrectedPlanReviewCounts=0/1/0; EighthCorrectedPlanReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; EighthCorrectedPlanReviewFindings=make-j2-unbounded-transitive-descendant-fanout; CorrectionCandidateWriteAuthorization=not-granted; CorrectionCandidateState=not-created; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ExecutionOutputState=record-closeout-receipt-not-created; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-process-budget-build-topology-authority-correction-plan; NoInPlaceCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticCorrection=true; NoAutomaticStepExpansion=true`

The distinct v2 three-file candidate passed its primary offline validation.
Independent exact review returned `1 blocker / 3 major / 0 minor`; it is now
immutable `rejected-preserved`. The Blocker is unauthenticated direct use of
the internal watchdog/exec-wrapper entry points after a future execution gate
opens. The Majors are incomplete exact dependency and installed-requirement
validation, missing all-architecture Mach-O inspection, and incomplete total,
verification and cleanup deadlines plus resource-cap enforcement. Artifact
acquisition and installation were not consumed, and the route is closed
without automatic correction.

## Current T2/T3 process-budget and build-topology authority correction

The owner authorized the distinct [T2/T3 process-budget and build-topology authority correction](TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md) as plan-only work after the R2 review returned `0/1/0`, then delegated the reviewed accept/reject decision. Plan reviews returned `1/1/0`, `0/1/0`, then `0/0/0`; closeout review returned `0/0/0`. The authority correction is accepted. The owner separately authorized v3 candidate writing; that authorization is consumed. The exact three-file candidate was independently reviewed at `5 blocker / 3 major / 0 minor` and is `rejected-preserved`; the route is closed with no automatic correction. Acquisition, installation and runtime remain unauthorized.

`CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection={tf00-t2-t3-process-budget-build-topology-authority-correction, accepted, v3-candidate-review-failed-route-closed, this-plan-plus-nine-readers}; token=tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1; OwnerAuthorization=consumed-for-plan-only; AuthorityDecisionAuthorization=consumed-by-owner-delegation; R2State=blocked-preserved; R2ReviewCounts=0/1/0; R2ReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; R2Finding=make-j2-unbounded-transitive-descendant-fanout; AuthorityDecisionCandidate=replace-unenforceable-transitive-count-and-hard-aggregate-rss-claims-with-structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/1/0; InitialPlanReviewSubjectSHA256=sha256:3c68b9b2fa4ce3d55cd271f1b20c1d45f9949f35bfa4ba8441ac59758eb5b46d; InitialPlanReviewFindings=macos-rlimit-as-advisory-alias-plus-incomplete-phase-role-limit-mapping; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/1/0; CorrectedPlanReviewSubjectSHA256=sha256:f1cb4ba8ed17e89e1719b05523fde8a5a65611d3566f46e8eb15650274a863a7; CorrectedPlanReviewFindings=receipt-cleanup-two-registered-group-state; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=passed; SecondCorrectedPlanReviewCounts=0/0/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CloseoutReviewSubjectSHA256=sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6; AuthorityAcceptanceReviewState=passed; AuthorityAcceptanceReviewCounts=0/0/0; AuthorityAcceptanceReviewSubjectSHA256=sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9; AuthorityDecisionState=accepted; AcceptedAuthority=structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-limited-offline-checks; CandidateReviewState=failed; CandidateValidationSummary=v3-offline-verifier-20-static-12-cli-gate-19-mutation-plus-compile-plus-static-19-plus-runtime-v1-8-plus-runtime-v2-15-plus-v2-preservation-plus-git-diff-check; CorrectionCandidateLocksSHA256=sha256:0e64dcd9dc828abb83cdf3dc787b125d6d969f4ddcf23937cf1be2c1c8e13397; CorrectionCandidateSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewCounts=5/3/0; CandidateReviewSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewFindings=python-probe-allowlist-plus-macho-magic-plus-supervision-cleanup-state-machine-plus-publication-linearization-plus-launcher-raw-wait-plus-observation-gap-plus-active-dependency-closure-plus-missing-fault-harness; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-decision-required-to-retire-route-or-authorize-distinct-successor; NoCandidateWrite=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`
