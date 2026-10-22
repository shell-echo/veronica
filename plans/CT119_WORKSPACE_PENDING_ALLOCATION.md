# CT119 Workspace pending allocation and holder Binding

## Status and ownership

`in_progress / validation-and-independent-review`. Main owns requirements, architecture, runtime,
Schema, launcher, integration and reports. A delegated writer may own only the
new test file after explicit handoff. Two uninvolved reviewers independently
review the same exact committed candidate; no child delegation. Source acceptance,
validation and review are distinct from authorized push and actual ref equality.
Execution baseline is temporarily locked in visible task context.

## Authority and reach audit

Root AGENTS, STATUS, plan index, CT118 plan/component, existing BP04 scope owner
and CT56 gap register apply. Exact accepted authority is
veronica-blueprint-kernel-v1-revision-0028, Digest
sha256:459a0a606f5578b01a1415e6fd2f25a9b9d0da086e48512b5f0bece10a436fba;
authority veronica-repository-owner; record247ced43-ce08-470b-953f-957b022ede7d;
record Digest sha256:5c95fdb742268f1e5a680638633ea20d58f89b747339d7a718050e801e202f55.
Members01/02/08/11 and ADR-BP01-010-R1 / ADR-BP04-010-R1 govern the separate
pending -> allocation -> active graph, stable scoped key and BP04-issued Binding.
Unchanged CT117/118 and original CT06/07 explicit native r27 locks are verified
implementation inputs, not substitutes for accepted r28.

CT118 actually produces pending from seven complete primitive sources and one
Context event. CT117 owns namespace and planned current, but has no allocation,
Lease or holder Binding. CT33 selects an independent config Digest, lacks this
Workspace key/pending/Run-ownership relation and cannot select its currentness.
Its configuration ref is not the required holder Binding. CT118's nominated
Worker and protected native activation fencing do not authenticate a physical
Run executor or issue Workspace use permission.

## Scope and invariants

Add a private unissued workspace_allocation_v1 profile extending the existing
BP04 scope Model by inheritance. One instance owns the inherited namespace,
lifecycle/current, claims and full journal; allocation advances that exact
lifecycle slot and record identity. Do not compose a second lifecycle writer,
copy the old state machine or use a configuration registry. Original source
modules stay byte-unchanged. A new explicitly selected profile avoids a cyclic
source-hash dependency between pending and its preceding scope producer; this
is not a legacy-input compatibility wrapper.

Consume exactly CT118's seven protected native source segments plus its complete
one-event pending journal. Reconstruct the actual pending Model and resolve its
owned current, never trust a supplied record/cache/receipt. Reconstruct this
BP04 instance from the source's same full claim/plan prefix. Compare canonical
producer/prefix bytes and selected key, scope, Resource and pending bounds. The
allocation must name that exact pending/current and planned predecessor; a null,
foreign/stale predecessor, claim-only source or arbitrary positive Lease rejects.
No caller field selects another namespace. Currentness/authentication remains
relative to these complete protected serial inputs, not a global snapshot.

Require a distinct protected current BP03 allocation authorization for the full
allocation command, selected key and all eight source Digests. Independently
require a protected current BP03 holder-authentication/credential-policy decision
bound to that command/source, nominated holder, required policy, governed
credential and exact WorkOrder/Run ownership/originating revision/Resource/
Workspace scope/actor/lineage/purpose. Missing/unknown/denied/wrong kinds or
rehashed mismatches reject. Pending/native/claim/plan authorization cannot replace
either decision. These decisions are explicit fixture premises, not a new BP03
producer, production identity verifier or physical attribution assertion.

Under expected exact planned current, commit a generation-two allocated lifecycle
successor (same identity, ref revision2, previous planned), one initial positive
bounded Lease (generation1/token1), one BP04 holder Binding, request idempotency
and unsent publication in one staged BP04 transaction. Lease and Binding bind the
real pending, complete merge intent and immutable bounds; Binding relates the
governed holder to the precise Run ownership/Resource/scope under its independent
credential policy/source. Use an acyclic graph: Binding references pending and
planned source; Lease references that Binding; allocation references both. No
active assignment or future final hash is needed to issue this package.

Technical lease_allocated and holder_bound become true only in this result.
Writer assignment, BP01 activation, operation/work/use admission, actual Workspace
mutation, physical writer/fence, global currentness and maturity grants stay false.
Keep an explicit orphan allocation obligation until later Context activation or
BP04 reconciliation; activation failure cannot roll back this fact. This slice
does not implement that successor, drain/revoke/reuse or cleanup observation.

The full BP04 journal is precisely claim, plan and at most one allocation event.
Restoration replays all owners and rejects partial/duplicate/reordered/output-
seeded journals. Same-payload replay first validates source and both independent
decisions, then returns detached historical knowledge without another Lease,
Binding, event, intent or right. Changed payload and second allocation contend on
the same inherited key/current. Claim/plan replay remains historical after the
successor. Before/after-commit faults preserve absence/committed obligation.
Detached views and typed byte seals cover all inherited and new owned fields.

