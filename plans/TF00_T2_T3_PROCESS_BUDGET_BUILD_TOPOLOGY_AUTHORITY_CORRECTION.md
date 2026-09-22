# TF00 T2/T3 process-budget and build-topology authority correction

## Status

`accepted`

`CurrentTF00T2T3ProcessBudgetBuildTopologyAuthorityCorrection={tf00-t2-t3-process-budget-build-topology-authority-correction, accepted, v3-candidate-review-failed-route-closed, this-plan-plus-nine-readers}; token=tf00-t2-t3-process-budget-build-topology-v3-candidate-review-failed-route-closed-v1`

`Input=tf00-t2-t3-toolchain-artifact-acquisition-correction-r2-eighth-corrected-plan-review-failed-route-closed-v1; OwnerAuthorization=consumed-for-plan-only; AuthorityDecisionAuthorization=consumed-by-owner-delegation; R2State=blocked-preserved; R2ReviewCounts=0/1/0; R2ReviewSubjectSHA256=sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69; R2Finding=make-j2-unbounded-transitive-descendant-fanout; AuthorityDecisionCandidate=replace-unenforceable-transitive-count-and-hard-aggregate-rss-claims-with-structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; InitialPlanReviewState=failed; InitialPlanReviewCounts=1/1/0; InitialPlanReviewSubjectSHA256=sha256:3c68b9b2fa4ce3d55cd271f1b20c1d45f9949f35bfa4ba8441ac59758eb5b46d; InitialPlanReviewFindings=macos-rlimit-as-advisory-alias-plus-incomplete-phase-role-limit-mapping; PlanCorrectionState=completed; CorrectedPlanReviewState=failed; CorrectedPlanReviewCounts=0/1/0; CorrectedPlanReviewSubjectSHA256=sha256:f1cb4ba8ed17e89e1719b05523fde8a5a65611d3566f46e8eb15650274a863a7; CorrectedPlanReviewFindings=receipt-cleanup-two-registered-group-state; SecondPlanCorrectionState=completed; SecondCorrectedPlanReviewState=passed; SecondCorrectedPlanReviewCounts=0/0/0; SecondCorrectedPlanReviewSubjectSHA256=sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e; CloseoutReviewState=passed; CloseoutReviewCounts=0/0/0; CloseoutReviewSubjectSHA256=sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6; AuthorityAcceptanceReviewState=passed; AuthorityAcceptanceReviewCounts=0/0/0; AuthorityAcceptanceReviewSubjectSHA256=sha256:ea16e981a614250444429e9cdfb33f596908d1461e69042fce25941215576aa9; AuthorityDecisionState=accepted; AcceptedAuthority=structural-process-envelope-plus-hard-core-and-descriptor-limits-plus-observational-memory; CorrectionCandidateWriteAuthorization=consumed; CorrectionCandidateState=rejected-preserved; CandidateValidationState=passed-limited-offline-checks; CandidateReviewState=failed; CandidateValidationSummary=v3-offline-verifier-20-static-12-cli-gate-19-mutation-plus-compile-plus-static-19-plus-runtime-v1-8-plus-runtime-v2-15-plus-v2-preservation-plus-git-diff-check; CorrectionCandidateLocksSHA256=sha256:0e64dcd9dc828abb83cdf3dc787b125d6d969f4ddcf23937cf1be2c1c8e13397; CorrectionCandidateSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewCounts=5/3/0; CandidateReviewSubjectSHA256=sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24; CandidateReviewFindings=python-probe-allowlist-plus-macho-magic-plus-supervision-cleanup-state-machine-plus-publication-linearization-plus-launcher-raw-wait-plus-observation-gap-plus-active-dependency-closure-plus-missing-fault-harness; ReviewableDiffState=preserved; CorrectionCandidateImmutable=true; NoInPlaceCorrection=true; NoAutomaticCorrection=true; CorrectionCandidateNamespace=feasibility/tf00/t2_t3_toolchain_acquisition_v3; ArtifactAcquisitionAuthorization=not-granted; InstallAuthorization=not-granted; AcquisitionExecutionState=not-started; FixtureExecutionAuthorization=not-granted; RuntimeAuthorization=not-granted; RuntimeNetworkAuthorization=not-granted; CredentialAuthorization=not-granted; ResultPublicationAuthorization=not-granted; BP05Authorization=not-granted; CommitAuthorization=not-granted; T2Disposition=unknown; T3Disposition=unknown; RouteDisposition=closed-no-automatic-correction; NextAction=owner-decision-required-to-retire-route-or-authorize-distinct-successor; NoCandidateWrite=true; NoAcquisition=true; NoInstall=true; NoRuntime=true; NoAutomaticStepExpansion=true`

