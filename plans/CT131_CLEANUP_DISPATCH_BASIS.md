# CT131 exact cleanup dispatch basis

## Status and ownership

`in_progress / cleanup-dispatch-basis`. Main owns audit, design, implementation,
integration and acceptance. Two uninvolved read-only implementation_agent reviewers
review exact candidates independently. Main is the sole writer; no child delegation.

## Authority and inputs

Root AGENTS, STATUS and plan index apply. The accepted architecture is
[Blueprint r28](../spec/blueprint/revisions/veronica-blueprint-kernel-v1-revision-0028/README.md),
identity veronica-blueprint-kernel-v1-revision-0028, Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba,
acceptance authority veronica-repository-owner, record247ced43-ce08-470b-953f-957b022ede7d,
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP04-004-R1 / BP04-010-R1 govern exact ownership,
currentness, cleanup uncertainty and protected boundary ordering.
[CT130](CT130_CLEANUP_OBSERVATION_RECONCILIATION.md) and
[current gaps](contract_foundation/CT56_COMPOSITION_GAPS.md) describe the actual
source; the original r27 primitive qualification remains separate.

## Audit, alternatives and selected scope

The existing BP04 owner commits a real modeled cleanup attempt and consumes
protected observations, but no authenticated physical cleanup executor exists.
CT32 owns generic dispatch knowledge and has no transport/execution; CT33's
independent resource journal cannot select the Workspace authority key. CT123
models the Context merge boundary only; it does not authenticate a physical
cleanup endpoint. Queue/workflow libraries cannot supply the missing protected
producer, BP03 decisions or fence coverage. No new dependency is justified.

The physical dispatch/observation part of the proposed slice is therefore blocked
by missing producers. Complete its reachable prerequisite in resource_completion_v1:
a read-only, exact-current cleanup dispatch basis derived from the existing owner.
It supplies full committed cleanup command/start, stable authoritative resource
mapping, original attempt fence, actual current lifecycle/Lease/holder Binding,
completed use, retained cleanup obligation and complete observed knowledge. It is
a detached projection, not a command, admission, lifecycle fact or executable grant.
A Digest identifies these bytes only and cannot select another resource key.

Reuse the existing cleanup read permission mechanism with a fixed versioned query.
The complete independent BP03 read record must match actual source, component
inputs, current resource/use and observation/resolution cut; known reference
rebinding rejects. Authenticated source/currentness remains a protected serial
fixture premise. Basis reads never claim an idempotency identity, append a journal,
change publication, install a fence or perform an external call. Repeated reads
return the same bytes for unchanged state. After observation/reconciliation the old
read authorization fails; fresh authorization exposes new current while preserving
original attempt/command. Orphan remains outstanding and every grant is false.

## Non-goals and remaining prerequisites

No physical cleanup execution, dispatch admission/receipt, runtime authentication,
new observation producer, fence acknowledgement, automatic retry, succeeded
reconciliation, orphan closure/reuse, durable concurrency, Outbox publication,
complete pause, issued Contract, Application or maturity claim. The prior CT130
observation consumer is unchanged. Physical work remains blocked until a separately
qualified executor authenticates submitter and sources, enforces exact current
scope/fence at its effect boundary, records possible dispatch before calling, and
produces protected results with replay/crash convergence. A read basis alone cannot
be consumed as evidence that an operation was admitted, sent, applied or fenced.

## Validation

Prove actual pending/allocation/active/work/use/Context/Resource Inbox settlement,
revoke and cleanup chain into the basis. Cover no-cleanup rejection; independent
read predicate denial, wrong purpose/source/current/inputs/ref binding; original
command and attempt fence versus newer current fence; late knowledge; deterministic
repeated reads; state/publication/idempotency nonmutation; detached outputs; typed
state integrity and full raw restoration. Keep the original36 test method ASTs and
all73 upstream pins unchanged. Add4 methods, run them plus original28/34/35 on
current and scoped no-Git roots:7 selected of40, not a fresh whole40/native claim.
Reuse untouched earlier evidence only within its demonstrated scope.

Freeze six component files and verify117 scoped export files, without Git metadata.
Validate source/accepted-r28/original-r27/admitted tools at launch, child exit and
independently postrun. Check paths/links/syntax, git diff --check, exact candidate
show --check. Independent dual review closes findings. Final report-only review
preserves tested source. Then authorized nonforce push and actual remote equality.
Original raw/native budgets, six-entry successor tail and five-entry BP04 history
remain unchanged. No mutation schema or source format adapter is added.

## Whitelist, stops and rollback

Only this plan, STATUS.md, plans/README.md,
plans/contract_foundation/CT131_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md and existing
spec/contract/candidates/resource_completion_v1/{run.py,pins.py,validate_completion.py,
README.md,ENCODING.md,tests/test_completion.py}; owned untracked scratch is
plans/contract_foundation/.checks/ct131-20261023/. Preserve earlier scratch and all
upstream files, Blueprint, AGENTS, tools, credentials and configuration.

Stop affected work on source/tool drift, ambiguous ownership/current, synthetic
producer substitution, scope/grant expansion, lost obligations, unproved tests or
unclosed required findings. Material scope/input/verification changes update this
plan first. Preserve reviewable diff and resume conditions; rollback uses a new
explicit commit/indexed slice, never shared-history rewriting.

## Results and deviations

Audit selected the bounded prerequisite above because the physical producer is
absent. Implementation, verification and independent reviews are pending. This
scope correction does not claim the original physical dispatch/observation gap
closed. Repository source acceptance and actual Git delivery are separate.
