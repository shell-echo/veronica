# TF00 T2/T3 toolchain and artifact acquisition candidate correction

## Status and authorization

`blocked`

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrection={tf00-t2-t3-toolchain-artifact-acquisition-correction, blocked, candidate-review-failed-route-closed, this-plan-plus-seven-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-candidate-review-failed-route-closed-v1; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v1; PredecessorCandidateManifestSHA256=sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8; PredecessorReviewCounts=1/3/0; OwnerAuthorization=consumed; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/2/1; InitialPlanReviewSubjectSHA256=sha256:b578d1ddd607d636eee679d34337efbfd972fb745ad76e5cb7ea8dfedcc020bd; InitialPlanReviewFindings=process-identity-signal-publication-plus-metadata-claim-order-plus-inherited-contract-binding-plus-v1-hash-wording; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=1/2/1; CorrectedPlanReviewSubjectSHA256=sha256:3a323cd040746099d2b3fd5b938d5d59194cbd16ee35d748dad9cbbbc03fe206; CorrectedPlanReviewFindings=host-sigwait-and-separated-supervisor-kill-plus-incomplete-inherited-overrides-plus-static-dynamic-final-verification-plus-status-link; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=1/0/1; SecondCorrectedPlanReviewSubjectSHA256=sha256:98ccf89af24e663adfe213fe2a713b97ab5a42137622961d45729737fa1da98e; SecondCorrectedPlanReviewFindings=sigchld-zombie-pin-and-unresponsive-supervisor-plus-nine-item-wording; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=1/1/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:6823efa99e7988a3c9af19b99e90fb8fba01a8a1470c7d86810be4b2d23448c8; ThirdCorrectedPlanReviewFindings=active-command-parent-death-orphan-plus-process-observer-recursion; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=passed; FourthCorrectedPlanReviewCounts=0/0/0; FourthCorrectedPlanSHA256=sha256:58ba6a66b41e47305defd9362a5cfa0bfc0ca80038d4dfc121ee676cb191155d; FourthCorrectedPlanReviewSubjectSHA256=sha256:fdc4693e86b7bca262458b5fbbd24a50dd8a2f0903c6e1d1696b8cdaa876f2f5; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-with-reviewer-nonrepeat-fault-observation; CandidateValidationSummary=offline-verifier-20-static-17-process-fault-19-mutation-plus-compile-plus-static-19-plus-v1-8-plus-v2-15-plus-direct-gates-plus-predecessor-projection-preservation-plus-git-diff-check-plus-reviewer-first-descendant-fault-nonzero-then-four-full-and-twenty-focused-passes; CorrectionCandidateLocksSHA256=sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51; CorrectionCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewState=failed; CandidateReviewCounts=1/3/0; CandidateReviewSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; CandidateReviewFindings=internal-entrypoint-execution-bypass-plus-exact-dependency-and-installed-requirements-plus-all-architecture-macho-plus-complete-resource-deadline-and-cap-enforcement; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v2; CorrectionCandidateFiles=3; ArtifactAcquisitionAuthorization=not-granted-by-correction-plan; InstallAuthorization=not-granted-by-correction-plan; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; PredecessorState=rejected-preserved; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-acquisition-candidate-correction-successor-plan; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`

The owner authorized this distinct correction plan after the predecessor's
independent technical-candidate review returned `1 blocker / 3 major / 0
minor`. The plan later passed independent review=`0/0/0`, and the owner's
next message authorized the distinct v2 three-file candidate write. That write
authorization is now consumed. It does not authorize downloading an artifact,
installing a toolchain, executing the `--execute` acquisition action, running a fixture or
runtime, using a credential, publishing a result, or creating a Commit.
The offline describe/gate/self-test/process-helper modes required by Validation
remain allowed within the candidate-review boundary.

## Scope

This plan defines the exact correction contract for a new three-file candidate:

- `feasibility/tf00/t2_t3_toolchain_acquisition_v2/LOCKS.json`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v2/acquire_toolchain.py`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v2/verify_acquisition.py`.

The candidate must preserve the accepted acquisition artifact, dependency,
version, digest, build, network, resource, ownership and authorization bounds,
while closing the predecessor's process cleanup Blocker and three Major
finding groups. Its task-local root is
`/tmp/veronica-tf00-t2-t3-acquisition-v2`; a later final record, if separately
authorized, is
`feasibility/tf00/t2_t3_toolchain_acquisition_v2/ACQUISITION_RECORD.json`.

## Non-goals

- Do not edit, execute, import, rebind or otherwise reuse code from the
  rejected `feasibility/tf00/t2_t3_toolchain_acquisition_v1/` candidate.
  Read-only hashing is allowed solely to prove that its already recorded bytes
  and subject identity remain unchanged; it cannot create a new authority
  identity or implementation input.
- Do not change the eight install artifacts, CPython `3.14.7`, Temporal CLI
  `1.9.1`, embedded Server `1.32.0`, `temporalio==1.33.0`, the five-wheel SDK
  closure, accepted static/runtime candidate semantics, or T2/T3 fixtures.
- Do not download, extract, build, install, open a listener, start Temporal,
  run a worker or workflow, access SQLite, read a credential, or create an
  acquisition result during this plan step.
- Do not publish a T2/T3 disposition, Gate/Evidence, BP05 input, Application or
  Module maturity claim, or Commit.

## Accepted authority inputs

The correction consumes only these immutable repository facts:

- accepted static manifest
  `feasibility/tf00/t2_t3_durable_runtime_v1/CANDIDATE_MANIFEST.json` at
  `sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586`;
- accepted runtime correction locks
  `feasibility/tf00/t2_t3_runtime_v2/LOCKS.json` at
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`;
- accepted acquisition-plan technical projection, extracted and bound exactly
  as described below rather than trusting the mutable reader/status portions
  of `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md`;
- rejected predecessor subject
  `sha256:ba40afad8a603d5ed33d633b2ce817668379a2c62aa2c0f80a4be3bbc17240b8`,
  composed only of the following preserved files:
  - `LOCKS.json`, bytes `16600`,
    `sha256:830067d735f3399ae552423c6c5eb894b5e46a090d9e144fee6100df4f4810e7`;
  - `acquire_toolchain.py`, bytes `69734`,
    `sha256:a990d2221f7c79b98e87fd6901ac58fde6ab91dbb4b5eda8a8d7b213e2ec4edd`;
  - `verify_acquisition.py`, bytes `29815`,
    `sha256:b371810809b3de5fb88b3f4cdd0ad52f7914ac7dd90d5cc8fbdaa06aa4b03320`.

The predecessor is evidence of rejected behavior only. It is not an
implementation source. The v2 writer must construct a distinct candidate from
the accepted acquisition contract and this correction plan.

The accepted static input fixes the Temporal CLI provenance values used here:
tag `v1.9.1`, tag commit
`1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde`, release URL
`https://github.com/temporalio/cli/releases/tag/v1.9.1`, MIT license URL
`https://raw.githubusercontent.com/temporalio/cli/v1.9.1/LICENSE`, and license
SHA-256
`sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612`.
These values may be revalidated from official sources during an independently
authorized acquisition, but this plan does not perform that network access.

### Frozen inherited acquisition projection

The inherited acquisition contract is the UTF-8 byte slice of
`plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md` beginning with the first
exact line `## Scope\n` and ending immediately before the first exact line
`## Initial review and correction\n`. Its length is `22992` bytes and its
SHA-256 is
`sha256:8fafec20e409d73c172a7b2014b14a6b006d44ccc3f9de75dd3a6dda459b2d4e`.
The historical accepted plan-review subject recorded by the predecessor lock
is
`sha256:96d00b02695a519f4be2c42bed6ef45975e999dcb232e815324208e035b0cf59`;
it identifies that review event but is not used as a substitute for the
self-contained byte projection above.

The frozen projection retains the eight-artifact set, dependency closure,
versions, digests, archive policy, build inputs and environment, network
allowlists and caps, resource limits, ownership marker, publication protocol,
authorization matrix and no-retry rule. This correction supersedes only these
specific inherited clauses:

1. v1 namespace/root/record paths become the v2 paths in Scope;
2. process, signal, cleanup and publication-commit behavior becomes Required
   correction 1;
3. the preflight/root-claim/metadata order and final verifier become Required
   correction 2;
4. Homebrew loader names and Mach-O coverage become Required correction 3;
5. CLI release/signing/license provenance becomes Required correction 4.
6. ProjectControl ownership becomes this plan plus the seven readers listed in
   Ownership and authorization, replacing the predecessor's plan-plus-six
   reader set.
7. A candidate review never unlocks execution automatically: after v2 review
   the owner must separately authorize acquisition/install and the eight
   current paths must publish that authorization before the gate can open.
8. The exact v2 root subpaths are the inherited `artifacts`, `source`, `build`,
   `python-3.14.7`, `temporal-cli-1.9.1`, `sdk-site`, `home`, `tmp` and `logs`,
   plus `raw-metadata`; its append-only ledger is exactly
   `raw-metadata/ledger.jsonl` and response bodies use a candidate-locked
   ordinal/request-ID filename below that directory.
9. A metadata-stage failure uses the preserved-partial-ledger disposition in
   Required correction 2 instead of the inherited general owned-root deletion
   rule. Other failure stages retain the inherited cleanup rule unless process
   or ownership ambiguity requires preservation.

Every other projected byte remains binding. Extraction length/digest drift or
an attempted override outside this nine-item list stops the route.

## Required corrections

### 1. Process, signal, cleanup and publication closure

Before the first external side effect, including root claim or network access,
the standalone action process must block `SIGINT`, `SIGTERM` and `SIGHUP` with
`pthread_sigmask`, save the
incoming mask and handlers, create a nonblocking wake pipe, initialize an empty
process registry and start one daemon signal-controller thread. The controller
uses only `signal.sigwait`, which is present in the locked host
`/usr/bin/python3` 3.9.6; it never uses `sigwaitinfo` or `sigtimedwait`. It
serializes each consumed signal under the publication-transition mutex, treats
the three signals as abort before commit and as post-completion after the
boundary, sets the monotonic abort latch for a pre-commit signal, and wakes the
main loop. It does not mutate a file or run cleanup.

Execution mode is process-terminal and cannot be imported as a library call.
After explicit child/process cleanup, descriptor closure, fsync and result
publication, the main thread terminates with `os._exit(status)` while the three
signals remain blocked. The operating system destroys the daemon controller
and process-local mask atomically with process exit. The program therefore
does not stop the controller or restore a signal mask in execution mode and has
no controller-shutdown-to-mask-restoration window. Describe, gate and offline
test modes never start this controller; controller tests run in bounded helper
processes whose terminal status is observed by the test parent.

Each external command uses one candidate-owned watchdog that is both the new
session leader and the sole PGID anchor. The acquisition parent first sets
`SIGCHLD=SIG_DFL` with flags `0` through macOS `sigaction` via standard-library
`ctypes`, reads it back and requires `SA_NOCLDWAIT` absent. It then creates a
provisional registry slot, private ready/control/start-gate pipes and exact
stdout/stderr pipe actions before
`os.posix_spawn(..., setsid=True, setsigdef=(SIGCHLD,), setsigmask=())` starts
the same reviewed candidate in `--watchdog` mode. POSIX spawn either fails
without transferring a child or returns the parent's direct-child watchdog
PID, which is stored immediately.

The watchdog requires PID=PGID=SID, sets and reads back its own
`SIGCHLD=SIG_DFL` with no `SA_NOCLDWAIT`, installs a `TERM` handler that latches
cleanup without exiting, sends its identity and a per-spawn nonce over the
ready pipe, and waits at the start gate. The parent independently requires the
same PID/PGID/SID, records kernel birth seconds/microseconds from
`proc_pidinfo(PROC_PIDTBSDINFO)`, registers kqueue
`filter=KQ_FILTER_PROC`, `flags=KQ_EV_ADD|KQ_EV_ENABLE`,
`fflags=KQ_NOTE_EXIT`, authenticates the nonce and activates the registry before
releasing the gate. Parent EOF before release makes the watchdog exit without
starting an external command.

After release, the watchdog starts the same candidate in `--exec-wrapper` mode
as its direct child with `os.posix_spawn(...,
setpgroup=watchdog_pgid, setsigdef=(SIGCHLD,), setsigmask=())`. The wrapper
verifies the expected PGID/SID, SIGCHLD disposition and unblocked
`SIGINT`/`SIGTERM`/`SIGHUP`, applies the locked cwd, environment and resource
limits, then `execve`s the exact allowed command without forking. The watchdog
records the target PID and birth tuple but the watchdog PID remains the stable
group identity. It does not reap the target merely to poll; kqueue reports
target exit, and `waitpid` occurs exactly once after exit.

The parent and watchdog both enumerate process-group membership in-process
through bounded `libproc` calls loaded with `ctypes`:
`proc_listallpids` supplies candidate PIDs and
`proc_pidinfo(PROC_PIDTBSDINFO)` supplies PID, PPID, PGID, state and birth
identity; `getsid` confirms the session. `/bin/ps` is forbidden for ownership,
monitoring and absence decisions, so observation creates no helper process and
cannot recurse into the registry. Two complete stable enumeration passes plus
`killpg(pgid, 0) -> ESRCH` are required for final group absence.

The watchdog continuously monitors the parent control pipe as well as target
status. Parent EOF at any time after release, including parent `SIGKILL`, crash
or abrupt `_exit`, is a cleanup command. The watchdog sends `TERM` to its own
PGID while its handler keeps the anchor alive, waits the locked grace, and if
members remain sends `KILL` to the PGID, intentionally terminating itself and
the target group. If TERM succeeds, it reaps the target and exits. Thus an
active command cannot outlive a single acquisition-parent failure.

While the parent lives, the watchdog remains its unreaped direct child until
the complete command group is closed. A watchdog crash therefore leaves a
watchdog zombie owned by the parent, pinning the PGID against reuse. Before
every group signal the parent requires the active registry entry, no prior
watchdog `waitpid`, and either the matching live birth tuple or the exact
watchdog zombie with matching PPID/PGID/SID. It then sends TERM, waits the
grace, revalidates the pin and sends KILL if needed. Once in-process enumeration
shows only the pinned watchdog zombie, the parent calls `waitpid` exactly once
and requires `killpg -> ESRCH` plus two empty stable enumeration passes. An
identity mismatch, `ECHILD`, unexpected auto-reap, foreign member, double wait
or unavailable probe preserves the root and forbids success.

Normal completion uses an authenticated watchdog result containing the target
identity and status. The parent independently confirms the group contains only
the live watchdog, sends the authenticated close command, observes watchdog
exit without reaping, then applies the same pinned-zombie wait/absence sequence.
The recoverable fault model covers either acquisition-parent failure or
watchdog failure while its counterpart is alive. Simultaneous uncatchable
termination of both processes and host power loss are outside this software
cleanup boundary; they cannot publish success and require later root/process
inspection before any successor.

The acquisition root may be removed only after every registry entry reaches
the exact terminal state `verified-group-absent-and-direct-child-reaped`, all
log threads/descriptors are closed, listeners are absent, and the marker still
proves exact ownership. Otherwise the root is preserved. A record must never
claim `cleanup_complete=true` or `owned_processes_absent=true` unless these
facts are recomputed after cleanup.

Success publication has one explicit linearization boundary: acquisition of
the publication-transition mutex by the main thread after all verification and
cleanup. While holding it, the action must reject a set abort latch, verify an
empty terminal registry and set `publication-committing`. Mutex acquisition
defines the ordering: the signal controller wins the mutex and latches a
pre-completion signal, or the main thread wins and any subsequently consumed
signal is post-completion. The main thread keeps the mutex through the reviewed
same-directory temporary-file/fsync/hardlink/fsync protocol and transition to
`publication-committed`, then explicitly closes descriptors and calls
`os._exit`. A pre-boundary signal or exception forbids success publication. A
post-boundary I/O exception must leave either the committed immutable record or
no destination, never an ambiguous replacement; a post-completion signal does
not rewrite a committed record.

Offline tests must cover: command exit with same-group descendants, a
descendant ignoring `TERM`, inherited `SIGCHLD=SIG_IGN`, simulated
`SA_NOCLDWAIT`, watchdog-zombie retention, `ECHILD`, birth-identity mismatch
and simulated PID/PGID reuse, signal arrival before root claim, provisional
watchdog registration, pre-release parent EOF, active-command parent death,
watchdog crash with an active target, child abort-mask reset, immediately before
publication-mutex acquisition and immediately after it, process-terminal
`os._exit`, plus cleanup-probe
failure, foreign root and marker mismatch. Each local helper test must prove
its own process/session group absent before returning and must create no
network, listener, install or runtime side effect.

### 2. Durable metadata capture and independent final verification

This correction changes the inherited claim order. The action first performs
all read-only local checks: accepted-input digests, frozen projection digest,
host/build inputs, root and record absence, path allowlists, resource budget
and signal-controller readiness. It then claims the absent v2 root and fsyncs
its owner marker, raw-metadata directory and append-only ledger before making
the first official metadata, license or advisory request. Artifact transfer,
extraction, build and installation remain forbidden until every required
metadata response has passed validation.

Each completed response is written by exclusive temporary creation, file
fsync, no-replace rename and directory fsync; its request identity, response
path, status, byte length and SHA-256 are then appended to and fsynced in the
ledger before the next request begins. If a metadata query fails, the action
closes network resources, performs process/signal closeout, downloads no
install artifact, preserves the owned root and completed raw responses for
inspection, and may publish only a failure record with
`metadata_complete=false`,
`root_preserved_for_inspection=true`, `cleanup_complete=false` and disposition
`owned-root-preserved-partial-metadata-no-retry`. A partial ledger can never
support success or automatic retry.

`verify_acquisition.py` must treat `ACQUISITION_RECORD.json` as a claim, not as
the source of truth. In final mode it independently walks the complete v2 root
and recomputes relative path, file type, mode, byte length and SHA-256 for every
entry; validates the owner marker; recomputes the canonical tree digest;
parses installed distribution metadata and requirements; hashes every packaged
license and bundled-pip vendor license; checks imports and exact versions with
the task-local interpreter; checks CLI version; and reruns Mach-O inspection.
The comparison is field-specific:

- deterministic preexecution constraints are checked against `LOCKS.json`,
  including required/forbidden path roles, artifact inputs, versions,
  dependency and license rules, allowed loader paths, metadata request set,
  resource limits and absence policy;
- execution-produced evidence is checked against the record after independent
  recomputation, including the actual complete tree entries and tree digest,
  build/log outputs, raw response files and ledger, extension inventory,
  installed license files, Mach-O inventory, process identities and absence
  observations.

`LOCKS.json` defines the schema and constraints for dynamic evidence but does
not pretend to contain unpredictable build-output paths, log digests or final
tree digests. Every record entry must be explained by a locked role/rule, and
every required locked role must have matching independently recomputed record
evidence; extra, missing or mismatched evidence fails.

Bounded raw official metadata responses used by the acquisition must be stored
under the owned root with their request identity, status, body length and body
SHA-256. The verifier must parse those raw bytes and independently regenerate
the PyPI dependency/license projections, GitHub release/tag/commit verification
projection, CLI license digest, advisory query set and network-source ledger.
Record-only summaries cannot satisfy this check. The verifier also recomputes
the absence of partial/temp files, databases, listeners and every registered
PGID. Success requires all recomputed projections to match; a failure record
must accurately distinguish removed owned root, preserved ambiguous root and
cleanup failure.

Offline candidate validation may exercise the final verifier only against
synthetic local trees and metadata snapshots. It must not contact a network,
execute a downloaded binary, build Python or install a wheel.

### 3. Homebrew linkage and complete Mach-O scope

The v2 lock must distinguish the immutable Homebrew keg inputs from their
loader install names. The only additional loader-name prefixes are exactly:

- `/opt/homebrew/opt/openssl@3/`, which must resolve through the current
  read-only symlink to `/opt/homebrew/Cellar/openssl@3/3.6.1/`;
- `/opt/homebrew/opt/readline/`, which must resolve through the current
  read-only symlink to `/opt/homebrew/Cellar/readline/8.3.3/`.

Preflight and final verification must use `lstat` plus `realpath` to bind each
`opt` link to the exact keg, and fail on absence, retargeting, a non-symlink or
any other Homebrew prefix. The existing `/usr/lib`, `/System/Library`, exact
kegs and task-local-root allowances remain closed.

Mach-O detection must scan every regular file below the complete acquisition
root, including the Python prefix, installed SDK target, Temporal CLI and
copied metadata; it cannot rely on filename extensions or executable bits. It
must recognize thin 32/64-bit and FAT/FAT64 magic in both byte orders. Each
detected file is inspected with `/usr/bin/otool -L`; dylibs are also inspected
with `/usr/bin/otool -D`. Every architecture slice and every loader path must
pass the same allowlist, and the record and final verifier must agree on the
complete relative-path inventory.

### 4. Temporal CLI release, signing and license provenance

The v2 lock must carry the exact static tag, tag commit, release URL, two
release assets and CLI license URL/digest above. Acquisition preflight must
query the official GitHub release-by-tag, tag/ref and resolved commit endpoints,
require tag `v1.9.1`, resolved commit
`1de87a9f26991bf4f5c0a5ff96f2cea8d7a3cbde`, a non-draft/non-prerelease
release, the two exact asset names, and a successful GitHub verification
projection for the resolved tag/commit. Missing, unverifiable or inconsistent
signing data stops the action; it cannot be converted to an unsigned fallback.

The raw GitHub responses and raw CLI license bytes must be retained under the
owned root before later offline verification. The CLI license must recompute to
`sha256:692992f9a78f825b332d03f9b98aeb6cd5823ae884572af02e79f17327aa0612`
and identify MIT. The CLI archive and checksums remain two of the same eight
install artifacts; release and license reads are bounded metadata responses,
not extra install bytes. The metadata ledger is appended and fsynced after
each successful response so a later query failure does not erase prior
provenance; a partial ledger cannot support success.

## Ownership and authorization

Before plan review, only this plan plus seven ProjectControl readers may be
modified (eight paths total):

- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md`;
- `plans/TF00_T2_T3_RUNTIME_CANDIDATE_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_FIXTURE_BOUNDED_RUNTIME_SUCCESSOR.md`;
- `plans/TF00_T2_T3_COMBINED_DURABLE_RUNTIME_ROUTE.md`;
- `plans/README.md`;
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`;
- `STATUS.md`.

The v2 namespace must remain absent until this plan and all seven readers pass
independent exact review=`0 blocker / 0 major / 0 minor`. A later owner message
is required to authorize the distinct three-file candidate write. Candidate
review=`0/0/0` is then required before acquisition/install authorization can be
reconsidered. Neither the predecessor's suspended grant nor this plan opens an
execution gate automatically.

## Validation and review

Plan validation requires:

- current HEAD and dirty-tree inventory recorded in task context, with no
  unrelated file modified;
- frozen inherited projection extraction length and SHA-256 reproduced;
- predecessor namespace inventory, byte lengths, three file digests and
  subject manifest unchanged;
- v2 namespace, v2 acquisition root and v2 final record absent;
- this-plan-plus-seven-reader tuple/detail exact and unique, with a direct link
  to this plan in every reader;
- explicit mapping from all four predecessor finding groups to the correction
  rules and negative tests above;
- UTF-8, LF, final LF, trailing-whitespace, exact-path and `git diff --check`;
- independent exact plan review=`0 blocker / 0 major / 0 minor` by a reviewer
  who did not write the plan.

After separate authorization, candidate validation must include strict JSON
duplicate-key checks, source compilation, exact three-file allowlist, symlink
and path checks, no-side-effect describe/gate modes, and offline positive and
negative tests for all four corrections. Static verifier plus 19 tests,
rejected runtime-v1 verifier plus 8 tests, accepted runtime-v2 verifier plus 15
tests, predecessor byte preservation and `git diff --check` are mandatory.
The reviewer must reproduce the process-group fault tests, record-independent
recomputation mutations, all Mach-O magic/linkage cases and CLI provenance
mutations. Review other than exact `0/0/0` rejects and preserves v2 and closes
the route without automatic correction.

## Correction-plan reviews

The first exact correction-plan subject was
`sha256:b578d1ddd607d636eee679d34337efbfd972fb745ad76e5cb7ea8dfedcc020bd`
and its plan file was
`sha256:5a53b3c768ba6454db518f1a3e25cc9aa9a7c6f2014e21945654d9ea790240a0`.
Independent review returned `1 blocker / 2 major / 1 minor`. It found bare
PID/PGID reuse plus incomplete signal/publication boundaries, a contradiction
between durable per-response metadata and claim-after-research ordering, a
mutable path in place of an exact inherited-contract binding, and conflicting
v1 hashing language. This corrected revision adds a persistent supervisor with
kernel birth identity and control nonce, a complete signal/spawn/publication
state boundary, an explicit claim-before-network partial-ledger protocol, an
exact stable inherited projection and a read-only preservation-hash exception.
No candidate, acquisition, installation or runtime action occurred.

The first corrected eight-file subject was
`sha256:3a323cd040746099d2b3fd5b938d5d59194cbd16ee35d748dad9cbbbc03fe206`
and its plan file was
`sha256:207dc3290a1c11a3fc78a2c9e6ea0e750fcde347a9da114070fdd5ebd3f40dd5`.
Its independent review also returned `1 blocker / 2 major / 1 minor`. It found
that `sigtimedwait` is unavailable in the locked host Python/libc, a same-PGID
KILL would kill the supervisor, controller shutdown left a signal gap, four
inherited overrides were missing, final verification incorrectly required
dynamic build outputs to exist in preexecution locks, and the root-status link
was invalid. This second correction uses host-supported blocking `sigwait` in
a daemon controller and process-terminal `os._exit`, separates supervisor and
target PGIDs while pinning each leader as an unreaped direct child, adds the
four missing overrides, separates static lock rules from dynamic record
evidence, and repairs the status link. No candidate, acquisition, installation
or runtime action occurred.

The second corrected eight-file subject was
`sha256:98ccf89af24e663adfe213fe2a713b97ab5a42137622961d45729737fa1da98e`
and its plan file was
`sha256:71b5f79a32025a19fd2edbba3d7f9a282e58147541d086aa0fb10b9a21e3d998`.
Its independent review returned `1 blocker / 0 major / 1 minor`. It found that
the proposed zombie identity pin did not lock `SIGCHLD=SIG_DFL` with
`SA_NOCLDWAIT` absent, one same-group phrase contradicted the split topology,
and an unresponsive supervisor could leave its separate target PGID running;
it also found the stale phrase `five-item list`. This third correction removes
the intermediate supervisor, makes each exec-wrapper/command the acquisition
parent's direct session/group-leader child, locks and verifies SIGCHLD
disposition, retains the child zombie until descendants are absent, and fixes
the list cardinality. No candidate, acquisition, installation or runtime action
occurred.

The third corrected eight-file subject was
`sha256:6823efa99e7988a3c9af19b99e90fb8fba01a8a1470c7d86810be4b2d23448c8`
and its plan file was
`sha256:d8ed382411a08fbf53650c3a0ad2e9653a19b0cd6a749a36ce8c4990e73b5308`.
Its independent review returned `1 blocker / 1 major / 0 minor`. It found the
pre-exec gate did not stop an active command after acquisition-parent death and
that spawning `/bin/ps` through the rule it observes creates recursive
self-supervision. This fourth correction uses a direct-child watchdog as the
session/PGID anchor: parent EOF makes it close its own group, while a watchdog
crash leaves its zombie pin for parent cleanup. It replaces `/bin/ps` with
bounded in-process `libproc` enumeration and adds both fault tests. No
candidate, acquisition, installation or runtime action occurred.

The fourth corrected plan file was
`sha256:58ba6a66b41e47305defd9362a5cfa0bfc0ca80038d4dfc121ee676cb191155d`
and its eight-file canonical subject was
`sha256:fdc4693e86b7bca262458b5fbbd24a50dd8a2f0903c6e1d1696b8cdaa876f2f5`.
Independent exact review returned `0 blocker / 0 major / 0 minor`. It confirmed
the watchdog/parent failure model, zombie identity pin, signal and publication
boundaries, in-process `libproc` absence proof, fault tests, metadata ledger,
independent final verification, Homebrew/Mach-O coverage and CLI provenance.
It also reproduced the frozen inherited projection, predecessor preservation,
namespace/root/record absence, reader synchronization and text/Git checks. No
candidate, acquisition, installation, network or runtime action occurred.

## Candidate validation

The owner-authorized v2 namespace now contains exactly three regular files:

- `LOCKS.json`: `23270` bytes,
  `sha256:c6b553b629c94616bb88d90c3cf547af1ca0a5079c53d03b073748d0f5d8ba51`;
- `acquire_toolchain.py`: `100660` bytes,
  `sha256:19b4655869678c2fd1005917f98b283ffa36e005947c4d1882066bf107cdcd11`;
- `verify_acquisition.py`: `70005` bytes,
  `sha256:fee7279ed377b9b2dea973fc1d804b564a742e96a7a7d735b3b33c65e101b879`.

Their canonical candidate subject is
`sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a`.
Compilation and the candidate verifier passed with 20 static checks, 17 real
process/fault cases and 19 negative mutations. The accepted static verifier
plus 19 tests, rejected runtime-v1 verifier plus 8 regression tests, and
accepted runtime-v2 verifier plus 15 tests also passed. Direct acquisition and
direct test-target entry both failed closed; the inherited projection and all
three rejected-v1 files remained exact. The v2 acquisition root and result
record remain absent. No network, download, install or runtime action occurred.

## Candidate review and closeout

Independent exact review of the frozen candidate subject
`sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a`
returned `1 blocker / 3 major / 0 minor`:

- Blocker: the public internal watchdog/exec-wrapper modes do not authenticate
  an unforgeable parent capability. Once a future execution gate opened, a
  direct invocation could execute allowed install commands outside the sole
  root-claim, watchdog-registry and cleanup path.
- Major: raw and installed dependency metadata is not compared with the exact
  locked `Requires-Dist` and `Requires-Python` closure, and the final import
  observation does not close its exact `sys.path` boundary.
- Major: FAT/FAT64 detection is present, but `otool` is not invoked with
  `-arch all` or an equivalent per-slice enumeration, so non-current
  architecture loader and rpath data is not verified.
- Major: the locked total, verification and cleanup deadlines are not enforced;
  RSS probe failure returns zero, the HTTP no-progress branch cannot fire, and
  the final verifier does not recompute all locked byte/log/metadata caps.

The reviewer observed one initial nonzero `descendant` fault case that did not
repeat across four complete verifier runs and twenty focused reruns. It is
recorded as a validation stability observation rather than a fifth finding.
The exact three files are now immutable `rejected-preserved`; their route is
closed without automatic or in-place correction. Artifact acquisition,
installation and result publication remain ungranted and unconsumed. The v2
root and record remain absent, and no network or runtime action occurred.
Independent read-only closeout review of the unchanged candidate and all
eight synchronized readers returned `0 blocker / 0 major / 0 minor`.

## Stop conditions

Stop on any accepted input or predecessor-byte drift, scope expansion, v2 path
collision, unclosed signal path, process group or listener ambiguity, inability
to recompute final state independently, Homebrew link retargeting, incomplete
Mach-O coverage, unavailable or inconsistent CLI verification/license
provenance, unexpected network/install/runtime activity, unowned path mutation,
or review other than `0/0/0`.

## Rollback

Before candidate authorization, rollback is limited to this plan and its seven
ProjectControl reader additions. The rejected v1 candidate remains immutable.
If a later v2 candidate is rejected, preserve it exactly and require another
explicit successor rather than editing it in place. Never remove an ambiguous
external root or rewrite Git history. No Commit is authorized.

## Deviation

This correction uses a new namespace and root rather than repairing the
reviewed v1 bytes. It adds raw metadata snapshots and a durable partial
provenance ledger so the later offline verifier can recompute claims that v1
trusted from its record. To make that ledger durable per response, it
deliberately supersedes the inherited claim-after-all-research order: the v2
root is claimed after local preflight but before the first network request, and
a metadata failure preserves that owned partial ledger with no retry. It also
accepts the two exact Homebrew `opt` loader
names only when each resolves to the already locked keg; this records observed
macOS loader identity without broadening the allowed dependency set. The CLI
license is a bounded metadata response, so the install artifact count remains
eight.

Candidate implementation testing exposed one macOS observation refinement.
For an exited unreaped direct child, `proc_listallpids` retains the PID and
`kill(pid, 0)` succeeds, but this host's
`proc_pidinfo(PROC_PIDTBSDINFO)` no longer returns the BSD identity record.
The v2 candidate therefore authenticates and stores the complete libproc birth
identity before release, uses kqueue `NOTE_EXIT`, then proves the same PID is
this parent's exited unreaped direct child with libc
`waitid(P_PID, WEXITED|WNOHANG|WNOWAIT)` without reaping it; it additionally
requires `proc_listallpids` presence and `kill(pid, 0)` before group cleanup and
the sole `waitpid`. Live-process identity and all group enumeration remain
libproc based. The candidate lock and verifier expose this exact fallback for
independent review; it does not expand the fault model or authorize execution.

During corrected-plan self-check, the primary writer mistakenly invoked the
rejected v1 `verify_acquisition.py` once. It exited with code `1` at
`validate_authority_inputs` because the predecessor route token is closed,
before reaching `no_side_effect_probe` or invoking `acquire_toolchain.py`.
Post-checks confirmed both acquisition roots and records absent and all three
v1 bytes unchanged. This was a process deviation from the no-execution
boundary; it grants no authority and no further v1 program invocation is
allowed. Subsequent preservation checks are read-only filesystem hashing only.

## Remaining risk

This plan passed independent review, but its v2 candidate failed exact review
and is immutable `rejected-preserved`. Its offline checks cannot prove that the locked external sources remain
available, that CPython builds on the host, that GitHub returns usable signing
evidence, or that later cleanup succeeds. Process-group absence on macOS is an
observation at the bounded closeout point, not a general proof that unrelated
host processes are absent. The watchdog closes either a parent failure or a
watchdog failure while the other process is alive; simultaneous uncatchable
termination, kernel failure and power loss remain outside the software fault
model and require inspection before any successor. Acquisition, installation, runtime behavior and
T2/T3 dispositions remain unproved; T2 and T3 remain `unknown`.

## Next action

Owner authorization is required before indexing a distinct acquisition
candidate correction successor plan. The rejected v2 files cannot be edited
or retried, and no acquisition or installation authorization is active.

## Current correction successor R2

The owner authorized the distinct [T2/T3 acquisition candidate correction
successor R2](TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION_R2.md).
It is limited to a plan and independent plan review; v3 creation, acquisition,
installation and runtime remain unauthorized.

`CurrentTF00T2T3ToolchainArtifactAcquisitionCorrectionR2={tf00-t2-t3-toolchain-artifact-acquisition-correction-r2, blocked, eighth-corrected-plan-review-failed-route-closed, this-plan-plus-eight-readers}; token=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-candidate-review-failed-route-closed-v1; OwnerAuthorization=consumed; PredecessorCandidate=tf00-t2-t3-toolchain-acquisition-v2; PredecessorCandidateState=rejected-preserved; PredecessorCandidateSubjectSHA256=sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a; PredecessorReviewCounts=1/3/0; InitialPlanReviewState=failed; InitialPlanReviewCounts=2/4/0; InitialPlanReviewSubjectSHA256=sha256:af495c2be6ee886431b456ecbe822624100ed7121737763e1e81d750455fa2b0; InitialPlanReviewFindings=supervisor-preidentity-death-plus-total-cleanup-deadline-plus-target-signal-mask-plus-metadata-transfer-order-plus-record-verifier-order-plus-unlocked-lipo-architecture-set; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/2/1; CorrectedPlanReviewSubjectSHA256=sha256:6b77242206433d35edd30358cb2e3ce7f2617d897aaa8a36e53d9f2e38ea8f67; CorrectedPlanReviewFindings=continuous-rss-and-root-cap-monitoring-plus-durable-postclaim-closeout-plus-scm-rights-fd-closure; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=failed; SecondCorrectedPlanReviewCounts=2/1/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:e23aea547f505e5f27bd82da5a1dfe8fbba077b40a0b549829356876304e3e7c; SecondCorrectedPlanReviewFindings=postclaim-verifier-child-allowlist-plus-direct-parent-wait-closeout-plus-retained-raw-sample-stream; ThirdPlanCorrectionState=completed; ThirdCorrectedPlanReviewState=failed; ThirdCorrectedPlanReviewCounts=2/2/0; ThirdCorrectedPlanReviewSubjectSHA256=sha256:d95d71e88c904cb6d428113151b125b2a296f8f060fc4ce31541ded00233ae37; ThirdCorrectedPlanReviewFindings=launcher-lifetime-signal-boundary-plus-closeout-writer-terminal-evidence-plus-monitor-coverage-through-closeout-plus-raw-closeout-cap-separation; FourthPlanCorrectionState=completed; FourthCorrectedPlanReviewState=failed; FourthCorrectedPlanReviewCounts=2/1/0; FourthCorrectedPlanReviewSubjectSHA256=sha256:5225589e6973bac1bcaf57ed649c0f6da09225e600626eb4124d0f9700d03230; FourthCorrectedPlanReviewFindings=worker-supervisor-hard-stop-order-plus-postworker-launcher-death-orphans-plus-undefined-direct-caller-receipt-evidence; FifthPlanCorrectionState=completed; FifthCorrectedPlanReviewState=failed; FifthCorrectedPlanReviewCounts=2/1/0; FifthCorrectedPlanReviewSubjectSHA256=sha256:a66ca7b16b5bb67f90eed4898122004366dffea6de3cb47f47c5f4374a6fca4f; FifthCorrectedPlanReviewFindings=nonparent-reap-and-worker-kill-plus-controller-deadline-enforcer-plus-receipt-terminal-self-reference; SixthPlanCorrectionState=completed; SixthCorrectedPlanReviewState=failed; SixthCorrectedPlanReviewCounts=2/1/0; SixthCorrectedPlanReviewSubjectSHA256=sha256:456221564a3d6052fa3a8654b2b46bddcdf3c13ec07f2b50a63fc6933d45227c; SixthCorrectedPlanReviewFindings=pre-supervisor-controller-deadline-gap-plus-unowned-controller-pgid-plus-early-worker-kill-order; SeventhPlanCorrectionState=completed; SeventhCorrectedPlanReviewState=failed; SeventhCorrectedPlanReviewCounts=2/1/0; SeventhCorrectedPlanReviewSubjectSHA256=sha256:9d5ce1a7edecb4b78fbe82d05a74afeb5ca87d6662de7f0915a1fcf3b4e2b2c8; SeventhCorrectedPlanReviewFindings=stuck-controller-launcher-zombie-schedule-plus-early-terminal-supervisor-nine-descendant-peak-plus-terminal-supervisor-unowned-gate-fd; EighthPlanCorrectionState=completed; EighthCorrectedPlanReviewState=failed; EighthCorrectedPlanReviewCounts=0/1/0; EighthCorrectedPlanReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; EighthCorrectedPlanReviewFindings=make-j2-unbounded-transitive-descendant-fanout; CorrectionCandidateWriteAuthorization=not-granted; CorrectionCandidateState=not-created; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ExecutionOutputState=record-closeout-receipt-not-created; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-authorization-required-for-distinct-process-budget-build-topology-authority-correction-plan; NoInPlaceCorrection=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticCorrection=true; NoAutomaticStepExpansion=true`

## Current T2/T3 process-budget and build-topology authority correction

The owner authorized the distinct [T2/T3 process-budget and build-topology authority correction](TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md) as plan-only work after the R2 review returned `0/1/0`, then delegated the reviewed accept/reject decision. Plan reviews returned `1/1/0`, `0/1/0`, then `0/0/0`; closeout review returned `0/0/0`. The authority correction is accepted. The owner separately authorized v3 candidate writing; that authorization is consumed. The exact three-file candidate was independently reviewed at `5 blocker / 3 major / 0 minor` and is `rejected-preserved`; the route is closed with no automatic correction. Acquisition, installation and runtime remain unauthorized.

`CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection={tf00-t2-t3-process-budget-build-topology-authority-correction, accepted, v3-candidate-review-failed-route-closed, this-plan-plus-nine-readers}; token=tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1; OwnerAuthorization=consumed-for-plan-only; AuthorityDecisionAuthorization=consumed-by-owner-delegation; R2State=blocked-preserved; R2ReviewCounts=0/1/0; R2ReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; R2Finding=make-j2-unbounded-transitive-descendant-fanout; AuthorityDecisionCandidate=replace-unenforceable-transitive-count-and-hard-aggregate-rss-claims-with-structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/1/0; InitialPlanReviewSubjectSHA256=sha256:3c68b9b2fa4ce3d55cd271f1b20c1d45f9949f35bfa4ba8441ac59758eb5b46d; InitialPlanReviewFindings=macos-rlimit-as-advisory-alias-plus-incomplete-phase-role-limit-mapping; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/1/0; CorrectedPlanReviewSubjectSHA256=sha256:f1cb4ba8ed17e89e1719b05523fde8a5a65611d3566f46e8eb15650274a863a7; CorrectedPlanReviewFindings=receipt-cleanup-two-registered-group-state; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=passed; SecondCorrectedPlanReviewCounts=0/0/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CloseoutReviewSubjectSHA256=sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6; AuthorityAcceptanceReviewState=passed; AuthorityAcceptanceReviewCounts=0/0/0; AuthorityAcceptanceReviewSubjectSHA256=sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9; AuthorityDecisionState=accepted; AcceptedAuthority=structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-limited-offline-checks; CandidateReviewState=failed; CandidateValidationSummary=v3-offline-verifier-20-static-12-cli-gate-19-mutation-plus-compile-plus-static-19-plus-runtime-v1-8-plus-runtime-v2-15-plus-v2-preservation-plus-git-diff-check; CorrectionCandidateLocksSHA256=sha256:0e64dcd9dc828abb83cdf3dc787b125d6d969f4ddcf23937cf1be2c1c8e13397; CorrectionCandidateSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewCounts=5/3/0; CandidateReviewSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewFindings=python-probe-allowlist-plus-macho-magic-plus-supervision-cleanup-state-machine-plus-publication-linearization-plus-launcher-raw-wait-plus-observation-gap-plus-active-dependency-closure-plus-missing-fault-harness; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-decision-required-to-retire-route-or-authorize-distinct-successor; NoCandidateWrite=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`