The owner authorized plan-only work after the preserved R2 plan's eighth exact
review returned `0 blocker / 1 major / 0 minor`, then delegated the reviewed
accept/reject decision. The authority correction is accepted. This plan does
not authorize a candidate, network access, download, installation, runtime,
result publication or Commit. It changes one Repository execution budget; it
does not change Blueprint, Contract, T2/T3 semantics, artifact identity,
dependency selection or platform maturity.

Plan: [T2/T3 process-budget and build-topology authority correction](TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md).

## Problem statement

The accepted acquisition plan combined exact `/usr/bin/make -j2` with an
eight-process hard cap over every owned concurrent descendant. R2's reliable
controller, cleanup and monitoring topology consumed the eight enumerated slots
before accounting for recipe-internal shell, compiler, linker or helper forks.
Those forks are controlled by the exact CPython source, GNU Make and Apple
toolchain rather than by the candidate's start gates. A `250 ms` libproc sample
can observe and abort a sustained excess, but it cannot prove that a
short-lived ninth process never existed.

This is an invalid acceptance claim, not evidence that the locked source or
toolchain is unsafe. Raising the number alone would preserve the same proof
gap. macOS `RLIMIT_NPROC` is per real user ID rather than per action, and this
route has no authority to create or switch to a dedicated user. Apple Container
or a Linux cgroup would change the target environment and cannot validate a
Darwin-arm64 task-local CPython build. A privileged tracing or Endpoint
Security service is outside the locked host inputs and authorization boundary.

## Scope

This plan may:

1. supersede only the acquisition plan's hard numeric claims
   `owned concurrent descendants <= 8` and `aggregate owned-process RSS <= 4
   GiB` for the future T2/T3 acquisition action;
2. replace them with the exact structural process envelope, enforceable
   descriptor/core limits and observational memory boundary below;
3. retain `4 GiB` as an observed aggregate-RSS abort threshold and evidence
   field, explicitly not as a kernel-enforced maximum;
4. preserve `/usr/bin/make -j2`, every artifact/version/digest, the selected
   source build, root/log/metadata/transfer caps and all R2 authority,
   provenance, deadline, publication and cleanup corrections unrelated to the
   rejected numeric process proof;
5. define the exact lock and negative-test changes required of a later distinct
   v3 three-file candidate;
6. update only this plan and the nine ProjectControl readers listed below.

## Non-goals

- Do not create or modify
  `feasibility/tf00/t2_t3_toolchain_acquisition_v3/`.
- Do not modify or execute the rejected v1/v2 candidates.
- Do not download, install, build, start Temporal, run fixtures or publish any
  acquisition result.
- Do not change `make -j2`, CPython `3.14.7`, Temporal CLI `1.9.1`, embedded
  Server `1.32.0`, `temporalio==1.33.0`, the exact artifact set, URLs, hashes,
  licenses or task-local root.
- Do not introduce a privileged helper, new user, VM, container, cgroup,
  Endpoint Security client, DTrace requirement or new host package.
- Do not claim a hard aggregate process-count or aggregate-RSS maximum that the
  selected macOS boundary cannot enforce.
- Do not grant candidate writing, acquisition, installation, runtime, result
  publication, BP05 or Commit authority.

## Applicable authority inputs