## Alternatives, limits and validation

Reuse existing BP04 claim/plan implementation and its transaction pattern,
CT118's actual pending/native producers, original Schema/JCS/ref/primitive tools
and admitted offline runtime. CT33 lifecycle invariants inform review, but its
independent config selector cannot satisfy this authority; copying its generic
lifecycle would duplicate code. New storage/workflow/identity packages cannot
supply domain ownership. No dependency, service or generic validator is added.

Check exact container/count first; preflight each of the eight raw source/event
segments before copies or reconstruction, under unchanged native64KiB/depth/node
bounds. Each of three owner journal events and other state field is separately
bounded; never aggregate the large raw source under an expanded native budget.
Define invariants and demonstrate a complete actual pending -> allocation chain
and failed/fault scenario before broader implementation validation.

Run full new-profile tests current and in a scoped no-Git source/Blueprint export
using independently admitted original tools. Cover actual owner/current/pending
consumption, precise predecessor and all immutable Lease/Binding bounds, distinct
authorization/authentication, source/current/ownership/merge/holder-policy failures,
same-key competition, historical replay, full restoration, both faults, orphan
retention, detachment, raw limits and numeric/boolean/state drift. No positive
native mocks. Reuse prior CT11822/22 and CT11735/35 current/no-Git evidence only
after exact unchanged source/tool comparison; add targeted original-owner
regressions as needed, without claiming fresh full old suites.

Check scope/paths/syntax/links/pins, accepted r28/native r27/tool guards,
git diff --check and exact-candidate git show --check. Freeze seven component
files before final tests and independent dual review; only five reports close
afterward. Main personally checks original goals, all changes, assertions, real
child/launcher/coordinator exits and both reviews. Evidence follows tested bytes;
repeat affected checks only for a concrete change/risk.

## Whitelist, stops and rollback

Write only STATUS.md, plans/README.md, this plan,
plans/contract_foundation/CT119_REVIEW.md,
plans/contract_foundation/CT56_COMPOSITION_GAPS.md;
spec/contract/candidates/workspace_allocation_v1/{run.py,pins.py,
validate_allocation.py,README.md,ENCODING.md,schemas/allocation.schema.json,
tests/test_allocation.py}; and owned untracked
plans/contract_foundation/.checks/ct119-20261022*/. Main owns all except a test
file explicitly delegated later. Preserve existing scratch, all old Contract/
Blueprint/source/input locks, tools/dependencies, AGENTS/config/credentials.

Stop affected work on authority/input drift, second writer, missing actual native
positive chain, second lifecycle/key issuer, incomplete sources treated as complete,
self-issued holder authentication, false physical/global claims, rights promotion,
hash cycle, invalid evidence or open required finding. Update plan before material
scope/input/validation changes. Preserve reviewable diff on stop; rollback with
new explicit commit/indexed slice, never history rewrite or user-work cleanup.

## Non-goals, deviations, risks and successor

No BP01 active successor, work/use admission, actual merge/fence, allocation
renew/drain/revoke/reuse, physical Run attribution, global live authentication,
cross-owner atomicity, durable concurrency/transport, descendant/advanced Run,
complete Lease/effects/checkpoint/pause or higher Contract/Application/Gate/
production maturity. Protected complete sources and independent current BP03
decisions remain explicit serial fixture premises. No scope deviation.
Next Context activation must consume this exact current allocation/Lease/Binding
and recheck its own assignment/Workspace plus current Run eligibility/ownership;
fresh admissions and physical boundary enforcement remain separately ordered.

## Results

Main implemented and inspected the full runtime, Schema, launcher and all22 test
methods/assertions. The early actual pending -> allocation probe passed same-owner
journal/current, exact lifecycle revision2 versus Lease generation/token1,
precommit atomicity, historical retry, complete restore and unchanged source
pending. Fresh original BP04 planning/current, historical replay and restoration
regressions pass3/3 with actual coordinator exit0 through the new loader.

Seven new component files are frozen;30 exact producer/helper pins and original
sources/Blueprint/tool locks remain unchanged. Prior CT118 current/no-Git22/22
and CT11735/35 are reused only after comparing their complete seven-file source
sets and admitted tool inputs, not as fresh old full suites. Path/link/syntax/pin
checks and git diff --check pass. The scoped75-file no-Git source/Blueprint export
uses the independently admitted original tools, not a standalone tool/project
export. Current and no-Git complete22-method validations are running; interrupted
partial runs have no final success claim. Source acceptance and exact-candidate
independent dual review remain pending. Actual Git delivery/ref equality remains
a separate task-evidence result.