- Root `AGENTS.md`, especially self-contained current state, explicit plan
  indexing, authority order, external dependency and review rules.
- Accepted static candidate manifest:
  `sha256:cea45a71e3ed83cd4638d25dd772831f729eb53d5c85aeefe481d1b521587586`.
- Accepted runtime-v2 locks:
  `sha256:dbc54ed785fe44b94fadfa4741e4c885036d9e32cda24b16bf6fe611a32765dd`.
- Original acquisition plan's frozen Scope projection, 22992 bytes,
  `sha256:8fafec20e409d73c172a7b2014b14a6b006d44ccc3f9de75dd3a6dda459b2d4e`.
- First correction plan's frozen Scope projection, 20756 bytes,
  `sha256:f21d8cf76619853c4b6e8e455fcde4a0ef0eb03e7cc76a591646ba87d3d25410`.
- Preserved v2 candidate subject:
  `sha256:8a7fdf35ce7fac1e301c65506b271046370c0ccc2c8c500c81e6dcc78380f83a`.
- Closed R2 review subject:
  `sha256:fa3226bdf5e05364e69b04939bf39b6cbe6bb302476de2a4d44a15359c329f69`
  and its sole Major `make-j2-unbounded-transitive-descendant-fanout`.

The process and RSS numbers being corrected are Repository execution controls,
not Blueprint or Contract facts. This plan cannot use that classification to
weaken any domain semantic, evidence identity or maturity requirement.

## Options considered

### Keep eight and sample faster — rejected

Any finite polling interval can miss a process created and reaped between
samples. Kqueue `NOTE_FORK` on macOS reports that a watched process forked but
does not provide a complete recursively tracked child identity stream, and
`NOTE_TRACK`/`NOTE_CHILD` are unsupported. Faster polling therefore improves
detection but does not prove the hard cap.

### Raise the hard descendant number — rejected

Changing eight to sixteen, thirty-two or another number does not create a
kernel-scoped admission boundary. It would move the threshold while preserving
the same unproved statement.

### Dedicated user plus `RLIMIT_NPROC` — rejected

`RLIMIT_NPROC` applies to the real user ID. The action cannot safely lower a
shared user's process allowance and has no authorization or credential to
create or switch to an isolated user. This also introduces host mutation beyond
the task-local root.

### Container, VM or privileged trace — rejected

A Linux process namespace/cgroup does not build or validate the locked native
Darwin-arm64 artifacts. A macOS VM, privileged tracer or Endpoint Security
client would add unreviewed software, entitlement and lifecycle inputs well
beyond this acquisition route.

### Structural envelope with explicit observational memory — selected candidate

The selected candidate removes the two unenforceable aggregate-hard-limit
claims. It retains the existing exact source and build job boundary, admits
only reviewed top-level groups, applies enforceable non-memory limits before
external work, continuously records the complete observable tree, and fails
closed on every observed threshold, identity or escape violation. It does not
use macOS `RLIMIT_AS`/`RLIMIT_RSS` as a hard memory boundary: the locked SDK
defines those names as one advisory RSS resource, not a rejected-allocation or
kill ceiling. The unobservable short-lived process/RSS gap is recorded as a
residual risk rather than represented as proof.

## Proposed authority correction

The future v3 lock must replace the old process-budget fields with this exact
semantic model:

- `process_budget.model=structural-envelope-v1`;
- `process_budget.transitive_descendant_hard_cap=null`;
- `process_budget.transitive_descendant_hard_cap_reason=not-enforceable-per-action-on-locked-macos-host`;
- `process_budget.build_jobs=2`;
- `process_budget.registered_external_groups_max=2`;
- `process_budget.released_external_groups_max=1`;
- `process_budget.root_controller_identities=1`;
- `process_budget.registered_control_role_kinds=terminal-receipt-supervisor,inner-launcher,acquisition-worker,worker-supervisor,dual-resource-monitor,verification-monitor`;
- `process_budget.registered_control_concurrent_max=5`;
- `process_budget.unregistered_owned_group_allowed=false`;
- `process_budget.rlimit_nproc_used=false`;
- `memory_budget.rlimit_as_semantics=advisory-rss-alias-not-hard-cap`;
- `memory_budget.rlimit_as_used_for_acceptance=false`;
- `memory_budget.aggregate_rss_observation_threshold_bytes=4294967296`;
- `memory_budget.aggregate_rss_is_hard_cap=false`;
- `memory_budget.sample_period_milliseconds=250`;
- `memory_budget.missing_sample_action=abort`;
- `memory_budget.receipt_postpublication_tail=operational-observation-not-acceptance-evidence`;
- `resource_limits.rlimit_core_hard=0`;
- `resource_limits.rlimit_nofile_hard=256`.

`null` is an explicit absence of an enforceable per-action transitive count,
not infinity and not unknown-as-pass. The candidate and every reader must reject
the legacy names `owned_descendants=8`, `aggregate_rss_hard_cap=true` or any
statement that polling proves a negative between samples.

The root controller is the one public `--execute-once` process and is not one of
the registered descendant control identities. The six listed role kinds are
the complete set of control roles across the action, but no more than five are
concurrent. Threads do not consume identity slots. Two receipt target groups
may be pre-created and registered behind separate closed gates, but at most one
external group is released at any time. No verification, closeout or receipt
group may overlap the acquisition/build group.

### Phase role, group, gate and limit mapping

| Phase | Root controller | Concurrent registered controls | Registered external groups | Released external groups | Gate/limit application |
| --- | --- | --- | --- | --- | --- |
| authorization/bootstrap | one, ungated entry process | terminal/receipt supervisor | none | none | root applies/readbacks `RLIMIT_CORE=0` and hard `RLIMIT_NOFILE=256` before authorization success; supervisor does the same before its ready acknowledgement |
| acquisition through producer claim | same root | terminal supervisor, launcher, worker, worker supervisor, dual monitor = five | one phase target group | exactly one | every control applies/readbacks limits before its start-gate release; target leader applies/readbacks before `execve`; descendants inherit |
| launcher verification | same root | terminal supervisor, launcher, verification monitor = three | verifier group; its individually registered children remain in that group | exactly one group | verifier and each gated child confirm inherited limits before work |
| closeout publication/readback | same root | terminal supervisor, launcher, verification monitor = three | closeout-writer group | exactly one | writer confirms limits before gate release; verification group is absent first |
| receipt preparation | same root | terminal/receipt supervisor = one | receipt-writer and receipt-readback groups may both be registered and gated | zero until payload freeze, then one at a time | each target confirms limits before its own release; writer is absent before readback release |
| terminal cleanup | same root until exact-PID termination | terminal/receipt supervisor until `4500s` | zero to two registered receipt groups: at most one released/active plus at most one unreleased/gated | zero or one | no new group; close or terminate every unreleased gated group before cleaning the active group; existing hard limits remain inherited |

The launcher, worker, supervisor and monitors are never external groups. A
verifier child is a registered member of the verifier's one group, not another
group. Make recipe, compiler, linker and helper descendants are members of the
one build group and do not create another owned SID/PGID. Any role or group not
present in this table is forbidden.

On every abnormal receipt transition, the terminal supervisor first requests
each responsive gate owner to close its unreleased gate. If an owner cannot
acknowledge, the supervisor TERM/KILLs that exact authenticated unreleased
group without releasing it and proves the identity/group absent. Only after
every unreleased group is absent may it TERM/KILL the one released active group
and prove that group absent. Thus cleanup may begin with two registered groups,
but never with two released groups, and finishes with zero. The same rule
applies when both receipt groups remain gated: both are closed or killed and
proved absent without release.

`RLIMIT_CORE=0` and hard `RLIMIT_NOFILE=256` are the only universal rlimits in
this correction. A process that cannot apply and read them back at the table's
specified boundary exits or remains unreleased. The future v3 must explicitly
delete R2's `RLIMIT_AS=512 MiB`, `RLIMIT_AS=1 GiB` and derived `2048 MiB`
mechanical aggregate assertions. It may record `RLIMIT_AS`/`RLIMIT_RSS` for
diagnostics only and may not use them in an acceptance decision.

The external work group remains one authenticated session/PGID. A child that
changes SID or PGID, escapes the task-local root/write allowlist, opens a
listener, accesses network outside the already authorized transfer phase, or
survives group cleanup is a failure. Exact source digest, clean environment,
closed argv, `/usr/bin/make -j2`, network-off build/install phases, task-local
writes, absolute deadlines and no-replace outputs remain unchanged.

The dual monitor retains complete libproc sampling every `250 ms`, forced
samples around every controller-owned transition and root scans every `1 s`.
It records observed current count, observed high-water count, aggregate RSS,
per-process RSS, identity and group membership. Observed aggregate RSS above 4
GiB, any missing sample or any unknown/escaped identity aborts immediately.
The record and later reviewer must label the result
`observed-threshold-conformant`, never `hard-process-cap-proved` or
`hard-aggregate-rss-cap-proved`.

Before the launcher stops the verification monitor, controller, launcher,
verification monitor and terminal supervisor take one matching synchronous
handoff sample. The terminal supervisor then samples the controller, itself and
receipt targets through its `4500s` exit cutoff, so R2's receipt-tail
sampling-stop and derived `2048 MiB` statements are superseded. Frames through
receipt payload freeze are included in the receipt. Later frames can only
trigger abort/cleanup and are operational diagnostics: they are not acceptance
evidence and cannot be used to claim that no between-sample peak occurred. The
postpublication tail creates no new heavy work, network, build, archive, import
or root access; its remaining risk is accepted only by a later owner decision.

## Candidate and execution boundary

The plan review made the authority correction eligible for a separate owner
decision, and the delegated decision accepted it. Acceptance does not itself
authorize v3. A later explicit candidate-write authorization may create exactly:

- `feasibility/tf00/t2_t3_toolchain_acquisition_v3/LOCKS.json`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v3/acquire_toolchain.py`;
- `feasibility/tf00/t2_t3_toolchain_acquisition_v3/verify_acquisition.py`.

That candidate must preserve every unrelated R2 correction and add exact
offline tests for null hard-cap semantics, forbidden legacy claims, zero to two
registered external groups, `released_external_groups <= 1`, exactly one
released group only during an active external-work interval, the abnormal
receipt state with one active writer plus one gated readback group and its
unreleased-first cleanup, the six-role/five-concurrent
control matrix, `RLIMIT_CORE`/`RLIMIT_NOFILE` inheritance/readback, explicit
`RLIMIT_AS` non-authority, receipt-tail sampling handoff, observed-threshold abort, missed-sample abort,
SID/PGID/root/network escape, cleanup, record wording and reviewer wording.
Synthetic short-lived ninth-process tests must prove that a missed process may
not be converted into a hard-cap pass; the only permitted successful statement
is the exact observed-threshold claim.

Acquisition and installation remain a later separate authorization after the
candidate passes independent exact review=`0/0/0`. Runtime, fixture execution,
credentials, result publication and BP05 remain outside this plan.

## Ownership and authorization

This acceptance record modifies only this plan plus these nine ProjectControl
readers (ten paths total):

- `plans/TF00_T2_T3_PROCESS_BUDGET_BUILD_TOPOLOGY_AUTHORITY_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION_R2.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_ACQUISITION.md`;
- `plans/TF00_T2_T3_RUNTIME_CANDIDATE_CORRECTION.md`;
- `plans/TF00_T2_T3_TOOLCHAIN_ARTIFACT_FIXTURE_BOUNDED_RUNTIME_SUCCESSOR.md`;
- `plans/TF00_T2_T3_COMBINED_DURABLE_RUNTIME_ROUTE.md`;
- `plans/README.md`;
- `plans/TF00_BOUNDED_TECHNOLOGY_FEASIBILITY.md`;
- `STATUS.md`.

The v3 namespace, task-local root and all execution outputs must remain absent.
No prior acquisition or install grant is inherited. No Commit is authorized.

## Validation and review

Plan validation requires:

- current HEAD and dirty-tree inventory in task context;
- both frozen projection lengths/digests and all accepted static/runtime locks
  reproduced;
- v2 exact three-file lengths/digests and subject unchanged;
- v3, task-local root, record, closeout and receipt absent;
- one exact tuple/detail and direct plan link in all ten paths;
- no legacy hard-cap claim presented as current authority;
- exact option comparison, selected semantics, candidate boundary, stop
  conditions, Rollback, Deviation and Remaining risk;
- UTF-8, LF, final LF, no trailing whitespace, exact paths and
  `git diff --check`;
- independent exact plan review=`0 blocker / 0 major / 0 minor` by a reviewer
  who did not write or correct this plan.

Review other than `0/0/0` rejects this authority decision candidate and keeps
R2 closed. A passing review does not consume owner acceptance or candidate
write authorization.

## Plan review and correction

The initial ten-path canonical subject was
`sha256:3c68b9b2fa4ce3d55cd271f1b20c1d45f9949f35bfa4ba8441ac59758eb5b46d`.
Independent exact review returned `1 blocker / 1 major / 0 minor`. It agreed
that the locked macOS host provides no unprivileged per-action transitive
process-count or aggregate-RSS hard boundary, then found that macOS
`RLIMIT_AS` is the advisory `RLIMIT_RSS` alias rather than a hard virtual-memory
ceiling and that the proposed five-control-identity model omitted phase-specific
controller, verifier, monitor and writer classification.

This first correction removes every hard-memory and derived receipt-tail claim,
keeps only enforceable hard core/descriptor limits, makes aggregate memory
explicitly observational, continues terminal-supervisor sampling through the
receipt tail, and adds the exact phase-by-phase root/control/external-group,
gate and limit matrix. No candidate, network, acquisition, installation or
runtime action occurred.

The first-corrected ten-path canonical subject was
`sha256:f1cb4ba8ed17e89e1719b05523fde8a5a65611d3566f46e8eb15650274a863a7`.
Independent first-corrected exact review returned
`0 blocker / 1 major / 0 minor`. It confirmed closure of the `RLIMIT_AS` and
phase-role findings, then found that the terminal-cleanup row omitted the
simultaneous registered state of one released receipt writer and one unreleased
gated readback group.

This second correction permits zero to two registered receipt groups while
retaining a hard maximum of one released group. It requires owner-close or
exact-group termination and absence for every unreleased group before cleanup
of the one active group, and adds the corresponding exact negative tests. No
candidate, network, acquisition, installation or runtime action occurred.

The second-corrected ten-path canonical subject was
`sha256:6b72da02cef2ff4d1329adb8942c7764aa5d4f3d4ced7b24f203274d9382475e`.
Independent second-corrected exact review returned
`0 blocker / 0 major / 0 minor`. The authority decision candidate is review
complete and ready for a separate owner decision; the review grants no v3,
candidate-write, acquisition, installation, runtime or Commit authority.

## Authority decision

The owner delegated the reviewed accept/reject decision after receiving the
remaining-risk statement. The decision is to accept the structural process
envelope, hard core/descriptor limits and explicitly observational process/RSS
evidence. The prior hard transitive-count and aggregate-RSS claims are
superseded because the locked macOS boundary cannot enforce them per action.

The ready-state closeout subject was
`sha256:cbdcddfcd71a9ba87d12a2cae32fac85a829600cad975a640b6c244f74d708e6`.
Its independent closeout consistency review returned
`0 blocker / 0 major / 0 minor`. This decision consumes only authority
acceptance. It does not grant v3 candidate writing, acquisition, installation,
runtime, result publication, BP05 or Commit authority.

## v3 candidate review and route closeout

The separately authorized three-file v3 candidate is preserved at
`feasibility/tf00/t2_t3_toolchain_acquisition_v3/`. Its exact review subject is
`sha256:ec69ac085c73f28ccffd0b11a1a048e16ca343aedb8f3f65a4e5fc61ca762d24`;
`LOCKS.json` is
`sha256:0e64dcd9dc828abb83cdf3dc787b125d6d969f4ddcf23937cf1be2c1c8e13397`.
The offline verifier reported `20` static checks, `12` CLI/gate checks and `19`
mutation checks. Static-candidate `19`, runtime-v1 `8` and runtime-v2 `15`
regression tests passed, v2 remained byte-exact, and `git diff --check` passed.
These limited checks did not establish the R2 fault model.

Independent exact review returned `5 blocker / 3 major / 0 minor`:

- the normal producer Python probe differs from its exact command allowlist;
- the producer encodes little-endian 64-bit Mach-O magic as five bytes;
- the bootstrap, parent-death, zombie and ordered-cleanup state machines do not
  implement R2's single-fault and fixed-deadline guarantees;
- signal arrival can cross the producer publication linearization boundary;
- a nonzero launcher raw wait can still produce a receipt and pass final review;
- the 250 ms process and 1 s root observation gaps, maxima and complete tail are
  not independently retained and recomputed;
- final review does not independently recompute the active dependency closure;
- the reported process checks are rejected CLI/gate cases, not the required
  controller, launcher, worker, monitor, target, zombie and receipt fault tests.

The candidate is therefore `rejected-preserved` and immutable. The task-local
root, record, closeout and receipt remain absent. Artifact acquisition,
installation, runtime and result publication remain unauthorized. This route is
closed with no in-place or automatic correction.

## Stop conditions

Stop on accepted-input or v2 drift, any implication that polling or
`RLIMIT_AS` proves an unobserved memory negative, use of `RLIMIT_NPROC`, a new
privileged/VM/container dependency, change to build jobs or artifact identity,
two released external work groups, a missing role/gate/limit mapping, unbounded group escape,
missing residual-risk wording, v3/root/output creation, side effects, or review
other than `0/0/0`.

If independent review concludes that removing the aggregate hard claims is an
unacceptable weakening, close this plan. Do not silently raise a number or
invent a kernel guarantee; a different build strategy or target environment
would require another owner-authorized plan.

## Rollback

The authority correction is accepted. Any reversal requires another indexed
authority correction; do not edit accepted history or shared Git history. R2
and v1/v2 remain immutable rejected-preserved inputs. No Commit is authorized.

## Deviation

The original acquisition plan described the eight-descendant and 4 GiB
aggregate-RSS values as hard caps. This plan proposes replacing those two
claims with enforceable structural admission, hard descriptor/core limits and
explicitly observational memory evidence. It also supersedes R2's use of
macOS `RLIMIT_AS` and its derived receipt-tail aggregate bound. All artifact, source,
parallelism, filesystem, deadline, network, provenance, publication and cleanup
boundaries remain unchanged.

## Remaining risk

Even with exact source bytes, `make -j2` and one external group, macOS provides
no unprivileged per-action kernel ceiling over every transient descendant.
Short-lived process and aggregate-RSS peaks can exist between samples. There is
no hard per-process or aggregate memory ceiling in this proposal. Group cleanup,
task-local writes, network-off build phases, no core files, bounded descriptors
and absolute deadlines reduce impact but do not recreate cgroup semantics.
Receipt-tail samples after immutable payload freeze are operational rather than
acceptance evidence. Owner acceptance would explicitly accept this bounded local
feasibility risk; it would not support production-readiness or runtime claims.

The v3 implementation is rejected-preserved, acquisition availability is
unproved, and T2/T3 remain `unknown`. The owner-delegated decision accepts the removal of the hard
aggregate process/memory claims and the residual risk stated above only for
this bounded local feasibility route.

## Next action

The authority correction remains accepted, but its v3 implementation route is
closed after candidate review=`5/3/0`. The next action requires an explicit
project-level decision to retire this T2/T3 acquisition route or authorize a
distinct successor. Keep the preserved candidate, task-local root and execution
outputs unchanged; do not acquire, install or run anything.
